#!/bin/zsh
# whole GND step on a copy: run_gnd.sh DIR   (DIR holds the start board and its project files)
set -e
D=$1; B=$D/airgradient-go-main.kicad_pcb
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
T=/Users/formylife/Documents/Work/AirGradient/PCB/airgradient-go-pcb/design/airgradient-go-main/layout/tools
OLD=/Users/formylife/Documents/Work/AirGradient/Reports/GO-v3-new-layout-2026-11-21/routed-board-2026-11-23/airgradient-go-main.kicad_pcb
q() { grep -v "Debug\|stdpbase" }
$KPY gnd_open.py $B $D/o0.json | q | tail -1
$KPY gnd_copy.py $OLD $B $D/o0.json | q
GROUP=gnd $KPY prune_g.py $B | q
$KPY $T/epaper_router/ep_cleanup.py $B gnd | q | head -1
$KPY gnd_hand.py $B | q
$KPY gnd_open.py $B $D/o1.json | q | tail -1
NORMAL=$(python3 -c "import json; print(','.join(sorted(set(o['pad'] for o in json.load(open('$D/o1.json')) if min(o['w'], o['h']) > 0.3))))")
PADS=$NORMAL W=0.3 $KPY gnd_obst2.py $B $D/g1.json 0.4 0.2 | q | tail -1
$KPY pad_via_rule7.py $B $D/g1.json | q
python3 $T/display_gnd/gnd_route.py $D/g1.json $D/q1.json GND | grep -E "FAIL|done" | tr '\n' ' '; echo
GROUP=gnd W=0.3 $KPY $T/display_gnd/apply_grp.py $B $D/q1.json 0.4 0.2 | q
$KPY gnd_open.py $B $D/o2.json | q | tail -1
REST=$(python3 -c "import json; print(','.join(sorted(set(o['pad'] for o in json.load(open('$D/o2.json'))))))")
[ -n "$REST" ] && { PADS=$REST W=0.15 MARG=0.02 $KPY gnd_obst2.py $B $D/g2.json 0.3 0.15 | q | tail -1
  $KPY pad_via_rule7.py $B $D/g2.json | q
  G=0.025 python3 $T/display_gnd/gnd_route.py $D/g2.json $D/q2.json GND | grep -E "FAIL|done" | tr '\n' ' '; echo
  GROUP=gnd W=0.15 $KPY $T/display_gnd/apply_grp.py $B $D/q2.json 0.3 0.15 | q; }
$KPY $T/epaper_router/ep_cleanup.py $B gnd | q | head -1
$KPY gnd_open.py $B $D/o3.json | q | tail -1
$KPY gnd_fix.py $B | q
$KPY $T/epaper_router/ep_cleanup.py $B gnd | q | head -1
$KPY gnd_open.py $B $D/o4.json | q | tail -1
