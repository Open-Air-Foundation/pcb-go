"""Are the two ground planes (In1 "GND", In4 "GND2") tied together often enough, and where could more vias stand?
(2026-11-27; Tanapat: "ตรวจหน่อยว่าต้องเชื่อม GND1 กับ GND2 เข้าด้วยกันไหม ถ้าต้องเชื่อม via ทำเลย")
usage: KPY gnd_stitch.py BOARD [--plan OUT.json] [--reach R] [--edge E] [--margin M] [--under-parts [--keep-clear REF,REF]]
       KPY gnd_stitch.py BOARD --fence AREA [--within W] [--pitch P] [--plan OUT.json]

Every GND through via and every plated GND hole ties In1 to In4. The script measures, over the area where both planes
have copper, how far each point is from the nearest tie, and the same along the board's outer edge. Limits, from
pcb-layout-rules: GEN-05 (stitching round the board edge, pitch <= 6 mm: a point of the edge band is then <= 3 mm from
a via; general fill lambda/8, 7.4 mm at 2.4 GHz in FR-4: a point <= 3.7 mm from a via) and HS-21 (a ground via within
5.08 mm of every signal via that changes layer).
With --plan it proposes vias (0.4/0.2, as the board's other stitching vias) until no point is further than --reach
(default 3.7 mm) and no edge point further than --edge (default 3.0 mm), and writes them as a hand.py plan. A spot
is legal as in gps/gnd_via_spots.py (every layer; rule 7; hole and edge clearances; AE1's 2.0 mm), lies in both
ground fills, and stands outside every rule area (the battery contacts' plates and pads among them: R-V3-42).
Two more limits keep what the board already has:
- not under a part: outside the box round each footprint's pads, grown by 0.3 mm (BT1's holder and the outline
  footprints do not count). With --under-parts (Tanapat, 2026-11-27, to the offer of more vias under parts:
  "ทำเลย") a via may stand under a part of three pads or more: a module, an IC, a connector, the buzzer. The box
  stays for parts of two pads, where the only room is the gap between the pads (F2 among them: no ground beside
  the cell's unfused node, R-V3-42), and for the parts named by --keep-clear: the SHT4x (SEN-02: no copper under
  it), the SGP41 beside it, the crystal (RF-22). Rule 7 still keeps a via 0.05 mm off every pad, and the board
  tents its vias on both sides. The report names the parts the new vias stand under, and how many vias each
  had under it before;
- not into power copper: 0.5 mm clear of every power zone's fill, except inside the two board-wide planes (+3.3V on
  In2, VDD_SW on In3), where a via may stand with --margin (default 0.6 mm) of that plane's copper all round its
  clearance hole, so it makes no sliver; the planes' pieces and necks are checked again after the refill.

--fence AREA (2026-11-27, the antenna's side of the planes; Tanapat, to the proposal of pulling the two power planes
back from the gnss-antenna area and tying GND to GND2 along it: "ที่ตามที่แนะนำ", read as "do as recommended") looks
only at the band round the rule area AREA: the ties of In1 to In4 that stand within --within (default 1.0 mm) + 0.5 mm
of AREA's outline, and the gaps between them measured along the outline where it lies on the board. With --plan it
proposes vias until no gap is
longer than --pitch (default 2.5 mm: lambda/20 at 1575 MHz in FR-4 is 4.6 mm, GEN-05 and RF-12, taken at 0.55 of it as
RF-12 does at 2.4 GHz) or no legal spot is left in the gap. A spot is legal as above, with two differences: its pad
lies wholly between AREA's outline and W from it, and the rule area AREA-setback (which keeps the power planes W away
from AREA, so the band holds no power copper) does not keep a via out; the margin test of the two planes is not made
there. Run it on the board that already has AREA-setback and its refill.
"""
import json, math, sys

import numpy as np
import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep

args = sys.argv[1:]
opt = lambda name, default: float(args[args.index(name) + 1]) if name in args else default
REACH, EDGE, MARGIN = opt("--reach", 3.7), opt("--edge", 3.0), opt("--margin", 0.6)
PLAN = args[args.index("--plan") + 1] if "--plan" in args else None
UNDER = "--under-parts" in args
FENCE = args[args.index("--fence") + 1] if "--fence" in args else None
WITHIN, PITCH = opt("--within", 1.0), opt("--pitch", 2.5)
KEEP = set(args[args.index("--keep-clear") + 1].split(",")) if "--keep-clear" in args else set()
D, DR, CLR, HOLE_CLR, HOLE_HOLE, EDGE_CLR, AE1_CLR, R7, STEP = 0.4, 0.2, 0.1, 0.2, 0.2, 0.2, 2.0, 0.05, 0.25
b = pcbnew.LoadBoard(args[0])
mm = lambda v: v / 1e6
LAYERS = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]


def poly_of(shape, i):
    o = shape.Outline(i)
    holes = [[(mm(shape.Hole(i, h).CPoint(k).x), mm(shape.Hole(i, h).CPoint(k).y)) for k in range(shape.Hole(i, h).PointCount())] for h in range(shape.HoleCount(i))]
    return Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())], holes).buffer(0)


def fill(layer):
    out = []
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(layer):
            ps = z.GetFilledPolysList(layer)
            out += [poly_of(ps, i) for i in range(ps.OutlineCount())]
    return unary_union(out)


def pad_poly(p, layer):
    s = pcbnew.SHAPE_POLY_SET()
    p.TransformShapeToPolygon(s, layer, 0, 5000, pcbnew.ERROR_INSIDE)
    return poly_of(s, 0)


both = fill(pcbnew.In1_Cu).intersection(fill(pcbnew.In4_Cu))
outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline, True)
board = unary_union([poly_of(outline, i) for i in range(outline.OutlineCount())])
ties, other, pads, holes, ae1, signal_vias, all_vias = [], [], [], [], [], [], []
for t in b.GetTracks():
    q = t.GetStart()
    if t.GetClass() == "PCB_VIA":
        pt = Point(mm(q.x), mm(q.y))
        holes.append(pt.buffer(mm(t.GetDrill()) / 2))
        all_vias.append((mm(q.x), mm(q.y)))
        if t.GetNetname() == "GND":
            ties.append((mm(q.x), mm(q.y)))
        else:
            other.append(pt.buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2))
            signal_vias.append((t.GetNetname(), mm(q.x), mm(q.y)))
    elif t.GetNetname() != "GND":
        e = t.GetEnd()
        other.append(LineString([(mm(q.x), mm(q.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2))
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetPosition()
        ls = [l for l in LAYERS if p.IsOnLayer(l)]
        if p.GetDrillSize().x > 0:
            holes.append(Point(mm(q.x), mm(q.y)).buffer(mm(p.GetDrillSize().x) / 2))
            if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                ties.append((mm(q.x), mm(q.y)))
        if ls:
            g = pad_poly(p, ls[0])
            pads.append(g)
            if p.GetNetname() != "GND":
                other.append(g)
            if f.GetReference() == "AE1":
                ae1.append(g)
rule = unary_union([poly_of(z.Outline(), 0) for z in b.Zones() if z.GetIsRuleArea() and not (FENCE and z.GetZoneName() == FENCE + "-setback")])
other_u, pads_u, holes_u, ae1_u = unary_union(other), unary_union(pads), unary_union(holes), unary_union(ae1)
from shapely.geometry import box as _box
parts, small = {}, {}
for f in b.GetFootprints():
    r = f.GetReference()
    if not r or r == "BT1" or r.startswith(("REF", "G*", "#")) or f.GetPadCount() == 0:
        continue
    bbs = [p.GetBoundingBox() for p in f.Pads()]
    small[r] = f.GetPadCount() < 3
    parts[r] = (_box(min(mm(q.GetLeft()) for q in bbs) - 0.3, min(mm(q.GetTop()) for q in bbs) - 0.3, max(mm(q.GetRight()) for q in bbs) + 0.3, max(mm(q.GetBottom()) for q in bbs) + 0.3), f.GetValue())
assert KEEP <= set(parts), "--keep-clear names no part: %s" % sorted(KEEP - set(parts))
parts_u = unary_union([g for r, (g, _) in parts.items() if not UNDER or r in KEEP or small[r]])
planes, power = [], []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() == "GND":
        continue
    for l in LAYERS:
        if z.IsOnLayer(l):
            ps = z.GetFilledPolysList(l)
            g = unary_union([poly_of(ps, i) for i in range(ps.OutlineCount())])
            (planes if (z.GetNetname(), l) in (("+3.3V", pcbnew.In2_Cu), ("VDD_SW", pcbnew.In3_Cu)) else power).append(g)
power_u = unary_union(power)


def plane_ok(pt):
    for g in planes:
        if g.contains(pt):
            if g.boundary.distance(pt) < D / 2 + 0.25 + MARGIN:   # the hole's clearance plus the margin of copper round it
                return False
        elif g.distance(pt) < 0.5:
            return False
    return True
edge_line = board.boundary
band = board.difference(board.buffer(-1.5)).intersection(both)           # the 1.5 mm inside the outline


def legal(x, y, planes=True):
    pt = Point(x, y)
    return (both.contains(pt) and not rule.contains(pt) and not parts_u.contains(pt) and power_u.distance(pt) >= 0.5 and (not planes or plane_ok(pt))
            and other_u.distance(pt) >= max(D / 2 + CLR, DR / 2 + HOLE_CLR)
            and holes_u.distance(pt) >= max(D / 2 + HOLE_CLR, DR / 2 + HOLE_HOLE) and pads_u.distance(pt) >= D / 2 + R7
            and edge_line.distance(pt) >= D / 2 + EDGE_CLR and ae1_u.distance(pt) >= D / 2 + AE1_CLR)


if FENCE:
    from shapely.ops import linemerge
    area = [poly_of(z.Outline(), 0) for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == FENCE][0]
    on_board = area.exterior.intersection(board.buffer(-EDGE_CLR))                  # AREA's outline where it lies on the board
    if on_board.geom_type != "LineString":
        on_board = max(getattr(linemerge(on_board), "geoms", [linemerge(on_board)]), key=lambda g: g.length)
    path = on_board
    at = lambda s: "(%.2f, %.2f)" % path.interpolate(s).coords[0]
    fence = sorted((path.project(Point(t)), t) for t in ties if 0 < area.distance(Point(t)) <= WITHIN + 0.5)
    ax0, ay0, ax1, ay1 = area.buffer(WITHIN).bounds
    FSTEP = 0.05
    cand = []
    for i in range(int((ax1 - ax0) / FSTEP) + 1):
        for j in range(int((ay1 - ay0) / FSTEP) + 1):
            x, y = ax0 + i * FSTEP, ay0 + j * FSTEP
            d = area.distance(Point(x, y))
            if D / 2 <= d <= WITHIN - D / 2 and legal(x, y, planes=False):
                cand.append((path.project(Point(x, y)), d, x, y))


    def gaps(marks):
        m = [0.0] + sorted(marks) + [path.length]
        return [(m[k + 1] - m[k], m[k], m[k + 1]) for k in range(len(m) - 1)]


    def show(label, marks):
        g = gaps(marks)
        print("%s: %d ties within %.1f mm of %s's outline (%.1f mm of it on the board); gaps along it: %s" % (
            label, len(marks), WITHIN + 0.5, FENCE, path.length, ", ".join("%.1f" % w for w, _, _ in g)))
        print("   longer than %.1f mm: %s" % (PITCH, "; ".join("%.1f mm from %s to %s" % (w, at(lo), at(hi)) for w, lo, hi in g if w > PITCH) or "none"))


    show("now", [s for s, _ in fence])
    runs = []                                                # stretches of the outline that have a legal spot beside them
    for s in sorted(c[0] for c in cand):
        if runs and s - runs[-1][1] < 0.3:
            runs[-1][1] = s
        else:
            runs.append([s, s])
    print("   legal spots in the band: %.2f mm2, beside the outline from %s" % (
        len(cand) * FSTEP * FSTEP, "; ".join("%s to %s" % (at(lo), at(hi)) for lo, hi in runs) or "nowhere"))
    if PLAN:
        marks, new, stuck = [s for s, _ in fence], [], set()
        while True:
            open_ = [g for g in gaps(marks) if g[0] > PITCH and (round(g[1], 3), round(g[2], 3)) not in stuck]
            if not open_:
                break
            w, lo, hi = max(open_)
            fit = [c for c in cand if lo + 0.6 <= c[0] <= hi - 0.6 and all(math.hypot(c[2] - nx, c[3] - ny) >= 1.0 for nx, ny in new)]
            if not fit:
                stuck.add((round(lo, 3), round(hi, 3)))
                continue
            s, d, x, y = min(fit, key=lambda c: (round(abs(c[0] - (lo + hi) / 2), 1), abs(c[1] - WITHIN / 2)))
            marks.append(s)
            new.append((x, y))
        show("with %d new vias" % len(new), marks)
        for x, y in new:
            print("   new via (%.2f, %.2f): %.2f mm from the outline, %.2f mm from AE1's pads" % (x, y, area.distance(Point(x, y)), ae1_u.distance(Point(x, y)) - D / 2))
        json.dump({"remove": [], "tracks": [], "vias": [{"net": "GND", "at": [round(x, 3), round(y, 3)], "d": D, "drill": DR} for x, y in new]}, open(PLAN, "w"), indent=1)
    sys.exit(0)

x0, y0, x1, y1 = board.bounds
pb, pband = prep(both), prep(band)
grid = [(x0 + i * STEP, y0 + j * STEP) for i in range(int((x1 - x0) / STEP) + 1) for j in range(int((y1 - y0) / STEP) + 1)]
grid = [(x, y) for x, y in grid if pb.contains(Point(x, y))]
inband = [pband.contains(Point(x, y)) for x, y in grid]


gx = np.array([g[0] for g in grid]); gy = np.array([g[1] for g in grid]); gb = np.array(inband)


def dist_to(ties_):
    d = np.full(len(grid), 1e9)
    for tx, ty in ties_:
        d = np.minimum(d, np.hypot(gx - tx, gy - ty))
    return d


def report(d, n, label):
    ds = np.sort(d)
    i = int(np.argmax(d))
    print("%s: %d ties of In1 to In4 (GND vias and plated GND holes) on %.0f mm2 covered by both planes" % (label, n, both.area))
    print("   distance from a point of the planes to the nearest tie: median %.2f mm, 95 %% %.2f mm, worst %.2f mm at (%.1f, %.1f)"
          % (ds[len(ds) // 2], ds[int(len(ds) * 0.95)], ds[-1], gx[i], gy[i]))
    print("   area further than %.1f mm from a tie: %.1f mm2; edge band further than %.1f mm: %.1f mm2"
          % (REACH, np.count_nonzero(d > REACH) * STEP * STEP, EDGE, np.count_nonzero(gb & (d > EDGE)) * STEP * STEP))


def hs21(ties_, label):
    sv = sorted(((min(math.hypot(x - tx, y - ty) for tx, ty in ties_), n, x, y) for n, x, y in signal_vias), reverse=True)
    print("   HS-21 %s: %d signal vias; over 5.08 mm from a ground via: %d; the furthest: %s"
          % (label, len(sv), len([r for r in sv if r[0] > 5.08]), ", ".join("%s (%.1f, %.1f) %.2f mm" % (n, x, y, d_) for d_, n, x, y in sv[:3])))


d0 = dist_to(ties)
report(d0, len(ties), "now")
hs21(ties, "now")
if PLAN:
    lim = np.where(gb, EDGE, REACH)
    cand = np.array([legal(x, y) for x, y in grid])
    cx, cy = gx[cand], gy[cand]
    print("   legal spots for a new via: %.0f mm2 of %.0f mm2" % (np.count_nonzero(cand) * STEP * STEP, len(grid) * STEP * STEP))
    new, d, skip = [], d0.copy(), np.zeros(len(grid), bool)
    while True:
        over = np.where(skip, -1.0, d - lim)
        i = int(np.argmax(over))
        if over[i] <= 0:
            break
        dc = np.hypot(cx - gx[i], cy - gy[i])
        for nx, ny in new:                                   # keep new vias 1 mm apart
            dc = np.where(np.hypot(cx - nx, cy - ny) < 1.0, 1e9, dc)
        j = int(np.argmin(dc))
        if dc[j] > lim[i]:
            skip[i] = True                                   # nothing legal reaches this point
            continue
        new.append((float(cx[j]), float(cy[j])))
        d = np.minimum(d, np.hypot(gx - cx[j], gy - cy[j]))
    left = np.count_nonzero(d > lim)
    report(d, len(ties) + len(new), "with %d new vias" % len(new))
    hs21(ties + new, "then")
    under = {}
    for x, y in new:
        for r, (g, val) in parts.items():
            if g.contains(Point(x, y)):
                had = len([1 for hx, hy in all_vias if g.contains(Point(hx, hy))])
                under.setdefault("%s (%s; %d vias under it before)" % (r, val, had), []).append((round(x, 2), round(y, 2)))
    print("   new vias under a part: " + ("; ".join("%s %d" % (k, len(v)) for k, v in sorted(under.items(), key=lambda kv: -len(kv[1]))) or "none"))
    print("   points still beyond the limit (no legal spot reaches them): %.1f mm2" % (left * STEP * STEP))
    if left:
        far_i = np.argsort(-(d - lim))[:400]
        seen = []
        for k in far_i:
            if d[k] > lim[k] and all(math.hypot(gx[k] - sx, gy[k] - sy) > 4 for sx, sy, _ in seen):
                seen.append((gx[k], gy[k], d[k]))
        print("   left open near: " + ", ".join("(%.0f, %.0f) %.1f mm" % t for t in seen[:10]))
    json.dump({"remove": [], "tracks": [], "vias": [{"net": "GND", "at": [round(x, 3), round(y, 3)], "d": D, "drill": DR} for x, y in new]}, open(PLAN, "w"), indent=1)
