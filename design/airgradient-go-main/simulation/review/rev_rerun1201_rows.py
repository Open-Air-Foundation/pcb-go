#!/usr/bin/env python3
"""Add the re-run review rows (REV-23 onward) to review.json.

Reviewer, 2026-12-01: review of the re-run of seven areas on board 842d8600 (root schematic abdac7e8),
the GNSS-only load switch. Idempotent: rows and values with the same names are replaced.
Run from this folder: python3 rev_rerun1201_rows.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "review.json")

VALUES = {
    # GNSS backup against main, board 842d8600
    "VDD_BAK": ("3.3 1.5%", "U9 TPS7A0233PDQNR output, 3.3 V +-1.5 % over temperature (SBVS277C 6.5 p6, VOUT >= 1.5 V)"),
    "IFB_typ": ("5nA", "TPS63802 SLVSEU9D 6.5 p6: IFB 5 nA typ, 100 nA max (the areas used 50 nA +-100 %, so their 'nominal' carries 50 nA)"),
    "I_gps": (0.021, "TAU1113 Tuya 2025-02-24 Table 9 PDF p21: 21 mA, the largest tracking/acquisition figure"),
    "R_gps_path": (0.1936, "U25 RQ1(on) 85 mOhm max at VGS -2.5 V (SLVSBE9E p5) + 61.4 mOhm U25->JP5 + 1 mOhm JP5 + 46.2 mOhm JP5->U18 (pdn-3v3 DC solver on 842d8600, summary re-run section)"),
    "V_uvcut": (2.80, "BQ27742-G1 SLUUAX0C Table 5-3 p60: UV Prot Threshold default 2800 mV, delay 1 s; the lowest cell the default data flash allows"),
    # GNSS supply power-up order (copied from boot-clocks.json, except S_ldo_min)
    "T_del": ("321u", "boot-clocks.json (TPS63802 Tdelay typ, SLVSEU9D p6)"),
    "S_ss": (7000, "boot-clocks.json"),
    "S_ss_max": (9600, "boot-clocks.json"),
    "C_3v3": ("46u", "boot-clocks.json"),
    "C_3v3_min": ("35u", "boot-clocks.json"),
    "R_sleep": ("3.3K", "boot-clocks.json"),
    "V_set": (3.308, "boot-clocks.json"),
    "AVDD_BAK_min": (1.8, "TAU1113 Table 8 PDF p19"),
    "VDD_GPS_min": (2.0, "TAU1113 Table 8 PDF p19"),
    "T_d_ldo": ("75u", "boot-clocks.json (SBVS277C Fig 6-50, 6-54 p16)"),
    "T_d_ldo_max": ("100u", "boot-clocks.json"),
    "S_ldo": (4300, "boot-clocks.json (SBVS277C Fig 6-50, 6-54 p16: about 4.3 V/ms at 1.8 V and 5.0 V out; checked by the reviewer)"),
    "S_ldo_min": (1980, "reviewer: SBVS277C 6.6 p7, row 3.0 V < VOUT <= 5.0 V: tSTR 1600 us max to 90 %; 2.97 V in 1.5 ms after 100 us = 1.98 V/ms. boot-clocks used 2.45 V/ms from the 1.5-3.0 V row (1200 us), the row of the old 2.8 V part"),
    # GNSS off level against U25 leakage
    "R80": ("51K 1%", "netlist 842d8600: R80 51K VDD_SW to GND"),
    "R80_alt": ("10K 1%", "the alternative load-switch F6 offers"),
    "I_lk_u25_max": ("20uA", "TPS27081A SLVSBE9E 6.5 p5: ILOAD 20 uA max at VIN 8 V, TJ 85 C, RR1 10 kOhm, 'specified by design'; the only maximum in the datasheet. U25's R1 is R76 100 kOhm, outside that condition"),
}

ROWS = [
    {"id": "REV-23", "kind": "calc",
     "claim": "Re-run review: typical-unit gap VDD_BAK - VDD_GPS with a full cell, TPS63802 IFB at its typical 5 nA. Settles the three 'nominal' figures: boot-clocks -8 mV, pdn-3v3 -28 mV and load-switch -31 mV (the last two carry IFB 50 nA as nominal)",
     "source": "TAU1113 Tuya 2025-02-24 PDF p22 (printed 20) 5.1: separately supplied AVDD_BAK >= main voltage. SLVSEU9D 6.5 p6 (VFB 500 mV +-1 %, IFB 5 nA typ); SBVS277C 6.5 p6 (+-1.5 %); path R_gps_path at 21 mA. The range here holds IFB at typ; PDN-28 (IFB 0-100 nA) gives the full range -216...+157 mV",
     "expr": "VDD_BAK - ((VFB*(1+R22/R24)+IFB_typ*R22)*k_reg - I_gps*R_gps_path)",
     "min": 0, "unit": "V"},
    {"id": "REV-24", "kind": "calc",
     "claim": "Re-run review: gap VDD_BAK - VDD_GPS at the gauge's default UV cut (2.80 V, U9 in dropout). LSW-62 evaluates the 2.438 V hardware UVP, which review R-07 found unreachable on the default data flash; this is the low-cell figure to quote",
     "source": "TAU1113 PDF p22 5.1; SLUUAX0C Table 5-3 p60 (UV Prot Threshold 2800 mV, 1 s); SBVS277C 6.5 p6 (VDO 310 mV at 200 mA to 125 C -> R_DO9); +3.3V as PDN-01 (IFB 0-100 nA). Pack+ taken equal to the gauge reading (cell-to-Pack+ drop ignored: a few mV at 21 mA)",
     "expr": "min(VDD_BAK, V_uvcut - I_BAK*R_DO9) - ((VFB*(1+R22/R24)+IFB*R22)*k_reg - I_gps*R_gps_path)",
     "min": 0, "unit": "V"},
    {"id": "REV-25", "kind": "sim", "bench": "rev_gnss_order.cir", "meas": "order_corner",
     "claim": "Re-run review: BOOT-33 with the slow U9 start of the 3.3 V part (tSTR row 3.0-5.0 V, 1600 us max) against the fastest +3.3V ramp, cell put in",
     "source": "TAU1113 Figure 4 PDF p22 (backup at 0.8 x 1.8 V >= 0 ms before main at 0.8 x 2.0 V); SBVS277C 6.6 p7. boot-clocks' bench unchanged except S_ldo_min (1.98 instead of 2.45 V/ms)",
     "min": 0, "unit": "s"},
    {"id": "REV-26", "kind": "calc",
     "claim": "Re-run review: VDD_GPS off level with R80 51K at U25's only specified leakage maximum. BOOT-36 passes only on the 2 uA typical (VIN 5 V, 85 C); LSW-38 leaves it GAP",
     "source": "TAU1113 PDF p23 (printed 21) 5.2.2: VDD below 0.3 V before the next power-on. SLVSBE9E 6.5 p5: ILOAD 20 uA max (VIN 8 V, TJ 85 C, RR1 10 kOhm, by design). Harsher than the board in VIN and TJ, milder in RR1 (R76 = 100 kOhm puts Q2's leakage across a 10x larger R1), so not a strict bound either way",
     "expr": "I_lk_u25_max*R80",
     "max": 0.3, "unit": "V"},
    {"id": "REV-27", "kind": "calc",
     "claim": "Re-run review: the same with R80 = 10K (load-switch F6's alternative): meets 0.3 V on the datasheet maximum, with 0.1 V (10 uA) left for D9 reverse leakage and U27 Ioff (no datasheets)",
     "source": "TAU1113 PDF p23 5.2.2; SLVSBE9E 6.5 p5 ILOAD 20 uA max (condition as REV-26)",
     "expr": "I_lk_u25_max*R80_alt",
     "max": 0.3, "unit": "V"},
    {"id": "REV-28", "kind": "review",
     "claim": "Re-run review: the backup rule read against the module's own reference design. Gap with U9 3.3 V: -216...+157 mV with a full cell (half the units below), -0.40...-0.66 V at the 2.80 V UV cut (REV-24). PDF p27 (printed 25) 8.1 note: 'There is no diode between AVDD_BAK and VDD inside the module. The AVDD_BAK can be powered by VDD through an external diode, or an external independent power supply.' Figure 8 draws exactly that: VDD through a diode to AVDD_BAK, plus a cell through 1K, so AVDD_BAK runs one diode drop (or the cell voltage) below VDD while VDD is on. No current path VDD -> AVDD_BAK, so nothing flows back into U9",
     "source": "TAU1113 Tuya 2025-02-24 PDF p22 5.1 against PDF p27 8.1 note and Figure 8 (rendered and read by the reviewer). Open: user decision (accept on this evidence, or AVDD_BAK from +3.3V ahead of U25 with U9 out) and Allystar's answer to review R-02",
     "done": ""},
    {"id": "REV-29", "kind": "review",
     "claim": "Re-run review: U0TXD while the GNSS is off. Tuya asks for 'input mode or high impedance state with a pull-down resistor' (or the port cut off). buses-levels' 'low or high-Z' leaves plain high-Z, which lets MCU_TX float; load-switch's 'input with pull-down' is the datasheet's wording. Driven low is equivalent for D9 (no reverse bias). Either must hold through light and deep sleep, when the GNSS is off longest",
     "source": "TAU1113 Tuya 2025-02-24 PDF p25 (printed 23), text under Table 10; ESP32-C5-MINI-1 v1.4 Table 6-3 p32 (RPD 45 kOhm typ)",
     "done": "2026-12-01 reviewer: read PDF p25. GO firmware rule: U0TXD input with its pull-down (or output low) whenever EN_SW is low, held in sleep; never output high, never floating"},
    {"id": "REV-30", "kind": "calc",
     "claim": "Re-run review, for when the CO read-out is fitted (DNP on 3.1): ANA-CO-01 with U9 now 3.3 V. analog-discretes was not re-run and still carries VDD_BAK 2.8 V",
     "source": "design/parts/LMP91002SDX/part.md: SNIS163B p4 supply 2.7-3.6 V (as ANA-CO-01); SBVS277C 6.5 p6",
     "expr": "VDD_BAK", "min": 2.7, "max": 3.6, "unit": "V"},
    {"id": "REV-31", "kind": "review",
     "claim": "Re-run review, for when the CO read-out is fitted: U9 at 3.3 V is in dropout whenever the cell is below about 3.3 V (2.8 V part: below about 2.9 V), so ANA-CO-08's 30 dB rejection of a Pack+ dip is gone over that part of the discharge. By ANA-CO-08's own ratio (38 uV on AIN1-AIN3 per 4.7 mV on VDD_BAK), a 150 mV dip passed whole gives about 1.2 mV, 1.5 ppm peak at the lowest sensitivity, against the 0.1 ppm resolution; about 0.01 ppm averaged over one 125 ms conversion. ANA-CO-10 scales by 3.3/2.8: 0.34 -> 0.40 ppm at 1 GOhm",
     "source": "ES1-CO-100-01 V1.4 PDF p2 (resolution 0.1 ppm); SBVS277C 7.3.5 p19 (in dropout the output follows the input); analog-discretes summary (ANA-CO-08 figures). Open until the CO block is fitted",
     "done": ""},
    {"id": "REV-32", "kind": "review",
     "claim": "Re-run review: S12 SDA/SCL while EN is held low (shutdown mode, VBB on). Neither document says whether the pins stay high-impedance. If they load the bus, U17 (which holds P7) cannot be reached to release EN; recovery is then only an EXP_RST pulse (IO27, HP core), which releases P7 through R44",
     "source": "Senseair PSP15871 Rev 4 p3 (EN: Low = Shutdown mode), p5 note 1 (use the PDN pin, not POR, for reset); TDE15933 Rev 4 (no mention of EN or shutdown); netlist 842d8600 (S12 on the main I2C bus with U17). Open: bench check at bring-up (P7 low, then read U17 and another part)",
     "done": ""},
    {"id": "REV-33", "kind": "review",
     "claim": "Re-run review: SIF-57's 0.5 mm limit for the U27/C91 ground vias comes from pcb-layout-rules GEN-02, whose source is a JLCPCB blog marked low confidence: not a datasheet, standard or requirement. U27 drives 115200 baud. The row should not FAIL: severity warn, or kind review",
     "source": "~/.claude/skills/pcb-layout-rules/references/jlcpcb-dfm.md GEN-02 ('JLCPCB decoupling blog ~'); si-fast.json SIF-57; ee-review SKILL.md (limits come from outside the design: datasheet, standard, requirement)",
     "done": "2026-12-01 reviewer: read the GEN-02 row and SIF-57's source; agree with si-fast F10 (note)"},
    {"id": "REV-34", "kind": "review",
     "claim": "Re-run review: TAU1113 8.3 asks for VDD routing wider than 0.5 mm. U18 pin 8 is fed by 2.08 mm of 0.3 mm F.Cu plus 1.05 mm of 0.25 mm (same copper on 8c3e6696 and 842d8600; the new In3 0.3 mm and B.Cu 0.2 mm runs feed U27 and C91). About 3-5 mOhm and 2-3 nH: 0.1 mV DC at 21 mA. No area asserted it",
     "source": "TAU1113 Tuya 2025-02-24 PDF p28 (printed 26) 8.3 note 1; segments of net VDD_GPS measured by the reviewer in the snapshot board (sha1 842d8600) and in git HEAD's board (8c3e6696). Open: user acceptance of the deviation",
     "done": ""},
    {"id": "REV-35", "kind": "review",
     "claim": "Re-run review: PDN-31 (reverse current from C29 + C64 into U9 when Pack+ collapses under load) also breaks U9's absolute maximum VOUT <= VIN + 0.3 V while it lasts (about 50 us), not only the 5 % guidance of 7.3.2. Same event with the old TPS7A0228 (not caused by the change); about 11 uJ per event",
     "source": "SBVS277C 6.1 p4 (VOUT max VIN + 0.3 V), 7.3.2 p19; pdn-3v3 PDN-31. Open: measure at bring-up (scope VDD_BAK and Pack+ while pulling the cell during a TX burst); C64 to DNP halves the charge",
     "done": ""},
    {"id": "REV-36", "kind": "review",
     "claim": "Re-run review: USB only, no cell. U9's input is then the charger's BAT pin; whether it holds, cycles (battery-absent detection) or collapses decides VDD_BAK, the backup order at GNSS power-on and further PDN-31-type reverse events. No area computed it (boot-clocks says so)",
     "source": "BQ25628 SLUSEG4C (battery-absent behaviour, not opened here); boot-clocks re-run notes. Open: decide whether GO must run with no cell; if yes, scope Pack+ and VDD_BAK on USB with no cell",
     "done": ""},
    {"id": "REV-37", "kind": "review",
     "claim": "Re-run review: boot-clocks' firmware rule 'check that EEPA is low' before an S12 reset assumes a polarity that PCN16844 does not give (documents/README and CHANGES-v3 section 6 list it as open). The rule should read 'EEPA shows no write in progress (polarity to confirm with Senseair)', with nRDY as the documented fallback (PSP15871 p5 note 5, p7)",
     "source": "Senseair PCN16844 2026-10-07 p1 (EEPA function, no polarity or timing); PSP15871 Rev 4 p5 note 5, p7 (writing time 180 ms max, check nRDY before power-off). Open: Senseair",
     "done": ""},
]


def main():
    d = json.load(open(F))
    notes = d.setdefault("value_notes", {})
    for k, (v, note) in VALUES.items():
        d["values"][k] = v
        notes[k] = note
    stale = {
        "REV-01": "[first run, board 8c3e6696, U9 2.8 V; on 842d8600 read REV-23 and REV-24] ",
        "REV-12": "[first run, board 8c3e6696, TAU1113 TXD straight to U4; on 842d8600 U27 drives U0RXD: buses-levels BUS-83/84] ",
    }
    for a in d["assertions"]:
        tag_ = stale.get(a["id"])
        if tag_ and not a["claim"].startswith("[first run"):
            a["claim"] = tag_ + a["claim"]
    keep = [a for a in d["assertions"] if a["id"] not in {r["id"] for r in ROWS}]
    d["assertions"] = keep + ROWS
    tag = "; rows REV-23 onward: re-run review 2026-12-01, board 842d8600, root schematic abdac7e8"
    if tag not in d["board"]:
        d["board"] += tag
    with open(F, "w") as fh:
        json.dump(d, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(f"review.json: {len(d['assertions'])} rows")


if __name__ == "__main__":
    main()
