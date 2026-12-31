"""Generate four academic CAD comparison variants, preserving end regions.

All shapes retain the baseline centreline, circular mounting face, final
10 mm cylindrical runner and the separately identifiable underside. Report
these as simulated variants only, not flight-approved physical designs.
"""
import json
import math
import os
from pathlib import Path
import FreeCAD as App
import Part

root = Path(__file__).resolve().parent
sim = root / "Simulations"
V = App.Vector
baseline_volume = math.pi*25*(160+5*math.pi)

variants = [
    ("V1_mild_ellipse", "Mild elliptical core", (6.0,3.8), (6.0,3.8)),
    ("V2_medium_ellipse", "Medium elliptical core", (7.0,3.2), (7.0,3.2)),
    ("V3_deep_ellipse", "Deep elliptical core", (8.0,2.75), (8.0,2.75)),
    ("V4_tapered_ellipse", "Tapered variable elliptical core", (6.5,3.4), (7.5,3.0)),
]
mode = os.environ.get('ARK_EXTRA_VARIANTS','0')
extra_mode = mode in ('1','2')
smooth_mode = mode == '2'
if mode == '1':
    variants = [
        ('V5_wider_bend', 'Material redistributed toward a wider bend', (6.0,3.5), (5.0,6.5)),
        ('V6_wider_bend_deep_core', 'Wider bend with deeper straight core', (6.5,3.1), (5.5,6.5)),
    ]
if smooth_mode:
    variants=[('V7_smooth_wider_bend','Smooth transition, wider bend', (6.0,3.5), (5.0,6.5))]


def section(at, a, b, horizontal=False):
    if abs(a-b)<1e-8:
        edge=Part.makeCircle(a,V(0,0,0),V(0,0,1))
    elif a >= b:
        edge=Part.Ellipse(V(0,0,0),a,b).toShape()
    else:
        # Keep the seam at the positive in-plane axis even when the major
        # semiaxis is the perpendicular one, for aligned ruled transitions.
        edge=Part.Ellipse(V(0,0,0),b,a).toShape(-math.pi/2,3*math.pi/2)
        edge.rotate(V(0,0,0),V(0,0,1),90)
    if horizontal:
        edge.rotate(V(0,0,0), V(0,1,0), 90)
        edge.translate(V(at,0,0))
    else:
        edge.translate(V(0,0,at))
    return Part.Wire([edge])


def half(sign):
    a,b,m = V(70,5,0),V(70,-5,0),V(70,0,5*sign)
    return Part.Face(Part.Wire([Part.Arc(a,m,b).toShape(),Part.makeLine(b,a)])).extrude(V(10,0,0))


def build(name,label,outer,bend):
    av,bv = outer
    ab,bb = bend
    if extra_mode:
        vertical_sections=[section(100,5,5),section(90,5,5),section(75,av,bv),section(30,av,bv),section(15,ab,bb),section(10,ab,bb)]
    else:
        vertical_sections=[section(100,5,5),section(90,5,5),section(75,av,bv),section(25,ab,bb),section(10,ab,bb)]
    def segment(x0,x1,p0,p1,horizontal=False):
        if p0==p1:
            return Part.makeLoft([section(x0,*p0,horizontal),section(x1,*p1,horizontal)],True,True)
        profiles=[]
        for i in range(7):
            t=i/6; w=(1-math.cos(math.pi*t))/2
            p=tuple(a+(b-a)*w for a,b in zip(p0,p1))
            profiles.append(section(x0+(x1-x0)*t,*p,horizontal))
        return Part.makeLoft(profiles,True,False)
    if smooth_mode:
        vparts=[segment(a,b,p,q) for a,b,p,q in [(100,90,(5,5),(5,5)),(90,75,(5,5),outer),(75,30,outer,outer),(30,15,outer,bend),(15,10,bend,bend)]]
        vertical=vparts[0].fuse(vparts[1:])
    else:
        vertical = Part.makeLoft(vertical_sections, True, True)

    a,m,b = V(0,0,10), V(10*(1-math.sqrt(.5)),0,10*(1-math.sqrt(.5))), V(10,0,0)
    path=Part.Wire([Part.Arc(a,m,b).toShape()])
    elbow=path.makePipeShell([section(10,ab,bb)],True,False)

    if extra_mode:
        horizontal_sections=[section(10,ab,bb,True),section(15,ab,bb,True),section(30,av,bv,True),section(55,av,bv,True),section(70,5,5,True)]
    else:
        horizontal_sections=[section(10,ab,bb,True),section(25,ab,bb,True),section(55,av,bv,True),section(70,5,5,True)]
    if smooth_mode:
        hparts=[segment(a,b,p,q,True) for a,b,p,q in [(10,15,bend,bend),(15,30,bend,outer),(30,55,outer,outer),(55,70,outer,(5,5))]]
        horizontal=hparts[0].fuse(hparts[1:])
    else:
        horizontal=Part.makeLoft(horizontal_sections,True,True)
    shape=vertical.fuse([elbow,horizontal,half(1),half(-1)])
    assert shape.isValid() and len(shape.Solids)==1, (name,len(shape.Solids),shape.isValid())
    assert shape.Volume <= baseline_volume, (name,shape.Volume,baseline_volume)
    fixed = []; load=[]
    for i,f in enumerate(shape.Faces,1):
        b=f.BoundBox
        if abs(b.ZMin-100)<1e-5 and abs(b.ZMax-100)<1e-5: fixed.append(i)
        if 69.99<b.XMin<70.01 and b.XMax>79.99 and b.ZMin<-4.99 and b.ZMax<0.01: load.append(i)
    assert len(fixed)==len(load)==1, (name,fixed,load)
    assert abs(shape.Faces[fixed[0]-1].Area-25*math.pi)<.01
    assert abs(shape.Faces[load[0]-1].Area-50*math.pi)<.01
    fcstd=root/(name+'.FCStd')
    step=sim/(name+'.step')
    if fcstd.exists() or step.exists():
        raise RuntimeError(f'Refusing to overwrite {name}')
    d=App.newDocument(name)
    obj=d.addObject('Part::Feature','LandingSkid')
    obj.Label=label
    obj.Shape=shape
    d.recompute();d.saveAs(str(fcstd));shape.exportStep(str(step))
    actual=dict(name=name,label=label,section_outer_semiaxes_mm=outer,section_bend_semiaxes_mm=bend,
                volume_mm3=shape.Volume,mass_g=shape.Volume*.00115,baseline_mass_g=baseline_volume*.00115,
                fixed_face= fixed[0],load_face=load[0],valid_single_solid=True)
    App.closeDocument(d.Name)
    return actual


summary=json.loads((root/'variant_geometry.json').read_text()) if extra_mode else []
for args in variants:
    result=build(*args)
    summary.append(result)
    print(json.dumps(result))
(root/'variant_geometry.json').write_text(json.dumps(summary,indent=2)+'\n')
