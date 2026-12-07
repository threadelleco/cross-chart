"""Backups of all saved projects: one zip file holds every project folder.

* ``write_zip`` makes the zip (used by "Download all projects" and the automatic backup).
* ``auto_backup`` keeps one zip per day in the backup folder (``THREADELLE_BACKUP_DIR``) and
  deletes the oldest beyond ``THREADELLE_BACKUP_KEEP``. It runs when the app starts and after
  every change, so today's file always holds the latest state.
* ``import_zip`` restores projects from such a zip. Projects that already exist are left alone.

Zip layout::

    threadelle-backup.json             what made the file, when, how many projects
    projects/<id>/pattern.json ...     one folder per project, exactly as on disk
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import threading
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from app import __version__
from app.core.config import get_settings
from app.modules.cross_stitch.model import Pattern
from app.projects import publishing, store

logger = logging.getLogger(__name__)

MANIFEST = "threadelle-backup.json"
SETTINGS_ENTRY = "settings.json"
AUTO_PREFIX = "threadelle-projects-"
_ENTRY = re.compile(
    r"^(?:.*/)?([0-9a-f]{32})/(pattern\.json|project\.json|source\.png|preview\.png|thumb\.png|exports/[^/\\]+\.pdf)$"
)
MAX_IMPORT_BYTES = 8 * 1024**3   # unpacked size limit, protects against "zip bombs"
_auto_lock = threading.Lock()
_timer_lock = threading.Lock()
_timer: threading.Timer | None = None


def _project_dirs() -> list[Path]:
    base = store.root()
    if not base.is_dir():
        return []
    return sorted(d for d in base.iterdir() if store.ID_RE.match(d.name) and (d / "pattern.json").is_file())


def write_zip(dest: Path) -> int:
    """Writes every project into the zip file ``dest``. Returns how many projects it holds."""
    dirs = _project_dirs()
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(MANIFEST, json.dumps({
            "app": "Threadelle Cross Stitch", "version": __version__,
            "made_at": store.now_iso(), "projects": len(dirs),
        }, indent=2))
        if publishing.path().is_file():  # shop name and license text
            zf.write(publishing.path(), SETTINGS_ENTRY, compress_type=zipfile.ZIP_DEFLATED)
        for d in dirs:
            for f in sorted(d.rglob("*")):
                if not f.is_file() or f.name.startswith("."):
                    continue
                arc = f"projects/{d.name}/{f.relative_to(d).as_posix()}"
                # PNG and PDF are already compressed; storing them is much faster.
                kind = zipfile.ZIP_DEFLATED if f.suffix == ".json" else zipfile.ZIP_STORED
                zf.write(f, arc, compress_type=kind)
    return len(dirs)


# ------------------------------------------------------------------ automatic backup folder


def backup_dir() -> Path:
    return get_settings().backup_dir


def list_backups() -> list[dict]:
    d = backup_dir()
    if not d.is_dir():
        return []
    files = sorted(d.glob(f"{AUTO_PREFIX}*.zip"), reverse=True)
    return [{"name": f.name, "size": f.stat().st_size,
             "made_at": datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec="seconds")} for f in files]


def auto_backup(force: bool = False) -> Path | None:
    """Refreshes today's backup zip. Never raises: a backup problem must not break the app."""
    settings = get_settings()
    if not (settings.auto_backup or force):
        return None
    try:
        with _auto_lock:
            if not _project_dirs():
                return None
            folder = backup_dir()
            folder.mkdir(parents=True, exist_ok=True)
            dest = folder / f"{AUTO_PREFIX}{datetime.now().strftime('%Y-%m-%d')}.zip"
            tmp = folder / f".{dest.name}.{uuid.uuid4().hex[:8]}.tmp"
            try:
                count = write_zip(tmp)
                try:
                    tmp.replace(dest)
                except PermissionError:
                    # Today's file is open in another program (e.g. Explorer); keep a second one.
                    dest = dest.with_name(f"{dest.stem}-{datetime.now().strftime('%H%M%S')}.zip")
                    tmp.replace(dest)
            finally:
                tmp.unlink(missing_ok=True)
            for old in sorted(folder.glob(f"{AUTO_PREFIX}*.zip"), reverse=True)[settings.backup_keep:]:
                old.unlink(missing_ok=True)
            logger.info("Backup of %d projects written to %s", count, dest)
            return dest
    except Exception:  # noqa: BLE001
        logger.exception("Automatic backup failed")
        return None


def schedule_backup() -> None:
    """Called after every change. Many changes in a row lead to one backup run, shortly after."""
    global _timer
    delay = get_settings().backup_delay_seconds
    if delay <= 0:
        auto_backup()
        return
    with _timer_lock:
        if _timer is not None and _timer.is_alive():
            return

        def run() -> None:
            global _timer
            with _timer_lock:
                _timer = None
            auto_backup()

        _timer = threading.Timer(delay, run)
        _timer.daemon = True
        _timer.start()


# ------------------------------------------------------------------ restore


class BackupError(ValueError):
    """The uploaded file is not a usable backup."""


def import_zip(fileobj: BinaryIO) -> dict:
    """Adds the projects inside a backup zip. Returns counts and the ids of new projects."""
    try:
        zf = zipfile.ZipFile(fileobj)
    except zipfile.BadZipFile as exc:
        raise BackupError("This file is not a zip file.") from exc
    with zf:
        groups: dict[str, dict[str, zipfile.ZipInfo]] = {}
        total = 0
        for info in zf.infolist():
            if info.is_dir():
                continue
            m = _ENTRY.match(info.filename.replace("\\", "/"))
            if not m:
                continue
            total += info.file_size
            groups.setdefault(m.group(1), {})[m.group(2)] = info
        if total > MAX_IMPORT_BYTES:
            raise BackupError("This backup is too large to restore.")
        if not any("pattern.json" in g for g in groups.values()):
            raise BackupError("No Threadelle projects were found in this zip file.")

        base = store.root()
        base.mkdir(parents=True, exist_ok=True)
        imported, skipped, failed = [], [], []
        for pid, files in sorted(groups.items()):
            if "pattern.json" not in files:
                failed.append(pid)
                continue
            if (base / pid).exists():
                skipped.append(pid)
                continue
            tmp = base / f".import-{uuid.uuid4().hex}"
            try:
                Pattern.from_dict(json.loads(zf.read(files["pattern.json"])))  # must be a real chart
                for rel, info in files.items():
                    out = tmp / rel
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(zf.read(info))
                if "project.json" in files:
                    json.loads((tmp / "project.json").read_text(encoding="utf-8"))
                tmp.rename(base / pid)
                imported.append(pid)
            except Exception:  # noqa: BLE001 - one bad project must not stop the rest
                logger.exception("Could not restore project %s", pid)
                failed.append(pid)
            finally:
                if tmp.exists():
                    shutil.rmtree(tmp, ignore_errors=True)
        # Shop settings come back only if this computer has none yet (never overwrite).
        if SETTINGS_ENTRY in zf.namelist() and not publishing.path().is_file():
            try:
                data = json.loads(zf.read(SETTINGS_ENTRY))
                if isinstance(data, dict):
                    publishing.save({k: v for k, v in data.items() if isinstance(v, str)})
            except (ValueError, OSError):
                logger.warning("Backup settings.json is unreadable; kept the current settings")
        # Fill in anything the backup did not carry (old backups, hand-made zips).

        for pid in imported:
            d = base / pid
            store.load_meta(d)
            if not (d / "thumb.png").is_file() or not (d / "preview.png").is_file():
                store.write_pictures(d, store.load_pattern(d))
    logger.info("Restore: %d imported, %d already there, %d failed", len(imported), len(skipped), len(failed))
    return {"imported": len(imported), "skipped": len(skipped), "failed": len(failed), "ids": imported}
