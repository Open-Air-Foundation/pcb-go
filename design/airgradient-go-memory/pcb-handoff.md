# GO memory module: PCB handoff

Schematic `PCB/airgradient-go-memory/airgradient-go-memory.kicad_sch`, block MEMORY, 2026-11-23: lint 0, ERC 0, `net_diff --strict` 0 over 29 pins, assertions 0 FAIL (BRD-04 and MEM-21 accepted as warnings, 4 review rows open: requirements §10). Requirements: `requirements.md`.

## Board

| Item | Value | Source |
|---|---|---|
| Stack-up | 2 layers, 0.8 mm, JLCPCB | R-09 |
| Outline | a U, x −6.88 to +6.88, y −8.06 to +5.60 around J1's origin; bottom edge y +1.55 between the legs' inner edges x −5.2 and +5.3; inner corners 0.5 mm radius | R-08; `design/parts/AG-TF-LAND-CASTELLATED/part.md` |
| Joint | J1 `airgradient-go-memory:TF-CARD-XG8P_Land_Castellated` at the board origin, rotation 0: the outline's edges run through the pad centres. Half-holes are plated; KiCad's castellated pad property exempts them from the edge-clearance check | R-07; DFM-12 |
| Parts | top side only; the bottom is flat, covered by solder mask, with no copper but the half-hole pads and the GND pour | R-10 |
| Height | nothing on top taller than U1 (0.80 mm max) | R-11 |
| Assembly | JLCPCB PCBA: a panel with rails and fiducials (the board is 13.8 × 13.7 mm) | R-10 |

## Nets with layout constraints

| Net / part | Constraint | Rule |
|---|---|---|
| +3.3V at U1 pin 8 | C1 (0.1 µF) closest to pin 8, C2 (1 µF) next; their GND pads into the GND pour by the shortest path | PWR-31 / GEN-01..03 (`jlcpcb-dfm.md`) |
| U1 exposed pad (pin 9, GND) | tied to GND; no exposed via under it: tented or filled vias only, or none | W25N512GV p68 |
| NAND_CLK, NAND_DI, NAND_DO, NAND_CS | short and direct from J1 to U1, each ≤ about 10 mm; CLK not beside another signal for long; over a continuous GND on the bottom layer | HS-10..53 (`high-speed.md`, SPI) |
| GND | pour on both layers, stitched; J1 pads 6, 9, 10, 11, 12 and U1 pins 4, 9 in it | GEN rules |
| J1 pads 1 and 8 | not on the module (no half-hole); keep copper of the module's bottom away from TF1's pads 1 and 8 under its edge | part.md, AG-TF-LAND-CASTELLATED |
| Silkscreen | a pin-1 / orientation mark that matches TF1's outline on the main board, so the module cannot go on turned | — |

None of the other classes apply: no switch node, feedback divider, antenna, USB, crystal, current sense or sensor on this board.
