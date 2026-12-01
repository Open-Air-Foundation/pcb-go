#!/bin/sh
# Re-run the usb-input simulations of GO main 3.1. Run from the repository root:
#   S=<ee-review skill>/scripts KPY=<KiCad's python3> sh design/airgradient-go-main/simulation/usb-input/run.sh
# KPY: the python3 inside KiCad (macOS: /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3).
# S: the folder of assert_check.py (ee-review skill). Needs python3 with numpy, scipy, matplotlib, pillow, and ngspice.
set -eu
here=design/airgradient-go-main/simulation/usb-input
: "${KPY:?set KPY to KiCad's python3}"
: "${S:?set S to the ee-review scripts folder}"
tmp=$(mktemp -d)
# A copy of the project: board, schematic sheets, project and rules. The rules file is git-ignored; its source is
# design/airgradient-go-main/layout/project_rules.dru. Never write into PCB/.
cp PCB/airgradient-go-main/*.kicad_pcb PCB/airgradient-go-main/*.kicad_sch PCB/airgradient-go-main/*.kicad_pro "$tmp"/
[ -f PCB/airgradient-go-main/airgradient-go-main.kicad_dru ] && cp PCB/airgradient-go-main/airgradient-go-main.kicad_dru "$tmp"/ \
    || cp design/airgradient-go-main/layout/project_rules.dru "$tmp"/airgradient-go-main.kicad_dru
# Geometry with the zone fills saved in the board (pcbnew prints PCB_VIA::GetWidth asserts on stderr: noise)
"$KPY" "$here/dump.py" "$tmp/airgradient-go-main.kicad_pcb" "$tmp/board.json" 2>/dev/null
python3 "$here/sw_check.py" "$tmp/board.json" "$here/sw_node.json" > "$here/sw_node.txt"
python3 "$here/vbus_copper.py" "$tmp/board.json" > "$here/vbus_copper.txt"
python3 "$here/ts_thresholds.py" > "$here/ts_thresholds.txt"
python3 "$S/assert_check.py" "$here/usb-input.json" --blocks design/airgradient-go-main/blocks || true
python3 "$here/sweep.py" > /dev/null
rm -r "$tmp"
