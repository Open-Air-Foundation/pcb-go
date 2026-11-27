"""Router input rules for the U18/AE1 corner (2026-11-26), added to an o.json after prep_esp.py:
- AE1's clear area (ae1_keepout.py): nothing within 2.0 mm of its pads on any layer (R-V3-31);
- the GNSS feed's way on F.Cu, not routed yet: no other signal and no via within 1 mm of it (R-V3-31: feed 0.5 mm wide
  from AE1.1 through L4 to the T node at y 67.89, 0.25 mm on to C86 and U18 pin 11); boxes for track centres;
- MODE=mcu: B.Cu closed in the neck north of BT1's screw, so MCU_TX/RX take its F.Cu lanes (the earlier board's way),
  and In2 closed in the corner: the neck's In2 holds the only +3.3V plane link to the top-right corner (R-V3-28);
  MODE=b: F.Cu closed in the neck, for SCL, SDA, PRTRG.
usage: [MODE=mcu|b] python3 corner_rules.py o.json BOARD"""
import json
import os
import subprocess
import sys
from pathlib import Path

o = sys.argv[1]
subprocess.run([sys.executable, str(Path(__file__).with_name("ae1_keepout.py")), o, sys.argv[2]], check=True)
d = json.load(open(o))
R = lambda a, b, c, e: [[a, b], [c, b], [c, e], [a, e]]
feed = [R(153.6, 66.5, 157.6, 69.2), R(151.9, 66.5, 153.6, 69.9)]
for p in feed:
    d["obst"]["trk"]["F"].setdefault("_rule", []).append(p)
    for L in d["obst"]["via"]:
        d["obst"]["via"][L].setdefault("_rule", []).append(p)
neck = R(153.6, 66.5, 157.6, 70.4)
mode = os.environ.get("MODE", "")
if mode == "mcu":
    d["obst"]["trk"]["B"].setdefault("_rule", []).append(neck)
    if "2" in d["obst"]["trk"]:
        d["obst"]["trk"]["2"].setdefault("_rule", []).append(R(139.0, 58.0, 164.0, 83.0))
elif mode == "b":
    d["obst"]["trk"]["F"].setdefault("_rule", []).append(neck)
json.dump(d, open(o, "w"))
print("corner rules: feed way on F.Cu (tracks, vias), mode", mode or "-")
