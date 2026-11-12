import json, os, sys, hashlib
R = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
G = R + '/runs/ieee14_graph_v1'
def J(p): return json.load(open(p, encoding='utf-8'))
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
A = J(G + '/audit.json'); M = J(G + '/manifest.json')
print('== audit.json')
print({k: A.get(k) for k in ('tool','system','graph_dir','pass_','n_checks','failed_checks','synthetic','code_sha256')})
print('checks:', len(A['checks']), all(v['pass_'] for v in A['checks'].values()))
print('features_primary_rows:', json.dumps(A['checks']['features_primary_rows'], ensure_ascii=False))
print('warnings:', A.get('warnings')[:10], 'n', len(A.get('warnings', [])))
for k in ('counts_completeness','round_trip','canonical_form','topology','unmapped_cells','access_log','source_shas','manifest_file_shas','locks','normalisation','schema','graph_static','canonical_report_counts','system_constants','channel_map'):
    c = A['checks'][k]; s = json.dumps(c, ensure_ascii=False)
    print(' ', k, s[:600])
print('per_split_group_pass_fail', A.get('per_split_group_pass_fail'))
print('== manifest.json')
for k in ('schema_version','system','plan','plan_sha256','code_sha256','code_file','source_v8','groups_spec','stages','feature_schemas','feature_schema_sha256','numpy','python','blas_env','access_log_entries','locks','lock_notes'):
    print(' ', k, json.dumps(M.get(k), ensure_ascii=False)[:500])
print('  n group_ids', len(M['group_ids']), M['group_ids'][:3], M['group_ids'][-3:])
for s, v in M['sources'].items():
    print('  source', s, v['dir'], v['constants_sha256'], v['manifest_sha256'][:16], v['generator_version'][:8], v['run_dir'], 'n group_files', len(v['group_files']))
print('  n files', len(M['files']))
# files SHA vs disk
bad = [f for f, h in M['files'].items() if sha(G + '/' + f) != h]
ondisk = set(os.listdir(G)); notin = sorted(ondisk - set(M['files']))
print('  files mismatch', bad, 'on disk not in manifest.files', notin)
# locked source group file SHAs vs lock ek_Sa / ek_Sb
Sa = J(R + '/on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json'); Sb = J(R + '/on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json')
mm = 0; n = 0
for s, L, key in (('a', Sa, 'static_a_files'), ('b', Sb, 'static_b_files')):
    for p, h in M['sources'][s]['group_files'].items():
        n += 1; nm = os.path.basename(p)
        if L[key].get(nm) != h: mm += 1
print('  source group_files vs ek locks: n', n, 'mismatch', mm)
