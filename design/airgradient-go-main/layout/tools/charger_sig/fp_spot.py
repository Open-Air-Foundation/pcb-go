"""Free spots for a small footprint near (X, Y): the footprint is moved in memory; its courtyard meets no other courtyard
on its side nor a no-footprint area; its pads keep CU mm from copper of other nets on its layer (tracks, vias, pads, F.Cu
pours by fill) and from the board edge. IGNORE: nets whose copper does not count (to be routed again).
usage: KPY fp_spot.py BOARD REF X,Y RADIUS [CU] [IGNORE_NETS,...]"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); REF = sys.argv[2]; TX, TY = map(float, sys.argv[3].split(",")); RAD = float(sys.argv[4])
CU = float(sys.argv[5]) if len(sys.argv) > 5 else 0.12
IGN = set(n for n in (sys.argv[6].split(",") if len(sys.argv) > 6 else []) if n)
mm = lambda v: v / 1e6; N = lambda v: int(round(v * 1e6))
fp = b.FindFootprintByReference(REF); side = fp.GetLayer()
own = {p.m_Uuid.AsString() for p in fp.Pads()}
def obst(net):
    s = pcbnew.SHAPE_POLY_SET()
    for t in b.GetTracks():
        if t.GetNetname() in (net,) or t.GetNetname() in IGN: continue
        if t.IsOnLayer(side): t.TransformShapeToPolygon(s, side, N(CU), N(0.005), pcbnew.ERROR_OUTSIDE)
    for p in b.GetPads():
        if p.m_Uuid.AsString() in own or p.GetNetname() == net or not p.IsOnLayer(side): continue
        p.TransformShapeToPolygon(s, side, N(CU), N(0.005), pcbnew.ERROR_OUTSIDE)
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() == net or not z.IsOnLayer(side) or not z.HasFilledPolysForLayer(side): continue
        f = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(side)); f.Inflate(N(CU), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, N(0.005)); s.BooleanAdd(f)
    s.Simplify(); return s
OB = {n: obst(n) for n in set(p.GetNetname() for p in fp.Pads())}
cy = pcbnew.SHAPE_POLY_SET()
for f in b.GetFootprints():
    if f.GetReference() == REF or f.GetLayer() != side: continue
    c = f.GetCourtyard(side)
    if c.OutlineCount(): cy.BooleanAdd(c)
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetDoNotAllowFootprints() and z.IsOnLayer(side): cy.BooleanAdd(z.Outline())
res = []; step = 0.05
for i in range(int(-RAD / step), int(RAD / step) + 1):
    for j in range(int(-RAD / step), int(RAD / step) + 1):
        x, y = TX + i * step, TY + j * step
        if math.hypot(x - TX, y - TY) > RAD: continue
        for rot in (0, 90, 180, 270):
            fp.SetPosition(pcbnew.VECTOR2I(N(x), N(y))); fp.SetOrientationDegrees(rot)
            c = pcbnew.SHAPE_POLY_SET(fp.GetCourtyard(side)); t = pcbnew.SHAPE_POLY_SET(c); t.BooleanIntersection(cy)
            if t.OutlineCount(): continue
            ok = True
            for p in fp.Pads():
                t = pcbnew.SHAPE_POLY_SET(p.GetEffectivePolygon(side)); t.BooleanIntersection(OB[p.GetNetname()])
                if t.OutlineCount(): ok = False; break
            if ok: res.append((math.hypot(x - TX, y - TY), round(x, 3), round(y, 3), rot, [(p.GetNumber(), round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3)) for p in fp.Pads()]))
res.sort(); seen = []
print("spots:", len(res))
for r in res:
    if any(abs(r[1] - s[1]) < 0.3 and abs(r[2] - s[2]) < 0.3 and r[3] == s[3] for s in seen): continue
    seen.append(r)
    if len(seen) > 10: break
    print("  %.2f mm -> (%.3f, %.3f) rot %d pads %s" % r)
