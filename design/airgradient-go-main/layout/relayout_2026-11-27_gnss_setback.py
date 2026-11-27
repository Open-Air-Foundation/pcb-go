"""Re-layout C, 2026-11-27: the two power planes 1.0 mm back from the antenna's clear area, two more ground vias in
the band that opens, and VDD_SW's link through the BT1/AE1 neck drawn to where the pour now is (R-V3-62).
Tanapat, to the proposal that came with the S11 measurement of a 3.0 board: "ที่ตามที่แนะนำ" (read as "do as
recommended").
usage: <KiCad python> relayout_2026-11-27_gnss_setback.py BOARD.kicad_pcb (project files beside it; the board of commit
fb935fd, after relayout_2026-11-27_usb_uncoupled.py and the net names of eco/sch_eco_2026-11-27_hierarchy.py).
Made with layout/tools/ae1/plane_setback.py, layout/tools/ae1/vdd_sw_link.py and
layout/tools/planes/gnd_stitch.py --fence gnss-antenna; this file replays their result.
- Rule area gnss-antenna-setback on In2 and In3: gnss-antenna's outline grown by 1.0 mm, pours not allowed. +3.3V
  (In2) and VDD_SW (In3) now end 1.0 mm further from the antenna than GND (In1) and GND2 (In4), which still end on
  gnss-antenna's outline: the ground edge the antenna sees does not move. Gone with it: the dead-end tongue of +3.3V
  between LED4's three tracks and the area (x 153.1-154.39, y 65-69) and the 0.36 mm strip of VDD_SW along the area.
- VDD_SW's 0.3 mm link (top band's pour, JP5, to the main pour): its ends stood in pour that is no longer there. Drawn
  again, 7 pieces for 3; see vdd_sw_link.py. No part of it lies inside gnss-antenna's outline any more (1.25 mm of
  it did, 0.12 mm deep), so both ground planes cover all of it; 2.065 mm from AE1's pads as before.
- Ground vias 0.4/0.2 at (153.64, 64.45) and (154.14, 61.65), in the band on the west side. Ties of In1 to In4 within
  1.5 mm of the outline: 6 -> 8; the longest gap between them on the west side 5.7 -> 2.8 mm (lambda/20 at 1575 MHz
  in FR-4 is 4.6 mm). On the south side (the neck and LED4) the gap stays 8.1 mm, from (153.55, 68.45) to
  (161.30, 71.06): all six layers carry tracks through the neck, LED4 and its tracks fill the rest, no legal spot.
No vendor number stands behind the 1.0 mm or the pitch: see plane_setback.py and gnd_stitch.py.
Checks (scratch copies, layout/intake.md step 70):
- DRC 171 -> 171 with every severity, item for item (112 -> 112 as the project shows it); unconnected 0, parity 0.
- angles.py 0, bend check 0; necks, twins, duplicates, copper ends, vias in pads and AE1's 2.0 mm as before.
- +3.3V on In2 one piece, 2327.2 -> 2318.0 mm2. VDD_SW on In3 2130.0 -> 2115.0 mm2, its top band now a piece of
  its own (113.7 mm2) joined by the link alone.
- DC solver: VDD_SW from U25 to JP5 (GNSS) 39.4 -> 61.0 mOhm, 0.8 -> 1.3 mV at 20 mA; to all jumpers 18.4 -> 27.5 mOhm,
  0.9 -> 1.4 mV at 50 mA. +3.3V and ground unchanged.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)

a = d["area"]
assert not [z for z in b.Zones() if z.GetZoneName() == a["name"]], "rule area %s is on the board (already applied?)" % a["name"]
src = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "gnss-antenna"][0]
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True)
z.SetZoneName(a["name"])
layers = pcbnew.LSET()
for name in a["layers"]:
    layers.AddLayer(getattr(pcbnew, name.replace(".", "_")))
z.SetLayerSet(layers)
z.SetDoNotAllowZoneFills(True)
for allow in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
    allow(False)
z.SetHatchStyle(src.GetHatchStyle())
z.Outline().NewOutline()                 # filled in place: SetOutline() takes the shape over and leaves an empty zone
for x, y in a["pts"]:
    z.Outline().Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
b.Add(z)


def key(t):
    if t.Type() == pcbnew.PCB_VIA_T:
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


have = {}
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_ARC_T:
        have.setdefault(json.dumps(key(t)), []).append(t)
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board (already applied?)", len(missing), missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)].pop())
not_free = [json.dumps(k) for k in d.get("not_free", [])]
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(json.dumps(k) not in not_free)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: rule area %s, %d removed, %d added" % (a["name"], len(d["remove"]), len(d["add"])))
