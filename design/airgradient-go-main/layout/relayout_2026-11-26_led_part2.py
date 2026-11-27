"""Re-layout C, 2026-11-26: LED step, part 2 (Tanapat: "ต่อ LED ให้เสร็จ"; In2 for LED1, LED2 and LED4 as he chose).
usage: <KiCad python> relayout_2026-11-26_led_part2.py BOARD.kicad_pcb (project files beside it; after
relayout_2026-11-26_led_part1.py). The routes are layout/tools/led/led_plan.py, drawn by layout/tools/hand/hand.py.

- U20's top row: pins 1-6 drop to In2 through two via rows at y 62.75/62.60. LED3 is drawn again above the rows and its
  F.Cu hop goes. LED3's anode via (146.20, 61.22) becomes 0.3/0.15.
- LED1/LED2: six In2 lanes run west under U18, south beside the notch, round its SE corner and west along the band south
  of it. The booster's Q5-D via moves into L3.2's centre and its C48-Pad2 via to (138.85, 66.20). FPC1.26's GND via
  moves into the pad's centre.
- LED2 rises on In2 at x 121.05-121.49. LED1 surfaces at x 118.7-119.4 and runs west on B.Cu. VDD_BAK hops onto In2 at
  LED1, between (103.90, 70.55) and (107.00, 70.05).
- LED4: B.Cu north of the MCU vias, then In2 through the neck between BT1's screw hole and AE1.1's 2 mm area.
  - The neck holds 0.64 mm. That is LED4's three lines or the 0.15 mm +3.3V track that was there, not both.
  - That track was the top band's only +3.3V link to the rest of the plane. A 0.2 mm In2 track under the screw hole
    replaces it.
  - LED4's anode via moves to (158.80, 72.80).
- ADDR0: U20 pin 38 to R48.2 on B.Cu. C69's GND via moves into C69.1's centre, and F.Cu VDD_BAK above C69 is redrawn
  straight to make room.
Checks:
- DRC 172 -> 172, the same items (scratch copies); parity 0; unconnected 40 -> 30.
- angles.py 0, bend check 0, pad audit 0 off-centre.
- Twins and doubled pieces as before. 5 new vias in pads, all at the centre (rule 7).
- AE1: 1 item within 2 mm, as before. No plane neck.
- Planes: +3.3V on In2 is 2 fill pieces joined by the new 0.2 mm track (was 1). The pour north of the screw hole now
  carries LED4. Its area drops 75.6 mm2, the bundle's width.
- DC solver: +3.3V U8 to every load 8.2 -> 9.6 mOhm (6.7 -> 7.8 mV); VDD_SW to JP5 +1.1 mOhm; VDD_BAK +12 mOhm.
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
