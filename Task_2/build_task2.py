import os,sys,math,csv,json
from pathlib import Path
import FreeCAD as App, Part
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from kinematics import *
V=App.Vector
parts=root/'CAD'; parts.mkdir(exist_ok=True)
frames=root/'MotionFrames';frames.mkdir(exist_ok=True)
U,L=profile(121)
def clipped(pts,a,b):
 pts=sorted(pts)
 def at(x):
  for (x0,z0),(x1,z1) in zip(pts,pts[1:]):
   if x0<=x<=x1 and x1!=x0:return z0+(z1-z0)*(x-x0)/(x1-x0)
  return min(pts,key=lambda q: abs(q[0]-x))[1]
 return [(a,at(a))]+[(x,z) for x,z in pts if a+1e-7<x<b-1e-7]+[(b,at(b))]
def section(x,a,b):
 u=[V(x,y,z) for y,z in clipped(U,a,b)]; l=[V(x,y,z) for y,z in clipped(L,a,b)]
 def curve(v):
  c=Part.BSplineCurve();c.interpolate(v);return c.toShape()
 edges=[curve(u)]
 if (u[-1]-l[-1]).Length>1e-6:edges.append(Part.makeLine(u[-1],l[-1]))
 edges.append(curve(list(reversed(l))))
 if (u[0]-l[0]).Length>1e-6:edges.append(Part.makeLine(l[0],u[0]))
 return Part.Face(Part.Wire(edges))
def extr(x0,x1,a,b):return section(x0,a,b).extrude(V(x1-x0,0,0))
def cyl(p,q,r):
 p=V(*p);q=V(*q);d=q-p;return Part.makeCylinder(r,d.Length,p,d.normalize())
def rot(shape,p,theta):
 s=shape.copy();s.rotate(V(*p),V(1,0,0),theta);return s
def joined(seq):return Part.makeCompound(seq)
# Fixed wing: fore portion spans full width, aft portion remains at root and short tips.
fore=extr(-2000,2000,0,725)
center=extr(-948,948,725,1000)
tip_l=extr(-2000,-1952,725,1000);tip_r=extr(1952,2000,725,1000)
wing=fore.fuse([center,tip_l,tip_r]).removeSplitter()
if not wing.isValid():raise RuntimeError('Invalid fixed wing')
left=extr(-1950,-950,750,1000);right=extr(950,1950,750,1000)
# Gate and pin solids serve as schematic joint geometry, not hardware detail.
axle=cyl((-95,600,-200),(95,600,-200),12)
fixture=Part.makeBox(30,45,160,V(-15,577.5,-200));fixture=fixture.cut(cyl((-20,600,-200),(20,600,-200),12.2))
# mount extension to underside; fixed fixture and wing may touch/overlap intentionally
fixture=fixture.fuse(Part.makeBox(30,45,40,V(-15,577.5,-40)))
Lhorn=cyl((-1450,750,H),pin_out(1,0),8); Rhorn=cyl((1450,750,H),pin_out(-1,0),8)
crankL=cyl((-50,600,-200),pin_in(1,0),10);crankR=cyl((50,600,-200),pin_in(-1,0),10)
# simple pivot indicators span the gap and are coaxial with each aileron hinge.
hinges=joined([cyl((x-12,750,H),(x+12,750,H),6) for x in [-1951,-949,949,1951]])
base=[('FixedWing',wing,(0.34,0.48,0.61)),('CenterMount',fixture,(0.28,0.31,0.36)),('InputAxle',axle,(0.74,0.75,0.77)),('HingeIndicators',hinges,(0.72,0.73,0.76))]

def pose(t):
 a=angle(1,t);b=angle(-1,t)
 crank=joined([rot(crankL,(0,600,-200),t),rot(crankR,(0,600,-200),t)])
 return base+ [('LeftAileron',rot(left,(0,750,H),a),(0.13,0.64,0.72)),('RightAileron',rot(right,(0,750,H),b),(0.13,0.64,0.72)),('LeftHorn',rot(Lhorn,(0,750,H),a),(0.96,0.67,0.17)),('RightHorn',rot(Rhorn,(0,750,H),b),(0.96,0.67,0.17)),('InputCrank',crank,(0.96,0.67,0.17)),('LeftRod',cyl(pin_in(1,t),pin_out(1,a),5),(0.87,0.36,0.18)),('RightRod',cyl(pin_in(-1,t),pin_out(-1,b),5),(0.87,0.36,0.18))]

def save_doc(name,seq,path):
 d=App.newDocument(name)
 for label,s,c in seq:
  if not s.isValid() or s.Volume<=0:raise RuntimeError('Invalid '+label)
  o=d.addObject('Part::Feature',label);o.Label=label;o.Shape=s
  if App.GuiUp:o.ViewObject.ShapeColor=c
 d.recompute();d.saveAs(str(path));Part.export(d.Objects,str(path.with_suffix('.step')));App.closeDocument(d.Name)
neutral=pose(0)
save_doc('ARK_Task2_Assembly',neutral,root/'Aileron_Assembly.FCStd')
for n,s,c in neutral:save_doc(n,[(n,s,c)],parts/(n+'.FCStd'))
# The moving part model is saved at three representative poses for independent review.
for t in (-30,30):save_doc('MotionPose'+str(t).replace('-','M'),pose(t),root/f'Assembly_input_{t:+d}deg.FCStd')
# Use actual boolean CAD intersections at sampled positions. Intended contacts at
# mounting/hinges, horn-root attachment, spherical-end locations and axle are excluded.
rows=[]
for t in range(-30,31,5):
 S={n:s for n,s,c in pose(t)}
 pairs=[('FixedWing',n) for n in ('LeftAileron','RightAileron','LeftHorn','RightHorn','InputCrank','LeftRod','RightRod')]+[('CenterMount',n) for n in ('InputCrank','LeftRod','RightRod')]+[('LeftRod','RightRod'),('LeftAileron','RightAileron'),('LeftRod','RightAileron'),('RightRod','LeftAileron')]
 for a,b in pairs:
  A,B=S[a],S[b]
  v=A.common(B).Volume if A.BoundBox.intersect(B.BoundBox) else 0
  rows.append([t,a,b,v,v<1e-4])
with (root/'collision_check.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['input_deg','part_A','part_B','intersection_volume_mm3','clear']);w.writerows(rows)
# Export true CAD tessellation per pose as compact JSON, to render an academic motion sequence.
for t in range(-30,31,2):
 data=[]
 for n,s,c in pose(t):
  verts,tri=s.tessellate(2.5)
  data.append({'name':n,'color':c,'vertices':[[v.x,v.y,v.z] for v in verts],'triangles':tri})
 (frames/f'pose_{t+30:02}.json').write_text(json.dumps(data,separators=(',',':')))
print('CAD valid; parts:',len(neutral),'collision checks:',len(rows),'nonzero:',sum(not r[-1] for r in rows))

