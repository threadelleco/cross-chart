# Changelog

## [Unreleased]

## [0.5.0] - 2026-12-07 - Selling-ready PDFs

### Added
- **Step-by-step guide** page(s) in the Colour and Black & white PDFs, written from the chart:
  skill level, finished size on every fabric count, materials, reading the chart, numbered
  stitching steps, finishing touches, care, "Let's connect".
- **Terms of use** (license) page at the end of every edition: personal use only, no copying,
  sharing or reselling; finished items may be sold with credit to the shop.
- **Shop & license** settings page (`/settings`, `GET/PUT /api/settings/publishing`): shop name,
  license text, "Let's connect" text, watermark text (`{shop}` is filled in). Saved in
  `storage/settings.json`, included in backups; saving remakes every saved chart's PDFs.
- Optional **sample watermark** per chart (off by default): light diagonal text on every page,
  files named `*_SAMPLE.pdf`.
- **Pre-export checklist** per chart, saved in `project.json`: confirm (all items ticked) or skip
  to unlock downloads. Per-chart switches for guide, license page and watermark
  (`PATCH /api/projects/{id}` with `export` / `checklist`).
- `calc.skill_level` and `calc.confetti_share`; 15 new backend tests.

## [0.4.0] - 2026-12-07 - Previous work and backups

### Added
- **Previous work** page (sidebar, under Home): every chart is saved automatically as a project
  with its Colour, Black & white and Pattern Keeper PDFs. Search, newest first, thumbnails,
  "Show more" paging, download each PDF or all three as a zip, open to re-edit, rename, delete
  (to `storage/cross_stitch_trash/`).
- Re-editing: an opened chart can be rebuilt with new settings or a new picture and keeps its
  place; its PDFs are remade automatically.
- Backups: download all charts as one zip, restore from a zip (adds only missing charts), and an
  automatic daily backup zip in `Documents\Threadelle Backups` (`THREADELLE_BACKUP_DIR`,
  `THREADELLE_BACKUP_KEEP`).
- `app/projects/` (store and backup) and `/api/projects` routes; 15 new backend tests.

### Changed
- `GET /api/cross-stitch/patterns/{id}/pdf/...` now serves the saved PDF; a different page size or
  overlap becomes the chart's saved setting.

### Earlier unreleased
- Every page of every exported PDF (Colour, Black & white, Pattern Keeper) now shows a small,
  centred "Copyright ©2026 QuietCrossStitch" line at the bottom. The text lives in one constant,
  `COPYRIGHT_NOTICE` in `backend/app/modules/cross_stitch/pdf/render.py`.

## [0.3.0] - 2026-12-06 - Threadelle Cross Stitch

### Changed
- The app is now cross stitch only and is named Threadelle Cross Stitch. Crochet tools become a
  separate app with their own repository.
- New theme: Aida cloth background with a faint grid, navy text, floss red accent, fern green for
  passed checks, and a cross stitch logo.
- New home page that leads to the chart maker; sidebar has Home and New chart.
- `/api/system/status` no longer reports AI providers.

### Removed
- Crochet placeholder pages (Design Studio, Pattern Writer, Validation, PDF Builder, Quality
  Control) and the Settings page.
- AI provider interfaces and `THREADELLE_IMAGE_*` / `THREADELLE_TEXT_*` settings.
- Empty `app/services/` packages.

## [0.2.0] - 2026-12-05 - Cross stitch module

### Added
- `app/modules/cross_stitch/`: image to counted cross stitch chart with DMC threads (deterministic
  colour reduction, no AI), stitch counts, finished/fabric sizes, needle and skein estimates,
  validation before export.
- Three PDF editions from one pattern: Colour, Black & white, Pattern Keeper. Fixes from the
  reference analysis: page overlap with dashed boundary, page map, materials and instructions
  page, fabric cut size with margins, skein estimates, truly colour-free BW edition (checked
  automatically), black centre markers in BW, grey dominant symbol, embedded fonts.
- Cross stitch API routes and Cross Stitch studio page.
- Dependencies: Pillow, NumPy, ReportLab, pypdf, python-multipart (runtime); PyMuPDF (tests).
- DMC colour data from the MIT-licensed `dmc` dataset (see `data/NOTICE.md`).

### Notes
- Backstitch is not generated (an image has no backstitch lines); the PDFs say so.
- The Pattern Keeper file follows the reference layout but is not yet tested in the app itself.

## [0.1.0] - 2026-12-05 - Phase 0 foundation

### Added
- Next.js 16 studio shell: sidebar navigation, dashboard, planned-module pages, settings page,
  live backend status indicator.
- FastAPI backend: `/api/health` (checks the database), `/api/system/status` (provider status
  without secrets), OpenAPI docs, logging to `storage/logs`, global error handler, CORS.
- SQLite database through SQLAlchemy 2.1 and Alembic; first migration creates `projects`.
- Provider-independent AI adapter interfaces and registry (no vendors yet).
- Setup, dev and test PowerShell scripts.
- Project documentation and `.env.example`.

### Notes
- SQLAlchemy is installed as pure Python on PCs where Windows Smart App Control blocks its
  compiled extensions.
