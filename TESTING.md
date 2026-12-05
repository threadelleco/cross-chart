# Testing

Run everything:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\test.ps1
```

## Backend (pytest, in `backend/tests`)

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest
```

Tests use a temporary storage folder and SQLite file, never `storage/`.

| Test | Checks |
|------|--------|
| `test_health.py::test_health_ok` | `/api/health` returns 200 with database `ok` |
| `test_health.py::test_root_points_to_health` | `/` links to the health endpoint |
| `test_health.py::test_cors_allows_frontend_origin` | CORS header for `http://localhost:3000` |
| `test_health.py::test_system_status_never_exposes_secrets` | A configured key value never appears in the API response |
| `test_database.py::test_alembic_upgrade_creates_tables` | `alembic upgrade head` creates `projects` on a fresh database |
| `test_database.py::test_project_model_roundtrip` | Project insert/read with defaults |
| `test_providers.py::test_unconfigured_providers_raise_instead_of_faking` | No provider means an error, not a fake result |

Lint: `.\.venv\Scripts\python.exe -m ruff check app tests`

## Frontend (in `frontend/`)

- Typecheck: `npx next typegen; npx tsc --noEmit` (typegen creates the route types tsc needs)
- Lint: `npm run lint`
- Production build: `npm run build`

Component tests (Vitest) and a browser smoke test (Playwright) are planned for Phase 1.

## Manual smoke test

1. `scripts\dev.ps1`
2. Open http://localhost:8000/api/health → `"status": "ok"`, `"database": "ok"`.
3. Open http://localhost:3000 → sidebar shows "Backend online · v0.1.0"; System panel shows
   API Online, Database sqlite · ok, Image AI / Text AI "Not configured".
4. Stop the backend → the badge turns to "Backend offline" within 15 seconds.

## Phase 0 results (2026-12-05)

- Backend: 9 passed (pytest), ruff clean.
- Frontend: typecheck clean, ESLint clean, production build succeeded (8 routes).
- `scripts\setup.ps1` and `scripts\dev.ps1` run end to end; `/api/health` returned
  `{"status":"ok","database":"ok"}` and http://localhost:3000 returned 200.
- Manual: dashboard, settings and a module page checked in a browser; "Backend offline" message
  confirmed after stopping the backend.
