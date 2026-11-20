"""Schematic ECO 2026-11-19 (R-V3-42): a resettable fuse in the cell's minus lead, right at the terminal.
F2 (BSMD1206-260-6V, the part of F1) goes between BT1.2 and CELL-. BT1.2 gets a net of its own, BT1-, with
nothing on it but the fuse: every current of the cell passes F2, whatever touches BAT+ on the board.
Text-level edit, run once with the schematic closed in KiCad."""
import sys
import uuid

path = sys.argv[1]
t = open(path).read()
ROOT = "/63bfc1c7-4623-455a-8f83-dca1d491c7db"
if '(reference "F2")' in t:
    sys.exit("F2 already present")

U = lambda: str(uuid.uuid4())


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


def wire(a, b):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})\n\t\t)\n\t\t(stroke\n'
            f'\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def label(name, x, y, rot):
    j = "right bottom" if rot == 180 else "left bottom"
    return (f'\t(label "{name}"\n\t\t(at {x} {y} {rot})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t)\n\t\t\t(justify {j})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


def text(s, x, y):
    return (f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n'
            f'\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')


# BT1.2 is at (35.56, 280.67); its wire runs down to (35.56, 283.21), where the label CELL- stands.
X, TOP, BOTTOM = 35.56, 283.21, 293.37            # F2 stands upright: pin 1 at the top, pin 2 at the bottom
old = label("CELL-", X, TOP, 180)
head = old[:old.index("\t\t(uuid")]
i = t.find(head)
if i < 0 or t.count(head) != 1:
    sys.exit("label CELL- at BT1.2 not found")
j = t.index("\n\t)\n", i) + 4
t = t[:i] + t[j:]

new = [label("BT1-", X, 281.94, 180),             # on the wire from BT1.2 to the fuse
       symbol("easyeda2kicad-oaf:BSMD1206-075-6V", "F2", X, 288.29, 270, [
           prop("Reference", "F2", 33.02, 287.02, justify="right", angle=90),      # 90 in a symbol turned 270 reads level
           prop("Value", "BSMD1206-260-6V", 33.02, 289.56, justify="right", angle=90),
           prop("Footprint", "easyeda2kicad-oaf:F1206", X, 288.29, hide=True),
           prop("Datasheet", "https://lcsc.com/product-detail/Resettable-Fuses_BHFUSE_C976306.html", X, 288.29, hide=True),
           prop("Description", "PTC 2.6 A hold / 5.2 A trip, 6 V, in the cell's minus lead (R-V3-42)", X, 288.29, hide=True),
           prop("LCSC Part", "C976306", X, 288.29, hide=True),
       ], ["1", "2"]),
       wire((X, BOTTOM), (X, 295.91)), label("CELL-", X, 295.91, 180),
       text("Cell fuse (R-V3-42): F2 is the only thing on BT1-.\\n"
            "A short from BAT+ to anything returns through it.", 14.0, 300.99)]

i = t.rfind("\n\t(sheet_instances")
if i < 0:
    i = t.rstrip().rfind(")")
t = t[:i] + "\n" + "".join(new) + t[i:]
open(path, "w").write(t)
print("ok")
