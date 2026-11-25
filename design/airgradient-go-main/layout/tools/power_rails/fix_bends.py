"""Two corners the router's landings left (RT-01): U17 pins 14 and 15 (both VDD_EXP) joined pad centre to pad centre
instead of the loop outside them; JP3.1's lead to its VDD_SW via as a 45-degree leg plus the via's horizontal.
usage: KPY fix_bends.py BOARD"""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); mm = lambda v: v / 1e6
V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
R = lambda v: (round(mm(v.x), 4), round(mm(v.y), 4))
grp = next(g for g in b.Groups() if g.GetName() == "power-rails")


def find(net, a, c):
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net and {R(t.GetStart()), R(t.GetEnd())} == {a, c}:
            return t
    raise SystemExit("not found: %s %s %s" % (net, a, c))


def add(net, a, c, w):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(nm(w)); t.SetLayer(pcbnew.F_Cu)
    t.SetNet(b.FindNet(net)); t.SetLocked(True); b.Add(t); grp.AddItem(t)


for a, c in (((112.2625, 97.265), (111.862, 97.34)), ((111.862, 97.34), (111.862, 97.59)), ((111.862, 97.59), (112.2625, 97.765))):
    b.Delete(find("VDD_EXP", a, c))
add("VDD_EXP", (112.2625, 97.265), (112.2625, 97.765), 0.2)
w = find("VDD_SW", (155.795, 123.495), (155.462, 122.99)).GetWidth()
b.Delete(find("VDD_SW", (155.795, 123.495), (155.462, 122.99)))
b.Delete(find("VDD_SW", (155.462, 122.99), (155.112, 122.99)))
add("VDD_SW", (155.795, 123.495), (155.29, 122.99), mm(w))
add("VDD_SW", (155.29, 122.99), (155.112, 122.99), mm(w))
# the routed board's VDD_SHT lead from JP2.2 north through the tab's neck went to JP2 between the buttons; JP2 stands on
# the tab now and its node is whole there (JP2.2, C39, U12): the lead is dead. rails_cleanup.py misses its last two
# pieces, as the 0.11 mm one ends inside the copper of the next.
for a, c in (((108.6216, 137.225), (108.7016, 137.305)), ((108.7016, 137.305), (108.7016, 142.99))):
    b.Delete(find("VDD_SHT", a, c))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("fixed 2 corners, removed the dead VDD_SHT lead")
