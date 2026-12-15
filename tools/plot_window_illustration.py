"""Illustration of one vacancy hop (S1, site 84 -> vacancy at site 74) and its Kilner-Brook window.

(a) side view of the hop: plane spanned by the hop direction and the shared Pb; Cs projected
(b) the window: Cs-Cs-Pb triangle in its own plane, ions at their radii, critical circle r_crit,
    compared with the I- radius
(c) r_crit of S1 and S4 under (100) strain (values from vasp/06_strain/hop_analysis.txt)
Geometry from vasp/08_fnv/eps+0.0/perfect/CONTCAR (unstrained).
Output: assets/vacancy_window.png
"""
import sys, numpy as np
from pathlib import Path
from ase.io import read
from scipy.optimize import fsolve
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
ROOT = Path(__file__).resolve().parents[1]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
PB, IC, CS, BOND, TXT, MUT = "#7F77DD", "#D85A30", "#1D9E75", "#888780", "#0B0B0B", "#52514E"
R_CS, R_PB, R_I = 1.67, 1.33, 2.20
VAC, MOV = 74, 84

at = read(ROOT / "vasp/08_fnv/eps+0.0/perfect/CONTCAR", format="vasp")
sym = np.array(at.get_chemical_symbols())
pb = np.where(sym == "Pb")[0]; cs = np.where(sym == "Cs")[0]
def rel(k, o):  # position of k relative to o (minimum image)
    return at.get_distance(o, k, mic=True, vector=True)
start = np.zeros(3); end = rel(VAC, MOV); mid = end / 2
def pbn(k, origin):
    return [p for p in pb if np.linalg.norm(rel(p, k)) < 3.6]
s = list(set(pbn(MOV, 0)) & set(pbn(VAC, 0)))[0]
other = [p for p in set(pbn(MOV, 0)) | set(pbn(VAC, 0)) if p != s]
P_s = rel(s, MOV)
csd = sorted(cs, key=lambda k: np.linalg.norm(rel(k, MOV) - mid))[:2]
C1, C2 = rel(csd[0], MOV), rel(csd[1], MOV)

# ---- window plane and r_crit (same construction as hop_analysis.descriptors)
u = C2 - C1; v = P_s - C1
e1 = u / np.linalg.norm(u); v2 = v - (v @ e1) * e1; e2 = v2 / np.linalg.norm(v2)
p2 = [np.zeros(2), np.array([u @ e1, 0.0]), np.array([v @ e1, v @ e2])]
rad = [R_CS, R_CS, R_PB]
X, Y, rc = fsolve(lambda x: [np.hypot(x[0] - p2[k][0], x[1] - p2[k][1]) - rad[k] - x[2] for k in range(3)],
                  [p2[1][0] / 2, p2[2][1] / 3, 1.0])
print("r_crit", rc, "shared Pb", s, "Cs", csd)

fig = plt.figure(figsize=(7.2, 2.9))
gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1.0, 0.85], wspace=0.35)
ax, bx, cx = (fig.add_subplot(gs[0, k]) for k in range(3))

# ---- (a) side view
h = end / np.linalg.norm(end)
w = P_s - mid; w = w - (w @ h) * h; w /= np.linalg.norm(w)
pr = lambda r: np.array([(r - mid) @ h, (r - mid) @ w])
for a_, b_ in ((start, P_s), (end, P_s)):
    A, B = pr(a_), pr(b_); ax.plot([A[0], B[0]], [A[1], B[1]], color=BOND, lw=1.0, zorder=1)
for C in (C1, C2):
    q = pr(C); ax.add_patch(Circle(q, 0.5, color=CS, alpha=0.55, lw=0, zorder=2))
q = pr(P_s); ax.add_patch(Circle(q, 0.6, color=PB, lw=0, zorder=3))
ax.text(q[0] - 0.8, q[1] + 0.2, "shared Pb", ha="right", fontsize=8, color=MUT)
A = pr(start); B = pr(end)
ax.add_patch(Circle(A, 0.55, color=IC, ec="white", lw=0.8, zorder=4))
ax.add_patch(Circle(B, 0.55, fc="none", ec=TXT, lw=1.0, ls="--", zorder=4))
ax.text(A[0], A[1] - 0.95, "I⁻", ha="center", fontsize=8, color=IC)
ax.text(B[0], B[1] - 0.95, "vacancy", ha="center", fontsize=8, color=MUT)
ax.add_patch(FancyArrowPatch(A + [0.6, -0.05], B - [0.6, 0.05], connectionstyle="arc3,rad=0.35",
                             arrowstyle="-|>", mutation_scale=10, color=IC, lw=1.4, zorder=5))
M = pr(mid); ax.plot([M[0], M[0]], [M[1] - 1.6, M[1] + 1.2], color=TXT, lw=0.8, ls=":", zorder=1)
ax.annotate("window\n(saddle)", xy=(M[0], M[1] - 1.55), xytext=(M[0] + 1.6, M[1] - 2.7), ha="center", va="top",
            fontsize=7.5, color=TXT, arrowprops=dict(arrowstyle="-", color=TXT, lw=0.6))
for C, lab in ((C1, "Cs"), (C2, "Cs")):
    q = pr(C); ax.text(q[0] + 0.62, q[1], lab, fontsize=7.5, color=CS, va="center")
ax.set_aspect("equal"); ax.set_xlim(-4.2, 4.2); ax.set_ylim(-4.3, 4.6); ax.axis("off")
ax.set_title("(a) S1 hop", fontsize=9, loc="left")

# ---- (b) the window
for k, (pp, r) in enumerate(zip(p2, rad)):
    bx.add_patch(Circle(pp, r, color=CS if k < 2 else PB, alpha=0.75, lw=0, zorder=2))
    bx.text(pp[0], pp[1], "Cs⁺" if k < 2 else "Pb²⁺", ha="center", va="center", color="white",
            fontsize=8, weight="bold", zorder=3)
tri = np.array(p2 + [p2[0]]); bx.plot(tri[:, 0], tri[:, 1], color=MUT, lw=0.7, ls="--", zorder=1)
bx.add_patch(Circle((X, Y), R_I, fc="none", ec=IC, lw=1.1, ls=(0, (3, 2)), zorder=4))
bx.add_patch(Circle((X, Y), rc, fc="white", ec=TXT, lw=1.2, zorder=4))
bx.plot([X, X + rc], [Y, Y], color=TXT, lw=0.9, zorder=5)
bx.text(X + rc / 2, Y + 0.18, "r$_{crit}$", ha="center", fontsize=7.5, zorder=6)
ylo = min(q[1] for q in p2) - R_CS
bx.text(X, ylo - 0.35, f"r$_{{crit}}$ = {rc:.2f} \u00c5 (solid)", ha="center", va="top", fontsize=7.5, color=TXT)
bx.text(X, ylo - 1.3, f"I\u207b radius = {R_I:.2f} \u00c5 (dashed)", ha="center", va="top", fontsize=7.5, color=IC)
bx.set_aspect("equal"); bx.axis("off")
pad = 2.2
bx.set_xlim(min(q[0] for q in p2) - pad, max(q[0] for q in p2) + pad)
bx.set_ylim(min(q[1] for q in p2) - pad - 1.3, max(q[1] for q in p2) + pad)
bx.set_title("(b) Window", fontsize=9, loc="left")

# ---- (c) r_crit under (100) strain
eps = [-2, -1, 0, 1, 2]
S1 = [1.736, 1.775, 1.811, 1.854, 1.890]; S4 = [1.505, 1.489, 1.473, 1.454, 1.451]
cx.plot(eps, S1, "o-", color=PB, ms=4, lw=1.4, label="S1 (barrier from 8d 0.38 → 0.29 eV)")
cx.plot(eps, S4, "o-", color=TXT, ms=4, lw=1.4, label="S4 (barrier from 8d 0.28 → 0.36 eV)")
cx.set_xlabel("(100) strain (%)"); cx.set_ylabel("r$_{crit}$ (Å)")
cx.set_xticks(eps); cx.set_ylim(1.38, 1.98)
cx.legend(frameon=False, fontsize=7, loc="center", bbox_to_anchor=(0.66, 0.40))
for sp in ("top", "right"): cx.spines[sp].set_visible(False)
cx.set_title("(c) Window vs strain", fontsize=9, loc="left")

fig.savefig(ROOT / "assets/vacancy_window.png", dpi=300, bbox_inches="tight")
