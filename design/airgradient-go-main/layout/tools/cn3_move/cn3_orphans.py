"""After CN3/JP6 left the top-left corner: the VDD_SW link of the e-paper step (In3 y 69.99 - F.Cu over FPC1 - In3 y 67.49,
two 0.3/0.15 vias) fed only JP6.1 through the In3 pour north-west of the cell cut-out, which now holds no pad: it goes.
The 0.05 mm SDA piece left inside CN2's via (113.4, 65.44) on In3 goes. C30's reference moves west of C30 (it lay on
CN3 pin 5). usage: KPY cn3_orphans.py BOARD"""
import sys, json
from pathlib import Path
import pcbnew
path = sys.argv[1]; b = pcbnew.LoadBoard(path)
nm = lambda v: int(round(v * 1e6)); V = lambda x, y: pcbnew.VECTOR2I(nm(x), nm(y))
def key(t):
    if t.GetClass() == "PCB_VIA":
        return ["V", t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()]
    return ["T", t.GetNetname(), b.GetLayerName(t.GetLayer()), [t.GetStart().x, t.GetStart().y], [t.GetEnd().x, t.GetEnd().y], t.GetWidth()]
have = {json.dumps(key(t)): t for t in b.GetTracks()}
gone = json.loads((Path(__file__).parent / "vddsw_link.json").read_text())
gone.append(["T", "/SDA", "SW", [113349959, 65450008], [113399959, 65440008], 200000])
n = 0
for k in gone:
    t = have.get(json.dumps(k))
    if t is None:   # coordinates of hand-made pieces carry the board's -41/+8 nm offset
        cand = [o for kk, o in have.items() if json.loads(kk)[:3] == k[:3]]
        print("not exact:", k[:3], len(cand)); continue
    b.Delete(t); n += 1
f = b.FindFootprintByReference("C30"); t = f.Reference(); t.SetPosition(V(153.45, 116.84)); t.SetTextAngle(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(path, b); print("removed %d of %d" % (n, len(gone)))
