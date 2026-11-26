"""طيف — المختبر الحر: تحكّم كامل بالرابط وشاهد أثر كل مشتبه."""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from analysis.diagnosis import rank_suspects
from analysis.mentor import mentor_guidance
from analysis.metrics import compare_phases
from components.doctor import doctor_stage
from game.script import LINES, SUSPECT_KEYS, SUSPECT_PROFILES, SUSPECTS, person
from reporting.report_generator import export_dataframe_csv, generate_case_summary_text
from simulation.data_generator import run_simulation
from simulation.scenarios import LinkParams
from ui.theme import section
from visualization.clue_charts import CHARTS
from visualization.interactive_ber import create_interactive_ber
from visualization.interactive_constellation import create_rich_constellation
from visualization.interactive_heatmap import create_rich_heatmap
from visualization.interactive_oscilloscope import create_interactive_heartbeat
from visualization.interactive_radar import create_interactive_radar

PLOT = {"displayModeBar": True, "displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def _announce(verdict: str) -> None:
    key = "lab_verdict_normal" if verdict == "طبيعي" else f"lab_verdict_{SUSPECT_KEYS[verdict]}"
    st.session_state["lab_line"] = key
    st.session_state["lab_serial"] = st.session_state.get("lab_serial", 0) + 1
    st.session_state["flash"] = "🎙️ د. محمد يعلن الحكم — شوفه بأعلى الصفحة"


def _controls() -> dict:
    with st.sidebar:
        st.markdown('<div class="kicker">إعدادات الرابط</div>', unsafe_allow_html=True)
        with st.container(border=True):
            frequency = st.slider("📡 التردد الحامل (MHz)", 400, 6000, 2400, 100)
            distance_m = st.slider("📏 المسافة (متر)", 10, 1000, 100, 10)
            tx_power = st.slider("⚡ قدرة الإرسال (dBm)", -10, 30, 20, 1)
        with st.container(border=True):
            noise_floor = st.slider("🔊 أرضية الضوضاء (dBm)", -110, -70, -95, 1)
            severity_pct = st.slider("🎚️ شدة الحادث", 0, 100, 100, 5, format="%d%%")
            seed = st.number_input("🎲 بذرة العشوائية", 0, 999999, 42, 1, help="نفس البذرة = نفس القياسات بالضبط.")
        st.markdown('<p class="side-note">كل تغيير يحدّث النتائج فوراً. لا يتصل التطبيق بأي شبكة حقيقية.</p>', unsafe_allow_html=True)
    return dict(frequency=frequency, distance_m=distance_m, tx_power=tx_power, noise_floor=noise_floor,
                severity_pct=severity_pct, seed=int(seed))


def render_lab() -> None:
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash)
    c = _controls()

    left, right = st.columns([1, 1.35], gap="large")
    with right:
        st.markdown(
            f'''<div class="panel"><div class="kicker">FREE LAB · المختبر الحر</div>
            <div class="title-xl">جرّب بنفسك <span class="gold">وشوف الأثر</span></div>
            <p class="lead">اختر مشتبهاً، غيّر التردد والمسافة والضوضاء من الشريط الجانبي، وراقب كيف تتغير البصمة.</p>
            <div class="meta" style="margin-top:10px"><span class="chip">📡 {c["frequency"]:,} MHz</span><span class="chip">📏 {c["distance_m"]} m</span>
            <span class="chip">⚡ {c["tx_power"]} dBm</span><span class="chip">🎚️ {c["severity_pct"]}%</span></div></div>''',
            unsafe_allow_html=True,
        )
        st.write("")
        suspect = st.segmented_control(
            "المشتبه", SUSPECTS, default=SUSPECTS[0], key="lab_suspect",
            format_func=lambda n: f"{SUSPECT_PROFILES[n]['avatar']} {person(n)}", label_visibility="collapsed",
        ) or SUSPECTS[0]
        p = SUSPECT_PROFILES[suspect]
        st.markdown(f'<div class="panel" style="padding:12px 16px"><b style="color:{p["color"]}">{p["avatar"]} {p["name"]} · {escape(p["role"])} — {escape(p["method"])} ({p["english"]})</b>'
                    f'<p class="lead" style="font-size:.88rem">{escape(p["modus"])} <b>البصمة:</b> {escape(p["tell"])}</p></div>',
                    unsafe_allow_html=True)

    params = LinkParams(tx_power_dbm=float(c["tx_power"]), freq_mhz=float(c["frequency"]),
                        dist_km=c["distance_m"] / 1000.0, noise_dbm=float(c["noise_floor"]))
    df = run_simulation(suspect, params, seed=c["seed"], severity=c["severity_pct"] / 100.0)
    stats = compare_phases(df)
    verdict = rank_suspects(df)

    with right:
        st.write("")
        st.markdown(f'<div class="verdict-box"><div class="kicker">حكم المحرك</div><h2>{escape(person(verdict["verdict"]) if verdict["verdict"] in SUSPECT_PROFILES else "الرابط سليم")}</h2>'
                    f'<p class="lead">درجة مطابقة الأدلة: <b>{verdict["confidence"]}%</b></p></div>', unsafe_allow_html=True)
        st.write("")
        st.button("🔊 خلّي الدكتور يعلن الحكم", key="lab_announce", type="primary", on_click=_announce, args=(verdict["verdict"],), width="stretch")

    with left:
        line_key = st.session_state.get("lab_line", "lab_welcome")
        doctor_stage(text=LINES[line_key], line_key=line_key,
                     gesture="present" if line_key.startswith("lab_verdict") else "wave",
                     serial=f"lab-{st.session_state.get('lab_serial', 0)}", height=560, key="doctor_lab")

    section("القياسات اللحظية", "LIVE")
    step = st.slider("لحظة القياس", 0, len(df) - 1, 25, 1)
    now = df.iloc[step]
    cards = [
        ("قوة الإشارة RSSI", f"{now['rssi_dbm']:.1f} dBm", now["phase"]),
        ("SNR", f"{now['snr_db']:.1f} dB", "جودة الرابط"),
        ("فقدان الحزم", f"{now['packet_loss_pct']:.1f}%", "تقدير تعليمي"),
        ("الضوضاء", f"{now['noise_power_dbm']:.1f} dBm", "أرضية الضوضاء"),
    ]
    st.markdown('<section class="metrics-grid">' + "".join(
        f'<article class="metric"><div class="metric-label">{escape(a)}</div><div class="metric-value">{escape(b)}</div><div class="metric-note">{escape(str(n))}</div></article>'
        for a, b, n in cards) + "</section>", unsafe_allow_html=True)

    tabs = st.tabs(["📡 نبض الرابط", "🧩 بصمات الأدلة", "🌐 التغطية", "🔭 QPSK / BER", "⚖️ الأدلة والحكم", "📄 التقرير"])
    with tabs[0]:
        a, b = st.columns([1.7, 1], gap="medium")
        with a:
            st.plotly_chart(create_interactive_heartbeat(df, current_step=step), config=PLOT, width="stretch")
        with b:
            st.session_state.setdefault("mentor_hint_level", 0)
            note = mentor_guidance(phase=str(now["phase"]), rssi_delta=float(stats["rssi_dbm"]["delta"]),
                                   snr_delta=float(stats["snr_db"]["delta"]), rssi_std_ratio=float(stats["rssi_dbm"]["std_ratio"]),
                                   hint_level=int(st.session_state["mentor_hint_level"]))
            st.markdown(f'<div class="panel"><div class="kicker">ملاحظة المشرف</div><p class="lead" style="font-size:.9rem">{escape(note)}</p></div>', unsafe_allow_html=True)
            st.write("")
            if st.button("تلميح آخر", key="mentor_next_hint", width="stretch"):
                st.session_state["mentor_hint_level"] = (st.session_state["mentor_hint_level"] + 1) % 3
                st.rerun()
            m1, m2 = st.columns(2)
            m1.metric("تغيّر RSSI", f"{stats['rssi_dbm']['delta']:+.1f} dB")
            m2.metric("تغيّر SNR", f"{stats['snr_db']['delta']:+.1f} dB")
    with tabs[1]:
        keys = list(CHARTS)
        for row in range(0, len(keys), 2):
            cols = st.columns(2, gap="medium")
            for col, key in zip(cols, keys[row:row + 2]):
                col.plotly_chart(CHARTS[key](df), config={"displayModeBar": False}, width="stretch", key=f"lab_{key}")
    with tabs[2]:
        m1, m2 = st.columns([1, 1.3])
        view_mode = m1.radio("العرض", ["2D الخريطة الرادارية", "3D المجسم الطيفي"], horizontal=True)
        layer = m2.radio("الطبقة", ["RSSI · قوة الإشارة", "SNR · جودة الرابط"], horizontal=True)
        st.plotly_chart(create_rich_heatmap(params, suspect=suspect, incident_t=c["severity_pct"] / 100.0, view_mode=view_mode,
                                            metric="SNR" if layer.startswith("SNR") else "RSSI"), config=PLOT, width="stretch")
    with tabs[3]:
        base_snr = float(df[df["phase"] == "أساسي"]["snr_db"].mean())
        inc_snr = float(df[df["phase"] == "حادث"]["snr_db"].mean())
        q1, q2 = st.columns(2)
        q1.plotly_chart(create_rich_constellation(base_snr, n_symbols=450, seed=c["seed"]), config=PLOT, width="stretch")
        q2.plotly_chart(create_rich_constellation(inc_snr, n_symbols=450, seed=c["seed"] + 1), config=PLOT, width="stretch")
        st.plotly_chart(create_interactive_ber(current_snr=inc_snr, baseline_snr=base_snr), config=PLOT, width="stretch")
    with tabs[4]:
        e1, e2 = st.columns([1.1, 1], gap="medium")
        with e1:
            for item in verdict["evidence"]:
                st.markdown(f"- **{item['emoji']} {item['text']}** — يدعم: {item['supports']}")
            st.dataframe(pd.DataFrame([
                {"المقياس": "RSSI (dBm)", "قبل": stats["rssi_dbm"]["baseline_mean"], "أثناء": stats["rssi_dbm"]["incident_mean"], "التغير": stats["rssi_dbm"]["delta"]},
                {"المقياس": "SNR (dB)", "قبل": stats["snr_db"]["baseline_mean"], "أثناء": stats["snr_db"]["incident_mean"], "التغير": stats["snr_db"]["delta"]},
                {"المقياس": "الضوضاء (dBm)", "قبل": stats["noise_power_dbm"]["baseline_mean"], "أثناء": stats["noise_power_dbm"]["incident_mean"], "التغير": stats["noise_power_dbm"]["delta"]},
            ]), hide_index=True, width="stretch")
        with e2:
            spider = {
                "power_drop": abs(min(0.0, stats["rssi_dbm"]["delta"])) / 25.0,
                "snr_drop": abs(min(0.0, stats["snr_db"]["delta"])) / 25.0,
                "fluctuation": min(1.0, max(0.0, (stats["rssi_dbm"]["std_ratio"] - 1.0) / 8.0)),
                "drift": abs(min(0.0, stats["rssi_slope"])) / 0.8,
                "packet_loss": stats["packet_loss_pct"]["incident_mean"] / 100.0,
            }
            st.plotly_chart(create_interactive_radar(spider, suspect_name=verdict["verdict"]), config=PLOT, width="stretch")
    with tabs[5]:
        report = generate_case_summary_text(df, verdict)
        st.text_area("ملف القضية", report, height=300)
        d1, d2 = st.columns(2)
        d1.download_button("⬇️ التقرير النصي", report, file_name="TAYF_case_report.txt", mime="text/plain", width="stretch")
        d2.download_button("⬇️ القياسات CSV", export_dataframe_csv(df), file_name="TAYF_signal_measurements.csv", mime="text/csv", width="stretch")
