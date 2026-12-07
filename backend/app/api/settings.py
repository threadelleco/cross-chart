"""Shop-wide publishing settings: shop name, license text, "let's connect" note, watermark text."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel, Field

from app.api.cross_stitch import after_change
from app.projects import publishing, store

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _body(values: dict) -> dict:
    return {**values, "defaults": publishing.DEFAULTS, "limits": publishing.LIMITS}


@router.get("/publishing")
def get_publishing() -> dict:
    return _body(publishing.load())


class PublishingUpdate(BaseModel):
    """Leave a field out to keep it; send an empty text to go back to the default."""

    shop_name: str | None = Field(default=None, max_length=publishing.LIMITS["shop_name"])
    license_text: str | None = Field(default=None, max_length=publishing.LIMITS["license_text"])
    connect_text: str | None = Field(default=None, max_length=publishing.LIMITS["connect_text"])
    watermark_text: str | None = Field(default=None, max_length=publishing.LIMITS["watermark_text"])


@router.put("/publishing")
def put_publishing(body: PublishingUpdate, tasks: BackgroundTasks) -> dict:
    values, changed = publishing.save(body.model_dump(exclude_none=True))
    rebuilt = 0
    if changed:
        # Every saved PDF shows these texts: mark them out of date and make them again.
        ids = store.invalidate_all()
        rebuilt = len(ids)
        for pid in ids:
            tasks.add_task(store.make_all_pdfs, pid)
        after_change(tasks)
    return {**_body(values), "changed": changed, "projects_updated": rebuilt}
