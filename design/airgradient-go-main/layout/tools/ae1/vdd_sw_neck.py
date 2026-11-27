"""VDD_SW's In3 link through the neck between BT1's screw hole and AE1 moved clear of AE1's 2.0 mm (2026-11-26; Tanapat
marked it on a screenshot: "เช็คอันนี้หน่อย"). usage: python3 vdd_sw_neck.py OUT.json
The 0.3 mm track joins the top band's VDD_SW pour on In3 (123 mm2) to the main pour. Its diagonal x - y = 86.922 came
1.964 mm from AE1's pads (R-V3-31 asks 2.0 on every layer). It moves 0.1 mm towards ePaper BUSY (x - y = 86.781): 2.06 mm
from AE1, 0.17 mm from BUSY, 0.57 mm from BT1's hole. It then runs along y 71.0 into the east strip's pour (2.08 mm from
AE1) instead of ending at its edge."""
import json, sys
plan = {"remove": [{"t": "T", "net": "VDD_SW", "layer": "In3.Cu", "a": [154.212, 68.690], "b": [155.612, 68.690]},
                   {"t": "T", "net": "VDD_SW", "layer": "In3.Cu", "a": [155.612, 68.690], "b": [157.862, 70.940]}],
        "tracks": [{"net": "VDD_SW", "layer": "In3.Cu", "w": 0.3, "pts": [[154.212, 68.690], [155.471, 68.690], [157.781, 71.000], [158.600, 71.000]]}],
        "vias": []}
json.dump(plan, open(sys.argv[1], "w"), indent=1)
