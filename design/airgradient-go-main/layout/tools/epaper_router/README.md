# Tools of the e-paper step (2026-11-25)

How `../../relayout_2026-11-25_epaper.json` was made; `relayout_2026-11-25_epaper.py` replays it. Copies of
`../spi_i2c_router/` set for the panel's nets (group `epaper`, width 0.2 mm, the planes not counted as obstacles), plus:
`sda_off_boost.py`, `vddbak_off_fpc.py` (the two moves of earlier copper), `pad_via_rule.py` (no via on any pad),
`ep_cleanup.py` (dangling copper by what the copper touches; the older `cleanup.py` misses vias that sit on a track's body)
and `diff_dump2.py` (the replay data). Order, on a copy in a folder with the project files (OLD = ccd19ab5):

    KPY copy_try.py OLD w/b.kicad_pcb; KPY prune.py w/b.kicad_pcb
    KPY sda_off_boost.py OLD w/b.kicad_pcb
    EXTRA=/SDA KPY obst_dump.py w/b.kicad_pcb o.json   # then: other nets' buckets into _base, B.Cu box over the converter
    python3 route.py o.json p.json /SDA; GROUP=spi-i2c KPY apply_paths2.py w/b.kicad_pcb p.json
    KPY vddbak_off_fpc.py w/b.kicad_pcb               # then VDD_BAK the same way, B.Cu box under FPC1, only the FPC gap
    KPY obst_dump.py w/b.kicad_pcb o.json; KPY pad_via_rule.py w/b.kicad_pcb o.json
    python3 route.py o.json p.json <capacitor nodes, Q5-D, VCOM, PREVGL, PREVGH, C48, C41> /RESE /GDR
    KPY apply_paths2.py w/b.kicad_pcb p.json; KPY ep_cleanup.py w/b.kicad_pcb epaper; KPY dejog.py ...; KPY tidy_grp.py ...
    VDD_SW link: ../power_rails/rails_obst.py (W=0.2 MARG=0.01, via 0.3/0.15) + rails_route.py (G=0.025) + apply_rails.py
