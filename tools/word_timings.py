"""When is each word said? Word start times for every voice clip, so the text appears WITH the voice.

The captions used to reveal words at an even pace over the clip's length, so they ran ahead of the voice
through every pause. This reads the clip itself instead:

  1. decode the mp3 (ffmpeg) and measure its loudness every 10 ms -> where he is speaking, where he pauses
  2. the script line is split into phrases at its punctuation (، . ! ؟ …); each phrase boundary is snapped to
     the real pause nearest to where it should fall
  3. inside a phrase, words share the *spoken* time (pauses skipped) by how long they are (letters)

    python tools/word_timings.py            # every clip -> static/doctor_character/assets/audio/timings.json
Run it again after regenerating any voice clip (tools/generate_voice_gemini.py does not do it for you).
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from game.script import DIALOGUE, LINES  # noqa: E402

AUDIO = ROOT / "static" / "doctor_character" / "assets" / "audio"
OUT = AUDIO / "timings.json"
RATE = 16000
HOP = 0.01                      # seconds per loudness frame
MIN_PAUSE = 0.15                # a quieter stretch at least this long is a pause
LEAD_GAP_DB = 22                # the first word starts at the first sound within this many dB of the peak …
ATTACK_FRAMES = 8               # … less 80 ms for the word's soft attack
SUSTAIN_FRAMES = 5              # … and lasts at least 50 ms (a click at the start of a clip is not a word)
# Where loudness alone gets a clip wrong (a chuckle before the line, a sigh after it, a slow dramatic phrase),
# the times are pinned: measured by transcribing pieces of the clip (local whisper, ggml-large-v3-turbo).
#   "start"/"end": where the speech starts and ends (s);  word index -> the second that word starts.
# The words between two pins are aligned by loudness inside that stretch only.
ANCHORS = {
    # a chuckle (0-0.66 s), «مسكونة» 1.88, «يا أبو سليم؟» slow from 3.1, «الأشباح» 5.6, «في تفسير علمي» 7.88
    "cs_l6_2": {"start": 1.85, 1: 3.1, 4: 5.6, 9: 7.88},
    # «الله يسمع منك…» 0-2.2, «بس من الظهر للمسا» from 2.64, «النت بيموت شوي شوي» 6.02-8.12, then a sigh
    "cs_l6_3": {"end": 8.12, 3: 2.64, 7: 6.02},
}
PHRASE_END = re.compile(r"[،,.!?؟…:؛]+[\"”»]*$")
HARAKAT = re.compile(r"[ً-ْـ]")


def texts() -> dict[str, str]:
    out = dict(LINES)
    out.update({k: v[1] for k, v in DIALOGUE.items()})
    return out


def loudness(path: pathlib.Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    pcm = np.frombuffer(raw, dtype=np.float32)
    n = int(RATE * HOP)
    frames = pcm[: len(pcm) // n * n].reshape(-1, n)
    return np.sqrt((frames ** 2).mean(axis=1) + 1e-12)


def voiced_mask(rms: np.ndarray, span: tuple[float | None, float | None] = (None, None)) -> np.ndarray:
    db = 20 * np.log10(rms)
    floor, peak = np.percentile(db, 8), np.percentile(db, 97)
    voiced = db > floor + 0.2 * (peak - floor)          # above the room tone (quiet endings count as speech)
    # bridge tiny dips inside words (< 80 ms), drop tiny blips (< 40 ms)
    v = voiced.copy()
    for value, longest in ((False, 8), (True, 4)):
        i = 0
        while i < len(v):
            if v[i] == value:
                j = i
                while j < len(v) and v[j] == value:
                    j += 1
                if j - i < longest and i > 0 and j < len(v):
                    v[i:j] = not value
                i = j
            else:
                i += 1
    # a breath or room noise before the first word (about −40 dB against a voice near −12 dB) is not speech:
    # the speech starts at the first strong sound, less a short attack, or the captions run ahead of the voice
    loud = (db > peak - LEAD_GAP_DB).astype(float)
    strong = np.flatnonzero(np.convolve(loud, np.ones(SUSTAIN_FRAMES), "valid") >= SUSTAIN_FRAMES)  # a click is not a word
    if len(strong):
        v[: max(0, strong[0] - ATTACK_FRAMES)] = False
    start, end = span
    if start is not None:
        v[: int(start / HOP)] = False
    if end is not None:
        v[int(end / HOP):] = False
    return v


def pauses(v: np.ndarray) -> list[tuple[int, int]]:
    """Silent stretches strictly inside the speech (frame index ranges)."""
    idx = np.flatnonzero(v)
    if not len(idx):
        return []
    first, last = idx[0], idx[-1]
    out, i = [], first
    while i <= last:
        if not v[i]:
            j = i
            while j <= last and not v[j]:
                j += 1
            if (j - i) * HOP >= MIN_PAUSE:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def weight(word: str) -> float:
    letters = len(re.sub(r"[^\w]", "", HARAKAT.sub("", word)))
    return max(1, letters) + 1.2      # +1.2: every word costs a little onset time, short ones included


def runs(v: np.ndarray) -> list[tuple[int, int]]:
    """Stretches of speech (frame ranges), split at real pauses (>= MIN_PAUSE)."""
    idx = np.flatnonzero(v)
    if not len(idx):
        return []
    out, a = [], idx[0]
    for g0, g1 in pauses(v):
        out.append((a, g0))
        a = g1
    out.append((a, idx[-1] + 1))
    return [r for r in out if r[1] - r[0] >= 4] or out


def align(text: str, rms: np.ndarray, span: tuple[float | None, float | None] = (None, None)) -> list[float]:
    """Word start times: words are grouped onto the stretches of speech between pauses by dynamic programming.

    Each group of consecutive words takes one or more consecutive stretches; the best grouping is the one whose
    stretches last as long as their words should (by letters, at this clip's own speaking rate), preferring to
    pause where the script has punctuation. Inside a group, words share its spoken frames by length.
    """
    words = text.split()
    if not words:
        return []
    v = voiced_mask(rms, span)
    R = runs(v)
    if not R:
        return [0.0] * len(words)
    w = np.array([weight(x) for x in words])
    dur = np.array([b - a for a, b in R], dtype=float)
    rate = dur.sum() / w.sum()                       # frames per weight unit
    cw = np.r_[0, np.cumsum(w)]
    cd = np.r_[0, np.cumsum(dur)]
    punct = [bool(PHRASE_END.search(x)) for x in words]
    W, N = len(words), len(R)
    INF = float("inf")
    best = np.full((W + 1, N + 1), INF)
    back = {}
    best[0, 0] = 0.0
    for i in range(1, W + 1):            # words[:i] placed
        for j in range(1, N + 1):        # runs[:j] used
            for a in range(max(0, i - 12), i):
                for b in range(max(0, j - 6), j):
                    if best[a, b] == INF:
                        continue
                    expect = (cw[i] - cw[a]) * rate
                    actual = cd[j] - cd[b]
                    c = (i - a) * np.log(actual / expect) ** 2
                    c += 0.35 * (j - b - 1) / (i - a)            # a stretch boundary inside the group
                    if i < W:
                        c += -0.25 if punct[i - 1] else 0.25     # a pause should follow punctuation
                    total = best[a, b] + c
                    if total < best[i, j]:
                        best[i, j] = total
                        back[(i, j)] = (a, b)
    groups, i, j = [], W, N
    if best[W, N] == INF:                # fewer words than stretches can't happen often; fall back to one group
        groups = [(0, W, 0, N)]
    else:
        while i > 0:
            a, b = back[(i, j)]
            groups.append((a, i, b, j))
            i, j = a, b
        groups.reverse()
    starts: list[float] = []
    for a, i, b, j in groups:
        frames = np.concatenate([np.arange(*R[k]) for k in range(b, j)])
        acc = 0.0
        total = w[a:i].sum()
        for x in w[a:i]:
            starts.append(round(float(frames[min(len(frames) - 1, int(acc / total * len(frames)))]) * HOP, 2))
            acc += x
    return starts


def pinned(text: str, rms: np.ndarray, pins: dict) -> list[float]:
    """Align the words between each pair of pins inside their own stretch of the clip."""
    words = text.split()
    cuts = sorted((i, t) for i, t in pins.items() if isinstance(i, int) and 0 < i < len(words))
    edges = [(0, pins.get("start"))] + cuts + [(len(words), pins.get("end"))]
    starts: list[float] = []
    for (a, t0), (b, t1) in zip(edges, edges[1:]):
        piece = align(" ".join(words[a:b]), rms, (t0, t1))
        if a and t0 is not None and piece:
            piece[0] = max(piece[0], t0)            # the pinned word starts on its pin
        starts += piece
    return starts


def main() -> None:
    lines = texts()
    result = {}
    for clip in sorted(AUDIO.glob("*.mp3")):
        key = clip.stem
        if key not in lines:
            continue
        rms = loudness(clip)
        result[key] = {"d": round(len(rms) * HOP, 2), "w": pinned(lines[key], rms, ANCHORS.get(key, {}))}
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(result)} clips -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
