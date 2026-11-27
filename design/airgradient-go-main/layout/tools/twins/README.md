# Tools of the twin step (2026-11-25)

How `../../relayout_2026-11-25_twins.json` was made, from the board as Tanapat saved it (a440560c):

    KPY twin_scan.py B [0.8 2 0.5]   # one net routed twice side by side: two tracks of a net on one layer within 0.8 mm
                                     # whose copper path between those points is > 2 x straight + 0.5 mm (zones count)
    KPY overlap_scan.py B            # same-net pieces lying on each other
    KPY inpad_iso.py B               # pieces wholly inside their pad that touch no other track
    KPY twins_fix.py w/b.kicad_pcb   # the fixes (SDA U13/U14, SCL U4.7, the two hand-drawn joins at U4, 21 doubled pieces)
    KPY ../epaper_router/diff_dump2.py START w/b.kicad_pcb out.json

`twin_scan.py` finds the SDA twin at U4.6 on the board before Tanapat's edit (e93a246f) and nothing on the result but what
is meant to be there: the U4 EPAD and display-capacitor combs, USB-C's doubled D+/D- legs, the D+ tuning pattern (its arcs
are not tracks, so its pieces read as unjoined). `overlap_scan.py` still lists CELL-'s three strands out of F2.2: one strap.
