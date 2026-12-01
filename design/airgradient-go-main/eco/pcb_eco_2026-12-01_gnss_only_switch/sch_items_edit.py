# Schematic step of 2026-12-01 (run in a copy of the project folder): R80 51K VDD_SW discharge beside C90, S12_EN from U17 P7 with a Sensors sheet pin, U27 SN74AUP1G34 + C91 on the GNSS RX line.
# The jumper turn (JP1-JP4, JP6), U9 TPS7A0233P and the D9/R79 drawing were edited in the files directly; no script kept.

import re, uuid
U = lambda: str(uuid.uuid4())
ROOT = '/63bfc1c7-4623-455a-8f83-dca1d491c7db'

def balanced(s, i):
    d = 0
    for j in range(i, len(s)):
        if s[j] == '(':
            d += 1
        elif s[j] == ')':
            d -= 1
            if d == 0:
                return j + 1

def sym_span(t, ref):
    r = t.find(f'(property "Reference" "{ref}"')
    assert r > 0, ref
    return t.rfind('\n\t(symbol\n', 0, r) + 1, t.find('\n\t)\n', r) + 4

def item_span(t, kind, u):
    i = t.find(f'(uuid "{u}')
    assert i > 0, u
    return t.rfind(f'\n\t({kind}\n', 0, i) + 1, t.find('\n\t)\n', i) + 4

def set_wire(t, u, x1, y1, x2, y2):
    s, e = item_span(t, 'wire', u)
    b = re.sub(r'\(xy [\d.]+ [\d.]+\) \(xy [\d.]+ [\d.]+\)', f'(xy {x1} {y1}) (xy {x2} {y2})', t[s:e], count=1)
    return t[:s] + b + t[e:]

def wire(x1, y1, x2, y2):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {x1} {y1}) (xy {x2} {y2})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n'
            f'\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

def junction(x, y):
    return f'\t(junction\n\t\t(at {x} {y})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)\n'

def label(name, x, y, ang, kind='label', shape=None):
    just = 'left bottom' if ang == 0 else 'right bottom'
    if kind == 'hierarchical_label':
        just = 'right' if ang == 180 else 'left'
    sh = f'\t\t(shape {shape})\n' if shape else ''
    return (f'\t({kind} "{name}"\n{sh}\t\t(at {x} {y} {ang})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n'
            f'\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

def text(s, x, y):
    return (f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n'
            f'\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

def clone(t_src, ref, newref, path, x, y, rot, fields, props=None):
    """Copy a symbol instance, move it, new uuids/ref/path; fields={name:(x,y,justify|None)}"""
    s, e = sym_span(t_src, ref)
    b = t_src[s:e]
    b = re.sub(r'(\(lib_id "[^"]+"\)\n\t\t)\(at [\d.]+ [\d.]+ \d+\)', rf'\g<1>(at {x} {y} {rot})', b, count=1)
    b = re.sub(r'\n\t\t\(mirror \w\)', '', b)
    b = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{U()}")', b)
    b = b.replace(f'"{ref}"', f'"{newref}"')
    b = re.sub(r'\(path "[^"]+"', f'(path "{path}"', b)
    # every property position: named ones from `fields`, the rest at the symbol origin
    def fix(m):
        name = m.group(1)
        fx, fy, _ = fields.get(name, (x, y, None))
        return f'(property "{name}" "{m.group(2)}"\n\t\t\t(at {fx} {fy} 0)'
    b = re.sub(r'\(property "([^"]+)" "([^"]*)"\n\t\t\t\(at [\d.-]+ [\d.-]+ \d+\)', fix, b)
    for name, (_, _, just) in fields.items():
        if just is None:
            continue
        ps = b.find(f'(property "{name}"'); pe = b.find('\n\t\t)\n', ps)
        pb = re.sub(r'\n\t\t\t\t\(justify \w+\)', '', b[ps:pe])
        if just:
            pb = pb.replace('\t\t\t\t)\n\t\t\t)', f'\t\t\t\t)\n\t\t\t\t(justify {just})\n\t\t\t)', 1)
        b = b[:ps] + pb + b[pe:]
    for k, v in (props or {}).items():
        b, n = re.subn(rf'\(property "{re.escape(k)}" "[^"]*"', f'(property "{k}" "{v}"', b, count=1)
        assert n == 1, (newref, k)
    return b

def insert_items(t, add):
    i = t.rfind('\n\t(sheet_instances')
    if i < 0:
        i = t.rfind('\n\t(embedded_fonts')
    assert i > 0
    return t[:i + 1] + add + t[i + 1:]

# ===================== main sheet =====================
f = 'airgradient-go-main.kicad_sch'
t = open(f).read()
# (1) R80 51K VDD_SW discharge, beside C90
t = set_wire(t, '92a0510e', 248.92, 334.01, 256.54, 334.01)
add = wire(256.54, 334.01, 264.16, 334.01) + junction(256.54, 334.01)
add += clone(t, 'R25', 'R80', ROOT, 256.54, 337.82, 0,
             {'Reference': (259.08, 336.55, 'left'), 'Value': (259.08, 339.09, 'left')})
add += clone(t, '#PWR116', '#PWR186', ROOT, 256.54, 341.63, 0,
             {'Reference': (256.54, 347.98, None), 'Value': (256.54, 345.44, None)})
old = '(text "C90: bypass at VOUT\\n(SLVSBE9E p17)"'
assert t.count(old) == 1
t = t.replace(old, '(text "C90: bypass at VOUT\\n(SLVSBE9E p17)\\nR80: VDD_SW < 0.3 V\\nwhen off (TAU1113\\n5.2.2, p20)"')
# (2) S12_EN: U17 P7 -> label; sheet pin on Sensors
i = t.find('(no_connect\n\t\t(at 444.5 260.35)')
assert i > 0
s = t.rfind('\n', 0, i) + 1; e = t.find('\n\t)\n', i) + 4
assert t[s:e].count('(no_connect') == 1 and len(t[s:e]) < 200, t[s:e]
t = t[:s] + t[e:]
add += wire(444.5, 260.35, 455.93, 260.35) + label('S12_EN', 455.93, 260.35, 180)
i = t.find('(property "Sheetname" "Sensors"'); s = t.rfind('\n\t(sheet\n', 0, i); e = t.find('\n\t)\n', i)
b = t[s:e]
b = b.replace('(size 30.48 20.32)', '(size 30.48 22.86)', 1).replace('(at 525.78 161.89 0)', '(at 525.78 164.43 0)', 1)
k = b.find('(pin "SDA" bidirectional'); k2 = b.find('\n\t\t)\n', k) + 5
pin = b[k:k2].replace('"SDA"', '"S12_EN"').replace('(at 556.26 158.75 0)', '(at 556.26 161.29 0)')
pin = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{U()}")', pin)
b = b[:k2] + '\t\t' + pin + b[k2:]
t = t[:s] + b + t[e:]
add += label('S12_EN', 556.26, 161.29, 0)
old = 'NAND CS: U4 IO7, was U17 P2 (R-V3-03)\\n32 kHz crystal on IO0/IO1: block RTC 32K (R-V3-36)"'
assert t.count(old) == 1
t = t.replace(old, old[:-1] + '\\nS12_EN: U17 P7 -> S12 EN (high = on); R44 100K keeps\\n  it on, firmware pulls it low to reset the S12 (PSP15871 p5)"')
t = insert_items(t, add)
assert t.count('(') == t.count(')')
open(f, 'w').write(t)

# ===================== sensors sheet =====================
f = 'sensors.kicad_sch'
t = open(f).read()
SPATH = ROOT + '/' + re.search(r'\(path "' + ROOT + r'/([0-9a-f-]+)"', t).group(1)
t = set_wire(t, '03548acb', 120.65, 124.46, 127.0, 124.46)
add = wire(127.0, 124.46, 133.35, 124.46) + label('S12_EN', 127.0, 124.46, 0)
add += label('S12_EN', 55.88, 58.42, 180, 'hierarchical_label', 'bidirectional') + wire(55.88, 58.42, 60.96, 58.42) + label('S12_EN', 60.96, 58.42, 0)
t = insert_items(t, add)
assert t.count('(') == t.count(')')
open(f, 'w').write(t)

# ===================== gnss sheet =====================
f = 'gnss.kicad_sch'
t = open(f).read()
GPATH = ROOT + '/74a13c26-6abc-5fb7-b593-13ff262017c3'
# library: 74xGxx:74AUP1G34, flattened from 74LVC1G34
lib = open('/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/74xGxx.kicad_sym').read()
i = lib.find('(symbol "74LVC1G34"'); blk = lib[i:balanced(lib, i)]
blk = blk.replace('(symbol "74LVC1G34"', '(symbol "74xGxx:74AUP1G34"', 1).replace('74LVC1G34_', '74AUP1G34_')
blk = blk.replace('(property "Value" "74LVC1G34"', '(property "Value" "74AUP1G34"', 1)
blk = blk.replace('sn74lvc1g34.pdf', 'sn74aup1g34.pdf')
blk = '\n'.join('\t\t' + ln if n else '\t\t' + ln for n, ln in enumerate(blk.split('\n')))
ls = t.find('(lib_symbols'); le = balanced(t, ls)
close = t.rfind('\n\t)', ls, le)
t = t[:close + 1] + blk + '\n' + t[close + 1:]
# U18 TXD1 now ends in a local label GNSS_TXD
old = '(label "MCU_RX"\n\t\t(at 190.5 49.53 180)'
assert t.count(old) == 1
t = t.replace(old, '(label "GNSS_TXD"\n\t\t(at 190.5 49.53 180)')
# U27 at (254, 52.07): A (238.76, 52.07), Y (266.7, 52.07), VCC (248.92, 41.91), GND (248.92, 62.23), NC (251.46, 62.23)
def prop(name, value, x, y, hide):
    h = '\t\t\t(hide yes)\n' if hide else ''
    return (f'\t\t(property "{name}" "{value}"\n\t\t\t(at {x} {y} 0)\n{h}\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n'
            f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n')
u27 = (f'\t(symbol\n\t\t(lib_id "74xGxx:74AUP1G34")\n\t\t(at 254 52.07 0)\n\t\t(unit 1)\n\t\t(body_style 1)\n'
       f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(dnp no)\n\t\t(uuid "{U()}")\n'
       + prop('Reference', 'U27', 254, 45.72, False)
       + prop('Value', 'SN74AUP1G34DCKR', 254, 58.42, False)
       + prop('Footprint', 'Package_TO_SOT_SMD:SOT-353_SC-70-5', 254, 52.07, True)
       + prop('Datasheet', 'https://www.ti.com/lit/ds/symlink/sn74aup1g34.pdf', 254, 52.07, True)
       + prop('Description', 'Buffer with Ioff on VDD_GPS: output high-Z when the GNSS is off', 254, 52.07, True)
       + prop('LCSC Part', 'C2675656', 254, 52.07, True)
       + ''.join(f'\t\t(pin "{p}"\n\t\t\t(uuid "{U()}")\n\t\t)\n' for p in '12345')
       + f'\t\t(instances\n\t\t\t(project "airgradient-go-main"\n\t\t\t\t(path "{GPATH}"\n\t\t\t\t\t(reference "U27")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
add = u27
add += wire(233.68, 52.07, 238.76, 52.07) + label('GNSS_TXD', 233.68, 52.07, 180)
add += wire(266.7, 52.07, 271.78, 52.07) + label('MCU_RX', 271.78, 52.07, 0)
# supply: VDD_GPS symbol, C91 0.1 uF to PGND
add += clone(t, '#PWR0148', '#PWR187', GPATH, 248.92, 36.83, 0, {'Reference': (248.92, 40.64, None), 'Value': (248.92, 33.274, None)})
add += wire(248.92, 36.83, 248.92, 41.91) + junction(248.92, 39.37) + wire(248.92, 39.37, 241.3, 39.37)
main_t = open('airgradient-go-main.kicad_sch').read()
add += clone(main_t, 'C90', 'C91', GPATH, 241.3, 43.18, 0, {'Reference': (237.49, 41.91, 'right'), 'Value': (237.49, 44.45, 'right')})
add += clone(t, '#PWR0149', '#PWR188', GPATH, 241.3, 46.99, 0, {'Reference': (241.3, 53.34, None), 'Value': (241.3, 50.8, None)})
add += clone(t, '#PWR0149', '#PWR189', GPATH, 248.92, 64.77, 0, {'Reference': (248.92, 71.12, None), 'Value': (248.92, 68.58, None)})
add += wire(248.92, 62.23, 248.92, 64.77)
add += f'\t(no_connect\n\t\t(at 251.46 62.23)\n\t\t(uuid "{U()}")\n\t)\n'
add += text('U27 runs on VDD_GPS and has Ioff: with VDD_SW off its\\noutput is high-Z, so the U0RXD pull-up feeds nothing\\nand RX idles high. On: drives MCU_RX at 3.3 V.', 228.6, 74.93)
t = insert_items(t, add)
assert t.count('(') == t.count(')')
open(f, 'w').write(t)
print('done')
