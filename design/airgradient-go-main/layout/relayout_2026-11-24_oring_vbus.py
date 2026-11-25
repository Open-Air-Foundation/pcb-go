"""Re-layout C, 2026-11-24: VBUS to the ORing's unfitted parts (Tanapat: "ลาก PW ของ oring ต่อเลย"), group 'dcdc-power'.
usage: <KiCad python> s6_oring.py BOARD.kicad_pcb

The ORing U19 already has SYS on VIN2 and its output to R32/U8 (step 4). What it lacked is VBUS: through R35 (470 mOhm, not
fitted) to VIN1, and through R46 (not fitted) to ST. VBUS stays on In2 alone: a 0.8 mm In2 track from the VBUS strip at
F1 west along y 125.4 (south of the SYS band and of L2's no-pour area, where tracks may pass), north along x 125.6 (west of
the DC/DC's '3.3V-out') to a via by R35 pad 1; a 0.4 mm spur at y 115.35 to a via by R46 pad 1 (no current: a pull-up).
With R35 fitted VIN1 would carry the load from USB, about 1 A: the 41 mm of In2 add about 50 mOhm to R35's 470.
"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
grp = next(g for g in b.Groups() if g.GetName() == "dcdc-power")


def add(item):
    item.SetLocked(True)
    b.Add(item)
    grp.AddItem(item)


def track(pts, w, layer):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(b.FindNet("VBUS"))
        add(t)


def via(x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(nm(0.5)); v.SetDrill(nm(0.3)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(b.FindNet("VBUS")); v.SetIsFree(False)
    add(v)


track([(155.9, 125.4), (125.6, 125.4), (125.6, 109.63)], 0.8, pcbnew.In2_Cu)
via(125.6, 109.63)
track([(125.6, 109.63), (126.42, 109.63)], 0.8, pcbnew.F_Cu)              # R35 pad 1
track([(125.6, 115.35), (128.33, 115.35)], 0.4, pcbnew.In2_Cu)
via(128.33, 115.35)
track([(128.33, 115.35), (128.33, 114.62)], 0.4, pcbnew.F_Cu)             # R46 pad 1

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done")
