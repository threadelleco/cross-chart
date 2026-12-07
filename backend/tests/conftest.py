"""Test setup: point the app at a throwaway storage folder and SQLite file
before any app module is imported, so tests never touch real user data."""

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="threadelle-test-"))
os.environ["THREADELLE_STORAGE_DIR"] = str(_TMP)
os.environ["THREADELLE_BACKUP_DIR"] = str(_TMP / "backups")
os.environ["THREADELLE_BACKUP_DELAY"] = "0"
os.environ["THREADELLE_DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def tmp_storage() -> Path:
    return _TMP


@pytest.fixture()
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as c:
        yield c
