"""طيف — المشاهد السينمائية (Cutscenes) لكل مستوى.

Every cutscene follows the same beats, played by the 3D viewer:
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

from game.script import LEVEL_BY_ID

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
    }
