"""Find the In3 tracks of eco_2026-11-18_load_switch.py: EN_SW, and a path from the jumper to the part for each supply node
whose jumper does not stand beside it.
Read-only: prints each path as a list of points to paste into the ECO script. Runs under KiCad's Python.

In3 holds nothing but the VDD_SW pour, so the only obstacles are what goes through the board (vias and drilled pads),
the rule areas, the board edge, the paths already found, and the crystal Y1, which no track passes under (RF-22). A* on a 0.1 mm lattice that starts on the first point,
moves in eight directions and pays for every turn; the last hop onto the end point is shorter than 0.08 mm and lies
inside that via.

usage: in3_route.py board.kicad_pcb"""
import heapq
import math
import sys

import numpy as np
import pcbnew

STEP = 0.1
CLEAR = 0.2 + 0.08          # copper clearance, and the slack that lets a shifted lattice use one obstacle raster
EDGE = 0.4
TURN = 0.6                  # cost of a 45-degree turn, in mm of track

b = pcbnew.LoadBoard(sys.argv[1])
outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline, False)
bb = outline.BBox()
X0, Y0 = bb.GetLeft() / 1e6, bb.GetTop() / 1e6
NX, NY = int(bb.GetWidth() / 1e6 / STEP) + 2, int(bb.GetHeight() / 1e6 / STEP) + 2
XS, YS = X0 + np.arange(NX) * STEP, Y0 + np.arange(NY) * STEP


def disc(mask, x, y, r):
    i0, i1 = max(0, int((x - r - X0) / STEP)), min(NX, int((x + r - X0) / STEP) + 2)
    j0, j1 = max(0, int((y - r - Y0) / STEP)), min(NY, int((y + r - Y0) / STEP) + 2)
    px, py = np.meshgrid(XS[i0:i1], YS[j0:j1])
    mask[j0:j1, i0:i1] |= (px - x) ** 2 + (py - y) ** 2 <= r * r


def capsule(mask, a, z, r):
    n = max(1, int(math.hypot(z[0] - a[0], z[1] - a[1]) / (STEP / 2)))
    for k in range(n + 1):
        disc(mask, a[0] + (z[0] - a[0]) * k / n, a[1] + (z[1] - a[1]) * k / n, r)


def poly(mask, p):
    q = p.BBox()
    for j in range(max(0, int((q.GetTop() / 1e6 - Y0) / STEP)), min(NY, int((q.GetBottom() / 1e6 - Y0) / STEP) + 2)):
        for i in range(max(0, int((q.GetLeft() / 1e6 - X0) / STEP)), min(NX, int((q.GetRight() / 1e6 - X0) / STEP) + 2)):
            if p.Contains(pcbnew.VECTOR2I(int(XS[i] * 1e6), int(YS[j] * 1e6))):
                mask[j, i] = True


inside = np.zeros((NY, NX), bool)
poly(inside, outline)
keep = inside.copy()
for _ in range(int(round(EDGE / STEP))):
    k = keep.copy()
    k[1:] &= keep[:-1]; k[:-1] &= keep[1:]; k[:, 1:] &= keep[:, :-1]; k[:, :-1] &= keep[:, 1:]
    keep = k
areas = np.zeros((NY, NX), bool)
for z in list(b.Zones()) + [z for f in b.GetFootprints() for z in f.Zones()]:
    if z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In3_Cu):
        poly(areas, z.Outline())
y1 = b.FindFootprintByReference("Y1").GetCourtyard(pcbnew.F_CrtYd).BBox()
areas[max(0, int((y1.GetTop() / 1e6 - 0.3 - Y0) / STEP)):int((y1.GetBottom() / 1e6 + 0.3 - Y0) / STEP) + 2,
      max(0, int((y1.GetLeft() / 1e6 - 0.3 - X0) / STEP)):int((y1.GetRight() / 1e6 + 0.3 - X0) / STEP) + 2] = True
# what goes through the board: (x, y, radius of its copper, net)
holes = [(t.GetPosition().x / 1e6, t.GetPosition().y / 1e6, t.GetWidth(pcbnew.F_Cu) / 2e6, t.GetNetname()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
for p in b.GetPads():
    if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
        q = p.GetBoundingBox()
        holes.append((p.GetPosition().x / 1e6, p.GetPosition().y / 1e6, max(q.GetWidth(), q.GetHeight()) / 2e6, p.GetNetname()))
routed = []                                     # (points, half width, net) of the paths found so far
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def route(netname, start, goal, width):
    half = width / 2
    blocked = ~keep | areas
    for x, y, r, n in holes:
        if n != netname:
            disc(blocked, x, y, r + CLEAR + half)
    for pts, h, n in routed:
        if n != netname:
            for a, z in zip(pts, pts[1:]):
                capsule(blocked, a, z, h + CLEAR + half)
    ox, oy = start                              # lattice node (i, j) is (ox + i * STEP, oy + j * STEP)

    def free(i, j):
        ci, cj = int(round((ox + i * STEP - X0) / STEP)), int(round((oy + j * STEP - Y0) / STEP))
        return 0 <= ci < NX and 0 <= cj < NY and not blocked[cj, ci]

    gi, gj = int(round((goal[0] - ox) / STEP)), int(round((goal[1] - oy) / STEP))
    if not free(0, 0) or not free(gi, gj):
        raise SystemExit(f"{netname}: an end is blocked: start {free(0, 0)}, goal {free(gi, gj)}")

    def h(i, j):
        dx, dy = abs(gi - i), abs(gj - j)
        return (max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)) * STEP

    best = {(0, 0, -1): 0.0}
    heap = [(h(0, 0), 0.0, 0, 0, -1)]
    came = {}
    while heap:
        f, g, i, j, d = heapq.heappop(heap)
        if (i, j) == (gi, gj):
            break
        if g > best.get((i, j, d), 1e9):
            continue
        for nd, (di, dj) in enumerate(DIRS):
            if d >= 0 and min((nd - d) % 8, (d - nd) % 8) > 1:
                continue                        # no turn sharper than 45 degrees
            ni, nj = i + di, j + dj
            if not free(ni, nj):
                continue
            ng = g + STEP * (math.sqrt(2) if di and dj else 1) + (TURN if d >= 0 and nd != d else 0)
            if ng < best.get((ni, nj, nd), 1e9):
                best[(ni, nj, nd)] = ng
                came[(ni, nj, nd)] = (i, j, d)
                heapq.heappush(heap, (ng + h(ni, nj), ng, ni, nj, nd))
    else:
        raise SystemExit(f"{netname}: no path from {start} to {goal}")
    node, nodes = (i, j, d), []
    while node in came:
        nodes.append(node)
        node = came[node]
    nodes.append(node)
    nodes.reverse()
    pts = [start]
    for a, z in zip(nodes, nodes[1:]):
        if z[2] != a[2] and a[2] != -1:
            pts.append((round(ox + a[0] * STEP, 4), round(oy + a[1] * STEP, 4)))
    last = (round(ox + gi * STEP, 4), round(oy + gj * STEP, 4))
    pts.append(last)
    if math.hypot(last[0] - goal[0], last[1] - goal[1]) > 1e-4:
        pts.append(goal)
    length = sum(math.hypot(z[0] - a[0], z[1] - a[1]) for a, z in zip(pts, pts[1:]))
    routed.append((pts, half, netname))
    print(f'    ("{netname}", {width}, {pts}),   # {length:.1f} mm')


def pad(ref, num):
    p = b.FindFootprintByReference(ref).FindPadByNumber(num).GetPosition()
    return (round(p.x / 1e6, 4), round(p.y / 1e6, 4))


JOBS = [("VDD_CN3", (149.5316, 117.04), (149.0916, 118.23), 0.25),      # C40's old plane via to CN3 pin 5's
        ("VDD_SPL", pad("JP3", "2"), (145.2216, 133.47), 0.25),
        ("VDD_EXP", pad("JP7", "2"), (120.6116, 126.7), 0.25),
        ("VDD_EXP", (120.6116, 126.7), (118.3216, 126.6718), 0.25),
        ("VDD_SHT", pad("JP2", "2"), (108.6216, 136.2), 0.25),
        ("VDD_GPS", (138.85, 60.95), (142.2, 68.9), 0.3),
        # EN_SW first goes west along the north side of the vias of JP6 and JP4: a way south of them would cut those
        # two off from U25's output vias on the VDD_SW pour
        ("/EN_SW", (155.8, 114.65), (150.0, 112.55), 0.2),
        ("/EN_SW", (150.0, 112.55), pad("R33", "1"), 0.2)]
only = sys.argv[2:]
print("IN3 = [")
for netname, start, goal, width in JOBS:
    if not only or netname in only:
        route(netname, start, goal, width)
print("]")
