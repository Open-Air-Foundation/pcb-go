"""Schematic ECO 2026-11-25 (R-V3-52): `EN_SW` from U4 IO27 to U17 P6, R33 100K -> 1M, IO27 to U17 ~RESET (Tanapat:
"ย้าย EN_SW มาไว้ที่ U17 แล้วเปลี่ยน R1M"; then, asked about the lock-out, "U17 P6 + reset").
Why: in deep sleep only the LP core runs and it reaches LP GPIO 0-6 only; U17 sits on the LP I2C bus (IO2/IO3), so the LP
core can switch VDD_SW. U17's ports are inputs after power-up and after reset (SCPS192E: registers to default), so R33
keeps the switch on, as before. R33 1M: 3.3 uA instead of 33 uA while VDD_SW is off; high level 3.31 V - 1 uA (TCA6408A
P-port IIH max) x 1M = 2.31 V > 1.3 V (TPS27081A Equation 5 with R77). The freed IO27 drives U17 ~RESET (R60 stays): if
the unpowered VDD_SW parts hold the shared bus while the rail is off, nothing could reach U17 to turn it on again; a pulse
on IO27 puts U17's ports back to inputs and R33 turns VDD_SW on. IO27 still reads high at reset (internal pull-up, R60).
Edits: R33's Value, Datasheet, Description, LCSC Part (as R42: RC0402FR-071ML, C138033); the label at U4 IO27 EN_SW ->
EXP_RST; U17 P6's no-connect replaced by a wire and an EN_SW label (as P5/P7 are drawn); an EXP_RST label on the wire
from R60 to U17 ~RESET; the load switch note.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys
import uuid

path = sys.argv[1]
t = open(path).read()
if '(label "EXP_RST"' in t:
    sys.exit("already applied")


def block(ref):
    i = t.find('(property "Reference" "%s"' % ref)
    assert i > 0 and t.find('(property "Reference" "%s"' % ref, i + 1) < 0, ref
    s = t.rfind("\n\t(symbol\n", 0, i) + 1
    depth = 0
    for k in range(s, len(t)):
        if t[k] == "(":
            depth += 1
        elif t[k] == ")":
            depth -= 1
            if depth == 0:
                return s, k + 1
    raise ValueError(ref)


# R33 100K -> 1M
s, e = block("R33")
b = t[s:e]
for old, new in (('(property "Value" "100K"', '(property "Value" "1M"'),
                 ('"https://lcsc.com/product-detail/Chip-Resistor-Surface-Mount_100KR-1003-1_C60491.html"',
                  '"https://lcsc.com/product-detail/Chip-Resistor-Surface-Mount_1MR-1004-1_C138033.html"'),
                 ('(property "Description" "MR04X1002FTL"', '(property "Description" "RC0402FR-071ML"'),
                 ('(property "LCSC Part" "C60491"', '(property "LCSC Part" "C138033"')):
    assert b.count(old) == 1, ("R33", old)
    b = b.replace(old, new)
t = t[:s] + b + t[e:]

# U4 IO27: EN_SW -> EXP_RST
old = '(label "EN_SW"\n\t\t(at 176.53 88.9 180)'
assert t.count(old) == 1
t = t.replace(old, '(label "EXP_RST"\n\t\t(at 176.53 88.9 180)')

# U17 P6 (pin 9 at 236.22, 189.23): no-connect out, wire and EN_SW label in
m = re.search(r'\t\(no_connect\n\t\t\(at 236\.22 189\.23\)\n\t\t\(uuid "[^"]+"\)\n\t\)\n', t)
assert m, "no-connect at U17 P6 not found"
U = lambda: str(uuid.uuid4())
new = (
    '\t(wire\n\t\t(pts\n\t\t\t(xy 236.22 189.23) (xy 247.65 189.23)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n'
    '\t\t(uuid "%s")\n\t)\n'
    '\t(label "EN_SW"\n\t\t(at 247.65 189.23 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n'
    '\t\t(uuid "%s")\n\t)\n'
    # on the wire from R60 (199.39, 186.69) to U17 ~RESET (213.36, 186.69)
    '\t(label "EXP_RST"\n\t\t(at 203.2 186.69 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n'
    '\t\t(uuid "%s")\n\t)\n') % (U(), U(), U())
t = t[:m.start()] + new + t[m.end():]

# the load switch note
old = "EN_SW = IO27 with R33: on at power-up"
assert t.count(old) == 1
t = t.replace(old, "EN_SW = U17 P6 with R33 1M: on at power-up and\\nafter a U17 reset; IO27 = EXP_RST -> U17 ~RESET (R-V3-52).\\nJP7 must keep U17 on +3.3V: U17 switches VDD_SW")
open(path, "w").write(t)
print("applied: EN_SW -> U17 P6, R33 1M (C138033), IO27 -> EXP_RST (U17 ~RESET), note")
