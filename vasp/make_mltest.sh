#!/bin/bash
# Test C (18 Dec): does the round-2a force field reproduce the DFT NEB barriers?
# Builds 14_mltest/: refit (ML_ABN of c3_vac_100_p2 -> ML_FFN) and ML single points on every converged
# NEB image (0 %: S1-S6, L3; (001) and (100) +-2 %: S1, S2, S4, S5), with the DFT reference energies and forces.
# Run from ~/cspbi3/vasp after extracting upload_mltest.tgz. Writes 14_mltest/dirs.txt for the job.
set -e
cd ~/cspbi3/vasp
T=14_mltest; mkdir -p $T/refit
SRC=13_mlff/c3_vac_100_p2
cp $SRC/ML_ABN $T/refit/ML_AB
cp $SRC/POSCAR $SRC/KPOINTS $SRC/POTCAR $T/refit/
cp mltest_templates/INCAR_refit $T/refit/INCAR
: > $T/dft_energies.txt
echo "$T/refit" > $T/dirs.txt
add() {   # $1 = test name, $2 = converged NEB folder
  [ -d "$2" ] || { echo "missing $2"; return; }
  for i in 00 01 02 03 04 05; do
    d=$T/$1_$i; mkdir -p $d
    src=$2/$i/CONTCAR; [ -s $src ] || src=$2/$i/POSCAR
    n=$(sed -n 7p $src | awk '{s=0; for (k=1;k<=NF;k++) s+=$k; print s}')
    head -n $((8+n)) $src > $d/POSCAR                      # positions only: NEB CONTCARs carry NaN velocities
    cp mltest_templates/INCAR_run $d/INCAR; cp $2/KPOINTS $d/; cp $T/refit/POTCAR $d/   # Cs Pb I, same order everywhere
    ln -sf ../refit/ML_FFN $d/ML_FF
    E=NA
    [ -s $2/$i/OSZICAR ] && E=$(grep "F=" $2/$i/OSZICAR | tail -1 | awk '{print $5}')
    [ "$E" = NA ] && [ -s $2/$i/OUTCAR ] && E=$(grep "free  energy   TOTEN" $2/$i/OUTCAR | tail -1 | awk '{print $5}')
    echo "$1 $i $E" >> $T/dft_energies.txt
    if [ -s $2/$i/OUTCAR ]; then   # last force block of the DFT image
      awk '/TOTAL-FORCE/{f=1; n=0; next} f && /^ -----/{if (n>0) f=0; next} f{n++; L[n]=$0} END{for (k=1;k<=n;k++) print L[k]}' $2/$i/OUTCAR > $d/dft_forces.txt
    fi
    echo $d >> $T/dirs.txt
  done
}
for h in S1 S2 S3 S4 S5 S6 L3; do add p0_$h 04_bulk_neb/q+1/$h; done
for e in -2.0 +2.0; do
  for h in S1 S2 S4 S5; do
    add c${e}_$h 06_strain/neb/eps$e/q+1/$h
    add a${e}_$h 06_strain/p100/neb/eps$e/q+1/$h
  done
done
tail -n +2 $T/dirs.txt | tr "\n" " " > $T/dirs_run.txt   # one line: qsub -v stops at a newline
echo "folders: $(wc -l < $T/dirs.txt)   DFT energies found: $(grep -vc ' NA$' $T/dft_energies.txt) of $(wc -l < $T/dft_energies.txt)"
grep ' NA$' $T/dft_energies.txt | head
