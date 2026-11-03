# M1-a bağımsız denetçisi (koşu kartı §13). m1a_* modüllerini İÇE AKTARMAZ; yalnız numpy/scipy/sklearn/joblib.
#   python audit_m1a.py --run <koşu klasörü> [--dry]   → <run>/audit.json; geçişte çıkış kodu 0
# Denetim: access_log'da test/cal kayıt dosyası yok; etiket dosyaları için yalnız sayı; kayıt SHA'ları kilit eki Sa ile aynı; DSA kümesi sayıları;
# derived_h (bağımsız Ybus, ANDES gerekmez); dondurulmuş modeli yükleyip değerlendirme tahminlerini, BA/FS/H5 ve t bandını yeniden hesaplama;
# B-P1 eşiğini eğitimden yeniden bulma; kat dışı eşiği yeniden üretme; hp_trials sayıları.
# --dry: kayıtlar yalnız eğitim grupları; "doğrulama" = eğitim içi GroupKFold(5) ilk katı (m1a_dsa.py --dry ile aynı kural). val dosyaları açılmaz.
import os, sys, json, hashlib, warnings, numpy as np
import joblib, sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.metrics import roc_auc_score
warnings.filterwarnings('ignore')

ROOT = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.normpath(os.path.join(ROOT, '..')); RUNS = os.path.join(PROJ, 'runs'); ON = os.path.join(PROJ, 'on_kayit')
SA = os.path.join(RUNS, 'static_a_0411896d')
CARD_SHA = '52d96aac7e674ce3c1c4365a7cea9b870f858043af09aed5a3a71bd35b56b3a7'
TOL = 1e-9

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p):
    with open(p, encoding='utf-8') as f: return json.load(f)

# ---------------------------------------------------------------- bağımsız ağ modeli: Ybus (constants.json'dan), h'nin gen_core.h ile aynı kuralları
def ybus_injections(C, xhat):
    """x̂ (n×27) → (P, Q) (n×14). Karmaşık Ybus: MATPOWER biçimi (tap = TAP·e^{jφ}); şönt Y = G + jB. gen_core.h kullanılmaz."""
    nb = int(C['NB']); ref = int(C['REF']); F = np.array(C['F']); T = np.array(C['T'])
    ys = np.array(C['GHK']) + 1j * np.array(C['BHK']); bc2 = np.array(C['BH']); tap = np.array(C['TAP']) * np.exp(1j * np.array(C['PHI']))
    Ytt = ys + 1j * bc2; Yff = Ytt / (tap * np.conj(tap)); Yft = -ys / np.conj(tap); Ytf = -ys / tap
    Y = np.zeros((nb, nb), complex)
    for k in range(len(F)):
        Y[F[k], F[k]] += Yff[k]; Y[F[k], T[k]] += Yft[k]; Y[T[k], F[k]] += Ytf[k]; Y[T[k], T[k]] += Ytt[k]
    for b, g_, s_ in zip(C['SH_BUS'], C['SH_G'], C['SH_B']): Y[b, b] += g_ + 1j * s_
    th = np.insert(xhat[:, :nb - 1], ref, 0.0, axis=1); V = xhat[:, nb - 1:]
    Vc = V * np.exp(1j * th); S = Vc * np.conj(Vc @ Y.T)
    return S.real, S.imag

# ---------------------------------------------------------------- bağımsız yükleme
def load_all(run, dry):
    C = jl(os.path.join(SA, 'constants.json')); gs = {int(k): v for k, v in C['group_splits'].items()}; band = {int(k): int(v) for k, v in C['group_band'].items()}
    allowed = {'train'} if dry else {'train', 'val'}
    locked = jl(os.path.join(ON, 'analiz_kumesi_kilidi_ieee14_ek_Sa.json'))['static_a_files']
    labels = {}; n_drop = 0
    for p in (os.path.join(RUNS, 'full_v1', 'labels.json'), os.path.join(RUNS, 'full_v1_ext_1342feda', 'labels.json')):
        for op, e in jl(p).items():
            if e['split'] in allowed: labels[op] = (int(e['y_star']), int(e['y_star_200']), bool(e['near_flag']), int(e['G']))
            else: n_drop += 1
    rows = dict(rid=[], op=[], gid=[], sp=[], pidx=[], x=[], tel=[]); bad_sha = []
    for gid in sorted(k for k in gs if gs[k] in allowed):
        fn = f'records_g{gid}.npz'; p = os.path.join(SA, fn)
        if sha(p) != locked[fn]: bad_sha.append(fn)
        d = np.load(p, allow_pickle=False)
        keep = (d['c_A'] == 0) & (d['dos'] == 0) & (d['se_code'] == 'ok') & (d['pidx'] <= 4)
        z = d['z']
        rows['rid'] += d['record_id'][keep].tolist(); rows['op'] += d['op_id'][keep].tolist(); rows['gid'] += d['group_id'][keep].tolist()
        rows['sp'] += d['split'][keep].tolist(); rows['pidx'] += d['pidx'][keep].tolist(); rows['x'].append(d['x_hat'][keep]); rows['tel'].append(z[keep][:, 82:92])
    R = {k: np.array(v) for k, v in rows.items() if k not in ('x', 'tel')}; R['x'] = np.concatenate(rows['x']); R['tel'] = np.concatenate(rows['tel'])
    R['y250'] = np.array([labels[o][0] for o in R['op']]); R['y200'] = np.array([labels[o][1] for o in R['op']])
    R['near'] = np.array([labels[o][2] for o in R['op']]); R['G'] = np.array([labels[o][3] for o in R['op']])
    R['band'] = np.array([band[int(g_)] for g_ in R['gid']])
    return C, gs, R, n_drop, bad_sha

# ---------------------------------------------------------------- bağımsız eşik/metrik/model kodları
def ba_fs_counts(y, safe):
    tp = int(np.sum((y == 1) & safe)); fn = int(np.sum((y == 1) & ~safe)); fs = int(np.sum((y == 0) & safe)); tn = int(np.sum((y == 0) & ~safe))
    return tp, fn, fs, tn

def ba_fs(y, safe):
    tp, fn, fs, tn = ba_fs_counts(y, safe); ns, nu = tp + fn, fs + tn
    return (0.5 * (tp / ns + tn / nu) if ns and nu else None), (fs / nu if nu else None)

def bp1_t_bruteforce(p1, y):
    """Farklı P̂_1 değerlerinin orta noktaları; P̂_1 ≥ t ⇒ güvensiz; BA en büyük; eşitlikte küçük t. searchsorted ile (m1a_dsa'dan bağımsız yöntem)."""
    u = np.unique(p1); mid = (u[:-1] + u[1:]) / 2
    s_sorted = np.sort(p1[y == 1]); u_sorted = np.sort(p1[y == 0]); ns, nu = len(s_sorted), len(u_sorted)
    tp = np.searchsorted(s_sorted, mid, side='left')            # P1 < t olan güvenli satırlar
    tn = nu - np.searchsorted(u_sorted, mid, side='left')       # P1 ≥ t olan güvensiz satırlar
    num = tp * nu + tn * ns; best = num.max()
    return float(mid[np.flatnonzero(num == best)[0]])           # t artan sırada: ilk eşit = en küçük t

def thr_bruteforce(p, y, fs_ref):
    """Kart §7.2: aday = ardışık farklı p'lerin orta noktaları; FS sayısı ≤ fs_ref; BA en büyük; eşitlikte küçük FS, sonra küçük eşik."""
    u = np.unique(p); mid = (u[:-1] + u[1:]) / 2; mid = np.where(mid > u[:-1], mid, u[1:])
    ps = np.sort(p[y == 1]); pu = np.sort(p[y == 0]); ns, nu = len(ps), len(pu)
    tp = ns - np.searchsorted(ps, mid, side='left'); fs = nu - np.searchsorted(pu, mid, side='left'); tn = nu - fs
    ok = np.flatnonzero(fs <= fs_ref)
    if ok.size == 0: return 0.5, 'kisit_saglanamadi_0.5'
    num = tp * nu + tn * ns; order = sorted(ok.tolist(), key=lambda i: (-int(num[i]), int(fs[i]), i))
    return float(mid[order[0]]), 'tamam'

def lg(y, p):
    p = np.clip(p, 1e-15, 1 - 1e-15); return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

def fit_model(arm, cfg, seed, X, y, g):
    """Kart §8 kurallarının bağımsız yeniden yazımı. Dönen: p_safe tahmin fonksiyonu."""
    if arm == 'M-GB':
        m = HistGradientBoostingClassifier(loss='log_loss', max_depth=cfg['max_depth'], max_iter=cfg['max_iter'], learning_rate=cfg['learning_rate'],
                                           min_samples_leaf=cfg['min_samples_leaf'], l2_regularization=cfg['l2_regularization'], max_leaf_nodes=None, max_bins=255,
                                           early_stopping=False, random_state=seed).fit(X, y)
        return lambda Z: m.predict_proba(Z)[:, 1]
    sc = StandardScaler().fit(X); Z = sc.transform(X)
    if arm == 'M-LR':
        m = LogisticRegression(C=cfg['C'], penalty='l2', solver='lbfgs', max_iter=5000, tol=1e-6).fit(Z, y)
        return lambda W: m.predict_proba(sc.transform(W))[:, 1]
    a, b = next(GroupShuffleSplit(n_splits=1, test_size=0.1, random_state=seed).split(Z, y, g))
    m = MLPClassifier(hidden_layer_sizes=tuple(cfg['hidden']), activation='relu', solver='adam', alpha=cfg['alpha'], batch_size=128, learning_rate_init=cfg['lr'],
                      shuffle=True, early_stopping=False, random_state=np.random.RandomState(seed))   # N1: tek RandomState nesnesi (her devirde yeniden karıştırma)
    best, bw, cnt = np.inf, None, 0
    for ep in range(300):
        if ep == 0: m.partial_fit(Z[a], y[a], classes=[0, 1])
        else: m.partial_fit(Z[a], y[a])
        ll = lg(y[b], m.predict_proba(Z[b])[:, 1])
        cnt = cnt + 1 if ll > best - 1e-4 else 0
        if ll < best: best = ll; bw = ([w.copy() for w in m.coefs_], [v.copy() for v in m.intercepts_])
        if cnt >= 20: break
    m.coefs_, m.intercepts_ = bw
    return lambda W: m.predict_proba(sc.transform(W))[:, 1]

def boot_rows(gva, bva, B=1000, seed=20261120):
    """Aynı çekim kuralı (kart §7.4; kart yorumu m1a_dsa.py'deki gibi), ama satır ağırlığı olarak: (B, n)."""
    ug = np.unique(gva); band_of = {int(u): int(bva[gva == u][0]) for u in ug}
    bands = sorted(set(band_of.values())); rng = np.random.default_rng(seed); W = np.zeros((B, len(gva)))
    for r in range(B):
        mult = {int(u): 0 for u in ug}
        for b in bands:
            members = [int(u) for u in ug if band_of[int(u)] == b]
            for c in rng.integers(0, len(members), len(members)): mult[members[c]] += 1
        W[r] = np.array([mult[int(x)] for x in gva])
    return W

def wstats(W, y, safe, mask):
    m = mask.astype(float)
    ns = W @ ((y == 1) * m); nu = W @ ((y == 0) * m); tp = W @ (((y == 1) & safe) * m); tn = W @ (((y == 0) & ~safe) * m); fs = W @ (((y == 0) & safe) * m)
    with np.errstate(divide='ignore', invalid='ignore'): ba = 0.5 * (tp / ns + tn / nu); f = fs / nu
    bad = (ns == 0) | (nu == 0); ba[bad] = np.nan; f[bad] = np.nan
    return ba, f

def h5(y, sm, sb, W, mask=None):
    mask = np.ones(len(y), bool) if mask is None else mask
    if not np.any((y == 0) & mask) or not np.any((y == 1) & mask): return dict(status='tanımsız', passed=False)
    bm, fm = ba_fs(y[mask], sm[mask]); bb, fb = ba_fs(y[mask], sb[mask])
    am, em = wstats(W, y, sm, mask); ab, eb = wstats(W, y, sb, mask)
    d = am - ab; d = d[np.isfinite(d)]
    lo = float(np.percentile(d, 2.5)) if d.size else None; dfs = fm - fb
    ok = bool(lo is not None and lo > 0 and dfs <= 0)
    return dict(status='geçti' if ok else 'geçmedi', delta_ba=bm - bb, delta_ba_lo=lo, delta_fs=dfs, passed=ok)

def draw_hp_audit():
    """kart §8'in bağımsız yeniden yazımı (SeedSequence([20261116, k]); 30 çekiliş; tablo sırası)."""
    sp = {}
    for arm, k in (('M-LR', 1), ('M-GB', 2), ('M-MLP', 3)):
        rng = np.random.default_rng(np.random.SeedSequence([20261116, k])); out = []
        for _ in range(30):
            if arm == 'M-LR': out.append(dict(C=float(10 ** rng.uniform(-3, 3))))
            elif arm == 'M-GB':
                d = int(rng.integers(2, 5)); it = int(rng.integers(50, 501)); lr = float(np.exp(rng.uniform(np.log(0.01), np.log(0.3))))
                msl = int([20, 50, 100][int(rng.integers(0, 3))]); l2 = float(10 ** rng.uniform(-4, 0))
                out.append(dict(max_depth=d, max_iter=it, learning_rate=lr, min_samples_leaf=msl, l2_regularization=l2))
            else:
                nl = int(rng.integers(1, 3)); hid = [int([16, 32, 64][int(rng.integers(0, 3))]) for _ in range(nl)]
                out.append(dict(hidden=hid, alpha=float(10 ** rng.uniform(-5, -1)), lr=float(10 ** rng.uniform(-4, -2))))
        sp[arm] = out
    return sp

def same_cfg(a, b):
    if a.keys() != b.keys(): return False
    for k in a:
        if isinstance(a[k], list):
            if a[k] != b[k]: return False
        elif abs(a[k] - b[k]) > 1e-12 * max(1.0, abs(a[k])): return False
    return True

def reselect(hpt, label):
    """hp_trials.jsonl'dan seçimi yeniden hesapla: q_B, kol başına konfig × tohum ortalaması; BA↓, log-kaybı↑, k↑ (kart §6)."""
    agg = {}
    for e in hpt:
        if e['label'] == label and e['view'] == 'q_B':
            agg.setdefault((e['arm'], e['k']), []).append((e['val']['ba'], e['val']['logloss']))
    rows = [(arm, k, float(np.mean([x[0] for x in v])), float(np.mean([x[1] for x in v]))) for (arm, k), v in agg.items()]
    best = {}
    for arm in ('M-LR', 'M-GB', 'M-MLP'):
        c = [r for r in rows if r[0] == arm]
        best[arm] = sorted(c, key=lambda r: (-round(r[2], 12), round(r[3], 12), r[1]))[0]
    order = ['M-LR', 'M-GB', 'M-MLP']
    win = sorted(best.values(), key=lambda r: (-round(r[2], 12), round(r[3], 12), order.index(r[0])))[0]
    return win[0], win[1]

# ---------------------------------------------------------------- denetim
def main():
    run = os.path.abspath(sys.argv[sys.argv.index('--run') + 1]); dry = '--dry' in sys.argv
    A = {}; P = lambda n: os.path.join(run, n); mine = draw_hp_audit()
    man = jl(P('manifest.json'))
    A['dry_flag_matches'] = bool(man.get('dry') == dry)
    C, gs, R, n_drop, bad_sha = load_all(run, dry)
    # 1) erişim günlüğü
    acc = [json.loads(l) for l in open(P('access_log.jsonl'), encoding='utf-8')]
    opened = [e for e in acc if str(e.get('kind', '')).startswith('records:')]
    ids = [int(os.path.basename(e['path'])[len('records_g'):-4]) for e in opened]
    A['access_no_test_cal_records'] = bool(all(gs[i] in ({'train'} if dry else {'train', 'val'}) for i in ids) and len(opened) > 0)
    A['access_label_entries_counts_only'] = bool(all(('karma' in str(e.get('kind', ''))) for e in acc if 'labels.json' in str(e.get('path', ''))) and all('y_star' not in json.dumps(e) for e in acc))
    A['record_sha_vs_lock_Sa'] = bool(not bad_sha and all(e['sha256'] == jl(os.path.join(ON, 'analiz_kumesi_kilidi_ieee14_ek_Sa.json'))['static_a_files'][os.path.basename(e['path'])] for e in opened))
    # 2) DSA kümesi
    exp = {'train': (1800, 7200), 'val': (450, 1800)}
    cnt = {s: (len(set(R['op'][R['sp'] == s].tolist())), int((R['sp'] == s).sum())) for s in ({'train'} if dry else {'train', 'val'})}
    A['dsa_counts'] = bool(all(cnt[s] == exp[s] for s in cnt)); A['dsa_counts_found'] = {s: list(v) for s, v in cnt.items()}
    A['dsa_G_all_1_pidx_le4'] = bool(np.all(R['G'] == 1) and np.all(R['pidx'] <= 4))
    # 3) derived_h: bağımsız Ybus ile (bütün satırlar)
    z = np.load(P('derived_h_trainval.npz'), allow_pickle=False)
    A['derived_record_ids_match'] = bool(np.array_equal(z['record_id'], R['rid']))
    Pinj, Qinj = ybus_injections(C, R['x']); b = np.array(z['inj_buses'])
    err = max(np.max(np.abs(z['inj26'][:, :13] - Pinj[:, b])), np.max(np.abs(z['inj26'][:, 13:] - Qinj[:, b])), np.max(np.abs(z['p1_hat'] - Pinj[:, int(C['REF'])])))
    A['derived_h_independent_ybus_max_abs_err'] = float(err); A['derived_h_within_1e-9'] = bool(err <= TOL)
    A['derived_h_bus7_excluded'] = bool(int(C['B7']) not in b.tolist() and len(b) == 13)
    # 4) özellik matrisi (bağımsız kurulum, sütun adlarından)
    def col(name):
        if name.startswith('x_hat['): return R['x'][:, int(name[6:-1])]
        if name.startswith('z['): return R['tel'][:, int(name[2:-1]) - 82]
        k = b.tolist(); j = int(name.split('bus')[1][:-1]) - 1
        return z['inj26'][:, k.index(j)] if name.startswith('h_P') else z['inj26'][:, 13 + k.index(j)]
    # 5) bölme
    if dry:
        tr, va = next(GroupKFold(n_splits=5).split(R['x'], groups=R['gid']))
    else:
        tr, va = np.flatnonzero(R['sp'] == 'train'), np.flatnonzero(R['sp'] == 'val')
    rv = jl(P('report_val.json')); bl = jl(P('baselines.json')); oo = jl(P('oof_threshold.json')); hpt = [json.loads(l) for l in open(P('hp_trials.jsonl'), encoding='utf-8')]
    p1 = z['p1_hat']; B = boot_rows(R['gid'][va], R['band'][va])
    for lb, yk in (('theta250', 'y250'), ('theta200', 'y200')):
        y = R[yk]; ytr, yva = y[tr], y[va]; rep = rv[lb]
        t = bp1_t_bruteforce(p1[tr], ytr)
        A[f'{lb}_bp1_t_reproduced'] = bool(abs(t - bl[lb]['B_P1']['t']) <= TOL); A[f'{lb}_bp1_t_audit'] = t
        mod = joblib.load(P(f'model_dsa_{lb}.joblib'))
        q_b = [f'x_hat[{i}]' for i in range(27)] + [f'z[{c}]' for c in range(82, 92)]
        A[f'{lb}_model_columns_are_qB'] = bool(list(mod['columns']) == q_b)
        sel_arm, sel_k = reselect(hpt, lb)
        A[f'{lb}_selection_reproduced_from_trials'] = bool(sel_arm == rep['frozen']['arm'] == mod['arm'] and sel_k == rep['frozen']['k'] and same_cfg(mod['config'], mine[sel_arm][sel_k]))
        A[f'{lb}_model_sha'] = bool(sha(P(f'model_dsa_{lb}.joblib')) == open(P(f'model_dsa_{lb}.joblib.sha256')).read().split()[0])
        Xq = np.stack([col(n) for n in mod['columns']], 1)
        thr = jl(P(f'threshold_{lb}.json'))['thr']
        pva = mod['estimator'].predict_proba(Xq[va] if mod['scaler'] is None else mod['scaler'].transform(Xq[va]))[:, 1]
        sm = pva >= thr; sb = p1[va] < t; ba_m, fs_m = ba_fs(yva, sm); ba_b, fs_b = ba_fs(yva, sb)
        A[f'{lb}_val_metrics_reproduced'] = bool(abs(ba_m - rep['model']['ba']) <= TOL and abs(fs_m - rep['model']['fs']) <= TOL and abs(ba_b - rep['B_P1']['ba']) <= TOL and abs(fs_b - rep['B_P1']['fs']) <= TOL)
        h = h5(yva, sm, sb, B); rh = rep['h5']
        if h['status'] == 'tanımsız': A[f'{lb}_h5_reproduced'] = bool(rh['status'] == 'tanımsız')
        else: A[f'{lb}_h5_reproduced'] = bool(rh['status'] == h['status'] and abs(h['delta_ba'] - rh['delta_ba']) <= TOL and (h['delta_ba_lo'] is None or abs(h['delta_ba_lo'] - rh['delta_ba_ci95'][0]) <= 1e-9) and abs(h['delta_fs'] - rh['delta_fs']) <= TOL)
        # t bandı
        k = int(np.ceil(0.2 * len(tr))); idx = np.argsort(np.abs(p1[tr] - t), kind='stable')[:k]; lo, hi = p1[tr][idx].min(), p1[tr][idx].max(); inb = (p1[va] >= lo) & (p1[va] <= hi)
        hb = h5(yva, sm, sb, B, inb); rb = rep['t_band']
        if hb['status'] == 'tanımsız': A[f'{lb}_t_band_reproduced'] = bool(int(inb.sum()) == rb['n_rows_in_band'] and rb['status'] == 'tanımsız')
        else: A[f'{lb}_t_band_reproduced'] = bool(int(inb.sum()) == rb['n_rows_in_band'] and abs(hb['delta_ba'] - rb['delta_ba']) <= TOL and (hb['delta_ba_lo'] is None or abs(hb['delta_ba_lo'] - rb['delta_ba_ci95'][0]) <= 1e-9))
        # kat dışı eşik yeniden üretimi (dondurulan konfig ve tohum)
        fz = rep['frozen']; Xt = Xq[tr]; gtr = R['gid'][tr]; oof = np.full(len(tr), np.nan); bsafe = np.zeros(len(tr), bool)
        for a_, b_ in GroupKFold(n_splits=5).split(Xt, groups=gtr):
            oof[b_] = fit_model(fz['arm'], fz['config'], fz['seed'], Xt[a_], ytr[a_], gtr[a_])(Xt[b_])
            bsafe[b_] = p1[tr][b_] < bp1_t_bruteforce(p1[tr][a_], ytr[a_])
        fsr = int(np.sum((ytr == 0) & bsafe)); thr2, st2 = thr_bruteforce(oof, ytr, fsr)
        A[f'{lb}_oof_threshold_reproduced'] = bool(abs(thr2 - thr) <= TOL and st2 == oo[lb]['status']); A[f'{lb}_oof_threshold_audit'] = thr2
        # dondurulan modelin yeniden eğitimi aynı tahmini verir mi
        pv2 = fit_model(fz['arm'], fz['config'], fz['seed'], Xt, ytr, gtr)(Xq[va])
        A[f'{lb}_frozen_model_refit_same_predictions'] = bool(np.max(np.abs(pv2 - pva)) <= 1e-9)
        # hp_trials sayıları
        exp_n = 2 if dry else 150
        per = {}
        for e in hpt:
            if e['label'] == lb: per[(e['arm'], e['view'])] = per.get((e['arm'], e['view']), 0) + 1
        need = [(a_, 'q_B') for a_ in ('M-LR', 'M-GB', 'M-MLP')] + [('M-GB', v) for v in ('q_A', 'q_C', 'q_B-G1')]
        if fz['arm'] != 'M-GB': need += [(fz['arm'], v) for v in ('q_A', 'q_C', 'q_B-G1')]
        A[f'{lb}_hp_trial_counts'] = bool(all(per.get(k_) == exp_n for k_ in need)); A[f'{lb}_hp_trial_counts_found'] = {f'{k_[0]}|{k_[1]}': v for k_, v in per.items()}
    # 6) T7/T9 ve kart/kod SHA'ları
    A['t7_pass'] = bool(jl(P('t7.json'))['pass_']); A['t9_pass'] = bool(jl(P('t9.json'))['pass_'])
    A['card_sha_manifest'] = bool(man['card']['sha256'] == CARD_SHA == sha(os.path.join(ON, 'EK_M1a_KOSU_KARTI.md')))
    A['code_sha_manifest'] = bool(all(sha(os.path.join(ROOT, f)) == s for f, s in man['code'].items() if f != 'audit_m1a.py' and f != 'code_test_m1a.py'))
    A['labels_discarded_count_only'] = int(n_drop)
    # N7(b): hp_space yeniden üretimi
    hs = jl(P('hp_space.json'))
    A['hp_space_regenerated'] = bool(all(len(hs['arms'][a_]['configs']) == 30 and all(same_cfg(x, y_) for x, y_ in zip(hs['arms'][a_]['configs'], mine[a_])) for a_ in mine))
    # N7(e): etiket SHA'ları ve onay eki
    lock = jl(os.path.join(ON, 'analiz_kumesi_kilidi_ieee14.json'))['sha256']
    A['manifest_label_shas_match_lock'] = bool(all(man['data']['label_shas'][k] == lock[k] and sha(os.path.join(PROJ, k)) == lock[k] for k in ('runs/full_v1/labels.json', 'runs/full_v1_ext_1342feda/labels.json')))
    an = man.get('annex', {})
    if os.path.exists(os.path.join(ON, 'EK_M1a_KOSU_ONAYI.json')) and an.get('sha256'): A['manifest_annex_sha'] = bool(an['sha256'] == sha(os.path.join(ON, 'EK_M1a_KOSU_ONAYI.json')))
    else: A['manifest_annex_sha'] = bool(dry and str(an.get('status', '')).startswith('yok'))   # gerçek koşuda ek ve SHA'sı zorunlu
    # B2: günlükte beklenen dosyalar
    logged = ' '.join(e.get('path', '') for e in acc)
    need = ['EK_M1a_KOSU_KARTI.md', 'M1_MODELLEME_5_9.md', 'feature_schema_1.3.0.json', 'analiz_kumesi_kilidi_ieee14.json', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'split_assignment.json',
            'split_assignment_ext.json', 'records_index.jsonl', 'constants.json', 'full_v1/labels.json', 'full_v1_ext_1342feda/labels.json', 'derived_h_trainval.npz', 'gen_core.py']
    A['access_log_lists_all_inputs'] = bool(all(n in logged for n in need)); A['access_log_missing'] = [n for n in need if n not in logged]
    ok_keys = [k for k, v in A.items() if isinstance(v, bool)]
    A['pass_'] = bool(all(A[k] for k in ok_keys)); A['n_checks'] = len(ok_keys); A['dry'] = dry
    json.dump(A, open(P('audit.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in A.items() if v is False or k in ('pass_', 'n_checks')}, ensure_ascii=False)); sys.exit(0 if A['pass_'] else 1)

if __name__ == '__main__':
    main()
