# IEEE39 statik adım kod sınaması: S-T0 … S-T15, T7 (pozitif + negatif), kural dosyası ve fail-closed sınamaları. TDS = 0. code_test_static.py'nin uyarlaması
# (sözleşme §6.6; IEEE39'a özgü sabit örnekler: S-T3, S-T5, S-T12).
# Yalnız EĞİTİM verisi: pilot koşusunun (runs/ieee39_pilot_v1/) points.json dosyası — hepsi split == 'train' olmak zorunda (başka bölme görülürse durur);
# S-T11 yalnız op_id yapısını (sentetik kimlik listesi) sınar, değer okunmaz. Üretim koşusunun girdilerine (ana/ek koşu, kilit) DOKUNMAZ.
#   python code_test_static39.py [--runs-root DIR] [--pilot-dir DIR]   → runs/ieee39_static_codetest_<sürüm8>/report.json (all_pass)
# Çıktı adı runs/ieee39_codetest_static_* ile karışmaz (ieee39_static_codetest_<sürüm8>). Rastgele çekilişlerde kendi öneki (998, …) kullanılır (§5.2).
# Bellek: tek süreç (S-T7 yeniden üretim alt süreçleri sırayla); ağır sınama sırası kök ajan kararıdır (çok süreçli iş yok).
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import sys
if not __debug__: raise SystemExit('code_test_static39: -O ile çalıştırılamaz (§2.2 madde 12)')
import json, time, platform, subprocess, itertools, traceback, types, shutil, numpy as np
from scipy.stats import kstest, chi2
import gen_core39 as g
import static_core39 as sc
import static39 as st

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
V = st.V; V8 = st.V8
FAMS = st.FAMS
CTX = {}                                                  # çalışma durumu (main'de doldurulur)

# S-T5: bağımsız yöntemle (numpy.linalg.matrix_rank, ağırlıksız H, düz başlangıç, taban topoloji) bulunmuş gözlemlenemez RTU kümeleri.
# Sıfır tabanlı bara/RTU dizinleri (ad = dizin + 1). Sabit yazıldı; sınama bu listeyi kodun kendi sonucuyla karşılaştırır.
# Tek RTU kaybı: 39/39 gözlemlenebilir. Çiftler: 39 çiftin tamamı tarandı → 5 gözlemlenemez. Üçlüler: 9.139 üçlünün 191'i gözlemlenemez;
# aşağıda çift içermeyen (asgari) 6 üçlü. [E, vaka yapısı; kod taslağı yazarı keşif ölçümü — gate bağımsız yeniden üretmelidir]
UNOBS_PAIRS = [(19, 33), (22, 35), (24, 36), (25, 27), (28, 37)]
UNOBS_TRIPLES_MIN = [(9, 11, 31), (15, 18, 32), (15, 20, 23), (15, 22, 23), (18, 19, 32), (24, 25, 26)]
OBS_BORDERLINE = {(15, 20, 22)}                           # rank tam (gözlemlenebilir) ama ağırlıklı s_min/s_max = 6,4e-9 < 1e-8 (sözleşme §6.5: ölçüt rank'tan biraz fazla kayıt eler)
# S-T12: 'tb' kipinde tek baralı hedefin null_space_trivial olduğu sınıf (sözleşme §6.6, bara adı; slack 39 hedeflenmez)
TRIVIAL_LABELS = sorted(list(range(1, 24)) + [25, 27, 30, 31, 32, 33, 35])
NONTRIVIAL_LABELS = [24, 26, 28, 29, 34, 36, 37, 38]
TRIVIAL_EXAMPLES = {30: 2, 31: 6, 32: 10, 33: 19, 35: 22}   # üretim barası → bağlı sıfır enjeksiyonlu bara (sözleşme §6.6 S-T12)

def P(n): return os.path.join(OUT, n)
def logfile(path, role, **kw):
    """Erişim günlüğü (kapı B1): kod sınamasının açtığı her girdi dosyası yol + SHA-256 + rol ile access_log.jsonl'a yazılır (alt süreçte OUT boşsa yazılmaz)."""
    h = st.file_sha(path)
    if OUT and os.path.isdir(OUT):
        rel = os.path.abspath(path)
        for base, pref in ((st.CFG.runs, 'runs/'), (PROJ, '')):
            b = os.path.abspath(base)
            if rel == b or rel.startswith(b + os.sep): rel = pref + os.path.relpath(rel, b).replace(os.sep, '/'); break
        with open(P('access_log.jsonl'), 'a', encoding='utf-8') as fo:
            fo.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), step='codetest', path=rel.replace(os.sep, '/'), sha256=h, role=role, **kw), ensure_ascii=False) + chr(10))
    return h
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def rk(*key): return np.random.default_rng(np.random.SeedSequence(sc.SEED, spawn_key=(998,) + tuple(key)))   # kod sınaması öneki (998, …)
def lab(b): return sc.BUS_LABEL[b]
def idx(l): return sc.BUS_LABEL.index(l)
def upath(op): return np.array(byop[op]['u'], float)
POOL = [i for i in range(sc.NB) if i != sc.REF]

def repro_child(argv):
    """S-T7 alt süreci: iki çapanın temiz + 9 türev kaydının özetleri (eğitim noktaları; büyüklük havuzu ana süreçle aynı)."""
    i = argv.index('--repro-child'); out = argv[i + 1]; ops = []
    for x in argv[i + 2:]:
        if x.startswith('--'): break
        ops.append(x)
    load_pilot(); ctx = sc.DerivCtx(sc.magnitude_pool(PTS))
    res = {}
    for op in ops:
        p = BYOP[op]
        for k in range(4):
            c = sc.clean_record(p, k); res[f'{op}:{k}:clean'] = sc.record_hash(c, sc.A_FIELDS)
            for fam in FAMS: res[f'{op}:{k}:{fam}'] = sc.record_hash(sc.build_derivative(c, p, fam, ctx)[0], sc.B_FIELDS)
    json.dump(dict(ops=ops, hashes=res, generator_version=V), open(out, 'w', encoding='utf-8'))
    print('repro-child', len(res))

PTS = []; BYOP = {}; GROUPS = []; byop = {}
def load_pilot():
    """Pilot points.json (yalnız eğitim). Başka bölmeye ait nokta varsa durur (test hijyeni)."""
    global PTS, BYOP, GROUPS, byop
    d = os.path.join(st.CFG.runs, 'ieee39_pilot_v1') if PILOT_DIR is None else PILOT_DIR
    logfile(os.path.join(d, 'points.json'), 'pilot girdisi: nokta verisi (yalnız eğitim; başka bölme görülürse durur)')
    PTS = json.load(open(os.path.join(d, 'points.json'), encoding='utf-8'))['points']
    bad = [p['op_id'] for p in PTS if p['split'] != 'train']
    if bad: sys.exit(f'DURDU: pilot noktalarında eğitim dışı bölme: {bad[:3]}')
    BYOP = {p['op_id']: p for p in PTS}; byop = BYOP
    logfile(os.path.join(d, 'split_assignment.json'), 'pilot girdisi: bölme (yalnız grup bölmeleri)')
    GROUPS = json.load(open(os.path.join(d, 'split_assignment.json'), encoding='utf-8'))
    return d

# ---------------------------------------------------------------- sınamalar
def s_t1_sample():
    """Pilot eğitim grubunun çapası + komşuları; 2 gürültü × (temiz, C1, C2-F, C2o): dışa aktarım sütunları, T1/T2/T4."""
    anc = [p for p in PTS if p['event_type'] == 'none'][0]
    sample = [anc] + [p for p in PTS if p.get('parent_id') == anc['op_id']][:5]
    recs = []; rows = []
    for p in sample:
        for k in range(2):
            c = sc.clean_record(p, k); recs.append(c); rows.append(c)
            for fam in ('C1', 'C2-F', 'C2o'):
                r, _ = sc.build_derivative(c, p, fam, CTX['ctx']); recs.append(r)
                if r['feasible'] == 1 and r['se_code'] == 'ok': rows.append(r)
    cols = sc.export_rows(rows, P('features_codetest.npz'))
    ref_p = os.path.join(st.CFG.runs, 'ieee39_codetest_v2', 'features_codetest_primary.npz')       # kapı N10: v2 (A10 düzeltmeli çekirdek kod sınaması)
    if not os.path.exists(ref_p): raise FileNotFoundError(f'S-T1 referansı yok: {ref_p}')
    logfile(ref_p, 'S-T1 referansı: yalnız sütun adları')
    ref = list(np.load(ref_p, allow_pickle=True).files)
    model_cols = [c for c in cols if c not in sc.ID_COLUMNS]
    h1max = max(float(p['h_mismatch']) for p in sample)
    t2 = 0.0
    for p in sample:
        s0 = g.wls(np.array(p['h_true'], float)[:sc.M], np.array(p['u'], float))
        t2 = max(t2, float(np.max(np.abs(s0['x_hat'] - g.pack(np.array(p['th'], float), np.array(p['V'], float))))) if s0['se_code'] == 'ok' else float('inf'))
    att = [r for r in recs if r['c_A'] == 1]
    t4 = bool(all(np.all(g.ATTACKABLE[np.abs(np.array(r['a'])) > 0]) and np.all(np.array(r['a'])[sc.ZI] == 0) for r in att))
    return dict(pass_=bool(sorted(model_cols) == sorted(ref) and 'record_id' in cols and 'kappa_id' not in cols and h1max < 1e-5 and t2 < 1e-6 and t4 and att),
                n=len(rows), columns=sorted(cols), columns_ref=sorted(ref), column_match=sorted(model_cols) == sorted(ref),
                T1_max_h_mismatch=h1max, T2_max_err=t2, T4=t4, points=len(sample), recs=len(recs), n_attacked=len(att), recs_obj=recs)

def s_t1_full(sample):
    Js = [float(r['J']) for r in CTX['clean200'] if r['se_code'] == 'ok']
    ks = kstest(np.array(Js), chi2(sc.M - sc.NST).cdf)
    t3 = dict(pass_=bool(ks.pvalue > 0.01), p=float(ks.pvalue), n=len(Js), mean_J=float(np.mean(Js)), dof=sc.M - sc.NST,
              note='200 kayıt: p küçük örnekte zayıf sınama; üretim T3 test dışı bütün kayıtlarla')
    return dict(pass_=bool(sample['pass_'] and t3['pass_']), sample={k: v for k, v in sample.items() if k != 'recs_obj'}, T3=t3)

def synth_h():
    """Kuralları sağlayan sentetik başlangıç h0 ve telemetri z (K1–K5 sınamaları)."""
    NB, M, NT = sc.NB, sc.M, sc.NTEL
    h0 = np.zeros(len(g.KIND)); h0[:NB] = 1.0; zz = np.zeros(len(g.KIND)); info = {}
    for b in sc.GEN_PURE:
        (plo, phi), (qlo, qhi) = sc.GEN_LIM[b]['p'], sc.GEN_LIM[b]['q']; j = sc.GEN_TEL[b]
        h0[NB + b] = 0.5 * (plo + phi); h0[2 * NB + b] = 0.5 * (qlo + qhi); zz[M + j] = h0[NB + b]; zz[M + NT + j] = h0[2 * NB + b]
    for b in sc.MIXED:
        (plo, phi), (qlo, qhi) = sc.GEN_LIM[b]['p'], sc.GEN_LIM[b]['q']; j = sc.GEN_TEL[b]
        pg0, qg0, pl0 = 0.5 * (plo + phi), 0.5 * (qlo + qhi), 0.5 * float(g.P0[sc.PQ_INDEX[b]])
        h0[NB + b] = pg0 - pl0; h0[2 * NB + b] = qg0 - 0.1; zz[M + j] = pg0; zz[M + NT + j] = qg0; info[b] = (pg0, qg0, pl0)
    for b in sc.LOAD_PURE:
        h0[NB + b] = -0.25 * sc.P_UP[b]; h0[2 * NB + b] = sc.Q_RAT[b] * h0[NB + b]
    return h0, zz, info

def s_t2(base):
    """C3 göreli kural birim sınamaları (K1–K6; IEEE39: 17 saf yük, saf üretim, karma 31 ve 39, 12 sanal bara). Sentetik h vektörleri + gerçek x̂."""
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); z = np.array(base['z_clean'], float)
    NB = sc.NB; cases = []
    def add(name, got, exp): cases.append(dict(case=name, got=got, expect=exp, ok=bool(got == exp)))
    ok0, f0 = sc.c3_check(xh, np.zeros(sc.NST), u, z); add('c=0 geçer (gerçek x̂)', (ok0, f0), (True, ''))
    h0, zz, info = synth_h()
    def chk(mod, a=None):
        ht = h0.copy(); mod(ht); return sc.c3_check_h(h0, ht, zz, a=a)
    add('hiçbir şey değişmedi → geçer', chk(lambda h: None), (True, ''))
    gb = sc.GEN_PURE[0]; (plo, phi), (qlo, qhi) = sc.GEN_LIM[gb]['p'], sc.GEN_LIM[gb]['q']
    def m1(h): h[NB + gb] = phi + 0.1
    add('K4 saf üretim (bara 30) P üst sınır üstü → ret', chk(m1)[1], f'K4:{gb}:P')
    def m1b(h): h[NB + gb] = phi
    add('K4 P tam üst sınır → geçer', chk(m1b), (True, ''))
    def m1c(h): h[2 * NB + gb] = qhi + 0.1
    add('K4 Q QMAX üstü → ret', chk(m1c)[1], f'K4:{gb}:Q')
    b0 = sc.LOAD_PURE[0]
    def m2(h): h[NB + b0] = 0.05
    add('K3 yük barası üretime (P>0) → ret', chk(m2)[1], f'K3:{b0}:sign')
    def m3(h): h[NB + b0] = -sc.P_UP[b0] * 1.01; h[2 * NB + b0] = sc.Q_RAT[b0] * h[NB + b0]
    add('K3 yük barası |P| üst sınır aşımı → ret', chk(m3)[1], f'K3:{b0}:mag')
    h1 = h0.copy(); h1[NB + gb] = phi + 0.05                     # x̂ zaten ihlal ediyor
    def chk1(P1): ht = h1.copy(); ht[NB + gb] = P1; return sc.c3_check_h(h1, ht, zz)
    add('zaten ihlalli, ihlal küçülüyor → geçer', chk1(phi + 0.04), (True, ''))
    add('zaten ihlalli, ihlal aynı → geçer', chk1(phi + 0.05), (True, ''))
    add('zaten ihlalli, ihlal büyüyor → ret', chk1(phi + 0.06)[1], f'K4:{gb}:P')
    # Q/P bandı ±0,09 paylı; hem Q0 > 0 (ilk yük) hem Q0 < 0 (bara 24) yükte (min/max tanımı)
    band = []
    for b in (b0, idx(24)):
        P0_, rat = -0.1, sc.Q_RAT[b]; lo, hi = sorted((0.7 * rat * P0_, 1.3 * rat * P0_))
        for qv, exp_ok in ((hi + 0.089, True), (hi + 0.091, False), (lo - 0.089, True), (lo - 0.091, False)):
            def mq(h, qv=qv, b=b): h[NB + b] = P0_; h[2 * NB + b] = qv
            okq, fq = chk(mq); band.append(dict(bus=lab(b), ratio=rat, q=float(qv), ok_got=okq, first=fq, ok=bool(okq == exp_ok and (exp_ok or fq == f'K3:{b}:ratio'))))
    add('bara 24 Q0 < 0 (oran negatif)', bool(sc.Q_RAT[idx(24)] < 0), True)
    # K2: 12 sanal bara; pay yok (1e-8 mutlak)
    z1, z2 = sc.ZI_BUS_IDX[0], sc.ZI_BUS_IDX[-1]
    def mz1(h): h[NB + z1] = 5e-9
    def mz2(h): h[NB + z1] = 2e-8
    def mz3(h): h[2 * NB + z2] = -2e-8
    add('K2: 5e-9 değişim → geçer', chk(mz1), (True, '')); add('K2: 2e-8 P değişim → ret', chk(mz2)[1], f'K2:{z1}:P')
    add('K2: 2e-8 Q değişim (son sanal bara) → ret', chk(mz3)[1], f'K2:{z2}:Q')
    add('K2: 12 sanal bara', len(sc.ZI_BUS_IDX), 12)
    # K1: [0,90; 1,10]
    def mv(h): h[3] = 1.11
    def mv2(h): h[3] = 1.10
    def mv3(h): h[3] = 0.89
    add('K1: V=1,11 → ret', chk(mv)[1], 'K1:3:V'); add('K1: V=1,10 → geçer', chk(mv2), (True, '')); add('K1: V=0,89 → ret', chk(mv3)[1], 'K1:3:V')
    # K5 karma baralar (31 ve 39)
    for b in sc.MIXED:
        pg0, qg0, pl0 = info[b]; (plo_, phi_), (qlo_, qhi_) = sc.GEN_LIM[b]['p'], sc.GEN_LIM[b]['q']; j = sc.GEN_TEL[b]
        def chk5(dP, dQ=0.0, b=b):
            ht = h0.copy(); ht[NB + b] += dP; ht[2 * NB + b] += dQ; return sc.c3_check_h(h0, ht, zz)
        add(f'K5 bara {lab(b)}: küçük ΔP üretime (P_gen aralıkta) → geçer', chk5(min(0.1, phi_ - pg0 - 0.05)), (True, ''))
        dP = -(max(pg0 - plo_, sc.P_UP[b] - pl0) + 0.2)
        add(f'K5 bara {lab(b)}: büyük −ΔP (P_gen alt sınırı aşar → yüke; P_yük > üst sınır) → ret', chk5(dP)[1], f'K5:{b}:Pl')
        add(f'K5 bara {lab(b)}: büyük +ΔQ (Q_gen aşar → yüke; Q için yük sınırı yok) → geçer', chk5(0.0, (qhi_ - qg0) + 1.0), (True, ''))
    okcases = all(c['ok'] for c in cases) and all(b['ok'] for b in band)
    return dict(pass_=bool(okcases), cases=cases, q_band=band)

def _tel_attack(base, pool, seeds, key0, need=None):
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); z = np.array(base['z_clean'], float); target = float(np.median(CTX['ctx'].mags))
    for s in seeds:
        a, l, tb, rs = sc.attack_stealthy_masked(xh, u, target, rk(31, key0, s), 'full', pool)
        if rs is not None: continue
        a2, _ = sc.apply_telemetry_T1(a, z)
        if need is None or need(a2): return a, a2, z, tb
    return None

def s_t3(base):
    """T1 telemetri: saf üretim baraları 30, 32–38'de a_Pg = ΔP, a_Qg = ΔQ; karma 31 ve 39 (slack) A8-K3; bara 1 ya da 9 hedefi → bara 39; bara 6 → 31; değişmeyen baraya 0; C2-R erişim reti."""
    NB, M, NT = sc.NB, sc.M, sc.NTEL; out = {}
    pure = {}
    for b in sc.GEN_PURE:
        r = _tel_attack(base, POOL, range(300), b, lambda a, b=b: abs(a[NB + b]) > 1e-9 or abs(a[2 * NB + b]) > 1e-9)
        j = sc.GEN_TEL[b]
        pure[lab(b)] = bool(r and abs(r[1][M + j] - r[1][NB + b]) <= 1e-9 and abs(r[1][M + NT + j] - r[1][2 * NB + b]) <= 1e-9)
    out['pure_gen'] = pure
    def mixed_rule(a_raw, a2, z, b):
        j = sc.GEN_TEL[b]; (plo, phi), (qlo, qhi) = sc.GEN_LIM[b]['p'], sc.GEN_LIM[b]['q']
        dP, dQ = a_raw[NB + b], a_raw[2 * NB + b]
        ep = dP if plo <= z[M + j] + dP <= phi else 0.0; eq = dQ if qlo <= z[M + NT + j] + dQ <= qhi else 0.0
        return bool(abs(a2[M + j] - ep) <= 1e-12 and abs(a2[M + NT + j] - eq) <= 1e-12)
    mixed = {}
    for name, pool, b in (('hedef bara 1 → bara 39', [idx(1)], sc.REF), ('hedef bara 9 → bara 39', [idx(9)], sc.REF), ('hedef bara 6 → bara 31', [idx(6)], idx(31)),
                          ('tüm havuz → bara 39', POOL, sc.REF), ('tüm havuz → bara 31', POOL, idx(31))):
        r = _tel_attack(base, pool, range(300), 100 + b, lambda a, b=b: abs(a[NB + b]) > 1e-9)
        if r is None: mixed[name] = None; continue
        a_raw, a2, z, tb = r; raw_inj = a_raw.copy(); mixed[name] = mixed_rule(raw_inj, a2, z, b)
    out['mixed'] = mixed
    # enjeksiyonu değişmeyen jeneratör barasında telemetri 0
    zero = []
    for s in range(100):
        r = _tel_attack(base, [idx(13)], [s], 7)
        if r:
            a2 = r[1]
            for bb in sc.GEN_BUS:
                if abs(a2[NB + bb]) <= 1e-9 and abs(a2[2 * NB + bb]) <= 1e-9:
                    j = sc.GEN_TEL[bb]; zero.append(bool(a2[M + j] == 0 and a2[M + NT + j] == 0))
            break
    out['unchanged_gen_zero'] = bool(zero and all(zero))
    # C2-R: gerekli telemetri erişimde değilse ret (yalnız komşu bara RTU'su erişimde; makine barasının telemetrisi dışarıda)
    rej = []
    for gen_l, nb_l in ((30, 2), (32, 10)):
        b = idx(gen_l)
        r = _tel_attack(base, POOL, range(300), 200 + b, lambda a, b=b: abs(a[M + sc.GEN_TEL[b]]) > 0)
        if r is None: rej.append(None); continue
        am = np.zeros(len(g.KIND), bool); am[np.isin(g.RTU, [idx(nb_l)])] = True; am[sc.ZI] = False
        rej.append(bool(not sc.access_ok(r[1], am)[0]))
    out['c2r_access_rejects'] = rej
    nacc = 0; bad = 0
    for c in CTX['clean200'][:100]:
        r, lg = c2r_of(c)
        if r['feasible'] == 1:
            nacc += 1; supp = np.where(np.array(r['a']) != 0)[0]
            if not np.all(np.isin(g.RTU[supp], json.loads(r['access_rtus']))): bad += 1
    out['c2r_end_to_end'] = dict(accepted=nacc, access_violations=bad)
    ok = (all(pure.values()) and all(v is True for v in mixed.values()) and out['unchanged_gen_zero'] and all(x is True for x in rej) and bad == 0)
    return dict(pass_=bool(ok), **out)

def s_t4(base):
    rows = []; seen = set()
    for c in CTX['clean200'][:60]:
        r, lg = sc.build_derivative(c, byop[c['op_id']], 'D2', CTX['ctx'])
        rtus = json.loads(r['rtu_lost']); seen.add(len(rtus)); mask = np.asarray(r['mask_avail'], bool); z = np.asarray(r['z'], float)
        ok = True
        for rr in rtus:
            ch = sc.SENSOR[g.RTU[sc.SENSOR] == rr]
            ok &= bool(np.all(~mask[ch])) and bool(np.all(np.isnan(z[ch])))
        ok &= bool(np.all(mask[sc.ZI])) and bool(np.all(np.isfinite(z[sc.ZI])))
        ok &= int((~mask).sum()) == int(np.isin(g.RTU[sc.SENSOR], rtus).sum())
        rows.append(ok)
    return dict(pass_=bool(all(rows) and seen == set(sc.D2_K)), n=len(rows), k_values_seen=sorted(seen), expected_k=list(sc.D2_K))

def s_t5():
    """Gözlemlenebilirlik: tek RTU kaybı 39/39; bağımsız yöntemle (ağırlıksız H, matrix_rank) bulunmuş sabit gözlemlenemez çiftler/üçlüler kodla da gözlemlenemez;
    kod ile bağımsız yöntem tek ve çift kayıpta tam, üçlü örnekte yalnız bilinen sınır vakasında ayrışır."""
    u = np.ones(g.NL); H = g.jac(sc.flat_start(), u)                      # taban topoloji
    def mask_of(R):
        m = np.ones(len(g.KIND), bool); m[sc.SENSOR[np.isin(g.RTU[sc.SENSOR], list(R))]] = False; return m
    single = [bool(sc.observability(u, mask_of([r]))[0]) for r in range(sc.NB)]
    agree_bad = []; unobs_pairs = []
    def ind_obs(m): return bool(m[:sc.M].sum() >= sc.NST and int(np.linalg.matrix_rank(H[m[:sc.M], :])) == sc.NST)
    for n in (1, 2):
        for R in itertools.combinations(range(sc.NB), n):
            m = mask_of(R); io = ind_obs(m); co = bool(sc.observability(u, m)[0])
            if io != co: agree_bad.append(R)
            if n == 2 and not io: unobs_pairs.append(R)
    r5 = rk(5); alln = list(itertools.combinations(range(sc.NB), 3)); samp3 = [alln[int(i)] for i in r5.choice(len(alln), 400, replace=False)]
    dis3 = []
    for R in samp3:
        m = mask_of(R)
        if ind_obs(m) != bool(sc.observability(u, m)[0]): dis3.append(R)
    pairs_ok = sorted(UNOBS_PAIRS) == sorted(unobs_pairs)
    fixed = list(UNOBS_PAIRS) + list(UNOBS_TRIPLES_MIN); fixed_ok = []; se = []
    z0 = np.array(CTX['clean200'][0]['z_clean'], float)
    for R in fixed:
        m = mask_of(R); fixed_ok.append(bool((not ind_obs(m)) and (not sc.observability(u, m)[0])))
        z = z0.copy(); z[~m] = np.nan; e = sc.se_eval(z, u, m); se.append(e['se_code'] == 'unobservable' and np.isnan(e['x_hat']).all() and e['observable'] == 0
                                                                       and e['stealth_pass'] == -1 and e['stealth_pass_cal'] == -1 and e['n_critical'] == -1)
    border = []
    for R in OBS_BORDERLINE:
        m = mask_of(R); border.append(dict(set=R, rank_obs=ind_obs(m), code_obs=bool(sc.observability(u, m)[0])))
    return dict(pass_=bool(all(single) and not agree_bad and pairs_ok and all(fixed_ok) and all(se) and set(dis3) <= OBS_BORDERLINE),
                single_rtu_observable=sum(single), disagreements_single_pair=agree_bad, independent_pairs=unobs_pairs, hard_coded_pairs_match=pairs_ok,
                fixed_sets=fixed, fixed_unobservable_by_both=all(fixed_ok), se_unobservable_on_fixed=all(se), triple_sample_n=len(samp3),
                triple_sample_disagreements=dis3, known_borderline=border, n_cases_checked=39 + 741 + len(samp3))

def s_t6():
    vals = {d: sc.chi2_crit(d) for d in (1, 10, 77, 132, 200)}
    z185, z1 = sc.sidak_z(185), sc.sidak_z(1)
    return dict(pass_=bool(sc.chi2_crit(sc.M - sc.NST) == g.J_CRIT and 4.02 < z185 < 4.05 and abs(z1 - 2.5758293035) < 1e-6), crit=vals, J_CRIT=g.J_CRIT,
                sidak_z_m185=z185, sidak_z_m1=z1, note='z_Šidák(185; %1) ≈ 4,03–4,04 (sözleşme §6.6); m = 1 → iki yanlı %1 normal kritik değeri')

def t7_schema(sample):
    """T7: pozitif; negatif 1 = girdiye 'alpha' eklenmiş npz; negatif 2 = izin listesine yasak ad eklenmiş geçici şema kopyası; negatif 3 = κ ekli etiket sütunu;
    negatif 4 = tamlık ihlali; içerik sınaması NaN'a duyarlı (DoS ve saldırılı kayıtlar dahil); kimlik sütunu record_id yasak listede ve dosyada var."""
    schema = sc.load_schema_39()
    cols = list(np.load(P('features_codetest.npz'), allow_pickle=False).files)
    pos = sc.t7_check_39(cols, schema, sc.A_FIELDS); pos_b = sc.t7_check_39(cols, schema, sc.B_FIELDS)
    with np.load(P('features_codetest.npz'), allow_pickle=False) as f: d = {k: f[k] for k in f.files}
    d['alpha'] = np.zeros(len(d['J'])); np.savez_compressed(P('features_with_alpha.npz'), **d)
    neg1 = sc.t7_check_39(list(np.load(P('features_with_alpha.npz'), allow_pickle=False).files), schema, sc.A_FIELDS)
    raw = json.load(open(sc.SCHEMA_PATH, encoding='utf-8')); raw['allow_primary'] = raw['allow_primary'] + ['dos']
    json.dump(raw, open(P('schema_negative_forbidden_in_allow.json'), 'w', encoding='utf-8'))
    neg2 = sc.t7_check_39(cols, sc.load_schema_39(P('schema_negative_forbidden_in_allow.json')), sc.A_FIELDS)
    d2 = dict(d); d2.pop('alpha'); d2[f"y_star__{schema['kappa_order'][0]}"] = np.zeros(len(d2['J'])); np.savez_compressed(P('features_with_kappa_label.npz'), **d2)
    neg3 = sc.t7_check_39(list(np.load(P('features_with_kappa_label.npz'), allow_pickle=False).files), schema, sc.A_FIELDS)
    raw2 = json.load(open(sc.SCHEMA_PATH, encoding='utf-8')); raw2['forbid']['meta'] = [x for x in raw2['forbid']['meta'] if x != 'dos_rate']
    json.dump(raw2, open(P('schema_negative_incomplete_forbid.json'), 'w', encoding='utf-8'))
    neg4 = sc.t7_check_39(cols, sc.load_schema_39(P('schema_negative_incomplete_forbid.json')), sc.B_FIELDS)
    recs = list(sample['recs_obj'])
    for c in CTX['clean200'][:6]:
        for fam in ('C2-F', 'C3', 'C2-R', 'D1', 'D2', 'D3'):
            r, _ = sc.build_derivative(c, byop[c['op_id']], fam, CTX['ctx']); recs.append(r)
    cont = sc.content_check_nan([r for r in recs if r['se_code'] != ''])
    bad = dict(sample['recs_obj'][0]); bad['z'] = np.array(bad['z'], float).copy(); bad['z'][3] += 1e-3
    cont_neg = sc.content_check_nan([bad])
    sizes = dict(primary=len(schema['allow_primary']), secondary=len(schema['allow_secondary']))
    ok = (pos['pass_'] and pos_b['pass_'] and not neg1['pass_'] and not neg2['pass_'] and not neg3['pass_'] and not neg4['pass_'] and cont['pass_']
          and not cont_neg['pass_'] and sizes == dict(primary=11, secondary=12) and 'kappa_id' not in schema['allow_primary'])
    return dict(pass_=bool(ok), positive=pos, positive_b_fields=pos_b, negative_alpha_column=neg1, negative_forbidden_in_allow=neg2,
                negative_kappa_label_column=neg3, negative_completeness=neg4, content=cont, content_negative_fails=not cont_neg['pass_'],
                allow_sizes=sizes, schema_version=schema.get('version'), schema_sha=schema['sha'])

def s_t8(n=120):
    bad = 0; k = 0
    recs = CTX['clean200'][::20][:10]
    for c in recs:
        x0 = np.array(c['x_hat'], float); u = upath(c['op_id'])
        for s in range(n // 10):
            tgt = float(rk(7, k).choice(CTX['ctx'].mags)); k += 1
            r1 = rk(31, 2, k, 0, 0, 1); r2 = rk(31, 2, k, 0, 0, 1)
            a1, l1, t1 = g.attack_stealthy(x0, u, tgt, r1)
            a2, l2, t2, rs = sc.attack_stealthy_masked(x0, u, tgt, r2, 'full', POOL)
            same = bool(np.array_equal(a1, a2) and l1 == l2 and t1 == t2 and r1.bit_generator.state == r2.bit_generator.state)
            bad += int(not same)
    return dict(pass_=bad == 0, n=k, mismatches=bad)

def s_t9(base):
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); rows = []
    for s in range(300):
        r = rk(31, 4, s)
        a, l, tb, rs = sc.attack_stealthy_masked(xh, u, float(np.median(CTX['ctx'].mags)), r, 'angle', POOL)
        if rs is None: rows.append(bool(np.all(a[:sc.NB] == 0) and np.all(a[sc.ZI] == 0) and np.linalg.norm(a[:sc.M] / sc.SIG[:sc.M]) > 0))
        if len(rows) >= 30: break
    e2e = []
    for c in CTX['clean200'][:60]:
        r, _ = sc.build_derivative(c, byop[c['op_id']], 'C2-V', CTX['ctx'])
        if r['feasible'] == 1: e2e.append(bool(np.all(np.array(r['a'])[:sc.NB] == 0) and np.all(np.array(r['a'])[sc.ZI] == 0) and np.array(r['c'])[sc.NB - 1:].max() == 0 == np.array(r['c'])[sc.NB - 1:].min()))
    return dict(pass_=bool(len(rows) >= 10 and all(rows) and e2e and all(e2e)), n_attacks=len(rows), n_e2e=len(e2e), all_V_zero=bool(all(rows)))

_C2R = {}
def c2r_of(c):
    k = c['record_id']
    if k not in _C2R: _C2R[k] = sc.build_derivative(c, byop[c['op_id']], 'C2-R', CTX['ctx'])
    return _C2R[k]

def s_t10():
    rows = []; trie = []; viol = 0; reasons = {}; sizes = {}
    for c in CTX['clean200']:
        r, lg = c2r_of(c)
        rows.append(int(r['feasible'])); trie.append(int(r['n_tries']))
        sz = len(json.loads(r['access_rtus'])); sizes[sz] = sizes.get(sz, 0) + 1
        if r['feasible'] == 1:
            supp = np.where(np.array(r['a']) != 0)[0]
            if not np.all(np.isin(g.RTU[supp], json.loads(r['access_rtus']))): viol += 1
        else: reasons[r['feasible_reason']] = reasons.get(r['feasible_reason'], 0) + 1
    ok = int(sum(rows)); ntry = int(sum(trie))
    return dict(pass_=bool(viol == 0 and set(sizes) <= set(sc.C2R_SIZES) and len(sizes) >= 2), n=len(rows), accepted=ok, rate=float(ok / len(rows)), per_try_rate=float(ok / max(1, ntry)),
                tries=ntry, supp_not_in_access=viol, infeasible_reasons=reasons, r_sizes=sizes, note='önceden kayıtlı: oran raporlanır, eşik yok (Ek S-b §3.2; sözleşme §6.2: sonuca bakılarak değiştirilmez)')

def s_t11():
    """op_id yapısı (S-T11): pilot noktaları + 120 grup × 5 çapa × 6 pidx sentetik kimlik listesi (değer okunmaz)."""
    ok = True; seen = set()
    for p in PTS:
        gid, did, pi = sc.split_op(p['op_id']); ok &= (gid == int(p['group_id']) and did == int(p['dispatch_id']) and pi == sc.pidx_of(p['op_id']))
        ok &= p['op_id'] not in seen; seen.add(p['op_id'])
    suffix = ['', '_drift0', '_loadstep1', '_loadstep2', '_loadstep3', '_n14']; syn = {}
    for gid in range(st.N_GROUPS):
        for did in range(5):
            for j, sf in enumerate(suffix):
                op = f'g{gid}_d{did}{sf}'; ok &= (sc.split_op(op) == (gid, did, j) and sc.pidx_of(op) == j); ok &= op not in syn; syn[op] = (gid, did, j)
    ok &= len(syn) == 3600
    errs = 0
    for bad in ('g1_d0_foo0', 'x', 'g1_d0_drift'):
        try: sc.pidx_of(bad)
        except ValueError: errs += 1
    exp = dict(zip(['g0_d0', 'g0_d0_drift0', 'g0_d0_loadstep1', 'g0_d0_loadstep2', 'g0_d0_loadstep3', 'g0_d0_n14'], range(6)))
    ok &= all(sc.pidx_of(k) == v for k, v in exp.items()) and errs == 3
    return dict(pass_=bool(ok), n_pilot=len(seen), n_synthetic=len(syn))

def s_t12(base):
    """C2-R tek baralı hedef: 'tb' kipinde 38 bara sınıfı (sözleşme §6.6: 30'u null_space_trivial) tam eşleşir; örnekler 30→2, 31→6, 32→10, 33→19, 35→22; etkisiz c_A=1 kaydı yok."""
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); got = {}
    for b in POOL:
        a, l, tb, reason = sc.attack_stealthy_masked(xh, u, 5.0, rk(31, 3, b, 0), 'tb', [b]); got[lab(b)] = (reason == 'null_space_trivial')
    triv = sorted(k for k, v in got.items() if v); nontriv = sorted(k for k, v in got.items() if not v)
    ex_ok = all(got.get(l) for l in TRIVIAL_EXAMPLES)
    n_ca = 0; ineffective = 0
    for c in CTX['clean200'][:60]:
        for fam in ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3'):
            r, _ = sc.build_derivative(c, byop[c['op_id']], fam, CTX['ctx'])
            if r['feasible'] == 1 and r['c_A'] == 1:
                n_ca += 1; nrm = float(np.linalg.norm(np.array(r['a'])[:sc.M] / sc.SIG[:sc.M]))
                if not (nrm >= 0.9 * float(r['target_magnitude']) > 0): ineffective += 1
    return dict(pass_=bool(ex_ok and triv == TRIVIAL_LABELS and nontriv == NONTRIVIAL_LABELS and ineffective == 0 and n_ca > 0),
                trivial=triv, nontrivial=nontriv, contract_trivial=TRIVIAL_LABELS, contract_nontrivial=NONTRIVIAL_LABELS, examples=TRIVIAL_EXAMPLES,
                n_cA_checked=n_ca, ineffective=ineffective)

def s_t13(base):
    xh = np.array(base['x_hat'], float); u = upath(base['op_id']); a = None
    for s in range(50):
        aa, l, tb, rs = sc.attack_stealthy_masked(xh, u, 5.0, rk(31, 2, s, 3), 'full', POOL)
        if rs is None: a = (aa, l); break
    if a is None: return dict(pass_=False, why='ret edilmeyen saldırı bulunamadı')
    aa, l = a; r0, n0 = sc.attack_reject_reason(aa, l, 5.0)
    r1, n1 = sc.attack_reject_reason(2 * aa, l, 5.0); r2, n2 = sc.attack_reject_reason(aa, 2e-4, 5.0)
    forced = []
    for tgt in (50.0, 200.0, 1000.0, 5000.0, 20000.0, 1e5, 1e6):             # bant dışına zorlanan hedefler (doğrusal olmama)
        for s in range(6):
            try: rs = sc.attack_stealthy_masked(xh, u, tgt, rk(31, 2, s, 1, 1), 'full', POOL)[3]
            except Exception as e: rs = f'exc:{type(e).__name__}'
            forced.append(rs)
    real = sc.attack_stealthy_masked; c = CTX['clean200'][0]; out = {}
    def forced_run(reason, k):
        cnt = [0]
        def stub(x0, u, target, rng, mode, pool, with_c=False, hz=None):
            cnt[0] += 1
            if cnt[0] <= k:
                rng.integers(1, 4); rng.choice(pool, 1, replace=False)          # akışı ilerlet
                return np.ones(len(g.KIND)), 1.0, [1], reason, np.zeros(sc.NST)
            return real(x0, u, target, rng, mode, pool, with_c=with_c, hz=hz)
        sc.attack_stealthy_masked = stub
        try: r, lg = sc.build_derivative(c, byop[c['op_id']], 'C2-F', CTX['ctx'])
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
    """DoS ve D3 kuralları (D1 sanal kanal düşmez, en az 1 kayıp; D3 muaf kanallar). Gözlemlenemezlik oranı (yalnız eğitim, bilgi): D1 p=0,30 ve D2 en büyük k."""
    d1 = []; d3 = []; rates = set(); u_d1 = [0, 0]; u_d2 = [0, 0]
    for c in CTX['clean200'][:80]:
        p = byop[c['op_id']]
        r, _ = sc.build_derivative(c, p, 'D1', CTX['ctx']); m = np.asarray(r['mask_avail'], bool); rates.add(round(float(r['dos_rate']), 2))
        d1.append(bool((~m).any() and m[sc.ZI].all() and np.isnan(np.asarray(r['z'], float)[~m]).all()))
        if abs(r['dos_rate'] - 0.30) < 1e-12: u_d1[0] += 1; u_d1[1] += int(r['se_code'] == 'unobservable')
        r2, _ = sc.build_derivative(c, p, 'D2', CTX['ctx'])
        if len(json.loads(r2['rtu_lost'])) == sc.D2_K_MAX: u_d2[0] += 1; u_d2[1] += int(r2['se_code'] == 'unobservable')
        r3, _ = sc.build_derivative(c, p, 'D3', CTX['ctx'])
        if r3['feasible'] == 1:
            m3 = np.asarray(r3['mask_avail'], bool); a = np.array(r3['a']); d3.append(bool((~m3).any() and not np.any(a[~m3] != 0) and m3[sc.ZI].all()))
    return dict(pass_=bool(all(d1) and d3 and all(d3) and rates <= {0.05, 0.1, 0.2, 0.3} and len(rates) >= 3), rates=sorted(rates), n_d1=len(d1), n_d3=len(d3),
                unobservable_d1_p030=dict(n=u_d1[0], unobs=u_d1[1]), unobservable_d2_kmax=dict(n=u_d2[0], unobs=u_d2[1], thr=sc.D2_STOP_THR),
                note='eşikler (D1 p=0,30 > %10; D2 k=4 > %15) yalnız eğitim kayıtlarında ön ölçüm; aşılırsa eğitim kanıtı → kullanıcı → yeni sözleşme sürümü (§6.5)')

def s_t15_c3():
    """C3 kabul oranı ön ölçümü (yalnız eğitim; sözleşme §2.2 madde 10 ve §6.3): rapor; c = 0 her ham x̂'te geçer."""
    acc = []; first = {}; c0 = []
    for c in CTX['clean200']:
        if c['se_code'] != 'ok': continue
        p = byop[c['op_id']]; u = np.array(p['u'], float); xh = np.array(c['x_hat'], float); zc = np.array(c['z_clean'], float)
        c0.append(bool(sc.c3_check(xh, np.zeros(sc.NST), u, zc)[0]))
        r, lg = sc.build_derivative(c, p, 'C3', CTX['ctx']); acc.append(int(r['feasible']))
        if r['feasible'] != 1: first[r['first_violation']] = first.get(r['first_violation'], 0) + 1
    return dict(pass_=bool(all(c0) and acc), n=len(acc), accept_rate=float(np.mean(acc)) if acc else None, c0_all_pass=bool(all(c0)),
                first_violation_hist=dict(sorted(first.items(), key=lambda kv: -kv[1])[:15]),
                note='eşik %50 (test dışı ilk 500 C3 kaydı; S-b39 duman koşusunda ölçülür); %50 altı ise: yalnız eğitim kanıtı → kullanıcı kararı → yeni sözleşme sürümü (§6.3; en çok bir kez)')

def s_c3_rules():
    """c3_rules39.json: vakadan üretilen kurallarla aynı; sözleşme §6.3 tablosuyla uyumlu (CONTRACT_GEN, sınıflar)."""
    gen = json.loads(json.dumps(sc.c3_rules())); fp = sc.C3_RULES_PATH
    json.dump(gen, open(P('c3_rules39_generated.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    on_disk = json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else None
    mm = sc.contract_mismatches()
    return dict(pass_=bool(on_disk == gen and not mm), file_equals_generated=bool(on_disk == gen), contract_mismatches=mm, file_sha=st.file_sha(fp) if os.path.exists(fp) else None,
                n_load_pure=len(sc.LOAD_PURE), mixed=[lab(b) for b in sc.MIXED], gen_pure=[lab(b) for b in sc.GEN_PURE],
                note='gate bu dosyayı sözleşme §6.3 tablosuyla ayrıca karşılaştırır; audit_static39.py tabloyu bağımsız elle taşır')

def s_a39_a39_decisions():
    """A39-1 (|R| ∈ {8..11}) ve A39-2 (k ∈ {2,4}; eşik %15) kayıtlı değerleri ve D1 eşiği."""
    return dict(pass_=bool(sc.C2R_SIZES == (8, 9, 10, 11) and sc.D2_K == (2, 4) and sc.D2_STOP_THR == 0.15 and sc.D1_STOP_THR == 0.10 and sc.D_STOP_MIN_N == 100
                           and sc.SEED == 20261105 and st.N_GROUPS == 120),
                C2R_SIZES=list(sc.C2R_SIZES), D2_K=list(sc.D2_K), D2_STOP_THR=sc.D2_STOP_THR, D1_STOP_THR=sc.D1_STOP_THR, seed=sc.SEED)

def s_failclosed():
    """Fail-closed (sözleşme §10; IEEE14 gate dersleri): kilit/onay eki yok ya da bozuk → SystemExit; --approved yok → sıfırdan farklı çıkış; sentetik pozitif eki geçer, bir alan bozulunca durur."""
    tmp = P('failclosed'); os.makedirs(tmp, exist_ok=True); res = {}
    def raises(fn):
        try: fn(); return False
        except SystemExit: return True
    old_cfg, old_stage, old_out, old_smoke = st.CFG, st.STAGE, st.OUT, st.SMOKE
    try:
        st.configure(['--stage', 'a', '--runs-root', os.path.join(tmp, 'runs'), '--lock', os.path.join(tmp, 'yok_kilit.json'), '--annex', os.path.join(tmp, 'yok_ek.json')])
        res['lock_missing'] = raises(lambda: st.verify_lock_file(st.CFG.lock))
        res['annex_missing'] = raises(lambda: st.verify_annex('a', 'x'))
        bad_lock = os.path.join(tmp, 'lock_bad.json'); open(os.path.join(tmp, 'f.txt'), 'w').write('x')
        json.dump(dict(sha256={'on_kayit/__yok__.md': '0' * 64}), open(bad_lock, 'w'))
        res['lock_missing_file'] = raises(lambda: st.verify_lock_file(bad_lock))
        json.dump(dict(sha256={}), open(bad_lock, 'w')); res['lock_empty_sha'] = raises(lambda: st.verify_lock_file(bad_lock))
        # sentetik pozitif onay eki: bu kod sürümünün SHA'ları + sahte kod sınaması raporu (geçici runs kökünde)
        fake_ct = os.path.join(tmp, 'runs', st.CODETEST_TAG + V8); os.makedirs(fake_ct, exist_ok=True)
        ctm = dict(generator_version=V, **{k: st.file_sha(os.path.join(PROJ, rel)) for k, rel in st.CT_CROSS})
        json.dump(dict(all_pass=True, manifest=ctm), open(os.path.join(fake_ct, 'report.json'), 'w'))
        lock_sha = 'a' * 64
        card_rel = 'on_kayit/IEEE39_VERI_SOZLESMESI.md'                                   # sentetik koşu kartı (var olan bir on_kayit dosyası)
        A = dict(stage='a', kod_sha256={r: st.file_sha(os.path.join(PROJ, r)) for r in st.REQUIRED_CODE}, sozlesme_sha256=st.file_sha(st.CFG.contract), lock_sha256=lock_sha,
                 kodtest_rapor_sha256=st.file_sha(os.path.join(fake_ct, 'report.json')), butce_s=3600, hiz_olcumu='sentetik', sorumlu='sınama', donanim='sınama',
                 kullanici_onay_tarihi='sınama', kosu_karti=dict(path=card_rel, sha256=st.file_sha(os.path.join(PROJ, card_rel))),
                 pip_freeze_sha256=st.pip_freeze_sha(st.pip_freeze_text()))
        ap = os.path.join(tmp, 'annex.json'); json.dump(A, open(ap, 'w')); st.CFG.annex = ap
        res['annex_positive'] = not raises(lambda: st.verify_annex('a', lock_sha))
        def corrupt(mut, stage='a', lsha=lock_sha):
            B = json.loads(json.dumps(A)); mut(B); json.dump(B, open(ap, 'w')); r = raises(lambda: st.verify_annex(stage, lsha)); json.dump(A, open(ap, 'w')); return r
        res['annex_bad_code_sha'] = corrupt(lambda B: B['kod_sha256'].__setitem__('generator/static39.py', '0' * 64))
        res['annex_missing_code_entry'] = corrupt(lambda B: B['kod_sha256'].pop('generator/audit_static39.py'))
        res['annex_empty_code_dict'] = corrupt(lambda B: B.__setitem__('kod_sha256', {}))
        res['annex_wrong_lock_sha'] = raises(lambda: st.verify_annex('a', 'b' * 64))
        res['annex_wrong_stage'] = corrupt(lambda B: B.__setitem__('stage', 'b'))
        res['annex_bad_budget'] = corrupt(lambda B: B.__setitem__('butce_s', 0))
        res['annex_budget_above_cap_a'] = corrupt(lambda B: B.__setitem__('butce_s', st.BUDGET_CAP['a'] + 1))
        res['annex_budget_at_cap_ok'] = not corrupt(lambda B: B.__setitem__('butce_s', st.BUDGET_CAP['a']))
        res['annex_card_sha_bad'] = corrupt(lambda B: B['kosu_karti'].__setitem__('sha256', '0' * 64))
        res['annex_card_outside_on_kayit'] = corrupt(lambda B: B['kosu_karti'].__setitem__('path', 'generator/static39.py'))
        res['annex_card_path_traversal'] = corrupt(lambda B: B['kosu_karti'].__setitem__('path', 'on_kayit/../generator/static39.py'))
        res['annex_card_missing'] = corrupt(lambda B: B.pop('kosu_karti'))
        res['annex_pip_freeze_sha_bad'] = corrupt(lambda B: B.__setitem__('pip_freeze_sha256', '0' * 64))
        res['annex_pip_freeze_missing'] = corrupt(lambda B: B.pop('pip_freeze_sha256'))
        def stale_ct():
            rp = os.path.join(fake_ct, 'report.json'); old = open(rp).read(); bad_m = dict(ctm, audit_sha='0' * 64); json.dump(dict(all_pass=True, manifest=bad_m), open(rp, 'w'))
            B = json.loads(json.dumps(A)); B['kodtest_rapor_sha256'] = st.file_sha(rp); json.dump(B, open(ap, 'w'))
            r = raises(lambda: st.verify_annex('a', lock_sha)); open(rp, 'w').write(old); json.dump(A, open(ap, 'w')); return r
        res['annex_codetest_report_stale_audit_sha'] = stale_ct()
        res['annex_bad_codetest_sha'] = corrupt(lambda B: B.__setitem__('kodtest_rapor_sha256', '0' * 64))
        res['annex_stage_b_rejected'] = raises(lambda: st.verify_annex('b', lock_sha))
    finally:
        st.CFG, st.STAGE, st.OUT, st.SMOKE = old_cfg, old_stage, old_out, old_smoke
    # --approved yok ve kilit yok: alt süreçler (smoke dışı) sıfırdan farklı çıkış verir, çıktı klasörü oluşmaz
    base = [sys.executable, '-X', 'utf8', os.path.join(ROOT, 'static39.py'), '--runs-root', os.path.join(tmp, 'runs'), '--lock', os.path.join(tmp, 'yok_kilit.json'), '--annex', os.path.join(tmp, 'yok_ek.json')]
    r_noappr = subprocess.run(base + ['--stage', 'a'], capture_output=True, text=True, encoding='utf-8', errors='replace'); r_nolock = subprocess.run(base + ['--stage', 'a', '--approved'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    r_nolock_smoke = subprocess.run(base + ['--stage', 'a', '--smoke', '1'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    res['no_approved_exit_nonzero'] = r_noappr.returncode != 0; res['no_lock_exit_nonzero'] = r_nolock.returncode != 0; res['smoke_no_lock_exit_nonzero'] = r_nolock_smoke.returncode != 0
    res['no_out_dir_created'] = not glob_any(os.path.join(tmp, 'runs'), 'ieee39_static_a_*')
    return dict(pass_=bool(all(res.values())), checks=res, stderr_tail=dict(no_approved=r_noappr.stderr[-200:], no_lock=r_nolock.stderr[-200:]))

def glob_any(d, pat):
    import glob
    return bool(glob.glob(os.path.join(d, pat)))

def s_env():
    """Ortam: BLAS = 1 (§9), -O yok (§2.2 madde 12), gen_core39 SHA, kural/şema dosyaları, Python/numpy sürümü kaydı."""
    return dict(pass_=bool(all(os.environ.get(v) == '1' for v in sc.BLAS_VARS) and __debug__ and st.file_sha(os.path.join(ROOT, 'gen_core39.py')) == st.GEN_CORE_SHA
                           and os.path.exists(sc.SCHEMA_PATH) and os.path.exists(sc.C3_RULES_PATH)),
                blas={v: os.environ.get(v) for v in sc.BLAS_VARS}, debug=bool(__debug__), python=platform.python_version(), numpy=np.__version__)

def s_t16(clean):
    """T16 (S-a biçimi): 2 bozulmuş başlangıç (V ~ U[0,95; 1,05], θ ~ U[−0,1; 0,1]); yakınsayanlarda en büyük fark < 1e-4. Kod sınaması anahtarı (998, 16)."""
    rep = st.t16(clean, byop, (998, 16), 40)
    rep['note'] = 'kondisyon ≈ 1e10 (σ=1e-4 sanal ölçümler): bozulmuş başlangıçlardan yakınsamama sayısı raporlanır (nonconv_from_perturbed)'
    return rep

def _cpu():
    try:
        import psutil
        return dict(cpu_percent=psutil.cpu_percent(interval=0.5), n_logical=psutil.cpu_count(), avail_mem_gb=round(psutil.virtual_memory().available / 1e9, 2))
    except Exception as e: return dict(error=repr(e))

N_SPEED_PTS, N_SPEED_NOISE = 6, 4                     # hız ölçümü: 6 eğitim noktası × 4 gürültü = 24 temiz kayıt; her biri için 9 türev

def s_speed():
    """B2 (sözleşme §9: hız S-kod kod sınamasında ölçülür; bütçe ölçülen hızla kayda geçer): clean_record sn/kayıt, build_derivative sn/aile (eğitim kayıtları),
    T13b alt süreç maliyeti (S-T7 çocuk süresinden), S-a39 (14.400 temiz kayıt) ve S-b39 (129.600 türev) tahmini. Yalnız rapor; ölçüt yok.
    Tahmin DOĞRUDAN geçerli değildir: ölçüm sırasındaki makine yükü kaydedilir (başka bir koşu sürüyorsa süreler şişer); gerçek koşu onayı öncesi yeniden ölçülür."""
    train = sorted(PTS, key=lambda p: p['op_id']); step = max(1, len(train) // N_SPEED_PTS); pick = train[::step][:N_SPEED_PTS]
    load0 = _cpu(); ctx = CTX['ctx']
    t = time.perf_counter(); clean = [sc.clean_record(p, k) for p in pick for k in range(N_SPEED_NOISE)]; t_clean = (time.perf_counter() - t) / len(clean)
    fam_t = {f: 0.0 for f in FAMS}; deriv = []; scan_t = 0.0
    for c in clean:
        p = byop[c['op_id']]
        for fam in FAMS:
            t = time.perf_counter(); r, lg = sc.build_derivative(c, p, fam, ctx); fam_t[fam] += time.perf_counter() - t; deriv.append(r)
    nd = len(clean)
    sec_fam = {f: v / nd for f, v in fam_t.items()}; t_deriv_all = float(sum(sec_fam.values()))
    CTX['deriv'] = deriv
    t = time.perf_counter()                               # b_scan'in kayıt başına yapısal denetim maliyeti (yaklaşık: telemetri + C3 + 2 hx)
    for r, c in zip(deriv, [c for c in clean for _ in FAMS]):
        u = np.array(byop[r['op_id']]['u'], float); a = np.asarray(r['a'], float); zc = np.asarray(r['z_clean'], float)
        if r['feasible'] == 1 and r['c_A'] == 1:
            at = a.copy(); at[sc.M:] = 0.0; sc.apply_telemetry_T1(at, zc)
            if r['attack_family'] == 'C3': sc.c3_check(np.asarray(c['x_hat'], float), np.asarray(r['c'], float), u, zc, a=a)
        if r['se_code'] == 'ok': g.hx(np.asarray(r['x_hat'], float), u)
    t_scan = (time.perf_counter() - t) / len(deriv)
    t = time.perf_counter(); [g.wls(np.array(p['h_true'], float)[:sc.M], np.array(p['u'], float)) for p in pick]; t_t2 = (time.perf_counter() - t) / len(pick)
    t = time.perf_counter(); [sc.wls_masked(np.array(c['z'], float), np.array(byop[c['op_id']]['u'], float), np.ones(len(g.KIND), bool), x0=np.r_[np.zeros(sc.NB - 1), np.ones(sc.NB)]) for c in clean[:10]]
    t_wm = (time.perf_counter() - t) / 10
    cw = (CTX.get('t7') or {}).get('child_wall_s')           # S-T7 çocuk süreci: 2 çapa × (4 temiz + 36 türev) = 80 kayıt + başlangıç
    child = None
    if cw:
        cmean = float(np.mean(cw)); startup = max(0.0, cmean - 2 * N_SPEED_NOISE * (t_clean + t_deriv_all))
        child = dict(child_wall_mean_s=cmean, startup_est_s=startup, t13b_a_s=startup + 40 * t_clean, t13b_b_s=startup + 40 * (t_clean + t_deriv_all))
    NA, NBREC = 14400, 129600
    comp_a = dict(clean_records=NA * t_clean, T2_points=3600 * t_t2, T16=400 * t_wm, T13b=(child or {}).get('t13b_a_s'))
    comp_b = dict(derivatives=NBREC / 9 * t_deriv_all, scan_and_export=NBREC * t_scan, T16=400 * t_wm, T13b=(child or {}).get('t13b_b_s'))
    tot_a = float(sum(v for v in comp_a.values() if v is not None)); tot_b = float(sum(v for v in comp_b.values() if v is not None))
    est = dict(S_a39=dict(n_records=NA, components_s=comp_a, total_s=tot_a, total_h=tot_a / 3600, cap_h=st.BUDGET_CAP['a'] / 3600, fits_cap=bool(tot_a <= st.BUDGET_CAP['a'])),
               S_b39=dict(n_records=NBREC, components_s=comp_b, total_s=tot_b, total_h=tot_b / 3600, cap_h=st.BUDGET_CAP['b'] / 3600, fits_cap=bool(tot_b <= st.BUDGET_CAP['b'])))
    return dict(pass_=bool(len(clean) > 0 and len(deriv) > 0 and t_clean > 0), n_clean_timed=len(clean), n_derivatives_timed=len(deriv), sec_per_clean_record=t_clean,
                sec_per_family=sec_fam, sec_per_clean_record_all_families=t_deriv_all, sec_per_scan_record=t_scan, sec_per_T2_point=t_t2, sec_per_wls_masked=t_wm,
                t13b_child=child, estimates=est, machine_load_before=load0, machine_load_after=_cpu(),
                note='tek süreç, BLAS = 1, eğitim kayıtları; S-b tahmini 9 türev × 14.400 temiz kayıt + yapısal tarama; indeks/yeniden yükleme ve durdurma yan maliyetleri dahil değildir; '
                     'ölçüm başka bir koşu sürerken yapıldıysa şişmiş olabilir (machine_load)')

def s_t16_b():
    """T16 S-b biçimi (yalnız RAPOR; ölçüt yok; kullanıcı kararı için kanıt — A-16): eğitim saldırılı + DoS kayıtlarında (feasible = 1, se_code = ok) 2 bozulmuş başlangıç;
    max|Δx̂| dağılımı ve yerel en küçük vakaları (fark > 1e-4); bozulmuş başlangıç çözümünün J'si düz başlangıçtan düşükse ayrıca sayılır."""
    recs = [r for r in CTX.get('deriv', []) if r['feasible'] == 1 and r['se_code'] == 'ok']
    r16 = rk(998, 17); rows = []; nonconv = 0
    for r in recs:
        u = upath(r['op_id']); mask = np.asarray(r['mask_avail'], bool); xh = np.asarray(r['x_hat'], float)
        for _ in range(2):
            x0 = np.r_[r16.uniform(-0.1, 0.1, sc.NB - 1), r16.uniform(0.95, 1.05, sc.NB)]
            s_ = sc.wls_masked(np.array(r['z'], float), u, mask, x0=x0)
            if s_['se_code'] != 'ok': nonconv += 1; continue
            dx = np.abs(s_['x_hat'] - xh)
            rows.append(dict(record_id=r['record_id'], family=r['attack_family'], m_avail=int(mask[:sc.M].sum()), max_diff=float(dx.max()), argmax=int(dx.argmax()),
                             J_perturbed=float(s_['J']), J_flat=float(r['J']), lower_J=bool(s_['J'] < float(r['J']) - 1e-9)))
    md = np.array([x['max_diff'] for x in rows]); loc = [x for x in rows if x['max_diff'] > 1e-4]
    return dict(pass_=bool(len(rows) > 0), report_only=True, n_records=len(recs), n_trials=len(rows), nonconv_from_perturbed=nonconv,
                max_diff_quantiles={f'p{p_}': float(np.percentile(md, p_)) for p_ in (50, 90, 99, 100)} if md.size else {},
                n_local_minimum_cases=len(loc), local_minimum_rate=(len(loc) / len(rows)) if rows else None, n_lower_J_cases=int(sum(x['lower_J'] for x in loc)),
                by_family={f: sum(x['family'] == f for x in loc) for f in sorted({x['family'] for x in loc})}, cases=loc[:10],
                criterion_note='ölçüt değiştirilmedi (sözleşme §5.2: yakınsayanlarda max|Δx̂| < 1e-4); bu bölüm yalnız kullanıcı kararı için kanıttır (A-16)')

def main():
    global OUT, PILOT_DIR
    argv = sys.argv[1:]
    if '--repro-child' in argv:
        st.configure(argv); PILOT_DIR = st.argval(argv, '--pilot-dir'); repro_child(argv); return 0
    st.configure(argv)
    PILOT_DIR = st.argval(argv, '--pilot-dir')
    OUT = os.path.join(st.CFG.runs, 'ieee39_static_codetest_' + V8)
    if os.path.exists(OUT) and os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    os.makedirs(OUT, exist_ok=True)
    T0 = time.time()
    pd_ = load_pilot()
    train = sorted(PTS, key=lambda p: p['op_id'])
    ctx = sc.DerivCtx(sc.magnitude_pool(train)); CTX['ctx'] = ctx
    base_pt = max([p for p in train if p['event_type'] == 'none'], key=lambda p: float(p['slack_p'])); base = sc.clean_record(base_pt, 0)
    step = max(1, len(train) // 50); sel50 = train[::step][:50]
    CTX['clean200'] = [sc.clean_record(p, k) for p in sel50 for k in range(4)]
    open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(st.pip_freeze_text())       # kapı N3: ölümcül
    schema = sc.load_schema_39()
    for _f, _r in ((os.path.join(ROOT, 'gen_core39.py'), 'kod (SHA denetimi)'), (os.path.join(ROOT, 'static_core39.py'), 'kod (sınanan)'), (os.path.join(ROOT, 'static39.py'), 'kod (sınanan)'),
                   (os.path.join(ROOT, 'audit_static39.py'), 'kod (SHA denetimi)'), (os.path.abspath(__file__), 'kod (bu sınama)'), (sc.SCHEMA_PATH, 'özellik şeması 1.3.0-39'), (sc.C3_RULES_PATH, 'C3 kural dosyası')):
        logfile(_f, _r)
    man = dict(generator_version=V, gen_core39_sha=st.GEN_CORE_SHA, static_core39_sha=st.file_sha(os.path.join(ROOT, 'static_core39.py')), static39_sha=st.file_sha(os.path.join(ROOT, 'static39.py')),
               code_test_sha=st.file_sha(os.path.abspath(__file__)), audit_sha=st.file_sha(os.path.join(ROOT, 'audit_static39.py')), c3_rules_sha=st.file_sha(sc.C3_RULES_PATH),
               feature_schema_sha=schema['sha'], pilot_dir=pd_, pilot_points_sha=st.file_sha(os.path.join(pd_, 'points.json')), seed=sc.SEED, code_test_key_prefix=998, tds=0,
               n_pilot_points=len(PTS), splits_seen=sorted({p['split'] for p in PTS}), runs_root=st.CFG.runs, blas_threads={v: os.environ[v] for v in sc.BLAS_VARS},
               pip_freeze_sha256=st.pip_freeze_sha(open(P('env_pip_freeze.txt'), encoding='utf-8').read()) if os.path.exists(P('env_pip_freeze.txt')) else None,
               python=platform.python_version(), andes=g.andes.__version__, numpy=np.__version__, platform=platform.platform())
    jdump(man, 'manifest.json')
    T = {}
    def run(name, fn):
        t = time.time()
        try:
            r = fn(); T[name] = r
            log(name, r.get('pass_'), {k: v for k, v in r.items() if k in ('n', 'max_err', 'p', 'rate', 'accepted', 'mismatches', 'accept_rate')}, round(time.time() - t, 1), 's')
        except Exception as e:
            T[name] = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:]); log(name, 'HATA', e)
    run('S_ENV', s_env); run('S_C3_RULES', s_c3_rules); run('S_DECISIONS', s_a39_a39_decisions)
    run('S_T0', lambda: sc.s_t0_check(CTX['clean200'], byop, 50))
    S = None
    try: S = s_t1_sample()
    except Exception as e: T['S_T1'] = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:]); log('S_T1 HATA', e)
    if S is not None: run('S_T1', lambda: s_t1_full(S))
    run('S_T2', lambda: s_t2(base)); run('S_T3', lambda: s_t3(base)); run('S_T4', lambda: s_t4(base)); run('S_T5', s_t5); run('S_T6', s_t6)
    if S is not None: run('T7', lambda: t7_schema(S))
    else: T['T7'] = dict(pass_=False, error='S_T1 örneği yok')
    run('S_T8', s_t8); run('S_T9', lambda: s_t9(base)); run('S_T10', s_t10); run('S_T11', s_t11)
    run('S_T12', lambda: s_t12(base)); run('S_T13', lambda: s_t13(base)); run('S_T14', s_t14); run('S_T15_C3', s_t15_c3)
    run('S_T16', lambda: s_t16(CTX['clean200'])); run('S_FAILCLOSED', s_failclosed)
    # S-T7: iki ayrı süreçte tohum yeniden üretimi (2 eğitim çapası; temiz + 9 türev; 4 gürültü); süreçler sırayla
    try:
        anc = [p for p in train if p['event_type'] == 'none']; ops = [anc[0]['op_id'], anc[len(anc) // 2]['op_id']]
        o1, o2 = P('repro_1.json'), P('repro_2.json'); child_wall = []
        for o in (o1, o2):
            tc = time.perf_counter(); cmd = [sys.executable, '-X', 'utf8', os.path.abspath(__file__), '--repro-child', o] + ops
            if PILOT_DIR: cmd += ['--pilot-dir', PILOT_DIR]
            cmd += ['--runs-root', st.CFG.runs]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace'); child_wall.append(round(time.perf_counter() - tc, 2))
            if r.returncode != 0: raise RuntimeError(r.stderr[-1000:])
        h1, h2 = json.load(open(o1, encoding='utf-8')), json.load(open(o2, encoding='utf-8'))
        ctxh = {}
        for op in ops:
            for k in range(4):
                c = sc.clean_record(byop[op], k); ctxh[f'{op}:{k}:clean'] = sc.record_hash(c, sc.A_FIELDS)
                for fam in FAMS: ctxh[f'{op}:{k}:{fam}'] = sc.record_hash(sc.build_derivative(c, byop[op], fam, ctx)[0], sc.B_FIELDS)
        T['S_T7'] = dict(pass_=bool(h1['hashes'] == h2['hashes'] == ctxh and h1['generator_version'] == V and len(ctxh) == 2 * 4 * 10),
                         ops=ops, n_records=len(ctxh), n_processes=3, child_wall_s=child_wall)
    except Exception as e:
        T['S_T7'] = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:])
    log('S_T7', T['S_T7'].get('pass_'))
    CTX['t7'] = T['S_T7']
    run('S_SPEED', s_speed); run('S_T16_B', s_t16_b)
    T['_meta'] = dict(version=V, wall_s=round(time.time() - T0, 1), tds=0, n_train_points=len(train), n_clean200=len(CTX['clean200']),
                      magnitude_pool_n=len(ctx.mags), magnitude_pool_median=float(np.median(ctx.mags)), base_op=base_pt['op_id'])
    keys = [k for k in T if k.startswith('S_') or k == 'T7']
    rep = dict(manifest=man, tests=T, all_pass=bool(all(T[k].get('pass_') for k in keys)), n_tests=len(keys), speed=T.get('S_SPEED'), t16_b_report_only=T.get('S_T16_B'),
               wall_s=round(time.time() - T0, 1), tds=0, s_t10_c2r_acceptance=T.get('S_T10', {}).get('rate'), s_t15_c3_acceptance=T.get('S_T15_C3', {}).get('accept_rate'))
    jdump(rep, 'report.json')
    log('ÖZET', {k: T[k].get('pass_') for k in keys}, 'all_pass', rep['all_pass'], 'süre', rep['wall_s'])
    return 0 if rep['all_pass'] else 1

PILOT_DIR = None; OUT = ''
if __name__ == '__main__':
    sys.exit(main())
