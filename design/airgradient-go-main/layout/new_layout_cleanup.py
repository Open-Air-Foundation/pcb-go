#!/usr/bin/env python3
"""Last step of the new layout's routing: take out the carried copper that leads nowhere (2026-11-20).

new_layout_copper.py keeps a via at the end of a run that still hangs on a pad, so that new_layout_join.py can
join it to its net. Where the net was closed another way, that via and its run are a dead end. KiCad's DRC names
them (via_dangling, track_dangling); they are deleted, and the check repeats until it names none. Only copper of
the groups 'carry:v3-reroute' and 'route:joins*' is deleted, and the free end of a lane that route.json draws for
the joins to land on (LANES): where the join landed further along, the end beyond it goes. Any other hand route in
a finding is reported and stays.

usage: <KiCad's python> new_layout_cleanup.py BOARD DRC_DIR     (DRC_DIR: a copy of the project folder with the two
dangling checks switched on, which the project itself ignores)
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pcbnew

KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
LANES = ("route:rail-east", "route:u9-feed", "route:prtrg", "route:sensor-rail")


def tails(board) -> int:
    """A join that lands just short of the end of a lane leaves a tail there, shorter than the track is wide: no
    dead end for DRC, but a wedge between two tracks. The track is cut back to where the join landed; a piece that
    is such a tail as a whole (a track split at the join) is deleted. Only joins and lanes: the copper of v3-reroute
    has ends that meet a few micrometres apart, which this test would take for free ends."""
    mine = [it for g in board.Groups() if g.GetName().startswith("route:joins") or g.GetName() in LANES
            for it in g.GetItems() if it.GetClass() == "PCB_TRACK"]
    by_net = {}
    for t in board.GetTracks():
        by_net.setdefault(t.GetNetCode(), []).append(t)
    pads = {}
    for f in board.GetFootprints():
        for p in f.Pads():
            pads.setdefault(p.GetNetCode(), []).append(p)

    def at(p, q, tol=2000):
        return abs(p.x - q.x) <= tol and abs(p.y - q.y) <= tol

    uid = {}                # two Python objects can stand for one track: tracks are told apart by their KIID
    for ts in by_net.values():
        for t in ts:
            uid[id(t)] = t.m_Uuid.AsString()
    dead, dead_ids, n = [], set(), 0         # deleted after the loop: the lists above hold these objects
    for t in mine:
        layer, me = t.GetLayer(), t.m_Uuid.AsString()
        if me in dead_ids:
            continue
        others = [o for o in by_net[t.GetNetCode()] if uid[id(o)] != me and uid[id(o)] not in dead_ids]
        for free, far, move in ((t.GetStart(), t.GetEnd(), t.SetStart), (t.GetEnd(), t.GetStart(), t.SetEnd)):
            held = any((o.GetClass() == "PCB_VIA" and at(o.GetPosition(), free, o.GetWidth(layer) // 2))
                       or (o.GetClass() != "PCB_VIA" and o.GetLayer() == layer and (at(o.GetStart(), free) or at(o.GetEnd(), free)))
                       for o in others) or any(p.IsOnLayer(layer) and p.HitTest(free) for p in pads.get(t.GetNetCode(), []))
            if held:
                continue
            length = ((far.x - free.x) ** 2 + (far.y - free.y) ** 2) ** 0.5
            if length < t.GetWidth():
                dead.append(t)
                dead_ids.add(me)
                n += 1
                break
            best = None
            for o in others:
                if o.GetClass() == "PCB_VIA" or o.GetLayer() != layer:
                    continue
                for q in (o.GetStart(), o.GetEnd()):
                    along = ((q.x - free.x) * (far.x - free.x) + (q.y - free.y) * (far.y - free.y)) / length
                    off = abs((q.x - free.x) * (far.y - free.y) - (q.y - free.y) * (far.x - free.x)) / length
                    if off < 2000 and 2000 < along <= t.GetWidth() and along < length - 2000 and (best is None or along < best[0]):
                        best = (along, q)
            if best:
                move(pcbnew.VECTOR2I(best[1].x, best[1].y))
                n += 1
                break
    for t in dead:
        board.Delete(t)
    return n


def main() -> int:
    board_path, drc_dir = Path(sys.argv[1]), Path(sys.argv[2])
    board = pcbnew.LoadBoard(str(board_path))
    cut = tails(board)
    if cut:
        pcbnew.SaveBoard(str(board_path), board)
        print(f"cleanup: {cut} tails past a join cut back")
    total = 0
    for rnd in range(60):
        work = drc_dir / board_path.name
        shutil.copy(board_path, work)
        report = drc_dir / "cleanup_drc.json"
        subprocess.run([KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(report), str(work)],
                       capture_output=True, text=True)
        named = {i["uuid"]: i["description"] for v in json.loads(report.read_text())["violations"]
                 if v["type"] in ("via_dangling", "track_dangling") for i in v["items"]}
        if not named:
            print(f"cleanup: {total} dead-end tracks and vias deleted, none left")
            return 0
        board = pcbnew.LoadBoard(str(board_path))
        mine = {it.m_Uuid.AsString(): it for g in board.Groups()
                if g.GetName() == "carry:v3-reroute" or g.GetName().startswith("route:joins") or g.GetName() in LANES
                for it in g.GetItems()}
        gone = [mine[u] for u in named if u in mine]
        if not gone:
            for u, d in named.items():
                print(f"cleanup: a hand route leads nowhere and stays: {d}")
            print(f"cleanup: {total} dead-end tracks and vias deleted")
            return 1
        for it in gone:
            if not (it.GetClass() == "PCB_TRACK" and it.GetParentGroup().GetName() in LANES and trim(board, it)):
                board.Delete(it)
        total += len(gone)
        pcbnew.SaveBoard(str(board_path), board)
    return 1


def trim(board, track) -> bool:
    """A lane with a free end: cut it back to the last point where its net lands on it. False if nothing lands on it
    between its ends (the whole piece is a dead end)."""
    net, layer = track.GetNetCode(), track.GetLayer()
    a, b = track.GetStart(), track.GetEnd()
    touch = []      # points of the net's other copper on this layer (track ends, vias, pads)
    for t in board.GetTracks():
        if t.GetNetCode() != net or t.m_Uuid == track.m_Uuid:
            continue
        if t.GetClass() == "PCB_VIA":
            touch.append(t.GetPosition())
        elif t.GetLayer() == layer:
            touch += [t.GetStart(), t.GetEnd()]
    for f in board.GetFootprints():
        touch += [p.GetPosition() for p in f.Pads() if p.GetNetCode() == net and p.IsOnLayer(layer)]
    length = ((b.x - a.x) ** 2 + (b.y - a.y) ** 2) ** 0.5
    if not length:
        return False
    on = []         # distance from a of every such point that lies on the track
    for p in touch:
        along = ((p.x - a.x) * (b.x - a.x) + (p.y - a.y) * (b.y - a.y)) / length
        off = abs((p.x - a.x) * (b.y - a.y) - (p.y - a.y) * (b.x - a.x)) / length
        if off < 2000 and -2000 < along < length + 2000:        # 2 um
            on.append(min(max(along, 0.0), length))
    if len(on) < 2 or max(on) - min(on) < 2000:
        return False
    lo, hi = min(on) / length, max(on) / length
    track.SetStart(pcbnew.VECTOR2I(int(round(a.x + (b.x - a.x) * lo)), int(round(a.y + (b.y - a.y) * lo))))
    track.SetEnd(pcbnew.VECTOR2I(int(round(a.x + (b.x - a.x) * hi)), int(round(a.y + (b.y - a.y) * hi))))
    return True


if __name__ == "__main__":
    sys.exit(main())
