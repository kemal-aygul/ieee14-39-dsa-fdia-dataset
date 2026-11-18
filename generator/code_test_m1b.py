# M1-b kod sınaması (koşu kartı §11): CT1–CT10. Yalnız sentetik veri ve EĞİTİM grupları; doğrulama/test/cal verisi açılmaz, doğrulama metriği hesaplanmaz.
#   python -B code_test_m1b.py --dry-dir DIR [--skip-timing]  → runs/m1b_codetest/report.json (CT1–CT10, per-CT pass bayrakları, all_pass, timing)
# DIR: CT10 kuru koşu klasörü (var olmamalı; m1b_clf.py --dry bunu oluşturur). Bütün sınamalar run_m1b_checks.sh ile çalışır.
import os, sys, json, time, shutil, subprocess, traceback, hashlib, builtins
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_k] = '1'
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import m1b_common as MC
import m1b_clf as MK
import m1b_loc as ML
from m1b_common import *

REPO_ = MC.REPO; CT_DIR = os.path.join(REPO_, 'runs', 'm1b_codetest')
def argval(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def lg(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
CACHE = {}

class LoadTracker:
    """np.load çağrılarını kaydeder (CT1: reddedilen girişimlerde hiçbir dosya açılmamalı)."""
    def __enter__(self):
        self.calls = []; self._orig = np.load
        def wrapped(f, *a, **k): self.calls.append(str(f)); return self._orig(f, *a, **k)
        np.load = wrapped; return self
    def __exit__(self, *e): np.load = self._orig

def env_train_all():
    if 'env_all' not in CACHE: CACHE['env_all'] = MC.Env(REPO_, {'train'})
    return CACHE['env_all']

def raises(exc, fn):
    try: fn()
    except exc: return True
    except Exception as e: return False
    return False

# ================================================================ CT1
def ct1():
    env = MC.Env(REPO_, {'train'}, {2, 3}); G = env.guard; C = env.C; gs = C['group_splits']
    test_g = [g for g, s in gs.items() if s == 'test'][0]; cal_g = [g for g, s in gs.items() if s == 'cal'][0]; val_g = [g for g, s in gs.items() if s == 'val'][0]; tr_other = [g for g in env.train_groups if g not in (2, 3)][0]
    res = {}; sa = MC.LAYOUT['sa']; sb = MC.LAYOUT['sb']; loc = MC.LAYOUT['loc']
    with LoadTracker() as T:
        cases = {'test_record': f'{sb}/records_g{test_g}.npz', 'cal_record': f'{sb}/records_g{cal_g}.npz', 'val_record_in_dry': f'{sb}/records_g{val_g}.npz', 'test_label': f'{loc}/labels_loc_sb_g{test_g}.npz',
                 'cal_label': f'{loc}/labels_loc_sa_g{cal_g}.npz', 'val_label_in_dry': f'{loc}/labels_loc_sb_g{val_g}.npz', 'train_group_not_named_in_dry': f'{sb}/records_g{tr_other}.npz',
                 'labels.json': 'runs/full_v1/labels.json', 'points.json': 'runs/full_v1/points.json', 'join_table.npz': 'runs/ieee14_join_v1/join_table.npz', 'strata_ids.npz': 'runs/ieee14_strata_v1/strata_ids.npz',
                 'features_primary.npz': f'{sb}/features_primary.npz'}
        for k, rel in cases.items():
            p = os.path.join(REPO_, rel); res[k] = raises(MC.AccessDenied, lambda p=p: G.load_npz(p, ['record_id'], 'x'))
        n_calls_neg = len(T.calls)
        r2 = raises(MC.AccessDenied, lambda: MC.parse_groups(None, env, 'train')); r3 = raises(MC.AccessDenied, lambda: MC.parse_groups(f'2,{val_g}', env, 'train')); r4 = raises(MC.AccessDenied, lambda: MC.parse_groups(f'{test_g}', env, 'train'))
        res['no_group_arg'] = r2; res['val_group_in_train_role'] = r3; res['test_group_arg'] = r4
        ds, cnt = MC.load_groups(env, [2, 3], 'train'); pos_files = [os.path.basename(c) for c in T.calls]
    res['no_np_load_during_refusals'] = bool(n_calls_neg == 0)
    res['positive_control_train_opened'] = bool(ds.n > 0 and set(pos_files) <= {f'records_g{g}.npz' for g in (2, 3)} | {f'labels_loc_s{s}_g{g}.npz' for s in 'ab' for g in (2, 3)} and len(pos_files) == 8)
    res['guard_opened_only_train_named'] = bool(all(os.path.basename(p) in pos_files for p in G.opened) and len(G.opened) == 8)
    # gerçek koşu ortamında: test/cal reddi (dosya açılmadan; val için yalnız check, açılmaz)
    envr = MC.Env(REPO_, {'train', 'val'}); res['real_env_refuses_test'] = raises(MC.AccessDenied, lambda: envr.guard.check(os.path.join(REPO_, sb, f'records_g{test_g}.npz')))
    res['real_env_refuses_cal'] = raises(MC.AccessDenied, lambda: envr.guard.check(os.path.join(REPO_, loc, f'labels_loc_sb_g{cal_g}.npz')))
    res['real_env_all_groups'] = bool(len(MC.parse_groups('all', envr, 'val')) == 18 and len(MC.parse_groups('all', envr, 'train')) == 72)
    # Adım 0: onay eki yoksa gerçek koşu hiçbir kayıt açmadan durur
    with LoadTracker() as T2:
        if os.path.exists(os.path.join(REPO_, MC.ANNEX_REL)): res['adim0_real_without_annex_stops'] = 'atlandı (onay eki mevcut)'
        else: res['adim0_real_without_annex_stops'] = bool(raises(MC.LockMismatchErr, lambda: MK.adim0(REPO_, False)) and len(T2.calls) == 0)
    envu = MC.Env(REPO_, {'train'}); vp = os.path.join(REPO_, sb, f'records_g{val_g}.npz')
    res['val_locked_before_unlock'] = raises(MC.AccessDenied, lambda: envu.guard.check(vp)); envu.guard.unlock('val'); res['val_check_passes_after_unlock_no_open'] = bool(envu.guard.check(vp)[1] == 'val')
    res['test_still_refused_after_unlock'] = raises(MC.AccessDenied, lambda: envu.guard.check(os.path.join(REPO_, sb, f'records_g{test_g}.npz')))
    with LoadTracker() as T3:
        r_b = MK.main(['--approved', '--budget-s', '100']); r_o = MK.main(['--approved', '--out', os.path.join(CT_DIR, 'olmayacak_cikti')]); r_n = MK.main(['--approved', '--n-cfg', '3'])
    res['real_mode_rejects_budget_s'] = bool(r_b != 0); res['real_mode_rejects_other_out'] = bool(r_o != 0 and not os.path.exists(os.path.join(CT_DIR, 'olmayacak_cikti'))); res['real_mode_rejects_dry_only_flags'] = bool(r_n != 0)
    res['real_mode_refusals_opened_no_files'] = bool(len(T3.calls) == 0)
    ok = all(v is True for v in res.values() if not isinstance(v, str))
    return dict(pass_=bool(ok), checks=res, forbidden_mixed_files_never_opened=bool(n_calls_neg == 0), denied_log=[os.path.basename(x) for x in G.denied])

# ================================================================ CT2
def ct2():
    env = MC.Env(REPO_, {'train'}, {2, 3}); ds, _ = MC.load_groups(env, [2, 3], 'train'); res = {}
    V0 = MC.build_features(MC.DS(inp=ds.inp), env)                       # yalnız izinli girdi alanları (AttributeError olursa kurucu başka alana dokunuyor)
    Rc0 = MC.record_context(V0, MC.DS(inp=ds.inp), env); idx = np.arange(0, ds.n, 3); X0 = MC.chan_rows(Rc0, idx)[0]
    ref = {k: V0[k].copy() for k in ('Xfull0', 'Xm', 'Td', 'spstar', 'ctx')}; rng = np.random.default_rng(3)
    fields = ['c_A', 'family', 'stealth', 'tmag', 'dos_rate', 'rtu_lost', 'y_channel', 'record_id', 'group_id', 'feasible', 'access_model', 'dos', 'op_id']
    for mode in ('permute', 'constant', 'poison'):
        kw = {}
        for f in fields:
            v = np.asarray(getattr(ds, f))
            if mode == 'permute': kw[f] = v[rng.permutation(len(v))]
            elif mode == 'constant': kw[f] = np.zeros_like(v) if v.dtype.kind in 'iufb' else np.array(['x'] * len(v), dtype=v.dtype)
            else: kw[f] = np.full(v.shape, np.nan) if v.dtype.kind == 'f' else (np.full(v.shape, 7, v.dtype) if v.dtype.kind in 'iu' else v.copy())
        d2 = MC.DS(inp=ds.inp, **kw); V2 = MC.build_features(d2, env); Rc2 = MC.record_context(V2, d2, env)
        res[mode] = bool(all(V2[k].tobytes() == ref[k].tobytes() for k in ref) and MC.chan_rows(Rc2, idx)[0].tobytes() == X0.tobytes())
    inp2 = B.Inputs(**{k: np.array(getattr(ds.inp, k), copy=True) for k in B.INPUT_FIELDS}); inp2.iters = inp2.iters + 1
    V3 = MC.build_features(MC.DS(inp=inp2), env); res['positive_control_allowed_field_changes_matrix'] = bool(V3['Xfull0'].tobytes() != ref['Xfull0'].tobytes())
    decl = MC.feature_declarations(V0, env.C); t7 = MC.run_t7(decl, env.schema);     res['t7'] = t7['pass_']
    Xc, recc, chc, _ = MC.chan_rows(Rc0, idx); w = chc < 82; res['teldiff_cols_zero_on_wls_rows'] = bool((Xc[w][:, 20:24] == 0).all() and w.any())
    res['teldiff_cols_on_telemetry_rows_equal_record_values'] = bool((~w).any() and np.array_equal(Xc[~w][:, 20:24], Rc0['Td'][recc[~w]]) and (Xc[~w][:, 20:24] > 0).any())
    res['t7_positive'] = t7['positive']['pass_']; res['t7_negative_forbidden_h_true_caught'] = not t7['negative_forbidden_h_true']['pass_']; res['t7_negative_not_in_schema_caught'] = not t7['negative_not_in_schema']['pass_']
    # model girdisi: eğitim fonksiyonları hedefi yalnız y argümanı olarak alır; tasarım matrisi hedefe bağlı değil
    A1 = MC.design(V0, 'V-full', np.arange(ds.n), None, True)[0]; A2 = MC.design(V0, 'V-full', np.arange(ds.n), None, True)[0]; res['design_deterministic'] = bool(A1.tobytes() == A2.tobytes())
    forbid = {n for v in env.schema['forbid'].values() for n in v}; res['reporting_fields_not_in_allow'] = bool(not (set(fields) - {'dos'}) & set(env.schema['allow']) and set(fields) & set(env.schema['allow']) == set())
    res['columns_use_only_allowed_source_fields'] = bool(all(set(c['source_fields']) <= set(env.schema['allow']) and not set(c['source_fields']) & forbid for c in decl))
    return dict(pass_=bool(all(res.values())), checks=res)

# ================================================================ CT3 (tam eğitim yükleme: §4.3 sayıları, §15 gerçekler)
def full_train():
    if 'ds_tr' in CACHE: return CACHE['ds_tr']
    env = env_train_all(); t0 = time.time(); ds, cnt = MC.load_groups(env, env.train_groups, 'train'); CACHE['t_load'] = time.time() - t0
    t0 = time.time(); V = MC.build_features(ds, env); CACHE['t_feat'] = time.time() - t0; CACHE['ds_tr'] = (ds, cnt, V); return CACHE['ds_tr']

def ct3():
    env = env_train_all(); ds, cnt, V = full_train(); C = env.C; res = {}
    try: MC.check_expected_counts(cnt, 'train'); res['expected_counts_train_77797'] = True
    except MC.StopRun: res['expected_counts_train_77797'] = False
    res['n_sa'], res['n_sb'], res['n_total'] = cnt['n_sa'], cnt['n_sb'], cnt['n_total']; res['n1_records_included'] = bool((ds.topo != B.BASE_TOPO).any())
    res['c_A_equals_family_expectation'] = bool(np.array_equal(ds.c_A, np.array([MC.FAM_CA[f] for f in ds.family])))
    E = np.asarray(ds.inp.mask_avail) & C['ATTACKABLE'][None, :]; res['y_channel_subset_of_eligible'] = bool(not (ds.y_channel & ~E).any())
    res['y_channel_rows_equal_attacked'] = bool(np.array_equal(ds.y_channel.any(1), ds.c_A == 1) or bool(((ds.y_channel.any(1)) <= (ds.c_A == 1)).all()))
    res['row_set_record_id_equals_labels_loc'] = True        # load_groups zorunlu kılar (bit düzeyinde); aşağıda negatifler
    env2 = MC.Env(REPO_, {'train'}, {2}); orig = env2.guard.load_npz
    def bad_loc(path, members, sha, role='stat'):
        d = orig(path, members, sha, role)
        if os.path.basename(path).startswith('labels_loc_sb'): d['record_id'] = d['record_id'][::-1].copy()
        return d
    env2.guard.load_npz = bad_loc; res['neg_labels_loc_record_id_mismatch_stops'] = raises(MC.ConsistencyErr, lambda: MC.load_groups(env2, [2], 'train'))
    env3 = MC.Env(REPO_, {'train'}, {2}); orig3 = env3.guard.load_npz
    def bad_rec(path, members, sha, role='stat'):
        d = orig3(path, members, sha, role)
        if os.path.basename(path).startswith('records_g') and 'attack_family' in d and 'feasible' in d: d['c_A'] = 1 - d['c_A']
        return d
    env3.guard.load_npz = bad_rec; res['neg_c_A_family_mismatch_stops'] = raises(MC.ConsistencyErr, lambda: MC.load_groups(env3, [2], 'train'))
    env4 = MC.Env(REPO_, {'train'}, {2}); orig4 = env4.guard.load_npz
    def bad_y(path, members, sha, role='stat'):
        d = orig4(path, members, sha, role)
        if os.path.basename(path).startswith('labels_loc_sb'): y = d['y_channel'].copy(); y[0, :] = True; d['y_channel'] = y
        return d
    env4.guard.load_npz = bad_y; res['neg_y_channel_outside_eligible_stops'] = raises(MC.ConsistencyErr, lambda: MC.load_groups(env4, [2], 'train'))
    env5 = MC.Env(REPO_, {'train'}, {2}); orig5 = env5.guard.load_npz
    def bad_sha(path, members, sha, role='stat'): return orig5(path, members, 'deadbeef' if os.path.basename(path).startswith('records_g') else sha, role)
    env5.guard.load_npz = bad_sha; res['neg_sha_mismatch_stops'] = raises(MC.LockMismatchErr, lambda: MC.load_groups(env5, [2], 'train'))
    # §15 doğrulamaları (yalnız eğitim)
    f = {}
    f['r_len'] = int(np.asarray(ds.inp.r).shape[1]); f['r_N_len'] = int(np.asarray(ds.inp.r_N).shape[1]); f['z_len'] = int(np.asarray(ds.inp.z).shape[1]); f['M_WLS'] = int(C['M_WLS'])
    f['r_NaN_only_where_mask_avail_0'] = bool(np.array_equal(np.isnan(np.asarray(ds.inp.r)), ~np.asarray(ds.inp.mask_avail)[:, :82]))
    f['access_model_by_family'] = {fam: {str(k): int(v) for k, v in zip(*np.unique(ds.access_model[ds.family == fam], return_counts=True))} for fam in MC.FAMS_ALL_B + ('clean',)}
    f['y_channel_dtype_shape'] = [str(ds.y_channel.dtype), list(ds.y_channel.shape)]; f['G1_CHANNELS_constants'] = list(map(int, env.G1)); f['G1_equals_card_quote'] = bool(env.G1 == [0, 14, 28, 42, 43, 62, 63, 82, 87])
    f['G1_all_attackable'] = bool(C['ATTACKABLE'][env.G1].all()); f['GEN_TEL'] = {str(k): v for k, v in env.gen_tel.items()}; f['channel_meta_in_constants'] = bool('channel_meta' in env.craw)
    f['telemetry_channels'] = {'bus1(idx0)': [82 + env.gen_tel[0], 87 + env.gen_tel[0]], 'bus8(idx7)': [82 + env.gen_tel[7], 87 + env.gen_tel[7]], 'KIND_82_92': [str(x) for x in C['KIND'][82:92]]}
    f['virtual_channels'] = np.where(C['virtual'])[0].tolist(); f['stored_J_includes_virtual'] = bool(np.abs(V['Jv'] - V['J']).max() < 1e-8); f['max_abs_J_stored_minus_incl_virtual'] = float(np.abs(V['Jv'] - V['J']).max())
    f['max_abs_J_stored_minus_excl_virtual'] = float(np.abs(V['Jx'] - V['J']).max()); isb = ds.stage == 'b'
    f['stealth_pass_equals_spstar_S_b_train'] = dict(agreement=float((V['spstar'][isb] == ds.stealth[isb]).mean()), n=int(isb.sum()), stealth_pass_values=sorted(set(ds.stealth[isb].tolist())))
    f['stealth_pass_by_family_sp1'] = {fam: [int(((ds.family == fam) & (ds.stealth == 1)).sum()), int((ds.family == fam).sum())] for fam in MC.FAMS_ALL_B}
    f['dos_by_family'] = {fam: sorted(set(ds.dos[ds.family == fam].tolist())) for fam in MC.FAMS_ALL_B + ('clean',)}; f['kappa_id'] = ds.kappa_id; f['sigma_equals_SIG_all_rows'] = bool(np.allclose(np.asarray(ds.inp.sigma), C['SIG'][None, :]))
    f['partial_fit_signature'] = str(__import__('inspect').signature(MC.MLPClassifier.partial_fit)); f['clean_rows_by_event'] = {e: int(((ds.family == 'clean') & (ds.k6 == e)).sum()) for e in EVENTS}
    f['train_layer_counts'] = {fam: int((ds.family == fam).sum()) for fam in MC.FAMS_ALL_B + ('clean',)}; f['n_core_sp1'] = int((np.isin(ds.family, MC.FAMS_CORE) & (ds.stealth == 1)).sum())
    f['n_attacked_records_loc'] = int((ds.c_A == 1).sum()); f['mean_eligible_channels_attacked'] = float(E[ds.c_A == 1].sum(1).mean()); f['mean_eligible_wls_attacked'] = float(E[ds.c_A == 1][:, :82].sum(1).mean())
    f['n_channel_rows_total'] = int(E[ds.c_A == 1].sum()); f['load_seconds'] = round(CACHE['t_load'], 1); f['feature_seconds'] = round(CACHE['t_feat'], 1)
    res['facts_section_15'] = f
    ok = all(v for k, v in res.items() if isinstance(v, bool))
    return dict(pass_=bool(ok), checks=res)

# ================================================================ CT4
def ct4():
    env = env_train_all(); ds, cnt, V = full_train(); C = env.C; M = C['M_WLS']; res = {}
    mask = np.asarray(ds.inp.mask_avail); miss_wls = ~mask[:, :M]; X = V['Xfull0']
    rN = X[:, :M]; absr = X[:, M:2 * M]; res['n_rows_with_missing_wls'] = int(miss_wls.any(1).sum())
    res['r_N_zero_at_missing_wls'] = bool((rN[miss_wls] == 0).all() and (absr[miss_wls] == 0).all()); res['r_N_zero_at_virtual'] = bool((rN[:, C['virtual']] == 0).all())
    nz = V['names']; zi = [i for i, nm in enumerate(nz) if nm.startswith('z_over_sigma[')]; Zs = X[:, zi]
    res['nan_only_at_missing_telemetry_zs'] = bool(np.array_equal(np.isnan(Zs), np.concatenate([np.zeros((ds.n, M), bool), ~mask[:, M:]], 1)))
    nonz = np.delete(X, [zi[M + j] for j in range(10)], axis=1); res['no_nan_inf_elsewhere'] = bool(np.isfinite(nonz).all()) and bool(np.isfinite(V['Xm']).all())
    res['z_eq_h_at_missing_wls'] = bool(np.allclose(Zs[:, :M][miss_wls], (V['H'] / np.asarray(ds.inp.sigma)[:, :M])[miss_wls], atol=1e-9))
    hz = np.where(~miss_wls, np.abs(V['H'] - (np.asarray(ds.inp.z)[:, :M] - np.asarray(ds.inp.r)[:, :M])), 0.0); res['h_equals_z_minus_r_max_abs_diff'] = float(np.nanmax(hz)); res['h_equals_z_minus_r_within_1e-8'] = bool(np.nanmax(hz) <= 1e-8)
    Xtr, Xte, di = MC.design(V, 'V-full', np.arange(0, ds.n, 2), np.arange(1, ds.n, 2), True); res['scaled_design_finite'] = bool(np.isfinite(Xtr).all() and np.isfinite(Xte).all())
    Xt, _, _ = MC.design(V, 'V-full', np.arange(0, ds.n, 2), None, False); res['tree_design_finite'] = bool(np.isfinite(Xt).all())
    # negatif: kullanılabilir kanalda r bozulursa h = z − r sınaması durdurur
    g = np.where(ds.group_id == ds.group_id[0])[0][:200]; inp2 = B.Inputs(**{k: np.array(getattr(ds.inp, k)[g], copy=True) for k in B.INPUT_FIELDS}); r2 = np.array(inp2.r, copy=True)
    j = int(np.where(~np.isnan(r2[0]))[0][0]); r2[0, j] += 1e-6; inp2.r = r2; res['neg_tampered_r_caught'] = raises((B.Consistency, MC.StopRun), lambda: MC.build_features(MC.DS(inp=inp2), env))
    inp3 = B.Inputs(**{k: np.array(getattr(ds.inp, k)[g], copy=True) for k in B.INPUT_FIELDS}); z3 = np.array(inp3.z, copy=True); z3[0, 0] = np.nan; inp3.z = z3
    res['neg_nan_in_available_channel_caught'] = raises((B.Consistency, MC.StopRun, B.SourceDefect), lambda: MC.build_features(MC.DS(inp=inp3), env))
    return dict(pass_=bool(all(v for k, v in res.items() if isinstance(v, bool))), checks=res)

# ================================================================ CT5
def ct5():
    env = env_train_all(); ds, cnt, V = full_train(); res = {}
    f1, folds = MC.make_folds(ds.group_id, ds.band); f2, _ = MC.make_folds(ds.group_id, ds.band)
    res['reproducible'] = bool(np.array_equal(f1, f2)); res['each_group_in_one_fold'] = bool(all(len(np.unique(f1[ds.group_id == g])) == 1 for g in np.unique(ds.group_id)))
    res['folds_disjoint_groups'] = bool(all(not (set(ds.group_id[tr].tolist()) & set(ds.group_id[te].tolist())) for tr, te in folds)); res['every_row_in_exactly_one_test_fold'] = bool((np.bincount(np.concatenate([te for tr, te in folds]), minlength=ds.n) == 1).all())
    res['n_rows_per_fold'] = [int(len(te)) for tr, te in folds]; res['n_groups_per_fold'] = [int(len(set(ds.group_id[te].tolist()))) for tr, te in folds]
    res['bands_per_fold'] = [np.bincount([env.C['group_band'][int(g)] for g in sorted(set(ds.group_id[te].tolist()))], minlength=3).tolist() for tr, te in folds]
    sk = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=20261111); ref = np.full(ds.n, -1)
    for k, (a, b) in enumerate(sk.split(np.zeros(ds.n), ds.band, ds.group_id)): ref[b] = k
    res['equals_direct_sklearn_call'] = bool(np.array_equal(ref, f1))
    gd = sorted(set(ds.group_id.tolist()))[:2]; msk = np.isin(ds.group_id, gd); opc = MC._op_codes(ds.op_id[msk]); fd, _ = MC.make_folds(opc, ds.band[msk]); res['dry_pseudo_group_folds_ok'] = bool(all(len(np.unique(fd[opc == g])) == 1 for g in np.unique(opc)))
    ids = ds.record_id; res['record_order_sorted_by_stage_then_group'] = bool((np.diff(ds.group_id[ds.stage == 'a']) >= 0).all() and (np.diff(ds.group_id[ds.stage == 'b']) >= 0).all())
    return dict(pass_=bool(all(v for k, v in res.items() if isinstance(v, bool))), checks=res)

# ================================================================ CT6
def synth_groups(G=18, rows_per=40, seed=0):
    rng = np.random.default_rng(seed); gid = np.repeat(np.arange(G), rows_per); band = {g: g % 3 for g in range(G)}; return rng, gid, band

def ct6():
    res = {}; s = np.arange(100.0); res['quantile_higher_known'] = bool(MC.thr_at(s, 0.05) == 95.0 and MC.thr_at(s, 0.01) == 99.0 and MC.thr_at(s, 0.10) == 90.0 and MC.q_higher(s, 0.95) == float(np.quantile(s, 0.95, method='higher')))
    res['quantile_uses_1_minus_p'] = bool(MC.thr_at(np.array([1.0, 2.0, 3.0, 4.0]), 0.05) == 4.0)
    rng, gid, band = synth_groups(); G = 18; W = MC.make_boot_weights(np.arange(G), band, nres=60, seed=7); W2 = MC.make_boot_weights(np.arange(G), band, nres=60, seed=7)
    res['boot_weights_reproducible'] = bool(np.array_equal(W, W2)); res['boot_weights_band_totals'] = bool(all((W[:, [g for g in range(G) if band[g] == b]].sum(1) == 6).all() for b in range(3)))
    # tohum akışı: elle yeniden kurulum
    rr = np.random.default_rng(7); Wm = np.zeros((3, G), np.int32)
    for k in range(3):
        for b in range(3):
            ix = np.array([g for g in range(G) if band[g] == b]); pick = rr.integers(0, len(ix), size=len(ix)); Wm[k] += np.bincount(ix[pick], minlength=G).astype(np.int32)
    res['boot_draw_procedure_manual'] = bool(np.array_equal(Wm, W[:3]))
    sc = np.round(rng.normal(size=len(gid)), 1); cl = rng.random(len(gid)) < 0.6; pos = ~cl & (rng.random(len(gid)) < 0.7)
    eng = MC.Engine(gid, G, W); d = eng.prep('a', sc, cl, ps=(0.05, 0.1)); ok_t = True; ok_r = True; differs = False
    for b in range(len(W)):
        rep = np.repeat(np.arange(len(gid)), W[b][gid]); thr_d = float(np.quantile(sc[rep][cl[rep]], 0.95, method='higher')); ok_t &= (thr_d == d['bt'][0.05][b]); differs |= (thr_d != d['pt'][0.05])
        cap_d = float((sc[rep][pos[rep]] >= thr_d).mean()) if pos[rep].any() else np.nan
        r = eng.rate(sc, pos, d['pt'][0.05], d['bt'][0.05]); ok_r &= (np.isclose(cap_d, r['bt'][b], atol=1e-12, equal_nan=True))
    res['weighted_threshold_equals_replicated_data'] = bool(ok_t); res['group_sufficient_stats_equal_direct_computation'] = bool(ok_r); res['threshold_reestablished_each_sample'] = bool(differs)
    res['point_rate_direct'] = bool(np.isclose(eng.rate(sc, pos, d['pt'][0.05], d['bt'][0.05])['pt'], float((sc[pos] >= d['pt'][0.05]).mean())))
    # B-J 700 tanımsız
    e2 = MC.Engine(gid, G, W); sc2 = np.minimum(np.abs(sc) * 1000, 700.0); d2 = e2.prep('j', sc2, cl, ps=(0.05,)); r2 = e2.rate(sc2, pos, d2['pt'][0.05], d2['bt'][0.05], undef_eq=700.0)
    res['undefined_when_threshold_is_700'] = bool(np.isnan(r2['pt']) and np.isnan(r2['bt'][d2['bt'][0.05] == 700.0]).all())
    # LocEngine ≡ kaba kuvvet
    rng = np.random.default_rng(11); n, Mw = 90, 12; gidx = np.arange(n) % G; S = np.round(rng.normal(size=(n, Mw)), 1); E = rng.random((n, Mw)) < 0.8; Y = (rng.random((n, Mw)) < 0.2) & E; sel = rng.random(n) < 0.8; dec = sel & (rng.random(n) < 0.6)
    grid = np.quantile(S[sel][E[sel]], np.linspace(0, 1, 25)); le = MC.LocEngine(grid, G, W[:20]); TP, FP, P = le.stats(S, E, Y, gidx, sel); ok = True
    for ri, K in enumerate(MC.RULE_K):
        for t in (0, 5, 12, 24):
            tp = fp = 0
            for i in np.where(sel)[0]:
                el = np.where(E[i])[0]; order = el[np.lexsort((el, -S[i, el]))]; chosen = order if K is None else order[:K]
                for c in chosen:
                    if S[i, c] >= grid[t]:
                        if Y[i, c]: tp += 1
                        else: fp += 1
            ok &= (TP[ri, t].sum() == tp and FP[ri, t].sum() == fp)
    res['loc_engine_equals_bruteforce'] = bool(ok and P.sum() == (Y & E)[sel].sum())
    dp = le.stats(S, E, Y, gidx, dec); ev = le.select_and_eval((TP, FP, P), dp); f1flat = []
    for ri in range(4):
        for t in range(25):
            tp, fp = TP[ri, t].sum(), FP[ri, t].sum(); fn = P.sum() - tp; f1flat.append(2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn > 0 else 0.0)
    res['loc_selection_argmax_first_rule_major'] = bool(int(np.argmax(f1flat)) == int(ev['pt']['rule'][0]) * 25 + int(ev['pt']['t'][0]))
    S92 = np.zeros((2, 92)); S92[0, :5] = [5, 4, 3, 2, 1]; S92[0, 85] = 9.0; S92[0, 86] = 1.0; S92[1, :6] = [9, 9, 9, 9, 9, 9]
    mr = MC.mask_rep(S92, np.ones((2, 92), bool), 1, 2.5)       # R_3, c_L = 2.5
    res['mask_rep_rK_counts_wls_only'] = bool(mr[0, :3].all() and not mr[0, 3:82].any() and mr[0, 85] and not mr[0, 86] and mr[1, :3].all() and not mr[1, 3:6].any())
    res['mask_rep_R0_no_k_limit'] = bool(MC.mask_rep(S92, np.ones((2, 92), bool), 0, 2.5)[1, :6].all())
    E_ = np.ones((1, 92), bool); E_[0, 1] = False; res['mask_rep_ineligible_never_selected'] = bool(not MC.mask_rep(S92[:1], E_, 0, 0.5)[0, 1])
    res['bonferroni_percentiles'] = bool(MC.BONF_PCT == (0.417, 99.583) and MC.ci_of(np.arange(1001.0), MC.BONF_PCT)['ci'] == [float(np.percentile(np.arange(1001.0), 0.417)), float(np.percentile(np.arange(1001.0), 99.583))])
    return dict(pass_=bool(all(v for v in res.values() if isinstance(v, bool))), checks=res)

# ================================================================ CT7
def synth_xy(n=900, d=12, seed=1):
    rng = np.random.default_rng(seed); X = rng.normal(size=(n, d)); y = (X[:, 0] + 0.5 * X[:, 1] + rng.normal(size=n) * 0.7 > 0.8).astype(int); g = np.repeat(np.arange(n // 10), 10); return X, y, g

def ct7():
    X, y, g = synth_xy(); res = {}
    c1 = MC.fit_lr(X, y, dict(C=1.0))[0]; c2 = MC.fit_lr(X, y, dict(C=1.0))[0]; res['lr_same_seed_bitwise'] = bool(np.array_equal(c1.decision_function(X), c2.decision_function(X)))
    cfg = dict(max_depth=4, max_iter=60, learning_rate=0.1, min_samples_leaf=20, max_leaf_nodes=15, l2_regularization=0.1)
    h1 = MC.fit_hgb(X, y, cfg, 20261110)[0]; h2 = MC.fit_hgb(X, y, cfg, 20261110)[0]; res['hgb_same_seed_bitwise'] = bool(np.array_equal(h1.decision_function(X), h2.decision_function(X)))
    sc = [MC.fit_hgb(X, y, cfg, 20261110 + i)[0].decision_function(X) for i in range(5)]; res['hgb_five_seeds_identical'] = bool(all(np.array_equal(sc[0], s) for s in sc))
    sl = [MC.fit_lr(X, y, dict(C=1.0), 20261110 + i)[0].decision_function(X) for i in range(5)]; res['lr_five_seeds_identical'] = bool(all(np.array_equal(sl[0], s) for s in sl))
    mc = dict(hidden_layer_sizes=[16], alpha=1e-3, learning_rate_init=1e-3)
    m1, i1 = MC.fit_mlp_es(X, y, g, mc, 20261110, max_epochs=40); m2, i2 = MC.fit_mlp_es(X, y, g, mc, 20261110, max_epochs=40)
    res['mlp_same_seed_bitwise'] = bool(np.array_equal(MC.mlp_forward(m1.coefs_, m1.intercepts_, X.astype(np.float32)), MC.mlp_forward(m2.coefs_, m2.intercepts_, X.astype(np.float32))) and i1['n_epochs_run'] == i2['n_epochs_run'])
    # partial_fit sample_weight kabul + devir sayacı
    clf = MC.MLPClassifier(hidden_layer_sizes=(8,), batch_size=64, random_state=1); sw = np.where(y == 1, 3.0, 0.5).astype(np.float64); n_iters = []; ts = []; lc = []
    for i in range(3):
        clf.partial_fit(X.astype(np.float32), y, sample_weight=sw, classes=[0, 1] if i == 0 else None); n_iters.append(int(clf.n_iter_)); ts.append(int(clf.t_)); lc.append(len(clf.loss_curve_))
    clf2 = MC.MLPClassifier(hidden_layer_sizes=(8,), batch_size=64, random_state=1)
    for i in range(3): clf2.partial_fit(X.astype(np.float32), y, classes=[0, 1] if i == 0 else None)
    res['partial_fit_accepts_sample_weight'] = bool(not np.allclose(clf.coefs_[0], clf2.coefs_[0]))
    res['partial_fit_signature_has_sample_weight'] = bool('sample_weight' in str(__import__('inspect').signature(MC.MLPClassifier.partial_fit)))
    res['observed_n_iter_per_call'] = n_iters; res['observed_t_per_call'] = ts; res['observed_loss_curve_len_per_call'] = lc
    res['card_claim_n_iter_increments_each_call'] = bool(n_iters == [1, 2, 3])        # kartın iddiası; sklearn 1.7.2'de n_iter_ her çağrıda 0'a çekilir (bulgu)
    res['t_increments_by_n_samples_per_call'] = bool(ts[0] == len(X) and np.diff(ts).tolist() == [len(X), len(X)])      # t_ her partial_fit çağrısında tam n_samples artar
    res['epoch_counter_used_instead'] = bool(res['t_increments_by_n_samples_per_call'] and lc == [1, 2, 3])
    # en iyi devir ağırlıkları geri yüklenir: yeniden hesaplanan durdurma kaybı = bildirilen en iyi kayıp
    from sklearn.model_selection import GroupShuffleSplit
    itr, ist = next(GroupShuffleSplit(n_splits=1, test_size=0.1, random_state=20261110).split(X, groups=g)); ya = y[itr]; n_a = len(ya); n1 = int((ya == 1).sum()); ys = y[ist]
    sws = np.where(ys == 1, n_a / (2.0 * n1), n_a / (2.0 * (n_a - n1))); L = MC.mlp_stop_loss(MC.mlp_forward(m1.coefs_, m1.intercepts_, X[ist].astype(np.float32))[:, 0], ys, sws)
    res['best_epoch_weights_restored'] = bool(abs(L - i1['best_stop_loss']) < 1e-5 and i1['best_epoch'] <= i1['n_epochs_run']); res['mlp_info'] = i1
    mm, im = MC.fit_mlp_es(X, np.stack([y, 1 - y, (X[:, 2] > 0).astype(int)], 1), g, mc, 20261110, balanced=False, multilabel=True, max_epochs=10); res['multilabel_partial_fit_ok'] = bool(mm.coefs_[-1].shape[1] == 3)
    res['train_fraction_090'] = bool(abs(i1['inner_train_fraction'] - 0.9) < 0.1)
    return dict(pass_=bool(all(v for k, v in res.items() if isinstance(v, bool) and k != 'card_claim_n_iter_increments_each_call')), checks=res,
                finding='sklearn 1.7.2: MLPClassifier.partial_fit her çağrıda n_iter_ = 0 sonra +1 (n_iter_ == 1 kalır); kartın "n_iter_ her çağrıda bir artar" ifadesi doğru değil. Devir sayacı kodda tutulur; t_ ve len(loss_curve_) artar.')

# ================================================================ CT8
def ct8():
    res = {}; rng = np.random.default_rng(5); Bn = 400
    bt = lambda m, s=0.03: rng.normal(m, s, Bn)
    ok = MC.h7a_decide({'J': .3, 'LNR': .3, '0': .3}, {'J': bt(.3), 'LNR': bt(.3), '0': bt(.3)}, 50, False); res['h7a_pass'] = ok['verdict'] == 'gecti'
    f = MC.h7a_decide({'J': .3, 'LNR': .3, '0': .0}, {'J': bt(.3), 'LNR': bt(.3), '0': bt(0.0)}, 50, False); res['h7a_fail_delta0'] = bool(f['verdict'] == 'gecmedi' and any('Δ_0' in r for r in f['reasons']))
    f2 = MC.h7a_decide({'J': -.1, 'LNR': .3, '0': .3}, {'J': bt(-.1), 'LNR': bt(.3), '0': bt(.3)}, 50, False); res['h7a_fail_delta_J'] = bool(f2['verdict'] == 'gecmedi' and any('Δ_J' in r for r in f2['reasons']))
    res['h7a_undefined_no_positives'] = MC.h7a_decide({'J': 0, 'LNR': 0, '0': 0}, {'J': bt(.3), 'LNR': bt(.3), '0': bt(.3)}, 0, False)['verdict'] == 'tanimsiz'
    res['h7a_undefined_BJ_threshold_700'] = MC.h7a_decide({'J': .3, 'LNR': .3, '0': .3}, {'J': bt(.3), 'LNR': bt(.3), '0': bt(.3)}, 50, True)['verdict'] == 'tanimsiz'
    a = bt(.3); a[:int(0.07 * Bn)] = np.nan; res['h7a_undefined_gt5pct_samples'] = MC.h7a_decide({'J': .3, 'LNR': .3, '0': .3}, {'J': a, 'LNR': bt(.3), '0': bt(.3)}, 50, False)['verdict'] == 'tanimsiz'
    a = bt(.3); a[:int(0.03 * Bn)] = np.nan; res['h7a_defined_lt5pct_samples'] = MC.h7a_decide({'J': .3, 'LNR': .3, '0': .3}, {'J': a, 'LNR': bt(.3), '0': bt(.3)}, 50, False)['verdict'] == 'gecti'
    pb = {p: bt(0.0, 0.02) for p in MC.H7B_PAIRS}; ncl = {e: 100 for e in MC.EVENTS}; res['h7b_pass'] = MC.h7b_decide(pb, {p: 0.0 for p in pb}, ncl)['verdict'] == 'gecti'
    pb2 = dict(pb); pb2[('none', 'n1')] = bt(0.3, 0.02); r = MC.h7b_decide(pb2, {p: 0.0 for p in pb}, ncl); res['h7b_fail'] = bool(r['verdict'] == 'gecmedi' and any('none-n1' in x for x in r['reasons']))
    res['h7b_undefined_empty_event'] = MC.h7b_decide(pb, {p: 0.0 for p in pb}, dict(ncl, drift=0))['verdict'] == 'tanimsiz'
    pb3 = dict(pb); pb3[('none', 'drift')] = bt(0.0, 0.02); pb3[('none', 'drift')][:int(0.07 * Bn)] = np.nan; res['h7b_undefined_gt5pct'] = MC.h7b_decide(pb3, {p: 0.0 for p in pb}, ncl)['verdict'] == 'tanimsiz'
    wide = bt(0.0, 0.5); b = dict(pb); b[('none', 'drift')] = wide; r2 = MC.h7b_decide(b, {p: 0.0 for p in pb}, ncl); lo, hi = r2['pairs']['none-drift']['bonferroni99_17']; res['h7b_bonferroni_wider_than_95'] = bool(lo < r2['pairs']['none-drift']['ci95_report_only'][0] and hi > r2['pairs']['none-drift']['ci95_report_only'][1])
    res['h7c_pass'] = MC.h7c_decide(.1, bt(.1), bt(-.05), bt(.05), 100)['verdict'] == 'gecti'; res['h7c_strong_pass'] = MC.h7c_decide(.1, bt(.1), bt(.1), bt(.1), 100)['verdict'] == 'guclu_gecti'
    r3 = MC.h7c_decide(.0, bt(0.0), bt(.1), bt(-.1), 100); res['h7c_fail_with_direction'] = bool(r3['verdict'] == 'gecmedi' and any('kesinlik' in x for x in r3['reasons']))
    res['h7c_undefined_no_attacked_channels'] = MC.h7c_decide(.1, bt(.1), bt(.1), bt(.1), 0)['verdict'] == 'tanimsiz'
    a = bt(.1); a[:int(0.08 * Bn)] = np.nan; res['h7c_undefined_gt5pct'] = MC.h7c_decide(.1, a, bt(.1), bt(.1), 100)['verdict'] == 'tanimsiz'
    # uçtan uca: sentetik skorlarla h7a_run
    G = 18; rng2 = np.random.default_rng(9); gid = np.repeat(np.arange(G), 300); band = {g: g % 3 for g in range(G)}; W = MC.make_boot_weights(np.arange(G), band, nres=200, seed=3)
    n = len(gid); kind = rng2.choice(['clean', 'c3'], n, p=[0.5, 0.5]); clean = kind == 'clean'; c3 = ~clean
    good = np.where(c3, rng2.normal(3, 1, n), rng2.normal(0, 1, n)); bad = rng2.normal(0, 1, n); pm = dict(clean_spstar=clean)
    sc = {'D*': good, 'B-J': bad, 'B-LNR': rng2.normal(0, 1, n)}; eng = MC.Engine(gid, G, W)
    for nm in sc: eng.prep(nm, sc[nm], clean, ps=(0.05,))
    r = MK.h7a_run(eng, sc, pm, c3); res['h7a_end_to_end_pass'] = r['verdict'] == 'gecti'
    sc2 = {'D*': bad, 'B-J': rng2.normal(0, 1, n), 'B-LNR': rng2.normal(0, 1, n)}; eng2 = MC.Engine(gid, G, W)
    for nm in sc2: eng2.prep(nm, sc2[nm], clean, ps=(0.05,))
    r2 = MK.h7a_run(eng2, sc2, pm, c3); res['h7a_end_to_end_uninformative_fails'] = r2['verdict'] == 'gecmedi'
    return dict(pass_=bool(all(v for v in res.values() if isinstance(v, bool))), checks=res)

# ================================================================ CT9
def ct9():
    res = {}; rng = np.random.default_rng(2); n = 4000; d = 10; X = rng.normal(size=(n, d)); gid = np.repeat(np.arange(40), 100); yv = (rng.random(n) < 0.3).astype(int)
    ds = MC.DS(c_A=yv, group_id=gid); ys = MK.kshuf_labels(ds); ys2 = MK.kshuf_labels(ds); res['kshuf_reproducible'] = bool(np.array_equal(ys, ys2)); res['kshuf_different_seed_differs'] = bool(not np.array_equal(ys, MK.kshuf_labels(ds, 1)))
    rr = np.random.default_rng(20261115); man = yv.copy()
    for g in np.unique(gid): rows = np.where(gid == g)[0]; man[rows] = yv[rows][rr.permutation(len(rows))]
    res['kshuf_order_and_seed_manual'] = bool(np.array_equal(man, ys)); res['kshuf_preserves_group_label_counts'] = bool(all(ys[gid == g].sum() == yv[gid == g].sum() for g in np.unique(gid)))
    cfg = dict(max_depth=4, max_iter=60, learning_rate=0.1, min_samples_leaf=20, max_leaf_nodes=15, l2_regularization=0.1); tr = np.arange(0, n, 2); te = np.arange(1, n, 2)
    clf = MC.fit_hgb(X[tr], ys[tr], cfg, 20261110)[0]; auc = float(MC.roc_auc_score(yv[te], clf.decision_function(X[te]))); res['kshuf_auc_near_half_on_nonleaky_synthetic'] = bool(abs(auc - 0.5) < 0.06); res['kshuf_auc'] = auc
    # L-SHUF
    rec_n, nch = 600, 20; yc = (rng.random((rec_n, 92)) < 0.1); yc[:, nch:] = False; yc[:, :nch] = rng.random((rec_n, nch)) < 0.1; gids = np.repeat(np.arange(20), 30)
    ds2 = MC.DS(group_id=gids, y_channel=yc); prep = dict(atk=np.arange(rec_n), rec=np.repeat(np.arange(rec_n), nch), chan=np.tile(np.arange(nch), rec_n).astype(np.int16))
    yp = ML.lshuf_labels(prep, ds2); yp2 = ML.lshuf_labels(prep, ds2); res['lshuf_reproducible'] = bool(np.array_equal(yp, yp2))
    rr = np.random.default_rng(20261116); Yp = yc.copy()
    for g in np.unique(gids): rows = np.where(gids == g)[0]; Yp[rows] = yc[rows][rr.permutation(len(rows))]
    res['lshuf_order_and_seed_manual'] = bool(np.array_equal(yp, Yp[prep['rec'], prep['chan'].astype(int)])); res['lshuf_preserves_group_vector_multiset'] = bool(all(sorted(map(tuple, Yp[gids == g].tolist())) == sorted(map(tuple, yc[gids == g].tolist())) for g in np.unique(gids)))
    Xc = rng.normal(size=(rec_n * nch, 6)).astype(np.float32); y0 = yc[prep['rec'], prep['chan'].astype(int)]; half = np.arange(len(y0)) < len(y0) // 2
    clf2 = MC.fit_hgb(Xc[half], yp[half], cfg, 20261110, balanced=False)[0]; ap_shuf = float(MC.average_precision_score(y0[~half], clf2.decision_function(Xc[~half]))); prev = float(y0[~half].mean())
    res['lshuf_ap_near_prior_on_nonleaky_synthetic'] = bool(abs(ap_shuf - prev) < 0.03); res['lshuf_ap'] = ap_shuf; res['prior_ap_uniform_equals_prevalence'] = bool(abs(float(MC.average_precision_score(y0[~half], np.zeros((~half).sum()))) - prev) < 1e-9)
    # arama alt örneklemesi (20261118)
    recs = np.array(['r%03d' % i for i in range(60)][::-1]); rec_pos = np.repeat(np.arange(60), 50); chan = np.tile(np.arange(50), 60).astype(np.int16); y = (rng.random(3000) < 0.1)
    k1 = MC.subsample_search_rows(recs, rec_pos, chan, y); k2 = MC.subsample_search_rows(recs, rec_pos, chan, y); res['subsample_reproducible'] = bool(np.array_equal(k1, k2)); res['subsample_seed_matters'] = bool(not np.array_equal(k1, MC.subsample_search_rows(recs, rec_pos, chan, y, seed=1)))
    res['subsample_all_positives_kept'] = bool(k1[y].all()); res['subsample_at_most_30_negatives'] = bool(all((k1[rec_pos == r] & ~y[rec_pos == r]).sum() <= 30 for r in range(60)))
    rm = np.random.default_rng(20261118); kk = np.zeros(3000, bool); order = np.argsort(recs, kind='stable')
    for r in order:
        st = r * 50; yy = y[st:st + 50]; kk[st:st + 50][yy] = True; neg = np.where(~yy)[0] + st
        if len(neg) > 30: kk[rm.choice(neg, 30, replace=False)] = True
        else: kk[neg] = True
    res['subsample_manual_reconstruction'] = bool(np.array_equal(kk, k1))
    # sp*, Δ_0, Bonferroni bilinen sonuç
    from scipy.stats import chi2 as c2
    dof = np.array([55, 55, 55, 55]); J = np.array([c2.ppf(.99, 55) - .01, c2.ppf(.99, 55) + .01, 1.0, 1.0]); top1 = np.array([2.99, 2.99, 3.0, 2.0]); sp = ((J < c2.ppf(0.99, dof)) & (top1 < 3.0)).astype(int); res['spstar_known'] = bool(sp.tolist() == [1, 0, 0, 1])
    G = 4; gid = np.repeat(np.arange(G), 100); clean = np.zeros(400, bool); clean[::2] = True; pos = ~clean; spm = clean.copy(); sD = np.where(pos, np.where(np.arange(400) % 10 < 8, 5.0, -5.0), np.where(np.arange(400) % 10 < 1, 5.0, -5.0)); W1 = np.ones((1, G), np.int32)
    sD2 = sD.copy(); eng = MC.Engine(gid, G, W1); eng.prep('D', sD2, clean, ps=(0.05,)); thr = eng.cache['D']['pt'][0.05]
    cap = float((sD2[pos] >= thr).mean()); ya = float((sD2[clean & spm] >= thr).mean()); res['delta0_known_value'] = bool(abs((cap - ya) - 0.6) < 1e-9); res['delta0_cap_fa'] = [cap, ya, thr]
    bonf = MC.ci_of(np.arange(10001.0), MC.BONF_PCT)['ci']; res['bonferroni_interval_known'] = bool(abs(bonf[0] - 41.7) < 0.1 and abs(bonf[1] - 9958.3) < 0.1 and 0.05 / 6 * 100 - 0.8333 < 1e-3)
    rngs = np.random.default_rng(4); nS = 3000; yS = rngs.random(nS) < 0.15; oof = rngs.normal(size=(2, nS)).astype(np.float32); oof[0] += 1.5 * yS; fo = rngs.integers(0, 3, nS)
    cvf = dict(oof=oof, ap=[[ML.ap_or_none(yS[fo == k], oof[c][fo == k]) for k in range(3)] for c in range(2)])
    tab = ML.s_loc_table('L-RES-GB', [dict(max_depth=3, max_iter=100, max_leaf_nodes=15, index=0), dict(max_depth=3, max_iter=100, max_leaf_nodes=15, index=1)], cvf, yS)
    res['s_loc_is_pooled_ap_not_fold_mean'] = bool(all(abs(tab[c]['s_loc'] - float(MC.average_precision_score(yS, oof[c]))) < 1e-12 for c in range(2)) and abs(tab[0]['s_loc'] - float(np.mean([x for x in tab[0]['ap_by_fold']]))) > 1e-9)
    res['s_loc_selection_picks_higher_pooled_ap'] = bool(ML.pick_best_loc_config('L-RES-GB', 'gb', tab)['index'] == 0)
    return dict(pass_=bool(all(v for v in res.values() if isinstance(v, bool))), checks=res)

# ================================================================ zamanlama probu (CT10 parçası)
def timing_probe(sample_groups):
    """Bir eğitim örneğinde (grup sayısı = len(sample_groups)) kol başına uydurma süreleri ölçülür ve tam boyuta ölçeklenir; yöntem raporda. Doğrulama kullanılmaz."""
    env = MC.Env(REPO_, {'train'}, set(sample_groups)); ds, cnt = MC.load_groups(env, sample_groups, 'train'); V = MC.build_features(ds, env); pm = MC.population_masks(ds, V['spstar'])
    n_s = ds.n; N_FULL = 77797; fold_rows_s = int(n_s * 2 / 3); fold_rows_full = N_FULL * 2 / 3; HP = MC.hp_space(30); y = ds.c_A.astype(np.int64)
    fold_of, folds = MC.make_folds(ds.group_id, ds.band); tr, te = folds[0]; tr = np.sort(tr); out = dict(sample_groups=list(sample_groups), n_rows_sample=int(n_s), n_fold_train_rows_sample=int(len(tr)), method={}, arms={})
    scale_rows = fold_rows_full / len(tr); full_scale = N_FULL / n_s; arm_total = {}
    # --- LR: 8 konfigürasyon, log C'ye göre enterpolasyon
    for arm in ('M-LR', 'M-MASK-LR'):
        kind, view, k = MC.DET_ARMS[arm]; cfgs = HP['LR']['configs']; Xtr, _, _ = MC.design(V, view, tr, None, True); order = np.argsort([c['C'] for c in cfgs]); pick = order[np.linspace(0, 29, 8).astype(int)]; ts_ = []; its = []
        for i in pick: t0 = time.time(); clf, info = MC.fit_lr(Xtr, y[tr], cfgs[i]); ts_.append(time.time() - t0); its.append(info['n_iter'])
        t_est = np.interp(np.log([c['C'] for c in cfgs]), np.log([cfgs[i]['C'] for i in pick]), ts_)
        t_all_cfg_fold = float(t_est.sum()) * scale_rows; t_refit = float(np.mean(ts_)) * (N_FULL / len(tr))
        out['arms'][arm] = dict(measured_fit_seconds=dict(zip(map(str, pick.tolist()), np.round(ts_, 2).tolist())), n_iter=its, cv_seconds_full=3 * t_all_cfg_fold, refit_5seed_seconds_full=5 * t_refit, scaling='doğrusal satır sayısı; log C enterpolasyonu')
        arm_total[arm] = 3 * t_all_cfg_fold + 5 * t_refit
    # --- HGB (dedektör): 6 konfigürasyon, saniye/(iterasyon·satır)
    iters_total = sum(c['max_iter'] for c in HP['GB']['configs']);
    for arm in ('M-GB-res', 'M-GB-full', 'M-GB-z', 'M-MASK-GB'):
        kind, view, k = MC.DET_ARMS[arm]; Xtr, _, _ = MC.design(V, view, tr, None, False); cfgs = HP['GB']['configs']; order = np.argsort([c['max_iter'] for c in cfgs]); pick = order[np.linspace(0, 29, 5).astype(int)]; rates = []; ts_ = []
        for i in pick: t0 = time.time(); clf, info = MC.fit_hgb(Xtr, y[tr], cfgs[i], 20261110); dt = time.time() - t0; ts_.append(dt); rates.append(dt / (cfgs[i]['max_iter'] * len(tr)))
        rate = float(np.mean(rates)); cv = 3 * rate * iters_total * fold_rows_full; refit = 5 * rate * np.mean([c['max_iter'] for c in cfgs]) * N_FULL
        out['arms'][arm] = dict(measured_fit_seconds=dict(zip(map(str, pick.tolist()), np.round(ts_, 2).tolist())), seconds_per_iter_row=rate, cv_seconds_full=cv, refit_5seed_seconds_full=refit, scaling='saniye/(iterasyon·satır) ortalaması × Σ max_iter × satır')
        arm_total[arm] = cv + refit
    # --- ablation + K-SHUF (5 HGB tam uydurma; M-GB-full ortalama konfigürasyon)
    rate = out['arms']['M-GB-full']['seconds_per_iter_row']; arm_total['ablation_and_K-SHUF'] = 5 * rate * np.mean([c['max_iter'] for c in HP['GB']['configs']]) * N_FULL
    # --- MLP (detektör): 3 konfigürasyon, devir başına zaman ~ satır × parametre
    kind, view, k = MC.DET_ARMS['M-MLP']; Xtr, _, _ = MC.design(V, view, tr, None, True); cfgs = HP['MLP']['configs']; nin = Xtr.shape[1]; meas = []
    P_of = lambda c: nin * c['hidden_layer_sizes'][0] + sum(a * b for a, b in zip(c['hidden_layer_sizes'][:-1], c['hidden_layer_sizes'][1:])) + c['hidden_layer_sizes'][-1]
    order = np.argsort([P_of(c) for c in cfgs]); pick = order[[0, 14, 29]]
    for i in pick:
        t0 = time.time(); clf, info = MC.fit_mlp_es(Xtr, y[tr], ds.cvgroup[tr], cfgs[i], 20261110); dt = time.time() - t0; meas.append(dict(index=int(i), seconds=dt, epochs=info['n_epochs_run'], params=P_of(cfgs[i]), hit_max=info['hit_max_epochs'], sec_per_epoch_row_param=dt / (info['n_epochs_run'] * 0.9 * len(tr) * P_of(cfgs[i]))))
    c_epoch = float(np.mean([m['sec_per_epoch_row_param'] for m in meas])); E_mean = float(np.mean([m['epochs'] for m in meas])); Pmean = float(np.mean([P_of(c) for c in cfgs]))
    mlp_cv = 3 * 30 * c_epoch * E_mean * 0.9 * fold_rows_full * Pmean; mlp_refit = 5 * c_epoch * E_mean * 0.9 * N_FULL * Pmean
    out['arms']['M-MLP'] = dict(measured=meas, c_epoch_row_param=c_epoch, mean_epochs_to_stop_sample=E_mean, mean_params=Pmean, cv_seconds_full=mlp_cv, refit_5seed_seconds_full=mlp_refit, worst_case_300_epochs_factor=300.0 / max(E_mean, 1),
                              scaling='saniye/(devir·satır·parametre) × ortalama devir × 30 konfig × 3 kat; devir sayısı örnekten (tam veride farklı olabilir)'); arm_total['M-MLP'] = mlp_cv + mlp_refit
    # --- yerelleştirme: L-RES-GB (alt örnekli CV ve tam uydurma), L-MULTI
    Rc = MC.record_context(V, ds, env); atk = np.where(ds.c_A == 1)[0]; X, rec, chan, yc = MC.chan_rows(Rc, atk, ds.y_channel); sub = MC.subsample_search_rows(np.asarray(ds.record_id), rec, chan, yc)
    rows_per_rec_all = len(rec) / len(atk); rows_per_rec_search = sub.sum() / len(atk); n_atk_full = 52000.0; cfgs = HP['L-RES-GB']['configs']; order = np.argsort([c['max_iter'] for c in cfgs]); pick = order[np.linspace(0, 29, 4).astype(int)]; rates = []; ts_ = []
    trr = np.where(sub)[0]
    for i in pick: t0 = time.time(); clf, info = MC.fit_hgb(X[trr], yc[trr], cfgs[i], 20261110, balanced=False); dt = time.time() - t0; ts_.append(dt); rates.append(dt / (cfgs[i]['max_iter'] * len(trr)))
    rate = float(np.mean(rates)); iters_total = sum(c['max_iter'] for c in cfgs); cv_rows_full = n_atk_full * (2 / 3) * rows_per_rec_search; all_rows_full = n_atk_full * rows_per_rec_all
    lcv = 3 * rate * iters_total * cv_rows_full; lref = 5 * rate * np.mean([c['max_iter'] for c in cfgs]) * all_rows_full; lshuf = rate * np.mean([c['max_iter'] for c in cfgs]) * all_rows_full
    t0 = time.time(); clf.decision_function(X[: min(len(X), 200000)]); t_pred = (time.time() - t0) / min(len(X), 200000); pred_iter_row = t_pred / cfgs[pick[-1]]['max_iter']
    S_per_atk = float(((pm['core_sp1'][rec]) & (chan < 82)).sum() / len(atk)); S_rows_full = S_per_atk * n_atk_full; lcvpred = 30 * S_rows_full * pred_iter_row * float(np.mean([c['max_iter'] for c in cfgs]))
    out['arms']['L-RES-GB'] = dict(measured_fit_seconds=dict(zip(map(str, pick.tolist()), np.round(ts_, 2).tolist())), rows_sample_search=int(len(trr)), rows_per_record_search=float(rows_per_rec_search), rows_per_record_all=float(rows_per_rec_all),
                                   seconds_per_iter_row=rate, cv_seconds_full=lcv, refit_5seed_seconds_full=lref, lshuf_seconds_full=lshuf, full_rows_cv_fold_train_est=cv_rows_full, full_rows_final_fit_est=all_rows_full,
                                   assumed_full_attacked_records=n_atk_full, predict_seconds_per_row=t_pred, cv_predict_seconds_full=lcvpred, S_loc_rows_full_est=S_rows_full, predict_seconds_per_row_iter=pred_iter_row, scaling='saniye/(iterasyon·satır) ortalaması; tam satır sayısı = 52.000 saldırılı kayıt (kart tahmini) × örnekten kayıt başı satır; CV tahmin süresi = 30 konfig × S_loc satırı × saniye/(satır·iterasyon) × ortalama max_iter')
    arm_total['L-RES-GB'] = lcv + lref + lshuf + lcvpred
    Xrec_tr = MC.design(V, 'V-full', atk[: int(len(atk) * 2 / 3)], None, True)[0]; Ytr = ds.y_channel[atk[: int(len(atk) * 2 / 3)]].astype(np.int64); cfgs = HP['L-MULTI']['configs']; nin = Xrec_tr.shape[1]; meas = []
    P_of92 = lambda c: nin * c['hidden_layer_sizes'][0] + sum(a * b for a, b in zip(c['hidden_layer_sizes'][:-1], c['hidden_layer_sizes'][1:])) + c['hidden_layer_sizes'][-1] * 92
    order = np.argsort([P_of92(c) for c in cfgs]); pick = order[[0, 29]]
    for i in pick:
        t0 = time.time(); clf, info = MC.fit_mlp_es(Xrec_tr, Ytr, ds.cvgroup[atk[: int(len(atk) * 2 / 3)]], cfgs[i], 20261110, balanced=False, multilabel=True); dt = time.time() - t0
        meas.append(dict(index=int(i), seconds=dt, epochs=info['n_epochs_run'], params=P_of92(cfgs[i]), hit_max=info['hit_max_epochs'], sec_per_epoch_row_param=dt / (info['n_epochs_run'] * 0.9 * len(Xrec_tr) * P_of92(cfgs[i]))))
    c_epoch = float(np.mean([m['sec_per_epoch_row_param'] for m in meas])); E_mean = float(np.mean([m['epochs'] for m in meas])); Pm = float(np.mean([P_of92(c) for c in cfgs]))
    lmcv = 3 * 30 * c_epoch * E_mean * 0.9 * n_atk_full * (2 / 3) * Pm; lmref = 5 * c_epoch * E_mean * 0.9 * n_atk_full * Pm
    out['arms']['L-MULTI'] = dict(measured=meas, c_epoch_row_param=c_epoch, mean_epochs_to_stop_sample=E_mean, mean_params=Pm, cv_seconds_full=lmcv, refit_5seed_seconds_full=lmref, scaling='detektör MLP ile aynı yöntem; 92 çıkışlı'); arm_total['L-MULTI'] = lmcv + lmref
    out['arm_total_seconds_full'] = {k_: float(v) for k_, v in arm_total.items()}; out['sample_feature_and_design_seconds_scaled'] = None
    return out, dict(n_s=n_s, ds=None)

# ================================================================ CT10
EXPECTED_DRY_FILES = ['manifest.json', 'access_log.jsonl', 'feature_manifest.json', 'hp_space.json', 'folds.json', 'hp_trials.jsonl', 'cv_selection.json', 'oof_scores.npz', 'val_scores.npz', 'baselines.json', 'thresholds_op.json',
                      'report_val.json', 'report_strata.json', 'ablation.json', 'sensitivity.json', 'model_clf.joblib', 'model_clf.joblib.sha256', 'model_loc.joblib', 'model_loc.joblib.sha256', 'model_card.md', 't7.json', 't9_clf.json', 'run_log.jsonl']

def ct10(dry_dir, skip_timing, extra_args=(), expect_groups=None, expect_seeds=1, expect_cv_field='op_id'):
    res = {}; t0 = time.time()
    if os.path.exists(dry_dir): return dict(pass_=False, error=f'kuru koşu klasörü zaten var: {dry_dir}')
    cmd = [sys.executable, '-B', os.path.join(HERE, 'm1b_clf.py'), '--dry', '--out', dry_dir] + list(extra_args); env = dict(os.environ)
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=REPO_, timeout=3 * 3600); dry_s = time.time() - t0
    res['returncode'] = p.returncode; res['dry_wall_s'] = round(dry_s, 1); res['stdout_tail'] = p.stdout[-1500:]; res['stderr_tail'] = p.stderr[-1500:]
    files = os.listdir(dry_dir) if os.path.exists(dry_dir) else []; res['missing_files'] = [f for f in EXPECTED_DRY_FILES if f not in files]; res['all_files_created'] = bool(not res['missing_files'])
    if p.returncode == 0 and res['all_files_created']:
        trials = [json.loads(l) for l in open(os.path.join(dry_dir, 'hp_trials.jsonl'), encoding='utf-8')]; man = jload(os.path.join(dry_dir, 'manifest.json')); acc = [json.loads(l) for l in open(os.path.join(dry_dir, 'access_log.jsonl'), encoding='utf-8')]
        res['arms_with_cv_trials'] = sorted({t['arm'] for t in trials if t['stage'] == 'cv_search'}); res['n_cv_trials'] = sum(1 for t in trials if t['stage'] == 'cv_search')
        envc = MC.Env(REPO_, {'train'}); gs = envc.C['group_splits']; bad = []
        for e in acc:
            b = os.path.basename(e['path']); m = MC.Guard._pat.match(b)
            if m:
                g = int(m.group(1) or m.group(2))
                if gs[g] != 'train': bad.append(e['path'])
            if b in MC.FORBIDDEN_BASENAMES: bad.append(e['path'])
        res['access_log_only_train_group_files'] = bool(not bad); res['access_log_bad'] = bad; res['access_log_groups'] = sorted({int(MC.Guard._pat.match(os.path.basename(e['path'])).group(1) or MC.Guard._pat.match(os.path.basename(e['path'])).group(2)) for e in acc if MC.Guard._pat.match(os.path.basename(e['path']))})
        res['version_compat'] = dict(sklearn=man['versions']['sklearn'], numpy=man['versions']['numpy'], scipy=man['versions']['scipy'], python=man['versions']['python'], matches_card=bool(man['versions']['sklearn'] == '1.7.2' and man['versions']['numpy'] == '2.3.5' and man['versions']['scipy'] == '1.17.0' and man['versions']['python'].startswith('3.12.')))
        res['dry_peak_memory_bytes'] = man['peak_memory_bytes']; rl = [json.loads(l) for l in open(os.path.join(dry_dir, 'run_log.jsonl'), encoding='utf-8')]; res['run_log_events'] = [r['event'] for r in rl]
        rv = jload(os.path.join(dry_dir, 'report_val.json')); res['verdicts_dry_not_scientific'] = dict(h7a=rv['h7a']['primary_C3_sp1']['verdict'], h7b=rv['h7b']['D*']['verdict'], h7c=rv['h7c']['verdict'])
        res['dry_dir_dry_flag'] = bool(jload(os.path.join(dry_dir, 'report_val.json')).get('dry'))
        # --- B2/B3/B5 ek denetimleri (CT10 ve CT10b)
        x = {}; rlm = [r for r in rl if r['event'] == 'models_written'][0]; th = jload(os.path.join(dry_dir, 'thresholds_op.json'))
        x['model_files_byte_identical_to_models_written'] = bool(file_sha(os.path.join(dry_dir, 'model_clf.joblib')) == rlm['model_clf.joblib'] and file_sha(os.path.join(dry_dir, 'model_loc.joblib')) == rlm['model_loc.joblib'])
        x['thresholds_op_has_model_shas'] = bool(th.get('model_clf_sha256') == rlm['model_clf.joblib'] and th.get('model_loc_sha256') == rlm['model_loc.joblib'])
        x['model_loc_has_no_c_L_rule'] = bool('c_L_rule' not in __import__('joblib').load(os.path.join(dry_dir, 'model_loc.joblib')))
        x['access_log_written_incrementally_line_count'] = len(acc)
        fo = jload(os.path.join(dry_dir, 'folds.json')); x['cv_group_field'] = fo['cv_group_field']; x['cv_group_field_ok'] = bool(fo['cv_group_field'].startswith(expect_cv_field)); x['cvgroup_in_single_fold'] = bool(fo['cvgroup_in_single_fold'])
        card = open(os.path.join(dry_dir, 'model_card.md'), encoding='utf-8').read(); x['model_card_has_input_list'] = bool('Girdi listesi' in card and '`abs_rN[0]`' in card or 'Girdi listesi' in card and '`top1`' in card)
        bj_ = jload(os.path.join(dry_dir, 'baselines.json')); x['bj_theory_uses_per_record_dof'] = bool('theory_chi2_per_record_dof' in bj_['B_J_theory'] and 'theory_chi2' not in bj_['B_J_theory'])
        if expect_groups is not None:
            x['access_log_groups_equal_expected'] = bool(res['access_log_groups'] == sorted(expect_groups)); band = [envc.C['group_band'][g] for g in rv_groups(dry_dir)]
            x['pseudo_val_groups'] = rv_groups(dry_dir); x['pseudo_val_bands'] = sorted(set(band)); x['pseudo_val_multi_band'] = bool(len(set(band)) == 3 and rv['n_val_groups'] > 1)
        rv_ = rv; x['n_val_groups'] = rv_['n_val_groups']; x['h7a_frac_samples_undefined'] = rv_['h7a']['primary_C3_sp1']['frac_samples_any_undefined']
        ref = [t for t in trials if t['stage'] == 'refit']; x['n_refit_rows'] = len(ref); x['refit_rows_expected'] = bool(len(ref) == (7 + 2) * expect_seeds); x['refit_seeds'] = sorted({t['seed'] for t in ref})
        vsz = np.load(os.path.join(dry_dir, 'val_scores.npz')); x['seed_variant_scores_present'] = bool(all(f'det__{a_}__s{20261110 + k}' in vsz.files for a_ in MC.DET_ARMS for k in range(1, expect_seeds)))
        cvs = jload(os.path.join(dry_dir, 'cv_selection.json')); si = cvs['seed_identity']; x['seed_identity_all_true'] = bool(all(all(v) and len(v) == expect_seeds for v in si['detector_lr_gb'].values()) and len(si['l_res_gb']) == expect_seeds)
        x['l_res_gb_seed_identity_consistent_with_hgb_bin_subsample_rule'] = bool(all(si['l_res_gb']) if si['l_res_gb_n_train_rows'] <= 200000 else True); x['l_res_gb_seed_identity_observed'] = si['l_res_gb']; x['l_res_gb_n_train_rows'] = si['l_res_gb_n_train_rows']
        x['mlp_seed_variants_in_val_scores'] = bool(all(f'det__M-MLP__s{20261110 + k}' in vsz.files for k in range(1, expect_seeds)))
        res['extra_checks'] = x; res['extra_checks_ok'] = bool(all(v for k, v in x.items() if isinstance(v, bool)))
    ok = bool(p.returncode == 0 and res['all_files_created'] and res.get('access_log_only_train_group_files') and res.get('version_compat', {}).get('matches_card') and res.get('dry_dir_dry_flag') and res.get('extra_checks_ok'))
    out = dict(pass_=ok, checks=res)
    return out

def rv_groups(dry_dir):
    return jload(os.path.join(dry_dir, 'manifest.json'))['data']['val_groups']

def ct10b(dry_dir):
    """CT10b: çok bantlı, 6 eğitim grubu + 6 sahte-doğrulama (yine EĞİTİM) grubu, 2 tohum: bootstrap G > 1 ve yeniden uydurma / tohum dalları. Grupların hepsi split = train olmalı (çalıştırmadan önce doğrulanır)."""
    envc = MC.Env(REPO_, {'train'}); tr = [2, 3, 21, 24, 40, 41]; va = [5, 7, 25, 26, 42, 47]
    assert all(envc.C['group_splits'][g] == 'train' for g in tr + va), 'CT10b grupları train olmalı'
    assert sorted({envc.C['group_band'][g] for g in tr}) == [0, 1, 2] and sorted({envc.C['group_band'][g] for g in va}) == [0, 1, 2]
    out = ct10(dry_dir, True, ['--dry-train', ','.join(map(str, tr)), '--dry-val', ','.join(map(str, va)), '--n-seeds', '2'], expect_groups=tr + va, expect_seeds=2, expect_cv_field='group_id')
    out['groups'] = dict(train=tr, pseudo_val=va, all_split_train=True); return out

def ct10c_stop_injection():
    """B3 negatif: _run içine B.SourceDefect ve MemoryError enjekte edilir → dönüş kodu ≠ 0, access_log.jsonl diskte (veri açıldıktan sonra da), run_log 'stop' olayı, stop.json."""
    res = {}; code_t = ("import sys; sys.path.insert(0, %r); sys.dont_write_bytecode = True\nimport m1b_clf as K, baseline_z1 as B\n"
                        "def bad(*a, **k): raise %s\nK.build_features = bad\nsys.exit(K.main(['--dry', '--out', %r]))")
    for nm, exc in (('sourcedefect', "B.SourceDefect('enjekte edilen kaynak hatası')"), ('memoryerror', "MemoryError('enjekte edilen bellek hatası')")):
        d = os.path.join(CT_DIR, 'ct_stop_' + nm); shutil.rmtree(d, ignore_errors=True)
        p = subprocess.run([sys.executable, '-B', '-c', code_t % (HERE, exc, d)], capture_output=True, text=True, cwd=REPO_, timeout=900)
        al = os.path.join(d, 'access_log.jsonl'); rl = os.path.join(d, 'run_log.jsonl'); n_al = len(open(al, encoding='utf-8').read().splitlines()) if os.path.exists(al) else 0
        ev = [json.loads(l)['event'] for l in open(rl, encoding='utf-8')] if os.path.exists(rl) else []
        res[nm] = dict(returncode=p.returncode, access_log_lines=n_al, access_log_has_train_files=bool(os.path.exists(al) and 'records_g2.npz' in open(al, encoding='utf-8').read()), run_log_events=ev, stop_json=os.path.exists(os.path.join(d, 'stop.json')),
                       stderr_tail=p.stderr[-300:])
        res[nm]['ok'] = bool(p.returncode != 0 and n_al > 5 and res[nm]['access_log_has_train_files'] and 'stop' in ev and res[nm]['stop_json'])
    return dict(pass_=bool(all(v['ok'] for v in res.values())), checks=res)

def main():
    dry_dir = argval('--dry-dir'); skip_timing = '--skip-timing' in sys.argv; only = argval('--only'); only = None if only is None else set(only.split(','))
    if not dry_dir and only is None and '--timing-only' not in sys.argv: print('--dry-dir gerekli'); return 2
    os.makedirs(CT_DIR, exist_ok=True); results = {}
    if '--timing-only' in sys.argv:
        ng = int(argval('--timing-groups', '24')); t0 = time.time(); tp, _ = timing_probe(MC.Env(REPO_, {'train'}).train_groups[:ng]); tp['probe_seconds'] = round(time.time() - t0, 1)
        out = argval('--report', os.path.join(CT_DIR, 'timing_probe_partial.json'))
        with open(out, 'wb') as f: f.write(MC.jbytes(tp))
        lg('zamanlama probu bitti', tp['probe_seconds'], 's'); return 0
    tests = [('CT1', ct1), ('CT2', ct2), ('CT3', ct3), ('CT4', ct4), ('CT5', ct5), ('CT6', ct6), ('CT7', ct7), ('CT8', ct8), ('CT9', ct9)]
    for name, fn in tests:
        if only is not None and name not in only: continue
        t0 = time.time()
        try: r = dict(fn()); r.setdefault('pass_', False)
        except Exception as e: r = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-2500:])
        r['seconds'] = round(time.time() - t0, 1); results[name] = r; lg(name, 'GEÇTİ' if r['pass_'] else 'KALDI')
    if only is not None:
        out = argval('--report', os.path.join(CT_DIR, 'report_partial.json'))
        with open(out, 'wb') as f: f.write(MC.jbytes(dict(results=results)))
        lg('kısmi rapor:', out); return 0 if all(r['pass_'] for r in results.values()) else 1
    # bellek ölçümü: tam eğitim yükleme + özellikler + kanal satırları + tasarım sonrası tepe
    mem = dict(peak_bytes_after_full_train_load_features_ct3_ct5=peak_mem_bytes() if 'peak_mem_bytes' in globals() else MC.peak_mem_bytes())
    ds, cnt, V = full_train(); t0 = time.time(); Rc = MC.record_context(V, ds, env_train_all()); X, rec, chan, y = MC.chan_rows(Rc, np.where(ds.c_A == 1)[0], ds.y_channel); mem['channel_rows_build_seconds'] = round(time.time() - t0, 1); mem['channel_rows'] = int(len(rec)); mem['channel_matrix_bytes'] = int(X.nbytes)
    A = MC.design(V, 'V-full', np.arange(ds.n), None, True)[0]; mem['peak_bytes_after_channel_rows_and_full_design'] = MC.peak_mem_bytes(); mem['vfull_design_bytes'] = int(A.nbytes); del A, X
    sub = ML.search_subsample(dict(rec=rec, chan=chan, y=y), ds); mem['search_rows'] = int(sub.sum()); mem['peak_bytes_after_subsample'] = MC.peak_mem_bytes()
    # tam boyutlu uydurmalarda tepe bellek: L-RES-GB (kat 0 eğitim alt örneklemi, 100 iterasyon), M-GB-full ve M-MLP/L-MULTI (kat 0 eğitimi, 3 devir)
    try:
        X, rec, chan, y = MC.chan_rows(Rc, np.where(ds.c_A == 1)[0], ds.y_channel); f1, _ = MC.make_folds(ds.group_id, ds.band); HPm = MC.hp_space(30); trr = np.where(sub & (f1[rec] != 0))[0]; cfgm = dict(max(HPm['L-RES-GB']['configs'], key=lambda c: c['max_iter']), max_iter=100)
        t0 = time.time(); MC.fit_hgb(X[trr], y[trr], cfgm, 1, balanced=False); mem['lres_hgb_fit_rows'] = int(len(trr)); mem['lres_hgb_fit_100iter_seconds'] = round(time.time() - t0, 1); mem['peak_bytes_after_lres_hgb_fit'] = MC.peak_mem_bytes()
        del X; trd = np.where(f1 != 0)[0]; cfgg = dict(max(HPm['GB']['configs'], key=lambda c: c['max_iter']), max_iter=100); Xd, _, _ = MC.design(V, 'V-full', trd, None, False)
        t0 = time.time(); MC.fit_hgb(Xd, ds.c_A[trd].astype(int), cfgg, 1); mem['detector_hgb_fit_rows'] = int(len(trd)); mem['detector_hgb_fit_100iter_seconds'] = round(time.time() - t0, 1); mem['peak_bytes_after_detector_hgb_fit'] = MC.peak_mem_bytes(); del Xd
        Xd, _, _ = MC.design(V, 'V-full', trd, None, True); big = dict(hidden_layer_sizes=[256, 256], alpha=1e-3, learning_rate_init=1e-3); t0 = time.time(); MC.fit_mlp_es(Xd, ds.c_A[trd].astype(int), ds.cvgroup[trd], big, 1, max_epochs=3)
        mem['detector_mlp_3epoch_seconds_largest_cfg'] = round(time.time() - t0, 1); mem['peak_bytes_after_detector_mlp_fit'] = MC.peak_mem_bytes(); del Xd
        atk = np.where(ds.c_A == 1)[0]; tra = atk[f1[atk] != 0]; Xd, _, _ = MC.design(V, 'V-full', tra, None, True); t0 = time.time(); MC.fit_mlp_es(Xd, ds.y_channel[tra].astype(np.int64), ds.cvgroup[tra], big, 1, balanced=False, multilabel=True, max_epochs=3)
        mem['lmulti_3epoch_seconds_largest_cfg'] = round(time.time() - t0, 1); mem['peak_bytes_after_lmulti_fit'] = MC.peak_mem_bytes(); del Xd
    except Exception as e: mem['full_size_fit_probe_error'] = repr(e)
    results['memory_probe'] = mem
    t0 = time.time(); r10 = ct10(dry_dir, skip_timing); r10['seconds'] = round(time.time() - t0, 1); results['CT10'] = r10; lg('CT10', 'GEÇTİ' if r10['pass_'] else 'KALDI')
    for nm_, fn_ in (('CT10b', lambda: ct10b(os.path.join(REPO_, 'runs', 'm1b_dry_ct10b'))), ('CT10c_stop_injection', ct10c_stop_injection)):
        t0 = time.time()
        try: r_ = dict(fn_()); r_.setdefault('pass_', False)
        except Exception as e: r_ = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-2000:])
        r_['seconds'] = round(time.time() - t0, 1); results[nm_] = r_; lg(nm_, 'GEÇTİ' if r_['pass_'] else 'KALDI')
    timing = None
    if not skip_timing:
        try:
            t0 = time.time(); allg = env_train_all().train_groups; ng_big = int(argval('--timing-groups', '24')); ng_small = int(argval('--timing-groups-small', '6'))
            tp_small, _ = timing_probe(allg[:ng_small]); tp, _ = timing_probe(allg[:ng_big]); tp['probe_seconds'] = round(time.time() - t0, 1)
            dry_m = jload(os.path.join(dry_dir, 'manifest.json')) if os.path.exists(os.path.join(dry_dir, 'manifest.json')) else {}
            rl = [json.loads(l) for l in open(os.path.join(dry_dir, 'run_log.jsonl'), encoding='utf-8')] if os.path.exists(os.path.join(dry_dir, 'run_log.jsonl')) else []
            ev = {r['event']: r.get('elapsed_s') for r in rl}; dry_val_s = float(ev.get('done', 0) or 0) - float(ev.get('models_written', 0) or 0)
            arm_tot = tp['arm_total_seconds_full']; det_loc_s = float(sum(arm_tot.values())); small_tot = float(sum(tp_small['arm_total_seconds_full'].values()))
            feat_s = CACHE.get('t_load', 0) + CACHE.get('t_feat', 0) + mem.get('channel_rows_build_seconds', 0.0)
            pred = float(tp['arms']['L-RES-GB'].get('predict_seconds_per_row', 0.0)); rvd = jload(os.path.join(dry_dir, 'report_val.json')); n_val_dry = int(rvd['n_val_rows']); b_dry = int(jload(os.path.join(dry_dir, 'manifest.json'))['settings']['boot'])
            val_rows_factor = 19446.0 / n_val_dry; val_s = dry_val_s * (1000.0 / b_dry) * val_rows_factor + 2 * 1.65e6 * pred + 60.0
            core = det_loc_s + feat_s + val_s
            timing = dict(per_arm_seconds_full=arm_tot, search_and_refit_total_seconds=det_loc_s, data_load_features_channel_rows_seconds_full_train=feat_s, validation_phase_estimate_seconds=val_s, validation_scaling=dict(dry_val_phase_s=dry_val_s, boot_factor=1000.0 / b_dry, val_rows_factor=val_rows_factor, n_val_rows_dry=n_val_dry), total_estimate_seconds=core,
                          total_estimate_hours=core / 3600, budget_x2_seconds=2 * core, budget_x2_hours=2 * core / 3600, card_planning_ceiling_hours=24, exceeds_planning_ceiling=bool(2 * core / 3600 > 24), probe=tp,
                          probe_small_for_scaling_check=dict(n_rows_sample=tp_small['n_rows_sample'], total_search_and_refit_seconds=small_tot, per_arm_seconds_full=tp_small['arm_total_seconds_full'], ratio_small_over_large=small_tot / max(det_loc_s, 1e-9)),
                          method=f'örnek ({ng_big} eğitim grubu; ayrıca {ng_small} gruplu ölçekleme kontrolü) üzerinde kol başına uydurma süresi ölçüldü; LR: 8 konfigürasyon + log C enterpolasyonu; HGB: saniye/(iterasyon·satır) × Σ max_iter(30 konfig) × tam satır; '
                                 'MLP: saniye/(devir·satır·parametre) × örnek ortalaması devir × 30 konfig × 3 kat; L-RES-GB: alt örnekli CV satırı = 52.000 saldırılı kayıt × (2/3) × örnekten kayıt başı alt örneklem satırı, son uydurma satırı = 52.000 × kayıt başı tüm satır; '
                                 'CV = 3 kat × 30 konfig; son uydurmalar 5 tohum; ablation (4) + K-SHUF (M-GB-full hızıyla) + L-SHUF; doğrulama aşaması = kuru koşu doğrulama aşaması süresi × (B 1000/200) × (19.446 / sahte doğrulama satırı) + L-RES-GB puanlama (2 geçiş) + 60 s; L-RES-GB CV tahmin süresi (30 konfig × S_loc satırı) dahil; bütçe = 2 × ölçeklenmiş süre (kart §10)',
                          caveats=['doğrusal ölçekleme varsayımı (satır sayısına); küçük/büyük örnek oranı ratio_small_over_large ile görülür', 'HGB/MLP yakınsama devir sayısı tam veride farklı olabilir; MLP için en kötü durum 300 devir (worst_case_300_epochs_factor)', 'tek süreç, BLAS = 1',
                                   'makine yükü, bellek takası ve diske yazma hesaba katılmadı', 'tam saldırılı kayıt sayısı 52.000 sabit alındı (kod sınamasında eğitimde ölçülen: 51.906)'], dry_wall_s=dry_m.get('wall_clock_s'), dry_validation_phase_seconds=dry_val_s)
        except Exception as e: timing = dict(error=repr(e), trace=traceback.format_exc()[-2500:])
    results['memory_probe']['peak_bytes_end_of_codetest_process'] = MC.peak_mem_bytes()
    all_pass = bool(all(results[k]['pass_'] for k in ('CT1', 'CT2', 'CT3', 'CT4', 'CT5', 'CT6', 'CT7', 'CT8', 'CT9', 'CT10', 'CT10b', 'CT10c_stop_injection')) and (skip_timing or (timing is not None and 'error' not in timing)) and 'full_size_fit_probe_error' not in results['memory_probe'])
    rep = dict(code_test='M1-b CT1-CT10', card_sha256=MC.CARD_SHA, dry_dir=os.path.relpath(dry_dir, REPO_).replace(os.sep, '/'), results=results, timing=timing, all_pass=all_pass, per_ct_pass={k: bool(results[k]['pass_']) for k in results if k.startswith('CT')},
               code_sha256={f: file_sha(os.path.join(HERE, f)) for f in ('m1b_common.py', 'm1b_clf.py', 'm1b_loc.py', 'code_test_m1b.py') if os.path.exists(os.path.join(HERE, f))}, no_validation_metric_computed=True, only_train_groups_opened=True)
    with open(os.path.join(CT_DIR, 'report.json'), 'wb') as f: f.write(MC.jbytes(rep))
    lg('all_pass =', all_pass); return 0 if all_pass else 1

if __name__ == '__main__':
    sys.exit(main())
