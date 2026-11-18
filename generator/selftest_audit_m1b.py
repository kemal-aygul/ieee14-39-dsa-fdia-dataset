# audit_m1b.py oz-sinamasi: kuru kosu ciktisinin KOPYASINDA bilincli bozmalar yapar; denetci her birini yakalamalidir (negatif durumlar).
#   python selftest_audit_m1b.py [--src runs/m1b_dry_ct10_c] [--keep]
# Kaynak klasore yazilmaz (kopya gecici klasorde). Cikis kodu 0 = bozma durumlarinin hepsi yakalandi ve temel (bozulmamis) kopyada yeni hata yok.
# Bozma sonrasi manifest.outputs SHA'lari yeniden muhurlenir; boylece yakalamanin SHA uyumsuzlugundan degil, ilgili ozgul denetimden geldigi gorulur.
import os, sys, json, shutil, hashlib, subprocess, tempfile, copy
import numpy as np, joblib

ROOT = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.normpath(os.path.join(ROOT, '..'))
AUDITOR = os.path.join(ROOT, 'audit_m1b.py')

def jl(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def jw(p, o):
    with open(p, 'w', encoding='utf-8') as f: json.dump(o, f, indent=1, ensure_ascii=False, sort_keys=True)
def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def reseal(run, files):
    m = jl(os.path.join(run, 'manifest.json'))
    for f in files:
        if f in m['outputs']: m['outputs'][f] = sha(os.path.join(run, f))
    jw(os.path.join(run, 'manifest.json'), m)

def run_auditor(run, out):
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    subprocess.run([sys.executable, '-B', AUDITOR, '--dry', '--run', run, '--out', out], env=env, capture_output=True, text=True)
    r = jl(os.path.join(out, 'audit.json'))
    return set(r['failed']), r

# ---- bozmalar (her biri: kopya klasorunde calisir, beklenen basarisiz denetim adlarini dondurur)
def m_threshold(run):
    p = os.path.join(run, 'thresholds_op.json'); d = jl(p); d['operating_points']['D*']['0.05']['thr'] += 1e-3; jw(p, d); reseal(run, ['thresholds_op.json'])
    return ['operating_thresholds_recomputed_from_val_clean_higher']

def m_selection(run):
    p = os.path.join(run, 'cv_selection.json'); d = jl(p)
    cur = d['dstar']['arm']; d['dstar']['arm'] = 'M-MLP' if cur != 'M-MLP' else 'M-LR'; d['dstar']['index'] = 0
    arm = 'M-LR'; d['detector'][arm]['best_index'] = 1 - d['detector'][arm]['best_index']
    jw(p, d); reseal(run, ['cv_selection.json'])
    return ['selection_dstar_arm_and_config', 'selection_best_config_per_arm']

def m_s_det_value(run):
    p = os.path.join(run, 'cv_selection.json'); d = jl(p); d['detector']['M-GB-full']['configs'][0]['s_det'] += 0.01; jw(p, d); reseal(run, ['cv_selection.json'])
    return ['s_det_recomputed_equals_cv_selection']

def m_access_test_file(run):
    p = os.path.join(run, 'access_log.jsonl')      # g1 = test grubu: yalniz GUNLUK satiri eklenir; denetci bu dosyayi acmaz (SHA icin bile)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'path': 'runs/static_a_0411896d/records_g1.npz', 'role': 'stat', 'split': 'test', 'sha256': '0' * 64, 'members': ['z', 'c_A']}) + '\n')
    return ['access_no_test_cal_group_files']

def m_access_mixed_file(run):
    p = os.path.join(run, 'access_log.jsonl')
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'path': 'runs/ieee14_join_v1/join_table.npz', 'role': 'stat', 'split': 'train', 'sha256': '0' * 64, 'members': ['x']}) + '\n')
    return ['access_no_mixed_files']

def m_access_record_sha(run):
    p = os.path.join(run, 'access_log.jsonl'); rows = [json.loads(l) for l in open(p, encoding='utf-8')]
    for r in rows:
        if os.path.basename(r['path']).startswith('records_g'): r['sha256'] = 'f' * 64; break
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n')
    return ['access_record_and_labels_loc_sha_equal_lock']

def m_hp_val_key(run):
    p = os.path.join(run, 'hp_trials.jsonl'); rows = [json.loads(l) for l in open(p, encoding='utf-8')]
    rows[0]['val_auc'] = 0.77
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n')
    reseal(run, ['hp_trials.jsonl'])
    return ['hp_trials_cv_selection_no_val_derived_keys']

def m_hp_val_value(run):
    v = float(np.load(os.path.join(run, 'val_scores.npz'))['det__D*'][3])
    p = os.path.join(run, 'cv_selection.json'); d = jl(p); d['detector']['M-LR']['oof_note'] = v; jw(p, d); reseal(run, ['cv_selection.json'])
    return ['hp_trials_cv_selection_no_val_derived_values']

def m_val_scores(run):
    p = os.path.join(run, 'val_scores.npz'); z = dict(np.load(p, allow_pickle=False)); z['det__D*'] = z['det__D*'] + 1e-3; np.savez(p, **z); reseal(run, ['val_scores.npz'])
    return ['val_scores_reproduced_from_frozen_models_and_independent_features']

def m_h7a_verdict(run):
    p = os.path.join(run, 'report_val.json'); d = jl(p); cur = d['h7a']['primary_C3_sp1']['verdict']; d['h7a']['primary_C3_sp1']['verdict'] = 'gecmedi' if cur != 'gecmedi' else 'gecti'; jw(p, d); reseal(run, ['report_val.json'])
    return ['h7a_primary_C3_sp1_recomputed']

def m_h7b_interval(run):
    p = os.path.join(run, 'report_val.json'); d = jl(p); pr = d['h7b']['D*']['pairs']['none-drift']['bonferroni99_17']; d['h7b']['D*']['pairs']['none-drift']['bonferroni99_17'] = [pr[0] - 0.2, pr[1] + 0.2]; jw(p, d); reseal(run, ['report_val.json'])
    return ['h7b_pairs_bonferroni_0.417_99.583_recomputed']

def m_h7c_verdict(run):
    p = os.path.join(run, 'report_val.json'); d = jl(p); d['h7c']['verdict'] = 'gecmedi' if d['h7c']['verdict'] != 'gecmedi' else 'gecti'; jw(p, d); reseal(run, ['report_val.json'])
    return ['h7c_verdict_and_intervals_recomputed']

def m_folds(run):
    p = os.path.join(run, 'folds.json'); d = jl(p); d['fold_of_row_sha256'] = '0' * 64; jw(p, d); reseal(run, ['folds.json'])
    return ['folds_json_hashes']

def m_oof_fold(run):
    p = os.path.join(run, 'oof_scores.npz'); z = dict(np.load(p, allow_pickle=False)); f = z['fold_of_row'].copy(); f[:5] = (f[:5] + 1) % 3; z['fold_of_row'] = f; np.savez(p, **z); reseal(run, ['oof_scores.npz'])
    return ['folds_reproduce_oof_fold_of_row']

def m_hp_count(run):
    p = os.path.join(run, 'hp_trials.jsonl'); rows = [json.loads(l) for l in open(p, encoding='utf-8')]
    rows = [r for r in rows if not (r['stage'] == 'cv_search' and r['arm'] == 'M-LR' and r['config_index'] == 1 and r['fold'] == 2)]
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n')
    reseal(run, ['hp_trials.jsonl'])
    return ['hp_trials_30cfg_x3folds_per_learned_arm_and_refit_seeds']

def m_card_sha(run):
    p = os.path.join(run, 'manifest.json'); d = jl(p); d['card']['sha256'] = 'a' * 64; jw(p, d)
    return ['card_sha_frozen']

def m_loc_selection(run):
    p = os.path.join(run, 'cv_selection.json'); d = jl(p); d['localizer']['lstar'] = 'L-RES-GB' if d['localizer']['lstar'] != 'L-RES-GB' else 'L-MULTI'; jw(p, d); reseal(run, ['cv_selection.json'])
    return ['selection_lstar']

def m_model_rewritten(run):
    """B2: model_loc.joblib dogrulama sonrasi yeniden yazilir (c_L_rule eklenir; .sha256 ve manifest.outputs guncellenir) ama run_log/thresholds_op SHA degerleri eskide kalir."""
    p = os.path.join(run, 'model_loc.joblib'); o = joblib.load(p); o['c_L_rule'] = {'L-LNR': {'rule': 'R0', 'c_L': 0.0}}; joblib.dump(o, p)
    open(p + '.sha256', 'w').write(sha(p) + '\n'); reseal(run, ['model_loc.joblib', 'model_loc.joblib.sha256'])
    return ['model_files_equal_run_log_models_written_and_thresholds_op_sha', 'model_loc_joblib_has_no_c_L_rule_and_ops_in_thresholds_op_B2']

def m_thr_model_sha(run):
    p = os.path.join(run, 'thresholds_op.json'); d = jl(p); d['model_clf_sha256'] = '1' * 64; jw(p, d); reseal(run, ['thresholds_op.json'])
    return ['model_files_equal_run_log_models_written_and_thresholds_op_sha']

def m_run_log_stop(run):
    with open(os.path.join(run, 'run_log.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps({'event': 'stop', 'reason': 'selftest', 'exc_type': 'StopRun', 'handled_stop': True}) + '\n')
    return ['run_log_complete_no_stop']

def m_stop_json(run):
    jw(os.path.join(run, 'stop.json'), {'reason': 'selftest', 'exc_type': 'StopRun'})
    return ['no_stop_json']

def m_n1(run):
    p = os.path.join(run, 'access_log.jsonl'); rows = [json.loads(l) for l in open(p, encoding='utf-8')]
    for r in reversed(rows):
        if 'model_clf_sha256' in r: r.pop('model_clf_sha256'); break
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n')
    return ['access_val_entries_carry_model_shas_N1']

def m_sloc_foldmean(run):
    p = os.path.join(run, 'cv_selection.json'); d = jl(p)
    for arm in ('L-RES-GB', 'L-MULTI'):
        for c in d['localizer'][arm]['configs']:
            v = [x for x in c['ap_by_fold'] if x is not None]; c['s_loc'] = float(np.mean(v)) + 1e-4      # kat ortalamasi (eski A2 okumasi) pooled AP yerine
    jw(p, d); reseal(run, ['cv_selection.json'])
    return ['s_loc_pooled_AP_recomputed_equals_cv_selection']

def m_memory(run):
    p = os.path.join(run, 'manifest.json'); d = jl(p); d['peak_memory_bytes'] = 7 * 2 ** 30; jw(p, d)
    return ['stop_list_memory_le_6GiB']

def m_loc_val_scores(run):
    p = os.path.join(run, 'val_scores.npz'); z = dict(np.load(p, allow_pickle=False)); z['loc__L-RES-GB'] = z['loc__L-RES-GB'] + np.float32(1e-4); np.savez(p, **z); reseal(run, ['val_scores.npz'])
    return ['val_loc_scores_reproduced']

def m_cvgroup_field(run):
    p = os.path.join(run, 'folds.json'); d = jl(p); cur = str(d['cv_group_field'])
    d['cv_group_field'] = 'op_id (tampered)' if cur.startswith('group_id') else 'group_id (tampered)'; jw(p, d); reseal(run, ['folds.json'])
    return ['cv_group_is_group_id'] if cur.startswith('group_id') else ['dry_cv_group_adaptation_declared']

def m_lres_ntrain(run):
    p = os.path.join(run, 'cv_selection.json'); d = jl(p); d['seed_identity']['l_res_gb_n_train_rows'] = 100; jw(p, d); reseal(run, ['cv_selection.json'])
    return ['L_RES_GB_seed_identity_A21_exception_only_when_n_gt_200000']

def m_theory(run):
    p = os.path.join(run, 'baselines.json'); d = jl(p); d['B_J_theory']['theory_chi2_per_record_dof']['0.05']['thr_max'] += 0.5; jw(p, d); reseal(run, ['baselines.json'])
    return ['B_J_theory_per_record_dof_recomputed']

def m_card_cols(run):
    p = os.path.join(run, 'model_card.md'); t = open(p, encoding='utf-8').read().replace('`r_N[3]`', '`r_N[x]`', 1); open(p, 'w', encoding='utf-8').write(t); reseal(run, ['model_card.md'])
    return ['model_card_input_list_shas_and_verdicts']

CASES = [('tampered_threshold', m_threshold), ('tampered_selection_dstar', m_selection), ('tampered_s_det_value', m_s_det_value), ('tampered_loc_selection', m_loc_selection),
         ('test_file_in_access_log', m_access_test_file), ('mixed_file_in_access_log', m_access_mixed_file), ('record_sha_tampered_in_access_log', m_access_record_sha),
         ('val_derived_key_in_hp_trials', m_hp_val_key), ('val_derived_value_in_cv_selection', m_hp_val_value), ('tampered_val_scores', m_val_scores),
         ('tampered_h7a_verdict', m_h7a_verdict), ('tampered_h7b_interval', m_h7b_interval), ('tampered_h7c_verdict', m_h7c_verdict),
         ('tampered_folds_hash', m_folds), ('B2_model_file_rewritten_after_models_written', m_model_rewritten), ('B2_thresholds_op_model_sha_tampered', m_thr_model_sha), ('B3_run_log_has_stop_event', m_run_log_stop), ('B3_stop_json_present', m_stop_json), ('N1_val_access_entry_without_model_sha', m_n1), ('B1_s_loc_foldmean_instead_of_pooled', m_sloc_foldmean), ('N3_memory_over_6GiB', m_memory), ('tampered_loc_val_scores', m_loc_val_scores), ('tampered_cv_group_field', m_cvgroup_field), ('A21_lres_n_train_rows_tampered', m_lres_ntrain), ('tampered_theory_chi2_per_record_dof', m_theory), ('model_card_input_list_tampered', m_card_cols), ('tampered_oof_fold_assignment', m_oof_fold), ('missing_hp_trial_row', m_hp_count), ('tampered_card_sha', m_card_sha)]


def unit_tests():
    """Denetcinin kendi bootstrap/esik/secim aritmetigi: cok gruplu sentetik veride 'cogaltilmis kume uzerinde dogrudan hesap' ile karsilastirma (kart §11 CT6 benzeri)."""
    sys.path.insert(0, ROOT); import audit_m1b as AM
    rng = np.random.default_rng(11); res = {}
    n = 400; G = 6; gidx = rng.integers(0, G, n); score = np.round(rng.normal(size=n), 1); clean = rng.random(n) < 0.5; mask = rng.random(n) < 0.3
    W = rng.integers(0, 4, size=(8, G)).astype(np.int32)
    ok_thr = ok_rate = True
    for p in (0.05, 0.10, 0.01):
        tb = AM.thr_boot(score, clean, gidx, W, p); rb = AM.rate_boot(score, mask, gidx, W, tb)
        for b in range(len(W)):
            rep = np.repeat(np.arange(n), W[b][gidx]); rc = rep[clean[rep]]
            thr = np.quantile(score[rc], 1.0 - p, method='higher'); ok_thr &= bool(thr == tb[b])
            rm = rep[mask[rep]]; ok_rate &= bool(np.isclose(np.mean(score[rm] >= thr), rb[b], atol=0, rtol=1e-12))
    res['threshold_formula_equals_replicated_quantile'] = ok_thr; res['rate_equals_replicated_mean'] = ok_rate
    # sabit tohumlu agirlik uretimi: her bantta cekim sayisi = banttaki grup sayisi
    ug, Wm = AM.make_W(np.repeat(np.arange(9), 3), np.repeat([0, 0, 0, 1, 1, 1, 2, 2, 2], 3), 50)
    gb = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2]); res['make_W_band_totals'] = bool(all((Wm[:, gb == b].sum(axis=1) == 3).all() for b in range(3)))
    # (kural, c_L) secimi: cogaltilmis kayitlar uzerinde kaba kuvvet F1 ile ayni
    nr = 40; Gl = 4; g2 = rng.integers(0, Gl, nr); S = np.round(rng.normal(size=(nr, 92)), 2).astype(np.float32); E = rng.random((nr, 92)) < 0.8; Y = (rng.random((nr, 92)) < 0.25) & E
    grid = np.quantile(S[:, :82][E[:, :82]].astype(np.float64), np.linspace(0, 1, 25)); Wl = rng.integers(0, 3, size=(5, Gl)).astype(np.int32); Wl[:, 0] += 1
    TP, FP, P = AM.loc_tables(S, E[:, :82], Y, np.ones(nr, bool), g2, Gl, grid); sel = AM.select_ops(TP, FP, P, Wl); ok_sel = True; ok_dec = True
    for b in range(len(Wl)):
        rep = np.repeat(np.arange(nr), Wl[b][g2]); best = (-1.0, None)
        for ru, K in enumerate((None, 3, 5, 8)):
            for ti, c in enumerate(grid):
                tp = fp = fn = 0
                for r in rep:
                    el = [j for j in range(82) if E[r, j]]
                    top = el if K is None else sorted(el, key=lambda j: (-float(S[r, j]), j))[:K]
                    chosen = {j for j in top if float(S[r, j]) >= c}
                    tp += sum(1 for j in chosen if Y[r, j]); fp += sum(1 for j in chosen if not Y[r, j]); fn += sum(1 for j in el if Y[r, j] and j not in chosen)
                f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn > 0 else 0.0
                if f1 > best[0]: best = (f1, ru * len(grid) + ti)
        ok_sel &= (best[1] == int(sel[b]))
    res['select_rule_cL_equals_bruteforce_replicated'] = bool(ok_sel)
    # N2: kilit SHA uyusmazsa preflight veri yuklemeden durur (None doner)
    saved = dict(AM.LOCK_SHA_FROZEN); AM.LOCK_SHA_FROZEN['sa'] = '0' * 64
    try: A0 = AM.Audit(True); res['preflight_aborts_on_lock_sha_mismatch'] = bool(AM.preflight(A0) is None and any((not c['pass']) for c in A0.checks))
    finally: AM.LOCK_SHA_FROZEN.clear(); AM.LOCK_SHA_FROZEN.update(saved)
    res['preflight_ok_on_frozen_state'] = bool(AM.preflight(AM.Audit(True)) is not None)
    return res

def main():
    ut = unit_tests(); print('birim sinamalari (denetci aritmetigi):', ut)
    if not all(ut.values()): print('BIRIM SINAMASI BASARISIZ'); sys.exit(1)
    if '--src' in sys.argv: srcs = [os.path.abspath(sys.argv[i + 1]) for i, x in enumerate(sys.argv) if x == '--src']
    else: srcs = [os.path.join(PROJ, 'runs', 'm1b_dry_ct10_d'), os.path.join(PROJ, 'runs', 'm1b_dry_ct10b')]
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    keep = '--keep' in sys.argv; tmp = tempfile.mkdtemp(prefix='selftest_audit_m1b_'); allok = True
    try:
        for src in srcs:
            tag = os.path.basename(src); base = os.path.join(tmp, tag + '_base'); shutil.copytree(src, base)
            f0, r0 = run_auditor(base, os.path.join(tmp, 'out_base_' + tag))
            base_ok = (len(f0) == 0)
            print(f'[{tag}] baseline (bozulmamis kopya): {r0["n_checks"]} denetim, {len(f0)} basarisiz {sorted(f0)} -> {"TEMIZ" if base_ok else "TEMIZ DEGIL"}', flush=True); allok &= base_ok
            res = []
            for name, fn in CASES:
                if only and name not in only: continue
                run = os.path.join(tmp, tag + '_' + name); shutil.copytree(src, run); exp = fn(run)
                f, _ = run_auditor(run, os.path.join(tmp, 'out_' + tag + '_' + name))
                new = f - f0; ok = all(e in f for e in exp); res.append(ok)
                print(f'  [{"YAKALANDI" if ok else "KACTI"}] {name}: beklenen={exp} yeni basarisiz={sorted(new)[:6]}', flush=True)
                shutil.rmtree(run, ignore_errors=True)
            print(f'[{tag}] OZET: {sum(res)}/{len(res)} bozma yakalandi', flush=True); allok &= all(res)
        sys.exit(0 if allok else 1)
    finally:
        if not keep: shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    main()
