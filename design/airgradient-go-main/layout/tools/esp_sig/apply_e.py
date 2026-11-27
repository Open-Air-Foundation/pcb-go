"""Write router paths into the board (group epaper, locked) and land each end properly: into a via or pad of its net to
the centre, or onto a track's centreline (the path's last leg extended to it, the track split there, so ends meet end to
end).  usage: KPY apply_paths2.py BOARD paths.json"""
import sys, json, math, os
GROUP = os.environ.get("GROUP", "epaper")
import pcbnew

path, pj = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6; V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
P = lambda v: (mm(v.x), mm(v.y))
grp = next((g for g in b.Groups() if g.GetName() == GROUP), None)
if grp is None:                                       # an empty group is not saved: make it
    grp = pcbnew.PCB_GROUP(b); grp.SetName(GROUP); b.Add(grp)
LID = {"F": pcbnew.F_Cu, "2": pcbnew.In2_Cu, "3": pcbnew.In3_Cu, "B": pcbnew.B_Cu}
W = float(os.environ.get("TRKW", "0.2"))                 # the width obst_*.py routed for
VIA_D, VIA_H = float(os.environ.get('VIA', '0.4')), float(os.environ.get('DRILL', '0.2'))


def add_track(a, c, layer, net):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(W)); t.SetLayer(layer); t.SetNet(net)
    t.SetLocked(True); b.Add(t); grp.AddItem(t); return t


def seg_proj(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; L2 = dx * dx + dy * dy
    k = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    q = (a[0] + k * dx, a[1] + k * dy)
    return q, math.dist(p, q), k


def line_hit(p, d, a, c):
    """Point where the ray p + s d meets the line a-c (None if parallel)."""
    ex, ey = c[0] - a[0], c[1] - a[1]
    den = d[0] * ey - d[1] * ex
    if abs(den) < 1e-12:
        return None
    s = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den
    return (p[0] + s * d[0], p[1] + s * d[1]), s


def land(netname, layer, p, prev):
    """Return extra points to append after p so the path ends in its target copper's centre."""
    net = b.FindNet(netname)
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == netname:
            c = P(v.GetPosition())
            if math.dist(c, p) <= mm(v.GetWidth(pcbnew.F_Cu)) / 2 + 0.08:
                return [c] if math.dist(c, p) > 0.001 else []
    for pad in b.GetPads():
        if pad.GetNetname() == netname and pad.IsOnLayer(layer) and pad.HitTest(V(*p), nm(0.12)):
            c = P(pad.GetPosition())
            return [c] if math.dist(c, p) > 0.001 else []
    best = None
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != netname or t.GetLayer() != layer:
            continue
        a, c = P(t.GetStart()), P(t.GetEnd())
        q, dist, k = seg_proj(p, a, c)
        if dist <= mm(t.GetWidth()) / 2 + 0.08 and (best is None or dist < best[1]):
            best = (t, dist, a, c, q, k)
    if best is None:
        return []
    t, dist, a, c, q, k = best
    target = q                               # perpendicular onto the centreline: a square T, never a 45-degree wedge
    d = (p[0] - prev[0], p[1] - prev[1]); n = math.hypot(*d)
    if dist >= 0.001 and n > 0:
        e = ((q[0] - p[0]) / dist, (q[1] - p[1]) / dist)
        cosang = (d[0] * e[0] + d[1] * e[1]) / n          # 1 straight on, 0.707 a 45-degree turn, 0 a right angle
        if cosang < 0.6:
            hit = line_hit(p, (d[0] / n, d[1] / n), a, c)
            if hit and 0 <= hit[1] <= 0.3:
                target = seg_proj(hit[0], a, c)[0]
    # split the track at target unless it is (near) one of its ends
    if math.dist(target, a) > 0.01 and math.dist(target, c) > 0.01:
        t.SetEnd(V(*target))
        u = pcbnew.PCB_TRACK(b); u.SetStart(V(*target)); u.SetEnd(V(*c)); u.SetWidth(t.GetWidth()); u.SetLayer(t.GetLayer())
        u.SetNet(t.GetNet()); u.SetLocked(t.IsLocked()); b.Add(u)
        g = t.GetParentGroup()
        if g: g.AddItem(u)
    elif math.dist(target, a) <= 0.01:
        target = a
    else:
        target = c
    return [target]


n = 0
for r in json.load(open(pj)):
    net = b.FindNet(r["net"])
    segs = r["segs"]
    if not segs:                             # the islands overlap on two layers: only the via joins them
        for x, y in r["vias"]:
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(VIA_D)); v.SetDrill(nm(VIA_H)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetNet(net); v.SetIsFree(True); v.SetLocked(True); b.Add(v); grp.AddItem(v); n += 1
        continue
    # rebuild as polylines per layer run, landing both ends
    runs = []
    for s in segs:
        if runs and runs[-1]["layer"] == s["layer"] and math.dist(runs[-1]["pts"][-1], s["a"]) < 1e-6:
            runs[-1]["pts"].append(tuple(s["b"]))
        else:
            runs.append({"layer": s["layer"], "pts": [tuple(s["a"]), tuple(s["b"])]})
    first, last = runs[0], runs[-1]
    start_extra = land(r["net"], LID[first["layer"]], first["pts"][0], first["pts"][1])
    end_extra = land(r["net"], LID[last["layer"]], last["pts"][-1], last["pts"][-2])
    first["pts"] = list(reversed(start_extra)) + first["pts"]
    last["pts"] = last["pts"] + end_extra
    for run in runs:
        for a, c in zip(run["pts"], run["pts"][1:]):
            if math.dist(a, c) > 1e-6:
                add_track(a, c, LID[run["layer"]], net); n += 1
    for x, y in r["vias"]:
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(nm(VIA_D)); v.SetDrill(nm(VIA_H)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(net); v.SetIsFree(True); v.SetLocked(True); b.Add(v); grp.AddItem(v); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("added", n)
