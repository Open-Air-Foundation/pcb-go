# review ข้ามหัวข้อของ simulation ทางไฟฟ้า บอร์ดหลัก GO 3.1

ฉบับภาษาอังกฤษอยู่ที่ [`summary.md`](summary.md) ถ้าสองฉบับเขียนไม่ตรงกัน ให้ถือฉบับภาษาอังกฤษ

**แบบที่ใช้:** branch `v3-fixed-parts`, commit `35a7ebf`, sha1 ของบอร์ด `8c3e6696`
**ขอบเขต:** แปดหัวข้อใต้ `design/airgradient-go-main/simulation/`
**reviewer:** agent ที่ไม่ได้ออกแบบหรือ simulate ส่วนไหนในนี้เลย

> **ไฟล์นี้คือบันทึกการทำงานของ reviewer เก็บไว้เป็นหลักฐาน** เขียนไว้สำหรับคนที่จะตรวจ simulation ซ้ำ ไม่ใช่ที่สำหรับอ่านผล ถ้าต้องการรู้ว่าต้องตัดสิน ตั้งค่า หรือวัดอะไร ให้อ่าน [`../README.th.md`](../README.th.md) และส่วนสรุปบนสุดของแต่ละหัวข้อ ข้อแก้หลัง review (2026-12-01): ค่า "ตรงกันภายใน 30 mV" ใน R-01 จริงเฉพาะที่โหลดเท่ากัน (ดูหมายเหตุใน R-01); "แหล่งไฟที่เปิดตลอด ≥ 3.31 V" ใน R-02 ต่ำไป เพราะไฟสำรองต้องไม่ต่ำกว่าไฟหลักของ GNSS ในทุก corner ซึ่งสูงได้ถึง 3.46 V; corner ของ PDN-07 ยังถูกกันไว้ด้วย ship mode ของ GO firmware ที่ต่ำกว่า 2.9 V (`firmware-core-go` `products/go/main/go_power.h:427`)

**ทำซ้ำผล** `assert_check.py` ที่รันบนสำเนาของทั้งแปดหัวข้อให้ตัวเลขตรงตามที่รายงาน: 347 assertion, 250 PASS, 67 FAIL, 30 GAP

**bench ที่รันซ้ำ** (บนสำเนา):
- `pdn_tx.cir` สี่แบบ
- `nand_cs_edge.cir` พร้อมจุดวัดเพิ่ม

**ไฟล์ที่เขียน:**
- `review.json` (22 assertion)
- `rev_pdn_tx.cir`, `rev_nand_cs.cir` (สำเนาสำหรับ review ของ bench ในหัวข้อต่าง ๆ)
- `review.values.inc` ที่ `assert_check` เขียนออกมา

ไม่ได้แตะโฟลเดอร์ของหัวข้อไหนเลย

**ใจความหลัก** จาก FAIL 67 ข้อ:
- **8 ข้ออิงลิมิตหรือเงื่อนไขที่ผิด ควรถอนออก:** LSW-11, SIF-19, SIF-21, USB-10, LSW-23, ANA-BZ-06, ANA-LED-03, PDN-07
- **7 ข้ออิงโมเดลที่สมมติขึ้นหรือใช้นอกช่วง ควรเป็น GAP จนกว่าจะมีข้อมูล:** LSW-02, ANA-BZ-02, USB-33/34/35, BUS-73/74
- **4 ข้อเป็นของการตั้ง jumper แบบที่ไม่ได้สร้าง** (case b): LSW-19, 34, 36, 37
- **ที่เหลือยังยืนตามเดิม**

มีสองปัญหาที่ไม่มีหัวข้อไหนยกขึ้นมาให้หนักเท่าที่ควร:
- **กฎไฟสำรองของ TAU1113** ไฟสำรองต้องเท่ากับหรือสูงกว่าไฟหลัก แต่ VDD_BAK อยู่ที่ 2.8 V เทียบกับไฟหลัก 3.31 V
- **รางที่สั่งปิดได้ ปิดไม่ได้จริง** สองโมเดลที่ทำแยกกันได้ผลตรงกัน ผลคือ R-V3-39 และ R-V3-52 ไม่ได้ผลตามที่ตั้งใจ

> **การตรวจของ orchestrator (2026-11-30)** บรรทัดใน datasheet ที่เป็นฐานของข้อแก้หลัก ๆ เปิดดูซ้ำด้วย `pdftotext` แล้ว ทุกบรรทัดตรงกับที่ review เขียนไว้:
> - TAU1113 PDF หน้า 22: ไฟสำรอง "greater than or equal to" ไฟหลัก; PRRSTX ต้องกดค้างไว้นานกว่า 10 ms
> - W25N512GV RevC หน้า 60: VIOT −2.0 ถึง VCC+2.0 V ได้นานไม่ถึง 20 ns
> - TPS27081A SLVSBE9E หน้า 5: แถว RQ1(on) ที่ VGS −2.5 V สูงสุด 85 mΩ
> - HYG-8503A: "Current Consumption (mA/max.) 120 at Rated Voltage"
> - SGP41 v1.0: ช่วงอุณหภูมิใช้งาน −20 ถึง +55 °C; ช่วงแนะนำ −10 ถึง 50 °C (Table 4)
> - SLUSEG4C หน้า 11: IVBUS_OCP เท่ากับ 108 % ของ IINDPM
> - R-V3-50: BSMD1206L-350 Imax 50 A
>
> ข้อเท็จจริงใน netlist ที่เป็นฐานของ finding หลักของหัวข้อต่าง ๆ ก็ยืนยันจาก `sch.net` แล้วด้วย:
> - R26/R30 4.7K จาก +3.3V ไป SDA/SCL โดยมี U10, U12, U13, U14, CN3 อยู่บนบัส
> - R74 จาก U0TXD ไป U18.3
> - C5/C10 จาก BAT+ ไป SRN/SRP
> - R16 20K ที่ gate ของ Q1 และ C20 47 µF บน +5V
> - R23 1K จาก BUZZ ไป base ของ Q4

---

## 1. finding เรียงจากรุนแรงที่สุด

| ID | หัวข้อและ assertion | หลักฐาน | ผลต่อบอร์ด | ความรุนแรง | สิ่งที่แนะนำให้ทำ |
|---|---|---|---|---|---|
| R-01 | load-switch LSW-20/21/29–33 (F1, F2, F4); buses-levels BUS-16/17/20 (F2) | **ตอนปิดราง** พอ U25 ปิด VDD_SW ก็โดนไฟย้อนเข้าจนขึ้นไปอยู่ที่ 1.70–2.00 V (sweep ได้ 1.45–2.72 V) ไฟมาจาก R26/R30 4.7K ผ่าน ESD diode ของ U10, U12, U13 และ U16 และจาก U0TXD ผ่าน R74 ลิมิต: S12 SDV 0.2 V (PSP15871 หน้า 5), TAU1113 0.3 V (Tuya PDF หน้า 23) **ระดับบัส** ตอนว่าง SDA/SCL อยู่ที่ 2.28 V (2.03–2.53 V) ต่ำกว่า VIH ของ U4 ที่ 2.48 V (MINI-1 v1.4 Table 6-3 หน้า 32) และของ U17 ที่ 2.32 V (0.7·VCCI) **ตรวจแยกอิสระ** ที่โหลดเท่ากัน bench ของ buses-levels เองได้ค่าตรงกันภายใน 30 mV (load-switch §4b) ขอบเขตแบบนิ่งของมันคือ 0.74 V ตอน GNSS ทำงาน และ 3.03 V เฉพาะกรณีที่ไม่มีอะไรเริ่มทำงานเลย ส่วนค่า 2.28 V ข้างบนมาจาก GNSS ที่ติดแล้วดับวนอยู่บนรางที่ถูกป้อนไฟย้อน **กระแส** 1.84 mA ตอนตื่น และ 0.39 mA ตอน sleep เทียบกับ 68 µA ที่ประหยัดได้ | **ชิ้นส่วนไม่ได้ดับจริง** S12 อาจข้าม POR ไป: EN ผูกกับรางของตัวเองผ่าน R44 จึงไม่มี reset ทางอื่น GNSS ติด ๆ ดับ ๆ วนไป ส่วนกระแสตอน sleep ตอนปิดรางกลับสูงกว่าตอนเปิดราง **LP core เสียบัสไป** พอปิดราง LP core ก็คุยกับ U17 เพื่อเปิดรางกลับไม่ได้ ทั้งที่การกู้กลับแบบนี้คือเหตุผลที่เขียนไว้ของ R-V3-52 มีแค่ HP core ที่กู้กลับได้ ผ่าน EXP_RST บน IO27 (pad ของ HP) โหมด offline ของ LP core (R-LP-01) กับ "ปิดราง" จึงอยู่ด้วยกันไม่ได้ ถ้า firmware ไม่ปิด VDD_SW เลย บอร์ดก็ทำงานได้ | **stop** สำหรับฟีเจอร์ของ R-V3-39/R-V3-52 (ไม่ใช่สำหรับทั้งบอร์ด) หัวข้อต่าง ๆ ให้ไว้แค่ fix | ตัดสินก่อนส่งผลิต **ทางเลือก 1:** แยกบัสออกจากชิ้นส่วนบนราง VDD_SW เช่น TMUX121 ตัวที่สอง ใช้ EN จาก EN_SW (CHANGES-v3 §6) และเพิ่มทางคายประจุบน VDD_SW **ทางเลือก 2:** กำหนดว่า firmware ไม่ปิด VDD_SW เลย แล้วตัดเหตุผลเรื่อง LP core ออก ไม่ว่าเลือกทางไหน: ดึง U0TXD ลงหรือตั้งเป็น input ก่อนปิดรางทุกครั้ง bench: วัด VDD_SW, SDA, SCL ตอนปิดราง ทั้งตอน U0TXD เป็น high และ low |
| R-02 | load-switch LSW-39 (F5); review REV-01, REV-18 | **เปิด TAU1113 PDF หน้า 22 (เลขหน้าที่พิมพ์ 20) §5.1 แล้ว:** "If the AVDD_BAK needs to be supplied separately, please make sure the voltage is greater than or equal to the main voltage." VDD_BAK = U9 2.8 V ±1.5 % (2.758–2.842 V) VDD_GPS = +3.3V ผ่าน U25 (3.21–3.46 V) margin −0.36 ถึง −0.71 V (REV-01 FAIL) R-V3-49 ไม่ได้ตรวจข้อนี้ เพราะตรวจแค่ช่วง 1.8–3.63 V และ CHANGES-v3 §6 ก็ไม่มี **นอกจากนี้ §5.2.1:** PRRSTX ต้องกดค้างไว้นานกว่า 10 ms หลังไฟทั้งสองขึ้นครบ "please connect … PRRSTX to the Host" แต่ขา 9 ของ U18 ไม่ได้ต่อ PRTRG ถูกตัดออกไปใน R-V3-53 และตอนปิด VDD_SW ก็ลงไม่ถึง 0.3 V (R-01) | **กฎไฟสำรอง** datasheet ไม่ได้บอกผลไว้ ผลที่อาจเกิด: กระแสไหลจาก VCC เข้า V_BCKP และขาออกของ U9; ข้อมูล RTC/BBR หาย hot start จึงไม่สำเร็จ **reset** firmware ไม่มีทาง reset หรือตัดไฟ receiver ให้ดับจริงแล้วเปิดใหม่ได้ | **fix** (เห็นด้วย) ข้อนี้ใหม่: ไม่มีอยู่ใน requirements | ถาม Allystar ว่ากฎข้อนี้ป้องกันอะไร ถ้าเป็นข้อบังคับจริง V_BCKP ต้องไม่ต่ำกว่า VCC เลย ทางหนึ่งคือต่อ AVDD_BAK เข้ากับไฟหลักตามที่หมายเหตุใน datasheet อนุญาต แลกกับการไม่มีไฟสำรองตอนปิดราง อีกทางคือใช้แหล่งไฟที่เปิดตลอดและ ≥ 3.31 V ควรพิจารณา route PRRSTX ไปที่ port ว่างของ U17 ด้วย (P0 ว่างตั้งแต่ R-V3-53) |
| R-03 | battery F8 | ข้อ protection เก็บไว้ในรายงานภายใน ไม่ได้อยู่ใน repository สาธารณะนี้ | — | **fix (ต้องตัดสิน)** | — |
| R-04 | analog-discretes ANA-TH-07 (F4); review REV-11 | **อุณหภูมิบอร์ด** 59.1–67.6 °C ตอนชาร์จ 2 A ในห้อง 45 °C (โมเดลแผ่นเรียบ ไม่มีกล่อง) **ลิมิต** ANA-TH-07 ตัดสินเทียบกับค่าแนะนำ 50 °C ของ SGP41 (Table 4 หน้า 6) แต่ช่วงใช้งานสัมบูรณ์ใน datasheet คือ −20 ถึง +55 °C (Table 5 หน้า 7) บอร์ดจึงเกินช่วงนี้ด้วย (REV-11 FAIL) ส่วนลิมิต 60 °C ของ S12 เป็นลิมิตด้านความแม่นยำ (PSP15871 หน้า 3 note 1) | ตอนชาร์จในที่อุ่น sensor ก๊าซทำงานนอกช่วงใช้งานสัมบูรณ์ ไม่ใช่แค่นอกช่วงความแม่นยำ | **fix (ต้องตัดสิน)**: ให้น้ำหนักต่ำไป | วัด U10, U16 และ U5 ในกล่องที่ปิดฝาระหว่างชาร์จ 2 A (CHANGES §6 มีรายการนี้อยู่แล้ว) แล้วกำหนดลิมิตอุณหภูมิแวดล้อมตอนชาร์จ หรือลดกระแสชาร์จตามอุณหภูมิ (thermal fold-back) |
| R-05 | ทุกหัวข้อ | **ค่า firmware และ data flash ตัดสินผลหลายข้อ แต่ไม่มี requirement ไหนบันทึกไว้:** <br>- **การตัดแรงดันต่ำของ gauge** UV Prot Threshold ≥ 2.80 V หน่วง 1 s (SLUUAX0C หน้า 60) ถ้าไม่ตั้ง corner ของ PDN-07 ก็เกิดขึ้นได้ <br>- **เกณฑ์ของ gauge** data flash OV/UV และ Shutdown V (BAT-20/21/23) <br>- **ค่าต่ำสุดของ OTG** VBAT_OTG_MIN (BAT-43/44) พอตั้งเป็น 1 จุดออกจาก OTG ก็ย้ายไปที่ 2.3–2.5 V ซึ่งเท่ากับหรือต่ำกว่า UVP ของ hardware และเมื่อ SPS30 กลับมาเปิด corner ของ REV-03 อ่านได้ 1.001 (รันซ้ำแล้ว) <br>- **TS ของ charger** TS_TH4_TH5_TH6 และ TS_ISET_WARM (USB-24/25) <br>- **ลิมิตขาเข้าของ charger** IINDPM: ดู R-06 <br>- **accelerometer** CTRL_REG0 = 0x90; pull-up ของ SA0 กิน 143 µA จนกว่าจะเขียนค่านี้ (BUS-68, LIS2DH12 หน้า 21 note 1) <br>- **drive strength** IO15/IO26 ที่ 10 mA, IO7/IO23/IO25 ที่ ≤ 20 mA (SIF F1, F2, F6) <br>- **expander และ I2C** U17 P0/P7 เป็น output; I2C ที่ ≤ 90 kHz (BUS F4) <br>- **watchdog** ป้อนทุก ≤ 429 s <br>- **pull ตอน sleep** ไม่มี pull-down บน IO27 และไม่มี pull บน IO9 ตอน sleep | **ถ้าใช้ค่า default เครื่องจะ:** <br>- ชาร์จได้จนถึง 60 °C <br>- ปล่อยให้เซลล์ขึ้นไปถึง 4.39–4.45 V ถ้าวันไหนตั้ง VREG ผิด <br>- กินกระแสตอน standby เพิ่ม 143 µA <br>- brown out ได้ตอนใกล้หมด ถ้าลดเกณฑ์ UV ลง | **fix** (เอกสารและ firmware) | เพิ่มตาราง "firmware and data-flash requirements" ใน `requirements.md` หนึ่งแถวต่อหนึ่งค่าข้างบน แต่ละแถวอ้าง assertion ที่ขึ้นกับค่านั้น |
| R-06 | usb-input USB-34 (F1), F3, F4; review REV-14, REV-15 | **เกณฑ์กระแสเกินขาเข้า** IVBUS_OCP เท่ากับ 108 % ของ register IINDPM และดึง PMID_GD ลง low (SLUSEG4C หน้า 11, §8.3.10.2.7 หน้า 34) USB-34 ตัดสินแค่จากระดับ 0.9 V ที่ขา ILIM ซึ่งใช้ได้เฉพาะตอนที่ IINDPM ยังอยู่ที่ค่า POR 3200 mA (REG0x06) **ข้อแก้ที่เสนอ** F3 (IINDPM 500 mA) ทำให้เกณฑ์อยู่ที่ 0.54 A ส่วน F4 (2.2 A) ทำให้อยู่ที่ 2.38 A **ข้อที่ขาด** "Wi-Fi TX bursts while charging at 2 A must not trip PMID_GD" ของ R-V3-19 ไม่อยู่ใน bench ของหัวข้อไหนเลย | ถ้า firmware ทำตาม F3 หรือ F4 ตอน Q1 เปิดเข้า C20 และ SPS30 หรือตอน TX burst ที่ลิมิตขาเข้า PMID_GD อาจตกลงได้ และทุกครั้งที่ตก SPS30 ก็ดับแล้วติดใหม่หนึ่งรอบ | **fix** (ข้อที่ขาด; bench gate) | รัน `pmid_usb.cir` ใหม่โดยตั้ง IVBUS_OCP = 1.08 × IINDPM สำหรับ IINDPM แต่ละค่าที่เสนอ และทำ bench test ของ R-V3-19 บนบอร์ด v2 (ยก R35 ออก) ก่อนเลือก F3 หรือ F4 |
| R-07 | pdn-3v3 PDN-07 (F1, ให้ระดับไว้เป็น fix) | **ทำซ้ำได้ 1.085** corner นี้ผิดสามจุด: <br>- **SPS30 เปิดอยู่ไม่ได้** corner นี้ให้ SPS30 (0.47 W) เปิดอยู่ที่เซลล์ 2.41 V แต่ OTG หยุดเมื่อต่ำกว่า VBAT_OTGZ 2.7–2.9 V (SLUSEG4C หน้า 9; REV-04: 2.488/2.7 = 0.92) แก้ข้อนี้ข้อเดียวได้ 0.986 <br>- **จุดวัดผิด** corner นี้ใช้ UVP ที่ขั้วเซลล์ โดยมี F2, Q6 และทองแดงขากลับของเซลล์อยู่ถัดไป แต่ gauge เทียบ BAT กับ VSS บน BAT− (SLUSBV9D ตาราง pin, Fig 19) ขั้วเซลล์จึงอยู่สูงกว่า 17 mV แก้ทั้งสองข้อได้ **0.940** (REV-03, `rev_pdn_tx.cir`) และ U19 รับกระแส 2.30 A <br>- **corner ที่เกิดไม่ได้** UV ค่า default ของ firmware 2.80 V หน่วง 1 s สั่ง DSG ตัดก่อน (SLUUAX0C หน้า 60) sweep ของ pdn เองได้ 0.51–0.61 ที่จุดนั้น <br>Fig 10-2 เป็นกราฟค่า typical (MODE = High; ตรวจการอ่านค่าจากกราฟแล้ว ถูกต้อง) | ไม่ brown out บนการตั้งค่า default แต่ margin บางและอิงกราฟค่า typical heater ของ SHT4x (ดู R-12) จะกิน margin กลับไปราว 0.09 | **note**: ประเมินเกินจริง ถอน FAIL | บันทึก UV Prot Threshold ≥ 2.8 V (R-05) จับ scope ที่ +3.3V ตอน TX พร้อม buzzer ที่เซลล์ 2.8 V ผ่าน 0.15 Ω |
| R-08 | ลิมิตผิด: LSW-11, SIF-19, SIF-21, USB-10, LSW-23, ANA-BZ-06, ANA-LED-03 | **LSW-11** TPS27081A หน้า 5 ให้ RQ1(on) ที่ −2.5 V สูงสุด 85 mΩ VGS 2.91–3.15 V สูงกว่าแถวนั้น (REV-02 PASS) ลิมิต 3.0 V เป็นแค่เงื่อนไขการทดสอบ <br>**SIF-19/21** W25N หน้า 60 ยังให้ VIOT −2.0 ถึง VCC + 2.0 V ได้นาน < 20 ns ด้วย overshoot อยู่ที่ +0.68 V นาน 0.39 ns และ undershoot −0.68 V นาน 0.19 ns (REV-05/05b/05c PASS) และเกิดเฉพาะตอน drive 40 mA <br>**USB-10** ข้อนี้เอาแรงดัน clamp ของ TVS (10 V typ, TPD1E05U06 หน้า 7) ไปเทียบกับ rating ของไฟเลี้ยง VDD33 ซึ่งไม่มี TVS ตัวไหนทำได้ ข้อที่มีความหมายคือ USB-11 กระแสที่หลุดผ่าน R28 และข้อนี้ผ่าน (0.85 A เทียบกับ 1.33 A) <br>**LSW-23** "VBB + 0.3 V" ของ S12 อยู่ใน §4.1 recommended conditions ส่วน absolute maximum คือกระแสขาเข้า ±15 mA (§4.4 หน้า 6) ซึ่งผ่านที่ราว 50 µA (BUS-21) <br>**ANA-BZ-06** ลิมิต 132 mA มาจาก "120 mA max current consumption" ของ HYG-8503A ซึ่งเป็นค่าที่อ่านจาก ammeter (ค่าเฉลี่ย) แต่เอาไปเทียบกับ peak ขณะหนึ่ง 198 mA ค่าเฉลี่ยคือ 92 mA ที่ nominal และ 122 mA ที่ corner 3.41 V / 13 Ω <br>**ANA-LED-03** VSAT 0.35 V กำหนดไว้ที่ 20 mA (LP5036 หน้า 8) Fig 7 หน้า 10 แสดงจุดหักราว 0.2–0.25 V ที่ 5–10 mA | ไม่มีผลต่อบอร์ด ส่วน FAIL พวกนี้ทำให้ยอดรวมสูงเกินจริงและบังข้อที่เป็นปัญหาจริง ส่วนที่เกี่ยวกับการทำงานของ LSW-23 และ ANA-BZ-06 ยังอยู่ภายใต้ R-01 และ C-02 ส่วน ANA-LED-02 (bin Vf สูงสุด) fail ทุกค่า VSAT | **note** | เปลี่ยนลิมิตตามที่ระบุ REV-02 และ REV-05 เขียนไว้แล้ว ANA-BZ-06 ควรตรวจค่าเฉลี่ยเทียบกับ 120 mA |
| R-09 | ขึ้นกับโมเดล: LSW-02, ANA-BZ-02, USB-33/34/35, BUS-73/74 | **LSW-02** โมเดล Q2 ที่ fit ไว้ (VTO 0.09 V, KP 1.35 mA/V²) ให้ราว 255 Ω ที่ VGS 3 V เทียบกับ RQ2(on) 2.3 Ω typ / 6.2 Ω max (หน้า 5) ที่ R2 = 10 kΩ วงจรใช้ Q2 ที่กระแสแค่หนึ่งในสิบของกระแสที่ใช้ fit ทั้งค่า 1.10 ms และกรอบ 1.37 ms จึงไม่มีอะไรรองรับ <br>**ANA-BZ-02** hFE 85 เป็นค่าสมมติ และไม่มี datasheet ของ SS8050-G (C164886) ในมือ ถ้า hFE 160 ขดลวดจะได้ 2.95 V <br>**USB-33/34/35** Cgs และ Cgd ของ Q1 และ OTG loop (20 kHz) เป็นค่าสมมติ หัวข้อนี้เองบอกว่าเป็น "v2's circuit unchanged" และ v2 ก็ผลิตอยู่ <br>**BUS-73/74** สองข้อนี้สมมติ duty 50 % นับจากจังหวะที่ปล่อยสาย ไม่มีเอกสาร timing ของ master ใน C5 ในมือ ขาดไป 23 ns จาก 4 µs | **LSW-02:** ไม่มีผลไม่ว่าทางไหน (2.4 V/ms เทียบกับ 20 V/ms; inrush 81 mA) **ANA-BZ-02:** buzzer อาจเสียงเบาลง **USB-33/34/35:** ยังไม่รู้จนกว่าจะวัด v2 **BUS-73/74:** อาจอ่านพลาดนาน ๆ ครั้ง แก้ได้ด้วย 90 kHz | **note** ข้อพวกนี้ควรเป็น GAP ไม่ใช่ FAIL | วัด tRISE เก็บ datasheet ของ SS8050-G เข้าแฟ้ม หรือวัด VCE ตอน buzzer ดัง จับ scope ที่ PMID, +5V, VBUS และ PMID_GD บนบอร์ด v2 ก่อนเปลี่ยนอะไรที่ Q1 และจับ scope ที่ SCL |
| R-10 | battery BAT-42 (PASS) | **กฎความสามารถจ่ายกระแส** "2 A × VIN / 2.3 V" ไม่มีอะไรใน datasheet รองรับเมื่อต่ำกว่า VIN;LOAD 2.3 V ซึ่งให้ไว้ที่ TJ 25 °C (SLVSEU9D หน้า 6) Fig 10-2 ให้ 1.23 A ที่ 1.8 V ขณะที่กฎนี้ให้ 1.57 A (มองดีเกินไป 27 %) **โหลด** 0.811 A เป็นตัวเลขเก่าของ R-V3-13 ส่วน pdn ใช้ 0.929 A ที่รวม buzzer 0.25 A แล้ว | **จุดทำงาน:** ที่ 2.136 V ของ BAT-41 ทั้งสองวิธีได้ค่าตรงกัน (1.83 A เทียบกับ 1.86 A) จึงไม่มีผลข้อไหนพลิก **margin ขัดกัน:** battery รายงาน margin 2.3× ขณะที่ pdn รายงานราว 1.0× สำหรับ converter ตัวเดียวกัน | **note** | ใช้ Fig 10-2 และ I_33 ของ pdn |
| R-11 | load-switch LSW-19, 34, 36, 37 (case b) | การตั้ง jumper ทั้งแปดตัวไว้ที่ VDD_SW ไม่ใช่แบบที่สร้างจริง: JP7 และ JP8 bridge pad 1-2 ไว้กับ +3.3V (netlist, R-V3-40) และ R-V3-52 ก็เขียนไว้แล้วว่า JP7 ต้องอยู่ที่ +3.3V | ไม่มีผลกับบอร์ดที่สร้างจริง | **note** | เก็บข้อพวกนี้ไว้เป็น warning ไม่ใช่ FAIL |
| R-12 | ข้อที่ขาด (ไม่มีหัวข้อไหนรับผิดชอบ) | **ไฟเลี้ยง CAP1203:** VDD ต่ำสุด 3.0 V (DS00001572B Table 2-2) เทียบกับ +3.3V ที่ CN2 ระหว่าง TX dip ที่ corner ต่ำ ซึ่งอยู่ราว 3.11 V margin ราว 4 % และยังไม่มี assertion <br>**heater ของ SHT4x:** สูงสุด 100 mA (v7.3 Table 4 หน้า 9) อยู่ใน budget ของ load-switch (LSW-12/14) แต่ไม่อยู่ใน I_33 ของ pdn <br>**budget ตอน deep sleep:** ไม่มี requirement และไม่มีตัวเลขรวม (REV-17) <br>**ช่วงค่าชิ้นส่วนของ BQ25628** (SLUSEG4C 7.3 หน้า 7–8): ไม่มี assertion มาจนถึงรอบนี้ REV-06 ถึง REV-10 ผ่าน CSYS ได้ 21 µF เทียบกับต่ำสุด 20 µF แต่ต้องนับ C66 ที่ U19 รวมด้วยถึงจะผ่าน <br>**soft start:** bank 14.4 µF ของ VDD_SW ชาร์จในช่วง soft start ของ U8 ตอนเปิดเครื่อง (load-switch N6) แต่ไม่อยู่ใน ramp 35–80 µF ของ boot-clocks <br>**bus-free time ของ gauge:** tBUF 66 µs (SLUSBV9D 6.21 หน้า 11) เป็นเรื่อง timing ของ firmware <br>**ESD บน SW1/SW2 และ CN3:** ไม่มีหัวข้อไหน review <br>**แถว RF** จาก checks.md: keep-out ของเสาอากาศบนโมดูล, matching ของ GNSS <br>**rating แรงดันของตัวเก็บประจุ:** ไม่มีแถว จากการไล่ดู BOM ค่าต่ำสุดคือ 2.9× | ดูด้วยตาแล้วแต่ละข้อความเสี่ยงต่ำ แต่ไม่มีอะไรตรวจครอบคลุม | **note** | เพิ่มแถว แถวของ BQ25628 อยู่ใน review.json แล้ว เพิ่ม heater ของ SHT4x เข้าใน I_33 ของ pdn หรือตั้งเป็นกฎ firmware ว่า "ไม่เปิด heater ตอนใกล้หมด" |
| R-13 | buses-levels BUS-05/06/09/10 (F1) | ตามเอกสาร ลิมิตนี้ใช้ได้ ตาราง I2C ตารางเดียวของ BQ27742 คือ 6.21 หน้า 11: tR 300 ns อยู่คู่กับค่าของ 400 kHz CAP1203 Table 2-2 หน้า 8 ให้ tRISE 300 ns สำหรับ fSMB 10–400 kHz ค่าที่วัดได้: 720 ns | gauge และ touch อาจอ่านค่าพลาด แต่ไม่น่าเกิดเพราะ input เป็น Schmitt ที่ 100 kHz | **fix** ในฐานะ bench gate (เห็นด้วย ความเสี่ยงทางกายภาพต่ำ) | จับ scope ที่ U3 และ CN2; อ่านค่าตลอดช่วง cold soak |

### ข้อที่หัวข้อต่าง ๆ ขัดกัน

| ID | ตัวเลขที่ใช้ร่วมกัน | แต่ละหัวข้อว่าอย่างไร | ฝั่งไหนมีหลักฐานดีกว่า และเพราะอะไร | ผล |
|---|---|---|---|---|
| C-01 | **ช่วงและ dip ของ +3.3V** | **ช่วง:** pdn 3.207–3.463 V (PDN-01); usb-input สูงสุด 3.46 V; analog-discretes และ boot-clocks ±3 %; buses-levels ±2 % (3.244–3.376 V); si-fast ใช้ 3.31 V ค่าเดียว **dip ที่ U4:** pdn 92 mV (worst corner); analog-discretes 50 mV; R-V3-13 150 mV; load-switch < 1 mV (ไม่มี loop) | **pdn**: tolerance ของ FB, ตัวต้านทาน และ IFB มาจาก datasheet | margin ของ **BUS-31** ลดจาก 4 % เหลือ 1.6 % (REV-12 PASS) **ANA-SW-06** 0.386 V เทียบกับ 0.4 V (REV-13 PASS) ไม่มีข้อไหนพลิก |
| C-02 | **กระแส buzzer** | **pdn และ analog-discretes:** peak 0.25 A ที่ 2.7 kHz (nominal 198 mA, 135–250 mA ตลอดทุก corner) **battery:** ยอดรวมราง 0.811 A ที่คิด buzzer ไว้ 132 mA | **bench ของ analog-discretes** ซึ่งใช้ความต้านทานขดลวดจาก datasheet (หน้า 2) | โหลดใน BAT-40/41/42 ของ battery เป็นค่าเก่า ไม่มีข้อไหนพลิก |
| C-03 | **เวลาขึ้นของ VDD_SW** | **load-switch:** 1.13 ms จากโมเดลที่ไม่มีอะไรรองรับ (R-09); ตอนเปิดเครื่อง 0.37 ms เพราะ C89 ตรึง gate ไว้ที่ VOUT และ slew control ไม่ทำงาน **boot-clocks, SPEC-SHEET §6, R-V3-39:** 1.8 ms รวมทั้งตอนเปิดเครื่อง | **กลไกตอนเปิดเครื่องของ load-switch** (อธิบายได้ทางกายภาพ) ส่วนค่า steady-state ยังพิสูจน์ไม่ได้ทั้งสองฝั่ง | bank ของ VDD_SW ชาร์จในช่วง soft start ของ U8 (R-12) |
| C-04 | **VDD_SW ตอนเปิดเครื่อง** | ทุกหัวข้อ: ON (LSW-18, BOOT-24) | ตรงกัน | — |
| C-05 | **VDD_SW และระดับบัสตอนปิด** | **load-switch:** ราง 1.70–2.00 V บัส 2.28 V **buses-levels:** ขอบเขตแบบ static 3.03 V (ไม่มีอะไรเริ่มทำงาน) และ 0.74 V (GNSS ทำงาน) **boot-clocks BOOT-10:** "pins clamp near 0.6 V" **BUS-20:** ราง 0 V ได้ผลเกินลิมิต 11× | **load-switch**: ใช้แรงดันเริ่มทำงานของแต่ละชิ้นส่วนและ hysteresis ของ GNSS ตรวจไขว้ได้ตรงกันภายใน 30 mV ส่วน 11× ของ BUS-20 และ 0.6 V ของ BOOT-10 สมมติรางที่ 0 V ซึ่งบอร์ดไม่เคยลงไปถึง | ทุกหัวข้อตรงกันว่าบัสต่ำกว่า VIH และชิ้นส่วนได้ไฟย้อนผ่านขา SHT4x อยู่สูงกว่า VDD 0.46–0.64 V เทียบกับ 0.3 V |
| C-06 | **jumper** | ทุกหัวข้อ: JP1–JP6 อยู่ที่ VDD_SW, JP7/JP8 อยู่ที่ +3.3V, bridge pad 1-2 | ตรงกับ netlist และ R-V3-40 | — |
| C-07 | **อุณหภูมิและค่า hold ของ F1/F2** | **บอร์ดอุ่นขึ้น:** 14–26 K (usb-input จาก R-V3-50); 14–23 K (battery); 14.1–22.6 K (analog-discretes) **ค่า hold ที่จุดร้อน:** <br>- usb-input: 2.45 A ที่ 60 °C ทั้งที่ USB-16 เองบอกว่า 71 °C <br>- battery: 2.29 A ที่ 68 °C โดย extrapolate เชิงเส้นจาก 50/60 °C <br>- analog-discretes: 2.185 A ที่ 68 °C จากจุด 2.10 A ที่ 70 °C ซึ่งมาจาก `parts_budget.py` ใน Reports และอ้างเป็น R-V3-50 ซึ่งไม่ได้ระบุค่านี้ไว้ | **ตรวจสอบไม่ได้สักค่า**: ไม่มี datasheet ในมือ ค่าของ analog-discretes เผื่อไว้มากที่สุดและอ้างว่ามาจากตาราง **ทั้งสามหัวข้อมองข้าม**ว่าค่า hold เป็น rating หนึ่งชั่วโมง แต่การชาร์จจากหมดใช้เวลานานกว่านั้น (R-V3-42/50 warning 4) | **อัตราส่วน:** F2 0.84–0.92; F1 แบบต่อเนื่อง 0.77–0.86 ไม่มีข้อไหนพลิก REV-16 |
| C-08 | **ความต้านทานของทองแดง** | **pdn** (DC solver บน snapshot): Pack+ 12.66, BAT+_RS 4.64, GND ขากลับ 2.57, U19→U8 3.59, PMID 28.4 mΩ **battery** (summary 2026-11-24 บอร์ดรุ่นเก่ากว่า): 11.6, 4.3, 1.8, 3.4 mΩ **usb-input:** PMID 16 mΩ คิดเฉพาะ track | **pdn**: คำนวณจากบอร์ดปัจจุบัน | BAT-43 ขยับราว 4 mV ไม่มีข้อไหนพลิก |
| C-09 | **แรงดันเซลล์ที่จุดตัด** | **pdn:** 2.408 V (UVP −30 mV จากแถว −5 ถึง 50 °C) ที่ขั้วเซลล์ โดยมี F2/Q6 อยู่ถัดไป **battery:** 2.438 V ±50 mV (แถว −40 ถึง 85 °C) ที่ BAT–VSS ของ gauge **ทั้งสองหัวข้อ:** firmware ตัดที่ 2.80 V **ขาเข้า U8 ที่จุดตัด:** pdn 1.945 V; battery BAT-41 2.136 V | **battery** ในเรื่องจุดวัดและแถวที่กว้างกว่า (ยังไม่ได้กำหนดช่วงอุณหภูมิของผลิตภัณฑ์) **pdn** ในเรื่อง on-resistance ของ Q3: ที่ UVP VGS อยู่ราว 2.0 V ต่ำกว่าแถว −2.5 V ค่า 23 mΩ ของ battery จึงมองดีเกินไป | R-07 |
| C-10 | **OTG ที่จุดตัด** | **pdn:** SPS30 เปิดอยู่ที่ 2.41 V **battery:** OTG หยุดเมื่อต่ำกว่า 2.7–2.9 V | **battery** (SLUSEG4C หน้า 9) | R-07 |
| C-11 | **capacitance ของบัส I2C** | **buses-levels:** 100–181 pF **R-V3-51:** 98–154 pF **ANA-CO-09:** ใช้ 154 pF | **buses-levels**: field solve บวก 10 pF ต่อขาที่ไม่ระบุค่า ตาม UM10204 | ANA-CO-09 จาก 693 เป็นราว 800 ns ยังต่ำกว่า 1 µs (บล็อก CO ไม่ได้ประกอบ) |
| C-12 | **ความสามารถจ่ายกระแสของ U8** | **pdn:** Fig 10-2 **battery:** กฎเชิงเส้น | **Fig 10-2** | R-10 |
| C-13 | **สาย USB** | **Zdiff:** 91.3–94.7 Ω (si-fast) เทียบกับ 88 Ω (ฐานของ usb-input) **capacitance ของสาย:** 0.122 เทียบกับ 0.14 pF/mm **ลิมิต capacitance:** 20 pF (SIF-42) เทียบกับ 100 pF (USB-12) ทั้งคู่อ้าง "USB 2.0 Table 7-7" | **field solve ของ si-fast** หนึ่งในสองข้อความที่อ้างตารางต้องผิด และไม่มีตัวมาตรฐานในมือ | ผ่านทั้งคู่ |
| C-14 | **อุณหภูมิแวดล้อม** | **pdn และ load-switch:** 60 °C ตอนใช้แบต **analog-discretes:** 50 °C ตอนใช้แบต 45 °C ตอนชาร์จ | **ยังไม่ได้กำหนด:** SPEC-SHEET §11 ไม่ได้ระบุช่วงอุณหภูมิของเครื่อง | TJ ของ U8 94 เทียบกับ 79 °C ผ่านทั้งคู่ ต้องกำหนดช่วงอุณหภูมิของเครื่อง |

---

## 2. ทบทวน finding ของแต่ละหัวข้อ

| finding ของหัวข้อ | คำตัดสิน | เหตุผล |
|---|---|---|
| pdn F1 (PDN-07) | เกินจริง | R-07: ได้ 0.940 ที่ corner ที่แก้แล้ว และ corner นี้เกิดไม่ได้ถ้าใช้ data flash ค่า default |
| pdn N1 (PDN-22) | ยืนยัน, note | ลิมิตถูกต้อง: 2.5 A ต่อเนื่อง และ 4 A นาน 1 ms ที่ duty 2 % (SLVSG04 หน้า 4) ที่ REV-03 อ่านได้ 2.30 A |
| pdn N2–N5 | ยืนยัน | PDN-25 อิง rule of thumb (PWR-52) ไม่ใช่ rating |
| load-switch F1, F2, F4 | ยืนยัน; F1/F4 ให้น้ำหนักต่ำไป | R-01 สองโมเดลที่ทำแยกกันได้ผลตรงกัน ตัวเลขกระแสขึ้นกับสมมติฐาน (sweep 73 µA–2.7 mA) |
| load-switch F3 | ถูกบางส่วน | ลิมิตของ SHT4x ใช้ได้ (v7.3 Table 6 หน้า 10) แต่ลิมิตของ S12 ผิดประเภท (R-08) |
| load-switch F5 | ยืนยัน | reviewer เปิด Tuya หน้า 22 แล้ว; R-02 |
| load-switch N1 / N2 | ยืนยันในฐานะ note | โมเดลของ N1 ไม่มีอะไรรองรับ (R-09) LSW-11 ไม่ควร FAIL (REV-02) |
| usb-input F1 | ยังพิสูจน์ไม่ได้ | สมมติโมเดลของ Q1 และ boost loop; วงจรเดิมของ v2 ที่ผลิตอยู่ ไม่ได้เปลี่ยน ให้วัด v2 ก่อน; R-06 เพิ่มผลที่โยงกับ IINDPM |
| usb-input F2 | ยืนยัน (firmware) | เปิด SLUSEG4C หน้า 13 แล้ว: เกณฑ์ TS ตรงตามที่อ้าง |
| usb-input F3 | ยืนยัน (เป็นการตัดสินใจระดับผลิตภัณฑ์) | ข้อแก้ของข้อนี้ส่งผลถึง F1 ผ่าน IVBUS_OCP (R-06) |
| usb-input F4 | เกินจริง → note | ถึงลิมิตขาเข้าเฉพาะตอน peak ส่วน PTC ตอบสนองในระดับนาที อัตราส่วนแบบต่อเนื่อง 0.77–0.86 |
| usb-input F11 (USB-10) | ลิมิตผิด | R-08 |
| battery F1 (BAT-03) | เกินจริง → note พร้อมจับ scope | โมเดลไม่มี clamp และเกิดไม่ถึง 1 µs โมเดลเดียวกันให้ v2 5.6–6.3 V ทุกครั้งที่ใส่เซลล์แบบ cold (วงจรไม่มีประจุค้าง) และ v2 ก็ใช้งานอยู่จริง อย่าทิ้ง topology ตาม §8.2.3.2 ของ TI เพราะหลักฐานจากโมเดลอย่างเดียว |
| battery F2, F3 | ยืนยัน (data flash) | เปิด SLUSBV9D หน้า 8 และ SLUUAX0C หน้า 60 แล้ว spec ของเซลล์ให้แค่ 4.20 ± 0.05 V และ 2.50 V (หน้า 4) |
| battery F4 | ยืนยัน แต่มีข้อแม้ | VBAT_OTG_MIN = 1 ทำให้โหลด SPS30 กลับมาที่ corner UVP (R-05) |
| battery F5, F6, F7 | เห็นด้วย (note) | BAT-13 คือแรงดันตกตอน forward ของไดโอดที่ 0.35 µA BAT-26: เพดาน 2.11 A ของ charger ป้องกันเซลล์ไว้ |
| battery F8 | ให้น้ำหนักต่ำไป → fix | R-03 (รายงานภายใน) |
| si-fast F1 | เกินจริง → note | ลิมิตของ SSD1680 ใช้ได้ (Table 10-1 หน้า 40) แต่โมเดลไม่รวม series resistance ของ COG/ITO ผลที่ 20 mA กระจายตั้งแต่ +0.26 ถึง +0.78 V ตามสาย flex ที่สมมติไว้ และตั้ง drive 10 mA ได้โดยไม่เสียอะไรอยู่แล้ว |
| si-fast F2 | ลิมิตผิด | R-08 (VIOT) |
| buses-levels F1 | ลิมิตยืนยันแล้ว ความเสี่ยงไม่มาก | R-13 |
| buses-levels F2 | ยืนยัน | R-01 |
| buses-levels F3 | ยืนยัน (firmware) | LIS2DH12: "write 90h in CTRL_REG0" |
| buses-levels F4 | เกินจริง → note | สมมติ timing ของ master (R-09) |
| analog F1 | ยืนยันสำหรับ bin Vf สูงสุด (เรื่องหน้าตา) | LED-03 เกินจริง (R-08) |
| analog F2 | เกินจริง → GAP | สมมติ hFE (R-09) ข้อแก้ราคาถูก (R23 330R) ก็ยังสมเหตุสมผลอยู่ |
| analog F3 | ยืนยัน | battery ยังไม่ได้เอาค่านี้ไปใช้ (C-02) |
| analog F4 | ยืนยัน; ให้น้ำหนักต่ำไปสำหรับ SGP41 | R-04 |
| analog F5 (ANA-CO-10) | note | บล็อก CO ไม่ได้ประกอบ ข้อนี้เป็นขั้นตอนที่ต้องทำเมื่อประกอบ |
| boot-clocks N-1 ถึง N-7 | เห็นด้วย | กลไกที่ขัดกันใน BOOT-10/27 (C-03, C-05) ไม่ได้เปลี่ยนคำตัดสินข้อไหน |

---

## 3. `assert_check.py review.json --blocks ../../blocks`

```
  FAIL    REV-01     calc   GNSS backup supply VDD_BAK at or above the ma… -533.2 mV [-705.5 mV … -364.7 mV]    ≥ 0 V
  FAIL    REV-11     calc   SGP41 board temperature while charging at 2 A… 63.35 C [59.11 C … 67.59 C]          ≤ 55 C
  GAP     REV-14     review USB in, after firmware lowers IINDPM (usb-inp… —
  GAP     REV-15     review Wi-Fi TX burst plus buzzer while charging at … —
  GAP     REV-16     review F1/F2 hold current above 60 C and for a charg… —
  GAP     REV-17     review Board deep-sleep current, all always-on paths… —
  GAP     REV-18     review TAU1113 PRRSTX held active > 10 ms after both… —
  PASS    REV-02     calc   U25 Q1 VGS at the low +3.3V corner against th… 3.03 V [2.91 V … 3.154 V]            ≥ 2.5 V
  PASS    REV-03     sim    U8 output current over its typical capability… 940.3 m                              ≤ 1
  PASS    REV-03b    sim    U19 current peak in the same burst (REV-03 co… 2.3 A                                ≤ 2.5 A
  PASS    REV-04     calc   The charger's OTG boost is already off at the… 903 m [884.5 m … 921.5 m]            ≤ 1
  PASS    REV-05     sim    W25N /CS overshoot at 40 mA drive against the… 676.5 mV                             ≤ 2 V
  PASS    REV-05b    sim    Time /CS spends above VCC + 0.4 V per edge, 4… 391.5 ps                             ≤ 20 ns
  PASS    REV-05c    sim    W25N /CS undershoot at 40 mA against the tran… -676.4 mV                            ≥ -2 V
  PASS    REV-06     calc   BQ25628 SYS capacitance (C4 + C11 + C66, nomi… 21 µF                                20 µF … 500 µF
  PASS    REV-07     calc   BQ25628 PMID capacitance (C6 + C3, nominal) a… 10.1 µF                              ≥ 10 µF
  PASS    REV-08     calc   BQ25628 BAT capacitance (C22 + C35 on Pack+ =… 11 µF                                ≥ 10 µF
  PASS    REV-09     calc   L1 inductance over its tolerance inside the B… 1 µH [800 nH … 1.2 µH]               680 nH … 2.2 µH
  PASS    REV-10     calc   Charger switch-node (coil) current in the CHA… 2.95 A                               ≤ 3.5 A
  PASS    REV-12     calc   BUS-31 at PDN-01's rail corners: TAU1113 TXD … 1.056 [1.016 … 1.098]                ≥ 1
  PASS    REV-13     calc   ANA-SW-06 at PDN-01's rail corners: QON low t… 353.3 mV [320.7 mV … 386.3 mV]       ≤ 400 mV
TOTAL 22 assertions: 2 FAIL, 0 WARN, 6 GAP, 0 PENDING, 14 PASS
(REV-19 เป็นข้อตรวจ protection ที่เก็บไว้ในรายงานภายใน `review.json` ในที่สาธารณะจึงมี 21 แถว และ GAP 5 แถว)
```

คอลัมน์ source ถูกตัดไว้ตรงนี้ ฉบับเต็มอยู่ใน `review.json` แถว sim ใช้ค่าที่ copy มาจาก `pdn-3v3.json` และ `si-fast.json` bench จึงรันบนตัวเลขของหัวข้อนั้น ๆ เอง GAP หกข้อเป็นแถว review ที่ยังไม่ได้ข้อสรุป ต้องมีเอกสารหรือผลจาก bench มาตัดสิน

---

## 4. สิ่งที่ตรวจไม่ได้ และอะไรจะปิดเรื่องได้

**เอกสารที่ไม่มีในมือ:**
- **BHFUSE BSMD1206L:** ค่า hold เหนือ 60 °C และ trip curve ปิด C-07, REV-16 และข้อ protection ภายในได้
- **datasheet ของชิ้นส่วน:** Isat ของ XGL4020, Isat ของ L1, rating ของ R32, SS8050-G, SiA445EDJ, ZVN4106F, SI1308EDL, PMEG3005EL
- **มาตรฐาน:** USB 2.0 และ Type-C, UM10204 ใช้ลิมิตตามที่ข้อความอ้างไว้ (C-13 แสดงว่ามีข้อความอ้างหนึ่งข้อที่ผิด)
- **อื่น ๆ:** datasheet ของ SPL07-003; ESP32-C5 TRM (timing ของ I2C master; ระดับ drive 5 และ 10 mA)

**คำถามถึงผู้ผลิต:**
- **Allystar:** เหตุผลของกฎ AVDD_BAK ≥ VDD, PRRSTX จำเป็นไหม และ rating ของกระแสที่ไหลเข้าขา
- **Senseair:** ระดับและขั้วของ EEPA และค่า pull-up ของ COMSEL

**พฤติกรรมที่ต้องใช้ bench ถึงจะรู้:**
- **ปิดรางที่สั่งปิดได้:** ชิ้นส่วนที่ไม่มีไฟเลี้ยงทำตัวอย่างไร (แรงดันเริ่มและหยุดทำงาน, ระดับบัส) ตอน VDD_SW ปิด
- **load switch:** กระแสรั่วของ U25 ที่ R1 = 100k และ tRISE ที่ R2 = 10k
- **charger:** loop ขาเข้าตอน TX burst ที่ลิมิตขาเข้า (R-06)
- **Q1 ตอนเปิด:** บนบอร์ด v2
- **การใส่เซลล์:** U3 SRN–VSS ตอนใส่ซ้ำ
- **ความร้อน:** อุณหภูมิบอร์ดและ sensor ในกล่องระหว่างชาร์จ 2 A
- **ไฟเลี้ยงบอร์ด touch:** ไฟเลี้ยง CAP1203 ที่ CN2 ตอน TX dip

**หน้าที่ไม่ได้เปิด** (แถวที่ margin ≥ 10 % หรือชิ้นส่วนไม่ได้ประกอบ): CSD83325L SLPS494C (BAT-07 ถึง 11, 15 ถึง 18, 29 ถึง 31), TPL5010 (BOOT-19/20), FC-135R (BOOT-13 ถึง 18), TCA6408A, ตาราง NTC ของ Murata, TPS7A02 และ ES1-CO (ไม่ได้ประกอบ)

**ไม่ได้รันซ้ำ:** bench อื่นนอกจาก `pdn_tx.cir` (4 แบบ) และ `nand_cs_edge.cir`

*review agent เป็นผู้เขียน orchestrator เป็นผู้บันทึกลงไฟล์นี้ เพราะใน setup นี้ subagent เขียนไฟล์ `.md` ไม่ได้*
