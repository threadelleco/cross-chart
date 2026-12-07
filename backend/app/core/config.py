"""Application settings, loaded from environment variables and the root .env file.

Settings live only on the server and are never sent to the browser.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Threadelle Cross Stitch"
    environment: str = Field(default="development", alias="THREADELLE_ENV")
    log_level: str = Field(default="INFO", alias="THREADELLE_LOG_LEVEL")

    # SQLite by default; any SQLAlchemy URL (e.g. postgresql+psycopg://...) works later.
    database_url: str | None = Field(default=None, alias="THREADELLE_DATABASE_URL")
    # Generated images, PDFs and uploads stay on this machine by default.
    storage_dir: Path = Field(default=PROJECT_ROOT / "storage", alias="THREADELLE_STORAGE_DIR")

    cors_origins: str = Field(default="http://localhost:3000,http://127.0.0.1:3000", alias="THREADELLE_CORS_ORIGINS")

    # Automatic daily backup of all saved projects. Outside the app folder by default, so the
    # backups survive if the app folder is deleted. Point it at OneDrive or a USB drive if you like.
    backup_dir: Path = Field(default=Path.home() / "Documents" / "Threadelle Backups", alias="THREADELLE_BACKUP_DIR")
    backup_keep: int = Field(default=14, ge=1, le=365, alias="THREADELLE_BACKUP_KEEP")
    auto_backup: bool = Field(default=True, alias="THREADELLE_AUTO_BACKUP")
    # Changes made close together share one backup run, this many seconds after the first.
    backup_delay_seconds: float = Field(default=30, ge=0, alias="THREADELLE_BACKUP_DELAY")

    @field_validator("backup_dir", mode="before")
    @classmethod
    def _blank_backup_means_default(cls, v: object) -> object:
        if v is None or (isinstance(v, str) and not v.strip()):
            return Path.home() / "Documents" / "Threadelle Backups"
        path = Path(str(v))
        return path if path.is_absolute() else PROJECT_ROOT / path

    @field_validator("storage_dir", mode="before")
    @classmethod
    def _blank_storage_means_default(cls, v: object) -> object:
        # An empty THREADELLE_STORAGE_DIR= line in .env means "use the default".
        if v is None or (isinstance(v, str) and not v.strip()):
            return PROJECT_ROOT / "storage"
        path = Path(str(v))
        return path if path.is_absolute() else PROJECT_ROOT / path

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        db_path = self.storage_dir / "threadelle.db"
        return f"sqlite:///{db_path.as_posix()}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
