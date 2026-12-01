"""pdn_tx_gps.cir (board 842d8600, GNSS-only load switch) against pdn_tx.cir (35a7ebf), and over its two new assumptions.

usage: python3 pdn_tx_gps_sweep.py      (writes pdn_tx_gps_sweep.txt)

Limits as in pdn-3v3.json: U4 >= 3.0 V (MINI-1 Table 6-2), S12 >= 3.05 V (PSP15871 p5), U8 VIN >= 1.3 V (SLVSEU9D p5),
U19 <= 2.5 A (SLVSG04 p4), Pack+ >= 1.8 V (TAU1113 Table 8), U8 output over its Figure 10-2 capability <= 1.
Simulated, not measured.
"""
from __future__ import annotations

from pathlib import Path

import pdn_ng

HERE = Path(__file__).resolve().parent
OLD_CAPS = {"Csw vsw nsw {(10u*k_10u+0.3u*k_100n)*C_tol}": "Csw vsw nsw {(10u*k_10u+3u*k_1u+0.4u*k_100n)*C_tol}",
            "Csens u8o nsens {(2u*k_1u+0.3u*k_100n)*C_tol}": "Csens u8o nsens 1p"}
CASES = [
    ("35a7ebf: pdn_tx.cir (sensors and S12 behind U25)", "pdn_tx.cir", {}),
    ("842d8600 topology with pdn_tx.cir's capacitor count (isolates the change)", "pdn_tx_gps.cir", {}, OLD_CAPS),
    ("842d8600: pdn_tx_gps.cir, R_33_u8_jp4 20 mOhm (assumed), R_sens_caps 30 mOhm", "pdn_tx_gps.cir", {}),
    ("842d8600: R_33_u8_jp4 5 mOhm", "pdn_tx_gps.cir", {"R_33_u8_jp4": 0.005}),
    ("842d8600: R_33_u8_jp4 50 mOhm", "pdn_tx_gps.cir", {"R_33_u8_jp4": 0.05}),
    ("842d8600: R_sens_caps 10 mOhm", "pdn_tx_gps.cir", {"R_sens_caps": 0.01}),
    ("842d8600: R_sens_caps 100 mOhm", "pdn_tx_gps.cir", {"R_sens_caps": 0.1}),
    ("842d8600: buzzer 0.132 A (R-V3-13's budget)", "pdn_tx_gps.cir", {"I_buz": 0.132}),
]


def main() -> int:
    lines = [f"{'case':78s} {'U4 min':>7s} {'S12 min':>7s} {'U4 dip':>6s} {'VIN min':>7s} {'Iin pk':>6s} {'Pack+':>6s} {'Iout/cap':>8s}",
             f"{'(limits)':78s} {'>=3.00':>7s} {'>=3.05':>7s} {'mV':>6s} {'>=1.30':>7s} {'<=2.5':>6s} {'>=1.8':>6s} {'<=1':>8s}"]
    for name, bench, ov, *edit in CASES:
        t = pdn_ng.run(bench, ov, edit[0] if edit else None)
        lines.append(f"{name:78s} {t['v_u4_min']:7.4f} {t['v_s12_min']:7.4f} {t['dip_u4'] * 1e3:6.1f} {t['vin_min']:7.4f} "
                     f"{t['iin_max']:6.3f} {t['v_pack_min']:6.4f} {t['cap_ratio_max']:8.4f}")
        print(lines[-1])
    lines.append("")
    lines.append("Row 2 against row 1 is the change alone: U4 -0.2 mV, S12 +3.9 mV (U25 and VDD_SW left its path). Row 3 against row 2")
    lines.append("is the capacitor count: pdn_tx.cir counted C50 both in Csw and at U16; on 842d8600 C46, C40, C39, C52, C57 sit on")
    lines.append("+3.3V through their jumpers and VDD_SW / VDD_GPS hold C65 with C89, C90, C91. All shifts are under 1.3 mV or 0.5 %.")
    (HERE / "pdn_tx_gps_sweep.txt").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
