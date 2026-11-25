"""Scratch: apply a floorplan moves file to a board copy and strip the routing (option C). usage: <KiCad python> apply_c.py BOARD moves.json"""
import json, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.FromMM
for m in json.load(open(sys.argv[2])):
    cx, cy = m["centre"]; tx, ty = m["to"]; q = m["q"]
    for r in m["refs"]:
        f = b.FindFootprintByReference(r)
        x, y = f.GetPosition().x / 1e6 - cx, f.GetPosition().y / 1e6 - cy
        for _ in range(q % 4):
            x, y = -y, x
        f.SetPosition(pcbnew.VECTOR2I(MM(tx + x), MM(ty + y)))
        f.SetOrientationDegrees((f.GetOrientationDegrees() - 90 * q) % 360)
n_t = 0
for t in list(b.GetTracks()):
    b.Delete(t); n_t += 1
keep = {"GND-GND", "GND-GND2"}
n_z = 0
for z in list(b.Zones()):
    if not z.GetIsRuleArea() and z.GetZoneName() not in keep:
        b.Delete(z); n_z += 1
pcbnew.SaveBoard(sys.argv[1], b)
print(f"moved per {sys.argv[2]}; deleted {n_t} tracks/vias and {n_z} copper zones (kept the GND planes and rule areas)")
