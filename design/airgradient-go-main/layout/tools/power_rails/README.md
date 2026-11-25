# Tools of the power-rails step (2026-11-25)

How `../../relayout_2026-11-25_power_rails.json` was made; `relayout_2026-11-25_power_rails.py` replays it. Run in this
order on a copy named `airgradient-go-main.kicad_pcb` in a folder with the project's `.kicad_pro` and `.kicad_dru`
(KPY = KiCad's Python; `python3` with numpy and Pillow for the router). OLD is the routed board ccd19ab5
(`Reports/GO-v3-new-layout-2026-11-21/routed-board-2026-11-23/airgradient-go-main.kicad_pcb`).

    KPY add_planes.py OLD w/airgradient-go-main.kicad_pcb
    KPY copy_rails.py OLD w/airgradient-go-main.kicad_pcb
    KPY prune_rails.py w/airgradient-go-main.kicad_pcb
    KPY bridge_33.py w/airgradient-go-main.kicad_pcb
    KPY rails_obst.py w/airgradient-go-main.kicad_pcb o.json            # 0.3 mm, vias 0.5/0.3
    python3 rails_route.py o.json p.json
    KPY apply_rails.py w/airgradient-go-main.kicad_pcb p.json 0.5 0.3
    KPY rails_obst.py w/... o2.json 0.4 0.2;  python3 rails_route.py o2.json p2.json +3.3V VDD_SW
    KPY apply_rails.py w/... p2.json 0.4 0.2                            # the VDD_SW link by U18
    W=0.2 MARG=0.01 KPY rails_obst.py w/... o3.json 0.3 0.15;  G=0.025 python3 rails_route.py o3.json p3.json +3.3V
    W=0.2 KPY apply_rails.py w/... p3.json 0.3 0.15                     # R62.2, C59.2/U15.9, FPC1.16
    KPY rails_cleanup.py w/airgradient-go-main.kicad_pcb
    KPY fix_bends.py w/airgradient-go-main.kicad_pcb
    KPY dump_rails.py w/airgradient-go-main.kicad_pcb ../../relayout_2026-11-25_power_rails.json

In the session the second and third router runs were made on the board after the first apply (scratch w4); the router
is deterministic for the same input. `same_copper.py A B` compares all copper of two boards.
