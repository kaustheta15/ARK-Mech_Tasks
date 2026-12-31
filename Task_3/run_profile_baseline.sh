#!/usr/bin/env bash
# Baseline-only diagnostic of existing checked profile meshes.
set -eu
shape=${1:-ellipsoidal}
case "$shape" in
    ellipsoidal) name=profile_ellipsoidal_fine_v2;;
    tangent_ogive) name=profile_tangent_ogive_fine_v1;;
    *) echo 'Usage: run_profile_baseline.sh ellipsoidal|tangent_ogive'; exit 2;;
esac
case_dir="$HOME/ARK_CFD/$name"
project='/mnt/c/Users/Kaustabh/OneDrive/Desktop/ARK Tasks/Task 3'
command -v rhoSimpleFoam >/dev/null || { echo 'Source OpenFOAM first.'; exit 1; }
cd "$case_dir"
grep -q 'Mesh OK' log.checkMesh || { echo 'Mesh not checked successfully.'; exit 1; }
if test -f COMPLETE; then echo "Already completed: $case_dir"; tail -n 15 log.rhoSimpleFoam; exit 0; fi
if test -e log.rhoSimpleFoam; then echo 'Previous solver log exists; preserving it. Review before any retry.'; exit 1; fi
printf 'Running baseline profile diagnostic: %s\n' "$case_dir"
set +e
rhoSimpleFoam > log.rhoSimpleFoam 2>&1
rc=$?
set -e
printf 'Solver exit status: %s\n' "$rc"
tail -n 32 log.rhoSimpleFoam
if test "$rc" -ne 0 || ! grep -q '^End' log.rhoSimpleFoam || ! test -d 2000; then
    echo 'Unfinished diagnostic; preserve results and inspect.'; exit 1
fi
printf '\nFinal force samples:\n'
find postProcessing/surfaceForces -name force.dat -exec tail -n 5 {} \;
printf '\nFinal near-wall values:\n'
find postProcessing/nearWall -name yPlus.dat -exec tail -n 3 {} \;
python3 "$project/inspect_diagnostic.py" "$case_dir" --previous 1900 --latest 2000
foamToVTK -latestTime > log.VTK 2>&1 || { tail -n 20 log.VTK; exit 1; }
touch COMPLETE
printf 'Completed numerical diagnostic: %s\n' "$case_dir"
