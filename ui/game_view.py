"""طيف — شاشة اللعبة: «مين مخرّب على الدكتور محمد رسمي؟»"""
from __future__ import annotations

from html import escape

import streamlit as st

from components.doctor import doctor_stage
from game import engine
from game.script import CATCHPHRASE, LINES, SUSPECT_KEYS, SUSPECT_PROFILES, SUSPECTS
from ui.theme import confetti_html, section
from visualization.clue_charts import CHARTS

DOCTOR_HEIGHT = 600
PLOT_CONFIG = {"displayModeBar": False, "displaylogo": False}


# ---------------------------------------------------------------- state
def _game() -> engine.Game | None:
    return st.session_state.get("game")


def _start_game() -> None:
    st.session_state["game"] = engine.new_game(st.session_state.get("difficulty") or "سهل")


def _quit_game() -> None:
    st.session_state["game"] = None


def _begin() -> None:
    engine.start_investigation(_game())


def _unlock(clue: str) -> None:
    engine.unlock_clue(_game(), clue)


def _hint() -> None:
    engine.use_hint(_game())


def _accuse(suspect: str) -> None:
    result = engine.accuse(_game(), suspect)
    st.session_state["flash"] = {"wrong": "❌ بريء! خسرت قلباً ❤️", "lost": "💀 انتهت المحاولات", "correct": "🎯 أمسكت بالجاني!"}.get(result)


def _next() -> None:
    engine.next_case(_game())


# ---------------------------------------------------------------- pieces
def _doctor(text: str, key: str, gesture: str, serial: str) -> None:
    doctor_stage(text=text, line_key=key, gesture=gesture, serial=serial, height=DOCTOR_HEIGHT, key="doctor_game")


def _hud(game: engine.Game) -> None:
    case = game.current.case
    steps = "".join(
        f'<i class="{"done" if run.solved else ("now" if i == game.index else "")}"></i>' for i, run in enumerate(game.cases)
    )
    hearts = "❤️" * game.hearts + "🖤" * (engine.START_HEARTS - game.hearts)
    title, icon = engine.rank_for(game.score)
    st.markdown(
        f'''<div class="hud">
          <div class="hud-case"><div class="num">{case["icon"]}</div><div><b>القضية {case["id"]} · {escape(case["title"])}</b><span>{escape(case["place"])} · {escape(case["time"])} · صعوبة {game.difficulty}</span></div></div>
          <div class="hud-steps" title="تقدّم الحملة">{steps}</div>
          <div class="hud-stats">
            <div class="stat"><small>المحاولات</small><b class="hearts">{hearts}</b></div>
            <div class="stat gold"><small>النقاط</small><b>{game.score}</b></div>
            <div class="stat"><small>الأدلة</small><b>{len(game.current.unlocked)}/{len(engine.CLUES)}</b></div>
            <div class="stat"><small>الرتبة</small><b>{icon}</b></div>
          </div>
        </div>''',
        unsafe_allow_html=True,
    )


def _suspect_card(name: str, stamp: str = "") -> str:
    p = SUSPECT_PROFILES[name]
    stamp_html = {"guilty": '<div class="stamp red">مُدان</div>', "cleared": '<div class="stamp gray">بريء</div>'}.get(stamp, "")
    cls = "suspect cleared" if stamp == "cleared" else "suspect"
    return (
        f'<div class="{cls}" style="--accent:{p["color"]}"><div class="face">{p["emoji"]}</div>'
        f'<b>{escape(name)}</b><div class="en">{p["english"].upper()}</div><div class="alias">{escape(p["alias"])}</div>'
        f'<div class="tell">{escape(p["modus"])}</div>{stamp_html}</div>'
    )


def _lineup(game: engine.Game) -> None:
    run = game.current
    section("طابور المشتبهين", "LINE-UP")
    if game.status == "investigating":
        st.caption("لما تصير متأكد، اتّهم واحد. الاتهام الغلط بكلّفك قلب و100 نقطة.")
    cols = st.columns(4, gap="small")
    for col, name in zip(cols, SUSPECTS):
        with col:
            stamp = ""
            if name in run.wrong:
                stamp = "cleared"
            if game.status in ("solved", "lost", "won") and name == run.culprit:
                stamp = "guilty"
            st.markdown(_suspect_card(name, stamp), unsafe_allow_html=True)
            if game.status == "investigating":
                with st.container(key=f"accuse_{SUSPECT_KEYS[name]}"):
                    st.button("🚨 اتّهمه", key=f"btn_accuse_{SUSPECT_KEYS[name]}", on_click=_accuse, args=(name,),
                              disabled=name in run.wrong, width="stretch")


def _notebook(game: engine.Game, df) -> None:
    run = game.current
    st.markdown('<div class="kicker">دفتر المحقق</div><h3 style="margin:.2rem 0 .6rem">افتح الأدلة وقارن 🔍</h3>', unsafe_allow_html=True)
    keys = list(engine.CLUES)
    for row in range(0, len(keys), 2):
        cols = st.columns(2, gap="small")
        for col, clue in zip(cols, keys[row:row + 2]):
            title, icon, cost = engine.CLUES[clue]
            opened = clue in run.unlocked
            with col:
                body = escape(engine.clue_reading(clue, df)) if opened else "دليل مقفل — افتحه لتشوف القراءة والمخطط."
                cost_txt = "✓ مفتوح" if opened else ("مجاني" if cost == 0 else f"−{cost} نقطة")
                st.markdown(
                    f'<div class="clue {"open" if opened else ""}"><div class="h"><span class="ic">{icon}</span>{escape(title)}'
                    f'<span class="cost">{cost_txt}</span></div><p>{body}</p></div>',
                    unsafe_allow_html=True,
                )
                if not opened:
                    st.button(f"افتح {icon}", key=f"unlock_{clue}", on_click=_unlock, args=(clue,), width="stretch")
    st.write("")
    st.button(
        "💡 اطلب تلميح من الدكتور (−60)" if not run.hint_used else "💡 استخدمت التلميح",
        key="hint", on_click=_hint, disabled=run.hint_used, width="stretch",
    )


def _evidence_charts(game: engine.Game, df) -> None:
    run = game.current
    section("لوحة الأدلة", "EVIDENCE")
    opened = [c for c in engine.CLUES if c in run.unlocked]
    for row in range(0, len(opened), 2):
        cols = st.columns(2, gap="medium")
        for col, clue in zip(cols, opened[row:row + 2]):
            with col:
                st.plotly_chart(CHARTS[clue](df), config=PLOT_CONFIG, width="stretch", key=f"chart_{run.case['id']}_{clue}")


# ---------------------------------------------------------------- screens
def _intro() -> None:
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        _doctor(LINES["game_welcome"], "game_welcome", "wave", "welcome")
    with right:
        st.markdown(
            '''<div class="panel intro">
              <div class="kicker">TAYF · WIRELESS FORENSICS GAME</div>
              <div class="title-xl">مين <span class="gold">مخرّب</span> على شبكة<br>الدكتور محمد رسمي؟</div>
              <p class="lead">ثلاث قضايا، أربع مشتبهين، وأدلة فيزيائية ما بتكذب. افتح الأدلة، قارن RSSI وSNR والضوضاء،
              واتّهم الجاني الصح قبل ما تخلص قلوبك.</p>
              <div class="howto">
                <div><b>١</b>اسمع إفادة الدكتور واقرأ ملف القضية</div>
                <div><b>٢</b>افتح الأدلة — كل دليل إله ثمن</div>
                <div><b>٣</b>اتّهم واحد من المشتبهين الأربعة</div>
                <div><b>٤</b>اجمع النقاط واطلع برتبة شيرلوك 🕵️</div>
              </div>
            </div>''',
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown('<div class="kicker">اختر مستوى الصعوبة</div>', unsafe_allow_html=True)
        st.segmented_control(
            "الصعوبة", list(engine.DIFFICULTIES), default="سهل", key="difficulty",
            format_func=lambda d: f"{engine.DIFFICULTIES[d][1]} {d}", label_visibility="collapsed",
        )
        chosen = st.session_state.get("difficulty") or "سهل"
        cols = st.columns(3, gap="small")
        for col, (name, (_, icon, desc)) in zip(cols, engine.DIFFICULTIES.items()):
            col.markdown(f'<div class="diff {"on" if name == chosen else ""}"><b>{icon} {name}</b><span>{desc}</span></div>', unsafe_allow_html=True)
        st.write("")
        st.button("🎮 ابدأ التحقيق", key="start_game", type="primary", on_click=_start_game, width="stretch")
    section("المشتبهين الأربعة", "SUSPECTS")
    cols = st.columns(4, gap="small")
    for col, name in zip(cols, SUSPECTS):
        col.markdown(_suspect_card(name), unsafe_allow_html=True)


def _briefing(game: engine.Game) -> None:
    case = game.current.case
    st.markdown(
        f'''<div class="casefile">
          <div class="icon">{case["icon"]}</div>
          <div class="kicker">ملف القضية {case["id"]}</div>
          <h2>{escape(case["title"])}</h2>
          <div class="meta"><span class="chip">📍 {escape(case["place"])}</span><span class="chip">🕒 {escape(case["time"])}</span>
          <span class="chip">📡 {case["freq_mhz"]:,.0f} MHz</span><span class="chip">📏 {case["dist_km"] * 1000:.0f} m</span></div>
          <p class="lead">{escape(case["story"])}</p>
          <div class="divider"></div>
          <p class="lead" style="color:var(--text)">“{escape(LINES[f"brief_{case['id']}"])}”</p>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("🔍 افتح مسرح الجريمة", key="begin", type="primary", on_click=_begin, width="stretch")


def _solved(game: engine.Game) -> None:
    run = game.current
    p = SUSPECT_PROFILES[run.culprit]
    story = game.event.text.replace(CATCHPHRASE, "").strip() if game.event else ""
    last = game.index + 1 >= len(game.cases)
    st.markdown(
        f'''<div class="reveal">{confetti_html(30)}
          <div class="kicker">تم القبض على الجاني</div>
          <div class="big">{p["emoji"]}</div>
          <h2>{escape(run.culprit)} · {p["english"]}</h2>
          <p class="quote">“{escape(story)}”</p>
          <div class="catch">🎙️ {CATCHPHRASE}</div>
          <div class="points"><span class="chip">🏅 +{run.points} نقطة</span><span class="chip">🔍 {len(run.unlocked)} أدلة</span>
          <span class="chip">💡 تلميح: {"نعم" if run.hint_used else "لا"}</span><span class="chip">❌ اتهامات خاطئة: {len(run.wrong)}</span></div>
          <p class="lead" style="margin-top:12px;font-size:.86rem">البصمة: {escape(p["tell"])}</p>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("🏆 شوف النتيجة النهائية" if last else "القضية التالية ⟵", key="next", type="primary", on_click=_next, width="stretch")


def _won(game: engine.Game) -> None:
    title, icon = engine.rank_for(game.score)
    rows = "".join(
        f'<span class="chip">{r.case["icon"]} {escape(r.case["title"])}: {SUSPECT_PROFILES[r.culprit]["emoji"]} {escape(r.culprit)} · +{r.points}</span>'
        for r in game.cases
    )
    st.markdown(
        f'''<div class="reveal">{confetti_html(60)}
          <div class="kicker">انتهت الحملة</div>
          <h2>أنقذت شبكة الدكتور محمد رسمي!</h2>
          <div style="margin:14px 0"><div class="badge"><span class="icon">{icon}</span><b>{title}</b><span class="chip">{game.score} نقطة · {game.difficulty}</span></div></div>
          <div class="points">{rows}</div>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("🔁 العب حملة جديدة", key="again", type="primary", on_click=_quit_game, width="stretch")


def _lost(game: engine.Game) -> None:
    run = game.current
    p = SUSPECT_PROFILES[run.culprit]
    st.markdown(
        f'''<div class="reveal" style="border-color:rgba(255,90,106,.5);background:linear-gradient(150deg,rgba(255,90,106,.14),rgba(17,26,46,.9) 55%)">
          <div class="kicker" style="color:var(--crimson)">انتهت المحاولات</div>
          <div class="big">{p["emoji"]}</div>
          <h2 style="color:var(--crimson)">الجاني كان: {escape(run.culprit)}</h2>
          <p class="quote">بصمته: {escape(p["tell"])} — {escape(p["modus"])}</p>
          <div class="points"><span class="chip">🏅 مجموعك: {game.score}</span></div>
        </div>''',
        unsafe_allow_html=True,
    )
    st.write("")
    st.button("🔁 جرّب من جديد", key="retry", type="primary", on_click=_quit_game, width="stretch")


# ---------------------------------------------------------------- entry
def render_game() -> None:
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash)
    game = _game()
    if game is None:
        _intro()
        return

    _hud(game)
    df = engine.case_data(game)
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        ev = game.event
        _doctor(ev.text, ev.key, ev.gesture, f"{game.seed}-{ev.serial}")
    with right:
        {"briefing": _briefing, "investigating": lambda g: _notebook(g, df), "solved": _solved,
         "won": _won, "lost": _lost}[game.status](game)

    if game.status in ("investigating", "solved", "lost"):
        _lineup(game)
        _evidence_charts(game, df)
