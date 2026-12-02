import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import './style.css';
import { createCutscenePlayer } from './cutscene.js';
import { buildCharacter } from './doctor_rig.js';
import { profileFor } from './characters.js';
import { act, CLIPS, POSES } from './doctor_anim.js';
import { pose } from './doctor_pose.js';
import { mountPoseLab } from './pose_lab.js';

/* =====================================================================
 * TAYF · Dr. Mohammad Rasmi — interactive 3D mentor (v2)
 *
 * Runs two ways:
 *  1. Streamlit live component: receives {text, audio, gesture, serial}
 *     through postMessage and reacts WITHOUT reloading the model.
 *  2. Stand-alone page: reads ?text=&audio=&mode= from the URL.
 *
 * The body is a procedural, jointed figure (src/doctor_rig.js); only the
 * head comes from the scanned model. Every frame: breathing & weight shift
 * → gaze → speech gestures → one-shot gestures, with the arms placed by IK.
 * ===================================================================== */

const $ = (selector) => document.querySelector(selector);
const stage = $('#stage');
const loading = $('#loading');
const loadingText = $('#loading-text');
const status = $('#status');
const errorPanel = $('#error');
const speechBubble = $('#speech-bubble');
const speechText = $('#speech-text');
const speakButton = $('#speak-button');
const speakLabel = speakButton.querySelector('.btn-label');
const speakIcon = speakButton.querySelector('.btn-icon');
const progressBar = $('#speech-progress span');
const meterBars = [...document.querySelectorAll('#speaking-indicator i')];
const cameraButtons = [...document.querySelectorAll('#camera-bar [data-view]')];
const fullscreenButton = $('#fullscreen-button');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const deg = THREE.MathUtils.degToRad;

/* ---------------- clock (advanced by THREE.Timer each frame) ---------------- */
const timer = new THREE.Timer();
timer.connect(document);
const clock = { elapsedTime: 0 };

/* ---------------- dialogue state ---------------- */
let dialogue = speechText.textContent.trim();
let wordSpans = [];
let currentGesture = 'wave';
let lastSerial = null;
let autoplayWanted = false;

function setDialogue(text) {
  dialogue = (text || '').trim() || dialogue;
  speechText.textContent = '';
  const words = dialogue.split(/\s+/).filter(Boolean);
  wordSpans = words.map((word, index) => {
    const span = document.createElement('span');
    span.className = 'w on';
    span.textContent = word;
    speechText.append(span);
    if (index < words.length - 1) speechText.append(' ');
    return span;
  });
}
function showAllWords(on = true) {
  wordSpans.forEach((span) => { span.classList.toggle('on', on); span.classList.remove('now'); });
}
/* When each word is said, measured from the clip (tools/word_timings.py): the text appears WITH the voice. */
let timings = {};
fetch(new URL('./assets/audio/timings.json', document.baseURI).href)
  .then((r) => (r.ok ? r.json() : {})).then((t) => { timings = t || {}; }).catch(() => {});
const clipKey = (src) => (/([\w-]+)\.mp3(?:$|\?)/.exec(src || '') || [])[1] || '';
/** How many words have been said `seconds` into the clip (null: no timing for this clip). */
function wordsSaid(src, seconds, total) {
  const t = timings[clipKey(src)];
  if (!t || !t.w || t.w.length !== total) return null;
  let n = 0;
  while (n < t.w.length && t.w[n] <= seconds + 0.06) n += 1;
  return n;
}
window.__tayfWordsSaid = wordsSaid; // shared with the cutscene subtitles

function revealWords(progress, seconds = null) {
  const timed = seconds === null ? null : wordsSaid(audioSrc, seconds, wordSpans.length);
  const count = timed ?? Math.min(wordSpans.length, Math.floor(progress * wordSpans.length * 1.04) + 1);
  wordSpans.forEach((span, index) => {
    span.classList.toggle('on', index < count);
    span.classList.toggle('now', index === count - 1);
  });
  progressBar.style.width = `${Math.min(100, progress * 100)}%`;
}

/* ---------------- audio + amplitude analysis ---------------- */
const audioPlayer = new Audio();
audioPlayer.preload = 'auto';
let audioSrc = '';
let audioContext = null;
let analyser = null;
let analyserData = null;
let speechActive = false;
let speechEnergy = 0;
let syntheticSpeech = false;
let speechStart = 0;
let idleStatus = 'جارٍ تحميل المجسم…';

function setAudio(src) {
  audioSrc = src || '';
  if (audioSrc) {
    audioPlayer.src = audioSrc;
    audioPlayer.load();
  } else {
    audioPlayer.removeAttribute('src');
  }
}

function ensureAnalyser() {
  if (analyser || !audioSrc) return;
  try {
    audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const source = audioContext.createMediaElementSource(audioPlayer);
    analyser = audioContext.createAnalyser();
    analyser.fftSize = 512;
    analyserData = new Uint8Array(analyser.fftSize);
    source.connect(analyser);
    analyser.connect(audioContext.destination);
  } catch (error) {
    console.warn('Audio analyser unavailable; using synthetic speech energy.', error);
    analyser = null;
  }
}

function readSpeechEnergy(time) {
  if (!speechActive) return 0;
  if (analyser && !syntheticSpeech) {
    analyser.getByteTimeDomainData(analyserData);
    let sum = 0;
    for (let i = 0; i < analyserData.length; i += 1) {
      const v = (analyserData[i] - 128) / 128;
      sum += v * v;
    }
    return Math.min(1, Math.sqrt(sum / analyserData.length) * 4.2);
  }
  const t = time - speechStart;
  return Math.max(0, 0.55 + 0.45 * Math.sin(t * 28) * Math.sin(t * 7.3));
}

function setSpeakingState() {
  speechActive = true;
  speechStart = clock.elapsedTime;
  speechBubble.classList.add('is-speaking');
  speakButton.classList.remove('attention');
  speakLabel.textContent = 'إيقاف';
  speakIcon.textContent = '■';
  status.textContent = 'يتحدث د. محمد…';
  showAllWords(false);
  speechText.classList.add('live');
}

function resetSpeechState() {
  speechActive = false;
  syntheticSpeech = false;
  speechBubble.classList.remove('is-speaking');
  speakLabel.textContent = 'استمع';
  speakIcon.textContent = '▶';
  status.textContent = idleStatus;
  progressBar.style.width = '0%';
  speechText.classList.remove('live');
  showAllWords(true);
  meterBars.forEach((bar) => { bar.style.height = '4px'; });
}

function stopSpeech() {
  audioPlayer.pause();
  if (audioSrc) audioPlayer.currentTime = 0;
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  resetSpeechState();
}

function speakWithBrowserVoice() {
  if (!('speechSynthesis' in window)) { status.textContent = 'تعذّر تشغيل الصوت في هذا المتصفح'; return; }
  const voice = window.speechSynthesis.getVoices().find((v) => /^ar(?:-|$)/i.test(v.lang));
  const utterance = new SpeechSynthesisUtterance(dialogue);
  utterance.lang = voice?.lang || 'ar';
  if (voice) utterance.voice = voice;
  utterance.rate = 0.95;
  utterance.onstart = () => { syntheticSpeech = true; setSpeakingState(); };
  utterance.onboundary = (event) => revealWords(event.charIndex / Math.max(dialogue.length, 1));
  utterance.onend = resetSpeechState;
  utterance.onerror = resetSpeechState;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
}

/* A second line he says 3 s after the current one ends (e.g. after the last clue: "شو يا محقق…"). */
let followup = null;
let followupTimer = null;
function cancelFollowup() { followup = null; window.clearTimeout(followupTimer); followupTimer = null; }
function lineEnded() {
  resetSpeechState();
  if (!followup) return;
  const next = followup;
  followup = null;
  followupTimer = window.setTimeout(() => {
    followupTimer = null;
    setDialogue(next.text);
    setAudio(next.audio);
    currentGesture = next.gesture || 'explain';
    if (currentGesture !== 'explain') triggerGesture(currentGesture);
    playDialogue();
  }, 3000);
}

function playDialogue({ fromUser = false } = {}) {
  if (!audioSrc) { if (fromUser) speakWithBrowserVoice(); return Promise.resolve(); }
  ensureAnalyser();
  audioContext?.resume?.();
  audioPlayer.currentTime = 0;
  audioPlayer.onended = lineEnded;
  audioPlayer.onerror = () => { resetSpeechState(); if (fromUser) speakWithBrowserVoice(); };
  return audioPlayer.play().then(setSpeakingState).catch(() => {
    resetSpeechState();
    speakButton.classList.add('attention');
    status.textContent = 'اضغط «استمع» لسماع الدكتور';
  });
}

speakButton.addEventListener('click', () => {
  if (speechActive) { stopSpeech(); return; }
  playDialogue({ fromUser: true });
  if (currentGesture !== 'explain') triggerGesture(currentGesture);
});

/* ---------------- renderer / scene ---------------- */
const PALETTE = { gold: 0xf2c46d, teal: 0x3ddbc4, ink: 0x070b14, violet: 0x8b7cf6 };
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.1;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.setClearColor(0x000000, 0);
stage.prepend(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(PALETTE.ink, 7, 16);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.4;

scene.add(new THREE.HemisphereLight(0xdfe9ff, 0x101a2a, 0.85));
const keyLight = new THREE.DirectionalLight(0xfff0dc, 2.7);
keyLight.position.set(1.6, 3.4, 3.0);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
Object.assign(keyLight.shadow.camera, { near: 0.5, far: 12, left: -1.5, right: 1.5, top: 2.4, bottom: -0.4 });
keyLight.shadow.bias = -0.0004;
keyLight.shadow.normalBias = 0.02;
scene.add(keyLight);
const fillLight = new THREE.DirectionalLight(0xa9c8ff, 0.7);
fillLight.position.set(-2.6, 1.8, 2.2);
scene.add(fillLight);
const rimGold = new THREE.SpotLight(PALETTE.gold, 22, 9, 0.6, 0.6, 1.4);
rimGold.position.set(1.8, 2.6, -2.1);
rimGold.target.position.set(0, 1.2, 0);
scene.add(rimGold, rimGold.target);
const rimTeal = new THREE.SpotLight(PALETTE.teal, 20, 9, 0.6, 0.6, 1.4);
rimTeal.position.set(-1.8, 2.4, -2.0);
rimTeal.target.position.set(0, 1.2, 0);
scene.add(rimTeal, rimTeal.target);

/* ---------------- holographic floor ---------------- */
const floorGroup = new THREE.Group();
scene.add(floorGroup);
const shadowCatcher = new THREE.Mesh(new THREE.CircleGeometry(2.2, 64), new THREE.ShadowMaterial({ opacity: 0.45 }));
shadowCatcher.rotation.x = -Math.PI / 2;
shadowCatcher.receiveShadow = true;
floorGroup.add(shadowCatcher);

function glowRing(inner, outer, opacity, color) {
  const mesh = new THREE.Mesh(
    new THREE.RingGeometry(inner, outer, 128),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }),
  );
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = 0.004;
  floorGroup.add(mesh);
  return mesh;
}
const ringInner = glowRing(0.44, 0.455, 0.7, PALETTE.gold);
const ringOuter = glowRing(0.78, 0.786, 0.3, PALETTE.teal);
const ringFar = glowRing(1.25, 1.254, 0.14, PALETTE.violet);
const pulse = glowRing(0.98, 1.0, 0.45, PALETTE.teal);

const dial = new THREE.Group();
for (let i = 0; i < 60; i += 1) {
  const major = i % 5 === 0;
  const tick = new THREE.Mesh(
    new THREE.PlaneGeometry(major ? 0.05 : 0.02, 0.006),
    new THREE.MeshBasicMaterial({ color: major ? PALETTE.gold : PALETTE.teal, transparent: true, opacity: major ? 0.85 : 0.35, depthWrite: false, blending: THREE.AdditiveBlending }),
  );
  const angle = (i / 60) * Math.PI * 2;
  tick.position.set(Math.cos(angle) * 0.62, 0.005, Math.sin(angle) * 0.62);
  tick.rotation.x = -Math.PI / 2;
  tick.rotation.z = -angle;
  dial.add(tick);
}
floorGroup.add(dial);

const WAVE_POINTS = 220;
const waveGeometry = new THREE.BufferGeometry();
waveGeometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(WAVE_POINTS * 3), 3));
const waveLine = new THREE.LineLoop(waveGeometry, new THREE.LineBasicMaterial({ color: PALETTE.teal, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false }));
scene.add(waveLine);

const PARTICLES = 120;
const particlePositions = new Float32Array(PARTICLES * 3);
const particleSeeds = new Float32Array(PARTICLES);
for (let i = 0; i < PARTICLES; i += 1) {
  const r = 0.8 + Math.random() * 1.6;
  const a = Math.random() * Math.PI * 2;
  particlePositions.set([Math.cos(a) * r, Math.random() * 2.4, Math.sin(a) * r - 0.5], i * 3);
  particleSeeds[i] = Math.random() * 10;
}
const particleGeometry = new THREE.BufferGeometry();
particleGeometry.setAttribute('position', new THREE.BufferAttribute(particlePositions, 3));
const particles = new THREE.Points(particleGeometry, new THREE.PointsMaterial({ color: 0xffe2a8, size: 0.016, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending }));
scene.add(particles);

/* ---------------- camera ---------------- */
const camera = new THREE.PerspectiveCamera(28, 1, 0.05, 60);
const VIEWS = {
  full: { position: new THREE.Vector3(0, 1.0, 4.1), target: new THREE.Vector3(0, 0.98, 0) },
  half: { position: new THREE.Vector3(0.22, 1.42, 2.35), target: new THREE.Vector3(0, 1.33, 0) },
  face: { position: new THREE.Vector3(0.1, 1.6, 1.45), target: new THREE.Vector3(0, 1.58, 0) },
  // cinematic shots for cutscenes, framed for a 16:9 "video" — pulled back so the place reads clearly
  cut_wide: { position: new THREE.Vector3(0, 1.12, 5.8), target: new THREE.Vector3(0, 1.0, 0) },
  cut_medium: { position: new THREE.Vector3(0.45, 1.32, 4.1), target: new THREE.Vector3(0, 1.15, 0) },
  cut_talk: { position: new THREE.Vector3(0.3, 1.45, 3.15), target: new THREE.Vector3(0, 1.33, 0) },
  // film shots: each pair is the start/end of a slow camera move
  office_a: { position: new THREE.Vector3(1.55, 1.5, 3.6), target: new THREE.Vector3(0.05, 1.22, 0) },
  office_b: { position: new THREE.Vector3(0.75, 1.42, 3.05), target: new THREE.Vector3(0, 1.28, 0) },
  est_a: { position: new THREE.Vector3(-0.6, 1.75, 7.2), target: new THREE.Vector3(0, 1.05, 0) },
  est_b: { position: new THREE.Vector3(0.35, 1.25, 5.4), target: new THREE.Vector3(0, 1.0, 0) },
  inc_a: { position: new THREE.Vector3(0.25, 1.35, 4.4), target: new THREE.Vector3(0, 1.15, 0) },
  inc_b: { position: new THREE.Vector3(0.05, 1.42, 3.7), target: new THREE.Vector3(0, 1.22, 0) },
  talk_a: { position: new THREE.Vector3(1.05, 1.5, 3.45), target: new THREE.Vector3(0, 1.37, 0) },
  talk_b: { position: new THREE.Vector3(0.18, 1.45, 2.75), target: new THREE.Vector3(0, 1.38, 0) },
  // a conversation (the guest stands at x≈1, turned toward the doctor): two-shot, then a single on each
  two_a: { position: new THREE.Vector3(0.55, 1.32, 4.9), target: new THREE.Vector3(0.55, 1.15, 0.15) },
  two_b: { position: new THREE.Vector3(0.5, 1.38, 4.0), target: new THREE.Vector3(0.5, 1.22, 0.15) },
  g_single: { position: new THREE.Vector3(-0.2, 1.52, 2.05), target: new THREE.Vector3(1.0, 1.42, 0.35) },
  d_single: { position: new THREE.Vector3(0.95, 1.5, 2.15), target: new THREE.Vector3(0.05, 1.42, 0) },
  // more angles, so the films do not all share one camera: a low hero shot, a profile, a look from above
  low_a: { position: new THREE.Vector3(0.45, 0.6, 3.4), target: new THREE.Vector3(0, 1.36, 0) },
  low_b: { position: new THREE.Vector3(0.2, 0.75, 2.75), target: new THREE.Vector3(0, 1.42, 0) },
  side_a: { position: new THREE.Vector3(-2.4, 1.48, 2.3), target: new THREE.Vector3(0, 1.32, 0) },
  side_b: { position: new THREE.Vector3(-1.4, 1.44, 2.5), target: new THREE.Vector3(0, 1.34, 0) },
  high_a: { position: new THREE.Vector3(0.7, 2.7, 4.3), target: new THREE.Vector3(0, 1.1, 0) },
  high_b: { position: new THREE.Vector3(0.35, 2.15, 3.3), target: new THREE.Vector3(0, 1.22, 0) },
};
const easeSine = (t) => -(Math.cos(Math.PI * t) - 1) / 2; // gentle "dolly" ease for slow moves
camera.position.set(0.9, 2.2, 7.5);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.copy(VIEWS.full.target);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.enablePan = false;
controls.minDistance = 1.0;
controls.maxDistance = 6;
controls.minPolarAngle = 0.6;
controls.maxPolarAngle = 1.62;
controls.rotateSpeed = 0.7;
// The mouse wheel must scroll the page, not zoom the camera (zoom hijacked scrolling and broke cutscenes).
controls.enableZoom = false;

let cameraTransition = null;
let activeView = 'full';
const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
function goToView(name, duration = 1.2, ease = 'cubic') {
  const view = VIEWS[name];
  if (!view) return;
  activeView = name;
  cameraButtons.forEach((b) => b.classList.toggle('is-active', b.dataset.view === name));
  if (reducedMotion || duration <= 0) {
    camera.position.copy(view.position);
    controls.target.copy(view.target);
    cameraTransition = null;
    return;
  }
  cameraTransition = { from: { position: camera.position.clone(), target: controls.target.clone() }, to: view, start: clock.elapsedTime, duration, ease };
}
controls.addEventListener('start', () => { cameraTransition = null; });
cameraButtons.forEach((b) => b.addEventListener('click', () => goToView(b.dataset.view)));

function resize() {
  const width = Math.max(stage.clientWidth, 1);
  const height = Math.max(stage.clientHeight, 1);
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.fov = camera.aspect < 0.75 ? 34 : 28;
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);
resize();

/* ---------------- character ---------------- */
let characterRoot = null;
let rig = null;

/* ---------------- acting ----------------
 * Same model as the Oni kit: an idle clip underneath, talking hands while he speaks,
 * gesture clips on top (src/doctor_anim.js). The rig only receives the final pose. */
let actions = [];          // [{ clip, at }]
let talkLevel = 0;
let gazeOverride = null;   // null = normal, 'camera' = into the lens, Vector2 = a direction in the scene
let gazeSpeed = 3;
let forcedExplain = false;
let heldGesture = null;    // debug: freeze a clip at a given second for inspection
let labPose = null;        // pose lab: a hand-set pose overrides the performance

function triggerGesture(name) {
  if (reducedMotion || !CLIPS[name] || name === 'idle' || name === 'talk') return;
  // the same gesture again restarts it; a different one blends over whatever is playing
  actions = actions.filter((a) => a.clip !== name);
  actions.push({ clip: name, at: clock.elapsedTime });
}

const gazeTarget = new THREE.Vector2();
const gaze = new THREE.Vector2();
let lastPointerTime = -10;
window.addEventListener('pointermove', (event) => {
  const b = stage.getBoundingClientRect();
  gazeTarget.set(
    THREE.MathUtils.clamp(((event.clientX - b.left) / b.width) * 2 - 1, -1, 1),
    THREE.MathUtils.clamp(-(((event.clientY - b.top) / b.height) * 2 - 1), -1, 1),
  );
  lastPointerTime = clock.elapsedTime;
});
function cameraGaze() {
  const head = rig?.head;
  if (!head) return new THREE.Vector2();
  const dir = camera.position.clone().sub(head.getWorldPosition(new THREE.Vector3()));
  return new THREE.Vector2(
    THREE.MathUtils.clamp(Math.atan2(dir.x, dir.z) / 0.9, -1, 1),
    THREE.MathUtils.clamp(Math.atan2(dir.y, Math.hypot(dir.x, dir.z)) / 0.5, -1, 1),
  );
}

function applyBodyLanguage(time, delta) {
  // speech energy + UI meter
  const raw = readSpeechEnergy(time);
  speechEnergy += (raw - speechEnergy) * Math.min(1, delta * 14);
  if (speechActive) {
    meterBars.forEach((bar, i) => { bar.style.height = `${4 + speechEnergy * 13 * (0.55 + 0.45 * Math.sin(time * 19 + i * 1.7))}px`; });
    if (audioSrc && audioPlayer.duration) revealWords(audioPlayer.currentTime / audioPlayer.duration, audioPlayer.currentTime);
  }
  if (!rig) return;
  // talking hands follow the voice (or a forced "explain"), eased so they rise and settle softly
  const talkGoal = (speechActive || forcedExplain) && !reducedMotion ? 1 : 0;
  talkLevel += (talkGoal - talkLevel) * Math.min(1, delta * 2.2);
  if (heldGesture) actions = [{ clip: heldGesture.name, at: time - heldGesture.at }];
  actions = actions.filter((a) => time - a.at <= (CLIPS[a.clip]?.duration ?? 0) + 0.05);

  // gaze: the viewer's pointer, else the camera with small natural glances
  const pointerActive = time - lastPointerTime < 3.5;
  const glance = new THREE.Vector2(0.18 * Math.sin(time * 0.37) * Math.sin(time * 0.11), 0.06 * Math.sin(time * 0.53));
  let goal = pointerActive ? gazeTarget.clone().multiplyScalar(0.85) : cameraGaze().add(glance);
  if (gazeOverride === 'camera') goal = cameraGaze();
  else if (gazeOverride) goal = gazeOverride.clone();
  gaze.lerp(goal, Math.min(1, delta * (gazeOverride ? gazeSpeed : pointerActive ? 5 : 2.2)));

  const t = reducedMotion ? 0 : time;
  const performance = labPose || act(t, actions, { talk: easeInOut(THREE.MathUtils.clamp(talkLevel, 0, 1)), level: reducedMotion ? 0 : speechEnergy });
  rig.update({ pose: performance, gaze: labPose ? new THREE.Vector2() : gaze });
  if (guest) {
    // the guest: same rig and pose system, his own stance loop, hands that follow his own voice
    const talking = !guestAudio.paused && !guestAudio.ended;
    guest.talk += ((talking ? 1 : 0) - guest.talk) * Math.min(1, delta * 2.2);
    guest.actions = guest.actions.filter((a) => time - a.at <= (CLIPS[a.clip]?.duration ?? 0) + 0.05);
    const level = talking ? 0.45 + 0.35 * Math.abs(Math.sin(time * 7.3) * Math.sin(time * 3.1)) : 0;
    guest.rig.update({ pose: act(time + 7, guest.actions, { idle: CLIPS.guest_idle, talk: guest.talk, level }), gaze: guest.gaze });
  }
}

/* ---------------- environment animation ---------------- */
function animateEnvironment(time) {
  if (reducedMotion) return;
  dial.rotation.y = time * 0.12;
  ringInner.material.opacity = 0.5 + 0.2 * Math.sin(time * 2.2) + speechEnergy * 0.35;
  const p = (time * 0.33) % 1;
  pulse.scale.setScalar(0.35 + p * 1.6);
  pulse.material.opacity = 0.4 * (1 - p);
  ringOuter.rotation.z = time * 0.05;
  ringFar.material.opacity = 0.1 + 0.06 * Math.sin(time * 0.8);
  const pos = waveGeometry.attributes.position.array;
  const amp = 0.016 + speechEnergy * 0.07;
  for (let i = 0; i < WAVE_POINTS; i += 1) {
    const a = (i / WAVE_POINTS) * Math.PI * 2;
    pos[i * 3] = Math.cos(a + time * 0.12) * 1.0;
    pos[i * 3 + 1] = 0.5 + Math.sin(a * 9 + time * 2.4) * amp + Math.sin(a * 23 - time * 3.1) * amp * 0.35;
    pos[i * 3 + 2] = Math.sin(a + time * 0.12) * 1.0;
  }
  waveGeometry.attributes.position.needsUpdate = true;
  waveLine.material.opacity = 0.22 + speechEnergy * 0.5;
  const pp = particleGeometry.attributes.position.array;
  for (let i = 0; i < PARTICLES; i += 1) {
    pp[i * 3 + 1] += 0.0015 + 0.0008 * Math.sin(time + particleSeeds[i]);
    if (pp[i * 3 + 1] > 2.5) pp[i * 3 + 1] = 0;
  }
  particleGeometry.attributes.position.needsUpdate = true;
}

/* ---------------- interaction ---------------- */
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let pointerDown = null;
renderer.domElement.tabIndex = 0;
renderer.domElement.setAttribute('aria-label', 'مجسم الدكتور. اسحب للتدوير، واستخدم زر «عرض كامل» لتشوفه على الشاشة كاملة.');
/* ---------- full screen: see the doctor life-size, without the page around him ----------
 * Inside the game the viewer lives in an iframe served from the same origin, so the whole
 * frame goes full screen; on the stand-alone page the document does. Esc (or the button) exits. */
const fsTarget = () => { try { return window.frameElement || document.documentElement; } catch (e) { return document.documentElement; } };
const fsDoc = () => { try { return window.frameElement ? window.parent.document : document; } catch (e) { return document; } };
// "window mode": when the browser refuses real full screen, the view still fills the whole window
let windowMode = false;
const frameStyle = {};
function setWindowMode(on) {
  windowMode = on;
  try {
    const frame = window.frameElement;
    if (frame) {
      if (on) {
        for (const k of ['position', 'inset', 'width', 'height', 'zIndex', 'background']) frameStyle[k] = frame.style[k];
        Object.assign(frame.style, { position: 'fixed', inset: '0', width: '100vw', height: '100vh', zIndex: '2147483000', background: '#050a12' });
      } else Object.assign(frame.style, frameStyle);
    }
  } catch (e) { /* cross-origin parent: the frame stays as it is */ }
  syncFullscreen();
}
function isFullscreen() { return windowMode || Boolean(fsDoc().fullscreenElement || document.fullscreenElement); }
function syncFullscreen() {
  const on = isFullscreen();
  assistant.classList.toggle('is-fullscreen', on);
  fullscreenButton.querySelector('.fs-label').textContent = on ? 'رجوع' : 'عرض كامل';
  fullscreenButton.querySelector('.fs-icon').textContent = on ? '✕' : '⛶';
  fullscreenButton.setAttribute('aria-label', on ? 'اطلع من العرض الكامل' : 'اعرض الدكتور على الشاشة كاملة');
  window.setTimeout(() => { resize(); goToView(on ? 'half' : 'full', 1.0); }, 60);
}
async function toggleFullscreen() {
  if (windowMode) { setWindowMode(false); return; }
  if (fsDoc().fullscreenElement || document.fullscreenElement) {
    await (fsDoc().exitFullscreen?.() ?? document.exitFullscreen()).catch(() => {});
    return;
  }
  try {
    await fsTarget().requestFullscreen({ navigationUI: 'hide' });
  } catch (error) {
    setWindowMode(true); // real full screen not allowed here: fill the window instead
  }
}
window.addEventListener('keydown', (e) => { if (e.key === 'Escape' && windowMode) setWindowMode(false); });
try { if (window.frameElement) window.parent.addEventListener('keydown', (e) => { if (e.key === 'Escape' && windowMode) setWindowMode(false); }); } catch (e) { /* ignore */ }
fullscreenButton?.addEventListener('click', toggleFullscreen);
document.addEventListener('fullscreenchange', syncFullscreen);
try { if (window.frameElement) window.parent.document.addEventListener('fullscreenchange', syncFullscreen); } catch (e) { /* cross-origin */ }

/* ---------------- load ---------------- */
let modelReady = false;
let pendingEvent = null;
const loader = new GLTFLoader();

/* ---------------- cutscene guests: a second character, built and moved exactly like the doctor ---------------- */
const guestCache = new Map();
const guestAudio = new Audio();
guestAudio.preload = 'auto';
let guest = null; // { key, rig, actions, talk, gaze }
// the guest stands outside the doctor's key light: give them their own soft key from the camera side
const guestKey = new THREE.DirectionalLight(0xffe9d2, 0);
guestKey.position.set(-0.4, 2.6, 3.4);
scene.add(guestKey, guestKey.target);
function loadGuest(key) {
  if (!guestCache.has(key)) {
    const prof = profileFor(key);
    guestCache.set(key, prof.key !== key ? Promise.resolve(null) : new Promise((resolve) => {
      loader.load(new URL(`./assets/${prof.model}?v=${__MODEL_VERSION__}`, document.baseURI).href,
        (gltf) => resolve(buildCharacter(gltf, prof)), undefined, () => resolve(null));
    }));
  }
  return guestCache.get(key);
}
function guestLeave() {
  guestAudio.pause();
  if (guest) scene.remove(guest.rig.root);
  guest = null;
  guestKey.intensity = 0;
  if (characterRoot) characterRoot.rotation.y = 0;
}
/** Bring a guest in beside the doctor (false if they have no 3D model yet: the film shows their card). */
async function guestEnter(key) {
  guestLeave();
  const r = await loadGuest(key);
  if (!r) return false;
  r.root.position.set(1.0, 0, 0.38);
  r.root.rotation.y = -0.78;            // turned toward the doctor
  r.root.traverse((n) => { if (n.isMesh) n.visible = true; });
  scene.add(r.root);
  guestKey.target.position.set(1.0, 1.1, 0.38);
  guestKey.intensity = 1.9;
  guest = { key, rig: r, actions: [], talk: 0, gaze: new THREE.Vector2(0, 0) };
  if (characterRoot) characterRoot.rotation.y = 0.32;  // the doctor turns a little toward him
  return true;
}
/** One line of a conversation: who speaks, the clip, and an optional gesture. Resolves when it ends. */
function sayLine(who, audio, text, gesture, alive) {
  const seconds = Math.max(2.4, (text || '').split(/\s+/).length * 0.42);
  if (who === 'doctor') {
    setDialogue(text);
    setAudio(audio);
    if (gesture) triggerGesture(gesture);
    if (!audioSrc) return new Promise((r) => window.setTimeout(r, seconds * 1000));
    return playDialogue().then(() => (speechActive ? waitForSpeechEnd(alive) : new Promise((r) => window.setTimeout(r, seconds * 1000))));
  }
  if (guest && gesture && CLIPS[gesture]) guest.actions.push({ clip: gesture, at: clock.elapsedTime });
  if (!/^assets\/audio\/[\w-]+\.mp3$/.test(audio || '')) return new Promise((r) => window.setTimeout(r, seconds * 1000));
  guestAudio.src = audio;
  guestAudio.currentTime = 0;
  return new Promise((resolve) => {
    const done = () => { guestAudio.onended = null; resolve(); };
    guestAudio.onended = done;
    guestAudio.onerror = done;
    guestAudio.play().catch(() => window.setTimeout(done, seconds * 1000));
    const limit = window.setInterval(() => { if (!alive()) { guestAudio.pause(); window.clearInterval(limit); done(); } }, 200);
    guestAudio.addEventListener('ended', () => window.clearInterval(limit), { once: true });
  });
}
// ?character=rami shows a suspect, built and animated exactly like the doctor
const profile = profileFor(new URLSearchParams(window.location.search).get('character'));
// ?outfit=prison dresses a suspect in the striped convict's uniform (the jail scene's pictures)
const outfit = new URLSearchParams(window.location.search).get('outfit');
loader.load(
  new URL(`./assets/${profile.model}?v=${__MODEL_VERSION__}`, document.baseURI).href,
  (gltf) => {
    rig = buildCharacter(gltf, profile, { outfit });
    const character = rig.root;
    character.traverse((node) => {
      if (node.isMesh && node.material?.map) node.material.map.anisotropy = renderer.capabilities.getMaxAnisotropy();
    });
    scene.add(character);
    characterRoot = character;
    idleStatus = 'اسحب لتلف حوالين الدكتور · ⛶ للعرض الكامل';
    status.textContent = idleStatus;
    loading.hidden = true;
    goToView('full', reducedMotion ? 0 : 2.0);
    modelReady = true;
    window.setTimeout(() => {
      if (pendingCutscene) { const data = pendingCutscene; pendingCutscene = null; lastCutsceneId = null; startCutscene(data); return; }
      if (pendingEvent) { runEvent(pendingEvent); pendingEvent = null; } else triggerGesture(currentGesture);
    }, reducedMotion || pendingCutscene ? 0 : 1300); // a film waiting to start goes at once
  },
  (event) => {
    if (event.total > 0) loadingText.textContent = `جارٍ استدعاء المشرف… ${Math.round((event.loaded / event.total) * 100)}%`;
  },
  (error) => {
    console.error('Doctor model failed to load:', error);
    loading.hidden = true;
    errorPanel.hidden = false;
    idleStatus = 'لم يتم تحميل النموذج';
    status.textContent = idleStatus;
  },
);

/* ---------------- cutscenes ---------------- */
const assistant = document.querySelector('#assistant');
const chromeEls = ['#nameplate', '#camera-bar', '#status', '#fullscreen-button'].map((sel) => document.querySelector(sel));
const ambient = () => [ringInner, ringOuter, ringFar, pulse, dial, waveLine, particles];
let lastCutsceneId = null;
let pendingCutscene = null;

function waitForSpeechEnd(alive) {
  return new Promise((resolve) => {
    const started = performance.now();
    const limit = Number.isFinite(audioPlayer.duration) && audioPlayer.duration > 0 ? audioPlayer.duration * 1000 + 1500 : 24000;
    const tick = () => {
      if (!alive()) { resolve(); return; }
      const elapsed = performance.now() - started;
      if ((!speechActive && elapsed > 1200) || elapsed > limit) { resolve(); return; }
      window.setTimeout(tick, 200);
    };
    window.setTimeout(tick, 400);
  });
}

const cutscenePlayer = createCutscenePlayer(stage, {
  view: (name, duration) => goToView(name, duration),
  shot: (from, to, seconds) => { goToView(from, 0); goToView(to, seconds, 'sine'); },
  shake: (amount, seconds) => { shake.amount = amount; shake.until = clock.elapsedTime + seconds; },
  look: (target, speed = 3) => {
    gazeSpeed = speed;
    gazeOverride = target === 'camera' || target === null ? target : new THREE.Vector2(target[0], target[1]);
  },
  gesture: (name) => triggerGesture(name),
  explain: (on) => { forcedExplain = Boolean(on); },
  silence: () => { stopSpeech(); guestLeave(); },
  setChrome: (visible) => {
    controls.enabled = visible; // a cutscene is a video: no dragging the camera mid-scene
    if (visible) gazeOverride = null;
    chromeEls.forEach((el) => { if (el) el.style.visibility = visible ? '' : 'hidden'; });
    ambient().forEach((obj) => { obj.visible = visible; });
    assistant.classList.toggle('cut-running', !visible);
  },
  guestEnter,
  guestLeave,
  guestGesture: (name) => { if (guest && CLIPS[name]) guest.actions.push({ clip: name, at: clock.elapsedTime }); },
  say: (who, audio, text, gesture, alive) => sayLine(who, audio, text, gesture, alive),
  clipTime: (who) => {
    const a = who === 'doctor' ? audioPlayer : guestAudio;
    const src = who === 'doctor' ? audioSrc : a.getAttribute('src') || '';
    return { src, t: a.currentTime || 0, d: Number.isFinite(a.duration) ? a.duration : 0,
      playing: Boolean(src) && !a.paused && !a.ended, ended: a.ended };
  },
  speak: async (my, alive) => {
    // the film's own closing line: the conversation lines played before it replaced the player's clip,
    // so put his line back (otherwise he repeats the last thing he said in the conversation)
    if (filmLine) { setDialogue(filmLine.text); setAudio(filmLine.audio); }
    assistant.classList.remove('cut-running'); // reveal the speech bubble for the doctor's line
    triggerGesture('think');
    if (!audioSrc) { await new Promise((r) => window.setTimeout(r, 5000)); return; }
    await playDialogue();
    if (!speechActive) { await new Promise((r) => window.setTimeout(r, 5500)); return; } // autoplay blocked: read it
    await waitForSpeechEnd(alive);
  },
});

/* A film never shows the doctor standing about first: a black curtain covers the stage from the moment a
 * film is asked for until its first frame (while the 3D model loads). */
const curtain = document.createElement('div');
curtain.id = 'film-curtain';
curtain.innerHTML = '<span>🎬</span>';
curtain.hidden = true;
stage.append(curtain);
function filmWaiting(on) {
  curtain.hidden = !on;
  if (on) stage.classList.add('cutscene');
}

let filmLine = null; // the line the doctor says at the end of the film (the event's text + clip)
function startCutscene(data) {
  if (!data || data.id === lastCutsceneId) return;
  lastCutsceneId = data.id;
  filmLine = { text: dialogue, audio: audioSrc };
  filmWaiting(true);
  if (!modelReady) { pendingCutscene = data; return; }
  // lift the curtain as soon as the film's own opening (a title or card over the incident) covers the stage
  window.setTimeout(() => { curtain.classList.add('lift'); window.setTimeout(() => { filmWaiting(false); curtain.classList.remove('lift'); }, 450); }, 400);
  cutscenePlayer.play(data, (how) => {
    goToView('full', 1.2);
    toStreamlit('streamlit:setComponentValue', { value: { cutscene_done: data.id, how }, dataType: 'json' });
  });
}

/* ---------------- events (from Streamlit or URL) ----------------
 * A line is said ONCE. Streamlit may rebuild this frame (another layout, another screen) and send the same
 * line again: the serials already spoken are kept for the browser tab, so he does not repeat himself. */
const SAID = 'tayf-said';
function alreadySaid(serial) {
  try { return serial && JSON.parse(window.sessionStorage.getItem(SAID) || '[]').includes(String(serial)); } catch { return false; }
}
function markSaid(serial) {
  if (!serial || serial === 'url') return;
  try {
    const list = JSON.parse(window.sessionStorage.getItem(SAID) || '[]').filter((s) => s !== String(serial));
    list.push(String(serial));
    window.sessionStorage.setItem(SAID, JSON.stringify(list.slice(-300)));
  } catch { /* private mode: fine, the in-frame check still works */ }
}
function runEvent(evt) {
  stopSpeech();
  cancelFollowup();
  if (evt.followup && evt.followup.text) followup = evt.followup;
  setDialogue(evt.text);
  setAudio(evt.audio);
  currentGesture = evt.gesture || 'explain';
  if (evt.cutscene) { markSaid(evt.serial); startCutscene(evt.cutscene); return; } // the cutscene speaks the line at its end
  if (currentGesture !== 'explain') triggerGesture(currentGesture);
  if (alreadySaid(evt.serial)) { cancelFollowup(); return; } // heard already: show the words, stay quiet
  if (evt.autoplay !== false && autoplayWanted) { markSaid(evt.serial); playDialogue(); }
  else if (evt.audio) speakButton.classList.add('attention');
}
function receiveEvent(evt) {
  if (evt.serial !== undefined && evt.serial === lastSerial) return;
  lastSerial = evt.serial;
  if (modelReady) runEvent(evt);
  else {
    setDialogue(evt.text); setAudio(evt.audio); currentGesture = evt.gesture || currentGesture;
    if (evt.cutscene) { pendingCutscene = evt.cutscene; filmWaiting(true); } else pendingEvent = evt;
  }
}

// Streamlit component protocol (no npm lib needed).
const inStreamlit = window.parent !== window;
function toStreamlit(type, data = {}) { window.parent.postMessage({ isStreamlitMessage: true, type, ...data }, '*'); }
window.addEventListener('message', (message) => {
  if (message.data?.type !== 'streamlit:render') return;
  const args = message.data.args || {};
  document.body.classList.toggle('fill', Boolean(args.fill));
  if (args.fill) { document.documentElement.style.height = '100%'; toStreamlit('streamlit:setFrameHeight', { height: args.height }); }
  else if (args.height) { document.documentElement.style.height = `${args.height}px`; toStreamlit('streamlit:setFrameHeight', { height: args.height }); }
  autoplayWanted = args.autoplay !== false;
  const audio = /^assets\/audio\/[\w-]+\.mp3$/.test(args.audio || '') ? args.audio : '';
  if (!args.cutscene && cutscenePlayer.running) cutscenePlayer.stop(); // skipped from the Streamlit side
  if (args.cutscene && String(args.serial) === String(lastSerial) && args.cutscene.id !== lastCutsceneId) {
    setDialogue(args.text); setAudio(audio); // his own line again (the last film's conversation replaced it)
    startCutscene(args.cutscene); // "replay the scene": same line, new cutscene id
    return;
  }
  const fu = args.followup;
  const followupEvt = fu && fu.text ? { text: fu.text, gesture: fu.gesture,
    audio: /^assets\/audio\/[\w-]+\.mp3$/.test(fu.audio || '') ? fu.audio : '' } : null;
  receiveEvent({ text: args.text, audio, gesture: args.gesture, serial: args.serial, autoplay: args.autoplay,
    cutscene: args.cutscene || null, followup: followupEvt });
});
if (inStreamlit) toStreamlit('streamlit:componentReady', { apiVersion: 1 });

// Stand-alone / legacy URL mode.
const query = new URLSearchParams(window.location.search);
if (query.has('text') || query.has('mode')) {
  const legacyGesture = { welcome: 'wave', case_001: 'think', verdict: 'present' }[query.get('mode')] || 'wave';
  const audio = query.get('audio') || '';
  receiveEvent({ text: query.get('text') || dialogue, audio: /^(\/app\/static\/doctor_character\/)?assets\/audio\/[\w-]+\.(mp3|wav)$/.test(audio) ? audio : '', gesture: legacyGesture, serial: 'url' });
} else {
  setDialogue(dialogue);
}

/* ---------------- pose lab (?lab=1): a slider per joint + pose as code, like Oni's preview ---------------- */
if (new URLSearchParams(window.location.search).has('lab')) {
  mountPoseLab(document.body, {
    POSES, CLIPS,
    setPose: (p) => { labPose = p; },
    play: (name) => { labPose = null; triggerGesture(name); },
  });
}

/* ---------------- loop ---------------- */
const shake = { amount: 0, until: 0 };
let lastFrameAt = 0;
let healthyFrames = 0;
function renderFrame() {
  timer.update();
  const rawDelta = timer.getDelta();
  const delta = Number.isFinite(rawDelta) && rawDelta >= 0 ? Math.min(rawDelta, 0.05) : 1 / 60;
  lastFrameAt = performance.now();
  clock.elapsedTime += delta;
  const time = clock.elapsedTime;
  applyBodyLanguage(time, delta);
  animateEnvironment(time);
  if (cameraTransition) {
    const t = Math.min(1, (time - cameraTransition.start) / Math.max(cameraTransition.duration, 0.001));
    const k = cameraTransition.ease === 'sine' ? easeSine(t) : easeInOut(t);
    camera.position.lerpVectors(cameraTransition.from.position, cameraTransition.to.position, k);
    controls.target.lerpVectors(cameraTransition.from.target, cameraTransition.to.target, k);
    if (t >= 1) cameraTransition = null;
  }
  controls.update();
  if (!Number.isFinite(camera.position.x + camera.position.y + camera.position.z)) goToView(activeView, 0);
  let shakeOffset = null;
  if (shake.until > time) {
    const k = shake.amount * Math.min(1, (shake.until - time) / 0.6);
    shakeOffset = new THREE.Vector3(Math.sin(time * 37) * k, Math.sin(time * 29 + 1.3) * k * 0.7, 0);
    camera.position.add(shakeOffset);
  }
  renderer.render(scene, camera);
  if (shakeOffset) camera.position.sub(shakeOffset);
  if (++healthyFrames === 300) sessionStorage.removeItem('tayfDoctorRecover'); // ~5 s of good frames
}

/* Visibility: IntersectionObserver inside an iframe can report "hidden" forever in some
 * browsers (the frame starts at 0px and is resized later), which left the canvas blank.
 * Measure the host iframe directly instead, and only pause when it is truly off-screen. */
function stageOnScreen() {
  if (document.visibilityState !== 'visible') return false;
  try {
    const frame = window.frameElement;
    if (frame) {
      const r = frame.getBoundingClientRect();
      const viewport = window.parent.innerHeight || document.documentElement.clientHeight;
      return r.height > 0 && r.bottom > -200 && r.top < viewport + 200;
    }
  } catch (error) { /* cross-origin parent: assume visible */ }
  return true;
}
let loopRunning = null;
function syncAnimationLoop() {
  const run = stageOnScreen() && !contextLost;
  if (run === loopRunning) return;
  loopRunning = run;
  renderer.setAnimationLoop(run ? renderFrame : null);
}
document.addEventListener('visibilitychange', syncAnimationLoop);
window.addEventListener('pagehide', stopSpeech);

/* Watchdog: if frames stop while the doctor should be visible, re-arm the loop. */
window.setInterval(() => {
  syncAnimationLoop();
  if (loopRunning && performance.now() - lastFrameAt > 2500) {
    loopRunning = null;
    syncAnimationLoop();
  }
}, 1000);

/* WebGL context loss (GPU reset, or too many 3D tabs open): try to restore,
 * then reload this frame once or twice, then fall back to the still portrait. */
let contextLost = false;
const notice = document.createElement('div');
notice.id = 'gl-notice';
notice.hidden = true;
stage.append(notice);
const poster = document.createElement('img');
poster.id = 'poster';
poster.alt = 'الدكتور محمد رسمي';
poster.src = new URL(`./assets/doctor_poster.jpg?v=${__MODEL_VERSION__}`, document.baseURI).href;
poster.hidden = true;
stage.append(poster);

function showPoster(message) {
  poster.hidden = false;
  renderer.domElement.style.visibility = 'hidden';
  notice.hidden = false;
  notice.textContent = message;
  loading.hidden = true;
}
function recoverOrFallback() {
  const attempts = Number(sessionStorage.getItem('tayfDoctorRecover') || 0);
  if (attempts < 2) {
    sessionStorage.setItem('tayfDoctorRecover', String(attempts + 1));
    window.location.reload();
  } else {
    showPoster('العرض ثلاثي الأبعاد غير متاح على هذا الجهاز — أغلق التبويبات الزائدة أو فعّل تسريع الرسوميات في المتصفح.');
  }
}
renderer.domElement.addEventListener('webglcontextlost', (event) => {
  event.preventDefault();
  contextLost = true;
  loopRunning = null;
  renderer.setAnimationLoop(null);
  notice.hidden = false;
  notice.textContent = 'جارٍ إعادة تشغيل العرض ثلاثي الأبعاد…';
  window.setTimeout(() => { if (contextLost) recoverOrFallback(); }, 2500);
});
renderer.domElement.addEventListener('webglcontextrestored', () => {
  contextLost = false;
  notice.hidden = true;
  syncAnimationLoop();
});
window.addEventListener('scroll', syncAnimationLoop, { passive: true });
try { window.parent.addEventListener('scroll', syncAnimationLoop, { passive: true, capture: true }); } catch (error) { /* ignore */ }
syncAnimationLoop();

// Debug/tuning hook (used for automated checks and pose tuning).
window.__tayfDoctor = {
  get rig() { return rig; }, triggerGesture, goToView, receiveEvent,
  setExplain(on) { forcedExplain = Boolean(on); },
  playCutscene(data) { lastCutsceneId = null; startCutscene({ id: `dbg-${Date.now()}`, ...data }); },
  stopCutscene() { cutscenePlayer.stop(); },
  previewShot(data, which) { cutscenePlayer.preview(data, which); },
  closeShot() { cutscenePlayer.close(); },
  get cutsceneRunning() { return cutscenePlayer.running; },
  /** Step the animation by `seconds` without waiting for real frames (tests in background tabs). */
  advance(seconds, dt = 1 / 30) {
    for (let t = 0; t < seconds; t += dt) { clock.elapsedTime += dt; applyBodyLanguage(clock.elapsedTime, dt); }
    controls.update();
    renderer.render(scene, camera);
  },
  /** Debug: what is under a canvas pixel? Returns the hit in world and in the scan's mesh space. */
  pick(px, py) {
    const b = renderer.domElement.getBoundingClientRect();
    raycaster.setFromCamera(new THREE.Vector2((px / b.width) * 2 - 1, -(py / b.height) * 2 + 1), camera);
    const hit = raycaster.intersectObject(characterRoot, true)[0];
    if (!hit) return null;
    const local = hit.object.worldToLocal(hit.point.clone());
    return { world: hit.point.toArray(), local: local.toArray(), object: hit.object.name || hit.object.type };
  },
  get time() { return clock.elapsedTime; },
  setCamera(position, target) { cameraTransition = null; camera.position.set(...position); controls.target.set(...target); },
  hold(name, at = 1.2) { heldGesture = name ? { name, at } : null; if (!name) actions = []; },
  setPose(p) { labPose = p ? pose(p) : null; },
  get actions() { return actions; },
  get POSES() { return POSES; },
  get loaded() { return Boolean(characterRoot); },
  get running() { return Boolean(loopRunning); },
  get lastFrameAgo() { return performance.now() - lastFrameAt; },
  snapshot() { renderer.render(scene, camera); return renderer.domElement.toDataURL('image/png'); },
  /** A clean picture of the character for the game's case file and jail film: transparent background,
   *  no floor or holograms, the same lights and materials as the live viewer. kind: 'bust' | 'full'. */
  portrait({ kind = 'bust', width = 640, height = 800, poseName = 'rest', yaw = 0.18 } = {}) {
    const hidden = [floorGroup, ...ambient()].filter((o) => o && o.visible);
    hidden.forEach((o) => { o.visible = false; });
    const fog = scene.fog;
    scene.fog = null;
    labPose = pose(POSES[poseName] || POSES.rest);
    applyBodyLanguage(clock.elapsedTime, 0);
    characterRoot.updateMatrixWorld(true);
    const cam = new THREE.PerspectiveCamera(22, width / height, 0.05, 30);
    const fit = (span) => (span / 2) / Math.tan(THREE.MathUtils.degToRad(cam.fov / 2));
    let target;
    let dist;
    if (kind === 'full') {
      // the bind-pose box is wider than the posed figure (arms out), so frame by height only
      const box = new THREE.Box3().setFromObject(characterRoot);
      const head = rig.head.getWorldPosition(new THREE.Vector3());
      target = new THREE.Vector3(head.x, (box.min.y + box.max.y) / 2, head.z);
      dist = fit((box.max.y - box.min.y) * 1.06);
    } else {
      // the Head bone sits at the base of the skull: frame head and shoulders around a point just below the chin
      target = rig.head.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, 0.0, 0));
      dist = fit(0.78);
    }
    cam.position.set(target.x + Math.sin(yaw) * dist, target.y + 0.03, target.z + Math.cos(yaw) * dist);
    cam.lookAt(target);
    const ratio = renderer.getPixelRatio();
    renderer.setPixelRatio(1);
    renderer.setSize(width, height, false);
    renderer.render(scene, cam);
    const data = renderer.domElement.toDataURL('image/png');
    renderer.setPixelRatio(ratio);
    resize();
    scene.fog = fog;
    hidden.forEach((o) => { o.visible = true; });
    labPose = null;
    return data;
  },
};
