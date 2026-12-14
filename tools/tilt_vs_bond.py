"""How strain is taken up in gamma-CsPbI3: Pb-I bond stretch vs octahedral tilt.

For every Pb-I-Pb link in the strained perfect supercells (vasp/08_fnv/*/perfect/CONTCAR):
  d(Pb-Pb) = |l1 + l2| with bond lengths l1, l2 and angle theta.
Change of the mean Pb-Pb distance is split into a bond part and an angle part using
  d = sqrt(l1^2 + l2^2 - 2 l1 l2 cos(theta)), linearised around the unstrained link.
Links are grouped by I site: 4c (apical, Pb-Pb along c) and 8d (equatorial, in the a-b plane).
Output: vasp/06_strain/tilt_vs_bond.txt
"""
import numpy as np
from pathlib import Path
from ase.io import read
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_neb import site_types
types = site_types(read(ROOT / "vasp/02_pristine/POSCAR", format="vasp"))

def links(fol):
    at = read(ROOT / f"vasp/08_fnv/{fol}/perfect/CONTCAR", format="vasp")
    sym = at.get_chemical_symbols()
    pb = [i for i, s in enumerate(sym) if s == "Pb"]
    out = []
    for i, s in enumerate(sym):
        if s != "I":
            continue
        d = at.get_distances(i, pb, mic=True, vector=True)
        n = np.linalg.norm(d, axis=1)
        j = np.argsort(n)[:2]
        v1, v2 = d[j[0]], d[j[1]]
        l1, l2 = np.linalg.norm(v1), np.linalg.norm(v2)
        th = np.degrees(np.arccos(np.dot(v1, v2) / l1 / l2))
        out.append((i, types[i], l1, l2, th, np.linalg.norm(v1 - v2)))
    return out

STATES = [("(001)", -2, "eps-2.0"), ("(001)", -1, "eps-1.0"), ("(001)", 1, "eps+1.0"), ("(001)", 2, "eps+2.0"),
          ("(100)", -2, "p100_eps-2.0"), ("(100)", -1, "p100_eps-1.0"), ("(100)", 1, "p100_eps+1.0"),
          ("(100)", 2, "p100_eps+2.0")]
ref = {r[0]: r for r in links("eps+0.0")}
lines = ["# Strain uptake: change of mean Pb-Pb distance across each I site, split into bond and angle parts",
         "# site  plane eps  <l>(A)  dl(%)  <theta>(deg)  dtheta(deg)  dPbPb(%)  bond part(%)  angle part(%)  angle share"]
for site in ("4c", "8d"):
    r0 = [r for r in ref.values() if r[1] == site]
    l0 = np.mean([(r[2] + r[3]) / 2 for r in r0]); t0 = np.mean([r[4] for r in r0]); d0 = np.mean([r[5] for r in r0])
    lines.append(f"{site}   unstrained       {l0:.4f}    --     {t0:7.2f}        --       --")
    for pl, e, fol in STATES:
        rs = [r for r in links(fol) if r[1] == site]
        bp, ap, dd = [], [], []
        for r in rs:
            q = ref[r[0]]
            # exact d and partial changes: vary bonds at fixed angle, then angle at fixed bonds
            def D(a, b, t): return np.sqrt(a * a + b * b - 2 * a * b * np.cos(np.radians(t)))
            dtot = r[5] - q[5]
            db = D(r[2], r[3], q[4]) - D(q[2], q[3], q[4])
            da = D(r[2], r[3], r[4]) - D(r[2], r[3], q[4])
            bp.append(db / q[5]); ap.append(da / q[5]); dd.append(dtot / q[5])
        l = np.mean([(r[2] + r[3]) / 2 for r in rs]); t = np.mean([r[4] for r in rs])
        b, a, d = 100 * np.mean(bp), 100 * np.mean(ap), 100 * np.mean(dd)
        share = abs(a) / (abs(a) + abs(b))
        lines.append(f"{site}   {pl} {e:+d}%   {l:.4f}  {100*(l/l0-1):+.2f}   {t:7.2f}      {t-t0:+.2f}     {d:+.2f}     {b:+.2f}        {a:+.2f}        {share:.2f}")
txt = "\n".join(lines)
(ROOT / "vasp/06_strain/tilt_vs_bond.txt").write_text(txt + "\n")
print(txt)
