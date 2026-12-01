"""Board side of the 2026-12-01 decisions, step 1 (parts, nets, pieces that lose their pads).
usage: KPY pcb_step1.py BOARD
- U9, C35, C29 out, with the Pack+ branch to U9/C35, their GND stubs and vias, and the VDD_BAK stubs at U9/C29.
- Every VDD_BAK item becomes +3.3V (U18 pad 6, C64, the CO AFE pads, the old U9 -> U18 run).
- R33 pad 2 +3.3V -> GND; R33 100K and R80 10K take the fields of R76 and R77.
"""
import sys
import pcbnew

f = sys.argv[1]
b = pcbnew.LoadBoard(f)
mm, nm = pcbnew.ToMM, pcbnew.FromMM
TOL = 0.006

def close(p, q):
    return abs(mm(p.x) - q[0]) <= TOL and abs(mm(p.y) - q[1]) <= TOL

TRACKS = list(b.GetTracks())
GONE = []

def take_track(net, layer, a, c):
    hit = [t for t in TRACKS if t.GetClass() != 'PCB_VIA' and t.GetNetname() == net and b.GetLayerName(t.GetLayer()) == layer
           and ((close(t.GetStart(), a) and close(t.GetEnd(), c)) or (close(t.GetStart(), c) and close(t.GetEnd(), a)))]
    assert len(hit) == 1, (net, layer, a, c, len(hit))
    GONE.append(hit[0])

def take_via(net, at):
    hit = [t for t in TRACKS if t.GetClass() == 'PCB_VIA' and t.GetNetname() == net and close(t.GetPosition(), at)]
    assert len(hit) == 1, (net, at, len(hit))
    GONE.append(hit[0])

for a, c in [((157.45, 104.77), (157.45, 108.53)), ((157.45, 108.9), (157.72, 109.17)), ((157.72, 109.17), (157.85, 109.17)),
             ((157.45, 108.53), (157.85, 108.53)), ((157.45, 108.53), (157.45, 108.9)), ((158.47, 104.47), (157.75, 104.47)),
             ((157.75, 104.47), (157.45, 104.77)), ((158.38, 104.38), (158.47, 104.47)), ((158.38, 103.36), (158.38, 104.38))]:
    take_track('Pack+', 'F.Cu', a, c)
for a, c in [((158.28, 106.67), (158.482, 106.468)), ((158.482, 105.452), (158.47, 105.44)), ((158.482, 106.06), (158.482, 105.452)),
             ((158.482, 106.468), (158.482, 106.06)), ((158.39, 108.85), (158.28, 108.85)), ((158.71, 108.53), (158.39, 108.85))]:
    take_track('GND', 'F.Cu', a, c)
take_via('GND', (158.482, 106.06))
take_via('GND', (158.28, 108.86))
for a, c in [((158.71, 109.17), (159.35, 109.17)), ((159.35, 109.17), (159.6, 108.92)), ((159.6, 108.92), (159.6, 107.88)),
             ((159.6, 107.88), (159.35, 107.63)), ((159.35, 107.63), (158.28, 107.63))]:
    take_track('VDD_BAK', 'F.Cu', a, c)

assert len(set(map(id, GONE))) == len(GONE) == 22, len(GONE)
for t in GONE:
    b.Remove(t)
TRACKS = [t for t in TRACKS if all(t is not g for g in GONE)]
p33 = b.GetNetInfo().GetNetItem('+3.3V')
gnd = b.GetNetInfo().GetNetItem('GND')
n = 0
for t in TRACKS:
    if t.GetNetname() == 'VDD_BAK':
        t.SetNet(p33); n += 1
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetNetname() == 'VDD_BAK':
            pd.SetNet(p33); n += 1
for z in b.Zones():
    assert z.GetNetname() != 'VDD_BAK'
print('VDD_BAK -> +3.3V items:', n)

r33 = b.FindFootprintByReference('R33')
pad2 = [p for p in r33.Pads() if p.GetNumber() == '2'][0]
assert pad2.GetNetname() == '+3.3V'
pad2.SetNet(gnd)

def copy_fields(dst, src, value):
    d, s = b.FindFootprintByReference(dst), b.FindFootprintByReference(src)
    d.SetValue(value)
    for fld in s.GetFields():
        name = fld.GetName()
        if name in ('Reference', 'Value', 'Footprint'):
            continue
        for df in d.GetFields():
            if df.GetName() == name:
                df.SetText(fld.GetText())
    print(dst, value, {fl.GetName(): fl.GetText() for fl in d.GetFields() if fl.GetName() not in ('Reference', 'Footprint')})
copy_fields('R33', 'R76', '100K')
copy_fields('R80', 'R77', '10K')
for ref in ('U9', 'C35', 'C29'):
    b.Remove(b.FindFootprintByReference(ref))
b.Save(f)
print('saved')
