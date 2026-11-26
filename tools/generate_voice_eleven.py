"""Dr. Mohammad Rasmi's voice — ElevenLabs eleven_v4 (Arabic), same pipeline as the ONYX Oni reels.

For every line in ``game/script.py``:
  1. speak it with eleven_v4 + an emotion tag and pronunciation hints (diacritics) from ``SPOKEN``
  2. clean it with ffmpeg (trim silence, warm EQ, loudness -16 LUFS) — no robot FX, he is a person
  3. transcribe it back with Scribe STT and compare to the script; retake (up to 4x) if words were
     mispronounced or a tag was read aloud.

The key is read from ELEVENLABS_API_KEY or ~/.cache/khaam-motion/elevenlabs-key.txt (never printed).

    python tools/generate_voice_eleven.py --sample            # one line in several candidate voices
    python tools/generate_voice_eleven.py                     # all missing lines with DOCTOR_VOICE
    python tools/generate_voice_eleven.py --force brief_001   # regenerate specific keys
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from game.script import LINES  # noqa: E402

OUT = ROOT / "static" / "doctor_character" / "assets" / "audio"
REPORT = ROOT / "tools" / "voice_report.json"
SAMPLES = ROOT / "tools" / "voice_samples"

# ElevenLabs built-in voices (ids are public). Mature male candidates for the professor.
CANDIDATES = {
    "brian": ("nPczCjzI2devNBz1zQrb", "عميق، رجل بمنتصف العمر"),
    "george": ("JBFqnCBsd6RMkjVDRZzb", "دافئ، راوي ناضج"),
    "daniel": ("onwK4e9ZLuTAKqWW03F9", "رسمي وواثق، صوت مذيع"),
    "bill": ("pqHfZKP75CyOSs3tqxCw", "أكبر سناً، حكيم وهادئ"),
}
DOCTOR_VOICE = os.environ.get("TAYF_VOICE", "brian")
MODEL = "eleven_v4"
SETTINGS = {"stability": 0.5, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True}

# Warm, clear, broadcast-style clean-up for a human voice.
CLEAN = (
    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
    "highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=1.5,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,"
    "loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.15"
)

# Emotion tag per line family + pronunciation hints (tashkeel) for dialect words TTS tends to misread.
TAGS = {
    "game_welcome": "[warm]", "brief": "[serious]", "clue": "[calm]", "hint": "[playful]",
    "wrong": "[disappointed]", "reveal": "[excited]", "game_over": "[sympathetic]",
    "campaign_won": "[proud]", "lab_welcome": "[warm]", "lab_verdict": "[confident]",
}
HINTS = {
    "مخرّب علي": "مْخَرِّب عَلَيّ", "يخرّب": "يْخَرِّب", "بنص": "بِنُصّ", "شغّال": "شَغّال",
    "بدي إياك": "بِدّي إيّاك", "بدي": "بِدّي", "حداشر": "حْدَعْشَر", "برصد": "بَرْصُد",
    "بلّش": "بَلَّش", "شوي شوي": "شْوَيّ شْوَيّ", "بيكذب": "بِيِكْذِب", "يزعّق": "يْزَعِّق",
    "مسكته لهالحيوان": "مَسَكْتُه لَهالحَيَوان", "ضل": "ضَلّ", "ضلّت": "ضَلَّت",
    "بيخلّي": "بِيْخَلّي", "حوالين": "حَوالين", "شايفينه": "شايْفينُه", "خلّينا": "خَلّينا",
    "بيظهر": "بِيِظْهَر", "اللي": "إِلّي", "هالمرة": "هَالْمَرّة", "يتسكّر": "يِتْسَكَّر",
    "تسكّر": "تْسَكَّر", "اصطفّت": "اصْطَفَّت", "سكّرت": "سَكَّرَت", "بتغيّر": "بِتْغَيِّر",
    "حلّيت": "حَلّيت", "رح": "رَح",
}

GENERIC_KEYS = {"لا", "يا", "و", "في", "من", "على", "هو", "هي", "اللي", "إلي", "الـ"}


def api_key() -> str:
    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not key:
        path = pathlib.Path.home() / ".cache" / "khaam-motion" / "elevenlabs-key.txt"
        raw = path.read_text(encoding="utf-8-sig", errors="ignore")
        match = re.search(r"(sk_[A-Za-z0-9]{20,}|[A-Za-z0-9]{32,})", raw)
        key = match.group(1) if match else ""
    if not key:
        sys.exit("No ElevenLabs key: set ELEVENLABS_API_KEY")
    return key


def spoken_text(key: str) -> str:
    family = next((f for f in TAGS if key == f or key.startswith(f + "_")), "")
    text = LINES[key]
    for plain, marked in sorted(HINTS.items(), key=lambda kv: -len(kv[0])):
        text = text.replace(plain, marked)
    text = text.replace("SNR", "إس إن آر").replace("RSSI", "آر إس إس آي").replace("QPSK", "كيو بي إس كيه")
    if key.startswith("reveal_"):
        text = text.replace("وأخيراً", "[laughs] وأخيراً")
    return f"{TAGS.get(family, '[calm]')} {text}"


def tts(text: str, voice_id: str, key: str) -> bytes:
    body = json.dumps({"text": text, "model_id": MODEL, "language_code": "ar", "voice_settings": SETTINGS}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128", data=body,
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    try:
        return urllib.request.urlopen(req, timeout=120).read()
    except urllib.error.HTTPError as error:
        sys.exit(f"TTS failed ({error.code}): {error.read().decode(errors='replace')[:300]}")


def stt(path: pathlib.Path, key: str) -> str:
    boundary = uuid.uuid4().hex
    fields = [("model_id", "scribe_v1"), ("language_code", "ara")]
    body = b"".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields)
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\n'
             f"Content-Type: audio/mpeg\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body,
                                 headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=180)).get("text", "")
    except urllib.error.HTTPError as error:
        return f"ERR {error.code}"


def normalize(text: str) -> list[str]:
    text = re.sub(r"\[[^\]]*\]", " ", text)
    text = re.sub(r"[ً-ْـ]", "", text)          # diacritics + tatweel
    text = re.sub(r"[إأآا]", "ا", text).replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    text = re.sub(r"[^\w\s]", " ", text)
    return [w for w in text.split() if len(w) > 1 and w not in GENERIC_KEYS]


def match_score(expected: str, heard: str) -> float:
    """Share of the script's meaningful words heard (prefix match tolerates clitics like و/ب/ال)."""
    want = normalize(expected)
    got = normalize(heard)
    if not want:
        return 1.0

    def found(word: str) -> bool:
        stem = word[-4:] if len(word) > 4 else word
        return any(stem in g or g in word for g in got if len(g) > 1)

    return sum(found(w) for w in want) / len(want)


def render(key: str, voice: str, api: str, out: pathlib.Path, attempts: int = 4) -> dict:
    voice_id = CANDIDATES[voice][0]
    best = None
    for attempt in range(1, attempts + 1):
        with tempfile.TemporaryDirectory() as tmp:
            raw = pathlib.Path(tmp) / "raw.mp3"
            raw.write_bytes(tts(spoken_text(key), voice_id, api))
            clean = pathlib.Path(tmp) / "clean.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", CLEAN, "-ar", "44100", "-ac", "1",
                            "-c:a", "libmp3lame", "-b:a", "128k", str(clean)], check=True)
            heard = stt(clean, api)
            score = match_score(LINES[key], heard)
            tag_leak = bool(re.search(r"\b(warm|serious|calm|playful|excited|laughs|proud|confident)\b", heard, re.I))
            if tag_leak:
                score -= 0.5
            if best is None or score > best["score"]:
                best = {"score": round(score, 2), "heard": heard, "attempt": attempt}
                out.write_bytes(clean.read_bytes())
        print(f"  {key} try {attempt}: {score:.2f} | {heard[:80]}", flush=True)
        if score >= 0.8:
            break
    return best


def main() -> None:
    api = api_key()
    args = sys.argv[1:]
    if "--sample" in args:
        SAMPLES.mkdir(exist_ok=True)
        for voice in CANDIDATES:
            print(f"[{voice}] {CANDIDATES[voice][1]}")
            render("game_welcome", voice, api, SAMPLES / f"sample_{voice}.mp3", attempts=2)
        print(f"samples in {SAMPLES}")
        return
    force = "--force" in args
    only = [a for a in args if not a.startswith("--")]
    report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
    OUT.mkdir(parents=True, exist_ok=True)
    for key in LINES:
        if only and key not in only:
            continue
        path = OUT / f"{key}.mp3"
        if report.get(key, {}).get("voice") == DOCTOR_VOICE and path.exists() and not force and not only:
            continue
        print(f"{key} ({DOCTOR_VOICE})", flush=True)
        result = render(key, DOCTOR_VOICE, api, path)
        report[key] = {"voice": DOCTOR_VOICE, **result}
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    weak = {k: v["score"] for k, v in report.items() if v["score"] < 0.8}
    print("done. lines below 0.8:", weak or "none")


if __name__ == "__main__":
    main()
