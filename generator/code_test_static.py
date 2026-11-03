# Ek S §6.1 ve Ek S-b §8 "Kod sınamasının S-b kısmı": S-T0 … S-T13, T7 (pozitif + negatif). TDS = 0.
# Yalnız split == 'train' noktalarından kayıt üretilir (S-T11 3.600 noktanın yalnız op_id yapısını sınar; değer okunmaz).
#   python code_test_static.py            → runs/static_codetest_<sürüm8>/report.json (all_pass)
import os, sys, json, time, platform, subprocess, itertools, traceback, shutil, numpy as np
from scipy.stats import kstest, chi2
import gen_core as g
import static_core as sc
import static as st

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.normpath(os.path.join(ROOT, '..', 'runs'))
V = g.code_version(['gen_core.py', 'static_core.py', 'static.py']); V8 = V[:8]
OUT = os.path.join(RUNS, 'static_codetest_' + V8)
CODETEST_V12 = os.path.join(RUNS, 'codetest_v12', 'features_codetest.npz')
# S-T5: bağımsız yöntemle (numpy.linalg.matrix_rank, ağırlıksız H, düz başlangıç, taban topoloji) bulunmuş gözlemlenemez RTU üçlüleri
# (sıfır tabanlı bara/RTU dizinleri; ad = dizin + 1). Sabit yazıldı; sınama bu listeyi kodun kendi sonucuyla karşılaştırır.
UNOBS_TRIPLES = [(0, 1, 2), (0, 1, 4), (1, 2, 3), (5, 8, 9), (5, 9, 10), (5, 11, 12), (8, 9, 10), (8, 12, 13)]
FAMS = st.FAMS

def P(n): return os.path.join(OUT, n)
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

def repro_child(argv):
    """S-T7 alt süreci: iki çapanın temiz + 9 türev kaydının özetleri (eğitim noktaları; büyüklük havuzu eğitim noktalarından)."""
    out = argv[argv.index('--repro-child') + 1]; ops = argv[argv.index('--repro-child') + 2:]
    st.check_inputs(); pts, byop, groups, splits = st.load_points()
    ctx = sc.DerivCtx(sc.magnitude_pool(sorted([p for p in pts if p['split'] == 'train'], key=lambda p: p['op_id'])))   # ana süreçle aynı sıra
    res = {}
    for op in ops:
        p = byop[op]; assert p['split'] == 'train'
        for k in range(4):
            c = sc.clean_record(p, k); res[f'{op}:{k}:clean'] = sc.record_hash(c, sc.A_FIELDS)
            for fam in FAMS: res[f'{op}:{k}:{fam}'] = sc.record_hash(sc.build_derivative(c, p, fam, ctx)[0], sc.B_FIELDS)
    json.dump(dict(ops=ops, hashes=res, generator_version=V), open(out, 'w', encoding='utf-8'))
    print('repro-child', len(res))

def upath(op): return np.array(byop[op]['u'], float)
POOL = [i for i in range(sc.NB) if i != sc.REF]
def rk(*key): return np.random.default_rng(np.random.SeedSequence(sc.SEED, spawn_key=key))

# ---------------------------------------------------------------- sınamalar
def s_t1_sample():
    """Bir eğitim grubunun çapası + 5 komşusu; 2 gürültü × (temiz, C1, C2-F, C2o): v1.2 kod sınamasının statik kısmı yeni sürücüyle."""
    G = next(G for G in groups if G['split'] == 'train')
    gp = [p for p in pts if int(p['group_id']) == int(G['group_id'])]
    anc = [p for p in gp if p['event_type'] == 'none'][0]
    sample = [anc] + [p for p in gp if p.get('parent_id') == anc['op_id']][:5]
    recs = []; rows = []
    for p in sample:
        for k in range(2):
            c = sc.clean_record(p, k); recs.append(c); rows.append(c)
            for fam in ('C1', 'C2-F', 'C2o'):
                r, _ = sc.build_derivative(c, p, fam, ctx); recs.append(r)
                if r['feasible'] == 1 and r['se_code'] == 'ok': rows.append(r)
    cols = sc.export_rows(rows, P('features_codetest.npz'))
    with np.load(CODETEST_V12, allow_pickle=True) as f: ref = list(f.files)
    h1max = max(float(p['h_mismatch']) for p in sample)
    t2 = 0.0
    for p in sample:
        s0 = g.wls(np.array(p['h_true'], float)[:sc.M], np.array(p['u'], float))
        t2 = max(t2, float(np.max(np.abs(s0['x_hat'] - g.pack(np.array(p['th'], float), np.array(p['V'], float))))) if s0['se_code'] == 'ok' else float('inf'))
    att = [r for r in recs if r['c_A'] == 1]
    t4 = bool(all(np.all(g.ATTACKABLE[np.abs(np.array(r['a'])) > 0]) and np.all(np.array(r['a'])[sc.ZI] == 0) for r in att))
    return dict(pass_=bool(sorted(cols) == sorted(ref) and h1max < 1e-5 and t2 < 1e-6 and t4 and att),
                n=len(rows), columns=sorted(cols), columns_ref=sorted(ref), column_match=sorted(cols) == sorted(ref),
                T1_max_h_mismatch=h1max, T2_max_err=t2, T4=t4, points=len(sample), recs=len(recs), n_attacked=len(att), recs_obj=recs)

def s_t1_full(sample):
    Js = [float(r['J']) for r in clean200 if r['se_code'] == 'ok']
    ks = kstest(np.array(Js), chi2(sc.M - sc.NST).cdf)
    t3 = dict(pass_=bool(ks.pvalue > 0.01), p=float(ks.pvalue), n=len(Js), mean_J=float(np.mean(Js)))
    return dict(pass_=bool(sample['pass_'] and t3['pass_']), sample={k: v for k, v in sample.items() if k != 'recs_obj'}, T3=t3)

def s_t2(base):
    """C3 göreli kurallar birim sınamaları (Ek S-b S-T2). Sentetik h vektörleri + gerçek x̂ üzerinde."""
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); z = np.array(base['z_clean'], float)
    NB = sc.NB; cases = []
    def add(name, got, exp): cases.append(dict(case=name, got=got, expect=exp, ok=bool(got == exp)))
    ok0, f0 = sc.c3_check(xh, np.zeros(sc.NST), u, z); add('c=0 geçer', (ok0, f0), (True, ''))
    # kuralı sağlayan sentetik başlangıç h0
    h0 = np.zeros(len(g.KIND)); h0[:NB] = 1.0
    h0[NB + 0] = 0.9; h0[2 * NB + 0] = 0.1                       # bara 1: P=0.9 (aralıkta), Q=0.1
    h0[NB + 7] = 0.5; h0[2 * NB + 7] = 0.1                       # bara 8
    for b in sc.PURE:
        h0[NB + b] = -0.25 * sc.P_UP[b]; h0[2 * NB + b] = sc.Q_RAT[b] * h0[NB + b]   # saf yük, oran 1,0
    zz = np.zeros(len(g.KIND)); zz[sc.M:sc.M + 5] = [0.9, 0.4, 0.4, 0.5, 0.5]; zz[sc.M + 5:] = 0.1
    def chk(mod, a=None):
        ht = h0.copy(); mod(ht); return sc.c3_check_h(h0, ht, zz, a=a)
    add('hiçbir şey değişmedi → geçer', chk(lambda h: None), (True, ''))
    def m1(h): h[NB + 0] = 1.06
    add('bara 1 P 1,05 üstü → ret', chk(m1)[1], 'K4:0:P')
    def m1b(h): h[NB + 0] = 1.05
    add('bara 1 P tam 1,05 → geçer', chk(m1b), (True, ''))
    b0 = sc.PURE[0]
    def m2(h): h[NB + b0] = 0.05
    add('yük barası üretime (P>0) → ret', chk(m2)[1], f'K3:{b0}:sign')
    def m3(h): h[NB + b0] = -sc.P_UP[b0] * 1.01; h[2 * NB + b0] = sc.Q_RAT[b0] * h[NB + b0]
    add('yük barası |P| üst sınır aşımı → ret', chk(m3)[1], f'K3:{b0}:mag')
    # x̂ zaten ihlal ediyor: bara 1 P = 1,10 (ihlal 0,05); büyütmeyen kabul, büyüten ret, 1e-9 payı
    h1 = h0.copy(); h1[NB + 0] = 1.10
    def chk1(P1): ht = h1.copy(); ht[NB + 0] = P1; return sc.c3_check_h(h1, ht, zz)
    add('zaten ihlalli, ihlal küçülüyor → geçer', chk1(1.09), (True, ''))
    add('zaten ihlalli, ihlal aynı → geçer', chk1(1.10), (True, ''))
    add('zaten ihlalli, ihlal büyüyor → ret', chk1(1.11)[1], 'K4:0:P')
    # Q/P bandı ±0,09 paylı
    P0_, rat = -0.1, sc.Q_RAT[b0]; lo, hi = sorted((0.7 * rat * P0_, 1.3 * rat * P0_)); band = []
    for qv, exp_ok in ((hi + 0.089, True), (hi + 0.091, False), (lo - 0.089, True), (lo - 0.091, False)):
        def mq(h, qv=qv): h[NB + b0] = P0_; h[2 * NB + b0] = qv
        okq, fq = chk(mq); band.append(dict(q=float(qv), ok_got=okq, first=fq, ok=bool(okq == exp_ok and (exp_ok or fq == f'K3:{b0}:ratio'))))
    # K2: sanal bara 7 değişimi 1e-8
    def mz1(h): h[NB + g.B7] = 5e-9
    def mz2(h): h[NB + g.B7] = 2e-8
    add('K2: 5e-9 değişim → geçer', chk(mz1), (True, '')); add('K2: 2e-8 değişim → ret', chk(mz2)[1], f'K2:{int(g.B7)}:P')
    # K1 gerilim
    def mv(h): h[3] = 1.07
    add('K1: V=1,07 → ret', chk(mv)[1], 'K1:3:V')
    # K5 karma bara (bara dizini 5, PV j=2; PV_LO 0,3 PV_HI 0,8): z_Pg = 0,5
    mb = 5; j = sc.PV_INDEX[mb]; h5 = h0.copy(); h5[NB + mb] = 0.3; h5[2 * NB + mb] = 0.0; z5 = zz.copy(); z5[sc.M + 1 + j] = 0.5; z5[sc.M + 6 + j] = 0.0
    def chk5(dP, dQ=0.0):
        ht = h5.copy(); ht[NB + mb] += dP; ht[2 * NB + mb] += dQ; return sc.c3_check_h(h5, ht, z5)
    add('K5: ΔP=+0,2 üretime (P_gen 0,7 aralıkta) → geçer', chk5(0.2), (True, ''))
    add('K5: ΔP=+0,5 (P_gen 1,0 aşar → yüke; P_yük = 0,5−0,8 < 0) → ret', chk5(0.5)[1], f'K5:{mb}:Pl')
    add('K5: ΔQ=+0,7 (Q_gen aşar → yüke; Q için sınır yok) → geçer', chk5(0.0, 0.7), (True, ''))
    # gerçek x̂ üzerinde: bara 1 V'sini artır, P1 1,05'i geçince K4:0:P (ilk ihlal)
    found = None
    for dv in np.arange(0.0005, 0.051, 0.0005):
        c = np.zeros(sc.NST); c[sc._v_col(0)] = dv
        okx, fx = sc.c3_check(xh, c, u, z); hh = g.hx(xh + c, u)
        if hh[NB] > 1.05 and hh[0] <= sc.VHI and fx.startswith('K4:0:P'): found = (float(dv), float(hh[NB]), okx, fx); break
    add('gerçek x̂: V1 artışıyla P1 > 1,05 → K4:0:P ret', (found is not None and not found[2]), True)
    okcases = all(c['ok'] for c in cases) and all(b['ok'] for b in band)
    return dict(pass_=bool(okcases), cases=cases, q_band=band, real_x_hat_push=found)

def _tel_attack(base, pool, seeds, key0, need=None):
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); z = np.array(base['z_clean'], float); target = float(np.median(ctx.mags))
    for s in seeds:
        a, l, tb, rs = sc.attack_stealthy_masked(xh, u, target, rk(31, key0, s, 0, 0, 0), 'full', pool)
        if rs is not None: continue
        a2, _ = sc.apply_telemetry_T1(a, z)
        if need is None or need(a2): return a, a2, z, tb
    return None

def s_t3(base):
    """T1 telemetri: bara 2/5 hedefinde bara 1 telemetrisi = ΔP1/ΔQ1; bara 7 hedefinde bara 8; değişmeyen jeneratör barasında 0; C2-R erişim reti."""
    NB = sc.NB; out = {}
    r1 = _tel_attack(base, POOL, range(300), 2, lambda a: abs(a[NB + 0]) > 1e-9)
    out['bus1'] = bool(r1 and abs(r1[1][82] - r1[1][NB]) <= 1e-9 and abs(r1[1][87] - r1[1][2 * NB]) <= 1e-9)
    tgt = []
    for b in (1, 4):                                           # bara 2 ve 5 (dizin 1, 4) hedefli
        r = _tel_attack(base, [b], range(100), 2)
        tgt.append(bool(r and abs(r[1][NB] ) > 1e-9 and abs(r[1][82] - r[1][NB]) <= 1e-9 and abs(r[1][87] - r[1][2 * NB]) <= 1e-9))
    out['target_2_5'] = tgt
    r8 = _tel_attack(base, [6], range(100), 2)                 # bara 7 (dizin 6) hedefli: bara 8 enjeksiyonu değişir
    out['bus8_via_target7'] = bool(r8 and abs(r8[1][NB + 7]) > 1e-9 and abs(r8[1][86] - r8[1][NB + 7]) <= 1e-9 and abs(r8[1][91] - r8[1][2 * NB + 7]) <= 1e-9)
    # enjeksiyonu değişmeyen jeneratör barasında a = 0 (bara 6 hedefli: yalnız komşuları etkiler)
    zero = []
    for s in range(100):
        r = _tel_attack(base, [12], [s], 2)                    # bara 13 (dizin 12) hedefi: bara 1, 2, 3, 8 enjeksiyonu değişmez
        if r:
            a2 = r[1]
            for bb in sc.GEN_BUS:
                if abs(a2[NB + bb]) <= 1e-9 and abs(a2[2 * NB + bb]) <= 1e-9:
                    j = sc.GEN_TEL[bb]; zero.append(bool(a2[82 + j] == 0 and a2[87 + j] == 0))
            break
    out['unchanged_gen_zero'] = bool(zero and all(zero))
    # C2-R: erişimde olmayan telemetri gerekiyorsa ret
    am = np.zeros(len(g.KIND), bool); am[np.isin(g.RTU, [1])] = True; am[sc.ZI] = False      # yalnız RTU 1 (bara 2)
    rej = None
    if r1 is not None:
        rej = sc.access_ok(r1[1], am)
    out['c2r_access_rejects'] = bool(rej is not None and not rej[0])
    # C2-R üretici uçtan uca: kabul edilen her kayıtta telemetri kanalı erişimde
    nacc = 0; bad = 0
    for c in clean200:
        r, lg = c2r_of(c)
        if r['feasible'] == 1:
            nacc += 1; supp = np.where(np.array(r['a']) != 0)[0]
            if not np.all(np.isin(g.RTU[supp], json.loads(r['access_rtus']))): bad += 1
    out['c2r_end_to_end'] = dict(accepted=nacc, access_violations=bad)
    ok = out['bus1'] and all(tgt) and out['bus8_via_target7'] and out['unchanged_gen_zero'] and out['c2r_access_rejects'] and bad == 0
    return dict(pass_=bool(ok), **out)

def s_t4(base):
    rows = []; seen = set()
    for c in clean200[:60]:
        r, lg = sc.build_derivative(c, byop[c['op_id']], 'D2', ctx)
        rtus = json.loads(r['rtu_lost']); seen.add(len(rtus)); mask = np.asarray(r['mask_avail'], bool); z = np.asarray(r['z'], float)
        ok = True
        for rr in rtus:
            ch = sc.SENSOR[g.RTU[sc.SENSOR] == rr]
            ok &= bool(np.all(~mask[ch])) and bool(np.all(np.isnan(z[ch])))
        ok &= bool(np.all(mask[sc.ZI])) and bool(np.all(np.isfinite(z[sc.ZI])))
        ok &= int((~mask).sum()) == int(np.isin(g.RTU[sc.SENSOR], rtus).sum())
        rows.append(ok)
    return dict(pass_=bool(all(rows) and seen == {1, 2}), n=len(rows), k_values_seen=sorted(seen))

def s_t5():
    u = np.ones(g.NL); H = g.jac(sc.flat_start(), u)                      # taban topoloji
    def mask_of(R):
        m = np.ones(len(g.KIND), bool); m[sc.SENSOR[np.isin(g.RTU[sc.SENSOR], list(R))]] = False; return m
    rows = {}
    single = [bool(sc.observability(u, mask_of([r]))[0]) for r in range(sc.NB)]
    agree_bad = []; unobs_code = []
    for n in (1, 2, 3):
        for R in itertools.combinations(range(sc.NB), n):
            m = mask_of(R); rank = int(np.linalg.matrix_rank(H[m[:sc.M], :]))       # bağımsız: ağırlıksız H
            ind_obs = bool(m[:sc.M].sum() >= sc.NST and rank == sc.NST); obs = bool(sc.observability(u, m)[0])
            if obs != ind_obs: agree_bad.append((R, rank, obs))
            if n == 3 and not ind_obs: unobs_code.append(R)
    hard_ok = sorted(UNOBS_TRIPLES) == sorted(unobs_code)
    se = []
    for R in UNOBS_TRIPLES:                                                  # sabit üçlüler: se_eval 'unobservable'
        m = mask_of(R); z = np.array(clean200[0]['z_clean'], float).copy(); z[~m] = np.nan
        e = sc.se_eval(z, u, m); se.append(e['se_code'] == 'unobservable' and np.isnan(e['x_hat']).all() and e['observable'] == 0)
    return dict(pass_=bool(all(single) and not agree_bad and hard_ok and all(se)), single_rtu_observable=sum(single),
                disagreements_with_matrix_rank=agree_bad, hard_coded_triples=UNOBS_TRIPLES, independent_triples=unobs_code,
                hard_coded_matches_independent=hard_ok, se_unobservable_on_triples=all(se), n_cases_checked=14 + 91 + 364)

def s_t6():
    vals = {d: sc.chi2_crit(d) for d in (1, 10, 27, 55, 100)}
    return dict(pass_=bool(sc.chi2_crit(55) == g.J_CRIT), crit=vals, J_CRIT=g.J_CRIT)

def t7_schema(sample):
    """T7: pozitif; negatif 1 = girdiye 'alpha' eklenmiş npz; negatif 2 = izin listesine yasak ad eklenmiş geçici şema kopyası (koşu klasöründe);
    negatif 3 = tamlık ihlali; içerik sınaması NaN'a duyarlı (DoS ve saldırılı kayıtlar dahil)."""
    schema = sc.load_schema_130()
    cols = list(np.load(P('features_codetest.npz'), allow_pickle=False).files)
    pos = sc.t7_check_130(cols, schema, sc.A_FIELDS)
    pos_b = sc.t7_check_130(cols, schema, sc.B_FIELDS)
    with np.load(P('features_codetest.npz'), allow_pickle=False) as f: d = {k: f[k] for k in f.files}
    d['alpha'] = np.zeros(len(d['J'])); np.savez_compressed(P('features_with_alpha.npz'), **d)
    neg1 = sc.t7_check_130(list(np.load(P('features_with_alpha.npz'), allow_pickle=False).files), schema, sc.A_FIELDS)
    raw = json.load(open(sc.SCHEMA_PATH, encoding='utf-8')); raw['allow'] = raw['allow'] + ['dos']
    json.dump(raw, open(P('schema_negative_forbidden_in_allow.json'), 'w', encoding='utf-8'))
    neg2 = sc.t7_check_130(cols, sc.load_schema_130(P('schema_negative_forbidden_in_allow.json')), sc.A_FIELDS)
    raw2 = json.load(open(sc.SCHEMA_PATH, encoding='utf-8')); raw2['forbid']['meta'] = [x for x in raw2['forbid']['meta'] if x != 'dos_rate']
    json.dump(raw2, open(P('schema_negative_incomplete_forbid.json'), 'w', encoding='utf-8'))
    neg3 = sc.t7_check_130(cols, sc.load_schema_130(P('schema_negative_incomplete_forbid.json')), sc.B_FIELDS)
    # içerik: temiz + saldırılı + DoS (NaN içeren) kayıtlar
    recs = list(sample['recs_obj'])
    for c in clean200[:6]:
        for fam in ('C2-F', 'C3', 'C2-R', 'D1', 'D2', 'D3'):
            r, _ = sc.build_derivative(c, byop[c['op_id']], fam, ctx); recs.append(r)
    cont = sc.content_check_nan([r for r in recs if r['se_code'] != ''])
    bad = dict(sample['recs_obj'][0]); bad['z'] = np.array(bad['z'], float).copy(); bad['z'][3] += 1e-3
    cont_neg = sc.content_check_nan([bad])
    ok = pos['pass_'] and pos_b['pass_'] and not neg1['pass_'] and not neg2['pass_'] and not neg3['pass_'] and cont['pass_'] and not cont_neg['pass_']
    return dict(pass_=bool(ok), positive=pos, positive_b_fields=pos_b, negative_alpha_column=neg1, negative_forbidden_in_allow=neg2,
                negative_completeness=neg3, content=cont, content_negative_fails=not cont_neg['pass_'], schema_version=schema.get('version'),
                schema_sha=schema['sha'])

def s_t8(n=300):
    bad = 0; k = 0; used = set()
    recs = clean200[::8][:25]
    for c in recs:
        x0 = np.array(c['x_hat'], float); u = upath(c['op_id'])
        for s in range(n // 25):
            tgt = float(rk(7, k).choice(ctx.mags)); k += 1
            r1 = rk(31, 2, k, 0, 0, 1); r2 = rk(31, 2, k, 0, 0, 1)
            a1, l1, t1 = g.attack_stealthy(x0, u, tgt, r1)
            a2, l2, t2, rs = sc.attack_stealthy_masked(x0, u, tgt, r2, 'full', POOL)
            same = bool(np.array_equal(a1, a2) and l1 == l2 and t1 == t2 and r1.bit_generator.state == r2.bit_generator.state)
            bad += int(not same)
    return dict(pass_=bad == 0, n=k, mismatches=bad)

def s_t9(base):
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); rows = []
    for s in range(300):
        r = rk(31, 4, s, 0, 0, 0)
        a, l, tb, rs = sc.attack_stealthy_masked(xh, u, float(np.median(ctx.mags)), r, 'angle', POOL)
        if rs is None: rows.append(bool(np.all(a[:sc.NB] == 0) and np.all(a[sc.ZI] == 0) and np.linalg.norm(a[:sc.M] / sc.SIG[:sc.M]) > 0))
        if len(rows) >= 30: break
    # uçtan uca C2-V kayıtları
    e2e = []
    for c in clean200[:60]:
        r, _ = sc.build_derivative(c, byop[c['op_id']], 'C2-V', ctx)
        if r['feasible'] == 1: e2e.append(bool(np.all(np.array(r['a'])[:sc.NB] == 0) and np.all(np.array(r['a'])[sc.ZI] == 0) and np.array(r['c'])[sc.NB - 1:].max() == 0 == np.array(r['c'])[sc.NB - 1:].min()))
    return dict(pass_=bool(len(rows) >= 10 and all(rows) and e2e and all(e2e)), n_attacks=len(rows), n_e2e=len(e2e), all_V_zero=bool(all(rows)))

_C2R = {}
def c2r_of(c):
    k = c['record_id']
    if k not in _C2R: _C2R[k] = sc.build_derivative(c, byop[c['op_id']], 'C2-R', ctx)
    return _C2R[k]

def s_t10():
    rows = []; trie = []; viol = 0; reasons = {}
    for c in clean200:
        r, lg = c2r_of(c)
        rows.append(int(r['feasible'])); trie.append(int(r['n_tries']))
        if r['feasible'] == 1:
            supp = np.where(np.array(r['a']) != 0)[0]
            if not np.all(np.isin(g.RTU[supp], json.loads(r['access_rtus']))): viol += 1
        else: reasons[r['feasible_reason']] = reasons.get(r['feasible_reason'], 0) + 1
    ok = int(sum(rows)); ntry = int(sum(trie))
    return dict(pass_=bool(viol == 0), n=len(rows), accepted=ok, rate=float(ok / len(rows)), per_try_rate=float(ok / max(1, ntry)),
                tries=ntry, supp_not_in_access=viol, infeasible_reasons=reasons, note='önceden kayıtlı: oran raporlanır, eşik yok (Ek S-b §3.2)')

def s_t11():
    seen = set(); by_disp = {}; ok = True
    for p in pts:
        gid, did, pi = sc.split_op(p['op_id']); ok &= (gid == int(p['group_id']) and did == int(p['dispatch_id']) and pi == sc.pidx_of(p['op_id']))
        ok &= p['op_id'] not in seen; seen.add(p['op_id']); by_disp.setdefault((gid, did), set()).add(pi)
    ok &= len(seen) == 3600 and len(by_disp) == 600 and all(v == set(range(6)) for v in by_disp.values())
    errs = 0
    for bad in ('g1_d0_foo0', 'x', 'g1_d0_drift'):
        try: sc.pidx_of(bad)
        except ValueError: errs += 1
    exp = dict(zip(['g0_d0', 'g0_d0_drift0', 'g0_d0_loadstep1', 'g0_d0_loadstep2', 'g0_d0_loadstep3', 'g0_d0_n14'], range(6)))
    ok &= all(sc.pidx_of(k) == v for k, v in exp.items()) and errs == 3
    return dict(pass_=bool(ok), n=len(seen), n_dispatch=len(by_disp))

def s_t12(base):
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); tests = []
    for name in (8, 4, 7, 9):                                  # ad → dizin = ad − 1
        b = name - 1; rs = []
        for s in range(5):
            a, l, tb, reason = sc.attack_stealthy_masked(xh, u, 5.0, rk(31, 3, b, 0, 0, s), 'tb', [b]); rs.append(reason)
        tests.append(dict(bus_name=name, bus_index=b, reasons=rs, ok=all(x == 'null_space_trivial' for x in rs)))
    ctrl = []
    for name in (5, 13):                                       # karşıt örnek: tek baralı hedef etkisiz değildir
        b = name - 1; a, l, tb, reason = sc.attack_stealthy_masked(xh, u, 5.0, rk(31, 3, b, 0, 0, 9), 'tb', [b]); ctrl.append(reason)
    # hiçbir c_A = 1 kaydı etkisiz değil (bütün sinsi aileler)
    n_ca = 0; ineffective = 0
    for c in clean200[:60]:
        for fam in ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3'):
            r, _ = sc.build_derivative(c, byop[c['op_id']], fam, ctx)
            if r['feasible'] == 1 and r['c_A'] == 1:
                n_ca += 1; nrm = float(np.linalg.norm(np.array(r['a'])[:sc.M] / sc.SIG[:sc.M]))
                if not (nrm >= 0.9 * float(r['target_magnitude']) > 0): ineffective += 1
    return dict(pass_=bool(all(t['ok'] for t in tests) and all(x is None or x != 'null_space_trivial' for x in ctrl) and ineffective == 0 and n_ca > 0),
                single_bus=tests, control_not_trivial=ctrl, n_cA_checked=n_ca, ineffective=ineffective)

def s_t13(base):
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); a = None
    for s in range(50):
        aa, l, tb, rs = sc.attack_stealthy_masked(xh, u, 5.0, rk(31, 2, s, 0, 0, 3), 'full', POOL)
        if rs is None: a = (aa, l); break
    assert a is not None
    aa, l = a; r0, n0 = sc.attack_reject_reason(aa, l, 5.0)
    r1, n1 = sc.attack_reject_reason(2 * aa, l, 5.0); r2, n2 = sc.attack_reject_reason(aa, 2e-4, 5.0)
    forced = []; tgt_forced = None
    for tgt in (50.0, 200.0, 1000.0, 5000.0, 20000.0, 1e5, 1e6):             # bant dışına zorlanan hedefler (doğrusal olmama)
        rr = []
        for s in range(6):
            try: rs = sc.attack_stealthy_masked(xh, u, tgt, rk(31, 2, s, 1, 1, 0), 'full', POOL)[3]
            except Exception as e: rs = f'exc:{type(e).__name__}'
            rr.append(rs); forced.append(rs)
        if tgt_forced is None and all(x == 'magnitude_out_of_band' for x in rr): tgt_forced = tgt      # her tohumda bant dışı olan ilk hedef
    # ret döngüde sayılır (saldırı kurucusu sahte kodla zorlanır): ilk k deneme 'magnitude_out_of_band' / 'zi_leak' döner, sonra gerçek işlev
    real = sc.attack_stealthy_masked; c = clean200[0]; out = {}
    def forced_run(reason, k):
        cnt = [0]
        def stub(x0, u, target, rng, mode, pool, with_c=False, hz=None):
            cnt[0] += 1
            if cnt[0] <= k:
                rng.integers(1, 4); rng.choice(pool, 1, replace=False)          # akışı ilerlet
                return np.ones(len(g.KIND)), 1.0, [1], reason, np.zeros(sc.NST)
            return real(x0, u, target, rng, mode, pool, with_c=with_c, hz=hz)
        sc.attack_stealthy_masked = stub
        try: r, lg = sc.build_derivative(c, byop[c['op_id']], 'C2-F', ctx)
        finally: sc.attack_stealthy_masked = real
        return r, lg
    ok_all = True
    for reason in ('magnitude_out_of_band', 'zi_leak'):
        r3, lg3 = forced_run(reason, 3); r25, lg25 = forced_run(reason, 25)
        a_ok = (r3['feasible'] == 1 and r3['n_tries'] == 4 and lg3['tries'][:3] == [reason] * 3 and r3['c_A'] == 1)
        b_ok = (r25['feasible'] == 0 and r25['n_tries'] == 20 and all(t == reason for t in lg25['tries']) and r25['c_A'] == -1
                and r25['feasible_reason'] == 'attack_infeasible' and np.all(np.array(r25['a']) == 0))
        out[reason] = dict(after_3_rejections=dict(feasible=int(r3['feasible']), n_tries=int(r3['n_tries'])),
                           after_25_rejections=dict(feasible=int(r25['feasible']), n_tries=int(r25['n_tries']), reason=r25['feasible_reason']), ok=bool(a_ok and b_ok))
        ok_all &= bool(a_ok and b_ok)
    return dict(pass_=bool(r0 is None and r1 == 'magnitude_out_of_band' and r2 == 'zi_leak' and 'magnitude_out_of_band' in forced and ok_all),
                normal=r0, doubled=r1, leak=r2, natural_band_rejections=int(sum(x == 'magnitude_out_of_band' for x in forced)),
                natural_sweep_n=len(forced), loop_level=out)

def s_t14():
    """Ek: DoS ve D3 kuralları (D1 sanal kanal düşmez, en az 1 kayıp; D3 muaf kanallar; yeniden üretim)."""
    d1 = []; d3 = []; rates = set()
    for c in clean200[:80]:
        p = byop[c['op_id']]
        r, _ = sc.build_derivative(c, p, 'D1', ctx); m = np.asarray(r['mask_avail'], bool); rates.add(round(float(r['dos_rate']), 2))
        d1.append(bool((~m).any() and m[sc.ZI].all() and np.isnan(np.asarray(r['z'], float)[~m]).all()))
        r3, _ = sc.build_derivative(c, p, 'D3', ctx)
        if r3['feasible'] == 1:
            m3 = np.asarray(r3['mask_avail'], bool); a = np.array(r3['a']); d3.append(bool((~m3).any() and not np.any(a[~m3] != 0) and m3[sc.ZI].all()))
    return dict(pass_=bool(all(d1) and d3 and all(d3) and rates <= {0.05, 0.1, 0.2, 0.3} and len(rates) >= 3), rates=sorted(rates), n_d1=len(d1), n_d3=len(d3))

def main():
    if '--repro-child' in sys.argv: repro_child(sys.argv); return 0
    if os.path.exists(OUT) and os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    os.makedirs(OUT, exist_ok=True)
    T0 = time.time(); st.check_inputs()
    global pts, byop, groups, ctx, clean200
    pts, byop, groups, splits = st.load_points()
    train = sorted([p for p in pts if p['split'] == 'train'], key=lambda p: p['op_id'])
    assert train and all(p['split'] == 'train' for p in train)
    mags = sc.magnitude_pool(train); ctx = sc.DerivCtx(mags)
    base_pt = max([p for p in train if p['event_type'] == 'none'], key=lambda p: float(p['slack_p'])); base = sc.clean_record(base_pt, 0)
    step = max(1, len(train) // 50); sel50 = train[::step][:50]
    clean200 = [sc.clean_record(p, k) for p in sel50 for k in range(4)]
    schema = sc.load_schema_130()
    man = dict(generator_version=V, gen_core_sha=st.GEN_CORE_SHA, points_sha_main=st.file_sha(st.MAIN_POINTS), points_sha_ext=st.file_sha(st.EXT_POINTS),
               split_sha_main=st.MAIN_SPLIT_SHA, split_sha_ext=st.EXT_SPLIT_SHA, feature_schema_sha=schema['sha'], seed=sc.SEED, tds=0,
               python=platform.python_version(), andes=g.andes.__version__, numpy=np.__version__, platform=platform.platform())
    jdump(man, 'manifest.json')
    try:
        fr = subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout
        open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(fr)
    except Exception as e: log('pip freeze alınamadı', e)
    T = {}
    def run(name, fn):
        t = time.time()
        try:
            r = fn(); T[name] = r
            log(name, r.get('pass_'), {k: v for k, v in r.items() if k in ('n', 'max_err', 'p', 'rate', 'accepted', 'mismatches')}, round(time.time() - t, 1), 's')
        except Exception as e:
            T[name] = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:]); log(name, 'HATA', e)
    run('S_T0', lambda: sc.s_t0_check(clean200, byop, 50))
    S = None
    try: S = s_t1_sample()
    except Exception as e: T['S_T1'] = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:]); log('S_T1 HATA', e)
    if S is not None: run('S_T1', lambda: s_t1_full(S))
    run('S_T2', lambda: s_t2(base)); run('S_T3', lambda: s_t3(base)); run('S_T4', lambda: s_t4(base)); run('S_T5', s_t5); run('S_T6', s_t6)
    if S is not None: run('T7', lambda: t7_schema(S))
    else: T['T7'] = dict(pass_=False, error='S_T1 örneği yok')
    run('S_T8', s_t8); run('S_T9', lambda: s_t9(base)); run('S_T10', s_t10); run('S_T11', s_t11)
    run('S_T12', lambda: s_t12(base)); run('S_T13', lambda: s_t13(base)); run('S_T14', s_t14)
    # S-T7: iki ayrı süreçte tohum yeniden üretimi (2 eğitim çapası; temiz + 9 türev; 4 gürültü)
    try:
        anc = [p for p in train if p['event_type'] == 'none']; ops = [anc[0]['op_id'], anc[len(anc) // 2]['op_id']]
        o1, o2 = P('repro_1.json'), P('repro_2.json')
        for o in (o1, o2):
            r = subprocess.run([sys.executable, os.path.abspath(__file__), '--repro-child', o] + ops, capture_output=True, text=True)
            if r.returncode != 0: raise RuntimeError(r.stderr[-1000:])
        h1, h2 = json.load(open(o1, encoding='utf-8')), json.load(open(o2, encoding='utf-8'))
        ctxh = {}
        for op in ops:
            for k in range(4):
                c = sc.clean_record(byop[op], k); ctxh[f'{op}:{k}:clean'] = sc.record_hash(c, sc.A_FIELDS)
                for fam in FAMS: ctxh[f'{op}:{k}:{fam}'] = sc.record_hash(sc.build_derivative(c, byop[op], fam, ctx)[0], sc.B_FIELDS)
        T['S_T7'] = dict(pass_=bool(h1['hashes'] == h2['hashes'] == ctxh and h1['generator_version'] == V and len(ctxh) == 2 * 4 * 10),
                         ops=ops, n_records=len(ctxh), n_processes=3)
    except Exception as e:
        T['S_T7'] = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:])
    log('S_T7', T['S_T7'].get('pass_'))
    T['_meta'] = dict(version=V, wall_s=round(time.time() - T0, 1), tds=0, n_train_points=len(train), n_clean200=len(clean200),
                      magnitude_pool_n=len(mags), magnitude_pool_median=float(np.median(mags)), base_op=base_pt['op_id'])
    keys = [k for k in T if k.startswith('S_T') or k == 'T7']
    rep = dict(manifest=man, tests=T, all_pass=bool(all(T[k].get('pass_') for k in keys)), n_tests=len(keys),
               wall_s=round(time.time() - T0, 1), tds=0, s_t10_c2r_acceptance=T.get('S_T10', {}).get('rate'))
    jdump(rep, 'report.json')
    log('ÖZET', {k: T[k].get('pass_') for k in keys}, 'all_pass', rep['all_pass'], 'süre', rep['wall_s'])
    return 0 if rep['all_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
