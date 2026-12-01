"""Download the ready-made characters the suspects are adapted from: Microsoft Rocketbox (MIT licence).

Rocketbox is a library of 115 realistic, rigged avatars (https://github.com/microsoft/Microsoft-Rocketbox).
Each suspect starts from the one closest to his description:

    rami       Adults/Male_Adult_17            young man, beard, hoodie
    abu_salim  Professions/Construction_Male_02 older worker in a blue coverall (hard hat removed)
    walid      Professions/Business_Male_05     man in a blazer (blazer tinted mustard)
    firas      Professions/Construction_Male_07 hard hat and orange safety vest

    python tools/fetch_rocketbox.py            # all four -> assets/characters/rocketbox/<Avatar>/
    python tools/fetch_rocketbox.py rami
The sources are big (uncompressed TGA textures, ~80-95 MB each) and are not committed (.gitignore);
tools/convert_rocketbox.py turns them into the light GLBs the game uses. The four were made with:

    B="blender --background --factory-startup --python tools/convert_rocketbox.py --"
    $B assets/characters/rocketbox/Male_Adult_17        static/doctor_character/assets/characters/rami.glb
    $B assets/characters/rocketbox/Construction_Male_07 static/doctor_character/assets/characters/firas.glb         --head-tone 0.74,0.6,0.5 --beard --grey-temples
    $B assets/characters/rocketbox/Business_Male_05     static/doctor_character/assets/characters/walid.glb         --mustard-blazer
    $B assets/characters/rocketbox/Construction_Male_02 static/doctor_character/assets/characters/abu_salim.glb         --drop-material helmet --head-tone 0.82,0.68,0.58 --grey-hair --moustache
then: python tools/render_character_portraits.py   (pictures, incl. the striped prison-uniform ones for the jail)
"""
from __future__ import annotations

import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "characters" / "rocketbox"
REPO = "microsoft/Microsoft-Rocketbox"
AVATARS = {
    "rami": "Adults/Male_Adult_17",
    "abu_salim": "Professions/Construction_Male_02",
    "walid": "Professions/Business_Male_05",
    "firas": "Professions/Construction_Male_07",
}


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "tayf-assets"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def files(path: str) -> list[dict]:
    listing = json.loads(_get(f"https://api.github.com/repos/{REPO}/contents/Assets/Avatars/{path}"))
    out = []
    for item in listing:
        if item["type"] == "dir":
            out += files(f"{path}/{item['name']}")
        else:
            out.append(item)
    return out


def fetch(key: str) -> pathlib.Path:
    path = AVATARS[key]
    name = path.split("/")[-1]
    dest = OUT / name
    for item in files(path):
        rel = item["path"].split(f"/{name}/", 1)[1]
        target = dest / rel
        if target.exists() and target.stat().st_size == item["size"]:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        # Git LFS files are served by download_url (media), not by the raw blob
        target.write_bytes(_get(item["download_url"]))
        print(f"  {key}: {rel} ({item['size'] / 1e6:.1f} MB)", flush=True)
    return dest


def main() -> None:
    keys = [a for a in sys.argv[1:] if a in AVATARS] or list(AVATARS)
    for key in keys:
        print(f"{key}: {fetch(key)}", flush=True)


if __name__ == "__main__":
    main()
