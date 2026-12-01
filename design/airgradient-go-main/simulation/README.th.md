# ผล simulation ของบอร์ดหลัก GO รุ่น 3.1

ไฟล์นี้รวม simulation ทางไฟฟ้าทั้งหมดของบอร์ดหลักไว้ที่เดียว ทั้งเรื่องที่ยังเป็นความเสี่ยงค้างอยู่ และเรื่องที่เคยรันบนบอร์ดรุ่นก่อน ซึ่งรอบนี้รันใหม่บนลายทองแดงของ 3.1 ที่ route เสร็จแล้ว

ฉบับภาษาอังกฤษอยู่ที่ [`README.md`](README.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ ความหมายของรหัสต่าง ๆ อยู่ในหัวข้อ "คำที่ใช้ในไฟล์ชุดนี้" ด้านล่าง

- **แบบที่ใช้:** branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของไฟล์บอร์ด `8c3e6696`, sha1 ของ schematic หลัก `1039b1a5`
- **วันที่:** 2026-11-30
- **วิธี:** ee-review ขั้น 2 และ 3 (`~/.claude/skills/ee-review/`)
  - แต่ละข้อที่ตรวจคือ assertion หนึ่งข้อ ลิมิตมาจากนอกแบบ (หน้าใน datasheet, ข้อในมาตรฐาน หรือรหัส requirement) ส่วนผลมาจากแบบ คือได้จาก simulation หรือการคำนวณ ไม่ใช่ค่าที่วัดจากบอร์ด
  - `assert_check.py` คำนวณทุกข้อที่ทุก corner ของ tolerance และรัน ngspice bench
- **ขั้นตอน:**
  - agent หนึ่งตัวต่อหนึ่งหัวข้อ แปดตัวทำพร้อมกัน ทุกตัวอ่าน snapshot เดียวกันของ commit นี้แบบอ่านอย่างเดียว
  - datasheet ใช้เฉพาะที่อยู่ใน `documents/` และ `design/parts/` ไม่ได้ดาวน์โหลดเพิ่ม
  - จากนั้น reviewer อิสระอ่านทั้งแปดหัวข้อ ([`review/summary.th.md`](review/summary.th.md))
  - บรรทัดใน datasheet ที่เป็นฐานของข้อแก้หลัก ๆ ของ reviewer เปิดดูซ้ำอีกรอบแล้ว ตรงตามที่อ้าง

## สรุป (หลัง review)

- **ต้องตัดสินก่อนส่งผลิต มีข้อเดียว:** ราง VDD_SW ที่ออกแบบให้สั่งปิดได้ ปิดไม่ได้จริง ต้องเลือกระหว่างแยกบัส I2C ออกจากชิ้นส่วนบนราง หรือให้ GO firmware ไม่ปิดรางนี้เลย (§1, review R-01)
- **ต้องตัดสิน ฝั่ง hardware (§2):** ไฟสำรองของ GNSS ต่ำกว่าไฟหลัก (review R-02); เรื่อง protection หนึ่งเรื่องที่เก็บไว้ในรายงานภายใน (review R-03); บอร์ดร้อนตอนชาร์จ (review R-04); Vf bin ของ LED สีเขียวกับน้ำเงิน (เรื่องหน้าตา); rise time ของ I2C เทียบกับ 300 ns ที่ gauge และ touch IC ระบุ (ทดสอบบนโต๊ะก่อน)
- **ตั้งใน GO firmware หรือ data flash ของ gauge (§3):** ช่วงอุณหภูมิของ charger, เกณฑ์แรงดันเกินและต่ำของ gauge, OTG minimum, ลิมิตกระแสขาเข้าของ charger, register ตอนเริ่มของ accelerometer, drive strength ของ GPIO, ขาของ expander, การป้อน watchdog, pull ตอน sleep
- **วัดบนบอร์ดชุดแรก (§4):** สิบรายการ เริ่มจากการทดสอบตอนปิดราง
- **ไม่มีปัญหา:** ราง 3.3 V (จุดตั้งแรงดัน, ไฟตกตอนโหลดกระชาก, ความนิ่งของ loop), จังหวะ boot และคริสตัล 32.768 kHz, สัญญาณ SPI และ USB เมื่อตั้ง drive strength แล้ว และระดับ logic ระหว่าง IC
- **นับหลัง review:** จาก FAIL 67 แถว หลุดออก 19 แถว ได้แก่ถอนเพราะใช้ลิมิตผิด 8 แถว, ให้เป็น GAP จนกว่าจะวัดเพราะใช้โมเดลที่สมมติ 7 แถว และเป็นการต่อ jumper ที่ไม่ได้ใช้ 4 แถว ส่วน 48 แถวที่เหลือมาจาก R-01 (10 แถว), เรื่อง hardware ห้าเรื่องใน §2 (11 แถว), ค่าที่ต้องตั้งใน §3 (14 แถว) และ note อีก 13 แถว ซึ่งยอมรับได้แล้ว รู้อยู่แล้ว เหมือน v2 ที่ผลิตอยู่ รอวัดบนบอร์ด หรือเป็นชิ้นส่วนที่ไม่ได้ประกอบ GAP รวม 37 แถว

**คำที่ใช้ในไฟล์ชุดนี้**
- **แถว (assertion):** ข้อตรวจหนึ่งข้อ ลิมิตมาจาก datasheet มาตรฐาน หรือ requirement PASS = อยู่ในลิมิต; FAIL = เกินลิมิต; GAP = ตัดสินไม่ได้ (ไม่มี datasheet หรือใช้โมเดลที่สมมติ); PENDING = ยังไม่ได้รัน
- **ผล:** ได้จาก simulation หรือการคำนวณจากแบบ ไม่ใช่ค่าที่วัดจากบอร์ด คำว่า "วัด" ใช้กับค่าจาก bench เท่านั้น
- **ระดับของ finding:** stop = ทำตาม requirement ไม่ได้ ต้องตัดสินก่อนส่งผลิต; fix = ตกที่ corner หรือในบางเงื่อนไข แก้ก่อนส่งผลิตหรือตรวจบน bench; note = อยู่ในลิมิตแต่ margin น้อย หรือยอมรับแล้ว
- **corner:** กรณีที่ tolerance ทุกตัวเอียงไปทางแย่พร้อมกัน
- **จุดตัด (UVP ของ hardware):** แรงดันเซลล์ต่ำสุดก่อนที่ gauge-protector U3 ตัดทางไฟของแบตด้วย hardware ราว 2.44 V (2.34 V ถ้าตั้ง Prot OV Config เป็น 0x00) ก่อนถึงจุดนี้ เกณฑ์ UV ของ gauge เอง (default 2.80 V) และ ship mode ของ GO firmware (ต่ำกว่า 2.9 V) ทำงานก่อน
- **รหัส:** R-V3-nn และ R-LP-nn คือแถวใน `design/requirements.md`; R-01 ถึง R-13 (finding), C-01 ถึง C-14 (ข้อที่ขัดกัน) และ REV-nn (ข้อตรวจ) เป็นของ reviewer ใน `review/summary.th.md`; PDN-07, LSW-11 และรหัสแบบเดียวกันคือแถวในตารางของแต่ละหัวข้อ; F1, N1 คือ finding ของหัวข้อ ถ้า F1 และ F2 หมายถึงชิ้นส่วน จะเขียนว่า "ฟิวส์ F1 (ขาเข้า USB)" และ "ฟิวส์ F2 (แบต)"

## หัวข้อ

| โฟลเดอร์ | ครอบคลุมอะไร | PASS | FAIL | GAP | finding ของหัวข้อ (stop / fix / note) | หลัง review: FAIL / GAP |
|---|---|---|---|---|---|---|
| [`pdn-3v3/`](pdn-3v3/summary.th.md) | +3.3V จาก U8 (TPS63802): จุดตั้งแรงดัน, Wi-Fi TX + S12 + buzzer ตอนเซลล์ต่ำสุด, impedance ที่ U4, U9 2.8 V, ทางเดินไฟ DC และความร้อนของทองแดง | 23 | 1 | 2 | 0 / 1 / 5 | 0 / 2 |
| [`load-switch/`](load-switch/summary.th.md) | U25 (TPS27081A) และ VDD_SW: เวลาขึ้น, inrush, jumper JP1–JP8, รางทำอะไรตอนสั่งปิด | 22 | 16 | 5 | 0 / 5 / 8 | 9 / 6 |
| [`usb-input/`](usb-input/summary.th.md) | USB-C ถึง charger U5 (BQ25628): hot-plug, ESD, CC, ลิมิตกระแสขาเข้า, เกณฑ์ TS, ฟิวส์ F1, switch node, PMID → Q1 → SPS30 | 21 | 15 | 3 | 0 / 4 / 10 | 11 / 6 |
| [`battery/`](battery/summary.th.md) | ฝั่งเซลล์: ใส่และใส่ซ้ำ, ใส่กลับขั้ว, Q6, เกณฑ์ของ gauge-protector U3 (BQ27742), U19, ระบบตอนเซลล์ต่ำ | 33 | 10 | 1 | 0 / 4 / 7 | 10 / 1 |
| [`si-fast/`](si-fast/summary.th.md) | SPI ไปจอและไปโมดูลหน่วยความจำ, USB D±, crosstalk, return path | 35 | 9 | 0 | 0 / 2 / 7 | 7 / 0 |
| [`buses-levels/`](buses-levels/summary.th.md) | rise time และระดับแรงดันของ I2C (VDD_SW เปิดและปิด), UART0, สาย interrupt, ระดับสัญญาณระหว่าง IC, ทางไฟตอน sleep | 58 | 8 | 8 | 0 / 4 / 8 | 6 / 10 |
| [`boot-clocks/`](boot-clocks/summary.th.md) | จังหวะ EN, strapping pin, IO15, คริสตัล 32.768 kHz, watchdog TPL5010, reset ของ U17, ลำดับไฟตอนเปิดเครื่อง | 27 | 0 | 3 | 0 / 0 / 7 | 0 / 3 |
| [`analog-discretes/`](analog-discretes/summary.th.md) | วงขับ buzzer, headroom ของ LED, FET ตัวเล็ก, อุณหภูมิ junction และบอร์ด, วงอ่าน CO (ไม่ได้ประกอบ) | 31 | 8 | 8 | 0 / 5 / 6 | 5 / 9 |
| **รวม** | | **250** | **67** | **30** | **0 / 25 / 58** | **48 / 37** |
| [`review/`](review/summary.th.md) | review ข้ามหัวข้อ: แหล่งอ้างอิง, ข้อที่ขัดกัน, ข้อที่ขาด และ assertion ของ reviewer เอง 22 ข้อ (`review.json`) | 14 | 2 | 6 | 1 / 6 / 6 (R-01 ถึง R-13) | — |

ในโฟลเดอร์นี้ยังมี [`auto-sweep/`](auto-sweep/summary.th.md) ด้วย คือ sweep subcircuit อัตโนมัติของ kicad-happy (50 subcircuit รันทั้งแบบมี tolerance และแบบมี parasitics) ผลแต่ละข้อจับคู่กับหัวข้อใดหัวข้อหนึ่งแล้ว หรือแสดงว่าไม่เกี่ยวกับบอร์ดนี้

**review เปลี่ยนตัวเลขของแต่ละหัวข้ออย่างไร** ไฟล์ของแต่ละหัวข้อเก็บไว้ตามที่ agent ทำไว้ คำตัดสินของ review อยู่ที่นี่และใน `review/summary.th.md`
- **FAIL 8 ข้อใช้ลิมิตผิด จึงถอนออก:** LSW-11, SIF-19, SIF-21, USB-10, LSW-23, ANA-BZ-06, ANA-LED-03, PDN-07 ข้อที่มาแทนคือ REV-02, REV-03 และ REV-05 ผ่านทั้งหมด
- **FAIL 7 ข้ออิงโมเดลที่สมมติขึ้น จึงนับเป็น GAP จนกว่าจะวัดจริง:** LSW-02, ANA-BZ-02, USB-33/34/35, BUS-73/74
- **FAIL 4 ข้อเป็นของการตั้ง jumper แบบที่ไม่ได้สร้าง:** LSW-19, 34, 36, 37

PENDING เป็น 0 ทุกหัวข้อ

## สิ่งที่ต้องทำ (หลัง review)

### 1. ต้องตัดสินก่อนส่งผลิต: รางที่สั่งปิดได้ ปิดไม่ได้จริง (review R-01)

ราง VDD_SW ที่ U25 เป็นตัวเปิดปิด จ่ายไฟให้ SGP41 (U10), SHT4x (U12), SPL07 (U13), S12 (U16), ไฟเลี้ยงของ GNSS (U18) และ CN3 ผ่าน JP1–JP6 พอ U25 ปิด pull-up ของ I2C (R26/R30 ต่อกับ +3.3V) และ U0TXD ผ่าน R74 ก็ป้อนไฟเข้าชิ้นส่วนเหล่านี้ทางขาสัญญาณ
- **รางลอย** อยู่ที่ 1.45–2.72 V
- **บัสตกต่ำกว่าเกณฑ์** ตอนว่าง บัสอยู่ที่ 2.0–2.6 V ลงไปต่ำกว่า VIH ของ U4 (2.48 V) ผลคือ LP core คุยกับ U17 เพื่อสั่งเปิดรางกลับไม่ได้ ทั้งที่นี่คือเหตุผลของ R-V3-52 (ย้าย EN_SW ไปที่ U17 P6) ส่วน HP core ยังกู้คืนได้ผ่าน EXP_RST
- **ขาเกินลิมิต:** ขาของ SHT4x สูงกว่า VDD ของมัน 0.46–0.64 V ทั้งที่ยอมได้แค่ 0.3 V
- **S12 อาจไม่ได้ power-on reset** และ GNSS ติด ๆ ดับ ๆ
- **กระแสตอน sleep สูงขึ้น:** 0.39 mA ตอนปิดราง (ราว 9 mAh ต่อวัน) เทียบกับ 68 µA (ราว 1.6 mAh ต่อวัน) ที่ชิ้นส่วนกินถ้าเปิดรางทิ้งไว้เฉย ๆ

ที่โหลดเท่ากัน bench ของสองหัวข้อได้ค่าตรงกันภายใน 30 mV (load-switch §4b) ช่วง 2.0–2.6 V มาจาก GNSS ที่ติดแล้วดับวนอยู่บนรางที่ถูกป้อนไฟย้อน ถ้า GO firmware ไม่ปิด VDD_SW เลย บอร์ดก็ทำงานได้ปกติ

**ทางเลือก:**
1. แยกบัสออกจากชิ้นส่วนบนราง VDD_SW (TMUX121 ตัวที่สอง ใช้ EN จาก EN_SW) เพิ่มทางคายประจุบน VDD_SW และดึง U0TXD ลงหรือตั้งเป็น input ก่อนปิดราง
2. กำหนดว่า GO firmware ไม่ปิด VDD_SW เลย แล้วตัดเหตุผลเรื่อง LP core ออก สิ่งที่เสียคือ 68 µA ตอน sleep (ราว 0.6 Ah ต่อปี จากเซลล์ 2600 mAh) และ firmware ปิดเปิดไฟ sensor บนรางเพื่อกู้คืนตัวที่ค้างไม่ได้อีก

### 2. finding ฝั่ง hardware (`fix`)

| ที่มา | ปัญหา | ที่เสนอให้ทำ |
|---|---|---|
| review R-02, load-switch F5 | ไฟสำรองของ GNSS VDD_BAK (U9, 2.8 V) ต่ำกว่าไฟหลัก (3.21–3.46 V) TAU1113 PDF หน้า 22 ให้ไฟสำรอง "greater than or equal to" ไฟหลัก นอกจากนี้ PRRSTX (ขา 9) ไม่ได้ต่อ ทั้งที่หน้า 22 ขอให้ดึงขานี้ค้างไว้ที่ระดับ reset นานกว่า 10 ms หลังไฟทั้งสองขึ้นครบ ผลต่อเครื่อง: datasheet ไม่ได้บอก ที่อาจเกิดคือข้อมูลสำรองหาย ทำให้หาตำแหน่งช้าทุกครั้งที่เปิดเครื่อง และ firmware สั่ง reset GNSS ไม่ได้ | ถาม Allystar ว่ากฎข้อนี้ป้องกันอะไร ถ้าบังคับจริง ทางที่ง่ายคือต่อ AVDD_BAK เข้ากับไฟหลักของ GNSS ซึ่ง datasheet เขียนไว้ว่าทำได้ (แลกกับไฟสำรองหายตอนปิดราง) ถ้าจะใช้แหล่งไฟสำรองแยก แหล่งนั้นต้องไม่ต่ำกว่าไฟหลักในทุก corner คือสูงได้ถึง 3.46 V (ค่า "≥ 3.31 V" ที่ review เสนอต่ำไปที่ corner สูง) และ route PRRSTX ไปที่ขาว่างของ U17 คือ P0 หรือ P7 (load-switch F1 ก็ต้องการขาว่างหนึ่งขาสำหรับ EN ของ S12) |
| review R-03, battery F8 | ข้อ protection เก็บไว้ในรายงานภายใน ไม่ได้อยู่ใน repository สาธารณะนี้ | ต้องตัดสิน (รายละเอียดอยู่ในรายงานภายใน) |
| review R-04, analog-discretes F4 | ชาร์จ 2 A ทำให้บอร์ดอุ่นขึ้น 14–23 K ถ้าอากาศรอบตัว 45 °C SGP41 จะเกินช่วงใช้งานสัมบูรณ์ (−20 ถึง +55 °C) ไม่ใช่แค่เกินค่าแนะนำ 50 °C ส่วน S12 ก็เกินช่วงที่รับประกันความแม่นยำ ผลต่อเครื่อง: ค่าแก๊สและ CO2 ที่อ่านระหว่างชาร์จในห้องร้อนอยู่นอกสเปก | วัดในกล่องที่ปิดฝาแล้ว จากนั้นกำหนดลิมิตอุณหภูมิแวดล้อมตอนชาร์จ หรือลดกระแสชาร์จตามอุณหภูมิ (thermal fold-back) |
| analog-discretes F1 | LED เขียว/น้ำเงินใน bin ที่ Vf สูงสุดไม่เหลือ headroom ที่ขาออกของ LP5036 ส่วน LED ค่า typical ไม่มีปัญหา (review R-08 ถอน LED-03) | กำหนด Vf bin ของสีเขียว/น้ำเงิน หรือย้าย anode ของ LED ไปรางที่ ≥ 3.7 V เป็นเรื่องหน้าตาอย่างเดียว: บางเครื่องสีจะเพี้ยน |
| buses-levels F1, review R-13 | rise time ของ I2C สูงถึง 720 ns BQ27742 และ CAP1203 ยอมได้ 300 ns ทุกความเร็ว clock (มีตารางเดียว) ส่วนมาตรฐาน I2C (UM10204) ยอมได้ 1000 ns ที่ 100 kHz ผลถ้าข้อนี้บังคับจริง: อ่านค่า gauge และ touch พลาดเป็นครั้งคราว พลาดบ่อยขึ้นตอนอุณหภูมิต่ำ ส่วน v2 ที่ผลิตอยู่ใช้ pull-up 10K กับ IC สองตัวนี้ตัวเดียวกัน | bench gate: จับ scope ที่ U3 และ CN2 แล้วอ่านค่าตลอดช่วง cold soak ถ้าอ่านพลาด ให้แยก gauge กับ charger ไปไว้บน segment ของตัวเอง |

### 3. ค่า firmware และ data flash (review R-05)

review ขอให้มีตาราง "firmware and data-flash requirements" ใน `requirements.md` หนึ่งแถวต่อหนึ่งค่า แต่ละแถวอ้าง assertion ที่ขึ้นกับค่านั้น ถ้าใช้ค่า default เครื่องจะ:
- ชาร์จได้จนถึง 60 °C
- ปล่อยให้เซลล์ขึ้นไปถึง 4.39–4.45 V ถ้าวันไหนตั้ง VREG ผิด
- กินกระแสตอน standby เพิ่ม 143 µA
- brown out ได้ตอนใกล้หมด ถ้าลดเกณฑ์ UV ลง

| ค่า | เหตุผล (assertion) |
|---|---|
| Charger `TS_TH4_TH5_TH6=000b`, `TS_ISET_WARM=00b` | ค่า reset ชาร์จเต็มกระแสได้ถึง 58–62 °C แต่เซลล์รับได้ 0–45 °C (USB-24/25) |
| Gauge Prot OV Config 0x00, OV Prot Threshold ≤ 4.25 V | ค่า default 4.45 / 4.39 V เหมาะกับเซลล์ 4.35 V (BAT-20/21) ค่าต่ำสุดที่ hardware ตั้งได้ก็ยังเกิน 4.25 V อยู่ 25–55 mV: เจ้าของแบบเป็นคนตัดสิน **0x00 ยังลดจุดตัดของ hardware จาก 2.44 V เหลือ 2.34 V ด้วย** (battery F2) ที่จุดนั้น U8 จะถูกขอกระแส 1.86 เท่าของที่จ่ายได้ (sweep ของ pdn-3v3) จึงปลอดภัยก็ต่อเมื่อตั้งเกณฑ์ UV ในแถวถัดไปไว้ |
| Gauge Shutdown V ตั้งค่าไว้; UV Prot Threshold ≥ 2.80 V (ค่า default ของมัน, technical reference ของ BQ27742 SLUUAX0C หน้า 60) | Shutdown V ค่า default 0 ปล่อยให้เซลล์ไหลลงต่ำกว่า 2.50 V (BAT-23) เกณฑ์ UV ทำให้ U8 อยู่ในช่วงที่จ่ายไหว (PDN-07, REV-03) นอกจากนี้ GO firmware สั่ง ship mode เมื่อแบตต่ำกว่า 2.9 V (`firmware-core-go` `products/go/main/go_power.h:427`) ปกติเซลล์จึงหยุดก่อนถึงทั้งสองเกณฑ์ ต้องคงไว้ทั้งคู่ เพราะสองข้อนี้ทำให้ PDN-07 เกิดไม่ได้ |
| Charger `VBAT_OTG_MIN=1` | ถ้าไม่ตั้ง ไฟ 5 V ของ SPS30 จะล่มที่เซลล์ 3.0 V (BAT-43/44) พอตั้งแล้ว SPS30 (sensor ฝุ่น PM) เปิดค้างได้จนเซลล์ลงถึง 2.3–2.5 V ที่จุดตัดของ hardware U8 จะถูกขอกระแส 100.1 % ของที่จ่ายได้แบบ typical (review รัน REV-03 ใหม่โดยเปิด SPS30 ไว้; ถ้าปิด SPS30 ได้ 94.0 % ตามตารางด้านล่าง) ต้องตั้งคู่กับเกณฑ์ UV ข้างบน |
| Charger IINDPM | เกณฑ์กระแสเกินขา VBUS ของ charger เท่ากับ 108 % ของ IINDPM (BQ25628, SLUSEG4C หน้า 11) ถ้าลด IINDPM เป็น 500 mA (usb-input F3) หรือ 2.2 A (F4) เกณฑ์ที่ตอน Q1 เปิดและตอน TX burst ต้องอยู่ต่ำกว่าก็ลดลงตาม **รัน `pmid_usb.cir` ใหม่และทำ bench test ที่ R-V3-19 กำหนดก่อนเลือก** (review R-06): ตอน Q1 เปิดและตอน Wi-Fi TX burst ระหว่างชาร์จ charger ต้องไม่ตัด เพราะตัดแต่ละครั้ง SPS30 จะ restart |
| LIS2DH12 CTRL_REG0 = 0x90 | pull-up ของ SA0 สู้กับ strap ลง ground: กิน 143 µA จนกว่าจะเขียนค่านี้ (BUS-68) |
| drive strength ของ GPIO บน ESP32: IO15 (CS ของ ePaper) และ IO26 (D/C ของ ePaper) ที่ 10 mA; IO23 (clock ของ SPI) และ IO25 (MOSI) คงไว้ที่ค่า default 20 mA; IO7 (CS ของ NAND) ไม่ต้องตั้ง | CS และ D/C ของจอ overshoot ที่ตัว panel (SIF-11 ถึง 16 ตอนนี้เป็น note) ถ้าตั้ง IO23 ที่ 10 mA ขอบ clock ช้าลงเป็น 5.64 ns เกิน 5 ns ของ NAND (SIF-25) ส่วนลิมิตของ IO7 หายไปพร้อม SIF-19/21 ที่ถูกถอน |
| I2C ที่ ≤ 90 kHz | SCL high time 3.97 µs เทียบกับ 4.0 µs ที่ 100 kHz ขึ้นกับ timing ของ master ใน C5 ซึ่งไม่มีเอกสารในมือ (BUS-73/74, GAP) |
| U17 P0 และ P7 เป็น output ค่า low | ถ้าปล่อยเป็น input ขาจะลอยและกินกระแสเพิ่มได้ถึง 80 µA (boot-clocks N-3) ถ้าขาใดได้ PRRSTX หรือ EN ของ S12 ไป (§2) ขานั้นก็ถูกขับแทน |
| U17 P2 เป็น output และ reset จอตอน boot | ขา reset ของ ePaper ลอยหลังเปิดเครื่องทุกครั้งและหลัง EXP_RST ทุกครั้ง จนกว่า firmware จะตั้ง P2 (boot-clocks N-6) |
| ป้อน DONE ให้ watchdog TPL5010 ทุก ≤ 429 s | เครื่องที่ช้าที่สุดจะ reset บอร์ดที่ 429 s (boot-clocks N-5) |
| ประกาศความแม่นของ sleep clock ของ BLE ≥ 250 ppm | คริสตัล 32.768 kHz คลาดได้ถึง −242 ppm ตอนอุณหภูมิต่ำ ถ้าประกาศค่าที่แคบกว่านี้ link ของ BLE อาจหลุด (boot-clocks N-2) |
| ไม่ใส่ pull-down บน IO27 ตอน sleep | จะดึง EXP_RST ไว้ที่ 1.02 V ตรงเกณฑ์ reset ของ U17 พอดี (load-switch N4) |
| ไม่ใส่ pull บน IO9 ตอน VDD_SW ปิด | จะมีกระแสราว 20–70 µA ไหลเข้าขา 6 ของ S12 ที่ไม่มีไฟเลี้ยง (load-switch N5, buses-levels N8) |

### 4. วัดบนบอร์ดชุดแรก (ผลที่มาจากโมเดล นับเป็น GAP จนกว่าจะวัด)

| วัดอะไร | ทำไม |
|---|---|
| VDD_SW, SDA, SCL และกระแสของ +3.3V ตอนปิดราง ทั้งตอน U0TXD เป็น high และ low; ปิดแล้วเปิดใหม่ S12 ยังตอบไหม | เรื่องที่ต้องตัดสินเรื่องปิดราง (§1, review R-01) |
| PMID, +5V, VBUS และ PMID_GD ตอน Q1 เปิด **วัดบนบอร์ด v2 ก่อน** | usb-input F1 (USB-33/34/35): สมมติโมเดลของ Q1 และ boost loop วงจรนี้เหมือน v2 ซึ่งผลิตอยู่ |
| U3 SRN–VSS ตอนใส่เซลล์ ทั้งใส่แบบ cold (บอร์ดไม่มีประจุค้าง) และใส่ซ้ำภายใน 2 s หลังถอด | battery F1 (BAT-03 ได้ 5.99 V ในโมเดลที่ไม่มี clamp โมเดลเดียวกันก็ให้ v2 ซึ่งใช้งานจริงอยู่ เกิน 5.5 V ตอนใส่แบบ cold ในการรันส่วนใหญ่) อย่าเปลี่ยน topology C5/C10 ของ TI เพราะหลักฐานจากโมเดลอย่างเดียว |
| Q4 VCE ตอน buzzer ดังที่ 3.21 V หรือหา datasheet ของ SS8050-G | analog-discretes F2 (สมมติ hFE) เปลี่ยน R23 1K → 330R ต้นทุนแทบไม่มี ไม่ว่าผลจะออกมาทางไหน |
| rise time ของ VDD_SW | load-switch N1: โมเดลของ U25 ใช้นอกช่วงที่ fit ไว้ (R-09) |
| CS/D-C ของจอที่ FPC1 ทุกค่า drive | si-fast F1 |
| f32k เทียบกับคริสตัล 48 MHz (rtc_clk_cal) | ไม่รู้ load capacitance ของคริสตัลที่อยู่ในโมดูล (BOOT-30) |
| อุณหภูมิบอร์ดในกล่องที่ปิดฝาระหว่างชาร์จ 2 A | บอร์ดร้อนตอนชาร์จ (§2, review R-04) และดูด้วยว่าฟิวส์ F1 กับ F2 ยังต่ำกว่า hold current ตอนร้อนไหม (REV-16) |
| ไฟเลี้ยง CAP1203 ที่ CN2 ตอน TX ดึงไฟตก | touch IC ต้องการ VDD ≥ 3.0 V คาดว่าจะได้ราว 3.11 V (review R-12) |
| S11 ของเสา GNSS | ใน 3.1 ย้ายระนาบไฟถอยห่างจากเสา (R-V3-62) |

### ข้อที่ review ถอนหรือลดระดับ

| finding ของหัวข้อ | ตอนนี้ | เหตุผล (เปิดหน้า datasheet ยืนยันแล้ว) |
|---|---|---|
| pdn-3v3 F1 (PDN-07) | note | corner ที่ใช้เปิด SPS30 ไว้ต่ำกว่าจุดออกจาก OTG และวัด UVP ผิดจุด หลังแก้ได้ 0.940 (REV-03) ถ้าใช้ UV ค่า default 2.80 V และ ship mode 2.9 V ของ GO firmware corner นี้เกิดไม่ได้ |
| si-fast F2 (SIF-19/21) | ถอน | W25N หน้า 60: VIOT −2.0 ถึง VCC+2.0 V ได้นาน < 20 ns ส่วน overshoot กินเวลา 0.39 ns |
| si-fast F1 | note | โมเดลไม่รวม series resistance ของ panel และตั้ง drive 10 mA ได้โดยไม่เสียอะไรอยู่แล้ว |
| load-switch LSW-11 | ถอน | TPS27081A หน้า 5 มีแถว 85 mΩ ที่ VGS −2.5 V (REV-02 ผ่าน) |
| load-switch LSW-23 | ถอน | S12 VBB + 0.3 V เป็น recommended condition ลิมิตสัมบูรณ์คือ ±15 mA |
| usb-input USB-10 | ถอน | เอาแรงดัน clamp ของ TVS ไปเทียบกับ rating ของไฟเลี้ยง ข้อที่ตรวจจริงคือ USB-11 (กระแสที่หลุดผ่าน) และผ่าน |
| usb-input F4 | note | ฟิวส์ F1 ถึง hold current เฉพาะตอน peak แบบต่อเนื่องอยู่ที่ 77–86 % ของค่านั้น |
| analog-discretes ANA-BZ-06 | ถอน | 120 mA ของ HYG-8503A คือกระแสสูงสุดที่แรงดัน rated ไม่ใช่ peak ค่าเฉลี่ยอยู่ที่ 92–122 mA ส่วน peak 0.25 A อยู่ใน transient ของ pdn-3v3 และผ่านที่นั่น |
| analog-discretes ANA-LED-03 | ถอน | VSAT 0.35 V กำหนดไว้ที่ 20 mA พอเหลือ 7.35 mA จุดหักก็ต่ำลง LED-02 (bin Vf สูงสุด) ยัง fail อยู่ |
| buses-levels F4 | note | ขึ้นกับ timing ของ master ใน C5 |

## datasheet และเอกสารที่งานนี้ต้องใช้แต่ `documents/` ไม่มี

เอกสารพวกนี้ทำให้ยังมีแถว GAP:
- **discrete:** SS8050-G, PMEG3005EL, ZVN4106F, SI1308EDL, SiA445EDJ
- **ฟิวส์:** BSMD1206L (ค่า hold เหนือ 60 °C, trip curve)
- **ตัวเหนี่ยวนำและตัวต้านทาน:** XGL4020-471 (Isat ของ L2), L1, L3, R32, R8 (C2988648, TCR)
- **sensor และ analog:** SPL07-003, LMP91002 (SNIS163B)
- **ESP32-C5 TRM:** drive strength, timing ของ I2C master
- **มาตรฐาน:** USB 2.0 และ Type-C, UM10204, IEC 61000-4-2 (อ้างตามเลขข้อ review เจอข้อความอ้าง USB 2.0 หนึ่งข้อที่ผิดแน่ ๆ คือ C-13)

คำถามถึงผู้ผลิต:
- **Allystar (TAU1113):** กฎ AVDD_BAK ≥ VDD ป้องกันอะไร, PRRSTX จำเป็นไหม, rating ของกระแสที่ไหลเข้าขา
- **Senseair (S12):** ระดับและขั้วของ EEPA, ค่า pull-up ของ COMSEL
- **TI:** RC filter ของ ILIM ที่กระแสเกิน 2 A กับขด 1 µH

## simulation รุ่นก่อนย้ายไปไหน

รุ่นก่อนรันบนบอร์ดเก่า และอยู่นอก repository ใต้ `Reports/`

| เดิม | ตอนนี้ |
|---|---|
| `GO-v3-layout-2026-11-04/power-path-2026-11-06/droop_3v3.py`, `droop.py` | `pdn-3v3/` (`pdn_tx.cir`; สคริปต์เดิมรันซ้ำใน `droop_3v3_2026-11-06.*`) |
| `GO-v3-new-layout-2026-11-21/power-path-2026-11-24/` (pp_*), ส่วนไฟของ `electrical-2026-11-25/` | `pdn-3v3/` (`pp_*.py`, `run.sh`) |
| `parts_budget.py` (2026-11-24, 2026-11-25) | `analog-discretes/parts_budget.py`, `pdn-3v3/parts_budget.py` |
| `GO-v3-new-layout-2026-11-21/sw-node-2026-11-23/` | `usb-input/sw_check.py` |
| `GO-v3-layout-2026-11-04/spi-sim-2026-11-06/`, `xtalk.py`, `refplane.py`, `signals_all.py`, `check-2026-11-26-*/ref_plane2.py`, `sig_calc.py` (SPI, USB) | `si-fast/` |
| `retsim.py`, `retsim2.py`, `heat.py` | ไม่ได้ย้ายมา: SCLK ไม่ได้ข้ามรอยแยก BAT- ที่สคริปต์พวกนี้จำลองแล้ว |
| `power-path-2026-11-06/sim_rf.py` | ไม่ได้ย้ายมา: ต้องมีโมเดล common-mode ของสาย flex |
| `electrical-2026-11-25/sig_calc.py` (I2C) | `buses-levels/` |
| `GO-v3-layout-2026-11-04/eco-2026-11-10/sim/afe_sim.py` | `analog-discretes/afe_sim.py` |
| bench ใน `design/airgradient-go-memory/assertions/` | `si-fast/` รันแบบอ่านอย่างเดียวบนสำเนา: 24 PASS, 1 WARN, 4 GAP พอใช้ตัวเลขของ 3.1 แล้ว MEM-14 ถึง MEM-20 ผ่าน |

## รันใหม่

`summary.md` ของแต่ละหัวข้อมีคำสั่งของตัวเองอยู่ท้ายไฟล์ ถ้าจะรันทุกหัวข้อในทีเดียว ให้รันจาก root ของ repository:

```
S=~/.claude/skills/ee-review/scripts
for a in pdn-3v3 load-switch usb-input battery si-fast buses-levels boot-clocks analog-discretes review; do
  (cd design/airgradient-go-main/simulation/$a && python3 $S/assert_check.py $a.json --blocks ../../blocks --timeout 600)
done
```

คำสั่งนี้ตรวจค่าที่บันทึกไว้และรัน bench ทั้งหมด

ถ้าบอร์ดเปลี่ยนแล้วต้องคิดค่าที่ได้จากทองแดงใหม่ ให้ทำตามขั้นของแต่ละหัวข้อก่อน:
1. export netlist
2. copy project
3. dump บอร์ด
4. รันสคริปต์ของหัวข้อนั้น

ทำงานบนสำเนาของ `PCB/airgradient-go-main/` เสมอ อย่า refill zone ในโฟลเดอร์ project
