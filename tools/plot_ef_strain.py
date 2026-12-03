#!/usr/bin/env python3
"""E_f(V_I+) of both sites (4c, 8d) against biaxial strain, (001) and (100) planes -> assets/ef_strain.png

(001): dE per site, VBM and dV from vasp/06_strain/super/ef_strain.txt, E_corr from vasp/08_fnv/efnv.txt.
(100): supercell energies, VBM and E_corr from NOTES (29 Nov - 2 Dec), 0 % shared with (001).
E_f = dE + mu_I0 + VBM + E_corr (I-rich, E_F at each strained VBM); the eFNV correction of the lower
site is used for both sites at a given strain (the two differ by well under 1 meV in E_lat)."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib import font_manager
FONT = "Inter" if any(f.name == "Inter" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "font.size": 9, "axes.linewidth": 0.6,
                     "xtick.direction": "in", "ytick.direction": "in"})
CM = 1 / 2.54
TXT, MUT, OR, PU = "#0B0B0B", "#52514E", "#D85A30", "#7F77DD"
MU0 = -1.755745
rows = [l.split() for l in open("vasp/06_strain/super/ef_strain.txt") if l.strip() and not l.startswith("#")]
ec = {float(l.split()[0]): float(l.split()[3]) for l in open("vasp/08_fnv/efnv.txt") if l.strip() and not l.startswith(("#", "self"))}
p001 = {float(r[0]): (float(r[1]), float(r[2]), float(r[3])) for r in rows}      # eps: (dE_4c, dE_8d, VBM)
d001 = {e: (d4 + MU0 + v + ec[e], d8 + MU0 + v + ec[e]) for e, (d4, d8, v) in p001.items()}
# (100): eps: (dE_4c, dE_8d, VBM, E_corr)
p100 = {-1.0: (0.4954, 0.5062, 1.8979, 0.0089), 1.0: (0.5572, 0.5394, 1.7978, 0.0120)}
d100 = {e: (a + MU0 + v + c, b + MU0 + v + c) for e, (a, b, v, c) in p100.items()}
d100[0.0] = d001[0.0]
fig, axs = plt.subplots(1, 2, figsize=(12 * CM, 6.2 * CM), sharey=True)
for ax, data, title in ((axs[0], d001, "(001) strain"), (axs[1], d100, "(100) strain")):
    e = sorted(data)
    ax.plot(e, [data[x][0] for x in e], "o-", color=PU, ms=4.5, lw=1.0, label="4c (apical)")
    ax.plot(e, [data[x][1] for x in e], "s--", color=OR, ms=4.5, lw=1.0, mfc="white", mew=1.1, label="8d (equatorial)")
    ax.set_title(title, fontsize=9, color=TXT, pad=3)
    ax.set_xlabel("Biaxial strain ε (%)")
    ax.set_xticks(e)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.1f"))
    ax.set_xlim(-1.2, 1.2)
axs[0].set_ylabel(r"$E_f(V_\mathrm{I}^{+})$ (eV)")
axs[0].legend(frameon=False, fontsize=8, loc="lower left")
axs[1].text(0.97, 0.95, "I-rich, $E_F$ at VBM, eFNV", transform=axs[1].transAxes, ha="right", va="top", color=MUT, fontsize=7.5)
fig.tight_layout(pad=0.3, w_pad=0.8)
fig.savefig("assets/ef_strain.png", dpi=500, facecolor="white")
for name, d in (("(001)", d001), ("(100)", d100)):
    print(name, {k: tuple(round(x, 3) for x in v) for k, v in sorted(d.items())})
