"""طيف — the cast: vector illustrations of the four suspects and the hooded jammer.

One full-body drawing per character (viewBox 0 0 200 320). ``bust`` crops the
same drawing to head and shoulders for the case files, the match board and
the reveal card; the jail scene uses the full figure. Flat shapes with soft
gradient shading and a dark outline, in the app's dark gold/teal look.
"""
from __future__ import annotations

import base64
from functools import lru_cache

INK = "#0b1220"
OUT = f'stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"'

# per character: skin, top, top shade, pants, shoes, accent
LOOK = {
    "ghost": {"skin": "#e7b08a", "top": "#7c4fd6", "top2": "#4f2f9e", "pants": "#2c4a7a", "shoes": "#f1f1f1"},
    "absent": {"skin": "#d39b74", "top": "#3463b8", "top2": "#1f3f80", "pants": "#3463b8", "shoes": "#5a3a22"},
    "shaky": {"skin": "#c98d63", "top": "#ffc845", "top2": "#d98f12", "pants": "#2c4a7a", "shoes": "#d23b3b"},
    "shadow": {"skin": "#dca37c", "top": "#8a93a6", "top2": "#5b6476", "pants": "#2a2f45", "shoes": "#5a3a22"},
    "hood": {"skin": "#0a0712", "top": "#2e1f52", "top2": "#170f2c", "pants": "#1a1230", "shoes": "#100c1c"},
}


def _defs(u: str, c: dict) -> str:
    return f"""<defs>
<linearGradient id="{u}t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c['top']}"/><stop offset="1" stop-color="{c['top2']}"/></linearGradient>
<radialGradient id="{u}s" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="#ffffff" stop-opacity=".22"/><stop offset="1" stop-color="#000000" stop-opacity=".14"/></radialGradient>
<linearGradient id="{u}p" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c['pants']}"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></linearGradient>
<radialGradient id="{u}glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ff4fd8" stop-opacity=".9"/><stop offset="1" stop-color="#ff4fd8" stop-opacity="0"/></radialGradient>
</defs>"""


def _body(u: str, c: dict, sleeve_r: str | None = None) -> str:
    """Legs, arms, torso, neck — the shared silhouette."""
    sr = sleeve_r or f"url(#{u}t)"
    return f"""
<rect x="70" y="214" width="27" height="84" rx="9" fill="url(#{u}p)" {OUT}/>
<rect x="103" y="214" width="27" height="84" rx="9" fill="url(#{u}p)" {OUT}/>
<path d="M62 300 h36 a6 6 0 0 1 0 12 h-38 a8 8 0 0 1 2 -12z" fill="{c['shoes']}" {OUT}/>
<path d="M102 300 h36 a8 8 0 0 1 2 12 h-38 a6 6 0 0 1 0 -12z" fill="{c['shoes']}" {OUT}/>
<path d="M58 138 C44 160 40 190 42 214" fill="none" stroke="{INK}" stroke-width="27" stroke-linecap="round"/>
<path d="M58 138 C44 160 40 190 42 214" fill="none" stroke="url(#{u}t)" stroke-width="21" stroke-linecap="round"/>
<path d="M142 138 C156 160 160 190 158 214" fill="none" stroke="{INK}" stroke-width="27" stroke-linecap="round"/>
<path d="M142 138 C156 160 160 190 158 214" fill="none" stroke="{sr}" stroke-width="21" stroke-linecap="round"/>
<circle cx="42" cy="220" r="11" fill="{c['skin']}" {OUT}/>
<circle cx="158" cy="220" r="11" fill="{c['skin']}" {OUT}/>
<rect x="89" y="108" width="22" height="24" rx="6" fill="{c['skin']}" {OUT}/>
<path d="M50 146 Q54 124 82 120 L118 120 Q146 124 150 146 L152 222 Q100 232 48 222 Z" fill="url(#{u}t)" {OUT}/>"""


def _face(c: dict, mouth: str, brows: str = "M80 72 q8 -5 16 -1 M104 71 q8 -4 16 1", eye_y: int = 84) -> str:
    return f"""
<ellipse cx="70" cy="86" rx="7" ry="9" fill="{c['skin']}" {OUT}/>
<ellipse cx="130" cy="86" rx="7" ry="9" fill="{c['skin']}" {OUT}/>
<ellipse cx="100" cy="82" rx="31" ry="37" fill="{c['skin']}" {OUT}/>
<ellipse cx="100" cy="82" rx="31" ry="37" fill="url(#__S__)"/>
<ellipse cx="88" cy="{eye_y}" rx="5.4" ry="4.4" fill="#fff"/><ellipse cx="112" cy="{eye_y}" rx="5.4" ry="4.4" fill="#fff"/>
<circle cx="89" cy="{eye_y}" r="2.9" fill="#2b1d14"/><circle cx="113" cy="{eye_y}" r="2.9" fill="#2b1d14"/>
<circle cx="90" cy="{eye_y - 1}" r="1" fill="#fff"/><circle cx="114" cy="{eye_y - 1}" r="1" fill="#fff"/>
<path d="{brows}" fill="none" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>
<path d="M100 88 q-4 8 1 10" fill="none" stroke="#8a5a3c" stroke-width="2.2" stroke-linecap="round"/>
{mouth}"""


def _rami(u: str, c: dict) -> str:
    return _body(u, c) + f"""
<path d="M72 122 Q100 150 128 122" fill="{c['top2']}" {OUT}/>
<path d="M92 132 v26 M108 132 v26" stroke="#e9e2f7" stroke-width="2.4" stroke-linecap="round"/>
<path d="M70 178 h60 v26 q-30 8 -60 0z" fill="{c['top2']}" opacity=".75"/>
<rect x="150" y="196" width="18" height="30" rx="4" fill="#1a1a22" {OUT}/><rect x="153" y="200" width="12" height="20" rx="2" fill="#3ddbc4"/>
<circle cx="159" cy="210" r="22" fill="#3ddbc4" opacity=".14"/>""" + _face(
        c, '<path d="M90 103 q12 6 20 -2" fill="none" stroke="#6b2f22" stroke-width="3" stroke-linecap="round"/>') + f"""
<path d="M68 76 C64 40 92 30 104 34 C118 30 140 44 132 76 C128 62 120 56 112 58 C106 50 96 52 92 58 C82 54 72 62 68 76Z" fill="#2b1d14" {OUT}/>
<path d="M60 84 C58 38 142 38 140 84" fill="none" stroke="{INK}" stroke-width="9"/><path d="M60 84 C58 38 142 38 140 84" fill="none" stroke="#9aa3b5" stroke-width="5"/>
<rect x="52" y="72" width="16" height="28" rx="7" fill="#3ddbc4" {OUT}/><rect x="132" y="72" width="16" height="28" rx="7" fill="#3ddbc4" {OUT}/>"""


def _abu(u: str, c: dict) -> str:
    return _body(u, c, sleeve_r="#e9ecf2").replace(f'stroke="url(#{u}t)" stroke-width="21"', 'stroke="#e9ecf2" stroke-width="21"') + f"""
<path d="M70 124 L130 124 L126 150 L74 150Z" fill="#e9ecf2" {OUT}/>
<path d="M66 150 L134 150 L136 222 Q100 230 64 222Z" fill="url(#{u}t)" {OUT}/>
<path d="M74 126 L72 152 M126 126 L128 152" stroke="{c['top2']}" stroke-width="8" stroke-linecap="round"/>
<circle cx="74" cy="152" r="4" fill="#f2c46d" {OUT}/><circle cx="126" cy="152" r="4" fill="#f2c46d" {OUT}/>
<rect x="84" y="164" width="32" height="22" rx="3" fill="{c['top2']}" {OUT}/><rect x="104" y="156" width="4" height="14" fill="#d23b3b"/>
<rect x="150" y="214" width="40" height="28" rx="4" fill="#c0392b" {OUT}/><path d="M160 214 v-8 h20 v8" fill="none" stroke="{INK}" stroke-width="4"/>
<rect x="150" y="224" width="40" height="4" fill="#8e2a20"/>""" + _face(
        c, '<path d="M84 99 q16 -8 32 0 q-16 6 -32 0z" fill="#c9ccd6" stroke="#0b1220" stroke-width="2"/><path d="M93 108 q7 3 14 0" fill="none" stroke="#6b2f22" stroke-width="2.6" stroke-linecap="round"/>',
        brows="M80 73 q8 -3 15 0 M105 73 q8 -3 15 0") + f"""
<path d="M70 70 C66 80 66 94 70 98 M130 70 C134 80 134 94 130 98" fill="none" stroke="#c9ccd6" stroke-width="7" stroke-linecap="round"/>
<path d="M68 64 C68 34 132 34 132 64 Z" fill="#2f6fd6" {OUT}/><path d="M66 62 H150 q4 6 -4 9 H66Z" fill="#245ab5" {OUT}/>
<circle cx="100" cy="46" r="5" fill="#f2c46d" {OUT}/>
<path d="M78 92 q4 3 8 0 M114 92 q4 3 8 0" fill="none" stroke="#a8724f" stroke-width="1.6"/>"""


def _waleed(u: str, c: dict) -> str:
    curls = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#3a2414" {OUT}/>' for x, y, r in (
        (72, 64, 12), (84, 48, 13), (100, 42, 14), (116, 48, 13), (128, 64, 12), (92, 56, 11), (110, 57, 11), (66, 78, 8), (134, 78, 8)))
    return _body(u, c) + f"""
<path d="M50 168 L150 168 L151 182 L49 182Z" fill="#d23b3b"/>
<path d="M100 122 V224" stroke="{c['top2']}" stroke-width="3"/>
<path d="M78 120 L100 140 L122 120" fill="#fff4d6" {OUT}/>
<path d="M152 186 L188 168 L188 214 L152 198Z" fill="#f4f4f4" {OUT}/><rect x="146" y="184" width="10" height="16" rx="3" fill="#ffc845" {OUT}/>
<path d="M190 176 q8 15 0 30" fill="none" stroke="#3ddbc4" stroke-width="3" stroke-linecap="round" opacity=".8"/>""" + _face(
        c, '<path d="M84 98 q16 18 32 0 z" fill="#fff" stroke="#0b1220" stroke-width="2.4" stroke-linejoin="round"/><path d="M86 99 h28" stroke="#d9d9d9" stroke-width="1.5"/>',
        brows="M79 70 q8 -6 16 -2 M105 68 q8 -4 16 2") + curls


def _feras(u: str, c: dict) -> str:
    vest = f"""
<path d="M54 140 Q58 126 80 122 L92 122 L92 224 Q70 226 50 220Z" fill="#b6f23a" {OUT}/>
<path d="M146 140 Q142 126 120 122 L108 122 L108 224 Q130 226 150 220Z" fill="#b6f23a" {OUT}/>
<path d="M52 176 H92 M108 176 H148 M51 196 H92 M108 196 H149" stroke="#ff8a1e" stroke-width="7"/>
<path d="M52 176 H92 M108 176 H148 M51 196 H92 M108 196 H149" stroke="#ffe0b8" stroke-width="2"/>"""
    return _body(u, c) + vest + f"""
<rect x="152" y="160" width="14" height="66" rx="6" transform="rotate(-14 159 193)" fill="#3a7bd5" {OUT}/>
<ellipse cx="151" cy="160" rx="7" ry="4" transform="rotate(-14 151 160)" fill="#cfe1ff" {OUT}/>""" + _face(
        c, '<path d="M70 86 C70 126 130 126 130 86 C124 98 116 101 108 99 C104 97 96 97 92 99 C84 101 76 98 70 86Z" fill="#3a2414" stroke="#0b1220" stroke-width="2"/><path d="M92 107 q8 4 16 0" fill="none" stroke="#e7b08a" stroke-width="2.6" stroke-linecap="round"/>',
        brows="M80 72 q8 -4 16 -1 M104 71 q8 -3 16 1") + f"""
<path d="M66 66 C66 30 134 30 134 66 Z" fill="#ff8a1e" {OUT}/><path d="M58 64 H142 q4 7 -3 9 H61 q-7 -2 -3 -9Z" fill="#e06d0c" {OUT}/>
<path d="M100 32 V64" stroke="#ffb15e" stroke-width="7"/><path d="M76 48 q24 -12 48 0" fill="none" stroke="#ffb15e" stroke-width="3" opacity=".7"/>"""


def _hood(u: str, c: dict) -> str:
    return _body(u, c) + f"""
<path d="M72 176 h56 v26 q-28 8 -56 0z" fill="{c['top2']}" opacity=".85"/>
<rect x="150" y="190" width="16" height="26" rx="3" fill="#2a2a38" {OUT}/><path d="M162 190 v-16" stroke="#3a3a4a" stroke-width="3"/>
<circle cx="162" cy="172" r="9" fill="url(#{u}glow)"/><circle cx="162" cy="172" r="2.6" fill="#ff4fd8"/>
<path d="M56 110 C50 40 150 40 144 110 C140 132 120 140 100 140 C80 140 60 132 56 110Z" fill="url(#{u}t)" {OUT}/>
<path d="M70 104 C68 62 132 62 130 104 C128 122 116 130 100 130 C84 130 72 122 70 104Z" fill="#05040a"/>
<ellipse cx="88" cy="96" rx="9" ry="6" fill="url(#{u}glow)"/><ellipse cx="112" cy="96" rx="9" ry="6" fill="url(#{u}glow)"/>
<ellipse cx="88" cy="96" rx="4" ry="2.4" fill="#ffd2f6"/><ellipse cx="112" cy="96" rx="4" ry="2.4" fill="#ffd2f6"/>
<path d="M92 140 v22 M108 140 v22" stroke="#45307a" stroke-width="2.4" stroke-linecap="round"/>"""


_DRAW = {"ghost": _rami, "absent": _abu, "shaky": _waleed, "shadow": _feras, "hood": _hood}
FULL = "0 0 200 320"
BUST = "30 18 140 150"


@lru_cache(maxsize=None)
def character_svg(key: str, uid: str = "c", crop: str = "full") -> str:
    c = LOOK[key]
    u = f"{uid}{key}"
    body = _DRAW[key](u, c).replace("url(#__S__)", f"url(#{u}s)")
    box = BUST if crop == "bust" else FULL
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img" aria-label="{key}">'
            f'{_defs(u, c)}{body}</svg>')


@lru_cache(maxsize=None)
def character_uri(key: str, crop: str = "bust") -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(character_svg(key, "u", crop).encode()).decode()


if __name__ == "__main__":  # preview sheet
    import pathlib
    import sys
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "cast.html")
    cells = "".join(f'<div><img src="{character_uri(k, "full")}" height="320"><img src="{character_uri(k, "bust")}" height="150"></div>' for k in _DRAW)
    out.write_text(f'<html><body style="margin:0;background:#0b1220;display:flex;gap:18px;padding:18px">{cells}</body></html>', encoding="utf-8")
    print("wrote", out)
