"""Re-layout C, 2026-11-26: the watchdog U7 (TPL5010) and the memory module U26 (Tanapat: "ทำ watchdog กับ memory"). New group
'wd-mem'. usage: <KiCad python> relayout_2026-11-26_wd_mem.py BOARD.kicad_pcb    (project files beside it)

Start: the board as Tanapat saved it (c785cf3f: VDD_SW on B.Cu moved up to y 129.61, two QON pieces redrawn by hand).
Nets: /WD_RST (U7.4 to U4 pad 8, IO4), /EN (U7.6, C33, U4 pad 45, R31), Net-(U7-DELAY/M_RST) (U7.3, R25); /NAND SCLK, MISO,
MOSI (U26 pads 5, 7, 3 to R64, R67, R66), /NAND CS laid again, /SD_DAT1 and /SD_DAT2 (U26 pads 8, 1 to R58, R54: not
fitted, kept for a microSD socket on the module's land). How (scratch step61, tools/wd_mem/README.md):
1. U7, R25, R31, C33 and U4 stand as on the routed board ccd19ab5: its copper of EN and DELAY/M_RST comes whole; its WD_RST
   clashed with today's copper and was laid again by the router.
2. Blocked best path: SCLK, MISO, MOSI run best straight down from U26's pads through the module's open notch to the 33 ohm
   resistors, and CS's F.Cu diagonal from U26.2 to its via (122.372, 108.43) crossed all three. The diagonal went; the
   router laid SCLK first (the clock: straight on F.Cu, no via), then MISO, MOSI (each crosses SCLK: 2 vias, unavoidable
   with the land's pin order and the resistor column), CS (a via under pad 2 onto its old B.Cu run), SD_DAT2, SD_DAT1,
   WD_RST; vias 0.3/0.15, In3 closed (the VDD_SW pour).
3. CS's old via and its B.Cu branch, now dead, out; the join one 45-degree run. Without that via In1 and In2 flowed into its
   old antipad through four necks 0.034-0.088 mm (DRC connection width): rule area 'cs-old-via-lobe' (In1, In2, no fill)
   keeps the planes as they were there. Pad exits onto the grid, in-pad slivers out.
WD_RST's F.Cu leg runs in the pocket under U4, as CHG_INT, SCL, ePaper BUSY and others already do.
Lengths: WD_RST 22.2 mm (2 vias), EN 7.1, DELAY 1.7; NAND SCLK 7.9 (0), MISO 8.3 (2), MOSI 4.3 (2), CS 27.2 -> 25.1 (2),
SD_DAT1 15.6 (2), SD_DAT2 8.7 (0).
Checks: DRC 113 -> 113, no new item; parity 0; unconnected 77 -> 67 (the eight nets, no other item changed); angles.py 0 / 0
/ 0 / 0, bend check 0; no pad exit off the grid, in-pad sliver, free end, loose via, doubled piece, twin or loop; zone
pieces unchanged (In1 -4.6, In2 -4.6, In4 -3.9, In3 VDD_SW -4.0 mm2 for nine vias), no plane neck; return path the same;
DC solver: +3.3V and GND loss +0.1 mW, the rest unchanged.
"""
import json
import math
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6))


def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]


assert not any(g.GetName() == "wd-mem" for g in b.Groups()), "group 'wd-mem' is on the board (already applied?)"
have = {json.dumps(key(t)): t for t in b.GetTracks()}
missing = [k for k in d["remove"] if json.dumps(k) not in have]
assert not missing, ("not on the board", missing[:3])
for k in d["remove"]:
    b.Delete(have[json.dumps(k)])
g = pcbnew.PCB_GROUP(b); g.SetName("wd-mem"); b.Add(g)
groups = {x.GetName(): x for x in b.Groups()}
for k in d["add"]:
    k, gname, locked = k[:-2], k[-2], k[-1]
    if k[0] == "V":
        o = pcbnew.PCB_VIA(b); o.SetPosition(pcbnew.VECTOR2I(k[2], k[3])); o.SetWidth(k[4]); o.SetDrill(k[5])
        o.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); o.SetIsFree(True)
    else:
        o = pcbnew.PCB_TRACK(b); o.SetStart(pcbnew.VECTOR2I(*k[3])); o.SetEnd(pcbnew.VECTOR2I(*k[4])); o.SetWidth(k[5]); o.SetLayer(b.GetLayerID(k[2]))
    o.SetNet(b.FindNet(k[1])); o.SetLocked(locked); b.Add(o)
    if gname:
        groups[gname].AddItem(o)
have = {json.dumps(key(t)): t for t in b.GetTracks()}
for k in d.get("regroup", []):                                  # pieces the router drew again exactly where they were
    groups[k[-1]].AddItem(have[json.dumps(k[:-1])])
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName("cs-old-via-lobe")
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In1_Cu); ls.AddLayer(pcbnew.In2_Cu); z.SetLayerSet(ls)
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
o = z.Outline(); o.NewOutline()
for k in range(8):
    a = math.radians(22.5 + 45 * k); o.Append(nm(122.372 + 0.54 * math.cos(a)), nm(108.43 + 0.54 * math.sin(a)))
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("done: %d removed, %d added to group 'wd-mem', rule area cs-old-via-lobe" % (len(d["remove"]), len(d["add"])))
