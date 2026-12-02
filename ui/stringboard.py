"""طيف — the red-string board («لوح الخيوط الحمرا»), the detective's matching board as a corkboard.

``ui/stringboard.html`` pins the four sign clues as index cards (an opened one shows its answer) above Polaroids of
the suspects, each with his fingerprint. The detective drags a red string from a clue to a suspect (or clicks one,
then the other): a clue that fits him keeps its string; one that contradicts him snaps and strikes him out. When
every opened clue is strung to one suspect and the others are all struck out, the board lights up and «ختّم ملفه»
accuses him through the desk's hidden button (the normal ``engine.accuse`` path). Strings are kept in the browser
per case run, so they survive the page redrawing.
"""
from __future__ import annotations

import json
import pathlib

import pandas as pd
import streamlit.components.v1 as components

from game import engine
from game.script import SUSPECT_KEYS, SUSPECT_PROFILES, SUSPECTS
from ui.portraits import portrait_url
from ui.sfx import with_sfx

BOARD_HTML = pathlib.Path(__file__).with_name("stringboard.html")
BOARD_HEIGHT = 600


def board_data(run: engine.LevelRun, df: pd.DataFrame) -> dict:
    seen = engine.observed_signs(df)
    signs = []
    for clue, question in engine.SIGNS.items():
        title, icon, _ = engine.CLUES[clue]
        opened = clue in run.unlocked
        signs.append({"key": clue, "icon": icon, "title": title, "q": question, "open": opened,
                      "answer": bool(seen[clue]) if opened else None})
    suspects = []
    for name in SUSPECTS:
        p = SUSPECT_PROFILES[name]
        suspects.append({"key": SUSPECT_KEYS[name], "name": p["name"], "role": p["role"], "color": p["color"], "avatar": p["avatar"],
                         "photo": portrait_url(name), "method": p["method"], "print": engine.EXPECTED[name],
                         "cleared": name in run.wrong})
    return {"run": run.run_id, "status": run.status, "signs": signs, "suspects": suspects}


def render_stringboard(run: engine.LevelRun, df: pd.DataFrame) -> None:
    page = with_sfx(BOARD_HTML.read_text(encoding="utf-8").replace(
        "/*__BOARD__*/", "window.BOARD=" + json.dumps(board_data(run, df), ensure_ascii=False) + ";", 1))
    components.html(page, height=BOARD_HEIGHT, scrolling=False)
