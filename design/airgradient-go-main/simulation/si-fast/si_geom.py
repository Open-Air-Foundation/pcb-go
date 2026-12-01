"""Copper geometry of the GO main board from a board dump (dump_board.py JSON), for the si-fast checks.

Port of Reports/GO-v3-layout-2026-11-04/spi-sim-2026-11-06/spi_extract.py (pcbnew, four layers) to plain Python on the
six-layer dump: pad-to-pad paths through tracks, vias and pads, and the copper on the layers next to every piece.

Layers in the dump: F, 1 (In1), 2 (In2), 3 (In3), 4 (In4), B. Stack-up JLC06081H-2116 (board file):
  F | 0.1164 prepreg 2116 er 4.16 | In1 | 0.13 core er 4.6 | In2 | 0.2104 prepreg 7628 er 4.4 | In3 | 0.13 core er 4.6 |
  In4 | 0.1164 prepreg 2116 er 4.16 | B.   Outer copper 0.035, inner 0.0152.
Arcs are taken as their chord (8 arcs on the board, all short)."""
import collections
import heapq
import json
import math

import numpy as np
from matplotlib.path import Path

ORDER = ["F", "1", "2", "3", "4", "B"]
UP = {"F": None, "1": "F", "2": "1", "3": "2", "4": "3", "B": "4"}
DOWN = {"F": "1", "1": "2", "2": "3", "3": "4", "4": "B", "B": None}


class Board:
    def __init__(self, path):
        d = json.load(open(path))
        self.d = d
        self.pads = {}
        self.fps = {f["ref"]: f for f in d["fps"]}
        for f in d["fps"]:
            for p in f["pads"]:
                if p["n"]:
                    self.pads[(f["ref"], p["n"])] = dict(p, ref=f["ref"], dnp=f["dnp"], side=f["side"], val=f["val"])
        # zone fills per layer: (net, outline Path, [hole Paths], bbox)
        self.fills = collections.defaultdict(list)
        for z in d["zones"]:
            if z["rule"]:
                continue
            for lay, polys in z["fill"].items():
                for p in polys:
                    o = np.array(p["o"])
                    if len(o) < 3:
                        continue
                    holes = [Path(np.array(h)) for h in p["h"] if len(h) >= 3]
                    self.fills[lay].append((z["net"], Path(o), holes, (o[:, 0].min(), o[:, 1].min(), o[:, 0].max(), o[:, 1].max())))

    # ---- copper of zone fills ------------------------------------------------------------------------------------
    def copper_at(self, layer, xy):
        """Net of the zone fill at each point (N x 2 array) on a layer; '' where there is none."""
        xy = np.atleast_2d(np.asarray(xy, float))
        out = np.array([""] * len(xy), dtype=object)
        if layer is None:
            return out
        for net, path, holes, (x0, y0, x1, y1) in self.fills[layer]:
            m = (xy[:, 0] >= x0) & (xy[:, 0] <= x1) & (xy[:, 1] >= y0) & (xy[:, 1] <= y1) & (out == "")
            if not m.any():
                continue
            idx = np.nonzero(m)[0]
            hit = path.contains_points(xy[idx])
            for h in holes:
                hit &= ~h.contains_points(xy[idx])
            out[idx[hit]] = net
        return out

    # ---- net graph -----------------------------------------------------------------------------------------------
    def graph(self, net):
        segs = [t for t in self.d["tracks"] if t["net"] == net]
        vias = [v for v in self.d["vias"] if v["net"] == net]
        pads = [p for p in self.pads.values() if p["net"] == net]
        key = lambda p, l: (round(p[0], 3), round(p[1], 3), l)
        pts = [(tuple(s["a"]), s["layer"]) for s in segs] + [(tuple(s["b"]), s["layer"]) for s in segs]
        pts += [(tuple(v["at"]), l) for v in vias for l in ORDER]
        G = collections.defaultdict(list)
        for s in segs:
            (x1, y1), (x2, y2) = s["a"], s["b"]
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            us = {0.0, 1.0}
            if L2 > 0:
                for (x, y), l in pts:
                    if l != s["layer"]:
                        continue
                    u = ((x - x1) * dx + (y - y1) * dy) / L2
                    if 0 < u < 1 and math.hypot(x - x1 - u * dx, y - y1 - u * dy) < 0.03:
                        us.add(u)
            us = sorted(us)
            for u0, u1 in zip(us, us[1:]):
                p = (x1 + u0 * dx, y1 + u0 * dy)
                q = (x1 + u1 * dx, y1 + u1 * dy)
                L = math.hypot(q[0] - p[0], q[1] - p[1])
                G[key(p, s["layer"])].append((key(q, s["layer"]), L, s["layer"], s["w"], p, q))
                G[key(q, s["layer"])].append((key(p, s["layer"]), L, s["layer"], s["w"], q, p))
        for v in vias:                      # a via is copper on every layer, even where no track meets it
            for l in ORDER:
                G[key(v["at"], l)]
        nodes = list(G)

        def link(a, c, kind):
            G[a].append((c, 0.0, kind, 0, (a[0], a[1]), (c[0], c[1])))
            G[c].append((a, 0.0, kind, 0, (c[0], c[1]), (a[0], a[1])))

        for i, n in enumerate(nodes):
            for m in nodes[i + 1:]:
                if n[2] == m[2] and abs(n[0] - m[0]) < 0.03 and math.hypot(n[0] - m[0], n[1] - m[1]) < 0.03:
                    link(n, m, "snap")
        for v in vias:
            here = [n for n in nodes if math.hypot(n[0] - v["at"][0], n[1] - v["at"][1]) <= v["size"] / 2]
            for i, n in enumerate(here):
                for m in here[i + 1:]:
                    link(n, m, "via" if n[2] != m[2] else "snap")
        self._pad_nodes = {}
        for p in pads:
            inside = self.nodes_in_pad(p, nodes)
            self._pad_nodes[(p["ref"], p["n"])] = inside
            for i, n in enumerate(inside):
                for m in inside[i + 1:]:
                    link(n, m, "pad")
        return G, nodes

    def nodes_in_pad(self, p, nodes):
        poly = Path(np.array(p["poly"])) if len(p["poly"]) >= 3 else None
        x0, y0, x1, y1 = p["box"]
        out = []
        for n in nodes:
            if n[2] not in p["layers"]:
                continue
            if not (x0 - 0.01 <= n[0] <= x1 + 0.01 and y0 - 0.01 <= n[1] <= y1 + 0.01):
                continue
            if poly is None or poly.contains_point((n[0], n[1]), radius=0.02) or poly.contains_point((n[0], n[1]), radius=-0.02):
                out.append(n)
        return out

    def path(self, net, a, c):
        """Shortest copper path from pad a to pad c, (ref, num) each: list of pieces in order."""
        G, nodes = self.graph(net)
        start, goal = self._pad_nodes.get(a, []), set(self._pad_nodes.get(c, []))
        if not start or not goal:
            raise SystemExit(f"{net}: no copper on {a if not start else c}")
        dist = {s: 0.0 for s in start}
        prev = {}
        pq = [(0.0, s) for s in start]
        heapq.heapify(pq)
        end = None
        while pq:
            d, n = heapq.heappop(pq)
            if d > dist[n]:
                continue
            if n in goal:
                end = n
                break
            for m, L, kind, w, p, q in G[n]:
                nd = d + L + (0.001 if kind == "via" else 0.0)
                if nd < dist.get(m, 1e9):
                    dist[m] = nd
                    prev[m] = (n, L, kind, w, p, q)
                    heapq.heappush(pq, (nd, m))
        if end is None:
            raise SystemExit(f"{net}: {a} to {c} not connected")
        seq = []
        n = end
        while n in prev:
            seq.append(prev[n])
            n = prev[n][0]
        seq.reverse()
        out = []
        for n0, L, kind, w, p, q in seq:
            if kind == "via":
                out.append(dict(kind="via", at=[round(p[0], 3), round(p[1], 3)], frm=n0[2]))
            elif kind in ORDER:
                out.append(dict(kind="trk", lay=kind, w=w, L=L, a=[round(p[0], 4), round(p[1], 4)], b=[round(q[0], 4), round(q[1], 4)]))
        # merge consecutive via hops into one via with its two end layers
        merged = []
        for s in out:
            if s["kind"] == "via" and merged and merged[-1]["kind"] == "via":
                continue
            merged.append(s)
        return merged

    def refs_along(self, piece, step=0.1):
        """Copper on the layers above and below a track piece, as {net: mm} each (sampled every step mm)."""
        k = max(1, int(round(piece["L"] / step)))
        u = (np.arange(k) + 0.5) / k
        a, b = np.array(piece["a"]), np.array(piece["b"])
        xy = a[None, :] + u[:, None] * (b - a)[None, :]
        res = {}
        for side, lay in (("up", UP[piece["lay"]]), ("down", DOWN[piece["lay"]])):
            nets = self.copper_at(lay, xy)
            c = collections.Counter()
            for n in nets:
                c[n] += piece["L"] / k
            res[side] = dict(c)
            res[side + "_seq"] = list(nets)
        return res
