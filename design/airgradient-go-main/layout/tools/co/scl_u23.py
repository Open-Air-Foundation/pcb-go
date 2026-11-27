"""CO step: SCL past U23 moved so that U23's east pads reach C81/R73/C79 (2026-11-26). usage: python3 scl_u23.py OUT.json
SCL ran in at U23 pin 10 and out of it east, down x 155.212 to a via at (155.212, 108.69), then on B.Cu south-east. That
vertical and via stood between U23 pins 7/8 (CO_ZERO, VDD_BAK) and C81/C79. The onward run now leaves SCL's via at
(153.462, 105.44) on B.Cu, parallel to EEPA's diagonal 0.46 mm away (0.26 mm copper), and joins the old B.Cu run at
(159.562, 113.04). U23 pin 10 stays on the bus as a stub from the north (U23 is not fitted; I2C does not mind)."""
import json, sys
plan = {"remove": [], "tracks": [], "vias": []}
for net, layer, a, b in [("/SCL", "F.Cu", (154.025, 107.255), (154.712, 107.255)), ("/SCL", "F.Cu", (154.712, 107.255), (155.212, 107.755)),
                         ("/SCL", "F.Cu", (155.212, 107.755), (155.212, 108.690)), ("/SCL", "B.Cu", (155.212, 108.690), (159.562, 113.040))]:
    plan["remove"].append({"t": "T", "net": net, "layer": layer, "a": list(a), "b": list(b)})
plan["remove"].append({"t": "V", "net": "/SCL", "at": [155.212, 108.690]})
plan["tracks"].append({"net": "/SCL", "layer": "B.Cu", "w": 0.2, "pts": [[153.462, 105.440], [159.562, 111.540], [159.562, 113.040]]})
json.dump(plan, open(sys.argv[1], "w"), indent=1)
print("plan: SCL past U23")
