#!/usr/bin/env bash
# Isolated academic mesh-quality diagnostic; no solver run.
set -eu
src="$HOME/ARK_CFD/profile_ellipsoidal_fine_v1"
dest="$HOME/ARK_CFD/profile_ellipsoidal_fine_v2"
command -v blockMesh >/dev/null || { echo 'Source OpenFOAM first.'; exit 1; }
if test -e "$dest"; then echo "Preserving existing case: $dest"; exit 1; fi
mkdir "$dest" "$dest/constant"
cp -a "$src/0" "$src/system" "$dest/"
find "$src/constant" -maxdepth 1 -mindepth 1 ! -name polyMesh -exec cp -a '{}' "$dest/constant/" \;
cd "$dest"
python3 - <<'PY'
from pathlib import Path
import math,re
p=Path('system/blockMeshDict');s=p.read_text()
assert 'polyLine 1 6' in s and 'polyLine 1 8' in s
# Mildly bow the upstream shared block interface toward the inlet near the axis.
# This changes mesh distribution only, not the physical wall or outer boundary.
angle=math.radians(2.5);lines=[]
for sign,end in [(-1,2),(1,4)]:
    lines.extend([f'    polyLine 1 {end}','    ('])
    for i in range(1,240):
        r=(i/240)**2
        x=-0.08*(1-math.exp(-r/0.06))*math.exp(-r/0.25)*(1-r)
        lines.append(f'        ({x:.12g} {r*math.cos(angle):.12g} {sign*r*math.sin(angle):.12g})')
    lines.append('    )')
assert re.search(r'\bedges\s*\(',s)
s=re.sub(r'(\bedges\s*\()',lambda m:m.group(1)+'\n'+'\n'.join(lines),s,count=1)
p.write_text(s)
PY
blockMesh > log.blockMesh 2>&1 || { tail -n 30 log.blockMesh; exit 1; }
checkMesh > log.checkMesh 2>&1 || { tail -n 30 log.checkMesh; exit 1; }
tail -n 28 log.checkMesh
printf 'Case: %s\n' "$dest"
