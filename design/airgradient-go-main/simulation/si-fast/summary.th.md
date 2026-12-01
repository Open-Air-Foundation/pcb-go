# si-fast: สัญญาณเร็วและ return path ของบอร์ดหลัก GO 3.1

ฉบับภาษาอังกฤษอยู่ที่ [`summary.md`](summary.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ

บอร์ดหลัก AirGradient GO 3.1, branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของบอร์ด `8c3e6696`, หกชั้น JLC06081H-2116 หัวข้อนี้ครอบคลุม SPI (SCLK, MOSI, MISO, chip select ทั้งสองเส้น, D/C ของ ePaper) ไปที่ FPC1 และไปที่โมดูลหน่วยความจำ U26, USB D+/D-, crosstalk และ return path ผลจาก `assert_check.py`: **44 assertion, 35 PASS, 9 FAIL, 0 GAP, 0 PENDING**


## Re-run 2026-12-01 บนบอร์ด 842d8600 (load switch จ่ายแค่ GNSS)

**สถานะ:** เส้นใหม่ผ่านทั้งหมด ไม่มีอะไรต้องตัดสิน **review แก้:** SIF-57 ใช้กฎ 0.5 mm จากแหล่งที่ความมั่นใจต่ำ จึงไม่ควรนับเป็น FAIL (R-19)

sha1 บอร์ด `842d8600`, sha1 schematic หลัก `abdac7e8` แถว 44 → 57: PASS 47, FAIL 10, GAP 0 หลัง review รอบก่อน FAIL ที่ยังอยู่มี 8 แถว คือ F1 (6 แถว), F3 (1 แถว) และ SIF-57 ที่เพิ่มใหม่ ไฟล์ใหม่ `rerun1201_si.py`, `rerun1201_fill.py` และ bench `xt_*.cir` สี่ไฟล์

- **ต้องตัดสิน:** ไม่มี
- **firmware:** ไม่มีอะไรใหม่ F1 (IO15, IO26 ที่ 10 mA) กับ F6 (IO23, IO25 ที่ 20 mA) ยังต้องทำเหมือนเดิม
- **วัด (ไม่บังคับ):** C/N0 ของ GNSS ตอนส่ง NMEA ต่อเนื่องที่ 115200 baud เทียบกับตอน UART เงียบ [SIF-55] ไม่คาดว่าจะต่างกัน
- **ไม่มีปัญหา:**
  - crosstalk เข้า S12_EN 51 mV (ขอบ 793 mV) ตอน R44 ดึงไว้ และ 31 mV (ขอบ 992 mV) ตอน P7 ดึงลง
  - crosstalk เข้า TX ที่ D9 117 mV (ขอบ 1.09 V) และเข้า U0RXD 14 mV (ขอบ 0.83 V)
  - via และ track ใหม่ใต้ U18 ไม่ออกนอก GND plane และมี GND via ห่างไม่เกิน 2.71 mm
  - ทองแดงใหม่ห่าง AE1 13.9 mm
- **แถวเดิมที่ยังใช้ได้:** SIF-01 ถึง 44 ใช้ได้ทั้งหมด รัน refplane.py และ xtalk.py บนบอร์ดใหม่ได้ตัวเลขเดิมทุกตัว ทองแดง SPI และ USB ไม่เปลี่ยน MCU_TX/MCU_RX เปลี่ยนเฉพาะปลายที่ U18 ส่วนเส้นยาว 66.4 mm และ 73.2 mm เหมือนเดิม

| ID | คำถาม | ผล เทียบค่าที่ต้องได้ (แหล่ง) | สถานะ |
|---|---|---|---|
| SIF-45 | S12_EN ออกนอก GND plane | 0 mm ต้อง 0 mm (HS-20) | PASS |
| SIF-46 | via ของ S12_EN มี GND via ใกล้ ๆ | 3.82 mm ต้อง ≤ 5.08 mm (HS-21) | PASS |
| SIF-47 | crosstalk ตอน R44 ดึง EN ไว้ (U0TXD 40 mV, MOSI 8 mV, EXP_INT 3 mV) | 0.065 เท่า ต้อง ≤ 1 (PSP15871 หน้า 6) | PASS |
| SIF-48 | crosstalk ตอน P7 ดึง EN ลง | 0.031 เท่า | PASS |
| SIF-49 | ขอบสัญญาณของ U27 บน MCU_RX เข้า MCU_TX ที่ D9 | 117 mV / 1.09 V = 0.107 เท่า (Tuya Table 7 หน้า 16) | PASS |
| SIF-50 | U0TXD เข้า MCU_RX ที่ U0RXD | 0.016 เท่า (MINI-1 Table 6-3) | PASS |
| SIF-51 | via ใหม่ใต้ U18 มี GND via ใกล้ ๆ | 2.71 mm ต้อง ≤ 5.08 mm | PASS |
| SIF-52 | track ใหม่ใต้ U18 ออกนอก GND | 0 mm | PASS |
| SIF-53 | GND via ของ pad 1 ที่ย้ายไป | 1.17 mm (เดิม 1.27 mm) | PASS |
| SIF-54 | GND ใต้โมดูล | F.Cu ไม่มี GND pour ทั้งบอร์ดเดิมและบอร์ดใหม่, In1 ลดจาก 92.9 % เหลือ 91.8 % | PASS (ไม่ใช่ของใหม่) |
| SIF-55 | ขอบสัญญาณของ U27 กับย่าน GNSS | สูงกว่า kT ไม่เกิน 18 dB และมี GND plane สองชั้นกั้น | PASS |
| SIF-56 | พื้นที่ว่าง 2.0 mm รอบ AE1 | 13.9 mm (R-V3-31) | PASS |
| SIF-57 | GND via ข้าง pad GND ของ U27 และ C91 | 1.08 mm ต้อง ≤ 0.5 mm (GEN-02 แหล่งอ้างอิงความมั่นใจต่ำ) | FAIL |

| ID | แถว | หลักฐาน | ผลต่อบอร์ด | ระดับ | ทางแก้ |
|---|---|---|---|---|---|
| F10 | SIF-57 | via ห่าง 1.08 mm และ 0.91 mm | ไฟของ U27 กระเพื่อมราว 70 mV ทุกขอบสัญญาณ ไม่มีผลกับ logic ที่ 115200 baud | note | เพิ่ม GND via ข้าง pad ตอนแก้ layout ครั้งหน้า |
| F11 | SIF-49 | 95–248 mV เทียบ 1.09 V | ไม่มีผล แต่ตัวเลขนี้พึ่งค่าสมมติของ U27 | note | หา datasheet ของ SN74AUP1G34 |

เห็นระหว่างทาง (ทองแดงเดิม ยังไม่ได้ตรวจ): TAU1113 §8.3 ขอให้สาย VDD กว้างกว่า 0.5 mm แต่สาย VDD_GPS เข้าขา 8 กว้าง 0.3 mm

## สรุป (หลัง review)
- **ต้องตัดสิน:** ไม่มีอะไรที่ต้องแก้บอร์ด ทำหรือไม่ทำก็ได้ และแก้แค่ข้อความใน schematic: ให้ C31/C32 (ตัวเก็บประจุบนสาย USB ที่ไม่ได้ประกอบ) มีค่าไม่กี่ pF หรือ mark เป็น do-not-fit เพราะถ้าประกอบด้วยค่า 1 nF ตามที่เขียนใน schematic USB จะ enumerate ไม่ผ่าน (ข้อ F7)
- **ตั้งใน GO firmware หรือ data flash ของ gauge:** มีแค่ GO firmware (ESP32) ตั้ง GPIO drive strength ของ ESP32 ที่ IO15 (CS ของ ePaper) และ IO26 (D/C ของ ePaper) เป็น 10 mA (GPIO_DRIVE_CAP_1) เพื่อให้ overshoot ที่จออยู่ใน rating ของ SSD1680 โดยไม่เสียอะไร (ข้อ F1) ส่วน IO23 (SCLK ที่ ePaper กับ NAND ใช้ร่วมกัน) และ IO25 (MOSI ที่ใช้ร่วมกัน) ให้คงไว้ที่ค่า default 20 mA เพราะที่ 10 mA edge ของ clock ของ NAND จะช้าลงเป็น 5.64 ns เกิน 5 ns ของ W25N (SIF-25, ข้อ F6) ส่วน IO7 (/CS ของ NAND) ไม่ต้องตั้งอะไร (ข้อ F2 ถอนแล้ว) data flash ของ gauge: ไม่มี
- **วัดบนบอร์ดแรก:** จับ scope ที่ CS และ D/C ของ ePaper ที่ FPC1.12 และ FPC1.11 ทั้งที่ drive 10 mA และที่ค่า default 20 mA ซึ่งจะตอบเรื่อง flex ของจอและ input ของ SSD1680 ที่สมมติไว้ด้วย (ข้อ F1, §5)
- **review เปลี่ยน:** SIF-19, SIF-21 (ข้อ F2): ถอนแล้ว — W25N ยอมให้ถึง VCC + 2.0 V ได้ถ้าสั้นกว่า 20 ns และ overshoot นี้นานแค่ 0.39 ns (review R-08 คือกลุ่ม FAIL ที่ใช้ลิมิตผิด)
- **review เปลี่ยน:** SIF-11 ถึง SIF-16 (ข้อ F1): จาก fix เป็น note — โมเดลไม่ได้รวม series resistance ของ panel และการตั้ง drive 10 mA ไม่เสียอะไร (review §2)
- **ไม่มีปัญหา:** SCLK และ MOSI ที่มี series resistor 33 Ω ทั้งสองกิ่ง, timing ของจอและของ NAND, MISO, crosstalk, return path (ไม่มี net เร็วเส้นไหนหลุดจาก GND อ้างอิง), impedance, capacitance และความยาวช่วงที่ไม่ coupled ของ USB (SIF-01 ถึง 10, 17/18, 20, 22 ถึง 39, 41 ถึง 44)
- **นับหลัง review:** FAIL เหลือ 7 แถว (= 2 เรื่อง เป็น note ทั้งคู่: overshoot ที่จอของข้อ F1 ใน 6 แถว และเรื่อง skew ของ USB ที่เป็นแค่เรื่องเอกสารใน 1 แถว), GAP 0 แถว ตัวเลขรวมด้านบนเป็นของก่อน review (SIF-11 ถึง 16, SIF-40)

## 1. จำลองอะไร ด้วยโมเดลไหน และโมเดลบอกอะไรไม่ได้

- **ทองแดง** `extract.py` อ่าน dump ของบอร์ด (`dump_board.py` ใช้ zone fill ที่บันทึกไว้) แล้วไล่แต่ละ net จาก pad ถึง pad เป็นต้นไม้ที่เริ่มจาก driver track แต่ละช่วงบันทึกว่าชั้นเหนือและใต้มีทองแดงอะไร โดยเก็บตัวอย่างทุก 0.1 mm จุดที่ตกอยู่ใน antipad ของ via (0.6 mm) ใช้ plane ของจุดที่ใกล้ที่สุดบนชั้นเดียวกัน
- **ค่าคงที่ของสาย** `fd2d.py` เป็น field solver แบบ 2D finite-volume ที่รันบน stack-up ในไฟล์บอร์ด:
  - F และ B ห่างจาก In1 และ In4 0.1164 mm, er 4.16
  - In3 อยู่ระหว่าง In2 (ห่าง 0.2104 mm, er 4.4) กับ In4 (ห่าง 0.13 mm, er 4.6)
  - สมมติให้มี solder mask หนา 10 µm, er 3.8 บน F และ B
  - ตรวจสอบ: เส้น F กว้าง 0.2 mm ไม่มี mask ได้ 50.2 Ω เท่ากับสูตร Hammerstad-Jensen และพอลด grid ลงครึ่งหนึ่ง ผลขยับไป 0.3 %
  - ค่าที่ใช้: F/B 0.2 mm 48.6 Ω, 5.94 ps/mm; In3 0.2 mm 38.7 Ω (42.0 Ω ตรงที่ In2 ด้านบนไม่มีทองแดง)
- **bench** `benches.py` สร้าง LC ladder ทุกช่วง 0.5 mm via เป็น 0.4 nH / 0.25 pF ตัวต้านทาน 0402 มี 0.4 nH และ pad 0.15 pF
  - driver เป็น ramp แบบอุดมคติต่อหลัง output resistance มีสี่กรณี (ตาม GPIO drive strength ของ ESP32):
    - **f**: 16.5 Ω, 0.5 ns คือ 40 mA ซึ่งเป็น drive level เดียวที่มีใน datasheet ของโมดูล (v1.4 Table 6-3 p32)
    - **d**: 33 Ω, 1 ns คือ 20 mA ค่า default ซึ่งมีเฉพาะใน datasheet ของชิป (v1.5 p20 note 3)
    - **w**: 66 Ω, 2 ns คือ 10 mA ระดับนี้อยู่ใน TRM ซึ่งไม่มีใน documents/ จึงเป็นค่าสมมติ
    - **s**: 33 Ω, 2 ns ใช้ตรวจ timing
  - SSD1680 อยู่หลัง FPC1 และสาย flex ที่สมมติ: 100 Ω, 30 mm, input 5 pF
  - W25N ใช้โมเดลแบบเดียวกับ bench ของหน่วยความจำ: C_MOD 1 pF, CIN 6 pF ส่วน U4 ตอนเป็นฝั่งรับคือ 2 pF
  - ทุก input มี clamp diode (IS 1e-12, N 1.2, RS 5 Ω)
- **สิ่งที่โมเดลบอกไม่ได้**
  - pad ของ ESP32 เป็นเชิงเส้นและใช้ edge ที่สมมติ เพราะไม่มีโมเดล IBIS ใน documents/
  - สาย flex ของจอ, input capacitance และ clamp ของ SSD1680 เป็นค่าสมมติทั้งหมด ITO บนกระจกน่าจะหน่วง peak ลง โมเดลจึงให้ค่าแย่กว่าจริงในจุดนี้
  - สายเป็นแบบ lossless และ quasi-TEM ไม่คิดทองแดง coplanar บนชั้นเดียวกัน
  - crosstalk คิดเฉพาะช่วงที่ coupled กันของแต่ละคู่
  - การตรวจ return path ดูจากเรขาคณิตอย่างเดียว ไม่ได้คำนวณกระแสใน plane
  - ค่าประมาณการแผ่คลื่นคิดเฉพาะ loop บนบอร์ด: ไม่รวม flex และ common mode ของสาย

## 2. ผล

**คำในไฟล์นี้**
- **drive 40 / 20 / 10 / 5 mA:** GPIO drive strength ของ ESP32 ที่ GO firmware ตั้งได้ทีละขา ค่า default คือ 20 mA แต่ละระดับโมเดลเป็น output resistance กับเวลาของ edge (กรณี f, d, w, s ใน §1)
- **overshoot "+95 mV", undershoot "−95 mV":** สัญญาณขึ้นเลยราง 3.3 V (3.31 V) ไปเท่าไร หรือลงต่ำกว่า ground ไปเท่าไร ลิมิตเขียนแบบเดียวกัน: "+0.5 V" คือเลยรางได้ไม่เกิน 0.5 V
- **clamp diode:** diode ป้องกันของขา input ที่ต่อไปยังรางและลง ground ถ้า overshoot เกินลิมิต จะมีกระแสไหลผ่าน diode พวกนี้
- **VIH / VIL:** ระดับที่สูงกว่านี้ขาอ่านเป็น high และระดับที่ต่ำกว่านี้ขาอ่านเป็น low
- **margin ของ ring-back:** หลัง edge แต่ละครั้ง การแกว่งยังห่างจาก VIH/VIL อยู่เท่าไร ถ้าติดลบแปลว่าขาเห็น edge ปลอมเป็นครั้งที่สอง
- **tSCLHIGH / tSCLLOW:** เวลาที่ clock ของ SPI ที่ SSD1680 ต้องค้างอยู่ที่ high / low: ≥ 25 ns
- **tSISU / tSIHLD:** เวลาที่ข้อมูลต้องนิ่งก่อน (setup, ≥ 10 ns) และหลัง (hold, ≥ 40 ns) ที่ clock ของ SSD1680 ขึ้น
- **tCLQV:** เวลาจาก clock ถึงข้อมูลขาออกของ W25N ใช้ได้ สูงสุด 7 ns **tCLH / tCLL:** เวลา high / low ของ clock ของ W25N ≥ 4 ns
- **edge 10-90 %, slew:** เวลาขึ้นจาก 10 % ถึง 90 % ของราง และความชันของ edge เป็น V/ns
- **TD_MB:** delay ของสายบนบอร์ดหลักที่ bench ของโมดูลหน่วยความจำสมมติไว้ (0.27 ns)
- **DO:** ขาข้อมูลออกของ W25N ซึ่งบนบอร์ดนี้คือ MISO
- **VIOT:** ลิมิตของ W25N สำหรับ overshoot สั้น ๆ: −2.0 V ถึง VCC + 2.0 V เมื่อสั้นกว่า 20 ns (p60)
- **Zdiff:** impedance แบบ differential ของคู่ USB **skew:** ความยาวที่ต่างกันระหว่าง D+ กับ D− **ความยาวช่วงที่ไม่ coupled:** ช่วงที่ D+ กับ D− เดินแยกกัน
- **victim, aggressor:** ใน crosstalk คือเส้นที่ถูกรบกวน และเส้นที่สลับระดับ victim ที่มี driver ขับอยู่จะถูก driver จับไว้ ส่วน victim อ่อนมีแค่ pull-up ดึงไว้
- **GND อ้างอิง, return path:** plane ที่อยู่ติดสายเร็วและเป็นทางกลับของกระแส ถ้ามีช่องว่างใน plane loop จะใหญ่ขึ้น
- **ITO / COG:** ลายวงจรบนกระจกของ panel ซึ่งเพิ่ม series resistance ที่โมเดลไม่ได้รวมไว้
- **กฎ layout:** HS-11 (กฎภายใน: skew ของคู่ USB ≤ 0.13 mm), HS-14 (GND via ห่างจาก via ของ USB ทุกตัวไม่เกิน 5.08 mm), HS-20 (ห้าม route ข้ามรอยแยกของ plane), HS-21 (GND via ห่างจาก via ของสัญญาณไม่เกิน 5.08 mm)
- **requirement:** R-V3-09 (bridge ที่ถอดออกแล้ว ข้อความในข้อนี้ให้ค่า clock ของ SPI), R-V3-10 (series R 33 Ω บน SCLK ทุกกิ่ง), R-V3-11 (In1 เป็น GND เต็มแผ่น ไม่มีสัญญาณ), R-V3-12 (series R 33 Ω บน MOSI และ MISO)
- **ID อื่น:** SIF-nn คือแถวในไฟล์นี้, MEM-nn คือแถวในการตรวจของโมดูลหน่วยความจำเอง (`design/airgradient-go-memory/assertions/memory.json`), REV-05 คือแถวของ review ข้ามหัวข้อ (`../review/review.json`)

**ชิ้นส่วนในไฟล์นี้**
- U4: โมดูล ESP32-C5-MINI-1-N4 ขับสาย SPI และ USB ขา IO15 = CS ของ ePaper, IO26 = D/C ของ ePaper, IO7 = /CS ของ NAND, IO23 = SCLK (ไปทั้ง ePaper และ NAND), IO25 = MOSI (ไปทั้งสองตัว), IO24 = MISO เอกสาร: datasheet ของโมดูล v1.4 และ datasheet ของชิป v1.5
- U26: โมดูลหน่วยความจำของ GO ที่มี SPI NAND Winbond W25N512GV 512 Mbit (datasheet Rev C) บัดกรีติดบอร์ดหลักด้วยขาแบบ castellation
- FPC1: connector FPC 24 ขา pitch 0.5 mm ไปยัง panel ePaper (Good Display GDEY0213B74) ซึ่งใช้ controller SSD1680 (datasheet Rev 0.14)
- R63, R64: series resistor 33 Ω บน SCLK กิ่ง ePaper และกิ่ง NAND, R65, R66: แบบเดียวกันบน MOSI, R67: 33 Ω บน MISO
- R39, R40: pull-up 100K บน CS และ D/C ของ ePaper ส่วน R37 (10K, strap ของ D/C) และ R3 (100K, /CS ของ NAND) ไม่ได้ประกอบ
- USB1: connector USB-C GT-USB-7010ASV, R27, R28: series resistor 22 Ω บนสายข้อมูล USB ทั้งสองเส้น
- D7, D8: diode กัน ESD TPD1E05U06 บนสาย USB (SLVSBO7O), C31, C32: ตัวเก็บประจุบนสาย USB ที่ไม่ได้ประกอบ (ใน schematic เขียนไว้ 1nF/50V)
- EXP_INT: สาย interrupt ของ I/O expander U17 ที่ R61 100K ดึงไว้ที่ high

ผล = จาก simulation หรือการคำนวณ ไม่ใช่ค่าที่วัดจากบอร์ด

| ID | ข้อที่ตรวจ | ผล (sim/คำนวณ) | ลิมิต | ที่มา | สถานะ |
|---|---|---|---|---|---|
| SIF-01/02 | SCLK ของ ePaper ที่ SSD1680, 40 mA: peak เหนือราง / ค่าต่ำสุดใต้ ground | +95 / −95 mV | ±0.5 V | SSD1680 Rev0.14 T10-1 p40 | PASS |
| SIF-03/04 | MOSI ของ ePaper, 40 mA: peak เหนือราง / ค่าต่ำสุดใต้ ground | +125 / −125 mV | ±0.5 V | เหมือนข้างบน | PASS |
| SIF-05/06 | SCLK ของ NAND ที่ W25N, 40 mA: เหนือราง / ใต้ ground | +0.8 / −0.8 mV | +0.4 / −0.6 V | W25N RevC p60 | PASS |
| SIF-07/08 | MOSI ของ NAND ที่ W25N, 40 mA: เหนือราง / ใต้ ground | +1.5 / −1.4 mV | +0.4 / −0.6 V | เหมือนข้างบน | PASS |
| SIF-09 | margin ของ ring-back บน SCLK ที่ SSD1680 | 251 mV | ≥ 0 | SSD1680 T11-1 p40 | PASS |
| SIF-10 | margin ของ ring-back บน SCLK ที่ W25N | 124 mV | ≥ 0 | W25N p62 | PASS |
| SIF-11 | CS ของ ePaper (U4 IO15) overshoot เลยราง 3.3 V ไปเท่าไรที่ controller ของจอ (SSD1680) เมื่อใช้ drive ค่า default 20 mA | **+721 mV** เหนือราง | เหนือรางไม่เกิน +0.5 V เกินจากนี้วงป้องกันขา input ของ SSD1680 ทำงานเกิน rating | controller ของจอ SSD1680 (Rev 0.14) Table 10-1 p40 | **FAIL** หลัง review เป็น note (ข้อ F1): โมเดลไม่ได้รวม series resistance ของ panel และ drive 10 mA ไม่เสียอะไร |
| SIF-12 | เหมือน SIF-11 แต่ drive 40 mA | **+917 mV** เหนือราง | เหนือรางไม่เกิน +0.5 V เหมือน SIF-11 | controller ของจอ SSD1680 (Rev 0.14) Table 10-1 p40 | **FAIL** หลัง review เป็น note (ข้อ F1) เหมือน SIF-11 |
| SIF-13 | CS ของ ePaper (U4 IO15) แกว่งลงต่ำกว่า ground เท่าไรที่ SSD1680 เมื่อใช้ 20 mA | **−721 mV** ใต้ ground | ≥ −0.5 V เกินจากนี้วงป้องกันขา input ของ SSD1680 ทำงานเกิน rating | controller ของจอ SSD1680 (Rev 0.14) Table 10-1 p40 | **FAIL** หลัง review เป็น note (ข้อ F1) เหมือน SIF-11 |
| SIF-14 | D/C ของ ePaper (U4 IO26) overshoot เลยราง 3.3 V ไปเท่าไรที่ SSD1680 เมื่อใช้ drive ค่า default 20 mA | **+719 mV** เหนือราง | เหนือรางไม่เกิน +0.5 V เหมือน SIF-11 | controller ของจอ SSD1680 (Rev 0.14) Table 10-1 p40 | **FAIL** หลัง review เป็น note (ข้อ F1) เหมือน SIF-11 |
| SIF-15 | เหมือน SIF-14 แต่ drive 40 mA | **+916 mV** เหนือราง | เหนือรางไม่เกิน +0.5 V เหมือน SIF-11 | controller ของจอ SSD1680 (Rev 0.14) Table 10-1 p40 | **FAIL** หลัง review เป็น note (ข้อ F1) เหมือน SIF-11 |
| SIF-16 | D/C ของ ePaper (U4 IO26) แกว่งลงต่ำกว่า ground เท่าไรที่ SSD1680 เมื่อใช้ 20 mA | **−719 mV** ใต้ ground | ≥ −0.5 V เหมือน SIF-13 | controller ของจอ SSD1680 (Rev 0.14) Table 10-1 p40 | **FAIL** หลัง review เป็น note (ข้อ F1) เหมือน SIF-11 |
| SIF-17/18 | peak เหนือรางของ CS / D/C ที่ 10 mA | +1.6 / +2.1 mV | ≤ +0.5 V | เหมือนข้างบน | PASS |
| SIF-19 | /CS ของ NAND (U4 IO7) overshoot เลยราง 3.3 V ไปเท่าไรที่ W25N ถ้าตั้ง IO7 เป็น drive 40 mA | **+677 mV** เหนือราง นาน 0.39 ns ต่อ edge (review REV-05b) | เหนือรางไม่เกิน +0.4 V ถ้าเป็นระดับค้าง ถ้าสั้นกว่า 20 ns W25N ยอมให้ถึง VCC + 2.0 V | NAND W25N512GV (Rev C) p60 | **FAIL, review ถอนแล้ว (R-08):** W25N ยอมให้ −2.0 V ถึง VCC + 2.0 V เมื่อสั้นกว่า 20 ns และอันนี้นานแค่ 0.39 ns |
| SIF-20 | peak เหนือรางของ CS ของ NAND, 20 mA | +0.9 mV | ≤ +0.4 V | เหมือนข้างบน | PASS |
| SIF-21 | /CS ของ NAND (U4 IO7) แกว่งลงต่ำกว่า ground เท่าไรที่ W25N เมื่อใช้ drive 40 mA | **−676 mV** ใต้ ground นาน 0.19 ns ต่อ edge (review REV-05c) | ≥ −0.6 V ถ้าเป็นระดับค้าง ถ้าสั้นกว่า 20 ns W25N ยอมให้ถึง −2.0 V | NAND W25N512GV (Rev C) p60 | **FAIL, review ถอนแล้ว (R-08)** เหมือน SIF-19 |
| SIF-22 | เวลา high / low ของ clock ที่ SSD1680 (tSCLHIGH/LOW) ที่ 4 MHz กรณี slow | 123.4 ns | ≥ 25 ns | SSD1680 T12-1 (เลขหน้าที่พิมพ์ p42) | PASS |
| SIF-23 | เวลา setup ของข้อมูลก่อน clock ของ SSD1680 ขึ้น (tSISU) | 123.1 ns | ≥ 10 ns | เหมือนข้างบน | PASS |
| SIF-24 | เวลา hold ของข้อมูลหลัง clock ของ SSD1680 ขึ้น (tSIHLD) | 123.6 ns | ≥ 40 ns | เหมือนข้างบน | PASS |
| SIF-25 | edge 10-90 % ของ CLK ของ W25N กรณี slow | 3.50 ns | ≤ 5 ns | W25N p63 | PASS |
| SIF-26 | slew ของ CLK ของ W25N | 0.76 V/ns | ≥ 0.1 V/ns | W25N p64 | PASS |
| SIF-27 | clock high time ของ W25N ที่ 10 MHz | 46.5 ns | ≥ 4 ns | W25N p64 | PASS |
| SIF-28 | ทางอ่านข้อมูลจาก NAND: clock ของ SPI สูงสุดที่ข้อมูลจาก W25N ยังถึง U4 ภายในครึ่งคาบ | 49.5 MHz | ≥ 10 MHz | R-V3-09; tCLQV p64 | PASS |
| SIF-29 | peak เหนือรางของ MISO ที่ U4 IO24 | +6 mV | ≤ +0.3 V | datasheet โมดูล T6-3 p32 | PASS |
| SIF-30 | delay จาก R64 ถึง U26.5 เทียบกับ TD_MB ของหน่วยความจำ | 48.6 ps | ≤ 270 ps | memory.json MEM-14 | PASS |
| SIF-31 | โหลดของ DO (MISO) บนบอร์ดหลัก | 5.9 pF | ≤ 30 pF | W25N p63 | PASS |
| SIF-32 | crosstalk เข้า victim ที่มี driver ขับอยู่ (D/C รบกวน CS, F.Cu, 25.8 mm) | 260 mV | ≤ 662 mV | SSD1680 T11-1 | PASS |
| SIF-33 | crosstalk เข้า victim อ่อน (SCLK รบกวน EXP_INT) | 16 mV | ≤ 828 mV | datasheet โมดูล T6-3 | PASS |
| SIF-34 | In1 ไม่มี track | 0 | 0 | R-V3-11 | PASS |
| SIF-35 | net เร็ว: ช่วงยาวที่สุดที่หลุดจาก GND อ้างอิง | 0 mm | 0 | HS-20 (TI SPRAAR7J §2.4) | PASS |
| SIF-36 | ระยะจาก via ของ net เร็วถึง GND via ที่ใกล้ที่สุด กรณีแย่สุด | 4.16 mm | ≤ 5.08 mm | HS-21 | PASS |
| SIF-37 | ระยะจาก via ของ USB ถึง GND via ที่ใกล้ที่สุด กรณีแย่สุด | 1.93 mm | ≤ 5.08 mm | HDG §1.4.8 p23; HS-14 | PASS |
| SIF-38 | Zdiff ของ USB | 91.3–94.7 Ω | 76.5–103.5 Ω | USB 2.0 ±15 % (ไม่มีใน documents/) | PASS |
| SIF-39 | Zdiff ของ USB | 91.3–94.7 Ω | 81–99 Ω | Espressif HDG 2026-10-12 §1.4.8 p23 | PASS |
| SIF-40 | สายข้อมูล USB สองเส้นยาวเท่ากันไหม จาก series resistor (R27/R28) ถึง connector USB (USB1) | **ต่างกัน 0.42 mm** (44.48 mm เทียบกับ 44.06 mm) คือ 2.5 ps | ≤ 0.13 mm ส่วนค่าทั้ง net ที่ KiCad คิดและ rule ใช้ตรวจ อ่านได้ 0.076 mm | กฎภายใน HS-11 (skew ของคู่ USB), project_rules.dru | **FAIL** ยังอยู่ แต่เป็นแค่เรื่องเอกสาร: 2.5 ps เทียบกับบิต full-speed ยาว 83 ns ไม่มีผล (ข้อ F3) |
| SIF-41 | ความยาวช่วงที่ไม่ coupled ของ USB (KiCad) | 8.76 mm | ≤ 9 mm | กฎภายใน | PASS |
| SIF-42 | capacitance ต่อเส้นของ USB | 9.6 pF | ≤ 20 pF | USB 2.0 T7-7 CIN (ไม่มีใน documents/) | PASS |
| SIF-43/44 | margin ของ ring-back บน CS / D/C, 40 mA | 414 / 394 mV | ≥ 0 | SSD1680 T11-1 | PASS |

## 3. ข้อที่พบ (finding) เรียงจากร้ายแรงที่สุด (ตามระดับก่อน review)

| ID | assertion / ขา | หลักฐาน | ผลต่อบอร์ด | ความรุนแรง | วิธีแก้ |
|---|---|---|---|---|---|
| F1 | SIF-11 ถึง 16; FPC1.12 CS, FPC1.11 D/C | ที่ขาของ SSD1680: +0.72 / −0.72 V ที่ 20 mA และ +0.92 V ที่ 40 mA เทียบกับ −0.5 ถึง VDDIO+0.5 V (T10-1 หน้า 40) clamp นำกระแสราว 6 mA (drive 20 mA) ถึง 33 mA (40 mA) นานราว 1 ns ต่อ edge สายยาว 75 และ 72 mm ไม่มี series R ผล sweep: 40 mA fail กับโมเดลโหลดทุกแบบ ส่วน 20 mA ได้ +0.32 ถึง +0.78 V เมื่อ Z0 ของ flex 60–120 Ω ยาว 10–50 mm และ input 3–10 pF; โมเดล lumped แบบเก่าได้ +0.26 V; edge 2 ns ได้ +0.46 V; ที่ 10 mA ได้ +0.002 V ring-back ไม่ข้าม VIH หรือ VIL กลับมาเลย | มองไม่เห็นอะไร จอทำงานปกติ แต่ทุกครั้งที่ส่งข้อมูล วงป้องกันขา input ของ controller ก็รับเกิน rating ตลอดอายุสินค้า บางเครื่องอาจมี input leakage หรือขา CS หรือ D/C ตาย | จาก fix เป็น **note หลัง review** (review §2: ลิมิตของ SSD1680 ถูกต้อง แต่โมเดลไม่ได้รวม series resistance ของ COG/ITO บน panel) | GO firmware (ESP32): ตั้ง IO15 (CS ของ ePaper) และ IO26 (D/C ของ ePaper) เป็น drive 10 mA (GPIO_DRIVE_CAP_1) ซึ่งไม่เสียอะไร ที่ 10 mA edge มี shelf อยู่นอก VIL/VIH ราว 70 mV ถ้าเป็น 5 mA shelf จะตกเข้าไปอยู่ในช่วง threshold จึงเลือก 10 mA บอร์ดรุ่นหลังเพิ่ม 33 Ω 0402 ที่ U4 บนแต่ละเส้นได้ ตรวจบน prototype ด้วย scope ที่ FPC1.12 |
| F2 | SIF-19, 21; U26.2 NAND /CS (IO7) | 40 mA: +0.68 / −0.68 V เทียบกับ +0.4 / −0.6 V (W25N หน้า 60); 20 mA: +0.001 V; 40 mA กับ edge 1 ns: +0.33 V; review: +0.68 V นาน 0.39 ns และ −0.68 V นาน 0.19 ns อยู่ใน VIOT −2.0 ถึง VCC + 2.0 V เมื่อสั้นกว่า 20 ns (หน้า 60; REV-05, 05b, 05c ผ่าน) | ไม่มี: W25N ยอมให้ overshoot สั้นขนาดนี้ ก่อน review เขียนไว้ว่า เกิดเฉพาะถ้า GO firmware ยก IO7 ขึ้นเป็น 40 mA และขา /CS จะรับเกิน rating ทุกครั้งที่อ่านหรือเขียน NAND | จาก fix เป็น **review ถอนแล้ว (R-08)** | ไม่ต้องทำ ก่อน review เขียนไว้ว่า GO firmware คุม IO7 ไว้ที่ 20 mA หรือต่ำกว่า และเขียนไว้คู่กับกฎ sleep-hold ของ MEM-29 |
| F3 | SIF-40, skew ตามทางเดินของ USB | ทางจาก R28.2 ถึง A6 ยาว 44.48 mm และจาก R27.1 ถึง A7 ยาว 44.06 mm ต่างกัน 0.42 mm (2.5 ps) ส่วน skew ทั้ง net ที่ KiCad คิดและ rule บังคับ อ่านได้ 0.076 mm | ไม่มี: 2.5 ps เทียบกับบิต full-speed ยาว 83 ns | note (SIF-40 ยังเป็น FAIL) | แค่เขียนให้ชัดใน project_rules.dru ว่า rule นี้ตั้งใจคุมอะไร |
| F4 | SIF-41, ความยาวช่วงที่ไม่ coupled ของ USB | 8.76 mm เทียบกับ 9 mm (97 %) บนบอร์ด 3.0 เคยเป็น 9.13 mm แล้ว relayout_2026-11-27_usb_uncoupled.py ทำให้ต่ำกว่าลิมิต | ตอนนี้ไม่มี แต่เหลือที่ให้แก้ใกล้ USB1 ในภายหลังไม่มาก | note | ไม่ต้องทำ |
| F5 | SIF-36/37, return via ตอนเปลี่ยนชั้น | via ของ net เร็วที่แย่ที่สุดห่างจาก GND via 4.16 mm (SCLK ของ ePaper จาก F ไป In3 ที่ (113.01, 101.39)); via ของ USB หนึ่งในสี่ตัวมี GND via อยู่ภายใน 1 mm ตัวอื่นห่าง 1.20–1.93 mm; via ระหว่าง In3 กับ F/B อยู่ห่างจากตัวเก็บประจุ decoupling ของ +3.3V ที่ใกล้ที่สุด 2.5–29 mm ส่วน In2 อยู่เหนือ In1 0.13 mm จึงมี plane capacitance ในบริเวณนั้น | return loop ใหญ่ขึ้นเล็กน้อยทุกจุดที่เปลี่ยนชั้น: การแผ่คลื่นเพิ่มขึ้นไม่กี่ dB ไม่มีผลกับสัญญาณ | note | layout รอบหน้า วาง GND via ข้าง via ของ USB ทุกตัว และข้างจุดเปลี่ยนชั้นของ ePaper |
| F6 | SIF-25, edge ของ CLK ของ W25N | 3.50 ns ในกรณี slow เทียบกับ 5 ns (หน้า 63); ถ้า SCLK ที่ 10 mA: 5.64 ns; ที่ 5 mA: 10.0 ns | ถ้า GO firmware ลด drive ของ IO23 (SCLK) edge จะหลุดออกนอกเงื่อนไข timing ของ W25N | note | GO firmware: คง IO23 (SCLK) และ IO25 (MOSI) ไว้ที่ 20 mA ลดเฉพาะ IO15 และ IO26 |
| F7 | C31/C32 (DNP) | ค่าบน schematic คือ 1nF/50V; HDG §1.3.13 เผื่อที่ตัวเก็บประจุไว้ตรงนี้ โดยตอนแรกไม่ประกอบ | ไม่มีตราบใดที่ไม่ประกอบ ถ้าประกอบ 1 nF USB จะ enumerate ไม่ผ่าน | note | เปลี่ยนค่าเป็นไม่กี่ pF หรือ mark เป็น do-not-fit |
| F8 | BUSY ของ ePaper บน In3 | ช่วง 1.10 mm ที่ไม่มี plane In4 อยู่ใต้ bt1-plus-pad ที่ (154.74–155.79, 92.14) และ 0.35 mm ที่ (155.31–155.61, 72.45) | ไม่มี ที่ความเร็ว edge ของ BUSY | note | ไม่ต้องทำ |
| F9 | crosstalk ที่รบกวน SCLK ของ ePaper บน In3 | CS เพิ่ม 162 mV และ D/C เพิ่ม 179 mV ถ้าสลับพร้อมกันได้ 341 mV เทียบกับ 662 mV | ไม่มี: D/C นิ่งก่อน CS ลง และตอนนั้น SCLK ก็ว่างอยู่ | note | ไม่ต้องทำ |

## 4. เทียบกับผลรอบก่อน

- **รายการสีเหลืองเรื่อง CS และ D/C (electrical-2026-11-25)**
  - รายการนั้นอนุมานจากโมเดล SCLK ที่ไม่มี R ของ R-V3-10: 3.94 V บนราง 3.1 V คือเกิน +0.84 V
  - โมเดล lumped ตัวเดียวกันบนทองแดงของ 3.1 ให้ผลซ้ำได้: SCLK ที่ R63 = 0 ได้ +0.86 V ที่ 40 mA
  - พอจำลอง CS และ D/C ตรง ๆ ได้ +0.87 V (lumped, 40 mA) และ +0.92 V (flex, 40 mA) ที่ 20 mA ได้ +0.26 V (lumped) ถึง +0.72 V (flex)
- **SCLK และ MOSI ที่มี 33 Ω** ยังสะอาดอยู่: +0.10 และ +0.13 V ที่ SSD1680 ที่ 40 mA กิ่งไป NAND (8.2 และ 4.7 mm ถึง U26) ได้ +1 mV
- **ความยาวสายไม่เปลี่ยนจากบอร์ด 3.0**
  - ePaper: SCLK 70.0 mm (69.7 จาก pad ถึง pad), MOSI 107.6, CS 75.5, D/C 74.4
  - NAND: SCLK 8.8, MOSI 5.1, MISO 9.1, CS 25.4 (17.2 mm ถึง U26)
- **impedance ของสาย** IPC-2141 ที่ er 4.4 เคยได้ 45.9 Ω บน F และ 37.9 Ω บน In3 ส่วน field solve ที่ er 4.16 ได้ 48.6 Ω และ 38.7 Ω
- **USB**
  - Zdiff 88 Ω (IPC-2141) → 91.3–94.7 Ω (field solve) สูตร closed form ที่ er 4.16 ได้ 90.0 Ω
  - skew 0.1 mm → 0.076 mm (KiCad) และ 0.42 mm ตามทางเดินสาย
  - ความยาวช่วงที่ไม่ coupled 9.13 → 8.76 mm
- **return path** ไม่มี net เร็วเส้นไหนหลุดจาก GND อ้างอิงเลยแม้แต่ช่วงเดียว
  - retsim.py, retsim2.py และ heat.py จำลอง SCLK ที่ข้ามรอยแยก BAT- บน In1 ตอนนี้ไม่มีจุดข้ามนั้นแล้ว จึงไม่ได้ย้ายสคริปต์พวกนี้มา
  - ref_plane2.py, refplane.py และส่วนที่ 1 ของ signals_all.py ย้ายมารวมเป็น refplane.py พร้อมกับการวัดระยะถึงตัวเก็บประจุ decoupling จาก return_path.py
- **crosstalk** คู่ที่แย่ที่สุดรอบก่อนอยู่ที่ 63–69 mV บน F.Cu ตอนนี้เป็น 260 mV (D/C รบกวน CS, F.Cu) และ 162–179 mV ที่รบกวน SCLK (In3)
- **ค่าประมาณการแผ่คลื่น** margin ของ MOSI เคยเป็น 31.5–35.4 dB (R-V3-12) ตอนนี้ 35.5 dB ส่วน SCLK 32.1 dB sim_rf.py เป็นค่าประมาณแบบเดียวกันที่ต่อหาง flex ไว้ แต่ไม่ได้ย้ายมา เพราะไม่ได้จำลอง common mode ของ flex
- **bench ของหน่วยความจำ**
  - รันแบบอ่านอย่างเดียวบนสำเนา: 24 PASS, 1 WARN (MEM-21), 4 GAP (MEM-12, 24, 28, 30)
  - รันอีกรอบด้วยตัวเลขของ 3.1 (TD_MB 0.0486 ns, TD_EPD 0.444 ns, Z0 48.6 Ω, ไม่มี 22R ที่ TF1, C_EXT 5.9 pF): MEM-14 ถึง MEM-20 ผ่านทั้งหมด
  - ความสอดคล้องกับโมเดลนี้: MEM-17 3.41 ns เทียบกับ SIF-25 3.50 ns; MEM-16 0.78 เทียบกับ 0.76 V/ns; MEM-18 66.7 MHz เทียบกับ 49.5 MHz (SIF-28 ใช้ driver ของ DO ที่สมมติ)
  - ข้อความเรื่อง TF1 ใน MEM-28 ล้าสมัยแล้ว: บน 3.1 IO7, IO25, IO23 และ IO24 ต่อถึง U26 โดยตรง

## 5. เรื่องที่ยังไม่ได้ข้อสรุป และอะไรจะทำให้สรุปได้

- **drive ของ ESP32** ระดับ 10 และ 5 mA และความเร็ว edge เป็นข้อมูลใน TRM หรือโมเดล IBIS ซึ่งไม่มีใน documents/ ทั้งคู่ จับ scope ที่ FPC1.11 และ FPC1.12 ทุกค่า drive ก็จะรู้
- **ฝั่งจอ** ไม่รู้ความยาวและ impedance ของ flex และไม่รู้ input ของ SSD1680 drawing ของ FPC ของ panel หรือการวัดด้วย scope แบบเดียวกัน จะตอบได้
- **clock ของ SPI ใน GO firmware** 4 MHz (ePaper) และ 10 MHz (NAND) มาจากข้อความใน R-V3-09 เพราะ firmware ไม่ได้อยู่ใน repository นี้ จาก edge ที่ได้จาก simulation:
  - SSD1680 รับได้ราว 12 MHz ใน mode 0 โดยมี tSIHLD 40 ns เป็นตัวกำหนด: 1/(2 × 41.4 ns)
  - ถ้าดูแค่ tSCLHIGH จะได้ 18.8 MHz ส่วน tSISU ได้ 42 MHz
  - ทางอ่านของ W25N รับได้ 49.5 MHz ก่อนคิด input delay ของ U4
- **output ของ W25N** output resistance และ edge เป็นค่าสมมติ: 25 หรือ 50 Ω, 1 หรือ 2 ns
- **spec USB 2.0** ไม่มีใน documents/ SIF-38 และ SIF-42 อ้างจาก spec นี้ ส่วน SIF-39 ใช้ guideline ของ Espressif ซึ่งมีใน documents/

## 6. วิธีรันใหม่

รันจาก root ของ repository ด้วย KiCad 10 (`KPY` คือ Python ของ KiCad):

```sh
mkdir -p /tmp/si && cp PCB/airgradient-go-main/airgradient-go-main.kicad_pcb PCB/airgradient-go-main/airgradient-go-main.kicad_pro /tmp/si/
cp design/airgradient-go-main/layout/project_rules.dru /tmp/si/airgradient-go-main.kicad_dru
$KPY design/airgradient-go-main/simulation/si-fast/dump_board.py /tmp/si/airgradient-go-main.kicad_pcb /tmp/si/board.json
cd design/airgradient-go-main/simulation/si-fast
python3 extract.py /tmp/si/board.json paths.json > extract.txt
python3 benches.py paths.json .
python3 xtalk.py /tmp/si/board.json .
python3 refplane.py /tmp/si/board.json .
python3 usb.py /tmp/si/board.json paths.json .
sh drc_probe.sh /tmp/si /tmp/si/probe /tmp/si/drc_probe_full.json
python3 fill_values.py si-fast.json paths.json refplane.json usb.json /tmp/si/drc_probe_full.json
python3 ~/.claude/skills/ee-review/scripts/assert_check.py si-fast.json --blocks ../../blocks --timeout 600
python3 sweep.py paths.json si-fast.json .
python3 emi.py paths.json si-fast.json .
```

ต้องมี numpy, scipy, matplotlib และ ngspice 47 bench ของหน่วยความจำรันบนสำเนาของ `design/airgradient-go-memory/{assertions,blocks}` เพราะ assert_check.py เขียนทับไฟล์ `.values.inc` ที่อยู่ข้างไฟล์ assertion

*เขียนโดย agent `si-fast` แล้ว orchestrator บันทึกลงไฟล์นี้ เพราะในระบบนี้ subagent เขียนไฟล์ `.md` ไม่ได้*

## รูป (รอบแรก บอร์ด 8c3e6696)

![ขอบสัญญาณที่ขา SSD1680 ของจอ: ทองแดง 3.1 รวม flex ที่สมมติ (30 mm, 100 Ω) และ input 5 pF](reflect.png)

*ขอบสัญญาณที่ขา SSD1680 ของจอ: ทองแดง 3.1 รวม flex ที่สมมติ (30 mm, 100 Ω) และ input 5 pF*

![GND บนชั้นอ้างอิงใต้เส้นเร็วและเส้นจอ ช่วงที่ไม่มี GND ใต้เป็นสีแดง](refplane_map.png)

*GND บนชั้นอ้างอิงใต้เส้นเร็วและเส้นจอ ช่วงที่ไม่มี GND ใต้เป็นสีแดง*

![ประมาณการแผ่คลื่นจาก loop บนบอร์ด (สูตร differential-mode ของ Ott ±10–20 dB ไม่รวม common mode ของ flex และสาย)](emi.png)

*ประมาณการแผ่คลื่นจาก loop บนบอร์ด (สูตร differential-mode ของ Ott ±10–20 dB ไม่รวม common mode ของ flex และสาย)*
