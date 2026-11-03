# M1-a kod sınaması (koşu kartı §11): CT1–CT8. Yalnız eğitim grupları ya da sentetik veri; doğrulama/test/cal verisi açılmaz, doğrulama metriği hesaplanmaz.
#   python code_test_m1a.py --andes-part --dry-dir DIR   (ANDES ortamı)  → runs/m1a_codetest/report_andes.json   (CT5)
#   python code_test_m1a.py --m1-part    --dry-dir DIR   (M1 ortamı)     → runs/m1a_codetest/report.json         (CT1–CT4, CT6–CT8 + CT5'in birleştirilmesi; all_pass)
# DIR: m1a_derive_h.py --splits train ile üretilmiş derived_h_trainval.npz içeren kuru koşu klasörü. Bütün sınamalar run_m1a_checks.sh ile sırayla çalışır.
import os, sys, json, time, shutil, subprocess, traceback, hashlib, builtins, numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.normpath(os.path.join(ROOT, '..')); RUNS = os.path.join(PROJ, 'runs')
CT = os.path.join(RUNS, 'm1a_codetest')
SA = os.path.join(RUNS, 'static_a_0411896d')

def argval(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
def jl(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def run_tests(tests):
    res = {}
    for name, fn in tests:
        t0 = time.time()
        try: r = fn(); r = dict(r); r.setdefault('pass_', False)
        except Exception as e: r = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:])
        r['seconds'] = round(time.time() - t0, 1); res[name] = r; log(name, 'GEÇTİ' if r['pass_'] else 'KALDI')
    return res

# ================================================================ ANDES kısmı: CT5
def indep_ybus(C, x):
    """gen_core.h kullanmadan: constants.json'dan Ybus (MATPOWER biçimi) → (P, Q) enjeksiyonları."""
    nb, ref = int(C['NB']), int(C['REF']); F, T = np.array(C['F']), np.array(C['T'])
    ys = np.array(C['GHK']) + 1j * np.array(C['BHK']); tap = np.array(C['TAP']) * np.exp(1j * np.array(C['PHI'])); Ytt = ys + 1j * np.array(C['BH'])
    Yff = Ytt / (tap * np.conj(tap)); Yft = -ys / np.conj(tap); Ytf = -ys / tap
    Y = np.zeros((nb, nb), complex)
    for k in range(len(F)):
        Y[F[k], F[k]] += Yff[k]; Y[F[k], T[k]] += Yft[k]; Y[T[k], F[k]] += Ytf[k]; Y[T[k], T[k]] += Ytt[k]
    for b, gg, ss in zip(C['SH_BUS'], C['SH_G'], C['SH_B']): Y[b, b] += gg + 1j * ss
    th = np.insert(x[:, :nb - 1], ref, 0.0, axis=1); V = x[:, nb - 1:]; Vc = V * np.exp(1j * th); S = Vc * np.conj(Vc @ Y.T)
    return S.real, S.imag

def ct5(dry_dir):
    """CT5: derived_h değerleri gen_core.h ile bit düzeyinde aynı; P̂_1 ayrıca bağımsız Ybus ile 1e-9 içinde. Yalnız eğitim grupları."""
    import gen_core as g
    import m1a_derive_h as sd
    out = os.path.join(CT, 'ct5'); shutil.rmtree(out, ignore_errors=True)
    ctx = sd.Ctx(out, {'train'}); locked = sd.check_inputs(ctx); gs, idx = sd.group_splits(ctx)
    C = jl(os.path.join(SA, 'constants.json')); z = np.load(os.path.join(dry_dir, 'derived_h_trainval.npz'), allow_pickle=False)
    pos = {r: i for i, r in enumerate(z['record_id'].tolist())}
    tr_groups = sorted(k for k in gs if gs[k] == 'train')[:6]; xs = []; ids = []
    for gid in tr_groups:
        rec = sd.open_records(ctx, gid, gs, idx, locked)
        keep = (rec['c_A'] == 0) & (rec['dos'] == 0) & (rec['se_code'] == 'ok') & (rec['pidx'] <= 4)
        xs.append(rec['x_hat'][keep].astype(float)); ids += rec['record_id'][keep].tolist()
    x = np.concatenate(xs); rows = np.array([pos[i] for i in ids]); u1 = np.ones(g.NL); b = z['inj_buses']
    inj = np.empty((len(x), 26)); p1 = np.empty(len(x))
    for i in range(len(x)):
        hv = g.hx(x[i], u1); inj[i] = np.r_[hv[g.NB + b], hv[2 * g.NB + b]]; p1[i] = hv[g.NB + g.REF]
    bit = bool(np.array_equal(inj, z['inj26'][rows]) and np.array_equal(p1, z['p1_hat'][rows]))
    Pi, Qi = indep_ybus(C, x); err = float(max(np.max(np.abs(Pi[:, g.REF] - z['p1_hat'][rows])), np.max(np.abs(Pi[:, b] - z['inj26'][rows][:, :13])), np.max(np.abs(Qi[:, b] - z['inj26'][rows][:, 13:]))))
    tam = z['p1_hat'][rows].copy(); tam[0] += 1e-6                    # negatif: 1e-6'lık bozulma bağımsız denetimde yakalanmalı
    neg = bool(abs(Pi[0, g.REF] - tam[0]) > 1e-9)
    return dict(pass_=bool(bit and err <= 1e-9 and neg and 7 not in (b + 1).tolist() and len(b) == 13), bitwise_equal_gen_core_h=bit, max_abs_err_independent_ybus=err,
                tamper_detected=neg, n_records_checked=int(len(x)), n_groups=len(tr_groups), bus7_excluded=bool(6 not in b.tolist()))

# ================================================================ M1 kısmı
def synth(n_groups=24, per=30, d=12, seed=0):
    rng = np.random.default_rng(seed); g = np.repeat(np.arange(n_groups), per); X = rng.normal(size=(n_groups * per, d)); w = rng.normal(size=d)
    y = (X @ w + rng.normal(size=len(X)) * 0.8 > 0).astype(int); return X, y, g

def naive_thr(p, y, fs_ref):
    u = sorted(set(p.tolist())); ns, nu = int((y == 1).sum()), int((y == 0).sum()); best = None
    for i in range(len(u) - 1):
        c = (u[i] + u[i + 1]) / 2; c = c if c > u[i] else u[i + 1]; pr = p >= c
        tp = int(((y == 1) & pr).sum()); fs = int(((y == 0) & pr).sum()); tn = nu - fs
        if fs > fs_ref: continue
        key = (-(tp * nu + tn * ns), fs, c)
        if best is None or key < best: best = key
    return None if best is None else best[2]

def naive_t(p1, y):
    u = sorted(set(p1.tolist())); ns, nu = int((y == 1).sum()), int((y == 0).sum()); best = None
    for i in range(len(u) - 1):
        t = (u[i] + u[i + 1]) / 2; pr_safe = p1 < t
        tp = int(((y == 1) & pr_safe).sum()); tn = int(((y == 0) & ~pr_safe).sum()); key = (-(tp * nu + tn * ns), t)
        if best is None or key < best: best = key
    return best[1]

def m1_part(dry_dir):
    import sklearn, scipy
    import m1a_dsa as m1
    import audit_m1a as au
    shutil.rmtree(CT + '/ct1', ignore_errors=True); shutil.rmtree(CT + '/ct3', ignore_errors=True); shutil.rmtree(CT + '/ct2', ignore_errors=True)
    state = {}

    def ct1():
        gs = {int(k): v for k, v in jl(os.path.join(SA, 'constants.json'))['group_splits'].items()}
        gid_test = next(k for k in gs if gs[k] == 'test'); gid_cal = next(k for k in gs if gs[k] == 'cal'); gid_val = next(k for k in gs if gs[k] == 'val'); gid_tr = next(k for k in gs if gs[k] == 'train')
        C_, gs_, band_, idx_ = m1.load_constants(m1.Ctx(CT + '/ct1', False)); locked = jl(m1.SA_LOCK_PATH)['static_a_files']
        opened = []; orig = np.load
        def spy(p, *a, **k): opened.append(os.path.basename(str(p))); return orig(p, *a, **k)
        np.load = spy
        stops = {}
        try:
            for name, gid, dry in (('test', gid_test, False), ('cal', gid_cal, False), ('val_in_dry', gid_val, True)):
                ctx = m1.Ctx(CT + '/ct1', dry)
                try: m1.open_records(ctx, gid, gs_, idx_, locked); stops[name] = False
                except m1.StopRun: stops[name] = True
            ok_ctx = m1.Ctx(CT + '/ct1', False); d, sp = m1.open_records(ok_ctx, gid_tr, gs_, idx_, locked); d.close()
        finally: np.load = orig
        never = not any(o in (f'records_g{gid_test}.npz', f'records_g{gid_cal}.npz') for o in opened) and f'records_g{gid_val}.npz' not in opened
        pos_ok = f'records_g{gid_tr}.npz' in opened
        # etiket dosyası: sentinel değerli sentetik karma dosya; train/val dışı girdilerin değeri saklanmamalı
        syn = {}
        for i, sp_ in enumerate(['train', 'val', 'test', 'cal', 'test', 'train']):
            syn[f'x{i}'] = dict(y_star=777 + i if sp_ in ('test', 'cal') else 1, y_star_200=1, y_star_sys=1, G=1, near_flag=False, split=sp_, group_id=i, secret_margin=987654.321)
        os.makedirs(CT + '/ct1', exist_ok=True); p = CT + '/ct1/labels_syn.json'; json.dump(syn, open(p, 'w')); res = {}
        for name, dry in (('full', False), ('dry', True)):
            ctx = m1.Ctx(CT + '/ct1', dry); lab, dropped = m1.load_labels(ctx, {'syn': p}); txt = json.dumps(lab) + open(ctx.P('access_log.jsonl')).read()
            res[name] = dict(n_kept=len(lab), dropped=dropped, sentinel_absent=bool(all(s not in txt for s in ('777', '778', '779', '780', '987654')) ))
        lab_ok = res['full'] == dict(n_kept=3, dropped=3, sentinel_absent=True) and res['dry'] == dict(n_kept=2, dropped=4, sentinel_absent=True)
        guard = []
        for kind, nm in (('feat', 'h_true'), ('feat', 'alpha'), ('meta', 'z_clean'), ('meta', 'attack_family')):
            try: m1.read_field({}, nm, kind); guard.append(False)
            except m1.StopRun: guard.append(True)
        return dict(pass_=bool(all(stops.values()) and never and pos_ok and lab_ok and all(guard)), stops=stops, no_forbidden_file_opened=never, positive_control_train_opened=pos_ok, labels=res, field_guard=guard)

    def ct2():
        rng = np.random.default_rng(1); n = 20
        D = dict(xhat=rng.normal(size=(n, 27)), tel=rng.normal(size=(n, 10)), inj=rng.normal(size=(n, 26)), inj_buses=[b for b in range(14) if b != 6])
        X, names, views, decl = m1.build_features(D)
        ctx = m1.Ctx(CT + '/ct2', True); r = m1.run_t7(ctx, decl)
        s = jl(m1.SCHEMA_PATH); allow = s['allow']; forbid = sorted({x for v in s['forbid'].values() for x in v})
        n1 = m1.t7_check_cols(decl + [dict(name='k', source_fields=['h_true'], derivation='yasak', views=[])], allow, forbid)
        n2 = m1.t7_check_cols(decl + [dict(name='k', source_fields=['x_hat', 'yok'], derivation='şema dışı', views=[])], allow, forbid)
        n3 = m1.t7_check_cols(decl + [dict(name='k', source_fields=['x_hat', 'op_id'], derivation='meta alan', views=[])], allow, forbid)
        shape_ok = X.shape == (n, 63) and len(names) == 63 and [len(views[v]) for v in ('q_A', 'q_B', 'q_C', 'q_B-G1')] == [27, 37, 63, 34]
        g1 = [names[i] for i in views['q_B'] if i not in views['q_B-G1']] == m1.G1_EXCL
        return dict(pass_=bool(r['pass_'] and not n1['pass_'] and not n2['pass_'] and not n3['pass_'] and shape_ok and g1), positive=r['pass_'], negatives_rejected=[not n1['pass_'], not n2['pass_'], not n3['pass_']], shapes_ok=bool(shape_ok), g1_exclusion_ok=bool(g1))

    def ct3():
        ctx = m1.Ctx(CT + '/ct3', True)                                      # kuru koşu bağlamı: yalnız eğitim grupları
        locked = m1.check_inputs(ctx); C, gs, band, idx = m1.load_constants(ctx); labels, dropped = m1.load_labels(ctx)
        import copy
        lab_bad = copy.deepcopy(labels); op5 = next(o for o in lab_bad if lab_bad[o]['G'] == 1); gid0 = lab_bad[op5]['group_id']
        lab_bad[op5]['G'] = 0                                               # negatif 1: pidx≤4 ama G=0
        neg1 = False
        try: m1.load_dsa(m1.Ctx(CT + '/ct3', True), lab_bad, gs, band, idx, locked)
        except m1.StopRun as e: neg1 = 'çapraz' in str(e)
        neg2 = False
        # negatif 2: pidx>4 kaydının etiketi G=1; gerçek N-1 op_id'lerinden biri G=1 yapılır
        n1_ops = [o for o in labels if labels[o]['G'] == 0 and labels[o]['split'] == 'train']
        if n1_ops:
            lab_bad2 = copy.deepcopy(labels); lab_bad2[n1_ops[0]]['G'] = 1
            try: m1.load_dsa(m1.Ctx(CT + '/ct3', True), lab_bad2, gs, band, idx, locked)
            except m1.StopRun as e: neg2 = 'çapraz' in str(e)
        else: neg2 = True
        neg3 = False; lab_bad3 = copy.deepcopy(labels); del lab_bad3[next(o for o in lab_bad3 if lab_bad3[o]['G'] == 1)]      # negatif 3: op_id eşleşmeyen DSA kaydı
        try: m1.load_dsa(m1.Ctx(CT + '/ct3', True), lab_bad3, gs, band, idx, locked)
        except m1.StopRun as e: neg3 = 'eşleme' in str(e)
        D, stats = m1.load_dsa(ctx, labels, gs, band, idx, locked); state['D'] = D; state['gs'] = gs; state['band'] = band
        t9 = m1.run_t9(ctx, D, stats, dropped)
        return dict(pass_=bool(t9['pass_'] and neg1 and neg2 and neg3 and len(D['record_id']) == 7200 and not np.any(D['pidx'] == 5)), n_rows=int(len(D['record_id'])), t9=t9, negative_G0_rejected=neg1,
                    negative_n1_G1_rejected=neg2, negative_missing_label_rejected=neg3)

    def ct4():
        D, gs = state['D'], state['gs']; ops = {}
        for i, o in enumerate(D['op_id']): ops.setdefault(o, []).append(i)
        copies_ok = all(len(v) == 4 and sorted(D['noise_id'][v].tolist()) == [0, 1, 2, 3] and len(set(D['group_id'][v])) == 1 and len(set(D['split'][v])) == 1 for v in ops.values())
        from_gid = all(D['split'][i] == gs[int(D['group_id'][i])] for i in range(len(D['split'])))
        C, gs2, band, idx = m1.load_constants(m1.Ctx(CT + '/ct3', False))     # bölme otorite dosyaları ile çapraz kontrol (stop etmezse tutarlı)
        by_group = {}
        for i in range(len(D['split'])): by_group.setdefault(int(D['group_id'][i]), set()).add(D['split'][i])
        one_split = all(len(v) == 1 for v in by_group.values())
        parts = list(__import__('sklearn.model_selection', fromlist=['GroupKFold']).GroupKFold(5).split(D['xhat'], groups=D['group_id']))
        disjoint = all(not (set(D['group_id'][a]) & set(D['group_id'][b])) for a, b in parts)
        return dict(pass_=bool(copies_ok and from_gid and one_split and disjoint and gs2 == gs), four_copies_same_group_and_split=bool(copies_ok), split_equals_constants_by_group_id=bool(from_gid),
                    group_has_single_split=bool(one_split), groupkfold_disjoint=bool(disjoint), n_points=len(ops))

    def ct6():
        X, y, g = synth(); Xte = np.random.default_rng(9).normal(size=(50, X.shape[1])); hp = m1.draw_hp(); out = {}; ok = True
        for arm in ('M-LR', 'M-GB', 'M-MLP'):
            cfg = hp[arm]['configs'][0]
            p1 = m1.predict_safe(m1.fit_arm(arm, cfg, 20261110, X, y, g), Xte); p2 = m1.predict_safe(m1.fit_arm(arm, cfg, 20261110, X, y, g), Xte)
            same = bool(np.array_equal(p1, p2)); aud = bool(np.array_equal(p1, au.fit_model(arm, cfg, 20261110, X, y, g)(Xte)))
            seeds_p = [m1.predict_safe(m1.fit_arm(arm, cfg, s, X, y, g), Xte) for s in m1.SEEDS]; ident = all(np.array_equal(seeds_p[0], q) for q in seeds_p)
            o = dict(same_seed_bitwise=same, audit_implementation_identical=aud, five_seeds_identical=bool(ident))
            o['pass'] = same and aud and (ident if arm != 'M-MLP' else (not ident))   # LR/HGB: 5 tohum özdeş; MLP: tohum etkisi var
            ok &= o['pass']; out[arm] = o
        oo = [m1.oof_predict(lambda a, b, c: m1.fit_arm('M-MLP', hp['M-MLP']['configs'][0], 20261110, a, b, c), m1.predict_safe, X, y, g)[0] for _ in range(2)]
        oof_same = bool(np.array_equal(oo[0], oo[1]))
        from sklearn.neural_network import MLPClassifier
        # kart yorumu: kart §8 "n_iter_ birer artar" der; scikit-learn 1.7.2'de partial_fit her çağrıda n_iter_'yi sıfırlar (çağrı sonunda 1 kalır),
        # birikimli sayaç t_'dir (her devirde + örnek sayısı). Sınanan: her çağrı tam bir devirdir (n_iter_ == 1, t_ += n) ve ağırlıklar değişir.
        mm = MLPClassifier(hidden_layer_sizes=(8,), random_state=1, batch_size=128, early_stopping=False); its = []; ts = []; moved = []
        for i in range(3):
            w0 = None if i == 0 else [w.copy() for w in mm.coefs_]
            mm.partial_fit(X, y, classes=[0, 1]) if i == 0 else mm.partial_fit(X, y); its.append(int(mm.n_iter_)); ts.append(int(mm.t_))
            if w0 is not None: moved.append(any(not np.array_equal(a_, b_) for a_, b_ in zip(w0, mm.coefs_)))
        # N1: tamsayı random_state ile her devirde aynı minibatch sırası (eski davranış) ≠ RandomState nesnesiyle (her devir yeniden karıştırılır)
        def traj(rs):
            mq = MLPClassifier(hidden_layer_sizes=(8,), random_state=rs, batch_size=128, early_stopping=False); out_ = []
            for i in range(3):
                mq.partial_fit(X, y, classes=[0, 1]) if i == 0 else mq.partial_fit(X, y); out_.append([w.copy() for w in mq.coefs_])
            return out_
        t_int, t_rs, t_rs2 = traj(5), traj(np.random.RandomState(5)), traj(np.random.RandomState(5))
        same_ep1 = all(np.array_equal(a_, b_) for a_, b_ in zip(t_int[0], t_rs[0]))       # ilk devir: aynı karıştırma
        differs_later = any(not np.array_equal(a_, b_) for a_, b_ in zip(t_int[2], t_rs[2]))   # 2. ve 3. devirde yol ayrılır
        rs_repro = all(np.array_equal(a_, b_) for a_, b_ in zip(t_rs[2], t_rs2[2]))
        shuffle_ok = bool(same_ep1 and differs_later and rs_repro)
        n_iter_ok = its == [1, 1, 1] and ts == [len(X), 2 * len(X), 3 * len(X)] and all(moved)
        mi = m1.fit_arm('M-MLP', hp['M-MLP']['configs'][0], 20261110, X, y, g)['info']
        return dict(pass_=bool(ok and oof_same and n_iter_ok and shuffle_ok), epoch_reshuffle_ok=shuffle_ok, epoch1_same=bool(same_ep1), later_epochs_differ_from_int_seed=bool(differs_later), arms=out, mlp_oof_reproducible=oof_same, partial_fit_n_iter_after_each_call=its, partial_fit_t_after_each_call=ts, weights_moved_each_call=moved, mlp_info=mi)

    def ct7():
        rng = np.random.default_rng(7); res = {}
        # B-P1 t: ayrılabilir veri → boşluğun orta noktası
        ps = np.r_[np.linspace(0.1, 0.5, 40), np.linspace(0.6, 1.0, 40)]; ys = np.r_[np.ones(40, int), np.zeros(40, int)]
        res['bp1_separable'] = bool(abs(m1.find_t(ps, ys) - 0.55) < 1e-12)
        ok_rand = True
        for s in range(20):
            r = np.random.default_rng(s); p = np.round(r.uniform(0, 1, 120), 1) + (r.uniform(0, 1, 120) < 0.5) * 1e-3; y = (r.uniform(0, 1, 120) > p * 0.8).astype(int)   # çok eşitlik içerir
            ok_rand &= bool(abs(m1.find_t(p, y) - naive_t(p, y)) < 1e-12 and abs(m1.find_t(p, y) - au.bp1_t_bruteforce(p, y)) < 1e-12)
            for fr in (0, 3, 10, 10 ** 6):
                a = m1.choose_thr(1 - p, y, fr)[0]; nv = naive_thr(1 - p, y, fr); b2 = au.thr_bruteforce(1 - p, y, fr)[0]
                ok_rand &= bool((nv is None and a == 0.5 and b2 == 0.5) or (nv is not None and abs(a - nv) < 1e-12 and abs(b2 - nv) < 1e-12))
        res['bp1_and_threshold_vs_naive_and_audit'] = bool(ok_rand)
        # eşik: elle sayılmış örnek (kart §7.2): FS kısıtı, eşitlikte küçük FS, kısıt sağlanamazsa 0,5
        p = np.array([0.9, 0.8, 0.4, 0.6, 0.3, 0.1]); y = np.array([1, 1, 1, 0, 0, 0])
        t0, s0, _ = m1.choose_thr(p, y, 0); t1, s1, _ = m1.choose_thr(p, y, 1); t2, s2, _ = m1.choose_thr(np.array([0.8, 0.9, 0.2, 0.3]), np.array([1, 1, 0, 0]), 10 ** 6)
        pbad = np.array([0.9, 0.8, 0.7, 0.6]); ybad = np.array([0, 0, 1, 1]); t3, s3, _ = m1.choose_thr(pbad, ybad, 0)      # her eşik FS ≥ 1 → kısıt sağlanamaz
        res['threshold_hand_counted'] = bool(abs(t0 - 0.7) < 1e-12 and abs(t1 - 0.7) < 1e-12 and s0 == 'tamam' and t3 == 0.5 and s3.startswith('kisit') and abs(t2 - 0.55) < 1e-12)
        # bootstrap ve H5: 30 grup (3 bant × 10), grup başına 20 satır
        gva = np.repeat(np.arange(30), 20); bva = np.repeat(np.arange(30) // 10, 20); y = np.tile(np.r_[np.ones(10, int), np.zeros(10, int)], 30)
        ug, W = m1.boot_weights(gva, bva); ug2, W2 = m1.boot_weights(gva, bva)
        strat = bool(np.all(W.sum(1) == 30) and all(np.all(W[:, 10 * b:10 * b + 10].sum(1) == 10) for b in range(3)) and np.array_equal(W, W2) and W.shape == (1000, 30))
        sm_perfect = y == 1; r2 = np.random.default_rng(3); flip = r2.uniform(size=len(y)) < 0.2; sb = np.where(flip, ~sm_perfect, sm_perfect)
        Wr = au.boot_rows(gva, bva)
        row_eq = bool(np.allclose(Wr, W[:, gva], atol=0))                   # aynı çekim: grup düzeyi ve satır düzeyi ağırlıklar aynı
        h_pass = m1.h5_decide(y, sm_perfect, sb, W, gva, ug); h_pass_a = au.h5(y, sm_perfect, sb, Wr)
        h_ident = m1.h5_decide(y, sb, sb, W, gva, ug)
        smB = (y == 1) | (r2.uniform(size=len(y)) < 0.1)                                         # güvenlide hatasız, güvensizde %10 FS
        sbB = ((y == 1) & (r2.uniform(size=len(y)) < 0.6))                                       # temel çizgi güvenlide %60, güvensizde 0 FS
        h_fs = m1.h5_decide(y, smB, sbB, W, gva, ug)
        h_undef = m1.h5_decide(np.ones(len(y), int), sm_perfect, sb, W, gva, ug)
        res['bootstrap_stratified_deterministic'] = strat; res['row_vs_group_weights_identical'] = row_eq
        res['h5_pass_case'] = bool(h_pass['status'] == 'geçti' and h_pass['delta_ba_ci95'][0] > 0 and h_pass['delta_fs'] <= 0)
        res['h5_impl_agrees_with_audit'] = bool(abs(h_pass['delta_ba'] - h_pass_a['delta_ba']) < 1e-12 and abs(h_pass['delta_ba_ci95'][0] - h_pass_a['delta_ba_lo']) < 1e-12 and h_pass_a['passed'])
        res['h5_identical_predictions_fail_ba'] = bool(h_ident['status'] == 'geçmedi' and h_ident['reasons'] == ['BA farkı gösterilemedi'] and h_ident['delta_ba'] == 0)
        res['h5_fs_higher_case'] = bool(h_fs['status'] == 'geçmedi' and 'FS daha yüksek' in h_fs['reasons'] and h_fs['delta_ba_ci95'][0] > 0)
        res['h5_undefined_without_unsafe'] = bool(h_undef['status'] == 'tanımsız')
        # t bandı: P̂_1 = 0..999, t = 500 → en yakın 200 satır (kararlı sıralama; eşit uzaklıkta düşük indeks) → [400, 599]
        tb, inb = m1.t_band(np.arange(1000.0), 500.0, np.arange(0, 1000, 5.0))
        res['t_band_known'] = bool(tb['lo'] == 400.0 and tb['hi'] == 599.0 and tb['delta1'] == 100.0 and tb['delta2'] == 99.0 and tb['k_rows'] == 200 and int(inb.sum()) == 40)
        return dict(pass_=bool(all(res.values())), **res)

    def ct8():
        out = os.path.abspath(dry_dir); t0 = time.time()
        cmd = [sys.executable, os.path.join(ROOT, 'm1a_dsa.py'), '--dry', '--out', out]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=3 * 3600); wall = time.time() - t0
        tail = (r.stdout + r.stderr)[-1500:]
        # reddetme sınamaları (gerçek koşu bayrağı ASLA verilmez): bayraksız ve çelişkili bayrak
        r_none = subprocess.run([sys.executable, os.path.join(ROOT, 'm1a_dsa.py'), '--out', os.path.join(CT, 'refuse_none_dry')], capture_output=True, text=True)
        r_both = subprocess.run([sys.executable, os.path.join(ROOT, 'm1a_dsa.py'), '--dry', '--approved', '--out', os.path.join(CT, 'refuse_both_dry')], capture_output=True, text=True)
        refuse = bool(r_none.returncode != 0 and r_both.returncode != 0 and not os.path.exists(os.path.join(CT, 'refuse_none_dry')) and not os.path.exists(os.path.join(CT, 'refuse_both_dry')))
        files = m1.OUT_FILES; missing = [f for f in files if not os.path.exists(os.path.join(out, f))]
        jfiles = ['manifest.json', 'feature_manifest.json', 'hp_space.json', 'baselines.json', 'oof_threshold.json', 'report_val.json', 'b2_diag.json', 'threshold_theta250.json', 'threshold_theta200.json', 't7.json', 't9.json']
        markers = {f: bool(os.path.exists(os.path.join(out, f)) and jl(os.path.join(out, f)).get('dry') is True) for f in jfiles}
        trials = [json.loads(l) for l in open(os.path.join(out, 'hp_trials.jsonl'), encoding='utf-8')] if os.path.exists(os.path.join(out, 'hp_trials.jsonl')) else []
        import joblib
        mk = all(joblib.load(os.path.join(out, f'model_dsa_{t}.joblib')).get('dry') is True for t in ('theta250', 'theta200')) if not missing else False
        card_ok = open(os.path.join(out, 'model_card.md'), encoding='utf-8').readline().find('KURU KOŞU') > 0 if 'model_card.md' not in missing else False
        acc = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
        gs = {int(k): v for k, v in jl(os.path.join(SA, 'constants.json'))['group_splits'].items()}
        gids = [int(os.path.basename(e['path'])[len('records_g'):-4]) for e in acc if str(e.get('kind', '')).startswith('records:')]
        no_val = bool(gids and all(gs[i] == 'train' for i in gids))
        ver = dict(sklearn=sklearn.__version__, numpy=np.__version__, scipy=scipy.__version__); ver_ok = ver == dict(sklearn='1.7.2', numpy='2.3.5', scipy='1.17.0')
        ar = subprocess.run([sys.executable, os.path.join(ROOT, 'audit_m1a.py'), '--run', out, '--dry'], capture_output=True, text=True, timeout=3600)
        man = jl(os.path.join(out, 'manifest.json')) if 'manifest.json' not in missing else {}
        return dict(pass_=bool(r.returncode == 0 and not missing and all(markers.values()) and mk and card_ok and trials and all(t.get('dry') for t in trials) and no_val and ver_ok and refuse and ar.returncode == 0),
                    returncode=r.returncode, missing_outputs=missing, dry_markers=markers, model_dry_marker=bool(mk), card_dry_marker=bool(card_ok), n_trials=len(trials), no_val_record_opened=no_val, versions=ver, versions_expected_ok=bool(ver_ok),
                    refusal_without_flag_and_with_conflicting_flags=refuse, audit_returncode=ar.returncode, audit_tail=ar.stdout[-400:], wall_seconds=round(wall, 1), timing=man.get('timing'), stdout_tail=tail)

    return run_tests([('CT1', ct1), ('CT2', ct2), ('CT3', ct3), ('CT4', ct4), ('CT6', ct6), ('CT7', ct7), ('CT8', ct8)])

def main():
    dry_dir = argval('--dry-dir'); os.makedirs(CT, exist_ok=True)
    if '--andes-part' in sys.argv:
        res = run_tests([('CT5', lambda: ct5(dry_dir))])
        json.dump(dict(part='andes', results=res, pass_=bool(res['CT5']['pass_'])), open(os.path.join(CT, 'report_andes.json'), 'w', encoding='utf-8'), indent=1, default=str)
        sys.exit(0 if res['CT5']['pass_'] else 1)
    if '--m1-part' in sys.argv:
        res = m1_part(dry_dir); pa = os.path.join(CT, 'report_andes.json')
        res['CT5'] = jl(pa)['results']['CT5'] if os.path.exists(pa) else dict(pass_=False, error='report_andes.json yok (ANDES kısmı çalışmadı)')
        res = {k: res[k] for k in sorted(res)}
        rep = dict(code_test='M1-a CT1-CT8', dry_dir=dry_dir, results=res, all_pass=bool(all(r['pass_'] for r in res.values())), t=time.strftime('%Y-%m-%d %H:%M:%S'))
        json.dump(rep, open(os.path.join(CT, 'report.json'), 'w', encoding='utf-8'), indent=1, default=str, ensure_ascii=False)
        print({k: v['pass_'] for k, v in res.items()}, 'all_pass =', rep['all_pass'])
        sys.exit(0 if rep['all_pass'] else 1)
    sys.exit('--andes-part ya da --m1-part verin')

if __name__ == '__main__':
    main()
