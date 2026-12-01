"""Dr. Mohammad Rasmi as a *live* Streamlit component.

The 3D viewer in ``static/doctor_character`` speaks the Streamlit component
protocol: when the arguments change it receives a ``streamlit:render`` message
and reacts (voice + gesture + captions) without reloading the 3D model.
Keep ``key`` stable so the same iframe is reused across reruns.
"""
from __future__ import annotations

import os
import re

import streamlit.components.v1 as components

from game.script import LINES, gesture_for

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.path.join(_ROOT, "static", "doctor_character")
AUDIO_DIR = os.path.join(BUILD_DIR, "assets", "audio")

_doctor = components.declare_component("tayf_doctor", path=BUILD_DIR)
_SAFE_KEY = re.compile(r"^[a-z0-9_]+$")


def audio_path(line_key: str) -> str:
    """Relative URL of a voice clip inside the component (empty if missing)."""
    if not line_key or not _SAFE_KEY.match(line_key):
        return ""
    if not os.path.isfile(os.path.join(AUDIO_DIR, f"{line_key}.mp3")):
        return ""
    return f"assets/audio/{line_key}.mp3"


def doctor_stage(*, text: str, line_key: str, gesture: str, serial: int | str,
                 height: int = 560, autoplay: bool = True, key: str = "doctor",
                 cutscene: dict | None = None, followup: str | None = None, fill: bool = False):
    """Render (or update) the doctor. A new ``serial`` makes him speak again.

    With ``cutscene`` the viewer plays the level's cinematic first and speaks ``text`` at its end.
    Returns ``{"cutscene_done": <id>, "how": "finished" | "skipped"}`` once a cutscene ends, else None.
    """
    return _doctor(
        text=text,
        audio=audio_path(line_key),
        gesture=gesture,
        serial=str(serial),
        height=int(height),
        fill=bool(fill),  # fill the whole frame (a full-screen film) instead of `height` pixels
        autoplay=bool(autoplay),
        cutscene=cutscene,
        # `followup`: a line key he says 3 s after this line's audio ends
        followup=({"text": LINES[followup], "audio": audio_path(followup), "gesture": gesture_for(followup)}
                  if followup in LINES else None),
        key=key,
        default=None,
    )
