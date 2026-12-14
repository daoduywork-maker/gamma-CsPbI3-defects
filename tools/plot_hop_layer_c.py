"""View along c of one octahedral layer of gamma-CsPbI3 with every short hop labelled.

Central octahedron (Pb 44, vacancy site 74 ringed) in full colour with labels; the
neighbouring octahedra of the same layer show the same hop families faded, so the
surroundings of each edge (Cs above/below, tilt of the neighbours) can be compared.
Positions: vasp/08_fnv/eps+0.0/perfect/CONTCAR. Labels: build_neb rule (site types + length).
Output: assets/octahedra_hops_c_layer.png
"""
import sys, numpy as np
from pathlib import Path
from ase.io import read
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_neb import VASP_LEN, site_types, HOPS

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
HC = {"S1": "#7F77DD", "S2": "#D85A30", "S3": "#1D9E75", "S4": "#0B0B0B", "S5": "#A3A19C", "S6": "#3B8BD4"}
PB, I_C, CS, BOND, MUT = "#7F77DD", "#D85A30", "#1D9E75", "#888780", "#52514E"
CENTER, VAC, WIN = 44, 74, 11.0
HOP_LABELS = False   # colour alone identifies the hop family

p0 = read(ROOT / "vasp/02_pristine/POSCAR", format="vasp")
types = site_types(p0)
at = read(ROOT / "vasp/08_fnv/eps+0.0/perfect/CONTCAR", format="vasp")
cell = at.cell.array
sym = at.get_chemical_symbols()
# periodic images around the centre Pb
c0 = at.positions[CENTER]
img = []
for n1 in range(-2, 3):
    for n2 in range(-2, 3):
        for n3 in range(-1, 2):
            sh = np.array([n1, n2, n3]) @ cell
            for k, p in enumerate(at.positions):
                r = p + sh - c0
                if abs(r[0]) < WIN + 4 and abs(r[1]) < WIN + 4 and abs(r[2]) < 7:
                    img.append((k, r))
pbs = [(k, r) for k, r in img if sym[k] == "Pb" and abs(r[2]) < 1.5]
Is = [(k, r) for k, r in img if sym[k] == "I"]
Cs = [(k, r) for k, r in img if sym[k] == "Cs" and abs(r[2]) < 5]

FR = np.linalg.inv(cell)
def label(i, ri, j, rj):
    L = np.linalg.norm(((rj - ri) @ FR) @ p0.cell.array)   # same edge in the pristine cell
    tol = 0.02
    for h, (t1, t2, _) in HOPS.items():
        if h in HC and sorted((types[i], types[j])) == sorted((t1, t2)) and abs(L - VASP_LEN[h]) < tol:
            return h
    return None

fig, ax = plt.subplots(figsize=(6.2, 6.0))
octs = []
for kp, rp in pbs:
    lig = [(k, r) for k, r in Is if np.linalg.norm(r - rp) < 3.6]
    if len(lig) != 6:
        continue
    octs.append((kp, rp, lig))
octs.sort(key=lambda o: o[1][2])
unl = []
for kp, rp, lig in octs:
    central = np.linalg.norm(rp) < 0.1
    if np.hypot(*rp[:2]) > WIN and not central:
        continue
    eq = [(k, r) for k, r in lig if abs(r[2] - rp[2]) < 1.6]
    ang = sorted(eq, key=lambda kr: np.arctan2(kr[1][1] - rp[1], kr[1][0] - rp[0]))
    ax.add_patch(Polygon([r[:2] for _, r in ang], closed=True, fc=PB, alpha=0.22 if central else 0.08,
                         ec="none", zorder=1))
    a_ = 1.0 if central else 0.35
    for x in range(6):
        for y in range(x + 1, 6):
            (i, ri), (j, rj) = lig[x], lig[y]
            if np.linalg.norm(ri - rj) > 4.9:
                continue
            h = label(i, ri, j, rj)
            if h is None:
                unl.append((i, j)); continue
            # edges to the apical I below the Pb are dashed (they overlap the upper ones in this view)
            below = types[i] != types[j] and min(ri[2], rj[2]) < rp[2] - 1.6
            ax.plot([ri[0], rj[0]], [ri[1], rj[1]], color=HC[h], lw=2.4 if central else 1.4,
                    alpha=a_, zorder=3 if central else 2, solid_capstyle="round",
                    ls=(0, (3, 1.6)) if below else "-")
            if central and HOP_LABELS:
                # label 60 % of the way out from the apical (4c) end so the labels spread
                a4, b4 = (ri, rj) if types[i] == "4c" else (rj, ri)
                m = a4 + 0.6 * (b4 - a4) if types[i] != types[j] else (ri + rj) / 2
                if types[i] != types[j]:   # push upper/lower labels to opposite sides of the line
                    d = (b4 - a4)[:2]; nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d)
                    m = m.copy(); m[:2] += (-0.42 if below else 0.42) * nrm
                ax.text(m[0], m[1], h, fontsize=7.5, ha="center", va="center", color=HC[h], weight="bold",
                        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9), zorder=8)
    for k, r in lig:
        ax.plot([rp[0], r[0]], [rp[1], r[1]], color=BOND, lw=0.6, alpha=a_, zorder=2)
# Cs: above the layer filled, below as rings
for k, r in Cs:
    if np.hypot(*r[:2]) > WIN + 1:
        continue
    if r[2] > 0:
        ax.scatter(r[0], r[1], s=55, color=CS, ec="white", lw=0.6, zorder=6)
    else:
        ax.scatter(r[0], r[1], s=55, facecolor="none", ec=CS, lw=1.2, zorder=6)
# I and Pb of the layer
drawn = set()
for kp, rp, lig in octs:
    if np.hypot(*rp[:2]) > WIN and np.linalg.norm(rp) > 0.1:
        continue
    central = np.linalg.norm(rp) < 0.1
    ax.scatter(rp[0], rp[1], s=70 if central else 45, color=PB, ec="white", lw=0.6, zorder=7,
               alpha=1 if central else 0.55)
    for k, r in lig:
        key = tuple(np.round(r, 1))
        if key in drawn:
            continue
        drawn.add(key)
        ax.scatter(r[0], r[1], s=50 if central else 32, color=I_C, ec="white", lw=0.5, zorder=7,
                   alpha=1 if central else 0.6)
        if central:
            u = r[:2] / (np.linalg.norm(r[:2]) + 1e-9)          # push site labels outward
            ax.text(r[0] + 0.75 * u[0], r[1] + 0.75 * u[1], types[k], fontsize=6.5, ha="center", va="center",
                    color=MUT, zorder=9)
        if central and k == VAC:
            ax.scatter(r[0], r[1], s=200, facecolor="none", ec="#0B0B0B", lw=1.0, ls="--", zorder=9)

ax.set_xlim(-WIN, WIN); ax.set_ylim(-WIN, WIN); ax.set_aspect("equal")
ax.set_xlabel("a (Å)"); ax.set_ylabel("b (Å)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_title("View along c, one octahedral layer (unstrained)", fontsize=9)
hand = [Line2D([], [], color=HC[h], lw=2.4, label=h) for h in HC]
hand += [Line2D([], [], marker="o", ls="", color=PB, mec="white", label="Pb"),
         Line2D([], [], marker="o", ls="", color=I_C, mec="white", label="I"),
         Line2D([], [], marker="o", ls="", color=CS, mec="white", label="Cs above"),
         Line2D([], [], marker="o", ls="", mfc="none", mec=CS, label="Cs below"),
         Line2D([], [], marker="o", ls="", mfc="none", mec="#0B0B0B", ms=9, label="vacancy site 74"),
         Line2D([], [], color=MUT, lw=1.6, label="edge to apical I above Pb"),
         Line2D([], [], color=MUT, lw=1.6, ls=(0, (3, 1.6)), label="edge to apical I below Pb")]
ax.legend(handles=hand, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(ROOT / "assets/octahedra_hops_c_layer.png", dpi=300, bbox_inches="tight")
print("octahedra:", len(octs), "unlabelled edges:", len(unl))
