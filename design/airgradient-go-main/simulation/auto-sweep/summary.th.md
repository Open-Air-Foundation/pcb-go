# sweep subcircuit ของ kicad-happy บอร์ดหลัก GO 3.1

ฉบับภาษาอังกฤษอยู่ที่ [`summary.md`](summary.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ

ส่วนอัตโนมัติของ ee-review ขั้น 2 และ 3: kicad-happy 1.3.0 หา RC/LC filter, divider, decoupling bank, คริสตัล และวงจรทำนองนี้ใน schematic ที่วาดไว้ แล้ว simulate ทีละวงแยกกัน รันสองรอบ รอบแรกใช้ Monte Carlo 100 sample (tolerance แบบ uniform) รอบที่สองใส่ parasitics ของทองแดงที่ route จริง

แบบที่ใช้: branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของบอร์ด `8c3e6696`, sha1 ของ schematic หลัก `1039b1a5`

## รันซ้ำ 2026-12-01 บนบอร์ด 842d8600 (load switch เหลือแค่ GNSS)

รันใหม่บน working tree ที่ load switch จ่ายแค่ GNSS (sha1 บอร์ด `842d8600`, sha1 schematic หลัก `abdac7e8`; เพิ่ม D9, R79, R80, U27, C91, U9 เป็น 3.3 V, S12_EN ต่อเข้า U17 P7) ไฟล์ `sim-sch-mc.json` กับ `sim-routed.json` ตอนนี้เป็นผลของรอบนี้

- **ผลเท่าเดิม:** 50 subcircuit ผ่าน 47, warning 2, fail 0, ข้าม 1 ทั้งสองรอบ (Monte Carlo และใส่ parasitics) เหมือนบอร์ด 8c3e6696
- **ที่เปลี่ยน:** decoupling ของ VDD_GPS ตอนนี้เป็น C65 กับ C91 (C91 คือ 0.1 uF ของ U27) ผ่าน ส่วน sense filter ของ gauge ถูกจับคู่เป็น C10 กับ R6/R9 แทน C5 กับ R6/R9 เป็นวงจรเดิมที่อ่านคนละลำดับ และผ่าน
- **ยังไม่เกี่ยวเหมือนเดิม:** warning สองตัวคือวงจร match ของสายอากาศ GNSS (L4, L5, C86)
- ชิ้นใหม่ของ UART (D9 กับ R79, U27) และ R80 ไม่ใช่ subcircuit ที่ sweep นี้รู้จัก ดูผลใน load-switch กับ buses-levels แทน

## สรุป

- **ต้องตัดสินหรือตั้งค่า:** ไม่มี sweep นี้ไม่เจอปัญหาที่แปดหัวข้อยังไม่มี
- **warning สองข้อ** คือวง match ของเสา GNSS (L4, L5, C86) ที่เครื่องมืออ่านเป็น filter ของทางไฟ จึงไม่เกี่ยว
- **ต้องวัด:** S11 ของเสา GNSS บนบอร์ด 3.1 (ที่วัดไปแล้วเป็นบอร์ด 3.0)
- **ผล** ได้จาก simulation ไม่ใช่ค่าที่วัดจากบอร์ด

| รอบ | ไฟล์ | ผล |
|---|---|---|
| schematic, Monte Carlo 100 sample | `sim-sch-mc.json` | 50 subcircuit: 47 pass, 2 warn, 0 fail, 1 skip |
| ใส่ parasitics จากลายที่ route จริง | `sim-routed.json` | 50 subcircuit: 47 pass, 2 warn, 0 fail, 1 skip |

เครื่องมือนี้ไม่รู้ว่าวงจรแต่ละวงมีไว้ทำอะไร เห็นตัวต้านทานอยู่ข้างตัวเก็บประจุก็อ่านเป็น filter หมด ใช้ tolerance ค่า default สมมติ stray แบบทั่วไป และนับชิ้นที่ไม่ได้ประกอบรวมเข้าไปด้วย ผลแต่ละข้อจึงต้องจับคู่กับ assertion ในหัวข้อใดหัวข้อหนึ่งจากแปดหัวข้อ หรือแสดงว่าไม่เกี่ยว ตารางข้างล่างคือการคัดแยกนั้น ส่วน path บนเครื่องของ bench ชั่วคราวที่เครื่องมือสร้างไว้ ลบออกจากไฟล์ JSON ทั้งสองไฟล์แล้ว

## คัดแยกผล

| subcircuit | ผลของเครื่องมือ | ของจริงคืออะไร | ตรวจไว้ที่ |
|---|---|---|---|
| L4/C86, L5/C86 "LC filter" | warn: Q 116 ที่ 202 MHz, "risk of ringing in power path" | T match ของเสา GNSS (L4, L5 6.2 nH, C86 100 pF) ที่ 1575 MHz ไม่ใช่ filter ของไฟ คำเตือนนี้จึงไม่เกี่ยว | `rf_matching` L4/L5/C86 ผ่าน วัด S11 บนบอร์ด 3.0 แล้ว (R-V3-62) ยังต้องวัดบน 3.1 |
| R29/C38 "RC filter" | skip: วัด −3 dB ไม่ได้ | R29 100K คือ pull-up ของ PG ที่ U8 ส่วน C38 22 µF คือตัวเก็บประจุขาเข้าของ U8 บน node เดียวกัน ไม่ใช่ filter | ไม่ต้องตรวจ |
| R10/C8 | pass (3.4 Hz) | pull-up ของ PMID_GD ไปที่ REGN กับตัวเก็บประจุของ REGN ไม่ใช่ filter | usb-input (summary §1) |
| R76/C89 | pass (16 Hz) | วง gate ของ U25 กำหนด delay ตอนปิด (20 ms) และร่วมกับ R77 กำหนด rise time | load-switch LSW-01 ถึง 03, N7 |
| R31/C33 | pass (3.2 kHz) | วง reset ของ EN ที่ U4 ส่วน timing จริงมาจาก RSTn ของ U7 (420 ms) | boot-clocks BOOT-01, N-1 |
| R36/C34 | pass | pull-up ของ strap IO28 และ C34 ไม่ได้ประกอบ | boot-clocks BOOT-08 |
| R27/C31, R28/C32 | pass (7.2 MHz) | ตัวต้านทานอนุกรมของ USB กับ C31/C32 1 nF ซึ่งไม่ได้ประกอบทั้งคู่ ถ้าใส่ 1 nF จริง USB จะใช้ไม่ได้ | si-fast F7, usb-input F14 |
| R5/C7, R12/C7, R5/C10, R12/C73, R6/C5, R9/C5, R6/C9, R9/C13, R13/C16, R68/C73 | pass | filter ของ sense, ไฟเลี้ยง และ pack ของ gauge ตาม layout ของ TI (BQ27742, SLUSBV9D 8.2.3) | battery (BAT-01 ถึง 04: C5/C10 เป็นต้นเหตุของ overshoot ตอนใส่เซลล์ซ้ำ F1) |
| R71/C80, R72/R73 | pass | วงอ่าน CO ซึ่งไม่ได้ประกอบ เครื่องมือคิด divider R72/R73 ที่ 3.3 V (0.66 V) ด้วยชิ้น 5 % แต่ของจริงอยู่บน VDD_BAK ด้วยชิ้น 1 % คือ 2.8 V (0.56 V) บน 8c3e6696 และ 3.3 V (0.66 V) ตั้งแต่ U9 เป็น TPS7A0233P | analog-discretes ANA-CO-*, N6 |
| divider R18/R19 | pass (2.81 V) | วง TS ของ charger เครื่องมือไม่ได้รวม NTC | usb-input USB-23 ถึง 27 |
| divider และ feedback R22/R24 | pass (VFB 0.499 V) | จุดตั้งแรงดันขาออกของ U8 | pdn-3v3 PDN-01, PDN-02 |
| คริสตัล Y1 | pass (CL 7.1 pF) | คิดด้วย stray ทั่วไป 3 pF และตัวเก็บประจุ ±10 % ส่วน field solve ของทองแดงที่ route จริงได้ 6.11 pF | boot-clocks BOOT-13 ถึง 17, BOOT-30 |
| Q2, Q4, Q5, Q7 | pass | ใช้โมเดลทรานซิสเตอร์ทั่วไป พิสูจน์อะไรเกี่ยวกับชิ้นจริงไม่ได้ | analog-discretes ANA-BZ-*, ANA-SW-* (GAP: ไม่มี datasheet ในมือ) |
| D7, D8 | pass | ESD diode ของ USB | usb-input USB-09 ถึง 12 |
| decoupling bank (16) | pass | รวม C42 และ C71 ที่ไม่ได้ประกอบด้วย แถว VDD_SW เห็นแค่ C90 เพราะ jumper แบ่ง net ออกเป็นส่วน: bank ที่อยู่หลัง jumper คือ 14.4 µF | pdn-3v3 PDN-10, 11, 14; load-switch (ตาราง inrush) |
| inrush C21, C71, C42, C36 | pass | รวม C42 และ C71 ที่ไม่ได้ประกอบด้วย | pdn-3v3, load-switch |

ไม่มีผลข้อไหนในนี้ที่เพิ่ม finding ซึ่งแปดหัวข้อยังไม่มี

## รันใหม่

รันจาก root ของ repository บนสำเนาของ `PCB/airgradient-go-main/` โดย `KH` คือโฟลเดอร์ skills ของ kicad-happy รุ่น 1.3.0:

```
python3 $KH/kicad/scripts/analyze_schematic.py airgradient-go-main.kicad_sch --output sch-analysis.json
python3 $KH/kicad/scripts/analyze_pcb.py airgradient-go-main.kicad_pcb --full --output pcb-analysis.json
python3 $KH/spice/scripts/extract_parasitics.py pcb-analysis.json --output parasitics.json
python3 $KH/spice/scripts/simulate_subcircuits.py sch-analysis.json --monte-carlo 100 --mc-distribution uniform --output sim-sch-mc.json
python3 $KH/spice/scripts/simulate_subcircuits.py sch-analysis.json --parasitics parasitics.json --output sim-routed.json
```
