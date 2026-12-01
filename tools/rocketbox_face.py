"""Small, quick face edits on a Rocketbox head texture (the head is unwrapped face-forward, mouth near the centre).

    tone(px, (r, g, b))   multiply the whole head: a darker / warmer complexion
    beard(px, strength)   a short trimmed beard and moustache painted as stubble around the mouth and jaw
    grey_temples(px)      a touch of grey above the ears
`px` is an (H, W, 3) float array in 0..1 with row 0 at the TOP of the image. Used by tools/convert_rocketbox.py.
"""
from __future__ import annotations

import numpy as np


def _grid(px):
    h, w = px.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    return x / w, y / h


def tone(px, rgb):
    px[..., :3] *= np.asarray(rgb, dtype=px.dtype)
    return px


def _soft(d, edge=0.12):
    return np.clip((1 - d) / edge, 0, 1)


def beard(px, strength=0.5, seed=3):
    u, v = _grid(px)
    # jaw and chin: an ellipse under the nose; moustache: a band over the upper lip; lips kept clear
    jaw = _soft(np.hypot((u - 0.5) / 0.2, (v - 0.45) / 0.125), 0.3) * np.clip((v - 0.37) / 0.05, 0, 1)
    stache = _soft(np.hypot((u - 0.5) / 0.085, (v - 0.385) / 0.024), 0.35)
    lips = _soft(np.hypot((u - 0.5) / 0.062, (v - 0.405) / 0.018), 0.3)
    mask = np.clip(np.maximum(jaw, stache) - lips, 0, 1)
    rng = np.random.default_rng(seed)
    hair = rng.random(px.shape[:2])
    stubble = np.clip((hair - 0.35) / 0.65, 0, 1)                   # strands, not a flat shadow
    a = (mask * strength * (0.35 + 0.65 * stubble))[..., None]
    dark = np.array([0.11, 0.08, 0.06], dtype=px.dtype)
    px[..., :3] = px[..., :3] * (1 - a) + dark * a
    return px


def grey_temples(px, strength=0.22):
    u, v = _grid(px)
    m = np.zeros(px.shape[:2])
    for cu in (0.255, 0.745):
        m = np.maximum(m, _soft(np.hypot((u - cu) / 0.07, (v - 0.27) / 0.09), 0.5))
    lum = px[..., :3].mean(axis=2, keepdims=True)
    hairish = (lum < 0.45).astype(px.dtype)
    a = (m[..., None] * hairish * strength)
    px[..., :3] = px[..., :3] * (1 - a) + np.array([0.55, 0.52, 0.5], dtype=px.dtype) * a
    return px


def mustard_blazer(px):
    """Walid (Rocketbox Business_Male_05 body texture): the dark checked blazer turns mustard yellow, the purple
    shirt turns white; the trousers (the two top corners of the layout), tie, shoes and hands stay as they are.
    Light and shade (folds, the checks) are kept from the original's brightness."""
    u, v = _grid(px)
    rgb = px[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=px.dtype)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    trousers = ((u < 0.29) | (u > 0.71)) & (v < 0.43)
    lower = v > 0.83                                     # shoes and hands
    shirt = (b > g + 0.06) & (r > g + 0.03)              # the purple shirt
    # the tie: dark pixels lying between the shirt's edges on the same row (inside the open collar)
    tie = np.zeros_like(shirt)
    centre = np.abs(u - 0.5) < 0.1
    for row in np.flatnonzero((shirt & centre).any(axis=1)):
        cols = np.flatnonzero(shirt[row] & centre[row])
        tie[row, cols.min():cols.max() + 1] = True
    tie &= ~shirt & (lum < 0.16)
    cloth = ~trousers & ~lower & ~shirt & ~tie & (lum < 0.35) & (lum > 0.015)
    ref = np.median(lum[cloth]) if cloth.any() else 0.15
    shade = (0.7 + 0.3 * np.clip(lum / max(ref, 1e-3), 0.2, 2.5))[..., None]   # soft: folds yes, loud checks no
    mustard = np.array([0.6, 0.42, 0.08], dtype=px.dtype)
    rgb[cloth] = np.clip(mustard * shade[cloth], 0, 1)
    s_ref = np.median(lum[shirt]) if shirt.any() else 0.4
    rgb[shirt] = np.clip(np.array([0.93, 0.93, 0.95], dtype=px.dtype) * np.clip(lum[shirt] / s_ref, 0.5, 1.2)[..., None], 0, 1)
    return px


def _strands(shape, seed, density=0.55):
    rng = np.random.default_rng(seed)
    n = rng.random(shape)
    # short strands: a little vertical smear of the noise
    n = (n + np.roll(n, 1, axis=0) + np.roll(n, 2, axis=0)) / 3
    return np.clip((n - (1 - density)) / density, 0, 1)


def moustache(px, colour=(0.52, 0.49, 0.46), strength=1.0, seed=5):
    """A thick moustache over the upper lip, its ends dropping to the corners of the mouth."""
    u, v = _grid(px)
    bar = _soft(np.hypot((u - 0.5) / 0.085, (v - 0.372) / 0.024), 0.4)
    ends = np.zeros_like(u)
    for cu in (0.415, 0.585):
        ends = np.maximum(ends, _soft(np.hypot((u - cu) / 0.013, (v - 0.388) / 0.022), 0.6) * 0.8)
    lips = _soft(np.hypot((u - 0.5) / 0.06, (v - 0.402) / 0.013), 0.4)
    m = np.clip(np.maximum(bar, ends) - lips, 0, 1)
    a = (m * strength * (0.6 + 0.4 * _strands(m.shape, seed, 0.8)))[..., None]
    px[..., :3] = px[..., :3] * (1 - a) + np.asarray(colour, dtype=px.dtype) * a
    return px


def grey_hair(px, colour=(0.44, 0.43, 0.42), strength=0.97, seed=9):
    """Short grey hair over a bald scalp: the top of the head and above the ears, the forehead kept clear."""
    u, v = _grid(px)
    scalp = np.clip((0.215 - v) / 0.025, 0, 1)                                   # the crown and the back
    sides = np.zeros_like(u)
    for cu in (0.2, 0.8):                                                         # around and above the ears
        sides = np.maximum(sides, _soft(np.hypot((u - cu) / 0.13, (v - 0.2) / 0.1), 0.4))
    forehead = _soft(np.hypot((u - 0.5) / 0.19, (v - 0.245) / 0.045), 0.3)  # the brow; the crown above it gets hair
    m = np.clip(np.maximum(scalp, sides) - forehead, 0, 1)
    a = (m * strength * (0.55 + 0.45 * _strands(m.shape, seed, 0.75)))[..., None]
    px[..., :3] = px[..., :3] * (1 - a) + np.asarray(colour, dtype=px.dtype) * a
    return px
