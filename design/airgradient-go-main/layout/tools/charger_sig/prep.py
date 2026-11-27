"""Router input for the switch and buzzer nets: islands of these nets only, every other net's obstacles in _base, In3
closed to tracks (the VDD_SW pour). usage: python3 prep.py o.json NET,NET,..."""
import sys, json
d = json.load(open(sys.argv[1])); keep = sys.argv[2].split(",")
for kind in d["obst"]:
    for L, byn in d["obst"][kind].items():
        for n in list(byn):
            if n not in keep and n not in ("_base", "_rule"):
                byn.setdefault("_base", []).extend(byn.pop(n))
d["islands"] = {n: v for n, v in d["islands"].items() if n in keep}
x0, y0, x1, y1 = d["box"]
d["obst"]["trk"].setdefault("3", {}).setdefault("_rule", []).append([[x0 - 1, y0 - 1], [x1 + 1, y0 - 1], [x1 + 1, y1 + 1], [x0 - 1, y1 + 1]])
# keep-outs for the charger signals: BT1-'s pad area (no plane on any inner layer) closed to tracks and vias on every
# layer, and the In3 VDD_SW neck by U17 (a via there cut 40 mm2 of the pour off) closed to vias
T, V = d["params"]["TRK"], d["params"]["VIAI"]
def rect(x0, y0, x1, y1, g): return [[x0 - g, y0 - g], [x1 + g, y0 - g], [x1 + g, y1 + g], [x0 - g, y1 + g]]
for L in ("F", "3", "B"): d["obst"]["trk"].setdefault(L, {}).setdefault("_rule", []).append(rect(100.76, 80.34, 104.71, 84.30, T))
for L in list(d["obst"]["via"]):
    d["obst"]["via"][L].setdefault("_rule", []).append(rect(100.76, 80.34, 104.71, 84.30, V))
    d["obst"]["via"][L]["_rule"].append([[106.2 - V, 95.7], [107.6, 95.7 - V], [108.3 + V, 96.4], [107.4, 97.3 + V], [106.2 - V, 96.6]])
json.dump(d, open(sys.argv[1], "w"))
print("islands:", {n: [e["desc"] for e in v] for n, v in d["islands"].items()})
