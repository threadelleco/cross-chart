"""Checks that must pass before a cross stitch pattern is exported."""

from __future__ import annotations

from dataclasses import dataclass

from app.modules.cross_stitch.layout import ChartPage
from app.modules.cross_stitch.model import EMPTY, Pattern


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    message: str


class ValidationError(ValueError):
    def __init__(self, failed: list[Check]):
        super().__init__("; ".join(f"{c.name}: {c.message}" for c in failed))
        self.failed = failed


def check_pattern(p: Pattern, pages: list[ChartPage] | None = None, glyphs: set[str] | None = None) -> list[Check]:
    checks: list[Check] = []

    dims_ok = len(p.grid) == p.height and all(len(r) == p.width for r in p.grid)
    checks.append(Check("grid_size", dims_ok, f"grid is {p.width} × {p.height}" if dims_ok else "grid size mismatch"))

    bad = sum(1 for r in p.grid for v in r if v != EMPTY and not 0 <= v < len(p.palette))
    checks.append(Check("cell_values", bad == 0, "every cell uses a palette colour" if not bad else f"{bad} bad cells"))
    if not dims_ok or bad:
        return checks

    counts = [0] * len(p.palette)
    for r in p.grid:
        for v in r:
            if v != EMPTY:
                counts[v] += 1
    stored = [e.count for e in p.palette]
    checks.append(
        Check("stitch_counts", counts == stored and sum(counts) == p.stitched_cells,
              f"legend total {sum(stored)} = {p.stitched_cells} stitched cells" if counts == stored
              else "legend counts do not match the grid")
    )
    unused = [e.thread.label for e, n in zip(p.palette, counts, strict=True) if n == 0]
    checks.append(Check("no_unused_colours", not unused, "every legend colour is used" if not unused
                        else f"unused: {', '.join(unused)}"))

    symbols = [e.symbol for e in p.palette]
    sym_ok = len(set(symbols)) == len(symbols) and all(len(s) == 1 and not s.isspace() for s in symbols)
    checks.append(Check("unique_symbols", sym_ok, "each colour has its own symbol" if sym_ok else "duplicate symbols"))

    codes = [e.thread.label for e in p.palette]
    checks.append(Check("unique_threads", len(set(codes)) == len(codes),
                        "each thread appears once" if len(set(codes)) == len(codes) else "duplicate threads"))

    if glyphs is not None:
        missing = [s for s in symbols if s not in glyphs]
        checks.append(Check("symbols_in_font", not missing, "all symbols exist in the chart font" if not missing
                            else f"missing glyphs: {''.join(missing)}"))

    if pages is not None:
        covered = [[False] * p.width for _ in range(p.height)]
        for pg in pages:
            for r in range(pg.rows[0] - 1, pg.rows[1]):
                for c in range(pg.cols[0] - 1, pg.cols[1]):
                    covered[r][c] = True
        holes = sum(1 for r in covered for v in r if not v)
        checks.append(Check("page_coverage", holes == 0, f"all cells appear on {len(pages)} chart page(s)" if not holes
                            else f"{holes} cells on no page"))
    return checks


def require_valid(p: Pattern, **kw) -> list[Check]:
    checks = check_pattern(p, **kw)
    failed = [c for c in checks if not c.ok]
    if failed:
        raise ValidationError(failed)
    return checks
