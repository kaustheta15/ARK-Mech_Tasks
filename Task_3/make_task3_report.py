from pathlib import Path
import csv, math
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
root=Path(__file__).resolve().parent
fig=root/'Figures'; rows=list(csv.DictReader((root/'velocity_sweep_results.csv').open())); meshes=list(csv.DictReader((root/'mesh_sensitivity.csv').open()))
out=root/'Task_3_CFD_Report.pdf'; c=canvas.Canvas(str(out),pagesize=A4); c.setTitle('Task 3 - CFD numerical study'); W,H=A4
ink=HexColor('#162D40'); accent=HexColor('#157B86'); muted=HexColor('#52677A'); pale=HexColor('#EAF2F5'); orange=HexColor('#A75B00')
colors={'conical':'#246CA5','ellipsoidal':'#CB6B30','tangent_ogive':'#19887A'}; labels={'conical':'Conical','ellipsoidal':'Ellipsoidal','tangent_ogive':'Tangent ogive'}
page=0
style=ParagraphStyle('body',fontName='Helvetica',fontSize=10,leading=14,textColor=ink)
def para(s,x,y,w=499,sz=10):
    st=ParagraphStyle('p',parent=style,fontSize=sz,leading=sz*1.4); p=Paragraph(s,st); _,h=p.wrap(w,800);p.drawOn(c,x,y-h);return y-h

def start(title,sub):
    global page;page+=1;c.setFillColor(ink);c.rect(0,H-91,W,91,fill=1,stroke=0);c.setFillColor(white);c.setFont('Helvetica-Bold',21);c.drawString(42,H-48,title);c.setFont('Helvetica',10);c.drawString(42,H-67,sub);c.setFillColor(muted);c.setFont('Helvetica',8);c.drawString(42,27,'ARK Mechanical selection  |  Task 3  |  Provisional numerical evidence');c.drawRightString(W-42,27,str(page));return H-115

def heading(t,y):
    c.setFillColor(accent);c.setFont('Helvetica-Bold',13);c.drawString(42,y,t);return y-12

def table(headers, data, widths, y, size=8.4):
    x0=42;rh=20;c.setFillColor(ink);c.rect(x0,y-rh,sum(widths),rh,fill=1,stroke=0);c.setFont('Helvetica-Bold',size);c.setFillColor(white);x=x0
    for h,w in zip(headers,widths):c.drawString(x+5,y-13,h);x+=w
    y-=rh
    for i,row in enumerate(data):
        c.setFillColor(pale if i%2==0 else white);c.rect(x0,y-rh,sum(widths),rh,fill=1,stroke=0);c.setFillColor(ink);c.setFont('Helvetica',size);x=x0
        for v,w in zip(row,widths):c.drawString(x+5,y-13,str(v));x+=w
        y-=rh
    return y

def chart(y, title, curves, xmax, ymax, xlab, ylab):
    x0=83; y0=y-185; w=440;h=150;c.setFillColor(ink);c.setFont('Helvetica-Bold',11);c.drawString(42,y,title);c.setFont('Helvetica',8)
    for j in range(5):
        t=j*ymax/4;yy=y0+j*h/4;c.setStrokeColor(HexColor('#D7E3E9'));c.line(x0,yy,x0+w,yy);c.setFillColor(muted);c.drawRightString(x0-5,yy-3,f'{t:.3g}')
    for j in range(6):
        x=j*xmax/5;xx=x0+w*j/5;c.setFillColor(muted);c.drawCentredString(xx,y0-12,f'{x:.0f}')
    c.setStrokeColor(ink);c.line(x0,y0,x0+w,y0);c.line(x0,y0,x0,y0+h);c.setFillColor(muted);c.drawCentredString(x0+w/2,y0-25,xlab);c.drawString(x0,y0+h+8,ylab)
    for name,vals,col in curves:
        c.setStrokeColor(HexColor(col));c.setFillColor(HexColor(col));c.setLineWidth(1.5);pts=[(x0+x/xmax*w,y0+v/ymax*h) for x,v in vals]
        for p,q in zip(pts,pts[1:]):c.line(*p,*q)
        for x,v in pts:c.circle(x,v,2.5,fill=1,stroke=0)
    lx=83
    for name,_,col in curves:
        c.setFillColor(HexColor(col));c.rect(lx,y0-46,10,3,fill=1,stroke=0);c.setFillColor(ink);c.setFont('Helvetica',8);c.drawString(lx+14,y0-48,name);lx+=145
    return y0-57

y=start('CFD study of three profiles','Kaustabh Maji  |  28 December 2026  |  Design and method')
y=para('<b>Scope.</b> A virtual 2D axisymmetric external-flow exercise comparing three prescribed profiles at five inlet speeds. All 15 numerical cases completed, but mesh independence was not demonstrated. This document reports the computed evidence, not a validated physical design.',42,y)-18
y=heading('Model setup',y)
y=table(['Parameter','Choice / value'],[['Profiles','Conical, ellipsoidal, tangent ogive'],['Common dimensions','D = 100 mm; L = 200 mm; afterbody = 200 mm'],['Domain','5-degree wedge; upstream 1 m, downstream 1.5 m'],['Reference air','1.225 kg/m3; mu = 1.7894e-5 Pa s; 288.15 K'],['Reference pressure','101,325 Pa'],['Inlet speeds','10, 40, 73.0367, 110, 150 m/s'],['Solver','OpenFOAM v2606 / rhoSimpleFoam'],['Postprocessing','ParaView 6.2.1; OpenFOAM force and y+ objects'],['Flow model','Steady RANS k-omega SST; ideal gas; energy on']],[143,356],y)-17
y=heading('Method and reasoning',y)
y=para('A wedge reduces the computational cost of rotationally symmetric flow. The same nominal fine resolution (54,900 cells) and inlet conditions were used for the sweep. The prescribed constant viscosity, ideal gas density and energy equation accommodate density and temperature changes. SST represents wall effects and mixing in the wake; the wall-resolution results constrain its accuracy. No-slip walls, velocity inlet and farfield, pressure outlet and wedge boundaries were used. Pressure reference was set to 101325 Pa; the nose patch alone was integrated. OpenFOAM replaces the requested ANSYS Fluent because ANSYS was unavailable on this machine.',42,y)-16
y=heading('Reference calculations',y)
y=para('Re = rho V D / mu; baseline velocity = Re mu / (rho D) = 73.0367 m/s. Reference area = pi D^2 / 4. Nose-sector axial force is multiplied by 72 for the axisymmetric equivalent, and C_D = F_D / (0.5 rho V^2 A). These conversions assume rotational symmetry; the ellipsoidal numerical symmetry issue is noted later.',42,y)
c.showPage()
y=start('Numerical verification','Mesh refinement, iterative stability and limitations')
y=para('All mesh checks reached Mesh OK. However, a mesh check is not evidence of mesh-independent flow quantities. Four baseline conical mesh levels were run to 2,000 iterations.',42,y)-16
y=table(['Mesh','Cells','Wedge axial (N)','Change (%)','Mean nose y+'],[[m['mesh'],m['cells'],f"{float(m['wedge_axial_force_N']):.7f}",f"{float(m['change_from_previous_pct']):+.2f}" if m['change_from_previous_pct'] else '-',f"{float(m['nose_yplus_mean']):.1f}"] for m in meshes],[95,75,115,100,114],y)-22
y=chart(y,'Conical baseline: mesh sensitivity',[('Computed values',[(float(m['cells']),float(m['wedge_axial_force_N'])) for m in meshes],'#246CA5')],100000,.016,'Cells','Wedge force (N)')-9
y=heading('Verification assessment',y)
y=para('<b>Failure to demonstrate mesh independence:</b> the fine-to-extra-fine change is 10.23%, above the provisional 5% criterion. The 54,900-cell level was retained for a common-resolution screening, not because it was converged. The curved ellipsoidal mesh still contains 20 faces above 70 degrees nonorthogonality (maximum 73.48 degrees) and max skewness 2.29. The original ellipsoidal mesh had 212 such faces. This limits confidence in cross-profile comparison.',42,y)-13
y=para('<b>Iterative evidence:</b> all 15 cases reached iteration 2000; last-100 force range 0.001023% to 0.02306%. This is short-window stability, not proof of spatial convergence. Ellipsoidal baseline max |Uz| = 0.0836 m/s, compared with near-zero values in the other two baseline cases. Base-wall y+ values remain high. No experimental validation, domain-size study, or physical certification was performed.',42,y)
c.showPage()
y=start('Computed results','Raw saved outputs, common-resolution screening only')
y=para('Sector forces were converted to axisymmetric equivalents in the recorded CSV. The tabulated values are provisional; the mesh sensitivity and symmetry limitations preclude a defensible validated ranking.',42,y)-14
y=table(['Profile','V (m/s)','Re','Mach','F (N)','C_D'],[[labels[r['shape']],f"{float(r['velocity_m_s']):.2f}",f"{float(r['Re_D']):.3g}",f"{float(r['Mach']):.3f}",f"{float(r['axisymmetric_force_N']):.5f}",f"{float(r['drag_coefficient']):.5f}"] for r in rows],[114,65,85,65,85,85],y)-20
curves=[(labels[k],[(float(r['velocity_m_s']),float(r['axisymmetric_force_N'])) for r in rows if r['shape']==k],v) for k,v in colors.items()]
ymax=math.ceil(max(v for _,p,_ in curves for _,v in p));y=chart(y,'Recorded force versus inlet speed (unvalidated)',curves,150,ymax,'Inlet speed (m/s)','Equivalent force (N)')-6
para('The plot is a visualization of the saved numerical data, not a design recommendation. Small differences must be interpreted against the unresolved mesh error.',42,y,sz=9)
c.showPage()
y=start('Baseline flow and mesh views','Actual OpenFOAM VTK fields rendered with ParaView')
y=para('Each row displays the same baseline case at 73.0367 m/s. Left: midplane mesh close-up. Right: midplane velocity with integrated streamlines viewed along z. Identical velocity limits are used across all cases (0 to 190.853 m/s).',42,y)-11
for k in labels:
    c.setFillColor(accent);c.setFont('Helvetica-Bold',12);c.drawString(42,y,labels[k]);y-=9
    for i,suffix in enumerate(['mesh','streamlines']):
        p=fig/f'{k}_73ms_{suffix}.png';c.drawImage(str(p),42+i*253,y-141,246,141,preserveAspectRatio=True,anchor='c')
    y-=155
para('The projected streamlines are computed from saved 3D wedge velocity data; they are not experimental flow visualization. The mesh images show midplane slices; colors indicate velocity in the right-hand panels.',42,y-4,sz=9)
c.showPage()
y=start('Interpretation and evidence','What is established, and what remains unresolved')
y=heading('Compressibility and uncertainty',y)
y=para('The freestream Mach number increases from about 0.029 at the minimum speed to 0.441 at the maximum. Density variation is increasingly relevant toward the upper end, so retaining the energy and ideal-gas models is appropriate. Force histories settle near the end of the runs, but the mesh study shows a remaining spatial-discretization effect. This is an academic numerical exercise and does not support a validated physical performance or design claim.',42,y)-20
y=heading('Evidence inventory',y)
y=table(['Item','Contents'],[['15 case directories','OpenFOAM input files, meshes, log files, saved fields, VTK'],['velocity_sweep_results.csv','15 computed results and diagnostic status'],['mesh_sensitivity.csv','Four refinement levels and convergence evidence'],['Figures/','15 contours, three streamline views and three mesh views'],['render_sweep.py','Reproducible ParaView visualization script'],['Other scripts','Case preparation, run scripts, diagnostic extraction']],[168,331],y)-20
y=heading('Conclusion',y)
y=para('The numerical sweep and postprocessing are complete. The reported differences cannot establish a mesh-independent lowest-drag profile, because the conical refinement study has not reached the provisional 5% criterion, the ellipsoidal mesh contains severely nonorthogonal faces, and the near-wall and symmetry limitations remain. The appropriate conclusion is therefore provisional numerical screening with documented uncertainty rather than an asserted validated design ranking. Native ANSYS files are not available; OpenFOAM case files and VTK outputs are supplied instead.',42,y)-18
y=heading('Sources',y);para('ARK Mechanical Subsystem Selection Task, Task 3 (provided brief); saved OpenFOAM v2606 case dictionaries and solver logs; velocity_sweep_results.csv; mesh_sensitivity.csv; ParaView 6.2.1 render outputs. All numeric results were taken from the saved outputs.',42,y,sz=9)
c.showPage();c.save();print(out)
