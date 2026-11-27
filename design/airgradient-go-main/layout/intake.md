# New layout of GO main 3.0: intake (branch `v3-fixed-parts`, 2026-11-20)

Why a new layout: Tanapat, 2026-11-20, after the electrical check of the whole board and Xin's review in
AGFW-878: the board of `v3-reroute` (7a187ca) is the v2 placement with ten ECOs on top. He had the board
stripped to the parts the enclosure fixes (aaef590) and asked for a new layout of everything else.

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
27. The rest of USB (Tanapat: "ลากส่วนของ usb ให้เสร็จ"; `relayout_2026-11-25_usb_cc.py` with its .json, tools in
   `tools/usb_cc/`): CC1 (A5 to R7), CC2 (B5 to R11) and the shield net (four shell legs, R1, C1), group 'usb-cc'.
   ccd19ab5's copper of these nets where it does not clash, the gaps by the grid router with In3 closed (CC2 had gone onto
   In3 across VDD_SW), CC2 routed before CC1; ends redrawn straight or at 45 degrees. CC1 9.2 mm (north of A5, B.Cu y
   129.19), CC2 13.8 mm (F.Cu under the connector, B.Cu to R11), shell legs on 0.2 mm links plus ccd19ab5's 1.0 mm 2-3.
   DRC 115 -> 115, parity 0, unconnected 115 -> 108; pours unchanged; bend check unchanged. Board 48b051fe (copy
   `_usbcc_2af555c0.kicad_pcb`).
28. USB1's shell-leg links all 1.0 mm (Tanapat: "ทำไมไม่เท่ากัน", then "ทำให้ใหญ่เท่ากัน"; `relayout_2026-11-25_usb_shield.py`):
   legs 1-4 at x 148.59 (0.15 mm west of the leg centres, 0.22 mm from the GND and SDA vias) and 4-3 at y 135.695
   (0.155 mm from the GND and SCL vias), as 2-3 already was. DRC 115 -> 115, parity 0, unconnected 108.
   Board bfab1db9 (copy `_usbshield_48b051fe.kicad_pcb`).
29. The sensors (Tanapat: "ต่อไปทำ SGP41, SHT40, presure sensor, accelarometor ให้เสร็จ"; `relayout_2026-11-25_sensors.py`
   with its .json, tools in `tools/sensors/`): SHT40 and SPL07 had nothing open. Net-(U10-VDD) (SGP41's VDD filter, 9.2
   mm), Net-(U14-CS) (6.8 mm, via under U14 as on ccd19ab5) and /ACC_INT (U14.12 to U17.8, 56.2 mm, F.Cu then B.Cu at 45
   degrees under U4), group 'sensors'. U17's west GND lead (step 25) blocked pins 7 and 8: replaced by a via in the EP's
   corner. Vias let into In2's 'bat-return' for this (the router keeps them out of In2 power zones): it stays one piece,
   CELL- F2 to Q6 at 2 A 11.9 -> 12.1 mV. DRC 115 -> 115, parity 0, unconnected 108 -> 104; bend check unchanged.
   Board df5c6945 (copy `_sensors_bfab1db9.kicad_pcb`).
30. USB1 A1B12's GND first (Tanapat: "ขยับ trace อื่นหรือ via ออกให้ GND อันนี้เป็น priority หลัก";
   `relayout_2026-11-25_a1b12_gnd.py`): SDA's In3-to-B.Cu via north of the pin moved to (151.05, 131.75) on one straight In3
   line; a 0.5/0.3 GND via right above the pin on a 0.5 mm lead. DC solver CHARGE: that via 0.83 A (83 %), A1B12 and B1A12
   now share the USB return about equally (1.12 / 1.15 A), GND 1.9 -> 1.7 mOhm.
31. Every bend fixed (Tanapat: "แก้จุดหัก"; `relayout_2026-11-25_bends.py`, tools in `tools/bends/`): 167 pad exits off the
   45-degree grid (75 of them in ungrouped copper), FPC1's C58/C53/C51 nodes, the six old corners (+5V x2, REGN, VBUS In2,
   Q3 gate, BAT+_RS at Q3.A1). Bend check 6 -> 0, no pad exit off the grid. DRC 115 -> 115, parity 0, unconnected 104;
   BAT+_RS 4.6 -> 4.7 mOhm, other power nets unchanged. Board e93a246f (copy `_a1bends_df5c6945.kicad_pcb`).
32. One net routed twice side by side (Tanapat, a screenshot of SDA leaving U4.6 on two parallel tracks, already redrawn
   by hand: "เช็คว่ามีแบบนี้อีกไหมถ้ามีแก้"; `relayout_2026-11-25_twins.py`, tools in `tools/twins/`): SDA's U14 branch,
   which ran back on B.Cu beside the trunk from the SGP41, now leaves the via at U13.4 (SDA 260.8 -> 255.3 mm, a via fewer);
   SCL at U4.7 one via instead of two; the two joins of the hand edit at U4 straightened; 21 doubled pieces removed (a stub
   beside a lead, pieces on a lead or wholly in a pad). DRC 115 -> 115, parity 0, unconnected 104 (same items), bend check
   2 -> 0, DC solver unchanged. Start a440560c (copy `airgradient-go-main_saved-by-user_a440560c.kicad_pcb`).
33. SDA through the SGP41's pin 3 as Tanapat drew it in green ("ทำไมไม่ลากแบบเส้นเขียว", then "ถ้าลงไม่ได้ก็ฃองขยัง via อื่น";
   `relayout_2026-11-25_sgp_sda.py`, tools in `tools/sgp_sda/`): down from the via straight into U10.3, out west to the trunk,
   no stub. The two vias in the way moved the least that clears them: the 'usb' GND via 0.26 mm to (152.35, 132.375), the
   Net-(U10-VDD) via 0.35 mm west onto its own lead. Copper >= 0.17 mm, hole >= 0.27 mm; DRC 115 -> 115, parity 0,
   unconnected 104 (same items), bend check 0, DC solver unchanged. Board ac53bf7e (copy `_sgpsda_8e458ed6.kicad_pcb`).
   Rule added to pcb-layout-rules `routing-quality.md` §Blocked best path.
34. Whole check of ac53bf7e (Tanapat: "เช็คทั้งวงจรอีกรอบ"; summary in Reports/.../check-2026-11-25-ac53bf7e): schematic and
   board agree pin by pin, DRC 115 as before, every power net and GND inside its limits, I2C as R-V3-22. Its two notes
   fixed ("แก้"; `relayout_2026-11-25_check_notes.py`, tools in `tools/check_notes/`): ePaper SCLK and D/C on In3 moved
   east out of the keepout `bt1-minus-pad` (no plane there on any inner layer), lengths unchanged; rule area
   `usb1-leg-sliver` (In1, In2) takes out the plane lobe at USB1.4 that hung on a 0.034 mm neck. DRC 115 -> 113 (the two
   connection-width warnings), parity 0, unconnected 104, bend check 0, DC solver unchanged. Board b4a080e5 (copy
   `_checknotes_ac53bf7e.kicad_pcb`).
35. C90, U25's VOUT bypass, straight onto U25.2 (Tanapat circled the two VDD_SW vias of U25.2 and C90.1: "มีอะไรแบบนี้อีกไหม",
   then "แก้เลย"; `relayout_2026-11-25_c90.py`, tools in `tools/c90/`): U25.2 -> C90.1 on F.Cu, then C90's via; U25's own
   via goes (TPS27081A SLVSBE9E 10.1 p17). The scans found no other cap of this kind (look-alikes and why they stay in
   `tools/c90/README.md`). In Tanapat's hand edit (2442186f): VDD_S12's diagonal to C50.2 made one piece (bend check
   2 -> 0) and a doubled 0.05 mm +3.3V piece in R76.2 removed. DRC 113 -> 113, parity 0, unconnected 104 (same items);
   VDD_SW 24.5 -> 25.4 mOhm. Board 0489caa6 (copy `airgradient-go-main_saved-by-user_2442186f.kicad_pcb`).
36. Each rail jumper near its load (Tanapat: "เอา jumper ของแต่ละตัวไปไว้ใกล้กับ sensor ตัวนั้นอย่างของ U13 ยังอยู่ไกล";
   `relayout_2026-11-25_jp3.py`, tools in `tools/jumpers/`): JP1, JP2, JP4, JP6, JP7 were 1.8-3.5 mm from their loads,
   JP8 4.5 mm (its caps 1.2-2.5); JP3 (VDD_SPL) stood 16.2 mm from U13 and moves to (143.1, 131.7) rot 90, in-pad vias as
   the other jumpers, VDD_SPL 19.5 -> 6.3 mm, no via (supersedes R-V3-43's JP3 place). JP5 (VDD_GPS, 9.5 mm from U18)
   has no free spot within 8 mm and stays. DRC 113 -> 113, parity 0, unconnected 104, bend check 0, VDD_SPL
   48 -> 6.2 mOhm. Board 319cfb33 (copy `_jp3_0489caa6.kicad_pcb`).
37. The two push buttons and the buzzer (Tanapat: "เิดิน routing ของ switch กับ buzzer"; `relayout_2026-11-26_switch_buzzer.py`,
   tools in `tools/switch_buzzer/`, group `ui`): /QON (SW1, Q7, U5.7), /QON_3V3, /IO28 (SW2), /BUZZ, Q4 base and
   collector. ccd19ab5's copper where the parts stand as there (its In3 pieces left out), the rest by the router with In3
   closed; U5.7 escapes through a 0.3/0.15 via under U5's body (the Pack+ and SW pours close it in). DRC 113 -> 113,
   parity 0, unconnected 104 -> 93, bend check 0; SW's worst via 1.06 -> 1.11 A (95 % of PWR-52). Board 96d0fb6d (copy
   `airgradient-go-main_saved-by-user_72bb4460.kicad_pcb`).
38. The charger's signal pins and the S12's last nets (Tanapat: "ทำ s12 กับ charger ให้เสร็จ"; offered three ways when U5's pins had
   no way out, chose "ย้าย R เล็กเข้าใกล้ขา (Recommended)"; `relayout_2026-11-26_charger_s12.py`, tools in `tools/charger_sig/`,
   group `chg-sig`): R10 above U5 pins 2-3, R18 above pins 4-5, R19 in R10's old place; REGN's B.Cu branch out (3.0 mm,
   no via); the middle Pack+ via moved; charger-pgnd zone A and the SYS pour notched; hand escapes (REGN, ILIM, TS, CHG_INT,
   SDA, CE, SCL, TS to NTC1); the rest by the router with 0.3/0.15 vias. PMID_GD, ILIM, TS_BIAS, TS, CE, CHG_INT, U5's
   SDA/SCL, Q2-D, EEPA, U16-EN routed; QON and REGN laid again. DRC 113 -> 113, parity 0, unconnected 93 -> 77, bend
   check 0; Pack+ 11.6 -> 11.9 mOhm, CELL- 6.0 -> 6.4. Board 62690e8e (copy `_chgs12_96d0fb6d.kicad_pcb`).
39. Every track on the 45-degree grid (Tanapat: "มีอันไหนที่ไม่ได้หัก 90 องศาอีกไหม", then "แก้ทุกมุมหักให้เป็น 45 องศาหรือเส้นโค้ง";
   `relayout_2026-11-26_angles.py`, tools in `tools/angles/`): no corner was sharper than 45 degrees, but 62 pieces lay off
   the grid (28 visible, up to 0.2 mm) and 10 cuts were shorter than the track width. 69 runs slid or split onto the grid
   (copper moved <= 0.097 mm), 11 cuts grown to 1-2 x the width, 4 dead ends inside one via removed; no arcs drawn.
   angles.py 0, bend check 0, DRC 113 -> 113, parity 0, unconnected 77 the same; U19 to R32 1.0 -> 1.1 mOhm. Board a060a09c
   (copy `_angles_62690e8e.kicad_pcb`).
40. Watchdog and memory (Tanapat: "ทำ watchdog กับ memory"; `relayout_2026-11-26_wd_mem.py`, tools in `tools/wd_mem/`, group
   `wd-mem`; start: Tanapat's board c785cf3f, VDD_SW on B.Cu moved up and two QON pieces redrawn by hand, kept). U7's EN
   and DELAY copied from ccd19ab5, WD_RST laid again (22.2 mm, 2 vias, its F.Cu leg in the pocket under U4). NAND CS's
   F.Cu diagonal blocked SCLK, MISO and MOSI (blocked best path): out; SCLK straight on F.Cu (0 vias), MISO and MOSI 2
   vias each, CS through a via under U26.2 onto its B.Cu run, SD_DAT1/SD_DAT2 to the not-fitted R58/R54. Rule area
   `cs-old-via-lobe` (In1, In2) after CS's old via left plane necks. DRC 113 -> 113, parity 0, unconnected 77 -> 67, angles
   0, bend check 0. Board 21d59cf7 (copy `airgradient-go-main_saved-by-user_c785cf3f.kicad_pcb`).
41. Pad ends at the centre (Tanapat circled U26.8: "ลากให้มันเริ่มที่จุดกึ่งกลางของ pad สิเพิ่มในกฏด้วยแล้วก็เช็คใหม่ทั้งวงจร"; rule RT-10
   in the pcb-layout-rules skill; `relayout_2026-11-26_pad_centres.py`, `tools/angles/pad_centres.py`): the 14 ends of the
   watchdog and memory step jog to their pads' centres, each jog turning <= 45 degrees (13 inside the pad, SD_DAT2's at
   U26.1 starts 0.34 mm out). Board c6b06365 (copy `_padc_21d59cf7.kicad_pcb`; a first version with 90-degree jogs,
   ca95a946, was replaced). Whole check `Reports/GO-v3-new-layout-2026-11-21/check-2026-11-26-c6b06365/summary.md`: 264
   pad ends off centre on the rest of the board (234 fit inside their pads, 13 change copper outside, 17 by hand), 2
   in-pad 90-degree turns; new yellow: Pack+ 0.2 mm via at (149.48, 117.55) 84 % of PWR-52.
42. Every pad of every part (Tanapat: "เช็คทุกตัวที่อยู่ใน pcb ทุก pad", then "แก้ทั้งหมด"; `relayout_2026-11-26_pad_entries.py`,
   tools in `tools/pad_fix/` and `tools/angles/`): audit of 811 pads (742 on a net; the 139 joined to nothing are the 46
   unrouted nets, single-pad nets and Q1.2/Q1.5 through Q1.8's copper). Fixed: 229 ends inside a pad off its centre, 14
   stubs, U4.21's dangling /EEPA stub, C25.1 (edge), C20.2 and L3.1 (through), CN1.1, R42.2, C1.1 (T inside), C6.2,
   R77.2, U10.7 (crossing), two loose GND pieces in U22.15; 24 vias off their pads or to a pad's centre (6 dropped to
   0.3/0.15: 4 signals, two GND vias carrying 0.11 and 0.02 A). Kept in their pads: U5.15/U5.16 and L1.1 (charger SW and
   GND current), thermal pads, vias at a pad's centre. DRC 172 -> 172 (all severities; USB pair uncoupled 9.134 -> 9.140
   mm, over 9 mm before), parity 0, unconnected 67, angles 0, bend check 0; GND via at USB1 0.85 -> 0.88 A. Board ca6e8d22
   (copy `_padent_c6b06365.kicad_pcb`).
43. The ESP32's last signals (Tanapat: "ลาก signal ของ esp32 ให้เสร็จ"; start: his save 8a81b2b1, two GND vias by U9/U23 and
   SDA there redrawn, every group dissolved, kept; `relayout_2026-11-26_esp_signals.py`, tools in `tools/esp_sig/`). The
   32 kHz crystal by hand on F.Cu, no via (N 3.28, P 3.37 mm to Y1); BUZZ, which ran between U4's crystal pads and Y1, laid
   again west of them (blocked best path). F.Cu and B.Cu alone left EXP_INT, EXP_RST and MCU_RX open and UART0 at 60 mm
   with 8 vias; asked, Tanapat chose "ใช้ In2 ช่วงสั้น ๆ": 28 mm of In2, kept out of the +3.3V plane's strips beside the
   battery cut-out (it stays one piece, -27 mm2). EXP_INT 29.9 mm (6 vias), EXP_RST 18.8 (5), U0TXD 37.9 (3), U0RXD 36.6
   (4), MCU_TX 64.4 (5), MCU_RX 70.7 (5). DRC 172 -> 172, parity 0, unconnected 67 -> 55, angles 0, pad audit 0; +3.3V
   6.5 -> 6.6 mV. Board 1d555aaf (copy `airgradient-go-main_saved-by-user_8a81b2b1.kicad_pcb`).
44. EN_PM1 from U17 (Tanapat: "ลากของ U17"; asked about INT, PRTRG and EN_SW, he chose "หาที่ใหม่ให้ U17", EN_PM1 first;
   `relayout_2026-11-26_en_pm1.py`): U17.3 to R38.1 and U15.8, F.Cu and B.Cu, 42.9 mm, 4 vias; its via by R38 moved
   0.015 mm off R38.2 (hole clearance). DRC 172 -> 172, unconnected 55 -> 53. Board 35fea22d (copy `_enpm1_1d555aaf`).
45. U17's INT and EN_SW, and MCU_TX/RX out of AE1's clear area (`relayout_2026-11-26_u17.py`, tools in `tools/u17_sig/`,
   `Reports/GO-v3-new-layout-2026-11-21/u17-place-2026-11-26/`). No place near U17 fits its group (the south half has no
   free 5 x 5 mm window; only the top corners, where nine of its nets would have to cross the full strips): Tanapat chose
   "คง U17 แก้รอบตัว". Found on the way: the ESP32 step (43) ran MCU_TX/MCU_RX on a B.Cu diagonal through AE1's clear area
   (R-V3-31, 2.0 mm on every layer; the rule area `gnss-antenna` forbids pours only, so DRC and the router never saw it),
   MCU_RX 0.25 mm from the feed pad. Asked, he chose "จัดคอคอดใหม่ตอนนี้", "ใช้ In3 แถบตะวันตก" (INT: the east strip
   cannot reach CN2), "ใช้ In3 + via มือที่ U25", and, shown the neck's capacity (0.769 mm of copper per layer between BT1's
   screw hole and AE1's clear area), "ห้ามย้าย U4 ทำต่อแบบที่แนะนำ". MCU_TX/RX by hand on B.Cu north of MOSI, 0.12 mm wide,
   east between AE1's clear area and LED4, into their old F.Cu lanes down the strip (64.4 -> 68.3 and 70.7 -> 76.1 mm,
   5 vias each); SCL, SDA, MOSI untouched; In2 closed in the corner. INT down the west strip on In3, 40.6 mm, 2 vias, In3
   26.7 mm; its last part, CHG_INT and U5-TS by U17 by hand (the router fits two of the three). EN_SW: via in U17.9's
   centre, In3 to R33 (10.0 mm), F.Cu/B.Cu to U25.5 (escape by hand), 60.8 mm, 11 vias. Items within 2 mm of AE1's pads
   7 -> 1 (the VDD_SW In3 track at 1.96 mm, older). DRC 172 -> 172 the same items (scratch copies; 113 in the project folder,
   where the libraries resolve), parity 0, unconnected 53 -> 50; angles 0, bend check 0, pad audit 0; planes the same pieces
   (VDD_SW In3 -51 mm2); +3.3V 6.6 -> 6.7 mV. PRTRG (U18.18 to U17.2): no way left; dropped in step 46 (In3 at the corner closed by
   ePaper BUSY and AE1's clear area, the neck full on F.Cu and B.Cu, the west strip's In3 taken by INT, the top band full).
   Board 53df8381 (copy `_u17_35fea22d.kicad_pcb`).
46. PRTRG not connected (Tanapat: "PRTRG ไม่ต้องต่อแล้ว"; asked how to record it, "ตัดออกจาก schematic"; R-V3-53,
   `eco/sch_eco_2026-11-26_prtrg_nc.py`, `pcb_import.py`): no-connects on U17 P0 (pin 2) and U18 PRTRG (pin 18) in place of
   the wire and label. The GNSS starts in normal mode with PRTRG floating. Lost: the deep-sleep wake trigger and the host's
   boot-mode entry, which the TAU1113 datasheet asks designs to keep (reflash: short U18.18 to GND during power-up). ERC
   243 -> 243 the same items; netlist `/PRTRG` gone, nothing else; board: two pad nets, copper identical; DRC 113 -> 113,
   parity 0, unconnected 50 -> 49. BOM.csv unchanged (no part changes). Schematic 5b0cbebb, board 51c71991 (copies
   `_prtrg_3a996de5.kicad_sch`, `_prtrg_53df8381.kicad_pcb` in relayout-c).
47. The load switch's last nets (Tanapat: "วาด load switch ต่อ"; `relayout_2026-11-26_load_switch.py`, `tools/load_switch/`):
   Net-(U25-R1/C1) (C89.1, R76.1, U25.6) and Net-(U25-R2) (U25.1, R77.1), by hand. Three things were in the way:
   - +3.3V ran U25.4 -> R76.2 -> JP4.3 through the R76/C89 column and walled in C89.1. No via fits under the column (U16's
     B.Cu pads), and In2 under U25 is Pack+. U25.4 gets its own +3.3V plane via at (148.20, 110.54), in the via row between
     U16 pads 4 and 3, and the piece R76.2 -> JP4.3 goes.
   - EN_SW's via from step 45 stood between R76.1 and U25.6. It moves under U25's body (150.40, 112.305). VDD_S12's F.Cu run
     there goes; VDD_S12 drops to its B.Cu run at a new 0.5/0.3 via.
   - The GND track R77.2 -> via ran between U25.1 and R77.1. It goes; a GND via at (150.20, 114.00) replaces it. On the C50
     GND line itself the via cut PMID's 0.5 mm In2 strip.
   DRC 113 -> 113 (project folder), parity 0, unconnected 49 -> 46; angles 0, bend check 0, pad audit 0; planes the same
   pieces; VDD_S12 JP4 -> U16 23.8 -> 8.4 mOhm. Board f3fce8f8 (copy `_ls_51c71991.kicad_pcb`).
48. LED step, part 1 (Tanapat: "ต่อไปต่อ LED"; asked, he chose In2 for LED1/LED2 and a trial of In2 for LED4; shown what
   blocks them, "ติดตั้งส่วนที่เสร็จ แล้วค่อยคิด LED1/2/4"; `relayout_2026-11-26_led_part1.py`, `tools/led/`).
   - MCU_TX moved off the B.Cu north of U20, where step 45 had put it over U20's twelve LED outputs. It now runs on F.Cu
     round U18's top beside MCU_RX.
   - LED3 is routed on B.Cu at 0.12 mm. U20's IREF, VCAP and ADDR0 (R47-R48) are routed.
   - Open: ADDR0 to U20.38 (walled in by C69's GND via and track); LED1, LED2 and LED4.
     - The top band is crossed only south of the board's notch at x 122-137, where only In2 is free. The way down to it
       east of the notch is closed by the e-paper booster's vias: GND (137.41, 64.49), (137.66, 63.49); Q5-D
       (138.51, 64.59); C48 (138.01, 65.89); PREVGH (136.31, 66.14).
     - A router left free on In2 cut the +3.3V plane into 6 pieces, and kept to a corridor it routed 1 line of 6.
     - LED4's pads are walled in by the MCU lanes and MOSI on B.Cu.
   DRC 113 -> 113 (project folder), parity 0, unconnected 46 -> 40; angles 0, bend check 0, pad audit 0; planes the same
   pieces. Board bc01adfa (copy `_led1_f3fce8f8.kicad_pcb`).
49. LED step, part 2 (Tanapat: "ต่อ LED ให้เสร็จ", then "ทำต่อจนเสร็จ ... ลากที่ละส่วน ... เช็ค overall ... หัก 45 องศาเท่านั้น";
   `relayout_2026-11-26_led_part2.py`, routes in `tools/led/led_plan.py`, drawn and checked by `tools/hand/hand.py`).
   - LED1, LED2 and LED4 are routed on In2, as he chose. U20 pin 38 (ADDR0) is routed. Every LED line is 0.12 mm.
   - U20's pins 1-6 drop to In2 in two via rows (y 62.75/62.60). LED3 was drawn again above them.
   - The six LED1/LED2 lanes run west under U18, south beside the notch, round its SE corner and along the band.
     The booster's Q5-D via (into L3.2) and C48-Pad2 via, and FPC1.26's GND via (into the pad), moved out of the lanes.
     VDD_BAK hops onto In2 at LED1.
   - LED4 passes the In2 neck between BT1's screw hole and AE1.1's 2 mm area. That neck held the top band's only +3.3V
     link (a 0.15 mm track). A 0.2 mm In2 track under the screw hole now takes that role: the hole's bottom + 0.2 to the
     board edge - 0.2 leaves 0.22 mm.
   - ADDR0: C69's GND via moved into C69.1's centre; F.Cu VDD_BAK above C69 was redrawn straight.
   - DRC 113 -> 113 (project folder), parity 0, unconnected 40 -> 30. angles, bends and pad audit 0. Five new vias in
     pads, all at the centre.
   - +3.3V on In2 is now 2 fill pieces joined by the new track (was 1).
   - DC solver: +3.3V 6.7 -> 7.8 mV at 0.81 A.
   Board 99b87086 (copy `_led2_bc01adfa.kicad_pcb`).
50. GPS step (`relayout_2026-11-26_gps.py`, routes in `tools/gps/gps_plan.py`): the GNSS feed of R-V3-31/R-V3-34 drawn
   again as 7a187ca had it; the parts had not moved.
   - AE1.1 to L4 to L5 is 0.5 mm; L5 to C86 to U18 pin 11 is 0.25 mm. A 45-degree piece inside AE1.1 takes the end to
     the pad's centre (RT-10).
   - Ground vias stand at (153.55, 68.45), (153.50, 66.25) and (152.40, 70.50) (U18 pin 10). The old vias at
     (153.46, 69.75) (now ePaper BUSY/MOSI) and (152.16, 68.16) (rule 7 at U18 pin 12) do not return.
   - No other F.Cu signal is within 1 mm of the feed. Ground vias within 1 mm: 2.
   - DRC 113 -> 113, unconnected 30 -> 26. angles, bends and pad audit 0. AE1: the feed (GNSS_T 1.34 mm) and VDD_SW
     (In3) as before.
   Board 00c6bbd5 (copy `_gps_99b87086.kicad_pcb`).
51. PM bus (`relayout_2026-11-26_pm_bus.py`, `tools/pm_bus/pm_plan.py`): PM_SDA/PM_SCL, U15 to CN1, F.Cu 0.2 mm as 7a187ca had
   them. DRC 113 -> 113, unconnected 26 -> 24; every other check as before. Board 1fc7e41d (copy `_pm_00c6bbd5.kicad_pcb`).
52. C75-C82 middle node (`relayout_2026-11-26_c75.py`): one 0.3 mm F.Cu track as 7a187ca had it. Unconnected 24 -> 23. Board a72d975e.
53. CO read-out block, part 1 (`relayout_2026-11-26_co_part1.py`; every part is DNP). 21 of 23 links joined.
   - Tools: `tools/co/co_pre.py` (hand), the router (`Reports/.../co-2026-11-26/route_batch_e.sh`, In2 at cost 1.0),
     then `tools/co/co_fix.py` (hand).
   - The block sits where B.Cu is striped edge to edge (the BMS lines, ePaper MOSI, BAT+_RS, VDD_BAK, EEPA) and F.Cu
     is crossed by MCU_TX/RX and SCL/SDA. In2 carries CO_RE, CO_CE, CO_VOUT, WE, CO_ZERO and VDD_BAK hops.
   - Vias in pad centres: R70.2 and C76.1 (straight onto B.Cu VDD_BAK), U22.13 (CO_RE).
   - DRC 113 -> 113, unconnected 23 -> 2 (CO_MENB). Every other check as before.
   - +3.3V on In2 still 2 pieces (-38.5 mm2). DC: +3.3V 8.2 mV; Pack+ charger path +0.6 mOhm.
   Board 4cc4804e (copy `_co1_a72d975e.kicad_pcb`).
54. VDD_SW's In3 link through the BT1/AE1 neck (Tanapat marked it on a screenshot: "เช็คอันนี้หน่อย";
   `relayout_2026-11-26_vdd_sw_neck.py`, `tools/ae1/vdd_sw_neck.py`).
   - The 0.3 mm track joins the top band's VDD_SW pour (In3, 123 mm2) to the main pour. It came 1.964 mm from AE1's pads
     (R-V3-31: 2.0). It moved 0.1 mm towards BUSY: 2.06 mm. Only the GNSS feed is left within 2 mm.
   - Installed on Tanapat's save d743dce1: KiCad 10 had added `units`/`pintype`/`ki_fp_filters` metadata, no copper
     change; it was kept. Board b663e021 (copy `_neck_d743dce1.kicad_pcb`).
55. CO_MENB R70.1-U22.2 on In3 (Tanapat: "ใช้ IN3 แทน"; `relayout_2026-11-26_co_menb_local.py`, `tools/co/menb_local.py`).
   - A via in U22.2's centre; R70.1's stub to a via at (144.6, 104.6); In3 between them. Unconnected 2 -> 1.
   - U17.10 has no way out on any layer:
     - F.Cu: the BAT- via, EXP_INT's drop and the CELL- vias.
     - B.Cu: EN_SW, BAT- and EXP_INT.
     - In3: a via in the pad hits ePaper D/C.
   - Tanapat chose option (a): tie MENB to GND in the schematic and drop U17 P7.
   Board 8e23dd3e (copy `_menb_b663e021.kicad_pcb`).
56. MENB to GND (R-V3-54; Tanapat: "เลือก (ก)").
   - Schematic `eco/sch_eco_2026-11-26_menb_gnd.py`: R70 and its VDD_BAK symbol out, U22 pin 2 to GND, a no-connect on
     U17 pin 10. ERC 243 -> 243.
   - Board `tools/co/menb_gnd_board.py` (before `pcb_import`): R70's footprint and CO_MENB's copper out. The via in
     U22.2's centre stays as a GND via. R70.2's VDD_BAK via stays: it links VDD_BAK's In2 diagonal to B.Cu.
   - Then `pcb_import.py` (2 pad nets set). Record: `relayout_2026-11-26_menb_gnd.json` (remove 6, add 1).
   - DRC 113 -> 113, parity 0, **unconnected 0**. Every other check as before.
   - `blocks/co_afe.json` and `co_afe.placed.json` still describe R70 and the CO_MENB label: the drawing is now edited by
     hand there.
   Board c19edce5, schematic 9bdee0d2 (copies `_menbgnd_8e23dd3e.kicad_pcb`, `_menbgnd_5b0cbebb.kicad_sch`).
57. LED4 from U20 pins 16-18 and ground vias beside the GNSS feed (R-V3-55, R-V3-56; Tanapat: "v1 เลือก3แก้ที่เหลือเลย").
   - Before it, nine agents checked the routed board c19edce5, one small scope each: netlist against board, bends,
     AE1 and the feed, plane continuity, current in the two neck links, the LED nets, the CO block, copper that should
     not have changed, the documents. Merged report: `Reports/.../co-2026-11-26/VERIFY-2026-11-26.md`.
   - Found: LED4's In2 lines ran down x 154.75-155.45 in the antenna's clear area and crossed under the feed with no
     ground between; 3 ground vias within 1 mm of the feed where R-V3-34 counts six.
   - Schematic `eco/sch_eco_2026-11-26_led4_out15.py`: LED4 on OUT15-17. ERC 243 -> 243. Then `pcb_import.py` (6 pad
     nets set) and `relayout_2026-11-26_led4_out15.py` (plans `tools/led/led4_east_plan.py`, `tools/gps/gnd_vias_plan.py`).
   - LED4: B.Cu east from pins 16-18 to vias at (152.47, 65.63), (152.81, 65.23), (153.15, 64.83); In2 south at
     x 151.99-152.45, east at y 69.00-69.46, then the old diagonals through the neck (now 0.312 mm apart).
   - Ground vias: (152.95, 66.70); U18 pin 10's centre (151.202, 70.103), for which ePaper MOSI (B.Cu) steps 0.16 mm
     north for 1.5 mm; (161.30, 71.06). `tools/gps/gnd_via_spots.py` shows no other legal spot in the ground area.
   - In1 ground over LED4's crossings under the feed: 0 % -> 100 %. Ground vias within 1 mm of the feed: 3 -> 5.
   - DRC 113 -> 113, parity 0, unconnected 0. +3.3V on In2 still 2 pieces (-9.7 mm2). DC: +3.3V 8.2 -> 8.3 mV.
   Board 993c923e, schematic de6d385b (copies `_led4out15_c19edce5.kicad_pcb`, `_led4out15_9bdee0d2.kicad_sch`).
58. Twelve bends from the same check (`relayout_2026-11-26_bends2.py`, plan `tools/bends/bends_plan.py`).
   - The checker reads what `tools/angles/angles.py` does not: a 90 or 135 degree turn beside a via instead of in its
     centre (3), and a 45-degree piece shorter than the track is wide (10). All on copper from before 2026-11-26.
   - Redrawn: ePaper CS at its via (131.295, 70.607); +3.3V at R39/R40; SDA at (151.35, 70.95) and at (153.579, 104.321);
     VDD_EXP at U17 pins 14/15; GND from C39.1 to U12.4 and at C32.1; +3.3V at CN2.1; Q3's gate; C48.2 to D4.2.
   - Left: the USB shell's 1.0 mm track into USB1.3/USB1.4 (the 0.29 mm pieces lie inside the pads; the straight line
     between the pads is closed by the GND via at (151.262, 134.84)), and 12 branches at pad centres, under the pads.
   - Checker: turns to fix 3 -> 0, short pieces to fix 10 -> 1. DRC 113 -> 113. Every other check as before.
   Board 266bbf57 (copy `_bends2_993c923e.kicad_pcb`).
59. VDD_SW's neck beside USB1 on In3 (`relayout_2026-11-26_vdd_sw_usb_neck.py`, plan `tools/planes/vdd_sw_usb_neck.py`).
   - The main VDD_SW pour (2036 mm2) hung together through one neck 0.254 mm wide at (149.49, 134.63), between the
     clearances of USB1 pad 4 and of C44.1's ground via. The zone's minimum width is 0.25 mm.
   - The via moves from (149.962, 134.29) to (150.197, 134.29), straight above C44.1.
   - The pour now stays whole with every neck under 0.45 mm opened. DRC 113 -> 113. Every other check as before.
   Board 481a6154 (copy `_usbneck_266bbf57.kicad_pcb`).
60. Q6 and NT1 beside the cell fuse F2; no cell-return zone on In2 (R-V3-57; Tanapat: "ถ้าหากว่าย้าย mosfet สีเหลืองแล้ว
   ลดขนาด zone ให้อยู่แถวนั้นหละ", then "ทำเลย").
   - Asked first: would `bat-return` on In1 help? Tried on a copy: +3.3V on In2 becomes one piece, but In1 gets a 93 mm2
     hole under 14 F.Cu nets and U17, and the ground return gets worse (1.8 -> 3.0 mV). Dropped.
   - `tools/west/q6_to_f2_board.py`: Q6 to (102.732, 90.20) and NT1 to (103.55, 92.00), both turned to 270; three F.Cu
     zones reshaped (/CELL- `cell-f2`, /BAT- `bat-q6`, `nt1-gnd`); the second /CELL- zone on F.Cu and `bat-return` on
     In2 removed; the front logo from (104.05, 90.60) to (103.35, 96.60); the labels of Q6 and NT1 to x 104.95.
   - `relayout_2026-11-27_q6_to_f2.py` (plan `tools/west/q6_to_f2_plan.py`): /CELL-'s eight vias out; the gate as a Y
     out of Q6 between its pads and down x 102.732 to R68; the /BAT- sense line down x 104.6 to its via (110.40, 99.90);
     four ground vias 0.5/0.3 round NT1 pad 2 (x <= 103.90: In3 INT at x 104.512, B.Cu VDD_BAK at x 104.40).
   - A first try stood 0.45 mm higher: Q6's pin-1 dot lay on F2's silk outline, and the logo on Q6's pads.
   - +3.3V on In2: 2 pieces -> 1. The top band's feeds: the 0.2 mm track under BT1's screw (0.20 A for 10 K) and the
     west strip (1.16 mm at its narrowest beside BT1's minus pad, 0.73 A for 10 K). U8 to the top band 43.1 -> 16.8 mOhm;
     the track takes 36 % of the band's current, so the band may draw 0.57 A before the track reaches 0.20 A.
   - DC solver: CELL- F2 to Q6 13.2 -> 1.4 mV at 2 A; battery-side copper 28 -> 22 mOhm; ground 1.8 -> 2.3 mV
     (battery) and 5.6 -> 6.5 mV (charge); +3.3V to the farthest load 8.3 -> 4.4 mV.
   - 3D sweep (`tools/clash_sweep.py`, margin 0 and 0.3): the same lists as before. DRC 113 -> 113, parity 0,
     unconnected 0. angles.py 0, bend check 0, AE1, necks, twins as before.
   Board 3fdb56c1 (copy `_q6f2_481a6154.kicad_pcb`).
61. Tanapat's own edit in KiCad, 2026-11-27 (saved 09:06), read and kept as it is.
   - ePaper BUSY on In3 no longer passes the neck north-east of BT1's screw: it goes round the hole on the south-west
     side, (154.062, 69.82) - (154.062, 71.574) - (154.934, 72.446) - (156.688, 72.446) - (157.812, 73.57). It stands
     0.200 mm from the hole's edge, the rule's limit.
   - ePaper MOSI's In3 run beside BT1's plus pad moved from x 158.562 to x 158.182. The VDD_SW strip there (between
     MOSI's clearance and the pad's rule area) is 0.69 mm wide now.
   - VDD_SW on In3: 3 pieces -> 2. The pour itself now passes the neck; the 0.3 mm track of step 54 lies inside it.
     Narrowest width between the top band and U25's side: 0.364 mm at (154.2, 68.45), between the clearance of the
     ground via (153.55, 68.45) and the antenna rule area's west border (x 154.39): 0.31 A for 10 K (IPC-2221, inner).
     The diagonal band by the screw is 0.74 mm at its narrowest, the strip beside BT1 pad 1 0.69 mm.
   - DRC 113, the same items; unconnected 0, parity 0. angles.py 0; only the feed within 2 mm of AE1.
   - Open: MOSI turns 90 degrees at (158.562, 92.54), where the old diagonal meets the new 0.54 mm piece.
   Board 4d646206.
62. L3 and C45 change sides (R-V3-58; Tanapat: "ย้ายจากฝั่งขวามาอยู่ฝั่งซ้ายได้ไหม", then "ทำเลย";
   `relayout_2026-11-27_l3_swap.py`, plan `tools/boost/l3_swap_plan.py`).
   - Start: Tanapat's second save of the morning, board fdb90697. In it he had taken MOSI's 90-degree corner of step
     61 out himself: the In3 diagonal ends at x 158.182 and goes straight up.
   - L3 (139.502, 63.61) -> (138.45, 62.95); C45 (137.982, 62.48) -> (139.75, 63.03). L3's pads to U18's UART pads
     0.41 -> 1.46 mm. A ground via in C45 pad 1's centre (139.75, 63.51); the +3.3V via (139.902, 63.51) and C45's
     old ground via (137.662, 63.49) out. Labels: L3's between its pads, C45's below C45, D5's hidden.
   - Order matters: old copper out, then the parts, then the new copper. In the first try the parts moved first, and
     three GND pieces under L3's new pad came back from the save as Net-(Q5-D).
   - **A first version was installed and taken back within minutes** (board 47b5795d, project DRC 122): C45's
     courtyard lay 0.10 mm inside U18's and D5's silk on L3 pad 2. The scratch DRC had shown these nine items, but the
     lines were cut off the summary that was read, and "the same items" was reported to Tanapat. Since then
     `tools/drcfull.py A.json B.json` prints every differing item and a summary line last, and the scratch check script
     ends with that line.
   - DRC 113 -> 113, item for item; unconnected 0, parity 0. angles.py 0, bend check 0; necks, twins, AE1 and the
     planes as before. +3.3V to the farthest load 4.4 -> 4.7 mV.
   Board 8d3b3a25 (copy `_l3swap_fdb90697.kicad_pcb`).
63. Studied and not done: the display boost at the left end of FPC1 (Tanapat marked the place, x 122-126, y 66-69:
   "ต้องการย้ายมาตรงนี้", then "ลองย้าย diode กับ L ดูก่อน", then "ย้าย q5 มาด้วย"). Nothing on the board changed.
   - Why there: GDR and RESE leave FPC1 at pins 2 and 3 (left end) and run 17.6 and 17.9 mm to Q5; the cell would
     stand 13 mm from the GNSS module instead of 1.5 mm.
   - Only L3 and D5 moved: the switch node would span 15.0 mm (5.1 mm now) and PREVGH 10.8 mm; Q5 stays beside U18.
   - The whole cell (L3, C45, Q5, R43, D5, D3, D4, C48): its pads take 14.4 mm2, 26.8 mm2 with 0.25 mm round each
     part. The front between the slot's edge, C41, R39/R40 and ePaper D/C offers about 5.1 x 2.0 mm, the back 3.4 x
     2.9 mm left of FPC1 pad 26. A new signal via can stand on 3.1 mm2 only: In2 has LED1's and LED2's six lanes at
     y 66.54-67.64, FPC1 pad 26 is ground on the back, R39/R40 and CN2's plug area (`cn2-plug`) close the west.
   - Lanes for the two long outputs would exist on In3 (y 67.04 and y 69.54, GDR's and RESE's today).
   - To do it: move R39, R40, R42, C41 and the +3.3V via, shift ePaper D/C and CS on F.Cu, and know where the
     display's cable lies on the back. Not started.
64. 73 stitching vias between In1 and In4 (R-V3-59; Tanapat: "ตรวจหน่อยว่าต้องเชื่อม GND1 กับ GND2 เข้าด้วยกันไหม ถ้าต้อง
   เชื่อม via ทำเลย"; `relayout_2026-11-27_gnd_stitch.py`, positions by `tools/planes/gnd_stitch.py --plan`).
   - Before: 163 ties; a point of the planes up to 11.3 mm from one; 36 signal vias over 5.08 mm from a ground via.
   - Limits of the tool: every layer's clearances and rule 7; both ground fills present; outside every rule area; not
     under a part; 0.5 mm from power zones; inside +3.3V (In2) and VDD_SW (In3) only with 0.6 mm of copper round the
     clearance hole. A first run without the last three gave 110 vias, 38 of them under parts.
   - After: 236 ties; median 1.74 mm, 95 % 4.30 mm, worst 8.96 mm beside the battery's minus contact; 8 signal vias
     over 5.08 mm.
   - +3.3V on In2 one piece, VDD_SW on In3 two, narrowest widths unchanged. DC: +3.3V 4.7 -> 4.8 mV.
   - **Correction to step 60:** the +3.3V way from the west to the loads east of x 130 (U20, LED3, FPC1, L3) is
     0.84 mm at its narrowest, at (130.3, 69.6) in FPC1's via row, not 1.16 mm: 0.58 A for 10 K. The 1.16 mm point
     beside BT1's minus pad is the narrowest only as far as LED1, LED2 and CN2.
   - DRC 113 -> 113, item for item (`tools/drcfull.py`); unconnected 0, parity 0; angles.py 0; bend check 0.
   Board 8affab19 (copy `_stitch_8d3b3a25.kicad_pcb`).
65. 18 more stitching vias, under the larger parts (R-V3-59, second step; to "ถ้ายอมให้วางใต้ชิ้นส่วนได้ จะเพิ่มได้อีกราว 37 ตัว"
   Tanapat: "ทำเลย"; `relayout_2026-11-27_gnd_stitch_under.py`, positions by
   `tools/planes/gnd_stitch.py --plan OUT --under-parts --keep-clear U12,U10,Y1`).
   - 18, not 37: the first count of 110 was made before the limits on power copper, which still hold.
   - Under: U26 5, U4 4, U6 3, U16 3, CN2 2, CN1 1 (25, 42, 3, 49, 6, 4 vias under them before). Smallest ring-to-pad
     distance 0.16 mm (U16 pads 5 and 7). Vias are tented on both sides (board setup).
   - Kept clear: two-pad parts (F2: R-V3-42; a first trial had two vias between F2's pads and one under C36), U12
     SHT4x (SEN-02), U10 SGP41, Y1 (RF-22). So the gap beside the minus contact stays: 8.96 mm at (106.3, 84.5).
   - After: 254 ties; median 1.60 mm, 95 % 3.95 mm; 178 mm2 beyond 3.7 mm; 8 signal vias over 5.08 mm (unchanged:
     SCL on the sensor finger 6.45 mm, /BAT- and Q3's gate in the east strip 5.97 and 5.85 mm).
   - +3.3V on In2 one piece (0.84 mm), VDD_SW on In3 two (0.36 mm), unchanged. DC: +3.3V 5.9 -> 6.0 mOhm.
   - DRC 113 -> 113, item for item (`tools/drcfull.py`); unconnected 0, parity 0; angles.py 0; bend check 0.
   Board 8395071b (copy `_stitch2_8affab19.kicad_pcb`).
66. The USB pair's uncoupled length under its limit (Tanapat, with the DRC item "Differential uncoupled length too long
   (usb_pair maximum uncoupled length 9.0000 mm; actual 9.1401 mm)": "ตรวจแล้วแก้หน่อย";
   `relayout_2026-11-27_usb_uncoupled.py`).
   - The item: in DRC since his hand route of 2026-11-24 (step 11), which put the tuner's two bumps on D+. The limit is
     a house rule (`project_rules.dru`, set at 9 mm when the pair measured 8.4 mm). KiCad's figure = the longer net's
     length minus the coupled length, both Y legs at USB1 and the C31/C32 stubs counted.
   - Ways weighed: D+'s via nearer the pad row alone leaves the path lengths as they are but raises KiCad's skew
     (it counts both legs) past 0.13 mm before the item clears; both vias without the bumps costs 0.05 to 0.09 mm of
     real skew; raising the limit changes no copper. Taken: D-'s via 0.15 mm north, (152.812, 131.950) ->
     (152.812, 131.800), and the bumps 0.075 mm lower (0.554 -> 0.479 mm), so D+ loses the 0.30 mm D-'s path lost.
   - The ten moved tracks and arcs stay members of the tuning pattern (17 members, arcs r 0.152 mm as before); its
     stored target follows: 47.5676 -> 47.2676 mm (that figure is one path, pad A6 to the series part, vias included).
   - KiCad's figures (probe rules on scratch copies): uncoupled 9.1401 -> 8.7598 mm; D+ 48.9627 -> 48.6627 mm,
     D- 49.0371 -> 48.5871 mm; skew 0.074 -> 0.076 mm (limit 0.13). One path: D- longer by 0.0004 mm before and after.
   - D-'s legs pass the corners of pad A6 (D+) at 0.142 mm (0.248 before; rule 0.1); via to A6 0.292 mm; the GND via
     at (152.350, 132.375) is 0.74 mm from D-'s via.
   - DRC 113 -> 112: that item gone, nothing new (errors 81 -> 80); unconnected 0, parity 0; angles.py 0; bend check 0;
     necks and zone pieces as before. The twin scan counts 23 pairs for 19, all inside the tuning pattern (it does
     not follow arcs; a lower bump brings more of its own pieces within 0.4 mm).
   - `tools/drcfull.py` no longer leaves the pair's item out of its summary: one that comes back is a new item.
   Board 597a1559 (copy `_usbunc_8395071b.kicad_pcb`).
67. Revision 3.1 (Tanapat: "แก้ version ใน REV"; asked which number, he chose 3.1). Text edits of the two files, KiCad
   closed: `rev` 3.0 -> 3.1 and `date` 2026-11-27 in the title blocks of the schematic and the board (the dates read
   2026-01-16 and 2026-05-13), and the board's name text on F.SilkS, "GO-mainboard v3.1". README.md, VERSIONS.md and
   CHANGES-v3.md name the revision 3.1; 3.0 was the first v3 layout, not ordered (wrong, put right in step 70: boards of 3.0 were made).
   - ERC 243 -> 243; DRC 112 -> 112, item for item; unconnected 0, parity 0.
   - Not done: production/ is still the `Airgradient-GO_3.0` set of the first layout (the next set takes the name
     3.1); the schematic's company field reads "Arigradient".
   Board 80d83495, schematic a085c627 (copies `_rev31_597a1559.kicad_pcb`, `_rev31_de6d385b.kicad_sch`).
68. Schematic page arranged again (R-V3-60; Tanapat: "จัดหน้า schematic ใหม่ทั้งหมดให้ดูง่าย อนุญาติให้ย้ายของเดิมได้";
   `eco/sch_eco_2026-11-27_page_layout.py`). One A1 sheet, 16 frames by function; 73 islands and 18 notes moved, each
   island as one piece; 32 labels turned round, 23 parts' Reference/Value placed again. The board is not touched.
   - Netlist the same (225 nets, 782 pins, 214 parts); ERC 243 -> 243, same count per type; DRC 112 -> 112, parity 0;
     sch_lint warnings 120 -> 26.
   Board 80d83495, schematic af58543f (copy `_page_a085c627.kicad_sch`).
69. Five blocks in sub-sheets, the main sheet on A2 again (R-V3-61; Tanapat: "แยกเป็น hierarchacal sheet ได้ไหม";
   `eco/sch_eco_2026-11-27_hierarchy.py`). The board file changes by text only: the 73 footprints of the five sheets
   get the path, sheet name and sheet file of their symbols; the 52 nets that live inside one of those sheets take
   its name (`/LED_1_R` -> `/LEDs/LED_1_R`; list `eco/net_renames_2026-11-27.csv`), 391 places. No copper moves.
   - First every frame was made a sheet (root d8af4693, board 7105ff80, 73 nets renamed) and installed. Tanapat:
     "ไม่เอาไม่ใช่ทุกอันแต่เป็นบาง part ที่ไม่จำเป็นต้องอยู่ใน sheet หลักเท่านั้น". Put back from the copies, then asked which:
     Display, GNSS, LED driver and LEDs, Sensors and connectors, CO sensor AFE.
   - Tried on the way and dropped: every named net through the root (47 "label not connected" errors on the root);
     hierarchical labels in place of the local ones (drawn in line with the wire, they ran into their neighbours).
     Taken: labels as they were, a port column at the left of each sub-sheet.
   - Main sheet: eleven frames and a frame SUB-SHEETS on A2 (the page needs 566.4 x 393.7 mm, all there is); the
     memory module's frame ends left of the title block.
   - Nets the same pin for pin (225 / 782). Board against the new netlist: 790 pads, 0 wrong; 214 footprint links, 0
     wrong; no track or zone on a net the netlist does not have.
   - ERC 243 -> 243, same count per type. DRC 112 -> 112, the same items with the names mapped back; unconnected 0,
     parity 0. net_diff 276 pins, 0 errors, 0 warnings after three tables took the new names.
   - **From here on 52 nets have new names**: a tool of this folder that names a net of the display, GNSS, LED,
     sensor or CO blocks must use `/Display/...`, `/GNSS/...`, `/LEDs/LED_n_c`, `/Sensors/...`, `/CO/...`. The nets of
     the main sheet (battery, charger, MCU) keep their names. The scripts of steps 1 to 68 are records of the board
     as it was named then.
   Board 9d0fb60a, schematic root 1039b1a5 and five sheet files (copies `_hier_80d83495.kicad_pcb`,
   `_hier_af58543f.kicad_sch`).
70. The power planes back from the antenna's clear area (R-V3-62; Tanapat: "ที่ตามที่แนะนำ", read as "do as
   recommended"; `relayout_2026-11-27_gnss_setback.py`). The proposal came with his S11 measurement of a 3.0 board
   (-10.95 dB at 1588 MHz with the fitted parts) and the comparison of the copper round the antenna, 3.0 against 3.1.
   - `tools/ae1/plane_setback.py`: rule area `gnss-antenna-setback` on In2 and In3, the outline of `gnss-antenna`
     grown by 1.0 mm, no pours. +3.3V and VDD_SW end 1.0 mm behind GND and GND2.
   - `tools/ae1/vdd_sw_link.py`: VDD_SW's link through the BT1/AE1 neck drawn to where the pour now is. I had
     proposed to leave it; its two ends stood in pour that the setback takes away. First try: a 0.283 mm cut at the
     outline's corner, which `tools/angles` reads as a square corner (shorter than the 0.3 mm track); the cut is
     0.424 mm now. The whole link lies outside the outline of `gnss-antenna` and under both ground planes.
   - `tools/planes/gnd_stitch.py --fence gnss-antenna` (new mode): ties within 1.5 mm of the outline, gaps along it,
     vias where a legal spot is. Two vias, (153.64, 64.45) and (154.14, 61.65). West edge 5.7 -> 2.8 mm at most;
     the south side stays at 8.1 mm (the neck and LED4: no legal spot).
   - Overall check, before against after: DRC 171 -> 171 with every severity, item for item (112 -> 112 in the
     project folder, where the footprint libraries are found); unconnected 0, parity 0; angles 0, bends 0, necks,
     twins, duplicates, copper ends, vias in pads, AE1's 2.0 mm as before. +3.3V one piece; VDD_SW's top band a piece
     of its own, joined by the link. DC: VDD_SW to JP5 39.4 -> 61.0 mOhm (1.3 mV at 20 mA); +3.3V unchanged.
   - README, VERSIONS and CHANGES said revision 3.0 was not ordered. Boards of 3.0 exist: the one measured is one of
     them. The three lines now say so.
   Board 8c3e6696 (copy `_setback_9d0fb60a.kicad_pcb`, DRC `drc_setback.json`).
Checks after steps 1 to 4: DRC 114 -> 113 (the C38/U26 courtyard item went with re-layout C), parity 0, every net of these blocks one piece but:
the BMS sense taps (R5, R6, R9, C5, C10, C73, R12), Pack+ to U9/C35 (GNSS backup) and U24/C84 (CO LDO), the unfitted joins
(R35, R46, C23) and the +3.3V distribution (the plane comes later).

## Accepted
- 2026-11-24, re-layout C: the charger stands over the S12 (bottom side), against SEN-05's "as far as possible from heat"
  while charging; its charge current returns to NT1 (the cell's minus star point) through the GND planes, 42 mm instead of 6;
  the expander is no longer beside the charger. Tanapat accepted the floorplan with these stated ("ทำเลย").
