# Tasks

## Phase 0: Foundation (done 2026-12-05)

- [x] Inspect working directory (was empty)
- [x] Folder structure: `backend/`, `frontend/`, `scripts/`, `storage/` (ignored)
- [x] Git repository initialised on `main`
- [x] Next.js 16 + React 19 + TypeScript + Tailwind 4 frontend with studio shell
- [x] FastAPI backend with settings, logging, error handler, CORS
- [x] SQLite via SQLAlchemy 2.1, Alembic migration `0001` (projects table)
- [x] `/api/health` and `/api/system/status`
- [x] Docs: README, ARCHITECTURE, ROADMAP, TASKS, CHANGELOG, TESTING, .env.example, .gitignore
- [x] Scripts: `setup.ps1`, `dev.ps1`, `test.ps1`
- [x] Verified both servers start and the health endpoint responds
- [x] Backend tests, lint; frontend typecheck, lint, build

## Cross stitch module (done 2026-12-05, awaiting review)

- [x] `app/modules/cross_stitch/` package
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
- [x] Cross Stitch page (upload, settings, chart preview, thread key, sizes, checks, downloads)
- [x] 27 new backend tests; full test script green

Not done yet (next steps, need approval):
- [ ] Test the PK PDF inside the real Pattern Keeper app (cannot be done from here)
- [ ] Backstitch, fractional stitches, French knots, beads
- [ ] Editing the chart by hand (change a cell / swap a thread)
- [ ] Anchor and other thread brands
- [ ] Licence page
- [x] Saved charts (done as project folders, v0.4.0)
- [ ] Frontend component and browser tests (Vitest / Playwright)

## Cross stitch only (done 2026-12-06)

- [x] Removed crochet placeholder pages (Design Studio, Pattern Writer, Validation, PDF Builder, Quality Control) and Settings
- [x] Removed AI provider interfaces, provider settings and empty service packages
- [x] Renamed to Threadelle Cross Stitch (UI, API, docs); version 0.3.0
- [x] New theme: Aida cloth background, navy text, floss red accent, cross stitch logo
- [x] New home page with a "Make a new chart" button
- [x] Crochet plans saved for the separate crochet app

## Previous work and backups (done 2026-12-07, v0.4.0)

- [x] Every chart saved automatically as a project folder with its three PDFs
- [x] Previous work page: search, newest first, thumbnails, paging, PDF + zip downloads
- [x] Open to re-edit (new settings or picture), rename, delete to trash
- [x] Download all / restore from zip, automatic daily backup folder
- [x] Tests (15 new) and README backup section

## Public website (planned, needs approval)

- [ ] Login
- [ ] Cloud file storage instead of `storage/`
- [ ] PostgreSQL
- [ ] Deploy frontend (Vercel) and backend (Railway or Render), CORS and env settings

## Backlog

- Backend start/stop handled by a single command window instead of two
- Optional pnpm/uv lockfiles for reproducible installs
