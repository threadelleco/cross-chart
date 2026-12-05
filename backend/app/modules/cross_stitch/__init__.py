"""Cross stitch (counted grid chart) module.

Pipeline:  image  ->  quantize.build_pattern()  ->  Pattern (the source of truth, JSON)
           Pattern ->  pdf.export_pdf(pattern, profile)  ->  Colour / BW / Pattern Keeper PDF

Nothing here is shared with the crochet modules.
"""

from app.modules.cross_stitch.model import PaletteEntry, Pattern, Thread  # noqa: F401
