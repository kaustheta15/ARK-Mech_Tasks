from pathlib import Path
import csv,math
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor,white
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
root=Path(__file__).resolve().parent
W,H=A4; M=42; PW=W-2*M
navy=HexColor('#20364A'); teal=HexColor('#127D86'); gray=HexColor('#526474'); light=HexColor('#EDF4F5'); orange=HexColor('#E27535')
c=canvas.Canvas(str(root/'Task_2_Design_Report.pdf'),pagesize=A4);c.setTitle('ARK Task 2 - Single-input aileron actuation mechanism');c.setAuthor('Kaustabh Maji')
page=0
def start(k,title,sub):
 global page;page+=1;c.setFillColor(teal);c.rect(0,H-8,W,8,fill=1,stroke=0);c.setFont('Helvetica-Bold',9);c.drawString(M,H-37,k.upper());c.setFillColor(navy);c.setFont('Helvetica-Bold',19);c.drawString(M,H-66,title);c.setFillColor(gray);c.setFont('Helvetica',10);c.drawString(M,H-85,sub);return H-110
def p(txt,y,sz=10,leading=None):
 pp=Paragraph(txt,ParagraphStyle('p',fontName='Helvetica',fontSize=sz,leading=leading or sz*1.4,textColor=navy));w,h=pp.wrap(PW,700);pp.drawOn(c,M,y-h);return y-h-10
def h2(txt,y):
 c.setFont('Helvetica-Bold',12);c.setFillColor(teal);c.drawString(M,y-12,txt);return y-22
def tab(data,widths,y):
 t=Table(data,colWidths=widths,rowHeights=24);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('TEXTCOLOR',(0,0),(-1,0),white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTNAME',(0,1),(-1,-1),'Helvetica'),('FONTSIZE',(0,0),(-1,-1),9),('ROWBACKGROUNDS',(0,1),(-1,-1),[light,white]),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),8)]));_,h=t.wrap(PW,600);t.drawOn(c,M,y-h);return y-h-12
def pic(name,y,height):
 c.drawImage(ImageReader(str(root/'RenderedFrames'/name)),M,y-height,width=PW,height=height,preserveAspectRatio=True,anchor='c');return y-height-12
def footer():
 c.setStrokeColor(light);c.line(M,36,W-M,36);c.setFont('Helvetica',8);c.setFillColor(gray);c.drawString(M,24,'ARK Mechanical Team selection | Academic kinematic CAD study');c.drawRightString(W-M,24,str(page));c.showPage()
y=start('Task 2 / Concept','Single-input aileron actuation','Kaustabh Maji | Mechanical selection task | December 2026')
y=p('A rectangular NACA 2412 wing carries one aileron on each side. A centreline rotary crank, with opposed arms, drives two fixed-length pushrods linked to the aileron horns. The kinematic model uses ideal spherical rod-end joints and fixed hinge axes, yielding opposite trailing-edge motion from one input.',y)
y=pic('pose_30.png',y,265)
y=h2('Wing geometry',y)
y=tab([['Parameter','Selected value'],['Nominal chord and span','1,000 mm and 4,000 mm'],['Airfoil','NACA 2412; closed trailing-edge interpretation'],['Aileron span / nominal chord','1,000 mm / 250 mm on each side'],['Aileron span stations','950-1,950 mm each side of centreline'],['Hinge axis','Spanwise, 750 mm aft of leading edge'],['Nominal clearance','25 mm chordwise and 2 mm at each spanwise end']],[PW*.44,PW*.56],y)
y=p('The ailerons are positioned near the tips while retaining small fixed tip sections. The 25% nominal chord and external linkage were chosen for a simple, visible academic mechanism. The clearance was revised after the initial CAD check identified horn interference.',y,9)
footer()
y=start('Task 2 / Motion','Opposite rotation from a single input','Analytical constant-length constraints and CAD position evaluation')
y=p('Let theta be the input rotation about the spanwise axis and delta the corresponding aileron rotation. Both aileron output horns have the same orientation at neutral, while the central crank arms are opposed. The two rod lengths are held constant: |Pout(delta) - Pin(theta)| = L. A bisection solver tracks the continuous neutral branch for each output. Positive delta raises the trailing edge in the global coordinate system.',y)
rows=list(csv.DictReader((root/'motion_validation.csv').open())); dat=[['Input (deg)','Left (deg)','Right (deg)','Opposite?']]
for r in rows[::10]:dat.append([f'{float(r["input_deg"]):+.0f}',f'{float(r["left_aileron_deg"]):+.2f}',f'{float(r["right_aileron_deg"]):+.2f}','Neutral' if float(r['input_deg'])==0 else 'Yes'])
y=tab(dat,[PW*.25]*4,y)
# chart
x0=M+38;y0=y-163;cw=PW-56;ch=148
c.setStrokeColor(light);c.setLineWidth(.7)
for v in [-20,-10,0,10,20]:
 yy=y0+(v+22)/44*ch;c.line(x0,yy,x0+cw,yy);c.setFillColor(gray);c.setFont('Helvetica',8);c.drawRightString(x0-6,yy-3,str(v))
for v in [-30,-15,0,15,30]:
 xx=x0+(v+30)/60*cw;c.setFillColor(gray);c.setFont('Helvetica',8);c.drawCentredString(xx,y0-12,str(v))
for name,color in [('left_aileron_deg',teal),('right_aileron_deg',orange)]:
 c.setStrokeColor(color);c.setLineWidth(2);path=c.beginPath()
 for i,r in enumerate(rows):
  x=x0+(float(r['input_deg'])+30)/60*cw; yy=y0+(float(r[name])+22)/44*ch
  (path.moveTo if i==0 else path.lineTo)(x,yy)
 c.drawPath(path)
c.setFont('Helvetica-Bold',9);c.setFillColor(teal);c.drawString(M,y0-29,'Left aileron');c.setFillColor(orange);c.drawString(M+100,y0-29,'Right aileron');c.setFillColor(gray);c.drawRightString(W-M,y0-29,'Input angle (deg)')
y=y0-46
y=p('61 input samples from -30 to +30 degrees were solved. Both outputs rotate in opposite directions at every nonzero sample; neutral is zero. Maximum numerical rod-length residual was approximately 2.3e-13 mm. The minimum sampled absolute derivative of rod length with respect to output angle was 0.168 mm/deg, so no zero derivative was observed on the tested branch. Unequal throw is a limitation of the selected geometry.',y,9)
footer()
y=start('Task 2 / Verification','CAD clearance and motion evidence','Actual CAD solid-intersection checks; prescribed academic input travel')
y=pic('pose_00.png',y,238);y=pic('pose_60.png',y,238)
y=p('Upper and lower views show input -30 and +30 degrees using the same CAD parts and viewing direction. The original CAD study identified interference at extreme positions. After revising the chordwise clearance, 182 sampled solid-intersection checks at 13 poses (5-degree spacing) returned no unintended overlap in the tested part pairs. Intended mounting and joint contacts are excluded. This does not certify continuous collision-free motion or physical fit.',y,9)
footer()
y=start('Task 2 / Submission','Deliverables and limitations','Native SolidWorks CAD with independently computed motion demonstration')
y=h2('Why this concept?',y)
y=p('A two-arm crank and pushrods was selected over separate actuators because it meets the single-input concept and gives a readily visible linkage. The two fixed-length constraints make the opposite motion directly verifiable. A geared solution could give more symmetric travel; it was not evaluated in this study.',y)
y=h2('Files and software',y)
y=tab([['Deliverable','File or folder'],['Native SolidWorks assembly','Structured_Aileron_Assembly.SLDASM'],['Representative poses','Assembly_input_-30deg and +30deg'],['Native SolidWorks components','11 SLDPRT and 12 dependent SLDASM files'],['Motion visualization','Task_2_Motion_Demonstration.avi'],['Native motion macro','ARK_Motion.swp; motion transforms CSV'],['Profile and motion evidence','NACA2412_coordinates.csv; motion_validation.csv'],['Clearance evidence','collision_check.csv']],[PW*.40,PW*.60],y)
y=p('FreeCAD 26.3.0 was used for CAD generation, Open CASCADE for actual Boolean intersection checks, and Python for exact rod-length solutions. ParaView/VTK 9.7.2 rendered true CAD tessellations into the motion video. SolidWorks Design 2027 SP0 imported the structured STEP assembly; the link was broken and all 11 component parts and 13 assembly files were saved natively. A VBA macro applied and checked 63 sets of component positions using the analytical transforms and restored the neutral pose. The neutral assembly is fixed at rest, not mate-driven. Two bitmap attempts and a built-in SolidWorks video capture did not visibly demonstrate the verified component motion. The included AVI is a genuine FreeCAD/VTK CAD-derived visualization, not a SolidWorks screen recording.',y)
y=h2('Scope and outstanding checks',y)
y=p('The model is an academic kinematic demonstration. Joint geometry and mount are schematic; loads, material strength, tolerances, backlash, bearing details, manufacturing and flightworthiness have not been assessed. Native SolidWorks CAD and the position-driving macro are supplied. A native mate-constrained mechanism and live screen recording are not supplied. The selection team must decide whether the computed motion demonstration satisfies the recording requirement.',y,9)
footer();c.save();print('Report generated')
