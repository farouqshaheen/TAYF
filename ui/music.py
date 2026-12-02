"""طيف — the adaptive music: which mood each screen asks for.

The engine itself is ``static/music/tayf_music.js``. It is put once into the Streamlit page itself (outside
every component iframe) so it keeps playing across reruns; Streamlit's static server sends .js as text/plain,
so its code is injected as a script's text rather than loaded by URL. Each rerun only sends the current
screen's mood through a hidden, zero-height component.
"""
from __future__ import annotations

import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

MOODS = ("calm", "study", "tense", "danger", "triumph", "sad", "off")
ENGINE = pathlib.Path(__file__).resolve().parent.parent / "static" / "music" / "tayf_music.js"

_LOADER = """<script>
(() => {
  const P = window.parent, mood = __MOOD__;
  if (!P.__tayfMusic && !P.document.getElementById('tayf-music-js')) {
    const s = P.document.createElement('script');
    s.id = 'tayf-music-js'; s.textContent = __CODE__;
    P.document.head.appendChild(s);
  }
  if (P.__tayfMusic) P.__tayfMusic.set(mood);
})();
</script>"""


def loader(mood: str) -> str:
    if mood not in MOODS:
        raise ValueError(f"unknown mood: {mood}")
    return _LOADER.replace("__MOOD__", json.dumps(mood)).replace("__CODE__", json.dumps(ENGINE.read_text(encoding="utf-8")))


def set_mood(mood: str) -> None:
    html = loader(mood)
    st.markdown("<style>.st-key-music_ctl { display: none !important; }</style>", unsafe_allow_html=True)
    with st.container(key="music_ctl"):
        components.html(html, height=0)
