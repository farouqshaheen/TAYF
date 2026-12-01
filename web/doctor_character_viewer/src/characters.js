/* Every character in the game is built the same way as Dr. Mohammad: an image-to-3D model with the same
 * 23 Mixamo bones (tools/build_suspect_3d.py), turned into a figure by buildCharacter() in doctor_rig.js,
 * and moved by the same Oni-style pose library and clips (doctor_pose.js / doctor_anim.js).
 * A profile only says what is different about one model: its height, colours, and which repairs its
 * scan needs. Nothing in here changes how anyone moves. */

export const PROFILES = {
  doctor: {
    key: 'doctor',
    name: 'د. محمد رسمي',
    model: 'doctor_mohammad_suit.glb',
    height: 1.85,
    headScale: 0.93,
    skin: 0xc9855f,
    cuff: 0xeef1f5,          // white shirt cuff under the jacket sleeve
    // repairs for the doctor's scan (its old uniform): see doctor_rig.js
    badge: [0.085, 0.728, -0.028],
    shoulderBlend: true,
    sleeveSmooth: true,
    armStretch: 1.45,
    newSleeves: true,
  },
  rami: {
    key: 'rami',
    name: 'رامي',
    model: 'characters/rami.glb',
    height: 1.78,
    headScale: 1,
    skin: 0xc8916c,
    cuff: 0x2b2b31,          // the hoodie's ribbed cuff
    badge: null,
    matte: true,             // the generated model's material is not metal
    shoulderBlend: false,    // its weights (tools/blender_rig_suspect.py) already move the shoulder with the arm
    sleeveSmooth: false,
    armStretch: 1,
    newSleeves: false,
  },
  abu_salim: {
    key: 'abu_salim',
    name: 'أبو سليم',
    model: 'characters/abu_salim.glb',
    height: 1.72,
    headScale: 1,
    skin: 0xb98563,
    cuff: 0x1f2a44,          // navy coverall cuff
    badge: null,
    matte: true,             // the generated model's material is not metal
    shoulderBlend: false,
    sleeveSmooth: false,
    armStretch: 1,
    newSleeves: false,
  },
  walid: {
    key: 'walid',
    name: 'وليد',
    model: 'characters/walid.glb',
    height: 1.8,
    headScale: 1,
    skin: 0xc28d68,
    cuff: 0xd9a21b,          // mustard blazer cuff
    badge: null,
    matte: true,             // the generated model's material is not metal
    shoulderBlend: false,
    sleeveSmooth: false,
    armStretch: 1,
    newSleeves: false,
  },
  firas: {
    key: 'firas',
    name: 'م. فراس',
    model: 'characters/firas.glb',
    height: 1.82,
    headScale: 1,
    skin: 0xb5825f,
    cuff: 0x9aa7b4,          // rolled grey work shirt
    badge: null,
    matte: true,             // the generated model's material is not metal
    shoulderBlend: false,
    sleeveSmooth: false,
    armStretch: 1,
    newSleeves: false,
  },
};

export function profileFor(key) {
  return PROFILES[key] || PROFILES.doctor;
}
