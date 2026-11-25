# Tools of the CN3 move (2026-11-25)

How `../../relayout_2026-11-25_cn3_right.json` was made; `relayout_2026-11-25_cn3_right.py` replays it (with the footprint
moves). Order, on a copy in a folder with the project files (START = the board as Tanapat saved it, 564175f6):

    KPY cn3_move.py w/b.kicad_pcb        # CN3, JP6, C40 placed; dangling copper at the old corner out; short copper in
    KPY cn3_orphans.py w/b.kicad_pcb     # the VDD_SW link of the e-paper step (vddsw_link.json), SDA stub, C30's label
    EXTRA=/SCL,/SDA KPY ../epaper_router/obst_dump.py w/b.kicad_pcb o.json; KPY ../epaper_router/pad_via_rule.py w/b.kicad_pcb o.json
                                         # then: other nets' buckets into _base; islands = the bus island and CN3's pad
    python3 ../epaper_router/route.py o.json p.json /SDA /SCL; GROUP=cn3 KPY ../epaper_router/apply_paths2.py w/b.kicad_pcb p.json
    KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb cn3; KPY cn3_tidy.py w/b.kicad_pcb
    KPY ../epaper_router/diff_dump2.py START w/b.kicad_pcb out.json

`cn3_move.py`'s cleanup is `../epaper_router/ep_cleanup.py` limited to a window (the old corner) and five nets instead of a
group. Check each new via against pads on BOTH outer layers: tab 6's first via landed in U16's (S12, bottom side) GND pad 8,
which DRC does not report because the nets match.
