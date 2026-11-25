#!/usr/bin/env python3
"""After GND stitching: take out the stitching vias that do harm (new layout, 2026-11-20).

pcb_route.py places stitching vias clear of copper and of the rule areas that ban vias. It does not read the
.kicad_dru, does not know where no layer has ground copper, and does not see what a via's clearance hole does to
a plane. So three kinds of stitching via are deleted here, and nothing else is touched:
- a via in a DRC finding (the VBUS strip of rule vbus_corridor, a clearance);
- a via that joins nothing (via_dangling): it stands where no layer has a pour, as in the antenna keep-out of U4;
- a via inside one of the four rule areas at the battery contacts (bt1-...), which only ban pours (CF-03);
- a via whose clearance hole cuts a plane or a pour of another net in two: a net other than GND has more
  unconnected items than BEFORE.json shows, and the via stands within 2.5 mm of the box round such an item; if none
  does, the reach grows by 2.5 mm a round (the cut can lie anywhere on the way the plane took between the two).

usage: <KiCad's python> new_layout_stitch_check.py BOARD DRC_DIR BEFORE.json
DRC_DIR: a copy of the project folder for the check, with the dangling checks switched on.
BEFORE.json: KiCad's DRC report of the board before stitching.
"""
import collections
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pcbnew

KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
NAMED_BY = {"items_not_allowed", "clearance", "hole_clearance", "hole_to_hole", "shorting_items", "copper_edge_clearance",
            "via_dangling"}
REACH = 2.5     # mm


def net_of(item) -> str:
    m = re.search(r"\[([^\]]+)\]", item["description"])
    return m.group(1) if m else "?"


def open_items(report):
    """net -> [(x0, y0, x1, y1)] of its unconnected items."""
    out = collections.defaultdict(list)
    for u in report.get("unconnected_items", []):
        xs = [i["pos"]["x"] for i in u["items"]]
        ys = [i["pos"]["y"] for i in u["items"]]
        out[net_of(u["items"][0])].append((min(xs), min(ys), max(xs), max(ys)))
    return out


def main() -> int:
    board_path, drc_dir = Path(sys.argv[1]), Path(sys.argv[2])
    before = open_items(json.loads(Path(sys.argv[3]).read_text()))
    total, reach = 0, REACH
    for rnd in range(16):
        work = drc_dir / board_path.name
        shutil.copy(board_path, work)
        report_path = drc_dir / "stitch_drc.json"
        subprocess.run([KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(report_path), str(work)],
                       capture_output=True, text=True)
        report = json.loads(report_path.read_text())
        named = {i["uuid"] for v in report["violations"] if v["type"] in NAMED_BY for i in v["items"]}
        boxes = [b for net, bs in open_items(report).items() if net != "GND" and len(bs) > len(before.get(net, [])) for b in bs]
        board = pcbnew.LoadBoard(str(board_path))
        stitch = [it for g in board.Groups() if g.GetName() == "route:stitch" for it in g.GetItems()]
        contacts = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith("bt1-")]
        gone = []
        for it in stitch:
            x, y = pcbnew.ToMM(it.GetPosition().x), pcbnew.ToMM(it.GetPosition().y)
            if any(z.Outline().Contains(it.GetPosition(), -1, it.GetWidth(pcbnew.F_Cu) // 2) for z in contacts):
                gone.append(it)
            elif it.m_Uuid.AsString() in named or any(b[0] - reach <= x <= b[2] + reach and b[1] - reach <= y <= b[3] + reach for b in boxes):
                gone.append(it)
        if not gone and boxes and reach < 40 and stitch:
            reach += REACH
            continue
        if not gone:
            left = {net: len(bs) - len(before.get(net, [])) for net, bs in open_items(report).items() if net != "GND" and len(bs) > len(before.get(net, []))}
            print(f"stitching: {len(stitch)} vias stay, {total} deleted" + (f"; still more open than before: {left}" if left else ""))
            return 1 if left else 0
        for it in gone:
            board.Delete(it)
        total += len(gone)
        reach = REACH
        pcbnew.SaveBoard(str(board_path), board)
    return 1


if __name__ == "__main__":
    sys.exit(main())
