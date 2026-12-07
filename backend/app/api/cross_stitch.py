"""Cross stitch HTTP routes: image upload -> pattern -> Colour / BW / Pattern Keeper PDFs.

Every chart is saved as a project (see ``app/projects/store.py``): its folder under
``storage/cross_stitch/<id>/`` holds the chart JSON, the source image and the three PDFs,
which are made in the background right after the chart and kept in ``exports/``.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response

from app.modules.cross_stitch import calc
from app.modules.cross_stitch.model import Pattern, PatternInfo
from app.modules.cross_stitch.pdf import PROFILES, ExportError
from app.modules.cross_stitch.pdf.fonts import symbol_glyphs
from app.modules.cross_stitch.pdf.render import PAGE_SIZES
from app.modules.cross_stitch.quantize import MAX_SIZE, MIN_SIZE, ImageError, build_pattern, load_image
from app.modules.cross_stitch.symbols import MAX_COLOURS
from app.modules.cross_stitch.validate import ValidationError, check_pattern
from app.projects import backup, store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/cross-stitch", tags=["cross stitch"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024


def _dir(pattern_id: str) -> Path:
    try:
        return store.project_dir(pattern_id)
    except store.ProjectNotFound as exc:
        raise HTTPException(404, "Pattern not found") from exc


def _load(pattern_id: str) -> Pattern:
    return store.load_pattern(_dir(pattern_id))


def response(pattern_id: str, p: Pattern, include_grid: bool = True) -> dict:
    data = p.to_dict()
    if not include_grid:
        data.pop("grid")
    d = _dir(pattern_id)
    return {
        "id": pattern_id,
        "pattern": data,
        "summary": calc.summary(p),
        "checks": [c.__dict__ for c in check_pattern(p, glyphs=symbol_glyphs())],
        "project": store.public_meta(pattern_id, store.load_meta(d), d),
    }


async def read_image(file: UploadFile):
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Image is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
    try:
        return load_image(data)
    except ImageError as exc:
        raise HTTPException(422, str(exc)) from exc


def build(img, *, title: str, designer: str, copyright: str, width: int, max_colours: int,
          min_stitches: int, fabric_count: int, strands: int) -> tuple[Pattern, dict]:
    try:
        info = PatternInfo(title=title.strip() or "Untitled cross stitch", designer=designer.strip(),
                           copyright=copyright.strip(), fabric_count=fabric_count, strands=strands)
        pattern = build_pattern(img, width=width, max_colours=max_colours, info=info, min_stitches=min_stitches)
    except (ImageError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return pattern, {"width": width, "max_colours": max_colours, "min_stitches": min_stitches}


def after_change(tasks: BackgroundTasks, project_id: str | None = None) -> None:
    """Saved PDFs and today's backup are refreshed after the response is sent."""
    if project_id:
        tasks.add_task(store.make_all_pdfs, project_id)
    tasks.add_task(backup.schedule_backup)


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
    tasks: BackgroundTasks,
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
    img = await read_image(file)
    pattern, settings = build(img, title=title, designer=designer, copyright=copyright, width=width,
                              max_colours=max_colours, min_stitches=min_stitches,
                              fabric_count=fabric_count, strands=strands)
    pattern_id = store.create(pattern, img, settings)
    logger.info("Created cross stitch pattern %s (%dx%d, %d colours)", pattern_id, pattern.width,
                pattern.height, len(pattern.palette))
    after_change(tasks, pattern_id)
    return response(pattern_id, pattern)


@router.get("/patterns/{pattern_id}")
def get_pattern(pattern_id: str) -> dict:
    return response(pattern_id, _load(pattern_id))


@router.get("/patterns/{pattern_id}/preview.png")
def get_preview(pattern_id: str) -> FileResponse:
    return FileResponse(_dir(pattern_id) / "preview.png", media_type="image/png")


def pdf_response(pattern_id: str, profile: str) -> Response:
    if profile not in PROFILES:
        raise HTTPException(404, "Unknown export profile")
    try:
        name, pdf = store.get_pdf(pattern_id, profile)
    except store.ProjectNotFound as exc:
        raise HTTPException(404, "Pattern not found") from exc
    except (ValidationError, ExportError) as exc:
        raise HTTPException(422, f"Export blocked by validation: {exc}") from exc
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/patterns/{pattern_id}/pdf/{profile}")
def get_pdf(
    pattern_id: str,
    profile: str,
    tasks: BackgroundTasks,
    page_size: Annotated[str, Query(pattern="^(A4|LETTER)$")] = "A4",
    overlap: Annotated[int, Query(ge=0, le=5)] = 3,
) -> Response:
    """Downloads a PDF. A different page size or overlap becomes the project's saved setting,
    and its other saved PDFs are rebuilt to match."""
    if profile not in PROFILES:
        raise HTTPException(404, "Unknown export profile")
    _dir(pattern_id)
    before = store.load_meta(_dir(pattern_id)).get("revision")
    meta = store.update(pattern_id, page_size=page_size, overlap=overlap)
    res = pdf_response(pattern_id, profile)
    if meta.get("revision") != before:
        after_change(tasks, pattern_id)
    return res
