"""Tidy of group 'ui' after the router: a 0.05 mm /QON_3V3 sliver inside R78.2 goes; Net-(Q4-C) (copied from ccd19ab5): the
D6 branch stopped 0.09 mm off the Q4-U6 diagonal (copper over copper): it now ends on that line at (117.785, 134.865),
the line split there (a perpendicular T, ends meeting). usage: KPY ui_tidy.py BOARD"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); N = lambda v: int(round(v * 1e6))
g = next(g for g in b.Groups() if g.GetName() == "ui")
def find_t(net, a, c):
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() != net: continue
        s, e = t.GetStart(), t.GetEnd()
        for p, q in ((s, e), (e, s)):
            if abs(p.x - N(a[0])) < 600 and abs(p.y - N(a[1])) < 600 and abs(q.x - N(c[0])) < 600 and abs(q.y - N(c[1])) < 600: return t
    raise SystemExit("not found %s %s %s" % (net, a, c))
def track(net, a, c, w, L):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(N(a[0]), N(a[1]))); t.SetEnd(pcbnew.VECTOR2I(N(c[0]), N(c[1])))
    t.SetWidth(N(w)); t.SetLayer(L); t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); g.AddItem(t)
b.Delete(find_t("/QON_3V3", (128.492, 132.910), (128.492, 132.860)))
X = (117.78495, 134.86505)
for a, c in (((118.5, 134.15), (117.85, 134.8)), ((118.3199, 135.4), (117.4699, 134.55))):
    t = find_t("Net-(Q4-C)", a, c); w = t.GetWidth() / 1e6; b.Delete(t)
track("Net-(Q4-C)", (118.5, 134.15), X, 0.2, pcbnew.F_Cu)
track("Net-(Q4-C)", (118.3199, 135.4), X, 0.2, pcbnew.F_Cu)
track("Net-(Q4-C)", X, (117.4699, 134.55), 0.2, pcbnew.F_Cu)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print("tidied")
