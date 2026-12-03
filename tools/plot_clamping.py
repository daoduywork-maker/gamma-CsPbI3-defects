#!/usr/bin/env python3
"""Schematic of substrate clamping (Steele 2019): anneal, cool, clamped film -> assets/clamping_schematic.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
PU, OR, BK, MU = "#7F77DD", "#D85A30", "#0B0B0B", "#52514E"
fig, axs = plt.subplots(1, 4, figsize=(9.2, 2.3), dpi=300)
W, Hs, Hf = 6.0, 1.0, 0.7
titles = ["1. Anneal at 330 °C", "2. Cool: a free film would shrink", "3. Room T: film clamped", "4. Scraped off: no clamp"]
for ax, t in zip(axs, titles):
    ax.set_xlim(-0.6, W + 0.6); ax.set_ylim(-0.4, 3.4); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), W, Hs, fc="#E4E2DC", ec=MU, lw=0.8))
    ax.text(W / 2, Hs / 2, "glass substrate", ha="center", va="center", color=MU, fontsize=8)
    ax.set_title(t, fontsize=9, color=BK, pad=2)
# 1: film matches substrate, no strain
axs[0].add_patch(Rectangle((0, Hs), W, Hf, fc=BK, ec=BK))
axs[0].text(W / 2, Hs + Hf / 2, "α-CsPbI$_3$", ha="center", va="center", color="white", fontsize=8)
axs[0].text(W / 2, 2.55, "film and substrate\nsame width, no strain", ha="center", va="center", color=MU, fontsize=7.5)
# 2: free film shrinks more than the substrate
s = 0.55
axs[1].add_patch(Rectangle((0, Hs), W, Hf, fc="none", ec=MU, lw=0.8, ls="--"))
axs[1].add_patch(Rectangle((s, Hs), W - 2 * s, Hf * 1.03, fc=BK, ec=BK, alpha=0.85))
for x0, x1 in ((0.05, s + 0.1), (W - 0.05, W - s - 0.1)):
    axs[1].add_patch(FancyArrowPatch((x0, 2.05), (x1, 2.05), arrowstyle="-|>", mutation_scale=8, color=OR, lw=1.2))
axs[1].text(W / 2, 2.6, "film contracts more than glass\n$(\\alpha_\\mathrm{film}-\\alpha_\\mathrm{glass})\\,\\Delta T \\approx 1\\,\\%$", ha="center", va="center", color=MU, fontsize=7.5)
# 3: clamped -> in-plane tension, thinner film, stays black
axs[2].add_patch(Rectangle((0, Hs), W, Hf * 0.93, fc=BK, ec=BK))
axs[2].text(W / 2, Hs + Hf * 0.46, "γ-CsPbI$_3$ (black)", ha="center", va="center", color="white", fontsize=8)
for x0, x1 in ((W / 2 - 0.4, 0.1), (W / 2 + 0.4, W - 0.1)):
    axs[2].add_patch(FancyArrowPatch((x0, 2.05), (x1, 2.05), arrowstyle="-|>", mutation_scale=8, color=OR, lw=1.2))
axs[2].text(W / 2, 2.6, "held at the substrate width:\nin-plane tension ≈ +1 %, $c$ relaxes", ha="center", va="center", color=MU, fontsize=7.5)
# 4: crystal lifted off the substrate -> free -> turns yellow
YE = "#E9C46A"
axs[3].add_patch(Rectangle((1.4, Hs + 0.75), 3.2, Hf * 1.25, fc=YE, ec="#B8962E", lw=0.8))
axs[3].text(3.0, Hs + 0.75 + Hf * 0.62, "δ-CsPbI$_3$ (yellow)", ha="center", va="center", color=BK, fontsize=8)
axs[3].add_patch(Rectangle((1.4, Hs), 3.2, 0.12, fc="none", ec=MU, lw=0.8, ls="--"))
axs[3].add_patch(FancyArrowPatch((3.0, Hs + 0.18), (3.0, Hs + 0.7), arrowstyle="-|>", mutation_scale=8, color=OR, lw=1.2))
axs[3].text(W / 2, 3.1, "free crystal relaxes and turns\nyellow below 230 °C on cooling", ha="center", va="center", color=MU, fontsize=7.5)
fig.tight_layout(w_pad=0.6)
fig.savefig("assets/clamping_schematic.png", transparent=True)
print("written assets/clamping_schematic.png")
