"""Generate the doctor's voice clips from ``game/script.py``.

Uses Microsoft's neural Jordanian male voice (ar-JO-TaimNeural) through the
``edge-tts`` package (needs internet). It is a generic voice — not a clone of
any real person. Output: static/doctor_character/assets/audio/<key>.mp3

    python -m pip install edge-tts
    python tools/generate_voice.py            # only missing clips
    python tools/generate_voice.py --force    # regenerate everything
"""
from __future__ import annotations

import asyncio
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from game.script import LINES  # noqa: E402

OUT_DIR = os.path.join(ROOT, "static", "doctor_character", "assets", "audio")
VOICE = "ar-JO-TaimNeural"
RATE = "-6%"     # a calm professor pace
PITCH = "-6Hz"   # slightly deeper, older timbre


async def synth(key: str, text: str, force: bool) -> str:
    import edge_tts

    path = os.path.join(OUT_DIR, f"{key}.mp3")
    if os.path.exists(path) and not force:
        return f"skip {key}"
    for attempt in range(3):
        try:
            await edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH).save(path)
            return f"ok   {key}"
        except Exception as error:  # network hiccup: retry
            if attempt == 2:
                return f"FAIL {key}: {error}"
            await asyncio.sleep(1.5)
    return f"FAIL {key}"


async def main() -> None:
    force = "--force" in sys.argv
    os.makedirs(OUT_DIR, exist_ok=True)
    semaphore = asyncio.Semaphore(4)

    async def run(key: str, text: str) -> str:
        async with semaphore:
            return await synth(key, text, force)

    results = await asyncio.gather(*(run(k, t) for k, t in LINES.items()))
    print("\n".join(results))
    if any(r.startswith("FAIL") for r in results):
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
