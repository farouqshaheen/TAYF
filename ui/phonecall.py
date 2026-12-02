"""طيف — the doctor calls mid-investigation («📞 د. محمد رسمي بيتصل…»).

Once per case, as soon as the detective has opened two clues and a sign clue is still closed, a phone pops up
in the corner and rings. Answering plays the doctor's own explanation of that clue (its recorded line, captions
in time with his voice), and hanging up adds the clue to the notebook for free, without the doctor repeating
it. Declining (or letting it ring out) is a missed call; nothing is lost.

``ui/phonecall.html`` is the phone; it reports back by clicking hidden Streamlit buttons.
"""
from __future__ import annotations

import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from game import engine
from game.script import LINES
from ui.sfx import with_sfx

CALL_HTML = pathlib.Path(__file__).with_name("phonecall.html")
AUDIO = pathlib.Path(__file__).resolve().parent.parent / "static" / "doctor_character" / "assets" / "audio"
MIN_OPENED = 2


def call_clue(run: engine.LevelRun) -> str | None:
    """The clue the doctor calls about: the first closed sign clue (they tell the suspects apart), else any."""
    if run.status != "investigating" or len(run.unlocked) < MIN_OPENED:
        return None
    closed = [c for c in engine.SIGNS if c not in run.unlocked] or run.missing_clues
    return closed[0] if closed else None


def _state_key(run: engine.LevelRun) -> str:
    return f"call_{run.run_id}"


def _answered(clue: str) -> None:
    from ui.game_view import _run
    run = _run()
    if run is None:
        return
    before = run.event
    if engine.unlock_clue(run, clue):
        run.event = before  # he already explained it on the phone: no second time from the 3D doctor
    st.session_state[_state_key(run)] = "answered"


def _missed() -> None:
    from ui.game_view import _run
    run = _run()
    if run is not None:
        st.session_state[_state_key(run)] = "missed"


def call_data(clue: str) -> dict:
    key = f"clue_{clue}"
    clip = AUDIO / f"{key}.mp3"
    timings = AUDIO / "timings.json"
    w = json.loads(timings.read_text(encoding="utf-8")).get(key, {}).get("w", []) if timings.exists() else []
    title, icon, _ = engine.CLUES[clue]
    return {"clue": clue, "title": title, "icon": icon, "text": LINES.get(key, ""), "w": w,
            "audio": f"/app/static/doctor_character/assets/audio/{key}.mp3?v={int(clip.stat().st_mtime)}" if clip.exists() else "",
            "doctor": "/app/static/characters/doctor_bust.png"}


_BOX = """<style>
  .st-key-call_box { position: fixed !important; left: 18px; bottom: 18px; width: 340px; height: 560px; z-index: 999970;
    margin: 0 !important; padding: 0 !important; gap: 0 !important; pointer-events: none; }
  .st-key-call_box .stElementContainer:has(iframe), .st-key-call_box iframe { width: 340px !important; height: 560px !important; }
  .st-key-call_box iframe { border: 0; display: block; background: transparent; pointer-events: none; }
  .st-key-call_actions { display: none !important; }
  @media (max-width: 700px) { .st-key-call_box { left: 50%; transform: translateX(-50%); bottom: 8px; } }
</style>"""


def render_call(run: engine.LevelRun) -> bool:
    """Ring once per case when the moment comes; returns True while the phone is on screen."""
    if st.session_state.get(_state_key(run)) in ("answered", "missed"):
        return False
    clue = call_clue(run)
    if clue is None:
        return False
    page = with_sfx(CALL_HTML.read_text(encoding="utf-8").replace(
        "/*__CALL__*/", "window.CALL=" + json.dumps(call_data(clue), ensure_ascii=False) + ";", 1))
    st.markdown(_BOX, unsafe_allow_html=True)
    with st.container(key="call_box"):
        components.html(page, height=560, scrolling=False)
    with st.container(key="call_actions"):
        st.button("answered", key="btn_call_done", on_click=_answered, args=(clue,))
        st.button("missed", key="btn_call_missed", on_click=_missed)
    return True
