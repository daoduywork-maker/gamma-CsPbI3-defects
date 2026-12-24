"""Three candidate descriptors of the V_I+ hop barriers (24 Dec), on (001), (100) and the finished (010) hops.

Barrier: intrinsic Ea_int = E_TS - (E_i + E_j)/2 (rows of vasp/06_strain/hop_length.txt, which collects
hop_analysis.txt for (001)/(100) and the (010) NEB energies; S6 at 0 % added, 0.434 eV).
Structures: strained perfect supercells vasp/08_fnv/<state>/perfect/CONTCAR (vacancy-free, as Smolders).

1  projected strain: cell strain e_i = L_i/L0_i - 1 (diagonal), hop unit vector u (unstrained cell);
   e_perp = sum_i e_i (1 - u_i^2) / 2 (mean strain in the plane normal to the hop, i.e. across the window),
   e_par = sum_i e_i u_i^2. Test: dEa = Ea_int - Ea_int(0) of every hop against e_perp, pooled over families.
2  family baseline + r_crit: Ea = a_family + b * r_crit, fitted on (001)+(100), then predicts (010).
3  bond-valence bottleneck: I- test ion moved from the start site to the vacancy site through the frozen
   perfect lattice (moving I removed); bond-valence sum V = sum exp((R0 - R)/b) over Pb and Cs within 6 A
   (Brese & O'Keeffe 1991: R0(Pb-I) 2.83, R0(Cs-I) 3.18 A, b 0.37 A); mismatch |V - 1| minimised over a
   +-1.6 A square in each of 21 planes normal to the hop; descriptor = max over planes (bottleneck).
Output: vasp/06_strain/descriptor_tests.txt
"""
import re, numpy as np
from pathlib import Path
from ase.io import read
R = Path(__file__).resolve().parents[1]; V = R / "vasp"
src = open(R / "tools/hop_analysis.py").read()
ns = {"np": np, "read": read}
exec(src[src.index("R_CS, R_PB ="):src.index("rows.append(\"## B.")], ns)    # mic(), descriptors()
descriptors = ns["descriptors"]
END = {"S2": 114, "S1": 84, "S4": 65, "S5": 79, "S6": 68}; START = 74
def fol(pl, e):
    if e == 0: return "eps+0.0"
    return {"001": "eps%+.1f", "100": "p100_eps%+.1f", "010": "p010_eps%+.1f"}[pl] % e
rows = []
for l in open(V / "06_strain/hop_length.txt"):
    m = re.match(r"^(001|100|010)\s+([+-][\d.]+)\s+(S\d)\s+([\d.]+)", l)
    if m: rows.append((m[1], float(m[2]), m[3], float(m[4])))
rows.append(("010", 0.0, "S6", 0.434))
cache = {}
def cell(f):
    if f not in cache: cache[f] = read(V / "08_fnv" / f / "perfect" / "CONTCAR", format="vasp")
    return cache[f]
L0 = cell("eps+0.0").cell.lengths()
u = {h: (lambda v: np.abs(v) / np.linalg.norm(v))(cell("eps+0.0").get_distance(START, j, mic=True, vector=True)) for h, j in END.items()}
# --- bond-valence bottleneck
R0 = {"Pb": 2.83, "Cs": 3.18}; B = 0.37
def bv_bottleneck(at, i, j):
    cart = at.positions; cellm = at.cell.array
    p0 = cart[i]; d = at.get_distance(i, j, mic=True, vector=True); p1 = p0 + d
    t_hat = d / np.linalg.norm(d)
    e1 = np.cross(t_hat, [1, 0, 0]); e1 = e1 if np.linalg.norm(e1) > 0.1 else np.cross(t_hat, [0, 1, 0]); e1 /= np.linalg.norm(e1)
    e2 = np.cross(t_hat, e1)
    sym = np.array(at.get_chemical_symbols())
    cats = [(k, R0[s]) for k, s in enumerate(sym) if s in R0]
    # cation images within 9 A of the hop midpoint
    mid = (p0 + p1) / 2
    pos, r0 = [], []
    sh = np.array([[a, b, c] for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]) @ cellm
    for k, rr in cats:
        for s in sh:
            q = cart[k] + s
            if np.linalg.norm(q - mid) < 9.0: pos.append(q); r0.append(rr)
    pos, r0 = np.array(pos), np.array(r0)
    g = np.linspace(-1.6, 1.6, 33)
    G1, G2 = np.meshgrid(g, g)
    best = []
    for t in np.linspace(0, 1, 21):
        c = p0 + t * d
        pts = c + G1.reshape(-1, 1) * e1 + G2.reshape(-1, 1) * e2
        dist = np.linalg.norm(pts[:, None, :] - pos[None, :, :], axis=2)
        Vbv = np.where(dist < 6.0, np.exp((r0[None, :] - dist) / B), 0.0).sum(1)
        best.append(np.abs(Vbv - 1).min())
    best = np.array(best)
    return best.max(), best[0]
out = ["# plane eps hop  Ea_int  dEa   e_perp(%)  e_par(%)  r_crit  BV_bottleneck"]
data = []
base = {r[2]: r[3] for r in rows if r[1] == 0.0}
for pl, e, h, ea in rows:
    at = cell(fol(pl, e))
    eps = at.cell.lengths() / L0 - 1
    ep = float(np.sum(eps * (1 - u[h] ** 2)) / 2); epar = float(np.sum(eps * u[h] ** 2))
    try:
        rc = descriptors(at, START, END[h])[3]
    except Exception:
        rc = np.nan
    bv, bv0 = bv_bottleneck(at, START, END[h])
    dea = ea - base.get(h, np.nan)
    data.append(dict(pl=pl, e=e, h=h, ea=ea, dea=dea, ep=100 * ep, epar=100 * epar, rc=rc, bv=bv))
    out.append("%s %+4.1f %s  %.4f %+.4f  %+6.2f  %+6.2f   %.3f   %.3f" % (pl, e, h, ea, dea, 100 * ep, 100 * epar, rc, bv))
fams = ("S1", "S2", "S4", "S5")
def r(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); k = ~(np.isnan(x) | np.isnan(y))
    return np.corrcoef(x[k], y[k])[0, 1] if k.sum() > 2 else np.nan
out += ["", "## 1 projected strain: dEa (change from 0 %) vs strain across / along the hop"]
D = [d for d in data if d["e"] != 0 and not np.isnan(d["dea"])]
out.append("pooled over S1 S2 S4 S5 S6 (n=%d): r(dEa, e_perp) = %+.2f   r(dEa, e_par) = %+.2f" % (len(D), r([d["dea"] for d in D], [d["ep"] for d in D]), r([d["dea"] for d in D], [d["epar"] for d in D])))
X = np.array([[d["ep"], d["epar"], 1] for d in D]); y = np.array([d["dea"] for d in D])
c, *_ = np.linalg.lstsq(X, y, rcond=None); pred = X @ c
out.append("linear fit dEa = %+.4f e_perp %+.4f e_par %+.4f (eV per %%): RMSE %.1f meV, r = %+.2f" % (c[0], c[1], c[2], 1000 * np.sqrt(((pred - y) ** 2).mean()), r(pred, y)))
for h in fams:
    s = [d for d in D if d["h"] == h]
    out.append("  %s n=%2d  r(dEa, e_perp) = %+.2f  r(dEa, e_par) = %+.2f" % (h, len(s), r([d["dea"] for d in s], [d["ep"] for d in s]), r([d["dea"] for d in s], [d["epar"] for d in s])))
out += ["", "## 2 family baseline + common r_crit slope: fit on (001)+(100), predict (010)"]
tr = [d for d in data if d["pl"] in ("001", "100") and d["h"] in fams and not np.isnan(d["rc"])]
te = [d for d in data if d["pl"] == "010" and d["e"] != 0 and d["h"] in fams and not np.isnan(d["rc"])]
A = np.array([[d["rc"]] + [1.0 if d["h"] == f else 0.0 for f in fams] for d in tr]); yt = np.array([d["ea"] for d in tr])
cf, *_ = np.linalg.lstsq(A, yt, rcond=None)
pt = A @ cf
out.append("common slope %.3f eV/A, baselines " % cf[0] + " ".join("%s %.3f" % (f, cf[1 + k]) for k, f in enumerate(fams)))
out.append("training (n=%d): RMSE %.1f meV" % (len(tr), 1000 * np.sqrt(((pt - yt) ** 2).mean())))
Ae = np.array([[d["rc"]] + [1.0 if d["h"] == f else 0.0 for f in fams] for d in te]); ye = np.array([d["ea"] for d in te]); pe = Ae @ cf
for d, p in zip(te, pe):
    out.append("  (010) %+4.1f %s  DFT %.3f  predicted %.3f  error %+5.1f meV  (r_crit %.3f)" % (d["e"], d["h"], d["ea"], p, 1000 * (p - d["ea"]), d["rc"]))
out.append("(010) prediction (n=%d): MAE %.1f meV, RMSE %.1f meV; baseline-only MAE %.1f meV" % (len(te), 1000 * np.abs(pe - ye).mean(), 1000 * np.sqrt(((pe - ye) ** 2).mean()), 1000 * np.abs(np.array([cf[1 + fams.index(d['h'])] + cf[0] * np.mean([x['rc'] for x in tr if x['h'] == d['h']]) for d in te]) - ye).mean()))
out += ["", "## 3 bond-valence bottleneck |V - 1| (I- test ion through the frozen perfect lattice)"]
out.append("pooled (n=%d): r(Ea_int, BV) = %+.2f" % (len(data), r([d["ea"] for d in data], [d["bv"] for d in data])))
out.append("pooled without S6: r = %+.2f" % r([d["ea"] for d in data if d["h"] != "S6"], [d["bv"] for d in data if d["h"] != "S6"]))
for h in fams:
    s = [d for d in data if d["h"] == h]
    out.append("  %s n=%2d  r = %+.2f   BV range %.3f-%.3f" % (h, len(s), r([d["ea"] for d in s], [d["bv"] for d in s]), min(d["bv"] for d in s), max(d["bv"] for d in s)))
fm = {h: (np.mean([d["ea"] for d in data if d["h"] == h]), np.mean([d["bv"] for d in data if d["h"] == h])) for h in ("S1", "S2", "S4", "S5", "S6")}
out.append("family means (Ea_int, BV): " + "  ".join("%s %.3f/%.3f" % (h, *fm[h]) for h in fm) + "   r over family means = %+.2f" % r([v[0] for v in fm.values()], [v[1] for v in fm.values()]))
txt = "\n".join(out); print(txt); (V / "06_strain/descriptor_tests.txt").write_text(txt + "\n")
