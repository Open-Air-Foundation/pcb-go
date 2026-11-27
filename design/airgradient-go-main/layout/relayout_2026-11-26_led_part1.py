"""Re-layout C, 2026-11-26: LED step, part 1 (Tanapat: "ต่อไปต่อ LED"; shown what blocks LED1, LED2 and LED4, he chose
"ติดตั้งส่วนที่เสร็จ แล้วค่อยคิด LED1/2/4"). usage: <KiCad python> relayout_2026-11-26_led_part1.py BOARD.kicad_pcb
(project files beside it; after relayout_2026-11-26_load_switch.py). The run: Reports/GO-v3-new-layout-2026-11-21/
led-2026-11-26/pipeline_part1.sh; tools in layout/tools/led.

- MCU_TX off the B.Cu north of U20 (layout/tools/led/mcu_top.py). The U17 step put it at y 62.69, over U20's top pad row,
  which carries the twelve LED outputs. Now F.Cu round U18's top beside MCU_RX: RX y 60.39, TX y 60.64, to the vias at the
  head of their B.Cu lanes. MCU_RX starts from pin 2's exact centre.
- LED3: B.Cu, 0.12 mm wide, order B, G, R; LED_3_R with an F.Cu hop. No via under U20 (tools/led/no_via_under.py): the
  router once put one between U20's top pads and its thermal pad.
- U20: IREF to R49, VCAP to C68, ADDR0 between R47 and R48 (0.15 mm, B.Cu).
Not done:
- ADDR0 to U20 pin 38: walled in by C69's GND via (145.25, 67.72) and its track.
- LED1/LED2: the only way across the top band runs south of the board's notch at x 122-137. Only In2 is free there.
  Tanapat chose In2, but the way down to it east of the notch is closed by the e-paper booster's vias. A router left
  free on In2 cut the +3.3V plane into 6 pieces.
- LED4: the MCU lanes and MOSI wall its pads in on B.Cu.
Checks: DRC 172 -> 172 the same items (scratch copies), parity 0, unconnected 46 -> 40; angles.py 0, bend check 0, pad
audit 0 off-centre (603 at the centre); twins, doubled pieces, free ends and vias in pads as before; planes the same pieces
(+3.3V -1.1 mm2); no plane neck; AE1 1 item within 2 mm as before; DC solver: VDD_SW to JP5 +0.1 mOhm.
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
