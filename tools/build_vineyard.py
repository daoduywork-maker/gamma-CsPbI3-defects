"""Vineyard prefactors of the unstrained V_I+ hops, moving-ion approximation (as Smolders et al. 2024), 24 Dec.

nu* = (nu1 nu2 nu3 at the minimum) / (nu1 nu2 at the saddle, imaginary mode left out), from the 3x3 Hessian of
the hopping iodine only (all other atoms fixed). One VASP run per structure: IBRION = 5, NFREE = 2 (central
differences, +-0.015 A), Selective dynamics with only the hopping atom free, ISYM = 0, EDIFF 1e-7.
Structures from the converged unstrained NEBs (vasp/04_bulk_neb/q+1/<hop>): image 00 (start minimum), the
highest image (saddle) and, for the 4c-8d hops, image 05 (end minimum, needed for the reverse rate).
S3 and L3 are left out (they change D by < 5 %); S6 is included for the (010) film normal.
Output: vasp/16_vineyard/<hop>_{min00,saddle,min05}/ and vasp/16_vineyard/dirs.txt (one line).
"""
import os, re
import numpy as np
from ase.io import read
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = os.path.join(R, "vasp")
NEB = os.path.join(V, "04_bulk_neb", "q+1"); OUT = os.path.join(V, "16_vineyard")
INCAR = """SYSTEM = Vineyard {name}: Hessian of the hopping I (atom {k}) only, V_I+
GGA      = PS
PREC     = Accurate
ENCUT    = 500
LASPH    = .TRUE.
LREAL    = Auto
ALGO     = Normal
NELM     = 200
EDIFF    = 1E-7            ! tighter than the NEBs (1E-6) for finite-difference forces
ISMEAR   = 0
SIGMA    = 0.01
LWAVE    = .FALSE.
LCHARG   = .FALSE.
NELECT   = 1400
IBRION   = 5               ! finite differences
NFREE    = 2               ! central differences
POTIM    = 0.015           ! displacement (A)
NSW      = 1
ISYM     = 0
NCORE    = 10
KPAR     = 4               ! one k-point group per node (4 nodes)
"""
def write(path, at, k):
    """POSCAR with Selective dynamics: only atom k (0-based) free; positions only."""
    sym = at.get_chemical_symbols(); species = list(dict.fromkeys(sym))
    counts = [sym.count(s) for s in species]
    lines = ["Vineyard", "1.0"] + ["  %.10f %.10f %.10f" % tuple(v) for v in at.cell.array]
    lines += ["  " + " ".join(species), "  " + " ".join(str(c) for c in counts), "Selective dynamics", "Direct"]
    order = [i for s in species for i in range(len(sym)) if sym[i] == s]
    assert order == list(range(len(sym))), "atoms not grouped by species"
    for i, f in enumerate(at.get_scaled_positions()):
        flag = "T T T" if i == k else "F F F"
        lines.append("  %.10f %.10f %.10f %s" % (f[0], f[1], f[2], flag))
    open(path, "w").write("\n".join(lines) + "\n")
dirs = []
for h in ("S2", "S1", "S4", "S5", "S6"):
    hd = os.path.join(NEB, h)
    k = int(re.search(r"Hopping iodine: atom (\d+)", open(os.path.join(hd, "report.txt")).read())[1]) - 1
    E = {l.split()[0]: float(l.split()[1]) for l in open(os.path.join(hd, "neb_data.txt")) if l[:1].isdigit()}
    top = max((i for i in E if i not in ("00", "05")), key=lambda i: E[i])
    jobs = {"min00": os.path.join(hd, "00", "POSCAR"), "saddle": os.path.join(hd, top, "CONTCAR")}
    if h in ("S2", "S4", "S5"):
        jobs["min05"] = os.path.join(hd, "05", "POSCAR")
    for tag, src in jobs.items():
        at = read(src, format="vasp")
        d = os.path.join(OUT, "%s_%s" % (h, tag)); os.makedirs(d, exist_ok=True)
        write(os.path.join(d, "POSCAR"), at, k)
        open(os.path.join(d, "INCAR"), "w").write(INCAR.format(name="%s %s" % (h, tag), k=k + 1))
        open(os.path.join(d, "KPOINTS"), "w").write(open(os.path.join(hd, "KPOINTS")).read())
        dirs.append(os.path.relpath(d, V))
        print("%-12s from %-22s hopping atom %d (%s), %d atoms" % (os.path.basename(d), os.path.relpath(src, NEB), k + 1, at[k].symbol, len(at)))
open(os.path.join(OUT, "dirs.txt"), "w").write(" ".join(dirs) + "\n")
print(len(dirs), "runs")
