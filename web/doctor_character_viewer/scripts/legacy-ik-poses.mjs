// The first, hand-target (IK) gesture library. Kept only as the source for scripts/fit-poses.mjs,
// which converted it into the joint-angle poses in src/doctor_anim.js.
import * as THREE from 'three';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

/* ---------------- arm pose library ----------------
 * wrist target (spine space), elbow pole, finger direction, palm normal, hand closure.
 * sx = -1 right arm, +1 left arm (x grows outward with sx).
 * Real people gesture from the elbow, close to the body, around belly/chest
 * height — so the elbows stay near the sides and the forearms do the talking. */
function armPose(t, pole, fd, palm, curl, index = curl, thumb = curl * 0.8) {
  return { t, pole, fd, palm, curl, index, thumb };
}
function lerpArm(a, b, w) {
  if (w <= 0) return a;
  a.t.lerp(b.t, w); a.pole.lerp(b.pole, w); a.fd.lerp(b.fd, w); a.palm.lerp(b.palm, w);
  a.curl += (b.curl - a.curl) * w; a.index += (b.index - a.index) * w; a.thumb += (b.thumb - a.thumb) * w;
  return a;
}
export const IK_POSES = {
  // arms hang beside the belly, elbows soft, palms toward the thighs
  rest: (sx, t) => armPose(V(sx * 0.29, -0.13 + 0.004 * Math.sin(t * 1.3), 0.075), V(sx * 0.35, 0, -1),
    V(-sx * 0.05, -1, 0.1), V(-sx, 0, -0.15), 0.3, 0.24, 0.3),
  // his natural stance in the photos: hands loosely clasped in front, at the belt
  // his habit in the photos: the left hand hangs relaxed, the right hand holds it from the front,
  // fingers wrapped around its outer edge, thumbs folded in
  clasp: (sx, t) => (sx > 0
    ? armPose(V(0.03, -0.265 + 0.004 * Math.sin(t * 1.15), 0.205), V(0.5, -0.3, -1),
      V(-0.45, -1, 0.06), V(-0.15, 0.1, -1), 0.4, 0.34, 0.55)
    : armPose(V(-0.055, -0.245 + 0.004 * Math.sin(t * 1.15), 0.245), V(-0.45, -0.3, -1),
      V(0.85, -0.5, 0.04), V(0.1, 0.05, -1), 0.6, 0.55, 0.95)),
  // hands clasped behind the back: a professor watching his lab
  behind: (sx, t) => armPose(V(sx * 0.075, -0.17 + 0.003 * Math.sin(t * 1.15), -0.235), V(sx * 1, -0.4, 0.15),
    V(-sx * 0.9, -0.5, -0.1), V(0, 0.1, -1), 0.5, 0.45, 0.4),
  // right index finger pushes the glasses up the nose
  glasses: (sx) => armPose(V(sx * 0.115, 0.455, 0.255), V(sx * 0.7, -1, -0.15),
    V(-sx * 0.62, 1, -0.12), V(-sx * 0.45, 0, -1), 0.95, 0.0, 0.75),
  // left forearm comes up across the body; he glances at his watch
  watch: (sx) => armPose(V(sx * 0.02, 0.1, 0.31), V(sx * 0.8, -1, -0.3),
    V(-sx * 1, 0.05, 0.15), V(0, -1, 0.1), 0.45, 0.4, 0.35),
  // forearm forward from a relaxed elbow, open palm up — "look at this"
  explainLead: (sx, beat) => armPose(V(sx * 0.2, 0.06 - 0.03 * beat, 0.37), V(sx * 0.45, -1, -0.7),
    V(-sx * 0.3, 0.1 - 0.12 * beat, 1), V(sx * 0.3, 1, 0.05), 0.2, 0.12, 0.2),
  // the other hand, lower, palm half-up, ready to join in
  explainSupport: (sx) => armPose(V(sx * 0.255, -0.06, 0.29), V(sx * 0.4, -1, -0.9),
    V(-sx * 0.4, -0.35, 1), V(-sx * 0.15, 1, 0.1), 0.38, 0.3, 0.32),
  wave: (sx, swing) => armPose(V(sx * (0.36 + 0.02 * swing), 0.53, 0.14), V(sx * 0.3, -1, -0.15),
    V(-sx * 0.35 * swing, 1, 0.08), V(0, 0, 1), 0.08, 0.05, 0.15),
  thinkChin: (sx) => armPose(V(sx * 0.045, 0.33, 0.27), V(sx * 0.4, -1, -0.1),
    V(-sx * 0.12, 1, -0.1), V(-sx * 0.3, 0, -1), 0.78, 0.15, 0.55),
  thinkFold: (sx) => armPose(V(-sx * 0.02, 0.16, 0.3), V(sx * 0.9, -0.8, -0.4),
    V(-sx * 1, 0.05, 0.1), V(-sx * 0.1, 1, 0), 0.45, 0.38, 0.4),
  shrug: (sx) => armPose(V(sx * 0.33, 0.0, 0.27), V(sx * 0.5, -1, -0.6),
    V(sx * 0.55, 0.05, 1), V(sx * 0.2, 1, 0), 0.22, 0.18, 0.18),
  fistUp: (sx, pump) => armPose(V(sx * 0.28, 0.74 + 0.04 * pump, 0.1), V(sx * 1, -0.6, -0.2),
    V(0, 1, 0.05), V(-sx * 0.3, 0, -1), 1, 1, 0.85),
  fistChest: (sx) => armPose(V(sx * 0.17, 0.1, 0.3), V(sx * 0.8, -0.8, -0.4),
    V(-sx * 0.4, 0.4, 1), V(-sx, 0, 0), 1, 1, 0.85),
  present: (sx) => armPose(V(sx * 0.37, 0.08, 0.32), V(sx * 0.5, -1, -0.5),
    V(sx * 0.65, 0.1, 1), V(sx * 0.3, 1, 0), 0.15, 0.1, 0.12),
};

