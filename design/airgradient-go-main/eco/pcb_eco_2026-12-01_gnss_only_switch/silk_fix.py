"""Silk after the ECO: the five jumpers keep their reference text where it stood before the 180-degree turn;
C65's and C68's labels leave the places R79 and D9 now take."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); MM = pcbnew.FromMM
KEEP = {"JP1": (157.45, 134.22, 0.0), "JP2": (108.895, 141.845, 0.0), "JP3": (142.05, 131.7, 90.0),
        "JP4": (145.1, 113.82, 90.0), "JP6": (159.6, 112.25, 0.0)}
for r, (x, y, a) in KEEP.items():
    t = b.FindFootprintByReference(r).Reference()
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); t.SetTextAngleDegrees(a)
for r, (x, y, a) in {"C65": tuple(map(float, sys.argv[2].split(','))), "C68": tuple(map(float, sys.argv[3].split(',')))}.items():
    t = b.FindFootprintByReference(r).Reference()
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); t.SetTextAngleDegrees(a)
    print(r, "text size", t.GetTextSize().x / 1e6, t.GetTextSize().y / 1e6)
pcbnew.SaveBoard(sys.argv[1], b)
