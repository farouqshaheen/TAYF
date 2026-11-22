import os

import pytest

from analysis.diagnosis import rank_suspects
from game import engine
from game.script import CASES, LINES, SUSPECTS, SUSPECT_KEYS, gesture_for

AUDIO_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "doctor_character", "assets", "audio")


def test_campaign_has_three_distinct_culprits_and_is_reproducible():
    a = engine.new_game("سهل", seed=123)
    b = engine.new_game("سهل", seed=123)
    culprits = [c.culprit for c in a.cases]
    assert culprits == [c.culprit for c in b.cases]
    assert len(set(culprits)) == len(CASES)
    assert a.event.key == "brief_001"


@pytest.mark.parametrize("difficulty", list(engine.DIFFICULTIES))
def test_every_case_is_solvable_from_the_evidence(difficulty):
    # The physics must leave a fingerprint the rule engine can read at every difficulty.
    for seed in (1, 2, 3, 4):
        game = engine.new_game(difficulty, seed=seed)
        for run in game.cases:
            verdict = rank_suspects(engine.case_data(game, run))["verdict"]
            assert verdict == run.culprit, (difficulty, seed, run.case["id"], run.culprit, verdict)


def test_full_winning_flow_scores_and_ranks():
    game = engine.new_game("سهل", seed=7)
    for _ in game.cases:
        assert game.status == "briefing"
        engine.start_investigation(game)
        assert engine.unlock_clue(game, "snr")
        assert not engine.unlock_clue(game, "snr")  # no double charge
        assert engine.accuse(game, game.current.culprit) == "correct"
        assert game.event.key.startswith("reveal_")
        engine.next_case(game)
    assert game.status == "won"
    assert game.event.key == "campaign_won"
    assert game.score == 3 * (engine.CASE_BASE_POINTS - engine.CLUES["snr"][2])
    assert engine.rank_for(game.score)[0] == "شيرلوك الترددات"


def test_wrong_accusations_cost_hearts_until_game_over():
    game = engine.new_game("صعب", seed=9)
    engine.start_investigation(game)
    innocents = [s for s in SUSPECTS if s != game.current.culprit]
    assert engine.accuse(game, innocents[0]) == "wrong"
    assert game.event.key == f"wrong_{SUSPECT_KEYS[innocents[0]]}"
    assert engine.accuse(game, innocents[0]) == "ignored"  # same suspect twice is free
    assert engine.accuse(game, innocents[1]) == "wrong"
    assert engine.accuse(game, innocents[2]) == "lost"
    assert game.status == "lost" and game.hearts == 0
    assert game.event.key == "game_over"


def test_hint_targets_the_real_culprit_once():
    game = engine.new_game("متوسط", seed=11)
    engine.start_investigation(game)
    assert engine.use_hint(game)
    assert game.event.key == f"hint_{SUSPECT_KEYS[game.current.culprit]}"
    assert not engine.use_hint(game)


def test_clue_readings_never_name_a_suspect():
    game = engine.new_game("سهل", seed=5)
    df = engine.case_data(game)
    for clue in engine.CLUES:
        text = engine.clue_reading(clue, df)
        assert not any(name in text for name in SUSPECTS)


def test_every_reachable_line_has_a_gesture_and_an_audio_clip():
    for key in LINES:
        assert gesture_for(key) in {"wave", "think", "explain", "shake", "celebrate", "present"}
        path = os.path.join(AUDIO_DIR, f"{key}.mp3")
        assert os.path.isfile(path) and os.path.getsize(path) > 2000, key
