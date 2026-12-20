"""Test C (19 Dec): round-2a VASP MLFF (refit) against the DFT NEB images.

Input: vasp/14_mltest/ (ml_energies.txt, dft_energies.txt, */ml_forces.txt, */dft_forces.txt).
End-point DFT energies (no OSZICAR in the NEB folders) from neb_data.txt (0 %) and from the relaxed
vacancy supercells (+-2 %, NOTES 8-9 Dec). Energies along each path relative to image 00.
Output: vasp/14_mltest/compare.txt
"""
import numpy as np, sys
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "ml"   # "ml" = VASP MLFF, "mace" = MACE
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "vasp"
T = V / "14_mltest"
ml = {l.split()[0]: float(l.split()[1]) for l in open(T / f"{PREFIX}_energies.txt")}
dft = {}
for l in open(T / "dft_energies.txt"):
    n, i, e = l.split()
    if e != "NA":
        dft[f"{n}_{i}"] = float(e)
# end points
for h in ("S1", "S2", "S3", "S4", "S5", "S6", "L3"):
    for l in open(V / f"04_bulk_neb/q+1/{h}/neb_data.txt"):
        p = l.split()
        if p and p[0] in ("00", "05"):
            dft[f"p0_{h}_{p[0]}"] = float(p[1])
SITE = {"c-2.0": (-485.61551, -485.60670), "c+2.0": (-485.35099, -485.33069),     # (001): 8d, 4c
        "a-2.0": (-485.73337, -485.75293), "a+2.0": (-485.60485, -485.55745)}     # (100): 8d, 4c
for k, (e8, e4) in SITE.items():
    for h in ("S1", "S2", "S4", "S5"):
        dft.setdefault(f"{k}_{h}_00", e8)                         # every hop starts on 8d (site 74)
        dft.setdefault(f"{k}_{h}_05", e8 if h == "S1" else e4)    # S1 ends on 8d, S2/S4/S5 on 4c
def forces(p):
    a = np.loadtxt(p, max_rows=159)
    return a[:, 3:6]
paths = sorted({k.rsplit("_", 1)[0] for k in ml})
rows = ["# path     Ea_DFT  Ea_ML  dEa(meV)  dE_end DFT/ML (meV)  RMS dE along path (meV)  saddle F RMSE / max |dF| (eV/A)  path F RMSE"]
dEa, rmsF = [], []
for p in paths:
    imgs = [f"{p}_{i:02d}" for i in range(6)]
    if not all(i in dft and i in ml for i in imgs):
        rows.append(f"{p}: missing data"); continue
    d = np.array([dft[i] for i in imgs]); m = np.array([ml[i] for i in imgs])
    d -= d[0]; m -= m[0]
    top = int(np.argmax(d[1:5])) + 1
    fe = []
    for i in imgs[1:5]:
        a, b = T / i.split("/")[-1] / "dft_forces.txt", T / i / f"{PREFIX}_forces.txt"
        if a.exists() and b.exists():
            fe.append(forces(b) - forces(a))
    fs = fe[top - 1] if len(fe) == 4 else None
    allf = np.concatenate(fe) if fe else None
    dEa.append(1000 * (m.max() - d.max()))
    if allf is not None: rmsF.append(np.sqrt((allf ** 2).mean()))
    rows.append(f"{p:9s}  {d.max():.3f}  {m.max():.3f}  {1000*(m.max()-d.max()):+6.1f}   {1000*d[5]:+6.1f} / {1000*m[5]:+6.1f}"
                f"        {1000*np.sqrt(((m-d)**2).mean()):5.1f}"
                + (f"          {np.sqrt((fs**2).mean()):.3f} / {np.abs(fs).max():.3f}" if fs is not None else "          -")
                + (f"      {np.sqrt((allf**2).mean()):.3f}" if allf is not None else ""))
dEa = np.array(dEa)
rows += ["", f"barrier error (ML - DFT): mean {dEa.mean():+.1f} meV, mean |.| {np.abs(dEa).mean():.1f} meV, max |.| {np.abs(dEa).max():.1f} meV, n = {len(dEa)}",
         f"force RMSE over images 01-04: mean {np.mean(rmsF):.3f} eV/A (per path {min(rmsF):.3f}-{max(rmsF):.3f})"]
txt = "\n".join(rows); print(txt); (T / f"compare_{PREFIX}.txt").write_text(txt + "\n")
