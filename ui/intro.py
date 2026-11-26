"""طيف — المقدمة السينمائية: TAYF · BY FAROUQ SHAHEEN.

A self-contained HTML/Canvas/WebAudio film (``ui/intro.html``) shown full-screen
over the app on the first visit of a session. It starts on a "press to start"
gate (browsers only allow sound after a click), and hides itself when it ends.
"""
from __future__ import annotations

import pathlib

import streamlit as st
import streamlit.components.v1 as components

INTRO_HTML = pathlib.Path(__file__).with_name("intro.html")

_FULLSCREEN_CSS = """
<style>
.st-key-tayf_intro { position: fixed !important; inset: 0 !important; z-index: 1000001 !important; margin: 0 !important; }
.st-key-tayf_intro iframe { position: fixed !important; inset: 0 !important; width: 100vw !important; height: 100vh !important;
  border: 0 !important; background: #000; z-index: 1000001 !important; }
/* the main column is its own stacking context: lift it above the sidebar and header while the intro plays */
[data-testid="stAppViewContainer"]:has(.st-key-tayf_intro:not(.tayf-done)),
[data-testid="stMain"]:has(.st-key-tayf_intro:not(.tayf-done)),
.block-container:has(.st-key-tayf_intro:not(.tayf-done)) { position: relative; z-index: 1000001 !important; }
.stApp:has(.st-key-tayf_intro:not(.tayf-done)) [data-testid="stHeader"],
.stApp:has(.st-key-tayf_intro:not(.tayf-done)) [data-testid="stSidebar"],
.stApp:has(.st-key-tayf_intro:not(.tayf-done)) [data-testid="stSidebarCollapsedControl"],
.stApp:has(.st-key-tayf_intro:not(.tayf-done)) [data-testid="stToolbar"] { visibility: hidden !important; }
</style>
"""


def intro_pending() -> bool:
    """True on the run that should show the intro (first visit, or after "watch the intro")."""
    return not st.session_state.get("intro_seen", False)


def render_intro() -> None:
    """Overlay the cinematic intro; it is shown once until replay_intro() is called."""
    st.session_state["intro_seen"] = True
    st.markdown(_FULLSCREEN_CSS, unsafe_allow_html=True)
    with st.container(key="tayf_intro"):
        components.html(INTRO_HTML.read_text(encoding="utf-8"), height=10, scrolling=False)


def replay_intro() -> None:
    st.session_state["intro_seen"] = False
