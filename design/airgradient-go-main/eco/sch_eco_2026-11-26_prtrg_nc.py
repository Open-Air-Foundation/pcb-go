"""Schematic ECO 2026-11-26 (R-V3-53): PRTRG no longer connected (Tanapat: "PRTRG ไม่ต้องต่อแล้ว"; asked how to record it,
"ตัดออกจาก schematic"). U17 P0 (pin 2) and U18 PRTRG (pin 18) each get a no-connect in place of the wire and label PRTRG.
Why: on the routed board no way is left for it (intake.md step 45). TAU1113 datasheet (Tuya, 2025-02-24) section 5.4,
PDF p24: PRTRG floating during power-up or reset puts the module in User Normal Mode. What is lost: PRTRG as the wake-up
trigger from deep sleep (pin table, PDF p15), and the host's way into BootROM Command Mode, which the datasheet asks to keep
("Users MUST retain PRTRG and PRRSTX pins"): to reflash the module, short U18 pin 18 to GND by hand during power-up.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys
import uuid

path = sys.argv[1]
t = open(path).read()
if t.count('(label "PRTRG"') == 0:
    sys.exit("already applied")
assert t.count('(label "PRTRG"') == 2

# (pin position, label position) for U17 P0 and U18 PRTRG, from sch_writer.py info
for pin, lab in ((("236.22", "173.99"), ("247.65", "173.99")), (("518.16", "55.88"), ("511.81", "55.88"))):
    a, b = (pin, lab) if pin[0] < lab[0] else (lab, pin)
    w = re.compile(r'\t\(wire\n\t\t\(pts\n\t\t\t\(xy %s %s\) \(xy %s %s\)\n\t\t\)\n\t\t\(stroke\n\t\t\t\(width 0\)\n\t\t\t\(type default\)\n\t\t\)\n'
                   r'\t\t\(uuid "[^"]+"\)\n\t\)\n' % (re.escape(a[0]), re.escape(a[1]), re.escape(b[0]), re.escape(b[1])))
    ms = list(w.finditer(t))
    assert len(ms) == 1, ("wire", pin, len(ms))
    t = t[:ms[0].start()] + t[ms[0].end():]
    lm = re.compile(r'\t\(label "PRTRG"\n\t\t\(at %s %s [\d.]+\)\n.*?\n\t\)\n' % (re.escape(lab[0]), re.escape(lab[1])), re.S)
    ms = list(lm.finditer(t))
    assert len(ms) == 1, ("label", lab, len(ms))
    body = ms[0].group(0)
    assert body.count("\n\t)\n") == 1, "label block parse"
    nc = '\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid "%s")\n\t)\n' % (pin[0], pin[1], uuid.uuid4())
    t = t[:ms[0].start()] + nc + t[ms[0].end():]
open(path, "w").write(t)
print("applied: PRTRG wire and label out at U17 pin 2 and U18 pin 18, no-connects in")
