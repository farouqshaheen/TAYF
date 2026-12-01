"""Dr. Mohammad Rasmi's voice with Gemini TTS (free tier) — gemini-3.8-flash-tts + Voice Design.

Pipeline (same idea as the ONYX/Oni reels):
  1. speak each line of ``game/script.py`` verbatim with a designed (or prebuilt) voice; the emotion
     goes in ``speech_metadata.style`` and vocal tags like <laugh> go inline — never stage directions
  2. clean with ffmpeg (trim, warm EQ, gentle compression, -16 LUFS) -> mp3 for the web
  3. transcribe it back with gemini-3.5-transcribe and compare with the script; retake up to 4x

Key: GEMINI_API_KEY or ~/.cache/tayf/gemini-key.txt (never printed, never committed).

    python tools/generate_voice_gemini.py --design            # create the doctor's custom voices + previews
    python tools/generate_voice_gemini.py --sample            # same line in each candidate voice
    python tools/generate_voice_gemini.py --voice <id|name>   # generate all lines with the chosen voice
"""
from __future__ import annotations

import base64
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from game.script import DIALOGUE, LINES  # noqa: E402
from generate_voice_eleven import CLEAN, match_score  # noqa: E402  (shared clean-up + scoring)

OUT = ROOT / "static" / "doctor_character" / "assets" / "audio"
REPORT = ROOT / "tools" / "voice_report.json"
SAMPLES = ROOT / "tools" / "voice_samples"
VOICES_FILE = ROOT / "tools" / "voice_designs.json"
TTS_MODEL = "gemini-3.8-flash-tts"
STT_MODEL = "gemini-3.5-transcribe"

# A generic professor persona — NOT a clone of any real person's voice.
DESIGNS = {
    "professor_warm": (
        "A warm, respected Jordanian university professor in his late fifties. Deep, calm, slightly husky baritone. "
        "Speaks natural Levantine Jordanian Arabic with an Amman accent, clear articulation, friendly authority, "
        "like a beloved lecturer telling a story to his students."
    ),
    "professor_firm": (
        "A confident Jordanian computer-networks professor in his mid fifties. Rich, steady, low-pitched voice with "
        "a natural Levantine Jordanian accent. Precise and articulate, a hint of dry humour, the voice of an "
        "experienced investigator briefing his team."
    ),
}
PREBUILT = ["Gacrux", "Algenib", "Charon"]  # "Mature", "Gravelly", "Informative"

STYLES = {
    "game_welcome": "warm and welcoming, inviting, with a smile in the voice",
    "brief": "serious and slightly worried, measured pace, like reporting an incident",
    "clue": "calm and explanatory, like a teacher pointing at a chart",
    "hint": "playful and conspiratorial, lowering the voice a little",
    "wrong": "disappointed but kind, shaking his head, patient",
    "reveal": "excited and triumphant, energetic, building to a happy laugh at the end",
    "game_over": "sympathetic and encouraging, gentle",
    "campaign_won": "proud and delighted, celebratory",
    "lab_welcome": "warm and welcoming",
    "lab_verdict": "confident and clear, announcing a verdict",
    "lessons_first": "warm but firm, a professor advising his detective before the work starts",
    "lesson": "calm, clear and friendly, a teacher explaining step by step to a student, unhurried",
}


def api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY", "")
    if not key:
        path = pathlib.Path.home() / ".cache" / "tayf" / "gemini-key.txt"
        if path.exists():
            # Keys come as "AIza…" or the newer "AQ.…" format (contains a dot): take the token verbatim.
            match = re.search(r"(AIza[\w\-]{30,}|AQ\.[\w.\-]{20,}|[\w.\-]{30,})", path.read_text(encoding="utf-8-sig", errors="ignore"))
            key = match.group(0) if match else ""
    if not key:
        sys.exit("No Gemini key: put it in ~/.cache/tayf/gemini-key.txt or set GEMINI_API_KEY")
    return key


def client():
    from google import genai
    return genai.Client(api_key=api_key(), http_options={"api_version": "v1beta"})


# The other people in the cutscene conversations: a prebuilt Gemini voice each, all different from the doctor.
GUEST_VOICES = {"rami": "Puck", "abu_salim": "Algenib", "walid": "Fenrir", "firas": "Orus",
                "dean": "Iapetus", "commentator": "Sadachbia"}


def style_for(key: str) -> str:
    if key in DIALOGUE:  # every conversation line carries its own direction
        return DIALOGUE[key][2]
    family = next((f for f in STYLES if key == f or key.startswith(f + "_")), "")
    return STYLES.get(family, "calm and clear")


# Words the voice misread (checked by transcription): vowel marks go to the TTS only; the
# on-screen text stays as written in game/script.py.
PRONOUNCE = {"الميل بيحكيلك": "المَيْل بيحكيلك", "بيكذب": "بيكْذِب"}


def script_text(key: str) -> str:
    text = LINES[key]
    for word, said in PRONOUNCE.items():
        text = text.replace(word, said)
    if key.startswith("reveal_"):
        text = text.replace("وأخيراً", "<laugh> وأخيراً")
    if key == "all_clues":  # a friendly chuckle at the detective
        text = text.replace("أكل راسك!", "أكل راسك! <laugh>")
    return text


API = "https://generativelanguage.googleapis.com/v1beta/interactions"


class QuotaExhausted(RuntimeError):
    """The free-tier daily quota for a model is used up (Google says when it resets)."""


def with_retry(fn, tries: int = 6):  # kept for the SDK-based voice design call
    for attempt in range(tries):
        try:
            return fn()
        except Exception as error:
            if attempt == tries - 1 or not re.search(r"429|RESOURCE_EXHAUSTED|503|UNAVAILABLE|500", str(error)):
                raise
            time.sleep(20 * (attempt + 1))


def post(body: dict, timeout: int = 240) -> dict:
    """POST to the Interactions API with a hard timeout and honest rate-limit handling."""
    import urllib.error
    import urllib.request

    data = json.dumps(body).encode()
    for attempt in range(5):
        req = urllib.request.Request(API, data=data, headers={"x-goog-api-key": api_key(), "Content-Type": "application/json"})
        try:
            return json.load(urllib.request.urlopen(req, timeout=timeout))
        except urllib.error.HTTPError as error:
            payload = error.read().decode(errors="replace")
            message = (json.loads(payload).get("error", {}) if payload.startswith("{") else {}).get("message", payload)[:300]
            if error.code == 429:
                wait = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?([\d.]+)s", message)
                seconds = (int(wait.group(1) or 0) * 3600 + int(wait.group(2) or 0) * 60 + float(wait.group(3))) if wait else 60
                if "per day" in message or seconds > 150:
                    raise QuotaExhausted(message)
                print(f"    per-minute limit, waiting {seconds:.0f}s...", flush=True)
                time.sleep(seconds + 2)
                continue
            if error.code in (500, 502, 503, 504):
                time.sleep(10 * (attempt + 1))
                continue
            raise RuntimeError(f"{error.code}: {message}")
        except (TimeoutError, OSError) as error:  # network hiccup or server took too long
            print(f"    network: {error}; retrying", flush=True)
            time.sleep(10)
    raise RuntimeError("Gemini did not answer after several retries")


def _walk(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from _walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk(value)


def tts_blocks(blocks: list[tuple[str, str]], voice: str, model: str) -> bytes:
    """Speak several (text, style) blocks in ONE request; returns WAV bytes."""
    content = [{"type": "text", "text": text, "annotations": [{"type": "speech_metadata", "style": style}]} for text, style in blocks]
    result = post({"model": model, "input": [{"type": "user_input", "content": content}],
                   "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voice}]}})
    for node in _walk(result):
        if isinstance(node.get("data"), str) and str(node.get("mime_type", "")).startswith("audio"):
            return base64.b64decode(node["data"])
    raise RuntimeError("no audio in response")


def tts(c, text: str, voice: str, style: str, model: str | None = None) -> bytes:
    return tts_blocks([(text, style)], voice, model or TTS_MODEL)


def transcribe(c, path: pathlib.Path) -> str:
    audio = {"type": "audio", "data": base64.b64encode(path.read_bytes()).decode(), "mime_type": "audio/mpeg"}
    result = post({"model": STT_MODEL, "input": [{"type": "user_input", "content": [audio]}],
                   "generation_config": {"transcription_config": {"mode": "verbatim"}}})
    texts = []
    for step in result.get("steps", []):
        if step.get("type") == "model_output":
            texts += [n["text"] for n in _walk(step) if n.get("type") == "text" and isinstance(n.get("text"), str)]
    return " ".join(texts) or str(result.get("output_text", ""))


def audio_seconds(path: pathlib.Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def split_on_silences(wav: pathlib.Path, count: int) -> list[tuple[float, float]]:
    """Cut a batch into ``count`` parts at the ``count-1`` longest pauses."""
    duration = audio_seconds(wav)
    if count == 1:
        return [(0.0, duration)]
    probe = subprocess.run(["ffmpeg", "-v", "info", "-i", str(wav), "-af", "silencedetect=noise=-38dB:d=0.35", "-f", "null", "-"],
                           capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", probe.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", probe.stderr)]
    gaps = [(e - s, (s + e) / 2) for s, e in zip(starts, ends) if 0.2 < s < duration - 0.3]
    cuts = sorted(mid for _, mid in sorted(gaps, reverse=True)[:count - 1])
    if len(cuts) != count - 1:
        raise RuntimeError(f"found {len(cuts) + 1} parts, expected {count}")
    edges = [0.0, *cuts, duration]
    return list(zip(edges[:-1], edges[1:]))


def clean(wav_bytes: bytes, out: pathlib.Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        raw = pathlib.Path(tmp) / "raw.wav"
        raw.write_bytes(wav_bytes)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", CLEAN, "-ar", "44100", "-ac", "1",
                        "-c:a", "libmp3lame", "-b:a", "128k", str(out)], check=True)


def render(c, key: str, voice: str, out: pathlib.Path, attempts: int = 4) -> dict:
    best = None
    for attempt in range(1, attempts + 1):
        with tempfile.TemporaryDirectory() as tmp:
            candidate = pathlib.Path(tmp) / "take.mp3"
            clean(tts(c, script_text(key), voice, style_for(key)), candidate)
            heard = transcribe(c, candidate)
            score = match_score(LINES[key], heard)
            if re.search(r"\b(laugh|style|warm|serious)\b", heard, re.I):
                score -= 0.5  # a tag or direction was read aloud
            if best is None or score > best["score"]:
                best = {"score": round(score, 2), "heard": heard, "attempt": attempt}
                out.write_bytes(candidate.read_bytes())
        print(f"  {key} try {attempt}: {score:.2f} | {heard[:90]}", flush=True)
        if score >= 0.8:
            break
    return best


def render_batch(keys: list[str], voice: str, model: str, verify: bool = True) -> dict[str, dict]:
    """One TTS request for several lines, split at the pauses, every part transcribed and scored."""
    blocks = [(script_text(k) + " ... <long pause> <long pause>", style_for(k)) for k in keys]
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        wav = pathlib.Path(tmp) / "batch.wav"
        wav.write_bytes(tts_blocks(blocks, voice, model))
        parts = split_on_silences(wav, len(keys))
        total_chars = sum(len(LINES[k]) for k in keys)
        total_secs = parts[-1][1]
        for key, (start, end) in zip(keys, parts):
            expected = total_secs * len(LINES[key]) / total_chars
            if len(keys) > 1 and not (0.45 * expected <= end - start <= 2.2 * expected):
                raise RuntimeError(f"part for {key} is {end - start:.1f}s, expected about {expected:.1f}s")
            piece = pathlib.Path(tmp) / f"{key}.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-ss", f"{start:.3f}", "-to", f"{end:.3f}", str(piece)], check=True)
            out = pathlib.Path(tmp) / f"{key}.mp3"
            clean(piece.read_bytes(), out)
            if verify:
                heard = transcribe(None, out)
                score = round(verify_score(key, heard), 2)
            else:
                heard, score = "", None  # checked later with --verify-only
            results[key] = {"score": score, "heard": heard, "verified": verify, "attempt": 1,
                            "seconds": round(audio_seconds(out), 2), "path": out.read_bytes()}
            shown = f"{score:.2f}" if score is not None else "unverified"
            print(f"  {key}: {shown} ({end - start:.1f}s) | {heard[:80]}", flush=True)
    return results


def verify_score(key: str, heard: str) -> float:
    score = match_score(LINES[key], heard)
    if re.search(r"\b(laugh|style|pause|warm|serious)\b", heard, re.I):
        score -= 0.5  # a tag or stage direction was read aloud
    return score


def design(c) -> dict:
    voices = json.loads(VOICES_FILE.read_text(encoding="utf-8")) if VOICES_FILE.exists() else {}
    SAMPLES.mkdir(exist_ok=True)
    for name, prompt in DESIGNS.items():
        if name in voices:
            continue
        created = with_retry(lambda: c.voices.create(store=True, voice={
            "model": TTS_MODEL, "type": "prompted", "display_name": f"TAYF {name}",
            "gender": "male", "language_code": "ar-JO", "prompted": {"input": prompt},
        }))
        voices[name] = created.id
        if getattr(created, "sample_audio", None) and created.sample_audio.data:
            (SAMPLES / f"preview_{name}.wav").write_bytes(base64.b64decode(created.sample_audio.data))
        print(f"designed {name} -> {created.id}")
    VOICES_FILE.write_text(json.dumps(voices, indent=1), encoding="utf-8")
    return voices


def resolve(voice: str) -> str:
    voices = json.loads(VOICES_FILE.read_text(encoding="utf-8")) if VOICES_FILE.exists() else {}
    return voices.get(voice, voice)


def main() -> None:
    args = sys.argv[1:]
    c = client()
    if "--design" in args:
        design(c)
        return
    if "--sample" in args:
        SAMPLES.mkdir(exist_ok=True)
        candidates = list(design(c).items()) + [(v, v) for v in PREBUILT]
        for name, voice in candidates:
            print(f"[{name}]")
            render(c, "brief_l1", voice, SAMPLES / f"sample_{name}.mp3", attempts=1)
        print(f"samples in {SAMPLES}")
        return
    if "--speaker" in args:  # one speaker's cutscene lines, in that speaker's voice
        speaker = args[args.index("--speaker") + 1]
        args = [a for a in args if a not in ("--speaker", speaker)]
        args += [k for k, (who, _t, _s) in DIALOGUE.items() if who == speaker]
        if "--voice" not in args:
            args += ["--voice", GUEST_VOICES.get(speaker, "professor_firm")]
    if "--voice" not in args:
        sys.exit("choose a voice: --voice <design name | prebuilt name | voice_id>")
    voice_name = args[args.index("--voice") + 1]
    voice = resolve(voice_name)
    model = args[args.index("--model") + 1] if "--model" in args else TTS_MODEL
    size = int(args[args.index("--batch") + 1]) if "--batch" in args else 6
    only = [a for a in args if a in LINES]
    verify = "--no-verify" not in args
    report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}

    if "--verify-only" in args:  # transcribe lines generated with --no-verify; regenerate any that fail
        pending = [k for k in LINES if report.get(k, {}).get("verified") is False or report.get(k, {}).get("score") is None]
        print(f"verifying {len(pending)} lines", flush=True)
        try:
            for key in pending:
                heard = transcribe(None, OUT / f"{key}.mp3")
                score = round(verify_score(key, heard), 2)
                print(f"  {key}: {score:.2f} | {heard[:80]}", flush=True)
                report[key].update({"score": score, "heard": heard, "verified": True})
                if score < 0.8:
                    retry = render_batch([key], voice, model)[key]
                    if retry["score"] > score:
                        (OUT / f"{key}.mp3").write_bytes(retry.pop("path"))
                        report[key].update({**retry, "attempt": 2})
                REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        except QuotaExhausted as error:
            REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
            sys.exit(f"STOPPED - free-tier quota used up: {error}")
        print("verification done")
        return

    def fresh(key: str) -> bool:
        done = report.get(key, {})
        good = (done.get("score") or 0) >= 0.8 or (not verify and done.get("verified") is False)
        return (done.get("voice") == voice_name and done.get("model") == model and good
                and done.get("text") == LINES[key] and (OUT / f"{key}.mp3").exists())

    todo = only or [k for k in LINES if not fresh(k)]
    print(f"{len(todo)} lines to generate with {voice_name} on {model}, {size} per request", flush=True)
    max_chars = int(args[args.index("--chars") + 1]) if "--chars" in args else 420  # ~35 s of speech per request
    groups, current = [], []
    for key in todo:
        if current and (len(current) >= size or sum(len(LINES[k]) for k in current) + len(LINES[key]) > max_chars):
            groups.append(current)
            current = []
        current.append(key)
    if current:
        groups.append(current)

    def run_group(group: list[str]) -> dict:
        try:
            return render_batch(group, voice, model, verify)
        except QuotaExhausted:
            raise
        except RuntimeError as error:  # pauses not clean: split the group in half (saves quota vs one-by-one)
            if len(group) == 1:
                raise
            half = len(group) // 2
            print(f"  split failed ({error}); retrying as two smaller requests", flush=True)
            return {**run_group(group[:half]), **run_group(group[half:])}

    print(f"{len(groups)} requests planned", flush=True)
    try:
        for i, group in enumerate(groups, 1):
            print(f"batch {i}: {', '.join(group)}", flush=True)
            results = run_group(group)
            for key, result in results.items():
                if result["score"] is not None and result["score"] < 0.8:  # retake weak lines alone, keep the better take
                    retry = render_batch([key], voice, model)[key]
                    if retry["score"] > result["score"]:
                        result = {**retry, "attempt": 2}
                (OUT / f"{key}.mp3").write_bytes(result.pop("path"))
                report[key] = {"engine": "gemini", "voice": voice_name, "model": model, "text": LINES[key], **result}
            REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    except QuotaExhausted as error:
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        sys.exit(f"STOPPED - free-tier quota used up: {error}")
    weak = {k: v["score"] for k, v in report.items() if k in LINES and v.get("score") is not None and v["score"] < 0.8}
    unverified = [k for k in LINES if report.get(k, {}).get("verified") is False]
    if unverified:
        print(f"{len(unverified)} lines generated without transcription check; run --verify-only when the quota resets")
    print("done. lines below 0.8:", weak or "none")


if __name__ == "__main__":
    main()
