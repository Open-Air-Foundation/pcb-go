"""Schematic ECO 2026-11-26 (R-V3-55): LED4 moves from U20 OUT9-11 (pins 10-12) to OUT15-17 (pins 16-18).
Tanapat, after the check of the routed board: "v1 เลือก3" (move LED4 to another LP5036 channel).
Why: from pins 10-12 on U20's north side LED4's three lines ran down In2 at x 154.75-155.45, inside the antenna's clear
area, and crossed under the GNSS feed between L5 and L4 where In1 has no ground (it ends at x 154.30). Pins 16-18 are on
U20's east side: the lines leave there, pass the feed under the In1 ground at x 152.0-152.5 and enter the neck from the
west. LP5036 SLVSEH1B p5: pin 10/11/12 = OUT9/10/11, pin 16/17/18 = OUT15/16/17.
Changes: the labels at U20 change places, nothing else moves.
- pins 10, 11, 12: LED_4_B/G/R -> LED_6_B/G/R (unused, like LED_5 and LED_7 to LED_12)
- pins 16, 17, 18: LED_6_B/G/R -> LED_4_B/G/R (same colour order: B on the lowest output)
- a note left of U20 says so.
Firmware: LED4 is TI's group LED5, not LED3: LED5_BRIGHTNESS 0Dh (was 0Bh), OUT15/16/17_COLOR 23h/24h/25h = B/G/R
(was 1Dh/1Eh/1Fh), LED5_Bank_EN in LED_CONFIG0 (p24-25).
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys
import uuid

path = sys.argv[1]
t = open(path).read()
NOTE = "R-V3-55: LED4 is on"
if NOTE in t:
    sys.exit("already applied")

X = "490.22"
SWAP = [("LED_4_B", "146.05", "LED_6_B"), ("LED_4_G", "148.59", "LED_6_G"), ("LED_4_R", "151.13", "LED_6_R"),
        ("LED_6_B", "161.29", "LED_4_B"), ("LED_6_G", "163.83", "LED_4_G"), ("LED_6_R", "166.37", "LED_4_R")]
spans = []
for old, y, new in SWAP:
    ms = list(re.finditer(r'\(label "' + old + r'"(?=\n\t\t\(at ' + re.escape(X) + ' ' + re.escape(y) + r' 180\))', t))
    assert len(ms) == 1, (old, y, len(ms))
    spans.append((ms[0].start(), ms[0].end(), '(label "%s"' % new))
for a, b, new in sorted(spans, reverse=True):
    t = t[:a] + new + t[b:]

text = NOTE + "\\nOUT15-17 (was OUT9-11),\\nso its lines stay under\\nground, clear of the\\nGNSS feed."
note = ('\t(text "%s"\n\t\t(exclude_from_sim no)\n\t\t(at 430.53 153.67 0)\n\t\t(effects\n\t\t\t(font\n'
        '\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (text, uuid.uuid4()))
m = re.search(r'\n\t\(text "I2C Address: 0x33"\n', t)
assert m, "anchor note not found"
t = t[:m.start() + 1] + note + t[m.start() + 1:]

for name in ("LED_4_B", "LED_4_G", "LED_4_R", "LED_6_B", "LED_6_G", "LED_6_R"):
    n = t.count('(label "%s"' % name)
    assert n == (2 if name.startswith("LED_4") else 1), (name, n)
open(path, "w").write(t)
print("LED_4_B/G/R now on U20 pins 16-18, LED_6_B/G/R on pins 10-12, note added")
