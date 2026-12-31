#!/usr/bin/env python3
"""Reproducible academic CFD sweep, preserving unfinished cases and real logs."""
from pathlib import Path
import csv, math, re, shutil, subprocess, sys

project = Path(__file__).resolve().parent
sim = project / 'Simulations'
root = Path.home() / 'ARK_CFD'
base_v = 500000 * 1.7894e-5 / (1.225 * .1)
shapes = {'conical': 'mesh_fine_v1', 'ellipsoidal': 'profile_ellipsoidal_fine_v2',
          'tangent_ogive': 'profile_tangent_ogive_fine_v1'}
velocities = (10, 40, base_v, 110, 150)
rows = []

def run_logged(case, cmd, name):
    log = case / name
    with log.open('w') as f:
        rc = subprocess.run(cmd, cwd=case, stdout=f, stderr=subprocess.STDOUT).returncode
    if rc:
        print('\n'.join(log.read_text(errors='replace').splitlines()[-25:]), flush=True)
        raise RuntimeError(f'{name} failed ({rc}); case retained: {case}')
    return log

def data(case, folder, filename):
    rows = []
    for p in sorted((case / 'postProcessing' / folder).glob('*/' + filename)):
        rows += [line.split() for line in p.read_text().splitlines() if line.strip() and not line.startswith('#')]
    return rows

def save_row(shape, v, case):
    force = {float(r[0]): r for r in data(case, 'surfaceForces', 'force.dat')}
    r = force[2000]
    fx, fp, fv = float(r[1]), float(r[4]), float(r[7])
    assert all(math.isfinite(x) for x in (fx, fp, fv)) and math.isclose(fx, fp+fv, rel_tol=1e-6, abs_tol=1e-10)
    recent = [float(r[1]) for t, r in force.items() if 1900 <= t <= 2000]
    assert len(recent) >= 2
    drift = 100 * (max(recent)-min(recent)) / max(abs(fx), 1e-12)
    yp = {r[1]: [float(x) for x in r[2:5]] for r in data(case, 'nearWall', 'yPlus.dat') if float(r[0]) == 2000}
    area = math.pi * .1**2 / 4
    equiv = 72 * fx  # 360/5 sector scaling, an axisymmetric approximation
    row = dict(shape=shape, velocity_m_s=v, Re_D=1.225*v*.1/1.7894e-5,
               Mach=v/math.sqrt(1.4*287.05*288.15), cells=54900, iteration=2000,
               wedge_force_x_N=fx, wedge_pressure_x_N=fp, wedge_viscous_x_N=fv,
               axisymmetric_force_N=equiv, drag_coefficient=equiv/(.5*1.225*v*v*area),
               last100_force_range_pct=drift, nose_yplus_min=yp['nose'][0], nose_yplus_max=yp['nose'][1],
               nose_yplus_mean=yp['nose'][2], base_yplus_mean=yp['base'][2],
               status='provisional; force drift above 1%' if drift > 1 else 'provisional; mesh independence unestablished',
               case=case.name)
    rows.append(row)
    with (project / 'velocity_sweep_results.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r['shape'], r['velocity_m_s'])))
    print(f'Completed {shape} at {v:.5g} m/s; last-100 force range {drift:.4g}%; provisional.', flush=True)

def copy_case(case):
    target = sim / case.name
    if target.exists():
        if (target/'COMPLETE').exists() and list((target/'postProcessing'/'surfaceForces').glob('*/force.dat')):
            return
        raise RuntimeError(f'Windows copy already exists but incomplete: {target}; preserve and review')
    partial = sim / (case.name+'.partial')
    if partial.exists(): raise RuntimeError(f'Unfinished Windows copy exists: {partial}')
    partial.mkdir()
    for path in case.iterdir():
        if path.name in ('0','1900','2000','constant','system','postProcessing','VTK','COMPLETE') or path.name.startswith('log.'):
            dst = partial / path.name
            if path.is_dir(): shutil.copytree(path, dst)
            elif path.is_file(): shutil.copy2(path, dst)
    assert (partial/'COMPLETE').is_file()
    partial.rename(target)

def prepare(template, case, v):
    if case.exists(): raise RuntimeError(f'Unfinished case already exists; preserving it: {case}')
    case.mkdir()
    for d in ('0','constant','system'): shutil.copytree(template/d, case/d)
    shutil.copy2(template/'log.checkMesh', case/'log.checkMesh')
    p = case/'0/U'; s = p.read_text()
    s,n = re.subn(r'\buniform\s*\(73\.0367347\s+0\s+0\)', f'uniform ({v:.12g} 0 0)', s)
    assert n == 4, (p,n); p.write_text(s)
    for nm, ref, power in [('k','0.8001546922115783',2), ('omega','233.30729090018212',1)]:
        p = case/'0'/nm; s = p.read_text(); n = s.count(ref); assert n == 8, (p,n)
        p.write_text(s.replace(ref, f'{float(ref)*(v/base_v)**power:.12g}'))
    ctrl = (case/'system/controlDict').read_text()
    assert re.search(r'\bstartFrom\s+startTime\s*;', ctrl) and re.search(r'\bendTime\s+2000\s*;', ctrl)
    assert 'Mesh OK' in (case/'log.checkMesh').read_text()

def solve(case):
    log = run_logged(case, ['rhoSimpleFoam'], 'log.rhoSimpleFoam')
    assert re.search(r'^End\s*$', log.read_text(errors='replace'), re.M) and (case/'2000').is_dir(), case
    run_logged(case, [sys.executable, str(project/'inspect_diagnostic.py'), str(case), '--previous', '1900', '--latest', '2000'], 'log.fieldcheck')
    run_logged(case, ['foamToVTK','-latestTime'], 'log.VTK')
    (case/'COMPLETE').touch()

if __name__ == '__main__':
    if not shutil.which('rhoSimpleFoam'): sys.exit('Source OpenFOAM first.')
    tangent = root/shapes['tangent_ogive']
    if not (tangent/'COMPLETE').is_file():
        print('First: completing tangent-ogive baseline diagnostic.', flush=True)
        subprocess.run(['bash',str(project/'run_profile_baseline.sh'),'tangent_ogive'],check=True)
    for shape,name in shapes.items():
        case = root/name; assert (case/'COMPLETE').is_file(), f'Missing baseline {case}'
        save_row(shape,base_v,case); copy_case(case)
    for v in velocities:
        if v == base_v: continue
        for shape,name in shapes.items():
            case = root/f'sweep_{shape}_{int(v)}ms_v1'
            if (case/'COMPLETE').is_file(): print(f'Skipping completed {case.name}',flush=True)
            else:
                print(f'Running {shape}, {v:g} m/s',flush=True)
                prepare(root/name,case,v); solve(case)
            save_row(shape,v,case); copy_case(case)
    assert len(rows)==15
    print(f'Completed numerical sweep: {len(rows)} cases. Review all provisional results and limitations.',flush=True)
