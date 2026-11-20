"""Schematic ECO 2026-11-18 (R-V3-36, R-V3-37): the 32 kHz crystal comes back on U4 IO0 and IO1.
IO0 and IO1 are the only pads with XTAL_32K_P/N, so the two signals on them move, and one of those needs
another LP GPIO: EXP_INT wakes the chip from deep sleep. It takes IO6; ePaper CS, which had IO6, goes to the
free IO15, and ePaper D/C goes from IO0 to the free IO26.
Six labels change name. R37 (the unfitted strap resistor of pad 34) stays on its pad, so its label follows
the pad's net. Y1 and its load capacitors come from blocks/rtc32k.json, the INT LINE note from
blocks/int_lines.json. R61, R39, R40, U17 and FPC1 hang on their nets by label and stay as drawn.
Text-level edit, run once with the schematic closed in KiCad."""
import sys

path = sys.argv[1]
t = open(path).read()
DC, CS, INT = "ePaper D{slash}C", "ePaper CS", "EXP_INT"
# old name, new name, where the label sits, the wire from it to the pin
RENAME = [(DC, "XTAL_32K_P", "(at 115.57 63.5 0)", "(xy 115.57 63.5) (xy 133.35 63.5)"),      # U4 pin 16, IO0
          (INT, "XTAL_32K_N", "(at 115.57 66.04 0)", "(xy 115.57 66.04) (xy 133.35 66.04)"),  # U4 pin 17, IO1
          (CS, INT, "(at 120.65 78.74 0)", "(xy 120.65 78.74) (xy 133.35 78.74)"),            # U4 pin 10, IO6
          ("IO15", CS, "(at 176.53 76.2 180)", "(xy 163.83 76.2) (xy 176.53 76.2)"),          # U4 pin 26, IO15
          ("IO26", DC, "(at 176.53 86.36 180)", "(xy 163.83 86.36) (xy 176.53 86.36)")]       # U4 pin 34, IO26


def label(name, at):
    return f'\t(label "{name}"\n\t\t{at}\n'


# R37 pin 1, in the pull-up row: the longer name would run into R38's label EN_PM1 beside it, so the wire
# and the label end 2.54 mm lower
R37 = [(label("IO26", "(at 213.36 44.45 0)"), label(DC, "(at 213.36 46.99 0)")),
       ("(xy 213.36 40.64) (xy 213.36 44.45)", "(xy 213.36 40.64) (xy 213.36 46.99)")]

edits = [(label(old, at), label(new, at)) for old, new, at, _ in RENAME] + R37
if all(new in t for _, new in edits):
    sys.exit("already applied")
for old, _, at, wire in RENAME:
    if t.count(wire) != 1:
        sys.exit(f"wire of label {old} {at} not found")
for old, _ in edits:
    if t.count(old) != 1:
        sys.exit(f"not found exactly once: {old!r}")
for old, new in edits:
    t = t.replace(old, new)
open(path, "w").write(t)
print("ok")
