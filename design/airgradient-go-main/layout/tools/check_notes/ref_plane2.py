"""Return path, runs: signal copper not over its GND reference (F.Cu->In1, B.Cu/In3->In4), leaving out the clearance
around vias and holes (within 0.75 mm of a via or hole centre); prints each run > MIN mm with where it is.
usage: KPY ref_plane2.py BOARD [MIN]"""
import sys, math, pcbnew
from collections import defaultdict
b = pcbnew.LoadBoard(sys.argv[1]); MIN = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5; mm = lambda v: v / 1e6
lid = {n: b.GetLayerID(n) for n in ("F.Cu", "In1.Cu", "In3.Cu", "In4.Cu", "B.Cu")}
gnd = {"In1.Cu": [], "In4.Cu": []}
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != "GND": continue
    for L in gnd:
        if z.IsOnLayer(lid[L]) and z.HasFilledPolysForLayer(lid[L]): gnd[L].append(z.GetFilledPolysList(lid[L]))
holes = [(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
holes += [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in b.GetPads() if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
import bisect
holes.sort(); hx = [h[0] for h in holes]
def near_hole(x, y):
    i = bisect.bisect_left(hx, x - 0.8)
    while i < len(holes) and holes[i][0] <= x + 0.8:
        if math.hypot(holes[i][0] - x, holes[i][1] - y) < 0.75: return True
        i += 1
    return False
REF = {lid["F.Cu"]: "In1.Cu", lid["B.Cu"]: "In4.Cu", lid["In3.Cu"]: "In4.Cu"}
SKIP = ("GND", "+3.3V", "VDD_SW", "VBUS", "SYS", "PMID", "Pack+", "/BAT+", "/BAT+_RS", "/BAT-", "/CELL-", "/BT1-", "/SW", "+5V", "")
runs = []
for t in b.GetTracks():
    if t.GetClass() != "PCB_TRACK" or t.GetLayer() not in REF: continue
    n = t.GetNetname()
    if n in SKIP or n.startswith("VDD_"): continue
    L = REF[t.GetLayer()]; a, c = t.GetStart(), t.GetEnd(); Lm = mm(t.GetLength()); k = max(2, int(Lm / 0.05)); cur = None
    for i in range(k + 1):
        s = i / k; x, y = mm(a.x + (c.x - a.x) * s), mm(a.y + (c.y - a.y) * s)
        off = (not near_hole(x, y)) and not any(f.Contains(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6))) for f in gnd[L])
        if off:
            if cur is None: cur = [x, y, x, y]
            else: cur[2], cur[3] = x, y
        elif cur is not None:
            runs.append((n, b.GetLayerName(t.GetLayer()), math.hypot(cur[2] - cur[0], cur[3] - cur[1]), cur)); cur = None
    if cur is not None: runs.append((n, b.GetLayerName(t.GetLayer()), math.hypot(cur[2] - cur[0], cur[3] - cur[1]), cur))
tot = defaultdict(float)
for r in runs:
    if r[2] >= MIN: tot[(r[0], r[1])] += r[2]
print("runs off the GND reference, >= %.1f mm (via/hole clearances left out):" % MIN)
for r in sorted(runs, key=lambda r: -r[2]):
    if r[2] >= MIN: print("  %-18s %-6s %5.2f mm  (%.2f,%.2f)-(%.2f,%.2f)" % (r[0], r[1], r[2], *r[3]))
