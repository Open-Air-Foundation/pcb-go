# ขาเข้า USB ถึง charger: simulation ของบอร์ดหลัก GO 3.1

ฉบับภาษาอังกฤษอยู่ที่ [`summary.md`](summary.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ

แบบที่ใช้: branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของบอร์ด `8c3e6696`, sha1 ของ schematic หลัก `1039b1a5` (รุ่น 3.1)

## สรุป (หลัง review)
- **ต้องตัดสิน:** บอร์ดควรดึงกระแสจากแหล่ง USB ที่ระบุชนิดไม่ได้เท่าไร: เริ่มที่ 500 mA แล้วเพิ่มเฉพาะเมื่อปลอดภัย หรือให้ 2 A เป็นค่าที่ผู้ใช้ตั้งเอง ให้ทำ bench test ในข้อ "วัด" ก่อน เพราะลิมิตขาเข้าที่ต่ำลงจะลดเกณฑ์ input over-current ของ charger ลงไปด้วย (review R-06) [ข้อ F3, USB-08] เรื่องที่เล็กกว่า: จะเก็บ margin ไฟเลี้ยงของ SPS30 หรือกระแสชาร์จจากแหล่งจ่ายที่อ่อน [ข้อ F7, F8]
- **ตั้งใน GO firmware หรือ data flash ของ gauge:** register ของ charger TS_TH4_TH5_TH6 = 000b และ TS_ISET_WARM = 00b เพื่อให้หยุดชาร์จที่ 38.4–41.4 °C แทนที่จะเป็นราว 60 °C [ข้อ F2, USB-24/25]; ลิมิตขาเข้า IINDPM ของ charger ตามที่ตัดสินข้างบน [ข้อ F3]
- **วัดบนบอร์ดแรก:** PMID, +5V, VBUS และ PMID_GD ตอน Q1 เปิด โดยวัดบนบอร์ด v2 ก่อน [ข้อ F1, USB-33/34/35]; Wi-Fi TX burst ระหว่างชาร์จ 2 A ซึ่งเป็น bench test ของ R-V3-19 (U19 รับไฟจาก SYS อย่างเดียว ไม่ประกอบ R35/R46) ที่ IINDPM แต่ละค่าที่เสนอ [review R-06]; อุณหภูมิของฟิวส์ F1 (ขาเข้า USB) ระหว่างชาร์จ 2 A ที่ 45 °C [USB-16]; ripple บนขา ILIM หรือคำตอบจาก TI [USB-18]; ทดสอบ ESD ตาม IEC 61000-4-2 บน prototype [ข้อ F11]
- **review เปลี่ยน** (review ข้ามหัวข้อ `../review/summary.md`):
  - USB-10: ถอนแล้ว — เอาแรงดัน clamp ของ TVS ไปเทียบกับ rating ของไฟเลี้ยง; USB-11 คือข้อตรวจจริงและผ่าน [review R-08]
  - USB-33/34/35: เป็น GAP จนกว่าจะวัด — Q1 และ loop ของ boost เป็นค่าสมมติ; วงจรนี้คือของ v2 ที่ผลิตอยู่ [review R-09]
  - ข้อ F4: fix → note — ฟิวส์ F1 (ขาเข้า USB) ถึง hold current เฉพาะตอน peak; ต่อเนื่องอยู่ที่ 77–86 % [USB-14]
- **ไม่มีปัญหา:** overshoot ตอน hot-plug (8.475 V จาก 26 V), ตัวต้านทาน CC, ไดโอด ESD และ capacitance บน D+, rating กระแสของ USB1, แรงดันและกระแสชาร์จเทียบกับเซลล์, ไฟ 5 V จาก boost ให้ SPS30, ทองแดงและ via ของ switch node [USB-01 ถึง 03, 06/07, 09, 11 ถึง 13, 15, 19 ถึง 21, 26 ถึง 31, 37, 39]
- **นับหลัง review:** FAIL เหลือ 11 แถว (= 9 เรื่อง: 2 เรื่องจบใน GO firmware คือค่า TS และ IINDPM ของ charger; 7 เรื่องเป็น note ที่ยอมรับหรือเฝ้าดู), GAP 6 แถว ตัวเลขรวมด้านล่างเป็นของก่อน review

**หัวข้อและขอบเขต**
- หัวข้อ `usb-input` รหัส assertion ขึ้นต้นด้วย `USB-`
- ครอบคลุม:
  - USB1, ฟิวส์ F1 (ขาเข้า USB), D7/D8 และตัวต้านทาน CC R7/R11
  - charger U5 (BQ25628) และการตั้งค่า: R21, R18/R19/NTC1, ค่า reset ของ register
  - PMID ผ่าน Q1 ไป +5V และ CN1 (SPS30)
- ทางเหล่านี้ไม่ผ่าน solder jumper ตัวไหนเลย (JP1 ถึง JP8)
- ไม่อยู่ในหัวข้อนี้:
  - ฝั่งเซลล์ตั้งแต่ Pack+ (หัวข้อ `battery`)
  - แรงดันตก DC บนทองแดงของ net ไฟ (หัวข้อ `pdn-3v3`)

ผลจาก `assert_check.py`: **39 assertion: 15 FAIL, 0 WARN, 3 GAP, 0 PENDING, 21 PASS**

## 1. จำลองอะไรไปบ้าง และแต่ละโมเดลบอกอะไรไม่ได้

| ไฟล์ | จำลองอะไร | โมเดลและที่มาของโมเดล | สิ่งที่โมเดลบอกไม่ได้ |
|---|---|---|---|
| `hotplug.cir`, `sweep.py` → `hotplug_sweep.txt`, `hotplug.png` | hot-plug ของ VBUS: overshoot ที่ U5.18, PMID, +5V ที่ CN1 และประจุที่ดึงไป | แหล่งจ่าย step แบบอุดมคติ: 5.25 V (USB 2.0 Table 7-7) และ 5.5 V ใน sweep; สายเป็น R และ L อนุกรม (สมมติ แล้ว sweep 0.5–1.5 µH, 0.05–0.4 Ω); หน้าสัมผัสของ USB1; ฟิวส์ F1 (ขาเข้า USB) ที่ 2 mΩ ซึ่งเป็นค่าต่ำสุดใน R-V3-50 (เปลี่ยนฟิวส์ทั้งสองเป็น BSMD1206L-350 เพื่อชาร์จ 2 A); ทองแดงบนบอร์ดจาก `vbus_copper.txt` และ `parasitics.json`; ตัวเก็บประจุคูณ DC-bias factor ที่สมมติ พร้อม ESR/ESL; RBFET ของ U5 ปิด (มีแค่ body diode); Q1 เป็น PMOS level-1 ที่ Cgs/Cgd คงที่ (ไม่มี datasheet ของ SiA445EDJ ในมือ จึงสมมติแล้ว sweep); SPS30 เป็น input capacitance ที่สมมติ บวกกระแส idle (หน้า 3) | output impedance และ bulk capacitance ของแหล่งจ่ายจริง ซึ่งทั้งสองอย่างทำให้ peak ต่ำลง, contact bounce, capacitance ที่ลดลงเมื่อแรงดันเกิน 5 V (peak จึงออกมาต่ำกว่าจริงเล็กน้อย) และ Q1 ตัวจริง |
| `pmid_otg.cir` | ตอนใช้แบตเตอรี่: PMID_GD ขึ้น Q2 ดึง gate ของ Q1 ผ่าน R16 แล้ว Q1 ก็ต่อ C20 + C47 + SPS30 เข้ากับ PMID | boost เป็น transconductance ที่ clamp ไว้ที่ 2.0 A (BQ25628, SLUSEG4C หน้า 3) crossover สมมติ 20 kHz และ sweep 10–50 kHz Q1 ใช้แบบเดียวกับข้างบน | จังหวะ hiccup ของ boost, ลิมิตแบบ cycle-by-cycle และ PFM รวมถึงว่า charger จะกลับมาทำงานเองหรือจะเคลียร์ EN_OTG |
| `pmid_usb.cir` | ตอนเสียบ USB: การเปิดแบบเดียวกัน | VBUS จากแหล่ง 4.75 V ผ่านสาย 1 µH / 0.1 Ω (สมมติ แล้ว sweep) RBFET เปิด 34 mΩ (หน้า 14) buck อยู่ใน soft start ที่ 0.5 A (สมมติ แล้ว sweep 0–2.27 A) | deglitch ของ comparator ILIM over-current และ poor-source ซึ่ง datasheet ไม่ได้ให้ไว้ bench บอกได้ว่าข้ามเกณฑ์ แต่บอกไม่ได้ว่า charger จะตอบสนองต่อ excursion ยาว 20–40 µs หรือไม่ |
| `ts_thresholds.py` → `ts_thresholds.txt` | อุณหภูมิเซลล์ที่เกณฑ์ TS ทุกตัว รวม tolerance | ตัวแบ่งแรงดันแบบ ratiometric R18/R19/NTC1; NTC จากตาราง R-T ของ Murata (หน้า 17), R25 ±1 %, B ±1 % (หน้า 10); เกณฑ์ min/max จาก SLUSEG4C หน้า 11–13; ตัวต้านทาน ±1 % | self-heating ของ NTC (น้อยมาก เพราะ TS_BIAS เป็น pulse) และ NTC1 อ่านอุณหภูมิบอร์ดใต้ฟิวส์ F2 (แบต) ไม่ใช่ตัวเซลล์ (R-V3-42: ฟิวส์เซลล์ F2 ที่ BAT− ไม่มี pour ใต้ clip; หัวข้อ `battery`) |
| `sw_check.py` + `pp_copper.py` → `sw_node.txt` | ทองแดงของ SW node เทียบกับ SLUSEG4C §11.1 หน้า 76 | DC solver ที่ 20 °C กระแสขด 2.83 A: ชาร์จ 2 A บวกระบบที่ SYS 3.6 V | ความต้านทาน AC, loop inductance, EMI |
| `vbus_copper.py` → `vbus_copper.txt` | ความต้านทาน DC จาก USB1 → ฟิวส์ F1 (ขาเข้า USB) → U5.18 ที่ 2.27 A ซึ่ง bench นำไปใช้ | solver ตัวเดียวกัน | ทาง return ของ ground |
| แถว calc ใน `usb-input.json` | ทุกอย่างที่คิดจบได้ด้วยเลขคณิต รวมถึง tolerance corner | ค่าจาก BOM และ netlist ตัวเลขที่สมมติมีชื่อกำกับอยู่ในบล็อก `assumed` ของไฟล์ | — |

subcircuit ที่ kicad-happy รันเอง (`../auto-sweep/`) แตะหัวข้อนี้ห้าจุด:
- **`decoupling` C12/C30, C20/C47, C3/C6:** แทนด้วย bench แล้ว
- **`protection_device` D7, D8:** แทนด้วย USB-09 ถึง USB-12
- **`voltage_divider` R18/R19:** ไม่ได้รวม NTC1 ไว้ USB-23 ถึง USB-27 ครอบคลุมวงจรจริงแล้ว
- **`rc_filter` R10/C8:** ไม่ใช่ filter R10 คือ pull-up ของ PMID_GD ไปที่ REGN และ C8 คือตัวเก็บประจุของ REGN จึงไม่ต้องมี assertion
- **`rc_filter` R27/C31, R28/C32:** ตัวต้านทานอนุกรมของ USB กับ C31/C32 1 nF ซึ่งไม่ได้ประกอบทั้งคู่ ถ้าประกอบ USB จะใช้ไม่ได้: ข้อ F14

## 2. ผล

**คำในไฟล์นี้**
- **ผล (sim/คำนวณ):** จาก simulation หรือการคำนวณ ไม่ใช่ค่าที่วัดจากบอร์ด ค่าใน [a … b] คือช่วงเมื่อคิดความคลาดเคลื่อนของชิ้นส่วนทุกตัว ส่วน "sweep" คือช่วงเมื่อรัน bench ซ้ำด้วยค่าสมมติหลายค่า
- **corner:** ชุดของความคลาดเคลื่อนและค่าสมมติที่แย่ที่สุด
- **hot-plug:** การเสียบสายที่มีไฟอยู่แล้ว inductance ของสายทำให้ VBUS แกว่งขึ้นเกินแรงดันของแหล่งจ่าย
- **PMID:** node ของ U5 หลัง FET ขาเข้า (RBFET) ซึ่งจ่ายให้ SPS30 ผ่าน Q1 ส่วน **+5V** คือฝั่ง SPS30 ของ Q1
- **OTG (boost):** ตอนไม่ได้เสียบ USB U5 ทำงานกลับทางเพื่อสร้าง 5 V บน PMID จากเซลล์ ให้ SPS30
- **PMID_GD:** ขาออก "PMID ปกติ" ของ U5 ซึ่งสั่ง Q1 เปิดผ่าน Q2
- **ลิมิตขาเข้า (ILIM, IINDPM):** U5 ดึงกระแสไม่เกินค่าที่ต่ำกว่าระหว่างลิมิตของขา ILIM (R21 ตั้งไว้ 2.273 A) กับ register IINDPM
- **VINDPM:** แรงดันขาเข้าที่ U5 รักษาไว้ด้วยการดึงกระแสน้อยลง: 4.6 V ±4 %
- **VREG, ICHG:** แรงดันชาร์จ, กระแสชาร์จ
- **อัตราส่วน TS:** V(TS)/V(TS_BIAS) จาก R18, R19 และ NTC1 เกณฑ์แต่ละตัว (COLD 0 °C, COOL 10 °C, WARM 45 °C, HOT 60 °C) เป็นอัตราส่วน แถวด้านล่างบอกว่าเกณฑ์นั้นตกที่อุณหภูมิเซลล์เท่าไร
- **TS_ISET_WARM, TS_TH4_TH5_TH6:** field ใน register ของ U5: กระแสชาร์จในช่วง warm (45–60 °C ตามค่า reset) และจุดเริ่มของช่วงนั้น
- **hold / trip current:** ฟิวส์ PTC นำ hold current ได้โดยไม่ trip และ trip ที่ trip current
- **VOTG_UVP, VPOORSRC, VPMID_OVP:** ระดับใน U5 สำหรับ "boost รับโหลดไม่ไหว", "แหล่งจ่ายอ่อนเกินไป ให้ถือว่าถอดออกแล้ว" และ "PMID สูงเกินไป PMID_GD เป็น low"
- **hiccup:** boost หยุดแล้วลองใหม่
- **DC-bias derating:** ตัวเก็บประจุ ceramic เสีย capacitance เมื่อมีแรงดัน DC
- **clamp, TLP, HBM, contact discharge:** แรงดันของ TVS ที่กระแสทดสอบ; pulse human-body 2 kV ที่ U4 มี rating (peak 1.33 A); pulse contact 8 kV ของ IEC 61000-4-2 (peak แรก 30 A, 16 A ที่ 30 ns)
- **PWR-52:** กฎ layout via หนึ่งตัวต่อหนึ่งแอมป์ อย่างน้อยสองตัว

**ชิ้นส่วนในไฟล์นี้**
- USB1, GT-USB-7010ASV: connector USB-C; VBUS มี rating 3 A ("drawing" ในตารางคือ drawing ของมัน)
- ฟิวส์ F1 (ขาเข้า USB), BSMD1206L-350: ฟิวส์ PTC แบบคืนตัวได้บน VBUS; hold 2.45 A ที่ 60 °C, trip 7 A (ไม่มี datasheet ในมือ ตัวเลขมาจาก R-V3-50)
- D7, D8, TPD1E05U06 (datasheet SLVSBO7O): ไดโอด ESD บน USB D+ และ D−
- R7, R11, 5.1 kΩ: ตัวต้านทาน CC ที่บอกว่าบอร์ดเป็น sink ของ USB-C
- R27, R28, 22 Ω: ตัวต้านทานอนุกรมบนสายข้อมูล USB ไป U4 (R28 อยู่บน IO14)
- U4, ESP32-C5-MINI-1 (datasheet ของโมดูล v1.4, "MINI-1"): โมดูลประมวลผล
- U5, BQ25628 (datasheet SLUSEG4C): charger และ boost (OTG) ที่สร้าง 5 V ให้ SPS30
- R21, 1.1 kΩ: ตั้งลิมิตขาเข้าของ U5 ที่ขา ILIM
- R18 5.23 kΩ, R19 30.1 kΩ, NTC1 NCP15XH103F03RC (catalogue ของ Murata): วงจร TS ที่บอกอุณหภูมิให้ U5
- L1, 252012CDMCDDS-1R0MC: ขดลวด 1 µH ของ U5
- Q1, SIA445EDJ-T1-GE3: P-FET ที่ต่อ PMID ไป +5V (ไม่มี datasheet ในมือ); Q2, ZVN4106FTA: ขับ gate ของ Q1 ตาม PMID_GD; R16 20 kΩ: ตัวต้านทานที่ gate ของ Q1
- C12 22 µF และ C30 1 µF บน VBUS; C6 10 µF และ C3 0.1 µF บน PMID; C20 47 µF และ C47 1 µF บน +5V
- CN1, HCZZ0032-5: connector ไป SPS30 ซึ่งเป็นเซนเซอร์ฝุ่น PM ของ Sensirion (datasheet v2.0)
- BT1: เซลล์ Cowon INR18490NP (cell spec A0, "Cowon" ในตาราง): ชาร์จที่ 4.20 ± 0.05 V ไม่เกิน 2.6 A ที่ 0–45 °C

| ID | ข้อที่ตรวจ | ผล (sim/คำนวณ) | ลิมิต | ที่มา | สถานะ |
|---|---|---|---|---|---|
| USB-01 | peak ของ VBUS ที่ U5.18 ตอน hot-plug สาย 1.5 µH / 50 mΩ, ฟิวส์ F1 (ขาเข้า USB) 2 mΩ | 8.475 V (sweep 5.25–9.28 V) | ≤ 26 V | SLUSEG4C §7.1 p7 | PASS |
| USB-02 | peak ของ +5V (VDD ของ SPS30) ระหว่าง hot-plug ตอน Q1 ควรปิดอยู่ | 0.337 V (sweep 0–3.68 V) | ≤ 5.5 V | SPS30 v2.0 Table 3 p3 | PASS |
| USB-03 | TVS บน VBUS: ใน netlist ไม่มี | ดู `done` | ตรวจด้วยตา | netlist; SLUSEG4C p7 | PASS |
| USB-04 | capacitance ที่พอร์ต USB เห็นตอนเสียบอยู่ในลิมิตของ USB 2.0 ไหม (C12 + C30 + C6 + C3 หลัง DC-bias derating; C6 และ C3 ผ่าน body diode ของ RBFET) | 16.29 µF [9.19 … 25.29] | ≤ 10 µF; ถ้ามากกว่านี้กระแสกระชากตอนเสียบจะสูงขึ้น | USB 2.0 §7.2.4.1 | FAIL, ยังอยู่ในฐานะ note (ข้อ F5): v2 ก็เป็นแบบเดียวกัน และไม่มี requirement เรื่อง USB compliance เขียนไว้ |
| USB-05 | ตอนเสียบดึงประจุใน 2 ms แรกเท่าไร คิดเป็น capacitance เทียบเท่า (รวมส่วนที่ Q1 ปล่อยเข้า C20) | 20.2 µF (sweep 15.0–40.8) | ≤ 10 µF | USB 2.0 §7.2.4.1 | FAIL, ยังอยู่ในฐานะ note (ข้อ F5) |
| USB-06/07 | Rd บน CC1 (R7) และ CC2 (R11) | 5.1 kΩ [5.05 … 5.15] | 4.59 … 5.61 kΩ | Type-C Rd 5.1 kΩ ±10 % | PASS |
| USB-08 | บอร์ดดึงไม่เกิน 500 mA จากแหล่ง USB ที่ระบุชนิดไม่ได้ไหม (ไม่ได้อ่าน CC และ U5 ไม่มีการตรวจ D±) | ดึงได้ถึง 2.273 A [2.025 … 2.525] ตามลิมิตขาเข้าที่ R21 ตั้ง | ≤ 0.5 A; พอร์ต PC หรือ adapter 500 mA อาจตัดด้วยลิมิตกระแสของตัวเอง | USB 2.0 §7.2.1 | FAIL, ยังอยู่ (ข้อ F3): เป็นการตัดสินใจระดับ product แล้วตั้งใน GO firmware |
| USB-09 | VRWM ของ D7/D8 เทียบกับระดับสูงสุดของ D± | 3.46 V | ≤ 5.5 V | SLVSBO7O p7; R-V3-13 (ยกไฟขาออก U8 เป็น 3.31 V) | PASS |
| USB-10 | ไดโอด ESD D7/D8 กด D± ของ USB ให้ต่ำกว่า rating ไฟเลี้ยงของ U4 ระหว่างโดน discharge ได้ไหม | clamp 10 V ที่ 1 A | ≤ 3.6 V ซึ่งเป็น rating ของ VDD33 ของ U4 | TPD1E05U06 (SLVSBO7O) p7; MINI-1 v1.4 Tables 6-1, 6-3 | FAIL, review ถอนแล้ว (R-08): ไม่มี TVS ตัวไหน clamp ได้ถึง rating ของไฟเลี้ยง; USB-11 ซึ่งดูกระแสที่หลุดผ่าน R28 คือข้อตรวจจริงและผ่าน |
| USB-11 | กระแสที่หลุดเข้า IO14 ของ U4 ผ่าน R28 ที่ contact 8 kV (16 A) | 0.855 A | ≤ 1.333 A (peak ของ HBM 2 kV) | MINI-1 v1.4 §12.2 p58; IEC 61000-4-2 Table 2 | PASS |
| USB-12 | capacitance บน USB_D+ | 10.2 pF | ≤ 100 pF | USB 2.0 Table 7-7 | PASS |
| USB-13 | IINREG เทียบกับ rating ของ VBUS ของ USB1 | 2.273 A [2.025 … 2.525] | ≤ 3 A | GT-USB-7010ASV drawing item 1; SLUSEG4C p11, p23 | PASS |
| USB-14 | ฟิวส์ F1 (ขาเข้า USB) อยู่ต่ำกว่า hold current ที่ลิมิตขาเข้า ที่ 60 °C ไหม | กระแสผ่าน 2.273 A [2.025 … 2.525]: 93 % [83 … 103 %] ของ hold 2.45 A | ≤ 2.45 A ซึ่งเป็น hold ที่ 60 °C; ถ้าเกินฟิวส์อาจค่อย ๆ trip | R-V3-50; SPEC-SHEET §11 | FAIL, ยังอยู่; review ลดข้อ F4 เป็น note: ลิมิตขาเข้าเกิดเฉพาะตอน peak และกระแสต่อเนื่อง 1.89 A คือ 77–86 % ของ hold |
| USB-15 | ฟิวส์ F1 (ขาเข้า USB): 1.89 A ต่อเนื่อง / hold current ที่ 60 °C | 0.771 | ≤ 1 | R-V3-50 | PASS |
| USB-16 | ฟิวส์ F1 (ขาเข้า USB) ยังรับกระแสชาร์จได้ไหมเมื่อเกิน 60 °C (ห้อง 45 °C + บอร์ดร้อนขึ้น 26 K = 71 °C) | — | hold ที่ 71 °C ต้องไม่น้อยกว่ากระแสขาเข้า: ไม่รู้ค่า | ไม่มี datasheet ของ BSMD1206L ในมือ | GAP: ต้องมี datasheet หรือวัดอุณหภูมิของฟิวส์ระหว่างชาร์จ 2 A ที่ 45 °C |
| USB-17 | ฟิวส์ F1 (ขาเข้า USB) trip ก่อนเกิน rating 3 A ของ USB1 ไหม | trip ที่ 7 A (25 °C) | ≤ 3 A; ถ้าเกินฟิวส์ไม่ได้ป้องกัน connector | R-V3-50; GT-USB-7010ASV drawing item 1 | FAIL, ยังอยู่ในฐานะ note ที่รู้อยู่แล้ว (ข้อ F10) |
| USB-18 | ขา ILIM ต้องมี RC filter ตามที่ TI กำหนดไหม เมื่อลิมิตขาเข้าเกิน 2 A และขดลวด 1 µH | — (ไม่ได้ใส่ filter) | TI กำหนด 1.2 kΩ + 330 nF เมื่อเกิน 2 A กับขดลวด 2.2 µH; ไม่ได้เขียนไว้สำหรับ 1 µH | BQ25628 (SLUSEG4C) §8.3.3.4 p23 | GAP: ต้องได้คำตอบจาก TI หรือวัด ripple ของ ILIM |
| USB-19 | ค่า reset ของ VREG 4.20 V ±0.4 % เทียบกับเซลล์ | 4.183 … 4.217 V | ≤ 4.25 V | SLUSEG4C p9, p45; Cowon A0 p4 item 4.5 | PASS |
| USB-20 | ICHG 2 A ที่ GO firmware เขียน ±5.5 % เทียบกับเซลล์ | 1.89 … 2.11 A | ≤ 2.6 A | SLUSEG4C p10; Cowon item 4.9 | PASS |
| USB-21 | VINDPM − VREG เทียบกับ VSLEEP | 0.199 … 0.601 V | ≥ 0.085 V | SLUSEG4C p9, p11, p23 | PASS |
| USB-22 | จากแหล่งที่ค่าต่ำสุดของ USB (4.75 V ไม่มีสาย) VBUS ที่ U5 ยังสูงกว่า VINDPM ไหม เพื่อให้ชาร์จได้ถึง 2 A | 4.575 … 4.61 V ที่ U5 | ≥ 4.784 V ซึ่งเป็นค่าสูงสุดของ VINDPM; ถ้าต่ำกว่านี้ U5 จะดึงกระแสน้อยลงและชาร์จช้าลง | USB 2.0 Table 7-7; BQ25628 (SLUSEG4C) p11 | FAIL, ยังอยู่ ยอมรับแล้ว (ข้อ F8) |
| USB-23 | หยุดชาร์จเมื่อเซลล์เย็นกว่า 0 °C ไหม | หยุดที่ −0.2 °C ค่า typical หรือที่ไหนก็ได้ระหว่าง −2.5 ถึง +2.0 °C เมื่อคิด tolerance (อัตราส่วน TS 0.7321 [0.7271 … 0.7371]) | หยุดภายใน 0 °C (อัตราส่วน ≥ 0.738); เซลล์ยอมให้ชาร์จที่ 0–45 °C | BQ25628 (SLUSEG4C) p11; Murata p10, p17; Cowon item 4.14 | FAIL, ยังอยู่ในฐานะ note (ข้อ F9): ที่ corner แย่ที่สุดยังชาร์จด้วยกระแส 20 % ลงไปถึง −2.5 °C |
| USB-24 | ด้วยค่า reset ของ register ของ charger หยุดชาร์จเมื่อเกิน 45 °C ไหม | ไม่หยุด: หยุดที่เกณฑ์ HOT 58.2–61.9 °C; ช่วง 45 ถึง 60 °C ยังชาร์จเต็มกระแส โดย VREG ต่ำลง 200 mV (อัตราส่วน TS ที่ 45 °C 0.4469 [0.4405 … 0.4534]) | หยุดภายใน 45 °C (อัตราส่วน ≤ 0.339); เซลล์ยอมให้ชาร์จที่ 0–45 °C | BQ25628 (SLUSEG4C) p13, p54; Cowon item 4.14 | FAIL, ยังอยู่ (ข้อ F2): ตั้งใน GO firmware |
| USB-25 | ตั้ง TS_ISET_WARM = 00b อย่างเดียว (หยุดชาร์จในช่วง warm ซึ่งเริ่มที่ 45 °C) หยุดชาร์จภายใน 45 °C ไหม | หยุดที่ 43.3–46.5 °C (อัตราส่วนเดียวกับ USB-24) | หยุดภายใน 45 °C (อัตราส่วน ≤ 0.443) | BQ25628 (SLUSEG4C) p13, p54 | FAIL, ยังอยู่ (ข้อ F2): ตั้ง TS_TH4_TH5_TH6 = 000b เพิ่ม แล้วจะได้ 38.4–41.4 °C (USB-26 ผ่าน) |
| USB-26 | TH5 40 °C (000b) + TS_ISET_WARM=00b | ค่าเดียวกัน | ≤ 0.479 | SLUSEG4C p13, p55 | PASS |
| USB-27 | กระแส TS_BIAS ตอน NTC ลัดวงจร | 0.994 mA | ≤ 2.5 mA | SLUSEG4C p14, p27 | PASS |
| USB-28 | ทองแดง SW เทียบกับ DCR ของขด | 1.85 mΩ = 5 % | ตรวจด้วยตา | SLUSEG4C §11.1 item 5 | PASS |
| USB-29/30 | via ของ SW ที่ U5.16 / L1.1 จำนวนต่อแอมป์ | 2.47 / 1.77 | ≥ 1 | PWR-52; SLUSEG4C §11.1 | PASS |
| USB-31 | net อื่นที่อยู่ในเกาะ SW; ระยะห่างของ SDA/SCL | ดู `done` | ตรวจด้วยตา | SLUSEG4C §11.1 items 5, 8 | PASS |
| USB-32 | แรงดัน gate ของ Q1 (−4.89 ถึง −5.19 V ตอน boost) อยู่ใน rating ของ Q1 ไหม | — | rating VGS ของ SiA445EDJ: ไม่รู้ค่า | ไม่มี datasheet ของ SiA445EDJ ในมือ | GAP: ต้องมี datasheet ของ SiA445EDJ |
| USB-33 | ตอนใช้แบต PMID ยังสูงกว่าระดับ overload ของ boost ไหม ตอน Q1 ต่อ C20, C47 และ SPS30 เข้ามา | ต่ำสุด 1.75 V (sweep 1.31–2.93) | ≥ 3.4 V; ต่ำกว่านี้ boost หยุดแล้วลองใหม่ (hiccup) | BQ25628 (SLUSEG4C) p14, p35 | FAIL, review ให้เป็น GAP จนกว่าจะวัด (R-09): Q1 และ loop ของ boost เป็นค่าสมมติ; วัด PMID, +5V, VBUS และ PMID_GD บนบอร์ด v2 |
| USB-34 | ตอนเสียบ USB กระแสกระชากบน VBUS ยังต่ำกว่าระดับ input over-current ของ U5 ไหม ตอน Q1 เปิด | peak 7.52 A (4.46–8.78) | ≤ 2.28 A (ขา ILIM เกิน 0.9 V); ถ้าเกิน PMID_GD อาจตกและ SPS30 ดับแล้วติดใหม่ | BQ25628 (SLUSEG4C) p23, p35 | FAIL, review ให้เป็น GAP จนกว่าจะวัด (R-09): วัดแบบเดียวกับ USB-33; ดู review R-06 ด้วย |
| USB-35 | ตอนเสียบ USB VBUS ยังสูงกว่าระดับ poor-source ไหม ตอน Q1 เปิด | ต่ำสุด 3.358 V (2.75–4.02) | ≥ 3.75 V; ต่ำกว่านี้ U5 ถือว่าแหล่งจ่ายถูกถอดออก | BQ25628 (SLUSEG4C) p9, p34 | FAIL, review ให้เป็น GAP จนกว่าจะวัด (R-09): วัดแบบเดียวกับ USB-33 |
| USB-36 | ตอนเสียบ USB PMID ขึ้นไปถึงแรงดันที่ SPS30 ไม่มี rating รองรับได้ไหม ขณะที่ Q1 ยังนำไฟอยู่ | ได้ถึง 6.0 V: Q1 ปิดก็ต่อเมื่อเกิน VPMID_OVP 5.5/5.75/6.0 V | ≤ 5.5 V ซึ่งเป็น absolute maximum ของ SPS30 | BQ25628 (SLUSEG4C) p9; SPS30 Table 3 | FAIL, ยังอยู่ในฐานะ note (ข้อ F6) |
| USB-37 | VOTG 5.04 V ±3 % เทียบกับช่วงของ SPS30 | 4.889 … 5.191 V | 4.5 … 5.5 V | SLUSEG4C p14, p47; SPS30 Table 2 | PASS |
| USB-38 | ชาร์จที่ลิมิตขาเข้าจากแหล่งที่อ่อนจนตกลงไปที่ VINDPM SPS30 ยังได้ไฟ 4.5 V ไหม | 4.523 V [4.33 … 4.715] | ≥ 4.5 V ซึ่งเป็นค่าต่ำสุดของ SPS30; ต่ำกว่านี้ SPS30 อาจแจ้ง error ของพัดลมหรือเลเซอร์ และค่าที่อ่านอาจ drift | BQ25628 (SLUSEG4C) p11, p14; SPS30 Table 2 | FAIL, ยังอยู่ในฐานะ note (ข้อ F7) |
| USB-39 | กระแสตอนพัดลมของ SPS30 เริ่มหมุน เทียบกับ rating ของ OTG | 80 mA | ≤ 2 A | SPS30 Table 2; SLUSEG4C p3 | PASS |

มาตรฐาน (USB 2.0, Type-C, IEC 61000-4-2) ไม่มีใน `documents/` ตัวเลขของมาตรฐานจึงอ้างตามเลขข้อ

## 3. ข้อที่พบ (finding) เรียงจากร้ายแรงที่สุด

ไม่มี finding ระดับ `stop` มี `fix` 4 ข้อ และ `note` 10 ข้อ หลัง review: `fix` 2 ข้อ (F2, F3), F1 ยังพิสูจน์ไม่ได้จนกว่าจะวัด, `note` 11 ข้อ

| ID | assertion หรือขา | หลักฐาน | ผลต่อบอร์ด | ความรุนแรง | วิธีแก้ |
|---|---|---|---|---|---|
| F1 | USB-33/34/35 (Q1, C20, R16) | Q1 ต่อ C20 47 µF + C47 + SPS30 เข้ากับ PMID ในราว 20 µs; ตอน OTG: PMID 1.75 V (1.31–2.93) เทียบกับ VOTG_UVP 3.4 V; ตอนเสียบ USB: 7.5 A (4.5–8.8) เทียบกับระดับ over-current ของ ILIM 2.28 A และ VBUS 3.36 V (2.75–4.02) เทียบกับ VPOORSRC 3.6–3.75 V; ทุก corner ของ sweep fail อย่างน้อยสองในสามข้อ | **ตอนใช้แบตเตอรี่:** ทุกครั้งที่เปิด OTG ให้ SPS30 boost จะ hiccup จากนั้น SPS30 ติดได้หลังลองใหม่หนึ่งครั้งหรือมากกว่า (C20 เก็บประจุจากแต่ละรอบไว้) ไม่อย่างนั้น charger ก็เคลียร์ EN_OTG ทิ้ง **ตอนเสียบ USB:** หลังเสียบราว 250 ms PMID_GD อาจตก และ charger อาจเริ่มลำดับตอนเสียบใหม่ SPS30 จึงดับแล้วติดใหม่ ถ้าเซลล์หมด SYS จะตกทุกครั้งที่เริ่มใหม่ (ไม่ได้จำลอง) วงจรนี้คือวงจรของ v2 ที่ไม่ได้เปลี่ยนเลย | fix → **ยังพิสูจน์ไม่ได้ เป็น GAP จนกว่าจะวัด** (review R-09: Q1 และ loop ของ boost เป็นค่าสมมติ; v2 ซึ่งใช้วงจรเดียวกันผลิตอยู่) | วัดบนบอร์ด v2 ก่อน: PMID, +5V, VBUS และ PMID_GD ถ้า GO firmware ลด IINDPM (ข้อ F3) เกณฑ์ input over-current จะลงมาอยู่ที่ 108 % ของค่านั้น และกรณีเสียบ USB จะแย่ลง (review R-06) ตัวเก็บประจุ gate-drain 22 nF คู่กับ R16 100K แก้การเปิดได้ (PMID ≥ 5.03 V, VBUS ≥ 4.66 V) แต่ Q1 จะไปเปิดตอนเสียบแทน (+5V ขึ้นถึง 4.56 V เทียบเท่า 46 µF) ทางเลือก:<br>- ลด C20 เหลือ ≤ 4.7 µF หรือไม่ประกอบ ถ้า input capacitance ของ SPS30 เองมีค่าน้อย พอเอา C20 ออก: PMID ≥ 4.16 V, VBUS ≥ 4.39 V<br>- load switch ที่คุม rise time ได้ สั่งด้วย PMID_GD<br>- Miller capacitor บวกวงจรดึง gate ค้างไว้แรง ๆ ตอน PMID_GD เป็น low<br>เลือกทางไหนก็ต้องรัน bench ทั้งสามใหม่ |
| F2 | USB-24/25 (TS) | ถ้าใช้ค่า reset การชาร์จจะหยุดที่ TH6 (58.2–61.9 °C) ระหว่าง 45 ถึง 60 °C ICHG คงเดิม (TS_ISET_WARM=11b, หน้า 54) และ VREG ลดลง 200 mV แต่เซลล์ยอมให้ชาร์จที่ 0–45 °C (Cowon หน้า 4, item 4.14) ตั้ง TS_ISET_WARM=00b อย่างเดียวจะตัดที่ 43.3–46.5 °C | เครื่องที่ร้อนจะชาร์จ 2 A ทั้งที่เกินอุณหภูมิที่เซลล์รับได้: เซลล์เสื่อมเร็วขึ้นและบวม | fix (review ยืนยัน) | GO firmware (register ของ charger): ตั้ง TS_TH4_TH5_TH6=000b และ TS_ISET_WARM=00b ซึ่งจะตัดที่ 38.4–41.4 °C แล้วเพิ่มลงในหัวข้อ "Firmware impact" ของ requirements.md |
| F3 | USB-08 (R21, CC) | ลิมิตขาเข้า 2.03–2.53 A ชาร์จ 2 A ดึงกระแส 1.89 A ส่วนลิมิตของแหล่งที่ระบุชนิดไม่ได้คือ 500 mA (USB 2.0 §7.2.1) R7/R11 ต่อลง GND อย่างเดียว และ BQ25628 ไม่มีการตรวจ D± | ถ้าเสียบพอร์ต PC หรือ adapter 500 mA ลิมิตกระแสของพอร์ตจะ trip (พอร์ตหลุดแล้ว enumerate ใหม่ หรือ laptop ขึ้นเตือน) ไม่ก็ VBUS ตกลงไปที่ VINDPM | fix (review ยืนยันว่าเป็นการตัดสินใจระดับ product) | GO firmware: เริ่ม IINDPM ที่ 500 mA และเพิ่มเฉพาะเมื่อไม่มี USB host มา enumerate บอร์ด และ VBUS_ADC ยังอยู่เหนือราว 4.6 V หรือให้ 2 A เป็นค่าที่ผู้ใช้ตั้งเอง ก่อนเลือก (review R-06): เกณฑ์ input over-current ของ U5 คือ 108 % ของ IINDPM ซึ่งเท่ากับ 0.54 A ที่ 500 mA และการเปิด Q1 กับ TX burst ต้องอยู่ต่ำกว่านั้น ให้รัน `pmid_usb.cir` ใหม่ที่ IINDPM แต่ละค่าที่เสนอ และทำ bench test ของ R-V3-19 บนบอร์ด v2 รุ่นถัดไป: ต่อ CC1/CC2 เข้าขา ADC |
| F4 | USB-14 (ฟิวส์ F1, ขาเข้า USB) | ที่ลิมิตขาเข้า ฟิวส์ F1 (ขาเข้า USB) ทำงานที่ 93 % ของ hold current ที่ 60 °C (2.45 A) และที่ 103 % ที่ corner (2750 A·Ω / 1089 Ω = 2.53 A) | วันที่อากาศร้อน ฟิวส์ F1 (ขาเข้า USB) อาจค่อย ๆ trip ระหว่างชาร์จที่ลิมิตขาเข้า การชาร์จจะชะลอลง แล้วกลับมาเมื่อฟิวส์เย็นลง ไม่มีอะไรเสียหาย | fix → **note** (review: ลิมิตขาเข้าเกิดเฉพาะตอน peak และ PTC ตอบสนองในระดับนาที กระแสต่อเนื่อง 1.89 A คือ 77–86 % ของ hold) | ถ้าต้องการ: GO firmware ตั้ง IINDPM = 2.2 A เพราะกระแสขาเข้าคือค่าที่ต่ำกว่าระหว่างขา ILIM กับ IINDPM (หน้า 23) ซึ่งทำให้เกณฑ์ over-current อยู่ที่ 2.38 A (review R-06) หรือเปลี่ยน R21 เป็น 1.2K |
| F5 | USB-04/05 | 16.3 µF ตอนเสียบ (9.2–25.3 µF) เทียบเท่า 20 µF ใน bench (15–41 µF) เทียบกับ 10 µF (§7.2.4.1) | peak ตอนเสียบ 8–23 A พอร์ตข้างเคียงบน hub แบบ bus-powered อาจไฟตก และ inrush test ของ USB-IF ไม่ผ่าน v2 ก็เป็นแบบเดียวกัน และไม่มี requirement เรื่อง USB compliance เขียนไว้ | note | เฉพาะถ้า compliance กลายเป็น requirement: ใช้ input switch ที่จำกัด inrush |
| F6 | USB-36 | PMID_GD จะตกก็ต่อเมื่อเกิน VPMID_OVP 5.5/5.75/6.0 V (หน้า 9) ส่วน absolute maximum ของ SPS30 คือ 5.5 V | แหล่งจ่าย 5.5–6.0 V ทำให้ SPS30 ทำงานที่หรือเกิน absolute maximum | note | ใส่ clamp ที่ +5V ถ้าเรื่องนี้สำคัญ |
| F7 | USB-38 | PMID = VINDPM − 2.27 A × 34 mΩ = 4.52 V ค่า typical และ 4.33 V ที่ corner เทียบกับค่าต่ำสุด 4.5 V ของ SPS30 | ระหว่างชาร์จจากแหล่งจ่ายที่อ่อน SPS30 อาจตั้ง status bit ของพัดลมหรือเลเซอร์ และค่าที่อ่านอาจ drift | note | เป็นการแลกกันกับข้อ F8: ยก VINDPM เป็น 4.76 V ทำให้ PMID ≥ 4.5 V แต่ U5 จะลดกระแสขาเข้าเร็วขึ้นเมื่อแหล่งจ่ายอ่อน แหล่งจ่ายเกรดต่ำที่ชาร์จได้ถึง 2 A จะยิ่งน้อยลง ถ้าลด IINDPM เฉพาะตอน SPS30 วัด จะไม่เสียเรื่องนั้น แต่ไปเสียเวลาชาร์จแทน |
| F8 | USB-22 | แหล่ง 4.75 V ไม่มีสาย U5 เห็น 4.58–4.61 V เทียบกับ VINDPM ที่สูงได้ถึง 4.784 V | แหล่งจ่ายเกรดต่ำชาร์จไม่ถึง 2 A | note | ยอมรับ ถ้ายก VINDPM ตามข้อ F7 ข้อนี้จะแย่ลง |
| F9 | USB-23 | เกณฑ์ COLD ตกอยู่ระหว่าง −2.5 ถึง +2.0 °C | ที่ corner แย่ที่สุด charger ยังชาร์จที่ 20 % ของ ICHG (TS_COOL) ลงไปจนถึง −2.5 °C | note | TH1 ตั้งให้สูงกว่า 0 °C ไม่ได้ ตั้ง TS_ISET_COOL=00b ก็เสียช่วง 0–10 °C ไป หรือยอมรับ |
| F10 | USB-17 | ฟิวส์ F1 (ขาเข้า USB) trip ที่ 7 A ส่วน USB1 มี rating 3 A | ฟิวส์ F1 (ขาเข้า USB) ไม่ได้ป้องกัน connector เรื่องนี้รู้อยู่แล้ว (R-V3-16: ชาร์จ 2 A จาก USB) R-V3-50 ยกกระแส trip จาก 5.2 A เป็น 7 A | note | ใช้ eFuse ในรุ่นหลัง |
| F11 | USB-10/11 | clamp อยู่ที่ 10 V ที่ 1 A และราว 23 V ที่ 16 A กระแสที่หลุดผ่าน R28 คือ 0.85 A ที่ 16 A และราว 1.36 A ที่ peak แรก 30 A เทียบกับ peak 1.33 A ของ pulse HBM 2 kV **กรณีที่ใช้ตัดสินคือจุด 16 A (USB-11):** pulse HBM ที่ U4 มี rating ขึ้นในไม่กี่ ns และลดลงในราว 150 ns ใกล้กับช่วงตัวของ pulse IEC แถว 30 ns ส่วน peak แรก 30 A ยาวแค่ราว 1 ns และค่าประมาณที่ peak นั้นเกินไป 2 % | เป็นแค่ค่าประมาณ ถ้าเสียจะเห็นเป็นพอร์ต USB ที่ตายหรือรั่วหลังโดน discharge | note (แถว USB-10 ของข้อนี้ review ถอนแล้ว R-08) | ทดสอบ IEC 61000-4-2 บน prototype |
| F12 | USB-02 | step ของ PMID ส่งผ่าน Cgd ของ Q1 มาได้ โดยมีแค่ 35 kΩ ยึด gate ไว้ +5V ขึ้นไป 0.42 V ค่า typical และ 2.8–3.7 V ถ้า Cgd สูงและ threshold ต่ำ | SPS30 เห็นแรงดันระดับ brown-out ตอนเสียบ | note | วิธีแก้ของข้อ F1 ครอบคลุมข้อนี้แล้ว |
| F13 | USB-28–31 | จำนวน via ผ่าน via ที่รับกระแสมากที่สุดรับ 1.11 A (drill 0.35 mm) และ 1.09 A (0.4 mm) มี via ของ /QON อยู่ในเกาะ SW บน In2 SDA และ CHG_INT ห่างจากทองแดง SW 0.25 mm ส่วน SCL 0.35 mm | ไม่น่ามีผลอะไร | note | ไม่ต้องทำ |
| F14 | C31/C32 (DNP) | ตัวละ 1 nF บน D± เทียบกับลิมิต 100 pF (Table 7-7) | ถ้าประกอบ USB จะใช้ไม่ได้ | note | อย่าประกอบ |

## 4. เทียบกับผลรอบก่อน

- **Switch node** (sw-node-2026-11-23 บอร์ด 3.0 ก่อนและหลังการแก้ในวันนั้น ตอนนี้ 3.1):
  - ความต้านทานทองแดง 9.40 → 4.38 → **1.85 mΩ** คือ 27 → 13 → 5 % ของ DCR ของขด
  - via ที่ U5.16: 2 → **7**, via ที่รับกระแสมากที่สุด 1.96 → **1.11 A**
  - via ที่ L1: 3 → **5**, via ที่รับกระแสมากที่สุด 1.79 → **1.09 A**
  - เกาะบน In2: พื้นที่ตาม outline 10.6 → 14.2 mm², พื้นที่ทองแดง 9.5 → 12.3 mm²
  - via ของ net อื่นในเกาะ: GND อย่างเดียว → GND บวก /QON หนึ่งตัว
  - ระยะถึงทองแดง SW: SDA 0.11 → 0.25 mm, SCL 0.77 → 0.35 mm, CHG_INT 0.17 → 0.25 mm
  - สาเหตุ: re-layout C (R-V3-47 ถึง R-V3-59: ขั้นตอน re-layout ช่วง 2026-11-23 ถึง 11-27)
  - สคริปต์ที่ย้ายมายังใช้การตรวจแบบต่อ via ตัวเดิม จึงยังพิมพ์ FAIL ออกมา ส่วน assertion ใช้จำนวน via ตาม PWR-52 และผ่าน
- **แถว VBUS:** USB1 → ฟิวส์ F1 (ขาเข้า USB) จาก 1.8 → **1.76 mΩ** และฟิวส์ F1 (ขาเข้า USB) → U5 จาก 6.5 → **6.60 mΩ** (15.0 mV ที่ 2.27 A) แทบไม่เปลี่ยน
- **ฟิวส์ F1 (ขาเข้า USB) ที่ 60 °C:** 93 % ที่ KILIM ค่า typical เท่าเดิม และ 103 % ที่ tolerance corner (ใหม่) ค่า 108 % ที่ 70 °C ของรอบก่อนใช้ตัวเลขที่ requirements.md ไม่ได้อ้างที่มา ตอนนี้จึงเป็น GAP USB-16

## 5. เรื่องที่ยังสรุปไม่ได้ และอะไรจะทำให้สรุปได้

- **USB-32 และค่ากระจายของ Q1:** ต้องมี datasheet ของ SiA445EDJ
- **ข้อ F1: charger ตอบสนองต่อ excursion ยาว 20–40 µs หรือไม่?** datasheet ไม่ได้ให้เวลา deglitch และหน้า 23 กับหน้า 35 เขียนเรื่อง PMID_GD ขัดกัน (ใช้หน้า 35) จับ scope บนบอร์ด v2 ก็จะรู้
- **review R-06, IINDPM กับเกณฑ์ input over-current:** รัน `pmid_usb.cir` ใหม่ด้วย IVBUS_OCP = 1.08 × IINDPM สำหรับ IINDPM แต่ละค่าที่เสนอ และทดสอบ TX burst ตาม R-V3-19 บนบอร์ด v2 (ยก R35 ออก)
- **input capacitance ของ SPS30:** วัดด้วย current probe ที่ CN1.1 ระหว่างเปิด ก็จะรู้
- **USB-16:** ต้องมี datasheet ของ BSMD1206L หรือวัดอุณหภูมิของฟิวส์ F1 (ขาเข้า USB) ระหว่างชาร์จ 2 A ที่ 45 °C
- **USB-18:** ต้องได้คำตอบจาก TI หรือวัด ripple ของ ILIM บน bench
- **ค่าที่แท้จริงของ USB-04:** ต้องมี DC-bias curve จากผู้ผลิต ที่ factor ค่า nominal ข้อนี้ fail และผ่านเฉพาะที่ corner ที่ derate มากที่สุด

## 6. วิธีรันใหม่

รันจาก root ของ repository:

```
S=<ee-review>/scripts KPY=<KiCad python3> sh design/airgradient-go-main/simulation/usb-input/run.sh
```

`run.sh` ทำอะไรบ้าง:
1. copy project ไปไว้ในโฟลเดอร์ชั่วคราว ถ้าไม่มี `.kicad_dru` จะใช้ rule จาก `design/airgradient-go-main/layout/project_rules.dru`
2. dump บอร์ดด้วย `dump.py` โดยใช้ zone fill ที่บันทึกไว้ บน snapshot นี้ผล dump ตรงกับ `IN/board.json` ทุก byte
3. รัน `sw_check.py`, `vbus_copper.py`, `ts_thresholds.py`, `assert_check.py` (กับ `--blocks design/airgradient-go-main/blocks`) และ `sweep.py`

ข้อมูลจาก netlist ได้มาจาก:

```
kicad-cli sch export netlist --format kicadxml PCB/airgradient-go-main/airgradient-go-main.kicad_sch
```

*เขียนโดย agent `usb-input` แล้ว orchestrator บันทึกลงไฟล์นี้ เพราะในระบบนี้ subagent เขียนไฟล์ `.md` ไม่ได้*

## รูป (รอบแรก บอร์ด 8c3e6696)

![เสียบ VBUS ขณะมีไฟ: overshoot ที่ขาเข้า charger](hotplug.png)

*เสียบ VBUS ขณะมีไฟ: overshoot ที่ขาเข้า charger*

![การเปิด PMID → Q1 → SPS30 ทั้งตอนใช้ boost จากแบตและตอนเสียบ USB](pmid_switchon.png)

*การเปิด PMID → Q1 → SPS30 ทั้งตอนใช้ boost จากแบตและตอนเสียบ USB*
