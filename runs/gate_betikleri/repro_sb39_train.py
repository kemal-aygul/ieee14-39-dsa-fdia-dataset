# Independent seed reproduction of a random sample of TRAINING derived records of runs/ieee39_static_b_88d748d4 (B4 gate).
# Read-only: opens only train-split records_g*.npz / attack_log_g*.jsonl (S-b) and train-split parents (S-a 88d748d4); writes nothing.
# Uses the production builder (static_core39.build_derivative) with the parent clean record, the point and the non-test magnitude pool.
# Run with -B and BLAS = 1.
import os, sys, json, time
for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'
sys.dont_write_bytecode = True
REPO = r'C:\ieee39\ieee14-39-dsa-fdia-dataset'
sys.path.insert(0, os.path.join(REPO, 'generator'))
import numpy as np
import gen_core39 as g
import static_core39 as sc
sys.stdout.reconfigure(encoding='utf-8')
SB = os.path.join(REPO, 'runs', 'ieee39_static_b_88d748d4'); SA = os.path.join(REPO, 'runs', 'ieee39_static_a_88d748d4')
split = {}
for fn in ('split_assignment_ieee39.json', 'split_assignment_ieee39_ext.json'):
    for G in json.load(open(os.path.join(REPO, 'on_kayit', fn), encoding='utf-8')): split[int(G['group_id'])] = G['split']
train = sorted(gg for gg, s in split.items() if s == 'train'); assert len(train) == 72
pts = []
for run in ('ieee39_full_v1', 'ieee39_full_v1_ext_297bb456'):
    pts += json.load(open(os.path.join(REPO, 'runs', run, 'points.json'), encoding='utf-8'))['points']
byop = {p['op_id']: p for p in pts}; assert len(byop) == len(pts)
mags = sc.magnitude_pool(pts); ctx = sc.DerivCtx(mags)
rep = json.load(open(os.path.join(SB, 'report.json'), encoding='utf-8'))
man = json.load(open(os.path.join(SB, 'manifest.json'), encoding='utf-8'))
print('magnitude pool n', len(mags), 'manifest', man['magnitude_pool_n'], 'median', float(np.median(mags)), 'report.T5 event_norm p50', rep['tests']['T5']['report']['event_norm']['p50'])
FAMS = ['C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3']
def conv(f, v):
    if f in sc.BOOL_ARR: return np.array([v], bool)
    if f in sc.FLOAT_ARR: return np.array([v], float)
    if f in sc.INT_SCALAR: return np.array([int(v) if v is not None and v == v else -1], np.int64)
    if f in sc.FLOAT_SCALAR: return np.array([float(v) if v is not None else np.nan], float)
    return np.array([sc._as_str(v)], dtype=str)
rng = np.random.default_rng(20261112)
PER_GROUP = 2
bad = []; badlog = []; n = 0; fam_n = {}; feas_n = {}; t0 = time.time(); j = 0
for gid in train:
    assert split[gid] == 'train'
    with np.load(os.path.join(SB, f'records_g{gid}.npz'), allow_pickle=False) as d: cols = {k: d[k] for k in d.files}
    with np.load(os.path.join(SA, f'records_g{gid}.npz'), allow_pickle=False) as d: pcols = {k: d[k] for k in d.files}
    logs = open(os.path.join(SB, f'attack_log_g{gid}.jsonl'), encoding='utf-8').read().splitlines()
    assert len(logs) == len(cols['record_id'])
    prid = {str(x): i for i, x in enumerate(pcols['record_id'])}; rid = {str(x): i for i, x in enumerate(cols['record_id'])}
    for _ in range(PER_GROUP):
        fam = FAMS[j % 9]; j += 1
        ci = int(rng.integers(len(pcols['record_id'])))
        clean = sc.load_records_row(pcols, ci)
        assert clean['split'] == 'train' and int(clean['group_id']) == gid
        p = byop[clean['op_id']]; assert p['split'] == 'train'
        rec, lg = sc.build_derivative(clean, p, fam, ctx); n += 1
        i = rid[rec['record_id']]
        fam_n[fam] = fam_n.get(fam, 0) + 1; feas_n[fam] = feas_n.get(fam, 0) + int(rec['feasible'])
        for f in sc.B_FIELDS:
            a = conv(f, rec[f]); b = cols[f][i:i + 1]
            same = (a.tolist() == b.tolist()) if a.dtype.kind in 'US' else (a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes())
            if not same: bad.append((gid, rec['record_id'], f))
        if set(cols.keys()) != set(sc.B_FIELDS): bad.append((gid, 'fieldset', sorted(set(cols) ^ set(sc.B_FIELDS))))
        if json.loads(logs[i]) != json.loads(json.dumps(lg, default=g._jdef)): badlog.append((gid, rec['record_id']))
print('reproduced', n, 'training derived records x', len(sc.B_FIELDS), 'fields; per family', fam_n, 'feasible', feas_n)
print('field mismatches', bad[:10], 'n_bad', len(bad), '| attack_log mismatches', badlog[:5], 'n', len(badlog))
print('elapsed s', round(time.time() - t0, 1), 'BLAS', {v: os.environ[v] for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')}, 'numpy', np.__version__, 'code_version', g.code_version(['gen_core39.py', 'static_core39.py', 'static39.py'])[:8])
