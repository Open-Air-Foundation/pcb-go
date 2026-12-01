"""Copper of the fast nets as trees from each driver pad, with the reference plane and line constants of every piece.
  python3 extract.py BOARD.json paths.json
BOARD.json is the dump of the board (dump_board.py). Line constants come from fd2d.py for the planes actually present on
the neighbouring layers at each point (sampled every 0.1 mm): a piece is split where that changes.

Port of Reports/GO-v3-layout-2026-11-04/spi-sim-2026-11-06/spi_extract.py: nets as they are named on the 3.1 board
(none of the SPI or USB nets was renamed on 2026-11-27, see eco/net_renames_2026-11-27.csv); the NAND branches now end at
the memory module U26 (R-V3-47), not at U1/U2/TF1."""
import collections
import json
import math
import sys

import numpy as np

import fd2d
from si_geom import Board, ORDER

# stage = (net, driver pad, [load pads]); a stage ends at a series resistor, the next stage starts at its other pad.
TREES = {
    "SCLK": [("/SCLK", ("U4", "31"), [("R63", "1"), ("R64", "1")]),
             ("/ePaper SCLK", ("R63", "2"), [("FPC1", "13")]),
             ("/NAND SCLK", ("R64", "2"), [("U26", "5")])],
    "MOSI": [("/MOSI", ("U4", "33"), [("R65", "1"), ("R66", "1")]),
             ("/ePaper MOSI", ("R65", "2"), [("FPC1", "14")]),
             ("/NAND MOSI", ("R66", "2"), [("U26", "3")])],
    "MISO": [("/NAND MISO", ("U26", "7"), [("R67", "2")]),
             ("/MISO", ("R67", "1"), [("U4", "32")])],
    "EPD_CS": [("/ePaper CS", ("U4", "26"), [("FPC1", "12"), ("R39", "2")])],
    "EPD_DC": [("/ePaper D{slash}C", ("U4", "34"), [("FPC1", "11"), ("R40", "2"), ("R37", "1")])],
    "NAND_CS": [("/NAND CS", ("U4", "19"), [("U26", "2"), ("R3", "2")])],
    "EPD_BUSY": [("/ePaper BUSY", ("FPC1", "9"), [("U4", "22")])],
    "EPD_RES": [("/ePaper RES", ("U17", "4"), [("FPC1", "10")])],
    "USB_DP": [("/USB+", ("U4", "24"), [("R28", "1")]),
               ("/USB_D+", ("R28", "2"), [("USB1", "A6"), ("USB1", "B6"), ("D7", "1"), ("C32", "2")])],
    "USB_DM": [("/USB-", ("U4", "23"), [("R27", "2")]),
               ("/USB_D-", ("R27", "1"), [("USB1", "A7"), ("USB1", "B7"), ("D8", "1"), ("C31", "2")])],
}

ANTIPAD = 0.6                        # mm, plane clearance round a via or hole centre (via 0.4-0.6 mm, measured cut ~0.45 mm)        # In1 holds GND and the gauge island /BAT-; both are planes for the field solve


def plane_stack(B, piece):
    """For each sample along a track piece: the nearest layer with copper above and below (any net)."""
    lay = piece["lay"]
    i = ORDER.index(lay)
    k = max(1, int(round(piece["L"] / 0.1)))
    a, b = piece["a"], piece["b"]
    xy = [(a[0] + (j + 0.5) / k * (b[0] - a[0]), a[1] + (j + 0.5) / k * (b[1] - a[1])) for j in range(k)]
    up = [None] * k
    dn = [None] * k
    upnet = [""] * k
    dnnet = [""] * k
    for l in reversed(ORDER[:i]):           # nearest first
        nets = B.copper_at(l, xy)
        for j in range(k):
            if up[j] is None and nets[j]:
                up[j], upnet[j] = l, nets[j]
    for l in ORDER[i + 1:]:
        nets = B.copper_at(l, xy)
        for j in range(k):
            if dn[j] is None and nets[j]:
                dn[j], dnnet[j] = l, nets[j]
    return xy, up, dn, upnet, dnnet


CACHE = {}
DEFAULT_REF = {"F": (None, "1", "", "GND"), "B": ("4", None, "GND", ""), "3": ("2", "4", "+3.3V", "GND")}


def consts(lay, w, up, dn):
    key = (lay, round(w, 3), up, dn)
    if key not in CACHE:
        planes = [p for p in (up, dn) if p]
        z, ee, tpd, c = fd2d.line_params(*fd2d.section(lay, [w], planes, er_mask=3.8 if lay in ("F", "B") else None))
        CACHE[key] = (z, ee, tpd, c)
    return CACHE[key]


def annotate(B, pieces):
    """Split the track pieces of one branch where the planes beside them change, and give each part its line constants.
    Samples inside a via's or a hole's antipad (within ANTIPAD mm of its centre) see no plane on any layer; there the
    plane is cut for the via, which the ladder models as a lump, so those samples take the configuration of the nearest
    sample along the branch that is outside every antipad. The return-path check (refplane.py) reports real gaps."""
    holes = np.array([v["at"] for v in B.d["vias"]] + [p["at"] for p in B.pads.values() if p.get("drill")] or [[1e9, 1e9]])
    samples = []                                  # (piece index, j, k, cfg or None)
    for i, p in enumerate(pieces):
        if p["kind"] != "trk":
            continue
        xy, up, dn, upnet, dnnet = plane_stack(B, p)
        k = len(xy)
        for j in range(k):
            near = np.hypot(holes[:, 0] - xy[j][0], holes[:, 1] - xy[j][1]).min() < ANTIPAD
            samples.append([i, j, k, None if near else (up[j], dn[j], upnet[j], dnnet[j])])
    lay_of = lambda smp: pieces[smp[0]]["lay"]
    for n, smp in enumerate(samples):
        if smp[3] is not None:
            continue
        good = [g for g, o in enumerate(samples) if o[3] is not None and lay_of(o) == lay_of(smp)
                and all(lay_of(samples[q]) == lay_of(smp) for q in range(min(g, n), max(g, n) + 1))]
        if good:
            m = min(good, key=lambda g: (abs(g - n), g > n))
            smp[3] = samples[m][3]
        else:                               # a short piece wholly inside antipads: the layer's own planes
            smp[3] = DEFAULT_REF[lay_of(smp)]
    out = []
    by_piece = collections.defaultdict(list)
    for smp in samples:
        by_piece[smp[0]].append(smp)
    for i, p in enumerate(pieces):
        if p["kind"] != "trk":
            out.append(p)
            continue
        sm = by_piece[i]
        k = len(sm)
        j0 = 0
        for j in range(1, k + 1):
            if j == k or sm[j][3] != sm[j0][3]:
                f0, f1 = j0 / k, j / k
                a = [p["a"][0] + f0 * (p["b"][0] - p["a"][0]), p["a"][1] + f0 * (p["b"][1] - p["a"][1])]
                b = [p["a"][0] + f1 * (p["b"][0] - p["a"][0]), p["a"][1] + f1 * (p["b"][1] - p["a"][1])]
                up, dn, upnet, dnnet = sm[j0][3]
                z, ee, tpd, c = consts(p["lay"], p["w"], up, dn)
                out.append(dict(kind="trk", lay=p["lay"], w=p["w"], L=p["L"] * (f1 - f0), a=a, b=b, up=up, dn=dn, upnet=upnet,
                                dnnet=dnnet, z=z, er_eff=ee, tpd=tpd, cpm=c, orig=[p["lay"], p["a"], p["b"]]))
                j0 = j
    return out


def tree(B, stages):
    """Each stage as a list of branches: (load pad, pieces from the driver pad). Shared prefixes become the trunk."""
    res = []
    for net, drv, loads in stages:
        br = []
        for ld in loads:
            pcs = annotate(B, B.path(net, drv, ld))
            br.append(dict(load=list(ld), pieces=pcs))
        res.append(dict(net=net, driver=list(drv), branches=br))
    return res


if __name__ == "__main__":
    B = Board(sys.argv[1])
    out = {name: tree(B, st) for name, st in TREES.items()}
    out["_line_constants"] = {f"{k[0]}|{k[1]}|up {k[2]}|down {k[3]}": dict(z0=v[0], er_eff=v[1], ps_per_mm=v[2], pF_per_mm=v[3]) for k, v in CACHE.items()}
    json.dump(out, open(sys.argv[2], "w"), indent=0)
    for name, st in out.items():
        if name.startswith("_"):
            continue
        for s in st:
            for b in s["branches"]:
                trk = [p for p in b["pieces"] if p["kind"] == "trk"]
                L = sum(p["L"] for p in trk)
                td = sum(p["L"] * p["tpd"] for p in trk)
                nv = sum(p["kind"] == "via" for p in b["pieces"])
                zs = [p["z"] for p in trk]
                lays = {}
                for p in trk:
                    lays[p["lay"]] = lays.get(p["lay"], 0) + p["L"]
                print(f"{name:9s} {s['net']:20s} {'.'.join(s['driver']):8s} -> {'.'.join(b['load']):8s} {L:6.1f} mm {nv} via  Td {td:6.1f} ps  "
                      f"Z0 {min(zs) if zs else 0:4.0f}-{max(zs) if zs else 0:4.0f}  " + " ".join(f"{k}:{v:.1f}" for k, v in lays.items()))
    print("line constants used:")
    for k, v in out["_line_constants"].items():
        print(f"  {k:32s} Z0 {v['z0']:5.1f} ohm  er_eff {v['er_eff']:.2f}  {v['ps_per_mm']:.2f} ps/mm  {v['pF_per_mm']:.3f} pF/mm")
