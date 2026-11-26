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
from ui.game_view import progress, render_game  # noqa: E402
from ui.lab_view import render_lab  # noqa: E402
from ui.brand import ICON_PATH, mark_data_uri  # noqa: E402
from ui.intro import intro_pending, open_menu, render_intro  # noqa: E402
from ui.theme import inject_theme  # noqa: E402

st.set_page_config(page_title="طيف | مين مخرّب على الدكتور؟", page_icon=str(ICON_PATH) if ICON_PATH.exists() else "📡", layout="wide", initial_sidebar_state="auto")
inject_theme()

# Title screen: a cinematic intro film, then the game menu (START · OPTIONS · EXIT).
st.session_state["intro_active"] = intro_pending()
if st.session_state["intro_active"]:
    render_intro()

MODES = {"game": "🎮 القضية", "lab": "🔬 المختبر الحر"}


def sidebar() -> str:
    with st.sidebar:
        st.markdown(
            f'<div class="brand"><div class="logo"><img src="{mark_data_uri()}" alt="TAYF"></div><div><b>طيف · TAYF</b>'
            '<span>مختبر التحقيق الجنائي في الإشارات اللاسلكية</span></div></div>',
            unsafe_allow_html=True,
        )
        mode = st.segmented_control("الوضع", list(MODES), default="game", key="mode",
                                    format_func=MODES.get, label_visibility="collapsed") or "game"
        if mode == "game":
            prog = progress()
            run = st.session_state.get("run")
            title, icon = engine.rank_for(prog.total_stars)
            current = f"{run.level['icon']} {run.level['id']}" if run else "🗺️"
            st.markdown(
                f'''<div class="dossier"><div class="kicker">ملف المحقق</div>
                <div class="rank"><span class="ic">{icon}</span><div><b>{title}</b><span>الرتبة حسب النجوم</span></div></div>
                <div class="rows"><div>النجوم<b>⭐ {prog.total_stars}/{engine.MAX_STARS}</b></div><div>المحلولة<b>{prog.solved}/{len(LEVELS)}</b></div>
                <div>المستوى الحالي<b>{current}</b></div><div>أفضل نقاط<b>{sum(prog.best_points.values())}</b></div></div></div>''',
                unsafe_allow_html=True,
            )
            items = []
            for lv in LEVELS:
                got = prog.stars.get(lv["id"], 0)
                now = run is not None and run.level["id"] == lv["id"]
                state = "done" if got else ("now" if now else "")
                label = "★" * got + "☆" * (3 - got) if got else ("◉ الآن" if now else ("مفتوح" if prog.is_unlocked(lv["id"]) else "🔒"))
                items.append(f'<li class="{state}">{lv["icon"]} {lv["id"]}. {lv["title"]}<span class="st">{label}</span></li>')
            st.markdown(f'<div class="dossier"><div class="kicker">القضايا</div><ul class="caselist">{"".join(items)}</ul></div>',
                        unsafe_allow_html=True)
            if run is not None and st.button("🗺️ خريطة القضايا", key="side_map", width="stretch"):
                st.session_state["run"] = None
                st.rerun()
            st.button("🏠 القائمة الرئيسية", key="open_menu", on_click=open_menu, width="stretch")
            st.markdown('<p class="side-note">💡 نصيحة: قارن دايماً بين RSSI و SNR قبل ما تتهم. '
                        'كل البيانات محاكاة تعليمية ولا يوجد اتصال بأي شبكة حقيقية.</p>', unsafe_allow_html=True)
    return mode


if sidebar() == "game":
    render_game()
else:
    render_lab()
