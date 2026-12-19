#!/usr/bin/env python3
"""Collect the existing DFT data of the CsPbI3 project into extxyz files for MACE fine-tuning (19-20 Dec).

Run from ~/cspbi3/vasp:  python 15_mace/mace_data.py
Sources
  mlab : 13_mlff/c3_vac_100_p2/ML_ABN, 1187 structures of MLFF rounds 1 + 2a (20-80 atoms, neutral bulk and
         79-atom V_I+, LREAL .FALSE.)          -> forces only (energy weight 0, see below)
  neb  : every NEB step of every image (04_bulk_neb, 06_strain/{neb,p100/neb,p010/neb}), 159 atoms, V_I+,
         LREAL Auto                            -> energies and forces
  relax: supercell relaxations of V_I+ (03_vacancies/q+1, 06_strain/{super,p100/super,p010/super}/eps*/q+1)
                                               -> energies and forces
Energies are trained only on (REF_energy removed elsewhere) the 159-atom V_I+ cells with LREAL Auto (one charge state, one cell size, one
setting): the charged-cell background, the cell size and the LREAL projector error shift total energies in ways a
local model cannot learn. Other configurations keep their forces (config_energy_weight = 0).
Held out completely (test.xyz): the NEB paths of the worst VASP-MLFF cases in test C.
Subsampling: every 2nd ionic step plus the last one (consecutive steps are nearly identical).
"""
import glob, os, sys, re
import numpy as np
from ase import Atoms
from ase.io import read, write

ROOT = os.getcwd()
HOLD = ["04_bulk_neb/q+1/S5", "04_bulk_neb/q+1/L3", "06_strain/p100/neb/eps+2.0/q+1/S4",
        "06_strain/p100/neb/eps-2.0/q+1/S2", "06_strain/neb/eps-2.0/q+1/S5"]

def parse_mlab(path):
    """ML_AB / ML_ABN of VASP 6.4. A configuration starts at a line 'Configuration num.  N'; each data section is
    a title line, a line of dashes, then data up to the next line of '=' or '*'."""
    L = open(path).read().split("\n")
    sep = lambda l: bool(l.strip()) and set(l.strip()) <= set("=*")
    dash = lambda l: bool(l.strip()) and set(l.strip()) <= set("-")
    confs, conf, j = [], None, 0
    while j < len(L):
        line = L[j]
        if "Configuration num" in line:
            if conf: confs.append(conf)
            conf = {}; j += 1; continue
        if conf is not None and j + 1 < len(L) and line.strip() and not sep(line) and not dash(line) and dash(L[j + 1]):
            t = line.strip().lower(); k = j + 2; body = []
            while k < len(L) and not sep(L[k]) and "Configuration num" not in L[k]:
                body.append(L[k]); k += 1
            rows = [l.split() for l in body if l.strip() and not dash(l)]
            if t.startswith("atom types and atom numbers"):
                conf["types"] = [(r[0], int(r[1])) for r in rows if len(r) == 2]
            elif t.startswith("primitive lattice vectors"):
                conf["cell"] = np.array([[float(x) for x in r] for r in rows if len(r) == 3])
            elif t.startswith("atomic positions"):
                conf["pos"] = np.array([[float(x) for x in r] for r in rows if len(r) == 3])
            elif t.startswith("total energy"):
                conf["energy"] = float(rows[0][0])
            elif t.startswith("forces"):
                conf["forces"] = np.array([[float(x) for x in r] for r in rows if len(r) == 3])
            j = k; continue
        j += 1
    if conf: confs.append(conf)
    res = []
    for c in confs:
        if not all(k in c for k in ("types", "cell", "pos", "energy", "forces")):
            continue
        sym = [s for s, m in c["types"] for _ in range(m)]
        if not (len(sym) == len(c["pos"]) == len(c["forces"])):
            continue
        a = Atoms(sym, positions=c["pos"], cell=c["cell"], pbc=True)
        a.arrays["REF_forces"] = c["forces"]; a.info["REF_energy"] = c["energy"]
        res.append(a)
    return res

def tag(a, src, ew):
    a.info["config_type"] = src
    a.info["config_energy_weight"] = float(ew)
    return a

def from_outcar(path, src, ew, every=2):
    try:
        frames = read(path, index=":", format="vasp-out")
    except Exception as e:
        print("  skip", path, e); return []
    keep = sorted(set(range(0, len(frames), every)) | {len(frames) - 1})
    out = []
    for k in keep:
        f = frames[k]
        a = Atoms(f.get_chemical_symbols(), positions=f.positions, cell=f.cell, pbc=True)
        res = f.calc.results
        a.info["REF_energy"] = float(res.get("free_energy", res.get("energy")))
        a.arrays["REF_forces"] = np.array(res["forces"])
        out.append(tag(a, src, ew))
    return out

train, test = [], []
mlab = parse_mlab("13_mlff/c3_vac_100_p2/ML_ABN")
print("ML_ABN structures:", len(mlab), "(expected 1187)")
if len(mlab) < 1000:
    sys.exit("ML_ABN parse failed: check the section titles")
train += [tag(a, "mlab_%d" % len(a), 0.0) for a in mlab]
nebs = sorted(glob.glob("04_bulk_neb/q+1/*/0[1-9]/OUTCAR") + glob.glob("06_strain/*neb/eps*/q+1/*/0[1-9]/OUTCAR")
              + glob.glob("06_strain/p1*/neb/eps*/q+1/*/0[1-9]/OUTCAR") + glob.glob("06_strain/p0*/neb/eps*/q+1/*/0[1-9]/OUTCAR"))
nebs = sorted(set(nebs))
for p in nebs:
    path = os.path.dirname(os.path.dirname(p))
    fr = from_outcar(p, "neb", 1.0)
    (test if path in HOLD else train).extend(fr)
relax = sorted(set(glob.glob("03_vacancies/q+1/vac_I_*/OUTCAR") + glob.glob("06_strain/super/eps*/q+1/vac_I_*/OUTCAR")
                   + glob.glob("06_strain/p1*/super/eps*/q+1/vac_I_*/OUTCAR") + glob.glob("06_strain/p0*/super/eps*/q+1/vac_I_*/OUTCAR")))
for p in relax:
    train.extend(from_outcar(p, "relax", 1.0, every=3))
for a in train + test:
    if a.info["config_type"] in ("neb", "relax") and len(a) != 159:
        a.info["config_energy_weight"] = 0.0
    if a.info["config_energy_weight"] == 0.0:
        del a.info["REF_energy"]          # no energy label: MACE then trains on the forces only
os.makedirs("15_mace", exist_ok=True)
write("15_mace/train.xyz", train, format="extxyz")
write("15_mace/test.xyz", test, format="extxyz")
from collections import Counter
print("NEB OUTCARs:", len(nebs), " relaxation OUTCARs:", len(relax))
print("train:", len(train), Counter(a.info["config_type"] for a in train))
print("test :", len(test), " held-out paths:", HOLD)
print("atoms in train:", sum(len(a) for a in train), " force labels:", 3 * sum(len(a) for a in train))
