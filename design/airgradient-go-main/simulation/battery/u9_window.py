"""GNSS backup supply against its main supply over the cell's discharge, GO main 3.1, board 842d8600 (2026-12-01).

usage: python3 u9_window.py            (writes u9_window.txt beside this file)

Question (review R-02, TAU1113 module datasheet, Tuya 2025-02-24, PDF p22 §5.1): a separately supplied AVDD_BAK must
be greater than or equal to the main voltage. On this board:
  VDD_BAK = U9 TPS7A0233PDQNR output (3.3 V, from Pack+), or Pack+ less U9's dropout once Pack+ is too low;
  VDD_GPS = +3.3V (U8 TPS63802) less the plane to U25, U25, VDD_SW copper, JP5 and VDD_GPS copper.
Pack+ = the cell voltage as the gauge reads it (BAT to VSS) less R8, Q3 and the copper to Pack+ at the system current.

Every number comes from the two assertion files (pdn-3v3.json, battery.json) or is named below as assumed. Results are
calculated, not measured. The cell specification (Cowon INR18490NP A0) has no discharge curve, so the window is given
in volts, not as a share of capacity.
"""
from __future__ import annotations

import itertools
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---- U8, +3.3V (pdn-3v3.json PDN-01: TPS63802 SLVSEU9D p6 VFB 0.5 V +-1 %, IFB 5 nA typ / 100 nA max; p7 regulation)
VFB, R22, R24 = 0.5, 511e3, 91e3
TOL_VFB, TOL_R, TOL_REG = 0.01, 0.01, 0.004
IFB_TYP, IFB_MAX = 5e-9, 100e-9
# ---- path to U18 VCC (DC solver on 842d8600, pcb-eco-2026-12-01/checks/new.txt)
DV33_PLANE = (0.0, 4.8e-3)          # +3.3V U8 to every load: 4.8 mV at 0.81 A (new.txt); 0 at light load
I_GPS = (0.016, 0.021)              # TAU1113 Table 9, PDF p21: 16-21 mA at 3.3 V (tracking / acquisition)
R_U25 = (0.032, 0.085)              # TPS27081A SLVSBE9E p1: 32 mOhm typ at VGS -4.5 V; p5: 85 mOhm max at -2.5 V
R_SW_JP5, R_JP, R_GPS = 0.0614, 0.001, 0.0462   # new.txt: VDD_SW U25->JP5 61.4 mOhm, VDD_GPS JP5->U18 46.2 mOhm
# ---- U9 (TPS7A02 SBVS277C p6)
V9, TOL_V9 = 3.3, 0.015             # accuracy over temperature, VOUT >= 1.5 V, -40 to 125 C
DV9_LINE = 0.005                    # line regulation, VOUT(nom) + 0.5 V <= VIN <= 6.0 V
R_DO9 = 0.270 / 0.200               # VDO 270 mV max at 200 mA, 3.3 V <= VOUT <= 5.0 V, -40 to 85 C; Eq 1 p19
I_BAK = 15e-6                       # TAU1113 Table 9 PDF p21: AVDD_BAK standby 15 uA at 3.3 V
# ---- battery side, gauge sense point to Pack+ (battery.json: R8, RQ_max_2V5, R_batp_cu, R_rs_cu, R_pack_cu, R_gnd_cu)
R_G2P = 0.005 + 0.023 + 0.0039 + 0.0043 + 0.0116 + 0.0018
I_AVG = (0.0, 0.1, 0.3)             # ASSUMED average cell current with the GNSS on: 0 / 0.1 / 0.3 A (ESP32 active, SPS30 on)
# ---- where the cell stops (cell-voltage thresholds as the gauge reads them)
FULL = 4.20                         # Cowon INR18490NP A0 p4 item 4.5 (4.20 +- 0.05 V)
SHIP = 2.90                         # GO firmware ship mode (firmware-core-go go_power.h:427), not a datasheet value
UV_FW = 2.80                        # BQ27742 SLUUAX0C Table 5-3 p60, UV Prot Threshold default
UVP_HW = 2.438                      # BQ27742 SLUSBV9D Table 1 p4 (Prot OV Config 0x07)


def v33(vfb, r22, r24, ifb, kreg):
    return (vfb * (1 + r22 / r24) + ifb * r22) * kreg


def vgps(v, igps, ru25, plane):
    return v - plane - igps * (ru25 + R_SW_JP5 + R_JP + R_GPS)


def corners():
    """VDD_GPS lowest and highest over every corner; U9's band."""
    vals = []
    for vfb, r22, r24, kreg, ifb in itertools.product((VFB * (1 - TOL_VFB), VFB * (1 + TOL_VFB)),
                                                      (R22 * (1 - TOL_R), R22 * (1 + TOL_R)),
                                                      (R24 * (1 - TOL_R), R24 * (1 + TOL_R)),
                                                      (1 - TOL_REG, 1 + TOL_REG), (0.0, IFB_MAX)):
        v = v33(vfb, r22, r24, ifb, kreg)
        vals += [vgps(v, I_GPS[1], R_U25[1], DV33_PLANE[1]), vgps(v, I_GPS[0], R_U25[0], DV33_PLANE[0])]
    return min(vals), max(vals)


def main() -> int:
    out = []
    p = out.append
    gps_lo, gps_hi = corners()
    gps_nom_typ = vgps(v33(VFB, R22, R24, IFB_TYP, 1.0), sum(I_GPS) / 2, sum(R_U25) / 2, sum(DV33_PLANE) / 2)
    gps_nom_mid = vgps(v33(VFB, R22, R24, IFB_MAX / 2, 1.0), sum(I_GPS) / 2, sum(R_U25) / 2, sum(DV33_PLANE) / 2)
    b_lo = V9 * (1 - TOL_V9) - DV9_LINE
    b_hi = V9 * (1 + TOL_V9) + DV9_LINE
    p("GNSS backup (VDD_BAK, U9 TPS7A0233P) against its main supply (VDD_GPS at U18), board 842d8600, calculated")
    p("")
    p("1. Both regulators regulating (cell high enough for U9)")
    p(f"   VDD_BAK  {V9:.4f} V nominal, {b_lo:.4f} .. {b_hi:.4f} V (SBVS277C p6: +-1.5 %, line 5 mV)")
    p(f"   VDD_GPS  {gps_nom_typ:.4f} V nominal with IFB 5 nA typ ({gps_nom_mid:.4f} V with IFB 50 nA, the PDN-01 nominal),"
      f" {gps_lo:.4f} .. {gps_hi:.4f} V over every corner")
    p(f"   VDD_BAK - VDD_GPS: nominal {V9 - gps_nom_typ:+.4f} V (IFB 5 nA) / {V9 - gps_nom_mid:+.4f} V (IFB 50 nA);"
      f" corners {b_lo - gps_hi:+.4f} .. {b_hi - gps_lo:+.4f} V   (rule: >= 0, TAU1113 PDF p22)")
    # Monte Carlo, ASSUMED distributions (uniform over each tolerance band); no datasheet gives distributions
    rnd = random.Random(20261201)
    for label, ifb_draw in (("IFB 5 nA (typ)", lambda: IFB_TYP), ("IFB uniform 0-100 nA", lambda: rnd.uniform(0, IFB_MAX))):
        n, bad = 20000, 0
        for _ in range(n):
            v = v33(VFB * rnd.uniform(1 - TOL_VFB, 1 + TOL_VFB), R22 * rnd.uniform(1 - TOL_R, 1 + TOL_R),
                    R24 * rnd.uniform(1 - TOL_R, 1 + TOL_R), ifb_draw(), rnd.uniform(1 - TOL_REG, 1 + TOL_REG))
            g = vgps(v, rnd.uniform(*I_GPS), rnd.uniform(*R_U25), rnd.uniform(*DV33_PLANE))
            b = V9 * rnd.uniform(1 - TOL_V9, 1 + TOL_V9) + rnd.uniform(-DV9_LINE, DV9_LINE)
            bad += b < g
        p(f"   share of units with VDD_BAK < VDD_GPS at a full cell, uniform tolerances assumed, {label}: {100 * bad / n:.0f} %")
    p("")
    p("2. Cell voltage (as the gauge reads it) below which U9 is in dropout and VDD_BAK follows Pack+")
    p(f"   Pack+ = Vcell - I x {R_G2P * 1e3:.1f} mOhm (R8, Q3 at VGS 2.5-2.9 V, BAT+ / BAT+_RS / Pack+ copper, GND copper)")
    p(f"   U9 dropout at {I_BAK * 1e6:.0f} uA: {I_BAK * R_DO9 * 1e6:.0f} uV (270 mV / 200 mA, Eq 1 p19)")
    hdr = f"   {'I cell (assumed)':>18s} {'U9 leaves regulation':>22s} {'rule broken below: every unit':>30s} {'nominal unit':>13s} {'worst unit':>11s}"
    p(hdr)
    for i in I_AVG:
        drop = I_BAK * R_DO9 + i * R_G2P
        p(f"   {i:16.2f} A {b_lo + drop:9.3f} .. {b_hi + drop:.3f} V {gps_lo + drop:27.3f} V {gps_nom_typ + drop:11.3f} V"
          f" {gps_hi + drop:9.3f} V")
    p("")
    p("3. Against the cell's operating window (gauge reading)")
    p(f"   full {FULL:.2f} V; GO firmware ship mode below {SHIP:.2f} V; gauge UV {UV_FW:.2f} V (default); hardware UVP {UVP_HW:.3f} V")
    span = FULL - SHIP
    for i in I_AVG:
        drop = I_BAK * R_DO9 + i * R_G2P
        lo_every = gps_lo + drop
        p(f"   I {i:.2f} A: every unit breaks the rule below {lo_every:.3f} V, down to ship mode {SHIP:.2f} V:"
          f" {lo_every - SHIP:.3f} V = {100 * (lo_every - SHIP) / span:.0f} % of the {span:.2f} V span from full to ship mode."
          f" Gap at {SHIP:.2f} V: {SHIP - drop - gps_hi:+.3f} .. {SHIP - drop - gps_lo:+.3f} V")
    p(f"   The nominal unit (VDD_BAK - VDD_GPS {V9 - gps_nom_typ:+.4f} V with IFB 5 nA) breaks it over the whole span, by a few mV"
      f" above a {gps_nom_typ:.2f} V cell and by more below it; the worst unit ({b_lo - gps_hi:+.3f} V) breaks it over the whole span;")
    p(f"   only a unit whose U9 sits high and U8 low keeps VDD_BAK >= VDD_GPS, and then only down to {gps_lo:.2f} V + I x R.")
    p("   Share of capacity: not computable, the cell specification has no discharge curve (volts are not capacity).")
    p("")
    p("4. VDD_BAK where the cell stops (U9 in dropout), against the TAU1113 backup range 1.8-3.63 V (Table 8, PDF p19)")
    for name, v in (("ship mode", SHIP), ("gauge UV", UV_FW), ("hardware UVP", UVP_HW)):
        p(f"   {name:13s} {v:.3f} V: VDD_BAK {v - I_BAK * R_DO9 - max(I_AVG) * R_G2P:.3f} .. {v - I_BAK * R_DO9:.3f} V")
    p("")
    p("5. Pack+ cut while the system draws current (cell pulled, or U3 opens DSG at its UV cut): reverse current into U9")
    p("   U9 is in dropout or regulating with its pass FET on; as Pack+ falls below VDD_BAK the output capacitors C29 + C64")
    p("   discharge back through U9 into Pack+ (SBVS277C 7.3.2 p19: limit reverse current to 5 % of 200 mA = 10 mA, short).")
    c_bak = 2e-6 * 0.85                                  # C29 + C64, 1 uF 50 V 0402, k_1u 0.85 (pdn-3v3.json, assumed)
    c_ps = 10e-6 * 0.6 + 1e-6 * 0.85 + 20e-6 * 0.6 + 1e-6 * 0.85 + 22e-6 * 0.65   # C22, C35, C4 + C11, C66, C38
    p(f"   C29 + C64 effective {c_bak * 1e6:.2f} uF; Pack+, SYS and U8 input (C22, C35, C4, C11, C66, C38) {c_ps * 1e6:.1f} uF")
    p(f"   {'system current':>15s} {'Pack+ slew':>11s} {'reverse current':>16s} {'with C at +-20 %':>17s} {'time 3.3 -> 1.3 V':>18s}")
    for i in (0.05, 0.1, 0.2, 0.5, 1.28):
        slew = i / c_ps
        p(f"   {i:13.2f} A {slew / 1e3:8.1f} V/ms {c_bak * slew * 1e3:13.1f} mA {c_bak * 1.2 * i / (c_ps * 0.8) * 1e3:14.1f} mA"
          f" {2.0 * c_ps / i * 1e6:15.0f} us")
    p(f"   charge pushed back through U9 from 3.3 V to 1.3 V: {c_bak * 2.0 * 1e6:.1f} uC, whatever the current")
    (HERE / "u9_window.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
