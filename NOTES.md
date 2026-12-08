# Working notes

Practical details that are not in the README: where things live, how jobs were run, decisions and their reasons, open checks, and commands that work. The README holds the science, the plan and the results.

Last updated: 2026-11-12

**For Claude:** read this file again after every context reset or chat compaction, before giving cluster commands. The cluster facts below are the reference; do not rely on memory of earlier turns.

## Where things are

| Place | Path | Role |
|---|---|---|
| Main repository (WSL) | `~/Project-1` | The copy that pushes to GitHub (`origin`) |
| Desktop copy (Windows) | `C:\Users\ACER\OneDrive\Desktop\Project-1` = `/mnt/c/Users/ACER/OneDrive/Desktop/Project-1` | Shared with Claude for reading and editing. In WSL it is the remote `desktop` of the main repository |
| GitHub | `daoduywork-maker/gamma-CsPbI3-defects` (public) | Backup and sharing |
| Cluster work folder | `/public/home/daomduy/cspbi3` | Calculations |
| Cluster pseudopotentials | `/public/home/daomduy/cspbi3/pseudo_pbesol` | The three SSSP PBEsol files |
| Cluster job script | `/public/home/daomduy/cspbi3/run_qe.pbs` | Same file as `qe/run_qe.pbs` in the repository |
| Own Quantum ESPRESSO build | `/public/home/daomduy/apps/q-e-qe-6.5/bin/` | `pw.x`, `neb.x`, `pp.x`, version 6.5 |

Change flow: edit in the Desktop copy, review with `git diff`, commit there, then in WSL `cd ~/Project-1 && git pull desktop main && git push origin main`. To refresh the Desktop copy after work in WSL: `git pull` inside it.

## Cluster folder layout (since 31 Oct)

`~/cspbi3/` mirrors the repository: `01_unitcell/tight` (was `unitcell_tight`), `02_pristine` (was `pristine_222`), `03_vacancies/q+1`, `03_vacancies/q0`, `03_vacancies/kmesh221_test` (was `kmesh_test`), `04_bulk_neb`, `05_reference_phases`, `vasp/`, `pseudo_pbesol/` (keep this path: QE inputs point to it), `run_qe.pbs`, `run_neb.pbs`. Older job logs and notes use the old names.

**Repository layout (since 4 Nov) differs from the cluster.** In the repository the QE step folders and job scripts are under `qe/` (`qe/01_unitcell` … `qe/05_reference_phases`, `qe/run_qe.pbs`, `qe/run_neb.pbs`), the scripts for both codes (`build_neb.py`, `hop_network.py`, `plot_neb.py`) are in `tools/`, and the empty step 6 and 7 folders were removed. On the cluster the QE folders stay directly in `~/cspbi3/`, so a QE file at `qe/<path>` in the repository is at `~/cspbi3/<path>` on the cluster; `vasp/` is the same in both. Scripts run from the repository root, e.g. `python3 tools/build_neb.py S2 --charge q+1 --code vasp`.

**VASP step renumbering (12 Nov).** After the rescope the VASP folders run 01–07 with no gaps: `08_slab` → `07_slab` (step 7, side result), `10_strain` → `06_strain` (step 6), `09_slab_vacancies` deleted (its numbers are in the job log below). Method steps now: 6 strain, 7 slab, 8 charge correction and formation-energy diagram (was 6), 9 diffusion tensor (was 7). Job rows and decisions written before 12 Nov use the old numbers. On the cluster `08_slab` stays as a symlink to `07_slab` until job 217951 ends.

## The cluster

- Login node is called `master`. Never run calculations there; compiling with `make -j 4` and one-second tests are acceptable.
- Scheduler: Torque/PBS with Maui. 44 nodes, 1984 cores: 40 nodes of 40 cores (queue `std40`) and 4 larger ones.
- Home and `/public/apps` are on a shared disk, visible from every node.
- `qstat` shows only your own jobs. Use `showq` to see everyone's, `checkjob <id>` for why a job waits, `showstart <id>` for the scheduler's estimate (pessimistic: it assumes every running job uses its full time limit).
- The cluster is usually 100% full with 160-core jobs that have 30 to 40 day limits. Nodes free up four at a time. The queue is first come, first served. The first one-node job waited about one day.
- Modules for Quantum ESPRESSO: `module load intel/intel2020` then `module load qe/qe-6.5`. The cluster's module has only `pw.x`. `neb.x` and `pp.x` come from the build in the home folder.
- Do not use `disk_io = 'nowf'` with QE 6.5.
- Jobs start with a clean environment, so the job script must load the modules itself.
- Login node has **no Python**: build all inputs on the laptop (WSL or the Desktop copy) and copy them over.
- File transfer: **drag and drop** in the GUI file-transfer window (scp from the terminal does not work for Duy).
- Bash history expansion breaks `grep "^!"` in an interactive shell ("event not found"): run `set +H` first, or use single quotes.

**Node types and memory (check before every submission)**

| Queue | Cores per node | Memory per node | Plan for | Notes |
|---|---|---|---|---|
| `std40` | 40 | 92 GB | at most about 75 GB | Nodes come in groups of four: long jobs take 4 or 8 nodes (senior's advice) |
| `fat96` | 96 | about 251–263 GB | at most about 210 GB | Shared and in demand: do not hold it for long; split work into smaller batches |

Measured memory (use these to size jobs):

| Calculation | Setup | Memory |
|---|---|---|
| QE 160-atom supercell, closed shell (pristine, +1) | 2 std40 nodes, `NK=2` | 62 GB per node (QE estimate 137 GB in total) |
| QE 159-atom neutral (spin-polarised) | 3 std40 nodes, `NK=2` | QE estimate 193 GB in total |
| QE NEB +1, 2 images at once | 4 std40 nodes, `NI=2, NK=2` | 88 GB + swap on one node: **does not fit** |
| QE NEB +1, 1 image at a time | 4 std40 nodes, `NI=1, NK=2` | **33 GB per node, no swap** (job 217856) |
| VASP 159-atom +1 vacancy | 4 std40 nodes | 14 GB per node, max 0.62 GB per process |
| VASP 159-atom neutral (ISPIN = 2) | 4 std40 nodes | 20 GB per node, max 0.73 GB per process |


**Resource log of every run so far (17 Nov).** From 17 Nov both job scripts append one line per VASP run to `~/cspbi3/vasp/run_history.tsv` (date, job, folder, program, nodes, cores, hours, ionic steps, finished, converged, memory of rank 0, peak memory per node from `mem.log`). Copy that file to the laptop now and then; no need to log in for each job. Entries below were collected by hand from the job logs; "—" = not recorded.

| Run (job) | Atoms | Setup | Memory | Time | Steps | Outcome |
|---|---|---|---|---|---|---|
| QE perfect supercell (217406) | 160 | 2 nodes, NK 2 | 62 GB/node | 3 h 06 min | 0 BFGS | done |
| QE V_I⁺ 4c (217407) | 159 | 2 nodes, NK 2 | 1.71 GB/proc | 3 d 11 h | 46 BFGS | done |
| QE NEB +1, 2 images at once (S1 first try) | 159 × 2 | 4 nodes, NI 2 | 88 GB + swap | minutes | — | out of memory |
| QE NEB +1, 1 image at a time (217856) | 159 | 4 nodes, NI 1, NK 2 | 33 GB/node | — | — | done |
| VASP unit cell relax (217910) | 20 | 1 node, KPAR 4 | 0.39 GB/proc | — | 2 stages | done |
| VASP perfect supercell (217924) | 160 | 4 nodes | 14 GB/node, 0.52 GB/proc | — | — | done |
| VASP V_I⁺ 4c / 8d (217925–6) | 159 | 4 nodes | 14 GB/node, 0.62 GB/proc | about 1 d | 33 / 31 | done |
| VASP V_I⁰ 4c / 8d, ISPIN 2 (217927–8) | 159 | 4 nodes | 20 GB/node, 0.73 GB/proc | about 1 d | 40 / 38 | done |
| VASP NEB +1 S1, S2 (217939–40) | 159 × 4 | 4 nodes, 1 image/node | 30–31 GB/node | about 2 h per step | 25 / 27 | done |
| VASP NEB +1 L3, S6 (217941–2) | 159 × 4 | as above | 30–31 GB/node | about 2 h per step | 33 / 39 | done |
| VASP NEB +1 S3, S4, S5 (217963–5) | 159 × 4 | as above | 30–31 GB/node | 2.5–3.5 d | 35 / 40 / 24 | done |
| VASP SOC single points (217944) | 159–160 | 4 nodes, vasp_ncl | — | — | 17–21 SCF | done |
| VASP SOC relax V_I⁰ (217961–2) | 159 | 4 nodes, vasp_ncl | 1.14 GB/proc rank 0, about 46 GB/node | 2–3 d | 27 / 14 | done |
| VASP slabs L07–L11 (217936) | 34–54 | 1 node | 17 GB/node | — | — | done |
| VASP slabs L13–L17 (217951) | 64–84 | 1 node | — | — | L17: 22 | done |
| VASP HSE06+SOC at Γ (217966–8) | 159–160 | 4 nodes, vasp_ncl, NCORE 1 | 91 GB + 8–14 GB swap on node10 | 10 min | — | **out of memory** |
| VASP HSE06+SOC unit cell, 4×4×3 (in 218006) | 20 | 1 node, KPAR 4, NCORE 1, PRECFOCK Normal | 91 GB + 26 GB swap | hours, 5 SCF steps | — | **out of memory** |
| VASP γ strain E(c) cells (218001) | 20 | 1 node, KPAR 4 | 1–2 GB/node | a few min each | — | done |
| VASP δ relax (218001) | 20 | 1 node, KPAR 4 | 2 GB/node | 22 + 3 min | 2 stages | done |
| VASP strained supercells −1% (218007) | 160 / 159 | 4 nodes | — | perfect + 4c within 18.7 h | 14 / 20 | running |

**VASP on the cluster**

- Modules: `vasp/vasp541scala`, `vasp544elpa`, `vasp544mod`, `vasp544scala`, `vasp632`, `vasp632vaspsol`, `vasp632vaspsol.vtst`, `vasp632vtst`, `vasp632wannier90`, `vasp643`. This project uses **`vasp/vasp632vtst`** for every step (VTST is needed for NEB).
- The VASP module only adds `/public/apps/vasp632vtst` to `PATH` (programs `vasp_std`, `vasp_gam`, `vasp_ncl`; `vasp_ncl` checked 6 Nov, for spin–orbit coupling). It loads no MPI or MKL: **load `intel/intel2020` first**, otherwise `vasp_std` misses the MKL libraries. Checked 31 Oct: `module load intel/intel2020 vasp/vasp632vtst` gives 0 missing libraries. `vasp/run_vasp.pbs` does this.
- POTCARs: `/public/shared-data/pot/vasp/544/PAW_PBE/` (hyphen in `shared-data`). `Cs_sv`, `Pb_d` and `I` are present (checked 31 Oct). PBEsol comes from `GGA = PS` in INCAR with these PBE potentials; there is no separate PBEsol POTCAR set. `vasp/make_potcar.sh` builds POTCAR from the POSCAR species line and checks ZVAL (9, 14, 7).

How the home build was made:

```bash
module purge && module load intel/intel2020
cd ~/apps/q-e-qe-6.5
./configure MPIF90=mpiifort F90=ifort F77=ifort CC=icc --with-scalapack=no
make -j 4 pw neb pp
```

`make.inc` shows `DFLAGS = -D__DFTI -D__MPI`. Source: `https://gitlab.com/QEF/q-e/-/archive/qe-6.5/q-e-qe-6.5.tar.gz`.

## Jobs run so far

| Job | What | Outcome |
|---|---|---|
| 217362 `unit_tight` | Tight vc-relax of the 20-atom cell, 1 node, 4 pools | Done 7 Oct, node32, 14 steps, 1 h 32 min, about 5 min per step |
| 217376–217380, five supercell jobs | `pristine`, `qp1_apical`, `qp1_equatorial`, `q0_apical`, `q0_equatorial`, 1 node each | **Failed 9 Oct: out of memory** (see below). About two days of queue time lost |
| 217406 `pristine` | 2 nodes (80 cores), `NK=2` | **Done 11 Oct 01:28.** Started 10 Oct 22:21 after about 32 h in the queue. Converged on the first SCF (17 iterations), 0 BFGS steps, 3 h 6 min. E = −65326.88713687 Ry, total force 0.0022 Ry/Bohr, highest occupied level 3.4105 eV. Memory 62 GB used per node, no swap. Keep `tmp/` for the potential alignment |
| 217407 `qp1_apical` | 2 nodes, `NK=2` | **Done 14 Oct 09:26.** 47 SCF cycles, 46 BFGS steps, 3 d 11 h wall (about 1.8 h per step). E = −64954.16973158 Ry, largest force 3.1×10⁻⁴ Ry/Bohr, highest occupied level 3.3779 eV. Memory 1.71 GB per process, no swap |
| 217408 `qp1_equatorial` | 2 nodes, `NK=2` | **Done 16 Oct.** 59 SCF cycles, 58 BFGS steps. E = −64954.16980915 Ry, largest force 3.7×10⁻⁴ Ry/Bohr |
| 217409 `q0_apical` | 3 nodes, `NK=2` | **Done 21 Oct 06:29, converged** (`bfgs converged`, 69 SCF cycles, 68 BFGS steps; checked 4 Nov). E = −64953.80113061 Ry, largest force 3.3×10⁻⁴ Ry/Bohr, magnetisation 0. **E(8d) − E(4c) = +40.4 meV** (4c lower; 70% on 4c at 300 K) |
| 217410 `q0_equatorial` | 3 nodes, `NK=2` | **Done 18 Oct.** 54 SCF cycles, 53 BFGS steps. E = −64953.79815909 Ry, largest force 3.6×10⁻⁴ Ry/Bohr, magnetisation 0. Final coordinates printed; then aborted while writing `tmp/` (`seqopn` error 90, could not open `restart89`, `/public` 94% full but 4.1 TB free). Result valid, `tmp/` likely incomplete |
| `kmesh221` | SCF of the relaxed +1 apical structure with a 2×2×1 mesh (4 k-points), 2 nodes | **Done 14 Oct.** 1.50 GB per process. E = −64954.14911857 Ry: +0.28 eV per cell (1.8 meV/atom) above 2×2×2; largest force 1.2×10⁻³ Ry/Bohr (0.031 eV/Å) against 3.1×10⁻⁴ at 2×2×2. Fails; see Decisions |
| 217708 `ref_phases` | Step 5: Cs, Pb, solid I₂, CsI, PbI₂, I₂ molecule side by side, 4 std40 nodes (`05_reference_phases/run_refs.pbs`) | **Done 23 Oct 21:15**, under 1 h. All six converged. E (Ry): Cs −62.89427877, Pb −859.43397176, I₂ (4 atoms) −1491.69347976, CsI −436.04489173, PbI₂ −1605.41570805, I₂ molecule −745.79685350. Cells: PbI₂ a 4.535, c 7.018 Å (−0.5%, +0.6%); CsI 4.502 Å (−1.4%); I₂ a 7.504, b 4.365, c 9.612 Å (+5.2%, −6.8%, −1.8%; volume −4%). Results in the README |
| `S1_qp1` (NEB, first try) | 4 std40 nodes, `NI=2, NK=2` | **Stopped 23 Oct 22:05 by the swap guard** in the first NEB step: node28 88 GB used + 4 GB swap. neb.x needs about 1.4× the memory of a plain relaxation (62 GB per node expected) |
| `S2_qp1` (NEB, first try) | 4 std40 nodes, `NI=2, NK=2` | **Crashed at start** (`PMPI_Init`, rank 80): started on node28 while S1 was still shutting down. Input fine; resubmit |
| 217856 `S1_qp1` (NEB, second try) | 4 std40 nodes, `NI=1, NK=2`, 360 h | **Stopped 3 Nov 19:49 by the swap guard** after about 4.3 days (node11 60 GB used + 3 GB swap; memory grew from 33 GB per node over the run). Last state: climbing image 3, barrier 0.364 eV; image errors 0.25, 0.042, 0.051, 0.035 eV/Å (image 2 not yet below 0.05). Restart from the saved path with `restart_mode = 'restart'` and a looser swap limit (10 GB) |
| 217909 `v_conv`, 217910 `v_unit`, 217911 `v_refs` | VASP V1a cutoff/k tests, V1b unit-cell relaxation (`STAGES=2`), V5 reference phases; 1 std40 node each | **Finished by 3 Nov.** V1b: both stages reached the force limit; E = −60.79013171 eV (20 atoms); cell 8.3705 × 8.9497 × 12.4020 Å (QE +0.10%, −0.12%, +0.42%; volume +0.4%); pressure −0.07 kbar; `GGA = PS` confirmed; 0.39 GB per process. The "Terminated … while true" text at the end of each job log is only the memory watch being stopped, not an error. V1a: cutoff converged already at 350 eV (all 350–650 eV within 0.08 meV/atom); k-mesh 2×2×1/3×3×2/4×4×3/5×5×4 at +45.2/+2.48/+0.22/+0.004 meV/atom above 6×6×4, the same as QE (45.5/2.5/0.23/0.004). V5 (eV per formula unit, CsPbI₃ from the unit cell ÷ 4): ΔH_f CsI −3.079, PbI₂ −1.827, CsPbI₃ −4.985 (QE −3.092, −1.837, −4.991); CsPbI₃ stable vs CsI + PbI₂ by 79 meV (QE 63 meV, from the supercell); solid I₂ 0.314 eV per atom below the molecule (QE 0.339). V2–V3 inputs built 3 Nov from the VASP CONTCAR (same vacancy atoms as QE) |
| 217923 `S1_qp1` (NEB, restart) | 4 std40 nodes, `NI=1, NK=2`, `SWAP_LIMIT_GB=10`, `restart_mode = 'restart'` | **Done 4 Nov 17:06 — converged** (`neb: convergence achieved in 27 iterations`, about 9 h after the restart). **Barrier S1 (+1) = 0.361 eV**, the same in both directions. 34 GB per node, no swap. First run saved as `neb.out.run1`, `mem.log.run1` |
| 217924 `v_pristine` | VASP perfect supercell, 4 std40 nodes | **Done 4 Nov.** Reached the force limit. E = −486.51068279 eV. **14 GB per node** (0.52 GB per process): a VASP supercell needs about 55 GB in total, far less than QE (137 GB) |
| 217925 `v_qp1_apical`, 217926 `v_qp1_equatorial` | VASP +1 vacancy cells, 4 std40 nodes each | **Done 5 Nov**, both reached the force limit. E(4c) = −485.98408 eV (33 steps), E(8d) = −485.98322 eV (31 steps): **E(8d) − E(4c) = +0.9 meV** (QE −1.06 meV). Both codes: the sites are degenerate within ±1 meV (last ionic steps still changed E by 0.3–0.7 meV). Max 0.62 GB per process, about 14 GB per node. CONTCARs copied to the repository |
| 217927 `v_q0_apical`, 217928 `v_q0_equatorial` | VASP neutral vacancy cells (ISPIN = 2), 4 std40 nodes each | **Done 6 Nov**, both reached the force limit. E(4c) = −482.55124 eV (40 steps, mag 0.000), E(8d) = −482.51776 eV (38 steps, mag 0.002): **E(8d) − E(4c) = +33.5 meV** (QE +40.4 meV; 65% on 4c at 300 K). Max 0.73 GB per process, about 20 GB per node |
| 217951 `v_slab2`, 217952 `v_L11vac` | Slabs L13, L15, L17 (1 node); L11 2×2 slab with +1 vacancies at the centre (4 nodes, 96 h) | Queued |
| 217936 `v_slab` | VASP step 8: slabs L07, L09, L11 one after the other, 1 std40 node, 72 h | **Done 7 Nov**, all converged. E = −102.11665 (L07), −132.51860 (L09), −162.91790 eV (L11). Energy test: E(L09) − E(L07) and E(L11) − E(L09) are 6.9 and 4.2 meV from 2 f.u. of bulk (−30.39507 eV). Geometry (`tools/slab_geometry.py`): bonds and equatorial angles reach the bulk by the second PbI₂ layer (11-layer middle 148.46° vs 148.50°), but the **apical Pb–I–Pb angle stays 0.9° too straight (157.1° vs 156.2°) and the inner PbI₂ spacing 0.45% too long (6.229 vs 6.201 Å)** in the 11-layer middle, almost unchanged from 9 layers. Read as surface untilting reaching deeper than 1.5 nm (cf. Pols 2022, ~2 nm cubic-like shell); comparable to ~0.5% strain in Zhang 2025, so possibly 10–30 meV on hops through CsI layers. Next: 13, 15, 17 layers. 17 GB on the node |
| 217939 `v_S1_qp1`, 217940 `v_S2_qp1` | VASP NEB +1, 4 moving images, 4 std40 nodes (one image per node); walltime changed to 96 h with `qalter` | **Converged 9 Nov** (all 4 images below 0.03 eV/Å; 25 and 27 steps, about 2 h per step). **S1 = 0.345 eV** (images 0.180, 0.345, 0.225, 0.093). **S2 = 0.326 eV from 8d, 0.327 eV from 4c** (images 0.065, 0.237, 0.326, 0.154; climbing image 3). 30–31 GB per node, no swap. Energies and tangent forces in `vasp/04_bulk_neb/q+1/<hop>/neb_data.txt` |
| 217941 `v_L3_qp1`, 217942 `v_S6_qp1` | VASP NEB +1, as above | **Converged 10 Nov**: **L3 = 0.777 eV** (33 steps; images 0.081, 0.426, 0.777, 0.254), **S6 = 0.434 eV** (39 steps; 0.235, 0.434, 0.297, 0.104). S6 − S1 = 0.09 eV: barriers of one path type differ |
| 217944 `v_soc` | SOC single points | **Done 10 Nov**, all converged (17–21 electronic steps). Gap (EIGENVAL, Γ): 1.619 eV PBEsol, **0.703 eV with SOC**. +1: E(8d) − E(4c) = +1.0 meV (−516.28976 / −516.29072 eV), max force 0.012/0.015 eV/Å. **q0: −71.0 meV** (8d lower; −513.38890 / −513.31794 eV), max force 0.092 (8d) / 0.271 eV/Å (4c): neutral not converged with SOC |
| 217961, 217962 `v_socrel_apical`, `v_socrel_equatorial` | SOC relaxations of the two neutral cells (`RELAX=1 make_soc.sh`, `vasp_ncl`, 96 h) | Queued 10 Nov. Check E(8d) − E(4c) and whether two Pb next to the vacancy move together (electron localising) |
| 217962 `v_socrel_equatorial` (8d, q0, SOC relaxation) | as above | **Done 13 Nov, converged** (14 ionic steps). F = −513.39603 eV. Max memory 1.14 GB per process (about 46 GB per node on 4 nodes), so a SOC NEB with one image per node does not fit; a neutral SOC NEB would need about 4 nodes per image. 4c (217961) still running, last seen −513.37523 eV at step 9 |
| 217961 `v_socrel_apical` (4c, q0, SOC relaxation) | as above | **Done 14 Nov, converged** (27 ionic steps). F = −513.39463 eV. **SOC-relaxed q0: E(8d) − E(4c) = −1.4 meV** (PBEsol without SOC +33.5 meV; SOC single point −71 meV). SOC removes the neutral site preference: the neutral vacancy is method-dependent, as expected for an electron in the Pb-6p band |
| 217963–217965 S3, S4, S5 progress 14 Nov | — | Running: 23, 14, 13 NEB steps. Highest image so far vs the lower end point, E(4c) = −485.98408 eV: S3 0.476, S4 0.422, S5 0.365 eV (not converged) |
| 217963–217965 `v_S3_qp1`, `v_S4_qp1`, `v_S5_qp1` | VASP NEB stage 2 (+1, 8d↔4c), 4 std40 nodes, 96 h | Queued 10 Nov. Same setup as S1/S2 (30–31 GB per node) |
| 217966 `v_hse_pris`, 217967–217968 `v_hse_qp1_apical`, `v_hse_qp1_equatorial` | HSE06 + SOC single points at Γ (`make_hse.sh`, AEXX 0.25, PRECFOCK Fast, `vasp_ncl`), PBEsol geometries, 4 std40 nodes, 96 h each | Queued 10 Nov. Memory estimate 30–50 GB per node: **check `02_pristine/hse_soc/mem.log` when 217966 starts; if above 75 GB, qdel 217967/217968**. Neutral pair later from the SOC-relaxed structures (`FROM_SOC=1`) |
| 217966–217968 result | — | **All three stopped by the swap guard on 13 Nov after about 10 min** (node10 91 GB + 8–14 GB swap). 160-atom HSE06+SOC does not fit 4 std40 nodes; the 30–50 GB estimate was wrong. Replaced by unit-cell band edges (`01_unitcell/band_edges/`, `build_vasp.py bandedges`); the 160-atom route and `make_hse.sh` were removed. Delete `hse_soc/` in `02_pristine` and `03_vacancies/q+1/*` on the cluster |
| 217981–217984 `v_str-1.0`, `v_str+0.0`, `v_str+0.5`, `v_str+1.0` | Step 6a strain E(c) scans, unit cell, 9 c values per ε one after the other (`DIRS`), 1 std40 node each, 48 h | Queued 12 Nov. Cluster cleanup the same day: `09_slab_vacancies` outputs archived to `~/cspbi3/archive/09_slab_vacancies_outputs.tgz` and deleted; QE S2/L3/S6 inputs and `run_v1v5.pbs` deleted; `08_slab` renamed `07_slab` with a symlink `08_slab` left for job 217951 |
| 217985 `v_delta` | δ-CsPbI₃ (Pnma, Materials Project start) variable-cell relaxation, `STAGES=2`, k 8×4×2, 1 std40 node, 48 h | Queued 13 Nov |
| 217988 `v_str_delta` (replaces 217981–217985) | `run_multi.pbs`, 4 std40 nodes, 96 h, `CHAINS=chains_str.txt`: node 1 ε −1.0% (9 cells) + δ relaxation; node 2 ε 0; node 3 ε +0.5% + unit-cell PBEsol and PBEsol+SOC; node 4 unit-cell HSE06+SOC first, then ε +1.0% | Queued 13 Nov; band-edge runs added 14 Nov. Submitted with the old `run_multi.pbs` (no `FROM`), so `delta_CsPbI3/soc` goes in the next job |
| 217988 result | — | **Failed 15 Nov 07:37–07:47, script bug.** In `run_multi.pbs`, `local node=$1 hf=...$node...` expands `$node` before it is set, so all four chains shared one host file `.hosts_.<job>`: every run went to node10 (PSM2 "Device or resource busy"), and the first chain to finish deleted the file, so the rest failed at once. Only `eps-1.0/c-0.5` finished (−60.76247 eV). Fixed (two `local` lines), checked with a dry run (fake mpirun, 2 nodes); resubmit |
| 218001 `v_str_delta` (rerun of 217988, fixed `run_multi.pbs`) | Same 4 chains; line 1 now also ends with `delta_CsPbI3/soc` (structure from `../CONTCAR` via `FROM`) | Queued 15 Nov. 218000 was deleted before it started (old script still on the cluster) |
| 218001 result (16 Nov) | — | Chains ran on 4 nodes, 1–2 GB each. Strain cells finished in minutes each. **δ-CsPbI₃ relaxed**: stage 2 E = −61.10530 eV (stage 1 −61.11118); γ unit cell −60.79013 eV, so **γ lies 79 meV per formula unit above δ** (PBEsol). **The three SOC runs (HSE06+SOC, unit-cell PBEsol+SOC, δ SOC) failed**: `run_multi.pbs` started every folder with `vasp_std`, which cannot do LSORBIT. Fixed: folders with `LSORBIT = .TRUE.` now run with `vasp_ncl` (dry run checked) |
| 218001 strain scans (6a) | 36 γ unit cells | **All 36 converged.** Cubic fit (`vasp/06_strain/unit/fit.txt`): dc* = +0.506, −0.115, −0.406, −0.707% at ε = −1.0, 0, +0.5, +1.0%; c = 12.4648, 12.3877, 12.3516, 12.3143 Å. Relative to the ε = 0 minimum, dc/ε ≈ −0.6. Strain energy per 20-atom cell 18.9 meV (−1%), 2.4 meV (+0.5%), 12.7 meV (+1%), i.e. 3–5 meV per formula unit at ±1%, small next to the 79 meV γ–δ gap. The ε = 0 minimum sits 0.115% below the relaxed c (12.402 Å, ISIF = 3), 0.01 Å |
| δ relaxed cell (16 Nov) | `delta_CsPbI3/CONTCAR` | Pnma kept; 4.7583 × 10.4198 × 17.6629 Å; 218.9 Å³ per formula unit against 232.3 for γ (δ 6% denser). Strain inputs built: `build_vasp.py strain_delta`, 3 planes × 4 ε × 9 points = 108 cells, k 8×4×2 as the relaxation. Chains: `06_strain/delta/chains_delta.txt` (node 1 HSE06+SOC; node 2 PBEsol+SOC, δ SOC, plane ab; node 3 ac; node 4 bc) |
| 218006 `v_delta_soc` | `run_multi.pbs` (with `vasp_ncl` for SOC), 4 std40 nodes, 96 h, `CHAINS=06_strain/delta/chains_delta.txt`: HSE06+SOC; PBEsol+SOC + δ SOC + δ ab; δ ac; δ bc | Queued 16 Nov; inputs and POTCARs checked while queued. ε = −0.5% cells appended on the cluster while queued (`paste` with `06_strain/chains_m05.txt`): chains 10, 47, 45, 45 folders |
| 218006 problem (17 Nov) | — | **HSE06+SOC unit cell (KPAR 4, NCORE 1, one node) swapped: node22 91 GB + 26 GB swap at 23:40 on 16 Nov**; only 5 electronic steps in hours. My ≤20 GB estimate was wrong again (no small memory probe first). The swap guard ran `pkill -f vasp_std` on the first node only, so the `vasp_ncl` run on node22 kept swapping and the job kept the 4 nodes; STOPPED_SWAP also ended the other chains after their current run. Fixes: guard now kills `vasp_` on every node (both scripts); HSE INCAR: KPAR 1, PRECFOCK Fast, NKRED 2 2 1, run alone on 4 nodes. Unfinished δ/−0.5%/SOC cells to be rerun with `run_multi.pbs` |
| 218019 `v_redo`, 218020 `v_hse_unit` (17 Nov) | 218019: `run_multi.pbs`, 145 unfinished cells of 218006 (δ strain, −0.5% γ and δ, PBEsol+SOC, δ SOC) dealt round-robin over 4 nodes (`chains_redo.txt`), 48 h. 218020: HSE06+SOC unit cell alone, `run_vasp.pbs`, 4 nodes, `vasp_ncl`, KPAR 1, NKRED 2 2 1, PRECFOCK Fast, 48 h | Queued 17 Nov; 218006 deleted (1 of 147 runs finished). Check HSE mem.log 10 min after start (stop above ~70 GB per node) |
| 218008 result (17 Nov) | ε = +0.5% supercells | **Stopped 2 s after start by the swap guard**: node22 already had 7 GB of swap from earlier jobs (the 218006 HSE run swapped there). The guard compared total swap, not growth. Fixed in both scripts: swap at job start is recorded per node and only the growth counts (tested). 218019 and 218020 were submitted with the old copy (PBS keeps the script from qsub time), so resubmit them too |
| 218007 / 218009 progress (17 Nov) | −1% and +1% supercells | −1%: perfect −486.36078, V_I⁺ 4c −485.92592 eV (converged); E(4c) − E(perfect) = 0.435 eV vs 0.527 unstrained (before VBM shift). 8d at step 5. +1%: perfect −486.38278 eV (converged), 4c at step 13 |
| 218007 first result | ε = −1% perfect supercell | Converged in 14 steps, E = −486.36078 eV: +0.150 eV above the unstrained cell = 4.7 meV per formula unit, the same as the unit-cell strain energy (18.9 meV / 4). Consistency check passed |
| Step 6c inputs (16 Nov) | `build_vasp.py strain_super` → `06_strain/super/eps{-1.0,+0.5,+1.0}/{pristine, q+1/vac_I_apical, q+1/vac_I_equatorial}` | Built from the relaxed unstrained cells (same vacancy atoms): a, b × (1+ε), c × (1+dc*(ε))/(1+dc*(0)). INCAR/KPOINTS as at ε = 0 (ISIF 2, NELECT 1400 for +1). Plan: 3 jobs (one per ε), 4 std40 nodes each, `run_vasp.pbs` with `DIRS` = the three cells in turn; memory 14 GB per node as at ε = 0 |
| 218007–218009 `v_sup-1.0`, `v_sup+0.5`, `v_sup+1.0` | Step 6c: strained supercells, `run_vasp.pbs`, 4 std40 nodes, 96 h, `DIRS="pristine q+1/vac_I_apical q+1/vac_I_equatorial"` | Queued 16 Nov. Memory expected 14 GB per node (as at ε = 0) |
| ε = −0.5% added (16 Nov) | `STRAIN_EPS` now −1, −0.5, 0, +0.5, +1% | To see whether the responses are linear or curved near 0 (γ: compression costs more than tension; Smolders 2024: non-monotonic barriers). Built: γ `unit/eps-0.5` (9 cells), δ `*/eps-0.5` (27 cells); chain file `06_strain/chains_m05.txt` (node 1 γ, nodes 2–4 δ ab, ac, bc). Supercells at −0.5% after the γ fit gives c(−0.5%). NEBs at −0.5% decided after step 6c |
| 217964 S4 | VASP NEB stage 2 (+1) | **Converged 16 Nov**, 40 steps, highest image −485.65778 eV: **barrier 0.326 eV** (from E(4c)), the same as S2 |
| Diffusion tensor, first version (16 Nov) | `tools/diffusion_tensor.py` → `vasp/04_bulk_neb/diffusion_tensor.txt` | Master equation on the hop network of the VASP unit cell (hop counts match `hop_network.txt`), +1 barriers S1–S6, L3, ν = 10¹² Hz placeholder. **300 K: D_v = 3.07, 2.59, 4.07 × 10⁻⁹ cm²/s along a, b, c** (off-diagonal 0; small-k eigenvalue check agrees). Anisotropy 1 : 0.84 : 1.33; effective Ea 0.33–0.35 eV. Missing L1, L2, L4 at 0.6 eV change nothing; S3, S6, L3 negligible; +0.02 eV on S2 and S4 halves D_bb, so S2/S4 control b and c |
| KMC check of the tensor (16 Nov) | `tools/diffusion_kmc.py`, 8000 walkers × 8000 hops, same network and rates, 2 seeds | KMC/master equation = 0.98–0.99 (a), 1.00 (b), 0.98–1.01 (c), within the KMC error (1.5–2%). Smolders 2024 did not run KMC; they used the Onsager package (Trinkle), which evaluates the same exact expression |
| Is c the fastest axis? (16 Nov) | ±0.02 eV on S1, S2, S4, S5 (81 combinations, 300 K); prefactor of S1 ×0.5/×2 | **Not robust.** c fastest in 61/81, a in 15, b in 5; c/a 0.5–3.0. ν(S1) ×2 gives c/a 0.90. Robust part: which hop carries which axis. Removing S1 → D_aa ×0.40; removing S2 → D_bb ×0.04 (b runs almost only on S2); removing S5 → D_cc ×0.52. Report as nearly isotropic (within a factor of about 2) until the Vineyard prefactors are in |
| Vineyard inputs (16 Nov) | `vasp/make_vineyard.sh` (cluster) → `04_bulk_neb/q+1/<hop>/vib/{start,end,saddle}`; `tools/vineyard.py` for ν* | Hops S1 (atom 84), S2 (114), S4 (66), S5 (79), 1-based, checked as the largest mover between 00 and 05. Saddle = highest of images 01–04 by last OSZICAR energy. Only the moving I free (selective dynamics), IBRION 5, NFREE 2, POTIM 0.015, EDIFF 1E-7, rest as the NEB INCAR (NELECT 1400). 12 runs, one 4-node job, `run_vasp.pbs` with `DIRS` |
| 218010 `v_vineyard` | 12 Vineyard runs, `run_vasp.pbs`, 4 std40 nodes, 96 h, `DIRS` = S1, S2, S4, S5 × start, end, saddle | Queued 16 Nov. Saddles picked: S1 image 02, S2 03, S4 03, S5 02 (the highest images, as in the NEB energies). One free atom in every run |
| Vineyard dropped (17 Nov) | Duy's decision: not necessary | 218010 deleted, `make_vineyard.sh` and `tools/vineyard.py` removed, `vib/` folders deleted on the cluster. The tensor keeps ν = 10¹² Hz for every hop; the axis ordering is reported as not resolved (nearly isotropic within a factor of about 2); the hop-by-axis result stands |
| 218030 `v_redo`, 218031 `v_hse_unit`, 218032 `v_sup+0.5` (17 Nov) | Resubmitted with the fixed scripts (swap growth only, guard on every node, run log to `run_history.tsv`): 145 small cells; HSE06+SOC unit cell alone (KPAR 1, NKRED 2 2 1); +0.5% supercells | Queued 17 Nov 21:30, first three in the idle queue. 218010 (Vineyard), 218019, 218020 deleted; `vib/` folders removed on the cluster |
| 218031 HSE06+SOC unit cell (18 Nov) | 4 nodes, KPAR 1, NKRED 2 2 1, 11.1 h, 47 GB/node, 24 SCF steps, converged | **Gap 1.257 eV** (PBEsol 1.618, PBEsol+SOC 0.702, exp. ≈1.73). Same structure as the PBEsol unit cell: VBM 1.7160 vs 1.8489 eV (**ΔVBM = −0.133 eV**), CBM 2.9728 vs 3.4673 eV (**ΔCBM = −0.495 eV**). ε(+/0) = 1.56 eV above the PBEsol VBM = 1.69 eV above the HSE+SOC VBM, i.e. **0.44 eV above the HSE+SOC CBM: V_I is +1 for every E_F in the gap; neutral NEB not needed** Forces on the PBEsol structure: max 0.037 eV/Å with HSE+SOC (PBEsol 0.010, PBEsol+SOC 0.012); no stress printed for the hybrid run. The PBEsol geometry is adequate for the band edges |
| SOC check of γ–δ (18 Nov) | unit cells, PBEsol vs PBEsol+SOC | γ −60.79013 → −64.58810 eV; δ −61.10530 → −64.86599 eV (δ SOC run used the relaxed CONTCAR via FROM). **ΔE(γ−δ) = 78.8 meV/f.u. (PBEsol) → 69.5 meV/f.u. with SOC**: SOC changes it by 9 meV/f.u. |
| 218007/218009/218032 strained supercells (18 Nov) | ±1% done, +0.5% 4c done (8d running) | E(V_I⁺) − E(perfect): −1% 0.4349 (4c) / 0.4306 (8d); 0 0.5266 / 0.5275; +0.5% 0.5652 (4c); +1% 0.6108 / 0.6044 eV. E(8d) − E(4c) = −4.3 meV (−1%), −6.5 meV (+1%). PBEsol VBM/CBM of the strained perfect cells: −1% 1.9687/3.5638, +0.5% 1.7816/3.3903, +1% 1.7182/3.3094, 0 1.8489/3.4679 eV. Mean Cs core (perfect / 4c / 8d): −1% −46.9709/−47.0029/−47.0050; +0.5% −47.1460/−47.1731/−47.1729; +1% −47.2000/−47.2258/−47.2250. **E_f(V_I⁺, I-rich, E_F at each VBM, lower site): 0.669 (−1%), 0.645 (0), 0.624 (+0.5%, 4c), 0.602 eV (+1%)**, i.e. about −0.034 eV per % of tensile strain; the raw energy rises with tension but the VBM drops faster |
| 218032 +0.5% 8d (19 Nov) | 4 nodes, 8.6 h, 22 ionic steps, converged, 14 GB/node | Perfect −486.46959, 4c −485.90439, **8d −485.90771 eV**. E(V_I⁺) − E(perfect) = 0.5652 (4c) / **0.5619 (8d)**; **E(8d) − E(4c) = −3.3 meV**. E_f(V_I⁺, I-rich, E_F at VBM, lower site 8d) = 0.5619 − 1.75574 + 1.7816 − 0.0269 + 0.06 = **0.621 eV**. Series now 0.669 (−1%), 0.645 (0), 0.621 (+0.5%), 0.602 eV (+1%), about −0.034 eV per %. −0.5% supercells never submitted (no folders on the cluster, 19 Nov) |
| 218084 −0.5% supercells (21 Nov) | 4 nodes, perfect 4.1 h, 4c 5.0 h, 8d 5.1 h, 12/14/15 ionic steps, all converged, 14–16 GB/node | Perfect −486.47410, 4c −485.98971, 8d −485.98934 eV. ΔE = 0.4844 (4c) / 0.4848 (8d); **E(8d) − E(4c) = +0.4 meV** (degenerate). VBM 1.9149 eV. Mean Cs core (awk; the cluster has no python3) perfect/4c/8d −48.5360/−48.5684/−48.5683, ΔV = −0.0324. **E_f = 0.4844 − 1.75574 + 1.9149 − 0.0324 + 0.06 = 0.671 eV**. Full series (lower site) in `vasp/06_strain/super/ef_strain.txt`: 0.669, 0.671, 0.645, 0.621, 0.602 eV at −1, −0.5, 0, +0.5, +1%. **Tension lowers E_f by about 0.043 eV per % (0 → +1%); compression saturates at about 0.67 eV beyond −0.5%** (VBM rise cancels the drop in ΔE). Figure `assets/ef_strain.png` (`tools/plot_ef_strain.py`). The absolute Cs core values here (−48.5) differ from the earlier strains (−47.0 to −47.2); only the defect–perfect difference in the same strain enters E_f, so this does not matter, but the earlier values were read with a different script |
| Core-potential check (21 Nov) | Same awk on all five strains (last ionic step, atoms 1–32), cluster has no python3 | Absolute mean Cs core is −48.48 to −48.71 eV for every strain (perfect: −48.4758, −48.5360, −48.5911, −48.6564, −48.7121 at −1, −0.5, 0, +0.5, +1%), smooth in ε. The earlier −47.0 to −47.2 values were read with a different script and are superseded. ΔV (lower site) changed by at most 1.2 meV: −0.0352, −0.0324, −0.0358, −0.0276, −0.0258 eV. **Final E_f(V_I⁺, I-rich, E_F at VBM): 0.668, 0.671, 0.644, 0.620, 0.601 eV** (`vasp/06_strain/super/ef_strain.txt`); tension −0.043 eV per %, compression flat at about 0.67 eV. `tools/plot_formation.py` uses the new ΔV (0.644 eV at the VBM, I-poor crossing 0.31 eV, ε(+/0) 1.56 eV unchanged) |
| 218110–218117 strained NEBs (24 Nov) | 8 jobs, 4 std40 nodes each, 29–31 GB/node, no swap; 8–17 NEB steps from the shifted unstrained paths (`build_neb.py --site --guess`) | **All 8 converged** (every image < 0.03 eV/Å). Barriers of V_I⁺ from the 8d end (eV), −1% / 0 / +1%: **S2 0.332 / 0.326 / 0.316; S4 0.332 / 0.325 / 0.308; S1 0.349 / 0.345 / 0.330; S5 0.367 / 0.348 / 0.329**. End points E(8d): −485.93023 (−1%), −485.77843 (+1%). Tension lowers every barrier (0.008–0.019 eV per %), S5 most sensitive, S2 least. Strained tensor (`tools/diffusion_tensor_strain.py` → `vasp/06_strain/neb/diffusion_tensor_strain.txt`; S3, S6, L3 unstrained; hop vectors scaled): D_aa, D_bb, D_cc (10⁻⁹ cm²/s, 300 K) = 2.33, 2.05, 2.84 (−1%); 3.07, 2.59, 4.07 (0); 6.36, 4.60, 8.03 (+1%). D_bb/D_aa 0.88 → 0.72 (b runs on S2). With E_f: +1% tension gives ~5× vacancies × ~2× D. Note: `run_history.tsv` logs NEB jobs as 0 steps / not converged (logger reads the hop folder, not 01–04) |
| 218164–218168 Stage 1 referee checks (submitted 24 Nov) | 218164 `v_stage1` run_multi 4 nodes (DFPT dielectric, 6 tight phonon relaxations, 27 (100) unit scans; `chains_stage1.txt`); 218165 `v_fnv` 10 LOCPOT single points (`08_fnv`, 4 nodes); 218166–218168 `nTeps±1.0/+0.0` S2 tight-force NEBs (EDIFFG −0.01, `09_convergence/S2_tight`) | Inputs from `build_vasp.py strain100 / dielectric / locpot / nebtight / phonrelax` (commit 6a3f43f). Next: fit a(ε) for (100) → supercells → 8 NEBs; phonopy displacements (probe first); FNV correction from LOCPOT + ε |
| Stage 1 results (25 Nov) | 218164 done (33/34 relaxations converged; DFPT dielectric finished, 3 tensor blocks), 218165 done (10 LOCPOTs; energies equal the relaxed ones), 218166–8 tight S2 running | **(100) strain (b, c in-plane, a free), cubic fit of E(a):** da* = +1.710% (−1%), +0.065% (0), −1.669% (+1%); strain energy **2.0 (−1%) and 2.7 (+1%) meV/f.u.**, cheaper than (001) (4.7, 3.2): the (100) orientation of real films costs less elastic energy. a/ε ≈ −1.7 (short a axis is soft). Supercells built: `build_vasp.py strain_super100` → `06_strain/p100/super/eps±1.0`. Tight S2 so far: −1% 0.331 eV (was 0.332), 0% 0.325 (was 0.326) after 5–6 steps. Plan: eFNV (Kumagai–Oba) correction from the OUTCAR core potentials + dielectric tensor, no LOCPOT parsing needed |
| eFNV correction (25 Nov) | `tools/efnv_correction.py` (Kumagai–Oba, site potentials from OUTCAR, Ewald with the dielectric tensor) → `vasp/08_fnv/efnv.txt` | **Static ε (DFPT, electronic + ionic): 18.92, 22.42, 22.53** (ε∞ 5.48, 5.73, 6.21). VASP site potentials are electron energies (slope −1.09 against the model potential). E_lat = 0.049 eV, alignment −0.036 to −0.043 eV, **E_corr = +0.006 to +0.013 eV**. **E_f(V_I⁺, I-rich, E_F at VBM, lower site): 0.655, 0.650, 0.627, 0.601, 0.580 eV** at −1, −0.5, 0, +0.5, +1% (was 0.668, 0.671, 0.644, 0.620, 0.601 with the 0.06 estimate). Tension −0.047 eV/% (×6 vacancies at +1%); compression flattens between −0.5 and −1% (5 meV). ε(+/0) 1.58 eV above PBEsol VBM (0.04 below the PBEsol CBM), 0.45 eV above the HSE06+SOC CBM (the lower E_f(+) raises the level). Thesis methods/results updated |
| 218166–218168 tight S2 NEBs (29 Nov) | 4 nodes each, EDIFFG −0.01, EDIFF 1E-7, 43–45 NEB steps, about 70 h, all converged (maxF 0.006–0.010) | Max image −485.60910 / −485.66604 / −485.47587 eV at −1 / 0 / +1%. **Barrier from the 8d end: 0.321 / 0.317 / 0.303 eV** (0.03 eV/Å set: 0.332 / 0.326 / 0.316), 9–13 meV lower. Change −1 → +1%: −0.018 eV (was −0.016). Absolute barriers ±0.01 eV, strain trend robust. Sentence added to thesis methods |
| 218186/218187 (100) supercells (29 Nov) | 4 nodes; −1% vacancies 11.1 h, 28/25 steps, 10.5 GB rank 0 | −1%: perfect −486.43118, V_I⁺ equatorial −485.92497, apical −485.93577 eV. ΔE = 0.5062 (eq.) / **0.4954 (apical, lower)**, against 0.4306 for (001) −1%. +1%: perfect −486.44150 (converged), vacancies running. E_f waits for VBM and core potentials |
| (100) −1% eFNV and NEB inputs (29 Nov) | `vasp/08_fnv/p100_eps-1.0/{perfect,vac (apical),vac_equatorial}` from the relaxation OUTCARs; NEBs `vasp/06_strain/p100/neb/eps-1.0/q+1/{S2,S1,S4,S5}` (`build_neb.py --site 114/84/65/79 --guess 04_bulk_neb`) | E_lat 0.0490, alignment −0.0401, **E_corr +0.0089 eV** (n_far 105, R_ws 8.51 Å). Lower site apical (10.8 meV below equatorial, the reverse of (001)). VBM of the (100) −1% perfect cell 1.8979 eV (EIGENVAL). **E_f(V_I⁺, I-rich, E_F at VBM, apical) = 0.4954 − 1.75574 + 1.8979 + 0.0089 = 0.646 eV**, against 0.655 for (001) −1% and 0.627 unstrained: (100) compression raises E_f by 0.019 eV, (001) by 0.028 eV. NEB starting paths: closest approach 2.98 Å, hopping I moves 4.12–4.34 Å |
| 218236–218239 (100) −1% NEBs (30 Nov) | 4 nodes each; S2 15 steps, S1 11 steps converged (< 0.03 eV/Å) in < 15 h; S4, S5 at 12/11 steps, maxF 0.040/0.038 | Barrier from the 8d end (E_8d −485.92497): **S2 0.322, S1 0.363**; S4 0.306, S5 0.343 (not yet converged). (001) −1%: 0.332 / 0.349 / 0.332 / 0.367; 0%: 0.326 / 0.345 / 0.325 / 0.348. In (100) the 4c site is 10.8 meV below 8d. 218187 (+1% vacancies) idle since 28 Nov 10:56 (no OUTCAR in either vacancy folder, nodes at 1 GB): killed and vacancies resubmitted. Phonons 71/111 after 33.5 h |
| (100) −1% NEBs done, tensor; (100) +1% vacancies (1 Dec) | S4 15 steps, S5 14 steps, all four < 0.03 eV/Å. 218318 (+1% vacancies, resubmitted after the 218187 MPI-exit hang) ran through: 22/22 steps, no hang | **(100) −1% barriers from the 8d end: S2 0.322, S1 0.363, S4 0.303, S5 0.340 eV** (from the lower 4c end for 4c–8d hops: +0.011). `tools/diffusion_tensor_p100.py` → `vasp/06_strain/p100/neb/diffusion_tensor_p100.txt`: **D_aa, D_bb, D_cc = 2.46, 3.11, 4.34 ×10⁻⁹ cm²/s** (0%: 3.07, 2.59, 4.07; (001) −1%: 2.33, 2.05, 2.84). (100) compression slows a (−20%) and speeds b (+20%) and c (+7%); D_bb/D_aa 0.84 → 1.26, whereas (001) compression slows all three. (100) +1%: perfect −486.44150, equatorial −485.90211, apical −485.88435 eV; ΔE 0.5394 (eq., lower) / 0.5572; 8d 17.8 meV below 4c. Phonons 96/111 after 58.7 h |
| (100) +1% eFNV and NEB inputs (2 Dec) | `vasp/08_fnv/p100_eps+1.0/{perfect, vac (equatorial, lower), vac_apical}`; NEBs `vasp/06_strain/p100/neb/eps+1.0/q+1/{S2,S1,S4,S5}` (same `--site`, `--guess`), closest approach 2.98 Å | VBM 1.7978 eV. E_lat 0.0487, alignment −0.0367, **E_corr +0.0120 eV**. **E_f(V_I⁺, I-rich, E_F at VBM, 8d) = 0.5394 − 1.75574 + 1.7978 + 0.0120 = 0.593 eV**. (100) series 0.646 / 0.627 / 0.593 eV at −1 / 0 / +1% (slope −0.027 eV/%), against (001) 0.655 / 0.627 / 0.580 (−0.038 eV/%) |
| 218383–218386 (100) +1% NEBs, wrong inputs (2 Dec) | The cluster folder `06_strain/p100/neb/eps+1.0` held the (001) +1% NEB inputs (S2/00/POSCAR a = 16.908, c = 24.657 Å instead of 16.451, 25.052 Å), dragged from the wrong `eps+1.0` | S2 converged at E_max −485.46277 eV = 0.316 eV above the (001) +1% 8d end (reproduces the (001) +1% result), shown as 0.44 eV against the (100) reference. Jobs stopped, folder renamed, correct inputs to be re-dragged and resubmitted |
| 218235 phonons done, γ–δ free energy (2 Dec) | 111/111 finished in about 75 h (4 nodes, 96 h limit). Forces packed from vasprun.xml (`forces.txt`, 80/120 lines). `tools/phonon_free_energy.py` (phonopy 4.8.1, harmonic, mesh 12×12×8 γ / 20×10×6 δ) → `vasp/10_phonons/free_energy.txt`; `tools/plot_gamma_delta_F.py` → `assets/gamma_delta_F.png`. Force drift < 1e-7 eV/Å; lowest frequency −0.13 THz (γ 0%), otherwise ≥ 0.05 THz | **F_γ − F_δ (meV/f.u., coherent δ): 300 K 41.1 / 19.9 / 24.9 at −1 / 0 / +1%; crossing 613 / 403 / 437 K.** γ has the higher vibrational entropy (ΔS_vib(300 K) 0.13 / 0.19 / 0.18 meV/K per f.u.). δ F_vib nearly strain-independent (−545, −547, −554 meV/f.u. at 300 K); the strain effect is in γ (−585, −609, −609), carried almost entirely by modes below 0.6 THz (octahedral tilts), which compression stiffens. Caveats: harmonic, fixed cell (no thermal expansion), γ supercell 2×2×1 (c 12.4 Å) for the soft modes; crossing at 0% (403 K) below the 599 K δ→α of van Hattem 2023. Suggested check: γ 2×2×2 phonons at 0 and −1% |
| Step 11 inputs: δ on a clamped γ film (2 Dec) | `build_vasp.py delta_clamp` → `vasp/11_clamp/delta/{O1,O2,O3}/x-6 … x+8`, `vasp/chains_clamp.txt` (45 runs, 4 chains). γ clamped at +1%; lowest-misfit rectangular coincidences (γ repeats ≤ 2): O1 γ ab: δ c −4.27%, a −5.02%; O2 γ ac: δ c −4.27%, a +5.30%; O3 γ bc: δ c +2.35%, a +5.30%; δ b out of plane, scanned −6…+8%, atoms relaxed at fixed cell (20-atom δ, k 8×4×2) | Test: if E(δ on clamp) − E(free δ) < 81.9 meV/f.u. (γ +1% above free δ: 78.76 + 3.18), γ→δ stays downhill inside the clamp, so any stabilisation is kinetic |
| (100) +1% NEBs done, (100) tensor complete (4 Dec) | S1 7, S2 10, S4 9, S5 13 NEB steps, all < 0.03 eV/Å | **(100) +1% barriers from the 8d end (the lower site, E_8d −485.90211): S2 0.333, S1 0.324, S4 0.352, S5 0.345 eV** (0%: 0.326, 0.345, 0.325, 0.348). S1 and S4 move in opposite directions under (100) strain, the sign flipping between −1 and +1%. `tools/diffusion_tensor_p100.py` (+1%: a −1.669%, E(8d)−E(4c) = −17.8 meV) → **D_aa, D_bb, D_cc (10⁻⁹ cm²/s, 300 K) = 5.79, 2.08, 4.01 at +1%** (2.46, 3.11, 4.34 at −1%; 3.07, 2.59, 4.07 at 0). **D_bb/D_aa = 1.26 (−1%), 0.84 (0), 0.36 (+1%)**: (100) strain tunes the in-plane anisotropy by 3.5×, whereas (001) strain scales all axes together |
| 218480 δ on the clamp done (4 Dec) | 45/45 converged, 96 h job | Cubic fit of E(b) per orientation, free δ −61.10530 eV: **O1 min at b +7.7%, penalty 52.6 meV/f.u.; O2 −1.1%, 41.4; O3 −4.3%, 36.6** (lowest). Clamped γ lies 81.9 meV/f.u. above free δ, so δ on the clamp (best orientation) is still **45 meV/f.u. below clamped γ: γ→δ stays downhill inside the clamp, the stabilisation is kinetic**. The clamp removes about 45% of the driving force (81.9 → 45 meV/f.u.) |
| Cluster VASP modules (4 Dec) | `module avail vasp` | vasp541scala, 544elpa/mod/scala, 632, 632vaspsol, 632vaspsol.vtst, 632vtst, 632wannier90, **643** (no VTST build). LATTICE_CONSTRAINTS needs 6.4, LNEBCELL needs VTST: a clamped SS-NEB needs a 6.4.3+VTST build, otherwise re-relax the free-cell images with the in-plane cell fixed |
| Step 6 ±2% and step 12 γ→δ path inputs (4 Dec) | `build_vasp.py strain2` → 90 cells (γ (001) c-scan, γ (100) a-scan, δ ab/ac/bc free-axis scans at ±2%, windows centred on the free-axis shift extrapolated from ±1%), `chains_eps2.txt`, `06_strain/report_eps2.txt`. γ→δ mapping `tools/transform_lattice_search.py`, `transform_map.py`, `transform_idpp.py` → `vasp/12_transform/` (see report.txt): 40-atom cell, γ (a, 2b, c) → δ (2a, b, c), a +13.7%, c −16.0%, 2b −1.3%, orthorhombic throughout, rms displacement 2.40 Å, closest pair ≥ 2.79 Å after IDPP. `probe/00…09` single points. Combined job file `chains_dec4.txt` (4 chains, 25/25/24/24 runs) | Probe check: E(09) − E(00) ≈ −0.63 eV expected. **Step 12 on hold (5 Dec, Duy): ±2% first**; only `chains_eps2.txt` submitted (`upload_eps2.tgz`) |
| Step 13 inputs: VASP MLFF on-the-fly training (6 Dec) | `build_vasp.py mlff` → `vasp/13_mlff/` (report.txt, stages.txt). Same electronic settings as all DFT (PBEsol, 500 eV, PREC Accurate, LREAL .FALSE.), Langevin MD, 2 fs. probe: γ 80 atoms NpT 300 K, 200 steps. Stages, one job, force field carried by `run_vasp.pbs` CARRY_ML=1 (ML_ABN → ML_AB): s1 γ 80 at. NpT 100→500 K 4000 steps; s2 δ 80 at. NpT 100→500 K 4000; s3 γ + V_I⁺ (79 at., NELECT 696) NpT 300→600 K 4000; s4 γ clamped (001) ∓2% fixed cell 300 K 1500 each; s5 γ→δ path images 03–06 (40 at.) fixed cell 300 K 500 each; s6 γ NpT 500→700 K 2000 | Run with module vasp/vasp643 (6.4: fast production mode). Vacancy hops (0.33 eV) are rare in 8 ps: add NEB images (S2, S4) as extra stages later if barriers are off |
| Step 13: γ/δ interface stages added (6 Dec) | `gamma_delta_interface()` in build_vasp.py: periodic γ \| δ bilayer, two interfaces, orientation O3 (interface = γ bc plane; δ c ‖ γ b, 5 a_δ ‖ 2 c_γ, δ b along the normal), in-plane = unstrained γ (δ strained +1.3 % and +4.3 %), γ 1×2×2 (80 at.) + δ 5×1×1 (100 at.) = 180 atoms, gap +2.0 Å per side and in-plane shift chosen for the largest closest pair (3.11 Å). s7_iface (180 at.) and s7_iface_vac (179 at., V_I⁺ at the boundary, NELECT 1576), k 2×2×2, NpT 300→500 K, 1500 steps each | Reason: the path images transform the whole cell at once, so no training structure contained a γ/δ boundary, the environment that decides nucleation. Plan after training: active learning on the nucleation runs (cut 100–200-atom cells around uncertain atoms) |
| Step 13 redesigned: bulk-only MLFF, two rounds (6 Dec) | `build_vasp.py mlff` rewritten → `vasp/13_mlff/` (report.txt, stages_round1/2a/2b.txt); old s1–s7 stages deleted, probe (218619) kept as is. **Round 1, pristine, 80 at.:** a1 γ NpT 100→400 K 3000 steps; a2 δ NpT 100→700 K 3000; a3 γ NpT 400→700 K 3000; b1 γ (001) ±1, ±2% and b2 γ (100) ±1, ±2% (free axis at the fitted minimum, fixed cell, 200→550 K, 1000 each); b3 δ ac-plane ±2% (b +2.6/−2.2%, 200→600 K, 1000 each). **Round 2a, V_I⁺ 79 at. (NELECT 696):** c1 8d and c2 4c NpT 300→600 K (3000/2000); c3 8d at (001) and (100) ±2%, fixed cell 300→550 K, 1000 each. **Round 2b, saddle points 159 at. (NELECT 1400, k 2×2×2):** d1 highest image of each 0% NEB (S1 02, S2 03, S3 02, S4 03, S5 02, S6 02, L3 03); d2 S1, S2, S4, S5 saddles scaled into the (100) ±1% cells; 150 K, 100 steps. All stages LREAL .FALSE., ML_MCONF 4000, ML_MB 6000. `run_vasp.pbs`: new `ML_FROM` (folder whose ML_ABN starts the next round) | Purpose (Duy, 6 Dec): no slabs or interfaces (charged slabs unusable; paper 1 stays bulk). Uses: (1) anharmonic γ/δ free energy by thermodynamic integration harmonic → MLFF plus temperature integration, DFT correction ⟨E_DFT − E_ML⟩ on about 50 snapshots, crossing T vs strain, compare 599 K; (2) MD diffusion tensor with one V_I⁺ (160-atom cell, about 400–450 K, monitor tilts to stay γ), checks the (100) anisotropy switch and the 10¹² Hz prefactor; (3) ΔF_vib of V_I⁺ formation vs strain. Validation: γ–δ gap ±2%, strain energies, barriers 80 vs 160 atoms vs DFT, E(8d)−E(4c), phonon soft modes. Check memory (ML_LOGFILE) after the probe |
| γ imaginary phonon modes, checked (6 Dec) | phonopy on the step-10 force sets (2×2×1, mesh 12×12×8), lowest modes per q and at the zone-boundary points | **γ 0 %: imaginary modes −0.147 THz at U (½, 0, ½) and −0.104 THz at Y (0, ½, 0)** (0.1 THz ≈ 0.4 meV ≈ 5 K: a nearly flat tilt potential). Y is commensurate with 2×2×1 (computed directly); U has q_c = ½ with one cell along c (interpolated). γ ±1 %: none (lowest +0.12 THz, acoustic near Γ). δ: none (≥ +0.05 THz). phonopy leaves imaginary modes out of F_vib, so **0 % is the least reliable harmonic point**, and the non-monotonic crossing (613 / 403 / 437 K) may partly come from the borderline 0 % structure rather than from strain. To state in paper and thesis. Checks: MLIP phonons of γ 0 % in 2×2×2 (U exact) after a tight relaxation; anharmonic free energy with an effective (TDEP-style) reference |
| Plan: free energies and MD with the MLIP (6 Dec) | after training rounds 1, 2a, 2b | **(1) γ/δ anharmonic free energy vs strain** (0, ±1, ±2 %): F_harm (MLIP phonons, effective temperature-dependent reference, all frequencies real) + thermodynamic integration U_λ = (1−λ)U_harm + λU_MLIP, F = F_harm + ∫⟨U_MLIP − U_harm⟩_λ dλ (6–8 λ, 20–50 ps each) at one T₀, then F(T)/T = F(T₀)/T₀ − ∫⟨E⟩/T² dT; DFT correction ⟨E_DFT − E_ML⟩ on about 50 snapshots; crossing T vs strain, compare 599 K. Clamped cells: in-plane fixed, free axis at its strained value. **(2) ΔG_f(T) of V_I⁺** = E_f (DFT + eFNV) + ΔF_vib (MLIP, 159 vs 160 atoms, harmonic + TI) + μ_I(T, p) (ideal-gas I₂, thermochemical tables); E_VBM(T) optional (DFT on MD snapshots); evaluate at the annealing temperature (300–350 °C), where ΔS_vib sets the vacancy population. **(3) MD diffusion tensor**: one V_I⁺, 160 atoms, about 400–450 K, 20–30 ns per strain (several runs), Arrhenius fit, compare with the master-equation tensor and the 10¹² Hz prefactor. Watch: no vacancy hops during TI, γ tilt pattern unchanged (else discard), VASP SCALEE setup for a harmonic reference (else own script) | Absolute E_f stays DFT (charged-cell energy zero and image terms need the DFT potential and eFNV); MLIP gives only local, cancelling quantities (barriers, site differences, ΔF_vib). Validation before use: γ–δ gap ±2 %, strain energies, E(8d) − E(4c), barriers 80 vs 160 atoms vs DFT (S2 0.326, S4 0.325 eV), phonon soft modes |
| 218619 MLFF probe result; 218643 round 1 submitted (7 Dec) | probe: γ 80 at., 300 K, 200 steps, 6.41 h, rank 0 0.77 GB, node peak 25 GB (ML estimate 0.58 GB) | **34 DFT steps of 200** (critical 22, threshold 11, learning 1; doabin T), 166 force-field steps (`interval` = ML_NMDINT spacing, and `accurate`; doabin F). DFT step about 11 min on average (max 20 min, SCF from scratch), force-field step 0.02 s. Round 1 (13 stages, 19,000 steps) submitted as 218643 (`ml_r1`, vasp643, CARRY_ML=1, ML_FROM=13_mlff/probe); estimate 400–800 DFT calls, 3–6 days. New folders uploaded (`upload_mlff2.tgz`), old s1–s7 removed on the cluster, 34 POTCARs. bc +2% x−1.50 rerun (218620) converged, E = −61.064543 eV |
| Plan: MACE comparison (7 Dec) | after rounds 1, 2a, 2b | Duy: see how VASP MLFF performs, then train MACE as well (also good for his profile). Convert `ML_ABN` (all DFT snapshots: energies, forces, stresses) to extxyz, train MACE on the same data on CPU on the cluster (days is acceptable; conda env `uma` exists, check torch + `mace-torch`), compare both models on the same tests (γ–δ gap ±2 %, strain energies, phonons, NEB barriers, MD diffusion). Optional: ask Arber et al. (Chem. Mater. 2025) for their PBEsol MACE model (γ + V_I) as a third comparison |
| 218643 round 1 killed by the memory guard (8 Dec) | started 05:07, a1 ran 3 min, a2 3 min; node28 75 GB used + 12 GB swap → STOPPED_SWAP, all ranks killed (signal 9), later stages ran without a force field and stopped | ML_LOGFILE estimate: **6.6 GB persistent per rank** with ML_MCONF 4000 × ML_MB 6000 (probe with defaults 1500 × 1500: 0.58 GB). Memory scales with ML_MCONF × ML_MB (factor 10.7 ≈ 6.6/0.58). Fix: **ML_MCONF 2500, ML_MB 2000** (factor 2.2 → about 1.3 GB per rank, about 55 GB per node) in build_vasp.py and all 34 INCARs. Round-1 folders cleaned to inputs, STOPPED_SWAP removed, resubmitted. Check the ML_LOGFILE estimate again before round 2b (159-atom cells may need more). A final refit with a larger ML_MB can run later on fewer ranks (ML_MODE = refit) |
| 218592 v_dec4 done: ±2% scans + γ→δ probe (6 Dec) | 99/100 runs (δ bc +2% x−1.50 missing; its scan fitted on 8 points). Energies appended to `06_strain/unit/energies.txt`, `06_strain/delta/energies_delta.txt`, new `06_strain/p100/unit/energies_eps2.txt`; `fit.txt`, `gamma_delta.txt`, `assets/strain_unit_Ec.png`, `assets/strain_gamma_delta.png` regenerated; probe energies `12_transform/probe_energies.txt` | **(001) ±2%:** c* +1.115 / −1.255%, strain energy 18.1 / 14.2 meV/f.u.; γ–δ gap coherent **86.5 / 84.0**, incoherent 96.8 / 93.0 meV/f.u. (0%: 78.8). **(100) ±2%:** a* +3.315 / −3.085%, strain energy 9.4 / 11.0 meV/f.u.; gap coherent **77.9 / 80.8**, incoherent 88.2 / 89.8. Trend from ±1% holds: (001) strain raises the gap by 5–8 meV/f.u. at ±2%; (100) changes it by −0.9 / +2.0. δ free-axis minima inside every window (ab +1.83/−1.59, ac +2.86/−2.14, bc +1.95/−1.52%). **γ intact at ±2%:** Pnma at symprec 0.01 and 0.05, Pb 6-coordinated, mean Pb–I–Pb 149.4 / 152.0° ((001) −2/+2), 150.4 / 150.8° ((100)), 151.1° at 0. Probe: E(09)−E(00) = −0.631 eV (expected −0.63), single smooth peak, +11.53 eV per 40-atom cell at image 05 (unrelaxed upper bound) |
| ±2% supercell inputs (6 Dec) | `build_vasp.py strain_super --eps -2 2` (c from the updated fit) → `06_strain/super/eps±2.0`; `strain_super100 --eps -2 2` (P100_DA ±2 = +3.315 / −3.085) → `06_strain/p100/super/eps±2.0`; perfect + V_I⁺ 4c + 8d each, 12 cells | Next: E_f and NEBs at ±2% |
| 218191 phonon probe (28 Nov) | 1 node, 40 cores | γ disp-001 0.92 h, rank 0 1.04 GB, node peak 24 GB. δ disp-001 4.09 h, 1.59 GB, node peak 41 GB. Full batch: 15 δ + 13 γ per chain → about 73 h per chain |
| 218030 small cells (18 Nov) | 145 of 145 finished | γ −0.5% scan and δ scans (3 planes × 5 ε × 9) in `06_strain/unit/energies.txt` (45 lines) and `06_strain/delta/energies_delta.txt` (135 lines) on the cluster; δ cells 8–15 min each, 12 GB/node |
| γ–δ against strain (18 Nov) | `tools/strain_gamma_delta.py` → `vasp/06_strain/gamma_delta.txt`, `assets/strain_gamma_delta.png`; c(−0.5%) = 12.4262 Å added to `unit/fit.txt` | All 180 cells converged. **E_γ − E_δ (meV/f.u.), coherent (most stable δ plane, ac): 80.7, 79.3, 78.8, 78.9, 79.8 at −1, −0.5, 0, +0.5, +1%; incoherent (δ relaxed): 83.5, 80.1, 78.8, 79.4, 82.0.** Minimum at ε = 0: ±1% biaxial strain makes γ slightly less stable in both limits (≤ 2 meV coherent, ≤ 5 meV incoherent) against a 79 meV gap. Strain cannot stabilise γ thermodynamically at this level; clamping must act kinetically. δ at ε = 0: the three planes agree within 0.03 meV/f.u. |
| 217963 S3, 217965 S5 | VASP NEB stage 2 (+1, 8d↔4c) | **Converged by 15 Nov**: S3 35 steps, highest image −485.52219 eV, **barrier 0.462 eV**; S5 24 steps, −485.63563 eV, **0.348 eV** (from E(4c) = −485.98408 eV). S4 (217964) still running, about 0.33 eV at step 33 |

**Incident, 9 Oct: jobs submitted without a memory check.** A std40 node has 92 GB. QE's estimate (printed in the first minute, `Estimated total dynamical RAM`) was 137 GB for the pristine and +1 supercells and 193 GB for the spin-polarised neutral ones. On one node the jobs ran out of memory: node32 showed 92 GB used plus 45 GB of swap, 92% of CPU time waiting on the disk, pw.x in state `D`. The +1 jobs were killed, the pristine one never finished its first SCF iteration. Fix: resubmit on 2 or 3 nodes; the job script takes the process count from the node list, so only `-l nodes=N:ppn=40` changes.

**Smallest cell first (14 Nov):** a method check (HSE, SOC, a new functional) starts in the smallest cell that answers the question, with memory taken from a matching small run; a supercell only if the small cell leaves a doubt. Lesson from the 160-atom HSE06+SOC jobs (217966–217968), which ran out of memory.

**Small cells (13 Nov):** unit cells, δ and reference phases go in ONE 4-node job with `vasp/run_multi.pbs` (one chain of folders per node, `CHAINS=<file>`), never as separate 1-node jobs. Senior asked again after jobs 217981–217985 were queued as five 1-node jobs.

**Node rule (from a senior, 10 Oct):** the std40 nodes are grouped in fours and most jobs take whole groups. Long jobs use 4 or 8 nodes; 1 or 3 nodes leave nodes of a group idle.

**Before every submission (memory checklist)**

1. Node limit: 92 GB per std40 node; plan for at most about 75 GB per node.
2. Job memory: from an earlier run of the same size, or start the job, read `grep "Estimated total dynamical RAM" *.out` within a minute or two, and stop it if total ÷ nodes is over about 75 GB.
3. Nodes = total ÷ 75 GB, rounded up. Spin-polarised (neutral) runs need about 1.4× the closed-shell ones.
4. After the start: `ssh <node> free -g`; swap use must stay near 0.
5. NEB: memory per image × images run at once (`-ni`). With about 136 GB per +1 image, running 7 images at once would need about 14 nodes; run fewer at a time, use fewer images, or test a lighter k-mesh first.

Submit command used for the five (9 Oct, old cluster layout; since 31 Oct the folders are `02_pristine` and `03_vacancies/q+1`, `03_vacancies/q0`):

```bash
PBS=~/cspbi3/run_qe.pbs
for d in pristine_222 q+1/vac_I_apical q+1/vac_I_equatorial q0/vac_I_apical q0/vac_I_equatorial; do
  name=$(echo "$d" | sed 's|/vac_I_|_|; s|pristine_222|pristine|; s|+|p|')
  (cd "$d" && qsub -N "$name" -l nodes=2:ppn=40 -l walltime=360:00:00 -v INPUT=relax.in,NK=2 "$PBS")   # use nodes=3 for the q0 jobs
done
```

The job runs in the folder `qsub` was typed in. Options on the `qsub` line override the script: `-N` the name, `-l walltime=` the limit, `-v INPUT=...,NK=...` the input file and k-point pools. The script's defaults (`vcrelax.in`, 4 pools, 72 h) suit the unit cell only.

## Decisions and why

| Decision | Reason |
|---|---|
| Unit-cell k-mesh kept at 4×4×3, not 4×4×4 | User's choice. 4×4×4 would match the 2×2×2 supercell mesh exactly. To be checked on the first step of `pristine_222` |
| NEB keeps the 2×2×2 supercell mesh, not 2×2×1 | 2×2×1 test on the relaxed +1 apical cell: forces 4× larger (0.031 eV/Å) and 1.8 meV/atom energy shift, so end points and barriers would change. Memory per process fell only from 1.71 to 1.50 GB, so the coarse mesh would save time (about 2×) but not nodes |
| Nodes per job: 2 for the pristine and +1 supercells, 3 for the neutral ones; from now on 4 or 8 | Memory: 137 GB (+1) and 193 GB (neutral, spin-polarised) do not fit one 92 GB node (incident, 9 Oct). Nodes come in groups of four, so long jobs take 4 or 8 to leave none idle |
| Five separate jobs, not one merged job | Same queue wait, run simultaneously, one failure does not stop the others |
| Walltime 360 h for supercells | Step time unknown; estimated a few hours per step. A killed job loses its run |
| Charge +1 first | Closed shell; the usual state of the iodine vacancy; least sensitive to spin-orbit coupling |
| Hop inputs removed from `build_defects.py` | Grouping hops by length may merge distinct hops. To be rebuilt after the literature is read |
| Tight relaxation done before building supercells | Soft result still had a and b drifting by 0.2 to 0.3% |
| All production runs with QE 6.5 on the cluster | One code version. QE 7.6 (laptop) and 6.5 gave the same total force on the same structure |
| No GitHub write access for Claude | User reviews and pushes every change |
| Scope extended (23 Oct): Part A defect thermodynamics, Part B diffusion, Part C surface | Supervisor's feedback: follow the group's earlier work (Xu 2017, Xu 2019, Zhou 2021): which defects dominate and in which charge state, then how fast they move. Slab stage kept as the novelty |
| Step 6 defect set: V_I, V_Pb, V_Cs, I_i (not all ~20 intrinsic defects) | These set the Fermi level and include the likely mobile species; full set only if the supervisor asks |
| Relaxations and NEB stay PBEsol without SOC; SOC (and HSE if affordable) as single points | Consistent with all runs so far and with paper A. Group's SI: barriers within 0.02 eV across PBE+SOC, HSE+SOC, HSE. But their compounds have no lead, so SOC is checked on our own cells |
| Potential alignment by core levels; image-charge term estimated separately | The group's method; image term for V_I⁺ about 0.06 eV (ε ≈ 18, L ≈ 19.5 Å) |
| Folders renumbered: 05 reference phases, 06 defect formation, 07 diffusion, 08–10 slab | Steps in the order they will be run; the old 05–07 slab folders were empty |
| Step 5 set: Cs, Pb, solid I₂, CsI, PbI₂ (vc-relax), plus an isolated I₂ molecule as a cross-check of μ_I | Elements and binaries bound the region in every published CsPbX₃ diagram. Same PBEsol settings as CsPbI₃; metals with MV smearing and a denser k-mesh. Cs₄PbI₆ and CsPb₂I₅ wait for a CIF (no structure database reachable from here) |
| CsPbI₃ energy for ΔH_f: perfect 160-atom supercell ÷ 32 | Same cell and k-mesh as the defect cells, so errors cancel |
| NEB on 4 std40 nodes: one image at a time (`-v NI=1,NK=2`) | Two images at once overflowed 92 GB nodes (88 GB + swap, 23 Oct). One image on 160 cores: about 40–50 GB per node, each step about 15% slower than two at once |
| VASP counterpart of steps 1–5 in `vasp/` (supervisor's request) | Same physics as QE (PBEsol, no SOC, same k-meshes, cells, sites and force limit); PAW Cs_sv, Pb_d, I at 500 eV as in Arber 2025, so barriers compare one-to-one. One build (vasp632vtst) for all steps because NEB needs VTST. LREAL = Auto only in the 159/160-atom cells. Memory measured on the first job of each kind |
| Solid I₂ as the iodine reference; the molecule only as a check | Standard choice. Solid lies 0.34 eV per atom below the molecule (measured sublimation about 0.32 eV): PBEsol binds the solid correctly without dispersion |

## Open checks

1. **Mesh consistency.** Passed on forces: `pristine_222` converged on its first SCF, so every force component was below 0.010 eV/Å. Pressure not printed in a `relax` run.
2. **Time per supercell step.** About 10 min per SCF iteration on 2 nodes; first SCF 17 iterations, about 3 h.
3. **Final-state energies.** Each hop end point is a vacancy on a neighbouring site and should match the corresponding vacancy energy to a few meV.
4. **Distinct hops.** Settled: 10 symmetry-distinct bulk hops, 6 short (S1–S6, 4.41–4.60 Å) and 4 long (L1–L4, 4.80–5.93 Å), from the tight structure. Checked by symmetry and by a neighbour-graph fingerprint (544 I–I pairs fall into 10 classes). Table and figure in the README.
5. **Finite-size error.** One vacancy per 96 iodine sites. Affects absolute formation energies; cancels in site differences and barriers. Needs a correction (and the dielectric constant) or one larger-cell test.
6. **Spin-orbit coupling.** Not included. Planned single-point check on the vacancy cells in step 6 (SOC moves the Pb-6p conduction band by about 1 eV, so transition levels may shift). Neutral (`q0`) results are the least reliable.
7. **Comparison with Arber 2025** (Chem. Mater. 37, 4416), now read and the anchor paper. It gives one barrier per type of path: 0.34 eV (8d–8d), 0.35 eV (8d–4c), about 0.77 eV (4c–4c), and 4c 0.03 eV above 8d; the charge state is not stated. Our +1 result (both relaxations done, 16 Oct): E(8d) − E(4c) = −1.06 meV, same sign as Arber (8d lower) but about 30× smaller. q0 (converged 21 Oct): E(8d) − E(4c) = +40.4 meV, apical lower, opposite in sign to Arber. Compare both against the +0.03 eV, since Arber's charge state is unclear. Caveat (16 Oct): Arber's relaxed cell is nearly square in-plane (8.68 / 8.71 Å, 0.3% apart), unlike experiment (8.58 / 8.86) and every other 0 K relaxation (LDA, PBEsol, SCAN, PBE: 4–13% apart; ours 7.2%, matching Seidu's PBEsol). Less tilt can change the 4c/8d difference, so their +0.03 eV may not be a clean benchmark. Table in `Literatures/literature_review.md`. Possible test: our +1 pair on their lattice.
8. **Shallow donor.** Neutral cells: magnetisation 0; Fermi level 1.56 eV (4c) and 1.68 eV (8d) above the pristine VBM; rough ε(+/0) = E(0) − E(+1) − E_VBM = 1.61 eV (4c), 1.65 eV (8d), gap about 1.6 eV. Uncorrected; proper value in step 6.
9. **Paper C formation energies.** Not compared yet: needs step 5–6 (chemical potentials, alignment). Expect differences of a few tenths of an eV from settings alone (PBE+D3, experimental cell, 80 atoms).
10. **Questions for the supervisor.** Defect set for step 6 (four or all intrinsic); SOC in relaxations or as single points; whether the cubic α no-tilt reference is wanted.

## Commands that work

Use single quotes around patterns containing `!` or `$` in an interactive shell.

Progress table for a variable-cell relaxation (change `n`; for fixed-cell `relax` there is no pressure line):

```bash
awk -v n=6 '
/^!/           {e=$5}
/Total force/  {f=$4}
/P=/           {i++; E[i]=e; F[i]=f; P[i]=$6}
END {
  printf "%5s %18s %10s %12s %10s %9s\n","step","energy (Ry)","dE (meV)","F (Ry/Bohr)","F (eV/A)","P (kbar)"
  for (k=(i>n?i-n+1:1); k<=i; k++)
    printf "%5d %18.8f %10.3f %12.6f %10.4f %9.2f\n", k, E[k], (k>1?(E[k]-E[k-1])*13605.7:0), F[k], F[k]*25.711, P[k]
}' vcrelax.out
```

"Total force" is over all atoms and is larger than the largest single component, which is what the convergence test uses. Largest component of the last force block (replace 20 by the number of atoms):

```bash
grep -E "atom +[0-9]+ +type" relax.out | tail -20 | awk '{for(i=7;i<=9;i++){v=($i<0)?-$i:$i;if(v>m)m=v}}END{printf "%.6f Ry/Bohr = %.4f eV/A\n",m,m*25.711}'
```

Other checks:

```bash
grep -c '^!' relax.out                                   # geometry steps done
grep -E "bfgs converged|JOB DONE|convergence NOT achieved" relax.out
grep -E "running on|K-points division|number of k points" relax.out
grep "WALL" relax.out | tail -1
cat <job_name>.o<job_number>                             # job log, appears when the job ends
```

Turn a finished vc-relax into an input with the final structure:

```bash
awk '/^CELL_PARAMETERS/{exit} {print}' vcrelax.in > relaxed.in
awk '/Begin final coordinates/{f=1;next} /End final coordinates/{f=0} f && !/volume|density/' vcrelax.out >> relaxed.in
printf "\nK_POINTS automatic\n4 4 3  0 0 0\n" >> relaxed.in
```

Rebuild the supercell and vacancy inputs (needs Python with NumPy and ASE; run in WSL):

```bash
python3 qe/03_vacancies/build_defects.py qe/01_unitcell/tight/unit_tight_relaxed.in --out qe --pseudo-dir /public/home/daomduy/cspbi3/pseudo_pbesol   # from the repository root
```

NEB launch line, for later (images in parallel with `-ni`):

```bash
module load intel/intel2020
mpirun -np "$NP" -machinefile "$PBS_NODEFILE" ~/apps/q-e-qe-6.5/bin/neb.x -ni <images> -inp neb.in > neb.out
```

## Units

| From | To | Multiply by |
|---|---|---|
| Ry/Bohr | eV/Å | 25.711 |
| Ry | eV | 13.6057 |
| kbar | GPa | 0.1 |

Forces are quoted in eV/Å with Ry/Bohr in brackets.

## Working conventions

- Claude asks before writing or changing anything in this folder, and adds no files unless asked.
- Figures share one style. The two in `assets/` are 2720 × 1280 px, transparent background, Pb `#7F77DD`, I `#D85A30`, Cs `#1D9E75`, bonds `#888780`. Plots use `project_figures.mplstyle` (kept outside this folder so far).
- Viewing structures: VESTA. Boundary and Orientation are in the top **Objects** menu. To see the cubic skeleton of the γ cell, hide Cs and I and project along [1 1 0].
- Other documents made along the way and kept outside this folder: a general computing guide, a workflow guide for the convergence and relaxation scripts, and the reading-notes template for the three papers.
