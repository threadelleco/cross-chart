"""Cross stitch calculators: finished size, fabric, needle and thread estimates."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.modules.cross_stitch.model import Pattern

CM_PER_IN = 2.54
FABRIC_COUNTS = (11, 14, 16, 18)

# Thread estimate model (documented so the numbers can be checked):
# one full cross on fabric of count c uses about (2*sqrt(2) + 2) / c inches of
# each strand (two diagonals on the front plus travel on the back), plus 40 %
# for starting, ending and waste. A DMC skein is 8 m (about 315 in) of 6 strands.
SKEIN_LENGTH_IN = 8 * 100 / CM_PER_IN
SKEIN_STRANDS = 6
PER_STITCH_FACTOR = 2 * math.sqrt(2) + 2
WASTE = 1.4


@dataclass(frozen=True)
class Size:
    width_in: float
    height_in: float

    @property
    def width_cm(self) -> float:
        return self.width_in * CM_PER_IN

    @property
    def height_cm(self) -> float:
        return self.height_in * CM_PER_IN

    def text(self) -> str:
        return (
            f'{self.width_in:.1f} × {self.height_in:.1f} in  '
            f"({self.width_cm:.1f} × {self.height_cm:.1f} cm)"
        )


def finished_size(width: int, height: int, count: int) -> Size:
    return Size(width / count, height / count)


def fabric_cut_size(width: int, height: int, count: int, margin_in: float) -> Size:
    s = finished_size(width, height, count)
    return Size(s.width_in + 2 * margin_in, s.height_in + 2 * margin_in)


def needle_for(count: int) -> str:
    if count <= 11:
        return "Tapestry needle size 22"
    if count <= 14:
        return "Tapestry needle size 24"
    return "Tapestry needle size 26"


def stitches_per_skein(count: int, strands: int) -> float:
    per_stitch_in = PER_STITCH_FACTOR / count * strands * WASTE
    return SKEIN_LENGTH_IN * SKEIN_STRANDS / per_stitch_in


def skeins_needed(stitches: int, count: int, strands: int) -> int:
    if stitches <= 0:
        return 0
    return max(1, math.ceil(stitches / stitches_per_skein(count, strands)))


def summary(p: Pattern) -> dict:
    i = p.info
    return {
        "width": p.width,
        "height": p.height,
        "colours": len(p.palette),
        "stitches": p.stitched_cells,
        "empty_cells": p.width * p.height - p.stitched_cells,
        "finished_sizes": {
            str(c): {
                "width_in": round(finished_size(p.width, p.height, c).width_in, 2),
                "height_in": round(finished_size(p.width, p.height, c).height_in, 2),
            }
            for c in FABRIC_COUNTS
        },
        "fabric_cut": {
            "count": i.fabric_count,
            "width_in": round(fabric_cut_size(p.width, p.height, i.fabric_count, i.margin_in).width_in, 2),
            "height_in": round(fabric_cut_size(p.width, p.height, i.fabric_count, i.margin_in).height_in, 2),
            "margin_in": i.margin_in,
        },
        "skeins": {e.thread.code: skeins_needed(e.count, i.fabric_count, i.strands) for e in p.palette},
    }


# Skill level, worked out from the chart so the guide page can say it honestly.
# "Confetti" stitches are single stitches with no same-colour neighbour (up/down/left/right);
# lots of them mean many thread starts and stops, which is the main thing that makes a chart hard.
def confetti_share(p: Pattern) -> float:
    if not p.stitched_cells:
        return 0.0
    lonely = 0
    g, w, h = p.grid, p.width, p.height
    for r in range(h):
        row = g[r]
        for c in range(w):
            v = row[c]
            if v < 0:
                continue
            if (c > 0 and row[c - 1] == v) or (c + 1 < w and row[c + 1] == v) \
                    or (r > 0 and g[r - 1][c] == v) or (r + 1 < h and g[r + 1][c] == v):
                continue
            lonely += 1
    return lonely / p.stitched_cells


def skill_level(p: Pattern) -> tuple[str, str]:
    """("Beginner" | "Intermediate" | "Advanced", short reason)."""
    colours, stitches, confetti = len(p.palette), p.stitched_cells, confetti_share(p)
    why = f"{colours} colours, {stitches:,} stitches, {confetti:.0%} single 'confetti' stitches"
    if colours > 30 or stitches > 40_000 or confetti > 0.15:
        return "Advanced", why
    if colours <= 10 and stitches <= 6_000 and confetti < 0.05:
        return "Beginner", why
    return "Intermediate", why
