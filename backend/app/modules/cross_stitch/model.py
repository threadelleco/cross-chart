"""Cross stitch pattern data model.

The Pattern is the single source of truth. PDFs are always regenerated from it.
Grid cells hold an index into ``palette`` or ``EMPTY`` (-1) for an unstitched cell.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

EMPTY = -1
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Thread:
    brand: str
    code: str
    name: str
    rgb: tuple[int, int, int]

    @property
    def hex(self) -> str:
        return "#{:02X}{:02X}{:02X}".format(*self.rgb)

    @property
    def label(self) -> str:
        return f"{self.brand} {self.code}"


@dataclass
class PaletteEntry:
    thread: Thread
    symbol: str
    count: int = 0


@dataclass
class PatternInfo:
    title: str = "Untitled cross stitch"
    designer: str = ""
    copyright: str = ""
    version: str = "1.0"
    fabric_count: int = 14          # stitches per inch the designer recommends
    fabric_colour: str = "White Aida"
    strands: int = 2                # strands used for full cross stitches
    margin_in: float = 3.0          # extra fabric on every side for framing
    created: str = field(default_factory=lambda: datetime.now(UTC).strftime("%Y-%m-%d"))


@dataclass
class Pattern:
    width: int
    height: int
    grid: list[list[int]]           # grid[row][col]
    palette: list[PaletteEntry]
    info: PatternInfo = field(default_factory=PatternInfo)
    pattern_type: str = "cross_stitch"
    schema_version: int = SCHEMA_VERSION

    # ---- derived data -------------------------------------------------
    def recount(self) -> None:
        counts = [0] * len(self.palette)
        for row in self.grid:
            for v in row:
                if v != EMPTY:
                    counts[v] += 1
        for entry, n in zip(self.palette, counts, strict=True):
            entry.count = n

    @property
    def stitched_cells(self) -> int:
        return sum(1 for row in self.grid for v in row if v != EMPTY)

    @property
    def centre(self) -> tuple[int, int]:
        """1-based (column, row) of the centre stitch."""
        return (self.width + 1) // 2, (self.height + 1) // 2

    # ---- serialisation ------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "pattern_type": self.pattern_type,
            "schema_version": self.schema_version,
            "width": self.width,
            "height": self.height,
            "info": asdict(self.info),
            "palette": [
                {
                    "brand": e.thread.brand,
                    "code": e.thread.code,
                    "name": e.thread.name,
                    "rgb": list(e.thread.rgb),
                    "hex": e.thread.hex,
                    "symbol": e.symbol,
                    "count": e.count,
                }
                for e in self.palette
            ],
            "grid": self.grid,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Pattern:
        if d.get("pattern_type") != "cross_stitch":
            raise ValueError("Not a cross stitch pattern")
        palette = [
            PaletteEntry(Thread(p["brand"], p["code"], p["name"], tuple(p["rgb"])), p["symbol"], p.get("count", 0))
            for p in d["palette"]
        ]
        pat = cls(
            width=int(d["width"]),
            height=int(d["height"]),
            grid=[list(map(int, r)) for r in d["grid"]],
            palette=palette,
            info=PatternInfo(**d.get("info", {})),
            schema_version=int(d.get("schema_version", SCHEMA_VERSION)),
        )
        pat.recount()
        return pat
