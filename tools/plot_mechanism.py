#!/usr/bin/env python3
"""Mechanism figure for the strain-plane switch of V_I+ diffusion in gamma-CsPbI3.
(a) degree of control X = -kT dlnD/dEa of each hop family over D_aa under (100) strain,
(b) fraction of vacancies on 8d sites against strain on both planes,
(c) intrinsic barrier E_TS - (E_i+E_j)/2 against the Kilner-Brook critical radius of the hop window,
    with a linear fit per hop family (Pearson r in the legend).
Reads vasp/06_strain/hop_analysis.json (tools/hop_analysis.py). Output: assets/mechanism_strain.png"""
import json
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
HC = {"S1": PU, "S2": OR, "S4": TXT, "S5": MUT}
HM = {"S1": "o", "S2": "s", "S4": "^", "S5": "D"}
J = json.load(open("vasp/06_strain/hop_analysis.json"))
E = [-2.0, -1.0, 0.0, 1.0, 2.0]
key = lambda pl, e: "%s %+.1f" % (pl, e)
fig, axs = plt.subplots(1, 3, figsize=(17 * CM, 5.8 * CM), gridspec_kw={"wspace": 0.42})
ax = axs[0]
for h in ("S1", "S5", "S4", "S2"):
    ax.plot(E, [J["control"][key("100", e)][h][0] for e in E], "-", color=HC[h], marker=HM[h], ms=4, lw=1.2, label=h)
ax.set_ylim(-0.03, 1.05); ax.set_ylabel(r"Control of $D_{aa}$")
ax.set_title("(100) strain", fontsize=9, color=TXT, pad=3)
ax.legend(frameon=False, fontsize=7.5, loc="center right", handlelength=1.6)
ax = axs[1]
for pl, col, mk, ls, lab in (("100", PU, "o", "-", "(100) strain"), ("001", OR, "s", "--", "(001) strain")):
    ax.plot(E, [100 * J["f8d"][key(pl, e)] for e in E], ls, color=col, marker=mk, ms=4, lw=1.2,
            mfc=col if mk == "o" else "white", label=lab)
ax.axhline(100 * 8 / 12, color=MUT, lw=0.6, ls=":")
ax.text(-2.1, 100 * 8 / 12 - 1.5, "site ratio 8/12", fontsize=7, color=MUT, ha="left", va="top")
ax.set_ylim(40, 100); ax.set_ylabel("Vacancies on 8d sites (%)")
ax.legend(frameon=False, fontsize=7.5, loc="upper left")
for ax in axs[:2]:
    ax.set_xlabel("Biaxial strain (%)"); ax.set_xticks(E)
    ax.set_xticklabels(["−2", "−1", "0", "+1", "+2"])
ax = axs[2]
D = J["desc"]
for h in ("S1", "S2", "S4", "S5"):
    x = np.array([d[2] for d in D if d[0] == h]); y = np.array([d[1] for d in D if d[0] == h])
    r = np.corrcoef(x, y)[0, 1]; p = np.polyfit(x, y, 1); xx = np.linspace(x.min(), x.max(), 10)
    ax.plot(x, y, HM[h], color=HC[h], ms=4, mfc=HC[h], label="%s (r = %s%.2f)" % (h, "−" if r < 0 else "", abs(r)))
    ax.plot(xx, np.polyval(p, xx), "-", color=HC[h], lw=0.9)
ax.set_xlabel(r"Critical radius $r_\mathrm{crit}$ (Å)")
ax.set_ylabel(r"Intrinsic barrier (eV)")
ax.legend(frameon=False, fontsize=7, loc="upper left", handletextpad=0.3, borderaxespad=0.2, labelspacing=0.25)
ax.set_ylim(0.27, 0.445); ax.set_yticks([0.28, 0.30, 0.32, 0.34, 0.36, 0.38, 0.40])
for ax, l in zip(axs, "abc"):
    ax.text(-0.33, 1.02, "(%s)" % l, transform=ax.transAxes, fontsize=9, color=TXT, fontweight="bold")
fig.subplots_adjust(left=0.08, right=0.99, top=0.9, bottom=0.2)
fig.savefig("assets/mechanism_strain.png", dpi=500, facecolor="white")
print("assets/mechanism_strain.png")
