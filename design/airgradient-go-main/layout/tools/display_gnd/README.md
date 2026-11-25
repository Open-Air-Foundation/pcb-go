# Tools of the display GND step (2026-11-25)

How `../../relayout_2026-11-25_display_gnd.json` was made; `relayout_2026-11-25_display_gnd.py` replays it (and sets
the rule area `l2-noplane` to F.Cu only). Order, on a copy in a folder with the project files:

    KPY l2_scl.py w/b.kicad_pcb                      # l2-noplane to F.Cu only, SCL's run beside L2 out
    EXTRA=/SCL KPY ../epaper_router/obst_dump.py w/b.kicad_pcb o.json
                                                     # then: other nets' buckets into _base, L2's body + 1.0 mm closed
    python3 ../epaper_router/route.py o.json p.json /SCL; GROUP=spi-i2c KPY ../epaper_router/apply_paths2.py w/b.kicad_pcb p.json
    REFS=FPC1,C41,C43,C45,C49,C51,C53,C54,C55,C58,D4,R42,R43 KPY gnd_obst.py w/b.kicad_pcb g.json 0.4 0.2
    python3 gnd_route.py g.json q.json GND; GROUP=display-gnd KPY apply_grp.py w/b.kicad_pcb q.json 0.4 0.2
    KPY gnd_bus.py w/b.kicad_pcb                     # the capacitor row under FPC1 on one track
    PADS=C43.1,C58.1,C53.1,C51.1,C49.1,FPC1.8,FPC1.17 W=0.2 MARG=0.01 KPY gnd_obst.py w/b.kicad_pcb g2.json 0.3 0.15
    G=0.025 python3 gnd_route.py g2.json q2.json GND  # keep only the records with a via or a B.Cu piece, then apply_grp
                                                     # (FPC1.8 finds no path: fpc8.py below)
    KPY fpc8.py w/b.kicad_pcb                        # FPC1 pin 8 by hand: via under the pad, CS and VDD_BAK dip
    KPY gnd_fix.py w/b.kicad_pcb; KPY scl_fix.py w/b.kicad_pcb   # a loop and two jogs out
    KPY ../epaper_router/diff_dump2.py START w/b.kicad_pcb out.json

`gnd_obst.py` is `../power_rails/rails_obst.py` for GND: the target is where the In1 and In4 fills are both GND, each
listed pad (`REFS`, or single pads in `PADS`) is an island of its own, and GND tracks and vias already on the board count
as target copper. `gnd_route.py` is `../power_rails/rails_route.py` with GND among the plane nets. `apply_grp.py` is
`../power_rails/apply_rails.py` with the group from `GROUP` (made when missing). Checks between steps: DRC against the
start, `ep_cleanup.py`, scratch `loops.py` (loops and spurs per group) and `bends_all.py`.
