# Independent seed reproduction of 72 training records (one per train group) of runs/ieee39_static_a_88d748d4.
# Read-only: opens only train-split records_g*.npz; writes nothing. Run with -B and BLAS=1.
import os, sys, json
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'
sys.dont_write_bytecode = True
REPO = r'C:\ieee39\ieee14-39-dsa-fdia-dataset'
sys.path.insert(0, os.path.join(REPO, 'generator'))
import numpy as np
import static_core39 as sc
sys.stdout.reconfigure(encoding='utf-8')
RUN = os.path.join(REPO, 'runs', 'ieee39_static_a_88d748d4')
split = {}
for fn in ('split_assignment_ieee39.json', 'split_assignment_ieee39_ext.json'):
    for G in json.load(open(os.path.join(REPO, 'on_kayit', fn), encoding='utf-8')): split[int(G['group_id'])] = G['split']
train = sorted(g for g, s in split.items() if s == 'train'); assert len(train) == 72
byop = {}
for run in ('ieee39_full_v1', 'ieee39_full_v1_ext_297bb456'):
    for p in json.load(open(os.path.join(REPO, 'runs', run, 'points.json'), encoding='utf-8'))['points']: byop[p['op_id']] = p
rng = np.random.default_rng(20261111)
def conv(f, v):
    if f in sc.BOOL_ARR: return np.array([v], bool)
    if f in sc.FLOAT_ARR: return np.array([v], float)
    if f in sc.INT_SCALAR: return np.array([int(v) if v is not None and v == v else -1], np.int64)
    if f in sc.FLOAT_SCALAR: return np.array([float(v) if v is not None else np.nan], float)
    return np.array([sc._as_str(v)], dtype=str)
bad = []; n = 0
for gid in train:
    with np.load(os.path.join(RUN, f'records_g{gid}.npz'), allow_pickle=False) as d:
        cols = {k: d[k] for k in d.files}
    i = int(rng.integers(len(cols['record_id'])))
    op = str(cols['op_id'][i]); k = int(cols['noise_id'][i]); p = byop[op]
    assert p['split'] == 'train' and int(p['group_id']) == gid
    rec = sc.clean_record(p, k); n += 1
    for f in sc.A_FIELDS:
        a = conv(f, rec[f]); b = cols[f][i:i + 1]
        same = (a.tolist() == b.tolist()) if a.dtype.kind in 'US' else (a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes())
        if not same: bad.append((gid, str(cols['record_id'][i]), f))
print('reproduced', n, 'records x', len(sc.A_FIELDS), 'fields; mismatches', bad[:10], 'n_bad', len(bad))
print('BLAS', {v: os.environ[v] for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')}, 'numpy', np.__version__)
