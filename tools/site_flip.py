"""Why does the iodine vacancy switch between 4c and 8d under strain?

For each strained perfect supercell (vasp/08_fnv/*/perfect/CONTCAR) and each I site type:
  phi   : Madelung (Ewald) site potential from formal charges Cs+1 Pb+2 I-1. Removing I- costs +phi
          (point charges, unscreened: trend only)
  d_Cs  : mean distance to the 4 nearest Cs
  l_Pb  : mean Pb-I bond length
For the defect cells (vac, vac_apical, vac_equatorial), outward relaxation of the 2 Pb next to the vacancy.
Compared with E(8d) - E(4c) from the eFNV supercells (diffusion_tensor / hop_analysis SETS).
Output: vasp/06_strain/site_flip.txt
"""
import sys, numpy as np
from pathlib import Path
from scipy.special import erfc
from ase.io import read
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_neb import site_types
types = site_types(read(ROOT / "vasp/02_pristine/POSCAR", format="vasp"))
KE = 14.399645  # e^2/(4 pi eps0) in eV*A
Q = {"Cs": 1.0, "Pb": 2.0, "I": -1.0}

def ewald_phi(at, alpha=0.35, rcut=14.0, kmax=7):
    pos, cell = at.positions, at.cell.array
    q = np.array([Q[s] for s in at.get_chemical_symbols()])
    n = len(q); V = at.get_volume()
    phi = np.zeros(n)
    nr = [int(np.ceil(rcut / np.linalg.norm(c))) for c in cell]
    shifts = np.array([[i, j, k] for i in range(-nr[0], nr[0] + 1) for j in range(-nr[1], nr[1] + 1)
                       for k in range(-nr[2], nr[2] + 1)]) @ cell
    for i in range(n):
        d = pos[None, :, :] - pos[i] + shifts[:, None, :]
        r = np.linalg.norm(d, axis=2)
        m = (r > 1e-8) & (r < rcut)
        phi[i] += np.sum((q[None, :] * erfc(alpha * r) / np.where(m, r, 1))[m])
    rec = 2 * np.pi * np.linalg.inv(cell).T
    ks = np.array([[i, j, k] for i in range(-kmax, kmax + 1) for j in range(-kmax, kmax + 1)
                   for k in range(-kmax, kmax + 1) if (i, j, k) != (0, 0, 0)]) @ rec
    k2 = np.sum(ks ** 2, axis=1)
    S = np.exp(1j * pos @ ks.T)                       # n x nk
    rho = (q[:, None] * S).sum(0)                     # structure factor
    pref = 4 * np.pi / V * np.exp(-k2 / (4 * alpha ** 2)) / k2
    phi += np.real(np.conj(S) * rho[None, :] * pref[None, :]).sum(1)
    phi -= 2 * alpha / np.sqrt(np.pi) * q             # remove self term
    return KE * phi

def local(at):
    sym = at.get_chemical_symbols()
    cs = [i for i, s in enumerate(sym) if s == "Cs"]; pb = [i for i, s in enumerate(sym) if s == "Pb"]
    phi = ewald_phi(at)
    res = {}
    for t in ("4c", "8d"):
        idx = [i for i, s in enumerate(sym) if s == "I" and types[i] == t]
        dcs = [np.sort(at.get_distances(i, cs, mic=True))[:4].mean() for i in idx]
        lpb = [np.sort(at.get_distances(i, pb, mic=True))[:2].mean() for i in idx]
        res[t] = (np.mean([phi[i] for i in idx]), np.mean(dcs), np.mean(lpb))
    return res

def pb_relax(fol, vdir):
    p = read(ROOT / f"vasp/08_fnv/{fol}/perfect/CONTCAR", format="vasp")
    f = ROOT / f"vasp/08_fnv/{fol}/{vdir}/CONTCAR"
    if not f.exists():
        return None
    v = read(f, format="vasp")
    # vacancy = perfect I with no atom of the defect cell within 1 A
    I = [i for i, s in enumerate(p.get_chemical_symbols()) if s == "I"]
    vac = None
    for i in I:
        d = v.positions - p.positions[i]
        fr = np.linalg.solve(v.cell.array.T, d.T).T; fr -= np.round(fr)
        if np.min(np.linalg.norm(fr @ v.cell.array, axis=1)) > 1.0:
            vac = i; break
    sym = p.get_chemical_symbols()
    pb = [i for i, s in enumerate(sym) if s == "Pb"]
    out = []
    for j in np.array(pb)[np.argsort(p.get_distances(vac, pb, mic=True))[:2]]:
        # match Pb j in defect cell by nearest position
        d = v.positions - p.positions[j]
        fr = np.linalg.solve(v.cell.array.T, d.T).T; fr -= np.round(fr)
        k = np.argmin(np.linalg.norm(fr @ v.cell.array, axis=1))
        r0 = p.get_distance(vac, j, mic=True)
        dv = v.positions[k] - p.positions[vac]
        fr = np.linalg.solve(v.cell.array.T, dv); fr -= np.round(fr)
        out.append(np.linalg.norm(fr @ v.cell.array) - r0)
    return types[vac], np.mean(out)

STATES = [("(001)", -2, "eps-2.0", -0.0088), ("(001)", -1, "eps-1.0", -0.0043), ("unstrained", 0, "eps+0.0", 0.00086),
          ("(001)", 1, "eps+1.0", -0.0065), ("(001)", 2, "eps+2.0", -0.0203),
          ("(100)", -2, "p100_eps-2.0", 0.0196), ("(100)", -1, "p100_eps-1.0", 0.0108),
          ("(100)", 1, "p100_eps+1.0", -0.01776), ("(100)", 2, "p100_eps+2.0", -0.0474)]
L = ["# E8d-E4c (meV, eFNV DFT) vs differences 8d - 4c of: Madelung cost of removing I- (eV, unscreened point charges),",
     "# mean distance to 4 nearest Cs (A), mean Pb-I bond (A); then outward relaxation of the 2 Pb next to the vacancy (A)",
     "# plane  eps   dE_DFT  dphi(eV)  d_Cs(8d) d_Cs(4c)  dd_Cs   l_Pb(8d) l_Pb(4c)  dl_Pb   Pb relax 4c / 8d"]
rows = []
for pl, e, fol, ds in STATES:
    r = local(read(ROOT / f"vasp/08_fnv/{fol}/perfect/CONTCAR", format="vasp"))
    rel = {}
    for vd in ("vac", "vac_apical", "vac_equatorial"):
        x = pb_relax(fol, vd)
        if x: rel[x[0]] = x[1]
    dphi = r["8d"][0] - r["4c"][0]; ddc = r["8d"][1] - r["4c"][1]; dl = r["8d"][2] - r["4c"][2]
    rows.append((ds * 1000, dphi, ddc, dl))
    rs = f"{rel.get('4c', np.nan):.3f} / {rel.get('8d', np.nan):.3f}"
    L.append(f"{pl:10s} {e:+d}  {ds*1000:+6.1f}  {dphi:+7.3f}   {r['8d'][1]:.3f}   {r['4c'][1]:.3f}   {ddc:+.3f}   "
             f"{r['8d'][2]:.4f}  {r['4c'][2]:.4f}  {dl:+.4f}   {rs}")
A = np.array(rows)
L.append("")
L.append("# Pearson r with dE_DFT (n = 9):  dphi %+.2f   dd_Cs %+.2f   dl_Pb %+.2f" %
         tuple(np.corrcoef(A[:, 0], A[:, k])[0, 1] for k in (1, 2, 3)))
for name, sel in (("(100) only + unstrained", [0 if False else i for i in range(9) if STATES[i][0] != "(001)"]),
                  ("(001) only + unstrained", [i for i in range(9) if STATES[i][0] != "(100)"])):
    B = A[sel]
    L.append(f"# {name} (n = {len(sel)}):  dphi %+.2f   dd_Cs %+.2f   dl_Pb %+.2f" %
             tuple(np.corrcoef(B[:, 0], B[:, k])[0, 1] for k in (1, 2, 3)))
txt = "\n".join(L); print(txt)
(ROOT / "vasp/06_strain/site_flip.txt").write_text(txt + "\n")
