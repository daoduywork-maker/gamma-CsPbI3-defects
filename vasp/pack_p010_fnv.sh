#!/bin/bash
# Pack the (010) supercell results for eFNV and the NEB set-up: CONTCAR, core potentials (last ionic step)
# and, for the perfect cell, EIGENVAL. Output: ~/cspbi3/vasp/fnv_p010.tgz (folders 08_fnv/p010_eps<e>/...)
cd ~/cspbi3/vasp
out=08_fnv_p010_pack; rm -rf $out; mkdir -p $out
for e in -2.0 -1.0 +1.0 +2.0; do
  s=06_strain/p010/super/eps$e
  for pair in "perfect:pristine" "vac_apical:q+1/vac_I_apical" "vac_equatorial:q+1/vac_I_equatorial"; do
    name=${pair%%:*}; src=$s/${pair#*:}
    d=$out/08_fnv/p010_eps$e/$name; mkdir -p $d
    cp $src/CONTCAR $d/
    grep -q "reached required accuracy" $src/OUTCAR && echo converged > $d/STATUS || echo NOT_converged > $d/STATUS
    grep "F=" $src/OSZICAR | tail -1 > $d/energy.txt
    awk '/average \(electrostatic\) potential at core/{f=1; n=0; delete L; next}
         f && /^ *$/ {if (n>0) f=0; next}
         f && /^ *[0-9]/ {n++; L[n]=$0}
         END {for (k=1;k<=n;k++) print L[k]}' $src/OUTCAR > $d/core_pot.txt
    [ $name = perfect ] && cp $src/EIGENVAL $d/
    echo "$d $(cat $d/STATUS) $(wc -l < $d/core_pot.txt) core lines"
  done
done
tar czf fnv_p010.tgz -C $out 08_fnv && ls -la fnv_p010.tgz
