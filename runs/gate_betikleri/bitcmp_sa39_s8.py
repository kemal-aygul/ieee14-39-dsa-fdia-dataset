# S8 §4 / Sa39 v2 card §7 bit comparison (gate reviewer, read-only).
# Writes nothing anywhere; prints to stdout only. Opens npz files with allow_pickle=False.
# Non-test group files: every array (key set, dtype, shape, bytes). Test group files: ONLY the 'record_id' key
# (record count + record_id list). features_primary.npz: test rows masked out by record_id BEFORE any comparison;
# test-row values are never compared or summarised (only the row count and the record_id list are used).
import json, os, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
RUNS = r'C:\ieee39\ieee14-39-dsa-fdia-dataset\runs'
ONK = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset\on_kayit'
OLD, NEW = os.path.join(RUNS, 'ieee39_static_a_1e2ab319'), os.path.join(RUNS, 'ieee39_static_a_88d748d4')
opened = []
def jl(p):
    opened.append(p); return json.load(open(p, encoding='utf-8'))
# group split: authority = on_kayit split files; cross-check with constants.json of both runs
split = {}
for fn in ('split_assignment_ieee39.json', 'split_assignment_ieee39_ext.json'):
    for G in jl(os.path.join(ONK, fn)): split[int(G['group_id'])] = G['split']
for run in (OLD, NEW):
    cs = {int(k): v for k, v in jl(os.path.join(run, 'constants.json'))['group_splits'].items()}
    assert cs == split, f'constants.json group_splits != on_kayit split files ({run})'
assert sorted(split) == list(range(120))
nontest = sorted(g for g, s in split.items() if s != 'test'); test = sorted(g for g, s in split.items() if s == 'test')
print('groups nontest', len(nontest), 'test', len(test), 'test gids', test)
def npz(p):
    opened.append(p); return np.load(p, allow_pickle=False)
def same_arr(a, b):
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()
# 1) non-test group files: every array
diffs = []; n_arrays = 0; n_rec_nt = 0; keyset = None
for gid in nontest:
    fn = f'records_g{gid}.npz'
    with npz(os.path.join(OLD, fn)) as do, npz(os.path.join(NEW, fn)) as dn:
        ko, kn = sorted(do.files), sorted(dn.files)
        if ko != kn: diffs.append((fn, 'keyset', ko, kn)); continue
        keyset = keyset or ko
        for k in ko:
            a, b = do[k], dn[k]; n_arrays += 1
            if not same_arr(a, b): diffs.append((fn, k, str(a.dtype), a.shape, str(b.dtype), b.shape))
        n_rec_nt += len(dn['record_id'])
print('NONTEST files', len(nontest), 'arrays compared', n_arrays, 'records', n_rec_nt, 'keys/file', len(keyset), keyset)
print('NONTEST diffs', diffs)
# 2) test group files: only record_id
tdiffs = []; test_ids_new = []; n_rec_t = 0
for gid in test:
    fn = f'records_g{gid}.npz'
    with npz(os.path.join(OLD, fn)) as do, npz(os.path.join(NEW, fn)) as dn:
        ro, rn = do['record_id'], dn['record_id']           # the only key loaded from test files
        if not (len(ro) == len(rn) and ro.tolist() == rn.tolist()): tdiffs.append((fn, len(ro), len(rn)))
        test_ids_new += rn.tolist(); n_rec_t += len(rn)
print('TEST files', len(test), 'records', n_rec_t, 'record_id list diffs', tdiffs)
tid = set(test_ids_new); assert len(tid) == len(test_ids_new)
# 3) features_primary.npz: mask test rows first, compare non-test rows only
fdiffs = []
with npz(os.path.join(OLD, 'features_primary.npz')) as fo, npz(os.path.join(NEW, 'features_primary.npz')) as fn_:
    ko, kn = sorted(fo.files), sorted(fn_.files)
    print('FEATURES keys equal', ko == kn, kn)
    rid_o, rid_n = fo['record_id'], fn_['record_id']
    print('FEATURES rows old/new', len(rid_o), len(rid_n), 'record_id list equal (all rows, ids only)', rid_o.tolist() == rid_n.tolist())
    mo = ~np.isin(rid_o, list(tid)); mn = ~np.isin(rid_n, list(tid))
    print('FEATURES nontest rows old/new', int(mo.sum()), int(mn.sum()), 'test rows masked old/new', int((~mo).sum()), int((~mn).sum()))
    for k in kn if ko == kn else []:
        a = fo[k][mo]; b = fn_[k][mn]                       # test rows dropped immediately; never compared
        if not same_arr(a, b): fdiffs.append((k, str(a.dtype), a.shape, str(b.dtype), b.shape))
        del a, b
print('FEATURES nontest column diffs', fdiffs)
print('RESULT', 'IDENTICAL' if not (diffs or tdiffs or fdiffs) else 'DIFFERENCES FOUND')
print('FILES OPENED', len(opened)); [print(' ', p) for p in opened if not os.path.basename(p).startswith('records_g')]
print('  + records_g<gid>.npz for gid 0..119 in both run folders (non-test: all keys; test: record_id only)')
