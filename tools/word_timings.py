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
MIN_PAUSE = 0.16                # a quieter stretch at least this long is a pause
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


def voiced_mask(rms: np.ndarray) -> np.ndarray:
    db = 20 * np.log10(rms)
    floor, peak = np.percentile(db, 8), np.percentile(db, 97)
    voiced = db > floor + 0.3 * (peak - floor)          # well above the room tone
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


def align(text: str, rms: np.ndarray) -> list[float]:
    words = text.split()
    v = voiced_mask(rms)
    idx = np.flatnonzero(v)
    if not len(idx) or not words:
        return [0.0] * len(words)
    cum = np.cumsum(v)                       # voiced frames up to each frame
    total_voiced = cum[-1]

    def frame_at_voiced(k: float) -> int:     # the frame where k voiced frames have passed
        return int(np.searchsorted(cum, max(1, min(total_voiced, k))))

    w = np.array([weight(x) for x in words])
    share = np.cumsum(w) / w.sum()           # expected voiced progress at the END of each word
    # phrase boundaries: after words that end with punctuation (not the last word)
    cuts = [i for i, x in enumerate(words[:-1]) if PHRASE_END.search(x)]
    gaps = pauses(v)
    # snap each boundary to a real pause: the pause whose voiced position is nearest the expected one
    anchors = [(-1, 0.0)]                    # (word index the phrase ends at, voiced frames spoken by then)
    used = set()
    for c in cuts:
        expect = share[c] * total_voiced
        best, best_d = None, None
        for g, (a, b) in enumerate(gaps):
            if g in used:
                continue
            d = abs(cum[a] - expect)
            if best_d is None or d < best_d:
                best, best_d = g, d
        if best is not None and best_d < 0.35 * total_voiced and cum[gaps[best][0]] > anchors[-1][1]:
            used.add(best)
            anchors.append((c, float(cum[gaps[best][0]])))
    anchors.append((len(words) - 1, float(total_voiced)))
    starts: list[float] = []
    for (i0, v0), (i1, v1) in zip(anchors, anchors[1:]):
        seg = w[i0 + 1:i1 + 1]
        acc = v0
        for x in seg:
            f = frame_at_voiced(acc + 1)
            starts.append(round(f * HOP, 2))
            acc += (v1 - v0) * x / seg.sum()
    return starts


def main() -> None:
    lines = texts()
    result = {}
    for clip in sorted(AUDIO.glob("*.mp3")):
        key = clip.stem
        if key not in lines:
            continue
        rms = loudness(clip)
        result[key] = {"d": round(len(rms) * HOP, 2), "w": align(lines[key], rms)}
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(result)} clips -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
