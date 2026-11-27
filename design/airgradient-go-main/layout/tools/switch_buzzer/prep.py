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
json.dump(d, open(sys.argv[1], "w"))
print("islands:", {n: [e["desc"] for e in v] for n, v in d["islands"].items()})
