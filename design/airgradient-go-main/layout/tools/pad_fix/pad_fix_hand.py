"""The pad entries pad_centres.py cannot carry (Tanapat, 2026-11-26, after the pad audit: "แก้ทั้งหมด").
usage: <KiCad python> pad_fix_hand.py BOARD.kicad_pcb STAGE      STAGE: stubs | hand
stubs  13 dead stubs inside a pad whose track already reaches the centre, and the dangling two-piece stub on U4.21
       (/EEPA, ends in free space at (120.848, 117.74)): removed. Then pad_centres.py carries the ends they blocked.
hand   one edit per pad, each judged like fix_angles (nodes <= 45 degrees outside pads, no piece along another of its net,
       copper keeps from other nets what it kept or 0.12 mm, holes 0.2 mm):
  C25.1  +3.3V 1 mm bridge between zones 3.3V-out and 3.3V-bridge ended beside the pad: up, then 45 degrees to the centre
  C20.2  +5V turned 90 degrees inside the pad 0.54 mm off centre: the run from Q1 jogs 45 degrees to the centre, the run to
         C23 starts there
  L3.1   +3.3V ran through the pad 0.4 mm off centre: the diagonal from the via to C45 now passes through the centre
  C1.1   GND from the via ended on a T 0.09 mm off centre: 45-degree jog to the centre
  CN1.1  +5V from C47 ended on a T 0.41 mm off centre: its last 0.58 mm runs 45 degrees to the centre
  R42.2  /GDR ended on a T 0.095 mm off centre: jog to the centre
  C6.2   PMID: via 0.5/0.3 sat half on the pad between C3.2 and C6.2 (no 0.6 mm gap there): the via goes to C6.2's centre
         (filled and capped, like C30.2 and C66.2), the 0.75 mm track from C3.2's centre runs on to it
  R77.2  GND from C50.1 to its via crossed the pad's upper half: now through the centre
  U10.7  GND (B.Cu) from the via to U10.4 crossed the pad's corner, the pad had no other copper: the run to U10.4 keeps
         0.33 mm off the corner, a new run joins the via to the centre"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "angles"))
import pcbnew
import geom
import fix_angles_core as core
from geom import V

path, STAGE = sys.argv[1], sys.argv[2]
B = geom.Board(path)
b = B.b
near = lambda p, q: math.dist(p, q) < 0.003


def centre(ref, num):
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]
    return (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)


def seg(net, layer, a, c):
    m = [s for s in B.segs if s.net == net and s.layer == layer and ((near(s.a, a) and near(s.b, c)) or (near(s.a, c) and near(s.b, a)))]
    assert len(m) == 1, ("piece not found", net, a, c, len(m))
    return m[0]


def node(net, layer, p):
    m = [n for n in B.node_at.values() if n.net == net and n.layer == layer and near(n.at, p)]
    assert len(m) == 1, ("node not found", net, p, len(m))
    return m[0]


def edit(name, net, layer, removed, moved, added, touch, w=None):
    removed = [seg(net, layer, *x) for x in removed]
    mv = {}
    for (a0, c0), (a1, c1) in moved:
        s = seg(net, layer, a0, c0)
        mv[s] = (a1, c1) if near(s.a, a0) else (c1, a1)
    s0 = (removed + list(mv))[0]
    w = w or s0.w
    m = core.judge(B, net, layer, w, removed, mv, added, touch)
    assert m is not None, ("rejected", name)
    core.apply(B, net, layer, w, s0.item.GetParentGroup(), s0.item.IsLocked(), removed, mv, added)
    B.refresh(); B.nodes()
    print("%-7s done, copper moved up to %.3f mm" % (name, m))


F, Bk = pcbnew.F_Cu, pcbnew.B_Cu
B.nodes()
if STAGE == "stubs":
    stubs = [("C27", "1", "Net-(U3-REG25)", F, (154.403, 99.144)), ("C50", "2", "VDD_S12", F, (148.222, 114.448)),
             ("C70", "2", "VDD_EXP", F, (113.463, 96.870)), ("D3", "2", "/PREVGL", F, (137.102, 66.210)),
             ("D4", "1", "GND", Bk, (138.227, 67.055)), ("FPC1", "11", "/ePaper D{slash}C", Bk, (131.120, 68.130)),
             ("Q5", "2", "/RESE", F, (140.140, 68.200)), ("Q5", "3", "Net-(Q5-D)", F, (139.362, 66.190)),
             ("R10", "2", "/PMID_GD", F, (151.390, 115.480)), ("R25", "1", "GND", F, (111.282, 105.585)),
             ("U14", "4", "/SDA", F, (142.200, 133.948)), ("U17", "15", "VDD_EXP", F, (112.312, 97.265)),
             ("U23", "10", "/SCL", F, (153.975, 107.255))]
    kill = []
    for ref, num, net, layer, e in stubs:
        C = centre(ref, num)
        n = node(net, layer, e)
        assert len(n.segs) == 1 and not n.mid, (ref, "not a dead end")
        s = n.segs[0]
        f = s.b if near(s.a, e) else s.a
        e = n.at
        nf = B.node(s, f)
        assert math.dist(f, C) <= 0.01 and len(nf.segs) + len(nf.mid) >= 2, (ref, "the stub's other end is not the centre joint")
        kill.append(s)
    for s in [seg("/EEPA", F, (121.520, 117.670), (120.918, 117.670)), seg("/EEPA", F, (120.918, 117.670), (120.848, 117.740))]:
        kill.append(s)
    n = node("/EEPA", F, (120.848, 117.740))
    assert len(n.segs) == 1 and not B.anchored("/EEPA", F, (120.848, 117.740)), "U4.21 stub is joined"
    for s in kill:
        b.Delete(s.item)
    print("stubs removed: %d pieces" % len(kill))
elif STAGE == "hand":
    c = centre("C25", "1")
    j = (128.650, c[1] + (c[0] - 128.650))
    edit("C25.1", "+3.3V", F, [], [(((128.650, 124.200), (128.650, 122.800)), ((128.650, 124.200), j))], [(j, c)], [j])

    c = centre("C20", "2")
    j = (140.690, c[1] - (140.690 - c[0]))
    edit("C20.2", "+5V", F, [], [(((140.690, 116.200), (140.690, 118.155)), ((140.690, 116.200), j)),
                                 (((140.690, 118.155), (141.150, 118.155)), (c, (141.150, 118.155)))], [(j, c)], [j])

    c = centre("L3", "1")
    j1 = (139.902, c[1] + (139.902 - c[0])); j2 = (c[0] - (c[1] - 62.000), 62.000)
    edit("L3.1", "+3.3V", F, [((139.902, 62.640), (139.262, 62.000))],
         [(((139.902, 63.470), (139.902, 62.640)), ((139.902, 63.470), j1)), (((139.262, 62.000), (137.982, 62.000)), (j2, (137.982, 62.000)))],
         [(j1, c), (c, j2)], [j1, j2])

    c = centre("C1", "1")
    j = (146.462, c[1] + (c[0] - 146.462))
    edit("C1.1", "GND", F, [], [(((146.462, 131.730), (146.462, 131.990)), (j, (146.462, 131.990)))], [(j, c)], [j])

    e = (140.690, 112.650)                                         # the CN1.1 end of the run to Q1.6 (pad centre within 3 um)
    j = (e[0] + (113.060 - e[1]), 113.060)
    edit("CN1.1", "+5V", F, [], [(((140.690, 113.060), (142.520, 113.060)), (j, (142.520, 113.060)))], [(j, e)], [j])

    c = centre("R42", "2")
    j = (c[0], 69.690 + (128.162 - c[0]))
    edit("R42.2", "/GDR", F, [], [(((128.162, 69.690), (127.914, 69.938)), ((128.162, 69.690), j))], [(j, c)], [j])

    c = centre("C6", "2")
    v = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "PMID" and near((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), (154.135, 118.015))]
    assert len(v) == 1
    edit("C6.2", "PMID", F, [], [(((153.605, 118.015), (154.135, 118.015)), ((153.605, 118.015), c))], [], [])
    v[0].SetPosition(V(c))
    print("C6.2    via moved to the pad centre (%.3f, %.3f)" % c)

    c = centre("R77", "2")
    p0 = (149.182, 114.530)
    j1 = (c[0] - (p0[1] - c[1]), p0[1]); j2 = (c[0] + (c[1] - 113.865), 113.865)
    edit("R77.2", "GND", F, [((149.182, 114.530), (149.372, 114.340)), ((149.372, 114.340), (151.162, 114.340)), ((151.162, 114.340), (151.637, 113.865))],
         [(((151.637, 113.865), (152.237, 113.865)), (j2, (152.237, 113.865)))], [(p0, j1), (j1, c), (c, j2)], [p0, j1, j2])

    c = centre("U10", "7")
    via = (153.162, 133.740); e4 = (154.167, 134.260)
    j1 = (e4[0] - (e4[1] - via[1]), via[1]); j2 = (via[0], c[1] - (via[0] - c[0]))
    edit("U10.7", "GND", Bk, [((153.682, 134.260), (153.162, 133.740)), ((154.167, 134.260), (153.682, 134.260))], [],
         [(via, j1), (j1, e4), (via, j2), (j2, c)], [via, j1, j2])
elif STAGE == "vias":
    def move_via(net, frm, to, edits):
        """edits: [(layer, removed [(a, c)], added [(a, c)], touch)], judged with the via at its new spot"""
        v = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == net and near((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), frm)]
        assert len(v) == 1, ("via not found", net, frm)
        r = v[0].GetWidth(pcbnew.F_Cu) / 2e6
        h = v[0].GetDrillValue() / 2e6
        cu, hc, hh = 9.0, 9.0, 9.0                                 # the via at its new spot against everything of other nets, every layer
        for s in B.segs:
            if s.net != net:
                d = geom.pt_seg(to, s.a, s.b)[0]
                cu, hc = min(cu, d - r - s.w / 2), min(hc, d - h - s.w / 2)
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T and t.m_Uuid.AsString() != v[0].m_Uuid.AsString():
                d = math.dist(to, (t.GetPosition().x / 1e6, t.GetPosition().y / 1e6))
                hh = min(hh, d - h - t.GetDrillValue() / 2e6)
                if t.GetNetname() != net:
                    cu, hc = min(cu, d - r - t.GetWidth(pcbnew.F_Cu) / 2e6), min(hc, d - h - t.GetWidth(pcbnew.F_Cu) / 2e6)
        for p in b.GetPads():
            if p.GetNetname() == net:
                continue
            for L in b.GetEnabledLayers().CuStack():
                if p.IsOnLayer(L) and (p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH or p.FlashLayer(L)):
                    poly = p.GetEffectivePolygon(L)
                    d = 0.0 if poly.Contains(V(to)) else math.sqrt(poly.SquaredDistance(V(to))) / 1e6
                    cu, hc = min(cu, d - r), min(hc, d - h)
        for p in b.GetPads():
            if p.GetDrillSize().x > 0:
                hh = min(hh, math.dist(to, (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)) - h - p.GetDrillSize().x / 2e6)
        own = min(math.sqrt(q.GetEffectivePolygon(L).SquaredDistance(V(to))) / 1e6 - r if not q.GetEffectivePolygon(L).Contains(V(to)) else -r
                  for q in b.GetPads() for L in (pcbnew.F_Cu, pcbnew.B_Cu) if q.IsOnLayer(L) and math.dist(to, (q.GetPosition().x / 1e6, q.GetPosition().y / 1e6)) < 3)
        assert cu >= 0.1 - 1e-4 and hc >= 0.2 - 1e-4 and hh >= 0.2 - 1e-4 and own >= 0.05, ("via spot too close", net, to, cu, hc, hh, own)
        keep = B.vias_by[net]
        B.vias_by[net] = [x for x in keep if not near(x[0], frm)] + [(to, r)]
        plan = []
        for L, rm, add, touch in edits:
            rm = [seg(net, L, *x) for x in rm]
            m = core.judge(B, net, L, rm[0].w, rm, {}, add, touch)
            assert m is not None, ("rejected", net, B.lname(L))
            plan.append((L, rm, add))
        B.vias_by[net] = keep
        for L, rm, add in plan:
            core.apply(B, net, L, rm[0].w, rm[0].item.GetParentGroup(), rm[0].item.IsLocked(), rm, {}, add)
        v[0].SetPosition(V(to))
        B.refresh(); B.nodes()
        print("via %-16s (%.3f, %.3f) -> (%.3f, %.3f)" % (net, *frm, *to))

    # C9.1 (Net-(U3-BAT)): the via sat on the pad's right edge, 0.4 mm from C9.2 (/BAT-), boxed in by /BAT+_RS, /BAT-
    # and /SCL vias, and left of the pad /SCL runs on In3. It goes under the pad's left half, 0.051 mm below it; F.Cu runs
    # from the centre straight down and 45 degrees to it (the leg to the old spot goes); B.Cu runs 45 degrees up to its old course.
    c = centre("C9", "1")
    X = (154.600, 102.023)
    j = (c[0], X[1] - (c[0] - X[0]))
    k = (X[0] + (X[1] - 101.462), 101.462)
    move_via("Net-(U3-BAT)", (155.210, 101.582), X, [
        (F, [((155.090, 101.462), (154.895, 101.462)), ((155.210, 101.582), (155.090, 101.462))], [(c, j), (j, X)], [j]),
        (Bk, [((155.210, 101.582), (155.628, 101.582)), ((155.860, 101.350), (155.628, 101.582))],
             [(X, k), (k, (155.748, 101.462)), ((155.748, 101.462), (155.860, 101.350))], [k, (155.748, 101.462)])])
    # R18.1 (Net-(U5-TS)): the via sat inside the pad, 0.16 mm under its centre; the F.Cu track from the left already
    # reaches the centre. The via goes onto that track 0.06 mm left of the pad; B.Cu runs between U16's pads to its old diagonal.
    X = (148.510, 115.640)
    move_via("Net-(U5-TS)", (148.990, 115.640), X, [
        (F, [((148.712, 115.640), (145.112, 115.640))], [((145.112, 115.640), X), (X, (148.712, 115.640))], [X]),
        (Bk, [((148.990, 115.640), (149.040, 115.690)), ((149.512, 115.690), (149.040, 115.690)), ((149.912, 116.090), (149.512, 115.690))],
             [(X, (149.462, 115.640)), ((149.462, 115.640), (149.912, 116.090))], [(149.462, 115.640), (149.912, 116.090)])])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
