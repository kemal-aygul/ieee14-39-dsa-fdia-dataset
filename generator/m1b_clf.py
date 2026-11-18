# M1-b sürücü ve dedektör (koşu kartı on_kayit/EK_M1b_KOSU_KARTI.md, v0.4 dondurulmuş; SHA 4406c9ed...): saldırı tespiti + kanal belirleme, IEEE14.
#   python -B m1b_clf.py --approved [--out DIR]   → gerçek koşu (on_kayit/EK_M1b_KOSU_ONAYI.json zorunlu; eğitim + doğrulama; SHA'lar Adım 0'da doğrulanır, aksi halde hiçbir kayıt açılmadan durur)
#   python -B m1b_clf.py --dry [--out DIR] [--dry-train 2,3] [--dry-val 4] [--n-cfg 2] [--n-seeds 1] [--boot 200]
#                                                  → kuru koşu (CT10): YALNIZ adı verilen EĞİTİM grupları; sahte doğrulama = adı verilen başka bir EĞİTİM grubu; val dosyaları hiç açılmaz
# Akış: Adım 0 (onay eki, SHA'lar) → eğitim aşaması (yükleme, özellikler, CV seçimi, son uydurmalar, ablation, K-SHUF/L-SHUF, model dosyaları) → doğrulama aşaması (yükleme, puanlama, §7 raporları).
# Doğrulama verisi yalnız eğitim aşaması bittikten ve modeller diske yazılıp geri okunduktan sonra yüklenir; seçim ve eşik-dışı hiçbir iş doğrulamayı görmez.
import os, sys, time, json, argparse, platform
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import m1b_common as MC
import m1b_loc as ML
from m1b_common import *
import joblib

CODE_FILES = ('m1b_common.py', 'm1b_clf.py', 'm1b_loc.py', 'code_test_m1b.py', 'run_m1b_checks.sh', 'audit_m1b.py', 'selftest_audit_m1b.py', 'baseline_z1.py', 'audit_static.py', 'audit_static39.py', 'export_graph.py')
SENS_P = [round(0.01 + 0.01 * i, 2) for i in range(20)]                 # §7.3 madde 6: %1–%20, 20 nokta
ALL_P = sorted(set(SENS_P) | set(P_OPS))
ABLATIONS = ('noJ', 'J_incl_virtual', 'no_teldiff', 'no_topo')
ANNEX_FIELDS = ('kod_sha256', 'kart_sha256', 'pip_freeze_sha256', 'kodtest_rapor_sha256', 'olculen_sure_s', 'onaylanan_butce_s', 'sorumlu', 'donanim', 'kullanici_onay_tarihi')

# ================================================================ Adım 0
def adim0(repo, dry):
    """Kart, onay eki, kod, pip freeze ve kod sınaması raporu SHA denetimi; HİÇBİR kayıt/etiket dosyası açılmadan. Gerçek koşuda eksik ek ya da uyuşmazlık → durur (hiçbir şey yazılmaz)."""
    R = lambda p: os.path.join(repo, p); info = dict(mode='dry' if dry else 'approved')
    cp = R(CARD_REL)
    if not os.path.exists(cp) or file_sha(cp) != CARD_SHA: raise LockMismatchErr('koşu kartı yok ya da SHA uyuşmuyor')
    info['card_sha256'] = CARD_SHA; ap = R(ANNEX_REL)
    if not os.path.exists(ap):
        if dry: info['annex'] = 'yok (kuru koşu)'; return info, None
        raise LockMismatchErr(f'onay eki yok: {ANNEX_REL} (gerçek koşu hiçbir kayıt açmadan durdu)')
    A = jload(ap); bad = []
    for k in ANNEX_FIELDS:
        if k not in A: bad.append('eksik alan: ' + k)
    code = A.get('kod_sha256') or {}
    for f in CODE_FILES:
        p = os.path.join(HERE, f)
        if f not in code: bad.append('kod_sha256 eksik: ' + f)
        elif not os.path.exists(p) or file_sha(p) != code[f]: bad.append('kod_sha256 uyuşmuyor: ' + f)
    if A.get('kart_sha256') != CARD_SHA: bad.append('kart_sha256')
    rp = R('runs/m1b_codetest/report.json')
    if not os.path.exists(rp): bad.append('kod sınaması raporu yok')
    else:
        if file_sha(rp) != A.get('kodtest_rapor_sha256'): bad.append('kodtest_rapor_sha256')
        rj = jload(rp)
        if not rj.get('all_pass'): bad.append('kod sınaması raporu all_pass değil')
    fr = pip_freeze()
    if 'scikit-learn==' not in fr: bad.append('pip freeze alınamadı')
    if (A.get('pip_freeze_sha256') or {}).get('m1') != bytes_sha(fr.encode()): bad.append('pip_freeze_sha256.m1')
    bs = A.get('onaylanan_butce_s')
    if not isinstance(bs, (int, float)) or bs <= 0: bad.append('onaylanan_butce_s geçersiz')
    info.update(annex='tamam' if not bad else 'uyuşmuyor', annex_sha256=file_sha(ap), mismatches=bad, budget_s=bs, pip_freeze_sha256=bytes_sha(fr.encode()))
    if bad and not dry: raise LockMismatchErr('onay eki doğrulanamadı: ' + '; '.join(bad))
    return info, A

# ================================================================ yardımcılar
def cfg_list(HP, key, n): return HP[key]['configs'][:n]
KIND_KEY = {'lr': 'LR', 'gb': 'GB', 'mlp': 'MLP'}

def trial_writer(ctx): return lambda d: ctx.jappend('hp_trials.jsonl', d)

def cv_detector(arm, kind, view, cfgs, V, ds, folds, pm, ctx, tw, log_fn):
    """Bir kolun bütün konfigürasyonları × 3 kat (tek tohum 20261110); OOF skorları; S_det ve OOF ROC-AUC tablosu (§6.3 madde 1-2)."""
    n = ds.n; y = ds.c_A.astype(np.int64); oof = np.full((len(cfgs), n), np.nan); scale = kind in ('lr', 'mlp'); info_tab = [[None] * N_FOLD for _ in cfgs]
    for k, (tr, te) in enumerate(folds):
        Xtr, Xte, di = design(V, view, tr, te, scale=scale)
        for ci, cfg in enumerate(cfgs):
            t0 = time.time(); clf, info = fit_arm(kind, Xtr, y[tr], cfg, SEED_SEARCH, groups=ds.cvgroup[tr]); dt = time.time() - t0
            oof[ci, te] = predict_arm(kind, clf, Xte); info_tab[ci][k] = info
            sd = s_det_fold(oof[ci], te, pm['clean'], pm['spstar'], pm['core_sp1'])
            tw(dict(stage='cv_search', arm=arm, view=view, config_index=ci, config=cfg, seed=SEED_SEARCH, fold=k, n_train=int(len(tr)), n_test=int(len(te)), fit_seconds=round(dt, 3),
                    converged=bool(info.get('converged')), n_iter=info.get('n_iter', info.get('n_epochs_run')), fit_info=info, s_det_fold=None if sd is None else sd['s_det'],
                    capture_fold=None if sd is None else sd['capture'], fa_fold=None if sd is None else sd['fa'], thr_fold=None if sd is None else sd['thr']))
            ctx.check(f'cv {arm}')
        log_fn(f'  {arm} kat {k} tamam ({time.time() - ctx.t0:.0f}s)')
        del Xtr, Xte
    rows = []; pool = pm['clean'] | pm['core']; yauc = pm['core'][pool].astype(int)
    for ci, cfg in enumerate(cfgs):
        pf = [s_det_fold(oof[ci], te, pm['clean'], pm['spstar'], pm['core_sp1']) for (tr, te) in folds]; v = [p['s_det'] for p in pf if p is not None and p['s_det'] is not None]
        rows.append(dict(index=ci, kind=kind, cfg=cfg, s_det=float(np.mean(v)) if v else None, n_folds_skipped=N_FOLD - len(v), per_fold=pf, auc=auc_safe(yauc, oof[ci][pool]),
                         n_nonconverged=int(sum(1 for f in info_tab[ci] if not f.get('converged', True)))))
    best = pick_best_config(rows); return dict(oof=oof, rows=rows, best=best)

def fit_final(arm, kind, view, cfg, seed, V, ds, rows_all, y, extra=None, design_kw=None, balanced=True):
    kw = design_kw or {}; scale = kind in ('lr', 'mlp')
    X, _, di = design(V, view, rows_all, None, scale=scale, **kw); t0 = time.time()
    clf, info = fit_arm(kind, X, y, cfg, seed, groups=ds.cvgroup[rows_all], balanced=balanced); dt = time.time() - t0
    ex = dict(kw_extra(kw)); ex.update(extra or {})
    return make_entry(arm, kind, view, cfg, seed, clf, di, dict(info, fit_seconds=round(dt, 3), n_train=int(len(rows_all))), design_columns(V, view, kw.get('topo_flag'), kw.get('cols'), di['topo_vocab']), ex), X, dt

def kw_extra(kw):
    out = {}
    if kw.get('cols') is not None: out['cols'] = np.asarray(kw['cols'])
    if kw.get('topo_flag') is not None: out['topo_flag'] = bool(kw['topo_flag'])
    if kw.get('logJ_variant') is not None: out['logJ_variant'] = kw['logJ_variant']
    return out

def ablation_kw(V, name):
    full = view_columns(V, 'V-full')
    if name == 'noJ': return dict(cols=full[full != V['icol_logJ']])
    if name == 'J_incl_virtual': return dict(logJ_variant='incl')
    if name == 'no_teldiff': return dict(cols=np.array([c for c in full if not V['names'][c].startswith('teldiff_')]))
    if name == 'no_topo': return dict(topo_flag=False)
    raise ValueError(name)

def kshuf_labels(ds, seed=SEED_KSHUF):
    """K-SHUF (§6.1): eğitim grupları artan group_id sırasında; her grubun (S-a sonra S-b, dosya sırası) c_A dizisine bir `rng.permutation`."""
    rng = np.random.default_rng(seed); y = ds.c_A.astype(np.int64); ys = y.copy()
    for g in np.unique(ds.group_id):
        rows = np.where(ds.group_id == g)[0]; ys[rows] = y[rows][rng.permutation(len(rows))]
    return ys

# ================================================================ eğitim aşaması
def train_phase(env, ctx, a, ds, V, pm, cnt_train, log_fn):
    S = dict(); n = ds.n; y = ds.c_A.astype(np.int64); rows_all = np.arange(n); NC_ = a.n_cfg; NS = a.n_seeds; seeds = MODEL_SEEDS[:NS]
    HP = hp_space(NC_); S['HP'] = HP; tw = trial_writer(ctx)
    ctx.jdump(dict(n_cfg=NC_, seed_sequence_rule='numpy.random.default_rng(numpy.random.SeedSequence([20261117, k]))', arms_k={'LR': 1, 'GB': 2, 'MLP': 3, 'L-RES-GB': 4, 'L-MULTI': 5},
                   sampling=dict(log_uniform='exp(rng.uniform(log lo, log hi))', choice='vals[int(rng.integers(0, len(vals)))]', integer_range='int(rng.integers(lo, hi + 1))',
                                 mlp_units='yalnız var olan katmanlar için, katman sırasıyla', per_config_order='tablo sırası (§8)'),
                   spaces={k: v['configs'] for k, v in HP.items()}, view_to_space={arm: KIND_KEY[v[0]] for arm, v in DET_ARMS.items()}), 'hp_space.json')
    fold_of, folds = make_folds(ds.cvgroup, ds.band); S['fold_of'] = fold_of; S['folds'] = folds
    ug = np.unique(ds.group_id); fog = {int(g): int(np.unique(fold_of[ds.group_id == g]).tolist()[0]) if len(np.unique(fold_of[ds.group_id == g])) == 1 else -1 for g in ug}
    fcv = {int(g): sorted(set(int(x) for x in fold_of[ds.cvgroup == g])) for g in np.unique(ds.cvgroup)}
    ctx.jdump(dict(n_splits=N_FOLD, shuffle=True, random_state=SEED_CV, call='StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=20261111).split(np.zeros(n), band_per_row, cvgroup_per_row)',
                   cv_group_field='group_id' if a.cv_mode == 'group_id' else 'op_id (kuru koşu sahte grup: < 6 eğitim grubu)', n_rows=int(n), row_order='S-a sonra S-b, artan group_id, dosya içi sıra',
                   fold_of_group=fog, fold_of_cvgroup_n_groups=len(fcv), cvgroup_in_single_fold=all(len(v) == 1 for v in fcv.values()), n_rows_per_fold=[int(len(te)) for tr, te in folds],
                   n_train_groups_per_fold=[int(len(set(ds.cvgroup[tr].tolist()))) for tr, te in folds], band_per_group={int(g): int(env.C['group_band'][int(g)]) for g in ug},
                   fold_of_row_sha256=arr_sha(fold_of.astype(np.int8)), fold_of_row_dtype='int8', record_id_sha256=bytes_sha('\n'.join(ds.record_id.tolist()).encode('utf-8'))), 'folds.json')
    # --- taban çizgisi eğitim eşikleri (B-J eğitim eşiği 700,0 ise durur)
    bs_tr = baseline_scores(V); S['base_train_thr'] = {a_: q_higher(bs_tr[a_][pm['clean']], 0.95) for a_ in bs_tr}
    if S['base_train_thr']['B-J'] == J_CLIP: ctx.stop('B-J eğitim eşiği 700,0 (durdurma koşulu)', thr=S['base_train_thr']['B-J'])
    # --- dedektör CV
    cv = {}; log_fn('dedektör CV başlıyor')
    for arm, (kind, view, k) in DET_ARMS.items():
        t0 = time.time(); cv[arm] = cv_detector(arm, kind, view, cfg_list(HP, KIND_KEY[kind], NC_), V, ds, folds, pm, ctx, tw, log_fn)
        log_fn(f'{arm}: en iyi config {cv[arm]["best"]["index"]} S_det={cv[arm]["best"]["s_det"]} ({time.time() - t0:.0f}s)')
    S['cv'] = cv; arm_best = {arm: cv[arm]['best'] for arm in CANDIDATES}; S['dstar_arm'] = pick_best_arm(arm_best); S['arm_best'] = arm_best
    S['thr_oof'] = {arm: q_higher(cv[arm]['oof'][cv[arm]['best']['index']][pm['clean']], 0.95) for arm in DET_ARMS}
    ctx.runlog('dstar_selected', arm=S['dstar_arm'], index=arm_best[S['dstar_arm']]['index'])
    # --- son uydurmalar (5 tohum)
    ent = {}; ident = {}
    for arm, (kind, view, k) in DET_ARMS.items():
        b = cv[arm]['best']; cfg = b['cfg']; ent[arm] = {}; ref = None
        for sd in seeds:
            e, X, dt = fit_final(arm, kind, view, cfg, sd, V, ds, rows_all, y); ent[arm][sd] = e
            tw(dict(stage='refit', arm=arm, view=view, config_index=b['index'], config=cfg, seed=sd, fold=None, n_train=int(n), fit_seconds=round(dt, 3), converged=bool(e['fit_info'].get('converged')),
                    fit_info={k_: v for k_, v in e['fit_info'].items()}))
            if kind in ('lr', 'gb'):
                p = predict_arm(kind, e['estimator'], X[:min(len(X), 20000)])
                if ref is None: ref = p
                ident.setdefault(arm, []).append(bool(np.array_equal(p, ref)))
            del X; ctx.check(f'refit {arm}')
        log_fn(f'{arm}: {len(seeds)} tohum uydurma tamam')
    S['entries'] = ent; S['seed_identity'] = ident
    # --- ablation'lar (M-GB-full seçilen konfigürasyon)
    b = cv['M-GB-full']['best']; abl = {}
    for nm in ABLATIONS:
        kw = ablation_kw(V, nm); e, X, dt = fit_final('ABL-' + nm, 'gb', 'V-full', b['cfg'], SEED_SEARCH, V, ds, rows_all, y, design_kw=kw); abl[nm] = e
        tw(dict(stage='ablation_fit', arm='ABL-' + nm, view='V-full', config_index=b['index'], config=b['cfg'], seed=SEED_SEARCH, fold=None, n_train=int(n), fit_seconds=round(dt, 3), converged=True, fit_info=e['fit_info']))
        del X; ctx.check(f'ablation {nm}')
    S['ablations'] = abl
    ys = kshuf_labels(ds); e, X, dt = fit_final('K-SHUF', 'gb', 'V-full', b['cfg'], SEED_SEARCH, V, ds, rows_all, ys); S['kshuf'] = e; del X
    tw(dict(stage='kshuf_fit', arm='K-SHUF', view='V-full', config_index=b['index'], config=b['cfg'], seed=SEED_SEARCH, fold=None, n_train=int(n), fit_seconds=round(dt, 3), converged=True, fit_info=e['fit_info'],
            rng_seed=SEED_KSHUF, perm_agree_with_true_fraction=float((ys == y).mean())))
    log_fn('ablation ve K-SHUF tamam')
    # --- yerelleştirme eğitim aşaması
    S.update(loc_train_phase(env, ctx, a, ds, V, pm, fold_of, HP, tw, log_fn, seeds, NC_))
    return S

def loc_train_phase(env, ctx, a, ds, V, pm, fold_of, HP, tw, log_fn, seeds, NC_):
    L = dict(); Rc = record_context(V, ds, env); prep = ML.loc_train_prep(ds, Rc, fold_of, pm); L['Rc_train'] = None
    log_fn(f'yerelleştirme satırları: {len(prep["y"])} (saldırılı kayıt {len(prep["atk"])}; pozitif {int(prep["y"].sum())}; S_loc satırı {len(prep["S_rows"])})')
    cfg_gb = cfg_list(HP, 'L-RES-GB', NC_); cfg_ml = cfg_list(HP, 'L-MULTI', NC_)
    timing = []; tlog = lambda arm, dt, nrow, cfg, ep=None: timing.append(dict(arm=arm, seconds=dt, n_train=int(nrow), max_iter=cfg.get('max_iter'), epochs=ep))
    cvg = ML.cv_loc_gb(prep, ds, None, cfg_gb, ctx, tw, tlog); cvm = ML.cv_loc_mlp(prep, ds, V, cfg_ml, ctx, tw, tlog)
    yS = prep['y'][prep['S_rows']]; rows_gb = ML.s_loc_table('L-RES-GB', cfg_gb, cvg, yS); rows_ml = ML.s_loc_table('L-MULTI', cfg_ml, cvm, yS)
    best = {'L-RES-GB': ML.pick_best_loc_config('L-RES-GB', 'gb', rows_gb), 'L-MULTI': ML.pick_best_loc_config('L-MULTI', 'mlp', rows_ml)}; lstar = ML.pick_Lstar(best)
    L.update(cv_gb=cvg, cv_ml=cvm, rows_gb=rows_gb, rows_ml=rows_ml, loc_best=best, lstar=lstar, loc_timing=timing)
    log_fn(f'L*: {lstar} (S_loc: {best[lstar]["s_loc"]})'); ent = {'L-RES-GB': {}, 'L-MULTI': {}}; cfgb = best['L-RES-GB']['config']; cfgm = best['L-MULTI']['config']; ident = []; mad = []; ref = None
    for sd in seeds:
        t0 = time.time(); clf, info = ML.fit_loc_gb_final(prep, cfgb, sd); dt = time.time() - t0
        ent['L-RES-GB'][sd] = make_entry('L-RES-GB', 'gb', 'channel-features', cfgb, sd, clf, dict(), dict(info, fit_seconds=round(dt, 3), n_train=int(len(prep['y']))), list(CHAN_COLS))
        tw(dict(stage='refit', arm='L-RES-GB', view='channel-features', config_index=best['L-RES-GB']['index'], config=cfgb, seed=sd, fold=None, n_train=int(len(prep['y'])), fit_seconds=round(dt, 3), converged=True, fit_info=info))
        p = np.asarray(clf.decision_function(prep['X'][:20000]))
        if ref is None: ref = p
        ident.append(bool(np.array_equal(p, ref))); mad.append(float(np.max(np.abs(p - ref)))); ctx.check('refit L-RES-GB')
    L['loc_seed_identity'] = ident; L['loc_seed_max_abs_diff'] = mad
    for sd in seeds:
        t0 = time.time(); clf, info, di = ML.fit_loc_mlp_final(prep, ds, V, cfgm, sd); dt = time.time() - t0
        ent['L-MULTI'][sd] = make_entry('L-MULTI', 'mlp_multi', 'V-full', cfgm, sd, clf, di, dict(info, fit_seconds=round(dt, 3), n_train=int(len(prep['atk']))), design_columns(V, 'V-full', vocab=di['topo_vocab']))
        tw(dict(stage='refit', arm='L-MULTI', view='V-full', config_index=best['L-MULTI']['index'], config=cfgm, seed=sd, fold=None, n_train=int(len(prep['atk'])), fit_seconds=round(dt, 3), converged=bool(info['converged']), fit_info=info))
        ctx.check('refit L-MULTI')
    L['loc_entries'] = ent
    yp = ML.lshuf_labels(prep, ds); t0 = time.time(); clf, info = ML.fit_loc_gb_final(prep, cfgb, SEED_SEARCH, y=yp); dt = time.time() - t0
    L['lshuf_entry'] = make_entry('L-SHUF', 'gb', 'channel-features', cfgb, SEED_SEARCH, clf, dict(), dict(info, fit_seconds=round(dt, 3), n_train=int(len(prep['y']))), list(CHAN_COLS), dict(rng_seed=SEED_LSHUF))
    tw(dict(stage='lshuf_fit', arm='L-SHUF', view='channel-features', config_index=best['L-RES-GB']['index'], config=cfgb, seed=SEED_SEARCH, fold=None, n_train=int(len(prep['y'])), fit_seconds=round(dt, 3), converged=True, fit_info=info,
            rng_seed=SEED_LSHUF, shuffled_positive_fraction=float(yp.mean())))
    L['prior'] = ML.l_prior_freq(ds); L['region'] = ML.region_channels(env); L['prep_stats'] = dict(n_rows=int(len(prep['y'])), n_pos=int(prep['y'].sum()), n_atk=int(len(prep['atk'])), n_S_rows=int(len(prep['S_rows'])),
                                                                                                 n_search_rows=cvg['n_search_rows'], n_pos_search=cvg['n_pos_search'])
    L['prep_S'] = dict(rec=prep['rec'][prep['S_rows']].astype(np.int32), chan=prep['chan'][prep['S_rows']], y=prep['y'][prep['S_rows']], fold=prep['rec_fold'][prep['S_rows']].astype(np.int8))
    return L

# ================================================================ model dosyaları
def write_models(ctx, S, env):
    mc = dict(schema='m1b_model_clf/1', card_sha256=CARD_SHA, sklearn_version=sklearn.__version__, numpy_version=np.__version__, scipy_version=__import__('scipy').__version__,
              dstar_arm=S['dstar_arm'], dstar=S['entries'][S['dstar_arm']][MODEL_SEEDS[0]], arms={arm: {int(sd): e for sd, e in d.items()} for arm, d in S['entries'].items()},
              ablations=S['ablations'], k_shuf=S['kshuf'],
              baselines=dict(**{'B-J': "numpy.minimum(-scipy.stats.chi2.logsf(J, dof), 700.0); dof = sum(mask_avail[:, :82]) - 27; J = stored record field J",
                                'B-LNR': 'top1 = max |r_N| (eksik/sanal kanallar 0)', 'B-TEL': 'max(teldiff_P_bus1, teldiff_Q_bus1, teldiff_P_bus8, teldiff_Q_bus8)',
                                'B-MASKCNT': '1 - mean(mask_avail)'}), seed_identity=S['seed_identity'])
    ml = dict(schema='m1b_model_loc/1', card_sha256=CARD_SHA, sklearn_version=sklearn.__version__, lstar=S['lstar'], lstar_entry=S['loc_entries'][S['lstar']][MODEL_SEEDS[0]],
              arms={arm: {int(sd): e for sd, e in d.items()} for arm, d in S['loc_entries'].items()}, l_shuf=S['lshuf_entry'], l_prior=np.asarray(S['prior']), l_region=list(map(int, S['region'])),
              chan_cols=list(CHAN_COLS), g1_channels=list(map(int, env.G1)))
    paths = {}
    for nm, obj in (('model_clf.joblib', mc), ('model_loc.joblib', ml)):
        joblib.dump(obj, ctx.P(nm)); h = file_sha(ctx.P(nm)); open(ctx.P(nm + '.sha256'), 'w').write(h + '\n'); paths[nm] = h
    return paths

# ================================================================ doğrulama aşaması
def cellf(eng, scores, name, mask, p=0.05, ci=True):
    d, r = rate_cell(eng, scores[name], mask, name, p, undef_eq=J_CLIP if name == 'B-J' else None, with_ci=ci)
    d['degenerate_arm'] = bool(eng.cache[name]['degenerate']); return d, r

def auc_boot(eng, s, pos, neg, which='auc'):
    idx = np.where(pos | neg)[0]; yv = pos[idx].astype(np.float64)
    if len(idx) == 0 or yv.min() == yv.max(): return dict(value=None, undefined=True, n_pos=int(pos.sum()), n_neg=int(neg.sum()))
    sv = s[idx]; pt = float(roc_auc_score(yv, sv) if which == 'auc' else average_precision_score(yv, sv)); prep = B.AucPrep(sv, yv, eng.gidx[idx])
    bt = np.array([(prep.auc if which == 'auc' else prep.ap)(eng.W[b].astype(np.float64)) for b in range(eng.nres)])
    return dict(value=pt, n_pos=int(pos.sum()), n_neg=int(neg.sum()), prevalence=float(yv.mean()), **ci_of(bt))

def h7a_run(eng, scores, pm, pos_mask, p=0.05):
    """H7a: popülasyon pos_mask; D*, B-J, B-LNR aynı örneklemde eşli; Δ_J, Δ_LNR, Δ_0 (D* temiz ∧ sp*=1 yanlış alarmı çıkarılır)."""
    cap = {}; ya = {}
    for nm in ('D*', 'B-J', 'B-LNR'):
        cap[nm] = cellf(eng, scores, nm, pos_mask, p)[1]; ya[nm] = cellf(eng, scores, nm, pm['clean_spstar'], p)[1]
    dpt = {'J': _dd(cap['D*']['pt'], cap['B-J']['pt']), 'LNR': _dd(cap['D*']['pt'], cap['B-LNR']['pt']), '0': _dd(cap['D*']['pt'], ya['D*']['pt'])}
    dbt = {'J': cap['D*']['bt'] - cap['B-J']['bt'], 'LNR': cap['D*']['bt'] - cap['B-LNR']['bt'], '0': cap['D*']['bt'] - ya['D*']['bt']}
    bj_cap = bool(eng.cache['B-J']['pt'][p] == J_CLIP)
    out = h7a_decide(dpt, dbt, int(pos_mask.sum()), bj_cap)
    out['capture'] = {nm: dict(value=None if not np.isfinite(cap[nm]['pt']) else cap[nm]['pt'], **ci_of(cap[nm]['bt'])) for nm in cap}
    out['false_alarm_clean_spstar'] = {nm: dict(value=None if not np.isfinite(ya[nm]['pt']) else ya[nm]['pt'], n=ya[nm]['n'], **ci_of(ya[nm]['bt'])) for nm in ya}
    out['delta_0_all_arms'] = {nm: dict(value=_dd(cap[nm]['pt'], ya[nm]['pt']), **ci_of(cap[nm]['bt'] - ya[nm]['bt'])) for nm in cap}
    out['n_positive_records'] = int(pos_mask.sum()); out['n_groups'] = cap['D*']['n_groups']; out['operating_point_p'] = p
    out['thresholds_point'] = {nm: eng.cache[nm]['pt'][p] for nm in cap}
    return out

def _dd(a, b): return None if not (np.isfinite(a) and np.isfinite(b)) else float(a - b)

def h7b_run(eng, scores, ds, pm, p=0.05):
    out = {}
    for nm in ('D*', 'B-J', 'B-LNR'):
        rr = {}; ncl = {}
        for e in EVENTS:
            m = pm['clean'] & (ds.k6 == e); ncl[e] = int(m.sum()); rr[e] = cellf(eng, scores, nm, m, p)[1] if m.sum() > 0 else dict(pt=np.nan, bt=np.full(eng.nres, np.nan), n=0, n_groups=0)
        pair_bt = {pr: rr[pr[0]]['bt'] - rr[pr[1]]['bt'] for pr in H7B_PAIRS}; pair_pt = {pr: _dd(rr[pr[0]]['pt'], rr[pr[1]]['pt']) for pr in H7B_PAIRS}
        d = h7b_decide(pair_bt, pair_pt, ncl); d['false_alarm_by_event'] = {e: dict(value=None if not np.isfinite(rr[e]['pt']) else rr[e]['pt'], n=rr[e]['n'], n_groups=rr[e]['n_groups'], **ci_of(rr[e]['bt'])) for e in EVENTS}
        d['note'] = 'doğrulama temiz kayıtlarda eşik kurulduğu için bu yanlış alarmlar kısmen iyimserdir; "farklılaşmadı" eşit demek değildir; 18 grup ve küçük hücreler düşük güç verir'
        out[nm] = d
    return out

def det_score_all(models, Vv, n):
    """Doğrulama puanlaması: dondurulmuş modeller (diskten geri okunmuş) ile. Döner {ad: (n,) skor}."""
    rows = np.arange(n); sc = {}
    for arm, d in models['arms'].items():
        for sd, e in d.items():
            s = score_entry(e, entry_raw_X(Vv, e, rows)); sc[arm if sd == MODEL_SEEDS[0] else f'{arm}__s{sd}'] = s
    for nm, e in models['ablations'].items(): sc['ABL-' + nm] = score_entry(e, entry_raw_X(Vv, e, rows))
    sc['K-SHUF'] = score_entry(models['k_shuf'], entry_raw_X(Vv, models['k_shuf'], rows)); sc['D*'] = sc[models['dstar_arm']]
    return sc

def val_phase(env, ctx, a, S, models_c, models_l, ds_v, Vv, pm, cnt_val, groups_val, ds_tr_stats, log_fn):
    """Doğrulama puanlama ve raporlar (§7). Tüm eşikler doğrulama temiz kayıtlarından; modeller sabit."""
    n = ds_v.n; G = len(groups_val); gmap = {int(g): i for i, g in enumerate(groups_val)}; gidx = np.array([gmap[int(g)] for g in ds_v.group_id], np.int64)
    W = make_boot_weights(groups_val, env.C['group_band'], nres=a.boot); eng = Engine(gidx, G, W)
    sc = det_score_all(models_c, Vv, n); base = baseline_scores(Vv); scores = dict(sc); scores.update(base)
    learned = list(DET_ARMS); report_arms = BASELINE_ARMS + learned + ['D*']
    for nm in report_arms + ['ABL-' + x for x in ABLATIONS] + ['K-SHUF']: eng.prep(nm, scores[nm], pm['clean'], ps=ALL_P)
    log_fn('doğrulama puanlama ve eşik hazırlığı tamam')
    rep = dict(n_val_rows=int(n), n_val_groups=int(G), bootstrap=dict(B=int(a.boot), seed=SEED_BOOT, strata='group_band', percentile='numpy.percentile(·, [2.5, 97.5])'), dstar_arm=models_c['dstar_arm'])
    # --- operasyon noktaları ve dürüst yanlış alarm
    op = {}
    for nm in report_arms:
        d = {}
        for p in P_OPS:
            tp = eng.cache[nm]['pt'][p]; cl = scores[nm][pm['clean']]
            d[str(p)] = dict(thr=tp, realized_clean_fa=float((cl >= tp).mean()), degenerate=bool(eng.cache[nm]['degenerate']), undefined=bool(nm == 'B-J' and tp == J_CLIP))
        thr_o = S['thr_oof'].get(nm if nm != 'D*' else models_c['dstar_arm'], S['base_train_thr'].get(nm))
        d['honest_fa_train_oof_thr'] = dict(thr=thr_o, realized_val_clean_fa=None if thr_o is None else float((scores[nm][pm['clean']] >= thr_o).mean()), nominal=0.05,
                                            note='eğitim-OOF temiz skorların 0,95 niceliği (taban kollarda eğitim temiz satırlarının niceliği); dondurulmuş model skor ölçeği kat modellerinden kayabilir')
        op[nm] = d
    # --- birincil tablo (aile × stealth_pass)
    prim = {}
    for nm in report_arms:
        prim[nm] = {}
        for f in FAMS_CSTAR:
            prim[nm][f] = {}
            for spv in (0, 1):
                m = pm['fam:' + f] & (ds_v.stealth == spv); c, _ = cellf(eng, scores, nm, m); prim[nm][f][f'sp{spv}'] = c
    rep['primary_table_capture_at_5pct'] = prim
    am = {}
    for f in ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'C1'): am[f] = {str(k): int(v) for k, v in zip(*np.unique(ds_v.access_model[pm['fam:' + f]], return_counts=True))}
    rep['access_model_by_family'] = dict(counts=am, expected='C2-F: full, C2-R: rtu, C2-V: v_safe (kayıtta)', note='K3 ile tutarlılık; tutarsızsa ikisi de yazılır')
    # --- H7a
    h7a = {'primary_C3_sp1': h7a_run(eng, scores, pm, pm['c3_sp1'])}
    sec = {}
    for nm_, m in (('C2-F_sp1', pm['fam:C2-F'] & pm['sp1']), ('C2-R_sp1', pm['fam:C2-R'] & pm['sp1']), ('C2-V_sp1', pm['fam:C2-V'] & pm['sp1']), ('C2_combined_sp1', np.isin(ds_v.family, ('C2-F', 'C2-R', 'C2-V')) & pm['sp1']),
                   ('C2o_sp1', pm['fam:C2o'] & pm['sp1'])):
        sec[nm_] = h7a_run(eng, scores, pm, m)
        sec[nm_]['bdd_roc_auc_vs_clean_spstar'] = {x: auc_boot(eng, scores[x], m, pm['clean_spstar']) for x in ('B-J', 'B-LNR', 'D*')}
    h7a['secondary_not_gating'] = sec; h7a['bdd_roc_auc_c3_sp1_vs_clean_spstar'] = {x: auc_boot(eng, scores[x], pm['c3_sp1'], pm['clean_spstar']) for x in ('B-J', 'B-LNR', 'D*')}
    h7a['population'] = 'doğrulama, aile C3, stealth_pass = 1, feasible = 1, se_code = ok'; rep['h7a'] = h7a
    rep['h7b'] = h7b_run(eng, scores, ds_v, pm)
    # --- temiz+C* ve DoS ayrı
    cs = {}
    for nm in report_arms:
        cs[nm] = {}
        for f in FAMS_CSTAR + ('C*_pooled',):
            pos = (pm['cstar'] if f == 'C*_pooled' else pm['fam:' + f]); neg = pm['clean']
            cs[nm][f] = dict(roc_auc=auc_boot(eng, scores[nm], pos, neg), pr_auc=auc_boot(eng, scores[nm], pos, neg, 'ap'))
    rep['clean_plus_Cstar'] = cs
    dos = {}
    for nm in report_arms:
        d = {}
        for lvl in sorted(set(np.round(ds_v.dos_rate[pm['d1']], 6).tolist())):
            m = pm['d1'] & (np.round(ds_v.dos_rate, 6) == lvl); d[f'D1_p={lvl:g}_false_alarm'] = cellf(eng, scores, nm, m)[0]
        nl = np.array([len(json.loads(str(x))) for x in ds_v.rtu_lost]);
        for lvl in sorted(set(nl[pm['d2']].tolist())): d[f'D2_k={lvl}_false_alarm'] = cellf(eng, scores, nm, pm['d2'] & (nl == lvl))[0]
        d['D1_false_alarm_all'] = cellf(eng, scores, nm, pm['d1'])[0]; d['D2_false_alarm_all'] = cellf(eng, scores, nm, pm['d2'])[0]
        d['D3_capture'] = cellf(eng, scores, nm, pm['d3'])[0]; d['C2-F_capture_reference'] = cellf(eng, scores, nm, pm['fam:C2-F'])[0]
        d['roc_auc_D3_pos_vs_D1D2_neg'] = auc_boot(eng, scores[nm], pm['d3'], pm['d1'] | pm['d2']); d['warning'] = 'havuzlanmış AUC hiçbir hipotezin ölçütü değildir; DoS kısa yolundan geliyor olabilir'
        dos[nm] = d
    rep['dos_separate'] = dos
    # --- C1 doğrulaması
    c1 = auc_boot(eng, scores['D*'], pm['fam:C1'], pm['clean']); flag = bool(c1.get('value') is not None and c1['value'] < 0.95) or c1.get('value') is None
    rep['c1_check'] = dict(roc_auc_dstar_clean_vs_C1=c1, expected_min=0.95, flag=flag, message='veri ya da kod hatası aranıyor; hiçbir hiperparametre, eşik ya da tanım değiştirilmez; H7 iddiası kullanıcı karar verene kadar yapılmaz' if flag else 'tamam')
    # --- K-SHUF
    pop = pm['clean'] | pm['cstar']; ks = auc_boot(eng, scores['K-SHUF'], pm['cstar'], pm['clean']); rep['k_shuf'] = dict(roc_auc_clean_vs_Cstar=ks, expected_approx=0.5, flag=bool(ks.get('value') is not None and ks['value'] > 0.55),
                                                                                                                     population='doğrulama, temiz ∪ {C1, C2-F, C2-R, C2-V, C2o, C3} (DoS hariç), gerçek c_A', rule='> 0,55 ise koşu tamamlanır, bayraklanır, H7 iddiası yapılmaz')
    # --- kısa yol denetimi
    rep['shortcut_check'] = {nm: {f: cellf(eng, scores, nm, pm['fam:' + f] & pm['sp1'])[0] for f in FAMS_CORE} for nm in ('D*', 'M-GB-z', 'M-GB-res')}
    # --- ablation, duyarlılık
    abl = {'reference_M-GB-full': {}}
    for nm in ['M-GB-full'] + ['ABL-' + x for x in ABLATIONS]:
        d = {'roc_auc_clean_vs_core': auc_boot(eng, scores[nm], pm['core'], pm['clean']), 'pr_auc_clean_vs_core': auc_boot(eng, scores[nm], pm['core'], pm['clean'], 'ap')}
        d['capture_c3_sp1'] = cellf(eng, scores, nm, pm['c3_sp1'])[0]; d['capture_core_sp1'] = cellf(eng, scores, nm, pm['core_sp1'])[0]; d['fa_clean_spstar'] = cellf(eng, scores, nm, pm['clean_spstar'])[0]
        abl['reference_M-GB-full' if nm == 'M-GB-full' else nm] = d
    for nm in ABLATIONS:
        c0, r0 = cellf(eng, scores, 'M-GB-full', pm['c3_sp1']); c1_, r1 = cellf(eng, scores, 'ABL-' + nm, pm['c3_sp1']); abl['ABL-' + nm]['delta_capture_c3_sp1_vs_reference'] = dict(value=_dd(r1['pt'], r0['pt']), **ci_of(r1['bt'] - r0['bt']))
    abl['note'] = 'M-GB-full seçilen konfigürasyonuyla sabit (yeni arama yok); ana kolu hafifçe kayırır (kart §6.1, D7); J(sanal dahil): kayıtlı J = sanal kanallar dahil (ölçüldü)'
    sens = {}
    pops = dict(c3_sp1=pm['c3_sp1'], core_sp1=pm['core_sp1'], core_all=pm['core'], C1=pm['fam:C1'])
    for nm in report_arms + ['ABL-' + x for x in ABLATIONS]:
        sens[nm] = []
        for p in SENS_P:
            tp = eng.cache[nm]['pt'][p]; row = dict(p=p, thr=tp, realized_clean_fa=float((scores[nm][pm['clean']] >= tp).mean()), undefined=bool(nm == 'B-J' and tp == J_CLIP))
            for pn, pmk in pops.items(): row['capture_' + pn] = cellf(eng, scores, nm, pmk, p)[0]
            sens[nm].append(row)
    # --- katmanlar (report_strata.json)
    ntr = ds_tr_stats; strata = dict(note='doğrulama alt kümeleri seçim sonrasıdır; ≥ 3 doğrulama grubu içermeyen hücre "yetersiz"', K4_decile_cuts_from_train=list(map(float, ntr['k4_deciles'])), K4_tercile_cuts=[env.q1, env.q2])
    lay = layer_values(ds_v, env, ntr['k4_deciles'])
    for nm in ('D*', 'B-J', 'B-LNR'):
        strata[nm] = {}
        for f in FAMS_CORE:
            strata[nm][f] = {}
            for ln, vals in lay.items():
                strata[nm][f][ln] = {}
                for v in sorted(set(vals[pm['fam:' + f]].tolist())):
                    if v == '': continue
                    m = pm['fam:' + f] & (vals == v); c, _ = cellf(eng, scores, nm, m)
                    if c['n_groups'] < 3: c = dict(c, insufficient='yetersiz (< 3 doğrulama grubu)')
                    strata[nm][f][ln][v] = c
        strata[nm]['clean_false_alarm_by_event'] = {e: cellf(eng, scores, nm, pm['clean'] & (ds_v.k6 == e))[0] for e in EVENTS}
    # --- yerelleştirme
    Rv = record_context(Vv, ds_v, env); E92 = Rv['elig']; Y92 = ds_v.y_channel; S92 = {}
    S92['L-LNR'] = ML.score_lnr(Rv); S92['L-PRIOR'] = ML.score_prior(Rv, models_l['l_prior'])
    for arm in ('L-RES-GB', 'L-MULTI'):
        e = models_l['arms'][arm][MODEL_SEEDS[0]]
        if arm == 'L-RES-GB': S92[arm] = ML.score92(Rv, n, e['estimator'], 'gb')
        else:
            Xv = score_scaled(Vv, e); S92[arm] = ML.score92(Rv, n, e['estimator'], 'mlp', Xv)
    shuf = ML.score92(Rv, n, models_l['l_shuf']['estimator'], 'gb'); lstar = models_l['lstar']
    dflag = scores['D*'] >= eng.cache['D*']['pt'][0.05]
    loc_rep, ops = ML.loc_evaluate(ds_v, pm, env, S92, E92, Y92, gidx, G, W, lstar, dflag, shuf, models_l['l_region'])
    loc_rep['lstar'] = lstar; rep['localization'] = loc_rep; rep['h7c'] = loc_rep['h7c']
    return rep, op, sens, strata, abl, scores, S92, shuf, ops, eng

def score_scaled(Vv, e):
    X = raw_design(Vv, e['view'], np.arange(len(Vv['top1'])), e.get('topo_vocab'))[0]
    return apply_scaler(X, e['scaler_mean'], e['scaler_std'])

# ================================================================ ana akış
def main(argv=None):
    ap = argparse.ArgumentParser(description='M1-b koşu: tespit + kanal belirleme (kart on_kayit/EK_M1b_KOSU_KARTI.md)')
    g = ap.add_mutually_exclusive_group(required=True); g.add_argument('--approved', action='store_true'); g.add_argument('--dry', action='store_true')
    ap.add_argument('--out'); ap.add_argument('--dry-train', default='2,3'); ap.add_argument('--dry-val', default='4'); ap.add_argument('--n-cfg', type=int, default=None)
    ap.add_argument('--n-seeds', type=int, default=None); ap.add_argument('--boot', type=int, default=None); ap.add_argument('--repo', default=REPO); ap.add_argument('--budget-s', type=float, default=None)
    a = ap.parse_args(argv); a.dry = bool(a.dry); repo = os.path.abspath(a.repo); t0 = time.time(); lg = lambda m: log(m, t0)
    try:
        if a.dry: a.n_cfg = a.n_cfg or 2; a.n_seeds = a.n_seeds or 1; a.boot = a.boot or 200
        else:
            if (a.n_cfg, a.n_seeds, a.boot) != (None, None, None): raise StopRun('--n-cfg/--n-seeds/--boot yalnız kuru koşuda')
            if a.budget_s is not None: raise StopRun('--budget-s gerçek koşuda yasak: bütçe yalnız onay ekinden (onaylanan_butce_s) gelir')
            fixed = os.path.join(repo, 'runs', 'm1_clf_v1')
            if a.out is not None and os.path.abspath(a.out) != os.path.abspath(fixed): raise StopRun('gerçek koşuda --out runs/m1_clf_v1 olmalı (kart §9)')
            a.out = fixed; a.n_cfg, a.n_seeds, a.boot = N_CFG, 5, N_BOOT
        ainfo, annex = adim0(repo, a.dry); lg(f'Adım 0: {ainfo["annex"]}')
        if not a.out: a.out = os.path.join(repo, 'runs', f'm1_clf_v1_dry_{time.strftime("%m%d_%H%M%S")}')
        budget = a.budget_s if a.dry else float(annex['onaylanan_butce_s'])
        if a.dry: env = Env(repo, {'train'}, set(int(x) for x in (a.dry_train + ',' + a.dry_val).split(',')))
        else: env = Env(repo, {'train'})                      # doğrulama kilidi eğitim aşaması ve model dosyaları bittikten sonra açılır (N1)
        grp_tr = parse_groups(a.dry_train if a.dry else 'all', env, 'train'); grp_va = parse_groups(a.dry_val if a.dry else 'all', env, 'train' if a.dry else 'val')
        if a.dry and set(grp_tr) & set(grp_va): raise StopRun('kuru koşu: eğitim ve sahte doğrulama grupları ayrık olmalı')
        if not a.dry and (len(grp_tr) != EXPECT_TRAIN_GROUPS or len(grp_va) != EXPECT_VAL_GROUPS): raise ConsistencyErr('grup sayıları beklenenle uyuşmuyor')
        a.cv_mode = 'group_id' if (not a.dry or len(grp_tr) >= 6) else 'op_id'
        ctx = Ctx(a.out, a.dry, budget, 6.0)
    except (StopRun, B.Stop) as e:
        lg(f'DURDU (hiçbir şey yazılmadı): {e!r}'); return getattr(e, 'code', 4)
    env.alog.attach(ctx.P('access_log.jsonl')); ctx.runlog('start', args=vars(a), adim0=ainfo, python=platform.python_version(), sklearn=sklearn.__version__, numpy=np.__version__)
    try:
        return _run(a, env, ctx, grp_tr, grp_va, ainfo, lg)
    except BaseException as e:                                  # StopRun, B.Stop (SourceDefect/Consistency/...), MemoryError, KeyboardInterrupt ...: günlük yazılır, sonra durum
        is_stop = isinstance(e, (StopRun, B.Stop))
        try: ctx.runlog('stop', reason=str(e)[:500], exc_type=type(e).__name__, handled_stop=is_stop)
        except Exception: pass
        try:
            if not os.path.exists(ctx.P('stop.json')): ctx.jdump(dict(stopped=str(e)[:500], exc_type=type(e).__name__), 'stop.json')
        except Exception: pass
        if is_stop: lg(f'{type(e).__name__}: {e}'); return getattr(e, 'code', 4)
        raise

def _run(a, env, ctx, grp_tr, grp_va, ainfo, lg):
    C = env.C; t_all = time.time()
    # ---------------- eğitim yükleme ve özellikler
    ds, cnt_tr = load_groups(env, grp_tr, 'train', a.cv_mode, lg)
    if not a.dry: check_expected_counts(cnt_tr, 'train')
    lg(f'eğitim satır kümesi: {ds.n} (S-a {cnt_tr["n_sa"]}, S-b {cnt_tr["n_sb"]}; dışlanan S-b {cnt_tr["n_excluded_sb"]})')
    V = build_features(ds, env); pm = population_masks(ds, V['spstar'])
    decl = feature_declarations(V, C); t7 = run_t7(decl, env.schema); ctx.jdump(t7, 't7.json')
    if not t7['pass_']: ctx.stop('T7 başarısız')
    ctx.jdump(dict(schema_allow=env.schema['allow'], views={'V-mask': V['names_mask'], 'V-res': [V['names'][i] for i in view_columns(V, 'V-res')], 'V-z': [V['names'][i] for i in view_columns(V, 'V-z')],
                                                          'V-full': V['names'] + ['topo_onehot[<sorted topology_id vocabulary from training rows of the fitted part>]']},
                   n_columns={'V-mask': len(V['names_mask']), 'V-res': int(V['n_res']), 'V-z': 92, 'V-full_without_topo': int(V['Xfull0'].shape[1])}, column_declarations=decl, channel_feature_columns=list(CHAN_COLS),
                   dos_missing_rule='mask_avail=0 WLS: z:=h(x_hat), r:=0, r_N:=0; eksik telemetri z/σ: ölçeklemeden sonra 0 (ağaçta ham 0); mask_avail özellik; HGB NaN yolu kapalı; NaN/inf kalırsa durur',
                   h_function='generator/audit_static.py hx(xs, u, C)', canon_xhat='generator/export_graph.py canon_xhat', telemetry_difference=dict(buses_1_based=[1, 8], gen_tel={str(k): v for k, v in env.gen_tel.items()},
                   channels='P: z[82+j], Q: z[87+j], j = GEN_TEL[bus]; h_enj: h[14+bus] (P), h[28+bus] (Q); sigma = sigma[telemetri kanalı]'), kappa_id=ds.kappa_id, h_maxdiff_train=V['h_maxdiff'],
                   stored_J_includes_virtual_channels=bool(np.abs(V['Jv'] - V['J']).max() < 1e-8), J_max_abs_diff_stored_vs_incl_virtual=float(np.abs(V['Jv'] - V['J']).max()),
                   stealth_pass_equals_spstar_train_S_b=float((V['spstar'][ds.stage == 'b'] == ds.stealth[ds.stage == 'b']).mean())), 'feature_manifest.json')
    k4fin = np.isfinite(ds.tmag); k4_deciles = np.quantile(ds.tmag[k4fin], np.arange(1, 10) / 10.0) if k4fin.any() else np.zeros(9)
    ctx.runlog('train_loaded', n=int(ds.n), counts=cnt_tr)
    # ---------------- eğitim aşaması
    S = train_phase(env, ctx, a, ds, V, pm, cnt_tr, lg)
    lg('eğitim aşaması tamam; model dosyaları yazılıyor')
    # cv_selection.json, oof_scores.npz (eğitim)
    cvsel = dict(selection_rule=dict(S_det='3 katın ortalaması: yakalama(çekirdek∧stealth_pass=1, havuzlu) − YA(temiz∧sp*=1); eşik = kat içi temiz skorların 0,95 niceliği (numpy.quantile, higher)',
                                     tie_config='yüksek S_det → yüksek OOF ROC-AUC (temiz ∪ çekirdek, havuzlanmış OOF) → sözlüksel basit → küçük indeks', tie_arm='S_det → OOF AUC → M-LR < M-GB-res < M-GB-full < M-MLP → indeks',
                                     S_loc='3 katın birleştirilmiş OOF skorlarında tek average_precision_score (float32 skor; çekirdek∧sp=1 kayıtların uygun WLS kanalları; kart §6.3 madde 3 havuzlu); ap_by_fold betimleyici; eşitlik: sözlüksel basit → indeks; L-RES-GB < L-MULTI'),
                 detector={arm: dict(view=DET_ARMS[arm][1], kind=DET_ARMS[arm][0], configs=[dict(index=r['index'], config=r['cfg'], s_det=r['s_det'], auc=r['auc'], n_folds_skipped=r['n_folds_skipped'],
                                                                                                 per_fold=r['per_fold'], n_nonconverged=r['n_nonconverged']) for r in S['cv'][arm]['rows']],
                                     best_index=S['cv'][arm]['best']['index'], candidate=arm in CANDIDATES, oof_thr_q95_selected=S['thr_oof'][arm]) for arm in DET_ARMS},
                 dstar=dict(arm=S['dstar_arm'], index=S['arm_best'][S['dstar_arm']]['index'], s_det=S['arm_best'][S['dstar_arm']]['s_det'], auc=S['arm_best'][S['dstar_arm']]['auc'],
                            config=S['arm_best'][S['dstar_arm']]['cfg'], seed=MODEL_SEEDS[0], topology_id_is_input=bool(DET_ARMS[S['dstar_arm']][1] == 'V-full'),
                            note_A_M1_9='D* bir V-res kolu ise topology_id girdi değildir; bu durum dondurmadan önce kullanıcıya bildirilir' if DET_ARMS[S['dstar_arm']][1] != 'V-full' else None),
                 candidates_best={arm: dict(index=S['arm_best'][arm]['index'], s_det=S['arm_best'][arm]['s_det'], auc=S['arm_best'][arm]['auc']) for arm in CANDIDATES},
                 localizer={'L-RES-GB': dict(configs=S['rows_gb'], best_index=S['loc_best']['L-RES-GB']['index']), 'L-MULTI': dict(configs=S['rows_ml'], best_index=S['loc_best']['L-MULTI']['index']),
                            'lstar': S['lstar'], 'lstar_index': S['loc_best'][S['lstar']]['index'], 'lstar_s_loc': S['loc_best'][S['lstar']]['s_loc']},
                 seed_identity=dict(detector_lr_gb=S['seed_identity'], l_res_gb=S['loc_seed_identity'], l_res_gb_max_abs_score_diff_first20000_rows=S['loc_seed_max_abs_diff'], l_res_gb_n_train_rows=S['prep_stats']['n_rows'], hgb_bin_subsample_threshold_rows=200000,
                                    note='HistGradientBoosting eşik (bin) kenarlarını n_satır > 200000 ise random_state ile çekilen 200000 satırlık alt örnekten kurar: L-RES-GB (≈ 4,6 milyon satır) tohumdan bağımsız DEĞİLDİR; dedektör HGB (77.797 satır) bağımsızdır'), loc_prep=S['prep_stats'], base_train_thresholds_q95=S['base_train_thr'], validation_values_present=False)
    ctx.jdump(cvsel, 'cv_selection.json')
    oof = {'train_record_id': ds.record_id, 'train_group_id': ds.group_id, 'fold_of_row': S['fold_of'].astype(np.int8)}
    for arm in DET_ARMS: oof['det__' + arm] = S['cv'][arm]['oof']
    oof.update(locS_rec=S['prep_S']['rec'], locS_chan=S['prep_S']['chan'], locS_y=S['prep_S']['y'], locS_fold=S['prep_S']['fold'], **{'loc__L-RES-GB': S['cv_gb']['oof'], 'loc__L-MULTI': S['cv_ml']['oof']})
    np.savez(ctx.P('oof_scores.npz'), **oof)
    shas = write_models(ctx, S, env); ctx.runlog('models_written', **shas); ctx.check('train bitti')
    models_c = joblib.load(ctx.P('model_clf.joblib')); models_l = joblib.load(ctx.P('model_loc.joblib'))
    env.guard.unlock('val'); env.alog.extra = dict(model_clf_sha256=shas['model_clf.joblib'], model_loc_sha256=shas['model_loc.joblib'])      # N1: doğrulama yalnız modeller yazılıp geri okunduktan sonra açılabilir; sonraki erişim girdileri model SHA'larını taşır
    ctx.jdump(dict(n_rows=int(ds.n), counts=dict(cnt_tr, excluded=cnt_tr['excluded']), expected=EXPECT_ROWS['train'] if not a.dry else None), 't9_train.json')
    ds_tr_stats = dict(k4_deciles=k4_deciles)
    peak_train = peak_mem_bytes(); V_names_mask = list(V['names_mask']); V_n_res = int(V['n_res']); V_n_full0 = int(V['Xfull0'].shape[1]); del V, ds, pm
    # ---------------- doğrulama aşaması (eğitim ve model dosyaları tamam; doğrulama burada ilk kez açılır)
    lg('doğrulama yükleniyor' + (' (KURU KOŞU: sahte doğrulama = eğitim grubu)' if a.dry else ''))
    ds_v, cnt_va = load_groups(env, grp_va, 'train' if a.dry else 'val', 'group_id', lg)
    if not a.dry: check_expected_counts(cnt_va, 'val')
    Vv = build_features(ds_v, env); pmv = population_masks(ds_v, Vv['spstar'])
    rep, op, sens, strata, abl, scores, S92, shuf, ops, eng = val_phase(env, ctx, a, S, models_c, models_l, ds_v, Vv, pmv, cnt_va, grp_va, ds_tr_stats, lg)
    # ---------------- yazım
    rep['conv_and_observability'] = dict(train=cnt_tr['excluded'], val=cnt_va['excluded'], note='aile × bölme: se_code ≠ ok ve feasible = 0 kayıtlar hiçbir modele girmez')
    rep['flags'] = dict(k_shuf=rep['k_shuf']['flag'], c1=rep['c1_check']['flag'], l_shuf=rep['localization'].get('l_shuf_flag', {}).get('flag'),
                        h7_claims_blocked=bool(rep['k_shuf']['flag'] or rep['c1_check']['flag'] or rep['localization'].get('l_shuf_flag', {}).get('flag')))
    rep['honest_fa_note'] = '§6.3 madde 5: eğitim-OOF eşiğinin doğrulama temiz kayıtlarında gerçekleşen yanlış alarmı thresholds_op.json ve baselines.json içinde'
    ctx.jdump(rep, 'report_val.json'); ctx.jdump(strata, 'report_strata.json'); ctx.jdump(abl, 'ablation.json'); ctx.jdump(dict(p_grid=SENS_P, arms=sens), 'sensitivity.json')
    bj = {}
    for nm in ('B-J',):
        cl_dof = Vv['dof'][pmv['clean']]; bj['theory_chi2_per_record_dof'] = {str(al): dict(thr_min=float(chi2.ppf(1 - al, cl_dof.min())), thr_median=float(np.median(chi2.ppf(1 - al, cl_dof))), thr_max=float(chi2.ppf(1 - al, cl_dof.max())), dof_min=int(cl_dof.min()), dof_max=int(cl_dof.max()), note='kayıt başına dof = sum mask_avail[:82] - 27 (doğrulama temiz kayıtlar)') for al in P_OPS}
        bj['theory_rates'] = {str(al): dict(clean_val=float((Vv['J'][pmv['clean']] >= chi2.ppf(1 - al, Vv['dof'][pmv['clean']])).mean()), c3_sp1_val=float((Vv['J'][pmv['c3_sp1']] >= chi2.ppf(1 - al, Vv['dof'][pmv['c3_sp1']])).mean()) if pmv['c3_sp1'].any() else None) for al in P_OPS}
    ctx.jdump(dict(arms={nm: op[nm] for nm in BASELINE_ARMS + ['M-MASK-LR', 'M-MASK-GB']}, B_J_theory=bj, train_clean_thresholds_q95=S['base_train_thr'],
                   degenerate_note='temiz S-a kayıtlarında maske tamdır; V-mask girdili kollar ve B-MASKCNT temiz skorları bağlıdır: eşik dejenere, yalnız AUC ile karşılaştırılır'), 'baselines.json')
    ctx.jdump(dict(operating_points=op, dstar_arm=models_c['dstar_arm'], dstar_thresholds={str(p): op['D*'][str(p)] for p in P_OPS}, bdd_thresholds_5pct={nm: op[nm]['0.05'] for nm in ('B-J', 'B-LNR')},
                   model_clf_sha256=shas['model_clf.joblib'], model_loc_sha256=shas['model_loc.joblib'], localizer=dict(lstar=models_l['lstar'], ops=ops, c_L_grid='np.quantile(skorlar, np.linspace(0, 1, 2000)) (tam doğrulama seçim havuzu, uygun WLS kanalları, kol başına)'),
                   m2_transfer='D*, L*, eşikler (%5 birincil), c_L, kural/K, B-J ve B-LNR %5 eşikleri'), 'thresholds_op.json')
    vs = {'val_record_id': ds_v.record_id, 'val_group_id': ds_v.group_id}
    for nm, s in scores.items(): vs['det__' + nm] = np.asarray(s, np.float64)
    for nm, s in S92.items(): vs['loc__' + nm] = s
    vs['loc__L-SHUF'] = shuf; vs['loc_elig'] = ds_v.elig; np.savez(ctx.P('val_scores.npz'), **vs)
    ctx.jdump(dict(train=dict(n_rows=int(S['fold_of'].shape[0]), counts=cnt_tr), val=dict(n_rows=int(ds_v.n), counts=cnt_va), val_is_pseudo=bool(a.dry), expected=EXPECT_ROWS), 't9_clf.json')
    dcols = models_c['dstar']['columns']; lcols = models_l['lstar_entry']['columns']; nl_ = chr(10)
    mc_txt = nl_.join([
        '# M1-b model kartı (IEEE14)', '',
        f'- Kart: `{CARD_REL}` (SHA {CARD_SHA}); A8 T1 (telemetri tutarlılığı) ve A9 D3 kararları geçerlidir.',
        f'- Kapsam: IEEE14 taban topoloji ve N-1 dalları, kappa_id = {ds_v.kappa_id}, alfa in [0,9; 1,2], tek kritik makine.',
        f"- Eğitim: {cnt_tr['n_total']} satır (S-a {cnt_tr['n_sa']}, S-b {cnt_tr['n_sb']}); doğrulama: {cnt_va['n_total']} satır.",
        f'- scikit-learn {sklearn.__version__}, numpy {np.__version__}.',
        f"- D*: {models_c['dstar_arm']} (config {S['arm_best'][S['dstar_arm']]['index']}, tohum {MODEL_SEEDS[0]}); görünüm {DET_ARMS[models_c['dstar_arm']][1]}; topology_id girdisi: {'evet' if DET_ARMS[models_c['dstar_arm']][1] == 'V-full' else 'HAYIR (A-M1-9: kullanıcıya bildirilir)'}.",
        f"- L*: {models_l['lstar']}; kural/c_L: {ops[models_l['lstar']]} (thresholds_op.json localizer.ops).",
        f"- H7a: {rep['h7a']['primary_C3_sp1']['verdict']}; H7b (D*): {rep['h7b']['D*']['verdict']}; H7c: {rep['h7c']['verdict']}.",
        '- MLP: yalnız iç-eğitim kısmıyla (~%90) eğitildi; float32.', f"- Bayraklar: {rep['flags']}",
        f"- Model dosyası SHA'ları: model_clf {shas['model_clf.joblib']}, model_loc {shas['model_loc.joblib']}.",
        "- Uyarılar: seçim eğitim CV'sinde; eşik, c_L ve K doğrulamada; doğrulama 18 gruplu; sonuçlar tek kritik makineli IEEE14 kapsamındadır; bir ailedeki sonuç diğerine taşınmaz.",
        '', '## Girdi listesi', '',
        f"Görünümler (tam liste feature_manifest.json): V-mask {len(V_names_mask)}, V-res {V_n_res}, V-z 92, V-full {V_n_full0} + topo_onehot.", '',
        f'### D* ({models_c["dstar_arm"]}) girdi sütunları ({len(dcols)})', '', ', '.join(f'`{c}`' for c in dcols), '',
        f'### L* ({models_l["lstar"]}) girdi sütunları ({len(lcols)})', '', ', '.join(f'`{c}`' for c in lcols), ''])
    open(ctx.P('model_card.md'), 'w', encoding='utf-8').write(mc_txt)
    shas_all = {nm: file_sha(ctx.P(nm)) for nm in sorted(os.listdir(ctx.out)) if nm not in ('manifest.json', 'access_log.jsonl', 'run_log.jsonl')}
    manifest = dict(card=dict(path=CARD_REL, sha256=CARD_SHA), code={f: file_sha(os.path.join(HERE, f)) for f in CODE_FILES if os.path.exists(os.path.join(HERE, f))}, adim0=ainfo, pip_freeze_sha256=bytes_sha(pip_freeze().encode()),
                    versions=dict(python=platform.python_version(), sklearn=sklearn.__version__, numpy=np.__version__, scipy=__import__('scipy').__version__, joblib=joblib.__version__),
                    seeds=dict(search=SEED_SEARCH, cv=SEED_CV, bootstrap=SEED_BOOT, k_shuf=SEED_KSHUF, l_shuf=SEED_LSHUF, hp=SEED_HPS, subsample=SEED_SUB, model_seeds=MODEL_SEEDS[:a.n_seeds]),
                    settings=dict(n_cfg=a.n_cfg, n_seeds=a.n_seeds, boot=a.boot, dry=a.dry, dry_train=grp_tr if a.dry else None, dry_val=grp_va if a.dry else None),
                    data=dict(train_groups=grp_tr, val_groups=grp_va, locks={k: LOCKS[k][1] for k in LOCKS}, authority_splits=AUTH_SPLITS), outputs=shas_all,
                    wall_clock_s=round(time.time() - t_all, 1), peak_memory_bytes=peak_mem_bytes(), peak_memory_after_train_bytes=peak_train, dry=a.dry)
    ctx.jdump(manifest, 'manifest.json')
    ctx.runlog('done'); lg(f'tamam: {ctx.out}'); return 0

if __name__ == '__main__':
    sys.exit(main())
