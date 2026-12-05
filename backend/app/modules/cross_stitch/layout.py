"""Splitting a chart over printed pages, with repeated (overlap) rows/columns."""

from __future__ import annotations

from dataclasses import dataclass


def split(total: int, per_page: int, overlap: int) -> list[tuple[int, int]]:
    """1-based inclusive ranges covering 1..total; neighbours share ``overlap`` lines."""
    if per_page < 1 or total < 1:
        raise ValueError("per_page and total must be positive")
    overlap = max(0, min(overlap, per_page - 1))
    ranges, start = [], 1
    while True:
        end = min(start + per_page - 1, total)
        ranges.append((start, end))
        if end == total:
            return ranges
        start = end - overlap + 1


@dataclass(frozen=True)
class ChartPage:
    number: int          # 1-based chart page number
    page_col: int        # position in the page map (1-based)
    page_row: int
    cols: tuple[int, int]
    rows: tuple[int, int]
    overlap_left: int    # columns at the left repeated from the page on the left
    overlap_top: int     # rows at the top repeated from the page above


def plan_pages(width: int, height: int, cols_per_page: int, rows_per_page: int, overlap: int) -> list[ChartPage]:
    col_ranges = split(width, cols_per_page, overlap)
    row_ranges = split(height, rows_per_page, overlap)
    pages, n = [], 0
    for pr, rows in enumerate(row_ranges, 1):
        for pc, cols in enumerate(col_ranges, 1):
            n += 1
            left = col_ranges[pc - 2][1] - cols[0] + 1 if pc > 1 else 0
            top = row_ranges[pr - 2][1] - rows[0] + 1 if pr > 1 else 0
            pages.append(ChartPage(n, pc, pr, cols, rows, max(0, left), max(0, top)))
    return pages
