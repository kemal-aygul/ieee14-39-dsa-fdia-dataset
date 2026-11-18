# M1-b yerelleştirici (kart §6.2, §6.3 madde 3, §7.6, §7.3 madde 8-9): L-LNR, L-RES-GB, L-MULTI, L-REGION, L-PRIOR, L-SHUF; S_loc seçimi; c_L/kural seçimi; H7c; yerelleştirme raporu.
# Bu modül ÇALIŞTIRILMAZ; m1b_clf.py sürücüsü içe aktarır. Doğrulama verisi bu modülde yalnız `loc_evaluate` (sürücü doğrulama aşamasında çağırır) içinde puanlanır.
import os, sys, time, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import m1b_common as MC
from m1b_common import (B, ci_of, make_entry, design, design_columns, fit_hgb, fit_mlp_es, mlp_forward, chan_rows, subsample_search_rows, LocEngine, topk_stats, prf_boot, mask_rep,
                        h7c_decide, RULES, RULE_K, C_L_GRID_N, SEED_SEARCH, SEED_KSHUF, SEED_LSHUF, MODEL_SEEDS, N_FOLD, N_CFG, simplicity_key, average_precision_score, StopRun, ConsistencyErr)

M_WLS = 82

# ---------------------------------------------------------------- L-PRIOR, L-REGION
def l_prior_freq(ds):
    """§6.2 L-PRIOR: eğitim saldırılı kayıtlarında (c_A = 1; L-RES-GB/L-SHUF ile aynı küme) kanalın y_channel sıklığı = (y_channel_i = 1 olan kayıt sayısı) / (kanalın uygun olduğu kayıt sayısı)."""
    atk = ds.c_A == 1; num = ds.y_channel[atk].sum(0).astype(np.float64); den = ds.elig[atk].sum(0).astype(np.float64)
    return np.divide(num, den, out=np.zeros_like(num), where=den > 0)

def region_channels(env):
    """L-REGION (A-b3): sabit kanal kümesi = constants.json G1_CHANNELS."""
    return list(env.G1)

# ---------------------------------------------------------------- eğitim kanal satırları
def loc_train_prep(ds, Rc, fold_of, pm):
    """Yerelleştirme eğitim satırları: dedektör satır kümesi ∩ c_A=1 kayıtlarının uygun kanalları (kayıt-büyük, kanal artan). S_loc satırları: çekirdek ∧ stealth_pass=1 kayıtların uygun WLS kanalları."""
    atk = np.where(ds.c_A == 1)[0]
    X, rec, chan, y = chan_rows(Rc, atk, ds.y_channel)
    core_sp1 = pm['core_sp1']; sS = np.where(core_sp1[rec] & (chan < M_WLS))[0]
    return dict(X=X, rec=rec, chan=chan, y=y, atk=atk, rec_fold=fold_of[rec], S_rows=sS, core_sp1=core_sp1)

def search_subsample(prep, ds):
    """§10: kayıt başına bütün pozitifler ve en çok 30 negatif (default_rng(20261118), artan record_id sırası). Döner bool (satırlar)."""
    return subsample_search_rows(np.asarray(ds.record_id), prep['rec'], prep['chan'], prep['y'])

# ---------------------------------------------------------------- CV: L-RES-GB ve L-MULTI (S_loc)
def ap_or_none(y, s):
    y = np.asarray(y)
    return float(average_precision_score(y, s)) if len(y) and y.any() else None

def cv_loc_gb(prep, ds, folds_rec, cfgs, ctx, trial_write, tlog=None, cfg_ids=None):
    """§6.2/§6.3: kanal düzeyi ikili HGB (ağırlıksız); arama eğitimi alt örneklenmiş satırlarda, OOF tahmin doğal dağılımda (yalnız S_loc satırları). Döner OOF float32 (n_cfg, nS), per-fold AP."""
    rf = prep['rec_fold']; sub = search_subsample(prep, ds); S_rows = prep['S_rows']; fS = rf[S_rows]
    cfg_ids = list(range(len(cfgs))) if cfg_ids is None else cfg_ids
    oof = np.full((len(cfgs), len(S_rows)), np.nan, np.float32); ap = [[None] * N_FOLD for _ in cfgs]
    for k in range(N_FOLD):
        tr = np.where(sub & (rf != k))[0]; te_pos = np.where(fS == k)[0]; Xte = prep['X'][S_rows[te_pos]]; yte = prep['y'][S_rows[te_pos]]
        for ci, cfg in zip(cfg_ids, cfgs):
            t0 = time.time(); clf, info = fit_hgb(prep['X'][tr], prep['y'][tr], cfg, SEED_SEARCH, balanced=False); dt = time.time() - t0
            s = np.asarray(clf.decision_function(Xte)).astype(np.float32); oof[ci, te_pos] = s; ap[ci][k] = ap_or_none(yte, s)
            trial_write(dict(stage='cv_search', arm='L-RES-GB', view='channel-features', config_index=ci, config=cfg, seed=SEED_SEARCH, fold=k, n_train=int(len(tr)), n_test=int(len(te_pos)),
                             fit_seconds=round(dt, 3), converged=True, n_iter=info['n_iter'], ap_fold=ap[ci][k]))
            if tlog is not None: tlog('L-RES-GB', dt, len(tr), cfg)
            ctx.check('cv L-RES-GB')
    return dict(oof=oof, ap=ap, n_search_rows=int(sub.sum()), n_all_rows=int(len(sub)), n_pos_search=int(prep['y'][sub].sum()))

def cv_loc_mlp(prep, ds, V, cfgs, ctx, trial_write, tlog=None, cfg_ids=None):
    """L-MULTI: çok etiketli MLP (92 çıkış; V-full; ağırlıksız); eğitim saldırılı kayıtlar (kat eğitim kısmı); OOF yalnız çekirdek ∧ sp=1 test kayıtları; S_loc satırları skorları 92 çıkıştan alınır."""
    rf = prep['rec_fold']; S_rows = prep['S_rows']; fS = rf[S_rows]; atk = prep['atk']; cvg = ds.cvgroup
    rec_fold_atk = np.empty(len(ds.record_id), np.int64); rec_fold_atk[:] = -1
    rec_fold_atk[prep['rec']] = rf                                   # kayıt → kat (satırlardan); saldırılı kayıtlar için
    cfg_ids = list(range(len(cfgs))) if cfg_ids is None else cfg_ids
    oof = np.full((len(cfgs), len(S_rows)), np.nan, np.float32); ap = [[None] * N_FOLD for _ in cfgs]; infos = [[None] * N_FOLD for _ in cfgs]
    for k in range(N_FOLD):
        tr_rec = atk[rec_fold_atk[atk] != k]; te_rec = np.where(prep['core_sp1'] & (rec_fold_atk == k))[0]
        Xtr, Xte, di = design(V, 'V-full', tr_rec, te_rec, scale=True); Ytr = ds.y_channel[tr_rec].astype(np.int64)
        te_pos = np.where(fS == k)[0]; pos_in_te = {int(r): i for i, r in enumerate(te_rec)}
        ridx = np.array([pos_in_te[int(r)] for r in prep['rec'][S_rows[te_pos]]], np.int64); cidx = prep['chan'][S_rows[te_pos]].astype(np.int64); yte = prep['y'][S_rows[te_pos]]
        for ci, cfg in zip(cfg_ids, cfgs):
            t0 = time.time(); clf, info = fit_mlp_es(Xtr, Ytr, cvg[tr_rec], cfg, SEED_SEARCH, balanced=False, multilabel=True); dt = time.time() - t0
            lg = mlp_forward(clf.coefs_, clf.intercepts_, np.ascontiguousarray(Xte, np.float32)); s = lg[ridx, cidx].astype(np.float32); oof[ci, te_pos] = s; ap[ci][k] = ap_or_none(yte, s); infos[ci][k] = info
            trial_write(dict(stage='cv_search', arm='L-MULTI', view='V-full', config_index=ci, config=cfg, seed=SEED_SEARCH, fold=k, n_train=int(len(tr_rec)), n_test=int(len(te_rec)),
                             fit_seconds=round(dt, 3), converged=bool(info['converged']), n_iter=info['n_epochs_run'], ap_fold=ap[ci][k], mlp=info))
            if tlog is not None: tlog('L-MULTI', dt, len(tr_rec), cfg, info['n_epochs_run'])
            ctx.check('cv L-MULTI')
        del Xtr, Xte
    return dict(oof=oof, ap=ap, infos=infos)

def s_loc_table(arm, cfgs, cv, y_S):
    """S_loc(konfig) = 3 katın birleştirilmiş OOF skorlarında (float32) TEK `average_precision_score(y_S, oof[konfig])` (kart §6.3 madde 3: havuzlu OOF PR-AUC; S_loc satırları = çekirdek ∧ sp=1 kayıtların
    uygun WLS kanalları). ap_by_fold yalnız betimleyicidir (seçime girmez). Sıra: yüksek S_loc, basit (sözlüksel), küçük indeks. y_S: S_loc satırlarının etiketi."""
    rows = []
    for ci, cfg in enumerate(cfgs):
        v = [x for x in cv['ap'][ci] if x is not None]
        rows.append(dict(index=ci, config=cfg, s_loc=ap_or_none(y_S, cv['oof'][ci]), ap_by_fold=cv['ap'][ci], n_folds_skipped=N_FOLD - len(v)))
    return rows

def pick_best_loc_config(arm, kind, rows):
    key = lambda r: (-(-np.inf if r['s_loc'] is None else r['s_loc']), simplicity_key(kind, r['config']), r['index'])
    return sorted(rows, key=key)[0]

def pick_Lstar(best):
    """best: {'L-RES-GB': satır, 'L-MULTI': satır}; sıra: yüksek S_loc, L-RES-GB < L-MULTI, küçük indeks."""
    key = lambda a: (-(-np.inf if best[a]['s_loc'] is None else best[a]['s_loc']), MC.LOC_CANDIDATES.index(a), best[a]['index'])
    return sorted(best, key=key)[0]

# ---------------------------------------------------------------- son uydurma ve karıştırılmış etiket kolu
def fit_loc_gb_final(prep, cfg, seed, y=None):
    """Seçilen konfigürasyon, bütün eğitim kanal satırlarıyla (alt örnekleme yok), ağırlıksız."""
    return fit_hgb(prep['X'], prep['y'] if y is None else y, cfg, seed, balanced=False)

def fit_loc_mlp_final(prep, ds, V, cfg, seed):
    atk = prep['atk']; Xtr, _, di = design(V, 'V-full', atk, None, scale=True)
    clf, info = fit_mlp_es(Xtr, ds.y_channel[atk].astype(np.int64), ds.cvgroup[atk], cfg, seed, balanced=False, multilabel=True)
    return clf, info, di

def lshuf_labels(prep, ds, seed=SEED_LSHUF):
    """§6.2 L-SHUF: eğitim grupları artan group_id sırasında; her gruba bir `rng.permutation(n_g)`; grubun saldırılı kayıtlarının y_channel vektörleri kayıtlar arasında karıştırılır
    (kayıt sırası: dedektör satır kümesi sırası). Satır etiketi = karışık vektörün (kayıt, kanal) elemanı (uygun olmayan kanaldaki pozitifler eğitime girmez)."""
    rng = np.random.default_rng(seed); atk = prep['atk']; gid = ds.group_id[atk]; Y = ds.y_channel[atk].copy(); Yp = Y.copy()
    for g in np.unique(gid):
        rows = np.where(gid == g)[0]; perm = rng.permutation(len(rows)); Yp[rows] = Y[rows][perm]
    pos = {int(r): i for i, r in enumerate(atk)}; ri = np.array([pos[int(r)] for r in prep['rec']], np.int64)
    return Yp[ri, prep['chan'].astype(np.int64)]

# ---------------------------------------------------------------- 92 boyutlu puanlar (doğrulama ya da herhangi bir DS)
def score92(Rc, n, est, kind, X_for_mlp=None, chunk=400000):
    """Bütün uygun kanallar için 92 boyutlu skor (uygun olmayan kanal 0). kind 'gb': kanal satırı özellikleri, est.decision_function; 'mlp': (n, 92) logit (X_for_mlp: ölçeklenmiş V-full)."""
    S = np.zeros((n, 92), np.float32)
    if kind == 'gb':
        X, rec, chan, _ = chan_rows(Rc, np.arange(n))
        for a in range(0, len(rec), chunk): S[rec[a:a + chunk], chan[a:a + chunk]] = np.asarray(est.decision_function(X[a:a + chunk])).astype(np.float32)
    else:
        lg = mlp_forward(est.coefs_, est.intercepts_, np.ascontiguousarray(X_for_mlp, np.float32)).astype(np.float32); S[:] = np.where(Rc['elig'], lg, 0.0)
    return S

def score_lnr(Rc): return np.where(Rc['elig'], Rc['a92'], 0.0).astype(np.float32)
def score_prior(Rc, freq): return (np.where(Rc['elig'], freq[None, :], 0.0)).astype(np.float32)

# ---------------------------------------------------------------- doğrulama: c_L/kural seçimi, H7c, rapor
def _grid(S, E, sel_mask):
    v = S[sel_mask][:, :M_WLS][E[sel_mask][:, :M_WLS]]
    return np.quantile(v, np.linspace(0.0, 1.0, C_L_GRID_N)) if len(v) else np.zeros(C_L_GRID_N)

def select_ops(S92, E92, Y92, gidx, G, W, sel_mask, dec_mask):
    """Bir kol için: ızgara (tam seçim havuzu), grup düzeyi istatistikler, nokta ve bootstrap seçimleri."""
    grid = _grid(S92, E92, sel_mask); eng = LocEngine(grid, G, W)
    S = S92[:, :M_WLS].astype(np.float64); E = E92[:, :M_WLS]; Y = Y92[:, :M_WLS]
    sp = eng.stats(S, E, Y, gidx, sel_mask); dp = eng.stats(S, E, Y, gidx, dec_mask); ev = eng.select_and_eval(sp, dp)
    pt = ev['pt']; r, t = int(pt['rule'][0]), int(pt['t'][0])
    return dict(grid=grid, eng=eng, ev=ev, rule_idx=r, rule=RULES[r], c_L=float(grid[t]), t_index=t, sel_f1=float(pt['sel_f1'][0]),
                dec=dict(f1=float(pt['f1'][0]), precision=float(pt['prec'][0]), recall=float(pt['rec'][0])))

def _per_group(a, g, G): return np.bincount(g, weights=np.asarray(a, np.float64), minlength=G)

def op_metrics(S92, E92, Y92, rule_idx, c_L, rec_mask, gidx, G, W):
    """Sabit (kural, c_L) ile operasyonel mask_rep metrikleri (seçim yeniden yapılmaz; aralık yalnız örnekleme belirsizliği). WLS, telemetri ve toplam ayrı."""
    idx = np.where(rec_mask)[0]
    if len(idx) == 0: return dict(n_records=0, undefined=True)
    mr = mask_rep(S92[idx], E92[idx], rule_idx, c_L); E = E92[idx]; Y = Y92[idx] & E; g = gidx[idx]; out = dict(n_records=int(len(idx)), n_groups=int(len(set(g.tolist()))))
    for nm, sl in (('wls', slice(0, M_WLS)), ('tel', slice(M_WLS, 92)), ('all', slice(0, 92))):
        m, e, y = mr[:, sl], E[:, sl], Y[:, sl]; TP = _per_group((m & y).sum(1), g, G); FP = _per_group((m & ~y).sum(1), g, G); P = _per_group(y.sum(1), g, G); NN = _per_group((e & ~y).sum(1), g, G)
        tp, fp, p, nn = TP.sum(), FP.sum(), P.sum(), NN.sum()
        prec_b, rec_b, f1_b = prf_boot(TP, FP, P, W.astype(np.float64))
        d = dict(n_attacked_channels=int(p), n_selected=int(tp + fp), tp=int(tp), fp=int(fp), fn=int(p - tp), precision=None if tp + fp == 0 else float(tp / (tp + fp)),
                 recall=None if p == 0 else float(tp / p), f1=None if p == 0 else float(2 * tp / (2 * tp + fp + (p - tp)) if (2 * tp + fp + (p - tp)) > 0 else 0.0),
                 clean_channel_false_selection_rate=None if nn == 0 else float(fp / nn), missed_attacked_channel_fraction=None if p == 0 else float((p - tp) / p),
                 precision_ci=ci_of(prec_b), recall_ci=ci_of(rec_b), f1_ci=ci_of(f1_b))
        out[nm] = d
    return out

def bus_level(S92, E92, ds, env, rec_mask, gidx, G, W):
    """§7.3 madde 9: bara skoru = o baranın kanallarının (uygun, WLS+telemetri) skorlarının en büyüğü; REF dışı 13 bara; top-1/top-3 isabeti; yalnız bus_label_defined ∧ y_target dolu kayıtlar."""
    meta = MC.channel_meta_arrays(env); C = env.C; NB = C['NB']; NONREF = C['NONREF']
    idx = np.where(rec_mask & ds.bus_label_defined & ds.y_target.any(1))[0]; n_def = int(len(idx)); n_empty = int((rec_mask & ds.bus_label_defined & ~ds.y_target.any(1)).sum())
    if n_def == 0: return dict(n_records=0, n_excluded_empty_y_target=n_empty, undefined=True)
    bs = np.full((len(idx), NB), -np.inf); Ei = E92[idx]; Si = S92[idx].astype(np.float64)
    for c in range(92):
        v = np.where(Ei[:, c], Si[:, c], -np.inf)
        for b in meta['buses'][c]: bs[:, b] = np.maximum(bs[:, b], v)
    bs = bs[:, NONREF]; order = np.argsort(-bs, axis=1, kind='stable'); yt = ds.y_target[idx][:, NONREF]
    top1 = np.take_along_axis(yt, order[:, :1], 1).any(1); top3 = np.take_along_axis(yt, order[:, :3], 1).any(1); g = gidx[idx]; out = dict(n_records=n_def, n_excluded_empty_y_target=n_empty)
    for nm, v in (('top1', top1), ('top3', top3)):
        num = _per_group(v, g, G); den = _per_group(np.ones(len(g)), g, G); b = (W @ num) / np.where(W @ den > 0, W @ den, np.nan)
        out[nm] = dict(value=float(v.mean()), **ci_of(b))
    return out

def loc_evaluate(ds, pm, env, S92, E92, Y92, gidx, G, W, Lstar, dflag, shuf_S92=None, region=None):
    """Doğrulama yerelleştirme değerlendirmesi (§7.3 madde 8-9, §7.6). ds: doğrulama DS; S92: {kol: (n, 92) float32}; E92 uygun; Y92 y_channel; dflag: D*'ın %5 noktasında işaretlediği kayıtlar.
    Döner (rapor sözlüğü, ops sözlüğü). Havuz: c_A=1 ∧ aile ∈ çekirdek (stealth_pass herhangi; yalnız uygun WLS); karar popülasyonu: havuz ∧ stealth_pass=1."""
    atk = (ds.c_A == 1); pool = atk & pm['core']; dec = pool & pm['sp1']; arms = list(S92.keys()); rep = dict(); ops = {}
    n_pos_dec = int((Y92[dec][:, :M_WLS] & E92[dec][:, :M_WLS]).sum()); n_pos_pool = int((Y92[pool][:, :M_WLS] & E92[pool][:, :M_WLS]).sum())
    rep['populations'] = dict(selection_pool_records=int(pool.sum()), selection_pool_attacked_wls_channels=n_pos_pool, decision_records=int(dec.sum()), decision_attacked_wls_channels=n_pos_dec,
                              n_groups_pool=int(len(set(gidx[pool].tolist()))), n_groups_decision=int(len(set(gidx[dec].tolist()))),
                              note='karar popülasyonu seçim havuzunun alt kümesidir (iki taraf için aynı iyimserlik); C2-R doğrulamada küçüktür')
    sel = {a: select_ops(S92[a], E92, Y92, gidx, G, W, pool, dec) for a in arms}
    # H7c: L* − L-LNR
    st, ln = sel[Lstar], sel['L-LNR']; b, p = st['ev']['bt'], ln['ev']['bt']; pt_s, pt_l = st['ev']['pt'], ln['ev']['pt']
    h7c = h7c_decide(float(pt_s['f1'][0] - pt_l['f1'][0]), b['f1'] - p['f1'], b['prec'] - p['prec'], b['rec'] - p['rec'], n_pos_dec)
    h7c.update(lstar=Lstar, lstar_point=st['dec'], llnr_point=ln['dec'], selected_ops=dict(lstar=dict(rule=st['rule'], c_L=st['c_L']), llnr=dict(rule=ln['rule'], c_L=ln['c_L'])),
               undefined_rule='uygun WLS kanalları; karar popülasyonu; ızgara sabit, (kural, c_L) her örneklemde yeniden seçilir')
    rep['h7c'] = h7c
    pr = sel['L-PRIOR']; pr_b = pr['ev']['bt']
    rep['delta_f1_vs_prior'] = dict(point=float(pt_s['f1'][0] - pr['ev']['pt']['f1'][0]), **ci_of(b['f1'] - pr_b['f1']), note='betimleyici; kapıya girmez')
    # kol başına seçim ve karar popülasyonu ölçüleri
    rep['arms'] = {}
    for a in arms:
        s = sel[a]; rep['arms'][a] = dict(rule=s['rule'], K=RULE_K[s['rule_idx']], c_L=s['c_L'], selection_pool_f1=s['sel_f1'], decision_pop=s['dec'],
                                          decision_f1_ci=ci_of(s['ev']['bt']['f1']), decision_precision_ci=ci_of(s['ev']['bt']['prec']), decision_recall_ci=ci_of(s['ev']['bt']['rec']),
                                          boot_rule_counts={RULES[i]: int((s['ev']['bt']['rule'] == i).sum()) for i in range(4)})
        ops[a] = dict(rule=s['rule'], rule_idx=s['rule_idx'], K=RULE_K[s['rule_idx']], c_L=s['c_L'], grid_index=s['t_index'])
    # eşleşmiş ikincil: top-K kesinlik/duyarlılık (kapıya girmez)
    sec = {}
    for K in (3, 5, 8):
        d = {}
        for a in (Lstar, 'L-LNR'):
            TP, FP, P = topk_stats(S92[a][:, :M_WLS].astype(np.float64), E92[:, :M_WLS], Y92[:, :M_WLS], gidx, G, dec, K); d[a] = (TP, FP, P)
            pr_, rc_, f_ = prf_boot(TP, FP, P, np.ones((1, G))); sec.setdefault(str(K), {})[a] = dict(precision_at_K=float(pr_[0]), recall_at_K=float(rc_[0]))
        pa, ra, _ = prf_boot(*d[Lstar], W.astype(np.float64)); pb, rb, _ = prf_boot(*d['L-LNR'], W.astype(np.float64))
        sec[str(K)]['delta_precision'] = ci_of(pa - pb); sec[str(K)]['delta_recall'] = ci_of(ra - rb)
    rep['top_k_paired_secondary'] = sec
    # PR-AUC, prevalans (karar popülasyonu, uygun WLS)
    m_ = dec[:, None] & E92[:, :M_WLS]; yv = Y92[:, :M_WLS][m_]; rep['pr_auc_decision_pop'] = {'prevalence': float(yv.mean()) if len(yv) else None, 'n_channel_rows': int(len(yv))}
    for a in arms: rep['pr_auc_decision_pop'][a] = ap_or_none(yv, S92[a][:, :M_WLS][m_])
    if shuf_S92 is not None:
        rep['pr_auc_decision_pop']['L-SHUF'] = ap_or_none(yv, shuf_S92[:, :M_WLS][m_]); d = rep['pr_auc_decision_pop']['L-SHUF'] - rep['pr_auc_decision_pop']['L-PRIOR']
        rep['l_shuf_flag'] = dict(delta_pr_auc_vs_prior=d, flag=bool(d > 0.05), rule='L-SHUF PR-AUC − L-PRIOR PR-AUC > 0,05 ise bulgu (bayraklanır, durdurmaz; H7 iddiası kullanıcı karar verene kadar yapılmaz)')
    # L-REGION
    if region is not None:
        Rg = np.zeros(92, bool); Rg[region] = True; Sreg = np.where(Rg[None, :], 1.0, -1.0).astype(np.float32)
        rm = E92 & Rg[None, :]; out = {}
        for nm, mk in (('primary_c_A1', atk), ('decision_pop', dec), ('core_pool', pool)):
            idx = np.where(mk)[0]; g = gidx[idx]; m = rm[idx]; y = Y92[idx] & E92[idx]
            for sub_nm, sl in (('wls', slice(0, M_WLS)), ('tel', slice(M_WLS, 92)), ('all', slice(0, 92))):
                TP = _per_group((m[:, sl] & y[:, sl]).sum(1), g, G); FP = _per_group((m[:, sl] & ~y[:, sl]).sum(1), g, G); P = _per_group(y[:, sl].sum(1), g, G)
                pr_, rc_, f_ = prf_boot(TP, FP, P, W.astype(np.float64)); tp, fp, p = TP.sum(), FP.sum(), P.sum()
                out.setdefault(nm, {})[sub_nm] = dict(precision=None if tp + fp == 0 else float(tp / (tp + fp)), recall=None if p == 0 else float(tp / p),
                                                      f1=None if p == 0 else float(2 * tp / (2 * tp + fp + p - tp)), precision_ci=ci_of(pr_), recall_ci=ci_of(rc_), f1_ci=ci_of(f_),
                                                      mean_region_size=float(m[:, sl].sum(1).mean()) if len(idx) else None)
        rep['l_region'] = dict(channels=list(map(int, region)), by_population=out, note='tanısal yedek; eşik ve seçim yok')
    # yerelleştirme raporu (madde 8): iki protokol × katman × kol (L*, L-LNR; ayrıca öteki adaylar)
    L = {}
    fam = ds.family; layers = {'all_attacked': atk}
    for f in MC.FAMS_CSTAR + ('D3',): layers['fam:' + f] = atk & (fam == f)
    layers['decision_pop'] = dec
    g1 = np.zeros(92, bool); g1[env.G1] = True; touch = (Y92 & g1[None, :]).any(1)
    layers['decision_pop&G1_touch'] = dec & touch; layers['decision_pop&G1_no_touch'] = dec & ~touch
    for prot, extra in (('primary_c_A1', np.ones(ds.n, bool)), ('chain_Dstar_flagged_5pct', dflag)):
        P_ = {}
        for a in (Lstar, 'L-LNR') + tuple(x for x in arms if x not in (Lstar, 'L-LNR')):
            o = ops[a]; P_[a] = {ln: op_metrics(S92[a], E92, Y92, o['rule_idx'], o['c_L'], lm & extra, gidx, G, W) for ln, lm in layers.items()}
        L[prot] = P_
    rep['localization_report'] = dict(layers=L, note='(kural, c_L) tam doğrulama seçim havuzundan nokta seçimi (sabit); aralıklar yalnız örnekleme; "kalan etki" (kaçırılan kanalların a/σ etkisi) kâhin alanı `a` açılmadığı için hesaplanmadı: kaçırılan kanal oranı yazıldı')
    # temiz kanal zararı: D*'ın işaretlediği temiz ve D1/D2 kayıtları
    harm = {}
    for nm, mk in (('clean', pm['clean']), ('D1', pm['d1']), ('D2', pm['d2'])):
        sel_r = np.where(mk & dflag)[0]; d = dict(n_records_flagged=int(len(sel_r)), n_records_all=int(mk.sum()))
        for a in (Lstar, 'L-LNR'):
            o = ops[a]
            if len(sel_r):
                mr = mask_rep(S92[a][sel_r], E92[sel_r], o['rule_idx'], o['c_L']); cnt = mr.sum(1); d[a] = dict(mean_selected_channels=float(cnt.mean()), max_selected_channels=int(cnt.max()), nonempty_mask_fraction=float((cnt > 0).mean()),
                                                                                                             mean_selected_wls=float(mr[:, :M_WLS].sum(1).mean()), mean_selected_tel=float(mr[:, M_WLS:].sum(1).mean()))
            else: d[a] = dict(undefined=True)
        harm[nm] = d
    rep['clean_channel_harm'] = harm
    # bara düzeyi ikincil (madde 9)
    rep['bus_level_secondary'] = {a: {ln: bus_level(S92[a], E92, ds, env, lm, gidx, G, W) for ln, lm in (('all_attacked', atk), ('decision_pop', dec), ('core_pool', pool))} for a in arms}
    # telemetri duyarlılığı (L*): seçilen kural ve c_L ile
    return rep, ops
