"""Thread colour library (DMC) and perceptual colour matching.

Colours are matched in CIE L*a*b* (D65) using CIE76 distance, which is close
to how different two colours look, unlike plain RGB distance.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.modules.cross_stitch.model import Thread

DATA_DIR = Path(__file__).resolve().parent / "data"
DMC_CSV = DATA_DIR / "dmc_floss.csv"


@lru_cache
def dmc_threads() -> tuple[Thread, ...]:
    with DMC_CSV.open(newline="", encoding="utf-8") as f:
        return tuple(
            Thread("DMC", r["code"], r["name"], (int(r["r"]), int(r["g"]), int(r["b"]))) for r in csv.DictReader(f)
        )


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """(..., 3) uint8/float sRGB -> (..., 3) float Lab."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array(
        [[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]]
    )
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    eps, kappa = 216 / 24389, 24389 / 27
    f = np.where(xyz > eps, np.cbrt(xyz), (kappa * xyz + 16) / 116)
    lab = np.empty_like(f)
    lab[..., 0] = 116 * f[..., 1] - 16
    lab[..., 1] = 500 * (f[..., 0] - f[..., 1])
    lab[..., 2] = 200 * (f[..., 1] - f[..., 2])
    return lab


@lru_cache
def _dmc_lab() -> np.ndarray:
    return rgb_to_lab(np.array([t.rgb for t in dmc_threads()]))


def nearest_indices(rgb: np.ndarray, candidates_lab: np.ndarray) -> np.ndarray:
    """For each colour in rgb (n,3) return the index of the nearest candidate (Lab)."""
    lab = rgb_to_lab(rgb)
    d = ((lab[:, None, :] - candidates_lab[None, :, :]) ** 2).sum(axis=2)
    return d.argmin(axis=1)


def nearest_dmc(rgb: np.ndarray) -> list[Thread]:
    threads = dmc_threads()
    return [threads[i] for i in nearest_indices(np.atleast_2d(rgb), _dmc_lab())]


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    c = [v / 255 for v in rgb]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
