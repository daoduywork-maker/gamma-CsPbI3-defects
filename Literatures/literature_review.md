# Literature review: the three papers that define the project

Read 8 October 2026: paper A with its Supporting Information, paper B, and paper C with its Supporting Information. Numbers are as reported, or read from the papers' figures where marked "about". Interpretations that are ours, not the authors', are marked **(our reading)**.

**Our setup, for comparison**

| Item | Ours |
|---|---|
| Material and phase | γ-CsPbI₃, orthorhombic (Pnma, Pbnm setting, c the long axis) |
| Code | Quantum ESPRESSO |
| Functional | PBEsol, no dispersion correction, no spin-orbit coupling |
| Cutoff | 60 Ry (480 Ry density) |
| Relaxed cell | a = 8.362, b = 8.961, c = 12.350 Å |
| Defect supercell | 2×2×2, 160 atoms (159 with a vacancy), k-mesh 2×2×2 |
| Force limit | Largest component 0.010 eV/Å |
| Defects so far | Iodine vacancy on apical (4c) and equatorial (8d) sites, charge +1 and neutral |

Site names: the papers use the crystallographic labels. **I(4c) = apical** (in the CsI layers, linking octahedra along c). **I(8d) = equatorial** (in the PbI₂ layers). Biega and Leppert, working on the cubic phase, say **axial** for the apical position.

---

## Paper A. Ion migration in bulk γ-CsPbI₃

A. N. Arber, Vikram, F. C. Mocanu and M. S. Islam (University of Oxford), *Ion Migration and Dopant Effects in the Gamma-CsPbI₃ Perovskite Photovoltaic Material: Atomistic Insights through Ab Initio and Machine Learning Methods*, Chem. Mater. 37, 4416 (2025). DOI: 10.1021/acs.chemmater.5c00503

### Method

| Question | Answer |
|---|---|
| Code and functional | VASP, PAW, PBEsol, 500 eV |
| Dispersion, spin-orbit coupling | Neither mentioned. Their band gap of 1.60 eV (experiment 1.72) fits a calculation without spin-orbit coupling |
| Spin | Spin-polarised in every calculation, "to ensure that any effects due to unpaired electrons, notably in the defect structures, were captured" |
| k-points | "k-point spacing of 0.2/2π Å⁻¹", written ambiguously |
| Force limit | 0.01 eV/Å |
| Defect cell | 2×2×2 supercell, 159 atoms with one iodine vacancy. No finite-size correction; they argue the cell is large enough |
| Lattice (their labels swapped to ours) | a = 8.68, b = 8.71, c = 12.44 Å; experiment 8.58, 8.86, 12.47 Å |
| Defects | I vacancy (three paths), Cs and Pb vacancies, Schottky and Frenkel energies, B-site dopants |
| NEB | Climbing image. About 9 to 11 images, judging by the points in Fig. S1 |
| Reported barrier | **Average of forward and backward** barriers (SI, Fig. S1 caption) |
| Machine-learned potential | MACE. About 4,000 structures, all 2×2×2 supercells: 238 NEB images, about 3,600 from ab initio MD (NPT and NVT, 300 to 600 K), some MD snapshots, plus Sn-doped sets. Errors 0.50 meV per atom, 1.06 meV/Å |
| MD | LAMMPS, 960-atom cells, 1% iodine vacancies placed at random, about 80 ns, 300 to 500 K |

### Charge state: not stated

Neither the main text nor the SI says which charge the defect cells carry.

- For +1: the vacancy is written V_I• (Kröger–Vink, one positive charge); the Schottky and Frenkel equations are written as balanced charged defects.
- For neutral cells **(our reading)**: the remark about unpaired electrons fits the neutral vacancy, which has one; the +1 vacancy has none. No total charge, background or correction is mentioned.

To settle it: compare our +1 and neutral results with their numbers, or ask the corresponding author (S. Islam).

### Hops and barriers

| Path (their name) | Our name | Barrier |
|---|---|---|
| I8d to I8d | equatorial to equatorial | 0.34 eV |
| I8d to I4c | equatorial to apical | 0.35 eV (average; forward and backward differ by about 0.03 eV) |
| I4c to I4c | apical to apical, the long jump | about 0.77 eV |
| Cs vacancy | | about 0.75 eV |
| Pb vacancy | | about 1.6 eV |
| From the MACE MD (Arrhenius) | | 0.42 eV pristine, 0.43 eV with 3% Sn |

- One barrier per type of path. They do not separate the symmetry-distinct variants within each type (our set: 6 short and 4 long hops, see the README).
- The paths are slightly curved, bowing away from the Pb atom.
- Dopants change the 8d-to-8d barrier only between 0.24 eV (Zn) and 0.44 eV (Cd).
- Schottky defect 0.18 eV per defect, iodine Frenkel 0.58 eV per defect.

### Site energies

From Fig. S1: the end of the 8d-to-4c path lies about 0.03 eV above its start. So **a vacancy on the apical (4c) site is about 0.03 eV higher than on the equatorial (8d) site.**

### Relaxed cell: anomalously square **(our reading)**

Their relaxed cell is nearly square in the ab plane, unlike experiment and every other 0 K relaxation we found (compared 16 October 2026). Even the experiment they compare against in their own Table 1 (Sutton 2018: 8.86 and 8.58 Å) is clearly rectangular.

| Source | Functional | Long in-plane (Å) | Short in-plane (Å) | c (Å) | In-plane difference |
|---|---|---|---|---|---|
| Experiment, 293 K (Sutton 2018) | | 8.856 | 8.577 | 12.472 | 0.28 Å (3.3%) |
| Experiment, thin film (Zhao 2018, via Zhang 2025) | | 8.82 | 8.65 | 12.52 | 0.17 Å (2.0%) |
| Kaczkowski 2021 | LDA | 8.939 | 7.947 | 12.217 | 0.99 Å (12.5%) |
| Marronnier 2018 (via Kaczkowski) | LDA | 8.959 | 7.928 | 12.224 | 1.03 Å (13.0%) |
| **Ours** | **PBEsol** | 8.961 | 8.362 | 12.350 | **0.60 Å (7.2%)** |
| Seidu 2021 (2×2×2 cell in a rotated setting, converted by us) | PBEsol | 8.94 | 8.31 | 12.35 | 0.63 Å (7.6%) |
| Zhang 2025 | PBEsol | 8.96 | 8.39 | 12.37 | 0.57 Å (6.8%) |
| Zhang 2025 | **HSE06** | 9.03 | 8.40 | 12.59 | 0.63 Å (7.5%) |
| Kaczkowski 2021 | SCAN | 9.018 | 8.522 | 12.520 | 0.50 Å (5.8%) |
| Huang 2018 (via Kaczkowski) | PBE | 9.13 | 8.66 | 12.64 | 0.47 Å (5.4%) |
| Kaczkowski 2021 | PBE | 9.095 | 8.731 | 12.638 | 0.36 Å (4.2%) |
| Zhang 2025 | PBE | 9.11 | 8.73 | 12.68 | 0.38 Å (4.4%) |
| **Paper A** | **PBEsol** | 8.71 | 8.68 | 12.44 | **0.03 Å (0.3%)** |

- Every 0 K relaxation gives a rectangular cell, ordered by how tightly the functional binds: LDA > PBEsol > SCAN > PBE. Smaller volume, stronger octahedral tilt, more rectangular cell.
- Our cell matches two independent PBEsol cells, Seidu's and Zhang's, to within 0.05 Å.
- A hybrid functional (HSE06, Zhang 2025) is just as rectangular (7.5%), so the rectangular cell is not an artefact of semilocal DFT.
- Paper A's cell fits no functional. Possible causes: a constrained cell shape, a start from a less-tilted structure, or a relaxation stopped in a shallow minimum (the cell is very soft against exchanging a and b). The paper does not say.
- One single-crystal measurement at 295 K (listed by Kaczkowski) reports a nearly square cell (8.858 and 8.864 Å), but that is a thermally averaged, possibly twinned structure, not a 0 K minimum.
- Consequence: the 4c/8d difference comes from the octahedral tilt, so a less-tilted cell can give a different site energy. Paper A's +0.03 eV may not be a clean benchmark for our site energies.

Sources: Kaczkowski and Płowaś-Korus, J. Phys. Chem. Lett. 12, 6613 (2021), `Lattice_functionals-Kaczkowski2021.pdf`; Seidu et al., J. Chem. Phys. 154, 074712 (2021), arXiv 2011.04269; Zhang et al., Appl. Surf. Sci. 679, 161235 (2025), Table S1 of `Strain_defects-Zhang2025_SI.docx`.

### Overlap with us

| Question | Answer |
|---|---|
| Surfaces or slabs | None |
| Same as our bulk stage? | Largely yes: same material, functional, supercell and defect |
| Open questions in their conclusions | Doping strategies; nothing on surfaces |

**Summary:** the bulk iodine-vacancy barriers in γ-CsPbI₃ are published (0.34 to 0.35 eV for the edge hops). Our bulk stage becomes a validation, plus the symmetry-distinct variants of every hop type.

**Discrepancy to keep in mind:** their cell is less distorted in plane than experiment (8.68 against 8.71 Å); ours is more distorted (8.36 against 8.96 Å). The a/b distortion is very soft in our calculation (1.9 meV per cell over the whole tight relaxation), so different codes and settings can land at different points. This may affect the equatorial hops and needs discussing in a paper.

---

## Paper B. Halogen vacancy migration at CsPbBr₃ surfaces

R.-I. Biega and L. Leppert (Bayreuth and Twente), *Halogen vacancy migration at surfaces of CsPbBr₃ perovskites: insights from density functional theory*, J. Phys.: Energy 3, 034017 (2021). DOI: 10.1088/2515-7655/ac10fe

### Method

| Question | Answer |
|---|---|
| Code and functional | VASP, PAW, PBEsol, 300 eV |
| Phase | **Cubic** CsPbBr₃ (no octahedral tilting), a = 5.86 Å |
| k-points | 4×4×4 bulk, 4×4×1 slab |
| Force limit | 0.05 eV/Å |
| Cell | Volume and shape fixed |
| Charge state | Not stated |
| NEB | Climbing image, **3 images**. Barrier = saddle minus initial state |

### Slab setup

| Question | Answer |
|---|---|
| Size | 2 × 1 × 6 cubic cells: 11.7 × 5.9 Å in plane, 6 layers |
| Terminations | A = PbBr₂, B = CsBr |
| Fixed layers | Bottom 3 fixed, top 3 mobile (also a test with 4 mobile) |
| Vacuum | 30 Å |
| Checks | Surface energy within 25 meV against slab thickness |
| Known artefacts | The authors call the 2 × 1 cell "asymmetric": it causes a 20% compression of surface axial bonds, much less in 2 × 2 |

### What "axial-to-axial" is

A jump between **two neighbouring axial sites in the same layer, about 5.9 Å apart**: not along an octahedron edge. It is the equivalent of paper A's 4c-to-4c long jump. The short edge hops, the easiest paths in the bulk, were **not computed at the surface**.

### Results

Vacancy preference for the surface (binding energy, bulk minus slab formation energy, axial vacancy):

| Layer | A (PbBr₂) | B (CsBr) |
|---|---|---|
| 1 | 0.42 eV | 0.23 eV |
| 2 | 0.22 eV | 0.23 eV |
| 3 | 0.05 eV | 0.02 eV |

Axial-to-axial barriers:

| Where | 2×1 cell, 3 mobile layers | 2×1 cell, 4 mobile layers | 2×2 cell |
|---|---|---|---|
| Bulk | 0.65 eV | | 0.48 eV |
| Layer 1 | 0.40 (A), 0.31 (B) | 0.38 (A) | 0.28 |
| Layer 2 | 0.29 (A), 0.30 (B) | 0.26 (A) | 0.20 |
| Layer 3 | 0.30 (A) | 0.27 (A) | 0.26 |
| Layer 4 | | 0.29 (A) | |

- At the surface the path curves strongly (deviation 1.24 Å at A, against 0.13 Å in the bulk).
- Lower barriers go with compressed axial Pb–Br bonds.
- A NaCl monolayer on the surface raises the barrier to 0.57 eV; NaBr to 0.48 eV.

### Weakness

**The barriers never return to the bulk value with depth** (0.29 eV in layer 4 against 0.65 eV in the bulk). The authors note that the fixed bottom layers may affect the barriers and that "bulk-like barriers deeper into the surface would likely require structural models with more surface layers". How much of the "halving" is a surface effect and how much comes from a thin, partly frozen slab with a small cross-section is therefore open.

**Summary:** the template for our slab study, but for the long jump only, in the cubic bromide, in a slab too thin to show recovery to the bulk.

---

## Paper C. Defect formation energies versus depth

B. Ahmad, M. S. R. Limon and Z. Ahmad (Texas Tech), *Modulation of point defect properties near surfaces in metal halide perovskites*, arXiv 2407.02249 (2024); Phys. Rev. Materials 8, 125402 (2024)

### Method

| Question | Answer |
|---|---|
| Code and functional | Quantum ESPRESSO, PBE + D3 dispersion |
| Pseudopotentials, cutoff | Norm-conserving (PseudoDojo), 75 Ry / 300 Ry |
| k-points | 2×2×2 bulk, 3×3×1 slab |
| Convergence | Energy 10⁻⁴ Ry, forces 10⁻³ Ry/Bohr (0.026 eV/Å) |
| Lattice | Their Table S2 lists the experimental values (8.856, 8.576, 12.472 Å, matching Sutton et al. to the third decimal). Whether the cell was relaxed with their functional is not stated |
| Bulk defect cell | 80 atoms (2×2×1) |
| Defects | I vacancy and I interstitial, charge +1, 0, −1 |
| Charge correction | Freysoldt scheme (sxdefectalign in bulk, sxdefectalign2d in the slab), dielectric constant 18 for CsPbI₃. Bulk correction for the +1 vacancy 0.02 eV |
| Chemical potential | Pb-rich, PbI₂-excess limit only; secondary phases CsI and PbI₂ |

### Slab setup

| Question | Answer |
|---|---|
| Thickness | 17 layers, alternating PbI₂ and CsI, about 25 Å |
| Termination | Apparently PbI₂ on both faces (shown for MAPbI₃; not stated for CsPbI₃) |
| Vacuum | 10 Å on each side, dipole correction |
| In-plane size, fixed layers | Not stated |
| Which iodine | Always in a PbI₂ layer: **equatorial (8d) only** |
| Depths | 4 layers, about 3 to 22 Å |

### Results for CsPbI₃ (formation energy at the valence band edge, read from Fig. 6)

| Defect | Bulk | Top layer | Deep slab layers (plateau) | Plateau minus bulk |
|---|---|---|---|---|
| Vacancy, +1 | about −0.13 eV | −0.20 eV | about −0.37 eV | about −0.24 eV |
| Vacancy, 0 | about 1.23 eV | about 1.33 eV | about 1.35 eV | about +0.11 eV |
| Vacancy, −1 | about 2.53 eV | about 2.67 eV | about 2.88 eV | about +0.35 eV |

- Surface-to-bulk differences in CsPbI₃: 0.07 eV for the +1 vacancy up to 0.27 eV for the −1 interstitial.
- Decay length for the +1 vacancy in CsPbI₃: 0.06 Å, i.e. only the top layer is affected. The longest is 3.75 Å (+1 interstitial).
- The −1 vacancy pulls two Pb atoms to 3.56 Å in the bulk, but not in the slab (5.87 Å): a different structure.
- The +1 interstitial bonds to Cs in the bulk but only to Pb near the surface.
- Charge transition levels of the vacancy shift by about 0.1 eV between surface and depth.

### Weakness: the slab interior does not match the bulk

The deep layers reach a flat plateau, so the surface influence has died out and 17 layers is thick enough. But the plateau differs from the separate bulk calculation by 0.05 to 0.66 eV across defects (the authors' own range). The authors attribute it to different bond lengths and bonding environments, and possibly the charge corrections.

**(Our reading)** The offset changes sign with the charge and is smallest for the neutral vacancy: −0.24, +0.11 and +0.35 eV for +1, 0 and −1. That pattern points mainly to how charged defects are referenced in the two calculations (band-edge alignment between slab and bulk, 3D against 2D charge correction), which shifts +1 and −1 in opposite directions and leaves the neutral one untouched. The remaining ~0.1 eV seen even for the neutral vacancy would come from structural differences, such as an 80-atom bulk cell against a 17-layer slab, and a loose force limit. The lattice choice is not a likely cause: whichever lattice they used, it was presumably the same for bulk and slab, so it affects both equally.

**Summary:** the static picture for our material, but equatorial sites only, one termination, no barriers, and a slab that does not reproduce its own bulk reference.

---

## What the three papers leave open

1. **Barriers versus depth in γ-CsPbI₃.** Paper A has bulk barriers only; paper C has formation energies only; paper B has barriers for the bromide.
2. **The easy edge hops at a surface.** Paper B computed only the long axial-to-axial jump; paper A had no surface.
3. **Apical sites near the surface.** Paper C removed equatorial iodine only.
4. **Convergence to the bulk.** Neither surface study shows its slab returning to its own bulk values: paper B because the slab is thin and partly frozen, paper C because of a mismatch between the slab and bulk calculations.

### Why the convergence problem is less serious for barriers than for formation energies

A barrier is the energy of the saddle point minus the energy of the start, in the same slab with the same charge.

| Source of error | Affects formation energies | Affects barriers |
|---|---|---|
| Band-edge alignment between slab and bulk | Yes | No: same calculation |
| Charge-correction scheme | Yes | Almost none: same charge at start and saddle |
| Chemical potential | Yes | No |
| Slab too thin or partly frozen | Yes | **Yes** |

So for barriers, the one thing to get right is the slab itself: deep and free enough that the barrier visibly returns to the bulk value. For formation energies (step 8 of the plan) careful alignment and charge corrections are needed as well.

### Correction to an earlier estimate

Earlier we quoted 0.07 to 0.27 eV as the surface preference and up to 30,000-fold enrichment at the surface. The 0.27 eV belongs to the −1 interstitial. For the +1 iodine vacancy paper C finds 0.07 eV, about a 15-fold enrichment at room temperature. The top layer is therefore unlikely to become crowded with vacancies, and the dilute treatment of step 8 should hold.

---

## Decisions for the next run

| Decision | What the papers suggest | Choice |
|---|---|---|
| Hops in the bulk | A: one per type (8d-8d, 8d-4c, 4c-4c) | All distinct 8d-8d, 8d-4c and 4c-4c paths, separated by symmetry, not only by length |
| Labels | A and C use 4c and 8d | 4c / 8d in figures and the paper; apical / equatorial in explanations |
| Charge state | A: not stated; C: all three | +1 first; neutral as a check and to identify paper A's charge state |
| Spin polarisation | A: everywhere | Required for the neutral vacancy (check total magnetisation about 1 μB); optional test on one +1 structure |
| NEB images | A: about 9 to 11; B: 3 | 7 for the first trial, more if the profile is not smooth; climbing image on |
| Reported barrier | A: average of both directions; B: from the initial state | Report both directions; also give the average for comparison with A |
| Validation targets | A | Site energy 4c minus 8d about +0.03 eV; barriers 0.34 (8d-8d) and 0.35 eV (8d-4c, average) |
| Slab in-plane size | B: 2×1 gives artefacts | 2×2 of our cell, the same as the bulk supercell |
| Slab thickness and freedom | B: too thin, bottom frozen | Symmetric slab, all layers free, thick enough to show recovery to the bulk |
| Termination | B: both; C: PbI₂ | CsI first (as planned), PbI₂ later |
| Sites at depth | C: equatorial only | Both 4c and 8d |
| Dispersion, spin-orbit coupling | C: D3; A: neither | Neither, as A. Spin-orbit single-point check later |
| Charge correction | C: Freysoldt 3D and 2D | Needed for step 8 only |
| Interstitial | C: several configurations | Later stage |

**Is our bulk stage already published in paper A?** Largely yes. What is left: the symmetry-distinct variants of every hop type, both charge states with an explicit statement, and serving as the consistent bulk reference for our own slab.

**What is still open after these three papers:** depth-resolved migration barriers in γ-CsPbI₃ for all paths, apical and equatorial, in a slab shown to converge to the bulk.

**Anything that surprised me or that I did not understand:**

## Supervisor's group (J.-B. Liu, Tsinghua)

Read 23 October 2026, with Supporting Information. Methods from these papers shape Parts A and B of the scope.

| Paper | System and method | What it did |
|---|---|---|
| J. Xu, J.-B. Liu, B.-X. Liu, B. Huang, J. Phys. Chem. Lett. 8, 4391 (2017), `Defect_thermodynamics-Xu2017.pdf` | Cs₂AgInBr₆, VASP; relax PBE+SOC, single points HSE06+SOC (Γ-only for defect cells); 160-atom cells; forces 0.02 eV/Å; core-level potential alignment | Stability region against six competing phases (slices at fixed Δμ_Ag); formation energies of all 20 intrinsic defects at six growth points; transition levels; pinned Fermi level; equilibrium defect and carrier concentrations from charge neutrality (Ma & Wei 2011; SI: c = N g exp(−E_f/k_BT), band densities from effective masses) |
| J. Xu, J.-B. Liu, B.-X. Liu, B. Huang, J. Power Sources 412, 689 (2019), `Ion_diffusion-Xu2019.pdf` | Cs₂AgInX₆ (X = Cl, Br), same workflow | CI-NEB for the dominant defects (V_Ag⁻, Ag_i⁺, V_X⁺) plus two minor ones; the lowest of the possible paths reported; vacancy and concerted interstitial mechanisms (two Ag ions move at once, much lower barrier); D = f a² ν exp(−E_a/k_BT), ν = 10¹² Hz; compressive biaxial strain raises the Ag_i barrier (0.15 → 0.24 eV at 0.5%) |
| Y.-Q. Zhou, J. Xu, J.-B. Liu, B.-X. Liu, J. Mater. Chem. A 9, 6955 (2021), `Alloy_defects-Zhou2021.pdf` | CsGe₁₋ₓSnₓI₃, 320-atom cells, HSE06 (mixing tested 0.25–0.45), SOC tested | Antisite defects Ge_I, Sn_I: Kohn–Sham levels aligned on the Cs 1s core level; partial charge densities and COHP explain deep against shallow; band alignment, absorption, effective masses |

**SI numbers (read from the figures)**

| Quantity | PBE+SOC | HSE+SOC | HSE, no SOC |
|---|---|---|---|
| Barrier Ag_i⁺ in Cs₂AgInCl₆ | about 0.145 eV | about 0.165 eV | about 0.165 eV |
| Barrier V_Ag⁻ | about 0.555 eV | about 0.56 eV | about 0.56 eV |
| Barrier V_Cl⁺ | about 0.40 eV | about 0.415 eV | about 0.41 eV |
| Band gap Cs₂AgInCl₆ | 1.06 eV | 2.43 eV | 2.44 eV |
| V_Cl (+/0) relative to the CBM | about 0.03 eV below | about 0.07 eV above | about 0.09 eV above |
| Band gap Cs₂AgInBr₆ | | 1.33 eV | 1.38 eV |
| V_Br (+/0) relative to the CBM | | about 0.01 eV below | about 0.01 eV below |

- Barriers change by at most about 0.02 eV between functionals; SOC on top of HSE changes them by about zero.
- The halogen vacancy stays at the conduction-band edge with every method (shallow donor).
- Zhou 2021 SI: deep or shallow character unchanged by SOC; level positions unchanged when the HSE mixing is raised from 0.25 to 0.32–0.45 to match experimental gaps.
- **(Our reading)** these compounds contain no lead; their gaps change by only 0.01–0.05 eV with SOC. In CsPbI₃, SOC lowers the Pb-6p conduction band by about 1 eV, so SOC must be checked on our own cells before claiming it is negligible.

## Related work

Papers outside A, B and C that the project uses. Notes are short; entries marked **(title and abstract only)** have not been read in full.

| Paper | What it gives us | Where we use it |
|---|---|---|
| N. Xu et al., *Point defects in metal halide perovskites*, Nat. Rev. Mater. (2025) | Review of point defects, their electronic tolerance and their role in instability | Citation for "Why defects matter" **(title and abstract only)** |
| Z. Wylie et al., *Surface iodide defects control the kinetics of the CsPbI₃ perovskite phase transformation*, ACS Energy Lett. 9, 4378 (2024), doi:10.1021/acsenergylett.4c01465 | Experiment: CsI or CdI₂ treatment slows the change to δ-CsPbI₃ about fivefold; X-ray photoelectron spectroscopy ties this to surface iodide; surface iodide vacancies are proposed as nucleation sites for the δ phase | Motivation for the surface focus **(abstract only)** |
| M. Pols, T. Hilpert, I. A. W. Filot, A. C. T. van Duin, S. Calero, S. Tao, *What happens at surfaces and grain boundaries of halide perovskites: insights from reactive molecular dynamics simulations of CsPbI₃*, ACS Appl. Mater. Interfaces (2022), arXiv:2205.10545 | Reactive MD (ReaxFF) of orthorhombic CsPbI₃ slabs, 300–700 K: a cubic-like surface shell about 2 nm thick; iodine vacancies seen moving into and out of the surface, without barriers or rates | Closest earlier work for G2; the 2 nm shell is a guide for how deep the surface effect may reach (H3) |
| J. Zhang, L. Guan, Z. Chen, T. Luo, T. Yin, X. Ren, W. Shi, C. Liu, X. Chen, X. Li, *Strain effects on the structural stability and defect properties of γ-CsPbI₃*, Appl. Surf. Sci. 679, 161235 (2025), `Strain_defects-Zhang2025.pdf` and `_SI.docx` | γ-CsPbI₃, VASP PBEsol (500 eV, 0.01 eV/Å, D3 for NEB; SOC for levels). Relaxed lattice 8.39 / 8.96 / 12.37 Å (PBEsol), also PBE and HSE06, all rectangular (Table S1). V_I is a shallow donor. Two V_I paths, "out-of-plane" (octahedron edge toward the apical site) and "in-plane": barriers about 0.51 and 0.54 eV (Fig. 6c), 7 NEB images. **(Our reading)** the out-of-plane profile ends about 15 meV below its start, i.e. the apical site slightly lower if the path runs 8d to 4c, as for our neutral vacancy; charge state of the NEB and defect supercell size not stated. Main topic: biaxial strain | Lattice comparison (third independent PBEsol cell, plus HSE); second γ-CsPbI₃ hint on the 4c/8d site energy; barrier context (0.5 eV vs paper A's 0.34 eV) |
| T. J. A. M. Smolders, R. A. De Souza, A. B. Walker, M. J. Wolf, *Diffusivity tensors of Br and Cs vacancies in biaxially strained perovskite CsPbBr₃*, Chem. Mater. (2024) | Direction-resolved vacancy diffusivity in bulk CsPbBr₃ under strain | Method reference for the deferred diffusion-tensor (kinetic Monte Carlo) add-on **(title only)** |

## Novelty check (October 2026)

- **Keyword search** for depth-resolved vacancy migration at CsPbI₃ and halide perovskite surfaces. Closest hits: Pols 2022 (above); CsI-terminated (100) surfaces of cubic and tetragonal CsPbI₃, formation energies only (arXiv:2309.04870); surface stability of orthorhombic CsPbI₃, no migration (Li et al., arXiv:2411.01599); machine-learned force field for bulk CsPbI₃ only (Tyagi et al., arXiv:2409.16051); bulk orthorhombic CsPbBr₃ NEB only (Miskin et al., PCCP 2025).
- **Cited-by check** of papers A (11 citing works), B (about 28) and C (about 13): reviews, devices, other materials, and the Ahmad group's work on battery materials and halide segregation. None computes vacancy barriers against depth in γ-CsPbI₃.
- **Result:** N2 and N3 stand. The Ahmad group (paper C) is the most likely to extend their study to barriers; check their new papers until ours is out.


## Strain, phase stability and strained vacancy diffusion (added 12 Nov 2026)

| Paper | File | Key facts | Relevance |
|---|---|---|---|
| J. A. Steele et al., *Thermal unequilibrium of strained black CsPbI₃ thin films*, Science 365, 679–684 (2019) | `Strain_phase-Steele2019.pdf` | Films quenched from 330 °C while clamped to glass or ITO keep about 1% in-plane tensile strain (cooling from 300 to 100 °C) and stay black; free nanocrystals from the same film turn yellow below 230 °C. Δd⊥ = 1.65%, of which 1.18% is spontaneous strain and 0.47% clamping. SCAN volumes: γ 241, δ 229 Å³ per formula unit, so a clamped γ→δ transformation would need about 3% strain | Target tensile strain for Part C (about 1%) |
| J. A. Steele et al., *Trojans that flip the black phase*, J. Am. Chem. Soc. 143, 10500–10508 (2021) | `Strain_phase-Steele2021.pdf` | Perspective: γ-CsPbI₃ stability is best rationalized by crystal symmetry; dopants that suppress the spontaneous (tilt-driven) strain stabilize the black phase | Tilt as the link between phase stability and vacancy energetics |
| H. K. D. Le et al., *Quantification of strain and its impact on the phase stabilization of all-inorganic cesium lead iodide perovskites*, Matter 6, 2368 (2023) | `Strain_phase-Le2023.pdf` (preprint) | CsPbI₃ nanoplates on mica (lattice mismatch −2.89%): in-plane tension, out-of-plane compression up to −0.42% for thin plates; after one month 56% of thin and 31% of thick plates stayed in the high-T phase; moisture-induced transformation attributed to surface halide vacancies (from MD) | Phase stability against strain; vacancy role in the transformation |
| D.-J. Xue et al., *Regulating strain in perovskite thin films through charge-transport layers*, Nat. Commun. 11, 1514 (2020) | `Strain_CTL-Xue2020.pdf` | CsPbI₂Br: residual tensile strain from annealing raises ion migration; a high-expansion hole-transport layer adds compression (16.4%, 96% retained after 1000 h at 85 °C). DFT, one halide-vacancy path, 64 f.u. cell: 0.547, 0.667, 0.794 eV at +1.5%, 0, −1.5% | Experimental and DFT link between strain and ion migration |
| J. Wu et al., *Strain in perovskite solar cells: origins, impacts and regulation*, Natl. Sci. Rev. 8, nwab047 (2021) | `Strain_review-Wu2021.pdf` | Review; the effect of strain on ion migration "is just beginning" to be studied | Background |
| T. J. A. M. Smolders, R. A. De Souza, A. B. Walker, M. J. Wolf, *Diffusivity tensors of Br and Cs vacancies in biaxially strained perovskite CsPbBr₃*, Chem. Mater. 36, 2334–2345 (2024) | `Diffusion_strain-Smolders2024.pdf` | Pnma CsPbBr₃, SCAN, 600 eV, 320-atom cells (4×4×4 pseudo-cubic); V_Br⁺ and V_Cs⁻; barriers for all nearest-neighbour symmetrically equivalent site pairs (V_Br⁺ 0.23–0.34 eV, V_Cs⁻ 0.69–0.87 eV unstrained); biaxial strain −4% to +4% on all three planes (lowest of Pnma/Pcmn settings); Vineyard prefactors with the moving ion only; master-equation diffusivity tensors. Barriers rise or fall with strain depending on hop and plane, often non-monotonically; Cs-vacancy diffusivity is more strain-sensitive | **Closest precedent for Parts B3 and C**; methods adopted (Vineyard prefactors, master equation) |

**Earlier strain–migration studies cited by Smolders et al.** Guo et al. 2020 (tetragonal MAPbI₃, biaxial and triaxial strain); Xue et al. 2020 (above); Smolders et al., J. Phys. Chem. Lett. 12, 5169 (2021) (CsPbBr₃ under hydrostatic pressure, 3D-to-2D transition of anion-vacancy mobility); Woo et al., Discovery Mater. 2, 8 (2022) (cubic CsPbX₃ under triaxial strain).

**Novelty check (12 Nov 2026).** The hop-resolved strained tensor exists for CsPbBr₃ (Smolders 2024) but not for γ-CsPbI₃; no study combines it with the γ–δ stability, the formation energy against μ and E_F, or a charge-state comparison.


## Machine-learned potentials at finite temperature: free energies, strain and vacancies (added 8 Dec 2026)

Read 8 Dec 2026 (full text). Context: the MLIP extension of paper 1 (anharmonic γ/δ free energy, ΔG_f(T) of V_I⁺, MD diffusion tensor, all against strain).

| Paper | File | Key facts | Relevance |
|---|---|---|---|
| L. Bastonero, G. Joalland, C. Cignarella, L. Monacelli, N. Marzari, *Predicting accurate solid-state thermodynamics is easier than you think*, arXiv:2604.25756v2 (6 Nov 2026; earlier title *Predicting challenging phase transitions with Bayesian active learning*) | `Phase_transition-Bastonero2026.pdf` | Quantum ESPRESSO, **PBEsol**, norm-conserving PseudoDojo, 70/280 Ry. On-the-fly Bayesian sparse Gaussian-process potential (FLARE, ACE B2, 5 Å) inside SSCHA (anharmonic, 4th order for CsPbI₃). Only 256 (α) + 50 (δ) DFT calculations; one model from 172 structures for both phases. Gibbs free energies of **α (cubic) and δ**, variable-cell at P = 0, supercells up to 2560 atoms, 450–650 K (trained at 250–450 K). **T(δ→α) = 612 ± 2 K against 593 K experiment.** δ→α is called reconstructive and first order. α is used as the black-phase proxy for β and γ (tilt dynamics in its anharmonic spectrum, citing the CsSnI₃ case). No strain, no defects | **Benchmark for our unstrained result 1** (same functional). Precedent for anharmonic δ/black free energies, so our novelty is the **strain dependence** (coherent, incoherent, clamped) and an explicit γ/β/α black branch from MD. SSCHA is an alternative to thermodynamic integration that handles imaginary modes (our γ 0% −0.15 THz) |
| D. Kang, S. Lee, Y. Jeon, *Strain-dependent dynamics of interactions of iodine-vacancy pairs in CsPbI₃: a DFT and machine-learning molecular dynamics study*, arXiv:2611.11765v1 (Nov 2026) | `Strain_vacancy-Kang2026.pdf` | QE, **PBE**, PAW, 80/640 Ry, no SOC. Universal **SevenNet-0** without fine-tuning (checked on two migration paths). "Tilted CsPbI₃" from a relaxed 40-atom 2×2×2 cubic cell (not the Pnma γ structure), MD in 8×8×8 (2560 atoms), NVT 350 K, Berendsen, **12 ps per run**, 96 pair configurations per strain. **Neutral** nearest-neighbour V_I pairs. Isotropic and biaxial (ab-plane, c fixed, not relaxed) strain −2 to +2%. Hopping fraction V-shaped in strain; compression favours separation, tension relay hopping; under −2% biaxial, in-plane pairs separate (48%), out-of-plane pairs relay (39%). Static pair interactions repulsive (DFT +0.05 to +0.12 eV). No barriers or diffusivity ("short-time reconfiguration events rather than explicit activation barriers or macroscopic diffusivity") | **Closest to our strain + MLIP + V_I theme; cite and position against it.** Differences: ours is Pnma γ with the free axis relaxed, single **V_I⁺** (the stable charge state), all ten hops with NEB barriers, master-equation tensor, (001) vs (100) planes and the anisotropy switch, a PBEsol model trained for this system and validated against DFT, ns-long MD |
| J. L. Teunissen, T. Braeckevelt, I. Skvortsova, J. Guo, B. Pradhan, E. Debroye, M. B. J. Roeffaers, J. Hofkens, S. Van Aert, S. Bals, S. M. J. Rogge, V. Van Speybroeck, *Additivity of atomic strain fields as a tool to strain-engineering phase-stabilized CsPbI₃ perovskites*, J. Phys. Chem. C 127, 23400–23411 (2023) | `Strain_field-Teunissen2023.pdf` | NequIP trained on CP2K PBE-D3(BJ) AIMD at 800 K; NPT MD at 300 K in 4×4×4 γ supercells. Local strain fields of single and double substitutions (I→F/Cl/Br, Pb→Zn/Sr/Ba) decay exponentially and add up. No vacancies, no δ free energies | Background: MLIP MD of strain in γ-CsPbI₃; strain from substitutions, not substrates |

**Read 8 Dec 2026 (second batch, full text).**

| Paper | File | Key facts | Relevance |
|---|---|---|---|
| T. Braeckevelt, R. Goeminne, S. Vandenhaute, S. Borgmans, T. Verstraelen, J. A. Steele, M. B. J. Roeffaers, J. Hofkens, S. M. J. Rogge, V. Van Speybroeck, *Accurately determining the phase transition temperature of CsPbI₃ via random-phase approximation calculations and phase-transferable machine learning potentials*, Chem. Mater. 34, 8561–8576 (2022) | `Phase_transition-Braeckevelt2022.pdf` | Helmholtz free energy of **γ, δ_Cs and δ_FA**: ground state from RPA+HF (benchmark for many functionals), vibrational part from the vibrational density of states of NVE MD with a phase-transferable MLP (from CP2K data), 100–600 K, up to 8640 atoms. **γ→δ_Cs transition at 500 K** (about 550 K with CP2K), experiment 548–599 K. ΔF(γ−δ) falls about linearly, 2.5 kJ/mol (26 meV/f.u.) per 100 K, so **T_c is very sensitive to ΔE: 4 kJ/mol (41 meV/f.u.) shifts it by about 160 K**; SCAN gives about 320 K, M06-L no transition below 600 K; PBEsol among the better GGAs; SOC changes ΔE by ≤ 0.7 kJ/mol (≤ 30 K). Names strain engineering as a target application. No strain, no defects | **Direct unstrained precedent for result 1 with γ (not α).** Our harmonic slope at 0% is about 18 meV/f.u. per 100 K against their 26. Lesson: an absolute crossing temperature from PBEsol carries ±100 K or more from ΔE alone, so **report the strain-induced shift ΔT_c, which is far less functional-sensitive**, and compare the unstrained value with Braeckevelt (500 K) and Bastonero (612 K) |
| T. Luo, Z. Chen, C. Liu, J. Zhang, T. Yin, M. Zhang, X. Chen, L. Guan, X. Li, *Synergistic effects of strain and chemical environment on defect engineering in γ-CsPbI₃*, Appl. Phys. Lett. 126, 162101 (2025) | `Strain_defects-Luo2025.pdf` | DFT, γ-CsPbI₃, **uniaxial** ([100], [010], [001]) and **volumetric** strain to ±3%; six defects (V_I, V_Pb, V_Cs, I_Cs, I_Pb, …) **all neutral (q = 0)**. E_f(V_I⁰, I-rich) = 2.03 eV unstrained; compression lowers it; tension along [100] raises it monotonically, along [010]/[001] raises it below 1% then lowers it. Correlates E_f with Pb–I–Pb angle and octahedral tilt (more tilt, lower E_f). No biaxial strain, no charged defects, no finite-size correction, no migration | Overlaps paper 1 only loosely. Our V_I is **+1** (the stable charge state for every E_F in the gap), with eFNV and the strained VBM, under **biaxial substrate strain**; we find tension **lowers** E_f(V_I⁺) mainly through the VBM shift, a term that is absent for q = 0. Cite as the neutral, uniaxial counterpart and explain the opposite trend |
| A. A. Cheenady, K. Rajan, *Strain-induced anisotropic ion migration in single-crystal cesium lead halide perovskites*, J. Appl. Phys. 133, 205105 (2023) | `Strain_migration-Cheenady2023.pdf` | Classical MD with the Balestra empirical potential, **cubic** CsPbI₃ and CsPbBr₃, 12 halide vacancies, **700 K**, uniaxial, biaxial and isotropic ±2% strain; NEB with the same potential. Tension raises and compression lowers halide diffusion (biaxial ±2%: log D ±3.8%); under uniaxial and biaxial load **CsPbI₃ migration becomes anisotropic, faster along the tensile axes**; CsPbBr₃ stays isotropic | Earlier claim of strain-induced anisotropy, but in the **cubic** phase with an empirical potential, where anisotropy simply follows the loading axes. Ours: orthorhombic γ, DFT barriers for every hop, (100) strain **reverses the in-plane anisotropy** (D_bb/D_aa 1.26 → 0.36) through tilt-dependent site energies and hop barriers, a symmetry effect absent in the cubic phase. Cite and contrast |

**Still not read:** C. Deger, S. Tan, K. N. Houk, Y. Yang, I. Yavuz, *Lattice strain suppresses point defect formation in halide perovskites*, Nano Res. 15, 5746–5751 (2022); Q. Wu et al., *Vibrational-entropy-driven suppression of deep defects in anharmonic halide perovskites*, Phys. Rev. B 114, 175202 (2026) (abstract only: α-CsPbI₃, MLIP MD, V_I a shallow donor, entropy suppresses Pb–Pb dimer states).

**Novelty check (8 Dec 2026).** Unstrained anharmonic δ/black free energies (Braeckevelt 2022 for γ/δ, Bastonero 2026 for α/δ) and unstrained MLIP V_I diffusion in γ (Arber 2025) exist; strained MLIP vacancy dynamics exist only for neutral pairs in a pseudo-cubic tilted cell over 12 ps (Kang 2026). Not found: strained γ/δ free energies beyond harmonic, V_I⁺ formation free energy against strain, strain-dependent V_I⁺ diffusion tensor in γ from MD. Do not claim the first MLIP free energy of CsPbI₃, the first MLIP study of strain and vacancy hopping, or the first strain-induced anisotropic migration (Cheenady 2023, cubic, empirical potential). Paper 1 headline still stands: a strain-plane-dependent **reversal** of the in-plane anisotropy in γ from DFT barriers.


**Smolders 2024 re-read (14 Dec 2026), Figure 4 (Br-vacancy diffusivity, 300 K).** Strain on the plane that contains the long axis (their a + b, long axis b): the out-of-plane component rises about 100× at +4% while the in-plane components stay flat or fall. Strain on the two short axes (their a + c): all three components move together. Strain on b + c: little change. Their text states only that the out-of-plane component rises with tension for every plane and calls the rest complex, without a mechanism. **The same pattern as our γ-CsPbI₃ result** ((100): out-of-plane D_aa ×7 at +2%, in-plane flat; (001): all components together). Our contribution is therefore not the discovery of the effect but CsPbI₃ (the clamped-film material), the mechanism (S1 and S4 move oppositely, the 4c/8d site preference flips), the charged vacancy with eFNV and E_f, and experimentally relevant strains (±2%). The axis mapping between their setting (b long) and ours (c long) must be checked before writing "the same plane". Decision (14 Dec, Duy): compute the third plane, (010), to match their three panels.

## Comparison with experiment (24 Dec 2026)

**Measured activation energies for ion migration**

| Source | System, method | Value | Relation to this work |
|---|---|---|---|
| A. Nur'aini, S. Lee, I. Oh, *Ion migration in metal halide perovskites*, J. Electrochem. Sci. Technol. 13, 71–77 (2022), doi:10.33961/jecst.2021.00136 | CsPbI₃ film (black, annealed 350 °C, labelled cubic from XRD), ITO/PEDOT:PSS/perovskite/Au, selective blocking (electronic current blocked), Arrhenius 20–40 °C, dark | **0.38 ± 0.03 eV** (MAPbI₃ 0.48, FAPbI₃ 0.29, MAPbBr₃ 0.07); assigned to I⁻ migration | Our fastest V_I⁺ hops 0.33–0.35 eV and effective activation energies of D 0.33–0.35 eV (250–400 K): agreement within 0.05 eV. Agreement means a fixed vacancy concentration (extrinsic regime, vacancies frozen in during the 350 °C anneal); an intrinsic regime would add half the formation energy (~0.3 eV). The paper does not separate migration from formation |
| J. Zhao, Y. Deng, H. Wei, X. Zheng, Z. Yu, Y. Shao, J. E. Shield, J. Huang, *Strained hybrid perovskite thin films and their impact on the intrinsic stability of perovskite solar cells*, Sci. Adv. 3, eaao5616 (2017) | MAPbI₃ films bent convex/flat/concave (lattice strain ~0.2–0.6 %), lateral Au electrodes, σ(T) 170–330 K | Ea 0.29 / 0.39 / 0.53 eV (dark); 0.05–0.08 eV under light; the authors conclude that larger tensile strain lowers Ea | Same sign as our (001) and (100) tension results (lower barriers and formation energies); different material, uniaxial bending and polycrystals, so only qualitative. Note: their text is inconsistent about which bending state has the larger strain (check the figure before citing the direction) |
| D.-J. Xue et al., Nat. Commun. 11, 1514 (2020) (already cited as Xue2020) | DFT, CsPbI₂Br, biaxial ±1.5 % | 0.794 (−1.5 %), 0.667 (0), 0.547 eV (+1.5 %) | Their change (~120 meV per 1.5 %) is larger than ours for most hops (20–50 meV per 2 %), comparable only for (100) S1 (−55 meV) and (010) S4 (−85 meV) |

**Calculations on CsPbI₃ for context**

- Arber et al. 2025 (already cited): γ-CsPbI₃, NEB, 0.34 eV (8d–8d) and 0.35 eV (8d–4c), our S1 0.345 and S2/S4 0.325.
- Tyagi, Pols, Brocks, Tao, J. Phys. Chem. Lett. 16, 5153–5159 (2025): on-the-fly GAP-type VASP MLFF (PBE-D3), MD at 500–600 K in 6×6×6 cells (likely the high-temperature cubic phase), V_I⁺ **Ea = 0.16 ± 0.03 eV**, D(300 K) = 4.9×10⁻⁷ cm²/s, against their own NEB value of 0.44 eV; V_I⁰ 0.26 eV. Shows that high-temperature MD can give much lower effective barriers than 0 K NEB (dynamic disorder, different phase), a caveat for our 0 K tensor and a reason for MD validation later. Full first names to check before adding to references.bib.

**For the paper (Results/Discussion):** one paragraph: unstrained effective activation energies 0.33–0.35 eV agree with the selective-blocking value 0.38 ± 0.03 eV for black CsPbI₃ films (Nur'aini 2022) if the vacancy concentration is fixed; tension lowering both formation energy and barriers agrees in sign with bending experiments on MAPbI₃ (Zhao 2017); high-temperature MD (Tyagi 2025) gives lower effective barriers, so the 0 K values are upper bounds for hot films.
