# Tools of the charger and S12 signal step (2026-11-26)

How `../../relayout_2026-11-26_charger_s12.json` was made, on a copy in a folder with the project files (OLD = ccd19ab5):

    KPY copy_s12.py OLD w/b.kicad_pcb; GROUP=chg-sig KPY ../gnd_step/prune_g.py w/b.kicad_pcb
    KPY drop_in3.py w/b.kicad_pcb; KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb chg-sig
    KPY charger_place.py w/b.kicad_pcb        # R10/R18/R19 by U5's pins, REGN branch out, Pack+ via moved, TS via,
                                              # QON trimmed, charger-pgnd and SYS notched, CHG_INT and SDA vias
    KPY hand_escapes.py w/b.kicad_pcb         # REGN, ILIM, TS (R18.1 via, run to NTC1), CE and SCL lanes
    EXTRA=<nets> VIA=0.3 IN2_OK='Pack+,PMID,SYS,/CELL-' KPY obst_v.py w/b.kicad_pcb o.json
    KPY ../gnd_step/pad_via_rule7.py w/b.kicad_pcb o.json; python3 prep.py o.json <nets>
    python3 route_v.py o.json p.json <TS_BIAS, PMID_GD, TS, ILIM, SCL, SDA, CHG_INT, QON, Q2-D, EEPA, U16-EN>
    GROUP=chg-sig VIA=0.3 DRILL=0.15 KPY apply_v.py w/b.kicad_pcb p.json; KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb chg-sig
    KPY ../bends/pad_exits.py w/b.kicad_pcb; KPY charger_tidy.py w/b.kicad_pcb

Copies of the e-paper router for this step: `obst_v.py` (only the EXTRA nets; via size VIA; In2 zones named in IN2_OK
are no via obstacle by outline), `route_v.py` (without its skip of U5.12/U5.13), `apply_v.py` (via size VIA/DRILL).
`prep.py`: islands of the given nets only, the rest in _base, In3 closed, BT1-'s pad area and the In3 VDD_SW neck by U17
kept out. `fp_spot.py`: free spots for a small part near a point. `zoom.py`, `cy_map.py`: pictures (copper with nets;
courtyards).

Traps met: the router's 0.3/0.15 vias kept 0.22 mm off pads, under the 0.2 mm hole clearance (two moved by hand); a via
on a narrow neck of In3's VDD_SW pour cut 40 mm2 off it without changing the piece count (compare fill areas); in pcbnew
Python `o is not t` is always true for two wrappers of one item (compare m_Uuid), and a deleted item looked at again
crashes it (delete after the loop).
