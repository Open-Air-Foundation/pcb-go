"""Re-layout C, 2026-11-25: the power rails +3.3V and VDD_SW and the eight jumper nodes (Tanapat: "ต่อไปล่าง power rail
ทั้งหมด sw, กับ 3.3v", read as ลาก, route). Group 'power-rails', locked.
usage: <KiCad python> relayout_2026-11-25_power_rails.py BOARD.kicad_pcb    (the board's .kicad_pro and .kicad_dru beside it)

As R-V3-41 has it: +3.3V a plane over all of In2 under the other power pours, VDD_SW a pour over all of In3 with the
signals cut into it, as on the routed board ccd19ab5. The copper is replayed from relayout_2026-11-25_power_rails.json
(263 tracks, 59 vias, 4 zones, nm). How it was made, with the tools in tools/power_rails/ (scratch step36 of the session):
  1. add_planes.py: zone '3.3V' (In2, priority 1, so under '3.3V-out' and every other In2 pour) and 'VDD_SW' (In3,
     priority 2), the outlines and settings of the routed board's (0.25 mm clearance and width, solid pads); rule area
     'sw-node-in3' keeps VDD_SW's pour 0.3 mm clear of In2's switch node, as the router kept signals off it.
  2. copy_rails.py + prune_rails.py: the rails' copper of ccd19ab5 where the parts stand as they did there (54 of 81);
     what DRC finds clashing with today's copper dropped, then every chain that reaches no pad.
  3. bridge_33.py: the VBUS track on In2 to R35/R46 (step 6, y 125.4 and x 125.6) and the SYS pour wall U8's output
     off from the rest of the In2 plane. An F.Cu zone '3.3V-bridge' (x 127.6-129.7, from '3.3V-out' down to y 128.0)
     with a 1 mm stitch across the join and three 0.5/0.3 vias at y 127.5 joins them; the vias stand 1.0 mm from the
     USB D- line on B.Cu, so their In4 antipads stay out from under the pair (HS-18). The DC/DC step's own In2 zone
     '3.3V-out' goes: the plane fills its place, while the plane's fill beside it only touched it and was not joined.
  4. rails_obst.py + rails_route.py + apply_rails.py: a 45-degree grid router (F.Cu, In3, B.Cu; 0.3 mm, vias 0.5/0.3)
     takes every pad island of +3.3V or VDD_SW to the nearest via landing in the main piece of its plane, or to copper
     already joined to it, with no via in or touching a pad of the net; the jumper nodes are joined pad to pad. Then
     VDD_SW's piece north of the cell cut-out (cut off by the ePaper lines on In3) over a 1.2 mm F.Cu hop by U18
     (0.4/0.2 vias), and three pads boxed in by step 16's signals with 0.2 mm leads and 0.3/0.15 vias: R62.2,
     C59.2 with U15.9, FPC1.16.
  5. rails_cleanup.py (dangling tails, a via that meets one track and no fill of its net, stubs inside a via) and
     fix_bends.py (two landing corners; U17 pins 14 and 15 joined directly; the dead VDD_SHT lead of the routed board
     through the SHT4x tab's neck: JP2 stands on the tab since cc50d8ae and its node is whole there).
Checks on the installed board: every rail and jumper node one piece (unconnected 373 -> 282), DRC 114 -> 115 (the In2
plane's 0.037 mm neck, the GND-GND plane's figure, most likely the same place at (143.9, 135.2)), parity 0, bend
check no new finding. Power path (Reports/.../power-path-2026-11-24 tools): +3.3V 811 mA to every load 6.3 mV,
U8 to U4 at 426 mA 2.0 mV; busiest via 0.32 A in 0.3 mm (U4 pad 3, copied), the bridge's 0.26 / 0.20 / 0.19 A;
VDD_SW 50 mA 1.2 mV. The tab's neck: +3.3V (F.Cu) and VDD_SW (In3) for JP2, SDA, SCL: four tracks; GND comes with
the GND step.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
data = json.loads((Path(__file__).with_suffix(".json")).read_text())
b = pcbnew.LoadBoard(path)
assert not any(z.GetZoneName() == "3.3V" and z.GetLayer() == pcbnew.In2_Cu for z in b.Zones()), "already applied"
old = [z for z in b.Zones() if z.GetZoneName() == "3.3V-out" and z.GetLayer() == pcbnew.In2_Cu]
assert len(old) == 1
b.Remove(old[0])
grp = pcbnew.PCB_GROUP(b)
grp.SetName("power-rails")
b.Add(grp)
for d in data["zones"]:
    z = pcbnew.ZONE(b)
    z.SetLayer(b.GetLayerID(d["layer"]))
    z.SetZoneName(d["name"])
    o = z.Outline()                          # write into the zone's own outline: SetOutline() keeps a pointer Python frees
    o.NewOutline()
    for x, y in d["pts"]:
        o.Append(x, y)
    if d["rule"]:
        z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(b.FindNet(d["net"]))
        z.SetAssignedPriority(d["prio"]); z.SetLocalClearance(d["clearance"]); z.SetMinThickness(d["minw"])
        z.SetPadConnection(d["padconn"]); z.SetThermalReliefGap(d["tgap"]); z.SetThermalReliefSpokeWidth(d["spoke"])
        z.SetIslandRemovalMode(d["islands"]); z.SetMinIslandArea(d["minisl"])
    z.SetLocked(True)
    b.Add(z)
    if d["name"] == "3.3V-bridge":
        grp.AddItem(z)
for t in data["tracks"]:
    k = pcbnew.PCB_TRACK(b)
    k.SetStart(pcbnew.VECTOR2I(*t["a"])); k.SetEnd(pcbnew.VECTOR2I(*t["b"])); k.SetWidth(t["w"]); k.SetLayer(b.GetLayerID(t["layer"]))
    k.SetNet(b.FindNet(t["net"])); k.SetLocked(True); b.Add(k); grp.AddItem(k)
for v in data["vias"]:
    k = pcbnew.PCB_VIA(b)
    k.SetPosition(pcbnew.VECTOR2I(*v["at"])); k.SetWidth(v["size"]); k.SetDrill(v["drill"]); k.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    k.SetNet(b.FindNet(v["net"])); k.SetIsFree(True); k.SetLocked(True); b.Add(k); grp.AddItem(k)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d tracks, %d vias, %d zones; In2 '3.3V-out' removed" % (len(data["tracks"]), len(data["vias"]), len(data["zones"])))
