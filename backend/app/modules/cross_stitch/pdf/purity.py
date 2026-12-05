"""Check that a PDF uses only black, white and grey (for the black & white edition)."""

from __future__ import annotations

import io

from pypdf import PdfReader
from pypdf.generic import ContentStream

_GREY_SPACES = {"/DeviceGray", "/CalGray"}


def colour_problems(pdf: bytes, tol: float = 1e-3) -> list[str]:
    problems: list[str] = []
    reader = PdfReader(io.BytesIO(pdf))
    for n, page in enumerate(reader.pages, 1):
        contents = page.get_contents()
        if contents is not None:
            for operands, op in ContentStream(contents, reader).operations:
                o = op.decode("latin-1") if isinstance(op, bytes) else op
                vals = [float(v) for v in operands if isinstance(v, (int, float)) or hasattr(v, "as_numeric")]
                if o in ("rg", "RG", "sc", "SC", "scn", "SCN") and len(vals) == 3:
                    if max(vals) - min(vals) > tol:
                        problems.append(f"page {n}: colour {o} {vals}")
                elif o in ("k", "K") and len(vals) == 4 and max(vals[:3]) > tol:
                    problems.append(f"page {n}: CMYK colour {vals}")
        xobjects = page.get("/Resources", {}).get("/XObject", {})
        for name, ref in getattr(xobjects, "items", lambda: [])():
            xo = ref.get_object()
            if xo.get("/Subtype") == "/Image":
                cs = xo.get("/ColorSpace")
                if str(cs) not in _GREY_SPACES:
                    problems.append(f"page {n}: image {name} uses {cs}")
    return problems
