#!/usr/bin/env python3
"""Cross-section view of the V_I+ hops from one equatorial (8d) vacancy, with the atoms (15 Dec).
Top row: (100) film, film normal a drawn vertical, in-plane c horizontal, depth b.
Bottom row: (001) film, film normal c vertical, in-plane a horizontal, depth b.
Columns: -2 %, 0, +2 % strain. Atoms within +-2.6 A of the vacancy in depth are drawn (Pb purple,
I orange, Cs green; Pb-I bonds grey); the vacancy is the dashed circle, the target iodides are ringed (drawn even outside the depth window). Arrows go from the vacancy to the
iodide sites it can exchange with (S1 x2, S2, S4, S5; projected onto the page), arrow width ~ sqrt(rate of
that hop at 300 K) on one scale for all panels. Structures: strained perfect 160-atom supercells.
Output: assets/hop_cross_section.png"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
from matplotlib import font_manager
from ase.io import read
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_neb import VASP_LEN, site_types
import diffusion_tensor as dt
FONT = "Inter" if any(f.name == "Inter" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "font.size": 9})
CM = 1 / 2.54
TXT, MUT, OR, PU, CS, BOND = "#0B0B0B", "#52514E", "#D85A30", "#7F77DD", "#1D9E75", "#888780"
HC = {"S1": PU, "S2": OR, "S4": TXT, "S5": "#A3A19C"}
V = 74                                     # equatorial (8d) vacancy site, perfect-cell index (start site of every NEB)
KT = dt.KB * 300.0
# strain sets: structure folder, E(8d)-E(4c), barriers from the lower end (as in the tensor scripts)
SETS = {
 ("100", -2.0): ("p100_eps-2.0", 0.0196, dict(S2=0.3405, S1=0.3771, S4=0.3012, S5=0.3566)),
 ("100", 0.0): ("eps+0.0", 0.00086, {}),
 ("100", 2.0): ("p100_eps+2.0", -0.0474, dict(S2=0.3375, S1=0.2903, S4=0.3627, S5=0.3442)),
 ("001", -2.0): ("eps-2.0", -0.0088, dict(S2=0.3371, S4=0.3346, S1=0.3471, S5=0.3801)),
 ("001", 0.0): ("eps+0.0", 0.00086, {}),
 ("001", 2.0): ("eps+2.0", -0.0203, dict(S2=0.3062, S4=0.2980, S1=0.3152, S5=0.3103)),
}
# neighbours of the vacancy by hop type, from the unstrained perfect supercell (same atom order everywhere)
p0 = read("vasp/02_pristine/POSCAR", format="vasp")
types = site_types(p0)
I = [a.index for a in p0 if a.symbol == "I"]
nbr = []
for j in I:
    if j == V:
        continue
    d = p0.get_distance(V, j, mic=True)
    for h in ("S1", "S2", "S4", "S5"):
        if sorted((types[V], types[j])) == sorted(("8d", "8d" if h == "S1" else "4c")) and abs(d - VASP_LEN[h]) < 0.02:
            nbr.append((h, j))

def rate(key, h):
    _, ds, b = SETS[key]
    B = dict(dt.BARRIER, **b)
    E8, E4 = ds, 0.0
    ets = (min(E8, E4) if h != "S1" else E8) + B[h]
    return 1e12 * np.exp(-(ets - E8) / KT)          # hop out of the 8d vacancy site

R = {key: {h: rate(key, h) for h in ("S1", "S2", "S4", "S5")} for key in SETS}
rmax = max(max(v.values()) for v in R.values())
AX = {"100": (2, 0, 1), "001": (0, 2, 1)}            # (horizontal, vertical, depth) as cell axes
LAB = {"100": ("c (in plane)", "a (film normal)"), "001": ("a (in plane)", "c (film normal)")}
fig, axs = plt.subplots(2, 3, figsize=(17 * CM, 12.5 * CM))
for row, pl in enumerate(("100", "001")):
    for col, e in enumerate((-2.0, 0.0, 2.0)):
        ax = axs[row, col]; key = (pl, e)
        at = read("vasp/08_fnv/%s/perfect/CONTCAR" % SETS[key][0], format="vasp")
        cell = at.cell.array; sym = at.get_chemical_symbols()
        hx, vy, dz = AX[pl]
        # positions relative to the vacancy, wrapped, plus images within the window
        rel = []
        for k in range(len(at)):
            f = np.linalg.solve(cell.T, at.positions[k] - at.positions[V]); f -= np.round(f)
            for n in [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]:
                r = (f + n) @ cell
                if abs(r[hx]) < 8.5 and abs(r[vy]) < 8.5 and abs(r[dz]) < 2.6:
                    rel.append((k, sym[k], r))
        pbs = [r for k, s, r in rel if s == "Pb"]; ios = [r for k, s, r in rel if s == "I"]
        for p in pbs:
            for q in ios:
                if np.linalg.norm(p - q) < 3.6:
                    ax.plot([p[hx], q[hx]], [p[vy], q[vy]], color=BOND, lw=0.6, zorder=1)
        for k, s, r in rel:
            if k == V and np.linalg.norm(r) < 0.1:
                ax.add_patch(Circle((0, 0), 0.62, fill=False, ls="--", lw=0.9, ec=TXT, zorder=4))
                continue
            col_, rad = {"Pb": (PU, 0.42), "I": (OR, 0.55), "Cs": (CS, 0.65)}[s]
            ax.add_patch(Circle((r[hx], r[vy]), rad, fc=col_, ec="white", lw=0.4, alpha=0.9, zorder=2))
        for h, j in nbr:
            f = np.linalg.solve(cell.T, at.positions[j] - at.positions[V]); f -= np.round(f)
            r = f @ cell
            # target iodide always drawn (it can lie outside the depth window), with a dark ring
            ax.add_patch(Circle((r[hx], r[vy]), 0.55, fc=OR, ec=TXT, lw=0.8, zorder=3))
            w = 0.5 + 4.5 * np.sqrt(R[key][h] / rmax)
            ax.add_patch(FancyArrowPatch((0, 0), (r[hx], r[vy]), arrowstyle="-|>", mutation_scale=6 + 2 * w,
                                         lw=w, color=HC[h], shrinkA=4, shrinkB=6, zorder=5))
            d2 = np.array([r[hx], r[vy]]); nrm = np.array([-d2[1], d2[0]]) / np.linalg.norm(d2)
            tp = 0.55 * d2 + 0.75 * nrm
            ax.text(*tp, h, fontsize=6.5, color=HC[h], ha="center", va="center", zorder=6, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
        ax.set_xlim(-7.2, 7.2); ax.set_ylim(-7.2, 7.2); ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_linewidth(0.5); sp.set_color(MUT)
        ax.set_title({-2.0: "−2 %", 0.0: "0 %", 2.0: "+2 %"}[e] + " strain", fontsize=8.5, color=TXT, pad=3)
        if col == 0:
            ax.set_ylabel(LAB[pl][1], fontsize=8, color=TXT)
        ax.set_xlabel(LAB[pl][0], fontsize=7.5, color=MUT, labelpad=2)
    fig.text(0.005, 0.73 - 0.465 * row, "(%s) film" % pl, rotation=90, va="center", fontsize=9, color=TXT, fontweight="bold")
from matplotlib.lines import Line2D
h1 = [Line2D([0], [0], marker="o", ls="", mfc=c, mec="white", ms=7) for c in (PU, OR, CS)]
h2 = [Line2D([0], [0], color=HC[h], lw=2.5) for h in ("S1", "S2", "S4", "S5")]
fig.legend(h1 + h2, ["Pb", "I", "Cs", "S1 (8d–8d)", "S2 (8d→4c)", "S4 (8d→4c)", "S5 (8d→4c)"],
           loc="lower center", ncol=7, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, 0.025), handletextpad=0.3, columnspacing=1.0)
fig.text(0.5, 0.008, "Dashed: 8d vacancy. Ringed I: sites it exchanges with (arrows projected on the page); width \u221d \u221a(rate), one scale for all panels.",
         ha="center", fontsize=7, color=MUT)
fig.subplots_adjust(left=0.05, right=0.99, top=0.95, bottom=0.11, wspace=0.06, hspace=0.18)
fig.savefig("assets/hop_cross_section.png", dpi=400, facecolor="white")
print("neighbours:", nbr)
for key in SETS:
    print(key, {h: "%.1e" % v for h, v in R[key].items()})
