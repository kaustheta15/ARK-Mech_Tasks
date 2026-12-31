"""Render the saved baseline diagnostic fields; not a validation of mesh accuracy."""
from pathlib import Path
import json
from paraview.simple import (XMLUnstructuredGridReader, Slice, GetActiveViewOrCreate, Show, ColorBy, GetColorTransferFunction, GetScalarBar, SaveScreenshot, _DisableFirstRenderCameraReset)

_DisableFirstRenderCameraReset()
root=Path(__file__).resolve().parent
src=root/'Simulations'/'baseline_diagnostic_2000'/'VTK'/'diagnostic.zT7URd_2000'/'internal.vtu'
assert src.is_file(),src
out=root/'Figures';out.mkdir(exist_ok=True)
r=XMLUnstructuredGridReader(FileName=[str(src)]);r.UpdatePipeline()
section=Slice(Input=r);section.SliceType='Plane';section.SliceType.Origin=[0,0,0];section.SliceType.Normal=[0,0,1];section.UpdatePipeline()
print('Source cells',r.GetDataInformation().GetNumberOfCells(),'slice cells',section.GetDataInformation().GetNumberOfCells())
print('Source cell arrays',list(r.CellData.keys()),'point arrays',list(r.PointData.keys()))
view=GetActiveViewOrCreate('RenderView');view.ViewSize=[1200,650];view.UseColorPaletteForBackground=0;view.Background=[1,1,1];view.OrientationAxesVisibility=0
view.CameraParallelProjection=1;view.CameraPosition=[0.45,0.49,4];view.CameraFocalPoint=[0.45,0.49,0];view.CameraViewUp=[0,1,0];view.CameraParallelScale=0.86
vis=Show(section,view);vis.Representation='Surface'
summary={}
for name,title,unit,component,preset in [('p','Absolute pressure','Pa',None,'Cool to Warm'),('U','Velocity magnitude','m/s','Magnitude','Cool to Warm'),('T','Temperature','K',None,'Cool to Warm')]:
    assert name in section.CellData.keys(),name
    if component: ColorBy(vis,('CELLS',name,component))
    else: ColorBy(vis,('CELLS',name))
    array=section.CellData[name];limits=array.GetRange(-1 if component else 0)
    limits=list(map(float,limits));print(name,limits)
    summary[name]={'slice_cell_range':limits,'units':unit}
    lut=GetColorTransferFunction(name);lut.ApplyPreset(preset,True);lut.RescaleTransferFunction(*limits)
    vis.SetScalarBarVisibility(view,True);bar=GetScalarBar(lut,view);bar.Title=f'{title} ({unit})';bar.ComponentTitle='';bar.WindowLocation='Any Location';bar.Orientation='Horizontal';bar.Position=[0.24,0.045];bar.ScalarBarLength=0.52;bar.TitleFontSize=14;bar.LabelFontSize=13;bar.TitleColor=[0.1,0.1,0.1];bar.LabelColor=[0.1,0.1,0.1];bar.AutomaticLabelFormat=0;bar.LabelFormat='{:.0f}' if name=='p' else '{:.1f}';bar.RangeLabelFormat=bar.LabelFormat
    view.CameraPosition=[0.45,0.49,4];view.CameraFocalPoint=[0.45,0.49,0];view.CameraParallelScale=0.86
    SaveScreenshot(str(out/f'baseline_2000_{name}_domain.png'),view,ImageResolution=[1200,650])
    view.CameraPosition=[0.2,0.13,4];view.CameraFocalPoint=[0.2,0.13,0];view.CameraParallelScale=0.26
    SaveScreenshot(str(out/f'baseline_2000_{name}_detail.png'),view,ImageResolution=[1200,650])
    vis.SetScalarBarVisibility(view,False)
(out/'baseline_2000_field_ranges.json').write_text(json.dumps(summary,indent=2))
print('Rendered six actual CFD contours.')



