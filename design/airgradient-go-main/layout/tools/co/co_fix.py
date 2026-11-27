"""CO step, hand fixes after the router (2026-11-26). usage: python3 co_fix.py OUT.json
Run order: co_pre.py, then router batches (route_batch_e.sh L2=1.0) "C2 C1 WE RE CE S VOUT", "ZERO", "VDD_BAK" (0.2),
"AIN1", then this.
- CO_RE: the router's route wrapped round U22 pin 14 and shut CO_CE in. It now drops through a via in pin 13's centre
  (B.Cu: MOSI 0.46 mm, BAT+_RS 0.2 mm) and runs on In2 along x + y = 248.8 under U22 to U11.1. That clears the EP's
  GND via by 0.43 mm and the GND via at (148.637, 99.665) by 0.127 mm.
- CO_CE: from pin 14 below the EP to a via at (146.20, 103.60), then In2 east and on 45 degrees into U11.3. It stays
  0.63 mm from VDD_BAK's In2 diagonal and 0.75 mm from MCU_TX's via.
- VDD_BAK under U23: the router's run at y 108.59 was 0.088 mm from U23 pin 3 (GND). It now follows pin 4's centre
  line (y 108.755) and climbs on 45 degrees to the via at (152.262, 108.04).
- CO_AIN1: its via at (150.212, 109.99) was 0.18 mm from B.Cu SDA's hole clearance line. It moves to (150.27, 109.99).
"""
import json, sys
plan = {"remove": [], "tracks": [], "vias": []}
RT = lambda net, layer, a, b: plan["remove"].append({"t": "T", "net": net, "layer": layer, "a": list(a), "b": list(b)})
RV = lambda net, x, y: plan["remove"].append({"t": "V", "net": net, "at": [x, y]})
T = lambda net, layer, pts, w=0.15: plan["tracks"].append({"net": net, "layer": layer, "w": w, "pts": [list(p) for p in pts]})
V = lambda net, x, y: plan["vias"].append({"net": net, "at": [x, y], "d": 0.3, "drill": 0.15})
for a, b in [((145.200, 102.590), (145.290, 102.500)), ((145.200, 102.590), (144.912, 102.590)), ((144.912, 102.590), (144.862, 102.590)),
             ((144.862, 102.590), (144.662, 102.790)), ((144.662, 102.790), (144.662, 103.140)), ((144.662, 103.140), (144.862, 103.340)),
             ((144.862, 103.340), (145.812, 103.340))]:
    RT("/CO_RE", "F.Cu", a, b)
for a, b in [((145.812, 103.340), (145.812, 102.990)), ((145.812, 102.990), (150.112, 98.690)), ((150.112, 98.690), (150.112, 97.290)),
             ((150.112, 97.290), (150.541, 96.861)), ((150.541, 96.861), (150.601, 96.861))]:
    RT("/CO_RE", "In2.Cu", a, b)
RV("/CO_RE", 145.812, 103.340)
V("/CO_RE", 145.29, 102.5)
T("/CO_RE", "In2.Cu", [(145.29, 102.5), (146.3, 102.5), (150.1, 98.7), (150.1, 97.36), (150.6, 96.86)])
T("/CO_CE", "F.Cu", [(145.29, 103.0), (145.29, 103.2), (145.69, 103.6), (146.2, 103.6)])
V("/CO_CE", 146.2, 103.6)
T("/CO_CE", "In2.Cu", [(146.2, 103.6), (148.94, 103.6), (150.6, 101.94)])
for a, b in [((152.262, 108.040), (151.712, 108.590)), ((151.712, 108.590), (150.412, 108.590)), ((150.412, 108.590), (150.247, 108.755)),
             ((150.247, 108.755), (149.725, 108.755))]:
    RT("VDD_BAK", "F.Cu", a, b)
T("VDD_BAK", "F.Cu", [(152.262, 108.04), (151.547, 108.755), (149.725, 108.755)], 0.2)
RT("/CO_AIN1", "F.Cu", (148.162, 109.990), (150.212, 109.990)); RT("/CO_AIN1", "B.Cu", (150.212, 109.990), (150.712, 109.490))
RT("/CO_AIN1", "B.Cu", (150.712, 109.490), (150.712, 109.190)); RV("/CO_AIN1", 150.212, 109.990)
T("/CO_AIN1", "F.Cu", [(148.162, 109.99), (150.27, 109.99)]); V("/CO_AIN1", 150.27, 109.99)
T("/CO_AIN1", "B.Cu", [(150.27, 109.99), (150.712, 109.548), (150.712, 109.19)])
json.dump(plan, open(sys.argv[1], "w"), indent=1)
