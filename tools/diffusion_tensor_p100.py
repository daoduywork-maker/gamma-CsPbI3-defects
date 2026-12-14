#!/usr/bin/env python3
"""
Vacancy diffusivity tensor of V_I+ under (100) strain (b, c fixed at 1 + eps, a relaxed).

Same master equation as tools/diffusion_tensor.py. Hop vectors scaled by the strained cell:
x by 1 + da (fitted a), y and z by 1 + eps. Barriers of S1, S2, S4, S5 from the (100) CI-NEBs,
measured from the lower end (min(E_i, E_j) + Ea in diffusion_tensor.tensor); S3, S6 and L3 kept
at the unstrained values. Site energies E(8d) - E(4c) from the (100) supercells.
Output: vasp/06_strain/p100/neb/diffusion_tensor_p100.txt
"""
import os, sys
import numpy as np
from ase.io import read
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffusion_tensor as dt

DA = {-2.0: 3.315, -1.0: 1.710, 0.0: 0.0, 1.0: -1.669, 2.0: -3.085}                  # fitted change of a (%), build_vasp.P100_DA
DSITE = {-2.0: +0.0196, -1.0: +0.0108, 0.0: 0.00086, 1.0: -0.01776, 2.0: -0.0474}         # E(8d) - E(4c) (eV)
# (100) -1%: E_TS - E(8d) = S2 0.322, S1 0.363, S4 0.303, S5 0.340; 4c is 10.8 meV lower,
# so 4c-8d hops (S2, S4, S5) measured from the 4c end add 0.0108
BAR = {-2.0: dict(dt.BARRIER, S2=0.3405, S1=0.3771, S4=0.3012, S5=0.3566),   # 4c lower (19.6 meV): 4c-8d hops from 4c, S1 from 8d (14 Dec)
       -1.0: dict(dt.BARRIER, S2=0.3326, S1=0.3631, S4=0.3135, S5=0.3509),
        0.0: dict(dt.BARRIER),
        # (100) +1%: 8d is the lower end (17.8 meV below 4c), barriers from 8d (E_8d -485.90211)
        1.0: dict(dt.BARRIER, S2=0.3331, S1=0.3244, S4=0.3517, S5=0.3454),
        2.0: dict(dt.BARRIER, S2=0.3375, S1=0.2903, S4=0.3627, S5=0.3442)}   # 8d lower (47.4 meV), from 8d (14 Dec)
T = 300.0
unit = read("vasp/01_unitcell/relax/CONTCAR", format="vasp")
stypes, hops0 = dt.hop_list(unit)
rows = ["# V_I+ vacancy diffusivity at %.0f K (cm^2/s), nu = 1e12 Hz; (100) strain" % T,
        "# eps(%)   D_aa        D_bb        D_cc       D_cc/D_aa  D_bb/D_aa  max|chk-D|/D"]
for e in (-2.0, -1.0, 0.0, 1.0, 2.0):
    s = np.array([1 + DA[e] / 100, 1 + e / 100, 1 + e / 100])
    hops = [(i, j, r * s, lab) for i, j, r, lab in hops0]
    dt.E_SITE = {"4c": 0.0, "8d": DSITE[e]}
    D, chk, pi = dt.tensor(stypes, hops, T, BAR[e])
    d = np.diag(D) * 1e-16
    err = np.max(np.abs(chk - np.diag(D)) / np.diag(D))
    rows.append("%+5.1f   %.3e  %.3e  %.3e   %.2f       %.2f       %.1e" % (e, d[0], d[1], d[2], d[2] / d[0], d[1] / d[0], err))
out = "vasp/06_strain/p100/neb/diffusion_tensor_p100.txt"
open(out, "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
