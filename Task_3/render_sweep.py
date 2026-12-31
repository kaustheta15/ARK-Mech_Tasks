from pathlib import Path
import csv,json
from paraview.simple import *
root=Path(__file__).resolve().parent
out=root/'Figures';out.mkdir(exist_ok=True)
rows=list(csv.DictReader((root/'velocity_sweep_results.csv').open()))
view=GetActiveViewOrCreate('RenderView');view.ViewSize=[1000,600];view.UseColorPaletteForBackground=0;view.Background=[1,1,1];view.OrientationAxesVisibility=0
view.CameraParallelProjection=1
ranges=[]
for row in rows:
    path=next((root/'Simulations'/row['case']/'VTK').glob('*/internal.vtu'))
    reader=XMLUnstructuredGridReader(FileName=[str(path)]);reader.UpdatePipeline()
    ranges.append(tuple(reader.CellData['U'].GetRange(-1)))
    Delete(reader)
hi=max(r[1] for r in ranges)
print('Common velocity range:',0,hi,flush=True)
for row in rows:
    path=next((root/'Simulations'/row['case']/'VTK').glob('*/internal.vtu'))
    reader=XMLUnstructuredGridReader(FileName=[str(path)]);reader.UpdatePipeline()
    section=Slice(Input=reader);section.SliceType='Plane';section.SliceType.Origin=[0,0,0];section.SliceType.Normal=[0,0,1];section.UpdatePipeline()
    disp=Show(section,view);disp.Representation='Surface';ColorBy(disp,('CELLS','U','Magnitude'))
    lut=GetColorTransferFunction('U');lut.ApplyPreset('Cool to Warm',True);lut.RescaleTransferFunction(0,hi);disp.SetScalarBarVisibility(view,True)
    bar=GetScalarBar(lut,view);bar.Title='Velocity magnitude (m/s)';bar.ComponentTitle='';bar.Orientation='Horizontal';bar.WindowLocation='Any Location';bar.Position=[0.23,0.04];bar.ScalarBarLength=.54;bar.TitleColor=[.1,.1,.1];bar.LabelColor=[.1,.1,.1];bar.TitleFontSize=14;bar.LabelFontSize=12
    view.CameraPosition=[.20,.13,4];view.CameraFocalPoint=[.20,.13,0];view.CameraViewUp=[0,1,0];view.CameraParallelScale=.26
    tag=row['shape']+'_'+str(round(float(row['velocity_m_s'])))+'ms'
    SaveScreenshot(str(out/(tag+'_velocity.png')),view,ImageResolution=[1000,600])
    if abs(float(row['velocity_m_s'])-73.0367)<.01:
        pointData=CellDatatoPointData(Input=reader);pointData.UpdatePipeline()
        stream=StreamTracer(Input=pointData,SeedType='Line');stream.Vectors=['POINTS','U'];stream.SeedType.Point1=[-.45,.006,0];stream.SeedType.Point2=[-.45,.25,0];stream.SeedType.Resolution=24;stream.MaximumStreamlineLength=2.6;stream.IntegrationDirection='FORWARD';stream.UpdatePipeline()
        assert stream.GetDataInformation().GetNumberOfCells()>0
        st=Show(stream,view);st.ColorArrayName=['POINTS',''];st.DiffuseColor=[.12,.12,.12];st.LineWidth=1.3
        SaveScreenshot(str(out/(tag+'_streamlines.png')),view,ImageResolution=[1000,600]);Hide(stream,view);Delete(stream);Delete(pointData)
        disp.SetScalarBarVisibility(view,False);disp.ColorArrayName=['POINTS',''];disp.DiffuseColor=[.82,.88,.94];disp.Representation='Surface With Edges';disp.EdgeColor=[.12,.18,.23]
        view.CameraPosition=[.20,.055,4];view.CameraFocalPoint=[.20,.055,0];view.CameraParallelScale=.14
        SaveScreenshot(str(out/(tag+'_mesh.png')),view,ImageResolution=[1000,600])
    disp.SetScalarBarVisibility(view,False);Hide(section,view);Delete(section);Delete(reader)
    print('Rendered',tag,flush=True)
(out/'sweep_visualization_ranges.json').write_text(json.dumps({'common_velocity_range_m_s':[0,hi],'streamlines':'baseline; 3D integrated traces viewed along z'},indent=2))

