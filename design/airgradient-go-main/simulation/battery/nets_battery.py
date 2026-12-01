#!/usr/bin/env python3
"""List the battery area's parts and nets from a KiCad netlist, and the BAT- track from a board dump:
the design facts the benches in this folder were built from (topology of board_bat.inc, R_batm_track).

usage: python3 nets_battery.py SCH.net [BOARD.json] > nets_battery.txt
  SCH.net    kicad-cli sch export netlist --format kicadsexpr (s-expression netlist)
  BOARD.json geometry dump of the board (the power-path dump.py format: fps, tracks, vias, zones)
"""
import json
import math
import re
import sys

PARTS = ["BT1", "F2", "Q6", "R68", "NT1", "C75", "C82", "R8", "U3", "Q3", "R5", "R6", "R9", "R12", "R13", "R17", "R20",
         "C5", "C7", "C9", "C10", "C13", "C16", "C26", "C72", "C73", "C22", "C35", "U19", "R32", "R35", "R46", "C67", "C28"]
NETS = ["/BAT+", "/BAT+_RS", "/BT1-", "/CELL-", "/BAT-", "Net-(C75-Pad2)", "Pack+", "SYS", "Net-(U19-VIN1)", "Net-(U19-ST)"]


def parse(text):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')
    stack, cur = [], []
    for t in tok.findall(text):
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1] if t.startswith('"') else t)
    return cur[0]


def sub(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def main():
    tree = parse(open(sys.argv[1]).read())
    comps = {}
    for c in sub(sub(tree, "components")[0], "comp"):
        d = {x[0]: x[1] for x in c if isinstance(x, list) and len(x) > 1 and isinstance(x[1], str)}
        comps[d["ref"]] = d.get("value", "")
    pins, nets = {}, {}
    for n in sub(sub(tree, "nets")[0], "net"):
        name = sub(n, "name")[0][1]
        nodes = [{x[0]: x[1] for x in nd if isinstance(x, list)} for nd in sub(n, "node")]
        nets[name] = nodes
        for nd in nodes:
            pins.setdefault(nd["ref"], []).append((nd["pin"], nd.get("pinfunction", ""), name))
    print("# parts: pin (function) -> net")
    for r in PARTS:
        print(f"{r} {comps.get(r, '?')}: " + "; ".join(f"{p} ({f}) {n}" for p, f, n in sorted(pins.get(r, []))))
    print("\n# nets")
    for n in NETS:
        print(f"{n}: " + ", ".join(f"{x['ref']}.{x['pin']}" for x in nets.get(n, [])))
    if len(sys.argv) > 2:
        b = json.load(open(sys.argv[2]))
        tr = [t for t in b["tracks"] if t["net"] == "/BAT-"]
        by = {}
        for t in tr:
            by.setdefault((t["layer"], t["w"]), 0.0)
            by[(t["layer"], t["w"])] += math.dist(t["a"], t["b"])
        print("\n# /BAT- tracks (U3's VSS back to Q6 and NT1): layer, width mm -> length mm")
        for k, v in sorted(by.items()):
            print(f"  {k[0]} {k[1]}: {v:.1f}")
        print(f"  total {sum(by.values()):.1f} mm (includes the short stubs at U3)")
        fp = {f["ref"]: f for f in b["fps"]}
        print("\n# positions (mm, side)")
        for r in ("BT1", "F2", "Q6", "NT1", "C75", "C82", "R8", "U3", "Q3", "R68", "U5", "U19", "U8"):
            if r in fp:
                print(f"  {r} {fp[r]['at']} {fp[r]['side']}{' DNP' if fp[r]['dnp'] else ''}")


if __name__ == "__main__":
    main()
