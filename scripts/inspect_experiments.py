#!/usr/bin/env python3
import csv, collections
from pathlib import Path
p = Path('results/experiments/all_experiments_results.csv')
if not p.exists():
    print('MISSING')
    raise SystemExit(1)

c = collections.Counter()
samples = []
with p.open('r', encoding='utf-8', newline='') as f:
    reader = csv.DictReader(f)
    for i, r in enumerate(reader):
        val = r.get('experiment')
        c[val] += 1
        if i < 8:
            samples.append((i, val, r.get('id')))

print('SAMPLES (first 8 rows):')
for s in samples:
    print(s)
print('\nUNIQUE EXPERIMENT KEYS:', len(c))
print('\nCOUNTS:')
for k, v in c.most_common():
    print(repr(k), v)
