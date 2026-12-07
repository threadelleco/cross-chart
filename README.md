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

## Previous work (saved charts)

Every chart you make is saved automatically, together with its three PDFs (Colour, Black & white,
Pattern Keeper). Open **Previous work** in the sidebar to:

- search your charts by name or designer (newest first, 48 per page, "Show more" for the rest)
- download any of the three PDFs, or all three as one zip
- **Open** a chart to change its settings or picture (press *Update chart*; the PDFs are remade)
- rename or delete a chart (deleted charts go to `storage\cross_stitch_trash\`, not erased)

Each chart lives in its own folder: `storage\cross_stitch\<id>\` (chart data, original picture,
thumbnail, and the PDFs in `exports\`).

## What is inside every PDF

The Colour and Black & white editions have, in order:

1. **Cover** with the preview, sizes and fabric.
2. **Materials and how to use this chart**, with the page map.
3. **Step-by-step guide**, written automatically from the chart: skill level (from the number of
   colours, stitches and single "confetti" stitches), finished size on every fabric count,
   materials (fabric cut size, DMC numbers, skeins, needle, hoop), reading the chart, numbered
   stitching steps (including where the centre is), finishing touches, care, and a
   "Let's connect" note.
4. The **chart pages** and the **thread key**.
5. **Terms of use** (license) page: pattern, designer, shop, copyright, and your license text.

The Pattern Keeper edition has the chart, the thread key and the terms of use page. Every page of
every edition keeps the "Copyright ©2026 QuietCrossStitch" footer.

**Shop & license** (sidebar) holds the shop name, the license text, the "Let's connect" text and
the sample watermark text, for all charts. Write `{shop}` where the shop name should go. Saving
remakes the PDFs of every saved chart. The settings are in `storage\settings.json` and in backups.

### Before you download: the checklist

Under *3. Download* on a chart there is a short checklist: title, shop name, license page on/off,
watermark choice, copyright footer, step-by-step guide on/off, and colours checked. Tick every
item and press **Confirm checklist**, or press **Skip for now**; the download buttons appear
after that. The checklist is saved with the chart (Previous work shows "Checklist confirmed",
"skipped" or "not done"). Rebuilding the chart asks you to check the colours again.

### Free sample PDFs (watermark)

The watermark is **off** by default. Switch it on in the checklist to make sample PDFs: every
page then gets a light diagonal "FREE SAMPLE · <shop name>" text and the files are named
`..._SAMPLE.pdf`. Switch it off again to get the full, clean PDFs for selling.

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
