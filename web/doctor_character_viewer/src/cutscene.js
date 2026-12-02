/* =====================================================================
 * TAYF · per-level cutscenes for the 3D doctor viewer.
 *
 * Directed like a short film: cold open → the doctor in his office → the case location →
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
    ${sign(860, 168, /^قاعة/.test(data.door || '') ? data.door : `قاعة ${data.door}`)}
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

/* the match in case 7: who plays, in which kit (their faces come from their portraits) */
const PLAYERS = [
  { key: 'rami', name: 'رامي', team: '#2f6fd6', num: 9 },
  { key: 'walid', name: 'وليد', team: '#2f6fd6', num: 7 },
  { key: 'firas', name: 'م. فراس', team: '#e8742a', num: 4 },
  { key: 'abu_salim', name: 'أبو سليم', team: '#e8742a', num: 1, keeper: true },
];

function player(p) {
  const shirt = p.keeper ? '#2a9d5c' : p.team;   // the keeper wears green
  return `<g class="cs-player" id="cs-p-${p.key}">
    <ellipse cx="0" cy="0" rx="15" ry="4" fill="rgba(0,0,0,.35)"/>
    <line class="leg a" x1="-4" y1="-30" x2="-6" y2="-1" stroke="#1b1e26" stroke-width="5" stroke-linecap="round"/>
    <line class="leg b" x1="4" y1="-30" x2="6" y2="-1" stroke="#1b1e26" stroke-width="5" stroke-linecap="round"/>
    ${rect(-10, -38, 20, 10, '#f4f4f4', 'rx="2"')}
    <line x1="-11" y1="-58" x2="-17" y2="-40" stroke="${shirt}" stroke-width="6" stroke-linecap="round"/>
    <line x1="11" y1="-58" x2="17" y2="-40" stroke="${shirt}" stroke-width="6" stroke-linecap="round"/>
    ${rect(-12, -64, 24, 28, shirt, 'rx="6"')}
    ${text(0, -44, String(p.num), 12, '#fff', 'font-weight="700"')}
    <clipPath id="cp-${p.key}"><circle cx="0" cy="-77" r="12"/></clipPath>
    <circle cx="0" cy="-77" r="13" fill="#7a4e33" stroke="#fff" stroke-width="1.5"/>
    <image href="/app/static/characters/${p.key}_bust.png" x="-17" y="-92" width="34" height="40" preserveAspectRatio="xMidYMin slice" clip-path="url(#cp-${p.key})"/>
    ${rect(-30, -112, 60, 16, 'rgba(6,10,18,.75)', 'rx="8"')}${text(0, -100, p.name, 11.5, '#fff', 'font-weight="700"')}
  </g>`;
}

function stadiumScene(data) {
  // the pitch fills the lower half of the frame: stands and the bus road are pushed up to make room
  const bus = (x, id) => `<g class="cs-bus" id="${id}" transform="translate(${x} 0)">${rect(0, 254, 170, 56, '#e8b84a', 'rx="10"')}
    ${[0, 1, 2, 3, 4].map((i) => rect(10 + i * 31, 262, 24, 18, '#2b3c52', 'rx="3"')).join('')}<circle cx="36" cy="312" r="11" fill="#111"/><circle cx="134" cy="312" r="11" fill="#111"/></g>`;
  const crowd = Array.from({ length: 3 }, (_, r) => Array.from({ length: 58 }, (_, i) => {
    const x = 12 + i * 17 + (r % 2) * 8, y = 176 + r * 22;
    return `<circle cx="${x}" cy="${y}" r="6.5" fill="${['#b5523b', '#3d6a8c', '#c9a14a', '#e8eef6', '#2f6fd6'][(i + r) % 5]}" opacity=".8" style="animation-delay:${((i * 7 + r * 3) % 10) / 20}s"/>`;
  }).join('')).join('');
  const goal = (x, flip) => `<g transform="translate(${x} 0) scale(${flip ? -1 : 1} 1)">
    <rect x="0" y="398" width="32" height="74" fill="url(#g-net)" stroke="#f4f4f4" stroke-width="3"/>
    <line x1="0" y1="398" x2="0" y2="476" stroke="#fff" stroke-width="5"/></g>`;
  const bg = `${rect(0, 0, 1000, 620, 'url(#g-night)')}
    <defs><pattern id="g-net" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M7 0H0V7" fill="none" stroke="rgba(255,255,255,.35)"/></pattern></defs>
    ${[70, 560].map((x) => `${rect(x - 4, 26, 8, 140, '#3a4454')}${rect(x - 40, 16, 80, 22, '#e6f2ff', 'rx="4"')}<ellipse cx="${x}" cy="44" rx="120" ry="56" fill="url(#g-lamp)"/>`).join('')}
    ${rect(0, 160, 1000, 92, '#1a2232')}<g class="cs-crowd" id="cs-crowd">${crowd}</g>
    ${rect(0, 250, 1000, 68, '#11161f')}${bus(-200, 'cs-bus-a')}${bus(1100, 'cs-bus-b')}
    <polygon points="20,318 980,318 1090,620 -90,620" fill="#1f6b3c"/>
    ${Array.from({ length: 8 }, (_, i) => `<polygon points="${20 + i * 120},318 ${80 + i * 120},318 ${-90 + (i + 0.5) * 147.5},620 ${-90 + i * 147.5},620" fill="#237a45" opacity=".55"/>`).join('')}
    <polygon points="20,318 980,318 1090,620 -90,620" fill="none" stroke="rgba(255,255,255,.75)" stroke-width="3"/>
    <line x1="500" y1="318" x2="500" y2="620" stroke="rgba(255,255,255,.75)" stroke-width="3"/>
    <ellipse cx="500" cy="452" rx="100" ry="36" fill="none" stroke="rgba(255,255,255,.75)" stroke-width="3"/>
    <polygon points="980,370 860,370 878,520 1010,520" fill="none" stroke="rgba(255,255,255,.6)" stroke-width="2.5"/>
    ${goal(36, false)}${goal(964, true)}
    <g id="cs-pitch">${PLAYERS.map(player).join('')}
      <g id="cs-ball"><circle r="7" fill="#fff" stroke="#222" stroke-width="1.2"/><path d="M-3 -2 L0 -4 L3 -2 L2 2 L-2 2 Z" fill="#222"/></g></g>
    <g id="cs-goaltext" opacity="0">${text(770, 300, '⚽ قووول!', 50, '#ffe08a', 'font-weight="800" stroke="#3a2a00" stroke-width="1.5"')}</g>
    <g id="cs-savetext" opacity="0">${text(780, 300, '🧤 صدّها أبو سليم!', 36, '#bff7d8', 'font-weight="800" stroke="#0b2a18" stroke-width="1.2"')}</g>
    <g id="cs-tackletext" opacity="0">${text(780, 300, '✋ قطعها فراس!', 40, '#ffd2a8', 'font-weight="800" stroke="#3a1600" stroke-width="1.2"')}</g>
    ${screenBox(700, 20, 260, 128, data.screen)}
    <g id="cs-nosignal" opacity="0">
      ${['#c0c0c0', '#c0c000', '#00c0c0', '#00c000', '#c000c0', '#c00000', '#0000c0'].map((c, i) => rect(700 + i * (260 / 7), 20, 260 / 7 + 0.5, 92, c)).join('')}
      ${rect(700, 112, 260, 36, '#111')}${text(830, 137, '📵 انقطع البث', 21, '#ff5a6a', 'font-weight="800"')}</g>`;
  const fg = `<g>${rect(60, 380, 14, 200, '#2b2b33')}${rect(30, 340, 120, 60, '#1b1e26', 'rx="8"')}<circle cx="150" cy="370" r="22" fill="#0e1218" stroke="#3ddbc4"/>${text(90, 334, 'الكاميرا الرئيسية', 13, '#c9d4e2')}</g>`;
  return { bg, fg };
}

/* the play, looped: Rami dribbles, gives it to Walid, gets it back, shoots… past Abu Salim in goal.
   Each actor has keyframes [second, x, y] over a 10-second loop. */
const PLAY = {   // on the right half of the pitch, so the doctor (centre stage) never hides the play
  ball: [[0, 612, 486], [2, 690, 462], [2.8, 745, 526], [4.6, 820, 489], [5.3, 800, 441], [5.6, 806, 439], [6.3, 952, 440], [10, 952, 440]],
  rami: [[0, 600, 482], [2, 682, 460], [3.5, 760, 430], [5.3, 795, 436], [6.6, 830, 438], [10, 815, 438]],
  walid: [[0, 660, 550], [2.8, 738, 534], [4.6, 812, 500], [6.6, 850, 508], [10, 835, 512]],
  firas: [[0, 862, 412], [2.8, 790, 484], [4.6, 815, 505], [6.6, 872, 486], [10, 860, 482]],
  abu_salim: [[0, 922, 440], [5.6, 926, 430], [6.2, 940, 468], [7.2, 936, 472], [10, 922, 440]],
};
const pitchDepth = (y) => 1.0 + ((y - 318) / 302) * 0.8;   // nearer the camera, bigger (not `depth`: that is the film's focus effect)
const lerp2 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
const easeOut = (k) => 1 - (1 - k) ** 3;
/* the commentator's «هجمة خطيرة على المرمى…»: Rami runs at Abu Salim's goal with the ball, Firas closes in and
   cuts it away on the word «المرمى» (tk = seconds into the attack), and Walid runs onto the loose ball */
function attackPositions(a, tk) {
  const ramiAt = (s) => lerp2([640, 500], [880, 452], Math.min(1, s / 5.2));
  const walidAt = (s) => lerp2([700, 566], [842, 540], Math.min(1, s / 5));
  if (tk === null || a < tk) {
    const r = ramiAt(a), guess = Math.max(tk ?? 3.2, 0.1), meet = ramiAt(guess);
    const f = a < guess ? lerp2([800, 404], [meet[0] - 4, meet[1] - 16], a / guess) : [r[0] - 4, r[1] - 16];
    const b = [r[0] + 16, r[1] + 4];
    return { rami: [...r, true], firas: [...f, true], walid: [...walidAt(a), true], abu_salim: [922, 440 + (b[1] - 470) * 0.2, false], ball: b };
  }
  const s2 = a - tk, r = ramiAt(tk), b0 = [r[0] + 16, r[1] + 4], land = [718, 382];
  const ball = s2 < 0.7 ? lerp2(b0, land, easeOut(s2 / 0.7)) : lerp2(land, [700, 380], Math.min(1, (s2 - 0.7) / 1.2));
  const firas = s2 < 0.25 ? lerp2([r[0] - 4, r[1] - 16], [r[0] + 12, r[1] - 2], s2 / 0.25)
    : s2 < 1.6 ? [r[0] + 12, r[1] - 2] : lerp2([r[0] + 12, r[1] - 2], [800, 424], Math.min(1, (s2 - 1.6) / 2));
  const w0 = walidAt(tk), walid = s2 < 2.2 ? lerp2(w0, [728, 392], s2 / 2.2) : lerp2([728, 392], [790, 410], Math.min(1, (s2 - 2.2) / 3));
  const ballAfter = s2 < 2.2 ? ball : [walid[0] + 14, walid[1] + 4];
  return { rami: [r[0] - 8 * Math.min(1, s2 / 0.3), r[1] + 4, false], firas: [...firas, s2 >= 1.6], walid: [...walid, true],
    abu_salim: [922, 440, false], ball: ballAfter };
}
const GOAL_AT = 6.3, LOOP = 10;
// after the goal, the same shot ends in Abu Salim's gloves
const SAVE_BALL = [...PLAY.ball.filter((k) => k[0] <= 5.6), [6.2, 918, 492], [10, 912, 494]];
function along(keys, t) {
  for (let i = 1; i < keys.length; i += 1) {
    if (t <= keys[i][0]) {
      const [t0, x0, y0] = keys[i - 1], [t1, x1, y1] = keys[i], k = (t - t0) / Math.max(0.001, t1 - t0);
      return [x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, Math.hypot(x1 - x0, y1 - y0) > 1];
    }
  }
  const last = keys[keys.length - 1]; return [last[1], last[2], false];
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

/* ---------------- sound design: score + effects (WebAudio, no files) ---------------- */
function makeSfx() {
  let ctx = null;
  let master = null;
  let bed = null;
  const ac = () => {
    if (!ctx) {
      ctx = new (window.AudioContext || window.webkitAudioContext)();
      master = ctx.createGain();
      master.gain.value = 0.9;
      master.connect(ctx.destination);
    }
    ctx.resume?.();
    return ctx;
  };
  const tone = (freq, dur, type = 'sine', gain = 0.05, slideTo = null, delay = 0) => {
    try {
      const a = ac();
      const t0 = a.currentTime + delay;
      const o = a.createOscillator();
      const g = a.createGain();
      o.type = type;
      o.frequency.setValueAtTime(freq, t0);
      if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t0 + dur);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(gain, t0 + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(g).connect(master);
      o.start(t0);
      o.stop(t0 + dur + 0.05);
    } catch (error) { /* audio not allowed yet */ }
  };
  const noise = (dur, gain = 0.06, type = 'bandpass', freq = 2200, sweepTo = null) => {
    try {
      const a = ac();
      const buffer = a.createBuffer(1, Math.ceil(a.sampleRate * dur), a.sampleRate);
      const ch = buffer.getChannelData(0);
      for (let i = 0; i < ch.length; i += 1) ch[i] = Math.random() * 2 - 1;
      const src = a.createBufferSource();
      const g = a.createGain();
      const f = a.createBiquadFilter();
      f.type = type;
      f.frequency.setValueAtTime(freq, a.currentTime);
      if (sweepTo) f.frequency.exponentialRampToValueAtTime(sweepTo, a.currentTime + dur);
      g.gain.setValueAtTime(gain, a.currentTime);
      g.gain.exponentialRampToValueAtTime(0.0001, a.currentTime + dur);
      src.buffer = buffer;
      src.connect(f).connect(g).connect(master);
      src.start();
    } catch (error) { /* ignore */ }
  };
  return {
    // low cinematic drone that breathes; can swell (tension) or duck under speech
    bedStart(chord) {
      try {
        const a = ac();
        if (bed) return;
        const out = a.createGain();
        out.gain.setValueAtTime(0.0001, a.currentTime);
        out.gain.exponentialRampToValueAtTime(0.03, a.currentTime + 2.5);
        const lp = a.createBiquadFilter();
        lp.type = 'lowpass';
        lp.frequency.value = 520;
        const lfo = a.createOscillator();
        const lfoGain = a.createGain();
        lfo.frequency.value = 0.08;
        lfoGain.gain.value = 180;
        lfo.connect(lfoGain).connect(lp.frequency);
        const oscs = (chord || [55, 82.41, 110.2]).map((f, i) => {
          const o = a.createOscillator();
          o.type = i === 2 ? 'triangle' : 'sawtooth';
          o.frequency.value = f;
          o.detune.value = (i - 1) * 7;
          o.connect(lp);
          o.start();
          return o;
        });
        lp.connect(out).connect(master);
        lfo.start();
        bed = { out, oscs, lfo, lp };
      } catch (error) { /* ignore */ }
    },
    bedLevel(level, seconds = 1.2) {
      if (!bed || !ctx) return;
      const g = bed.out.gain;
      g.cancelScheduledValues(ctx.currentTime);
      g.setValueAtTime(Math.max(g.value, 0.0001), ctx.currentTime);
      g.exponentialRampToValueAtTime(Math.max(level, 0.0001), ctx.currentTime + seconds);
      bed.lp.frequency.setTargetAtTime(level > 0.035 ? 900 : 520, ctx.currentTime, 0.6);
    },
    bedStop(seconds = 1.6) {
      if (!bed || !ctx) return;
      const { out, oscs, lfo } = bed;
      bed = null;
      out.gain.cancelScheduledValues(ctx.currentTime);
      out.gain.setValueAtTime(Math.max(out.gain.value, 0.0001), ctx.currentTime);
      out.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + seconds);
      setTimeout(() => { oscs.forEach((o) => o.stop()); lfo.stop(); }, seconds * 1000 + 100);
    },
    heartbeat(count = 4, gap = 0.82) {
      for (let i = 0; i < count; i += 1) {
        tone(62, 0.22, 'sine', 0.13, 40, i * gap);
        tone(58, 0.2, 'sine', 0.08, 38, i * gap + 0.2);
      }
    },
    riser: (dur = 1.6) => { noise(dur, 0.045, 'highpass', 300, 6000); tone(180, dur, 'sawtooth', 0.018, 720); },
    impact: () => { tone(48, 1.4, 'sine', 0.22, 30); noise(0.6, 0.09, 'lowpass', 900, 120); tone(160, 0.5, 'square', 0.03, 50); },
    whoosh: () => { noise(0.55, 0.05, 'bandpass', 600, 3200); },
    tick: () => tone(2100, 0.025, 'square', 0.008),
    swell: () => { noise(2.2, 0.03, 'lowpass', 200, 2400); tone(110, 2.4, 'triangle', 0.04, 220); },
    glitch: () => { noise(0.7, 0.07); tone(880, 0.5, 'sawtooth', 0.03, 120); },
    lost: () => { tone(660, 0.18, 'square', 0.03); tone(440, 0.35, 'square', 0.03, null, 0.2); },
    testTone: () => tone(1000, 2.4, 'sine', 0.018, null, 0.35),
    fadeDown: () => tone(520, 2.8, 'sine', 0.03, 90),
    stamp: () => { tone(90, 0.4, 'square', 0.07, 50); noise(0.2, 0.06, 'lowpass', 1200, 200); },
  };
}

/* ---------------- the director ---------------- */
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
    <div id="cut-grade"></div>
    <canvas id="cut-grain" width="200" height="120"></canvas>
    <div id="cut-progress"><div class="cp-chapter"><b>▶</b><span></span></div>
      <div class="cp-track"></div></div>
    <div id="cut-behind"></div>
    <div id="cut-title">
      <span class="ct-presents">طيف · TAYF يقدّم</span>
      <span class="ct-kicker"></span><b class="ct-name"></b><span class="ct-meta"></span><i class="ct-line"></i>
    </div>
    <div id="cut-loc"><i></i><div><b></b><span></span></div></div>
    <div id="cut-signal"><div class="bars"><i></i><i></i><i></i><i></i></div><div class="lbl"><b>الإشارة</b><span>متصل</span></div><div class="q"><span></span></div></div>
    <div id="cut-nosig"><div class="ns-bars"></div><canvas class="ns-snow" width="160" height="50"></canvas>
      <div class="ns-box"><b>📵 انقطع البث المباشر</b><span>NO SIGNAL · ملعب الجامعة</span><i>جاري إعادة الاتصال…</i></div><div class="ns-off">● OFFLINE</div></div>
    <div id="cut-sub"></div>
    <canvas id="cut-static" width="160" height="100"></canvas>
    <div id="cut-flash"></div>
    <div id="cut-fade"></div>
    <div id="cut-fx"></div>
    <div id="cut-bug"><img src="/app/static/brand/tayf_mark.svg" alt=""><span>TAYF</span></div>
    <div id="cut-look"></div>
    <div id="cut-guest"><div class="pic"></div><div><b></b><span></span></div><i class="live">● متصل</i></div>
    <div id="cut-card"><b></b></div>
    <div id="cut-stamp">📁 ملف القضية مفتوح</div>
    <button id="cut-skip" type="button">تخطّي المشهد ⏭</button>`;
  stage.prepend(layer);
  stage.append(front, ui);

  const $ = (sel) => ui.querySelector(sel);
  const bars = [...ui.querySelectorAll('#cut-signal .bars i')];
  const staticCanvas = $('#cut-static');
  const staticCtx = staticCanvas.getContext('2d');
  const grainCanvas = $('#cut-grain');
  const grainCtx = grainCanvas.getContext('2d');
  let token = 0;
  let staticTimer = null;
  let grainTimer = null;
  let jitterTimer = null;
  let running = false;

  const wait = (ms, my) => new Promise((resolve, reject) => {
    setTimeout(() => (my === token ? resolve() : reject(new Error('cancelled'))), ms);
  });

  /* ---------- progress (YouTube-like chapters) ---------- */
  let CHAPTERS = ['العنوان', 'مكتب الدكتور', 'المكان', 'الحادثة', 'البلاغ'];
  function chapters(names) {
    CHAPTERS = names;
    $('#cut-progress .cp-track').innerHTML = names.map((t) => `<i title="${t}"><span></span></i>`).join('');
  }
  function chapter(index, seconds) {
    const segments = [...ui.querySelectorAll('#cut-progress .cp-track i span')];
    segments.forEach((seg, i) => { seg.style.transition = 'none'; seg.style.width = i < index ? '100%' : '0%'; });
    const current = segments[index];
    if (current) {
      void current.offsetWidth;
      current.style.transition = `width ${seconds}s linear`;
      current.style.width = '100%';
    }
    $('#cut-progress .cp-chapter span').textContent = `${index + 1}/${CHAPTERS.length} · ${CHAPTERS[index]}`;
  }

  /* ---------- look: grade, grain, depth, parallax ---------- */
  function grade(name) { $('#cut-grade').className = name ? `g-${name}` : ''; layer.dataset.grade = name || ''; }
  function grain(on) {
    clearInterval(grainTimer);
    grainCanvas.style.opacity = on ? '1' : '0';
    if (!on) return;
    grainTimer = setInterval(() => {
      const img = grainCtx.createImageData(200, 120);
      for (let i = 0; i < img.data.length; i += 4) {
        const v = 128 + (Math.random() - 0.5) * 255;
        img.data[i] = v; img.data[i + 1] = v; img.data[i + 2] = v; img.data[i + 3] = 11;
      }
      grainCtx.putImageData(img, 0, 0);
    }, 70);
  }
  /** Slow Ken-Burns move; the foreground travels further than the backdrop → parallax depth. */
  function drift(seconds, { scale = 1.06, x = -1.2, y = 0 } = {}) {
    [[layer, 1], [front, 1.9]].forEach(([el, k]) => {
      el.style.transition = 'none';
      el.style.transform = 'none';
      void el.offsetWidth;
      el.style.transition = `transform ${seconds}s cubic-bezier(.45,.05,.55,.95), filter .9s ease`;
      el.style.transform = `scale(${1 + (scale - 1) * k}) translate(${x * k}%, ${y * k}%)`;
    });
  }
  function depth(on) { layer.classList.toggle('dof', on); front.classList.toggle('dof', on); }

  /* ---------- transitions ---------- */
  async function dip(my, ms = 450) {
    $('#cut-fade').style.transition = `opacity ${ms}ms ease`;
    $('#cut-fade').style.opacity = '1';
    await wait(ms, my);
  }
  function undip(ms = 650) {
    $('#cut-fade').style.transition = `opacity ${ms}ms ease`;
    $('#cut-fade').style.opacity = '0';
  }
  function flash() {
    const el = $('#cut-flash');
    el.classList.remove('go');
    void el.offsetWidth;
    el.classList.add('go');
  }
  async function whip(my) {
    sfx.whoosh();
    stage.classList.remove('whip');
    void stage.offsetWidth;
    stage.classList.add('whip');
    await wait(260, my);
  }

  /* ---------- the cut between shots: each film picks its own (FILMS in game/cutscenes.py) ----------
   *  dip    fade through black            whip   a blurred whip-pan
   *  glitch a broken digital frame        iris   an old-film iris closing on the centre
   *  slide  the picture pushed off        flash  a white flash-cut                        */
  async function cut(kind, my) {
    const fx = $('#cut-fx');
    switch (kind) {
      case 'whip': await whip(my); return;
      case 'glitch':
        sfx.whoosh();
        stage.classList.remove('glitch'); void stage.offsetWidth; stage.classList.add('glitch');
        await wait(300, my); await dip(my, 140); return;
      case 'iris':
        fx.className = 'iris-close'; await wait(650, my);
        $('#cut-fade').style.transition = 'none'; $('#cut-fade').style.opacity = '1'; fx.className = ''; return;
      case 'slide':
        sfx.whoosh();
        stage.classList.remove('slide'); void stage.offsetWidth; stage.classList.add('slide');
        await wait(330, my); await dip(my, 120); return;
      case 'flash': flash(); sfx.impact(); await dip(my, 160); return;
      default: await dip(my, 380);
    }
  }
  function reveal(kind, ms = 600) {
    stage.classList.remove('slide', 'glitch'); // the cut's animation holds its last frame: let the new shot show
    if (kind === 'iris') {
      $('#cut-fade').style.transition = 'none'; $('#cut-fade').style.opacity = '0';
      const fx = $('#cut-fx'); fx.className = 'iris-open'; setTimeout(() => { if (fx.className === 'iris-open') fx.className = ''; }, 900);
      return;
    }
    undip(kind === 'glitch' || kind === 'flash' || kind === 'slide' ? 220 : ms);
  }

  /* ---------- typography: film subtitles + crime-show location card ---------- */
  async function subtitle(text, my, { hold = 0 } = {}) {
    const el = $('#cut-sub');
    el.innerHTML = '';
    el.classList.add('show');
    const words = text.split(' ');
    words.forEach((w, i) => {
      const span = document.createElement('span');
      span.textContent = w;
      span.style.animationDelay = `${i * 0.11}s`;
      el.append(span, ' ');
    });
    await wait(words.length * 110 + 300 + hold, my);
  }
  function clearSubtitle() { $('#cut-sub').classList.remove('show'); }
  async function locationCard(place, when, my) {
    const card = $('#cut-loc');
    card.classList.remove('show');
    const b = card.querySelector('b');
    const span = card.querySelector('span');
    b.textContent = '';
    span.textContent = when;
    void card.offsetWidth;
    card.classList.add('show');
    for (const ch of `📍 ${place}`) { b.textContent += ch; if (ch !== ' ') sfx.tick(); await wait(38, my); }
  }
  function hideLocationCard() { $('#cut-loc').classList.remove('show'); }

  /* ---------- HUD + interference effects ---------- */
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

  function showScene(data, which, offPitch = null, mode = 'play') {
    stopMatch();
    const scene = buildScene(data, which);
    layer.innerHTML = `<svg viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid slice">${defs}${scene.bg}</svg>`;
    front.innerHTML = `<svg viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid slice">${defs}${scene.fg}</svg>`;
    if (data.scene === 'stadium' && which !== 'office') startMatch(offPitch, mode);
  }

  /* the match: players and ball follow PLAY on a loop; a goal lights the crowd and the scoreboard */
  // one match clock for the whole film: a new shot of the stadium carries on the same match (and its score)
  let matchTimer = null, matchT0 = null, lastLoop = -1, goals = 1, firstGoalLoop = -1, streamCut = false;
  const MATCH_SPEED = 1.4, PLAY_START = 2.6;   // the film opens mid-move, so the goal comes in the first stadium shot
  let stopMatch = () => { clearInterval(matchTimer); matchTimer = null; };
  function endMatch() { stopMatch(); matchT0 = null; lastLoop = -1; goals = 1; firstGoalLoop = -1; streamCut = false; }
  function startMatch(offPitch, mode = 'play') {
    if (matchT0 === null) matchT0 = performance.now();
    const t0 = matchT0, a0 = performance.now();
    let tk = null, shaking = false, flickerT = null;
    const off = layer.querySelector(`#cs-p-${offPitch}`); if (off) off.style.display = 'none'; // he is talking with the doctor
    if (streamCut) { layer.querySelector('#cs-nosignal')?.setAttribute('opacity', '1'); layer.querySelector('#cs-screen-alert')?.setAttribute('opacity', '.8'); } // the stream stays down
    const spoken = (word) => [...document.querySelectorAll('#cut-sub span.on')].some((sp) => sp.textContent.includes(word));
    const place = (el, x, y, extra = '') => el.setAttribute('transform', `translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${pitchDepth(y).toFixed(3)})${extra}`);
    matchTimer = setInterval(() => {
      const el = (id) => layer.querySelector(id);
      if (!el('#cs-pitch')) { stopMatch(); return; }
      const T = ((performance.now() - t0) / 1000) * MATCH_SPEED + PLAY_START, loop = Math.floor(T / LOOP), t = T % LOOP;
      const score = document.querySelector('.lk-score i'); if (score) score.textContent = `${goals} - 0`;
      let pos;
      if (mode === 'attack') {
        const a = (performance.now() - a0) / 1000;
        if (tk === null && (spoken('المرمى') || a > 4.6)) {      // the cut, right on the commentator's word
          tk = a; sfx.impact();
          el('#cs-tackletext').setAttribute('opacity', '1'); setTimeout(() => el('#cs-tackletext')?.setAttribute('opacity', '0'), 1600);
          el('#cs-crowd')?.classList.remove('cheer'); void el('#cs-crowd')?.getBBox(); el('#cs-crowd')?.classList.add('cheer');
        }
        if (!shaking && (spoken('ترجف') || a > 7)) {              // «الصورة عم ترجف»: the big screen starts to shiver
          shaking = true; hooks.shake?.(0.025, 0.8); sfx.glitch();
          const content = el('#cs-screen-content');
          flickerT = setInterval(() => { if (content) content.style.opacity = String(0.25 + Math.random() * 0.75); }, 110);
        }
        pos = attackPositions(a, tk);
      } else {
        pos = {};
        for (const p of PLAYERS) pos[p.key] = along(PLAY[p.key], t);
        const scored = goals > 1 && loop > firstGoalLoop;          // the goal is in; from now on Abu Salim saves it
        pos.ball = along(scored ? SAVE_BALL : PLAY.ball, t);
      }
      for (const p of PLAYERS) {
        const g = el(`#cs-p-${p.key}`); if (!g) continue;
        const [x, y, moving] = pos[p.key];
        place(g, x, y); g.classList.toggle('idle', !moving);
      }
      place(el('#cs-ball'), pos.ball[0], pos.ball[1], ` rotate(${(T * 540) % 360})`);
      const pitch = el('#cs-pitch');                                // nearer players in front
      [...pitch.querySelectorAll('.cs-player')].sort((a, b) => a.transform.baseVal[0].matrix.f - b.transform.baseVal[0].matrix.f)
        .forEach((g) => pitch.insertBefore(g, el('#cs-ball')));
      if (mode === 'play' && t >= GOAL_AT && lastLoop !== loop) {
        lastLoop = loop;
        if (goals === 1 && !streamCut) {   // the one goal of the film (never after the broadcast is lost)
          goals = 2; firstGoalLoop = loop;
          el('#cs-goaltext').setAttribute('opacity', '1'); setTimeout(() => el('#cs-goaltext')?.setAttribute('opacity', '0'), 1800);
          el('#cs-crowd')?.classList.remove('cheer'); void el('#cs-crowd')?.getBBox(); el('#cs-crowd')?.classList.add('cheer');
          if (score) score.textContent = `${goals} - 0`;
          sfx.swell();
        } else {                       // every later shot: the keeper gets a hand to it
          el('#cs-savetext').setAttribute('opacity', '1'); setTimeout(() => el('#cs-savetext')?.setAttribute('opacity', '0'), 1500);
          sfx.impact();
        }
      }
    }, 40);
    const prevStop = stopMatch;
    stopMatch = () => { clearInterval(flickerT); prevStop(); stopMatch = prevStop; };
  }

  function incidentProps(data, phase, roots = [layer, front]) {
    const q = (sel) => roots.map((r) => r.querySelector(sel)).find(Boolean);
    const all = (sel) => roots.flatMap((r) => [...r.querySelectorAll(sel)]);
    if (data.prop === 'router' && q('#cs-router')) q('#cs-router').style.transform = phase ? 'translateX(430px)' : '';
    if (data.prop === 'truck' && q('#cs-truck')) q('#cs-truck').setAttribute('transform', phase ? 'translate(0 0)' : 'translate(1100 0)');
    if (data.prop === 'fan' && q('#cs-fan-blades animateTransform')) q('#cs-fan-blades animateTransform').setAttribute('dur', phase ? '0.25s' : '1.4s');
    if (data.prop === 'shelves') all('.cs-shelf').forEach((el, i) => { el.style.transitionDelay = `${i * 0.7}s`; el.style.opacity = phase ? '1' : '0'; });
    if (data.prop === 'phones') all('.cs-phone').forEach((el, i) => { el.style.transitionDelay = `${(i % 5) * 0.12}s`; el.style.opacity = phase ? '1' : '0'; });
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
    if (data.incident === 'noise') {          // interference: bars stay FULL, quality collapses, static
      sfx.glitch();
      staticOn(0.16);
      setBars(4, 0.2);
      if (screenContent) screenContent.style.filter = 'blur(2px) contrast(1.6)';
      await wait(1300, my);
      if (screenAlert) screenAlert.setAttribute('opacity', '1');
    } else if (data.incident === 'drop') {     // path loss: one sudden drop that stays low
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
      }, 110);
      await wait(2000, my);
      if (screenAlert) screenAlert.setAttribute('opacity', '.8');
      const bars = layer.querySelector('#cs-nosignal');
      if (bars) {                     // the live match: the whole broadcast drops, then the stadium comes back with its screen dead
        clearInterval(jitterTimer); setBars(0, 0); sfx.lost(); sfx.testTone?.(); bars.setAttribute('opacity', '1'); streamCut = true;
        await noSignal(my, 2800);
      }
    } else {                                   // fade: slow, steady decline
      sfx.fadeDown();
      for (let n = 3; n >= 0; n -= 1) {
        setBars(n, n / 4);
        if (screenContent) screenContent.style.opacity = String(0.2 + n * 0.2);
        await wait(750, my);
      }
      if (screenAlert) screenAlert.setAttribute('opacity', '1');
    }
  }

  /* No empty black in a film: behind a title or a card, the case's place shows already broken (its incident),
   * dark and soft so the words stay on top. The closing film (calm, in the office) shows the office. */
  function showBehind(data) {
    const el = $('#cut-behind');
    const calm = !data.scene || data.scene === 'office';
    const s = buildScene(data, calm ? 'office' : 'scene');
    el.innerHTML = `<svg viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid slice">${defs}${s.bg}${s.fg}</svg>`;
    el.dataset.incident = calm ? '' : (data.incident || '');
    if (!calm) {
      incidentProps(data, true, [el]);
      el.querySelector('#cs-screen-alert')?.setAttribute('opacity', '1');
      const content = el.querySelector('#cs-screen-content'); if (content) content.style.opacity = '.25';
      el.querySelector('#cs-nosignal')?.setAttribute('opacity', '1');
    }
    el.classList.add('show');
  }
  function hideBehind() { $('#cut-behind').classList.remove('show'); }

  /* the broadcast is lost: colour bars, rolling snow and «انقطع البث» over the whole frame (subtitles stay on top) */
  let nosigTimer = null;
  async function noSignal(my, ms) {
    const box = $('#cut-nosig'), snow = box.querySelector('.ns-snow'), g = snow.getContext('2d');
    const draw = () => { const img = g.createImageData(160, 50);
      for (let i = 0; i < img.data.length; i += 4) { const v = Math.random() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255; }
      g.putImageData(img, 0, 0); };
    draw(); clearInterval(nosigTimer); nosigTimer = setInterval(draw, 70);
    box.classList.add('show'); ui.classList.add('nosig-on');
    try { await wait(ms, my); } finally { box.classList.remove('show'); ui.classList.remove('nosig-on'); ui.classList.add('stream-down'); clearInterval(nosigTimer); }
  }

  function reset() {
    clearInterval(jitterTimer);
    clearInterval(nosigTimer); $('#cut-nosig')?.classList.remove('show'); ui.classList.remove('nosig-on', 'stream-down');
    endMatch();
    staticOn(0);
    grain(false);
    grade('');
    depth(false);
    [layer, front].forEach((el) => { el.style.transition = 'none'; el.style.transform = 'none'; });
    stage.classList.remove('whip');
    ui.classList.remove('title-on', 'presents-on');
    clearSubtitle();
    hideLocationCard();
    $('#cut-stamp').classList.remove('show');
    $('#cut-signal').classList.remove('show');
    look(null);
    $('#cut-guest').classList.remove('show', 'speaking');
    $('#cut-card').classList.remove('show');
    hideBehind();
    $('#cut-title').className = '';
    $('#cut-fade').style.transition = 'none';
    $('#cut-fade').style.opacity = '0';
  }

  function close() {
    reset();
    sfx.bedStop(1.2);
    hooks.look(null);
    hooks.guestLeave?.();
    running = false;
    layer.hidden = true;
    front.hidden = true;
    ui.hidden = true;
    stage.classList.remove('cutscene');
    hooks.setChrome(true);
  }

  /* ---------- looks: a frame around the whole film (live stream, CCTV, video call, news…) ---------- */
  let lookTimer = null;
  function look(name, data = {}) {
    clearInterval(lookTimer);
    const el = $('#cut-look');
    ui.dataset.look = name || '';
    layer.dataset.look = name || '';
    stage.dataset.look = name || '';
    if (!name) { el.innerHTML = ''; return; }
    const two = (n) => String(n).padStart(2, '0');
    const frames = {
      live: `<div class="lk-badge red">● LIVE</div><div class="lk-tl">بث مباشر · ${data.screen || ''}</div><div class="lk-tr">👁 <b class="lk-count">312</b></div>`,
      cctv: `<div class="lk-tl mono">CAM 03 · ${data.door || ''}</div><div class="lk-tr mono">● REC <b class="lk-clock"></b></div><div class="lk-scan"></div>`,
      call: `<div class="lk-bar"><span>🎥 ${data.screen || 'اجتماع أونلاين'}</span><b class="lk-clock"></b></div><div class="lk-toast">⚠ الاتصال غير مستقر…</div>`,
      noir: `<div class="lk-rain"></div><div class="lk-tl mono">${data.scene_time || ''} · ليلة ماطرة</div>`,
      news: `<div class="lk-badge red big">عاجل</div><div class="lk-tl">TAYF NEWS · ${data.place || ''}</div><div class="lk-ticker"><span>${data.ticker || ''}</span></div>`,
      horror: `<div class="lk-flicker"></div><div class="lk-tl mono">${data.place || ''} · ${data.scene_time || ''}</div>`,
      sports: `<div class="lk-score"><b>الجامعة</b><i>1 - 0</i><b>الضيوف</b><span class="lk-clock"></span></div><div class="lk-badge red">● LIVE</div>`,
      countdown: `<div class="lk-timer"><small>الوقت المتبقي</small><b class="lk-clock"></b></div>`,
    };
    el.innerHTML = frames[name] || '';
    let t = 0;
    const startSec = name === 'countdown' ? 59 * 60 + 12 : name === 'sports' ? 38 * 60 + 5 : 4 * 60 + 12;
    const tick = () => {
      t += 1;
      const c = el.querySelector('.lk-clock');
      const sec = name === 'countdown' ? startSec - t : startSec + t;
      if (c) {
        c.textContent = name === 'cctv'
          ? new Date(Date.UTC(2026, 10, 30, 14, 15, t)).toISOString().slice(0, 19).replace('T', ' ')
          : `${two(Math.floor(sec / 60))}:${two(sec % 60)}`;
      }
      const v = el.querySelector('.lk-count');
      if (v) v.textContent = String(312 + Math.round(Math.sin(t / 3) * 9) + t);
    };
    tick();
    lookTimer = setInterval(tick, 1000);
  }
  function lookAlarm(on) { ui.classList.toggle('lk-alarm', on); }

  /* ---------- a person on screen: subtitles with the speaker's name ---------- */
  function line(name, color, text) {
    const el = $('#cut-sub');
    el.innerHTML = '';
    el.classList.add('show', 'talk');
    const tag = document.createElement('b');
    tag.className = 'spk';
    tag.textContent = name;
    tag.style.color = color;
    el.append(tag, ' ');
    // the words wait, hidden, and appear as they are said (syncWords)
    return text.split(/\s+/).filter(Boolean).map((w) => {
      const span = document.createElement('span');
      span.className = 'sync';
      span.textContent = w;
      el.append(span, ' ');
      return span;
    });
  }
  /** Reveal a spoken line word by word with its clip: measured word times, else an even pace over the clip. */
  function syncWords(spans, who, audio) {
    const started = performance.now();
    const mine = (src) => Boolean(audio) && (src || '').includes(audio);
    const fallback = Math.max(2.4, spans.length * 0.42);
    const tick = () => {
      const c = hooks.clipTime?.(who) || null;
      let n;
      if (c && audio && !mine(c.src) && performance.now() - started < 2500) n = 0; // its clip is not loaded yet
      else if (c && c.playing) {
        n = window.__tayfWordsSaid?.(c.src, c.t, spans.length);
        if (n == null) n = Math.floor((c.t / Math.max(c.d, 0.1)) * spans.length * 1.04) + 1;
      } else if (c && c.src && !c.ended) n = 0; // the clip is about to start
      else n = Math.floor((((performance.now() - started) / 1000) / fallback) * spans.length) + 1;
      spans.forEach((s, i) => s.classList.toggle('on', i < n));
    };
    tick();
    const id = setInterval(tick, 40);
    return () => { clearInterval(id); spans.forEach((s) => s.classList.add('on')); };
  }
  function guestCard(g, on) {
    const el = $('#cut-guest');
    if (!on) { el.classList.remove('show', 'speaking'); return; }
    el.style.setProperty('--accent', g.color || C.gold);
    el.querySelector('.pic').innerHTML = g.photo ? `<img src="${g.photo}" alt="">` : `<span>${g.emoji || '👤'}</span>`;
    el.querySelector('b').textContent = g.name;
    el.querySelector('span').textContent = g.role || '';
    el.classList.add('show');
  }
  async function card(text, my, hold = 1400) {
    const el = $('#cut-card');
    const b = el.querySelector('b');
    b.textContent = '';
    el.classList.add('show');
    for (const ch of text) { b.textContent += ch; if (ch !== ' ') sfx.tick(); await wait(45, my); }
    await wait(hold, my);
    el.classList.remove('show');
    await wait(350, my);
  }

  /* ---------- the beats a film is made of (each level orders and styles them its own way) ---------- */
  const LABEL = { title: 'العنوان', office: 'مكتب الدكتور', scene: 'المكان', incident: 'الحادثة', talk: 'حوار', card: 'لقطة', brief: 'البلاغ' };
  const BEATS = {
    async title(b, data, my) {
      layer.innerHTML = '';
      showBehind(data);
      $('#cut-title').className = b.style ? `ct-${b.style}` : '';
      $('#cut-title .ct-presents').textContent = b.presents || 'طيف · TAYF يقدّم';
      $('#cut-title .ct-kicker').textContent = b.kicker || `القضية رقم ${data.level} ${data.icon}`;
      $('#cut-title .ct-name').textContent = data.title;
      $('#cut-title .ct-meta').textContent = `📍 ${data.place} · 🕒 ${data.time}`;
      ui.classList.add('presents-on');
      sfx.swell();
      await wait(1400, my);
      ui.classList.remove('presents-on');
      ui.classList.add('title-on');
      sfx.impact();
      await wait(2900, my);
      await dip(my, 380);
      ui.classList.remove('title-on');
      hideBehind();
    },
    async office(b, data, my) {
      showScene(data, 'office');
      front.hidden = false;
      grade(b.grade || 'warm');
      hooks.shot(b.from || 'office_a', b.to || 'office_b', 7);
      drift(7, { scale: 1.07, x: 1.4 });
      hooks.look([-0.55, -0.55], 2);
      undip();
      await locationCard('مكتب الدكتور محمد رسمي', `🕒 ${b.time || data.office_time}`, my);
      await subtitle(b.cap || data.office_caption, my, { hold: 900 });
      if (b.gesture !== false) hooks.gesture(b.gesture || 'think');
      hooks.look([0.45, 0.25], 1.5);
      await wait(1300, my);
      clearSubtitle();
      hideLocationCard();
    },
    async scene(b, data, my) {
      await cut(b.cut || 'dip', my);
      showScene(data, b.where || 'scene');
      front.hidden = false;
      grade(b.grade || 'cool');
      hooks.shot(b.from || 'est_a', b.to || 'est_b', 7);
      drift(7, { scale: 1.08, x: -1.6, y: 0.6 });
      if (b.signal !== false) { $('#cut-signal').classList.add('show'); setBars(4, 1); }
      hooks.look([-0.65, 0.2], 2);
      hooks.explain(true);
      reveal(b.cut);
      await locationCard(b.place || data.place, `🕒 ${b.time || data.scene_time}`, my);
      await subtitle(b.cap || data.scene_caption, my, { hold: 700 });
      hooks.explain(false);
    },
    async incident(b, data, my) {
      // the beat before may have ended on black (a talk dips out): lift it, or the whole incident plays on a black screen
      undip(350);
      sfx.riser(1.5);
      sfx.bedLevel(0.06, 1.4);
      await wait(1400, my);
      clearSubtitle();
      hideLocationCard();
      flash();
      sfx.impact();
      $('#cut-signal').classList.add('show');
      hooks.shot(b.from || 'inc_a', b.to || 'inc_b', 5.5);
      hooks.shake(0.05, 1.1);
      hooks.look([-0.9, 0.3], 7);
      grade(b.grade || 'alert');
      lookAlarm(true);
      hooks.gesture('shake');
      sfx.heartbeat(5);
      const effect = incident(data, my);
      await subtitle(b.cap || data.incident_caption, my, { hold: 600 });
      await effect;
      await wait(800, my);
      clearInterval(jitterTimer);
      staticOn(data.incident === 'noise' ? 0.06 : 0);
      clearSubtitle();
    },
    async card(b, data, my) {
      await cut(b.cut || 'dip', my);
      layer.innerHTML = '';
      front.hidden = true;
      showBehind(data);
      reveal(b.cut, 300);
      await card(b.text, my, b.hold || 1300);
      hideBehind();
    },
    async talk(b, data, my) {
      // a conversation: the guest stands beside the doctor (in 3D when they have a model, else on a call card)
      await cut(b.cut || 'dip', my);
      clearInterval(jitterTimer);
      staticOn(0);
      lookAlarm(false);
      $('#cut-signal').classList.remove('show');
      showScene(data, b.where || 'scene', b.guest, b.guest === 'commentator' ? 'attack' : 'play');
      front.hidden = false;
      grade(b.grade || 'talk');
      const g = data.guests[b.guest] || { name: b.guest };
      const in3d = b.call ? false : await hooks.guestEnter(b.guest);
      if (!in3d) guestCard(g, true);
      hooks.shot(b.from || (in3d ? 'two_a' : 'talk_a'), b.to || (in3d ? 'two_b' : 'talk_b'), 5);
      hooks.look(in3d ? [0.75, 0.08] : [0.5, 0.05], 3);
      sfx.bedLevel(0.012, 0.8);
      reveal(b.cut, 500);
      if (b.place) await locationCard(b.place, b.time ? `🕒 ${b.time}` : '', my);
      await wait(500, my);
      for (const [i, l] of b.lines.entries()) {
        const doc = l.who === 'doctor';
        const last = i === b.lines.length - 1;
        if (in3d && i > 0 && !last) hooks.view(doc ? 'd_single' : 'g_single', 0); // shot / reverse shot
        else if (in3d && last && b.lines.length > 2) hooks.shot('two_a', 'two_b', 4);
        const spans = line(doc ? 'د. محمد' : g.name, doc ? C.teal : (g.color || C.gold), l.text);
        if (!in3d) $('#cut-guest').classList.toggle('speaking', !doc);
        const unsync = syncWords(spans, doc ? 'doctor' : 'guest', l.audio);
        try { await hooks.say(l.who, l.audio, l.text, l.gesture, () => my === token); } finally { unsync(); }
        await wait(280, my);
      }
      hideLocationCard();
      clearSubtitle();
      $('#cut-sub').classList.remove('talk');
      sfx.bedLevel(0.03, 0.8);
      await dip(my, 380);
      hooks.guestLeave();
      guestCard(null, false);
      hooks.look(null);
    },
    async brief(b, data, my) {
      clearInterval(jitterTimer);
      staticOn(data.incident === 'noise' ? 0.05 : 0);
      clearSubtitle();
      await cut(b.cut || 'dip', my);
      $('#cut-signal').classList.remove('show');
      lookAlarm(false);
      if (b.keepLook !== true) look(null);
      showScene(data, b.where || 'office');
      front.hidden = false;
      grade('talk');
      depth(true);
      hooks.shot(b.from || 'talk_a', b.to || 'talk_b', 14);
      hooks.look('camera', 2.5);
      sfx.bedLevel(0.012, 0.8);
      reveal(b.cut, 700);
      await wait(500, my);
      await hooks.speak(my, () => my === token);
      sfx.bedLevel(0.03, 0.8);
      await wait(600, my);
      flash();
      $('#cut-stamp').textContent = b.stamp || '📁 ملف القضية مفتوح';   // each film signs off its own way
      $('#cut-stamp').classList.add('show');
      sfx.stamp();
      await wait(1300, my);
      await dip(my, 500);
    },
  };
  /** Old cutscene data (no beats): the classic five-part film. */
  const CLASSIC = [{ t: 'title' }, { t: 'office' }, { t: 'scene', cut: 'whip' }, { t: 'incident' }, { t: 'brief' }];

  /* ---------- the film ---------- */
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
    grain(true);
    $('#cut-skip').onclick = () => { stop(); onDone?.('skipped'); };
    const beats = data.beats?.length ? data.beats : CLASSIC;
    chapters(beats.map((b) => b.label || LABEL[b.t] || ''));
    try {
      // each film has its own music bed: a chord per look (noir in a low minor, horror dissonant, sports bright…)
      const CHORDS = { noir: [49, 58.27, 73.42], horror: [55, 58.27, 77.78], news: [65.41, 98, 130.8], sports: [73.42, 110, 146.8],
        countdown: [61.74, 92.5, 123.5], cctv: [50, 75, 100], live: [58.27, 87.31, 116.5], call: [69.3, 103.8, 138.6] };
      sfx.bedStart(CHORDS[data.look] || null);
      if (data.look) look(data.look, data);
      for (const [i, b] of beats.entries()) {
        if (b.look !== undefined) look(b.look, data);
        chapter(i, b.seconds || 7);
        // a beat may move the film elsewhere for a moment (another place, another symptom)
        await BEATS[b.t](b, b.set ? { ...data, ...b.set } : data, my);
      }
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

  /** Debug: freeze one shot ('office' | 'scene' | 'incident' | 'talk') for visual review. */
  function preview(data, which = 'scene') {
    token += 1;
    reset();
    stage.classList.add('cutscene');
    hooks.setChrome(false);
    layer.hidden = false; front.hidden = false; ui.hidden = false;
    grain(true);
    showScene(data, which === 'office' ? 'office' : 'scene');
    const shots = { office: ['office_b', 'warm', 'مكتب الدكتور محمد رسمي', data.office_caption],
      scene: ['est_b', 'cool', data.place, data.scene_caption], incident: ['inc_b', 'alert', data.place, data.incident_caption],
      talk: ['talk_b', 'talk', '', ''] }[which];
    hooks.view(shots[0], 0);
    grade(shots[1]);
    depth(which === 'talk');
    if (which === 'scene' || which === 'incident') { $('#cut-signal').classList.add('show'); setBars(4, 1); }
    if (which === 'incident') {
      incidentProps(data, true);
      const bad = { noise: [4, 0.2], drop: [1, 0.18], flicker: [2, 0.5], fade: [0, 0] }[data.incident] || [4, 1];
      setBars(bad[0], bad[1]);
      layer.querySelector('#cs-screen-alert')?.setAttribute('opacity', '1');
      if (data.incident === 'noise') staticOn(0.16);
    }
    if (shots[2]) {
      $('#cut-loc b').textContent = `📍 ${shots[2]}`;
      $('#cut-loc span').textContent = `🕒 ${which === 'office' ? data.office_time : data.scene_time}`;
      $('#cut-loc').classList.add('show');
      $('#cut-sub').innerHTML = shots[3].split(' ').map((w) => `<span style="opacity:1;transform:none">${w}</span>`).join(' ');
      $('#cut-sub').classList.add('show');
    }
  }

  return { play, stop, preview, close, get running() { return running; } };
}
