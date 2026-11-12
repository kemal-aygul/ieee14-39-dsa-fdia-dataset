import json, sys, collections, numpy as np, os
run = sys.argv[1]; ngroups = int(sys.argv[2])
C = json.load(open(os.path.join(run, 'constants.json'), encoding='utf-8'))
NB = C['NB']; REF = C['REF']
def ac(i): return int(i) if int(i) < REF else int(i) - 1
def vc(i): return NB - 1 + int(i)
train = sorted(int(g) for g, s in C['group_splits'].items() if s == 'train')[:ngroups]
tot = collections.Counter(); tiny = collections.Counter(); ext_mag = []
for gid in train:
    d = np.load(os.path.join(run, f'records_g{gid}.npz'), allow_pickle=False)
    assert all(s == 'train' for s in d['split'])
    fam = d['attack_family']; tb = d['target_buses']; cb = d['changed_buses']; feas = d['feasible']; c = d['c']
    for i in range(len(fam)):
        f = str(fam[i])
        if feas[i] != 1 or f not in ('C2-F', 'C2-V', 'C2o', 'C3', 'D3', 'C2-R'): continue
        t = set(json.loads(str(tb[i]))); ch = json.loads(str(cb[i]))
        mx = np.abs(c[i]).max()
        tot[f] += 1
        flag = False
        for b in ch:
            m = max(abs(c[i][ac(b)]) if b != REF else 0.0, abs(c[i][vc(b)]))
            if b not in t: ext_mag.append(m / mx)
            if m < 1e-9 * mx: flag = True
        if flag: tiny[f] += 1
for f in sorted(tot): print(f, 'records', tot[f], 'with a changed bus |c_b| < 1e-9*max|c|:', tiny[f])
e = np.array(ext_mag)
print('extra-bus relative magnitude quantiles', np.quantile(e, [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1]).tolist())
print('extra buses with rel < 1e-6:', int((e < 1e-6).sum()), 'of', e.size)
