"""Bus capacitance, rise times, pull-up window and always-connected currents of GO main 3.1, from the routed copper
(bus_geom.json, touch_geom.json, xsec.json) and datasheet figures. Writes the board-derived values into the 'values' of
buses-levels.json (only the keys listed in DERIVED; everything else in that file is left alone) and prints a report.

usage: python3 bus_calc.py > bus_calc.txt
"""
import json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
geo = json.load(open(HERE / "bus_geom.json"))
touch = json.load(open(HERE / "touch_geom.json"))
xs = json.load(open(HERE / "xsec.json"))
AJ = HERE / "buses-levels.json"
doc = json.load(open(AJ))
V = doc["values"]


def num(name):
    """Nominal of a value in buses-levels.json (sheet notation allowed)."""
    raw = str(V[name]).split()[0]
    si = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "K": 1e3, "k": 1e3, "M": 1e6, "R": 1}
    for k, f in si.items():
        if raw.endswith(k):
            return float(raw[:-1]) * f
        if k in raw and k in "KMR":
            a, b = raw.split(k)
            return float(a + "." + b) * f
    return float(raw)


def tol(name):
    t = [s for s in str(V[name]).split() if s.endswith("%")]
    return float(t[0][:-1]) / 100 if t else 0.0


def pf(x):
    return "%.1fp" % (x * 1e12) if x < 1e-9 else "%.3gp" % (x * 1e12)


D = {}
for net, tag in (("/SDA", "SDA"), ("/SCL", "SCL")):
    g = geo[net]
    for c in ("lo", "hi"):
        D["C_cu_%s_%s" % (tag, c)] = g["C_copper_%s_pF" % c] * 1e-12
        D["C_via_%s_%s" % (tag, c)] = g["C_vias_%s_pF" % c] * 1e-12
        D["C_pad_%s_%s" % (tag, c)] = g["C_pads_%s_pF" % c] * 1e-12
for net, tag in (("/Sensors/PM_SDA", "SDA"), ("/Sensors/PM_SCL", "SCL")):
    g = geo[net]
    for c in ("lo", "hi"):
        D["C_pm_%s_%s" % (tag, c)] = (g["C_copper_%s_pF" % c] + g["C_vias_%s_pF" % c] + g["C_pads_%s_pF" % c]) * 1e-12
# touch pad board copper (2 layers, 1.0 mm): microstrip over the far side's pour, with/without coplanar pour
for net, tag in (("/SDA", "SDA"), ("/SCL", "SCL")):
    L = touch[net]["total_mm"]
    for c in ("lo", "hi"):
        cpm = xs["rows"]["touch|0.250"][c]["C_pF_mm"] * 1e-12
        vias = touch[net]["vias"] * (0.15e-12 if c == "lo" else 0.4e-12)       # 1.0 mm board via, assumed
        D["C_touch_cu_%s_%s" % (tag, c)] = cpm * L + vias
for net, tag in (("/EXP_INT", "EXP_INT"), ("/CHG_INT", "CHG_INT"), ("/EXP_RST", "EXP_RST"), ("/U0TXD", "U0TXD"),
                 ("/MCU_TX", "MCU_TX"), ("/MCU_RX", "MCU_RX"), ("/U0RXD", "U0RXD"), ("/INT", "INT"), ("/EN_SW", "EN_SW")):
    g = geo[net]
    D["C_%s_hi" % tag] = (g["C_copper_hi_pF"] + g["C_vias_hi_pF"] + g["C_pads_hi_pF"]) * 1e-12
# added 2026-12-01 (board 842d8600): both ends of the range, since a coupling check divides by the victim's C
for net, tag in (("/S12_EN", "S12_EN"), ("Net-(D9-A)", "D9A"), ("/GNSS/GNSS_TXD", "GNSS_TXD"), ("/MCU_TX", "MCU_TX")):
    g = geo[net]
    for c in ("lo", "hi"):
        D["C_%s_%s" % (tag, c)] = (g["C_copper_%s_pF" % c] + g["C_vias_%s_pF" % c] + g["C_pads_%s_pF" % c]) * 1e-12
DERIVED = sorted(D)

# sums the benches use (the calc rows add the same terms explicitly)
FITTED_DFLT = ["U3", "U5", "U10", "U12", "U13", "U14", "U16", "U20"]      # no pin figure: UM10204 Table 9
for tag in ("SDA", "SCL"):
    for c in ("lo", "hi"):
        u17 = num("Cpin_U17_%s_%s" % (tag, c))
        onboard = D["C_cu_%s_%s" % (tag, c)] + D["C_via_%s_%s" % (tag, c)] + D["C_pad_%s_%s" % (tag, c)]
        pins = num("Cpin_U4_%s" % c) + u17 + len(FITTED_DFLT) * num("Cpin_dflt_%s" % c) + num("Cpin_U15_%s" % c)
        touchb = num("C_cable_%s" % c) + D["C_touch_cu_%s_%s" % (tag, c)] + num("Cpin_CAP1203_%s" % c)
        sps = D["C_pm_%s_%s" % (tag, c)] + num("C_cable_%s" % c) + num("Cpin_SPS30_%s" % c)
        D["Cb_%s_%s" % (tag, c)] = onboard + pins + touchb + (sps if c == "hi" else 0.0)
        D["Cb_%s_%s_parts" % (tag, c)] = {"copper": onboard, "pins": pins, "touch": touchb, "sps30": sps if c == "hi" else 0.0}

for k in DERIVED + ["Cb_SDA_hi", "Cb_SCL_hi", "Cb_SDA_lo", "Cb_SCL_lo"]:
    V[k] = "%.4gp" % (D[k] * 1e12)
json.dump(doc, open(AJ, "w"), indent=1, ensure_ascii=False)

print("GO main 3.1, slow buses: values written into buses-levels.json:", ", ".join(DERIVED + ["Cb_*"]))
print()
print("Bus capacitance per line (lo = er 4.16, no neighbour, typ pins, U15 off; hi = er 4.6, +10 % coupling, max pins, SPS30 switched in)")
for tag in ("SCL", "SDA"):
    for c in ("lo", "hi"):
        p = D["Cb_%s_%s_parts" % (tag, c)]
        print("  %s %s: copper+vias+pads %s, pins %s, touch board+cable %s, SPS30 path %s -> Cb %s"
              % (tag, c, pf(p["copper"]), pf(p["pins"]), pf(p["touch"]), pf(p["sps30"]), pf(D["Cb_%s_%s" % (tag, c)])))
print("  routed: SDA %.1f mm %d vias, SCL %.1f mm %d vias; touch board SDA %.1f mm, SCL %.1f mm"
      % (geo["/SDA"]["total_mm"], len(geo["/SDA"]["vias"]), geo["/SCL"]["total_mm"], len(geo["/SCL"]["vias"]),
         touch["/SDA"]["total_mm"], touch["/SCL"]["total_mm"]))
print()
r = num("R26"); rt = tol("R26")
print("Rise time 0.8473 Rp Cb (UM10204 Table 10; 30-70 %%), Rp %s +-%.0f %%:" % (V["R26"], rt * 100))
for tag in ("SCL", "SDA"):
    lo = 0.8473 * r * (1 - rt) * D["Cb_%s_lo" % tag]; hi = 0.8473 * r * (1 + rt) * D["Cb_%s_hi" % tag]
    print("  %s: %.0f to %.0f ns   (Sm 1000 ns; BQ27742 and CAP1203 300 ns at any clock)" % (tag, lo * 1e9, hi * 1e9))
cbmax = max(D["Cb_SDA_hi"], D["Cb_SCL_hi"]); v33 = num("V_3V3") * (1 + tol("V_3V3"))
print()
print("Pull-up window at Cb %s, VDD %.3f V:" % (pf(cbmax), v33))
print("  Rp max for Sm 1000 ns: %.2f kOhm; for 300 ns (BQ27742 p11, CAP1203 p8): %.2f kOhm" % (1e-6 / (0.8473 * cbmax) / 1e3, 300e-9 / (0.8473 * cbmax) / 1e3))
print("  Rp min UM10204 7.1 (0.4 V at 3 mA): %.2f kOhm" % ((v33 - 0.4) / 3e-3 / 1e3))
print("  Rp min for the BQ27742's VOL point (0.4 V at 1 mA, SLUSBV9D p7): %.2f kOhm" % ((v33 - 0.4) / 1e-3 / 1e3))
ron = num("Ron_gauge")
print("  Rp min so the BQ27742 (as %.0f Ohm) stays under the LP5036 VIL 0.40 V (SLVSEH1B p8; BQ25628 0.42 V): %.2f kOhm" % (ron, ron * (v33 / 0.40 - 1) / 1e3))
print("  Cb at which 300 ns and the gauge's 0.4 V at 1 mA both hold: %.0f pF" % (300e-9 / (0.8473 * (v33 - 0.4) / 1e-3) * 1e12))
for rp in (4.7e3, 3.3e3, 2.7e3, 2.2e3, 1.8e3):
    vol = v33 * ron / (ron + rp)
    print("   Rp %.1fk: t_r(hi) %.0f ns, gauge low %.3f V (LP5036 VIL 0.40), line low current %.2f mA"
          % (rp / 1e3, 0.8473 * rp * cbmax * 1e9, vol, v33 / rp * 1e3))
print()
tau = num("R30") * (1 + tol("R30")) * D["Cb_SCL_hi"]
print("SCL high time at 100 kHz with equal 5 us halves (assumed), worst-case bus (tau %.0f ns):" % (tau * 1e9))
print("  measured at 0.7 VDD (UM10204, S12, TCA6408A): %.2f us; at 0.8 Vdd_IO (LIS2DH12 Table 8): %.2f us; limit 4.0 us"
      % ((5e-6 - math.log(1 / 0.3) * tau) * 1e6, (5e-6 - math.log(1 / 0.2) * tau) * 1e6))
for f in (90e3, 80e3):
    print("  at %.0f kHz: %.2f us / %.2f us" % (f / 1e3, (0.5 / f - math.log(1 / 0.3) * tau) * 1e6, (0.5 / f - math.log(1 / 0.2) * tau) * 1e6))
print()
print("Idle-high with every fitted pin's datasheet leakage on one line: %.1f uA -> %.3f V at VDD %.3f V (LIS2DH12 VIH 0.8 VDD_IO = %.3f V)"
      % (num("Ileak_SDA_max") * 1e6, num("V_3V3") * (1 - tol("V_3V3")) - num("Ileak_SDA_max") * r * (1 + rt),
         num("V_3V3") * (1 - tol("V_3V3")), 0.8 * num("V_3V3") * (1 - tol("V_3V3"))))
print()
# always-connected paths (deep sleep, ESP32 pads as inputs or holding their idle level)
v = num("V_3V3")
sa0 = v / num("R_sa0_pu")
paths = [
    ("LIS2DH12 SA0 tied to GND against its internal pull-up (Rev 6 Table 3 p9), until CTRL_REG0 = 0x90", sa0),
    ("U25 R76 + R77 through Q2 while VDD_SW is on (TPS27081A p1 Figure: R1 to VIN, R2 to GND via Q2)", v / (num("R76") + num("R77"))),
    ("R33 while EN_SW is driven low (VDD_SW off)", v / num("R33")),
    ("I2C pull-ups on an idle bus: datasheet maximum leakage, both lines", 2 * num("Ileak_SDA_max")),
    ("I2C pull-ups on an idle bus: typical (nA leakage)", 2e-8),
    ("S12 COMSEL tied to GND against its internal pull-up (PSP15871 p3): value not given", float("nan")),
]
print("Always-connected paths in sleep (no standby budget in requirements.md or SPEC-SHEET.md):")
for t, i in paths:
    print("  %-104s %s" % (t, "unknown" if math.isnan(i) else "%.1f uA" % (i * 1e6)))
on = sa0 + v / (num("R76") + num("R77"))
off = sa0 + v / num("R33")
print("  sum, VDD_SW on: %.0f uA (SA0 %.0f); VDD_SW off: %.0f uA (SA0 %.0f); plus up to %.0f uA of datasheet-maximum bus leakage"
      % (on * 1e6, sa0 * 1e6, off * 1e6, sa0 * 1e6, 2 * num("Ileak_SDA_max") * 1e6))
print("  with the SA0 pull-up disconnected by firmware: VDD_SW on %.1f uA, off %.1f uA" % ((on - sa0) * 1e6, (off - sa0) * 1e6))
print("  lines that cost 33 uA (100K) or 0.70 mA (4.7K) only while held low: EXP_INT, CHG_INT, INT, EN_PM1, ePaper CS/DC, QON_3V3, EXP_RST, SDA, SCL")
