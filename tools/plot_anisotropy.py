#!/usr/bin/env python3
"""Headline figure: iodine-vacancy diffusivity of gamma-CsPbI3 against biaxial strain on (001) and (100).
(a) in-plane anisotropy D_bb/D_aa, (b) the three diagonal components on the (100) plane, (c) on the (001) plane.
Reads vasp/06_strain/neb/diffusion_tensor_strain.txt and vasp/06_strain/p100/neb/diffusion_tensor_p100.txt.
Output: assets/anisotropy_strain.png (unified style: Inter or DejaVu Sans 9 pt, purple/orange/black/grey)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
FONT = "Inter" if any(f.name == "Inter" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "font.size": 9, "axes.linewidth": 0.6,
                     "xtick.direction": "in", "ytick.direction": "in"})
CM = 1 / 2.54
TXT, MUT, OR, PU = "#0B0B0B", "#52514E", "#D85A30", "#7F77DD"

def load(path):
    out = {}
    for l in open(path):
        if l.startswith("#") or not l.strip():
            continue
        p = l.split(); out[float(p[0])] = [float(x) * 1e9 for x in p[1:4]]   # 1e-9 cm^2/s
    return dict(sorted(out.items()))
c001 = load("vasp/06_strain/neb/diffusion_tensor_strain.txt")
c100 = load("vasp/06_strain/p100/neb/diffusion_tensor_p100.txt")
fig, axs = plt.subplots(1, 3, figsize=(17 * CM, 5.6 * CM), gridspec_kw={"wspace": 0.38})
ax = axs[0]
for d, col, mk, ls, lab in ((c100, PU, "o", "-", "(100) strain"), (c001, OR, "s", "--", "(001) strain")):
    e = list(d); r = [v[1] / v[0] for v in d.values()]
    ax.plot(e, r, ls, color=col, marker=mk, ms=4, lw=1.2, mfc=col if mk == "o" else "white", label=lab)
ax.axhline(1, color=MUT, lw=0.6, ls=":")
ax.set_yscale("log"); ax.set_ylim(0.08, 2)
ax.set_yticks([0.1, 0.2, 0.5, 1, 2]); ax.set_yticklabels(["0.1", "0.2", "0.5", "1", "2"])
ax.set_ylabel(r"$D_{bb}/D_{aa}$"); ax.legend(frameon=False, fontsize=7.5, loc="lower left")
for ax, d, title in ((axs[1], c100, "(100) strain"), (axs[2], c001, "(001) strain")):
    e = list(d)
    for k, col, mk, lab in ((0, PU, "o", r"$D_{aa}$"), (1, OR, "s", r"$D_{bb}$"), (2, TXT, "^", r"$D_{cc}$")):
        ax.plot(e, [v[k] for v in d.values()], "-", color=col, marker=mk, ms=4, lw=1.2, label=lab)
    ax.set_yscale("log"); ax.set_ylim(1.5, 30)
    ax.set_yticks([2, 5, 10, 20]); ax.set_yticklabels(["2", "5", "10", "20"])
    ax.set_title(title, fontsize=9, color=TXT, pad=3)
    ax.set_ylabel(r"$D$ (10$^{-9}$ cm$^2$/s)")
axs[1].legend(frameon=False, fontsize=7.5, loc="upper left")
for ax, l in zip(axs, "abc"):
    ax.set_xlabel("Biaxial strain (%)"); ax.set_xticks([-2, -1, 0, 1, 2])
    ax.set_xticklabels(["−2", "−1", "0", "+1", "+2"])
    ax.text(-0.25, 1.02, "(%s)" % l, transform=ax.transAxes, fontsize=9, color=TXT, fontweight="bold")
fig.subplots_adjust(left=0.08, right=0.99, top=0.9, bottom=0.2)
fig.savefig("assets/anisotropy_strain.png", dpi=500, facecolor="white")
print("assets/anisotropy_strain.png")
