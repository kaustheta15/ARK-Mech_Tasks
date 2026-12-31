#!/usr/bin/env python3
"""Create an educational axisymmetric CFD starter mesh. No solver results.

The case is deliberately mesh-only, so blockMesh/checkMesh can be checked
before setting up flow equations and boundary fields.
"""

import argparse
import math
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("--case", required=True, type=Path)
args = parser.parse_args()
case = args.case.expanduser()
if case.exists():
    raise SystemExit(f"Refusing to overwrite existing case: {case}")

system = case / "system"
system.mkdir(parents=True)

# Coordinates in metres. Starter domain assumptions, not convergence results.
L, D = 0.2, 0.1
R, after = 1.0, 0.2
radius = D / 2
upstream, downstream = -1.0, L + after + 1.5
half_angle = math.radians(2.5)

vertices = []
vertex_ids = {}
blocks = []
patches = {name: [] for name in (
    "inlet", "outlet", "farfield", "nose", "afterbody", "base",
    "wedgeMinus", "wedgePlus", "axis",
)}


def vertex(x, r, sign):
    key = (x, r, sign if r else 0)
    if key not in vertex_ids:
        vertex_ids[key] = len(vertices)
        vertices.append((x, r * math.cos(half_angle), sign * r * math.sin(half_angle)))
    return vertex_ids[key]


def add_block(x0, x1, r0, r1, t0, t1, nx, nr, gx, gr, boundary):
    """One four-corner radial/axial block extruded through the wedge."""
    corners = [(x0, r0), (x1, r1), (x1, t1), (x0, t0)]
    v = [vertex(x, r, s) for s in (-1, 1) for x, r in corners]
    blocks.append((v, (nx, nr, 1), (gx, gr, 1)))
    faces = {
        "left": (0, 4, 7, 3), "right": (1, 2, 6, 5),
        "bottom": (0, 1, 5, 4), "top": (3, 7, 6, 2),
        "minus": (0, 3, 2, 1), "plus": (4, 5, 6, 7),
    }
    for face, patch in {**boundary, "minus": "wedgeMinus", "plus": "wedgePlus"}.items():
        patches[patch].append(tuple(v[i] for i in faces[face]))


add_block(upstream, 0, 0, 0, R, R, 60, 80, 0.10, 100,
          {"left": "inlet", "bottom": "axis", "top": "farfield"})
add_block(0, L, 0, radius, R, R, 60, 80, 1, 100,
          {"bottom": "nose", "top": "farfield"})
add_block(L, L + after, radius, radius, R, R, 60, 80, 1, 100,
          {"bottom": "afterbody", "top": "farfield"})
add_block(L + after, downstream, radius, radius, R, R, 100, 80, 10, 100,
          {"right": "outlet", "top": "farfield"})
add_block(L + after, downstream, 0, 0, radius, radius, 100, 20, 10, 1,
          {"left": "base", "right": "outlet", "bottom": "axis"})


def header(name):
    return f"FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class dictionary;\n    object {name};\n}}\n\n"


def fmt(values):
    return "(" + " ".join(f"{n:.12g}" for n in values) + ")"


patch_type = {"nose": "wall", "afterbody": "wall", "base": "wall",
              "wedgeMinus": "wedge", "wedgePlus": "wedge", "axis": "empty"}
lines = [header("blockMeshDict"), "scale 1;", "vertices\n("]
lines.extend("    " + fmt(v) for v in vertices)
lines.append(");\nblocks\n(")
lines.extend(f"    hex {fmt(v)} {fmt(n)} simpleGrading {fmt(g)}" for v, n, g in blocks)
lines.append(");\nedges ();\nboundary\n(")
for name, faces in patches.items():
    lines += [f"    {name}", "    {", f"        type {patch_type.get(name, 'patch')};", "        faces\n        ("]
    lines += ["            " + fmt(face) for face in faces]
    lines += ["        );", "    }"]
lines.append(");\nmergePatchPairs ();\n")
(system / "blockMeshDict").write_text("\n".join(lines), encoding="ascii")
(system / "controlDict").write_text(header("controlDict") + """application rhoSimpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 1;
deltaT 1;
writeControl timeStep;
writeInterval 1;
""", encoding="ascii")
print(f"Created mesh-only starter case: {case}")
print("Run blockMesh and checkMesh; this is not a converged mesh or a CFD solution.")
