"""Copy the ESP32 signal copper of the routed board (ccd19ab5) whose parts still stand where they stood: the 32 kHz crystal
(XTAL_32K_P/N: U4, Y1, C87, C88) and UART0 (U0TXD/U0RXD: U4 to R74/R75; MCU_TX/MCU_RX: R74/R75 to U18). F.Cu, B.Cu, In3
and vias, into group 'esp-sig' (dissolved at the end: the board has no groups since Tanapat's save 8a81b2b1). Then prune_g.py
drops what clashes or hangs on nothing, and drop_in3 the In3 pieces.
usage: KPY copy_esp.py OLD BOARD"""
import math
import sys

import pcbnew

OLD, path = sys.argv[1], sys.argv[2]
NETS = ["/XTAL_32K_P", "/XTAL_32K_N", "/U0TXD", "/U0RXD", "/MCU_TX", "/MCU_RX"]
o = pcbnew.LoadBoard(OLD); b = pcbnew.LoadBoard(path)
for ref in ("U4", "Y1", "C87", "C88", "R74", "R75", "U18"):            # the parts these nets join must stand as they did
    f, g = b.FindFootprintByReference(ref), o.FindFootprintByReference(ref)
    assert (f.GetPosition().x, f.GetPosition().y, f.GetOrientationDegrees()) == (g.GetPosition().x, g.GetPosition().y, g.GetOrientationDegrees()), ref
grp = pcbnew.PCB_GROUP(b); grp.SetName("esp-sig"); b.Add(grp)
n = 0
for t in o.GetTracks():
    if t.GetNetname() not in NETS or t.GetClass() == "PCB_ARC":
        continue
    if t.GetClass() == "PCB_TRACK" and t.GetLayer() not in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In3_Cu):
        continue
    if t.GetClass() == "PCB_VIA":
        c = pcbnew.PCB_VIA(b); c.SetPosition(t.GetPosition()); c.SetWidth(t.GetWidth(pcbnew.F_Cu)); c.SetDrill(t.GetDrill())
        c.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); c.SetIsFree(True)
    else:
        c = pcbnew.PCB_TRACK(b); c.SetStart(t.GetStart()); c.SetEnd(t.GetEnd()); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
    c.SetNet(b.FindNet(t.GetNetname())); c.SetLocked(False); b.Add(c); grp.AddItem(c); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("copied", n)
