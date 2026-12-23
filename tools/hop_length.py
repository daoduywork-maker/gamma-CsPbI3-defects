"""Does the hop length (I-I site distance in the strained perfect cell) predict the intrinsic barrier?
Intrinsic barrier Ea_int = E_TS - (E_i + E_j)/2 for (001)/(100) from vasp/06_strain/hop_analysis.txt (section B),
for (010) from the NEB image energies (NOTES 21-24 Dec). Output: vasp/06_strain/hop_length.txt"""
import re, numpy as np
from pathlib import Path
from ase.io import read
R = Path(__file__).resolve().parents[1]; V = R / "vasp"
END = {"S2": 114, "S1": 84, "S4": 65, "S5": 79, "S6": 68}; START = 74
FOL = {("001", e): ("eps%+.1f" % e) for e in (-2.0, -1.0, 0.0, 1.0, 2.0)}
FOL.update({("100", e): ("p100_eps%+.1f" % e) for e in (-2.0, -1.0, 1.0, 2.0)})
FOL.update({("010", e): ("p010_eps%+.1f" % e) for e in (-2.0, -1.0, 1.0, 2.0)})
rows = []
for l in open(V / "06_strain/hop_analysis.txt"):
    m = re.match(r"^(001|100)\s+([+-]\d+)\s+(S\d)\s+([\d.]+)", l)
    if m: rows.append((m[1], float(m[2]), m[3], float(m[4])))
# (010): E_TS and end energies (8d start, 8d end for S1/S6, 4c end for S2/S4/S5)
E8 = {-2: -485.75427, -1: -485.96011, 1: -485.79834, 2: -485.43295}
E4 = {-2: -485.73774, -1: -485.95144, 1: -485.80917, 2: -485.45748}
TS = {(-2, "S2"): -485.42065, (-1, "S2"): -485.62785, (1, "S2"): -485.48300, (2, "S2"): -485.13935,
      (-2, "S1"): -485.39299, (-1, "S1"): -485.61257, (1, "S1"): -485.46209, (2, "S1"): -485.09974,
      (-2, "S4"): -485.35992, (-1, "S4"): -485.60332, (-1, "S5"): -485.60408, (-1, "S6"): -485.48138}
for (e, h), t in TS.items():
    end = E8[e] if h in ("S1", "S6") else E4[e]
    rows.append(("010", float(e), h, t - (E8[e] + end) / 2))
rows.append(("001", 0.0, "S6", 0.434)) if False else None
def dist(fol, j):
    at = read(V / "08_fnv" / fol / "perfect" / "CONTCAR", format="vasp")
    return at.get_distance(START, j, mic=True)
data = []
for pl, e, h, ea in rows:
    fol = FOL.get((pl, e)) or FOL[("001", 0.0)]
    data.append((pl, e, h, ea, dist(fol, END[h])))
out = ["# plane eps hop  Ea_int(eV)  d_site(A)"] + ["%s %+4.1f %s  %.4f  %.3f" % r for r in data]
out.append("")
D = np.array([(r[3], r[4]) for r in data])
out.append("Pearson r(Ea_int, d) pooled (n=%d): %+.2f" % (len(D), np.corrcoef(D.T)[0, 1]))
for h in ("S1", "S2", "S4", "S5"):
    s = np.array([(r[3], r[4]) for r in data if r[2] == h])
    if len(s) > 2:
        k = np.polyfit(s[:, 1], s[:, 0], 1)[0]
        out.append("%s  n=%2d  r = %+.2f   slope %+.3f eV/A   d range %.3f-%.3f A" % (h, len(s), np.corrcoef(s.T)[0, 1], k, s[:, 1].min(), s[:, 1].max()))
txt = "\n".join(out); print(txt); (V / "06_strain/hop_length.txt").write_text(txt + "\n")
