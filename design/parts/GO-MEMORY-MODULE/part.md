# GO_Memory_Module: the GO memory module as one part of the main board

The castellated module of `PCB/airgradient-go-memory` (W25N512GV, C1, C2, R1–R3; requirements `design/airgradient-go-memory/requirements.md`), made 2026-11-23, for the main board to place in TF1's spot. Not on LCSC: built from that project and soldered on by hand or in reflow (requirements, open question 3).

| Item | Value | Source |
|---|---|---|
| Symbol | `airgradient-go-memory:GO_Memory_Module`, reference U: /CS, CLK, DI on the left, DO on the right, VDD on top, GND (pad 6 with tabs 9–12 stacked) at the bottom | this folder's `pins.csv` |
| Footprint | `airgradient-go-memory:GO_Memory_Module_Land`, written by `design/airgradient-go-memory/footprints/make_module_fp.py`: TF1's land (origin and pads of `easyeda2kicad-oaf:TF-SMD_TF-CARD-XG8P-H1.5`) less pads 1 and 8; pads 2–7 0.80 × 1.50 mm, tabs 1.45 × 2.00 mm; the module's U outline on F.Fab (from the module board's Edge.Cuts, `footprints/outline.json`), its top edge with the 0.5 mm corners and side edges on silk, a dot at the corner over pad 9, courtyard 15.72 × 13.91 mm | TF1's footprint; module outline R-08 |
| 3D model | `libraries/airgradient-go-memory/airgradient-go-memory.3dshapes/GO_Memory_Module.step`: the module board exported with `kicad-cli pcb export step --subst-models --include-pads --include-silkscreen --include-soldermask --user-origin 106.88x108.06mm` (J1's origin), no offset needed | checked 2026-11-23 on a scratch board: model x ±6.88, y −8.06 to +5.60 around the footprint origin, bottom on the board, top 1.53 mm above it |
| Supply | +3.3V, 2.7–3.6 V, ≤ 35 mA, standby ≤ 56 µA | R-02, R-03 |
| Signals | SPI mode 0/3; /CS pulled up 100 kΩ, /WP and /HOLD held high, all on the module | R-04, R-05, R-12 |
| Pin map onto TF1's pads | 2 /CS (DAT3), 3 DI (CMD), 4 VDD, 5 CLK, 6 GND (VSS), 7 DO (DAT0), 9–12 GND (shield tabs) | R-05 |

Whenever the module's board changes: export the STEP again (same command), and after an Edge.Cuts change run `footprints/outline_export.py`, then `make_land.py` and `make_module_fp.py`.

`pin_check`: 10 pins, 0 errors, 0 warnings against the footprint.
