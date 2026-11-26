"""طيف — the TAYF brand: a cyber-forensics mark (a detective's lens that is
also a signal scope, with a jammer's spike breaking the trace) and the
"TAYF / طيف" wordmark.

The mark is plain SVG so it stays sharp everywhere: the title screen inlines
it (and animates its parts by class), the sidebar uses it as an image, and
``python -m ui.brand`` writes ``static/brand/tayf_mark.svg`` and
``tayf_logo.svg``. ``static/brand/tayf_icon.png`` (the browser-tab icon) is
rendered from the mark with headless Edge by the same command.
"""
from __future__ import annotations

import base64
import pathlib
import shutil
import subprocess
import tempfile

GOLD, GOLD_HI, GOLD_LO = "#f2c46d", "#ffe6a8", "#a9792a"
TEAL, RED, NAVY = "#3ddbc4", "#ff5a6a", "#0b1220"

# the signal trace inside the lens: calm, then the jammer's spike, then calm
_TRACE = "M22 66 H36 l3-5 3 5 H50"
_SPIKE = "M50 66 L55 30 L60 92 L64 50 L67 66"
_TAIL = "M67 66 H76 l3-4 3 4 H92"


def logo_mark_svg(uid: str = "m", size: int | None = None) -> str:
    """The mark as inline SVG. ``uid`` keeps gradient ids unique when it appears more than once on a page."""
    u = uid
    dims = f' width="{size}" height="{size}"' if size else ""
    return f"""<svg class="tayf-mark" viewBox="0 0 128 128"{dims} xmlns="http://www.w3.org/2000/svg" role="img" aria-label="TAYF">
<defs>
  <linearGradient id="{u}-rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{GOLD_HI}"/><stop offset=".45" stop-color="{GOLD}"/><stop offset="1" stop-color="{GOLD_LO}"/></linearGradient>
  <linearGradient id="{u}-hdl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{GOLD}"/><stop offset="1" stop-color="#6e4a14"/></linearGradient>
  <radialGradient id="{u}-glass" cx=".36" cy=".32" r=".85"><stop offset="0" stop-color="#173552"/><stop offset=".7" stop-color="#0a1626"/><stop offset="1" stop-color="#050a14"/></radialGradient>
  <filter id="{u}-glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.8" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <clipPath id="{u}-lens"><circle cx="57" cy="61" r="34"/></clipPath>
</defs>
<g class="lg-arcs" fill="none" stroke="{TEAL}" stroke-linecap="round" filter="url(#{u}-glow)">
  <path d="M95 22 a16 16 0 0 1 12 12" stroke-width="3.4" opacity=".95"/>
  <path d="M97 9 a29 29 0 0 1 24 24" stroke-width="3" opacity=".55"/>
</g>
<path class="lg-handle" pathLength="1" d="M84 88 L109 113" stroke="url(#{u}-hdl)" stroke-width="13" stroke-linecap="round"/>
<path class="lg-collar" d="M84 88 L90 94" stroke="{GOLD_HI}" stroke-width="15" stroke-linecap="butt" opacity=".9"/>
<circle class="lg-glass" cx="57" cy="61" r="38" fill="url(#{u}-glass)"/>
<g clip-path="url(#{u}-lens)">
  <g class="lg-ticks" stroke="{TEAL}" stroke-opacity=".32" stroke-width="1.2" fill="none">
    <circle cx="57" cy="61" r="24" stroke-dasharray="2.5 4.5"/>
    <path d="M57 27v8M57 87v8M23 61h8M83 61h8"/>
    <path d="M23 76h68M23 46h68" stroke-opacity=".12"/>
  </g>
  <path class="lg-wave" pathLength="1" d="{_TRACE}" fill="none" stroke="{TEAL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" filter="url(#{u}-glow)"/>
  <path class="lg-spike" pathLength="1" d="{_SPIKE}" fill="none" stroke="{RED}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" filter="url(#{u}-glow)"/>
  <path class="lg-wave lg-tail" pathLength="1" d="{_TAIL}" fill="none" stroke="{TEAL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" filter="url(#{u}-glow)"/>
  <path class="lg-shine" d="M30 44 A30 30 0 0 1 46 30" stroke="#fff" stroke-opacity=".32" stroke-width="3" fill="none" stroke-linecap="round"/>
</g>
<circle class="lg-rim" pathLength="1" cx="57" cy="61" r="38" fill="none" stroke="url(#{u}-rim)" stroke-width="7"/>
<circle cx="57" cy="61" r="42.2" fill="none" stroke="{GOLD}" stroke-opacity=".25" stroke-width="1"/>
</svg>"""


def logo_lockup_svg() -> str:
    """Mark + wordmark, for documents (fonts fall back to sans-serif outside the app)."""
    mark = logo_mark_svg("k").replace('<svg class="tayf-mark" viewBox="0 0 128 128"', '<svg x="0" y="0" width="128" height="128" viewBox="0 0 128 128"', 1)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 128" width="1120" height="256">
<defs><linearGradient id="wm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GOLD_HI}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient></defs>
{mark}
<text x="146" y="80" font-family="Orbitron, 'Segoe UI', sans-serif" font-weight="900" font-size="66" letter-spacing="8" fill="url(#wm)">TAYF</text>
<text x="148" y="110" font-family="'Reem Kufi', 'Segoe UI', sans-serif" font-size="19" fill="{TEAL}" letter-spacing="1">طيف · WIRELESS SIGNAL FORENSICS</text>
</svg>"""


def mark_data_uri() -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(logo_mark_svg("s").encode()).decode()


BRAND_DIR = pathlib.Path(__file__).resolve().parent.parent / "static" / "brand"
ICON_PATH = BRAND_DIR / "tayf_icon.png"


def _render_icon_png() -> None:
    """Rasterise the mark with headless Edge/Chrome (transparent background)."""
    exe = next((p for p in (shutil.which("msedge"), shutil.which("chrome"),
                            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if p and pathlib.Path(p).exists()), None)
    if not exe:
        print("no Edge/Chrome found: skipped the PNG icon")
        return
    with tempfile.TemporaryDirectory() as tmp:
        page = pathlib.Path(tmp) / "icon.html"
        page.write_text('<html><body style="margin:0;background:transparent">' + logo_mark_svg("p", 256) + "</body></html>", encoding="utf-8")
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                        "--window-size=256,256", f"--screenshot={ICON_PATH}", page.as_uri()], check=False, timeout=60,
                       capture_output=True)


def write_assets() -> None:
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    (BRAND_DIR / "tayf_mark.svg").write_text(logo_mark_svg(), encoding="utf-8")
    (BRAND_DIR / "tayf_logo.svg").write_text(logo_lockup_svg(), encoding="utf-8")
    _render_icon_png()


if __name__ == "__main__":
    write_assets()
    print("wrote", BRAND_DIR, "icon:", ICON_PATH.exists())
