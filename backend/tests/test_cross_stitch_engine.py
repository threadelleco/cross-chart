import numpy as np
import pytest
from cs_helpers import BLACK, RED, WHITE, png_bytes, three_band_image
from PIL import Image

from app.modules.cross_stitch import calc
from app.modules.cross_stitch.layout import plan_pages, split
from app.modules.cross_stitch.model import EMPTY, Pattern
from app.modules.cross_stitch.pdf.fonts import symbol_glyphs
from app.modules.cross_stitch.quantize import ImageError, build_pattern, load_image
from app.modules.cross_stitch.symbols import MAX_COLOURS, SYMBOLS
from app.modules.cross_stitch.threads import dmc_threads, nearest_dmc
from app.modules.cross_stitch.validate import ValidationError, check_pattern, require_valid


def test_dmc_table_loaded_and_unique():
    threads = dmc_threads()
    assert len(threads) == 454
    assert len({t.code for t in threads}) == 454
    by_code = {t.code: t for t in threads}
    assert by_code["310"].rgb == (0, 0, 0)
    assert by_code["309"].rgb == (186, 74, 74)  # corrected value from the source package


def test_exact_colours_match_their_own_dmc_thread():
    assert [t.code for t in nearest_dmc(np.array([BLACK, RED, WHITE]))] == ["310", "321", "White"]


def test_three_band_image_gives_exact_counts():
    p = build_pattern(three_band_image(), width=60, max_colours=8)
    assert (p.width, p.height) == (60, 30)
    codes = {e.thread.code: e.count for e in p.palette}
    assert codes == {"310": 600, "321": 600, "White": 600}
    assert sum(codes.values()) == p.stitched_cells == 1800
    assert all(c.ok for c in check_pattern(p, glyphs=symbol_glyphs()))


def test_downscaled_image_keeps_aspect_ratio_and_is_deterministic():
    img = three_band_image(300, 150)
    a = build_pattern(img, width=40, max_colours=6)
    b = build_pattern(img, width=40, max_colours=6)
    assert (a.width, a.height) == (40, 20)
    assert a.grid == b.grid and [e.thread for e in a.palette] == [e.thread for e in b.palette]


def test_transparent_pixels_are_empty_cells():
    img = three_band_image()
    px = img.load()
    for x in range(10):
        for y in range(30):
            px[x, y] = (0, 0, 0, 0)
    p = build_pattern(img, width=60, max_colours=8)
    assert sum(1 for r in p.grid for v in r if v == EMPTY) == 300
    assert p.stitched_cells == 1500


def test_max_colours_is_respected_on_a_photo_like_gradient():
    arr = np.zeros((50, 200, 3), dtype=np.uint8)
    arr[..., 0] = np.linspace(0, 255, 200)
    arr[..., 1] = np.linspace(255, 0, 200)
    arr[..., 2] = 120
    p = build_pattern(Image.fromarray(arr, "RGB").convert("RGBA"), width=100, max_colours=12)
    assert 2 <= len(p.palette) <= 12
    assert [e.count for e in p.palette] == sorted((e.count for e in p.palette), reverse=True)


def test_min_stitches_merges_rare_colours():
    img = three_band_image()
    img.putpixel((50, 5), (40, 90, 200, 255))  # a single blue stitch
    p = build_pattern(img, width=60, max_colours=8)
    assert len(p.palette) == 4
    merged = build_pattern(img, width=60, max_colours=8, min_stitches=5)
    assert len(merged.palette) == 3 and merged.stitched_cells == 1800


def test_rejects_bad_input():
    with pytest.raises(ImageError):
        load_image(b"not an image")
    with pytest.raises(ValueError):
        build_pattern(three_band_image(), width=5, max_colours=4)
    with pytest.raises(ValueError):
        build_pattern(three_band_image(), width=60, max_colours=MAX_COLOURS + 1)
    clear = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    with pytest.raises(ImageError):
        build_pattern(clear, width=20, max_colours=4)
    assert load_image(png_bytes(three_band_image())).mode == "RGBA"


def test_symbols_unique_and_present_in_embedded_font():
    assert len(SYMBOLS) >= MAX_COLOURS
    assert set(SYMBOLS) <= symbol_glyphs()


def test_finished_size_matches_reference_math():
    # Reference pattern: 139 x 200 stitches
    assert round(calc.finished_size(139, 200, 14).width_in, 2) == 9.93
    assert round(calc.finished_size(139, 200, 14).height_in, 2) == 14.29
    assert round(calc.finished_size(139, 200, 18).height_in, 2) == 11.11
    cut = calc.fabric_cut_size(139, 200, 14, 3)
    assert round(cut.width_in, 2) == 15.93


def test_skein_estimate_is_monotonic_and_reasonable():
    per = calc.stitches_per_skein(14, 2)
    assert 1500 < per < 2500
    assert calc.skeins_needed(0, 14, 2) == 0
    assert calc.skeins_needed(1, 14, 2) == 1
    assert calc.skeins_needed(int(per) + 1, 14, 2) == 2
    assert calc.stitches_per_skein(14, 3) < per < calc.stitches_per_skein(18, 2)


def test_split_with_overlap_covers_everything():
    assert split(139, 56, 0) == [(1, 56), (57, 112), (113, 139)]
    ranges = split(139, 56, 3)
    assert ranges[0] == (1, 56) and ranges[1][0] == 54 and ranges[-1][1] == 139
    for (_, e), (s, _) in zip(ranges, ranges[1:], strict=False):
        assert e - s + 1 == 3
    assert split(10, 56, 3) == [(1, 10)]


def test_plan_pages_overlap_flags():
    pages = plan_pages(139, 200, 55, 76, 3)
    assert len(pages) == 9
    assert pages[0].overlap_left == 0 and pages[0].overlap_top == 0
    assert pages[1].overlap_left == 3 and pages[3].overlap_top == 3


def test_validation_catches_broken_patterns():
    p = build_pattern(three_band_image(), width=60, max_colours=8)
    p.palette[0].count += 1
    with pytest.raises(ValidationError):
        require_valid(p)
    p.recount()
    p.palette[1].symbol = p.palette[0].symbol
    assert not {c.name: c.ok for c in check_pattern(p)}["unique_symbols"]


def test_json_roundtrip():
    p = build_pattern(three_band_image(), width=60, max_colours=8)
    q = Pattern.from_dict(p.to_dict())
    assert q.grid == p.grid and q.to_dict() == p.to_dict()
