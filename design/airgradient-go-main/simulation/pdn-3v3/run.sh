#!/bin/sh
# +3.3V PDN and DC power path of the GO main board 3.1 (commit 35a7ebf, board sha1 8c3e6696).
# Port of Reports/GO-v3-new-layout-2026-11-21/power-path-2026-11-24 (DC solver, maps, heat, parts budget) and of
# Reports/GO-v3-layout-2026-11-04/power-path-2026-11-06/droop_3v3.py (load step), now ngspice benches with ee-review.
#
# usage, from this folder:
#   sh run.sh BOARD.kicad_pcb     a copy of the project board whose zones are filled with its own .kicad_pro and
#                                 .kicad_dru beside it (dump.py --fill refills the zones in memory, the file is not written)
#   sh run.sh --json board.json   a geometry dump made by dump.py before
# Big files (board.json, out.json, out.npz) go to $WORK (default ./work, not for the repository).
# Needs: KiCad's Python (pcbnew) for the dump, python3 with numpy, scipy, matplotlib, Pillow; ngspice; ee-review's
# assert_check.py at $S (default ~/.claude/skills/ee-review/scripts).
set -e
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
WK=${WORK:-work}
S=${S:-$HOME/.claude/skills/ee-review/scripts}
mkdir -p "$WK"
if [ "$1" = "--json" ]; then BJ="$2"; else $KPY dump.py "$1" "$WK/board.json" --fill 2>/dev/null; BJ="$WK/board.json"; fi

# DC: every power net at its design current, then the PDN copper for the benches
python3 pp_run.py "$BJ" "$WK/out" | tee out.txt
python3 pdn_extract.py "$BJ" pdn_extract.json "$WK/out.json" | tee pdn_extract.txt
python3 pp_plot.py "$BJ" "$WK/out" power-heat-overview.png overview "DC current density, each power net at its largest design current (GO main 3.1)"
python3 pp_plot.py "$BJ" "$WK/out" zoom-charger.png zoom "Charger U5 next to USB1 (numbers: amps in a via)" 140.5 158.5 110.5 129.5 F2B "U5,L1,C30,C2,C3,C6,C22,C4,C11,Q1,C20" 0.25
python3 pp_plot.py "$BJ" "$WK/out" zoom-bms.png zoom "BMS: R8, Q3, U3" 151.5 162.5 91.5 107 F2B "R8,Q3,U3,R12,C73,U9" 0.25
python3 pp_plot.py "$BJ" "$WK/out" zoom-cell-minus.png zoom "Cell minus: F2, Q6, NT1 (R-V3-57)" 99 108 82 95 F2B "F2,Q6,NT1,R68" 0.25
python3 pp_plot.py "$BJ" "$WK/out" zoom-dcdc.png zoom "ORing and DC/DC: U19, R32, U8, L2" 124 142 107 127 F2 "U19,R32,U8,L2,C36,C37,C38,C66,C28,R35,R46" 0.2
python3 pp_plot.py "$BJ" "$WK/out" zoom-switched.png zoom "+3.3V into U25, VDD_SW to JP4, VDD_S12 to U16" 143 163 104 120 F23B "U25,JP4,JP6,C50,C89,C90,U9,U16" 0.05
python3 pp_heat.py "$BJ" "$WK/out" power-heat-thermal.png 10 | tee heat.txt
python3 parts_budget.py | tee parts_budget.txt

# Transient and impedance: fit U8 to SLVSEU9D Figure 10-21, the assertions, the sweep over the assumed values
python3 pdn_fit.py
python3 "$S/assert_check.py" pdn-3v3.json --blocks ../../blocks | tee assert_check.txt
python3 pdn_sweep.py
