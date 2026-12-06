# Threadelle Cross Stitch

Turn any picture into a counted cross stitch chart: DMC thread matching, symbols, stitch counts,
finished sizes, skein estimates, and three printable PDF editions (Colour, Black & white, and
Pattern Keeper).

**Status: working on your own PC.** A public website version is planned; see
[DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md). Crochet tools are a separate app with their own
repository.

## Requirements

- Windows 10/11
- Node.js 20+ (tested with 26.5)
- Python 3.11+ (tested with 3.11.15)
- Git

## First-time setup

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

This creates `backend\.venv`, installs Python and npm packages, creates the SQLite database
(`storage\threadelle.db`) through Alembic, and copies `.env.example` to `.env`.

## Run the app

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
```

Two windows open:

| Service  | URL                               |
|----------|-----------------------------------|
| Frontend | http://localhost:3000/cross-stitch |
| Backend  | http://localhost:8000/api/health  |
| API docs | http://localhost:8000/docs        |

To run them by hand instead:

```powershell
cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

```powershell
cd frontend; npm run dev
```

## Tests

```powershell
powershell -ExecutionPolicy Bypass -File scripts\test.ps1
```

See [TESTING.md](TESTING.md) for details.

## Project layout

```
backend/    FastAPI API, cross stitch engine and PDF export, SQLAlchemy models, Alembic migrations
frontend/   Next.js + React + TypeScript + Tailwind interface
scripts/    setup.ps1, dev.ps1, test.ps1
storage/    local data (database, images, PDFs, logs). Git-ignored.
```

More: [ARCHITECTURE.md](ARCHITECTURE.md), [TASKS.md](TASKS.md), [CHANGELOG.md](CHANGELOG.md).

## Configuration and secrets

All configuration is in `.env` (see `.env.example`). It is read only by the backend; the browser
only knows the backend address (`NEXT_PUBLIC_API_BASE_URL`).
