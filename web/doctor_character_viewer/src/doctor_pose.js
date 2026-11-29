import * as THREE from 'three';

/* =====================================================================
 * Dr. Mohammad Rasmi — pose model (same idea as the Oni kit)
 *
 * A pose is a flat set of joint angles (degrees) plus finger closures.
 * Everything else (clips, idle, acting) is built from poses, and the rig
 * only turns a pose into bone rotations.
 *
 * Conventions
 *  - R / L are the doctor's OWN right / left (his right arm is on screen-left).
 *  - Arms: one number means the same move on both sides (the solver mirrors).
 *      shoulder  + = raise the arm out to the side      (abduction)
 *      front     + = swing the arm forward / up in front (flexion)
 *      twist     + = rotate the upper arm outward       (the bent forearm swings out)
 *      elbow     + = bend the elbow                     (0 = straight)
 *      turn      + = turn the palm forward / up         (supination)
 *      wrist     + = bend the hand toward the palm      (flexion)
 *      shrug     + = lift the shoulder
 *  - Spine / head: bend + = lean forward, twist + = chest turns to his left,
 *      lean + = lean to his left; headYaw + = look to his left,
 *      headPitch + = look down, headTilt + = tilt toward his left shoulder.
 *  - Fingers: curl / index / thumb, 0 = straight … 1 = closed. Use a named
 *      hand shape: pose({ handR: 'fist' }).
 *  - Rest (all zeros): standing straight, arms hanging, palms toward the thighs.
 * ===================================================================== */

export const HANDS = {
  relaxed: { curl: 0.35, index: 0.28, thumb: 0.3 },
  palm: { curl: 0.1, index: 0.06, thumb: 0.12 },
  open: { curl: 0.05, index: 0.04, thumb: 0.08 },
  fist: { curl: 1, index: 1, thumb: 0.85 },
  point: { curl: 1, index: 0, thumb: 0.7 },
  grip: { curl: 0.62, index: 0.56, thumb: 0.95 }, // holding the other hand
  cup: { curl: 0.45, index: 0.4, thumb: 0.5 },
  chin: { curl: 0.78, index: 0.15, thumb: 0.55 }, // knuckles under the chin, index along the cheek
  glasses: { curl: 0.95, index: 0.0, thumb: 0.75 }, // index finger on the bridge of the glasses
};

const SIDE = ['shrug', 'shoulder', 'front', 'twist', 'elbow', 'turn', 'wrist', 'curl', 'index', 'thumb'];
export const ARM_JOINTS = ['shrug', 'shoulder', 'front', 'twist', 'elbow', 'turn', 'wrist'];
export const BODY_JOINTS = ['bend', 'twist', 'lean', 'hip', 'headYaw', 'headPitch', 'headTilt'];

export const REST_POSE = Object.freeze({
  bend: 0, twist: 0, lean: 0, hip: 0,
  headYaw: 0, headPitch: 0, headTilt: 0,
  ...Object.fromEntries(['R', 'L'].flatMap((s) => SIDE.map((k) => [`${k}${s}`, 0]))),
  ...Object.fromEntries(['R', 'L'].flatMap((s) => Object.entries(HANDS.relaxed).map(([k, v]) => [`${k}${s}`, v]))),
});

/** Joint limits (degrees): poses are clamped to what a man in his fifties can comfortably do. */
export const LIMITS = {
  bend: [-15, 30], twist: [-40, 40], lean: [-15, 15], hip: [-6, 6],
  headYaw: [-70, 70], headPitch: [-35, 40], headTilt: [-25, 25],
  shrug: [-5, 25], shoulder: [-30, 160], front: [-50, 170], twist_arm: [-90, 95],
  elbow: [0, 150], turn: [-90, 100], wrist: [-70, 75],
};

/** Build a full pose from a partial one; `handR` / `handL` may name a hand shape. */
export function pose(partial = {}) {
  const p = { ...REST_POSE };
  for (const [k, v] of Object.entries(partial)) {
    if (k === 'handR' || k === 'handL') {
      const s = k.slice(-1);
      const shape = typeof v === 'string' ? HANDS[v] : v;
      for (const [f, x] of Object.entries(shape)) p[`${f}${s}`] = x;
    } else if (k in p) p[k] = v;
  }
  return p;
}

/** Linear blend of two full poses (w = 0 → a, 1 → b). */
export function mixPose(a, b, w) {
  if (w <= 0) return a;
  if (w >= 1) return b;
  const out = {};
  for (const k of Object.keys(REST_POSE)) out[k] = a[k] + (b[k] - a[k]) * w;
  return out;
}

/** Add the deltas of `delta` (a partial pose of offsets) on top of `p`. */
export function addPose(p, delta, w = 1) {
  const out = { ...p };
  for (const [k, v] of Object.entries(delta)) if (k in out) out[k] += v * w;
  return out;
}

/** Same gesture with the other hand: swap sides, flip the sideways body angles. */
export function mirrorPose(p) {
  const out = { ...p };
  for (const k of SIDE) { out[`${k}R`] = p[`${k}L`]; out[`${k}L`] = p[`${k}R`]; }
  for (const k of ['twist', 'lean', 'hip', 'headYaw', 'headTilt']) out[k] = -p[k];
  return out;
}

export function clampPose(p) {
  const out = { ...p };
  const lim = (k, key) => { const [a, b] = LIMITS[key]; out[k] = Math.max(a, Math.min(b, out[k])); };
  for (const k of BODY_JOINTS) lim(k, k);
  for (const s of ['R', 'L']) {
    for (const j of ARM_JOINTS) lim(`${j}${s}`, j === 'twist' ? 'twist_arm' : j);
    for (const f of ['curl', 'index', 'thumb']) out[`${f}${s}`] = Math.max(0, Math.min(1.05, out[`${f}${s}`]));
  }
  return out;
}

/** Pose → compact code (only what differs from rest), for the pose lab. */
export function poseToCode(p) {
  const parts = [];
  for (const [k, v] of Object.entries(p)) {
    if (Math.abs(v - REST_POSE[k]) > 1e-3) parts.push(`${k}: ${Math.round(v * 100) / 100}`);
  }
  return `pose({ ${parts.join(', ')} })`;
}

/* ---------------------------------------------------------------------
 * Arm forward kinematics in the TORSO frame (+X his left, +Y up, +Z forward).
 * Pure math: used by the rig solver, the pose lab and the fitting tool.
 * Returns unit directions of the upper arm and forearm and the hand's frame.
 * ------------------------------------------------------------------- */
const AX = { x: new THREE.Vector3(1, 0, 0), y: new THREE.Vector3(0, 1, 0), z: new THREE.Vector3(0, 0, 1) };
const deg = THREE.MathUtils.degToRad;
const q = (axis, a) => new THREE.Quaternion().setFromAxisAngle(AX[axis], a);

/** sx = -1 for the right arm, +1 for the left. */
export function armFK(p, side) {
  const sx = side === 'R' ? -1 : 1;
  const get = (k) => p[`${k}${side}`];
  // shoulder: out-to-the-side, then forward, then the upper arm's own twist
  const qS = q('z', sx * deg(get('shoulder')))
    .multiply(q('x', -deg(get('front'))))
    .multiply(q('y', sx * deg(get('twist'))));
  const qE = qS.clone().multiply(q('x', -deg(get('elbow'))));          // elbow hinge
  const qF = qE.clone().multiply(q('y', sx * deg(get('turn'))));       // forearm turn
  const qH = qF.clone().multiply(q('z', -sx * deg(get('wrist'))));     // wrist flex
  const down = new THREE.Vector3(0, -1, 0);
  return {
    upper: down.clone().applyQuaternion(qS),
    fore: down.clone().applyQuaternion(qE),
    hand: qH, // hand frame: fingers −Y, palm toward the body (+X for the right hand), thumb +Z
  };
}
