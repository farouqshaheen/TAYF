"""طيف — قصص المستويات ونص الدكتور محمد رسمي لكل احتمال في اللعبة.

Every line has a stable key; ``tools/generate_voice_gemini.py`` turns each key into
``static/doctor_character/assets/audio/<key>.mp3``. Keep keys ASCII.
"""
from __future__ import annotations

SUSPECTS = ("الشبح", "الغايب", "المرتجف", "الظل")
SUSPECT_KEYS = {"الشبح": "ghost", "الغايب": "absent", "المرتجف": "shaky", "الظل": "shadow"}

# Internal ids are the physics phenomena (used by the simulator); players meet them as PEOPLE.
SUSPECT_PROFILES = {
    "الشبح": {
        "name": "رامي", "role": "طالب مهووس بالأجهزة اللاسلكية", "avatar": "🎧", "color": "#B79CFF",
        "emoji": "👻", "english": "Interference", "method": "التشويش على القناة",
        "modus": "دايماً معه سماعة بلوتوث أو هوتسبوت أو جهاز بث على نفس القناة: الضوضاء ترتفع والإشارة تضل قوية.",
        "tell": "SNR ينهار بينما RSSI ثابت والضوضاء ترتفع",
    },
    "الغايب": {
        "name": "أبو سليم", "role": "فني الصيانة", "avatar": "🧰", "color": "#7AA2FF",
        "emoji": "🌑", "english": "Path Loss", "method": "إبعاد الأجهزة",
        "modus": "بينقل الراوترات وبفصل نقاط الوصول وهو بيصلّح: المسافة تكبر فتضعف الإشارة حسب معادلة الفضاء الحر.",
        "tell": "RSSI و SNR ينزلان معاً بقفزة وحدة",
    },
    "المرتجف": {
        "name": "وليد", "role": "مسؤول الأنشطة الطلابية", "avatar": "📣", "color": "#FFC857",
        "emoji": "⚡", "english": "Fast Fading", "method": "الانعكاسات المتحركة",
        "modus": "مراوح وباصات وجماهير بتتحرك حوالين الإشارة: انعكاسات متعددة المسارات بتخليها ترجف بسرعة.",
        "tell": "التذبذب الصافي يتضاعف حول المتوسط",
    },
    "الظل": {
        "name": "م. فراس", "role": "مقاول الإنشاءات", "avatar": "🏗️", "color": "#5ED6C3",
        "emoji": "🌫️", "english": "Slow Fading", "method": "حجب خط الرؤية بالتدريج",
        "modus": "رفوف وشاحنات وحواجز بتتركّب شوي شوي: العائق بيحجب خط الرؤية والمتوسط ينزل بالتدريج.",
        "tell": "ميل سالب ثابت مع الزمن",
    },
}
SUSPECT_NAMES = {sid: profile["name"] for sid, profile in SUSPECT_PROFILES.items()}

# What each culprit gets once caught (shown on the jail scene's record sheet).
SENTENCES = {
    "الشبح": "مصادرة كل السماعات والهوتسبوتات، ومحاضرة إجبارية عن القنوات اللاسلكية 📵",
    "الغايب": "يرجّع كل راوتر لمكانه بإيده، ويحفظ معادلة الفضاء الحر عن ظهر قلب 📏",
    "المرتجف": "ممنوع من المراوح والمسيرات والباصات لآخر الفصل 🚫",
    "الظل": "يشيل كل الحواجز اللي ركّبها، ويتعلّم يحسب خط الرؤية قبل أي مشروع 🧱",
}


def person(suspect_id: str) -> str:
    """Player-facing name of a suspect (the internal id is the physics phenomenon)."""
    return SUSPECT_NAMES.get(suspect_id, suspect_id)


# 8 story levels, each with its own place, culprit, physics and difficulty.
# severity = how strong the incident is (lower = subtler evidence = harder).
LEVELS = (
    {"id": 1, "key": "l1", "icon": "🎓", "title": "انهيار المحاضرة", "place": "قاعة 322أ", "time": "2:00–3:00 م · شعبة 4",
     "freq_mhz": 2400.0, "dist_km": 0.08, "culprit": "الشبح", "severity": 1.0, "tutorial": True,
     "story": "محاضرة الشبكات اللاسلكية للشعبة 4 بقاعة 322أ، والبث المباشر شغّال… ثم سقط الاتصال فجأة."},
    {"id": 2, "key": "l2", "icon": "📡", "title": "الراوتر الهارب", "place": "مختبر الشبكات", "time": "9:00 صباحاً",
     "freq_mhz": 2400.0, "dist_km": 0.06, "culprit": "الغايب", "severity": 1.0, "tutorial": False,
     "story": "طلاب الصفوف الأخيرة بالمختبر خسروا الإشارة مرة وحدة… وضلّت ضعيفة."},
    {"id": 3, "key": "l3", "icon": "📞", "title": "اجتماع القسم الطارئ", "place": "مكتب الدكتور", "time": "1:15 ظهراً",
     "freq_mhz": 5000.0, "dist_km": 0.04, "culprit": "المرتجف", "severity": 0.9, "tutorial": False,
     "story": "اجتماع أونلاين مع العميد انقطع ثلاث مرات في عشر دقائق."},
    {"id": 4, "key": "l4", "icon": "🌙", "title": "ليلة رصد العلامات", "place": "مختبر الشبكات", "time": "11:40 ليلاً",
     "freq_mhz": 2400.0, "dist_km": 0.12, "culprit": "الظل", "severity": 0.9, "tutorial": False,
     "story": "آخر ليلة لرصد العلامات… والإنترنت يذبل شوي شوي حتى توقف تماماً."},
    {"id": 5, "key": "l5", "icon": "🎤", "title": "مؤتمر الأمن السيبراني", "place": "المدرج الكبير", "time": "11:00 صباحاً",
     "freq_mhz": 2400.0, "dist_km": 0.10, "culprit": "الشبح", "severity": 0.85, "tutorial": False,
     "story": "العرض المباشر للمؤتمر يقطّع قدام 300 ضيف… مع إنو الراوتر قريب."},
    {"id": 6, "key": "l6", "icon": "📚", "title": "سر المكتبة", "place": "مكتبة الجامعة", "time": "2:30 عصراً",
     "freq_mhz": 5000.0, "dist_km": 0.07, "culprit": "الظل", "severity": 0.8, "tutorial": False,
     "story": "كل يوم الإنترنت بالمكتبة بيضعف بالتدريج… والطلاب بقولوا المكان مسكون!"},
    {"id": 7, "key": "l7", "icon": "🏟️", "title": "البث من الملعب", "place": "ملعب الجامعة", "time": "5:00 مساءً",
     "freq_mhz": 2400.0, "dist_km": 0.15, "culprit": "المرتجف", "severity": 0.75, "tutorial": False,
     "story": "بث مباراة الجامعة يرجف ويتقطّع… والكاميرا ما تحركت من مكانها."},
    {"id": 8, "key": "l8", "icon": "📝", "title": "الامتحان النهائي", "place": "قاعة الامتحانات", "time": "8:00 صباحاً",
     "freq_mhz": 5000.0, "dist_km": 0.05, "culprit": "الغايب", "severity": 0.7, "tutorial": False,
     "story": "امتحان الشبكات الإلكتروني بلّش… والإشارة نزلت على كل الطلاب. القضية الأخيرة والأصعب."},
)
LEVEL_BY_ID = {level["id"]: level for level in LEVELS}

LINES: dict[str, str] = {
    # ---------- game flow ----------
    "game_welcome": "أهلاً فيك يا محقق! أنا الدكتور محمد رسمي، وفي حدا عم يخرّب على شبكتي. قدامك ثمان قضايا، كل وحدة أصعب من اللي قبلها. يلا نبلّش!",
    "game_over": "خلصت المحاولات بهالقضية يا محقق. الجاني هرب هالمرة، بس ولا يهمك: ارجع للأدلة وجرّب كمان مرة!",
    "campaign_won": "ما شاء الله عليك! حلّيت الثمان قضايا وأنقذت شبكتي. من اليوم إنت كبير محققي طيف!",
    # ---------- level briefings ----------
    "brief_l1": "كنت بنص محاضرة الشعبة الرابعة بقاعة ثلاثمية واثنين وعشرين أ، والبث المباشر شغّال، وفجأة الإشارة انهارت قدام الطلاب كلهم! في حدا مخرّب علي. بدي إياك تكتشف مين.",
    "brief_l2": "يا محقق، بمختبر الشبكات الطلاب بالصفوف الأخيرة صاروا يشتكوا: النت ضعف مرة وحدة وضل ضعيف. في حدا لعب بالمختبر، وبدي أعرف مين.",
    "brief_l3": "اجتماع القسم الطارئ انقطع ثلاث مرات! العميد كان يحكي وأنا ما بسمع غير تقطيع. هالمرة بدي الجاني بالاسم.",
    "brief_l4": "الساعة حداشر بالليل وأنا برصد العلامات، والنت بلّش يتعب شوي شوي لحد ما وقف. إذا ما انرصدت العلامات بكرا، المسؤولية عليك يا محقق!",
    "brief_l5": "بنص مؤتمر الأمن السيبراني، العرض المباشر صار يقطّع قدام الضيوف! والغريب إنو الراوتر قريب والإشارة مبيّنة قوية. شو اللي صار؟",
    "brief_l6": "بمكتبة الجامعة، الإنترنت كل يوم بيضعف شوي شوي من الظهر لحد المسا. الطلاب بقولوا المكان مسكون! بدي تفسير علمي.",
    "brief_l7": "بث مباراة الجامعة المباشر صار يرجف ويتقطّع، مع إنو الكاميرا ما تحركت من مكانها. حلّها قبل الشوط الثاني!",
    "brief_l8": "آخر قضية وأصعبها: امتحان الشبكات الإلكتروني بلّش، والإشارة نزلت على كل الطلاب! الآثار خفيفة هالمرة، فركّز منيح يا محقق.",
    # ---------- level reveals (end with the catchphrase) ----------
    "reveal_l1": "برافو! الجاني هو رامي. كان قاعد بآخر القاعة مشغّل سماعة بلوتوث وراوتر جيب على نفس القناة. الإشارة ضلّت قوية، بس الضوضاء غرّقت البث! وأخيراً مسكته لهالمجرم!",
    "reveal_l2": "برافو! الجاني هو أبو سليم. شال الراوتر لآخر المختبر عشان ينظّف مكانه ونسي يرجعه. المسافة زادت، والخسارة زادت معها حسب معادلة الفضاء الحر! وأخيراً مسكته لهالمجرم!",
    "reveal_l3": "صح عليك! الجاني هو وليد. جابلي مروحة معدنية ضخمة هدية من الأنشطة، وكل لفة بتعكس الإشارة بزاوية جديدة. تلاشي سريع بامتياز! وأخيراً مسكته لهالمجرم!",
    "reveal_l4": "أحسنت! الجاني هو المهندس فراس. صفّ شاحنة المعدات قدام شباك المختبر شوي شوي، وسكّر خط الرؤية مع الوقت! وأخيراً مسكته لهالمجرم!",
    "reveal_l5": "صح عليك! الجاني هو رامي مرة ثانية. شغّل بث مباشر من خمس تلفونات وهوتسبوت على نفس قناة المؤتمر، والضوضاء غطّت على كل اشي! وأخيراً مسكته لهالمجرم!",
    "reveal_l6": "أحسنت! الجاني هو المهندس فراس. كان يركّب رفوف معدنية جديدة بالمكتبة صف ورا صف، وكل رف بيحجب خط الرؤية أكثر! وأخيراً مسكته لهالمجرم!",
    "reveal_l7": "أحسنت! الجاني هو وليد. نظّم مسيرة باصات المشجعين حوالين الملعب، والانعكاسات من كل جهة خلّت الإشارة ترجف! وأخيراً مسكته لهالمجرم!",
    "reveal_l8": "ما شاء الله! الجاني هو أبو سليم. فصل نقطة الوصول القريبة عشان يصلّح فيشها، فكل اللابتوبات صارت تتصل بنقطة بعيدة بآخر المبنى! وأخيراً مسكته لهالمجرم!",
    # ---------- clues ----------
    "clue_rssi": "هاد نبض الإشارة، يعني القدرة اللي واصلة للمستقبل. شوف إذا نزل، وكيف نزل: فجأة ولا شوي شوي؟",
    "clue_snr": "الـ SNR هو الفرق بين الإشارة والضوضاء. إذا نزل والإشارة ثابتة، في حدا عم يزعّق على القناة.",
    "clue_noise": "هاي أرضية الضوضاء. إذا ارتفعت، معناها في مصدر تشويش غريب دخل على الخط.",
    "clue_fluct": "هون شلت الاتجاه العام وضل التذبذب الصافي. إذا صارت الإشارة ترجف بعنف، فكّر بالانعكاسات.",
    # after the last of the seven clues (3 s after its own explanation ends)
    "all_clues": "شو يا محقق؟ هالمجرم أكل راسك! شايفك مرّيت على الأدلة السبعة كلها، وأتوقع صار عندك إجابة واضحة. يلا عالطاولة، وورّيني مين الجاني!",
    "clue_slope": "الميل بيحكيلك القصة كاملة: انحدار تدريجي ثابت غير عن قفزة وحدة.",
    "clue_packets": "الحزم المفقودة هي اللي حسّيت فيها أنا. بس انتبه، كل المشتبهين ممكن يسببوها.",
    "clue_qpsk": "هاي كوكبة QPSK. كل ما تفرفطت النقاط عن أماكنها، كل ما زادت أخطاء البتات.",
    # ---------- hints (one per real culprit) ----------
    "hint_ghost": "تلميح مني: قارن بين RSSI و SNR. واحد فيهم بيكذب عليك.",
    "hint_absent": "تلميح: الإشارة نزلت مرة وحدة وضلّت تحت. شو بيصير لما المسافة تكبر؟",
    "hint_shaky": "تلميح: المتوسط مش هو القصة. شوف الرجفة.",
    "hint_shadow": "تلميح: شوف الخط من أوله لآخره. في اشي عم ينزل شوي شوي.",
    # ---------- wrong accusation (one per accused suspect) ----------
    "wrong_ghost": "رامي؟ لا يا محقق! رامي أسلوبه التشويش: لو كان هو، كانت الضوضاء ارتفعت والـ RSSI ضل ثابت. ارجع للأدلة.",
    "wrong_absent": "أبو سليم؟ مش هو! لو أبو سليم بعّد الأجهزة، كان RSSI و SNR نزلوا مع بعض بقفزة واضحة.",
    "wrong_shaky": "وليد؟ ما أظن! وليد بيعمل انعكاسات بتخلّي الإشارة ترجف بعنف حوالين متوسطها، وهاد مش اللي شايفينه.",
    "wrong_shadow": "المهندس فراس؟ لا! عوائق فراس بتخلّي الإشارة تنزل بالتدريج وبميل ثابت. دقق بالميل مرة ثانية.",
    # ---------- free lab ----------
    "lab_welcome": "أهلاً فيك بالمختبر الحر. هون إنت بتتحكم بكل اشي: التردد، المسافة، والمشتبه. جرّب وشوف شو بيصير.",
    "lab_verdict_ghost": "حسب الأدلة، المتهم هو رامي: الضوضاء ارتفعت والإشارة ضلّت قوية.",
    "lab_verdict_absent": "حسب الأدلة، المتهم هو أبو سليم: الإشارة ضعفت لأن المسافة كبرت.",
    "lab_verdict_shaky": "حسب الأدلة، المتهم هو وليد: الإشارة عم ترجف من الانعكاسات.",
    "lab_verdict_shadow": "حسب الأدلة، المتهم هو المهندس فراس: في عائق عم يحجب الإشارة بالتدريج.",
    "lab_verdict_normal": "الرابط سليم يا محقق، ما في ولا دليل على حادث. ارفع شدة الحادث وخلّينا نشوف مين بيظهر!",
    # ---------- the signal lessons (ui/lessons.html): five steps each, the doctor teaching ----------
    "lessons_first": "يا محقق، قبل ما تبلّش التحقيق لازم تكون فاهم الظواهر الأربعة: الفقد بالمسار، والتداخل، والتلاشي السريع، والتلاشي البطيء. فوت على دروس الإشارة أول، وبعدها الأدلة رح تحكيلك كل إشي.",
    "lesson_path_loss_1": "الراوتر بيبعث الإشارة بكل الاتجاهات، زي الحجر لما يوقع بالمي: موجة على شكل كرة بتكبر وبتكبر.",
    "lesson_path_loss_2": "نفس الطاقة لازم تتوزّع على سطح كرة، مساحته أربعة باي دي تربيع. يعني كل ما تبعد، كل متر مربع بياخد طاقة أقل.",
    "lesson_path_loss_3": "هاي معادلة فريس للفضاء الحر: الإشارة اللي بتوصل بتنقص مع مربع المسافة، وكمان مع مربع التردد. وبالديسيبل بتصير جمع بسيط.",
    "lesson_path_loss_4": "جرّب بنفسك وحرّك المسافة. كل ما تضاعف المسافة، الإشارة بتخسر ستة ديسيبل. وهيك أبو سليم لما بعّد الراوتر، الإشارة نزلت مرة وحدة.",
    "lesson_path_loss_5": "وبالأدلة: قوة الإشارة وجودتها نزلوا مع بعض بقفزة وحدة، والضوضاء ما تغيرت. هاي بصمة الفقد بالمسار.",
    "lesson_interference_1": "عنا الإشارة اللي بدنا إياها من الراوتر للابتوب. وفي دايماً شوية ضوضاء طبيعية، زي الوشوشة بالخلفية.",
    "lesson_interference_2": "هلّق جهاز ثاني، سماعة بلوتوث أو هوتسبوت، بيبث على نفس القناة. هاد اسمه التداخل: كأنه في حدا بيصرّخ فوق الحكي.",
    "lesson_interference_3": "المهم مش قديش الإشارة قوية، المهم نسبتها للي فوقها: نسبة الإشارة للتداخل والضوضاء. وقانون شانون بيحكيلنا قديش بيانات بتقدر تمرّق.",
    "lesson_interference_4": "جرّب وزيد قوة جهاز التشويش. شوف قوة الإشارة ما تحركت! بس النسبة انهارت، والسرعة نزلت معها.",
    "lesson_interference_5": "وهاي بالزبط بصمة رامي: الإشارة قوية والضوضاء طالعة، فالبث بيوقع.",
    "lesson_fast_fading_1": "الإشارة ما بتمشي بخط واحد. بتنعكس عن الحيطان والمراوح والباصات، وبتوصل للمستقبل من كذا طريق بنفس اللحظة.",
    "lesson_fast_fading_2": "كل نسخة بتوصل بطور مختلف. مرات بيقوّوا بعض، ومرات بيلغوا بعض. شوف الأسهم كيف بتنجمع.",
    "lesson_fast_fading_3": "ولما الأشياء اللي بتعكس بتتحرك، الطور بيتغير بسرعة: هاد انزياح دوبلر. والإشارة بتصير ترجف بسرعة حوالين متوسطها.",
    "lesson_fast_fading_4": "جرّب وزيد سرعة الحركة. شوف كيف الرجفة بتصير أسرع، وزمن التماسك بيقصر.",
    "lesson_fast_fading_5": "بصمة وليد: المتوسط تقريباً ثابت، بس التذبذب حوالين المتوسط تضاعف. مراوح ومسيّرات وباصات بتتحرك.",
    "lesson_slow_fading_1": "بين المرسل والمستقبل في خط رؤية. هلّق تخيّل رفوف أو شاحنة أو حيطان بتنحط بالنص، وحدة ورا وحدة.",
    "lesson_slow_fading_2": "كل عائق بياكل من الإشارة كم ديسيبل. هاد اسمه التظليل، وتأثيره بيتغير ببطء مع الوقت والمكان.",
    "lesson_slow_fading_3": "النموذج اللوغاريتمي: الفقد بيزيد مع المسافة بأُس اسمه إن، وفوقه متغير عشوائي بيمثّل العوائق. بالفضاء الحر إن بتساوي اثنين، وجوّا المباني من ثلاثة لأربعة.",
    "lesson_slow_fading_4": "جرّب وزيد عدد العوائق. الإشارة بتنزل خطوة خطوة، مش قفزة وحدة ومش رجفة.",
    "lesson_slow_fading_5": "بصمة فراس: ميل سالب ثابت مع الوقت. الإشارة بتذبل شوي شوي لحد ما تنقطع.",
}

# ---------------------------------------------------------------- cutscene conversations
# Every film has a short conversation between the doctor and someone at the scene. The person is
# never shown to be the culprit (some are innocent suspects, one is the culprit acting innocent),
# so a film gives honest symptoms but never the answer. key: (speaker, text, voice style)
# speakers: "doctor" or a guest key (rami, abu_salim, walid, firas, dean, commentator).
DIALOGUE: dict[str, tuple[str, str, str]] = {
    # 1 · lecture hall, live stream: the maintenance man runs in
    "cs_l1_1": ("abu_salim", "دكتور! سمعت إنو البث وقع. والله ما لمست ولا كبل اليوم، أنا كنت بالطابق الثاني!",
                "out of breath, defensive, a kind older working man"),
    "cs_l1_2": ("doctor", "ولا يهمك يا أبو سليم، ما حدا اتّهمك. بس الغريب إنو الإشارة ضلّت مليانة… والصورة انهارت.",
                "calm, reassuring, then puzzled"),
    "cs_l1_3": ("abu_salim", "إشارة مليانة وما في بث؟ والله هاي أول مرة بسمع فيها!", "surprised, scratching his head"),
    # 2 · the lab on CCTV, then the doctor's office: the activities officer brings complaints
    "cs_l2_1": ("walid", "دكتور، عشرين طالب اشتكوا! الصفوف الأخيرة ما عندها نت أبداً.", "hurried, organised, a bit stressed"),
    "cs_l2_2": ("doctor", "وقع مرة وحدة وضلّ ضعيف؟ ولا بيروح وبيرجع؟", "focused, asking a precise question"),
    "cs_l2_3": ("walid", "مرة وحدة يا دكتور! وبعدها ولا تحسّن ولا شي.", "certain, slightly frustrated"),
    # 3 · the department meeting, on a video call with the dean
    "cs_l3_1": ("dean", "دكتور محمد؟ … دكتور، صوتك عم يقطّع. بتسمعني؟", "formal, a little impatient, on a bad call"),
    "cs_l3_2": ("doctor", "بسمعك يا حضرة العميد، بس الصورة عم ترجف… لحظة لحظة!", "embarrassed, trying to fix it"),
    "cs_l3_3": ("dean", "خلص يا دكتور، منكمّل بعدين. بس هاي ثالث مرة اليوم!", "displeased, cutting the meeting short"),
    # 4 · grade night, rain: a student is still in the lab
    "cs_l4_1": ("rami", "مسا الخير دكتور… أنا بس قاعد بخلّص مشروع التخرج، والله ما بعمل إشي.", "tired, a bit caught off guard, honest"),
    "cs_l4_2": ("doctor", "بهالوقت يا رامي؟ طيب… لاحظت إشي غريب بالنت الليلة؟", "suspicious but kind, late at night"),
    "cs_l4_3": ("rami", "آه! النت عم يذبل شوي شوي من ساعة، كأنو حدا عم يطفّيه بالتدريج.", "thoughtful, describing what he saw"),
    # 5 · the conference, breaking news: the organiser panics
    "cs_l5_1": ("walid", "دكتور، ثلاثمية ضيف عم يستنوا! أنا رتّبت كل إشي، والراوتر جنب المنصة!", "panicking, fast"),
    "cs_l5_2": ("doctor", "شايف يا وليد؟ الإشارة قوية… ومع هيك العرض عم يقطّع.", "calm, analytical, pointing at the screen"),
    "cs_l5_3": ("walid", "يعني المشكلة مش بالراوتر؟ طيب وين؟!", "confused, desperate"),
    # 6 · the library at dusk, horror: the maintenance man is scared
    "cs_l6_1": ("abu_salim", "دكتور، أنا بشتغل هون من عشرين سنة… المكتبة صارت مسكونة، والله سمعت أصوات!",
                "whispering, genuinely scared"),
    "cs_l6_2": ("doctor", "مسكونة يا أبو سليم؟ الأشباح ما بتضعّف الواي فاي. في تفسير علمي، وبدنا نلاقيه.",
                "amused, warm, a small chuckle"),
    "cs_l6_3": ("abu_salim", "الله يسمع منك… بس من الظهر للمسا النت بيموت شوي شوي.", "unconvinced, worried"),
    # 7 · the stadium, sports broadcast: the commentator, then the contractor on site
    "cs_l7_1": ("commentator", "يا سلام! هجمة خطيرة على المرمى… لحظة يا جماعة، الصورة عم ترجف! وين البث؟!",
                "energetic sports commentator, shouting, then confused"),
    "cs_l7_2": ("firas", "دكتور، أنا مقاول التجديدات هون. الكاميرا ثابتة، ما حدا قرّب عليها، شفتها بعيوني.",
                "serious, confident, a practical engineer"),
    "cs_l7_3": ("doctor", "ثابتة والبث بيرجف؟ يعني إشي حوالين الإشارة عم يتغيّر بسرعة… مش الكاميرا.", "thinking aloud, sharp"),
    "cs_l7_4": ("firas", "المهم يرجع البث قبل الشوط الثاني يا دكتور، الجمهور ما برحم.", "pressing, practical"),
    # 8 · the final exam, countdown: a student whispers
    "cs_l8_1": ("rami", "دكتور! الامتحان علّق عندي وعند كل اللي حواليّ… والوقت عم يمشي!", "whispering urgently, stressed"),
    "cs_l8_2": ("doctor", "ولا حرف زيادة يا رامي، ارجع على كرسيك. الوقت رح ينضاف للكل.", "firm teacher in an exam hall, low voice"),
    "cs_l8_3": ("rami", "حاضر دكتور… بس والله مش أنا هالمرة!", "nervous half-laugh, defensive"),
    # the opening film: the dean calls, the sabotage is everywhere
    "cs_pro_1": ("dean", "دكتور محمد، هاي مش صدفة. المحاضرات، الاجتماعات، المكتبة… كل إشي بيعلق!",
                 "formal, worried, building pressure"),
    "cs_pro_2": ("doctor", "عارف يا حضرة العميد. والأرقام بتحكي إنو في حدا عم يخرّب، مش عطل عادي.",
                 "serious, determined"),
    "cs_pro_3": ("dean", "بدي اسمه قبل آخر الفصل يا دكتور. جيب أحسن محقق عندك.", "firm, ending the call"),
    # the closing film: every case solved, the doctor back in his office
    "cs_fin_1": ("dean", "دكتور! ولا انقطاع من أسبوع كامل. شو السر؟", "delighted, surprised"),
    "cs_fin_2": ("doctor", "السر مش عندي يا حضرة العميد… السر عند المحقق.", "proud, warm, a small smile"),
    "cs_fin_3": ("rami", "دكتور… جيت أعتذر. وعد ما بعيدها، والسماعات صارت بالدرج!", "embarrassed, sincere, a little funny"),
    "cs_fin_4": ("doctor", "مقبولة يا رامي… بس محاضرة بكرا بالصف الأول!", "amused, fatherly, laughing a little"),
}
LINES.update({key: text for key, (_who, text, _style) in DIALOGUE.items()})

CATCHPHRASE = "وأخيراً مسكته لهالمجرم!"

# Doctor body language for each family of lines (consumed by the 3D viewer).
GESTURES = {
    "game_welcome": "wave", "brief": "think", "clue": "explain", "hint": "think",
    "wrong": "shake", "reveal": "celebrate", "game_over": "shake", "campaign_won": "celebrate",
    "lab_welcome": "wave", "lab_verdict": "present", "all_clues": "present",
    "lessons_first": "present", "lesson": "explain",
}


def gesture_for(key: str) -> str:
    for prefix, gesture in GESTURES.items():
        if key == prefix or key.startswith(prefix + "_"):
            return gesture
    return "explain"


def line(key: str) -> str:
    return LINES[key]
