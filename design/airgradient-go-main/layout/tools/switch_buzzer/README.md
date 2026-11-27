# Tools of the switch and buzzer step (2026-11-26)

How `../../relayout_2026-11-26_switch_buzzer.json` was made, on a copy in a folder with the project files (OLD = ccd19ab5):

    KPY copy_ui.py OLD w/b.kicad_pcb                 # /IO28, /BUZZ, Q4-B, Q4-C from ccd19ab5, new group 'ui'
    GROUP=ui KPY ../gnd_step/prune_g.py w/b.kicad_pcb
    KPY drop_in3.py w/b.kicad_pcb; KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb ui
    EXTRA=<the six nets> KPY ../epaper_router/obst_dump.py w/b.kicad_pcb o.json; KPY ../gnd_step/pad_via_rule7.py w/b.kicad_pcb o.json
    python3 prep.py o.json <the six nets>             # islands of these nets only, the rest in _base, In3 closed
    python3 ../epaper_router/route.py o.json p.json /QON /IO28 /BUZZ /QON_3V3
    GROUP=ui KPY ../epaper_router/apply_paths2.py w/b.kicad_pcb p.json
    KPY qon_escape.py w/b.kicad_pcb                  # U5.7's 0.3/0.15 via under U5's body (no 0.4 via fits there)
    (obst_dump / prep / route.py for /QON alone, apply_paths2, ep_cleanup)
    KPY ../bends/pad_exits.py w/b.kicad_pcb; KPY ui_tidy.py w/b.kicad_pcb

U5's other control pins (TS, TS_BIAS, ILIM, PMID_GD, CHG_INT, SDA, SCL, CE) are closed in the same way: the router finds
no 0.4 via by them; each needs a hand-placed small via first, as U5.7 got.
