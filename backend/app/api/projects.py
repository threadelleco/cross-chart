"""Projects library ("Previous work"): list, open, re-edit, rename, delete, download the saved
PDFs, and back up / restore every project as one zip file."""

from __future__ import annotations

import io
import logging
import os
import tempfile
import zipfile
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from app.api.cross_stitch import after_change, build, pdf_response, read_image, response
from app.core.config import get_settings
from app.modules.cross_stitch.pdf import PROFILES, ExportError
from app.modules.cross_stitch.quantize import MAX_SIZE, MIN_SIZE
from app.modules.cross_stitch.symbols import MAX_COLOURS
from app.modules.cross_stitch.validate import ValidationError
from app.projects import backup, store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/projects", tags=["projects"])


def _dir(project_id: str) -> Path:
    try:
        return store.project_dir(project_id)
    except store.ProjectNotFound as exc:
        raise HTTPException(404, "Project not found") from exc


# ------------------------------------------------------------------ backup / restore
# (declared before "/{project_id}" so these fixed paths win)


@router.get("/backups")
def backups() -> dict:
    return {"folder": str(backup.backup_dir()), "keep": get_settings().backup_keep, "files": backup.list_backups()}


@router.post("/backups")
def backup_now() -> dict:
    made = backup.auto_backup(force=True)
    return {"folder": str(backup.backup_dir()), "keep": get_settings().backup_keep, "made": made.name if made else None,
            "files": backup.list_backups()}


@router.get("/export.zip")
def export_all() -> FileResponse:
    fd, tmp = tempfile.mkstemp(suffix=".zip", prefix="threadelle-export-")
    os.close(fd)
    backup.write_zip(Path(tmp))
    name = f"threadelle-projects-{store.now_iso()[:10]}.zip"
    return FileResponse(tmp, media_type="application/zip", filename=name,
                        background=BackgroundTask(os.unlink, tmp))


@router.post("/import")
def import_all(file: Annotated[UploadFile, File(description="A backup zip made by Threadelle")],
               tasks: BackgroundTasks) -> dict:
    try:
        result = backup.import_zip(file.file)
    except backup.BackupError as exc:
        raise HTTPException(422, str(exc)) from exc
    for pid in result["ids"]:
        tasks.add_task(store.make_all_pdfs, pid)
    if result["imported"]:
        after_change(tasks)
    return result


# ------------------------------------------------------------------ list and one project


@router.get("")
def list_projects(
    q: Annotated[str, Query(max_length=120)] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 48,
) -> dict:
    total, items = store.list_projects(q, offset, limit)
    return {"total": total, "offset": offset, "items": items}


@router.get("/{project_id}")
def get_project(project_id: str) -> dict:
    return response(project_id, store.load_pattern(_dir(project_id)))


class ExportChoices(BaseModel):
    guide: bool | None = None       # step-by-step guide page(s)
    license: bool | None = None     # terms of use page
    watermark: bool | None = None   # "FREE SAMPLE" watermark on every page


class ChecklistUpdate(BaseModel):
    items: dict[str, bool] | None = None
    status: str | None = Field(default=None, pattern="^(open|confirmed|skipped)$")


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    page_size: str | None = Field(default=None, pattern="^(A4|LETTER)$")
    overlap: int | None = Field(default=None, ge=0, le=5)
    export: ExportChoices | None = None
    checklist: ChecklistUpdate | None = None


@router.patch("/{project_id}")
def update_project(project_id: str, body: ProjectUpdate, tasks: BackgroundTasks) -> dict:
    _dir(project_id)
    if body.name is not None and not body.name.strip():
        raise HTTPException(422, "The name cannot be empty")
    before = store.load_meta(_dir(project_id)).get("revision")
    if body.checklist is not None:  # first, so a refused checklist changes nothing else
        unknown = set(body.checklist.items or {}) - set(store.CHECKLIST_ITEMS)
        if unknown:
            raise HTTPException(422, f"Unknown checklist items: {', '.join(sorted(unknown))}")
        try:
            store.set_checklist(project_id, body.checklist.items, body.checklist.status)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    meta = store.update(project_id, name=body.name, page_size=body.page_size, overlap=body.overlap,
                        export=body.export.model_dump() if body.export else None)

    if meta.get("revision") != before:
        after_change(tasks, project_id)
    else:
        after_change(tasks)  # only the checklist changed: refresh the backup, the PDFs are still right
    return store.public_meta(project_id, meta)



@router.post("/{project_id}/rebuild")
async def rebuild_project(
    project_id: str,
    tasks: BackgroundTasks,
    file: Annotated[UploadFile | None, File(description="Optional new picture")] = None,
    title: Annotated[str, Form(max_length=120)] = "Untitled cross stitch",
    designer: Annotated[str, Form(max_length=120)] = "",
    copyright: Annotated[str, Form(max_length=160)] = "",
    width: Annotated[int, Form(ge=MIN_SIZE, le=MAX_SIZE)] = 100,
    max_colours: Annotated[int, Form(ge=2, le=MAX_COLOURS)] = 20,
    min_stitches: Annotated[int, Form(ge=0, le=1000)] = 0,
    fabric_count: Annotated[int, Form(ge=6, le=40)] = 14,
    strands: Annotated[int, Form(ge=1, le=6)] = 2,
) -> dict:
    """Re-edit: build the chart again with new settings (and optionally a new picture),
    keeping the same project."""
    _dir(project_id)
    new_image = file is not None and bool(file.filename)
    if new_image:
        img = await read_image(file)
    else:
        try:
            img = store.load_source(project_id)
        except store.ProjectNotFound as exc:
            raise HTTPException(422, "This project has no saved picture. Choose the picture again.") from exc
    pattern, settings = build(img, title=title, designer=designer, copyright=copyright, width=width,
                              max_colours=max_colours, min_stitches=min_stitches,
                              fabric_count=fabric_count, strands=strands)
    store.replace_pattern(project_id, pattern, settings, img if new_image else None)
    after_change(tasks, project_id)
    return response(project_id, pattern)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: str, tasks: BackgroundTasks) -> Response:
    _dir(project_id)
    store.delete(project_id)
    after_change(tasks)
    return Response(status_code=204)


# ------------------------------------------------------------------ files


def _image(project_id: str, name: str) -> Response:
    d = _dir(project_id)
    path = d / name
    if name == "thumb.png" and not path.is_file():
        store.write_pictures(d, store.load_pattern(d))
    if not path.is_file():
        raise HTTPException(404, "Picture not found")
    return Response(path.read_bytes(), media_type="image/png", headers={"Cache-Control": "no-cache"})


@router.get("/{project_id}/thumb.png")
def thumb(project_id: str) -> Response:
    return _image(project_id, "thumb.png")


@router.get("/{project_id}/source.png")
def source(project_id: str) -> Response:
    return _image(project_id, "source.png")


@router.get("/{project_id}/pdf/{profile}")
def pdf(project_id: str, profile: str) -> Response:
    """The saved PDF (made now if it is not saved yet)."""
    _dir(project_id)
    return pdf_response(project_id, profile)


@router.get("/{project_id}/pdfs.zip")
def pdfs_zip(project_id: str) -> Response:
    """All three saved PDFs in one zip."""
    _dir(project_id)
    buf = io.BytesIO()
    try:
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
            for profile in PROFILES:
                name, data = store.get_pdf(project_id, profile)
                zf.writestr(name, data)
    except (ValidationError, ExportError) as exc:
        raise HTTPException(422, f"Export blocked by validation: {exc}") from exc
    title = store.load_meta(_dir(project_id)).get("name", "pattern")
    name = f"{store.slug(title)}_PDFs.zip"
    return Response(buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
