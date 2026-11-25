"""Schematic ECO 2026-11-20, two changes chosen by Tanapat before the new layout.

R-V3-44: D6 (PMEG3005EL, the part of D3 to D5) across the buzzer U6, cathode on +3.3V, anode on Q4's
collector: the coil's current has a path when Q4 turns off.
R-V3-45: Q7 (SI1308EDL, the part of Q5) between the charger's QON and U4 IO5, gate on +3.3V, with R78 100K
from +3.3V to the IO5 side. QON idles at 5 V on the charger's own pull-up; IO5 now sees 3.3 V, and with
+3.3V off (ship mode) Q7 is off, so nothing runs from QON into the dead rail. The IO5 side is the new net
QON_3V3; SW1 and U5 stay on QON.

Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch
"""
import re
import sys
import uuid

path = sys.argv[1]
t = open(path).read()
ROOT = "/63bfc1c7-4623-455a-8f83-dca1d491c7db"
if any(f'(reference "{r}")' in t for r in ("D6", "Q7", "R78")):
    sys.exit("already applied (D6, Q7 or R78 is present)")

U = lambda: str(uuid.uuid4())


def block_of(ref):
    m = re.search(r'\(property "Reference" "%s"' % re.escape(ref), t)
    if not m:
        sys.exit(f"{ref} not found")
    start = t.rfind("\n\t(symbol", 0, m.start())
    return t[start:t.index("\n\t)\n", start) + 4]


def fields_of(ref):
    return dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', block_of(ref)))


def prop(name, val, x, y, hide=False, justify=None, angle=0):
    h = "\n\t\t\t(hide yes)" if hide else ""
    j = f"\n\t\t\t\t(justify {justify})" if justify else ""
    return (f'\t\t(property "{name}" "{val}"\n\t\t\t(at {x} {y} {angle}){h}\n\t\t\t(show_name no)\n'
            f'\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t\t){j}\n\t\t\t)\n\t\t)\n')


def symbol(lib_id, ref, x, y, rot, props, pins):
    s = (f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {x} {y} {rot})\n\t\t(unit 1)\n\t\t(body_style 1)\n'
         f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n'
         f'\t\t(dnp no)\n\t\t(uuid "{U()}")\n')
    s += "".join(props)
    for p in pins:
        s += f'\t\t(pin "{p}"\n\t\t\t(uuid "{U()}")\n\t\t)\n'
    s += (f'\t\t(instances\n\t\t\t(project "airgradient-go-main"\n\t\t\t\t(path "{ROOT}"\n'
          f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    return s


def part(like, ref, x, y, rot, ref_at, value_at, pins, description, justify=None, angle=0):
    """A new part with the library symbol, footprint, datasheet link and LCSC number of an existing one."""
    f = fields_of(like)
    lib_id = re.search(r'\(lib_id "([^"]+)"\)', block_of(like)).group(1)
    return symbol(lib_id, ref, x, y, rot, [
        prop("Reference", ref, *ref_at, justify=justify, angle=angle),
        prop("Value", f["Value"], *value_at, justify=justify, angle=angle),
        prop("Footprint", f["Footprint"], x, y, hide=True),
        prop("Datasheet", f.get("Datasheet", ""), x, y, hide=True),
        prop("Description", description, x, y, hide=True),
        prop("LCSC Part", f["LCSC Part"], x, y, hide=True),
    ], pins)


def supply(net, ref, x, y):
    return symbol("power:VDD", ref, x, y, 0, [
        prop("Reference", ref, x, y + 3.81, hide=True),
        prop("Value", net, x, y - 3.556),
        prop("Footprint", "", x, y, hide=True),
        prop("Datasheet", "", x, y, hide=True),
    ], ["1"])


def wire(a, b):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})\n\t\t)\n\t\t(stroke\n'
            f'\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def junction(x, y):
    return f'\t(junction\n\t\t(at {x} {y})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)\n'


def label(name, x, y, rot=0):
    j = "right bottom" if rot == 180 else "left bottom"
    return (f'\t(label "{name}"\n\t\t(at {x} {y} {rot})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def text(s, x, y):
    return (f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n'
            f'\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


# 1. The label on U4 pad 9 (IO5) becomes QON_3V3. It is the only QON label at (120.65, 76.2).
old = re.compile(r'\(label "QON"(\s*\(at 120\.65 76\.2 0\))')
if len(old.findall(t)) != 1:
    sys.exit("label QON at U4 IO5 (120.65, 76.2) not found exactly once")
t = old.sub(r'(label "QON_3V3"\1', t)

next_pwr = max(int(n) for n in re.findall(r'"#PWR0*(\d+)"', t)) + 1

new = [
    # 2. D6 stands upright left of U6: pin 1 (cathode) at the top on the +3.3V symbol's node, pin 2 (anode)
    #    at the bottom on Q4's collector pin, where the wire to U6 pin 2 starts.
    part("D3", "D6", 147.32, 172.72, 270, (144.78, 171.45), (144.78, 173.99), ["1", "2"],
         "Flyback diode across the buzzer coil (R-V3-44)", justify="right", angle=90),
    wire((147.32, 167.64), (154.94, 167.64)), junction(154.94, 167.64),
    wire((147.32, 177.8), (154.94, 177.8)), junction(154.94, 177.8),
    text("D6 (R-V3-44): carries the coil's current\\nwhen Q4 turns off.", 128.27, 165.1),

    # 3. Q7: gate (pin 1) on +3.3V, drain (pin 3) on QON, source (pin 2) on QON_3V3; R78 from +3.3V to the source.
    part("Q5", "Q7", 243.84, 83.82, 0, (248.92, 82.55), (248.92, 85.09), ["1", "2", "3"],
         "Level shift between the charger's QON (5 V pull-up) and IO5 (R-V3-45)", justify="left"),
    part("R61", "R78", 233.68, 88.9, 0, (231.14, 87.63), (231.14, 90.17), ["1", "2"],
         "Pull-up of QON_3V3 (R-V3-45)", justify="right"),
    supply("+3.3V", f"#PWR{next_pwr:03d}", 233.68, 76.2),
    wire((233.68, 76.2), (233.68, 85.09)), wire((233.68, 83.82), (238.76, 83.82)), junction(233.68, 83.82),
    wire((233.68, 92.71), (246.38, 92.71)), wire((246.38, 88.9), (246.38, 92.71)), label("QON_3V3", 246.38, 92.71),
    wire((246.38, 78.74), (246.38, 76.2)), label("QON", 246.38, 76.2),
    text("Q7, R78 (R-V3-45): QON idles\\nat 5 V, IO5 sees 3.3 V.", 226.06, 97.79),
]

i = t.rfind("\n\t(sheet_instances")
if i < 0:
    i = t.rstrip().rfind(")")
t = t[:i] + "\n" + "".join(new) + t[i:]
open(path, "w").write(t)
print("ok: D6, Q7, R78 and", f"#PWR{next_pwr:03d}", "added; the label at U4 IO5 is QON_3V3")
