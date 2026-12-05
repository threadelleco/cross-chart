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
