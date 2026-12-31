#!/usr/bin/env python3
"""Initialize the validated educational CFD mesh for a short solver smoke test.

This is not a production/converged result. No ranking or drag extraction.
"""

import argparse
import math
import shutil
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("--case", required=True, type=Path)
case = parser.parse_args().case.expanduser()
if not (case / "constant/polyMesh/boundary").is_file():
    raise SystemExit("Generate and check the mesh before initializing fields.")
zero = case / "0"
if zero.exists() and any(zero.iterdir()):
    raise SystemExit("Refusing to overwrite existing initial fields.")
zero.mkdir(exist_ok=True)
system = case / "system"
constant = case / "constant"
backup = case / "mesh_check_settings"
backup.mkdir(exist_ok=True)
for name in ("controlDict", "fvSchemes", "fvSolution"):
    src = system / name
    if src.exists() and not (backup / name).exists():
        shutil.copy2(src, backup / name)


def write(path, body, cls="dictionary"):
    header = f"FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {cls};\n    object {path.name};\n}}\n\n"
    path.write_text(header + body.strip() + "\n", encoding="ascii")


# Given reference conditions; provisional turbulence intensity and length
# scale are numerical starting assumptions, not measured conditions.
v = 500000 * 1.7894e-5 / (1.225 * 0.1)
p0, t0 = 101325, 288.15
k = 1.5 * (0.01 * v) ** 2
omega = math.sqrt(k) / (0.09 ** 0.25 * 0.007)
uval = f"({v:.9g} 0 0)"
walls = ("nose", "afterbody", "base")


def field(name, dims, value, inlet, outlet, farfield, wall, vector=False):
    b = {"inlet": inlet, "outlet": outlet, "farfield": farfield}
    b.update({w: wall for w in walls})
    b.update({"wedgeMinus": "type wedge;", "wedgePlus": "type wedge;", "axis": "type empty;"})
    boundary = "\n".join(f"    {p}\n    {{\n        {s}\n    }}" for p, s in b.items())
    write(zero / name, f"dimensions [{dims}];\ninternalField uniform {value};\nboundaryField\n{{\n{boundary}\n}}", "volVectorField" if vector else "volScalarField")


def fixed(x):
    return f"type fixedValue; value uniform {x};"


def inlet_outlet(x):
    return f"type inletOutlet; inletValue uniform {x}; value uniform {x};"


field("U", "0 1 -1 0 0 0 0", uval, fixed(uval),
      f"type pressureInletOutletVelocity; value uniform {uval};", fixed(uval), "type noSlip;", True)
field("p", "1 -1 -2 0 0 0 0", p0, "type zeroGradient;", fixed(p0),
      "type zeroGradient;", "type zeroGradient;")
field("T", "0 0 0 1 0 0 0", t0, fixed(t0), inlet_outlet(t0), fixed(t0), "type zeroGradient;")
field("k", "0 2 -2 0 0 0 0", k, fixed(k), inlet_outlet(k), fixed(k),
      f"type kqRWallFunction; value uniform {k};")
field("omega", "0 0 -1 0 0 0 0", omega, fixed(omega), inlet_outlet(omega), fixed(omega),
      f"type omegaWallFunction; value uniform {omega};")
calc = "type calculated; value uniform 0;"
field("nut", "0 2 -1 0 0 0 0", 0, calc, calc, calc, "type nutkWallFunction; value uniform 0;")
field("alphat", "1 -1 -1 0 0 0 0", 0, calc, calc, calc,
      "type compressible::alphatWallFunction; Prt 0.85; value uniform 0;")

write(constant / "thermophysicalProperties", """
thermoType
{
    type hePsiThermo;
    mixture pureMixture;
    transport const;
    thermo hConst;
    equationOfState perfectGas;
    specie specie;
    energy sensibleEnthalpy;
}
mixture
{
    specie { molWeight 28.965; }
    thermodynamics { Cp 1004.5; Hf 0; }
    transport { mu 1.7894e-5; Pr 0.71; }
}
""")
write(constant / "turbulenceProperties", """
simulationType RAS;
RAS
{
    RASModel kOmegaSST;
    turbulence on;
    printCoeffs on;
}
""")
write(system / "controlDict", """
application rhoSimpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 50;
deltaT 1;
writeControl timeStep;
writeInterval 50;
writeFormat ascii;
writePrecision 8;
runTimeModifiable true;
""")
write(system / "fvSchemes", """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss upwind;
    div(phi,h) bounded Gauss upwind;
    div(phi,e) bounded Gauss upwind;
    div(phi,k) bounded Gauss upwind;
    div(phi,omega) bounded Gauss upwind;
    div(phi,K) bounded Gauss upwind;
    div(phi,Ekp) bounded Gauss upwind;
    div(phi,p) bounded Gauss upwind;
    div(phid,p) Gauss upwind;
    div((phi|interpolate(rho)),p) Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
    div((muEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
wallDist { method meshWave; }
""")
write(system / "fvSolution", """
solvers
{
    p
    {
        solver GAMG;
        tolerance 1e-7;
        relTol 0.05;
        smoother GaussSeidel;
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
}
relaxationFactors
{
    fields { p 0.3; rho 0.5; }
    equations { U 0.5; h 0.5; e 0.5; k 0.5; omega 0.5; }
}
""")
print(f"Initialized 50-iteration solver smoke test: {case}")
print(f"Prescribed inlet velocity: {v:.6f} m/s")
print("Check the solver log. Results are provisional, not converged CFD evidence.")
