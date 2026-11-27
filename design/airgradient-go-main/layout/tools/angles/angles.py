"""Whole-board angle check, read-only: what the bend check (corners at free nodes) does not see.
usage: <KiCad python> angles.py BOARD.kicad_pcb [--list]
  corner   two pieces meeting at a free node turn more than 45 degrees (interior angle < 134.5)
  off-grid a piece >= 0.01 mm whose direction is > 0.5 degrees off the 45-degree grid, not wholly inside a pad of its
           net; 'visible' when its part outside its own vias and pads strays >= 0.01 mm sideways, else 'hidden'
  chamfer  a 45-degree cut shorter than the track width between two runs that turn >= 90 degrees in all
           (it reads as a square corner)
  pad end  a track that ends inside a pad of its net more than 0.01 mm off the pad's centre (house rule RT-10, 2026-11-26;
           0.01 mm: the router grid leaves ends up to 0.007 mm off, a jog that short is junk)
  pad bend two pieces meeting inside a pad, off its centre, turning more than 45 degrees (a jog to the centre turns <= 45)
Arcs are listed and not judged (USB_D+ carries a tuning pattern)."""
import math
import sys

import geom

b = geom.Board(sys.argv[1])
rows = {"corner": [], "off-grid visible": [], "off-grid hidden": [], "chamfer": [], "pad end": [], "pad bend": []}
for n in b.nodes():
    if not n.anchored and len(n.dirs) == 2 and not n.mid:
        a = geom.angle(*n.dirs)
        if a < 134.5:
            rows["corner"].append("%.0f deg  %-20s %-5s (%.3f, %.3f)" % (a, n.net, b.lname(n.layer), *n.at))
for s in b.segs:
    off = geom.off_grid(s.a, s.b)
    if s.length < 0.01 or off <= 0.5 or b.in_pad_whole(s):
        continue
    side = b.visible_length(s) * math.sin(math.radians(off))
    rows["off-grid visible" if side >= 0.01 else "off-grid hidden"].append(
        "%4.1f deg, strays %.3f mm  %-20s %-5s (%.3f, %.3f)-(%.3f, %.3f) %.2f mm [%s]" % (off, side, s.net, b.lname(s.layer), *s.a, *s.b, s.length, s.group))
for s, turn in b.short_chamfers():
    rows["chamfer"].append("%.3f mm (width %.2f), runs at %.0f  %-20s %-5s (%.3f, %.3f) [%s]" % (s.length, s.w, turn, s.net, b.lname(s.layer), *s.a, s.group))
for n in b.node_at.values():
    if len(n.segs) != 1 or n.mid:
        continue
    for p in b.pads_by[(n.net, n.layer)]:
        if p.GetEffectivePolygon(n.layer).Contains(geom.V(n.at)):
            c = (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6)
            if math.dist(c, n.at) > 0.01:
                rows["pad end"].append("%.3f mm off  %-20s %-5s %s.%s (%.3f, %.3f) [%s]" % (math.dist(c, n.at), n.net, b.lname(n.layer),
                                       p.GetParentFootprint().GetReference(), p.GetNumber(), *n.at, n.segs[0].group))
            break
for n in b.node_at.values():
    if len(n.segs) != 2 or n.mid or not n.anchored or geom.angle(*n.dirs) >= 134.5:
        continue
    for p in b.pads_by[(n.net, n.layer)]:
        if p.GetEffectivePolygon(n.layer).Contains(geom.V(n.at)):
            if math.dist((p.GetPosition().x / 1e6, p.GetPosition().y / 1e6), n.at) > 0.01:
                rows["pad bend"].append("%.0f deg  %-20s %-5s %s.%s (%.3f, %.3f) [%s]" % (geom.angle(*n.dirs), n.net, b.lname(n.layer),
                                        p.GetParentFootprint().GetReference(), p.GetNumber(), *n.at, n.segs[0].group))
            break
for k, v in rows.items():
    print("%-17s %d" % (k, len(v)))
    if "--list" in sys.argv:
        for r in v:
            print("    " + r)
print("arcs (not judged): %d; tracks %d" % (len(b.arcs), len(b.segs)))
sys.exit(1 if any(rows.values()) else 0)
