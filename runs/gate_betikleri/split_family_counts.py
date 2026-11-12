# Read-only: per split x family counts (total, feasible, feasible&ok) for NON-TEST record files only. Writes nothing.
import json, os, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
REPO = r'C:\ieee39\ieee14-39-dsa-fdia-dataset'; RUN = os.path.join(REPO, 'runs', 'ieee39_static_b_88d748d4')
split = {}
for fn in ('split_assignment_ieee39.json', 'split_assignment_ieee39_ext.json'):
    for G in json.load(open(os.path.join(REPO, 'on_kayit', fn), encoding='utf-8')): split[int(G['group_id'])] = G['split']
out = {}
for gid in range(120):
    if split[gid] == 'test': continue
    with np.load(os.path.join(RUN, f'records_g{gid}.npz'), allow_pickle=False) as d:
        f = d['attack_family']; fe = d['feasible']; se = d['se_code']
    for i in range(len(f)):
        k = (split[gid], str(f[i])); o = out.setdefault(k, [0, 0, 0]); o[0] += 1; o[1] += int(fe[i] == 1); o[2] += int(fe[i] == 1 and str(se[i]) == 'ok')
for s in ('train', 'val', 'cal'):
    print(s, {fam: out[(s, fam)] for fam in ['C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3']})
