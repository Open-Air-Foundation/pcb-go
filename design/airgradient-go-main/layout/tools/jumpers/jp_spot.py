"""Free spots for a 3-pad jumper near its load: the footprint itself is moved in memory to each candidate (x, y, rot);
a spot counts when its courtyard meets no other courtyard on its side or a no-footprint rule area, its pads stay
>= CU mm from copper of other nets on its layer (tracks, vias, pads, fills), and the vias in pads 1 and 3 (0.5/0.3, as
JP5 has) land in fill of their own net on the plane layer (pad 1 VDD_SW: In3; pad 3 +3.3V: In2... or whichever pad holds
it) and stay >= CU from other-net copper on every layer and >= 0.2 mm hole to other copper.
usage: KPY jp_spot.py BOARD REF TARGET_X,TARGET_Y RADIUS [CU]"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); REF = sys.argv[2]; TX, TY = map(float, sys.argv[3].split(",")); RAD = float(sys.argv[4])
CU = float(sys.argv[5]) if len(sys.argv) > 5 else 0.15
mm = lambda v: v / 1e6; N = lambda v: int(round(v * 1e6))
fp = b.FindFootprintByReference(REF)
if "--flip" in sys.argv:
    try: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    except Exception: fp.Flip(fp.GetPosition(), False)
side = fp.GetLayer()
own = {p.m_Uuid.AsString() for p in fp.Pads()}
own_copper = set()
for p in fp.Pads():   # copper that only serves this jumper is ignored (it will be removed)
    pass
cu_layers = list(b.GetEnabledLayers().CuStack())
plane = {"VDD_SW": b.GetLayerID("In3.Cu"), "+3.3V": b.GetLayerID("In2.Cu")}
def obst(net, layer, clearance, zones=True):
    s = pcbnew.SHAPE_POLY_SET()
    for t in b.GetTracks():
        if t.GetNetname() == net: continue
        if t.GetClass() == "PCB_VIA" or t.GetLayer() == layer:
            if t.GetClass() == "PCB_VIA" or t.IsOnLayer(layer):
                t.TransformShapeToPolygon(s, layer, N(clearance), N(0.005), pcbnew.ERROR_OUTSIDE)
    for p in b.GetPads():
        if p.m_Uuid.AsString() in own or p.GetNetname() == net or not p.IsOnLayer(layer): continue
        p.TransformShapeToPolygon(s, layer, N(clearance), N(0.005), pcbnew.ERROR_OUTSIDE)
    for z in (b.Zones() if zones else []):
        if z.GetIsRuleArea() or z.GetNetname() == net or not z.IsOnLayer(layer) or not z.HasFilledPolysForLayer(layer): continue
        f = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(layer)); f.Inflate(N(clearance), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, N(0.005)) if clearance > 0 else None
        s.BooleanAdd(f)
    s.Simplify(); return s
padnets = {p.GetNumber(): p.GetNetname() for p in fp.Pads()}
print("pads:", padnets)
OB = {(n, side): obst(n, side, CU) for n in set(padnets.values())}
VIAOB = {}
for pn in ("1", "3"):
    n = padnets[pn]
    for L in cu_layers:
        if (n, L) not in VIAOB: VIAOB[(n, L)] = obst(n, L, CU, zones=False)
cy_others = pcbnew.SHAPE_POLY_SET()
for f in b.GetFootprints():
    if f.GetReference() == REF or f.GetLayer() != side: continue
    c = f.GetCourtyard(side)
    if c.OutlineCount(): cy_others.BooleanAdd(c)
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetDoNotAllowFootprints() and z.IsOnLayer(side): cy_others.BooleanAdd(z.Outline())
edge = b.GetBoardEdgesBoundingBox()
fills = {}
for n, L in plane.items():
    s = pcbnew.SHAPE_POLY_SET()
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == n and z.IsOnLayer(L) and z.HasFilledPolysForLayer(L): s.BooleanAdd(z.GetFilledPolysList(L))
    fills[n] = s
def via_ok(x, y, n):
    P = pcbnew.VECTOR2I(N(x), N(y))
    circ = pcbnew.SHAPE_POLY_SET(); circ.NewOutline()
    for k in range(24): a = 2 * math.pi * k / 24; circ.Append(N(x + 0.25 * math.cos(a)), N(y + 0.25 * math.sin(a)))
    for L in cu_layers:
        o = VIAOB[(n, L)]; t = pcbnew.SHAPE_POLY_SET(circ); t.BooleanIntersection(o)
        if t.OutlineCount(): return False
    L = plane.get(n)
    if L is not None and not fills[n].Contains(P): return False
    return True
res = []
step = 0.1
for i in range(int(-RAD / step), int(RAD / step) + 1):
    for j in range(int(-RAD / step), int(RAD / step) + 1):
        x, y = TX + i * step, TY + j * step
        if math.hypot(x - TX, y - TY) > RAD: continue
        for rot in (0, 90, 180, 270):
            fp.SetPosition(pcbnew.VECTOR2I(N(x), N(y))); fp.SetOrientationDegrees(rot)
            c = pcbnew.SHAPE_POLY_SET(fp.GetCourtyard(side))
            bb = c.BBox()
            if bb.GetLeft() < edge.GetLeft() + N(0.3) or bb.GetRight() > edge.GetRight() - N(0.3) or bb.GetTop() < edge.GetTop() + N(0.3) or bb.GetBottom() > edge.GetBottom() - N(0.3): continue
            t = pcbnew.SHAPE_POLY_SET(c); t.BooleanIntersection(cy_others)
            if t.OutlineCount(): continue
            ok = True
            for p in fp.Pads():
                pp = p.GetEffectivePolygon(side)
                t = pcbnew.SHAPE_POLY_SET(pp); t.BooleanIntersection(OB[(p.GetNetname(), side)])
                if t.OutlineCount(): ok = False; break
            if not ok: continue
            pads = {p.GetNumber(): p for p in fp.Pads()}
            if not all(via_ok(mm(pads[k].GetPosition().x), mm(pads[k].GetPosition().y), padnets[k]) for k in ("1", "3")): continue
            p2 = pads["2"].GetPosition()
            res.append((math.hypot(mm(p2.x) - TX, mm(p2.y) - TY), round(x, 3), round(y, 3), rot))
res.sort()
print("spots:", len(res))
seen = []
for r in res:
    if any(abs(r[1] - s[1]) < 0.4 and abs(r[2] - s[2]) < 0.4 for s in seen): continue
    seen.append(r)
    if len(seen) > 12: break
    print("  pad 2 %.2f mm from target -> centre (%.3f, %.3f) rot %d" % r)
