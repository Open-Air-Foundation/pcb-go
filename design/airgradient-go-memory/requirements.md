# AirGradient GO: memory module requirements

Status: approved 2026-11-23 by Tanapat ("ความสูงพอ บัดกรีมือกับโรงงานหรือเข้า re-flow ทำต่อได้เลย")

A small board with the GO's NAND flash and its passives. It is soldered onto the GO main board 3.0 by castellated half-holes on TF1's land, so the main board loses the memory parts. Written from the main board on branch `v3-fixed-parts` at c283c07 (uncommitted work on top).

Each row has an ID that later steps cite. "Datasheet" means `documents/peripherals/Winbond_W25N512GV_nand-flash_RevC.pdf`; page numbers are the PDF's.

## 1. Context

- **What it does:** holds the 512 Mbit SPI NAND that is U1 on the main board now, with its decoupling and pull-ups. It is a part of the main board, not a product of its own.
- **Why:** fewer parts on the main board (Tanapat, 2026-11-23). The six fitted parts U1, C15, C19, R2, R3, R14 move here, and the unfitted alternatives around them (U2, TF1's passives) can go; that main-board change is a separate ECO (section 10).
- **Who handles it:** assembled by JLCPCB, then soldered onto the main board by hand or by reflow. It sits on the main board's top side inside the enclosure.
- **Volume and cost:** as the GO main board. Cost ceiling: open.
- **Borrows from:** the main board's memory circuit (U1 and its passives, unchanged values) and `PCB/scd4x-module`, the house example of a castellated module (pads `pad_prop_castellated`, PTH on the board edge).

## 2. Requirements

| ID | Requirement | Value / limit | Why / source |
|---|---|---|---|
| R-01 | Memory | Winbond W25N512GVEIG, 512 Mbit SPI NAND, WSON-8 8 × 6 mm, LCSC C3024446 | the part fitted as U1 now; the firmware drives it (Tanapat's choice, 2026-11-23) |
| R-02 | Supply | +3.3V of the main board, 3.31 V nominal, through TF1 pad 4 (VDD); the NAND needs 2.7–3.6 V | main board R-V3-13; datasheet §9.2 p60 |
| R-03 | Supply current | standby ≤ 56 µA worst case: ICC1 50 µA plus 6 µA of pin leakage through R1 to R3 (about 10 µA typical); read / program / erase ≤ 35 mA. Restated 2026-11-23 after review finding F3 (Tanapat) | datasheet §9.4 p62 (ICC1, ICC3–5 max; ILI, ILO ±2 µA) |
| R-04 | Interface | SPI on the main board's NAND bus (ESP32-C5 IO23 SCLK, IO25 MOSI, IO24 MISO through R64/R66/R67 33 Ω, shared with the e-paper) and a chip select | main board netlist |
| R-05 | Pin map on TF1's land | microSD SPI mode: /CS → DAT3 (pad 2), DI → CMD (pad 3), CLK → CLK (pad 5), DO → DAT0 (pad 7), VCC → VDD (pad 4), GND → pad 6 and tabs 9–12; DAT1 (pad 8) and DAT2 (pad 1) not connected and without half-holes on the module. A microSD socket stays a drop-in on the same land | Tanapat's choice, 2026-11-23 |
| R-06 | Land on the main board | TF1's footprint, unchanged: `easyeda2kicad-oaf:TF-SMD_TF-CARD-XG8P-H1.5` (LCSC C7529392). Signal pads 0.80 × 1.50 mm at 1.10 mm pitch, 1.55 mm below the footprint origin; GND tabs 1.45 × 2.00 mm at (±6.88, ±4.15) mm | main board footprint |
| R-07 | Joint | castellated half-holes over signal pads 2 to 7 (drill 0.60 mm) and over TF1's four GND tabs 9 to 12 (drill 0.80 mm); DFM-12: hole ≥ 0.50 mm, ≥ 0.50 mm apart, ≥ 1 mm from other edges (`design/parts/AG-TF-LAND-CASTELLATED/part.md`) | Tanapat's choice, 2026-11-23; pcb-layout-rules DFM-12 |
| R-08 | Outline | a U: x −6.88 to +6.88, y −8.06 to +5.60 from TF1's origin (13.76 × 13.66 mm), inside TF1's outline; the bottom edge on the signal pad row between two legs that reach the lower GND tabs, so the area over and below the pads stays open; every corner rounded 0.5 mm (Tanapat's Edge.Cuts of 2026-11-23) | Tanapat's sketches of 2026-11-23 |
| R-09 | PCB | 2 layers, 0.8 mm, JLCPCB, castellated holes | Tanapat's choice, 2026-11-23; DFM-12 needs ≥ 0.6 mm |
| R-10 | Assembly | JLCPCB PCBA, parts on the top side only; the bottom is flat and covered by mask except the castellations | it lies on the main board |
| R-11 | Height above the main board | board 0.8 mm + NAND ≤ 0.80 mm ≈ 1.6 mm; a TF1 socket is 1.5 mm | datasheet §11.2 p69 (A max); TF1 value "H1.5"; see open question 1 |
| R-12 | Passives | as on the main board: 0.1 µF + 1 µF at VCC (C15, C19); 100 kΩ pull-ups on /CS, /WP, /HOLD (R3, R2, R14) | main board values in the field; datasheet p11 suggests the /CS pull-up |

## 3. External interfaces

| ID | Interface | Connector | Signals | Protection |
|---|---|---|---|---|
| X-01 | Main board | castellated half-holes on TF1's land (R-05 to R-07) | /CS, DI, DO, CLK, +3.3V, GND | none on the module: it is inside the enclosure and soldered in place |

## 4. IC-to-IC interfaces

| ID | Link | Driver · rail | Receiver · rail | Notes | Assertion IDs |
|---|---|---|---|---|---|
| IF-01 | SPI SCLK, MOSI, /CS | ESP32-C5-MINI-1 (main board U4) · +3.3V | W25N512GV · +3.3V | 33 Ω series on the main board; /CS pulled up 100 kΩ on the module | BRD-02, BRD-03 |
| IF-02 | SPI MISO | W25N512GV · +3.3V | ESP32-C5-MINI-1 · +3.3V | 33 Ω series on the main board | BRD-04, BRD-05 |

## 5. Power tree and current budget

| Rail | From | Regulator type | Loads | I typ | I peak | Regulator limit | Margin |
|---|---|---|---|---|---|---|---|
| +3.3V | main board TPS63802 (U8) | buck-boost, on the main board | W25N512GV | 10 µA standby | 35 mA | in the main board's +3.3V budget as "NAND program 0.040 A" | none needed here |

## 6. Blocks and draw order

| Order | Block (frame title) | Contents | Depends on | Key part |
|---|---|---|---|---|
| 1 | MEMORY | W25N512GV, 2 capacitors, 3 pull-ups, the castellated connection to the main board | — | W25N512GVEIG |

## 7. MCU pin budget

No MCU on this board. The main board's pins stay as they are: IO7 (/NAND CS), IO23, IO24, IO25. Which main-board net goes to TF1's DAT3 is part of the main-board ECO.

## 8. Reuse candidates

| Block | Source board / rev | Status in the field | Known issues |
|---|---|---|---|
| MEMORY | GO main board 3.0, U1 and its passives | same circuit as in v3 | none known |
| Castellated pads | `PCB/scd4x-module` | built | pads 1.6 × 1.5 mm, drill 0.75 mm, on the outer edge |

## 9. Bring-up and test

No test points: every signal reaches a castellated pad, which is the probe point before the module is soldered down. Check: read the JEDEC ID (instruction 9Fh plus 8 dummy clocks returns EFh AAh 20h, datasheet §8.2.2 p30) from the main board.

## 10. Open questions

1. **Height:** closed 2026-11-23: there is room in the enclosure (Tanapat).
2. **Outline:** closed 2026-11-23: a U with legs to the lower tabs (Tanapat's second sketch). Pads 1 and 8 get no half-hole, which keeps DFM-12's 1 mm at the legs.
3. **Soldering the module onto the main board:** closed 2026-11-23: by hand, or by the factory in reflow (Tanapat). The joint must take both: castellations that a soldering iron reaches from the top, and bottom pads that reflow wets.
4. **Main-board ECO, after this board:** take off U1, U2, C14, C15, C18, C19, R2, R14. From the MEMORY review (`assertions/memory.review.md`, 2026-11-23):
   - **F1, blocks bring-up:** today TF1's DAT3 goes through R53 (22R, not fitted) to `/SD_CS` on U17 P6, and CMD, CLK, DAT0 through R52, R51, R50 (not fitted). The module would get power and nothing else. Join DAT3 to `/NAND CS` (U4 IO7) and fit R50 to R53 (22R or 0R).
   - **F10:** IO7 is a strapping pin that "cannot be in a high impedance state" (ESP32-C5-MINI-1 v1.4 §4.4 p19). The module's R1 holds it high; keep a pull-up on `/NAND CS` on the main board too (R3 or R55), so a microSD socket on the land leaves it defined.
   - **F7:** keep R64 and R66 at 33 Ω: with 0 Ω and about 80 mm of trace the edges ring ±2 V past the NAND's absolute maximum (bench `memory_spi_edge.cir`).
   - **F9:** move the NAND's 40 mA in `pp_run.py` from U1 pin 8 to TF1 pin 4.
   - Leave TF1's pads 1 and 8 out of the paste layer (the module's edge covers half of each).
5. **Datasheet:** Rev C lists the absolute maximum VCC as −0.6 to +2.5 V (§9.1 p60), below its own operating range of 2.7–3.6 V (§9.2 p60). It looks copied from the 1.8 V part. U1 already runs at 3.31 V; noted, not acted on.
6. **BRD-04 accepted (Tanapat, 2026-11-23):** the NAND's VOH minimum of 2.4 V is specified at IOH −400 µA (datasheet p62) and falls up to 0.2 V under the ESP32's VIH of 0.75 × VDD (module datasheet p32). The ESP32 input draws at most 50 nA, so the real high level sits near VCC; the same U1 circuit runs on the main board. `severity: warn` in `assertions/board.json`.
7. **Firmware (Tanapat, 2026-11-23, review F8):** the NAND's standby current holds only with CLK and DI at GND or VCC (datasheet p62). IO23 and IO25 have no pull at reset, so the firmware must hold them at a level in sleep. No part is added.
