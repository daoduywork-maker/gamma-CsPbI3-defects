#!/bin/bash
# After the job: collect ML step-1 energies and forces plus the DFT references into mltest_results.tgz
cd ~/cspbi3/vasp/14_mltest
: > ml_energies.txt
for d in $(tail -n +2 dirs.txt); do
  b=$(basename $d)
  [ -s $b/OSZICAR ] && echo "$b $(grep 'F=' $b/OSZICAR | head -1 | awk '{print $5}')" >> ml_energies.txt
  [ -s $b/OUTCAR ] && awk '/TOTAL-FORCE/{f=1; n=0; next} f && /^ -----/{if (n>0) {f=0; exit}; next} f{print}' $b/OUTCAR > $b/ml_forces.txt
done
tar czf ~/cspbi3/vasp/mltest_results.tgz ml_energies.txt dft_energies.txt */dft_forces.txt */ml_forces.txt refit/ML_LOGFILE 2>/dev/null
ls -la ~/cspbi3/vasp/mltest_results.tgz
