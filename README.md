# Threadelle Cross Stitch

Turn any picture into a counted cross stitch chart: DMC thread matching, symbols, stitch counts,
finished sizes, skein estimates, and three printable PDF editions (Colour, Black & white, and
Pattern Keeper).

**Status: working on your own PC, and online at <https://threadelleco.github.io/cross-chart/>.**
See [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md). Crochet tools are a separate app with their own
repository.

## Online version (GitHub Pages)

The website at <https://threadelleco.github.io/cross-chart/> needs no server. The same Python
backend (`backend/app`) runs inside the visitor's browser with [Pyodide](https://pyodide.org), in a
Web Worker (`frontend/public/py/`). Charts, PDFs and the chart engine are identical to the PC
version. Differences:

- Saved charts (Previous work) are kept in that browser only (IndexedDB). Use *Download all charts
  (zip)* to keep a copy, and *Restore* to move them to another browser or device.
- No automatic backup folder; the first visit downloads about 25 MB (cached afterwards).

Every push to `main` publishes the site through `.github/workflows/pages.yml`. To build it yourself
(Linux, macOS or Git Bash): `scripts/build-pages.sh`, then serve `frontend/out/` under `/cross-chart/`.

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

## Previous work (saved charts)

Every chart you make is saved automatically, together with its three PDFs (Colour, Black & white,
Pattern Keeper). Open **Previous work** in the sidebar to:

- search your charts by name or designer (newest first, 48 per page, "Show more" for the rest)
- download any of the three PDFs, or all three as one zip
- **Open** a chart to change its settings or picture (press *Update chart*; the PDFs are remade)
- rename or delete a chart (deleted charts go to `storage\cross_stitch_trash\`, not erased)

Each chart lives in its own folder: `storage\cross_stitch\<id>\` (chart data, original picture,
thumbnail, and the PDFs in `exports\`).

## Backup and restore

- **Automatic backup:** a zip of all charts, `threadelle-projects-YYYY-MM-DD.zip`, is written to
  `Documents\Threadelle Backups` when the app starts and shortly after every change. The newest
  14 are kept. To use another folder (OneDrive, a USB drive), add to `.env`:

  ```
  THREADELLE_BACKUP_DIR=D:\My Backups\Threadelle
  THREADELLE_BACKUP_KEEP=30
  ```

- **Download all charts:** Previous work → *Download all charts (zip)*. Keep this file somewhere safe.
- **Back up now:** Previous work → *Back up now* writes today's zip immediately.
- **Restore:** Previous work → *Restore from a backup zip…* and pick a backup zip (automatic or
  downloaded). Only charts that are missing are added; charts you already have stay as they are.
  On a new PC: install the app, start it, then restore the latest zip.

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
storage/    local data (saved charts, PDFs, database, logs). Git-ignored.
```

More: [ARCHITECTURE.md](ARCHITECTURE.md), [TASKS.md](TASKS.md), [CHANGELOG.md](CHANGELOG.md).

## Configuration and secrets

All configuration is in `.env` (see `.env.example`). It is read only by the backend; the browser
only knows the backend address (`NEXT_PUBLIC_API_BASE_URL`).
