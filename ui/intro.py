"""طيف — the title screen: a cinematic intro film, then a game menu
(START · OPTIONS · EXIT, with CREDITS inside OPTIONS).

``ui/intro.html`` is a self-contained HTML/Canvas/SVG/WebAudio page shown
full-screen over the app. The film starts on its own (with a SKIP button) and
ends on the menu. START hides the overlay and clicks a hidden Streamlit
button, so the app remembers the player is in the game; until then the overlay
is rendered on every run, so a rerun never cuts the menu off.
"""
from __future__ import annotations

import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from ui.brand import logo_mark_svg

INTRO_HTML = pathlib.Path(__file__).with_name("intro.html")

_FULLSCREEN_CSS = """
<style>
.st-key-tayf_intro { position: fixed !important; inset: 0 !important; z-index: 1000001 !important; margin: 0 !important; }
.st-key-tayf_intro iframe { position: fixed !important; inset: 0 !important; width: 100vw !important; height: 100vh !important;
  border: 0 !important; background: #000; z-index: 1000001 !important; }
.st-key-tayf_menu_start { display: none !important; }
/* the main column is its own stacking context: lift it above the sidebar and header while the title screen is up */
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
    """True while the title screen should cover the app (until the player presses START)."""
    return not st.session_state.get("title_done", False)


def _start_game() -> None:
    st.session_state["title_done"] = True


def render_intro() -> None:
    """Overlay the intro film / game menu."""
    start_at = st.session_state.get("title_start_at", "intro")
    page = INTRO_HTML.read_text(encoding="utf-8")
    for slot in ("intro", "credits", "bye"):
        page = page.replace(f"<!--MARK:{slot}-->", logo_mark_svg(uid=slot), 1)
    page = page.replace("<script>", f"<script>window.TAYF_START={json.dumps(start_at)};</script><script>", 1)
    st.markdown(_FULLSCREEN_CSS, unsafe_allow_html=True)
    with st.container(key="tayf_intro"):
        components.html(page, height=10, scrolling=False)
        st.button("start", key="tayf_menu_start", on_click=_start_game)


def open_menu() -> None:
    """Back to the title screen's main menu (skips the film)."""
    st.session_state["title_done"] = False
    st.session_state["title_start_at"] = "menu"


def exit_game() -> None:
    """EXIT from inside the game: the title screen's goodbye card (a click there opens the menu again)."""
    st.session_state["title_done"] = False
    st.session_state["title_start_at"] = "bye"


def replay_intro() -> None:
    st.session_state["title_done"] = False
    st.session_state["title_start_at"] = "intro"
