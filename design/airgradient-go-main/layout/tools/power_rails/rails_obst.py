"""Obstacles, islands and plane targets for joining the power rails.  usage: KPY rails_obst.py BOARD OUT.json [VIA DRILL]
As tools/spi_i2c_router/obst_dump.py, with these differences:
- track 0.3 mm, via VIA/DRILL (default 0.5/0.3);
- the full planes ('3.3V' on In2, 'VDD_SW' on In3, the GND planes on In1/In4) are no obstacle: their pour yields;
- footprint copper that is not a pad (the solder jumpers' bridges) is an obstacle;
- islands are grouped with the zone fills of the net, on every layer; an island holding a plane fill is 'plane';
- 'target': where a via of +3.3V lands in In2's +3.3V fill, and one of VDD_SW in In3's VDD_SW fill."""
import sys, json, math
import pcbnew

path, out = sys.argv[1], sys.argv[2]
VIA = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
DRILL = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3
b = pcbnew.LoadBoard(path)
NETS = ["+3.3V", "VDD_SW", "VDD_SGP", "VDD_SHT", "VDD_SPL", "VDD_S12", "VDD_GPS", "VDD_CN3", "VDD_EXP", "VDD_ACC"]
PLANES = {"3.3V", "VDD_SW", "GND-GND", "GND-GND2"}
import os
W, CLR, MARG = float(os.environ.get("W", 0.3)), 0.1, float(os.environ.get("MARG", 0.025))
TRK = CLR + W / 2 + MARG
VIAI = max(CLR + VIA / 2, 0.2 + DRILL / 2) + MARG      # copper clearance, or hole clearance 0.2 from the drill
nm = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6
RL = {"F": pcbnew.F_Cu, "3": pcbnew.In3_Cu, "B": pcbnew.B_Cu}
ALL = {"F": pcbnew.F_Cu, "1": pcbnew.In1_Cu, "2": pcbnew.In2_Cu, "3": pcbnew.In3_Cu, "4": pcbnew.In4_Cu, "B": pcbnew.B_Cu}


def polys(sps):
    sps.Fracture()
    res = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        res.append([[round(mm(o.CPoint(k).x), 4), round(mm(o.CPoint(k).y), 4)] for k in range(o.PointCount())])
    return res


def shape(item, layer, inflate):
    s = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(s, layer, nm(inflate), nm(0.005), pcbnew.ERROR_OUTSIDE)
    return s


bucket = lambda net: net if net in NETS else "_base"
obst = {}
def add(kind, layer, net, ps):
    obst.setdefault(kind, {}).setdefault(layer, {}).setdefault(bucket(net), []).extend(ps)


items = [(p.GetNetname(), p) for p in b.GetPads()] + [(t.GetNetname(), t) for t in b.GetTracks()]
for net, it in items:
    for L, lid in ALL.items():
        if not it.IsOnLayer(lid):
            continue
        if it.Type() == pcbnew.PCB_PAD_T and not it.FlashLayer(lid) and it.GetDrillSize().x == 0:
            continue
        if L in RL:
            add("trk", L, net, polys(shape(it, lid, TRK)))
        add("via", L, net, polys(shape(it, lid, VIAI)))
    if it.Type() == pcbnew.PCB_PAD_T and it.GetDrillSize().x > 0:
        s = pcbnew.SHAPE_POLY_SET(); it.TransformHoleToPolygon(s, nm(0.2 + VIA / 2 + MARG), nm(0.005), pcbnew.ERROR_OUTSIDE)
        for L in ALL: add("via", L, net, polys(s))
        s = pcbnew.SHAPE_POLY_SET(); it.TransformHoleToPolygon(s, nm(0.2 + W / 2 + MARG), nm(0.005), pcbnew.ERROR_OUTSIDE)
        for L in RL: add("trk", L, net, polys(s))
    if it.Type() == pcbnew.PCB_VIA_T:
        s = pcbnew.SHAPE_POLY_SET(); s.NewOutline()
        c = it.GetPosition(); r = it.GetDrillValue() / 2e6 + 0.2 + DRILL / 2 + MARG
        for k in range(24):
            a = 2 * math.pi * k / 24
            s.Append(nm(mm(c.x) + r * math.cos(a)), nm(mm(c.y) + r * math.sin(a)))
        for L in ALL: add("via", L, net, polys(s))
for f in b.GetFootprints():                                   # copper graphics in footprints (jumper bridges)
    for g in f.GraphicalItems():
        for L, lid in RL.items():
            if g.IsOnLayer(lid) and g.Type() == pcbnew.PCB_SHAPE_T:
                add("trk", L, "_base", polys(shape(g, lid, TRK)))
                add("via", L, "_base", polys(shape(g, lid, VIAI)))
for z in list(b.Zones()) + [z for f in b.GetFootprints() for z in f.Zones()]:
    if z.GetIsRuleArea():
        for L, lid in ALL.items():
            if not z.IsOnLayer(lid):
                continue
            s = pcbnew.SHAPE_POLY_SET(z.Outline())
            if z.GetDoNotAllowTracks() and L in RL:
                add("trk", L, "_rule", polys(pcbnew.SHAPE_POLY_SET(s)))
            if z.GetDoNotAllowVias():
                add("via", L, "_rule", polys(pcbnew.SHAPE_POLY_SET(s)))
            if z.GetZoneName() == "l2-noplane" and L in ("3", "B"):
                add("trk", L, "_rule", polys(pcbnew.SHAPE_POLY_SET(s)))
        continue
    if z.GetZoneName() in PLANES:
        continue
    net = z.GetNetname()
    for L, lid in ALL.items():
        if not z.IsOnLayer(lid):
            continue
        s = pcbnew.SHAPE_POLY_SET(z.Outline())
        if L in RL:
            t = pcbnew.SHAPE_POLY_SET(s); t.Inflate(nm(TRK), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
            add("trk", L, net, polys(t))
        v = pcbnew.SHAPE_POLY_SET(s); v.Inflate(nm(VIAI), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
        add("via", L, net, polys(v))
        if net == "/SW" and L == "2":
            t = pcbnew.SHAPE_POLY_SET(s); t.Inflate(nm(0.3), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
            add("trk", "3", "_rule", polys(t))
for box in (((103.6, 79.2), (107.3, 79.2), (107.3, 85.6), (103.6, 85.6)), ((156.6, 79.2), (160.3, 79.2), (160.3, 85.6), (156.6, 85.6))):
    clip = pcbnew.SHAPE_POLY_SET(); clip.NewOutline()
    for x, y in box: clip.Append(nm(x), nm(y))
    t = pcbnew.SHAPE_POLY_SET(clip); t.Inflate(nm(TRK), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
    add("trk", "B", "_rule", polys(t))
    v = pcbnew.SHAPE_POLY_SET(clip); v.Inflate(nm(VIAI), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
    for L in ALL: add("via", L, "_rule", polys(v))
ol = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol, False)
allow = {}
for k, d in (("trk", 0.3 + W / 2), ("via", 0.3 + VIA / 2)):
    s = pcbnew.SHAPE_POLY_SET(ol); s.Deflate(nm(d), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005)); allow[k] = polys(s)
# plane targets: the fill of the net's zones on its plane layer, shrunk so a via there sits wholly in copper
target = {}
for net, lid in (("+3.3V", pcbnew.In2_Cu), ("VDD_SW", pcbnew.In3_Cu)):
    s = pcbnew.SHAPE_POLY_SET()
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(lid):
            s.BooleanAdd(z.GetFilledPolysList(lid))
    s.Deflate(nm(VIA / 2), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
    target[net] = polys(s)
# islands, zone fills included
isl = {}
for net in NETS:
    its = [it for n, it in items if n == net]
    zs = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net]
    sh = []
    for it in its:
        d = {}
        for L, lid in ALL.items():
            if it.IsOnLayer(lid) and not (it.Type() == pcbnew.PCB_PAD_T and not it.FlashLayer(lid) and it.GetDrillSize().x == 0):
                d[L] = shape(it, lid, 0)
        sh.append(d)
    for z in zs:
        for L, lid in ALL.items():
            if z.IsOnLayer(lid):
                fp = z.GetFilledPolysList(lid)
                for i in range(fp.OutlineCount()):
                    piece = pcbnew.SHAPE_POLY_SET(); piece.AddOutline(fp.Outline(i))
                    sh.append({L: piece}); its.append(z)
    n = len(sh); parent = list(range(n))
    def f(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(n):
        for k in range(i):
            if f(i) == f(k):
                continue
            for L in set(sh[i]) & set(sh[k]):
                a = pcbnew.SHAPE_POLY_SET(sh[i][L]); a.BooleanIntersection(sh[k][L])
                if a.OutlineCount():
                    parent[f(i)] = f(k); break
    groups = {}
    for i in range(n):
        groups.setdefault(f(i), []).append(i)
    isl[net] = []
    plane_lid = {"+3.3V": "2", "VDD_SW": "3"}.get(net)
    for g in groups.values():
        e = {"layers": {}, "desc": [], "plane": False, "area": 0.0, "fill_via": []}
        for i in g:
            it = its[i]
            if it.Type() == pcbnew.PCB_ZONE_T and it.GetZoneName() in PLANES:
                e["plane"] = True
                for L, s in sh[i].items():
                    if L == plane_lid:                      # this piece of the plane: area, and where a via lands in it
                        e["area"] += s.Area() / 1e12
                        dv = pcbnew.SHAPE_POLY_SET(s); dv.Deflate(nm(VIA / 2 + 0.02), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
                        e["fill_via"].extend(polys(dv))
            for L, s in sh[i].items():
                if L in RL:
                    if it.Type() == pcbnew.PCB_ZONE_T:      # a fill on a routing layer: shrunk so a track end in it is in copper
                        s = pcbnew.SHAPE_POLY_SET(s); s.Deflate(nm(W / 2 + 0.02), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
                    e["layers"].setdefault(L, []).extend(polys(pcbnew.SHAPE_POLY_SET(s)))
            if it.Type() == pcbnew.PCB_PAD_T:
                e["desc"].append("%s.%s" % (it.GetParentFootprint().GetReference(), it.GetNumber()))
        if e["desc"] or e["plane"]:
            isl[net].append(e)
pads = {}
for p in b.GetPads():
    if p.GetNetname() in NETS:
        for L in ("F", "B"):
            if p.IsOnLayer(RL[L]):
                pads.setdefault(p.GetNetname(), {}).setdefault(L, []).extend(polys(shape(p, RL[L], 0)))
bb = ol.BBox()
json.dump({"obst": obst, "allow": allow, "islands": isl, "target": target, "pads": pads,
           "box": [mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())],
           "params": {"W": W, "VIA": VIA, "DRILL": DRILL, "TRK": TRK, "VIAI": VIAI}}, open(out, "w"))
for n in NETS:
    print("%-8s islands %d (plane %d): %s" % (n, len(isl[n]), sum(e["plane"] for e in isl[n]),
          "; ".join(",".join(e["desc"][:4]) + ("+P" if e["plane"] else "") for e in isl[n] if not e["plane"] or len(isl[n]) < 4)[:300]))
