"""Turn a suspect's reference image into a 3D model, the same way Dr. Mohammad was made.

The doctor came from an image-to-3D generator (Tripo 2.0): one textured mesh (~7k vertices, PBR textures),
height normalised to 1.0, facing +X, with a 23-bone Mixamo skeleton. This tool follows that recipe with free
tools so the suspects look and move like him:

  1. generate  refs/<key>.png -> Hunyuan3D-2.1 (Hugging Face Space, free with an HF token) -> raw textured GLB
  2. rig       Blender (headless): normalise like the doctor, place the same 23 Mixamo bones, automatic weights
               -> assets/characters/models/<key>.glb  (then the viewer uses the doctor's Oni-style pose system)

    python tools/build_suspect_3d.py rami            # both stages
    python tools/build_suspect_3d.py rami --generate # only the 3D generation
    python tools/build_suspect_3d.py rami --rig      # only the rig (from the raw GLB)
The HF token is read from ~/.cache/tayf/hf-token.txt (never committed).
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
REFS = ROOT / "assets" / "characters" / "refs"
RAW = ROOT / "assets" / "characters" / "raw"
MODELS = ROOT / "assets" / "characters" / "models"
KEYS = ("rami", "abu_salim", "walid", "firas")
TARGET_FACES = 16000  # the doctor is ~7.2k vertices / ~14k faces


def _token() -> str | None:
    path = pathlib.Path.home() / ".cache" / "tayf" / "hf-token.txt"
    return path.read_text(encoding="utf-8").strip() if path.exists() else None


def generate_trellis(key: str, seed: int = 1) -> pathlib.Path:
    """Image -> textured GLB with TRELLIS (Microsoft). Asks for less GPU time than Hunyuan3D-2.1."""
    from gradio_client import Client, handle_file

    client = Client("trellis-community/TRELLIS", token=_token(), verbose=False)
    for attempt in range(3):
        try:
            client.predict(api_name="/start_session")
            _video, _model, glb = client.predict(
                image=handle_file(str(REFS / f"{key}.png")), multiimages=[], seed=seed,
                ss_guidance_strength=7.5, ss_sampling_steps=12, slat_guidance_strength=3.0, slat_sampling_steps=12,
                multiimage_algo="stochastic", mesh_simplify=0.95, texture_size=1024,
                api_name="/generate_and_extract_glb")
            break
        except Exception as error:
            print(f"    {key}: {str(error)[:200]}; retrying", flush=True)
            time.sleep(30 * (attempt + 1))
    else:
        raise RuntimeError(f"{key}: TRELLIS did not return a model")
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"{key}.glb"
    shutil.copyfile(glb, out)
    return out


def generate(key: str, seed: int = 1234) -> pathlib.Path:
    """Image -> textured GLB with Hunyuan3D-2.1 (shape + PBR texture), reduced to the doctor's mesh size."""
    from gradio_client import Client, handle_file

    client = Client("tencent/Hunyuan3D-2.1", token=_token(), verbose=False)
    image = handle_file(str(REFS / f"{key}.png"))
    for attempt in range(3):
        try:
            shape, textured, _html, stats, _seed = client.predict(
                image=image, mv_image_front=None, mv_image_back=None, mv_image_left=None, mv_image_right=None,
                steps=30, guidance_scale=5.0, seed=seed, octree_resolution=256, check_box_rembg=True,
                num_chunks=8000, randomize_seed=False, api_name="/generation_all")
            break
        except Exception as error:  # queue full / GPU busy: wait and retry
            print(f"    {key}: {str(error)[:160]}; retrying", flush=True)
            time.sleep(30 * (attempt + 1))
    else:
        raise RuntimeError(f"{key}: Hunyuan3D did not return a model")
    print(f"    {key}: generated {stats}", flush=True)
    _html, glb = client.predict(file_out=shape, file_out2=textured, file_type="glb", reduce_face=True,
                                export_texture=True, target_face_num=TARGET_FACES, api_name="/on_export_click")
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"{key}.glb"
    shutil.copyfile(glb, out)
    return out


def find_blender() -> str:
    found = shutil.which("blender")
    if found:
        return found
    for base in (pathlib.Path("C:/Program Files/Blender Foundation"),):
        hits = sorted(base.glob("Blender*/blender.exe"))
        if hits:
            return str(hits[-1])
    raise FileNotFoundError("Blender not found (winget install BlenderFoundation.Blender)")


def rig(key: str) -> pathlib.Path:
    MODELS.mkdir(parents=True, exist_ok=True)
    out = MODELS / f"{key}.glb"
    subprocess.run([find_blender(), "--background", "--factory-startup", "--python",
                    str(ROOT / "tools" / "blender_rig_suspect.py"), "--", str(RAW / f"{key}.glb"), str(out)],
                   check=True)
    return out


def main() -> None:
    args = sys.argv[1:]
    keys = [a for a in args if a in KEYS] or list(KEYS)
    only_gen, only_rig = "--generate" in args, "--rig" in args
    for key in keys:
        if not only_rig:
            raw = generate(key) if "--hunyuan" in args else generate_trellis(key)
            print(f"{key}: raw model {raw}", flush=True)
        if not only_gen:
            print(f"{key}: rigged model {rig(key)}", flush=True)


if __name__ == "__main__":
    main()
