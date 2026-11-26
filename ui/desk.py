"""طيف — the accusation desk: the suspects' files on a detective's desk.

``ui/desk.html`` draws the scene (folders under a lamp; a chosen file flies up,
opens, and gets stamped «مُتَّهَم»). After the stamp it clicks one of the
hidden Streamlit buttons below, so the accusation goes through the normal
``engine.accuse`` path and the doctor reacts as before.
"""
from __future__ import annotations

import json
import pathlib
from typing import Callable

import streamlit as st
import streamlit.components.v1 as components

from game import engine
from game.script import SUSPECT_KEYS, SUSPECT_PROFILES, SUSPECTS
from ui.brand import icon_data_uri

DESK_HTML = pathlib.Path(__file__).with_name("desk.html")
DESK_HEIGHT = 560

_HIDE = "<style>.st-key-desk_actions{display:none !important}</style>"


def _state(run: engine.LevelRun, name: str) -> str:
    if run.status in ("solved", "lost") and name == run.culprit:
        return "guilty"
    return "cleared" if name in run.wrong else "open"


def desk_data(run: engine.LevelRun) -> dict:
    lv = run.level
    suspects = []
    for name in SUSPECTS:
        p = SUSPECT_PROFILES[name]
        suspects.append({"key": SUSPECT_KEYS[name], "name": p["name"], "role": p["role"], "avatar": p["avatar"], "color": p["color"],
                         "english": p["english"], "method": p["method"], "modus": p["modus"], "tell": p["tell"], "state": _state(run, name)})
    return {"mode": run.status, "hearts": run.hearts, "maxHearts": engine.START_HEARTS,
            "case": {"id": lv["id"], "title": lv["title"]}, "suspects": suspects}


def render_desk(run: engine.LevelRun, on_accuse: Callable[[str], None]) -> None:
    page = DESK_HTML.read_text(encoding="utf-8")
    page = page.replace("<!--MARK-->", f'<img src="{icon_data_uri(4)}" alt="" style="width:100%;image-rendering:pixelated">', 1)
    page = page.replace("/*__KIT__*/", pathlib.Path(__file__).with_name("pixel_kit.js").read_text(encoding="utf-8"), 1)
    page = page.replace("/*__DESK__*/", "window.DESK=" + json.dumps(desk_data(run), ensure_ascii=False) + ";", 1)
    components.html(page, height=DESK_HEIGHT, scrolling=False)
    if run.status == "investigating":
        st.markdown(_HIDE, unsafe_allow_html=True)
        with st.container(key="desk_actions"):
            for name in SUSPECTS:
                st.button(name, key=f"btn_accuse_{SUSPECT_KEYS[name]}", on_click=on_accuse, args=(name,), disabled=name in run.wrong)
