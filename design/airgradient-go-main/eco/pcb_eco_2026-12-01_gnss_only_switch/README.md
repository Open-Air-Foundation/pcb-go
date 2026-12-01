# PCB ECO 2026-12-01: only the GNSS behind the load switch

The board follows the schematic changes of 2026-12-01. Start board 8c3e6696 (commit af8f694), result 842d8600.
Every step ran on a copy in a folder with the project files, then the board was copied back.

| Step | Script / plan | What it does |
|---|---|---|
| 1 | `step1_nets.py BOARD` | JP1-JP4 and JP6 turn 180 degrees about pad 2, so pad 1 (the bridged side) lands on the +3.3V copper and pad 3 on VDD_SW; the copper stays. Net-(U16-EN) becomes /S12_EN, copper included, and U17 pad 10 (P7) joins it. U18 pad 2 becomes /GNSS/GNSS_TXD, pad 3 Net-(D9-A); the MCU_RX/MCU_TX pieces on those pads go. Done in one session so no pad is saved on copper of another net. |
| 2 | `pcb_import.py` (pcb-design skill) | Adds D9, R79, R80, U27, C91; U9 takes TPS7A0233PDQNR and C2860046. |
| 3 | `place.py BOARD place_u18.json` | D9, R79, U27, C91 on the bottom, under U18's west pad row (x 140.3-143.3). |
| 4 | `plan_u18.py` -> `plan_u18.json`, `hand.py apply` | U18 pad 2 goes east and north on F.Cu to a via in the strip above pad 1; pad 3 goes west between C45 and the pad row to a via. MCU_RX ends in a via above LED3, MCU_TX drops to a via at (143.4, 63.55). U27 takes VDD_GPS from a via on the In3 VDD_GPS track. U18 pad 1's GND via moved from (140.262, 61.04) to (140.9, 60.3): it stood where U27's A line runs, and the new via serves U27's GND too. |
| 5 | `silk_fix.py BOARD 141.75,69.95,0 143.0,67.6,90` | The jumpers' reference texts back where they stood before the turn; C65's and C68's labels off R79 and D9. |
| 6 | `plan_s12a.json` | U17 pad 10 leaves on F.Cu to a via. EXP_INT (pad 11) moved 0.06-0.29 mm east to make the room. An in-pad via was tried first: it lands on the ePaper D/C line on In3. |
| 7 | `route2.py`, `path2plan.py` -> `plan_s12b.json` | S12_EN to U16 pad 5: B.Cu 45 mm, In3 13.7 mm, two vias, every bend 45 degrees. route2.py: a cost-map pass for the corridor, then A* with 45-degree turns inside it, margin 0.03 mm over the board's clearances. |
| 8 | `plan_s12c.json` | The pad-10 via moved to (110.6, 101.15): at (110.79, 100.95) the GND and +3.3V planes kept a 0.061 mm neck between its clearance and EXP_INT's via. |
| 9 | `place.py BOARD place_r80.json`, `plan_r80.json` | R80 beside C90, between C90's VDD_SW via and the GND via at (154.812, 113.29). U25's label moved to (155.0, 111.2). |

Checks on 842d8600, against 8c3e6696:
- DRC (refilled, with the project): 112 -> 112, the same items; unconnected 0 -> 0; schematic parity 17 -> 0.
- Netlist against pads: no difference (TP1-TP17 are schematic-only).
- `angles.py`: all counts 0, as before. `check_bends.py`: the same findings as before. `pad_centres.py --dry`: nothing to move.
- Zone fills: GND (In1, In4) and +3.3V (In2) one piece each, as before, 3.7-3.9 mm2 less; VDD_SW (In3) 3 pieces as before, 11.7 mm2 less (the S12_EN In3 run).
- Power-path solver (load model with JP1-JP4 on +3.3V): every row the same except VDD_SW U25 to JP5, 61.0 -> 61.4 mOhm.
