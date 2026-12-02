"""طيف — «رحلة بعيون الإشارة»: a 3D ride where the camera IS the signal, from the router to the laptop.

``ui/ride.html`` (Three.js, loaded from a CDN like the page fonts) flies a glowing orb — «you» — down a road
built for one phenomenon: the path-loss road is long and the wavefront spreads thin; the interference road
passes a red jammer flooding it with noise; on the fast-fading road spinning fans split you into copies and
the camera shakes; on the slow-fading road shelves rise in front of you one after another. Captions tell the
story and a gauge shows how strong you still are. Opened from each lesson («🎥 رحلة بعيون الإشارة»).
"""
from __future__ import annotations

import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from ui.sfx import with_sfx

RIDE_HTML = pathlib.Path(__file__).with_name("ride.html")
TOPICS = ("path_loss", "interference", "fast_fading", "slow_fading")

_FULL = """<style>
  .st-key-ride_full { position: fixed !important; inset: 0; z-index: 999997; margin: 0 !important; padding: 0 !important;
    gap: 0 !important; background: #03060c; animation: ride-in .5s ease-out both; }
  .st-key-ride_full .stElementContainer:has(iframe), .st-key-ride_full iframe {
    width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
  .st-key-ride_full iframe { border: 0; display: block; }
  .st-key-ride_close { position: fixed !important; z-index: 999998; top: 14px; left: 16px; width: 160px; }
  html, body { overflow: hidden !important; }
  @keyframes ride-in { from { opacity: 0; transform: scale(1.06); } to { opacity: 1; transform: none; } }
</style>"""


def open_ride(topic: str) -> None:
    if topic in TOPICS:
        st.session_state["ride"] = topic


def close_ride() -> None:
    st.session_state.pop("ride", None)


def ride_page(topic: str) -> str:
    return with_sfx(RIDE_HTML.read_text(encoding="utf-8").replace(
        "/*__RIDE__*/", "window.RIDE=" + json.dumps({"topic": topic}) + ";", 1))


def render_ride() -> bool:
    topic = st.session_state.get("ride")
    if topic not in TOPICS:
        return False
    st.markdown(_FULL, unsafe_allow_html=True)
    with st.container(key="ride_full"):
        components.html(ride_page(topic), height=900, scrolling=False)
        st.button("✕ ارجع للدرس", key="ride_close", on_click=close_ride, type="primary", width="stretch")
    return True
