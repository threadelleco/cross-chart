"""Turn an image into a cross stitch Pattern.

Steps (all deterministic, no AI):
1. Read the image safely, apply EXIF rotation, keep transparency.
2. Resize to the requested stitch width (height keeps the aspect ratio).
3. Transparent pixels (alpha < 128) become empty, unstitched cells.
4. Reduce the opaque pixels to at most ``max_colours`` with median cut + k-means.
5. Match every reduced colour to the nearest DMC thread (CIE Lab), drop duplicates,
   then re-map every pixel to its nearest chosen thread.
6. Optionally merge colours used for fewer than ``min_stitches`` cells.
7. Sort the palette by stitch count and give each colour a unique symbol.
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.modules.cross_stitch.model import EMPTY, PaletteEntry, Pattern, PatternInfo
from app.modules.cross_stitch.symbols import MAX_COLOURS, assign_symbols
from app.modules.cross_stitch.threads import nearest_dmc, nearest_indices, rgb_to_lab

MIN_SIZE, MAX_SIZE = 10, 300
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP", "GIF", "BMP"}
MAX_SOURCE_PIXELS = 40_000_000


class ImageError(ValueError):
    """The upload is not a usable image."""


def load_image(data: bytes) -> Image.Image:
    try:
        with Image.open(io.BytesIO(data)) as probe:
            fmt = probe.format
            if fmt not in ALLOWED_FORMATS:
                raise ImageError(f"Unsupported image type {fmt}. Use PNG, JPEG, WEBP, GIF or BMP.")
            if probe.width * probe.height > MAX_SOURCE_PIXELS:
                raise ImageError("Image is too large (over 40 megapixels).")
            probe.verify()
        img = Image.open(io.BytesIO(data))
        img.load()
    except ImageError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ImageError("The file is not a readable image.") from exc
    img = ImageOps.exif_transpose(img)
    return img.convert("RGBA")


def build_pattern(
    img: Image.Image,
    width: int,
    max_colours: int,
    info: PatternInfo | None = None,
    height: int | None = None,
    min_stitches: int = 0,
) -> Pattern:
    if not MIN_SIZE <= width <= MAX_SIZE:
        raise ValueError(f"Width must be {MIN_SIZE}-{MAX_SIZE} stitches")
    if not 2 <= max_colours <= MAX_COLOURS:
        raise ValueError(f"Colours must be 2-{MAX_COLOURS}")
    if height is None:
        height = max(1, round(width * img.height / img.width))
    if not MIN_SIZE <= height <= MAX_SIZE:
        raise ValueError(f"Height would be {height} stitches; it must be {MIN_SIZE}-{MAX_SIZE}. Change the width.")

    small = img.resize((width, height), Image.Resampling.LANCZOS)
    arr = np.asarray(small, dtype=np.uint8)
    opaque = arr[..., 3] >= 128
    if not opaque.any():
        raise ImageError("The image is fully transparent; there is nothing to stitch.")
    pixels = arr[..., :3][opaque]  # (n, 3)

    # 4. colour reduction on the opaque pixels only (weighted k-means in Lab)
    pal = reduce_colours(pixels, max_colours)

    # 5. map to DMC, dedupe, re-map every pixel to the nearest chosen thread
    chosen = []
    for t in nearest_dmc(pal):
        if t not in chosen:
            chosen.append(t)
    idx = nearest_indices(pixels, rgb_to_lab(np.array([t.rgb for t in chosen])))

    # 6. merge rare colours into their nearest remaining colour
    if min_stitches > 0:
        while len(chosen) > 1:
            counts = np.bincount(idx, minlength=len(chosen))
            rare = int(counts.argmin())
            if counts[rare] >= min_stitches:
                break
            keep = [i for i in range(len(chosen)) if i != rare]
            kept = [chosen[i] for i in keep]
            sub = nearest_indices(np.array([chosen[rare].rgb]), rgb_to_lab(np.array([t.rgb for t in kept])))[0]
            remap = np.array([keep.index(i) if i != rare else sub for i in range(len(chosen))])
            idx = remap[idx]
            chosen = kept

    # 7. sort by count (most used first), drop unused, assign symbols
    counts = np.bincount(idx, minlength=len(chosen))
    order = [i for i in np.argsort(-counts, kind="stable") if counts[i] > 0]
    new_index = {old: new for new, old in enumerate(order)}
    symbols = assign_symbols(len(order))
    palette = [PaletteEntry(chosen[old], symbols[new]) for new, old in enumerate(order)]

    grid_arr = np.full((height, width), EMPTY, dtype=np.int64)
    lookup = np.array([new_index.get(i, EMPTY) for i in range(len(chosen))])
    grid_arr[opaque] = lookup[idx]

    pattern = Pattern(width=width, height=height, grid=grid_arr.tolist(), palette=palette, info=info or PatternInfo())
    pattern.recount()
    return pattern


def _lab_to_rgb(lab: np.ndarray) -> np.ndarray:
    """Inverse of threads.rgb_to_lab (D65), clipped to 0-255."""
    fy = (lab[:, 0] + 16) / 116
    fx = fy + lab[:, 1] / 500
    fz = fy - lab[:, 2] / 200
    eps, kappa = 216 / 24389, 24389 / 27
    f = np.stack([fx, fy, fz], axis=1)
    xyz = np.where(f**3 > eps, f**3, (116 * f - 16) / kappa) * np.array([0.95047, 1.0, 1.08883])
    m = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560],
                  [0.0556434, -0.2040259, 1.0572252]])
    c = np.clip(xyz @ m.T, 0, 1)
    c = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(np.round(c * 255), 0, 255)


def reduce_colours(pixels: np.ndarray, k: int, iterations: int = 25, seed: int = 0) -> np.ndarray:
    """Reduce (n,3) RGB pixels to at most k representative RGB colours.

    Weighted k-means on the unique colours in CIE Lab, k-means++ start with a fixed
    seed (so the same image always gives the same chart). If the image already has
    k or fewer colours they are returned unchanged.
    """
    colours, counts = np.unique(pixels.reshape(-1, 3), axis=0, return_counts=True)
    if len(colours) <= k:
        return colours.astype(np.float64)
    lab = rgb_to_lab(colours)
    w = counts.astype(np.float64)
    rng = np.random.default_rng(seed)
    centres = [lab[int(np.argmax(w))]]
    d2 = ((lab - centres[0]) ** 2).sum(axis=1)
    for _ in range(1, k):
        prob = w * d2
        if prob.sum() <= 0:
            break
        centres.append(lab[rng.choice(len(lab), p=prob / prob.sum())])
        d2 = np.minimum(d2, ((lab - centres[-1]) ** 2).sum(axis=1))
    c = np.array(centres)
    for _ in range(iterations):
        assign = ((lab[:, None, :] - c[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        new = c.copy()
        for j in range(len(c)):
            m = assign == j
            if m.any():
                new[j] = np.average(lab[m], axis=0, weights=w[m])
        if np.allclose(new, c, atol=1e-3):
            break
        c = new
    return _lab_to_rgb(c)


def render_preview(pattern: Pattern, cell_px: int = 6, greyscale: bool = False) -> Image.Image:
    """Flat picture of the finished piece (no symbols); empty cells are white."""
    colours = np.array([e.thread.rgb for e in pattern.palette] + [(255, 255, 255)], dtype=np.uint8)
    grid = np.array(pattern.grid)
    img = Image.fromarray(colours[np.where(grid == EMPTY, len(pattern.palette), grid)], "RGB")
    img = img.resize((pattern.width * cell_px, pattern.height * cell_px), Image.Resampling.NEAREST)
    return img.convert("L") if greyscale else img
