"""eFNV-corrected formation energy and site preference of V_I+ under (010) strain.

Same method as tools/efnv_correction.py (correction() logic, dielectric tensor, mu_I I-rich), applied to both
vacancy sites in vasp/08_fnv/p010_eps<e>/{perfect, vac_apical, vac_equatorial} (from fnv_p010.tgz).
VBM = highest occupied eigenvalue of the perfect supercell (EIGENVAL). Perfect cells marked NOT_converged
give provisional E_f. Output: vasp/08_fnv/efnv_p010.txt
"""
import os, sys, numpy as np
from ase.io import read
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import efnv_correction as ec
V = ec.V

def vbm(path):
    L = open(path).read().split("\n")
    ne, nk, nb = (int(x) for x in L[5].split()[:3])
    if len(L) < 7 + nk * (nb + 2):
        return None                              # run not finished: EIGENVAL is written at the end
    occ_band = ne // 2
    best = -1e9
    for k in range(nk):
        kl = 7 + k * (nb + 2)                     # k-point line; band b on line kl + b
        best = max(best, float(L[kl + occ_band].split()[1]))
    return best

def corr(d, site):
    """ec.correction with the vacancy folder chosen (no links: the connected folder cannot delete files)."""
    real_join = os.path.join
    def join(*a):
        if len(a) >= 2 and a[-2] == "vac" and a[0] == d:
            a = a[:-2] + (site, a[-1])
        return real_join(*a)
    os.path.join = join
    try:
        return ec.correction(os.path.relpath(d, real_join(V, "08_fnv")))
    finally:
        os.path.join = real_join

def energy(p):
    return float(open(os.path.join(p, "energy.txt")).read().split()[2])

rows = ["# (010) strain, V_I+, q = +1, I-rich, E_F at the VBM; eFNV as efnv_correction.py",
        "# eps(%)  site  E_corr(eV)  E_f(eV)  perfect   E(8d)-E(4c) raw / corrected (meV)"]
for e in (-2.0, -1.0, 1.0, 2.0):
    d = os.path.join(V, "08_fnv", "p010_eps%+.1f" % e)
    Ep = energy(os.path.join(d, "perfect")); st = open(os.path.join(d, "perfect", "STATUS")).read().strip()
    vb = vbm(os.path.join(d, "perfect", "EIGENVAL"))
    res = {}
    for site, name in (("4c", "vac_apical"), ("8d", "vac_equatorial")):
        Ec = corr(d, name)[2]
        Ev = energy(os.path.join(d, name))
        res[site] = (Ev, Ec, (Ev - Ep + ec.MU_I0 + vb + Ec) if vb is not None else float('nan'))
    raw = 1000 * (res["8d"][0] - res["4c"][0]); cor = raw + 1000 * (res["8d"][1] - res["4c"][1])
    for site in ("4c", "8d"):
        rows.append("%+5.1f    %s   %.4f     %.3f    %-13s %+6.1f / %+6.1f" % (e, site, res[site][1], res[site][2],
                    "ok" if st == "converged" else "provisional", raw, cor))
txt = "\n".join(rows); print(txt); open(os.path.join(V, "08_fnv", "efnv_p010.txt"), "w").write(txt + "\n")
