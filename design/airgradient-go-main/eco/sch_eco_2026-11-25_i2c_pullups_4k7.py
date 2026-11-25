"""Schematic ECO 2026-11-25 (R-V3-51, supersedes R-V3-22): the I2C pull-ups R26 (SDA) and R30 (SCL) 100K -> 4.7K,
UNI-ROYAL 0402WGF4701TCE (C25900, JLC basic part), same 0402 land (Tanapat: "เปลี่ยนเป็น 4.7k", after the comparison
of 100K and 4.7K in energy).
Why: with the routed bus at 98-154 pF, 100K gives t_r 8.3-13 us and a clock of about 10 kHz; 4.7K gives 0.39-0.61 us,
inside 1 us for 100 kHz (UM10204 Table 10). The pull-ups themselves draw 210 nJ a byte against 99 nJ, but the ESP32 waits
a tenth as long per byte (7-8 uJ against 72-80 uJ in Modem-sleep, ESP32-C5 datasheet v1.5 Table 5-11).
Changes Value, Datasheet, Description and LCSC Part of the two symbols only; the other 15 fitted 100K parts stay.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import sys

path = sys.argv[1]
t = open(path).read()


def block(ref):
    """Start and end of the placed symbol whose Reference is ref."""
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


PAIRS = [
    ('(property "Value" "100K"', '(property "Value" "4.7K"'),
    ('"https://lcsc.com/product-detail/Chip-Resistor-Surface-Mount_100KR-1003-1_C60491.html"',
     '"https://www.lcsc.com/product-detail/C25900.html"'),
    ('(property "Description" "RC0402FR-07100KL"', '(property "Description" "0402WGF4701TCE"'),
    ('(property "LCSC Part" "C60491"', '(property "LCSC Part" "C25900"'),
]
for ref in ("R26", "R30"):
    s, e = block(ref)
    b = t[s:e]
    if '"4.7K"' in b:
        sys.exit("already applied: %s is 4.7K" % ref)
    for old, new in PAIRS:
        assert b.count(old) == 1, (ref, old, b.count(old))
        b = b.replace(old, new)
    t = t[:s] + b + t[e:]
open(path, "w").write(t)
print("applied: R26, R30 -> 4.7K (C25900)")
