# Changelog

## [0.1.0] - 2026-12-05 - Phase 0 foundation

### Added
- Next.js 16 studio shell: sidebar navigation, dashboard, planned-module pages, settings page,
  live backend status indicator.
- FastAPI backend: `/api/health` (checks the database), `/api/system/status` (provider status
  without secrets), OpenAPI docs, logging to `storage/logs`, global error handler, CORS.
- SQLite database through SQLAlchemy 2.1 and Alembic; first migration creates `projects`.
- Provider-independent AI adapter interfaces and registry (no vendors yet).
- Setup, dev and test PowerShell scripts.
- Project documentation and `.env.example`.

### Notes
- SQLAlchemy is installed as pure Python on PCs where Windows Smart App Control blocks its
  compiled extensions.
