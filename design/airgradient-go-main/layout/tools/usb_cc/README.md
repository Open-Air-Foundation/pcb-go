# Tools of the USB CC and shield step (2026-11-25)

How `../../relayout_2026-11-25_usb_cc.json` was made; `relayout_2026-11-25_usb_cc.py` replays it. On a copy in a folder
with the project files (OLD = ccd19ab5, `Reports/GO-v3-new-layout-2026-11-21/routed-board-2026-11-23/`):

    KPY copy_usb.py OLD w/b.kicad_pcb                 # ../epaper_router/copy_try.py for the three nets, group usb-cc
    GROUP=usb-cc KPY ../gnd_step/prune_g.py w/b.kicad_pcb
    EXTRA=<the three nets> KPY ../epaper_router/obst_dump.py w/b.kicad_pcb o.json; KPY ../gnd_step/pad_via_rule7.py w/b.kicad_pcb o.json
                                                      # then: other nets into _base, islands of the three nets only,
                                                      # the whole board a _rule track obstacle on In3
    python3 ../epaper_router/route.py o.json p.json "Net-(C1-Pad2)" "Net-(USB1-CC2)" "Net-(USB1-CC1)"
    GROUP=usb-cc KPY ../epaper_router/apply_paths2.py w/b.kicad_pcb p.json; KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb usb-cc
    KPY usb_tidy.py w/b.kicad_pcb
    GROUP=usb-cc KPY grp_checks.py START w/b.kicad_pcb   # pours, vias against pads and inner strips

The group is new on purpose: `prune_g.py` drops BOTH items when two items of its group clash, so running it on the
group 'usb' would have taken Tanapat's own D+/D- copper with it.
