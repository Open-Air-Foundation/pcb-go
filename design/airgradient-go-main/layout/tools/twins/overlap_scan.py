"""Same-net pieces on one layer lying on each other: parallel within 1 degree, centre lines closer than half the two widths,
overlapping more than 0.02 mm. usage: KPY overlap_scan.py BOARD"""
import sys, math
from collections import defaultdict
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = lambda v: v / 1e6
g = lambda t: t.GetParentGroup().GetName() if t.GetParentGroup() else "-"
S = defaultdict(list)
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK": S[(t.GetNetname(), t.GetLayer())].append(t)
for k, ts in S.items():
    for i in range(len(ts)):
        a = ts[i]; ax, ay, bx, by = mm(a.GetStart().x), mm(a.GetStart().y), mm(a.GetEnd().x), mm(a.GetEnd().y); la = math.hypot(bx - ax, by - ay)
        if la < 1e-4: continue
        ux, uy = (bx - ax) / la, (by - ay) / la
        for j in range(i + 1, len(ts)):
            c = ts[j]; cx, cy, dx, dy = mm(c.GetStart().x), mm(c.GetStart().y), mm(c.GetEnd().x), mm(c.GetEnd().y); lc = math.hypot(dx - cx, dy - cy)
            if lc < 1e-4: continue
            vx, vy = (dx - cx) / lc, (dy - cy) / lc
            if abs(ux * vy - uy * vx) > math.sin(math.radians(1)): continue
            dist = abs((cx - ax) * uy - (cy - ay) * ux)
            if dist >= (mm(a.GetWidth()) + mm(c.GetWidth())) / 2: continue
            s1, s2 = sorted([(cx - ax) * ux + (cy - ay) * uy, (dx - ax) * ux + (dy - ay) * uy]); ov = min(la, s2) - max(0, s1)
            if ov < 0.02: continue
            print("  %-14s %-5s off %.3f ovl %.3f | (%.3f,%.3f)-(%.3f,%.3f) w%.2f [%s] | (%.3f,%.3f)-(%.3f,%.3f) w%.2f [%s]" % (
                k[0], b.GetLayerName(k[1]), dist, ov, ax, ay, bx, by, mm(a.GetWidth()), g(a), cx, cy, dx, dy, mm(c.GetWidth()), g(c)))
