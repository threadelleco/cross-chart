"""ORM models. Import every model here so Alembic autogenerate sees it."""

from app.models.project import Project, ProjectStatus

__all__ = ["Project", "ProjectStatus"]
