"""Re-layout C, 2026-11-24: BMS signals round U3 copied from the routed board ccd19ab5, where every part they touch stands
exactly where it stands now (Tanapat: "ต่อไปทำการลาก signal ของ bms ให้เสร็จ"). Group 'bms-signals'.
usage: <KiCad python> relayout_2026-11-24_bms_signals_copy.py OLD_ROUTED.kicad_pcb BOARD.kicad_pcb

Copied: U3's SRP, SRN, BAT, VPWR, PACKP, CHG, DSG nets and Q3's two gate nets; the Kelvin taps of BAT+ (R8 pad 1 side to
C5, C10, R5, R9, R6) and of BAT+_RS (R8 pad 2 side to C73, R12); C72-C73's middle node; C82's GND via. TS and REG25:
only their F.Cu links between U3, C27 and C26 (their way to NTC2 ran on In3 and is drawn anew).
"""
import sys

import pcbnew

OLD, path = sys.argv[1], sys.argv[2]
o = pcbnew.LoadBoard(OLD)
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
grp = pcbnew.PCB_GROUP(b)
grp.SetName("bms-signals")
b.Add(grp)
WHOLE = {"Net-(U3-VPWR)", "Net-(U3-BAT)", "Net-(U3-SRP)", "Net-(U3-SRN)", "Net-(U3-PACKP)", "Net-(U3-CHG)", "Net-(U3-DSG)",
         "Net-(Q3-G-PadB1)", "Net-(Q3-G-PadB2)", "Net-(C72-Pad2)"}


def box(t, x0, y0, x1, y1):
    bb = t.GetBoundingBox()
    return mm(bb.GetLeft()) >= x0 and mm(bb.GetRight()) <= x1 and mm(bb.GetTop()) >= y0 and mm(bb.GetBottom()) <= y1


def keep(t):
    net = t.GetNetname()
    if net in WHOLE:
        return box(t, 151.0, 94.0, 161.5, 104.5)
    if net in ("Net-(U3-TS)", "Net-(U3-REG25)"):
        return t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu and box(t, 153.3, 98.9, 155.5, 100.3)
    if net == "/BAT+":
        return t.GetClass() != "PCB_VIA" and t.GetWidth() <= 300000 and box(t, 151.5, 94.5, 158.0, 104.0)
    if net == "/BAT+_RS":
        return t.GetClass() != "PCB_VIA" and t.GetWidth() <= 200000 and box(t, 158.0, 94.5, 160.0, 96.6)
    if net == "GND":
        return box(t, 159.5, 84.0, 161.0, 85.2)
    return False


def same(t, u):
    if t.GetClass() != u.GetClass() or t.GetNetname() != u.GetNetname():
        return False
    if t.GetClass() == "PCB_VIA":
        return (t.GetPosition() - u.GetPosition()).EuclideanNorm() < 20000
    ends = lambda x: {(round(x.GetStart().x, -4), round(x.GetStart().y, -4)), (round(x.GetEnd().x, -4), round(x.GetEnd().y, -4))}
    return t.GetLayer() == u.GetLayer() and ends(t) == ends(u)


have = list(b.GetTracks())
added, skipped = 0, 0
for t in o.GetTracks():
    if not keep(t):
        continue
    if any(same(t, u) for u in have):
        skipped += 1
        continue
    if t.GetClass() == "PCB_VIA":
        c = pcbnew.PCB_VIA(b)
        c.SetPosition(t.GetPosition()); c.SetWidth(t.GetWidth(pcbnew.F_Cu)); c.SetDrill(t.GetDrill())
        c.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); c.SetIsFree(True)       # keeps its net (a via met only by a zone would take the plane's)
    else:
        assert t.GetClass() == "PCB_TRACK", t.GetClass()
        c = pcbnew.PCB_TRACK(b)
        c.SetStart(t.GetStart()); c.SetEnd(t.GetEnd()); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
    c.SetNet(b.FindNet(t.GetNetname()))
    c.SetLocked(True)
    b.Add(c)
    grp.AddItem(c)
    added += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("copied %d items (%d already on the board)" % (added, skipped))
