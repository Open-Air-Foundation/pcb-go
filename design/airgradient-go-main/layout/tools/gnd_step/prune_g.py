"""Drop copied (group epaper) items that clash per DRC, then items whose chain reaches no pad of its net. Repeat.
usage: KPY prune.py BOARD"""
import sys, json, subprocess, math, collections
import pcbnew
path = sys.argv[1]
K = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
BAD = {"shorting_items", "tracks_crossing", "clearance", "hole_clearance", "hole_to_hole", "copper_edge_clearance", "items_not_allowed"}
mm = lambda v: v / 1e6
for rnd in range(6):
    subprocess.run([K, "pcb", "drc", "--format", "json", "--severity-all", "-o", "/tmp/_d.json" if False else path + ".drc.json", path], capture_output=True)
    j = json.load(open(path + ".drc.json"))
    b = pcbnew.LoadBoard(path)
    grp = next(g for g in b.Groups() if g.GetName() == __import__("os").environ.get("GROUP", "epaper"))
    mine = {str(i.m_Uuid.AsString()): i for i in grp.GetItems()}
    kill = set()
    for v in j["violations"]:
        if v["type"] not in BAD: continue
        ids = [i["uuid"] for i in v["items"]]
        hit = [u for u in ids if u in mine]
        if hit and len(hit) < len(ids):      # a copied item against existing copper
            kill.update(hit)
        elif len(hit) == len(ids) and len(hit) > 1:   # two copied items of different nets clash: drop both
            kill.update(hit)
    for u in kill: b.Delete(mine[u])
    # chains: drop copied items whose connected piece (copied copper of one net + pads) touches no pad
    grp = next(g for g in b.Groups() if g.GetName() == __import__("os").environ.get("GROUP", "epaper"))
    items = list(grp.GetItems())
    pads = collections.defaultdict(list)
    for p in b.GetPads(): pads[p.GetNetname()].append(p)
    def ends(t):
        if t.GetClass() == "PCB_VIA": return [t.GetPosition()]
        return [t.GetStart(), t.GetEnd()]
    parent = list(range(len(items)))
    def f(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, a in enumerate(items):
        for k, c in enumerate(items[:i]):
            if a.GetNetname() != c.GetNetname(): continue
            if any(c.HitTest(e, 1000) for e in ends(a)) or any(a.HitTest(e, 1000) for e in ends(c)):
                parent[f(i)] = f(k)
    touch = set()
    for i, a in enumerate(items):
        if any(p.HitTest(e) for p in pads[a.GetNetname()] for e in ends(a)): touch.add(f(i))
    dead = [a for i, a in enumerate(items) if f(i) not in touch]
    for a in dead: b.Delete(a)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b)
    print("round %d: clash %d, dangling chains %d items, left %d" % (rnd, len(kill), len(dead), len(items) - len(dead)))
    if not kill and not dead: break
