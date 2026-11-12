import json, sys, collections, numpy as np, os
run = sys.argv[1]; ngroups = int(sys.argv[2])
C = json.load(open(os.path.join(run, 'constants.json'), encoding='utf-8'))
NB = C['NB']; REF = C['REF']
train = sorted(int(g) for g, s in C['group_splits'].items() if s == 'train')[:ngroups]
extra = collections.Counter(); ratios = []; nrec = 0
def cols(i):  # angle col & v col layout guess: state = [angles except REF] + [V all]
    return None
for gid in train:
    d = np.load(os.path.join(run, f'records_g{gid}.npz'), allow_pickle=False)
    assert all(s == 'train' for s in d['split'])
    fam = d['attack_family']; tb = d['target_buses']; cb = d['changed_buses']; feas = d['feasible']; c = d['c']
    for i in range(len(fam)):
        if feas[i] != 1 or str(fam[i]) not in ('C2-F', 'C2-V', 'C2o', 'C3', 'D3'): continue
        t = set(json.loads(str(tb[i]))); ch = set(json.loads(str(cb[i])))
        for b in ch - t: extra[b] += 1
        nrec += 1
        ci = np.abs(c[i]); mx = ci.max()
        nz = ci[ci > 0]
        ratios.append(nz.min() / mx)
print('state len', c.shape[1], 'NB', NB, 'REF', REF)
print('records', nrec, 'extra (changed but not target) bus counts', sorted(extra.items()))
r = np.array(ratios)
print('min nonzero |c| / max |c| quantiles', np.quantile(r, [0, 0.01, 0.1, 0.5]).tolist())
