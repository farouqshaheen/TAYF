"""طيف — the characters' pictures (rendered from their 3D models by the doctor's viewer).

``tools/render_character_portraits.py`` writes ``static/characters/<key>_bust.png`` (case files, results)
and ``<key>_full.png`` (the jail film). A suspect without a picture yet keeps their emoji avatar.
"""
from __future__ import annotations

import pathlib

STATIC = pathlib.Path(__file__).resolve().parent.parent / "static" / "characters"
# the suspects' internal ids → the file names of their models and pictures
MODEL_KEYS = {"الشبح": "rami", "الغايب": "abu_salim", "المرتجف": "walid", "الظل": "firas"}


def portrait_url(suspect: str, kind: str = "bust") -> str:
    """Served URL of a suspect's picture (kind: 'bust' | 'full'), or '' when it has not been made yet."""
    key = MODEL_KEYS.get(suspect)
    path = STATIC / f"{key}_{kind}.png" if key else None
    if not path or not path.exists():
        return ""
    return f"/app/static/characters/{path.name}?v={int(path.stat().st_mtime)}"
