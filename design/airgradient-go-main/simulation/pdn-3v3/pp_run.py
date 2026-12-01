"""Every power net of the GO main board at its design current: drop, loss, tracks, vias, density maps.

Port of 2026-11-24 (re-layout C, board 87cd1e67) to revision 3.1 (commit 35a7ebf, board sha1 8c3e6696), where every
power net is routed: the +3.3V distribution, VDD_SW, the jumper nodes, the buzzer and the ground returns are solved
too. A net whose pads are not joined by copper is still listed as not routed and skipped. Added for 3.1: the buzzer's
peak from 0.132 A to 0.25 A (analog-discretes agent's sweep of U6/Q4/D6), the drop at each +3.3V load terminal in the
all-on case, U8 to U25 (the switched rail's source) alone, and the S12's supply chain
(U8 to U25, U25's on-resistance, VDD_SW to JP4, the jumper's bridge, VDD_S12 to U16). VBUS from F1 to R35 (not
fitted) stays: the copper the ORing's VIN1 would see if R35 were fitted.

usage: python3 pp_run.py board.json OUT     (board.json of tools/dump.py; writes OUT.json and OUT.npz)

Two cases. CHARGE: USB in, the charger at its input limit and at 2 A into the cell, everything on. BATTERY: no USB,
a 3.0 V cell, everything on. A net is solved in the case in which it carries the most.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from pp_copper import RHO, THICK, NetCopper, barrel_area

K_CU = 0.385                # W/(mm K), copper

# Currents, amps, and where each figure is from
I_USB = 2.27                # input current limit, R21 1.1 k: 2.05 / 2.27 / 2.50 A (R-V3-16, BQ25628 KILIM)
I_CHG = 2.0                 # charge current into the cell (R-V3-16; BQ25628 maximum)
I_SPS = 0.08                # SPS30 on +5V through PMID and Q1 (R-V3-16: "0.08 A PMID")
V_SYS_CHG = 3.6             # SYS while a low cell charges; the buck's output current is largest here
V_CELL = 3.0                # open-circuit voltage of the cell in the BATTERY case
ETA = 0.90                  # TPS63802 near 1 A and the charger's buck, a round low figure (power-path-2026-11-06)
V_33 = 3.31                 # R-V3-13

I_BUZ = 0.25                # U6 through Q4: 2.7 kHz half-duty pulses, 198 mA nominal, 135-250 mA over corners
                            # (simulation/analog-discretes/buzzer_sweep.txt, buzzer.cir); R-V3-13 carried 0.132 A

LOADS_33 = {                # peak load of each pad on +3.3V
    ("U4", "3"): (0.426, "ESP32-C5-MINI-1, 5 GHz 802.11a TX peak (power-path-2026-11-06)"),
    ("LED1", "1"): (0.0221, "LP5036 full scale 7.35 mA x 3 colours (R-V3-23)"),
    ("LED2", "1"): (0.0221, ""), ("LED3", "1"): (0.0221, ""), ("LED4", "1"): (0.0221, ""),
    ("U20", "40"): (0.010, "assumed (power-path-2026-11-06)"),
    ("U6", "1"): (I_BUZ, "buzzer peak, worst corner of simulation/analog-discretes/buzzer_sweep.txt (was 0.132 A, R-V3-13)"),
    ("FPC1", "15"): (0.015, "ePaper logic, assumed (power-path-2026-11-06)"), ("FPC1", "16"): (0.015, ""),
    ("L3", "1"): (0.030, "ePaper boost, average, assumed (power-path-2026-11-06)"),
    ("U26", "4"): (0.040, "NAND program, assumed (power-path-2026-11-06); on the memory module since R-V3-47"),
    ("U15", "9"): (0.001, ""), ("CN2", "1"): (0.001, "touch pad board"),
    ("JP7", "1"): (0.001, "U17 through JP7"), ("JP8", "1"): (0.001, "U14 through JP8"),
}
LOADS_SW = {                # the switched rail: jumper pad 1, the part behind it, its supply pads, amps
    "JP1": ("VDD_SGP", [("U10", "5")], 0.0072, "SGP41 conditioning, maximum (datasheet v1.0)"),
    "JP2": ("VDD_SHT", [("U12", "3")], 0.001, "SHT4x measuring, heater not used"),
    "JP3": ("VDD_SPL", [("U13", "1"), ("U13", "10")], 0.001, "SPL07"),
    "JP4": ("VDD_S12", [("U16", "2")], 0.020, "S12 peak (PSP15871 Rev 4)"),
    "JP5": ("VDD_GPS", [("U18", "8")], 0.021, "TAU1113 acquisition (Tuya datasheet)"),
}
I_SW = sum(v[2] for v in LOADS_SW.values())
I_33 = sum(v[0] for v in LOADS_33.values()) + I_SW
GND_OF = {"LED1": "U20", "LED2": "U20", "LED3": "U20", "LED4": "U20", "U6": "Q4", "L3": "R43", "JP7": "U17", "JP8": "U14"}

R_U25 = 0.085               # TPS27081A RDS(on) max at VGS -2.5 V (SLVSBE9E p5); its gate gets 0.91 x +3.3V (design/parts/TPS27081ADDCR)
R_JP = 0.001                # a jumper's 0.5 mm copper strip over its 0.3 mm gap, about 0.3 mOhm, rounded up

# Series parts between the cell and U8, ohms (power-path-2026-11-06; F2 and Q6 from R-V3-42, R-V3-15)
SERIES = dict(cell=0.05, F2=0.060, Q6=0.0099 * 1.3, R8=0.005, Q3=0.0099 * 1.3, batfet=0.015 * 1.3, U19=0.066, R32=0.05)


def u8_input(copper: float) -> tuple[float, float]:
    """Input current of U8 and its input voltage in the BATTERY case, with this much copper in the way."""
    amps = 1.0
    for _ in range(40):
        vin = V_CELL - (sum(SERIES.values()) + copper) * amps
        amps = V_33 * I_33 / (ETA * vin)
    return amps, vin


def pads_of(board: dict, net: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for f in board["fps"]:
        for p in f["pads"]:
            if p["net"] == net and p["layers"]:
                out.setdefault(f["ref"], []).append(p["n"])
    return out


def via_rise(amps: float, drill: float) -> float:
    """IPC-2221 rise of a via barrel taken as an outer conductor of its cross-section, in K."""
    return (abs(amps) / (0.048 * (barrel_area(drill) * 1550.0) ** 0.725)) ** (1 / 0.44)


def runs(tracks: list[dict], floor: float) -> list[dict]:
    """Chains of track pieces of one width on one layer that each rise more than floor kelvin by IPC-2221.
    'rise' is IPC-2221 for a long track at the chain's largest current; 'rise_short' is what a chain of this length
    can reach above its ends; 'est' is the smaller of the two."""
    hot = [t for t in tracks if t["rise"] > floor]
    parent = list(range(len(hot)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    ends: dict[tuple, int] = {}
    for i, t in enumerate(hot):
        for p in (t["a"], t["b"]):
            key = (t["layer"], t["w"], round(p[0] / 0.03), round(p[1] / 0.03))
            if key in ends:
                parent[find(i)] = find(ends[key])
            ends[key] = i
    groups: dict[int, list[dict]] = {}
    for i, t in enumerate(hot):
        groups.setdefault(find(i), []).append(t)
    out = []
    for g in groups.values():
        top = max(g, key=lambda t: t["amps"])
        length = sum(math.dist(t["a"], t["b"]) for t in g)
        thick = THICK[top["layer"]]
        dens = top["amps"] / (top["w"] * thick)
        out.append(dict(layer=top["layer"], w=top["w"], amps=top["amps"], rise=top["rise"], length=length,
                        at=top["a"], density=dens,
                        watts=sum(t["amps"] ** 2 * RHO * math.dist(t["a"], t["b"]) / (t["w"] * thick) for t in g),
                        # a run heated evenly between two cold ends rises at its middle by J2 rho L2 / 8k at most
                        rise_short=dens ** 2 * RHO * length ** 2 / (8 * K_CU)))
    for r in out:       # a chain of 5 mm or more is taken as a long track: its ends are tracks too, not cold copper
        r["est"] = r["rise"] if r["length"] >= 5.0 else min(r["rise"], r["rise_short"])
    return sorted(out, key=lambda r: -r["est"])


def main() -> int:
    board = json.loads(Path(sys.argv[1]).read_text())
    out_path = Path(sys.argv[2])
    results: list[dict] = []
    maps: dict[str, np.ndarray] = {}

    skipped: list[tuple[str, str, str]] = []

    def run(case: str, label: str, net: str, inject: list, cell: float = 0.05, basis: str = "") -> dict | None:
        try:
            r = NetCopper(board, net, cell).solve(inject)
        except ValueError as e:
            skipped.append((case, label, str(e)))
            print(f"{case:7s} {label:34s} not routed yet: {e}")
            return None
        through = sum(a for a in r["amps"].values() if a > 0)
        worst = max(r["drop"].values())
        rec = dict(case=case, label=label, net=net, basis=basis, amps=through, drop=worst, ohms=worst / through,
                   watts=r["watts"], drops=r["drop"], sinks=r["amps"], nodes=r["nodes"], cell=cell,
                   runs=runs(r["tracks"], 1.0)[:8], necks=sorted(runs(r["tracks"], 10.0), key=lambda q: -q["rise"])[:6],
                   vias=[dict(v, rise=via_rise(v["amps"], v["drill"])) for v in sorted(r["vias"], key=lambda v: -v["amps"])[:6]],
                   n_vias=len(r["vias"]), widths=sorted({(t["layer"], t["w"]) for t in r["tracks"]}))
        key = f"{len(results)}"
        for layer, m in r["maps"].items():
            maps[f"{key}|{layer}"] = m["density"]
            maps[f"{key}|{layer}|at"] = np.array([m["x0"], m["y0"], m["h"]])
            maps[f"{key}|{layer}|heat"] = m["heat"]
        rec["tracks"] = [(t["layer"], t["w"], *t["a"], *t["b"], t["amps"]) for t in r["tracks"]]
        rec["all_vias"] = [(v["x"], v["y"], v["drill"], v["amps"], v["watts"]) for v in r["vias"]]
        rec["layers"] = list(r["maps"])
        results.append(rec)
        hot = rec["runs"][0] if rec["runs"] else None
        neck = rec["necks"][0] if rec["necks"] else None
        via = rec["vias"][0] if rec["vias"] else None
        print(f"{case:7s} {label:34s} {through:5.2f} A  {worst * 1e3:6.1f} mV  {rec['ohms'] * 1e3:6.1f} mOhm  {r['watts'] * 1e3:6.1f} mW"
              + (f" | run {hot['layer']} {hot['w']:.2f} mm {hot['amps']:.2f} A {hot['length']:.1f} mm: {hot['est']:.1f} K" if hot else "")
              + (f" | neck {neck['layer']} {neck['w']:.2f} mm {neck['amps']:.2f} A {neck['length']:.1f} mm: IPC {neck['rise']:.0f} K, at most {neck['rise_short']:.1f} K" if neck else "")
              + (f" | via {via['drill']} {via['amps']:.2f} A, IPC {via['rise']:.0f} K" if via else ""))
        return rec

    one = lambda ref, n: [(ref, n)]
    # ---- CHARGE
    i_sys_chg = V_33 * I_33 / (ETA * V_SYS_CHG)
    i_coil = I_CHG + i_sys_chg
    run("CHARGE", "USB1 to F1", "Net-(F1-Pad1)", [("USB1.A4B9", one("USB1", "A4B9"), -I_USB / 2), ("USB1.B4A9", one("USB1", "B4A9"), -I_USB / 2), ("F1", one("F1", "1"), I_USB)],
        basis="input limit 2.27 A typical (R21), half in each pair of contacts")
    run("CHARGE", "VBUS: F1 to charger", "VBUS", [("F1", one("F1", "2"), -I_USB), ("U5", one("U5", "18"), I_USB), ("at C12", one("C12", "2"), 0.0), ("at C30", one("C30", "2"), 0.0)],
        basis="input limit 2.27 A typical (R21)")
    run("CHARGE", "SW: charger to L1", "/SW", [("U5", one("U5", "16"), -i_coil), ("L1", one("L1", "1"), i_coil)],
        basis=f"2 A charge plus the system at SYS {V_SYS_CHG} V")
    run("CHARGE", "SYS: L1 to charger and U19", "SYS", [("L1", one("L1", "2"), -i_coil), ("U5", one("U5", "9"), I_CHG), ("U19", one("U19", "6"), i_sys_chg)],
        basis="coil current; 2 A of it goes back into U5 for the cell")
    run("CHARGE", "Pack+: charger to Q3", "Pack+", [("U5", one("U5", "8"), -I_CHG), ("Q3", [("Q3", "A2"), ("Q3", "C2")], I_CHG), ("at C22", one("C22", "2"), 0.0), ("at C72", one("C72", "1"), 0.0)],
        basis="charge current 2 A")
    run("CHARGE", "BAT+_RS: Q3 to R8", "/BAT+_RS", [("Q3", [("Q3", "A1"), ("Q3", "C1")], -I_CHG), ("R8", one("R8", "2"), I_CHG)], basis="charge current 2 A")
    run("CHARGE", "BAT+: R8 to cell contact", "/BAT+", [("R8", one("R8", "1"), -I_CHG), ("BT1", one("BT1", "1"), I_CHG)], basis="charge current 2 A")
    run("CHARGE", "BT1-: cell contact to F2", "/BT1-", [("BT1", one("BT1", "2"), -I_CHG), ("F2", one("F2", "1"), I_CHG)], basis="charge current 2 A")
    run("CHARGE", "CELL-: F2 to Q6", "/CELL-", [("F2", one("F2", "2"), -I_CHG), ("Q6", [("Q6", "A1"), ("Q6", "C1")], I_CHG)], basis="charge current 2 A")
    run("CHARGE", "BAT-: Q6 to the net tie", "/BAT-", [("Q6", [("Q6", "A2"), ("Q6", "C2")], -I_CHG), ("NT1", one("NT1", "1"), I_CHG)], basis="charge current 2 A")
    run("CHARGE", "VBUS: F1 to R35 (option, 1 A)", "VBUS", [("F1", one("F1", "2"), -1.0), ("R35", one("R35", "1"), 1.0)],
        basis="R35 not fitted; with it fitted VIN1 would carry the system load from USB, about 1 A")
    run("CHARGE", "PMID: charger to Q1", "PMID", [("U5", one("U5", "17"), -I_SPS), ("Q1", [("Q1", "4"), ("Q1", "7")], I_SPS)], basis="SPS30 0.08 A")
    run("CHARGE", "+5V: Q1 to CN1", "+5V", [("Q1", [("Q1", n) for n in ("1", "2", "5", "6", "8")], -I_SPS), ("CN1", one("CN1", "1"), I_SPS)], basis="SPS30 0.08 A")

    # ---- BATTERY: the copper of the battery side is known from CHARGE (ohms scale), so U8's input follows
    copper = sum(r["ohms"] for r in results if r["net"] in ("Pack+", "/BAT+_RS", "/BAT+", "/BT1-", "/CELL-", "/BAT-"))
    i_u8, vin = u8_input(copper + 0.02)
    i_boost = 5.0 * I_SPS / (ETA * V_CELL)
    print(f"\n+3.3V load {I_33 * 1e3:.0f} mA ({I_SW * 1e3:.0f} mA of it behind U25). BATTERY case: battery-side copper {copper * 1e3:.0f} mOhm, "
          f"U8 input {i_u8:.2f} A at {vin:.2f} V, SPS30 boost {i_boost:.2f} A, cell {i_u8 + i_boost:.2f} A. CHARGE case: coil {i_coil:.2f} A\n")
    run("BATTERY", "SYS: charger to U19", "SYS", [("U5", one("U5", "9"), -i_u8 - i_boost), ("U19", one("U19", "6"), i_u8), ("L1", one("L1", "2"), i_boost), ("at C4", one("C4", "2"), 0.0), ("at C66", one("C66", "2"), 0.0)],
        basis="U8 input at a 3.0 V cell, everything on")
    run("BATTERY", "U19 to R32", "Net-(C28-Pad2)", [("U19", [("U19", "2"), ("U19", "7")], -i_u8), ("R32", one("R32", "1"), i_u8)], basis="U8 input")
    run("BATTERY", "R32 to U8 VIN", "Net-(U8-EN)", [("R32", one("R32", "2"), -i_u8), ("U8", one("U8", "10"), i_u8)], basis="U8 input")
    run("BATTERY", "U8 to L2 (L1 pin)", "Net-(U8-L1)", [("U8", one("U8", "9"), -i_u8), ("L2", one("L2", "1"), i_u8)], basis="U8 input, average")
    run("BATTERY", "L2 to U8 (L2 pin)", "Net-(U8-L2)", [("L2", one("L2", "2"), -i_u8), ("U8", one("U8", "7"), i_u8)], basis="U8 input, average")
    inject = [("U8", one("U8", "6"), -I_33)] + [(f"{ref}.{n}", one(ref, n), a) for (ref, n), (a, _) in LOADS_33.items()] + [("U25", one("U25", "4"), I_SW)]
    r33 = run("BATTERY", "+3.3V: U8 to every load", "+3.3V", inject, basis=f"all on, {I_33 * 1e3:.0f} mA peak")
    run("BATTERY", "+3.3V: U8 to U4 alone", "+3.3V", [("U8", one("U8", "6"), -0.426), ("U4.3", one("U4", "3"), 0.426)], basis="Wi-Fi TX peak alone")
    if r33:
        print("        drop at each +3.3V load, all on (mV): " + ", ".join(f"{k} {v * 1e3:.1f}" for k, v in sorted(r33["drops"].items(), key=lambda kv: -kv[1])))
    r25 = run("BATTERY", "+3.3V: U8 to U25 alone", "+3.3V", [("U8", one("U8", "6"), -I_SW), ("U25", one("U25", "4"), I_SW)], basis="the switched rail's loads at their peaks")
    run("BATTERY", "+3.3V: U8 to U6 (buzzer) alone", "+3.3V", [("U8", one("U8", "6"), -I_BUZ), ("U6", one("U6", "1"), I_BUZ)], basis="buzzer peak 0.25 A")
    rsw = run("BATTERY", "VDD_SW: U25 to the jumpers", "VDD_SW", [("U25", [("U25", "2"), ("U25", "3")], -I_SW)] + [(jp, one(jp, "1"), v[2]) for jp, v in LOADS_SW.items()],
        basis="the five switched parts at their peaks")
    run("BATTERY", "VDD_SW: U25 to JP5 (GNSS) alone", "VDD_SW", [("U25", [("U25", "2"), ("U25", "3")], -0.021), ("JP5", one("JP5", "1"), 0.021)], basis="TAU1113 0.021 A")
    rjp = {}
    for jp, (net, pads, amps, why) in LOADS_SW.items():
        rjp[jp] = run("BATTERY", f"{net}: {jp} to {pads[0][0]}", net, [(jp, one(jp, "2"), -amps), (pads[0][0], pads, amps)], basis=why)
    if r33 and rsw and rjp.get("JP4"):
        d = [("U8 to U25.4, all on", r33["drops"]["U25"]), ("U25 on-resistance (R_U25 at I_SW)", R_U25 * I_SW),
             ("VDD_SW U25 to JP4.1, all switched on", rsw["drops"]["JP4"]), ("JP4 bridge", R_JP * LOADS_SW["JP4"][2]),
             ("VDD_S12 JP4.2 to U16.2", rjp["JP4"]["drop"])]
        print("        S12 supply chain, DC, mV: " + "; ".join(f"{k} {v * 1e3:.2f}" for k, v in d) + f"; total {sum(v for _, v in d) * 1e3:.2f}")
    run("BATTERY", "VDD_EXP: JP7 to U17", "VDD_EXP", [("JP7", one("JP7", "2"), -0.001), ("U17", [("U17", "14"), ("U17", "15")], 0.001)], basis="TCA6408A")
    run("BATTERY", "VDD_ACC: JP8 to U14", "VDD_ACC", [("JP8", one("JP8", "2"), -0.001), ("U14", [("U14", "9"), ("U14", "10")], 0.001)], basis="LIS2DH12")
    run("BATTERY", "VDD_CN3: JP6 to CN3 (per 0.1 A)", "VDD_CN3", [("JP6", one("JP6", "2"), -0.1), ("CN3", one("CN3", "5"), 0.1)], basis="no cable in the product; 0.1 A to give the resistance")
    run("BATTERY", "VDD_BAK: U9 to U18", "VDD_BAK", [("U9", one("U9", "1"), -0.001), ("U18", one("U18", "6"), 0.001)], basis="GNSS backup, microamps")
    run("BATTERY", "Buzzer: U6 to Q4", "Net-(Q4-C)", [("U6", one("U6", "2"), -I_BUZ), ("Q4", one("Q4", "3"), I_BUZ)], basis="buzzer peak 0.25 A")
    run("BATTERY", "Pack+: Q3 to U9 (GNSS backup LDO)", "Pack+", [("Q3", [("Q3", "A2"), ("Q3", "C2")], -0.001), ("U9", [("U9", "3"), ("U9", "4")], 0.001)], basis="TPS7A02, microamps; 1 mA to give the resistance")

    # ---- ground, both cases: each load returns at its own ground pads
    gnd = pads_of(board, "GND")
    def returns() -> dict[str, float]:
        back: dict[str, float] = {}
        for (ref, _), (a, _) in LOADS_33.items():
            back[GND_OF.get(ref, ref)] = back.get(GND_OF.get(ref, ref), 0.0) + a
        for jp, (_, pads, a, _) in LOADS_SW.items():
            back[pads[0][0]] = back.get(pads[0][0], 0.0) + a
        return back
    def ground(case: str, label: str, extra: dict[str, float], basis: str) -> None:
        amps = {ref: -a for ref, a in returns().items()}        # a return puts current into the plane
        for ref, a in extra.items():
            amps[ref] = amps.get(ref, 0.0) + a
        first = min(amps, key=lambda k: amps[k])
        order = [first] + [k for k in amps if k != first]
        run(case, label, "GND", [(ref, [(ref, n) for n in gnd[ref]], amps[ref]) for ref in order], cell=0.1, basis=basis)
    ground("BATTERY", "GND: every return to the net tie", {"U8": -(i_u8 - I_33), "CN1": -I_SPS, "U5": -(i_boost - I_SPS), "NT1": i_u8 + i_boost},
           "all on from a 3.0 V cell")
    ground("CHARGE", "GND: cell and loads back to USB", {"NT1": -I_CHG, "U8": -(i_sys_chg - I_33), "CN1": -I_SPS, "USB1": I_USB,
                                                          "U5": I_CHG + i_sys_chg + I_SPS - I_USB}, "2 A charge, everything on")

    out_path.with_suffix(".json").write_text(json.dumps(dict(
        results=results, loads_33={f"{k[0]}.{k[1]}": v for k, v in LOADS_33.items()}, loads_sw=LOADS_SW,
        currents=dict(I_USB=I_USB, I_CHG=I_CHG, I_SPS=I_SPS, I_33=I_33, I_SW=I_SW, i_coil=i_coil, i_sys_chg=i_sys_chg, i_u8=i_u8,
                      vin_u8=vin, i_boost=i_boost, copper_battery_side=copper),
        via=dict(plate=0.018, ohms_03=RHO * 0.799 / barrel_area(0.3), ohms_02=RHO * 0.799 / barrel_area(0.2)),
        drops_33={k: v for k, v in r33["drops"].items()} if r33 else {}, skipped=skipped), indent=1))
    np.savez_compressed(out_path.with_suffix(".npz"), **maps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
