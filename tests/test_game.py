import os

import pytest

from analysis.diagnosis import rank_suspects
from game import engine
from game.cutscenes import CUTSCENES, cutscene_payload
from game.script import CATCHPHRASE, LEVELS, LINES, SUSPECT_PROFILES, SUSPECTS, SUSPECT_KEYS, gesture_for, person

AUDIO_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "doctor_character", "assets", "audio")


def test_eight_levels_each_with_its_own_story():
    assert len(LEVELS) == 8
    assert len({level["title"] for level in LEVELS}) == 8
    assert {level["culprit"] for level in LEVELS} == set(SUSPECTS)  # every suspect appears
    for level in LEVELS:
        assert f"brief_{level['key']}" in LINES
        assert LINES[f"reveal_{level['key']}"].endswith(CATCHPHRASE)
        assert person(level["culprit"]).replace("م. ", "") in LINES[f"reveal_{level['key']}"]  # named culprit


def test_levels_get_harder():
    severities = [level["severity"] for level in LEVELS]
    assert severities == sorted(severities, reverse=True)
    assert engine.difficulty_label(LEVELS[0]["severity"])[0] == "سهل"
    assert engine.difficulty_label(LEVELS[-1]["severity"])[0] == "صعب"


@pytest.mark.parametrize("level", LEVELS, ids=[lv["key"] for lv in LEVELS])
def test_every_level_is_solvable_from_the_evidence(level):
    run = engine.start_level(engine.Progress(stars={i: 1 for i in range(1, 9)}), level["id"])
    verdict = rank_suspects(engine.level_data(run))
    assert verdict["verdict"] == level["culprit"]


def test_levels_unlock_in_order():
    progress = engine.Progress()
    assert progress.is_unlocked(1) and not progress.is_unlocked(2)
    with pytest.raises(PermissionError):
        engine.start_level(progress, 2)
    run = engine.start_level(progress, 1)
    engine.start_investigation(run)
    assert engine.accuse(run, run.culprit, progress) == "correct"
    assert progress.is_unlocked(2) and progress.next_level == 2


def test_full_campaign_three_stars_and_top_rank():
    progress = engine.Progress()
    for level in LEVELS:
        run = engine.start_level(progress, level["id"])
        assert run.status == "cutscene" and run.event.key == f"brief_{level['key']}"
        assert engine.finish_cutscene(run) and run.status == "briefing"
        engine.start_investigation(run)
        assert engine.unlock_clue(run, "snr")
        assert not engine.unlock_clue(run, "snr")  # no double charge
        assert engine.accuse(run, run.culprit, progress) == "correct"
        assert run.stars == 3 and run.event.key == f"reveal_{level['key']}"
    assert progress.all_solved and progress.total_stars == engine.MAX_STARS
    assert engine.rank_for(progress.total_stars)[0] == "شيرلوك الترددات"


def test_stars_drop_with_mistakes_and_best_result_is_kept():
    progress = engine.Progress()
    run = engine.start_level(progress, 1)
    engine.start_investigation(run)
    for clue in ("snr", "noise", "fluct"):
        engine.unlock_clue(run, clue)
    engine.use_hint(run)
    innocent = next(s for s in SUSPECTS if s != run.culprit)
    engine.accuse(run, innocent, progress)
    engine.accuse(run, run.culprit, progress)
    assert 300 - 120 - 60 - 100 < 60  # would go below the floor…
    assert run.points == 60 and run.stars == 1  # …so a solved case always pays at least 60
    replay = engine.start_level(progress, 1)
    engine.start_investigation(replay)
    engine.accuse(replay, replay.culprit, progress)
    assert progress.stars[1] == 3  # replay improved the record


def test_wrong_accusations_cost_hearts_until_level_lost():
    run = engine.start_level(engine.Progress(), 1)
    engine.start_investigation(run)
    innocents = [s for s in SUSPECTS if s != run.culprit]
    assert engine.accuse(run, innocents[0]) == "wrong"
    assert run.event.key == f"wrong_{SUSPECT_KEYS[innocents[0]]}"
    assert engine.accuse(run, innocents[0]) == "ignored"  # same suspect twice is free
    assert engine.accuse(run, innocents[1]) == "wrong"
    assert engine.accuse(run, innocents[2]) == "lost"
    assert run.status == "lost" and run.hearts == 0 and run.event.key == "game_over"


def test_hint_targets_the_real_culprit_once():
    run = engine.start_level(engine.Progress(stars={1: 1, 2: 1}), 3)
    engine.start_investigation(run)
    assert engine.use_hint(run)
    assert run.event.key == f"hint_{SUSPECT_KEYS[run.culprit]}"
    assert not engine.use_hint(run)


def test_clue_readings_never_name_a_suspect():
    run = engine.start_level(engine.Progress(), 1)
    df = engine.level_data(run)
    for clue in engine.CLUES:
        assert not any(name in engine.clue_reading(clue, df) for name in SUSPECTS)


def test_every_line_has_a_gesture_and_an_audio_clip():
    for key in LINES:
        assert gesture_for(key) in {"wave", "think", "explain", "shake", "celebrate", "present"}
        path = os.path.join(AUDIO_DIR, f"{key}.mp3")
        assert os.path.isfile(path) and os.path.getsize(path) > 2000, key


def test_suspects_are_named_people():
    names = [person(s) for s in SUSPECTS]
    assert names == ["رامي", "أبو سليم", "وليد", "م. فراس"]
    for sid in SUSPECTS:
        assert SUSPECT_PROFILES[sid]["role"] and SUSPECT_PROFILES[sid]["avatar"]


def test_level_one_is_our_lecture():
    level = LEVELS[0]
    assert level["place"] == "قاعة 322أ" and "2:00–3:00" in level["time"] and "شعبة 4" in level["time"]
    assert CUTSCENES[1]["door"] == "322أ"


def test_every_level_has_a_cutscene_that_never_names_the_culprit():
    for level in LEVELS:
        cut = cutscene_payload(level["id"], "abc")
        assert cut["scene"] and cut["incident"] in {"noise", "drop", "flicker", "fade"}
        text = " ".join(str(v) for v in cut.values())
        assert not any(person(s).replace("م. ", "") in text for s in SUSPECTS)


def test_cutscene_can_be_skipped_straight_to_investigation():
    run = engine.start_level(engine.Progress(), 1)
    engine.start_investigation(run)  # skip button
    assert run.status == "investigating"


def test_match_board_points_to_the_culprit_in_every_level():
    progress = engine.Progress()
    progress.stars = {lv["id"]: 3 for lv in LEVELS}
    for lv in LEVELS:
        run = engine.start_level(progress, lv["id"])
        engine.finish_cutscene(run)
        engine.start_investigation(run)
        for clue in engine.SIGNS:
            engine.unlock_clue(run, clue)
        board = engine.match_board(run, engine.level_data(run))
        assert board["alive"] == [run.culprit], (lv["id"], board)
