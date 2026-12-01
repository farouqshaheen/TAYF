"""Sharpen a generated character's face and front with its own reference picture.

Image-to-3D generators bake a soft, low-resolution texture, so the face loses its features. The model was made
FROM the reference image, in the same pose and facing the same way, so that picture can be projected straight
back onto the front of the model: every texel of a front-facing triangle looks up the reference pixel in front
of it. The face takes the picture fully; the rest of the front blends in by how squarely it faces the camera.

    python tools/project_reference.py rami      # assets/characters/models/rami.glb, in place (texture -> 2048)
Runs after tools/build_suspect_3d.py (the rigged GLB: glTF axes, height 1.0, facing +X).
"""
from __future__ import annotations

import io
import json
import pathlib
import struct
import sys

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as R

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX = 2048


# ---------------- minimal GLB read / write ----------------
def read_glb(path):
    b = path.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    m = struct.unpack("<I", b[20 + n:24 + n])[0]
    return j, bytearray(b[28 + n:28 + n + m])


def write_glb(path, j, views):
    """Rebuild the binary chunk from a list of bufferView payloads (in bufferView order)."""
    blob = bytearray()
    for k, data in enumerate(views):
        while len(blob) % 4:
            blob.append(0)
        j["bufferViews"][k]["byteOffset"] = len(blob)
        j["bufferViews"][k]["byteLength"] = len(data)
        blob += data
    while len(blob) % 4:
        blob.append(0)
    j["buffers"][0]["byteLength"] = len(blob)
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
    path.write_bytes(out)


def accessor(j, binary, idx):
    a = j["accessors"][idx]
    bv = j["bufferViews"][a["bufferView"]]
    comps = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    dtype = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    arr = np.frombuffer(binary, dtype=dtype, count=a["count"] * comps, offset=off)
    return arr.reshape(a["count"], comps) if comps > 1 else arr


def node_world(j, target):
    par = {c: i for i, nd in enumerate(j["nodes"]) for c in nd.get("children", [])}

    def local(nd):
        if "matrix" in nd:
            return np.array(nd["matrix"]).reshape(4, 4).T
        M = np.eye(4)
        M[:3, :3] = R.from_quat(nd.get("rotation", [0, 0, 0, 1])).as_matrix() * np.array(nd.get("scale", [1, 1, 1]))
        M[:3, 3] = nd.get("translation", [0, 0, 0])
        return M

    M, i = local(j["nodes"][target]), target
    while i in par:
        i = par[i]
        M = local(j["nodes"][i]) @ M
    return M


# ---------------- the reference picture ----------------
def figure_mask(img):
    """The character in the reference: everything that differs from the plain studio background of its row."""
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    bg = (a[:, :6].mean(axis=1, keepdims=True) + a[:, -6:].mean(axis=1, keepdims=True)) / 2
    mask = np.abs(a - bg).sum(axis=2) > 36
    # pull the edge in a few pixels: the anti-aliased rim of the figure is half background
    from scipy.ndimage import binary_erosion
    mask = binary_erosion(mask, iterations=4)
    # the soft floor shadow at the bottom is not the figure
    rows = mask.sum(axis=1)
    return mask, rows


def main(key: str) -> None:
    glb = ROOT / "assets" / "characters" / "models" / f"{key}.glb"
    ref = Image.open(ROOT / "assets" / "characters" / "refs" / f"{key}.png").convert("RGB")
    j, binary = read_glb(glb)
    prim = j["meshes"][0]["primitives"][0]
    mesh_node = next(i for i, nd in enumerate(j["nodes"]) if "mesh" in nd)
    W = node_world(j, mesh_node)
    P = accessor(j, binary, prim["attributes"]["POSITION"]).astype(np.float64)
    P = (np.c_[P, np.ones(len(P))] @ W.T)[:, :3]
    UV = accessor(j, binary, prim["attributes"]["TEXCOORD_0"]).astype(np.float64)
    I = accessor(j, binary, prim["indices"]).astype(np.int64).reshape(-1, 3)
    tex_idx = j["materials"][prim["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    img_idx = j["textures"][tex_idx]["source"]
    view_idx = j["images"][img_idx]["bufferView"]
    bv = j["bufferViews"][view_idx]
    tex = Image.open(io.BytesIO(bytes(binary[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]))).convert("RGB")
    tex = tex.resize((TEX, TEX), Image.LANCZOS)
    T = np.asarray(tex).astype(np.float32)

    # screen coordinates of the model seen from the front (+X): right = -Z (his left), up = +Y
    su, sv = -P[:, 2], P[:, 1]
    H = sv.max() - sv.min()
    head = sv > sv.max() - 0.13 * H
    mask, rows = figure_mask(ref)
    ys, xs = np.nonzero(mask)
    top = ys.min()
    bottom = np.nonzero(rows > rows.max() * 0.04)[0].max()
    scale = (bottom - top) / H                                    # pixels per model unit
    head_rows = (ys < top + 0.13 * (bottom - top))
    cx_img = xs[head_rows].mean()
    cx_mod = su[head].mean()
    to_px = lambda u, v: (cx_img + (u - cx_mod) * scale, top + (sv.max() - v) * scale)  # noqa: E731
    print(f"{key}: figure {bottom - top}px tall, {scale:.0f} px/unit")


    # triangle normals (front = +X), and how much of the picture each triangle should take
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    facing = np.clip((n[:, 0] - 0.25) / 0.5, 0, 1)
    cy = (a[:, 1] + b[:, 1] + c[:, 1]) / 3
    cz = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
    face_zone = cy > sv.max() - 0.15 * H                               # head and neck: take the picture fully
    # chest and belly front, fading out softly toward the hips and the sides (arms and legs stay as made)
    body = np.clip((cy - (sv.min() + 0.50 * H)) / (0.10 * H), 0, 1) * np.clip((0.13 * H - np.abs(cz)) / (0.05 * H), 0, 1)
    strength = np.where(face_zone, facing, 0.7 * facing * body)
    # skip triangles hidden behind others from the front (e.g. the far side of an arm)
    ref_a = np.asarray(ref).astype(np.float32)
    out = T.copy()
    wsum = np.zeros(T.shape[:2], np.float32)
    acc = np.zeros_like(T)
    for t in np.nonzero(strength > 0.02)[0]:
        ia, ib, ic = I[t]
        uv = UV[[ia, ib, ic]] * [TEX, TEX]
        x0, y0 = np.floor(uv.min(0)).astype(int)
        x1, y1 = np.ceil(uv.max(0)).astype(int)
        if x1 - x0 > 400 or y1 - y0 > 400:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (uv[1, 1] - uv[2, 1]) * (uv[0, 0] - uv[2, 0]) + (uv[2, 0] - uv[1, 0]) * (uv[0, 1] - uv[2, 1])
        if abs(d) < 1e-9:
            continue
        l1 = ((uv[1, 1] - uv[2, 1]) * (gx - uv[2, 0]) + (uv[2, 0] - uv[1, 0]) * (gy - uv[2, 1])) / d
        l2 = ((uv[2, 1] - uv[0, 1]) * (gx - uv[2, 0]) + (uv[0, 0] - uv[2, 0]) * (gy - uv[2, 1])) / d
        l3 = 1 - l1 - l2
        inside = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not inside.any():
            continue
        pu = l1 * su[ia] + l2 * su[ib] + l3 * su[ic]
        pv = l1 * sv[ia] + l2 * sv[ib] + l3 * sv[ic]
        px, py = to_px(pu, pv)
        px = np.clip(px, 0, ref.width - 1).astype(int)
        py = np.clip(py, 0, ref.height - 1).astype(int)
        ok = inside & mask[py, px]
        tx = np.clip(gx.astype(int), 0, TEX - 1)
        ty = np.clip(gy.astype(int), 0, TEX - 1)
        w = strength[t]
        acc[ty[ok], tx[ok]] += ref_a[py[ok], px[ok]] * w
        wsum[ty[ok], tx[ok]] += w
    hit = wsum > 0
    wn = np.clip(wsum, 0, 1)[..., None]
    blended = acc / np.maximum(wsum, 1e-6)[..., None]
    out = np.where(hit[..., None], T * (1 - wn) + blended * wn, T)
    print(f"{key}: {hit.sum()} texels from the reference")
    # texture charts are tiny islands: carry each projected colour a few texels past its chart's edge, so
    # filtering (mipmaps) at the borders never mixes in the old texture as thin light lines
    from scipy.ndimage import binary_dilation, uniform_filter
    filled = hit.copy()
    col = np.where(hit[..., None], out, 0).astype(np.float32)
    for _ in range(6):
        ring = binary_dilation(filled) & ~filled
        cnt = uniform_filter(filled.astype(np.float32), 3)
        avg = np.stack([uniform_filter(col[..., k], 3) for k in range(3)], -1) / np.maximum(cnt, 1e-6)[..., None]
        col[ring] = avg[ring]
        out[ring] = avg[ring]
        filled |= ring

    buf = io.BytesIO()
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(buf, "PNG", optimize=True)
    views = [bytes(binary[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]) for v in j["bufferViews"]]
    views[view_idx] = buf.getvalue()
    write_glb(glb, j, views)
    print(f"{key}: wrote {glb.relative_to(ROOT)}")


if __name__ == "__main__":
    for k in sys.argv[1:] or ["rami"]:
        main(k)
