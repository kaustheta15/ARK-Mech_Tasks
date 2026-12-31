#!/usr/bin/env bash
# Mesh-only checks of the two new academic profile cases; no solver runs.
set -eu
src="$HOME/ARK_CFD/mesh_fine_v1"
project='/mnt/c/Users/Kaustabh/OneDrive/Desktop/ARK Tasks/Task 3'
command -v blockMesh >/dev/null || { echo 'Source OpenFOAM first.'; exit 1; }
for shape in ellipsoidal tangent_ogive; do
    dest="$HOME/ARK_CFD/profile_${shape}_fine_v1"
    if test -e "$dest"; then echo "Preserving existing $dest"; continue; fi
    mkdir "$dest" "$dest/constant"
    cp -a "$src/0" "$src/system" "$dest/"
    find "$src/constant" -maxdepth 1 -mindepth 1 ! -name polyMesh -exec cp -a '{}' "$dest/constant/" \;
    python3 "$project/prepare_curved_edges.py" "$shape" "$dest/system/blockMeshDict"
    echo "=== $shape ==="
    ( cd "$dest"; blockMesh > log.blockMesh 2>&1 && checkMesh > log.checkMesh 2>&1 ) || { echo 'Mesh command failed; logs retained'; tail -n 20 "$dest/log.blockMesh"; if test -f "$dest/log.checkMesh"; then tail -n 20 "$dest/log.checkMesh"; fi; exit 1; }
    tail -n 24 "$dest/log.checkMesh"
    if ! grep -q 'Mesh OK' "$dest/log.checkMesh"; then echo "Mesh checks failed; no solver launched: $dest"; exit 1; fi
    echo "Mesh check passed: $dest"
done
