"""Cross stitch HTTP routes: image upload -> pattern -> Colour / BW / Pattern Keeper PDFs.

Patterns are stored as JSON files under ``storage/cross_stitch/<id>/`` (the JSON is the
source of truth; PDFs are regenerated on request and a copy is kept in ``exports/``).
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response

from app.core.config import get_settings
from app.modules.cross_stitch import calc
from app.modules.cross_stitch.model import Pattern, PatternInfo
from app.modules.cross_stitch.pdf import PROFILES, ExportError, export_pdf
from app.modules.cross_stitch.pdf.fonts import symbol_glyphs
from app.modules.cross_stitch.pdf.render import PAGE_SIZES
from app.modules.cross_stitch.quantize import MAX_SIZE, MIN_SIZE, ImageError, build_pattern, load_image, render_preview
from app.modules.cross_stitch.symbols import MAX_COLOURS
from app.modules.cross_stitch.validate import ValidationError, check_pattern

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/cross-stitch", tags=["cross stitch"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024
_ID = re.compile(r"^[0-9a-f]{32}$")


def _root() -> Path:
    return get_settings().storage_dir / "cross_stitch"


def _dir(pattern_id: str) -> Path:
    if not _ID.match(pattern_id):
        raise HTTPException(404, "Pattern not found")
    d = _root() / pattern_id
    if not (d / "pattern.json").is_file():
        raise HTTPException(404, "Pattern not found")
    return d


def _load(pattern_id: str) -> Pattern:
    return Pattern.from_dict(json.loads((_dir(pattern_id) / "pattern.json").read_text(encoding="utf-8")))


def _response(pattern_id: str, p: Pattern, include_grid: bool = True) -> dict:
    data = p.to_dict()
    if not include_grid:
        data.pop("grid")
    return {
        "id": pattern_id,
        "pattern": data,
        "summary": calc.summary(p),
        "checks": [c.__dict__ for c in check_pattern(p, glyphs=symbol_glyphs())],
    }


def _slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return s[:60] or "pattern"


@router.get("/options")
def options() -> dict:
    return {
        "size": {"min": MIN_SIZE, "max": MAX_SIZE},
        "max_colours": MAX_COLOURS,
        "fabric_counts": list(calc.FABRIC_COUNTS),
        "page_sizes": list(PAGE_SIZES),
        "profiles": [{"key": p.key, "label": p.label} for p in PROFILES.values()],
        "max_upload_mb": MAX_UPLOAD_BYTES // (1024 * 1024),
    }


@router.post("/patterns", status_code=201)
async def create_pattern(
    file: Annotated[UploadFile, File(description="PNG, JPEG, WEBP, GIF or BMP")],
    title: Annotated[str, Form(max_length=120)] = "Untitled cross stitch",
    designer: Annotated[str, Form(max_length=120)] = "",
    copyright: Annotated[str, Form(max_length=160)] = "",
    width: Annotated[int, Form(ge=MIN_SIZE, le=MAX_SIZE)] = 100,
    max_colours: Annotated[int, Form(ge=2, le=MAX_COLOURS)] = 20,
    min_stitches: Annotated[int, Form(ge=0, le=1000)] = 0,
    fabric_count: Annotated[int, Form(ge=6, le=40)] = 14,
    strands: Annotated[int, Form(ge=1, le=6)] = 2,
) -> dict:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Image is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
    try:
        img = load_image(data)
        info = PatternInfo(title=title.strip() or "Untitled cross stitch", designer=designer.strip(),
                           copyright=copyright.strip(), fabric_count=fabric_count, strands=strands)
        pattern = build_pattern(img, width=width, max_colours=max_colours, info=info, min_stitches=min_stitches)
    except (ImageError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc

    pattern_id = uuid.uuid4().hex
    d = _root() / pattern_id
    d.mkdir(parents=True)
    (d / "pattern.json").write_text(json.dumps(pattern.to_dict()), encoding="utf-8")
    (d / "source.png").write_bytes(_png(img))
    render_preview(pattern).save(d / "preview.png")
    logger.info("Created cross stitch pattern %s (%dx%d, %d colours)", pattern_id, pattern.width,
                pattern.height, len(pattern.palette))
    return _response(pattern_id, pattern)


def _png(img) -> bytes:
    import io

    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


@router.get("/patterns/{pattern_id}")
def get_pattern(pattern_id: str) -> dict:
    return _response(pattern_id, _load(pattern_id))


@router.get("/patterns/{pattern_id}/preview.png")
def get_preview(pattern_id: str) -> FileResponse:
    return FileResponse(_dir(pattern_id) / "preview.png", media_type="image/png")


@router.get("/patterns/{pattern_id}/pdf/{profile}")
def get_pdf(
    pattern_id: str,
    profile: str,
    page_size: Annotated[str, Query(pattern="^(A4|LETTER)$")] = "A4",
    overlap: Annotated[int, Query(ge=0, le=5)] = 3,
) -> Response:
    if profile not in PROFILES:
        raise HTTPException(404, "Unknown export profile")
    p = _load(pattern_id)
    try:
        pdf = export_pdf(p, profile, page_size=page_size, overlap=overlap)
    except (ValidationError, ExportError) as exc:
        raise HTTPException(422, f"Export blocked by validation: {exc}") from exc
    name = f"{_slug(p.info.title)}_{PROFILES[profile].file_suffix}.pdf"
    exports = _dir(pattern_id) / "exports"
    exports.mkdir(exist_ok=True)
    (exports / name).write_bytes(pdf)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
