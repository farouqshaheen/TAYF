# المشتبهين الأربعة: برومبتات جاهزة للنسخ

نفس طريقة الدكتور: صورة ← Tripo ← موديل 3D مع هيكل عظمي ← بركّبه على نظام الحركة.

## الطريقة

1. انسخ برومبت الشخصية كامل (الجزء العام + جزء الشخصية) وحطّه بأي مولّد صور مجاني
   (تطبيق Gemini، ChatGPT، Copilot…)، أو مباشرة بـ **Tripo → Text to 3D** بدون صورة.
2. بـ Tripo: ولّد الموديل من الصورة (Image to 3D)، بعدين **Auto Rig** (هيكل Mixamo / humanoid)،
   وصدّر **GLB** مع الهيكل.
3. حط الملفات بـ `assets/characters/models/` بهالأسماء: `rami.glb`، `abu_salim.glb`، `walid.glb`، `firas.glb`.

> نصيحة: إذا الصورة طلعت والإيدين ملزوقين بالجسم أو ماسكين إشي، أعد التوليد. Tripo بيحب الوقفة
> المفتوحة (A-pose) والإيدين فاضيين، والخلفية سادة.

---

## الجزء العام (حطّه بأول كل برومبت)

```
Full-body character reference for an image-to-3D model generator. ONE person only, standing straight,
facing the camera, front view, relaxed A-pose with the arms slightly away from the body and the hands
open and empty, feet slightly apart, whole body visible from head to shoes with space around it.
Plain flat light-grey background, soft even studio lighting, no floor shadow, no props, no text, no logo,
no watermark. Realistic 3D-scanned game character, the same look as a photogrammetry scan of a real
person: realistic human face with normal-sized eyes (not cartoon, not Pixar, not anime), realistic adult
body proportions and head size, matte fabric and skin textures, natural muted colours, photographic
studio look. Middle-Eastern (Jordanian) man. Vertical 3:4 framing.
```

> نفس عيلة الدكتور محمد رسمي: موديله مسح واقعي ومركّب عليه هيكل من Tripo. عشان هيك الأربعة لازم
> يطلعوا واقعيين (مش كرتون)، ويمرّوا بنفس الطريق: صورة ← Tripo ← Auto Rig ← GLB ← نفس نظام الوضعيات
> والحركات تبع Oni (`doctor_pose.js` / `doctor_anim.js`).

## رامي: طالب الصف الأخير

> النسخة الأولى (هودي) طلع وجهها مخربط: المولّد حوّل الهودي لقشرة حوالين الراس. هاي النسخة بدون هودي.

```
Rami, a 20-year-old university student, the kind who sits in the back row. Slim build, short neat black
hair with a soft fade on the sides, close-trimmed light stubble, clear well-lit face with a relaxed, slightly
cheeky half smile, looking straight into the camera. Plain dark charcoal crew-neck sweatshirt (no hood,
round collar), big over-ear wireless headphones resting around his neck, slim dark jeans, white sneakers.
Bare empty open hands. Violet details on the headphones.
```

## أبو سليم: فني الصيانة

```
Abu Salim, a 55-year-old university maintenance technician. Sturdy build with a small belly, short grey
hair, thick grey moustache, warm tired face. Navy-blue technician coverall work uniform with reflective
strips on the legs and chest, a tool belt with a screwdriver and pliers in its pockets, a small name badge
on the chest, heavy black work boots. Royal-blue accents.
```

## وليد: مسؤول الأنشطة الطلابية

```
Walid, a 32-year-old student-activities officer at the university, organised and energetic. Neat short
black hair, trimmed beard, friendly confident smile. Smart formal look: well-fitted mustard-yellow blazer
over a white shirt, a university staff lanyard with an ID card around his neck, dark grey trousers,
brown leather shoes. Warm yellow accents.
```

## م. فراس: مقاول الإنشاءات

```
Engineer Firas, a 40-year-old construction contractor and site engineer. Strong build, short dark hair
with grey at the temples, short beard, serious focused look. White hard hat, high-visibility orange
safety vest over a light-grey work shirt with rolled sleeves, a pencil in the vest pocket, khaki cargo
work trousers, brown steel-toe safety boots. Safety-orange and grey accents.
```

---

## إذا فعّلت الدفع على مفتاح Gemini

الأداة جاهزة وبتولّد الأربع صور لحالها (بتكلّف تقريباً سنتات قليلة للصورة):

```
python tools/generate_suspect_refs.py
```

الصور بتنحفظ بـ `assets/characters/refs/`.

---

## الطريقة المجانية الآلية (نفس طريقة الدكتور)

الدكتور انعمل هيك: صورة ← مولّد 3D (Tripo) ← هيكل Mixamo بـ 23 عظمة ← GLB طوله 1.0 ووجهه لـ +X.
المشتبهين بيمرّوا بنفس الطريق بأدوات مجانية:

```
python tools/generate_suspect_refs.py rami          # الصورة (FLUX على Hugging Face)
python tools/build_suspect_3d.py rami               # TRELLIS ← موديل 3D، بعدين Blender ← نفس الـ 23 عظمة
copy assets\characters\models\rami.glb static\doctor_character\assets\characters\ 
python tools/render_character_portraits.py rami     # صور PNG من عارض الدكتور نفسه
```

- `tools/blender_rig_suspect.py`: بيشيل أرضية المولّد، بيوجّه الموديل زي الدكتور، بيحط العظام من مقاطع الجسم،
  وبيوزّع الأوزان على طول كل طرف (الكم السميك بيضل مع الساعد).
- `web/doctor_character_viewer/src/characters.js`: بروفايل لكل شخصية (طول، لون بشرة، لون الكم). الحركة نفسها
  للكل: `doctor_pose.js` و`doctor_anim.js`، والإيدين الجديدة من `doctor_rig.js`. للمعاينة: `?character=rami`.
- الصور: `static/characters/<key>_bust.png` (ملف التحقيق والنتيجة) و`<key>_full.png` (فيلم السجن).
  أي مشتبه ما إله صورة لسّا بيضل بالإيموجي تبعه.
- الحد المجاني لـ Hugging Face (ZeroGPU) تقريباً موديلين باليوم؛ التوكن بـ `~/.cache/tayf/hf-token.txt`.
