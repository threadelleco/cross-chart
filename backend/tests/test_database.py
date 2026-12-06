import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect

BACKEND = Path(__file__).resolve().parents[1]


def test_alembic_upgrade_creates_tables(tmp_path):
    db = tmp_path / "migrate.db"
    url = f"sqlite:///{db.as_posix()}"
    env = {**__import__("os").environ, "THREADELLE_DATABASE_URL": url}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    tables = inspect(create_engine(url)).get_table_names()
    assert "projects" in tables
    assert "alembic_version" in tables


def test_project_model_roundtrip(tmp_path):
    from sqlalchemy.orm import Session

    from app.db.base import Base
    from app.models import Project, ProjectStatus

    engine = create_engine(f"sqlite:///{(tmp_path / 'orm.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(Project(name="Rose sampler"))
        s.commit()
        p = s.query(Project).one()
        assert p.status == ProjectStatus.draft
        assert p.category == "cross_stitch"
        assert len(p.id) == 36
