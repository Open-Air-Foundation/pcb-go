"""Re-layout C, 2026-11-26: U17's INT and EN_SW, and MCU_TX/MCU_RX out of AE1's clear area (Tanapat: "ลากของ U17"; then
"หาที่ใหม่ให้ U17", "In3 แถบตะวันออก"; shown that no place nearby fits U17, "คง U17 แก้รอบตัว"; shown that INT cannot take the
east strip and that the ESP32 step had put MCU_RX 0.25 mm from AE1's feed pad, "จัดคอคอดใหม่ตอนนี้", "ใช้ In3 แถบตะวันตก",
"ใช้ In3 + via มือที่ U25"; shown the neck's capacity, "ห้ามย้าย U4 ทำต่อแบบที่แนะนำ").
usage: <KiCad python> relayout_2026-11-26_u17.py BOARD.kicad_pcb    (project files beside it; after relayout_2026-11-26_en_pm1.py)

How (Reports/GO-v3-new-layout-2026-11-21/u17-place-2026-11-26/pipeline.sh, tools in layout/tools/u17_sig):
1. MCU_TX/MCU_RX. R-V3-31 keeps everything but the feed and L4 2.0 mm from AE1's pads on every layer; the rule area
   gnss-antenna keeps out pours only, so neither DRC nor the router saw it, and the ESP32 step ran both lines on a B.Cu
   diagonal through it (7 items within 2 mm, MCU_RX 0.25 mm; now 1: the VDD_SW In3 track at 1.96 mm that was there before).
   The only way from U18's corner to the east strip is the neck between BT1's screw hole and that clear area: 0.769 mm of
   copper per layer. SCL/SDA keep its F.Cu lanes and MOSI its B.Cu lane; MCU_TX/RX go by hand (mcu_east.py) on B.Cu north
   of MOSI, 0.12 mm wide with 0.11 mm gaps, east between AE1's clear area and LED4, down x 160.30/160.55, vias, and F.Cu into
   their old lanes down the strip; the router joins U18 pins 2/3 (MCU_RX on F.Cu round U18's top, MCU_TX on B.Cu north of
   U20), In2 closed in the corner (the neck's In2 holds the +3.3V plane's only link to the top-right corner, R-V3-28).
   MCU_TX 64.4 -> 68.3 mm, MCU_RX 70.7 -> 76.1 mm, 5 vias each as before.
2. INT: U17 pin 7 to CN2.4 down the west strip on In3 (the east strip cannot reach CN2: the top band is full), 40.6 mm,
   2 vias, In3 26.7 mm. By U17 the router fits two of INT, CHG_INT and U5-TS, never three; u17_west.py lays INT's last part,
   CHG_INT and U5-TS by hand (pieces between the vias 0.15 mm for the 0.2 mm hole clearance). CHG_INT 80.5 -> 80.7 mm,
   U5-TS 78.5 mm, vias as before.
3. EN_SW: a via in U17 pin 9's centre (rule 7 accepts it; filled and capped), In3 to R33 (10.0 mm, In3 opened only between
   U17 and R33), F.Cu/B.Cu on to U25 pin 5, whose escape is drawn by hand to a via at (148.16, 113.10); 60.8 mm, 11 vias.
   With In3 open for the second part too, EN_SW cut the VDD_SW pour and JP7's via lost its link (unconnected item).
4. Pad exits, angles, pad centres, tidy; U18 pins 2/3: the old stubs out, MCU_TX into pin 3's centre (u18_pins.py).
Not done: PRTRG (U18.18 to U17.2). In3 at the corner is closed to it by ePaper BUSY's In3 run (along y 69.2, then down the
strip) and AE1's clear area; the neck's F.Cu and B.Cu lanes are full; the west strip's In3 holds INT and the top band is full
between x 118 and 140.
Checks: DRC 172 -> 172, the same items (the USB pair's uncoupled-length item names other pieces); parity 0; unconnected
53 -> 50 (INT, EN_SW twice); angles.py all 0, bend check 0, pad audit 0 off-centre; no isolated in-pad piece, twin or doubled
piece; free ends as before plus EN_SW's In3 end on its via in U17 pin 9; vias in pads as before plus that one, at the pad's
centre. AE1: 1 item within 2 mm (was 7). Zones the same pieces: +3.3V In2 2423.5 -> 2419.1 mm2, In1/In4 GND -7 mm2, In3
VDD_SW 2229 -> 2178 mm2 (3 pieces, as before); no plane neck. DC solver: +3.3V to every load 6.6 -> 6.7 mV, VDD_SW 25.7 ->
26.3 mOhm, CELL- 12.9 -> 13.2 mV, GND returns +0.2/+0.3 mV. Return path: MCU_TX/RX's 6.1/6.7 mm on B.Cu without a plane
under (under AE1) are gone; INT runs 4.0 mm on In3 at x 104.5, y 80.5-84.3 without a plane beside it.
25 pieces out (MCU_TX/RX 14, CHG_INT 6, U5-TS 5), 109 in (91 tracks, 18 vias); no group, unlocked.
"""
import json
import sys
from pathlib import Path

import pcbnew

path = sys.argv[1]
d = json.loads(Path(__file__).with_suffix(".json").read_text())
b = pcbnew.LoadBoard(path)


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
print("done: %d removed, %d added" % (len(d["remove"]), len(d["add"])))
