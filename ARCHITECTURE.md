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
   providers/    AI adapter interfaces + registry (provider-independent)
   modules/      pattern-type modules (own model, calculators, validators, exports)
     cross_stitch/   grid charts: image -> Pattern JSON -> Colour / BW / PK PDFs
   services/     engines: imaging, patterns, validation, pdf, storage
        |
        v
 storage/  (local disk)  threadelle.db, images, PDFs, uploads, logs
```

## Principles

- **Local-first.** All data and generated files live in `storage/` on the user's PC by default
  (`THREADELLE_STORAGE_DIR` overrides the location).
- **Secrets stay server-side.** Keys are `SecretStr` in `app/core/config.py`. `/api/system/status`
  reports only `api_key_present` booleans. The frontend only knows `NEXT_PUBLIC_API_BASE_URL`.
- **Provider-independent AI.** `app/providers/base.py` defines `ImageProvider` and `TextProvider`.
  Concrete vendors register in `app/providers/registry.py`. With no adapter or key configured,
  lookups raise `ProviderNotConfiguredError`; nothing is ever simulated.
- **PostgreSQL-ready.** The database URL is configurable. Models use portable types, non-native
  enums, UUID string keys, and a constraint naming convention; Alembic runs in batch mode so the
  same migrations work on SQLite and PostgreSQL.
- **Modular engines.** Each engine in `app/services/` is independent and testable on its own.
- **One module per pattern type.** `app/modules/<type>/` owns its data model, calculators,
  validators and export profiles. Modules never import each other, so cross stitch logic can
  never leak into crochet logic. The pattern data (JSON) is the source of truth; PDFs are always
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
Files: `storage/cross_stitch/<id>/pattern.json`, `source.png`, `preview.png`, `exports/*.pdf`.
Patterns are not in the database yet; that comes with the Projects phase.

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

### API (Phase 0)

- `GET /api/health` → `{status, app, version, environment, database, time}`; 503 if the database fails.
- `GET /api/system/status` → database backend and per-provider status (no secrets).
- `GET /docs` → interactive OpenAPI docs.

## Frontend

Next.js 16 App Router, React 19, TypeScript, Tailwind CSS 4.

| Path | Purpose |
|------|---------|
| `src/app/layout.tsx` | Studio shell: sidebar + main area, Fraunces (display) and Geist (UI) fonts |
| `src/app/page.tsx` | Dashboard: projects area, categories, module cards, live system panel |
| `src/app/<module>/page.tsx` | Planned-module pages (honest "not built yet") |
| `src/app/settings/page.tsx` | Provider configuration status and instructions |
| `src/lib/api.ts` | Typed client for the backend |
| `src/lib/modules.ts` | Module list, phases and planned scope |
| `src/components/` | Sidebar, BackendBadge (live health), SystemPanel, ModulePlaceholder |

## Desktop and cloud later

- **Tauri** (planned): wraps the Next.js UI and launches the backend as a sidecar.
- **Cloud** (optional, planned): swap SQLite for PostgreSQL via `THREADELLE_DATABASE_URL` and
  move `storage/` behind the storage service interface.

## Windows note

Windows Smart App Control on the development PC blocks SQLAlchemy's unsigned compiled speedups.
`scripts/setup.ps1` detects this and reinstalls SQLAlchemy as pure Python. Behaviour is identical;
only some ORM operations are slightly slower.
