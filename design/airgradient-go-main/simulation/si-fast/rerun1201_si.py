"""Re-run 2026-12-01 (board 842d8600, GNSS-only load switch): the copper this change added.
  python3 rerun1201_si.py BOARD.json OUTDIR [OLD_BOARD.json]
BOARD.json is a dump_board.py dump of the new board (saved zone fills). OLD_BOARD.json, if given, is the dump of the
board of the earlier run (8c3e6696), for the old-against-new comparison of the UART routes.

What it does
  1. /S12_EN (new, U17 P7 -> S12 EN, R44 100K): the plane beside every piece (F -> In1, B -> In4, In3 -> In4 and In2),
     runs off the GND reference with via antipads left out (as refplane.py), nearest GND via at each layer change.
  2. The new vias and B.Cu stubs under U18 (D9, R79, U27, C91): nearest GND via, runs off In4/In1 GND.
  3. Crosstalk benches on the full victim path (sections of 0.5 mm along the routed copper; each section coupled to the
     aggressor where that runs parallel within 0.6 mm on the same layer, cross-section solved by fd2d.py):
       xt_s12en_weak.cir  aggressors onto S12_EN while U17 P7 is an input (EN held only by R44 100K)
       xt_s12en_drv.cir   the same while U17 P7 drives EN low (reset)
       xt_uart_tx.cir     U27 edge on MCU_RX onto MCU_TX, seen at D9's cathode while TX idles high
       xt_uart_rx.cir     U0TXD edge (through R74) on MCU_TX onto MCU_RX, seen at U0RXD while U27 holds RX
     Each bench .includes si-fast.values.inc (driver resistances, edges, thresholds) and prints a ratio
     noise / noise margin; the margin comes from the receiver's datasheet threshold.
Writes rerun1201_si.txt and rerun1201_si.json into OUTDIR, and the four benches."""
import collections
import json
import math
import os
import sys

import numpy as np

import fd2d
from si_geom import Board

ANTIPAD = 0.6
REF = {"F": "1", "B": "4", "3": "4", "2": "1"}
SECOND = {"3": "2", "2": "3"}
PLANES = {"F": ["1"], "B": ["4"], "3": ["2", "4"], "2": ["1"]}
SEC = 0.5
NEW_VIAS = {"/GNSS/GNSS_TXD": (140.35, 59.85), "/MCU_RX": (143.6, 60.1), "/MCU_TX": (143.4, 63.55),
            "Net-(D9-A)": (140.32, 64.1), "VDD_GPS": (142.749, 64.29), "GND": (140.9, 60.3)}
# copper added by the change near U18 (new nets and the new ends of MCU_TX / MCU_RX), box x 139.5-144.5, y 59-68
U18_BOX = (139.5, 59.0, 144.5, 68.0)
U18_NETS = ["/GNSS/GNSS_TXD", "Net-(D9-A)", "/MCU_TX", "/MCU_RX", "VDD_GPS"]


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def ref_runs(B, tracks, holes):
    """Per track: share of length over GND / other / nothing on the reference layer (antipads left out); runs off GND."""
    stat = collections.Counter()
    runs = []
    for t in tracks:
        L = dist(t["a"], t["b"])
        if L < 1e-6:
            continue
        k = max(2, int(L / 0.05))
        u = (np.arange(k) + 0.5) / k
        xy = np.array(t["a"])[None, :] + u[:, None] * (np.array(t["b"]) - np.array(t["a"]))[None, :]
        near = np.array([np.hypot(holes[:, 0] - x, holes[:, 1] - y).min() < ANTIPAD for x, y in xy])
        ref = B.copper_at(REF[t["layer"]], xy)
        sec = B.copper_at(SECOND[t["layer"]], xy) if t["layer"] in SECOND else None
        stat["mm"] += L
        stat["lay_" + t["layer"]] += L
        stat["gnd"] += L * float(((ref == "GND") & ~near).mean())
        stat["other"] += L * float(((ref != "GND") & (ref != "") & ~near).mean())
        stat["none"] += L * float(((ref == "") & ~near).mean())
        stat["via"] += L * float(near.mean())
        if sec is not None:
            for nn in set(sec):
                stat["second_" + t["layer"] + "_" + (nn or "none")] += L * float((sec == nn).mean())
        off = (ref != "GND") & ~near
        i = 0
        while i < k:
            if off[i]:
                j = i
                while j + 1 < k and off[j + 1]:
                    j += 1
                Lr = (j - i + 1) * L / k
                if Lr >= 0.1:
                    runs.append(dict(net=t["net"], layer=t["layer"], L=round(Lr, 3), a=[round(float(v), 3) for v in xy[i]],
                                     b=[round(float(v), 3) for v in xy[j]], over=sorted(set(ref[i:j + 1]))))
                i = j + 1
            else:
                i += 1
    return dict(stat), runs


def via_returns(gvias, vias):
    out = []
    for v in vias:
        dd = np.hypot(gvias[:, 0] - v["at"][0], gvias[:, 1] - v["at"][1])
        dd = dd[dd > 1e-6]
        out.append(dict(net=v["net"], at=v["at"], nearest_gnd=round(float(dd.min()), 3), within1=int((dd <= 1.0).sum()),
                        within5=int((dd <= 5.08).sum())))
    return out


# ---- crosstalk ---------------------------------------------------------------------------------------------------
CACHE = {}


def mats(layer, wv, gap=None, wa=None):
    key = (layer, round(wv, 3), None if gap is None else round(gap, 3), None if wa is None else round(wa, 3))
    if key not in CACHE:
        mask = 3.8 if layer in ("F", "B") else None
        if gap is None:
            C, Ca = fd2d.section(layer if layer != "2" else "3", [wv], PLANES[layer if layer != "2" else "3"], er_mask=mask)
        else:
            C, Ca = fd2d.section(layer if layer != "2" else "3", [wv, gap, wa], PLANES[layer if layer != "2" else "3"], er_mask=mask)
        L = np.linalg.inv(Ca) / fd2d.C0 ** 2
        CACHE[key] = (C * 1e-3, L * 1e-3)       # per mm
    return CACHE[key]


def sections(B, victim, a, c):
    """Victim path from pad a to pad c cut into sections of <= SEC mm: (layer, w, L, mid, direction)."""
    out = []
    for p in B.path(victim, a, c):
        if p["kind"] != "trk" or p["L"] < 1e-6:
            continue
        n = max(1, int(math.ceil(p["L"] / SEC)))
        A, Bp = np.array(p["a"]), np.array(p["b"])
        u = (Bp - A) / p["L"]
        for i in range(n):
            mid = A + (Bp - A) * (i + 0.5) / n
            out.append(dict(lay=p["lay"], w=p["w"], L=p["L"] / n, mid=mid.tolist(), u=u.tolist()))
    return out


def coupling(B, secs, aggressor, maxgap=0.6):
    """Mark each section coupled to the aggressor: nearest parallel aggressor track on the same layer within maxgap."""
    tr = [t for t in B.d["tracks"] if t["net"] == aggressor]
    for s in secs:
        best = None
        for t in tr:
            if t["layer"] != s["lay"]:
                continue
            (x1, y1), (x2, y2) = t["a"], t["b"]
            Lt = math.hypot(x2 - x1, y2 - y1)
            if Lt < 0.05:
                continue
            tx, ty = (x2 - x1) / Lt, (y2 - y1) / Lt
            if abs(tx * s["u"][1] - ty * s["u"][0]) > 0.09:       # not parallel within 5 degrees
                continue
            px, py = s["mid"]
            along = (px - x1) * tx + (py - y1) * ty
            if along < -0.05 or along > Lt + 0.05:
                continue
            dd = abs(-(px - x1) * ty + (py - y1) * tx)
            gap = dd - (s["w"] + t["w"]) / 2
            if gap <= maxgap and (best is None or gap < best[0]):
                best = (round(max(gap, 0.05), 3), t["w"])
        s["gap"], s["wa"] = (best if best else (None, None))
    return secs


def ladder(secs, mode, p=""):
    """Coupled ladder: victim {p}v0..{p}vN along all sections; aggressor {p}a.. along all sections ('follow') or only
    the coupled ones ('stretch'). Returns netlist lines, N (victim end index), M (aggressor end index)."""
    out = []
    j = 0
    for i, s in enumerate(secs):
        if s["gap"] is not None:
            C, L = mats(s["lay"], s["w"], s["gap"], s["wa"])
            km = L[0, 1] / math.sqrt(L[0, 0] * L[1, 1])
            out += [f"L{p}v{i} {p}v{i} {p}v{i + 1} {L[0, 0] * s['L'] * 1e9:.6f}n",
                    f"L{p}a{i} {p}a{j} {p}a{j + 1} {L[1, 1] * s['L'] * 1e9:.6f}n",
                    f"K{p}_{i} L{p}v{i} L{p}a{i} {km:.6f}",
                    f"C{p}v{i} {p}v{i + 1} 0 {(C[0, 0] + C[0, 1]) * s['L'] * 1e12:.6f}p",
                    f"C{p}a{i} {p}a{j + 1} 0 {(C[1, 1] + C[0, 1]) * s['L'] * 1e12:.6f}p",
                    f"C{p}m{i} {p}v{i + 1} {p}a{j + 1} {-C[0, 1] * s['L'] * 1e12:.6f}p"]
            j += 1
        else:
            C, L = mats(s["lay"], s["w"])
            out += [f"L{p}v{i} {p}v{i} {p}v{i + 1} {L[0, 0] * s['L'] * 1e9:.6f}n", f"C{p}v{i} {p}v{i + 1} 0 {C[0, 0] * s['L'] * 1e12:.6f}p"]
            if mode == "follow":
                out += [f"L{p}a{i} {p}a{j} {p}a{j + 1} {L[0, 0] * s['L'] * 1e9:.6f}n", f"C{p}a{i} {p}a{j + 1} 0 {C[0, 0] * s['L'] * 1e12:.6f}p"]
                j += 1
    return out, len(secs), j


def bench(path, title, notes, body, meas):
    txt = [f"* {title}", *[f"* {n}" for n in notes], ".include si-fast.values.inc", *body, ".control", "tran 5p 60n",
           *meas, ".endc", ".end"]
    open(path, "w").write("\n".join(txt) + "\n")


def main():
    B = Board(sys.argv[1])
    out = sys.argv[2]
    old = Board(sys.argv[3]).d if len(sys.argv) > 3 else None
    d = B.d
    holes = np.array([v["at"] for v in d["vias"]] + [p["at"] for p in B.pads.values() if p.get("drill")])
    gvias = np.array([v["at"] for v in d["vias"] if v["net"] == "GND"])
    res = {}
    txt = ["Re-run 2026-12-01, board 842d8600 (GNSS-only load switch): copper added by the change", ""]

    # 1. S12_EN
    s12 = [t for t in d["tracks"] if t["net"] == "/S12_EN"]
    stat, runs = ref_runs(B, s12, holes)
    vr = via_returns(gvias, [v for v in d["vias"] if v["net"] == "/S12_EN"])
    res["s12en"] = dict(stat=stat, runs=runs, vias=vr, off_gnd_max=max([r["L"] for r in runs], default=0.0),
                        via_gnd_max=max(v["nearest_gnd"] for v in vr))
    txt += ["/S12_EN: length by the plane on the reference layer (F->In1, B->In4, In3->In4), mm; In3 second plane In2:",
            "  " + json.dumps({k: round(v, 2) for k, v in stat.items()}),
            f"  runs off GND >= 0.1 mm (antipads left out): {runs if runs else 'none'}",
            "  layer-change vias: " + "; ".join(f"({v['at'][0]},{v['at'][1]}) nearest GND via {v['nearest_gnd']} mm, "
                                                 f"{v['within1']} within 1 mm, {v['within5']} within 5.08 mm" for v in vr), ""]

    # 2. new copper under U18
    x0, y0, x1, y1 = U18_BOX
    inb = lambda p: x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    newt = [t for t in d["tracks"] if t["net"] in U18_NETS and inb(t["a"]) and inb(t["b"])]
    stat2, runs2 = ref_runs(B, newt, holes)
    nv = []
    for net, at in NEW_VIAS.items():
        v = min((v for v in d["vias"] if v["net"] == net), key=lambda v: dist(v["at"], at))
        nv.append(v)
    vr2 = via_returns(gvias, [v for v in nv if v["net"] != "GND"])
    res["u18"] = dict(stat=stat2, runs=runs2, vias=vr2, off_gnd_max=max([r["L"] for r in runs2], default=0.0),
                      via_gnd_max=max(v["nearest_gnd"] for v in vr2))
    p1 = B.pads[("U18", "1")]["at"]
    gv = NEW_VIAS["GND"]
    res["u18"]["pad1_gnd_via"] = dict(new=gv, dist_new=round(dist(p1, gv), 3), old=[140.262, 61.04],
                                      dist_old=round(dist(p1, [140.262, 61.04]), 3))
    txt += ["New copper under U18 (box x 139.5-144.5, y 59-68), nets " + ", ".join(U18_NETS) + ":",
            "  " + json.dumps({k: round(v, 2) for k, v in stat2.items()}),
            f"  runs off GND >= 0.1 mm: {runs2 if runs2 else 'none'}",
            "  new vias: " + "; ".join(f"{v['net']} ({v['at'][0]},{v['at'][1]}) nearest GND via {v['nearest_gnd']} mm" for v in vr2),
            f"  U18 pad 1 to its GND via: {res['u18']['pad1_gnd_via']['dist_new']} mm now at {gv}, "
            f"{res['u18']['pad1_gnd_via']['dist_old']} mm before at (140.262, 61.04)", ""]
    # GND under the module body (A 10.1 x B 9.7 mm, Tuya p24) on In1 and In4, against the earlier board
    u = B.fps["U18"]["at"]
    xs = np.arange(u[0] - 4.85 + 0.05, u[0] + 4.85, 0.1)
    ys = np.arange(u[1] - 5.05 + 0.05, u[1] + 5.05, 0.1)
    XY = np.array([(x, y) for x in xs for y in ys])
    cov = {lay: round(float((B.copper_at(lay, XY) == "GND").mean()), 4) for lay in ("F", "1", "4", "B")}
    res["u18"]["gnd_under_module"] = cov
    if old is not None:
        Bo = Board(sys.argv[3])
        res["u18"]["gnd_under_module_old"] = {lay: round(float((Bo.copper_at(lay, XY) == "GND").mean()), 4) for lay in ("F", "1", "4", "B")}
    txt += [f"  GND share under the module body: {cov}" + (f" (earlier board {res['u18'].get('gnd_under_module_old')})" if old else ""), ""]

    # U27 / C91 decoupling loop and GND pads to their vias (house rule GEN-02: GND via <= 0.5 mm from the pad)
    def pad_to_via(ref, n):
        pa = B.pads[(ref, n)]
        vv = min((v for v in d["vias"] if v["net"] == "GND"), key=lambda v: dist(v["at"], pa["at"]))
        x0p, y0p, x1p, y1p = pa["box"]
        dx = max(x0p - vv["at"][0], 0, vv["at"][0] - x1p)
        dy = max(y0p - vv["at"][1], 0, vv["at"][1] - y1p)
        return dict(pad=[ref, n], via=vv["at"], centre=round(dist(pa["at"], vv["at"]), 3),
                    edge_to_via_edge=round(max(0.0, math.hypot(dx, dy) - vv["size"] / 2), 3))
    dec = [pad_to_via("C91", "2"), pad_to_via("U27", "3"), pad_to_via("C91", "1") if False else None]
    dec = [x for x in dec if x]
    Lmm = mats("B", 0.2)[1][0, 0] * 1e9           # nH/mm, 0.2 mm on B over In4
    vcc_len = sum(dist(t["a"], t["b"]) for t in d["tracks"] if t["net"] == "VDD_GPS" and t["layer"] == "B"
                  and all(140.0 <= q[0] <= 143.0 and 62.8 <= q[1] <= 64.6 for q in (t["a"], t["b"])))
    gnd_len = sum(dist(t["a"], t["b"]) for t in d["tracks"] if t["net"] == "GND" and t["layer"] == "B"
                  and all(139.6 <= q[0] <= 141.3 and 60.2 <= q[1] <= 64.2 for q in (t["a"], t["b"])))
    gv1 = [v for v in d["vias"] if v["net"] == "GND" and (dist(v["at"], (140.9, 60.3)) < 0.01 or dist(v["at"], (139.75, 63.51)) < 0.01)]
    res["u18"]["u27_loop"] = dict(pads=dec, L_per_mm_nH=round(Lmm, 3), vcc_track_mm=round(vcc_len, 2), gnd_track_mm=round(gnd_len, 2),
                                  via_to_via_mm=round(dist(gv1[0]["at"], gv1[1]["at"]), 2) if len(gv1) == 2 else None,
                                  L_tracks_nH=round((vcc_len + gnd_len) * Lmm, 2))
    txt += ["U27 decoupling (C91) and GND pads: " + json.dumps(res["u18"]["u27_loop"]), ""]
    # distance of the changed copper (U27, D9, R79, C91, their tracks and vias near U18) to AE1 and its keep-out polygon
    from matplotlib.path import Path as _P
    ae = B.fps["AE1"]
    keep = [z for z in d["zones"] if z["rule"] and z["name"] == "gnss-antenna"]
    pts = [p["at"] for r in ("U27", "D9", "R79", "C91") for p in B.fps[r]["pads"]] + [v["at"] for v in nv]
    pts += [q for t in newt for q in (t["a"], t["b"])]
    ab = ae["box"]
    dmin_box = min(math.hypot(max(ab[0] - x, 0, x - ab[2]), max(ab[1] - y, 0, y - ab[3])) for x, y in pts)
    dkeep = None
    if keep:
        poly = np.array(keep[0]["outline"][0])
        segs = list(zip(poly, np.roll(poly, -1, axis=0)))
        def dseg(p, a, b):
            ab_ = b - a; t_ = np.clip(np.dot(p - a, ab_) / np.dot(ab_, ab_), 0, 1); return float(np.linalg.norm(p - (a + t_ * ab_)))
        dkeep = min(min(dseg(np.array(p), a, b) for a, b in segs) for p in pts)
    res["u18"]["ae1"] = dict(min_to_ae1_box_mm=round(dmin_box, 2), min_to_keepout_mm=round(dkeep, 2) if dkeep is not None else None)
    txt += [f"Changed copper near U18 to AE1: {res['u18']['ae1']}", ""]

    # UART long routes against the earlier board
    if old is not None:
        res["uart_routes"] = {}
        for net in ("/MCU_TX", "/MCU_RX"):
            so = {(tuple(t["a"]), tuple(t["b"]), t["layer"], t["w"]) for t in old["tracks"] if t["net"] == net}
            sn = {(tuple(t["a"]), tuple(t["b"]), t["layer"], t["w"]) for t in d["tracks"] if t["net"] == net}
            res["uart_routes"][net] = dict(common_mm=round(sum(dist(a, b) for a, b, l, w in so & sn), 2),
                                           removed_mm=round(sum(dist(a, b) for a, b, l, w in so - sn), 2),
                                           added_mm=round(sum(dist(a, b) for a, b, l, w in sn - so), 2))
        txt += ["UART routes against the earlier board (identical segments / removed / added, mm): " + json.dumps(res["uart_routes"]), ""]

    # 3. crosstalk benches
    res["xt"] = {}
    # S12_EN: victim U17.10 -> R44.1 (S12 EN pin 2.5 mm before R44); aggressors on their coupled stretch only
    secs0 = sections(B, "/S12_EN", ("U17", "10"), ("R44", "1"))
    agg_s12 = {"/ePaper MOSI": ("R_AG_MOSI", "T_AG_MOSI"), "/U0TXD": ("R_AG_U0TXD", "T_AG_U0TXD"),
               "/EXP_INT": ("R_AG_EXPINT", "T_AG_EXPINT")}
    parts_w, parts_d, meas_w, meas_d = [], [], [], []
    used = []
    for k, (agg, (rn, tn)) in enumerate(agg_s12.items()):
        secs = coupling(B, [dict(s) for s in secs0], agg)
        Lc = sum(s["L"] for s in secs if s["gap"] is not None)
        gmin = min([s["gap"] for s in secs if s["gap"] is not None], default=None)
        res["xt"]["S12_EN<-" + agg] = dict(Lc=round(Lc, 2), gap_min=gmin)
        txt.append(f"S12_EN <- {agg}: coupled {Lc:.2f} mm, smallest gap {gmin} mm")
        if Lc == 0:
            continue
        used.append(k)
        for case, parts, meas in (("w", parts_w, meas_w), ("d", parts_d, meas_d)):
            p = f"{case}{k}"
            lad, N, M = ladder(secs, "stretch", p)
            src_l = [f"Vg{p} g{p} 0 PWL(0 0 1n 0 {{1n+1.25*{tn}}} {{VDD}})", f"Rg{p} g{p} {p}a0 {{{rn}}}", f"Cal{p} {p}a{M} 0 {{C_RX}}"]
            ends = [f"Cp7{p} {p}v0 0 {{C_P7}}", f"Ilk7{p} {p}v0 0 {{IIH_P7}}", f"Ren{p} {p}v{N} vdd{p} {{R44}}",
                    f"Vdd{p} vdd{p} 0 {{VDD}}", f"Cen{p} {p}v{N} 0 {{C_EN_S12}}", f"Ilken{p} {p}v{N} 0 {{I_EN_S12}}"]
            if case == "d":    # P7 drives low: its output resistance at the U17 end
                ends.append(f"Rp7{p} {p}v0 0 {{R_P7}}")
            parts += [f"* aggressor {agg}, coupled {Lc:.2f} mm, smallest gap {gmin} mm", *src_l, *ends, *lad]
            meas += [f"let n{p} = max(vecmax(abs(v({p}v{N}) - v({p}v{N})[0])), vecmax(abs(v({p}v0) - v({p}v0)[0])))"]
            last = (p, N)
    pw, Nw = f"w{used[0]}", None
    meas_w += ["let noise = " + " + ".join(f"nw{k}" for k in used),
               f"let vhi = v(w{used[0]}v{len(secs0)})[0]", f"let vdd = v(vddw{used[0]})[0]",
               "let marg = vhi - 0.7 * vdd", "let xt_s12_weak = noise / marg", "print noise vhi marg xt_s12_weak"]
    meas_d += ["let noise = " + " + ".join(f"nd{k}" for k in used),
               f"let vlo = v(d{used[0]}v0)[0]", f"let vdd = v(vddd{used[0]})[0]",
               "let marg = 0.3 * vdd - vlo", "let xt_s12_drv = noise / marg", "print noise vlo marg xt_s12_drv"]
    note = ["Generated by rerun1201_si.py from the 842d8600 copper (board dump) and fd2d.py. Victim: the whole /S12_EN path",
            "U17.10 -> R44.1 in 0.5 mm sections; each aggressor only over its coupled stretch, driven at one end, 5 pF at the other.",
            "The three aggressors are summed (all switching at once). Ratio = noise / margin, PASS <= 1.",
            "The DC levels include the leakage of U17 P7 (IIH_P7) and of the S12 EN pin (I_EN_S12) through R44.",
            "Margins: weak = high level - VIH (0.7 VBB); driven = VIL (0.3 VBB) - low level (PSP15871 Rev 4 section 4.3 p6)."]
    bench(os.path.join(out, "xt_s12en_weak.cir"), "Crosstalk onto S12_EN while U17 P7 is an input (EN held by R44 100K only)",
          note, parts_w, meas_w)
    bench(os.path.join(out, "xt_s12en_drv.cir"), "Crosstalk onto S12_EN while U17 P7 drives EN low (S12 reset)", note, parts_d, meas_d)

    # UART pair: victim MCU_TX D9.1 -> R74.2, aggressor MCU_RX along the same sections (they run side by side)
    secs = coupling(B, sections(B, "/MCU_TX", ("D9", "1"), ("R74", "2")), "/MCU_RX")
    Lc = sum(s["L"] for s in secs if s["gap"] is not None)
    gmin = min([s["gap"] for s in secs if s["gap"] is not None], default=None)
    Ltot = sum(s["L"] for s in secs)
    res["xt"]["MCU_TX<-MCU_RX"] = dict(Lc=round(Lc, 2), gap_min=gmin, L_victim=round(Ltot, 2))
    txt.append(f"MCU_TX <- MCU_RX: coupled {Lc:.2f} of {Ltot:.2f} mm, smallest gap {gmin} mm")
    lad, N, M = ladder(secs, "follow")
    ics = []
    body = ["* aggressor: U27 Y drives MCU_RX at the U18 end (a0); far end R75 499R into U0RXD (2 pF)",
            "Vg g 0 PWL(0 0 1n 0 {1n+1.25*T_R_U27} {VDD})", "Rg g a0 {R_U27}", f"R75 a{M} rx {{R75}}", "Crx rx 0 {CIN_U4}",
            "* victim: D9 cathode at the U18 end (v0: Cj + pad), held high at the far end by R74 499R + U0TXD (33 ohm, high)",
            "Cd9 v0 0 {CJ_D9}", f"R74 v{N} vh {{R74}}", "Rtx vh vt {R_DRV_D}", "Vt vt 0 {VDD}", *lad, *ics]
    meas = [f"let dip = vecmax(abs(v(v0) - v(v0)[0]))", "let marg = (1 - 0.67) * v(vt)[0]", "let xt_uart_tx = dip / marg",
            "print dip marg xt_uart_tx"]
    bench(os.path.join(out, "xt_uart_tx.cir"), "Crosstalk from the U27 edge on MCU_RX onto MCU_TX, at D9's cathode (TX idle high)",
          ["Generated by rerun1201_si.py from the 842d8600 copper and fd2d.py. Victim path D9.1 -> R74.2 in 0.5 mm sections;",
           "the aggressor follows the same sections, coupled where MCU_RX runs within 0.6 mm. Ratio = dip / (VDD - VIH of RXD1,",
           "0.67 VDD, TAU1113 Table 7): a dip reaches RXD1 only through D9 forward, never larger than at the cathode. PASS <= 1."],
          body, meas)

    # reverse: victim MCU_RX at U0RXD; aggressor MCU_TX driven from the ESP end through R74
    secs = coupling(B, sections(B, "/MCU_RX", ("U27", "4"), ("R75", "1")), "/MCU_TX")
    Lc2 = sum(s["L"] for s in secs if s["gap"] is not None)
    gmin2 = min([s["gap"] for s in secs if s["gap"] is not None], default=None)
    res["xt"]["MCU_RX<-MCU_TX"] = dict(Lc=round(Lc2, 2), gap_min=gmin2, L_victim=round(sum(s["L"] for s in secs), 2))
    txt.append(f"MCU_RX <- MCU_TX: coupled {Lc2:.2f} mm, smallest gap {gmin2} mm")
    lad, N, M = ladder(secs, "follow")
    ics = []
    body = ["* aggressor: U0TXD (40 mA case) through R74 at the ESP end (a_end); D9 cathode end (a0) open but D9 Cj",
            "Vg g 0 PWL(0 0 1n 0 {1n+1.25*T_R_F} {VDD})", "Rg g gg {R_DRV_F}", f"R74 gg a{M} {{R74}}", "Cd9 a0 0 {CJ_D9}",
            "* victim: held by U27 at the U18 end (v0, high), R75 into U0RXD at the ESP end",
            "Rh v0 vh {R_U27}", "Vh vh 0 {VDD}", f"R75 v{N} rx {{R75}}", "Crx rx 0 {CIN_U4}", *lad, *ics]
    meas = ["let nz = vecmax(abs(v(rx) - v(rx)[0]))", "let marg = 0.25 * v(vh)[0]", "let xt_uart_rx = nz / marg",
            "print nz marg xt_uart_rx"]
    bench(os.path.join(out, "xt_uart_rx.cir"), "Crosstalk from U0TXD (through R74) on MCU_TX onto MCU_RX, at U0RXD (U27 holds RX high)",
          ["Generated by rerun1201_si.py from the 842d8600 copper and fd2d.py. Victim path U27.4 -> R75.1 in 0.5 mm sections.",
           "Ratio = noise / (VDD - VIH of U0RXD, 0.75 VDD, ESP32-C5-MINI-1 v1.4 Table 6-3). PASS <= 1."], body, meas)

    json.dump(res, open(os.path.join(out, "rerun1201_si.json"), "w"), indent=1)
    open(os.path.join(out, "rerun1201_si.txt"), "w").write("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
