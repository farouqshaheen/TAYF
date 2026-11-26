"""طيف — نظام التصميم: حبر ليلي + ذهبي فاخر + فيروزي الإشارة."""
from __future__ import annotations

import streamlit as st

CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Reem+Kufi:wght@500;600;700&display=swap');
:root{
  --ink:#070B14; --ink2:#0B1220; --panel:rgba(17,26,46,.72); --panel-solid:#111A2E;
  --line:rgba(242,196,109,.14); --line2:rgba(255,255,255,.07);
  --gold:#F2C46D; --gold2:#D9963A; --teal:#3DDBC4; --crimson:#FF5A6A; --violet:#8B7CF6;
  --text:#E8EEF6; --muted:#8A9BB4; --soft:#B9C6D8;
  --r:18px;
}
html, body, .stApp, [data-testid="stSidebar"]{ font-family:'IBM Plex Sans Arabic','Segoe UI',system-ui,sans-serif; direction:rtl; }
.stApp{
  color:var(--text);
  background:
    radial-gradient(900px 520px at 85% -10%, rgba(242,196,109,.10), transparent 60%),
    radial-gradient(800px 600px at 0% 20%, rgba(61,219,196,.07), transparent 60%),
    radial-gradient(1200px 700px at 50% 120%, rgba(139,124,246,.08), transparent 60%),
    linear-gradient(180deg,#070B14 0%,#060912 100%);
}
.stApp::before{ /* faint blueprint grid */
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
  background-image:linear-gradient(rgba(255,255,255,.022) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.022) 1px,transparent 1px);
  background-size:44px 44px; mask-image:radial-gradient(ellipse at 50% 30%,#000 30%,transparent 80%);
}
[data-testid="stHeader"]{ background:rgba(7,11,20,.7); backdrop-filter:blur(10px); }
.block-container{ max-width:1480px; padding:4.2rem clamp(.8rem,2.4vw,2.2rem) 3rem; position:relative; z-index:1; }
h1,h2,h3,h4{ font-family:'Reem Kufi','IBM Plex Sans Arabic',sans-serif; letter-spacing:0; color:var(--text); }
p, li{ color:var(--soft); }
small, [data-testid="stCaption"]{ color:var(--muted)!important; }

/* ---------- buttons ---------- */
.stButton>button, [data-testid="stDownloadButton"] button{
  border-radius:12px; font-weight:600; border:1px solid var(--line); color:var(--text);
  background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.015));
  transition:transform .18s, box-shadow .18s, border-color .18s, background .18s;
}
.stButton>button:hover{ border-color:rgba(242,196,109,.55); color:#fff; transform:translateY(-1px); box-shadow:0 8px 22px rgba(0,0,0,.35); }
.stButton>button[kind="primary"]{
  color:#1A1206; border:0; font-weight:700;
  background:linear-gradient(135deg,#FFE3A3 0%,var(--gold) 35%,var(--gold2) 100%);
  box-shadow:0 10px 28px rgba(242,196,109,.22), inset 0 1px rgba(255,255,255,.5);
}
.stButton>button[kind="primary"] *{ color:#1A1206!important; font-weight:800; }
.stButton>button[kind="primary"]:hover{ color:#1A1206; box-shadow:0 14px 34px rgba(242,196,109,.32); }
.stButton>button:disabled{ opacity:.45; transform:none; box-shadow:none; }
[class*="st-key-accuse_"] .stButton>button{ border-color:rgba(255,90,106,.45); color:#FFD9DD; background:linear-gradient(180deg,rgba(255,90,106,.16),rgba(255,90,106,.05)); }
[class*="st-key-accuse_"] .stButton>button:hover{ border-color:var(--crimson); box-shadow:0 10px 26px rgba(255,90,106,.25); }

/* ---------- generic panels ---------- */
.panel{ position:relative; border:1px solid var(--line); border-radius:var(--r); padding:18px 20px; background:var(--panel); backdrop-filter:blur(8px); box-shadow:0 20px 50px rgba(0,0,0,.28), inset 0 1px rgba(255,255,255,.03); }
.kicker{ color:var(--gold); font-size:.74rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }
.title-xl{ font-family:'Reem Kufi',sans-serif; font-size:clamp(1.7rem,3.2vw,2.6rem); line-height:1.25; margin:.2rem 0 .4rem; color:var(--text); }
.title-xl .gold{ color:var(--gold); text-shadow:0 0 28px rgba(242,196,109,.25); }
.lead{ color:var(--soft); font-size:1rem; line-height:1.9; margin:0; }
.chip{ display:inline-flex; align-items:center; gap:6px; padding:5px 11px; border-radius:99px; border:1px solid var(--line2); background:rgba(255,255,255,.03); color:var(--soft); font-size:.76rem; }
.divider{ height:1px; background:linear-gradient(90deg,transparent,var(--line),transparent); margin:18px 0; }
.section-title{ display:flex; align-items:center; gap:10px; margin:22px 0 10px; }
.section-title h3{ margin:0; font-size:1.25rem; }
.section-title .bar{ flex:1; height:1px; background:linear-gradient(270deg,var(--line),transparent); }

/* ---------- HUD ---------- */
.hud{ display:grid; grid-template-columns:auto 1fr auto; gap:16px; align-items:center; padding:12px 18px; border-radius:16px; border:1px solid var(--line); background:linear-gradient(135deg,rgba(242,196,109,.08),rgba(17,26,46,.8) 40%); margin-bottom:16px; }
.hud-case{ display:flex; align-items:center; gap:12px; }
.hud-case .num{ font-family:'Reem Kufi'; font-size:1.6rem; color:var(--gold); }
.hud-case b{ display:block; color:var(--text); font-size:1rem; }
.hud-case span{ color:var(--muted); font-size:.78rem; }
.hud-steps{ display:flex; gap:6px; justify-content:center; }
.hud-steps i{ width:34px; height:6px; border-radius:6px; background:rgba(255,255,255,.08); }
.hud-steps i.done{ background:var(--teal); box-shadow:0 0 10px rgba(61,219,196,.5); }
.hud-steps i.now{ background:var(--gold); box-shadow:0 0 10px rgba(242,196,109,.6); }
.hud-stats{ display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; }
.stat{ min-width:84px; text-align:center; padding:6px 12px; border-radius:12px; border:1px solid var(--line2); background:rgba(0,0,0,.18); }
.stat small{ display:block; color:var(--muted)!important; font-size:.66rem; }
.stat b{ font-size:1.05rem; color:var(--text); }
.stat.gold b{ color:var(--gold); }
.hearts{ letter-spacing:2px; font-size:1rem; }

/* ---------- case file ---------- */
.casefile{ position:relative; overflow:hidden; text-align:right; border-radius:var(--r); padding:22px 24px; border:1px solid rgba(242,196,109,.28);
  background:linear-gradient(160deg,rgba(43,33,15,.55),rgba(17,26,46,.85) 45%); }
.casefile::after{ content:"سري للغاية"; position:absolute; top:26px; left:18px; transform:rotate(-12deg); padding:4px 16px;
  border:2px solid rgba(255,90,106,.75); color:rgba(255,90,106,.85); font-weight:800; font-size:.9rem; border-radius:6px; letter-spacing:.06em; }
.casefile .icon{ font-size:2.2rem; }
.casefile h2{ margin:.3rem 0 .2rem; font-size:1.7rem; }
.meta{ display:flex; gap:8px; flex-wrap:wrap; margin:8px 0 12px; }

/* ---------- clue notebook ---------- */
.clue{ border-radius:14px; padding:12px 14px; border:1px dashed rgba(255,255,255,.12); background:rgba(0,0,0,.18); min-height:92px; }
.clue .h{ display:flex; align-items:center; gap:8px; color:var(--soft); font-weight:600; }
.clue .h .ic{ font-size:1.2rem; filter:grayscale(1) opacity(.6); }
.clue .cost{ margin-inline-start:auto; color:var(--gold); font-size:.72rem; }
.clue p{ margin:6px 0 0; font-size:.8rem; color:var(--muted); line-height:1.6; }
.clue.open{ border:1px solid rgba(61,219,196,.35); background:linear-gradient(160deg,rgba(61,219,196,.08),rgba(0,0,0,.15)); }
.clue.open .ic{ filter:none; }
.clue.open p{ color:var(--text); }

/* ---------- suspects lineup ---------- */
.suspect{ position:relative; overflow:hidden; text-align:center; border-radius:18px; padding:16px 12px 12px; border:1px solid var(--line2);
  background:
    repeating-linear-gradient(0deg,rgba(255,255,255,.035) 0 1px,transparent 1px 22px),
    linear-gradient(180deg,rgba(17,26,46,.9),rgba(9,14,26,.95));
  transition:transform .25s, box-shadow .25s; }
.suspect:hover{ transform:translateY(-3px); box-shadow:0 18px 40px rgba(0,0,0,.4); }
.suspect .face{ width:74px; height:74px; margin:4px auto 8px; display:grid; place-items:center; font-size:2.2rem; border-radius:50%;
  background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.14),rgba(0,0,0,.25)); border:2px solid var(--accent); box-shadow:0 0 24px color-mix(in srgb,var(--accent) 35%,transparent); }
.suspect b{ display:block; font-family:'Reem Kufi'; font-size:1.15rem; color:var(--text); }
.suspect .en{ color:var(--accent); font-size:.72rem; letter-spacing:.08em; }
.suspect .alias{ color:var(--muted); font-size:.74rem; margin-top:2px; }
.suspect .tell{ margin-top:8px; font-size:.74rem; color:var(--soft); line-height:1.55; min-height:4.7em; }
.suspect.cleared{ filter:grayscale(.9) brightness(.7); }
.stamp{ position:absolute; top:44%; left:50%; transform:translate(-50%,-50%) rotate(-14deg); padding:4px 14px; border:3px solid; border-radius:8px;
  font-weight:900; font-size:1.25rem; letter-spacing:.05em; background:rgba(7,11,20,.55); animation:stamp .45s cubic-bezier(.2,1.6,.4,1) both; }
.stamp.red{ color:var(--crimson); border-color:var(--crimson); }
.stamp.gray{ color:#cfd6e0; border-color:#cfd6e0; }
@keyframes stamp{ from{ transform:translate(-50%,-50%) rotate(-14deg) scale(2.4); opacity:0; } to{ transform:translate(-50%,-50%) rotate(-14deg) scale(1); opacity:1; } }

/* ---------- reveal / victory ---------- */
.reveal{ border-radius:var(--r); padding:22px; border:1px solid rgba(242,196,109,.45); background:linear-gradient(150deg,rgba(242,196,109,.14),rgba(17,26,46,.9) 55%); text-align:center; position:relative; overflow:hidden; }
.reveal .big{ font-size:3.2rem; }
.reveal h2{ margin:.2rem 0; font-size:2rem; color:var(--gold); }
.reveal .quote{ margin:12px auto 0; max-width:620px; color:var(--text); font-size:1rem; line-height:1.9; }
.reveal .catch{ display:inline-block; margin-top:12px; padding:6px 16px; border-radius:99px; background:rgba(255,90,106,.14); border:1px solid rgba(255,90,106,.5); color:#FFD0D5; font-weight:700; }
.points{ display:flex; gap:10px; justify-content:center; flex-wrap:wrap; margin-top:14px; }
.badge{ display:inline-flex; flex-direction:column; align-items:center; gap:4px; padding:16px 26px; border-radius:20px; border:1px solid rgba(242,196,109,.5); background:radial-gradient(circle at 50% 0%,rgba(242,196,109,.25),rgba(17,26,46,.9) 70%); }
.badge .icon{ font-size:2.6rem; }
.badge b{ font-family:'Reem Kufi'; font-size:1.4rem; color:var(--gold); }
.confetti{ position:absolute; inset:0; pointer-events:none; overflow:hidden; }
.confetti i{ position:absolute; top:-12px; width:8px; height:14px; border-radius:2px; opacity:.9; animation:fall 3.2s linear infinite; }
@keyframes fall{ to{ transform:translateY(520px) rotate(540deg); opacity:.2; } }

/* ---------- difficulty picker & intro ---------- */
.intro{ padding:26px 28px; }
.diff{ border-radius:16px; padding:14px; border:1px solid var(--line2); background:rgba(0,0,0,.2); text-align:center; min-height:104px; }
.diff b{ display:block; font-family:'Reem Kufi'; font-size:1.1rem; color:var(--text); }
.diff span{ color:var(--muted); font-size:.78rem; }
.diff.on{ border-color:var(--gold); background:linear-gradient(160deg,rgba(242,196,109,.14),rgba(0,0,0,.2)); }
.howto{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin-top:14px; }
.howto div{ border:1px solid var(--line2); border-radius:14px; padding:12px; background:rgba(0,0,0,.15); font-size:.8rem; color:var(--soft); }
.howto b{ display:block; color:var(--gold); font-size:1.2rem; }

/* ---------- lab ---------- */
.metrics-grid{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin:8px 0 14px; }
.metric{ border:1px solid var(--line2); border-radius:16px; padding:14px 16px; background:var(--panel); }
.metric-label{ color:var(--muted); font-size:.8rem; }
.metric-value{ font-size:1.7rem; font-weight:700; margin-top:6px; direction:ltr; text-align:right; color:var(--text); }
.metric-note{ color:var(--muted); font-size:.72rem; }
.verdict-box{ border:1px solid rgba(242,196,109,.45); border-radius:16px; padding:16px 18px; background:linear-gradient(135deg,rgba(242,196,109,.12),rgba(17,26,46,.9)); }
.verdict-box h2{ color:var(--gold); margin:.2rem 0; }
div[data-testid="stPlotlyChart"]{ border:1px solid var(--line2); border-radius:16px; overflow:hidden; background:rgba(9,14,26,.6); }
[data-testid="stTabs"] [role="tablist"]{ gap:.3rem; }
[data-testid="stTabs"] button[role="tab"]{ font-weight:600; }
[data-testid="stTabs"] button[aria-selected="true"]{ color:var(--gold)!important; }

/* ---------- sidebar dossier ---------- */
[data-testid="stSidebar"]{ background:linear-gradient(180deg,#0B1220,#070B14); overflow:hidden; }
[data-testid="stSidebarContent"]{ border-left:1px solid var(--line); }
.brand{ display:flex; align-items:center; gap:12px; padding:6px 2px 14px; }
.brand .logo{ width:46px; height:46px; border-radius:14px; display:grid; place-items:center; font-size:1.4rem;
  background:#121836; border:2px solid rgba(242,196,109,.55); box-shadow:0 0 24px rgba(242,196,109,.18); }
.brand .logo img{ width:34px; height:34px; image-rendering:pixelated; display:block; }
.brand b{ font-family:'Reem Kufi'; font-size:1.35rem; color:var(--text); display:block; line-height:1.1; }
.brand span{ color:var(--muted); font-size:.72rem; }
.dossier{ border:1px solid var(--line); border-radius:16px; padding:14px; background:rgba(17,26,46,.65); margin:8px 0; }
.dossier .rank{ display:flex; align-items:center; gap:10px; }
.dossier .rank .ic{ font-size:1.8rem; }
.dossier .rank b{ color:var(--gold); font-family:'Reem Kufi'; font-size:1.05rem; display:block; }
.dossier .rank span{ color:var(--muted); font-size:.72rem; }
.dossier .rows{ display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-top:10px; }
.dossier .rows div{ background:rgba(0,0,0,.22); border-radius:10px; padding:7px 9px; font-size:.72rem; color:var(--muted); }
.dossier .rows b{ display:block; color:var(--text); font-size:.95rem; }
.caselist{ list-style:none; padding:0; margin:8px 0 0; }
.caselist li{ display:flex; align-items:center; gap:8px; padding:7px 4px; border-bottom:1px dashed var(--line2); font-size:.82rem; color:var(--soft); }
.caselist li .st{ margin-inline-start:auto; font-size:.72rem; color:var(--muted); }
.caselist li.done .st{ color:var(--teal); }
.caselist li.now{ color:var(--gold); }
.side-note{ color:var(--muted); font-size:.72rem; line-height:1.6; }

/* ---------- level map ---------- */
.map-stats{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin-top:14px; }
.map-stats div{ border:1px solid var(--line2); border-radius:12px; padding:9px 12px; background:rgba(0,0,0,.2); }
.map-stats small{ display:block; color:var(--muted)!important; font-size:.7rem; }
.map-stats b{ color:var(--gold); font-size:1.02rem; }
.level{ position:relative; border-radius:18px; padding:14px 14px 12px; min-height:236px; border:1px solid var(--line2);
  background:linear-gradient(170deg,rgba(17,26,46,.92),rgba(9,14,26,.95)); transition:transform .25s, box-shadow .25s, border-color .25s; }
.level:hover{ transform:translateY(-3px); box-shadow:0 18px 40px rgba(0,0,0,.4); }
.level.open{ border-color:rgba(242,196,109,.55); box-shadow:0 0 0 1px rgba(242,196,109,.15), 0 14px 34px rgba(242,196,109,.08); }
.level.done{ border-color:rgba(61,219,196,.4); }
.level.locked{ filter:grayscale(.85) brightness(.62); }
.lv-top{ display:flex; justify-content:space-between; align-items:center; font-size:.7rem; color:var(--muted); }
.lv-num{ color:var(--gold); font-weight:700; letter-spacing:.04em; }
.lv-icon{ font-size:2.1rem; margin:8px 0 2px; }
.level b{ display:block; font-family:'Reem Kufi'; font-size:1.12rem; color:var(--text); }
.lv-place{ color:var(--muted); font-size:.74rem; margin-top:2px; }
.level p{ font-size:.76rem; line-height:1.6; margin:8px 0 6px; min-height:3.6em; }
.lv-stars .st{ font-size:1.1rem; color:rgba(255,255,255,.14); margin-inline-end:2px; }
.lv-stars .st.on{ color:var(--gold); text-shadow:0 0 12px rgba(242,196,109,.6); }
.big-stars .st{ font-size:2rem; }
.tip{ border:1px solid rgba(242,196,109,.35); background:rgba(242,196,109,.08); border-radius:12px; padding:10px 14px; color:var(--soft); font-size:.86rem; margin-bottom:10px; }
.intro{ position:relative; overflow:hidden; }



/* ---------- top bar (replaces the sidebar in the game) ---------- */
.st-key-topbar{ border:1px solid var(--line); border-radius:16px; padding:8px 14px; margin-bottom:14px;
  background:linear-gradient(135deg,rgba(242,196,109,.07),rgba(17,26,46,.85) 40%); }
.st-key-topbar .brand{ padding:0; }
.st-key-topbar .brand .logo{ width:40px; height:40px; }
.st-key-topbar .brand b{ font-size:1.15rem; }
.st-key-topbar .brand span{ font-size:.66rem; }
.tb-stats{ display:flex; gap:8px; flex-wrap:wrap; justify-content:center; }
.tb-stats span{ padding:5px 12px; border-radius:99px; background:rgba(0,0,0,.22); border:1px solid var(--line2); color:var(--muted); font-size:.8rem; }
.tb-stats b{ color:var(--gold); }
.block-container{ padding-top:3.2rem!important; }
/* ---------- matching board ---------- */
.clue .mean{ display:block; margin-top:4px; color:var(--gold); font-weight:700; font-size:.8rem; }
.board{ border:1px solid var(--line); border-radius:var(--r); padding:14px; background:var(--panel); overflow-x:auto; }
.board .grid{ display:grid; grid-template-columns:minmax(170px,2.2fr) minmax(110px,1.2fr) repeat(4,minmax(86px,1fr)); gap:6px; min-width:720px; }
.board .bq{ display:flex; align-items:center; font-weight:600; color:var(--text); font-size:.86rem; padding:8px 6px; }
.board .ba{ display:grid; place-items:center; text-align:center; font-size:.8rem; color:var(--muted); border-radius:10px; padding:6px; }
.board .ba.lock{ border:1px dashed rgba(255,255,255,.15); }
.board .ba.on{ font-weight:800; font-size:1rem; }
.board .ba.on.y{ color:#1a1206; background:var(--gold); }
.board .ba.on.n{ color:var(--text); background:rgba(255,255,255,.08); }
.board .bs{ display:flex; flex-direction:column; align-items:center; gap:2px; font-family:'Reem Kufi'; color:var(--text); font-size:.92rem; padding:6px 0;
  border-bottom:2px solid var(--accent); }
.board .bs span{ font-size:1.5rem; }
.board .bc{ display:flex; flex-direction:column; align-items:center; justify-content:center; border-radius:10px; padding:6px 4px; background:rgba(0,0,0,.18); min-height:52px; }
.board .bc small{ font-size:.68rem; color:var(--muted)!important; }
.board .bc b{ font-size:1.2rem; line-height:1.2; }
.board .bc.ok{ background:rgba(61,219,196,.14); } .board .bc.ok b{ color:var(--teal); }
.board .bc.bad{ background:rgba(255,90,106,.14); } .board .bc.bad b{ color:var(--crimson); }
.board .bf{ text-align:center; font-weight:700; font-size:.8rem; padding:8px 4px; border-radius:10px; color:var(--soft); background:rgba(255,255,255,.04); }
.board .bf.out{ color:var(--crimson); text-decoration:line-through; background:rgba(255,90,106,.08); }
.board .bf.win{ color:#1a1206; background:var(--gold); animation:pulseWin 1.4s ease-in-out infinite; }
@keyframes pulseWin{ 50%{ box-shadow:0 0 22px rgba(242,196,109,.6); } }
.board .bnote{ margin-top:10px; padding:10px 12px; border-radius:12px; background:rgba(242,196,109,.08); border:1px solid rgba(242,196,109,.3); color:var(--soft); font-size:.88rem; }
.board .bnote b{ color:var(--gold); }
@media (max-width:1100px){ .howto{ grid-template-columns:repeat(2,minmax(0,1fr)); } .metrics-grid{ grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width:760px){
  .map-stats{ grid-template-columns:1fr; }
  .block-container{ padding:3.9rem .7rem 2rem; }
  .hud{ grid-template-columns:1fr; gap:10px; } .hud-stats{ justify-content:flex-start; } .hud-steps{ justify-content:flex-start; }
  .casefile::after{ font-size:.7rem; }
}
@media (prefers-reduced-motion:reduce){ *,*::before,*::after{ animation-duration:.01ms!important; animation-iteration-count:1!important; } }
</style>
"""



# The pixel version's skin: same layout as main, drawn as a retro game UI
# (square corners, stepped pixel borders, hard drop shadows, chunky buttons).
PIXEL_CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap');
:root{ --r:0px; --px:#2c3470; --pxg:#f2c46d; --pxt:#3ddbc4; --pxr:#ff5a6a; }
.stApp{ background:
  radial-gradient(1px 1px at 12% 18%, #c9d2ff 99%, transparent), radial-gradient(1px 1px at 72% 8%, #c9d2ff 99%, transparent),
  radial-gradient(1px 1px at 38% 64%, #8f9ad8 99%, transparent), radial-gradient(1px 1px at 88% 42%, #8f9ad8 99%, transparent),
  linear-gradient(180deg,#0b1030 0%,#0a0d24 100%) !important; }
.stApp::before{ background-image:linear-gradient(rgba(255,255,255,.028) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.028) 2px,transparent 2px)!important;
  background-size:24px 24px!important; }
[data-testid="stHeader"]{ background:#0b1030; backdrop-filter:none; box-shadow:0 3px 0 var(--px); }
.panel,.casefile,.reveal,.hud,.level,.dossier,.clue,.metric,.verdict-box,.tip,.map-stats div,.stat,.dossier .rows div,.howto div,.diff,
div[data-testid="stPlotlyChart"],[data-testid="stExpander"] details{
  border-radius:0!important; border:0!important; backdrop-filter:none!important; background:#121836!important;
  box-shadow:0 -3px 0 0 var(--px),0 3px 0 0 var(--px),-3px 0 0 0 var(--px),3px 0 0 0 var(--px),6px 8px 0 0 rgba(0,0,0,.45)!important; }
.stat,.dossier .rows div,.map-stats div{ background:#0d1230!important; box-shadow:0 0 0 2px var(--px)!important; }
.casefile,.reveal,.level.open,.verdict-box,.tip{ box-shadow:0 -3px 0 0 var(--pxg),0 3px 0 0 var(--pxg),-3px 0 0 0 var(--pxg),3px 0 0 0 var(--pxg),6px 8px 0 0 rgba(0,0,0,.45)!important; }
.level.done,.clue.open{ box-shadow:0 -3px 0 0 var(--pxt),0 3px 0 0 var(--pxt),-3px 0 0 0 var(--pxt),3px 0 0 0 var(--pxt),6px 8px 0 0 rgba(0,0,0,.45)!important; }
.level:hover{ transform:translateY(-4px); transition:transform .1s steps(2); }
.kicker,.lv-num,.lv-top,.stat small,.map-stats small,.metric-label,.section-title .kicker{ font-family:'Press Start 2P','IBM Plex Sans Arabic',monospace!important; font-size:.6rem!important; letter-spacing:1px!important; }
.title-xl,.casefile h2,.reveal h2,.section-title h3,.level b{ text-shadow:3px 3px 0 #05070f; }
.title-xl .gold{ text-shadow:3px 3px 0 #8a3f12; }
.chip{ border-radius:0!important; border:0!important; background:#0d1230!important; box-shadow:0 0 0 2px var(--px); }
.casefile::after,.stamp,.reveal .catch,.badge{ border-radius:0!important; }
.hud-steps i{ border-radius:0; height:8px; box-shadow:none!important; }
.section-title .bar{ height:4px; background:repeating-linear-gradient(270deg,var(--px) 0 8px,transparent 8px 12px); }
.confetti i{ border-radius:0; }
.stButton>button,[data-testid="stDownloadButton"] button{ border-radius:0!important; border:0!important; background:#2a3470!important; color:#fff!important;
  box-shadow:0 5px 0 #141a40,0 0 0 3px #0b0f24!important; transition:transform .06s steps(2)!important; }
.stButton>button:hover{ transform:translateY(-2px); background:#36428a!important; }
.stButton>button:active{ transform:translateY(4px); box-shadow:0 1px 0 #141a40,0 0 0 3px #0b0f24!important; }
.stButton>button[kind="primary"]{ background:#f2a326!important; box-shadow:0 6px 0 #b26a10,0 0 0 3px #0b0f24!important; }
.stButton>button[kind="primary"] *{ color:#1b1305!important; }
.stButton>button:disabled{ background:#1a2048!important; box-shadow:0 0 0 3px #0b0f24!important; }
[data-testid="stSidebar"]{ background:#0d1230!important; }
[data-testid="stSidebarContent"]{ border-left:4px solid var(--px)!important; }
.brand .logo{ border-radius:0!important; box-shadow:0 0 0 3px var(--pxg)!important; border:0!important; }
[data-testid="stToast"]{ border-radius:0!important; box-shadow:0 0 0 3px var(--pxg)!important; }
[data-testid="stTabs"] button[role="tab"]{ font-family:'Press Start 2P','IBM Plex Sans Arabic',monospace; font-size:.62rem; }
iframe{ border-radius:0!important; }
.board,.st-key-topbar{ border-radius:0!important; border:0!important; background:#121836!important;
  box-shadow:0 -3px 0 0 var(--px),0 3px 0 0 var(--px),-3px 0 0 0 var(--px),3px 0 0 0 var(--px),6px 8px 0 0 rgba(0,0,0,.45)!important; }
.board .ba,.board .bc,.board .bf,.board .bnote,.tb-stats span{ border-radius:0!important; }
.board .bnote{ border:0!important; box-shadow:0 0 0 3px var(--pxg); }
.board .ba.lock{ border:0!important; box-shadow:inset 0 0 0 2px var(--px); }
.board .bs{ border-bottom-width:4px!important; }
.board .bf.win{ animation:pxwin .8s steps(2) infinite!important; }
@keyframes pxwin{ 50%{ background:#ffe08a; } }
.tb-stats span{ border:0!important; box-shadow:0 0 0 2px var(--px); }
</style>
"""


def inject_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(PIXEL_CSS, unsafe_allow_html=True)


def section(title: str, kicker: str = "") -> None:
    k = f'<span class="kicker">{kicker}</span>' if kicker else ""
    st.markdown(f'<div class="section-title">{k}<h3>{title}</h3><span class="bar"></span></div>', unsafe_allow_html=True)


def confetti_html(n: int = 46) -> str:
    import random
    rnd = random.Random(7)
    colors = ["#F2C46D", "#3DDBC4", "#FF5A6A", "#8B7CF6", "#FFE3A3"]
    pieces = "".join(
        f'<i style="left:{rnd.uniform(0, 100):.1f}%;background:{rnd.choice(colors)};animation-delay:{rnd.uniform(0, 3):.2f}s;animation-duration:{rnd.uniform(2.4, 4.2):.2f}s"></i>'
        for _ in range(n)
    )
    return f'<div class="confetti">{pieces}</div>'
