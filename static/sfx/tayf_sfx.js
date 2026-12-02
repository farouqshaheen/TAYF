/* طيف — the game's sound effects, synthesized with Web Audio (no audio files).
 *
 * One library for every screen: ui/sfx.py inlines this file into a page in place of its /*__SFX__*\/ marker
 * (Streamlit's static server sends .js as text/plain, so it cannot be loaded by URL). It defines
 * window.TAYF_SFX with short, named effects. It stays silent when the title menu's SOUND switch is off
 * (localStorage 'tayf_sound') or the effects are muted ('tayf_sfx'), and browsers only let it start after
 * the first click on the page.
 */
(() => {
  if (window.TAYF_SFX) return;
  let A = null, out = null;
  const enabled = () => localStorage.getItem('tayf_sound') !== 'off' && localStorage.getItem('tayf_sfx') !== 'off';
  function boot() {
    if (!enabled()) return false;
    if (A) { if (A.state !== 'running') A.resume(); return A.state !== 'closed'; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return false;
    A = new AC();
    const comp = A.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 3; comp.connect(A.destination);
    out = A.createGain(); out.gain.value = 0.55; out.connect(comp);
    return true;
  }
  function tone(f, dur, { type = 'sine', vol = 0.25, at = 0, slide = 0, attack = 0.005 } = {}) {
    if (!boot()) return; const t = A.currentTime + at, o = A.createOscillator(), g = A.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t); if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(20, f + slide), t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(out); o.start(t); o.stop(t + dur + 0.05);
  }
  function noise(dur, { vol = 0.25, at = 0, freq = 1200, q = 1, type = 'bandpass', slide = 0 } = {}) {
    if (!boot()) return; const t = A.currentTime + at, n = Math.max(1, Math.floor(A.sampleRate * dur));
    const b = A.createBuffer(1, n, A.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < n; i += 1) d[i] = (Math.random() * 2 - 1) * (1 - i / n);
    const s = A.createBufferSource(); s.buffer = b; const f = A.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t); f.Q.value = q;
    if (slide) f.frequency.exponentialRampToValueAtTime(Math.max(40, freq + slide), t + dur);
    const g = A.createGain(); g.gain.value = vol; s.connect(f); f.connect(g); g.connect(out); s.start(t);
  }
  const seq = (notes, { type = 'triangle', vol = 0.18, step = 0.12 } = {}) => notes.forEach((f, i) => f && tone(f, step * 1.7, { type, vol, at: i * step }));
  // a pentatonic scale: every case on the map gets its own note, and any order still sounds musical
  const SCALE = [523, 587, 659, 784, 880, 1046, 1175, 1318, 1568];
  let lastStep = 0, foot = false;
  window.TAYF_SFX = {
    unlock: () => boot(),
    click: () => { tone(1250, 0.04, { type: 'square', vol: 0.06 }); tone(2100, 0.03, { vol: 0.05, at: 0.02 }); },
    hover: () => tone(1800, 0.03, { vol: 0.03 }),
    select: (i = 0) => { const f = SCALE[i % SCALE.length]; tone(f, 0.35, { type: 'triangle', vol: 0.2 }); tone(f * 1.5, 0.45, { vol: 0.08, at: 0.06 }); tone(f * 2, 0.6, { vol: 0.04, at: 0.1 }); },
    card: () => noise(0.22, { vol: 0.14, freq: 900, q: 0.7, slide: 2200 }),
    locked: () => { tone(220, 0.09, { type: 'square', vol: 0.12 }); noise(0.06, { vol: 0.2, freq: 3000, at: 0.02 }); tone(160, 0.18, { type: 'square', vol: 0.1, at: 0.1 }); },
    // a light footstep (a shoe tapping the floor), left and right a little different: never a low rumble
    step: () => { const now = performance.now(); if (now - lastStep < 280) return; lastStep = now; foot = !foot;
      noise(0.035, { vol: 0.09, freq: foot ? 2600 : 3100, q: 1.2, type: 'highpass' }); tone(foot ? 420 : 470, 0.03, { type: 'triangle', vol: 0.04 }); },
    start: () => { noise(0.35, { vol: 0.1, freq: 1200, slide: 3500, q: 0.8 }); seq([523, 659, 784, 1046], { type: 'triangle', vol: 0.13, step: 0.07 }); },
    unlockCase: () => { seq([523, 659, 784, 1046, 1318], { vol: 0.16, step: 0.09 }); tone(1568, 0.9, { vol: 0.06, at: 0.45 }); noise(0.6, { vol: 0.05, freq: 6000, at: 0.4, q: 0.4 }); },
    tick: () => tone(1100, 0.05, { type: 'square', vol: 0.07 }),
    go: () => { tone(784, 0.12, { type: 'square', vol: 0.1 }); tone(1046, 0.3, { type: 'square', vol: 0.1, at: 0.1 }); },
    toggle: (on) => tone(on ? 880 : 660, 0.08, { type: 'square', vol: 0.08, slide: on ? 300 : -200 }),
    right: () => { tone(880, 0.12, { type: 'triangle', vol: 0.18 }); tone(1318, 0.3, { type: 'triangle', vol: 0.16, at: 0.09 }); },
    wrong: () => { tone(200, 0.16, { type: 'sawtooth', vol: 0.1 }); tone(150, 0.3, { type: 'sawtooth', vol: 0.1, at: 0.14 }); },
    perfect: () => { seq([523, 659, 784, 1046, 0, 1046], { vol: 0.17, step: 0.1 }); tone(1568, 0.8, { vol: 0.07, at: 0.55 }); },
    next: () => noise(0.16, { vol: 0.12, freq: 1600, q: 0.9, slide: 1800 }),
    prev: () => noise(0.16, { vol: 0.12, freq: 3200, q: 0.9, slide: -1800 }),
    node: (lit) => (lit ? tone(1046, 0.3, { type: 'triangle', vol: 0.15 }) : tone(440, 0.2, { type: 'triangle', vol: 0.1 })),
    page: () => { noise(0.25, { vol: 0.14, freq: 2500, q: 0.5, slide: -1500 }); noise(0.12, { vol: 0.08, freq: 5000, at: 0.08 }); },
    // the phone: a two-tone ring (one burst per call), picking up, hanging up
    ring: () => { for (let k = 0; k < 8; k += 1) { tone(1320, 0.05, { type: 'square', vol: 0.07, at: k * 0.1 }); tone(1660, 0.05, { type: 'square', vol: 0.06, at: k * 0.1 + 0.05 }); } },
    pickup: () => { noise(0.08, { vol: 0.2, freq: 1500 }); tone(880, 0.12, { vol: 0.1, at: 0.05 }); },
    hangup: () => { tone(480, 0.12, { type: 'square', vol: 0.08 }); tone(480, 0.12, { type: 'square', vol: 0.08, at: 0.2 }); tone(480, 0.12, { type: 'square', vol: 0.08, at: 0.4 }); },
    rise: (i = 0) => tone(SCALE[i % SCALE.length], 0.16, { vol: 0.07 }),
  };
  // the first click anywhere on the page wakes the audio up
  document.addEventListener('pointerdown', () => boot(), { capture: true });
})();
