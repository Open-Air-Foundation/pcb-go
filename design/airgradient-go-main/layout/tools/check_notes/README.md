# Tools of the whole check and its two fixes (2026-11-25)

The whole check of board ac53bf7e (summary in Reports/GO-v3-new-layout-2026-11-21/check-2026-11-25-ac53bf7e, outside the
repo) used these beside DRC, ERC, the power-path solver and the signal scripts:

    KPY net_vs_board.py sch.net B     # schematic netlist (kicad-cli sch export netlist --format kicadsexpr) vs every pad
    KPY copper_ends.py B              # free track ends, vias joining < 2 things, vias in or within 0.05 mm of an SMD pad
    KPY necks.py B [0.05]             # zone fill that hangs on a neck < 2 x D (deflate the UNFRACTURED fill: a fractured
                                      # fill's zero-width slits split under deflation and give false pieces)
    KPY ref_plane2.py B [0.5]         # signal runs off their GND plane (F.Cu->In1, B.Cu/In3->In4), via clearances left out

`../../relayout_2026-11-25_check_notes.json` from `fix_notes.py w/b.kicad_pcb 148.76` (the rule area's east edge; 149.0
was tried and gave nothing more), then `../epaper_router/diff_dump2.py`. `fill_dump.py` + `fill_draw.py` draw the inner
fills of a box (In1, In2, In4) with holes, vias and rule areas.
