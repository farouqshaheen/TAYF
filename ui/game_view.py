"""طيف — شاشة اللعبة: «مين مخرّب على الدكتور محمد رسمي؟» بنظام المستويات."""
from __future__ import annotations

from html import escape

import streamlit as st
import streamlit.components.v1 as components

from components.doctor import doctor_stage
from game import engine
from game.cutscenes import cutscene_payload, story_payload
from game.script import CATCHPHRASE, LEVELS, LINES, SUSPECT_PROFILES, person
from ui.case_map import render_case_map
from ui.case_report import render_report
from ui.certificate import open_certificate, render_certificate
from ui.saboteur import open_saboteur, render_saboteur
from ui.newspaper import open_newspaper, render_newspaper
from ui.phonecall import render_call
from ui.stringboard import render_stringboard
from ui.glitch import glitch_due, render_glitch
from ui.ride import render_ride
from ui.desk import render_desk
from ui.lessons import lesson_for_suspect, open_lesson, render_lesson, skip_lessons
from ui.intro import exit_game
from ui.jail import render_jail
from ui.portraits import portrait_url
from ui.theme import confetti_html, section
from visualization.clue_charts import CHARTS

DOCTOR_HEIGHT = 600
PLOT_CONFIG = {"displayModeBar": False, "displaylogo": False}


# ---------------------------------------------------------------- state
def progress() -> engine.Progress:
    if "progress" not in st.session_state:
        st.session_state["progress"] = engine.Progress()
    return st.session_state["progress"]


def apply_demo() -> None:
    """A look at the finished game: open the app with ``?demo=lit`` and the case map shows every case solved
    (3 stars each, Tayf City lit, the restaurant shut, the finale and certificate open). It lives in this
    browser session only: nothing is saved, and a normal visit (no ``demo``) starts from zero as always."""
    if st.query_params.get("demo") != "lit" or st.session_state.get("demo_applied"):
        return
    st.session_state["demo_applied"] = True
    prog = progress()
    for lv in LEVELS:
        prog.stars[lv["id"]] = 3
        prog.best_points[lv["id"]] = 300
    prog.finale_seen = True
    st.session_state.update(title_done=True, story_prologue_seen=True, story_finale_seen=True, lessons_seen=True)


def _run() -> engine.LevelRun | None:
    return st.session_state.get("run")


def _play(level_id: int) -> None:
    st.session_state["rank_before"] = engine.rank_for(progress().total_stars)[0]  # to celebrate a promotion
    st.session_state["run"] = engine.start_level(progress(), level_id)


def _to_map() -> None:
    st.session_state["run"] = None


def _begin() -> None:
    engine.start_investigation(_run())
    # RSSI opens by itself at the start: take the detective to its chart and draw it like any other clue
    st.session_state["focus_clue"] = "rssi"


def _skip_cutscene() -> None:
    engine.finish_cutscene(_run())


def _replay_cutscene() -> None:
    run = _run()
    run.status = "cutscene"
    st.session_state["cut_round"] = st.session_state.get("cut_round", 0) + 1


def _unlock(clue: str) -> None:
    if engine.unlock_clue(_run(), clue):
        st.session_state["focus_clue"] = clue  # take the detective to its chart, drawn while the doctor explains


def _hint() -> None:
    engine.use_hint(_run())


def _accuse(suspect: str) -> None:
    result = engine.accuse(_run(), suspect, progress())
    st.session_state["flash"] = {"wrong": f"❌ {person(suspect)} بريء! خسرت قلباً ❤️", "lost": "💀 خلصت المحاولات بهالقضية",
                                 "correct": f"🎯 أمسكت بـ{person(suspect)}!"}.get(result)


def stars_html(n: int, total: int = 3) -> str:
    return "".join('<span class="st on">★</span>' if i < n else '<span class="st">★</span>' for i in range(total))


# ---------------------------------------------------------------- pieces
def _doctor(text: str, key: str, gesture: str, serial: str, cutscene: dict | None = None, followup: str | None = None,
            quiet: bool = False, fill: bool = False):
    # Stay silent while the title screen is on top (or when `quiet`); he speaks normally afterwards.
    return doctor_stage(text=text, line_key=key, gesture=gesture, serial=serial, height=DOCTOR_HEIGHT,
                        key="doctor_game", cutscene=cutscene, followup=followup, fill=fill,
                        autoplay=not (quiet or st.session_state.get("intro_active", False)))


def _hud(run: engine.LevelRun) -> None:
    lv = run.level
    diff, dot = engine.difficulty_label(lv["severity"])
    hearts = "❤️" * run.hearts + "🖤" * (engine.START_HEARTS - run.hearts)
    solved = progress().stars
    steps = "".join(f'<i class="{"now" if level["id"] == lv["id"] else ("done" if level["id"] in solved else "")}"></i>' for level in LEVELS)
    st.markdown(
        f'''<div class="hud">
          <div class="hud-case"><div class="num">{lv["icon"]}</div><div><b>المستوى {lv["id"]} · {escape(lv["title"])}</b>
          <span>{escape(lv["place"])} · {escape(lv["time"])} · {dot} {diff}</span></div></div>
          <div class="hud-steps" title="القضايا اللي حلّيتها">{steps}</div>
          <div class="hud-stats">
            <div class="stat"><small>المحاولات</small><b class="hearts">{hearts}</b></div>
            <div class="stat gold"><small>نقاط القضية</small><b>{run.live_points if run.status != "solved" else run.points}</b></div>
            <div class="stat"><small>الأدلة</small><b>{len(run.unlocked)}/{len(engine.CLUES)}</b></div>
          </div>
        </div>''',
        unsafe_allow_html=True,
    )


def _board(run: engine.LevelRun, df) -> None:
    """The matching board, as a corkboard: red strings from each opened clue to the suspects it fits."""
    section("لوح الخيوط الحمرا", "STRING BOARD")
    render_stringboard(run, df)


def _lineup(run: engine.LevelRun) -> None:
    section("غرفة الاتهام", "THE DESK")
    if run.status == "investigating" and not run.studied_all:
        left = "، ".join(f'{engine.CLUES[c][1]} {escape(engine.CLUES[c][0])}' for c in run.missing_clues)
        st.markdown(f'<div class="desk-locked"><div class="lock">🕵️</div><b>مستعجل يا محقق؟</b>'
                    f'<p>الطاولة مفتوحة وبتقدر تتّهم هلّق، بس الاتهام الغلط بكلّفك قلب. نصيحتي: ارجع للأدلة اللي ما فتحتها: '
                    f'{left}</p></div>', unsafe_allow_html=True)
    if run.status == "investigating":
        st.caption("ملفات المشتبهين قدامك على الطاولة: افتح الملف، اقرأ بصمته، وختّم عليه لما تكون متأكد. "
                   "الاتهام الغلط بكلّفك قلب و100 نقطة.")
    render_desk(run, _accuse)


def _notebook(run: engine.LevelRun, df) -> None:
    done, total = len(run.unlocked), len(engine.CLUES)
    with st.container(key="notebook_top"):  # the place the page returns to after a clue's signal is drawn
        st.markdown('<span></span>', unsafe_allow_html=True)
    st.markdown(f'<div class="kicker">دفتر المحقق</div><h3 style="margin:.2rem 0 .6rem">مرّ على كل الأدلة 🔍 '
                f'<span class="chip">{done}/{total}</span></h3>', unsafe_allow_html=True)
    if run.studied_all:
        st.markdown('<div class="tip">✅ <b>درست كل الأدلة!</b> شوف <b>لوحة المطابقة</b> تحت، وبعدين روح على الطاولة واتّهم.</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="tip">📚 افتح كل دليل واسمع شرح الدكتور عليه: كل واحد بيعلّمك إشي عن الإشارة. '
                    f'غرفة الاتهام مفتوحة، بس الأحسن تخلّص الـ{total} قبل ما تتّهم (ضايلك {total - done}). '
                    'وكل دليل بيعبّي <b>لوحة المطابقة</b>: المشتبه اللي بصمته بتعارضه بينشطب ❌.</div>',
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
    focus = st.session_state.pop("focus_clue", None)
    for row in range(0, len(opened), 2):
        cols = st.columns(2, gap="medium")
        for col, clue in zip(cols, opened[row:row + 2]):
            with col, st.container(key=f"ev_{clue}"):
                st.plotly_chart(CHARTS[clue](df), config=PLOT_CONFIG, width="stretch", key=f"chart_{run.level['key']}_{clue}")
    if focus in opened:
        _trace_chart(focus)


_TRACE_JS = """<script>
(() => {
  // Scroll the page to the evidence just opened, then draw its signal left to right for as long as the
  // doctor's explanation lasts (the length is read from the clip itself), with a glowing scan line.
  const doc = window.parent.document;
  const box0 = () => doc.querySelector('.st-key-ev___CLUE__');
  let tries = 0;
  const audio = new Audio('/app/static/doctor_character/assets/audio/clue___CLUE__.mp3');
  let seconds = 6;
  audio.addEventListener('loadedmetadata', () => { if (isFinite(audio.duration) && audio.duration > 1) seconds = audio.duration; });
  audio.load();
  function go() {
    const box = box0();
    const plot = box && box.querySelector('.js-plotly-plot .cartesianlayer .mlayer');
    if (!plot) { if (tries++ < 200) setTimeout(go, 100); return; } // the first chart can take a while to render
    box.scrollIntoView({ behavior: 'smooth', block: 'center' });
    setTimeout(() => draw(box), 500);
  }
  function draw(box) {
    // the traces (scatterlayer / barlayer … all "mlayer"), revealed left to right
    const layers = [...box.querySelectorAll('.cartesianlayer .mlayer')];
    layers.forEach((l) => { l.style.transition = 'none'; l.style.clipPath = 'inset(0 100% 0 0)'; });
    box.style.position = 'relative';
    const area = (box.querySelector('.bglayer .bg') || layers[0]).getBoundingClientRect();
    const host = box.getBoundingClientRect();
    const scan = doc.createElement('div');
    scan.style.cssText = `position:absolute;z-index:5;pointer-events:none;width:3px;border-radius:2px;
      top:${area.top - host.top}px;height:${area.height}px;left:${area.left - host.left}px;
      background:linear-gradient(180deg,transparent,#3ddbc4,transparent);box-shadow:0 0 14px 4px rgba(61,219,196,.55);
      transition:left ${seconds}s linear, opacity .5s`;
    box.appendChild(scan);
    void box.offsetWidth;
    requestAnimationFrame(() => {
      layers.forEach((l) => { l.style.transition = `clip-path ${seconds}s linear`; l.style.clipPath = 'inset(0 0 0 0)'; });
      scan.style.left = `${area.right - host.left}px`;
    });
    setTimeout(() => { scan.style.opacity = '0'; setTimeout(() => scan.remove(), 600);
      layers.forEach((l) => { l.style.clipPath = ''; l.style.transition = ''; });
      // the signal has played out: back up to the clues, ready for the next one
      setTimeout(() => {
        const top = doc.querySelector('.st-key-notebook_top') || doc.querySelector('[class*="st-key-unlock_"]');
        if (top) top.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 900);
    }, seconds * 1000 + 300);
  }
  setTimeout(go, 150);
})();
</script>"""


def _trace_chart(clue: str) -> None:
    components.html(_TRACE_JS.replace("__CLUE__", clue), height=0)


# ---------------------------------------------------------------- screens
def _replay_story(kind: str) -> None:
    st.session_state[f"story_{kind}_seen"] = False
    st.session_state["story_round"] = st.session_state.get("story_round", 0) + 1
    if kind == "finale":
        progress().finale_seen = False
        st.session_state["finale_pending"] = True


def _play_finale() -> None:
    """The closing film: it plays every time the last case (8) is solved, whatever else is solved."""
    run = _run()
    if run is not None:
        st.session_state[f"report_seen_{run.run_id}"] = True
        st.session_state[f"arrest_seen_{run.run_id}"] = True
    st.session_state["run"] = None
    st.session_state["finale_pending"] = True
    st.session_state["story_round"] = st.session_state.get("story_round", 0) + 1


def _cut_full_css() -> None:
    """A film takes the whole screen (the 3D viewer under it fills the window)."""
    st.markdown(
        """<style>
          .st-key-cut_full { position: fixed !important; inset: 0; z-index: 999980; margin: 0 !important; padding: 0 !important;
            gap: 0 !important; background: #04070d; animation: cut-in .4s ease-out both; }
          .st-key-cut_full .stElementContainer:has(iframe), .st-key-cut_full iframe {
            width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
          .st-key-cut_full iframe { border: 0; display: block; }
          .st-key-skip_cut, .st-key-skip_prologue, .st-key-skip_finale { position: fixed !important; left: -9999px; }
          html, body { overflow: hidden !important; }
          @keyframes cut-in { from { opacity: 0; } to { opacity: 1; } }
        </style>""",
        unsafe_allow_html=True,
    )


def _set_mode(campaign: bool) -> None:
    progress().campaign = campaign


def _level_map() -> None:
    """The case map, full screen like a game's world map (free / campaign switch, films and menu on it)."""
    prog = progress()
    # just solved a case: the pin walks from it to the next unsolved case (once), and, when the detective
    # pressed "next case", that case starts by itself at the end of the walk
    auto_to = st.session_state.pop("auto_next", None)
    travel = prog.last_solved if prog.last_solved and st.session_state.get("map_travel_done") != prog.last_solved else None
    if travel:
        st.session_state["map_travel_done"] = travel
    target = auto_to or prog.next_after(prog.last_solved)
    if target and not prog.is_unlocked(target):
        target = prog.next_level
    render_case_map(prog, _play, on_mode=_set_mode, on_replay=_replay_story, on_lessons=lambda: open_lesson("path_loss"),
                    on_lessons_skip=skip_lessons, lessons_seen=bool(st.session_state.get("lessons_seen")),
                    on_certificate=open_certificate, on_saboteur=open_saboteur,
                    travel_from=travel, target=target,
                    auto=bool(auto_to and travel))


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


def _arrest_seen() -> None:
    st.session_state[f"arrest_seen_{_run().run_id}"] = True


def _arrest_fullscreen(run: engine.LevelRun) -> None:
    """The moment you catch him: the arrest film takes over the whole screen (the doctor's voice tells the story)."""
    st.markdown(
        """<style>
          .st-key-arrest_full { position: fixed !important; inset: 0; z-index: 999990; margin: 0 !important;
            background: radial-gradient(ellipse at center, #0b1220 0%, #020409 80%); padding: 0 !important; gap: 0 !important;
            animation: arrest-in .45s ease-out both; }
          .st-key-arrest_full .stElementContainer:has(iframe), .st-key-arrest_full iframe {
            width: 100vw !important; height: calc(100vh - 70px) !important; max-height: calc(100vh - 70px) !important; }
          .st-key-arrest_full iframe { border: 0; display: block; }
          .st-key-arrest_full .stElementContainer:has(.stButton) { display: flex; justify-content: center; padding: 10px 0 14px; }
          .st-key-arrest_full .stButton { width: min(440px, 92vw); }
          .st-key-arrest_full .stButton button { font-size: 1.05rem; padding: .7rem 1rem; box-shadow: 0 10px 30px rgba(0,0,0,.5); }
          html, body { overflow: hidden !important; }
          @keyframes arrest-in { from { opacity: 0; } to { opacity: 1; } }
        </style>""",
        unsafe_allow_html=True,
    )
    with st.container(key="arrest_full"):
        render_jail(run, height=860)
        st.button("▶ افتح ملف القضية", key="arrest_continue", type="primary", on_click=_arrest_seen, width="stretch")


def _report_next() -> None:
    """From the closed file straight on to the next case: the map walks there and starts it."""
    prog = progress()
    st.session_state[f"report_seen_{_run().run_id}"] = True
    st.session_state["auto_next"] = prog.next_after(_run().level["id"])
    st.session_state["run"] = None


def _report_map() -> None:
    st.session_state[f"report_seen_{_run().run_id}"] = True
    st.session_state["run"] = None


def _report_stay() -> None:
    st.session_state[f"report_seen_{_run().run_id}"] = True


def _report_fullscreen(run: engine.LevelRun) -> None:
    """After the arrest film: the culprit's closed file fills the screen (case, evidence, reason, verdict)."""
    st.markdown(
        """<style>
          .st-key-report_full { position: fixed !important; inset: 0; z-index: 999985; margin: 0 !important; padding: 0 !important;
            gap: 0 !important; background: #070b14; animation: arrest-in .45s ease-out both; }
          .st-key-report_full .stElementContainer:has(iframe), .st-key-report_full iframe {
            width: 100vw !important; height: 100vh !important; max-height: 100vh !important; }
          .st-key-report_full iframe { border: 0; display: block; }
          .st-key-report_btns { position: fixed !important; z-index: 999986; left: 50%; bottom: 16px; transform: translateX(-50%);
            width: min(760px, 94vw); display: flex !important; flex-direction: row !important; gap: 10px !important; }
          .st-key-report_btns > div { flex: 1; }
          .st-key-btn_lesson { position: fixed !important; left: -9999px; }
          .st-key-report_btns .stButton button { box-shadow: 0 10px 30px rgba(0,0,0,.5); padding: .6rem 1rem; }
          html, body { overflow: hidden !important; }
          @keyframes arrest-in { from { opacity: 0; } to { opacity: 1; } }
        </style>""",
        unsafe_allow_html=True,
    )
    prog = progress()
    nxt = prog.next_after(run.level["id"])
    with st.container(key="report_full"):
        now_title, now_icon = engine.rank_for(prog.total_stars)
        before = st.session_state.get("rank_before")
        render_report(run, promotion={"from": before, "to": now_title, "icon": now_icon}
                      if before and before != now_title else None, rank=engine.rank_progress(prog.total_stars))
        with st.container(key="report_btns"):
            if run.level["id"] == LEVELS[-1]["id"]:
                st.button("🎬 حلّيت القضية الأخيرة! شوف الخاتمة", key="report_finale", type="primary",
                          on_click=_play_finale, width="stretch")
            elif nxt:
                title = next(lv["title"] for lv in LEVELS if lv["id"] == nxt)
                st.button(f"▶ القضية التالية: {nxt} · {title}", key="report_next", type="primary", on_click=_report_next,
                          width="stretch")
            st.button("📰 جريدة طيف", key="report_paper", on_click=open_newspaper, args=(run.level["id"],), width="stretch")
            st.button("🗺️ خريطة القضايا", key="report_map", on_click=_report_map, width="stretch")
            st.button("📋 النتيجة والأدلة", key="report_stay", on_click=_report_stay, width="stretch")
        # the file's «understand it» button: the lesson on this culprit's phenomenon
        st.button("lesson", key="btn_lesson", on_click=lesson_for_suspect, args=(run.culprit, run.level["id"]))


def _face(suspect: str) -> str:
    """The culprit's picture (from their 3D model), or their emoji until one is made."""
    url = portrait_url(suspect)
    p = SUSPECT_PROFILES[suspect]
    if url:
        return f'<img class="mugshot" src="{url}" alt="{escape(p["name"])}" style="--accent:{p["color"]}">'
    return f'<div class="big">{p["avatar"]}</div>'


def _solved(run: engine.LevelRun) -> None:
    render_jail(run, still=True)  # the film itself played full screen at the arrest
    p = SUSPECT_PROFILES[run.culprit]
    story = run.event.text.replace(CATCHPHRASE, "").strip() if run.event else ""
    nxt = progress().next_after(run.level["id"])
    has_next = nxt is not None
    st.markdown(
        f'''<div class="reveal">{confetti_html(30)}
          <div class="kicker">تم القبض على الجاني · المستوى {run.level["id"]}</div>
          {_face(run.culprit)}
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
    if run.level["id"] == LEVELS[-1]["id"]:
        st.button("🎬 شوف الخاتمة", key="to_finale", type="primary", on_click=_play_finale, width="stretch")
    elif has_next:
        st.button(f"▶ القضية التالية: {nxt}", key="next", type="primary", on_click=_report_next, width="stretch")
    else:
        st.button("🗺️ خريطة القضايا", key="map_after_win", on_click=_to_map, type="primary", width="stretch")
    st.button("📰 جريدة طيف: الصفحة الأولى عن قضيتك", key="paper_after_win", on_click=open_newspaper,
              args=(run.level["id"],), width="stretch")


def _lost(run: engine.LevelRun) -> None:
    p = SUSPECT_PROFILES[run.culprit]
    st.markdown(
        f'''<div class="reveal" style="border-color:rgba(255,90,106,.5);background:linear-gradient(150deg,rgba(255,90,106,.14),rgba(17,26,46,.9) 55%)">
          <div class="kicker" style="color:var(--crimson)">خلصت المحاولات</div>
          {_face(run.culprit)}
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


# ---------------------------------------------------------------- the story films
STORY = {
    "prologue": ("game_welcome", "wave", "🎬 الحكاية", "قبل ما تبلّش",
                 "شو صاير بالجامعة؟ ومين الدكتور محمد رسمي؟ تابع المشهد، وبآخره الدكتور بيسلّمك القضايا."),
    "finale": ("campaign_won", "celebrate", "🏆 الخاتمة", "القضية الأخيرة انحلّت",
               "الشبكة رجعت. شوف شو صار بعدها بمكتب الدكتور."),
}


def _story_done(kind: str) -> None:
    st.session_state[f"story_{kind}_seen"] = True
    if kind == "finale":
        progress().finale_seen = True
        st.session_state.pop("finale_pending", None)
        st.session_state["thanks"] = True  # the closing film ends on «thanks for playing»


def _thanks_map() -> None:
    st.session_state.pop("thanks", None)


def _thanks_exit() -> None:
    st.session_state.pop("thanks", None)
    exit_game()


def _thanks() -> None:
    """After the closing film: a short «thanks for playing» card. Back to the map, or exit the game."""
    prog = progress()
    title, icon = engine.rank_for(prog.total_stars)
    st.markdown(
        f"""<style>
          .st-key-thanks_full {{ position: fixed !important; inset: 0; z-index: 999980; margin: 0 !important; padding: 0 !important;
            display: flex !important; align-items: center; justify-content: center;
            background: radial-gradient(ellipse at 50% 40%, #16223a 0%, #04070d 70%); animation: cut-in .6s ease-out both; }}
          .st-key-thanks_full > div, .st-key-thanks_full .stVerticalBlock {{ align-items: center !important; }}
          .st-key-thanks_card {{ margin: 0 auto !important; width: min(640px, 94vw); padding: 26px 34px 22px !important; border-radius: 22px; text-align: center;
            background: linear-gradient(160deg, rgba(20,30,52,.95), rgba(8,13,24,.97)); border: 1px solid rgba(242,196,109,.35);
            box-shadow: 0 30px 80px rgba(0,0,0,.6), 0 0 60px rgba(242,196,109,.08); animation: thanks-up .7s cubic-bezier(.2,.9,.3,1.2) both; }}
          .st-key-thanks_card [data-testid="stMarkdownContainer"], .st-key-thanks_card [data-testid="stMarkdownContainer"] p {{ text-align: center !important; }}
          .st-key-thanks_card .ty-roles {{ text-align: right !important; }}
          .st-key-thanks_card .ty-k {{ color: var(--gold); letter-spacing: .3em; font-size: .78rem; font-weight: 700; }}
          .st-key-thanks_card .ty-t {{ font-family: 'Reem Kufi', sans-serif; font-size: clamp(2rem, 5vw, 2.8rem); color: #fff; margin: .3rem 0;
            text-shadow: 0 0 30px rgba(242,196,109,.35); }}
          .st-key-thanks_card .ty-e {{ font-family: 'Orbitron', 'IBM Plex Sans Arabic', sans-serif; letter-spacing: .18em; color: var(--teal);
            font-size: .9rem; direction: ltr; }}
          .st-key-thanks_card .ty-s {{ display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; margin: 18px 0 6px; }}
          .st-key-thanks_card .ty-s span {{ padding: 6px 12px; border-radius: 99px; border: 1px solid rgba(255,255,255,.1);
            background: rgba(255,255,255,.04); color: var(--soft); font-size: .85rem; }}
          .st-key-thanks_card .ty-s b {{ color: var(--text); }}
          .st-key-thanks_card .ty-logo {{ width: 96px; height: 96px; margin: 0 auto 4px; display: block;
            filter: drop-shadow(0 0 24px rgba(242,196,109,.45)); animation: ty-spin 1.4s cubic-bezier(.2,.9,.3,1.2) both; }}
          .st-key-thanks_card .ty-proj {{ font-family: 'Orbitron', sans-serif; font-weight: 900; font-size: 1.9rem; letter-spacing: .35em; color: var(--gold);
            direction: ltr; text-shadow: 0 0 26px rgba(242,196,109,.35); }}
          .st-key-thanks_card .ty-sub {{ color: var(--teal); font-size: .86rem; }}
          .st-key-thanks_card .ty-cred {{ margin: 16px 0 4px; padding: 12px 14px; border-radius: 14px; background: rgba(0,0,0,.28);
            border: 1px solid rgba(255,255,255,.08); }}
          .st-key-thanks_card .ty-by {{ color: var(--muted); font-size: .72rem; letter-spacing: .5em; font-family: 'Orbitron', sans-serif; direction: ltr; }}
          .st-key-thanks_card .ty-who {{ font-family: 'Orbitron', sans-serif; font-weight: 800; font-size: 1.35rem; letter-spacing: .35em; color: #fff;
            direction: ltr; margin: 2px 0; }}
          .st-key-thanks_card .ty-whoar {{ font-family: 'Reem Kufi', sans-serif; color: var(--gold); font-size: 1.05rem; }}
          .st-key-thanks_card .ty-roles {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4px 14px; margin-top: 10px; font-size: .78rem;
            color: var(--soft); text-align: right; }}
          .st-key-thanks_card .ty-roles b {{ color: var(--text); font-weight: 600; }}
          @keyframes ty-spin {{ from {{ opacity: 0; transform: scale(.4) rotate(-90deg); }} to {{ opacity: 1; transform: none; }} }}
          html, body {{ overflow: hidden !important; }}
          @keyframes cut-in {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
          @keyframes thanks-up {{ from {{ opacity: 0; transform: translateY(24px) scale(.96); }} to {{ opacity: 1; transform: none; }} }}
        </style>""",
        unsafe_allow_html=True,
    )
    with st.container(key="thanks_full"), st.container(key="thanks_card"):
        st.markdown(
            f"""<img class="ty-logo" src="/app/static/brand/tayf_mark.svg" alt="TAYF">
            <div class="ty-proj">TAYF</div><div class="ty-sub">طيف · مختبر التحقيق الجنائي في الإشارات اللاسلكية</div>
            <div class="ty-t">شكراً إنك لعبت! 🎬</div><div class="ty-e">THANKS FOR PLAYING</div>
            <p class="lead" style="margin-top:8px">الشبكة رجعت، والدكتور محمد رسمي مديون إلك يا محقق.</p>
            <div class="ty-s"><span>⭐ <b>{prog.total_stars}/{engine.MAX_STARS}</b></span>
            <span>🗂️ <b>{prog.solved}/{len(LEVELS)}</b> قضايا</span><span>{icon} <b>{title}</b></span></div>
            <div class="ty-cred"><div class="ty-by">A PROJECT BY</div><div class="ty-who">FAROUQ SHAHEEN</div>
            <div class="ty-whoar">فاروق شاهين · الفكرة والتصميم والبرمجة</div>
            <div class="ty-roles"><span>🎮 اللعبة والقصة: <b>فاروق شاهين</b></span><span>📡 محاكاة الإشارات: <b>Python · NumPy</b></span>
            <span>🧑‍🏫 الدكتور والمشاهد: <b>Three.js</b></span><span>🧍 الشخصيات: <b>Microsoft Rocketbox (MIT)</b></span>
            <span>🎙️ الأصوات: <b>Gemini TTS</b></span><span>🖥️ الواجهة: <b>Streamlit</b></span></div></div>""",
            unsafe_allow_html=True,
        )
        st.button("🎓 استلم شهادتك", key="thanks_cert", type="primary", on_click=open_certificate, width="stretch")
        c1, c2 = st.columns(2)
        c1.button("🗺️ ارجع للخريطة", key="thanks_map", on_click=_thanks_map, width="stretch")
        c2.button("⏻ اطلع من اللعبة", key="thanks_exit", on_click=_thanks_exit, width="stretch")


def _story_film(kind: str) -> None:
    """The opening film (once a session, after START) or the closing film (every case solved)."""
    line_key, gesture, kicker, title, lead = STORY[kind]
    rnd = st.session_state.setdefault("story_round", 0)
    payload = story_payload(kind, f"story-{rnd}")
    _cut_full_css()
    with st.container(key="cut_full"):  # the film fills the screen; its own ⏭ button skips it
        value = _doctor(LINES[line_key], line_key, gesture, f"story-{kind}-{rnd}", cutscene=payload, fill=True)
    st.button("skip", key=f"skip_{kind}", on_click=_story_done, args=(kind,))  # off screen: for tests
    if isinstance(value, dict) and value.get("cutscene_done") == payload["id"]:
        _story_done(kind)
        st.rerun()


# ---------------------------------------------------------------- entry
def game_mood() -> str:
    """The music for the screen on show (see ui/music.py): films carry their own sound, so the score stops."""
    if st.session_state.get("ride"):
        return "off"  # the 3D ride has its own sounds
    if st.session_state.get("lesson") or st.session_state.get("certificate"):
        return "study"
    if st.session_state.get("saboteur"):
        return "tense"
    if st.session_state.get("newspaper"):
        return "calm"
    run = _run()
    if run is None:
        if not st.session_state.get("story_prologue_seen") or st.session_state.get("finale_pending"):
            return "off"
        return "triumph" if st.session_state.get("thanks") else "calm"
    if run.status == "cutscene":
        return "off"
    if run.status == "investigating":
        return "danger" if run.hearts < engine.START_HEARTS or glitch_due(run) else "tense"
    if run.status == "solved":
        fresh = not st.session_state.get(f"report_seen_{run.run_id}")
        return "triumph" if fresh else "calm"
    return "sad" if run.status == "lost" else "calm"


def render_game() -> None:
    if st.session_state.get("intro_active"):
        # the title screen covers everything: draw nothing behind it, or the map (and the doctor's
        # «يا محقق…» voice) would start playing before the player has even pressed START
        return
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash)
    render_lesson()  # a lesson opened from the case file or the map covers everything until closed
    render_certificate(progress())  # the completion certificate, once the last case is solved
    render_saboteur()               # «اقلب الأدوار»: the detective plays the saboteur
    render_newspaper(progress())    # «جريدة طيف»: the front page of a solved case
    render_ride()                   # «رحلة بعيون الإشارة»: the 3D ride, over its lesson
    run = _run()
    if run is None:
        prog = progress()
        if not st.session_state.get("intro_active") and not st.session_state.get("story_prologue_seen"):
            _story_film("prologue")
        elif st.session_state.get("finale_pending"):
            _story_film("finale")
        elif st.session_state.get("thanks"):
            _thanks()
        else:
            _level_map()
        return

    _hud(run)
    df = engine.level_data(run)
    ev = run.event
    if run.status == "cutscene":
        payload = cutscene_payload(run.level["id"], f"{run.run_id}-{st.session_state.get('cut_round', 0)}")
        _cut_full_css()
        with st.container(key="cut_full"):  # the level's film fills the screen; its own ⏭ button skips it
            value = _doctor(ev.text, ev.key, ev.gesture, ev.serial, cutscene=payload, fill=True)
        st.button("skip", key="skip_cut", on_click=_skip_cutscene)  # off screen: for tests
        if isinstance(value, dict) and value.get("cutscene_done") == payload["id"] and run.status == "cutscene":
            engine.finish_cutscene(run)
            st.rerun()
        return

    if run.status == "solved" and not st.session_state.get(f"arrest_seen_{run.run_id}"):
        _arrest_fullscreen(run)
    elif run.status == "solved" and not st.session_state.get(f"report_seen_{run.run_id}"):
        _report_fullscreen(run)
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        _doctor(ev.text, ev.key, ev.gesture, ev.serial, followup=ev.followup)
    with right:
        {"briefing": _briefing, "investigating": lambda r: _notebook(r, df), "solved": _solved,
         "lost": _lost}[run.status](run)
        if run.status == "investigating":
            st.button("🗺️ انسحب لخريطة القضايا", key="back_invest", on_click=_to_map, width="stretch")
    if run.status == "investigating":
        render_call(run)  # once per case, after two clues: the doctor phones about one still closed
        render_glitch(run)  # the last case: the saboteur attacks the game's own screen

    if run.status in ("investigating", "solved", "lost"):
        _board(run, df)
        _lineup(run)
        _evidence_charts(run, df)
