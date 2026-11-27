"""U18 pins 2 (MCU_RX) and 3 (MCU_TX) after the corner's new routes: the old pad stubs that the corner rip left (they lay
west of its box) go, and MCU_TX's last F.Cu piece from its via at (142.862, 62.690) runs on at 45 degrees and then west into
pin 3's centre (RT-10); pin 2's new track already ends at its centre. 0.17 mm from pin 2. usage: KPY u18_pins.py BOARD GROUP"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
grp = next((g for g in b.Groups() if g.GetName() == sys.argv[2]), None)
nm = lambda v: int(round(v * 1e6))
P = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
at = lambda p, q: abs(p.x - nm(q[0])) <= 2000 and abs(p.y - nm(q[1])) <= 2000
same = lambda t, a, c: (at(t.GetStart(), a) and at(t.GetEnd(), c)) or (at(t.GetStart(), c) and at(t.GetEnd(), a))
OUT = [("/MCU_RX", (141.764, 62.140), (141.502, 62.403)), ("/MCU_TX", (142.049, 63.502), (141.502, 63.502)),
       ("/MCU_TX", (141.552, 63.502), (141.502, 63.502)), ("/MCU_TX", (142.862, 62.690), (142.362, 63.190))]
kill = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and any(t.GetNetname() == n and same(t, a, c) for n, a, c in OUT)]
assert len(kill) == 4, len(kill)
for t in kill:
    b.Delete(t)
for a, c in (((142.862, 62.690), (142.050, 63.502)), ((142.050, 63.502), (141.502, 63.502))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(150000); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("/MCU_TX"))
    b.Add(t)
    if grp: grp.AddItem(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("U18.2/U18.3: 4 old stubs out; MCU_TX into pin 3's centre")
