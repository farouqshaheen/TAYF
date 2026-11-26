import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import './style.css';
import { createCutscenePlayer } from './cutscene.js';

/* =====================================================================
 * TAYF · Dr. Mohammad Rasmi — interactive 3D mentor (v2)
 *
 * Runs two ways:
 *  1. Streamlit live component: receives {text, audio, gesture, serial}
 *     through postMessage and reacts WITHOUT reloading the model.
 *  2. Stand-alone page: reads ?text=&audio=&mode= from the URL.
 *
 * Animation stack, rebuilt every frame:
 *   bind pose → idle clip (spine/legs/head only) → natural arm rest pose
 *   → breathing & weight shift → gaze → one-shot gesture → speech gesture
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
const waveButton = $('#wave-button');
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
function revealWords(progress) {
  const count = Math.min(wordSpans.length, Math.floor(progress * wordSpans.length * 1.04) + 1);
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
}

function resetSpeechState() {
  speechActive = false;
  syntheticSpeech = false;
  speechBubble.classList.remove('is-speaking');
  speakLabel.textContent = 'استمع';
  speakIcon.textContent = '▶';
  status.textContent = idleStatus;
  progressBar.style.width = '0%';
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

function playDialogue({ fromUser = false } = {}) {
  if (!audioSrc) { if (fromUser) speakWithBrowserVoice(); return Promise.resolve(); }
  ensureAnalyser();
  audioContext?.resume?.();
  audioPlayer.currentTime = 0;
  audioPlayer.onended = resetSpeechState;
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

/* ---------------- skeleton helpers ---------------- */
let mixer = null;
let characterRoot = null;
const bones = {};
const restPose = new Map();
const BONE_NAMES = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head',
  'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand',
  'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand',
  'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg'];
const ARM_BONES = ['RightShoulder', 'RightArm', 'RightForeArm', 'RightHand', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand'];

const AXIS = {
  up: new THREE.Vector3(0, 1, 0),
  fwd: new THREE.Vector3(0, 0, 1),    // character faces +Z
  // pitch axis: a NEGATIVE angle about it tips a limb/head forward (verified on the rig)
  right: new THREE.Vector3(1, 0, 0),
};
const _qDelta = new THREE.Quaternion();
const _qParent = new THREE.Quaternion();
const _qParentInv = new THREE.Quaternion();
/** Rotate a bone about a WORLD axis around its own joint (degrees). */
function rot(bone, axis, degrees) {
  if (!bone || Math.abs(degrees) < 1e-3) return;
  bone.parent.updateWorldMatrix(true, false);
  bone.parent.getWorldQuaternion(_qParent);
  _qParentInv.copy(_qParent).invert();
  _qDelta.setFromAxisAngle(axis, deg(degrees));
  bone.quaternion.premultiply(_qParentInv.multiply(_qDelta).multiply(_qParent));
}
/** Mirror helper: positive "out" lifts an arm sideways for either side. */
function side(name) { return name.startsWith('Right') ? 1 : -1; }

/* ---------------- tunable pose parameters (degrees) ---------------- */
const P = {
  // natural rest: from the T-pose bind, lower the arms and relax them
  armDown: 80, armForward: 10, elbowBend: 14, handTwist: -45, shoulderDrop: 4,
  headScale: 0.93, handScale: 0.86,
};

/* ---------------- gestures ---------------- */
// one-shot gestures: name → duration (s)
const ONE_SHOT = { wave: 2.8, think: 3.6, shake: 2.2, celebrate: 2.8, present: 3.4, nod: 1.3 };
const gestureStart = {};
let explainLevel = 0;
let gazeOverride = null; // null = normal, 'camera' = into the lens, Vector2 = a direction in the scene
let gazeSpeed = 3;
let claspLevel = 1;
let forcedExplain = false;

function triggerGesture(name) {
  if (reducedMotion || !ONE_SHOT[name]) return;
  gestureStart[name] = clock.elapsedTime;
}
let heldGesture = null; // debug: freeze a gesture at a given phase for inspection
function envelope(name, time) {
  if (heldGesture && heldGesture.name === name) gestureStart[name] = time - heldGesture.at;
  const start = gestureStart[name];
  if (start === undefined || start === null) return 0;
  const t = time - start;
  const length = ONE_SHOT[name];
  if (t > length) { gestureStart[name] = null; return 0; }
  return easeInOut(Math.max(0, Math.min(1, t / 0.5, (length - t) / 0.6)));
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
  const head = bones.Head;
  if (!head) return new THREE.Vector2();
  const dir = camera.position.clone().sub(head.getWorldPosition(new THREE.Vector3()));
  return new THREE.Vector2(
    THREE.MathUtils.clamp(-Math.atan2(dir.x, dir.z) / 0.9, -1, 1),
    THREE.MathUtils.clamp(Math.atan2(dir.y, Math.hypot(dir.x, dir.z)) / 0.5, -1, 1),
  );
}

let poseOverride = null; // debug hook

function applyRestPose() {
  for (const name of ['Right', 'Left']) {
    const s = side(name);
    rot(bones[`${name}Shoulder`], AXIS.fwd, s * P.shoulderDrop);
    rot(bones[`${name}Arm`], AXIS.fwd, s * P.armDown);
    rot(bones[`${name}Arm`], AXIS.right, -P.armForward);
    rot(bones[`${name}ForeArm`], AXIS.right, -P.elbowBend);
    rot(bones[`${name}Hand`], AXIS.up, -s * P.handTwist);
  }
}

function applyBodyLanguage(time, delta) {
  // speech energy + UI meter
  const raw = readSpeechEnergy(time);
  speechEnergy += (raw - speechEnergy) * Math.min(1, delta * 14);
  if (speechActive) {
    meterBars.forEach((bar, i) => { bar.style.height = `${4 + speechEnergy * 13 * (0.55 + 0.45 * Math.sin(time * 19 + i * 1.7))}px`; });
    if (audioSrc && audioPlayer.duration) revealWords(audioPlayer.currentTime / audioPlayer.duration);
  }
  if (!characterRoot) return;
  applyRestPose();
  if (reducedMotion) return;

  const e = speechEnergy;
  const W = Object.fromEntries(Object.keys(ONE_SHOT).map((k) => [k, envelope(k, time)]));
  const busy = Math.max(W.wave, W.think, W.celebrate, W.present, W.shake * 0.6);
  const explainGoal = (speechActive || forcedExplain) ? 1 - busy : 0;
  explainLevel += (explainGoal - explainLevel) * Math.min(1, delta * 3);
  const explain = easeInOut(THREE.MathUtils.clamp(explainLevel, 0, 1));

  // 0) professor stance: hands loosely clasped in front at belt level.
  //    Fades out whenever a gesture needs the arms, so motions start from a natural hang.
  const claspGoal = 1 - Math.min(1, Math.max(busy, explain * 1.2, W.shake));
  claspLevel += (claspGoal - claspLevel) * Math.min(1, delta * 4);
  const clasp = easeInOut(THREE.MathUtils.clamp(claspLevel, 0, 1));
  if (clasp > 0.001) {
    for (const name of ['Right', 'Left']) {
      const s = side(name);
      rot(bones[`${name}Arm`], AXIS.right, -14 * clasp);
      rot(bones[`${name}Arm`], AXIS.fwd, s * 6 * clasp);
      rot(bones[`${name}ForeArm`], AXIS.right, -58 * clasp);
      rot(bones[`${name}ForeArm`], AXIS.up, s * 34 * clasp);
      rot(bones[`${name}Hand`], AXIS.fwd, -s * 10 * clasp);
    }
  }

  // 1) breathing & weight shift
  const breath = Math.sin(time * 1.3);
  rot(bones.Spine2, AXIS.right, -1.0 * breath);
  rot(bones.Spine, AXIS.fwd, 0.7 * Math.sin(time * 0.42));
  rot(bones.Hips, AXIS.fwd, -0.6 * Math.sin(time * 0.42));
  rot(bones.RightArm, AXIS.fwd, 1.2 * breath);
  rot(bones.LeftArm, AXIS.fwd, -1.2 * breath);
  rot(bones.RightForeArm, AXIS.right, -1.5 * Math.sin(time * 0.9));
  rot(bones.LeftForeArm, AXIS.right, -1.5 * Math.sin(time * 0.9 + 1.3));

  // 2) gaze
  const pointerActive = time - lastPointerTime < 3.5;
  const glance = new THREE.Vector2(0.18 * Math.sin(time * 0.37) * Math.sin(time * 0.11), 0.06 * Math.sin(time * 0.53));
  let goal = pointerActive ? gazeTarget.clone().multiplyScalar(0.85) : cameraGaze().add(glance);
  if (gazeOverride === 'camera') goal = cameraGaze();
  else if (gazeOverride) goal = gazeOverride.clone();
  if (W.think > 0) goal.lerp(new THREE.Vector2(0.35, 0.45), W.think); // look up-aside while thinking
  gaze.lerp(goal, Math.min(1, delta * (gazeOverride ? gazeSpeed : pointerActive ? 5 : 2.2)));
  const yaw = gaze.x * 30;
  const pitch = gaze.y * 12;
  rot(bones.Neck, AXIS.up, yaw * 0.4);
  rot(bones.Head, AXIS.up, yaw * 0.6);
  rot(bones.Neck, AXIS.right, -pitch * 0.4);
  rot(bones.Head, AXIS.right, -pitch * 0.6);
  rot(bones.Spine2, AXIS.up, yaw * 0.12);

  // 3) talking head
  if (e > 0.01) {
    rot(bones.Head, AXIS.right, 4 * e * Math.sin(time * 8.5) - 1.5 * e);
    rot(bones.Head, AXIS.fwd, 2 * Math.sin(time * 1.7) * Math.min(1, e * 2));
  }

  // 4) explaining (right hand forward, palm up, beats on syllables)
  if (explain > 0.001) {
    const beat = e * Math.sin(time * 7.2);
    rot(bones.RightArm, AXIS.right, -(28 + 4 * beat) * explain);
    rot(bones.RightArm, AXIS.fwd, -6 * explain);
    rot(bones.RightForeArm, AXIS.right, -(62 + 8 * beat) * explain);
    rot(bones.RightHand, AXIS.fwd, -50 * explain);
    const support = explain * (0.45 + 0.4 * Math.sin(time * 0.6));
    rot(bones.LeftArm, AXIS.right, -14 * support);
    rot(bones.LeftForeArm, AXIS.right, -48 * support);
    rot(bones.LeftHand, AXIS.fwd, 35 * support);
  }

  // 5) one-shot gestures
  if (W.wave > 0) {
    const t = time - gestureStart.wave;
    const swing = Math.sin(t * 10) * Math.min(1, t * 1.6);
    rot(bones.RightArm, AXIS.fwd, -115 * W.wave);
    rot(bones.RightArm, AXIS.right, -12 * W.wave);
    rot(bones.RightForeArm, AXIS.fwd, -(75 - 18 * swing) * W.wave);
    rot(bones.RightHand, AXIS.up, 10 * W.wave);
    rot(bones.Head, AXIS.fwd, -4 * W.wave);
  }
  if (W.think > 0) {
    // right hand to the chin, left forearm folded under it (tuned on the rig)
    rot(bones.RightArm, AXIS.right, -32 * W.think);
    rot(bones.RightArm, AXIS.fwd, 18 * W.think);
    rot(bones.RightForeArm, AXIS.right, -116 * W.think);
    rot(bones.RightHand, AXIS.right, 15 * W.think);
    rot(bones.LeftArm, AXIS.right, -20 * W.think);
    rot(bones.LeftArm, AXIS.fwd, -30 * W.think);
    rot(bones.LeftForeArm, AXIS.right, -80 * W.think);
    rot(bones.Head, AXIS.fwd, 4 * W.think);
  }
  if (W.shake > 0) {
    const t = time - gestureStart.shake;
    rot(bones.Head, AXIS.up, 16 * W.shake * Math.sin(t * 9));
    rot(bones.Head, AXIS.right, 6 * W.shake);
    for (const name of ['Right', 'Left']) {
      const s = side(name);
      rot(bones[`${name}Arm`], AXIS.fwd, -s * 12 * W.shake);
      rot(bones[`${name}Arm`], AXIS.right, -12 * W.shake);
      rot(bones[`${name}ForeArm`], AXIS.right, -45 * W.shake);
      rot(bones[`${name}Hand`], AXIS.fwd, -s * 55 * W.shake);
    }
  }
  if (W.celebrate > 0) {
    // fist pump: right forearm vertical, pumping on the beat
    const t = time - gestureStart.celebrate;
    const pump = Math.max(0, Math.sin(t * 7)) * Math.min(1, t * 1.2);
    rot(bones.RightArm, AXIS.fwd, -(100 + 12 * pump) * W.celebrate);
    rot(bones.RightArm, AXIS.right, -25 * W.celebrate);
    rot(bones.RightForeArm, AXIS.fwd, -(80 + 12 * pump) * W.celebrate);
    rot(bones.LeftArm, AXIS.right, -18 * W.celebrate);
    rot(bones.LeftForeArm, AXIS.right, -60 * W.celebrate);
    rot(bones.Spine2, AXIS.right, (3 + 2 * pump) * W.celebrate);
    rot(bones.Head, AXIS.right, -6 * W.celebrate);
  }
  if (W.present > 0) {
    for (const name of ['Right', 'Left']) {
      const s = side(name);
      rot(bones[`${name}Arm`], AXIS.right, -26 * W.present);
      rot(bones[`${name}Arm`], AXIS.fwd, -s * 18 * W.present);
      rot(bones[`${name}ForeArm`], AXIS.right, -48 * W.present);
      rot(bones[`${name}Hand`], AXIS.fwd, -s * 60 * W.present);
    }
    rot(bones.Head, AXIS.right, 3 * W.present);
  }
  if (W.nod > 0) rot(bones.Head, AXIS.right, 9 * W.nod * Math.sin((time - gestureStart.nod) * 9));

  poseOverride?.(rot, bones, AXIS, time);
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
renderer.domElement.setAttribute('aria-label', 'مجسم الدكتور. انقر عليه ليحيّيك، واسحب للتدوير، واستخدم أزرار الزوايا للتقريب.');
renderer.domElement.addEventListener('pointerdown', (e) => { if (e.button === 0) pointerDown = { x: e.clientX, y: e.clientY }; });
renderer.domElement.addEventListener('pointercancel', () => { pointerDown = null; });
renderer.domElement.addEventListener('pointerup', (event) => {
  if (!pointerDown || !characterRoot) return;
  const moved = Math.hypot(event.clientX - pointerDown.x, event.clientY - pointerDown.y);
  pointerDown = null;
  if (moved > 6) return;
  const b = renderer.domElement.getBoundingClientRect();
  pointer.set(((event.clientX - b.left) / b.width) * 2 - 1, -((event.clientY - b.top) / b.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObject(characterRoot, true)[0];
  if (!hit) return;
  triggerGesture(hit.point.y > 1.5 ? 'nod' : 'wave');
  status.textContent = hit.point.y > 1.5 ? 'أهلاً يا محقق!' : 'مرحباً بالمحقق 👋';
  window.setTimeout(() => { if (!speechActive) status.textContent = idleStatus; }, 2400);
});
renderer.domElement.addEventListener('dblclick', () => goToView(activeView === 'face' ? 'full' : 'face'));
renderer.domElement.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); triggerGesture('wave'); }
});
waveButton?.addEventListener('click', () => triggerGesture('wave'));

/* ---------------- load ---------------- */
let modelReady = false;
let pendingEvent = null;
const loader = new GLTFLoader();
loader.load(
  new URL(`./assets/doctor_mohammad_suit.glb?v=${__MODEL_VERSION__}`, document.baseURI).href,
  (gltf) => {
    const character = gltf.scene;
    character.rotation.y = -Math.PI / 2; // asset faces +X
    character.traverse((node) => {
      if (!node.isMesh) return;
      node.castShadow = true;
      node.receiveShadow = true;
      node.frustumCulled = false;
      if (node.material) {
        node.material.envMapIntensity = 0.9;
        if (node.material.map) node.material.map.anisotropy = renderer.capabilities.getMaxAnisotropy();
      }
    });
    scene.add(character);

    BONE_NAMES.forEach((name) => {
      bones[name] = character.getObjectByName(`mixamorig${name}`) ?? character.getObjectByName(`mixamorig:${name}`) ?? null;
      if (bones[name]) restPose.set(bones[name], bones[name].quaternion.clone());
    });
    // Friendlier proportions: the generated mesh has an oversized head and hands.
    bones.Head?.scale.setScalar(P.headScale);
    bones.RightHand?.scale.setScalar(P.handScale);
    bones.LeftHand?.scale.setScalar(P.handScale);

    const bounds = new THREE.Box3().setFromObject(character);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const scale = 1.85 / Math.max(size.y, 0.01);
    character.scale.setScalar(scale);
    character.position.set(-center.x * scale, -bounds.min.y * scale, -center.z * scale);

    const idleClip = gltf.animations.find((c) => c.name.toLowerCase() === 'idle') ?? gltf.animations[0];
    if (idleClip) {
      // Keep the idle sway of spine/legs/head but drop its stiff "arms-out" pose.
      const clip = idleClip.clone();
      clip.tracks = clip.tracks.filter((track) => !ARM_BONES.some((b) => track.name.includes(b)));
      mixer = new THREE.AnimationMixer(character);
      mixer.clipAction(clip).setLoop(THREE.LoopRepeat, Infinity).play();
    }
    characterRoot = character;
    idleStatus = 'انقر على الدكتور ليحيّيك · انقر مرتين للتقريب';
    status.textContent = idleStatus;
    loading.hidden = true;
    goToView('full', reducedMotion ? 0 : 2.0);
    modelReady = true;
    window.setTimeout(() => {
      if (pendingCutscene) { const data = pendingCutscene; pendingCutscene = null; lastCutsceneId = null; startCutscene(data); return; }
      if (pendingEvent) { runEvent(pendingEvent); pendingEvent = null; } else triggerGesture(currentGesture);
    }, reducedMotion ? 0 : 1300);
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
const chromeEls = ['#nameplate', '#camera-bar', '#status'].map((sel) => document.querySelector(sel));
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
  silence: () => stopSpeech(),
  setChrome: (visible) => {
    controls.enabled = visible; // a cutscene is a video: no dragging the camera mid-scene
    if (visible) gazeOverride = null;
    chromeEls.forEach((el) => { if (el) el.style.visibility = visible ? '' : 'hidden'; });
    ambient().forEach((obj) => { obj.visible = visible; });
    assistant.classList.toggle('cut-running', !visible);
  },
  speak: async (my, alive) => {
    assistant.classList.remove('cut-running'); // reveal the speech bubble for the doctor's line
    triggerGesture('think');
    if (!audioSrc) { await new Promise((r) => window.setTimeout(r, 5000)); return; }
    await playDialogue();
    if (!speechActive) { await new Promise((r) => window.setTimeout(r, 5500)); return; } // autoplay blocked: read it
    await waitForSpeechEnd(alive);
  },
});

function startCutscene(data) {
  if (!data || data.id === lastCutsceneId) return;
  lastCutsceneId = data.id;
  if (!modelReady) { pendingCutscene = data; return; }
  cutscenePlayer.play(data, (how) => {
    goToView('full', 1.2);
    toStreamlit('streamlit:setComponentValue', { value: { cutscene_done: data.id, how }, dataType: 'json' });
  });
}

/* ---------------- events (from Streamlit or URL) ---------------- */
function runEvent(evt) {
  stopSpeech();
  setDialogue(evt.text);
  setAudio(evt.audio);
  currentGesture = evt.gesture || 'explain';
  if (evt.cutscene) { startCutscene(evt.cutscene); return; } // the cutscene speaks the line at its end
  triggerGesture(currentGesture);
  if (evt.autoplay !== false && autoplayWanted) playDialogue();
  else if (evt.audio) speakButton.classList.add('attention');
}
function receiveEvent(evt) {
  if (evt.serial !== undefined && evt.serial === lastSerial) return;
  lastSerial = evt.serial;
  if (modelReady) runEvent(evt);
  else {
    setDialogue(evt.text); setAudio(evt.audio); currentGesture = evt.gesture || currentGesture;
    if (evt.cutscene) pendingCutscene = evt.cutscene; else pendingEvent = evt;
  }
}

// Streamlit component protocol (no npm lib needed).
const inStreamlit = window.parent !== window;
function toStreamlit(type, data = {}) { window.parent.postMessage({ isStreamlitMessage: true, type, ...data }, '*'); }
window.addEventListener('message', (message) => {
  if (message.data?.type !== 'streamlit:render') return;
  const args = message.data.args || {};
  if (args.height) { document.documentElement.style.height = `${args.height}px`; toStreamlit('streamlit:setFrameHeight', { height: args.height }); }
  autoplayWanted = args.autoplay !== false;
  const audio = /^assets\/audio\/[\w-]+\.mp3$/.test(args.audio || '') ? args.audio : '';
  if (!args.cutscene && cutscenePlayer.running) cutscenePlayer.stop(); // skipped from the Streamlit side
  if (args.cutscene && String(args.serial) === String(lastSerial) && args.cutscene.id !== lastCutsceneId) {
    startCutscene(args.cutscene); // "replay the scene": same line, new cutscene id
    return;
  }
  receiveEvent({ text: args.text, audio, gesture: args.gesture, serial: args.serial, autoplay: args.autoplay,
    cutscene: args.cutscene || null });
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

/* ---------------- loop ---------------- */
let needsCentering = true;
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
  restPose.forEach((rest, bone) => bone.quaternion.copy(rest));
  if (mixer && !reducedMotion) mixer.update(delta);
  if (needsCentering && characterRoot) {
    characterRoot.updateMatrixWorld(true);
    const head = bones.Head?.getWorldPosition(new THREE.Vector3());
    if (head) { characterRoot.position.x -= head.x; characterRoot.position.z -= head.z; }
    needsCentering = false;
  }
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
  P, bones, triggerGesture, goToView, receiveEvent,
  setExplain(on) { forcedExplain = Boolean(on); },
  playCutscene(data) { lastCutsceneId = null; startCutscene({ id: `dbg-${Date.now()}`, ...data }); },
  stopCutscene() { cutscenePlayer.stop(); },
  previewShot(data, which) { cutscenePlayer.preview(data, which); },
  closeShot() { cutscenePlayer.close(); },
  get cutsceneRunning() { return cutscenePlayer.running; },
  setPoseOverride(fn) { poseOverride = fn; },
  hold(name, at = 1.2) { heldGesture = name ? { name, at } : null; if (!name) Object.keys(gestureStart).forEach((k) => { gestureStart[k] = null; }); },
  get loaded() { return Boolean(characterRoot); },
  get running() { return Boolean(loopRunning); },
  get lastFrameAgo() { return performance.now() - lastFrameAt; },
  snapshot() { renderer.render(scene, camera); return renderer.domElement.toDataURL('image/png'); },
};
