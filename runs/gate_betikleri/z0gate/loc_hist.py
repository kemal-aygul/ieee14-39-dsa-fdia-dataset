import json, sys, collections, numpy as np, os
run = sys.argv[1]; ngroups = int(sys.argv[2])
C = json.load(open(os.path.join(run, 'constants.json'), encoding='utf-8'))
NB = C['NB']; REF = C['REF']
def ac(i): return int(i) if int(i) < REF else int(i) - 1
def vc(i): return NB - 1 + int(i)
train = sorted(int(g) for g, s in C['group_splits'].items() if s == 'train')[:ngroups]
h = collections.Counter(); ht = collections.Counter(); tgt_small = 0; ntg = 0
for gid in train:
    d = np.load(os.path.join(run, f'records_g{gid}.npz'), allow_pickle=False)
    assert all(s == 'train' for s in d['split'])
    fam = d['attack_family']; tb = d['target_buses']; cb = d['changed_buses']; feas = d['feasible']; c = d['c']
    for i in range(len(fam)):
        if feas[i] != 1 or str(fam[i]) in ('C1', 'D1', 'D2'): continue
        t = set(json.loads(str(tb[i]))); mx = np.abs(c[i]).max()
        for b in json.loads(str(cb[i])):
            m = max(abs(c[i][ac(b)]) if b != REF else 0.0, abs(c[i][vc(b)])) / mx
            k = int(np.floor(np.log10(m))) if m > 0 else -99
            (ht if b in t else h)[max(k, -20)] += 1
        for b in t:
            ntg += 1
            m = max(abs(c[i][ac(b)]) if b != REF else 0.0, abs(c[i][vc(b)])) / mx
            if m < 1e-6: tgt_small += 1
print('non-target changed buses, log10(rel) decade counts:', sorted(h.items()))
print('target buses in changed set, decade counts:', sorted(ht.items()))
print('target buses with rel < 1e-6 (incl. not in changed):', tgt_small, 'of', ntg)
