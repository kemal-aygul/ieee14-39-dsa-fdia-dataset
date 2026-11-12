import json, os, re, collections
R = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
G = R + '/runs/ieee14_graph_v1'
def J(p): return json.load(open(p, encoding='utf-8'))
C = J(R + '/runs/static_a_0411896d/constants.json'); GS = {int(k): v for k, v in C['group_splits'].items()}
train = sorted(g for g, s in GS.items() if s == 'train')
def roles(path):
    cnt = collections.Counter(); other = collections.Counter()
    for l in open(path, encoding='utf-8'):
        if not l.strip(): continue
        e = json.loads(l); p = e['path']; m = re.search(r'(static_[ab])_0411896d/records_g(\d+)\.npz$', p)
        if m:
            g = int(m.group(2)); sp = GS[g]; cnt[(m.group(1), sp, e['role'], e.get('split'))] += 1
        else:
            base = os.path.basename(p); other[(base if not base.startswith('graph_records') else 'graph_records_*', e['role'], e.get('split'))] += 1
    return cnt, other
for name in ('access_log.jsonl', 'audit_access_log.jsonl'):
    c, o = roles(G + '/' + name); print('==', name)
    for k in sorted(c): print('  ', k, c[k])
    for k in sorted(o, key=str): print('   other', k, o[k])
c, o = roles(R + '/runs/ieee14_graph_v1_g6/access_log.jsonl'); print('== g6 access_log.jsonl')
for k in sorted(c): print('  ', k, c[k])
for k in sorted(o, key=str): print('   other', k, o[k])
N = J(G + '/norm_train.json')
print('== norm_train keys', list(N.keys()), 'scope', N.get('scope'), 'std_ddof', N.get('std_ddof'), 'n_records', N.get('n_records'))
print('   groups == S-a train groups:', sorted(N['groups']) == train, len(N['groups']), len(train))
print('   zi', N['zi_channels'])
Rp = J(G + '/report.json')
print('== report keys', list(Rp.keys()))
for s, v in Rp['stages'].items():
    for sp, d in v['splits'].items():
        print('  ', s, sp, 'keys', sorted(d.keys()), 'n_source', d['n_source'], 'n_exported', d['n_exported'])
    print('   ', s, 'alias_examples_train' in v, {k: len(x) for k, x in v.get('alias_examples_train', {}).items()})
ks = collections.Counter()
for gk, gv in Rp['groups'].items(): ks[(gv['split'], tuple(sorted(gv)))] += 1
print('  groups entry keys by split', dict(ks))
print('  totals', Rp['source_row_counts_total'], Rp['exported_row_counts_total'], 'runtime_s', Rp['runtime_s'])
# test/cal leaves in report: anything other than ints?
def leaves(o, path=()):
    if isinstance(o, dict):
        for k, v in o.items(): yield from leaves(v, path + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, path + (i,))
    else: yield path, o
bad = []
for p, v in leaves(Rp['stages']):
    if any(t in ('test', 'cal') for t in p) and not isinstance(v, int): bad.append((p, type(v).__name__))
print('  non-int leaves under stages.*.splits.test/cal:', bad[:5], len(bad))
A = J(G + '/audit.json')
badA = []
for p, v in leaves(A):
    if any(isinstance(t, str) and ('test' == t or 'cal' == t) for t in p) and not isinstance(v, (int, bool)) and v is not None: badA.append((p, repr(v)[:60]))
print('  audit.json non-int leaves under test/cal keys:', badA[:10], len(badA))
