"""طيف — مخططات الأدلة في وضع اللعبة (هوية بصرية موحّدة: حبر + ذهبي + فيروزي)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

INK = "#070B14"
GOLD = "#F2C46D"
TEAL = "#3DDBC4"
CRIMSON = "#FF5A6A"
VIOLET = "#8B7CF6"
TEXT = "#E8EEF6"
MUTED = "#8A9BB4"
GRID = "rgba(255,255,255,0.06)"


def _layout(fig: go.Figure, title: str, y_title: str, height: int = 270) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0.98, xanchor="right", font=dict(size=14, color=TEXT)),
        height=height,
        margin=dict(l=48, r=18, t=46, b=38),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.015)",
        font=dict(family="IBM Plex Sans Arabic, Segoe UI, sans-serif", color=MUTED, size=11),
        legend=dict(orientation="h", y=1.12, x=0, font=dict(color=MUTED, size=10), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#111A2E", bordercolor=GOLD, font=dict(color=TEXT)),
        xaxis=dict(title="الزمن (ثانية)", gridcolor=GRID, zeroline=False),
        yaxis=dict(title=y_title, gridcolor=GRID, zeroline=False),
    )
    return fig


def _incident_band(fig: go.Figure, df: pd.DataFrame) -> None:
    start = float(df.loc[df["phase"] == "حادث", "timestamp_s"].min())
    end = float(df["timestamp_s"].max())
    fig.add_vrect(x0=start - 0.5, x1=end + 0.5, fillcolor=CRIMSON, opacity=0.07, line_width=0,
                  annotation_text="الحادث", annotation_position="top left",
                  annotation_font=dict(color=CRIMSON, size=10))


def _phase_lines(fig: go.Figure, df: pd.DataFrame, column: str, color: str) -> None:
    for phase, dash in (("أساسي", "dot"), ("حادث", "dash")):
        part = df[df["phase"] == phase]
        fig.add_trace(go.Scatter(
            x=[part["timestamp_s"].min(), part["timestamp_s"].max()], y=[part[column].mean()] * 2,
            mode="lines", line=dict(color=color, width=1.2, dash=dash), opacity=0.7,
            name=f"متوسط {phase}", hoverinfo="skip",
        ))


def _line(df: pd.DataFrame, column: str, color: str, title: str, y_title: str, name: str) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=df["timestamp_s"], y=df[column], mode="lines+markers", name=name,
        line=dict(color=color, width=2.4, shape="spline", smoothing=0.5),
        marker=dict(size=4, color=color), fill="tozeroy" if column == "packet_loss_pct" else None,
        hovertemplate="t=%{x}s<br>%{y:.1f}<extra></extra>",
    ))
    _incident_band(fig, df)
    _phase_lines(fig, df, column, color)
    return _layout(fig, title, y_title)


def chart_rssi(df):
    return _line(df, "rssi_dbm", TEAL, "🩺 نبض الإشارة — RSSI", "dBm", "RSSI")


def chart_snr(df):
    return _line(df, "snr_db", GOLD, "📶 جودة الرابط — SNR", "dB", "SNR")


def chart_noise(df):
    return _line(df, "noise_power_dbm", VIOLET, "🔊 أرضية الضوضاء", "dBm", "الضوضاء")


def chart_packets(df):
    colors = [TEAL if p == "أساسي" else CRIMSON for p in df["phase"]]
    fig = go.Figure(go.Bar(x=df["timestamp_s"], y=df["packet_loss_pct"], marker_color=colors, name="فقدان الحزم",
                           hovertemplate="t=%{x}s<br>%{y:.1f}%<extra></extra>"))
    _incident_band(fig, df)
    return _layout(fig, "📦 الحزم المفقودة", "%")


def chart_fluct(df):
    """Detrended residuals: how much the signal shivers around its own trend."""
    fig = go.Figure()
    for phase, color in (("أساسي", TEAL), ("حادث", CRIMSON)):
        part = df[df["phase"] == phase]
        x = np.arange(len(part))
        fit = np.polyval(np.polyfit(x, part["rssi_dbm"].to_numpy(), 1), x)
        fig.add_trace(go.Bar(x=part["timestamp_s"], y=part["rssi_dbm"].to_numpy() - fit, marker_color=color,
                             name=f"تذبذب {phase}", hovertemplate="t=%{x}s<br>%{y:+.2f} dB<extra></extra>"))
    return _layout(fig, "〰️ بصمة التذبذب (بعد إزالة الاتجاه)", "dB")


def chart_slope(df):
    inc = df[df["phase"] == "حادث"]
    x = inc["timestamp_s"].to_numpy(dtype=float)
    slope, intercept = np.polyfit(x, inc["rssi_dbm"].to_numpy(), 1)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["timestamp_s"], y=df["rssi_dbm"], mode="markers", name="RSSI",
                             marker=dict(color=TEAL, size=6, opacity=0.75)))
    fig.add_trace(go.Scatter(x=x, y=slope * x + intercept, mode="lines", name="خط الميل",
                             line=dict(color=GOLD, width=3)))
    fig.add_annotation(x=x[-1], y=slope * x[-1] + intercept, text=f"الميل {slope:+.2f} dB/s",
                       showarrow=True, arrowcolor=GOLD, font=dict(color=GOLD, size=12), ax=-60, ay=-30)
    _incident_band(fig, df)
    return _layout(fig, "📉 ميل الانحدار أثناء الحادث", "dBm")


def chart_qpsk(df, n: int = 360, seed: int = 3):
    rng = np.random.default_rng(seed)
    ideal = np.array([1 + 1j, -1 + 1j, -1 - 1j, 1 - 1j]) / np.sqrt(2)
    fig = go.Figure()
    for phase, color in (("أساسي", TEAL), ("حادث", CRIMSON)):
        snr_db = float(df.loc[df["phase"] == phase, "snr_db"].mean())
        sigma = np.sqrt(1 / (2 * 10 ** (max(snr_db, -5) / 10)))
        symbols = ideal[rng.integers(0, 4, n)] + sigma * (rng.normal(size=n) + 1j * rng.normal(size=n))
        fig.add_trace(go.Scatter(x=symbols.real, y=symbols.imag, mode="markers", name=f"{phase} (SNR {snr_db:.0f} dB)",
                                 marker=dict(color=color, size=4, opacity=0.55)))
    fig.add_trace(go.Scatter(x=ideal.real, y=ideal.imag, mode="markers", name="المواقع المثالية",
                             marker=dict(color=GOLD, size=12, symbol="x")))
    fig = _layout(fig, "🔭 كوكبة QPSK — قبل وأثناء", "Q", height=300)
    fig.update_xaxes(title="I", range=[-2.2, 2.2])
    fig.update_yaxes(range=[-2.2, 2.2], scaleanchor="x", scaleratio=1)
    return fig


CHARTS = {
    "rssi": chart_rssi, "snr": chart_snr, "noise": chart_noise, "fluct": chart_fluct,
    "slope": chart_slope, "packets": chart_packets, "qpsk": chart_qpsk,
}
