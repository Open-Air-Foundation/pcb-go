"""Routed SDA, SCL and INT of the touch pad board (PCB/touch-pad), which hangs on main-board CN2 through cable 2.
usage: KPY touch_geom.py PCB/touch-pad/touch_pad.kicad_pcb touch_geom.json      (KiCad's Python, pcbnew)"""
import json, sys
from collections import defaultdict
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
out = defaultdict(lambda: {"len_mm": defaultdict(float), "vias": 0})
for t in b.GetTracks():
    n = t.GetNetname()
    if n not in ("/SDA", "/SCL", "/INT"):
        continue
    if t.GetClass() == "PCB_VIA":
        out[n]["vias"] += 1
    else:
        out[n]["len_mm"]["%s|%.3f" % (b.GetLayerName(t.GetLayer()), t.GetWidth() / 1e6)] += t.GetLength() / 1e6
res = {n: {"len_mm": {k: round(v, 2) for k, v in r["len_mm"].items()}, "total_mm": round(sum(r["len_mm"].values()), 2),
           "vias": r["vias"]} for n, r in out.items()}
res["board"] = {"thickness_mm": b.GetDesignSettings().GetBoardThickness() / 1e6, "copper_layers": b.GetCopperLayerCount()}
json.dump(res, open(sys.argv[2], "w"), indent=1)
print(json.dumps(res, indent=1))
