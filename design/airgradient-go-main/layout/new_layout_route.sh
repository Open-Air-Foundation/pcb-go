#!/bin/sh
# The routed board of the new layout, made again from the placed board (new_layout_build.sh). About six minutes.
# usage, from the repository root, with the board closed in KiCad:
#   sh design/airgradient-go-main/layout/new_layout_route.sh [PLACED.kicad_pcb [V3_REROUTE.kicad_pcb]]
# PLACED: a copy of the placed board; the routing starts from it every time and writes the project's board.
# It defaults to new_layout_placed.kicad_pcb beside this script. The second file defaults to the board of branch
# v3-reroute, whose copper is carried over.
# Steps: planes -> hand routes (route.json) -> copper of v3-reroute -> pad vias -> joins for the fitted parts ->
# joins for the unfitted parts -> dead ends out -> tidy -> ground stitching -> the last links of GND and VDD_SW.
set -e
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
KCLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
SKILL=$HOME/.claude/skills/pcb-design/scripts
P=PCB/airgradient-go-main
B=$P/airgradient-go-main.kicad_pcb
L=design/airgradient-go-main/layout
PLACED=${1:-$L/new_layout_placed.kicad_pcb}
OLD=$2
T=$(mktemp -d)
if [ -z "$OLD" ]; then OLD=$T/v3reroute.kicad_pcb; git show v3-reroute:$B > "$OLD"; fi
q() { grep -v "traits\|wxApp\|Debug\|^$" || true; }

# the project's custom rules (the repository's .gitignore leaves *.kicad_dru out, so their source is project_rules.dru)
cp $L/project_rules.dru $P/airgradient-go-main.kicad_dru

# a copy of the project for the checks, with the two dangling checks on (the project ignores them)
D=$T/drc; mkdir -p "$D"
cp $P/airgradient-go-main.kicad_dru $P/fp-lib-table $P/sym-lib-table "$D"/
python3 - $P/airgradient-go-main.kicad_pro "$D"/airgradient-go-main.kicad_pro <<'PY'
import json, sys
pro = json.load(open(sys.argv[1]))
pro["board"]["design_settings"]["rule_severities"].update(track_dangling="warning", via_dangling="warning")
json.dump(pro, open(sys.argv[2], "w"), indent=2)
PY
drc() { cp $B "$D"/ && $KCLI pcb drc --severity-all --refill-zones --format json --output "$1" "$D"/airgradient-go-main.kicad_pcb >/dev/null 2>&1 || true; }
join() { g=$1; shift; $KPY $L/new_layout_join.py $B --group $g "$@" 2>&1 | q | grep "no way\|not joined" || true
         $KPY $SKILL/pcb_route.py $B --spec $L/route_joins.json --groups $g 2>&1 | q | tail -1; }

cp "$PLACED" $B
python3 $L/new_layout_routes.py
$KPY $L/new_layout_planes.py $B "$OLD" 2>&1 | q | tail -1
$KPY $SKILL/pcb_route.py $B --spec $L/route.json \
    --groups "$(python3 -c "import json;print(','.join(json.load(open('$L/route.json'))['groups']))")" 2>&1 | q | tail -1 | cut -c1-200
$KPY $L/new_layout_copper.py $B "$OLD" "$D" 2>&1 | q | tail -6
$KPY $SKILL/pcb_route.py $B --spec $L/route.json --groups pad-vias 2>&1 | q | tail -3

# the joins: what the fitted parts need first, with the long lines of the rails at the head; then the unfitted
# parts, in an order that leaves none of them shut in (new_layout_join_order.py finds it and keeps it in
# unfitted_order.txt)
rm -f $L/route_joins.json
join joins-long --fitted --nets "/ePaper RES,/MCU_TX,/MCU_RX,/PRTRG,Pack+,/SCL,/SDA,/INT,/EN_SW,/U0RXD,/U0TXD"
join joins --fitted
join joins-tight --fitted --tight
KPY=$KPY SKILL=$SKILL python3 $L/new_layout_join_order.py $B

$KPY $L/new_layout_cleanup.py $B "$D" 2>&1 | q | tail -3
# pcb_tidy.py moves unlocked tracks only: the joins are unlocked for it (it squares their acute junctions and widens
# them to the class width where that clears), the hand routes and the carried copper stay locked
lock() {
$KPY - $B $1 <<'LOCK' 2>&1 | q
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for g in b.Groups():
    if g.GetName().startswith("route:joins"):
        for it in g.GetItems():
            it.SetLocked(sys.argv[2] == "on")
pcbnew.SaveBoard(sys.argv[1], b)
LOCK
}
lock off
$KPY $SKILL/pcb_tidy.py $B 2>&1 | q | grep -v "corner left\|acute junction" | tail -6
lock on
$KPY $L/new_layout_cleanup.py $B "$D" 2>&1 | q | tail -3
drc "$T"/before_stitch.json
$KPY $SKILL/pcb_route.py $B --spec $L/route.json --groups stitch 2>&1 | q | tail -1
$KPY $L/new_layout_stitch_check.py $B "$D" "$T"/before_stitch.json 2>&1 | q | tail -2
# the pours of GND and VDD_SW that the new tracks cut off from their net
join joins-planes --nets "VDD_SW,GND"
join joins-planes-tight --tight --nets "VDD_SW,GND"
$KPY $L/new_layout_cleanup.py $B "$D" 2>&1 | q | tail -3
# the board is saved with its zones filled for the copper as it now is
$KPY - $B <<'FILL' 2>&1 | q
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
FILL
drc "$T"/route_drc.json
python3 - "$T"/route_drc.json <<'PY'
import collections, json, sys
d = json.load(open(sys.argv[1]))
c = collections.Counter(v["type"] for v in d["violations"])
print("DRC:", ", ".join(f"{n} {t}" for t, n in sorted(c.items())) or "no violations")
print("unconnected:", len(d.get("unconnected_items", [])))
PY
rm -rf "$T"
