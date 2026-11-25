"""+3.3V bridge from the DC/DC output to the In2 plane. The VBUS track on In2 to R35/R46 (step 6, along y 125.4 and up
x 125.6) and the SYS pour wall U8's output off from the rest of the +3.3V plane, so all of +3.3V crosses here:
an F.Cu zone (priority 6, under '3.3V-out' 7) from the '3.3V-out' zone south to y 128.0, x 127.6 to 129.7 (west of the
l2-noplane area, east of C25's ground pad), and three 0.5/0.3 vias at y 127.5, south of VBUS on In2 and 1.0 mm from the
USB D- line on B.Cu (y 126.5), so their In4 antipads stay out from under the pair (HS-18).
usage: KPY bridge_33.py BOARD"""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
grp = next(g for g in b.Groups() if g.GetName() == "power-rails")
net = b.FindNet("+3.3V")
# the DC/DC step's own In2 zone '3.3V-out' (priority 2) goes: the plane (priority 1) fills its place, while next to it
# the plane's fill only touched it and stayed apart (same-net fills that merely touch are not joined)
old = [z for z in b.Zones() if z.GetZoneName() == "3.3V-out" and z.GetLayer() == pcbnew.In2_Cu]
assert len(old) == 1
b.Remove(old[0])
src = next(z for z in b.Zones() if z.GetZoneName() == "3.3V-out" and z.GetLayer() == pcbnew.F_Cu)
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.F_Cu); z.SetNet(net); z.SetZoneName("3.3V-bridge")
o = z.Outline(); o.NewOutline()
for x, y in ((127.6, 123.0), (129.7, 123.0), (129.7, 128.0), (127.6, 128.0)):
    o.Append(nm(x), nm(y))
z.SetAssignedPriority(6); z.SetLocalClearance(src.GetLocalClearance()); z.SetMinThickness(src.GetMinThickness())
z.SetPadConnection(src.GetPadConnection()); z.SetThermalReliefGap(src.GetThermalReliefGap())
z.SetThermalReliefSpokeWidth(src.GetThermalReliefSpokeWidth()); z.SetIslandRemovalMode(src.GetIslandRemovalMode())
z.SetLocked(True); b.Add(z); grp.AddItem(z)
# the higher zone carves the lower one, so the two fills only touch at y 123.51 and are not joined: a 1 mm stitch
t = pcbnew.PCB_TRACK(b); t.SetStart(V(128.65, 122.8)); t.SetEnd(V(128.65, 124.2)); t.SetWidth(nm(1.0)); t.SetLayer(pcbnew.F_Cu)
t.SetNet(net); t.SetLocked(True); b.Add(t); grp.AddItem(t)
for x in (127.95, 128.65, 129.35):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, 127.5)); v.SetWidth(nm(0.5)); v.SetDrill(nm(0.3))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net); v.SetIsFree(True); v.SetLocked(True); b.Add(v); grp.AddItem(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("bridge: zone + 3 vias")
