"""طيف — «اقلب الأدوار: إنت المخرّب», full screen (the model is ``game/saboteur.py``).

``ui/saboteur.html`` shows three sabotage missions: four knobs (one per suspect's method), the stream's SNR
over time against the target, and the doctor's four signs filling in live. «نفّذ الخطة» asks for his ruling.
The page runs the same model in the browser from ``saboteur.model_data()``; best stars stay in the browser.
Opened from the map («🦹 إنت المخرّب»).
"""
from __future__ import annotations

import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from game import saboteur

SAB_HTML = pathlib.Path(__file__).with_name("saboteur.html")

_FULL = """<style>
  .st-key-sab_full { position: fixed !important; inset: 0; z-index: 999993; margin: 0 !important; padding: 0 !important;
    gap: 0 !important; background: #0b0710; animation: sab-in .45s ease-out both; }
  .st-key-sab_full .stElementContainer:has(iframe), .st-key-sab_full iframe {
    width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
  .st-key-sab_full iframe { border: 0; display: block; }
  .st-key-sab_close { position: fixed !important; z-index: 999994; top: 14px; left: 16px; width: 150px; }
  html, body { overflow: hidden !important; }
  @keyframes sab-in { from { opacity: 0; filter: hue-rotate(40deg); } to { opacity: 1; filter: none; } }
</style>"""


def open_saboteur() -> None:
    st.session_state["saboteur"] = True


def close_saboteur() -> None:
    st.session_state.pop("saboteur", None)


def render_saboteur() -> bool:
    if not st.session_state.get("saboteur"):
        return False
    page = SAB_HTML.read_text(encoding="utf-8").replace(
        "/*__SAB__*/", "window.SAB=" + json.dumps(saboteur.model_data(), ensure_ascii=False) + ";", 1)
    st.markdown(_FULL, unsafe_allow_html=True)
    with st.container(key="sab_full"):
        components.html(page, height=900, scrolling=False)
        st.button("✕ ارجع محقق", key="sab_close", on_click=close_saboteur, type="primary", width="stretch")
    return True
