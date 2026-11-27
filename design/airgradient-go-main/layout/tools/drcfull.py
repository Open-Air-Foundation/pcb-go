"""drcfull.py A.json B.json : every DRC item that differs, never cut; the last line is the summary."""
import json, sys
from collections import Counter
def load(p):
    d = json.load(open(p)); c = Counter()
    for v in d["violations"]: c[(v["type"], v["severity"], tuple(sorted(i["description"] for i in v["items"])))] += 1
    return c, len(d["violations"]), len(d["unconnected_items"]), len(d.get("schematic_parity", []))
a, b = load(sys.argv[1]), load(sys.argv[2]); new, gone = b[0] - a[0], a[0] - b[0]
for k, n in new.items(): print("   new: ", n, k[0], k[1], " | ".join(k[2])[:170])
for k, n in gone.items(): print("   gone:", n, k[0], k[1], " | ".join(k[2])[:170])
print("DRC SUMMARY: %d -> %d violations, unconnected %d -> %d, parity %d -> %d; new %d, gone %d" % (a[1], b[1], a[2], b[2], a[3], b[3], sum(new.values()), sum(gone.values())))
