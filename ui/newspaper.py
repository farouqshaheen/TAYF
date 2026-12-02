"""طيف — «جريدة طيف»: a front page for every solved case, printable (the browser's print → Save as PDF).

``ui/newspaper.html`` lays out a tabloid front page: the headline with the detective's name (the same name the
certificate and the city billboard use, kept in the browser), the culprit's photo, the case story, the doctor's
quote, the clue that gave the culprit away, the «signal weather» and a few ads from Tayf City.
Opened from the closed case file («📰 جريدة طيف»).
"""
from __future__ import annotations

import datetime
import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from game import engine
from game.script import CATCHPHRASE, LEVEL_BY_ID, LINES, SUSPECT_PROFILES
from ui.certificate import MONTHS
from ui.portraits import portrait_url
from ui.sfx import with_sfx

PAPER_HTML = pathlib.Path(__file__).with_name("newspaper.html")
ABU_SALIM = "الغايب"   # the maintenance man, who also runs the restaurant in Tayf City

HEADLINES = {  # by culprit: what the paper shouts
    "الشبح": "شبح السماعات بينكشف!",
    "الغايب": "لغز الراوتر الهارب انحلّ!",
    "المرتجف": "المراوح فضحت صاحبها!",
    "الظل": "الظل اللي أكل الإشارة انمسك!",
}


def paper_data(level_id: int, prog: engine.Progress, today: datetime.date | None = None) -> dict:
    lv = LEVEL_BY_ID[level_id]
    p = SUSPECT_PROFILES[lv["culprit"]]
    today = today or datetime.date.today()
    quote = LINES.get(f"reveal_{lv['key']}", "").replace(CATCHPHRASE, "").strip()
    return {"issue": lv["id"], "date": f"{today.day} {MONTHS[today.month - 1]} {today.year}",
            "headline": HEADLINES[lv["culprit"]], "place": lv["place"], "time": lv["time"], "title": lv["title"], "icon": lv["icon"],
            "story": lv["story"], "culprit": {"name": p["name"], "role": p["role"], "method": p["method"], "english": p["english"],
                                              "modus": p["modus"], "tell": p["tell"], "photo": portrait_url(lv["culprit"], "bust"),
                                              "avatar": p["avatar"]},
            "quote": quote, "stars": prog.stars.get(level_id, 0), "points": prog.best_points.get(level_id, 0),
            "freq": f"{lv['freq_mhz'] / 1000:g} GHz", "solved": prog.solved, "total": len(LEVEL_BY_ID),
            "restaurant": restaurant_state(level_id, prog)}


def restaurant_state(level_id: int, prog: engine.Progress) -> str:
    """Abu Salim's restaurant, as the paper reports it: 'closed' the day he is caught, 'reopened' in later issues
    once he has been caught before, 'open' otherwise."""
    if LEVEL_BY_ID[level_id]["culprit"] == ABU_SALIM:
        return "closed"
    caught_before = any(lv["culprit"] == ABU_SALIM and lv["id"] in prog.stars and lv["id"] < level_id for lv in LEVEL_BY_ID.values())
    return "reopened" if caught_before else "open"


def newspaper_page(level_id: int, prog: engine.Progress) -> str:
    return with_sfx(PAPER_HTML.read_text(encoding="utf-8").replace(
        "/*__PAPER__*/", "window.PAPER=" + json.dumps(paper_data(level_id, prog), ensure_ascii=False) + ";", 1))


_FULL = """<style>
  .st-key-paper_full { position: fixed !important; inset: 0; z-index: 999992; margin: 0 !important; padding: 0 !important;
    gap: 0 !important; background: #1b1712; animation: paper-in .6s cubic-bezier(.2,.9,.3,1.1) both; }
  .st-key-paper_full .stElementContainer:has(iframe), .st-key-paper_full iframe {
    width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
  .st-key-paper_full iframe { border: 0; display: block; }
  .st-key-paper_close { position: fixed !important; z-index: 999993; top: 14px; left: 16px; width: 150px; }
  html, body { overflow: hidden !important; }
  @keyframes paper-in { from { opacity: 0; transform: rotate(-12deg) scale(.6); } to { opacity: 1; transform: none; } }
</style>"""


def open_newspaper(level_id: int) -> None:
    st.session_state["newspaper"] = level_id


def close_newspaper() -> None:
    st.session_state.pop("newspaper", None)


def render_newspaper(prog: engine.Progress) -> bool:
    level_id = st.session_state.get("newspaper")
    if not level_id or level_id not in prog.stars:
        return False
    st.markdown(_FULL, unsafe_allow_html=True)
    with st.container(key="paper_full"):
        components.html(newspaper_page(level_id, prog), height=900, scrolling=True)
        st.button("✕ سكّر الجريدة", key="paper_close", on_click=close_newspaper, type="primary", width="stretch")
    return True
