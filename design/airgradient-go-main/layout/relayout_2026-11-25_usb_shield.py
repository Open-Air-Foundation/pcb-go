"""Re-layout C, 2026-11-25: USB1's three shell-leg links all 1.0 mm (Tanapat, on a screenshot of legs 1-4 at 0.2 mm beside
legs 2-3 at 1.0 mm: "ทำไมไม่เท่ากัน", then "ทำให้ใหญ่เท่ากัน"). Group 'usb-cc'.
usage: <KiCad python> relayout_2026-11-25_usb_shield.py BOARD.kicad_pcb    (project files beside it)

Legs 2-3 kept ccd19ab5's 1.0 mm; legs 1-4 and 4-3 had lost theirs to A1B12's new GND vias (relayout_2026-11-25_usb_gnd.py)
and the router had laid 0.2 mm. Now:
- legs 1-4: 1.0 mm at x 148.59, 0.15 mm west of the leg centres (still over both legs): 0.22 mm from the GND via
  (149.56, 132.9) (hole 0.32) and 0.22 mm from the SDA via (147.622, 134.24) (hole 0.32);
- legs 4-3: 1.0 mm at y 135.695: 0.155 mm from the GND via (151.262, 134.84) (hole 0.255) and from the SCL via
  (154.0, 136.6) (hole 0.255), 0.305 mm from SCL's track along y 136.6.
Clearance rules: 0.1 mm copper, 0.2 mm from a hole. Checks: DRC 115 -> 115, no new item; parity 0; unconnected 108.
"""
import sys
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
g = next(g for g in b.Groups() if g.GetName() == "usb-cc")
items = list(g.GetItems())
SH = "Net-(C1-Pad2)"
for a, c in (((148.662, 132.2), (148.662, 134.75)), ((149.0, 135.29), (157.1, 135.29))):
    hit = [t for t in items if t.GetClass() == "PCB_TRACK" and t.GetNetname() == SH and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, ("not on the board (already applied?)", a, c); items.remove(hit[0]); b.Delete(hit[0])
for a, c in (((148.59, 132.0), (148.59, 134.9)), ((149.0, 135.695), (157.1, 135.695))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(1.0)); t.SetLayer(pcbnew.F_Cu)
    t.SetNet(b.FindNet(SH)); t.SetLocked(True); b.Add(t); g.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("shell links 1.0 mm")
