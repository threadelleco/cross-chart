import io

import numpy as np
import pymupdf
import pytest
from cs_helpers import three_band_image
from PIL import Image
from pypdf import PdfReader

from app.modules.cross_stitch.model import PatternInfo
from app.modules.cross_stitch.pdf import ExportOptions, export_pdf
from app.modules.cross_stitch.pdf.purity import colour_problems
from app.modules.cross_stitch.pdf.render import COPYRIGHT_NOTICE, MARGIN
from app.modules.cross_stitch.quantize import build_pattern


@pytest.fixture(scope="module")
def big_pattern():
    """139 x 200 like the reference, 12 colours, some empty cells."""
    rng = np.random.default_rng(7)
    arr = np.zeros((200, 139, 4), dtype=np.uint8)
    arr[..., 3] = 255
    palette = rng.integers(0, 255, size=(12, 3))
    blocks = rng.integers(0, 12, size=(20, 14))
    arr[..., :3] = palette[np.kron(blocks, np.ones((10, 10), dtype=int))[:200, :139]]
    arr[:5, :, 3] = 0
    info = PatternInfo(title="Reference size test", designer="Threadelle", copyright="2026 Threadelle")
    return build_pattern(Image.fromarray(arr, "RGBA"), width=139, max_colours=12, info=info)


@pytest.fixture(scope="module")
def pdfs(big_pattern):
    return {k: export_pdf(big_pattern, k) for k in ("colour", "bw", "pk")}


def _text(pdf: bytes) -> list[str]:
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    return [p.get_text() for p in doc]


def _first_chart(pages: list[str]) -> int:
    return next(n for n, p in enumerate(pages) if "Chart page 1 of" in p)


def test_colour_and_bw_page_structure(pdfs, big_pattern):
    for key in ("colour", "bw"):
        pages = _text(pdfs[key])
        # cover + instructions + step-by-step guide + 3x3 chart pages + 1 legend page + terms of use
        g = _first_chart(pages) - 2
        assert g >= 1, key
        assert len(pages) == 2 + g + 9 + 1 + 1, key
        assert "Counted cross stitch chart" in pages[0]
        assert "Materials and how to use this chart" in pages[1] and "Page map" in pages[1]
        assert all("Step-by-step guide" in p for p in pages[2:2 + g])
        assert all("Chart page" in p for p in pages[2 + g:11 + g])
        legend = pages[11 + g]
        assert "Thread key" in legend
        for e in big_pattern.palette:
            assert e.thread.code in legend
        assert "Terms of use" in pages[-1]
        assert f"Page {len(pages)} of {len(pages)}" in pages[-1]


def test_chart_pages_overlap_by_three(pdfs):
    pages = _text(pdfs["colour"])
    f = _first_chart(pages)
    assert "columns 1-55" in pages[f]
    assert "columns 53-107" in pages[f + 1]
    assert "rows 74-149" in pages[f + 3]


def test_bw_is_really_black_and_white(pdfs):
    assert colour_problems(pdfs["bw"]) == []
    assert colour_problems(pdfs["pk"]) == []
    assert colour_problems(pdfs["colour"])  # the checker does detect colour


def test_bw_render_has_no_coloured_pixels(pdfs):
    doc = pymupdf.open(stream=pdfs["bw"], filetype="pdf")
    for page in doc:
        pix = page.get_pixmap(dpi=40)
        a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[..., :3].astype(int)
        assert (a.max(axis=2) - a.min(axis=2)).max() <= 2


def test_pattern_keeper_one_chart_page_with_text_symbols(pdfs, big_pattern):
    doc = pymupdf.open(stream=pdfs["pk"], filetype="pdf")
    assert doc.page_count == 3  # chart, thread key, terms of use
    assert "Terms of use" in doc[2].get_text()
    w, h = doc[0].rect.width, doc[0].rect.height
    assert w > 139 * 10 and h > 200 * 10
    chart_text = doc[0].get_text()
    # every symbol is real, extractable text, and the chart contains as many symbols as stitches
    sym = {e.symbol: e.count for e in big_pattern.palette}
    for s, n in sym.items():
        assert chart_text.count(s) >= n, s
    legend = doc[1].get_text()
    for e in big_pattern.palette:
        assert e.symbol in legend and e.thread.code in legend


def test_fonts_are_embedded(pdfs):
    for key, pdf in pdfs.items():
        reader = PdfReader(io.BytesIO(pdf))
        for page in reader.pages:
            for font in page["/Resources"]["/Font"].values():
                f = font.get_object()
                desc = f["/DescendantFonts"][0].get_object() if "/DescendantFonts" in f else f
                fd = desc["/FontDescriptor"].get_object()
                assert any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3")), key


def test_letter_size_and_no_overlap_option(big_pattern):
    pdf = export_pdf(big_pattern, "bw", page_size="LETTER", overlap=0)
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    assert round(doc[0].rect.width) == 612 and round(doc[0].rect.height) == 792
    assert colour_problems(pdf) == []


def test_small_pattern_single_chart_page():
    p = build_pattern(three_band_image(), width=30, max_colours=4)
    plain = ExportOptions(guide=False, license=False)
    pages = _text(export_pdf(p, "colour", options=plain))
    assert len(pages) == 4  # cover, instructions, one chart page, legend


def test_many_colours_legend_spans_pages():
    rng = np.random.default_rng(1)
    arr = rng.integers(0, 255, size=(80, 80, 3), dtype=np.uint8)
    p = build_pattern(Image.fromarray(arr, "RGB").convert("RGBA"), width=80, max_colours=60)
    assert len(p.palette) > 43
    for key in ("colour", "pk"):
        pages = _text(export_pdf(p, key))
        legend_text = "".join(pg for pg in pages if "Thread key" in pg)
        for e in p.palette:
            assert e.thread.code in legend_text


def _assert_copyright_footer(pdf: bytes, label: str) -> None:
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    for n, page in enumerate(doc, start=1):
        hits = page.search_for(COPYRIGHT_NOTICE)
        assert len(hits) == 1, f"{label} page {n}: notice found {len(hits)} times"
        r = hits[0]
        pw, ph = page.rect.width, page.rect.height
        assert r.x0 > 0 and r.x1 < pw and r.y1 < ph, f"{label} page {n}: notice off the page"
        assert r.y0 > ph - MARGIN - 10, f"{label} page {n}: notice is not at the bottom"
        assert abs((r.x0 + r.x1) / 2 - pw / 2) < 2, f"{label} page {n}: notice not centred"
        # nothing else on the page (text or drawings) touches the notice
        for b in page.get_text("dict")["blocks"]:
            for line in b.get("lines", []):
                for span in line["spans"]:
                    if COPYRIGHT_NOTICE in span["text"]:
                        continue
                    assert not pymupdf.Rect(span["bbox"]).intersects(r), \
                        f"{label} page {n}: '{span['text']}' overlaps the notice"
        for dr in page.get_drawings():
            assert not dr["rect"].intersects(r), f"{label} page {n}: drawing overlaps the notice"
        for img in page.get_image_info():
            assert not pymupdf.Rect(img["bbox"]).intersects(r), f"{label} page {n}: image overlaps the notice"


def test_every_page_has_copyright_footer(pdfs):
    for key, pdf in pdfs.items():
        _assert_copyright_footer(pdf, key)


def test_copyright_footer_on_letter_and_many_legend_pages(big_pattern):
    _assert_copyright_footer(export_pdf(big_pattern, "bw", page_size="LETTER", overlap=0), "bw letter")
    rng = np.random.default_rng(1)
    arr = rng.integers(0, 255, size=(80, 80, 3), dtype=np.uint8)
    p = build_pattern(Image.fromarray(arr, "RGB").convert("RGBA"), width=80, max_colours=60)
    for key in ("colour", "pk"):
        _assert_copyright_footer(export_pdf(p, key), f"{key} long legend")
