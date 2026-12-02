"""طيف — the case map: the eight cases as stops on a night map of the campus, full screen.

``ui/case_map.html`` draws it like a game's world map: a glowing road from case to case, solved cases in
gold with their stars, the next case pulsing. Two ways to play, switched on the map itself:
  * free (default): every case is open;
  * campaign: one case after another, the rest locked.
After a case is solved the camera follows the detective's pin along the road to the next unsolved case and
starts it by itself (3-second countdown, with a "stay on the map" button).
Everything on the map clicks hidden Streamlit buttons below (the same bridge as the accusation desk).
"""
from __future__ import annotations

import json
import pathlib
from typing import Callable

import streamlit as st
import streamlit.components.v1 as components

from game import engine
from game.script import LEVELS, LINES, SUSPECT_PROFILES, SUSPECTS
from ui.portraits import portrait_url
from ui.sfx import with_sfx

MAP_HTML = pathlib.Path(__file__).with_name("case_map.html")

_FULL = """<style>
  .st-key-map_full { position: fixed !important; inset: 0; z-index: 999980; margin: 0 !important; padding: 0 !important;
    gap: 0 !important; background: #04070d; animation: map-in .5s ease-out both; }
  .st-key-map_full .stElementContainer:has(iframe), .st-key-map_full iframe {
    width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
  .st-key-map_full iframe { border: 0; display: block; }
  .st-key-map_actions { display: none !important; }
  html, body { overflow: hidden !important; }
  @keyframes map-in { from { opacity: 0; } to { opacity: 1; } }
</style>"""


def coach_data() -> dict:
    """The doctor's "visit the lessons first" line: text, clip and word times."""
    key = "lessons_first"
    root = pathlib.Path(__file__).resolve().parent.parent / "static"
    clip = root / "doctor_character" / "assets" / "audio" / f"{key}.mp3"
    timings = root / "doctor_character" / "assets" / "audio" / "timings.json"
    w = []
    if timings.exists():
        w = json.loads(timings.read_text(encoding="utf-8")).get(key, {}).get("w", [])
    return {"text": LINES.get(key, ""), "w": w,
            "audio": f"/app/static/doctor_character/assets/audio/{key}.mp3?v={int(clip.stat().st_mtime)}" if clip.exists() else "",
            "doctor": "/app/static/characters/doctor_bust.png"}


def cast_data(prog: engine.Progress) -> list[dict]:
    """The people of the story, for the map's cast dock: the detective, the doctor and the four suspects."""
    pic = pathlib.Path(__file__).resolve().parent.parent / "static" / "characters" / "doctor_bust.png"
    cast = [{"key": "detective", "name": "إنت", "role": "المحقق", "color": "#3ddbc4", "photo": "", "emoji": "🕵️",
             "note": f"{prog.solved}/{len(LEVELS)} قضايا"},
            {"key": "doctor", "name": "د. محمد رسمي", "role": "صاحب الشبكة", "color": "#f2c46d",
             "photo": f"/app/static/characters/{pic.name}" if pic.exists() else "", "emoji": "👨‍🏫", "note": "المشرف"}]
    for suspect in SUSPECTS:
        p = SUSPECT_PROFILES[suspect]
        # every suspect stays «مشتبه به» for the whole game: no counts, no «مُدان», nothing that tells the
        # detective how many cases each one has or who is left (catching three must not give away the fourth)
        cast.append({"key": suspect, "name": p["name"], "role": p["role"], "color": p["color"], "emoji": p["avatar"],
                     "photo": portrait_url(suspect, "bust"), "note": "مشتبه به", "status": "suspect", "method": p["method"]})
    return cast


def map_data(prog: engine.Progress, travel_from: int | None, target: int | None, auto: bool,
             lessons_seen: bool = True) -> dict:
    nxt = target or prog.next_level
    levels = []
    for lv in LEVELS:
        diff, dot = engine.difficulty_label(lv["severity"])
        if lv["id"] in prog.stars:
            state = "done"
        elif lv["id"] == nxt:
            state = "current"
        else:
            state = "open" if prog.is_unlocked(lv["id"]) else "locked"
        levels.append({"id": lv["id"], "icon": lv["icon"], "title": lv["title"], "place": lv["place"], "time": lv["time"],
                       "story": lv["story"], "diff": diff, "dot": dot, "stars": prog.stars.get(lv["id"], 0), "state": state})
    title, icon = engine.rank_for(prog.total_stars)
    return {"levels": levels, "next": nxt, "from": travel_from, "auto": bool(auto and travel_from and nxt and lessons_seen),
            "lessonsSeen": lessons_seen, "coach": coach_data(), "cast": cast_data(prog),
            "rankInfo": engine.rank_progress(prog.total_stars), "brand": "/app/static/brand/tayf_mark.svg",
            "mode": "campaign" if prog.campaign else "free", "finaleOpen": LEVELS[-1]["id"] in prog.stars,
            "certOpen": LEVELS[-1]["id"] in prog.stars,
            # the restaurant shuts once its owner (Abu Salim) has been caught (he solved it, so nothing is given away)
            "abuCaught": any(lv["culprit"] == "الغايب" and lv["id"] in prog.stars for lv in LEVELS), "solved": prog.solved, "total": len(LEVELS),
            "stars": prog.total_stars, "maxStars": engine.MAX_STARS, "rank": f"{icon} {title}"}


def render_case_map(prog: engine.Progress, on_play: Callable[[int], None], *, on_mode: Callable[[bool], None],
                    on_replay: Callable[[str], None], on_lessons: Callable[[], None] | None = None,
                    on_lessons_skip: Callable[[], None] | None = None, lessons_seen: bool = True,
                    on_certificate: Callable[[], None] | None = None,
                    on_saboteur: Callable[[], None] | None = None,
                    travel_from: int | None = None, target: int | None = None, auto: bool = False) -> None:
    page = MAP_HTML.read_text(encoding="utf-8")
    data = map_data(prog, travel_from, target, auto, lessons_seen)
    page = with_sfx(page.replace("/*__MAP__*/", "window.MAP=" + json.dumps(data, ensure_ascii=False) + ";", 1))
    st.markdown(_FULL, unsafe_allow_html=True)
    with st.container(key="map_full"):
        components.html(page, height=900, scrolling=False)
        with st.container(key="map_actions"):
            for lv in LEVELS:
                st.button(str(lv["id"]), key=f"btn_play_{lv['id']}", on_click=on_play, args=(lv["id"],),
                          disabled=not prog.is_unlocked(lv["id"]))
            st.button("free", key="btn_mode_free", on_click=on_mode, args=(False,))
            st.button("campaign", key="btn_mode_campaign", on_click=on_mode, args=(True,))
            st.button("prologue", key="replay_prologue", on_click=on_replay, args=("prologue",))
            if on_lessons:
                st.button("lessons", key="btn_lessons", on_click=on_lessons)
            if on_lessons_skip:
                st.button("skip lessons", key="btn_lessons_skip", on_click=on_lessons_skip)
            if on_saboteur:
                st.button("saboteur", key="btn_saboteur", on_click=on_saboteur)
            if on_certificate:
                st.button("certificate", key="btn_certificate", on_click=on_certificate,
                          disabled=LEVELS[-1]["id"] not in prog.stars)
            st.button("finale", key="replay_finale", on_click=on_replay, args=("finale",),
                      disabled=LEVELS[-1]["id"] not in prog.stars)
