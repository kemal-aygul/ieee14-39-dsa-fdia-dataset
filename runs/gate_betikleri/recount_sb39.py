# Read-only recount for B4 gate (S-b39 88d748d4). Statistics ONLY on non-test (train/val/cal) record files;
# test: counts only from records_index.jsonl and the record_id column of features_primary.npz. Writes nothing.
import json, os, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
REPO = r'C:\ieee39\ieee14-39-dsa-fdia-dataset'
RUN = os.path.join(REPO, 'runs', 'ieee39_static_b_88d748d4')
split = {}
for fn in ('split_assignment_ieee39.json', 'split_assignment_ieee39_ext.json'):
    for G in json.load(open(os.path.join(REPO, 'on_kayit', fn), encoding='utf-8')): split[int(G['group_id'])] = G['split']
assert len(split) == 120
idx = [json.loads(l) for l in open(os.path.join(RUN, 'records_index.jsonl'), encoding='utf-8')]
assert all(split[r['group_id']] == r['split'] for r in idx), 'index split != authority'
rep = json.load(open(os.path.join(RUN, 'report.json'), encoding='utf-8')); T5 = rep['tests']['T5']['report']
aud = json.load(open(os.path.join(RUN, 'audit.json'), encoding='utf-8'))
FAMS = ['C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3']
COLS = ('attack_family', 'feasible', 'feasible_reason', 'se_code', 'dos_rate', 'rtu_lost', 'c_A', 'stealth_pass', 'stealth_pass_cal', 'split', 'n_tries', 'dos')
tried = {}; feas = {}; reason = {}; se = {}; st = {}; stc = {}; unobs = {}; c3_first = []; traj = []; tries_sum = {}
d1 = [0, 0]; d2 = [0, 0]
for gid in range(120):
    if split[gid] == 'test': continue
    with np.load(os.path.join(RUN, f'records_g{gid}.npz'), allow_pickle=False) as d:
        c = {k: d[k] for k in COLS}
    assert all(str(s) == split[gid] for s in c['split'])
    for i in range(len(c['attack_family'])):
        f = str(c['attack_family'][i]); fe = int(c['feasible'][i]); rs = str(c['feasible_reason'][i]); sc_ = str(c['se_code'][i])
        se.setdefault(f, {}); se[f][sc_] = se[f].get(sc_, 0) + 1
        if rs != 'parent_se_not_ok':
            tried[f] = tried.get(f, 0) + 1; tries_sum[f] = tries_sum.get(f, 0) + int(c['n_tries'][i])
            if f == 'C3' and len(c3_first) < 500: c3_first.append(fe)
        if fe == 1: feas[f] = feas.get(f, 0) + 1
        else: reason[rs] = reason.get(rs, 0) + 1
        if fe == 1 and int(c['c_A'][i]) == 1:
            a = st.setdefault(f, [0, 0]); a[0] += 1; a[1] += int(c['stealth_pass'][i] == 1)
            b = stc.setdefault(f, [0, 0]); b[0] += 1; b[1] += int(c['stealth_pass_cal'][i] == 1)
        if fe == 1 and int(c['dos'][i]) == 1:
            k = f"D1:{float(c['dos_rate'][i]):.2f}" if f == 'D1' else (f"D2:k{len(json.loads(str(c['rtu_lost'][i])))}" if f == 'D2' else 'D3')
            u = unobs.setdefault(k, [0, 0]); u[0] += 1; u[1] += int(sc_ == 'unobservable')
        if f == 'D1' and abs(float(c['dos_rate'][i]) - 0.30) < 1e-12: d1[0] += 1; d1[1] += int(sc_ == 'unobservable')
        if f == 'D2' and len(json.loads(str(c['rtu_lost'][i]))) == 4: d2[0] += 1; d2[1] += int(sc_ == 'unobservable')
    traj.append((gid, len(c3_first), tuple(d1), tuple(d2)))
print('tried', tried); print('feasible', feas); print('reason nontest', reason)
print('MATCH tried', tried == T5['tried'], 'feasible', feas == T5['feasible'], 'reason', reason == T5['feasible_reason'], 'se_by_family', se == T5['se_code_by_family'])
print('MATCH stealth', {f: v for f, v in st.items()} == {f: [x['n'], x['pass_n']] for f, x in T5['stealth_pass'].items()},
      'stealth_cal', {f: v for f, v in stc.items()} == {f: [x['n'], x['pass_n']] for f, x in T5['stealth_pass_cal'].items()})
print('MATCH unobs', {k: v for k, v in unobs.items()} == {k: [x['n'], x['unobservable']] for k, x in T5['unobservable_rate'].items()})
print('MATCH per_try', all(abs(feas.get(f,0)/tries_sum[f] - T5['per_try_accept_rate'][f]) < 1e-12 for f in FAMS))
print('C3 first500 mean', np.mean(c3_first), 'report', T5['c3_accept_first500'], 'n', len(c3_first))
print('C2-R family accept', feas['C2-R'] / tried['C2-R'], 'C2-R infeasible share (non-test)', 1 - feas['C2-R'] / tried['C2-R'], 'C3 family accept', feas['C3'] / tried['C3'])
print('D1 p=0.30 final', d1, d1[1] / d1[0], '| D2 k=4 final', d2, d2[1] / d2[0])
mx1 = max((x[2][1] / x[2][0], x[0]) for x in traj if x[2][0] >= 100); mx2 = max((x[3][1] / x[3][0], x[0]) for x in traj if x[3][0] >= 100)
first100_1 = next(x for x in traj if x[2][0] >= 100); first100_2 = next(x for x in traj if x[3][0] >= 100)
print('trajectory max D1 p=0.30 rate (n>=100)', mx1, 'first n>=100 at group', first100_1[0], first100_1[2])
print('trajectory max D2 k=4 rate (n>=100)', mx2, 'first n>=100 at group', first100_2[0], first100_2[3])
c3_done = next(x for x in traj if x[1] >= 500); print('C3 first-500 reached at group', c3_done[0])
# test: counts only
cnt = {}
for r in idx:
    s = cnt.setdefault(r['split'], [0, 0, 0, 0]); s[0] += 1; s[1] += r['n']; s[2] += r['n_feasible']; s[3] += r['n_ok']
print('records_index per split [groups, n, n_feasible, n_ok]', cnt)
print('audit feasible_reason all splits', aud['checks']['feasible_reason'], '=> test counts (all - nontest):', {k: aud['checks']['feasible_reason'][k] - reason.get(k, 0) for k in aud['checks']['feasible_reason']})
with np.load(os.path.join(RUN, 'features_primary.npz'), allow_pickle=False) as d: rid = d['record_id']
fs = {}
for x in rid:
    op = str(x).split(':')[1]; g = int(op.split('_')[0][1:]); fs[split[g]] = fs.get(split[g], 0) + 1
print('features_primary rows', len(rid), 'by split', fs, 'unique', len(set(rid.tolist())) == len(rid))
