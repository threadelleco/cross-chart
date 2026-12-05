"""Embedded fonts. Bitstream Vera ships with ReportLab under a free licence
(reportlab/fonts/bitstream-vera-license.txt). TrueType fonts are embedded
(subset) in every PDF, so symbols stay real, selectable text."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_DIR = Path(reportlab.__file__).resolve().parent / "fonts"
SANS, SANS_BOLD, SYMBOL = "TSans", "TSans-Bold", "TSymbol"


@lru_cache
def register_fonts() -> None:
    pdfmetrics.registerFont(TTFont(SANS, str(FONT_DIR / "Vera.ttf")))
    pdfmetrics.registerFont(TTFont(SANS_BOLD, str(FONT_DIR / "VeraBd.ttf")))
    pdfmetrics.registerFont(TTFont(SYMBOL, str(FONT_DIR / "VeraBd.ttf")))


@lru_cache
def symbol_glyphs() -> frozenset[str]:
    """Characters the symbol font can really draw."""
    register_fonts()
    font = pdfmetrics.getFont(SYMBOL)
    return frozenset(chr(cp) for cp in font.face.charToGlyph)
