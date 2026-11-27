# Tools of the watchdog and memory step (2026-11-26)

How `../../relayout_2026-11-26_wd_mem.json` was made, on a copy in a folder with the project files (OLD = the routed board
ccd19ab5, `Reports/GO-v3-new-layout-2026-11-21/routed-board-2026-11-23/airgradient-go-main.kicad_pcb`):

    KPY copy_wd.py OLD w/b.kicad_pcb; GROUP=wd-mem KPY ../gnd_step/prune_g.py w/b.kicad_pcb
    KPY drop_in3.py w/b.kicad_pcb; KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb wd-mem
    KPY cs_free.py w/b.kicad_pcb                 # NAND CS's F.Cu diagonal out (it crossed SCLK, MISO, MOSI)
    EXTRA=<nets> VIA=0.3 IN2_OK='Pack+,PMID,SYS,/CELL-' KPY ../charger_sig/obst_v.py w/b.kicad_pcb o.json
    KPY ../gnd_step/pad_via_rule7.py w/b.kicad_pcb o.json; python3 ../charger_sig/prep.py o.json <nets>
    python3 ../charger_sig/route_v.py o.json p.json "/NAND SCLK" "/NAND MISO" "/NAND MOSI" "/NAND CS" /SD_DAT2 /SD_DAT1 /WD_RST
    GROUP=wd-mem VIA=0.3 DRILL=0.15 KPY ../charger_sig/apply_v.py w/b.kicad_pcb p.json
    KPY ../epaper_router/ep_cleanup.py w/b.kicad_pcb wd-mem; KPY ../bends/pad_exits.py w/b.kicad_pcb
    KPY ../angles/fix_angles.py w/b.kicad_pcb; KPY wd_mem_tidy.py w/b.kicad_pcb

Route order matters: SCLK first gets the straight F.Cu line from U26.5 to R64 (no via); MOSI first would get it instead
and SCLK two vias. One of the three has to cross the others (U26's pin order against the R64/R66/R67 column).

Trap met: taking a via out can make plane necks. CS's old via (0.5 mm) left a hole in In1 and In2 bounded by the MOSI and
MISO vias; without it the planes flowed in through four necks 0.034-0.088 mm (DRC "connection width", which names only
the zone, not the place). Found by putting the via back in a copy (each new via out in turn changed nothing). Rule area
`cs-old-via-lobe` keeps the planes as they were.
