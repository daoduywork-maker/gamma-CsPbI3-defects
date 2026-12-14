"""Faithful hop map built from the relaxed gamma-CsPbI3 supercells.

Labels every I-I hop around one PbI6 octahedron (centre Pb 44, vacancy site 74 on it)
with the same rule as build_neb.py (end-site types + VASP length), takes atom positions
from vasp/08_fnv/<state>/perfect/CONTCAR, and barriers from tools/hop_analysis.SETS.
Outputs:
  assets/hop_viewer_data.json   - data for the interactive viewer
  (assets/hop_viewer.html embeds this JSON; canvas viewer, no external libraries)
  assets/octahedra_hops_computed.png - static views along a, b and c (unstrained)
"""
import json, sys, numpy as np
from pathlib import Path
from ase.io import read
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_neb import VASP_LEN, site_types, HOPS
import diffusion_tensor as dt

BARRIER0 = dict(dt.BARRIER)
DSITE0 = 0.00086
SETS = {  # (plane, eps): (E8d - E4c, barriers from the lower end) -- copy of hop_analysis.SETS
    ("100", -2.0): (0.0196, dict(S2=0.3405, S1=0.3771, S4=0.3012, S5=0.3566)),
    ("100", 2.0): (-0.0474, dict(S2=0.3375, S1=0.2903, S4=0.3627, S5=0.3442)),
    ("001", -2.0): (-0.0088, dict(S2=0.3371, S4=0.3346, S1=0.3471, S5=0.3801)),
    ("001", 2.0): (-0.0203, dict(S2=0.3062, S4=0.2980, S1=0.3152, S5=0.3103)),
}
STATES = [("Unstrained", "eps+0.0", None),
          ("(100) film, −2%", "p100_eps-2.0", ("100", -2.0)),
          ("(100) film, +2%", "p100_eps+2.0", ("100", 2.0)),
          ("(001) film, −2%", "eps-2.0", ("001", -2.0)),
          ("(001) film, +2%", "eps+2.0", ("001", 2.0))]
NORMAL = {None: None, ("100", -2.0): "a", ("100", 2.0): "a", ("001", -2.0): "c", ("001", 2.0): "c"}

p0 = read(ROOT / "vasp/02_pristine/POSCAR", format="vasp")
types = site_types(p0)
sym = p0.get_chemical_symbols()
pb = [i for i, s in enumerate(sym) if s == "Pb"]
V = 74
P0 = pb[int(np.argmin(p0.get_distances(V, pb, mic=True)))]

def frac_rel(at, k, ref):
    f = np.linalg.solve(at.cell.array.T, at.positions[k] - at.positions[ref])
    return f - np.round(f)

clus = {}
for k in range(len(p0)):
    f = frac_rel(p0, k, P0)
    if np.linalg.norm(f @ p0.cell.array) < 7.6:
        clus[k] = f
centI = [k for k, f in clus.items() if sym[k] == "I" and np.linalg.norm(f @ p0.cell.array) < 3.6]

hops, seen = [], set()
for i in centI:
    for j, fj in clus.items():
        if sym[j] != "I" or j == i or tuple(sorted((i, j))) in seen:
            continue
        L = np.linalg.norm((fj - clus[i]) @ p0.cell.array)
        for h, (t1, t2, _) in HOPS.items():
            if sorted((types[i], types[j])) == sorted((t1, t2)) and abs(L - VASP_LEN[h]) < 0.02:
                seen.add(tuple(sorted((i, j))))
                hops.append(dict(i=i, j=j, h=h, edge=(j in centI)))

def energies(key):
    ds, b = SETS[key] if key else (DSITE0, {})
    B = dict(BARRIER0); B.update(b)
    return ds, B

out = dict(center=P0, vacancy=V, centralI=centI, atoms=[dict(k=k, el=sym[k], site=types.get(k, "")) for k in clus],
           hops=hops, states=[])
for name, fol, key in STATES:
    at = read(ROOT / f"vasp/08_fnv/{fol}/perfect/CONTCAR", format="vasp")
    pos = {}
    for k, f0 in clus.items():
        f = frac_rel(at, k, P0); f = f + np.round(f0 - f)
        pos[k] = (f @ at.cell.array).round(3).tolist()
    ds, B = energies(key)
    E = {"4c": 0.0, "8d": ds}
    bar = {}
    for h, (t1, t2, _) in HOPS.items():
        if h not in B:
            continue
        ets = min(E[t1], E[t2]) + B[h]
        bar[h] = {t: round(ets - E[t], 4) for t in {t1, t2}}
    out["states"].append(dict(name=name, normal=NORMAL[key], pos=pos, barrier=bar,
                              cell=np.round(at.cell.lengths(), 3).tolist(), dsite=ds))
(ROOT / "assets/hop_viewer_data.json").write_text(json.dumps(out))

# ---------- static figure (unstrained, three projections) ----------
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
HC = {"S1": "#7F77DD", "S2": "#D85A30", "S3": "#1D9E75", "S4": "#0B0B0B", "S5": "#A3A19C", "S6": "#3B8BD4"}
st = out["states"][0]
P = {int(k): np.array(v) for k, v in st["pos"].items()}
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.7))
views = [("along a", 2, 1, "c", "b"), ("along b", 0, 2, "a", "c"), ("along c", 0, 1, "a", "b")]
for ax, (t, x, y, xl, yl) in zip(axs, views):
    for k in [P0] + centI:
        pass
    for k in centI:  # Pb-I bonds
        ax.plot([P[P0][x], P[k][x]], [P[P0][y], P[k][y]], color="#888780", lw=0.8, zorder=1)
    for hp in hops:
        if not hp["edge"]:
            continue
        a, b = P[hp["i"]], P[hp["j"]]
        ax.plot([a[x], b[x]], [a[y], b[y]], color=HC[hp["h"]], lw=2.2, zorder=2)
        m = (a + b) / 2
        ax.text(m[x], m[y], hp["h"], fontsize=7, ha="center", va="center", color=HC[hp["h"]],
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"), zorder=4)
    for k in centI:
        ax.scatter(P[k][x], P[k][y], s=60, color="#D85A30", ec="white", lw=0.6, zorder=3)
        ax.text(P[k][x], P[k][y] - 0.55, types[k], fontsize=6.5, ha="center", va="top", color="#52514E")
    ax.scatter(P[P0][x], P[P0][y], s=70, color="#7F77DD", ec="white", lw=0.6, zorder=3)
    ax.set_title(t, fontsize=9); ax.set_xlabel(xl + " (Å)"); ax.set_ylabel(yl + " (Å)")
    ax.set_aspect("equal"); ax.margins(0.18)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(ROOT / "assets/octahedra_hops_computed.png", dpi=300)
from collections import Counter
print("edges:", Counter(h["h"] for h in hops if h["edge"]), "| all:", len(hops))
