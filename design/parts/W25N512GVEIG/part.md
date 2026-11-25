# W25N512GVEIG: 512 Mbit SPI NAND flash (memory module U1)

Winbond W25N512GVxIG/IT, Revision C, 21 November 2018, 74 pages (the PDF's title metadata reads "W25N512GW Datasheet", the 1.8 V part's name): `documents/peripherals/Winbond_W25N512GV_nand-flash_RevC.pdf`, read 2026-11-23. Page numbers are the PDF's. Package code E: 8-pad WSON 8 × 6 mm. LCSC C3024446. The same part as U1 on the GO main board 3.0 (R-01).

Lifecycle: Active on DigiKey (https://www.digikey.com/en/products/detail/winbond-electronics/W25N512GVEIG/12143334) and Arrow (https://www.arrow.com/en/products/w25n512gveig/winbond-electronics), both seen through a web search on 2026-11-23; Winbond's own product page was not found. LCSC stock 14,096, price field 7.90 at ≥ 104 pcs, JLCPCB extended part (jlcsearch, 2026-11-23). Second source: none checked as pin- and command-compatible; the firmware is written for this part.

| Item | Value | Page |
|---|---|---|
| Supply, operating | VCC 2.7 to 3.6 V | 60 (§9.2) |
| Supply, absolute maximum | printed as −0.6 to +2.5 V, below its own operating range: looks copied from the 1.8 V part (open question 5 of the requirements) | 60 (§9.1) |
| Pin voltage, absolute maximum | −0.6 V to VCC + 0.4 V | 60 |
| ESD | ±2000 V HBM | 60 |
| Current | standby 10 µA typ / 50 µA max; deep power-down 1 / 10 µA; read, program, erase 25 mA typ / 35 mA max each | 62 |
| Input levels | VIL ≤ 0.3 × VCC, VIH ≥ 0.7 × VCC | 62 |
| Output levels | VOL ≤ 0.4 V at IOL 2.1 mA; VOH ≥ 2.4 V at IOH −400 µA | 62 |
| Clock | up to 166 MHz for every instruction except Read Data | 64 |
| /CS at power-up | must track VCC at power-up and power-down; "if needed, a pull-up resistor on the /CS pin can be used" | 11 |
| /WP | with WP-E = 1, /WP low makes the whole device read-only; in quad SPI it is IO2 | 11 |
| /HOLD | low while /CS is low pauses the device; IO3 in quad SPI | 11 |
| Exposed pad | "not connected to any internal electrical signals. It can be left floating or connected to the device ground (GND pin). Avoid placement of exposed PCB vias under the pad." Printed under the 6 × 5 mm package (§11.1); the 8 × 6 mm page (§11.2) has no note of its own, and the same is taken to hold | 68, 69 |
| Package | WSON 8 × 6 mm: A 0.70 / 0.75 / 0.80 mm, D 8.00, E 6.00, exposed pad D2 3.40 × E2 4.30, pitch 1.27, L 0.50 | 69 |
| JEDEC ID | 9Fh + 8 dummy clocks returns EFh, AAh, 20h | 30 (§8.2.2) |

## Required external parts

The datasheet asks only for the /CS pull-up (p11). Decoupling and the /WP, /HOLD levels follow the main board, where U1 runs in the field circuit of v3 (R-12): 0.1 µF and 1 µF at VCC, 100 kΩ from /CS, /WP and /HOLD to VCC. /WP and /HOLD are not driven by the main board (standard SPI only, R-05), so they need a defined high level: with a low /HOLD the device ignores CLK and DI.

## Pins

`pins.csv`, from page 8 (pad description, WSON 8 × 6) and page 68 (exposed pad). Symbol `easyeda2kicad-oaf:W25N512GVEIG` (the main board's), copied into `libraries/airgradient-go-memory/airgradient-go-memory.kicad_sym` with its pin types set from `pins.csv`; pin 9 is the exposed pad, named GND in the symbol and tied to GND. Footprint `easyeda2kicad-oaf:WSON-8_L8.0-W6.0-P1.27-TL-1`: pads 1 to 8 at 1.27 mm pitch, pad 9 3.40 × 4.30 mm, the datasheet's D2 × E2.

## Verification (opened the PDF)

1. p8: "1 /CS I Chip Select Input", "4 GND Ground", "8 VCC Power Supply".
2. p60: §9.2 "Supply Voltage VCC 2.7 3.6 V".
3. p62: "Output High Voltage VOH IOH = –400µA 2.4 V".
