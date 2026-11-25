# New layout of GO main 3.0: intake (branch `v3-fixed-parts`, 2026-11-20)

Why a new layout: Tanapat, 2026-11-20, after the electrical check of the whole board and Xin's review in
AGFW-878: the board of `v3-reroute` (f7fcb4b) is the v2 placement with ten ECOs on top. He had the board
stripped to the parts the enclosure fixes (2b22412) and asked for a new layout of everything else.

## 1. Outline
The outline of v2/v3, unchanged (63.00 x 88.39 mm with the cell cut-out and the sensor tab). Answer: Tanapat
(the strip kept it). The two screw holes, the enclosure reference and the SPS30 body footprint stay as they are.

## 2. Copper layers
Six, JLC06081H-2116, 0.8 mm, as R-V3-41 chose on 2026-11-18. Default: nobody asked to change it, and the
switched rail still wants a layer of its own.

## 3. Who places what
- Fixed where they stand (Tanapat, 2026-11-20, his list for the strip): U16 (S12), BT1, FPC1, CN1, CN2, SW1,
  SW2, USB1, U12 (SHT4x), U4 (ESP32-C5 module).
- Also back at their old places (Tanapat, 2026-11-20, asked which other parts are bound): LED1 to LED4, the
  places of R-V3-28/R-V3-32: (106.20, 71.90), (119.40, 60.92), (144.50, 60.92), (158.80, 71.90), bottom side.
- Free, although `design/requirements.md` "PCB constraints" once listed them: U10 (SGP41), U11 (CO sensor
  footprint), NTC1, NTC2, the GNSS antenna AE1 with U18, CN3. He did not choose them when asked.
- Everything else: Claude places and routes, gate by gate (floorplan, placement, routing). Tanapat's choice of
  three (Claude all / he places in KiCad / shared).

## 4. Schematic changes folded in before the layout
Tanapat chose two of four offered (2026-11-20): the diode across the buzzer (R-V3-44, D6) and the N-FET between
QON and IO5 (R-V3-45, Q7 with R78). Not chosen: S12 EN to the expander, and no change at all.
`eco/sch_eco_2026-11-20_buzzer_diode_qon_shift.py`, intent `connections/buzzer_qon.csv`.

## 5. Other build options
Thickness 0.8 mm, parts on both sides, test points in the schematic only, ENIG or OSP (six layers at JLCPCB):
all as on `v3-reroute`. Default.

## Floorplan gate (2026-11-20)
Tanapat, shown the block areas and asked two things, answered "do it": the charger beside USB1 and CN1 in the
place of TF1 (microSD socket) and U2 (second flash), which would leave the board; the BMS plus side in the right
column below the BAT+ contact; thermistors north of the minus pad; CO read-out west of U11's pads.

Later the same day, seeing the placed board, he asked whether TF1 and U2 had been forgotten and, told that TF1
fits only where the charger then stood, said: put both on the board. So TF1, U2 and their eleven unfitted parts
are on the board at their old places, and the charger stands where it stood on v3-reroute. VBUS is as long as
before (about 70 mm on an inner layer): to be made wide when it is routed. Only the 16 test points are
schematic-only (R-V3-46, `eco/sch_eco_2026-11-20_tp_off_board.py`).

## Placement (`plan.py`, `new_layout_build.sh`, 2026-11-20)
232 parts: 167 where they stood on v3-reroute, 62 moved or turned, 3 new (D6, Q7, R78).
- BMS plus side (R8, Q3, U3 and 17 passives) in the right column: R8 10.6 mm from the BAT+ contact (81 mm of
  track before). Pack+ from Q3 to the charger is about 36 mm now (4 mm before).
- The DC/DC converter and the load switch 2.3 mm further south: the battery holder has a rim above the board
  down to y 93.0 (read from its model), so the BMS block starts at y 93.6.
- CN3 beside CN2 in the top-left corner with its mouth at the top edge. Not at the right edge, as first shown:
  there the edge belongs to the enclosure (`enclosure-br`) and to the DC/DC converter.
- NTC1 and NTC2 north of the minus pad on the bottom side, 6.2 mm from F2.
- Nothing stands between CN1's mouth and the tab of the cell cut-out: the SPS30's cable runs there (Tanapat,
  2026-11-20, drawn on the 3D view after the first placement had the CO read-out's ADC there; rule area
  `cn1-cable`, rule NL-05). R74, R75 and the unfitted C23, which v3-reroute had in that area, moved out too.
  A second rule area, `cn2-plug`, keeps the place before CN2's mouth free (NL-06; not asked for).
- The CO read-out (not fitted): U22 with R69, C77, C76 and R70 at U11's pads (through-hole: nothing stands
  on them on the top side either); its ADC U23 with the dividers and the regulator U24 in the right column
  below the load switch, 22 mm from U22.
- The display's boost converter is where it was, 2 mm from U18. The strip west of it (between the notch and
  the cell cut-out, over the FPC socket) is 6.5 mm high: moving it there is a new layout of that converter.
- JP2 (SHT4x) and JP5 (GNSS) are not beside their parts (rule LS-07 says why). JP3 is 8 mm from U13 (12
  before), JP7 2 mm from U17, JP6 at CN3.
- Every part that v3-reroute had carries the footprint it had there (`silk_carry_over.py`): labels of 0.5 mm,
  trimmed outlines, seated 3D models. Labels that met something were set again (`silk_fix.py`): 212 of 232
  show, 20 are hidden on silkscreen and stay on the Fab layer.
- The two logos and the board's name moved from the top-left corner to where the BMS stood.

## Re-layout C (2026-11-24)

After R-V3-47 took U1, U2, TF1 and 13 passives off the board, the memory module U26 stood on TF1's land, its GND tab 0.013 mm
from C38's GND pad. Offered A (turn C38), B (swap U26 and the DC/DC) and C (place again, dropping the routing), Tanapat chose C,
then "ทำเลย" on this floorplan:
- A placement search (`relayout_2026-11-24_plan.py`, rigid blocks on a 0.05 mm raster, GAP 0.25, EDGE 0.3, the holder's rim)
  found no other free place for U26 unless blocks move. The charger (U5 and 21 parts, turned a quarter clockwise) went next to
  USB1 and F1, into TF1's old area, as the 2026-11-20 floorplan gate had first approved; U26 went into the charger's old place,
  pads facing U4's SPI pins. The expander group moved 5.9 mm west and turned half, Q6 8.9 mm to (109.2, 100.7) beside U7, the
  series resistors R63 to R67 next to U4's SPI pins. The DC/DC block stays where it is (the plan's 0.05 mm raster shift of it
  was dropped from `relayout_2026-11-24_moves_blocks.json`).
- Straight-line distances before -> after: VBUS F1 to U5 46.6 -> 11.4 mm, Pack+ U5 to Q3 34.7 -> 16.4, the four SPI lines
  U4 to U26 105.5 -> 36.9, SYS U5 to U19 14.7 -> 21.7, U5's GND to NT1 5.8 -> 41.9, +3.3V U8 to U4 21.9 (same).
- Then (`relayout_2026-11-24_plan_small.py`): NT1 and R68 to the top beside Q6 (the bottom there is the SPS30's); U26's socket
  parts (not fitted) C71, C42, R3, R54, R58 on the top at the nearest free spots, 5 to 8.6 mm from their pads (GEN-01's 2 mm
  for C71/C42 is not met: socket option only). Labels of the moved parts set again with `pcb_silk.py --keep` (the others kept);
  19 of them hidden on silk, no IC among them.
- All copper deleted (233 tracks and vias, 24 zones, the work of layout steps 7 to 11) but the GND planes GND-GND and GND-GND2,
  refilled. Board 46ea37c5 (before: cc50d8ae, copy in `Reports/GO-v3-new-layout-2026-11-21/relayout-c-2026-11-24/`).
- Checks: pad nets unchanged (820 pads), locked parts unchanged, parity 0, DRC 114 -> 114 (C38/U26 courtyard gone; one more
  connection_width at the GND-GND plane's corner, the kind step 6 already had), pcb_check placement unchanged (26 PASS, LS-01
  FAIL as before), 569 ratsnest lines to route.

## Routing after re-layout C (2026-11-24)

Tanapat: "วาด layout เลย เริ่มจาก GND, bms power, charger power, dcdc power". Each step on a copy, checked, then installed
together: board 1f50d3f4 (from 46ea37c5). Copper kept or moved from the board before re-layout C (cc50d8ae, in
`Reports/GO-v3-new-layout-2026-11-21/relayout-c-2026-11-24/`) and, for the DC/DC, from the routed board ccd19ab5.
1. GND: the two planes of step 6 (In1 GND-GND, In4 GND-GND2), kept and refilled: one piece each, 3085 and 3104 mm2.
2. BMS power (`relayout_2026-11-24_route_bms.py`): BAT+, BT1-, BAT+_RS and Pack+ at Q3, the gauge's copper at U3 kept (those
   parts did not move). New at Q6: R68 moved under Q6 (gate ball B1 straight down to its pad 1); CELL- on In2 from F2 along
   the north edge of U4's antenna keep-out (x < 106.77, y > 96.23, every layer) down to Q6, five vias, F.Cu zones at balls A1
   and C1; BAT- in an F.Cu zone to NT1, NT1's GND pad into the planes by three vias; the gauge's BAT- reference and BAT+_RS to
   R68 on B.Cu (In3 left whole). At 2 A: CELL- 5.96 mOhm (8.1 before), BAT- 0.28 (1.4), BAT+ 3.88 and BAT+_RS 4.54 (same
   copper); busiest via 0.70 A.
3. Charger power (`relayout_2026-11-24_route_charger.py`): the block's own copper moved with it (every pad checked against the
   move): SW node with its In2 island, BTST, PMID, VBUS and SYS at U5, Pack+ U5 pin 8 to C22, GND vias and local GND zones.
   Redrawn because the neighbours changed: U16 (S12) has its pads on the bottom at x 146.6 to 149.1, right under the block's
   west side, and U25's group stands north of U5. VBUS on In2 from F1 (6.5 mOhm at 2.27 A, 21.6 before); Pack+ on In2 from Q3
   round the west end of the PMID strip into three 0.4/0.2 vias at x 149.48 (the one column 0.2 mm hole clearance from both U5's
   west pins and U16's pad 1), with an F.Cu tongue onto U5 pin 8 (13.1 mOhm at 2 A, 17.5 before; vias 0.62 to 0.82 A); the PMID
   In2 strip narrowed to 0.7 mm (80 mA; 27 mOhm); REGN out of U5 pin 2 straight north, round R77, and to R10 across the bottom
   between U16's pads 1 and 2 (0.3 mm each side); USB1 A4B9 to F1 along y 129.4 (its old way crossed the block; 1.7 mOhm);
   SYS on In2 west and round the DC/DC's '3.3V-out' to U19; +5V on F.Cu from Q1 up the free column x 140.7 to CN1 and C47
   (14 mOhm, 80 mA). SW copper unchanged (the two vias under U5 still carry 1.91 A in one: PWR-52 fails as before).
4. DC/DC power (`relayout_2026-11-24_route_dcdc.py`): step 13's script (the block has not moved since), only SYS at U19 drawn
   for the new In2 band. Drops as in step 13 (0.6 to 2.5 mOhm). SYS U5 to U19 17.9 mOhm in battery mode (6.3 before: the way
   round the DC/DC is longer), 17.8 mV at 0.99 A. U5 pin 9's 0.2 mm link to the SYS zone carries 1.41 A charging (2.0 A before).
5. Q1 moved (Tanapat, showing the spot in KiCad: "ย้าย q1 มาแถวนี้ได้ไหม"; `relayout_2026-11-24_q1.py`): Q1 at (141.34, 115.2),
   rotation 0, pin 6 straight under CN1 pin 1; C20 (47 uF) standing under it, as Q1 left its side. +5V Q1 to CN1 1.12 mOhm
   (14 before), the column run is gone; PMID from the In2 strip's via at (144.63, 114.6) to pins 4 and 7 (21.8 mOhm, 80 mA);
   the gate 1.5 mm to R16; C20's ground by two vias. DRC 113, no new item.
6. VBUS to the ORing (Tanapat: "ลาก PW ของ oring ต่อเลย"; `relayout_2026-11-24_oring_vbus.py`): U19 had SYS on VIN2 and its
   output already; VBUS to R35 (VIN1) and R46 (ST), both not fitted, on In2 alone (VBUS stays on one layer): 0.8 mm along
   y 125.4 and up x 125.6 to a via by R35 pad 1, a 0.4 mm spur to R46 pad 1. About 50 mOhm beside R35's 470 if it is fitted.
   VBUS then has no unconnected pad; DRC 113, no new item. The track crosses In2 where the +3.3V plane will go.
   Installed once the PCB Editor was closed: board 87cd1e67.
7. Vias over PWR-52's 1 A (Tanapat, after the power-path check in `Reports/.../power-path-2026-11-24/`;
   `relayout_2026-11-24_via_current.py`): SW under U5 three 0.5/0.3 instead of two (the GND via there removed), 1.43 A at most
   (was 1.91), still over: the package's middle holds no more; SW at L1 two vias 0.6/0.4; Pack+ two more vias at Q3 and two west
   of C22 (0.74 A at most, was 1.10); BAT+_RS at Q3 ball A1 0.5/0.3 plus a second 0.4/0.2 (0.71 A, was 1.00 in a 0.2 mm via).
   SW 3.2 mOhm, Pack+ 11.6, BAT+_RS 4.3. DRC 113. Board 4342c09c.
8. U5's vias after TI's layout example (Tanapat showed SLUSEG4C Fig 11-2 to 11-4; `relayout_2026-11-24_u5_vias_ti.py`):
   three 0.3/0.15 vias in pin 16 (SW) and two in pin 15 (GND), filled and capped (TI 11.1 items 2 to 5: multiple vias under
   the IC); In2 under pin 16 given to the SW island, PMID moved 0.6 mm west of C2's SW via. SW 3.23 -> 2.67 mOhm, hottest SW
   via 0.89 A in 0.15 mm, IPC 9.0 K (was 1.43 A in 0.3 mm, 9.4 K); 1.05 A in the bottom 0.3 mm via: PWR-52's 1 A per via is
   not met under this package with JLC's 0.2 mm hole spacing (TI's 2 x 4 array needs finer). CBTST and a bottom SW pour (Fig
   11-4) not possible: the S12 covers the charger's bottom side. DRC 113. Board 7e3de791.
9. Vias cutting the SYS path, and C23 (Tanapat, showing the In2 SYS band cut by C20's GND vias and by C66's at U19;
   `relayout_2026-11-24_sys_vias_c23.py`): C20's GND vias moved west of the band, PMID's via to R15 moved between Pack+ and SYS,
   the band grown north over U19 so it goes round C66's GND via (which has no other place); C23 under C20, +5V and GND drawn.
   SYS 14.5 mOhm on battery (17.5), 4.5 charging (5.5). DRC 113. Board d7704d4f.
10. USB D+/D- (Tanapat: "ต่อไปทำ usb-, usb+", then "ทำเลย แก้ทั้งสองอย่าง"; `relayout_2026-11-24_usb.py`): USB1's A/B pads
   meet in a Y at their via (D+ above the pad row, D- below it, as the earlier board had it), both lines pass through U21's
   pads (no stubs; the earlier board had 1.3 and 2.1 mm), then a pair 0.2 mm / gap 0.3 mm on B.Cu over In4 GND2 (90 ohm by
   IPC-2141 on this stack-up, HS-10): west along y 126.4/126.9, north east of Y1 along x 127.45/126.95 (RF-22: nothing under
   the crystal; 1.16 mm from its courtyard), west to two vias by R28/R27; R28/R27 to U4 pins 24/23 on F.Cu. D+ takes the
   0.88 mm that D- spends at USB1 and round U21's pad column in a 0.36 mm dip between its via and U21 pad 5, where the lines
   are apart anyway, so the coupled run stays straight. 46.2 mm from USB1's pad to R's, skew 0.000 mm (HS-11 0.13), two via
   pairs (HS-14), GND via within 3.2 mm of each signal via (HS-21), In1/In4 whole under the run but for the signal vias' own
   clearances (HS-18). USB1 A4B9's unfused VBUS to F1 moved down to y 128.7 to make room for the D+ via. C31/C32 (not fitted)
   on 0.93 mm stubs; their GND vias come with the GND step. Pair rules in `project_rules.dru` (the tracked source of the
   .kicad_dru, which new_layout_route.sh now copies): skew <= 0.13 mm, length <= 100 mm, uncoupled <= 11 mm (house limit:
   KiCad measures 10.4 mm, set by USB1's and U21's pinouts), gap 0.25 to 0.55 mm on B.Cu (88 to 93 ohm). Net class 'USB'
   (0.2 mm, gap 0.3, via 0.4/0.2) for the four USB nets: written to the .kicad_pro by the script's --netclass-only run once
   KiCad is closed (it held the project open at install). DRC 113, no new item, the pair rules pass; unconnected 475 -> 464.
   Board 52f1f4d6.
11. U21 replaced by D7/D8, one ESD diode per line (Tanapat: "เปลี่ยน U21 เป็น diode แยกแต่ละตัว diffpair จะได้วิ่งคู่กันได้ดีขึ้น";
   R-V3-48, part TPD1E05U06DPYR chosen by him after the clamping comparison; `eco/sch_eco_2026-11-24_usb_esd_singles.py`,
   `pcb_import.py`, `relayout_2026-11-24_usb_esd.py`): the pair forms as soon as both lines are on B.Cu (D- up x 152.812 from
   its via below USB1's pad row, D+ 0.5 mm east from its via above it) and turns west into the run of step 10. D7 on D+ 0.8 mm
   past its via, D8 on D- 4.3 mm up, both on B.Cu with the I/O pad on the line and a GND via 0.6 mm from the GND pad (D8 can
   go no lower: its via would land on A4B9's VBUS track or under USB1's pad row). D+ takes up D-'s extra 1.5 mm at USB1 in a
   loop east of the pair beside D7 (the coupled run stays straight). Skew 0 (45.222 mm each), KiCad's uncoupled length
   10.4 -> 8.4 mm, its limit in `project_rules.dru` 11 -> 9 mm. ERC 249 -> 249 (U21's items now on D7/D8), DRC 113 -> 113,
   no new item, unconnected 464, parity 0. BOM.csv: U21 out, D7/D8 in. Schematic a44b3bd8, board a8281ddd.
   Then, in KiCad, Tanapat re-routed the pair by hand (board c305a1e8, saved 13:55; footprints untouched): D+'s loop beside
   D7 gone, D+ straight up through D7, the run west moved to y 126.0 / 126.5 (still 0.2 / 0.3 mm), and KiCad's length
   tuner put two rounded bumps (about 0.55 mm high) on D+ at x 148.1 to 149.8. KiCad's skew -0.074 mm (the same figure as
   before: it counts both USB1 legs), uncoupled 9.13 mm against the 9 mm limit: DRC 114, that one item new. The USB copper
   of `relayout_2026-11-24_usb.py` and `relayout_2026-11-24_usb_esd.py` is from here on a record only.
   Schematic drawing tidied after his screenshot (D8's PGND text on D7's fields, D7's value into U4's pin labels):
   `eco/sch_eco_2026-11-24_usb_esd_singles_tidy.py`, D7/D8 turned a quarter, one above the other with fields to the right;
   netlist and ERC items identical, uuids kept. Schematic 4b4b46f2.
12. BMS signals (Tanapat: "ได้ทำการลาก usb เองแล้วต่อไปทำการลาก signal ของ bms ให้เสร็จ"), on his board c305a1e8, group
   'bms-signals', three scripts run in order: `relayout_2026-11-24_bms_signals_copy.py` (95 items from the routed board
   ccd19ab5, where every part they touch stands exactly where it stands now: U3's SRP, SRN, BAT, VPWR, PACKP, CHG, DSG, Q3's
   gates through R17/R20, the Kelvin taps of BAT+ from R8 pad 1 to C5/C10/R5/R9/R6 and of BAT+_RS from R8 pad 2 to C73/R12,
   C72-C73's node, C82's GND via, TS/REG25's F.Cu links at U3); `_fix.py` (U3 BAT out of ball C2 by a 0.3/0.15 via in the
   pad, filled and capped like U5's, instead of the copied 0.25/0.15 between the balls with a 0.05 mm ring and 0.15 mm to
   three pads; Q3 gate B2 on B.Cu round the two BAT+_RS vias of step 7); `_ts_reg25.py` (TS and REG25 to NTC2, 0.15 mm,
   0.45 mm apart, 80 mm each, all on B.Cu over In4 but a 1.4 mm F.Cu hop over the gauge's BAT- reference line at x 121.5 /
   121.95: down the left strip at x 105.3 / 105.75, 1.1 mm from the minus contact's pad, under the minus clip's area on the
   bottom side (that rule area forbids pours only), east along y 95.0 / 95.45 north of U4's antenna keep-out, then the
   routed board's legs into U3; the routed board ran the long part on In3, left whole here). Every BMS pad is joined;
   Kelvin checked by hand (PWR-70's checker looks for the old route group name): the BAT+ sense touches no other BAT+
   copper, the BAT+_RS sense touches its F.Cu zone only inside R8 pad 2 and leaves it on the side away from the current.
   DRC 114 -> 114 (the USB uncoupled item only), unconnected 464 -> 435, parity 0. RT-05 warns on Q3's gate nets (2.6x and
   2.0x the direct way, 7 and 8 mm). Board 0e224d55. Not done: Pack+ feeds of U9/C35 (GNSS backup) and U24/C84 (CO LDO, not
   fitted), the CO block's grounds, the I2C bus (U3's SDA/SCL with it).
13. One always-on LDO (Tanapat: "ลบ u24 ออกแล้วใช้ u9 เป็น ldo ตัวเดียว"; asked, he kept U9's 2.8 V and had U9 moved to the CO
   block; R-V3-49): schematic `eco/sch_eco_2026-11-24_one_ldo.py` on his saved 9790b48a (his edit there changed no part,
   value or net), `pcb_import.py`, `relayout_2026-11-24_one_ldo.py`. U24, C84, C85 out; U9, C35, C29 on F.Cu in their places;
   C64 stays at U18. VDD_BAK to the GNSS: about 125 mm on B.Cu the long way west (the cut-out's right side is closed on every
   layer but In3), over BAT+_RS and BAT- on F.Cu at x 117.9, beside TS/REG25, up the left strip, under FPC1 to C64; the
   routed board's copper from U18 pad 6 to C64 drawn again. The CO block's own VDD_BAK copper waits for the CO step (DNP).
   ERC 249 -> 243 (U24's items gone), net_diff co_afe.csv 0 errors (the full set stops on an older R3 conflict between
   load_switch.csv and memory_module.csv), DRC 114 -> 114, no new item, unconnected 435 -> 417, parity 0; BOM.csv unchanged
   (the three parts were out of the BOM). Schematic 72ec02c4, board 864bf467.
   Then Tanapat showed three right-angle bends round U9 (VDD_BAK out of pin 1 and into C29, Pack+ into pin 4): against
   RT-01, drawn by me without the bend check. The script now chamfers them at 45 degrees (and pin 2 meets pad 5 at 45);
   rebuilt from the board before the step, only those tracks differ. A bend check over the groups of this day ('usb',
   'bms-signals', 'one-ldo') finds no other: the right angles left are the Y joins of USB1's flipped pads, which meet inside
   their via (RT-02's connector flip-join exception). DRC 114, no new item, parity 0. Board b036eae5.
14. Whole-board bend check (Tanapat: "ตรวจว่ามีอะไรที่หัก 90 องศาอีกไหม"): step 13's "finds no other" was wrong. Over every
   track (route_geom with a 0.02 mm tolerance, scratch step31/bends_all.py): right angles in +5V to C23 (two,
   `relayout_2026-11-24_sys_vias_c23.py`), REGN (`_route_charger.py`), VBUS on In2 at (125.6, 125.4) (`_oring_vbus.py`) and
   Q3's gate B2 on B.Cu at (158.27, 101.56) (`_bms_signals_fix.py`; its two ends 5 um apart hid it from the 0.005 mm check),
   BAT+_RS at 126 degrees (`_via_current.py`), and five ends on the middle of a track (GND at C23 and twice at U19, U19-VIN1,
   VBUS on In2). USB1's tuning pattern: its arcs meet the tracks tangentially. Reported, not yet fixed.
15. Power check, then fuses and SW vias (Tanapat: "คำนวน power ทั้งหมด ... แบ่งเป็นสี", then "ต้องการชาร์จที่ 2A แก้ fuse ...
   U5 ตั้ง cutoff ที่ 120 องศา แก้ via ให้มันไม่รับกระแสเกิน"). Power-path solver plus `parts_budget.py` in
   Reports/GO-v3-new-layout-2026-11-21/power-path-2026-11-24 (summary.md there). F1, F2 -> BSMD1206L-350 (R-V3-50,
   `eco/sch_eco_2026-11-24_fuses_350.py`, `pcb_import.py`; same land). SW vias (`relayout_2026-11-24_sw_vias.py`, chosen from
   ten solver variants): the package's middle three 0.55/0.35, pin 16 four 0.3/0.15, pin 15's two GND vias moved between pin
   16's (still in pin 15), In2 SW island filled east between U5 and L1. Hottest via of any solved power net 0.90 x PWR-52 in
   proportion to the drill (was 1.77 x); SW 2.67 -> 1.8 mOhm. The GND currents of pin 15's vias are not solved yet (GND is
   not routed): look at them in the GND step; the I2C escape of U5's south pins will cut the In2 SW island. ERC 243 -> 243,
   DRC 114 -> 114, no new item, unconnected 417, parity 0; BOM.csv: the F1/F2 line. Schematic 6a1301f5, board 0eb1af73.
16. SPI and I2C (Tanapat: "ลาก SPI กับ I2c bus เลย"; `relayout_2026-11-24_spi_i2c.py`, which replays
   `relayout_2026-11-24_spi_i2c.json`; tools in `tools/spi_i2c_router/`, the method in the script's head). SDA, SCL; SCLK,
   MISO, MOSI, NAND CS; ePaper SCLK, MOSI, CS, D/C, BUSY, RES. The routed board's copper reused where nothing moved, the
   rest by a 45-degree grid router that never cuts a power pour, never puts a via in an In2 power pour, keeps In3 off the
   In2 switch node and keeps B.Cu tracks and vias out from under both battery clip plates (R-V3-42).
   In3 is the signal layer: earlier steps (TS/REG25, VDD_BAK, the gauge's BAT- line) kept off it on my misreading of
   Tanapat's remark "แต่ที่ layer SW มันลายขาดนะ", which was about VBUS's pour on In3 being cut, not about signals.
   The left strip is the only way north for the six ePaper lines: at its foot the cell's peg (BT1 NPTH), U17 and the
   In2 CELL- return leave room for few lines, so the F.Cu bundle from FPC1 now drops to In3 at y 76; MOSI (107 mm) and
   BUSY (107 mm) go round the right side on In3/B.Cu, past the BAT+ clip area, not under it (RT-05 detour: warn).
   Lengths: SDA 256 mm, SCL 258 mm (19 and 22 vias), SCLK 11, MISO 12, MOSI 14, NAND CS 27, ePaper CS 75, D/C 80, SCLK 70,
   RES 51 mm. pcb_tidy also split the five tracks that had a T ending on their middle (step 14): copper unchanged.
   Left open: U5's SDA and SCL (pins 12, 13). Between U5's south pins and L1 there is one F.Cu lane out (CE needs it, to
   R4), the In2 switch-node island lies under the channel, and the notch kept free in it is filled since step 15; a
   decision for U5's south pins (SDA, SCL, CE, CHG_INT) together.
   DRC 114 -> 114, no new item, parity 0, unconnected 417 -> 373; bend check of these nets: 0 corners, 0 acute or
   mid-track junctions. Board ee44bd3b.
   Afterwards Tanapat asked whether the SCL branch points are a problem and whether a daisy chain would be better:
   no (I2C is far below its critical length; every junction has 90 degrees or more), and a chain through the 16 pads
   needs 8 to 10 % more copper than the tree (SCL 246 against 228 mm straight-line minimum): kept as a tree.
17. Power rails +3.3V and VDD_SW (Tanapat: "งั้นเอาตามนี้ ต่อไปล่าง power rail ทั้งหมด sw, กับ 3.3v", read as ลาก, route;
   `relayout_2026-11-25_power_rails.py`, which replays `relayout_2026-11-25_power_rails.json`; tools and run order in
   `tools/power_rails/`). As R-V3-41 planned and the routed board ccd19ab5 had: +3.3V a plane over all of In2 under the
   other power pours (priority 1), VDD_SW a pour over all of In3 with the signals cut into it (priority 2), and a rule
   area keeping VDD_SW 0.3 mm clear of In2's switch node. The rails' copper of ccd19ab5 kept where its parts stand as
   then (54 of 81), the rest by a 45-degree router to the nearest via landing in the plane, no via in a pad; the eight
   jumper nodes (VDD_SGP, SHT, SPL, S12, GPS, CN3, EXP, ACC) joined pad to pad, the remote ones partly on In3.
   - The In2 VBUS track of step 6 (to R35/R46, not fitted) and the SYS pour wall U8's output off from the rest of the
     plane: all of +3.3V crosses an F.Cu bridge south of '3.3V-out' (x 127.6-129.7 to y 128.0) into three 0.5/0.3
     vias at y 127.5, 1.0 mm from the USB D- line (HS-18). The DC/DC's own In2 '3.3V-out' zone is gone: the plane
     fills its place (same-net fills that only touch are not joined).
   - VDD_SW on In3 is three pieces where the ePaper lines cross the strips beside the cell cut-out; joined by a 4.6 mm
     In3 track at the north-east corner and a 1.2 mm F.Cu hop by U18 (0.4/0.2 vias).
   - Three pads boxed in by step 16's signals take 0.2 mm leads and 0.3/0.15 vias: R62.2, C59.2 with U15.9, FPC1.16
     (its via place between the FPC rows is MOSI's now).
   - Dead copper of the routed board removed (30 pieces), among them VDD_SHT from JP2's old place between the buttons
     through the tab's neck: JP2 stands on the tab since cc50d8ae (not where plan.py puts it), so its two rails cross
     the neck instead: +3.3V on F.Cu and VDD_SW on In3, with SDA and SCL four tracks; GND will be the fifth (R-V3-41:
     "four tracks and no more").
   Power path (step 15's tools): +3.3V 811 mA to every load 6.3 mV (7.8 mOhm), U8 to U4 at 426 mA 2.0 mV; busiest
   via 0.32 A in a 0.3 mm drill (U4 pad 3), the bridge's 0.26 / 0.20 / 0.19 A; VDD_SW 50 mA 1.2 mV; jumper nodes
   under 1 mV. DRC 114 -> 115 (the In2 plane's 0.037 mm connection_width, the GND-GND plane's figure, most likely
   the same place at (143.9, 135.2)), parity 0, unconnected 373 -> 282, no rail or jumper node unconnected; bend
   check no new finding. Board 4e7d0954 (before: ee44bd3b, copy `_rails_ee44bd3b.kicad_pcb` in relayout-c).
   Then the electrical values of the routed copper (Tanapat: "ต่อไปคำนวนค่าทางไฟฟ้าทั้งหมด"):
   `Reports/GO-v3-new-layout-2026-11-21/electrical-2026-11-25/summary.md`. Red only the I2C rise time at 100K. Found there:
   NAND SCLK, MISO and MOSI from R64, R66, R67 to U26 are not routed (step 16's net list left them out).
18. I2C pull-ups 4.7K (Tanapat: "เปลี่ยนเป็น 4.7k", after 100K and 4.7K were compared in energy and leakage; R-V3-51,
   `eco/sch_eco_2026-11-25_i2c_pullups_4k7.py`, `pcb_import.py`): R26 and R30 100K -> 4.7K (C25900), fields only. ERC 243 -> 243,
   the same items; nets identical (225); on the board only R26/R30's value and fields changed, copper identical; DRC 115 -> 115,
   parity 0, unconnected 282. BOM.csv: R26,R30 on a 4.7K line, the 100K line 17 -> 15 (BOM.csv is kicad-cli's export, fields
   Reference, Qty, Value, DNP, Exclude from BOM/Board, Footprint, Datasheet, LCSC Part, grouped by Value, Footprint, DNP and
   LCSC Part, rows in reverse order). Schematic 8e43eca1, board 4e8e858c (copies `_pullups_6a1301f5.kicad_sch`,
   `_pullups_4e7d0954.kicad_pcb` in relayout-c).
19. `EN_SW` to U17 P6 (Tanapat: "ย้าย EN_SW มาไว้ที่ U17 แล้วเปลี่ยน R1M", after deep sleep with only the LP core was
   discussed; asked about the lock-out, he chose IO27 into U17 ~RESET; R-V3-52, `eco/sch_eco_2026-11-25_en_sw_u17.py`,
   `pcb_import.py`). R33 100K -> 1M (C138033, as R42); U4 IO27 becomes `EXP_RST` with R60 and U17 pin 1. Nets: EN_SW loses
   U4.35 and gains U17.9, EXP_RST = U4.35 + U17.1 + R60.1, nothing else; ERC 243 -> 243 (one GND/PGND naming warning names
   other symbols); board: four pad nets and R33's fields, copper identical; DRC 115 -> 115, parity 0, unconnected 282 -> 283
   (EN_SW and EXP_RST are to be routed: U17 P6 at (110.1, 99.0) to R33 and U25 pin 5, U4 pad 35 to U17 pin 1 and R60).
   BOM.csv: R33 on the 1M line with R42, the 100K line 15 -> 14. net_diff: memory_module, rtc32k, lp_i2c 0 errors;
   load_switch 9 errors before and after, all from parts R-V3-47 took off (U1, U2, C14, C15, C18, C19, R2, R14) and R3.
   Schematic 3a996de5, board 0fa55c8f (copies `_ensw_8e43eca1.kicad_sch`, `_ensw_4e8e858c.kicad_pcb` in relayout-c).
20. U26's passives in one column (Tanapat: "ตัว RLC ของ U26 ควรที่จะอยู่ใกล้มันแล้วจัดให้เป็นระเบียบ ช่วยทำหน่อย";
   `relayout_2026-11-25_u26_rlc.py` with its .json). The microSD option's parts (not fitted) at x 131.91, U26's east edge,
   pitch 2.14 mm as R54/R3 had: C42, C71, R54, R3, R58 from the top. R54 and R3 stayed; C42/C71 came from 8 mm below U26,
   R58 from the west side. The east edge is the one free strip: below U26 is U4's pad row, above it the cell cut-out, east
   the rule area cn1-cable (no footprints from x 132.6). Old +3.3V leads out (7 tracks, 2 vias), new straight leads to
   0.5/0.3 vias (R58's in cn1-cable, where vias may stand); R61.2 got its own via where R58's stood. R64/R66/R67, the SPI
   series resistors, stay next to U4's pins (source termination). Labels by pcb_silk: four in a line, C42's above it.
   DRC 115 -> 115, no new item, parity 0, unconnected 283, bend check unchanged. Board ac8bd7b9 (copy
   `_u26rlc_0fa55c8f.kicad_pcb` in relayout-c). Tools: scratch step39 move_u26_rlc.py, orphan_vias.py, diff_dump.py;
   tools/power_rails/rails_cleanup.py now takes NO_STUBS=1.
21. +3.3V tidied at R61 and over R33/R37 (Tanapat, on a screenshot: "แก้ไขตรงนี้ด้วย"; `relayout_2026-11-25_rail_tidy.py`):
   R61.2's lead had kept a 0.1 mm stub of R58's old lead and a jog before its via, now a 45-degree leg and a drop into the
   via; the loop up from R33.2 and down into R37.2 (copied from ccd19ab5, its via dropped by prune_rails.py) is gone, the
   four pads 2 keep their straight link. A loop search over the group (scratch step40/loops.py) finds no other.
   DRC 115 -> 115, parity 0, unconnected 283, bend check unchanged. Board a50e6a73 (copy `_tidy_ac8bd7b9.kicad_pcb`).
22. The e-paper panel's own nets (Tanapat: "เดิน signal ของ e-paper ต่อเลย"; `relayout_2026-11-25_epaper.py` with its .json,
   tools in `tools/epaper_router/`): GDR, RESE, PREVGH, PREVGL, VCOM, the boost switch node, the charge pump node and the
   nodes of C41, C51, C53, C58 to FPC1, group 'epaper'. ccd19ab5's copper kept on F.Cu/In3/B.Cu where nothing clashes (its
   In2 pieces left out: In2 is +3.3V now); the rest by the grid router with no via on any pad. Two older routes moved:
   SDA off B.Cu under the boost converter (it ran between C48.2 and D4.2 and 0.3 mm from the switch node) onto In3,
   256.0 -> 258.5 mm; VDD_BAK's B.Cu piece under FPC1 (x 133-140) onto In3. GDR 17.5 mm, RESE 17.7 mm (21.8 and 20.5 on
   ccd19ab5). The In3 lines through the top edge's display notch cut VDD_SW's pour north-west of the cut-out (JP6, CN3 pin 5):
   a 0.2 mm link with two 0.3/0.15 vias. PREVGH to PREVGL 0.20 mm at the closest (IPC-2221 B4, 31-50 V: 0.13 mm).
   DRC 115 -> 115, no new item, parity 0, unconnected 283 -> 265, no loop or spur, bend check unchanged.
   Board 8227494f (copy `_epaper_a50e6a73.kicad_pcb`). Open: the GND of these parts (GND step).
23. SCL off L2, the planes under L2, the display's GND (Tanapat, on a screenshot of L2: "เอาออกห่างจาก inductor แล้วปิดรู
   inductor แล้วเดิน gnd ของ display ต่อเลย"; `relayout_2026-11-25_display_gnd.py` with its .json, tools in
   `tools/display_gnd/`). The rule area 'l2-noplane' now covers F.Cu only (no pour, no via between the switch-node pads):
   In1-In4 run full under L2's body. SCL's In3 run 0.24 mm from L2's body moves to x 136.012, 1.0 mm off (257.54 -> 257.55
   mm). GND of FPC1 (8, 17, 25, 26), C41, C43, C45, C49, C51, C53, C54, C55, C58, D4, R42, R43 to vias where In1 and In4 are
   both GND, group 'display-gnd': the capacitor row under FPC1 on one 0.3 mm track to one 0.3/0.15 via shared with FPC1
   pin 17 (seven capacitors, mA-level currents); FPC1 pin 8's via under its pad at (129.62, 70.80), with ePaper CS (F.Cu)
   and VDD_BAK (B.Cu) dipping 0.2 / 0.3 mm around it; D4.1 and FPC1 pin 25 share one via; R43.1's via 0.7 mm away. Every
   new via at least 0.076 mm from any pad (rule 0.05). DRC 115 -> 115, no new item, parity 0, unconnected 265 -> 249 (GND
   150 -> 134), no loop or spur, bend check unchanged. Board 4f88dd1b (copy `_dispgnd_8227494f.kicad_pcb`).
   Tanapat then moved C40 beside CN3 pin 5 and redrew CN3's SCL/SDA/VDD_CN3 leads in KiCad (board 564175f6, kept as
   `airgradient-go-main_saved-by-user_564175f6.kicad_pcb`).
24. CN3 to the right edge (Tanapat, on a 3D screenshot with CN3 circled and an arrow to the bare board east of C30/C6,
   below R44: "ย้ายมาตรงนี้แล้วเดิน trace ใหม่"; `relayout_2026-11-25_cn3_right.py` with its .json, tools in
   `tools/cn3_move/`). CN3 at (159.6, 118.75) rot 90, locked: mouth to the right edge, tabs 1.66 mm from it as at the top
   edge; y 114.97-122.53, clear of `enclosure-br` (from y 124.08), the reason the right edge was refused on 2026-11-20 (§
   Placement). JP6 and C40 went with it (strip between R44 and CN3); C30's label moved. The old corner's CN3/JP6/C40
   copper and the e-paper step's VDD_SW link (it fed only JP6.1) went; CN2's leads stay. New: VDD_CN3 0.3 mm, vias for
   JP6.1/JP6.3, GND vias for C40.1, CN3.1 and the tabs (off U16's GND pad 8 under tab 6), SCL and SDA on B.Cu to the bus at
   U23 (258.3 -> 265.1 and 258.8 -> 265.0 mm). DRC 116 -> 115 (C40's label over the edge gone), parity 0, unconnected 249
   -> 245, no loop or spur, bend check unchanged. Board 2f4dacc5 (copy `_cn3_564175f6.kicad_pcb`). Open: with the mouth at
   the edge the plug stands out past the board edge (as at the top edge before); `SPEC-SHEET.md` says no cable is
   plugged in CN3 in the product.
   Tanapat then moved C40 0.09 mm down and redrew its VDD_CN3 and GND leads (board 080c786a, kept as
   `airgradient-go-main_saved-by-user_080c786a.kicad_pcb`).
25. The remaining GND (Tanapat: "เดิน GND ที่เหลือต่อเลย"; `relayout_2026-11-25_gnd.py` with its .json, tools in
   `tools/gnd_step/`): all 130 GND pads that did not reach In1/In4, on 71 parts, now do; group 'gnd', 99 vias and 261 tracks,
   added only. ccd19ab5 had joined them through F.Cu/B.Cu GND pours; this layout has none, so each pad has a lead and a via.
   24 pads by ccd19ab5's own leads (copies that clashed, cut a power strip or put a via in a small pad left out); U4, U17
   and U20 by hand (U4: EPAD gap vias as in the module datasheet's Fig. 11-1 with a track through each row, the west column
   on a spine under the module, clear of the antenna keepout; U17 without a via of its own, it stands in In2's bat-return;
   U20: six vias in its exposed pad); the rest by the grid router, no via within 0.07 mm of a pad or in an inner strip.
   Long leads: U12.4/C39.1 through the SHT4x tab's neck (no plane on the tab), C50.1 and C47.1 (PMID strip, U25). DRC 115
   -> 115, no new item, parity 0, unconnected 245 -> 115 (GND 130 -> 0); +3.3V and VDD_SW planes keep their pieces (2.4 %
   of their fill goes to via clearances), every inner strip's fill unchanged; bend check unchanged.
   Board f403a7a0 (copy `_gnd_080c786a.kicad_pcb`).
26. GND via current (Tanapat, asked about GND pours on F.Cu/B.Cu and told why there are none: "งั้นไม่ต้องใส่แค่ให้มั่นใจว่า
   via มันไม่รับกระแสที่ GND มากไป"; `relayout_2026-11-25_usb_gnd.py`). The DC solver of power-path-2026-11-24 on a copy,
   GND cases BATTERY and CHARGE, limit PWR-52 (1 A per 0.3 mm drill, scaled by drill): BATTERY worst 51 %; CHARGE had two
   over, USB1's GND pins carrying the whole 2.27 A USB return through one 0.4/0.2 via each (1.54 A, 0.73 A). B1A12 now
   has two vias at the same distance from the pin, each on its own lead (0.7/0.4 north, 0.5/0.3 north-east); A1B12 a
   0.5/0.3 via below its first. After: CHARGE worst 82 %, BATTERY 51 %, no neck. DRC 115 -> 115, parity 0.
   Board 2af555c0 (copy `_usbgnd_f403a7a0.kicad_pcb`). No GND pours on the outer layers (Tanapat, same message).
Checks after steps 1 to 4: DRC 114 -> 113 (the C38/U26 courtyard item went with re-layout C), parity 0, every net of these blocks one piece but:
the BMS sense taps (R5, R6, R9, C5, C10, C73, R12), Pack+ to U9/C35 (GNSS backup) and U24/C84 (CO LDO), the unfitted joins
(R35, R46, C23) and the +3.3V distribution (the plane comes later).

## Accepted
- 2026-11-24, re-layout C: the charger stands over the S12 (bottom side), against SEN-05's "as far as possible from heat"
  while charging; its charge current returns to NT1 (the cell's minus star point) through the GND planes, 42 mm instead of 6;
  the expander is no longer beside the charger. Tanapat accepted the floorplan with these stated ("ทำเลย").
