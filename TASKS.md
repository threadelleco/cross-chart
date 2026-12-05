# Tasks

## Phase 0: Foundation (done 2026-12-05)

- [x] Inspect working directory (was empty)
- [x] Folder structure: `backend/`, `frontend/`, `scripts/`, `storage/` (ignored)
- [x] Git repository initialised on `main`
- [x] Next.js 16 + React 19 + TypeScript + Tailwind 4 frontend with studio shell
- [x] FastAPI backend with settings, logging, error handler, CORS
- [x] SQLite via SQLAlchemy 2.1, Alembic migration `0001` (projects table)
- [x] Provider-independent AI interfaces (no vendor adapters yet)
- [x] `/api/health` and `/api/system/status`
- [x] Docs: README, ARCHITECTURE, ROADMAP, TASKS, CHANGELOG, TESTING, .env.example, .gitignore
- [x] Scripts: `setup.ps1`, `dev.ps1`, `test.ps1`
- [x] Verified both servers start and the health endpoint responds
- [x] Backend tests, lint; frontend typecheck, lint, build

## Cross stitch module (done 2026-12-05, awaiting review)

- [x] Separate `app/modules/cross_stitch/` package (no shared code with crochet)
- [x] DMC colour table (454 colours, MIT licensed source, documented corrections)
- [x] Image to grid: safe upload, resize, transparency, k-means in Lab, DMC matching, rare-colour merge
- [x] Thread key with symbols, stitch counts, strands, skein estimates
- [x] Finished size for 11/14/16/18 count, fabric cut size with margins, needle size
- [x] Validation before every export
- [x] Colour PDF: cover, materials + instructions + page map, chart pages with overlap, thread key
- [x] Black & white PDF: greyscale cover, symbol chart, shaded overlap, grey dominant symbol, automatic no-colour check
- [x] Pattern Keeper PDF: whole chart on one page, symbols as embedded-font text, thread key pages
- [x] A4 and US Letter; overlap 0-5
- [x] API routes and file storage under `storage/cross_stitch/`
- [x] Cross Stitch page in the studio (upload, settings, chart preview, thread key, sizes, checks, downloads)
- [x] 27 new backend tests; full test script green

Not done yet (next steps, need approval):
- [ ] Test the PK PDF inside the real Pattern Keeper app (cannot be done from here)
- [ ] Backstitch, fractional stitches, French knots, beads
- [ ] Editing the chart by hand (change a cell / swap a thread)
- [ ] Anchor and other thread brands
- [ ] Logo / branding and licence page
- [ ] Save patterns as Projects in the database (Phase 1)
- [ ] Frontend component and browser tests (Vitest / Playwright)

## Phase 1: Projects and storage (awaiting approval)

- [ ] Project CRUD API + schemas
- [ ] Project search and category/status filters
- [ ] Version history table
- [ ] Local storage service for uploads and generated files
- [ ] Dashboard wired to real projects; New project flow
- [ ] Frontend component tests (Vitest) and browser smoke test (Playwright)

## Backlog

- Backend start/stop handled by a single command window instead of two
- Optional pnpm/uv lockfiles for reproducible installs
