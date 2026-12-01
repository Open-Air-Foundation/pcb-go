# AirGradient GO: hardware spec sheet

AirGradient GO is a portable, battery-powered air quality monitor. This sheet describes its hardware: what it measures, the parts it is built from, how it is powered, and the parts that the KiCad BOMs do not define (display, battery, internal cables).

It applies to two designs:
- main board **v2** (tag `v2`, PCB revision 2.1): the produced units;
- **v3** (branch `v3-reroute`): the prototype.

Where v2 and v3 differ, both are given.

v1 and v2 also have sheets of their own on branch `main`: [SPEC-SHEET-v1.md](https://github.com/Open-Air-Foundation/pcb-go/blob/main/SPEC-SHEET-v1.md) for v1 and [SPEC-SHEET.md](https://github.com/Open-Air-Foundation/pcb-go/blob/main/SPEC-SHEET.md) for v2.

The manufacturers' documents this sheet cites are in this repository: [`documents/`](documents/README.md). Two are not, because they are marked confidential: the TAU1113 datasheet V1.4 and the SPL07-003 datasheet.

Sensor values come from each sensor's own datasheet (named in every row). They describe the sensor, not a tested accuracy of the finished device: inside the enclosure the device's own heat, the airflow and the firmware's compensation all change what a reading means.

## 1. At a glance

| | |
|---|---|
| Measures | PM1.0, PM2.5, PM4, PM10 (mass and particle count), CO2, temperature, relative humidity, VOC Index, NOx Index, barometric pressure |
| Location and motion | GNSS receiver, GPS L1 and BeiDou B1; 3-axis accelerometer |
| Display | 2.13″ e-paper, 250 × 122 pixels, black and white |
| Indicators | 4 RGB LEDs, buzzer |
| Controls | 3 capacitive touch pads, 2 push buttons (power, ESP32 boot) |
| Processor and radio | ESP32-C5 (RISC-V, up to 240 MHz): Wi-Fi 6 at 2.4 and 5 GHz, Bluetooth LE, IEEE 802.15.4 |
| Storage | 512 Mbit (64 MB) NAND flash |
| Battery | replaceable 18500 Li-ion cell, 2600 mAh, 3.7 V |
| Charging | USB-C |
| Size | about 68.7 × 102.5 × 26.5 mm |

## 2. Sensors

| Measures | Sensor | Range | Datasheet accuracy | Source |
|---|---|---|---|---|
| PM1.0, PM2.5, PM4, PM10 mass; PM0.5 to PM10 particle count | Sensirion **SPS30**, laser scattering, on its own 5 V supply | 0 to 1000 µg/m³; 0 to 3000 #/cm³; particles 0.3 to 10 µm | PM1.0 and PM2.5: ±(5 µg/m³ + 5 %) from 0 to 100 µg/m³, ±10 % from 100 to 1000 µg/m³. PM4 and PM10: ±25 µg/m³ / ±25 % | [SPS30 datasheet v2.0](documents/sensors/Sensirion_SPS30_datasheet_v2.0.pdf) (June 2023), p2 |
| CO2 | Senseair **S12** (article 012-0-0001), NDIR | 400 to 5000 ppm (extended range to 10 000 ppm) | ±(50 ppm + 3 % of reading) from 0 to 5000 ppm, at 25 °C, 1013 mbar, 50 %RH; response T63 < 30 s | [S12 product specification PSP15871 Rev 4](documents/co2-s12/Senseair_S12_product-spec_PSP15871_Rev4.pdf) (preliminary), p2 |
| Temperature and relative humidity | Sensirion **SHT40** (SHT40-AD1B-R2) | −40 to 125 °C; 0 to 100 %RH | ±0.2 °C typical (±0.4 °C max from 0 to 65 °C); ±1.8 %RH typical (±3.5 %RH max from 10 to 90 %RH) | [SHT4x datasheet v7.3](documents/sensors/Sensirion_SHT4x_datasheet_v7.3.pdf), p4 to p7 |
| VOC Index, NOx Index | Sensirion **SGP41** (SGP41-D-R4), metal oxide | VOC Index 1 to 500; NOx Index 1 to 500 | an index, not a concentration: firmware computes it from the raw signals with Sensirion's Gas Index Algorithm. Valid after < 1.5 h (VOC) and < 6 h (NOx) | [SGP41 datasheet v1.0](documents/sensors/Sensirion_SGP41_datasheet_v1.0.pdf), p3, p4, p10 |
| Barometric pressure | Goermicro **SPL07-003** | 300 to 1100 hPa | ±0.3 hPa absolute, ±3 Pa relative (typical) | SPL07-003 datasheet v1.0, p6 |

Notes:
- **SPS30.** Sensirion gives these figures as precision, meaning the spread from device to device; it gives no absolute accuracy. PM4 and PM10 are calculated from the particle size distribution, not measured directly. Lifetime is more than 10 years at 24 h a day, from an MTTF calculation.
- **SHT40.** The maximum values are read from the datasheet's graphs. The SHT40 sits on the main board, so the electronics warm it; the firmware compensates for that.
- **CO sensor.** The board has a place for a CO sensor. It is not fitted on any produced unit.

## 3. Location and motion

**GNSS: TAU1113 module** (ordering number TAU1113-1010A00E in its datasheet).
- Receives **GPS L1 C/A and BeiDou B1I** (single band).
- The module can also receive GLONASS G1, Galileo E1, QZSS and SBAS. Which systems it tracks is set by a mode stored in its flash.
- 88 channels, up to 5 Hz updates.
- From the module datasheet, open sky: position 1.5 m CEP (< 1.0 m with SBAS); cold start 26 to 28 s, hot start 1 to 2 s; tracking sensitivity −163 dBm (measured with a good external LNA). Source: TAU1113 datasheet V1.4 (preliminary), p9, p10. The [public datasheet of the same module](documents/gnss/TAU1113_module-datasheet_Tuya_2025-02-24.pdf) gives the same values.
- Antenna: a CA-G01 chip antenna on the main board, 8 × 3 mm. v2 has no matching network fitted. v3 fits the matching network from the [antenna's manual](documents/gnss/CrossAir_CA-G01_antenna_application-manual_V01_CN.pdf).
- Backup supply (what lets the module start hot after its main supply was off): v2 from a 2.8 V LDO on the cell, which runs on in ship mode; v3 from the 3.3 V rail, which ship mode turns off, so after ship mode the module starts cold. On v3 the module's main supply is switched (below) and off until firmware turns it on.
- How well it receives inside the enclosure has not been specified.

**Accelerometer: LIS2DH12.** 3-axis, full scale ±2, ±4, ±8 or ±16 g, with programmable motion and wake-up interrupts ([LIS2DH12 datasheet Rev 6](documents/sensors/ST_LIS2DH12_datasheet_Rev6.pdf), p1). On v3 its interrupt can wake the ESP32 through the I/O expander; on v2 the firmware polls it.

## 4. Processor, radio, storage

| | |
|---|---|
| Module | Espressif **ESP32-C5-MINI-1-N4** |
| CPU | 32-bit RISC-V, single core, up to 240 MHz |
| Flash / PSRAM | 4 MB / none |
| Wi-Fi | IEEE 802.11ax (Wi-Fi 6), 20 MHz, 1T1R, dual band: 2412 to 2484 MHz and 5180 to 5885 MHz |
| Bluetooth | Bluetooth LE |
| IEEE 802.15.4 | Thread 1.4, Zigbee 3.0, 2.4 GHz |
| Antenna | PCB antenna on the module |
| Source | [ESP32-C5-MINI-1 datasheet v1.4](documents/mcu/Espressif_ESP32-C5-MINI-1_datasheet_v1.4.pdf), p2, p3 |
| Data storage | Winbond W25N512GV, 512 Mbit (64 MB) SPI NAND. v2: on the main board, with a place for a microSD socket, not fitted. v3: on a memory module soldered by its castellations in that socket's place (`PCB/airgradient-go-memory`, R-V3-47); a microSD socket still fits that place |
| Watchdog | TPL5010 hardware watchdog timer |
| USB | USB-C data lines go to the ESP32-C5's native USB, used to load firmware and read logs. v3 adds ESD protection (TPD2E2U06) |

These are what the hardware can do. Which radios are used, and how, is set by the firmware.

## 5. User interface

| | |
|---|---|
| Display | 2.13″ e-paper, 250 × 122: see section 8 |
| LEDs | 4 RGB LEDs (TJ-S1608SW6TDSLCCYRGB-A5) driven by an LP5036. v2: along the top edge. v3: under the battery holder, at half the current |
| Buzzer | HYG-8503A, 8.5 mm, transistor-driven |
| Touch | 3 capacitive pads on the touch pad board, CAP1203 controller, connected to the main board by cable 2 (section 10) |
| Power button (SW1) | on the charger's QON input: held low for about 0.8 s it takes the device out of ship mode; held for about 12.5 s on battery it forces a full power reset (BQ25628 datasheet, pin table and tSM_EXIT / tQON_RST) |
| Boot button (SW2) | on ESP32-C5 GPIO28, a strapping pin. Held down while the chip resets or powers up, it puts the chip in download boot mode, so firmware can be loaded over USB ([ESP32-C5 datasheet v1.5](documents/mcu/Espressif_ESP32-C5_chip-datasheet_v1.5.pdf), section 3.1, Table 3-3) |

## 6. Power

| | |
|---|---|
| Battery | replaceable 18500 Li-ion cell, 2600 mAh, 3.7 V, in a moulded holder: see section 9 |
| Charging input | USB-C, 5 V |
| Charger | TI **BQ25628**: NVDC power path; charge current 0.04 to 2.00 A and charge voltage 3.50 to 4.80 V, both set by firmware; JEITA charging by temperature, from an NTC (NCP15XH103) at the cell ([BQ25628 datasheet SLUSEG4C](documents/power/TI_BQ25628_charger_SLUSEG4C.pdf), p1, p9) |
| Charge current limit | v2: input behind a 0.75 A resettable fuse. v3: a 2 A charge is possible (2.6 A fuse, input limit resistor 1.1 kΩ) |
| Fuel gauge and protection | TI **BQ27742-G1**: Impedance Track gauge reporting state of charge, remaining capacity, time to empty, voltage, current and temperature. It also protects the cell against over-voltage, under-voltage, over-current in charge and discharge, and short circuit, through a CSD83325L FET pair and a 5 mΩ sense resistor ([BQ27742-G1 datasheet SLUSBV9D](documents/power/TI_BQ27742-G1_gauge-protector_SLUSBV9D.pdf), p1) |
| Reversed cell | v3 only: a second CSD83325L blocks a cell put in backwards |
| Cell fuse | v3 only: a resettable fuse (BSMD1206L-350) in the cell's minus lead, at the contact. It holds 3.5 A (2.45 A at 60 °C) and trips at 7 A at 25 °C, and resets when it cools. It covers a short anywhere on the board, also before the protector |
| System rail | TPS63802 buck-boost converter, 3.11 V (v2) or 3.31 V (v3). Its input comes through an LM66200 ideal-diode switch: on v2 from USB or the charger's system output, on v3 from the system output only |
| Switched rail | v3 only: a TPS27081A load switch, controlled by the I/O expander U17 (P6), which the ESP32-C5 reaches over I2C, also from its low-power core in deep sleep, feeds a second 3.3 V rail. As built it carries only the GNSS receiver's main supply, and it is off until firmware turns it on; a solder jumper per part can move the S12, SGP41, SHT4x, SPL07, the header CN3, the I/O expander and the accelerometer onto it, and the GNSS receiver off it. Rise time about 1.8 ms ([TPS27081A datasheet SLVSBE9E](documents/power/TI_TPS27081A_load-switch_SLVSBE9E.pdf), Equation 3, p11) |
| SPS30 supply | 5 V from the charger's PMID output, through a FET switch that closes when the charger reports PMID good. PMID carries the USB voltage while USB is connected and the charger's boost output on battery (3.84 to 5.2 V, set by firmware; BQ25628 datasheet, p1, p6). The SPS30's I2C lines are disconnected by a TMUX121 switch while it is off |

Battery life depends on the mode and the firmware, and is not specified in this sheet.

## 7. Mechanical

| | |
|---|---|
| Enclosure | about 68.7 × 102.5 × 26.5 mm: the outline of the top and bottom parts in the industrial design's assembly GO v2.12 of 2026-08-27 |
| Main board | 62.90 × 88.29 mm, 0.8 mm thick, 4 layers (v2) or 6 layers (v3), with a 51.0 × 26.4 mm cut-out for the cell |
| Touch pad board | 2 layers (`PCB/touch-pad`), carried by the battery holder on the display side of the main board |
| Battery holder | moulded part. It holds the cell, carries the touch pad, and screws to the main board |

## 8. E-paper display

| Item | Spec |
|---|---|
| Part | Good Display **GDEY0213B74** |
| Size | 2.13″ |
| Resolution | 250 × 122 pixels, black and white |
| Controller | SSD1680 (SSD1680Z8) |
| Active area | 23.70 × 48.55 mm |
| Outline | 29.2 × 59.2 × 1.0 mm |
| Connection | its 24-pin, 0.5 mm FPC into main board `FPC1` |
| Interface | 4-wire SPI: BS1 (pin 8) tied to GND |
| Pins not connected | NC 1 and 4; TSCL 6 and TSDA 7 (external temperature sensor); VPP 19 |

The firmware addresses the panel as 128 × 250, because the controller's RAM rows are whole bytes.

Not the **GDEY0213B74H**: that panel has the same outline and nearly the same name, but 144 × 296 pixels.

Source: [Good Display product specification GDEY0213B74, 2021/03/17](documents/display/GDEY0213B74_GoodDisplay_2021-03-17.pdf) (values p6, pin table p8, BS1 p9).

## 9. Battery

| Item | Spec |
|---|---|
| Type | Li-ion, cylindrical, sold as 18500, replaceable by the user |
| Capacity | 2600 mAh minimum, 2620 mAh typical, at 0.2C |
| Nominal voltage / energy | 3.7 V / 9.62 Wh |
| Charge | CC/CV to 4.20 ± 0.05 V, cut-off 0.02C |
| Maximum continuous charge current | 2600 mA (1C) |
| Maximum continuous discharge current | 7800 mA (3C) |
| End of discharge | 2.50 V |
| Size | Ø18.6 mm (−0.3, with the PVC sleeve) × 49.2 mm (−0.6) |
| Weight | 34 ± 1 g |
| Temperature | charge 0 to 45 °C; discharge −20 to 60 °C |
| Cycle life | at least 300 cycles to 80 % of capacity |
| Holder | moulded battery holder; its contacts sit on the main board (`BT1`) |
| Supplier | Cowon (Shenzhen Cowon Technology) |

The cell is bought as an "18500", but by its drawing it is physically an 18490.

Cowon's documents name the model in two ways: INR18490NP in the [cell spec](documents/battery/Cowon_INR18490NP_2600mAh_cell-spec_A0.pdf) (revision A0, 2025-06-13) and INR18500 26N in the [MSDS](documents/battery/Cowon_INR18500-26N_MSDS_2026-10-15.pdf) (2026-10-15). Both give 2600 mAh and 3.7 V. Neither says whether the cell has its own protection circuit; the board protects it in any case (section 6).

The 2 A charge that v3 allows is inside the cell's 1C limit.

## 10. Internal cables

Two cables. Each has 5 wires and is 35 mm long, and each runs pin 1 to pin 1, through pin 5 to pin 5.

| | Cable 1 | Cable 2 |
|---|---|---|
| From | main board `CN1` | main board `CN2` |
| To | SPS30 PM sensor | touch pad `CN1` (`PCB/touch-pad`) |
| Plug at the main board | 5-pin, 1.0 mm pitch, JST SH type (SHR-05V-S-B or equivalent) | 5-pin, 1.0 mm pitch, JST SH type (SHR-05V-S-B or equivalent) |
| Plug at the other end | 5-pin, 1.5 mm pitch, JST ZHR-5 | 5-pin, 1.0 mm pitch, JST SH type (SHR-05V-S-B or equivalent) |
| Length | 35 mm | 35 mm |

The headers on both boards are Hong Cheng HCZZ0032-5 (LCSC C7433426): right-angle SMD headers that take a JST SH-type plug. Main board `CN3` is a spare I2C header with no cable in the product.

### Cable 1: main board CN1 to SPS30

| Wire | CN1 pin | Main-board net | SPS30 pin | SPS30 signal |
|---|---|---|---|---|
| 1 | 1 | +5V | 1 | VDD, 5 V ± 10 % |
| 2 | 2 | PM_SDA | 2 | SDA |
| 3 | 3 | PM_SCL | 3 | SCL |
| 4 | 4 | GND | 4 | SEL: GND selects I2C |
| 5 | 5 | GND | 5 | GND |

The SPS30 selects I2C only if SEL is at GND before or at power-up (SPS30 datasheet v2.0, p16). The cable ties SEL to GND.

### Cable 2: main board CN2 to touch pad CN1

| Wire | CN2 pin | Main-board net | Touch pad CN1 pin | Touch-pad net |
|---|---|---|---|---|
| 1 | 1 | +3.3V (v2: +3.1V) | 1 | VCC |
| 2 | 2 | SDA | 2 | SDA |
| 3 | 3 | SCL | 3 | SCL |
| 4 | 4 | INT | 4 | INT (CAP1203 alert) |
| 5 | 5 | GND | 5 | GND |

The pins and nets in both tables come from the board files of tag `v2` and branch `v3-reroute`. They agree. The rail only has a different name, because v3 raised it from 3.11 V to 3.31 V.

### Length check against the enclosure

The industrial design's enclosure assembly (GO v2.12, 2026-08-27; not in this repository) models both cables. Each wire end sits 1 mm inside its plug.

| | Cable 1 (SPS30) | Cable 2 (touch pad) |
|---|---|---|
| Modelled wire, end to end | about 23 mm | about 30 mm |
| Free wire between the plugs | about 21 mm | about 28 mm |
| Route | from `CN1` on the main board's F.Cu side, folded through the notch at the bottom of the battery cut-out, to the SPS30 on the B.Cu side | from `CN2` on the F.Cu side, through the battery cut-out, to the touch pad, which the battery holder carries on the B.Cu side |

A 35 mm cable therefore leaves some slack on both routes. The main board in that assembly is v2.0; `CN1` and `CN2` have moved by at most 0.16 mm since then, so the check holds for v2 and v3.

The v2 production cables were bought as "ZH1.5 → SH1.0, 5P, 35 mm" and "SH1.0 → SH1.0, 5P, 35 mm", both as the vendor's 反向 ("reverse") type. Vendors do not all use 同向 / 反向 ("same" / "reverse") the same way. Before ordering from another vendor, check a sample end to end against the pin tables.

## 11. Not specified yet

A complete product spec sheet would also give the following. They need a measurement or a decision, so they are not given here:
- weight of the finished device;
- battery life in each mode;
- operating and storage temperature and humidity range of the device;
- measured accuracy of the finished device after compensation, for each quantity;
- GNSS reception inside the enclosure;
- ingress protection and drop rating;
- radio and safety certifications.

For the operating range, the narrowest part limits are:
- charging: 0 to 45 °C (cell);
- SGP41: −10 to 50 °C, 0 to 90 %RH, non-condensing;
- SPS30: 10 to 40 °C and 20 to 80 %RH recommended (−10 to 60 °C absolute);
- S12: calibrated for 15 to 35 °C, works from −10 to 60 °C.
