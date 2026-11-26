"""طيف (pixel version) — the pixel stage: Dr. Rasmi without a voice.

Every doctor line is played as an RPG dialogue (typewriter text, a talking
portrait, beeps instead of speech) inside a pixel-art scene that fits the
line: the lab for briefings and clues, a spotlight and a hooded figure for a
reveal, the wrongly accused suspect for a wrong guess. With ``cutscene`` it
first plays the level's cutscene (title → office → the place → the incident)
and then the briefing; at the end it clicks the hidden ``pixel_cut_done``
button so the game moves on to the case file.
"""
from __future__ import annotations

import json
import pathlib
from typing import Callable

import streamlit as st
import streamlit.components.v1 as components

from game.script import CATCHPHRASE, LEVELS, SUSPECT_KEYS

STAGE_HTML = pathlib.Path(__file__).with_name("pixel_stage.html")
KIT_JS = pathlib.Path(__file__).with_name("pixel_kit.js")
_LEVEL_BY_KEY = {lv["key"]: lv for lv in LEVELS}


def line_context(line_key: str) -> dict:
    """Who/what the scene should show for this line."""
    ctx: dict = {}
    family, _, rest = line_key.partition("_")
    if family == "reveal" and rest in _LEVEL_BY_KEY:
        ctx["suspect"] = SUSPECT_KEYS[_LEVEL_BY_KEY[rest]["culprit"]]
    elif family in ("wrong", "hint") and rest in SUSPECT_KEYS.values():
        ctx["suspect"] = rest if family == "wrong" else None
    elif family == "clue":
        ctx["clue"] = rest
    elif line_key.startswith("lab_verdict_") and line_key.removeprefix("lab_verdict_") in SUSPECT_KEYS.values():
        ctx["suspect"] = line_key.removeprefix("lab_verdict_")
    return {k: v for k, v in ctx.items() if v}


def pixel_stage(*, text: str, line_key: str, gesture: str, serial: int | str, height: int = 560,
                cutscene: dict | None = None, time: str = "", on_cut_done: Callable[[], None] | None = None) -> None:
    data = {"mode": "cutscene" if cutscene else "talk", "text": text, "key": line_key, "gesture": gesture,
            "serial": str(serial), "cutscene": cutscene, "ctx": line_context(line_key), "time": time,
            "catchphrase": CATCHPHRASE}
    page = STAGE_HTML.read_text(encoding="utf-8")
    page = page.replace("/*__KIT__*/", KIT_JS.read_text(encoding="utf-8"), 1)
    page = page.replace("/*__STAGE__*/", "window.STAGE=" + json.dumps(data, ensure_ascii=False) + ";", 1)
    components.html(page, height=int(height), scrolling=False)
    if cutscene and on_cut_done:
        st.markdown("<style>.st-key-pixel_cut_done{display:none !important}</style>", unsafe_allow_html=True)
        st.button("done", key="pixel_cut_done", on_click=on_cut_done)
