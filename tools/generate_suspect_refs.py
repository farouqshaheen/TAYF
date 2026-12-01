"""Reference sheets for the four suspects, ready to turn into 3D models (Tripo, like the doctor).

Each image is one character, full body, facing the camera in a relaxed A-pose on a plain
background with even light: exactly what an image-to-3D tool needs. The look matches the
doctor's model (semi-realistic 3D game character).

    python tools/generate_suspect_refs.py            # all four (free: FLUX.1-schnell on Hugging Face)
    python tools/generate_suspect_refs.py rami walid # only some
    python tools/generate_suspect_refs.py --seed 7   # another take of the same characters
    python tools/generate_suspect_refs.py --gemini   # Gemini image model instead (needs a billed key)
Images go to assets/characters/refs/<key>.png
"""
from __future__ import annotations

import base64
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from generate_voice_gemini import _walk, post  # noqa: E402  (same key file + REST client as the voice)

OUT = ROOT / "assets" / "characters" / "refs"
MODEL = "gemini-nano-banana-2.1"

STYLE = (
    "Full-body character reference for an image-to-3D model generator. ONE person only, standing straight, "
    "facing the camera, front view, relaxed A-pose with the arms slightly away from the body and the hands open, "
    "feet slightly apart, whole body visible from head to shoes with space around it. Plain flat light-grey "
    "background, soft even studio lighting, no shadows on the floor, no props on the ground, no text, no logo, "
    "no watermark. Realistic 3D-scanned game character, the same look as a photogrammetry scan of a real person: "
    "realistic human face with normal-sized eyes (not cartoon, not Pixar, not anime), realistic adult body "
    "proportions and head size, matte fabric and skin textures, natural muted colours, photographic studio look. "
    "Middle-Eastern (Jordanian) man. Vertical 3:4 framing."
)
# Same family as Dr. Mohammad's model (a realistic scan, rigged by Tripo): every suspect goes through the same
# path (this image -> Tripo image-to-3D -> Auto Rig -> GLB) and then the same Oni-style pose/clip system.

CHARACTERS = {
    "rami": (
        "Rami, a 20-year-old university student, the kind who sits in the back row. Slim build, short neat black "
        "hair with a soft fade on the sides, close-trimmed light stubble, clear well-lit face with a relaxed, slightly "
        "cheeky half smile, looking straight into the camera. Wears a plain dark charcoal crew-neck sweatshirt "
        "(no hood, round collar), big over-ear wireless headphones resting around his neck, slim dark jeans, white "
        "sneakers. Bare empty open hands. Accent colour: violet details on the headphones."
    ),
    "abu_salim": (
        "Abu Salim, a 55-year-old university maintenance technician. Sturdy build with a small belly, short grey "
        "hair, thick grey moustache, warm tired face. Wears a navy-blue technician coverall work uniform with "
        "reflective strips on the legs and chest, a tool belt with a screwdriver and pliers in its pockets, "
        "a small name badge on the chest, heavy black work boots. Accent colour: royal blue."
    ),
    "walid": (
        "Walid, a 32-year-old student-activities officer at the university, organised and energetic. Neat short "
        "black hair, trimmed beard, friendly confident smile. Wears a formal but young look: a well-fitted "
        "mustard-yellow blazer over a white shirt, a university staff lanyard with an ID card around his neck, "
        "dark grey trousers, brown leather shoes. Accent colour: warm yellow."
    ),
    "firas": (
        "Engineer Firas, a 40-year-old construction contractor and site engineer. Strong build, short dark hair "
        "with grey at the temples, short beard, serious focused look. Wears a white hard hat, a high-visibility "
        "orange safety vest over a light-grey work shirt with rolled sleeves, a pencil in the vest pocket, khaki "
        "cargo work trousers, brown steel-toe safety boots. Accent colour: safety orange and grey."
    ),
}


def generate(key: str) -> pathlib.Path:
    """One reference image. Note: Gemini image models need a billed key (free tier = 0 images/day)."""
    result = post({"model": MODEL, "input": f"{STYLE}\n\nCharacter: {CHARACTERS[key]}",
                   "response_format": {"type": "image"}}, timeout=200)
    images = [d for d in _walk(result) if d.get("type") == "image" and d.get("data")]
    if not images:
        raise RuntimeError(f"{key}: no image in the response")
    OUT.mkdir(parents=True, exist_ok=True)
    mime = images[-1].get("mime_type") or "image/png"
    path = OUT / f"{key}.{'png' if 'png' in mime else 'jpg'}"
    path.write_bytes(base64.b64decode(images[-1]["data"]))
    return path


def generate_free(key: str, seed: int = 1) -> pathlib.Path:
    """Free, keyless: Pollinations (FLUX). Only the character description is sent."""
    import urllib.parse
    import urllib.request

    prompt = f"{STYLE} Character: {CHARACTERS[key]}"
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
           + f"?width=768&height=1024&model=flux&nologo=true&enhance=false&seed={seed}")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "tayf-refs"}), timeout=180) as r:
                data = r.read()
            if len(data) > 10_000:
                break
        except OSError as error:
            print(f"    {key}: {error}; retrying", flush=True)
            time.sleep(8 * (attempt + 1))
    else:
        raise RuntimeError(f"{key}: no image from Pollinations")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{key}.jpg"
    path.write_bytes(data)
    return path


def generate_hf(key: str, seed: int = 1) -> pathlib.Path:
    """Free: FLUX.1-schnell on Hugging Face Spaces (gradio_client). Only the description is sent."""
    from gradio_client import Client
    from PIL import Image

    # a free Hugging Face token (more GPU quota) is read from a local file, never committed
    token_file = pathlib.Path.home() / ".cache" / "tayf" / "hf-token.txt"
    token = token_file.read_text(encoding="utf-8").strip() if token_file.exists() else None
    client = Client("black-forest-labs/FLUX.1-schnell", token=token, verbose=False)
    for attempt in range(3):
        try:
            result, _ = client.predict(prompt=f"{STYLE} Character: {CHARACTERS[key]}", seed=seed, randomize_seed=False,
                                       width=768, height=1024, num_inference_steps=4, api_name="/infer")
            break
        except Exception as error:  # queue full / GPU quota: wait and retry
            print(f"    {key}: {str(error)[:120]}; retrying", flush=True)
            time.sleep(30 * (attempt + 1))
    else:
        raise RuntimeError(f"{key}: Hugging Face did not return an image")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{key}.png"
    Image.open(result).convert("RGB").save(path)
    return path


def main() -> None:
    args = sys.argv[1:]
    keys = [a for a in args if a in CHARACTERS] or list(CHARACTERS)
    seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 1
    for key in keys:
        if "--gemini" in args:
            path = generate(key)
        elif "--pollinations" in args:
            path = generate_free(key, seed)
        else:
            path = generate_hf(key, seed)
        print(f"{key}: {path}", flush=True)


if __name__ == "__main__":
    main()
