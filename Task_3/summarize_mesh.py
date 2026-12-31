"""Summarize the actual saved mesh-sensitivity force and wall-resolution files."""
from pathlib import Path
import csv, math
root=Path(__file__).resolve().parent
sim=root/'Simulations'
cases=[('coarse',13725,'mesh_coarse_v1'),('medium',24400,'postcheck.LZTPsz'),('fine',54900,'mesh_fine_v1'),('extra_fine',97600,'mesh_extra_v1')]
rows=[]
for level,cells,name in cases:
    path=sim/name
    if not path.exists():continue
    def data_files(kind,filename):
        data=[]
        for f in sorted((path/'postProcessing'/kind).glob('*/'+filename)):
            data.extend(line.split() for line in f.read_text().splitlines() if line.strip() and not line.startswith('#'))
        return data
    force={float(r[0]):r for r in data_files('surfaceForces','force.dat')}; assert 2000 in force,(level,force.keys())
    t,fx,_,__,fp,___,____,fv,*_=map(float,force[2000]);assert math.isclose(fx,fp+fv,rel_tol=1e-6)
    yp={r[1]:list(map(float,r[2:5])) for r in data_files('nearWall','yPlus.dat') if float(r[0])==2000}
    last=[float(r[1]) for k,r in force.items() if 1900<=k<=2000]
    assert len(last)>=2 and 'nose' in yp
    rows.append(dict(mesh=level,cells=cells,iteration=int(t),wedge_axial_force_N=fx,wedge_pressure_x_N=fp,wedge_viscous_x_N=fv,last_100_force_range_pct=100*(max(last)-min(last))/abs(fx),nose_yplus_min=yp['nose'][0],nose_yplus_max=yp['nose'][1],nose_yplus_mean=yp['nose'][2],base_yplus_mean=yp['base'][2]))
for i,r in enumerate(rows):
    r['change_from_previous_pct']='' if i==0 else 100*(r['wedge_axial_force_N']/rows[i-1]['wedge_axial_force_N']-1)
with (root/'mesh_sensitivity.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for r in rows:print(r['mesh'],r['cells'],r['wedge_axial_force_N'],r['change_from_previous_pct'],r['last_100_force_range_pct'])
print('Saved mesh_sensitivity.csv; no mesh independence inferred.')
