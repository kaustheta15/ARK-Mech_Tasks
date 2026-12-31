"""Build the academic landing-skid baseline in FreeCAD's Python console.

The 90 and 70 mm values are interpreted as straight tangent lengths, with
the 10 mm centreline radius bend additional. This interpretation is recorded.
"""

import math
from pathlib import Path
import FreeCAD as App
import Part

out = Path(__file__).resolve().parent
fcstd = out / "baseline_landing_skid.FCStd"
step = out / "baseline_landing_skid.step"
if fcstd.exists() or step.exists():
    raise RuntimeError("Refusing to overwrite an existing baseline CAD file")

leg, runner, bend, diameter = 90.0, 70.0, 10.0, 10.0
V = App.Vector
top = V(0, 0, leg + bend)
start_arc = V(0, 0, bend)
mid_arc = V(bend * (1 - math.sqrt(0.5)), 0, bend * (1 - math.sqrt(0.5)))
end_arc = V(bend, 0, 0)
load_start = V(bend + runner - 10.0, 0, 0)
end = V(bend + runner, 0, 0)
path = Part.Wire([
    Part.makeLine(top, start_arc),
    Part.Arc(start_arc, mid_arc, end_arc).toShape(),
    Part.makeLine(end_arc, load_start),
    Part.makeLine(load_start, end),
])
profile = Part.Wire([Part.makeCircle(diameter / 2, top, V(0, 0, 1))])
shape = path.makePipeShell([profile], True, False)
expected = math.pi * (diameter / 2) ** 2 * (leg + runner + math.pi * bend / 2)
if not shape.isValid() or len(shape.Solids) != 1:
    raise RuntimeError("Baseline sweep failed valid-single-solid check")
if abs(shape.Volume - expected) > expected * 0.001:
    raise RuntimeError("Baseline volume differs from analytic volume by >0.1%")

doc = App.newDocument("ARK_LandingSkid_Baseline")
obj = doc.addObject("Part::Feature", "LandingSkid")
obj.Label = "Baseline landing skid (solid circular section)"
obj.Shape = shape
for key, value in (("StraightLeg", leg), ("StraightRunner", runner), ("BendRadius", bend), ("SectionDiameter", diameter)):
    obj.addProperty("App::PropertyLength", key, "Design dimensions")
    setattr(obj, key, value)
    obj.setEditorMode(key, 1)
obj.addProperty("App::PropertyString", "DimensionInterpretation", "Design dimensions")
obj.DimensionInterpretation = "90/70 mm tangent-to-end straight lengths, plus 10 mm radius bend"
centreline = doc.addObject("Part::Feature", "Centerline")
centreline.Label = "Sweep centerline (includes end load-region split)"
centreline.Shape = path
doc.recompute()
if App.GuiUp:
    centreline.ViewObject.Visibility = False
doc.saveAs(str(fcstd))
shape.exportStep(str(step))
print(f"VALID SOLID: {len(shape.Solids)}; volume={shape.Volume:.6f} mm^3; analytic={expected:.6f} mm^3")
print(f"Centerline length: {path.Length:.6f} mm; faces={len(shape.Faces)}")
for i, face in enumerate(shape.Faces, 1):
    b = face.BoundBox
    print(f"Face {i}: area {face.Area:.4f}; X [{b.XMin:.3f},{b.XMax:.3f}]; Z [{b.ZMin:.3f},{b.ZMax:.3f}]")
App.closeDocument(doc.Name)
