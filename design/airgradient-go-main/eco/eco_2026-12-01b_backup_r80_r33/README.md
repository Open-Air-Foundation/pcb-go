# ECO 2026-12-01 (b): GNSS backup from +3.3V, R80 10K, R33 100K to GND

The three decisions on the re-run of 2026-12-01 (simulation README, section "Decided 2026-12-01").
Start: root schematic abdac7e8, board 842d8600 (pcb_eco_2026-12-01_gnss_only_switch). Result: root schematic 7d8801c6, board 25e1d57f.
Every step ran on a copy of the project folder, then the files were copied back.

| Step | Script / plan | What it does |
|---|---|---|
| 1 | `sch_edit.py` (in the project folder copy) | Root sheet: the "ALWAYS-ON 3.3 V" frame loses U9, C35, C29, TP7 and their symbols and becomes "GNSS BACKUP SUPPLY" with a note; the VDD_BAK symbols on the GNSS and CO sheets become +3.3V, so U18 V_BCKP, C64 and the CO AFE join +3.3V. Pack+ keeps its global name: its only power symbol stood in that frame and now flags the Pack+ wire end at (153.67, 128.27). R80 51K -> 10K (fields of R77). R33 1M to +3.3V -> 100K to GND (fields of R76), turned to 0 degrees so pin 1 stays on EN_SW as on the board. Notes at U25 and C90 updated. |
| 2 | `pcb_step1.py BOARD` | U9, C35, C29 out with the Pack+ branch, the GND stubs and vias and the VDD_BAK stubs that only served them; every VDD_BAK item becomes +3.3V (107 items); R33 pad 2 to GND; R33 and R80 take the values and fields of R76 and R77. |
| 3 | `plan_r33.json` with `layout/tools/hand/hand.py check|apply` | R33 pad 2 to the GND via beside R25 (111.862, 105.39); R37 pad 2 (not fitted, +3.3V) gets a 0.3/0.15 via at (113.162, 105.95). |
| - | `probe.py` (beside the power-path solver of `Reports/.../pp`, after `dump.py`) | +3.3V solved with every load at its peak and a 0 A probe at U18 pad 6: plane at U18 1.51 mV below U25 pad 4, so V_BCKP - VDD_GPS = +1.7 to +2.6 mV at 21 mA (review REV-38, REV-39). |

Checks on 25e1d57f against 842d8600 (refilled, with the project):
- ERC 243 -> 237: only U9's and TP7's items and "U18 V_BCKP not driven" went; no new item.
- DRC 112 -> 112, the same items; unconnected 0; schematic parity 0. Netlist against pads: no difference.
- Planes: GND In1/In4 and +3.3V In2 one piece each (In2 +26.4 mm2, the VDD_BAK cut-outs gone); VDD_SW In3 3 pieces as before.
- `angles.py`, `pad_centres.py --dry`, `check_bends.py`: the same results as before.

Outputs made again afterwards (requirements.md, GNSS-only load switch ECO section): `BOM.csv` with the project's BOM settings, and `production/Airgradient-GO_3.1*` with the pcb-design skill's `pcb_fab.py`.
