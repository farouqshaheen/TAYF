"""طيف — TAYF | مختبر التحقيق الجنائي في الإشارات اللاسلكية.

وضعان:
  🎮 القضية  — لعبة «مين مخرّب على الدكتور محمد رسمي؟»
  🔬 المختبر — تحكّم حر بالرابط وكل المخططات
"""
from __future__ import annotations

import os
import sys

import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from game import engine  # noqa: E402
from game.script import LEVELS  # noqa: E402
from ui.game_view import apply_demo, game_mood, progress, render_game  # noqa: E402
from ui.music import set_mood  # noqa: E402
from ui.lab_view import render_lab  # noqa: E402
from ui.brand import ICON_PATH, mark_data_uri  # noqa: E402
from ui.intro import intro_pending, open_menu, render_intro  # noqa: E402
from ui.theme import inject_theme  # noqa: E402

st.set_page_config(page_title="طيف | مين مخرّب على الدكتور؟", page_icon=str(ICON_PATH) if ICON_PATH.exists() else "📡", layout="wide", initial_sidebar_state="expanded")
inject_theme()

# ?demo=lit: straight to the case map with every case solved (a test view, nothing saved)
apply_demo()
# Title screen: a cinematic intro film, then the game menu (START · OPTIONS · EXIT).
st.session_state["intro_active"] = intro_pending()
if st.session_state["intro_active"]:
    render_intro()

MODES = {"game": "🎮 القضية", "lab": "🔬 المختبر الحر"}


def _to_map() -> None:
    st.session_state["run"] = None


def topbar() -> str:
    """One slim bar instead of the old sidebar: brand, mode, the detective's stats, and the way back."""
    prog = progress()
    run = st.session_state.get("run")
    with st.container(key="topbar"):
        c_brand, c_mode, c_stats, c_nav = st.columns([2.3, 2.1, 3.2, 2.4], vertical_alignment="center", gap="small")
        with c_brand:
            st.markdown(f'<div class="brand"><div class="logo"><img src="{mark_data_uri()}" alt="TAYF"></div>'
                        '<div><b>طيف · TAYF</b><span>مختبر التحقيق الجنائي في الإشارات اللاسلكية</span></div></div>',
                        unsafe_allow_html=True)
        with c_mode:
            mode = st.segmented_control("الوضع", list(MODES), default="game", key="mode",
                                        format_func=MODES.get, label_visibility="collapsed") or "game"
        with c_stats:
            if mode == "game":
                title, icon = engine.rank_for(prog.total_stars)
                st.markdown(f'<div class="tb-stats"><span>{icon} <b>{title}</b></span><span>⭐ <b>{prog.total_stars}/{engine.MAX_STARS}</b></span>'
                            f'<span>📁 <b>{prog.solved}/{len(LEVELS)}</b> محلولة</span></div>', unsafe_allow_html=True)
        with c_nav:
            a, b = st.columns(2, gap="small")
            if mode == "game" and run is not None:
                a.button("🗺️ الخريطة", key="top_map", on_click=_to_map, width="stretch")
            b.button("🏠 القائمة", key="open_menu", on_click=open_menu, width="stretch")
    if mode == "game":  # the game needs no sidebar; the free lab keeps it for its controls
        st.markdown('<style>[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none!important}</style>',
                    unsafe_allow_html=True)
    return mode


if topbar() == "game":
    render_game()
    set_mood("off" if st.session_state["intro_active"] else game_mood())
else:
    render_lab()
    set_mood("off" if st.session_state["intro_active"] else "study")
