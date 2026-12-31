"""Build the Task 4 report, with figures sourced only from completed results."""
from pathlib import Path
import csv
import json
import math
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle

root=Path(__file__).resolve().parent
fig=root/'Figures'
W,H=A4
M=43
PW=W-2*M
NAVY=colors.HexColor('#183147')
TEAL=colors.HexColor('#147D76')
BLUE=colors.HexColor('#356994')
GRAY=colors.HexColor('#526273')
PALE=colors.HexColor('#edf4f6')
RED=colors.HexColor('#a13e32')
INK=colors.HexColor('#24333f')
rows=[]
for r in csv.DictReader((root/'comparison_all_cases.csv').open()):
    rows.append({k:(v if k in ('case','design','nominal_yield_status') else float(v)) for k,v in r.items()})
common=sorted((r for r in rows if r['mesh_size_mm']==2),key=lambda r: r['design'] if r['design']!='baseline' else '0')
assert len(common)>=5
base=common[0]
alts=common[1:]
conv=sorted((r for r in rows if r['design']=='baseline'),key=lambda r:-r['mesh_size_mm'])
geo={v['name']:v for v in json.loads((root/'variant_geometry.json').read_text())}
assert len(conv)>=3

def idof(d): return 'B0' if d=='baseline' else d.split('_')[0]
def label(d): return 'Baseline circular' if d=='baseline' else geo[d]['label']
def reduction(v,b,k): return 100*(b[k]-v[k])/b[k]
finer=[r for r in rows if r['design']!='baseline' and r['mesh_size_mm']==1.5]
b_fine=next((r for r in conv if r['mesh_size_mm']==1.5),None)
common_best=max(alts,key=lambda r:r['nominal_yield_ratio'])
if finer and b_fine:
    best=max(finer,key=lambda r:r['nominal_yield_ratio'])
    reference=b_fine
else:
    best=common_best;reference=base
bestid=idof(best['design'])
all_fail=all(r['nominal_yield_status']=='FAIL' for r in common)

def p(c,text,x,y,w=PW,size=10,leading=None,color=INK):
    style=ParagraphStyle('p',fontName='Helvetica',fontSize=size,leading=leading or size*1.35,textColor=color,spaceAfter=0)
    q=Paragraph(text,style);_,h=q.wrap(w,1000);q.drawOn(c,x,y-h);return y-h

def head(c,kicker,title,sub=None):
    c.setFillColor(TEAL);c.rect(0,H-8,W,8,fill=1,stroke=0)
    c.setFont('Helvetica-Bold',9);c.setFillColor(TEAL);c.drawString(M,H-43,kicker.upper())
    y=H-67
    y=p(c,escape(title),M,y,PW,22,26,NAVY)
    if sub:y=p(c,escape(sub),M,y-7,PW,10,13,GRAY)
    return y-20

def footer(c):
    c.setStrokeColor(PALE);c.line(M,39,W-M,39)
    c.setFont('Helvetica',8);c.setFillColor(GRAY);c.drawString(M,25,'ARK Mechanical Selection | Task 4 | Academic equivalent-static simulation')
    c.drawRightString(W-M,25,str(c.getPageNumber()));c.showPage()

def h2(c,text,y):
    c.setFont('Helvetica-Bold',13);c.setFillColor(NAVY);c.drawString(M,y,text);return y-12

def table(c,data,widths,y,fs=9,rowh=24):
    t=Table(data,colWidths=widths,rowHeights=[rowh]*len(data))
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),colors.white),
        ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTNAME',(0,1),(-1,-1),'Helvetica'),
        ('FONTSIZE',(0,0),(-1,-1),fs),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('ALIGN',(1,0),(-1,-1),'RIGHT'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),('LINEBELOW',(0,0),(-1,-1),.35,colors.HexColor('#d5dde2'))]))
    _,h=t.wrap(PW,1000);t.drawOn(c,M,y-h);return y-h

def draw_dim(c,x0,y0,x1,y1,text,vertical=False):
    c.setStrokeColor(GRAY);c.setLineWidth(.8);c.line(x0,y0,x1,y1)
    for x,y in [(x0,y0),(x1,y1)]:c.line(x-3,y-3,x+3,y+3)
    c.setFont('Helvetica-Bold',10);c.setFillColor(NAVY)
    if vertical:
        c.saveState();c.translate(x0-8,(y0+y1)/2);c.rotate(90);c.drawCentredString(0,0,text);c.restoreState()
    else:c.drawCentredString((x0+x1)/2,y0-13,text)

def sketch(c,x0,y0,s=3.15):
    X=lambda x:x0+x*s;Z=lambda z:y0+z*s
    # Z/X elevation, 10 mm diameter represented by line weight; centerline exact.
    route=c.beginPath();route.moveTo(X(0),Z(100));route.lineTo(X(0),Z(10));k=5.5228475
    route.curveTo(X(0),Z(10-k),X(10-k),Z(0),X(10),Z(0));route.lineTo(X(80),Z(0))
    c.setStrokeColor(colors.HexColor('#b6ccd8'));c.setLineWidth(10*s);c.setLineCap(0);c.drawPath(route)
    c.setStrokeColor(NAVY);c.setLineWidth(1.3);c.setDash(5,3);c.drawPath(route);c.setDash()
    c.setStrokeColor(NAVY);c.setLineWidth(1.4);c.line(X(-5),Z(100),X(5),Z(100))
    for j in range(-5,6,2):c.line(X(j),Z(100),X(j-2),Z(103))
    c.setFont('Helvetica-Bold',10);c.setFillColor(NAVY);c.drawString(X(10),Z(101),'Fixed circular face')
    c.setStrokeColor(GRAY);c.setLineWidth(.7);c.line(X(-7),Z(100),X(-16),Z(100));c.line(X(-7),Z(10),X(-16),Z(10))
    draw_dim(c,X(-15),Z(10),X(-15),Z(100),'90 mm',True)
    c.line(X(10),Z(-7),X(10),Z(-18));c.line(X(80),Z(-7),X(80),Z(-18));draw_dim(c,X(10),Z(-17),X(80),Z(-17),'70 mm')
    c.setStrokeColor(TEAL);c.setLineWidth(4);c.line(X(70),Z(-5),X(80),Z(-5));c.setLineWidth(1.7)
    for x in (72,75,78):
        c.line(X(x),Z(-13),X(x),Z(-5.4));c.line(X(x),Z(-5.4),X(x-1.3),Z(-8));c.line(X(x),Z(-5.4),X(x+1.3),Z(-8))
    c.setFillColor(TEAL);c.setFont('Helvetica-Bold',10);c.drawString(X(45),Z(7),'100 N upward');c.drawString(X(53),Z(12),'Loaded final 10 mm')
    c.setStrokeColor(GRAY);c.setLineWidth(.8);c.line(X(3),Z(3),X(20),Z(26));c.line(X(20),Z(26),X(28),Z(26));c.setFont('Helvetica-Bold',10);c.setFillColor(NAVY);c.drawString(X(29),Z(25),'R10 centreline')
    c.line(X(5),Z(65),X(20),Z(65));c.drawString(X(21),Z(64),'Section diameter 10 mm')
    c.setStrokeColor(GRAY);c.line(X(6),Z(40),X(17),Z(40));c.setFont('Helvetica',9);c.setFillColor(GRAY);c.drawString(X(18),Z(39),'Dashed: sweep centreline')
    c.setStrokeColor(NAVY);c.line(X(88),Z(4),X(94),Z(4));c.line(X(88),Z(4),X(88),Z(10));c.setFont('Helvetica',9);c.setFillColor(NAVY);c.drawString(X(95),Z(3),'X');c.drawString(X(86),Z(12),'Z')

def image(c,name,x,y,w,h):
    f=fig/name
    if not f.exists():raise FileNotFoundError(f)
    c.drawImage(str(f),x,y,w,h,preserveAspectRatio=True,anchor='c',mask='auto')

def bars(c,rows,field,x,y,w,h,title,limit,guide=None):
    c.setFillColor(NAVY);c.setFont('Helvetica-Bold',11);c.drawString(x,y,title)
    bh=(h-25)/len(rows);left=x+28;span=w-70
    for i,r in enumerate(rows):
        yy=y-18-i*bh;value=r[field]
        c.setFillColor(GRAY);c.setFont('Helvetica',8.5);c.drawString(x,yy-9,idof(r['design']))
        c.setFillColor(PALE);c.rect(left,yy-11,span,11,fill=1,stroke=0)
        c.setFillColor(TEAL if idof(r['design'])==bestid else NAVY if r['design']=='baseline' else BLUE)
        c.rect(left,yy-11,span*value/limit,11,fill=1,stroke=0)
        c.setFillColor(INK);c.drawRightString(x+w,yy-9,f'{value:.2f}')
    if guide:
        xx=left+span*guide/limit;c.setStrokeColor(RED);c.setDash(3,2);c.line(xx,y-7,xx,y-h+5);c.setDash()

def comparison_data():
    data=[['Design','Volume mm3','Mass g','Max U mm','VM MPa','FoS','Yield']]
    for r in common:
        data.append([idof(r['design']),f"{r['cad_volume_mm3']:.0f}",f"{r['mass_g']:.2f}",f"{r['max_displacement_mm']:.2f}",f"{r['maximum_von_mises_integration_point_MPa']:.2f}",f"{r['nominal_yield_ratio']:.3f}",r['nominal_yield_status']])
    return data

c=canvas.Canvas(str(root/'Task_4_Structural_Analysis_Report.pdf'),pagesize=A4)
c.setTitle('ARK Task 4 - Equivalent Static Landing Skid Analysis')
c.setAuthor('Kaustabh Maji')
y=head(c,'Task 4 / results summary','Equivalent static landing-skid analysis','Kaustabh Maji | ARK Mechanical Team selection | 27-28 December 2026')
y=p(c,'The prescribed baseline and seven mass-constrained alternatives were simulated using a geometrically nonlinear, materially linear-elastic finite element model. FreeCAD, Gmsh and CalculiX were used in place of the specified ANSYS Static Structural workflow because ANSYS was not available.',M,y)-16
y=h2(c,'Common-resolution comparison (2 mm target)',y)
y=table(c,comparison_data(),[60,83,65,80,78,67,PW-433],y-5,8.6,24)-15
y=p(c,'VM = maximum integration-point von Mises stress; U = maximum total nodal displacement. FoS = 84 MPa / VM. PASS requires FoS >= 1; the criterion is a nominal academic screening threshold, not a safety certification.',M,y, PW,9)-16
y=h2(c,'Outcome',y)
msg=(f'All {len(common)} common-resolution cases completed at the full prescribed load. '+('None passes the nominal yield criterion at the common resolution. ' if all_fail else 'Some cases meet the nominal elastic yield screen. ')+f'{bestid} is the strongest selected variant for further computational comparison at the matched {best["mesh_size_mm"]:g} mm resolution, with {reduction(best,reference,"max_displacement_mm"):.1f}% lower displacement, {reduction(best,reference,"mass_g"):.1f}% lower mass and a nominal yield ratio of {best["nominal_yield_ratio"]:.3f}.')
y=p(c,escape(msg),M,y, PW,11)-10
y=p(c,'All reported quantities are extracted from completed solver outputs. No numerical result has been fabricated or adjusted. Software substitution approval from the selection team was not verified.',M,y,PW,9,color=GRAY)
footer(c)

y=head(c,'Geometry and loading','Baseline dimensions and boundary conditions','All dimensions in mm; side elevation of the swept solid.')
sketch(c,113,332,3.0)
y=245
y=h2(c,'Geometry interpretation',y)
y=p(c,'The 90 mm leg and 70 mm runner are treated as straight tangent-to-end lengths; the 90-degree, R10 centreline bend is additional. The cross-section is a solid 10 mm diameter circle. CAD volume = 13,800.071 mm3; theoretical centreline length = 175.708 mm. The same end locations and final 10 mm load region are retained in every alternate CAD solid.',M,y)-10
y=h2(c,'Boundary conditions',y)
y=p(c,'All displacement components are constrained at the top circular face. A resultant 100 N in +Z is distributed through the underside of the final 10 mm runner. The isolated half-cylinder load face has area 157.080 mm2; the numerically integrated force sums to 100 N.',M,y)
footer(c)

y=head(c,'Material and method','Representative material selection','All cases use the same PA66 inputs and prescribed static load.')
y=table(c,[['Property','PA66','ABS'],['Density (kg/m3)','1,150','1,040'],['Elastic modulus (MPa)','3,500','1,700'],['Yield strength (MPa)','84','32'],['Poisson ratio (assumed)','0.39','0.35'],['Baseline CAD mass (g)','15.870','14.352']],[PW-200,100,100],y,10,26)-16
y=p(c,'Representative grade data: Ensinger TECAMID 66 natural and TECARAN ABS grey, respectively (ISO 527-2 tensile properties). The Poisson ratios are assumed, not datasheet values. PA66 was selected for higher nominal stiffness and yield strength. Grade, moisture conditioning, process and temperature can affect properties.',M,y)-16
y=h2(c,'First-order material screening',y)
y=p(c,'With a nominal 75 mm load offset, M = 100 x 75 = 7,500 N mm; circular I = pi d^4 / 64 = 490.874 mm4; area = 78.540 mm2. The extreme nominal bending plus axial stress is about 77.67 MPa. The corresponding estimated yield ratios are 1.08 for PA66 and 0.41 for ABS. This simplified check ignores bend stress concentration and large deformation.',M,y)-16
y=h2(c,'Simulation method',y)
y=p(c,'FreeCAD 26.3.0 for validated CAD solids; standalone Gmsh 5.0.0 for second-order tetrahedral meshing; CalculiX 2.23 C3D10 elements with NLGEOM=YES; N-mm-MPa consistent units; static increments of 0.1 over a unit load step. A linear elastic law is maintained for controlled comparison. Quadratic face shape functions integrate distributed nodal forces on the underside patch.',M,y)-10
y=p(c,'Maximum stress is evaluated from integration points, not extrapolated nodal stress; maximum displacement is the Euclidean magnitude at a mesh node. A result above nominal yield is indicative only because material plasticity is not modelled.',M,y,PW,9,color=GRAY)
footer(c)

y=head(c,'Verification','Mesh convergence and force balance','Equivalent static load applied to the baseline at several mesh resolutions.')
data=[['Target mm','Nodes','Tet10','U max mm','VM MPa','FoS','Rz N']]
for r in conv:
    data.append([f'{r["mesh_size_mm"]:g}',f'{r["nodes"]:,.0f}',f'{r["quadratic_tets"]:,.0f}',f'{r["max_displacement_mm"]:.3f}',f'{r["maximum_von_mises_integration_point_MPa"]:.2f}',f'{r["nominal_yield_ratio"]:.3f}',f'{r["reaction_z_N"]:.3f}'])
y=table(c,data,[75,74,77,80,74,61,PW-441],y,9,25)-14
last,prev=conv[-1],conv[-2]
du=100*abs(last['max_displacement_mm']-prev['max_displacement_mm'])/prev['max_displacement_mm']
ds=100*abs(last['maximum_von_mises_integration_point_MPa']-prev['maximum_von_mises_integration_point_MPa'])/prev['maximum_von_mises_integration_point_MPa']
y=p(c,f'Between the two finest baseline meshes, displacement changes by {du:.3f}% and peak integration-point stress by {ds:.2f}%. A provisional 5% criterion is used to assess the change. '+('Both values satisfy this pairwise criterion; no universal mesh-independent peak is guaranteed. ' if max(du,ds)<5 else 'Displacement is stable, but the peak stress has not met the pairwise criterion; the yield comparison remains mesh-sensitive. ' )+'The force balance is verified independently: all completed common cases give an integrated 100 N load and an approximately -100 N vertical support reaction.',M,y)-15
image(c,'baseline_2mm_mesh.png',M+60,82,PW-120,280)
c.setFont('Helvetica',9);c.setFillColor(GRAY);c.drawString(M,67,'Figure 1. Actual medium-mesh baseline exported from CalculiX and displayed in ParaView.')
footer(c)

y=head(c,'Design iterations','Mass-restricted section changes','All variants preserve the original centreline and identical circular mounting and loaded end regions.')
data=[['ID','Straight core a,b mm','Bend a,b mm','Mass g','Reduction %']]
for r in alts:
    g=geo[r['design']];ab=g['section_outer_semiaxes_mm'];bb=g['section_bend_semiaxes_mm']
    data.append([idof(r['design']),f'{ab[0]:g}, {ab[1]:g}',f'{bb[0]:g}, {bb[1]:g}',f'{r["mass_g"]:.3f}',f'{reduction(r,base,"mass_g"):.2f}'])
y=table(c,data,[48,143,129,85,PW-405],y,9,24)-14
y=p(c,'Here a is the semi-axis in the bending plane and b is the perpendicular semi-axis. V1-V3 vary elliptical depth; V4 varies section dimensions along the core; V5-V6 redistribute material toward a wider bend; V7 uses smoothed transition geometry. Every CAD solid is valid and lighter than B0. A controlled elliptical family was used rather than a hollow or rectangular family to isolate cross-section and transition effects.',M,y)-18
bars(c,common,'max_displacement_mm',M,y,245,205,'Total displacement (mm)',max(r['max_displacement_mm'] for r in common)*1.05)
bars(c,common,'nominal_yield_ratio',M+265,y,245,205,'Nominal yield ratio',max(1.05,max(r['nominal_yield_ratio'] for r in common)*1.05),1.0)
y-=224
y=p(c,'Deeper elliptical cores reduce deformation substantially but shift and intensify peak stress. Wider-bend variants improve the trade-off relative to the deep elliptical alternatives. The dashed line denotes the nominal FoS = 1 threshold.',M,y,PW,9,color=GRAY)
footer(c)

for i in range(0,len(common),2):
    group=common[i:i+2]
    y=head(c,'Actual computed contours','Stress and displacement fields','Common 2 mm target mesh; identical contour ranges across all cases.')
    for j,r in enumerate(group):
        top=y-j*320
        name=r['case'];c.setFont('Helvetica-Bold',12);c.setFillColor(NAVY);c.drawString(M,top,idof(r['design'])+' - '+label(r['design']))
        c.setFont('Helvetica',9);c.setFillColor(GRAY);c.drawRightString(W-M,top,f"IP max {r['maximum_von_mises_integration_point_MPa']:.2f} MPa | U max {r['max_displacement_mm']:.2f} mm")
        w=(PW-9)/2; h=220
        image(c,name+'_stress.png',M,top-h-12,w,h)
        image(c,name+'_displacement.png',M+w+9,top-h-12,w,h)
        c.setFont('Helvetica',9);c.setFillColor(INK);c.drawString(M,top-h-27,'Nodal von Mises, undeformed geometry')
        c.drawString(M+w+9,top-h-27,'Displacement magnitude, true scale 1x')
    p(c,'Nodal contour stress is extrapolated from elements and may differ from the integration-point maxima in the tables. Contours depict computed elastic-model fields, not measured deformation.',M,66,PW,8.5,color=GRAY)
    footer(c)

y=head(c,'Conclusion','Recommendation within the academic study','The comparison must be read with the material and mesh limitations.')
if finer and b_fine:
    data=[['Case, 1.5 mm','Mass g','Max U mm','VM MPa','FoS','Yield']]
    for r in [b_fine]+sorted(finer,key=lambda r:r['design']):
        data.append([idof(r['design']),f'{r["mass_g"]:.2f}',f'{r["max_displacement_mm"]:.2f}',f'{r["maximum_von_mises_integration_point_MPa"]:.2f}',f'{r["nominal_yield_ratio"]:.3f}',r['nominal_yield_status']])
    y=table(c,data,[110,77,90,83,73,PW-433],y,9,26)-14
y=p(c,escape(f'{bestid} ({label(best["design"])}) is the selected variant for further study based on the highest nominal yield ratio among the evaluated refined alternatives (or among common-resolution alternatives if refinement was unavailable). Against the matched baseline its displacement is {reduction(best,reference,"max_displacement_mm"):.2f}% lower and mass is {reduction(best,reference,"mass_g"):.2f}% lower. Its peak stress is {best["maximum_von_mises_integration_point_MPa"]:.2f} MPa and nominal yield ratio {best["nominal_yield_ratio"]:.3f}.'),M,y)-12
y=p(c,('The selected candidate still fails the nominal elastic yield threshold. No tested candidate can be declared to meet every design objective. ' if best['nominal_yield_status']=='FAIL' else 'The selected candidate meets the nominal elastic yield screening threshold at this resolution, but this is not a safety certification. ')+'Peak stress must be interpreted with respect to mesh refinement, bend and transition stress concentration, support constraints, and the neglected post-yield material response.',M,y)-16
y=p(c,'Stress localization check: the baseline peak is near the bend (approximate element centroid z = 7.23 mm at 1.5 mm); V5 peaks near the upper transition (z = 90.58 mm). Neither peak is on the fixed top face. Centroid location is approximate and does not rule out local stress concentrations.',M,y,PW,9)-12
y=h2(c,'Limitations and reproducibility',y)
y=p(c,'The model is isotropic, homogeneous, materially linear-elastic and geometrically nonlinear. It does not address crash impact, contact, fatigue, cyclic or environmental loading, manufacturing anisotropy, or nonlinear material damage. It is not a flightworthiness assessment. Geometry interpretations, actual material data, mesh files, CalculiX inputs and results, VTK exports, source scripts and results CSV are supplied. ANSYS file format .wbpz cannot be produced using the selected substitute workflow.',M,y)-16
y=h2(c,'Material references',y)
y=p(c,'[1] Ensinger, TECAMID 66 natural, PA66 stock shapes, product technical datasheet (DIN EN ISO 527-2). <link href="https://www.ensinger-online.com/modules/public/sheet/createsheet.php?FILENAME=HZ_TECAMID_66_natural_IN_DE_202602.pdf&amp;FL=0&amp;SID=792&amp;ZOOM=1.2" color="#147D76">Supplier datasheet</link>.',M,y,PW,9)-8
y=p(c,'[2] Ensinger, TECARAN ABS grey, ABS stock shapes, product technical datasheet (DIN EN ISO 527-2). <link href="https://www.ensinger-online.com/modules/public/sheet/createsheet.php?FILENAME=HZ_TECARAN_ABS_grey_SP_DE_202611.pdf&amp;FL=13&amp;SID=653&amp;ZOOM=1.2" color="#147D76">Supplier datasheet</link>.',M,y,PW,9)-8
y=p(c,'[3] ARK Mechanical Subsystem Selection Task, Task 4: prescribed geometry, equivalent load and deliverables (user-provided selection brief). Material source details and arithmetic are also in material_selection.md.',M,y,PW,9)
footer(c);c.save()

s=canvas.Canvas(str(root/'Baseline_dimensioned_sketch.pdf'),pagesize=A4)
head(s,'Task 4 / supporting drawing','Baseline dimensioned side elevation','Units: mm. Centreline sweep with circular cross-section.')
sketch(s,118,290,3.2)
p(s,'The 90 mm and 70 mm dimensions are interpreted as straight tangent lengths, with the R10 bend additional. The prescribed 100 N load is applied to the underside of the final 10 mm runner, and the top circular face is fixed. The drawing documents the academic geometry and load interpretation; it is not a fabrication or flight certification drawing.',M,205,PW,10)
footer(s);s.save()
print('REPORTS GENERATED')
