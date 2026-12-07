"""Shop-wide publishing settings: shop name, license (terms of use) text and the
"let's connect" note that every exported PDF carries.

Stored as ``storage/settings.json`` (plain JSON, written atomically, included in backups).
``{shop}`` in any text is replaced by the shop name when a PDF is made.
"""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

from app.core.config import get_settings

logger = logging.getLogger(__name__)

DEFAULT_SHOP = "QuietCrossStitch"
DEFAULT_LICENSE = (
    "This pattern is for your personal use only.\n"
    "• You may not copy, share, distribute, resell or claim this pattern (or any part of it, including "
    "the chart and the pictures) as your own, in print or digital form.\n"
    "• You may sell finished items you stitched yourself from this pattern, in small handmade quantities, "
    "as long as you credit {shop} as the designer.\n"
    "• Please do not upload this file to file-sharing sites or groups.\n"
    "If you have a question about the pattern, please contact {shop}. "
    "Thank you for supporting a small independent designer!"
)
DEFAULT_CONNECT = (
    "We would love to see your finished piece! Share a photo and tag {shop}, "
    "and leave a review if you enjoyed stitching this pattern."
)
DEFAULT_WATERMARK = "FREE SAMPLE · {shop}"

DEFAULTS = {
    "shop_name": DEFAULT_SHOP,
    "license_text": DEFAULT_LICENSE,
    "connect_text": DEFAULT_CONNECT,
    "watermark_text": DEFAULT_WATERMARK,
}
LIMITS = {"shop_name": 80, "license_text": 3000, "connect_text": 600, "watermark_text": 60}

_lock = threading.Lock()


def path() -> Path:
    return get_settings().storage_dir / "settings.json"


def load() -> dict:
    """Current settings; missing or empty values fall back to the defaults."""
    data: dict = {}
    p = path()
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            logger.warning("Unreadable %s; using default publishing settings", p)
    out = dict(DEFAULTS)
    for k in DEFAULTS:
        v = data.get(k)
        if isinstance(v, str) and v.strip():
            out[k] = v.strip()
    return out


def save(changes: dict) -> tuple[dict, bool]:
    """Applies changes (empty text = back to default). Returns (settings, changed)."""
    from app.projects.store import atomic_write  # local import: store imports nothing from here

    with _lock:
        before = load()
        after = dict(before)
        for k, v in changes.items():
            if k not in DEFAULTS or v is None:
                continue
            v = str(v).strip()[: LIMITS[k]]
            after[k] = v or DEFAULTS[k]
        changed = after != before
        if changed or not path().is_file():
            stored = {k: after[k] for k in DEFAULTS}
            atomic_write(path(), json.dumps(stored, indent=2, ensure_ascii=False).encode("utf-8"))
    return after, changed


def fill(text: str, shop: str) -> str:
    return text.replace("{shop}", shop)
