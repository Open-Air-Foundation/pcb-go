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
NETS = ["GND"]
REFS = set(__import__("os").environ.get("REFS", "").split(","))
PADS = set(p for p in __import__("os").environ.get("PADS", "").split(",") if p)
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
s1 = pcbnew.SHAPE_POLY_SET(); s4 = pcbnew.SHAPE_POLY_SET()
for z in b.Zones():
    if not z.GetIsRuleArea() and z.GetNetname() == "GND":
        if z.IsOnLayer(pcbnew.In1_Cu): s1.BooleanAdd(z.GetFilledPolysList(pcbnew.In1_Cu))
        if z.IsOnLayer(pcbnew.In4_Cu): s4.BooleanAdd(z.GetFilledPolysList(pcbnew.In4_Cu))
s1.BooleanIntersection(s4); s1.Deflate(nm(VIA / 2 + 0.02), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
target["GND"] = polys(s1)
# islands: the plane, and each listed part's GND pad on its own (pads already joined by copper are not merged: each gets a via)
main_layers = {}
b.BuildConnectivity(); con = b.GetConnectivity()
pu = set(z.m_Uuid.AsString() for z in b.Zones() if not z.GetIsRuleArea() and z.GetZoneName() in ("GND-GND", "GND-GND2"))
for t in b.GetTracks():                     # GND copper already joined to the planes is a target too (tracks and vias);
    if t.GetNetname() != "GND":             # copper of GND that reaches no plane is not
        continue
    if not any(x.m_Uuid.AsString() in pu for x in con.GetConnectedItems(t)):
        continue
    for L, lid in RL.items():
        if t.IsOnLayer(lid):
            main_layers.setdefault(L, []).extend(polys(shape(t, lid, 0)))
isl = {"GND": [{"layers": main_layers, "desc": ["plane"], "plane": True, "area": 1e9, "fill_via": target["GND"]}]}
for p in b.GetPads():
    tag = "%s.%s" % (p.GetParentFootprint().GetReference(), p.GetNumber())
    if p.GetNetname() == "GND" and (tag in PADS if PADS else p.GetParentFootprint().GetReference() in REFS):
        e = {"layers": {}, "desc": ["%s.%s" % (p.GetParentFootprint().GetReference(), p.GetNumber())], "plane": False, "area": 0.0, "fill_via": []}
        for L, lid in RL.items():
            if p.IsOnLayer(lid) and (p.FlashLayer(lid) or p.GetDrillSize().x > 0):
                e["layers"][L] = polys(shape(p, lid, 0))
        isl["GND"].append(e)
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
for n in []:
    print("%-8s islands %d (plane %d): %s" % (n, len(isl[n]), sum(e["plane"] for e in isl[n]),
          "; ".join(",".join(e["desc"][:4]) + ("+P" if e["plane"] else "") for e in isl[n] if not e["plane"] or len(isl[n]) < 4)[:300]))
