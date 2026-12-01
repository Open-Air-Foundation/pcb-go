"""Copy the numbers measured (lengths in metres) on the copper into si-fast.json 'values' (the M_ names), so the calc rows read the board.
  python3 fill_values.py si-fast.json paths.json refplane.json usb.json drc_probe.json
Sources: paths.json (extract.py), refplane.json (refplane.py), usb.json (usb.py), drc_probe.json (drc_probe.sh: KiCad's
own skew and uncoupled-length figures for the USB pair, read by tightening the project's usb_pair rule in a copy)."""
import json
import re
import sys

A = json.load(open(sys.argv[1]))
P = json.load(open(sys.argv[2]))
RP = json.load(open(sys.argv[3]))["summary"]
U = json.load(open(sys.argv[4]))
DRC = json.load(open(sys.argv[5]))


def branch(name, load):
    for st in P[name]:
        for b in st["branches"]:
            if tuple(b["load"]) == load:
                return b
    raise KeyError(load)


def td_c(b):
    trk = [p for p in b["pieces"] if p["kind"] == "trk"]
    return sum(p["L"] * p["tpd"] for p in trk) * 1e-12, sum(p["L"] * p["cpm"] for p in trk) * 1e-12, sum(p["kind"] == "via" for p in b["pieces"])


v = A["values"]
num = lambda s: float(re.match(r"[0-9.eE+-]+", str(s)).group(0)) * {"p": 1e-12, "n": 1e-9}.get(re.sub(r"[0-9.eE+-]", "", str(s))[:1], 1.0)
td_nand, _, _ = td_c(branch("SCLK", ("U26", "5")))
_, c1, n1 = td_c(branch("MISO", ("R67", "2")))
_, c2, n2 = td_c(branch("MISO", ("U4", "32")))
m = {
    "M_TD_NAND_SCLK": td_nand,
    "M_C_DO": c1 + c2 + (n1 + n2) * num(v["C_VIA"]) + 2 * num(v["C_PAD"]) + num(v["CIN_U4"]),
    "M_IN1_TRACKS": RP["in1_tracks"],
    "M_FAST_OFF_GND": RP["fast_off_gnd_max"] * 1e-3,
    "M_FAST_VIA_GND": RP["fast_via_nearest_gnd_max"] * 1e-3,
    "M_USB_VIA_GND": RP["usb_via_nearest_gnd_max"] * 1e-3,
    "M_USB_ZDIFF_MIN": U["zdiff_min"],
    "M_USB_ZDIFF_MAX": U["zdiff_max"],
    "M_USB_SKEW_PATH": U["skew_mm"] * 1e-3,
    "M_USB_C_LINE": max(U["c_dp"], U["c_dm"]) * 1e-12,
}
for viol in DRC["violations"]:
    d = viol["description"]
    if viol["type"] == "diff_pair_uncoupled_length_too_long" and "USB_D" in json.dumps(viol["items"]):
        m["M_USB_UNCOUPLED_KICAD"] = float(re.search(r"actual ([0-9.]+) mm", d).group(1)) * 1e-3
    if viol["type"] == "skew_out_of_range" and "USB_D" in d:
        m["M_USB_SKEW_KICAD"] = abs(float(re.search(r"actual (-?[0-9.]+) mm", d).group(1))) * 1e-3
for k, val in m.items():
    v[k] = float(f"{val:.6g}")
json.dump(A, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(json.dumps(m, indent=1))
