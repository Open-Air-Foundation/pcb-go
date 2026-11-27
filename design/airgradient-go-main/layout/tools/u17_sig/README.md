# Tools of the U17 step (2026-11-26)

How `../../relayout_2026-11-26_u17.json` was made (intake.md step 45). Starting board: 35fea22d. The whole run is
`Reports/GO-v3-new-layout-2026-11-21/u17-place-2026-11-26/pipeline.sh`, on a copy in a folder with the project files.

- `rip_local.py BOARD X0,Y0,X1,Y1 NETS`: removes these nets' pieces that have an end, or a via, in the box. It then removes
  the pieces that no longer reach a pad of their net. "Reach" means copper overlapping on a shared layer, zones included.
  A first version compared end points only. It took whole chains out, because a track may end anywhere inside a via's
  ring. U5-TS lost 30 mm that way in a trial.
- `ae1_keepout.py o.json BOARD`: adds AE1's clear area to a router input: 2.0 mm round its pads on every layer (R-V3-31).
  The rule area `gnss-antenna` keeps out pours only. The pads come from the board: 3.0 x 1.2 mm, the part turned 91.5°.
  A first version had them as 1.2 x 3.0.
- `corner_rules.py o.json BOARD`: ae1_keepout plus the GNSS feed's way on F.Cu, kept free 1 mm (R-V3-31). MODE=mcu closes
  B.Cu in the neck and MODE=b closes F.Cu there. Neither mode is used in the final run.
- `mcu_east.py BOARD GROUP`: MCU_TX/RX by hand, from vias east of U20 through the neck and down the strip. The B.Cu lanes
  are 0.12 mm wide. The docstring holds the clearances.
- `neck_pair.py`, `strip_lanes.py`: the earlier board's MCU pair in the neck (F.Cu) and SCL/SDA's strip lanes. Tried and
  dropped: with MCU on F.Cu, SCL and SDA have no way down the strip, because B.Cu has the BAT+ pour at y 92-94 and there is
  no room for a via between lanes 0.26 mm apart.
- `u17_west.py BOARD GROUP`: INT's last part, CHG_INT and U5-TS by U17, by hand. The pieces between the vias are 0.15 mm,
  because the 0.2 mm hole clearance needs 0.275 mm from a 0.15 mm hole's centre.
- `pad_vias.py BOARD GROUP REF.PAD ... [U25]`: a via at a pad's centre, and U25.5's escape. That escape's via blocked the
  load switch's R1/C1 link and was replaced in the load switch step (`../load_switch/`). It does not check inner
  layers: a via in U17.7 shorted ePaper D/C on In3, and one in R33.1 shorted ACC_INT on B.Cu. Run DRC after it. The
  final run uses it for U17.9 and U25 only.
- `u18_pins.py BOARD GROUP`: U18 pins 2/3. The old stubs go, and MCU_TX runs into pin 3's centre.
- `en_sw_via.py`, `u17_try.py`: the first escape idea for EN_SW (a notch in the /BAT- pour) and the trial move of U17's
  group. Not used.

Router changes made in this step:
- `esp_sig/prep_esp.py`: `IN3_BOX=x0,y0,x1,y1` opens In3 only inside a box, with OPEN_IN3.
- `charger_sig/obst_v.py`, `esp_sig/obst_e.py`, `charger_sig/apply_v.py`, `esp_sig/apply_e.py`: `TRKW` sets the track
  width (default 0.2).

What the router cannot do here:
- It keeps 0.025 mm more than the board's clearances, so it packs two lanes where three fit by hand.
- It does not plan lane order, so one net takes the lane another one needs.
- It does not see pour connectivity: EN_SW with In3 open cut off JP7's VDD_SW via.
- `ep_cleanup.py` removes a hand via that the router's joins make redundant (MCU_TX at (154.00, 64.00)).
