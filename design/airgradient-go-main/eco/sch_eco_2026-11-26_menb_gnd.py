"""Schematic ECO 2026-11-26: LMP91002 MENB tied to GND, U17 P7 no longer used (Tanapat chose option (a): "เลือก (ก)").
Why: on the routed board U17 pin 10 (P7) has no way out on any layer (F.Cu south: the BAT- via, EXP_INT's drop and the
CELL- vias; B.Cu: EN_SW, BAT-, EXP_INT; a via in the pad hits ePaper D/C on In3), so CO_MENB could not reach U22 (layout
intake.md step 55). MENB gated U22 at its fixed address 0x48 (R-V3-17). In this design the ADS1115 sits at 0x49 (ADDR to
VDD), so no part on the board shares 0x48. A plug-in sensor on CN1/CN2 at 0x48 would clash: check before fitting the
CO block. LMP91002 SNIS163B p12: the I2C interface answers while MENB is low.
Changes:
- R70 (100K pull-up) goes, with its VDD_BAK power symbol (#PWR004). The CO_MENB label at U22 and the wire stub to it go.
  U22 pin 2 keeps its wire to (309.88, 391.16), where a GND power symbol now sits.
- At U17 pin 10 (P7) the wire and the CO_MENB label give way to a no-connect.
Text-level edit, run once with the schematic closed in KiCad:  python3 <this file> board.kicad_sch"""
import re
import sys
import uuid

path = sys.argv[1]
t = open(path).read()
if t.count('(label "CO_MENB"') == 0:
    sys.exit("already applied")
assert t.count('(label "CO_MENB"') == 2


def cut(pattern, what):
    global t
    ms = list(re.finditer(pattern, t, re.S))
    assert len(ms) == 1, (what, len(ms))
    t = t[:ms[0].start()] + t[ms[0].end():]


def top_block(kind, inner):
    return r'\n\t\(' + kind + r'\n(?:(?!\n\t\)\n).)*?' + inner + r'(?:(?!\n\t\)\n).)*?\n\t\)(?=\n)'


num = r'([\d.]+)'
cut(top_block('wire', r'\(xy 309\.88 391\.16\) \(xy 312\.42 391\.16\)'), "wire to the label at U22")
cut(top_block('wire', r'\(xy 236\.22 191\.77\) \(xy 247\.65 191\.77\)'), "wire to the label at U17")
cut(top_block('label "CO_MENB"', r'\(at 312\.42 391\.16 0\)'), "label at U22")
cut(top_block('label "CO_MENB"', r'\(at 247\.65 191\.77 0\)'), "label at U17")
cut(top_block('junction', r'\(at 309\.88 391\.16\)'), "junction at R70 pin 1")
cut(top_block('symbol', r'"Reference" "R70"'), "R70")
cut(top_block('symbol', r'\(lib_id "power:VDD"\)\n\t\t\(at 309\.88 383\.54 '), "#PWR004 at R70 pin 2")

# a GND power symbol at (309.88, 391.16), copied from one already in the sheet
m = re.search(top_block('symbol', r'\(lib_id "power:Earth"\)(?:(?!\n\t\)\n).)*?"Value" "GND"'), t, re.S)
g = m.group(0)
ox, oy = map(float, re.search(r'\(lib_id "power:Earth"\)\n\t\t\(at ([\d.]+) ([\d.]+) ', g).groups())
dx, dy = 309.88 - ox, 391.16 - oy
g = re.sub(r'\(at ([\d.]+) ([\d.]+)( [\d.]+)?\)', lambda mm: "(at %s %s%s)" % (round(float(mm.group(1)) + dx, 4), round(float(mm.group(2)) + dy, 4), mm.group(3) or ""), g)
g = re.sub(r'\(mirror [xy]\)\n\t\t', '', g)
refs = [int(x) for x in re.findall(r'"Reference" "#PWR0*(\d+)"', t)]
new_ref = "#PWR%03d" % (max(refs) + 1)
g = re.sub(r'#PWR\d+', new_ref, g)
g = re.sub(r'\(uuid "[^"]+"\)', lambda mm: '(uuid "%s")' % uuid.uuid4(), g)
i = t.rfind('\n\t(sheet_instances')
t = t[:i] + g + t[i:]

# no-connect on U17 pin 10
nc = '\n\t(no_connect\n\t\t(at 236.22 191.77)\n\t\t(uuid "%s")\n\t)' % uuid.uuid4()
i = t.find('\n\t(no_connect\n')
t = t[:i] + nc + t[i:]

open(path, "w").write(t)
print("MENB tied to GND (%s at 309.88, 391.16), R70 and #PWR004 removed, U17 pin 10 no-connect" % new_ref)
