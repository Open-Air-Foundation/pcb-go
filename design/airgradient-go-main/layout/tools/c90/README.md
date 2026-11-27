# Tools of the C90 step (2026-11-25)

    KPY cap_via_only.py B [6]   # caps whose non-GND pad reaches the nearest same-net IC pin (<= 6 mm) only through vias;
                                # outer zones count as surface copper, but a pad on thermal spokes is not "in" the fill:
                                # check a hit by pad-to-fill overlap (C66/U19.6 were joined by the SYS F.Cu zone)
    KPY via_pairs.py B [2]      # same-net vias (not GND) within 2 mm whose surface copper does not join them
    KPY c90_fix.py w/b.kicad_pcb
    KPY ../epaper_router/diff_dump2.py START w/b.kicad_pcb out.json   # -> ../../relayout_2026-11-25_c90.json

Of the look-alikes the scans list, these stay: C2's SW side through vias (BQ25628 SLUSEG4C 11.1 item 6 asks for vias),
C89 and JP4 on VDD_SW (unrelated taps on the pour), R34 on VBUS (not a bypass), U3's /BAT- caps (gauge-gnd plane),
C9.1 to U3.C2 (inner WCSP ball, via in pad), and the nets not routed yet.
