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

### Cross stitch module (`test_cross_stitch_*.py`)

Test images use exact DMC colours, so the expected threads and counts are known in advance.

| Area | What is checked |
|------|-----------------|
| DMC data | 454 unique colours load; corrected values (e.g. 309) are present |
| Colour matching | Exact DMC colours match their own thread (310, 321, White) |
| Image to grid | Exact stitch counts (600/600/600), aspect ratio, same result every run, transparent pixels become blank cells, max colours respected, rare-colour merge, bad files and sizes rejected |
| Calculators | Finished size matches the reference maths (139 × 200 at 14 ct = 9.93 × 14.29 in), cut size, skein estimate range and rounding |
| Layout | Page split with overlap covers every cell; reference split without overlap reproduced (1-56, 57-112, 113-139) |
| Validation | Wrong counts and duplicate symbols are caught; JSON round-trip is lossless |
| Colour / BW PDF | 139 × 200 test chart gives 12 pages: cover, instructions + page map, 9 chart pages, thread key; overlap ranges in headers; all threads in key |
| BW purity | No colour operators or colour images (`pdf/purity.py`), and every rendered BW page has no coloured pixels |
| Pattern Keeper PDF | 2 pages, chart page larger than the chart, every symbol extractable as text at least as often as its stitch count, symbols and DMC codes in the key |
| Fonts | Every font in every PDF is embedded |
| Options | US Letter size, overlap 0, single-page chart, 44+ colour key spanning two pages |
| API | Upload, read, preview, all three PDF downloads with file names, files saved in storage, 404/422 for bad ids, files, sizes, profiles and overlap |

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

## Cross stitch results (2026-12-05)

- Backend: 36 passed (9 Phase 0 + 27 cross stitch), ruff clean.
- Frontend: typecheck clean, ESLint clean, production build succeeded (`/cross-stitch` route added).
- Manual, with both servers running: on http://localhost:3000/cross-stitch a 600 × 500 px flower PNG
  was uploaded (100 stitches wide, 20 colours max). The page showed the chart, thread key, sizes and
  all checks passing. Through the API the same image at 150 stitches gave Colour, BW and PK PDFs
  (HTTP 200, also US Letter). Pages were rendered to images and checked by eye: cover, instructions,
  page map, chart pages with overlap line and numbers, thread key.
- Found and fixed during manual testing: Pillow median cut merged small but distinct areas (a brown
  flower centre came out green). Replaced with weighted k-means in Lab; the brown is now DMC 779.
- Not tested: opening the PK file in the Pattern Keeper app; printing on paper.
