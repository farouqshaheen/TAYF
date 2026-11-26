/* =====================================================================
 * TAYF · per-level cutscenes for the 3D doctor viewer.
 *
 * Beats: title card → the doctor in his office → the case location →
 * the incident (visual symptom matches the physics) → the doctor briefs
 * the detective (his voiced line) → "case file opened" stamp → done.
 *
 * Backdrops are drawn as SVG behind the transparent WebGL canvas, so the
 * real 3D doctor stands *inside* each place; a foreground SVG adds depth
 * (desks, seats, audience heads in front of him).
 * ===================================================================== */

const NS = 'http://www.w3.org/2000/svg';
const C = { ink: '#070b14', gold: '#f2c46d', teal: '#3ddbc4', crimson: '#ff5a6a', violet: '#8b7cf6' };

/* ---------------- tiny SVG helpers (viewBox 1000 × 620) ---------------- */
const esc = (t) => String(t).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
const rect = (x, y, w, h, fill, extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" ${extra}/>`;
const text = (x, y, t, size, fill, extra = '') => `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" text-anchor="middle" direction="rtl" font-family="IBM Plex Sans Arabic, Segoe UI, sans-serif" ${extra}>${esc(t)}</text>`;
const defs = `<defs>
  <linearGradient id="g-warm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a2233"/><stop offset="1" stop-color="#15121d"/></linearGradient>
  <linearGradient id="g-cool" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#122238"/><stop offset="1" stop-color="#0a1322"/></linearGradient>
  <linearGradient id="g-night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1020"/><stop offset="1" stop-color="#05080f"/></linearGradient>
  <linearGradient id="g-day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fb4e6"/><stop offset="1" stop-color="#f3d9a6"/></linearGradient>
  <linearGradient id="g-dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b3a6b"/><stop offset="1" stop-color="#e58a5b"/></linearGradient>
  <linearGradient id="g-screen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a4a6a"/><stop offset="1" stop-color="#0d2a40"/></linearGradient>
  <linearGradient id="g-floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b1620"/><stop offset="1" stop-color="#0c0a10"/></linearGradient>
  <radialGradient id="g-lamp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffe3a3" stop-opacity=".55"/><stop offset="1" stop-color="#ffe3a3" stop-opacity="0"/></radialGradient>
  <radialGradient id="g-glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#3ddbc4" stop-opacity=".45"/><stop offset="1" stop-color="#3ddbc4" stop-opacity="0"/></radialGradient>
</defs>`;

function windowPane(x, y, w, h, sky) {
  const skyline = Array.from({ length: 9 }, (_, i) => {
    const bw = w / 9;
    const bh = 20 + ((i * 37) % 55);
    return rect(x + i * bw, y + h - bh, bw - 3, bh, sky === 'g-night' ? '#0e1830' : '#5d6f86', `opacity=".9"`)
      + (sky === 'g-night' ? rect(x + i * bw + 6, y + h - bh + 8, 4, 4, '#f2c46d', 'opacity=".8"') : '');
  }).join('');
  const orb = sky === 'g-night'
    ? `<circle cx="${x + w * 0.75}" cy="${y + 30}" r="14" fill="#f4efd8"/>`
    : `<circle cx="${x + w * 0.25}" cy="${y + 34}" r="18" fill="#fff4cc" opacity=".9"/>`;
  return `<g>${rect(x - 8, y - 8, w + 16, h + 16, '#3a3140', 'rx="6"')}${rect(x, y, w, h, `url(#${sky})`)}${orb}${skyline}
    ${rect(x + w / 2 - 3, y, 6, h, '#3a3140')}${rect(x, y + h / 2 - 3, w, 6, '#3a3140')}</g>`;
}

function bookshelf(x, y, w, h, metal = false) {
  const rows = 4;
  let books = '';
  const palette = metal ? ['#8d99ab', '#6f7b8d', '#a3adbc'] : ['#b5523b', '#3d6a8c', '#c9a14a', '#4b7a55', '#7a4b7a', '#d6d0c4'];
  for (let r = 0; r < rows; r += 1) {
    let cx = x + 8;
    let k = r * 7;
    while (cx < x + w - 14) {
      const bw = 9 + (k * 13) % 9;
      const bh = h / rows - 14 - (k * 7) % 12;
      books += rect(cx, y + (r + 1) * (h / rows) - bh - 4, bw, bh, palette[k % palette.length], 'rx="1.5"');
      cx += bw + 2;
      k += 1;
    }
  }
  const shelves = Array.from({ length: rows + 1 }, (_, r) => rect(x, y + r * (h / rows) - 3, w, 6, metal ? '#9aa6b6' : '#5b4636')).join('');
  return `<g>${rect(x, y, w, h, metal ? '#2a3340' : '#2b2119')}${books}${shelves}</g>`;
}

function screenBox(x, y, w, h, label, live = true) {
  return `<g id="cs-screen">
    <rect x="${x - 6}" y="${y - 6}" width="${w + 12}" height="${h + 12}" rx="8" fill="#0a0f18" stroke="#2b3c52"/>
    <rect id="cs-screen-face" x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="url(#g-screen)"/>
    <g id="cs-screen-content">
      ${rect(x + 18, y + 22, w * 0.55, 10, '#5fd3c4', 'rx="5" opacity=".75"')}
      ${rect(x + 18, y + 42, w * 0.7, 8, '#9fb9cc', 'rx="4" opacity=".5"')}
      ${rect(x + 18, y + 58, w * 0.62, 8, '#9fb9cc', 'rx="4" opacity=".4"')}
      <polyline points="${x + 20},${y + h - 22} ${x + w * 0.3},${y + h - 48} ${x + w * 0.5},${y + h - 34} ${x + w * 0.7},${y + h - 60} ${x + w - 20},${y + h - 40}" fill="none" stroke="#f2c46d" stroke-width="3"/>
      ${text(x + w / 2, y + h - 8, label, 15, '#e8eef6')}
      ${live ? `<circle cx="${x + w - 26}" cy="${y + 22}" r="6" fill="#ff5a6a"><animate attributeName="opacity" values="1;.2;1" dur="1.2s" repeatCount="indefinite"/></circle>${text(x + w - 52, y + 27, 'مباشر', 13, '#ffd0d5')}` : ''}
    </g>
    <g id="cs-screen-alert" opacity="0">
      ${rect(x, y, w, h, '#1a0b10', 'rx="4" opacity=".85"')}
      ${text(x + w / 2, y + h / 2 + 4, '⚠ انقطع الاتصال', 24, '#ff5a6a', 'font-weight="700"')}
    </g>
  </g>`;
}

function router(x, y, id = 'cs-router') {
  return `<g id="${id}">
    ${rect(x, y, 64, 18, '#1d2a3a', 'rx="5" stroke="#3ddbc4" stroke-opacity=".5"')}
    <line x1="${x + 10}" y1="${y}" x2="${x + 2}" y2="${y - 22}" stroke="#9fb9cc" stroke-width="3"/>
    <line x1="${x + 54}" y1="${y}" x2="${x + 62}" y2="${y - 22}" stroke="#9fb9cc" stroke-width="3"/>
    ${[0, 1, 2, 3].map((i) => `<circle cx="${x + 16 + i * 10}" cy="${y + 9}" r="2.5" fill="#3ddbc4"><animate attributeName="opacity" values="1;.2;1" dur="${0.6 + i * 0.2}s" repeatCount="indefinite"/></circle>`).join('')}
    <circle cx="${x + 32}" cy="${y - 4}" r="46" fill="url(#g-glow)" opacity=".7"/>
  </g>`;
}

function clock(x, y, label) {
  return `<g><circle cx="${x}" cy="${y}" r="26" fill="#efe7d6" stroke="#5b4636" stroke-width="4"/>
    <line x1="${x}" y1="${y}" x2="${x}" y2="${y - 15}" stroke="#222" stroke-width="3"/><line x1="${x}" y1="${y}" x2="${x + 11}" y2="${y + 4}" stroke="#222" stroke-width="3"/>
    ${text(x, y + 46, label, 13, '#c9d4e2')}</g>`;
}

function sign(x, y, label, w = 140) {
  return `<g>${rect(x - w / 2, y - 22, w, 34, '#0e1626', 'rx="6" stroke="#f2c46d" stroke-opacity=".6"')}${text(x, y + 2, label, 17, '#f2c46d', 'font-weight="700"')}</g>`;
}

function heads(y, count, color = '#1f2a3d', glow = false) {
  let out = '';
  for (let i = 0; i < count; i += 1) {
    const x = 20 + (i * 980) / count + ((i * 37) % 20);
    const dy = (i % 2) * 10;
    out += `<g><circle cx="${x}" cy="${y + dy}" r="17" fill="${color}" stroke="#3a4a63" stroke-width="1.5"/>${rect(x - 26, y + dy + 12, 52, 70, color, 'rx="20" stroke="#3a4a63" stroke-width="1.5"')}
      ${glow ? `<g class="cs-phone" opacity="0">${rect(x - 6, y + dy - 4, 12, 18, '#9be8ff', 'rx="2"')}<circle cx="${x}" cy="${y + dy + 4}" r="22" fill="url(#g-glow)"/></g>` : ''}</g>`;
  }
  return out;
}

/* ---------------- scenes: background (behind the doctor) + foreground ---------------- */
function officeScene(data, meeting = false) {
  const night = /م$/.test(data.office_time) && parseInt(data.office_time, 10) >= 7 && parseInt(data.office_time, 10) !== 12;
  const sky = night ? 'g-night' : 'g-day';
  const bg = `${rect(0, 0, 1000, 620, 'url(#g-warm)')}
    ${windowPane(700, 70, 220, 200, sky)}
    ${bookshelf(60, 70, 180, 300)}
    ${rect(300, 92, 110, 80, '#e9e1cf', 'rx="3"')}${rect(308, 100, 94, 64, '#f6f1e4')}${text(355, 128, 'دكتوراه', 13, '#5b4636')}${text(355, 148, 'هندسة الشبكات', 11, '#5b4636')}
    ${clock(340, 240, data.office_time)}
    ${rect(700, 300, 220, 40, '#d9b46a', 'rx="6"')}${text(810, 327, 'مكتب د. محمد رسمي', 17, '#2a1d0c', 'font-weight="700"')}
    ${rect(0, 470, 1000, 150, 'url(#g-floor)')}
    ${meeting ? screenBox(70, 140, 250, 160, data.screen) + fan(840, 360) : ''}`;
  const fg = `${rect(0, 520, 1000, 100, '#3a2a1e')}${rect(0, 512, 1000, 14, '#5b4636')}
    ${rect(110, 446, 160, 72, '#10161f', 'rx="6" stroke="#3ddbc4" stroke-opacity=".35"')}${rect(118, 454, 144, 56, '#16364a')}${text(190, 488, 'الشبكات اللاسلكية', 13, '#bfe9ff')}
    ${rect(176, 518, 28, 6, '#222')}
    ${rect(600, 494, 70, 20, '#f6f1e4', 'rx="2" transform="rotate(-6 635 504)"')}`;
  return { bg, fg };
}

function fan(x, y) {
  return `<g id="cs-fan" transform="translate(${x} ${y})">
    ${rect(-6, 20, 12, 120, '#8d99ab')}${rect(-40, 136, 80, 12, '#8d99ab', 'rx="6"')}
    <circle r="58" fill="none" stroke="#9aa6b6" stroke-width="4"/>
    <g id="cs-fan-blades">${[0, 120, 240].map((a) => `<ellipse rx="14" ry="48" fill="#b8c2cf" opacity=".85" transform="rotate(${a}) translate(0 -26)"/>`).join('')}
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1.4s" repeatCount="indefinite"/></g>
    <circle r="10" fill="#6f7b8d"/></g>`;
}

function hallScene(data) {
  const bg = `${rect(0, 0, 1000, 620, 'url(#g-cool)')}
    ${Array.from({ length: 5 }, (_, i) => `<ellipse cx="${120 + i * 190}" cy="74" rx="70" ry="9" fill="#e6f2ff" opacity=".16"/>`).join('')}
    ${screenBox(60, 70, 330, 200, data.screen)}
    ${rect(800, 120, 120, 250, '#1a2638', 'rx="4"')}${rect(905, 245, 8, 22, '#f2c46d', 'rx="3"')}
    ${sign(860, 168, `قاعة ${data.door}`)}
    ${rect(0, 470, 1000, 150, '#0c1420')}
    ${data.prop === 'speaker' ? `<g id="cs-prop">${rect(860, 430, 46, 30, '#22222e', 'rx="10"')}<circle cx="883" cy="445" r="9" fill="#8b7cf6"/><circle cx="883" cy="445" r="30" fill="url(#g-glow)" opacity="0"/></g>` : ''}`;
  const fg = heads(478, 11);
  return { bg, fg };
}

function labScene(data, night = false) {
  const desks = Array.from({ length: 4 }, (_, i) => `${rect(40 + i * 240, 420, 200, 14, '#2c3a4c')}${rect(70 + i * 240, 366, 70, 52, '#0f1a26', 'rx="4" stroke="#3ddbc4" stroke-opacity=".3"')}${rect(76 + i * 240, 372, 58, 40, night ? '#123047' : '#16405a')}`).join('');
  const bg = `${rect(0, 0, 1000, 620, night ? 'url(#g-night)' : 'url(#g-cool)')}
    ${night ? windowPane(660, 60, 260, 190, 'g-night') : `${rect(60, 60, 300, 170, '#e9eef4', 'rx="6"')}
      <g stroke="#3a6ea5" stroke-width="3" fill="none"><circle cx="130" cy="120" r="18"/><circle cx="290" cy="110" r="18"/><circle cx="210" cy="190" r="18"/>
      <line x1="146" y1="126" x2="194" y2="182"/><line x1="274" y1="118" x2="226" y2="182"/><line x1="148" y1="118" x2="272" y2="110"/></g>`}
    ${night ? screenBox(70, 90, 260, 150, data.screen, false) : screenBox(640, 70, 280, 160, data.screen, false)}
    ${rect(0, 440, 1000, 180, '#0b121c')}${desks}
    ${data.prop === 'router' ? router(470, 400) : router(880, 400, 'cs-router-fixed')}
    ${data.prop === 'truck' ? `<g id="cs-truck" transform="translate(1100 0)">${rect(640, 100, 230, 120, '#3b3f48', 'rx="8"')}${rect(820, 130, 90, 90, '#4b5160', 'rx="8"')}
      ${rect(830, 140, 60, 36, '#9fb9cc', 'opacity=".5"')}<circle cx="690" cy="226" r="20" fill="#111"/><circle cx="860" cy="226" r="20" fill="#111"/>${text(755, 165, 'معدّات إنشاءات', 16, '#f2c46d')}</g>` : ''}`;
  const fg = `${rect(0, 560, 1000, 60, '#0a0f17')}`;
  return { bg, fg };
}

function auditoriumScene(data) {
  const bg = `${rect(0, 0, 1000, 620, 'url(#g-night)')}
    ${rect(0, 0, 1000, 60, '#4a1f2a')}${Array.from({ length: 10 }, (_, i) => rect(i * 100, 0, 50, 60, '#5e2735')).join('')}
    ${screenBox(60, 90, 380, 220, data.screen)}
    ${sign(820, 120, 'المؤتمر السنوي', 200)}
    ${rect(0, 430, 1000, 190, '#1c1418')}${rect(0, 424, 1000, 10, '#d9b46a', 'opacity=".5"')}`;
  const fg = heads(470, 13, '#1b2232', data.prop === 'phones');
  return { bg, fg };
}

function libraryScene(data) {
  const metal = Array.from({ length: 4 }, (_, i) => `<g class="cs-shelf" opacity="0">${bookshelf(560 + i * 105, 120, 95, 330, true)}</g>`).join('');
  const bg = `${rect(0, 0, 1000, 620, 'url(#g-warm)')}
    ${bookshelf(30, 60, 160, 400)}${bookshelf(200, 60, 160, 400)}
    ${screenBox(400, 90, 160, 110, data.screen, false)}
    ${metal}
    <circle cx="470" cy="300" r="70" fill="url(#g-lamp)"/>${rect(0, 460, 1000, 160, '#20170f')}`;
  const fg = `${rect(60, 520, 880, 22, '#5b4636', 'rx="4"')}${rect(90, 540, 16, 80, '#4a3828')}${rect(890, 540, 16, 80, '#4a3828')}
    ${[200, 420, 640].map((x) => `${rect(x, 498, 60, 22, '#e9e1cf', 'rx="2"')}<circle cx="${x + 30}" cy="470" r="34" fill="url(#g-lamp)"/>`).join('')}`;
  return { bg, fg };
}

function stadiumScene(data) {
  const bus = (x, id) => `<g class="cs-bus" id="${id}" transform="translate(${x} 0)">${rect(0, 300, 170, 64, '#e8b84a', 'rx="10"')}
    ${[0, 1, 2, 3, 4].map((i) => rect(10 + i * 31, 312, 24, 20, '#2b3c52', 'rx="3"')).join('')}<circle cx="36" cy="368" r="13" fill="#111"/><circle cx="134" cy="368" r="13" fill="#111"/></g>`;
  const bg = `${rect(0, 0, 1000, 620, 'url(#g-night)')}
    ${[120, 880].map((x) => `${rect(x - 4, 40, 8, 220, '#3a4454')}${rect(x - 40, 30, 80, 24, '#e6f2ff', 'rx="4"')}<ellipse cx="${x}" cy="60" rx="120" ry="60" fill="url(#g-lamp)"/>`).join('')}
    ${rect(0, 210, 1000, 90, '#1a2232')}${Array.from({ length: 60 }, (_, i) => `<circle cx="${10 + i * 16.5}" cy="${230 + (i % 3) * 20}" r="5" fill="${['#b5523b', '#3d6a8c', '#c9a14a', '#e8eef6'][i % 4]}" opacity=".7"/>`).join('')}
    ${bus(-200, 'cs-bus-a')}${bus(1100, 'cs-bus-b')}
    ${rect(0, 370, 1000, 250, '#1f5a35')}${Array.from({ length: 6 }, (_, i) => rect(i * 180, 370, 90, 250, '#236640', 'opacity=".6"')).join('')}
    ${screenBox(640, 400, 250, 130, data.screen)}`;
  const fg = `<g>${rect(60, 380, 14, 200, '#2b2b33')}${rect(30, 340, 120, 60, '#1b1e26', 'rx="8"')}<circle cx="150" cy="370" r="22" fill="#0e1218" stroke="#3ddbc4"/>${text(90, 334, 'الكاميرا الرئيسية', 13, '#c9d4e2')}</g>`;
  return { bg, fg };
}

function examScene(data) {
  const bg = `${rect(0, 0, 1000, 620, 'url(#g-cool)')}
    ${screenBox(60, 70, 300, 170, data.screen, false)}
    ${clock(880, 215, data.scene_time)}
    <g id="cs-ap">${rect(580, 66, 90, 22, '#e6eaf0', 'rx="10"')}<circle id="cs-ap-led" cx="625" cy="77" r="5" fill="#3ddbc4"/><circle cx="625" cy="86" r="70" fill="url(#g-glow)" id="cs-ap-glow"/>${text(625, 112, 'نقطة الوصول', 12, '#9fb9cc')}</g>
    ${rect(0, 450, 1000, 170, '#0b121c')}`;
  const fg = Array.from({ length: 5 }, (_, i) => `${rect(20 + i * 200, 476, 170, 14, '#2c3a4c')}${rect(55 + i * 200, 430, 100, 46, '#0f1a26', 'rx="4"')}${rect(61 + i * 200, 436, 88, 34, '#16405a')}`).join('');
  return { bg, fg };
}

function buildScene(data, which) {
  if (which === 'office') return officeScene(data);
  switch (data.scene) {
    case 'hall': return hallScene(data);
    case 'lab': return labScene(data);
    case 'night_lab': return labScene(data, true);
    case 'meeting': return officeScene({ ...data, office_time: data.scene_time }, true);
    case 'auditorium': return auditoriumScene(data);
    case 'library': return libraryScene(data);
    case 'stadium': return stadiumScene(data);
    case 'exam': return examScene(data);
    default: return officeScene(data);
  }
}

/* ---------------- sound design (WebAudio, no files) ---------------- */
function makeSfx() {
  let ctx = null;
  const ac = () => {
    if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
    ctx.resume?.();
    return ctx;
  };
  const tone = (freq, dur, type = 'sine', gain = 0.05, slideTo = null) => {
    try {
      const a = ac();
      const o = a.createOscillator();
      const g = a.createGain();
      o.type = type;
      o.frequency.setValueAtTime(freq, a.currentTime);
      if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, a.currentTime + dur);
      g.gain.setValueAtTime(gain, a.currentTime);
      g.gain.exponentialRampToValueAtTime(0.0001, a.currentTime + dur);
      o.connect(g).connect(a.destination);
      o.start();
      o.stop(a.currentTime + dur);
    } catch (error) { /* audio not allowed yet */ }
  };
  const noise = (dur, gain = 0.06) => {
    try {
      const a = ac();
      const buffer = a.createBuffer(1, a.sampleRate * dur, a.sampleRate);
      const ch = buffer.getChannelData(0);
      for (let i = 0; i < ch.length; i += 1) ch[i] = (Math.random() * 2 - 1) * (Math.random() < 0.35 ? 1 : 0.2);
      const src = a.createBufferSource();
      const g = a.createGain();
      const f = a.createBiquadFilter();
      f.type = 'bandpass';
      f.frequency.value = 2200;
      g.gain.setValueAtTime(gain, a.currentTime);
      g.gain.exponentialRampToValueAtTime(0.0001, a.currentTime + dur);
      src.buffer = buffer;
      src.connect(f).connect(g).connect(a.destination);
      src.start();
    } catch (error) { /* ignore */ }
  };
  return {
    whoosh: () => { noise(0.45, 0.03); tone(220, 0.4, 'sine', 0.02, 90); },
    tick: () => tone(1800, 0.03, 'square', 0.012),
    boom: () => { tone(70, 0.9, 'sine', 0.12, 38); noise(0.3, 0.02); },
    glitch: () => { noise(0.7, 0.07); tone(880, 0.5, 'sawtooth', 0.03, 120); },
    lost: () => { tone(660, 0.18, 'square', 0.03); setTimeout(() => tone(440, 0.35, 'square', 0.03), 200); },
    fadeDown: () => tone(520, 2.8, 'sine', 0.03, 90),
    stamp: () => { tone(110, 0.25, 'square', 0.06, 60); noise(0.15, 0.05); },
  };
}

/* ---------------- the player ---------------- */
export function createCutscenePlayer(stage, hooks) {
  const sfx = makeSfx();
  const layer = document.createElement('div');
  layer.id = 'cut-backdrop';
  layer.hidden = true;
  const front = document.createElement('div');
  front.id = 'cut-front';
  front.hidden = true;
  const ui = document.createElement('div');
  ui.id = 'cut-ui';
  ui.hidden = true;
  ui.innerHTML = `
    <div id="cut-progress"><div class="cp-chapter"><b>▶</b><span></span></div>
      <div class="cp-track">${['العنوان', 'مكتب الدكتور', 'المكان', 'الحادثة', 'البلاغ'].map((t) => `<i title="${t}"><span></span></i>`).join('')}</div></div>
    <div id="cut-title"><span class="ct-kicker"></span><b class="ct-name"></b><span class="ct-meta"></span><i class="ct-line"></i></div>
    <div id="cut-signal"><div class="bars"><i></i><i></i><i></i><i></i></div><div class="lbl"><b>الإشارة</b><span>متصل</span></div><div class="q"><span></span></div></div>
    <div id="cut-caption"><span class="cc-time"></span><p></p></div>
    <canvas id="cut-static" width="160" height="100"></canvas>
    <div id="cut-stamp">📁 ملف القضية مفتوح</div>
    <button id="cut-skip" type="button">تخطّي المشهد ⏭</button>`;
  stage.prepend(layer);
  stage.append(front, ui);

  const $ = (sel) => ui.querySelector(sel);
  const bars = [...ui.querySelectorAll('#cut-signal .bars i')];
  const staticCanvas = $('#cut-static');
  const staticCtx = staticCanvas.getContext('2d');
  let token = 0;
  let staticTimer = null;
  let jitterTimer = null;
  let running = false;

  const wait = (ms, my) => new Promise((resolve, reject) => {
    setTimeout(() => (my === token ? resolve() : reject(new Error('cancelled'))), ms);
  });

  const CHAPTERS = ['العنوان', 'مكتب الدكتور', 'المكان', 'الحادثة', 'البلاغ'];
  function chapter(index, seconds) {
    const segments = [...ui.querySelectorAll('#cut-progress .cp-track i span')];
    segments.forEach((seg, i) => {
      seg.style.transition = 'none';
      seg.style.width = i < index ? '100%' : '0%';
    });
    const current = segments[index];
    if (current) {
      void current.offsetWidth;
      current.style.transition = `width ${seconds}s linear`;
      current.style.width = '100%';
    }
    ui.querySelector('#cut-progress .cp-chapter span').textContent = `${index + 1}/5 · ${CHAPTERS[index]}`;
  }

  function setBars(n, quality = n / 4) {
    bars.forEach((bar, i) => bar.classList.toggle('on', i < n));
    const q = $('#cut-signal .q span');
    q.style.width = `${Math.max(0, Math.min(1, quality)) * 100}%`;
    q.style.background = quality > 0.6 ? C.teal : quality > 0.3 ? C.gold : C.crimson;
    $('#cut-signal .lbl span').textContent = n === 0 ? 'منقطع' : quality < 0.35 ? 'جودة سيئة' : 'متصل';
    $('#cut-signal').classList.toggle('bad', quality < 0.35);
  }

  function staticOn(level) {
    clearInterval(staticTimer);
    if (!level) { staticCanvas.style.opacity = '0'; return; }
    staticCanvas.style.opacity = String(level);
    staticTimer = setInterval(() => {
      const img = staticCtx.createImageData(160, 100);
      for (let i = 0; i < img.data.length; i += 4) {
        const v = Math.random() * 255;
        img.data[i] = v; img.data[i + 1] = v; img.data[i + 2] = v; img.data[i + 3] = Math.random() < 0.5 ? 255 : 90;
      }
      staticCtx.putImageData(img, 0, 0);
    }, 60);
  }

  async function caption(time, message, my) {
    $('#cut-caption').classList.add('show');
    $('#cut-caption .cc-time').textContent = time || '';
    const p = $('#cut-caption p');
    p.textContent = '';
    for (const word of message.split(' ')) {
      p.textContent += (p.textContent ? ' ' : '') + word;
      sfx.tick();
      await wait(70, my);
    }
  }

  function showScene(data, which) {
    const scene = buildScene(data, which);
    layer.innerHTML = `<svg viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid slice">${defs}${scene.bg}</svg>`;
    front.innerHTML = `<svg viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid slice">${defs}${scene.fg}</svg>`;
    layer.classList.remove('in');
    void layer.offsetWidth;
    layer.classList.add('in');
  }

  function incidentProps(data, phase) {
    const q = (sel) => layer.querySelector(sel) || front.querySelector(sel);
    if (data.prop === 'router' && q('#cs-router')) q('#cs-router').style.transform = phase ? 'translateX(430px)' : '';
    if (data.prop === 'truck' && q('#cs-truck')) q('#cs-truck').setAttribute('transform', phase ? 'translate(0 0)' : 'translate(1100 0)');
    if (data.prop === 'fan' && q('#cs-fan-blades animateTransform')) q('#cs-fan-blades animateTransform').setAttribute('dur', phase ? '0.25s' : '1.4s');
    if (data.prop === 'shelves') layer.querySelectorAll('.cs-shelf').forEach((el, i) => { el.style.transitionDelay = `${i * 0.7}s`; el.style.opacity = phase ? '1' : '0'; });
    if (data.prop === 'phones') front.querySelectorAll('.cs-phone').forEach((el, i) => { el.style.transitionDelay = `${(i % 5) * 0.12}s`; el.style.opacity = phase ? '1' : '0'; });
    if (data.prop === 'buses') {
      const a = q('#cs-bus-a'); const b = q('#cs-bus-b');
      if (a && b) { a.setAttribute('transform', phase ? 'translate(1100 0)' : 'translate(-200 0)'); b.setAttribute('transform', phase ? 'translate(-260 0)' : 'translate(1100 0)'); }
    }
    if (data.prop === 'speaker' && q('#cs-prop circle:last-child')) q('#cs-prop circle:last-child').setAttribute('opacity', phase ? '1' : '0');
    if (data.prop === 'ap' && q('#cs-ap-led')) { q('#cs-ap-led').setAttribute('fill', phase ? '#3a3f48' : '#3ddbc4'); q('#cs-ap-glow').setAttribute('opacity', phase ? '0' : '1'); }
  }

  async function incident(data, my) {
    const screenAlert = layer.querySelector('#cs-screen-alert');
    const screenContent = layer.querySelector('#cs-screen-content');
    incidentProps(data, true);
    hooks.gesture('shake');
    if (data.incident === 'noise') {          // interference: bars stay FULL, quality collapses, static
      sfx.glitch();
      staticOn(0.16);
      setBars(4, 0.2);
      if (screenContent) screenContent.style.filter = 'blur(2px) contrast(1.6)';
      await wait(1400, my);
      if (screenAlert) screenAlert.setAttribute('opacity', '1');
    } else if (data.incident === 'drop') {     // path loss: one sudden drop that stays low
      sfx.boom();
      setBars(1, 0.18);
      if (screenContent) screenContent.style.opacity = '.25';
      await wait(500, my);
      sfx.lost();
      if (screenAlert) screenAlert.setAttribute('opacity', '1');
    } else if (data.incident === 'flicker') {  // fast fading: rapid shivering
      sfx.glitch();
      clearInterval(jitterTimer);
      jitterTimer = setInterval(() => {
        const n = 1 + Math.floor(Math.random() * 4);
        setBars(n, n / 4);
        if (screenContent) screenContent.style.opacity = String(0.3 + Math.random() * 0.7);
        layer.style.transform = `translate(${(Math.random() - 0.5) * 6}px, ${(Math.random() - 0.5) * 4}px)`;
      }, 110);
      await wait(2200, my);
      if (screenAlert) screenAlert.setAttribute('opacity', '.8');
    } else {                                   // fade: slow, steady decline
      sfx.fadeDown();
      for (let n = 3; n >= 0; n -= 1) {
        setBars(n, n / 4);
        if (screenContent) screenContent.style.opacity = String(0.2 + n * 0.2);
        await wait(800, my);
      }
      if (screenAlert) screenAlert.setAttribute('opacity', '1');
    }
  }

  function reset() {
    clearInterval(jitterTimer);
    staticOn(0);
    layer.style.transform = '';
    ui.classList.remove('title-on');
    $('#cut-caption').classList.remove('show');
    $('#cut-stamp').classList.remove('show');
    $('#cut-signal').classList.remove('show');
  }

  function close() {
    reset();
    running = false;
    layer.hidden = true;
    front.hidden = true;
    ui.hidden = true;
    stage.classList.remove('cutscene');
    hooks.setChrome(true);
  }

  async function play(data, onDone) {
    token += 1;
    const my = token;
    running = true;
    reset();
    stage.classList.add('cutscene');
    hooks.setChrome(false);
    layer.hidden = false;
    front.hidden = true;
    ui.hidden = false;
    $('#cut-skip').onclick = () => { stop(); onDone?.('skipped'); };
    try {
      // 1) title card
      $('#cut-title .ct-kicker').textContent = `المستوى ${data.level} ${data.icon}`;
      $('#cut-title .ct-name').textContent = data.title;
      $('#cut-title .ct-meta').textContent = `📍 ${data.place} · 🕒 ${data.time}`;
      layer.innerHTML = '';
      ui.classList.add('title-on');
      chapter(0, 3.4);
      sfx.boom();
      hooks.view('cut_medium', 0);
      await wait(3400, my);
      ui.classList.remove('title-on');
      sfx.whoosh();

      // 2) office
      showScene(data, 'office');
      chapter(1, 6);
      front.hidden = false;
      hooks.view('cut_medium', 0);
      hooks.gesture('think');
      await caption(`🕒 ${data.office_time} · مكتب الدكتور`, data.office_caption, my);
      await wait(2200, my);

      // 3) location — everything is fine
      sfx.whoosh();
      showScene(data, 'scene');
      chapter(2, 5.5);
      hooks.view('cut_wide', 0);
      $('#cut-signal').classList.add('show');
      setBars(4, 1);
      hooks.explain(true);
      await caption(`🕒 ${data.scene_time} · ${data.door}`, data.scene_caption, my);
      await wait(1600, my);

      // 4) the incident
      hooks.explain(false);
      chapter(3, 6);
      await caption(`🕒 ${data.scene_time} · ⚠`, data.incident_caption, my);
      await incident(data, my);
      await wait(1600, my);

      // 5) the doctor briefs the detective (voiced)
      clearInterval(jitterTimer);
      layer.style.transform = '';
      staticOn(0.08);
      $('#cut-caption').classList.remove('show');
      chapter(4, 12);
      hooks.view('cut_talk', 1.8);
      await hooks.speak(my, () => my === token);
      await wait(700, my);

      // 6) stamp → done
      $('#cut-stamp').classList.add('show');
      sfx.stamp();
      await wait(1500, my);
      close();
      onDone?.('finished');
    } catch (error) {
      if (error.message !== 'cancelled') { console.error(error); close(); onDone?.('error'); }
    }
  }

  function stop() {
    if (!running) return;
    token += 1;
    hooks.silence();
    close();
  }

  /** Debug: freeze one shot ('office' | 'scene' | 'incident') for visual review. */
  function preview(data, which = 'scene') {
    token += 1;
    reset();
    stage.classList.add('cutscene');
    hooks.setChrome(false);
    layer.hidden = false; front.hidden = false; ui.hidden = false;
    showScene(data, which === 'office' ? 'office' : 'scene');
    layer.classList.remove('in');
    if (which !== 'office') { $('#cut-signal').classList.add('show'); setBars(4, 1); }
    if (which === 'incident') {
      incidentProps(data, true);
      const bad = { noise: [4, 0.2], drop: [1, 0.18], flicker: [2, 0.5], fade: [0, 0] }[data.incident] || [4, 1];
      setBars(bad[0], bad[1]);
      layer.querySelector('#cs-screen-alert')?.setAttribute('opacity', '1');
      if (data.incident === 'noise') staticOn(0.16);
    }
    $('#cut-caption').classList.add('show');
    $('#cut-caption .cc-time').textContent = which === 'office' ? `🕒 ${data.office_time} · مكتب الدكتور` : `🕒 ${data.scene_time} · ${data.door}`;
    $('#cut-caption p').textContent = which === 'office' ? data.office_caption : which === 'incident' ? data.incident_caption : data.scene_caption;
  }

  return { play, stop, preview, close, get running() { return running; } };
}
