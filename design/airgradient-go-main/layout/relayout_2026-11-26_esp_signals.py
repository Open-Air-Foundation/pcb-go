"""Re-layout C, 2026-11-26: the ESP32's last signals (Tanapat: "ลาก signal ของ esp32 ให้เสร็จ"; asked how, since F.Cu and B.Cu
alone left three gaps and 60 mm UART runs with 8 vias, he chose "ใช้ In2 ช่วงสั้น ๆ").
usage: <KiCad python> relayout_2026-11-26_esp_signals.py BOARD.kicad_pcb    (project files beside it)

Start: Tanapat's save 8a81b2b1 (after relayout_2026-11-26_pad_entries.py: two GND vias by U9/U23 moved, SDA by U23 drawn
again, every group dissolved, most copper unlocked; kept). New copper: no group, unlocked, like the rest.
Nets: XTAL_32K_P/N (U4 pads 16/17, Y1, C87, C88), BUZZ (laid again), EXP_INT (U4.10, R61, U17.11), EXP_RST (U4.35, R60,
U17.1), U0TXD/U0RXD (U4.39/40 to R74/R75), MCU_TX/MCU_RX (R74/R75 to U18). How (scratch step65, tools/esp_sig/README.md):
1. Crystal by hand (hand_xtal.py), F.Cu, no via (RF-21): N 3.28 mm and P 3.37 mm module pad to crystal pad, legs to C88
   and C87 as on the routed board (R-V3-38); P drawn round U4.63's GND via, N's 45-degree piece 0.5 mm off U4.18 (RT-08).
   Blocked best path: BUZZ ran down x 122.912 on F.Cu between U4's crystal pads and Y1; its run from U4.20 to its via at
   (123.10, 127.76) went and the router laid it again west of the crystal (F.Cu, one via, B.Cu): 17.5 mm, 3 vias (2 before).
2. Router on F.Cu and B.Cu (In3 closed, the crystal guarded: nothing within 0.5 mm of its lines, nothing under Y1's
   courtyard; prep_esp.py): BUZZ, the short EXP links R60-U17.1 and U17.11-R61.
3. Router with In2 as a third layer at 1.5 x the cost (obst_e.py, route_e.py, apply_e.py), no In2 track in the +3.3V
   plane's two strips beside the battery cut-out (a first try split the plane at x 159.3): MCU_TX, MCU_RX first (the way
   north is scarce), then EXP_RST, EXP_INT, U0TXD, U0RXD. In2 in all 28 mm.
4. Pad exits, angles, pad centres, then esp_tidy.py (four stubs and a sliver in pads, EXP_RST's 90-degree turn at U17.1).
Lengths (vias): XTAL_32K_P 4.8 (0), XTAL_32K_N 5.0 (0), EXP_INT 29.9 (6), EXP_RST 18.8 (5), U0TXD 37.9 (3), U0RXD 36.6 (4),
MCU_TX 64.4 (5), MCU_RX 70.7 (5) mm; In2: EXP_INT 4.4, EXP_RST 2.2, U0TXD 7.6, U0RXD 6.9, MCU_TX 1.2, MCU_RX 5.8 mm.
Checks: DRC 172 -> 172 (all severities), the same items; parity 0; unconnected 67 -> 55 (the twelve joins of these nets);
angles.py all 0, bend check 0, pad audit 0 off-centre; no free end, loose via, loop, twin or doubled piece; no via within
0.05 mm of a pad. Crystal: no via, nearest non-ground copper 0.5 mm (U4.18, not connected), nothing new under Y1 (ACC_INT
on B.Cu and VBUS on In2 were there before). Zones the same pieces: +3.3V In2 2451 -> 2424 mm2 (one piece), In1/In4 GND
-13 mm2, In3 VDD_SW -13 mm2; no plane neck. DC solver: +3.3V to every load 6.5 -> 6.6 mV, CELL- 12.7 -> 12.9 mV. Return
path: MCU_TX/MCU_RX run 6.1/6.7 mm on B.Cu by U18 and MCU_RX 3.9 mm on F.Cu beside the BAT+ clip without a plane under.
10 pieces out (BUZZ), 163 in (134 tracks, 29 vias).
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
