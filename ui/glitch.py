"""طيف — the game sabotages itself («حدا عم يشوّش على اللعبة نفسها!»), in the last case.

A few seconds into the investigation of the final case, the saboteur attacks the game's own screen. One of the
four phenomena is picked for the run, each with its own symptom on the page:
    interference → TV static over everything, crackling          (the picture stays bright)
    path_loss    → the whole screen drops dark, in one step
    fast_fading  → the screen shakes and flickers fast
    slow_fading  → the screen fades darker and darker, slowly
and headings scramble for a moment now and then. The doctor's panel asks which phenomenon it is: the right
answer fixes the screen; a wrong one makes the attack worse (with a hint) but costs nothing.

``ui/glitch.html`` drives the effects on the Streamlit page itself (its parent) and removes them when fixed.
"""
from __future__ import annotations

import json
import pathlib
import random

import streamlit as st
import streamlit.components.v1 as components

from game import engine
from game.script import LEVELS
from ui.sfx import with_sfx

GLITCH_HTML = pathlib.Path(__file__).with_name("glitch.html")
KINDS = ("interference", "path_loss", "fast_fading", "slow_fading")


def _key(run: engine.LevelRun) -> str:
    return f"glitch_{run.run_id}"


def glitch_kind(run: engine.LevelRun) -> str:
    """The phenomenon attacking the screen this run (fixed per run, picked by the run's id)."""
    return KINDS[random.Random(run.run_id).randrange(len(KINDS))]


def glitch_due(run: engine.LevelRun) -> bool:
    return (run.level["id"] == LEVELS[-1]["id"] and run.status == "investigating"
            and st.session_state.get(_key(run)) != "fixed")


def _fixed() -> None:
    from ui.game_view import _run
    run = _run()
    if run is not None:
        st.session_state[_key(run)] = "fixed"


_BOX = """<style>
  .st-key-glitch_box { position: fixed !important; left: 50%; top: 50%; transform: translate(-50%, -50%); width: min(600px, 94vw);
    height: 400px; z-index: 999975; margin: 0 !important; padding: 0 !important; gap: 0 !important; pointer-events: none; }
  .st-key-glitch_box .stElementContainer:has(iframe), .st-key-glitch_box iframe { width: 100% !important; height: 400px !important; }
  .st-key-glitch_box iframe { border: 0; display: block; background: transparent; pointer-events: none; }
  .st-key-glitch_actions { display: none !important; }
</style>"""

_CLEAN = """<script>(() => { const d = window.parent.document;
  ['tayf-glitch-style', 'tayf-glitch-snow', 'tayf-glitch-dim'].forEach((id) => d.getElementById(id)?.remove());
  d.body.style.left = ''; d.body.style.top = ''; d.body.style.position = ''; })();</script>"""


def render_glitch(run: engine.LevelRun) -> bool:
    if not glitch_due(run):
        if st.session_state.get(_key(run)) == "fixed" and not st.session_state.get(f"{_key(run)}_clean"):
            st.session_state[f"{_key(run)}_clean"] = True  # sweep up whatever the attack left on the page, once
            with st.container(key="glitch_clean"):
                components.html(_CLEAN, height=0)
        return False
    data = {"kind": glitch_kind(run), "run": run.run_id, "doctor": "/app/static/characters/doctor_bust.png"}
    page = with_sfx(GLITCH_HTML.read_text(encoding="utf-8").replace(
        "/*__GLITCH__*/", "window.GLITCH=" + json.dumps(data, ensure_ascii=False) + ";", 1))
    st.markdown(_BOX, unsafe_allow_html=True)
    with st.container(key="glitch_box"):
        components.html(page, height=400, scrolling=False)
    with st.container(key="glitch_actions"):
        st.button("fixed", key="btn_glitch_fixed", on_click=_fixed)
    return True
