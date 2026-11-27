"""VDD_SW's In3 link through the neck between BT1's screw hole and AE1, drawn again for the planes' setback
(2026-11-27; plane_setback.py). usage: python3 vdd_sw_link.py OUT.json      (a plan for layout/tools/hand/hand.py)

The 0.3 mm track joins the top band's VDD_SW pour on In3 (JP5, the GNSS module's supply) to the main pour. Until now
its ends stood in the pour within 0.22 mm of the gnss-antenna outline, and a 0.36 mm strip of pour ran beside it. With
the pour 1.0 mm back from the outline both ends would hang free, so the track is drawn to where the pour now is:
- west: from the neck along y 69.10 (0.14 mm outside the outline's south edge, which is y 68.81; the old run on y 68.69
  lay 0.12 mm inside it for 1.25 mm), a 0.42 mm cut round the outline's corner (0.06 mm outside it; longer than the
  track is wide, so tools/angles does not read it as a square corner), up x 154.08 (0.16 mm outside the west edge,
  0.16 mm from the ground via at (153.55, 68.45)), then between that via and the one at (153.55, 66.92), 0.39 mm from
  each, to (152.99, 67.69): 0.40 mm inside the pour;
- the neck's diagonal x - y = 86.781 is the one of vdd_sw_neck.py (2.065 mm from AE1's pads, R-V3-31 asks 2.0;
  0.17 mm from ePaper BUSY, 0.57 mm from BT1's hole); it now runs on past (157.781, 71.000);
- east: down x 158.2 to (158.2, 72.25): 0.36 mm inside the east strip's pour.
No part of the track lies inside the gnss-antenna outline any more (copper 0.05 mm outside it at the nearest), so GND
(In1) and GND2 (In4) cover all of it, its centre line 0.20 mm or more inside their edge. Between the two vias it passes
under the GNSS feed on F.Cu, as the pour did; In1's ground is solid there (CA-G01 manual V01 p. 7, 5.4.4).
"""
import json
import sys

plan = {"remove": [{"t": "T", "net": "VDD_SW", "layer": "In3.Cu", "a": [154.212, 68.690], "b": [155.471, 68.690]},
                   {"t": "T", "net": "VDD_SW", "layer": "In3.Cu", "a": [155.471, 68.690], "b": [157.781, 71.000]},
                   {"t": "T", "net": "VDD_SW", "layer": "In3.Cu", "a": [157.781, 71.000], "b": [158.600, 71.000]}],
        "tracks": [{"net": "VDD_SW", "layer": "In3.Cu", "w": 0.3,
                    "pts": [[152.990, 67.690], [153.670, 67.690], [154.080, 68.100], [154.080, 68.800], [154.380, 69.100],
                            [155.881, 69.100], [158.200, 71.419], [158.200, 72.250]]}],
        "vias": []}
json.dump(plan, open(sys.argv[1], "w"), indent=1)
