"""GND pads not joined to the In1/In4 planes (KiCad's own connectivity), grouped by part.  usage: KPY gnd_open.py BOARD [OUT.json]"""
import sys, json
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); b.BuildConnectivity(); c = b.GetConnectivity()
mm = lambda v: round(v / 1e6, 3)
planes = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and (z.IsOnLayer(pcbnew.In1_Cu) or z.IsOnLayer(pcbnew.In4_Cu))]
pu = set(z.m_Uuid.AsString() for z in planes)
out = []
for p in b.GetPads():
    if p.GetNetname() != "GND": continue
    con = c.GetConnectedItems(p)
    if any(x.m_Uuid.AsString() in pu for x in con): continue
    f = p.GetParentFootprint()
    out.append({"pad": "%s.%s" % (f.GetReference(), p.GetNumber()), "ref": f.GetReference(), "value": f.GetValue(), "fp": f.GetFPIDAsString().split(":")[-1],
                "x": mm(p.GetPosition().x), "y": mm(p.GetPosition().y), "w": mm(p.GetSize().x), "h": mm(p.GetSize().y), "side": "B" if f.IsFlipped() else "F",
                "pth": p.GetDrillSize().x > 0, "dnp": f.IsDNP(), "joined": len(con)})
print("planes:", [(z.GetZoneName(), [b.GetLayerName(l) for l in z.GetLayerSet().Seq()]) for z in planes])
print("GND pads off the planes: %d, on %d parts" % (len(out), len(set(o["ref"] for o in out))))
if len(sys.argv) > 2: json.dump(out, open(sys.argv[2], "w"), indent=0)
