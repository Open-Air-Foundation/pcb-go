"""PCB ECO 2026-11-24 on the GO main board 3.0 (layout step 14): the board follows the schematic of R-V3-47 (memory module, option B).

usage: <KiCad python> pcb_eco_2026-11-24_memory_module.py PCB/airgradient-go-main/airgradient-go-main.kicad_pcb
       (KiCad closed; needs pcb_import.py of the pcb-design skill, outside this repository)

1. The 16 footprints that left the schematic are deleted: U1, C15, C19, R2, R14 (now on the module), U2, C14, C18,
   TF1, R50 to R53, R55 to R57. Copper that ends on one of their pads is reported, not deleted.
2. pcb_import.py brings the board to the schematic: U26 (GO_Memory_Module_Land) is added; R3, R54, R58, C71, C42 are
   matched by reference, take their new symbol paths and nets (SD_DAT2, SD_DAT1) and R3 becomes not fitted.
3. U26 goes where TF1 stood, same position and rotation: its pads are TF1's. Its reference is hidden on the silk,
   as TF1's was (the module covers the land).
4. U26 has a real courtyard (TF1 had none): JP4 (no copper yet) moves 0.55 mm north off it; C50's label moves
   beside C50, off U26's top line.
5. The parts for a microSD socket (not fitted) go on the bottom, right behind the pad row, between the SPS30 and U21,
   C71 (0.1 uF) and C42 (1 uF) lying one above the other, +3.3V pads west toward pad 4 (VDD), both within GEN-01's
   2 mm of it in the plane; R54 (DAT2) and R3 (NAND CS) standing beside them, signal pads south, where the pads'
   vias will stand. Labels hidden on the silk (kept on the fab layer): no room for them. R58 (DAT1) stays south of pad 8 on the top.
"""
import subprocess
import sys
from pathlib import Path

import pcbnew

SKILL = Path.home() / ".claude/skills/pcb-design/scripts"
GONE = ["U1", "C15", "C19", "R2", "R14", "U2", "C14", "C18", "TF1",
        "R50", "R51", "R52", "R53", "R55", "R56", "R57"]
TF1_POSE = (145.32, 123.79, 0.0)

board_path = Path(sys.argv[1])
sch_path = board_path.with_suffix(".kicad_sch")
b = pcbnew.LoadBoard(str(board_path))

tf1 = b.FindFootprintByReference("TF1")
if tf1 is None:
    sys.exit("TF1 not on the board: already applied?")
pos, rot = tf1.GetPosition(), tf1.GetOrientation()
off = abs(pos.x / 1e6 - TF1_POSE[0]) > 0.01 or abs(pos.y / 1e6 - TF1_POSE[1]) > 0.01
if off or tf1.GetOrientationDegrees() != TF1_POSE[2] or tf1.IsFlipped():
    sys.exit(f"TF1 is not at {TF1_POSE} on the top side")

pads = [p for r in GONE for p in b.FindFootprintByReference(r).Pads()]
for t in b.GetTracks():
    ends = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
    for p in pads:
        if any(p.HitTest(e) for e in ends) and p.IsOnLayer(t.GetLayer() if t.GetClass() != "PCB_VIA" else pcbnew.F_Cu):
            print(f"  copper on {p.GetParentFootprint().GetReference()}.{p.GetNumber()}: {t.GetClass()} {t.GetNetname()}")
for r in GONE:
    b.Delete(b.FindFootprintByReference(r))
pcbnew.SaveBoard(str(board_path), b)
print(f"deleted {len(GONE)} footprints: {', '.join(GONE)}")

kpy = sys.executable
r = subprocess.run([kpy, str(SKILL / "pcb_import.py"), str(sch_path), str(board_path)], capture_output=True, text=True)
print("\n".join(ln for ln in (r.stdout + r.stderr).splitlines() if "wxApp" not in ln and "Debug" not in ln))
if r.returncode:
    sys.exit("pcb_import reported problems")

b = pcbnew.LoadBoard(str(board_path))
u26 = b.FindFootprintByReference("U26")
u26.SetPosition(pos)
u26.SetOrientation(rot)
u26.Reference().SetVisible(False)

MM = pcbnew.FromMM
jp4 = b.FindFootprintByReference("JP4")
jp4.Move(pcbnew.VECTOR2I(0, MM(-0.55)))
c50 = b.FindFootprintByReference("C50")
ref = c50.Reference()
ref.SetTextAngleDegrees(90)
ref.SetPosition(pcbnew.VECTOR2I(MM(147.33), c50.GetPosition().y))

PLACE = (   # ref, x, y, pad, toward: that pad faces west (caps: +3.3V toward pad 4) or south (resistors: signal)
    ("C71", 148.13, 124.45, "1", "west"), ("C42", 148.13, 125.60, "1", "west"),
    ("R54", 149.85, 125.0, "2", "south"), ("R3", 151.13, 125.0, "2", "south"))
for name, x, y, pad_no, toward in PLACE:
    fp = b.FindFootprintByReference(name)
    if not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    for deg in ((0, 180) if toward == "west" else (90, 270)):
        fp.SetOrientationDegrees(deg)
        at = next(p for p in fp.Pads() if p.GetNumber() == pad_no).GetPosition()
        if (at.x < MM(x)) if toward == "west" else (at.y > MM(y)):
            break
    fp.Reference().SetVisible(False)
    print(f"{name} on the bottom at ({x}, {y}), rotation {deg}")
pcbnew.SaveBoard(str(board_path), b)
print(f"U26 at TF1's place ({pos.x / 1e6}, {pos.y / 1e6}), rotation {rot.AsDegrees()}")
