"""Convert Gmsh MSH2 Tet10 mesh to an independent academic CalculiX case.

N/mm/MPa units. This is an equivalent static exercise, not a flightworthiness
assessment. Use grade-specific verified data for real engineering decisions.
"""
from collections import defaultdict
import argparse
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parent / "Simulations"
parser = argparse.ArgumentParser()
parser.add_argument('--case', default='baseline_2mm')
parser.add_argument('--volume', type=float, default=13800.071164495346)
args = parser.parse_args()
mesh = root / (args.case + '.msh')
inp = root / (args.case + '.inp')
if inp.exists():
    raise RuntimeError("Refusing to overwrite existing solver input")

lines = mesh.read_text().splitlines()
i = lines.index("$Nodes")
count = int(lines[i + 1])
nodes = {int(row[0]): tuple(map(float, row[1:]))
         for row in map(str.split, lines[i+2:i+2+count])}
i = lines.index("$Elements")
count = int(lines[i + 1])
tets, surfaces = [], defaultdict(list)
for line in lines[i+2:i+2+count]:
    row = list(map(int, line.split()))
    eid, typ, ntags = row[:3]
    tag = row[4]
    ids = row[3+ntags:]
    if typ == 11:
        # Gmsh and CalculiX order the final two quadratic edge nodes differently.
        assert len(ids) == 10
        tets.append((eid, ids[:8] + [ids[9], ids[8]]))
    elif typ == 9:
        surfaces[tag].append(ids)

def bounds(tris):
    return [(min(v), max(v)) for v in zip(*(nodes[n] for tri in tris for n in tri))]

fixed_tags, load_tags = [], []
for tag, tris in surfaces.items():
    bx, by, bz = bounds(tris)
    if all(abs(z-100) < 1e-5 for z in bz):
        fixed_tags.append(tag)
    if abs(bx[0]-70)<1e-5 and abs(bx[1]-80)<1e-5 and bz[0] < -4.9 and bz[1] < 1e-5:
        load_tags.append(tag)
assert len(fixed_tags)==len(load_tags)==1, (fixed_tags, load_tags)
fixed = sorted({n for tri in surfaces[fixed_tags[0]] for n in tri})

# Integrate the quadratic triangle shape functions using a seven-point rule.
# Surface Jacobian uses the curved quadratic mesh coordinates.
quad = [(1/3,1/3,0.225)]
for a,b,w in [(0.05971587178977,0.470142064105115,0.132394152788506),
              (0.797426985353087,0.101286507323456,0.125939180544827)]:
    quad.extend([(a,b,w),(b,a,w),(b,b,w)])

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def xyz_sum(coeffs, xyz):
    return tuple(sum(c*p[j] for c,p in zip(coeffs,xyz)) for j in range(3))

weights = defaultdict(float)
area = 0.0
for tri in surfaces[load_tags[0]]:
    assert len(tri)==6
    xyz = [nodes[n] for n in tri]
    for r,s,w in quad:
        l = 1-r-s
        N = [l*(2*l-1),r*(2*r-1),s*(2*s-1),4*l*r,4*r*s,4*s*l]
        dr = [1-4*l,4*r-1,0,4*(l-r),4*s,-4*s]
        ds = [1-4*l,0,4*s-1,-4*r,4*r,4*(l-s)]
        jac = math.sqrt(sum(x*x for x in cross(xyz_sum(dr,xyz),xyz_sum(ds,xyz))))
        da = 0.5*w*jac
        area += da
        for n,v in zip(tri,N):
            weights[n] += v*da

assert abs(area-50*math.pi)/(50*math.pi)<0.02, area
loads = {n:100*a/area for n,a in weights.items()}
assert abs(sum(loads.values())-100)<1e-8
assert not set(fixed)&set(loads)

# Use checking only on the straight chordal tetrahedron volumes. The curved
# quadratic tetra geometry is more accurate than this preliminary check.
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
vol = 0.0
for eid, ten in tets:
    a,b,c,d = (nodes[j] for j in ten[:4])
    det = sum(x*y for x,y in zip(sub(b,a), cross(sub(c,a),sub(d,a))))
    assert det>0, (eid,det)
    vol += det/6
assert abs(vol-args.volume)/args.volume<0.06, (vol,args.volume)

def write_set(f,name,ids):
    f.write(f"*NSET,NSET={name}\n")
    ids=sorted(ids)
    for i in range(0,len(ids),12):
        f.write(','.join(str(n) for n in ids[i:i+12])+'\n')

with inp.open('w',encoding='ascii') as f:
    f.write(f'*HEADING\nAcademic comparison: {args.case}; PA66 equivalent static load; N, mm, MPa\n*NODE\n')
    for n, xyz in nodes.items():
        f.write(f'{n},'+','.join(f'{x:.10g}' for x in xyz)+'\n')
    f.write('*ELEMENT,TYPE=C3D10,ELSET=EALL\n')
    for eid, ids in tets:
        f.write(f'{eid},'+','.join(map(str,ids))+'\n')
    write_set(f,'ALLNODES',nodes)
    write_set(f,'FIXED',fixed)
    write_set(f,'LOADED',loads)
    f.write('''*MATERIAL,NAME=PA66
*ELASTIC
3500,0.39
*DENSITY
1.15e-9
*SOLID SECTION,ELSET=EALL,MATERIAL=PA66
*BOUNDARY
FIXED,1,3
*STEP,NLGEOM=YES,INC=100
*STATIC
0.1,1.,1e-06,0.1
*CLOAD
''')
    for n,force in sorted(loads.items()):
        if abs(force)>1e-12:
            f.write(f'{n},3,{force:.12g}\n')
    f.write('''*NODE FILE
U,RF
*EL FILE
S
*NODE PRINT,NSET=ALLNODES,FREQUENCY=100
U
*EL PRINT,ELSET=EALL,FREQUENCY=100
S
*END STEP
''')

summary = dict(case=args.case,cad_volume_mm3=args.volume,mass_g=args.volume*.00115,nodes=len(nodes), quadratic_tets=len(tets), fixed_nodes=len(fixed), loaded_nodes=len(loads),
               load_area_mm2=area, expected_area_mm2=50*math.pi, summed_force_N=sum(loads.values()),
               chordal_volume_mm3=vol, material='Ensinger TECAMID 66 natural, representative grade',
               modulus_MPa=3500, poisson_ratio=0.39, poisson_assumption=True,
               density_kg_m3=1150, nominal_yield_MPa=84, nonlinear_geometry=True)
(root/(args.case+'_setup.json')).write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
