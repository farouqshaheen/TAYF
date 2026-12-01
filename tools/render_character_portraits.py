"""Pictures of the game's characters, rendered by the doctor's own 3D viewer (same lights, hands, materials).

For each character: a bust (case file, suspect cards, results) and a full-body cut-out (the jail film), both
PNG with a transparent background, saved to static/characters/<key>_bust.png and <key>_full.png.

    python tools/render_character_portraits.py              # every suspect that has a model
    python tools/render_character_portraits.py rami doctor  # only some
Needs: pip install playwright (it drives the Microsoft Edge already on Windows; no browser download).
The viewer must be built first (cd web/doctor_character_viewer && npm run build).
"""
from __future__ import annotations

import base64
import functools
import http.server
import pathlib
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEWER = ROOT / "static" / "doctor_character"
OUT = ROOT / "static" / "characters"
SUSPECTS = ("rami", "abu_salim", "walid", "firas")


def serve() -> tuple[http.server.ThreadingHTTPServer, int]:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):  # noqa: D401
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(VIEWER)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def main() -> None:
    from playwright.sync_api import sync_playwright

    keys = [a for a in sys.argv[1:] if not a.startswith("-")] or [
        k for k in SUSPECTS if (VIEWER / "assets" / "characters" / f"{k}.glb").exists()]
    OUT.mkdir(parents=True, exist_ok=True)
    httpd, port = serve()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True, args=["--use-angle=default", "--ignore-gpu-blocklist"])
            page = browser.new_page(viewport={"width": 900, "height": 700})
            jobs = [(key, "", "") for key in keys]
            # the jail scene: the same suspects in the striped prison uniform (<key>_jail_bust / _jail_full)
            jobs += [(key, "&outfit=prison", "jail_") for key in keys if key != "doctor"]
            for key, extra, prefix in jobs:
                page.goto(f"http://127.0.0.1:{port}/?character={key}{extra}")
                page.wait_for_function("window.__tayfDoctor && window.__tayfDoctor.loaded", timeout=60_000)
                page.wait_for_timeout(800)
                for kind, size in (("bust", (640, 800)), ("full", (600, 1100))):
                    data = page.evaluate(
                        "([kind, w, h]) => window.__tayfDoctor.portrait({kind, width: w, height: h})",
                        [kind, *size])
                    path = OUT / f"{key}_{prefix}{kind}.png"
                    path.write_bytes(base64.b64decode(data.split(",", 1)[1]))
                    print(f"{key}: {path.relative_to(ROOT)}", flush=True)
            browser.close()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
