# ARK Task 4 — Structural analysis deliverables

This package documents the prescribed academic equivalent-static loading study. Open `Task_4_Structural_Analysis_Report.pdf` first; `Baseline_dimensioned_sketch.pdf` is the supporting dimensioned sketch. The source CSV records all 13 completed solves, including four baseline mesh sizes and two refined alternatives.

- `.FCStd`: baseline and seven alternate CAD models (FreeCAD 26.3).
- `Simulations/`: partitioned STEP geometry, Gmsh meshes, CalculiX inputs, genuine solver results and logs, machine-readable setup/results, and VTK visualization files. `.inp` and `.frd` are the substitute solver deliverables; no ANSYS `.wbpz` was created.
- `Figures/`: computed stress/displacement contours and medium baseline mesh image, common scales.
- Python/PowerShell scripts: recorded workflow. Executable paths are specific to the original computer and can be overridden where supported. No rerun is necessary to inspect the results.

All 13 static solves reached the full 100 N prescribed load. Seven alternatives satisfy the mass restriction, but none meets the nominal elastic yield threshold. The interpretation is deliberately limited to a comparative academic simulation, not a physical safety or flightworthiness assessment. The ANSYS software substitution needs selection-team acceptance. Review the report assumptions and results before submission.
