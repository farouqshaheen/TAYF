import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { armFK, clampPose } from './doctor_pose.js';
import { PROFILES } from './characters.js';

/* =====================================================================
 * Dr. Mohammad Rasmi — the ORIGINAL scanned body, with new arms (v5)
 *
 * The body, suit and face are the scanned model as before. Two things are
 * rebuilt on top of its skeleton:
 *
 *  1. HANDS — the scan's hands were flat, spread "T-pose" hands that could
 *     not close. They are cut out of the mesh and replaced by jointed hands
 *     (palm, three-segment fingers, opposable thumb) in his skin tone.
 *  2. ARMS — instead of stacking fixed bone rotations (which pushed the
 *     hands into the chest), every gesture places the WRIST at a point in
 *     front of the body and the arm is solved with 2-bone IK and an elbow
 *     pole. Targets are kept outside the torso and pass through a damped
 *     spring, so the arms move with weight and never enter the body. The
 *     clavicle lifts when the hand goes high, like a real shoulder.
 *
 * Pose space: metres, character faces +Z, his right hand on -X, origin at
 * the waist (the torso twists/bends with the spine, so targets follow it).
 * ===================================================================== */

const deg = THREE.MathUtils.degToRad;
const clamp = THREE.MathUtils.clamp;
const smooth = (t) => { const x = clamp(t, 0, 1); return x * x * (3 - 2 * x); };
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

/* ---------------- torso volume (for keeping hands outside the body) ---------------- */
const SECTIONS = [
  [-0.26, 0.189, 0.168, 0.127],
  [-0.18, 0.196, 0.191, 0.129],
  [-0.1, 0.202, 0.206, 0.129],
  [0.0, 0.200, 0.197, 0.125],
  [0.1, 0.194, 0.176, 0.123],
  [0.2, 0.195, 0.155, 0.127],
  [0.29, 0.202, 0.145, 0.131],
  [0.35, 0.212, 0.132, 0.129],
  [0.4, 0.198, 0.116, 0.116],
  [0.435, 0.167, 0.099, 0.100],
  [0.462, 0.123, 0.082, 0.083],
  [0.482, 0.084, 0.071, 0.079],
  [0.497, 0.070, 0.065, 0.073],
];
const SUPER = 2.5; // superellipse exponent: a little boxier than an ellipse, like a tailored jacket
function section(y) {
  const s = SECTIONS;
  if (y <= s[0][0]) return { a: s[0][1], zf: s[0][2], zb: s[0][3] };
  for (let i = 1; i < s.length; i += 1) {
    if (y <= s[i][0]) {
      const k = (y - s[i - 1][0]) / (s[i][0] - s[i - 1][0]);
      const m = (j) => s[i - 1][j] + (s[i][j] - s[i - 1][j]) * k;
      return { a: m(1), zf: m(2), zb: m(3) };
    }
  }
  const l = s[s.length - 1];
  return { a: l[1], zf: l[2], zb: l[3] };
}
const spow = (v, e) => Math.sign(v) * Math.abs(v) ** e;

function keepOutOfTorso(p, margin) {
  if (p.y < -0.32 || p.y > 0.5) return p;
  const { a, zf, zb } = section(clamp(p.y, -0.26, 0.49));
  const A = a + margin;
  const B = (p.z > 0 ? zf : zb) + margin;
  const q = Math.abs(p.x / A) ** SUPER + Math.abs(p.z / B) ** SUPER;
  if (q < 1) {
    if (Math.abs(p.x) < 0.6 * A) {
      // in front of (or behind) the belly: push straight out, keeping the sideways position,
      // so hands meeting in front stay together instead of being shoved apart
      const zz = B * Math.max(0, 1 - Math.abs(p.x / A) ** SUPER) ** (1 / SUPER);
      p.z = (p.z >= 0 ? 1 : -1) * zz;
    } else {
      // beside the body: push outward from the centre (a hanging hand moves out, not backward)
      const k = q ** (-1 / SUPER);
      p.x *= k; p.z *= k;
    }
  }
  return p;
}

/* ---------------- helpers ---------------- */
function mesh(geometry, material, parent, { position, rotation, scale } = {}) {
  const m = new THREE.Mesh(geometry, material);
  if (position) m.position.copy(position);
  if (rotation) m.rotation.set(...rotation);
  if (scale) m.scale.set(...scale);
  m.castShadow = true;
  m.receiveShadow = true;
  parent.add(m);
  return m;
}

/* ---------------- hands ----------------
 * Right hand, local frame: fingers along -Y, palm faces +X, thumb on +Z.
 * A man's hand is about 19 cm long and 8.5 cm across the knuckles. The palm is
 * one sculpted piece (narrower at the wrist, domed on the back, flatter on the
 * palm side); each finger is made of overlapping capsules that taper to the
 * tip, so no joint shows as a ball. At rest the fingers fall in a natural
 * cascade: index straightest, little finger most curled. */
const FINGERS = [
  { z: 0.0275, len: [0.044, 0.026, 0.021], r: 0.0089, cascade: 0.85 }, // index
  { z: 0.0092, len: [0.048, 0.029, 0.022], r: 0.0092, cascade: 1.0 },  // middle
  { z: -0.0092, len: [0.045, 0.027, 0.021], r: 0.0087, cascade: 1.1 }, // ring
  { z: -0.0262, len: [0.036, 0.021, 0.019], r: 0.0077, cascade: 1.22 }, // little
];
function palmGeometry() {
  const g = new THREE.SphereGeometry(1, 32, 24);
  const p = g.attributes.position;
  for (let v = 0; v < p.count; v += 1) {
    const px = p.getX(v); const py = p.getY(v); const pz = p.getZ(v);
    const along = (1 - py) / 2;                              // 0 at the wrist, 1 at the knuckles
    const half = 0.034 + 0.009 * Math.min(1, along * 1.4);   // wider across the knuckles
    const thick = px > 0 ? 0.0115 - 0.002 * along : 0.0165 - 0.003 * along; // palm side flatter, back domed
    const z = Math.sign(pz) * Math.abs(pz) ** 0.62 * half;   // squarer outline, like a real palm
    const y = -0.008 - along * 0.088 - Math.abs(pz) ** 2 * 0.004;
    p.setXYZ(v, Math.sign(px) * Math.abs(px) ** 0.85 * thick, y, z);
  }
  g.computeVertexNormals();
  return g;
}
function fingerSegment(r0, r1, len, mats, parent) {
  // a capsule spanning joint to joint; its round ends overlap the neighbours
  const g = new THREE.CapsuleGeometry(1, 1, 6, 14);
  const p = g.attributes.position;
  for (let v = 0; v < p.count; v += 1) {
    const y = p.getY(v);                        // -1.5 .. 1.5
    const t = clamp((1.5 - y) / 3, 0, 1);      // 0 at the base, 1 at the tip
    const r = r0 + (r1 - r0) * t;
    const cap = y > 0.5 ? (y - 0.5) * r : y < -0.5 ? (y + 0.5) * r : 0;
    const body = y > 0.5 ? 0 : y < -0.5 ? -len : -(0.5 - y) * len;
    p.setXYZ(v, p.getX(v) * r * 0.92, body + cap, p.getZ(v) * r);
  }
  g.computeVertexNormals();
  mesh(g, mats.skin, parent);
}
function buildHand(mats, sx) {
  const hand = new THREE.Group();
  const inner = new THREE.Group();
  inner.scale.set(sx < 0 ? 0.97 : -0.97, 0.97, 0.97); // the left hand is the mirror image
  hand.add(inner);
  mesh(palmGeometry(), mats.skin, inner);
  // thenar (the pad at the thumb root) and the outer edge of the palm
  mesh(new THREE.SphereGeometry(0.02, 18, 14), mats.skin, inner, { position: V(0.006, -0.032, 0.024), scale: [0.62, 1.35, 0.85] });
  mesh(new THREE.SphereGeometry(0.016, 14, 10), mats.skin, inner, { position: V(0.004, -0.058, -0.03), scale: [0.6, 1.5, 0.65] });
  const fingers = FINGERS.map((f, n) => {
    const segs = [];
    let parent = inner;
    f.len.forEach((len, s) => {
      const joint = new THREE.Group();
      joint.position.set(0, s === 0 ? -0.093 + Math.abs(n - 1.1) * 0.0035 : -f.len[s - 1], s === 0 ? f.z : 0);
      if (s === 0) joint.rotation.x = deg((n - 1.5) * -2.2);
      parent.add(joint);
      const r0 = f.r * (1 - s * 0.085);
      fingerSegment(r0, r0 * 0.92, len, mats, joint);
      if (s === 2) mesh(new THREE.SphereGeometry(r0 * 0.7, 10, 6), mats.nail, joint, { position: V(-r0 * 0.5, -len + r0 * 0.5, 0), scale: [0.35, 1.2, 1] });
      segs.push(joint);
      parent = joint;
    });
    return { segs, cascade: f.cascade };
  });
  const thumbBase = new THREE.Group();
  thumbBase.position.set(0.008, -0.02, 0.031);
  inner.add(thumbBase);
  const thumb = [];
  let tp = thumbBase;
  [0.042, 0.03, 0.025].forEach((len, s) => {
    const joint = new THREE.Group();
    if (s > 0) joint.position.y = -[0.042, 0.03][s - 1];
    tp.add(joint);
    const r0 = (s === 0 ? 0.0125 : 0.0108) - s * 0.0006;
    fingerSegment(r0, r0 * 0.92, len, mats, joint);
    if (s === 2) mesh(new THREE.SphereGeometry(r0 * 0.68, 10, 6), mats.nail, joint, { position: V(-r0 * 0.5, -len + r0 * 0.5, 0), scale: [0.35, 1.15, 1] });
    thumb.push(joint);
    tp = joint;
  });
  return { hand, fingers, thumb, thumbBase };
}
function setFingers(h, curl, index, thumb) {
  h.fingers.forEach(({ segs, cascade }, n) => {
    const c = clamp(n === 0 ? index : curl * cascade, 0, 1.05);
    segs[0].rotation.z = c * deg(70);
    segs[1].rotation.z = c * deg(85) + deg(4);
    segs[2].rotation.z = c * deg(55) + deg(3);
  });
  // thumb: opposes across the palm as the hand closes
  h.thumbBase.rotation.set(deg(-40 + 20 * thumb), deg(-10 * thumb), deg(22 + 18 * thumb));
  h.thumb[1].rotation.z = thumb * deg(35);
  h.thumb[2].rotation.z = thumb * deg(45) + deg(5);
}

/* ---------------- IK ---------------- */
const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _qa = new THREE.Quaternion();
const _qb = new THREE.Quaternion();
/** Orientation whose local -Y points along `down` and local +X along `xHint` (world). */
function basis(down, xHint, out) {
  const y = down.clone().negate().normalize();
  const x = xHint.clone().addScaledVector(y, -xHint.dot(y));
  if (x.lengthSq() < 1e-8) x.set(1, 0, 0).addScaledVector(y, -y.x);
  x.normalize();
  const z = new THREE.Vector3().crossVectors(x, y);
  _m.makeBasis(x, y, z);
  return out.setFromRotationMatrix(_m);
}
function setWorldQuat(obj, worldQ) {
  obj.parent.getWorldQuaternion(_q);
  obj.quaternion.copy(_q.invert().multiply(worldQ));
  obj.updateMatrixWorld(true);
}
/** Elbow and wrist positions for a 2-bone chain from shoulder `s` toward `target` (all world). */
function twoBone(s, L1, L2, target, pole) {
  const d = target.clone().sub(s);
  const dist = clamp(d.length(), Math.abs(L1 - L2) + 0.02, (L1 + L2) * 0.998);
  const dir = d.normalize();
  const a = Math.acos(clamp((L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist), -1, 1));
  const bendDir = pole.clone().addScaledVector(dir, -pole.dot(dir));
  if (bendDir.lengthSq() < 1e-8) bendDir.set(0, 0, -1);
  bendDir.normalize();
  const elbow = s.clone().addScaledVector(dir.clone().multiplyScalar(Math.cos(a)).addScaledVector(bendDir, Math.sin(a)), L1);
  const wrist = s.clone().addScaledVector(dir, dist);
  return { elbow, wrist, forearm: wrist.clone().sub(elbow).normalize() };
}
/** Swing `bone` (minimal rotation, twist kept) so its child joint lands on `desired` (world). */
function aim(bone, child, desired) {
  const p = bone.getWorldPosition(new THREE.Vector3());
  const c = child.getWorldPosition(new THREE.Vector3());
  const q = new THREE.Quaternion().setFromUnitVectors(c.sub(p).normalize(), desired.clone().sub(p).normalize());
  bone.getWorldQuaternion(_qa);
  setWorldQuat(bone, q.multiply(_qa));
}
const _rq = new THREE.Quaternion();
const _rp = new THREE.Quaternion();
/** Rotate a bone about a WORLD axis around its own joint (radians). */
function rot(bone, axis, angle) {
  if (!bone || Math.abs(angle) < 1e-5) return;
  bone.parent.updateWorldMatrix(true, false);
  bone.parent.getWorldQuaternion(_rp);
  _rq.setFromAxisAngle(axis, angle);
  bone.quaternion.premultiply(_rp.clone().invert().multiply(_rq).multiply(_rp));
}
const AX = { x: V(1, 0, 0), y: V(0, 1, 0), z: V(0, 0, 1) };


/* ---------------- the figure ---------------- */
const BONE_NAMES = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head',
  'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand',
  'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand'];
const ARM_BONES = ['Shoulder', 'Arm', 'ForeArm', 'Hand'];
const CLOTH_UV = [0.615, 0.049]; // a texel block of plain jacket cloth in the repainted atlas
// (the doctor's scan has short arms: shoulder→wrist ≈ 0.40 m where a 1.85 m man needs ≈ 0.57 m → profile.armStretch 1.45)
// where the pose library assumes the shoulder joint is, and its arm reach
const POSE_SHOULDER = (sx) => V(sx * 0.2, 0.351, -0.012);
const POSE_REACH = 0.295 + 0.262;

export function buildDoctor(gltf) {
  return buildCharacter(gltf, PROFILES.doctor);
}

/** Any character made like the doctor (same 23 Mixamo bones). `profile` (characters.js) only says what is
 *  different about this model: height, colours, and which repairs its scan needs. */
/* ---------------- the prison uniform (the jail scene): black-and-white horizontal stripes ----------------
 * Drawn in the shader from the bind-pose height of each point (the suspects' GLBs are 1.0 tall), so the
 * stripes run round the body and down the sleeves like a real convict's uniform. The cloth texture is kept
 * as light and shade, the shoes stay as they are, and work hats come off. */
const PRISON_STRIPES = 15.0;
function prisonUniform(material) {
  const m = material.clone();
  m.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying float vPrisonY;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPrisonY = position.y;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vPrisonY;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        {
          float lum = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
          float band = smoothstep(0.46, 0.54, abs(fract(vPrisonY * ${PRISON_STRIPES.toFixed(1)}) * 2.0 - 1.0));
          vec3 cloth = mix(vec3(0.035), vec3(0.86), band) * (0.72 + 0.6 * lum);
          float shoes = 1.0 - smoothstep(0.05, 0.058, vPrisonY);
          diffuseColor.rgb = mix(cloth, diffuseColor.rgb, shoes);
        }`);
  };
  m.customProgramCacheKey = () => 'tayf-prison';
  return m;
}

export function buildCharacter(gltf, profile = PROFILES.doctor, { outfit = null } = {}) {
  const prison = outfit === 'prison' && profile.key !== 'doctor';
  if (prison) profile = { ...profile, cuff: 0x0e0e0e };
  const mats = {
    skin: new THREE.MeshPhysicalMaterial({ color: profile.skin, roughness: 0.6, sheen: 0.25, sheenColor: new THREE.Color(0xffc9a8) }),
    nail: new THREE.MeshStandardMaterial({ color: 0xdcaa90, roughness: 0.3 }),
    shirt: new THREE.MeshStandardMaterial({ color: profile.cuff, roughness: 0.62 }),
  };
  const root = new THREE.Group();
  root.name = profile.key;
  const character = gltf.scene;
  root.add(character);

  let skinned = null;
  character.traverse((node) => {
    if (!node.isMesh) return;
    node.castShadow = true;
    node.receiveShadow = true;
    node.frustumCulled = false;
    if (node.material) node.material.envMapIntensity = 0.9;
    // generated models often leave metalness unset, and glTF's default is 1 (metal): cloth and skin are matte
    if (node.material && profile.matte) { node.material.metalness = 0; node.material.roughness = 0.82; }
    if (prison && node.material) {
      const name = (node.material.name || '').toLowerCase();
      if (name.includes('helmet')) node.visible = false;           // no hard hat in a cell
      else if (!name.includes('head')) node.material = prisonUniform(node.material);
    }
    if (node.isSkinnedMesh && !skinned) skinned = node;
  });
  const bones = {};
  BONE_NAMES.forEach((name) => {
    bones[name] = character.getObjectByName(`mixamorig${name}`) ?? character.getObjectByName(`mixamorig:${name}`) ?? null;
  });
  bones.Head?.scale.setScalar(profile.headScale);

  // ---- cut the scanned (flat, spread) hands out of the mesh
  {
    const geo = skinned.geometry;
    const si = geo.attributes.skinIndex;
    const sw = geo.attributes.skinWeight;
    const names = skinned.skeleton.bones.map((b) => b.name.replace(/^mixamorig:?/, ''));
    const handIdx = new Set([names.indexOf('RightHand'), names.indexOf('LeftHand')]);
    const isHand = new Uint8Array(si.count);
    for (let v = 0; v < si.count; v += 1) {
      let handW = 0;
      for (let k = 0; k < 4; k += 1) if (handIdx.has(si.getComponent(v, k))) handW += sw.getComponent(v, k);
      isHand[v] = handW > 0.3 ? 1 : 0; // the hand and the ragged edge of the old cuff around it
    }
    const src = geo.index.array;
    const kept = [];
    for (let i = 0; i < src.length; i += 3) {
      if (!isHand[src[i]] && !isHand[src[i + 1]] && !isHand[src[i + 2]]) kept.push(src[i], src[i + 1], src[i + 2]);
    }
    geo.setIndex(kept);
  }

  // ---- the old uniform's badge: a small separate shell (≈25 vertices) stuck on his left breast.
  //      Find that loose piece by welding vertices by position, and delete it; the chest under it is intact.
  if (profile.badge) {
    const BADGE = profile.badge;
    const geo = skinned.geometry;
    const pos = geo.attributes.position;
    const keyOf = (v) => `${Math.round(pos.getX(v) * 1e5)},${Math.round(pos.getY(v) * 1e5)},${Math.round(pos.getZ(v) * 1e5)}`;
    const weld = new Int32Array(pos.count);
    const ids = new Map();
    for (let v = 0; v < pos.count; v += 1) {
      const k = keyOf(v);
      if (!ids.has(k)) ids.set(k, ids.size);
      weld[v] = ids.get(k);
    }
    const parent = Int32Array.from({ length: ids.size }, (_, i) => i);
    const find = (a) => { while (parent[a] !== a) { parent[a] = parent[parent[a]]; a = parent[a]; } return a; };
    const tri = geo.index.array;
    for (let i = 0; i < tri.length; i += 3) {
      const a = find(weld[tri[i]]);
      parent[find(weld[tri[i + 1]])] = a;
      parent[find(weld[tri[i + 2]])] = a;
    }
    let seed = -1;
    let best = Infinity;
    for (let v = 0; v < pos.count; v += 1) {
      const d = Math.hypot(pos.getX(v) - BADGE[0], pos.getY(v) - BADGE[1], pos.getZ(v) - BADGE[2]);
      if (d < best) { best = d; seed = v; }
    }
    const piece = find(weld[seed]);
    let size = 0;
    for (let w = 0; w < ids.size; w += 1) if (find(w) === piece) size += 1;
    if (size < 200) { // only ever a small loose piece, never the body
      const kept = [];
      for (let i = 0; i < tri.length; i += 3) if (find(weld[tri[i]]) !== piece) kept.push(tri[i], tri[i + 1], tri[i + 2]);
      geo.setIndex(kept);
    }
  }

  // ---- shoulders that follow the arm. The scan binds the shoulder cap to the chest, so when the arm
  //      comes down from the T pose the cap stays up and forms a ledge over the sleeve. Blend the
  //      skin weights around each shoulder joint toward the upper-arm bone, like a hand-made rig.
  if (profile.shoulderBlend) {
    character.updateMatrixWorld(true);
    const geo = skinned.geometry;
    const pos = geo.attributes.position;
    const si = geo.attributes.skinIndex;
    const sw = geo.attributes.skinWeight;
    const names = skinned.skeleton.bones.map((b) => b.name.replace(/^mixamorig:?/, ''));
    const toMesh = new THREE.Matrix4().copy(skinned.matrixWorld).invert();
    for (const side of ['Right', 'Left']) {
      const joint = bones[`${side}Arm`].getWorldPosition(new THREE.Vector3()).applyMatrix4(toMesh);
      const armIdx = names.indexOf(`${side}Arm`);
      const dir = Math.sign(joint.z);
      for (let v = 0; v < pos.count; v += 1) {
        const out = (pos.getZ(v) - joint.z) * dir;            // + toward the hand
        if (out < -0.045 || out > 0.06) continue;
        if (pos.getY(v) < joint.y - 0.012) continue;           // only the cap ABOVE the arm; never the armpit/torso side
        const want = 0.5 * smooth((out + 0.035) / 0.07);       // 0 inside the chest ... 0.5 past the joint
        const w = [0, 1, 2, 3].map((k) => [si.getComponent(v, k), sw.getComponent(v, k)]);
        const cur = w.reduce((acc, [j, x]) => acc + (j === armIdx ? x : 0), 0);
        if (cur >= want) continue;
        const add = want - cur;
        const rest = 1 - cur;
        // scale the other influences down, then give the freed share to the upper arm
        for (const e of w) if (e[0] !== armIdx) e[1] *= rest > 1e-6 ? (rest - add) / rest : 0;
        let slot = w.findIndex(([j, x]) => j === armIdx && x > 0);
        if (slot < 0) { slot = w.reduce((m, e, i) => (e[1] < w[m][1] ? i : m), 0); w[slot] = [armIdx, 0]; }
        w[slot][1] += add;
        const sum = w.reduce((acc, [, x]) => acc + x, 0) || 1;
        w.forEach(([j, x], k) => { si.setComponent(v, k, j); sw.setComponent(v, k, x / sum); });
      }
    }
    si.needsUpdate = true;
    sw.needsUpdate = true;
  }

  // ---- one continuous jacket sleeve. The scan keeps a step where the uniform's short sleeve ended.
  //      Measure every sleeve vertex against the arm's real bone axis (shoulder > elbow > wrist, bind
  //      pose) and even out the sleeve's THICKNESS along that axis. Only the distance from the axis
  //      changes, never the axis itself, so the sleeve cannot tear.
  if (profile.sleeveSmooth) {
    character.updateMatrixWorld(true);
    const geo = skinned.geometry;
    const pos = geo.attributes.position;
    const si = geo.attributes.skinIndex;
    const sw = geo.attributes.skinWeight;
    const names = skinned.skeleton.bones.map((b) => b.name.replace(/^mixamorig:?/, ''));
    const toMesh = new THREE.Matrix4().copy(skinned.matrixWorld).invert();
    const at = (b) => b.getWorldPosition(new THREE.Vector3()).applyMatrix4(toMesh);
    let moved_ = null;
    for (const side of ['Right', 'Left']) {
      const a = at(bones[`${side}Arm`]);
      const e = at(bones[`${side}ForeArm`]);
      const w = at(bones[`${side}Hand`]);
      const joints = new Set([`${side}Arm`, `${side}ForeArm`].map((nm) => names.indexOf(nm)));
      const armIdx = names.indexOf(`${side}Arm`);
      const foreIdx = names.indexOf(`${side}ForeArm`);
      const L1 = a.distanceTo(e);
      const total = L1 + e.distanceTo(w);
      const BINS = 48;
      const sum = new Float32Array(BINS);
      const cnt = new Float32Array(BINS);
      const items = [];
      const p = new THREE.Vector3();
      const q = new THREE.Vector3();
      const shoulderJ = names.indexOf(`${side}Shoulder`);
      for (let v = 0; v < pos.count; v += 1) {
        // pick sleeve vertices by WHERE they are (around the arm's axis), not by their weights: the old
        // short sleeve is bound to the chest, which is why it stayed behind as a flap over the elbow
        let wt = 0;
        for (let k = 0; k < 4; k += 1) {
          const j = si.getComponent(v, k);
          if (joints.has(j) || j === shoulderJ) wt += sw.getComponent(v, k);
        }
        if (wt < 0.2) continue;
        p.fromBufferAttribute(pos, v);
        // closest point on the two-segment axis
        const t1 = THREE.MathUtils.clamp(q.subVectors(p, a).dot(e.clone().sub(a)) / (L1 * L1), 0, 1);
        const c1 = a.clone().lerp(e, t1);
        const L2 = total - L1;
        const t2 = THREE.MathUtils.clamp(q.subVectors(p, e).dot(w.clone().sub(e)) / (L2 * L2), 0, 1);
        const c2 = e.clone().lerp(w, t2);
        const useFirst = p.distanceTo(c1) <= p.distanceTo(c2);
        const c = useFirst ? c1 : c2;
        const sAlong = useFirst ? t1 * L1 : L1 + t2 * L2;
        const u = sAlong / total;
        if (u < 0.03 || u > 0.94) continue;   // leave the very top of the shoulder joint and the wrist alone
        const r = p.distanceTo(c);
        if (r > 0.068 || (u < 0.14 && wt < 0.45)) continue; // only the sleeve itself, never the chest/armpit beside it
        const bin = Math.min(BINS - 1, Math.floor(u * BINS));
        sum[bin] += r; cnt[bin] += 1;
        items.push([v, c, r, u]);
      }
      const mean = Array.from(sum, (x, i) => (cnt[i] ? x / cnt[i] : 0));
      // A tailored sleeve: thickness tapers smoothly from the shoulder to the cuff. Measure the arm
      // (not the old hem, which sticks out) with a low quantile near each end, then pull every
      // vertex, hem layers included, onto that one profile.
      const radii = (u0, u1) => items.filter((it) => it[3] >= u0 && it[3] <= u1).map((it) => it[2]).sort((x, y) => x - y);
      const quant = (arr, f) => (arr.length ? arr[Math.min(arr.length - 1, Math.floor(arr.length * f))] : 0);
      const R0 = quant(radii(0.08, 0.22), 0.4);
      const R1 = quant(radii(0.8, 0.94), 0.4);
      const profile = (u) => R1 + (R0 - R1) * (1 - u) ** 1.25;
      const moved = moved_ ?? (moved_ = new Set());
      for (const [v, c, r, u] of items) {
        if (!R0 || !R1) break;
        const pull = 0.85 * smooth((u - 0.03) / 0.08);       // ease in below the shoulder joint
        const k = (r + (profile(u) - r) * pull) / Math.max(r, 1e-5);
        p.fromBufferAttribute(pos, v).sub(c).multiplyScalar(k).add(c);
        pos.setXYZ(v, p.x, p.y, p.z);
        moved.add(v);
        // below the shoulder the sleeve belongs to the arm: upper arm, blending to the forearm at the elbow
        if (u >= 0.14) {
          const fore = smooth((u * total - (L1 - 0.03)) / 0.06);
          const upper = 1 - fore;
          const wUp = u < 0.22 ? smooth((u - 0.14) / 0.08) : 1;  // ease out of the shoulder's own weights
          const old = [0, 1, 2, 3].map((k) => [si.getComponent(v, k), sw.getComponent(v, k)]);
          const mix = new Map();
          for (const [j, x] of old) mix.set(j, (mix.get(j) || 0) + x * (1 - wUp));
          mix.set(armIdx, (mix.get(armIdx) || 0) + upper * wUp);
          mix.set(foreIdx, (mix.get(foreIdx) || 0) + fore * wUp);
          const top = [...mix.entries()].sort((x, y) => y[1] - x[1]).slice(0, 4);
          const tot = top.reduce((acc, [, x]) => acc + x, 0) || 1;
          for (let k = 0; k < 4; k += 1) {
            si.setComponent(v, k, top[k] ? top[k][0] : 0);
            sw.setComponent(v, k, top[k] ? top[k][1] / tot : 0);
          }
        }
      }
    }
    si.needsUpdate = true;
    sw.needsUpdate = true;
    pos.needsUpdate = true;
    const moved = moved_ || new Set();
    // re-shade the smoothed sleeves: rebuild their normals from the new surface (welded by position),
    // otherwise the old short-sleeve hem still shows as a line in the lighting
    const nrm = geo.attributes.normal;
    const key = (v) => Math.round(pos.getX(v) * 2e4) + ',' + Math.round(pos.getY(v) * 2e4) + ',' + Math.round(pos.getZ(v) * 2e4);
    const acc = new Map();
    const tri = geo.index.array;
    const A = new THREE.Vector3(); const B = new THREE.Vector3(); const C = new THREE.Vector3();
    for (let i = 0; i < tri.length; i += 3) {
      const [ia, ib, ic] = [tri[i], tri[i + 1], tri[i + 2]];
      if (!moved.has(ia) && !moved.has(ib) && !moved.has(ic)) continue;
      A.fromBufferAttribute(pos, ia); B.fromBufferAttribute(pos, ib); C.fromBufferAttribute(pos, ic);
      const fn = B.clone().sub(A).cross(C.clone().sub(A)); // area-weighted
      for (const v of [ia, ib, ic]) {
        const k = key(v);
        if (!acc.has(k)) acc.set(k, new THREE.Vector3());
        acc.get(k).add(fn);
      }
    }
    for (const v of moved) {
      const n = acc.get(key(v));
      if (n && n.lengthSq() > 0) { n.normalize(); nrm.setXYZ(v, n.x, n.y, n.z); }
    }
    nrm.needsUpdate = true;
  }

  // ---- lengthen the arms in the bind (T) pose: sleeves stretch as one piece, then re-bind
  if (profile.armStretch !== 1) {
    const ARM_STRETCH = profile.armStretch;
    character.updateMatrixWorld(true);
    const geo = skinned.geometry;
    const pos = geo.attributes.position;
    const si = geo.attributes.skinIndex;
    const sw = geo.attributes.skinWeight;
    const names = skinned.skeleton.bones.map((b) => b.name.replace(/^mixamorig:?/, ''));
    const armJoints = new Set(['RightArm', 'RightForeArm', 'LeftArm', 'LeftForeArm'].map((n) => names.indexOf(n)));
    const toMesh = new THREE.Matrix4().copy(skinned.matrixWorld).invert();
    const meshPos = (b) => b.getWorldPosition(new THREE.Vector3()).applyMatrix4(toMesh);
    // in the T pose each arm lies along mesh ±Z, starting at its shoulder joint
    const z0 = { R: meshPos(bones.RightArm).z, L: meshPos(bones.LeftArm).z };
    const stretch = (z) => {
      const s0 = z > 0 ? z0.R : z0.L;
      return (z - s0) * Math.sign(s0) > 0 ? s0 + (z - s0) * ARM_STRETCH : z;
    };
    for (let v = 0; v < pos.count; v += 1) {
      let armW = 0;
      for (let k = 0; k < 4; k += 1) if (armJoints.has(si.getComponent(v, k))) armW += sw.getComponent(v, k);
      if (armW < 0.05) continue;
      const z = pos.getZ(v);
      pos.setZ(v, z + (stretch(z) - z) * Math.min(1, armW * 1.4));
    }
    pos.needsUpdate = true;
    geo.computeBoundingBox();
    geo.computeBoundingSphere();
    for (const side of ['Right', 'Left']) {
      // targets first (moving the forearm also carries the hand along)
      const goals = ['ForeArm', 'Hand'].map((n) => {
        const m = meshPos(bones[`${side}${n}`]);
        m.z = stretch(m.z);
        return [bones[`${side}${n}`], m.applyMatrix4(skinned.matrixWorld)];
      });
      for (const [b, w] of goals) {
        b.parent.updateWorldMatrix(true, false);
        b.position.copy(b.parent.worldToLocal(w.clone()));
        b.updateMatrixWorld(true);
      }
    }
    skinned.skeleton.calculateInverses();
  }

  // ---- brand-new sleeves. The scan's sleeve is low-poly and still carries the old short-sleeve hem,
  //      which shows as a ledge across the upper arm. Cut it away below the shoulder cap and grow a
  //      smooth tailored sleeve in its place: skinned to the same arm bones, textured from a patch of
  //      plain jacket cloth in the same atlas, so it shares the body's material and colour exactly.
  if (profile.newSleeves) {
    character.updateMatrixWorld(true);
    const geo = skinned.geometry;
    const pos = geo.attributes.position;
    const names = skinned.skeleton.bones.map((b) => b.name.replace(/^mixamorig:?/, ''));
    const toMesh = new THREE.Matrix4().copy(skinned.matrixWorld).invert();
    const at = (b) => b.getWorldPosition(new THREE.Vector3()).applyMatrix4(toMesh);
    const cut = new Uint8Array(pos.count);
    const P = [];
    const UV = [];
    const SI = [];
    const SW = [];
    const IDX = [];
    const RINGS = 40;
    const SEG = 24;
    for (const side of ['Right', 'Left']) {
      const a = at(bones[`${side}Arm`]);
      const e = at(bones[`${side}ForeArm`]);
      const w = at(bones[`${side}Hand`]);
      const L1 = a.distanceTo(e);
      const L2 = e.distanceTo(w);
      const total = L1 + L2;
      const iArm = names.indexOf(`${side}Arm`);
      const iFore = names.indexOf(`${side}ForeArm`);
      const iSh = names.indexOf(`${side}Shoulder`);
      // 1) which scan vertices are sleeve (around the axis, below the shoulder cap)
      const q = new THREE.Vector3();
      const axis = (pt) => {
        let best = null;
        for (const [s0, s1, off, len] of [[a, e, 0, L1], [e, w, L1, L2]]) {
          const d = s1.clone().sub(s0);
          const t = THREE.MathUtils.clamp(q.subVectors(pt, s0).dot(d) / d.lengthSq(), 0, 1);
          const c = s0.clone().addScaledVector(d, t);
          const r = pt.distanceTo(c);
          if (!best || r < best.r) best = { r, u: (off + t * len) / total };
        }
        return best;
      };
      const pt = new THREE.Vector3();
      for (let v = 0; v < pos.count; v += 1) {
        pt.fromBufferAttribute(pos, v);
        const { r, u } = axis(pt);
        if (u >= 0.08 && r < 0.07) cut[v] = 1;
      }
      // 2) the new sleeve: rings along the bones, radius tapering shoulder > cuff, slightly elliptical
      const radius = (u) => 0.0265 + 0.0215 * (1 - u) ** 1.15;
      const base = P.length / 3;
      const up = new THREE.Vector3(0, 1, 0);
      const tU = e.clone().sub(a).normalize();
      const tF = w.clone().sub(e).normalize();
      const rings = [];
      const U0 = 0.03;
      // a rounded cap (like the top of the deltoid) closes the sleeve inside the shoulder: no open rim
      const CAP = 6;
      const r0 = radius(U0) * 1.06;
      const c0 = a.clone().lerp(e, (U0 * total) / L1);
      for (let k = 0; k < CAP; k += 1) {
        const ang = (Math.PI / 2) * (1 - k / CAP);
        rings.push({ c: c0.clone().addScaledVector(tU, -r0 * 0.75 * Math.sin(ang)), tan: tU, r: Math.max(r0 * Math.cos(ang), 1e-4), u: U0 });
      }
      for (let i = 0; i <= RINGS; i += 1) {
        const u = U0 + (0.965 - U0) * (i / RINGS);
        const sA = u * total;
        const c = sA <= L1 ? a.clone().lerp(e, sA / L1) : e.clone().lerp(w, (sA - L1) / L2);
        const k = smooth((sA - (L1 - 0.02)) / 0.04);   // tangent eased across the elbow: a round bend
        const bulge = 1 + 0.06 * (1 - smooth((u - U0) / 0.12)); // fuller at the shoulder, like a jacket
        rings.push({ c, tan: tU.clone().lerp(tF, k).normalize(), r: radius(u) * bulge, u });
      }
      for (const ring of rings) {
        const sA = ring.u * total;
        const n1 = up.clone().addScaledVector(ring.tan, -up.dot(ring.tan)).normalize();
        const n2 = new THREE.Vector3().crossVectors(ring.tan, n1);
        const fore = smooth((sA - (L1 - 0.03)) / 0.06);
        const sh = 0.78 * (1 - smooth((ring.u - U0) / 0.14)); // the cap stays with the shoulder, like a deltoid
        for (let j = 0; j <= SEG; j += 1) {
          const ang = (j / SEG) * Math.PI * 2;
          const x = ring.c.clone().addScaledVector(n1, Math.cos(ang) * ring.r * 1.04).addScaledVector(n2, Math.sin(ang) * ring.r * 0.96);
          P.push(x.x, x.y, x.z);
          UV.push(CLOTH_UV[0], CLOTH_UV[1]);
          SI.push(iArm, iFore, iSh, 0);
          SW.push((1 - fore) * (1 - sh), fore * (1 - sh), sh, 0);
        }
      }
      const ROWS = rings.length - 1;
      for (let i = 0; i < ROWS; i += 1) {
        for (let j = 0; j < SEG; j += 1) {
          const A = base + i * (SEG + 1) + j;
          const B = A + 1;
          const C = A + SEG + 1;
          const D = C + 1;
          IDX.push(A, C, B, B, C, D);
        }
      }
    }
    // remove the scan's sleeve triangles
    const tri = geo.index.array;
    const kept = [];
    for (let i = 0; i < tri.length; i += 3) {
      if (!(cut[tri[i]] && cut[tri[i + 1]] && cut[tri[i + 2]])) kept.push(tri[i], tri[i + 1], tri[i + 2]);
    }
    geo.setIndex(kept);
    const sg = new THREE.BufferGeometry();
    sg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    sg.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2));
    sg.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4));
    sg.setAttribute('skinWeight', new THREE.Float32BufferAttribute(SW, 4));
    sg.setIndex(IDX);
    sg.computeVertexNormals();
    const sleeves = new THREE.SkinnedMesh(sg, skinned.material);
    sleeves.name = 'doctor-sleeves';
    sleeves.castShadow = true;
    sleeves.receiveShadow = true;
    sleeves.frustumCulled = false;
    skinned.parent.add(sleeves);
    sleeves.position.copy(skinned.position);
    sleeves.quaternion.copy(skinned.quaternion);
    sleeves.scale.copy(skinned.scale);
    sleeves.updateMatrixWorld(true);
    sleeves.bind(skinned.skeleton, skinned.bindMatrix);
  }

  character.rotation.y = -Math.PI / 2; // the scan faces +X (turned only after the re-bind above)

  // ---- fit to 1.85 m, feet on the floor, head over the origin
  const bounds = new THREE.Box3().setFromObject(character);
  const size = bounds.getSize(new THREE.Vector3());
  const scale = profile.height / Math.max(size.y, 0.01);
  character.scale.setScalar(scale);
  character.position.set(0, -bounds.min.y * scale, 0);
  root.updateMatrixWorld(true);
  const headPos = bones.Head.getWorldPosition(new THREE.Vector3());
  character.position.x -= headPos.x;
  character.position.z -= headPos.z;
  root.updateMatrixWorld(true);

  const rest = new Map(skinned.skeleton.bones.map((b) => [b, b.quaternion.clone()]));
  const spineBindQ = bones.Spine2.getWorldQuaternion(new THREE.Quaternion());

  // ---- idle clip: keep its gentle sway of spine/legs/head, drop its stiff arms
  let mixer = null;
  const idleClip = gltf.animations.find((c) => c.name.toLowerCase() === 'idle') ?? gltf.animations[0];
  if (idleClip) {
    const clip = idleClip.clone();
    clip.tracks = clip.tracks.filter((track) => !(/(Left|Right)/.test(track.name) && ARM_BONES.some((b) => track.name.includes(b))));
    mixer = new THREE.AnimationMixer(character);
    mixer.clipAction(clip).setLoop(THREE.LoopRepeat, Infinity).play();
  }

  // ---- arms: lengths measured from the scan, new hands on the wrists
  const arms = {};
  for (const [name, sx, side] of [['R', -1, 'Right'], ['L', 1, 'Left']]) {
    const clav = bones[`${side}Shoulder`];
    const upper = bones[`${side}Arm`];
    const lower = bones[`${side}ForeArm`];
    const wrist = bones[`${side}Hand`];
    const p0 =upper.getWorldPosition(new THREE.Vector3());
    const p1 = lower.getWorldPosition(new THREE.Vector3());
    const p2 = wrist.getWorldPosition(new THREE.Vector3());
    const holder = new THREE.Group(); // undoes the scan's scale so the hand is built in metres
    holder.scale.setScalar(1 / wrist.getWorldScale(new THREE.Vector3()).x);
    wrist.add(holder);
    const h = buildHand(mats, sx);
    holder.add(h.hand);
    mesh(new THREE.CylinderGeometry(0.037, 0.036, 0.03, 24), mats.shirt, h.hand, { position: V(0, 0.006, 0) });
    mesh(new THREE.SphereGeometry(0.028, 16, 12), mats.skin, h.hand, { position: V(0, -0.008, 0), scale: [0.82, 1, 1.1] });
    arms[name] = { sx, clav, upper, lower, wrist, hand: h, L1: p0.distanceTo(p1), L2: p1.distanceTo(p2) };
  }

  /* ---------------- solver: pose → bones ----------------
   * The rig no longer decides anything: it receives a pose (doctor_pose.js angles,
   * produced by doctor_anim.js) and turns it into bone rotations. */
  const qChest = new THREE.Quaternion();
  const qInv = new THREE.Quaternion();
  const D = THREE.MathUtils.degToRad;

  function applyArm(arm, p) {
    const { sx } = arm;
    const side = sx < 0 ? 'R' : 'L';
    rot(arm.clav, AX.z, sx * D(p[`shrug${side}`]) * 0.6);
    bones.Spine2.getWorldQuaternion(qChest).multiply(_qb.copy(spineBindQ).invert());
    qInv.copy(qChest).invert();
    const fk = armFK(p, side);
    const s = arm.upper.getWorldPosition(new THREE.Vector3());
    const upperW = fk.upper.clone().applyQuaternion(qChest);
    const foreFK = fk.fore.clone().applyQuaternion(qChest);
    let elbow = s.clone().addScaledVector(upperW, arm.L1);
    let wrist = elbow.clone().addScaledVector(foreFK, arm.L2);
    // safety net: a hand that would end up inside the body is moved to its surface (2-bone IK)
    const reach = (arm.L1 + arm.L2) / POSE_REACH;
    const toPose = (w) => w.clone().sub(s).applyQuaternion(qInv).divideScalar(reach).add(POSE_SHOULDER(sx));
    const toWorld = (q) => q.clone().sub(POSE_SHOULDER(sx)).multiplyScalar(reach).applyQuaternion(qChest).add(s);
    const wp = toPose(wrist);
    const before = wp.clone();
    keepOutOfTorso(wp, sx < 0 ? 0.1 : 0.085);
    if (wp.distanceToSquared(before) > 1e-6) {
      const ik = twoBone(s, arm.L1, arm.L2, toWorld(wp), elbow.clone().sub(s));
      elbow = ik.elbow;
      wrist = ik.wrist;
    }
    // ...and an elbow pressed into his side swings out a little (same wrist, elbow bent outward)
    const ep = toPose(elbow);
    const eBefore = ep.clone();
    keepOutOfTorso(ep, 0.05);
    if (ep.distanceToSquared(eBefore) > 1e-6) {
      const out = new THREE.Vector3(sx, 0, 0).applyQuaternion(qChest);
      const pole = elbow.clone().sub(s).addScaledVector(out, 0.25 + 4 * ep.distanceTo(eBefore));
      const ik = twoBone(s, arm.L1, arm.L2, wrist, pole);
      elbow = ik.elbow;
      wrist = ik.wrist;
    }
    aim(arm.upper, arm.lower, elbow);
    aim(arm.lower, arm.wrist, wrist);
    // hand: its FK frame, turned along if the safety net bent the forearm differently
    const foreW = wrist.clone().sub(elbow).normalize();
    const hq = qChest.clone().multiply(fk.hand);
    hq.premultiply(new THREE.Quaternion().setFromUnitVectors(foreFK, foreW));
    setWorldQuat(arm.hand.hand, hq);
    setFingers(arm.hand, p[`curl${side}`], p[`index${side}`], p[`thumb${side}`]);
  }

  /** s = { pose: full pose (doctor_pose.js), gaze: Vector2 (-1..1, + = his left / up) } */
  function update(s) {
    const p = clampPose(s.pose);
    rest.forEach((q, b) => b.quaternion.copy(q));
    const gx = s.gaze?.x || 0;
    const gy = s.gaze?.y || 0;
    const yaw = D(p.headYaw + gx * 32);
    const pitch = D(p.headPitch - gy * 13);
    // world axes (he faces +Z): +X rotation = forward / down, +Y = toward his left, −Z = toward his left side
    rot(bones.Hips, AX.z, -D(p.hip) * 0.5);
    rot(bones.Spine, AX.z, -D(p.lean));
    rot(bones.Spine, AX.x, D(p.bend) * 0.4);
    rot(bones.Spine2, AX.x, D(p.bend) * 0.6);
    rot(bones.Spine2, AX.y, D(p.twist + gx * 5));
    rot(bones.Neck, AX.y, yaw * 0.35);
    rot(bones.Head, AX.y, yaw * 0.65);
    rot(bones.Neck, AX.x, pitch * 0.3);
    rot(bones.Head, AX.x, pitch * 0.7);
    rot(bones.Head, AX.z, -D(p.headTilt));
    applyArm(arms.R, p);
    applyArm(arms.L, p);
  }

  return { root, head: bones.Head, bones, arms, update };
}

export { keepOutOfTorso as _keepOut, twoBone as _twoBone };
