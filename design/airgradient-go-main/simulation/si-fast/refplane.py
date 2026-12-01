"""Return paths of the fast nets on the 3.1 copper: the plane beside every piece of track, the gaps it crosses, and the
ground vias at every layer change.
  python3 refplane.py BOARD.json OUTDIR
Port of three earlier scripts to the six-layer board:
  check-2026-11-26-c6b06365/ref_plane2.py  (runs off the GND reference; via and hole clearances left out),
  eco-2026-11-10/sim/refplane.py           (the copper on the neighbouring layer under each track),
  eco-2026-11-10/sim/signals_all.py        (every signal net: share over GND, over a power plane, over nothing).
Reference of each layer (stack-up JLC06081H-2116): F.Cu -> In1 (0.1164 mm); B.Cu -> In4 (0.1164 mm); In3 -> In4 (0.13 mm,
the nearer plane) and In2 (0.2104 mm, +3.3V and other power pours). In1 must carry no track (R-V3-11).
A sample within ANTIPAD of a via or hole centre is left out (the plane is cut for the via; the via's return is the
layer-change check)."""
import collections
import json
import math
import os
import sys

import numpy as np

from si_geom import Board

ANTIPAD = 0.6
FAST = ["/SCLK", "/ePaper SCLK", "/NAND SCLK", "/MOSI", "/ePaper MOSI", "/NAND MOSI", "/MISO", "/NAND MISO", "/ePaper CS",
        "/ePaper D{slash}C", "/NAND CS", "/USB_D+", "/USB_D-", "/USB+", "/USB-"]
SLOWER = ["/ePaper BUSY", "/ePaper RES"]
REF = {"F": "1", "B": "4", "3": "4"}
SECOND = {"3": "2"}
POWER = {"GND", "+3.3V", "VDD_SW", "VBUS", "SYS", "PMID", "Pack+", "/BAT+", "/BAT+_RS", "/BAT-", "/CELL-", "/SW", "+5V", "VDD_BAK",
         "Net-(C28-Pad2)", "Net-(U8-EN)", "Net-(F1-Pad1)"}


def main():
    B = Board(sys.argv[1])
    out = sys.argv[2]
    d = B.d
    holes = np.array([v["at"] for v in d["vias"]] + [p["at"] for p in B.pads.values() if p.get("drill")])
    gvias = np.array([v["at"] for v in d["vias"] if v["net"] == "GND"])
    res = {"in1_tracks": [t for t in d["tracks"] if t["layer"] == "1"], "nets": {}, "runs": [], "vias": []}
    txt = []
    stat_all = collections.defaultdict(lambda: collections.Counter())
    for t in d["tracks"]:
        n = t["net"]
        if n in POWER or n.startswith("VDD_") or t["layer"] not in REF:
            continue
        L = math.dist(t["a"], t["b"])
        k = max(2, int(L / 0.05))
        u = (np.arange(k) + 0.5) / k
        xy = np.array(t["a"])[None, :] + u[:, None] * (np.array(t["b"]) - np.array(t["a"]))[None, :]
        near = np.array([np.hypot(holes[:, 0] - x, holes[:, 1] - y).min() < ANTIPAD for x, y in xy])
        ref = B.copper_at(REF[t["layer"]], xy)
        sec = B.copper_at(SECOND[t["layer"]], xy) if t["layer"] in SECOND else np.array([""] * k, dtype=object)
        st = stat_all[n]
        st["mm"] += L
        st["gnd"] += L * float(((ref == "GND") & ~near).mean())
        st["other"] += L * float(((ref != "GND") & (ref != "") & ~near).mean())
        st["none"] += L * float(((ref == "") & ~near).mean())
        st["via"] += L * float(near.mean())
        st["lay_" + t["layer"]] += L
        if t["layer"] in SECOND:
            for nn in set(sec):
                st["in2:" + (nn or "none")] += L * float(((sec == nn) & ~near).mean())
        # runs off the GND reference
        off = (ref != "GND") & ~near
        j0 = None
        for j in range(k + 1):
            if j < k and off[j]:
                if j0 is None:
                    j0 = j
            elif j0 is not None:
                a, b = xy[j0], xy[j - 1]
                ln = L * (j - j0) / k
                kinds = collections.Counter(ref[j0:j])
                res["runs"].append(dict(net=n, layer=t["layer"], L=ln, a=a.round(3).tolist(), b=b.round(3).tolist(),
                                        ref_layer=REF[t["layer"]], over=dict(kinds)))
                j0 = None
    for n, st in stat_all.items():
        res["nets"][n] = dict(st)
    # layer changes of the fast nets: distance to the nearest GND via, count within 1 mm and 5.08 mm
    for v in d["vias"]:
        if v["net"] not in FAST + SLOWER:
            continue
        dist = np.hypot(gvias[:, 0] - v["at"][0], gvias[:, 1] - v["at"][1])
        lays = sorted({t["layer"] for t in d["tracks"] if t["net"] == v["net"] and (math.dist(t["a"], v["at"]) < 0.05 or math.dist(t["b"], v["at"]) < 0.05)})
        res["vias"].append(dict(net=v["net"], at=v["at"], layers=lays, nearest_gnd=float(dist.min()), n1=int((dist <= 1.0).sum()),
                                n508=int((dist <= 5.08).sum())))
    # In3 pieces return partly on In2 (+3.3V, 0.2104 mm away; In4 GND is 0.13 mm away): at a via between In3 and F or B
    # that share must cross to a GND plane through a capacitor. Nearest fitted +3.3V-to-GND capacitor to each such via
    # (port of the decoupling-cap distance in spi-sim-2026-11-06/return_path.py).
    caps = []
    for f in d["fps"]:
        if f["ref"].startswith("C") and not f["dnp"]:
            nets = {p["net"] for p in f["pads"]}
            if nets == {"+3.3V", "GND"}:
                caps.append((f["ref"], f["val"], f["at"]))
    for v in res["vias"]:
        if "3" in v["layers"]:
            dc = sorted((math.dist(c[2], v["at"]), c[0], c[1]) for c in caps)[0]
            v["nearest_cap"] = dict(ref=dc[1], val=dc[2], dist=dc[0])
    json.dump(res, open(os.path.join(out, "refplane.json"), "w"), indent=1)
    # ---- report ----
    txt.append(f"In1 tracks: {len(res['in1_tracks'])} (R-V3-11: none)")
    txt.append("\nFast nets: length by the plane on the reference layer (F->In1, B->In4, In3->In4), mm; 'via' = inside an antipad")
    txt.append(f"{'net':20s} {'mm':>6s} {'GND':>6s} {'other':>6s} {'none':>6s} {'via':>5s}  layers; In3 pieces: In2 above")
    for n in FAST + SLOWER:
        st = res["nets"].get(n)
        if not st:
            continue
        lays = ", ".join(f"{k[4:]} {v:.1f}" for k, v in st.items() if k.startswith("lay_"))
        in2 = ", ".join(f"{k[4:]} {v:.1f}" for k, v in st.items() if k.startswith("in2:") and v > 0.05)
        txt.append(f"{n:20s} {st['mm']:6.1f} {st['gnd']:6.1f} {st['other']:6.1f} {st['none']:6.1f} {st['via']:5.1f}  {lays}" + (f"; In2: {in2}" if in2 else ""))
    txt.append("\nRuns off the GND reference >= 0.1 mm, fast and display nets (via and hole clearances left out):")
    worst = {}
    for r in sorted(res["runs"], key=lambda r: -r["L"]):
        if r["net"] in FAST + SLOWER and r["L"] >= 0.1:
            txt.append(f"  {r['net']:20s} {r['layer']}  {r['L']:5.2f} mm  ({r['a'][0]:.2f},{r['a'][1]:.2f})-({r['b'][0]:.2f},{r['b'][1]:.2f})  over {r['over']}")
        if r["net"] in FAST:
            worst[r["net"]] = max(worst.get(r["net"], 0), r["L"])
    txt.append("\nLongest run off GND per fast net, mm: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(worst.items(), key=lambda kv: -kv[1])))
    txt.append("\nLayer changes (vias) of the fast and display nets: nearest GND via, GND vias within 1 mm / 5.08 mm")
    for v in sorted(res["vias"], key=lambda v: -v["nearest_gnd"]):
        txt.append(f"  {v['net']:20s} ({v['at'][0]:.2f},{v['at'][1]:.2f}) {'/'.join(v['layers']):6s} nearest GND via {v['nearest_gnd']:.2f} mm, "
                   f"{v['n1']} within 1 mm, {v['n508']} within 5.08 mm")
    txt.append("\nVias between In3 and an outer layer: nearest fitted +3.3V-GND capacitor (the In2 share of the return crosses there)")
    for v in res["vias"]:
        if "nearest_cap" in v:
            c = v["nearest_cap"]
            txt.append(f"  {v['net']:20s} ({v['at'][0]:.2f},{v['at'][1]:.2f}) {'/'.join(v['layers']):6s} {c['ref']} {c['val']} at {c['dist']:.1f} mm")
    fastv = [v for v in res["vias"] if v["net"] in FAST]
    res["summary"] = dict(
        in1_tracks=len(res["in1_tracks"]),
        fast_off_gnd_max=max(worst.values()) if worst else 0.0,
        fast_off_gnd_total=sum(r["L"] for r in res["runs"] if r["net"] in FAST),
        fast_via_nearest_gnd_max=max(v["nearest_gnd"] for v in fastv),
        usb_via_nearest_gnd_max=max(v["nearest_gnd"] for v in fastv if "USB" in v["net"]),
        usb_vias_with_gnd_within_1mm=sum(v["n1"] >= 1 for v in fastv if "USB" in v["net"]),
        usb_vias=sum(1 for v in fastv if "USB" in v["net"]))
    txt.append("\nSummary: " + json.dumps(res["summary"]))
    json.dump(res, open(os.path.join(out, "refplane.json"), "w"), indent=1)
    open(os.path.join(out, "refplane.txt"), "w").write("\n".join(txt) + "\n")
    print("\n".join(txt))
    plot(B, res, out)


def plot(B, res, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = B.d
    fig, axs = plt.subplots(1, 3, figsize=(18, 8.6), dpi=110, constrained_layout=True)
    col = {"GND": "#2e9e5b", "other": "#e08e0b", "none": "#d62839"}
    for ax, lay, title in zip(axs, ("F", "3", "B"), ("F.Cu fast nets over In1", "In3 fast nets over In4", "B.Cu fast nets over In4")):
        ax.set_facecolor("#f6f6f3")
        for e in d["edges"]:
            a = np.array(e)
            ax.plot(np.r_[a[:, 0], a[0, 0]], np.r_[a[:, 1], a[0, 1]], color="#555", lw=0.7)
        for net, path, holes, bb in B.fills[REF[lay]]:
            if net == "GND":
                v = path.vertices
                ax.fill(v[:, 0], v[:, 1], color="#cfe8d6", lw=0)
                for h in holes:
                    hv = h.vertices
                    ax.fill(hv[:, 0], hv[:, 1], color="#f6f6f3", lw=0)
        for t in d["tracks"]:
            if t["layer"] == lay and t["net"] in FAST + SLOWER:
                ax.plot([t["a"][0], t["b"][0]], [t["a"][1], t["b"][1]], color="#2166ac" if "USB" in t["net"] else "#444", lw=1.6)
        for r in res["runs"]:
            if r["layer"] == lay and r["net"] in FAST + SLOWER and r["L"] >= 0.1:
                ax.plot([r["a"][0], r["b"][0]], [r["a"][1], r["b"][1]], color=col["none"], lw=4, alpha=0.8)
        for v in res["vias"]:
            ax.plot(v["at"][0], v["at"][1], "o", ms=3.5, mfc="none", mec="#d62839" if v["nearest_gnd"] > 1.0 else "#444", mew=0.8)
        ax.set_xlim(99, 165); ax.set_ylim(149, 57); ax.set_aspect("equal"); ax.tick_params(labelsize=7); ax.set_title(title, fontsize=10)
    fig.suptitle("GO main 3.1: GND fill on the reference layer (green), fast and display nets (black, USB blue), runs off GND (red), "
                 "their vias (circles; red = no GND via within 1 mm)", fontsize=10)
    fig.savefig(os.path.join(out, "refplane_map.png"))


if __name__ == "__main__":
    main()
