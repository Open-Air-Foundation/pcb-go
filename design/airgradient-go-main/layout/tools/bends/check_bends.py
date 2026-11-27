#!/usr/bin/env python3
"""Independent check of track bends on a KiCad board (read-only).

Rule: every bend of a track is exactly 45 degrees; straight-on (0) allowed; arcs exempt.
Usage: KiCad python3 check_bends.py BOARD OUTDIR
Writes OUTDIR/findings.csv, OUTDIR/summary.txt, OUTDIR/junctions3.csv
"""
import sys, math, csv, fnmatch, collections, os
import pcbnew

BOARD = sys.argv[1]
OUT = sys.argv[2]
NM = 1e6            # nm per mm
TOL = 1000          # 1 um endpoint tolerance, nm
ANG_TOL = 0.5       # degrees
MIN_LEN = 0.02      # mm, direction check threshold
NOTE_LEN = 0.05     # mm, below this a finding is a note

TODAY = ["/LED_1_*", "/LED_2_*", "/LED_3_*", "/LED_4_*", "Net-(U20-ADDR0)", "VDD_BAK", "+3.3V",
         "Net-(Q5-D)", "Net-(C48-Pad2)", "Net-(AE1-A)", "/GNSS_T", "/GNSS_RF", "/PM_SDA", "/PM_SCL",
         "Net-(C75-Pad2)", "/CO_RE", "/CO_CE", "/CO_S", "/CO_VOUT", "/CO_AIN1", "/CO_ZERO",
         "Net-(U22-WE)", "Net-(U22-C1)", "Net-(U22-C2)", "VDD_SW"]


def is_today(net):
    return any(fnmatch.fnmatchcase(net, p) for p in TODAY)


def mm(v):
    return round(v / NM, 4)


def dev45(deg):
    r = deg % 45.0
    return min(r, 45.0 - r)


def ang_between(v1, v2):
    n1 = math.hypot(*v1); n2 = math.hypot(*v2)
    if n1 == 0 or n2 == 0:
        return float('nan')
    c = (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


b = pcbnew.LoadBoard(BOARD)
cu_ids = list(b.GetEnabledLayers().CuStack())
lname = {i: pcbnew.LayerName(i) for i in cu_ids}

segs, arcs, vias = [], [], []
for t in b.GetTracks():
    cls = t.GetClass()
    if cls == "PCB_VIA":
        vias.append(dict(net=t.GetNetname(), x=t.GetPosition().x, y=t.GetPosition().y,
                         r=t.GetWidth(pcbnew.F_Cu) / 2, obj=t))
    elif cls == "PCB_TRACK":
        s, e = t.GetStart(), t.GetEnd()
        segs.append(dict(kind="seg", net=t.GetNetname(), layer=t.GetLayer(), a=(s.x, s.y), b=(e.x, e.y),
                         w=t.GetWidth(), len=math.hypot(e.x - s.x, e.y - s.y)))
    elif cls == "PCB_ARC":
        s, e, m = t.GetStart(), t.GetEnd(), t.GetMid()
        c = t.GetCenter()
        arcs.append(dict(kind="arc", net=t.GetNetname(), layer=t.GetLayer(), a=(s.x, s.y), b=(e.x, e.y),
                         mid=(m.x, m.y), c=(c.x, c.y), w=t.GetWidth()))

# pads per net with polygons per layer
pads_by_net = collections.defaultdict(list)
for p in b.GetPads():
    net = p.GetNetname()
    entry = dict(ref=p.GetParentFootprint().GetReference() + "." + p.GetNumber(),
                 pos=(p.GetPosition().x, p.GetPosition().y), spos=(p.ShapePos(pcbnew.F_Cu).x, p.ShapePos(pcbnew.F_Cu).y) if hasattr(p, 'ShapePos') else None,
                 polys={}, obj=p)
    for L in cu_ids:
        if p.IsOnLayer(L):
            try:
                entry['polys'][L] = p.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
            except Exception:
                pass
    pads_by_net[net].append(entry)


def pad_at(net, L, pt):
    """returns (centre_ref, inside_ref)"""
    centre = inside = None
    v = pcbnew.VECTOR2I(int(round(pt[0])), int(round(pt[1])))
    for pe in pads_by_net.get(net, []):
        if L not in pe['polys']:
            continue
        for c in (pe['pos'], pe['spos']):
            if c and math.hypot(c[0] - pt[0], c[1] - pt[1]) <= TOL:
                centre = pe['ref']
        if inside is None and pe['polys'][L].Contains(v):
            inside = pe['ref']
    return centre, inside


from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union


def sps_to_shapely(sps):
    polys = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        pts = [(o.CPoint(j).x, o.CPoint(j).y) for j in range(o.PointCount())]
        holes = []
        for h in range(sps.HoleCount(i)):
            hc = sps.Hole(i, h)
            holes.append([(hc.CPoint(j).x, hc.CPoint(j).y) for j in range(hc.PointCount())])
        if len(pts) >= 3:
            polys.append(Polygon(pts, holes).buffer(0))
    return unary_union(polys)


pad_geom = {}   # (net, layer) -> shapely union of own-net pads


def pads_union(net, L):
    key = (net, L)
    if key not in pad_geom:
        gs = [sps_to_shapely(pe['polys'][L]) for pe in pads_by_net.get(net, []) if L in pe['polys']]
        # own-net via rings on this layer also hide a corner
        gs += [Point(vv['x'], vv['y']).buffer(vv['r'], 32) for vv in vias_by_net.get(net, [])
               if vv['obj'].IsOnLayer(L)]
        pad_geom[key] = unary_union(gs) if gs else None
    return pad_geom[key]


def seg_geom(s):
    if s['a'] == s['b']:
        return Point(s['a']).buffer(s['w'] / 2, 32)
    return LineString([s['a'], s['b']]).buffer(s['w'] / 2, 32)


def coverage(net, L, geom):
    pu = pads_union(net, L)
    if pu is None or geom.area == 0:
        return 0.0
    return geom.intersection(pu).area / geom.area


def nearest_pad_centre(net, L, pt):
    best = (None, 1e18)
    for pe in pads_by_net.get(net, []):
        if L not in pe['polys']:
            continue
        d = math.hypot(pe['pos'][0] - pt[0], pe['pos'][1] - pt[1])
        if d < best[1]:
            best = (pe['ref'], d)
    return best


vias_by_net = collections.defaultdict(list)
for vv in vias:
    vias_by_net[vv['net']].append(vv)


def via_at(net, L, pt):
    best = None
    for vv in vias_by_net.get(net, []):
        if not vv['obj'].IsOnLayer(L):
            continue
        d = math.hypot(vv['x'] - pt[0], vv['y'] - pt[1])
        if d <= max(vv['r'], TOL):
            if best is None or d < best:
                best = d
    return best


# ---------- 1. direction ----------
findings = []
for i, s in enumerate(segs):
    s['id'] = i
    if s['len'] / NM < MIN_LEN:
        continue
    d = math.degrees(math.atan2(-(s['b'][1] - s['a'][1]), s['b'][0] - s['a'][0])) % 360
    dv = dev45(d)
    s['dir'] = d
    if dv > ANG_TOL:
        ca, ia = pad_at(s['net'], s['layer'], s['a'])
        cb, ib = pad_at(s['net'], s['layer'], s['b'])
        both_in = bool(ia and ib)
        sev = "note" if (both_in or s['len'] / NM < NOTE_LEN) else "fix"
        findings.append(dict(cat="1-direction", sev=sev, net=s['net'], layer=lname[s['layer']],
                             x=mm((s['a'][0] + s['b'][0]) / 2), y=mm((s['a'][1] + s['b'][1]) / 2),
                             evidence=f"dir {d:.2f} deg ({dv:.2f} off 45-grid), len {s['len']/NM:.3f} mm, "
                                      f"w {s['w']/NM:.3f}, ends ({mm(s['a'][0])},{mm(s['a'][1])})->({mm(s['b'][0])},{mm(s['b'][1])}), "
                                      f"in-pad a={ia or '-'} b={ib or '-'}",
                             score=dv * s['len'] / NM, today=is_today(s['net'])))

# ---------- endpoint clustering ----------
items = segs + arcs
ends_by_group = collections.defaultdict(list)
for idx, it in enumerate(items):
    it['idx'] = idx
    for k in ('a', 'b'):
        ends_by_group[(it['net'], it['layer'])].append((it[k][0], it[k][1], idx, k))

clusters = []   # dict(net, layer, pt, ends=[(idx,k)])
for (net, L), ends in ends_by_group.items():
    parent = list(range(len(ends)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    grid = collections.defaultdict(list)
    for j, (x, y, _, _) in enumerate(ends):
        gx, gy = int(x // TOL), int(y // TOL)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k in grid.get((gx + dx, gy + dy), []):
                    if math.hypot(ends[k][0] - x, ends[k][1] - y) <= TOL:
                        parent[find(j)] = find(k)
        grid[(gx, gy)].append(j)
    groups = collections.defaultdict(list)
    for j in range(len(ends)):
        groups[find(j)].append(j)
    for g in groups.values():
        xs = sum(ends[j][0] for j in g) / len(g); ys = sum(ends[j][1] for j in g) / len(g)
        clusters.append(dict(net=net, layer=L, pt=(xs, ys), ends=[(ends[j][2], ends[j][3]) for j in g]))

end_cluster = {}
for ci, c in enumerate(clusters):
    for e in c['ends']:
        end_cluster[e] = ci
    c['via'] = via_at(c['net'], c['layer'], c['pt'])          # inside a same-net via ring
    c['at_via'] = c['via'] is not None and c['via'] <= TOL     # at the via centre ("a via there")
    c['pad_centre'], c['pad_in'] = pad_at(c['net'], c['layer'], c['pt'])


def vec_in(it, k):
    """direction travelling INTO endpoint k of a segment"""
    o = 'b' if k == 'a' else 'a'
    return (it[k][0] - it[o][0], it[k][1] - it[o][1])


def arc_tangent_in(it, k):
    # tangent of arc travelling into endpoint k; arc goes a->mid->b
    cx, cy = it['c']; px, py = it[k]
    rx, ry = px - cx, py - cy
    t1 = (-ry, rx); t2 = (ry, -rx)
    o = 'b' if k == 'a' else 'a'
    # pick tangent pointing away from the arc body (mid) toward continuing direction
    mx, my = it['mid']
    toward_mid = (mx - px, my - py)
    # travelling into k, we come from mid side; tangent into k points away from mid
    return t1 if (t1[0] * toward_mid[0] + t1[1] * toward_mid[1]) < 0 else t2


turn_count = 0
turn_hist = collections.Counter()
seg_arc_junctions = []
junc3 = []
via_turns = []
for ci, c in enumerate(clusters):
    n = len(c['ends'])
    if n == 2 and not c['at_via'] and c['pad_centre'] is None:
        (i1, k1), (i2, k2) = c['ends']
        A, B = items[i1], items[i2]
        if A['kind'] == 'seg' and B['kind'] == 'seg':
            vin = vec_in(A, k1)
            vo = vec_in(B, k2); vout = (-vo[0], -vo[1])
            ang = ang_between(vin, vout)
            turn_count += 1
            ok = (ang <= ANG_TOL) or abs(ang - 45) <= ANG_TOL
            bucket = ("0" if ang <= ANG_TOL else "45" if abs(ang - 45) <= ANG_TOL else
                      "90" if abs(ang - 90) <= ANG_TOL else "135" if abs(ang - 135) <= ANG_TOL else
                      "180" if abs(ang - 180) <= ANG_TOL else "other")
            turn_hist[bucket] += 1
            c['turn'] = ang
            if not ok:
                short = min(A['len'], B['len']) / NM
                w = max(A['w'], B['w'])
                corner = (seg_geom(A).union(seg_geom(B))).intersection(Point(c['pt']).buffer(w, 32))
                cov = coverage(c['net'], c['layer'], corner)
                pref, pd = nearest_pad_centre(c['net'], c['layer'], c['pt'])
                padbranch = pd <= 10 * TOL   # vertex within 10 um of a pad centre: two tracks leaving the pad
                sev = "note" if (cov >= 0.9 or short < NOTE_LEN or padbranch) else "fix"
                rank = {"135": 4, "180": 5, "90": 3, "other": 2}[bucket]
                findings.append(dict(cat="2-turn", sev=sev, net=c['net'], layer=lname[c['layer']],
                                     x=mm(c['pt'][0]), y=mm(c['pt'][1]),
                                     evidence=f"turn {ang:.2f} deg; seg lens {A['len']/NM:.3f}/{B['len']/NM:.3f} mm; "
                                              f"corner {cov*100:.0f}% under own pads/vias; nearest pad centre {pref} "
                                              f"{pd/1000:.1f} um away"
                                              f"{'; in via ring %.3f mm off centre' % (c['via']/NM) if c['via'] is not None else ''}"
                                              f"{'; = pad-centre branch' if padbranch else ''}",
                                     score=rank * 100 + min(ang, 180 - ang if ang > 90 else ang), today=is_today(c['net'])))
        else:
            # segment-arc or arc-arc: tangent continuity
            vs = []
            for (ii, kk), sign in (((i1, k1), 1), ((i2, k2), -1)):
                it = items[ii]
                v = vec_in(it, kk) if it['kind'] == 'seg' else arc_tangent_in(it, kk)
                vs.append((v[0] * sign, v[1] * sign))
            ang = ang_between(vs[0], vs[1])
            seg_arc_junctions.append((c['net'], lname[c['layer']], mm(c['pt'][0]), mm(c['pt'][1]), round(ang, 2)))
    elif n == 2 and c['at_via'] and all(items[i]['kind'] == 'seg' for i, _ in c['ends']):
        (i1, k1), (i2, k2) = c['ends']
        vo = vec_in(items[i2], k2)
        ang = ang_between(vec_in(items[i1], k1), (-vo[0], -vo[1]))
        if not (ang <= ANG_TOL or abs(ang - 45) <= ANG_TOL):
            vd = min((vv['r'] * 2 for vv in vias_by_net[c['net']] if math.hypot(vv['x'] - c['pt'][0], vv['y'] - c['pt'][1]) <= max(vv['r'], TOL)), default=0)
            via_turns.append((c['net'], lname[c['layer']], mm(c['pt'][0]), mm(c['pt'][1]), round(ang, 1),
                              f"via d {vd/NM:.2f} track w {max(items[i1]['w'], items[i2]['w'])/NM:.2f}",
                              "TODAY" if is_today(c['net']) else ""))
    elif n >= 3 and c['via'] is None and c['pad_in'] is None:
        dirs = []
        for ii, kk in c['ends']:
            it = items[ii]
            v = vec_in(it, kk) if it['kind'] == 'seg' else arc_tangent_in(it, kk)
            dirs.append(round(math.degrees(math.atan2(v[1], -v[0])) % 360, 1))  # leaving direction, y up
        junc3.append(dict(net=c['net'], layer=lname[c['layer']], x=mm(c['pt'][0]), y=mm(c['pt'][1]), n=n,
                          branch_angle="leaving dirs " + "/".join(str(d) for d in sorted(dirs)),
                          today=is_today(c['net'])))

# T-junctions and dangling ends (degree-1 away from pads/vias)
segs_by_group = collections.defaultdict(list)
for s in segs:
    segs_by_group[(s['net'], s['layer'])].append(s)


def point_seg(pt, s):
    ax, ay = s['a']; bx, by = s['b']; px, py = pt
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(px - ax, py - ay), 0
    t = ((px - ax) * dx + (py - ay) * dy) / L2
    tc = max(0, min(1, t))
    return math.hypot(px - (ax + tc * dx), py - (ay + tc * dy)), t


tjuncs, dangling = [], []
for ci, c in enumerate(clusters):
    if len(c['ends']) != 1 or c['via'] is not None or c['pad_in'] is not None:
        continue
    idx, k = c['ends'][0]
    hit = None
    for s in segs_by_group[(c['net'], c['layer'])]:
        if s['idx'] == idx:
            continue
        d, t = point_seg(c['pt'], s)
        if d <= max(TOL, s['w'] / 2) and 0 < t < 1:
            hit = s
            break
    if hit:
        it = items[idx]
        br = vec_in(it, k) if it['kind'] == 'seg' else arc_tangent_in(it, k)
        thr = (hit['b'][0] - hit['a'][0], hit['b'][1] - hit['a'][1])
        a = ang_between(br, thr); a = min(a, 180 - a)
        tjuncs.append(dict(net=c['net'], layer=lname[c['layer']], x=mm(c['pt'][0]), y=mm(c['pt'][1]),
                           n="T", branch_angle=round(a, 2), today=is_today(c['net'])))
    else:
        dangling.append((c['net'], lname[c['layer']], mm(c['pt'][0]), mm(c['pt'][1])))

# ---------- 3. short cuts ----------
for s in segs:
    if 'dir' not in s and s['len'] == 0:
        continue
    d = math.degrees(math.atan2(-(s['b'][1] - s['a'][1]), s['b'][0] - s['a'][0])) % 360
    if dev45(d) > ANG_TOL or s['len'] >= s['w']:
        continue
    ca, cb = end_cluster.get((s['idx'], 'a')), end_cluster.get((s['idx'], 'b'))
    if ca is None or cb is None:
        continue
    CA, CB = clusters[ca], clusters[cb]
    if len(CA['ends']) != 2 or len(CB['ends']) != 2:
        continue
    oa = [e for e in CA['ends'] if e[0] != s['idx']]
    ob = [e for e in CB['ends'] if e[0] != s['idx']]
    if not oa or not ob:
        continue
    A, B = items[oa[0][0]], items[ob[0][0]]
    if A['kind'] != 'seg' or B['kind'] != 'seg':
        continue
    vin = vec_in(A, oa[0][1])
    vo = vec_in(B, ob[0][1]); vout = (-vo[0], -vo[1])
    tot = ang_between(vin, vout)
    t1 = ang_between(vin, (-vec_in(s, [e[1] for e in CA['ends'] if e[0] == s['idx']][0])[0],
                           -vec_in(s, [e[1] for e in CA['ends'] if e[0] == s['idx']][0])[1]))
    t2 = ang_between(vec_in(s, [e[1] for e in CB['ends'] if e[0] == s['idx']][0]), vout)
    if abs(tot - 90) <= 1.0 and abs(t1 - 45) <= 1.0 and abs(t2 - 45) <= 1.0:
        inpad = CA['pad_in'] or CB['pad_in']
        orient = "diagonal" if abs((d % 90) - 45) <= ANG_TOL else "orthogonal"
        # corner copper: chamfer plus the neighbours within one width of it
        w = max(s['w'], A['w'], B['w'])
        corner = (seg_geom(s).union(seg_geom(A)).union(seg_geom(B))).intersection(
            LineString([s['a'], s['b']]).buffer(w, 32) if s['len'] > 0 else Point(s['a']).buffer(w, 32))
        cov = coverage(s['net'], s['layer'], corner)
        # short chamfer = square-looking corner, so shortness is the defect: graded by pad cover only
        sev = "note" if cov >= 0.9 else "fix"
        findings.append(dict(cat="3-shortcut", sev=sev, net=s['net'], layer=lname[s['layer']],
                             x=mm((s['a'][0] + s['b'][0]) / 2), y=mm((s['a'][1] + s['b'][1]) / 2),
                             evidence=f"{orient} chamfer {s['len']/NM:.3f} mm < width {s['w']/NM:.3f} mm, "
                                      f"neighbours turn {tot:.1f} deg in total ({t1:.0f}+{t2:.0f}); corner {cov*100:.0f}% under own pads/vias"
                                      f"{' (' + inpad + ')' if inpad else ''}",
                             score=300 + (1 - s['len'] / s['w']) * 100 - cov * 50, today=is_today(s['net'])))

# ---------- output ----------
sevrank = {"fix": 0, "note": 1}
catrank = {"2-turn": 0, "3-shortcut": 1, "1-direction": 2}
findings.sort(key=lambda f: (sevrank[f['sev']], catrank[f['cat']], -f['score']))
for n_, f in enumerate(findings, 1):
    f['id'] = f"F{n_:03d}"
with open(os.path.join(OUT, "findings.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "cat", "sev", "today", "net", "layer", "x", "y", "evidence", "score"])
    w.writeheader()
    for f in findings:
        w.writerow(f)
with open(os.path.join(OUT, "junctions3.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["net", "layer", "x", "y", "n", "branch_angle", "today"])
    w.writeheader()
    for j in junc3:
        w.writerow(j)
    for j in tjuncs:
        w.writerow(j)

lines = []
P = lines.append
P(f"board {BOARD}")
P(f"PCB_TRACK {len(segs)}  PCB_ARC {len(arcs)}  PCB_VIA {len(vias)}")
P(f"segments < {MIN_LEN} mm (not direction-checked): {sum(1 for s in segs if s['len']/NM < MIN_LEN)}; zero-length: {sum(1 for s in segs if s['len']==0)}")
P(f"two-segment free joints evaluated: {turn_count}; histogram {dict(turn_hist)}")
for cat in ("1-direction", "2-turn", "3-shortcut"):
    fs = [f for f in findings if f['cat'] == cat]
    ft = [f for f in fs if f['today']]
    P(f"{cat}: total {len(fs)} (fix {sum(f['sev']=='fix' for f in fs)}, note {sum(f['sev']=='note' for f in fs)}); "
      f"today's nets {len(ft)} (fix {sum(f['sev']=='fix' for f in ft)}, note {sum(f['sev']=='note' for f in ft)})")
P(f"4-junctions >=3 ends away from pads/vias: {len(junc3)} (today {sum(j['today'] for j in junc3)}); "
  f"T-junctions (end on another segment's middle): {len(tjuncs)} (today {sum(j['today'] for j in tjuncs)})")
for j in junc3[:10]:
    P(f"   {j['net']} {j['layer']} ({j['x']}, {j['y']}) n={j['n']}{' TODAY' if j['today'] else ''}")
P("   T-junctions:")
for j in tjuncs[:10]:
    P(f"   {j['net']} {j['layer']} ({j['x']}, {j['y']}) branch {j['branch_angle']} deg{' TODAY' if j['today'] else ''}")
tiny_off = [s for s in segs if 0 < s['len'] / NM < MIN_LEN and
            dev45(math.degrees(math.atan2(-(s['b'][1] - s['a'][1]), s['b'][0] - s['a'][0])) % 360) > ANG_TOL]
P(f"info: segments < {MIN_LEN} mm that are off the 45-grid: {len(tiny_off)}")
for s in tiny_off[:10]:
    P(f"   {s['net']} {lname[s['layer']]} ({mm(s['a'][0])},{mm(s['a'][1])})->({mm(s['b'][0])},{mm(s['b'][1])}) len {s['len']/NM:.4f}")
P(f"info: two same-layer segments meeting at a via (excluded from 2) with a turn other than 0/45: {len(via_turns)}")
for v in via_turns:
    P(f"   {v}")
P(f"dangling ends away from pads/vias/segments: {len(dangling)}")
for d in dangling[:15]:
    P(f"   {d}")
P(f"5-arcs: {len(arcs)}; nets {sorted(collections.Counter(a['net'] for a in arcs).items())}")
P(f"   arc-segment joints (tangent mismatch deg): {seg_arc_junctions}")
open(os.path.join(OUT, "summary.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
