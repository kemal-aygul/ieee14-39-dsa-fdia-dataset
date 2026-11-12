import json, os, re, sys, hashlib, collections
R = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
G = R + '/runs/ieee39_graph_v1_88d748d4'; SA = 'ieee39_static_a_88d748d4'; SB = 'ieee39_static_b_88d748d4'
LSA = 'analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json'; LSB = 'analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json'
def J(p): return json.load(open(p, encoding='utf-8'))
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
A = J(G + '/audit.json'); M = J(G + '/manifest.json')
print('== audit.json', {k: A.get(k) for k in ('tool','system','graph_dir','pass_','n_checks','failed_checks','synthetic','code_sha256')})
print('checks', len(A['checks']), all(v['pass_'] for v in A['checks'].values()), 'warnings', A.get('warnings'))
print('fpr', json.dumps(A['checks']['features_primary_rows']['per_stage']))
for k in ('round_trip','canonical_form','topology','unmapped_cells','access_log','source_shas','manifest_file_shas','locks','normalisation','schema','graph_static','system_constants','channel_map'):
    print(' ', k, json.dumps({a: b for a, b in A['checks'][k].items() if a not in ('note',)}, ensure_ascii=False)[:420])
c = A['checks']['canonical_report_counts']; print('  canonical_report_counts', c['pass_'], c.get('n_cells_compared'), c.get('n_cells_mismatch'), json.dumps(c.get('audit_counts_nonrestricted')))
print('  per_split', A.get('per_split_group_pass_fail'))
print('== manifest')
for k in ('plan_sha256','code_sha256','source_v8','groups_spec','stages','feature_schema_sha256','numpy','python','blas_env','access_log_entries','locks','lock_notes'):
    print(' ', k, json.dumps(M.get(k), ensure_ascii=False)[:600])
print('  n group_ids', len(M['group_ids']))
for s, v in M['sources'].items(): print('  source', s, v['dir'], v['constants_sha256'][:16], v['manifest_sha256'][:16], v['generator_version'][:8], len(v['group_files']))
bad = [f for f, h in M['files'].items() if sha(G + '/' + f) != h]; notin = sorted(set(os.listdir(G)) - set(M['files']))
print('  n files', len(M['files']), 'mismatch', bad, 'not in files', notin)
La = J(R + '/on_kayit/' + LSA); Lb = J(R + '/on_kayit/' + LSB); mm = n = 0
for s, L, key in (('a', La, 'static_a_files'), ('b', Lb, 'static_b_files')):
    for p, h in M['sources'][s]['group_files'].items():
        n += 1; mm += L[key].get(os.path.basename(p)) != h
    print('  source manifest sha vs lock', s, M['sources'][s]['manifest_sha256'] == L[key]['manifest.json'], 'constants', M['sources'][s]['constants_sha256'] == L[key].get('constants.json'))
print('  group files vs locks n', n, 'mismatch', mm)
C = J(R + f'/runs/{SA}/constants.json'); GS = {int(k): v for k, v in C['group_splits'].items()}
def roles(path):
    cnt = collections.Counter(); other = collections.Counter()
    for l in open(path, encoding='utf-8'):
        if not l.strip(): continue
        e = json.loads(l); p = e['path']; m = re.search(r'ieee39_(static_[ab])_88d748d4/records_g(\d+)\.npz$', p)
        if m: cnt[(m.group(1), GS[int(m.group(2))], e['role'], e.get('split'))] += 1
        else:
            b = os.path.basename(p); other[(b if not b.startswith('graph_records') else 'graph_records_*', e['role'], e.get('split'))] += 1
    return cnt, other
for name in (G + '/access_log.jsonl', G + '/audit_access_log.jsonl', R + '/runs/ieee39_graph_v1_88d748d4_g6/access_log.jsonl'):
    c_, o_ = roles(name); print('==', name.split('/runs/')[1])
    for k in sorted(c_): print('  ', k, c_[k])
    for k in sorted(o_, key=str): print('   other', k, o_[k])
N = J(G + '/norm_train.json'); TR = sorted(g for g, s in GS.items() if s == 'train')
print('== norm_train scope', N['scope'], 'ddof', N['std_ddof'], 'n_records', N['n_records'], 'groups==train', sorted(N['groups']) == TR, len(TR), 'zi', N['zi_channels']['excluded_from_scaling'], len(N['zi_channels']['channels']), N['zi_channels']['buses'])
Rp = J(G + '/report.json')
for s, v in Rp['stages'].items():
    for sp, d in v['splits'].items(): print('  report', s, sp, sorted(d.keys()), 'n_source', d['n_source'], 'n_exported', d['n_exported'], ('canon ' + json.dumps(d['canon'])) if sp == 'train' else '')
    print('  alias_examples_train', s, {k: len(x) for k, x in v.get('alias_examples_train', {}).items()})
ks = collections.Counter((gv['split'], tuple(sorted(gv))) for gv in Rp['groups'].values()); print('  group keys', dict(ks))
print('  totals', Rp['source_row_counts_total'], Rp['exported_row_counts_total'], 'runtime_s', Rp['runtime_s'])
def leaves(o, p=()):
    if isinstance(o, dict):
        for k, v in o.items(): yield from leaves(v, p + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, p + (i,))
    else: yield p, o
print('  report non-int under test/cal', [x for x in leaves(Rp['stages']) if any(t in ('test','cal') for t in x[0]) and not isinstance(x[1], int)][:5])
print('  audit non-int under test/cal', [x for x in leaves(A) if any(t in ('test','cal') for t in x[0] if isinstance(t, str)) and not isinstance(x[1], (int, bool)) and x[1] is not None][:5])
# audit kinds per split for train only
for k in ('kinds', 'kinds_alt'):
    pass
