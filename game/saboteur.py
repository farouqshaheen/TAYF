"""طيف — «اقلب الأدوار: إنت المخرّب»: the detective plays the saboteur, and the doctor tries to catch them.

Pure Python (no Streamlit) so it can be unit-tested; ``ui/saboteur.html`` runs the same model in the browser
from the constants exported by :func:`model_data` (it never hard-codes a number of its own).

The saboteur has four knobs, one per suspect's method. Each one costs the stream some dB of SNR and leaves
its trace on the four signs the doctor reads at the matching board (``engine.SIGNS``):

    method        knob                          SNR loss          signs it moves
    path_loss     the router moved  d  (dB)     d                 RSSI drops by d
    slow_fading   obstacles  k  (count)         4·k (by the end)  RSSI drops by 2·k on average, slope 4·k/60 dB/s
    interference  jammer  I  (dB of noise)      I                 noise rises by I
    fast_fading   moving reflectors  v  (m/s)   0.35·v            fluctuation ×(1 + v/10)

A sign fires past the same thresholds as ``engine.observed_signs``. The doctor then rules:
  1. not enough damage → the stream survives (failed);
  2. one method did more than DOMINANT of the damage → he names it (caught);
  3. the fired signs match one suspect's fingerprint exactly: if that method was used → caught; if not, an
     innocent suspect is blamed (framed: you escape, 1 star);
  4. the signs match nobody → you escape: ★★★ with ≤ 2 signs, ★★ with 3, ★ with 4.
The lesson: the matching board assumes one culprit; mixed causes leave a fingerprint that matches no one.
"""
from __future__ import annotations

from game import engine
from game.script import SUSPECT_PROFILES

BASE_SNR = 35.0          # dB, before the sabotage
INCIDENT_S = 60.0        # the sabotage lasts a minute (the slope is read over it)
DOMINANT = 0.6           # a method doing more than this share of the damage gives itself away
THRESH = {"rssi": 3.0, "noise": 3.0, "fluct": 2.0, "slope": 0.2}   # = engine.observed_signs

METHODS = {
    "path_loss": {"suspect": "الغايب", "knob": "d", "label": "بعّد الراوتر", "unit": "dB", "min": 0, "max": 15, "step": 0.5},
    "slow_fading": {"suspect": "الظل", "knob": "k", "label": "حط عوائق", "unit": "عائق", "min": 0, "max": 6, "step": 1},
    "interference": {"suspect": "الشبح", "knob": "I", "label": "شغّل جهاز تشويش", "unit": "dB", "min": 0, "max": 20, "step": 0.5},
    "fast_fading": {"suspect": "المرتجف", "knob": "v", "label": "حرّك عواكس", "unit": "m/s", "min": 0, "max": 30, "step": 1},
}

MISSIONS = (
    {"id": 1, "icon": "🎓", "title": "خرّب المحاضرة", "place": "قاعة 322أ", "target": 20.0, "banned": [],
     "brief": "البث المباشر للمحاضرة لازم يوقع: نزّل جودة الرابط 20 dB على الأقل، من غير ما الدكتور يعرف مين."},
    {"id": 2, "icon": "📚", "title": "المكتبة تحت التفتيش", "place": "مكتبة الجامعة", "target": 20.0, "banned": ["interference"],
     "brief": "الأمن بيفتّش الشنط: ممنوع تدخّل أي جهاز بث. نزّل الرابط 20 dB بغير التشويش."},
    {"id": 3, "icon": "🏟️", "title": "الراوتر مقفول بالملعب", "place": "ملعب الجامعة", "target": 24.0, "banned": ["path_loss"],
     "brief": "الراوتر مقفول عليه بخزانة، ما بتقدر تحرّكه. نزّل البث 24 dB بالطرق التانية."},
)


def effects(knobs: dict) -> dict:
    """SNR loss per method, the sign readings and which signs fire."""
    d, k, i, v = (float(knobs.get(x, 0) or 0) for x in ("d", "k", "I", "v"))
    loss = {"path_loss": d, "slow_fading": 4 * k, "interference": i, "fast_fading": 0.35 * v}
    reading = {"rssi": d + 2 * k, "noise": i, "fluct": 1 + v / 10, "slope": 4 * k / INCIDENT_S}
    fired = {s: reading[s] > THRESH[s] for s in THRESH}
    return {"loss": loss, "total": sum(loss.values()), "reading": reading, "fired": fired}


def verdict(mission: dict, knobs: dict) -> dict:
    """The doctor's ruling: outcome ('failed' | 'caught' | 'framed' | 'escaped'), stars, who he names and why."""
    knobs = {m: knobs.get(m, 0) for m in ("d", "k", "I", "v")}
    for method in mission["banned"]:
        knobs[METHODS[method]["knob"]] = 0
    e = effects(knobs)
    out = {**e, "stars": 0, "named": None, "reason": None}
    if e["total"] < mission["target"]:
        return {**out, "outcome": "failed"}
    used = [m for m, dB in e["loss"].items() if dB > 0]
    top = max(e["loss"], key=e["loss"].get)
    share = e["loss"][top] / e["total"]
    out["share"] = share
    if share > DOMINANT:
        return {**out, "outcome": "caught", "named": METHODS[top]["suspect"], "reason": "dominant"}
    match = next((s for s, exp in engine.EXPECTED.items() if all(exp[k] == e["fired"][k] for k in THRESH)), None)
    if match is not None:
        method = next(m for m, info in METHODS.items() if info["suspect"] == match)
        if method in used:
            return {**out, "outcome": "caught", "named": match, "reason": "fingerprint"}
        return {**out, "outcome": "framed", "named": match, "reason": "fingerprint", "stars": 1}
    n = sum(e["fired"].values())
    return {**out, "outcome": "escaped", "stars": 3 if n <= 2 else 2 if n == 3 else 1}


def model_data() -> dict:
    """Everything the browser needs to run the same model."""
    return {"base": BASE_SNR, "incident": INCIDENT_S, "dominant": DOMINANT, "thresh": THRESH, "signs": engine.SIGNS,
            "expected": engine.EXPECTED, "methods": METHODS, "missions": list(MISSIONS),
            "people": {s: {"name": p["name"], "avatar": p["avatar"], "color": p["color"], "method": p["method"]}
                       for s, p in SUSPECT_PROFILES.items()}}
