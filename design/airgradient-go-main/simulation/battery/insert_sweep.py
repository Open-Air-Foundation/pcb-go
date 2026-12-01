#!/usr/bin/env python3
"""Sweep the assumed values of the insertion benches and find the worst case for BAT-01 to BAT-12.

The cell's and holder's inductance, the cell's resistance at MHz, two board loop inductances, Q6's
threshold and the speed of U3's DSG pump are not in any document, so each is swept over a plausible
range (L_cell 10 to 300 nH; 1 uH is run as a stress bound and reported apart). Three cases:
  cold  insert_cell.cir: uncharged board, then U3's CHG and DSG pumps start (Pack+, U5, SYS, U19)
  warm  insert_warm.cir: the board still holds V0 with Q6 on and Q3 off (U3 dropped out)
  v2    insert_cell.cir with Q6 replaced by copper, as on the v2 board (comparison only)
Writes insert_sweep.csv (every run) and insert_sweep.txt (worst cases), and insert_sweep.png when
matplotlib is there. Values not swept come from battery.json.

usage: python3 insert_sweep.py [--ngspice PATH] [--jobs N] [--fixes]
  --fixes runs the candidate fixes of FIXES instead and writes insert_fix.txt
"""
import argparse
import concurrent.futures as cf
import csv
import itertools
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUMBER = re.compile(r"^(?P<num>[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)(?P<pre>[pnuµmRkKMG]?)")
SI = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "": 1.0, "R": 1.0, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}
MEAS = re.compile(r"^\s*([a-z_][a-z0-9_]*)\s*=\s*([-+]?[0-9.]+(?:e[-+]?[0-9]+)?)", re.M | re.I)

SWEEP_COMMON = {
    "L_cell": [10e-9, 30e-9, 100e-9, 300e-9],         # cell + holder clips, assumed plausible range
    "R_int_lo": [0.020, 0.045],                       # cell resistance at MHz: 45 mOhm spec max, 20 assumed
    "L_ext": [15e-9, 60e-9],                          # cell-to-plane loop round the cut-out, assumed
    "L_batm": [15e-9, 60e-9],                         # U3's BAT- track, assumed
    "q6": ["nhalf", "nhalf_vtlo"],                    # VGS(th) 1.0 V typ, 0.7 V min (SLPS494C p3)
}
L_STRESS = 1e-6                                       # outer bound, reported apart, not used for the worst case
SWEEP_COLD = {"R_cp": [7.6e3, 16e3]}                  # tFETON 67 us min / 140 us typ into 4 nF (SLUSBV9D 6.8)
SWEEP_WARM = {"V0_warm": [1.0, 1.2, 1.4, 1.7, 2.0, 2.4]}
EXTRA_MEAS = """
.meas tran x_srn_max  MAX par('max(v(srp),v(srn))-v(vss)')
.meas tran x_vpwr_max MAX par('max(v(vpwr),v(vbat))-v(vss)')
.meas tran x_batp_max MAX par('v(batpc)-v(gnde)')
"""


def num(raw):
    if isinstance(raw, (int, float)):
        return float(raw)
    m = NUMBER.match(str(raw).strip().split()[0].split("/")[0])
    return float(m.group("num")) * SI[m.group("pre")] if m else None


def base_values():
    data = json.loads((HERE / "battery.json").read_text())
    return {k: num(v) for k, v in data["values"].items() if num(v) is not None}


FIXES = {   # candidate fixes for the re-insertion overshoot (BAT-03), as edits of board_bat.inc
    "as built": lambda t: t,
    "C5, C10 tied to VPWR (after R9) instead of BAT+":
        lambda t: t.replace("Cc5     batp  srn", "Cc5     vpwr  srn").replace("Cc10    srp   batp", "Cc10    srp   vpwr"),
    "C5, C10 tied to VSS instead of BAT+":
        lambda t: t.replace("Cc5     batp  srn", "Cc5     vss   srn").replace("Cc10    srp   batp", "Cc10    srp   vss"),
    "snubber 1 ohm + 2 x 1 uF in series, BAT+ to VSS at U3":
        lambda t: t + "\nRsn batp sn1 1\nCsn1 sn1 sn2 1u\nCsn2 sn2 vss 1u\n",
}


def run_one(job, ngspice, mod=None):
    case, params = job
    vals = dict(BASE)
    q6 = params.get("q6", "nhalf")
    for k, v in params.items():
        if k == "L_cell":
            vals["L_cell_cold"] = vals["L_cell_warm"] = v
        elif k != "q6":
            vals[k] = v
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "battery.values.inc").write_text("".join(f".param {k}={v!r}\n" for k, v in vals.items()))
        shutil.copy(HERE / "csd83325l.lib", tmp)
        inc = (HERE / "board_bat.inc").read_text()
        if case.startswith("v2"):
            inc = re.sub(r"^M6a .*$", "Rq6byp  cellm batm 1m", inc, flags=re.M)
            inc = re.sub(r"^M6b .*$", "", inc, flags=re.M)
        else:
            inc = re.sub(r"^(M6[ab]\s+\S+\s+\S+\s+\S+\s+)nq6\b", r"\g<1>" + q6, inc, flags=re.M)
        if mod:
            inc = mod(inc)
        (tmp / "board_bat.inc").write_text(inc)
        bench = (HERE / ("insert_warm.cir" if case.startswith("warm") else "insert_cell.cir")).read_text()
        if case.startswith("v2"):   # insertion only: stop before the pumps start
            bench = bench.replace(".tran 1n {t_stop} 0 2n uic", ".tran 1n 40u 0 1n uic")
        bench = bench.replace("\n.end", EXTRA_MEAS + "\n.end")
        (tmp / "bench.cir").write_text(bench)
        out = subprocess.run([ngspice, "-b", "bench.cir"], cwd=tmp, capture_output=True, text=True, timeout=300)
    meas = {k.lower(): float(v) for k, v in MEAS.findall(out.stdout + out.stderr)}
    return case, params, meas


def run_fixes(args):
    """Each candidate fix over the plausible grid: warm re-insertion and cold insertion, worst U3 pin."""
    grid = dict(SWEEP_COMMON, q6=["nhalf_vtlo"], R_int_lo=[0.020])
    keys = list(grid)
    lines = ["insert_sweep.py --fixes: worst highest U3 pin over VSS (limit 5.5 V, SLUSBV9D 6.1) over L_cell "
             "10-300 nH, L_ext and L_batm 15/60 nH, Q6 VGS(th) 0.7 V, cell 20 mOhm", ""]
    for name, mod in FIXES.items():
        res = {}
        for case, extra in (("warm", {"V0_warm": SWEEP_WARM["V0_warm"]}), ("cold", {"R_cp": [7.6e3]})):
            g = dict(grid, **extra)
            ks = list(g)
            combos = [dict(zip(ks, c)) for c in itertools.product(*(g[k] for k in ks))]
            with cf.ThreadPoolExecutor(args.jobs) as ex:
                out = list(ex.map(lambda p: run_one((case, p), args.ngspice, mod), combos))
            vals = [(m.get("u3_pin_max_warm", m.get("u3_pin_max")), m.get("x_vpwr_max")) for _, _, m in out]
            res[case] = (max(v[0] for v in vals), max(v[1] for v in vals))
        lines.append(f"{name:55s} re-insertion {res['warm'][0]:.3f} V (VPWR/BAT {res['warm'][1]:.3f}),"
                     f" cold insertion {res['cold'][0]:.3f} V")
    (HERE / "insert_fix.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ngspice", default=shutil.which("ngspice") or "ngspice")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--fixes", action="store_true", help="run the candidate fixes of FIXES and write insert_fix.txt")
    ap.add_argument("--plot-only", action="store_true", help="redraw insert_sweep.png from insert_sweep.csv")
    args = ap.parse_args()
    global BASE
    BASE = base_values()
    if args.fixes:
        return run_fixes(args)
    if args.plot_only:
        return plot(list(csv.DictReader(open(HERE / "insert_sweep.csv"))))
    jobs = []
    for case, extra in (("cold", SWEEP_COLD), ("warm", SWEEP_WARM), ("v2", {})):
        grid = dict(SWEEP_COMMON, **extra)
        if case == "v2":
            grid.pop("q6")
        keys = list(grid)
        for combo in itertools.product(*(grid[k] for k in keys)):
            jobs.append((case, dict(zip(keys, combo))))
        stress = dict(grid, L_cell=[L_STRESS])
        for combo in itertools.product(*(stress[k] for k in keys)):
            jobs.append((case + "-stress", dict(zip(keys, combo))))
    rows = []
    with cf.ThreadPoolExecutor(args.jobs) as ex:
        for case, params, meas in ex.map(lambda j: run_one(j, args.ngspice), jobs):
            u3 = meas.get("u3_pin_max_warm", meas.get("u3_pin_max"))
            rows.append({"case": case, **{k: params.get(k, "") for k in
                         ("L_cell", "R_int_lo", "L_ext", "L_batm", "q6", "R_cp", "V0_warm")},
                         "u3_pin_max": u3, "srp_srn_max": meas.get("x_srn_max"),
                         "vpwr_vbat_max": meas.get("x_vpwr_max"), "batp_c75_max": meas.get("x_batp_max"),
                         "pack_max": meas.get("pack_max"), "sys_max": meas.get("sys_max"),
                         "i_cell_max": meas.get("i_cell_max_warm", meas.get("i_cell_max")),
                         "q6_vgs_min": meas.get("q6_vgs_min"), "q6_vds_max": meas.get("q6_vds_max"),
                         "t_over_scd": meas.get("t_over_scd")})
    fields = list(rows[0])
    with open(HERE / "insert_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    lines = [f"insert_sweep.py: {len(rows)} runs (battery.json values, swept: "
             + ", ".join(f"{k} {v}" for k, v in dict(SWEEP_COMMON, **SWEEP_COLD, **SWEEP_WARM).items()) + ")", ""]
    failed = [r for r in rows if r["u3_pin_max"] is None]
    if failed:
        lines.append(f"{len(failed)} runs gave no result: {failed[:3]}")
    for case in ("cold", "warm", "v2", "cold-stress", "warm-stress", "v2-stress"):
        rs = [r for r in rows if r["case"] == case and r["u3_pin_max"] is not None]
        lines.append(f"== {case}: {len(rs)} runs")
        for key in ("u3_pin_max", "srp_srn_max", "vpwr_vbat_max", "pack_max", "sys_max", "i_cell_max", "t_over_scd"):
            vals = [r for r in rs if r[key] is not None]
            if not vals:
                continue
            worst = max(vals, key=lambda r: r[key])
            lines.append(f"  max {key:14s} {worst[key]:.4g}  at " + ", ".join(
                f"{k}={worst[k]}" for k in ("L_cell", "R_int_lo", "L_ext", "L_batm", "q6", "R_cp", "V0_warm") if worst[k] != ""))
        over = [r for r in rs if r["u3_pin_max"] > 5.5]
        lines.append(f"  runs with a U3 pin over 5.5 V: {len(over)} of {len(rs)}")
        for L in SWEEP_COMMON["L_cell"] + [L_STRESS]:
            sub = [r["u3_pin_max"] for r in rs if r["L_cell"] == L]
            if sub:
                lines.append(f"    L_cell {L * 1e9:6.0f} nH: U3 pin {min(sub):.3f} to {max(sub):.3f} V")
    (HERE / "insert_sweep.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    plot(rows)


def plot(rows):
    """insert_sweep.png from the rows (also: --plot-only, from insert_sweep.csv)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    for r in rows:
        for k in ("L_cell", "u3_pin_max"):
            r[k] = float(r[k]) if r[k] not in ("", None) else None
    fig, ax = plt.subplots(figsize=(6.4, 4))
    for case, style in (("cold", "o-"), ("warm", "s-"), ("v2", "^--")):
        xs = SWEEP_COMMON["L_cell"] + [L_STRESS]
        ys = [max((r["u3_pin_max"] for r in rows if r["case"] in (case, case + "-stress") and r["L_cell"] == L
                   and r["u3_pin_max"]), default=None) for L in xs]
        ax.plot([x * 1e9 for x in xs], ys, style, label={"cold": "v3, cold insertion + DSG turn-on",
                                                          "warm": "v3, re-insertion onto a charged board",
                                                          "v2": "Q6 replaced by copper (v2 topology)"}[case])
    ax.axhline(5.5, color="k", lw=0.8, ls=":")
    ax.text(11, 5.55, "U3 abs max 5.5 V (SLUSBV9D 6.1)", fontsize=8)
    ax.set_xscale("log")
    ax.axvspan(450, 1100, color="0.9", lw=0)
    ax.text(480, 6.3, "stress bound", fontsize=8)
    ax.set_xlabel("cell + holder inductance L_cell (nH, assumed)")
    ax.set_ylabel("highest U3 pin over VSS (V)")
    ax.set_title("worst over R_int, L_ext, L_batm, Q6 VGS(th), DSG speed, V0", fontsize=9)
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(True, which="both", lw=0.3)
    fig.tight_layout()
    fig.savefig(HERE / "insert_sweep.png", dpi=110)


if __name__ == "__main__":
    main()
