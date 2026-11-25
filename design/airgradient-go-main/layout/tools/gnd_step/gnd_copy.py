"""Copy the routed board's GND leads of the pads still off the planes: for each such pad whose part stands where it stood on
the routed board, the GND tracks from the pad up to the first via (and that via, or a via in the pad), at most 8 mm of track;
no via in or within 0.35 mm of an inner-layer zone other than the planes (it would cut a power strip), and none\nin or within 0.05 mm of a pad but an exposed pad (both sides >= 1.4 mm).
usage: KPY gnd_copy.py OLD BOARD OPEN.json   (BOARD written in place; group 'gnd')"""
import sys, json, math
import pcbnew
OLD, path, opn = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
o = pcbnew.LoadBoard(OLD); b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
otr = [t for t in o.GetTracks() if t.GetNetname() == "GND" and t.GetClass() == "PCB_TRACK"]
ovi = [t for t in o.GetTracks() if t.GetNetname() == "GND" and t.GetClass() == "PCB_VIA"]
opads = [p for p in o.GetPads() if p.GetNetname() == "GND"]
def touch(a, la, bb, lb_list):
    return any(a.GetEffectiveShape(L).Collide(bb.GetEffectiveShape(L), 0) for L in lb_list if a.IsOnLayer(L) and bb.IsOnLayer(L))
same, moved, got = [], [], {}
for e in opn:
    ref, num = e["pad"].split(".", 1)
    fo = o.FindFootprintByReference(ref); fn = b.FindFootprintByReference(ref)
    po = next((p for p in fo.Pads() if p.GetNumber() == num), None) if fo else None
    pn = next((p for p in fn.Pads() if p.GetNumber() == num), None)
    if po is None or (po.GetPosition() - pn.GetPosition()).EuclideanNorm() > 10000 or fo.IsFlipped() != fn.IsFlipped() or fo.GetOrientationDegrees() != fn.GetOrientationDegrees():
        moved.append(e["pad"]); continue
    same.append(e["pad"])
    # walk from the pad over GND tracks; stop at vias and other pads
    start = [t for t in otr if touch(po, None, t, CU)] + [v for v in ovi if touch(po, None, v, CU)]
    seen, stack, length = {}, list(start), 0.0
    while stack:
        t = stack.pop(); u = t.m_Uuid.AsString()
        if u in seen: continue
        seen[u] = t
        if t.GetClass() == "PCB_VIA": continue
        length += mm(t.GetLength())
        if length > 8.0: break
        for v in ovi:
            if v.m_Uuid.AsString() not in seen and touch(t, None, v, [t.GetLayer()]): stack.append(v)
        for q in otr:
            if q.m_Uuid.AsString() not in seen and q.GetLayer() == t.GetLayer() and touch(t, None, q, [t.GetLayer()]):
                # do not run on through another pad
                if not any(touch(pp, None, q, [t.GetLayer()]) and pp.m_Uuid.AsString() != po.m_Uuid.AsString() and pp.GetParentFootprint().GetReference() != ref for pp in opads):
                    stack.append(q)
    if not any(t.GetClass() == "PCB_VIA" for t in seen.values()) and not seen:
        continue
    got.update(seen)
g = next((g for g in b.Groups() if g.GetName() == "gnd"), None)
if g is None:
    g = pcbnew.PCB_GROUP(b); g.SetName("gnd"); b.Add(g)
have = set()
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA": have.add(("V", t.GetPosition().x, t.GetPosition().y))
    else: have.add(("T", t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))
PLANES = {"3.3V", "VDD_SW", "GND-GND", "GND-GND2"}
strips = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetZoneName() in PLANES or z.GetNetname() == "GND": continue
    if any(l in (pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu) for l in z.GetLayerSet().Seq()):
        o = pcbnew.SHAPE_POLY_SET(z.Outline()); o.Inflate(350000, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000); strips.append(o)
def in_small_pad(v):                       # a via in a pad draws its solder; only an exposed pad (both sides >= 1.4 mm) may hold one
    for p in b.GetPads():
        if (p.GetPosition() - v.GetPosition()).EuclideanNorm() > 3000000 or min(p.GetSize().x, p.GetSize().y) >= 1400000: continue
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(v.GetEffectiveShape(L), 50000): return True
    return False
skipped = [t for t in got.values() if t.GetClass() == "PCB_VIA" and (any(o.Contains(t.GetPosition()) for o in strips) or in_small_pad(t))]
for t in skipped: got.pop(t.m_Uuid.AsString())
print("copied vias left out (in an inner power strip, or in / within 0.05 mm of a pad other than an exposed pad): %d" % len(skipped))
n = 0
for t in got.values():
    if t.GetClass() == "PCB_VIA":
        if ("V", t.GetPosition().x, t.GetPosition().y) in have: continue
        c = pcbnew.PCB_VIA(b); c.SetPosition(t.GetPosition()); c.SetWidth(t.GetWidth(pcbnew.F_Cu)); c.SetDrill(t.GetDrillValue()); c.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); c.SetIsFree(True)
    else:
        if ("T", t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) in have: continue
        c = pcbnew.PCB_TRACK(b); c.SetStart(t.GetStart()); c.SetEnd(t.GetEnd()); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
    c.SetNet(b.FindNet("GND")); c.SetLocked(True); b.Add(c); g.AddItem(c); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
print("pads at their routed-board place: %d, moved: %d; items copied: %d" % (len(same), len(moved), n))
print("moved:", " ".join(moved))
