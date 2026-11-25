"""Write the replay data of the power-rails step: the group's tracks and vias, and the zones this step adds, at full
precision (nm).  usage: KPY dump_rails.py BOARD OUT.json"""
import sys, json
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
g = next(g for g in b.Groups() if g.GetName() == "power-rails")
out = {"tracks": [], "vias": [], "zones": []}
for i in g.GetItems():
    if i.GetClass() == "PCB_TRACK":
        out["tracks"].append({"net": i.GetNetname(), "layer": b.GetLayerName(i.GetLayer()), "a": [i.GetStart().x, i.GetStart().y],
                              "b": [i.GetEnd().x, i.GetEnd().y], "w": i.GetWidth()})
    elif i.GetClass() == "PCB_VIA":
        out["vias"].append({"net": i.GetNetname(), "at": [i.GetPosition().x, i.GetPosition().y], "size": i.GetWidth(pcbnew.F_Cu),
                            "drill": i.GetDrillValue()})
for z in b.Zones():
    if z.GetZoneName() not in ("3.3V", "VDD_SW", "3.3V-bridge", "sw-node-in3"):
        continue
    o = z.Outline()
    out["zones"].append({
        "name": z.GetZoneName(), "net": z.GetNetname(), "layer": b.GetLayerName(z.GetLayer()), "rule": bool(z.GetIsRuleArea()),
        "pts": [[o.COutline(0).CPoint(k).x, o.COutline(0).CPoint(k).y] for k in range(o.COutline(0).PointCount())],
        "prio": z.GetAssignedPriority(), "clearance": z.GetLocalClearance() or 0, "minw": z.GetMinThickness(),
        "padconn": int(z.GetPadConnection()), "tgap": z.GetThermalReliefGap(), "spoke": z.GetThermalReliefSpokeWidth(),
        "islands": int(z.GetIslandRemovalMode()), "minisl": z.GetMinIslandArea()})
json.dump(out, open(sys.argv[2], "w"), indent=0)
print("tracks %d, vias %d, zones %d" % (len(out["tracks"]), len(out["vias"]), len(out["zones"])))
