# Development roadmap

Each phase is implemented, run, tested and documented before the next one starts.
A phase starts only after explicit approval.

| Phase | Scope | Status |
|-------|-------|--------|
| 0 | Foundation: repo, Next.js shell, FastAPI, SQLite + Alembic, docs, scripts, tests | **Done (2026-12-05)** |
| 1-CS | Cross stitch module (approved 2026-12-05 after the reference analysis): image to DMC chart, thread key, counts, sizes, skein estimates, validation, Colour / BW / Pattern Keeper PDFs | **Done (2026-12-05), awaiting review** |
| 1 | Projects and storage: create/list/search/edit projects, categories, status, version history, local file storage, real dashboard | Not started |
| 2 | AI Design Studio: first image + text provider adapters, settings screen, text-to-image, reference-to-image, reference editing with preservation options, variations, image history, Pillow/OpenCV processing | Not started |
| 3 | Pattern Writer: structured pattern model, all six categories, US terms with UK conversion, materials, gauge, abbreviations, rounds/rows, stitch counts, assembly | Not started |
| 4 | Validation Engine: stitch-count maths, increase/decrease and repeat checks, missing rounds, structural consistency, uncertainty warnings | Not started |
| 5 | PDF Builder (ReportLab): cover, materials, instructions, images, diagrams, copyright, page numbers, export | Not started |
| 6 | Quality Control: image and pattern review, missing-info detection, approval workflow, revision history | Not started |
| 7 | Desktop packaging with Tauri | Not started |
| 8 | Optional cloud: PostgreSQL, accounts, remote storage | Not started |
