"""Scratch: put single parts at planned side/rotation/position, then refill the zones. usage: <KiCad python> apply_small.py BOARD moves_small.json"""
import json, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.FromMM
for m in json.load(open(sys.argv[2])):
    f = b.FindFootprintByReference(m["ref"])
    if (m["side"] == "B") != f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(m["rot"])
    f.SetPosition(pcbnew.VECTOR2I(MM(m["at"][0]), MM(m["at"][1])))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("placed", [m["ref"] for m in json.load(open(sys.argv[2]))], "; zones refilled:", [z.GetZoneName() for z in b.Zones() if not z.GetIsRuleArea()])
