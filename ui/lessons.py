"""طيف — the signal lessons: the four phenomena behind the culprits, explained with animation and equations.

``ui/lessons.html`` is a full-screen lesson in steps: the doctor explains, the animation shows it, the equation
builds up, a calculator plugs in the case's own numbers (frequency, distance), and the last step ties it back to
the clue that convicted the culprit.

    path_loss     الفقد بالمسار (Friis, FSPL)              ← أبو سليم «الغايب»
    interference  التداخل (SNR, SINR, Shannon)            ← رامي «الشبح»
    fast_fading   التلاشي السريع (multipath, Doppler, Tc)  ← وليد «المرتجف»
    slow_fading   التلاشي البطيء (shadowing, log-distance) ← م. فراس «الظل»
Opened from the closed case file («افهم الظاهرة») or from the map («دروس الإشارة»).
"""
from __future__ import annotations

import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from game.script import LEVEL_BY_ID, LINES

LESSON_HTML = pathlib.Path(__file__).with_name("lessons.html")
TOPIC_BY_SUSPECT = {"الغايب": "path_loss", "الشبح": "interference", "المرتجف": "fast_fading", "الظل": "slow_fading"}
DOCTOR_PIC = pathlib.Path(__file__).resolve().parent.parent / "static" / "characters" / "doctor_bust.png"
AUDIO = pathlib.Path(__file__).resolve().parent.parent / "static" / "doctor_character" / "assets" / "audio"
TOPICS = ("path_loss", "interference", "fast_fading", "slow_fading")


def lesson_lines() -> dict:
    """The doctor's recorded line for every step (game/script.py ``lesson_<topic>_<n>``), with its clip."""
    out = {}
    for topic in TOPICS:
        steps, n = [], 1
        while f"lesson_{topic}_{n}" in LINES:
            key = f"lesson_{topic}_{n}"
            clip = AUDIO / f"{key}.mp3"
            steps.append({"key": key, "text": LINES[key],
                          "audio": f"/app/static/doctor_character/assets/audio/{key}.mp3?v={int(clip.stat().st_mtime)}"
                          if clip.exists() else ""})
            n += 1
        out[topic] = steps
    return out

_FULL = """<style>
  .st-key-lesson_full { position: fixed !important; inset: 0; z-index: 999995; margin: 0 !important; padding: 0 !important;
    gap: 0 !important; background: #070b14; animation: lesson-in .4s ease-out both; }
  .st-key-lesson_full .stElementContainer:has(iframe), .st-key-lesson_full iframe {
    width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
  .st-key-lesson_full iframe { border: 0; display: block; }
  .st-key-lesson_close { position: fixed !important; z-index: 999996; top: 14px; left: 16px; width: 140px; }
  html, body { overflow: hidden !important; }
  @keyframes lesson-in { from { opacity: 0; transform: scale(.98); } to { opacity: 1; transform: none; } }
</style>"""


def open_lesson(topic: str, level_id: int | None = None) -> None:
    st.session_state["lesson"] = {"topic": topic, "level": level_id}
    st.session_state["lessons_seen"] = True  # the doctor asked for the lessons before the first case


def skip_lessons() -> None:
    """«I know them already»: the detective may start a case without the lessons."""
    st.session_state["lessons_seen"] = True


def close_lesson() -> None:
    st.session_state.pop("lesson", None)


def lesson_for_suspect(suspect: str, level_id: int | None = None) -> None:
    open_lesson(TOPIC_BY_SUSPECT.get(suspect, "path_loss"), level_id)


def render_lesson() -> bool:
    """Draw the open lesson over everything (returns False when none is open)."""
    lesson = st.session_state.get("lesson")
    if not lesson:
        return False
    level = LEVEL_BY_ID.get(lesson.get("level") or 0)
    data = {"topic": lesson["topic"], "freq": level["freq_mhz"] if level else 2400.0,
            "dist": level["dist_km"] if level else 0.08,
            "doctor": f"/app/static/characters/{DOCTOR_PIC.name}" if DOCTOR_PIC.exists() else "",
            "lines": lesson_lines()}
    page = LESSON_HTML.read_text(encoding="utf-8").replace("/*__LESSON__*/", "window.LESSON=" + json.dumps(data, ensure_ascii=False) + ";", 1)
    st.markdown(_FULL, unsafe_allow_html=True)
    with st.container(key="lesson_full"):
        components.html(page, height=900, scrolling=False)
        st.button("✕ سكّر الدرس", key="lesson_close", on_click=close_lesson, type="primary", width="stretch")
    return True
