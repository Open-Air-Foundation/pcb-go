#!/bin/sh
# KiCad's own figures for the USB pair's skew and uncoupled length: KiCad reports them only when the rule is broken, so
# run DRC on a copy of the project with the usb_pair limits tightened to almost zero. The project itself is not touched.
#   sh drc_probe.sh PROJECT_DIR WORK_DIR OUT.json
# PROJECT_DIR holds airgradient-go-main.kicad_pcb, .kicad_pro and .kicad_dru (copy layout/project_rules.dru there as
# airgradient-go-main.kicad_dru if the folder is a fresh checkout: *.kicad_dru is git-ignored).
set -e
K=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
SRC=$1; WORK=$2; OUT=$3
mkdir -p "$WORK"
cp "$SRC"/airgradient-go-main.kicad_pcb "$SRC"/airgradient-go-main.kicad_pro "$SRC"/airgradient-go-main.kicad_dru "$WORK"/
cd "$WORK"
sed -i.bak -e 's/(constraint skew (max 0.13mm) (within_diff_pairs))/(constraint skew (max 0.001mm) (within_diff_pairs))/' \
           -e 's/(constraint diff_pair_uncoupled (max 9mm))/(constraint diff_pair_uncoupled (max 0.01mm))/' airgradient-go-main.kicad_dru
"$K" pcb drc --format json --severity-all --units mm -o "$OUT" airgradient-go-main.kicad_pcb
