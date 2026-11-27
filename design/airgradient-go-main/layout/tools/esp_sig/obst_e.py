"""Obstacles and islands with In2 as a routing layer (esp_sig copy of charger_sig/obst_v.py; copy of ../epaper_router/obst_dump.py for the charger and S12 signals: only the EXTRA nets, via
size from VIA, and In2 power zones named in IN2_OK are no via obstacle by outline; their fills still give way).  usage: KPY obst_dump.py BOARD OUT.json
Polygons are already inflated: 'trk' by clearance + half the track width (+ a grid margin), 'via' by clearance + the via
radius. Copper zones on the routing layers are obstacles by their OUTLINE (a signal must not cut a power pour); In2's
power zones are via obstacles. Islands: each target net's copper grouped by contact, as raw shapes."""
import sys, json, math
import pcbnew

path, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
import os
NETS = [n for n in os.environ.get("EXTRA", "").split(",") if n]
IN2_OK = set(n for n in os.environ.get("IN2_OK", "").split(",") if n)
W, CLR, VIA, MARG = float(os.environ.get("TRKW", "0.2")), 0.1, float(os.environ.get("VIA", "0.4")), 0.025   # TRKW: track width
TRK = CLR + W / 2 + MARG                 # 0.2
VIAI = CLR + VIA / 2 + MARG              # 0.325
nm = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6
RL = {"F": pcbnew.F_Cu, "2": pcbnew.In2_Cu, "3": pcbnew.In3_Cu, "B": pcbnew.B_Cu}   # In2 too: the +3.3V plane yields like the other planes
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


def bucket(net):
    return net if net in NETS else "_base"


obst = {}                                # obst[kind][layer][bucket] = [polygons]
def add(kind, layer, net, ps):
    obst.setdefault(kind, {}).setdefault(layer, {}).setdefault(bucket(net), []).extend(ps)


items = []                               # (net, item) of copper
for p in b.GetPads():
    items.append((p.GetNetname(), p))
for t in b.GetTracks():
    items.append((t.GetNetname(), t))
for net, it in items:
    for L, lid in ALL.items():
        if not it.IsOnLayer(lid):
            continue
        if it.Type() == pcbnew.PCB_PAD_T and not it.FlashLayer(lid) and it.GetDrillSize().x == 0:
            continue
        if L in RL:
            add("trk", L, net, polys(shape(it, lid, TRK)))
        add("via", L, net, polys(shape(it, lid, VIAI)))
    if it.Type() == pcbnew.PCB_PAD_T and it.GetDrillSize().x > 0:          # holes: 0.2 mm hole clearance for vias
        s = pcbnew.SHAPE_POLY_SET()
        it.TransformHoleToPolygon(s, nm(0.2 + VIA / 2 + MARG), nm(0.005), pcbnew.ERROR_OUTSIDE)
        for L in ALL: add("via", L, net, polys(s))
        s = pcbnew.SHAPE_POLY_SET()                                          # and for tracks, NPTH included
        it.TransformHoleToPolygon(s, nm(0.2 + W / 2 + MARG), nm(0.005), pcbnew.ERROR_OUTSIDE)
        for L in RL: add("trk", L, net, polys(s))
    if it.Type() == pcbnew.PCB_VIA_T:
        s = pcbnew.SHAPE_POLY_SET(); s.NewOutline()
        c = it.GetPosition(); r = it.GetDrillValue() / 2e6 + 0.2 + 0.1 + MARG    # hole to hole 0.2 (+ our hole radius 0.1)
        for k in range(24):
            a = 2 * math.pi * k / 24
            s.Append(nm(mm(c.x) + r * math.cos(a)), nm(mm(c.y) + r * math.sin(a)))
        for L in ALL: add("via", L, net, polys(s))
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
            if z.GetZoneName() == "l2-noplane" and L in ("2", "3", "B"):       # no signal under the DC/DC coil
                add("trk", L, "_rule", polys(pcbnew.SHAPE_POLY_SET(s)))
        continue
    if z.GetZoneName() in ("3.3V", "VDD_SW", "GND-GND", "GND-GND2"):
        continue                                                          # the planes yield to tracks and vias
    net = z.GetNetname()
    for L, lid in ALL.items():
        if not z.IsOnLayer(lid):
            continue
        if net in ("GND",) and L in ("1", "4"):
            continue                                                          # the planes: vias pass with antipads
        s = pcbnew.SHAPE_POLY_SET(z.Outline())
        if L in RL:
            t = pcbnew.SHAPE_POLY_SET(s); t.Inflate(nm(TRK), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
            add("trk", L, net, polys(t))
        if L == "2" and net in IN2_OK:
            continue                                                          # a via may pass this wide strip
        v = pcbnew.SHAPE_POLY_SET(s); v.Inflate(nm(VIAI), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
        add("via", L, net, polys(v))
        if net == "/SW" and L == "2":                                         # no signal on In3 under the switch node
            t = pcbnew.SHAPE_POLY_SET(s); t.Inflate(nm(0.3), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
            add("trk", "3", "_rule", polys(t))
# BT1-'s clip plate lies under the board (R-V3-42): no signal on B.Cu and no via in its area
for box in (((103.6, 79.2), (107.3, 79.2), (107.3, 85.6), (103.6, 85.6)), ((156.6, 79.2), (160.3, 79.2), (160.3, 85.6), (156.6, 85.6))):
    clip = pcbnew.SHAPE_POLY_SET(); clip.NewOutline()      # BT1- and BAT+ clip plates
    for x, y in box: clip.Append(nm(x), nm(y))
    t = pcbnew.SHAPE_POLY_SET(clip); t.Inflate(nm(TRK), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
    add("trk", "B", "_rule", polys(t))
    v = pcbnew.SHAPE_POLY_SET(clip); v.Inflate(nm(VIAI), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005))
    for L in ALL: add("via", L, "_rule", polys(v))
# board area allowed for track centres and via centres
ol = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol, False)
allow = {}
for k, d in (("trk", 0.3 + W / 2), ("via", 0.3 + VIA / 2)):
    s = pcbnew.SHAPE_POLY_SET(ol); s.Deflate(nm(d), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.005)); allow[k] = polys(s)
# islands of the target nets
isl = {}
for net in NETS:
    its = [it for n, it in items if n == net]
    parent = list(range(len(its)))
    def f(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    sh = []
    for it in its:
        d = {}
        for L, lid in RL.items():
            if it.IsOnLayer(lid) and not (it.Type() == pcbnew.PCB_PAD_T and not it.FlashLayer(lid) and it.GetDrillSize().x == 0):
                d[L] = shape(it, lid, 0)
        sh.append(d)
    for i in range(len(its)):
        for k in range(i):
            for L in set(sh[i]) & set(sh[k]):
                a = pcbnew.SHAPE_POLY_SET(sh[i][L]); a.BooleanIntersection(sh[k][L])
                if a.OutlineCount():
                    parent[f(i)] = f(k); break
    groups = {}
    for i in range(len(its)):
        groups.setdefault(f(i), []).append(i)
    isl[net] = []
    for g in groups.values():
        e = {"layers": {}, "desc": []}
        for i in g:
            for L, s in sh[i].items():
                e["layers"].setdefault(L, []).extend(polys(pcbnew.SHAPE_POLY_SET(s)))
            it = its[i]
            if it.Type() == pcbnew.PCB_PAD_T:
                e["desc"].append("%s.%s" % (it.GetParentFootprint().GetReference(), it.GetNumber()))
        isl[net].append(e)
bb = ol.BBox()
json.dump({"obst": obst, "allow": allow, "islands": isl, "box": [mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())],
           "params": {"W": W, "VIA": VIA, "TRK": TRK, "VIAI": VIAI}}, open(out, "w"))
print("islands:", {n: len(v) for n, v in isl.items()})
