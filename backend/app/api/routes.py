"""Phase 0 HTTP routes: health and safe system status."""

import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.core.config import get_settings
from app.db.session import get_db
from app.providers.registry import provider_status

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    environment: str
    database: str
    time: datetime


@router.get("/health", response_model=HealthResponse)
def health(response: Response, db: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    settings = get_settings()
    db_state = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - report, do not crash the health check
        logger.exception("Database health check failed")
        db_state = "error"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        status="ok" if db_state == "ok" else "degraded",
        app=settings.app_name,
        version=__version__,
        environment=settings.environment,
        database=db_state,
        time=datetime.now(UTC),
    )


@router.get("/system/status")
def system_status() -> dict[str, object]:
    """What the UI may know about configuration. Contains no secrets."""
    settings = get_settings()
    return {
        "version": __version__,
        "database_backend": settings.resolved_database_url.split(":", 1)[0],
        "providers": provider_status(settings),
    }
