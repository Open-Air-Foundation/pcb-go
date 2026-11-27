"""Nearest place for the 'usb' GND via (0.5/0.3) to (152.1,132.45) on a board where it has been taken out of the way
(placed at 0,0 is not needed: it is skipped by uuid): copper gap >= CU to every other-net item on every copper layer, its
hole >= 0.2 mm from other copper and other holes, not in a via-forbidding area, not inside a pad.
usage: KPY find_gnd.py BOARD [CU]"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); CU = float(sys.argv[2]) if len(sys.argv) > 2 else 0.15
mm = lambda v: v / 1e6
X0, Y0, R, D = 152.1, 132.45, 0.25, 0.15
me = next(v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and abs(mm(v.GetPosition().x) - X0) < 0.6 and abs(mm(v.GetPosition().y) - Y0) < 0.6 and v.GetParentGroup() and v.GetParentGroup().GetName() == "usb")
print("via now at", mm(me.GetPosition().x), mm(me.GetPosition().y))
def seg_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - u * dx, py - ay - u * dy)
items = []
for t in b.GetTracks():
    if t is me or t.m_Uuid.AsString() == me.m_Uuid.AsString(): continue
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        if abs(mm(p.x) - X0) < 2 and abs(mm(p.y) - Y0) < 2: items.append(("via", t.GetNetname(), mm(p.x), mm(p.y), mm(t.GetWidth(pcbnew.F_Cu)) / 2, mm(t.GetDrillValue()) / 2))
    elif t.GetClass() == "PCB_TRACK":
        a, c = t.GetStart(), t.GetEnd()
        if seg_d(X0, Y0, mm(a.x), mm(a.y), mm(c.x), mm(c.y)) < 2: items.append(("trk", t.GetNetname(), mm(a.x), mm(a.y), mm(c.x), mm(c.y), mm(t.GetWidth()) / 2))
pads = [p for p in b.GetPads() if abs(mm(p.GetPosition().x) - X0) < 4 and abs(mm(p.GetPosition().y) - Y0) < 4]
cu_layers = [l for l in b.GetEnabledLayers().CuStack()]
def ok(x, y):
    P = pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)); worst = 9
    for it in items:
        if it[0] == "via":
            d = math.hypot(x - it[2], y - it[3])
            if it[1] != "GND": worst = min(worst, d - R - it[4] - CU)
            worst = min(worst, d - D - it[5] - 0.2)                 # hole to hole
            if it[1] != "GND": worst = min(worst, d - D - it[4] - 0.2)   # my hole to its copper
        else:
            d = seg_d(x, y, *it[2:6])
            if it[1] != "GND": worst = min(worst, d - R - it[6] - CU, d - D - it[6] - 0.2)
    for p in pads:
        for L in cu_layers:
            if not p.IsOnLayer(L): continue
            poly = p.GetEffectivePolygon(L)
            if poly.Contains(P): return -1
            if p.GetNetname() == "GND": continue
            d = mm(math.sqrt(poly.SquaredDistance(P))) if hasattr(poly, "SquaredDistance") else None
            if d is None: continue
            worst = min(worst, d - R - CU, d - D - 0.2)
    for z in b.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Contains(P): return -1
        if z.GetIsRuleArea() and z.GetZoneName() in ("vbus-corridor", "vbus-margin") and z.Outline().Contains(P): return -1
    return worst
c = []
for i in range(-32, 33):
    for j in range(-32, 33):
        x, y = X0 + i * 0.025, Y0 + j * 0.025
        w = ok(x, y)
        if w >= 0: c.append((math.hypot(x - X0, y - Y0), round(x, 3), round(y, 3), round(w, 3)))
c.sort()
for r in c[:8]: print("  move %.3f -> (%.3f, %.3f) spare %.3f" % r)
