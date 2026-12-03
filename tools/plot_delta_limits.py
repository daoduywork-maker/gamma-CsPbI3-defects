#!/usr/bin/env python3
"""Three ways to strain delta next to a clamped gamma film -> assets/delta_strain_limits.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
PU, OR, BK, MU, YE = "#7F77DD", "#D85A30", "#0B0B0B", "#52514E", "#E9C46A"
fig, axs = plt.subplots(1, 3, figsize=(7.6, 2.5), dpi=300)
W = 6.0
def base(ax, title):
    ax.set_xlim(-0.4, W + 0.4); ax.set_ylim(-0.3, 3.6); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), W, 0.55, fc="#E4E2DC", ec=MU, lw=0.8))
    ax.add_patch(Rectangle((0, 0.55), W, 0.55, fc=BK, ec=BK))
    ax.text(W / 2, 0.82, "γ film, clamped (+1 %)", ha="center", va="center", color="white", fontsize=7.5)
    ax.set_title(title, fontsize=9, pad=2)
def delta(ax, x, y, w, h, ref=None):
    if ref is not None:
        ax.add_patch(Rectangle((ref[0], y), ref[1], h, fc="none", ec=MU, lw=0.8, ls="--"))
    ax.add_patch(Rectangle((x, y), w, h, fc=YE, ec="#B8962E", lw=0.9, alpha=0.9))
    ax.text(x + w / 2, y + h / 2, "δ", ha="center", va="center", color=BK, fontsize=10)
# natural delta width 2.4
base(axs[0], "Incoherent (δ relaxed)")
delta(axs[0], 1.8, 1.75, 2.4, 0.8)
axs[0].text(W / 2, 3.15, "δ detached, own lattice\nstrain on δ = 0", ha="center", va="center", color=MU, fontsize=7.5)
base(axs[1], "Coherent (this work)")
delta(axs[1], 1.776, 1.1, 2.448, 0.78, ref=(1.8, 2.4))
axs[1].text(W / 2, 3.15, "δ strained ±1 % on its\ncheapest own plane", ha="center", va="center", color=MU, fontsize=7.5)
base(axs[2], "Forced onto γ (Steele 2019)")
delta(axs[2], 1.68, 1.1, 2.64, 0.72, ref=(1.8, 2.4))
for x in (1.68, 4.32):
    axs[2].plot([x, x], [0.55, 1.1], color=OR, lw=0.8, ls=":")
axs[2].text(W / 2, 3.15, "δ must match γ's in-plane\nlattice: strain of several %", ha="center", va="center", color=MU, fontsize=7.5)
for ax, lab, c in ((axs[0], "no strain penalty", MU), (axs[1], "penalty 2–3 meV/f.u.", MU), (axs[2], "penalty tens of meV/f.u. (running)", OR)):
    ax.text(W / 2, -0.15, lab, ha="center", va="center", color=c, fontsize=7.5)
fig.tight_layout(w_pad=0.6)
fig.savefig("assets/delta_strain_limits.png", transparent=True)
print("written assets/delta_strain_limits.png")
