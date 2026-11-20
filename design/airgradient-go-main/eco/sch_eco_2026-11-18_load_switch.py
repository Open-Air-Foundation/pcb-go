"""Schematic ECO 2026-11-18 (R-V3-39, R-V3-40): a switched 3.3 V rail, and a jumper per part to choose its rail.
U25 (TPS27081A, the load switch of OpenAir MAX) makes VDD_SW from +3.3V; U4 stays on +3.3V itself. Each part
that may go on the switched rail gets a supply node of its own, and a three-pad solder jumper joins that node to
+3.3V or to VDD_SW. U25, its slew-rate parts and the eight jumpers come from blocks/load_switch.json.
This script does the hand-drawn side:
- 12 power symbols change their value from +3.3V to the node of their part, so the part, its capacitors and the
  pull-ups of its own pins move together. The 33 that stay on +3.3V: U4, the watchdog U7, the buzzer, U15, the
  unfitted TF card, the regulator's output, the pull-ups of lines that U4 or the always-on parts read, and
  the memory, the display, the LEDs and the touch pad board, which have no jumper (R-V3-40).
- The two labels IO27 become EN_SW: U4 IO27, with its pull-up R33, drives U25's ON/OFF.
- The frame 'Led ring' ends at x 494.03, short of the four LEDs: blocks/leds_frame.json draws their frame, and
  the corner below them takes the load switch.
Text-level edit, run once with the schematic closed in KiCad."""
import re
import sys

path = sys.argv[1]
t = open(path).read()

# node of a part -> where its power symbols stand (x, y)
NODES = {
    "VDD_SGP": [(328.93, 171.45)],                                                   # U10, C46, R41
    "VDD_SHT": [(269.24, 220.98)],                                                   # U12, C39
    "VDD_SPL": [(384.81, 237.49), (401.32, 237.49)],                                 # U13 VDDIO and VDD, C52, C57
    "VDD_S12": [(368.3, 309.88), (415.29, 304.8)],                                   # U16, C50; R44 (EN pull-up)
    "VDD_GPS": [(561.34, 26.67)],                                                    # U18 VCC, C65
    "VDD_CN3": [(269.24, 257.81)],                                                   # CN3 pin 5, C40
    "VDD_EXP": [(226.06, 162.56)],                                                   # U17, C63, C70, R60
    "VDD_ACC": [(401.32, 266.7), (410.21, 278.13), (318.77, 264.16)],                # U14 VDD_IO, VDD; R59 (CS pull-up)
}
EN = "EN_SW"
LABELS = ["(at 176.53 88.9 180)", "(at 199.39 45.72 0)"]            # U4 pin 35; R33 in the pull-up row
FRAME_OLD, FRAME_NEW = "(start 424.18 92.71)\n\t\t(end 581.66 245.11)", "(start 424.18 92.71)\n\t\t(end 494.03 245.11)"

HEAD = re.compile(r'\t\(symbol\n\t\t\(lib_id "power:(?:VDD|\+3\.3V)"\)\n\t\t\(at ([-\d.]+) ([-\d.]+) \d+\)')


def label(name, at):
    return f'\t(label "{name}"\n\t\t{at}\n'


def value_span(x, y):
    """Where the head of the Value property of the power symbol at (x, y) starts and ends, and its text now."""
    hits = [m for m in HEAD.finditer(t) if abs(float(m.group(1)) - x) < 0.006 and abs(float(m.group(2)) - y) < 0.006]
    if len(hits) != 1:
        sys.exit(f"{len(hits)} power symbols at ({x}, {y})")
    end = t.find("\n\t(symbol", hits[0].end())
    m = re.compile(r'\(property "Value" "([^"]*)"').search(t, hits[0].end(), end if end > 0 else len(t))
    if not m:
        sys.exit(f"power symbol at ({x}, {y}) has no value")
    return m.start(), m.end(), m.group(1)


spans = [(node,) + value_span(x, y) for node, places in NODES.items() for x, y in places]
done = [now == node for node, _, _, now in spans]
if all(done) and all(label(EN, at) in t for at in LABELS) and FRAME_NEW in t:
    sys.exit("already applied")
if any(done) or any(now != "+3.3V" for _, _, _, now in spans):
    sys.exit("partly applied or not the expected schematic: " + ", ".join(sorted({now for _, _, _, now in spans})))
for at in LABELS:
    if t.count(label("IO27", at)) != 1:
        sys.exit(f"label IO27 {at} not found")
if t.count(FRAME_OLD) != 1:
    sys.exit("frame 'Led ring' not found")

for node, a, z, _ in sorted(spans, key=lambda s: -s[1]):            # from the end, so earlier offsets stay valid
    t = t[:a] + f'(property "Value" "{node}"' + t[z:]
for at in LABELS:
    t = t.replace(label("IO27", at), label(EN, at))
t = t.replace(FRAME_OLD, FRAME_NEW)
open(path, "w").write(t)
print("ok:", len(spans), "power symbols,", len(LABELS), "labels, 1 frame")
