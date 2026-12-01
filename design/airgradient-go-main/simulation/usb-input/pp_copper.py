"""DC current on the routed copper of one net: zone fills rastered to a grid, tracks and via barrels as resistors.

The six-layer successor of the four-layer solver of the power-path check of 2026-11-06 (dcpath.py). What differs:
- six copper layers of JLC06081H-2116 (R-V3-41): outer 0.035 mm, inner 0.0152 mm;
- a fill is rastered at 0.025 mm and each grid cell keeps the share of it that is copper, so a neck has its width
  to a quarter of a cell; a track piece that lies inside a fill of its net is left to the fill (no copper twice);
- a part's terminal of several pads (the balls of a FET) is one node, so the current splits as the copper lets it.

Input: the JSON of dump.py (beside this file). Lengths in mm, copper at 20 C.
"""
from __future__ import annotations

import collections
import math

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
from scipy.sparse.csgraph import connected_components

RHO = 1.72e-5                       # ohm mm, copper at 20 C
LAYERS = ("F", "1", "2", "3", "4", "B")
THICK = {"F": 0.035, "1": 0.0152, "2": 0.0152, "3": 0.0152, "4": 0.0152, "B": 0.035}
DEPTH = {"F": 0.0, "1": 0.1514, "2": 0.2966, "3": 0.5222, "4": 0.6674, "B": 0.799}   # top of each layer below F.Cu
PLATE = 0.018                       # mm of barrel plating: the minimum of IPC-6012 class 2, assumed for JLCPCB
FINE = 0.025                        # mm, the raster under the grid
SHARE_MIN = 0.05                    # a cell with less copper than this share is no cell
JOIN = 1e-6                         # ohm, two things that are one piece of copper


def ipc2221_rise(amps: float, width: float, thick: float, inner: bool) -> float:
    """Temperature rise in K of a track, IPC-2221 (I = k dT^0.44 A^0.725, A in mil2)."""
    area = width * thick * 1550.0
    return (abs(amps) / ((0.024 if inner else 0.048) * area ** 0.725)) ** (1 / 0.44)


def barrel_area(drill: float) -> float:
    return math.pi * (drill + PLATE) * PLATE


class NetCopper:
    """The resistor network of one net. solve() takes the currents at its pads."""

    def __init__(self, board: dict, net: str, cell: float = 0.1):
        self.board, self.net, self.h = board, net, cell
        self.count = 0
        self.ea: list[int] = []
        self.eb: list[int] = []
        self.eg: list[float] = []
        self.grid: dict[str, dict] = {}
        self.track_nodes: dict[str, list[tuple[float, float, int, float]]] = collections.defaultdict(list)
        self.track_pieces: list[tuple[int, str, float, tuple, tuple]] = []
        self.via_pieces: list[tuple[int, int]] = []
        self.vias: list[dict] = []
        self.pad_node: dict[tuple[str, str], int] = {}
        self._fills()
        self._tracks()
        self._vias()
        self._pads()

    def _new(self) -> int:
        self.count += 1
        return self.count - 1

    def _edge(self, a: int, b: int, ohms: float) -> int:
        self.ea.append(a)
        self.eb.append(b)
        self.eg.append(1.0 / max(ohms, 1e-9))
        return len(self.eg) - 1

    def _fills(self) -> None:
        polys = collections.defaultdict(list)
        for z in self.board["zones"]:
            if z["rule"] or z["net"] != self.net:
                continue
            for layer, parts in z["fill"].items():
                for p in parts:
                    if p["h"]:
                        raise ValueError(f"{self.net}: a fill with holes; this reader expects KiCad's fractured outlines")
                    if len(p["o"]) >= 3:
                        polys[layer].append(np.array(p["o"]))
        h, ss = self.h, round(self.h / FINE)
        for layer, outlines in polys.items():
            x0 = min(a[:, 0].min() for a in outlines) - h
            y0 = min(a[:, 1].min() for a in outlines) - h
            nx = int((max(a[:, 0].max() for a in outlines) + h - x0) / h) + 1
            ny = int((max(a[:, 1].max() for a in outlines) + h - y0) / h) + 1
            img = Image.new("L", (nx * ss, ny * ss), 0)
            draw = ImageDraw.Draw(img)
            for a in outlines:      # pixel k of the raster has its centre at x0 + (k + 0.5) FINE
                draw.polygon([((x - x0) / FINE - 0.5, (y - y0) / FINE - 0.5) for x, y in a], fill=1)
            # PIL fills every pixel an edge touches: half a pixel too much on each side. A raster eroded by one
            # pixel has half a pixel too little, and the mean of the two has the area of the outline (within 0.5 %
            # on this board's fills)
            wide = np.asarray(img, dtype=bool)
            both = wide.astype(np.float32) + binary_erosion(wide, structure=np.ones((3, 3), bool))
            share = both.reshape(ny, ss, nx, ss).mean(axis=(1, 3)) / 2
            mask = share >= SHARE_MIN
            idx = -np.ones(mask.shape, dtype=np.int64)
            idx[mask] = self.count + np.arange(int(mask.sum()))
            self.count += int(mask.sum())
            sheet = THICK[layer] / RHO      # siemens of a square of this layer
            jx, ix = np.nonzero(mask[:, :-1] & mask[:, 1:])
            gx = sheet * np.minimum(share[jx, ix], share[jx, ix + 1])
            jy, iy = np.nonzero(mask[:-1, :] & mask[1:, :])
            gy = sheet * np.minimum(share[jy, iy], share[jy + 1, iy])
            self.ea += list(idx[jx, ix]) + list(idx[jy, iy])
            self.eb += list(idx[jx, ix + 1]) + list(idx[jy + 1, iy])
            self.eg += list(gx) + list(gy)
            self.grid[layer] = dict(idx=idx, share=share, x0=x0, y0=y0, nx=nx, ny=ny, faces=(jx, ix, jy, iy), siemens=(gx, gy))

    def _cells(self, layer: str, x: float, y: float, reach: float) -> list[int]:
        """Nodes of the fill cells of a layer whose centre lies within reach of a point; the cell under the point at least."""
        g = self.grid.get(layer)
        if not g:
            return []
        h = self.h
        fi, fj = (x - g["x0"]) / h - 0.5, (y - g["y0"]) / h - 0.5
        out = []
        n = int(reach / h) + 1
        for j in range(max(round(fj) - n, 0), min(round(fj) + n + 1, g["ny"])):
            for i in range(max(round(fi) - n, 0), min(round(fi) + n + 1, g["nx"])):
                if g["idx"][j, i] >= 0 and ((i - fi) ** 2 + (j - fj) ** 2) * h * h <= max(reach, 0.71 * h) ** 2:
                    out.append(int(g["idx"][j, i]))
        return out

    def _in_fill(self, layer: str, x: float, y: float) -> bool:
        g = self.grid.get(layer)
        if not g:
            return False
        i, j = math.floor((x - g["x0"]) / self.h), math.floor((y - g["y0"]) / self.h)
        return 0 <= i < g["nx"] and 0 <= j < g["ny"] and g["share"][j, i] >= 0.9

    def _tracks(self) -> None:
        tracks = [t for t in self.board["tracks"] if t["net"] == self.net]
        ends = collections.defaultdict(list)
        for t in tracks:
            ends[t["layer"]] += [tuple(t["a"]), tuple(t["b"])]
        buckets: dict[tuple, list[int]] = collections.defaultdict(list)
        nodes = self.track_nodes

        def node_at(layer: str, x: float, y: float, width: float) -> int:
            """The node of a track end; an end within 0.03 mm of one that exists is that one."""
            bi, bj = int(x / 0.06), int(y / 0.06)
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    for k in buckets.get((layer, bi + di, bj + dj), ()):
                        if math.hypot(nodes[layer][k][0] - x, nodes[layer][k][1] - y) <= 0.03:
                            return nodes[layer][k][2]
            n = self._new()
            buckets[(layer, bi, bj)].append(len(nodes[layer]))
            nodes[layer].append((x, y, n, width))
            for c in self._cells(layer, x, y, width / 2):
                self._edge(n, c, JOIN)
            return n

        for t in tracks:
            layer, (x1, y1), (x2, y2), w = t["layer"], t["a"], t["b"], t["w"]
            length = math.hypot(x2 - x1, y2 - y1)
            if length < 1e-6:
                continue
            cuts = {0.0, 1.0}
            for x, y in ends[layer]:    # another track that ends on this one, between its ends
                u = ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / length ** 2
                if 0 < u < 1 and math.hypot(x - x1 - u * (x2 - x1), y - y1 - u * (y2 - y1)) < w / 2:
                    cuts.add(u)
            n = max(1, math.ceil(length / 0.5))
            cuts |= {k / n for k in range(1, n)}
            cuts = sorted(cuts)
            for a, b in zip(cuts, cuts[1:]):
                pa = (x1 + a * (x2 - x1), y1 + a * (y2 - y1))
                pb = (x1 + b * (x2 - x1), y1 + b * (y2 - y1))
                na, nb = node_at(layer, *pa, w), node_at(layer, *pb, w)
                if na == nb or (self._in_fill(layer, *pa) and self._in_fill(layer, *pb)):
                    continue
                e = self._edge(na, nb, RHO * length * (b - a) / (w * THICK[layer]))
                self.track_pieces.append((e, layer, w, pa, pb))

    def _vias(self) -> None:
        for v in self.board["vias"]:
            if v["net"] != self.net:
                continue
            x, y = v["at"]
            ns = {layer: self._new() for layer in LAYERS}
            rec = dict(x=x, y=y, drill=v["drill"], size=v["size"], nodes=ns, pieces=[])
            for p, q in zip(LAYERS, LAYERS[1:]):
                e = self._edge(ns[p], ns[q], RHO * (DEPTH[q] - DEPTH[p]) / barrel_area(v["drill"]))
                rec["pieces"].append(e)
            for layer in LAYERS:
                for tx, ty, n, _ in self.track_nodes[layer]:
                    if math.hypot(tx - x, ty - y) <= v["size"] / 2:
                        self._edge(ns[layer], n, JOIN)
                for c in self._cells(layer, x, y, v["size"] / 2):
                    self._edge(ns[layer], c, JOIN)
            self.vias.append(rec)

    def _pads(self) -> None:
        for f in self.board["fps"]:
            for p in f["pads"]:
                if p["net"] != self.net or not p["layers"]:
                    continue
                n = self._new()
                self.pad_node[(f["ref"], p["n"])] = n
                left, top, right, bottom = p["box"]
                inside = lambda x, y: left - 0.02 <= x <= right + 0.02 and top - 0.02 <= y <= bottom + 0.02
                for layer in p["layers"]:
                    for tx, ty, tn, _ in self.track_nodes[layer]:
                        if inside(tx, ty):
                            self._edge(n, tn, JOIN)
                    g = self.grid.get(layer)
                    if g:
                        h = self.h
                        i0, i1 = math.floor((left - g["x0"]) / h), math.floor((right - g["x0"]) / h)
                        j0, j1 = math.floor((top - g["y0"]) / h), math.floor((bottom - g["y0"]) / h)
                        # a pad left of or above this layer's fills has a negative end here, which a slice would
                        # read as "all but the last cells"
                        if i1 >= 0 and j1 >= 0:
                            for c in g["idx"][max(j0, 0):j1 + 1, max(i0, 0):i1 + 1].ravel():
                                if c >= 0:
                                    self._edge(n, int(c), JOIN)
                    for v in self.vias:
                        if inside(v["x"], v["y"]):
                            self._edge(n, v["nodes"][layer], JOIN)

    def terminal(self, pads: list[tuple[str, str]]) -> int:
        """One node for the pads of one terminal of a part."""
        for k in pads:
            if k not in self.pad_node:
                raise KeyError(f"{self.net}: no pad {k[0]}.{k[1]}")
        if len(pads) == 1:
            return self.pad_node[pads[0]]
        n = self._new()
        for k in pads:
            self._edge(n, self.pad_node[k], JOIN)
        return n

    def solve(self, inject: list[tuple[str, list[tuple[str, str]], float]]) -> dict:
        """inject: (name, pads of the terminal, amps that leave the copper there). A source is negative; the sum is
        zero. The first source is the reference: every drop is the voltage it stands above that terminal."""
        terms = [(name, self.terminal(pads), amps) for name, pads, amps in inject]
        total = sum(a for _, _, a in terms)
        if abs(total) > 1e-9:
            raise ValueError(f"{self.net}: the currents sum to {total:.4f} A, not zero")
        n = self.count
        a, b, g = np.array(self.ea), np.array(self.eb), np.array(self.eg)
        lap = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[a, b, a, b], np.r_[a, b, b, a])), shape=(n, n)).tocsc()
        _, label = connected_components(sp.coo_matrix((g, (a, b)), shape=(n, n)), directed=False)
        ref = next(node for _, node, amps in terms if amps < 0)
        rhs = np.zeros(n)
        for name, node, amps in terms:
            if label[node] != label[ref]:
                raise ValueError(f"{self.net}: {name} is not joined to the copper of the source")
            rhs[node] -= amps
        keep = np.nonzero(label == label[ref])[0]
        keep = keep[keep != ref]
        volt = np.zeros(n)
        volt[keep] = spl.splu(lap[keep][:, keep].tocsc(), permc_spec="MMD_AT_PLUS_A",
                              options=dict(SymmetricMode=True)).solve(rhs[keep])
        amps_e = (volt[a] - volt[b]) * g
        out = dict(net=self.net, cell=self.h, nodes=int(len(keep)),
                   drop={name: float(-volt[node]) for name, node, _ in terms},
                   amps={name: float(i) for name, _, i in terms},
                   watts=float(((volt[a] - volt[b]) ** 2 * g).sum()))
        out["tracks"] = [dict(layer=layer, w=w, a=pa, b=pb, amps=float(abs(amps_e[e])),
                              rise=ipc2221_rise(amps_e[e], w, THICK[layer], layer not in "FB"))
                         for e, layer, w, pa, pb in self.track_pieces]
        out["vias"] = [dict(x=v["x"], y=v["y"], drill=v["drill"], amps=float(np.abs(amps_e[v["pieces"]]).max()),
                            watts=float((amps_e[v["pieces"]] ** 2 / g[v["pieces"]]).sum()),
                            drop=float(-volt[v["nodes"]["2"]]))
                       for v in self.vias]
        out["maps"] = {}
        for layer, gr in self.grid.items():
            idx = gr["idx"]
            jx, ix, jy, iy = gr["faces"]
            # at a face the density is the field over the resistivity, whatever share of the cells is copper
            fx = (volt[idx[jx, ix]] - volt[idx[jx, ix + 1]]) / (RHO * self.h)
            fy = (volt[idx[jy, iy]] - volt[idx[jy + 1, iy]]) / (RHO * self.h)
            sx, cx = np.zeros(idx.shape), np.zeros(idx.shape)
            sy, cy = np.zeros(idx.shape), np.zeros(idx.shape)
            for (j, i) in ((jx, ix), (jx, ix + 1)):
                np.add.at(sx, (j, i), fx)
                np.add.at(cx, (j, i), 1)
            for (j, i) in ((jy, iy), (jy + 1, iy)):
                np.add.at(sy, (j, i), fy)
                np.add.at(cy, (j, i), 1)
            mag = np.hypot(sx / np.maximum(cx, 1), sy / np.maximum(cy, 1))
            mag[(idx < 0) | (label[np.maximum(idx, 0)] != label[ref])] = np.nan
            heat = np.zeros(idx.shape)      # watts in each cell: half of each face's loss to either side
            gx, gy = gr["siemens"]
            for j, i, j2, i2, gf in ((jx, ix, jx, ix + 1, gx), (jy, iy, jy + 1, iy, gy)):
                loss = (volt[idx[j, i]] - volt[idx[j2, i2]]) ** 2 * gf
                np.add.at(heat, (j, i), loss / 2)
                np.add.at(heat, (j2, i2), loss / 2)
            out["maps"][layer] = dict(density=mag.astype(np.float32), heat=heat.astype(np.float32),
                                      x0=gr["x0"], y0=gr["y0"], h=self.h)
        return out
