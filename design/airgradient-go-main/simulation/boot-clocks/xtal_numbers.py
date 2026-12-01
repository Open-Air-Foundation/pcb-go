"""The 32.768 kHz crystal's numbers from boot-clocks.json values and xtal_cap.json (the field solve).

Prints: load capacitance at nominal and over the corners, pullability, the offset against each CL Epson
lists, the temperature extremes, the drive-level bound and the critical transconductance.
usage: python3 xtal_numbers.py [boot-clocks.json] [xtal_cap.json] > xtal_numbers.txt
"""
import itertools, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
vals = json.load(open(sys.argv[1] if len(sys.argv) > 1 else HERE / 'boot-clocks.json'))['values']
fd = json.load(open(sys.argv[2] if len(sys.argv) > 2 else HERE / 'xtal_cap.json'))
p = 1e-12
C87 = C88 = 8.2 * p
tolC = 0.25 * p                      # C1579 +-0.25 pF (part.md)
cbP, cbN, cPN = fd['C_P_to_ground_pF'] * p, fd['C_N_to_ground_pF'] * p, fd['C_PN_mutual_pF'] * p
C1, C0 = 3.4e-15, 1.0e-12             # FC-135R p2 typ
R1 = 50e3                             # FC-135R p2 max
w = 2 * math.pi * 32768


def CL(c87, c88, sP, sN, cpn):
    return (c87 + sP) * (c88 + sN) / (c87 + sP + c88 + sN) + cpn


def ppm(cl, spec):
    return 1e6 * (C1 / 2) * (1 / (C0 + cl) - 1 / (C0 + spec))


mod = {'C_IN': (1.5 * p, 2.0 * p, 2.5 * p), 'C_mod': (0.3 * p, 0.55 * p, 0.8 * p), 'C_body': (0.0, 0.15 * p, 0.3 * p)}
side_nom = sum(v[1] for v in mod.values())
print(f"field solve (xtal_cap.json, grid {fd['grid']['dxy_mm']} mm, mask {fd['grid']['mask']}):")
print(f"  board copper to ground: P {cbP/p:.3f} pF, N {cbN/p:.3f} pF; P to N {cPN/p:.4f} pF")
print(f"  module side per node at nominal (C_IN 2.0 + C_mod 0.55 + C_body 0.15): {side_nom/p:.2f} pF")
sP, sN = cbP + side_nom, cbN + side_nom
cl0 = CL(C87, C88, sP, sN, cPN)
print(f"  total stray per node: P {sP/p:.2f} pF, N {sN/p:.2f} pF; lumped (series of the two) {sP*sN/(sP+sN)/p:.2f} pF")
print(f"\nCL at nominal: {cl0/p:.3f} pF  (target 6 pF)")
lo = hi = cl0
for a, b, g in itertools.product((-1, 1), (-1, 1), (-0.04, 0.04)):
    v = CL(C87 + a * tolC, C88 + b * tolC, cbP * (1 + g) + side_nom, cbN * (1 + g) + side_nom, cPN)
    lo, hi = min(lo, v), max(hi, v)
print(f"CL over C87/C88 +-0.25 pF and the field solve +-4 %: {lo/p:.3f} to {hi/p:.3f} pF")
lo2 = hi2 = cl0
for a, b, g, *m in itertools.product((-1, 1), (-1, 1), (-0.04, 0.04), *[(v[0], v[2]) for v in mod.values()]):
    s = sum(m)
    v = CL(C87 + a * tolC, C88 + b * tolC, cbP * (1 + g) + s, cbN * (1 + g) + s, cPN)
    lo2, hi2 = min(lo2, v), max(hi2, v)
print(f"CL adding the assumed module-side spreads (C_IN 1.5-2.5, C_mod 0.3-0.8, C_body 0-0.3 pF): {lo2/p:.3f} to {hi2/p:.3f} pF")
S = C1 / (2 * (C0 + cl0) ** 2)
print(f"\npullability at CL {cl0/p:.2f} pF: {S*1e6*p:.1f} ppm/pF  (from FC-135R p2 C1 3.4 fF, C0 1.0 pF typ)")
for spec in (6, 7, 9, 12.5):
    print(f"offset at 25 C if Y1 is CL {spec:>4} pF: nominal {ppm(cl0, spec*p):+6.1f} ppm; design corners {ppm(hi, spec*p):+6.1f} to {ppm(lo, spec*p):+6.1f}; "
          f"with module spreads {ppm(hi2, spec*p):+6.1f} to {ppm(lo2, spec*p):+6.1f} ppm")
for T, Ti in ((-40, 30), (-40, 20), (85, 20), (85, 30)):
    print(f"turnover term at {T:+} C, Ti {Ti} C: {-0.04*(T-Ti)**2:+.0f} ppm (B -0.04 ppm/C^2 max)")
print("\ndrive level, ST AN2867 form DL = ESR (pi f Ctot Vpp)^2 / 2, Ctot = load on the input pin, ESR 50 kOhm max:")
for V in (3.31, 3.6, 1.0, 0.6):
    for ctot in (C87 + sP, C87 + tolC + cbP * 1.04 + 3.6 * p):
        dl = R1 * (math.pi * 32768 * ctot * V) ** 2 / 2
        print(f"  Vpp {V:4.2f} V, Ctot {ctot/p:5.2f} pF: {dl*1e6:.3f} uW")
ctot_max = C87 + tolC + cbP * 1.04 + 3.6 * p
vpp_lim = math.sqrt(2 * 0.5e-6 / R1) / (math.pi * 32768 * ctot_max)
print(f"  0.5 uW is reached at Vpp {vpp_lim:.2f} V with the largest load ({ctot_max/p:.2f} pF)")
gm = 4 * R1 * w ** 2 * (C0 + cl0) ** 2
gm_ref = 4 * 70e3 * w ** 2 * (C0 + (12 * p + sP) / 2) ** 2
print(f"\ncritical gm (4 ESR w^2 (C0+CL)^2): this board {gm*1e6:.2f} uA/V; Espressif reference (70 kOhm, 12 pF caps, same stray) {gm_ref*1e6:.2f} uA/V; ratio {gm/gm_ref:.3f}")
