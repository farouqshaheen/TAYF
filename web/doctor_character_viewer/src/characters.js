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
    // Microsoft Rocketbox Male_Adult_17 (MIT), converted by tools/convert_rocketbox.py
    key: 'rami',
    name: 'رامي',
    model: 'characters/rami.glb',
    height: 1.78,
    headScale: 1,
    skin: 0x7d5136,          // matched to his face texture (Rocketbox Male_Adult_17)
    cuff: 0x1d2a6e,          // the hoodie's blue cuff
    badge: null,
    matte: true,             // the generated model's material is not metal
    shoulderBlend: false,    // its weights (tools/blender_rig_suspect.py) already move the shoulder with the arm
    sleeveSmooth: false,
    armStretch: 1,
    newSleeves: false,
  },
  abu_salim: {
    // Microsoft Rocketbox Construction_Male_02 (MIT), hard hat removed, grey hair and moustache painted on
    key: 'abu_salim',
    name: 'أبو سليم',
    model: 'characters/abu_salim.glb',
    height: 1.72,
    headScale: 1,
    skin: 0x8f5c3e,          // matched to his (warmed) face texture
    cuff: 0x1e4c9c,          // the blue work jacket's cuff
    badge: null,
    matte: true,             // the generated model's material is not metal
    shoulderBlend: false,
    sleeveSmooth: false,
    armStretch: 1,
    newSleeves: false,
  },
  walid: {
    // Microsoft Rocketbox Business_Male_05 (MIT), blazer recoloured mustard (tools/convert_rocketbox.py --mustard-blazer)
    key: 'walid',
    name: 'وليد',
    model: 'characters/walid.glb',
    height: 1.8,
    headScale: 1,
    skin: 0x74492e,          // matched to his face texture
    cuff: 0xeeeeee,          // the white shirt cuff under the blazer
    badge: null,
    matte: true,             // the generated model's material is not metal
    shoulderBlend: false,
    sleeveSmooth: false,
    armStretch: 1,
    newSleeves: false,
  },
  firas: {
    // Microsoft Rocketbox Construction_Male_07 (MIT), converted by tools/convert_rocketbox.py
    key: 'firas',
    name: 'م. فراس',
    model: 'characters/firas.glb',
    height: 1.82,
    headScale: 1,
    skin: 0x7f4a2e,          // matched to his face texture
    cuff: 0x1f4f9a,          // the blue work shirt under the safety vest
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
