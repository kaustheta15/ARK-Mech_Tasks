"""Render actual CalculiX results exported to VTK using Windows ParaView."""
from pathlib import Path
import csv
from paraview.simple import (
    LegacyVTKReader, GetActiveViewOrCreate, Show, Hide, Delete, ColorBy,
    GetColorTransferFunction, GetScalarBar, SaveScreenshot, WarpByVector,
    _DisableFirstRenderCameraReset,
)

_DisableFirstRenderCameraReset()
root=Path(__file__).resolve().parent
sim=root/'Simulations'
out=root/'Figures';out.mkdir(exist_ok=True)
rows=[r for r in csv.DictReader((root/'comparison_all_cases.csv').open()) if float(r['mesh_size_mm'])==2.0]
if len(rows)<5: raise RuntimeError('Expected at least five completed common-mesh cases')
stress_limit=max(float(r['max_nodal_vm_MPa']) for r in rows)
disp_limit=max(float(r['max_displacement_mm']) for r in rows)
view=GetActiveViewOrCreate('RenderView')
view.ViewSize=[850,650]
view.Background=[1,1,1]
view.CameraParallelProjection=1
view.CameraPosition=[180,-300,150]
view.CameraFocalPoint=[36,0,50]
view.CameraViewUp=[0,0,1]
view.CameraParallelScale=67
view.OrientationAxesVisibility=0

for row in rows:
    name=row['case']
    src=LegacyVTKReader(FileNames=[str(sim/(name+'.vtk'))]);src.UpdatePipeline()
    display=Show(src,view)
    ColorBy(display,('POINTS','NodalVonMises'))
    lut=GetColorTransferFunction('NodalVonMises')
    lut.ApplyPreset('Cool to Warm',True)
    lut.RescaleTransferFunction(0,stress_limit)
    display.SetScalarBarVisibility(view,True)
    bar=GetScalarBar(lut,view)
    bar.Title='von Mises (MPa)';bar.ComponentTitle='Nodal';bar.WindowLocation='Any Location'
    bar.Position=[0.82,0.12];bar.ScalarBarLength=0.7
    bar.TitleFontSize=12;bar.LabelFontSize=11
    SaveScreenshot(str(out/(name+'_stress.png')),view,ImageResolution=[850,650])
    display.SetScalarBarVisibility(view,False)

    if name=='baseline_2mm':
        ColorBy(display,None);display.Representation='Surface With Edges'
        display.DiffuseColor=[0.54,0.69,0.80];display.EdgeColor=[0.15,0.20,0.26]
        SaveScreenshot(str(out/'baseline_2mm_mesh.png'),view,ImageResolution=[850,650])
    Hide(src,view)
    warped=WarpByVector(Input=src);warped.Vectors=['POINTS','Displacement'];warped.ScaleFactor=1
    d=Show(warped,view)
    ColorBy(d,('POINTS','DisplacementMagnitude'))
    lut=GetColorTransferFunction('DisplacementMagnitude')
    lut.ApplyPreset('Cool to Warm',True);lut.RescaleTransferFunction(0,disp_limit)
    d.SetScalarBarVisibility(view,True)
    bar=GetScalarBar(lut,view);bar.Title='Displacement (mm)';bar.ComponentTitle='Magnitude';bar.WindowLocation='Any Location'
    bar.Position=[0.82,0.12];bar.ScalarBarLength=0.7;bar.TitleFontSize=12;bar.LabelFontSize=11
    SaveScreenshot(str(out/(name+'_displacement.png')),view,ImageResolution=[850,650])
    d.SetScalarBarVisibility(view,False);Hide(warped,view);Delete(warped);Delete(src)
    print('Rendered',name)
print('Shared contour maxima:',stress_limit,disp_limit)
