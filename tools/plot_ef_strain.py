#!/usr/bin/env python3
"""E_f(V_I+) against biaxial strain, (001) from vasp/06_strain/super/ef_strain.txt and vasp/08_fnv/efnv.txt,
(100) from the (100) supercells (NOTES, 1-2 Dec) -> assets/ef_strain.png (project style)."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
FONT = "Inter" if any(f.name == "Inter" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "font.size": 9, "axes.linewidth": 0.6,
                     "xtick.direction": "in", "ytick.direction": "in"})
CM = 1 / 2.54
TXT, MUT, OR, PU = "#0B0B0B", "#52514E", "#D85A30", "#7F77DD"
rows = [l.split() for l in open("vasp/06_strain/super/ef_strain.txt") if l.strip() and not l.startswith("#")]
eps = np.array([float(r[0]) for r in rows]); site = [r[5] for r in rows]
# formation energies with the eFNV correction (tools/efnv_correction.py)
fn = {float(l.split()[0]): float(l.split()[7]) for l in open("vasp/08_fnv/efnv.txt") if l.strip() and not l.startswith("#") and not l.startswith("self")}
ef = np.array([fn[e] for e in eps])
fig, ax = plt.subplots(figsize=(8.5 * CM, 6.2 * CM))
ax.plot(eps, ef, color=TXT, lw=1.0, zorder=2)
# (100) plane: b, c strained, a relaxed; eFNV included
P100 = [(-1.0, 0.646, "4c"), (0.0, 0.627, "4c"), (1.0, 0.593, "8d")]
ax.plot([p[0] for p in P100], [p[1] for p in P100], color=MUT, lw=1.0, ls="--", zorder=1)
for x, y, s in P100:
    ax.plot(x, y, "s", ms=5, mfc="white", mec=PU if s == "4c" else OR, mew=1.2, zorder=3)
    if x < 0:
        ax.text(x + 0.02, y - 0.006, "%.3f" % y, ha="left", va="top", fontsize=8, color=MUT)
    elif x > 0:
        ax.text(x + 0.08, y, "%.3f" % y, ha="left", va="center", fontsize=8, color=MUT)
for x, y, s in zip(eps, ef, site):
    ax.plot(x, y, "o", ms=6, color=PU if s == "4c" else OR, zorder=3)
    if x == -1.0:
        ax.text(x + 0.08, y + 0.002, "%.3f" % y, ha="left", va="bottom", fontsize=8, color=TXT)
    elif x < 0:
        ax.text(x + 0.06, y + 0.003, "%.3f" % y, ha="left", va="bottom", fontsize=8, color=TXT)
    else:
        ax.text(x - 0.07, y - 0.004, "%.3f" % y, ha="right", va="top", fontsize=8, color=TXT)
ax.plot([], [], "o-", color=TXT, lw=1.0, label="(001)"); ax.plot([], [], "s--", color=MUT, mfc="white", lw=1.0, label="(100)")
ax.plot([], [], "o", color=PU, label="4c lower"); ax.plot([], [], "o", color=OR, label="8d lower")
ax.legend(frameon=False, fontsize=7, loc="lower left", ncol=2)
ax.set_xlabel("Biaxial strain ε (%)"); ax.set_ylabel(r"$E_f(V_\mathrm{I}^{+})$ (eV)")
ax.set_xticks(eps); ax.set_xlim(-1.15, 1.42); ax.set_ylim(0.545, 0.675)
ax.text(0.98, 0.95, "I-rich, $E_F$ at VBM, eFNV", transform=ax.transAxes, ha="right", va="top", color=MUT, fontsize=8)
fig.tight_layout(pad=0.3)
fig.savefig("assets/ef_strain.png", dpi=500, facecolor="white")
print("written assets/ef_strain.png")
