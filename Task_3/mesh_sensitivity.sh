#!/usr/bin/env bash
# Academic mesh-sensitivity runs. Never overwrite the verified baseline.
set -eu
level=${1:-coarse}
case "$level" in
    coarse) scale=0.75;;
    fine) scale=1.5;;
    extra) scale=2.0;;
    *) echo 'Usage: mesh_sensitivity.sh coarse|fine|extra'; exit 2;;
esac
src="$HOME/ARK_CFD/diagnostic.zT7URd"
case_dir="$HOME/ARK_CFD/mesh_${level}_v1"
command -v rhoSimpleFoam >/dev/null || { echo 'Source OpenFOAM first.'; exit 1; }
if test -f "$case_dir/COMPLETE"; then
    echo "Already completed: $case_dir; not rerunning."
    tail -n 12 "$case_dir/log.rhoSimpleFoam"
    exit 0
fi
if test -e "$case_dir"; then
    echo "Unfinished case exists; preserving it: $case_dir"
    exit 1
fi
mkdir "$case_dir" "$case_dir/constant"
cp -a "$src/0" "$src/system" "$case_dir/"
find "$src/constant" -maxdepth 1 -mindepth 1 ! -name polyMesh -exec cp -a '{}' "$case_dir/constant/" \;
cd "$case_dir"
python3 - "$scale" <<'PY'
from pathlib import Path
import sys,re
scale=float(sys.argv[1]); p=Path('system/blockMeshDict'); text=p.read_text()
pattern=r'(\bhex\s*\([^)]*\)\s*)\((\d+)\s+(\d+)\s+1\)(\s*simpleGrading)'
counts=[]
def edit(m):
    nx=round(int(m[2])*scale); nr=round(int(m[3])*scale);counts.append(nx*nr)
    return f'{m[1]}({nx} {nr} 1){m[4]}'
text,n=re.subn(pattern,edit,text);assert n==5, f'Expected 5 original blocks; found {n}'
p.write_text(text);print('Target cells:',sum(counts))
PY
cat > system/controlDict <<'EOF'
FoamFile
{
    version 2.0;
    format ascii;
    class dictionary;
    object controlDict;
}
application rhoSimpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 2000;
deltaT 1;
writeControl timeStep;
writeInterval 100;
purgeWrite 2;
writeFormat ascii;
writePrecision 8;
runTimeModifiable false;
functions
{
    surfaceForces
    {
        type forces;
        libs ("libforces.so");
        patches (nose);
        p p;
        U U;
        rho rho;
        pRef 101325;
        CofR (0 0 0);
        writeFields false;
        log true;
        executeControl timeStep;
        executeInterval 20;
        writeControl timeStep;
        writeInterval 20;
    }
    nearWall
    {
        type yPlus;
        libs (fieldFunctionObjects);
        log true;
        executeControl timeStep;
        executeInterval 100;
        writeControl timeStep;
        writeInterval 100;
    }
}
EOF
printf 'Running %s mesh case: %s\n' "$level" "$case_dir"
blockMesh > log.blockMesh 2>&1 || { tail -n 25 log.blockMesh; exit 1; }
checkMesh > log.checkMesh 2>&1 || { tail -n 25 log.checkMesh; exit 1; }
grep -q 'Mesh OK' log.checkMesh || { tail -n 25 log.checkMesh; exit 1; }
tail -n 12 log.checkMesh
set +e
rhoSimpleFoam > log.rhoSimpleFoam 2>&1
rc=$?
set -e
printf 'Solver exit status: %s\n' "$rc"
tail -n 32 log.rhoSimpleFoam
if test "$rc" -ne 0 || ! grep -q '^End' log.rhoSimpleFoam || ! test -d 2000; then
    echo "Incomplete run. Preserve logs; inspect before retry. Case: $case_dir";exit 1
fi
printf '\nSaved force samples:\n'
find postProcessing/surfaceForces -name force.dat -exec tail -n 5 {} \;
printf '\nSaved near-wall samples:\n'
find postProcessing/nearWall -name yPlus.dat -exec tail -n 3 {} \;
python3 '/mnt/c/Users/Kaustabh/OneDrive/Desktop/ARK Tasks/Task 3/inspect_diagnostic.py' "$case_dir" --previous 1900 --latest 2000
foamToVTK -latestTime > log.VTK 2>&1 || { tail -n 20 log.VTK; exit 1; }
# Marker means solver and export finished, not a validation or acceptance criterion.
touch COMPLETE
printf 'Completed numerical run: %s\n' "$case_dir"
