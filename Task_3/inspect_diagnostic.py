#!/usr/bin/env python3
"""Read-only diagnostic of saved ASCII OpenFOAM fields; not validation by itself."""
import argparse
import math
import re
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('case', type=Path)
p.add_argument('--previous', default='900')
p.add_argument('--latest', default='1000')
a = p.parse_args()

def read_field(path):
    text = path.read_text(encoding='ascii')
    m = re.search(r'\binternalField\s+nonuniform\s+List<(scalar|vector)>\s+(\d+)\s*\((.*?)\)\s*;', text, re.S)
    if not m:
        raise ValueError(f'Expected nonuniform ASCII scalar/vector field: {path}')
    kind, count, body = m.groups()
    count = int(count)
    if kind == 'vector':
        values = [tuple(map(float, v.split())) for v in re.findall(r'\(([^()]*)\)', body)]
        assert all(len(v) == 3 for v in values)
    else:
        values = [(float(v),) for v in body.split()]
    assert len(values) == count, (path, len(values), count)
    assert all(math.isfinite(x) for v in values for x in v), f'Non-finite field: {path}'
    return values

for name in ('p', 'T', 'U'):
    prev = read_field(a.case / a.previous / name)
    curr = read_field(a.case / a.latest / name)
    assert len(prev) == len(curr) and len(curr) > 0
    d = [math.dist(x, y) for x, y in zip(prev, curr)]
    rms = math.sqrt(sum(x*x for x in d) / len(d))
    print(f'{name}: {len(curr)} cells; max absolute change={max(d):.8g}; RMS change={rms:.8g}')
    if name == 'U':
        print(f'  max |Uz| at {a.latest}: {max(abs(v[2]) for v in curr):.8g} m/s')
print('Field-change diagnostic only; no mesh independence or performance validation implied.')
