"""Copy the geometry numbers of the 2026-12-01 re-run (rerun1201_si.json) into the M_ values of si-fast.json.
  python3 rerun1201_fill.py si-fast.json rerun1201_si.json"""
import json
import sys

a, r = sys.argv[1], json.load(open(sys.argv[2]))
d = json.load(open(a))
v = d["values"]
v["M_S12_OFF_GND"] = round(r["s12en"]["off_gnd_max"] * 1e-3, 7)
v["M_S12_VIA_GND"] = round(r["s12en"]["via_gnd_max"] * 1e-3, 7)
v["M_U18_OFF_GND"] = round(r["u18"]["off_gnd_max"] * 1e-3, 7)
v["M_U18_VIA_GND"] = round(r["u18"]["via_gnd_max"] * 1e-3, 7)
v["M_AE1_DIST"] = round(r["u18"]["ae1"]["min_to_ae1_box_mm"] * 1e-3, 7)
v["M_U27_GND_VIA"] = round(max(p["edge_to_via_edge"] for p in r["u18"]["u27_loop"]["pads"]) * 1e-3, 7)
json.dump(d, open(a, "w"), indent=1)
print({k: v[k] for k in v if k.startswith(("M_S12", "M_U18", "M_AE1", "M_U27"))})
