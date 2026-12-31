import sys,json,math
from pathlib import Path
import vtk
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root));from kinematics import angle
out=root/'RenderedFrames';out.mkdir(exist_ok=True)
ren=vtk.vtkRenderer(); ren.SetBackground(.95,.96,.98)
win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.AddRenderer(ren);win.SetSize(1280,720);win.SetMultiSamples(4)
cam=ren.GetActiveCamera();cam.SetPosition(900,4300,-3800);cam.SetFocalPoint(0,500,-60);cam.SetViewUp(0,0,1);cam.ParallelProjectionOn();cam.SetParallelScale(1370)

def text(msg,x,y,size=20,color=(.12,.18,.25)):
 a=vtk.vtkTextActor();a.SetInput(msg);a.SetPosition(x,y);p=a.GetTextProperty();p.SetFontFamilyToArial();p.SetFontSize(size);p.SetColor(*color);ren.AddViewProp(a);return a

def add_obj(obj):
 pts=vtk.vtkPoints(); pts.SetNumberOfPoints(len(obj['vertices']))
 for i,v in enumerate(obj['vertices']):pts.SetPoint(i,*v)
 cs=vtk.vtkCellArray()
 for tri in obj['triangles']:
  cs.InsertNextCell(3)
  for i in tri:cs.InsertCellPoint(i)
 poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cs)
 normals=vtk.vtkPolyDataNormals();normals.SetInputData(poly);normals.SetFeatureAngle(35);normals.ConsistencyOn()
 mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(normals.GetOutputPort());a=vtk.vtkActor();a.SetMapper(mapper);p=a.GetProperty();p.SetColor(*obj['color']);p.SetAmbient(.27);p.SetDiffuse(.73);p.SetSpecular(.08);ren.AddActor(a)

for f in sorted((root/'MotionFrames').glob('pose_*.json')):
 t=int(f.stem.split('_')[-1])-30;ren.RemoveAllViewProps()
 for obj in json.loads(f.read_text()):add_obj(obj)
 text('ARK TASK 2  |  SINGLE-INPUT AILERON MECHANISM',38,665,23)
 text(f'INPUT {t:+.0f} deg     |     LEFT {angle(1,t):+.2f} deg     |     RIGHT {angle(-1,t):+.2f} deg',38,624,19)
 text('Teal: ailerons    |    Orange: pushrods    |    Gold: crank and horns',38,36,17)
 text('Academic CAD motion visualization - underside view',38,10,14)
 ren.ResetCameraClippingRange();win.Render();w2i=vtk.vtkWindowToImageFilter();w2i.SetInput(win);w2i.ReadFrontBufferOff();w2i.Update();writer=vtk.vtkPNGWriter();writer.SetFileName(str(out/(f.stem+'.png')));writer.SetInputConnection(w2i.GetOutputPort());writer.Write()
 print('Rendered',t,flush=True)
win.Finalize()

