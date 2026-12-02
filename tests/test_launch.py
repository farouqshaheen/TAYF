"""Opening the game: nothing of the game (and none of the doctor's voice) plays behind the title screen.

Runs the real app headless with Streamlit's AppTest: title screen → START → opening film → case map.
"""
from __future__ import annotations

import pathlib
import warnings

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = str(pathlib.Path(__file__).resolve().parent.parent / "app.py")
COACH_CLIP = "lessons_first.mp3"   # the doctor's «يا محقق، قبل ما تبلّش التحقيق…» on the map


def _pages(at) -> list[str]:
    return [getattr(el.proto, "srcdoc", "") or "" for el in at.get("iframe")]


def _keys(at) -> set[str]:
    return {b.key for b in at.button if b.key}


def test_the_doctor_waits_until_his_screen_is_shown():
    warnings.simplefilter("ignore")
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    # the title screen: only START, no case map (and no doctor's voice) hidden behind it
    assert "tayf_menu_start" in _keys(at)
    assert not any(k.startswith("btn_play_") for k in _keys(at))
    assert not any(COACH_CLIP in p for p in _pages(at))
    # START: the opening film, still no map
    at.button(key="tayf_menu_start").click().run()
    assert "skip_prologue" in _keys(at) and not any(COACH_CLIP in p for p in _pages(at))
    # after the film: the map, and only now the doctor's «visit the lessons» line
    at.button(key="skip_prologue").click().run()
    assert "btn_play_1" in _keys(at)
    assert any(COACH_CLIP in p for p in _pages(at))
