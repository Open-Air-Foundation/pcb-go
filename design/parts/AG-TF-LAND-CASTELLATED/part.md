# TF-CARD-XG8P_Land_Castellated: the memory module's joint to the GO main board (module J1)

Not a bought part: plated half-holes on the module's edges over TF1's land on the GO main board. Footprint `airgradient-go-memory:TF-CARD-XG8P_Land_Castellated`, written by `design/airgradient-go-memory/footprints/make_land.py`; symbol `airgradient-go-memory:TF_LAND_CASTELLATED` (TF1's symbol `easyeda2kicad-oaf:TF-CARDXG8PH1.5` copied, pins 1 and 8 taken off (no half-holes there), pins typed passive). Made 2026-11-23.

## The land it sits on

TF1 on the main board: `easyeda2kicad-oaf:TF-SMD_TF-CARD-XG8P-H1.5` (LCSC C7529392), at (145.32, 123.79), rotation 0, on branch `v3-fixed-parts`. From its footprint, relative to its origin:

| Pad | Name | Position (mm) | Size (mm) |
|---|---|---|---|
| 1 to 8 | DAT2, CD/DAT3, CMD, VDD, CLK, VSS, DAT0, DAT1 | x +3.2, +2.1, +1.0, −0.1, −1.2, −2.3, −3.4, −4.5; y +1.55 | 0.80 × 1.50 |
| 9, 12 | GND shield, upper | (−6.88, −4.15), (+6.88, −4.15) | 1.45 × 2.00 |
| 10, 11 | GND shield, lower | (−6.88, +4.15), (+6.87, +4.15) | 1.45 × 2.00 |

Outline (silk): x −7.50 to +7.37, y −8.06 to +5.89.

## The module's pads

Seen from the top, at the land's coordinates, so the module goes on with TF1's origin and rotation. The board is a U (Tanapat's sketch of 2026-11-23): the body over the land's upper half, the bottom edge along the signal pad row, and two legs down the sides to the lower shield tabs. The area between the legs, over and below the pad row, stays open.

| Pads | Edge | Pad | Drill | Check |
|---|---|---|---|---|
| 2 to 7 | bottom edge at y +1.55, through the pad centres | 0.90 × 1.80 mm (annular ring 0.15 mm; 0.20 mm between pads) | 0.60 mm | holes 0.50 mm apart at 1.10 mm pitch (DFM-12: hole ≥ 0.50, ≥ 0.50 apart) |
| 9, 10, 11, 12 | side edges at x ∓6.88, through the tab centres; 10 and 11 on the legs | 1.80 × 1.40 mm | 0.80 mm | |
| 1, 8 | none: DAT2 and DAT1 are not connected on the module (R-05) | | | |

Outline: x −6.88 to +6.88, y −8.06 to +5.60 (13.76 × 13.66 mm, above DFM-12's 10 × 10 mm); legs' inner edges at x −5.2 and +5.3; every corner rounded 0.5 mm (Tanapat's Edge.Cuts, 2026-11-23). The footprint's F.Fab outline is drawn from the board's Edge.Cuts (`footprints/outline_export.py` → `outline.json`).

DFM-12's 1 mm from a castellated hole to any other edge:

| Edge | Nearest holes | Distance |
|---|---|---|
| left leg, inner edge x −5.2 | pad 7 (edge of hole x −3.7) / tab 10 (x −6.48) | 1.50 / 1.28 mm |
| right leg, inner edge x +5.3 | pad 2 (x +2.4) / tab 11 (x +6.48) | 2.90 / 1.18 mm |
| legs' bottom y +5.6 | tabs 10, 11 (y +4.55) | 1.05 mm |

Pad 8 (x −4.5) gets no half-hole for that reason: its hole would stand 0.4 mm from the left leg.

Each joint has a half-hole wall that an iron reaches from the top, and a bottom pad that lies on the inner half of the land's pad for reflow (requirements, open question 3). The land's outer halves stay uncovered, so the fillet can be seen.

## Gaps

- **Reflow and TF1's pads 1 and 8:** the module's edge covers half of each with solder mask and no pad. Solder paste printed there by TF1's footprint would ball. Leave them out of the main board's paste in the main-board ECO.
- **Corners near the lower tabs:** with the legs' outer bottom corners rounded 0.5 mm, the side edge starts to curve 0.55 mm below the edge of tab 10's and tab 11's holes (it was 1.05 mm to the square corner). DFM-12's 1 mm is read here as to another edge; ask JLCPCB if they count the corner curve.
- **JLCPCB's castellation rules** are read from the pcb-layout-rules summary (DFM-12), not from JLCPCB's page today.
