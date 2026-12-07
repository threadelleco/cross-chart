# Changelog

## [Unreleased]

### Added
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
