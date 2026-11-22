"""Small helpers to read the doctor GLB and map its texture atlas back to 3D."""
from __future__ import annotations

import io
import json
import struct
from dataclasses import dataclass

import numpy as np
from PIL import Image

_DTYPES = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}
_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


@dataclass
class Glb:
    gltf: dict
    binary: bytes

    @classmethod
    def load(cls, path: str) -> "Glb":
        raw = open(path, "rb").read()
        json_len = struct.unpack("<I", raw[12:16])[0]
        gltf = json.loads(raw[20:20 + json_len])
        bin_header = 20 + json_len
        bin_len = struct.unpack("<I", raw[bin_header:bin_header + 4])[0]
        binary = raw[bin_header + 8:bin_header + 8 + bin_len]
        return cls(gltf, binary)

    def accessor(self, index: int) -> np.ndarray:
        acc = self.gltf["accessors"][index]
        view = self.gltf["bufferViews"][acc["bufferView"]]
        width = _WIDTH[acc["type"]]
        offset = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        data = np.frombuffer(self.binary, _DTYPES[acc["componentType"]], acc["count"] * width, offset)
        return data.reshape(acc["count"], width) if width > 1 else data

    def image(self, index: int) -> Image.Image:
        view = self.gltf["bufferViews"][self.gltf["images"][index]["bufferView"]]
        start = view.get("byteOffset", 0)
        return Image.open(io.BytesIO(self.binary[start:start + view["byteLength"]])).convert("RGB")

    def replace_images(self, replacements: dict[int, bytes]) -> bytes:
        """Return a new GLB with image buffer views swapped and the binary chunk repacked."""
        gltf = json.loads(json.dumps(self.gltf))
        views = gltf["bufferViews"]
        image_views = {gltf["images"][i]["bufferView"]: data for i, data in replacements.items()}
        chunks: list[bytes] = []
        cursor = 0
        for index, view in enumerate(views):
            start = view.get("byteOffset", 0)
            data = image_views.get(index, self.binary[start:start + view["byteLength"]])
            padding = (-cursor) % 4
            chunks.append(b"\0" * padding)
            cursor += padding
            view["byteOffset"] = cursor
            view["byteLength"] = len(data)
            chunks.append(data)
            cursor += len(data)
        binary = b"".join(chunks)
        binary += b"\0" * ((-len(binary)) % 4)
        gltf["buffers"][0]["byteLength"] = len(binary)
        for image_index in replacements:
            gltf["images"][image_index]["mimeType"] = "image/png" if replacements[image_index][:4] == b"\x89PNG" else "image/jpeg"
        json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        json_bytes += b" " * ((-len(json_bytes)) % 4)
        total = 12 + 8 + len(json_bytes) + 8 + len(binary)
        return b"".join([
            struct.pack("<4sII", b"glTF", 2, total),
            struct.pack("<I4s", len(json_bytes), b"JSON"), json_bytes,
            struct.pack("<I4s", len(binary), b"BIN\0"), binary,
        ])


def rasterize_attributes(uv: np.ndarray, faces: np.ndarray, attrs: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """Rasterize per-vertex attributes into UV space. Returns (values[size,size,C], covered mask)."""
    channels = attrs.shape[1]
    out = np.zeros((size, size, channels), np.float32)
    mask = np.zeros((size, size), bool)
    px = uv[:, 0] * size - 0.5
    py = uv[:, 1] * size - 0.5  # glTF UV origin is top-left, same as image rows
    for a, b, c in faces:
        xs = np.array([px[a], px[b], px[c]])
        ys = np.array([py[a], py[b], py[c]])
        x0, x1 = max(int(np.floor(xs.min())) - 1, 0), min(int(np.ceil(xs.max())) + 1, size - 1)
        y0, y1 = max(int(np.floor(ys.min())) - 1, 0), min(int(np.ceil(ys.max())) + 1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-12:
            continue
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        w2 = 1 - w0 - w1
        eps = -0.75 / max(1.0, np.sqrt(abs(den)))  # small conservative dilation for seams
        inside = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
        if not inside.any():
            continue
        vals = w0[..., None] * attrs[a] + w1[..., None] * attrs[b] + w2[..., None] * attrs[c]
        yy, xx = gy[inside], gx[inside]
        out[yy, xx] = vals[inside]
        mask[yy, xx] = True
    return out, mask
