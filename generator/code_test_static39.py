# IEEE39 statik adım kod sınaması: S-T0 … S-T15, T7 (pozitif + negatif), kural dosyası ve fail-closed sınamaları. TDS = 0. code_test_static.py'nin uyarlaması
# (sözleşme §6.6; IEEE39'a özgü sabit örnekler: S-T3, S-T5, S-T12).
# Yalnız EĞİTİM verisi: pilot koşusunun (runs/ieee39_pilot_v1/) points.json dosyası — hepsi split == 'train' olmak zorunda (başka bölme görülürse durur);
# S-T11 yalnız op_id yapısını (sentetik kimlik listesi) sınar, değer okunmaz. Üretim koşusunun girdilerine (ana/ek koşu, kilit) DOKUNMAZ.
#   python code_test_static39.py [--runs-root DIR] [--pilot-dir DIR]   → runs/ieee39_static_codetest_<sürüm8>/report.json (all_pass)
# Çıktı adı runs/ieee39_codetest_static_* ile karışmaz (ieee39_static_codetest_<sürüm8>). Rastgele çekilişlerde kendi öneki (998, …) kullanılır (§5.2).
# Bellek: tek süreç (S-T7 yeniden üretim alt süreçleri sırayla); ağır sınama sırası kök ajan kararıdır (çok süreçli iş yok).
#   --synth-only: pilot verisi gerektirmeyen sentetik sınamalar (S_ENV, S_C3_RULES, S_DECISIONS, S_T6, S_T16_RULE, S_AUDIT_T16, S_AUDIT_ACCESS, S_LOCK_ACCEPT, S_LOCK_CONSUMERS, S_SA_PATH, S_FAILCLOSED, S_WRITE_LOCK, S_LABELVAL);
#   S_T16_S8_REAL (yalnız tam kod sınaması; S8 gerçek veri regresyonu): runs/ieee39_static_b_smoke_1e2ab319 (yalnız eğitim) + runs/ieee39_full_v1/points.json gerekir; synth-only'de ÇALIŞMAZ.
#   çıktı report_synth_only.json (ONAY EKİNDE KULLANILAMAZ: report.json değildir, all_pass tam sınama anlamına gelmez). ANDES TDS çalıştırmaz (yalnız modül içe aktarımı).
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import sys
if not __debug__: raise SystemExit('code_test_static39: -O ile çalıştırılamaz (§2.2 madde 12)')
import json, ast, math, time, platform, subprocess, itertools, traceback, types, shutil, numpy as np
from scipy.stats import kstest, chi2
import gen_core39 as g
import static_core39 as sc
import static39 as st
import audit_static39 as au
import builtins
from fractions import Fraction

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
    import inspect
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
        s7_p = os.path.join(tmp, 'S7_sentetik.md'); open(s7_p, 'w', encoding='utf-8').write('sentetik S7'); st.CFG.s7 = s7_p           # gerçek S7 dosyası henüz yok; sentetik
        s8_p = os.path.join(tmp, 'S8_sentetik.md'); open(s8_p, 'w', encoding='utf-8').write('sentetik S8'); st.CFG.s8 = s8_p           # S8 (T16 kanonik sınıflama + sürüm son ekli adlar); sentetik
        res['annex_default_name_versioned'] = bool(os.path.basename(st.configure(['--stage', 'a']).annex) == f'IEEE39_STATIK_KOSU_ONAYI_a_{V8}.json' and os.path.basename(st.CFG.sa_lock) == f'analiz_kumesi_kilidi_ieee39_ek_Sa39_{V8}.json'
                                                    and os.path.basename(st.CFG.sb_lock) == f'analiz_kumesi_kilidi_ieee39_ek_Sb39_{V8}.json' and st.CFG.s8.endswith('IEEE39_SOZLESME_DEGISIKLIK_S8.md'))
        st.configure(['--stage', 'a', '--runs-root', os.path.join(tmp, 'runs'), '--lock', os.path.join(tmp, 'yok_kilit.json'), '--annex', os.path.join(tmp, 'yok_ek.json')]); st.CFG.s7 = s7_p; st.CFG.s8 = s8_p
        A = dict(stage='a', kod_sha256={r: st.file_sha(os.path.join(PROJ, r)) for r in st.REQUIRED_CODE}, sozlesme_sha256=st.file_sha(st.CFG.contract), lock_sha256=lock_sha, s7_sha256=st.file_sha(s7_p), s8_sha256=st.file_sha(s8_p),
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
        def stale_ct(key='audit_sha'):
            rp = os.path.join(fake_ct, 'report.json'); old = open(rp).read(); bad_m = dict(ctm, **{key: '0' * 64}); json.dump(dict(all_pass=True, manifest=bad_m), open(rp, 'w'))
            B = json.loads(json.dumps(A)); B['kodtest_rapor_sha256'] = st.file_sha(rp); json.dump(B, open(ap, 'w'))
            r = raises(lambda: st.verify_annex('a', lock_sha)); open(rp, 'w').write(old); json.dump(A, open(ap, 'w')); return r
        res['annex_codetest_report_stale_audit_sha'] = stale_ct()
        res['annex_codetest_report_stale_combined_sha'] = stale_ct('combined_report39_sha'); res['annex_codetest_report_stale_verify_locks_sha'] = stale_ct('verify_locks39_sha')
        res['ct_cross_has_combined_and_verify_locks'] = bool({'combined_report39_sha', 'verify_locks39_sha'} <= {k for k, _ in st.CT_CROSS} and 'combined_report39_sha' in ctm and 'verify_locks39_sha' in ctm)
        res['annex_bad_codetest_sha'] = corrupt(lambda B: B.__setitem__('kodtest_rapor_sha256', '0' * 64))
        res['annex_stage_b_rejected'] = raises(lambda: st.verify_annex('b', lock_sha))
        res['annex_s7_sha_bad'] = corrupt(lambda B: B.__setitem__('s7_sha256', '0' * 64))
        res['annex_s7_field_missing'] = corrupt(lambda B: B.pop('s7_sha256'))
        st.CFG.s7 = os.path.join(tmp, 'S7_yok.md'); res['annex_s7_file_missing'] = raises(lambda: st.verify_annex('a', lock_sha)); st.CFG.s7 = s7_p
        res['annex_s8_sha_bad'] = corrupt(lambda B: B.__setitem__('s8_sha256', '0' * 64))
        res['annex_s8_field_missing'] = corrupt(lambda B: B.pop('s8_sha256'))
        st.CFG.s8 = os.path.join(tmp, 'S8_yok.md'); res['annex_s8_file_missing'] = raises(lambda: st.verify_annex('a', lock_sha)); st.CFG.s8 = s8_p
        res['annex_s8_is_required_field'] = bool("'s8_sha256'" in inspect.getsource(st.verify_annex) and 's8_sha=' in inspect.getsource(st.base_manifest))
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
    """T16 (S-a biçimi, S7 kuralı: st.t16 → t16_decide): 2 bozulmuş başlangıç (V ~ U[0,95; 1,05], θ ~ U[−0,1; 0,1]); aynı havza başlangıçlarında (|J_pert − J_flat| ≤ tol_J) max|Δx̂| < 1e-4 ve aşamada en az
    bir aynı havza başlangıcı; ayrı minimumlar tavanla (multimin ≤ floor(C_MAX_T16 · n_starts)) sınırlıdır. Kod sınaması anahtarı (998, 16); pass_ burada yalnız çekirdek sınamadır (tavan 400 başlangıçlık aşama boyutu içindir)."""
    rep = st.t16(clean, byop, (998, 16), 40)
    rep['pass_stage_rule'] = rep.get('pass_'); rep['pass_'] = bool(rep.get('core_pass'))           # tavan (1/100) 400 başlangıçlık aşama boyutu içindir; 80 başlangıçta tek ayrı minimum tavanı aşar → burada çekirdek sınama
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
    """T16 S-b biçimi (yalnız RAPOR; ölçüt yok; kullanıcı kararı için kanıt — A-16): eğitim saldırılı + DoS kayıtlarında (feasible = 1, se_code = ok) 2 bozulmuş başlangıç; sınıflama üretimdeki
    kuralla (st.t16_decide, S8): kanonik durum uzaklığı + |ΔJ| ≤ tol_J ⇒ aynı çözüm; aksi hâlde alt_low/alt_high/alt_equal; wrap_only/sign_only alias sayımı; tavan bilgi amaçlı (küçük örnekte aşama boyutu 400 değildir)."""
    recs = [r for r in CTX.get('deriv', []) if r['feasible'] == 1 and r['se_code'] == 'ok']
    r16 = rk(998, 17); rows = []; starts = []; nonconv = 0
    for r in recs:
        u = upath(r['op_id']); mask = np.asarray(r['mask_avail'], bool); xh = np.asarray(r['x_hat'], float); z = np.array(r['z'], float); jf = st.j_obj(xh, z, u, mask)
        for _ in range(2):
            x0 = np.r_[r16.uniform(-0.1, 0.1, sc.NB - 1), r16.uniform(0.95, 1.05, sc.NB)]
            s_ = sc.wls_masked(z, u, mask, x0=x0)
            if s_['se_code'] != 'ok': nonconv += 1; continue
            dx = np.abs(s_['x_hat'] - xh); jp = st.j_obj(s_['x_hat'], z, u, mask); dc, _raw, _sg = st.t16_dist(xh, s_['x_hat'])
            starts.append(dict(record_id=r['record_id'], J_pert=jp, J_flat=jf, x_hat=xh, x_start=s_['x_hat']))
            rows.append(dict(record_id=r['record_id'], family=r['attack_family'], m_avail=int(mask[:sc.M].sum()), max_diff=dc, argmax=int(dx.argmax()),
                             J_perturbed=jp, J_flat=jf, distinct_minimum=bool(not (dc < st.D_SAME and abs(jp - jf) <= st.TOL_J_REL * max(1.0, jf))), lower_J=bool(jp < jf)))
    dec = st.t16_decide(starts, len(recs), 0, nonconv)
    md = np.array([x['max_diff'] for x in rows]); loc = [x for x in rows if x['distinct_minimum']]
    return dict(pass_=bool(len(rows) > 0), report_only=True, n_records=len(recs), n_trials=len(rows), nonconv_from_perturbed=nonconv,
                core_pass=dec['core_pass'], alt_low=dec['alt_low'], alt_high=dec['alt_high'], alt_equal=dec['alt_equal'], wrap_only=dec['wrap_only'], sign_only=dec['sign_only'],
                multimin_low=dec['multimin_low'], multimin_high=dec['multimin_high'], n_starts=dec['n_starts'], allowed=dec['allowed'],
                max_rel_dJ_same_solution=dec['max_rel_dJ_same_solution'], max_diff_same_solution=dec['max_diff_same_solution'], pass_stage_rule=dec['pass_'],
                max_diff_quantiles={f'p{p_}': float(np.percentile(md, p_)) for p_ in (50, 90, 99, 100)} if md.size else {},
                n_local_minimum_cases=len(loc), local_minimum_rate=(len(loc) / len(rows)) if rows else None, n_lower_J_cases=int(sum(x['lower_J'] for x in loc)),
                by_family={f: sum(x['family'] == f for x in loc) for f in sorted({x['family'] for x in loc})}, cases=loc[:10],
                criterion_note='karar kuralı sözleşme değişikliği S8 (t16_decide): aynı çözüm = kanonik d < 1e-4 ∧ |ΔJ| ≤ 1e-6·max(1, J_flat); alt_low/alt_high/alt_equal; çekirdek: ≥ 1 aynı çözüm; tavan floor(0,01·n_starts) '
                               '(alt_equal dâhil); S8 dondurulmuş (on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md); bu bölüm yalnız rapordur (A-16)')

# ---------------------------------------------------------------- S7 / yedek 60 grup / göreli yol sınamaları (sentetik; ANDES TDS yok)
def _s8_flat():
    """S8 sentetik durum: θ (NB−1, ref çıkarılmış) küçük ve farklı, V = 1; x̂ ve kanonik biçim aynı."""
    return np.r_[0.01 * np.arange(1, sc.NB), np.ones(sc.NB)]
def _ti(k): return k if k < sc.REF else k - 1                 # bara dizini (ref dışı) → θ durum dizini
def _vi(k): return sc.NB - 1 + k                               # bara dizini → V durum dizini
def _s8_ops(*ops):
    """Durum değiştirici (fonksiyon): ('th', k, dθ) θ_k += dθ; ('v', k, dv) V_k += dv; ('neg', k) (V_k, θ_k) → (−V_k, θ_k + π); ('negref',) V_ref → −V_ref ve ref dışı her θ + π (fazör −1 ile çarpılır)."""
    def f(x):
        x = np.array(x, float)
        for o in ops:
            if o[0] == 'th': x[_ti(o[1])] += o[2]
            elif o[0] == 'v': x[_vi(o[1])] += o[2]
            elif o[0] == 'neg': x[_vi(o[1])] = -x[_vi(o[1])]; x[_ti(o[1])] += np.pi
            elif o[0] == 'negref': x[_vi(sc.REF)] = -x[_vi(sc.REF)]; x[:sc.NB - 1] += np.pi
        return x
    return f

def _synth_t16(outcomes, n_rec=None, nan_recs=0, xh=None):
    """t16_run'ı sentetik kayıtlar ve taklit çözücüyle çalıştırır. outcomes: başlangıç başına ('same', dx) (θ_1 += dx; aynı çözüm) | ('low', dJ) | ('high', dJ) (V_1 += |dJ|; J değişir) |
    ('state', fn, dJ) (x_s = fn(x̂ kopyası); J_pert = J_flat + dJ) | ('nonconv',). J_flat = 100 (taklit j_obj; j_barrier da taklit j_obj ile 100)."""
    n_rec = n_rec if n_rec is not None else (len(outcomes) + 1) // 2
    flat = _s8_flat() if xh is None else np.array(xh, float)
    recs = [dict(record_id=f'R{i:04d}', op_id='o', x_hat=flat.copy(), z=np.zeros(sc.M), mask_avail=np.ones(len(g.KIND), bool)) for i in range(n_rec)]
    recs += [dict(record_id=f'N{i:04d}', op_id='o', x_hat=np.full(sc.NST, np.nan), z=np.zeros(sc.M), mask_avail=np.ones(len(g.KIND), bool)) for i in range(nan_recs)]
    it = iter(outcomes); real_w, real_j = sc.wls_masked, st.j_obj; jmap = {}; keep = []
    def fake_w(z, u, mask, x0=None, **kw):
        o = next(it)
        if o[0] == 'nonconv': return dict(se_code='nonconv')
        x = flat.copy(); dj = 0.0
        if o[0] == 'same': x[1] += o[1]                                      # aynı çözüm (J_pert = J_flat)
        elif o[0] == 'state': x = np.array(o[1](flat), float); dj = o[2]
        else: x[sc.NB] += abs(o[1]); dj = o[1]                                # V_1 kayar, J değişir
        jmap[id(x)] = 100.0 + dj; keep.append(x)
        return dict(se_code='ok', x_hat=x)
    sc.wls_masked = fake_w; st.j_obj = lambda x, z, u, mask: jmap.get(id(x), 100.0)
    try: return st.t16_run(recs, dict(o=dict(u=[1.0])), sc.rng_of(998, 99))
    finally: sc.wls_masked, st.j_obj = real_w, real_j

def s_t16_rule():
    """T16 kuralı (S8): aynı çözüm = kanonik d < 1e-4 ∧ |ΔJ| ≤ tol_J; alt_low/alt_high/alt_equal; wrap_only/sign_only alias; eşit-J alternatif tavana sayılır; ± π ve |ΔJ| > tol_J alternatiftir;
    küresel V_ref işareti; aynı çözüm yoksa düşer; yakınsamayanlar paydada; rapor alanları (S7 adları S8 anlamıyla). Aynı kural S-a (anahtar 406) ve S-b (anahtar 408) için t16_run üzerinden."""
    res = {}; same = ('same', 1e-9); st_ = lambda *ops, dj=0.0: ('state', _s8_ops(*ops), dj)
    a = _synth_t16([same] * 200, nan_recs=3)
    res['same_basin_pass'] = bool(a['pass_'] and a['multimin_low'] == 0 and a['multimin_high'] == 0 and a['alt_equal'] == 0 and a['n_starts'] == 200 and a['skipped'] == 3 and a['selected'] == 103
                                  and a['n_same_basin'] == 200 and a['multimin_records'] == [] and abs(a['max_diff_same_basin'] - 1e-9) < 1e-15 and a['n_starts'] == 2 * (a['selected'] - a['skipped']) and a['allowed'] == 2
                                  and a['max_rel_dJ_same_basin'] == 0.0 and a['n_same_solution'] == 200 and a['alt_records'] == [] and a['wrap_only'] == 0 and a['sign_only'] == 0)
    b = _synth_t16([same] * 199 + [('low', -5.0)])
    res['low_J_counts_not_core_fail'] = bool(b['pass_'] and b['core_pass'] and b['multimin_low'] == 1 and b['multimin_high'] == 0 and b['multimin_records'] == ['R0099'] and b['n_same_basin'] == 199
                                             and b['max_diff'] >= 5.0 and abs(b['max_diff_same_basin'] - 1e-9) < 1e-15 and abs(b['multimin_rate'] - 1 / 200) < 1e-15
                                             and b['alt_low'] == 1 and b['alt_records'] == [dict(record_id='R0099', label='alt_low')])
    c = _synth_t16([same] * 199 + [('high', 7.0)])
    res['high_J_counts_not_core_fail'] = bool(c['pass_'] and c['core_pass'] and c['multimin_high'] == 1 and c['multimin_low'] == 0 and c['multimin_records'] == ['R0099'] and c['alt_high'] == 1)
    d2 = _synth_t16([same] * 198 + [('low', -1.0), ('high', 1.0)])
    d3 = _synth_t16([same] * 197 + [('low', -1.0), ('high', 1.0), ('low', -2.0)])
    res['ceiling_at_boundary_passes'] = bool(d2['pass_'] and d2['multimin_rate'] == st.C_MAX_T16 == 0.01)           # 2/200 = 0,01 ≤ 0,01
    res['ceiling_breach_fails'] = bool(not d3['pass_'] and d3['core_pass'] and not d3['ceiling_pass'] and d3['multimin_low'] == 2 and d3['multimin_high'] == 1)
    e1 = _synth_t16([('low', -3.0)] * 4)
    e2 = _synth_t16([('nonconv',)] * 6)
    res['no_same_basin_all_distinct_fails'] = bool(not e1['pass_'] and not e1['core_pass'] and e1['n_same_basin'] == 0 and e1['max_diff_same_basin'] is None)
    res['no_same_basin_all_nonconv_fails'] = bool(not e2['pass_'] and not e2['core_pass'] and e2['ceiling_pass'] and e2['n_starts'] == 6 and e2['n'] == 0 and e2['nonconv_from_perturbed'] == 6)
    # ---- S8: eşit-J alternatif (tavan içinde geçer / aşarsa düşer); S7'deki `same_basin_diff_over_1e-4_fails` anlam değiştirir: aynı J, d > 1e-4 → alt_equal
    ae = _synth_t16([same] * 199 + [st_(('th', 3, 0.3))])
    res['alt_equal_within_ceiling_passes'] = bool(ae['pass_'] and ae['core_pass'] and ae['ceiling_pass'] and ae['alt_equal'] == 1 and ae['alt_low'] == 0 and ae['alt_high'] == 0 and ae['n_same_solution'] == 199 and ae['allowed'] == 2
                                                  and ae['alt_records'] == [dict(record_id='R0099', label='alt_equal', j_barrier=100.0)] and ae['multimin_records'] == ['R0099'] and abs(ae['multimin_rate'] - 1 / 200) < 1e-15)
    ae2 = _synth_t16([same] * 198 + [st_(('th', 3, 0.3)), st_(('v', 3, 0.3))]); ae3 = _synth_t16([same] * 197 + [st_(('th', 3, 0.3)), st_(('v', 3, 0.3)), st_(('th', 5, -0.2))])
    res['alt_equal_boundary_2_of_200_passes'] = bool(ae2['pass_'] and ae2['alt_equal'] == 2 and ae2['allowed'] == 2)
    res['alt_equal_exceeding_ceiling_fails'] = bool(not ae3['pass_'] and ae3['core_pass'] and not ae3['ceiling_pass'] and ae3['alt_equal'] == 3 and ae3['alt_low'] == 0 and ae3['alt_high'] == 0 and len(ae3['alt_records']) == 3)
    res['alt_all_kinds_add_to_one_ceiling'] = bool(not _synth_t16([same] * 197 + [('low', -1.0), ('high', 1.0), st_(('th', 3, 0.3))])['ceiling_pass'])
    f_ = _synth_t16([same] * 5 + [('same', 2e-4)]); f2 = _synth_t16([same] * 199 + [('same', 2e-4)])
    res['same_J_diff_over_1e-4_is_alt_equal'] = bool(f_['core_pass'] and not f_['ceiling_pass'] and not f_['pass_'] and f_['alt_equal'] == 1 and f_['n_same_solution'] == 5 and f_['max_diff_same_solution'] < 1e-8 and abs(f_['max_diff'] - 2e-4) < 1e-12
                                                      and f2['pass_'] and f2['alt_equal'] == 1 and f2['n_same_solution'] == 199)
    ae0 = _synth_t16([st_(('th', 3, 0.3))] * 4)
    res['no_same_solution_all_alt_equal_fails'] = bool(not ae0['pass_'] and not ae0['core_pass'] and ae0['n_same_solution'] == 0 and ae0['alt_equal'] == 4 and ae0['max_diff_same_solution'] is None and ae0['wrap_only'] == 0)
    # ---- S8: alias sayımı (kanonik eşit; ham fark > 1e-4)
    wr = _synth_t16([same] * 199 + [st_(('th', 3, 2 * np.pi))]); wr2 = _synth_t16([same] * 198 + [st_(('th', 3, -4 * np.pi)), st_(('th', 5, 2 * np.pi), ('th', 7, -2 * np.pi))])
    res['wrap_only_counted'] = bool(wr['pass_'] and wr['wrap_only'] == 1 and wr['sign_only'] == 0 and wr['n_same_solution'] == 200 and wr['alt_equal'] == 0 and wr['max_diff_same_solution'] < 1e-8 and wr['max_diff'] < 1e-8)
    res['wrap_only_multiples_of_2pi'] = bool(wr2['pass_'] and wr2['wrap_only'] == 2 and wr2['sign_only'] == 0 and wr2['n_same_solution'] == 200)
    sg = _synth_t16([same] * 199 + [st_(('neg', 3))]); sg2 = _synth_t16([same] * 199 + [st_(('neg', 3), ('th', 3, 2 * np.pi), ('th', 9, -2 * np.pi))])
    res['sign_only_counted'] = bool(sg['pass_'] and sg['sign_only'] == 1 and sg['wrap_only'] == 0 and sg['n_same_solution'] == 200 and sg['alt_equal'] == 0 and sg['max_diff_same_solution'] < 1e-8)
    res['sign_plus_2pi_counted_as_sign_only'] = bool(sg2['pass_'] and sg2['sign_only'] == 1 and sg2['wrap_only'] == 0 and sg2['n_same_solution'] == 200)
    ng = _synth_t16([same] * 199 + [st_(('negref',))])
    res['global_V_ref_negation_in_start_solution'] = bool(ng['pass_'] and ng['sign_only'] == 1 and ng['wrap_only'] == 0 and ng['n_same_solution'] == 200 and ng['alt_equal'] == 0 and ng['max_diff_same_solution'] < 1e-8)
    xneg = _s8_ops(('negref',))(_s8_flat())                                                              # saklanan x̂ V_ref < 0 (ham, kanonik değil); başlangıç kanonik çözüme iner
    ng2 = _synth_t16([('state', lambda x, f0=_s8_flat(): f0.copy(), 0.0)] * 200, xh=xneg)
    res['global_V_ref_negation_in_stored_xhat'] = bool(ng2['pass_'] and ng2['sign_only'] == 200 and ng2['n_same_solution'] == 200 and ng2['alt_equal'] == 0 and xneg[_vi(sc.REF)] < 0)
    xn3 = _s8_ops(('neg', 3), ('neg', 7))(_s8_flat())                                                     # saklanan x̂'te iki bara V < 0 (S-b duman örneği gibi); başlangıçlar pozitif çözüme iner
    ng3 = _synth_t16([('state', lambda x, f0=_s8_flat(): f0.copy(), 0.0)] * 200, xh=xn3)
    res['per_bus_negation_in_stored_xhat'] = bool(ng3['pass_'] and ng3['sign_only'] == 200 and ng3['n_same_solution'] == 200 and ng3['alt_equal'] == 0)
    ng4 = _synth_t16([('state', lambda x, xx=xn3: xx.copy(), 0.0)] * 200, xh=xn3)                        # her ikisi de aynı işaret deseni: ham fark 0 → alias değil
    res['same_negated_representation_not_alias'] = bool(ng4['pass_'] and ng4['sign_only'] == 0 and ng4['wrap_only'] == 0 and ng4['n_same_solution'] == 200)
    # ---- S8: kanonik eşit ama |ΔJ| > tol_J alternatiftir; d < 1e-4 olsa bile
    wh = _synth_t16([same] * 199 + [st_(('th', 3, 2 * np.pi), dj=5.0)]); wl_ = _synth_t16([same] * 199 + [st_(('neg', 3), dj=-5.0)])
    res['canonical_equal_but_dJ_over_tol_is_alt_high'] = bool(wh['alt_high'] == 1 and wh['alt_low'] == 0 and wh['wrap_only'] == 0 and wh['n_same_solution'] == 199 and wh['pass_'] and wh['alt_records'] == [dict(record_id='R0099', label='alt_high')])
    res['canonical_equal_but_dJ_over_tol_is_alt_low'] = bool(wl_['alt_low'] == 1 and wl_['alt_high'] == 0 and wl_['sign_only'] == 0 and wl_['n_same_solution'] == 199)
    tiny = _synth_t16([same] * 199 + [('state', _s8_ops(('th', 3, 1e-9)), 5.0)])
    res['tiny_d_but_dJ_over_tol_is_alt'] = bool(tiny['alt_high'] == 1 and tiny['n_same_solution'] == 199 and tiny['max_diff_same_solution'] < 1e-8)
    # ---- S8: Δθ = ± π (sarmada π kalır) alternatiftir; 2π + küçük kayma aynı çözümdür
    fl = _s8_flat()
    d_pi = [st.t16_dist(fl, _s8_ops(('th', 3, dt))(fl))[0] for dt in (np.pi, -np.pi, 3 * np.pi, -3 * np.pi)]
    d_near = [st.t16_dist(fl, _s8_ops(('th', 3, 2 * np.pi + 5e-5))(fl))[0], st.t16_dist(fl, _s8_ops(('th', 3, 2 * np.pi + 2e-4))(fl))[0]]
    res['delta_theta_pm_pi_distance_is_pi'] = bool(all(abs(x - np.pi) < 1e-9 for x in d_pi) and abs(d_near[0] - 5e-5) < 1e-9 and abs(d_near[1] - 2e-4) < 1e-9)
    pp = _synth_t16([same] * 198 + [st_(('th', 3, np.pi)), st_(('th', 4, -np.pi))])
    res['delta_theta_pm_pi_is_alt_equal'] = bool(pp['alt_equal'] == 2 and pp['n_same_solution'] == 198 and pp['wrap_only'] == 0 and pp['sign_only'] == 0 and abs(pp['max_diff'] - np.pi) < 1e-9)
    # ---- kanonik biçim ve uzaklık birim sınamaları
    cn, flp = st.t16_canon(_s8_ops(('negref',), ('neg', 5))(fl)); cn0, fl0 = st.t16_canon(fl)
    res['canon_idempotent_and_flags'] = bool(np.allclose(st.t16_canon(cn)[0], cn) and not fl0.any() and flp[sc.REF] and flp[3] and not flp[5])   # küresel çevirme + bara 5 negatif → bara 5'te ikisi birbirini götürür (XOR)
    res['canon_V_nonnegative'] = bool(all((st.t16_canon(x)[0][sc.NB - 1:] >= 0).all() for x in (_s8_ops(('negref',))(fl), _s8_ops(('neg', 2), ('neg', 11), ('neg', 30))(fl), fl)))
    res['dist_symmetric_zero_on_equal'] = bool(st.t16_dist(fl, fl)[0] == 0.0 and abs(st.t16_dist(fl, _s8_ops(('v', 4, 0.2))(fl))[0] - 0.2) < 1e-12 and abs(st.t16_dist(_s8_ops(('v', 4, 0.2))(fl), fl)[0] - 0.2) < 1e-12)
    h_ = _synth_t16([('nonconv',)] * 150 + [same] * 147 + [('low', -1.0)] * 3, n_rec=150)
    b400 = _synth_t16([same] * 396 + [('low', -1.0)] * 4)                                            # 200 kayıt, 400 başlangıç: izin verilen = floor(0,01 · 400) = 4
    b398 = _synth_t16([same] * 394 + [('low', -1.0)] * 4, n_rec=199, nan_recs=1)                    # 200 seçili, 1 atlanan: n_starts = 2 · 199 = 398, izin verilen = floor(3,98) = 3
    res['boundary_4_of_400_passes'] = bool(b400['pass_'] and b400['n_starts'] == 400 and b400['allowed'] == 4 and b400['multimin_low'] == 4)
    res['boundary_4_of_398_fails'] = bool(not b398['pass_'] and b398['core_pass'] and not b398['ceiling_pass'] and b398['n_starts'] == 398 and b398['allowed'] == 3 and b398['skipped'] == 1
                                          and b398['selected'] == 200 and b398['multimin_low'] == 4)
    b3 = _synth_t16([same] * 395 + [('low', -1.0)] * 3, n_rec=199, nan_recs=1)
    res['boundary_3_of_398_passes'] = bool(b3['pass_'] and b3['allowed'] == 3)
    cf = Fraction(repr(st.C_MAX_T16)); res['allowed_floor_exact_for_c_max'] = bool(all(int(np.floor(st.C_MAX_T16 * n_ + 1e-9)) == math.floor(cf * n_) for n_ in range(0, 2001)))      # ondalık kesirle tam
    res['nonconv_counts_in_denominator'] = bool(h_['pass_'] and h_['n_starts'] == 300 and h_['multimin_low'] == 3 and h_['nonconv_from_perturbed'] == 150 and h_['multimin_rate'] == 0.01)
    res['report_fields'] = bool(all(k in a for k in ('multimin_low', 'multimin_high', 'n_starts', 'multimin_rate', 'c_max', 'tol_J_rule', 'multimin_records', 'max_diff_same_basin', 'allowed', 'max_rel_dJ_same_basin',
                                                     'pass_', 'max_diff', 'n', 'selected', 'skipped', 'nonconv_from_perturbed', 'alt_low', 'alt_high', 'alt_equal', 'wrap_only', 'sign_only', 'n_same_solution',
                                                     'max_diff_same_solution', 'max_rel_dJ_same_solution', 'alt_records', 'core_pass', 'ceiling_pass')) and a['c_max'] == 0.01 and '1e-6' in a['tol_J_rule'] and 'S8' in a['tol_J_rule'])
    res['s7_field_meaning_map'] = bool(ae['multimin_low'] == ae['alt_low'] and ae['multimin_high'] == ae['alt_high'] and ae['n_same_basin'] == ae['n_same_solution'] and ae['max_diff_same_basin'] == ae['max_diff_same_solution']
                                       and ae['max_rel_dJ_same_basin'] == ae['max_rel_dJ_same_solution'] and ae['multimin_rate'] == (ae['alt_low'] + ae['alt_high'] + ae['alt_equal']) / ae['n_starts']
                                       and ae['multimin_records'] == sorted({x['record_id'] for x in ae['alt_records']}) and ae['max_diff'] >= ae['max_diff_same_solution'])
    vf = _s8_flat(); fx = lambda dj=0.0: dict(record_id='x', J_pert=jf_ + dj, J_flat=jf_, x_hat=vf, x_start=vf + 1e-9)
    jf_ = 0.5; flatJ = st.t16_decide([fx(1.5e-6)], 1, 0, 0)         # J_flat < 1: tol_J = 1e-6 (mutlak); 1,5e-6 alternatif
    res['tol_J_uses_max_1_J'] = bool(flatJ['multimin_high'] == 1)
    def tolcases():                                                                                         # (J_flat, d) → (multimin_high, n_same_basin) beklenen
        out = []
        for jf, d_, exp in ((0.5, 8e-7, (0, 1)), (200.0, 1e-4, (0, 1)), (200.0, 3e-4, (1, 0))):
            r_ = st.t16_decide([dict(record_id='x', J_pert=jf + d_, J_flat=jf, x_hat=vf, x_start=vf + 1e-9)], 1, 0, 0); out.append(((r_['multimin_high'], r_['n_same_basin']), exp))
        return out
    res['tol_J_cases_real'] = all(g_ == e_ for g_, e_ in tolcases())
    real_max = getattr(st, 'max', None)
    def mutant(kind):                                                                                       # geçici bellek içi mutant: tol_J = 1e-6·J_flat (max(1, ·) yok) ya da 1e-6 mutlak
        def mx(*a):
            if len(a) == 2 and a[0] == 1.0: return a[1] if kind == 'no_max1' else 1.0
            return builtins.max(*a)
        st.max = mx
        try: return [g_ == e_ for g_, e_ in tolcases()]
        finally:
            if real_max is None: del st.max
            else: st.max = real_max
    m1, m2 = mutant('no_max1'), mutant('absolute')
    res['tol_J_mutant_J_flat_only_fails'] = bool(not all(m1)); res['tol_J_mutant_absolute_fails'] = bool(not all(m2))
    res['tol_J_restored'] = bool(all(g_ == e_ for g_, e_ in tolcases()) and 'max' not in vars(st))
    import inspect
    sa, sb = inspect.getsource(st.run_a), inspect.getsource(st.run_b)
    sel_b = inspect.getsource(st.t16_select_b)
    res['same_function_both_stages'] = bool('t16(allr, byop, (406,), 200)' in sa and 'r16 = sc.rng_of(408)' in sel_b and 't16_select_b(groups)' in sb and 't16_run(sel, byop, r16)' in sb and 't16_run(sel, byop, r16)' in inspect.getsource(st.t16))
    res['c_max_named_constant'] = bool(st.C_MAX_T16 == 0.01 and st.TOL_J_REL == 1e-6 and st.D_SAME == 1e-4)
    # ---- N3: tam sınırlar. d tam 1e-4 (V: 0 → 1e-4) aynı çözüm DEĞİL (d < 1e-4 kesin); |ΔJ| tam tol_J (J_flat = 0 ⇒ tol_J = 1e-6) aynı çözüm (≤)
    xb0 = _s8_flat(); xb0[_vi(1)] = 0.0; xbe = xb0.copy(); xbe[_vi(1)] = 1e-4; xbu = xb0.copy(); xbu[_vi(1)] = np.nextafter(1e-4, 0.0)
    def bnd(xs, jp=0.0): return st.t16_decide([dict(record_id='x', J_pert=jp, J_flat=0.0, x_hat=xb0, x_start=xs)], 1, 0, 0)
    def bnd_cases():
        e1, u1 = bnd(xbe), bnd(xbu); j0, j1 = bnd(xb0, 1e-6), bnd(xb0, float(np.nextafter(1e-6, 1.0))); k0, k1 = bnd(xb0, -1e-6), bnd(xb0, float(np.nextafter(-1e-6, -1.0)))
        return [e1['n_same_solution'] == 0 and e1['alt_equal'] == 1, u1['n_same_solution'] == 1 and u1['alt_equal'] == 0, j0['n_same_solution'] == 1 and j0['alt_high'] == 0, j1['alt_high'] == 1 and j1['n_same_solution'] == 0,
                k0['n_same_solution'] == 1 and k0['alt_low'] == 0, k1['alt_low'] == 1 and k1['n_same_solution'] == 0]
    res['boundary_d_exactly_1e-4_is_alt_and_just_below_is_same'] = bool(st.t16_dist(xb0, xbe)[0] == 1e-4 and st.t16_dist(xb0, xbu)[0] < 1e-4 and bnd_cases()[0] and bnd_cases()[1])
    res['boundary_dJ_exactly_tol_is_same_and_just_over_is_alt'] = bool(all(bnd_cases()[2:]))
    import inspect, textwrap
    def st_mutant(old, new):                                                                                                            # bellek içi mutant: st.t16_decide kaynağı değiştirilip geçici olarak yerine konur
        src = textwrap.dedent(inspect.getsource(st.t16_decide)); assert src.count(old) == 1, old; ns = dict(vars(st)); exec(compile(src.replace(old, new), '<mutant t16_decide>', 'exec'), ns)
        real = st.t16_decide; st.t16_decide = ns['t16_decide']
        try: return bnd_cases()
        finally: st.t16_decide = real
    m_le = st_mutant('if d < D_SAME and abs(dj) <= tol:', 'if d <= D_SAME and abs(dj) <= tol:'); m_lt = st_mutant('if d < D_SAME and abs(dj) <= tol:', 'if d < D_SAME and abs(dj) < tol:')
    res['boundary_mutant_d_le_fails'] = bool(not all(m_le)); res['boundary_mutant_dJ_strict_fails'] = bool(not all(m_lt)); res['boundary_decide_restored'] = bool(all(bnd_cases()))
    # ---- N3: statik taraf j_barrier: Δθ = 2π + 0,3 (sarma gerekli) ve V_2 yolu (tepe t = 0,3); beklenen değer elle kurulmuş yolla (t16_wrap kullanılmadan) hesaplanır
    fb = _s8_flat(); xsb = _s8_ops(('th', 1, 2 * np.pi + 0.3), ('v', 2, 0.3))(fb)
    def path_max(dth1):
        return max(_jmock(np.r_[fb[:sc.NB - 1] + t * np.eye(sc.NB - 1)[1] * dth1, fb[sc.NB - 1:] + t * np.eye(sc.NB)[2] * 0.3]) for t in (k / 10 for k in range(11)))
    real_j = st.j_obj; st.j_obj = lambda x, z, u, mask: _jmock(x); real_wrap = st.t16_wrap
    try:
        bar = st.t16_barrier(fb, xsb, None, None, None); st.t16_wrap = lambda d: d; bar_nowrap = st.t16_barrier(fb, xsb, None, None, None)
    finally: st.j_obj = real_j; st.t16_wrap = real_wrap
    res['barrier_static_needs_wrap'] = bool(abs(bar - path_max(0.3)) < 1e-9 and path_max(0.3) > 101.6 and abs(path_max(2 * np.pi + 0.3) - path_max(0.3)) > 1.0 and abs(bar_nowrap - path_max(2 * np.pi + 0.3)) < 1e-9 and abs(bar_nowrap - bar) > 1.0
                                            and st.t16_wrap is real_wrap)
    res['audit_constants_equal'] = bool(au.C_MAX_T16 == st.C_MAX_T16 and au.TOL_J_REL == st.TOL_J_REL and au.D_SAME == st.D_SAME)
    ok = all(res.values())
    return dict(pass_=bool(ok), checks=res, n_checks=len(res), failed=[k for k, v in res.items() if not v], note='C_MAX_T16 = 0,01 (S7); T16 sınıflaması S8 (kanonik durum uzaklığı; on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md)')

# ---------------------------------------------------------------- S8 gerçek veri regresyonu (yalnız tam kod sınaması; yalnız EĞİTİM duman kayıtları)
S8_SMOKE_RUN = 'ieee39_static_b_smoke_1e2ab319'
S8_POCKET = 'b:g5_d3_loadstep3:2:D1'             # radyal bara 34: eşit J'li iki gerçek kök → T16 başlangıçlarında alt_equal × 2
S8_SIGN = 'b:g0_d3_n14:3:D1'                    # saklanan x̂'te V28 < 0, θ28 ≈ π → sign_only
S8_WRAP = 'b:g10_d4_loadstep1:1:D1'             # saklanan x̂'te radyal bara açısı 2π kaymış → wrap_only (|θ̂| > π taramasıyla bulunan 13 eğitim kaydından biri)

def s_t16_s8_real():
    """S8 gerçek veri regresyonu: (i) runs/ieee39_static_b_smoke_1e2ab319 T16 seçimi (anahtar 408) bire bir yeniden üretilir (S7 raporundaki sayılarla aynı) ve S8 sınıflamasıyla `b:g5_d3_loadstep3:2:D1`
    alt_equal × 2 verir (j_barrier > J_flat: kökler arasında J yükselir), başka alternatif yok, T16 geçer; (ii) `b:g0_d3_n14:3:D1` bozulmuş başlangıçlarla sign_only; (iii) bir 2π kaydı wrap_only.
    Yalnız eğitim kayıtları (her kullanılan grup dosyasında split == train doğrulanır); kayıt dosyalarının SHA'ları rapora yazılır; erişim günlüğüne rolüyle girer. Salt okunur: duman klasörüne yazılmaz."""
    import glob
    res = {}; smoke = os.path.join(st.CFG.runs, S8_SMOKE_RUN); pp = os.path.join(st.CFG.runs, 'ieee39_full_v1', 'points.json')
    if not (os.path.isdir(smoke) and os.path.exists(pp)): return dict(pass_=False, error=f'gerekli girdi yok (yalnız eğitim duman koşusu + ana points.json): {smoke} / {pp}')
    files = sorted(glob.glob(os.path.join(smoke, 'records_g*.npz')), key=lambda f: int(os.path.basename(f)[9:-4])); gids = [int(os.path.basename(f)[9:-4]) for f in files]
    src = {}; train_only = True
    for f in files:
        src[os.path.basename(f)] = logfile(f, 'S8 gerçek veri regresyonu: eğitim duman kayıtları (yalnız eğitim; salt okunur)')
        train_only = train_only and set(np.load(f, allow_pickle=False)['split'].tolist()) == {'train'}
    res['source_split_train_only'] = bool(train_only and len(files) > 0 and {5, 0, 10} <= set(gids))
    if not res['source_split_train_only']:                                                                                              # eğitim-yalnız değilse T16'ya ve 2π taramasına HİÇ geçilmez (kayıt içeriği okunmaz)
        return dict(pass_=False, checks=res, failed=['source_split_train_only'], error='duman koşusu kayıt dosyalarında split != train (ya da gerekli grup yok): regresyon çalıştırılmadı', source_sha256=src)
    pts_sha = logfile(pp, 'S8 gerçek veri regresyonu: girdi noktaları (yalnız eğitim noktalarının u alanı)')
    byop_f = {q['op_id']: dict(u=q['u']) for q in json.load(open(pp, encoding='utf-8'))['points'] if q['split'] == 'train'}
    # (i) T16 seçimini duman koşusundaki gibi yeniden üret (S-b, anahtar 408): kayıtlar salt okunur; erişim günlüğüne duman klasörü yazılmasın diye rec_log geçici no-op
    old = (st.OUT, st.rec_log, dict(st.SPLIT_OF)); acc_n = len(st.ACCESS_BUF)
    try:
        st.OUT = smoke; st.rec_log = lambda path, kind: None; st.SPLIT_OF.clear(); st.SPLIT_OF.update({g_: 'train' for g_ in gids})
        sel, r16 = st.t16_select_b([dict(group_id=g_, split='train') for g_ in gids]); dec = st.t16_run(sel, byop_f, r16)
    finally: st.OUT, st.rec_log = old[0], old[1]; st.SPLIT_OF.clear(); st.SPLIT_OF.update(old[2]); del st.ACCESS_BUF[acc_n:]
    rpt = os.path.join(smoke, 'report.json'); s7 = json.load(open(logfile(rpt, 'S8 regresyonu: S7 duman T16 raporu (sayı karşılaştırması)') and rpt, encoding='utf-8'))['tests']['T16']
    res['t16_selection_reproduces_smoke_report'] = bool(all(dec[k] == s7[k] for k in ('selected', 'skipped', 'n', 'nonconv_from_perturbed', 'n_starts', 'allowed')) and dec['selected'] == 200 and dec['n_starts'] == 400)
    pk = [x for x in dec['alt_records'] if x['record_id'] == S8_POCKET]
    rec5 = [r for r in sc.load_records(os.path.join(smoke, 'records_g5.npz')) if r['record_id'] == S8_POCKET][0]
    jf5 = st.j_obj(np.asarray(rec5['x_hat'], float), np.array(rec5['z'], float), np.array(byop_f[rec5['op_id']]['u'], float), np.asarray(rec5['mask_avail'], bool))
    res['pocket_record_alt_equal_x2'] = bool(len(pk) == 2 and all(x['label'] == 'alt_equal' for x in pk) and rec5['split'] == 'train')
    res['pocket_j_barrier_above_j_flat'] = bool(len(pk) == 2 and all(x['j_barrier'] > 1.2 * jf5 for x in pk))                              # [E]: J_flat 67,3; kökler arası ≈ 108,3
    res['no_other_alt_and_stage_passes'] = bool(dec['alt_equal'] == 2 and dec['alt_low'] == 0 and dec['alt_high'] == 0 and len(dec['alt_records']) == 2 and dec['core_pass'] and dec['ceiling_pass'] and dec['pass_']
                                                 and dec['n_same_solution'] == 398 and dec['max_diff_same_solution'] < 1e-4)
    # (ii) ve (iii): gerçek kaydın bozulmuş başlangıçları (T16'yla aynı dağılım; kod sınaması anahtarı 998)
    def starts_of(fn, rid, key, n=4):
        r = [x for x in sc.load_records(os.path.join(smoke, fn)) if x['record_id'] == rid][0]; assert r['split'] == 'train'
        xh = np.asarray(r['x_hat'], float); u = np.array(byop_f[r['op_id']]['u'], float); mask = np.asarray(r['mask_avail'], bool); z = np.array(r['z'], float); jf = st.j_obj(xh, z, u, mask); rr = rk(*key); out = []; nonc = 0
        for _ in range(n):
            x0 = np.r_[rr.uniform(-0.1, 0.1, sc.NB - 1), rr.uniform(0.95, 1.05, sc.NB)]; s_ = sc.wls_masked(z, u, mask, x0=x0)
            if s_['se_code'] != 'ok': nonc += 1; continue
            xs = s_['x_hat']; out.append(dict(record_id=rid, J_pert=st.j_obj(xs, z, u, mask), J_flat=jf, x_hat=xh, x_start=xs, barrier=lambda xh=xh, xs=xs, z=z, u=u, mask=mask: st.t16_barrier(xh, xs, z, u, mask)))
        return xh, st.t16_decide(out, 1, 0, nonc)
    xh_s, ds = starts_of('records_g0.npz', S8_SIGN, (8, 1))
    res['sign_record_is_sign_only'] = bool(ds['sign_only'] == ds['n_same_solution'] == ds['n'] >= 3 and ds['wrap_only'] == 0 and ds['alt_equal'] + ds['alt_low'] + ds['alt_high'] == 0 and ds['pass_']
                                           and xh_s[sc.NB - 1:].min() < 0 and ds['max_diff_same_solution'] < 1e-4)                      # saklanan ham x̂'te V < 0
    xh_w, dw = starts_of('records_g10.npz', S8_WRAP, (8, 2))
    cands = []                                                                                                                          # 2π taraması: eğitim duman kayıtlarında sonlu x̂ ve |θ̂| > π
    for f in files:
        d_ = np.load(f, allow_pickle=False); xh_ = d_['x_hat']; ok_ = np.isfinite(xh_).all(axis=1)
        cands += [str(d_['record_id'][i]) for i in np.where(ok_ & (np.abs(xh_[:, :sc.NB - 1]).max(axis=1) > np.pi))[0]]
    res['wrap_record_is_wrap_only'] = bool(dw['wrap_only'] == dw['n_same_solution'] == dw['n'] >= 3 and dw['sign_only'] == 0 and dw['alt_equal'] + dw['alt_low'] + dw['alt_high'] == 0 and dw['pass_']
                                           and np.abs(xh_w[:sc.NB - 1]).max() > np.pi and xh_w[sc.NB - 1:].min() > 0 and S8_WRAP in cands and dw['max_diff_same_solution'] < 1e-4)
    res['wrap_sign_canonical_d_below_threshold'] = bool(dw['max_diff'] < 1e-4 and ds['max_diff'] < 1e-4)                                     # kanonik d küçük; ham fark 2π / π idi (S7 çekirdeği düşerdi)
    return dict(pass_=bool(all(res.values())), checks=res, failed=[k for k, v in res.items() if not v], source_sha256=src, points_sha256=pts_sha, smoke_run=S8_SMOKE_RUN,
                t16_replica={k: dec[k] for k in ('selected', 'skipped', 'n', 'nonconv_from_perturbed', 'n_starts', 'allowed', 'alt_low', 'alt_high', 'alt_equal', 'wrap_only', 'sign_only', 'n_same_solution', 'max_diff', 'max_diff_same_solution', 'pass_')},
                t16_replica_alt_records=dec['alt_records'], pocket_J_flat=jf5, sign_record=dict(id=S8_SIGN, **{k: ds[k] for k in ('n', 'sign_only', 'wrap_only', 'n_same_solution', 'max_diff_same_solution')}),
                wrap_record=dict(id=S8_WRAP, **{k: dw[k] for k in ('n', 'sign_only', 'wrap_only', 'n_same_solution', 'max_diff_same_solution')}), two_pi_candidates=dict(n=len(cands), ids=cands),
                note='yalnız eğitim duman kayıtları [E→S: kod sınaması]; kayıt dosyası SHA\'ları source_sha256; salt okunur')

def _ast_root(n):
    while isinstance(n, (ast.Subscript, ast.Attribute)): n = n.value
    return n.id if isinstance(n, ast.Name) else None

def _ast_pieces(path=None, src=None):
    """ACCEPT_SETS tablosu ve accept_set gövdesi (AST dökümü) + tabloyu değiştiren her yer: ACCEPT_SETS[...] = / += / del / .update() vb. ve ikinci bir ACCEPT_SETS = ataması."""
    tree = ast.parse(src if src is not None else open(path, encoding='utf-8').read()); out = dict(mut=[], n_assign=0)
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'ACCEPT_SETS' for t in n.targets): out['table'] = ast.dump(n)
        if isinstance(n, ast.FunctionDef) and n.name == 'accept_set': out['fn'] = ast.dump(n)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Delete)):
            for t in (n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]):
                if _ast_root(t) == 'ACCEPT_SETS':
                    if isinstance(n, ast.Assign) and isinstance(t, ast.Name): out['n_assign'] += 1
                    else: out['mut'].append(ast.dump(n))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and _ast_root(n.func.value) == 'ACCEPT_SETS' and n.func.attr in ('update', 'pop', 'popitem', 'setdefault', 'clear', '__setitem__', '__delitem__'):
            out['mut'].append(ast.dump(n))
    return out

def s_lock_accept():
    """Açık kabul kümesi (S7 / §3(c)): 120 ve 60 grup kilidi kabul; n_groups 90, fallback_c çelişkisi, yanlış sürüm8 deseni/manifest/arşiv, bölme tablosu ve koşu listesi hataları durdurur;
    kayıt sayıları formülden; tablo ve doğrulayıcı beş dosyada AYNI (AST; write_lock39.py dahil)."""
    res = {}
    def raises(fn):
        try: fn(); return False
        except SystemExit: return True
    gv = lambda v8: v8 + 'f' * 56; arch = lambda v8: True
    acc = lambda a, g_=gv, ar=arch: st.accept_set(a, g_, ar, st.die)
    mk = lambda **kw: dict(dict(n_groups=120, fallback_c=False, split_groups=dict(train=72, val=18, cal=12, test=18), runs=['runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_297bb456']), **kw)
    mk60 = lambda **kw: dict(dict(n_groups=60, fallback_c=True, split_groups=dict(train=36, val=9, cal=6, test=9), runs=['runs/ieee39_full_v1']), **kw)
    a120 = acc(mk()); a60 = acc(mk60())
    res['accept_120'] = bool(a120['n_groups'] == 120 and a120['run_names'] == ['ieee39_full_v1', 'ieee39_full_v1_ext_297bb456'] and a120['run_ext'] == 'ieee39_full_v1_ext_297bb456'
                             and a120['v8'] == '297bb456' and a120['split'] == dict(train=72, val=18, cal=12, test=18) and a120['band'] == dict(train=24, val=6, cal=4, test=6) and a120['fallback_c'] is False)
    res['accept_60'] = bool(a60['n_groups'] == 60 and a60['run_names'] == ['ieee39_full_v1'] and a60['run_ext'] is None and a60['v8'] is None and a60['fallback_c'] is True
                            and a60['split'] == dict(train=36, val=9, cal=6, test=9) and a60['band'] == dict(train=12, val=3, cal=2, test=3))
    for n_ in (90, 0, 121, 59, None, '120', 120.0, True): res[f'dies_n_groups_{n_!r}'] = raises(lambda n_=n_: acc(mk(n_groups=n_)))
    res['dies_120_fallback_true'] = raises(lambda: acc(mk(fallback_c=True))); res['dies_60_fallback_false'] = raises(lambda: acc(mk60(fallback_c=False)))
    res['dies_fallback_missing'] = raises(lambda: acc({k: v for k, v in mk().items() if k != 'fallback_c'})); res['dies_fallback_string'] = raises(lambda: acc(mk(fallback_c='false')))
    res['dies_120_with_60_split'] = raises(lambda: acc(mk(split_groups=dict(train=36, val=9, cal=6, test=9)))); res['dies_60_with_120_split'] = raises(lambda: acc(mk60(split_groups=dict(train=72, val=18, cal=12, test=18))))
    for bad_run in ('runs/ieee39_full_v1_ext_297BB456', 'runs/ieee39_full_v1_ext_297bb45', 'runs/ieee39_full_v1_ext_297bb4567', 'runs/ieee39_full_v1_ext_zzzzzzzz', 'runs/ieee39_full_v1_ext_',
                    'runs/ieee39_full_v1_ext_297bb456/', 'ieee39_full_v1_ext_297bb456', 'runs/ieee39_full_v1_ext_dry_297bb456', 'runs/ieee39_full_v1_ext_1342feda_x'):
        res[f'dies_run_pattern_{bad_run}'] = raises(lambda b=bad_run: acc(mk(runs=['runs/ieee39_full_v1', b])))
    res['dies_run_order'] = raises(lambda: acc(mk(runs=['runs/ieee39_full_v1_ext_297bb456', 'runs/ieee39_full_v1'])))
    res['dies_120_single_run'] = raises(lambda: acc(mk(runs=['runs/ieee39_full_v1']))); res['dies_120_three_runs'] = raises(lambda: acc(mk(runs=['runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_297bb456', 'runs/x'])))
    res['dies_60_with_ext'] = raises(lambda: acc(mk60(runs=['runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_297bb456']))); res['dies_60_wrong_main'] = raises(lambda: acc(mk60(runs=['runs/ieee39_full_v1_ext_297bb456'])))
    res['dies_runs_missing'] = raises(lambda: acc({k: v for k, v in mk().items() if k != 'runs'}))
    res['dies_manifest_v8_mismatch'] = raises(lambda: acc(mk(), g_=lambda v8: '11111111' + 'f' * 56)); res['dies_manifest_missing'] = raises(lambda: acc(mk(), g_=lambda v8: None))
    res['dies_manifest_short'] = raises(lambda: acc(mk(), g_=lambda v8: '297bb4')); res['dies_archive_missing'] = raises(lambda: acc(mk(), ar=lambda v8: False))
    res['v39_ext_archive_convention_exists'] = bool(os.path.exists(os.path.join(ROOT, 'v39_ext', '297bb456', 'full39.py')))
    cnt = {n_: dict(a=n_ * 30 * st.N_NOISE, b=n_ * 30 * st.N_NOISE * len(FAMS)) for n_ in st.ACCEPT_SETS}
    res['record_counts_from_formula'] = bool(cnt[120] == dict(a=14400, b=129600) and cnt[60] == dict(a=7200, b=64800))
    res['band_x3_equals_split'] = bool(all({k: 3 * v for k, v in T['band'].items()} == T['split'] for T in st.ACCEPT_SETS.values()))
    res['split_sums_to_n'] = bool(all(sum(T['split'].values()) == n_ for n_, T in st.ACCEPT_SETS.items()))
    pcs = {n_: _ast_pieces(os.path.join(ROOT, n_)) for n_ in ('static39.py', 'audit_static39.py', 'combined_report39.py', 'verify_locks39.py', 'write_lock39.py')}
    res['table_and_validator_identical_in_5_files'] = bool(all('table' in p and 'fn' in p for p in pcs.values()) and len({p['table'] for p in pcs.values()}) == 1 and len({p['fn'] for p in pcs.values()}) == 1)
    res['table_not_mutated_or_reassigned'] = bool(all(p['mut'] == [] and p['n_assign'] == 1 for p in pcs.values()))
    base_src = open(os.path.join(ROOT, 'static39.py'), encoding='utf-8').read()
    res['ast_detects_mutations'] = bool(all(_ast_pieces(src=base_src + extra)['mut'] for extra in ("\nACCEPT_SETS[60]['split']['train'] = 1\n", "\nACCEPT_SETS.update({})\n", "\nACCEPT_SETS[120] |= {}\n", "\ndel ACCEPT_SETS[60]\n"))
                                         and _ast_pieces(src=base_src + "\nACCEPT_SETS = {}\n")['n_assign'] == 2 and _ast_pieces(src=base_src)['mut'] == [])
    res['dies_analysis_set_not_dict'] = all(raises(lambda b=b: acc(b)) for b in (None, [], 'x', 120))
    old = (st.ACC, st.N_GROUPS, st.RUN_EXT, st.CFG.ext_points)
    try:
        st.set_acceptance(a60); s60 = (st.N_GROUPS, st.RUN_EXT, st.CFG.ext_points, st.ACC is a60)
        st.set_acceptance(a120); s120 = (st.N_GROUPS, st.RUN_EXT, os.path.basename(os.path.dirname(st.CFG.ext_points)))
    finally: st.ACC, st.N_GROUPS, st.RUN_EXT, st.CFG.ext_points = old
    res['set_acceptance_60_120'] = bool(s60 == (60, None, None, True) and s120 == (120, 'ieee39_full_v1_ext_297bb456', 'ieee39_full_v1_ext_297bb456') and st.N_GROUPS == 120)
    return dict(pass_=bool(all(res.values())), checks=res, n_checks=len(res), failed=[k for k, v in res.items() if not v])

def s_lock_consumers():
    """combined_report39.py ve verify_locks39.py aynı kabul tablosunu kullanır (alt süreç; veri okunmadan önce ölümcül ya da kabul sonrası beklenen veri hatası)."""
    tmp = P('lockcons'); runs = os.path.join(tmp, 'runs'); res = {}; py = [sys.executable, '-B', '-X', 'utf8']
    os.makedirs(os.path.join(runs, 'ieee39_full_v1_ext_297bb456'), exist_ok=True)
    json.dump(dict(generator_version='297bb456' + '0' * 56), open(os.path.join(runs, 'ieee39_full_v1_ext_297bb456', 'manifest.json'), 'w'))
    runs_bad = os.path.join(tmp, 'runs_bad'); os.makedirs(os.path.join(runs_bad, 'ieee39_full_v1_ext_297bb456'), exist_ok=True)
    json.dump(dict(generator_version='11111111' + '0' * 56), open(os.path.join(runs_bad, 'ieee39_full_v1_ext_297bb456', 'manifest.json'), 'w'))
    def cr(rr, *a): return subprocess.run(py + [os.path.join(ROOT, 'combined_report39.py'), '--runs-root', rr] + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace')
    r = cr(runs, '--n-groups', '90'); res['combined_90_dies'] = bool(r.returncode != 0 and 'kabul kümesinde değil' in r.stderr)
    r = cr(runs, '--n-groups', '120', '--ext-run', 'ieee39_full_v1_ext_ZZZZZZZZ'); res['combined_bad_v8_dies'] = bool(r.returncode != 0 and 'kabul edilen koşu listesi değil' in r.stderr)
    r = cr(runs, '--n-groups', '60', '--ext-run', 'ieee39_full_v1_ext_297bb456'); res['combined_60_with_ext_dies'] = bool(r.returncode != 0 and 'birlikte verilemez' in r.stderr)
    r = cr(runs_bad, '--n-groups', '120'); res['combined_manifest_mismatch_dies'] = bool(r.returncode != 0 and 'generator_version[:8]' in r.stderr)
    r = cr(tmp + os.sep + 'bos', '--n-groups', '120'); res['combined_no_ext_folder_dies'] = bool(r.returncode != 0 and 'belirsiz' in r.stderr)
    r = cr(runs, '--n-groups', '60'); res['combined_60_accepted_reaches_data'] = bool(r.returncode != 0 and 'FileNotFoundError' in r.stderr and 'DURDU' not in r.stderr)
    r = cr(runs, '--n-groups', '120'); res['combined_120_accepted_reaches_data'] = bool(r.returncode != 0 and 'FileNotFoundError' in r.stderr and 'DURDU' not in r.stderr)
    root = os.path.join(tmp, 'root'); os.makedirs(os.path.join(root, 'on_kayit'), exist_ok=True); os.makedirs(os.path.join(root, 'generator', 'v39_ext', '297bb456'), exist_ok=True)
    open(os.path.join(root, 'generator', 'v39_ext', '297bb456', 'full39.py'), 'w').write('# sentetik arşiv')
    for f_ in ('gen_core39.py', 'static_core39.py', 'static39.py'): shutil.copyfile(os.path.join(ROOT, f_), os.path.join(root, 'generator', f_))          # sürüm8 kökteki üç dosyadan (S8)
    old_sa_rel = 'analiz_kumesi_kilidi_ieee39_ek_Sa39.json'; old_sa_p = os.path.join(root, 'on_kayit', old_sa_rel)
    shutil.copyfile(os.path.join(PROJ, 'on_kayit', old_sa_rel), old_sa_p)                                                                  # eski son eksiz Sa39: geçersiz kılınmış kanıt (SHA sabit)
    def vl(lock, *extra):
        json.dump(lock, open(os.path.join(root, 'on_kayit', 'analiz_kumesi_kilidi_ieee39.json'), 'w'))
        return subprocess.run(py + [os.path.join(ROOT, 'verify_locks39.py'), '--root', root, '--runs-root', runs] + list(extra), capture_output=True, text=True, encoding='utf-8', errors='replace')
    base = dict(sha256={'on_kayit/x.md': '0' * 64}, dsa_test_evaluation_before_lock=False)
    r = vl(dict(base, analysis_set=dict(n_groups=60, fallback_c=True, split_groups=dict(train=36, val=9, cal=6, test=9), runs=['runs/ieee39_full_v1']))); res['verify_60_accepted'] = bool('analysis_set' not in r.stdout and 'eşleşen' in r.stdout and r.returncode in (0, 1) and 'Traceback' not in r.stderr)
    r = vl(dict(base, analysis_set=dict(n_groups=120, fallback_c=False, split_groups=dict(train=72, val=18, cal=12, test=18), runs=['runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_297bb456']))); res['verify_120_accepted'] = bool('analysis_set' not in r.stdout and 'eşleşen' in r.stdout and r.returncode in (0, 1) and 'Traceback' not in r.stderr)
    r = vl(dict(base, analysis_set=dict(n_groups=90, fallback_c=False, split_groups=dict(train=72, val=18, cal=12, test=18), runs=['runs/ieee39_full_v1']))); res['verify_90_rejected'] = bool('analysis_set.n_groups' in r.stdout and r.returncode == 1)
    r = vl(dict(base, analysis_set=dict(n_groups=120, fallback_c=True, split_groups=dict(train=72, val=18, cal=12, test=18), runs=['runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_297bb456']))); res['verify_fallback_contradiction_rejected'] = bool('fallback_c' in r.stdout)
    r = vl(dict(base, analysis_set=dict(n_groups=120, fallback_c=False, split_groups=dict(train=72, val=18, cal=12, test=18), runs=['runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_ABCDEF01']))); res['verify_bad_v8_rejected'] = bool('analysis_set.runs' in r.stdout)
    a60 = dict(base, analysis_set=dict(n_groups=60, fallback_c=True, split_groups=dict(train=36, val=9, cal=6, test=9), runs=['runs/ieee39_full_v1']))
    r = vl(a60, '--require', 'sa')
    res['verify_old_unsuffixed_sa_does_not_satisfy_require'] = bool(r.returncode == 1 and f'ek_Sa39_{V8}.json' in r.stdout and 'zorunlu ama yok' in r.stdout and 'geçersiz kılınmış kanıt' in r.stdout and 'SHA uyuşmuyor' not in r.stdout.replace('(SHA doğrulandı', ''))
    r = vl(a60, '--require', 'sb'); res['verify_old_unsuffixed_sa_does_not_satisfy_require_sb'] = bool(r.returncode == 1 and f'ek_Sa39_{V8}.json' in r.stdout and f'ek_Sb39_{V8}.json' in r.stdout)
    res['verify_old_sa_evidence_sha_verified'] = bool('geçersiz kılınmış kanıt (S8; SHA doğrulandı' in vl(a60).stdout)
    old_b = open(old_sa_p, 'rb').read(); open(old_sa_p, 'wb').write(old_b + b' '); r = vl(a60)
    res['verify_old_sa_evidence_tamper_detected'] = bool(r.returncode == 1 and 'geçersiz kılınmış kanıt SHA uyuşmuyor' in r.stdout); open(old_sa_p, 'wb').write(old_b)
    os.rename(old_sa_p, old_sa_p + '.bak'); r = vl(a60); res['verify_old_sa_evidence_missing_is_error'] = bool(r.returncode == 1 and 'geçersiz kılınmış kanıt eksik' in r.stdout); os.rename(old_sa_p + '.bak', old_sa_p)
    sa_new = os.path.join(root, 'on_kayit', f'analiz_kumesi_kilidi_ieee39_ek_Sa39_{V8}.json'); json.dump({}, open(sa_new, 'w')); r = vl(a60, '--require', 'sa')
    res['verify_suffixed_sa_is_verified_not_skipped'] = bool(r.returncode == 1 and 'kilit eki Sa39:' in r.stdout and 'zorunlu ama yok' not in r.stdout); os.remove(sa_new)
    r = subprocess.run(py + [os.path.join(ROOT, 'verify_locks39.py'), '--root', os.path.join(tmp, 'bos_kok'), '--runs-root', runs], capture_output=True, text=True, encoding='utf-8', errors='replace')
    res['verify_without_generator_files_dies'] = bool(r.returncode != 0 and 'sürüm hesaplanamadı' in (r.stderr + r.stdout))
    res['verify_frozen_has_s8'] = bool(_wl_frozen().get('on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md') == '70169642e82fa79d7ce2d04938ba6ed4946e8daaf92821cf201699fe0940ceee')
    return dict(pass_=bool(all(res.values())), checks=res, failed=[k for k, v in res.items() if not v])

def s_sa_path():
    """S-a39 klasörü manifestte 'runs/<ad>' (göreli) yazılır; kullanımda --runs-root'a göre çözülür: ağaç C: → E: kopyalansa da çalışır (static39.resolve ve audit sa_dir_of)."""
    res = {}
    def raises(fn):
        try: fn(); return False
        except SystemExit: return True
    tmp = P('sapath'); root_c = os.path.join(tmp, 'C', 'runs'); root_e = os.path.join(tmp, 'E', 'runs'); name = f'ieee39_static_a_{V8}'
    os.makedirs(os.path.join(root_c, name), exist_ok=True); json.dump(dict(generator_version=V), open(os.path.join(root_c, name, 'manifest.json'), 'w'))
    old_cfg, old_stage, old_out, old_smoke = st.CFG, st.STAGE, st.OUT, st.SMOKE
    try:
        st.configure(['--stage', 'b', '--runs-root', root_c]); d = os.path.join(root_c, name); rel = st.sa_rel(d)
        res['stored_relative'] = rel == 'runs/' + name and not os.path.isabs(rel) and ':' not in rel
        res['resolves_under_C'] = os.path.normcase(st.sa_resolve(rel)) == os.path.normcase(os.path.join(root_c, name))
        shutil.copytree(os.path.join(tmp, 'C'), os.path.join(tmp, 'E'))                    # ağacı başka köke kopyala (C: → E: benzetimi)
        st.configure(['--stage', 'b', '--runs-root', root_e])
        res['resolves_under_E'] = os.path.normcase(st.sa_resolve(rel)) == os.path.normcase(os.path.join(root_e, name)) and os.path.exists(os.path.join(st.sa_resolve(rel), 'manifest.json'))
        man = dict(static_a_dir=rel, static_a_generator_version=V)
        res['audit_resolves_under_E'] = os.path.normcase(au.sa_dir_of(man, root_e)) == os.path.normcase(os.path.join(root_e, name)) and os.path.exists(os.path.join(au.sa_dir_of(man, root_e), 'manifest.json'))
        res['audit_resolves_under_C'] = os.path.normcase(au.sa_dir_of(man, root_c)) == os.path.normcase(os.path.join(root_c, name))
        res['audit_rejects_absolute'] = raises(lambda: au.sa_dir_of(dict(static_a_dir='C:\\ieee39\\runs\\' + name), root_e)) and raises(lambda: au.sa_dir_of(dict(static_a_dir=os.path.join(root_c, name)), root_e))
        res['audit_rejects_traversal'] = raises(lambda: au.sa_dir_of(dict(static_a_dir='runs/../x'), root_e)) and raises(lambda: au.sa_dir_of(dict(static_a_dir='runs/a/b'), root_e)) and raises(lambda: au.sa_dir_of({}, root_e))
        res['audit_rejects_drive_colon'] = all(raises(lambda b=b: au.sa_dir_of(dict(static_a_dir=b), root_e)) for b in ('runs/C:x', 'runs/C:ieee39_static_a_deadbeef', 'runs/ieee39_static_a_deadbee:'))
        res['audit_rejects_wrong_name'] = all(raises(lambda b=b: au.sa_dir_of(dict(static_a_dir=b), root_e)) for b in ('runs/ieee39_static_a_deadbeef_x', 'runs/ieee39_static_b_deadbeef', 'runs/ieee39_static_a_DEADBEEF'))
        res['audit_rejects_other_version'] = raises(lambda: au.sa_dir_of(dict(static_a_dir='runs/ieee39_static_a_ffffffff', static_a_generator_version=V), root_e)) and raises(lambda: au.sa_dir_of(dict(static_a_dir=rel, static_a_generator_version=V, smoke=1), root_e))
        res['static_rejects_bad_rel'] = all(raises(lambda b=b: st.sa_resolve(b)) for b in ('runs/C:x', 'runs/../x', 'runs/ieee39_static_a_ffffffff', 'ieee39_static_a_' + V8, 'runs/a/b', os.path.join(root_c, name)))
        res['sa_rel_rejects_other_name'] = raises(lambda: st.sa_rel(os.path.join(root_c, 'ieee39_static_a_ffffffff'))) and raises(lambda: st.sa_rel(os.path.join(root_c, 'ieee39_static_b_' + V8)))
        res['resolve_rejects_colon_and_dotdot'] = raises(lambda: st.resolve('runs/C:x/y')) and raises(lambda: st.resolve('runs/../y'))
        st.CFG.sa_dir = os.path.join(tmp, 'baska', name); os.makedirs(st.CFG.sa_dir, exist_ok=True)
        res['locate_sa_outside_runs_dies'] = raises(lambda: st.locate_sa('x' * 64))
        # ---- N5: davranışsal — yalnız eski (son eksiz / başka sürüm8) kanıt varsa locate_sa durur
        def exit_msg(fn):
            try: fn(); return None
            except SystemExit as e: return str(e.code)
        old_v8 = '1e2ab319'; res['old_v8_differs_from_current'] = bool(old_v8 != V8 and st.SA_LOCK_NAME != 'analiz_kumesi_kilidi_ieee39_ek_Sa39.json' and V8 in st.SA_LOCK_NAME and st.SB_LOCK_NAME != 'analiz_kumesi_kilidi_ieee39_ek_Sb39.json')
        r_old = os.path.join(tmp, 'eski', 'runs'); os.makedirs(os.path.join(r_old, f'ieee39_static_a_{old_v8}'), exist_ok=True)
        json.dump(dict(generator_version=old_v8 + '0' * 56), open(os.path.join(r_old, f'ieee39_static_a_{old_v8}', 'manifest.json'), 'w'))
        st.configure(['--stage', 'b', '--runs-root', r_old]); st.CFG.sa_dir = None
        m1 = exit_msg(lambda: st.locate_sa('x' * 64)); res['locate_sa_old_version_folder_only_dies'] = bool(m1 and 'farklı kod sürümüyle' in m1)
        st.CFG.sa_dir = os.path.join(r_old, f'ieee39_static_a_{old_v8}'); m1b = exit_msg(lambda: st.locate_sa('x' * 64)); res['locate_sa_old_version_folder_explicit_dies'] = bool(m1b and 'farklı kod sürümüyle' in m1b)
        res['sa_name_ok_rejects_old_v8'] = bool(not st.sa_name_ok(f'ieee39_static_a_{old_v8}') and st.sa_name_ok(f'ieee39_static_a_{V8}'))
        r_new = os.path.join(tmp, 'yeni', 'runs'); d_new = os.path.join(r_new, f'ieee39_static_a_{V8}'); os.makedirs(d_new, exist_ok=True)
        json.dump(dict(generator_version=V), open(os.path.join(d_new, 'manifest.json'), 'w')); json.dump(dict(success=True), open(os.path.join(d_new, 'report.json'), 'w')); json.dump(dict(pass_=True), open(os.path.join(d_new, 'audit.json'), 'w'))
        onk_t = os.path.join(tmp, 'yeni', 'on_kayit'); os.makedirs(onk_t, exist_ok=True)
        shutil.copyfile(os.path.join(PROJ, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Sa39.json'), os.path.join(onk_t, 'analiz_kumesi_kilidi_ieee39_ek_Sa39.json'))      # eski son eksiz kilit eki yalnız var
        st.configure(['--stage', 'b', '--runs-root', r_new]); st.CFG.sa_dir = None; st.CFG.sa_lock = os.path.join(onk_t, st.SA_LOCK_NAME)
        m2 = exit_msg(lambda: st.locate_sa('x' * 64)); res['locate_sa_only_old_unsuffixed_lock_annex_dies'] = bool(m2 and 'kilit eki yok' in m2 and V8 in m2 and not os.path.exists(st.CFG.sa_lock))
    finally: st.CFG, st.STAGE, st.OUT, st.SMOKE = old_cfg, old_stage, old_out, old_smoke
    return dict(pass_=bool(all(res.values())), checks=res, failed=[k for k, v in res.items() if not v])

_FO = dict(alt=None, rec=None, J={}, keep=[])                     # alt: sınır kipi (x0[-1] değerleri kümesi → alt_equal, geri kalanı aynı çözüm); rec: x0[-1] kaydı; J: id(x) → taklit J; keep: id'lerin yaşaması için

def _flat_x(): return _s8_flat()

def _jmock(x):
    """Taklit J (x[0]'dan bağımsız): θ'da 2π-periyodik (1 − cos), V_2'de içbükey (tepe V_2 = 1,09 → yol boyunca t = 0,3'te yükselir); x̂ = _s8_flat için tam 100."""
    x = np.asarray(x, float); r = _s8_flat(); NB = sc.NB
    return float(100.0 + 10.0 * np.sum(1.0 - np.cos(x[:NB - 1] - r[:NB - 1])) + 200.0 * 0.09 ** 2 - 200.0 * (abs(x[NB - 1 + 2]) - 1.09) ** 2)

def _jfun(x, z=None, u=None, mask=None, C=None):
    """Kayıtlı çözümler için açıkça verilen J (id ile), diğer her şey (x̂, bariyer yolu) _jmock."""
    return _FO['J'].get(id(x), _jmock(x))

def _fake_outcome(x0):
    """x0'dan belirlenen taklit çözüm: None = yakınsamadı. J açıkça kaydedilir (_FO['J']), x[0]'a bağlı DEĞİL. Aynı x0 → aynı sonuç (aşama içi ve denetçi ile bire bir).
    k: 1 alt_low, 2 alt_high, 3 aynı çözüm (|ΔJ| ≤ tol_J), 4 alt_equal, 5 wrap_only, 6 sign_only (bara 3), 7 kanonik eşit ama |ΔJ| > tol_J (J koruması), 8 küresel V_ref < 0 (sign_only),
    9 alt_equal: Δθ = 2π + 0,3 (bariyer sarma ister) + V_2 kayması (bariyer iç tepe ister), diğer: aynı çözüm."""
    if _FO['rec'] is not None: _FO['rec'].append(float(x0[-1]))
    k = (4 if float(x0[-1]) in _FO['alt'] else 10) if _FO['alt'] is not None else int(round(abs(float(x0[-1])) * 1e6)) % 50
    if k == 0: return None
    x = _flat_x(); dj = 0.0
    if k == 1: x[1] += 3.0; dj = -3.0
    elif k == 2: x[1] += 4.0; dj = 4.0
    elif k == 3: x[1] += 5e-5; dj = 5e-5                           # |ΔJ| = 5e-5 ≤ tol_J (1e-4): aynı çözüm (d = 5e-5 < 1e-4)
    elif k == 4: x[1] += 0.3                                      # J aynı, durum farklı: alt_equal (j_barrier denetçiyle karşılaştırılır)
    elif k == 5: x[1] += 2 * np.pi                                # yalnız 2π: wrap_only
    elif k == 6: x[sc.NB - 1 + 3] = -x[sc.NB - 1 + 3]; x[3] += np.pi          # V işareti + π: sign_only
    elif k == 7: x[1] += 1e-9; dj = 5.0                           # d ≈ 1e-9 ama |ΔJ| = 5 > tol_J → alt_high
    elif k == 8: x = _s8_ops(('negref',))(x)                      # V_ref < 0, ref dışı θ + π: küresel işaret → sign_only
    elif k == 9: x[1] += 2 * np.pi + 0.3; x[sc.NB - 1 + 2] += 0.3  # alt_equal; bariyer: sarma + yol boyunca iç tepe
    else: x[1] += 1e-9 * k
    _FO['J'][id(x)] = 100.0 + dj; _FO['keep'].append(x)
    return x

def s_audit_t16():
    """Denetçinin bağımsız T16 yeniden hesabı (au.audit_t16) ile üretim kodu (st.t16 / st.t16_select_b + t16_run) aynı sentetik kayıtlarda ve aynı taklit çözücüde: iki seçim kuralı (S-a anahtar 406,
    record_id sırası; S-b anahtar 408, sıralı indeks) her alanda uyuşur; rapordaki T16 bozulursa denetim düşer; test grubu dosyaları denetçide açılmaz (bozuk içerikli)."""
    res = {}; tmp = P('audit_t16'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    rng = np.random.default_rng(7); splits = {0: 'train', 1: 'train', 2: 'train', 3: 'train', 4: 'train', 5: 'val', 6: 'val', 7: 'cal', 8: 'test', 9: 'test'}
    byop = dict(o=dict(u=[1.0])); n = 60
    def make(rd, stage):
        os.makedirs(rd, exist_ok=True); allr = []
        for gid, sp in splits.items():
            ids = np.array([f'r{int(rng.integers(0, 2**40)):012x}_{gid}_{i}' for i in range(n)])
            ok = rng.random(n) < (0.9 if stage == 'a' else 0.8); feas = (rng.random(n) < 0.85).astype(int)
            xh = np.tile(_flat_x(), (n, 1)); xh[~ok] = np.nan
            cols = dict(record_id=ids, split=np.array([sp] * n), op_id=np.array(['o'] * n), se_code=np.where(ok, 'ok', 'nonconv'), feasible=feas, x_hat=xh,
                        z=np.zeros((n, 229)), mask_avail=np.ones((n, 229), bool))
            np.savez_compressed(os.path.join(rd, f'records_g{gid}.npz'), **cols)
            if sp != 'test': allr += sc.load_records(os.path.join(rd, f'records_g{gid}.npz'))
        return allr
    real = (sc.wls_masked, st.j_obj, au.wls_masked_a, au.j_a)
    old = (st.CFG, st.STAGE, st.OUT, st.SMOKE, dict(st.SPLIT_OF))
    def fw(z, u, mask, x0=None, **kw):
        x = _fake_outcome(x0); return dict(se_code='nonconv') if x is None else dict(se_code='ok', x_hat=x)
    _FO.update(alt=None, rec=None, J={}, keep=[])
    sc.wls_masked = fw; st.j_obj = _jfun; au.wls_masked_a = lambda z, u, mask, x0, C: _fake_outcome(x0); au.j_a = _jfun
    import inspect, textwrap
    def prod(stage, allr):
        if stage == 'a': return st.t16(allr, byop, (406,), 200)
        sel, r16 = st.t16_select_b([dict(group_id=g_, split=s_) for g_, s_ in sorted(splits.items())]); return st.t16_run(sel, byop, r16)
    def mutate(fn_name, pairs):                                                                                                         # denetçi işlevinin kaynağı bellek içinde değiştirilir (dosya değişmez)
        src = textwrap.dedent(inspect.getsource(getattr(au, fn_name)))
        for o_, n_ in pairs: assert src.count(o_) == 1, (fn_name, o_); src = src.replace(o_, n_)
        ns = dict(vars(au)); exec(compile(src, f'<mutant {fn_name}>', 'exec'), ns); return ns[fn_name]
    def audit_with(fn_name, pairs, rd, man, C, stage):
        orig = getattr(au, fn_name); setattr(au, fn_name, mutate(fn_name, pairs))
        try: return bool(au.audit_t16(rd, man, C, stage, byop)['pass_'])
        finally: setattr(au, fn_name, orig)
    MUTANTS = {'no_J_guard': ('t16_recompute', [('if d < D_SAME and abs(dj) <= tol:', 'if d < D_SAME:')]),
               'ceiling_strict_lt': ('t16_recompute', [('ceil = bool(n_alt <= allowed)', 'ceil = bool(n_alt < allowed)')]),
               'ceiling_lenient': ('t16_recompute', [('ceil = bool(n_alt <= allowed)', 'ceil = bool(n_alt <= allowed + 1)')]),
               'alias_swapped': ('t16_recompute', [('nsign += int(sgn); nwrap += int(not sgn)', 'nsign += int(not sgn); nwrap += int(sgn)')]),
               'alias_threshold_dropped': ('t16_recompute', [('if raw > D_SAME:', 'if True:')]),
               'no_global_V_ref_negation': ('canon_a', [('if V[REF] < 0:', 'if False:')]),
               'no_per_bus_negation': ('canon_a', [('if k != REF and V[k] < 0:', 'if False:')]),
               'dist_no_wrap': ('canon_dist', [('dth = np.abs(dth - 2 * np.pi * np.round(dth / (2 * np.pi)))', 'dth = np.abs(dth)')]),
               'barrier_no_wrap': ('barrier_a', [('dth = dth - 2 * np.pi * np.round(dth / (2 * np.pi))', 'dth = dth')]),
               'barrier_endpoints_only': ('barrier_a', [('for i in range(11):', 'for i in (0, 10):')]),
               'barrier_coarse_grid': ('barrier_a', [('for i in range(11):', 'for i in range(5):'), ('t = i / 10;', 't = i / 4;')]),
               'barrier_V_not_interpolated': ('barrier_a', [('(1 - t) * ah[NB - 1:] + t * as_[NB - 1:]', 'ah[NB - 1:]')])}
    try:
        st.configure(['--stage', 'b', '--runs-root', os.path.join(tmp, 'runs')]); st.SPLIT_OF.clear(); st.SPLIT_OF.update(splits)
        C = dict(group_splits=dict(splits), NB=sc.NB, REF=sc.REF); man = dict(seed=sc.SEED)
        res['seed_matches'] = bool(au.SEED == sc.SEED and au.C_MAX_T16 == st.C_MAX_T16 and au.TOL_J_REL == st.TOL_J_REL and au.D_SAME == st.D_SAME)
        for stage in ('a', 'b'):
            rd = os.path.join(tmp, 'run_' + stage); st.OUT = rd; st.STAGE = stage; allr = make(rd, stage)
            T16 = prod(stage, allr)
            for g_, s_ in splits.items():                                     # test grupları: denetçi açarsa patlasın
                if s_ == 'test': open(os.path.join(rd, f'records_g{g_}.npz'), 'wb').write(b'bozuk: test grubu dosyasi acilmamali')
            rp = os.path.join(rd, 'report.json'); json.dump(dict(tests=dict(T16=T16)), open(rp, 'w'), default=g._jdef)
            r = au.audit_t16(rd, man, C, stage, byop)
            res[f'{stage}_audit_passes_and_all_fields_agree'] = bool(r['pass_'] and r['mismatches'] == [])
            res[f'{stage}_nontrivial'] = bool(T16['selected'] == 200 and T16['multimin_low'] > 0 and T16['multimin_high'] > 0 and T16['nonconv_from_perturbed'] > 0 and T16['n_same_basin'] > 0
                                              and T16['alt_equal'] > 0 and T16['wrap_only'] > 0 and T16['sign_only'] > 0 and all('j_barrier' in x_ for x_ in T16['alt_records'] if x_['label'] == 'alt_equal') and len(T16['alt_records']) == T16['alt_low'] + T16['alt_high'] + T16['alt_equal']
                                              and T16['n_starts'] == 2 * (T16['selected'] - T16['skipped']) and (stage == 'b' or T16['skipped'] > 0))
            fk = ('max_diff', 'max_diff_same_solution', 'multimin_rate', 'max_rel_dJ_same_solution')
            res[f'{stage}_recomputed_equals_report'] = bool({k: v for k, v in r['recomputed'].items() if k not in fk} == {k: T16[k] for k in r['recomputed'] if k not in fk} and len(r['alt_equal_j_barrier']) == T16['alt_equal'])
            res[f'{stage}_j_barrier_compared'] = bool(all(abs(x_['j_barrier'] - b_) <= 1e-8 for x_, b_ in zip([y for y in T16['alt_records'] if y['label'] == 'alt_equal'], r['alt_equal_j_barrier'])))
            rep0 = json.load(open(rp, encoding='utf-8')); tam = {}
            def tamper(name, mut):
                j = json.loads(json.dumps(rep0)); mut(j['tests']['T16']); json.dump(j, open(rp, 'w')); tam[name] = not au.audit_t16(rd, man, C, stage, byop)['pass_']
            tamper('low', lambda t: t.__setitem__('multimin_low', t['multimin_low'] + 1)); tamper('records', lambda t: t['multimin_records'].append('x'))
            tamper('nstarts', lambda t: t.__setitem__('n_starts', t['n_starts'] - 1)); tamper('allowed', lambda t: t.__setitem__('allowed', t['allowed'] + 1))
            tamper('pass', lambda t: t.__setitem__('pass_', not t['pass_'])); tamper('relj', lambda t: t.__setitem__('max_rel_dJ_same_basin', 0.5)); tamper('cmax', lambda t: t.__setitem__('c_max', 0.5))
            tamper('skipped', lambda t: t.__setitem__('skipped', t['skipped'] + 1))
            tamper('alt_equal', lambda t: t.__setitem__('alt_equal', t['alt_equal'] + 1)); tamper('wrap_only', lambda t: t.__setitem__('wrap_only', t['wrap_only'] + 1)); tamper('sign_only', lambda t: t.__setitem__('sign_only', t['sign_only'] - 1))
            tamper('n_same_solution', lambda t: t.__setitem__('n_same_solution', t['n_same_solution'] + 1)); tamper('multimin_high_alias', lambda t: t.__setitem__('multimin_high', t['multimin_high'] + 1))
            tamper('max_diff_same_solution', lambda t: t.__setitem__('max_diff_same_solution', 0.5)); tamper('core_pass', lambda t: t.__setitem__('core_pass', not t['core_pass']))
            tamper('alt_records_label', lambda t: t['alt_records'][0].__setitem__('label', 'alt_high' if t['alt_records'][0]['label'] != 'alt_high' else 'alt_low'))
            tamper('alt_records_drop', lambda t: t['alt_records'].pop()); tamper('alt_records_id', lambda t: t['alt_records'][0].__setitem__('record_id', 'x'))
            ie = lambda t: next(i for i, y in enumerate(t['alt_records']) if y['label'] == 'alt_equal')
            tamper('j_barrier_changed', lambda t: t['alt_records'][ie(t)].__setitem__('j_barrier', t['alt_records'][ie(t)]['j_barrier'] + 1e-4)); tamper('j_barrier_missing', lambda t: t['alt_records'][ie(t)].pop('j_barrier'))
            tamper('alt_records_missing_field', lambda t: t.pop('alt_records'))
            def tol_ok():                                                                                       # j_barrier toleransı (S8 §2.8, mutlak 1e-8): +1e-10 kayma KABUL (yalnız rapor), +1e-4 reddedilir (yukarıda)
                j = json.loads(json.dumps(rep0)); y = j['tests']['T16']['alt_records'][ie(j['tests']['T16'])]; y['j_barrier'] += 1e-10; json.dump(j, open(rp, 'w')); return au.audit_t16(rd, man, C, stage, byop)['pass_']
            tam_ok = tol_ok()
            json.dump(rep0, open(rp, 'w')); killed = {k_: not audit_with(fn_, pr_, rd, man, C, stage) for k_, (fn_, pr_) in MUTANTS.items()}                 # N2: ana raporda denetçi mutantları
            # sınır senaryoları: n_alt == allowed (tavan tam sınırda geçer) ve allowed + 1 (düşer); üretim ve denetçi aynı x0 → aynı sonuç
            _FO['rec'] = []; _FO['alt'] = set(); Trec = prod(stage, allr); seq = list(_FO['rec']); _FO['rec'] = None; allowed_ = Trec['allowed']
            res[f'{stage}_boundary_seq_ok'] = bool(len(set(seq)) == len(seq) and len(seq) > allowed_ + 1 and Trec['alt_equal'] == 0)
            for tag, m_ in (('eq', allowed_), ('over', allowed_ + 1)):
                _FO['alt'] = set(seq[:m_]); Tb = prod(stage, allr); json.dump(dict(tests=dict(T16=Tb)), open(rp, 'w'), default=g._jdef)
                res[f'{stage}_boundary_{tag}_production'] = bool(Tb['alt_equal'] == m_ and Tb['n_starts'] == Trec['n_starts'] and Tb['ceiling_pass'] is (tag == 'eq') and Tb['pass_'] is (tag == 'eq') and Tb['allowed'] == allowed_)
                res[f'{stage}_boundary_{tag}_audit_agrees'] = bool(au.audit_t16(rd, man, C, stage, byop)['pass_'])
                for k_, (fn_, pr_) in MUTANTS.items(): killed[k_] = killed[k_] or not audit_with(fn_, pr_, rd, man, C, stage)
            _FO['alt'] = None
            res[f'{stage}_audit_mutants_all_killed'] = bool(all(killed.values())); res[f'{stage}_audit_mutants_detail'] = killed
            json.dump(dict(tests=dict()), open(rp, 'w')); tam['missing'] = not au.audit_t16(rd, man, C, stage, byop)['pass_']
            res[f'{stage}_tamper_fails_audit'] = bool(all(tam.values())); res[f'{stage}_tamper_detail'] = tam; res[f'{stage}_j_barrier_tiny_shift_tolerated'] = bool(tam_ok)
    finally:
        _FO.update(alt=None, rec=None, J={}, keep=[])
        sc.wls_masked, st.j_obj, au.wls_masked_a, au.j_a = real; st.CFG, st.STAGE, st.OUT, st.SMOKE = old[:4]; st.SPLIT_OF.clear(); st.SPLIT_OF.update(old[4])
    res['mocks_restored'] = bool((sc.wls_masked, st.j_obj, au.wls_masked_a, au.j_a) == real)
    flat = {k: v for k, v in res.items() if not isinstance(v, dict)}
    return dict(pass_=bool(all(flat.values()) and all(all(v.values()) for v in res.values() if isinstance(v, dict))), checks=res, failed=[k for k, v in flat.items() if not v])

def s_audit_access():
    """audit_access: 60 grup yedeğinde yalnız ana koşu girdileri günlükte → geçer (points_sha_ext None zorunlu sayılmaz); 120 grupta ek koşu points.json girdisi eksikse → düşer."""
    res = {}; tmp = P('audit_access'); shutil.rmtree(tmp, ignore_errors=True); runs = os.path.join(tmp, 'runs'); run = os.path.join(runs, 'ieee39_static_a_deadbeef'); os.makedirs(run)
    ext = 'ieee39_full_v1_ext_297bb456'
    for rel in ('ieee39_full_v1/points.json', f'{ext}/points.json', f'{ext}/manifest.json'):
        os.makedirs(os.path.dirname(os.path.join(runs, rel)), exist_ok=True); open(os.path.join(runs, rel), 'w').write('sentetik ' + rel)
    fs = dict(kilit='on_kayit/ieee39_freeze.json', main_pts='runs/ieee39_full_v1/points.json', ext_pts=f'runs/{ext}/points.json', ext_man=f'runs/{ext}/manifest.json',
              main_split='on_kayit/split_assignment_ieee39.json', ext_split='on_kayit/split_assignment_ieee39_ext.json', schema='feature_schema_ieee39_1.3.0.json',
              c3='c3_rules39.json', core='generator/gen_core39.py', contract='on_kayit/IEEE39_VERI_SOZLESMESI.md')
    ph = lambda rel: os.path.join(runs, rel[len('runs/'):]) if rel.startswith('runs/') else os.path.join(PROJ, rel)
    sh = {k: st.file_sha(ph(v)) for k, v in fs.items()}
    roles = dict(kilit='kilit', main_pts='girdi: nokta verisi (sentetik)', ext_pts='girdi: nokta verisi (sentetik)', ext_man='ek koşu manifest (generator_version[:8] denetimi)',
                 main_split='bölme otoritesi (sentetik)', ext_split='bölme otoritesi (sentetik)', schema='özellik şeması (sentetik)', c3='C3 kural dosyası', core='kod (SHA denetimi)', contract='sözleşme (SHA denetimi)')
    def log(keys):
        with open(os.path.join(run, 'access_log.jsonl'), 'w', encoding='utf-8') as fo:
            for k in keys: fo.write(json.dumps(dict(path=fs[k], sha256=sh[k], role=roles[k])) + chr(10))
    man = dict(lock_sha=sh['kilit'], points_sha_main=sh['main_pts'], points_sha_ext=None, split_sha_main=sh['main_split'], split_sha_ext=None, feature_schema_sha=sh['schema'],
               c3_rules_sha=sh['c3'], gen_core39_sha=sh['core'], contract_sha=sh['contract'], smoke=1)
    C = dict(group_splits={}); old = au.ACC; main_keys = ['kilit', 'main_pts', 'main_split', 'schema', 'c3', 'core', 'contract']
    try:
        au.ACC = dict(run_ext=None, run_names=['ieee39_full_v1'])
        log(main_keys); r60 = au.audit_access(run, runs, man, C, 'a')
        res['n60_main_only_passes'] = bool(r60['pass_'] and r60['missing_required'] == [])
        man120 = dict(man, points_sha_ext=sh['ext_pts'], split_sha_ext=sh['ext_split']); au.ACC = dict(run_ext=ext, run_names=['ieee39_full_v1', ext])
        log(main_keys + ['ext_pts', 'ext_split', 'ext_man']); r120 = au.audit_access(run, runs, man120, C, 'a')
        res['n120_full_passes'] = bool(r120['pass_'] and r120['missing_required'] == [])
        log(main_keys + ['ext_split', 'ext_man']); r_no_pts = au.audit_access(run, runs, man120, C, 'a')
        res['n120_ext_points_missing_fails'] = bool(not r_no_pts['pass_'] and 'girdi: nokta verisi' in r_no_pts['missing_required'])
        log(main_keys + ['ext_pts', 'ext_split']); r_no_man = au.audit_access(run, runs, man120, C, 'a')
        res['n120_ext_manifest_missing_fails'] = bool(not r_no_man['pass_'] and 'ek koşu manifest' in r_no_man['missing_required'])
        au.ACC = dict(run_ext=None, run_names=['ieee39_full_v1']); log(main_keys[1:]); r_nolock = au.audit_access(run, runs, man, C, 'a')
        res['n60_missing_lock_fails'] = bool(not r_nolock['pass_'] and 'kilit' in r_nolock['missing_required'])
    finally: au.ACC = old
    return dict(pass_=bool(all(res.values())), checks=res, failed=[k for k, v in res.items() if not v])

# ---------------------------------------------------------------- write_lock39 ve labelval39 sınamaları (sentetik; ANDES TDS yok)
def _quiet(fn):
    """fn() çağrısını stdout/stderr bastırarak çalıştırır. Döner: (SystemExit mi, çıkış kodu/mesajı)."""
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try: r = fn(); return False, r
        except SystemExit as e: return True, e.code

def _wl_frozen():
    for n in ast.parse(open(os.path.join(ROOT, 'verify_locks39.py'), encoding='utf-8').read()).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == 'FROZEN': return ast.literal_eval(n.value)

def _wl_root(tmp, n):
    """Sentetik depo: dondurulmuş/kod dosyaları gerçek depodan kopya (SHA'lar gerçek), koşu klasörleri sahte ve küçük."""
    import write_lock39 as wl
    root = os.path.join(tmp, f'root{n}'); runs = os.path.join(root, 'runs')
    def cp(rel):
        d = os.path.join(root, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(os.path.join(PROJ, rel), d)
    sums = open(os.path.join(PROJ, 'kaynaklar', 'sigma', 'SHA256SUMS'), encoding='utf-8').read().split(chr(10))
    for rel in set(_wl_frozen()) | {'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json'} | set(wl.REQUIRED_CODE) | {f'on_kayit/{x}' for x in wl.DEFS} | {'generator/combined_report39.py', 'generator/verify_locks39.py', 'generator/v39_ext/297bb456/full39.py', 'on_kayit/split_assignment_ieee39_ext.json',
                                                                                              'on_kayit/EK_S_STATIK_TEMIZ.md', 'on_kayit/EK_Sb_SIBER_TUREVLER.md', 'kaynaklar/sigma/SHA256SUMS'} | {'kaynaklar/sigma/' + l.split(maxsplit=1)[1].strip().lstrip('*') for l in sums if l.strip()}: cp(rel)
    ctx = wl.Ctx(root, runs); J = lambda p, o: (os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(o, open(p, 'w', encoding='utf-8')))
    for k, rn, split_rel, gv in (('main', 'ieee39_full_v1', 'on_kayit/split_assignment_ieee39.json', 'a' * 64), ('ext', 'ieee39_full_v1_ext_297bb456', 'on_kayit/split_assignment_ieee39_ext.json', '297bb456' + '0' * 56)):
        if k == 'ext' and n == 60: continue
        d = os.path.join(runs, rn)
        os.makedirs(d, exist_ok=True)
        for f in ('labels.json', 'points.json', 'report.json', 's4_cct.jsonl', 's5_refine.jsonl', 'env_pip_freeze.txt'): open(os.path.join(d, f), 'w').write(f'sentetik {k} {f}')
        shutil.copyfile(os.path.join(PROJ, split_rel), os.path.join(d, 'split_assignment.json'))
        J(os.path.join(d, 'audit.json'), dict(pass_=True)); J(os.path.join(d, 'manifest.json'), dict(generator_version=gv, split_sha=wl.MAIN_SPLIT_SHA if k == 'main' else wl.EXT_SPLIT_SHA))
        J(os.path.join(d, f'phase_done_{k}.json'), dict(success=True, audit_sha=wl.sha(os.path.join(d, 'audit.json')), files={f: wl.sha(os.path.join(d, f)) for f in wl.RUN_FILES}))
    acc = wl.accept_set(dict(runs=['runs/ieee39_full_v1'] + (['runs/ieee39_full_v1_ext_297bb456'] if n == 120 else []), n_groups=n, split_groups=dict(wl.ACCEPT_SETS[n]['split']), fallback_c=wl.ACCEPT_SETS[n]['fallback_c']),
                        wl.ext_gv_of(ctx), wl.archive_ok_of(ctx), wl.die)
    fsha = lambda rn: {x: wl.sha(os.path.join(runs, rn, x + '.json')) for x in ('report', 'audit', 'labels', 'points')}
    J(os.path.join(runs, 'ieee39_combined_v1', 'report.json'), dict(analysis_acceptance=acc, combined=dict(t8=dict(pass_=True), all_audits_pass=True, all_phase_done_success=True),
                                                                    main=dict(file_sha=fsha('ieee39_full_v1')), ext=dict(file_sha=fsha('ieee39_full_v1_ext_297bb456')) if n == 120 else None))
    lv = os.path.join(runs, 'ieee39_labelval_v1'); os.makedirs(lv, exist_ok=True)
    import labelval39 as lvm
    rn_ = acc['run_names']; pdk = lambda r: 'phase_done_main.json' if r == 'ieee39_full_v1' else 'phase_done_ext.json'
    lman = dict(script='generator/labelval39.py', script_sha='0' * 64, gen_core39_sha=wl.GEN_CORE_SHA, freeze_sha=wl.sha(os.path.join(root, 'on_kayit', 'ieee39_freeze.json')), consts=dict(THETA=0.25, THETA_S=0.2, TF=1.0, TPOST=5.0, H0=1 / 120),
                rng=dict(seed=20261105, spawn_key_safe=[3901, 1], spawn_key_unsafe=[3901, 2]), n=100, unsafe_subsample=0, runs=rn_, inputs={f'{r}/{f}': wl.sha(os.path.join(runs, r, f)) for r in rn_ for f in wl.LV_INPUTS},
                phase_done_sha={r: wl.sha(os.path.join(runs, r, pdk(r))) for r in rn_}, split_sha=dict(main=wl.MAIN_SPLIT_SHA, ext=wl.EXT_SPLIT_SHA), sample_keys=[], unsafe_keys=[], estimate=dict(n_runs=200, tds_equivalent=660.0))
    lman['manifest_id'] = lvm.manifest_id(lman); lman.update(created='2026-11-08 00:00:00', python='3', numpy='x', platform='sentetik')
    J(os.path.join(lv, 'manifest.json'), lman)
    J(os.path.join(lv, 'report.json'), dict(manifest_id=lman['manifest_id'], n_safe_sampled=100, n_unsafe_sampled=0, inconclusive=dict(count=0, list=[]), flips_at_theta=dict(count=0, list=[]),
                                            criterion=dict(pass_=True, flips=0, inconclusive=0), rule_of_three=dict(n=100, upper_95_pct_bound=0.03)))
    open(os.path.join(lv, 'trials.jsonl'), 'w').write('')
    return ctx

def _wl_run(ctx, stage, n, lock_sha, sa_sha=None):
    """Sentetik bitmiş statik koşu klasörü (manifest/report/audit + n kayıt dosyası)."""
    import write_lock39 as wl
    V = ctx.version(); name = f'ieee39_static_{stage}_{V[:8]}'; d = os.path.join(ctx.runs, name); os.makedirs(d, exist_ok=True)
    man = dict(stage=stage, smoke=False, generator_version=V, lock_sha=lock_sha, feature_schema_sha=ctx.sha(wl.SCHEMA_REL), ek_s_sha=ctx.sha('on_kayit/EK_S_STATIK_TEMIZ.md'), ek_sb_sha=ctx.sha('on_kayit/EK_Sb_SIBER_TUREVLER.md'))
    if sa_sha: man['static_a_lock_annex_sha'] = sa_sha
    json.dump(man, open(os.path.join(d, 'manifest.json'), 'w')); json.dump(dict(success=True, smoke=False), open(os.path.join(d, 'report.json'), 'w')); json.dump(dict(pass_=True), open(os.path.join(d, 'audit.json'), 'w'))
    for i in range(n): open(os.path.join(d, f'records_g{i}.npz'), 'wb').write(f'g{i}'.encode())
    open(os.path.join(d, 'records_index.jsonl'), 'w').write('{}')
    return 'runs/' + name

def _wl_mut(path, fn):
    """JSON dosyasını geçici değiştirir; döner: eski bayt (geri yazmak için)."""
    old = open(path, 'rb').read(); d = json.loads(old); fn(d); open(path, 'w', encoding='utf-8').write(json.dumps(d)); return old

def s_write_lock():
    """write_lock39: ana kilit 120/60 gidiş-dönüş (verify_locks39 + static39.check_inputs), Sa39/Sb39, onay eki (static39.verify_annex), ret yolları, on_kayit üzerine yazmama, göreli run_dir."""
    import write_lock39 as wl
    res = {}; tmp = P('writelock'); os.makedirs(tmp, exist_ok=True); py = [sys.executable, '-B', '-X', 'utf8', os.path.join(ROOT, 'verify_locks39.py')]
    def vl(ctx, req): r = subprocess.run(py + ['--root', ctx.root, '--runs-root', ctx.runs, '--require', req], capture_output=True, text=True, encoding='utf-8', errors='replace'); return r.returncode, r.stdout
    # sabit/eşitlik: static39 ile aynı sabitler, verify_annex alanları, S7 kaydı
    res['consts_match_static39'] = bool(wl.GEN_CORE_SHA == st.GEN_CORE_SHA and wl.MAIN_SPLIT_SHA == st.MAIN_SPLIT_SHA and wl.EXT_SPLIT_SHA == st.EXT_SPLIT_SHA and wl.BUDGET_CAP == st.BUDGET_CAP
                                        and tuple(wl.REQUIRED_CODE) == tuple(st.REQUIRED_CODE) and tuple(wl.CT_CROSS) == tuple(st.CT_CROSS) and wl.CODETEST_TAG == st.CODETEST_TAG)
    import inspect
    res['annex_fields_in_verify_annex'] = bool(len(wl.ANNEX_FIELDS) >= 12 and all(f"'{k}'" in inspect.getsource(st.verify_annex) for k in wl.ANNEX_FIELDS))
    res['s7_frozen_in_verify_locks'] = bool(_wl_frozen().get('on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md') == wl.S7_SHA == st.file_sha(os.path.join(PROJ, wl.S7_REL)))
    res['s8_frozen_in_verify_locks'] = bool(_wl_frozen().get('on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md') == wl.S8_SHA == st.file_sha(os.path.join(PROJ, wl.S8_REL)) == '70169642e82fa79d7ce2d04938ba6ed4946e8daaf92821cf201699fe0940ceee')
    res['annex_fields_has_s8_and_verify_annex_parity'] = bool('s8_sha256' in wl.ANNEX_FIELDS and 's7_sha256' in wl.ANNEX_FIELDS)
    ctx0 = wl.Ctx(PROJ, None)
    res['lock_names_match'] = bool(os.path.basename(wl.LOCK_REL) == st.LOCK_NAME and os.path.basename(ctx0.sa_rel()) == st.SA_LOCK_NAME and os.path.basename(ctx0.sb_rel()) == st.SB_LOCK_NAME
                                   and st.SA_LOCK_NAME == f'analiz_kumesi_kilidi_ieee39_ek_Sa39_{V8}.json' and st.SB_LOCK_NAME == f'analiz_kumesi_kilidi_ieee39_ek_Sb39_{V8}.json' and ctx0.version() == st.V)
    for n in (120, 60):
        ctx = _wl_root(tmp, n); base = ['--root', ctx.root, '--runs-root', ctx.runs]; lockp = ctx.P(wl.LOCK_REL); M = ['main'] + base + ['--attest-no-dsa-test-eval', '--labelval', 'ieee39_labelval_v1', '--n-groups', str(n), '--gate', 'sentetik']
        raises = lambda argv: _quiet(lambda: wl.main(argv))[0]
        res[f'{n}_main_needs_attest'] = raises([x for x in M if x != '--attest-no-dsa-test-eval'])
        res[f'{n}_main_needs_labelval_choice'] = raises(['main'] + base + ['--attest-no-dsa-test-eval', '--n-groups', str(n)]) and raises(M + ['--labelval-waived', 'x'])
        res[f'{n}_main_wrong_n_groups_refused'] = raises(M[:-4] + ['--n-groups', str(180 - n)])             # birleşik rapor farklı kabul kümesiyle üretilmiş
        rp = os.path.join(ctx.runs, 'ieee39_labelval_v1', 'report.json'); old = _wl_mut(rp, lambda d: d['criterion'].__setitem__('pass_', False))
        res[f'{n}_main_refuses_failed_labelval'] = raises(M); open(rp, 'wb').write(old)
        ap = os.path.join(ctx.runs, 'ieee39_full_v1', 'audit.json'); old = _wl_mut(ap, lambda d: d.__setitem__('pass_', False)); res[f'{n}_main_refuses_failed_audit'] = raises(M); open(ap, 'wb').write(old)
        cp_ = os.path.join(ctx.runs, 'ieee39_combined_v1', 'report.json'); old = _wl_mut(cp_, lambda d: d['combined']['t8'].__setitem__('pass_', False)); res[f'{n}_main_refuses_failed_combined'] = raises(M); open(cp_, 'wb').write(old)
        lvd = os.path.join(ctx.runs, 'ieee39_labelval_v1'); lvm_, lvr_ = os.path.join(lvd, 'manifest.json'), os.path.join(lvd, 'report.json')
        def lv_edit(fn, fix_id=True):
            om, orr = open(lvm_, 'rb').read(), open(lvr_, 'rb').read(); m_, r_ = json.loads(om), json.loads(orr); fn(m_, r_)
            if fix_id: m_['manifest_id'] = lvm.manifest_id(m_); r_['manifest_id'] = m_['manifest_id']
            json.dump(m_, open(lvm_, 'w')); json.dump(r_, open(lvr_, 'w')); return om, orr
        def lv_refused(key, fn, frag, fix_id=True):
            om, orr = lv_edit(fn, fix_id); ex_, msg = _quiet(lambda: wl.main(M)); open(lvm_, 'wb').write(om); open(lvr_, 'wb').write(orr); res[f'{n}_lval_{key}'] = bool(ex_ and frag in str(msg))
        import labelval39 as lvm
        first_in = lambda m_: sorted(m_['inputs'])[0]
        lv_refused('runs_mismatch', lambda m_, r_: m_.__setitem__('runs', m_['runs'] + ['ieee39_full_v1_ext_deadbeef']), 'manifest.runs')
        lv_refused('input_sha_changed', lambda m_, r_: m_['inputs'].__setitem__(first_in(m_), '0' * 64), 'girdi SHA')
        lv_refused('manifest_id_report_mismatch', lambda m_, r_: r_.__setitem__('manifest_id', '0' * 64), 'manifest_id', fix_id=False)
        lv_refused('manifest_edited_after_id', lambda m_, r_: m_.__setitem__('n', 101), 'manifest_id', fix_id=False)
        lv_refused('gen_core_sha_mismatch', lambda m_, r_: m_.__setitem__('gen_core39_sha', '0' * 64), 'gen_core39_sha')
        lv_refused('n_safe_below_100', lambda m_, r_: r_.__setitem__('n_safe_sampled', 99), 'n_safe_sampled')
        lv_refused('inconclusive_nonzero', lambda m_, r_: r_['inconclusive'].__setitem__('count', 1), 'inconclusive')
        ex_, msg = _quiet(lambda: wl.main(['main'] + base + ['--attest-no-dsa-test-eval', '--labelval-waived', 'kullanıcı kararı', '--n-groups', str(n)])); res[f'{n}_waiver_with_lval_folder_refused'] = bool(ex_ and 'waiver' in str(msg))
        os.rename(lvd, lvd + '_bak')
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): wl.main(['main'] + base + ['--attest-no-dsa-test-eval', '--labelval-waived', 'kullanıcı kararı', '--n-groups', str(n), '--dry'])
        res[f'{n}_waiver_writes_claim_limit'] = bool(wl.LV_WAIVER_CLAIM in buf.getvalue() and 'IEEE39 CCT etiketleri 5 s pencereyle, bağımsız doğrulamasız; yanlış-güvenli yönde yanlılık dışlanmadı' in buf.getvalue() and not os.path.exists(lockp))
        os.rename(lvd + '_bak', lvd)
        pdp_ = os.path.join(ctx.runs, 'ieee39_full_v1', 'phase_done_main.json'); old = _wl_mut(pdp_, lambda d: d['files'].__setitem__('s4_cct.jsonl', '0' * 64))
        ex_, msg = _quiet(lambda: wl.main(M)); open(pdp_, 'wb').write(old); res[f'{n}_main_refuses_stale_phase_done_files'] = bool(ex_ and 'phase_done.files' in str(msg))
        old = _wl_mut(cp_, lambda d: d['main']['file_sha'].__setitem__('report', '0' * 64)); ex_, msg = _quiet(lambda: wl.main(M)); open(cp_, 'wb').write(old); res[f'{n}_main_refuses_stale_combined_file_sha'] = bool(ex_ and 'file_sha' in str(msg))
        ok_dry, _ = _quiet(lambda: wl.main(M + ['--dry'])); res[f'{n}_dry_writes_nothing'] = bool(not ok_dry and not os.path.exists(lockp))
        ex, _ = _quiet(lambda: wl.main(M)); res[f'{n}_main_written'] = bool(not ex and os.path.exists(lockp))
        L = json.load(open(lockp, encoding='utf-8')); A_ = L['analysis_set']
        res[f'{n}_main_fields'] = bool(A_['n_groups'] == n and A_['fallback_c'] is (n == 60) and A_['split_groups'] == st.ACCEPT_SETS[n]['split'] and len(A_['runs']) == (2 if n == 120 else 1) and L['dsa_test_evaluation_before_lock'] is False
                                       and f'runs/ieee39_combined_v1/report.json' in L['sha256'] and 'generator/gen_core39.py' in L['sha256'] and L['sha256']['generator/gen_core39.py'] == st.GEN_CORE_SHA
                                       and 'runs/ieee39_full_v1/points.json' in L['sha256'] and 'runs/ieee39_full_v1/split_assignment.json' in L['sha256'] and ('on_kayit/split_assignment_ieee39_ext.json' in L['sha256']) == (n == 120)
                                       and L['label_validation']['pass_'] is True)
        rc, out = vl(ctx, 'main'); res[f'{n}_main_verify_locks39_rc0'] = bool(rc == 0)
        old_ = (st.CFG, st.STAGE, st.OUT, st.SMOKE, st.ACC, st.N_GROUPS, st.RUN_EXT)
        try:
            st.configure(['--stage', 'a', '--smoke', '1', '--runs-root', ctx.runs, '--lock', lockp]); ex, r = _quiet(lambda: st.check_inputs())
            res[f'{n}_main_static39_check_inputs'] = bool(not ex and st.N_GROUPS == n and (st.RUN_EXT is None) == (n == 60))
        finally: st.CFG, st.STAGE, st.OUT, st.SMOKE, st.ACC, st.N_GROUPS, st.RUN_EXT = old_; st.ACCESS_BUF.clear()
        h0 = st.file_sha(lockp); res[f'{n}_main_overwrite_refused'] = bool(raises(M) and raises(M + ['--overwrite']) and st.file_sha(lockp) == h0)
        res[f'{n}_old_unsuffixed_sa_does_not_satisfy_require_sa'] = bool(vl(ctx, 'sa')[0] != 0)          # Sa39 henüz yok; eski son eksiz kanıt dosyası --require sa'yı karşılamaz
        # ---- Sa39
        lsha = st.file_sha(lockp); ra = _wl_run(ctx, 'a', n, lsha); SA = ['sa'] + base + ['--run', ra, '--gate', 'sentetik', '--open-item', 'N1']; da = ctx.P(ra)
        for nm, mut, fn in (('report_success_false', 'report.json', lambda d: d.__setitem__('success', False)), ('audit_fail', 'audit.json', lambda d: d.__setitem__('pass_', False)),
                            ('audit_verdict_missing', 'audit.json', lambda d: (d.pop('pass_'), d.__setitem__('audit_verdict', True))), ('audit_pass_null', 'audit.json', lambda d: d.__setitem__('pass_', None)),
                            ('report_success_missing', 'report.json', lambda d: d.pop('success')), ('manifest_lock_sha_bad', 'manifest.json', lambda d: d.__setitem__('lock_sha', '0' * 64)),
                            ('manifest_version_bad', 'manifest.json', lambda d: d.__setitem__('generator_version', 'f' * 64)), ('smoke_manifest', 'manifest.json', lambda d: d.__setitem__('smoke', True))):
            old = _wl_mut(os.path.join(da, mut), fn); res[f'{n}_sa_refuses_{nm}'] = raises(SA); open(os.path.join(da, mut), 'wb').write(old)
        open(os.path.join(da, 'stop.json'), 'w').write('{}'); res[f'{n}_sa_refuses_stop_json'] = raises(SA); os.remove(os.path.join(da, 'stop.json'))
        os.remove(os.path.join(da, 'records_g0.npz')); res[f'{n}_sa_refuses_missing_record'] = raises(SA); open(os.path.join(da, 'records_g0.npz'), 'wb').write(b'g0')
        for bad_run in (os.path.abspath(da), da.replace('\\', '/'), 'runs/../x', ra.replace('runs/', ''), 'runs/ieee39_static_a_smoke_' + ra[-8:], ra + '/', 'C:' + ra, ra.replace('static_a', 'static_b')):
            res[f'{n}_sa_run_dir_relative_enforced[{bad_run[-30:]}]'] = raises(['sa'] + base + ['--run', bad_run])
        ex, _ = _quiet(lambda: wl.main(SA)); sap = ctx.P(ctx.sa_rel()); res[f'{n}_sa_written'] = bool(not ex and os.path.exists(sap))
        S_ = json.load(open(sap, encoding='utf-8'))
        res[f'{n}_sa_fields'] = bool(S_['run_dir'] == ra and not os.path.isabs(S_['run_dir']) and S_['parent_lock_sha'] == lsha and S_['parent_files_unchanged'] is True and S_['parent_files_checked'] == len(L['sha256'])
                                     and S_['report_success'] is True and S_['audit_verdict'] is True and S_['generator_version'] == ctx.version() and S_['dsa_test_evaluation_before_lock'] is False
                                     and sum(k.startswith('records_g') for k in S_['static_a_files']) == n and {'manifest.json', 'report.json', 'audit.json'} <= set(S_['static_a_files']))
        res[f'{n}_sa_name_versioned'] = bool(os.path.basename(sap) == st.SA_LOCK_NAME and sap.endswith(f'_ek_Sa39_{ctx.version()[:8]}.json') and not os.path.exists(ctx.P('on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json') + '.yeni'))
        res[f'{n}_sa_verify_locks39_rc0'] = bool(vl(ctx, 'sa')[0] == 0); res[f'{n}_sa_overwrite_refused'] = raises(SA)
        # ---- Sb39
        sasha = st.file_sha(sap); rb = _wl_run(ctx, 'b', n, lsha, sasha); SB = ['sb'] + base + ['--run', rb]; db = ctx.P(rb)
        old = _wl_mut(os.path.join(db, 'manifest.json'), lambda d: d.__setitem__('static_a_lock_annex_sha', '0' * 64)); res[f'{n}_sb_refuses_wrong_sa_sha'] = raises(SB); open(os.path.join(db, 'manifest.json'), 'wb').write(old)
        old = _wl_mut(os.path.join(db, 'audit.json'), lambda d: d.pop('pass_')); res[f'{n}_sb_refuses_audit_verdict_missing'] = raises(SB); open(os.path.join(db, 'audit.json'), 'wb').write(old)
        ex, _ = _quiet(lambda: wl.main(SB)); sbp = ctx.P(ctx.sb_rel()); res[f'{n}_sb_written'] = bool(not ex and os.path.exists(sbp))
        B_ = json.load(open(sbp, encoding='utf-8'))
        res[f'{n}_sb_fields'] = bool(B_['root_lock_sha'] == lsha and B_['parent_lock_sha'] == sasha and B_['run_dir'] == rb and B_['audit_verdict'] is True and B_['report_success'] is True
                                     and B_['parent_files_checked'] == len(L['sha256']) + len(S_['static_a_files']) and 'static_b_files' in B_)
        res[f'{n}_sb_name_versioned'] = bool(os.path.basename(sbp) == st.SB_LOCK_NAME)
        res[f'{n}_sb_verify_locks39_rc0'] = bool(vl(ctx, 'sb')[0] == 0)
        # ---- onay eki (yalnız 120 bağlamında; static39.verify_annex gerçek)
        if n != 120: continue
        V = ctx.version(); ct_dir = os.path.join(ctx.runs, st.CODETEST_TAG + V[:8]); os.makedirs(ct_dir, exist_ok=True)
        ctm = dict(generator_version=V, **{k: ctx.sha(rel) for k, rel in wl.CT_CROSS}); json.dump(dict(all_pass=True, manifest=ctm), open(os.path.join(ct_dir, 'report.json'), 'w'))
        out_a = os.path.join(tmp, 'cikti', 'onay_a.json'); out_b = os.path.join(tmp, 'cikti', 'onay_b.json')
        AN = lambda stage, out, **kw: ['annex', '--stage', stage, '--out', out, '--card', kw.get('card', 'on_kayit/IEEE39_VERI_SOZLESMESI.md'), '--budget-s', str(kw.get('b', 3600)), '--speed', 'sentetik', '--responsible', 'sınama', '--hardware', 'sınama',
                                       '--approval-date', kw.get('d', '2026-11-08')] + base + ['--lock', lockp]
        res['annex_dry_writes_nothing'] = bool(not _quiet(lambda: wl.main(AN('a', out_a) + ['--dry']))[0] and not os.path.exists(out_a))
        res['annex_budget_above_cap_refused'] = raises(AN('a', out_a, b=st.BUDGET_CAP['a'] + 1)) and raises(AN('b', out_b, b=st.BUDGET_CAP['b'] + 1)) and raises(AN('a', out_a, b=0))
        res['annex_bad_or_future_date_refused'] = raises(AN('a', out_a, d='2026-13-45')) and raises(AN('a', out_a, d='yarın')) and raises(AN('a', out_a, d='2099-01-01'))
        res['annex_missing_user_args_refused'] = raises([x for x in AN('a', out_a) if x not in ('--approval-date', '2026-11-08')]) and raises([x for x in AN('a', out_a) if x not in ('--budget-s', '3600')])
        res['annex_card_outside_on_kayit_refused'] = raises(AN('a', out_a, card='generator/static39.py')) and raises(AN('a', out_a, card='on_kayit/../generator/static39.py')) and not os.path.exists(out_a)
        os.rename(os.path.join(ct_dir, 'report.json'), os.path.join(ct_dir, 'r.bak')); res['annex_missing_codetest_report_refused'] = raises(AN('a', out_a)); os.rename(os.path.join(ct_dir, 'r.bak'), os.path.join(ct_dir, 'report.json'))
        old = open(os.path.join(ct_dir, 'report.json'), 'rb').read(); json.dump(dict(all_pass=False, manifest=ctm), open(os.path.join(ct_dir, 'report.json'), 'w')); res['annex_failed_codetest_refused'] = raises(AN('a', out_a)); open(os.path.join(ct_dir, 'report.json'), 'wb').write(old)
        ex, _ = _quiet(lambda: wl.main(AN('a', out_a))); ex2, _ = _quiet(lambda: wl.main(AN('b', out_b)))
        res['annex_written'] = bool(not ex and not ex2 and os.path.exists(out_a) and os.path.exists(out_b))
        AA = json.load(open(out_a, encoding='utf-8'))
        res['annex_fields_complete'] = bool(all(k in AA and AA[k] not in (None, '', {}, []) for k in wl.ANNEX_FIELDS) and AA['butce_s'] <= st.BUDGET_CAP['a'] and AA['s7_sha256'] == wl.S7_SHA and AA['s8_sha256'] == wl.S8_SHA and AA['kullanici_onay_tarihi'] == '2026-11-08'
                                            and set(AA['kosu_karti']) == {'path', 'sha256'} and 'sa_kilit_eki_sha256' in json.load(open(out_b, encoding='utf-8')))
        old_ = (st.CFG, st.STAGE, st.OUT, st.SMOKE, st.ACC, st.N_GROUPS, st.RUN_EXT)
        try:
            for stage, outp in (('a', out_a), ('b', out_b)):
                st.configure(['--stage', stage, '--runs-root', ctx.runs, '--lock', lockp, '--annex', outp]); ex, _r = _quiet(lambda: st.verify_annex(stage, lsha))
                res[f'annex_{stage}_accepted_by_static39_verify_annex'] = bool(not ex)
        finally: st.CFG, st.STAGE, st.OUT, st.SMOKE, st.ACC, st.N_GROUPS, st.RUN_EXT = old_; st.ACCESS_BUF.clear()
        res['annex_overwrite_refused'] = bool(raises(AN('a', out_a)) and not raises(AN('a', out_a) + ['--overwrite']))
        onk_f = os.path.join(ctx.root, 'on_kayit', f'IEEE39_STATIK_KOSU_ONAYI_a_{V8}.json'); open(onk_f, 'w').write('{}')
        res['annex_on_kayit_existing_never_overwritten'] = bool(raises(AN('a', onk_f)) and raises(AN('a', onk_f) + ['--overwrite']) and open(onk_f).read() == '{}')
        s8p = ctx.P(wl.S8_REL); s8_old = open(s8p, 'rb').read(); open(s8p, 'wb').write(s8_old + b' ')
        res['annex_s8_file_changed_refused'] = bool(raises(AN('a', os.path.join(tmp, 'cikti', 's8_y.json'))) and not os.path.exists(os.path.join(tmp, 'cikti', 's8_y.json'))); open(s8p, 'wb').write(s8_old)
        res['annex_on_kayit_new_file_allowed_dry'] = bool(not raises(AN('a', os.path.join(ctx.root, 'on_kayit', 'yeni_onay.json')) + ['--dry']))
    return dict(pass_=bool(all(res.values())), checks=res, n_checks=len(res), failed=[k for k, v in res.items() if not v])

def s_labelval():
    """labelval39.py --selftest (sentetik arama satırları, taklit probe): eğitim-yalnız örnek, S* önceliği, tabakalama, test satırı ayrıştırılmaz, çevrilme tespiti, çıkış koruması."""
    import labelval39 as lv
    r = lv.selftest(); return dict(pass_=bool(r['pass_']), checks=r['checks'], n_checks=len(r['checks']), failed=r['failed'])

def main_synth(argv):
    """--synth-only: pilot verisi gerektirmeyen sınamalar; çıktı report_synth_only.json."""
    global OUT
    OUT = os.path.join(st.CFG.runs, 'ieee39_static_codetest_synth_' + V8)
    if os.path.exists(OUT) and os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    os.makedirs(OUT, exist_ok=True); T = {}; T0 = time.time()
    for name, fn in (('S_ENV', s_env), ('S_C3_RULES', s_c3_rules), ('S_DECISIONS', s_a39_a39_decisions), ('S_T6', s_t6), ('S_T16_RULE', s_t16_rule), ('S_AUDIT_T16', s_audit_t16), ('S_AUDIT_ACCESS', s_audit_access), ('S_LOCK_ACCEPT', s_lock_accept),
                     ('S_LOCK_CONSUMERS', s_lock_consumers), ('S_SA_PATH', s_sa_path), ('S_FAILCLOSED', s_failclosed), ('S_WRITE_LOCK', s_write_lock), ('S_LABELVAL', s_labelval)):
        t = time.time()
        try: T[name] = fn()
        except Exception as e: T[name] = dict(pass_=False, error=repr(e), trace=traceback.format_exc()[-1500:])
        log(name, T[name].get('pass_'), T[name].get('failed', ''), round(time.time() - t, 1), 's')
    rep = dict(synth_only=True, version=V, tests=T, all_pass=bool(all(v.get('pass_') for v in T.values())), n_tests=len(T), wall_s=round(time.time() - T0, 1), tds=0,
               note='yalnız sentetik alt küme; tam kod sınaması (report.json) DEĞİLDİR; onay ekinde kullanılamaz')
    jdump(rep, 'report_synth_only.json'); log('ÖZET (synth-only)', {k: v.get('pass_') for k, v in T.items()}, 'all_pass', rep['all_pass'])
    return 0 if rep['all_pass'] else 1

def main():
    global OUT, PILOT_DIR
    argv = sys.argv[1:]
    if '--repro-child' in argv:
        st.configure(argv); PILOT_DIR = st.argval(argv, '--pilot-dir'); repro_child(argv); return 0
    st.configure(argv)
    if '--synth-only' in argv: return main_synth(argv)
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
               code_test_sha=st.file_sha(os.path.abspath(__file__)), audit_sha=st.file_sha(os.path.join(ROOT, 'audit_static39.py')),
               combined_report39_sha=st.file_sha(os.path.join(ROOT, 'combined_report39.py')), verify_locks39_sha=st.file_sha(os.path.join(ROOT, 'verify_locks39.py')), c3_rules_sha=st.file_sha(sc.C3_RULES_PATH),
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
    run('S_T16_RULE', s_t16_rule); run('S_T16_S8_REAL', s_t16_s8_real); run('S_AUDIT_T16', s_audit_t16); run('S_AUDIT_ACCESS', s_audit_access); run('S_LOCK_ACCEPT', s_lock_accept); run('S_LOCK_CONSUMERS', s_lock_consumers); run('S_SA_PATH', s_sa_path); run('S_WRITE_LOCK', s_write_lock); run('S_LABELVAL', s_labelval)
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
