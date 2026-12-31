#!/usr/bin/env bash
# Read saved diagnostic fields in a fresh copy; original case is untouched.
set -eu
src="$HOME/ARK_CFD/diagnostic.zT7URd"
command -v rhoSimpleFoam >/dev/null || { echo 'Source OpenFOAM first.'; exit 1; }
for folder in 0 1900 2000 constant system; do
    test -d "$src/$folder" || { echo "Missing $src/$folder"; exit 1; }
done
case_dir=$(mktemp -d "$HOME/ARK_CFD/postcheck.XXXXXX")
cp -a "$src/0" "$src/1900" "$src/2000" "$src/constant" "$src/system" "$case_dir/"
cd "$case_dir"
cat >> system/controlDict <<'EOF'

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
    }
    nearWall
    {
        type yPlus;
        libs (fieldFunctionObjects);
        log true;
    }
}
EOF
printf 'Isolated postprocessing case: %s\n' "$case_dir"
set +e
rhoSimpleFoam -postProcess -time '1900,2000' > log.postcheck 2>&1
rc=$?
set -e
printf 'Exit status: %s\n' "$rc"
tail -n 45 log.postcheck
printf 'Postprocessing output files:\n'
if test -d postProcessing; then find postProcessing -type f -name '*.dat' -print; fi
printf 'Case: %s\n' "$case_dir"
exit "$rc"
