"""Decisions of 2026-12-01 on the GO main 3.1 schematic (run inside the project folder copy).
1  U9 out: VDD_BAK becomes +3.3V (U18 V_BCKP, C64, the CO AFE); U9, C35, C29, TP7 and their symbols deleted.
2  R80 51K -> 10K (C327797, as R77).
3  R33 1M to +3.3V -> 100K to GND (C60491, as R76): GNSS off until firmware drives U17 P6 high.
"""
import re, uuid
U = lambda: str(uuid.uuid4())

def balanced(s, i):
    d = 0
    for j in range(i, len(s)):
        if s[j] == '(':
            d += 1
        elif s[j] == ')':
            d -= 1
            if d == 0:
                return j + 1

def top_items(t):
    ls = t.find('\t(lib_symbols'); pos = balanced(t, ls + 1); out = []
    while True:
        k = t.find('\n\t(', pos)
        if k < 0:
            return out
        e = balanced(t, k + 2); out.append((k + 1, e + 1)); pos = e

def drop_uuids(t, prefixes):
    spans = []
    for s, e in top_items(t):
        m = re.search(r'\n\t\t\(uuid "([0-9a-f-]+)"\)', t[s:e]) or re.search(r'\(uuid "([0-9a-f-]+)"\)', t[s:e])
        if m and any(m.group(1).startswith(p) for p in prefixes):
            spans.append((s, e, m.group(1)))
    assert len(spans) == len(prefixes), (len(spans), len(prefixes), [x[2] for x in spans])
    for s, e, _ in sorted(spans, reverse=True):
        t = t[:s] + t[e:]
    return t

def sym_span(t, ref):
    r = t.find(f'(property "Reference" "{ref}"')
    assert r > 0, ref
    return t.rfind('\n\t(symbol\n', 0, r) + 1, t.find('\n\t)\n', r) + 4

def props(t, ref):
    s, e = sym_span(t, ref)
    return dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', t[s:e]))

def set_props(t, ref, vals):
    s, e = sym_span(t, ref); b = t[s:e]
    for k, v in vals.items():
        b, n = re.subn(rf'\(property "{re.escape(k)}" "[^"]*"', f'(property "{k}" "{v}"', b, count=1)
        assert n == 1, (ref, k)
    return t[:s] + b + t[e:]

def replace_once(t, old, new):
    assert t.count(old) == 1, (t.count(old), old[:80])
    return t.replace(old, new)

def text(s, x, y):
    return (f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x} {y} 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n'
            f'\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

def insert_items(t, add):
    i = t.rfind('\n\t(sheet_instances')
    if i < 0:
        i = t.rfind('\n\t(embedded_fonts')
    assert i > 0
    return t[:i + 1] + add + t[i + 1:]

def vdd_bak_to_33(t, expect):
    n = t.count('(property "Value" "VDD_BAK"')
    assert n == expect, n
    return t.replace('(property "Value" "VDD_BAK"', '(property "Value" "+3.3V"')

# ============ root sheet ============
f = 'airgradient-go-main.kicad_sch'
t = open(f).read()
pick = lambda ref, names: {k: v for k, v in props(t, ref).items() if k in names}
r76 = pick('R76', ('Datasheet', 'Description', 'LCSC Part'))
r77 = pick('R77', ('Datasheet', 'Description', 'LCSC Part'))
# (1) U9 frame: every item inside it
t = drop_uuids(t, ['0a0a8dc3', 'a7cfc5a8', 'cace2e07', 'f5b2397b',                      # junctions
                   '223ab1ec', '2e3eb773', '3cfa3562', '3d34baf4', '3d3e744d', '57e69fe8', '6ffa4945',
                   '932aa190', '9c5012d8', '9f121cb3', 'ab4eef05', 'b3c7f230', 'c131d936', 'cc29efc7',
                   'da853630', 'e07bfcb5', 'e35420d5',                                   # wires
                   '109f9e9a', '4d390a7e', '4ec52624', '652936b0', '701de003', '82774bdc',
                   'c06fba1f', 'c1e0a52a', 'e5d0d34e', 'f9866c16'])                      # U9 C35 C29 TP7, power symbols
assert t.count('(property "Value" "VDD_BAK"') == 0
t = replace_once(t, '(text "ALWAYS-ON 3.3 V"', '(text "GNSS BACKUP SUPPLY"')
add = text('U9 (TPS7A0233P from Pack+) is removed: U18 V_BCKP (C64 at the pin)\\n'
           'and the CO AFE (not fitted) run from +3.3V.\\n'
           'Backup >= main at every corner (Tuya TAU1113 p22, 5.1):\\n'
           'main is +3.3V less the drop across U25.\\n'
           'Ship mode turns +3.3V off: the GNSS then loses its backup\\n'
           'data and cold-starts after wake.', 25.4, 365.76)
# (2) R80 51K -> 10K
t = set_props(t, 'R80', {'Value': '10K', **r77})
t = replace_once(t, 'R80: VDD_SW < 0.3 V\\nwhen off (TAU1113\\n5.2.2, p20)"',
                 'R80: VDD_SW < 0.3 V\\nwhen off (TAU1113\\n5.2.2, p20); 10K:\\nU25 leak 20 uA max\\n-> 0.2 V (SLVSBE9E p5)"')
# (3) R33 100K to GND
t = set_props(t, 'R33', {'Value': '100K', **r76})
t = drop_uuids(t, ['40b50737'])                                   # +3.3V above R33
old = '(label "EN_SW"\n\t\t(at 377.19 209.55 0)'
t = replace_once(t, old, '(label "EN_SW"\n\t\t(at 377.19 191.77 0)')
s, e = sym_span(t, '#PWR186')                                      # GND (power:Earth) under R80 as the model
g = t[s:e]
g = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{U()}")', g)
g = g.replace('"#PWR186"', '"#PWR190"')
g = re.sub(r'(\(lib_id "power:Earth"\)\n\t\t)\(at [\d.]+ [\d.]+ 0\)', r'\g<1>(at 377.19 209.55 0)', g, count=1)
g = re.sub(r'(\(property "Reference" "#PWR190"\n\t\t\t)\(at [\d.]+ [\d.]+ 0\)', r'\g<1>(at 377.19 215.9 0)', g, count=1)
g = re.sub(r'(\(property "Value" "GND"\n\t\t\t)\(at [\d.]+ [\d.]+ 0\)', r'\g<1>(at 377.19 213.36 0)', g, count=1)
add += g
t = replace_once(t, 'EN_SW = U17 P6 with R33 1M: on at power-up and\\nafter a U17 reset;',
                 'EN_SW = U17 P6, R33 100K to GND: GNSS off at power-up\\nand after a U17 reset until firmware drives P6 high\\n'
                 '(P-port leak 1 uA max x 100K = 0.1 V < VIL 0.2 V,\\nSCPS192E p7, SLVSBE9E p5). Keep it off >= 1 s\\n'
                 'before turning it on again (R80, C65).')
# Pack+ keeps its global name: the frame's power symbol was the only one; it now flags the wire end at (153.67, 128.27)
o = open('../orig/airgradient-go-main.kicad_sch').read()
s, e = sym_span(o, '#PWR073')
p = o[s:e]
p = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{U()}")', p)
p = re.sub(r'(\(lib_id "[^"]+"\)\n\t\t)\(at [\d.]+ [\d.]+ 0\)', r'\g<1>(at 153.67 128.27 0)', p, count=1)
p = re.sub(r'(\(property "Reference" "#PWR073"\n\t\t\t)\(at [\d.]+ [\d.]+ 0\)', r'\g<1>(at 153.67 134.62 0)', p, count=1)
p = re.sub(r'(\(property "Value" "Pack\+"\n\t\t\t)\(at [\d.]+ [\d.]+ 0\)', r'\g<1>(at 153.67 124.46 0)', p, count=1)
add += p
i = t.find('(label "Pack+"\n\t\t(at 153.67 128.27 180)')
assert i > 0
assert t[i - 2:i] == '\n\t'
s0 = i - 1; e0 = t.find('\n\t)\n', i) + 4
assert t[s0:e0].count('(label') == 1, t[s0:e0]
t = t[:s0] + t[e0:]
# R33 turned to 0 degrees so pin 1 stays on EN_SW (top) and pin 2 goes to GND, as the board's pads
s, e = sym_span(t, 'R33'); b = t[s:e]
b = b.replace('(at 377.19 200.66 180)', '(at 377.19 200.66 0)', 1)
b = b.replace('(justify right)', '(justify left)')
t = t[:s] + b + t[e:]
t = insert_items(t, add)
assert t.count('(') == t.count(')')
open(f, 'w').write(t)

# ============ GNSS sheet ============
f = 'gnss.kicad_sch'
t = vdd_bak_to_33(open(f).read(), 1)
open(f, 'w').write(t)

# ============ CO sheet ============
f = 'co.kicad_sch'
t = vdd_bak_to_33(open(f).read(), 7)
t = replace_once(t, 'Supply: VDD_BAK 3.3 V from U9, always on\\nU22 0x48: TIA 120k, zero 20 % of VDD_BAK',
                 'Supply: +3.3V (U9 removed; off in ship mode)\\nU22 0x48: TIA 120k, zero 20 % of +3.3V')
open(f, 'w').write(t)
print('done')
