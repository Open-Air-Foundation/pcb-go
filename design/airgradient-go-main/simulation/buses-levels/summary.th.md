# บัสความเร็วต่ำและระดับลอจิก บอร์ดหลัก GO 3.1 (`buses-levels`)

ฉบับภาษาอังกฤษอยู่ที่ [`summary.md`](summary.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ

แบบที่ใช้: branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของบอร์ด `8c3e6696`, schematic หลัก `1039b1a5` (snapshot วันที่ 2026-11-30)


## Re-run 2026-12-01 บนบอร์ด 842d8600 (load switch จ่ายแค่ GNSS)

**สถานะ:** บัส I²C ไม่เดือดร้อนตอนปิด VDD_SW อีกแล้ว (F2 ปิด) แถว UART กับ S12_EN ใหม่ผ่านหมด แต่หลายแถวยังใช้ค่าสมมติของ D9 กับ U27 **review แก้:** ตอน GNSS ปิด U0TXD ต้องเป็น input มี pull-down หรือ output low ห้ามปล่อยเป็น high-Z ลอย ๆ (R-18) และถ้านับแบบ review รอบแรก FAIL ที่ยังอยู่มี 4 แถว (BUS-05/06/09/10) ไม่ใช่ 6

sha1 บอร์ด `842d8600`, schematic หลัก `abdac7e8` (working tree ของ `v3-fixed-parts`)
- **สิ่งที่เปลี่ยน:** หมุน JP1–JP4, JP6 ให้ sensor กับ CN3 ใช้ +3.3V; เพิ่ม D9, R79 ในสาย TX และ U27, C91 ในสาย RX; R80 ใช้ discharge VDD_SW; U17 P7 ขับ S12_EN; U9 เปลี่ยนเป็น TPS7A0233P 3.3 V
- **จำนวนแถว:** 74 → 100 ตามที่ assert_check.py พิมพ์: PASS 77, FAIL 6, WARN 2, GAP 15 ถ้าไม่นับแถวที่ถูกแทนแล้ว: PASS 66, FAIL 6, GAP 13 FAIL 6 แถวเป็นแถวเดิมทั้งหมด คือ BUS-05/06/09/10 (F1) และ BUS-73/74 (F4 ซึ่ง review ให้เป็น GAP)
- **ไฟล์ใหม่:** bench `uart_gnss_d9_u27.cir`, ตัวคำนวณ coupling `xtalk_fd.py` → `xtalk_fd.txt`, รายการเส้นข้างเคียง `nbr.py` → `nbr.txt` ผลรอบแรกเก็บไว้ใน `assert_check_2026-11-30.txt` และ `bus_calc_2026-11-30.txt`

- **ต้องตัดสิน:** ไม่มีเรื่องใหม่ การหมุน jumper ตอบ review R-01 ในส่วนของบัสแล้ว เพราะไม่มีชิ้นส่วน I2C อยู่บน VDD_SW อีก **F2 ปิดแล้ว** (BUS-17, BUS-20 ถูกแทน; BUS-98 PASS)
- **GO firmware:**
  - ตอน GNSS ปิด ให้ U0TXD เป็น input มี pull-down หรือ output low (F5, BUS-80; review R-18 ห้าม high-Z ลอย ๆ)
  - ตอน GNSS เปิด ให้ U0TXD idle เป็น high รวมถึงตอน sleep (N11)
  - reset S12 ผ่าน P7: รอให้ EEPA หรือ nRDY บอกว่าไม่มีการเขียน EEPROM ก่อน แล้วดึง EN ลงอย่างน้อย 10 ms (ค่าสมมติ) ปล่อยขึ้นแล้วรอ 30 ms ก่อนคุยกับ S12 เวลาเขียนขาอื่นของ U17 ต้องคง bit 7 ของ Output Port เป็น 1 (F6, BUS-93/94)
  - ทิ้ง byte จาก UART ของ GNSS ทุกครั้งหลังเปิด GNSS (N13)
  - ใช้ UART ของ GNSS ไม่เกิน 230400 baud (N10)
- **วัดบนบอร์ดแรก:** ระดับ low ที่ RXD1 ตอนบอร์ดเย็นและ GNSS เปิด (BUS-75); U0RXD ตอนเปิด GNSS (BUS-87); RXD1 กับ VDD_GPS ตอน GNSS ปิด U0TXD เป็น high และบอร์ดอุ่น (BUS-80)
- **ใส่ datasheet เพิ่มใน `documents/`:** RB751V40 และ SN74AUP1G34 แถวใหม่ของ UART ใช้ค่าสมมติของสองตัวนี้ (BUS-81/82)
- **ไม่มีปัญหา:**
  - I2C: ทองแดง ขา Cb rise time และระดับเท่ารอบแรกทุกค่า F1 กับ F4 ยังเป็นเหมือนเดิม
  - ระดับ UART: RXD1 high ได้ 3.14 V ส่วน VIH คือ 2.17 V; U0RXD high ได้ 3.14 V ส่วน VIH คือ 2.53 V U27 ทำให้ N1 เดิมหมดไป
  - ขอบสัญญาณ: TX ขึ้นใน 0.84 µs จากที่ยอมได้ 2.17 µs; RX ใช้ 14 ns
  - S12_EN: ระดับผ่านทุกข้อ และ S12 เปิดอยู่เป็นค่าเริ่มต้น
  - coupling บน node อิมพีแดนซ์สูงไม่เกิน 3 % ของขอบที่มี

| ID | คำถาม | ผล เทียบค่าที่ต้องได้ (แหล่ง) | สถานะ |
|---|---|---|---|
| BUS-16/17/18/20/21/22 | I2C ตอน VDD_SW ปิด | ไม่มีชิ้นส่วน I2C บน VDD_SW แล้ว (BUS-98) | ถูกแทน (17, 20 เป็น WARN; 22 ปิด) |
| BUS-29–32, 34–36 | UART แบบต่อตรง | แทนด้วย BUS-75 ถึง 87 | ถูกแทน |
| BUS-69/70 | กระแสตอน sleep | แทนด้วย BUS-99/100 | ถูกแทน |
| BUS-75 | RXD1 low ผ่าน D9 ตอน GNSS เปิด | ค่ากลาง 0.68 V แย่สุด 0.82 V ต้องไม่เกิน VIL 0.88 V (TAU1113 Table 7 หน้าพิมพ์ 16) คิด VOL ของ ESP32 เต็ม 0.1 VDD และ Vf ของ D9 สมมติ 0.20–0.45 V ส่วน bench ได้ 0.33 V ที่อุณหภูมิปกติ และ 0.48 V ตอนเย็น | PASS (ขอบบาง N9) |
| BUS-76 | RXD1 high ผ่าน R79 | ≥ 3.14 V ต้อง ≥ VIH 2.17 V | PASS |
| BUS-77/78/79 | ขอบ TX ที่ RXD1 | ขาขึ้น 0.84 µs (ค่ากลาง 0.48 µs) ต้องไม่เกิน 2.17 µs คือ 1/4 bit ที่ 115200 และไม่เกิน 26 µs ที่ 9600 ซึ่ง GNSS ใช้ตอนเพิ่งเปิด (Table 10 หน้าพิมพ์ 23) ขาลง 33 ns | PASS |
| BUS-80 | GNSS ปิด: RXD1 และ VDD_GPS ต่ำกว่า 0.3 V (§5.2.2 หน้าพิมพ์ 21) | ต้องให้ IR ของ D9 ไม่เกิน 2.7 µA (RXD1) และ 5.4 µA (VDD_GPS) เมื่อ U0TXD เป็น high ไม่มีตัวเลข IR ในไฟล์ ถ้า U0TXD เป็น low หรือ high-Z กระแสจาก D9 เป็น 0 µA | GAP |
| BUS-81/82 | ค่าของ RB751V40 และ SN74AUP1G34 | ไม่มี datasheet ใน `documents/` TXD1 ให้ 2.64 V / 0.4 V เทียบ VIH 2.0 V / VIL 0.9 V ที่สมมติ ถ้าต่อ UART tool ที่ U0RXD จะมีกระแส 6.6 mA เข้า U27 | GAP |
| BUS-83/84 | U27 ขับ U0RXD | high ≥ 3.14 V ต้อง ≥ 2.53 V; low ≤ 64 mV ต้อง ≤ 0.83 V (ESP32-C5-MINI-1 v1.4 Table 6-3 หน้า 32) | PASS |
| BUS-85 | delay ของ RX ผ่าน U27 และ R75 | ขาขึ้น 14 ns ขาลง 15 ns จาก 2.17 µs (0.16 % ของ bit) | PASS |
| BUS-86 | GNSS ปิด: U0RXD ยังเป็น high | ≥ 3.21 V ต้อง ≥ 2.43 V ไม่เกิด start bit หลอก | PASS |
| BUS-87 | U27 ตอน VDD_GPS กำลังขึ้น | ตอบไม่ได้ถ้าไม่มี datasheet | GAP |
| BUS-88–91 | ระดับของ S12_EN | ผ่าน R44 ได้ ≥ 3.04 V ต้อง ≥ 2.27 V; P7 ขับ low ได้ 1 mV ต้อง ≤ 0.97 V; P7 ขับ high ได้ 3.24 V ต้อง ≥ 2.36 V; ไม่เกิน VBB + 0.3 V (PSP15871 Rev 4 หน้า 5, 6) | PASS |
| BUS-92 | S12 ทำงานตอนเปิดเครื่องและหลัง EXP_RST | หลัง reset ขาของ U17 เป็น input (SCPS192E Table 8-8 หน้า 26) R44 จึงดึง EN ขึ้น และ Output Port มีค่าเริ่มต้นเป็น 1 | PASS |
| BUS-93 | EN ต้องเป็น low นานเท่าไร S12 จึง reset | PSP15871 ไม่ได้บอก ค่าที่ใกล้สุดคือ PSINT 10 ms (หน้า 5) และต้องรอ 30 ms หลัง EN ขึ้น (หน้า 7) | GAP |
| BUS-94 | ห้ามดึง EN ลงระหว่างเขียน EEPROM | เป็นกฎของ GO firmware (PSP15871 หน้า 5, 7; PCN16844) | GAP |
| BUS-95 | spike บน S12_EN ตอนมีแค่ R44 ยึดไว้ | 13 mV ส่วนขอบที่มีคือ 0.77 V ตัวรบกวนคือ U0TXD, ePaper MOSI และ EXP_INT ช่วงที่อยู่บน In3 มี plane กันไว้ | PASS |
| BUS-96 | node RXD1 ข้าง switch node ของ boost ePaper (22 V) | 31 mV ส่วนขอบที่มีคือ 0.97 V | PASS |
| BUS-97 | ขอบของ MCU_RX ผ่าน MCU_TX และ Cj ของ D9 ไปที่ RXD1 | 96 mV ส่วนขอบที่มีคือ 0.97 V | PASS |
| BUS-98 | VDD_SW ปิดตามบอร์ดจริง | ไม่มีขา I2C บน VDD_SW บัสยังอยู่ที่ ≥ 2.91 V | PASS |
| BUS-99/100 | กระแส sleep ตอน GNSS เปิด / ปิด | 238 µA / 147 µA ยังไม่มีงบให้เทียบ | GAP |

| ID | แถว | หลักฐาน | ผลต่อบอร์ด | ระดับ | ทางแก้ |
|---|---|---|---|---|---|
| F2 | BUS-17/20 → 98 | ชิ้นส่วน I2C ทุกตัวอยู่บน +3.3V แล้ว | บัสใช้ได้ตอน GNSS ปิด | ปิดแล้ว | — |
| F5 | BUS-80/81 | IR ของ D9 ต้องไม่เกิน 2.7 µA แต่ Schottky ตัวเล็กตอนร้อนรั่วระดับ µA (สมมติ) | บอร์ดอุ่นแล้ว GNSS อาจ reset ไม่สะอาดตอนเปิดใหม่ เพราะไม่ได้ต่อ PRRSTX | fix (firmware) | U0TXD เป็น low หรือ high-Z ตอน GNSS ปิด |
| F6 | BUS-93/94 | ไม่มีค่า EN low ใน datasheet; การเขียน EEPROM ใช้ถึง 180 ms | pulse สั้นไปก็ไม่ reset; ถ้าตรงกับตอนเขียน EEPROM ค่าที่ตั้งไว้ใน S12 อาจเสีย | fix (firmware) | เช็ก EEPA ก่อน, low ≥ 10 ms, รอ 30 ms, คง bit 7 = 1 และถาม Senseair |
| N9 | BUS-75 | 0.82 V เทียบ 0.88 V เหลือขอบ 7 % | ขอบขึ้นกับ Vf ตอนเย็นที่สมมติไว้ | note | ยืนยัน Vf แล้ว scope ตอนเย็น |
| N10 | BUS-77 | ขาขึ้น 0.84 µs เท่ากับ 39 % ของ bit ที่ 460800 baud | ถ้าเร่ง baud จะอ่าน bit ผิด | note | ไม่เกิน 230400 baud |
| N11 | D9, R79 | U0TXD เป็น low ตอน GNSS เปิดกินไฟ 59 µA (ถ้ามี pull-down กิน 31 µA) | กระแส standby เพิ่ม | note | ให้ U0TXD เป็น high |
| N12 | R44 | ดึง EN ลงแล้วเสีย 33 µA ส่วน S12 กินเฉลี่ย 34 µA | ดึง EN ลงเพื่อประหยัดไฟไม่คุ้ม | note | ใช้ EN แค่ reset |
| N13 | BUS-87 | output ของ U27 ไม่แน่นอนตอนไฟกำลังขึ้น | ได้ byte เสียทุกครั้งที่เปิด GNSS | note | firmware ทิ้ง byte เหล่านั้น |
| N14 | BUS-99 | R80 กิน 65 µA ตลอดที่ VDD_SW เปิด | sleep รวม 238 µA (เดิม 173 µA) | note | ปิด GNSS ตอน sleep |
| N15 | requirements | ยังไม่มีแถว R-V3 ของการเปลี่ยนรอบนี้ และ R-V3-54 ยังเขียนว่า P7 ไม่ได้ใช้ | ตามกฎของ CLAUDE.md งานนี้ยังไม่ครบ | note | เพิ่มแถว |

## สรุป (หลัง review)

- **ต้องตัดสิน:** จะปิด VDD_SW หรือไม่ ถ้าปิด บัส I2C จะอยู่ต่ำกว่าระดับที่ชิ้นส่วนอ่านเป็น high และ sensor บนรางนี้จะทำงานด้วยกระแสที่เข้ามาทางขาของตัวเอง ก่อนสั่งผลิตต้องเลือกระหว่างแยกชิ้นส่วนบนรางนี้ออกจากบัส (TMUX121 ตัวที่สอง) หรือให้ GO firmware ไม่ปิด VDD_SW เลย ข้อนี้คือ "stop" ข้อเดียวของบอร์ดตาม review (ข้อ F2; BUS-17, BUS-20; review R-01)
- **ตั้งใน GO firmware หรือ data flash ของ gauge:** GO firmware (ESP32) เขียน 0x90 ลง CTRL_REG0 ของ accelerometer ตอนเริ่มทำงาน ไม่อย่างนั้นกระแส standby สูงขึ้น 143 µA (ข้อ F3, BUS-68); ไม่ใส่ pull บน IO9 ตอน VDD_SW ปิด (N8); ดึง U0TXD ลงก่อนปิด VDD_SW (ข้อ F2)
- **วัดบนบอร์ดแรก:** rise time ของ I2C ที่ U3 และ CN2 พร้อมอ่าน gauge และ touch ตลอดช่วง cold soak (ข้อ F1; BUS-05/06/09/10; review R-13: ลิมิต 300 ns ถูกต้อง ให้ทดสอบบน bench); ช่วง high ของ SCL ที่ 100 kHz (ข้อ F4, BUS-73/74); SDA, SCL และ VDD_SW ตอนรางปิด (ข้อ F2); pulse 256 µs จาก charger ปลุกจาก deep sleep ได้ไหม (BUS-43); กระแส standby (BUS-69/70)
- **review เปลี่ยน:** BUS-73/74: ให้เป็น GAP จนกว่าจะวัด เพราะจังหวะของ master เป็นค่าสมมติ และ bench บน v3.0 แสดงว่า clock ถูก sync (review R-09, ข้อ F4)
- **ไม่มีปัญหา:** capacitance ของบัสและ rise time ตาม Standard-mode, กรอบค่า pull-up, ระดับลอจิกระหว่าง IC ทุกคู่ตอนรางเปิด, ขอบสัญญาณ UART0, สาย interrupt และ address ที่ไม่ซ้ำกัน (แถว PASS ของ BUS-01 ถึง BUS-66)
- **นับหลัง review:** FAIL เหลือ 6 แถว (= 2 เรื่อง: rise time เทียบกับ 300 ns 4 แถว ข้อ F1; VDD_SW ปิด 2 แถว ข้อ F2), GAP 10 แถว ตัวเลขรวมด้านล่างเป็นของก่อน review

การตั้ง jumper ตามบอร์ดจริง: JP1 ถึง JP8 เป็น `SolderJumper-3_P0.9mm_Bridged12` ทั้งหมด (pad 1-2 เชื่อมกัน) JP1 ถึง JP6 จึงต่อ SGP41, SHT4x, SPL07, S12, VCC ของ GNSS และ CN3 เข้ากับ `VDD_SW` ส่วน JP7, JP8 ให้ TCA6408A และ LIS2DH12 อยู่บน `+3.3V` ชิ้นที่ไม่ได้ประกอบและนับเฉพาะทองแดงของ pad คือ U22, U23 (และส่วนที่เหลือของบล็อก CO) ในตัวสินค้า CN3 ไม่ได้ต่ออุปกรณ์อะไร (SPEC-SHEET.md หัวข้อ 10) ผลรวม: **74 assertion, 8 FAIL, 8 GAP, 0 PENDING, 58 PASS** (`assert_check.txt`)

## 1. จำลองอะไร ด้วยโมเดลไหน และแต่ละโมเดลบอกอะไรไม่ได้

| คำถาม | โมเดล | อิงจาก | บอกไม่ได้ |
|---|---|---|---|
| capacitance ของทองแดงทุกชิ้นที่ route แล้ว (`xsec_fd.py`) | แก้สมการ Laplace แบบ 2-D finite-difference ทีละ cross-section ด้วย energy method บน grid 5 um | stack-up JLC06081H-2116 (R-V3-41, stack-up หกชั้นหนา 0.8 mm); er 4.16 (ต่ำ) ถึง 4.6 (สูง); mask 15 um er 3.8 (สมมติ); ชิ้นบน In2/In3 คิดแบบมี pour ห่าง 0.25 mm (สูง) หรือไม่มี pour (ต่ำ); F/B ไม่มี pour ทั่วไป (board.json) | สนามแบบ 3-D ที่ pad และ via; coupling กับเส้นข้าง ๆ คิดเผื่อเป็น +10 % ที่ปลายสูง (สมมติ) |
| capacitance ของบัสและ rise time (`bus_geom.py`, `bus_calc.py`, แถว calc) | ทองแดง + via (1.41 er T D1/(D2 - D1), x1 ถึง x2) + โลหะของ pad (0.05-0.15 pF) + ขาของทุกชิ้นที่ประกอบ + บอร์ด touch pad (ทองแดงที่ route ของบอร์ดนั้นเอง, `touch_geom.py`) + สาย + SPS30 หลัง U15 | ค่า capacitance ของขาจาก datasheet ถ้ามีให้ (ESP32 2 pF, TCA6408A 6-8 pF, TMUX121 1.7 pF, CAP1203 5 pF); 8 ชิ้นที่ไม่ให้ค่าใช้ 10 pF จาก UM10204 Table 9 | capacitance จริงของขาใน 8 ชิ้นนั้น; capacitance ของสาย (สมมติ 30-80 pF/m) |
| rise time บน tree ที่ route จริง (`i2c_scl_ladder.cir`, `i2c_sda_ladder.cir`) | track ทุกชิ้นของ /SDA และ /SCL เป็น R (ทองแดง 1.72e-8 ohm m) พร้อม C ของชิ้นนั้น, via, pad และขาที่ตำแหน่ง pad ของแต่ละขา (`ladder_*_hi.inc`); ปล่อยจาก 0 V | geometry จาก board.json, corner สูง | slew ของ driver, clock stretching, ผลแบบ transmission line (R ของลายต่ำกว่า 1 ohm: ทั้ง tree ทำตัวเป็น node เดียว ตามที่ sim แสดง) |
| I2C ตอน `VDD_SW` ปิด (`i2c_vddsw_off.cir`, `vddsw_off_sweep.py`) | pull-up, ESD diode หนึ่งตัวสำหรับแต่ละชิ้นส่วนบนรางและแต่ละเส้น ลงไปที่รางที่ปิดอยู่ (Si ทั่วไป, 0.6 V ที่ 100 uA, สมมติ), U0TXD ผ่าน R74 เข้า clamp ของ RXD ที่ GNSS, leakage ของ U25 2 uA, รางคิดเป็น C บวกความต้านทานโหลด | โหลดจากค่า standby ใน datasheet (160 uA, 20.6 kOhm) หรือจากโมดูล GNSS ที่ทำงานอยู่ (16 mA ที่ 2.0 V, 125 ohm): สมมติทั้งคู่ | รางจะนิ่งหรือวนขึ้นลงตามที่ชิ้นส่วนติดแล้ว brown out; RXD ของ GNSS มี diode ไป VDD จริงไหม (เอกสารไม่ได้บอก) |
| pulse ของ charger ที่ผ่าน expander (`int_chg_pulse.cir`) | INT ของ BQ25628 เป็นสวิตช์ 60 ohm นาน 256 us; TCA6408A เป็น threshold ที่ 0.5 VCCP, delay 4 us (tiv) และ open drain 133 ohm ที่ตามขาเข้า | SLUSEG4C หน้า 15, 31; SCPS192E หน้า 7, 9, 20 | ESP32 ตื่นจาก deep sleep ด้วย EXT1 จาก low 256 us ได้ไหม (datasheet ของโมดูลไม่มีตัวเลข) |
| ขอบสัญญาณ UART0 (`uart_rc.cir`) | RC แบบ lumped: ความต้านทานของ driver, ทองแดงที่ route + ขา, 499R, ทองแดงที่ route + ขา | ESP32 35 ohm (สมมติ drive ค่า default), TAU1113 125 ohm จาก VOH ที่ 5.3 mA | การสะท้อนในสาย (เส้นยาว 0.5 ns ไม่มีผลที่ความเร็ว UART) |
| ระดับสัญญาณระหว่าง IC (แถว calc) | VOH/VOL ของ driver เทียบกับ VIH/VIL และ rating ของ receiver ที่ corner ของราง +-2 %, ตัวต้านทาน 1 %, leakage ตาม datasheet | datasheet ใน `documents/` | ค่าที่เอกสารไม่ได้ให้ (อยู่ในหัวข้อ 5) |

ใน sweep แบบ routed ของ kicad-happy (`sim-routed.json`) มี subcircuit ใกล้หัวข้อนี้อยู่ตัวเดียว คือ R31/C33 บน EN แต่ RC ตัวนี้คือ reset delay และเป็นงานของ agent `boot-clocks` ส่วนการวิเคราะห์ schematic ของ kicad-happy ระบุว่าเก้า net ต้องมี level shifter (EXP_RST, EN_PM1, CHG_INT, ACC_INT, EN_SW, EXP_INT, SCL, SDA, EEPA) โดยดูจากชื่อรางอย่างเดียว พอตั้ง jumper ตามที่สร้างจริง BUS-24 ถึง BUS-63 ก็ตอบข้อสงสัยนี้ได้ทุกเส้น ยกเว้นกรณี `VDD_SW` ปิด (ข้อ F2) และ EEPA (GAP, BUS-65) kicad-happy ประเมินบัสไว้ที่ 65 pF ส่วนค่าจากลายที่ route จริงคือ 100-181 pF

## 2. ผล

**คำในไฟล์นี้**
- **ผล:** จาก simulation หรือการคำนวณ ไม่ใช่ค่าที่วัดจากบอร์ด
- **corner:** ทุกความคลาดเคลื่อนเอียงไปทางแย่พร้อมกัน corner ต่ำ: บัส 100 pF สวิตช์ SPS30 ออกจากบัส; corner สูง: 181 pF สวิตช์ SPS30 เข้าบัส pull-up +1 %
- **Cb:** capacitance รวมบนสาย I2C หนึ่งเส้น ได้แก่ ทองแดง via pad ขาทุกขา และสาย
- **rise time (t_r):** เวลาที่สายใช้ขึ้นจาก 30 % ถึง 70 % ของรางหลังถูกปล่อย เท่ากับ 0.8473·Rp·Cb (UM10204 สเปก I2C ของ NXP)
- **ladder:** ลายที่ route จริงหั่นเป็นชิ้น แต่ละชิ้นเป็น R กับ C แล้ว simulate ใน ngspice
- **tHIGH:** เวลาที่ SCL อยู่เหนือ threshold ของ receiver ในแต่ละคาบ clock
- **Standard-mode (Sm):** I2C ที่ไม่เกิน 100 kHz ซึ่งเป็นความเร็วบัสที่ R-V3-51 (pull-up I2C 4.7K, บัส Standard-mode) กำหนด
- **VIH / VIL:** แรงดันต่ำสุดที่ receiver อ่านเป็น high และสูงสุดที่อ่านเป็น low **VOH / VOL:** แรงดันที่ driver ขับออกตอน high และ low
- **abs max:** absolute maximum rating เกินค่านี้ชิ้นส่วนอาจเสียหาย
- **back-feed:** สายที่มีไฟป้อนไฟย้อนเข้ารางของชิ้นส่วนที่ไม่มีไฟ ผ่านขาของชิ้นส่วนนั้น (ผ่าน ESD diode)
- **LP core / HP core:** core กินไฟต่ำของ ESP32-C5 (ทำงานตอน deep sleep เข้าถึงได้แค่ LP GPIO 0-6 และ I2C บน IO2/IO3) และ core หลัก
- **EXT1:** การปลุก ESP32 จาก deep sleep ด้วยระดับของ GPIO
- **ตัวเลขเปล่าเทียบกับ "≥ 1" หรือ "≤ 1" (เฉพาะแถว PASS):** ค่าด้านหนึ่งของการตรวจหารด้วยอีกด้าน เช่น 4.845 ของ BUS-11 หมายความว่า R26 มีค่าเป็น 4.8 เท่าของ pull-up ต่ำสุดที่ยอมให้
- **[ ]:** ต่ำสุดถึงสูงสุดเมื่อคิดความคลาดเคลื่อนทั้งหมด

**ชิ้นส่วนในไฟล์นี้**
- U4 ESP32-C5-MINI-1: โมดูลหลัก เป็น I2C master บน IO2/IO3 และต่อ UART0 ไป GNSS
- U3 BQ27742-G1 (BQ27742YZFR-G1): fuel gauge และวงป้องกันแบต
- U5 BQ25628 (BQ25628RYKR): charger ของแบต มีขา INT และ QON
- U7 TPL5010 (TPL5010DDCR): watchdog timer (DONE เข้า, RSTn ออกไป EN)
- U9 TPS7A0228 (TPS7A0228DQNR): LDO 2.8 V ที่ทำ VDD_BAK
- U10 SGP41: sensor ก๊าซ VOC/NOx อยู่บน VDD_SW
- U12 SHT4x (SHT40-AD1B): sensor อุณหภูมิและความชื้น อยู่บน VDD_SW
- U13 SPL07-003: sensor ความดัน อยู่บน VDD_SW
- U14 LIS2DH12 (LIS2DH12TR): accelerometer อยู่บน +3.3V
- U15 TMUX121 (TMUX121NKGR): สวิตช์ที่ต่อ sensor ฝุ่น SPS30 (CN1) เข้าบัส
- U16 S12 (Senseair): sensor CO2 อยู่บน VDD_SW
- U17 TCA6408A (TCA6408ARGT): I/O expander บน I2C รวบ interrupt ขับ EN_SW และ RES ของ ePaper
- U18 TAU1113: ตัวรับ GNSS VCC อยู่บน VDD_SW ไฟสำรองอยู่บน VDD_BAK
- U20 LP5036: LED driver
- U25 TPS27081A (TPS27081ADDCR): load switch ที่ทำ VDD_SW จาก +3.3V โดย EN_SW สั่งเปิดปิด
- Q7 SI1308EDL: N-MOSFET ตัวเล็กที่ส่ง IO5 ไปขา QON ของ charger
- CAP1203: IC touch บนบอร์ด touch pad ผ่าน CN2; SPS30: sensor ฝุ่นบน CN1 หลัง U15; SSD1680: controller ของ ePaper บนจอ ผ่าน FPC1
- R26 / R30 4.7K: pull-up ของ SDA / SCL ไป +3.3V; R74 / R75 499R: ตัวต้านทานอนุกรมของ UART0; R33 1M: pull-up ของ EN_SW; R60 100K: pull-up ของ EXP_RST; R31 100K: pull-up ของ EN
- U22 LMP91002, U23 ADS1115: วงอ่าน CO ไม่ได้ประกอบ

| ID | ข้อที่ตรวจ | ผล (sim/คำนวณ) | ลิมิต | ที่มา | สถานะ |
|---|---|---|---|---|---|
| BUS-01 | capacitance ของบัส SCL กรณีแย่สุด เมื่อสวิตช์ SPS30 เข้าบัส | 180.8 pF | ≤ 400 pF | NXP UM10204 rev 6 Table 10 (Cb <= 400 pF); BQ25628 SLUSEG4C หน้า 15 CBUS 400 pF; CAP1203 หน้า 8 CLOAD 400 pF | PASS |
| BUS-02 | capacitance ของบัส SDA กรณีแย่สุด เมื่อสวิตช์ SPS30 เข้าบัส | 180.7 pF | ≤ 400 pF | NXP UM10204 rev 6 Table 10 (Cb <= 400 pF); BQ25628 SLUSEG4C หน้า 15 CBUS 400 pF; CAP1203 หน้า 8 CLOAD 400 pF | PASS |
| BUS-03 | rise time ของ SCL เทียบกับ Standard-mode: 0.8473 × pull-up R30 × capacitance ของบัส Cb คือช่วงขึ้น 30-70 % ของวง RC | 720.2 ns [713 ns … 727.4 ns] | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode ซึ่งเป็นความเร็วบัสที่ R-V3-51 กำหนด) | PASS |
| BUS-04 | rise time ของ SDA เทียบกับ Standard-mode: 0.8473 × pull-up R26 × capacitance ของบัส Cb | 719.6 ns [712.4 ns … 726.8 ns] | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode ซึ่งเป็นความเร็วบัสที่ R-V3-51 กำหนด) | PASS |
| BUS-05 | SCL ขึ้นเร็วพอสำหรับ fuel gauge (U3) และ IC touch (CAP1203) ไหม คิดแบบคำนวณบนบัสกรณีแย่สุด | 720.2 ns [713 ns … 727.4 ns] ที่ 30-70 % ของราง | ≤ 300 ns ตัวเลข rise time เดียวที่ทั้งสองชิ้นให้ไว้ เกินนี้อาจอ่านพลาดเป็นครั้งคราว (NACK, byte ผิด) | gauge BQ27742-G1 (SLUSBV9D) 6.21 หน้า 11 (tR <= 300 ns, ตาราง timing เดียวที่มี); IC touch CAP1203 (DS00001572B) Table 2-2 หน้า 8 (tRISE <= 300 ns, 10-400 kHz) | FAIL, review ให้คงไว้เป็นด่านทดสอบบน bench (review R-13); เป็นเรื่องเดียวกับ BUS-06/09/10 (ข้อ F1) |
| BUS-06 | ข้อเดียวกับ BUS-05 สำหรับ SDA | 719.6 ns [712.4 ns … 726.8 ns] | ≤ 300 ns เหมือน BUS-05 | gauge BQ27742-G1 (SLUSBV9D) 6.21 หน้า 11; IC touch CAP1203 (DS00001572B) Table 2-2 หน้า 8 | FAIL, review ให้คงไว้เป็นด่านทดสอบบน bench (review R-13); ข้อ F1 |
| BUS-07 | rise ของ SCL บน RC ladder ที่ route จริง ที่ receiver แย่สุด ลิมิต Sm | 720.2 ns | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode ซึ่งเป็นความเร็วบัสที่ R-V3-51 กำหนด) | PASS |
| BUS-08 | rise ของ SDA บน RC ladder ที่ route จริง ที่ receiver แย่สุด ลิมิต Sm | 719.7 ns | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode ซึ่งเป็นความเร็วบัสที่ R-V3-51 กำหนด) | PASS |
| BUS-09 | ข้อเดียวกับ BUS-05 แต่ simulate บนลาย SCL ที่ route จริง (ladder) ที่ receiver ช้าสุด | 720.2 ns | ≤ 300 ns เหมือน BUS-05 | gauge BQ27742-G1 (SLUSBV9D) 6.21 หน้า 11; IC touch CAP1203 (DS00001572B) Table 2-2 หน้า 8 | FAIL, review ให้คงไว้เป็นด่านทดสอบบน bench (review R-13); ข้อ F1 |
| BUS-10 | ข้อเดียวกับ BUS-09 สำหรับ SDA | 719.7 ns | ≤ 300 ns เหมือน BUS-05 | gauge BQ27742-G1 (SLUSBV9D) 6.21 หน้า 11; IC touch CAP1203 (DS00001572B) Table 2-2 หน้า 8 | FAIL, review ให้คงไว้เป็นด่านทดสอบบน bench (review R-13); ข้อ F1 |
| BUS-11 | R26 ไม่ต่ำกว่า Rp(min) = (VDD - 0.4 V) / 3 mA | 4.845 [4.69 … 5.008] | ≥ 1 | NXP UM10204 rev 6 7.1 (VOL 0.4 V ที่ IOL 3 mA) | PASS |
| BUS-12 | R30 ไม่ต่ำกว่า Rp(min) = (VDD - 0.4 V) / 3 mA | 4.845 [4.69 … 5.008] | ≥ 1 | NXP UM10204 rev 6 7.1 (VOL 0.4 V ที่ IOL 3 mA) | PASS |
| BUS-13 | R26 ทำให้กระแส sink ของ gauge อยู่ในจุดที่ spec ไว้ (1 mA) | 1.615 [1.563 … 1.669] | ≥ 1 | BQ27742-G1 SLUSBV9D 6.3 หน้า 7 (VOL 0.4 V ที่ IOL 1 mA, จุดเดียวที่ให้ไว้) | PASS |
| BUS-14 | SDA low จากตัว sink ที่อ่อนที่สุด ต่ำกว่า VIL ที่ต่ำที่สุด | 259.6 mV [252.1 mV … 267.3 mV] | ≤ 400 mV | LP5036 SLVSEH1B 7.5 หน้า 8 (VIL 0.4 V ต่ำสุดบนบัส รองลงมาคือ BQ25628 หน้า 15 0.42 V); BQ27742 หน้า 7 (0.4 V ที่ 1 mA) | PASS |
| BUS-15 | ระดับ high ตอนว่าง รวม leakage ทั้งหมดตาม datasheet แล้ว ยังสูงกว่า VIH ที่สูงที่สุด | 1.127 [1.123 … 1.13] | ≥ 1 | LIS2DH12 DocID025056 Rev 6 Table 6 หน้า 12 (VIH 0.8 Vdd_IO สูงสุดบนบัส); leakage: ดู value_sources | PASS |
| BUS-16 | VDD_SW ปิด: ระดับ high ของบัสตอนว่าง ชิ้นส่วนที่ไม่มีไฟยังไม่ติด | 3.031 V | ≥ 2.64 V | LIS2DH12 Rev 6 Table 6 หน้า 12 (VIH 0.8 Vdd_IO = 2.65 V ที่ 3.31 V); TCA6408A หน้า 5 0.7 VCCI | PASS |
| BUS-17 | ตอน VDD_SW ปิด และตัวรับ GNSS (U18) ติดจากรางที่ถูก back-feed บัสตอนว่างยังสูงพอให้อ่านเป็น high ไหม | 740.6 mV (simulate โดย GNSS กิน 16 mA) โมเดลของ load-switch ได้ 2.28 V [2.03 … 2.53 V] ซึ่งก็ต่ำกว่า VIH 2.48 V ของ U4 | ≥ 2.64 V (VIH ของ accelerometer สูงสุดบนบัส) ต่ำกว่านี้ I2C หยุดกับทุกชิ้น | accelerometer LIS2DH12 Rev 6 Table 6 หน้า 12 (VIH 0.8 Vdd_IO); GNSS TAU1113 (Tuya หน้า 6 ตามเลขที่พิมพ์: ทำงานได้ตั้งแต่ 2.0 V, 16 mA) | FAIL, ยังอยู่: review R-01 คือ "stop" ข้อเดียวของบอร์ด ต้องตัดสินก่อนสั่งผลิต (ข้อ F2) |
| BUS-18 | VDD_SW ปิด: SDA ขึ้นถึง 0.7 VDD ตอนชิ้นส่วนยังไม่ติด | 732.9 ns | ≤ 1 µs | NXP UM10204 rev 6 Table 10 (t_r <= 1000 ns, Standard-mode ซึ่งเป็นความเร็วบัสที่ R-V3-51 กำหนด) | PASS |
| BUS-19 | ขาของ SHT4x ต่ำกว่า VDD + 0.3 V ตอน VDD_SW เปิด | 0.9169 [0.8824 … 0.9527] | ≤ 1 | SHT4x datasheet v7.3 Table 6 หน้า 10 (ทุกขา VSS - 0.3 ... VDD + 0.3 V) | PASS |
| BUS-20 | ตอน VDD_SW ปิด ขาของ sensor ความชื้น (U12, SHT4x) ยังไม่เกิน VDD + 0.3 V ของตัวเองไหม | คำนวณโดยให้รางเป็น 0 V: ขาอยู่ที่ 3.31 V เทียบกับ 0.3 V ที่ยอมให้ (11.03 [10.81 … 11.25] เท่า) แต่รางไม่เคยลงถึง 0 V (review C-05): รางอยู่ที่ 1.70-2.00 V และบัสราว 2.28 V ขาจึงเกิน VDD อยู่ 0.46-0.64 V (load-switch LSW-22) | ≤ VDD + 0.3 V (abs max) เกินนี้ sensor ได้ไฟผ่านขา เสี่ยง latch-up | sensor ความชื้น SHT4x (datasheet v7.3) Table 6 หน้า 10 (ทุกขา VSS - 0.3 ... VDD + 0.3 V); requirements.md Load switch ECO Open 'I2C with VDD_SW off' | FAIL, คิดเป็นโวลต์ก็ยัง fail (review R-01, C-05); เป็นส่วนหนึ่งของข้อ F2 |
| BUS-21 | กระแสที่ไหลเข้าขา SDA/SCL ของ S12 ตอน VBB ปิด | 704.3 µA [683.3 µA … 725.6 µA] | ≤ 15 mA | Senseair S12 PSP15871 Rev 4 4.4 หน้า 6 (input current +-15 mA); 4.1 หน้า 5 ระบุ VBB + 0.3 V เป็นช่วงใช้งาน | PASS |
| BUS-22 | ขา SDA/SCL ของ sensor ก๊าซ (U10, SGP41) ปลอดภัยไหมตอนไม่มีไฟแต่บัสเป็น high | ยังไม่ได้ข้อสรุป: datasheet ไม่มี rating ของขา | rating ของขาตอนไม่มีไฟ (ไม่ได้ให้ไว้) | sensor ก๊าซ SGP41 (Sensirion datasheet v1.0) Table 5 หน้า 7 มีแต่ rating ของไฟเลี้ยง | GAP, ต้องถาม Sensirion |
| BUS-23 | sensor ความดัน (U13, SPL07-003): capacitance ของขา, ระดับสัญญาณ, rating, SDO/CSB | ยังไม่ได้ข้อสรุป: ไม่มี datasheet ในมือ | ตัวเลขใน datasheet ของมัน | sensor ความดัน SPL07-003 (Goermicro datasheet v1.0) ไม่อยู่ใน documents/ (documents/README.md หัวข้อ 3: เป็นเอกสารลับ) | GAP, ต้องได้ datasheet |
| BUS-24 | ระดับ high ของบัสต่ำกว่า abs max ของ SDA/SCL ที่ BQ27742 (รวมตอน shutdown) | 3.31 V [3.244 V … 3.376 V] | ≤ 5.5 V | BQ27742-G1 SLUSBV9D 6.1 หน้า 6 (IO แบบ open-drain -0.3 ... 5.5 V ไม่อิงกับไฟเลี้ยง) | PASS |
| BUS-25 | ระดับ high ของบัสต่ำกว่า abs max ของ SDA/SCL/INT ที่ BQ25628 | 3.31 V [3.244 V … 3.376 V] | ≤ 6 V | BQ25628 SLUSEG4C 7.1 หน้า 7 (CE, STAT, SCL, SDA, INT, REGN, QON -0.3 ... 6 V) | PASS |
| BUS-26 | ระดับ high ของบัสต่ำกว่าลิมิตขาของ SPS30 และ TMUX121 (ตอนไม่มีไฟด้วย) | 3.31 V [3.244 V … 3.376 V] | ≤ 5.5 V | SPS30 v2.0 หน้า 3 (I/O -0.3 ... 5.5 V); TMUX121 SCDS381 6.1 หน้า 4 (VS, VD -0.5 ... 5.5 V, มี power-off protection) | PASS |
| BUS-27 | ระดับ high ของบัสสูงกว่า VIH(OD) 1.2 V ของ BQ27742 เมื่อรวม leakage เต็มที่ | 2.486 [2.428 … 2.544] | ≥ 1 | BQ27742-G1 SLUSBV9D หน้า 7 (VIH(OD) 1.2 V) | PASS |
| BUS-28 | ระดับ low ที่ ESP32 ดึง SDA/SCL ต่ำกว่า VIL ที่ต่ำสุด (LP5036) | 343.5 mV [336.5 mV … 350.5 mV] | ≤ 400 mV | ESP32-C5-MINI-1 v1.4 Table 6-3 หน้า 32 (VOL 0.1 VDD, 28 mA ที่ 0.495 V); LP5036 SLVSEH1B หน้า 8 (VIL 0.4 V) | PASS |
| BUS-29 | UART: TXD ของ ESP32 ตอน high สูงกว่า VIH ของ TAU1113 | 1.194 [1.147 … 1.243] | ≥ 1 | ESP32-C5-MINI-1 v1.4 Table 6-3 หน้า 32 (VOH 0.8 VDD); TAU1113 Table 7 หน้า 16 ตามเลขที่พิมพ์ (VIH 0.67 VDD) | PASS |
| BUS-30 | UART: TXD ของ ESP32 ตอน low ต่ำกว่า VIL ของ TAU1113 | 0.3709 [0.3564 … 0.3861] | ≤ 1 | ESP32 v1.4 หน้า 32 (VOL 0.1 VDD); TAU1113 Table 7 หน้า 16 ตามเลขที่พิมพ์ (VIL 0.27 VDD) | PASS |
| BUS-31 | UART: TXD ของ TAU1113 ตอน high สูงกว่า VIH ของ ESP32 | 1.063 [1.043 … 1.085] | ≥ 1 | TAU1113 Table 7 หน้า 17 ตามเลขที่พิมพ์ (VOH 2.64 V ที่ 5.3 mA, VDD 3.3 V); ESP32 v1.4 หน้า 32 (VIH 0.75 VDD) | PASS |
| BUS-32 | UART: TXD ของ TAU1113 ตอน low ต่ำกว่า VIL ของ ESP32 | 0.4834 [0.4739 … 0.4933] | ≤ 1 | TAU1113 Table 7 หน้า 17 ตามเลขที่พิมพ์ (VOL 0.4 V ที่ 3.9 mA); ESP32 v1.4 หน้า 32 (VIL 0.25 VDD) | PASS |
| BUS-33 | UART: TXD ตอน high ต่ำกว่า VImax ของ TAU1113 (VDD เปิดหรือปิด) | 0.9194 [0.9011 … 0.9378] | ≤ 1 | TAU1113 Table 5 หน้า 14 ตามเลขที่พิมพ์ (digital I/O input -0.5 ... 3.6 V ไม่ผูกกับ VDD) | PASS |
| BUS-34 | ขอบ UART ที่ U18 RXD1 ผ่าน R74, 10-90 % | 24.96 ns | ≤ 543 ns | เกณฑ์ที่สมมติ: หนึ่งคาบ oversampling 16x ที่ 115200 baud (8.68 us / 16); ทั้งเอกสารโมดูลและเอกสาร TAU1113 ไม่ได้ให้ลิมิตของขอบสัญญาณ; TAU1113 ค่า default 9600 baud (Tuya หน้า 23 ตามเลขที่พิมพ์) | PASS |
| BUS-35 | ขอบ UART ที่ U4 RXD0 ผ่าน R75, 10-90 % | 17.83 ns | ≤ 543 ns | เกณฑ์ที่สมมติ: หนึ่งคาบ oversampling 16x ที่ 115200 baud; ไม่มีเอกสารไหนให้ลิมิตของขอบสัญญาณ | PASS |
| BUS-36 | กระแส contention ผ่าน R75 กับ rating ขาออกของ GNSS | 6.6 mA (3.31 V / 499 Ω) ถ้าเครื่องมือ UART ขับ U0RXD สู้กับ TXD1 ของ GNSS: สูงกว่า 3.9-5.3 mA ที่ TAU1113 characterise ไว้ แต่เอกสารไม่ได้ให้ rating ขาออก จึงไม่ถือว่าเกิน; ใช้งานปกติทั้งสองฝั่งเป็น input (1 µA) | ตรวจด้วยตา (netlist) | R-V3-25 (ตัวต้านทานอนุกรม 499R บน UART0); TAU1113 Table 7 หน้า 17 ตามเลขที่พิมพ์ (ขาออก characterise ไว้ที่ 5.3 mA ตอน high, 3.9 mA ตอน low; ไม่มี rating กระแสขาออก) | PASS |
| BUS-37 | EXP_INT ตอน high ที่ IO6 สูงกว่า VIH ของ ESP32 | 1.291 [1.29 … 1.292] | ≥ 1 | ESP32 v1.4 หน้า 32 (VIH 0.75 VDD); TCA6408A หน้า 3 (INT แบบ open drain, pull-up); R-V3-06 (pull-up 100K ของ EXP_INT ใช้ปลุกจาก deep sleep) | PASS |
| BUS-38 | EXP_INT ตอน low ที่ IO6 ต่ำกว่า VIL ของ ESP32 | 0.00532 [0.005267 … 0.005374] | ≤ 1 | TCA6408A หน้า 7 (INT IOL 3 mA ที่ 0.4 V); ESP32 v1.4 หน้า 32 (VIL 0.25 VDD) | PASS |
| BUS-39 | CHG_INT ตอน high ที่ U17 P3 สูงกว่า 0.7 VCCP | 1.342 [1.287 … 1.4] | ≥ 1 | TCA6408A หน้า 5 (VIH 0.7 VCCP); BQ25628 หน้า 15 (INT leakage 1 uA); R-V3-08 (pull-up R62 ของ CHG_INT ขาย้ายทีหลัง) | PASS |
| BUS-40 | CHG_INT ตอน low ที่ U17 P3 ต่ำกว่า 0.3 VCCP | 0.3021 [0.2962 … 0.3083] | ≤ 1 | BQ25628 หน้า 15 (INT VOL 0.3 V ที่ 5 mA); TCA6408A หน้า 5 (VIL 0.3 VCCP) | PASS |
| BUS-41 | CHG_INT ขึ้นถึง 0.7 VCCP ได้เร็วเมื่อเทียบกับ pulse 256 us | 0.01515 [0.015 … 0.01531] | ≤ 0.05 | BQ25628 SLUSEG4C 8.3.8.3 หน้า 31 (pulse 256 us); TCA6408A หน้า 5 (VIH 0.7 VCCP: ln(1/0.3) = 1.2 time constant); เกณฑ์: ไม่เกิน 5 % ของ pulse | PASS |
| BUS-42 | ความกว้างของ EXP_INT low ที่ IO6 ต่อ pulse ของ charger หนึ่งครั้ง | 259.7 µs | ≥ 252 µs | BQ25628 8.3.8.3 หน้า 31 (256 us); TCA6408A 6.8 หน้า 9 (tiv 4 us) และ 8.3.3 หน้า 20 (INT ตาม port ไม่ latch) | PASS |
| BUS-43 | low 256 µs บน IO6 (interrupt ของ charger ที่ expander U17 ส่งต่อ) ปลุก ESP32 จาก deep sleep (EXT1) ได้ไหม | ยังไม่ได้ข้อสรุป: datasheet ของโมดูลไม่ได้ให้ความกว้าง pulse ต่ำสุดสำหรับปลุก | ความกว้าง pulse ต่ำสุดของ EXT1 (ไม่ได้ให้ไว้) ถ้า 256 µs สั้นไป การเสียบ USB หรือเหตุการณ์ชาร์จจะพลาดไปตอนหลับ | R-V3-30 (ย้าย CHG_INT ไป P3 ของ expander) ยังค้าง bench check; ESP32-C5-MINI-1 v1.4 ไม่ได้ให้ความกว้าง pulse ต่ำสุดของ EXT1; expander TCA6408A 8.3.3 หน้า 20 (INT ปล่อยเมื่อ P3 กลับ) | GAP, ทดสอบบน bench |
| BUS-44 | INT ของ touch ตอน high ที่ U17 P4 สูงกว่า 0.7 VCCP | 1.17 [1.116 … 1.225] | ≥ 1 | CAP1203 หน้า 8 (leakage +-5 uA); TCA6408A หน้า 5, 7; R38 100K บนบอร์ด touch pad | PASS |
| BUS-45 | INT ของ touch ตอน low ที่ U17 P4 ต่ำกว่า 0.3 VCCP | 0.4028 [0.3949 … 0.411] | ≤ 1 | CAP1203 หน้า 8 (VOL 0.4 V ที่ 8 mA); TCA6408A หน้า 5 (VIL 0.3 VCCP) | PASS |
| BUS-46 | ACC_INT ตอน high (LIS2DH12 แบบ push-pull) สูงกว่า 0.7 VCCP | 1.286 [1.235 … 1.338] | ≥ 1 | LIS2DH12 Rev 6 Table 6 หน้า 12 (VOH 0.9 Vdd_IO); TCA6408A หน้า 5 (VIH 0.7 VCCP) | PASS |
| BUS-47 | ACC_INT ตอน low ต่ำกว่า 0.3 VCCP | 0.3333 [0.3203 … 0.3469] | ≤ 1 | LIS2DH12 หน้า 12 (VOL 0.1 Vdd_IO); TCA6408A หน้า 5 | PASS |
| BUS-48 | WD_RST: ESP32 ตอน high สูงกว่า VIH ของ DONE ที่ TPL5010 | 1.143 [1.098 … 1.19] | ≥ 1 | ESP32 v1.4 หน้า 32 (VOH 0.8 VDD); TPL5010 SNAS651A หน้า 6 (VIH 0.7 VDD) | PASS |
| BUS-49 | WD_RST: ESP32 ตอน low ต่ำกว่า VIL ของ DONE ที่ TPL5010 | 0.3333 [0.3203 … 0.3469] | ≤ 1 | ESP32 v1.4 หน้า 32 (VOL 0.1 VDD); TPL5010 หน้า 6 (VIL 0.3 VDD) | PASS |
| BUS-50 | EN: RSTn ของ TPL5010 ตอน low ต่ำกว่า VIL_nRST ของ ESP32 | 0.3625 [0.3554 … 0.3699] | ≤ 1 | TPL5010 หน้า 6 (VOLRSTn 0.3 V ที่ 1 mA); ESP32 v1.4 หน้า 32-33 (VIL_nRST 0.25 VDD) | PASS |
| BUS-51 | EN ตอน high ผ่าน R31 สูงกว่า VIH_nRST ของ ESP32 | 1.331 [1.331 … 1.331] | ≥ 1 | TPL5010 หน้า 6 (IOHRSTn 1 nA); ESP32 v1.4 หน้า 32 (VIH_nRST 0.75 VDD) | PASS |
| BUS-52 | EN_SW ตอน high (U17 P6 เป็น input, R33) สูงกว่า VIH ของ TPS27081A | 2.31 [2.234 … 2.386] | ≥ 1 | TPS27081A SLVSBE9E หน้า 5 (VIH 1 V); TCA6408A หน้า 7 (P-port IIH 1 uA); R-V3-52 (ย้าย EN_SW ไป expander และให้ IO27 reset U17) | PASS |
| BUS-53 | EN_SW ตอน low (U17 P6 ขับ) ต่ำกว่า VIL ของ TPS27081A ที่ 85 C | 5.172e-4 [5.018e-4 … 5.329e-4] | ≤ 1 | TPS27081A หน้า 5 (VIL 0.2 V ที่ 85 C); TCA6408A หน้า 7 (VOL 0.25 V ที่ 8 mA) | PASS |
| BUS-54 | EN_PM1 ตอน high (P1 เป็น input หรือ high, R38) สูงกว่า VIH ของ TMUX121 | 2.221 [2.173 … 2.27] | ≥ 1 | TMUX121 SCDS381 หน้า 5 (VIH 1.4 V, EN IIH 1 uA); TCA6408A หน้า 7 | PASS |
| BUS-55 | EN_PM1 ตอน low (P1 ขับ) ต่ำกว่า VIL ของ TMUX121 | 0.002586 [0.002509 … 0.002664] | ≤ 1 | TMUX121 หน้า 5 (VIL 0.4 V); TCA6408A หน้า 7 | PASS |
| BUS-56 | RES ของ ePaper ตอน high (U17 P2) สูงกว่า VIH 0.8 VDDIO ของ SSD1680 | 1.25 [1.201 … 1.301] | ≥ 1 | SSD1680 Rev 0.14 Table 11-1 หน้า 40 (VIH 0.8 VDDIO; VDDIO = VCI = +3.3V ที่ FPC1 15/16); TCA6408A หน้า 7 | PASS |
| BUS-57 | RES ของ ePaper ตอน low ต่ำกว่า VIL 0.2 VDDIO ของ SSD1680 | 0.3776 [0.3702 … 0.3854] | ≤ 1 | SSD1680 หน้า 40 (VIL 0.2 VDDIO); TCA6408A หน้า 7 (VOL 0.25 V ที่ 8 mA, VCCP 3 V) | PASS |
| BUS-58 | RES ของ ePaper ตอน high ต่ำกว่า VIN max VDDIO + 0.5 V ของ SSD1680 | 0.8688 [0.8369 … 0.9018] | ≤ 1 | SSD1680 Rev 0.14 Table 10-1 หน้า 40 (VIN -0.5 ... VDDIO + 0.5 V) | PASS |
| BUS-59 | EXP_RST: ESP32 ตอน high สูงกว่า VIH 0.7 VCCI ของ RESET ที่ U17 | 1.143 [1.098 … 1.19] | ≥ 1 | ESP32 v1.4 หน้า 32 (VOH 0.8 VDD); TCA6408A หน้า 5 (RESET VIH 0.7 VCCI); R-V3-52 | PASS |
| BUS-60 | EXP_RST: ESP32 ตอน low ต่ำกว่า VIL 0.3 VCCI ของ RESET ที่ U17 | 0.3333 [0.3203 … 0.3469] | ≤ 1 | ESP32 v1.4 หน้า 32; TCA6408A หน้า 5 | PASS |
| BUS-61 | EXP_RST ตอนว่าง (IO27 เป็น input ตอน reset) สูงกว่า VIH ผ่าน R60 | 1.422 [1.422 … 1.422] | ≥ 1 | TCA6408A หน้า 7 (RESET II 0.1 uA), หน้า 5 (VIH 0.7 VCCI); ESP32 หน้า 32 | PASS |
| BUS-62 | QON ตอน low ผ่าน Q7 ต่ำกว่า VIL_QON ของ BQ25628 | 331 mV [324.4 mV … 337.6 mV] | ≤ 400 mV | BQ25628 SLUSEG4C หน้า 16 (VIL_QON 0.4 V; QON มี pull-up ไป 5.0 V ผ่าน 250 kOhm); ESP32 v1.4 หน้า 32 (VOL 0.1 VDD) | PASS |
| BUS-63 | QON ตอน high ขณะ charger ไม่มีไฟ (body diode ของ Q7) | 2.008 [1.957 … 2.059] | ≥ 1 | BQ25628 หน้า 15 (VIH_QON 1.3 V) | PASS |
| BUS-64 | Q7 กันไม่ให้ 5 V ภายในของ QON ไปถึง IO5 | ตอน QON เป็น 5 V และ IO5 เป็น high, VGS ของ Q7 เป็น 0: Q7 ปิดและ body diode ถูก reverse bias IO5 จึงเห็นไม่เกิน +3.3V | ตรวจด้วยตา (netlist) | BQ25628 หน้า 16 (pull-up ภายในของ QON 5.0 V); ESP32 v1.4 หน้า 32 (input ได้ถึง VDD + 0.3 V) | PASS |
| BUS-65 | ขาออก EEPA ของ sensor CO2 (U16 ขา 6) ให้ระดับที่ U4 IO9 อ่านได้ไหม | ยังไม่ได้ข้อสรุป: เอกสารของ Senseair ไม่ได้ให้ระดับหรือขั้ว | ระดับขาออกของ EEPA เทียบกับ VIH/VIL ของ ESP32 (ไม่ได้ให้ไว้) | sensor CO2 S12: Senseair PCN16844 และ PSP15871 Rev 4 ไม่ได้ให้ทั้งระดับและขั้วของ EEPA (documents/README.md; CHANGES-v3.md หัวข้อ 6) | GAP, ต้องถาม Senseair |
| BUS-66 | ไม่มีอุปกรณ์สองตัวใช้ address ซ้ำกัน; ขา address ต่อตายตัวแล้ว | ชิ้นที่ประกอบไม่มี address ซ้ำกัน: 0x18 LIS2DH12, 0x20 TCA6408A, 0x28 CAP1203, 0x33 LP5036 (broadcast 0x1C), 0x44 SHT40-AD1B, 0x55 BQ27742, 0x59 SGP41, 0x68 S12, 0x6A BQ25628, 0x76 หรือ 0x77 SPL07-003 (BUS-67); 0x69 SPS30 อยู่หลัง U15; ไม่ได้ประกอบ: 0x48 LMP91002, 0x49 ADS1115 | ตรวจด้วยตา (netlist และบอร์ด) | LIS2DH12 หน้า 25; TCA6408A หน้า 3; CAP1203 หน้า 9; LP5036 หน้า 21 Table 2; SHT4x หน้า 1 (SHT40-AD1B, SPEC-SHEET.md หัวข้อ 2); BQ27742 หน้า 22; SGP41 หน้า 12; S12 TDE15933 หน้า 3; SPS30 หน้า 16; BQ25628 หน้า 39; R-V3-33 (ต่อ SA0 ของ accelerometer ลง ground) | PASS |
| BUS-67 | sensor ความดัน (U13, SPL07-003) ตอบที่ address ไหน เมื่อปล่อย SDO (U13.5) และ CSB (U13.6) ลอย | ยังไม่ได้ข้อสรุป: ไม่รู้ว่ามี pull ภายในไหม | 0x77 ในโหมด I2C ต้องมี pull-up ภายในชิ้นส่วน (ไม่มี datasheet ในมือ) v2 ที่ผลิตแล้วก็ปล่อยลอยเหมือนกัน (note N6) | sensor ความดัน SPL07-003 (Goermicro datasheet v1.0) ไม่อยู่ใน documents/ | GAP, ต้องได้ datasheet |
| BUS-68 | GO firmware (ESP32) ปิด pull-up ของ SA0 ที่ accelerometer (U14) ด้วยการเขียน 0x90 ลง CTRL_REG0 หรือยัง | ยังไม่ได้ทำ: ไม่มี requirement ข้อไหนสั่งให้เขียน จนกว่าจะเขียนมีกระแสไหล 143 µA | เขียนตอนเริ่มทำงาน ถ้าไม่เขียน ทุกเครื่องกินกระแส standby เพิ่ม 143 µA | accelerometer LIS2DH12 Rev 6 Table 3 หน้า 9, Table 13 note 1 หน้า 21, Table 26 หน้า 33: pull-up ภายในของ SA0 20-54 kOhm เปิดอยู่เป็นค่า default; SA0 ต่อลง ground (R-V3-33) | GAP, เป็นค่าที่ตั้งใน GO firmware (ข้อ F3) |
| BUS-69 | ตอน deep sleep กระแสไหลผ่านทางที่ต่ออยู่ตลอดเท่าไร ตอน VDD_SW เปิด | 173 µA (143 µA ในนั้นมาจาก pull-up ของ SA0) | ยังไม่มี standby budget ไว้เทียบ | requirements.md และ SPEC-SHEET.md ไม่มี standby budget (หัวข้อ 6: ไม่ได้กำหนดอายุแบตเตอรี่); เส้นทางกระแสอยู่ในข้อ F3 | GAP, ต้องกำหนด standby budget |
| BUS-70 | ข้อเดียวกับ BUS-69 ตอน VDD_SW ปิด | 147 µA (143 µA ในนั้นมาจาก pull-up ของ SA0) | ยังไม่มี standby budget | requirements.md และ SPEC-SHEET.md ไม่มี standby budget; เส้นทางกระแสอยู่ในข้อ F3 | GAP, ต้องกำหนด standby budget |
| BUS-71 | การ reset U17 ด้วย EXP_RST ปลดบัสที่ค้างได้; JP7 อยู่บน +3.3V | JP7 ให้ U17 อยู่บน +3.3V; low ≥ 4 ns บน EXP_RST (IO27, R60 100K pull-up) reset U17: port กลายเป็น input และ R33 เปิด VDD_SW; RES ของ ePaper ลอยจนกว่า GO firmware จะขับ P2 อีกครั้ง (รู้อยู่แล้ว, R-V3-52) | ตรวจด้วยตา (netlist) | R-V3-52; TCA6408A 6.7 หน้า 8 (tW 4 ns), 8.3.4 หน้า 20; netlist | PASS |
| BUS-72 | net ดิจิทัลบนราง 2.8 V ของ U9 (VDD_BAK) | VDD_BAK เลี้ยงแค่ขาไฟสำรองของ GNSS (U18 V_BCKP) กับวงอ่าน CO ที่ไม่ได้ประกอบ ไม่มี net ดิจิทัลของชิ้นที่ประกอบวิ่งระหว่างรางนี้กับรางอื่น ถ้าประกอบ U22/U23 ขาของ ADS1115 รับได้ 5.5 V ไม่ว่า VDD จะเป็นเท่าไร (LMP91002: ไม่มี rating ในมือ) | ตรวจด้วยตา (netlist) | netlist IN/sch.net; design/parts/ADS1115IDGSR/part.md (ขาดิจิทัล -0.3 ... 5.5 V ไม่ขึ้นกับ VDD, หน้า 4) | PASS |
| BUS-73 | ที่ 100 kHz SCL อยู่ที่ high นานพอไหม (นับที่ 0.7 VDD) บนบัสกรณีแย่สุด | 3.977 µs [3.966 µs … 3.987 µs] คำนวณโดยสมมติว่าครึ่งคาบยาวเท่ากันที่ 5 µs นับจากตอนที่ master ปล่อยสาย | ≥ 4 µs ช่วง high ที่สั้นกว่านี้อาจทำให้ชิ้นส่วนอ่าน bit ผิด | สเปก I2C ของ NXP UM10204 rev 6 Table 10 (tHIGH >= 4.0 us, Standard-mode); sensor CO2 S12 TDE15933 Table 2.1 หน้า 5; expander TCA6408A 6.6 หน้า 8 (tsch 4 us) | FAIL, review ให้เป็น GAP จนกว่าจะวัด (review R-09): จังหวะของ master เป็นค่าสมมติ หลักฐานจาก bench บน v3.0 แสดงว่า master ของ C5 sync clock ประเมินสำหรับ 3.1 ได้ราว 4.9-5.2 µs (ข้อ F4) ต้องยืนยันบนบอร์ด 3.1 |
| BUS-74 | ข้อเดียวกับ BUS-73 แต่นับที่ 0.8 Vdd_IO ของ accelerometer | 3.632 µs [3.619 µs … 3.646 µs] สมมติฐานเดียวกัน | ≥ 4 µs เหมือน BUS-73 | accelerometer LIS2DH12 Rev 6 Table 8 หน้า 14 (tw(SCLH) >= 4.0 us, Standard-mode, นับที่ 0.2 และ 0.8 Vdd_IO) | FAIL, review ให้เป็น GAP จนกว่าจะวัด (review R-09): ประเมินด้วยจังหวะจาก bench บน v3.0 ได้ราว 4.6-5.0 µs (ข้อ F4) |

BUS-69 และ BUS-70 ไม่มีลิมิต (GAP): ผลรวมคือ 173 uA ตอน `VDD_SW` เปิด และ 147 uA ตอนปิด (`bus_calc.txt`) ดูข้อ F3
ส่วน rise time ตลอดทั้งช่วง (`bus_calc.txt`) อยู่ที่ 394 ns (corner ต่ำ: 100 pF, U15 ปิด) ถึง 727 ns (corner สูง: 181 pF, สวิตช์ SPS30 เข้าบัส, R +1 %)
ระดับ low ของ QON มีสองค่า: BUS-62 (331 mV [324.4 … 337.6]) คิด on-resistance ของ Q7 เป็น 1 Ω และรางคลาดเคลื่อน ±2 % ส่วน ANA-SW-06 ของ analog-discretes (351 mV [321 … 381]) คิด 0-2 kΩ (ไม่มี datasheet SI1308EDL ในมือ) และ ±3 % ให้ใช้ ANA-SW-06 เป็นกรณีแย่สุด ทั้งสองค่าต่ำกว่า 0.4 V

## 3. ข้อที่พบ (finding) เรียงจากรุนแรงที่สุด

**F1 (ข้อที่พบ), BUS-05, BUS-06, BUS-09, BUS-10; R26, R30: rise time ของ I2C เทียบกับ 300 ns ของ gauge และ IC touch ระดับ: fix หลัง review: คงไว้เป็นด่านทดสอบบน bench (review R-13: ลิมิตนี้ถูกต้องตามเอกสาร ความเสี่ยงจริงต่ำ)**
- **เรื่องเดียว สี่แถว:** SCL และ SDA แต่ละเส้นมีทั้งแบบคำนวณ (BUS-05, BUS-06) และแบบ simulate บนลายที่ route จริง (BUS-09, BUS-10)
- **หลักฐาน:** t_r 394-727 ns (calc) และ 720 ns บน ladder ที่ route จริงที่ corner สูง เทียบกับ tR <= 300 ns ลิมิต rise time เดียวที่ gauge BQ27742-G1 (SLUSBV9D 6.21 หน้า 11) และ IC touch CAP1203 (DS00001572B Table 2-2 หน้า 8 สำหรับ 10-400 kHz) ให้ไว้ ตอนทำ R-V3-51 เทียบกับ 1000 ns ของ UM10204 อย่างเดียว ไม่มีค่า pull-up ไหนผ่านทั้งสองข้อ: จะได้ 300 ns ที่ 181 pF ต้องใช้ Rp <= 1.96 kOhm แต่ระดับ low ของ gauge รับประกันไว้แค่ที่ 1 mA (0.4 V, หน้า 7) ถ้าจะให้อยู่ต่ำกว่า VIL 0.40 V ของ LP5036 (SLVSEH1B หน้า 8) ก็ต้องใช้ Rp >= 2.98 kOhm สองเงื่อนไขนี้เป็นจริงพร้อมกันได้เฉพาะต่ำกว่า 119 pF ส่วน pin note ของ TI เอง (หน้า 3) ขอ 10 kOhm ซึ่งผ่าน 300 ns ได้แค่ถึง 35 pF ลิมิตนี้จึงดูเหมือนตัวเลขของ fast-mode ที่คัดลอกมา
- **ข้อมูลประกอบจาก v2 ที่ผลิตแล้ว (มีเงื่อนไข):** v2 ใช้ pull-up 10K กับ BQ27742 และ CAP1203 ตัวเดียวกัน และ scope capture ของ v2 วันที่ 2026-11-30 แสดงว่า SCL ขึ้น (30-70 %) ในราว 0.7 µs ใกล้กับ 720 ns ของ 3.1 ถ้าเครื่อง v2 ไม่มีอาการอ่าน gauge หรือ touch พลาด ก็เป็นหลักฐานจากการใช้งานจริงว่าตัวเลข 300 ns ไม่ได้บังคับจริงที่ 100 kHz
- **ผลต่อตัวสินค้า ถ้าลิมิตนี้บังคับจริง:** อ่าน gauge และ touch พลาดเป็นครั้งคราว (NACK, byte ผิด) เช่น ค่าแบตหายไปหรือแตะแล้วไม่ติด พลาดบ่อยขึ้นตอนอุณหภูมิต่ำและตอนสวิตช์ SPS30 เข้าบัส ชิ้นอื่นอยู่ในลิมิต
- **สิ่งที่ต้องทำ:** บนบอร์ดชุดแรก จับ scope ที่ SDA/SCL ตรง U3 และ CN2 ที่ 100 kHz แล้วอ่าน gauge และ touch ตลอดช่วง cold soak; ตรวจว่าเครื่อง v2 มีอาการอ่านพลาดไหม ถ้าอ่านพลาด ให้แยก gauge กับ charger ไปไว้บน segment ของตัวเอง (switch หรือ buffer) อย่าลด R26/R30 ต่ำกว่าราว 3 kOhm (BUS-13, BUS-14 จะ fail)

**F2 (ข้อที่พบ), BUS-17, BUS-20 (BUS-16 มีเงื่อนไข); /SDA, /SCL, `VDD_SW`: I2C ตอนรางที่สวิตช์ได้ปิดอยู่ ระดับ: fix หลัง review: เป็น R-01 ของ review ระดับ "stop" สำหรับฟีเจอร์ปิดราง (ไม่ใช่ทั้งบอร์ด) ต้องตัดสินก่อนสั่งผลิต**
- **หลักฐาน:** เป็นข้อค้างที่รู้อยู่แล้ว (requirements.md, Load switch ECO, Open; CHANGES-v3.md หัวข้อ 6) รอบนี้มีตัวเลขแล้ว พอ `VDD_SW` ปิด บัสจะขึ้นถึง VIH ของ LIS2DH12 (2.65 V, Rev 6 หน้า 12) ได้ก็ต่อเมื่อชิ้นส่วนที่ไม่มีไฟดึงกระแส <= 279 uA จากรางที่บัสป้อนไฟย้อนเข้าไป (U0TXD low; <= 1.2 mA ถ้า U0TXD high) (`vddsw_off_sweep.txt`) ที่กระแสระดับนั้น รางอยู่ที่ >= 2.09 V (2.17 V ถ้า U0TXD high) อยู่ในช่วงทำงานของ TAU1113 (2.0 V, Tuya หน้า 6), ของ SGP41 (1.7 V) และของ SHT4x (1.08 V) พอโมดูล GNSS ทำงาน (16 mA) บัสตอนว่างจะอยู่ที่ 0.74 V ต่ำกว่า VIL ของ TCA6408A (0.99 V) และของ ESP32 (0.83 V)
- **ตัวเลขของ review (C-05 จากหัวข้อ load-switch ซึ่งคิดแรงดันที่แต่ละชิ้นเริ่มติด):** รางลอยอยู่ที่ 1.70-2.00 V และไม่เคยลงถึง 0 V บัสตอนว่างอยู่ราว 2.28 V (2.03-2.53 V) ซึ่งยังต่ำกว่า VIH 2.48 V ของ U4 ดังนั้น "เกิน VDD + 0.3 V ถึง 11 เท่า" ของ BUS-20 (รางที่ 0 V) ไม่ใช่สิ่งที่เกิดจริง ขาของ SHT4x เกิน VDD อยู่ 0.46-0.64 V เทียบกับ 0.3 V ที่ยอมให้ (v7.3 Table 6 หน้า 10) ไม่ว่าแบบไหนก็ fail
- **ผลต่อตัวสินค้า:** หลัง `VDD_SW` ปิด I2C หยุดทั้งบัส (charger, gauge, expander, LED driver, touch pad) LP core คุยกับ U17 เพื่อสั่งเปิดรางกลับไม่ได้ ทั้งที่นี่คือเหตุผลของ R-V3-52 เหลือแต่ HP core ที่กู้คืนผ่าน EXP_RST ได้ ส่วนชิ้นส่วนบนราง VDD_SW ก็ทำงานแบบครึ่ง ๆ กลาง ๆ จากไฟที่เข้าทางขา (state หาย, conditioning ของ SGP41 หาย, เสี่ยง latch-up) บอร์ดใช้งานได้ถ้า GO firmware ไม่ปิด `VDD_SW` เลย
- **ต้องตัดสินก่อนสั่งผลิต (review R-01):** ทางที่ 1 ใส่ TMUX121 ตัวที่สองระหว่างบัสกับชิ้นส่วนบนราง VDD_SW (EN ตาม `EN_SW`) พร้อมทาง discharge บน `VDD_SW`; ทางที่ 2 GO firmware ไม่ปิด `VDD_SW` เลย และตัดเหตุผลเรื่อง LP core ทิ้ง ไม่ว่าทางไหน ให้ดึง U0TXD ลงหรือตั้งเป็น input ก่อนปิดรางทุกครั้ง bench: ปิดราง แล้วจับ scope ที่ SDA, SCL และ `VDD_SW` ทั้งตอน U0TXD low และ high

**F3 (ข้อที่พบ), BUS-68, BUS-69, BUS-70; U14 ขา 3: pull-up ของ SA0 ที่ accelerometer ตอน standby ระดับ: fix (GO firmware) หลัง review: ยืนยัน review R-05 ใส่ไว้ในรายการค่าที่ต้องตั้งใน GO firmware และต้องบันทึกไว้**
- **หลักฐาน:** SA0 ต่อลง GND (R-V3-33) สู้กับ pull-up ภายในของ LIS2DH12 ที่เปิดอยู่เป็นค่า default: 20.4-54.4 kOhm (Rev 6 Table 3 หน้า 9) และ 23.1 kOhm ที่ 3.31 V กระแส 143 uA จึงไหลจาก `VDD_ACC` (+3.3V ที่เปิดตลอด) ทุกครั้งที่เปิดเครื่อง จนกว่า GO firmware จะเขียน 0x90 ลง CTRL_REG0 (Table 13 note 1 หน้า 21, Table 26 หน้า 33) แต่ requirements.md ไม่มีข้อไหนสั่งให้เขียนค่านี้ กระแสนี้คิดเป็น 83 % ของผลรวมส่วนที่ต่ออยู่ตลอด (173 uA ตอน `VDD_SW` เปิด, 147 uA ตอนปิด; ถ้าปิด pull-up จะเหลือ 30 uA และ 3.3 uA)
- **ผลต่อตัวสินค้า:** กระแส standby สูงขึ้น 143 uA ทุกเครื่อง: ราว 1.25 Ah ต่อปี หรือครึ่งหนึ่งของเซลล์ 2600 mAh ไม่กระทบการทำงาน
- **สิ่งที่ต้องทำ:** GO firmware (ESP32) เขียน CTRL_REG0 = 0x90 ตอนเริ่มทำงานและทุกครั้งหลัง +3.3V หาย (ไม่ต้องแก้ hardware) ยังไม่มี standby budget ไว้เทียบผลรวมนี้ (GAP) ต้องกำหนดขึ้นมา

**F4 (ข้อที่พบ), BUS-73, BUS-74; /SCL: ช่วง high ของ SCL ที่ 100 kHz ระดับ: fix หลัง review: note ทั้งสองแถวเป็น GAP จนกว่าจะวัด (review R-09: จังหวะของ master เป็นค่าสมมติ)**
- **การคำนวณ:** ถ้าแต่ละครึ่งคาบที่ 100 kHz ยาวเท่ากันที่ 5 us (สมมติ: ESP32 นับคาบ high ตั้งแต่ตอนที่ตัวเองปล่อย SCL; ไม่มี reference manual ของ C5 ในมือ) และที่ corner สูง (tau 858 ns) SCL อยู่เหนือ 0.7 VDD นาน 3.97 us และเหนือ 0.8 Vdd_IO ของ LIS2DH12 นาน 3.62 us เทียบกับ tHIGH >= 4.0 us (UM10204 Table 10; S12 TDE15933 Table 2.1 หน้า 5; TCA6408A หน้า 8; LIS2DH12 Table 8 หน้า 14) ที่ 90 kHz ได้ 4.52 / 4.17 us
- **หลักฐานจาก bench บน v3.0** (บอร์ดต้นแบบ, scope capture วันที่ 2026-11-30, pull-up 100K): master ของ C5 sync clock คือรอให้ SCL ขึ้นก่อน แล้วค้าง high ไว้ราว 5.5-5.8 µs บน 3.1 ที่ใช้ 4.7K จึงประเมิน tHIGH ได้ราว 4.9-5.2 µs ที่ 0.7 VDD และ 4.6-5.0 µs ที่ 0.8 VDD ตัวเลขของ BUS-73/74 (3.97 / 3.62 µs ซึ่งสมมติว่าไม่มีการ sync) จึงดูแย่เกินจริง
- **ผลต่อตัวสินค้า:** ถ้าช่วง high สั้นจริง accelerometer และชิ้นอื่นจะอ่าน bit ผิดได้นาน ๆ ครั้งที่ corner ที่ capacitance สูง ตามจังหวะจาก bench ไม่น่ามีผล
- **สิ่งที่ต้องทำ:** จับ scope ที่ SCL บนบอร์ด 3.1 ที่ 100 kHz ถ้า tHIGH ต่ำกว่า 4 µs เท่านั้นจึงให้ GO firmware รันบัสที่ 90 kHz

**Note**

| ID | assertion หรือขา | หลักฐาน | ผลต่อบอร์ด | ระดับ | สิ่งที่ต้องทำ |
|---|---|---|---|---|---|
| N1 | BUS-31 | VOH ของ TAU1113 2.64 V (กำหนดที่ 5.3 mA) เทียบกับ VIH ของ ESP32 0.75 x 3.376 V = 2.53 V: เหลือ 4 % ที่ corner ราง +2 % ส่วนโหลดจริงคือ 1 uA ถ้าใช้ช่วงรางที่กว้างกว่าของ pdn-3v3 จะเหลือ 1.6 % และแถวนี้ยัง pass (review C-01 ซึ่งพบว่าแต่ละหัวข้อใช้ช่วงของ +3.3V ไม่เท่ากัน; REV-12 การตรวจซ้ำ BUS-31 ของ review) | ไม่น่ามีผล | note | ไม่ต้องทำ |
| N2 | BUS-62 | QON low 0.338 V เทียบกับ VIL_QON 0.40 V (SLUSEG4C หน้า 16): เหลือ 62 mV คิดจาก VOL ตอนไม่มีโหลดของ ESP32 ที่ 10 % VDD (หน้า 32); กระแสไหล 20 uA ถ้า Q7 สูงถึง 2 kOhm ANA-SW-06 ของ analog-discretes ได้ 0.381 V เป็นกรณีแย่สุด (ดูใต้ตาราง) | ไม่น่ามีผล | note | ไม่ต้องทำ |
| N3 | BUS-28 | ระดับ low ที่ ESP32 ดึง SDA/SCL 0.35 V เทียบกับ VIL 0.40 V ของ LP5036: เหลือ 50 mV คิดจากตัวเลข 10 % VDD เดียวกัน | ไม่น่ามีผล | note | ไม่ต้องทำ |
| N4 | BUS-36 | ถ้าเครื่องมือ UART ขับ U0RXD สู้กับ U18 TXD1 จะมีกระแส 6.6 mA ผ่าน R75 สูงกว่า 3.9-5.3 mA ที่ TAU1113 characterise ไว้ (ไม่มี rating) | ใช้งานปกติไม่มีผล; ขาออกของ GNSS รับภาระหนักระหว่างที่เครื่องมือขับสู้ | note | ไม่ต้องทำ หรือเปลี่ยน R75 เป็น 1K ถ้าห่วงเรื่อง contention |
| N5 | ผลรวมตอน sleep; U25 | R76 + R77 กินกระแส 30 uA ผ่าน Q2 ของ datasheet (อยู่ใน U25) ตลอดเวลาที่ `VDD_SW` เปิด (TPS27081A หน้า 1) ส่วน R33 กิน 3.3 uA ตอนปิด | กระแส standby | note | ส่งต่อให้ agent `load-switch` |
| N6 | BUS-67; U13 ขา 5, 6 | SDO และ CSB ปล่อยลอย และไม่มีเอกสาร SPL07-003 ในมือ แต่ `v2` ที่ผลิตแล้วก็ปล่อยลอยเหมือนกัน (netlist ของ tag `v2`) address ที่ GO firmware ของ v2 ใช้จึงยังใช้ได้ ไม่ว่าแบบไหน 0x76 และ 0x77 ก็ว่างอยู่ | ไม่มี ถ้า v2 ทำงานได้ | note | ไม่ต้องทำ |
| N7 | U16 ขา 8 | COMSEL ต่อลง GND สู้กับ pull-up ภายในที่ไม่รู้ค่า (PSP15871 หน้า 3): มีกระแสไหลตลอดที่ `VDD_S12` เปิด | กระแส standby ไม่รู้ค่า | note | ถาม Senseair หรือวัดเอง |
| N8 | BUS-65; U4 IO9 | requirements.md ให้ GO firmware อ่าน EEPA โดยเปิด pull ภายในไว้ พอ `VDD_SW` ปิด pull ตัวนั้น (45 kOhm) ป้อนกระแสราว 70 uA เข้าขา 6 ของ S12 ที่ไม่มีไฟ | ป้อนไฟย้อนเข้ารางที่ปิด (ซ้ำเติมข้อ F2) | note | GO firmware: ไม่ใส่ pull บน IO9 ตอนรางปิด |

note ทั้งหมดแปดข้อ (N1 ถึง N8) ข้อที่รู้อยู่แล้วและยืนยันซ้ำ ไม่นับรวม: U17 ไม่ latch pulse ของ charger และ pulse ไปถึง IO6 ที่ 259.7 us (BUS-42; R-V3-30); ยังพิสูจน์ไม่ได้ว่า pulse นี้ปลุกจาก deep sleep ได้ (BUS-43); RES ของ ePaper ลอยหลัง pulse ของ EXP_RST จนกว่า GO firmware จะขับ P2 (BUS-71; R-V3-52)

## 4. เทียบกับผลรอบก่อน

รอบก่อน: `electrical-2026-11-25` (บอร์ด 3.0 4e7d0954) และ `check-2026-11-26-c6b06365` (`sig_extract.py`, `sig_calc.py`): SCL 274.0 mm มี 24 via, SDA 264.7 mm มี 21 via, บัส 100-157 pF, ค่าคงที่ของสายตาม IPC-2141 ที่ er 4.4; R-V3-51 ใช้ 98-154 pF และได้ 0.39-0.61 us ที่ 4.7K ทั้งสองรอบเทียบกับ UM10204 อย่างเดียว

รอบนี้ (บอร์ด 3.1 8c3e6696, re-layout C): SCL 274.8 mm มี 24 via, SDA 264.9 mm มี 21 via (routing ขยับไม่มาก) บัส 100-181 pF, 394-727 ns สคริปต์เขียนใหม่ ไม่ได้คัดลอกมา: `bus_geom.py` มาแทน `sig_extract.py` และสร้าง ladder ของลายที่ route จริงด้วย; `xsec_fd.py` มาแทนค่าคงที่ของ IPC-2141 (พิมพ์ค่า IPC-2141 ไว้ข้างผล solve: ต่างกัน 1-4 % บนชั้นนอก); `bus_calc.py` มาแทนส่วน I2C ของ `sig_calc.py` ส่วน SPI เป็นงานของ agent `si-fast` สิ่งที่ทำให้ตัวเลขเปลี่ยน:

- ปลายสูง +24 pF ชิ้นที่ไม่มีค่า capacitance ของขา ตอนนี้ใช้ 10 pF ของ UM10204 ที่ปลายสูง เดิม BQ27742 ใช้ 5 pF ของ BQ27427 (ชิ้นของ v1) ค่าปลายสูงของ ESP32 (4 pF) และ TMUX121 (3.4 pF) เผื่อลายในโมดูลและสถานะ off ไว้แล้ว บอร์ด touch pad ตอนนี้คิดจากทองแดงที่ route จริงของตัวเอง (52 mm บนบอร์ดสองชั้นหนา 1.0 mm, 0.055-0.078 pF/mm) และ CAP1203 5-10 pF แทนค่าคงที่ 9.3 pF ส่วนโลหะของ pad (0.8-2.4 pF ต่อเส้น) และค่าเผื่อ coupling +10 % เป็นของใหม่
- SDA ของ TCA6408A คือ 7/8 pF (Cio, SCPS192E หน้า 7) แต่ `sig_calc.py` ใช้ 7.5/8.5 pF ของ P-port
- ทองแดง: 36.3-43.4 pF บน SCL (เดิม 38.4 pF ที่ er 4.4)
- ลิมิตใหม่: 300 ns ของ BQ27742 และ CAP1203 (ข้อ F1), จุด VOL ที่ 1 mA ของ gauge และ VIL 0.40 V ของ LP5036 (กรอบค่า pull-up), tHIGH ที่ 100 kHz (ข้อ F4)
- หัวข้อนี้เป็นเจ้าของตัวเลขของบัส I2C: ANA-CO-09 ของ analog-discretes ยังใช้ 154 pF ของ R-V3-51 (review C-11 ซึ่งพบ capacitance ของบัสสามค่าที่ไม่ตรงกัน; 100-181 pF ของหัวข้อนี้มีที่มาที่ดีกว่า)

## 5. เรื่องที่ยังสรุปไม่ได้ และอะไรจะทำให้สรุปได้

- โหลดของชิ้นส่วนบน `VDD_SW` ที่ไม่มีไฟ ตอนบัสป้อนไฟย้อนเข้าราง และ GNSS (2.0 V) หรือ S12 จะติดจากไฟนั้นไหม: ใช้ตัวเลข back-feed ของ agent `load-switch` (ราง 1.70-2.00 V, review C-05) แล้วตามด้วย bench ในข้อ F2
- BQ27742 และ CAP1203 ทำงานได้ไหมกับขอบ 0.4-0.73 us ที่ 100 kHz: bench ในข้อ F1 และประวัติการอ่านพลาดของเครื่อง v2 (ขอบราว 0.7 µs)
- I2C master ของ ESP32-C5 จับเวลาช่วง high ของ SCL อย่างไร (reference manual ไม่อยู่ใน `documents/`): หลักฐานจาก bench บน v3.0 แสดงว่ามีการ sync clock จับ scope ที่ SCL บนบอร์ด 3.1 เพื่อยืนยัน (ข้อ F4)
- capacitance ของขา BQ27742, BQ25628, SGP41, SHT4x, SPL07, LIS2DH12, S12, LP5036, SPS30 และ TAU1113 (ไม่มีตัวเลขในมือ): วัด t_r บน bare board ด้วย pull-up ที่รู้ค่า แล้วคำนวณย้อนหา Cb
- SPL07-003: ระดับสัญญาณ, rating, pull ของ SDO และ CSB (BUS-23, BUS-67): ต้องใช้ datasheet v1.0 (เป็นเอกสารลับ ไม่อยู่ใน `documents/`)
- rating ของขา SGP41 ตอนไม่มีไฟ (BUS-22): ไม่มีใน datasheet v1.0 ต้องถาม Sensirion
- ระดับและขั้วของ EEPA ที่ S12 (BUS-65) และค่า pull-up ของ COMSEL (N7): ถาม Senseair
- low 256 us บน IO6 ปลุกจาก deep sleep ได้ไหม (BUS-43): bench (R-V3-30)
- standby budget ไว้เทียบกับ BUS-69/70: ต้องมี requirement
- coupling ของ SDA/SCL เป็นค่าเผื่อ (+10 %) ไม่ได้ solve จริง ส่วน capacitance ของสายเป็นค่าสมมติ (30-80 pF/m)

## 6. วิธีรันใหม่

รันจาก root ของ repository ต้องมี KiCad 10 (`K` = kicad-cli, `KPY` = python3 ของ KiCad), python3 ที่มี numpy, scipy, matplotlib, ngspice 47 และ `S` = โฟลเดอร์ `scripts` ของ skill ee-review ส่วน `D=design/airgradient-go-main/simulation/buses-levels`

```sh
# inputs (as IN/ of this run): the board's geometry dump and the netlist
mkdir -p /tmp/go && cp PCB/airgradient-go-main/airgradient-go-main.kicad_* /tmp/go/
cp design/airgradient-go-main/layout/project_rules.dru /tmp/go/airgradient-go-main.kicad_dru
$KPY $D/dump.py /tmp/go/airgradient-go-main.kicad_pcb /tmp/go/board.json      # zones as saved; --fill only on this full copy
$K sch export netlist -o /tmp/go/sch.net PCB/airgradient-go-main/airgradient-go-main.kicad_sch   # read for the review rows
# copper, ladders, touch pad board, values
cd $D
python3 xsec_fd.py xsec.json
python3 bus_geom.py /tmp/go/board.json xsec.json
$KPY touch_geom.py ../../../../PCB/touch-pad/touch_pad.kicad_pcb touch_geom.json
python3 bus_calc.py > bus_calc.txt            # writes the board-derived values into buses-levels.json
python3 $S/assert_check.py buses-levels.json --blocks ../../blocks > assert_check.txt
python3 vddsw_off_sweep.py                    # after assert_check (it reads buses-levels.values.inc)
```

ไฟล์: `buses-levels.json` (assertion, ค่า, `value_sources`), `buses-levels.values.inc` (`assert_check.py` เป็นตัวเขียน), bench `i2c_scl_ladder.cir`, `i2c_sda_ladder.cir`, `i2c_vddsw_off.cir`, `int_chg_pulse.cir`, `uart_rc.cir`, ladder `ladder_{scl,sda}_{lo,hi}.inc`, สคริปต์ `xsec_fd.py`, `bus_geom.py`, `touch_geom.py`, `bus_calc.py`, `vddsw_off_sweep.py`, `dump.py` (คัดลอกมาจากงาน power-path ของ 2026-11-24), ผลลัพธ์ `xsec.json`, `bus_geom.json`, `touch_geom.json`, `bus_calc.txt`, `vddsw_off_sweep.txt`, `vddsw_off_sweep.png`, `assert_check.txt`

## รูป (รอบแรก บอร์ด 8c3e6696)

![บัส I²C กับ VDD_SW ตอนรางปิด (รอบรันซ้ำแทนแล้ว: ไม่มีชิ้นส่วน I²C บน VDD_SW อีก)](vddsw_off_sweep.png)

*บัส I²C กับ VDD_SW ตอนรางปิด (รอบรันซ้ำแทนแล้ว: ไม่มีชิ้นส่วน I²C บน VDD_SW อีก)*
