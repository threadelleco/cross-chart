# Threadelle Crochet Pattern Studio

A local-first production studio for crochet designers: AI-assisted design, complete written
patterns, stitch-count validation, printable PDFs, and human review, all on your own PC.

**Status: Phase 0 (foundation) done; Cross Stitch module working.** The app shell, backend API,
database and tooling run. The Cross Stitch page turns an image into a DMC chart and exports Colour,
Black & white and Pattern Keeper PDFs. The AI, crochet pattern, validation and general PDF modules
are not built yet. See [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).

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

## Run the studio

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
```

Two windows open:

| Service  | URL                               |
|----------|-----------------------------------|
| Frontend | http://localhost:3000             |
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
backend/    FastAPI API, SQLAlchemy models, Alembic migrations, AI adapters, engines
frontend/   Next.js + React + TypeScript + Tailwind studio interface
scripts/    setup.ps1, dev.ps1, test.ps1
storage/    local data (database, images, PDFs, logs). Git-ignored.
```

More: [ARCHITECTURE.md](ARCHITECTURE.md), [TASKS.md](TASKS.md), [CHANGELOG.md](CHANGELOG.md).

## Configuration and secrets

All configuration is in `.env` (see `.env.example`). AI keys are read only by the backend and are
never sent to the browser; the UI only sees whether a provider is configured.
