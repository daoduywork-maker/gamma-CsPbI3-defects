#!/usr/bin/env python3
"""
VASP counterpart of the Quantum ESPRESSO workflow (steps 1, 2, 3 and 5).

Same physics as the QE runs: PBEsol (GGA = PS), no spin-orbit coupling, no
dispersion, same structures, same vacancy sites, same force limit
(0.01 eV/A = 4e-4 Ry/Bohr). Only the code and the basis change:
PAW potentials Cs_sv, Pb_d, I and a 500 eV cutoff (as in Arber 2025).

Subcommands (run from the project root; the cluster has no Python):

  unitcell   step 1: cutoff and k-mesh tests, then the variable-cell relaxation
             python3 vasp/build_vasp.py unitcell
  supercell  steps 2 and 3: perfect 2x2x2 supercell and the four vacancy cells,
             built from the relaxed VASP unit cell
             python3 vasp/build_vasp.py supercell --unit vasp/01_unitcell/relax/CONTCAR
  refs       step 5: Cs, Pb, solid I2, CsI, PbI2 and the I2 molecule
             python3 vasp/build_vasp.py refs
  delta      step 5/6: delta-CsPbI3 (Pnma, edge-sharing) variable-cell relaxation
             python3 vasp/build_vasp.py delta
  bandedges  step 8: band edges in the 20-atom unit cell (PBEsol, PBEsol+SOC, HSE06+SOC)
             and the SOC check of delta; python3 vasp/build_vasp.py bandedges
  slab       step 7: CsI-terminated (001) slabs, 7, 9 and 11 layers, 1x1 in-plane
             python3 vasp/build_vasp.py slab [--layers 13 15 17]
  strain     step 6: gamma unit cells under biaxial (001) strain, E(c) scans
             python3 vasp/build_vasp.py strain
  strain_super step 6c: strained 160-atom supercells, perfect and V_I+ on 4c and 8d
             python3 vasp/build_vasp.py strain_super
  delta_clamp  step 11: delta forced onto a gamma film clamped at +1%, three orientations
             python3 vasp/build_vasp.py delta_clamp
  mlff         step 13: bulk MLFF training inputs (round 1 pristine, round 2 V_I+)
             python3 vasp/build_vasp.py mlff
  strain010    step 6: gamma (010) E(b) scans at +-1, +-2 % (third strain plane)
             python3 vasp/build_vasp.py strain010
  strain2      step 6: +-2 % scans of gamma (001), gamma (100) and delta (ab, ac, bc)
             python3 vasp/build_vasp.py strain2
  strain_delta step 6: delta cells, same strains on each of its three planes, E(x) scans
             python3 vasp/build_vasp.py strain_delta
  slabvac    step 7 test: 2x2 copy of a relaxed slab with +1 vacancies at its centre
             python3 vasp/build_vasp.py slabvac --slab vasp/07_slab/L11/CONTCAR

The NEB inputs (step 4) come from tools/build_neb.py with --code vasp.
POTCAR files are made on the cluster with vasp/make_potcar.sh.

Needs: python3 with numpy, ase and spglib.
"""

import argparse
import math
import os
import sys

import numpy as np
from ase.io import read, write

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "qe", "05_reference_phases"))

# ---- settings ----------------------------------------------------------------
ENCUT = 500                      # eV, as in Arber 2025 (VASP, PBEsol)
ENCUT_TEST = (350, 400, 450, 500, 550, 600, 650)
KMESH_TEST = ((2, 2, 1), (3, 3, 2), (4, 4, 3), (5, 5, 4), (6, 6, 4))
K_UNIT = (4, 4, 3)               # same as QE
K_SUPER = (2, 2, 2)              # same as QE
EDIFFG = -0.01                   # eV/A, same force limit as QE (4e-4 Ry/Bohr)
ZVAL = {"Cs": 9, "Pb": 14, "I": 7}   # Cs_sv, Pb_d, I (checked again by make_potcar.sh)
ORDER = ("Cs", "Pb", "I")
PB_I_CUTOFF = 3.6
# ------------------------------------------------------------------------------


def sort_atoms(atoms):
    """Cs, Pb, I order (one block per species, as POSCAR needs); stable within a species."""
    idx = [i for s in ORDER for i, a in enumerate(atoms.get_chemical_symbols()) if a == s]
    return atoms[idx]


def nelect(atoms, charge=0):
    return sum(ZVAL[s] for s in atoms.get_chemical_symbols()) - charge


def write_poscar(path, atoms, comment):
    write(path, atoms, format="vasp", direct=True, sort=False)


def write_kpoints(path, k, comment="Gamma-centred mesh (same points as the QE unshifted mesh)"):
    with open(path, "w") as f:
        f.write("%s\n0\nGamma\n%d %d %d\n0 0 0\n" % (comment, *k))


def incar(path, title, tags):
    """tags: list of (key, value, comment) or a bare comment string."""
    with open(path, "w") as f:
        f.write("SYSTEM = %s\n" % title)
        for t in tags:
            if isinstance(t, str):
                f.write("\n# %s\n" % t)
            else:
                k, v, c = t
                f.write("%-8s = %-14s%s\n" % (k, v, ("  ! " + c) if c else ""))


def base_tags(lreal):
    return [
        "Electronic structure (same physics as the QE runs)",
        ("GGA", "PS", "PBEsol"),
        ("PREC", "Accurate", ""),
        ("ENCUT", ENCUT, "eV; PAW Cs_sv, Pb_d, I"),
        ("LASPH", ".TRUE.", "non-spherical terms inside the PAW spheres"),
        ("LREAL", lreal, "Auto for the 159/160-atom cells, .FALSE. for small cells"),
        ("ALGO", "Normal", ""),
        ("NELM", 200, ""),
        ("EDIFF", "1E-6", "eV"),
        ("ISMEAR", 0, "Gaussian"),
        ("SIGMA", 0.01, "eV; insulator (QE: fixed occupations)"),
        "Output",
        ("LWAVE", ".FALSE.", ""),
        ("LCHARG", ".FALSE.", ""),
    ]


def para_tags(ncore=10, kpar=1):
    return ["Parallelisation (40 cores per std40 node)",
            ("NCORE", ncore, ""),
            ("KPAR", kpar, "k-point groups, more of them is faster but uses more memory")]


# ---------------------------------------------------------------- step 1 -----
def cmd_unitcell(a):
    start = read(a.start, format="espresso-in" if a.start.endswith(".in") else None)
    start = sort_atoms(start)
    out = os.path.join(HERE, "01_unitcell")

    # cutoff test: static runs at 4x4x3 (energy and pressure)
    for e in ENCUT_TEST:
        d = os.path.join(out, "conv", "encut_%d" % e)
        os.makedirs(d, exist_ok=True)
        write_poscar(os.path.join(d, "POSCAR"), start, "gamma-CsPbI3 start structure")
        write_kpoints(os.path.join(d, "KPOINTS"), K_UNIT)
        tags = [t if not (isinstance(t, tuple) and t[0] == "ENCUT") else ("ENCUT", e, "cutoff test")
                for t in base_tags(".FALSE.")]
        incar(os.path.join(d, "INCAR"), "cutoff test %d eV" % e,
              tags + ["Static run", ("NSW", 0, ""), ("ISIF", 2, "prints the stress")] + para_tags(10, 4))
    # k-mesh test: static runs at 500 eV
    for k in KMESH_TEST:
        d = os.path.join(out, "conv", "k%d%d%d" % k)
        os.makedirs(d, exist_ok=True)
        write_poscar(os.path.join(d, "POSCAR"), start, "gamma-CsPbI3 start structure")
        write_kpoints(os.path.join(d, "KPOINTS"), k)
        incar(os.path.join(d, "INCAR"), "k-mesh test %dx%dx%d" % k,
              base_tags(".FALSE.") + ["Static run", ("NSW", 0, ""), ("ISIF", 2, "")] + para_tags(10, 2))

    # variable-cell relaxation (run twice by run_vasp.pbs: STAGES=2 restarts from CONTCAR)
    d = os.path.join(out, "relax")
    os.makedirs(d, exist_ok=True)
    write_poscar(os.path.join(d, "POSCAR"), start, "gamma-CsPbI3 start structure")
    write_kpoints(os.path.join(d, "KPOINTS"), K_UNIT)
    incar(os.path.join(d, "INCAR"), "gamma-CsPbI3 unit cell, variable-cell relaxation",
          base_tags(".FALSE.") + [
              "Relaxation: cell shape, volume and atoms",
              ("IBRION", 2, "conjugate gradient"),
              ("ISIF", 3, ""),
              ("NSW", 200, ""),
              ("EDIFFG", EDIFFG, "eV/A, same force limit as QE"),
              ("PSTRESS", 0, "kbar")] + para_tags(10, 4))
    print("Written: vasp/01_unitcell/conv/ (%d cutoff + %d k-mesh tests) and vasp/01_unitcell/relax/"
          % (len(ENCUT_TEST), len(KMESH_TEST)))
    print("Start structure: %s (%d atoms), cell %.4f %.4f %.4f A" % (a.start, len(start), *start.cell.lengths()))


# ----------------------------------------------------------- steps 2 and 3 ---
def iodine_tags(unit):
    """1 = apical (4c), 2 = equatorial (8d), as in qe/03_vacancies/build_defects.py."""
    sym = np.array(unit.get_chemical_symbols())
    tags = np.zeros(len(unit), dtype=int)
    pb = np.where(sym == "Pb")[0]
    chat = unit.cell.array[2] / np.linalg.norm(unit.cell.array[2])
    for i in np.where(sym == "I")[0]:
        vec = unit.get_distances(i, pb, mic=True, vector=True)
        d = np.linalg.norm(vec, axis=1)
        if np.sort(d)[1] > PB_I_CUTOFF:
            sys.exit("iodine %d has fewer than two Pb within %.1f A" % (i, PB_I_CUTOFF))
        bond = vec[np.argmin(d)] / d.min()
        tags[i] = 1 if abs(bond @ chat) > 0.7 else 2
    return tags


def defect_incar(path, title, natoms_note, charge, spin):
    tags = base_tags("Auto") + [
        "Relaxation: atoms only, cell fixed (as in QE)",
        ("IBRION", 2, ""),
        ("ISIF", 2, ""),
        ("NSW", 300, ""),
        ("EDIFFG", EDIFFG, "eV/A, same force limit as QE")]
    if charge is not None:
        tags += ["Charge state: %s" % natoms_note, ("NELECT", charge, "default minus the charge")]
    if spin:
        tags += ["Odd electron count: spin-polarised (QE: nspin = 2)",
                 ("ISPIN", 2, ""), ("MAGMOM", "%d*0.1" % spin, "small start moment on every atom")]
    tags += para_tags(10, 1)
    incar(path, title, tags)


def cmd_supercell(a):
    unit = sort_atoms(read(a.unit))
    tags = iodine_tags(unit)
    if ((tags == 1).sum(), (tags == 2).sum()) != (4, 8):
        sys.exit("expected 4 apical and 8 equatorial iodine in the unit cell")
    unit.set_tags(tags)
    sc = sort_atoms(unit.repeat((2, 2, 2)))
    out = HERE
    rep = ["Unit cell: %s" % a.unit,
           "Supercell: 2x2x2, %d atoms, cell %.4f %.4f %.4f A, k-mesh %d %d %d (Gamma)"
           % (len(sc), *sc.cell.lengths(), *K_SUPER),
           "Electrons (Cs_sv 9, Pb_d 14, I 7): perfect %d" % nelect(sc), ""]

    d = os.path.join(out, "02_pristine")
    os.makedirs(d, exist_ok=True)
    write_poscar(os.path.join(d, "POSCAR"), sc, "perfect 2x2x2 supercell")
    write_kpoints(os.path.join(d, "KPOINTS"), K_SUPER)
    defect_incar(os.path.join(d, "INCAR"), "perfect 2x2x2 supercell (energy and VBM reference)", "", None, 0)

    centre = sc.cell.array.sum(axis=0) / 2
    stags = sc.get_tags()
    for t, name in ((1, "vac_I_apical"), (2, "vac_I_equatorial")):
        cand = np.where(stags == t)[0]
        i = cand[np.argmin(np.linalg.norm(sc.positions[cand] - centre, axis=1))]
        vac = sc.copy()
        del vac[i]
        rep.append("%s: removed atom %d (POSCAR order) at (%.3f, %.3f, %.3f) A"
                   % (name, i + 1, *sc.positions[i]))
        for folder, q, spin in (("q+1", 1, False), ("q0", 0, True)):
            d = os.path.join(out, "03_vacancies", folder, name)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), vac, "%s %s" % (name, folder))
            write_kpoints(os.path.join(d, "KPOINTS"), K_SUPER)
            ne = nelect(vac, q)
            defect_incar(os.path.join(d, "INCAR"), "%s, %s" % (name, "charge +1" if q else "neutral"),
                         "+1, %d electrons" % ne if q else "neutral", ne if q else None,
                         len(vac) if spin else 0)
        rep.append("  electrons: q+1 %d (NELECT set), q0 %d (default)" % (nelect(vac, 1), nelect(vac)))
    rep += ["", "Same choice as the QE cells: the 4c or 8d iodine closest to the cell centre."]
    with open(os.path.join(out, "03_vacancies", "sites_report.txt"), "w") as f:
        f.write("\n".join(rep) + "\n")
    print("\n".join(rep))


# ---------------------------------------------------------------- step 5 -----
def cmd_refs(a):
    import build_refs as br
    out = os.path.join(HERE, "05_reference_phases")
    rows = []
    for name, (atoms, metal, sg, source) in br.phases().items():
        atoms = sort_atoms(atoms)
        d = os.path.join(out, name)
        os.makedirs(d, exist_ok=True)
        k = br.kmesh(atoms, br.K_LEN_METAL if metal else br.K_LEN_INSULATOR)
        write_poscar(os.path.join(d, "POSCAR"), atoms, name + " start structure")
        write_kpoints(os.path.join(d, "KPOINTS"), k)
        tags = base_tags(".FALSE.")
        if metal:
            tags = [t if not (isinstance(t, tuple) and t[0] in ("ISMEAR", "SIGMA")) else
                    (("ISMEAR", 1, "Methfessel-Paxton, metal") if t[0] == "ISMEAR" else ("SIGMA", 0.1, "eV (QE: MV 0.01 Ry)"))
                    for t in tags]
        incar(os.path.join(d, "INCAR"), name + ", variable-cell relaxation",
              tags + ["Relaxation", ("IBRION", 2, ""), ("ISIF", 3, ""), ("NSW", 200, ""),
                      ("EDIFFG", EDIFFG, "")] + para_tags(4, 1))
        rows.append("%-12s %3d atoms  k %s  %s" % (name, len(atoms), "x".join(map(str, k)), source))
    # isolated I2 molecule
    from ase import Atoms
    mol = Atoms("I2", positions=[(0, 0, 0), (0, 0, 2.67)], cell=[br.BOX] * 3, pbc=True)
    mol.center()
    d = os.path.join(out, "I2_molecule")
    os.makedirs(d, exist_ok=True)
    write_poscar(os.path.join(d, "POSCAR"), mol, "I2 molecule in a box")
    write_kpoints(os.path.join(d, "KPOINTS"), (1, 1, 1), "Gamma point only")
    incar(os.path.join(d, "INCAR"), "I2 molecule, atoms relaxed in a fixed box",
          base_tags(".FALSE.") + ["Relaxation", ("IBRION", 2, ""), ("ISIF", 2, ""), ("NSW", 100, ""),
                                  ("EDIFFG", EDIFFG, "")] + para_tags(4, 1))
    rows.append("%-12s %3d atoms  Gamma  I-I 2.67 A, %.0f A box" % ("I2_molecule", 2, br.BOX))
    print("\n".join(rows))



# ---- step 5/6: delta-CsPbI3, the competing non-perovskite phase -------------
DELTA_CIF = os.path.join(HERE, "05_reference_phases", "cifs", "delta_CsPbI3_mp.cif")


def cmd_delta(a):
    """Variable-cell relaxation of delta-CsPbI3 with the gamma unit-cell settings.
    k-mesh n_i = ceil(36 A / |a_i|), the same density as the gamma 4x4x3 mesh."""
    atoms = sort_atoms(read(a.cif))
    k = tuple(int(math.ceil(36.0 / L)) for L in atoms.cell.lengths())
    d = os.path.join(HERE, "05_reference_phases", "delta_CsPbI3")
    os.makedirs(d, exist_ok=True)
    write_poscar(os.path.join(d, "POSCAR"), atoms, "delta-CsPbI3 start (Materials Project, PBE)")
    write_kpoints(os.path.join(d, "KPOINTS"), k)
    incar(os.path.join(d, "INCAR"), "delta-CsPbI3, variable-cell relaxation",
          base_tags(".FALSE.") + ["Relaxation: cell shape, volume and atoms",
                                  ("IBRION", 2, "conjugate gradient"), ("ISIF", 3, ""),
                                  ("NSW", 200, ""), ("EDIFFG", EDIFFG, "eV/A, as for gamma"),
                                  ("PSTRESS", 0, "kbar")] + para_tags(10, 4))
    import spglib
    sg = spglib.get_spacegroup((atoms.cell, atoms.get_scaled_positions(), atoms.numbers), symprec=1e-3)
    print("%s: %s, %d atoms, cell %.3f %.3f %.3f A, k %s" % (d, sg, len(atoms), *atoms.cell.lengths(),
                                                            "x".join(map(str, k))))



# ---- step 8: band edges in the unit cell, SOC check of the gamma-delta energy -----
def soc_tags(n):
    return ["Spin-orbit coupling",
            ("LSORBIT", ".TRUE.", ""), ("MAGMOM", "%d*0" % (3 * n), "non-magnetic start"),
            ("GGA_COMPAT", ".FALSE.", "recommended with SOC"), ("LMAXMIX", 4, "d electrons (Pb_d)")]


def sp_tags():
    return ["Single point", ("NSW", 0, ""), ("IBRION", -1, "")]


def cmd_bandedges(a):
    """Unit-cell runs on the relaxed gamma cell (same structure, same 4x4x3 mesh):
    pbesol      reference eigenvalues and energy (no SOC)
    pbesol_soc  SOC gap and the SOC energy of gamma
    hse_soc     HSE06+SOC gap; VBM and CBM shifts relative to pbesol
    The three bulk runs share the structure and VASP's zero of the electrostatic
    potential, so the band-edge shifts are eigenvalue differences (checked with the
    'average (electrostatic) potential at core' lines of OUTCAR).
    Also delta_CsPbI3/soc: SOC single point on the relaxed delta cell (POSCAR copied
    from ../CONTCAR at run time by run_multi.pbs, file FROM)."""
    unit = sort_atoms(read(a.unit, format="vasp"))
    n = len(unit)
    base = os.path.join(HERE, "01_unitcell", "band_edges")
    runs = {
        "pbesol": ("gamma unit cell, PBEsol single point", base_tags(".FALSE.") + sp_tags() + para_tags(10, 4)),
        "pbesol_soc": ("gamma unit cell, PBEsol+SOC single point",
                       base_tags(".FALSE.") + sp_tags() + soc_tags(n) + para_tags(10, 4)),
    }
    hse = [t for t in base_tags(".FALSE.") if not (isinstance(t, tuple) and t[0] in ("GGA", "ALGO"))]
    hse += ["HSE06", ("GGA", "PE", "PBE base for HSE06"), ("LHFCALC", ".TRUE.", ""),
            ("HFSCREEN", 0.2, "1/A, HSE06"), ("AEXX", 0.25, "exact-exchange fraction"),
            ("PRECFOCK", "Fast", ""), ("ALGO", "All", ""),
            ("NKREDX", 2, "exchange on a 2x2x3 q-mesh: 4x less Fock memory"),
            ("NKREDY", 2, ""), ("NKREDZ", 1, "")]
    # KPAR = 1: one copy of the wavefunctions spread over all cores (KPAR = 4 on one node
    # swapped 26 GB in job 218006); run alone on 4 nodes with run_vasp.pbs
    runs["hse_soc"] = ("gamma unit cell, HSE06+SOC single point",
                       hse + sp_tags() + soc_tags(n) + para_tags(1, 1))
    for name, (title, tags) in runs.items():
        d = os.path.join(base, name)
        os.makedirs(d, exist_ok=True)
        write_poscar(os.path.join(d, "POSCAR"), unit, "relaxed gamma unit cell")
        write_kpoints(os.path.join(d, "KPOINTS"), (4, 4, 3))
        incar(os.path.join(d, "INCAR"), title, tags)
        print(d)
    dd = os.path.join(HERE, "05_reference_phases", "delta_CsPbI3")
    d = os.path.join(dd, "soc")
    os.makedirs(d, exist_ok=True)
    delta = sort_atoms(read(os.path.join(dd, "POSCAR"), format="vasp"))
    write_poscar(os.path.join(d, "POSCAR"), delta, "placeholder, replaced by ../CONTCAR at run time")
    with open(os.path.join(dd, "KPOINTS")) as f:
        k = tuple(int(x) for x in f.read().split("\n")[3].split())
    write_kpoints(os.path.join(d, "KPOINTS"), k)
    with open(os.path.join(d, "FROM"), "w") as f:
        f.write("../CONTCAR\n")
    incar(os.path.join(d, "INCAR"), "delta-CsPbI3, PBEsol+SOC single point on the relaxed cell",
          base_tags(".FALSE.") + sp_tags() + soc_tags(len(delta)) + para_tags(10, 4))
    print(d, "k %s" % "x".join(map(str, k)))


# ---- step 7: CsI-terminated (001) slabs for the thickness test ----------------
SLAB_LAYERS = (7, 9, 11)
SLAB_VACUUM = 15.0               # A of vacuum between periodic copies
K_SLAB = (4, 4, 1)               # same in-plane density as the unit cell (4x4x3)


def build_slab(unit, nlayers, vacuum=SLAB_VACUUM):
    """Symmetric CsI-terminated (001) slab, 1x1 in-plane, nlayers odd.

    In the unit cell (c the long axis) the layers sit at z = 0 (PbI2), 1/4 (CsI),
    1/2 (PbI2), 3/4 (CsI). Layer k of the stacked cell is at z = k/4 (in units of c);
    CsI layers have odd k. The slab keeps layers 1 ... nlayers, so both faces are CsI.
    Both faces are equivalent by symmetry (checked with spglib: 7 and 11 layers have a
    PbI2 middle layer on Pb inversion centres, P2_1/c; 9 layers a CsI middle layer on the
    mirror plane), so there is no net dipole along the normal.
    """
    assert nlayers % 2 == 1
    reps = (nlayers + 1) // 4 + 1
    big = unit.repeat((1, 1, reps))
    c = unit.cell[2, 2]
    z = big.positions[:, 2] / c
    k = np.rint(z * 4).astype(int) % (4 * reps)
    keep = [i for i in range(len(big)) if 1 <= k[i] <= nlayers]
    slab = big[keep]
    slab.positions[:, 2] -= slab.positions[:, 2].min()
    thick = slab.positions[:, 2].max()
    cell = slab.cell.copy()
    cell[2] = [0, 0, thick + vacuum]
    slab.set_cell(cell)
    slab.positions[:, 2] += vacuum / 2
    return sort_atoms(slab), thick


def cmd_slab(a):
    unit = read(a.unit, format="vasp")
    out = os.path.join(HERE, "07_slab")
    os.makedirs(out, exist_ok=True)
    rows = ["CsI-terminated (001) slabs, 1x1 in-plane, built from %s" % a.unit,
            "in-plane cell fixed at the relaxed bulk a, b (%.4f x %.4f A); vacuum %.1f A"
            % (unit.cell[0, 0], unit.cell[1, 1], SLAB_VACUUM), ""]
    for n in (a.layers or SLAB_LAYERS):
        slab, thick = build_slab(unit, n)
        d = os.path.join(out, "L%02d" % n)
        os.makedirs(d, exist_ok=True)
        sym = slab.get_chemical_symbols()
        ncs, npb, ni = (sym.count(s) for s in ORDER)
        fu = npb                      # CsPbI3 units; the rest is CsI
        extra = ncs - npb
        assert ni == 3 * npb + extra, "not CsPbI3 + CsI"
        write_poscar(os.path.join(d, "POSCAR"), slab, "slab")
        write_kpoints(os.path.join(d, "KPOINTS"), K_SLAB, "Gamma-centred, 4x4 in-plane, 1 along the normal")
        incar(os.path.join(d, "INCAR"), "gamma-CsPbI3 (001) slab, CsI-terminated, %d layers" % n,
              base_tags(".FALSE.") + [
                  "Relaxation: atoms only, in-plane cell fixed at the bulk value",
                  ("IBRION", 2, "conjugate gradient"),
                  ("ISIF", 2, "fixed cell"),
                  ("NSW", 200, ""),
                  ("EDIFFG", EDIFFG, "eV/A, same force limit as QE"),
                  "Symmetric slab: no dipole correction needed"] + para_tags(10, 2))
        rows.append("L%02d: %d layers (%d CsI + %d PbI2), %3d atoms = %d CsPbI3 + %d CsI, "
                    "thickness %.2f A, c = %.2f A, NELECT %d"
                    % (n, n, (n + 1) // 2, (n - 1) // 2, len(slab), fu, extra, thick,
                       slab.cell[2, 2], nelect(slab)))
    rows += ["", "Check after the runs: E(L09) - E(L07) and E(L11) - E(L09) should both equal",
             "2 CsPbI3 of bulk (2 x E_unit / 4); the middle layer should match bulk Pb-I bonds and tilts."]
    name = "slabs_report.txt" if not a.layers else "slabs_report_L%s.txt" % "_".join("%02d" % n for n in a.layers)
    with open(os.path.join(out, name), "w") as f:
        f.write("\n".join(rows) + "\n")
    print("\n".join(rows))


# ---- step 7 (first test): +1 vacancies at the centre of a 2x2 slab ---------------
K_SLAB_2X2 = (2, 2, 1)


def cmd_slabvac(a):
    """2x2 in-plane copy of a relaxed 1x1 slab, plus +1 iodine vacancies at its centre.

    The centre test of hypothesis H5: the 8d (equatorial) iodine of the PbI2 layer and the
    4c (apical) iodine of the CsI layer closest to the slab centre, each nearest the cell
    centre in the plane. Their energy difference (and later the barriers between them) is
    compared with the bulk; no chemical potential or charge correction enters a difference
    between two +1 cells of the same slab.
    """
    slab = sort_atoms(read(a.slab))
    n = int(round(len(slab) / 1))
    sc = sort_atoms(slab.repeat((2, 2, 1)))
    sym = np.array(sc.get_chemical_symbols())
    z = sc.positions[:, 2]

    def layer_z(el):
        zz = np.sort(z[sym == el])
        g = [[zz[0]]]
        for v in zz[1:]:
            (g[-1].append(v) if v - g[-1][-1] < 1.0 else g.append([v]))
        return [np.mean(x) for x in g]

    zpb, zcs = layer_z("Pb"), layer_z("Cs")
    zmid = (min(zpb + zcs) + max(zpb + zcs)) / 2
    lpb = min(zpb, key=lambda v: abs(v - zmid))
    lcs = min(zcs, key=lambda v: abs(v - zmid))
    xy = sc.cell.array[:2].sum(axis=0)[:2] / 2
    out = os.path.join(HERE, "07_slab", "vacancies", a.name)
    rep = ["Slab: %s repeated 2x2x1, %d atoms, cell %.4f %.4f %.4f A, k-mesh %d %d %d (Gamma)"
           % (a.slab, len(sc), *sc.cell.lengths(), *K_SLAB_2X2),
           "Slab centre z = %.3f A; middle PbI2 layer z = %.3f, nearest CsI layer z = %.3f" % (zmid, lpb, lcs), ""]
    d = os.path.join(out, "pristine")
    os.makedirs(d, exist_ok=True)
    write_poscar(os.path.join(d, "POSCAR"), sc, "slab 2x2")
    write_kpoints(os.path.join(d, "KPOINTS"), K_SLAB_2X2, "Gamma-centred, 2x2 in-plane, 1 along the normal")
    defect_incar(os.path.join(d, "INCAR"), "%s pristine 2x2 slab" % a.name, "", None, 0)
    for name, lz in (("vac_I_8d_centre", lpb), ("vac_I_4c_centre", lcs)):
        cand = np.where((sym == "I") & (np.abs(z - lz) < 1.0))[0]
        i = cand[np.argmin(np.linalg.norm(sc.positions[cand, :2] - xy, axis=1))]
        vac = sc.copy()
        del vac[i]
        d = os.path.join(out, "q+1", name)
        os.makedirs(d, exist_ok=True)
        write_poscar(os.path.join(d, "POSCAR"), vac, "%s %s q+1" % (a.name, name))
        write_kpoints(os.path.join(d, "KPOINTS"), K_SLAB_2X2, "Gamma-centred, 2x2 in-plane, 1 along the normal")
        ne = nelect(vac, 1)
        defect_incar(os.path.join(d, "INCAR"), "%s %s, charge +1" % (a.name, name), "+1, %d electrons" % ne, ne, 0)
        rep.append("%s: removed atom %d (POSCAR order) at (%.3f, %.3f, %.3f) A, %.2f A from the slab centre; NELECT %d"
                   % (name, i + 1, *sc.positions[i], abs(sc.positions[i, 2] - zmid), ne))
    rep += ["", "Compare E(8d) - E(4c) with the bulk (VASP +0.9 meV, QE -1.06 meV); then the centre barriers.",
            "Charged slab: VASP adds a compensating background; the vacancies sit at the centre, so the",
            "background term is nearly the same for both and cancels in the difference."]
    with open(os.path.join(out, "report.txt"), "w") as f:
        f.write("\n".join(rep) + "\n")
    print("\n".join(rep))


# ---- step 6: biaxial (001) strain, unit cell E(c) scans (method of Xu et al. 2019) -------
STRAIN_EPS = (-1.0, -0.5, 0.0, 0.5, 1.0)                  # % on a and b
STRAIN_C = tuple(x / 2 for x in range(-4, 5))         # % on c: -2.0 ... +2.0 in 0.5 steps


def cmd_strain(a):
    """Strained gamma unit cells for E(c) scans.

    For each in-plane strain eps, a and b are fixed at a0(1+eps) and b0(1+eps); c is scanned
    from -2% to +2% around c0, and the atoms relax at fixed cell. The fitted minimum of E(c)
    gives c(eps) (Xu et al. 2019, SI Note 1). Folders: vasp/06_strain/unit/eps<e>/c<dc>/.
    """
    unit = sort_atoms(read(a.unit, format="vasp"))
    a0, b0, c0 = unit.cell.lengths()
    out = os.path.join(HERE, "06_strain", "unit")
    eps_list = a.eps or STRAIN_EPS
    rows = ["Unit cell: %s, a0 %.4f, b0 %.4f, c0 %.4f A" % (a.unit, a0, b0, c0),
            "In-plane strain (%%): %s; c scan (%%): %s" % (" ".join("%+.1f" % e for e in eps_list),
                                                          " ".join("%+.1f" % c for c in STRAIN_C)), ""]
    for e in eps_list:
        dirs = []
        for dc in STRAIN_C:
            at = unit.copy()
            at.set_cell(np.diag([a0 * (1 + e / 100), b0 * (1 + e / 100), c0 * (1 + dc / 100)]), scale_atoms=True)
            d = os.path.join(out, "eps%+.1f" % e, "c%+.1f" % dc)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "strained unit cell")
            write_kpoints(os.path.join(d, "KPOINTS"), K_UNIT)
            incar(os.path.join(d, "INCAR"), "gamma unit cell, in-plane strain %+.1f%%, c %+.1f%%" % (e, dc),
                  base_tags(".FALSE.") + [
                      "Relaxation: atoms only, cell fixed (E(c) scan)",
                      ("IBRION", 2, "conjugate gradient"),
                      ("ISIF", 2, "fixed cell"),
                      ("NSW", 100, ""),
                      ("EDIFFG", EDIFFG, "eV/A")] + para_tags(10, 4))
            dirs.append("c%+.1f" % dc)
        rows.append("eps %+.1f%%: a %.4f, b %.4f A; folders %s" % (e, a0 * (1 + e / 100), b0 * (1 + e / 100), " ".join(dirs)))
    with open(os.path.join(out, "report.txt"), "w") as f:
        f.write("\n".join(rows) + "\n")
    print("\n".join(rows))


DELTA_PLANES = {"ab": 2, "ac": 1, "bc": 0}   # strained plane -> index of the free (scanned) axis


def cmd_strain_delta(a):
    """Strained delta-CsPbI3 cells, the same biaxial strains as gamma on each of its three planes.

    delta shares no lattice with gamma, so each plane (ab, ac, bc) is strained in turn and the
    third axis is scanned from -2% to +2%, atoms relaxed at fixed cell; the lowest-energy plane
    at each strain is the coherent bound. Folders: vasp/06_strain/delta/<plane>/eps<e>/x<d>/.
    """
    cell = sort_atoms(read(a.cell, format="vasp"))
    L0 = cell.cell.lengths()
    with open(os.path.join(os.path.dirname(a.cell), "KPOINTS")) as f:   # same mesh as the delta relaxation
        k = tuple(int(x) for x in f.read().split("\n")[3].split())
    out = os.path.join(HERE, "06_strain", "delta")
    rows = ["delta cell: %s, a0 %.4f, b0 %.4f, c0 %.4f A, k %s" % (a.cell, *L0, "x".join(map(str, k))), ""]
    for plane, free in DELTA_PLANES.items():
        for e in (a.eps or STRAIN_EPS):
            for dx in STRAIN_C:
                L = [l * (1 + e / 100) for l in L0]
                L[free] = L0[free] * (1 + dx / 100)
                at = cell.copy()
                at.set_cell(np.diag(L), scale_atoms=True)
                d = os.path.join(out, plane, "eps%+.1f" % e, "x%+.1f" % dx)
                os.makedirs(d, exist_ok=True)
                write_poscar(os.path.join(d, "POSCAR"), at, "strained delta cell")
                write_kpoints(os.path.join(d, "KPOINTS"), k)
                incar(os.path.join(d, "INCAR"),
                      "delta-CsPbI3, %s strain %+.1f%%, free axis %+.1f%%" % (plane, e, dx),
                      base_tags(".FALSE.") + [
                          "Relaxation: atoms only, cell fixed (E(x) scan)",
                          ("IBRION", 2, "conjugate gradient"), ("ISIF", 2, "fixed cell"),
                          ("NSW", 100, ""), ("EDIFFG", EDIFFG, "eV/A")] + para_tags(10, 4))
            rows.append("%s eps %+.1f%%: free axis %s scanned" % (plane, e, "abc"[free]))
    with open(os.path.join(out, "report.txt"), "w") as f:
        f.write("\n".join(rows) + "\n")
    print("\n".join(rows))


# delta forced onto the in-plane lattice of a clamped gamma film (+1%), lowest-misfit orientations
# (rectangular, axes aligned, gamma repeats <= 2). Each entry: gamma face, then the two delta axes
# (index) lying along the two gamma in-plane axes, with their in-plane strains in % (from the match
# m*G = p*D with the clamped gamma lengths), and the free (out-of-plane) delta axis.
CLAMP_G = {"ab": (8.4542, 9.0392), "ac": (8.4542, 12.5260), "bc": (9.0392, 12.5260)}   # gamma +1% clamp
CLAMP_O = {   # name: (gamma face, {delta axis: (gamma axis length, gamma repeats, delta repeats)}, free axis)
    "O1": ("ab", {2: (8.4542, 2, 1), 0: (9.0392, 1, 2)}, 1),
    "O2": ("ac", {2: (8.4542, 2, 1), 0: (12.5260, 2, 5)}, 1),
    "O3": ("bc", {2: (9.0392, 2, 1), 0: (12.5260, 2, 5)}, 1),
}
CLAMP_X = tuple(range(-6, 9))   # % on the free axis


def cmd_delta_clamp(a):
    """delta-CsPbI3 with its in-plane lattice forced onto a gamma film clamped at +1% (step 11).

    For each orientation the two in-plane delta axes take the length set by the coincidence
    m*G = p*D (G a clamped gamma axis, D the delta axis), the free axis is scanned, atoms relax
    at fixed cell. The 20-atom cell carries the same strain as the matched supercell.
    Folders: vasp/11_clamp/delta/<O>/x<d>/; chains file vasp/chains_clamp.txt (4 chains).
    """
    cell = sort_atoms(read(a.cell, format="vasp"))
    L0 = cell.cell.lengths()
    with open(os.path.join(os.path.dirname(a.cell), "KPOINTS")) as f:
        k = tuple(int(x) for x in f.read().split("\n")[3].split())
    out = os.path.join(HERE, "11_clamp", "delta")
    rows = ["delta cell: %s, a0 %.4f, b0 %.4f, c0 %.4f A, k %s; gamma clamped at +1%%" % (a.cell, *L0, "x".join(map(str, k))), ""]
    dirs = []
    for name, (face, inplane, free) in CLAMP_O.items():
        L = list(L0)
        txt = []
        for ax, (g, m, n) in inplane.items():
            L[ax] = m * g / n
            txt.append("delta %s = %d x %.4f / %d = %.4f A (%+.2f%%)" % ("abc"[ax], m, g, n, L[ax], 100 * (L[ax] / L0[ax] - 1)))
        for dx in CLAMP_X:
            Lx = list(L)
            Lx[free] = L0[free] * (1 + dx / 100)
            at = cell.copy()
            at.set_cell(np.diag(Lx), scale_atoms=True)
            d = os.path.join(out, name, "x%+d" % dx)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "delta clamped to gamma %s" % face)
            write_kpoints(os.path.join(d, "KPOINTS"), k)
            incar(os.path.join(d, "INCAR"),
                  "delta-CsPbI3 on clamped gamma %s (%s), free axis %+d%%" % (face, name, dx),
                  base_tags(".FALSE.") + [
                      "Relaxation: atoms only, cell fixed (E(x) scan)",
                      ("IBRION", 2, "conjugate gradient"), ("ISIF", 2, "fixed cell"),
                      ("NSW", 150, ""), ("EDIFFG", EDIFFG, "eV/A")] + para_tags(10, 4))
            dirs.append(os.path.relpath(d, HERE))
        rows.append("%s: gamma %s face; %s; free axis %s scanned %+d..%+d%%" % (name, face, "; ".join(txt), "abc"[free], CLAMP_X[0], CLAMP_X[-1]))
    with open(os.path.join(out, "report.txt"), "w") as f:
        f.write("\n".join(rows) + "\n")
    ch = [dirs[i::4] for i in range(4)]
    with open(os.path.join(HERE, "chains_clamp.txt"), "w") as f:
        f.write("\n".join(" ".join(c) for c in ch) + "\n")
    print("\n".join(rows)); print("chains: %s runs, %s" % (len(dirs), [len(c) for c in ch]))


# +-2 % extension (step 6, Dec 2026): scan windows centred on the free-axis shift extrapolated
# linearly from the +-1 % fits, +-2 % around that centre in 0.5 % steps (9 points).
EPS2 = (-2.0, 2.0)
SHIFT1 = {"g001": {-1.0: 0.622, 1.0: -0.593},          # gamma c (%) at +-1 %, 06_strain/unit/fit.txt
          "g100": {-1.0: 1.710, 1.0: -1.669},          # gamma a (%) at +-1 %, P100_DA
          "ab": {-1.0: 0.92, 1.0: -0.78}, "ac": {-1.0: 1.30, 1.0: -1.10}, "bc": {-1.0: 0.99, 1.0: -0.75}}  # delta free axis
WIN2 = tuple(x / 2 for x in range(-4, 5))


def cmd_strain2(a):
    """gamma (001), gamma (100) and delta (ab, ac, bc) cells at +-2 % strain, free axis scanned
    around the extrapolated minimum. Folders: 06_strain/unit/eps+-2.0/c<dc>, 06_strain/p100/unit/
    eps+-2.0/a<da>, 06_strain/delta/<plane>/eps+-2.0/x<dx> (dc, da, dx in % of the unstrained
    length). Chains file vasp/chains_eps2.txt (4 chains); report 06_strain/report_eps2.txt."""
    unit = sort_atoms(read(a.unit, format="vasp"))
    G0 = unit.cell.lengths()
    dcell = sort_atoms(read(a.cell, format="vasp"))
    D0 = dcell.cell.lengths()
    with open(os.path.join(os.path.dirname(a.cell), "KPOINTS")) as f:
        kd = tuple(int(x) for x in f.read().split("\n")[3].split())
    rows, dirs = ["+-2 %% strain scans; gamma %s, delta %s" % (a.unit, a.cell), ""], []

    def put(at, d, k, title, label):
        os.makedirs(d, exist_ok=True)
        write_poscar(os.path.join(d, "POSCAR"), at, label)
        write_kpoints(os.path.join(d, "KPOINTS"), k)
        incar(os.path.join(d, "INCAR"), title, base_tags(".FALSE.") + [
              "Relaxation: atoms only, cell fixed (free-axis scan)",
              ("IBRION", 2, "conjugate gradient"), ("ISIF", 2, "fixed cell"),
              ("NSW", 100, ""), ("EDIFFG", EDIFFG, "eV/A")] + para_tags(10, 4))
        dirs.append(os.path.relpath(d, HERE))

    for e in EPS2:
        ctr = {k: round(2 * v[e / 2], 1) for k, v in SHIFT1.items()}
        for w in WIN2:
            dc = round(ctr["g001"] + w, 2)
            at = unit.copy(); at.set_cell(np.diag([G0[0] * (1 + e / 100), G0[1] * (1 + e / 100), G0[2] * (1 + dc / 100)]), scale_atoms=True)
            put(at, os.path.join(HERE, "06_strain", "unit", "eps%+.1f" % e, "c%+.2f" % dc), K_UNIT,
                "gamma unit cell, (001) strain %+.1f%%, c %+.2f%%" % (e, dc), "strained unit cell")
            da = round(ctr["g100"] + w, 2)
            at = unit.copy(); at.set_cell(np.diag([G0[0] * (1 + da / 100), G0[1] * (1 + e / 100), G0[2] * (1 + e / 100)]), scale_atoms=True)
            put(at, os.path.join(HERE, "06_strain", "p100", "unit", "eps%+.1f" % e, "a%+.2f" % da), K_UNIT,
                "gamma unit cell, (100) strain %+.1f%%, a %+.2f%%" % (e, da), "gamma unit cell, (100) strain")
            for plane, free in DELTA_PLANES.items():
                dx = round(ctr[plane] + w, 2)
                L = [l * (1 + e / 100) for l in D0]; L[free] = D0[free] * (1 + dx / 100)
                at = dcell.copy(); at.set_cell(np.diag(L), scale_atoms=True)
                put(at, os.path.join(HERE, "06_strain", "delta", plane, "eps%+.1f" % e, "x%+.2f" % dx), kd,
                    "delta-CsPbI3, %s strain %+.1f%%, free axis %+.2f%%" % (plane, e, dx), "strained delta cell")
        rows.append("eps %+.1f%%: centres (%%) %s; window +-2 %% in 0.5 %% steps" % (e, ", ".join("%s %+.1f" % kv for kv in ctr.items())))
    ch = [dirs[i::4] for i in range(4)]
    with open(os.path.join(HERE, "chains_eps2.txt"), "w") as f:
        f.write("\n".join(" ".join(c) for c in ch) + "\n")
    rows.append("%d runs, chains %s -> vasp/chains_eps2.txt" % (len(dirs), [len(c) for c in ch]))
    with open(os.path.join(HERE, "06_strain", "report_eps2.txt"), "w") as f:
        f.write("\n".join(rows) + "\n")
    print("\n".join(rows))


# ------------------------------------------------------------- step 13 -----
# VASP machine-learned force field (on-the-fly training, VASP 6.4.3). Stages run one after the
# other in ONE job; run_vasp.pbs with CARRY_ML=1 copies ML_ABN of a stage into ML_AB of the next,
# so all stages train one force field. Same electronic settings as every DFT run (PBEsol, 500 eV).
def ml_tags(T0, T1, nsw, isif):
    t = ["Molecular dynamics (Langevin thermostat%s)" % (", NpT" if isif == 3 else ", fixed cell"),
         ("IBRION", 0, "MD"), ("MDALGO", 3, "Langevin"), ("ISYM", 0, "required for MD"),
         ("POTIM", 2.0, "fs"), ("TEBEG", T0, "K"), ("TEEND", T1, "K"), ("NSW", nsw, ""),
         ("ISIF", isif, "3: cell fluctuates (NpT), 2: cell fixed"),
         ("LANGEVIN_GAMMA", "10 10 10", "1/ps, Cs Pb I")]
    if isif == 3:
        t += [("LANGEVIN_GAMMA_L", 10, "1/ps, lattice"), ("PMASS", 100, "amu, lattice mass")]
    t += ["Machine-learned force field",
          ("ML_LMLFF", ".TRUE.", ""), ("ML_MODE", "train", "on the fly: DFT only when the error estimate is large"),
          ("ML_ICRITERIA", 0, "fixed threshold (9 Dec: the adaptive one kept DFT at the 10% ML_NMDINT ceiling)"),
          ("ML_CTIFOR", 0.010, "eV/A, max Bayesian force error that triggers DFT")]
    return t


def gamma_delta_interface(g, d, gap_scan=np.arange(0.0, 2.51, 0.25), ngrid=12):
    """Periodic gamma | delta bilayer with two interfaces, orientation O3 of the clamp test:
    interface plane = gamma bc; delta c || gamma b (2 b_g vs c_d), 5 a_d || 2 c_g, delta b along
    the normal. In-plane lattice = unstrained gamma (delta takes the misfit).
    gamma block 1x2x2 (80 atoms), delta block 5x1x1 (100 atoms); the gap and the in-plane shift of
    the delta block are chosen to maximise the closest interatomic distance."""
    from ase import Atoms
    ag, bg, cg = g.cell.lengths(); ad, bd, cd = d.cell.lengths()
    G = g.repeat((1, 2, 2)); D = d.repeat((5, 1, 1))
    fD = D.get_scaled_positions()
    Ly, Lz = 2 * bg, 2 * cg
    best = None
    for gap in gap_scan:
        Lx = ag + bd + 2 * gap
        for sy in np.arange(ngrid) / ngrid:
            for sz in np.arange(ngrid) / ngrid:
                pos_d = np.c_[ag + gap + fD[:, 1] * bd, ((fD[:, 2] + sy) % 1) * Ly, ((fD[:, 0] + sz) % 1) * Lz]
                at = Atoms(list(G.get_chemical_symbols()) + list(D.get_chemical_symbols()),
                           positions=np.r_[G.positions, pos_d], cell=np.diag([Lx, Ly, Lz]), pbc=True)
                dm = at.get_all_distances(mic=True); np.fill_diagonal(dm, 99)
                if best is None or dm.min() > best[0]:
                    best = (dm.min(), gap, sy, sz, at)
    m, gap, sy, sz, at = best
    return sort_atoms(at), dict(dmin=m, gap=gap, sy=sy, sz=sz, strain_c=100 * (Ly / cd - 1), strain_a=100 * (Lz / (5 * ad) - 1))


def _scale(at, f):
    """copy of at with the cell axes scaled by f = (fa, fb, fc), atoms follow."""
    at = at.copy(); L = at.cell.lengths()
    at.set_cell(np.diag([L[0] * f[0], L[1] * f[1], L[2] * f[2]]), scale_atoms=True)
    return at


def strain_factors(plane, e):
    """cell factors of gamma under biaxial strain e (%) on the (001) or (100) plane,
    free axis at its fitted minimum, relative to the relaxed cell."""
    if plane == "001":
        fit = read_strain_fit()
        return (1 + e / 100, 1 + e / 100, (1 + fit[e] / 100) / (1 + fit[0.0] / 100))
    return ((1 + P100_DA[e] / 100) / (1 + P100_DA[0.0] / 100), 1 + e / 100, 1 + e / 100)


DELTA_AC_DX = {-2.0: 2.6, 2.0: -2.2}    # % on delta b (free axis) for ac-plane strain, centres of the +-2 % scans
ML_SIZE = [("ML_MCONF", 2500, "max. training structures (all stages together); memory scales with ML_MCONF x ML_MB"),
           ("ML_MB", 2000, "max. local reference configurations per element (4000 x 6000 needed 6.6 GB per rank: killed, 218643)")]


def cmd_mlff(a):
    """Bulk MLFF training (step 13), two rounds, for the anharmonic gamma/delta free energy
    (round 1) and vacancy MD diffusion under strain (round 2). No slabs, no interfaces.
    The probe folder (already on the cluster) is left as it is.
    Round 1, pristine, 80 atoms: a1 gamma NpT 100-400 K, a2 delta NpT 100-700 K, a3 gamma NpT 400-700 K,
      b1 gamma (001) +-1 +-2 %, b2 gamma (100) +-1 +-2 %, b3 delta ac-plane +-2 % (fixed cells, 200-550/600 K).
    Round 2a, V_I+ (79 atoms): c1 8d, c2 4c (NpT 300-600 K), c3 8d at (001)/(100) +-2 % (fixed cells).
    Round 2b, saddle points (159 atoms): d1 the seven hops at 0 %, d2 S1 S2 S4 S5 at (100) +-1 %
      (the 0 % saddle image scaled into the strained cell), 150 K, 100 steps.
    Every stage uses LREAL = .FALSE. so all training data come from the same DFT settings."""
    out = os.path.join(HERE, "13_mlff")
    g = sort_atoms(read(a.unit, format="vasp")); d = sort_atoms(read(a.cell, format="vasp"))
    g80 = sort_atoms(g.repeat((2, 2, 1))); d80 = sort_atoms(d.repeat((2, 2, 1)))
    syms = g80.get_chemical_symbols()
    zpb = g80.positions[[i for i, s in enumerate(syms) if s == "Pb"], 2]
    iI = [i for i, s in enumerate(syms) if s == "I"]
    cz = g80.cell.lengths()[2]
    def dz(z): return min(min(abs(z - p), cz - abs(z - p)) for p in zpb)
    v8d = g80.copy(); del v8d[min(iI, key=lambda i: dz(g80.positions[i, 2]))]   # equatorial: in a Pb plane
    v4c = g80.copy(); del v4c[max(iI, key=lambda i: dz(g80.positions[i, 2]))]   # apical: between Pb planes
    Kg, Kd, K160 = (2, 2, 3), (3, 2, 2), (2, 2, 2)
    r1, r2a, r2b = [], [], []      # name, atoms, k, T0, T1, nsw, isif, charge
    r1 += [("a1_gamma", g80, Kg, 100, 400, 3000, 3, 0),
           ("a2_delta", d80, Kd, 100, 700, 2000, 3, 0),
           ("a3_gamma_hot", g80, Kg, 180, 700, 3000, 3, 0)]   # a3 from 180 K: a1 stopped early at step ~1014, target 201 K (9 Dec)
    for pl, tag in (("001", "b1"), ("100", "b2")):
        for e in (-2.0, -1.0, 1.0, 2.0):
            r1.append(("%s_g%s_%s%d" % (tag, pl, "m" if e < 0 else "p", abs(e)), _scale(g80, strain_factors(pl, e)), Kg, 200, 550, 600, 2, 0))
    for e in (-2.0, 2.0):
        f = (1 + e / 100, 1 + DELTA_AC_DX[e] / 100, 1 + e / 100)
        r1.append(("b3_dac_%s2" % ("m" if e < 0 else "p"), _scale(d80, f), Kd, 200, 600, 600, 2, 0))
    r2a += [("c1_vac8d", v8d, Kg, 300, 600, 3000, 3, 1),
            ("c2_vac4c", v4c, Kg, 300, 600, 2000, 3, 1)]
    for pl in ("001", "100"):
        for e in (-2.0, 2.0):
            r2a.append(("c3_vac_%s_%s2" % (pl, "m" if e < 0 else "p"), _scale(v8d, strain_factors(pl, e)), Kg, 300, 550, 1000, 2, 1))
    saddle = {}
    for h in ("S1", "S2", "S3", "S4", "S5", "S6", "L3"):
        hd = os.path.join(HERE, "04_bulk_neb", "q+1", h)
        E = {int(l.split()[0]): float(l.split()[1]) for l in open(os.path.join(hd, "neb_data.txt")) if l[0] != "#"}
        top = max((i for i in E if 0 < i < max(E)), key=lambda i: E[i])
        img = read(os.path.join(hd, "%02d" % top, "CONTCAR"), format="vasp")
        img.arrays.pop("momenta", None)   # VTST NEB CONTCARs carry NaN velocities; MD would start from NaN
        saddle[h] = (top, img)
        r2b.append(("d1_saddle_%s" % h, saddle[h][1], K160, 150, 150, 100, 2, 1))
    for e in (-1.0, 1.0):
        for h in ("S1", "S2", "S4", "S5"):
            r2b.append(("d2_saddle_%s_100%s1" % (h, "m" if e < 0 else "p"), _scale(saddle[h][1], strain_factors("100", e)), K160, 150, 150, 100, 2, 1))
    rows = ["Bulk MLFF training inputs (VASP 6.4.3, on the fly), %s" % out,
            "saddle images (highest intermediate image of each 0 %% NEB): %s" % ", ".join("%s %02d" % (h, s[0]) for h, s in saddle.items()), ""]
    for rname, jobs in (("round1", r1), ("round2a", r2a), ("round2b", r2b)):
        order = []
        rows.append("[%s]" % rname)
        for name, at, k, T0, T1, nsw, isif, q in jobs:
            dd = os.path.join(out, name); os.makedirs(dd, exist_ok=True)
            write_poscar(os.path.join(dd, "POSCAR"), at, name)
            write_kpoints(os.path.join(dd, "KPOINTS"), k)
            tags = _tags(".FALSE.", {"ALGO": "Fast"}) + ml_tags(T0, T1, nsw, isif) + ML_SIZE + para_tags(10, 4)   # Fast + KPAR 4: cheaper DFT calls (9 Dec)
            if q:
                tags.insert(1, ("NELECT", nelect(at, q), "default minus the charge (V_I+)"))
            incar(os.path.join(dd, "INCAR"), "MLFF training %s, %d atoms, %d-%d K, %d steps" % (name, len(at), T0, T1, nsw), tags)
            rows.append("%-22s %3d atoms  cell %7.3f %7.3f %7.3f  k %s  %3d-%3d K  %5d steps  ISIF %d%s" % (
                name, len(at), *at.cell.lengths(), "x".join(map(str, k)), T0, T1, nsw, isif, "  NELECT %d" % nelect(at, q) if q else ""))
            order.append(os.path.relpath(dd, HERE))
        open(os.path.join(out, "stages_%s.txt" % rname), "w").write(" ".join(order) + "\n")
        rows.append("")
    open(os.path.join(out, "report.txt"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))


STRAIN_FIT = os.path.join(HERE, "06_strain", "unit", "fit.txt")


def read_strain_fit(path=STRAIN_FIT):
    """dc*(eps) in % from tools/fit_strain_c.py output."""
    out = {}
    for line in open(path):
        p = line.split()
        try:
            out[float(p[0])] = float(p[1])
        except (ValueError, IndexError):
            pass
    return out


def cmd_strain_super(a):
    """Strained 160-atom supercells (step 6c): perfect cell and V_I+ on 4c and 8d.

    Built from the relaxed unstrained cells (02_pristine/POSCAR, 03_vacancies/q+1/*/CONTCAR):
    a and b scaled by (1+eps), c by (1+dc*(eps))/(1+dc*(0)), dc* from the E(c) fit, so the
    vacancy sites are the same atoms as at eps = 0 and the relaxation starts close. INCAR and
    KPOINTS copied (atoms relax, cell fixed). Folders: vasp/06_strain/super/eps<e>/...
    """
    fit = read_strain_fit()
    src = {"pristine": "02_pristine/POSCAR",
           "q+1/vac_I_apical": "03_vacancies/q+1/vac_I_apical/CONTCAR",
           "q+1/vac_I_equatorial": "03_vacancies/q+1/vac_I_equatorial/CONTCAR"}
    rows = ["Strained supercells; c factor = (1+dc*(eps))/(1+dc*(0)), dc*(0) = %+.3f%%" % fit[0.0], ""]
    for e in (a.eps or [x for x in STRAIN_EPS if x != 0.0 and x in fit]):
        fc = (1 + fit[e] / 100) / (1 + fit[0.0] / 100)
        for name, rel in src.items():
            at = read(os.path.join(HERE, rel), format="vasp")
            L = at.cell.lengths()
            at.set_cell(np.diag([L[0] * (1 + e / 100), L[1] * (1 + e / 100), L[2] * fc]), scale_atoms=True)
            d = os.path.join(HERE, "06_strain", "super", "eps%+.1f" % e, name)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "strained supercell")
            sd = os.path.dirname(os.path.join(HERE, rel))
            with open(os.path.join(sd, "KPOINTS")) as f:
                open(os.path.join(d, "KPOINTS"), "w").write(f.read())
            with open(os.path.join(sd, "INCAR")) as f:
                txt = f.read()
            txt = txt.replace("\n", "\n", 1)
            first, rest = txt.split("\n", 1)
            open(os.path.join(d, "INCAR"), "w").write("%s, biaxial strain %+.1f%%\n%s" % (first, e, rest))
            n = len(at)
            rows.append("eps %+.1f%%  %-22s %3d atoms  cell %.4f %.4f %.4f A" % (e, name, n, *at.cell.lengths()))
    rep = os.path.join(HERE, "06_strain", "super", "report.txt" if not a.eps else "report_eps%s.txt" % "_".join("%+.1f" % e for e in a.eps))
    open(rep, "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))



# ------------------------------------------------ referee-driven additions (24 Nov) -----

def _tags(lreal, repl):
    """base_tags with some values replaced, e.g. {"EDIFF": "1E-8"}."""
    out = []
    for t in base_tags(lreal):
        if isinstance(t, tuple) and t[0] in repl:
            t = (t[0], repl[t[0]], t[2])
        out.append(t)
    return out


def cmd_strain100(a):
    """Gamma unit cells strained on the (100) plane (b, c in-plane, a free), the film texture
    of Steele et al. 2019. a scanned -2 ... +2%, atoms relaxed at fixed cell.
    Folders: vasp/06_strain/p100/unit/eps<e>/a<da>/."""
    unit = sort_atoms(read(a.unit, format="vasp"))
    a0, b0, c0 = unit.cell.lengths()
    out = os.path.join(HERE, "06_strain", "p100", "unit")
    rows = ["(100) strain: b, c fixed at (1+eps), a scanned; unit %s" % a.unit, ""]
    for e in (a.eps or (-1.0, 0.0, 1.0)):
        for da in STRAIN_C:
            at = unit.copy()
            at.set_cell(np.diag([a0 * (1 + da / 100), b0 * (1 + e / 100), c0 * (1 + e / 100)]), scale_atoms=True)
            d = os.path.join(out, "eps%+.1f" % e, "a%+.1f" % da)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "gamma unit cell, (100) strain")
            write_kpoints(os.path.join(d, "KPOINTS"), K_UNIT)
            incar(os.path.join(d, "INCAR"), "gamma unit cell, (100) strain %+.1f%%, a %+.1f%%" % (e, da),
                  base_tags(".FALSE.") + ["Relaxation: atoms only, cell fixed (E(a) scan)",
                  ("IBRION", 2, "conjugate gradient"), ("ISIF", 2, "fixed cell"),
                  ("NSW", 100, ""), ("EDIFFG", EDIFFG, "eV/A")] + para_tags(10, 4))
        rows.append("eps %+.1f%%: b %.4f, c %.4f A" % (e, b0 * (1 + e / 100), c0 * (1 + e / 100)))
    open(os.path.join(out, "report.txt"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))


def cmd_strain010(a):
    """Gamma unit cells strained on the (010) plane (a, c in-plane, b free), the third plane, to match
    the three planes of Smolders et al. 2024. b scanned in a +-2 % window (0.5 % steps) around an
    estimated minimum (Poisson ratio as on (100): -1.65 % per % of strain). Atoms relaxed at fixed cell.
    Folders: vasp/06_strain/p010/unit/eps<e>/b<db>/; chains file vasp/chains_p010.txt (4 chains)."""
    unit = sort_atoms(read(a.unit, format="vasp"))
    a0, b0, c0 = unit.cell.lengths()
    out = os.path.join(HERE, "06_strain", "p010", "unit")
    rows, dirs = ["(010) strain: a, c fixed at (1+eps), b scanned; unit %s" % a.unit, ""], []
    for e in (a.eps or (-2.0, -1.0, 1.0, 2.0)):
        ctr = round(-1.65 * e, 1)
        for w in (-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0):
            db = round(ctr + w, 2)
            at = unit.copy()
            at.set_cell(np.diag([a0 * (1 + e / 100), b0 * (1 + db / 100), c0 * (1 + e / 100)]), scale_atoms=True)
            d = os.path.join(out, "eps%+.1f" % e, "b%+.2f" % db)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "gamma unit cell, (010) strain")
            write_kpoints(os.path.join(d, "KPOINTS"), K_UNIT)
            incar(os.path.join(d, "INCAR"), "gamma unit cell, (010) strain %+.1f%%, b %+.2f%%" % (e, db),
                  base_tags(".FALSE.") + ["Relaxation: atoms only, cell fixed (E(b) scan)",
                  ("IBRION", 2, "conjugate gradient"), ("ISIF", 2, "fixed cell"),
                  ("NSW", 100, ""), ("EDIFFG", EDIFFG, "eV/A")] + para_tags(10, 4))
            dirs.append(os.path.relpath(d, HERE))
        rows.append("eps %+.1f%%: a %.4f, c %.4f A; b window centred at %+.1f%%" % (e, a0 * (1 + e / 100), c0 * (1 + e / 100), ctr))
    ch = [dirs[i::4] for i in range(4)]
    open(os.path.join(HERE, "chains_p010.txt"), "w").write("\n".join(" ".join(c) for c in ch) + "\n")
    rows.append("%d runs, chains %s -> vasp/chains_p010.txt" % (len(dirs), [len(c) for c in ch]))
    open(os.path.join(out, "report.txt"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))


def cmd_dielectric(a):
    """Static dielectric tensor of the gamma unit cell, electronic + ionic (DFPT, IBRION 8),
    for the Freysoldt correction. Folder: vasp/01_unitcell/dielectric/."""
    unit = sort_atoms(read(a.unit, format="vasp"))
    d = os.path.join(HERE, "01_unitcell", "dielectric")
    os.makedirs(d, exist_ok=True)
    write_poscar(os.path.join(d, "POSCAR"), unit, "relaxed gamma unit cell")
    write_kpoints(os.path.join(d, "KPOINTS"), K_UNIT)
    incar(os.path.join(d, "INCAR"), "gamma unit cell, dielectric tensor (DFPT)",
          _tags(".FALSE.", {"EDIFF": "1E-8"}) + ["Linear response",
          ("IBRION", 8, "DFPT, ionic contribution with symmetry"), ("LEPSILON", ".TRUE.", "electronic contribution"),
          ("NSW", 1, "")] + para_tags(1, 1))
    print("written", d)


def cmd_locpot(a):
    """Single points with the electrostatic potential (LVHAR) on the relaxed perfect and
    lower-site V_I+ supercells at every strain, for the Freysoldt correction. INCAR and KPOINTS
    from the relaxation folder, NSW 0; POSCAR is copied on the cluster from the CONTCAR
    (vasp/make_locpot.sh). Folders: vasp/08_fnv/eps<e>/{perfect,vac}/."""
    lower = {-1.0: "vac_I_equatorial", -0.5: "vac_I_apical", 0.0: "vac_I_apical",
             0.5: "vac_I_equatorial", 1.0: "vac_I_equatorial"}
    lines = ["#!/bin/bash", "# copy the relaxed structures into vasp/08_fnv (run from ~/cspbi3/vasp)", "set -e"]
    for e in STRAIN_EPS:
        if e == 0.0:
            src = {"perfect": "02_pristine", "vac": "03_vacancies/q+1/" + lower[e]}
        else:
            base = "06_strain/super/eps%+.1f" % e
            src = {"perfect": base + "/pristine", "vac": base + "/q+1/" + lower[e]}
        for name, sd in src.items():
            d = os.path.join(HERE, "08_fnv", "eps%+.1f" % e, name)
            os.makedirs(d, exist_ok=True)
            txt = open(os.path.join(HERE, sd, "INCAR")).read().splitlines()
            keep = [l for l in txt if l.split("=")[0].strip() not in
                    ("IBRION", "ISIF", "NSW", "EDIFFG", "POTIM", "LVHAR", "LVTOT", "LCHARG")]
            keep[0] = keep[0] + ", single point for LOCPOT (Freysoldt correction)"
            keep += ["", "# Single point with the electrostatic potential", "NSW      = 0",
                     "IBRION   = -1", "LVHAR    = .TRUE.          ! Hartree + ionic potential in LOCPOT"]
            open(os.path.join(d, "INCAR"), "w").write("\n".join(keep) + "\n")
            open(os.path.join(d, "KPOINTS"), "w").write(open(os.path.join(HERE, sd, "KPOINTS")).read())
            lines.append("cp %s/CONTCAR 08_fnv/eps%+.1f/%s/POSCAR" % (sd, e, name))
    lines.append('ls -la 08_fnv/*/*/POSCAR | wc -l   # expect 10')
    open(os.path.join(HERE, "make_locpot.sh"), "w").write("\n".join(lines) + "\n")
    print("written vasp/08_fnv/* and vasp/make_locpot.sh")


def cmd_nebtight(a):
    """Convergence check: S2 at -1, 0, +1% restarted from the converged path with forces
    below 0.01 eV/A (was 0.03). Inputs are copied on the cluster (vasp/make_nebtight.sh)."""
    src = {-1.0: "06_strain/neb/eps-1.0/q+1/S2", 0.0: "04_bulk_neb/q+1/S2", 1.0: "06_strain/neb/eps+1.0/q+1/S2"}
    lines = ["#!/bin/bash", "# tight-force restarts of S2 (run from ~/cspbi3/vasp)", "set -e"]
    for e, sd in src.items():
        d = "09_convergence/S2_tight/eps%+.1f" % e
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
        txt = open(os.path.join(HERE, sd, "INCAR")).read()
        txt = txt.replace("EDIFFG   = -0.03", "EDIFFG   = -0.01").replace("EDIFF    = 1E-6", "EDIFF    = 1E-7")
        open(os.path.join(HERE, d, "INCAR"), "w").write(txt.replace("\n", ", tight forces (0.01 eV/A) restart\n", 1))
        open(os.path.join(HERE, d, "KPOINTS"), "w").write(open(os.path.join(HERE, sd, "KPOINTS")).read())
        lines += ["for i in 00 05; do mkdir -p %s/$i; cp %s/$i/POSCAR %s/$i/; done" % (d, sd, d),
                  "for i in 01 02 03 04; do mkdir -p %s/$i; cp %s/$i/CONTCAR %s/$i/POSCAR; done" % (d, sd, d),
                  "cp %s/POTCAR %s/" % (sd, d)]
    lines.append("grep EDIFFG 09_convergence/S2_tight/*/INCAR")
    open(os.path.join(HERE, "make_nebtight.sh"), "w").write("\n".join(lines) + "\n")
    print("written vasp/09_convergence/S2_tight/* and vasp/make_nebtight.sh")


def cmd_phonrelax(a):
    """Tight relaxations of gamma and delta (20-atom cells) at 0 and +-1% for phonons.
    gamma: (001) strain, c from the E(c) fit. delta: ac plane (coherent, lowest plane),
    b from a cubic fit of the delta scan. Forces < 1e-3 eV/A, EDIFF 1e-8.
    Folders: vasp/10_phonons/{gamma,delta}/eps<e>/relax/."""
    fit = read_strain_fit()
    unit = sort_atoms(read(a.unit, format="vasp"))
    a0, b0, c0 = unit.cell.lengths()
    dl = sort_atoms(read(os.path.join(HERE, "05_reference_phases", "delta_CsPbI3", "CONTCAR"), format="vasp"))
    L0 = dl.cell.lengths()
    rows = [l.split() for l in open(os.path.join(HERE, "06_strain", "delta", "energies_delta.txt")) if l.startswith("ac ")]
    rep = []
    for e in (-1.0, 0.0, 1.0):
        # gamma
        c = c0 * (1 + fit[e] / 100) / (1 + fit[0.0] / 100)
        g = unit.copy(); g.set_cell(np.diag([a0 * (1 + e / 100), b0 * (1 + e / 100), c]), scale_atoms=True)
        # delta, ac plane, b from cubic fit of E(x)
        pts = sorted((float(r[2]), float(r[3])) for r in rows if abs(float(r[1]) - e) < 1e-6)
        x, y = np.array(pts).T
        cf = np.polyfit(x, y, 3); xs = np.linspace(-2, 2, 4001); xmin = xs[np.argmin(np.polyval(cf, xs))]
        dd = dl.copy(); dd.set_cell(np.diag([L0[0] * (1 + e / 100), L0[1] * (1 + xmin / 100), L0[2] * (1 + e / 100)]), scale_atoms=True)
        for name, at, k in (("gamma", g, K_UNIT), ("delta", dd, (8, 4, 2))):
            d = os.path.join(HERE, "10_phonons", name, "eps%+.1f" % e, "relax")
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "%s, strain %+.1f%%, for phonons" % (name, e))
            write_kpoints(os.path.join(d, "KPOINTS"), k)
            incar(os.path.join(d, "INCAR"), "%s-CsPbI3, strain %+.1f%%, tight relaxation for phonons" % (name, e),
                  _tags(".FALSE.", {"EDIFF": "1E-8"}) + ["Relaxation: atoms only, cell fixed",
                  ("IBRION", 2, ""), ("ISIF", 2, ""), ("NSW", 200, ""), ("EDIFFG", "-1E-3", "eV/A"),
                  ("ADDGRID", ".TRUE.", "smoother forces for phonons")] + para_tags(10, 4))
            rep.append("%s eps %+.1f%%: cell %.4f %.4f %.4f A" % (name, e, *at.cell.lengths()))
        rep.append("  delta free b %+.3f%%" % xmin)
    open(os.path.join(HERE, "10_phonons", "report.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))



P100_DA = {-2.0: 3.315, -1.0: 1.710, 0.0: 0.065, 1.0: -1.669, 2.0: -3.085}   # % fitted a-minimum of the (100) E(a) scans (25 Nov)


def cmd_strain_super100(a):
    """Strained 160-atom supercells for (100) biaxial strain: b and c scaled by (1+eps),
    a by (1+da*(eps))/(1+da*(0)) from the (100) E(a) fit (P100_DA). Same sources as
    strain_super. Folders: vasp/06_strain/p100/super/eps<e>/..."""
    src = {"pristine": "02_pristine/POSCAR",
           "q+1/vac_I_apical": "03_vacancies/q+1/vac_I_apical/CONTCAR",
           "q+1/vac_I_equatorial": "03_vacancies/q+1/vac_I_equatorial/CONTCAR"}
    rows = ["(100) strained supercells; a factor = (1+da*(eps))/(1+da*(0)), da*(0) = %+.3f%%" % P100_DA[0.0], ""]
    for e in (a.eps or (-1.0, 1.0)):
        fa = (1 + P100_DA[e] / 100) / (1 + P100_DA[0.0] / 100)
        for name, rel in src.items():
            at = read(os.path.join(HERE, rel), format="vasp")
            L = at.cell.lengths()
            at.set_cell(np.diag([L[0] * fa, L[1] * (1 + e / 100), L[2] * (1 + e / 100)]), scale_atoms=True)
            d = os.path.join(HERE, "06_strain", "p100", "super", "eps%+.1f" % e, name)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "(100) strained supercell")
            sd = os.path.dirname(os.path.join(HERE, rel))
            open(os.path.join(d, "KPOINTS"), "w").write(open(os.path.join(sd, "KPOINTS")).read())
            first, rest = open(os.path.join(sd, "INCAR")).read().split("\n", 1)
            open(os.path.join(d, "INCAR"), "w").write("%s, (100) biaxial strain %+.1f%%\n%s" % (first, e, rest))
            rows.append("eps %+.1f%%  %-22s cell %.4f %.4f %.4f A" % (e, name, *at.cell.lengths()))
    rname = "report.txt" if not a.eps else "report_eps%s.txt" % "_".join("%+.1f" % e for e in a.eps)
    open(os.path.join(HERE, "06_strain", "p100", "super", rname), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows))


P010_DB = {-2.0: 1.855, -1.0: 1.005, 0.0: 0.119, 1.0: -0.807, 2.0: -1.775}   # % fitted b-minimum of the (010) E(b) scans (15 Dec); 0 from a quadratic through the four


def cmd_strain_super010(a):
    """Strained 160-atom supercells for (010) biaxial strain: a and c scaled by (1+eps),
    b by (1+db*(eps))/(1+db*(0)) from the (010) E(b) fit (P010_DB). Same sources as
    strain_super. Folders: vasp/06_strain/p010/super/eps<e>/... and chains_p010_super.txt
    (4 chains of 3 cells, one cell per node at a time)."""
    src = {"pristine": "02_pristine/POSCAR",
           "q+1/vac_I_apical": "03_vacancies/q+1/vac_I_apical/CONTCAR",
           "q+1/vac_I_equatorial": "03_vacancies/q+1/vac_I_equatorial/CONTCAR"}
    rows = ["(010) strained supercells; b factor = (1+db*(eps))/(1+db*(0)), db*(0) = %+.3f%%" % P010_DB[0.0], ""]
    dirs = []
    for e in (a.eps or (-2.0, -1.0, 1.0, 2.0)):
        fb = (1 + P010_DB[e] / 100) / (1 + P010_DB[0.0] / 100)
        for name, rel in src.items():
            at = read(os.path.join(HERE, rel), format="vasp")
            L = at.cell.lengths()
            at.set_cell(np.diag([L[0] * (1 + e / 100), L[1] * fb, L[2] * (1 + e / 100)]), scale_atoms=True)
            d = os.path.join(HERE, "06_strain", "p010", "super", "eps%+.1f" % e, name)
            os.makedirs(d, exist_ok=True)
            write_poscar(os.path.join(d, "POSCAR"), at, "(010) strained supercell")
            sd = os.path.dirname(os.path.join(HERE, rel))
            open(os.path.join(d, "KPOINTS"), "w").write(open(os.path.join(sd, "KPOINTS")).read())
            first, rest = open(os.path.join(sd, "INCAR")).read().split("\n", 1)
            open(os.path.join(d, "INCAR"), "w").write("%s, (010) biaxial strain %+.1f%%\n%s" % (first, e, rest))
            rows.append("eps %+.1f%%  %-22s cell %.4f %.4f %.4f A" % (e, name, *at.cell.lengths()))
            dirs.append(os.path.relpath(d, HERE))
    # vacancies first in each chain (longest), one perfect cell last
    vac = [d for d in dirs if "q+1" in d]; per = [d for d in dirs if "pristine" in d]
    chains = [vac[i::4] for i in range(4)]
    for i, d in enumerate(per):
        chains[i % 4].append(d)
    open(os.path.join(HERE, "chains_p010_super.txt"), "w").write("\n".join(" ".join(c) for c in chains) + "\n")
    open(os.path.join(HERE, "06_strain", "p010", "super", "report.txt"), "w").write("\n".join(rows) + "\n")
    print("\n".join(rows)); print("chains:", [len(c) for c in chains])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("unitcell")
    p.add_argument("--start", default="qe/01_unitcell/gamma_CsPbI3_vcrelax.in",
                   help="start structure (default: the same experimental start as the QE runs)")
    p = sub.add_parser("supercell")
    p.add_argument("--unit", required=True, help="relaxed VASP unit cell (CONTCAR)")
    sub.add_parser("refs")
    p = sub.add_parser("bandedges")
    p.add_argument("--unit", default="vasp/01_unitcell/relax/CONTCAR")
    p = sub.add_parser("delta")
    p.add_argument("--cif", default=DELTA_CIF)
    p = sub.add_parser("slab")
    p.add_argument("--unit", default="vasp/01_unitcell/relax/CONTCAR", help="relaxed VASP unit cell (CONTCAR)")
    p.add_argument("--layers", type=int, nargs="+", help="odd layer counts (default 7 9 11)")
    p = sub.add_parser("slabvac")
    p.add_argument("--slab", default="vasp/07_slab/L11/CONTCAR", help="relaxed 1x1 slab (CONTCAR)")
    p.add_argument("--name", default="L11_2x2")
    p = sub.add_parser("strain")
    p.add_argument("--unit", default="vasp/01_unitcell/relax/CONTCAR", help="relaxed VASP unit cell (CONTCAR)")
    p.add_argument("--eps", type=float, nargs="+", help="in-plane strains in %% (default -1 0 0.5 1)")
    p = sub.add_parser("strain_delta")
    p.add_argument("--cell", default="vasp/05_reference_phases/delta_CsPbI3/CONTCAR", help="relaxed delta cell")
    p.add_argument("--eps", type=float, nargs="+")
    p = sub.add_parser("delta_clamp")
    p.add_argument("--cell", default="vasp/05_reference_phases/delta_CsPbI3/CONTCAR", help="relaxed delta cell")
    p.set_defaults(func=cmd_delta_clamp)
    p = sub.add_parser("strain2")
    p.add_argument("--unit", default=os.path.join(HERE, "01_unitcell", "relax", "CONTCAR"))
    p.add_argument("--cell", default=os.path.join(HERE, "05_reference_phases", "delta_CsPbI3", "CONTCAR"))
    p.set_defaults(func=cmd_strain2)
    p = sub.add_parser("mlff")
    p.add_argument("--unit", default=os.path.join(HERE, "01_unitcell", "relax", "CONTCAR"))
    p.add_argument("--cell", default=os.path.join(HERE, "05_reference_phases", "delta_CsPbI3", "CONTCAR"))
    p.set_defaults(func=cmd_mlff)
    p = sub.add_parser("strain010")
    p.add_argument("--unit", default=os.path.join(HERE, "01_unitcell", "relax", "CONTCAR"))
    p.add_argument("--eps", type=float, nargs="*")
    p.set_defaults(func=cmd_strain010)
    p = sub.add_parser("strain_super010")
    p.add_argument("--eps", type=float, nargs="*")
    p.set_defaults(func=cmd_strain_super010)
    p = sub.add_parser("strain100")
    p.add_argument("--unit", default=os.path.join(HERE, "01_unitcell", "relax", "CONTCAR"))
    p.add_argument("--eps", type=float, nargs="*")
    p.set_defaults(func=cmd_strain100)
    for nm, fn in (("dielectric", cmd_dielectric), ("phonrelax", cmd_phonrelax)):
        p = sub.add_parser(nm)
        p.add_argument("--unit", default=os.path.join(HERE, "01_unitcell", "relax", "CONTCAR"))
        p.set_defaults(func=fn)
    sub.add_parser("locpot").set_defaults(func=cmd_locpot)
    sub.add_parser("nebtight").set_defaults(func=cmd_nebtight)
    p = sub.add_parser("strain_super100")
    p.add_argument("--eps", type=float, nargs="+")
    p.set_defaults(func=cmd_strain_super100)
    p = sub.add_parser("strain_super")
    p.add_argument("--eps", type=float, nargs="+")
    a = ap.parse_args()
    if hasattr(a, "func"):
        return a.func(a)
    if a.cmd == "strain_super":
        return cmd_strain_super(a)
    if a.cmd == "strain_delta":
        return cmd_strain_delta(a)
    if a.cmd == "strain":
        return cmd_strain(a)
    if a.cmd == "slabvac":
        return cmd_slabvac(a)
    {"unitcell": cmd_unitcell, "supercell": cmd_supercell, "refs": cmd_refs, "delta": cmd_delta, "bandedges": cmd_bandedges, "slab": cmd_slab}[a.cmd](a)


if __name__ == "__main__":
    main()
