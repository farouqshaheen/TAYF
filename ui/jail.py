"""طيف — the jail scene: every culprit you catch is booked and locked up.

``ui/jail.html`` plays a short film on the solved screen: a mugshot with
flashes, the walk into the cell, the bars slamming shut, then the case
record (the charge, what they did, the sentence) stamped «مُدان».
"""
from __future__ import annotations

import json
import pathlib

import streamlit.components.v1 as components

from game import engine
from game.script import CATCHPHRASE, SENTENCES, SUSPECT_PROFILES
from ui.portraits import portrait_url

JAIL_HTML = pathlib.Path(__file__).with_name("jail.html")
JAIL_HEIGHT = 430


def jail_data(run: engine.LevelRun) -> dict:
    p = SUSPECT_PROFILES[run.culprit]
    story = run.event.text.replace(CATCHPHRASE, "").strip() if run.event else p["modus"]
    for opener in ("برافو!", "صح عليك!", "أحسنت!", "ما شاء الله!"):
        story = story.removeprefix(opener).strip()
    return {"level": run.level["id"], "name": p["name"], "role": p["role"], "avatar": p["avatar"], "color": p["color"],
            "method": p["method"], "english": p["english"], "story": story, "sentence": SENTENCES[run.culprit],
            "key": run.culprit,
            # in the cell they wear the striped prison uniform (tools/render_character_portraits.py: *_jail_*)
            "full": portrait_url(run.culprit, "jail_full") or portrait_url(run.culprit, "full"),
            "bust": portrait_url(run.culprit, "jail_bust") or portrait_url(run.culprit, "bust")}


def render_jail(run: engine.LevelRun, height: int = JAIL_HEIGHT, still: bool = False) -> None:
    """The arrest film; `still` shows only its closing frame (the film was already watched full screen)."""
    page = JAIL_HTML.read_text(encoding="utf-8")
    kit = pathlib.Path(__file__).with_name("pixel_kit.js")
    if kit.exists():  # the pixel version draws the jail with its sprites
        page = page.replace("/*__KIT__*/", kit.read_text(encoding="utf-8"), 1)
    page = page.replace("/*__JAIL__*/", "window.JAIL=" + json.dumps({**jail_data(run), "still": still}, ensure_ascii=False) + ";", 1)
    components.html(page, height=height, scrolling=False)
