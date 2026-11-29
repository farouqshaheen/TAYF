/**
 * Convert the old hand-target (IK) gestures into joint-angle poses.
 *
 *   node scripts/fit-poses.mjs
 *
 * For every old gesture it solves where the elbow and wrist went, which way the
 * fingers and palm pointed, then searches the joint angles (doctor_pose.js
 * conventions) that reproduce it. Prints a pose library to paste into
 * src/doctor_anim.js.
 */
import * as THREE from 'three';
import { armFK, HANDS } from '../src/doctor_pose.js';
import { _keepOut as keepOut, _twoBone as twoBone } from '../src/doctor_rig.js';
import { IK_POSES } from './legacy-ik-poses.mjs';

const L1 = 0.295;
const L2 = 0.262;
const SHOULDER = (sx) => new THREE.Vector3(sx * 0.2, 0.351, -0.012);

/** what the old solver did with one arm pose → target directions in the torso frame */
function targets(pose, sx) {
  const s = SHOULDER(sx);
  const t = keepOut(pose.t.clone(), sx < 0 ? 0.108 : 0.085);
  const ik = twoBone(s, L1, L2, t, pose.pole.clone().normalize());
  const upper = ik.elbow.clone().sub(s).normalize();
  const fore = ik.forearm.clone();
  const fd = pose.fd.clone().normalize();
  const ang = fd.angleTo(fore);
  const maxBend = THREE.MathUtils.degToRad(50);
  if (ang > maxBend) {
    const qq = new THREE.Quaternion().setFromUnitVectors(fore, fd);
    fd.copy(fore).applyQuaternion(new THREE.Quaternion().slerp(qq, maxBend / ang));
  }
  const palm = pose.palm.clone().normalize();
  return { upper, fore, fd, palm, curl: pose.curl, index: pose.index, thumb: pose.thumb };
}

const KEYS = ['shoulder', 'front', 'twist', 'elbow', 'turn', 'wrist'];
function cost(x, side, tg) {
  const p = { [`shoulder${side}`]: x[0], [`front${side}`]: x[1], [`twist${side}`]: x[2], [`elbow${side}`]: x[3], [`turn${side}`]: x[4], [`wrist${side}`]: x[5] };
  const fk = armFK(p, side);
  const sx = side === 'R' ? -1 : 1;
  const fingers = new THREE.Vector3(0, -1, 0).applyQuaternion(fk.hand);
  const palmN = new THREE.Vector3(-sx, 0, 0).applyQuaternion(fk.hand);
  return 4 * fk.upper.distanceToSquared(tg.upper) + 4 * fk.fore.distanceToSquared(tg.fore)
    + fingers.distanceToSquared(tg.fd) + 0.7 * palmN.distanceToSquared(tg.palm)
    + 1e-6 * (x[2] * x[2] + x[4] * x[4] + x[5] * x[5]); // prefer neutral twist/turn/wrist when ambiguous
}

/** Nelder–Mead from several starts. */
function fit(side, tg) {
  const LIM = [[-30, 160], [-50, 170], [-90, 95], [0, 150], [-90, 100], [-70, 75]];
  const clampX = (x) => x.map((v, i) => Math.max(LIM[i][0], Math.min(LIM[i][1], v)));
  const f = (x) => cost(clampX(x), side, tg);
  let best = null;
  const starts = [];
  for (const tw of [-60, 0, 60]) for (const fr of [0, 50, 100]) for (const sh of [0, 60]) starts.push([sh, fr, tw, 60, 0, 0]);
  for (const s0 of starts) {
    let simplex = [s0, ...s0.map((_, i) => s0.map((v, j) => (i === j ? v + 25 : v)))];
    let vals = simplex.map(f);
    for (let it = 0; it < 900; it += 1) {
      const order = vals.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]).map(([, i]) => i);
      simplex = order.map((i) => simplex[i]); vals = order.map((i) => vals[i]);
      const n = simplex.length - 1;
      const c = simplex[0].map((_, j) => simplex.slice(0, n).reduce((a, s) => a + s[j], 0) / n);
      const xr = c.map((v, j) => v + (v - simplex[n][j]));
      const fr = f(xr);
      if (fr < vals[0]) {
        const xe = c.map((v, j) => v + 2 * (v - simplex[n][j]));
        const fe = f(xe);
        if (fe < fr) { simplex[n] = xe; vals[n] = fe; } else { simplex[n] = xr; vals[n] = fr; }
      } else if (fr < vals[n - 1]) { simplex[n] = xr; vals[n] = fr; } else {
        const xc = c.map((v, j) => v + 0.5 * (simplex[n][j] - v));
        const fc = f(xc);
        if (fc < vals[n]) { simplex[n] = xc; vals[n] = fc; } else {
          simplex = simplex.map((s) => s.map((v, j) => simplex[0][j] + 0.5 * (v - simplex[0][j])));
          vals = simplex.map(f);
        }
      }
    }
    const i = vals.indexOf(Math.min(...vals));
    if (!best || vals[i] < best.v) best = { x: clampX(simplex[i]), v: vals[i] };
  }
  return best;
}

const round = (v) => Math.round(v);
const r2 = (v) => Math.round(v * 100) / 100;
function armCode(side, pose) {
  const sx = side === 'R' ? -1 : 1;
  const tg = targets(pose, sx);
  const { x, v } = fit(side, tg);
  const out = KEYS.map((k, i) => `${k}${side}: ${round(x[i])}`);
  out.push(`curl${side}: ${r2(tg.curl)}`, `index${side}: ${r2(tg.index)}`, `thumb${side}: ${r2(tg.thumb)}`);
  return { code: out.join(', '), err: v };
}

const t = 0;
const GESTURES = {
  rest: { R: IK_POSES.rest(-1, t), L: IK_POSES.rest(1, t) },
  clasp: { R: IK_POSES.clasp(-1, t), L: IK_POSES.clasp(1, t) },
  behind: { R: IK_POSES.behind(-1, t), L: IK_POSES.behind(1, t) },
  glasses: { R: IK_POSES.glasses(-1) },
  watch: { L: IK_POSES.watch(1) },
  explain_lead: { R: IK_POSES.explainLead(-1, 0) },
  explain_beat: { R: IK_POSES.explainLead(-1, 1) },
  explain_support: { L: IK_POSES.explainSupport(1) },
  wave_a: { R: IK_POSES.wave(-1, -1) },
  wave_b: { R: IK_POSES.wave(-1, 1) },
  think: { R: IK_POSES.thinkChin(-1), L: IK_POSES.thinkFold(1) },
  shrug: { R: IK_POSES.shrug(-1), L: IK_POSES.shrug(1) },
  fist_up: { R: IK_POSES.fistUp(-1, 0), L: IK_POSES.fistChest(1) },
  fist_up_high: { R: IK_POSES.fistUp(-1, 1), L: IK_POSES.fistChest(1) },
  present: { R: IK_POSES.present(-1), L: IK_POSES.present(1) },
};

for (const [name, arms] of Object.entries(GESTURES)) {
  const parts = [];
  const errs = [];
  for (const side of ['R', 'L']) {
    if (!arms[side]) continue;
    const { code, err } = armCode(side, arms[side]);
    parts.push(code);
    errs.push(err.toFixed(3));
  }
  console.log(`  ${name}: P({ ${parts.join(', ')} }), // fit error ${errs.join(' / ')}`);
}
void HANDS;
