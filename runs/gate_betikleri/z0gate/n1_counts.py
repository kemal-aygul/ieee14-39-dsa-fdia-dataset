import json, sys, collections
c = collections.Counter(); per = collections.defaultdict(collections.Counter)
for p in sys.argv[1:]:
    d = json.load(open(p, encoding='utf-8'))['points']
    for it in d:
        if it['event_type'] == 'n1':
            per[it['split']][it['event_branch']] += 1
        if it['event_type'] == 'loadstep':
            c[(it['split'], 'lsbus', it['event_bus'])] += 1
tr = set(per['train']); te = set(per['test']); va = set(per['val'])
print('distinct N-1 branches train/val/cal/test:', len(tr), len(va), len(set(per['cal'])), len(te))
print('test branches not in train (count):', len(te - tr), sorted(te - tr))
print('val branches not in train (count):', len(va - tr), sorted(va - tr))
print('min train count per branch present in test:', min(per['train'][b] for b in te if b in tr) if te & tr else None)
print('n1 records per split:', {s: sum(per[s].values()) for s in per})
lsb = collections.defaultdict(set)
for (s, _, b) in c: lsb[s].add(b)
print('loadstep buses test not in train:', sorted(lsb['test'] - lsb['train'], key=str))
