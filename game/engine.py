"""طيف — محرك لعبة «مين مخرّب على الدكتور محمد رسمي؟» (نظام المستويات).

Pure Python (no Streamlit) so it can be unit-tested.

* 8 story levels (``game/script.py::LEVELS``), each with its own place, culprit and difficulty.
* Two ways to play the map (switch any time):
  - free (default): every case is open, play any of them in any order;
  - campaign: like a real game, case 1 is open and solving a case opens the next one.
  Either way, solving a case moves the detective straight on to the next unsolved one, and once all eight
  are solved the closing film plays.
* Inside a level: open the evidence (each clue is free and the doctor explains it), then accuse. The
  desk is open from the start; a detective in a hurry may accuse early, but the game keeps nudging them
  to go through every clue first (and the doctor remarks when they have).
* Points (max 300) drop only for the hint and for wrong accusations; 1–3 stars; 3 hearts per level.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

import pandas as pd

from analysis.metrics import compare_phases
from game.script import LEVEL_BY_ID, LEVELS, LINES, SUSPECT_KEYS, SUSPECTS, gesture_for
from simulation.data_generator import run_simulation
from simulation.scenarios import LinkParams
from simulation.wireless_link import ber_qpsk

CLUES = {
    # key: (title, icon, cost) — every clue must be studied before accusing, so they're all free
    "rssi": ("نبض الإشارة RSSI", "🩺", 0),
    "snr": ("جودة الرابط SNR", "📶", 0),
    "noise": ("أرضية الضوضاء", "🔊", 0),
    "fluct": ("بصمة التذبذب", "〰️", 0),
    "slope": ("ميل الانحدار", "📉", 0),
    "packets": ("الحزم المفقودة", "📦", 0),
    "qpsk": ("كوكبة QPSK", "🔭", 0),
}

LEVEL_POINTS = 300
HINT_COST = 60
WRONG_COST = 100
START_HEARTS = 3
STAR_THRESHOLDS = (260, 160)  # clean = ★★★ · a hint or one wrong guess = ★★ · more = ★
MAX_STARS = 3 * len(LEVELS)

RANKS = (  # by total stars (max 24)
    (22, "شيرلوك الترددات", "🕵️‍♂️"),
    (16, "كبير المحققين", "🎖️"),
    (8, "محقق ميداني", "🔎"),
    (0, "محقق متدرّب", "🧑‍🎓"),
)


def difficulty_label(severity: float) -> tuple[str, str]:
    if severity >= 1.0:
        return "سهل", "🟢"
    if severity >= 0.8:
        return "متوسط", "🟡"
    return "صعب", "🔴"


@dataclass
class DoctorEvent:
    key: str
    text: str
    gesture: str
    serial: str
    followup: str | None = None  # a second line the doctor says 3 s after this one ends


@dataclass
class Progress:
    """What the detective has achieved across levels (kept for the browser session)."""
    stars: dict[int, int] = field(default_factory=dict)
    best_points: dict[int, int] = field(default_factory=dict)
    finale_seen: bool = False
    last_solved: int | None = None   # the case just solved: the map walks from it to the next one
    campaign: bool = False           # False: every case open · True: one after another

    def is_unlocked(self, level_id: int) -> bool:
        """Free mode: every case. Campaign: case 1, every solved case, and the first unsolved one."""
        if level_id not in LEVEL_BY_ID:
            return False
        if not self.campaign:
            return True
        return level_id in self.stars or level_id == (self.next_level or 0) or level_id == 1

    def next_after(self, level_id: int | None) -> int | None:
        """Where to go after solving `level_id`: the next unsolved case after it, else the first unsolved one."""
        unsolved = [lv["id"] for lv in LEVELS if lv["id"] not in self.stars]
        later = [i for i in unsolved if level_id is not None and i > level_id]
        return (later or unsolved or [None])[0]

    @property
    def total_stars(self) -> int:
        return sum(self.stars.values())

    @property
    def solved(self) -> int:
        return len(self.stars)

    @property
    def all_solved(self) -> bool:
        return self.solved == len(LEVELS)

    @property
    def next_level(self) -> int | None:
        for level in LEVELS:
            if level["id"] not in self.stars:
                return level["id"]
        return None


@dataclass
class LevelRun:
    level: dict
    unlocked: list[str] = field(default_factory=lambda: ["rssi"])
    wrong: list[str] = field(default_factory=list)
    hint_used: bool = False
    hearts: int = START_HEARTS
    status: str = "cutscene"  # cutscene → briefing → investigating → solved | lost
    points: int = 0
    stars: int = 0
    event: DoctorEvent | None = None
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:6])
    _serial: int = 0

    @property
    def culprit(self) -> str:
        return self.level["culprit"]

    @property
    def seed(self) -> int:
        return self.level["id"] * 100

    @property
    def spent(self) -> int:
        clue_cost = sum(CLUES[c][2] for c in self.unlocked)
        return clue_cost + (HINT_COST if self.hint_used else 0) + WRONG_COST * len(self.wrong)

    @property
    def live_points(self) -> int:
        return max(0, LEVEL_POINTS - self.spent)

    @property
    def missing_clues(self) -> list[str]:
        return [c for c in CLUES if c not in self.unlocked]

    @property
    def studied_all(self) -> bool:
        """Every clue has been opened (the desk is open either way; this drives the hints)."""
        return not self.missing_clues

    def say(self, key: str) -> DoctorEvent:
        self._serial += 1
        self.event = DoctorEvent(key, LINES[key], gesture_for(key), f"{self.run_id}-{self._serial}")
        return self.event


def stars_for(points: int) -> int:
    high, mid = STAR_THRESHOLDS
    return 3 if points >= high else 2 if points >= mid else 1


def start_level(progress: Progress, level_id: int) -> LevelRun:
    if level_id not in LEVEL_BY_ID:
        raise ValueError(f"unknown level: {level_id}")
    if not progress.is_unlocked(level_id):
        raise ValueError(f"level {level_id} is still locked: solve the case before it first")
    run = LevelRun(level=LEVEL_BY_ID[level_id])
    run.say(f"brief_{run.level['key']}")  # the doctor speaks it at the end of the cutscene
    return run


def finish_cutscene(run: LevelRun) -> bool:
    """Cutscene watched or skipped: open the case file (the briefing line was already heard)."""
    if run.status != "cutscene":
        return False
    run.status = "briefing"
    return True


def level_params(run: LevelRun) -> LinkParams:
    return LinkParams(freq_mhz=run.level["freq_mhz"], dist_km=run.level["dist_km"])


def level_data(run: LevelRun) -> pd.DataFrame:
    return run_simulation(run.culprit, level_params(run), seed=run.seed, severity=run.level["severity"])


def start_investigation(run: LevelRun) -> None:
    finish_cutscene(run)
    if run.status == "briefing":
        run.status = "investigating"
        run.say("clue_rssi")


def unlock_clue(run: LevelRun, clue: str) -> bool:
    if run.status != "investigating" or clue not in CLUES or clue in run.unlocked:
        return False
    run.unlocked.append(clue)
    event = run.say(f"clue_{clue}")
    if run.studied_all:  # the seventh clue: he teases the detective once its explanation is over
        event.followup = "all_clues"
    return True


def use_hint(run: LevelRun) -> bool:
    if run.status != "investigating" or run.hint_used:
        return False
    run.hint_used = True
    run.say(f"hint_{SUSPECT_KEYS[run.culprit]}")
    return True


def accuse(run: LevelRun, suspect: str, progress: Progress | None = None) -> str:
    """Returns 'correct', 'wrong', 'lost' or 'ignored'."""
    if run.status != "investigating" or suspect not in SUSPECTS or suspect in run.wrong:
        return "ignored"
    if suspect == run.culprit:
        run.points = max(60, run.live_points)
        run.stars = stars_for(run.points)
        run.status = "solved"
        run.say(f"reveal_{run.level['key']}")
        if progress is not None:
            level_id = run.level["id"]
            progress.stars[level_id] = max(progress.stars.get(level_id, 0), run.stars)
            progress.best_points[level_id] = max(progress.best_points.get(level_id, 0), run.points)
            progress.last_solved = level_id
        return "correct"
    run.wrong.append(suspect)
    run.hearts -= 1
    if run.hearts <= 0:
        run.status = "lost"
        run.say("game_over")
        return "lost"
    run.say(f"wrong_{SUSPECT_KEYS[suspect]}")
    return "wrong"


def rank_progress(total_stars: int) -> dict:
    """The rank ladder: where the detective stands and how many stars the next rank needs."""
    ladder = sorted(RANKS)                                   # low -> high
    idx = max(i for i, (need, _t, _i) in enumerate(ladder) if total_stars >= need)
    cur_need, title, icon = ladder[idx]
    nxt = ladder[idx + 1] if idx + 1 < len(ladder) else None
    span = (nxt[0] - cur_need) if nxt else 1
    return {"title": title, "icon": icon, "level": idx, "levels": len(ladder),
            "ladder": [{"title": t, "icon": i, "need": n} for n, t, i in ladder],
            "next": {"title": nxt[1], "icon": nxt[2], "need": nxt[0], "left": nxt[0] - total_stars} if nxt else None,
            "fraction": 1.0 if not nxt else (total_stars - cur_need) / span}


def rank_for(total_stars: int) -> tuple[str, str]:
    for threshold, title, icon in RANKS:
        if total_stars >= threshold:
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

# ---------------------------------------------------------------- the matching board
# Four yes/no signs, each read from one clue, are enough to tell the suspects apart.
SIGNS = {
    "rssi": "هل قوة الإشارة (RSSI) نزلت؟",
    "noise": "هل الضوضاء ارتفعت؟",
    "fluct": "هل الإشارة صارت ترجف بعنف؟",
    "slope": "هل النزول تدريجي مع الوقت؟",
}
# what each suspect's method does to those signs
EXPECTED = {
    "الشبح": {"rssi": False, "noise": True, "fluct": False, "slope": False},
    "الغايب": {"rssi": True, "noise": False, "fluct": False, "slope": False},
    "المرتجف": {"rssi": False, "noise": False, "fluct": True, "slope": False},
    "الظل": {"rssi": True, "noise": False, "fluct": False, "slope": True},
}


def observed_signs(df: pd.DataFrame) -> dict[str, bool]:
    """The answer the data gives to each sign (thresholds sit far from every level's values)."""
    s = compare_phases(df)
    return {
        "rssi": s["rssi_dbm"]["delta"] < -3.0,
        "noise": s["noise_power_dbm"]["delta"] > 3.0,
        "fluct": s["fluct_ratio"] > 2.0,
        "slope": s["rssi_slope"] < -0.2,
    }


def match_board(run: "LevelRun", df: pd.DataFrame) -> dict:
    """For each suspect: how many opened signs agree / disagree with their method."""
    seen = observed_signs(df)
    opened = [k for k in SIGNS if k in run.unlocked]
    rows = {}
    for suspect, expect in EXPECTED.items():
        agree = sum(expect[k] == seen[k] for k in opened)
        rows[suspect] = {"agree": agree, "against": len(opened) - agree}
    alive = [s for s, r in rows.items() if r["against"] == 0 and s not in run.wrong]
    return {"seen": {k: seen[k] for k in opened}, "opened": opened, "rows": rows,
            "alive": alive, "solved_by_board": len(alive) == 1}


def clue_meaning(clue: str, df: pd.DataFrame) -> str:
    """The plain-language meaning of a clue's reading (shown right under the number)."""
    s = compare_phases(df)
    seen = observed_signs(df)
    if clue == "rssi":
        return "الإشارة نزلت بوضوح 👇" if seen["rssi"] else "الإشارة ضلّت ثابتة تقريباً ➖"
    if clue == "noise":
        return "الضوضاء ارتفعت بقوة: في حدا عم يزعّق على القناة 📢" if seen["noise"] else "الضوضاء ما تغيّرت ➖"
    if clue == "fluct":
        return "الإشارة صارت ترجف بعنف حول متوسطها 〰️" if seen["fluct"] else "ما في رجفة غير طبيعية ➖"
    if clue == "slope":
        return "النزول تدريجي وثابت مع الوقت 📉" if seen["slope"] else "ما في نزول تدريجي (يا ثابتة يا قفزة وحدة) ➖"
    if clue == "snr":
        return "جودة الرابط انهارت" if s["snr_db"]["delta"] < -3 else "جودة الرابط ما تأثرت كثير"
    if clue in ("packets", "qpsk"):
        return "بيأكّد إنو في خلل، بس كل المشتبهين ممكن يسببوه"
    raise KeyError(clue)
