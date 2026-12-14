#!/usr/bin/env python3
"""3D vector map of the V_I+ hops under strain (14 Dec).
Each hop family (S1, S2, S4, S5) is drawn as a double-headed arrow through the origin along its
unit vector (hops go both ways), in crystal axes a, b, c. Arrow length = square root of the hop traffic of that family,
k_f = sum over hops of f of pi_i Gamma_ij (vacancy hops per second, 300 K), on one scale for all panels,
so a longer arrow means more hops of that kind. The strained film plane is shaded and the film normal
drawn as a dashed line. Rows: (100) film (normal a), (001) film (normal c); columns: -2, 0, +2 %.
Output: assets/hop_vectors.png"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from ase.io import read
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffusion_tensor as dt
FONT = "Inter" if any(f.name == "Inter" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "font.size": 9})
CM = 1 / 2.54
TXT, MUT, OR, PU = "#0B0B0B", "#52514E", "#D85A30", "#7F77DD"
HC = {"S1": PU, "S2": OR, "S4": TXT, "S5": "#A3A19C"}
C001 = {-2.0: 12.5403, 0.0: 12.3877, 2.0: 12.2463}
SETS = {
 ("100", -2.0): ([1.03315, 0.98, 0.98], 0.0196, dict(S2=0.3405, S1=0.3771, S4=0.3012, S5=0.3566)),
 ("100", 0.0): ([1.0, 1.0, 1.0], 0.00086, {}),
 ("100", 2.0): ([1 - 0.03085, 1.02, 1.02], -0.0474, dict(S2=0.3375, S1=0.2903, S4=0.3627, S5=0.3442)),
 ("001", -2.0): ([0.98, 0.98, C001[-2.0] / C001[0.0]], -0.0088, dict(S2=0.3371, S4=0.3346, S1=0.3471, S5=0.3801)),
 ("001", 0.0): ([1.0, 1.0, 1.0], 0.00086, {}),
 ("001", 2.0): ([1.02, 1.02, C001[2.0] / C001[0.0]], -0.0203, dict(S2=0.3062, S4=0.2980, S1=0.3152, S5=0.3103)),
}
unit = read("vasp/01_unitcell/relax/CONTCAR", format="vasp")
stypes, hops0 = dt.hop_list(unit)
KT = dt.KB * 300.0

def traffic(key):
    s, ds, b = SETS[key]
    E = {"4c": 0.0, "8d": ds}
    B = dict(dt.BARRIER, **b)
    Es = np.array([E[t] for t in stypes]); pi = np.exp(-Es / KT); pi /= pi.sum()
    k, u = {}, {}
    for i, j, r, lab in hops0:
        if lab not in ("S1", "S2", "S4", "S5"):
            continue
        ets = min(Es[i], Es[j]) + B[lab]
        k[lab] = k.get(lab, 0.0) + pi[i] * 1e12 * np.exp(-(ets - Es[i]) / KT)
        rr = r * np.array(s); u.setdefault(lab, np.abs(rr) / np.linalg.norm(rr))
    return k, u

K = {key: traffic(key) for key in SETS}
kmax = max(max(k.values()) for k, _ in K.values())
fig = plt.figure(figsize=(17 * CM, 11.5 * CM))
for row, (pl, normal, plane_axes, title) in enumerate((("100", 0, (1, 2), "(100) film: normal = a"),
                                                       ("001", 2, (0, 1), "(001) film: normal = c"))):
    for col, e in enumerate((-2.0, 0.0, 2.0)):
        ax = fig.add_subplot(2, 3, 3 * row + col + 1, projection="3d")
        k, u = K[(pl, e)]
        # film plane (shaded) and normal (dashed)
        g = np.linspace(-1.05, 1.05, 2); P, Q = np.meshgrid(g, g)
        X = [np.zeros_like(P)] * 3; X[plane_axes[0]] = P; X[plane_axes[1]] = Q
        ax.plot_surface(X[0], X[1], X[2], color="#DCDAF5", alpha=0.35, linewidth=0, shade=False)
        n = np.zeros(3); n[normal] = 1.15
        ax.plot(*np.c_[-n, n], "--", color=MUT, lw=0.8)
        for h in ("S1", "S2", "S4", "S5"):
            L = 1.05 * np.sqrt(k[h] / kmax)
            v = u[h] * L
            for sgn in (1, -1):
                ax.quiver(0, 0, 0, *(sgn * v), color=HC[h], lw=1.8 if h == "S1" else 1.3,
                          arrow_length_ratio=0.18, normalize=False)
        for i, lab in enumerate("abc"):
            w = np.zeros(3); w[i] = 1.25
            ax.text(*w, lab, color=TXT, fontsize=8, ha="center", va="center", fontweight="bold" if i == normal else "normal")
        ax.set_xlim(-1.1, 1.1); ax.set_ylim(-1.1, 1.1); ax.set_zlim(-1.1, 1.1)
        ax.set_box_aspect((1, 1, 1)); ax.set_axis_off()
        ax.view_init(elev=18, azim=-58)
        lab = {-2.0: "−2 %", 0.0: "0 %", 2.0: "+2 %"}[e]
        ax.set_title("(%s) strain %s" % (pl, lab) if e else "unstrained", fontsize=8.5, color=TXT, pad=-4)
    fig.text(0.01, 0.75 - 0.47 * row, title, rotation=90, va="center", fontsize=9, color=TXT)
from matplotlib.lines import Line2D
fig.legend([Line2D([0], [0], color=HC[h], lw=2) for h in ("S1", "S2", "S4", "S5")],
           ["S1 (8d–8d)", "S2 (4c–8d)", "S4 (4c–8d)", "S5 (4c–8d)"],
           loc="lower center", ncol=4, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 0.035))
fig.text(0.5, 0.012, "Arrow length \u221d \u221a(hops of that type per vacancy per second, 300 K), same scale in all panels; dashed: film normal; shaded: film plane",
         ha="center", fontsize=7, color=MUT)
fig.subplots_adjust(left=0.04, right=0.99, top=0.96, bottom=0.1, wspace=0.0, hspace=0.05)
fig.savefig("assets/hop_vectors.png", dpi=400, facecolor="white")
for key in SETS:
    print(key, {h: "%.2e" % v for h, v in K[key][0].items()})
