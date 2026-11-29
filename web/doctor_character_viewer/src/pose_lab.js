/* =====================================================================
 * Pose lab — open the viewer with ?lab=1
 *
 * Like the Oni preview page: a slider for every joint, any named pose to
 * start from, a button for every clip, and the current pose as code to
 * paste into src/doctor_anim.js.
 * ===================================================================== */
import { pose, mirrorPose, poseToCode, LIMITS, HANDS, BODY_JOINTS, ARM_JOINTS } from './doctor_pose.js';

const LABELS = {
  bend: 'انحناء للأمام', twist: 'لف الصدر', lean: 'ميلان جانبي', hip: 'نقل الوزن',
  headYaw: 'لف الراس', headPitch: 'نزول الراس', headTilt: 'ميلان الراس',
  shrug: 'رفع الكتف', shoulder: 'الذراع لبرّا', front: 'الذراع لقدّام', twist_arm: 'لف الذراع',
  elbow: 'ثني الكوع', turn: 'لف الكف', wrist: 'ثني الرسغ', curl: 'ثني الأصابع', index: 'السبابة', thumb: 'الإبهام',
};

export function mountPoseLab(host, { POSES, CLIPS, setPose, play }) {
  let current = pose(POSES.rest);
  const panel = document.createElement('aside');
  panel.id = 'pose-lab';
  panel.innerHTML = `
    <style>
      #pose-lab { position: fixed; z-index: 50; top: 8px; left: 8px; bottom: 8px; width: 290px; overflow: auto;
        padding: 10px 12px; border-radius: 12px; background: rgba(6, 13, 22, .93); border: 1px solid rgba(61, 219, 196, .3);
        color: #cfe7ef; font: 12px/1.4 "IBM Plex Sans Arabic", system-ui, sans-serif; direction: rtl; }
      #pose-lab h3 { margin: 10px 0 4px; color: #f2c46d; font-size: 12.5px; }
      #pose-lab .row { display: grid; grid-template-columns: 82px 1fr 34px; gap: 6px; align-items: center; margin: 2px 0; }
      #pose-lab input[type=range] { width: 100%; accent-color: #3ddbc4; }
      #pose-lab .val { text-align: left; font-variant-numeric: tabular-nums; color: #9bb5c4; }
      #pose-lab select, #pose-lab button { font: inherit; color: #e6fffb; background: rgba(61, 219, 196, .12);
        border: 1px solid rgba(61, 219, 196, .35); border-radius: 8px; padding: 3px 7px; cursor: pointer; }
      #pose-lab .clips { display: flex; flex-wrap: wrap; gap: 4px; }
      #pose-lab textarea { width: 100%; height: 86px; direction: ltr; font: 10.5px/1.4 ui-monospace, monospace;
        color: #d6fffa; background: #050b13; border: 1px solid rgba(61, 219, 196, .25); border-radius: 8px; }
    </style>
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
      <strong style="color:#f2c46d">مختبر الوضعيات</strong>
      <select data-role="pose"></select>
      <button data-role="mirror">عكس</button>
      <button data-role="live">رجوع للحركة</button>
    </div>
    <h3>الحركات</h3><div class="clips" data-role="clips"></div>
    <div data-role="sliders"></div>
    <h3>الوضعية ككود</h3>
    <textarea data-role="code" readonly></textarea>
    <button data-role="copy">نسخ</button>`;
  host.append(panel);
  const $ = (r) => panel.querySelector(`[data-role=${r}]`);

  const select = $('pose');
  for (const name of Object.keys(POSES)) select.add(new Option(name, name));
  select.addEventListener('change', () => { current = pose(POSES[select.value]); refresh(); push(); });

  for (const name of Object.keys(CLIPS)) {
    if (name === 'idle' || name === 'talk') continue;
    const b = document.createElement('button');
    b.textContent = name;
    b.addEventListener('click', () => play(name));
    $('clips').append(b);
  }
  $('mirror').addEventListener('click', () => { current = mirrorPose(current); refresh(); push(); });
  $('live').addEventListener('click', () => setPose(null));
  $('copy').addEventListener('click', () => navigator.clipboard?.writeText($('code').value));

  const inputs = {};
  const sliders = $('sliders');
  const group = (title, keys) => {
    const h = document.createElement('h3');
    h.textContent = title;
    sliders.append(h);
    for (const { key, label, min, max, step } of keys) {
      const row = document.createElement('label');
      row.className = 'row';
      row.innerHTML = `<span>${label}</span><input type="range" min="${min}" max="${max}" step="${step}"><span class="val"></span>`;
      const input = row.querySelector('input');
      input.addEventListener('input', () => { current = { ...current, [key]: Number(input.value) }; row.querySelector('.val').textContent = input.value; push(); });
      inputs[key] = { input, val: row.querySelector('.val') };
      sliders.append(row);
    }
  };
  group('الجسم والراس', BODY_JOINTS.map((k) => ({ key: k, label: LABELS[k], min: LIMITS[k][0], max: LIMITS[k][1], step: 1 })));
  for (const [side, title] of [['R', 'الإيد اليمين'], ['L', 'الإيد الشمال']]) {
    const keys = ARM_JOINTS.map((j) => {
      const lim = LIMITS[j === 'twist' ? 'twist_arm' : j];
      return { key: `${j}${side}`, label: LABELS[j === 'twist' ? 'twist_arm' : j], min: lim[0], max: lim[1], step: 1 };
    });
    for (const f of ['curl', 'index', 'thumb']) keys.push({ key: `${f}${side}`, label: LABELS[f], min: 0, max: 1, step: 0.01 });
    group(title, keys);
    const shapes = document.createElement('div');
    shapes.className = 'clips';
    for (const shape of Object.keys(HANDS)) {
      const b = document.createElement('button');
      b.textContent = shape;
      b.addEventListener('click', () => { current = { ...current, ...pose({ [`hand${side}`]: shape }) && Object.fromEntries(Object.entries(HANDS[shape]).map(([f, v]) => [`${f}${side}`, v])) }; refresh(); push(); });
      shapes.append(b);
    }
    sliders.append(shapes);
  }

  function refresh() {
    for (const [k, { input, val }] of Object.entries(inputs)) {
      input.value = current[k];
      val.textContent = Math.round(current[k] * 100) / 100;
    }
  }
  function push() {
    setPose({ ...current });
    $('code').value = poseToCode(current);
  }
  refresh();
  push();
}
