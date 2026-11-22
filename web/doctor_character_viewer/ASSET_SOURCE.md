# مصدر نموذج المشرف

| العنصر | التفاصيل |
|---|---|
| الأصل | `assets/doctor_character/doctor_mohammad_web_character_package/public/assets/doctor_mohammad_web_character_idle.glb` (من أرشيف `doctor_mohammad_web_character_package.zip` في جذر المستودع) |
| المعالجة | `tools/build_doctor_suit.py` يعيد رسم النسيج: بدلة، قميص، ربطة عنق، منديل جيب، أساور، شعر رمادي، وتلطيف لون البشرة — بدون تعديل هندسة الوجه |
| الناتج في التطبيق | `static/doctor_character/assets/doctor_mohammad_suit.glb` (~2.5MB) |
| الحركة | مقطع `idle` الأصلي + طبقات برمجية في `src/main.js` |
| اتجاه الوجه الأصلي | `+X`؛ يدير العارض الجذر بمقدار `-π/2` |

لم يظهر ملف ترخيص منفصل ضمن الأرشيف، لذلك ينبغي التحقق من شروط الاستخدام قبل إعادة توزيع الأصل خارج المستودع.
