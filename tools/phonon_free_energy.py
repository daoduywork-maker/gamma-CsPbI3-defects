#!/usr/bin/env python3
"""
Harmonic vibrational free energy of gamma and delta CsPbI3 at -1, 0, +1% strain (step 10).

Reads vasp/10_phonons/<phase>/eps<e>/phonopy_disp.yaml and disp-NNN/forces.txt (forces of the
last ionic step, packed on the cluster from vasprun.xml), builds the force constants with
phonopy, and integrates F_vib(T) on a q mesh. Both unit cells hold four formula units.
dF(T, eps) = dU(eps) + F_vib(delta) ... written as gamma minus delta, meV per formula unit;
dU is the coherent gamma-delta energy of vasp/06_strain/gamma_delta.txt (delta strained on ac).
Output: vasp/10_phonons/free_energy.txt
"""
import os, glob
import numpy as np
import phonopy

V = "vasp/10_phonons"
MESH = {"gamma": [12, 12, 8], "delta": [20, 10, 6]}
Z = 4                                   # formula units per unit cell (20 atoms) for both phases
KJMOL_MEV = 1e3 / 96.485332             # kJ/mol -> meV
DU = {-1.0: 80.67, 0.0: 78.76, 1.0: 79.76}   # coherent gamma - delta (meV/f.u.)
T = np.arange(0, 801, 10)


def fvib(phase, e):
    d = os.path.join(V, phase, "eps%+.1f" % e)
    ph = phonopy.load(os.path.join(d, "phonopy_disp.yaml"), produce_fc=False, log_level=0)
    n = len(ph.supercells_with_displacements)
    F = [np.loadtxt(os.path.join(d, "disp-%03d" % (k + 1), "forces.txt")) for k in range(n)]
    F = np.array(F)
    drift = np.abs(F.sum(axis=1)).max()
    ph.forces = F
    ph.produce_force_constants()
    ph.symmetrize_force_constants()
    ph.run_mesh(MESH[phase])
    fr = ph.mesh.frequencies                            # THz
    ph.run_thermal_properties(temperatures=T)
    tp = {"free_energy": ph.thermal_properties.free_energy, "entropy": ph.thermal_properties.entropy}
    f = tp["free_energy"] * KJMOL_MEV / Z               # meV per formula unit
    s = tp["entropy"] * KJMOL_MEV / Z                   # meV/K per formula unit (J/K/mol -> /1000 kJ)
    return f, s / 1000.0, fr.min(), drift, n


rows = ["# gamma - delta free energy (meV per formula unit; positive = gamma above delta); harmonic, phonopy",
        "# dF = dU + F_vib(gamma) - F_vib(delta); dU coherent (delta on ac)."]
res = {}
for e in (-1.0, 0.0, 1.0):
    fg, sg, mg, dg, ng = fvib("gamma", e)
    fd, sd, md, dd, nd = fvib("delta", e)
    res[e] = fg - fd
    rows.append("# eps %+.1f%%: gamma %d disp, min freq %.3f THz, max force drift %.1e eV/A; "
                "delta %d disp, min freq %.3f THz, drift %.1e" % (e, ng, mg, dg, nd, md, dd))
    rows.append("#   S_vib(gamma) - S_vib(delta) at 300 K = %.3f meV/K per f.u." % (sg[30] - sd[30]))
rows.append("# T(K)   " + "   ".join("dFvib(%+.0f%%) dF(%+.0f%%)" % (e, e) for e in (-1.0, 0.0, 1.0)))
for i, t in enumerate(T):
    rows.append("%5.0f   " % t + "   ".join("%8.2f  %8.2f" % (res[e][i], DU[e] + res[e][i]) for e in (-1.0, 0.0, 1.0)))
open(os.path.join(V, "free_energy.txt"), "w").write("\n".join(rows) + "\n")
print("\n".join(rows[:9])); print("\n".join(r for r in rows[9:] if r.split()[0] in ("0", "300", "500", "600", "800")))
