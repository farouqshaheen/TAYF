"""طيف — the completion certificate («شهادة إنهاء»), unlocked once the last case is solved.

``ui/certificate.html`` is an A4-landscape certificate: the detective types their name on it, and «احفظها PDF»
opens the browser's print dialog (Save as PDF), which renders the Arabic text and fonts exactly as on screen.
The same page can be downloaded as a standalone .html file and printed from there. Knowledge points come from
the lessons' quizzes (kept in the browser by ``ui/lessons.html``).
"""
from __future__ import annotations

import datetime
import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from game import engine
from game.script import LEVELS

CERT_HTML = pathlib.Path(__file__).with_name("certificate.html")
MONTHS = ("كانون الثاني", "شباط", "آذار", "نيسان", "أيار", "حزيران", "تموز", "آب", "أيلول", "تشرين الأول", "تشرين الثاني", "كانون الأول")


def available(prog: engine.Progress) -> bool:
    return LEVELS[-1]["id"] in prog.stars or prog.all_solved


def cert_data(prog: engine.Progress, today: datetime.date | None = None) -> dict:
    today = today or datetime.date.today()
    title, icon = engine.rank_for(prog.total_stars)
    return {"stars": prog.total_stars, "maxStars": engine.MAX_STARS, "solved": prog.solved, "total": len(LEVELS),
            "rank": title, "icon": icon, "date": f"{today.day} {MONTHS[today.month - 1]} {today.year}"}


def certificate_page(prog: engine.Progress, standalone: bool = False) -> str:
    page = CERT_HTML.read_text(encoding="utf-8").replace(
        "/*__CERT__*/", "window.CERT=" + json.dumps(cert_data(prog), ensure_ascii=False) + ";", 1)
    if standalone:  # a downloaded copy has no server: point the logo at an inline copy
        from ui.brand import mark_data_uri
        page = page.replace("/app/static/brand/tayf_mark.svg", mark_data_uri())
    return page


_FULL = """<style>
  .st-key-cert_full { position: fixed !important; inset: 0; z-index: 999990; margin: 0 !important; padding: 0 !important;
    gap: 0 !important; background: #070b14; animation: cert-in .5s ease-out both; }
  .st-key-cert_full .stElementContainer:has(iframe), .st-key-cert_full iframe {
    width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
  .st-key-cert_full iframe { border: 0; display: block; }
  .st-key-cert_close { position: fixed !important; z-index: 999991; top: 14px; left: 16px; width: 150px; }
  .st-key-cert_dl { position: fixed !important; z-index: 999991; bottom: 14px; left: 16px; width: 190px; }
  html, body { overflow: hidden !important; }
  @keyframes cert-in { from { opacity: 0; } to { opacity: 1; } }
</style>"""


def open_certificate() -> None:
    st.session_state["certificate"] = True


def close_certificate() -> None:
    st.session_state.pop("certificate", None)


def render_certificate(prog: engine.Progress) -> bool:
    """Draw the certificate over everything (returns False when it is closed or not earned yet)."""
    if not st.session_state.get("certificate"):
        return False
    if not available(prog):
        close_certificate()
        return False
    st.markdown(_FULL, unsafe_allow_html=True)
    with st.container(key="cert_full"):
        components.html(certificate_page(prog), height=900, scrolling=True)
        st.button("✕ سكّر الشهادة", key="cert_close", on_click=close_certificate, type="primary", width="stretch")
        st.download_button("⬇️ نزّلها كملف HTML", certificate_page(prog, standalone=True), file_name="TAYF_certificate.html",
                           mime="text/html", key="cert_dl", width="stretch")
    return True
