#!/usr/bin/env python3
"""gamma - delta free energy against temperature at -1, 0, +1% strain -> assets/gamma_delta_F.png"""
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
d = np.loadtxt("vasp/10_phonons/free_energy.txt")
T = d[:, 0]
fig, ax = plt.subplots(figsize=(3.4, 2.6), dpi=300)
for col, e, c in ((2, "−1%", "#7F77DD"), (4, "0%", "#0B0B0B"), (6, "+1%", "#D85A30")):
    ax.plot(T, d[:, col], color=c, lw=1.4, label=e)
ax.axhline(0, color="#52514E", lw=0.6, ls="--")
ax.axvline(599, color="#52514E", lw=0.8, ls=":")
ax.text(592, 62, "exp. δ→α\n599 K", ha="right", va="top", color="#52514E", fontsize=7)
ax.set_xlabel("Temperature (K)")
ax.set_ylabel("$F_\\gamma - F_\\delta$ (meV/f.u.)")
ax.text(0.97, 0.95, "γ above δ", transform=ax.transAxes, ha="right", va="top", color="#52514E", fontsize=8)
ax.text(0.97, 0.05, "γ below δ", transform=ax.transAxes, ha="right", va="bottom", color="#52514E", fontsize=8)
ax.legend(frameon=False, loc="lower left")
ax.set_xlim(0, 800)
fig.tight_layout()
fig.savefig("assets/gamma_delta_F.png", transparent=True)
