"""طيف — the TAYF pixel-art brand: a detective's magnifying glass with a radio
signal inside the lens, and a chunky "TAYF" wordmark.

The art is defined here once (as pixel grids) and used everywhere: the intro
film and game menu draw it on a canvas, the browser tab uses the PNG icon, and
``python -m ui.brand`` writes the SVG/PNG files in ``static/brand``.
"""
from __future__ import annotations

import base64
import io
import json
import math
import pathlib

PALETTE = {
    "K": "#0b0f24",  # outline
    "G": "#f5b942",  # gold rim
    "Y": "#ffe08a",  # gold highlight
    "g": "#b97a22",  # gold shade
    "L": "#123150",  # lens glass
    "l": "#1b4a70",  # lens glass, lit side
    "W": "#ffffff",  # glint
    "T": "#3ee6c8",  # signal wave
    "C": "#a6fff0",  # signal wave, bright
    "P": "#ff4fd8",  # the jammer's spike
    "p": "#ffb8f2",  # spike tip
    "H": "#8b4dff",  # handle
    "h": "#5a2bc0",  # handle shade
    "j": "#b996ff",  # handle highlight
}

ICON_SIZE = 32


BARS = ((7, 3, "T"), (10, 6, "T"), (13, 10, "P"), (16, 5, "T"), (19, 3, "T"))
BAR_BASE = 18


def _icon_grid(bars: bool = True) -> list[str]:
    n = ICON_SIZE
    g = [["." for _ in range(n)] for _ in range(n)]
    cx = cy = 13.0
    for y in range(n):
        for x in range(n):
            px, py = x + 0.5, y + 0.5
            d = math.hypot(px - cx, py - cy)
            ang = math.atan2(py - cy, px - cx)  # 0 = right, -pi/2 = up
            if d <= 8.6:
                g[y][x] = "l" if math.hypot(px - 9.5, py - 9.5) < 5.5 else "L"
                if abs(d - 6.6) < 0.55 and -2.75 < ang < -1.95:
                    g[y][x] = "W"  # glint on the glass
            elif d <= 11.2:
                if -2.7 < ang < -0.9 and d < 9.9:
                    g[y][x] = "Y"
                elif 0.1 < ang < 2.2:
                    g[y][x] = "g"
                else:
                    g[y][x] = "G"
            else:
                u, v = (px + py) / 2, x - y
                if -2 <= v <= 1 and 20.0 < u <= 30.6:
                    g[y][x] = "g" if u <= 22.4 else {1: "j", 0: "H", -1: "H", -2: "h"}[v]
    # a signal spectrum inside the lens; the tall pink spike is the jammer
    base = BAR_BASE
    for x0, height, colour in BARS if bars else ():
        for x in (x0, x0 + 1):
            for y in range(base - height, base):
                g[y][x] = ("p" if colour == "P" else "C") if y == base - height else colour
    for x in range(6, 21):
        if g[base][x] in "Ll":
            g[base][x] = "T"
    # outline every filled shape
    filled = {(x, y) for y in range(n) for x in range(n) if g[y][x] != "."}
    for y in range(n):
        for x in range(n):
            if g[y][x] == "." and any((x + a, y + b) in filled for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = "K"
    return ["".join(row) for row in g]


ICON = _icon_grid()
ICON_BASE = _icon_grid(bars=False)  # the lens without bars, for the animated version

# chunky 6x7 letters for the wordmark
GLYPHS = {
    "T": ["######", "######", "..##..", "..##..", "..##..", "..##..", "..##.."],
    "A": [".####.", "######", "##..##", "######", "######", "##..##", "##..##"],
    "Y": ["##..##", "##..##", "######", ".####.", "..##..", "..##..", "..##.."],
    "F": ["######", "######", "##....", "#####.", "##....", "##....", "##...."],
}
WORD = "TAYF"
# wordmark colours, top row to bottom row, then the 3D side and the outline
WORD_ROWS = ["#fff1b8", "#ffe08a", "#f5b942", "#f5b942", "#f0a23a", "#e8892c", "#e07a22"]
WORD_SIDE = "#8a3f12"


def brand_data() -> dict:
    """Everything the canvas needs to draw the logo."""
    return {"palette": PALETTE, "icon": ICON, "iconBase": ICON_BASE, "bars": BARS, "barBase": BAR_BASE,
            "glyphs": GLYPHS, "word": WORD,
            "wordRows": WORD_ROWS, "wordSide": WORD_SIDE}


def brand_json() -> str:
    return json.dumps(brand_data(), ensure_ascii=False)


def _wordmark_cells() -> list[tuple[int, int, str]]:
    """(x, y, colour) cells of the wordmark with its 1-pixel 3D side and outline."""
    face: dict[tuple[int, int], str] = {}
    x0 = 0
    for ch in WORD:
        for y, row in enumerate(GLYPHS[ch]):
            for x, c in enumerate(row):
                if c == "#":
                    face[(x0 + x, y + 1)] = WORD_ROWS[y]
        x0 += 7
    side = {(x, y + 1) for (x, y) in face} - set(face)
    body = set(face) | side
    outline = {(x + a, y + b) for (x, y) in body for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))} - body
    cells = [(x, y, PALETTE["K"]) for x, y in outline]
    cells += [(x, y, WORD_SIDE) for x, y in side]
    cells += [(x, y, c) for (x, y), c in face.items()]
    return cells


def logo_svg(px: int = 8) -> str:
    """The full logo (icon + wordmark) as a crisp pixel SVG."""
    rects = []
    for y, row in enumerate(ICON):
        for x, c in enumerate(row):
            if c != ".":
                rects.append((x, y, PALETTE[c]))
    rects = [(x, y, 1, c) for x, y, c in rects]
    off_x, off_y, k = ICON_SIZE + 1, 6, 2  # the wordmark is drawn at 2x pixel size
    for x, y, c in _wordmark_cells():
        rects.append((off_x + (x + 1) * k, off_y + y * k, k, c))
    w = max(r[0] + r[2] for r in rects) + 1
    h = ICON_SIZE
    body = "".join(f'<rect x="{x}" y="{y}" width="{s + 0.02}" height="{s + 0.02}" fill="{c}"/>' for x, y, s, c in rects)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * px}" height="{h * px}" '
            f'shape-rendering="crispEdges">{body}</svg>')


def icon_png(scale: int = 8) -> bytes:
    """The magnifying-glass icon as a PNG (nearest-neighbour scaled)."""
    from PIL import Image  # pillow ships with streamlit

    img = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    for y, row in enumerate(ICON):
        for x, c in enumerate(row):
            if c != ".":
                img.putpixel((x, y), tuple(int(PALETTE[c][i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    img = img.resize((ICON_SIZE * scale, ICON_SIZE * scale), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def icon_data_uri(scale: int = 4) -> str:
    return "data:image/png;base64," + base64.b64encode(icon_png(scale)).decode()


BRAND_DIR = pathlib.Path(__file__).resolve().parent.parent / "static" / "brand"
ICON_PATH = BRAND_DIR / "tayf_icon.png"


def write_assets() -> None:
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    ICON_PATH.write_bytes(icon_png(8))
    (BRAND_DIR / "tayf_logo.svg").write_text(logo_svg(), encoding="utf-8")


if __name__ == "__main__":
    write_assets()
    print("\n".join(ICON))
    print("wrote", BRAND_DIR)
