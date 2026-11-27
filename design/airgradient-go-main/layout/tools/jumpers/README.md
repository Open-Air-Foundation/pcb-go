# Tools of the jumper step (2026-11-25)

    KPY jp_spot.py B REF X,Y RADIUS [CU] [--flip]   # free spots for a 3-pad jumper near (X, Y): the footprint is moved in
        # memory; courtyard clear of others and of no-footprint areas, pads >= CU from other-net copper on its side (fills
        # count), in-pad vias 0.5/0.3 >= CU from other-net copper on every layer (planes do not count: they clear round a
        # via) and in their own net's fill on In3 (VDD_SW) and In2 (+3.3V). --flip searches the other side. Slow: ~1 min for
        # a 4.5 mm radius at a 0.1 mm grid.
    KPY jp3_move.py w/b.kicad_pcb                   # the move; then ../epaper_router/diff_dump2.py -> ../../relayout_2026-11-25_jp3.json

JP5 (VDD_GPS, U18) has no spot within 8 mm of U18.8 on F.Cu nor within 4 mm of C65 on B.Cu; moving it needs other parts
moved first.
