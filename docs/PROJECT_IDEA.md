# TAYF (طيف) — Wireless Signal Forensics Lab
### مختبر التحقيق الجنائي في الإشارات اللاسلكية

| | |
|---|---|
| **Student** | Farouq Waleed Farouq Shaheen — فاروق وليد فاروق شاهين |
| **Student ID** | 202401418 |
| **Course** | Wireless Networks (1506348) — Zarqa University, Faculty of IT (Cybersecurity) |
| **Tools** | Python (NumPy / SciPy / Pandas / Plotly) · Streamlit · Three.js (3D mentor) |

---

## TAYF: Diagnosing *why* a Wireless Link Failed (Python, Medium)

**Project positioning:** Most link simulations stop at "the SNR dropped". TAYF goes one step further and treats a degraded wireless link as a **crime scene**: it simulates a healthy link, injects one of four physical impairments, records the measurements *before* and *during* the incident, and then a transparent rule-based engine works out **which impairment caused the failure** — with the evidence that supports the verdict. It is the step from "plotting a channel" to "debugging a real link".

**The four suspects (course Chapter 3):**
1. **🌑 Al-Ghayeb — Path Loss:** the receiver moves away; received power falls following FSPL.
2. **👻 Al-Shabah — Interference:** the noise/interference floor rises; SNR collapses while RSSI stays almost unchanged.
3. **⚡ Al-Murtajif — Fast Fading:** multipath makes RSSI fluctuate quickly around its mean (large detrended σ).
4. **🌫️ Al-Thill — Slow Fading / Shadowing:** an obstacle makes the mean RSSI drop gradually (negative slope).

**Implementation path:** The physics layer implements λ = c/f, FSPL(dB) = 32.44 + 20log₁₀(f_MHz) + 20log₁₀(d_km), the link budget Pr = Pt + Gt + Gr − L, SNR = Pr − N, a packet-loss model driven by SNR, and QPSK BER = Q(√(2·SNR)). A seeded generator produces 20 baseline steps + 30 incident steps (13 measurement columns: RSSI, SNR, noise, path loss, packet loss …). The analysis layer compares the two phases (mean deltas, standard-deviation ratios, linear-fit slope, detrended fluctuation) and turns each observation into a weighted piece of evidence (strength 1–3). The diagnosis engine sums the evidence per suspect and returns a ranked verdict with an evidence-match score. If no evidence exists, it reports a **healthy link** instead of accusing anyone. The Streamlit front-end shows the investigation interactively, and a 3D animated mentor (Dr. Mohammad Rasmi) guides the student through "Case 001" and announces the verdict with voice.

**Suggested experiments:** (1) Run each suspect at 100 % severity and confirm the engine names it correctly; (2) sweep severity 0→100 % and find the point where each suspect becomes detectable; (3) compare 900 MHz vs 2.4 GHz vs 5.8 GHz at the same distance to observe the FSPL difference; (4) move along the time slider and watch RSSI vs SNR separate for interference but move together for path loss; (5) inspect the QPSK constellation and BER-curve position before and during the incident.

**Measurable deliverables:** (1) RSSI/SNR time-series ("heartbeat") with the incident window highlighted; (2) 2D/3D coverage heat-map for RSSI and SNR; (3) QPSK constellation before vs during the incident + BER curve with the link's operating point; (4) evidence board: before/after comparison table, ranked suspects, radar "fingerprint"; (5) downloadable case report (TXT) and full measurement log (CSV); (6) automated tests proving each suspect is diagnosed correctly and that the same seed reproduces identical data.

**Difficulty and pitfalls:** Medium. The key is to understand *why* each impairment leaves a different fingerprint — interference lowers SNR but not RSSI, path loss lowers both together, fast fading raises variance, and shadowing produces a slope — rather than just running the code. Pitfalls: confusing RSSI with SNR, using non-seeded randomness (results stop being reproducible), and over-claiming: the verdict is an evidence-match score on simulated data, not a measurement of a real network. TAYF never touches a real Wi-Fi network.

---

### الفكرة باختصار (عربي)
**طيف** نظام محاكاة وتحقيق جنائي تعليمي للروابط اللاسلكية: يحاكي رابطاً سليماً، ثم يحقن واحداً من أربعة أسباب فيزيائية لتدهور الإشارة (فقدان المسار، التداخل، التلاشي السريع، التلاشي البطيء)، ويسجّل القياسات قبل الحادث وأثناءه، ثم يقارن بينها بقواعد شفافة ليحدد **السبب الأرجح** مع الأدلة الداعمة. الواجهة تفاعلية بالكامل (Streamlit) ويرافق الطالب مشرف ثلاثي الأبعاد (د. محمد رسمي) يشرح القضية ويعلن الحكم بالصوت. كل البيانات محاكاة ولا يتصل النظام بأي شبكة حقيقية.
