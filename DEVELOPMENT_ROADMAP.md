# Development roadmap

Each phase is implemented, run, tested and documented before the next one starts.
A phase starts only after explicit approval.

Threadelle Cross Stitch is a cross-stitch-only app. Crochet tools moved to a separate app with
their own repository (decided 2026-12-06).

| Phase | Scope | Status |
|-------|-------|--------|
| 0 | Foundation: repo, Next.js shell, FastAPI, SQLite + Alembic, docs, scripts, tests | **Done (2026-12-05)** |
| 1 | Cross stitch engine: image to DMC chart, thread key, counts, sizes, skein estimates, validation, Colour / BW / Pattern Keeper PDFs | **Done (2026-12-05)** |
| 1.1 | Cross stitch only: crochet placeholders removed, Threadelle Cross Stitch name and theme | **Done (2026-12-06)** |
| 2 | Public website: login, cloud file storage, PostgreSQL, deploy (Vercel frontend, Railway/Render backend), CORS and env settings | Planned, needs approval |
| 3 | Saved charts: list, search and reopen past charts | Not started |
| 4 | Chart editing and more stitch types: change cells, swap threads, backstitch, fractional stitches, Anchor threads | Not started |
