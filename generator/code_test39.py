# IEEE39 kod sınaması (VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md §10.1, §10.2, §10.4; B-A1, B-A2, B-A7).
# Çıktı: runs/ieee39_codetest_v1/ (koşudan önce yok, boş ya da aynı sürümle sürdürme). Bütçe ≤ 600 TDS (--budget).
# Sıra: TDS'siz sınamalar (T8, S2, T1, T2, B-A2, T3, T4, T16, T13 statik, S5/T7); biri geçmezse TDS'ye geçilmez.
# Sonra TDS'li sınamalar: B-A1 çökme yeniden üretme denemesi, B-A7 ACEc/Area, S1 (arızasız + 4 κ CCT + iyileştirme),
# A10 mekanizması, T13 (4 κ araması), T15 yordamı (κ başına). Ham T13/T15 dosyaları audit_raw39.py ile ayrıca denetlenir.
# TDS işleri anahtar bazında *.jsonl'a yazılır; kesintide aynı sürümle kaldığı yerden sürer. Çökme (v0.2 §10.4): işçi çökmesi,
# ana süreçte Python istisnası ve temiz bitmeyen önceki oturum run_log.jsonl'a 'crash' olarak yazılır; 3. çökmede durur.
# Gate turu 1 (2 Kasım) düzeltmeleri: T15 iş anahtarı, B-A7, çökme kaydı, B-A1 yalıtımı, A10 etki ölçütü, T13/T15 tamlık, birincil/ikincil T7.
#   python code_test39.py --approved [--nproc 6] [--budget 600] [--out ieee39_codetest_v2]
import os
BLAS_VARS = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')
BLAS_PRESET = {_v: os.environ[_v] for _v in BLAS_VARS if _v in os.environ and os.environ[_v] != '1'}   # önceden başka değerle ayarlıysa özgün değer kaydedilir (S5a madde 3)
for _v in BLAS_VARS: os.environ[_v] = '1'            # zorla 1 (setdefault değil); numpy'dan önce
# ↑ BLAS iş parçacığı = 1, numpy içe aktarılmadan önce: süreç başına commit 3,19 → 0,16 GB, RSS ≈ 0,2 GB [S, 3 Kasım ölçümü].
#   Kullanıcı kararı (3 Kasım): koşu en çok ≈ 6 GB commit gerektirmeli; §9 kuralı buna göre (sözleşme sapması S5).
import os, sys, json, time, math, platform, subprocess, numpy as np, psutil
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from scipy.stats import kstest, chi2
import andes
import gen_core39 as g

def argval(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = '--static' in sys.argv                        # yalnız TDS'siz sınamalar (onay gerekmez) → runs/ieee39_codetest_static_<sürüm8>/
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'ieee39_codetest_static_' + g.code_version(['gen_core39.py', 'code_test39.py'])[:8]
                                    if STATIC else argval('--out', 'ieee39_codetest_v1')))      # D1: --out AD yeni çekirdek sürümü için yeni klasör (eski v1 kanıt olarak kalır)
FEAS = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'feas39_v2'))
SEED = 20261105                                       # nokta düzeyi ana tohum (§9)
TDS_BUDGET = argval('--budget', 600)
NPROC = argval('--nproc', 6)                           # üst sınır; asıl değer main'de §9 kuralıyla ölçülür (TDS'li koşu)
PROC_COMMIT_GB, RESERVE_GB, NPROC_CAP = 1.0, 2.0, 4             # S5: süreç başına 1 GB (ölçülen 0,16 GB'ın ≈ 6 katı), 2 GB rezerv,
                                                               # en çok 4 süreç ⇒ en kötü durumda 2 + 4 × 1 = 6 GB (kullanıcı sınırı)
RSS_GB = argval('--rss-gb', 1.0)                       # süreç başına RSS varsayımı (§9; ihtiyatlı varsayılan)
MAX_RSS = [0.0]                                        # pmap sırasında ölçülen en büyük işçi RSS'si (GB)
MAX_PRIV = [0.0]                                       # en büyük işçi özel (private) bellek = Windows commit (GB)
MAX_CRASH = 3
FEAS_FIRST_RUN_DONE = 147                              # fizibilite v2: ana süreç 147. kayıttan sonra çöktü (çıkış 139)

def mem_state():
    """Boş commit ve fiziksel RAM (GB); full39.mem_state ile aynı. Windows: GlobalMemoryStatusEx; öteki: psutil."""
    if os.name == 'nt':
        import ctypes
        class MS(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong), ('ullTotalVirtual', ctypes.c_ulonglong),
                        ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        m = MS(); m.dwLength = ctypes.sizeof(MS)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)): raise OSError('GlobalMemoryStatusEx başarısız')
        return dict(source='GlobalMemoryStatusEx', free_commit_gb=m.ullAvailPageFile / 2**30, commit_limit_gb=m.ullTotalPageFile / 2**30,
                    phys_gb=m.ullTotalPhys / 2**30, avail_phys_gb=m.ullAvailPhys / 2**30)
    vm, sw = psutil.virtual_memory(), psutil.swap_memory()
    return dict(source='psutil (uygun RAM + boş takas)', free_commit_gb=(vm.available + sw.free) / 2**30, commit_limit_gb=(vm.total + sw.total) / 2**30,
                phys_gb=vm.total / 2**30, avail_phys_gb=vm.available / 2**30)

def plan_nproc(rss_gb=RSS_GB, cli=NPROC):
    """§9 (S5 ile): nproc = min(4, ⌊(boş commit − 2 GB)/1 GB⌋, ⌊(fiziksel RAM − 4 GB)/RSS⌋); --nproc yalnız üst sınır."""
    m = mem_state(); n_commit = math.floor((m['free_commit_gb'] - RESERVE_GB) / PROC_COMMIT_GB); n_ram = math.floor((m['phys_gb'] - 4.0) / rss_gb)
    n = max(0, min(NPROC_CAP, n_commit, n_ram, cli))
    return dict(nproc=n, n_by_commit=n_commit, n_by_ram=n_ram, nproc_cli_cap=cli, rss_gb=rss_gb, **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in m.items()})

def sample_rss():
    """Çalışan işçi (çocuk) süreçlerinin en büyük RSS'si ve özel bellek (commit) değeri (GB); MAX_RSS / MAX_PRIV'e işlenir."""
    try:
        for c in psutil.Process().children(recursive=True):
            try:
                mi = c.memory_info(); MAX_RSS[0] = max(MAX_RSS[0], mi.rss / 2**30)
                if getattr(mi, 'private', None) is not None: MAX_PRIV[0] = max(MAX_PRIV[0], mi.private / 2**30)
            except psutil.Error: pass
    except psutil.Error: pass

def P(n): return os.path.join(OUT, n)
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def jl_read(n): return [json.loads(l) for l in open(P(n), encoding='utf-8')] if os.path.exists(P(n)) else []
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def runlog(event, **kw): g.jsonl_append(P('run_log.jsonl'), dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), event=event, **kw))
def child(*key): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=(999,) + key))   # kod sınaması akışları
def own_events(): return [r for r in jl_read('run_log.jsonl') if 'pid' in r]    # pid'siz satırlar dış sarmalayıcının; sayılmaz
def n_crash(): return sum(r['event'] == 'crash' for r in own_events())

# ---------------------------------------------------------------- iş birimleri (süreç havuzunda; her biri 'key' döndürür)
def flat_job(a): key, p = a; r = g.flat_run(p); r['key'] = key; return r
def cct_job(a): key, p, kap = a; c = g.cct_search(p, kap); c['key'] = key; return c
def refine_job(a): key, p, kap, c, th = a; c = g.refine_at(p, kap, c, thetas=th); c['key'] = key; return c
def settle_job(a): key, parent, ev = a; return g.settle_run(key, parent, ev)
def t15_job(a):
    """İş anahtarı 'j{i}'; aramanın anahtarı search_key'e taşınır (aynı aramaya 4 denetim düşer)."""
    i, job = a; r = g.t15_job(job); r['search_key'] = r['key']; r['key'] = i; return r
def feas_job(a):
    """B-A1: fizibilite v2 denemesinin aynısı (θ'da, yeniden deneme sırasıyla); fizibilite noktası PQ/PV değerleriyle aynen."""
    key, fp, kap = a; log_ = []
    pt = dict(alpha=None, lj=None, p_abs=fp['p0'], q_abs=fp['q0'], pv=fp['pv'])
    for k, (hs, dl) in enumerate(g.RETRY):
        r = g.probe(pt, tuple(kap), g.THETA, hs, dl); r['attempt'] = k; log_.append(r)
        if r['res'] != 'fail': break
    return dict(key=key, res=log_[-1]['res'], n_tds=len(log_), probes=log_)
def ace_job(a):
    """B-A7 davranış sınaması: 100 ms arıza; ACEc bias etkin değerinde ve × 100. ace değişmeli; δ/ω yalnız rapor.
    Not: vakadaki bias = 300; ANDES non_positive parametreyi yüklemede −1,0'a çevirir (etkin değer −1,0)."""
    key, p, scale = a
    ss = g.build(p, g.kap_of('Line_17@10'), 0.100)
    ss.ACEc.bias.v[:] = ss.ACEc.bias.v * scale
    c = ss.TDS.config; c.tf = g.TF + 0.1 + g.TPOST; c.tstep = g.H0; c.criteria = 0; c.no_tqdm = 1
    ss.TDS.run(); x = np.array(ss.dae.ts.x); y = np.array(ss.dae.ts.y)
    return dict(key=key, exit=int(ss.exit_code), t=np.array(ss.dae.ts.t).tolist(), delta=x[:, ss.GENROU.delta.a].tolist(),
                omega=x[:, ss.GENROU.omega.a].tolist(), ace=y[:, ss.ACEc.ace.a].tolist(), n_tds=1)

def acec_structural():
    """B-A7 yapı sınaması (TDS yok): ANDES model kaynaklarında ACEc'ye başka modelden başvuru ve Area'nın değişkenleri."""
    import re, glob
    mdir = os.path.join(os.path.dirname(andes.__file__), 'models'); refs = []
    for f in glob.glob(os.path.join(mdir, '**', '*.py'), recursive=True):
        if os.path.basename(f) == 'area.py' or os.path.relpath(f, mdir) == '__init__.py': continue   # tanım ve model kayıt listesi
        if re.search(r"\bACEc\b|'ACEc'|\"ACEc\"", open(f, encoding='utf-8').read()): refs.append(os.path.relpath(f, mdir))
    ss = g._net
    return dict(other_model_refs_to_ACEc=refs, area_states=list(ss.Area.states.keys()), area_algebs=list(ss.Area.algebs.keys()),
                acec_algebs=list(ss.ACEc.algebs.keys()), acec_states=list(ss.ACEc.states.keys()))

def pmap(fn, jobs, outname, nproc=None, resubmit=True):
    """Kaldığı yerden süren havuz. İşçi çökmesi (BrokenProcessPool) → run_log 'crash'; resubmit ise kalanlar yeniden
    dağıtılır, değilse bekleyen işler sonuçsuz bırakılır (B-A1). Tam bir geçişten sonra eksik anahtar kalırsa hata."""
    done = {r['key']: r for r in jl_read(outname)}
    while True:
        todo = [j for j in jobs if j[0] not in done]
        if not todo: return done
        try:
            with ProcessPoolExecutor(nproc or NPROC) as ex:
                check_worker_blas(ex, nproc or NPROC, outname)
                sample_rss()
                for f in as_completed([ex.submit(fn, j) for j in todo]):
                    r = f.result(); g.jsonl_append(P(outname), r); done[r['key']] = r; sample_rss()
        except BrokenProcessPool as e:
            runlog('crash', where=outname, note=f'işçi süreç çöktü: {e}', remaining=len([j for j in jobs if j[0] not in done]))
            log('ÇÖKME', outname, n_crash())
            if n_crash() >= MAX_CRASH: stop('crash_limit', n=n_crash())
            if not resubmit: return done
            continue
        missing = [j[0] for j in jobs if j[0] not in done]
        if missing: raise RuntimeError(f'{outname}: iş anahtarları sonuçlarda yok: {missing[:5]}')

def isolated(fn, jobs, outname):
    """Her iş ayrı tek işçili süreçte; çökme o anahtara bağlanır ve yeniden gönderilmez (B-A1)."""
    out = {}
    for j in jobs:
        r = pmap(fn, [j], outname, nproc=1, resubmit=False)
        out[j[0]] = r.get(j[0], dict(key=j[0], res='crash', n_tds=1))
    return out

def stop(reason, **kw):
    runlog('stop', reason=reason, **kw); jdump(dict(stopped=reason, **kw), 'stop.json'); sys.exit(f'DURDU: {reason} {kw}')

# ---- S5a madde 3: BLAS iş parçacığı kaydı ve işçi doğrulaması (threadpoolctl ANDES ortamında yok; ortam değişkenleri + OpenBLAS DLL sorgusu)
BLAS_THREADS = dict(effective={_v: os.environ[_v] for _v in BLAS_VARS}, preset_overridden=BLAS_PRESET, threadpoolctl=False)
WORKER_BLAS = []                                       # işçi başına doğrulama kayıtları (pid ile tekil)
def blas_probe():
    """Havuz işçisinde çalışır: ortam değişkenleri + (varsa) yüklü OpenBLAS DLL'inin iş parçacığı sayısı."""
    out = dict(pid=os.getpid(), env={_v: os.environ.get(_v) for _v in BLAS_VARS}, api_threads={})
    try:
        import ctypes
        for m in psutil.Process().memory_maps():
            if 'openblas' in os.path.basename(m.path).lower():
                try:
                    lib = ctypes.CDLL(m.path)
                    for nm in ('scipy_openblas_get_num_threads64_', 'scipy_openblas_get_num_threads', 'openblas_get_num_threads64_', 'openblas_get_num_threads'):
                        if hasattr(lib, nm): out['api_threads'][os.path.basename(m.path)] = int(getattr(lib, nm)()); break
                except Exception as e: out['api_threads'][os.path.basename(m.path)] = f'okunamadı: {type(e).__name__}'
    except Exception as e: out['api_error'] = type(e).__name__
    return out
def blas_probe_bad(r):
    return [k for k, v in r['env'].items() if v != '1'] + [k for k, v in r['api_threads'].items() if isinstance(v, int) and v > 1]
def blas_manifest_mismatch(man_val, cur=None):
    """Sürdürmede manifest ile bu oturumun etkin BLAS iş parçacığı ayarı karşılaştırılır; uyuşmazlık nedeni (str) ya da None."""
    cur = cur or BLAS_THREADS
    if not isinstance(man_val, dict) or 'effective' not in man_val: return 'manifestte blas_threads alanı yok'
    if man_val['effective'] != cur['effective']: return f"BLAS iş parçacığı ayarı değişti: manifest {man_val['effective']} ≠ şimdi {cur['effective']}"
    return None
def check_worker_blas(ex, n, where):
    """Havuz başına bir kez: işçilerin BLAS iş parçacığı sayısı 1 mi? Değilse koşu durur. Kayıt run_log'a ve rapora."""
    rs = [f.result() for f in [ex.submit(blas_probe) for _ in range(max(1, n))]]
    for r in rs:
        if r['pid'] not in [w['pid'] for w in WORKER_BLAS]: WORKER_BLAS.append(r)
    runlog('worker_blas', where=where, workers=rs)
    bad = [(r['pid'], blas_probe_bad(r)) for r in rs if blas_probe_bad(r)]
    if bad:
        for p in list(getattr(ex, '_processes', {}).values()): p.terminate()
        ex.shutdown(wait=False, cancel_futures=True); stop('blas_threads_worker', where=where, bad=bad)

# ---------------------------------------------------------------- S2: etiket birim sınaması (TDS yok)
def s2():
    C = lambda lo, hi, st='ok': dict(cct_lo=lo, cct_hi=hi, cct_status=st)
    th = g.THETA; S = g.S_STAR_PROVISIONAL
    cs = lambda a, b: {S[0]: a, S[1]: b}
    cases = [('cct_hi = θ → 0', g.kappa_label(C(0.24625, 0.25), th), 0),
             ('cct_lo = θ → 1', g.kappa_label(C(0.25, 0.25375), th), 1),
             ('lo < θ < hi → belirsiz', g.kappa_label(C(0.2475, 0.2525), th), None),
             ('lo = θ − 0,4 µs → 1', g.kappa_label(C(0.25 - 4e-7, 0.26), th), 1),
             ('hi = θ + 0,4 µs → 0', g.kappa_label(C(0.24, 0.25 + 4e-7), th), 0),
             ('above_range → 1', g.kappa_label(C(0.5, None, 'above_range'), th), 1),
             ('below_range → 0', g.kappa_label(C(None, 0.02, 'below_range'), th), 0),
             ('fail_none → belirsiz', g.kappa_label(C(None, None, 'fail_none'), th), None),
             ('straddles', g.straddles(C(0.2475, 0.2525), th), True),
             ('birincil: güvenli + güvensiz → 0', g.primary_label(cs(C(0.3, 0.305), C(0.1, 0.105)), S)[0], 0),
             ('birincil: iki güvenli → 1', g.primary_label(cs(C(0.3, 0.305), C(0.4, 0.405)), S)[0], 1),
             ('birincil: güvenli + belirsiz → belirsiz', g.primary_label(cs(C(0.3, 0.305), C(0.2475, 0.2525)), S)[0], None),
             ('birincil: güvensiz + belirsiz → 0', g.primary_label(cs(C(0.1, 0.105), C(0.2475, 0.2525)), S)[0], 0),
             ('birincil marj = min', round(g.primary_label(cs(C(0.3, 0.305), C(0.4, 0.405)), S)[1], 6), round(0.3025 - th, 6)),
             ('birincil: S*\'te uyumsuz κ → prim_incompatible', g.primary_label(cs('incompatible', C(0.4, 0.405)), S)[2], True),
             ('crit_fail: fail_none', g.crit_fail(C(None, None, 'fail_none')), True),
             ('crit_fail: fail_partial θ belirli değil', g.crit_fail(C(0.2, 0.3, 'fail_partial')), True),
             ('crit_fail: fail_partial θ belirli', g.crit_fail(C(0.26, 0.3, 'fail_partial')), False)]
    rows = [dict(case=n, got=gv, expect=e, ok=gv == e) for n, gv, e in cases]
    return dict(pass_=all(r['ok'] for r in rows), cases=rows)

# ---------------------------------------------------------------- statik aşama (çapa + komşular, ölçüm, SSE, saldırılar)
def static_stage(groups):
    G = next(x for x in groups if x['split'] == 'train' and x['band'] == 2)        # en yüksek α bandındaki ilk eğitim grubu
    anchor, n_pf = g.sample_dispatch(G['alpha'], G['lj'], child(1))
    assert anchor is not None, 'çapa bulunamadı'
    anchor.update(op_id=f"g{G['group_id']}_d0", group_id=G['group_id'], event_type='none', G=1)
    nbrs = g.neighbours(anchor, child(2), kappa_lines=[k[0] for k in g.KAPPA])
    for j, p in enumerate(nbrs): p.setdefault('G', 1); p['op_id'] = f"{anchor['op_id']}_{p['event_type']}{j}"
    pts = [anchor] + nbrs
    h0 = g.h_full(anchor)[:g.M_WLS]
    mags = [float(np.linalg.norm((g.h_full(p)[:g.M_WLS] - h0) / g.SIG[:g.M_WLS])) for p in nbrs if p['G'] == 1]
    recs = []; rng_n = child(3); rng_a = child(4); order = g.KAPPA_IDS
    for pi, p in enumerate(pts):
        u = np.array(p['u']); xt = g.pack(np.array(p['th']), np.array(p['V']))
        topo = 'base' if p.get('uline') is None else f"n1:{g.LINE_IDX[p['uline']]}"
        for ni in range(2):
            zc = g.measure(p, rng_n); sc = g.wls(zc, u)
            fams = [('clean', np.zeros(len(g.KIND)), None), ('C1', g.attack_offset(rng_a), None)]
            if sc['se_code'] == 'ok':
                a, lk, tb = g.attack_stealthy(sc['x_hat'], u, float(rng_a.choice(mags)), rng_a); fams.append(('C2', a, (lk, tb)))
            a, lk, tb = g.attack_stealthy(xt, u, float(rng_a.choice(mags)), rng_a); fams.append(('C2o', a, (lk, tb)))
            for fam, a, extra in fams:
                z = zc + a; s = sc if fam == 'clean' else g.wls(z, u)
                rec = dict(point=pi, noise_id=ni, attack_family=fam, c_A=int(fam != 'clean'), z=z, z_clean=zc, a=a, x_true=xt,
                           mask_true=(np.abs(a) > 0), mask_access=g.ATTACKABLE.copy(), se_code=s['se_code'],
                           topology_id=topo, kappa_id=None, sigma=g.SIG, mask_avail=np.ones(len(g.KIND), bool),
                           channel_meta=g.KIND, iters=s.get('iters'))
                if s['se_code'] == 'ok':
                    rec.update(x_hat=s['x_hat'], r=s['r'], J=s['J'], r_N=s['r_N'],
                               stealth_pass=bool(s['J'] < g.J_CRIT and np.max(np.abs(s['r_N'])) < g.RN_CRIT))
                if extra: rec.update(zi_leak=extra[0])
                recs.append(rec)
    # ikincil satırlar (kayıt × κ): kappa_id tek-sıcak, şemadaki sırayla
    sec = [dict(r, kappa_id=g.kappa_onehot(k, order)) for r in recs[:4] for k in order]
    return dict(points=pts, mags=mags, records=recs, secondary=sec, n_pf=n_pf)

def static_hash(S):
    import hashlib
    hp = hashlib.sha256(json.dumps(S['points'], sort_keys=True, default=g._jdef).encode()).hexdigest()
    hr = hashlib.sha256()
    for r in S['records']:
        for k in ('z', 'a', 'x_hat'):
            if k in r: hr.update(np.ascontiguousarray(r[k]).tobytes())
    return dict(points=hp, records=hr.hexdigest())

if __name__ == '__main__':
    if not STATIC and '--approved' not in sys.argv: sys.exit('TDS koşusu kullanıcı onayı gerektirir: --approved (ya da --static)')
    PLAN = None
    if not STATIC:                                       # §9 süreç kuralı: çıktı klasörü oluşturulmadan önce; < 2 ise koşu başlamaz
        PLAN = plan_nproc()
        if PLAN['nproc'] < 2:
            if os.path.exists(P('manifest.json')): runlog('refused', reason='nproc<2', **PLAN)
            sys.exit(f"DURDU: §9 süreç kuralı {PLAN['nproc']} < 2 (boş commit {PLAN['free_commit_gb']} GB, RAM {PLAN['phys_gb']} GB, RSS varsayımı {PLAN['rss_gb']} GB): kullanıcıya gidilir {PLAN}")
        NPROC = PLAN['nproc']
    os.makedirs(OUT, exist_ok=True)
    V = g.code_version(['gen_core39.py', 'code_test39.py']); schema = g.load_schema()
    man = dict(generator_version=V, gen_core39_sha=g.file_sha(os.path.join(ROOT, 'gen_core39.py')), source_core_sha=g.SOURCE_CORE_SHA, case_sha=g.CASE_SHA, split_sha=g.SPLIT_SHA, split_seed=g.SPLIT_SEED,
               feature_schema_sha=schema['sha'], seed=SEED, kappa=g.KAPPA_IDS, s_star_provisional=g.S_STAR_PROVISIONAL, xf=g.XF,
               theta=g.THETA, theta_s=g.THETA_S, q_limit_source=g.Q_LIMIT_SOURCE, tds_budget=TDS_BUDGET,
               python=platform.python_version(), andes=andes.__version__, numpy=np.__version__, platform=platform.platform(), nproc=NPROC, blas_threads=BLAS_THREADS)
    if os.path.exists(P('manifest.json')):
        _m = json.load(open(P('manifest.json'), encoding='utf-8'))
        if _m['generator_version'] != V: sys.exit('çıktı klasörü başka bir kod sürümüne ait')
        _why = blas_manifest_mismatch(_m.get('blas_threads'))
        if _why: sys.exit(f'DURDU: {_why}; çıktı klasörü başka BLAS iş parçacığı ayarıyla başlatılmış')
        last = (own_events() or [dict(event=None)])[-1]['event']
        if last not in ('done', 'stop', 'static_done', 'crash'): runlog('crash', where='main', note='önceki oturum temiz bitmedi (ana süreç)')
        if n_crash() >= MAX_CRASH: stop('crash_limit', n=n_crash())
        runlog('resume', nproc=NPROC, budget=TDS_BUDGET, proc_plan=PLAN, blas_threads=BLAS_THREADS)
    elif os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    else:
        jdump(man, 'manifest.json'); runlog('start', nproc=NPROC, budget=TDS_BUDGET, proc_plan=PLAN, blas_threads=BLAS_THREADS)
        try: open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout)
        except Exception as e: log('pip freeze alınamadı', e)
    def _hook(t, v, tb):                                # Python istisnası (işçiden yeniden yükselen MemoryError dahil) → 'crash'
        import traceback
        runlog('crash', where='main', note=''.join(traceback.format_exception(t, v, tb))[-1500:]); sys.__excepthook__(t, v, tb)
    sys.excepthook = _hook
    T0 = time.time(); T = {}; n_tds = 0

    # ---- TDS'siz sınamalar
    groups = g.split_assignment()
    json.dump(groups, open(P('split_assignment.json'), 'w', encoding='utf-8'), indent=1)
    T['T8'] = dict(pass_=g.file_sha(P('split_assignment.json')) == g.SPLIT_SHA == g.file_sha(g.SPLIT_FILE))
    T['S2'] = s2()
    S = static_stage(groups); S2 = static_stage(groups); pts = S['points']; anchor = pts[0]
    log('çapa', anchor['op_id'], 'α', round(anchor['alpha'], 4), 'slack', round(anchor['slack_p'], 3),
        'komşular', [(p['event_type'], p.get('event_mw'), p.get('event_branch'), p.get('kappa_incompatible')) for p in pts[1:]])
    T['T1'] = dict(pass_=all(p['h_mismatch'] < 1e-5 for p in pts), max=max(p['h_mismatch'] for p in pts))
    err = [float(np.max(np.abs(g.wls(g.h_full(p), np.array(p['u']))['x_hat'] - g.pack(np.array(p['th']), np.array(p['V']))))) for p in pts]
    T['T2'] = dict(pass_=max(err) < 1e-6, max_err=max(err))
    gd = [dict(op=p['op_id'], **g.gain_diagnostics(p)) for p in pts]
    T['B_A2'] = dict(pass_=all(d['rank_H'] == g.N_ST for d in gd), detail=gd, note='koşul sayısı yalnız raporlanır')
    rk = child(5); Js = [s['J'] for s in (g.wls(g.measure(anchor, rk), np.array(anchor['u'])) for _ in range(200)) if s['se_code'] == 'ok']
    ks = kstest(Js, chi2(g.M_WLS - g.N_ST).cdf); T['T3'] = dict(pass_=bool(ks.pvalue > 0.01), p=float(ks.pvalue), n=len(Js))
    att = [r for r in S['records'] if r['c_A']]
    T['T4'] = dict(pass_=bool(all(np.all(r['mask_access'][r['mask_true']]) and np.all(r['a'][g.ZI] == 0) for r in att)))
    T['T5'] = dict(report={f: f"{sum(r.get('stealth_pass', False) for r in S['records'] if r['attack_family'] == f)}/{sum(r['attack_family'] == f for r in S['records'])}"
                           for f in ('clean', 'C1', 'C2', 'C2o')},
                   zi_leak_max=max(r.get('zi_leak', 0) for r in S['records']))
    r16 = child(6); d16 = []
    for r in [r for r in S['records'] if r['se_code'] == 'ok'][:20]:
        for _ in range(2):
            s = g.wls(r['z'], np.array(pts[r['point']]['u']), x0=np.r_[r16.uniform(-0.1, 0.1, g.NB - 1), r16.uniform(0.95, 1.05, g.NB)])
            d16.append(float(np.max(np.abs(s['x_hat'] - r['x_hat']))) if s['se_code'] == 'ok' else float('inf'))
    T['T16'] = dict(pass_=max(d16) < 1e-4, max_diff=max(d16))
    h1, h2 = static_hash(S), static_hash(S2)
    if not any(r['part'] == 'static' for r in jl_read('t13_repro.jsonl')): g.jsonl_append(P('t13_repro.jsonl'), dict(part='static', run1=h1, run2=h2))
    T['T13_static'] = dict(pass_=h1 == h2)
    cols = g.export_features(S['records'], P('features_codetest_primary.npz'), g.EXPORT_PRIMARY)        # birincil: kappa_id yok
    cols2 = g.export_features(S['secondary'], P('features_codetest_secondary.npz'), g.EXPORT_SECONDARY)  # ikincil: tek-sıcak kappa_id
    pos = g.t7_check(cols, schema, 'allow_primary'); pos2 = g.t7_check(cols2, schema, 'allow_secondary')
    neg_a = g.t7_check(cols + ['alpha'], schema, 'allow_primary')
    neg_b = g.t7_check(cols, dict(schema, allow_primary=schema['allow_primary'] + ['alpha']), 'allow_primary')
    neg_k = g.t7_check(cols2 + ['y_star__Line_11@6'], schema, 'allow_secondary')    # §8: κ ekli etiket sütunu
    neg_p = g.t7_check(cols + ['kappa_id'], schema, 'allow_primary')                 # §8: birincil satırda kappa_id
    cont = g.content_check(S['records'])
    oh = [r['kappa_id'] for r in S['secondary']]
    sec_ok = all(int(np.sum(v)) == 1 for v in oh) and [int(np.argmax(v)) for v in oh[:4]] == [0, 1, 2, 3] and schema['kappa_order'] == g.KAPPA_IDS
    T['S5'] = dict(pass_=pos['pass_'] and pos2['pass_'] and not neg_a['pass_'] and not neg_b['pass_'] and not neg_k['pass_'] and not neg_p['pass_']
                   and cont['pass_'] and sec_ok,
                   positive_primary=pos, positive_secondary=pos2, negative_column=neg_a, negative_schema=neg_b, negative_kappa_label=neg_k,
                   negative_primary_kappa_id=neg_p, content=cont, secondary_onehot=sec_ok,
                   columns=cols, columns_secondary=cols2, dims=dict(z=len(S['records'][0]['z']), x_hat=len(S['records'][0].get('x_hat', [])), r=len(S['records'][0].get('r', []))))
    T['S5']['pass_'] = T['S5']['pass_'] and T['S5']['dims'] == dict(z=schema['dims']['z'], x_hat=schema['dims']['x_hat'], r=schema['dims']['r'])
    static_keys = ('T8', 'S2', 'T1', 'T2', 'B_A2', 'T3', 'T4', 'T16', 'T13_static', 'S5')
    log('TDS\'siz', {k: T[k]['pass_'] for k in static_keys}, round(time.time() - T0, 1), 's')
    if not all(T[k]['pass_'] for k in static_keys):
        jdump(dict(manifest=man, tests=T, stopped='static_fail'), 'report.json'); runlog('stop', reason='static_fail'); sys.exit('DURDU: TDS\'siz sınama geçmedi')
    if STATIC: jdump(dict(manifest=man, tests=T, static_only=True), 'report.json'); runlog('static_done'); sys.exit(0)
    def budget(n):
        if n > TDS_BUDGET: jdump(dict(manifest=man, tests=T, stopped='budget', n_tds=n, max_worker_rss_gb=round(MAX_RSS[0], 3), max_worker_private_gb=round(MAX_PRIV[0], 3), worker_blas=WORKER_BLAS), 'report.json'); stop('budget', n_tds=n)

    # ---- B-A7 yapı sınaması (TDS yok)
    st7 = acec_structural()
    st7_ok = not st7['other_model_refs_to_ACEc'] and not st7['area_states'] and not st7['area_algebs']

    # ---- B-A1: fizibilitedeki çökmenin yeniden üretilme denemesi (ilk koşuda yarıda kalan anahtarlar; her anahtar ayrı süreçte)
    fpts = json.load(open(os.path.join(FEAS, 'points.json'), encoding='utf-8')); ffl = json.load(open(os.path.join(FEAS, 'flat.json'), encoding='utf-8'))
    for p, f in zip(fpts, ffl): p.update(f)
    CANDS = [('Line_3', 2), ('Line_11', 6), ('Line_12', 6), ('Line_17', 10), ('Line_21', 16), ('Line_27', 22),
             ('Line_28', 22), ('Line_29', 23), ('Line_30', 25), ('Line_34', 29), ('Line_2', 39), ('Line_4', 2)]   # feas39.py sırası
    fjobs = [(f"{p['op_id']}|{i}", p, k) for p in fpts if p['flat_ok'] for i, k in enumerate(CANDS)]
    frec = [json.loads(l) for l in open(os.path.join(FEAS, 'probes.jsonl'), encoding='utf-8')]
    first = {r['key'] for r in frec[:FEAS_FIRST_RUN_DONE]}; byk = {r['key']: r for r in frec}
    inflight = [j for j in fjobs if j[0] not in first][:12]                          # κ'lar fizibilite adaylarıdır (4 κ dışında da)
    c0 = n_crash()
    R1 = isolated(feas_job, inflight, 'ba1_feas.jsonl')
    n_tds += sum(r['n_tds'] for r in R1.values())
    T['B_A1'] = dict(pass_=True, inflight_keys=[u[0] for u in inflight], crashes_during=n_crash() - c0,
                     same_result=[dict(key=k, feas=byk[k]['res'], now=r['res']) for k, r in sorted(R1.items())],
                     note='yalnız rapor. Asıl çökme multiprocessing.Pool ana sürecindeydi; anahtarları işçide yeniden koşmak yalnız '
                          '"bu anahtar çözücüyü çökertiyor" varsayımını sınar. Yeniden üretilemezse §10.4 politikası geçerli kalır')
    log('B-A1', T['B_A1']['crashes_during'], 'çökme;', [(x['key'], x['feas'], x['now']) for x in T['B_A1']['same_result']])
    budget(n_tds)

    # ---- B-A7: yapı sınaması + davranış sınaması (ACEc bias × 1 ve × 100; ace değişmeli; δ/ω yalnız rapor)
    R7 = pmap(ace_job, [('ace_x1', anchor, 1.0), ('ace_x100', anchor, 100.0)], 'ba7_acec.jsonl')
    n_tds += len(R7); a, b = R7['ace_x1'], R7['ace_x100']; same_t = a['t'] == b['t']
    ta, tb = np.array(a['t']), np.array(b['t']); A_, B_ = np.array(a['ace']).reshape(len(ta), -1), np.array(b['ace']).reshape(len(tb), -1)
    B_on_a = np.column_stack([np.interp(ta, tb, B_[:, j]) for j in range(B_.shape[1])])   # ×100 ace, ×1 zaman ızgarasında (adım küçülmesine dayanıklı)
    d7 = dict(same_time=same_t, n_steps=(len(ta), len(tb)), exit=(a['exit'], b['exit']), max_dace=float(np.max(np.abs(A_ - B_on_a))),
              max_abs_ace=(float(np.max(np.abs(A_))), float(np.max(np.abs(B_)))),
              max_ddelta_deg=float(np.degrees(np.max(np.abs(np.array(a['delta']) - np.array(b['delta']))))) if same_t else None,
              max_domega=float(np.max(np.abs(np.array(a['omega']) - np.array(b['omega'])))) if same_t else None)
    beh_ok = bool(d7['max_dace'] > 1e-6)
    T['B_A7'] = dict(pass_=st7_ok and beh_ok, structural=st7, structural_ok=st7_ok, behaviour=d7, behaviour_ok=beh_ok,
                     tds_tol=float(g._net.TDS.config.tol),
                     note='ACEc denkleminde u/ue yok; u = 0 sınaması anlamsızdır (gate turu 1). Geçme: yapı sınaması + ace farkı > 1e-6. '
                          'δ/ω farkları yalnız rapor: Newton yakınsama toleransı (tds_tol) bias × 100 koşusunda ek yinelemeye yol açar; '
                          'farklar bu toleransla sınırlıdır, daha sıkı eşik yanlış başarısızlık verir (gate turu 2)')
    log('B-A7', T['B_A7'])
    budget(n_tds)

    # ---- S1: arızasız benzetim + 4 κ CCT + iyileştirme
    F1 = pmap(flat_job, [(p['op_id'], p) for p in pts], 's1_flat.jsonl'); n_tds += sum('flat_exit' in f for f in F1.values())
    for p in pts: p.update({k: v for k, v in F1[p['op_id']].items() if k != 'key'})
    T['T11'] = dict(pass_=all(p['flat_ok'] for p in pts), detail=[(p['op_id'], p['flat_reason'], p.get('limiter_changes')) for p in pts])
    byop = {p['op_id']: p for p in pts}
    sj = [(f"{p['op_id']}|{kid}", p, g.kap_of(kid)) for p in pts if p['flat_ok'] for kid in g.KAPPA_IDS if kid not in (p.get('kappa_incompatible') or [])]
    C = pmap(cct_job, sj, 's1_cct.jsonl'); n_tds += sum(c['n_tds'] for c in C.values())
    for c in C.values(): c['search_n'] = c['n_tds']
    budget(n_tds)
    rj = [(k, byop[k.split('|')[0]], g.kap_of(c['kappa']), c, (g.THETA, g.THETA_S)) for k, c in sorted(C.items()) if g.straddles(c, g.THETA) or g.straddles(c, g.THETA_S)]
    R = pmap(refine_job, rj, 's1_refine.jsonl')
    for k, r in R.items(): r['search_n'] = C[k]['search_n']; C[k] = r; n_tds += r['refine_tds']
    okk = sorted(k for k, c in C.items() if c['cct_status'] == 'ok' and not c.get('refined_at_theta'))
    forced = None
    if okk:                                               # iyileştirme yolunu zorla çalıştır: aralığın ortasında yapay θ
        k = okk[0]; c = C[k]; mid = round((c['cct_lo'] + c['cct_hi']) / 2, 6)
        c2 = pmap(refine_job, [(k + '|forced', byop[k.split('|')[0]], g.kap_of(c['kappa']), c, (mid,))], 's1_refine_forced.jsonl')[k + '|forced']
        n_tds += c2['refine_tds']
        forced = dict(theta=mid, before=(c['cct_lo'], c['cct_hi']), after=(c2['cct_lo'], c2['cct_hi']), label=g.kappa_label(c2, mid),
                      ok=g.kappa_label(c2, mid) is not None and (g.margin(c2, mid)[0] > 0) == (g.kappa_label(c2, mid) == 1) and c2['refine_tds'] >= 1)
    def t10(c):
        st = {q['tc'] for q in c['cct_probes'] if q['res'] == 'stable'}; un = {q['tc'] for q in c['cct_probes'] if q['res'] == 'unstable'}
        return (c['cct_lo'] is None or round(c['cct_lo'], 6) in st) and (c['cct_hi'] is None or round(c['cct_hi'], 6) in un)
    unst = [(c['kappa'], q) for c in C.values() for q in c['cct_probes'] if q['res'] == 'unstable']
    T['T10'] = dict(pass_=all(t10(c) for c in C.values()))
    T['T12'] = dict(pass_=all(c['cct_lo'] < c['cct_hi'] and c['cct_hi'] - c['cct_lo'] <= g.TOL + 1e-9 for c in C.values() if c['cct_status'] == 'ok'))
    crit_by_k = {kid: {str(b): sum(q['crit_gen'] == b for k2, q in unst if k2 == kid) for b in sorted({q['crit_gen'] for k2, q in unst if k2 == kid}, key=str)} for kid in g.KAPPA_IDS}
    vf = [q['v_fault'] for c in C.values() for q in c['cct_probes'] if q.get('v_fault') is not None]
    prim = {}
    for p in pts:
        cs = {kid: (C.get(f"{p['op_id']}|{kid}") or 'incompatible') for kid in g.KAPPA_IDS}
        y, m, inc = g.primary_label(cs, g.S_STAR_PROVISIONAL)
        prim[p['op_id']] = dict(y_star_prim=y, M_prim=m, prim_incompatible=inc,
                                per_kappa={kid: (g.kappa_label(cs[kid], g.THETA) if cs[kid] != 'incompatible' else 'incompatible') for kid in g.KAPPA_IDS})
    T['S1'] = dict(pass_=T['T11']['pass_'] and T['T10']['pass_'] and T['T12']['pass_'] and len(unst) > 0 and all(q['crit_gen'] is not None for _, q in unst)
                   and forced is not None and forced['ok'], solver_crit_fail=sum(g.crit_fail(c) for c in C.values()),
                   searches=[dict(key=k, status=c['cct_status'], lo=c['cct_lo'], hi=c['cct_hi'], had_fail=c['had_fail'], n_tds=c['n_tds'],
                                  refined_at_theta=c.get('refined_at_theta'), y250=g.kappa_label(c, g.THETA), y200=g.kappa_label(c, g.THETA_S))
                             for k, c in sorted(C.items())],
                   crit_gen_unstable_by_kappa=crit_by_k, v_fault_pct=[float(np.percentile(vf, q)) for q in (5, 50, 95)] if vf else None,
                   primary=prim, forced_refine=forced, note='solver_crit_fail yalnız rapor; oranlar pilotta ölçülür')
    log('S1', T['S1']['pass_'], 'TDS', n_tds, [(s['key'], s['status'], s['y250']) for s in T['S1']['searches']])
    budget(n_tds)

    # ---- A10 mekanizması: 1 adet 100 MW yük basamağı (artış) + 1 N-1
    ls = [p for p in pts[1:] if p['event_type'] == 'loadstep']; n1 = [p for p in pts[1:] if p['event_type'] == 'n1']
    k_pq = int(np.argmax(g.P0)); evs = [('a10_loadstep', anchor, dict(type='loadstep', pq=k_pq, mw=100))]
    pf = np.abs(g.h_full(anchor)[3 * g.NB:3 * g.NB + g.NL])                         # çapada |Pf|; en yüklü ada oluşturmayan dal
    k_n1 = max(g.N1_LINES, key=lambda k: (pf[k], -k))                                 # (etkisi ölçülebilir N-1; gate turu 2)
    evs.append(('a10_n1', anchor, dict(type='n1', branch=g.LINE_IDX[k_n1], pf_pu=float(pf[k_n1]))))
    A = pmap(settle_job, evs, 's6_settle.jsonl'); n_tds += sum(r['n_tds'] for r in A.values())
    def effect(r): return r['effect_w'] > 1e-5 if r['event']['type'] == 'loadstep' else r['effect_deg'] > 0.01
    T['A10'] = dict(pass_=len(A) == 2 and all(r.get('finished') and effect(r) for r in A.values()),
                    settled={k: r['settled'] for k, r in A.items()}, detail=list(A.values()),
                    note='geçme: benzetim bitti ve olayın ölçülebilir etkisi var (yük basamağı: ω değişimi > 1e-5; N-1: açı değişimi > 0,01°); oturma ayrıca raporlanır')
    log('A10', [(r['key'], r.get('finished'), r['settled'], r.get('effect_w'), r.get('effect_deg')) for r in A.values()])
    budget(n_tds)

    # ---- T13 (TDS kısmı): çapanın 4 κ araması yeniden
    if not any(r['part'] == 'tds' for r in jl_read('t13_repro.jsonl')):
        R13 = pmap(cct_job, [(f"{anchor['op_id']}|{kid}|repro", anchor, g.kap_of(kid)) for kid in g.KAPPA_IDS if f"{anchor['op_id']}|{kid}" in C], 't13_runs.jsonl')
        for kid in g.KAPPA_IDS:
            k = f"{anchor['op_id']}|{kid}"
            if k in C: g.jsonl_append(P('t13_repro.jsonl'), dict(part='tds', key=k, kappa=kid, orig_probes=C[k]['cct_probes'][:C[k]['search_n']], repro_probes=R13[k + '|repro']['cct_probes']))
    t13 = [r for r in jl_read('t13_repro.jsonl') if r['part'] == 'tds']
    n_tds += sum(len(r['repro_probes']) for r in t13)
    n13 = sum(f"{anchor['op_id']}|{kid}" in C for kid in g.KAPPA_IDS)
    T['T13_tds'] = dict(pass_=n13 > 0 and len(t13) == n13 and all(json.dumps(r['orig_probes']) == json.dumps(r['repro_probes']) for r in t13), n=len(t13))
    budget(n_tds)

    # ---- T15 yordamı: κ başına en çok 2 ok arama (+ unstable_then_fail), arama başına 4 denetim
    jobs = []
    for i, kid in enumerate(g.KAPPA_IDS):
        srch = [(k, byop[k.split('|')[0]], g.kap_of(kid), c) for k, c in sorted(C.items()) if c['kappa'] == kid]
        jobs += g.t15_plan(srch, child(7, i), n_ok=2)
    K = pmap(t15_job, [(f'j{i}', j) for i, j in enumerate(jobs)], 't15_runs.jsonl')
    rows = [K[f'j{i}'] for i in range(len(jobs))]
    if not os.path.exists(P('t15_probes.jsonl')):                                 # ham kayıt: key = arama anahtarı (IEEE14 düzeni)
        for r in rows: g.jsonl_append(P('t15_probes.jsonl'), dict({k: v for k, v in r.items() if k not in ('key', 'search_key')}, key=r['search_key']))
    t15 = g.t15_summary(rows); n_tds += t15['n_tds']
    T['T15'] = dict(pass_=t15['inconsistencies'] == 0 and all(v['complete_searches'] >= 1 for v in t15['by_kappa'].values()),
                    procedure_only=True, **t15)

    keys_all = [k for k in T if isinstance(T[k], dict) and 'pass_' in T[k]]
    rep = dict(manifest=man, tests=T, n_tds=n_tds, crashes=n_crash(), wall_s_this_session=round(time.time() - T0, 1),
               all_pass=all(T[k]['pass_'] for k in keys_all), proc_plan=PLAN, max_worker_rss_gb=round(MAX_RSS[0], 3), max_worker_private_gb=round(MAX_PRIV[0], 3), worker_blas=WORKER_BLAS,
               points=[{k: p.get(k) for k in ('op_id', 'alpha', 'pv', 'slack_p', 'event_type', 'event_mw', 'event_bus', 'event_branch', 'G',
                                              'flat_ok', 'kappa_incompatible', 'limiter_changes')} for p in pts], cct=C)
    jdump(rep, 'report.json'); runlog('done', all_pass=rep['all_pass'], n_tds=n_tds)
    log('ÖZET', {k: T[k]['pass_'] for k in keys_all}, 'TDS', n_tds, 'süre', rep['wall_s_this_session'], 's')
