#!/usr/bin/env python3
"""Join what the hand routes and the carried copper leave open: a 45-degree A* on F.Cu, In3 and B.Cu.

Freerouting was tried first on this board, 2026-11-20, with a six-layer wrapper round pcb_autoroute.py: of the 115
connections it counted it routed 36 in its first pass (six minutes) and 16 more in nine further passes. So the open
connections are joined here, one at a time, and the result is written down as data: route_joins.json, a route spec
for pcb_route.py, makes the same copper again on every build.

For each net with more than one piece: the smallest piece is joined to the nearest other piece, until one is left.
A piece is what KiCad's connectivity holds together, zones filled. With --fitted a piece that holds only pads of
unfitted parts is left out; copper with no pad on it (a lane that route.json draws) counts.
  layers     F.Cu, In3 and B.Cu. In1 and In4 are ground, In2 is power (R-V3-41).
  tracks     0.15 mm with 0.125 mm to other copper; WIDE nets (supply nodes) 0.2 mm
  vias       0.5/0.3, 0.125 mm to other copper on all six layers, 0.2 mm hole to hole, never in a pad (mask web),
             never in a zone of another net on any layer except the three board-wide planes, never in the VBUS strip
  kept free  the board edge (0.3 mm), B.Cu and every via at the battery contacts (rule areas bt1-*: the holder's
             clip plates lie on that side, R-V3-42), the crystal Y1, the antenna areas, F.Cu and In3 under L2, and on In3 the
             charger's switch node
             (x 120.8 to 128.3, y 95.5 to 102.2; PWR-14, HS-53)
A path ends on the centre of a pad or via, or on the centre line of a track of its net, where its last step meets
that line (within 0.02 mm of the track's end: on the end).

usage: <KiCad's python> new_layout_join.py BOARD [--group NAME] [--fitted] [--tight] [--nets NET,NET] [--skip NET,NET]
Writes its group into route_joins.json beside this file (board mm minus the outline's corner, as route.json) and
prints what is left open. It does not write the board: pcb_route.py BOARD --spec route_joins.json --groups NAME does.
The passes that make the board are in new_layout_route.sh: the fitted parts first (the long lines of the rails at
the head, then the rest, then at 0.1 mm what that left), then the unfitted parts the same way, so that an unfitted
part never takes a fitted one's way out (new_layout_join_order.py), and last the links of GND and VDD_SW whose pours
the new tracks cut (--nets VDD_SW,GND: the three plane nets are left alone unless they are named).
"""
from __future__ import annotations

import argparse
import collections
import heapq
import json
import math
import sys
from pathlib import Path

import numpy as np
import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from new_layout_copper import mm  # noqa: E402

ORIGIN = (100.511559, 58.790008)        # pcb_route.py's origin
STEP = 0.05
ROUTE = [pcbnew.F_Cu, pcbnew.In3_Cu, pcbnew.B_Cu]
ALL = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
NAME = {pcbnew.F_Cu: "F.Cu", pcbnew.In3_Cu: "In3.Cu", pcbnew.B_Cu: "B.Cu"}
PLANES = {"GND", "+3.3V", "VDD_SW"}
WIDE = {"VDD_CO", "VDD_CN3", "VDD_SHT", "VDD_SPL", "VDD_EXP", "VDD_S12", "VDD_SW", "Pack+", "+5V", "Net-(U19-VIN1)"}
W_SIGNAL, W_WIDE = 0.15, 0.2
CLEAR = 0.125
VIA, DRILL = 0.5, 0.3
EDGE = 0.3
VIA_COST, TURN_COST = 2.5, 0.15
SWITCH_NODE = (120.8, 95.5, 128.3, 102.2)       # on In3, under the charger's SW copper
DIRS = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]       # (dj, di)


class Grid:
    """Rasters of what copper may not cross, per layer, with the net that owns each cell (0 free, -1 nobody's)."""

    def __init__(self, board: pcbnew.BOARD) -> None:
        self.board = board
        bb = board.GetBoardEdgesBoundingBox()
        self.x0 = math.floor(mm(bb.GetLeft()) / STEP) * STEP - 1.0
        self.y0 = math.floor(mm(bb.GetTop()) / STEP) * STEP - 1.0
        self.nx = int((mm(bb.GetWidth()) + 2.0) / STEP) + 2
        self.ny = int((mm(bb.GetHeight()) + 2.0) / STEP) + 2
        self.gx, self.gy = np.meshgrid(self.x0 + np.arange(self.nx) * STEP, self.y0 + np.arange(self.ny) * STEP)
        self.ids = {n: i + 1 for i, n in enumerate(sorted({str(n) for n in board.GetNetsByName().keys()} - {""}))}
        # tracks of width w see obstacles grown by CLEAR + w/2; a via sees them grown by CLEAR + VIA/2
        self.track = {w: {layer: np.zeros((self.ny, self.nx), np.int16) for layer in ROUTE} for w in (W_SIGNAL, W_WIDE)}
        self.via = {layer: np.zeros((self.ny, self.nx), np.int16) for layer in ALL}
        self.no_via = np.zeros((self.ny, self.nx), bool)
        self.build()

    # -- stamping -------------------------------------------------------------------------------------------------
    def window(self, x0, y0, x1, y1):
        i0, i1 = max(0, int((x0 - self.x0) / STEP)), min(self.nx, int((x1 - self.x0) / STEP) + 2)
        j0, j1 = max(0, int((y0 - self.y0) / STEP)), min(self.ny, int((y1 - self.y0) / STEP) + 2)
        return slice(j0, j1), slice(i0, i1)

    @staticmethod
    def own(arr, s, mask, net):
        cur = arr[s]
        cur[mask & (cur != 0) & (cur != net)] = -1
        cur[mask & (cur == 0)] = net

    def seg_mask(self, a, b, r):
        s = self.window(min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r)
        gx, gy = self.gx[s], self.gy[s]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = np.clip(((gx - a[0]) * dx + (gy - a[1]) * dy) / l2, 0, 1) if l2 else 0
        return s, np.hypot(gx - a[0] - t * dx, gy - a[1] - t * dy) <= r

    def box_mask(self, box, r):
        s = self.window(box[0] - r, box[1] - r, box[2] + r, box[3] + r)
        gx, gy = self.gx[s], self.gy[s]
        return s, np.hypot(np.maximum(np.maximum(box[0] - gx, gx - box[2]), 0), np.maximum(np.maximum(box[1] - gy, gy - box[3]), 0)) <= r

    def poly_mask(self, pts, r):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        s = self.window(min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)
        gx, gy = self.gx[s], self.gy[s]
        inside = np.zeros(gx.shape, bool)       # even-odd count of the edges a ray crosses
        near = np.zeros(gx.shape, bool)         # within r of an edge; kept apart, or a later edge's count flips it
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if y1 != y2:
                inside ^= ((y1 > gy) != (y2 > gy)) & (gx < (x2 - x1) * (gy - y1) / (y2 - y1) + x1)
            if r > 0:
                dx, dy = x2 - x1, y2 - y1
                l2 = dx * dx + dy * dy
                t = np.clip(((gx - x1) * dx + (gy - y1) * dy) / l2, 0, 1) if l2 else 0
                near |= np.hypot(gx - x1 - t * dx, gy - y1 - t * dy) <= r
        return s, inside | near

    def add_track(self, net, layer, a, b, w):
        for wr, arrs in self.track.items():
            if layer in arrs:
                s, m = self.seg_mask(a, b, w / 2 + CLEAR + wr / 2)
                self.own(arrs[layer], s, m, net)
        s, m = self.seg_mask(a, b, w / 2 + CLEAR + VIA / 2)
        self.own(self.via[layer], s, m, net)

    def add_via(self, net, at, size, drill):
        for wr, arrs in self.track.items():
            for layer in ROUTE:
                s, m = self.seg_mask(at, at, size / 2 + CLEAR + wr / 2)
                self.own(arrs[layer], s, m, net)
        for layer in ALL:
            s, m = self.seg_mask(at, at, size / 2 + CLEAR + VIA / 2)
            self.own(self.via[layer], s, m, net)
        s, m = self.seg_mask(at, at, drill / 2 + 0.2 + DRILL / 2)        # hole to hole, any net
        self.no_via[s] |= m

    def block(self, layers, s, m, tracks=True, vias=True):
        if tracks:
            for arrs in self.track.values():
                for layer in layers:
                    if layer in arrs:
                        arrs[layer][s][m] = -1
        if vias:
            self.no_via[s] |= m

    # -- the board ------------------------------------------------------------------------------------------------
    def build(self) -> None:
        b = self.board
        for t in b.GetTracks():
            net = self.ids.get(t.GetNetname(), -1)
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition()
                self.add_via(net, (mm(p.x), mm(p.y)), mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrill()))
            else:
                self.add_track(net, t.GetLayer(), (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth()))
        for f in b.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                box = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
                net = self.ids.get(p.GetNetname(), -1)
                drilled = p.GetDrillSize().x > 0
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    d = p.GetDrillSize()
                    if d.x == d.y:          # a round hole: its disc, which leaves the corners of the box to tracks
                        c, r = (mm(p.GetPosition().x), mm(p.GetPosition().y)), mm(d.x) / 2
                        s, m = self.seg_mask(c, c, r + 0.2 + W_WIDE / 2)
                        sv, mv = self.seg_mask(c, c, r + 0.25 + VIA / 2)
                    else:
                        s, m = self.box_mask(box, 0.2 + W_WIDE / 2)
                        sv, mv = self.box_mask(box, 0.25 + VIA / 2)
                    self.block(ROUTE, s, m)
                    self.no_via[sv] |= mv
                    continue
                for layer in ALL:
                    if not (drilled or p.IsOnLayer(layer)):
                        continue
                    for wr, arrs in self.track.items():
                        if layer in arrs:
                            s, m = self.box_mask(box, CLEAR + wr / 2)
                            self.own(arrs[layer], s, m, net)
                    s, m = self.box_mask(box, CLEAR + VIA / 2)
                    self.own(self.via[layer], s, m, net)
                # no via in or against a pad, the net's own pads included (solder mask web)
                s, m = self.box_mask(box, VIA / 2 + 0.05)
                self.no_via[s] |= m
            for z in f.Zones():
                self.rule_area(z)
        strip = None
        for z in b.Zones():
            if z.GetIsRuleArea():
                self.rule_area(z)
                if z.GetZoneName() == "vbus-corridor":
                    strip = z
                continue
            if z.GetNetname() in PLANES and not (z.GetNetname() == "+3.3V" and z.GetLayer() == pcbnew.F_Cu):
                continue        # a pour gives way to a track, and a via may stand in a plane
            net = self.ids[z.GetNetname()]
            layer = z.GetLayer()
            fill = z.GetFilledPolysList(layer)      # the copper as poured: the outline also covers other nets' pads
            for k in range(fill.OutlineCount()):
                o = fill.Outline(k)
                pts = [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
                for wr, arrs in self.track.items():
                    if layer in arrs:
                        s, m = self.poly_mask(pts, 0.2 + wr / 2)
                        self.own(arrs[layer], s, m, net)
                s, m = self.poly_mask(pts, 0.25 + VIA / 2)
                self.own(self.via[layer], s, m, net)
        # a pad's own copper is always its net's to route on, whatever halo reaches into it
        for f in b.GetFootprints():
            for p in f.Pads():
                net = self.ids.get(p.GetNetname())
                if net is None or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    continue
                bb = p.GetBoundingBox()
                s, m = self.box_mask((mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), 0)
                for arrs in self.track.values():
                    for layer, arr in arrs.items():
                        if p.GetDrillSize().x > 0 or p.IsOnLayer(layer):
                            arr[s][m] = net
        if strip is not None:       # the .kicad_dru rule: no via of another net touches the VBUS strip
            s, m = self.poly_mask(self.outline(strip), VIA / 2 + 0.02)
            self.own(self.via[pcbnew.In2_Cu], s, m, self.ids["VBUS"])
        s = self.window(*SWITCH_NODE)
        for arrs in self.track.values():
            arrs[pcbnew.In3_Cu][s] = -1
        # the edge, and everything outside the board
        ol = pcbnew.SHAPE_POLY_SET()
        b.GetBoardPolygonOutlines(ol, False)
        chains = [ol.Outline(i) for i in range(ol.OutlineCount())] + [ol.Hole(i, h) for i in range(ol.OutlineCount()) for h in range(ol.HoleCount(i))]
        inside = np.zeros((self.ny, self.nx), bool)
        for ch in chains:
            pts = [(mm(ch.CPoint(k).x), mm(ch.CPoint(k).y)) for k in range(ch.PointCount())]
            s, m = self.poly_mask(pts, 0)
            inside[s] ^= m
            for a, c in zip(pts, pts[1:] + pts[:1]):
                s, m = self.seg_mask(a, c, EDGE + W_WIDE / 2)
                self.block(ROUTE, s, m, vias=False)
                s, m = self.seg_mask(a, c, EDGE + VIA / 2)
                self.no_via[s] |= m
        for arrs in self.track.values():
            for arr in arrs.values():
                arr[~inside] = -1
        self.no_via |= ~inside

    @staticmethod
    def outline(z):
        o = z.Outline().Outline(0)
        return [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]

    def rule_area(self, z) -> None:
        name = z.GetZoneName()
        layers = [l for l in z.GetLayerSet().Seq() if l in ALL]
        pts = self.outline(z)
        s, m = self.poly_mask(pts, W_WIDE / 2)
        if z.GetDoNotAllowTracks():
            self.block(layers, s, m, vias=False)
        if z.GetDoNotAllowVias():
            sv, mv = self.poly_mask(pts, VIA / 2)
            self.no_via[sv] |= mv
        if name.startswith("bt1-"):                  # no via at a battery contact (CF-03), and no new track on the
            self.block([pcbnew.B_Cu], s, m)          # bottom side, where the holder's clip plates lie (R-V3-42)
        elif name == "gnss-antenna":
            self.block(ROUTE, s, m)
        elif name == "l2-noplane":                   # nothing new under the inductor, except on the far side of the
            self.block([pcbnew.F_Cu, pcbnew.In3_Cu], s, m, vias=False)        # board, where U16 pin 5 lies

    def keep_out(self, box, layers=ROUTE) -> None:
        s, m = self.box_mask(box, W_WIDE / 2)
        self.block(layers, s, m)

    def cell(self, p):
        return int(round((p[1] - self.y0) / STEP)), int(round((p[0] - self.x0) / STEP))

    def point(self, j, i):
        return (round(self.x0 + i * STEP, 4), round(self.y0 + j * STEP, 4))

    def via_ok(self, net):
        ok = ~self.no_via
        for arr in self.via.values():
            ok &= (arr == 0) | (arr == net)
        return ok


def pieces(board, name, fitted_only=False):
    """The connected pieces of a net as KiCad's connectivity sees them (zones filled): [[(kind, layers, points)]].
    fitted_only leaves out the pieces that hold pads of unfitted parts only."""
    conn = board.GetConnectivity()
    typed = {t.m_Uuid.AsString(): t for t in board.GetTracks() if t.GetNetname() == name}
    typed.update({p.m_Uuid.AsString(): p for f in board.GetFootprints() for p in f.Pads() if p.GetNetname() == name})
    seen, out = set(), []
    for uid, item in typed.items():
        if uid in seen:
            continue
        cluster = {uid} | {c.m_Uuid.AsString() for c in conn.GetConnectedItems(item, 0)}
        seen |= cluster
        piece, fitted, pads = [], False, 0
        for u in cluster:
            it = typed.get(u)
            if it is None:
                continue        # a zone
            cls = it.GetClass()
            if cls == "PAD":
                c = it.GetPosition()
                layers = ROUTE if it.GetDrillSize().x > 0 else [l for l in ROUTE if it.IsOnLayer(l)]
                piece.append(("pad", layers, [(mm(c.x), mm(c.y))]))
                fitted = fitted or not it.GetParentFootprint().IsDNP()
                pads += 1
            elif cls == "PCB_VIA":
                c = it.GetPosition()
                piece.append(("via", ROUTE, [(mm(c.x), mm(c.y))]))
            elif it.GetLayer() in ROUTE:
                piece.append(("track", [it.GetLayer()], [(mm(it.GetStart().x), mm(it.GetStart().y)), (mm(it.GetEnd().x), mm(it.GetEnd().y))]))
        # copper with no pad on it is a lane drawn by hand (route.json): it is joined with the fitted parts
        if piece and (fitted or not pads or not fitted_only):
            out.append(piece)
    return out


def draw(board, name, tracks, vias, width):
    """Add a join to the board in memory, so that the next look at the net's pieces sees it."""
    net = board.FindNet(name)
    for L, pts in tracks:
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(int(round(a[0] * 1e6)), int(round(a[1] * 1e6))))
            t.SetEnd(pcbnew.VECTOR2I(int(round(b[0] * 1e6)), int(round(b[1] * 1e6))))
            t.SetLayer(ROUTE[L])
            t.SetWidth(int(round(width * 1e6)))
            t.SetNet(net)
            board.Add(t)
    for at in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(int(round(at[0] * 1e6)), int(round(at[1] * 1e6))))
        v.SetWidth(pcbnew.F_Cu, int(VIA * 1e6))
        v.SetDrill(int(DRILL * 1e6))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(net)
        board.Add(v)
    board.BuildConnectivity()


SEG = {}        # (L, j, i) -> the track (a, b) an anchor cell stands on; anchors() fills it, to_copper() reads it


def anchors(grid, piece):
    """Grid cells from which a path may leave a piece, with the exact point each stands for: {(L, j, i): (x, y)}."""
    out = {}
    for kind, layers, pts in piece:
        if kind == "track":
            a, b = pts
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / (STEP / 2)))
            for k in range(n + 1):
                p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                j, i = grid.cell(p)
                key = (ROUTE.index(layers[0]), j, i)
                if key not in out:
                    out[key] = (round(p[0], 4), round(p[1], 4))
                    SEG[key] = (a, b)
        elif kind in ("pad", "via"):
            j, i = grid.cell(pts[0])
            for layer in layers:
                out[(ROUTE.index(layer), j, i)] = (round(pts[0][0], 6), round(pts[0][1], 6))
                SEG.pop((ROUTE.index(layer), j, i), None)
    return out


COARSE = 4      # cells of the guide map, in grid steps


def guide(free, via_ok, goal):
    """How far every coarse cell is from the goal at the least, mm: Dijkstra on a map COARSE times coarser, where a
    cell is open as soon as one of its grid cells is. The A* below uses it as its estimate, so it searches along the
    way that exists instead of towards a goal behind the cell cut-out."""
    ny, nx = free[0].shape
    cj, ci = ny // COARSE, nx // COARSE

    def shrink(a):
        return a[:cj * COARSE, :ci * COARSE].reshape(cj, COARSE, ci, COARSE).any(axis=(1, 3))

    open_ = [shrink(f) for f in free]
    vias = shrink(via_ok)
    dist = np.full((len(free), cj, ci), np.inf, np.float32)
    heap = []
    for (L, j, i) in goal:
        J, I = min(j // COARSE, cj - 1), min(i // COARSE, ci - 1)
        if dist[L, J, I] > 0:
            dist[L, J, I] = 0.0
            open_[L][J, I] = True
            heap.append((0.0, L, J, I))
    heapq.heapify(heap)
    step = COARSE * STEP
    while heap:
        d, L, J, I = heapq.heappop(heap)
        if d > dist[L, J, I]:
            continue
        for dj, di in DIRS:
            nj, ni = J + dj, I + di
            if 0 <= nj < cj and 0 <= ni < ci and open_[L][nj, ni]:
                nd = d + step * (1.4142 if dj and di else 1.0)
                if nd < dist[L, nj, ni]:
                    dist[L, nj, ni] = nd
                    heapq.heappush(heap, (nd, L, nj, ni))
        if vias[J, I]:
            for L2 in range(len(free)):
                if L2 != L and open_[L2][J, I] and d + VIA_COST < dist[L2, J, I]:
                    dist[L2, J, I] = d + VIA_COST
                    heapq.heappush(heap, (d + VIA_COST, L2, J, I))
    return dist


def search(grid, net, width, start, goal, via_ok, limit=2_000_000):
    """A* from the start cells to any goal cell. Returns [(L, j, i)] or None."""
    arrs = [grid.track[width][layer] for layer in ROUTE]
    free = [((a == 0) | (a == net)) for a in arrs]
    for (L, j, i) in list(start) + list(goal):
        # an end may sit in the halo of its neighbour (a fine-pitch pad): the cell itself is the net's own copper
        free[L][j, i] = True
    far = guide(free, via_ok, goal)
    cj, ci = far.shape[1] - 1, far.shape[2] - 1
    slack = 2 * COARSE * STEP        # the guide measures from cell to cell: stay below the true distance

    def h(L, j, i):
        return max(0.0, float(far[L, min(j // COARSE, cj), min(i // COARSE, ci)]) - slack)

    best, prev, heap = {}, {}, []
    for (L, j, i) in start:
        if math.isfinite(h(L, j, i)):
            s = (L, j, i, -1)
            best[s] = 0.0
            heapq.heappush(heap, (h(L, j, i), 0.0, s))
    ny, nx = free[0].shape
    pops = 0
    while heap:
        f, g, s = heapq.heappop(heap)
        if g > best.get(s, 1e18) + 1e-9:
            continue
        L, j, i, d = s
        if (L, j, i) in goal:
            path = [s]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return [(p[0], p[1], p[2]) for p in reversed(path)]
        pops += 1
        if pops > limit:
            return None
        for k, (dj, di) in enumerate(DIRS):
            if d >= 0 and min((k - d) % 8, (d - k) % 8) > 1:
                continue
            nj, ni = j + dj, i + di
            if not (0 <= nj < ny and 0 <= ni < nx) or not free[L][nj, ni]:
                continue
            hn = h(L, nj, ni)
            if not math.isfinite(hn):
                continue
            ng = g + STEP * (1.4142 if dj and di else 1.0) + (TURN_COST if d >= 0 and k != d else 0.0)
            t = (L, nj, ni, k)
            if ng < best.get(t, 1e18) - 1e-9:
                best[t] = ng
                prev[t] = s
                heapq.heappush(heap, (ng + hn, ng, t))
        if d != -2 and via_ok[j, i]:
            for L2 in range(len(ROUTE)):
                if L2 == L or not free[L2][j, i]:
                    continue
                hn = h(L2, j, i)
                if not math.isfinite(hn):
                    continue
                t = (L2, j, i, -2)      # after a via any direction is open
                ng = g + VIA_COST
                if ng < best.get(t, 1e18) - 1e-9:
                    best[t] = ng
                    prev[t] = s
                    heapq.heappush(heap, (ng + hn, ng, t))
    return None


def to_copper(grid, path, start, goal):
    """Polylines per layer and vias from a cell path; both ends go onto the exact point of the copper they join."""
    pts = [list(grid.point(j, i)) for _, j, i in path]
    for end, cells, at in ((path[0], start, 0), (path[-1], goal, -1)):
        exact = cells[end]
        k = at
        # a path that begins or ends with a via stands on one cell twice: both go onto the exact point
        while 0 <= (k if at == 0 else len(path) + k) < len(path) and path[k][1:] == end[1:]:
            pts[k] = list(exact)
            k += 1 if at == 0 else -1
    # an end on a track: the last step keeps its direction and ends where it meets the track's centre line, so that
    # the join lands at 45 or 90 degrees instead of bending by a few degrees over its last 0.05 mm
    for at, nb in ((0, 1), (len(path) - 1, len(path) - 2)):
        seg = SEG.get(path[at])
        if seg is None or len(path) < 2 or path[nb][0] != path[at][0]:
            continue
        p, e = grid.point(*path[nb][1:]), grid.point(*path[at][1:])
        d = (e[0] - p[0], e[1] - p[1])
        (ax, ay), (bx, by) = seg
        den = d[0] * (by - ay) - d[1] * (bx - ax)
        if abs(den) < 1e-12:
            continue
        t = ((ax - p[0]) * (by - ay) - (ay - p[1]) * (bx - ax)) / den
        u = ((ax - p[0]) * d[1] - (ay - p[1]) * d[0]) / den
        if -1e-6 <= u <= 1 + 1e-6 and 0.0 < t <= 2.5:
            hit = (p[0] + t * d[0], p[1] + t * d[1])
            for end in ((ax, ay), (bx, by)):        # within 0.02 mm of the track's end: the end itself, no tail
                if math.hypot(hit[0] - end[0], hit[1] - end[1]) < 0.02:
                    hit = end
            pts[at] = [round(hit[0], 4), round(hit[1], 4)]
    runs, vias, cur = [], [], [0]
    for n in range(1, len(path)):
        if path[n][0] != path[n - 1][0]:
            runs.append(cur)
            vias.append(tuple(pts[n]))
            cur = [n]
        else:
            cur.append(n)
    runs.append(cur)
    tracks = []
    for run in runs:
        line = [tuple(pts[n]) for n in run]
        keep = [line[0]]
        for q, r in zip(line[1:], line[2:]):
            p = keep[-1]
            if abs((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])) > 1e-9:
                keep.append(q)
        if len(line) > 1:
            keep.append(line[-1])
        keep = [p for n, p in enumerate(keep) if n == 0 or math.hypot(p[0] - keep[n - 1][0], p[1] - keep[n - 1][1]) > 1e-6]
        if len(keep) > 1:
            tracks.append([path[run[0]][0], keep])
    return tracks, vias


def loc(p):
    return [round(p[0] - ORIGIN[0], 4), round(p[1] - ORIGIN[1], 4)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board")
    ap.add_argument("--nets", default="", help="only these nets, in this order")
    ap.add_argument("--skip", default="")
    ap.add_argument("--tight", action="store_true",
                    help="for what a pass left open: 0.1 mm to other copper (the DRC minimum) and 0.4/0.2 vias")
    ap.add_argument("--fitted", action="store_true",
                    help="join only the pieces that hold a fitted part: the unfitted parts (CO read-out, TF1, U2) get what "
                         "room is left, in a later pass without this flag")
    ap.add_argument("--limit", type=int, default=2_000_000, help="cells a search may open before it gives up")
    ap.add_argument("--group", default="joins",
                    help="name of the group in route_joins.json; the file's other groups stay (the board must hold them)")
    args = ap.parse_args()
    global CLEAR, VIA, DRILL
    if args.tight:
        CLEAR, VIA, DRILL = 0.1, 0.4, 0.2
    board = pcbnew.LoadBoard(args.board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    grid = Grid(board)
    grid.keep_out(Y1_AREA(board))
    skip = set(args.skip.split(",")) | PLANES
    names = [n for n in args.nets.split(",") if n]
    if not names:
        # short joins first: a pad between its neighbours has one way out, a long run has many
        span = {}
        for n in grid.ids:
            if n in skip or n.startswith("unconnected"):
                continue
            ps = pieces(board, n, args.fitted)
            if len(ps) > 1:
                cs = [np.mean([p for _, _, pts in piece for p in pts], axis=0) for piece in ps]
                span[n] = max(min(float(np.hypot(*(a - b))) for b in cs if b is not a) for a in cs)
        names = sorted(span, key=span.get)
        print("order:", " ".join(f"{n}({span[n]:.0f})" for n in names))
    spec = {"_why": "what the hand routes and the copper of v3-reroute left open, joined by new_layout_join.py "
                    "(45-degree A* on F.Cu, In3 and B.Cu; 0.15 mm, supply nodes 0.2 mm; "
                    + ("0.1 mm to other copper, vias 0.4/0.2" if args.tight else "0.125 mm to other copper, vias 0.5/0.3")
                    + ("; pieces with a fitted part only)" if args.fitted else ")"),
            "tracks": [], "vias": []}
    left = []
    for name in names:
        net, width = grid.ids[name], (W_WIDE if name in WIDE else W_SIGNAL)
        stuck = set()        # pieces with no way out, by one of their cells: the others are still joined
        while True:
            todo = pieces(board, name, args.fitted)
            cells = [anchors(grid, p) for p in todo]
            order = sorted((k for k in range(len(todo)) if cells[k] and not (stuck & set(cells[k]))), key=lambda k: len(cells[k]))
            if len(todo) < 2 or not order:
                if len(todo) > 1:
                    left.append(name)
                break
            src = order[0]
            start = cells[src]
            goal = {}
            for k in range(len(todo)):
                if k != src:
                    goal.update(cells[k])
            if not goal:
                break
            path = search(grid, net, width, start, goal, grid.via_ok(net), args.limit)
            if path is None:
                stuck.add(next(iter(start)))
                where = next(iter(start.values()))
                print(f"{name}: no way from the piece at ({where[0]:.2f}, {where[1]:.2f}) to the rest ({len(todo)} pieces)", flush=True)
                continue
            tracks, vias = to_copper(grid, path, start, goal)
            length = 0.0
            for L, pts in tracks:
                spec["tracks"].append({"net": name, "layer": NAME[ROUTE[L]], "width": width, "path": [loc(p) for p in pts]})
                for a, b in zip(pts, pts[1:]):
                    grid.add_track(net, ROUTE[L], a, b, width)
                    length += math.hypot(b[0] - a[0], b[1] - a[1])
            for at in vias:
                spec["vias"].append({"net": name, "at": loc(at), "size": VIA, "drill": DRILL})
                grid.add_via(net, at, VIA, DRILL)
            draw(board, name, tracks, vias, width)
            now = len(pieces(board, name, args.fitted))
            print(f"{name}: joined, {length:.1f} mm, {len(vias)} via(s), {now} piece(s) left", flush=True)
            if now >= len(todo):
                left.append(name)
                print(f"{name}: KiCad does not see that join as a connection")
                break
    out = HERE / "route_joins.json"
    groups = json.loads(out.read_text())["groups"] if out.exists() else {}
    groups[args.group] = spec
    out.write_text(json.dumps({"groups": groups}, indent=1))
    print(f"route_joins.json: {len(spec['tracks'])} runs, {len(spec['vias'])} vias; not joined: {left or 'none'}")
    return 1 if left else 0


def Y1_AREA(board):
    """The crystal's courtyard and 0.5 mm round it: no new track on any layer (RF-22, RT-08)."""
    bb = board.FindFootprintByReference("Y1").GetCourtyard(pcbnew.F_CrtYd).BBox()
    return (mm(bb.GetLeft()) - 0.5, mm(bb.GetTop()) - 0.5, mm(bb.GetRight()) + 0.5, mm(bb.GetBottom()) + 0.5)


if __name__ == "__main__":
    sys.exit(main())
