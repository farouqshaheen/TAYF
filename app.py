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
from ui.game_view import render_game  # noqa: E402
from ui.lab_view import render_lab  # noqa: E402
from ui.theme import inject_theme  # noqa: E402

st.set_page_config(page_title="طيف | مين مخرّب على الدكتور؟", page_icon="📡", layout="wide", initial_sidebar_state="auto")
inject_theme()

MODES = {"game": "🎮 القضية", "lab": "🔬 المختبر الحر"}


def sidebar() -> str:
    with st.sidebar:
        st.markdown(
            '<div class="brand"><div class="logo">📡</div><div><b>طيف · TAYF</b>'
            '<span>مختبر التحقيق الجنائي في الإشارات اللاسلكية</span></div></div>',
            unsafe_allow_html=True,
        )
        mode = st.segmented_control("الوضع", list(MODES), default="game", key="mode",
                                    format_func=MODES.get, label_visibility="collapsed") or "game"
        if mode == "game":
            game = st.session_state.get("game")
            score = game.score if game else 0
            title, icon = engine.rank_for(score)
            hearts = "❤️" * game.hearts + "🖤" * (engine.START_HEARTS - game.hearts) if game else "❤️❤️❤️"
            st.markdown(
                f'''<div class="dossier"><div class="kicker">ملف المحقق</div>
                <div class="rank"><span class="ic">{icon}</span><div><b>{title}</b><span>الرتبة الحالية</span></div></div>
                <div class="rows"><div>النقاط<b>{score}</b></div><div>المحاولات<b>{hearts}</b></div>
                <div>الصعوبة<b>{game.difficulty if game else "—"}</b></div><div>القضية<b>{(game.index + 1) if game else 0}/3</b></div></div></div>''',
                unsafe_allow_html=True,
            )
            if game:
                items = []
                for i, run in enumerate(game.cases):
                    state = "done" if run.solved else ("now" if i == game.index else "")
                    label = "✓ محلولة" if run.solved else ("◉ الآن" if i == game.index else "🔒")
                    items.append(f'<li class="{state}">{run.case["icon"]} {run.case["title"]}<span class="st">{label}</span></li>')
                st.markdown(f'<div class="dossier"><div class="kicker">القضايا</div><ul class="caselist">{"".join(items)}</ul></div>', unsafe_allow_html=True)
                if st.button("↩️ انسحب وابدأ من جديد", key="quit", width="stretch"):
                    st.session_state["game"] = None
                    st.rerun()
            st.markdown('<p class="side-note">💡 نصيحة: قارن دايماً بين RSSI و SNR قبل ما تتهم. '
                        'كل البيانات محاكاة تعليمية ولا يوجد اتصال بأي شبكة حقيقية.</p>', unsafe_allow_html=True)
    return mode


if sidebar() == "game":
    render_game()
else:
    render_lab()
