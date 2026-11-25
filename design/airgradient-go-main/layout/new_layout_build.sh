#!/bin/sh
# The placed board of the new layout, made again from the stripped board (commit 2b22412) and the schematic.
# Run from the repository root with the board and the schematic closed in KiCad.
set -e
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
SKILL=$HOME/.claude/skills/pcb-design/scripts
SCH=PCB/airgradient-go-main/airgradient-go-main.kicad_sch
B=PCB/airgradient-go-main/airgradient-go-main.kicad_pcb
L=design/airgradient-go-main/layout
OLD=$(mktemp -t v3reroute).kicad_pcb

git show 2b22412:$B > $B                                    # the board with the ten fixed parts only
git show v3-reroute:$B > "$OLD"                             # the footprints as v3-reroute had them
$KPY $SKILL/pcb_import.py $SCH $B --blocks design/airgradient-go-main/blocks
python3 $L/plan.py > $L/placement.json
# pcb_place.py ends with an error status while it has overlaps to report: here those of the library's larger
# courtyards (U7), which go when the old footprints come back in the next step
$KPY $SKILL/pcb_place.py $B --spec $L/placement.json || true
$KPY $L/silk_carry_over.py $B "$OLD"
$KPY $L/cable_areas.py $B
# first round: also the three new parts and the labels v3-reroute had hidden
$KPY $L/silk_fix.py $B D6,Q7,R78,R76,U24,C79,R72,R73,C84,U23,C90,C89,R77,C88,C87,C75,R41,C65
$KPY - $B <<'PY'
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for r in ("U16", "BT1", "FPC1", "CN1", "CN2", "SW1", "SW2", "USB1", "U12", "U4", "LED1", "LED2", "LED3", "LED4"):
    b.FindFootprintByReference(r).SetLocked(True)
pcbnew.SaveBoard(sys.argv[1], b)
PY
rm -f "$OLD"
