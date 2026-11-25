"""Remove dangling tails of the spi-i2c group: a track end or a via that meets nothing else of its net. usage: KPY cleanup.py BOARD"""
import sys
import pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
grp = next(g for g in b.Groups() if g.GetName() == "spi-i2c")
total = 0
shortened = []
loops = 0
while True:
    loops += 1
    if loops > 30: break
    tracks = [t for t in b.GetTracks()]
    pads = list(b.GetPads())
    bynet = {}
    for t in tracks: bynet.setdefault(t.GetNetname(), []).append(t)
    padnet = {}
    for p in pads: padnet.setdefault(p.GetNetname(), []).append(p)
    shortened = []
    mine = [t for t in grp.GetItems() if t.GetClass() in ("PCB_TRACK", "PCB_VIA")]
    dead = []
    for t in mine:
        net = t.GetNetname()
        tid = t.m_Uuid.AsString()
        others = [u for u in bynet.get(net, []) if u.m_Uuid.AsString() != tid]
        def touched(pt, layer):
            if any(p.HitTest(pt) and (layer is None or p.IsOnLayer(layer)) for p in padnet.get(net, [])): return True
            for u in others:
                if u.GetClass() == "PCB_VIA":
                    if (u.GetPosition() - pt).EuclideanNorm() <= u.GetWidth(pcbnew.F_Cu) // 2 + 1000: return True
                elif (layer is None or u.GetLayer() == layer) and u.HitTest(pt, 1000): return True
            return False
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition(); n = 0
            for u in others:
                if u.GetClass() == "PCB_TRACK" and (u.GetStart() - p).EuclideanNorm() < t.GetWidth(pcbnew.F_Cu) // 2 + 1000 or \
                   u.GetClass() == "PCB_TRACK" and (u.GetEnd() - p).EuclideanNorm() < t.GetWidth(pcbnew.F_Cu) // 2 + 1000:
                    n += 1
            lays = {u.GetLayer() for u in others if u.GetClass() == "PCB_TRACK" and ((u.GetStart() - p).EuclideanNorm() < t.GetWidth(pcbnew.F_Cu) // 2 + 1000 or (u.GetEnd() - p).EuclideanNorm() < t.GetWidth(pcbnew.F_Cu) // 2 + 1000)}
            if not any(q.HitTest(p) for q in padnet.get(net, [])) and len(lays) <= 1: dead.append(t)
        else:
            fs, fe = not touched(t.GetStart(), t.GetLayer()), not touched(t.GetEnd(), t.GetLayer())
            if fs and fe: dead.append(t); continue
            if not (fs or fe): continue
            keep = t.GetEnd() if fs else t.GetStart()
            best = None                      # a T on this segment: shorten the tail to it instead of losing the segment
            for u in others:
                pts = [u.GetPosition()] if u.GetClass() == "PCB_VIA" else ([u.GetStart(), u.GetEnd()] if u.GetLayer() == t.GetLayer() else [])
                for q in pts:
                    if t.HitTest(q, t.GetWidth() // 2) and (q - keep).EuclideanNorm() > 1000:
                        d = (q - keep).EuclideanNorm()
                        if best is None or d > best[0]: best = (d, q)
            if best is None: dead.append(t)
            else:
                # project onto the centreline
                a, c = t.GetStart(), t.GetEnd(); ax, ay, cx, cy = a.x, a.y, c.x, c.y; qx, qy = best[1].x, best[1].y
                L2 = (cx - ax) ** 2 + (cy - ay) ** 2; k = max(0, min(1, ((qx - ax) * (cx - ax) + (qy - ay) * (cy - ay)) / L2))
                p = pcbnew.VECTOR2I(int(ax + k * (cx - ax)), int(ay + k * (cy - ay)))
                if fs: t.SetStart(p)
                else: t.SetEnd(p)
                shortened.append(t)
    if not dead and not shortened: break
    for t in dead: b.Delete(t)
    total += len(dead)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("removed", total)
