# boot-clocks: การเปิดไฟและ boot ของ U4, strapping pin, Y1, watchdog U7, reset ของ U17

ฉบับภาษาอังกฤษอยู่ที่ [`summary.md`](summary.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ

แบบที่ใช้: GO main 3.1, branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของบอร์ด `8c3e6696`, sha1 ของ schematic หลัก `1039b1a5` ส่วน jumper ตั้งตามบอร์ดจริง: JP7 และ JP8 เชื่อม 1-2 (U17 และ U14 อยู่บน +3.3V) JP1–JP6 เชื่อม 1-2 (ชิ้นส่วนของกลุ่มนี้อยู่บน VDD_SW) ชิ้นส่วนที่ไม่ได้ประกอบไม่ได้นำมาคิด (C34, R37, R3)

assert_check: 30 assertion ได้ 27 PASS, 0 FAIL, 0 WARN, 3 GAP (แถว review ที่ต้องรอบอร์ดชุดแรก), 0 PENDING ส่วน finding ไม่มี stop ไม่มี fix มี note เจ็ดข้อ


## Re-run 2026-12-01 บนบอร์ด 842d8600 (load switch จ่ายแค่ GNSS)

**สถานะ:** การเริ่มทำงานของ ESP32 คริสตัล และ watchdog ไม่เปลี่ยน เรื่องใหม่คือลำดับไฟของ GNSS ตอนใส่แบต กับกฎ reset S12 ผ่าน P7 **review แก้:** corner ช้าของ BOOT-33 คือ −0.40 ms ไม่ใช่ −0.26 ms (R-17) ถ้า R80 เป็น 51K ต้องปิด GNSS อย่างน้อย 4 s ไม่ใช่ 2.5 s (R-16) และขั้วของ EEPA ยังต้องยืนยันกับ Senseair (R-23)

sha1 บอร์ด `842d8600`, sha1 schematic หลัก `abdac7e8` แถว 30 → 46: PASS 38, FAIL 2, WARN 1, GAP 5 bench ใหม่ `gnss_order.cir`, `gnss_off.cir` กราฟ `gnss_rerun1201.png`

![รันซ้ำ 2026-12-01 ซ้าย: ลำดับไฟของ GNSS ตอนใส่แบต (VDD_BAK ต้องผ่าน 0.8 × 1.8 V ก่อนที่ไฟหลักจะผ่าน 0.8 × 2.0 V ตาม TAU1113 Fig. 4) ขวา: VDD_GPS ลดลงหลัง EN_SW low (สเกล log) เทียบกับ 0.3 V มีสองจุดในรูปนี้ที่ review แก้แล้ว: U9 ขึ้นช้าสุด 1.98 V/ms (เส้นส้มในรูปใช้ 2.45 V/ms) corner ช้าจึงเป็น −0.40 ms ไม่ใช่ −0.26 ms และเวลาปิดของ firmware ต้อง ≥ 4 s ถ้า R80 เป็น 51K ไม่ใช่ 2.5 s ตามที่เขียนในรูป](gnss_rerun1201.png)

*รันซ้ำ 2026-12-01 ซ้าย: ลำดับไฟของ GNSS ตอนใส่แบต (VDD_BAK ต้องผ่าน 0.8 × 1.8 V ก่อนที่ไฟหลักจะผ่าน 0.8 × 2.0 V ตาม TAU1113 Fig. 4) ขวา: VDD_GPS ลดลงหลัง EN_SW low (สเกล log) เทียบกับ 0.3 V มีสองจุดในรูปนี้ที่ review แก้แล้ว: U9 ขึ้นช้าสุด 1.98 V/ms (เส้นส้มในรูปใช้ 2.45 V/ms) corner ช้าจึงเป็น −0.40 ms ไม่ใช่ −0.26 ms และเวลาปิดของ firmware ต้อง ≥ 4 s ถ้า R80 เป็น 51K ไม่ใช่ 2.5 s ตามที่เขียนในรูป*


- **ต้องตัดสิน:** VDD_BAK ต่ำกว่า VDD_GPS [BOOT-31] ค่ากลางต่ำกว่า 8 mV ถ้ารวม tolerance ช่วงคือ −157 ถึง +141 mV พอแบตต่ำกว่าราว 3.31 V U9 เข้า dropout แล้ว VDD_BAK ลงตามแบต Tuya §5.1 (หน้า 20) ขอให้ backup ≥ ไฟหลัก แต่วงจรตัวอย่างของ Tuya เอง (Fig. 8 หน้า 25) จ่าย AVDD_BAK จาก VDD ผ่าน diode คือต่ำกว่า VDD ราว 0.3 V จะยอมรับตามหลักฐานนี้ หรือรอคำตอบจาก Allystar (R-02) ก็ได้ pdn-3v3 PDN-28 และ load-switch LSW-61 ได้ข้อสรุปเดียวกัน (ค่ากลาง −28 และ −31 mV)
- **GO firmware (ESP32):**
  - **หลัง power-on reset:** ปิด GNSS หนึ่งครั้ง (EN_SW low อย่างน้อย 2.5 s) แล้วเปิด แก้ BOOT-33 ได้ (ที่ corner ไฟหลักขึ้นก่อน backup 0.26 ms) และใช้แทน reset จาก PRRSTX ที่ไม่ได้ต่อ ทางแก้ฝั่งบอร์ดคือย้าย R33 ไปลง GND ให้ VDD_SW ซึ่งตอนนี้จ่ายแค่ GNSS ปิดอยู่จนกว่า firmware จะสั่งเปิด
  - **ตอนปิด GNSS:** ส่งคำสั่ง power-down รอ 500 ms ขึ้นไปจึงดึง EN_SW ลง และค้างไว้ 2.5 s ขึ้นไป VDD_GPS ลงถึง 0.3 V ที่ 1.40 s (ค่ากลาง) และ 2.13 s (corner ช้า) (load-switch ซึ่ง sweep ค่าตัวเก็บประจุในโมดูลกว้างกว่า ขอ 4 s)
  - **ทุกครั้งที่เปิด GNSS:** ส่งค่า UART ใหม่ เพราะโมดูลเริ่มที่ 9600 baud ถ้าไม่ได้ save ไว้ (Table 10 หน้า 23)
  - **reset S12:** ดูว่า EEPA เป็น low ก่อน แล้วดึง P7 low อย่างน้อย 10 ms (ค่าสมมติ Senseair ไม่ให้ไว้) ปล่อย P7 แล้วรอ 30 ms ก่อนใช้ I²C และรออีก 128 ms ก่อนวัดแบบ single ก่อนตั้ง P7 เป็น output ให้ bit ของ P7 เป็น 1 (ค่า default) ถ้าเขียน 0 ก่อน S12 จะ reset ทันที
  - **EXP_RST:** pulse เดียวตอนนี้ปล่อย EN ของ S12 และเปิด GNSS ด้วย หลัง pulse ให้เขียน P6 กับ P7 ใหม่ทันที และห้าม pulse ภายใน 2.5 s หลังปิด GNSS [BOOT-43]
- **วัดบนบอร์ดแรก:** ปิด GNSS ไว้ที่ 60 °C ขึ้นไป ให้ U0TXD ค้าง high แล้ววัด VDD_GPS และ RXD1 (U18 ขา 3) ทั้งคู่ต้อง ≤ 0.3 V [BOOT-37]; เวลาที่ VDD_GPS ใช้ลงหลัง EN_SW low [BOOT-38]; จับ scope ที่ VDD_BAK กับ +3.3V ตอนใส่แบต [BOOT-32/33]
- **ไม่มีปัญหา:** EN ของ S12 high ได้ 3.11 V (ต้อง ≥ 2.32 V) และ low ไม่เกิน 0.25 V (ต้อง ≤ 0.96 V) อยู่ในช่วงที่ S12 รับได้ทุกสถานะ; I²C ไม่ป้อนไฟย้อนเข้า VDD_SW แล้ว; ตอนปิด GNSS กระแสรั่วของ U25 ยก VDD_GPS ได้แค่ 0.10 V; หลังเปิดเครื่องครั้งแรก backup ขึ้นก่อนไฟหลักเสมอ; PRTRG ที่ปล่อยลอยทำให้โมดูลอยู่ใน mode ปกติ
- **แถวเดิมที่ยังใช้ได้:** BOOT-01 ถึง 30 ใช้ได้ทั้งหมด BOOT-25 และ 28 ถูกแทนด้วย BOOT-44/45 BOOT-26 ยังผ่าน ตอนนี้ VDD_SW มีแค่ GNSS

| ID | คำถาม | ผล เทียบค่าที่ต้องได้ (แหล่ง) | สถานะ |
|---|---|---|---|
| BOOT-31 | VDD_BAK ≥ VDD_GPS ตอน GNSS ทำงาน | −8.2 mV [−157…+141 mV] ต้อง ≥ 0 V (Tuya §5.1 หน้า 20) | FAIL |
| BOOT-32 | ใส่แบต ค่ากลาง: backup ถึง 1.44 V ก่อนไฟหลักถึง 1.6 V | +56 µs ต้อง ≥ 0 s (Tuya Fig. 4 หน้า 20) | PASS (เฉียด) |
| BOOT-33 | เหมือน BOOT-32 แต่ U9 ช้าสุด และ +3.3V เร็วสุด | −259 µs ต้อง ≥ 0 s | FAIL |
| BOOT-34 | PRRSTX ค้าง low เกิน 10 ms หลังไฟทั้งสองขึ้น | 0 s (ไม่ได้ต่อขา) ต้อง ≥ 10 ms (§5.2.1) | WARN (ผู้ใช้ตัดสินแล้ว) |
| BOOT-35 | การเปิดครั้งต่อไป: backup ขึ้นก่อน, PRTRG | VDD_BAK เปิดตลอด, PRTRG ลอย = mode ปกติ | PASS |
| BOOT-36 | ไฟค้างของ VDD_GPS จากกระแสรั่วของ U25 ผ่าน R80 | 102 mV ต้อง ≤ 300 mV (§5.2.2 หน้า 21) | PASS |
| BOOT-37 | ไฟค้างเมื่อรวมกระแสรั่วของ D9 และ U27 | D9 ต้องรั่ว ≤ 2.9 µA ยังไม่มี datasheet | GAP |
| BOOT-38 | ปิด 2.5 s พอไหม (corner ช้า) | 0.223 V ต้อง ≤ 0.3 V | PASS |
| BOOT-39 | EN ของ S12 high ตอน P7 เป็น input | 1.34 เท่า (3.11 V เทียบ 2.32 V) | PASS |
| BOOT-40 | EN ของ S12 low ตอน P7 ดึงลง | 0.26 เท่า | PASS |
| BOOT-41 | pulse EN ที่สั้นที่สุดที่ reset S12 ได้ | PSP15871 ไม่ให้ค่าไว้ | GAP |
| BOOT-42 | เวลาที่ S12 ใช้เริ่มใหม่ และห้ามดึง EN ลงระหว่างเขียน EEPROM | 30 ms / 128 ms / เขียนนานสุด 180 ms, EEPA ต่อเข้า IO9 | PASS |
| BOOT-43 | EXP_RST ทำอะไรตอนนี้ | P7 และ P6 กลับเป็น input: EN ขึ้นใน 4 µs, GNSS เปิด | PASS (มีกฎ firmware) |
| BOOT-44 | ขาของ U17 หลัง reset | P7 มี R44 ดึงไว้, P0 ยังลอย (เพิ่มได้ถึง 80 µA) | PASS |
| BOOT-45 | ไฟย้อนเข้าชิ้นส่วนที่ยังไม่มีไฟ | I²C อยู่บน +3.3V แล้ว, D9/U27 กั้น UART | PASS |
| BOOT-46 | EN ของ S12 อยู่ในช่วง −0.3 V ถึง VBB + 0.3 V | P7, R44 และ S12 อยู่บน +3.3V ทั้งหมด | PASS |

| ID | แถว | หลักฐาน | ผลต่อบอร์ด | ระดับ | ทางแก้ |
|---|---|---|---|---|---|
| N-8 | BOOT-31 | −157…+141 mV, แบตต่ำกว่า 3.31 V แล้ว VDD_BAK เท่ากับแบต | datasheet ไม่ได้บอก อาจทำให้ข้อมูล backup หาย หาตำแหน่งช้า | ตัดสิน | ยอมรับตาม Fig. 8 หรือถาม Allystar |
| N-9 | BOOT-33 | −0.26 ms ที่ corner | ใส่แบตบางครั้ง ไฟหลักขึ้นก่อนแล้วไม่มี reset ตามมา โมดูลอาจเริ่มแบบผิดจนกว่าจะปิดเปิดใหม่ | fix (firmware) | ปิดเปิด GNSS หลัง power-on reset หรือย้าย R33 ลง GND |
| N-10 | BOOT-34/35 | PRRSTX, PRTRG ไม่ได้ต่อ | เข้า BootROM เพื่อกู้ firmware ของโมดูลบนบอร์ดไม่ได้ | note (ยอมรับแล้ว) | ใส่ test pad ในบอร์ดรุ่นหน้า |
| N-11 | BOOT-37 | ไม่มี datasheet ของ D9, U27 | ถ้า D9 รั่วเกิน 2.9 µA ตอนร้อน RXD1 จะค้างเกิน 0.3 V | note (GAP) | หา datasheet, วัดตอนร้อน |
| N-12 | BOOT-38/43 | ลงถึง 0.3 V ที่ 2.13 s | เปิดเร็วกว่านี้ หรือมี EXP_RST GNSS จะเปิดทั้งที่ไฟยังค้าง | note (firmware) | ปิด ≥ 2.5 s (load-switch ขอ ≥ 4 s) |
| N-13 | BOOT-41 | ไม่มีค่า pulse EN | pulse สั้นไปอาจ reset S12 ไม่ได้ | note (GAP) | ≥ 10 ms, ถาม Senseair |

## สรุป (หลัง review)
- **ต้องตัดสิน:** ไม่มีในหัวข้อนี้ ประกอบ U7 ไว้เสมอและคง C33 ไว้ที่ 500 pF เพราะถ้าไม่มี U7 การเปิดไฟบางครั้งอาจ boot ไม่ขึ้น (N-1)
- **ตั้งใน GO firmware หรือ data flash ของ gauge:** มีแค่ GO firmware (ESP32) note สี่ในเจ็ดข้อเป็นงานของ GO firmware แม้ note จะเขียนว่าบอร์ด "ไม่ต้องแก้":
  - ตั้ง P0 และ P7 ของ U17 เป็น output ระดับ low ถ้าปล่อยเป็น input ลอย จะกินกระแสตอน sleep เพิ่มถึง 80 µA และยังมีข้อเสนอที่อยากได้ขาว่างของ U17 (P0 หรือ P7) ไปใช้เป็น EN ของ S12 หรือ PRRSTX ของ GNSS ขาที่ได้งานนั้นไปจะถูกขับตามงานแทน (N-3)
  - ตั้ง P2 ของ U17 เป็น output และ reset จอทุกครั้งที่ boot ก่อนหน้านั้นสาย reset ของ ePaper ลอยอยู่ ทั้งหลังเปิดไฟทุกครั้งและหลัง EXP_RST ทุกครั้ง (N-6)
  - ป้อน DONE ให้ watchdog TPL5010 (DONE อยู่ที่ IO4) อย่างน้อยทุก 429 s − 20 ms ซึ่งเป็นช่วงเวลาที่สั้นที่สุดของทุกเครื่อง ถ้าป้อนห่างกว่านี้ U7 จะ reset U4 (N-5, BOOT-19/20)
  - ประกาศความแม่นของ sleep clock ของ BLE ≥ 250 ppm หรือ calibrate slow clock ใหม่บ่อย ๆ เพราะคริสตัล 32 kHz คลาดได้ถึง −242 ppm ที่ −40 °C ถ้าประกาศค่าแคบกว่านี้ link BLE อาจหลุด (N-2, BOOT-14)
  - data flash ของ gauge: ไม่มี
- **วัดบนบอร์ดแรก:** CS และ SCLK ของ ePaper ตั้งแต่เปิดไฟ (BOOT-12); swing ของ 32 kHz ที่ XTAL_32K_P ด้วย probe ≤ 1 pF ถ้า ≤ 3.2 Vpp Y1 จะอยู่ใน rating ของ drive level (BOOT-18); ความถี่ 32 kHz เทียบกับคริสตัล 48 MHz (rtc_clk_cal) ถ้าอยู่ในราว ±25 ppm แปลว่าประกอบตัว 6 pF ถูกแล้ว (BOOT-30)
- **review เปลี่ยน:** ไม่มีแถวไหนถูกถอนหรือย้ายไปเป็น GAP — review ข้ามหัวข้อเห็นด้วยกับ N-1 ถึง N-7 (`../review/summary.md` §2) แต่แก้กลไกบางอย่างโดยไม่เปลี่ยนผล: ตอนเปิดไฟ VDD_SW ขึ้นใน 0.37 ms ไม่ใช่ 1.8 ms (review C-03 เรื่องเวลาขึ้นของ VDD_SW); เมื่อ VDD_SW ปิด รางจะค้างอยู่ที่ 1.70–2.00 V และ bus ราว 2.28 V ไม่ใช่ 0.6 V ตามที่ BOOT-10 เขียน (review C-05 เรื่อง VDD_SW ตอนปิด); ตัวเก็บประจุ 14.4 µF ของ VDD_SW ไม่ได้อยู่ใน ramp 35–80 µF ของหัวข้อนี้ (review R-12 เรื่องที่ไม่มีหัวข้อไหนตรวจ)
- **ไม่มีปัญหา:** จังหวะ reset ของ EN ด้วย U7 (ปล่อย EN 420 ms หลัง +3.3V), strapping pin (boot จาก SPI), การ reset และสถานะตอนเปิดไฟของ U17, VDD_SW ขึ้นก่อน U4 ออกจาก reset, โหลดของ Y1 (6.11 pF เทียบกับ 6 pF) และ margin ของ gain, ช่วงเวลาของ watchdog (429–479 s), ลำดับไฟตอนเปิดเครื่องและ back-powering ตอนเปิดไฟ (BOOT-01 ถึง 11, 13 ถึง 17, 19 ถึง 29)
- **นับหลัง review:** FAIL เหลือ 0 แถว (= 0 เรื่อง), GAP 3 แถว (BOOT-12, 18, 30) ตัวเลขรวมด้านบนเป็นของก่อน review และ review ไม่ได้เปลี่ยนตัวเลขนี้

## 1. โมเดล

| โมเดล | ไฟล์ | หลักการ | บอกไม่ได้ |
|---|---|---|---|
| การเริ่มของ +3.3V, VDD_SW, /EN | boot_en_ramp.cir; sweep_en_ramp.py | **U8:** ไม่ switch จนครบ Tdelay 321 µs (SLVSEU9D หน้า 6) จากนั้นกระแสขาออกเฉลี่ยเพิ่มขึ้นเป็น S·t จนถึง 3.308 V แล้ว regulate แบบอุดมคติ ค่า S fit กับ SLVSEU9D Fig. 10-30 หน้า 26 (0 ถึง 3.3 V ใน 123 µs, 22 µF 0603 หนึ่งตัว ค่า effective 10–22 µF): 4.4–9.6 kA/s **ราง:** ค่า effective 35/46/80 µF (สมมติ), โหลด 1 mA (สมมติ) **U7:** โมเดล RSTn เป็น 300 Ω ลง ground (VOL 0.3 V ที่ 1 mA, SNAS651A หน้า 6) กดค้างตั้งแต่ +3.3V ผ่านระดับ POR ของ U7 (sweep 0.8–1.8 V) เป็นเวลา t_Rext + tRSTn = 100 + 320 ms typ (หน้า 6, Fig. 9 หน้า 10) **U25:** ตาม VIN แบบเชิงเส้น ใช้ 1.8 ms สำหรับ 10–90 % เมื่อ EN_SW (R33 เข้า 15 pF) ผ่าน 1.30 V (SLVSBE9E Eq. 3 หน้า 11, Eq. 5 หน้า 12) | dynamics ของ loop และ overshoot; slope และ capacitance จริง; U7 ที่ต่ำกว่า 1.8 V |
| stray ของคริสตัล | xtal_cap_fd.py บน xtal_geom.json | แก้สมการ Laplace แบบ finite-volume 3D ของทองแดง F.Cu เหนือ plane In1 เต็มแผ่น; prepreg 0.1164 mm, εr 4.16 (stackup); mask 0.01 mm, εr 3.3 (ค่า default ของ KiCad); ทองแดงอื่นทั้งหมดอยู่ที่ 0 V; ตรวจเทียบกับ Hammerstad-Jensen แล้ว (0.1081 pF/mm, w 0.2 mm, ไม่มี mask); grid study อยู่ใน fd_grid_study.txt | capacitance ภายในโมดูลและของตัวชิ้นส่วน (สมมติ, sweep) |
| ตัวเลขของคริสตัล | xtal_numbers.py; BOOT-13..17 | ค่าจาก FC-135R หน้า 2 (C1 3.4 fF และ C0 1.0 pF typ; B −0.04 ppm/°C² max); gm_crit = 4·ESR·ω²·(C0+CL)²; drive level ตามรูปแบบใน ST AN2867 | amplitude และ gain ของ oscillator |

รอบที่รันด้วย kicad-happy โมเดล R31/C33 เป็น filter 3.18 kHz และโมเดลคริสตัลด้วย stray ทั่วไป 3 pF กับ capacitor ±10 % (CL 7.1 pF) ทั้งสองอย่างใช้กับบอร์ดนี้ไม่ได้

## 2. ผล

**คำในไฟล์นี้**
- **EN (/EN, CHIP_PU):** ขา enable ของ ESP32 ถ้ากดไว้ที่ low U4 จะอยู่ใน reset
- **VIH_nRST / VIL_nRST:** ระดับที่สูงกว่านี้ ESP32 อ่าน EN เป็น high (0.75 × VDD คือ 2.48 V ที่ 3.31 V) และระดับที่ต่ำกว่านี้อ่านเป็น low (0.25 × VDD คือ 0.83 V)
- **VDD:** ราง +3.3V ค่า nominal 3.31 V, worst case 3.21–3.41 V (R-V3-13 คือการยกขาออกของ U8 เป็น 3.31 V)
- **tSTBL:** เวลาที่ไฟเลี้ยงต้องอยู่เหนือ 2.8 V ก่อน EN จะขึ้น: ≥ 50 µs
- **tRST:** pulse low ที่สั้นที่สุดบน EN ที่ยัง reset ESP32 ได้: ≥ 50 µs
- **t_Rext, tRSTn:** ตอนเปิดไฟ U7 อ่านตัวต้านทานตั้งเวลา R25 ก่อน (100 ms typ) แล้วกด RSTn ไว้ที่ low ตามความยาว pulse reset ของมัน (320 ms typ)
- **RSTn, DONE, WAKE:** ขา reset ของ U7 (open drain ต่ออยู่บน EN); ขารับสัญญาณ "ยังทำงานอยู่" จาก U4 (IO4, net WD_RST); ขา wake ของ U7 (ไม่ได้ต่อ)
- **VOL / VOH:** ระดับ low / high ที่ขา output ให้
- **POR:** power-on reset คือการ reset ตัวเองของชิประหว่างที่ไฟเลี้ยงกำลังขึ้น
- **strapping pin:** ขาของ U4 ที่อ่านครั้งเดียวตอน reset เพื่อเลือกโหมด boot: GPIO28 = 1 คือ boot จาก SPI flash, GPIO27 = 1 ขณะกด SW2 คือ USB download
- **EXP_RST, EN_SW, VDD_SW:** สายจาก IO27 ไปขา RESET ของ U17; สายจาก P6 ของ U17 ไปขา ON/OFF ของ U25; ราง 3.3 V แบบเปิดปิดได้ที่ U25 ทำ
- **VIH(on):** ระดับของ EN_SW ที่สูงกว่านี้ U25 จะเปิด: 1.30 V
- **corner, corner เร็ว:** ปลายข้างหนึ่งของช่วง tolerance หรือช่วง sweep ในไฟล์นี้ corner เร็วคือ 35 µF กับ 9.6 kA/s
- **CL:** load capacitance ที่คริสตัลถูกตัดมาให้ใช้ (Y1: 6 pF) บอร์ดให้โหลดเป็น C87 กับ C88 อนุกรมกันบวก stray
- **stray:** capacitance ของทองแดง ขาโมดูล และตัวชิ้นส่วนบนสายคริสตัล
- **ppm, pullability:** ความถี่คลาดเป็นส่วนในล้านส่วน; ppm ต่อ pF ที่โหลดต่างจาก CL
- **turnover:** คริสตัลแบบ tuning fork เดินช้าลงเมื่ออุณหภูมิห่างจากราว 25 °C ออกไป (เป็น parabola, −0.04 ppm/°C² max)
- **ESR:** ความต้านทานอนุกรมของคริสตัลที่ oscillator ต้องเอาชนะ
- **gm_crit:** gain ที่ oscillator ต้องให้เพื่อให้คริสตัลเริ่มสั่น ยิ่ง ESR × (C0 + CL)² มาก ยิ่งต้องการ gain มาก
- **drive level (DL):** กำลังที่สูญเสียในคริสตัล Y1 rating 0.5 µW
- **f32k, rtc_clk_cal:** ความถี่ของ clock 32 kHz และ routine ของ ESP-IDF ที่วัดความถี่นี้เทียบกับคริสตัล 48 MHz
- **ΔICCP:** กระแสเลี้ยงที่ U17 กินเพิ่มต่อหนึ่ง input ที่ค้างอยู่ระหว่างระดับ
- **ตรวจด้วยตา, review:** แถวที่ตัดสินจากการอ่าน datasheet และ netlist ไม่ใช่จากตัวเลข บันทึกอยู่ใน `boot-clocks.json`
- **[a…b]:** ช่วงเมื่อคิดทุก corner ของ tolerance
- **requirement:** R-V3-36 (คริสตัล 32 kHz Y1 กลับมาที่ IO0/IO1), R-V3-52 (EN_SW ไปอยู่ที่ P6 ของ U17 และ IO27 ใช้ reset U17), R-LP-02 (DONE ของ watchdog อยู่ที่ IO4; R25 51K, 7–8 นาที)
- **เอกสาร:** MINI-1 = datasheet ของโมดูล ESP32-C5-MINI-1 v1.4; chip DS = datasheet ของชิป ESP32-C5 v1.5 (ค่าที่มีแค่ในเอกสารของชิป); HDG = Espressif ESP32-C5 Hardware Design Guidelines 2026-10-12; part.md = บันทึกชิ้นส่วนของ Y1 (`design/parts/X1A0001410006/part.md`); AN2867 = application note เรื่อง oscillator ของ ST; CHANGES-v3 = รายการเปลี่ยนจาก v2 เป็น v3 ใน repository

**ชิ้นส่วนในไฟล์นี้**
- U4: โมดูล ESP32-C5-MINI-1-N4 ตัวประมวลผล ขา IO4 = DONE ไป U7, IO8 = BUZZ, IO15 = CS ของ ePaper, GPIO23 = clock ของ SPI, IO27 = EXP_RST, GPIO28 = strap ของ boot
- U7: watchdog timer TPL5010DDCR (SNAS651A): กด EN ไว้ที่ low ตอนเปิดไฟ และ reset U4 ถ้าไม่มีการป้อน DONE
- U8: ตัวแปลงไฟ buck-boost TPS63802 (SLVSEU9D): ทำ +3.3V
- U17: I/O expander TCA6408A (SCPS192E): P6 = EN_SW, P2 = reset ของ ePaper, P0 และ P7 ไม่ได้ใช้
- U25: load switch TPS27081A (SLVSBE9E): ทำ VDD_SW จาก +3.3V โดย R76 100K และ R77 10K กำหนดระดับที่เปิดและ slew
- Y1: คริสตัล 32.768 kHz Epson FC-135R สั่งเป็น CL 6 pF (LCSC C94673), C87, C88: ตัวเก็บประจุโหลด 8.2 pF ของคริสตัล
- R31 100K และ C33 500 pF: pull-up และตัวเก็บประจุของ EN
- R25 51K: ตั้งช่วงเวลาของ U7, R33 1M: pull-up ของ EN_SW, R60 100K: pull-up ของ EXP_RST, R39 100K: pull-up ของ CS ของ ePaper
- R36 10K: pull-up ของ GPIO28, SW2: ปุ่มที่ดึง GPIO28 ลง low (โหมด download)
- Q4: transistor SS8050-G ที่ขับ buzzer โดย base รับสัญญาณจาก IO8
- U3: fuel gauge และวงป้องกันแบต BQ27742 (SLUSBV9D), U5: charger BQ25628 (SLUSEG4C), U15: bus switch TMUX121 ไปยัง SPS30 (SCDS381), U14: accelerometer LIS2DH12
- บน VDD_SW: U10 SGP41, U12 SHT4x, U13 SPL07-003, U16 Senseair S12, CN3 (header I²C สำรอง), U18 GNSS TAU1113 (เฉพาะ VCC ส่วน V_BCKP มาจาก VDD_BAK ซึ่งเป็นรางสำรอง 2.8 V)

ผล = จาก simulation หรือการคำนวณ ไม่ใช่ค่าที่วัดจากบอร์ด

| ID | ข้อที่ตรวจ | ผล (sim/คำนวณ) | ลิมิต | ที่มา | สถานะ |
|---|---|---|---|---|---|
| BOOT-01 | EN ผ่าน VIH_nRST หลัง +3.3V ถึง 2.8 V อย่างน้อย tSTBL | 420 ms (sweep 419.92–420.04) | ≥ 50 µs | MINI-1 v1.4 Table 4-8, Fig. 4-2 หน้า 20 | PASS |
| BOOT-02 | U7 ดึง EN ลงต่ำพอให้ ESP32 อ่านเป็น low ไหม | U7 ดึง EN ลงถึง 0.30 V (0.36 เท่าของลิมิต [0.35…0.37]) | ≤ 0.83 V: VIL_nRST = 0.25 × VDD (0.80 V ที่ 3.21 V) | TPL5010 (SNAS651A) หน้า 6; MINI-1 Table 6-3 หน้า 33 | PASS |
| BOOT-03 | EN สูงพอไหมหลัง U7 ปล่อย | 3.30 V: 3.31 V หักแรงดันตก 5 mV จาก leakage ผ่าน R31 (1.33 เท่าของลิมิต) | ≥ 2.48 V: VIH_nRST = 0.75 × VDD | MINI-1 Table 6-3 หน้า 32 | PASS |
| BOOT-04 | pulse reset ของ watchdog (tRSTn) เทียบกับ tRST | 320 ms (typ) | ≥ 50 µs | SNAS651A หน้า 6 | PASS |
| BOOT-05 | U7 ดึง EN ลงทันเวลา | ตรวจด้วยตาแล้ว: EN < 0.75·VDD ทั้ง 36 กรณี | review | SNAS651A 7.3 หน้า 5, 8.3.3 หน้า 10 | PASS |
| BOOT-06 | ramp ของ +3.3V สำหรับ POR ของ U17 ค่า nominal | 204 µs | 0.1 ms – 2 s | SCPS192E Table 10-1 หน้า 31 | PASS |
| BOOT-07 | เหมือนข้างบน corner เร็ว | 153 µs (sweep 153–340) | 0.1 ms – 2 s | เหมือนข้างบน | PASS |
| BOOT-08 | GPIO28 = 1 ตลอดช่วง reset ทำให้ U4 boot จาก SPI | 3.31 V หัก leakage 0.4 mV (1.33 เท่าของลิมิต) | ≥ 2.48 V: VIH = 0.75 × VDD | MINI-1 Tables 4-1..4-3 หน้า 16-18 | PASS |
| BOOT-09 | GPIO27 = 1 ตลอดช่วง reset (เข้า USB download ด้วย SW2) | 3.30 V: 3.31 V หัก 5 mV ผ่าน R60 กับ pull-up (1.33 เท่าของลิมิต) | ≥ 2.48 V: VIH = 0.75 × VDD | MINI-1 Tables 4-3, 4-5 | PASS |
| BOOT-10 | strap อื่นไม่มีผล แม้ VDD_SW ปิดอยู่ | ตรวจด้วยตาแล้ว | review | MINI-1 Tables 4-1..4-7 | PASS |
| BOOT-11 | IO15 (CS ของ ePaper) สูงกว่า VIH ของ SSD1680 ตลอดช่วง reset | 3.28 V: 3.31 V หัก 33 mV ผ่าน R39 กับ pull-up (1.24 เท่าของลิมิต) | ≥ 2.65 V: VIH ของ SSD1680 = 0.8 × VDDIO | SSD1680 หน้า 40; chip DS v1.5 Table 2-1 หน้า 20 (เฉพาะ chip) | PASS |
| BOOT-12 | มีอะไรขับ IO15 (CS ของ ePaper ซึ่งเป็นขา SPICS1 สำหรับเลือก flash ของโมดูลด้วย) ลง low ระหว่างที่ U4 รัน ROM boot ไหม | ยังไม่ได้ตรวจ; โมดูล N4 ไม่มี PSRAM จึงไม่ควรมี และถึงมี clock ของจอ (GPIO23) ก็ยังนิ่งอยู่ | IO15 ต้องอยู่ที่ high ตลอดการ boot ถ้าไม่เป็นอย่างนั้น จอจะเห็น CS โดยไม่มี clock จึงไม่มีการเขียน | โมดูล ESP32-C5-MINI-1 (v1.4) Table 3-1 note 2 หน้า 14 | GAP จนกว่าจะดูบนบอร์ดแรก: จับ scope ที่ CS และ SCLK ของ ePaper ตั้งแต่เปิดไฟ |
| BOOT-13 | offset ของ Y1 ที่ 25 °C (tolerance ตามแบบ) | −3.9 ppm [−8.9…+1.3] | ±20 ppm | FC-135R หน้า 2 | PASS |
| BOOT-14 | error ของ 32 kHz แย่สุดตอนอุณหภูมิต่ำ (−40 °C): offset จากโหลดรวม spread ของโมดูล, tolerance −20 ppm, aging ปีแรก −3 ppm และ turnover | −223 ppm [−242…−201] | ±500 ppm (งบความคลาดของ sleep clock ของ BLE) | part.md; FC-135R หน้า 2 | PASS |
| BOOT-15 | error ของ 32 kHz สูงสุดที่ 25 °C ถ้า Y1 เป็นตัว CL 12.5 pF จริง: offset จากโหลดรวม spread ของโมดูล, tolerance +20 ppm, aging ปีแรก +3 ppm | +136 ppm [+117…+158] | ±500 ppm | FC-135R หน้า 2 | PASS |
| BOOT-16 | ESR ของ Y1 อยู่ในช่วงที่ oscillator 32 kHz ของ ESP32 รับได้ไหม | สูงสุด 50 kΩ (0.71 เท่าของลิมิต) | ≤ 70 kΩ | Epson FC-135R หน้า 2; MINI-1 Fig. 9-1 หน้า 51 | PASS |
| BOOT-17 | gain ที่ oscillator ต้องให้เพื่อให้ Y1 เริ่มสั่น (gm_crit) เทียบกับคริสตัลและโหลดของวงจรอ้างอิง Espressif | 0.43 µA/V คือ 0.445 เท่าของวงจรอ้างอิง [0.414…0.474] | ≤ 0.96 µA/V ซึ่งเป็นค่าที่วงจรอ้างอิง (70 kΩ, 12 pF + 12 pF) ต้องการ | MINI-1 Fig. 9-1 หน้า 51 | PASS |
| BOOT-18 | กำลังที่สูญเสียใน Y1 (drive level) อยู่ใน rating ไหม | ยังไม่ได้วัด; ขอบเขตเมื่อ swing เต็มราง: 0.43 µW ที่ 3.31 V และ 0.51–0.62 µW ที่ 3.6 V | ≤ 0.5 µW สำหรับใช้งาน (Y1 ไม่เสียหายจนถึง 1.0 µW) | Epson FC-135R หน้า 2 | GAP จนกว่าจะวัด: วัด swing ที่ XTAL_32K_P ด้วย probe ≤ 1 pF ถ้า ≤ 3.2 Vpp ก็อยู่ใน 0.5 µW |
| BOOT-19 | ช่วงเวลาของ TPL5010 สั้นสุด | 453 s [429…479] | ≥ 420 s | R-LP-02; SNAS651A Eq. 3, หน้า 13, หน้า 6 | PASS |
| BOOT-20 | ช่วงเวลาของ TPL5010 ยาวสุด | เหมือนข้างบน | ≤ 480 s | เหมือนข้างบน | PASS |
| BOOT-21 | DONE จาก U4 (IO4) สูงพอสำหรับ U7 ไหม | ≥ 2.65 V: VOH = 0.8 × VDD (1.14 เท่าของลิมิต) | ≥ 2.32 V: VIH ของ U7 = 0.7 × VDD | MINI-1 Table 6-3; TPL5010 (SNAS651A) หน้า 6 | PASS |
| BOOT-22 | หน้าที่ของ DONE/WAKE; DONE ลอยขณะ U4 อยู่ใน reset | ตรวจด้วยตาแล้ว | review | SNAS651A หน้า 7-10 | PASS |
| BOOT-23 | RESET ของ U17 ถูกดึงไว้ที่ high ตอนเปิดไฟไหม | 3.30 V: 3.31 V หัก 5 mV ผ่าน R60 กับ pull-up (1.43 เท่าของลิมิต) | ≥ 2.32 V: VIH(RESET) = 0.7 × VCCI | TCA6408A (SCPS192E) หน้า 5, 7 | PASS |
| BOOT-24 | margin ของ EN_SW เหนือ VIH(on) ของ U25 เมื่อ P6 เป็น input | 0.91 V [0.80…1.02]: EN_SW 2.21 V เทียบกับ 1.30 V | ≥ 0 | SLVSBE9E Eq. 5 หน้า 12; SCPS192E Table 8-8 หน้า 26 | PASS |
| BOOT-25 | สถานะ port ของ U17 หลัง POR | ตรวจด้วยตาแล้ว | review | SCPS192E หน้า 25-26 | PASS |
| BOOT-26 | VDD_SW ถึง 90 % ก่อน U4 ออกจาก reset | VDD_SW ถึง 90 % ก่อนที่ U4 จะออกจาก reset 418 ms | ≥ 0 | CHANGES-v3 §2; R-V3-52 | PASS |
| BOOT-27 | ลำดับไฟตอนเปิดเครื่อง สองกรณี | ตรวจด้วยตาแล้ว | review | SLUSBV9D Fig. 15 หน้า 19; SLUSEG4C หน้า 21 | PASS |
| BOOT-28 | รายการ back-powering | ตรวจด้วยตาแล้ว | review | netlist; SLUSBV9D หน้า 6; SCDS381 หน้า 5 | PASS |
| BOOT-29 | ไม่มี supervisor (ไฟตกช้า) | ตรวจด้วยตาแล้ว (N-4) | review | HDG หน้าพิมพ์ 7 / PDF หน้า 10 | PASS |
| BOOT-30 | โมดูลเพิ่ม capacitance ที่ขาคริสตัลเท่าไร ค่านี้กำหนด offset ความถี่ของ Y1 ที่ 25 °C | ไม่มีในเอกสาร; สมมติ 2.70 pF ต่อขา ได้ −3.9 ppm และ spread ที่สมมติให้ −22.4 ถึง +18.3 ppm (xtal_numbers.txt) | offset อยู่ใน ±20 ppm ซึ่งเป็น tolerance ของ Y1 เอง (งบ BLE ใน BOOT-14 รวม spread นี้ไว้แล้ว) | โมดูล ESP32-C5-MINI-1 (v1.4) Table 6-3 หน้า 32; R-V3-36 | GAP จนกว่าจะวัดบนบอร์ดแรก: วัดความถี่ 32 kHz เทียบกับคริสตัล 48 MHz (rtc_clk_cal) |

### คำตอบของหกข้อที่ให้ตรวจ

1. **EN:** R31 100K ไป +3.3V, C33 500 pF และ RSTn แบบ open-drain ของ U7 อยู่บน node /EN (τ 50 µs)
   - +3.3V ถึง 2.8 V ที่ 0.51 ms (0.46–0.64 ms ตลอด sweep) ramp ขึ้นถึง 99 % ใช้ 0.2 ms
   - U7 กด EN ไว้ที่ low นาน t_Rext + tRSTn EN จึงปล่อยที่ 420.5 ms หลังปล่อยแล้ว rise 10–90 % ใช้ 110 µs
   - ถ้ามีแค่ R31/C33 (Espressif แนะนำ 10K/1 µF ใน MINI-1 หน้า 52 และ HDG หน้าพิมพ์ 7) EN จะปล่อยหลัง 2.8 V แค่ 24–42 µs ไม่ถึง tSTBL 50 µs (N-1)
2. **Strapping pin:**
   - boot จาก SPI ต้องการแค่ GPIO28 = 1 ซึ่ง R36 10K กับ pull-up ภายในดึงไว้
   - GPIO27 = 1 (R60 และ pull-up ภายใน) SW2 จึงใช้เลือก USB download ได้
   - GPIO26 = 1 และไม่มีผล ส่วน GPIO25 ลอย (ใช้เลือกแค่ edge ของ SDIO)
   - MTMS/MTDI อ่านได้ 1 หรือได้ 0 ถ้า U4 restart ตอน VDD_SW ปิดอยู่ ทั้งสองกรณีไม่มีผลต่อการ boot (review C-05: เมื่อ VDD_SW ปิด bus อยู่ราว 2.28 V ไม่ใช่ 0.6 V ซึ่งต่ำกว่า VIH 2.48 V ของ U4 แต่ก็ยังไม่มีผลต่อการ boot)
   - GPIO7 = 1 (pull-up บนโมดูลหน่วยความจำ) และ eFuse ค่า default ไม่สนใจขานี้
   - VDD_SW เปิดทุกครั้งที่เปิดไฟ กรณี "VDD_SW ปิดตอน boot" จึงเกิดเฉพาะตอน U4 restart ขณะที่ GO firmware สั่งปิดรางค้างไว้
   - **IO15:** R39 รวมกับ pull-up ของ SPICS1 (มีแค่ใน datasheet ของ chip) ให้ 3.28 V เทียบกับ VIH 2.65 V ของ SSD1680 ส่วน clock ของจอ (GPIO23) ไม่ใช่ขา flash จึงไม่มีอะไรขับจนกว่า GO firmware จะตั้งค่า BOOT-12 ยังไม่ได้ข้อสรุป
3. **Y1:**
   - field solve: 1.33 pF (P) และ 1.32 pF (N) ลง ground ระหว่างสองขา 0.0025 pF
   - ฝั่งโมดูลต่อขา: CIN 2.0 pF (MINI-1 Table 6-3, typ, ขาทั่วไป) + ลายในโมดูล 0.55 pF (สมมติ) + ตัวชิ้นส่วน 0.15 pF (สมมติ) คิดเป็น stray แบบ lumped 2.0 pF
   - **CL = 6.11 pF** เทียบกับ 6 pF: 5.96–6.26 pF ตาม tolerance ของแบบ, 5.51–6.71 pF เมื่อรวม spread ของโมดูล
   - pullability 33.6 ppm/pF คำนวณจาก C1 และ C0 (datasheet ไม่ได้ให้ค่านี้)
   - offset ที่ 25 °C: −3.9 ppm ไฟล์นี้ใช้ค่าของ BOOT-13 ทุกที่ ค่านี้ใช้ capacitance จาก field solve เป็น 1.33/1.32 pF ซึ่งเป็นค่าที่ grid study ลู่เข้าหา (fd_grid_study.txt) ส่วน xtal_numbers.txt ใช้ 1.318/1.311 pF ของ grid 0.025 mm และพิมพ์ −3.8 ppm และ offset อื่นข้างล่างที่มาจากไฟล์นั้นก็สูงกว่าราว 0.1 ppm ด้วยเหตุผลเดียวกัน ถ้าตัวจริงเป็น 7, 9 หรือ 12.5 pF: +27, +69 หรือ +113 ppm
   - ESR 50 kΩ เทียบกับ 70 kΩ ส่วน gain ที่ต้องใช้เป็น 0.445 เท่าของที่วงจรอ้างอิงของ Espressif ต้องใช้
4. **U7:**
   - ช่วงเวลาเมื่อใช้ R25 51K 1 %: 453 s ตาม Eq. 3, 443–464 s ตลอดช่วงของตัวต้านทาน, 429–479 s เมื่อรวมลิมิตของ oscillator
   - VOL ของ RSTn 0.30 V เทียบกับ VIL_nRST 0.80 V ระหว่างที่เป็น low มีกระแส 34 µA ไหลผ่าน R31
   - WAKE ไม่ได้ต่อ ส่วน DONE: VOH 0.8·VDD เทียบกับ VIH 0.7·VDD
   - ตอนเปิดไฟ U7 กด RSTn ไว้ที่ low ราว 0.42 s
5. **U17:**
   - R60 และ pull-up ของ GPIO27 ดึง RESET ไว้ที่ high ตอนเปิดไฟ U17 จึง reset ด้วย POR ของตัวเองเท่านั้น
   - ramp (153–340 µs) อยู่ในช่วง POR 0.1–2000 ms ของตัวนี้ หลัง POR ทุก port เป็น input
   - **EN_SW ไม่ได้กด VDD_SW ไว้ให้ปิด** เมื่อ P6 เป็น input EN_SW จะอยู่ที่ 2.10 V ขึ้นไป เทียบกับ VIH(on) 1.30 V VDD_SW จึงถึง 90 % ราว 2 ms หลัง +3.3V ตามที่ R-V3-52 ตั้งใจไว้
6. **ลำดับไฟ:** ดูสองตารางข้างล่าง

**ลำดับไฟตอนเปิดเครื่อง** (เวลานับจากจังหวะ enable ของ U8)

| ขั้น | ใส่เซลล์ | USB ไม่มีเซลล์ |
|---|---|---|
| แหล่งไฟ | BQ27742 POR ในสถานะ UVP (DSG ปิด) แล้วเข้า NORMAL (SLUSBV9D Fig. 15 หน้า 19) → Pack+ | VBUS → REGN หลัง 220 ms บวกการทดสอบ poor-source 30 ms (SLUSEG4C 8.3.3 หน้า 21) |
| SYS | BATFET เปิด (SLUSEG4C 8.3.2 หน้า 21) | buck ไปที่ VSYSMIN (≥ 3.52 V, หน้า 9) |
| VDD_BAK | ขึ้นพร้อม Pack+ | ตามขา BAT ของ charger (ไม่ได้คำนวณ) |
| +3.3V | 2.8 V ที่ 0.51 ms | เหมือนกัน แต่ช้ากว่าราว 250 ms |
| VDD_SW 90 % | 2.5 ms | เลื่อนไปเท่ากัน |
| ปล่อย EN | 420.5 ms | ราว 0.67 s หลังเสียบ |
| +5V (CN1) | ปิดจนกว่า GO firmware จะเปิด OTG | เปิดเมื่อ PMID_GD เป็น high ก่อน +3.3V |
| gauge U3 | มีไฟ | ไม่มีไฟ |

**Back-powering**

| ชิ้นส่วน | ทางเข้า | เมื่อไร | สรุป |
|---|---|---|---|
| U10, U12, U13, U16, CN3 | SDA, SCL ผ่าน 4.7K | ~2 ms ทุกครั้งที่เปิดไฟ และตลอดเวลาที่สั่งปิด VDD_SW ค้างไว้ | ≤ 0.6 mA ต่อเส้น VDD_SW ยกขึ้นราว 0.2 V กรณีที่ค้างนานเป็นประเด็นที่รู้อยู่แล้วและยังไม่ได้ข้อสรุป (CHANGES-v3 §6) |
| U18 | RXD1 ผ่าน R74 | VDD_SW ปิด | รู้อยู่แล้ว (CHANGES-v3 §6) ไม่เกิดตอนเปิดไฟ |
| U3 | SDA, SCL | USB ไม่มีเซลล์ | rating 5.5 V แม้ไม่มีไฟเลี้ยง (SLUSBV9D หน้า 6) |
| ฝั่ง S ของ U15 | PM_SDA, PM_SCL | +5V มาก่อน +3.3V | power-off isolation, ≤ 10 µA (SCDS381 หน้า 5) |
| U18 | V_BCKP | ก่อน VCC | ตั้งใจไว้ |

## 3. ข้อที่พบ (finding)

เป็น note ทั้งหมด ไม่มีอะไรบนบอร์ดที่ต้องแก้ ส่วน N-2, N-3, N-5 และ N-6 เป็นงานของ GO firmware (ESP32) ซึ่งรวมไว้ในหัวข้อสรุปด้านบนแล้ว

| ID | ขา / แถว | หลักฐาน | ผลต่อบอร์ด | ระดับ | ทางแก้ |
|---|---|---|---|---|---|
| N-1 | BOOT-01, /EN | RC อย่างเดียวได้ 24–42 µs < tSTBL 50 µs ถ้ามี U7 margin เป็น 420 ms | ไม่มีผลตราบที่ประกอบ U7 ถ้าไม่มี U7 การเปิดไฟบางครั้งอาจ boot ไม่ขึ้น | note | ประกอบ U7 ไว้เสมอ อย่าเพิ่มค่า C33: RSTn ของ U7 ทดสอบไว้ที่ 50 pF |
| N-2 | BOOT-14 | turnover ของ tuning fork: −196 ppm ที่ −40 °C, −169 ppm ที่ +85 °C รวมแย่สุด −242 ppm | อยู่ใน 500 ppm แต่ถ้า GO firmware ประกาศความแม่นของ sleep clock ของ BLE แคบกว่านี้ link BLE อาจหลุดตอนอุณหภูมิต่ำ | note | GO firmware (ESP32): ประกาศ ≥ 250 ppm หรือ calibrate slow clock ใหม่บ่อย ๆ |
| N-3 | U17 P0, P7 | เป็น input ที่ไม่ได้ต่ออะไรหลัง POR; ΔICCP สูงถึง 80 µA (SCPS192E หน้า 7) | กระแส sleep เพิ่มขึ้นถึง 80 µA จนกว่า GO firmware จะเขียนค่าให้ U17 และเป็นอีกทุกครั้งหลัง EXP_RST | note | GO firmware (ESP32): ตั้ง P0 และ P7 เป็น output ระดับ low ขาว่างของ U17 (P0 หรือ P7) ยังมีข้อเสนอให้ใช้เป็น EN ของ S12 (ข้อ F1 ของหัวข้อ load-switch) หรือ PRRSTX ของ GNSS (review R-02 เรื่องไฟสำรองและขา reset ของ GNSS) |
| N-4 | BOOT-29 | ไม่มี supervisor 3.0 V (HDG หน้าพิมพ์ 7) | หลัง brown-out U4 ต้องพึ่ง brown-out logic ภายในตัวเอง ถ้าค้างจะค้างอยู่ 7.2–8 นาทีจนกว่า U7 จะทำงาน | note | ไม่มี |
| N-5 | BOOT-19/20 | 429–479 s ส่วน R-LP-02 เขียนว่า "roughly 7–8 min" | เครื่องที่อยู่ปลาย 429 s จะ reboot ถ้า DONE มาช้ากว่านั้น ส่วนการป้อน DONE ทุก ≤ 7 นาทีปลอดภัยกับทุกเครื่อง | note | GO firmware (ESP32): ป้อนทุก ≤ 429 s − 20 ms |
| N-6 | U17 P2, ePaper RES | เป็น input หลัง POR และหลัง EXP_RST ไม่มี pull ทั้งบนบอร์ดและใน SSD1680 | reset ของจอลอยจนกว่า GO firmware จะตั้ง P2 กรณี EXP_RST รู้อยู่แล้ว (R-V3-52) แต่ก็เกิดแบบเดียวกันทุกครั้งที่เปิดไฟ | note | GO firmware (ESP32): ตั้ง P2 เป็น output และ reset จอตอน boot |
| N-7 | IO8 BUZZ | ไม่มี pull ทั้งตอน reset และหลัง reset (มีแค่ใน chip DS) และไม่มี pull-down ที่ base ของ Q4 | base ของ Q4 ลอยอยู่ราว 0.4 s ไม่น่าจะมีเสียงคลิก | note | ไม่จำเป็น (ใส่ pull-down 100K ก็หมดข้อสงสัย) |

**ขอบเขตของ drive level (BOOT-18)** DL = ESR·(π·f·Ctot·Vpp)²/2 โดย ESR 50 kΩ และ Ctot 12.2–13.4 pF:
- swing เต็มรางที่ 3.31 V: 0.43 µW
- swing เต็มรางที่ 3.6 V: 0.51–0.62 µW
- swing 1 Vpp: 0.04 µW
- ถึงลิมิต 0.5 µW ที่ 3.24 Vpp

## 4. เทียบกับผลรุ่นก่อน

| รุ่นก่อน | ตอนนั้น | ตอนนี้ | เหตุผล |
|---|---|---|---|
| electrical-2026-11-25, คริสตัล "not computed" | 6.1–7.1 pF, "runs slow" | 6.11 pF, −3.9 ppm | ตอนนี้มีลายทองแดงที่ route แล้ว: field solve ได้ 1.33 pF ต่อขา |
| part.md / R-V3-36 | สมมติ stray รวม 2–3 pF | 2.0 pF | ปลายล่างของค่าที่สมมติ |
| kicad-happy | CL 7.1 pF; มอง R31/C33 เป็น filter | 6.11 pF; R31/C33 เป็นวง reset ที่ U7 เป็นตัวกำหนดเวลา | เครื่องมือสมมติค่า stray เอง และมอง RC ทุกชุดเป็น filter |
| R-V3-52 | EN_SW ≥ 2.31 V | ≥ 2.10 V (VDD 3.21 V บวก 0.1 µA ที่สมมติให้ขา ON/OFF ของ U25) | ใช้ค่าขาเข้าแบบ worst case; margin ยังเหลือ 0.80 V |
| R-LP-02 | 7–8 นาที | 429–479 s | SNAS651A Eq. 3 รวมลิมิตของตัวต้านทานและ oscillator |

## 5. ยังไม่ได้ข้อสรุป

| คำถาม | อะไรจะตอบได้ |
|---|---|
| SPICS1 ระหว่าง boot (BOOT-12) | จับ scope ที่ CS และ SCLK ของ ePaper ตั้งแต่เปิดไฟบนบอร์ดชุดแรก |
| amplitude ของ oscillator (BOOT-18) | ใช้ probe ≤ 1 pF วัดที่ XTAL_32K_P ถ้า ≤ 3.2 Vpp DL ก็อยู่ในลิมิต |
| capacitance ฝั่งโมดูล (BOOT-30) | วัด f32k เทียบกับคริสตัล 48 MHz (rtc_clk_cal) ถ้าอยู่ในราว ±25 ppm แปลว่าเป็นตัว 6 pF ถ้าได้ +27, +69 หรือ +113 ppm ก็ชี้ว่าเป็นตัว 7, 9 หรือ 12.5 pF |
| slope ของ soft-start ของ U8 และ capacitance effective ของ +3.3V | จับ scope ที่ +3.3V ตอนใส่เซลล์ มีแค่ margin ของ BOOT-06/07 ที่ขึ้นกับค่านี้ |
| ระดับ POR ของ U7 | จับ scope ที่ +3.3V และ EN จาก sweep แล้ว boot ได้เรียบร้อยทุกระดับจนถึง 1.8 V |
| การคายประจุของ C33 เข้า RSTn (1.65 nC) | ไม่จำเป็น เว้นแต่จะเพิ่มค่า C33 |
| ค่าความแม่นของ sleep clock ของ BLE | ค่าที่ตั้งใน GO firmware (ESP32) (N-2) |

หัวข้อนี้ไม่ได้ส่งให้ reviewer subagent ของ ee-review ตรวจ แต่ reviewer ข้ามหัวข้อตรวจหัวข้อนี้ในภายหลังแล้ว ดู `../review/summary.md` ซึ่งตรวจ N-1 ถึง N-7 และเห็นด้วย (section 2 แถวสุดท้าย)

## 6. รันใหม่

รันจาก root ของ repository โดยทำงานบนสำเนาของ `PCB/airgradient-go-main/` และ `S=design/airgradient-go-main/simulation/boot-clocks`

```
$KPY $S/board_dump.py /tmp/go/airgradient-go-main.kicad_pcb /tmp/board.json
$KPY $S/xtal_geom.py /tmp/board.json 119.5,116.5,128.0,126.5 $S/xtal_geom.json
python3 $S/xtal_cap_fd.py $S/xtal_geom.json $S/xtal_cap.json --dxy 0.025 --validate --png $S/xtal_potential.png
python3 $S/xtal_numbers.py > $S/xtal_numbers.txt
python3 ~/.claude/skills/ee-review/scripts/assert_check.py $S/boot-clocks.json --blocks design/airgradient-go-main/blocks
(cd $S && python3 sweep_en_ramp.py /tmp/bc-sweep --ngspice /opt/homebrew/bin/ngspice > sweep_en_ramp.txt)
(cd $S && python3 plot_en_ramp.py /tmp/bc-plot --ngspice /opt/homebrew/bin/ngspice)
```

`xtal_geom.json` ที่สร้างใหม่จาก snapshot เหมือนกับไฟล์ในโฟลเดอร์ทุกประการ

*เขียนโดย agent `boot-clocks` แล้ว orchestrator บันทึกลงไฟล์นี้ เพราะในระบบนี้ subagent เขียนไฟล์ `.md` เองไม่ได้*

## รูป (รอบแรก บอร์ด 8c3e6696)

![EN ของ ESP32 ตอนเปิดไฟ](boot_en_ramp.png)

*EN ของ ESP32 ตอนเปิดไฟ*

![ผลคำนวณสนามของ stray capacitance รอบคริสตัล 32.768 kHz](xtal_potential.png)

*ผลคำนวณสนามของ stray capacitance รอบคริสตัล 32.768 kHz*
