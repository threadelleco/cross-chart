"""Selling-ready PDF extras: step-by-step guide, terms of use page, sample watermark."""

import numpy as np
import pymupdf
import pytest
from cs_helpers import three_band_image
from PIL import Image
from test_cross_stitch_pdf import _assert_copyright_footer

from app.modules.cross_stitch import calc
from app.modules.cross_stitch.model import PatternInfo
from app.modules.cross_stitch.pdf import ExportOptions, export_pdf
from app.modules.cross_stitch.pdf.purity import colour_problems
from app.modules.cross_stitch.quantize import build_pattern

WM = "FREE SAMPLE · Test Shop"


@pytest.fixture(scope="module")
def bands():
    info = PatternInfo(title="Band Sampler", designer="Mina", fabric_count=14, strands=2)
    return build_pattern(three_band_image(), width=60, max_colours=4, info=info)


def _pages(pdf: bytes) -> list[str]:
    return [p.get_text() for p in pymupdf.open(stream=pdf, filetype="pdf")]


def _joined(pdf: bytes) -> str:
    return " ".join(" ".join(p.split()) for p in _pages(pdf))


def test_guide_is_written_from_the_chart(bands):
    pdf = export_pdf(bands, "colour")
    pages = _pages(pdf)
    guide = " ".join(" ".join(p.split()) for p in pages if "Step-by-step guide" in p)
    assert "Skill level" in guide and "Beginner" in guide
    assert calc.finished_size(60, 30, 14).text().split()[0] in guide  # 4.3
    for e in bands.palette:
        assert e.thread.code in guide
    cc, cr = bands.centre
    assert f"column {cc}, row {cr}" in guide
    for heading in ("About this pattern", "Materials", "Reading the chart", "Step by step",
                    "Finishing touches", "Care", "Let's connect"):
        assert heading in guide, heading
    # the page numbers it quotes are right
    first_chart = next(n for n, p in enumerate(pages, 1) if "Chart page 1 of" in p)
    legend = next(n for n, p in enumerate(pages, 1) if "Thread key" in p.split("\n")[0])
    assert f"Chart pages start on page {first_chart}" in guide
    assert f"thread key on page {legend}" in guide


def test_guide_and_license_can_be_turned_off(bands):
    on = _pages(export_pdf(bands, "bw"))
    off = _pages(export_pdf(bands, "bw", options=ExportOptions(guide=False, license=False)))
    assert not any("Step-by-step guide" in p or "Terms of use" in p for p in off)
    assert len(on) > len(off) + 1
    # Pattern Keeper never gets the guide (chart + key only), but does get the license page
    pk = _pages(export_pdf(bands, "pk"))
    assert not any("Step-by-step guide" in p for p in pk) and "Terms of use" in pk[-1]


def test_license_page_uses_the_given_text(bands):
    text = "Personal use only.\n• Do not resell this chart.\n- Credit Test Shop when you sell finished pieces."
    opts = ExportOptions(shop_name="Test Shop", license_text=text, connect_text="")
    for profile in ("colour", "bw", "pk"):
        last = " ".join(_pages(export_pdf(bands, profile, options=opts))[-1].split())
        assert "Terms of use" in last
        assert "Personal use only." in last and "Do not resell this chart." in last
        assert "Credit Test Shop when you sell finished pieces." in last
        assert "©2026 QuietCrossStitch. All rights reserved." in last
        assert "Band Sampler" in last and "Mina" in last


def test_long_license_text_flows_onto_more_pages(bands):
    text = "\n".join(f"• Rule number {n}: " + "please respect the designer's work. " * 6 for n in range(60))
    pages = _pages(export_pdf(bands, "colour", options=ExportOptions(license_text=text)))
    terms = [p for p in pages if "Terms of use" in p]
    assert len(terms) >= 2 and "Rule number 59" in terms[-1]
    assert f"Page {len(pages)} of {len(pages)}" in pages[-1]


def test_no_watermark_by_default(bands):
    for profile in ("colour", "bw", "pk"):
        assert "FREE SAMPLE" not in _joined(export_pdf(bands, profile))


def test_watermark_on_every_page_and_still_black_and_white(bands):
    opts = ExportOptions(watermark=WM)
    for profile in ("colour", "bw", "pk"):
        pdf = export_pdf(bands, profile, options=opts)
        for n, page in enumerate(pymupdf.open(stream=pdf, filetype="pdf"), 1):
            assert WM in page.get_text(), f"{profile} page {n}"
        _assert_copyright_footer(pdf, f"{profile} watermarked")
        if profile != "colour":
            assert colour_problems(pdf) == []


def test_watermark_fits_with_a_long_shop_name(bands):
    text = "FREE SAMPLE · A Very Long Shop Name For Cross Stitch Patterns"
    pdf = export_pdf(bands, "bw", options=ExportOptions(watermark=text))
    for page in pymupdf.open(stream=pdf, filetype="pdf"):
        assert text in page.get_text()


def test_skill_level():
    assert calc.skill_level(build_pattern(three_band_image(), width=60, max_colours=4))[0] == "Beginner"
    rng = np.random.default_rng(3)
    noisy = Image.fromarray(rng.integers(0, 255, size=(80, 80, 3), dtype=np.uint8), "RGB").convert("RGBA")
    level, why = calc.skill_level(build_pattern(noisy, width=80, max_colours=40))
    assert level == "Advanced" and "confetti" in why
