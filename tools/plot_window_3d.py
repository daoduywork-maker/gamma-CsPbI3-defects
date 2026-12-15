"""3D illustration of the S1 vacancy hop (I at site 84 -> vacancy at site 74) through its Cs-Cs-Pb window.

Frame: origin at the hop midpoint, x along the hop, z toward the shared Pb, y = z cross x.
(a) perspective-free 3D view (painter's algorithm, shaded spheres): PbI6 octahedron of the shared Pb, the two neighbouring Pb, the window Cs pair,
    ghost positions of the moving I (schematic path, bulging 0.5 A away from the Pb), window triangle
    and the r_crit circle. Ions drawn at 0.45 x their radii so the path is visible.
(b) view along the hop through the window, ions at their full radii: r_crit circle and the I- size.
Geometry: vasp/08_fnv/eps+0.0/perfect/CONTCAR. Output: assets/vacancy_window_3d.png
"""
import numpy as np
from pathlib import Path
from ase.io import read
from scipy.optimize import fsolve
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, to_rgb
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT = Path(__file__).resolve().parents[1]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
PB, IC, CS, BOND, TXT, MUT = "#7F77DD", "#D85A30", "#1D9E75", "#888780", "#0B0B0B", "#52514E"
R_CS, R_PB, R_I = 1.67, 1.33, 2.20
VAC, MOV, BULGE = 74, 84, 0.5

at = read(ROOT / "vasp/08_fnv/eps+0.0/perfect/CONTCAR", format="vasp")
sym = np.array(at.get_chemical_symbols())
pb = np.where(sym == "Pb")[0]; cs = np.where(sym == "Cs")[0]; ii = np.where(sym == "I")[0]
rel = lambda k: at.get_distance(MOV, k, mic=True, vector=True)   # relative to the moving I
end = rel(VAC); mid = end / 2
nb = lambda k, pos: [p for p in pb if np.linalg.norm(rel(p) - pos) < 3.6]
s = list(set(nb(MOV, np.zeros(3))) & set(nb(VAC, end)))[0]
P_s = rel(s)
others = [p for p in set(nb(MOV, np.zeros(3))) | set(nb(VAC, end)) if p != s]
octI = [k for k in ii if np.linalg.norm(rel(k) - P_s) < 3.6]
csw = sorted(cs, key=lambda k: np.linalg.norm(rel(k) - mid))[:2]
csx = sorted(cs, key=lambda k: np.linalg.norm(rel(k) - mid))[2:6]

# frame
h = end / np.linalg.norm(end)
w = P_s - mid; w -= (w @ h) * h; w /= np.linalg.norm(w)
y = np.cross(w, h)
F = lambda r: np.array([(r - mid) @ h, (r - mid) @ y, (r - mid) @ w])

# window circle (same construction as hop_analysis)
C1, C2 = rel(csw[0]), rel(csw[1])
u = C2 - C1; v = P_s - C1
e1 = u / np.linalg.norm(u); v2 = v - (v @ e1) * e1; e2 = v2 / np.linalg.norm(v2)
p2 = [np.zeros(2), np.array([u @ e1, 0.0]), np.array([v @ e1, v @ e2])]
X, Yc, rc = fsolve(lambda x: [np.hypot(x[0] - p2[k][0], x[1] - p2[k][1]) - [R_CS, R_CS, R_PB][k] - x[2]
                              for k in range(3)], [p2[1][0] / 2, p2[2][1] / 3, 1.0])
ccen = C1 + X * e1 + Yc * e2
ring = lambda r, n=120: np.array([F(ccen + r * (np.cos(t) * e1 + np.sin(t) * e2)) for t in np.linspace(0, 2 * np.pi, n)])
path = lambda t: np.zeros(3) + t * end - 4 * t * (1 - t) * BULGE * w


from matplotlib.patches import Circle, Polygon
from matplotlib.colors import to_rgb

def rotm(elev, azim):
    a, e = np.radians(azim), np.radians(elev)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
    return Rx @ Rz          # rows: screen x, depth (toward viewer = -), screen y

class Scene:
    def __init__(self, R): self.R, self.items = R, []
    def P(self, r):
        q = self.R @ r; return np.array([q[0], q[2]]), q[1]      # screen xy, depth (larger = farther)
    def ball(self, r, rad, col, alpha=1.0, ghost=False, ls="-", ec=None):
        xy, d = self.P(r); self.items.append((d, "ball", xy, rad, col, alpha, ghost, ls, ec))
    def stick(self, a, b, col, lw, alpha=1.0, ls="-"):
        (xa, da), (xb, db) = self.P(a), self.P(b)
        self.items.append(((da + db) / 2 + 0.3, "stick", xa, xb, col, lw, alpha, ls))
    def draw(self, ax):
        for it in sorted(self.items, key=lambda t: -t[0]):
            if it[1] == "stick":
                _, _, xa, xb, col, lw, al, ls = it
                ax.plot([xa[0], xb[0]], [xa[1], xb[1]], color=col, lw=lw, alpha=al, ls=ls, solid_capstyle="round")
            else:
                _, _, xy, rad, col, al, ghost, ls, ec = it
                if ghost:
                    ax.add_patch(Circle(xy, rad, fc=(*to_rgb(col), al), ec=ec or col, lw=0.9, ls=ls)); continue
                base = np.array(to_rgb(col))
                for k, f in enumerate(np.linspace(1.0, 0.05, 14)):     # simple radial shading
                    c = base * (0.72 + 0.28 * (1 - f)) + (1 - f) ** 2.2 * (1 - base) * 0.85
                    off = (1 - f) * rad * 0.38
                    ax.add_patch(Circle((xy[0] - off, xy[1] + off), rad * f, fc=np.clip(c, 0, 1), ec="none",
                                        alpha=al))
                ax.add_patch(Circle(xy, rad, fc="none", ec=base * 0.6, lw=0.5, alpha=al))

fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.5), gridspec_kw=dict(width_ratios=[1.25, 1]))
# ---------------- (a) oblique 3D view
S, SI = 0.40, 0.30
ELEV, AZIM = [float(x) for x in __import__('os').environ.get('VIEW', '20,-150').split(',')]
sc = Scene(rotm(elev=ELEV, azim=AZIM))
for k in octI:
    sc.stick(F(P_s), F(rel(k)), BOND, 1.0)
for a_ in octI:
    for b_ in octI:
        if a_ < b_ and np.linalg.norm(rel(a_) - rel(b_)) < 4.8:
            sc.stick(F(rel(a_)), F(rel(b_)), PB, 0.5, alpha=0.35)
sc.ball(F(P_s), R_PB * S, PB)
for p in others:
    q = rel(p)
    for k in (MOV, VAC):
        if np.linalg.norm(q - rel(k)) < 3.6:
            sc.stick(F(q), F(rel(k)), BOND, 1.0, alpha=0.6)
    sc.ball(F(q), R_PB * S, PB, alpha=0.45)
for k in octI:
    if k not in (MOV, VAC):
        sc.ball(F(rel(k)), R_I * SI, IC, alpha=0.5)
for k in csw:
    sc.ball(F(rel(k)), R_CS * S, CS)
for t in (0.25, 0.5, 0.75):
    sc.ball(F(path(t)), R_I * SI, IC, alpha=0.16 if t != 0.5 else 0.3, ghost=True,
            ls="--" if t == 0.5 else "-", ec=IC)
sc.ball(F(path(0)), R_I * SI, IC)
sc.ball(F(end), R_I * SI, "#FFFFFF", alpha=0.0, ghost=True, ls="--", ec=TXT)
sc.draw(ax)
# window triangle, r_crit ring and path on top
tri2 = [sc.P(F(r))[0] for r in (C1, C2, P_s)]
ax.add_patch(Polygon(tri2, closed=True, fc=(*to_rgb(CS), 0.10), ec=MUT, lw=0.7, ls="--", zorder=20))
ring2 = np.array([sc.P(r)[0] for r in ring(rc)]); ax.plot(*ring2.T, color=TXT, lw=1.3, zorder=21)
pp = np.array([sc.P(F(path(t)))[0] for t in np.linspace(0, 0.93, 60)])
ax.plot(*pp.T, color=IC, lw=1.8, zorder=22)
ax.annotate("", xy=sc.P(F(path(1.0)))[0], xytext=pp[-1], zorder=23,
            arrowprops=dict(arrowstyle="-|>", color=IC, lw=1.8, mutation_scale=11))
def lab(r, txt, dx, dy, col, **kw):
    xy = sc.P(F(r))[0]; ax.text(xy[0] + dx, xy[1] + dy, txt, color=col, ha="center", va="center", fontsize=8,
                                zorder=30, **kw)
lab(np.zeros(3), "I⁻", 0, -1.25, IC)
lab(end, "vacancy", 0.2, -1.25, MUT)
lab(P_s, "shared Pb", 1.6, 0.35, MUT)
lab(C1, "Cs", 0, -1.15, CS); lab(C2, "Cs", 0, -1.15, CS)
ax.set_aspect("equal"); ax.axis("off")
xs = [sc.P(F(rel(k)))[0] for k in list(octI) + list(others) + list(csw)]
xs = np.array(xs); ax.set_xlim(xs[:, 0].min() - 1.2, xs[:, 0].max() + 1.2); ax.set_ylim(xs[:, 1].min() - 1.6, xs[:, 1].max() + 1.0)
ax.set_title("(a) S1 hop through the Cs–Cs–Pb window", fontsize=9, loc="left")

# ---------------- (b) looking along the hop, full radii
sb = Scene(rotm(elev=0, azim=-90))      # view direction = +x (the hop), screen x = -y, screen y = z
sb.ball(F(P_s), R_PB, PB)
for k in csw:
    sb.ball(F(rel(k)), R_CS, CS)
sb.draw(bx)
T2 = [sb.P(F(r))[0] for r in (C1, C2, P_s)]
bx.add_patch(Polygon(T2, closed=True, fc="none", ec=MUT, lw=0.7, ls="--", zorder=20))
bx.plot(*np.array([sb.P(r)[0] for r in ring(rc)]).T, color=TXT, lw=1.4, zorder=21)
bx.plot(*np.array([sb.P(r)[0] for r in ring(R_I)]).T, color=IC, lw=1.2, ls=(0, (3, 2)), zorder=21)
c0 = sb.P(F(ccen))[0]
bx.set_xlim(c0[0] - 4.8, c0[0] + 4.8); bx.set_ylim(c0[1] - 4.6, c0[1] + 4.4)
bx.set_aspect("equal"); bx.axis("off")
bx.text(c0[0], c0[1] - 3.6, f"r$_{{crit}}$ = {rc:.2f} Å (solid)", ha="center", fontsize=8)
bx.text(c0[0], c0[1] - 4.15, f"I⁻ radius = {R_I:.2f} Å (dashed)", ha="center", fontsize=8, color=IC)
bx.set_title("(b) Looking along the hop", fontsize=9, loc="left")
fig.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.02, wspace=0.05)
fig.savefig(__import__("os").environ.get("OUT", str(ROOT / "assets/vacancy_window_3d.png")), dpi=int(__import__("os").environ.get("DPI", "300")))
print("ok r_crit", round(rc, 3), "window tilt vs hop (deg):",
      round(np.degrees(np.arccos(abs(np.cross(e1, e2) @ h))), 1))
