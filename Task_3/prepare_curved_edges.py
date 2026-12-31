#!/usr/bin/env python3
"""Create curved edges on the same educational axisymmetric mesh topology."""
from pathlib import Path
import argparse, math, re
p=argparse.ArgumentParser();p.add_argument('shape',choices=('ellipsoidal','tangent_ogive'));p.add_argument('dictionary',type=Path);a=p.parse_args()
s=a.dictionary.read_text()
assert 'hex (1 6 7 2 1 8 9 4)' in s, 'Unexpected template vertex numbering'
assert re.search(r'\bedges\s*\(\s*\)\s*;',s), 'Template must have straight edges'
L,R=0.2,0.05;half=math.radians(2.5);points=[]
for i in range(1,240):
    t=i/240
    if a.shape=='ellipsoidal':
        theta=t*math.pi/2;x=L*(1-math.cos(theta));r=R*math.sin(theta)
    else:
        x=L*t;radius=(L*L+R*R)/(2*R);r=math.sqrt(radius*radius-(L-x)**2)+R-radius
    assert 0<x<L and 0<r<R
    points.append((x,r))
lines=['edges','(']
for sign,end in [(-1,6),(1,8)]:
    lines.extend([f'    polyLine 1 {end}','    ('])
    lines.extend(f'        ({x:.12g} {r*math.cos(half):.12g} {sign*r*math.sin(half):.12g})' for x,r in points)
    lines.append('    )')
lines.append(');')
s=re.sub(r'\bedges\s*\(\s*\)\s*;','\n'.join(lines),s,count=1)
a.dictionary.write_text(s)
print(f'Created {a.shape} curved edges with {len(points)} intermediate points per wedge edge.')
