"""طيف — the signal lessons: the four phenomena behind the culprits, explained with animation and equations.

``ui/lessons.html`` is a full-screen lesson in steps: the doctor explains, the animation shows it, the equation
builds up, a calculator plugs in the case's own numbers (frequency, distance), and the last step ties it back to
the clue that convicted the culprit.

    path_loss     الفقد بالمسار (Friis, FSPL)              ← أبو سليم «الغايب»
    interference  التداخل (SNR, SINR, Shannon)            ← رامي «الشبح»
    fast_fading   التلاشي السريع (multipath, Doppler, Tc)  ← وليد «المرتجف»
    slow_fading   التلاشي البطيء (shadowing, log-distance) ← م. فراس «الظل»
Every lesson ends with a three-question quiz (``QUIZ``); each right answer lights a concept (``CONCEPTS``) on the
knowledge-map tab («🧠 خريطة معرفتك»). Every equation symbol, hovered or tapped, rings its part of the animation.
Quiz results stay in the browser (localStorage), so the map remembers what the detective has learned.
Opened from the closed case file («افهم الظاهرة») or from the map («دروس الإشارة»).
"""
from __future__ import annotations

import json
import pathlib

import streamlit as st
import streamlit.components.v1 as components

from game.script import LEVEL_BY_ID, LINES
from ui.ride import open_ride
from ui.sfx import with_sfx

LESSON_HTML = pathlib.Path(__file__).with_name("lessons.html")
TOPIC_BY_SUSPECT = {"الغايب": "path_loss", "الشبح": "interference", "المرتجف": "fast_fading", "الظل": "slow_fading"}
DOCTOR_PIC = pathlib.Path(__file__).resolve().parent.parent / "static" / "characters" / "doctor_bust.png"
AUDIO = pathlib.Path(__file__).resolve().parent.parent / "static" / "doctor_character" / "assets" / "audio"
TOPICS = ("path_loss", "interference", "fast_fading", "slow_fading")

# The knowledge map: three concepts per phenomenon. ``step`` is the lesson step that teaches it (a click on the
# map's node opens the lesson there). A concept lights up once its quiz question is answered right.
CONCEPTS = {
    "path_loss": [
        {"key": "pl_spread", "name": "انتشار 1/d²", "step": 1},
        {"key": "pl_friis", "name": "فريس و FSPL", "step": 2},
        {"key": "pl_sign", "name": "بصمة القفزة", "step": 4},
    ],
    "interference": [
        {"key": "in_sinr", "name": "SNR و SINR", "step": 2},
        {"key": "in_shannon", "name": "سعة شانون", "step": 2},
        {"key": "in_sign", "name": "بصمة الضوضاء", "step": 4},
    ],
    "fast_fading": [
        {"key": "ff_multipath", "name": "تعدد المسارات", "step": 1},
        {"key": "ff_doppler", "name": "دوبلر و Tc", "step": 2},
        {"key": "ff_sign", "name": "بصمة الرجفة", "step": 4},
    ],
    "slow_fading": [
        {"key": "sf_shadow", "name": "التظليل", "step": 1},
        {"key": "sf_exponent", "name": "أُس الفقد n", "step": 2},
        {"key": "sf_sign", "name": "بصمة الميل", "step": 4},
    ],
}

SUSPECT_OPTIONS = ["أبو سليم · الغايب", "رامي · الشبح", "وليد · المرتجف", "م. فراس · الظل"]
PHENOMENA = ["الفقد بالمسار", "التداخل", "التلاشي السريع", "التلاشي البطيء"]

# The short quiz at the end of every lesson: one question per concept, in the same order as CONCEPTS.
QUIZ = {
    "path_loss": [
        {"q": "إذا ضاعفت المسافة بين الراوتر واللابتوب بالفضاء الحر، قديش بتخسر الإشارة؟",
         "options": ["3 dB", "6 dB", "12 dB", "ولا إشي"], "answer": 1,
         "why": "الفقد بيزيد مع 20·log₁₀(d)، و 20·log₁₀(2) ≈ 6 dB. كل ما تضاعف المسافة بتخسر 6 dB."},
        {"q": "بنفس المسافة، رفعنا التردد من 2.4 GHz لـ 5 GHz. شو بيصير للفقد FSPL؟",
         "options": ["بيقل", "بيزيد", "ما بيتغير"], "answer": 1,
         "why": "FSPL فيها 20·log₁₀(f)، فكل ما يعلى التردد بيزيد الفقد (هون حوالي 6.4 dB)."},
        {"q": "RSSI و SNR نزلوا مع بعض بقفزة وحدة، والضوضاء ضلّت ثابتة. مين المشتبه؟",
         "options": SUSPECT_OPTIONS, "answer": 0,
         "why": "قفزة وحدة بالإشارة والضوضاء ثابتة = المسافة كبرت فجأة. هاي بصمة الفقد بالمسار، بصمة أبو سليم."},
    ],
    "interference": [
        {"q": "قوة الإشارة S ثابتة، بس التداخل I زاد كثير. شو بيصير لـ SINR؟",
         "options": ["بيزيد", "بينهار", "ما بيتغير"], "answer": 1,
         "why": "SINR = S / (I + N). لما I يكبر والمقام يكبر، النسبة بتنهار حتى لو S ثابتة."},
        {"q": "حسب شانون C = B·log₂(1 + SINR)، إذا انهار SINR شو بيصير لأقصى سرعة بيانات؟",
         "options": ["بتنزل", "بتطلع", "ما إلها علاقة"], "answer": 0,
         "why": "السعة بتعتمد على SINR مباشرة. SINR أقل يعني بيانات أقل بتقدر تمرّق."},
        {"q": "RSSI قوي وثابت، بس أرضية الضوضاء طلعت و SNR انهار. شو الظاهرة؟",
         "options": PHENOMENA, "answer": 1,
         "why": "الإشارة ما تغيرت، اللي تغيّر هو اللي فوقها: جهاز تاني بيبث على نفس القناة. هاد التداخل، بصمة رامي."},
    ],
    "fast_fading": [
        {"q": "ليش الإشارة مرات بتضعف فجأة بنقطة، وبعدها بشوي بترجع قوية؟",
         "options": ["لأن النسخ المنعكسة بتلغي بعض أحياناً", "لأن الراوتر بيطفي ويشتغل", "لأن المسافة زادت"], "answer": 0,
         "why": "الإشارة بتوصل من كذا مسار بأطوار مختلفة. مرات بتنجمع وبتقوّي، ومرات بتلغي بعض (جمع هدّام)."},
        {"q": "لما تزيد سرعة الأشياء المتحركة، شو بيصير لزمن التماسك Tc؟",
         "options": ["بيطول", "بيقصر", "ما بيتغير"], "answer": 1,
         "why": "f_D = v·f/c بيزيد مع السرعة، و Tc ≈ 0.423 / f_D، يعني بيقصر. الإشارة بتضل ثابتة لوقت أقل."},
        {"q": "المتوسط تقريباً ثابت، بس التذبذب حوالين المتوسط تضاعف. مين المشتبه؟",
         "options": SUSPECT_OPTIONS, "answer": 2,
         "why": "المتوسط ثابت والرجفة كبرت = أشياء بتتحرك وبتعكس الإشارة. هاد التلاشي السريع، بصمة وليد."},
    ],
    "slow_fading": [
        {"q": "شاحنة وقفت بين الراوتر واللابتوب وسكّرت خط الرؤية. شو اسم الفقد الإضافي اللي بتعمله؟",
         "options": ["التظليل (Shadowing)", "انزياح دوبلر", "التداخل"], "answer": 0,
         "why": "العائق اللي بيسكّر خط الرؤية بياكل كم ديسيبل من الإشارة. هاد اسمه التظليل."},
        {"q": "بنموذج المسافة اللوغاريتمي، قديش أُس الفقد n عادةً جوّا المباني؟",
         "options": ["1", "2", "3 لـ 4", "10"], "answer": 2,
         "why": "بالفضاء الحر n = 2، وجوّا المباني الحيطان والعوائق بترفعه لـ 3 أو 4."},
        {"q": "الإشارة بتنزل تدريجياً بميل سالب ثابت مع الوقت، مش قفزة ولا رجفة. مين المشتبه؟",
         "options": SUSPECT_OPTIONS, "answer": 3,
         "why": "نزول تدريجي ثابت = عوائق بتتراكم شوي شوي. هاد التلاشي البطيء، بصمة م. فراس."},
    ],
}


def lesson_lines() -> dict:
    """The doctor's recorded line for every step (game/script.py ``lesson_<topic>_<n>``), with its clip."""
    out = {}
    for topic in TOPICS:
        steps, n = [], 1
        while f"lesson_{topic}_{n}" in LINES:
            key = f"lesson_{topic}_{n}"
            clip = AUDIO / f"{key}.mp3"
            steps.append({"key": key, "text": LINES[key],
                          "audio": f"/app/static/doctor_character/assets/audio/{key}.mp3?v={int(clip.stat().st_mtime)}"
                          if clip.exists() else ""})
            n += 1
        out[topic] = steps
    return out

_FULL = """<style>
  .st-key-lesson_full { position: fixed !important; inset: 0; z-index: 999995; margin: 0 !important; padding: 0 !important;
    gap: 0 !important; background: #070b14; animation: lesson-in .4s ease-out both; }
  .st-key-lesson_full .stElementContainer:has(iframe), .st-key-lesson_full iframe {
    width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
  .st-key-lesson_full iframe { border: 0; display: block; }
  .st-key-lesson_close { position: fixed !important; z-index: 999996; top: 14px; left: 16px; width: 140px; }
  html, body { overflow: hidden !important; }
  @keyframes lesson-in { from { opacity: 0; transform: scale(.98); } to { opacity: 1; transform: none; } }
</style>"""


def open_lesson(topic: str, level_id: int | None = None) -> None:
    st.session_state["lesson"] = {"topic": topic, "level": level_id}
    st.session_state["lessons_seen"] = True  # the doctor asked for the lessons before the first case


def skip_lessons() -> None:
    """«I know them already»: the detective may start a case without the lessons."""
    st.session_state["lessons_seen"] = True


def close_lesson() -> None:
    st.session_state.pop("lesson", None)


def lesson_for_suspect(suspect: str, level_id: int | None = None) -> None:
    open_lesson(TOPIC_BY_SUSPECT.get(suspect, "path_loss"), level_id)


def render_lesson() -> bool:
    """Draw the open lesson over everything (returns False when none is open)."""
    lesson = st.session_state.get("lesson")
    if not lesson:
        return False
    level = LEVEL_BY_ID.get(lesson.get("level") or 0)
    data = {"topic": lesson["topic"], "freq": level["freq_mhz"] if level else 2400.0,
            "dist": level["dist_km"] if level else 0.08,
            "doctor": f"/app/static/characters/{DOCTOR_PIC.name}" if DOCTOR_PIC.exists() else "",
            "lines": lesson_lines(), "quiz": QUIZ, "concepts": CONCEPTS}
    page = with_sfx(LESSON_HTML.read_text(encoding="utf-8").replace("/*__LESSON__*/", "window.LESSON=" + json.dumps(data, ensure_ascii=False) + ";", 1))
    st.markdown(_FULL, unsafe_allow_html=True)
    with st.container(key="lesson_full"):
        components.html(page, height=900, scrolling=False)
        st.button("✕ سكّر الدرس", key="lesson_close", on_click=close_lesson, type="primary", width="stretch")
        st.markdown("<style>.st-key-ride_btns{display:none !important}</style>", unsafe_allow_html=True)
        with st.container(key="ride_btns"):  # the lesson page's «🎥 رحلة بعيون الإشارة» clicks one of these
            for t in TOPICS:
                st.button(t, key=f"btn_ride_{t}", on_click=open_ride, args=(t,))
    return True
