"""The quiz and knowledge map, the certificate, the music moods, the audio case report and the
saboteur mode («اقلب الأدوار»)."""
from __future__ import annotations

import datetime
import json

import pytest

from game import engine, saboteur
from game.script import LEVELS, LINES, SUSPECT_KEYS, SUSPECT_PROFILES, SUSPECTS, person


# ---------------------------------------------------------------- quiz + knowledge map
def test_every_lesson_has_three_questions_one_per_concept():
    from ui.lessons import CONCEPTS, QUIZ, TOPICS
    keys = [c["key"] for t in TOPICS for c in CONCEPTS[t]]
    assert len(keys) == len(set(keys)) == 12
    for topic in TOPICS:
        assert len(QUIZ[topic]) == len(CONCEPTS[topic]) == 3
        for q in QUIZ[topic]:
            assert q["q"] and q["why"] and len(q["options"]) >= 3
            assert 0 <= q["answer"] < len(q["options"])
        assert all(0 <= c["step"] <= 4 for c in CONCEPTS[topic])


def test_fingerprint_questions_point_at_the_right_suspect():
    from ui.lessons import QUIZ, SUSPECT_OPTIONS, TOPIC_BY_SUSPECT
    for suspect, topic in TOPIC_BY_SUSPECT.items():
        q = QUIZ[topic][2]
        if q["options"] is SUSPECT_OPTIONS:
            assert person(suspect).replace("م. ", "") in q["options"][q["answer"]]


def test_lesson_page_gets_quiz_and_concepts():
    from ui.lessons import LESSON_HTML
    page = LESSON_HTML.read_text(encoding="utf-8")
    assert "/*__LESSON__*/" in page and "tayf.knowledge.v1" in page and 'data-t="map"' in page


def test_nothing_tells_how_many_cases_each_suspect_has_left():
    """Catching three suspects must not give away the fourth: the cast strip never shows per-suspect
    counts or convictions."""
    from ui.case_map import cast_data
    prog = engine.Progress()
    fresh = [c for c in cast_data(prog) if c["key"] in SUSPECTS]
    for lv in LEVELS[:6]:
        prog.stars[lv["id"]] = 3
    later = [c for c in cast_data(prog) if c["key"] in SUSPECTS]
    assert fresh == later and all(c["note"] == "مشتبه به" and "cases" not in c for c in later)


# ---------------------------------------------------------------- certificate
def test_certificate_only_after_the_last_case():
    from ui.certificate import available, cert_data, certificate_page
    prog = engine.Progress()
    assert not available(prog)
    prog.stars = {lv["id"]: 3 for lv in LEVELS}
    assert available(prog)
    data = cert_data(prog, datetime.date(2026, 12, 2))
    assert data["stars"] == engine.MAX_STARS and data["solved"] == len(LEVELS) and data["date"] == "2 كانون الأول 2026"
    page = certificate_page(prog)
    assert "/*__CERT__*/" not in page and "window.CERT=" in page and "window.print()" in page
    assert "data:image/svg+xml" in certificate_page(prog, standalone=True)


def test_map_offers_certificate_and_saboteur():
    from ui.case_map import MAP_HTML, map_data
    prog = engine.Progress()
    assert map_data(prog, None, None, False)["certOpen"] is False
    prog.stars[LEVELS[-1]["id"]] = 2
    assert map_data(prog, None, None, False)["certOpen"] is True
    page = MAP_HTML.read_text(encoding="utf-8")
    for key in ("btn_certificate", "btn_saboteur"):
        assert key in page


# ---------------------------------------------------------------- music
def test_music_loader_injects_the_engine_once_with_a_mood():
    from ui.music import MOODS, loader
    html = loader("tense")
    assert '"tense"' in html and "__tayfMusic" in html and "tayf-music-js" in html
    for mood in MOODS:
        assert json.dumps(mood) in loader(mood)
    with pytest.raises(ValueError):
        loader("disco")


# ---------------------------------------------------------------- the audio case report
def test_every_level_has_a_case_report_naming_its_culprit():
    from ui.case_report import podcast_data
    for lv in LEVELS:
        text = LINES[f"podcast_{lv['key']}"]
        assert 25 <= len(text.split()) <= 60
        assert person(lv["culprit"]).replace("م. ", "") in text
        data = podcast_data(lv["key"])
        assert data["text"] == text and data["key"] == f"podcast_{lv['key']}"


# ---------------------------------------------------------------- the saboteur
M1, M2, M3 = saboteur.MISSIONS


@pytest.mark.parametrize("knobs,suspect", [({"d": 15, "k": 2}, "الغايب"), ({"k": 5}, "الظل"), ({"I": 20}, "الشبح"),
                                           ({"v": 30, "d": 10}, None)])
def test_one_method_alone_gives_itself_away(knobs, suspect):
    r = saboteur.verdict(M1, knobs)
    if suspect is None:  # two methods, balanced: escapes
        assert r["outcome"] == "escaped"
    else:
        assert r["outcome"] == "caught" and r["named"] == suspect


def test_a_balanced_mix_escapes_with_three_stars():
    r = saboteur.verdict(M1, {"d": 10, "I": 10})
    assert r["outcome"] == "escaped" and r["stars"] == 3 and r["total"] >= M1["target"]


def test_not_enough_damage_fails_and_banned_tools_do_nothing():
    assert saboteur.verdict(M1, {"d": 5})["outcome"] == "failed"
    banned = saboteur.verdict(M2, {"I": 20, "d": 5})  # no jammers in the library
    assert banned["loss"]["interference"] == 0 and banned["outcome"] == "failed"
    assert saboteur.verdict(M3, {"d": 15, "I": 12})["loss"]["path_loss"] == 0


def test_every_mission_can_be_won():
    import itertools
    for m in saboteur.MISSIONS:
        grid = {"d": [0, 5, 10, 15], "k": [0, 1, 2, 3], "I": [0, 5, 10, 13.5, 20], "v": [0, 10, 20, 30]}
        wins = [k for k in (dict(zip(grid, combo)) for combo in itertools.product(*grid.values()))
                if saboteur.verdict(m, k)["stars"] == 3]
        assert wins, m["title"]


def test_saboteur_signs_use_the_matching_board_thresholds():
    # the same numbers the detective's board uses (engine.observed_signs)
    assert saboteur.THRESH == {"rssi": 3.0, "noise": 3.0, "fluct": 2.0, "slope": 0.2}
    data = json.loads(json.dumps(saboteur.model_data(), ensure_ascii=False))
    assert set(data["expected"]) == set(SUSPECTS) and set(data["people"]) == set(SUSPECT_PROFILES)
    assert {m["suspect"] for m in data["methods"].values()} == set(SUSPECTS)


# ---------------------------------------------------------------- captions in time with the voice
def test_every_voice_clip_has_word_timings_that_fit_it():
    """Every screen (the 3D doctor and his films, the map's coach, the lessons, the case report) shows a word
    when its time in timings.json comes; with a word-count mismatch it falls back to an even pace and drifts."""
    import pathlib
    import sys
    root = pathlib.Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root / "tools"))
    import word_timings as wt
    audio = root / "static" / "doctor_character" / "assets" / "audio"
    timings = json.loads((audio / "timings.json").read_text(encoding="utf-8"))
    texts = wt.texts()
    for clip in audio.glob("*.mp3"):
        key = clip.stem
        assert key in texts and key in timings, key
        w, d = timings[key]["w"], timings[key]["d"]
        assert len(w) == len(texts[key].split()), key
        assert all(b >= a for a, b in zip(w, w[1:])) and 0 <= w[0] and w[-1] < d, key


# ---------------------------------------------------------------- the newspaper, the call, the string board, the glitch, the ride
def test_newspaper_front_page_names_the_culprit_and_case():
    from ui.newspaper import HEADLINES, newspaper_page, paper_data
    prog = engine.Progress()
    for lv in LEVELS:
        prog.stars[lv["id"]] = 2
        d = paper_data(lv["id"], prog, datetime.date(2026, 12, 2))
        assert d["headline"] == HEADLINES[lv["culprit"]] and d["culprit"]["name"] == person(lv["culprit"])
        assert d["issue"] == lv["id"] and d["stars"] == 2 and "وأخيراً" not in d["quote"]
    page = newspaper_page(1, prog)
    assert "window.PAPER=" in page and "/*__PAPER__*/" not in page and "window.print()" in page


def test_the_doctor_calls_about_a_closed_sign_clue_after_two_clues():
    from ui.phonecall import call_clue, call_data
    run = engine.start_level(engine.Progress(), 1)
    engine.start_investigation(run)
    assert call_clue(run) is None                      # one clue (RSSI) is not enough
    engine.unlock_clue(run, "snr")
    clue = call_clue(run)
    assert clue in engine.SIGNS and clue not in run.unlocked
    data = call_data(clue)
    assert data["text"] == LINES[f"clue_{clue}"] and data["audio"].endswith(tuple("0123456789"))


def test_string_board_shows_every_sign_and_each_suspects_fingerprint():
    from ui.stringboard import board_data
    run = engine.start_level(engine.Progress(), 1)
    engine.start_investigation(run)
    engine.unlock_clue(run, "noise")
    data = board_data(run, engine.level_data(run))
    assert [g["key"] for g in data["signs"]] == list(engine.SIGNS)
    opened = {g["key"]: g for g in data["signs"] if g["open"]}
    assert set(opened) == {"rssi", "noise"} and all(isinstance(g["answer"], bool) for g in opened.values())
    assert all(g["answer"] is None for g in data["signs"] if not g["open"])
    assert {p["key"] for p in data["suspects"]} == set(SUSPECT_KEYS.values())


def test_the_glitch_only_attacks_the_last_case():
    from ui.glitch import KINDS, glitch_kind
    for lv in LEVELS:
        run = engine.start_level(engine.Progress(), lv["id"])
        engine.start_investigation(run)
        assert glitch_kind(run) in KINDS
        assert glitch_kind(run) == glitch_kind(run)       # fixed for the whole run
    assert len({glitch_kind(engine.start_level(engine.Progress(), 8)) for _ in range(40)}) > 1  # varies between runs


def test_ride_page_for_every_lesson():
    from ui.ride import TOPICS, ride_page
    from ui.lessons import TOPICS as LESSON_TOPICS
    assert set(TOPICS) == set(LESSON_TOPICS)
    for t in TOPICS:
        page = ride_page(t)
        assert f'"topic": "{t}"' in page and "three.module.js" in page and "TAYF_SFX" in page


def test_abu_salims_restaurant_shuts_when_he_is_caught():
    from ui.case_map import map_data
    from ui.newspaper import paper_data, restaurant_state
    abu = [lv["id"] for lv in LEVELS if lv["culprit"] == "الغايب"]
    other = next(lv["id"] for lv in LEVELS if lv["culprit"] != "الغايب" and lv["id"] > abu[0])
    prog = engine.Progress()
    assert restaurant_state(abu[0], prog) == "closed"            # the issue about his own arrest
    assert restaurant_state(other, prog) == "open"                # not caught yet
    assert map_data(prog, None, None, False)["abuCaught"] is False
    prog.stars[abu[0]] = 3
    assert restaurant_state(other, prog) == "reopened"            # a later issue: back, with a new house rule
    assert paper_data(other, prog)["restaurant"] == "reopened"
    assert map_data(prog, None, None, False)["abuCaught"] is True


def test_no_film_stamp_or_card_names_a_suspect():
    """A film's opening card and closing stamp must not point at anyone (case 6 once ended on «مين الشبح؟»,
    the nickname of a suspect who is not even the culprit there)."""
    from game.cutscenes import cutscene_payload
    names = set(SUSPECTS) | {p["name"] for p in SUSPECT_PROFILES.values()}
    for lv in LEVELS:
        for beat in cutscene_payload(lv["id"], "t")["beats"]:
            shown = " ".join(str(beat.get(k, "")) for k in ("stamp", "text", "kicker", "presents"))
            assert not any(n in shown for n in names), (lv["id"], shown)


def test_an_incident_after_a_talk_is_not_played_on_black():
    """A talk ends by dipping to black; the incident beat must lift it, or a film whose incident follows a talk
    (cases 6 and 7) plays its whole incident on a black screen."""
    import pathlib
    import re
    from game.cutscenes import cutscene_payload
    src = (pathlib.Path(__file__).resolve().parent.parent / "web" / "doctor_character_viewer" / "src" / "cutscene.js").read_text(encoding="utf-8")
    talk = re.search(r"async talk\(b, data, my\) \{(.*?)\n    \},", src, re.S).group(1)
    incident = re.search(r"async incident\(b, data, my\) \{(.*?)\n    \},", src, re.S).group(1)
    assert "await dip(" in talk                              # a talk leaves the screen black…
    assert "undip(" in incident.split("sfx.riser")[0]        # …so the incident lifts it before anything else
    after_talk = [lv["id"] for lv in LEVELS
                  if any(b["t"] == "incident" and i and bs[i - 1]["t"] == "talk"
                         for bs in [cutscene_payload(lv["id"], "t")["beats"]] for i, b in enumerate(bs))]
    assert after_talk                                         # the case is real (6 and 7 today)


def test_titles_and_cards_show_the_incident_instead_of_black():
    """A title or a card used to sit on an empty black frame; now the case's place shows behind it, already broken."""
    import pathlib
    import re
    root = pathlib.Path(__file__).resolve().parent.parent / "web" / "doctor_character_viewer" / "src"
    src = (root / "cutscene.js").read_text(encoding="utf-8")
    css = (root / "style.css").read_text(encoding="utf-8")
    for beat in ("title", "card"):
        body = re.search(rf"async {beat}\(b, data, my\) \{{(.*?)\n    \}},", src, re.S).group(1)
        assert "showBehind(data)" in body and "hideBehind()" in body, beat
    behind = re.search(r"function showBehind\(data\) \{(.*?)\n  \}", src, re.S).group(1)
    assert "incidentProps(data, true, [el])" in behind and "cs-screen-alert" in behind   # the place is shown broken
    # the cards and the title let it show through (no opaque black of their own)
    assert re.search(r"#cut-card \{[^}]*background: radial-gradient\(ellipse at center, rgba\(", css)
    assert re.search(r"\.ct-presents \{[^}]*background: rgba\(", css)


def test_pinned_word_times_follow_the_measured_voice():
    """Case 6: the doctor chuckles before his line, so his words must not be timed from 0 s."""
    import json
    import pathlib
    import sys
    root = pathlib.Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root / "tools"))
    from word_timings import ANCHORS
    from game.script import DIALOGUE
    timings = json.loads((root / "static" / "doctor_character" / "assets" / "audio" / "timings.json").read_text(encoding="utf-8"))
    for key, pins in ANCHORS.items():
        w = timings[key]["w"]
        assert len(w) == len(DIALOGUE[key][1].split()), key            # one time per written word
        assert w == sorted(w), key
        for i, t in pins.items():
            if isinstance(i, int):
                assert abs(w[i] - t) < 0.05, (key, i)
        if "start" in pins:
            assert w[0] >= pins["start"] - 0.05, key
        if "end" in pins:
            assert w[-1] < pins["end"], key
    assert "وبدنا نلاقيه" not in DIALOGUE["cs_l6_2"][1]                  # the clip never says it
