"""Schematic ECO 2026-11-27 (R-V3-61): five blocks leave the main sheet for sub-sheets; the main sheet is A2 again.
Tanapat: "แยกเป็น hierarchacal sheet ได้ไหม". A first version made every frame a sheet; he: "ไม่เอาไม่ใช่ทุกอันแต่เป็นบาง part
ที่ไม่จำเป็นต้องอยู่ใน sheet หลักเท่านั้น", and of the frames put to him he chose Display, GNSS, LED driver and LEDs,
Sensors and connectors, CO sensor AFE. Power, MCU, IO expander, watchdog and buzzer, memory module stay.
usage: python3 sch_eco_2026-11-27_hierarchy.py      (once, from anywhere; schematic and board closed in KiCad;
       after sch_eco_2026-11-27_page_layout.py, whose frames it works on)
Two steps on PCB/airgradient-go-main, in place:
1. sch_split_sheets.py with sch_sheets_2026-11-27.json: display, gnss, leds, sensors, co (.kicad_sch) get the
   contents of their frames as they stood, with a port column at the left of each page; the root keeps the rest
   and gets a box per sheet (18 pins in all, a label on each). On the board 73 footprints are linked to their
   sheets and the 52 nets that live inside one of the five sheets take its name in front (/LED_1_R becomes
   /LEDs/LED_1_R; list: net_renames_2026-11-27.csv). No copper moves.
2. sch_page_layout.py with sch_page_layout_main_2026-11-27.json: the eleven frames that stay and a frame
   SUB-SHEETS with the five boxes, on A2, the title block's corner kept free.
The script stops unless the nets are the same pin for pin as before. Checks made after it: intake.md step 69.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KC = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
here = Path(__file__).resolve().parent
proj = here.parents[2] / "PCB" / "airgradient-go-main"
sch, pcb = proj / "airgradient-go-main.kicad_sch", proj / "airgradient-go-main.kicad_pcb"
for f in (sch, pcb):
    assert not (proj / ("~" + f.name + ".lck")).exists(), "close %s in KiCad first" % f.name
assert '(paper "A1")' in sch.read_text() and "(sheet\n" not in sch.read_text(), "not the one-sheet A1 schematic: already done?"


def pin_sets():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([KC, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", tmp + "/n.net", str(sch)], check=True, capture_output=True)
        text = Path(tmp + "/n.net").read_text()
    return {frozenset(re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk)) for blk in text.split("\n\t\t(net\n")[1:]}


before = pin_sets()
run = lambda *args: subprocess.run([sys.executable, *map(str, args)], check=True)
run(here / "sch_split_sheets.py", sch, here / "sch_sheets_2026-11-27.json", proj, pcb, pcb, here / "net_renames_2026-11-27.csv")
run(here / "sch_page_layout.py", sch, here / "sch_page_layout_main_2026-11-27.json", sch)
assert pin_sets() == before, "a connection changed"
print("nets the same, pin for pin: %d" % len(before))
