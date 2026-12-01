"""Backup minus main at U18 on board 25e1d57f: +3.3V solved with every load at its peak (pp_run LOADS_33 plus U25),
a 0 A probe at U18 pad 6 (V_BCKP, now on +3.3V). V_BCKP - VDD = drop(U25.4) - drop(U18.6) + I_gps * R_gps_path."""
import json, sys
from pathlib import Path
import pp_run as P
from pp_copper import NetCopper
board = json.loads(Path(sys.argv[1]).read_text())
def one(ref, n): return [(ref, n)]
for label, loads in (("all loads at peak", P.LOADS_33), ("U4 TX alone", {("U4", "3"): P.LOADS_33[("U4", "3")]})):
    inject = [("U8", one("U8", "6"), -(sum(v[0] for v in loads.values()) + P.I_SW))]
    inject += [(f"{r}.{n}", one(r, n), a) for (r, n), (a, _) in loads.items()]
    inject += [("U25.4", one("U25", "4"), P.I_SW), ("U18.6", one("U18", "6"), 0.0)]
    r = NetCopper(board, "+3.3V", 0.05).solve(inject)
    d = r["drop"]
    for R_path, tag in ((0.1936, "R_gps_path max (U25 85 mOhm max)"), (0.044 + 0.0614 + 0.001 + 0.0462, "U25 44 mOhm typ")):
        gap = d["U25.4"] - d["U18.6"] + 0.021 * R_path
        print(f"{label:18s} drop U25.4 {d['U25.4']*1e3:6.2f} mV  U18.6 {d['U18.6']*1e3:6.2f} mV  U4.3 {d.get('U4.3',0)*1e3:6.2f} mV | {tag}: V_BCKP - VDD = {gap*1e3:+.2f} mV")
