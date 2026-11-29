"""Re-dress the TAYF doctor model in a tailored suit without touching his face.

The original Tripo model ships one texture atlas that is cut into hundreds of
islands, so a 2D recolour is impossible. Instead every texel is mapped back to
its 3D bind-pose position, normal and bone weights; the suit, shirt, tie, cuffs
and hair are then painted from those 3D coordinates.

Run from the repository root:
    python tools/build_doctor_suit.py
"""
from __future__ import annotations

import io
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_utils import Glb, rasterize_attributes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "assets", "doctor_character", "doctor_mohammad_web_character_package", "public", "assets", "doctor_mohammad_web_character_idle.glb")
TARGET = os.path.join(ROOT, "static", "doctor_character", "assets", "doctor_mohammad_suit.glb")
SIZE = 2048

# Palette (linear-ish sRGB 0..255)
SUIT = np.array([40, 46, 58], np.float32)          # charcoal navy
SUIT_LAPEL = np.array([30, 35, 45], np.float32)
SHIRT = np.array([232, 236, 240], np.float32)       # crisp white shirt
TIE = np.array([108, 28, 40], np.float32)            # deep burgundy
TIE_STRIPE = np.array([150, 120, 70], np.float32)    # muted gold stripe
POCKET = np.array([238, 240, 244], np.float32)
BUTTON = np.array([18, 20, 24], np.float32)
PANTS = np.array([38, 43, 54], np.float32)


def smoothstep(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def fabric_noise(shape: tuple[int, int], seed: int = 7) -> np.ndarray:
    """Fine woven noise so flat colours do not look like plastic."""
    rng = np.random.default_rng(seed)
    fine = rng.normal(0, 1, shape).astype(np.float32)
    coarse = np.asarray(Image.fromarray(((fine * 40) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32)
    coarse = (coarse - coarse.mean()) / (coarse.std() + 1e-6)
    return 0.55 * fine + 0.45 * coarse


def main() -> None:
    glb = Glb.load(SOURCE)
    prim = glb.gltf["meshes"][0]["primitives"][0]
    attrs = prim["attributes"]
    pos = glb.accessor(attrs["POSITION"]).astype(np.float32)
    nrm = glb.accessor(attrs["NORMAL"]).astype(np.float32)
    uv = glb.accessor(attrs["TEXCOORD_0"]).astype(np.float32)
    joints = glb.accessor(attrs["JOINTS_0"])
    weights = glb.accessor(attrs["WEIGHTS_0"]).astype(np.float32)
    faces = glb.accessor(prim["indices"]).reshape(-1, 3)
    joint_names = [glb.gltf["nodes"][j]["name"].split(":")[-1] for j in glb.gltf["skins"][0]["joints"]]

    bone = np.zeros((len(pos), len(joint_names)), np.float32)
    for k in range(4):
        bone[np.arange(len(pos)), joints[:, k]] += weights[:, k]

    def group(*names: str) -> np.ndarray:
        return bone[:, [joint_names.index(n) for n in names]].sum(1, keepdims=True)

    per_vertex = np.concatenate([
        pos, nrm,
        group("Head"), group("LeftHand", "RightHand"),
        group("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"),
    ], axis=1)
    values, covered = rasterize_attributes(uv, faces, per_vertex, SIZE)

    color = np.asarray(glb.image(1), np.float32)
    orm = np.asarray(glb.image(2), np.float32)
    normal_map = np.asarray(glb.image(0), np.float32)

    x, y, z = values[..., 0], values[..., 1], values[..., 2]
    nx = values[..., 3]
    head_w, hand_w, foot_w = values[..., 6], values[..., 7], values[..., 8]
    az = np.abs(z)
    noise = fabric_noise((SIZE, SIZE))

    # ---------- body regions ----------
    is_head = covered & (head_w > 0.5) & (y > 0.83)
    is_hand = covered & ((hand_w > 0.45) | ((az > 0.316) & (y > 0.68)))
    is_arm = covered & ~is_hand & (y > 0.66) & (az > 0.118)
    torso = covered & ~is_head & ~is_hand & (y > 0.452) & (y < 0.845) & ~is_arm
    legs = covered & ~is_head & ~is_hand & (y <= 0.452) & (y > 0.045) & (foot_w < 0.5)

    # Front-of-torso shirt "V" and lapels
    front = nx > 0.15
    # A tailored V: narrow at the button, opening to the collar — not a white slab across the chest
    v_bottom, v_top = 0.6, 0.805
    v_t = np.clip((y - v_bottom) / (v_top - v_bottom), 0, 1)
    v_half = 0.005 + 0.034 * v_t ** 0.85
    in_v = torso & front & (y > v_bottom) & (az < v_half) & (x > 0.0)
    # Peaked lapels: widest just below the collar, a notch where they meet it
    lapel_w = 0.012 + 0.026 * np.clip(v_t * 1.25, 0, 1) - 0.016 * smoothstep(0.88, 1.0, v_t)
    in_lapel = torso & front & (y > v_bottom - 0.01) & (az >= v_half) & (az < v_half + lapel_w) & (x > 0.0)
    neck_r = np.sqrt((x - 0.004) ** 2 + (z + 0.01) ** 2)
    # Narrow shirt collar band hugging the neck (the jacket covers the shoulders).
    collar_ring = torso & (y > 0.808) & (neck_r < 0.046) & ~in_v
    neck_shirt = covered & ~is_head & (y >= 0.812) & (y < 0.826) & (neck_r < 0.05) & ~is_arm & ~is_hand
    # Bare neck between the collar and the jaw (the source mesh had a navy collar here).
    neck_skin = covered & ~is_head & (y >= 0.826) & (neck_r < 0.075) & ~is_arm & ~is_hand

    # Tie inside the V
    tie_top, tie_bottom = 0.805, v_bottom - 0.005
    tie_t = np.clip((tie_top - y) / (tie_top - tie_bottom), 0, 1)
    tie_half = np.where(y > 0.785, 0.0085, 0.0075 + 0.0075 * tie_t)
    in_tie = (in_v | (neck_shirt & front & (x > 0.04))) & (az < tie_half) & (y < tie_top) & (y > tie_bottom)

    # Sleeve cuffs (shirt peeking out at the wrist)
    cuff = covered & ~is_hand & (y > 0.68) & (az > 0.296) & (az <= 0.318)

    out = color.copy()
    new_orm = orm.copy()
    flat_normal = np.array([128, 128, 255], np.float32)

    def paint(mask: np.ndarray, rgb: np.ndarray, grain: float, rough: float, normal_keep: float) -> None:
        if not mask.any():
            return
        shade = 1.0 + grain * noise[mask][:, None]
        out[mask] = np.clip(rgb * shade, 0, 255)
        new_orm[mask, 0] = 232 + 10 * noise[mask]  # baked occlusion of the old uniform (badge, sleeve hems) wiped
        new_orm[mask, 1] = rough * 255
        new_orm[mask, 2] = 0
        normal_map[mask] = flat_normal + (normal_map[mask] - flat_normal) * normal_keep

    jacket = (torso | is_arm) & ~in_v & ~in_lapel
    paint(jacket, SUIT, 0.05, 0.78, 0.1)
    paint(in_lapel, SUIT_LAPEL, 0.025, 0.5, 0.05)
    paint(legs, PANTS, 0.05, 0.8, 0.5)
    paint((in_v | neck_shirt | collar_ring) & ~in_tie, SHIRT, 0.015, 0.6, 0.25)
    paint(cuff, SUIT, 0.05, 0.78, 0.1)  # the viewer adds its own clean shirt cuff at the new wrist

    # Tie with a subtle diagonal stripe pattern
    if in_tie.any():
        diag = np.sin((y[in_tie] * 1.0 + z[in_tie] * 1.0) * 2 * np.pi / 0.018)
        stripe = smoothstep(0.82, 0.95, diag)[:, None]
        tie_rgb = TIE * (1 - stripe) + TIE_STRIPE * stripe
        out[in_tie] = np.clip(tie_rgb * (1 + 0.02 * noise[in_tie][:, None]), 0, 255)
        new_orm[in_tie, 1] = 0.42 * 255
        new_orm[in_tie, 2] = 0
        normal_map[in_tie] = flat_normal

    # Lapel edge stitch line + jacket front closure line below the V
    edge = in_lapel & (np.abs(az - v_half) < 0.0018)
    out[edge] = out[edge] * 0.6
    closure = torso & front & (y < v_bottom) & (y > 0.46) & (np.abs(z - 0.004) < 0.0016)
    out[closure] = SUIT * 0.55

    # Leftover whites of the old sash (shoulder tops, beside the neck) become jacket cloth
    stray = covered & ~is_head & ~is_hand & (y > 0.45) & (color.mean(2) > 150) & ~(in_v | in_tie | neck_shirt | collar_ring | cuff | neck_skin)
    paint(stray, SUIT, 0.05, 0.78, 0.1)

    # Tailoring shade: the lapel's roll line catches a little light, the sides fall into shadow
    roll = in_lapel & (np.abs(az - v_half - lapel_w * 0.5) < lapel_w * 0.5)
    out[roll] = np.clip(out[roll] * (1.0 + 0.10 * (1 - np.abs(az[roll] - v_half[roll] - lapel_w[roll] * 0.5) / (lapel_w[roll] * 0.5 + 1e-6)))[:, None], 0, 255)
    # sides fall gently into shadow: a smooth ramp on the surface normal, never a hard line
    shade = 0.9 + 0.1 * smoothstep(-0.25, 0.45, nx[jacket])
    out[jacket] = out[jacket] * shade[:, None]

    # Buttons
    for by in (0.565, 0.515):
        dist = np.sqrt((y - by) ** 2 + (z + 0.006) ** 2)
        btn = torso & front & (dist < 0.0075)
        out[btn] = BUTTON + 25 * smoothstep(0.0075, 0.0, dist[btn])[:, None]
        new_orm[btn, 1] = 0.3 * 255

    # Hip pocket flaps (both sides) and a breast pocket with a white pocket square
    for side in (-1, 1):
        flap = torso & front & (y > 0.49) & (y < 0.502) & (side * z > 0.035) & (side * z < 0.095)
        out[flap] = SUIT * 0.72
    breast = torso & front & (y > 0.69) & (y < 0.698) & (z < -0.042) & (z > -0.088)
    out[breast] = SUIT * 0.7
    square_peak = 0.708 + 0.004 * np.clip(1 - np.abs(z + 0.058) / 0.012, 0, 1)  # neat fold, one soft point
    square = torso & front & (y >= 0.698) & (y < square_peak) & (z < -0.048) & (z > -0.082)
    out[square] = POCKET
    new_orm[square, 1] = 0.55 * 255

    # ---------- hair: salt & pepper like the reference photo ----------
    lum = color.mean(2)
    face_front = (x > 0.055) & (y < 0.975)
    hair = is_head & (lum < 95) & ~face_front & ((y > 0.9) | ((x < 0.02) & (y > 0.84)))
    if hair.any():
        streak = np.asarray(Image.fromarray(((noise * 45) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(1)), np.float32)
        strand = np.clip((streak[hair] - 128) / 70 + 0.5, 0, 1)
        grey = 48 + 105 * strand + 0.55 * lum[hair]
        silver = np.stack([grey * 0.98, grey, grey * 1.03], 1)
        out[hair] = np.clip(0.25 * color[hair] + 0.75 * silver, 0, 255)

    # ---------- clear glasses: no mirror shine so the eyes read through ----------
    new_orm[is_head, 2] = 0
    new_orm[is_head, 1] = np.maximum(new_orm[is_head, 1], 0.5 * 255)

    # ---------- skin: calm the orange cast toward a natural olive tone ----------
    skin_zone = (is_head | is_hand) & ~hair
    r, g, b = color[..., 0], color[..., 1], color[..., 2]
    skin = skin_zone & (r > g) & (g > b) & (r > 120) & ((r - b) > 45)
    if skin.any():
        px = out[skin]
        grey = px.mean(1, keepdims=True)
        px = grey + (px - grey) * 0.72
        px = px * np.array([1.0, 0.985, 0.97]) + np.array([6, 4, 6])
        out[skin] = np.clip(px, 0, 255)
        # Paint the bare neck with the average corrected skin tone, slightly shaded.
        tone = np.median(out[skin], axis=0)
        shade = (0.86 + 0.08 * np.clip((y[neck_skin] - 0.826) / 0.02, 0, 1))[:, None]
        out[neck_skin] = np.clip(tone * shade * (1 + 0.02 * noise[neck_skin][:, None]), 0, 255)
        new_orm[neck_skin, 1] = 0.6 * 255
        new_orm[neck_skin, 2] = 0

    # Fill the gutter between UV islands with the nearest painted texel so
    # mip-mapping never bleeds the old green/red vest colours along seams.
    from scipy.ndimage import distance_transform_edt
    _, (iy, ix) = distance_transform_edt(~covered, return_indices=True)
    gutter = ~covered
    out[gutter] = out[iy[gutter], ix[gutter]]
    new_orm[gutter] = new_orm[iy[gutter], ix[gutter]]
    normal_map[gutter] = normal_map[iy[gutter], ix[gutter]]

    result = Image.fromarray(out.astype(np.uint8))
    color_bytes = io.BytesIO(); result.save(color_bytes, "JPEG", quality=92, subsampling=0)
    orm_bytes = io.BytesIO(); Image.fromarray(new_orm.astype(np.uint8)).save(orm_bytes, "JPEG", quality=90)
    normal_bytes = io.BytesIO(); Image.fromarray(normal_map.clip(0, 255).astype(np.uint8)).save(normal_bytes, "JPEG", quality=90, subsampling=0)

    data = glb.replace_images({0: normal_bytes.getvalue(), 1: color_bytes.getvalue(), 2: orm_bytes.getvalue()})
    with open(TARGET, "wb") as handle:
        handle.write(data)
    preview_dir = os.environ.get("TAYF_PREVIEW_DIR")
    if preview_dir:
        result.save(os.path.join(preview_dir, "suit_color.png"))
    print(f"wrote {TARGET} ({len(data):,} bytes)")


if __name__ == "__main__":
    main()
