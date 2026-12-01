/* =====================================================================
 * Dr. Mohammad Rasmi — poses, clips and acting (same layout as oni-anim)
 *
 * Three levels, use whichever you need:
 *   POSES.wave_a                         a named pose
 *   sampleClip(CLIPS.wave, seconds, base)  a pose from a clip at a point in time
 *   act(seconds, actions, { talk, level }) a whole performance: idle loop underneath,
 *       talking hands while he speaks, your actions on top, breathing over everything
 *
 * Everything is a pure function of time: any frame can be computed in any order.
 * Clips may use the key 'base': "whatever he was doing", so a wave starts from
 * his clasped hands and returns to them instead of dropping to his sides first.
 * ===================================================================== */
import { pose, mixPose, addPose, mirrorPose } from './doctor_pose.js';

const P = (p) => p;

// ------------------------------------------------------------------ pose library
// Arm numbers are fitted ON THIS BODY: for every pose an anatomical target (where the elbow and
// wrist go, which way fingers and palm point, measured against his real belly / chin / glasses) is
// solved by an optimizer running the actual rig (scripts/fit-poses.mjs started this; the pose lab
// ?lab=1 is for touch-ups). Elbows stay by his sides, forearms do the talking.
const REST_R = { shoulderR: -1, frontR: -7, twistR: 13, elbowR: 26, turnR: -19, wristR: 18 };
const REST_L = { shoulderL: 4, frontL: -11, twistL: -22, elbowL: 26, turnL: 14, wristL: 14 };
export const POSES = {
  rest: P({ ...REST_R, ...REST_L, handR: 'relaxed', handL: 'relaxed' }),
  // his habit in the photos: the right hand holds the left in front, at the belt
  clasp: P({ shoulderR: 5, frontR: 18, twistR: -54, elbowR: 52, turnR: 6, wristR: 45, shoulderL: -8, frontL: 2, twistL: -90, elbowL: 16, turnL: 9, wristL: 31, handR: 'grip', curlL: 0.4, indexL: 0.34, thumbL: 0.55 }),
  // hands behind the back, a professor watching his lab
  behind: P({ shoulderR: 0, frontR: -24, twistR: -35, elbowR: 65, turnR: -56, wristR: -19, shoulderL: 4, frontL: -30, twistL: -90, elbowL: 33, turnL: -29, wristL: -24, handR: 'grip', curlL: 0.5, indexL: 0.45, thumbL: 0.4, bend: -2 }),
  glasses: P({ shoulderR: 8, frontR: 61, twistR: -27, elbowR: 116, turnR: 64, wristR: 9, handR: 'glasses', ...REST_L, headPitch: 4 }),
  watch: P({ ...REST_R, shoulderL: 5, frontL: 23, twistL: -55, elbowL: 84, turnL: -68, wristL: 1, curlL: 0.45, indexL: 0.4, thumbL: 0.35, headPitch: 17, headYaw: 10, bend: 2 }),
  // talking with the hands: the right hand offers an open palm, the left half-supports
  talk_a: P({ shoulderR: 5, frontR: 14, twistR: -16, elbowR: 87, turnR: 87, wristR: -3, handR: 'palm', shoulderL: 8, frontL: -9, twistL: -3, elbowL: 64, turnL: 80, wristL: 28, curlL: 0.38, indexL: 0.3, thumbL: 0.32, bend: 3, twist: -4, headTilt: -2 }),
  talk_beat: P({ shoulderR: 5, frontR: 14, twistR: -17, elbowR: 78, turnR: 87, wristR: 1, handR: 'palm', shoulderL: 8, frontL: -9, twistL: -3, elbowL: 64, turnL: 80, wristL: 28, curlL: 0.38, indexL: 0.3, thumbL: 0.32, bend: 3, twist: -4, headTilt: -2, headPitch: 3 }),
  wave_a: P({ shoulderR: 61, frontR: 12, twistR: 71, elbowR: 114, turnR: -17, wristR: -11, handR: 'open', ...REST_L, lean: 2, twist: -3, headTilt: -4 }),
  wave_b: P({ shoulderR: 60, frontR: 12, twistR: 69, elbowR: 119, turnR: -11, wristR: -12, handR: 'open', ...REST_L, lean: 2, twist: -3, headTilt: -4 }),
  think: P({ shoulderR: -13, frontR: 40, twistR: -45, elbowR: 116, turnR: 50, wristR: 14, handR: 'chin', shoulderL: 4, frontL: 22, twistL: -90, elbowL: 101, turnL: 100, wristL: 2, curlL: 0.45, indexL: 0.38, thumbL: 0.4, headPitch: -6, headTilt: 5, bend: 2 }),
  shrug: P({ shoulderR: 8, frontR: 1, twistR: 32, elbowR: 76, turnR: 100, wristR: 8, shoulderL: 6, frontL: -9, twistL: 31, elbowL: 79, turnL: 100, wristL: 14, handR: 'palm', handL: 'palm', shrugR: 14, shrugL: 14, headPitch: 5 }),
  fist_up: P({ shoulderR: 135, frontR: 14, twistR: 86, elbowR: 43, turnR: 18, wristR: -8, handR: 'fist', shoulderL: 9, frontL: 4, twistL: -29, elbowL: 104, turnL: -6, wristL: -12, handL: 'fist', bend: -4, headPitch: -6, twist: -4 }),
  fist_up_high: P({ shoulderR: 146, frontR: 20, twistR: 91, elbowR: 36, turnR: 13, wristR: -10, handR: 'fist', shoulderL: 9, frontL: 4, twistL: -29, elbowL: 104, turnL: -6, wristL: -12, handL: 'fist', bend: -6, headPitch: -8, twist: -4 }),
  present: P({ shoulderR: 13, frontR: 10, twistR: 35, elbowR: 78, turnR: 100, wristR: -2, shoulderL: 12, frontL: 0, twistL: 34, elbowL: 83, turnL: 100, wristL: 3, handR: 'palm', handL: 'palm', bend: 3, headPitch: 3, shrugR: 3, shrugL: 3 }),
  // small "get ready" move before a gesture (anticipation)
  ready_right: P({ ...REST_R, frontR: 2, elbowR: 40, ...REST_L, twist: 2, lean: -1 }),
};

// ------------------------------------------------------------------ easing
const EASE = {
  linear: (x) => x,
  in: (x) => x * x * x,
  out: (x) => 1 - (1 - x) ** 3,
  inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2),
  back: (x) => 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2, // overshoots a touch, then settles
};

// ------------------------------------------------------------------ clips
/** A key: at time t (s) he is in this pose; `ease` shapes the move INTO it. 'base' = what he was doing. */
const K = (t, p, ease = 'inOut') => ({ t, pose: p, ease });
const with_ = (name, extra) => ({ ...POSES[name], ...extra });

export const CLIPS = {
  // greeting: small dip → arm up (overshoot) → three waves from the wrist and elbow → settle back
  wave: { duration: 2.4, keys: [K(0, 'base'), K(0.16, 'ready_right', 'out'), K(0.55, 'wave_a', 'back'), K(0.78, 'wave_b'), K(1.0, 'wave_a'), K(1.22, 'wave_b'), K(1.44, 'wave_a'), K(1.7, 'wave_a'), K(2.4, 'base')] },
  think: { duration: 3.4, keys: [K(0, 'base'), K(0.55, 'think', 'out'), K(1.6, with_('think', { headPitch: -9, headYaw: 6 })), K(2.7, 'think'), K(3.4, 'base')] },
  explain: { duration: 5.0, keys: [K(0, 'base'), K(0.45, 'talk_a', 'back'), K(1.1, 'talk_beat'), K(1.6, 'talk_a'), K(2.4, mirrorPose(pose(POSES.talk_a)), 'inOut'), K(3.0, mirrorPose(pose(POSES.talk_beat))), K(3.6, mirrorPose(pose(POSES.talk_a))), K(5.0, 'base')] },
  present: { duration: 3.0, keys: [K(0, 'base'), K(0.18, with_('rest', { bend: -1 }), 'out'), K(0.6, 'present', 'back'), K(2.2, with_('present', { elbowR: 72, elbowL: 72, headPitch: 1 })), K(3.0, 'base')] },
  celebrate: { duration: 2.6, keys: [K(0, 'base'), K(0.2, with_('fist_up', { shoulderR: 40, elbowR: 110, headPitch: 2 }), 'out'), K(0.5, 'fist_up', 'back'), K(0.72, 'fist_up_high', 'out'), K(0.94, 'fist_up'), K(1.16, 'fist_up_high', 'out'), K(1.4, 'fist_up'), K(1.8, 'fist_up'), K(2.6, 'base')] },
  // "no": palms open, a slow head shake
  shake: { duration: 2.4, keys: [K(0, 'base'), K(0.4, with_('shrug', { headYaw: -12 }), 'back'), K(0.7, with_('shrug', { headYaw: 12 })), K(1.0, with_('shrug', { headYaw: -10 })), K(1.3, with_('shrug', { headYaw: 8 })), K(1.7, 'shrug'), K(2.4, 'base')] },
  nod: { duration: 1.4, keys: [K(0, 'base'), K(0.22, { headPitch: 10 }), K(0.44, { headPitch: -2 }), K(0.66, { headPitch: 9 }), K(0.9, { headPitch: 0 }), K(1.4, 'base')] },
  glasses: { duration: 2.4, keys: [K(0, 'base'), K(0.55, 'glasses', 'out'), K(0.8, with_('glasses', { elbowR: 122, wristR: -10 })), K(1.5, 'glasses'), K(2.4, 'base')] },
  // the idle loop: small, believable states with holds; front ↔ back always goes through a hang
  idle: {
    duration: 44, loop: true, keys: [
      K(0, 'clasp'), K(8.5, 'clasp'),
      K(9.5, 'glasses', 'inOut'), K(9.85, with_('glasses', { elbowR: 122, wristR: -10 })), K(10.8, 'glasses'), K(11.8, 'clasp', 'inOut'),
      K(17, 'clasp'), K(18.2, 'rest', 'inOut'), K(22, with_('rest', { headYaw: -8, headPitch: 2 })),
      K(23, 'watch', 'inOut'), K(25.6, 'watch'), K(26.6, 'rest', 'inOut'), K(28.6, 'rest'),
      K(30.2, 'behind', 'inOut'), K(32.6, with_('behind', { headYaw: 22, twist: 4 })), K(35.4, with_('behind', { headYaw: -22, twist: -4 })),
      K(37.6, 'behind'), K(39.2, 'behind'), K(40.8, 'rest', 'inOut'), K(42.2, 'rest'), K(44, 'clasp', 'inOut'),
    ],
  },
  // a guest in a cutscene (a suspect, the dean…): stands, shifts, looks around; no glasses, no watch
  guest_idle: {
    duration: 26, loop: true, keys: [
      K(0, 'rest'), K(5, with_('rest', { headYaw: 12, headPitch: -2 })), K(7.5, 'rest', 'inOut'),
      K(11, 'behind', 'inOut'), K(15, with_('behind', { headYaw: -14, twist: -3 })), K(17.5, 'behind'),
      K(19, 'rest', 'inOut'), K(23, with_('rest', { headTilt: 4 })), K(26, 'rest', 'inOut'),
    ],
  },
  // hands while he speaks (blended in by the voice, not an action)
  talk: {
    duration: 6.4, loop: true, keys: [
      K(0, 'talk_a'), K(0.8, 'talk_beat'), K(1.5, 'talk_a'), K(2.3, 'talk_beat'),
      K(3.2, mirrorPose(pose(POSES.talk_a))), K(4.0, mirrorPose(pose(POSES.talk_beat))), K(4.7, mirrorPose(pose(POSES.talk_a))),
      K(5.5, 'present', 'back'), K(6.4, 'talk_a'),
    ],
  },
};

const full = (p, base) => (p === 'base' ? base : pose(typeof p === 'string' ? POSES[p] : p));

/** Pose of a clip at time t (s). Looping clips wrap; others hold their last key. */
export function sampleClip(clip, t, base = pose(POSES.rest)) {
  const tt = clip.loop ? ((t % clip.duration) + clip.duration) % clip.duration : Math.max(0, Math.min(clip.duration, t));
  const { keys } = clip;
  let i = 0;
  while (i < keys.length - 2 && tt >= keys[i + 1].t) i += 1;
  const a = keys[i];
  const b = keys[Math.min(i + 1, keys.length - 1)];
  const span = Math.max(1e-6, b.t - a.t);
  const x = Math.max(0, Math.min(1, (tt - a.t) / span));
  return mixPose(full(a.pose, base), full(b.pose, base), EASE[b.ease || 'inOut'](x));
}

// ------------------------------------------------------------------ living layers
/** Breathing and a slow weight shift, so a held pose still looks alive. */
export function alive(p, t, amount = 1) {
  const b = Math.sin((t * Math.PI * 2) / 4.6);     // breath ~13 per minute
  const sway = Math.sin((t * Math.PI * 2) / 14.5) + 0.3 * Math.sin((t * Math.PI * 2) / 37);
  return addPose(p, {
    shrugR: 1.2 * (b + 1), shrugL: 1.2 * (b + 1), bend: 0.6 * b,
    hip: 1.1 * sway, lean: -1.2 * sway,
    headPitch: 0.8 * Math.sin((t * Math.PI * 2) / 6.1 + 1),
    headTilt: 0.8 * Math.sin((t * Math.PI * 2) / 8.3),
    elbowR: 1.5 * Math.sin((t * Math.PI * 2) / 5.3), elbowL: 1.5 * Math.sin((t * Math.PI * 2) / 5.9 + 1.3),
  }, amount);
}

/** While speaking: the head marks stressed syllables and the leading hand beats with the voice. */
export function speaking(p, t, level) {
  const beat = Math.max(0, Math.sin(t * 6.8)) * level;
  return addPose(p, { headPitch: 3 * beat + 1 * level, headTilt: 2 * Math.sin(t * 1.7) * Math.min(1, level * 2), elbowR: -8 * beat, wristR: 6 * beat });
}

// ------------------------------------------------------------------ acting
/**
 * A whole performance at time t (s).
 *   actions: [{ clip: 'wave', at: 12.3 }, ...]   (clips start from / return to what he was doing)
 *   opts.talk:  0..1 how much he is "talking with his hands" (eased by the caller)
 *   opts.level: 0..1 voice loudness right now
 */
export function act(t, actions = [], opts = {}) {
  let p = sampleClip(opts.idle || CLIPS.idle, t); // opts.idle: another stance loop (cutscene guests)
  if (opts.talk > 0) p = mixPose(p, sampleClip(CLIPS.talk, t, p), opts.talk);
  for (const a of actions) {
    const clip = CLIPS[a.clip];
    if (!clip) continue;
    const local = t - a.at;
    if (local < 0 || local > clip.duration) continue;
    const q = sampleClip(clip, local, p);
    const edge = 0.15; // short cross-fade at both ends so actions never pop
    p = mixPose(p, a.mirror ? mirrorPose(q) : q, Math.max(0, Math.min(1, local / edge, (clip.duration - local) / edge)));
  }
  p = alive(p, t, opts.life ?? 1);
  if (opts.level) p = speaking(p, t, opts.level);
  return p;
}
