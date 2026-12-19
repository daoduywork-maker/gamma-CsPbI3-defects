#!/usr/bin/env python3
"""Evaluate a MACE model on the test-C images (14_mltest/*/POSCAR) and on 15_mace/test.xyz.
Run from ~/cspbi3/vasp:  python 15_mace/mace_eval.py 15_mace/<name>.model
Writes 14_mltest/mace_energies.txt and 14_mltest/<image>/mace_forces.txt (same layout as the VASP-MLFF files),
and prints energy/force errors on test.xyz (held-out NEB paths)."""
import sys, glob, os, numpy as np
import torch
torch.set_default_dtype(torch.float64)
from ase.io import read
from mace.calculators import MACECalculator
calc = MACECalculator(model_paths=sys.argv[1], device="cpu", default_dtype="float64")
with open("14_mltest/mace_energies.txt", "w") as fe:
    for p in sorted(glob.glob("14_mltest/*/POSCAR")):
        d = os.path.dirname(p); name = os.path.basename(d)
        if name == "refit": continue
        a = read(p, format="vasp"); a.calc = calc
        e = a.get_potential_energy(); f = a.get_forces()
        fe.write("%s %.6f\n" % (name, e))
        np.savetxt(os.path.join(d, "mace_forces.txt"), np.hstack([a.positions, f]), fmt="%12.6f")
test = read("15_mace/test.xyz", index=":")
dE, dF = [], []
for a in test:
    ref_e, ref_f = a.info.get("REF_energy"), a.arrays["REF_forces"]
    a.calc = calc
    f = a.get_forces(); dF.append(f - ref_f)
    if ref_e is not None: dE.append((a.get_potential_energy() - ref_e) / len(a))
dF = np.concatenate(dF)
print("held-out test.xyz: %d structures, force RMSE %.4f eV/A" % (len(test), np.sqrt((dF ** 2).mean())))
if dE:
    dE = np.array(dE); print("energy per atom: mean %+.2f meV, std %.2f meV" % (1000 * dE.mean(), 1000 * dE.std()))
