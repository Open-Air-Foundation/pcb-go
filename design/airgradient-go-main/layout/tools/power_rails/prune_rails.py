"""Drop items of a group that clash per DRC, then items whose chain (the group's copper of one net) touches no pad of
its net. Repeat until stable.  usage: KPY prune_rails.py BOARD [GROUP]"""
import sys, json, subprocess, collections
import pcbnew

path = sys.argv[1]
G = sys.argv[2] if len(sys.argv) > 2 else "power-rails"
K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
BAD = {"shorting_items", "tracks_crossing", "clearance", "hole_clearance", "hole_to_hole", "copper_edge_clearance",
       "items_not_allowed", "annular_width", "via_diameter"}
for rnd in range(8):
    subprocess.run([K, "pcb", "drc", "--format", "json", "--severity-all", "-o", path + ".drc.json", path], capture_output=True)
    j = json.load(open(path + ".drc.json"))
    b = pcbnew.LoadBoard(path)
    grp = next(g for g in b.Groups() if g.GetName() == G)
    mine = {str(i.m_Uuid.AsString()): i for i in grp.GetItems()}
    kill = set()
    for v in j["violations"]:
        if v["type"] not in BAD:
            continue
        ids = [i["uuid"] for i in v["items"]]
        hit = [u for u in ids if u in mine]
        if hit:
            kill.update(hit)
    for u in kill:
        b.Delete(mine[u])
    grp = next(g for g in b.Groups() if g.GetName() == G)
    items = list(grp.GetItems())
    pads = collections.defaultdict(list)
    for p in b.GetPads():
        pads[p.GetNetname()].append(p)
    ends = lambda t: [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
    parent = list(range(len(items)))

    def f(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, a in enumerate(items):
        for k in range(i):
            c = items[k]
            if a.GetNetname() != c.GetNetname():
                continue
            if any(c.HitTest(e, 1000) for e in ends(a)) or any(a.HitTest(e, 1000) for e in ends(c)):
                parent[f(i)] = f(k)
    touch = set()
    for i, a in enumerate(items):
        if any(p.HitTest(e) for p in pads[a.GetNetname()] for e in ends(a)):
            touch.add(f(i))
    dead = [a for i, a in enumerate(items) if f(i) not in touch]
    for a in dead:
        b.Delete(a)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
    print("round %d: clash %d, dead chains %d items, left %d" % (rnd, len(kill), len(dead), len(items) - len(dead)))
    if not kill and not dead:
        break
