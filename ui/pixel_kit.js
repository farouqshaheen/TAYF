/* طيف — the pixel kit: sprites, a tiny 3x5 font and the scene painters shared
   by the pixel stage (dialogue + cutscenes) and the accusation desk.
   Everything draws on a low-resolution 2D context that the page scales up
   with image-rendering: pixelated. */
window.PK = (() => {
  'use strict';
  const C12 = (s, n = 12) => { const d = n - s.length, l = Math.floor(d / 2); return '.'.repeat(l) + s + '.'.repeat(d - l); };

  // ---------------------------------------------------------------- drawing helpers
  const rect = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); };
  function line(g, x0, y0, x1, y1, c, th = 1) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    g.fillStyle = c;
    const dx = Math.abs(x1 - x0), sx = x0 < x1 ? 1 : -1, dy = -Math.abs(y1 - y0), sy = y0 < y1 ? 1 : -1;
    let e = dx + dy;
    for (let i = 0; i < 3000; i++) {
      g.fillRect(x0, y0, th, th);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * e;
      if (e2 >= dy) { e += dy; x0 += sx; }
      if (e2 <= dx) { e += dx; y0 += sy; }
    }
  }
  function ring(g, cx, cy, r, c) {
    r = Math.round(r); if (r < 1) return;
    cx = Math.round(cx); cy = Math.round(cy); g.fillStyle = c;
    let x = r, y = 0, err = 1 - r;
    while (x >= y) {
      for (const [a, b] of [[x, y], [y, x], [-y, x], [-x, y], [-x, -y], [-y, -x], [y, -x], [x, -y]]) g.fillRect(cx + a, cy + b, 1, 1);
      y++;
      if (err < 0) err += 2 * y + 1; else { x--; err += 2 * (y - x) + 1; }
    }
  }
  function disc(g, cx, cy, r, c, shade) {
    for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) {
      if (x * x + y * y <= r * r + r * 0.8) { g.fillStyle = shade && x + y > r * 0.45 ? shade : c; g.fillRect(cx + x, cy + y, 1, 1); }
    }
  }
  function dither(g, x, y, w, h, c, step = 2) {
    g.fillStyle = c;
    for (let yy = 0; yy < h; yy++) for (let xx = (yy % 2); xx < w; xx += step) g.fillRect(x + xx, y + yy, 1, 1);
  }
  function drawGrid(g, grid, pal, x, y, s = 1, flip = false) {
    const w = grid[0].length;
    for (let r = 0; r < grid.length; r++) for (let c = 0; c < w; c++) {
      const ch = grid[r][flip ? w - 1 - c : c];
      if (ch === '.' || !pal[ch]) continue;
      g.fillStyle = pal[ch]; g.fillRect(Math.round(x) + c * s, Math.round(y) + r * s, s, s);
    }
  }
  function rng(seed) {
    return () => {
      seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ---------------------------------------------------------------- tiny 3x5 font (Latin + digits)
  const F = {
    A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111', F: '111100110100100',
    G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111',
    M: '101111111101101', N: '110101101101101', O: '010101101101010', P: '110101110100100', Q: '010101101110011', R: '110101110101101',
    S: '011100010001110', T: '111010010010010', U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101',
    Y: '101101010010010', Z: '111001010100111', 0: '111101101101111', 1: '010110010010111', 2: '110001010100111', 3: '110001010001110',
    4: '101101111001001', 5: '111100110001110', 6: '011100111101111', 7: '111001010010010', 8: '111101111101111', 9: '111101111001110',
    ':': '000010000010000', '.': '000000000000010', '%': '101001010100101', '-': '000000111000000', '!': '010010010000010',
    '/': '001001010100100', '#': '101111101111101', '*': '000010111010000', '?': '110001010000010', ' ': '000000000000000',
  };
  function text(g, str, x, y, c, s = 1) {
    g.fillStyle = c;
    let cx = Math.round(x);
    for (const ch of String(str).toUpperCase()) {
      const bits = F[ch] || F[' '];
      for (let i = 0; i < 15; i++) if (bits[i] === '1') g.fillRect(cx + (i % 3) * s, Math.round(y) + Math.floor(i / 3) * s, s, s);
      cx += 4 * s;
    }
  }
  const textW = (str, s = 1) => String(str).length * 4 * s - s;

  // ---------------------------------------------------------------- sprites
  const BASE = { k: '#0b0f24', s: '#e2a77e', S: '#b9805a', m: '#7a3b2e', w: '#ffffff' };
  const pal = (p) => Object.assign({}, BASE, p);

  // Dr. Mohammad Rasmi — body without arms (arms are drawn per pose)
  const DOC_FRONT = [
    C12('kkkkkk'), C12('kiihhiik'), C12('khhiihhhhk'), C12('khhhhhhhhk'), C12('kshhhhhhsk'), C12('kssssssssk'),
    C12('kgwgssgwgk'), C12('kssssSsssk'), C12('ksssmmsssk'), C12('kSssssSk'), C12('kkSSkk'),
    C12('knwrrwnk'), C12('knnwrrwnnk'), C12('knnnrrnnnk'), C12('knNnrrnNnk'), C12('knNnnnnNnk'), C12('knnnnnnnnk'),
    C12('kkkkGGkkkk'), C12('knnnnnnk'), C12('knnkknnk'), C12('kNNkkNNk'), C12('kkkkkkkk'),
  ];
  const DOC_BACK = DOC_FRONT.map((row, y) => {
    if (y >= 4 && y <= 8) return row.replace(/[sgwmS]/g, 'h');
    if (y === 9) return C12('khhhhhhk');
    if (y >= 11 && y <= 14) return row.replace(/[wr]/g, 'n');
    return row;
  });
  const DOC_PAL = pal({ i: '#a3a9bd', h: '#3d4152', g: '#0b0f24', n: '#26357a', N: '#18214f', r: '#d23b3b', G: '#f2c46d' });

  // the hooded jammer: who is under the hood is the whole case
  const HOOD = [
    C12('kkkkkk'), C12('kHHHHHHk'), C12('kHHhHHHHHk'), C12('kHHkkkkHHk'), C12('kHkkkkkkHk'), C12('kHkpkkpkHk'), C12('kHkkkkkkHk'),
    C12('kHHkkkkHHk'), C12('kHHHHHHk'), C12('kHHHHk'), C12('kHHHHHHHHk'), 'kHHHhHHhHHHk', 'kHHHhHHhHHHk', 'kHkHHHHHHkHk', 'kHkHHddHHkHk',
    'kHkHHHHHHkHk', 'kkkHHHHHHkkk', C12('kHHHHHHk'), C12('kHHkkHHk'), C12('kHHkkHHk'), C12('kDDkkDDk'), C12('kkkkkkkk'),
  ];
  const HOOD_PAL = pal({ H: '#2e1f52', h: '#45307a', p: '#ff4fd8', d: '#1a1230', D: '#15101f' });

  const face = (sides = '') => [C12('kssssssk', 12), C12('kskssksk'), C12('kssssssk'), C12('kssmmssk')];
  // Rami — student, purple hoodie, headphones
  const RAMI = [
    C12('kkkkkk'), C12('kqqqqqqk'), C12('kqbbbbbbqk'), C12('kbbbbbbbbk'),
    'QQ' + 'kssssssk' + 'QQ', 'QQ' + 'kskssksk' + 'QQ', 'QQ' + 'kssssssk' + 'QQ', C12('kssmmssk'), C12('kssssk'),
    C12('kuuuuk'), C12('kuuuuuuuuk'), 'kuuuuuuuuuuk', 'kuuuuqquuuuk', 'kuuUuquuUuuk', 'kuuUuuuuUuuk', 'kuukUUUUkuuk',
    'kskuuuuuuksk', 'kkkuuuuuukkk', C12('kjjjjjjk'), C12('kjjkkjjk'), C12('kjjkkjjk'), C12('kWWkkWWk'),
  ];
  const RAMI_PAL = pal({ q: '#9aa3b5', Q: '#3ddbc4', b: '#2b1d14', u: '#7a4fd0', U: '#5a34a8', j: '#2c4a7a', W: '#f0f0f0' });
  // Abu Saleem — maintenance technician: cap, grey moustache, overalls
  const ABU = [
    C12('kkkkkk'), C12('kcccccck'), C12('kcccccccck'), C12('kkkkkkkkkkkk', 12).replace(/^\.?/, ''),
    C12('kiissssiik'), C12('kskssssksk'), C12('kssssssssk'), C12('ksMMMMMMsk'), C12('kssmmssk'), C12('kssssk'),
    C12('kwwwwwwk'), 'kwoowwwwoowk', 'kwoooooooowk', 'kwooOooOoowk', 'kwoooooooowk', 'kwoooooooowk',
    'ksoooooooosk', 'kkkoooooookk', C12('kooooook'), C12('kookkook'), C12('kookkook'), C12('kBBkkBBk'),
  ];
  const ABU_PAL = pal({ c: '#2f6fd6', i: '#c9ccd6', M: '#c9ccd6', o: '#3159a8', O: '#f2c46d', B: '#5a3a22' });
  // Waleed — student activities: curly hair, yellow jacket, big smile
  const WALEED = [
    C12('kkkkkkkk'), C12('khHhhHhk'), C12('khhHhhHhhk'), C12('kHhhhhhhHk'), C12('khsssssshk'), C12('kskssssksk'),
    C12('kssssssssk'), C12('kssswwsssk'), C12('kssssssk'), C12('kssssk'),
    C12('kyyyyyyk'), 'kyyyywwyyyyk', 'kyyYywwyYyyk', 'kyyYyyyyYyyk', 'kyyyyyyyyyyk', 'kyyRRRRRRyyk',
    'ksyyyyyyyysk', 'kkkyyyyyykkk', C12('kjjjjjjk'), C12('kjjkkjjk'), C12('kjjkkjjk'), C12('kRRkkRRk'),
  ];
  const WALEED_PAL = pal({ h: '#3a2414', H: '#5a3a22', y: '#ffc845', Y: '#e09a1a', R: '#d23b3b', j: '#2c4a7a' });
  // Eng. Feras — contractor: hard hat, beard, hi-vis vest
  const FERAS = [
    C12('kkkkkk'), C12('kOOOOOOk'), C12('kOOOOOOOOk'), 'kOOOOOOOOOOk', C12('kssssssssk'), C12('kskssssksk'),
    C12('kssssssssk'), C12('kbbbbbbbbk'), C12('kbbmmbbk'), C12('kbbbbk'),
    C12('kggggggk'), 'kvvvggggvvvk', 'kvvvggggvvvk', 'kVVVVVVVVVVk', 'kvvvggggvvvk', 'kVVVVVVVVVVk',
    'ksvvvggggvsk', 'kkkggggggkkk', C12('kddddddk'), C12('kddkkddk'), C12('kddkkddk'), C12('kBBkkBBk'),
  ];
  const FERAS_PAL = pal({ O: '#ff8a1e', b: '#3a2414', g: '#8a93a6', v: '#b6f23a', V: '#ff8a1e', d: '#2a2f45', B: '#5a3a22' });

  const CHARS = {
    ghost: { grid: RAMI, pal: RAMI_PAL, name: 'RAMI' },
    absent: { grid: ABU, pal: ABU_PAL, name: 'ABU SALEEM' },
    shaky: { grid: WALEED, pal: WALEED_PAL, name: 'WALEED' },
    shadow: { grid: FERAS, pal: FERAS_PAL, name: 'ENG. FERAS' },
    hood: { grid: HOOD, pal: HOOD_PAL, name: '???' },
  };
  for (const c of Object.values(CHARS)) c.grid = c.grid.map((r) => (r.length > 12 ? r.slice(0, 12) : r.padEnd(12, '.')));

  // off-screen buffers so sprites are composed at 1x and scaled crisply
  const oc = document.createElement('canvas'); oc.width = 28; oc.height = 30;
  const ox = oc.getContext('2d');
  const oc2 = document.createElement('canvas'); oc2.width = 18; oc2.height = 24;
  const ox2 = oc2.getContext('2d');

  // hand positions (sprite px, relative to the body grid) for each pose
  function hands(pose, t) {
    const w = Math.sin(t * 9);
    switch (pose) {
      case 'wave': return [[0, 18], [12 + (w > 0 ? 1 : 0), 4 + (w > 0 ? 0 : 1)]];
      case 'think': return [[3, 16], [7, 9]];
      case 'point': return [[0, 18], [16, 12]];
      case 'present': return [[0, 18], [15, 8 + (Math.sin(t * 3) > 0 ? 0 : 1)]];
      case 'explain': return Math.sin(t * 2.4) > 0 ? [[-3, 15], [13, 14]] : [[-2, 13], [14, 16]];
      case 'open': return [[-3, 15], [13, 15]];
      case 'up': case 'celebrate': return [[-2 + (w > 0 ? 0 : 1), 3], [12 - (w > 0 ? 0 : 1), 3]];
      case 'cuffed': return [[4, 17], [6, 17]];
      case 'facepalm': return [[0, 18], [6, 7]];
      default: return [[0, 18], [10, 18]];
    }
  }
  /** Dr. Rasmi with feet at (x, y). o = {pose, t, talk, back, shake} */
  function doctor(g, x, y, s, o = {}) {
    const t = o.t || 0, pose = o.pose || 'idle';
    ox.clearRect(0, 0, 28, 30);
    const grid = o.back ? DOC_BACK : DOC_FRONT;
    const headDx = o.shake ? Math.round(Math.sin(t * 22)) : 0;
    const bob = (pose === 'celebrate' || pose === 'up') ? -Math.round(Math.abs(Math.sin(t * 7)) * 2) : (Math.sin(t * 2.2) > 0.6 ? -1 : 0);
    const bx = 8, by = 6 + bob;
    for (let r = 0; r < grid.length; r++) {
      let row = grid[r];
      if (r === 8 && o.talk && !o.back && Math.sin(t * 26) > 0) row = row.replace('mm', 'kk');
      for (let c = 0; c < 12; c++) {
        const ch = row[c]; if (ch === '.' || !DOC_PAL[ch]) continue;
        ox.fillStyle = DOC_PAL[ch]; ox.fillRect(bx + c + (r <= 10 ? headDx : 0), by + r, 1, 1);
      }
    }
    if (!o.back) {
      const [[lx, ly], [rx, ry]] = hands(pose, t);
      const arm = (sx, sy, hx, hy) => {
        line(ox, bx + sx, by + sy, bx + hx, by + hy, '#0b0f24', 3);
        line(ox, bx + sx + 0.5, by + sy + 0.5, bx + hx + 0.5, by + hy + 0.5, DOC_PAL.n, 2);
        ox.fillStyle = DOC_PAL.s; ox.fillRect(bx + hx, by + hy, 2, 2);
      };
      arm(0, 12, lx, ly); arm(10, 12, rx, ry);
    } else {
      ox.fillStyle = DOC_PAL.n; ox.fillRect(bx + 0, by + 12, 2, 6); ox.fillRect(bx + 10, by + 12, 2, 6);
    }
    g.imageSmoothingEnabled = false;
    g.drawImage(oc, 0, 0, 28, 30, Math.round(x - 14 * s), Math.round(y - 28 * s), 28 * s, 30 * s);
  }
  /** a suspect (or the hooded jammer) with feet at (x, y). o = {silhouette, alpha, flip, t, prop, shake} */
  function character(g, key, x, y, s, o = {}) {
    const ch = CHARS[key]; if (!ch) return;
    ox2.clearRect(0, 0, 18, 24);
    const p = o.silhouette ? Object.fromEntries(Object.keys(ch.pal).map((k) => [k, k === 'p' ? ch.pal.p : '#07080f'])) : ch.pal;
    const dx = o.shake ? Math.round(Math.sin((o.t || 0) * 30)) : 0;
    drawGrid(ox2, ch.grid, p, 3 + dx, 1, 1, !!o.flip);
    if (o.prop !== false && !o.silhouette) prop(ox2, key, o.t || 0);
    if (key === 'hood' && !o.silhouette && Math.sin((o.t || 0) * 12) > 0) { ox2.fillStyle = '#ff4fd8'; ox2.fillRect(15, 14, 1, 1); }
    if (key === 'hood') { ox2.fillStyle = '#3a3a4a'; ox2.fillRect(13, 15, 3, 2); }
    if (o.cuffed) { ox2.fillStyle = '#c9ccd6'; ox2.fillRect(5, 17, 2, 1); ox2.fillRect(11, 17, 2, 1); ox2.fillRect(7, 17, 4, 1); }
    g.save(); g.globalAlpha = o.alpha == null ? 1 : o.alpha; g.imageSmoothingEnabled = false;
    g.drawImage(oc2, 0, 0, 18, 24, Math.round(x - 9 * s), Math.round(y - 23 * s), 18 * s, 24 * s);
    g.restore();
  }
  function prop(c, key, t) {
    const R = (x, y, w, h, col) => { c.fillStyle = col; c.fillRect(x, y, w, h); };
    if (key === 'ghost') { R(14, 15, 2, 3, '#1a1a22'); R(14, 15, 2, 2, Math.sin(t * 8) > 0 ? '#3ddbc4' : '#a6fff0'); }
    if (key === 'absent') { R(13, 17, 5, 4, '#c0392b'); R(14, 16, 3, 1, '#0b0f24'); R(13, 18, 5, 1, '#8e2a20'); }
    if (key === 'shaky') { R(14, 12, 2, 3, '#f0f0f0'); R(16, 11, 2, 5, '#ffc845'); R(13, 13, 1, 1, '#0b0f24'); }
    if (key === 'shadow') { R(14, 13, 2, 7, '#3a7bd5'); R(14, 13, 2, 1, '#cfe1ff'); }
  }
  /** a framed portrait (head + shoulders) for the dialogue box / the desk */
  function portrait(g, key, w, h, t, talk) {
    g.imageSmoothingEnabled = false;
    g.clearRect(0, 0, w, h);
    if (key === 'doctor') {
      ox.clearRect(0, 0, 28, 30);
      for (let r = 0; r < 16; r++) {
        let row = DOC_FRONT[r];
        if (r === 8 && talk && Math.sin(t * 26) > 0) row = row.replace('mm', 'kk');
        for (let c = 0; c < 12; c++) { const ch = row[c]; if (ch === '.' || !DOC_PAL[ch]) continue; ox.fillStyle = DOC_PAL[ch]; ox.fillRect(c, r, 1, 1); }
      }
      const s = Math.floor(Math.min(w / 12, h / 15));
      g.drawImage(oc, 0, 0, 12, 16, Math.round((w - 12 * s) / 2), Math.round(h - 15 * s), 12 * s, 16 * s);
    } else if (CHARS[key]) {
      ox2.clearRect(0, 0, 18, 24);
      drawGrid(ox2, CHARS[key].grid.slice(0, 16), CHARS[key].pal, 0, 0);
      const s = Math.floor(Math.min(w / 12, h / 15));
      g.drawImage(oc2, 0, 0, 12, 16, Math.round((w - 12 * s) / 2), Math.round(h - 15 * s), 12 * s, 16 * s);
    }
  }
  function spriteURL(key, s = 4) {
    const c = document.createElement('canvas'); c.width = 18 * s; c.height = 24 * s;
    const g = c.getContext('2d');
    if (key === 'doctor') doctor(g, 9 * s, 23 * s, s * 18 / 28 | 0 || 1, { pose: 'idle' });
    else character(g, key, 9 * s, 23 * s, s, {});
    return c.toDataURL();
  }

  // ---------------------------------------------------------------- scene pieces
  function tod(str) {
    const m = String(str || '').match(/(\d{1,2})/); const h = m ? +m[1] : 12;
    if (/ليل/.test(str)) return 'night';
    if (/ص/.test(str)) return h < 7 ? 'night' : 'day';
    if (/م/.test(str) || /ظهر|عصر|مساء/.test(str)) { if (h === 12 || h < 4) return 'day'; if (h < 7) return 'evening'; return 'night'; }
    return 'day';
  }
  const SKY = { day: ['#4fa3f0', '#7cc0ff', '#a8d8ff'], evening: ['#3a2a6a', '#a8507a', '#ff9e5e'], night: ['#070b22', '#0d1333', '#151c45'] };
  function windowPane(g, x, y, w, h, when, t) {
    rect(g, x - 3, y - 3, w + 6, h + 6, '#3a3f6e');
    const sky = SKY[when] || SKY.day;
    for (let i = 0; i < 3; i++) rect(g, x, y + (h * i) / 3, w, h / 3 + 1, sky[i]);
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
    if (when === 'night') {
      for (let i = 0; i < 16; i++) { const sx = x + ((i * 37) % w), sy = y + ((i * 23) % (h - 14)); if (Math.sin(t * 3 + i) > -0.3) rect(g, sx, sy, 1, 1, '#c9d2ff'); }
      disc(g, x + w - 10, y + 8, 4, '#f3edd2', '#cfc6a3');
    } else if (when === 'evening') disc(g, x + w - 12, y + h - 12, 5, '#ffd27a');
    else { disc(g, x + 10, y + 8, 4, '#fff3b0'); rect(g, x + w * 0.4 + ((t * 2) % w), y + 6, 12, 3, '#ffffff'); rect(g, x + w * 0.4 + ((t * 2) % w) + 3, y + 4, 6, 2, '#ffffff'); }
    for (let xx = x, k = 0; xx < x + w; k++) {
      const bw = 6 + ((k * 5) % 7), bh = 6 + ((k * 11) % 12);
      rect(g, xx, y + h - bh, bw, bh, when === 'day' ? '#5b6aa8' : '#151a40');
      if (k % 2 && when !== 'day') rect(g, xx + 2, y + h - bh + 3, 1, 1, '#ffd27a');
      xx += bw + 1;
    }
    g.restore();
    rect(g, x + w / 2 - 1, y, 2, h, '#3a3f6e'); rect(g, x, y + h / 2 - 1, w, 2, '#3a3f6e');
  }
  function room(g, W, H, wall = '#1c2147', floor = '#2a2140', fy = Math.round(H * 0.7)) {
    rect(g, 0, 0, W, fy, wall);
    for (let x = 6; x < W; x += 16) rect(g, x, 0, 1, fy - 18, 'rgba(255,255,255,.035)');
    rect(g, 0, fy - 18, W, 18, 'rgba(0,0,0,.18)'); rect(g, 0, fy - 19, W, 1, 'rgba(255,255,255,.08)');
    rect(g, 0, fy, W, H - fy, floor);
    for (let x = 0; x < W; x += 14) rect(g, x, fy + ((x / 14) % 2 ? 5 : 10), 1, 6, 'rgba(0,0,0,.18)');
    rect(g, 0, fy, W, 1, 'rgba(255,255,255,.1)');
    return fy;
  }
  function lamp(g, x, fy, warm = '#ffe08a') {
    rect(g, x, 0, 1, 12, '#3a3f6e'); rect(g, x - 6, 12, 13, 4, '#2c3470'); rect(g, x - 4, 16, 9, 1, warm);
    g.save(); g.globalAlpha = 0.07;
    for (let yy = 17; yy < fy; yy += 2) { const half = 4 + (yy - 17) * 0.45; for (let xx = -half; xx < half; xx += 2) rect(g, x + xx + ((yy / 2) % 2), yy, 1, 1, warm); }
    g.restore();
  }
  function desk(g, x0, x1, top) {
    rect(g, x0, top, x1 - x0, 4, '#8a5a34'); rect(g, x0 + 2, top + 4, x1 - x0 - 4, 14, '#5e3b22');
    rect(g, x0 + 4, top + 8, 12, 1, '#7a4e2e'); rect(g, x0 + 4, top + 13, 12, 1, '#7a4e2e');
  }
  /** a CRT monitor; `show` draws what is on its screen */
  function crt(g, x, y, w, h, t, show, glow = '#3ddbc4') {
    g.save(); g.globalAlpha = 0.1 + 0.04 * Math.sin(t * 20); rect(g, x - 8, y - 6, w + 16, h + 14, glow); g.restore();
    rect(g, x, y, w, h, '#c9c1ad'); rect(g, x, y + h - 4, w, 4, '#a39a84');
    const sx = x + 4, sy = y + 4, sw = w - 8, sh = h - 11;
    rect(g, sx, sy, sw, sh, '#08161f');
    g.save(); g.beginPath(); g.rect(sx, sy, sw, sh); g.clip();
    if (show) show(g, sx, sy, sw, sh, t);
    if (Math.sin(t * 30) > 0.6) rect(g, sx, sy + ((t * 40) % sh), sw, 1, 'rgba(255,255,255,.12)');
    g.restore();
    rect(g, x + w / 2 - 4, y + h, 8, 3, '#8f8878');
    return { x: sx, y: sy, w: sw, h: sh };
  }
  /** what a CRT can show: the evidence types, a call, an upload, a live stream ... */
  function screenShow(kind, opt = {}) {
    return (g, x, y, w, h, t) => {
      const mid = y + h / 2;
      switch (kind) {
        case 'bars': for (let i = 0; i < Math.floor(w / 4); i++) { const isS = i === Math.floor(w / 8); const hh = isS ? Math.min(h - 3, 3 + (opt.spike || 0) * (h - 6)) : 2 + Math.round(3 + 2.5 * Math.sin(t * 6 + i * 1.3)); rect(g, x + 1 + i * 4, y + h - 1 - hh, 3, hh, isS ? '#ff4fd8' : '#3ddbc4'); } break;
        case 'rssi': case 'snr': case 'slope': case 'fluct': {
          let lx = x, ly = mid;
          for (let i = 0; i <= w; i += 2) {
            const u = i / w; let v;
            if (kind === 'rssi') v = u < 0.5 ? -0.3 : 0.25 + Math.sin(u * 30 + t) * 0.03;
            else if (kind === 'snr') v = -0.2 + u * 0.5 + Math.sin(u * 40 + t * 2) * 0.05;
            else if (kind === 'slope') v = -0.35 + u * 0.65;
            else v = Math.sin(u * 50 + t * 6) * 0.35 * (0.4 + u);
            const yy = mid + v * h; line(g, lx, ly, x + i, yy, kind === 'fluct' ? '#ffc845' : '#3ddbc4'); lx = x + i; ly = yy;
          }
          break;
        }
        case 'noise': for (let i = 0; i < w; i += 2) { const hh = 2 + (Math.random() * (h * 0.25 + (i / w) * h * 0.5)); rect(g, x + i, y + h - hh, 1, hh, '#ff4fd8'); } break;
        case 'packets': for (let i = 0; i < 24; i++) rect(g, x + 2 + (i % 8) * Math.floor((w - 4) / 8), y + 3 + Math.floor(i / 8) * 6, 3, 3, (i * 7 + Math.floor(t * 2)) % 5 === 0 ? '#ff5a6a' : '#3ddbc4'); break;
        case 'qpsk': for (const [qx, qy] of [[0.3, 0.3], [0.7, 0.3], [0.3, 0.7], [0.7, 0.7]]) for (let i = 0; i < 6; i++) { const a = i * 1.7 + t; rect(g, x + qx * w + Math.cos(a) * 3 * Math.sin(t + i), y + qy * h + Math.sin(a) * 3 * Math.cos(t * 1.3 + i), 1, 1, '#3ddbc4'); } break;
        case 'call': rect(g, x, y, w, h, '#2c3470'); { const fx = x + w / 2, fy2 = y + h * 0.55; disc(g, fx, fy2 - 4, 4, '#e2a77e'); rect(g, fx - 5, fy2 + 1, 10, y + h - fy2 - 1, '#3a3f6e'); rect(g, fx - 3, fy2 - 9, 6, 2, '#8a93a6'); } text(g, 'LIVE', x + 2, y + 2, '#ff5a6a'); break;
        case 'upload': { text(g, 'UPLOAD', x + 2, y + 3, '#3ddbc4'); const p = opt.p == null ? 0.63 : opt.p; rect(g, x + 2, y + h - 8, w - 4, 4, '#1f2a3a'); rect(g, x + 2, y + h - 8, (w - 4) * p, 4, '#3ddbc4'); text(g, Math.round(p * 100) + '%', x + 2, y + h - 15, '#a6fff0'); break; }
        case 'live': rect(g, x, y, w, h, '#1d3a5a'); disc(g, x + w / 2, y + h / 2 - 2, 3, '#e2a77e'); rect(g, x + w / 2 - 4, y + h / 2 + 2, 8, h / 2 - 2, '#26357a'); text(g, '* LIVE', x + 2, y + 2, Math.sin(t * 5) > 0 ? '#ff5a6a' : '#ffffff'); break;
        case 'exam': text(g, opt.timer || '59:12', x + 3, y + 3, '#ffe08a'); for (let i = 0; i < 3; i++) rect(g, x + 3, y + 11 + i * 4, w - 6 - i * 5, 2, '#3a4a6a'); break;
        case 'match': rect(g, x, y, w, h, '#2f8a3a'); rect(g, x + w / 2, y, 1, h, '#ffffff'); disc(g, x + w / 2 + Math.sin(t) * 6, y + h / 2, 1, '#ffffff'); text(g, '* LIVE', x + 2, y + 2, '#ffffff'); break;
        default: break;
      }
    };
  }
  function student(g, x, y, hair, shirt, front = false) {
    rect(g, x + 1, y, 4, 4, hair);
    if (front) { rect(g, x + 1, y + 2, 4, 2, '#e2a77e'); rect(g, x + 1, y + 2, 1, 1, '#0b0f24'); rect(g, x + 4, y + 2, 1, 1, '#0b0f24'); }
    rect(g, x, y + 4, 6, 3, shirt);
  }
  const HAIR = ['#2b1d14', '#3a2414', '#0b0f24', '#5a3a22', '#7a5230', '#2b2b33'];
  const SHIRT = ['#3159a8', '#7a4fd0', '#d23b3b', '#20a090', '#e09a1a', '#5b6aa8', '#c04f8a'];
  function crowd(g, x0, x1, y, gap, seed, t, front = false, excited = 0) {
    const R = rng(seed), heads = [];
    for (let x = x0; x < x1 - 5; x += gap) {
      const hop = excited && Math.sin(t * 9 + x) > 0.4 ? -1 : 0;
      student(g, x, y + hop, HAIR[(R() * HAIR.length) | 0], SHIRT[(R() * SHIRT.length) | 0], front);
      heads.push([x + 3, y]);
    }
    return heads;
  }
  function router(g, x, y, t, dead) {
    rect(g, x, y, 12, 5, '#e8e6e0'); rect(g, x, y + 4, 12, 1, '#a39a84');
    rect(g, x + 1, y - 6, 1, 6, '#3a3f4f'); rect(g, x + 10, y - 6, 1, 6, '#3a3f4f');
    for (let i = 0; i < 3; i++) rect(g, x + 3 + i * 2, y + 2, 1, 1, dead ? '#5b6470' : (Math.sin(t * 10 + i * 2) > 0 ? '#3ddbc4' : '#1f8f84'));
  }

  // ---------------------------------------------------------------- the scenes
  /* each painter draws a whole frame and returns hot spots:
     {screen: rect the incident attacks, hide: where the hooded jammer lurks, crowd: heads that react, floor} */
  const SCENES = {
    office(g, W, H, t, o) { // Dr. Rasmi's office / lab (talk + office beats)
      const fy = room(g, W, H);
      const when = tod(o.time);
      const ww = Math.min(64, Math.round(W * 0.32)), wx = Math.round(W * 0.06);
      windowPane(g, wx, Math.round(H * 0.12), ww, Math.round(H * 0.26), when, t);
      // bookshelf
      const bx = Math.round(W * 0.06), by = Math.round(H * 0.45);
      rect(g, bx, by, Math.min(40, W * 0.22), fy - by - 2, '#4a3020');
      for (let r = 0; r < 3; r++) for (let i = 0; i < 7; i++) rect(g, bx + 2 + i * 5, by + 2 + r * 9, 4, 7, ['#d23b3b', '#3159a8', '#f2c46d', '#20a090', '#7a4fd0'][(i + r * 2) % 5]);
      lamp(g, Math.round(W * 0.42), fy, when === 'night' ? '#ffe08a' : '#fff6d0');
      const dx0 = Math.round(W * 0.56), dx1 = Math.min(W - 4, dx0 + Math.max(66, Math.round(W * 0.38))), top = fy - 18;
      desk(g, dx0, dx1, top);
      const mw = 44, mh = 34, mx = Math.round((dx0 + dx1) / 2 - mw / 2), my = top - mh - 2;
      const scr = crt(g, mx, my, mw, mh, t, screenShow(o.show || 'bars', o.showOpt || {}), o.alarm ? '#ff4fd8' : '#3ddbc4');
      rect(g, mx - 2, top - 2, mw + 4, 2, '#7d7564');
      rect(g, dx1 - 12, top - 6, 5, 6, '#e8e1d2'); rect(g, dx1 - 7, top - 5, 2, 3, '#e8e1d2');
      // wall clock with the time of the scene
      const cx = Math.round(W * 0.5), cy = Math.round(H * 0.1);
      if (o.clock) { rect(g, cx - 13, cy - 4, 27, 11, '#0b0f24'); rect(g, cx - 12, cy - 3, 25, 9, '#1f2a3a'); text(g, o.clock, cx - textW(o.clock) / 2, cy - 1, '#ff5a6a'); }
      return { screen: scr, hide: { x: Math.round(W * 0.06) + 8, y: fy }, crowd: [], floor: fy, docX: Math.round(W * 0.34) };
    },
    hall(g, W, H, t, o) { // lecture hall 322A: projector screen, rows of students
      const fy = room(g, W, H, '#1e2448', '#26203c', Math.round(H * 0.5));
      const sw = Math.round(W * 0.56), sh = Math.round(H * 0.26), sx = Math.round((W - sw) / 2), sy = Math.round(H * 0.08);
      rect(g, sx - 2, sy - 2, sw + 4, sh + 4, '#d8d8d8'); rect(g, sx, sy, sw, sh, '#0b1626');
      screenShow('live')(g, sx + 2, sy + 2, sw - 4, sh - 4, t);
      rect(g, W - 22, Math.round(H * 0.2), 16, fy - Math.round(H * 0.2), '#5e3b22'); rect(g, W - 20, Math.round(H * 0.24), 12, 6, '#f2e6c8');
      text(g, '322A', W - 20 + 6 - textW('322A') / 2 + 1, Math.round(H * 0.24) + 1, '#0b0f24');
      let heads = [];
      for (let r = 0; r < 3; r++) {
        const y = fy + 8 + r * Math.round((H - fy - 10) / 3);
        heads = heads.concat(crowd(g, 6 + r * 3, W - 6, y, 9, 11 + r, t));
        rect(g, 2, y + 7, W - 4, 3, '#5e3b22');
      }
      return { screen: { x: sx, y: sy, w: sw, h: sh }, hide: { x: W - 12, y: fy + 6 }, crowd: heads, floor: fy };
    },
    lab(g, W, H, t, o) { // networks lab: routers on the benches
      const fy = room(g, W, H, '#1d2a44', '#24263a', Math.round(H * 0.5));
      rect(g, 8, Math.round(H * 0.08), Math.round(W * 0.34), Math.round(H * 0.22), '#e9eef2');
      for (let i = 0; i < 4; i++) rect(g, 12, Math.round(H * 0.12) + i * 6, Math.round(W * 0.34) - 10 - i * 7, 1, '#3159a8');
      const mx = Math.round(W * 0.58), mw = Math.round(W * 0.34);
      const scr = { x: mx, y: Math.round(H * 0.08), w: mw, h: Math.round(H * 0.22) };
      rect(g, scr.x - 2, scr.y - 2, scr.w + 4, scr.h + 4, '#3a3f6e'); rect(g, scr.x, scr.y, scr.w, scr.h, '#08161f');
      screenShow('bars')(g, scr.x + 2, scr.y + 2, scr.w - 4, scr.h - 4, t);
      const heads = [];
      for (let r = 0; r < 2; r++) {
        const y = fy + 10 + r * Math.round((H - fy - 10) / 2);
        rect(g, 4, y + 6, W - 8, 4, '#8a8f9e');
        for (let x = 10; x < W - 16; x += 30) router(g, x + r * 8, y + 1, t, o.dead && r === 1);
        heads.push(...crowd(g, 18 + r * 6, W - 6, y + 10, 14, 21 + r, t, true));
      }
      return { screen: scr, hide: { x: 10, y: fy + 4 }, crowd: heads, floor: fy };
    },
    meeting(g, W, H, t, o) { // the doctor's office during the dean's online meeting, with Waleed's metal fan
      const fy = room(g, W, H, '#232a4e', '#2a2140');
      windowPane(g, Math.round(W * 0.06), Math.round(H * 0.12), Math.min(54, Math.round(W * 0.26)), Math.round(H * 0.24), 'day', t);
      const top = fy - 18, dx0 = Math.round(W * 0.3), dx1 = Math.round(W * 0.8);
      desk(g, dx0, dx1, top);
      const lw = 40, lh = 26, lx = Math.round((dx0 + dx1) / 2 - lw / 2), ly = top - lh;
      rect(g, lx - 2, ly - 2, lw + 4, lh + 2, '#3a3f4f'); rect(g, lx - 6, top - 2, lw + 12, 2, '#8a8f9e');
      const scr = { x: lx, y: ly, w: lw, h: lh - 2 };
      screenShow('call')(g, scr.x, scr.y, scr.w, scr.h, t);
      // the metal fan
      const fx = Math.round(W * 0.88), fyy = fy - 26;
      rect(g, fx - 1, fyy, 2, 26, '#8a8f9e'); rect(g, fx - 6, fy - 2, 12, 2, '#5b6470');
      ring(g, fx, fyy, 9, '#c9ccd6'); ring(g, fx, fyy, 8, '#8a8f9e');
      const a = t * (o.fan || 4);
      for (let k = 0; k < 3; k++) { const ang = a + (k * Math.PI * 2) / 3; line(g, fx, fyy, fx + Math.cos(ang) * 7, fyy + Math.sin(ang) * 7, '#e8e6e0', 2); }
      disc(g, fx, fyy, 1, '#5b6470');
      return { screen: scr, hide: { x: fx - 16, y: fy }, crowd: [], floor: fy, docX: Math.round(W * 0.2) };
    },
    night_lab(g, W, H, t, o) { // late night, marks upload; a truck creeps up outside the window
      const fy = room(g, W, H, '#10142e', '#1a1530');
      const ww = Math.round(W * 0.56), wx = Math.round(W * 0.06), wy = Math.round(H * 0.1), wh = Math.round(H * 0.34);
      windowPane(g, wx, wy, ww, wh, 'night', t);
      const truckX = wx + ww - (o.p || 0) * (ww + 20) * 0.9;
      g.save(); g.beginPath(); g.rect(wx, wy, ww, wh); g.clip();
      rect(g, truckX, wy + wh - 22, 40, 18, '#d8d8d8'); rect(g, truckX - 12, wy + wh - 16, 12, 12, '#d23b3b'); rect(g, truckX - 10, wy + wh - 14, 6, 5, '#7cc0ff');
      disc(g, truckX - 4, wy + wh - 3, 2, '#0b0f24'); disc(g, truckX + 30, wy + wh - 3, 2, '#0b0f24'); text(g, 'CARGO', truckX + 8, wy + wh - 16, '#5b6470');
      g.restore();
      const top = fy - 18, dx0 = Math.round(W * 0.58), dx1 = W - 4;
      desk(g, dx0, dx1, top);
      const scr = crt(g, Math.round((dx0 + dx1) / 2 - 22), top - 36, 44, 34, t, screenShow('upload', { p: 0.63 - (o.p || 0) * 0.05 }), '#3ddbc4');
      lamp(g, Math.round(W * 0.42), fy, '#ffd27a');
      return { screen: scr, hide: { x: wx + ww + 8, y: fy }, crowd: [], floor: fy, docX: Math.round(W * 0.36) };
    },
    auditorium(g, W, H, t, o) { // 300 guests, a big screen, and pockets full of hotspots
      const fy = Math.round(H * 0.42);
      rect(g, 0, 0, W, H, '#140f26'); rect(g, 0, fy, W, H - fy, '#1e1636');
      const sw = Math.round(W * 0.6), sh = Math.round(H * 0.28), sx = Math.round((W - sw) / 2), sy = Math.round(H * 0.06);
      rect(g, sx - 3, sy - 3, sw + 6, sh + 6, '#3a2f58'); rect(g, sx, sy, sw, sh, '#0b1626');
      screenShow('live')(g, sx + 2, sy + 2, sw - 4, sh - 4, t);
      text(g, 'CYBER SEC 2026', sx + 3, sy + sh - 7, '#ffe08a');
      rect(g, W / 2 - 6, fy - 12, 12, 12, '#5e3b22'); rect(g, 0, fy - 2, W, 2, '#3a2f58');
      let heads = [];
      for (let r = 0; r < 4; r++) heads = heads.concat(crowd(g, 2 + (r % 2) * 4, W - 2, fy + 6 + r * Math.round((H - fy - 6) / 4), 7, 31 + r, t));
      if (o.phones) for (let i = 0; i < 9; i++) { const hh = heads[(i * 7) % heads.length]; if (hh && Math.sin(t * 6 + i) > -0.4) rect(g, hh[0] + 2, hh[1] + 4, 1, 2, '#ff4fd8'); }
      return { screen: { x: sx, y: sy, w: sw, h: sh }, hide: { x: W - 10, y: fy + 4 }, crowd: heads, floor: fy };
    },
    library(g, W, H, t, o) { // shelves; new metal racks rise one by one
      const fy = room(g, W, H, '#2a1f1a', '#3a2a20', Math.round(H * 0.62));
      for (let s = 0; s < 3; s++) {
        const x = 6 + s * Math.round(W / 3), w = Math.round(W / 3) - 10;
        rect(g, x, Math.round(H * 0.06), w, fy - Math.round(H * 0.06), '#5e3b22');
        for (let r = 0; r < 4; r++) for (let i = 0; i < w / 4 - 1; i++) rect(g, x + 2 + i * 4, Math.round(H * 0.08) + r * Math.round((fy - H * 0.1) / 4), 3, 8, ['#d23b3b', '#3159a8', '#f2c46d', '#20a090', '#7a4fd0', '#e8e1d2'][(i * 3 + r + s) % 6]);
      }
      const racks = Math.floor((o.p || 0) * 4 + 0.001);
      for (let i = 0; i < racks; i++) { const x = 8 + i * Math.round((W - 16) / 4); rect(g, x, fy - 28, 6, 30, '#8a93a6'); for (let r = 0; r < 4; r++) rect(g, x - 1, fy - 26 + r * 7, 8, 1, '#c9ccd6'); }
      rect(g, 6, fy + 10, W - 12, 4, '#8a5a34');
      const heads = crowd(g, 10, W - 10, fy + 3, 16, 41, t, true);
      for (let x = 14; x < W - 16; x += 16) { rect(g, x, fy + 7, 7, 3, '#c9ccd6'); rect(g, x + 1, fy + 7, 5, 2, '#3ddbc4'); }
      const scr = { x: 14, y: fy + 7, w: W - 30, h: 3 };
      return { screen: scr, hide: { x: W - 10, y: fy + 2 }, crowd: heads, floor: fy + 18 };
    },
    stadium(g, W, H, t, o) { // the university match, a camera on a tripod, fans' buses circling
      rect(g, 0, 0, W, H, '#4fa3f0'); rect(g, 0, Math.round(H * 0.08), W, Math.round(H * 0.1), '#7cc0ff');
      const sy = Math.round(H * 0.18), fy = Math.round(H * 0.46);
      rect(g, 0, sy, W, fy - sy, '#3a3f6e');
      for (let r = 0; r < 4; r++) for (let x = 2 + (r % 2) * 3; x < W; x += 5) rect(g, x, sy + 3 + r * 6, 3, 3, SHIRT[(x * 7 + r * 3) % SHIRT.length]);
      for (let i = 0; i < 6; i++) rect(g, 0, fy + i * Math.round((H - fy) / 6), W, Math.round((H - fy) / 6), i % 2 ? '#2f8a3a' : '#38a046');
      rect(g, 0, fy, W, 1, '#ffffff'); rect(g, W / 2, fy, 1, H - fy, '#ffffff'); ring(g, W / 2, fy + (H - fy) / 2, 10, '#ffffff');
      const cx = Math.round(W * 0.18), cy = fy + 26;
      line(g, cx, cy, cx - 6, cy + 18, '#3a3f4f'); line(g, cx, cy, cx + 6, cy + 18, '#3a3f4f'); line(g, cx, cy, cx, cy + 18, '#3a3f4f');
      rect(g, cx - 6, cy - 6, 12, 7, '#1a1a22'); rect(g, cx + 6, cy - 5, 3, 5, '#3a3f4f'); rect(g, cx - 5, cy - 5, 1, 1, Math.sin(t * 6) > 0 ? '#ff3b3b' : '#5b1010');
      if (o.buses) for (let b = 0; b < 2; b++) { const bx = ((t * 30 + b * W * 0.6) % (W + 60)) - 50, by = H - 16 - b * 8; rect(g, bx, by, 40, 12, '#ffc845'); for (let w = 0; w < 5; w++) rect(g, bx + 3 + w * 7, by + 2, 5, 4, '#7cc0ff'); disc(g, bx + 8, by + 12, 2, '#0b0f24'); disc(g, bx + 32, by + 12, 2, '#0b0f24'); }
      const mon = { x: Math.round(W * 0.62), y: Math.round(H * 0.02), w: Math.round(W * 0.34), h: Math.round(H * 0.14) };
      rect(g, mon.x - 2, mon.y - 2, mon.w + 4, mon.h + 4, '#0b0f24');
      screenShow('match')(g, mon.x, mon.y, mon.w, mon.h, t);
      return { screen: mon, hide: { x: W - 10, y: fy + 10 }, crowd: [], floor: H - 2 };
    },
    exam(g, W, H, t, o) { // the final exam: laptops in rows, a timer on the wall, an access point on the ceiling
      const fy = room(g, W, H, '#1f2440', '#262036', Math.round(H * 0.42));
      const tw2 = 34, tx = Math.round(W / 2 - tw2 / 2);
      rect(g, tx - 2, 4, tw2 + 4, 13, '#0b0f24'); rect(g, tx, 6, tw2, 9, '#1f2a3a');
      const left = 3552 - Math.floor(t);
      text(g, String(Math.floor(left / 60)).padStart(2, '0') + ':' + String(left % 60).padStart(2, '0'), tx + 6, 8, '#ff5a6a');
      const ax = Math.round(W * 0.2);
      rect(g, ax - 7, 0, 14, 4, '#e8e6e0'); rect(g, ax - 1, 3, 2, 1, o.dead ? '#5b6470' : (Math.sin(t * 5) > 0 ? '#3ddbc4' : '#1f8f84'));
      const heads = [];
      for (let r = 0; r < 3; r++) {
        const y = fy + 6 + r * Math.round((H - fy - 8) / 3);
        for (let x = 6 + (r % 2) * 6; x < W - 12; x += 20) {
          rect(g, x, y + 8, 14, 2, '#8a5a34'); rect(g, x + 3, y + 3, 8, 5, '#c9ccd6'); rect(g, x + 4, y + 4, 6, 3, o.dead ? '#3a3f4f' : '#3ddbc4');
          student(g, x + 4, y + 9, HAIR[(x + r) % HAIR.length], SHIRT[(x * 3 + r) % SHIRT.length]); heads.push([x + 7, y + 9]);
        }
      }
      return { screen: { x: tx, y: 6, w: tw2, h: 9 }, hide: { x: W - 8, y: fy + 4 }, crowd: heads, floor: fy };
    },
  };

  return { C12, rect, line, ring, disc, dither, drawGrid, rng, text, textW, doctor, character, portrait, spriteURL, CHARS, SCENES, crt, screenShow, tod, windowPane };
})();
