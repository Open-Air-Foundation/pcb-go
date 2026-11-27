# Tools of the SDA-through-U10.3 step (2026-11-25)

How `../../relayout_2026-11-25_sgp_sda.json` was made, after `relayout_2026-11-25_twins.py` (pcb-layout-rules
`routing-quality.md` §Blocked best path: name the blocker, move it the least, check both places):

    KPY sgp_sda.py w/b.kicad_pcb 152.1 132.45   # SDA redrawn, the blocking vias left in place (shows the clash)
    KPY find_gnd.py w/b.kicad_pcb 0.15          # nearest spot for the 'usb' GND via: copper >= 0.15, hole >= 0.2 mm
    KPY sgp_sda.py w/b.kicad_pcb 152.35 132.375 # on a fresh copy: SDA, U10-VDD via 0.35 mm west, GND via to that spot
    KPY local_clear.py w/b.kicad_pcb /SDA 148.6,131.7,152,134.3 152.35,132.375 150.762,134.29   # clearances of both places
    KPY ../epaper_router/diff_dump2.py START w/b.kicad_pcb out.json

Trap: a via that is not "free" and overlaps a track of another net takes that net when the board is saved (the GND via left
on the new SDA drop came back as /SDA). Move it clear before saving and set its net after the move.
