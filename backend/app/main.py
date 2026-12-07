"""FastAPI application entry point.

Run with:  uvicorn app.main:app --reload --port 8000   (from the backend folder)
"""

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.cross_stitch import router as cross_stitch_router
from app.api.projects import router as projects_router
from app.api.routes import router
from app.api.settings import router as settings_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.projects.backup import auto_backup

settings = get_settings()
configure_logging(settings.log_level, settings.storage_dir / "logs")
logger = logging.getLogger("threadelle")



@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Refresh today's backup of all projects without slowing down start-up.
    threading.Thread(target=auto_backup, name="startup-backup", daemon=True).start()
    yield


app = FastAPI(title=settings.app_name, version=__version__, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(cross_stitch_router)
app.include_router(projects_router)
app.include_router(settings_router)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"app": settings.app_name, "docs": "/docs", "health": "/api/health"}
