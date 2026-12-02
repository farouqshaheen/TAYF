"""طيف — المشاهد السينمائية (Cutscenes) لكل مستوى.

Every level is its own short film (see FILMS below: a look and an order of beats, with a conversation).
The classic beats it is built from, played by the 3D viewer:
  1. title card   — level number, title, place and time
  2. office       — Dr. Mohammad Rasmi in his office before it happens
  3. location     — the place of the case, everything working (signal bars full)
  4. incident     — the problem happens; its *visual symptom* matches the physics:
                    noise   = static on screen, signal bars stay FULL   (interference)
                    drop    = bars fall at once and stay low            (path loss)
                    flicker = bars and picture shiver rapidly           (fast fading)
                    fade    = bars sink slowly until the link dies      (slow fading)
  5. the doctor turns to the detective and gives the briefing (voiced line ``brief_<level>``)

The symptoms are honest clues, but the culprit is never named in a cutscene.
"""
from __future__ import annotations

import pathlib

from game.script import DIALOGUE, LEVEL_BY_ID, SUSPECT_PROFILES

INCIDENT_BY_SUSPECT = {"الشبح": "noise", "الغايب": "drop", "المرتجف": "flicker", "الظل": "fade"}

CUTSCENES: dict[int, dict] = {
    1: {
        "office_time": "1:45 م", "office_caption": "الدكتور محمد رسمي بمكتبه… بيجهّز شرائح محاضرة الشبكات اللاسلكية للشعبة 4.",
        "scene": "hall", "scene_time": "2:15 م",
        "scene_caption": "محاضرة الشعبة 4 بقاعة 322أ بلّشت، والبث المباشر شغّال للطلاب.",
        "screen": "بث مباشر · الشبكات اللاسلكية · شعبة 4", "door": "322أ",
        "incident_caption": "فجأة… الصورة تقطّعت والبث انهار قدام الطلاب كلهم!", "prop": "speaker",
    },
    2: {
        "office_time": "8:40 ص", "office_caption": "الدكتور بيراجع جدول المختبر قبل محاضرة العملي.",
        "scene": "lab", "scene_time": "9:10 ص",
        "scene_caption": "الطلاب بلّشوا التجربة العملية على الراوترات.",
        "screen": "تجربة: قياس قوة الإشارة", "door": "مختبر الشبكات",
        "incident_caption": "الصفوف الأخيرة خسرت الإشارة مرة وحدة… وضلّت ضعيفة.", "prop": "router",
    },
    3: {
        "office_time": "1:10 م", "office_caption": "الدكتور بمكتبه… خمس دقايق على اجتماع القسم الطارئ.",
        "scene": "meeting", "scene_time": "1:15 م",
        "scene_caption": "الاجتماع الأونلاين مع العميد بلّش.",
        "screen": "اجتماع القسم · العميد يتحدث", "door": "مكتب الدكتور",
        "incident_caption": "الصوت صار يتقطّع والصورة ترجف… ثلاث مرات بعشر دقايق!", "prop": "fan",
    },
    4: {
        "office_time": "11:20 م", "office_caption": "الدكتور لسّا بمكتبه بالليل… آخر ليلة لرصد العلامات.",
        "scene": "night_lab", "scene_time": "11:40 م",
        "scene_caption": "رفع العلامات على النظام بلّش.",
        "screen": "نظام العلامات · جارٍ الرفع… 63%", "door": "مختبر الشبكات",
        "incident_caption": "الإنترنت بيذبل شوي شوي… لحد ما وقف تماماً.", "prop": "truck",
    },
    5: {
        "office_time": "10:30 ص", "office_caption": "الدكتور بيجهّز كلمته لمؤتمر الأمن السيبراني.",
        "scene": "auditorium", "scene_time": "11:00 ص",
        "scene_caption": "300 ضيف، والعرض المباشر على الشاشة الكبيرة.",
        "screen": "مؤتمر الأمن السيبراني · بث مباشر", "door": "المدرج الكبير",
        "incident_caption": "العرض بلّش يقطّع… مع إنو الراوتر قريب والإشارة مبيّنة قوية!", "prop": "phones",
    },
    6: {
        "office_time": "12:00 م", "office_caption": "الدكتور بيقرأ شكاوى الطلاب عن إنترنت المكتبة.",
        "scene": "library", "scene_time": "2:30 م",
        "scene_caption": "الطلاب بيدرسوا، والإنترنت تمام… بالبداية.",
        "screen": "قاعدة بيانات المكتبة", "door": "مكتبة الجامعة",
        "incident_caption": "من الظهر للمسا، الإنترنت بيضعف بالتدريج… والطلاب بقولوا المكان مسكون!", "prop": "shelves",
    },
    7: {
        "office_time": "4:30 م", "office_caption": "الدكتور بيتابع ترتيبات بث مباراة الجامعة.",
        "scene": "stadium", "scene_time": "5:00 م",
        "scene_caption": "البث المباشر للمباراة بلّش من الكاميرا الرئيسية.",
        "screen": "بث المباراة · مباشر", "door": "ملعب الجامعة",
        "incident_caption": "البث صار يرجف ويتقطّع… والكاميرا ما تحركت من مكانها!", "prop": "buses",
    },
    8: {
        "office_time": "7:40 ص", "office_caption": "الدكتور بيراجع أسئلة امتحان الشبكات الإلكتروني.",
        "scene": "exam", "scene_time": "8:00 ص",
        "scene_caption": "الامتحان الإلكتروني بلّش، وكل طالب على لابتوبه.",
        "screen": "امتحان الشبكات · الوقت المتبقي 59:12", "door": "قاعة الامتحانات",
        "incident_caption": "الإشارة نزلت على كل الطلاب مرة وحدة… والوقت عم يمشي!", "prop": "ap",
    },
}


# ---------------------------------------------------------------- the films
# Each level is its own short film: its own LOOK (a frame over the whole picture) and its own order of
# BEATS. Beat types (played by web/doctor_character_viewer/src/cutscene.js):
#   title (style)  ·  office  ·  scene (where, cap, place, time)  ·  incident (cap)
#   card (text: an interstitial line)  ·  talk (guest, lines, where, call: on a video call)  ·  brief
# A talk lists DIALOGUE keys (game/script.py); the guest stands beside the doctor in 3D when they
# have a model, otherwise they appear on a call card with their picture.
def _talk(guest: str, level: int, n: int, **extra) -> dict:
    return {"t": "talk", "guest": guest, "lines": [f"cs_l{level}_{i}" for i in range(1, n + 1)], **extra}


FILMS: dict[int, dict] = {
    # 1 · a live lecture that breaks up: flash-cuts and a glitch, like the stream itself
    1: {"look": "live", "beats": [
        {"t": "title", "style": "live", "presents": "🔴 بث مباشر الآن", "kicker": "القضية رقم 1 🎓"},
        {"t": "scene", "cut": "flash"},
        {"t": "incident"},
        _talk("abu_salim", 1, 3, place="قاعة 322أ", time="2:17 م", cut="glitch"),
        {"t": "brief", "cut": "dip", "from": "half", "to": "talk_b", "stamp": "🔴 انقطع البث · افتح الملف"},
    ]},
    # 2 · security-camera footage: slow fades, a high CCTV angle
    2: {"look": "cctv", "beats": [
        {"t": "title", "style": "cctv", "presents": "📼 تسجيل كاميرا المراقبة", "kicker": "CAM 03 · القضية رقم 2"},
        {"t": "scene", "cut": "dip", "from": "high_a", "to": "high_b"},
        {"t": "incident", "from": "high_b", "to": "inc_b"},
        {"t": "card", "text": "بعد ربع ساعة… بمكتب الدكتور", "look": None, "cut": "glitch"},
        _talk("walid", 2, 3, where="office", place="مكتب الدكتور", time="9:25 ص", cut="slide"),
        {"t": "brief", "cut": "dip", "from": "office_a", "to": "talk_b", "stamp": "📼 نهاية التسجيل · CAM 03"},
    ]},
    # 3 · an online meeting: slides like a video call, a profile shot
    3: {"look": None, "beats": [
        {"t": "title", "style": "call", "presents": "🎥 اجتماع أونلاين", "kicker": "القضية رقم 3 📞"},
        {"t": "office", "from": "side_a", "to": "side_b"},
        {"t": "scene", "look": "call", "signal": True, "cut": "slide"},
        {"t": "incident"},
        _talk("dean", 3, 3, call=True, where="office", cut="slide"),
        {"t": "brief", "cut": "iris", "from": "talk_a", "to": "face", "stamp": "📞 انتهت المكالمة"},
    ]},
    # 4 · film noir: iris cuts, low angles, the incident told after the conversation
    4: {"look": "noir", "beats": [
        {"t": "card", "text": "الساعة حداشر بالليل… والمطر ما وقف"},
        {"t": "title", "style": "noir", "presents": "ليلة رصد العلامات", "kicker": "القضية رقم 4 🌙"},
        {"t": "office", "grade": "cool", "from": "low_a", "to": "low_b"},
        _talk("rami", 4, 3, place="مختبر الشبكات", time="11:35 م", cut="iris"),
        {"t": "scene", "cut": "iris"},
        {"t": "incident"},
        {"t": "brief", "keepLook": True, "cut": "iris", "from": "cut_medium", "to": "talk_b", "stamp": "🌙 القضية رقم 4 · مفتوحة"},
    ]},
    # 5 · breaking news: whip-pans and flash-cuts
    5: {"look": "news", "beats": [
        {"t": "title", "style": "news", "presents": "عاجل · TAYF NEWS", "kicker": "القضية رقم 5 🎤"},
        {"t": "scene", "cut": "whip"},
        {"t": "incident"},
        _talk("walid", 5, 3, place="المدرج الكبير", time="11:04 ص", cut="whip"),
        {"t": "brief", "cut": "flash", "from": "cut_wide", "to": "talk_b", "stamp": "📰 نهاية النشرة · التحقيق بلّش"},
    ]},
    # 6 · a horror film: glitches and slow dips, a look from above
    6: {"look": "horror", "beats": [
        {"t": "card", "text": "يقولوا إنو بالمكتبة… في إشي ساكن"},
        {"t": "title", "style": "horror", "presents": "طيف يقدّم", "kicker": "القضية رقم 6 👻"},
        {"t": "scene", "cut": "dip", "from": "high_a", "to": "est_b"},
        _talk("abu_salim", 6, 3, place="مكتبة الجامعة", time="5:40 م", cut="glitch"),
        {"t": "incident"},
        {"t": "brief", "cut": "glitch", "from": "cut_talk", "to": "talk_b", "stamp": "🕯️ مين ساكن بالمكتبة؟"},
    ]},
    # 7 · a live match: whip-pans like a sports broadcast, a low "hero" shot
    7: {"look": "sports", "beats": [
        {"t": "title", "style": "sports", "presents": "⚽ بث مباشر من الملعب", "kicker": "القضية رقم 7 🏟️"},
        {"t": "scene", "cut": "whip", "from": "low_a", "to": "est_b"},
        {"t": "talk", "guest": "commentator", "lines": ["cs_l7_1"], "call": True, "cut": "whip"},
        {"t": "incident"},
        {"t": "talk", "guest": "firas", "lines": ["cs_l7_2", "cs_l7_3", "cs_l7_4"], "place": "ملعب الجامعة", "time": "5:12 م",
         "cut": "slide"},
        {"t": "brief", "cut": "flash", "from": "cut_medium", "to": "talk_b", "stamp": "⚽ نهاية الشوط الأول"},
    ]},
    # 8 · the final exam: a cold open (the crash first, the title after), then the clock
    8: {"look": "countdown", "beats": [
        {"t": "scene", "cut": "dip"},
        {"t": "incident"},
        {"t": "title", "style": "countdown", "presents": "⏱ الامتحان النهائي بلّش", "kicker": "القضية رقم 8 📝"},
        _talk("rami", 8, 3, place="قاعة الامتحانات", time="8:06 ص", cut="glitch"),
        {"t": "brief", "keepLook": True, "cut": "iris", "from": "talk_a", "to": "face", "stamp": "⏱ الوقت عم يمشي!"},
    ]},
}

# a news ticker for the breaking-news film
TICKERS = {5: "عاجل: انقطاع العرض المباشر لمؤتمر الأمن السيبراني أمام 300 ضيف · الإشارة قوية والسبب مجهول · الدكتور محمد رسمي يستدعي المحقق"}

# people who appear in the films but are not suspects
EXTRA_GUESTS = {
    "dean": {"name": "حضرة العميد", "role": "عميد الكلية · على الخط", "color": "#9be8ff", "emoji": "🎓"},
    "commentator": {"name": "المعلّق", "role": "بث المباراة المباشر", "color": "#f2c46d", "emoji": "🎙️"},
}
GUEST_SUSPECT = {"rami": "الشبح", "abu_salim": "الغايب", "walid": "المرتجف", "firas": "الظل"}
_ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIO_DIR = _ROOT / "static" / "doctor_character" / "assets" / "audio"
PICS = _ROOT / "static" / "characters"


def _audio(key: str) -> str:
    return f"assets/audio/{key}.mp3" if (AUDIO_DIR / f"{key}.mp3").exists() else ""


def _guest(key: str) -> dict:
    if key in EXTRA_GUESTS:
        return dict(EXTRA_GUESTS[key])
    p = SUSPECT_PROFILES[GUEST_SUSPECT[key]]
    pic = PICS / f"{key}_bust.png"
    return {"name": p["name"], "role": p["role"], "color": p["color"], "emoji": p["avatar"],
            "photo": f"/app/static/characters/{pic.name}?v={int(pic.stat().st_mtime)}" if pic.exists() else ""}


def film(level_id: int) -> dict:
    """The level's look, its beats with every conversation line resolved (text + clip), and its guests."""
    spec = FILMS.get(level_id, {})
    beats, guests = [], {}
    for beat in spec.get("beats", []):
        b = dict(beat)
        if b["t"] == "talk":
            guests[b["guest"]] = _guest(b["guest"])
            b["lines"] = [{"who": "doctor" if DIALOGUE[k][0] == "doctor" else "guest", "key": k,
                           "text": DIALOGUE[k][1], "audio": _audio(k)} for k in b["lines"]]
        beats.append(b)
    return {"look": spec.get("look"), "beats": beats, "guests": guests, "ticker": TICKERS.get(level_id, "")}


# ---------------------------------------------------------------- the story films (not tied to a level)
# The opening film (once, after START) sets up the story; the closing film plays when every case is
# solved. A beat may carry "set": fields that change for that beat only (another place, another symptom),
# which is how the opening montage jumps between places.
_HALL = {"scene": "hall", "prop": "speaker", "screen": "بث مباشر · محاضرة الشبكات", "door": "322أ", "incident": "noise",
         "scene_time": "2:15 م"}
_LIBRARY = {"scene": "library", "prop": "shelves", "screen": "قاعدة بيانات المكتبة", "door": "مكتبة الجامعة", "incident": "fade",
            "scene_time": "4:40 م"}
STORY_FILMS: dict[str, dict] = {
    "prologue": {
        "title": "مين مخرّب على الدكتور؟", "icon": "📡", "place": "الجامعة · قسم هندسة الشبكات", "time": "هالفصل",
        "office_time": "8:00 ص", "office_caption": "الدكتور محمد رسمي، أستاذ الشبكات اللاسلكية… حياته كلها إشارات وأرقام.",
        "scene_caption": "", "incident_caption": "", **_HALL,
        "beats": [
            {"t": "card", "text": "جامعة وحدة… شبكة وحدة… وحدا عم يخرّب عليها"},
            {"t": "title", "presents": "طيف · TAYF يقدّم", "kicker": "الحكاية 📡"},
            {"t": "office", "gesture": "think"},
            {"t": "scene", "cut": "whip", "set": _HALL, "cap": "محاضرة الشبكات… والبث المباشر شغّال قدام الطلاب.", "place": "قاعة 322أ"},
            {"t": "incident", "set": _HALL, "cap": "وفجأة… الصورة انهارت!"},
            {"t": "scene", "cut": "dip", "set": _LIBRARY, "cap": "وبالمكتبة… النت بيضعف كل يوم شوي شوي.", "place": "مكتبة الجامعة",
             "signal": True},
            {"t": "incident", "set": _LIBRARY, "cap": "والطلاب بلّشوا يحكوا: المكان مسكون!"},
            {"t": "card", "text": "اجتماعات بتنقطع… بث بيرجف… وامتحان على الطريق"},
            {"t": "talk", "guest": "dean", "call": True, "where": "office", "lines": ["cs_pro_1", "cs_pro_2", "cs_pro_3"]},
            {"t": "brief", "label": "إنت المحقق"},
        ],
    },
    "finale": {
        "title": "الشبكة رجعت", "icon": "🏆", "place": "مكتب الدكتور", "time": "آخر الفصل",
        "office_time": "4:30 م", "office_caption": "الدكتور رجع لمكتبه… والشبكة مستقرة لأول مرة من شهور.",
        "scene": "office", "scene_time": "4:30 م", "scene_caption": "", "screen": "", "door": "مكتب الدكتور",
        "incident": "noise", "incident_caption": "", "prop": "",
        "beats": [
            {"t": "card", "text": "ثمان قضايا… أربع جناة… وكلهم انمسكوا"},
            {"t": "title", "presents": "طيف · TAYF يقدّم", "kicker": "الخاتمة 🏆"},
            {"t": "office", "gesture": "celebrate"},
            {"t": "talk", "guest": "dean", "call": True, "where": "office", "lines": ["cs_fin_1", "cs_fin_2"]},
            {"t": "card", "text": "وبعد شوي… حدا دقّ الباب"},
            {"t": "talk", "guest": "rami", "where": "office", "lines": ["cs_fin_3", "cs_fin_4"], "place": "مكتب الدكتور", "time": "4:42 م"},
            {"t": "brief", "label": "شكراً يا محقق"},
        ],
    },
}


def story_payload(kind: str, run_id: str) -> dict:
    """The opening or closing film, in the same shape the viewer plays for a level."""
    spec = dict(STORY_FILMS[kind])
    beats, guests = [], {}
    for beat in spec.pop("beats"):
        b = dict(beat)
        if b["t"] == "talk":
            guests[b["guest"]] = _guest(b["guest"])
            b["lines"] = [{"who": "doctor" if DIALOGUE[k][0] == "doctor" else "guest", "key": k,
                           "text": DIALOGUE[k][1], "audio": _audio(k)} for k in b["lines"]]
        beats.append(b)
    return {"id": f"{run_id}-{kind}", "level": 0, **spec, "look": None, "beats": beats, "guests": guests, "ticker": ""}


def cutscene_payload(level_id: int, run_id: str) -> dict:
    """Everything the viewer needs to play the level's cutscene (JSON-safe)."""
    level = LEVEL_BY_ID[level_id]
    data = CUTSCENES[level_id]
    return {
        "id": f"{run_id}-cut",
        "level": level_id,
        "title": level["title"],
        "icon": level["icon"],
        "place": level["place"],
        "time": level["time"],
        "incident": INCIDENT_BY_SUSPECT[level["culprit"]],
        **data,
        **film(level_id),
    }
