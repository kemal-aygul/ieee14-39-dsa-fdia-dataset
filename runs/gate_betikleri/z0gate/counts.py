# COUNTS ONLY: reads record_id, family, feasible from attack_log.jsonl; split/band from constants.json
import json, sys, collections, os, re
run = sys.argv[1]
C = json.load(open(os.path.join(run, 'constants.json'), encoding='utf-8'))
sp = {int(k): v for k, v in C['group_splits'].items()}; bd = {int(k): int(v) for k, v in C['group_band'].items()}
cnt = collections.Counter()
with open(os.path.join(run, 'attack_log.jsonl'), encoding='utf-8') as f:
    for line in f:
        r = json.loads(line)
        rid = r['record_id']; op = rid.split(':')[1]
        gid = int(re.match(r'g(\d+)_', op).group(1))
        topo = 'n1' if re.search(r'_n1\d*$', op) else 'base'
        cnt[(sp[gid], r['family'], int(r['feasible']), topo, bd[gid])] += 1
def agg(keyf):
    a = collections.Counter()
    for k, v in cnt.items(): a[keyf(k)] += v
    return a
fams = sorted({k[1] for k in cnt})
print('feasible records by split x family:')
for s in ('train', 'val', 'cal', 'test'):
    a = agg(lambda k: (k[0], k[1], k[2]))
    print(' ', s, {f: a[(s, f, 1)] for f in fams})
print('feasible stealthy+C1 records, test, by topology:', dict(agg(lambda k: (k[0], k[3], k[2] == 1 and k[1] not in ('D1', 'D2')))) .get(('test', 'n1', True)), 'n1;', dict(agg(lambda k: (k[0], k[3], k[2] == 1 and k[1] not in ('D1', 'D2')))).get(('test', 'base', True)), 'base')
a = agg(lambda k: (k[0], k[4], k[2]))
print('feasible records test by band:', {b: a[('test', b, 1)] for b in (0, 1, 2)}, 'train by band:', {b: a[('train', b, 1)] for b in (0, 1, 2)})
a = agg(lambda k: (k[0], k[1], k[2], k[4]))
print('test C2-R feasible by band:', {b: a[('test', 'C2-R', 1, b)] for b in (0, 1, 2)})
groups = collections.Counter((sp[g], bd[g]) for g in sp)
print('groups split x band:', sorted(groups.items()))
