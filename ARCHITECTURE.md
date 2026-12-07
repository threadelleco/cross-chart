# Architecture

## Overview

```
 Browser (Next.js UI, localhost:3000)
        |  JSON over HTTP (no secrets)
        v
 FastAPI backend (localhost:8000)
   api/          HTTP routes
   core/         settings (.env), logging
   db/ models/   SQLAlchemy 2.x, Alembic migrations
   modules/      pattern-type modules (own model, calculators, validators, exports)
     cross_stitch/   grid charts: image -> Pattern JSON -> Colour / BW / PK PDFs
        |
        v
 storage/  (local disk)  threadelle.db, images, PDFs, uploads, logs
```

## Principles

- **Local-first.** All data and generated files live in `storage/` on the user's PC by default
  (`THREADELLE_STORAGE_DIR` overrides the location).
- **Settings stay server-side.** `.env` is read only by the backend. The frontend only knows
  `NEXT_PUBLIC_API_BASE_URL`.
- **PostgreSQL-ready.** The database URL is configurable. Models use portable types, non-native
  enums, UUID string keys, and a constraint naming convention; Alembic runs in batch mode so the
  same migrations work on SQLite and PostgreSQL.
- **One module per pattern type.** `app/modules/<type>/` owns its data model, calculators,
  validators and export profiles. The pattern data (JSON) is the source of truth; PDFs are always
  regenerated from it.

## Cross stitch module (`app/modules/cross_stitch/`)

| File | Purpose |
|------|---------|
| `model.py` | `Pattern` (grid of palette indexes, `-1` = blank), `PaletteEntry`, `Thread`, `PatternInfo`; JSON round-trip |
| `data/dmc_floss.csv` | 454 DMC colours with approximate RGB (MIT source, see `data/NOTICE.md`) |
| `threads.py` | DMC table, sRGB to CIE Lab, nearest-thread matching |
| `quantize.py` | Safe image loading, resize, transparency to blank cells, weighted k-means in Lab, DMC matching, rare-colour merge, preview image |
| `symbols.py` | 72 distinct symbols (look-alikes removed); max 60 colours |
| `calc.py` | Finished size (11/14/16/18 ct), fabric cut size with margins, needle, skein estimate (formula documented in the file) |
| `layout.py` | Page split with overlap, page plan for the page map |
| `validate.py` | Pre-export checks: grid size, cell values, counts, unused colours, unique symbols/threads, glyphs in font, page coverage |
| `pdf/render.py` | Export profiles `colour`, `bw`, `pk` drawn from the same Pattern |
| `pdf/fonts.py` | Embedded Bitstream Vera fonts (shipped with ReportLab); symbols are real text |
| `pdf/purity.py` | Proves a PDF has no colour (content-stream colours and image colour spaces); BW and PK exports fail if it finds any |

API (`app/api/cross_stitch.py`): `GET /api/cross-stitch/options`, `POST /api/cross-stitch/patterns`
(multipart upload), `GET /api/cross-stitch/patterns/{id}`, `GET .../{id}/preview.png`,
`GET .../{id}/pdf/{colour|bw|pk}?page_size=A4|LETTER&overlap=0-5`.
Files: `storage/cross_stitch/<id>/pattern.json`, `project.json`, `source.png`, `preview.png`,
`thumb.png`, `exports/*.pdf`.

## Projects library and backups (`app/projects/`, `app/api/projects.py`)

Every chart is a project: one folder per chart (layout above), written with atomic
temp-file-then-rename writes. Plain folders (not database rows) keep backup and restore a matter
of zipping and unzipping. `project.json` holds created/updated times, the build settings
(width, max colours, merge), the PDF settings (page size, overlap), a `revision` counter and a
small summary used by the list, so listing hundreds of charts never reads the big grids.

- After a chart is made or changed, the three PDFs are saved in the background
  (`store.make_all_pdfs`). Anything the PDFs show (title, chart, page size) clears `exports/` and
  raises `revision`; a PDF finished for an older revision is discarded. A missing PDF is made on
  download.
- Delete moves the folder to `storage/cross_stitch_trash/`.
- `backup.write_zip` puts every project into one zip (`projects/<id>/...` + `threadelle-backup.json`).
  `backup.auto_backup` refreshes `threadelle-projects-YYYY-MM-DD.zip` in `THREADELLE_BACKUP_DIR`
  at start-up and ~30 s after changes (bursts share one run) and keeps the newest
  `THREADELLE_BACKUP_KEEP`. `backup.import_zip` restores only projects that are missing, checks
  every entry name against a strict pattern (no path tricks) and every `pattern.json`.

API: `GET /api/projects?q=&offset=&limit=` (newest first), `GET/PATCH/DELETE /api/projects/{id}`,
`POST /api/projects/{id}/rebuild` (re-edit, optional new picture), `GET .../{id}/thumb.png`,
`.../source.png`, `.../pdf/{colour|bw|pk}`, `.../pdfs.zip`, `GET /api/projects/export.zip`,
`POST /api/projects/import`, `GET/POST /api/projects/backups`.
The `projects` database table from Phase 0 is still unused.

## Backend

| Path | Purpose |
|------|---------|
| `app/main.py` | App factory: CORS, routes, global error handler, logging |
| `app/core/config.py` | `Settings` from env / `.env` |
| `app/core/logging.py` | Console + rotating file log at `storage/logs/backend.log` |
| `app/db/base.py`, `session.py` | Declarative base, engine (SQLite pragmas: foreign keys, WAL), `get_db` |
| `app/models/project.py` | `projects` table (first model) |
| `app/api/routes.py` | `GET /api/health`, `GET /api/system/status` |
| `alembic/` | Migrations (`0001` creates `projects`) |

### API

- `GET /api/health` → `{status, app, version, environment, database, time}`; 503 if the database fails.
- `GET /api/system/status` → version and database backend (no secrets).
- `GET /docs` → interactive OpenAPI docs.

## Frontend

Next.js 16 App Router, React 19, TypeScript, Tailwind CSS 4.

| Path | Purpose |
|------|---------|
| `src/app/layout.tsx` | App shell: sidebar + main area, Fraunces (display) and Geist (UI) fonts |
| `src/app/globals.css` | Theme colours (Aida, ink, floss red, fern green) and the Aida grid background |
| `src/app/page.tsx` | Home: introduction, "Make a new chart" button, live system panel |
| `src/app/cross-stitch/page.tsx` | Chart maker: upload, settings, preview, thread key, checks, PDF downloads |
| `src/lib/api.ts` | Typed client for the backend |
| `src/components/` | Sidebar, StitchMark (logo), BackendBadge (live health), SystemPanel |

## Website later

Planned: frontend on Vercel, backend on Railway or Render, PostgreSQL via
`THREADELLE_DATABASE_URL`, cloud file storage instead of `storage/`, and a login.

## Windows note

Windows Smart App Control on the development PC blocks SQLAlchemy's unsigned compiled speedups.
`scripts/setup.ps1` detects this and reinstalls SQLAlchemy as pure Python. Behaviour is identical;
only some ORM operations are slightly slower.
