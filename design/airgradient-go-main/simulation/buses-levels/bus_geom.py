"""Routed copper of the slow buses and the logic lines of GO main 3.1: length per layer and width, vias, pads, and the
capacitance of each piece from xsec.json; for SDA and SCL also an RC ladder of the routed tree for ngspice.

Inputs: a geometry dump of the board (board.json, format of power-path-2026-11-24/dump.py) and xsec.json (xsec_fd.py).
Outputs (beside this file): bus_geom.json, ladder_<net>_<lo|hi>.inc (SDA and SCL), and a printed summary.

The ladder: every track piece is a resistor (copper 1.72e-8 ohm m at 20 C; outer 35 um, inner 15.2 um) with half its
capacitance at each end; every via is a 1 mOhm link between layers with its capacitance at its node; every pad is a node
named p_<ref>_<pad> where a track end lies inside the pad. Track ends that meet a piece in its middle are joined to it.

usage: python3 bus_geom.py BOARD_JSON [XSEC_JSON]
"""
import json, math, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RHO = 1.72e-8
T_CU = {"F": 35e-6, "B": 35e-6, "1": 15.2e-6, "2": 15.2e-6, "3": 15.2e-6, "4": 15.2e-6}
LAYER_CASE = {"F": "outer", "B": "outer", "3": "In3", "2": "In2", "1": "In2", "4": "In3"}
# Coupling to the neighbouring signal tracks (SDA and SCL run side by side over much of their length), not in the
# isolated-line solve: none at the low end, +10 % at the high end (assumed; a 0.2 mm line 0.2 mm from its neighbour
# over a plane 0.116 mm away adds about that much).
K_COUPLE = {"lo": 1.0, "hi": 1.10}
# Via capacitance: 1.41 er T D1 / (D2 - D1) pF (inches), T 0.8 mm, er 4.16, antipad D2 = pad + 2 x 0.25 mm (the planes'
# clearance in board.json); the high end doubles it for the inner-layer pads the formula leaves out (assumed).
VIA_K = {"lo": 1.0, "hi": 2.0}
PAD_C = {"lo": 0.05e-12, "hi": 0.15e-12}     # pad metal over the plane below (0402 pad: eps A / h = 0.08 pF), assumed

NETS = ["/SDA", "/SCL", "/Sensors/PM_SDA", "/Sensors/PM_SCL", "/EXP_INT", "/CHG_INT", "/EXP_RST", "/EN_SW", "/EN_PM1",
        "/INT", "/ACC_INT", "/ePaper RES", "/U0TXD", "/U0RXD", "/MCU_TX", "/MCU_RX", "/EEPA", "/WD_RST", "/EN",
        "/QON_3V3", "/QON",
        # added 2026-12-01 (board 842d8600): the GNSS-only load switch, D9/U27 in the UART, S12_EN to U17 P7;
        # Net-(Q5-D) and /ePaper MOSI only as aggressors for the coupling checks (xtalk_fd.py)
        "/S12_EN", "/GNSS/GNSS_TXD", "Net-(D9-A)", "Net-(Q5-D)", "/ePaper MOSI"]
LADDER_NETS = {"/SDA": "sda", "/SCL": "scl"}


def via_c(size, tag):
    d1 = size / 25.4
    d2 = (size + 0.5) / 25.4
    return 1.41 * 4.16 * (0.8 / 25.4) * d1 / (d2 - d1) * 1e-12 * VIA_K[tag]


def c_per_mm(xs, layer, w, tag):
    key = "%s|%.3f" % (LAYER_CASE[layer], w)
    if key not in xs["rows"]:                                        # nearest width the solve has
        ws = sorted(float(k.split("|")[1]) for k in xs["rows"] if k.startswith(LAYER_CASE[layer] + "|"))
        key = "%s|%.3f" % (LAYER_CASE[layer], min(ws, key=lambda x: abs(x - w)))
    return xs["rows"][key][tag]["C_pF_mm"] * 1e-12 * K_COUPLE[tag]


def in_poly(pt, poly):
    x, y = pt
    inside = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def project(p, a, b):
    """Distance from p to segment ab and the parameter t of the nearest point."""
    ax, ay = a; bx, by = b; px, py = p
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    qx, qy = ax + t * (bx - ax), ay + t * (by - ay)
    return math.hypot(px - qx, py - qy), t, (qx, qy)


def net_pieces(d, net):
    tracks = [t for t in d["tracks"] if t["net"] == net]
    vias = [v for v in d["vias"] if v["net"] == net]
    pads = []
    for f in d["fps"]:
        for p in f["pads"]:
            if p["net"] == net:
                pads.append((f["ref"], p["n"], f["dnp"], p))
    return tracks, vias, pads


def key(layer, pt):
    return (layer, round(pt[0], 3), round(pt[1], 3))


def build_ladder(d, xs, net, tag):
    """Copper touches copper as in KiCad: a track end inside another track's width, inside a via's pad, or inside a pad."""
    tracks, vias, pads = net_pieces(d, net)
    names = {}
    def node(k):
        if k not in names:
            names[k] = "n%d" % len(names)
        return names[k]
    links = []                                   # (node key a, node key b): copper overlap, joined by 1 mOhm
    cuts = {i: {0.0: tuple(t["a"]), 1.0: tuple(t["b"])} for i, t in enumerate(tracks)}
    ends = [(i, e, tuple(t[e]), t["layer"]) for i, t in enumerate(tracks) for e in ("a", "b")]
    for i, e, p, lay in ends:                    # end of one track on the copper of another
        for j, t in enumerate(tracks):
            if j == i or t["layer"] != lay:
                continue
            dist, tt, q = project(p, t["a"], t["b"])
            if dist <= t["w"] / 2 + 1e-4:
                q = cuts[j].setdefault(round(tt, 6), q)
                links.append((key(lay, p), key(lay, q)))
    for v in vias:                               # via pad on a track (end or middle)
        vk = ("via", round(v["at"][0], 3), round(v["at"][1], 3))
        for j, t in enumerate(tracks):
            dist, tt, q = project(v["at"], t["a"], t["b"])
            if dist <= t["w"] / 2 + v["size"] / 2 - 1e-4:
                q = cuts[j].setdefault(round(tt, 6), q)
                links.append((vk, key(t["layer"], q)))
        node(vk)
    cap = defaultdict(float)
    elems = []
    for j, t in enumerate(tracks):
        pts = [cuts[j][k] for k in sorted(cuts[j])]
        for p, q in zip(pts, pts[1:]):
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            r = RHO * (L * 1e-3) / (t["w"] * 1e-3 * T_CU[t["layer"]])
            c = c_per_mm(xs, t["layer"], t["w"], tag) * L
            n1, n2 = node(key(t["layer"], p)), node(key(t["layer"], q))
            elems.append(("R", n1, n2, max(r, 1e-6)))
            cap[n1] += c / 2; cap[n2] += c / 2
    for v in vias:
        cap[node(("via", round(v["at"][0], 3), round(v["at"][1], 3)))] += via_c(v["size"], tag)
    for a, b in links:
        if a != b:
            elems.append(("R", node(a), node(b), 1e-3))
    pad_nodes = {}
    for ref, n, dnp, p in pads:
        pn = "p_%s_%s" % (ref, n)
        pad_nodes[(ref, n)] = pn
        cap[pn] += PAD_C[tag]
        poly = p["poly"] or [[p["box"][0], p["box"][1]], [p["box"][2], p["box"][1]], [p["box"][2], p["box"][3]], [p["box"][0], p["box"][3]]]
        joined = 0
        for k, nm in list(names.items()):
            if k[0] in p["layers"] or k[0] == "via":
                if in_poly((k[1], k[2]), poly) or math.hypot(k[1] - p["at"][0], k[2] - p["at"][1]) < 0.01:
                    elems.append(("R", pn, nm, 1e-3)); joined += 1
        if not joined:
            print("  warning: %s pad %s.%s joins no copper" % (net, ref, n))
    return elems, cap, pad_nodes, names


def check_connected(elems, nodes):
    parent = {}
    def f(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for _, a, b, _ in elems:
        parent[f(a)] = f(b)
    return len({f(n) for n in nodes})


def write_ladder(path, sub, elems, cap, pad_nodes):
    pins = sorted(pad_nodes.values())
    lines = ["* routed RC ladder, written by bus_geom.py: do not edit", ".subckt %s %s" % (sub, " ".join(pins))]
    for i, (_, a, b, r) in enumerate(elems):
        lines.append("R%d %s %s %.6g" % (i, a, b, r))
    for i, (n, c) in enumerate(sorted(cap.items())):
        lines.append("C%d %s 0 %.6g" % (i, n, c))
    lines.append(".ends %s" % sub)
    Path(path).write_text("\n".join(lines) + "\n")
    return pins


def main():
    d = json.load(open(sys.argv[1]))
    xs = json.load(open(sys.argv[2] if len(sys.argv) > 2 else HERE / "xsec.json"))
    out = {}
    for net in NETS:
        tracks, vias, pads = net_pieces(d, net)
        L = defaultdict(float)
        for t in tracks:
            L["%s|%.3f" % (t["layer"], t["w"])] += math.hypot(t["b"][0] - t["a"][0], t["b"][1] - t["a"][1])
        rec = {"len_mm": {k: round(v, 2) for k, v in sorted(L.items())}, "total_mm": round(sum(L.values()), 2),
               "vias": [[v["size"], v["drill"]] for v in vias], "pads": ["%s.%s%s" % (r, n, " DNP" if dnp else "") for r, n, dnp, _ in pads]}
        for tag in ("lo", "hi"):
            cc = sum(c_per_mm(xs, k.split("|")[0], float(k.split("|")[1]), tag) * v for k, v in L.items())
            cv = sum(via_c(v["size"], tag) for v in vias)
            cp = PAD_C[tag] * len(pads)
            rec["C_copper_%s_pF" % tag] = round(cc * 1e12, 3)
            rec["C_vias_%s_pF" % tag] = round(cv * 1e12, 3)
            rec["C_pads_%s_pF" % tag] = round(cp * 1e12, 3)
        out[net] = rec
        print("%-17s %6.1f mm, %2d vias, %2d pads: copper %.1f-%.1f pF, vias %.2f-%.2f pF, pad metal %.2f-%.2f pF  %s"
              % (net, rec["total_mm"], len(vias), len(pads), rec["C_copper_lo_pF"], rec["C_copper_hi_pF"],
                 rec["C_vias_lo_pF"], rec["C_vias_hi_pF"], rec["C_pads_lo_pF"], rec["C_pads_hi_pF"], rec["len_mm"]))
    for net, short in LADDER_NETS.items():
        for tag in ("lo", "hi"):
            elems, cap, pad_nodes, names = build_ladder(d, xs, net, tag)
            groups = check_connected(elems, list(cap.keys()))
            pins = write_ladder(HERE / ("ladder_%s_%s.inc" % (short, tag)), "%s_%s" % (short, tag), elems, cap, pad_nodes)
            ctot = sum(cap.values())
            out[net]["ladder_%s" % tag] = {"elements": len(elems), "nodes": len(cap), "pieces_connected": groups,
                                           "C_total_pF": round(ctot * 1e12, 3), "pins": pins}
            print("ladder %s %s: %d R, %d nodes, %d connected group(s), %.2f pF of copper+vias+pads, pins %s"
                  % (short, tag, len(elems), len(cap), groups, ctot * 1e12, " ".join(pins)))
    json.dump(out, open(HERE / "bus_geom.json", "w"), indent=1)


if __name__ == "__main__":
    main()
