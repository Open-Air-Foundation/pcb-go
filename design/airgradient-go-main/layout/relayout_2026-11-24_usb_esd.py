"""Re-layout C, 2026-11-24: U21 out, D7/D8 (TPD1E05U06DPYR, one per USB line) in, on B.Cu inline on the pair (R-V3-48;
schematic: eco/sch_eco_2026-11-24_usb_esd_singles.py; D7/D8 brought in by pcb_import.py first).
usage: <KiCad python> relayout_2026-11-24_usb_esd.py BOARD.kicad_pcb

With U21 gone the pair forms as soon as both lines are on B.Cu: D- runs straight up x 152.812 from its via below USB1's
pad row, D+ joins it 0.5 mm east from its via above the row, and they turn west into the existing run (y 126.4 / 126.9).
- D7 on D+ 0.8 mm past its via (2.2 mm from USB1's pads), GND pad east, GND via 0.64 mm away clear of F1 (on F.Cu above).
- D8 on D- 4.3 mm up from its via, GND pad west, GND via 0.6 mm away clear of USB1 A4B9's VBUS track.
  D8 cannot sit lower: below y 128 its GND via would land on that VBUS track or under USB1's pad row (HS-16: as close to
  the connector as possible; U21's D- pad was 6.8 mm away along the line, D8's I/O pad is 5.8 mm).
- D- spends 1.5 mm more than D+ getting from USB1 (its via is below the pad row). D+ takes it up in a loop east of the
  pair right after D7, where the lines are apart anyway (the loop's east-west legs are solved here for zero skew).
"""
import math
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = lambda v: v / 1e6
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
P = lambda v: (mm(v.x), mm(v.y))
on = lambda p, q: math.dist(p, q) < 0.02
grp = next(g for g in b.Groups() if g.GetName() == "usb")
DP, DM, W = "/USB_D+", "/USB_D-", 0.2


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def track(pts, w, net):
    out = []
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(b.FindNet(net))
        add(t); out.append(t)
    return out


def via(x, y, net, size=0.5, drill=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet(net)); v.SetIsFree(False)
    add(v)


def place(ref, pad1, pad2):
    """Bottom side, pad 1 on pad1 and pad 2 on pad2 (tried at the four quarter turns)."""
    f = b.FindFootprintByReference(ref)
    if not f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for rot in (0, 90, 180, 270):
        f.SetOrientationDegrees(rot)
        p1 = next(p for p in f.Pads() if p.GetNumber() == "1")
        f.Move(V(*pad1) - p1.GetPosition())
        p2 = next(p for p in f.Pads() if p.GetNumber() == "2")
        if on(P(p2.GetPosition()), pad2):
            f.Reference().SetVisible(False)
            f.SetLocked(True)
            return
    raise RuntimeError("no orientation puts %s pad 2 on %s" % (ref, pad2))


# --- U21 and its ground via out
u21 = b.FindFootprintByReference("U21")
assert u21 is not None, "U21 already gone"
b.Delete(u21)
gone = 0
for t in list(grp.GetItems()):
    ends = [P(t.GetPosition())] if t.GetClass() == "PCB_VIA" else [P(t.GetStart()), P(t.GetEnd())] if t.GetClass() == "PCB_TRACK" else []
    if t.GetClass() in ("PCB_TRACK", "PCB_VIA") and t.GetNetname() == "GND" and any(on(e, (155.1, 127.4)) for e in ends):
        b.Delete(t); gone += 1
    elif t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.B_Cu and t.GetNetname() in (DP, DM) \
            and max(e[0] for e in ends) > 128.5 and min(e[1] for e in ends) > 125.5:
        b.Delete(t); gone += 1
assert gone == 2 + 15, gone          # GND track + via; D+ 8 and D- 7 B.Cu segments from the vias at USB1 to x 127.9 / 127.7

# --- D7, D8 and their ground vias
place("D7", (153.312, 128.7), (154.012, 128.7))
place("D8", (152.812, 127.65), (152.112, 127.65))
track([(154.012, 128.7), (154.462, 129.15)], 0.3, "GND")
via(154.462, 129.15, "GND")
track([(152.112, 127.65), (151.5, 127.65)], 0.3, "GND")
via(151.5, 127.65, "GND")

# --- the pair from the vias at USB1 into the run west
track([(152.812, 131.95), (152.812, 127.4), (152.312, 126.9), (127.693, 126.9)], W, DM)
X = 154.1
loop = track([(153.312, 129.5), (153.312, 128.45), (153.562, 128.2), (X, 128.2), (X + 0.25, 127.95), (X + 0.25, 127.7),
              (X, 127.45), (153.569, 127.45), (152.519, 126.4), (127.9, 126.4)], W, DP)


def lengths():
    L = {DP: 0.0, DM: 0.0}
    for t in grp.GetItems():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() in L:
            L[t.GetNetname()] += t.GetLength() / 1e6
    return {DP: L[DP] - (0.93 + 0.707 + 0.688), DM: L[DM] - (0.93 + 0.707 + 0.762)}   # one USB1 leg, no C31/C32 stub


L = lengths()
dx = (L[DM] - L[DP]) / 2                           # the loop's two east-west legs take it up
for t in loop[2:7]:
    for get, set_ in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
        x, y = P(get())
        if x > 153.6:
            set_(V(x + dx, y))
L = lengths()
assert abs(L[DP] - L[DM]) < 0.01, L

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done; loop east to x %.3f; USB1 pad to R pad: D+ %.3f mm, D- %.3f mm" % (X + dx + 0.25, L[DP], L[DM]))
