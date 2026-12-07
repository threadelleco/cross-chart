"""Saved chart projects. Every chart the user makes is a project folder on disk:

    storage/cross_stitch/<id>/
        pattern.json   the chart itself (grid, threads, title, designer...) - source of truth
        project.json   project facts: times, build settings, PDF settings, list summary
        source.png     the original picture, so the chart can be rebuilt with new settings
        preview.png    full-size picture of the finished piece
        thumb.png      small picture for the projects list
        exports/       the saved PDFs: <Title>_Colour.pdf, <Title>_BW.pdf, <Title>_PK.pdf

Plain files keep a project easy to back up, copy and restore. Files are written atomically
(temp file + rename) so a crash never leaves half a file behind. Whenever something that the
PDFs show changes (title, chart, page size), ``exports/`` is cleared and ``revision`` goes up;
PDFs are then rebuilt, and a PDF finished for an older revision is thrown away.
"""

from __future__ import annotations

import io
import json
import logging
import os
import re
import shutil
import threading
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image

from app.core.config import get_settings
from app.modules.cross_stitch.model import Pattern
from app.modules.cross_stitch.pdf import PROFILES, ExportOptions, export_pdf
from app.modules.cross_stitch.quantize import render_preview
from app.projects import publishing

logger = logging.getLogger(__name__)

ID_RE = re.compile(r"^[0-9a-f]{32}$")
META_VERSION = 1
THUMB_PX = 240
DEFAULT_PDF = {"page_size": "A4", "overlap": 3}
# Extra PDF pages and marks, per project. Watermark is for free sample / preview PDFs only.
DEFAULT_EXPORT = {"guide": True, "license": True, "watermark": False}
# Pre-export checklist: each item must be ticked before "confirmed", or the whole list skipped.
CHECKLIST_ITEMS = ("title", "shop", "license", "watermark", "copyright", "guide", "colours")
CHECKLIST_STATUSES = ("open", "confirmed", "skipped")

_locks: defaultdict[str, threading.Lock] = defaultdict(threading.Lock)


class ProjectNotFound(LookupError):
    pass


# ------------------------------------------------------------------ paths and files


def root() -> Path:
    return get_settings().storage_dir / "cross_stitch"


def trash_root() -> Path:
    return get_settings().storage_dir / "cross_stitch_trash"


def project_dir(project_id: str) -> Path:
    if not ID_RE.match(project_id or ""):
        raise ProjectNotFound(project_id)
    d = root() / project_id
    if not (d / "pattern.json").is_file():
        raise ProjectNotFound(project_id)
    return d


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="microseconds")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_bytes(data)
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:  # Windows: the target is open in another program for a moment
            if attempt == 4:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.1 * (attempt + 1))


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return s[:60] or "pattern"


# ------------------------------------------------------------------ pattern + meta


def load_pattern(d: Path) -> Pattern:
    return Pattern.from_dict(json.loads((d / "pattern.json").read_text(encoding="utf-8")))


def _summary(p: Pattern) -> dict:
    return {
        "name": p.info.title,
        "designer": p.info.designer,
        "width": p.width,
        "height": p.height,
        "colours": len(p.palette),
        "stitches": sum(e.count for e in p.palette),
    }


def _legacy_meta(d: Path, p: Pattern) -> dict:
    """project.json for a chart made before the projects library existed."""
    made = datetime.fromtimestamp((d / "pattern.json").stat().st_mtime, UTC).isoformat(timespec="seconds")
    return {
        "version": META_VERSION,
        "created_at": made,
        "updated_at": made,
        "revision": 1,
        "build": {"width": p.width, "max_colours": len(p.palette), "min_stitches": 0},
        "pdf": dict(DEFAULT_PDF),
        **_summary(p),
    }


def load_meta(d: Path) -> dict:
    path = d / "project.json"
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            logger.warning("Unreadable %s; rebuilding it from pattern.json", path)
    meta = _legacy_meta(d, load_pattern(d))
    save_meta(d, meta)
    return meta


def save_meta(d: Path, meta: dict) -> None:
    atomic_write(d / "project.json", json.dumps(meta, indent=2).encode("utf-8"))


def write_pictures(d: Path, p: Pattern) -> None:
    preview = render_preview(p)
    atomic_write(d / "preview.png", _png(preview))
    thumb = render_preview(p, cell_px=max(1, min(6, THUMB_PX // max(p.width, p.height, 1))))
    thumb.thumbnail((THUMB_PX, THUMB_PX), Image.Resampling.NEAREST)
    atomic_write(d / "thumb.png", _png(thumb))


def _clear_exports(d: Path) -> None:
    exports = d / "exports"
    if exports.is_dir():
        for f in exports.iterdir():
            try:
                f.unlink()
            except OSError:
                logger.warning("Could not remove old PDF %s", f)


# ------------------------------------------------------------------ create / change / delete


def create(pattern: Pattern, source: Image.Image, build: dict) -> str:
    project_id = uuid.uuid4().hex
    d = root() / project_id
    d.mkdir(parents=True)
    atomic_write(d / "source.png", _png(source))
    atomic_write(d / "pattern.json", json.dumps(pattern.to_dict()).encode("utf-8"))
    write_pictures(d, pattern)
    t = now_iso()
    save_meta(d, {"version": META_VERSION, "created_at": t, "updated_at": t, "revision": 1,
                  "build": build, "pdf": dict(DEFAULT_PDF), **_summary(pattern)})
    logger.info("Saved new project %s (%s)", project_id, pattern.info.title)
    return project_id


def load_source(project_id: str) -> Image.Image:
    path = project_dir(project_id) / "source.png"
    if not path.is_file():
        raise ProjectNotFound(project_id)
    with Image.open(path) as im:
        im.load()
        return im.copy()


def replace_pattern(project_id: str, pattern: Pattern, build: dict, source: Image.Image | None = None) -> dict:
    """Re-edit: store a rebuilt chart in the same project (same id, same place in the list)."""
    d = project_dir(project_id)
    with _locks[project_id]:
        meta = load_meta(d)
        if source is not None:
            atomic_write(d / "source.png", _png(source))
        atomic_write(d / "pattern.json", json.dumps(pattern.to_dict()).encode("utf-8"))
        write_pictures(d, pattern)
        _clear_exports(d)
        meta.update(_summary(pattern), build=build, updated_at=now_iso(), revision=meta.get("revision", 1) + 1)
        # A new chart means its colours (and so the PDFs) must be checked again.
        cl = checklist_of(meta)
        cl["items"]["colours"] = False
        if cl["status"] == "confirmed":
            cl["status"] = "open"
        cl["updated_at"] = now_iso()
        meta["checklist"] = cl
        save_meta(d, meta)
    return meta


def export_of(meta: dict) -> dict:
    return {**DEFAULT_EXPORT, **{k: bool(v) for k, v in meta.get("export", {}).items() if k in DEFAULT_EXPORT}}


def checklist_of(meta: dict) -> dict:
    raw = meta.get("checklist") or {}
    items = raw.get("items") or {}
    status = raw.get("status") if raw.get("status") in CHECKLIST_STATUSES else "open"
    return {"items": {k: bool(items.get(k, False)) for k in CHECKLIST_ITEMS}, "status": status,
            "updated_at": raw.get("updated_at")}


def set_checklist(project_id: str, items: dict | None = None, status: str | None = None) -> dict:
    """Saves ticks and/or the checklist result. "confirmed" needs every item ticked."""
    d = project_dir(project_id)
    with _locks[project_id]:
        meta = load_meta(d)
        cl = checklist_of(meta)
        for k, v in (items or {}).items():
            if k in CHECKLIST_ITEMS:
                cl["items"][k] = bool(v)
        if status is not None:
            if status not in CHECKLIST_STATUSES:
                raise ValueError(f"Unknown checklist status {status}")
            if status == "confirmed" and not all(cl["items"].values()):
                missing = ", ".join(k for k, v in cl["items"].items() if not v)
                raise ValueError(f"Tick every checklist item first (missing: {missing}), or skip the checklist")
            cl["status"] = status
        elif cl["status"] == "confirmed" and not all(cl["items"].values()):
            cl["status"] = "open"  # unticking an item reopens the list
        cl["updated_at"] = now_iso()
        meta["checklist"] = cl
        save_meta(d, meta)
    return meta


def _bump(d: Path, meta: dict) -> None:
    _clear_exports(d)
    meta.update(updated_at=now_iso(), revision=meta.get("revision", 1) + 1)
    save_meta(d, meta)


def invalidate_all() -> list[str]:
    """Shop settings changed: every saved PDF is out of date. Returns the project ids."""
    ids = []
    base = root()
    if base.is_dir():
        for d in base.iterdir():
            if not (ID_RE.match(d.name) and (d / "pattern.json").is_file()):
                continue
            with _locks[d.name]:
                try:
                    meta = load_meta(d)
                    _clear_exports(d)
                    meta["revision"] = meta.get("revision", 1) + 1  # not a user edit: keep updated_at
                    save_meta(d, meta)
                    ids.append(d.name)
                except (OSError, ValueError):
                    logger.exception("Could not mark PDFs out of date in %s", d)
    return ids


def update(project_id: str, name: str | None = None, page_size: str | None = None,
           overlap: int | None = None, export: dict | None = None) -> dict:
    """Rename and/or change PDF page settings. Saved PDFs are rebuilt afterwards."""
    d = project_dir(project_id)
    with _locks[project_id]:
        meta = load_meta(d)
        changed = False
        if name is not None and name.strip() and name.strip() != meta.get("name"):
            p = load_pattern(d)
            p.info.title = name.strip()
            atomic_write(d / "pattern.json", json.dumps(p.to_dict()).encode("utf-8"))
            meta["name"] = p.info.title
            changed = True
        pdf = {**DEFAULT_PDF, **meta.get("pdf", {})}
        if page_size is not None and page_size != pdf["page_size"]:
            pdf["page_size"] = page_size
            changed = True
        if overlap is not None and overlap != pdf["overlap"]:
            pdf["overlap"] = overlap
            changed = True
        ex = export_of(meta)
        for k, v in (export or {}).items():
            if k in DEFAULT_EXPORT and v is not None and bool(v) != ex[k]:
                ex[k] = bool(v)
                changed = True
        if changed:
            meta["pdf"] = pdf
            meta["export"] = ex
            _bump(d, meta)
    return meta


def delete(project_id: str) -> Path:
    """Moves the project to storage/cross_stitch_trash/ (not erased), so a mistake can be undone."""
    d = project_dir(project_id)
    with _locks[project_id]:
        trash = trash_root()
        trash.mkdir(parents=True, exist_ok=True)
        dest = trash / f"{project_id}-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
        shutil.move(str(d), dest)
    logger.info("Moved project %s to %s", project_id, dest)
    return dest


# ------------------------------------------------------------------ list


def list_projects(query: str = "", offset: int = 0, limit: int = 50) -> tuple[int, list[dict]]:
    """Newest first (by last change). ``query`` matches name or designer, any case."""
    base = root()
    items: list[dict] = []
    if base.is_dir():
        for d in base.iterdir():
            if not (ID_RE.match(d.name) and (d / "pattern.json").is_file()):
                continue
            try:
                meta = load_meta(d)
            except (OSError, ValueError, KeyError, TypeError):
                logger.exception("Skipping unreadable project folder %s", d)
                continue
            items.append(public_meta(d.name, meta, d))
    q = query.strip().lower()
    if q:
        items = [i for i in items if q in i["name"].lower() or q in (i.get("designer") or "").lower()]
    items.sort(key=lambda i: (i["updated_at"], i["created_at"]), reverse=True)
    return len(items), items[offset:offset + limit]


def public_meta(project_id: str, meta: dict, d: Path | None = None) -> dict:
    d = d or project_dir(project_id)
    pdf = {**DEFAULT_PDF, **meta.get("pdf", {})}
    name = meta.get("name") or "Untitled cross stitch"
    return {
        "id": project_id,
        "name": name,
        "designer": meta.get("designer", ""),
        "width": meta.get("width"),
        "height": meta.get("height"),
        "colours": meta.get("colours"),
        "stitches": meta.get("stitches"),
        "created_at": meta.get("created_at"),
        "updated_at": meta.get("updated_at"),
        "build": meta.get("build", {}),
        "pdf": pdf,
        "export": export_of(meta),
        "checklist": checklist_of(meta),
        "pdfs_ready": {k: (d / "exports" / pdf_name(name, k, export_of(meta)["watermark"])).is_file()
                       for k in PROFILES},
    }


# ------------------------------------------------------------------ PDFs


def pdf_name(title: str, profile: str, sample: bool = False) -> str:
    return f"{slug(title)}_{PROFILES[profile].file_suffix}{'_SAMPLE' if sample else ''}.pdf"


def export_options(meta: dict) -> ExportOptions:
    """Shop settings + this project's export choices, as the PDF maker wants them."""
    s = publishing.load()
    ex = export_of(meta)
    shop = s["shop_name"]
    return ExportOptions(
        shop_name=shop,
        guide=ex["guide"],
        license=ex["license"],
        license_text=publishing.fill(s["license_text"], shop),
        connect_text=publishing.fill(s["connect_text"], shop),
        watermark=publishing.fill(s["watermark_text"], shop) if ex["watermark"] else "",
    )


def get_pdf(project_id: str, profile: str) -> tuple[str, bytes]:
    """The saved PDF; made (and saved) first if it is missing. Raises the exporter's errors."""
    d = project_dir(project_id)
    meta = load_meta(d)
    p = load_pattern(d)
    name = pdf_name(p.info.title, profile, export_of(meta)["watermark"])
    path = d / "exports" / name
    if path.is_file():
        return name, path.read_bytes()
    pdf = {**DEFAULT_PDF, **meta.get("pdf", {})}
    data = export_pdf(p, profile, page_size=pdf["page_size"], overlap=pdf["overlap"], options=export_options(meta))
    with _locks[project_id]:
        # Only keep it if nothing changed while it was being drawn.
        if (d / "pattern.json").is_file() and load_meta(d).get("revision") == meta.get("revision"):
            atomic_write(path, data)
    return name, data


def make_all_pdfs(project_id: str) -> None:
    """Background job: make sure all three PDFs are saved. Never raises."""
    for profile in PROFILES:
        try:
            get_pdf(project_id, profile)
        except ProjectNotFound:
            return
        except Exception:  # noqa: BLE001 - the user can still download (and see the error) later
            logger.exception("Could not make %s PDF for project %s", profile, project_id)
