# Tools of the ESP32 signal step (2026-11-26)

How `../../relayout_2026-11-26_esp_signals.json` was made (Tanapat: "ลาก signal ของ esp32 ให้เสร็จ"; then, asked how, "ใช้ In2
ช่วงสั้น ๆ"), from his save 8a81b2b1, on a copy in a folder with the project files. The whole run is
`Reports/GO-v3-new-layout-2026-11-21/esp-signals-2026-11-26/pipeline.sh`:

    KPY hand_xtal.py w/b.kicad_pcb            # crystal lines by hand; BUZZ's F.Cu run between U4 and Y1 out
    EXTRA=/BUZZ,/EXP_INT,/EXP_RST VIA=0.3 IN2_OK='Pack+,PMID,SYS,/CELL-' KPY ../charger_sig/obst_v.py w/b.kicad_pcb oA.json
    KPY ../gnd_step/pad_via_rule7.py w/b.kicad_pcb oA.json; python3 prep_esp.py oA.json w/b.kicad_pcb <nets>
    python3 ../charger_sig/route_v.py oA.json pA.json /BUZZ /EXP_INT /EXP_RST          # F.Cu and B.Cu only
    GROUP=esp-sig VIA=0.3 DRILL=0.15 KPY ../charger_sig/apply_v.py w/b.kicad_pcb pA.json
    EXTRA=<the six nets> ... KPY obst_e.py w/b.kicad_pcb oB.json; pad_via_rule7; prep_esp.py
    L2=1.5 python3 route_e.py oB.json pB.json /MCU_TX /MCU_RX /EXP_RST /EXP_INT /U0TXD /U0RXD   # In2 as a third layer
    GROUP=esp-sig VIA=0.3 DRILL=0.15 KPY apply_e.py w/b.kicad_pcb pB.json
    KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb esp-sig; ../bends/pad_exits.py; ../angles/fix_angles.py
    KPY ../angles/pad_centres.py; KPY esp_tidy.py w/b.kicad_pcb; KPY ../angles/pad_centres.py
    (then group 'esp-sig' dissolved and its copper unlocked: the board has no groups since 8a81b2b1)

- `prep_esp.py`: the router's input for these nets: In3 closed, nothing within 0.5 mm of the XTAL_32K lines on F.Cu (RT-08),
  no track or via under Y1's courtyard on any layer (RF-22), and no In2 track in the +3.3V plane's two strips beside the
  battery cut-out (x < 106.6 and x > 157.3, y 70-98): the plane's north and south halves meet only there.
- `obst_e.py`, `route_e.py`, `apply_e.py`: copies of `../charger_sig/obst_v.py`, `route_v.py`, `apply_v.py` with In2 as a
  routing layer (cost L2, default 1.5; via cost VIA_COST). The +3.3V plane yields to tracks like the other planes; In2's
  power strips (VBUS, Pack+, PMID, SYS, CELL-, BAT+_RS, SW) stay obstacles by outline.
- `copy_esp.py`, `drop_in3.py`: copy the routed board's copper of these nets (the parts stand as they did). Tried first:
  almost all of it clashed with re-layout C's copper (CHG_INT, ACC_INT, EEPA, TS, GND vias, the In2 VBUS strip), so the
  pipeline lays the nets anew.

Why In2: on F.Cu and B.Cu alone the router left EXP_INT (U4.10), EXP_RST (U4.35) and MCU_RX open and took U0TXD/U0RXD 60 mm
with 8 vias each: U4's top row is closed by ePaper D/C above and CHG_INT below, its bottom-row pad 10 by QON_3V3 and SCL,
and the long B.Cu runs north of U4 cross every way north. In3 open instead cost the VDD_SW pour 169 mm2 and split it.

Missed here, found in the U17 step (intake.md 45, `../u17_sig/`): MCU_TX/MCU_RX ran on a B.Cu diagonal through AE1's
clear area (R-V3-31: 2.0 mm on every layer). The rule area `gnss-antenna` forbids pours only, so neither the router nor DRC
saw it. Both lines were redone there; for any routing near U18, add `../u17_sig/ae1_keepout.py` to the router input.

Traps met: `route_v.py`'s via step tries `range(3)` layers; with In2 added B.Cu dropped out of reach (fixed in `route_e.py`:
`range(len(LAY))`); a plane split shows only as a second fill piece (check every plane's piece count after each run); a
router that leaves a via 0.05 mm short of a pad's centre leaves a stub in the pad after `pad_centres.py` (`esp_tidy.py`).
