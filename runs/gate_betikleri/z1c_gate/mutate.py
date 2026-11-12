import sys, os, json, shutil, hashlib
import numpy as np
REPO = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset'
sys.path.insert(0, os.path.join(REPO, 'generator'))
import audit_localization as al
system, pristine, work, tr = sys.argv[1:5]
TR = {int(x) for x in tr.split(',')}; G0 = min(TR)
REF = 0 if system == 'ieee14' else 38
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def resign(d):
    mp = os.path.join(d, 'manifest.json'); m = json.load(open(mp, encoding='utf-8'))
    m['files'] = {fn: sha(os.path.join(d, fn)) for fn in sorted(os.listdir(d)) if fn not in ('manifest.json', 'audit.json', 'audit_access_log.jsonl')}
    open(mp, 'w', encoding='utf-8').write(json.dumps(m, indent=1, ensure_ascii=False, sort_keys=True) + '\n')
def load_lbl(d, st, g):
    p = os.path.join(d, 'labels_loc_s%s_g%d.npz' % (st, g)); z = np.load(p); a = {k: z[k].copy() for k in z.files}; z.close(); return p, a
def save_lbl(p, a): np.savez(p, **a)
def edit_report(d, fn):
    p = os.path.join(d, 'report.json'); r = json.load(open(p, encoding='utf-8')); fn(r); open(p, 'w', encoding='utf-8').write(json.dumps(r, indent=1, ensure_ascii=False, sort_keys=True) + '\n')
def edit_log(d, fn):
    p = os.path.join(d, 'access_log.jsonl'); L = [json.loads(l) for l in open(p, encoding='utf-8')]; L = fn(L)
    open(p, 'w', encoding='utf-8', newline='\n').write(''.join(json.dumps(e, ensure_ascii=False, sort_keys=True) + '\n' for e in L))
SBDIR = 'runs/static_b_0411896d' if system == 'ieee14' else 'runs/ieee39_static_b_88d748d4'
_z = np.load(os.path.join(REPO, SBDIR, 'records_g%d.npz' % G0)); FAM = _z['attack_family'][(_z['se_code'] == 'ok') & (_z['feasible'] == 1)].astype(str); _z.close()
def first(f): return int(np.flatnonzero(FAM == f)[0])
M = {}
def m_flip_yt(d):
    p, a = load_lbl(d, 'b', G0); i = first('C2-F'); b = int(np.flatnonzero(a['y_target'][i])[0]); a['y_target'][i, b] ^= True; save_lbl(p, a); resign(d)
M['flip_y_target_bit (re-signed)'] = (m_flip_yt, 'labels_y_target')
def m_flip_yc(d):
    p, a = load_lbl(d, 'b', G0); i = first('C3'); b = 5; a['y_changed'][i, b] ^= True; save_lbl(p, a); resign(d)
M['flip_y_changed_bit (re-signed)'] = (m_flip_yc, 'labels_y_changed')
def m_flip_ych(d):
    p, a = load_lbl(d, 'b', G0); i = first('C1'); a['y_channel'][i, 0] ^= True; save_lbl(p, a); resign(d)
M['flip_y_channel_bit_C1 (re-signed)'] = (m_flip_ych, 'labels_y_channel')
def m_flip_bld(d):
    p, a = load_lbl(d, 'b', G0); i = first('D2'); a['bus_label_defined'][i] = False; save_lbl(p, a); resign(d)
M['flip_bus_label_defined_D2 (re-signed)'] = (m_flip_bld, 'labels_bus_label_defined')
def m_ref_drop_one(d):
    p, a = load_lbl(d, 'b', G0); a['y_changed'][:, REF] = False; save_lbl(p, a); resign(d)
M['REF_dropped_one_file (re-signed)'] = (m_ref_drop_one, 'labels_y_changed')
def m_ref_drop_all(d):
    for g in TR:
        p, a = load_lbl(d, 'b', g); a['y_changed'][:, REF] = False; save_lbl(p, a)
    def fx(r):
        for f, sp in r['by_family_split']['S-b'].items():
            for s, dd in sp.items():
                dd['y_changed_size_total'] -= dd['ref_in_y_changed']; dd['ref_in_y_changed'] = 0
    edit_report(d, fx); resign(d)
M['REF_dropped_all_files_report_made_consistent (re-signed)'] = (m_ref_drop_all, 'labels_y_changed')
def rep_mut(fx):
    def f(d): edit_report(d, fx); resign(d)
    return f
def _a(r): r['by_family_split']['S-b']['C2-V']['train']['empty_y_target'] += 1
M['wrong_count_empty_y_target (re-signed)'] = (rep_mut(_a), 'report_counts')
def _b(r): r['by_family_split']['S-b']['C2-F']['train']['ref_in_y_changed'] += 1
M['wrong_count_ref_in_y_changed (re-signed)'] = (rep_mut(_b), 'report_counts')
def _c(r): r['by_family_split']['S-b']['D1']['train']['n'] += 1
M['wrong_count_n_D1 (re-signed)'] = (rep_mut(_c), 'report_counts')
def _c2(r): r['by_family_split']['S-b']['C2-F']['train']['changed_buses_le_eps'] += 1
M['wrong_count_a_changed_buses_le_eps (re-signed)'] = (rep_mut(_c2), 'report_counts')
def _d(r): r['train_only']['groups']['ref']['hist'][0] += 1
M['wrong_train_hist_ref_bin (re-signed)'] = (rep_mut(_d), 'report_counts')
def _e(r): r['train_only']['groups']['non_target']['prox'][1] += 1
M['wrong_train_prox (re-signed)'] = (rep_mut(_e), 'report_counts')
def _f(r): del r['train_only']
M['histogram_removed (re-signed)'] = (rep_mut(_f), 'report_coverage')
def _g(r): r['rows_total']['S-b'] += 1; r['rows']['S-b']['train']['n_rows'] += 1
M['PROBE wrong_rows_total_section (re-signed)'] = (rep_mut(_g), 'report_counts')
def _h(r): r['findings']['empty_y_target_attack_records'] += 7
M['PROBE wrong_findings_total (re-signed)'] = (rep_mut(_h), 'report_counts')
def _i(r): r['by_family_split']['S-b']['C2-F']['test'] = dict(n=5, hist=[0] * 19)
M['test_histogram_in_family_table (re-signed)'] = (rep_mut(_i), 'report_hygiene')
def _j(r): r['test_only'] = dict(groups=dict(target=dict(hist=[1] * 19, prox=[0, 1])))
M['test_histogram_top_level (re-signed)'] = (rep_mut(_j), 'report_hygiene')
def _k(r): r['by_family_split']['S-b']['C3']['cal'] = dict(n=3, m_b_mean=0.25)
M['cal_mean_in_report (re-signed)'] = (rep_mut(_k), 'report_hygiene')
def m_tamper_label(d):
    p, a = load_lbl(d, 'b', G0); i = first('C2-F'); a['y_target'][i, :] = False; save_lbl(p, a)
M['tamper_label_after_manifest'] = (m_tamper_label, 'manifest')
def m_tamper_report(d):
    with open(os.path.join(d, 'report.json'), 'a', encoding='utf-8') as fh: fh.write(chr(32))
M['tamper_report_after_manifest (whitespace)'] = (m_tamper_report, 'manifest')
def _droplast(L): return L[:-1]
def m_tamper_log(d): edit_log(d, _droplast)
M['tamper_access_log_after_manifest'] = (m_tamper_log, 'manifest')
def m_tamper_schema(d):
    p = os.path.join(d, 'schema.json'); s = json.load(open(p, encoding='utf-8')); s['note'] = 'x'; open(p, 'w', encoding='utf-8').write(json.dumps(s))
M['tamper_schema_after_manifest'] = (m_tamper_schema, 'manifest')
def m_schema_eps(d):
    p = os.path.join(d, 'schema.json'); s = json.load(open(p, encoding='utf-8')); s['epsilon'] = 1e-5; open(p, 'w', encoding='utf-8').write(json.dumps(s)); resign(d)
M['schema_eps_changed (re-signed)'] = (m_schema_eps, 'schema_json')
def m_graph_role(d):
    def fx(L):
        for e in L:
            if 'graph_records_' in e['path']:
                e['role'] = 'export'
                break
        return L
    edit_log(d, fx); resign(d)
M['wrong_role_graph_entry (re-signed)'] = (m_graph_role, 'producer_access_log')
def m_test_role(d):
    lkn = 'analiz_kumesi_kilidi_ieee14_ek_Sb.json' if system == 'ieee14' else 'analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json'
    lk = json.load(open(os.path.join(REPO, 'on_kayit', lkn), encoding='utf-8'))
    C = json.load(open(os.path.join(REPO, lk['run_dir'], 'constants.json'), encoding='utf-8'))
    tg = min(int(g) for g, s in C['group_splits'].items() if s == 'test')
    fn = 'records_g%d.npz' % tg
    def fx(L):
        L.append(dict(path=lk['run_dir'] + '/' + fn, sha256=lk['static_b_files'][fn], role='stat', split='test', keys=['c']))
        return L
    edit_log(d, fx); resign(d)
M['wrong_role_test_source_entry_injected (locked SHA, re-signed)'] = (m_test_role, 'producer_access_log')
def m_train_role(d):
    def fx(L):
        for e in L:
            if e['path'].endswith('/records_g%d.npz' % G0): e['role'] = 'stat'
        return L
    edit_log(d, fx); resign(d)
M['PROBE wrong_role_train_source_entry (re-signed)'] = (m_train_role, 'producer_access_log')
def m_swap(d):
    p, a = load_lbl(d, 'b', G0)
    for k in a: a[k][[0, 1]] = a[k][[1, 0]]
    save_lbl(p, a); resign(d)
M['row_order_swapped (re-signed)'] = (m_swap, 'row_order')
def m_rid_dtype(d):
    p, a = load_lbl(d, 'b', G0); a['record_id'] = a['record_id'].astype('<U80'); save_lbl(p, a); resign(d)
M['record_id_dtype_widened (re-signed)'] = (m_rid_dtype, 'layout_dtypes_shapes')
def m_drop_file(d):
    os.remove(os.path.join(d, 'labels_loc_sb_g%d.npz' % G0)); resign(d)
M['label_file_removed (re-signed)'] = (m_drop_file, 'label_files')
def m_manifest_drop_lock(d):
    mp = os.path.join(d, 'manifest.json'); m = json.load(open(mp, encoding='utf-8'))
    k = [x for x in m['locks'] if '_ek_G' in x][0]
    del m['locks'][k]
    open(mp, 'w', encoding='utf-8').write(json.dumps(m, indent=1, sort_keys=True))
M['manifest_missing_G_lock'] = (m_manifest_drop_lock, 'manifest')
def m_extra_key(d):
    p, a = load_lbl(d, 'b', G0); a['m_b'] = np.zeros((len(a['record_id']), 3)); save_lbl(p, a); resign(d)
M['extra_array_in_label_npz (re-signed)'] = (m_extra_key, 'layout_dtypes_shapes')
res = {}
for k_, (name, (fn, want)) in enumerate(M.items()):
    d = os.path.join(work, 'mut_%02d' % k_); shutil.copytree(pristine, d)
    for x in ('audit.json', 'audit_access_log.jsonl'):
        if os.path.exists(os.path.join(d, x)): os.remove(os.path.join(d, x))
    fn(d)
    R = al.run_audit(d, system, groups=TR, verbose=False)
    ok_exp = want in R['failed_checks']
    res[name] = dict(caught=not R['pass_'], expected_check=want, expected_check_failed=ok_exp, failed=R['failed_checks'])
    print(('CAUGHT ' if not R['pass_'] else 'MISSED ') + ('[exp ok] ' if ok_exp else '[exp NO] ') + name + ' -> ' + ','.join(R['failed_checks']))
    shutil.rmtree(d, ignore_errors=True)
json.dump(res, open(os.path.join(work, 'mutations_%s.json' % system), 'w'), indent=1)
