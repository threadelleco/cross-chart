"""Cross stitch PDF export profiles: Colour, Black & white, Pattern Keeper.

All three are drawn from the same Pattern. A profile is configuration plus a
few small drawing switches, never a separate pipeline.
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass

from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from app import __version__
from app.modules.cross_stitch import calc
from app.modules.cross_stitch.layout import ChartPage, plan_pages
from app.modules.cross_stitch.model import EMPTY, Pattern
from app.modules.cross_stitch.pdf.fonts import SANS, SANS_BOLD, SYMBOL, register_fonts, symbol_glyphs
from app.modules.cross_stitch.pdf.purity import colour_problems
from app.modules.cross_stitch.quantize import render_preview
from app.modules.cross_stitch.threads import relative_luminance
from app.modules.cross_stitch.validate import require_valid
from app.projects import publishing

PAGE_SIZES = {"A4": A4, "LETTER": LETTER}
MARGIN = 30.0
HEADER = 40.0
FOOTER = 22.0
GUTTER = 16.0
RED = (0.85, 0.1, 0.1)

# Shown centred at the bottom of every exported page. Change the text here only.
COPYRIGHT_NOTICE = "Copyright ©2026 QuietCrossStitch"
COPYRIGHT_SIZE = 7.0
COPYRIGHT_Y = MARGIN - 1  # sits just above the page info line, below all page content


@dataclass(frozen=True)
class Profile:
    key: str
    label: str
    colour: bool             # filled colour cells and colour swatches
    single_chart_page: bool  # Pattern Keeper: whole chart on one big page
    front_matter: bool       # cover + materials/instructions page
    file_suffix: str


PROFILES = {
    "colour": Profile("colour", "Colour", True, False, True, "Colour"),
    "bw": Profile("bw", "Black & white", False, False, True, "BW"),
    "pk": Profile("pk", "Pattern Keeper", False, True, False, "PK"),
}


@dataclass(frozen=True)
class ExportOptions:
    """Extra pages and marks for a selling-ready PDF. Text is used exactly as given
    (``{shop}`` is filled in by the caller, see app/projects/publishing.py)."""

    shop_name: str = publishing.DEFAULT_SHOP
    guide: bool = True          # step-by-step "how to use this pattern" page(s), Colour/BW only
    license: bool = True        # terms of use page at the end, every edition
    license_text: str = publishing.fill(publishing.DEFAULT_LICENSE, publishing.DEFAULT_SHOP)
    connect_text: str = publishing.fill(publishing.DEFAULT_CONNECT, publishing.DEFAULT_SHOP)
    watermark: str = ""         # e.g. "FREE SAMPLE · Shop"; empty = no watermark


WATERMARK_GREY = 0.35
WATERMARK_ALPHA = 0.16
WATERMARK_ANGLE = 35.0


class ExportError(RuntimeError):
    pass


# --------------------------------------------------------------------------- helpers


def _symbol_on(rgb: tuple[int, int, int]) -> float:
    """Grey level (0 black / 1 white) of the symbol with the best contrast on rgb."""
    lum = relative_luminance(rgb)
    return 1.0 if (1.05 / (lum + 0.05)) > ((lum + 0.05) / 0.05) else 0.0


def _rgb(c: Canvas, rgb: tuple[int, int, int], stroke: bool = False) -> None:
    r, g, b = (v / 255 for v in rgb)
    (c.setStrokeColorRGB if stroke else c.setFillColorRGB)(r, g, b)


def _text_block(c: Canvas, x: float, y: float, text: str, width: float, font=SANS, size=9.5, leading=None) -> float:
    leading = leading or size * 1.35
    c.setFont(font, size)
    for line in simpleSplit(text, font, size, width):
        c.drawString(x, y, line)
        y -= leading
    return y


@dataclass
class _Doc:
    pattern: Pattern
    profile: Profile
    page_w: float
    page_h: float
    total_pages: int = 0
    page_no: int = 0
    dominant_grey: int | None = None  # BW: palette index drawn in grey to lighten the chart
    options: ExportOptions = ExportOptions()


# --------------------------------------------------------------------------- page chrome


def _footer(c: Canvas, d: _Doc, page_w: float, page_h: float | None = None) -> None:
    i = d.pattern.info
    c.setFillGray(0.35)
    c.setFont(SANS, 7.5)
    left = f"© {i.copyright}" if i.copyright else (f"Designed by {i.designer}" if i.designer else i.title)
    c.drawString(MARGIN, MARGIN - 12, left[:90])
    c.drawCentredString(page_w / 2, MARGIN - 12, f"{d.profile.label} edition · v{i.version} · {i.created}")
    c.drawRightString(page_w - MARGIN, MARGIN - 12, f"Page {d.page_no} of {d.total_pages}")
    c.setFont(SANS, COPYRIGHT_SIZE)
    c.drawCentredString(page_w / 2, COPYRIGHT_Y, COPYRIGHT_NOTICE)
    c.setFillGray(0)
    if d.options.watermark:
        _watermark(c, d.options.watermark, page_w, d.page_h if page_h is None else page_h)


def _watermark(c: Canvas, text: str, page_w: float, page_h: float) -> None:
    """Light diagonal text repeated over the whole page, drawn on top of everything so it
    cannot be hidden by the chart. Kept clear of the footer lines."""
    angle = math.radians(WATERMARK_ANGLE)
    per_pt = stringWidth(text, SANS_BOLD, 1)  # text width at size 1
    fit = (page_w - 2 * MARGIN - 10) / (per_pt * math.cos(angle) + math.sin(angle))  # one copy fits across
    size = max(8.0, min(max(22.0, min(page_w, page_h) / 16), fit))
    tw = per_pt * size
    half_h = (tw * math.sin(angle) + size * math.cos(angle)) / 2
    half_w = (tw * math.cos(angle) + size * math.sin(angle)) / 2
    step_x, step_y = max(tw * math.cos(angle) + size * 2, half_w * 2 + size), size * 5
    c.saveState()
    c.setFillGray(WATERMARK_GREY)
    c.setFillAlpha(WATERMARK_ALPHA)
    c.setFont(SANS_BOLD, size)
    row = 0
    y = page_h - MARGIN - half_h
    while y - half_h > MARGIN + 12:
        x = MARGIN + half_w + (step_x / 2 if row % 2 else 0)
        while x + half_w < page_w - MARGIN + 1:
            c.saveState()
            c.translate(x, y)
            c.rotate(WATERMARK_ANGLE)
            c.drawCentredString(0, -size / 3, text)
            c.restoreState()
            x += step_x
        if row % 2 and x == MARGIN + half_w + step_x / 2:  # odd row too narrow: centre one copy
            c.saveState()
            c.translate(page_w / 2, y)
            c.rotate(WATERMARK_ANGLE)
            c.drawCentredString(0, -size / 3, text)
            c.restoreState()
        y -= step_y
        row += 1
    c.restoreState()


def _new_page(c: Canvas, d: _Doc, size: tuple[float, float] | None = None) -> None:
    if d.page_no:
        c.showPage()
    d.page_no += 1
    if size:
        c.setPageSize(size)


def _heading(c: Canvas, d: _Doc, text: str) -> float:
    c.setFont(SANS_BOLD, 15)
    c.drawString(MARGIN, d.page_h - MARGIN - 14, text)
    c.setFont(SANS, 8)
    c.setFillGray(0.4)
    c.drawRightString(d.page_w - MARGIN, d.page_h - MARGIN - 12, d.pattern.info.title[:70])
    c.setFillGray(0)
    c.setLineWidth(0.6)
    c.line(MARGIN, d.page_h - MARGIN - 22, d.page_w - MARGIN, d.page_h - MARGIN - 22)
    return d.page_h - MARGIN - 42


# --------------------------------------------------------------------------- chart


def draw_chart(c: Canvas, d: _Doc, cols: tuple[int, int], rows: tuple[int, int], x0: float, ytop: float,
               cs: float, overlap_left: int = 0, overlap_top: int = 0) -> None:
    p, colour = d.pattern, d.profile.colour
    c0, c1 = cols
    r0, r1 = rows
    ncols, nrows = c1 - c0 + 1, r1 - r0 + 1
    gw, gh = ncols * cs, nrows * cs
    ybot = ytop - gh

    def cell_xy(r: int, col: int) -> tuple[float, float]:
        return x0 + (col - c0) * cs, ytop - (r - r0 + 1) * cs

    # backgrounds
    if colour:
        for idx, entry in enumerate(p.palette):
            _rgb(c, entry.thread.rgb)
            for r in range(r0, r1 + 1):
                row = p.grid[r - 1]
                for col in range(c0, c1 + 1):
                    if row[col - 1] == idx:
                        x, y = cell_xy(r, col)
                        c.rect(x, y, cs, cs, stroke=0, fill=1)
    elif overlap_left or overlap_top:  # BW: shade cells repeated from the previous page
        c.setFillGray(0.88)
        if overlap_left:
            c.rect(x0, ybot, overlap_left * cs, gh, stroke=0, fill=1)
        if overlap_top:
            c.rect(x0, ytop - overlap_top * cs, gw, overlap_top * cs, stroke=0, fill=1)

    # symbols, as real text in the embedded symbol font
    fs = cs * 0.74
    c.setFont(SYMBOL, fs)
    widths = {e.symbol: stringWidth(e.symbol, SYMBOL, fs) for e in p.palette}
    for r in range(r0, r1 + 1):
        row = p.grid[r - 1]
        for col in range(c0, c1 + 1):
            v = row[col - 1]
            if v == EMPTY:
                continue
            entry = p.palette[v]
            if colour:
                c.setFillGray(_symbol_on(entry.thread.rgb))
            else:
                c.setFillGray(0.5 if v == d.dominant_grey else 0)
            x, y = cell_xy(r, col)
            c.drawString(x + (cs - widths[entry.symbol]) / 2, y + cs * 0.22, entry.symbol)
    c.setFillGray(0)

    # grid lines
    c.setStrokeGray(0.55)
    c.setLineWidth(0.25)
    for col in range(c0, c1 + 2):
        if (col - 1) % 10:
            c.line(x0 + (col - c0) * cs, ybot, x0 + (col - c0) * cs, ytop)
    for r in range(r0, r1 + 2):
        if (r - 1) % 10:
            c.line(x0, ytop - (r - r0) * cs, x0 + gw, ytop - (r - r0) * cs)
    c.setStrokeGray(0)
    c.setLineWidth(0.9)
    for col in range(c0, c1 + 2):
        if (col - 1) % 10 == 0:
            c.line(x0 + (col - c0) * cs, ybot, x0 + (col - c0) * cs, ytop)
    for r in range(r0, r1 + 2):
        if (r - 1) % 10 == 0:
            c.line(x0, ytop - (r - r0) * cs, x0 + gw, ytop - (r - r0) * cs)
    c.setLineWidth(1.2)
    c.rect(x0, ybot, gw, gh, stroke=1, fill=0)

    # overlap boundary: dashed line where the new (not yet stitched) area starts
    if overlap_left or overlap_top:
        for lw, grey, dash in ((2.4, 1.0, None), (1.2, 0.0, (3, 2))):
            c.setLineWidth(lw)
            c.setStrokeGray(grey)
            c.setDash(*dash) if dash else c.setDash()
            if overlap_left:
                x = x0 + overlap_left * cs
                c.line(x, ybot, x, ytop)
            if overlap_top:
                y = ytop - overlap_top * cs
                c.line(x0, y, x0 + gw, y)
        c.setDash()
        c.setStrokeGray(0)

    # numbers every 10 on all four sides (and the first line of the page)
    c.setFont(SANS, 6)
    for col in range(c0, c1 + 1):
        if col % 10 == 0:
            x = x0 + (col - c0 + 1) * cs
            c.drawCentredString(x, ytop + 4, str(col))
            c.drawCentredString(x, ybot - 9, str(col))
    for r in range(r0, r1 + 1):
        if r % 10 == 0:
            y = ytop - (r - r0 + 1) * cs - 2
            c.drawRightString(x0 - 3, y, str(r))
            c.drawString(x0 + gw + 3, y, str(r))

    # centre markers (triangles pointing at the centre column / row)
    cc, cr = p.centre
    marker = RED if colour else (0, 0, 0)
    c.setFillColorRGB(*marker)
    t = min(cs * 0.9, 6)
    if c0 <= cc <= c1:
        x = x0 + (cc - c0 + 0.5) * cs
        _triangle(c, x, ytop + 11, x, ytop + 11 - t, t)  # top, pointing down
        _triangle(c, x, ybot - 11, x, ybot - 11 + t, t)
    if r0 <= cr <= r1:
        y = ytop - (cr - r0 + 0.5) * cs
        _triangle(c, x0 - 13, y, x0 - 13 + t, y, t)
        _triangle(c, x0 + gw + 13, y, x0 + gw + 13 - t, y, t)
    c.setFillGray(0)


def _triangle(c: Canvas, bx: float, by: float, tipx: float, tipy: float, size: float) -> None:
    """Filled triangle whose base centre is (bx, by) and tip is (tipx, tipy)."""
    dx, dy = tipx - bx, tipy - by
    nx, ny = -dy / 2, dx / 2
    path = c.beginPath()
    path.moveTo(bx + nx, by + ny)
    path.lineTo(bx - nx, by - ny)
    path.lineTo(tipx, tipy)
    path.close()
    c.drawPath(path, stroke=0, fill=1)


def _page_map(c: Canvas, d: _Doc, pages: list[ChartPage], x: float, y: float, w: float, h: float,
              first_pdf_page: int, current: int | None = None, labels: bool = True) -> None:
    p = d.pattern
    scale = min(w / p.width, h / p.height)
    mw, mh = p.width * scale, p.height * scale
    if labels:
        img = render_preview(p, cell_px=2, greyscale=not d.profile.colour)
        c.drawImage(ImageReader(img), x, y - mh, mw, mh)
    c.setLineWidth(0.6)
    for pg in pages:
        px = x + (pg.cols[0] - 1) * scale
        py = y - pg.rows[1] * scale
        pw = (pg.cols[1] - pg.cols[0] + 1) * scale
        ph = (pg.rows[1] - pg.rows[0] + 1) * scale
        if current is not None:
            c.setFillGray(0.2 if pg.number == current else 0.9)
            c.setStrokeGray(0.3)
            c.rect(px, py, pw, ph, stroke=1, fill=1)
        else:
            c.setStrokeGray(0)
            c.rect(px, py, pw, ph, stroke=1, fill=0)
            if labels:
                label = f"{pg.number}"
                c.setFont(SANS_BOLD, 11)
                lw = stringWidth(label, SANS_BOLD, 11)
                c.setFillGray(1)
                c.rect(px + pw / 2 - lw / 2 - 3, py + ph / 2 - 5, lw + 6, 15, stroke=0, fill=1)
                c.setFillGray(0)
                c.drawCentredString(px + pw / 2, py + ph / 2, label)
                c.setFont(SANS, 7)
                c.drawCentredString(px + pw / 2, py + ph / 2 - 10, f"PDF p.{first_pdf_page + pg.number - 1}")
    c.setFillGray(0)
    c.setStrokeGray(0)


# --------------------------------------------------------------------------- front matter


def _cover(c: Canvas, d: _Doc) -> None:
    p, i = d.pattern, d.pattern.info
    W, H = d.page_w, d.page_h
    c.setFont(SANS_BOLD, 24)
    y = H - MARGIN - 30
    for line in simpleSplit(i.title, SANS_BOLD, 24, W - 2 * MARGIN)[:2]:
        c.drawCentredString(W / 2, y, line)
        y -= 28
    c.setFont(SANS, 11)
    c.setFillGray(0.35)
    c.drawCentredString(W / 2, y, f"Counted cross stitch chart · {d.profile.label} edition")
    y -= 15
    if i.designer:
        c.drawCentredString(W / 2, y, f"Designed by {i.designer}")
        y -= 15
    c.setFillGray(0)
    c.setLineWidth(0.6)
    c.line(MARGIN + 60, y, W - MARGIN - 60, y)
    y -= 14

    # preview (greyscale in the black & white edition, so the file stays ink-light and colour-free)
    box_w, box_h = W - 2 * MARGIN - 80, y - MARGIN - 230
    img = render_preview(p, cell_px=max(2, min(8, int(1200 / max(p.width, p.height)))),
                         greyscale=not d.profile.colour)
    scale = min(box_w / img.width, box_h / img.height)
    iw, ih = img.width * scale, img.height * scale
    c.drawImage(ImageReader(img), (W - iw) / 2, y - ih, iw, ih)
    c.setLineWidth(0.4)
    c.rect((W - iw) / 2, y - ih, iw, ih, stroke=1, fill=0)
    y -= ih + 26

    rows = [
        ("Design size", f"{p.width} × {p.height} stitches (columns × rows)"),
        ("Colours", f"{len(p.palette)} DMC stranded cottons"),
        ("Stitches", f"{p.stitched_cells:,} full cross stitches"),
        ("Recommended fabric", f"{i.fabric_count} count {i.fabric_colour}"),
        ("Cut fabric to", calc.fabric_cut_size(p.width, p.height, i.fabric_count, i.margin_in).text()
         + f"  (includes {i.margin_in:g} in spare on every side)"),
    ]
    y = _kv_table(c, MARGIN + 40, y, rows, W - 2 * MARGIN - 80)
    y -= 8
    c.setFont(SANS_BOLD, 9.5)
    c.drawString(MARGIN + 40, y, "Finished design size (stitched area only)")
    y -= 14
    c.setFont(SANS, 9.5)
    for count in calc.FABRIC_COUNTS:
        c.drawString(MARGIN + 52, y, f"{count} count")
        c.drawString(MARGIN + 130, y, calc.finished_size(p.width, p.height, count).text())
        y -= 13


def _kv_table(c: Canvas, x: float, y: float, rows: list[tuple[str, str]], width: float) -> float:
    for k, v in rows:
        c.setFont(SANS_BOLD, 9.5)
        c.drawString(x, y, k)
        y = _text_block(c, x + 130, y, v, width - 130, size=9.5, leading=12.5)
        y -= 3
    return y


def _instructions(c: Canvas, d: _Doc, pages: list[ChartPage], overlap: int, first_chart_pdf_page: int,
                  legend_pdf_page: int) -> None:
    p, i = d.pattern, d.pattern.info
    W = d.page_w
    tw = W - 2 * MARGIN
    y = _heading(c, d, "Materials and how to use this chart")
    total_skeins = sum(calc.skeins_needed(e.count, i.fabric_count, i.strands) for e in p.palette)
    cut = calc.fabric_cut_size(p.width, p.height, i.fabric_count, i.margin_in)
    c.setFont(SANS_BOLD, 11)
    c.drawString(MARGIN, y, "You will need")
    y -= 16
    for item in [
        f"Fabric: {i.fabric_count} count {i.fabric_colour}, cut to {cut.text()}.",
        f"Threads: {len(p.palette)} colours of DMC six-strand embroidery floss, about {total_skeins} skeins in "
        f"total (see the thread key on page {legend_pdf_page}; amounts are estimates).",
        f"{calc.needle_for(i.fabric_count)}.",
        "Embroidery hoop or frame, small sharp scissors.",
    ]:
        y = _bullet(c, y, item, tw)
    y -= 8
    c.setFont(SANS_BOLD, 11)
    c.drawString(MARGIN, y, "How to read the chart")
    y -= 16
    cc, cr = p.centre
    empty = p.width * p.height - p.stitched_cells
    notes = [
        "Each square on the chart is one full cross stitch. The symbol in the square tells you which thread to "
        "use; find it in the thread key." + (" In this edition each square is also filled with the thread colour."
                                              if d.profile.colour else ""),
        "Bold lines are drawn every 10 squares. Numbers every 10 squares appear on all four sides of every chart page.",
        f"The triangles on the chart edges point to the centre of the design: column {cc}, row {cr}. Fold the "
        "fabric in half both ways to find its centre and start stitching there, so the design sits in the middle.",
        f"Use {i.strands} strands for every full cross stitch. Make all top stitches lie in the same direction.",
        (f"Neighbouring chart pages repeat {overlap} rows or columns so you do not lose your place. The repeated "
         "area is the part before the dashed line" + ("; it is also shaded grey" if not d.profile.colour else "")
         + ". Stitch it only once.") if overlap else "Chart pages do not overlap.",
    ]
    if empty:
        notes.append(f"Blank squares ({empty:,}) are not stitched; the fabric shows through.")
    if d.dominant_grey is not None:
        e = p.palette[d.dominant_grey]
        notes.append(f"To keep the chart easy to read, the most-used symbol ({e.symbol}, {e.thread.label}) is "
                     "printed in grey instead of black.")
    notes.append("This pattern uses full cross stitches only (no backstitch, fractional stitches or beads).")
    for n in notes:
        y = _bullet(c, y, n, tw)
    y -= 10
    c.setFont(SANS_BOLD, 11)
    c.drawString(MARGIN, y, f"Page map ({len(pages)} chart page{'s' if len(pages) != 1 else ''})")
    y -= 8
    _page_map(c, d, pages, MARGIN, y, tw, y - MARGIN - 10, first_chart_pdf_page)


def _bullet(c: Canvas, y: float, text: str, width: float) -> float:
    c.setFont(SANS, 9.5)
    c.drawString(MARGIN + 4, y, "•")
    return _text_block(c, MARGIN + 16, y, text, width - 16, size=9.5, leading=12.5) - 4


# --------------------------------------------------------------------------- flowing text pages
# Guide and license pages are lists of blocks, split over as many pages as they need before
# anything is drawn (so "Page X of Y" is right):
#   ("h", heading)  ("p", paragraph)  ("b", bullet)  ("n", "3.", step)  ("kv", label, value)

FLOW_SIZE = 9.5
FLOW_LEAD = 12.5
FLOW_INDENT = 18.0
KV_LABEL_W = 150.0
Block = tuple[str, ...]


def _block_height(b: Block, width: float) -> float:
    kind = b[0]
    if kind == "h":
        return 24.0
    if kind == "p":
        return len(simpleSplit(b[1], SANS, FLOW_SIZE, width)) * FLOW_LEAD + 5
    if kind in ("b", "n"):
        return len(simpleSplit(b[-1], SANS, FLOW_SIZE, width - FLOW_INDENT)) * FLOW_LEAD + 4
    if kind == "kv":
        return max(1, len(simpleSplit(b[2], SANS, FLOW_SIZE, width - KV_LABEL_W))) * FLOW_LEAD + 3
    raise ValueError(f"Unknown block {kind}")


def _flow_top(page_h: float) -> float:
    return page_h - MARGIN - 42


def _paginate(blocks: list[Block], width: float, page_h: float) -> list[list[Block]]:
    room = _flow_top(page_h) - (MARGIN + 14)
    pages: list[list[Block]] = [[]]
    used = 0.0
    for k, b in enumerate(blocks):
        h = _block_height(b, width)
        need = h + (_block_height(blocks[k + 1], width) if b[0] == "h" and k + 1 < len(blocks) else 0)
        if pages[-1] and used + need > room:  # a heading always stays with what follows it
            pages.append([])
            used = 0.0
        pages[-1].append(b)
        used += h
    return pages


def _draw_blocks(c: Canvas, d: _Doc, blocks: list[Block]) -> None:
    width = d.page_w - 2 * MARGIN
    y = _flow_top(d.page_h)
    for b in blocks:
        kind = b[0]
        if kind == "h":
            y -= 6
            c.setFont(SANS_BOLD, 11.5)
            c.drawString(MARGIN, y, b[1])
            y -= 18
        elif kind == "p":
            y = _text_block(c, MARGIN, y, b[1], width, size=FLOW_SIZE, leading=FLOW_LEAD) - 5
        elif kind == "b":
            c.setFont(SANS, FLOW_SIZE)
            c.drawString(MARGIN + 5, y, "•")
            y = _text_block(c, MARGIN + FLOW_INDENT, y, b[1], width - FLOW_INDENT,
                            size=FLOW_SIZE, leading=FLOW_LEAD) - 4
        elif kind == "n":
            c.setFont(SANS_BOLD, FLOW_SIZE)
            c.drawRightString(MARGIN + FLOW_INDENT - 5, y, b[1])
            y = _text_block(c, MARGIN + FLOW_INDENT, y, b[2], width - FLOW_INDENT,
                            size=FLOW_SIZE, leading=FLOW_LEAD) - 4
        elif kind == "kv":
            c.setFont(SANS_BOLD, FLOW_SIZE)
            c.drawString(MARGIN, y, b[1])
            y = _text_block(c, MARGIN + KV_LABEL_W, y, b[2], width - KV_LABEL_W,
                            size=FLOW_SIZE, leading=FLOW_LEAD) - 3


def _centre_page(pages: list[ChartPage], cc: int, cr: int) -> ChartPage:
    return next(pg for pg in pages if pg.cols[0] <= cc <= pg.cols[1] and pg.rows[0] <= cr <= pg.rows[1])


def guide_blocks(d: _Doc, pages: list[ChartPage], first_chart_pdf_page: int, legend_pdf_page: int) -> list[Block]:
    """The step-by-step "how to use this pattern" text, written from the chart itself."""
    p, i, o = d.pattern, d.pattern.info, d.options
    level, why = calc.skill_level(p)
    size = calc.finished_size(p.width, p.height, i.fabric_count)
    cut = calc.fabric_cut_size(p.width, p.height, i.fabric_count, i.margin_in)
    cc, cr = p.centre
    centre_pg = _centre_page(pages, cc, cr)
    total_skeins = sum(calc.skeins_needed(e.count, i.fabric_count, i.strands) for e in p.palette)
    codes = ", ".join(e.thread.code for e in p.palette)
    other_counts = "; ".join(f"{n} count: {calc.finished_size(p.width, p.height, n).text()}"
                             for n in calc.FABRIC_COUNTS if n != i.fabric_count)
    blocks: list[Block] = [
        ("h", "About this pattern"),
        ("kv", "Skill level", f"{level} ({why})"),
        ("kv", "Design size", f"{p.width} × {p.height} stitches, {p.stitched_cells:,} full cross stitches"),
        ("kv", "Finished size", f"{size.text()} on {i.fabric_count} count fabric"),
        ("kv", "On other fabrics", other_counts),
        ("kv", "Stitches used", "Full cross stitch only (no backstitch, fractional stitches or beads)"),
        ("h", "Materials"),
        ("b", f"Fabric: {i.fabric_count} count {i.fabric_colour}, cut to {cut.text()} "
              f"(the design plus {i.margin_in:g} in spare on every side for framing)."),
        ("b", f"Thread: {len(p.palette)} colours of DMC six-strand embroidery floss, about {total_skeins} skeins in "
              f"total. DMC numbers: {codes}. Amounts for each colour are in the thread key on page "
              f"{legend_pdf_page}."),
        ("b", f"Needle: {calc.needle_for(i.fabric_count).lower()}, with a blunt tip that slips between the "
              "fabric threads."),
        ("b", "Embroidery hoop or frame, small sharp scissors, and a pencil or highlighter to mark the chart."),
        ("b", "Optional: a thread organiser or card with holes, to keep each colour with its symbol."),
        ("h", "Reading the chart"),
        ("b", "Each square on the chart is one full cross stitch. The symbol tells you which thread to use; "
              "find the symbol in the thread key." + (" In this edition the square is also filled with the "
                                                       "thread colour." if d.profile.colour else "")),
        ("b", f"Chart pages start on page {first_chart_pdf_page}. Bold lines are drawn every 10 squares and "
              "numbered on all four sides, so you can count your place quickly."),
        ("b", "Blank squares are not stitched; the fabric shows through."),
        ("h", "Step by step"),
        ("n", "1.", "Prepare the fabric. Cut it to size, then stop the edges fraying with masking tape, a zigzag "
                    "machine stitch or a simple overcast stitch by hand."),
        ("n", "2.", "Find the centre. Fold the fabric in half and in half again and mark the centre with a pin "
                    f"or a line of tacking thread. On the chart, the triangles point to the centre: column {cc}, "
                    f"row {cr}, on chart page {centre_pg.number} (PDF page "
                    f"{first_chart_pdf_page + centre_pg.number - 1})."),
        ("n", "3.", "Put the fabric in the hoop so it is firm like a drum but not stretched out of shape."),
        ("n", "4.", f"Prepare the thread. Cut a length of about 45 cm (18 in), pull out single strands and put "
                    f"{i.strands} back together. Label each colour with its symbol before you begin."),
        ("n", "5.", "Start without a knot. Leave a tail of about 3 cm at the back and hold it there so your first "
                    "few stitches cover it" + (", or use a loop start: fold one strand in half, stitch the first "
                                               "half cross and pass the needle through the loop at the back."
                                               if i.strands == 2 else ".")),
        ("n", "6.", "Make each cross in two halves: from bottom left to top right, then from bottom right to top "
                    "left. Keep every top stitch lying the same way so the finished piece looks smooth. For a "
                    "row of one colour, stitch all the first halves along the row, then come back to cross them."),
        ("n", "7.", "Start at the centre and work outwards, one colour at a time in each area. Do not carry the "
                    "thread more than 2 or 3 squares across the back, or it may show through; finish and start "
                    "again instead."),
        ("n", "8.", "Finish each thread by passing it under 4 or 5 stitches on the back, then trim it close. "
                    "Do not use knots; they make bumps under the fabric."),
        ("n", "9.", "Mark finished areas on a printed copy of the chart with a pencil or highlighter, so you always "
                    "know where you are."
                    + (" Rows or columns repeated on neighbouring pages (before the dashed line) are stitched "
                       "only once." if any(pg.overlap_left or pg.overlap_top for pg in pages) else "")),
        ("h", "Finishing touches"),
        ("b", "Check the stitching against the chart for any missed squares before you take it out of the hoop."),
        ("b", "If needed, wash the piece by hand in cool water with a little mild soap, rinse well and roll it in "
              "a clean towel to remove the water. Do not wring it."),
        ("b", "Press it face down on a thick, soft towel with a warm iron, so the stitches stay raised."),
        ("b", "Frame it, mount it in a hoop or make it into a cushion, card or bag, keeping the spare fabric "
              "around the design for mounting."),
        ("h", "Care"),
        ("b", "Hand wash in cool water with mild soap. No bleach, no tumble drying."),
        ("b", "Dry flat away from direct sunlight, and iron on the reverse side over a towel."),
        ("b", "Keep framed pieces out of strong sunlight so the colours stay bright."),
    ]
    if o.connect_text:
        blocks += [("h", "Let's connect"), ("p", o.connect_text)]
    return blocks


def license_blocks(d: _Doc) -> list[Block]:
    p, i, o = d.pattern, d.pattern.info, d.options
    blocks: list[Block] = [
        ("kv", "Pattern", p.info.title),
        ("kv", "Designer", i.designer or o.shop_name),
        ("kv", "Shop", o.shop_name),
        # (label differs from the footer so the footer text stays unique on the page)
        ("kv", "Copyright notice", COPYRIGHT_NOTICE.removeprefix("Copyright ").strip() + ". All rights reserved."),
        ("h", "License"),
    ]
    for line in o.license_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line[0] in "•-*":
            blocks.append(("b", line.lstrip("•-* ").strip()))
        else:
            blocks.append(("p", line))
    return blocks


# --------------------------------------------------------------------------- legend


LEGEND_ROW = 15.0


def _legend_rows_per_page(page_h: float) -> int:
    return int((page_h - 2 * MARGIN - 42 - 70 - FOOTER) // LEGEND_ROW)


def _legend(c: Canvas, d: _Doc, entries: list[int], first: bool, full: bool) -> None:
    p, i = d.pattern, d.pattern.info
    W = d.page_w
    y = _heading(c, d, "Thread key" + ("" if first else " (continued)"))
    if first:
        y = _text_block(
            c, MARGIN, y,
            f"Full cross stitch: use {i.strands} strands. 'Stitches' is the number of full cross stitches "
            f"(chart squares) in that colour. Skeins are estimates for {i.fabric_count} count fabric with "
            f"{i.strands} strands and about 40 % extra for starting, finishing and waste (a DMC skein is 8 m).",
            W - 2 * MARGIN, size=9, leading=12)
        y -= 6
    cols = [("Symbol", MARGIN)]
    if d.profile.colour:
        cols.append(("Colour", MARGIN + 48))
    cols += [("DMC", MARGIN + 96), ("Name", MARGIN + 140)]
    if full:
        cols += [("Stitches", W - MARGIN - 150), ("Strands", W - MARGIN - 90), ("Skeins", W - MARGIN - 35)]
    else:
        cols += [("Strands", W - MARGIN - 60)]
    c.setFont(SANS_BOLD, 9)
    for name, x in cols:
        c.drawString(x, y, name)
    y -= 5
    c.setLineWidth(0.6)
    c.line(MARGIN, y, W - MARGIN, y)
    y -= LEGEND_ROW - 2
    for idx in entries:
        e = p.palette[idx]
        sym_size = 11
        c.setFont(SYMBOL, sym_size)
        c.setFillGray(0.5 if idx == d.dominant_grey else 0)
        c.drawCentredString(MARGIN + 14, y, e.symbol)
        c.setFillGray(0)
        if d.profile.colour:
            _rgb(c, e.thread.rgb)
            c.setStrokeGray(0.4)
            c.setLineWidth(0.4)
            c.rect(MARGIN + 48, y - 3, 28, 12, stroke=1, fill=1)
            c.setFillGray(_symbol_on(e.thread.rgb))
            c.setFont(SYMBOL, 9)
            c.drawCentredString(MARGIN + 62, y, e.symbol)
            c.setFillGray(0)
        c.setFont(SANS, 9)
        c.drawString(MARGIN + 96, y, e.thread.code)
        name_w = (W - MARGIN - 155) - (MARGIN + 140) if full else (W - MARGIN - 65) - (MARGIN + 140)
        name = e.thread.name
        while stringWidth(name, SANS, 9) > name_w and len(name) > 4:
            name = name[:-2] + "…"
        c.drawString(MARGIN + 140, y, name)
        if full:
            c.drawRightString(W - MARGIN - 105, y, f"{e.count:,}")
            c.drawRightString(W - MARGIN - 55, y, str(i.strands))
            c.drawRightString(W - MARGIN - 5, y, str(calc.skeins_needed(e.count, i.fabric_count, i.strands)))
        else:
            c.drawRightString(W - MARGIN - 25, y, str(i.strands))
        c.setStrokeGray(0.85)
        c.setLineWidth(0.3)
        c.line(MARGIN, y - 4.5, W - MARGIN, y - 4.5)
        c.setStrokeGray(0)
        y -= LEGEND_ROW
    if full and entries and entries[-1] == len(p.palette) - 1:
        c.setLineWidth(0.6)
        c.line(MARGIN, y + LEGEND_ROW - 4.5, W - MARGIN, y + LEGEND_ROW - 4.5)
        c.setFont(SANS_BOLD, 9)
        c.drawString(MARGIN + 140, y, f"Total: {len(p.palette)} colours")
        c.drawRightString(W - MARGIN - 105, y, f"{p.stitched_cells:,}")
        total = sum(calc.skeins_needed(e.count, i.fabric_count, i.strands) for e in p.palette)
        c.drawRightString(W - MARGIN - 5, y, str(total))


# --------------------------------------------------------------------------- export


def chart_geometry(page_w: float, page_h: float, cs: float) -> tuple[int, int]:
    cols = int((page_w - 2 * MARGIN - 2 * GUTTER) // cs)
    rows = int((page_h - 2 * MARGIN - HEADER - FOOTER - 2 * GUTTER) // cs)
    return cols, rows


def export_pdf(pattern: Pattern, profile_key: str, page_size: str = "A4", overlap: int = 3,
               cell_size: float = 9.0, options: ExportOptions | None = None) -> bytes:
    if profile_key not in PROFILES:
        raise ValueError(f"Unknown profile {profile_key}")
    if page_size.upper() not in PAGE_SIZES:
        raise ValueError(f"Unknown page size {page_size}")
    if not 0 <= overlap <= 5:
        raise ValueError("Overlap must be 0-5")
    register_fonts()
    profile = PROFILES[profile_key]
    page_w, page_h = PAGE_SIZES[page_size.upper()]

    if profile.single_chart_page:
        cs = 10.0
        pages = plan_pages(pattern.width, pattern.height, pattern.width, pattern.height, 0)
    else:
        cs = cell_size
        cpp, rpp = chart_geometry(page_w, page_h, cs)
        pages = plan_pages(pattern.width, pattern.height, cpp, rpp, overlap)
    require_valid(pattern, pages=pages, glyphs=symbol_glyphs())

    d = _Doc(pattern, profile, page_w, page_h, options=options or ExportOptions())
    if not profile.colour and pattern.palette and pattern.palette[0].count / max(1, pattern.stitched_cells) >= 0.25:
        d.dominant_grey = 0
    if profile.single_chart_page:
        d.dominant_grey = None  # Pattern Keeper: plain black symbols only

    buf = io.BytesIO()
    c = Canvas(buf, pagesize=(page_w, page_h), pageCompression=1, initialFontName=SANS, initialFontSize=9)
    c.setTitle(f"{pattern.info.title} - {profile.label}")
    c.setAuthor(pattern.info.designer or "Threadelle")
    c.setCreator(f"Threadelle Pattern Studio {__version__}")
    c.setSubject("Counted cross stitch chart")

    if profile.single_chart_page:
        _export_pk(c, d, pages[0], cs)
    else:
        rpp_legend = _legend_rows_per_page(page_h)
        legend_chunks = [list(range(k, min(k + rpp_legend, len(pattern.palette))))
                         for k in range(0, len(pattern.palette), rpp_legend)]
        text_w = page_w - 2 * MARGIN
        guide_on = profile.front_matter and d.options.guide
        # The guide quotes page numbers that depend on how many guide pages there are:
        # lay it out again until the count settles (once or twice in practice).
        guide_pages: list[list[Block]] = []
        for _ in range(5):
            front = (2 + len(guide_pages)) if profile.front_matter else 0
            first_chart = front + 1
            legend_page = front + len(pages) + 1
            if not guide_on:
                break
            laid = _paginate(guide_blocks(d, pages, first_chart, legend_page), text_w, page_h)
            settled = len(laid) == len(guide_pages)
            guide_pages = laid
            if settled:
                break
        license_pages = _paginate(license_blocks(d), text_w, page_h) if d.options.license else []
        d.total_pages = front + len(pages) + len(legend_chunks) + len(license_pages)
        if profile.front_matter:
            _new_page(c, d)
            _cover(c, d)
            _footer(c, d, page_w)
            _new_page(c, d)
            _instructions(c, d, pages, overlap, first_chart, legend_page)
            _footer(c, d, page_w)
            for k, blocks in enumerate(guide_pages):
                _new_page(c, d)
                _heading(c, d, "Step-by-step guide" + (" (continued)" if k else ""))
                _draw_blocks(c, d, blocks)
                _footer(c, d, page_w)
        n_col_pages = max(pg.page_col for pg in pages)
        n_row_pages = max(pg.page_row for pg in pages)
        for pg in pages:
            _new_page(c, d)
            _chart_page(c, d, pg, pages, cs, n_col_pages, n_row_pages)
            _footer(c, d, page_w)
        for k, chunk in enumerate(legend_chunks):
            _new_page(c, d)
            _legend(c, d, chunk, first=k == 0, full=True)
            _footer(c, d, page_w)
        _license_pages(c, d, license_pages)
    c.showPage()
    c.save()
    data = buf.getvalue()

    if not profile.colour:
        problems = colour_problems(data)
        if problems:
            raise ExportError("Black & white export contains colour: " + "; ".join(problems[:5]))
    return data


def _license_pages(c: Canvas, d: _Doc, pages: list[list[Block]]) -> None:
    for k, blocks in enumerate(pages):
        _new_page(c, d, (d.page_w, d.page_h))
        _heading(c, d, "Terms of use" + (" (continued)" if k else ""))
        _draw_blocks(c, d, blocks)
        _footer(c, d, d.page_w)


def _chart_page(c: Canvas, d: _Doc, pg: ChartPage, pages: list[ChartPage], cs: float,
                n_col_pages: int, n_row_pages: int) -> None:
    W, H = d.page_w, d.page_h
    c.setFont(SANS_BOLD, 11)
    c.drawString(MARGIN, H - MARGIN - 10, d.pattern.info.title[:60])
    c.setFont(SANS, 8)
    c.setFillGray(0.3)
    c.drawString(MARGIN, H - MARGIN - 23,
                 f"Chart page {pg.number} of {len(pages)} · columns {pg.cols[0]}-{pg.cols[1]} · "
                 f"rows {pg.rows[0]}-{pg.rows[1]}")
    c.setFillGray(0)
    # mini page map (top right): this page is dark
    cell = 7
    mx = W - MARGIN - n_col_pages * cell
    my = H - MARGIN - 4
    for other in pages:
        c.setFillGray(0.15 if other.number == pg.number else 0.88)
        c.setStrokeGray(0.4)
        c.setLineWidth(0.4)
        c.rect(mx + (other.page_col - 1) * cell, my - other.page_row * cell, cell, cell, stroke=1, fill=1)
    c.setFillGray(0)
    c.setStrokeGray(0)
    ncols = pg.cols[1] - pg.cols[0] + 1
    gw = ncols * cs
    x0 = max(MARGIN + GUTTER, (W - gw) / 2)
    ytop = H - MARGIN - HEADER - GUTTER + 6
    _ = n_row_pages
    draw_chart(c, d, pg.cols, pg.rows, x0, ytop, cs, pg.overlap_left, pg.overlap_top)


def _export_pk(c: Canvas, d: _Doc, pg: ChartPage, cs: float) -> None:
    p = d.pattern
    chart_w = p.width * cs + 2 * (MARGIN + GUTTER + 6)
    chart_h = p.height * cs + 2 * MARGIN + HEADER + FOOTER + 2 * GUTTER
    W, H = max(chart_w, 420.0), max(chart_h, 420.0)
    per = _legend_rows_per_page(A4[1])
    chunks = [list(range(k, min(k + per, len(p.palette)))) for k in range(0, len(p.palette), per)]
    a4_w = A4[0]
    license_pages = _paginate(license_blocks(d), a4_w - 2 * MARGIN, A4[1]) if d.options.license else []
    d.total_pages = 1 + len(chunks) + len(license_pages)
    _new_page(c, d, (W, H))
    c.setFont(SANS_BOLD, 12)
    c.drawString(MARGIN, H - MARGIN - 10, p.info.title[:80])
    c.setFont(SANS, 8)
    c.drawString(MARGIN, H - MARGIN - 23, f"{p.width} × {p.height} stitches · {len(p.palette)} colours · "
                 "Pattern Keeper edition (whole chart on this page; thread key follows)")
    x0 = (W - p.width * cs) / 2
    ytop = H - MARGIN - HEADER - GUTTER + 6
    draw_chart(c, d, pg.cols, pg.rows, x0, ytop, cs)
    _footer(c, d, W, H)
    # thread key on A4 portrait pages, same symbol font as the chart
    for k, chunk in enumerate(chunks):
        _new_page(c, d, A4)
        d.page_w, d.page_h = A4
        _legend(c, d, chunk, first=k == 0, full=True)
        _footer(c, d, A4[0])
    d.page_w, d.page_h = A4
    _license_pages(c, d, license_pages)
