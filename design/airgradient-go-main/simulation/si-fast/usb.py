"""USB D+/D- on the 3.1 copper: differential impedance of the routed geometry (2D field solve on the stack-up), length
and skew from R27/R28 to USB1's pins, uncoupled length, and the capacitance each line carries (D7/D8, pads, copper, U4).
  python3 usb.py BOARD.json paths.json OUTDIR
Port of the USB lines of check-2026-11-26-c6b06365/sig_calc.py (IPC-2141 closed form) to the field solver (fd2d.py)."""
import collections
import json
import math
import os
import sys

import numpy as np

import fd2d

D = json.load(open(sys.argv[1]))
P = json.load(open(sys.argv[2]))
OUT = sys.argv[3]
COUPLE_MAX = 0.55            # mm edge gap still counted as coupled (project_rules.dru usb_pair_gap max)


def coupled_runs(na="/USB_D+", nb="/USB_D-"):
    """Pieces of na with a parallel piece of nb on the same layer: overlap interval along the na piece, edge gap."""
    tp = [t for t in D["tracks"] if t["net"] == na]
    tm = [t for t in D["tracks"] if t["net"] == nb]
    out = []
    for a in tp:
        (x1, y1), (x2, y2) = a["a"], a["b"]
        La = math.hypot(x2 - x1, y2 - y1)
        if La < 0.05:
            continue
        ux, uy = (x2 - x1) / La, (y2 - y1) / La
        for b in tm:
            if b["layer"] != a["layer"]:
                continue
            (bx1, by1), (bx2, by2) = b["a"], b["b"]
            Lb = math.hypot(bx2 - bx1, by2 - by1)
            if Lb < 0.05 or abs(ux * (by2 - by1) - uy * (bx2 - bx1)) / Lb > 0.05:
                continue
            s1 = (bx1 - x1) * ux + (by1 - y1) * uy
            s2 = (bx2 - x1) * ux + (by2 - y1) * uy
            lo, hi = max(0, min(s1, s2)), min(La, max(s1, s2))
            if hi - lo < 0.02:
                continue
            dd = abs(-(bx1 - x1) * uy + (by1 - y1) * ux)
            gap = dd - (a["w"] + b["w"]) / 2
            if gap <= COUPLE_MAX:
                out.append(dict(layer=a["layer"], L=hi - lo, gap=gap, w=a["w"], a=a, lo=lo, hi=hi))
    return out


def leg(name, load):
    for st in P[name]:
        for b in st["branches"]:
            if tuple(b["load"]) == load:
                trk = [p for p in b["pieces"] if p["kind"] == "trk"]
                return dict(L=sum(p["L"] for p in trk), td=sum(p["L"] * p["tpd"] for p in trk), c=sum(p["L"] * p["cpm"] for p in trk),
                            vias=sum(p["kind"] == "via" for p in b["pieces"]), pieces=b["pieces"])
    raise KeyError(load)


def uncoupled(path_pieces, runs):
    """Length of a leg's path not covered by a coupled run of its own net's tracks (runs from coupled_runs(net, other))."""
    cov = tot = 0.0
    for p in path_pieces:
        if p["kind"] != "trk":
            continue
        tot += p["L"]
        a, b = np.array(p["a"]), np.array(p["b"])
        L = np.linalg.norm(b - a)
        if L < 1e-6:
            continue
        u = (b - a) / L
        iv = []
        for r in runs:
            t = r["a"]
            if t["layer"] != p["lay"]:
                continue
            ta, tb = np.array(t["a"]), np.array(t["b"])
            ut = (tb - ta) / np.linalg.norm(tb - ta)
            q0, q1 = ta + ut * r["lo"], ta + ut * r["hi"]
            if abs(np.cross(u, q0 - a)) > 0.02 or abs(np.cross(u, q1 - a)) > 0.02:
                continue                       # not the same line as this piece
            s0, s1 = (q0 - a) @ u, (q1 - a) @ u
            lo, hi = max(0, min(s0, s1)), min(L, max(s0, s1))
            if hi > lo:
                iv.append((lo, hi))
        iv.sort()
        c, cur = 0.0, None
        for lo, hi in iv:
            if cur is None or lo > cur[1]:
                if cur:
                    c += cur[1] - cur[0]
                cur = [lo, hi]
            else:
                cur[1] = max(cur[1], hi)
        if cur:
            c += cur[1] - cur[0]
        cov += min(c, L)
    return tot - cov, tot


def main():
    runs = coupled_runs()
    gaps = collections.Counter()
    for r in runs:
        gaps[(r["layer"], round(r["gap"], 3), r["w"])] += r["L"]
    lines = ["Coupled runs of USB_D+ / USB_D- (edge gap <= 0.55 mm): layer, edge gap, width -> length"]
    zd = {}
    for (lay, g, w), L in sorted(gaps.items(), key=lambda kv: -kv[1]):
        planes = {"B": ["4"], "F": ["1"]}[lay]
        r0 = fd2d.pair_params(*fd2d.section(lay, [w, g, w], planes))
        r1 = fd2d.pair_params(*fd2d.section(lay, [w, g, w], planes, er_mask=3.8))
        zd[(lay, g, w)] = (r0["zdiff"], r1["zdiff"], L)
        lines.append(f"  {lay} gap {g:.3f} w {w}: {L:6.2f} mm  Zdiff {r1['zdiff']:5.1f} ohm with 10 um mask er 3.8, {r0['zdiff']:5.1f} without; "
                     f"Zodd {r1['zodd']:.1f}, Zcomm {r1['zcomm']:.1f}, k_L {r1['k_L']:.3f}")
    Ltot = sum(v[2] for v in zd.values())
    zmin = min(min(v[0], v[1]) for v in zd.values())
    zmax = max(max(v[0], v[1]) for v in zd.values())
    zw = sum(v[1] * v[2] for v in zd.values()) / Ltot
    lines.append(f"  length-weighted Zdiff (mask) {zw:.1f} ohm; range over all coupled pieces {zmin:.1f}-{zmax:.1f} ohm")
    # closed-form cross-check of the main geometry (as sig_calc.py and project_rules.dru did): IPC-2141 microstrip
    H, T, ER = 0.1164, 0.035, 4.16
    z0 = 87 / math.sqrt(ER + 1.41) * math.log(5.98 * H / (0.8 * 0.2 + T))
    lines.append(f"  IPC-2141 closed form, w 0.2 gap 0.3 h 0.1164 er 4.16: Zdiff {2 * z0 * (1 - 0.48 * math.exp(-0.96 * 0.3 / H)):.1f} ohm")
    # legs
    dp_a, dp_b, dp_d = leg("USB_DP", ("USB1", "A6")), leg("USB_DP", ("USB1", "B6")), leg("USB_DP", ("D7", "1"))
    dm_a, dm_b, dm_d = leg("USB_DM", ("USB1", "A7")), leg("USB_DM", ("USB1", "B7")), leg("USB_DM", ("D8", "1"))
    lines.append("\nPaths from the series resistor (R28.2 / R27.1) to USB1's pins, mm and ps:")
    for nm, l in (("D+ to A6", dp_a), ("D+ to B6", dp_b), ("D- to A7", dm_a), ("D- to B7", dm_b), ("D+ to D7", dp_d), ("D- to D8", dm_d)):
        lines.append(f"  {nm}: {l['L']:.3f} mm, {l['td']:.1f} ps, {l['vias']} vias")
    skew_mm = max(abs(dp_a["L"] - dm_a["L"]), abs(dp_b["L"] - dm_b["L"]))
    skew_ps = max(abs(dp_a["td"] - dm_a["td"]), abs(dp_b["td"] - dm_b["td"]))
    lines.append(f"  skew along the path: {skew_mm:.3f} mm, {skew_ps:.2f} ps (full-speed bit 83.3 ns)")
    runs_m = coupled_runs("/USB_D-", "/USB_D+")
    unc_p, tot_p = uncoupled(dp_a["pieces"], runs)
    unc_m, tot_m = uncoupled(dm_a["pieces"], runs_m)
    lines.append(f"  not beside the other line (edge gap > {COUPLE_MAX} mm or not parallel): D+ to A6 {unc_p:.2f} of {tot_p:.2f} mm, "
                 f"D- to A7 {unc_m:.2f} of {tot_m:.2f} mm (KiCad's own measure of the uncoupled length is in the DRC probe)")
    # capacitance per line: copper of the whole net, vias, D7/D8, pads, U4 pin
    def net_c(net):
        c = 0.0
        L = 0.0
        for t in D["tracks"]:
            if t["net"] == net:
                l = math.dist(t["a"], t["b"])
                L += l
                c += l * (0.122 if abs(t["w"] - 0.2) < 1e-3 else 0.12)
        return c, L
    vals = {"C_TPD1E05": 0.42, "C_VIA": 0.25, "C_PAD": 0.15, "CIN_U4": 2.0}
    cp, Lp = net_c("/USB_D+")
    cpp, _ = net_c("/USB+")
    cm, Lm = net_c("/USB_D-")
    cmm, _ = net_c("/USB-")
    nvp = sum(1 for v in D["vias"] if v["net"] == "/USB_D+")
    nvm = sum(1 for v in D["vias"] if v["net"] == "/USB_D-")
    # pads: R28/R27 (2 pads each), C32/C31 (DNP, 1 pad on the line), USB1 two pins each
    totp = cp + cpp + nvp * vals["C_VIA"] + vals["C_TPD1E05"] + 2 * vals["C_PAD"] + vals["C_PAD"] + 2 * vals["C_PAD"] + vals["CIN_U4"]
    totm = cm + cmm + nvm * vals["C_VIA"] + vals["C_TPD1E05"] + 2 * vals["C_PAD"] + vals["C_PAD"] + 2 * vals["C_PAD"] + vals["CIN_U4"]
    lines.append(f"\nCapacitance to ground per line, pF: D+ copper {cp + cpp:.2f} ({Lp:.1f} mm) + {nvp} vias + D7 0.42 + pads + U4 2 = {totp:.2f}; "
                 f"D- copper {cm + cmm:.2f} ({Lm:.1f} mm) + {nvm} vias + D8 0.42 + pads + U4 2 = {totm:.2f}; difference {abs(totp - totm):.2f}")
    lines.append("  D7/D8 alone: 0.42 pF each (TPD1E05U06 SLVSBO7O p7, typical), 0.05-0.07 pF channel-to-channel variation (p7, for the multi-channel parts)")
    lines.append("  C31/C32 (1nF/50V, DNP): if fitted, 1 nF per line; full-speed edges need tens of pF at most")
    summary = dict(zdiff_weighted=zw, zdiff_min=zmin, zdiff_max=zmax, coupled_len=Ltot, skew_mm=skew_mm, skew_ps=skew_ps,
                   uncoupled_dp=unc_p, uncoupled_dm=unc_m, len_dp_a6=dp_a["L"], len_dm_a7=dm_a["L"], c_dp=totp, c_dm=totm, td_dp=dp_a["td"], td_dm=dm_a["td"])
    lines.append("\nSummary: " + json.dumps({k: round(v, 4) for k, v in summary.items()}))
    open(os.path.join(OUT, "usb.txt"), "w").write("\n".join(lines) + "\n")
    json.dump(summary, open(os.path.join(OUT, "usb.json"), "w"), indent=1)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
