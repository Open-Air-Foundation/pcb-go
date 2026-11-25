"""Set again the reference labels that meet something, and only those.

Runs KiCad's DRC, takes every label named in a silk_overlap, silk_over_copper or silk_edge_clearance finding,
and lets pcb_silk.py place those again while all other labels stay (--keep). Repeats until no label is named.
A label without a free place that cannot be misread is hidden on silkscreen; it stays on the Fab layer.
pcb_silk.py also moves the designators of footprints without a schematic symbol (logos, enclosure
reference): they are hidden again at the end.

usage: <KiCad's python> silk_fix.py board.kicad_pcb [REF,REF,...]   (refs to set again in the first round as well)
Needs kicad-cli and the pcb-design skill's pcb_silk.py."""
import json
import re
import subprocess
import sys
import tempfile

import pcbnew

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
PCB_SILK = str(__import__("pathlib").Path.home() / ".claude/skills/pcb-design/scripts/pcb_silk.py")
board_path = sys.argv[1]
extra = set(filter(None, sys.argv[2].split(","))) if len(sys.argv) > 2 else set()


def offenders():
    with tempfile.NamedTemporaryFile(suffix=".json") as f:
        subprocess.run([KCLI, "pcb", "drc", "--severity-all", "--format", "json", "-o", f.name, board_path], capture_output=True, check=True)
        report = json.load(open(f.name))
    found = set()
    for v in report["violations"]:
        if v["type"] in ("silk_overlap", "silk_over_copper", "silk_edge_clearance"):
            for item in v["items"]:
                m = re.match(r"Reference field of (\S+)", item["description"])
                if m:
                    found.add(m.group(1))
    return found


for round_no in range(1, 9):
    redo = offenders() | extra
    extra = set()
    if not redo:
        break
    board = pcbnew.LoadBoard(board_path)
    keep = sorted(f.GetReference() for f in board.GetFootprints() if f.GetPath().AsString() != "" and f.GetReference() not in redo)
    out = subprocess.run([sys.executable, PCB_SILK, board_path, "--size", "0.5", "--thickness", "0.1", "--keep", ",".join(keep)],
                         capture_output=True, text=True, check=True).stdout
    print(f"round {round_no}: {len(redo)} labels set again;", next((l for l in out.splitlines() if "labels placed" in l), "").split(": ", 1)[-1][:200])

board = pcbnew.LoadBoard(board_path)
for fp in board.GetFootprints():
    if fp.GetPath().AsString() == "" and fp.GetReference() in ("REF**", "G***"):
        fp.Reference().SetVisible(False)
        fp.Reference().SetPosition(fp.GetPosition())
pcbnew.SaveBoard(board_path, board)
parts = [f for f in board.GetFootprints() if f.GetPath().AsString() != ""]
hidden = sorted(f.GetReference() for f in parts if not f.Reference().IsVisible())
print(f"labels shown: {len(parts) - len(hidden)} of {len(parts)}; hidden on silkscreen: {', '.join(hidden)}")
left = offenders()
print("labels that still meet something:", ", ".join(sorted(left)) or "none")
