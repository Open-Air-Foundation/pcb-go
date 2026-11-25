"""Bend and junction check (RT-01, RT-02) over the given nets. usage: KPY bends_grp.py BOARD"""
import sys
sys.path.insert(0, "/Users/formylife/.claude/skills/pcb-design/scripts")
import pcbnew, route_geom as rg
rg.TOL = 0.02
NETS = {"/SCLK", "/MISO", "/MOSI", "/NAND CS", "/ePaper CS", "/ePaper D{slash}C", "/ePaper BUSY", "/ePaper RES", "/ePaper SCLK", "/ePaper MOSI", "/SDA", "/SCL"}
b = pcbnew.LoadBoard(sys.argv[1])
segs = [s for s in rg.segments(b) if s.net in NETS]
nodes = rg.nodes(segs, rg.Anchors(b))
n = 0
for nd, a in rg.corners(nodes):
    if a < 134: print("corner %.0f %-16s %s (%.3f,%.3f)" % (a, nd.net, b.GetLayerName(nd.layer), *nd.at)); n += 1
for nd in rg.junctions(nodes):
    m = rg.min_branch_angle(nd)
    if m < 89: print("junction min %.0f %-16s %s (%.3f,%.3f)" % (m, nd.net, b.GetLayerName(nd.layer), *nd.at)); n += 1
mid = sum(1 for nd in nodes if nd.mid)
print("bends/acute junctions:", n, "| ends on the middle of a track:", mid)
