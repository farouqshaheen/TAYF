/* طيف — the adaptive score: synthesized live with Web Audio (no audio files), one engine for the whole game.
 *
 * Loaded once into the Streamlit page itself (not into a component's iframe), so it keeps playing while
 * Streamlit reruns and redraws the screens. Every screen only tells it its mood:
 *   window.__tayfMusic.set('calm' | 'study' | 'tense' | 'danger' | 'triumph' | 'sad' | 'off')
 * and the engine glides from one to the next (pad chords, a heartbeat pulse, clock ticks, a bell motif).
 * It obeys the title menu's SOUND switch (localStorage 'tayf_sound') and its own 🎵 button ('tayf_music').
 * Browsers only start audio after a click: the engine waits for the first one.
 */
(() => {
  if (window.__tayfMusic) return;
  const MOODS = {
    //        chords (semitones from A2)            pad   filter  pulse bpm  tick  bell  vol
    calm:    { chords: [[0, 3, 7, 10], [-4, 0, 3, 7], [-2, 2, 5, 9], [-7, -3, 0, 5]], pad: 1, cut: 900, pulse: 0, bpm: 60, tick: 0, bell: 0.35, vol: 0.55 },
    study:   { chords: [[0, 4, 7, 11], [5, 9, 12, 16], [2, 5, 9, 12], [7, 11, 14, 17]], pad: 0.8, cut: 1300, pulse: 0, bpm: 60, tick: 0, bell: 0.5, vol: 0.45 },
    tense:   { chords: [[0, 3, 6, 10], [1, 4, 7, 10], [0, 3, 6, 9], [-1, 3, 6, 10]], pad: 0.9, cut: 650, pulse: 0.7, bpm: 76, tick: 0.35, bell: 0, vol: 0.6 },
    danger:  { chords: [[0, 1, 6, 10], [1, 2, 7, 11], [0, 1, 6, 9], [-1, 0, 6, 10]], pad: 1, cut: 520, pulse: 1, bpm: 104, tick: 0.55, bell: 0, vol: 0.65 },
    triumph: { chords: [[0, 4, 7, 12], [5, 9, 12, 17], [7, 11, 14, 19], [0, 4, 7, 16]], pad: 1, cut: 2200, pulse: 0.4, bpm: 92, tick: 0, bell: 0.9, vol: 0.7 },
    sad:     { chords: [[0, 3, 7, 12], [-4, 0, 3, 8], [-7, -3, 0, 5], [-5, -2, 2, 7]], pad: 0.8, cut: 700, pulse: 0, bpm: 50, tick: 0, bell: 0.25, vol: 0.45 },
    off:     { chords: [[0]], pad: 0, cut: 400, pulse: 0, bpm: 60, tick: 0, bell: 0, vol: 0 },
  };
  const BASE = 110; // A2
  const hz = (semi) => BASE * 2 ** (semi / 12);
  const enabled = () => localStorage.getItem('tayf_sound') !== 'off' && localStorage.getItem('tayf_music') !== 'off';

  let A = null, out = null, padBus = null, filt = null, mood = 'off', M = MOODS.off, chordIx = 0, beat = 0, timer = null, voices = [];

  function boot() {
    if (A) return;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    A = new AC();
    const comp = A.createDynamicsCompressor(); comp.threshold.value = -20; comp.ratio.value = 4; comp.connect(A.destination);
    out = A.createGain(); out.gain.value = 0; out.connect(comp);
    // a soft room: two short feedback delays
    const wet = A.createGain(); wet.gain.value = 0.28; wet.connect(out);
    [0.23, 0.37].forEach((t) => { const d = A.createDelay(1); d.delayTime.value = t; const fb = A.createGain(); fb.gain.value = 0.35;
      d.connect(fb); fb.connect(d); d.connect(wet); out.__send = (out.__send || []).concat(d); });
    filt = A.createBiquadFilter(); filt.type = 'lowpass'; filt.frequency.value = 800; filt.Q.value = 0.7;
    padBus = A.createGain(); padBus.gain.value = 0; padBus.connect(filt); filt.connect(out);
    out.__send.forEach((d) => filt.connect(d));
    tick();
  }
  const send = (node) => { node.connect(out); out.__send.forEach((d) => node.connect(d)); };

  function chord() { // glide the pad to the next chord: four detuned saw pairs
    const now = A.currentTime, notes = M.chords[chordIx % M.chords.length];
    voices.forEach((v) => { v.g.gain.setTargetAtTime(0, now, 0.9); v.o.forEach((o) => o.stop(now + 5)); });
    voices = notes.map((n) => {
      const g = A.createGain(); g.gain.value = 0; g.connect(padBus);
      const o = [-7, 7].map((det) => { const x = A.createOscillator(); x.type = 'sawtooth'; x.frequency.value = hz(n + 12); x.detune.value = det; x.connect(g); x.start(); return x; });
      g.gain.setTargetAtTime(0.06 / notes.length * 4 * M.pad, now, 0.8);
      return { g, o };
    });
    chordIx += 1;
  }
  function kick(t, strength) {
    const o = A.createOscillator(), g = A.createGain(); o.type = 'sine';
    o.frequency.setValueAtTime(120, t); o.frequency.exponentialRampToValueAtTime(42, t + 0.18);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.5 * strength, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.35);
    o.connect(g); g.connect(out); o.start(t); o.stop(t + 0.4);
  }
  function hat(t, strength) {
    const len = 0.05, b = A.createBuffer(1, A.sampleRate * len, A.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i += 1) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length);
    const s = A.createBufferSource(); s.buffer = b; const f = A.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 7000;
    const g = A.createGain(); g.gain.value = 0.12 * strength; s.connect(f); f.connect(g); g.connect(out); s.start(t);
  }
  function bell(t, semi, strength) {
    [1, 2.76, 5.4].forEach((m, i) => {
      const o = A.createOscillator(), g = A.createGain(); o.type = 'sine'; o.frequency.value = hz(semi + 36) * m;
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.06 * strength / (i + 1), t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + 2.2 / (i + 1));
      o.connect(g); send(g); o.start(t); o.stop(t + 2.4);
    });
  }

  function tick() { // the sequencer: one call per beat
    clearTimeout(timer);
    const spb = 60 / M.bpm;
    if (A && A.state === 'running' && M.vol > 0) {
      const t = A.currentTime + 0.05;
      if (beat % 8 === 0) chord();
      if (M.pulse && beat % 2 === 0) { kick(t, M.pulse); kick(t + spb * 0.28, M.pulse * 0.6); }   // a heartbeat: lub-dub
      if (M.tick) hat(t + spb / 2, M.tick);
      if (M.bell && beat % 4 === 2 && Math.random() < M.bell) {
        const notes = M.chords[(chordIx - 1 + M.chords.length) % M.chords.length];
        bell(t, notes[Math.floor(Math.random() * notes.length)], M.bell);
      }
      beat += 1;
    }
    timer = setTimeout(tick, spb * 1000);
  }

  function apply() {
    if (!A) return;
    const now = A.currentTime, on = enabled();
    out.gain.setTargetAtTime(on ? M.vol * 0.22 : 0, now, 0.8);
    padBus.gain.setTargetAtTime(on ? 1 : 0, now, 0.6);
    filt.frequency.setTargetAtTime(M.cut, now, 1.2);
    btn();
  }

  function set(next) {
    if (!MOODS[next] || next === mood) return;
    mood = next; M = MOODS[next]; beat = 0; chordIx = 0;
    if (A) { apply(); if (next === 'triumph' && A.state === 'running' && enabled()) bell(A.currentTime + 0.1, 12, 1); }
  }

  // the 🎵 button: bottom-right of the page, mutes only the music
  let b = null;
  function btn() {
    if (!b) {
      b = document.createElement('button');
      b.id = 'tayf-music-btn'; b.title = 'الموسيقى';
      b.style.cssText = 'position:fixed;right:8px;top:50%;z-index:1000000;width:36px;height:36px;border-radius:50%;cursor:pointer;'
        + 'border:1px solid rgba(242,196,109,.45);background:rgba(10,16,28,.85);color:#f2c46d;font-size:18px;backdrop-filter:blur(6px);';
      b.onclick = (e) => { e.stopPropagation(); localStorage.setItem('tayf_music', localStorage.getItem('tayf_music') === 'off' ? 'on' : 'off'); boot(); A && A.resume(); apply(); };
      document.body.appendChild(b);
    }
    const on = enabled();
    b.textContent = on ? '🎵' : '🔇';
    b.style.opacity = on ? '1' : '.55';
    b.style.display = mood === 'off' ? 'none' : 'block';
  }

  const wake = () => { boot(); if (A && A.state !== 'running') A.resume().then(apply); else apply(); };
  ['pointerdown', 'keydown'].forEach((ev) => document.addEventListener(ev, wake, { capture: true }));
  window.addEventListener('storage', (e) => { if (e.key === 'tayf_sound' || e.key === 'tayf_music') apply(); });
  setInterval(() => { if (A) apply(); else btn(); }, 1500); // catches the title menu's SOUND switch (same tab: no storage event)

  window.__tayfMusic = { set, get mood() { return mood; }, get running() { return !!A && A.state === 'running'; }, moods: Object.keys(MOODS) };
})();
