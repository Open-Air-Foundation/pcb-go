"""Plot boot_en_ramp.cir: +3.3V, VDD_SW and /EN over the first 4 ms and around U7's release.

Copies the bench and boot-clocks.values.inc into a scratch folder, adds a control block that writes the
waveforms, runs ngspice and draws boot_en_ramp.png beside this script.
usage: python3 plot_en_ramp.py SCRATCH_DIR [--ngspice /opt/homebrew/bin/ngspice]
"""
import argparse, shutil, subprocess
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument('scratch'); ap.add_argument('--ngspice', default='ngspice')
a = ap.parse_args()
tmp = Path(a.scratch); tmp.mkdir(parents=True, exist_ok=True)
shutil.copy(HERE / 'boot-clocks.values.inc', tmp)
cir = (HERE / 'boot_en_ramp.cir').read_text().replace('.end', '.control\nrun\nwrdata wave.txt v(vdd) v(vsw) v(en) v(en_rc) v(vddf)\n.endc\n.end')
(tmp / 'plot.cir').write_text(cir)
subprocess.run([a.ngspice, '-b', 'plot.cir'], cwd=tmp, capture_output=True, text=True)
d = np.loadtxt(tmp / 'wave.txt')
t = d[:, 0]
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
for axi, (t0, t1, sc, lab) in zip(ax, ((0, 4e-3, 1e3, 'ms'), (0.4195, 0.4210, 1e3, 'ms'))):
    m = (t >= t0) & (t <= t1)
    axi.plot(t[m] * sc, d[m, 1], label='+3.3V (nominal)')
    axi.plot(t[m] * sc, d[m, 9], '--', label='+3.3V (fast corner)')
    axi.plot(t[m] * sc, d[m, 3], label='VDD_SW')
    axi.plot(t[m] * sc, d[m, 5], label='/EN (U7 holding)')
    axi.plot(t[m] * sc, d[m, 7], ':', label='/EN if R31/C33 alone')
    axi.axhline(2.8, color='grey', lw=0.6); axi.axhline(0.75 * 3.308, color='grey', lw=0.6, ls='--')
    axi.set_xlabel(f'time ({lab})'); axi.set_ylabel('V'); axi.grid(lw=0.3)
ax[0].set_title('first 4 ms after U8 is enabled'); ax[1].set_title('U7 releases RSTn (t_Rext + tRSTn typ)')
ax[0].legend(fontsize=7, loc='center right')
plt.tight_layout(); plt.savefig(HERE / 'boot_en_ramp.png', dpi=110)
print('wrote', HERE / 'boot_en_ramp.png')
