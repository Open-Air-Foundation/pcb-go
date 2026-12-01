# analog-discretes: buzzer, LED driver, สวิตช์ตัวเล็ก, วงอ่าน CO, stress และอุณหภูมิ (GO main 3.1)

ฉบับภาษาอังกฤษอยู่ที่ [`summary.md`](summary.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ

**แบบที่ใช้:** รุ่น 3.1, branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของบอร์ด `8c3e6696`, schematic หลัก `1039b1a5` ข้อมูลขาเข้าทั้งหมดมาจาก snapshot ของ commit นั้นแบบอ่านอย่างเดียว

## สรุป (หลัง review)

- **ต้องตัดสิน:** ความร้อนของบอร์ดตอนชาร์จ ในห้อง 45 °C การชาร์จ 2 A ทำให้บอร์ดอยู่ที่ 59-68 °C เกินช่วง absolute operating range ของ sensor ก๊าซ (55 °C) ไม่ใช่แค่เกินค่าแนะนำ 50 °C ให้วัดในกล่องที่ปิดฝาก่อน แล้วกำหนดลิมิตอุณหภูมิห้องตอนชาร์จ หรือให้ลดกระแสชาร์จเมื่อร้อน (ข้อ F4; ANA-TH-07, ANA-TH-08; review R-04: ประเมินต่ำไป SGP41 ออกนอกช่วง absolute); สีของ LED เขียว/น้ำเงินบนเครื่องที่ได้ LED Vf สูง: กำหนด Vf bin, ย้าย anode ไปรางที่ 3.7 V ขึ้นไป หรือยอมรับ (ข้อ F1, ANA-LED-02)
- **ตั้งใน GO firmware หรือ data flash ของ gauge:** ไม่มีข้อบังคับ ถ้าเลือกแก้เรื่องความร้อนด้วยการลดกระแสชาร์จ จะตั้งใน GO firmware (ESP32) (ข้อ F4)
- **วัดบนบอร์ดแรก:** อุณหภูมิของบอร์ดและ sensor ในกล่องที่ปิดฝาระหว่างชาร์จ 2 A (ข้อ F4); VCE ของ Q4 ตอน buzzer ดังที่ 3.21 V หรือหา datasheet ของ SS8050-G มาเก็บ (ข้อ F2, ANA-BZ-02); Vf ของ LED เขียว/น้ำเงิน 10 ตัว (ข้อ F1); กระแส peak ของ Q5 ระหว่าง refresh ePaper บนบอร์ด v2 (ANA-SW-05)
- **review เปลี่ยน:** ANA-BZ-06: ถอนแล้ว เพราะเอา rating 120 mA ที่เป็นค่าเฉลี่ยไปเทียบกับ peak ชั่วขณะ; ANA-LED-03: ถอนแล้ว เพราะ VSAT กำหนดไว้ที่ 20 mA แต่ LED ทำงานที่ 7.35 mA (review R-08 ลิมิตผิด)
- **review เปลี่ยน:** ANA-BZ-02: ให้เป็น GAP จนกว่าจะวัด เพราะ hFE 85 ของ Q4 เป็นค่าสมมติ ไม่มี datasheet ในมือ (review R-09 ผลที่ขึ้นกับโมเดล)
- **ไม่มีปัญหา:** กระแสเฉลี่ยของ buzzer และการขับของ IO8, กระแส LED และอุณหภูมิของ driver, headroom ของ LED แดง, อุณหภูมิ junction ทุกตัว (charger U5 สูงสุด 115 °C เทียบกับ 120 °C, N1), กระแส hold ของฟิวส์, ระดับสัญญาณของสวิตช์ตัวเล็ก และช่วงวัด ความละเอียด กับเวลาตอบสนองของวงอ่าน CO เมื่อประกอบ
- **นับหลัง review:** FAIL เหลือ 5 แถว (= 3 เรื่อง: สี LED, ANA-LED-02; ความร้อนตอนชาร์จ, ANA-TH-07/08 และ ANA-TH-15; leakage ของ CO, ANA-CO-10; ANA-TH-15 และ ANA-CO-10 นับเฉพาะเมื่อประกอบวงอ่าน CO), GAP 9 แถว ตัวเลขรวมด้านล่างเป็นของก่อน review

**Jumper:** JP1–JP8 เป็น `SolderJumper-3_P0.9mm_Bridged12` ทั้งหมด (pad 1-2 เชื่อมกัน) และ simulate ตามนั้น ไม่มีตัวไหนอยู่บนทางไฟของหัวข้อนี้ U20, LED, U6 และ gate ของ Q7 อยู่บน `+3.3V` ส่วนวงอ่าน CO อยู่บน `VDD_BAK`

**ไม่ได้ประกอบ:** วงอ่าน CO ทั้งวงเป็น DNP ได้แก่ U11, U22, U23, R69, R71–R73, C76, C77, C79–C81 ผล CO ทุกข้อจึง **เป็นผลสำหรับตอนที่ประกอบแล้ว**

**ผล:** `python3 $S/assert_check.py analog-discretes.json --blocks ../../blocks` ได้ 47 แถว คือ 8 FAIL, 0 WARN, 8 GAP, 0 PENDING, 31 PASS โดย `$S` คือโฟลเดอร์ `scripts/` ของ skill ee-review ตารางเต็มอยู่ใน `assert_check.txt`

## 1. simulate อะไร ด้วยโมเดลไหน และแต่ละโมเดลบอกอะไรไม่ได้

### Buzzer: `buzzer.cir`, `buzzer_worst.cir`, `buzzer_sweep.py` (162 corner)
- **โมเดล:** ngspice transient ที่ 2.7 kHz, duty ครึ่งหนึ่ง (HYG-8503A หน้า 2)
- **ขด:** R 16 ± 3 Ω (หน้า 2) อนุกรมกับ `L_coil` datasheet ไม่ได้ให้ค่า inductance จึงสมมติ L ไว้ที่ 200 µH แล้ว sweep ตั้งแต่ 50 µH ถึง 1 mH
- **Q4 และ D6:** ใช้โมเดล Gummel-Poon และ Schottky แบบทั่วไป เพราะไม่มี datasheet ในมือ ส่วน hFE sweep ที่ 85, 160 และ 300 (สมมติ)
- **IO8:** แหล่งจ่ายที่แรงดันรางต่อผ่าน 16.5 Ω คิดจาก IOH 40 mA ที่ VOH ≥ 2.64 V (ESP32-C5-MINI-1 v1.4 Table 6-3 หน้า 32) ที่ corner แย่สุดตั้งไว้ที่ค่าต่ำสุด 0.8 × VDD
- **+3.3V:** 3.21, 3.308 และ 3.41 V (R-V3-13 ยกไฟขาออก U8 เป็น 3.31 V พร้อม budget ของ +3.3V) เป็น ideal source
- **บอกไม่ได้:**
  - back-EMF ของ diaphragm
  - hFE จริงของ SS8050 ที่ 0.25 A รวมทั้ง VCEO และ storage time
  - droop ของราง ซึ่งเป็นงานของ pdn-3v3

### LED: `led_headroom.py`
- **โมเดลของ driver:** I = I_set·(1 − e^(−3·VOUT/VSAT)) กระแสลดลง 5 % ที่ VSAT ตรงกับที่ SLVSEH1B หน้า 8 นิยาม VSAT ไว้: typical 0.25 V สูงสุด 0.35 V ที่ 20 mA ส่วน Fig 7 (หน้า 10) แสดงว่าที่ 5–10 mA จุดหักไม่สูงกว่านี้
- **โมเดลของ LED:** กราฟ I-V แบบ typical ที่อ่านจากรูปของ Tongjia (แดง หน้า 4, เขียวและน้ำเงิน หน้า 5/6) เลื่อนไปที่ bin Vf ต่ำสุดและสูงสุดของหน้า 3
- **แรงดัน anode:** 3.16 (TX dip, R-V3-13), 3.21, 3.308 และ 3.41 V หักแรงดันตกในทองแดง 4.8 mV (DC solver บน board dump)
- **บอกไม่ได้:**
  - temperature coefficient ของ Vf (เส้น +70 mV ที่สมมติไว้แทนกรณีอุณหภูมิต่ำ)
  - รูปร่างจริงของกราฟ LED ใน bin สูงสุดที่กระแสต่ำกว่า 20 mA

### ความร้อน: `parts_budget.py` (ย้ายมา)
- **จุดทำงาน:** เหมือนในการตรวจของ 3.0
- **ทองแดง:** จาก power-path solver ของ 2026-11-24 (`pp_run.py`) ที่รันบนบอร์ดนี้ ตอนชาร์จ 0.178 W ตอนใช้แบตเตอรี่ 0.036 W ทองแดงฝั่งแบตเตอรี่ 22 mΩ
- **Junction:** TJ = Ta + P·RthJA โดยใช้ RthJA และลิมิตของแต่ละตัวจากหน้าใน datasheet ของตัวนั้น
- **อุณหภูมิบอร์ดที่เพิ่มขึ้นเฉลี่ย:** heat / (h·2·36.8 cm²) โดย h ตั้งแต่ 16 (รวมการแผ่รังสี) ลงไปถึง 10 W/m²K (convection อย่างเดียว)
- **อุณหภูมิห้อง (ambient):**
  - 45 °C ตอนชาร์จ (ลิมิตการชาร์จของเซลล์) และ 50 °C ตอนใช้แบตเตอรี่ (ลิมิตของ SGP41) ทั้งสองค่ามาจาก SPEC-SHEET.md §11
  - ผลที่ 60 °C พิมพ์ไว้ดู sensitivity
  - อุณหภูมิบอร์ดคืออุณหภูมิห้องบวกอุณหภูมิบอร์ดที่เพิ่มขึ้นเฉลี่ย
- **บอกไม่ได้:**
  - ความต่างระหว่าง RthJA ตาม JEDEC กับบอร์ดนี้
  - hot spot
  - ผลของกล่อง

### วงอ่าน CO: `afe_sim.py` (ย้ายมา), `co_afe.cir`, `co_we_clearance.py`
- **แอมป์:** TIA แบบ behavioural, single pole, GBW 100 kHz (สมมติ)
- **Zero:** 0.2·VDD มี mismatch 1.7 % เทียบกับ R72/R73 (R-V3-24 filter และ zero ที่ AIN3 ของวงอ่าน CO: ±11 mV)
- **Sensor:** Cdl + Rs, sweep ตั้งแต่ 10 µF ถึง 10 mF ส่วน RE มี A1 แบบอุดมคติคุมไว้
- **ไฟเลี้ยง:** VDD_BAK = U9 2.8 V ถ้า Pack+ ตก แรงดันที่ตกจะมาถึงรางนี้โดยลดทอนลง 55 dB (SBVS277C หน้า 6) หรือ 30 dB (สมมติไว้สำหรับขอบเร็ว)
- **Noise:** 3.4 µVpp ที่ sensor เป็นค่าที่สคริปต์ของ 2026-11-10 เอามาจาก SNIS163B (ไม่มีในมือ)
- **Leakage:**
  - ทองแดงที่ใกล้ฝั่ง WE ที่สุด หาจาก board dump ด้วย shapely
  - สมมติความต้านทานผิวคร่อมช่องว่างไว้ที่ 1–100 GΩ
- **บอกไม่ได้:**
  - loop ของ A1 เอง
  - noise จริงของ LMP91002
  - capacitance ของ sensor
  - ความต้านทานผิวจริง ซึ่งขึ้นกับการล้างบอร์ดและความชื้น

## 2. ผล

**คำในไฟล์นี้**
- **ผล:** จาก simulation หรือการคำนวณ ไม่ใช่ค่าที่วัดจากบอร์ด
- **corner:** ทุกความคลาดเคลื่อนเอียงไปทางแย่พร้อมกัน
- **headroom:** แรงดันที่เหลือที่ขา output ของ LP5036 คือรางลบ Vf ของ LED ลบแรงดันตกบนสาย cathode driver ต้องได้อย่างน้อย VSAT จึงจะจ่ายกระแสได้เต็มค่าที่ตั้ง
- **VSAT:** แรงดันขา output ของ LP5036 ที่กระแสต่ำกว่าค่าที่ตั้ง 5 % สูงสุด 0.35 V ที่ 20 mA
- **Vf bin:** การคัดเกรด LED ตาม forward voltage ของผู้ผลิต bin ที่ Vf สูงสุดคือ Vf สูงสุดที่ datasheet ของ LED ยอมให้
- **hFE / forced beta:** อัตราขยายกระแสของ transistor / อัตราส่วน IC:IB ที่วงจรบังคับ transistor จะ saturate เมื่อ forced beta ต่ำกว่า hFE มาก ๆ
- **TX dip:** +3.3V ที่ตกลงตอน Wi-Fi ส่ง
- **TREG:** จุด thermal regulation ของ charger (120 °C) ร้อนเกินนี้ charger จะลดกระแสลง
- **RthJA:** thermal resistance จาก junction ถึงอากาศรอบตัว
- **"ambient" ใน ANA-TH-06 ถึง ANA-TH-15:** อุณหภูมิบอร์ดรอบชิ้นส่วน คือห้อง 45 °C บวกอุณหภูมิบอร์ดที่เพิ่มขึ้นเฉลี่ยตอนชาร์จ
- **WE, VREF:** working electrode ของ sensor CO และขา reference ของแอมป์ที่อยู่บน VDD_BAK
- **ppm (CO):** ส่วนในล้านส่วนของคาร์บอนมอนอกไซด์ 0.1 ppm คือความละเอียดของ ES1 **t90:** เวลาที่ขึ้นถึง 90 % ของ step
- **PSRR:** LDO กันแรงดันไฟเลี้ยงที่ตกไม่ให้ไปถึงขาออกได้แค่ไหน
- **ตัวเลขเปล่าเทียบกับ "≤ 1" (เฉพาะแถว PASS):** ค่าด้านหนึ่งของการตรวจหารด้วยอีกด้าน เช่น 0.86 ของ ANA-TH-10 หมายถึง 86 % ของกระแส hold ของฟิวส์
- **[ ]:** ต่ำสุดถึงสูงสุดเมื่อคิดความคลาดเคลื่อนทั้งหมด

**ชิ้นส่วนในไฟล์นี้**
- U5 BQ25628 (BQ25628RYKR, datasheet SLUSEG4C): charger ของแบต การสูญเสียของมันทำให้บอร์ดร้อนตอนชาร์จ
- U8 TPS63802 (TPS63802DLAR, SLVSEU9D): ตัวแปลงไฟ buck-boost ที่ทำ +3.3V
- U19 LM66200 (LM66200DRLR, SLVSG04): สวิตช์เลือกไฟระหว่างแบตกับ USB ก่อนเข้า U8
- U9 TPS7A0228 (TPS7A0228DQNR, datasheet TPS7A02 SBVS277C): LDO 2.8 V ที่ทำ VDD_BAK และเลี้ยงวงอ่าน CO เมื่อประกอบ
- U20 LP5036 (SLVSEH1B): LED driver ของ LED RGB สี่ตัว; LED1–LED4 TJ-S1608SW6TDSLCCYRGB-A5 (Tongjia): LED RGB; R49 10K ตั้งกระแสของ LED
- U6 HYG-8503A: buzzer แบบแม่เหล็ก; Q4 SS8050-G: transistor NPN ที่ขับ buzzer; R23 1K: ตัวต้านทาน base ของ Q4; D6 PMEG3005EL: diode ให้กระแสขดไหลตอนปิด
- U4 ESP32-C5-MINI-1: โมดูลหลัก IO8 ขับ buzzer ส่วน IO5 ขับ QON ของ charger
- Q1 SIA445EDJ: P-MOSFET ที่ต่อ PMID ไป +5V ให้ sensor ฝุ่น SPS30; Q2 ZVN4106F (ZVN4106FTA): N-MOSFET ที่เปิด Q1 ตาม PMID_GD ของ charger
- Q3, Q6 CSD83325L (SLPS494C): MOSFET คู่บนทางไฟแบต (Q3 เป็นสวิตช์ของ gauge, Q6 กันใส่แบตกลับขั้ว)
- Q5 SI1308EDL: สวิตช์ของวง booster ของ ePaper (L3 10 µH, R43 2.2 Ω); Q7 SI1308EDL: ส่ง IO5 ไปขา QON ของ charger
- U10 SGP41: sensor ก๊าซ VOC/NOx; U16 S12: sensor CO2; U11 ES1-CO-100-01: sensor CO ไม่ได้ประกอบ
- U22 LMP91002 (แอมป์) และ U23 ADS1115 (ADC): วงอ่าน CO ไม่ได้ประกอบ
- ฟิวส์ F1 (ขาเข้า USB) และฟิวส์ F2 (แบต): resettable fuse BSMD1206L-350
- L1 (ขดลวดของ charger), L2 (ขดลวดของ U8), L3 (ขดลวดของ booster ePaper), R32 (50 mΩ ระหว่าง U19 กับ U8), D3–D6 Schottky diode PMEG3005EL

| ID | ข้อที่ตรวจ | ผล (sim/คำนวณ) | ลิมิต | ที่มา | สถานะ |
|---|---|---|---|---|---|
| ANA-BZ-01 | แรงดันคร่อมขด ตอน Q4 เปิด ค่า nominal (สมมติ L 200 µH และ hFE 160) | 3.155 V | 2–4 V | HYG-8503A หน้า 2 | PASS |
| ANA-BZ-02 | buzzer (U6) ถูกขับแรงพอไหมที่ corner แย่สุด: ขดได้แรงดันอย่างน้อย 2 V ตอน Q4 เปิดไหม (สมมติ hFE 85, ขด 13 Ω, +3.3V ที่ 3.21 V, IO8 high ที่ 0.8·VDD) | คร่อมขด 1.759 V (Q4 ไม่ saturate) | 2–4 V ช่วงแรงดันใช้งาน ต่ำกว่านี้ buzzer เสียงเบาลง | buzzer HYG-8503A หน้า 2, 3 | FAIL, review ให้เป็น GAP จนกว่าจะวัด (review R-09): hFE 85 เป็นค่าสมมติ ไม่มี datasheet SS8050-G ในมือ ให้วัด VCE ของ Q4 ตอน buzzer ดังที่ 3.21 V หรือหา datasheet มาเก็บ ส่วนการเปลี่ยน R23 1K → 330R ทำได้ถูก ๆ ไม่ว่าผลจะออกมาแบบไหน (ข้อ F2) |
| ANA-BZ-03 | R23 ขับ base ของ Q4 แรงพอให้ SS8050-G saturate ไหม | IB 1.7–2.6 mA สำหรับ IC สูงสุด 0.25 A: forced beta 65–135 (simulate) | hFE ที่ 0.25 A ต้องสูงกว่า 65–135 มาก ๆ (ไม่มีในมือ) | transistor SS8050-G (Q4): ไม่มี datasheet ในมือ | GAP, หา datasheet SS8050-G มาเก็บหรือวัด VCE (ข้อ F2) |
| ANA-BZ-04 | Q4 ทน spike ตอนปิดได้ไหมเมื่อมี D6 clamp อยู่ | VCE 3.51–3.74 V ตอนปิด (simulate) | VCEO ของ Q4 (ไม่มีในมือ) | transistor SS8050-G (Q4), diode PMEG3005EL (D6): ไม่มี datasheet ในมือ | GAP, หา datasheet มาเก็บ |
| ANA-BZ-05 | U6 มีทางให้กระแสขดไหลตอนปิด (D6 จาก Q4-C ไป +3.3V) | anode ของ D6 อยู่ที่ collector ของ Q4 ร่วมกับ U6 ส่วน cathode อยู่บน +3.3V; หลังปิด D6 รับกระแส peak 0.13–0.25 A และ VCE ไม่เกิน 3.74 V | ตรวจด้วยตา (netlist) | IN/sch.net; buzzer_qon.csv | PASS |
| ANA-BZ-06 | กระแส peak ของ buzzer อยู่ใน budget ของ +3.3V ไหม | peak 198.3 mA (simulate, ค่า nominal); เฉลี่ย 92.3 mA | ≤ 132 mA ส่วนของ buzzer ใน budget ของ +3.3V (R-V3-13) | budget ของ R-V3-13; pp_run LOADS_33 | FAIL, review ถอนแล้ว (R-08): 132 mA มาจาก "120 mA max current consumption" ของ HYG-8503A ซึ่งเป็นค่าเฉลี่ย แต่เอามาเทียบกับ peak ชั่วขณะ ค่าเฉลี่ยจริงคือ 92–122 mA ส่วน peak 0.25 A อยู่ใน transient ของ pdn-3v3 และผ่านที่นั่น |
| ANA-BZ-07 | กระแสเฉลี่ยของ buzzer ค่า nominal | 92.3 mA | ≤ 132 mA | R-V3-13 | PASS |
| ANA-BZ-08 | กระแสที่ IO8 จ่ายออก | 2.42 mA [2.09–2.78] | ≤ 40 mA | MINI-1 v1.4 Table 6-3 หน้า 32 | PASS |
| ANA-LED-01 | กระแส full-scale 105·0.7/R49 (±5 % ใน K) | 7.35 mA [6.91–7.80] | ≤ 11.25 mA | SLVSEH1B หน้า 8, 18; Tongjia หน้า 4–6 derating ที่ 60 °C | PASS |
| ANA-LED-02 | LED เขียวและน้ำเงินใน bin ที่ Vf สูงสุดได้กระแสเต็มไหม: ขา output ของ LED driver (U20) เหลือแรงดันพอไหม (+3.3V ตาม tolerance, สาย cathode 0.214 Ω) | เหลือที่ขา output −13 mV [−113…+86] | ≥ 350 mV (VSAT) ต่ำกว่านี้เขียวและน้ำเงินได้กระแสน้อยลง: 11–12 % ของ 7.35 mA ที่ 3.21 V และ 36–40 % ที่รางค่า nominal | LED driver LP5036 (SLVSEH1B) หน้า 8; LED RGB Tongjia หน้า 3, 5/6; R-V3-13 | FAIL, ยังอยู่ แต่เป็นเรื่องหน้าตา (review): เครื่องที่ได้ LED เขียว/น้ำเงิน Vf สูง เขียวและน้ำเงินจะหรี่ และสีผสมเพี้ยน (ข้อ F1) |
| ANA-LED-03 | ข้อเดียวกับ ANA-LED-02 แต่เป็น LED แบบ typical (Vf 3.015 V ที่ 7.35 mA) | 287 mV [187…386] | ≥ 350 mV (VSAT ที่ 20 mA) | LED driver LP5036 (SLVSEH1B) หน้า 8; LED RGB Tongjia หน้า 5/6 | FAIL, review ถอนแล้ว (R-08): VSAT 0.35 V กำหนดไว้ที่ 20 mA ที่ 7.35 mA จุดหักอยู่ราว 0.2–0.25 V (LP5036 Fig 7 หน้า 10) |
| ANA-LED-04 | headroom ของสีแดง, bin ที่ Vf สูงสุด, รางต่ำบวก TX dip | 1.05 V [0.95…1.15] | ≥ 350 mV | เหมือนข้างบน; Tongjia หน้า 4 | PASS |
| ANA-LED-05 | VCC ของ U20 | 3.31 V [3.21…3.41] | 2.7–5.5 V | SLVSEH1B หน้า 7 | PASS |
| ANA-LED-06 | junction ของ U20 (เปิด 12 output, รางสูง, Vf ต่ำสุด) | 54.2 °C | ≤ 125 °C | SLVSEH1B หน้า 7 (RthJA 35.7), หน้า 8 | PASS |
| ANA-LED-07 | กำลังใน die เขียวหรือน้ำเงินหนึ่งตัว, Vf สูงสุด | 25 mW | ≤ 108 mW | Tongjia หน้า 3 | PASS |
| ANA-LED-08 | กระแส LED เทียบกับ derating ที่อุณหภูมิเฉพาะจุดตอนชาร์จ | 0.71 [0.60…0.83] | ≤ 1 | Tongjia หน้า 4–6 | PASS |
| ANA-SW-01 | Q2, Q5, Q7 สวิตช์อะไร และกระแสโหลดของแต่ละตัว | Q2 เปิด Q1 (PMID ไป +5V ให้ SPS30) โหลด ≤ 0.43 mA; Q5 เป็นสวิตช์ของ booster ePaper โหลดคือกระแส peak ของ L3 (ANA-SW-05); Q7 เลื่อนระดับ QON โหลด 20 µA | ตรวจด้วยตา (netlist) | IN/sch.net; SLUSEG4C หน้า 16; GDEY หน้า 29 | PASS |
| ANA-SW-02 | กระแส sink ของ PMID_GD ผ่าน R10 | 0.52 mA [0.50…0.55] | ≤ 6 mA | SLUSEG4C หน้า 7, 14 | PASS |
| ANA-SW-03 | Q2 (เปิดไฟ 5 V ให้ SPS30) เปิดเต็มที่ไหมที่ VGS ที่ได้ | VGS 4.4 V (REGN ต่ำสุดของ charger) | VGS ที่ใช้กำหนด RDS(on) (ไม่มีในมือ) | MOSFET ZVN4106F (Q2): ไม่มี datasheet ในมือ | GAP, หา datasheet มาเก็บ |
| ANA-SW-04 | Q7 (เลื่อนระดับ QON) เปิดเต็มที่ไหมที่ VGS ที่ได้ | VGS 2.89 V | VGS ที่ใช้กำหนด RDS(on) (ไม่มีในมือ) | MOSFET SI1308EDL (Q7): ไม่มี datasheet ในมือ | GAP, หา datasheet มาเก็บ |
| ANA-SW-05 | การขับ gate และกระแส peak ของ Q5 อยู่ในลิมิตไหม (booster ePaper, L3 10 µH, R43 2.2 Ω) | ยังไม่ได้ข้อสรุป | SSD1680 ไม่ได้ให้ระดับการขับหรือ threshold ของกระแส ส่วน rating ของ Q5 และ L3 ไม่มีในมือ บอร์ด v2 ที่ผลิตแล้วใช้ Q5, L3 และ R43 ตัวเดียวกัน | controller ePaper SSD1680 Rev 0.14 ไม่ได้ระบุ; ไม่มี datasheet SI1308EDL (Q5), L3 ในมือ | GAP, จับ scope ที่ GDR และ R43 บนบอร์ด v2 |
| ANA-SW-06 | ระดับ low ของ QON ผ่าน Q7 (สมมติ Ron 0–2 kΩ) | 0.351 V [0.321…0.381] | ≤ 0.4 V | SLUSEG4C หน้า 16; MINI-1 หน้า 32 | PASS |
| ANA-TH-01 | junction ของ U5 ที่ 45 °C, 0.79 W | 92.3 °C | ≤ 120 °C (TREG) | SLUSEG4C หน้า 11, 8 | PASS |
| ANA-TH-02 | junction ของ U5 รวมอุณหภูมิบอร์ดที่เพิ่มขึ้น | 110.6 °C [106.4…114.9] | ≤ 120 °C | เหมือนข้างบน | PASS |
| ANA-TH-03 | junction ของ U8, 0.30 W, 50 °C บวกส่วนที่เพิ่มขึ้น | 78.6 °C | ≤ 125 °C | SLVSEU9D หน้า 5 | PASS |
| ANA-TH-04 | junction ของ U19, 84 mW | 63.9 °C | ≤ 125 °C | SLVSG04 หน้า 4, 5 | PASS |
| ANA-TH-05 | junction ของ Q3/Q6, 68 mW รวมส่วนที่เพิ่มขึ้น | 73.5 °C [69.3…77.7] | ≤ 150 °C | SLPS494C หน้า 1, 3 | PASS |
| ANA-TH-06 | อุณหภูมิแวดล้อมของ U4 ตอนชาร์จ | 63.4 °C [59.1…67.6] | ≤ 85 °C | MINI-1 Table 6-2 หน้า 32 | PASS |
| ANA-TH-07 | sensor ก๊าซ (U10, SGP41) อยู่ในช่วงอุณหภูมิของตัวเองไหมตอนชาร์จ อุณหภูมิบอร์ด = ห้อง 45 °C + อุณหภูมิบอร์ดที่เพิ่มขึ้นเฉลี่ย | 63.4 °C [59.1…67.6] | ≤ 50 °C ค่าแนะนำ (SPEC-SHEET §11) และ absolute operating range สิ้นสุดที่ 55 °C (Table 5 หน้า 7) เกินนี้ค่าที่อ่านได้อยู่นอก spec | sensor ก๊าซ SGP41: SPEC-SHEET §11 (datasheet v1.0) | FAIL, ยังอยู่และประเมินต่ำไป (review R-04): บอร์ดเกิน absolute operating range 55 °C ด้วย (ข้อ F4) |
| ANA-TH-08 | sensor CO2 (U16, S12) อยู่ไม่เกิน 60 °C ไหมตอนชาร์จ อุณหภูมิบอร์ดเหมือน ANA-TH-07 | 63.4 °C [59.1…67.6] | ≤ 60 °C ลิมิตความแม่นของ S12 เกินนี้ค่า CO2 อยู่นอก spec | sensor CO2 S12: SPEC-SHEET §11 (PSP15871) | FAIL, ยังอยู่ review R-04 ระบุว่า 60 °C เป็นลิมิตความแม่น (ข้อ F4) |
| ANA-TH-09 | อุณหภูมิแวดล้อมของ buzzer U6 ตอนชาร์จ | 63.4 °C | ≤ 80 °C | HYG-8503A หน้า 2 | PASS |
| ANA-TH-10 | ฟิวส์ F1 (ขาเข้า USB) ที่ 1.89 A เทียบกับกระแส hold ที่ 68 °C (2.18 A) | 0.86 | ≤ 1 | R-V3-50 (เปลี่ยนฟิวส์เป็น BSMD1206L-350 เพื่อชาร์จ 2 A), BSMD1206L หน้า 3 | PASS |
| ANA-TH-11 | ฟิวส์ F2 (แบต) ที่ 2 A เทียบกับกระแส hold ที่ 68 °C | 0.92 | ≤ 1 | R-V3-50 | PASS |
| ANA-TH-12 | Q4 ร้อนแค่ไหนตอน buzzer ดัง | Q4 กิน 15–109 mW (simulate) | RthJA และลิมิต TJ ของ Q4 (ไม่มีในมือ) | transistor SS8050-G (Q4): ไม่มี datasheet ในมือ | GAP, หา datasheet มาเก็บ |
| ANA-TH-13 | L1, L2, L3, R32, Q1 และ D3–D6 อยู่ใน rating กระแสและอุณหภูมิไหม | ยังไม่ได้ข้อสรุป | rating ของแต่ละตัว (ไม่มีในมือ) | L1, L2, L3, R32, SIA445EDJ (Q1), PMEG3005EL (D3–D6): ไม่มี datasheet ในมือ | GAP, หา datasheet มาเก็บ |
| ANA-TH-14 | IC ที่กินไฟน้อยอยู่ที่อุณหภูมิแวดล้อมเฉพาะจุดนั้น | แต่ละตัวกินไม่ถึง 4 mW TJ จึงสูงกว่าอุณหภูมิบอร์ดไม่เกิน 0.3 K (59–68 °C ตอนชาร์จ) ลิมิตที่อ่านมาอยู่ที่ 85 °C ขึ้นไป | ตรวจด้วยตา (parts_budget.txt) | parts_budget.txt | PASS |
| ANA-TH-15 | (ถ้าประกอบ) sensor CO (U11, ES1) อยู่ไม่เกิน 55 °C ไหมตอนชาร์จ อุณหภูมิบอร์ดเหมือน ANA-TH-07 | 63.4 °C [59.1…67.6] | ≤ 55 °C ช่วงใช้งาน เกินนี้ค่า CO อยู่นอก spec | sensor CO ES1 V1.4 PDF หน้า 2 | FAIL, ยังอยู่ นับเฉพาะเมื่อประกอบวงอ่าน CO (ข้อ F4) |
| ANA-CO-01 | (ถ้าประกอบ) ไฟเลี้ยงของ U22 คือ VDD_BAK | 2.80 V [2.758…2.842] | 2.7–3.6 V | SBVS277C หน้า 1; LMP91002 part.md หน้า 4 | PASS |
| ANA-CO-02 | (ถ้าประกอบ) ไฟเลี้ยงของ U23 | 2.80 V | 2.0–5.5 V | ADS1115 part.md หน้า 4 | PASS |
| ANA-CO-03 | (ถ้าประกอบ) AIN1−AIN3 ค่าสูงสุด | 0.771 V | ≤ 2.048 V | ES1 PDF หน้า 2, 4; R-V3-17 (วงอ่าน sensor CO ไม่ได้ประกอบ) | PASS |
| ANA-CO-04 | (ถ้าประกอบ) VOUT / VDD_BAK ค่าสูงสุด | 0.48 | ≤ 1 | ADS1115 part.md หน้า 4 | PASS |
| ANA-CO-05 | (ถ้าประกอบ) 1 LSB ที่ 15 nA/ppm และ −10 °C | 0.079 ppm | ≤ 0.1 ppm | ES1 PDF หน้า 2, 4 | PASS |
| ANA-CO-06 | (ถ้าประกอบ) noise ของค่า CO ต่ำกว่าความละเอียดไหม | 0.02–0.87 ppm pp ที่ sensitivity typical 30 nA/ppm สูงถึง 3.9 ppm pp ที่ sensitivity ต่ำสุดและ −10 °C (จากค่า noise ของ 2026-11-10) | ยังไม่มีลิมิต จนกว่าจะมีค่า noise ของแอมป์ในมือ | แอมป์ LMP91002 (SNIS163B): ไม่มีในมือ | GAP, หา SNIS163B มาเก็บ |
| ANA-CO-07 | (ถ้าประกอบ) t90 ของ step 10 ppm | 46 ms | ≤ 30 s | ES1 PDF หน้า 2 (T90) | PASS |
| ANA-CO-08 | (ถ้าประกอบ) Pack+ ตก 150 mV ที่ PSRR 30 dB ค่า peak | 0.048 ppm | ≤ 0.1 ppm | ES1 PDF หน้า 2; SBVS277C หน้า 6 | PASS |
| ANA-CO-09 | (ถ้าประกอบ) rise time ของ I2C, 154 pF + 2×10 pF, 4.7K | 693 ns [686…700] | ≤ 1 µs | UM10204 Table 10; R-V3-51 (pull-up I2C 4.7K, บัส Standard-mode) | PASS |
| ANA-CO-10 | (ถ้าประกอบ) leakage ที่ผิวบอร์ดจาก VDD_BAK (U22 ขา 11 ห่างจากขา WE 0.131 mm) ทำให้ค่า CO ขยับเกินความละเอียดของ sensor ไหม | 0.034 ppm [0.018…0.34] ที่ sensitivity ต่ำสุดและ −10 °C ตลอดช่วง 19 ถึง 1 GΩ: 0.034 ppm ที่ 10 GΩ (กลางช่วงที่สมมติ) และ 0.34 ppm ที่ 1 GΩ | ≤ 0.1 ppm (ความละเอียดของ ES1) เกินเมื่อต่ำกว่าราว 3.4 GΩ | sensor CO ES1 V1.4 PDF หน้า 2, 4 | FAIL เฉพาะเมื่อความต้านทานผิวลดลงไปใกล้ 1 GΩ (คราบ flux, ความชื้น) นับเฉพาะเมื่อประกอบวงอ่าน CO; review ให้ข้อ F5 เป็น note สำหรับการบัดกรีด้วยมือ |

เลขหน้าของ ES1 เป็นเลขหน้าของ PDF: spec อยู่หน้า 2 กราฟอุณหภูมิอยู่หน้า 4 ส่วน `part.md` เรียกสองหน้านี้ว่าหน้า 1 และหน้า 3
ระดับ low ของ QON มีสองค่า: ANA-SW-06 (351 mV [321 … 381]) คิด on-resistance ของ Q7 เป็น 0-2 kΩ (ไม่มี datasheet SI1308EDL ในมือ) และ +3.3V คลาดเคลื่อน ±3 % ส่วน BUS-62 ของ buses-levels (331 mV [324.4 … 337.6]) คิด 1 Ω และ ±2 % ให้ใช้ ANA-SW-06 เป็นกรณีแย่สุด ทั้งสองค่าต่ำกว่า 0.4 V
ตัวเลขของ I2C เป็นของหัวข้อ buses-levels: ANA-CO-09 ใช้ 154 pF ของ R-V3-51 (434-700 ns) ส่วนบัสที่ route จริงในหัวข้อนั้นคือ 100-181 pF (394-727 ns) เมื่อเพิ่ม U22 และ U23 เข้าไป review ประเมิน ANA-CO-09 ไว้ราว 800 ns ยังต่ำกว่า 1 µs (review C-11 ซึ่งพบ capacitance ของบัสสามค่าที่ไม่ตรงกัน)

## 3. ข้อที่พบ (finding)

**F1 (ข้อที่พบ), ANA-LED-02 (ANA-LED-03 ถอนแล้ว), U20 OUT0–8 และ OUT15–17: headroom ของ LED เขียว/น้ำเงิน ความรุนแรง: fix (ต้องตัดสิน) หลัง review: ยืนยันสำหรับ bin ที่ Vf สูงสุด เป็นเรื่องหน้าตา; ANA-LED-03 ถอนแล้ว (review R-08)**
- **หลักฐาน:** LED เขียว/น้ำเงินที่ Vf สูงสุด (3.4 V ที่ 20 mA ตาม Tongjia หน้า 3 และราว 3.32 V ที่ 7.35 mA ตามกราฟหน้า 5/6) เหลือแรงดันที่ขา output −0.11 ถึง +0.09 V ตลอดช่วง 3.21–3.41 V ของ +3.3V เทียบกับ VSAT 0.35 V (SLVSEH1B หน้า 8) ส่วน LED แบบ typical เหลือ 0.19–0.39 V และเนื่องจาก 0.35 V กำหนดไว้ที่ 20 mA ขณะที่ 7.35 mA จุดหักอยู่ราว 0.2–0.25 V (Fig 7 หน้า 10) LED แบบ typical จึงไม่มีปัญหา
- **ผลจากโมเดล** (`led_headroom.txt`):

  | LED เขียว/น้ำเงิน | 3.21 V | TX dip (3.16 V) | Nominal | 3.41 V |
  |---|---|---|---|---|
  | typical | 82–90 % ของ 7.35 mA | 73–83 % | 92–97 % | — |
  | bin ที่ Vf สูงสุด | 11–12 % | — | 36–40 % | 62–71 % |

  สีแดงได้ 100 % ทุกกรณี
- **ผลต่อตัวสินค้า (เรื่องหน้าตา):** เครื่องที่ได้ LED เขียว/น้ำเงิน Vf สูง เขียวและน้ำเงินจะหรี่ และสีผสมเพี้ยน: สีขาวออกแดง cyan และ magenta เพี้ยนไปทางแดง และทุกเครื่องความสว่างกับสีจะแปรตามแรงดันราง แล้วหรี่ลงตอน Wi-Fi TX ด้วย R-V3-23 (ลดกระแส LED เหลือ 7.35 mA) แก้ได้เฉพาะ LED แบบ typical ที่รางค่า nominal
- **ต้องตัดสิน:**
  - กำหนด Vf bin สำหรับเขียว/น้ำเงิน (≤ 3.0–3.1 V ที่ 20 mA) หรือเลือก LED RGB ที่ Vf ต่ำกว่า
  - หรือย้าย anode ไปรางที่ 3.7 V ขึ้นไป bin สูงสุดต้องใช้ 3.56–3.66 V จึงจะได้ 95 % และ OUTx รับได้ 5.5 V (หน้า 7)
  - หรือยอมรับว่าสีจะเพี้ยนบนเครื่องเหล่านั้น

**F2 (ข้อที่พบ), ANA-BZ-02/03, base ของ Q4 ผ่าน R23: การขับ buzzer ความรุนแรง: fix หลัง review: ANA-BZ-02 เป็น GAP จนกว่าจะวัด (review R-09: hFE 85 เป็นค่าสมมติ) ทางแก้ราคาถูกยังสมเหตุสมผล**
- **หลักฐาน:** IB 1.7–2.6 mA สำหรับกระแส collector สูงสุด 0.25 A คิดเป็น forced beta 65–135 ถ้า hFE เป็น 85 (สมมติเป็น SS8050 เกรด hFE ต่ำ ไม่มี datasheet ในมือ) และ IO8 อยู่ที่ 0.8·VDD จะได้:
  - VCE(on) 1.45–1.51 V
  - แรงดันคร่อมขด 1.76–1.90 V เทียบกับค่าต่ำสุด 2 V (HYG-8503A หน้า 2 ส่วนหน้า 3 ขอให้ transistor saturate)
  - Q4 กิน 92–109 mW

  ที่ hFE 160 ขดได้แรงดัน 2.95 V ขึ้นไป
- **ผลต่อตัวสินค้า:** เฉพาะเมื่อ hFE จริงที่ 0.25 A ใกล้ 85: บางเครื่อง buzzer เสียงเบาลง และ Q4 อุ่นขึ้นตอน buzzer ดัง
- **สิ่งที่ต้องทำ:** วัด VCE ของ Q4 ตอน buzzer ดังที่ 3.21 V หรือหา datasheet ของ SS8050-G (LCSC C164886) มาเก็บ แล้วยืนยันว่า hFE ≥ 150 ที่ 0.25 A การเปลี่ยน R23 จาก 1K เป็น 330R ทำได้ถูก ๆ ไม่ว่าผลจะออกมาแบบไหน: ที่ corner เดียวกันจะได้ IB 5.05 mA, forced beta 46, VCE 0.16 V และแรงดันคร่อมขด 3.05 V ส่วน IO8 จ่าย 5–8 mA จาก 40 mA ที่จ่ายได้

**F3 (ข้อที่พบ), ANA-BZ-06, กระแส buzzer บน +3.3V ความรุนแรง: fix (แก้ที่การวิเคราะห์) หลัง review: ANA-BZ-06 ถอนแล้ว (review R-08) ที่เหลือคือแก้ budget กระแสของ R-V3-13**
- **หลักฐาน:** pulse train 2.7 kHz มี peak 198 mA ที่ค่า nominal และ 135–250 mA ตลอดทุก corner ค่าเฉลี่ย 55–122 mA ทุกรอบกระแสรางจะตกจาก peak ลงเหลือราว 0 ภายในช่วงที่ Q4 ปิด เพราะตอนนั้น D6 รับกระแสขดไว้เฉพาะที่ budget กระแสของ R-V3-13 และ `pp_run` ใส่ 132 mA เป็นค่า peak ของ buzzer ซึ่งเอามาจาก "120 mA max current consumption" ของ HYG-8503A ที่เป็นค่าเฉลี่ย
- **ตอนนี้ pdn-3v3 ครอบคลุมแล้ว:** transient ของ pdn-3v3 ใส่ peak 0.25 A ของ buzzer ที่ 2.7 kHz ซ้อนบน Wi-Fi TX burst แล้ว PDN-07 ของหัวข้อนั้นแสดงว่า rating 2 A ของ U8 ใช้ได้เฉพาะเมื่อไฟเข้า 2.3 V ขึ้นไป (ราว 1.0 A ที่ 1.69 V) และ review R-07 ถอน PDN-07 เพราะ corner นั้นเกิดขึ้นไม่ได้: UV ของ gauge ที่ 2.80 V (ค่า default ใน data flash) และ ship mode ของ GO firmware ที่ต่ำกว่า 2.9 V (`go_power.h:427`) หยุดเซลล์ไว้ก่อน
- **ผลต่อตัวสินค้า:** ไม่พบปัญหา peak ของ +3.3V ขึ้นไปได้ถึง 0.93 A ไม่ใช่ 0.81 A และรางยังอยู่ได้ในการตรวจของ pdn-3v3
- **สิ่งที่ต้องทำ:** แก้ budget กระแสของ R-V3-13 (รายการโหลดของ +3.3V ใน `design/requirements.md`): buzzer peak 0.25 A เฉลี่ย 92–122 mA หัวข้อ battery ยังใช้ยอดรวมเดิม 0.811 A (review C-02 ซึ่งพบว่าแต่ละหัวข้อใช้กระแส buzzer ไม่เท่ากัน)

**F4 (ข้อที่พบ), ANA-TH-07/08/15, ความร้อนของบอร์ดตอนชาร์จ ความรุนแรง: fix (ต้องตัดสิน) หลัง review: ประเมินต่ำไป (review R-04): sensor ก๊าซออกนอก absolute operating range ด้วย**
- **หลักฐาน:** ชาร์จ 2 A ใส่ความร้อนเข้าบอร์ดต่อเนื่อง 1.66 W (1.92 W ที่ลิมิตกระแสขาเข้า) คิดเป็นอุณหภูมิเพิ่มขึ้นเฉลี่ย 14–23 K ที่ h 16–10 โดยยังไม่มีกล่อง ถ้าห้อง 45 °C (ลิมิตการชาร์จของเซลล์) บอร์ดจะอยู่ที่ 59–68 °C อุณหภูมิบอร์ดนี้คือสิ่งที่แถว ANA-TH-06 ถึง ANA-TH-15 เรียกว่า "ambient" ลิมิต: SGP41 ค่าแนะนำ 50 °C และ absolute operating range −20 ถึง +55 °C (Table 5 หน้า 7); S12 60 °C (ลิมิตความแม่น); ES1 55 °C ระหว่างชาร์จ SGP41 จะอยู่ไม่เกิน 50 °C ได้ก็ต่อเมื่อห้องไม่เกินราว 27–36 °C
- **ผลต่อตัวสินค้า:** ถ้าชาร์จในห้องที่อุ่น sensor VOC/NOx จะทำงานนอก absolute operating range ไม่ใช่แค่นอกช่วงความแม่น และค่า VOC/NOx กับ CO2 ที่อ่านได้จะอยู่นอก spec
- **ต้องตัดสิน:** วัด U5, U10 และ U16 ด้วย thermocouple ในกล่องที่ปิดฝาระหว่างชาร์จ 2 A ก่อน แล้วจึงเลือกระหว่างระบุลิมิตอุณหภูมิห้องตอนชาร์จใน SPEC-SHEET §11 หรือให้ GO firmware (ESP32) ลดกระแสชาร์จเมื่อร้อน (การตรวจของ 3.0 ได้ 1.23 W ที่ 1.5 A) หรือติด flag ให้ค่าที่อ่านระหว่างชาร์จ

**F5 (ข้อที่พบ), ANA-CO-10, U22.11 (VREF บน VDD_BAK) อยู่ข้าง U22.12 (WE) เมื่อประกอบ ความรุนแรง: fix หลัง review: note เป็นข้อกำหนดของขั้นตอนตอนประกอบวงอ่าน CO**
- **หลักฐาน:** ห่างกัน 0.131 mm บน F.Cu (`co_we_clearance.json`) แรงดันคร่อมช่องว่าง 2.24 V (VDD_BAK หัก zero 20 %) ที่ 10 GΩ ซึ่งอยู่กลางช่วง 1–19 GΩ ที่สมมติ: 0.034 ppm ที่ sensitivity ต่ำสุด (15 nA/ppm) และ −10 °C อยู่ในความละเอียด 0.1 ppm (ES1 PDF หน้า 2) ที่ 1 GΩ (คราบ flux, ความชื้น): 2.24 nA คิดเป็น 0.34 ppm ที่ sensitivity ต่ำสุดและ −10 °C หรือ 0.075 ppm ที่ sensitivity typical 30 nA/ppm ที่ sensitivity ต่ำสุดจะเกินลิมิตเมื่อต่ำกว่าราว 3.4 GΩ
- **ผลต่อตัวสินค้า:** พอบัดกรี sensor ด้วยมือแล้ว zero ของ CO จะลอยไปตามความชื้น
- **สิ่งที่ต้องทำ:** ล้างบริเวณ U22 ก่อนใส่ U11 (sensor ล้างไม่ได้ ตาม `part.md`) และอย่าให้ flux เลอะ U22

**Note (6 ข้อ):**
- **N1, ANA-TH-02:** U5 ขึ้นไปถึง 106–115 °C เมื่อรวมอุณหภูมิบอร์ดที่เพิ่มขึ้น เทียบกับ TREG 120 °C บนบอร์ดที่อุ่น กระแสชาร์จจะ fold back ลง ข้อนี้มีใน usb-input ด้วย
- **N2, ANA-TH-10/11:** ฟิวส์ F1 (ขาเข้า USB) อยู่ที่ 86 % และฟิวส์ F2 (แบต) อยู่ที่ 92 % ของกระแส hold ที่อุณหภูมิเฉพาะจุด 68 °C ถ้าฟิวส์ F1 (ขาเข้า USB) อยู่ที่ลิมิตกระแสขาเข้าจะเป็น 104 % แต่เกิดเฉพาะตอน peak ของระบบ ข้อนี้มีใน usb-input และ battery ด้วย
- **N3, ANA-SW-06:** ระดับ low ของ QON 0.32–0.38 V เทียบกับ 0.4 V margin นี้คิดจากค่า VOL ใน spec ของ ESP32 ทั้งที่โหลดเป็น high impedance VOL จริงจึงต่ำกว่านี้ BUS-62 ของ buses-levels ได้ 331 mV เมื่อ Q7 เกือบเป็นอุดมคติ (ดูใต้ตาราง)
- **N4, ANA-CO-05:** 1 LSB เท่ากับ 0.079 ppm ที่ −10 °C ซึ่ง margin บาง และเป็น 0.13 ppm ที่ −20 °C (sensitivity 4.5 nA/ppm, PDF หน้า 4)
- **N5, เอกสาร:** R-V3-44 (D6 diode ที่ให้กระแสขดของ buzzer ไหลตอนปิด) และ R-V3-45 (Q7 และ R78 ตัวเลื่อนระดับ QON) ยังไม่มีแถวใน requirements.md มีแค่ `layout/intake.md` กับ `connections/buzzer_qon.csv` ที่พูดถึง ส่วน CHANGES-v3.md §1 ยังจับคู่ IO5 กับ QON อยู่ ทั้งที่ตอนนี้เป็น QON_3V3 ผ่าน Q7 แล้ว หัวข้อ "a change is done when" ใน CLAUDE.md ข้อ 2 และ 3 กำหนดให้ต้องมีทั้งสองอย่าง
- **N6, sim ของ kicad-happy:** kicad-happy simulate divider R72/R73 ที่ 3.3 V (0.66 V) แต่จริง ๆ divider นี้อยู่บน VDD_BAK และได้ 0.56 V แถมยังใช้ tolerance 5 % แทน 1 % ตามชิ้นส่วนจริง ส่วนการตรวจ Q2/Q4/Q5/Q7 ใช้โมเดลทั่วไป จึงพิสูจน์อะไรเกี่ยวกับชิ้นส่วนจริงไม่ได้

**เรื่อง GAP:** Q5 boost ด้วย L3 ค่า 10 µH ขณะที่วงจรอ้างอิงของ GDEY0213B74 (หน้า 29) ใช้ 47 µH 500 mA บอร์ด v2 ที่ผลิตไปแล้วใช้ Q5, L3 และ R43 ตัวเดียวกัน ข้อนี้เป็นหลักฐานจากการใช้งานจริง แต่ไม่ใช่ค่าจาก datasheet

## 4. เทียบกับผลรุ่นก่อน

**`afe_sim.py` ของ 2026-11-10** (v3-reroute; AFE อยู่บน +3.3V; pull-up 10K; ไม่มี zero ที่ AIN3)

| หัวข้อ | ตอนนั้น | ตอนนี้ (3.1) |
|---|---|---|
| ไฟรางตก | +3.3V ตก 39 mV ทำให้ VOUT ขยับ 7.07 mV, 1.96 ppm แบบ typical | Pack+ ตก 150 mV ผ่าน U9 ที่ 30 dB: 4.7 mV บน VDD_BAK, peak 38 µV บน AIN1−AIN3 (0.048 ppm ที่ sensitivity ต่ำสุด, −10 °C), 0.26 µV เฉลี่ยตลอดหนึ่ง conversion ที่ยาว 125 ms |
| Step | 36 mV, t90 45 ms | 36 mV, t90 46 ms |
| Noise | — | โมเดลและตัวเลขเดิม เพิ่มคอลัมน์ −10 °C |
| I2C | pull-up 10K: 805–1454 ns | 4.7K (R-V3-51) รวมบล็อก CO: 434–700 ns ที่ 154 pF ของ R-V3-51 ผ่าน Standard mode |
| Leakage | +3.3V ที่ระยะ 0.35 mm, 0.088 ppm แบบ typical ที่ 1 GΩ | VDD_BAK ที่ระยะ 0.131 mm ที่ 1 GΩ: 0.075 ppm แบบ typical; 0.34 ppm ที่ sensitivity ต่ำสุด, −10 °C |

ความไวต่อแรงดันรางหายไปเพราะ reference ที่ AIN3 ของ R-V3-24 และ LDO ของ R-V3-49 (R-V3-49: ย้ายวงอ่าน CO ไปอยู่บน VDD_BAK ของ U9)

**`parts_budget.py` ของบอร์ด 3.0** (2026-11-24/25/26)

| หัวข้อ | บอร์ด 3.0 | 3.1 |
|---|---|---|
| ทองแดงตอนชาร์จ | 0.186–0.191 W | 0.178 W |
| ทองแดงฝั่งแบตเตอรี่ | 26 mΩ | 22 mΩ |
| ขา BAT ของ charger ที่เซลล์ 3.0 V | 2.84–2.87 V | 2.85–2.88 V |
| การสูญเสียใน U5, L1, U8, U19, Q3/Q6 | 0.79 W / 0.34 W / 0.30 W / 84 mW / 68 mW | เท่าเดิม |
| อุณหภูมิแวดล้อม | 25 และ 40 °C | 45 และ 50 °C (SPEC-SHEET §11) |
| อุณหภูมิที่ใช้ประเมินฟิวส์ | อุณหภูมิแวดล้อม 60 °C | เฉพาะจุด 68 °C |
| ฟิวส์ F1 (ขาเข้า USB) / ฟิวส์ F2 (แบต) | 77 % / 82 % | 86 % / 92 % |

ที่เพิ่มเข้ามาในการ port รอบนี้: ตาราง junction ของ IC ทุกตัวที่ประกอบ และตารางอุณหภูมิแวดล้อม

**led-2026-11-26:** มีแต่รูป layout ไม่มี simulation ให้เทียบ ข้อกล่าวอ้างของ R-V3-23 ตรวจไว้ที่นี่แล้ว (ข้อ F1)

## 5. ยังสรุปไม่ได้ และต้องมีอะไรถึงจะสรุปได้

| ประเด็นที่ยังไม่ได้ข้อสรุป | สิ่งที่จะปิดประเด็นได้ |
|---|---|
| hFE ของ SS8050 ที่ 0.25 A, VCEO, RthJA | datasheet ของตัวนี้ (LCSC C164886) ใน `documents/misc` หรือวัด VCE ของ Q4 ตอน buzzer ดังที่ 3.21 V |
| inductance และ back-EMF ของขด buzzer | วัด HYG-8503A หนึ่งตัวด้วย LCR meter และจับ scope ดูกระแสขด |
| Vf ของเขียว/น้ำเงินที่ 7.35 mA | วัด Vf ของ LED 10 ตัว หรือขอ Vf bin จาก Tongjia; วัดแรงดันที่ OUTx ของ U20 ที่ 3.21 V |
| FET ตัวเล็ก, ตัวเหนี่ยวนำ, R32 | datasheet ของ ZVN4106F, SI1308EDL (Vishay 63399), SIA445EDJ, PMEG3005EL, L1/L2/L3 และ R32 ใน `documents/` |
| กระแส peak ของ Q5 | จับ scope ที่ GDR และ R43 ระหว่าง refresh บนบอร์ด v2: กระแส peak = V(R43) / 2.2 Ω |
| ความร้อนของบอร์ด | ติด thermocouple ที่ U5, U10 และ U16 ในกล่องที่ปิดฝาระหว่างชาร์จ 2 A (review R-04) |
| noise ของ LMP91002, capacitance ของ sensor | SNIS163B ใน `documents/`; วัด capacitance ของ ES1 |
| leakage ที่ผิวบอร์ด | วัด zero ของ CO เทียบกับ RH บนบอร์ดที่ประกอบแล้ว |
| ลิมิตอุณหภูมิของ TAU1113, SPL07 | ยังไม่ได้อ่านลิมิตของ TAU1113 ส่วนเอกสารของ SPL07 ไม่มีในมือ |

**ค่าที่สมมติ ทุกค่าระบุชื่อและ sweep ไว้แล้ว:**

| ส่วน | ค่าที่สมมติ |
|---|---|
| Buzzer | L_coil 200 µH (50 µH–1 mH); hFE 160 (85–300); VBE 0.85 V ±15 %; R23 ±5 %; โมเดล Q4/D6 แบบทั่วไป |
| LED | Vf ที่ลดลงจาก 20 เป็น 7.35 mA: เขียว/น้ำเงิน 0.085 V, แดง 0.20 V (อ่านจากกราฟ); ทุก bin มีรูปกราฟแบบเดียวกับกราฟแบบ typical; อุณหภูมิต่ำ +70 mV |
| ความร้อนและกำลัง | ระบบเฉลี่ย 0.30 W; ประสิทธิภาพ U8 0.90; RS1S2 ×1.3 ตอนร้อน; U3 120 µA; U17 1 mA; RDS(on) ของ Q1 0.1 Ω; h 10–16 W/m²K; Ron ของ Q7 0–2 kΩ |
| วงอ่าน CO | Cdl 100 µF (10 µF–10 mF), Rs 10 Ω; TIA GBW 100 kHz; Pack+ ตก 20–150 mV; PSRR 30 dB ที่ขอบสัญญาณ; zero mismatch 1.7 %; R_leak 1–19 GΩ (1–100 GΩ ใน afe_sim); capacitance ของขา I2C 5–10 pF |

## 6. รันใหม่

รันจาก root ของ repository โดย `S` คือโฟลเดอร์ `scripts/` ของ skill ee-review และ `KPY` คือ Python ที่มากับ KiCad

```
D=design/airgradient-go-main/simulation/analog-discretes
kicad-cli sch export netlist -o /tmp/sch.net PCB/airgradient-go-main/airgradient-go-main.kicad_sch
cp -r PCB/airgradient-go-main /tmp/proj && $KPY $D/dump.py /tmp/proj/airgradient-go-main.kicad_pcb /tmp/board.json   # add --fill to refill zones
cd $D
python3 $S/assert_check.py analog-discretes.json --blocks ../../blocks   # writes the .values.inc and runs buzzer.cir, buzzer_worst.cir, co_afe.cir
python3 buzzer_sweep.py
python3 led_headroom.py
$KPY co_we_clearance.py /tmp/board.json co_we_clearance.json
python3 afe_sim.py > afe_sim.txt
python3 parts_budget.py
python3 $S/assert_check.py analog-discretes.json --blocks ../../blocks > assert_check.txt
```

ตัวเลขจากทองแดงสี่ค่าใส่เป็นค่าคงที่ไว้ใน `parts_budget.py` และใน JSON คือการสูญเสียในทองแดง 0.178 W และ 0.036 W, 22 mΩ ฝั่งแบตเตอรี่ และ 4.8 mV บน +3.3V ทั้งหมดมาจาก `pp_run.py` ของการตรวจ power-path วันที่ 2026-11-24 ซึ่งไม่ได้อยู่ใน repository นี้

*เขียนโดย agent `analog-discretes` แล้ว orchestrator บันทึกลงไฟล์นี้ เพราะในระบบนี้ subagent เขียนไฟล์ `.md` เองไม่ได้*

## รูป (รอบแรก บอร์ด 8c3e6696)

![sweep ของวงขับ buzzer](buzzer_sweep.png)

*sweep ของวงขับ buzzer*

![headroom ของ LED เทียบกับไฟเลี้ยง](led_headroom.png)

*headroom ของ LED เทียบกับไฟเลี้ยง*

![AFE ของวงอ่าน CO (ไม่ได้ประกอบ)](afe_sim.png)

*AFE ของวงอ่าน CO (ไม่ได้ประกอบ)*
