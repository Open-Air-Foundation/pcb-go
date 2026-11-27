# Tools of the angle step (2026-11-26)

How `../../relayout_2026-11-26_angles.json` was made (after `relayout_2026-11-26_charger_s12.py`), on a copy in a folder
with the project files:

    KPY angles.py w/b.kicad_pcb --list        # the check: corners, pieces off the 45-degree grid (visible / hidden
                                              # under their own via), 45-degree cuts shorter than the track width
    KPY fix_angles.py w/b.kicad_pcb [--dry]   # folds out, runs slid or split onto the grid, short cuts grown
    KPY angles.py w/b.kicad_pcb               # exits 0 when every count is 0
    KPY pad_centres.py w/b.kicad_pcb [--dry] [GROUP]   # RT-10: track ends inside a pad carried to its centre

`pad_centres.py` (2026-11-26, Tanapat: "ลากให้มันเริ่มที่จุดกึ่งกลางของ pad สิ") moves an end that stops inside a pad along
its own line, inside the pad, to where a straight or 45-degree jog reaches the centre; failing that it splits the last
piece. `angles.py` counts these as "pad end". `fix_angles_core.py` holds the edit checks both fixers use.
"At the centre" means within 0.01 mm (since the pad-entry step, 2026-11-26): the router grid leaves ends 0.005-0.007 mm
off, and at 0.005 mm `pad_centres.py` drew 55 jogs of 3-10 um. The rest of that step is in `../pad_fix/`.

`geom.py` holds what both share: pieces, nodes (free, or inside a via or pad of their net), the grid test, and the
clearance of a piece to other-net tracks, arcs, vias (copper and hole), pads and track keep-outs.

The bend check (`bends_all.py`, scratch) only looks at corners at free nodes, so it passed a board with 62 pieces off the
grid and 10 cuts that read as square corners. Run `angles.py` with it before reporting a routing step.

Traps met: a track end moved off a via's centre still connects (inside the via's copper) but hides the via's lead, so
`fix_angles.py` never slides an end that sits on a via's centre; a "dead end lying on its own net's copper" rule that
counted pads and vias as cover removed 180 pad-to-via leads: folds are only free dead ends, or pieces wholly inside one via
that leave the via joined on two sides; cuts that share a run must be found again after each change; pcbnew wrappers
compare by pointer and do not hash, so edits are keyed by the script's own piece objects.
