"""طيف — the closed case file, full screen, right after the arrest film.

``ui/case_report.html`` opens the culprit's file like a dossier and fills it in, one part after another:
  1. القضية   — the case: number, title, place, time, what happened
  2. الأدلة   — every clue the detective opened, its reading and what it means, and the signs that convicted him
  3. السبب    — how he did it (his method and modus) and the doctor's explanation
  4. الحكم    — the sentence, then the «مُدان» stamp, the stars and the points
  5. تقرير الدكتور الصوتي — the doctor sums the case up aloud (``podcast_<level>``), typed out until recorded
The buttons under it are ordinary Streamlit buttons (next case / map / replay).
"""
from __future__ import annotations

import json
import pathlib

import streamlit.components.v1 as components

from game import engine
from game.script import LINES, SUSPECT_PROFILES
from ui.jail import jail_data
from ui.portraits import portrait_url

REPORT_HTML = pathlib.Path(__file__).with_name("case_report.html")


AUDIO = pathlib.Path(__file__).resolve().parent.parent / "static" / "doctor_character" / "assets" / "audio"


def podcast_data(level_key: str) -> dict:
    """The doctor's spoken case summary (``podcast_<level>``): text, clip (if recorded) and word times."""
    key = f"podcast_{level_key}"
    clip = AUDIO / f"{key}.mp3"
    timings = AUDIO / "timings.json"
    w = json.loads(timings.read_text(encoding="utf-8")).get(key, {}).get("w", []) if timings.exists() else []
    return {"key": key, "text": LINES.get(key, ""), "w": w,
            "audio": f"/app/static/doctor_character/assets/audio/{key}.mp3?v={int(clip.stat().st_mtime)}" if clip.exists() else "",
            "doctor": "/app/static/characters/doctor_bust.png"}


def report_data(run: engine.LevelRun) -> dict:
    df = engine.level_data(run)
    lv = run.level
    p = SUSPECT_PROFILES[run.culprit]
    seen = engine.observed_signs(df)
    expect = engine.EXPECTED[run.culprit]
    clues = []
    for key in engine.CLUES:
        if key not in run.unlocked:
            continue
        title, icon, _ = engine.CLUES[key]
        sign = None
        if key in engine.SIGNS:
            sign = {"q": engine.SIGNS[key], "a": "نعم" if seen[key] else "لا", "match": bool(expect[key] == bool(seen[key]))}
        clues.append({"icon": icon, "title": title, "reading": engine.clue_reading(key, df),
                      "meaning": engine.clue_meaning(key, df), "sign": sign})
    jail = jail_data(run)
    return {
        "case": {"id": lv["id"], "icon": lv["icon"], "title": lv["title"], "place": lv["place"], "time": lv["time"],
                 "story": lv["story"], "freq": f"{lv['freq_mhz']:,.0f} MHz", "dist": f"{lv['dist_km'] * 1000:.0f} m"},
        "culprit": {"name": p["name"], "role": p["role"], "avatar": p["avatar"], "color": p["color"], "photo": portrait_url(run.culprit, "bust"),
                    "method": p["method"], "english": p["english"], "modus": p["modus"], "tell": p["tell"]},
        "clues": clues, "story": jail["story"], "sentence": jail["sentence"],
        "podcast": podcast_data(lv["key"]),
        "score": {"points": int(run.points), "stars": int(run.stars), "hint": bool(run.hint_used), "wrong": len(run.wrong),
                  "hearts": int(run.hearts), "maxHearts": engine.START_HEARTS},
    }


def render_report(run: engine.LevelRun, height: int = 900, promotion: dict | None = None, rank: dict | None = None) -> None:
    page = REPORT_HTML.read_text(encoding="utf-8")
    data = {**report_data(run), "promotion": promotion, "rank": rank, "brand": "/app/static/brand/tayf_mark.svg"}
    page = page.replace("/*__REPORT__*/", "window.REPORT=" + json.dumps(data, ensure_ascii=False) + ";", 1)
    components.html(page, height=height, scrolling=False)
