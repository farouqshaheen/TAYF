"""طيف — شاشة اللعبة: «مين مخرّب على الدكتور محمد رسمي؟» بنظام المستويات."""
from __future__ import annotations

from html import escape

import streamlit as st

from components.doctor import doctor_stage
from game import engine
from game.cutscenes import cutscene_payload
from game.script import CATCHPHRASE, LEVELS, LINES, SUSPECT_PROFILES, person
from ui.desk import render_desk
from ui.jail import render_jail
from ui.theme import confetti_html, section
from visualization.clue_charts import CHARTS

DOCTOR_HEIGHT = 600
PLOT_CONFIG = {"displayModeBar": False, "displaylogo": False}


# ---------------------------------------------------------------- state
def progress() -> engine.Progress:
    if "progress" not in st.session_state:
        st.session_state["progress"] = engine.Progress()
    return st.session_state["progress"]


def _run() -> engine.LevelRun | None:
    return st.session_state.get("run")


def _play(level_id: int) -> None:
    st.session_state["run"] = engine.start_level(progress(), level_id)


def _to_map() -> None:
    st.session_state["run"] = None


def _begin() -> None:
    engine.start_investigation(_run())


def _skip_cutscene() -> None:
    engine.finish_cutscene(_run())


def _replay_cutscene() -> None:
    run = _run()
    run.status = "cutscene"
    st.session_state["cut_round"] = st.session_state.get("cut_round", 0) + 1


def _unlock(clue: str) -> None:
    engine.unlock_clue(_run(), clue)


def _hint() -> None:
    engine.use_hint(_run())


def _accuse(suspect: str) -> None:
    result = engine.accuse(_run(), suspect, progress())
    st.session_state["flash"] = {"wrong": f"❌ {person(suspect)} بريء! خسرت قلباً ❤️", "lost": "💀 خلصت المحاولات بهالقضية",
                                 "correct": f"🎯 أمسكت بـ{person(suspect)}!"}.get(result)


def stars_html(n: int, total: int = 3) -> str:
    return "".join('<span class="st on">★</span>' if i < n else '<span class="st">★</span>' for i in range(total))


# ---------------------------------------------------------------- pieces
def _doctor(text: str, key: str, gesture: str, serial: str, cutscene: dict | None = None):
    # Stay silent while the opening film is on screen; he greets normally afterwards.
    return doctor_stage(text=text, line_key=key, gesture=gesture, serial=serial, height=DOCTOR_HEIGHT,
                        key="doctor_game", cutscene=cutscene, autoplay=not st.session_state.get("intro_active", False))


def _hud(run: engine.LevelRun) -> None:
    lv = run.level
    diff, dot = engine.difficulty_label(lv["severity"])
    hearts = "❤️" * run.hearts + "🖤" * (engine.START_HEARTS - run.hearts)
    steps = "".join(f'<i class="{"done" if level["id"] < lv["id"] else ("now" if level["id"] == lv["id"] else "")}"></i>' for level in LEVELS)
    st.markdown(
        f'''<div class="hud">
          <div class="hud-case"><div class="num">{lv["icon"]}</div><div><b>المستوى {lv["id"]} · {escape(lv["title"])}</b>
          <span>{escape(lv["place"])} · {escape(lv["time"])} · {dot} {diff}</span></div></div>
          <div class="hud-steps" title="تقدّمك بالمستويات">{steps}</div>
          <div class="hud-stats">
            <div class="stat"><small>المحاولات</small><b class="hearts">{hearts}</b></div>
            <div class="stat gold"><small>نقاط القضية</small><b>{run.live_points if run.status != "solved" else run.points}</b></div>
            <div class="stat"><small>الأدلة</small><b>{len(run.unlocked)}/{len(engine.CLUES)}</b></div>
          </div>
        </div>''',
        unsafe_allow_html=True,
    )


def _board(run: engine.LevelRun, df) -> None:
    """The matching board: each opened clue answers a yes/no sign; suspects whose method disagrees are struck out."""
    section("لوحة المطابقة", "MATCH BOARD")
    b = engine.match_board(run, df)
    yes_no = lambda v: "نعم" if v else "لا"  # noqa: E731
    head = '<div class="bq">العَرَض (من الأدلة)</div><div class="ba">شو بيقول الدليل؟</div>' + "".join(
        f'<div class="bs" style="--accent:{SUSPECT_PROFILES[n]["color"]}"><span>{SUSPECT_PROFILES[n]["avatar"]}</span>'
        f'{escape(SUSPECT_PROFILES[n]["name"])}</div>' for n in engine.EXPECTED)
    rows = ""
    for clue, question in engine.SIGNS.items():
        title, icon, _ = engine.CLUES[clue]
        if clue in b["seen"]:
            ans = f'<div class="ba on {"y" if b["seen"][clue] else "n"}">{yes_no(b["seen"][clue])}</div>'
        else:
            ans = f'<div class="ba lock">🔒 افتح «{escape(title)}»</div>'
        cells = ""
        for n, expect in engine.EXPECTED.items():
            if clue in b["seen"]:
                cls = "ok" if expect[clue] == b["seen"][clue] else "bad"
                mark = "✔" if cls == "ok" else "✖"
            else:
                cls, mark = "", ""
            cells += f'<div class="bc {cls}"><small>بصمته: {yes_no(expect[clue])}</small><b>{mark}</b></div>'
        rows += f'<div class="bq">{icon} {escape(question)}</div>{ans}{cells}'
    foot = '<div class="bq"></div><div class="ba"></div>'
    for n, r in b["rows"].items():
        out = r["against"] > 0 or n in run.wrong
        state = "مستبعَد" if out else ("🎯 هو الوحيد الباقي!" if b["solved_by_board"] and n in b["alive"] else "لسّا مشتبه")
        foot += f'<div class="bf {"out" if out else ("win" if b["solved_by_board"] and n in b["alive"] else "")}">{state}</div>'
    if not b["opened"]:
        note = "افتح أي دليل من الأربعة (الضوضاء، التذبذب، الميل، أو RSSI المجاني) وشوف مين بينشطب."
    elif b["solved_by_board"]:
        note = f'الأدلة المفتوحة بتستبعد الكل إلا <b>{escape(SUSPECT_PROFILES[b["alive"][0]]["name"])}</b>. روح على الطاولة وختّم ملفه!'
    else:
        note = f'لسّا في {len(b["alive"])} مشتبهين ما تعارضت بصمتهم مع الأدلة: افتح دليل ثاني لتفرّق بينهم.'
    st.markdown(f'<div class="board"><div class="grid">{head}{rows}{foot}</div><div class="bnote">💡 {note}</div></div>',
                unsafe_allow_html=True)


def _lineup(run: engine.LevelRun) -> None:
    section("غرفة الاتهام", "THE DESK")
    if run.status == "investigating":
        st.caption("ملفات المشتبهين قدامك على الطاولة: افتح الملف، اقرأ بصمته، وختّم عليه لما تكون متأكد. "
                   "الاتهام الغلط بكلّفك قلب و100 نقطة.")
    render_desk(run, _accuse)


def _notebook(run: engine.LevelRun, df) -> None:
    st.markdown('<div class="kicker">دفتر المحقق</div><h3 style="margin:.2rem 0 .6rem">افتح الأدلة وقارن 🔍</h3>', unsafe_allow_html=True)
    if run.level.get("tutorial"):
        st.markdown('<div class="tip">💡 <b>أول قضية؟</b> كل دليل بتفتحه بيعبّي <b>لوحة المطابقة</b> تحت: '
                    'المشتبه اللي بصمته بتعارض الأدلة بينشطب ❌، واللي بيضل لحاله هو الجاني. جرّب <b>الضوضاء</b> 🔊 أول.</div>',
                    unsafe_allow_html=True)
    keys = list(engine.CLUES)
    for row in range(0, len(keys), 2):
        cols = st.columns(2, gap="small")
        for col, clue in zip(cols, keys[row:row + 2]):
            title, icon, cost = engine.CLUES[clue]
            opened = clue in run.unlocked
            with col:
                body = (escape(engine.clue_reading(clue, df)) + f'<span class="mean">← {escape(engine.clue_meaning(clue, df))}</span>'
                        if opened else "دليل مقفل — افتحه لتشوف القراءة والمخطط.")
                cost_txt = "✓ مفتوح" if opened else ("مجاني" if cost == 0 else f"−{cost} نقطة")
                st.markdown(
                    f'<div class="clue {"open" if opened else ""}"><div class="h"><span class="ic">{icon}</span>{escape(title)}'
                    f'<span class="cost">{cost_txt}</span></div><p>{body}</p></div>',
                    unsafe_allow_html=True,
                )
                if not opened:
                    st.button(f"افتح {icon}", key=f"unlock_{clue}", on_click=_unlock, args=(clue,), width="stretch")
    st.write("")
    st.button("💡 اطلب تلميح من الدكتور (−60)" if not run.hint_used else "💡 استخدمت التلميح",
              key="hint", on_click=_hint, disabled=run.hint_used, width="stretch")


def _evidence_charts(run: engine.LevelRun, df) -> None:
    section("لوحة الأدلة", "EVIDENCE")
    opened = [c for c in engine.CLUES if c in run.unlocked]
    for row in range(0, len(opened), 2):
        cols = st.columns(2, gap="medium")
        for col, clue in zip(cols, opened[row:row + 2]):
            with col:
                st.plotly_chart(CHARTS[clue](df), config=PLOT_CONFIG, width="stretch", key=f"chart_{run.level['key']}_{clue}")


# ---------------------------------------------------------------- screens
def _level_map() -> None:
    prog = progress()
    title, icon = engine.rank_for(prog.total_stars)
    if prog.all_solved and not prog.finale_seen:
        line_key, serial = "campaign_won", "finale"
    else:
        line_key, serial = "game_welcome", "welcome"
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        _doctor(LINES[line_key], line_key, "celebrate" if line_key == "campaign_won" else "wave", serial)
    with right:
        banner = confetti_html(50) if prog.all_solved else ""
        st.markdown(
            f'''<div class="panel intro">{banner}
              <div class="kicker">TAYF · WIRELESS FORENSICS GAME</div>
              <div class="title-xl">مين <span class="gold">مخرّب</span> على شبكة<br>الدكتور محمد رسمي؟</div>
              <p class="lead">ثمان قضايا، كل وحدة إلها قصة ومكان وجاني مختلف، وكل مستوى أصعب من اللي قبله.
              افتح الأدلة، قارن، واتّهم الجاني الصح لتفتح المستوى اللي بعده.</p>
              <div class="map-stats">
                <div><small>النجوم</small><b>⭐ {prog.total_stars}/{engine.MAX_STARS}</b></div>
                <div><small>القضايا المحلولة</small><b>{prog.solved}/{len(LEVELS)}</b></div>
                <div><small>رتبتك</small><b>{icon} {title}</b></div>
              </div>
            </div>''',
            unsafe_allow_html=True,
        )
        st.write("")
        nxt = prog.next_level
        if nxt:
            lv = next(level for level in LEVELS if level["id"] == nxt)
            label = "🎮 ابدأ من المستوى الأول" if nxt == 1 else f"▶ كمّل: المستوى {nxt} · {lv['title']}"
            st.button(label, key="continue", type="primary", on_click=_play, args=(nxt,), width="stretch")
        else:
            st.markdown('<div class="tip">🏆 حلّيت كل القضايا! بتقدر تعيد أي مستوى لتجمع ⭐⭐⭐.</div>', unsafe_allow_html=True)
            prog.finale_seen = True

    section("خريطة القضايا", "LEVELS")
    for row in range(0, len(LEVELS), 4):
        cols = st.columns(4, gap="small")
        for col, lv in zip(cols, LEVELS[row:row + 4]):
            with col:
                unlocked = prog.is_unlocked(lv["id"])
                got = prog.stars.get(lv["id"], 0)
                diff, dot = engine.difficulty_label(lv["severity"])
                state = "done" if got else ("open" if unlocked else "locked")
                story = escape(lv["story"]) if unlocked else "🔒 حلّ القضية اللي قبلها لتفتح هالملف."
                st.markdown(
                    f'''<div class="level {state}"><div class="lv-top"><span class="lv-num">المستوى {lv["id"]}</span>
                    <span class="lv-diff">{dot} {diff}</span></div>
                    <div class="lv-icon">{lv["icon"] if unlocked else "🔒"}</div>
                    <b>{escape(lv["title"])}</b><div class="lv-place">📍 {escape(lv["place"])}</div>
                    <p>{story}</p><div class="lv-stars">{stars_html(got)}</div></div>''',
                    unsafe_allow_html=True,
                )
                label = "🔁 أعد اللعب" if got else ("▶ العب" if unlocked else "🔒 مقفل")
                st.button(label, key=f"play_{lv['id']}", on_click=_play, args=(lv["id"],), disabled=not unlocked,
                          type="primary" if (unlocked and not got) else "secondary", width="stretch")


def _briefing(run: engine.LevelRun) -> None:
    lv = run.level
    st.markdown(
        f'''<div class="casefile">
          <div class="icon">{lv["icon"]}</div>
          <div class="kicker">ملف القضية · المستوى {lv["id"]}</div>
          <h2>{escape(lv["title"])}</h2>
          <div class="meta"><span class="chip">📍 {escape(lv["place"])}</span><span class="chip">🕒 {escape(lv["time"])}</span>
          <span class="chip">📡 {lv["freq_mhz"]:,.0f} MHz</span><span class="chip">📏 {lv["dist_km"] * 1000:.0f} m</span></div>
          <p class="lead">{escape(lv["story"])}</p>
          <div class="divider"></div>
          <p class="lead" style="color:var(--text)">“{escape(LINES[f"brief_{lv['key']}"])}”</p>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("🔍 افتح مسرح الجريمة", key="begin", type="primary", on_click=_begin, width="stretch")
    c1, c2 = st.columns(2)
    c1.button("🎬 أعد المشهد", key="replay_cut", on_click=_replay_cutscene, width="stretch")
    c2.button("🗺️ خريطة القضايا", key="back_brief", on_click=_to_map, width="stretch")


def _solved(run: engine.LevelRun) -> None:
    render_jail(run)
    p = SUSPECT_PROFILES[run.culprit]
    story = run.event.text.replace(CATCHPHRASE, "").strip() if run.event else ""
    has_next = run.level["id"] < len(LEVELS)
    st.markdown(
        f'''<div class="reveal">{confetti_html(30)}
          <div class="kicker">تم القبض على الجاني · المستوى {run.level["id"]}</div>
          <div class="big">{p["avatar"]}</div>
          <h2>{escape(p["name"])} · {escape(p["role"])}</h2>
          <div class="chip" style="margin-top:4px">{escape(p["method"])} · {p["english"]}</div>
          <div class="lv-stars big-stars">{stars_html(run.stars)}</div>
          <p class="quote">“{escape(story)}”</p>
          <div class="catch">🎙️ {CATCHPHRASE}</div>
          <div class="points"><span class="chip">🏅 {run.points} نقطة</span><span class="chip">🔍 {len(run.unlocked)} أدلة</span>
          <span class="chip">💡 تلميح: {"نعم" if run.hint_used else "لا"}</span><span class="chip">❌ اتهامات خاطئة: {len(run.wrong)}</span></div>
          <p class="lead" style="margin-top:12px;font-size:.86rem">البصمة: {escape(p["tell"])}</p>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    if has_next:
        st.button(f"▶ المستوى التالي: {LEVELS[run.level['id']]['title']}", key="next", type="primary",
                  on_click=_play, args=(run.level["id"] + 1,), width="stretch")
    st.button("🗺️ خريطة القضايا", key="map_after_win", on_click=_to_map,
              type="secondary" if has_next else "primary", width="stretch")


def _lost(run: engine.LevelRun) -> None:
    p = SUSPECT_PROFILES[run.culprit]
    st.markdown(
        f'''<div class="reveal" style="border-color:rgba(255,90,106,.5);background:linear-gradient(150deg,rgba(255,90,106,.14),rgba(17,26,46,.9) 55%)">
          <div class="kicker" style="color:var(--crimson)">خلصت المحاولات</div>
          <div class="big">{p["avatar"]}</div>
          <h2 style="color:var(--crimson)">الجاني كان: {escape(p["name"])} ({escape(p["role"])})</h2>
          <p class="quote">بصمته: {escape(p["tell"])} — {escape(p["modus"])}</p>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("🔁 أعد المستوى", key="retry", type="primary", on_click=_play, args=(run.level["id"],), width="stretch")
    st.button("🗺️ خريطة القضايا", key="map_after_loss", on_click=_to_map, width="stretch")


def _cutscene_side(run: engine.LevelRun, payload: dict) -> None:
    lv = run.level
    st.markdown(
        f'''<div class="casefile" style="min-height:0">
          <div class="icon">🎬</div>
          <div class="kicker">مشهد البداية · المستوى {lv["id"]}</div>
          <h2>{escape(lv["title"])}</h2>
          <div class="meta"><span class="chip">📍 {escape(lv["place"])}</span><span class="chip">🕒 {escape(lv["time"])}</span></div>
          <p class="lead">تابع المشهد: الدكتور بمكتبه، بعدين {escape(payload["door"])}… وانتبه لشكل المشكلة لما تصير،
          لأنها أول دليل عندك. 👀</p>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("⏭ تخطّي المشهد وافتح ملف القضية", key="skip_cut", on_click=_skip_cutscene, type="primary", width="stretch")
    st.caption("💡 بنهاية المشهد بيفتح ملف القضية تلقائياً.")


# ---------------------------------------------------------------- entry
def render_game() -> None:
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash)
    run = _run()
    if run is None:
        _level_map()
        return

    _hud(run)
    df = engine.level_data(run)
    ev = run.event
    if run.status == "cutscene":
        payload = cutscene_payload(run.level["id"], f"{run.run_id}-{st.session_state.get('cut_round', 0)}")
        left, right = st.columns([2.6, 1], gap="medium")
        with left:
            value = _doctor(ev.text, ev.key, ev.gesture, ev.serial, cutscene=payload)
        with right:
            _cutscene_side(run, payload)
        if isinstance(value, dict) and value.get("cutscene_done") == payload["id"] and run.status == "cutscene":
            engine.finish_cutscene(run)
            st.rerun()
        return

    left, right = st.columns([1, 1.35], gap="large")
    with left:
        _doctor(ev.text, ev.key, ev.gesture, ev.serial)
    with right:
        {"briefing": _briefing, "investigating": lambda r: _notebook(r, df), "solved": _solved,
         "lost": _lost}[run.status](run)
        if run.status == "investigating":
            st.button("🗺️ انسحب لخريطة القضايا", key="back_invest", on_click=_to_map, width="stretch")

    if run.status in ("investigating", "solved", "lost"):
        _board(run, df)
        _lineup(run)
        _evidence_charts(run, df)
