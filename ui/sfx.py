"""طيف — the shared sound effects library (``static/sfx/tayf_sfx.js``), inlined into a page.

Streamlit's static server sends .js as text/plain, so pages cannot load it by URL; each page instead keeps a
``<script>/*__SFX__*/</script>`` marker that :func:`with_sfx` fills with the library's code.
"""
from __future__ import annotations

import pathlib

SFX_JS = pathlib.Path(__file__).resolve().parent.parent / "static" / "sfx" / "tayf_sfx.js"
MARKER = "/*__SFX__*/"


def with_sfx(page: str) -> str:
    return page.replace(MARKER, SFX_JS.read_text(encoding="utf-8"), 1)
