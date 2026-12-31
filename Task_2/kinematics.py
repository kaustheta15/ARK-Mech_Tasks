"""Academic Task 2 kinematic model: positions and CAD geometry (mm, degrees)."""
import math
H=13.333333333333334
LIMIT=30

def pin_in(s,t):
 q=math.radians(t); return (s*-50,600-s*70*math.sin(q),-200+s*70*math.cos(q))

def pin_out(s,d):
 a=math.radians(d); return (s*-1450,750+120*math.sin(a),H-120*math.cos(a))

def length(p,q): return math.sqrt(sum((a-b)**2 for a,b in zip(p,q)))

def rod_length(s): return length(pin_in(s,0),pin_out(s,0))

def angle(s,t):
 target=rod_length(s)
 def f(d): return length(pin_in(s,t),pin_out(s,d))-target
 lo,hi=-40.,40.
 if f(lo)*f(hi)>0: raise ValueError('No continuous-branch root')
 for _ in range(64):
  mid=(lo+hi)/2
  if f(lo)*f(mid)<=0: hi=mid
  else: lo=mid
 return (lo+hi)/2

def profile(n=181):
 upper=[];lower=[]
 for i in range(n):
  x=(1-math.cos(math.pi*i/(n-1)))/2
  m,p,t=.02,.4,.12
  yc=m/p**2*(2*p*x-x*x) if x<p else m/(1-p)**2*(1-2*p+2*p*x-x*x)
  dy=2*m/p**2*(p-x) if x<p else 2*m/(1-p)**2*(p-x)
  th=math.atan(dy)
  yt=5*t*(.2969*math.sqrt(x)-.126*x-.3516*x*x+.2843*x**3-.1036*x**4)
  upper.append((1000*(x-yt*math.sin(th)),1000*(yc+yt*math.cos(th))))
  lower.append((1000*(x+yt*math.sin(th)),1000*(yc-yt*math.cos(th))))
 return upper,lower

if __name__=='__main__':
 import csv
 from pathlib import Path
 out=Path(__file__).resolve().parent
 with (out/'NACA2412_coordinates.csv').open('w',newline='') as f:
  w=csv.writer(f); w.writerow(['surface','chord_mm','height_mm'])
  for label,pts in zip(('upper','lower'),profile()):
   for x,z in pts:w.writerow([label,f'{x:.8f}',f'{z:.8f}'])
 with (out/'motion_validation.csv').open('w',newline='') as f:
  w=csv.writer(f); w.writerow(['input_deg','left_aileron_deg','right_aileron_deg','left_rod_error_mm','right_rod_error_mm','opposite_rotation'])
  for t in range(-LIMIT,LIMIT+1):
   a,b=angle(1,t),angle(-1,t)
   assert t==0 or a*b<0
   w.writerow([t,a,b,length(pin_in(1,t),pin_out(1,a))-rod_length(1),length(pin_in(-1,t),pin_out(-1,b))-rod_length(-1),t==0 or a*b<0])
 print('Motion verified:',[(i,round(angle(1,i),3),round(angle(-1,i),3)) for i in (-30,0,30)])
