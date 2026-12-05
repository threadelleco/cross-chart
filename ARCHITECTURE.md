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
