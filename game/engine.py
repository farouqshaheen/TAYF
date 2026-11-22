"""طيف — محرك لعبة «مين مخرّب على الدكتور محمد رسمي؟».

Pure Python (no Streamlit) so it can be unit-tested. A campaign is three
cases; each case hides one culprit. The detective unlocks clues, may ask the
doctor for a hint, and accuses a suspect. Wrong accusations cost hearts.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from analysis.metrics import compare_phases
from game.script import CASES, LINES, SUSPECT_KEYS, SUSPECTS, gesture_for
from simulation.data_generator import run_simulation
from simulation.scenarios import LinkParams
from simulation.wireless_link import ber_qpsk

DIFFICULTIES = {
    # name: (incident severity, label, description)
    "سهل": (1.0, "🟢", "آثار واضحة جداً — مثالي لأول مرة"),
    "متوسط": (0.85, "🟡", "آثار واضحة لكن تحتاج مقارنة"),
    "صعب": (0.7, "🔴", "آثار خفيفة — محققين محترفين فقط"),
}

CLUES = {
    # key: (title, icon, cost)
    "rssi": ("نبض الإشارة RSSI", "🩺", 0),
    "snr": ("جودة الرابط SNR", "📶", 40),
    "noise": ("أرضية الضوضاء", "🔊", 40),
    "fluct": ("بصمة التذبذب", "〰️", 40),
    "slope": ("ميل الانحدار", "📉", 40),
    "packets": ("الحزم المفقودة", "📦", 30),
    "qpsk": ("كوكبة QPSK", "🔭", 30),
}

CASE_BASE_POINTS = 300
HINT_COST = 60
WRONG_COST = 100
START_HEARTS = 3

RANKS = (
    (760, "شيرلوك الترددات", "🕵️‍♂️"),
    (620, "كبير المحققين", "🎖️"),
    (420, "محقق ميداني", "🔎"),
    (0, "محقق متدرّب", "🧑‍🎓"),
)


@dataclass
class DoctorEvent:
    key: str
    text: str
    gesture: str
    serial: int

    @property
    def audio(self) -> str:
        return f"assets/audio/{self.key}.mp3"


@dataclass
class CaseRun:
    case: dict
    culprit: str
    seed: int
    unlocked: list[str] = field(default_factory=lambda: ["rssi"])
    wrong: list[str] = field(default_factory=list)
    hint_used: bool = False
    solved: bool = False
    points: int = 0

    @property
    def spent(self) -> int:
        clue_cost = sum(CLUES[c][2] for c in self.unlocked)
        return clue_cost + (HINT_COST if self.hint_used else 0) + WRONG_COST * len(self.wrong)


@dataclass
class Game:
    difficulty: str
    seed: int
    cases: list[CaseRun]
    index: int = 0
    hearts: int = START_HEARTS
    score: int = 0
    status: str = "briefing"  # briefing → investigating → solved → (next) … → won | lost
    started_at: float = field(default_factory=time.time)
    event: DoctorEvent | None = None
    _serial: int = 0

    # ---------- helpers ----------
    @property
    def current(self) -> CaseRun:
        return self.cases[self.index]

    @property
    def severity(self) -> float:
        return DIFFICULTIES[self.difficulty][0]

    def say(self, key: str) -> DoctorEvent:
        self._serial += 1
        self.event = DoctorEvent(key, LINES[key], gesture_for(key), self._serial)
        return self.event


def new_game(difficulty: str = "سهل", seed: int | None = None) -> Game:
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"unknown difficulty: {difficulty}")
    seed = int(seed if seed is not None else random.SystemRandom().randrange(1, 10**6))
    rng = random.Random(seed)
    culprits = rng.sample(list(SUSPECTS), k=len(CASES))  # three different culprits
    cases = [CaseRun(case=c, culprit=culprits[i], seed=seed * 10 + i) for i, c in enumerate(CASES)]
    game = Game(difficulty=difficulty, seed=seed, cases=cases)
    game.say(f"brief_{cases[0].case['id']}")
    return game


def case_params(run: CaseRun) -> LinkParams:
    return LinkParams(freq_mhz=run.case["freq_mhz"], dist_km=run.case["dist_km"])


def case_data(game: Game, run: CaseRun | None = None) -> pd.DataFrame:
    run = run or game.current
    return run_simulation(run.culprit, case_params(run), seed=run.seed, severity=game.severity)


def start_investigation(game: Game) -> None:
    if game.status == "briefing":
        game.status = "investigating"
        game.say("clue_rssi")


def unlock_clue(game: Game, clue: str) -> bool:
    run = game.current
    if game.status != "investigating" or clue not in CLUES or clue in run.unlocked:
        return False
    run.unlocked.append(clue)
    game.say(f"clue_{clue}")
    return True


def use_hint(game: Game) -> bool:
    run = game.current
    if game.status != "investigating" or run.hint_used:
        return False
    run.hint_used = True
    game.say(f"hint_{SUSPECT_KEYS[run.culprit]}")
    return True


def accuse(game: Game, suspect: str) -> str:
    """Returns 'correct', 'wrong', 'lost', or 'ignored'."""
    run = game.current
    if game.status != "investigating" or suspect not in SUSPECTS or suspect in run.wrong:
        return "ignored"
    if suspect == run.culprit:
        run.solved = True
        run.points = max(60, CASE_BASE_POINTS - run.spent)
        game.score += run.points
        game.status = "solved"
        game.say(f"reveal_{run.case['id']}_{SUSPECT_KEYS[suspect]}")
        return "correct"
    run.wrong.append(suspect)
    game.hearts -= 1
    if game.hearts <= 0:
        game.status = "lost"
        game.say("game_over")
        return "lost"
    game.say(f"wrong_{SUSPECT_KEYS[suspect]}")
    return "wrong"


def next_case(game: Game) -> None:
    if game.status != "solved":
        return
    if game.index + 1 >= len(game.cases):
        game.status = "won"
        game.say("campaign_won")
        return
    game.index += 1
    game.status = "briefing"
    game.say(f"brief_{game.current.case['id']}")


def rank_for(score: int) -> tuple[str, str]:
    for threshold, title, icon in RANKS:
        if score >= threshold:
            return title, icon
    return RANKS[-1][1], RANKS[-1][2]


def clue_reading(clue: str, df: pd.DataFrame) -> str:
    """A neutral, numeric observation for each clue (never names the culprit)."""
    s = compare_phases(df)
    if clue == "rssi":
        return f"متوسط RSSI تغيّر بمقدار {s['rssi_dbm']['delta']:+.1f} dB أثناء الحادث."
    if clue == "snr":
        return f"SNR تغيّر من {s['snr_db']['baseline_mean']:.1f} إلى {s['snr_db']['incident_mean']:.1f} dB ({s['snr_db']['delta']:+.1f})."
    if clue == "noise":
        return f"أرضية الضوضاء تغيّرت بمقدار {s['noise_power_dbm']['delta']:+.1f} dB."
    if clue == "fluct":
        return f"التذبذب الصافي حول خط الاتجاه صار ×{s['fluct_ratio']:.1f} مقارنة بالخط الأساسي."
    if clue == "slope":
        return f"ميل RSSI أثناء الحادث = {s['rssi_slope']:+.2f} dB لكل ثانية."
    if clue == "packets":
        return f"فقدان الحزم: {s['packet_loss_pct']['baseline_mean']:.1f}% ← {s['packet_loss_pct']['incident_mean']:.1f}%."
    if clue == "qpsk":
        before = ber_qpsk(10 ** (s["snr_db"]["baseline_mean"] / 10))
        during = ber_qpsk(10 ** (s["snr_db"]["incident_mean"] / 10))
        return f"معدل أخطاء البت BER: {before:.1e} ← {during:.1e}."
    raise KeyError(clue)


def elapsed_minutes(game: Game) -> float:
    return (time.time() - game.started_at) / 60.0


__all__ = [
    "CLUES", "DIFFICULTIES", "Game", "CaseRun", "DoctorEvent", "new_game", "case_data",
    "start_investigation", "unlock_clue", "use_hint", "accuse", "next_case", "rank_for",
    "clue_reading", "elapsed_minutes", "np",
]
