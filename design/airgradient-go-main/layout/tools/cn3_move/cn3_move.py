"""CN3 (the I2C expansion header, side entry) from the top-left corner to the right edge beside U5 (Tanapat, on a 3D
screenshot: "ย้ายมาตรงนี้แล้วเดิน trace ใหม่"), mouth to the edge as before (rot 90), the mounting tabs 1.66 mm from the
edge as before; JP6 (its supply jumper) and C40 (its 1 uF) go with it into the strip between R44 and CN3.
Then copper left dangling at the old place goes (nets SCL, SDA, VDD_CN3, VDD_SW, +3.3V, by what the copper touches), and the
short hand copper of the new place is drawn: VDD_CN3 JP6.2 -> C40.2 -> CN3.5, vias for JP6.1 (VDD_SW, In3) and JP6.3
(+3.3V, In2), GND vias for C40.1, CN3.1 and the two tabs. SCL and SDA are routed after this by route.py.
usage: KPY cn3_move.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y)); mm = lambda v: round(v / 1e6, 3)
A = lambda d: pcbnew.EDA_ANGLE(d, pcbnew.DEGREES_T)
PLACE = {"CN3": (159.6, 118.75, 90, (159.6, 118.75), 90), "JP6": (159.6, 113.8, 0, (159.6, 112.25), 0),
         "C40": (157.65, 113.85, 270, (156.95, 113.85), 90)}
for r, (x, y, rot, tp, ta) in PLACE.items():
    f = b.FindFootprintByReference(r)
    f.SetOrientation(A(rot)); f.SetPosition(V(x, y))
    t = f.Reference(); t.SetPosition(V(*tp)); t.SetTextAngle(A(ta))
b.FindFootprintByReference("CN3").SetLocked(True)

# dangling copper at the old place
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
NETS = {"/SCL", "/SDA", "VDD_CN3", "VDD_SW", "+3.3V"}
inwin = lambda p: 100.4e6 <= p.x <= 116e6 and 58.7e6 <= p.y <= 69e6
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
removed = []
for rnd in range(30):
    tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]; vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    pads = list(b.GetPads())
    fills = {}
    for z in b.Zones():
        if not z.GetIsRuleArea():
            for L in CU:
                if z.IsOnLayer(L): fills.setdefault((z.GetNetname(), L), []).append(z.GetFilledPolysList(L))
    infill = lambda n, L, p: any(f.Contains(p) for f in fills.get((n, L), []))
    uid = lambda i: i.m_Uuid.AsString()
    kill = []
    for t in tracks + vias:
        n = t.GetNetname()
        if n not in NETS: continue
        if t.GetClass() == "PCB_VIA":
            if not inwin(t.GetPosition()): continue
            p = t.GetPosition(); layers = set(L for L in CU if infill(n, L, p))
            for o in tracks:
                if o.GetNetname() == n and o.GetEffectiveShape(o.GetLayer()).Collide(t.GetEffectiveShape(o.GetLayer()), 0): layers.add(o.GetLayer())
            for q in pads:
                if q.GetNetname() == n:
                    for L in CU:
                        if q.IsOnLayer(L) and (q.FlashLayer(L) or q.GetDrillSize().x > 0) and q.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L), 0): layers.add(L)
            if len(layers) < 2: kill.append(t)
            continue
        if not (inwin(t.GetStart()) or inwin(t.GetEnd())): continue
        L = t.GetLayer()
        for e in (t.GetStart(), t.GetEnd()):
            ok = infill(n, L, e) or any(q.GetNetname() == n and q.IsOnLayer(L) and q.HitTest(e) for q in pads) \
                or any(v.GetNetname() == n and v.HitTest(e) for v in vias) \
                or any(o.GetNetname() == n and o.GetLayer() == L and uid(o) != uid(t) and o.HitTest(e, 1000) for o in tracks)
            if not ok: kill.append(t); break
    if not kill: break
    for t in kill:
        removed.append(t); b.Delete(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# CN3's SCL lead ended on top of CN2's own lead to the via (113.4, 64.44): that last piece is a copy, it goes too
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
dup = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/SCL" and {R(t.GetStart()), R(t.GetEnd())} == {(113.382, 64.44), (113.15, 64.44)}]
assert len(dup) == 1; b.Delete(dup[0])
print("removed %d dangling + 1 duplicate" % len(removed))

# hand copper at the new place, group 'cn3'
g = next((g for g in b.Groups() if g.GetName() == "cn3"), None)
if g is None:
    g = pcbnew.PCB_GROUP(b); g.SetName("cn3"); b.Add(g)
def track(pts, w, net, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer)
        t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
def via(x, y, net, d=0.4, h=0.2):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(d)); v.SetDrill(nm(h)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(True); v.SetLocked(True); b.Add(v); g.AddItem(v)
track([(157.65, 114.33), (157.65, 114.7), (157.65, 116.75)], 0.3, "VDD_CN3")                   # C40.2 -> CN3.5, split at the T
track([(159.6, 113.8), (159.6, 114.35), (159.25, 114.7), (157.65, 114.7)], 0.3, "VDD_CN3")     # JP6.2 -> the line above
track([(158.7, 113.8), (158.7, 112.85)], 0.3, "VDD_SW"); via(158.7, 112.85, "VDD_SW")
track([(160.5, 113.8), (160.5, 112.85)], 0.3, "+3.3V"); via(160.5, 112.85, "+3.3V")
track([(157.65, 113.37), (157.65, 112.6)], 0.3, "GND"); via(157.65, 112.6, "GND")
track([(157.65, 120.75), (156.6, 120.75)], 0.3, "GND"); via(156.6, 120.75, "GND")
track([(161.05, 115.55), (160.2, 116.4)], 0.3, "GND"); via(160.2, 116.4, "GND")             # off U16 (S12) pad under it
track([(161.55, 121.95), (161.55, 121.05)], 0.3, "GND"); via(161.55, 121.05, "GND")
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
f = b.FindFootprintByReference("CN3"); bb = f.GetBoundingBox(False)
print("CN3 box x %.2f-%.2f y %.2f-%.2f" % (mm(bb.GetLeft()), mm(bb.GetRight()), mm(bb.GetTop()), mm(bb.GetBottom())), [(p.GetNumber(), p.GetNetname(), mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads()])
