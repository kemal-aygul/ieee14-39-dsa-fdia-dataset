import json, sys, collections, numpy as np, os
run = sys.argv[1]; ngroups = int(sys.argv[2])
C = json.load(open(os.path.join(run, 'constants.json'), encoding='utf-8'))
print('constants keys sample:', [k for k in C.keys()][:60])
train = sorted(int(g) for g, s in C['group_splits'].items() if s == 'train')
print('n train groups', len(train), 'band map present', 'group_band' in C)
use = train[:ngroups]
st = collections.defaultdict(collections.Counter)
eq = collections.Counter(); sub = collections.Counter(); n = collections.Counter(); lens = collections.defaultdict(list)
for gid in use:
    d = np.load(os.path.join(run, f'records_g{gid}.npz'), allow_pickle=False)
    sp = d['split']; assert all(s == 'train' for s in sp)
    fam = d['attack_family']; tb = d['target_buses']; cb = d['changed_buses']; feas = d['feasible']; cA = d['c_A']; se = d['se_code']; topo = d['topology_id']
    for i in range(len(fam)):
        f = str(fam[i]); 
        if feas[i] != 1: st[f]['infeasible'] += 1; continue
        t = set(json.loads(str(tb[i]))); c = set(json.loads(str(cb[i])))
        n[f] += 1
        if t == c: eq[f] += 1
        if t <= c: sub[f] += 1
        lens[f].append((len(t), len(c)))
        if len(t) == 0: st[f]['tb_empty'] += 1
        if len(c) == 0: st[f]['cb_empty'] += 1
    if gid == use[0]: print('fields:', d.files); print('topology ids sample:', sorted(set(str(x) for x in topo))[:5])
for f in sorted(n):
    L = np.array(lens[f])
    print(f, 'n', n[f], 'tb==cb', eq[f], 'tb<=cb', sub[f], 'mean|tb|', L[:,0].mean().round(2), 'mean|cb|', L[:,1].mean().round(2), 'max|cb|', L[:,1].max(), dict(st[f]))
for f in st:
    if f not in n: print(f, dict(st[f]))
