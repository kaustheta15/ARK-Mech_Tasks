"""Extract only full-load, completed CalculiX cases to CSV/JSON and VTK."""
from pathlib import Path
import csv
import json
import math
import re

root=Path(__file__).resolve().parent
sim=root/'Simulations'
geo={v['name']:v for v in json.loads((root/'variant_geometry.json').read_text())}
baseline_volume=13800.071164495346


def read_mesh(path):
    lines=path.read_text().splitlines()
    i=lines.index('$Nodes'); n=int(lines[i+1])
    nodes={int(t[0]):tuple(map(float,t[1:])) for t in map(str.split,lines[i+2:i+2+n])}
    i=lines.index('$Elements'); n=int(lines[i+1]); elements={}
    for line in lines[i+2:i+2+n]:
        t=list(map(int,line.split()))
        if t[1]==11:
            ids=t[3+t[2]:]
            elements[t[0]]=ids[:8]+[ids[9],ids[8]]
    return nodes,elements


def von_mises(s):
    x,y,z,xy,xz,yz=s
    return math.sqrt(((x-y)**2+(y-z)**2+(z-x)**2)/2+3*(xy**2+xz**2+yz**2))


def frd_fields(path):
    fields={}; kind=None; count=0
    for line in path.read_text().splitlines():
        if line.startswith(' -4'):
            kind=line.split()[1]
            count=6 if kind=='STRESS' else 3 if kind in ('DISP','FORC') else 0
            if count: fields[kind]={}
        elif line.startswith(' -3'): kind=None;count=0
        elif kind and count and line.startswith(' -1'):
            n=int(line[3:13])
            fields[kind][n]=tuple(float(line[13+12*j:25+12*j]) for j in range(count))
    return fields


def fixed_nodes(inp):
    fixed=set(); inside=False
    for line in inp.read_text().splitlines():
        if line.startswith('*NSET,NSET=FIXED'): inside=True;continue
        if line.startswith('*'): inside=False
        if inside: fixed.update(map(int,line.split(',')))
    return fixed


def write_vtk(path,nodes,elements,fields):
    ids=list(nodes); index={n:i for i,n in enumerate(ids)}
    # Legacy ASCII VTK. Store actual geometry and separate displacement array;
    # visualization can display the undeformed or true displacement geometry.
    with path.open('w',encoding='ascii') as f:
        f.write('# vtk DataFile Version 3.0\nAcademic static FEA output\nASCII\nDATASET UNSTRUCTURED_GRID\n')
        f.write(f'POINTS {len(ids)} double\n')
        for n in ids:f.write(' '.join(map(str,nodes[n]))+'\n')
        f.write(f'CELLS {len(elements)} {11*len(elements)}\n')
        for conn in elements.values():f.write('10 '+' '.join(str(index[n]) for n in conn)+'\n')
        f.write(f'CELL_TYPES {len(elements)}\n'+('24\n'*len(elements)))
        f.write(f'POINT_DATA {len(ids)}\nVECTORS Displacement double\n')
        for n in ids:f.write(' '.join(map(str,fields['DISP'][n]))+'\n')
        f.write('SCALARS DisplacementMagnitude double 1\nLOOKUP_TABLE default\n')
        for n in ids:f.write(str(math.sqrt(sum(q*q for q in fields['DISP'][n])))+'\n')
        f.write('SCALARS NodalVonMises double 1\nLOOKUP_TABLE default\n')
        for n in ids:f.write(str(von_mises(fields['STRESS'][n]))+'\n')


results=[]
for sta in sorted(sim.glob('*.sta')):
    name=sta.stem
    dat=sim/(name+'.dat'); frd=sim/(name+'.frd'); inp=sim/(name+'.inp')
    if not all(p.exists() for p in (dat,frd,inp)): continue
    rows=[line.split() for line in sta.read_text().splitlines() if re.match(r'^\s+\d+\s+\d+\s+\d+\s+\d+\s',line)]
    if not rows or abs(float(rows[-1][4])-1)>1e-6:
        print('INCOMPLETE',name);continue
    mode=None; maxu=(0,None,None); maxs=(0,None,None); umap={}; stress=[]
    for line in dat.read_text().splitlines():
        if 'displacements (' in line: mode='u';umap={};continue
        if 'stresses (' in line: mode='s';stress=[];continue
        p=line.split()
        try:
            if mode=='u' and len(p)==4:
                node=int(p[0]);d=tuple(map(float,p[1:]));umap[node]=d
            elif mode=='s' and len(p)==8:
                eid,ip=map(int,p[:2]);s=tuple(map(float,p[2:]));stress.append((von_mises(s),eid,ip))
        except ValueError: continue
    maxu=max((math.sqrt(sum(q*q for q in d)),n,d) for n,d in umap.items())
    maxs=max(stress)
    nodes,elements=read_mesh(sim/(name+'.msh'))
    fields=frd_fields(frd); fix=fixed_nodes(inp)
    reaction=[sum(fields['FORC'][n][i] for n in fix) for i in range(3)]
    conn=elements[maxs[1]][:4]
    centroid=[sum(nodes[n][i] for n in conn)/4 for i in range(3)]
    setup=json.loads((sim/(name+'_setup.json')).read_text())
    design=name.rsplit('_',1)[0]
    volume=baseline_volume if design=='baseline' else geo[design]['volume_mm3']
    size=float(name.rsplit('_',1)[1].removesuffix('mm').replace('p','.'))
    item=dict(case=name,design=design,mesh_size_mm=size,cad_volume_mm3=volume,mass_g=volume*.00115,
              nodes=len(nodes),quadratic_tets=len(elements),fixed_nodes=len(fix),load_area_mm2=setup['load_area_mm2'],sum_force_N=setup['summed_force_N'],
              max_displacement_mm=maxu[0],max_displacement_node=maxu[1],maximum_von_mises_integration_point_MPa=maxs[0],max_stress_element=maxs[1],
              max_stress_ip=maxs[2],approx_stress_centroid_x_mm=centroid[0],approx_stress_centroid_y_mm=centroid[1],approx_stress_centroid_z_mm=centroid[2],
              nominal_yield_ratio=84/maxs[0],nominal_yield_status='PASS' if maxs[0]<=84 else 'FAIL',
              reaction_x_N=reaction[0],reaction_y_N=reaction[1],reaction_z_N=reaction[2],max_nodal_vm_MPa=max(von_mises(s) for s in fields['STRESS'].values()),load_increments=int(rows[-1][1]))
    results.append(item)
    (sim/(name+'_results.json')).write_text(json.dumps(item,indent=2)+'\n')
    write_vtk(sim/(name+'.vtk'),nodes,elements,fields)
    print(name, 'maxU',round(maxu[0],4),'maxVM',round(maxs[0],4),'FoS',round(84/maxs[0],4),'Rz',round(reaction[2],4))

if not results: raise RuntimeError('No full-load cases parsed')
with (root/'comparison_all_cases.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(results[0]));writer.writeheader();writer.writerows(results)
