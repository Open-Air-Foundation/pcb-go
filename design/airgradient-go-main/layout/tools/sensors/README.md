# Tools of the sensors step (2026-11-25)

How `../../relayout_2026-11-25_sensors.json` was made; `relayout_2026-11-25_sensors.py` replays it. On a copy in a folder
with the project files (OLD = ccd19ab5):

    KPY copy_sens.py OLD w/b.kicad_pcb                # Net-(U10-VDD), Net-(U14-CS) from ccd19ab5, group sensors
    GROUP=sensors KPY ../gnd_step/prune_g.py w/b.kicad_pcb
    KPY u17_gnd.py w/b.kicad_pcb                      # U17's west GND lead out, EP via in (frees pins 7 and 8)
    EXTRA=<the three nets> KPY ../epaper_router/obst_dump.py w/b.kicad_pcb o.json; KPY ../gnd_step/pad_via_rule7.py w/b.kicad_pcb o.json
                                                      # then: drop the 'bat-return' outline from via/2/_base (the one
                                                      # polygon with bbox x 100.6-112.9, y 84.3-102.9), other nets into
                                                      # _base, islands of the three nets, In3 closed by a _rule box
    python3 ../epaper_router/route.py o.json p.json "Net-(U10-VDD)" "Net-(U14-CS)" "/ACC_INT"
    GROUP=sensors KPY ../epaper_router/apply_paths2.py w/b.kicad_pcb p.json; KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb sensors
    KPY sensors_tidy.py w/b.kicad_pcb

Finding why /ACC_INT failed: route each end to a test island close by (a 0.2 mm square on a free spot). Both ends left
on F.Cu, but U17 stands inside 'bat-return', where `obst_dump.py` forbids vias (In2 power zones are via obstacles by
outline), and F.Cu around U17 is closed in.
