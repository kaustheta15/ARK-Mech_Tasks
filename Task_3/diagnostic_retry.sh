#!/usr/bin/env bash
# Isolated numerical diagnostic only; not a validated CFD solution.
set -eu
src="$HOME/ARK_CFD/baseline_conical"
command -v rhoSimpleFoam >/dev/null || { echo 'Load the OpenFOAM environment first.'; exit 1; }
for subdir in 0 constant system; do
    test -d "$src/$subdir" || { echo "Missing: $src/$subdir"; exit 1; }
done
case_dir=$(mktemp -d "$HOME/ARK_CFD/diagnostic.XXXXXX")
cp -a "$src/0" "$src/constant" "$src/system" "$case_dir/"
cd "$case_dir"
cat > system/fvSolution <<'EOF'
FoamFile
{
    version 2.0;
    format ascii;
    class dictionary;
    object fvSolution;
}
solvers
{
    p
    {
        solver GAMG;
        smoother GaussSeidel;
        tolerance 1e-7;
        relTol 0.01;
        maxIter 200;
    }
    "(U|h|e|k|omega)"
    {
        solver smoothSolver;
        smoother symGaussSeidel;
        tolerance 1e-8;
        relTol 0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent no;
    pMinFactor 0.1;
    pMaxFactor 2;
}
relaxationFactors
{
    fields { p 0.3; rho 0.01; }
    equations { U 0.3; h 0.3; e 0.3; k 0.3; omega 0.3; }
}
EOF
python3 - <<'PY'
from pathlib import Path
p=Path('system/fvSchemes')
s=p.read_text()
old='gradSchemes { default Gauss linear; }'
assert old in s, 'Unexpected fvSchemes; no change made.'
p.write_text(s.replace(old, '''gradSchemes
{
    default Gauss linear;
    grad(U) cellLimited Gauss linear 1;
    grad(k) cellLimited Gauss linear 1;
    grad(omega) cellLimited Gauss linear 1;
}'''))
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
endTime 100;
deltaT 1;
writeControl timeStep;
writeInterval 100;
writeFormat ascii;
writePrecision 8;
runTimeModifiable false;
EOF
printf 'Isolated diagnostic case: %s\n' "$case_dir"
set +e
rhoSimpleFoam > log.rhoSimpleFoam 2>&1
rc=$?
set -e
printf 'Solver exit status: %s\n' "$rc"
tail -n 30 log.rhoSimpleFoam
printf 'Case: %s\n' "$case_dir"
printf 'Diagnostic result only. No convergence or performance claims.\n'
exit "$rc"
