"""Create a topology-only analysis copy with the prescribed underside face.

Splitting the final 10 mm cylinder into its upper/lower curved surfaces
does not alter the baseline solid volume. No physical certification implied.
"""
import math
from pathlib import Path
import FreeCAD as App
import Part

out = Path(__file__).resolve().parent / "Simulations"
out.mkdir(exist_ok=True)
step = out / "baseline_partitioned.step"
if step.exists():
    raise RuntimeError("Analysis geometry already exists; refusing overwrite")

V = App.Vector
top, a, b = V(0, 0, 100), V(0, 0, 10), V(10, 0, 0)
m = V(10*(1-math.sqrt(0.5)), 0, 10*(1-math.sqrt(0.5)))
path = Part.Wire([Part.makeLine(top, a), Part.Arc(a, m, b).toShape(), Part.makeLine(b, V(70, 0, 0))])
profile = Part.Wire([Part.makeCircle(5, top, V(0, 0, 1))])
main = path.makePipeShell([profile], True, False)


def half(sign):
    a, b, m = V(70, 5, 0), V(70, -5, 0), V(70, 0, 5*sign)
    return Part.Face(Part.Wire([Part.Arc(a, m, b).toShape(), Part.makeLine(b, a)])).extrude(V(10, 0, 0))


shape = main.fuse([half(1), half(-1)])
if not shape.isValid() or len(shape.Solids) != 1:
    raise RuntimeError("Partitioned geometry is not a valid single solid")
expected = math.pi * 25 * (160 + 5*math.pi)
assert abs(shape.Volume-expected) < 0.001*expected
load_faces = []
fixed_faces = []
for i, face in enumerate(shape.Faces, 1):
    b = face.BoundBox
    if 69.99 < b.XMin < 70.01 and b.XMax > 79.99 and b.ZMin < -4.99 and b.ZMax < 0.01:
        load_faces.append(i)
    if abs(b.ZMin-100) < 0.001 and abs(b.ZMax-100) < 0.001:
        fixed_faces.append(i)
    print(f"Face {i}: area={face.Area:.4f}, x=[{b.XMin:.3f},{b.XMax:.3f}], z=[{b.ZMin:.3f},{b.ZMax:.3f}]")
assert len(load_faces) == len(fixed_faces) == 1, (load_faces, fixed_faces)
assert abs(shape.Faces[load_faces[0]-1].Area - 50*math.pi) < 0.01
shape.exportStep(str(step))
print(f"PARTITION_OK: volume={shape.Volume:.6f}; fixed={fixed_faces}; load={load_faces}")
