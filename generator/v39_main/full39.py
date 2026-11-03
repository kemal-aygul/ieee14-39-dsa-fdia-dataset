# IEEE39 pilot ve tam üretim — dinamik adım (VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md §3–§5, §9, §10; yapı full.py v1.3 ile aynı).
# Gruplar × 5 çapa; komşular; arızasız benzetim; 4 κ CCT; θ/θ_s iyileştirmesi; A10; T13a; κ başına T15; etiketler.
# Statik türev adımı ayrıdır. Kaldığı yerden sürer (anahtar bazında); her başlatma/sürdürme/çökme/durma run_log.jsonl'a yazılır.
#   python full39.py --pilot --dry              TDS'siz kuru çalıştırma → runs/ieee39_pilot_dry_<sürüm8>/
#   python full39.py --pilot --approved         pilot: 6 eğitim grubu (bant başına ilk 2) → runs/ieee39_pilot_v1/
#   python full39.py --full --approved          tam üretim (--full): 60 grup = mevcut bölme dosyası; kullanıcı kararı A39-6 ile veri kümesi 120 gruptur, ek 60 grup kendi bağlayıcı kartını ve bölme dosyasını gerektirir (henüz uygulanmadı); on_kayit/ieee39_freeze.json (κ kümesi, S*, çökme eşiği) gerekir
#   python full39.py --pilot --finalize-freeze --approved [--crash-threshold N]   pilot adayını on_kayit/ieee39_freeze.json'a yazar (TDS yok)
#   --nproc N: süreç sayısı üst sınırı (asıl sayı §9 kuralıyla ölçülür: S5: min(4, ⌊(boş commit − 2 GB)/1 GB⌋, ⌊(RAM − 4 GB)/RSS⌋); < 2 ise koşu başlamaz)
#   --rss-gb X: süreç başına RSS (varsayılan 1,0 GB, ihtiyatlı); --budget N: TDS bütçesi (bütün TDS aşamalarında denetlenir)
#   --codetest AD: runs/ altında kod sınaması klasörü (varsayılan ieee39_codetest_v2; çekirdek SHA'sı eşleşmeli)
#   Bu bayraklar sürüme girmez; değerler run_log.jsonl'a yazılır.
# D1 (3 Kasım): sözleşme §4.1–§4.2 pilot öncesi değişiklikleri: A1 raporu (PF kabul + olay uygulanabilirliği), bütün TDS aşamalarında bütçe,
#   pilot dondurma adayı (κ başına crit_gen sayımı, baskınlık, yedek değişken, aday çift bootstrap), çözücü örüntüsü, A10 alt küme satırı, §9 süreç kuralı.
import os
BLAS_VARS = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')
BLAS_PRESET = {_v: os.environ[_v] for _v in BLAS_VARS if _v in os.environ and os.environ[_v] != '1'}   # önceden başka değerle ayarlıysa özgün değer kaydedilir (S5a madde 3)
for _v in BLAS_VARS: os.environ[_v] = '1'            # zorla 1 (setdefault değil); numpy'dan önce
# ↑ BLAS iş parçacığı = 1, numpy içe aktarılmadan önce: süreç başına commit 3,19 → 0,16 GB, RSS ≈ 0,2 GB [S, 3 Kasım ölçümü].
#   Kullanıcı kararı (3 Kasım): koşu en çok ≈ 6 GB commit gerektirmeli; §9 kuralı buna göre (sözleşme sapması S5).
import os, sys, json, time, math, platform, subprocess, itertools, numpy as np, psutil
from scipy.stats import rankdata
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
import andes
import gen_core39 as g

def argval(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

ROOT = os.path.dirname(os.path.abspath(__file__))
DRY = '--dry' in sys.argv
MODE = 'full' if '--full' in sys.argv else 'pilot'
V8 = g.code_version(['gen_core39.py', 'full39.py'])[:8]
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', f'ieee39_{MODE}_dry_{V8}' if DRY else f'ieee39_{MODE}_v1'))
FREEZE = os.path.normpath(os.path.join(ROOT, '..', 'on_kayit', 'ieee39_freeze.json'))
SEED = 20261105                                       # nokta düzeyi ana tohum (§9)
N_DISPATCH, N_SPARE = 5, 3
PILOT_GROUPS_PER_BAND = 2
N_N1_CCT = 50 if MODE == 'full' else 5               # pilot: 50 × 6 / 60
TDS_BUDGET = argval('--budget', 75000 if MODE == 'full' else 9000)
STOP_AFTER_K, STOP_FAIL_K, STOP_FLAT = 50, 0.15, 0.80  # §10.3: κ başına ilk 50 aramadan sonra çözücü belirsizliği > %15 → dur
NPROC = argval('--nproc', 6)                         # üst sınır; asıl değer main'de plan_nproc() ile ölçülür
PROC_COMMIT_GB, RESERVE_GB, NPROC_CAP = 1.0, 2.0, 4             # S5: süreç başına 1 GB (ölçülen 0,16 GB'ın ≈ 6 katı), 2 GB rezerv,
                                                               # en çok 4 süreç ⇒ en kötü durumda 2 + 4 × 1 = 6 GB (kullanıcı sınırı)
RSS_GB = argval('--rss-gb', 1.0)                     # süreç başına RSS (§9; ölçülmemişse ihtiyatlı varsayılan)
MIN_FREE_COMMIT_GB = 2.0                             # koşu sırasında boş commit bunun altına inerse dur (N3)
DOMINANCE_MIN = 0.60                                 # §4.2 madde 3: baskınlık eşiği (≥ %60)
BOOT_B = 1000                                        # sözleşme yorumu: bootstrap yineleme sayısı (1000) ve %2,5–%97,5 aralığı §4.2'de belirtilmiyor; nokta ve grup birimi birlikte
TC_BINS = [(0.02, 0.10), (0.10, 0.20), (0.20, 0.30), (0.30, 0.40), (0.40, 0.50), (0.50, 0.5000001)]   # sözleşme yorumu: t_c kutuları (§4.2 kutuları belirtmiyor); son kutu t_c = 0,5 s
COUNT_UNIT = 'per_search: crit_gen of the unstable trial that produced cct_hi (searches without an unstable trial are not counted)'
FULL_BUDGET = 75000
N_SETTLE = (10, 10)                                  # A10: 100 MW yük basamağı, büyük N-1
N_T15_OK, T15_MIN_COMPLETE = 20, 15
F_HZ = float(g._net.config.freq); assert F_HZ == 60.0

def P(n): return os.path.join(OUT, n)
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def jload(n): return json.load(open(P(n), encoding='utf-8'))
def jl_read(n): return [json.loads(l) for l in open(P(n), encoding='utf-8')] if os.path.exists(P(n)) else []
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def runlog(event, **kw): g.jsonl_append(P('run_log.jsonl'), dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), event=event, **kw))
def rng_of(*key): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=key))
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
MAX_RSS = [0.0]; MAX_PRIV = [0.0]                      # pmap sırasında ölçülen en büyük işçi RSS'si ve özel bellek (commit), GB
def sample_rss():
    """Çalışan işçi (çocuk) süreçlerinin en büyük RSS'si ve özel bellek (commit) değeri (GB)."""
    try:
        for c in psutil.Process().children(recursive=True):
            try:
                mi = c.memory_info(); MAX_RSS[0] = max(MAX_RSS[0], mi.rss / 2**30)
                if getattr(mi, 'private', None) is not None: MAX_PRIV[0] = max(MAX_PRIV[0], mi.private / 2**30)
            except psutil.Error: pass
    except psutil.Error: pass
def mem_gb(): return sum(p.memory_info().rss for p in [psutil.Process()] + psutil.Process().children(recursive=True)) / 2**30
def own_events(): return [r for r in jl_read('run_log.jsonl') if 'pid' in r]    # pid'siz satırlar dış sarmalayıcının; sayılmaz
def n_crash(): return sum(r['event'] == 'crash' for r in own_events())
CODETEST = os.path.normpath(os.path.join(ROOT, '..', 'runs', argval('--codetest', 'ieee39_codetest_v2')))   # D1: yeni çekirdek SHA'sı için yeni kod sınaması klasörü

def mem_state():
    """Boş commit ve fiziksel RAM (GB). Windows: GlobalMemoryStatusEx (ullAvailPageFile = boş commit); öteki: psutil (uygun RAM + boş takas)."""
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

MEM_LIMIT_GB = mem_state()['phys_gb'] - 4.0         # N3: işçilerin toplam RSS'si için üst sınır = ölçülen fiziksel RAM − 4 GB (eskiden sabit 12 GB)

def plan_nproc(rss_gb=RSS_GB, cli=NPROC):
    """§9 (S5): nproc = min(4, ⌊(boş commit − 2 GB)/1 GB⌋, ⌊(fiziksel RAM − 4 GB)/RSS⌋); --nproc yalnız düşürebilir. Değerler run_log'a yazılır."""
    m = mem_state(); n_commit = math.floor((m['free_commit_gb'] - RESERVE_GB) / PROC_COMMIT_GB); n_ram = math.floor((m['phys_gb'] - 4.0) / rss_gb)
    n = max(0, min(NPROC_CAP, n_commit, n_ram, cli))
    return dict(nproc=n, n_by_commit=n_commit, n_by_ram=n_ram, nproc_cli_cap=cli, rss_gb=rss_gb, **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in m.items()})

# ---------------------------------------------------------------- iş birimleri (her biri 'key' / 'op_id' taşır)
def s1_job(G):
    rng = rng_of(1, G['group_id'], 1); out = []; fails = []     # fails: kabul edilemeyen çekilişlerin PF sayısı (A1 PF kabul oranı için)
    for k in range(N_DISPATCH + N_SPARE):
        pt, n_pf = g.sample_dispatch(G['alpha'], G['lj'], rng)
        if pt is None: fails.append(n_pf); continue
        pt.update(op_id=f"g{G['group_id']}_d{k}", group_id=G['group_id'], band=G['band'], split=G['split'], dispatch_id=k,
                  event_type='none', G=1, n_pf=n_pf)
        out.append(pt)
    return out, fails

def nbr_job(a):
    out = []
    for j, q in enumerate(g.neighbours(a, rng_of(1, a['group_id'], 10 + a['dispatch_id']), kappa_lines=[k[0] for k in g.KAPPA])):
        q.update(op_id=f"{a['op_id']}_{q['event_type']}{j}", parent_id=a['op_id'], group_id=a['group_id'], band=a['band'],
                 split=a['split'], dispatch_id=a['dispatch_id']); q.setdefault('G', 1); out.append(q)
    return out

def flat_job(args): key, p = args; r = g.flat_run(p); r['key'] = key; return r
def cct_job(args): key, pt, kid = args; c = g.cct_search(pt, g.kap_of(kid)); c['key'] = key; return c
def refine_job(args): key, pt, c = args; c = g.refine_at(pt, g.kap_of(c['kappa']), c); c['key'] = key; return c
def settle_job(args): key, parent, ev = args; return g.settle_run(key, parent, ev)
def t15_job(args):
    """İş anahtarı 'j{i}'; aramanın anahtarı search_key'e taşınır (aynı aramaya 4 denetim düşer)."""
    i, job = args; r = g.t15_job(job); r['search_key'] = r['key']; r['key'] = i; return r

def a1_job(args):
    """A1 (v1.3 §5, §13.2 'Rapor'; IEEE14 a1_addendum.py'nin IEEE39 karşılığı): bir çapada olay kataloğunun tamamı yalnız PF ile denenir (TDS yok):
    19 PQ barası × {10, 25, 50, 100} MW × ± = 152 yük basamağı adayı (büyüklük kuralını sağlamayan 'uygulanamaz') ve 35 N-1."""
    key, a = args
    base = dict(alpha=a['alpha'], lj=a['lj'], pv=a['pv']); p_bus = g.P0 * a['alpha'] * np.array(a['lj']); ls = []
    for k in range(g.NPQ):
        for mw in g.LSTEP_MW:
            for sg in (-1, 1):
                rule = (sg < 0 and mw / 100 <= 0.8 * p_bus[k]) or (sg > 0 and mw / 100 <= 1.0 * p_bus[k])
                if not rule: ls.append(dict(k=k, mw=sg * mw, rule=False, valid=False, reason='magnitude_rule')); continue
                r = g.pf_point(dict(base, lstep=(k, sg * mw / 100)))
                ls.append(dict(k=k, mw=sg * mw, rule=True, valid=bool(r['valid']), reason=r.get('reason')))
    n1 = []
    for k in g.N1_LINES:
        r = g.pf_point(dict(base, uline=int(k)))
        inc = [kid for (l, _), kid in zip(g.KAPPA, g.KAPPA_IDS) if l == g.LINE_IDX[k] or not g.connected({int(k), g.LINE_IDX.index(l)})]
        n1.append(dict(line=g.LINE_IDX[k], valid=bool(r['valid']), reason=r.get('reason'), kappa_incompatible=inc))
    return dict(key=key, op_id=a['op_id'], group_id=a['group_id'], band=a['band'], loadstep=ls, n1=n1)

def a1_summary(rows):
    """Çapa başına sayımlar: yük basamağı PF-geçerli / 152, kural-uygun / 152, N-1 uygulanabilir / 35, ret nedenleri (IEEE14 a1_addendum.summ düzeni)."""
    if not rows: return dict(n_anchors=0)
    ls = np.array([sum(x['valid'] for x in r['loadstep']) for r in rows]); rule = np.array([sum(x['rule'] for x in r['loadstep']) for r in rows])
    n1 = np.array([sum(x['valid'] for x in r['n1']) for r in rows])
    n1c = np.array([sum(x['valid'] and not x['kappa_incompatible'] for x in r['n1']) for r in rows])
    reasons = dict(loadstep={}, n1={})
    for r in rows:
        for kind in ('loadstep', 'n1'):
            for x in r[kind]:
                if not x['valid']: reasons[kind][x['reason']] = reasons[kind].get(x['reason'], 0) + 1
    st = lambda v: dict(mean=round(float(v.mean()), 2), min=int(v.min()), median=float(np.median(v)), max=int(v.max()))
    return dict(n_anchors=len(rows), n_loadstep_candidates=g.NPQ * len(g.LSTEP_MW) * 2, n_n1_candidates=len(g.N1_LINES),
                loadstep_valid_of_152=st(ls), loadstep_rule_ok_of_152=st(rule), n1_valid_of_35=st(n1), n1_valid_kappa_compatible_all_of_35=st(n1c),
                ge3_loadstep_mags=int(sum(len({abs(x['mw']) for x in r['loadstep'] if x['valid']}) >= 3 for r in rows)),
                ge1_n1=int((n1 >= 1).sum()), invalid_reasons=reasons,
                by_band={b: dict(n=int(sum(r['band'] == b for r in rows)), loadstep_valid_mean=round(float(np.mean([sum(x['valid'] for x in r['loadstep']) for r in rows if r['band'] == b])), 2),
                                 n1_valid_mean=round(float(np.mean([sum(x['valid'] for x in r['n1']) for r in rows if r['band'] == b])), 2))
                         for b in sorted({r['band'] for r in rows})})

def a1_report(cands, pf_stats, rows, scope):
    """PF kabul oranı: kabul edilen aday / toplam PF çağrısı (kabul edilmeyen çekilişlerin PF'leri dahil; ön süzgeç PF'siz eler, sayılmaz)."""
    ok_pf = int(sum(p['n_pf'] for p in cands)); bad_pf = None if pf_stats is None else int(pf_stats['pf_calls_failed'])
    acc = dict(candidates=len(cands), pf_calls_accepted_draws=ok_pf, pf_calls_failed_draws=bad_pf, failed_draws=None if pf_stats is None else int(pf_stats['failed_draws']),
               pf_calls_total=None if bad_pf is None else ok_pf + bad_pf,
               pf_acceptance_rate=None if bad_pf is None else round(len(cands) / (ok_pf + bad_pf), 4),
               pf_acceptance_rate_accepted_draws_only=round(len(cands) / ok_pf, 4) if ok_pf else None,
               note='ön süzgeç (doğrusal slack kestirimi) PF çağırmadan eler; bunlar sayılmaz. Red nedeni sample_dispatch içinde tutulmaz (çekirdek değişmez); '
                    'olay ret nedenleri applicability.invalid_reasons içindedir' + ('' if pf_stats is not None else '; s1_pf.json yok: başarısız çekiliş PF sayısı bilinmiyor'))
    return dict(scope=scope, pf_acceptance=acc, applicability=a1_summary(rows))

class Ctx: crash_limit = 3; n_tds = 0                # n_tds: önceki aşamaların TDS toplamı (her aşamadan sonra main günceller)
def pmap(fn, jobs, outname, check=None, tds_of=None):
    """Kaldığı yerden süren havuz (sonuçlar jsonl'a anında). İşçi çökmesi → run_log 'crash', kalanlar yeniden dağıtılır;
    çökme sayısı sınıra ulaşırsa durur. check(done, r): durma nedeni (str) ya da None.
    tds_of(r): sonucun TDS sayısı. Verilirse bütçe (TDS_BUDGET) bütün TDS aşamalarında denetlenir: Ctx.n_tds + aşamanın sayısı;
    aşama başında (iş kaldıysa) ve her sonuçtan sonra. Bütçe aşılırsa koşu 'budget' ile durur."""
    done = {r['key']: r for r in jl_read(outname)}
    while True:
        todo = [j for j in jobs if j[0] not in done]
        if not todo: return done
        stage = [sum(tds_of(r) for r in done.values())] if tds_of else None
        used = (lambda: Ctx.n_tds + stage[0]) if tds_of else None
        if used and used() > TDS_BUDGET: stop('budget', stage=outname, n=len(done), tds=used())
        try:
            ex = ProcessPoolExecutor(NPROC)
            check_worker_blas(ex, NPROC, outname)
            for k, f in enumerate(as_completed([ex.submit(fn, j) for j in todo])):
                r = f.result(); g.jsonl_append(P(outname), r); done[r['key']] = r; sample_rss()
                if tds_of: stage[0] += tds_of(r)
                if (k + 1) % 100 == 0: log(outname, len(done), '/', len(jobs), 'bellek', round(mem_gb(), 2), 'GB')
                fc = mem_state()['free_commit_gb']
                why = ('memory' if mem_gb() > MEM_LIMIT_GB else ('commit' if fc < MIN_FREE_COMMIT_GB else
                       ('budget' if used and used() > TDS_BUDGET else (check(done, r) if check else None))))
                if why:
                    for p in list(getattr(ex, '_processes', {}).values()): p.terminate()
                    ex.shutdown(wait=False, cancel_futures=True); stop(why, n=len(done), tds=used() if used else None, free_commit_gb=round(fc, 2), rss_gb=round(mem_gb(), 2), mem_limit_gb=round(MEM_LIMIT_GB, 2))
            ex.shutdown()
        except BrokenProcessPool as e:
            runlog('crash', where=outname, note=str(e), remaining=len([j for j in jobs if j[0] not in done]))
            log('ÇÖKME', outname, n_crash())
            if n_crash() >= Ctx.crash_limit: stop('crash_limit', n=n_crash())
            continue
        missing = [j[0] for j in jobs if j[0] not in done]
        if missing: raise RuntimeError(f'{outname}: iş anahtarları sonuçlarda yok: {missing[:5]}')

def n1_subset(n1_pts, groups):
    """N-1 CCT alt kümesi: bölmelere grup sayısıyla orantılı (en büyük kalan); bütün κ'lar için ortak (§10.2)."""
    order = ['train', 'val', 'cal', 'test']; ng = {s: sum(G['split'] == s for G in groups) for s in order}
    raw = {s: N_N1_CCT * ng[s] / len(groups) for s in order}; n = {s: int(raw[s]) for s in order}
    for s in sorted(order, key=lambda s: (-(raw[s] - n[s]), order.index(s)))[:N_N1_CCT - sum(n.values())]: n[s] += 1
    rng = rng_of(8); out = []
    for s in order:
        pool_s = sorted([p for p in n1_pts if p['split'] == s], key=lambda p: p['op_id'])
        out += [pool_s[i] for i in sorted(rng.choice(len(pool_s), min(n[s], len(pool_s)), replace=False))] if pool_s else []
    return out, n

def disc(s, u):
    """max(AUC, 1 − AUC); u: 1 = güvensiz."""
    a, b = s[u == 1], s[u == 0]
    if not len(a) or not len(b): return float('nan')
    r = np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a]); return float(max(r, 1 - r))

def _auc_cols(Xs, u):
    """Her sütun için max(AUC, 1 − AUC); u = 1 güvensiz. Sıra tabanlı Mann–Whitney (disc ile aynı tanım; bootstrap için vektörleştirilmiş)."""
    n1 = int(u.sum()); n0 = len(u) - n1
    if n1 == 0 or n0 == 0: return np.full(Xs.shape[1], np.nan)
    a = (rankdata(Xs, axis=0)[u == 1].sum(0) - n1 * (n1 + 1) / 2) / (n1 * n0)
    return np.maximum(a, 1 - a)

def boot_pair(yv, X, gid, B, rng, unit):
    """Aday çift istatistiklerinin bootstrap aralığı (%2,5–%97,5; Fable N9 ii: belirsizlik kayda geçer, seçim kuralı değişmez).
    unit = 'point': noktalar yeniden çekilir; 'group': gruplar (G = 1 noktaları grup içinde birlikte) yeniden çekilir. En iyi değişken her yinelemede yeniden aranır."""
    yv = np.array([np.nan if v is None else float(v) for v in yv]); gid = np.asarray(gid); ug = np.unique(gid)
    byg = [np.flatnonzero(gid == q) for q in ug]; o = dict(minority=[], undet=[], best_disc=[])
    for _ in range(B):
        idx = np.concatenate([byg[i] for i in rng.integers(0, len(ug), len(ug))]) if unit == 'group' else rng.integers(0, len(yv), len(yv))
        y = yv[idx]; m = ~np.isnan(y)
        if not m.any(): continue
        u = (1 - y[m]).astype(int); o['minority'].append(min(u.mean(), 1 - u.mean())); o['undet'].append(1 - m.mean())
        D = _auc_cols(X[idx][m], u); o['best_disc'].append(float(np.nanmax(D)) if np.isfinite(D).any() else np.nan)
    ci = lambda v: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))] if len(v) and np.isfinite(v).any() else None
    return dict(unit=unit, B=B, minority=ci(o['minority']), undet=ci(o['undet']), best_disc=ci(o['best_disc']),
                best_disc_se=float(np.nanstd(o['best_disc'])) if o['best_disc'] else None)

def pair_selection(ys, X, names, kappas, pcrit=None, gid=None, B=0, rng=None):
    """§5.3: aday çiftler kalan κ'lardan; kısıt azınlık ≥ %15, belirsiz ≤ %5; amaç en güçlü tek değişken en küçük;
    eşitlik: azınlık büyük, sonra alfabetik. ys: {κ: [y]}; X: nokta × değişken (gerçek işletme noktası).
    D1 (§4.2 madde 4): pcrit = {κ: dondurulmuş çoğunluk makinesi}; iki κ'nın makineleri aynıysa çift aday değildir (v0.2 §5.3 adım 1).
    sözleşme yorumu: eski kod bu 'farklı makine' süzgecini uygulamıyordu; şimdi aday koşulu (satırda distinct_machines).
    B > 0: her satıra nokta ve grup bootstrap aralığı (gid: nokta başına grup)."""
    rows = []
    for S in itertools.combinations(sorted(kappas), 2):
        y = [g.system_label([ys[k][i] for k in S]) for i in range(X.shape[0])]
        m = np.array([v is not None for v in y]); u = np.array([1 - v for v in y if v is not None])
        minority = float(min(u.mean(), 1 - u.mean())) if len(u) else 0.0; undet = float(1 - m.mean())
        D = {n: disc(X[m, j], u) for j, n in enumerate(names)}; b = max(D, key=lambda n: D[n] if D[n] == D[n] else -1)
        distinct = pcrit is None or pcrit[S[0]] != pcrit[S[1]]
        row = dict(pair=list(S), minority=minority, undet=undet, best_var=b, best_disc=D[b], distinct_machines=bool(distinct),
                   machines=None if pcrit is None else [pcrit[S[0]], pcrit[S[1]]],
                   feasible=bool(distinct and minority >= 0.15 and undet <= 0.05))
        if B and len(u):
            row['bootstrap'] = dict(point=boot_pair(y, X, gid, B, rng, 'point'), group=boot_pair(y, X, gid, B, rng, 'group'))
        rows.append(row)
    feas = sorted([r for r in rows if r['feasible']], key=lambda r: (r['best_disc'], -r['minority'], r['pair']))
    return dict(table=rows, selected=feas[0]['pair'] if feas else None)

# ---- D1: kritik makine sayımı (§4.2 madde 1–3), yedek değişken, çözücü örüntüsü (N5), A10 alt küme satırı
def hi_crit_gen(c):
    """§4.2 madde 2 sayım birimi: aramanın cct_hi'sini üreten (CCT sınırındaki) kararsız denemenin crit_gen'i. Kararsız denemesi olmayan arama → None."""
    if c['cct_hi'] is None: return None
    t = round(c['cct_hi'], 6); m = [q for q in c['cct_probes'] if q['res'] == 'unstable' and q['tc'] == t]
    return None if not m or m[-1]['crit_gen'] is None else int(m[-1]['crit_gen'])

def crit_gen_stats(C, cpts, ops, kid):
    """κ başına: arama başına bir sayım (COUNT_UNIT); α bandına göre dağılım; baskınlık payı = en sık makinenin payı; sayılmayan arama sayısı (gate N10)."""
    cnt = {}; byb = {}; n = none = 0
    for op in ops:
        c = C.get(f'{op}|{kid}')
        if c is None: continue
        n += 1; m = hi_crit_gen(c)
        if m is None: none += 1; continue
        cnt[str(m)] = cnt.get(str(m), 0) + 1; bb = byb.setdefault(str(cpts[op]['band']), {}); bb[str(m)] = bb.get(str(m), 0) + 1
    tot = sum(cnt.values()); top = max(cnt, key=lambda m: (cnt[m], -int(m))) if cnt else None
    return dict(count_unit=COUNT_UNIT, n_searches=n, n_counted=tot, n_no_unstable_trial=none, counts=cnt, by_alpha_band=byb,
                majority_machine=None if top is None else int(top), dominance_share=None if top is None else cnt[top] / tot,
                dominance_ok=bool(top is not None and cnt[top] / tot >= DOMINANCE_MIN))

FB_NAMES = [f'Phat{b}' for b in range(30, 40)] + [f'Qhat{b}' for b in range(30, 40)] + [f'PG{b}' for b in range(30, 40)] + [f'QG{b}' for b in range(30, 40)]   # v0.2 §5.4 1(b) sırası

def fallback_features(cpts, ops):
    """Yedek değişken adayları (§5.4 1(b)): P̂/Q̂ = tek gürültü örneğinin WLS kestiriminden bara enjeksiyonu (bara 31 ve 39'da net enjeksiyon),
    sonra telemetri P_G/Q_G (gürültülü). sözleşme yorumu: pilot SSE kaydı üretmediği için tek deterministik örnek (rng_of(12, i)) kullanılır."""
    gi = {b: i for i, b in enumerate(g.GEN_BUS)}; out = {}
    for i, op in enumerate(sorted(ops)):
        pt = cpts[op]; u = np.array(pt['u']); z = g.measure(pt, rng_of(12, i)); sol = g.wls(z, u); row = [np.nan] * 40
        if sol['se_code'] == 'ok':
            th, Vv = g.unpack(sol['x_hat']); hh = g.h(th, Vv, u)
            row[:10] = [hh[g.NB + g.BIDX[b]] for b in range(30, 40)]; row[10:20] = [hh[2 * g.NB + g.BIDX[b]] for b in range(30, 40)]
        row[20:30] = [z[g.M_WLS + gi[b]] for b in range(30, 40)]; row[30:40] = [z[g.M_WLS + 10 + gi[b]] for b in range(30, 40)]
        out[op] = row
    return out

def best_single_var(X, names, u):
    """En iyi tek değişken, yön ve eşik (dengeli doğruluk; u = 1 güvensiz). Yön '>=': x ≥ t güvensiz, '<': x < t güvensiz. Eşitlikte listedeki sıra, sonra küçük eşik, sonra '>='."""
    per = []
    for j, nm in enumerate(names):
        ok = np.isfinite(X[:, j]); x = X[ok, j]; uu = np.asarray(u)[ok].astype(int); n1 = int(uu.sum()); n0 = len(uu) - n1
        if n1 == 0 or n0 == 0: continue
        v = np.unique(x); ths = (v[:-1] + v[1:]) / 2 if len(v) > 1 else v
        pr = x[None, :] >= ths[:, None]; ba = ((pr & (uu == 1)).sum(1) / n1 + (~pr & (uu == 0)).sum(1) / n0) / 2
        ip, im = int(np.argmax(ba)), int(np.argmin(ba))
        per.append(dict(variable=nm, direction='>=', threshold=float(ths[ip]), bal_acc=float(ba[ip]), n=len(uu)) if ba[ip] >= 1 - ba[im]
                   else dict(variable=nm, direction='<', threshold=float(ths[im]), bal_acc=float(1 - ba[im]), n=len(uu)))
    best = None
    for r in per:
        if best is None or r['bal_acc'] > best['bal_acc'] + 1e-12: best = r
    return None if best is None else dict(best, n_unsafe=int(np.sum(u)), n_safe=int(len(u) - np.sum(u)), top5=sorted(per, key=lambda r: -r['bal_acc'])[:5])

def tc_bin(tc):
    for i, (lo, hi) in enumerate(TC_BINS):
        if lo <= tc < hi: return i
    return None

def solver_pattern(C, kids):
    """§4.2 çözücü örüntüsü (N5): κ × t_c kutusu bazında deneme düzeyi `fail` oranı ve 'maxdev > 150° ile fail' sayısı.
    attempts: her deneme kaydı (yeniden denemeler dahil); final: (arama, t_c) başına son deneme (yeniden denemelerden sonra).
    sözleşme yorumu: 'deneme düzeyi' tanımı belirtilmediği için iki görünüm de raporlanır."""
    def add(d, i, q):
        e = d.setdefault(i, [0, 0, 0]); e[0] += 1; f = q['res'] == 'fail'; e[1] += f
        e[2] += bool(f and q['maxdev'] == q['maxdev'] and q['maxdev'] > 150.0)
    def fmt(d):
        lab = lambda i: f't_c={TC_BINS[i][0]:g}' if i == len(TC_BINS) - 1 else f'[{TC_BINS[i][0]:g},{TC_BINS[i][1]:g})'
        o = {lab(i): dict(n=e[0], fail=e[1], fail_rate=e[1] / e[0], fail_maxdev_gt150=e[2]) for i, e in sorted(d.items())}
        o['all'] = dict(n=sum(e[0] for e in d.values()), fail=sum(e[1] for e in d.values()), fail_maxdev_gt150=sum(e[2] for e in d.values()))
        o['all']['fail_rate'] = o['all']['fail'] / o['all']['n'] if o['all']['n'] else None
        return o
    out = {}
    for kid in kids:
        att, fin = {}, {}
        for c in (c for c in C.values() if c['kappa'] == kid):
            last = {}
            for q in c['cct_probes']:
                i = tc_bin(q['tc'])
                if i is None: continue
                add(att, i, q); last[q['tc']] = q
            for tc, q in last.items(): add(fin, tc_bin(tc), q)
        out[kid] = dict(attempts=fmt(att), final_after_retries=fmt(fin))
    return out

def a10_row(S, typ_of):
    """Pilot raporu A10 alt küme satırı (§4.2): olay türü başına; geçme tanımı code_test39 ile aynı (bitti ∧ etki), oturma yalnız rapor."""
    out = {}
    for typ in ('loadstep', 'n1'):
        rs = [r for r in S.values() if typ_of.get(r['key']) == typ]; k = 'effect_w' if typ == 'loadstep' else 'effect_deg'
        fin = [r for r in rs if r.get('finished')]; thr = 1e-5 if typ == 'loadstep' else 0.01
        d = dict(n=len(rs), finished=len(fin), effect_pass=sum(r[k] > thr for r in fin), settled=sum(bool(r['settled']) for r in rs),
                 pf_nonconv=sum(r.get('reason') == 'pf_nonconv' for r in rs), effect_measure=k, effect_threshold=thr,
                 effect_median=float(np.median([r[k] for r in fin])) if fin else None, effect_min=float(min(r[k] for r in fin)) if fin else None)
        if typ == 'loadstep':
            ec = [r.get('event_check') or {} for r in rs]
            d.update(event_on_grid=sum(bool(e.get('event_on_grid')) for e in ec), req_changed=sum(bool(e.get('req_changed')) for e in ec))
        out[typ] = d
    out['all_pass'] = all(d['n'] > 0 and d['effect_pass'] == d['n'] for d in out.values() if isinstance(d, dict))
    return out

def finalize_freeze():
    """Pilot adayını (ieee39_freeze_candidate.json) on_kayit/ieee39_freeze.json'a yazar. TDS yok; kullanıcı/gate onayı gerekir (--approved). Üzerine yazmaz."""
    if '--approved' not in sys.argv: sys.exit('--finalize-freeze kullanıcı/gate onayı gerektirir: --approved')
    if MODE != 'pilot' or DRY: sys.exit('--finalize-freeze yalnız --pilot (kuru olmayan) çıktısı için')
    if not os.path.exists(P('ieee39_freeze_candidate.json')): sys.exit('pilot dondurma adayı yok: ' + P('ieee39_freeze_candidate.json'))
    if os.path.exists(FREEZE): sys.exit('dondurma kaydı zaten var; üzerine yazılmaz: ' + FREEZE)
    cand = jload('ieee39_freeze_candidate.json'); rep_ = jload('report.json')
    if cand.get('pilot_generator_version') != g.code_version(['gen_core39.py', 'full39.py']): sys.exit('aday başka bir kod sürümüne ait (pilot_generator_version ≠ şimdiki generator_version)')
    if (own_events() or [dict(event=None)])[-1]['event'] != 'done': sys.exit("pilot temiz bitmemiş (run_log son olayı 'done' değil)")
    if rep_['pilot']['go_to_user']: sys.exit('pilot ölçütleri geçmedi (go_to_user = true): kullanıcıya gidilir; dondurma yazılmaz')
    if cand.get('S_star') is None: sys.exit('aday S* içermiyor (pilot kullanıcıya gider; §4.2 madde 4)')
    ct = argval('--crash-threshold', 0)
    if ct: cand.update(crash_threshold=int(ct), crash_threshold_source='--finalize-freeze --crash-threshold (onaylayan)')
    cand.update(status='frozen', candidate_sha256=g.file_sha(P('ieee39_freeze_candidate.json')), finalized=time.strftime('%Y-%m-%d %H:%M:%S'))
    try: fo = open(FREEZE, 'x', encoding='utf-8')                                   # 'x': yarış yok, üzerine yazılmaz
    except FileExistsError: sys.exit('dondurma kaydı zaten var; üzerine yazılmaz: ' + FREEZE)
    with fo: json.dump(cand, fo, indent=1, default=g._jdef, ensure_ascii=False)
    runlog('freeze_written', freeze_sha=g.file_sha(FREEZE), crash_threshold=cand['crash_threshold']); print('yazıldı', FREEZE, g.file_sha(FREEZE)); sys.exit(0)

if __name__ == '__main__':
    if '--finalize-freeze' in sys.argv: finalize_freeze()
    if not DRY and '--approved' not in sys.argv: sys.exit('TDS koşusu kullanıcı onayı gerektirir: --approved (ya da --dry)')
    PLAN = plan_nproc()                                  # §9: koşu başında ölçülür, run_log.jsonl'a yazılır; 2'nin altındaysa koşu başlamaz (sözleşme yorumu: kuru çalıştırma da aynı kurala tabi, muafiyet yok)
    if PLAN['nproc'] < 2:
        if os.path.exists(P('manifest.json')): runlog('refused', reason='nproc<2', **PLAN)
        sys.exit(f"DURDU: §9 süreç kuralı {PLAN['nproc']} < 2 (boş commit {PLAN['free_commit_gb']} GB, RAM {PLAN['phys_gb']} GB, RSS {PLAN['rss_gb']} GB): kullanıcıya gidilir {PLAN}")
    NPROC = PLAN['nproc']
    freeze = None
    if MODE == 'full' and not DRY:
        if not os.path.exists(FREEZE): sys.exit('tam üretim için pilot sonrası dondurma kaydı gerekir: on_kayit/ieee39_freeze.json')
        freeze = json.load(open(FREEZE, encoding='utf-8'))
        if freeze.get('status') != 'frozen': sys.exit("dondurma kaydı 'frozen' durumunda değil (status)")
        miss = [k for k in ('kappa_set', 'S_star', 'crash_threshold', 'crit_gen_by_kappa', 'crit_gen_count_unit', 'p_crit_frozen', 'dominance_share', 'fallback_variable_by_kappa') if k not in freeze]
        if miss or not freeze['S_star']: sys.exit(f'dondurma kaydı eksik alan ya da S* yok: {miss}')
        Ctx.crash_limit = int(freeze['crash_threshold'])
    KIDS = freeze['kappa_set'] if freeze else list(g.KAPPA_IDS)
    S_STAR = freeze['S_star'] if freeze else list(g.S_STAR_PROVISIONAL)
    os.makedirs(OUT, exist_ok=True)
    schema = g.load_schema(); V = g.code_version(['gen_core39.py', 'full39.py'])
    man = dict(generator_version=V, mode=MODE, source_core_sha=g.SOURCE_CORE_SHA, case_sha=g.CASE_SHA, split_sha=g.SPLIT_SHA, split_seed=g.SPLIT_SEED,
               feature_schema_sha=schema['sha'], seed=SEED, run_keys=[8, 9, 5, 6], q_limit_source=g.Q_LIMIT_SOURCE, xf=g.XF,
               theta=g.THETA, theta_s=g.THETA_S, label_unit=f'cycle ({F_HZ:g} Hz)', theta_cyc=g.THETA * F_HZ, theta_s_cyc=g.THETA_S * F_HZ,
               kappa=KIDS, s_star=S_STAR, s_star_status='frozen' if freeze else 'provisional (§5.3; pilotta yeniden seçilir)',
               freeze_sha=g.file_sha(FREEZE) if freeze else None, crash_limit=Ctx.crash_limit, dry=DRY,
               python=platform.python_version(), andes=andes.__version__, numpy=np.__version__, platform=platform.platform(),
               cpu=platform.processor(), ram_gb=round(psutil.virtual_memory().total / 2**30, 1), blas_threads=BLAS_THREADS)
    if not DRY:                                          # kod sınamasından geçmiş çekirdek (IEEE14 full.py GEN_CORE_SHA düzeni)
        ct = json.load(open(os.path.join(CODETEST, 'report.json'), encoding='utf-8'))
        if not ct.get('all_pass') or ct['manifest']['gen_core39_sha'] != g.file_sha(os.path.join(ROOT, 'gen_core39.py')):
            sys.exit(f'gen_core39.py kod sınamasından geçen sürüm değil ({CODETEST}/report.json; --codetest AD)')
        man['gen_core39_sha'] = ct['manifest']['gen_core39_sha']
    if os.path.exists(P('manifest.json')):
        _m = jload('manifest.json')
        if _m['generator_version'] != V: sys.exit('çıktı klasörü başka bir kod sürümüne ait; durduruldu')
        _why = blas_manifest_mismatch(_m.get('blas_threads'))
        if _why: sys.exit(f'DURDU: {_why}; çıktı klasörü başka BLAS iş parçacığı ayarıyla başlatılmış')
        last = (own_events() or [dict(event=None)])[-1]['event']
        if last not in ('done', 'stop', 'dry_done', 'crash'): runlog('crash', where='main', note='önceki oturum temiz bitmedi (ana süreç)')
        if n_crash() >= Ctx.crash_limit: stop('crash_limit', n=n_crash())
        runlog('resume', nproc=NPROC, budget=TDS_BUDGET, proc_plan=PLAN, blas_threads=BLAS_THREADS)
    elif os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    else:
        jdump(man, 'manifest.json'); runlog('start', dry=DRY, nproc=NPROC, budget=TDS_BUDGET, proc_plan=PLAN, blas_threads=BLAS_THREADS)
        try: open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout)
        except Exception as e: log('pip freeze alınamadı', e)
    def _hook(t, v, tb):                                # Python istisnası → 'crash' (eki §10.4)
        import traceback
        runlog('crash', where='main', note=''.join(traceback.format_exception(t, v, tb))[-1500:]); sys.__excepthook__(t, v, tb)
    sys.excepthook = _hook
    T0 = time.time()

    # ---- bölme (T8): ön kayıtlı dosya
    groups = g.split_assignment()
    if not os.path.exists(P('split_assignment.json')): json.dump(groups, open(P('split_assignment.json'), 'w', encoding='utf-8'), indent=1)
    if not (g.file_sha(P('split_assignment.json')) == g.SPLIT_SHA == g.file_sha(g.SPLIT_FILE)): stop('split_sha')
    if MODE == 'pilot': groups_run = [G for b in range(3) for G in [x for x in groups if x['split'] == 'train' and x['band'] == b][:PILOT_GROUPS_PER_BAND]]
    else: groups_run = groups

    # ---- S1: dağılım adayları (yalnız güç akışı)
    if not os.path.exists(P('s1.json')):
        with ProcessPoolExecutor(NPROC) as ex: res = list(ex.map(s1_job, groups_run))
        fails = [n for _, f in res for n in f]
        jdump(dict(failed_draws=len(fails), pf_calls_failed=int(sum(fails)), failed_pf_per_draw=fails), 's1_pf.json')   # A1: PF kabul oranı paydası
        jdump([p for r, _ in res for p in r], 's1.json')
    cands = jload('s1.json'); pf_stats = jload('s1_pf.json') if os.path.exists(P('s1_pf.json')) else None; log('S1 aday', len(cands))

    if DRY:
        anchors = []
        for G in groups_run: anchors += [p for p in cands if p['group_id'] == G['group_id']][:N_DISPATCH]
        with ProcessPoolExecutor(NPROC) as ex: nbrs = [q for r in ex.map(nbr_job, anchors) for q in r]
        jdump(nbrs, 's3_dry.json')
        g1 = anchors + [q for q in nbrs if q['G'] == 1]; n1 = [q for q in nbrs if q['G'] == 0]
        sub, nsub = n1_subset(n1, groups_run)
        a1_anch = [a for a in anchors if a['op_id'].endswith('_d0')]                  # kuru: grup başına ilk çapa (süre); gerçek pilot: bütün çapalar
        A1D = pmap(a1_job, [(a['op_id'], a) for a in a1_anch], 'a1_rows.jsonl')
        nsearch = len(g1) * len(KIDS) + sum(len(KIDS) - len(q.get('kappa_incompatible') or []) for q in sub)
        rep = dict(groups=len(groups_run), anchors=len(anchors),
                   groups_short=[G['group_id'] for G in groups_run if sum(p['group_id'] == G['group_id'] for p in anchors) < N_DISPATCH],
                   cands_by_band={b: sum(p['band'] == b for p in cands) for b in range(3)},
                   n_pf_mean=float(np.mean([p['n_pf'] for p in cands])) if cands else None,
                   neighbours={e: sum(q['event_type'] == e for q in nbrs) for e in ('drift', 'loadstep', 'n1')}, g1_points=len(g1),
                   n1_kappa_incompatible=sum(bool(q.get('kappa_incompatible')) for q in nbrs), n1_subset=nsub, searches=nsearch,
                   slack_range=[min(p['slack_p'] for p in anchors), max(p['slack_p'] for p in anchors)] if anchors else None,
                   vrange=[min(p['vmin'] for p in anchors), max(p['vmax'] for p in anchors)] if anchors else None,
                   loadstep100=sum(q['event_type'] == 'loadstep' and abs(q['event_mw']) == 100 for q in nbrs),
                   tds_estimate=dict(flat=len(cands) + len(nbrs), cct=round(nsearch * 9.0), t15=len(KIDS) * 4 * (20 + round(0.06 * nsearch / len(KIDS))),
                                     refine=round(0.0133 * nsearch * 1.05), settle=sum(N_SETTLE), t13=40),
                   a1=a1_report(cands, pf_stats, [A1D[a['op_id']] for a in a1_anch], '_d0 çapaları (kuru çalıştırma)'), proc_plan=PLAN,
                   wall_s=round(time.time() - T0, 1))
        rep['tds_estimate']['total'] = sum(rep['tds_estimate'].values())
        jdump(rep, 'dry_report.json'); runlog('dry_done'); log('KURU', rep); sys.exit(0)

    n_tds = 0
    # ---- S2: aday arızasız benzetimi → grup başına ilk 5 geçen aday çapa
    fl = pmap(flat_job, [(p['op_id'], p) for p in cands], 's2_flat.jsonl', tds_of=lambda r: int('flat_exit' in r))
    for p in cands: p.update({k: v for k, v in fl[p['op_id']].items() if k != 'key'})
    n_tds += sum('flat_exit' in f for f in fl.values()); Ctx.n_tds = n_tds
    anchors = []
    for G in groups_run:
        ok = [p for p in cands if p['group_id'] == G['group_id'] and p['flat_ok']]; anchors += ok[:N_DISPATCH]
        if len(ok) < N_DISPATCH: runlog('warn', msg=f"grup {G['group_id']} yalnız {len(ok)} geçerli çapa")
    log('S2 çapa', len(anchors), 'TDS', n_tds)

    # ---- S3: komşular + arızasız benzetim
    if not os.path.exists(P('s3_nbrs.json')):
        with ProcessPoolExecutor(NPROC) as ex: nb = [q for r in ex.map(nbr_job, anchors) for q in r]
        jdump(nb, 's3_nbrs.json')
    nbrs = jload('s3_nbrs.json')
    fl3 = pmap(flat_job, [(q['op_id'], q) for q in nbrs], 's3_flat.jsonl', tds_of=lambda r: int('flat_exit' in r))
    for q in nbrs: q.update({k: v for k, v in fl3[q['op_id']].items() if k != 'key'})
    n_tds += sum('flat_exit' in f for f in fl3.values()); Ctx.n_tds = n_tds
    allflat = cands + nbrs; flat_rate_all = float(np.mean([p['flat_ok'] for p in allflat]))
    allflat_nt = [p for p in allflat if p['split'] != 'test']                       # §8: karar ve durdurma ölçütleri test bölmesini saymaz (pilotta zaten hepsi eğitim)
    flat_rate = float(np.mean([p['flat_ok'] for p in allflat_nt]))
    log('S3 komşu', len(nbrs), 'arızasız geçme (test dışı)', round(flat_rate, 4), 'TDS', n_tds)
    if flat_rate < STOP_FLAT: stop('flat_rate', flat_rate=flat_rate)

    # ---- A1: PF kabul oranı ve olay uygulanabilirliği (yalnız PF; TDS bütçesine girmez). Pilot: bütün çapalar; tam üretim: grup başına ilk çapa (_d0)
    a1_anch = anchors if MODE == 'pilot' else [a for a in anchors if a['op_id'].endswith('_d0')]   # sözleşme yorumu: tam üretimde örnek = grup başına ilk çapa (IEEE14 a1_addendum örneği; 300 çapa × 187 PF çok pahalı)
    A1R = pmap(a1_job, [(a['op_id'], a) for a in a1_anch], 'a1_rows.jsonl')
    a1 = a1_report(cands, pf_stats, [A1R[a['op_id']] for a in a1_anch], 'bütün çapalar' if MODE == 'pilot' else 'grup başına ilk çapa (_d0)')
    log('A1', json.dumps(a1['pf_acceptance'], ensure_ascii=False)[:300], 'yük basamağı geçerli/152 ort.', a1['applicability'].get('loadstep_valid_of_152', {}).get('mean'))

    g1 = anchors + [q for q in nbrs if q['G'] == 1 and q['flat_ok']]
    n1ok = [q for q in nbrs if q['G'] == 0 and q['flat_ok']]
    sub, nsub = n1_subset(n1ok, groups_run)
    cpts = {p['op_id']: p for p in g1 + sub}
    jobs = [(f"{op}|{kid}", p, kid) for op, p in cpts.items() for kid in KIDS if kid not in (p.get('kappa_incompatible') or [])]
    jdump(dict(g1=[p['op_id'] for p in g1], n1_subset=[p['op_id'] for p in sub], n1_split=nsub, searches=len(jobs)), 's4_plan.json')

    # ---- S4: 4 κ CCT; durdurma: κ başına ilk 50 aramadan sonra çözücü belirsizliği > %15; bütçe
    def s4_check(done, r):
        if cpts[r['key'].split('|')[0]]['split'] == 'test': return None             # §8: test bölmesi durdurma kararına girmez
        same = [c for c in done.values() if c['kappa'] == r['kappa'] and cpts[c['key'].split('|')[0]]['split'] != 'test']
        if MODE == 'full' and len(same) == STOP_AFTER_K and sum(g.crit_fail(c) for c in same) / len(same) > STOP_FAIL_K: return f"solver_fail:{r['kappa']}"
        return None                                      # bütçe pmap(tds_of=...) içinde (bütün TDS aşamalarında)
    C = pmap(cct_job, jobs, 's4_cct.jsonl', check=s4_check, tds_of=lambda c: c['n_tds'])
    n_tds += sum(c['n_tds'] for c in C.values()); Ctx.n_tds = n_tds
    for c in C.values(): c['search_n'] = c['n_tds']

    # ---- S5: θ ve θ_s'de doğrudan iyileştirme
    rj = [(k, cpts[k.split('|')[0]], c) for k, c in C.items() if g.straddles(c, g.THETA) or g.straddles(c, g.THETA_S)]
    R = pmap(refine_job, rj, 's5_refine.jsonl', tds_of=lambda r: r['refine_tds'])
    for k, r in R.items(): r['search_n'] = C[k]['search_n']; C[k] = r; n_tds += r['refine_tds']
    Ctx.n_tds = n_tds
    log('S5 iyileştirilen', len(R), 'TDS', n_tds)

    # ---- S6: A10 oturma doğrulaması (10 × 100 MW yük basamağı + ‖Δh/σ‖'si en büyük 10 N-1)
    byop = {p['op_id']: p for p in anchors + nbrs}
    def dh(q): return float(np.linalg.norm((g.h_full(q)[:g.M_WLS] - g.h_full(byop[q['parent_id']])[:g.M_WLS]) / g.SIG[:g.M_WLS]))
    rs = rng_of(9)
    ls = sorted([q for q in nbrs if q['event_type'] == 'loadstep' and abs(q['event_mw']) == 100 and q['flat_ok']], key=lambda q: q['op_id'])
    n1b = sorted([q for q in nbrs if q['event_type'] == 'n1' and q['flat_ok']], key=lambda q: (-dh(q), q['op_id']))[:N_SETTLE[1]]
    pick = [ls[i] for i in sorted(rs.choice(len(ls), min(N_SETTLE[0], len(ls)), replace=False))] + n1b
    sj = [(q['op_id'], byop[q['parent_id']], dict(type='loadstep', pq=int(q['lstep'][0]), mw=q['event_mw'])
           if q['event_type'] == 'loadstep' else dict(type='n1', branch=q['event_branch'])) for q in pick]
    Sres = pmap(settle_job, sj, 's6_settle.jsonl', tds_of=lambda r: r['n_tds']); n_tds += sum(r['n_tds'] for r in Sres.values()); Ctx.n_tds = n_tds
    sj_type = {j[0]: j[2]['type'] for j in sj}

    # ---- T13a: 5 çapa güç akışı + h(x*) bit düzeyinde; 1 çapanın 4 κ araması
    r13 = rng_of(5); pk = [anchors[i] for i in r13.choice(len(anchors), min(5, len(anchors)), replace=False)]; same = []
    for a in pk:
        b = g.pf_point(dict(alpha=a['alpha'], lj=a['lj'], pv=a['pv']))
        same.append(dict(op=a['op_id'], th=b['th'] == a['th'], V=b['V'] == a['V'], h=bool(np.array_equal(g.h_full(b), g.h_full(a)))))
    cand13 = sorted(a['op_id'] for a in anchors if all(f"{a['op_id']}|{kid}" in C and not C[f"{a['op_id']}|{kid}"].get('refined_at_theta') for kid in KIDS))
    op13 = cand13[int(r13.integers(len(cand13)))] if cand13 else None
    if op13 and not any(r['part'] == 'tds' for r in jl_read('t13_repro.jsonl')):
        g.jsonl_append(P('t13_repro.jsonl'), dict(part='static', points=same))
        R13 = pmap(cct_job, [(f'{op13}|{kid}|repro', cpts[op13], kid) for kid in KIDS], 't13_runs.jsonl', tds_of=lambda c: c['n_tds'])
        for kid in KIDS:
            k = f'{op13}|{kid}'
            g.jsonl_append(P('t13_repro.jsonl'), dict(part='tds', key=k, kappa=kid, orig_probes=C[k]['cct_probes'][:C[k]['search_n']], repro_probes=R13[k + '|repro']['cct_probes']))
    n_tds += sum(len(r['repro_probes']) for r in jl_read('t13_repro.jsonl') if r['part'] == 'tds'); Ctx.n_tds = n_tds

    # ---- T15: κ başına 20 rastgele ok + bütün unstable_then_fail aramaları
    tjobs = []
    for i, kid in enumerate(KIDS):
        srch = [(k, cpts[k.split('|')[0]], g.kap_of(kid), c) for k, c in sorted(C.items()) if c['kappa'] == kid]
        tjobs += g.t15_plan(srch, rng_of(6, i), n_ok=N_T15_OK)
    K = pmap(t15_job, [(f'j{i}', j) for i, j in enumerate(tjobs)], 't15_runs.jsonl', tds_of=lambda r: len(r['probes']))
    rows = [K[f'j{i}'] for i in range(len(tjobs))]
    if not os.path.exists(P('t15_probes.jsonl')):
        for r in rows: g.jsonl_append(P('t15_probes.jsonl'), dict({k: v for k, v in r.items() if k not in ('key', 'search_key')}, key=r['search_key']))
    t15 = g.t15_summary(rows); n_tds += t15['n_tds']; Ctx.n_tds = n_tds

    # ---- etiketler (kayıt birimi periyot; arama günlüğü saniye)
    def cyc(t): return None if t is None or t != t else round(t * F_HZ, 6)
    labels = {}
    for op, p in cpts.items():
        L = dict(unit=f'cycle ({F_HZ:g} Hz)', theta_cyc=cyc(g.THETA), theta_s_cyc=cyc(g.THETA_S), G=p['G'], split=p['split'], group_id=p['group_id'])
        cs = {}
        for kid in KIDS:
            c = C.get(f'{op}|{kid}')
            if c is None: cs[kid] = 'incompatible'; L[f'kappa_incompatible__{kid}'] = True; continue
            cs[kid] = c; m, mc = g.margin(c, g.THETA); m2, _ = g.margin(c, g.THETA_S); y = g.kappa_label(c, g.THETA)
            L.update({f'y_star__{kid}': y, f'y_star_200__{kid}': g.kappa_label(c, g.THETA_S), f'cct_lo_cyc__{kid}': cyc(c['cct_lo']),
                      f'cct_hi_cyc__{kid}': cyc(c['cct_hi']), f'cct_status__{kid}': c['cct_status'], f'had_fail__{kid}': c['had_fail'],
                      f'refined_at_theta_cyc__{kid}': [cyc(t) for t in (c.get('refined_at_theta') or [])], f'margin_cyc__{kid}': cyc(m),
                      f'margin_200_cyc__{kid}': cyc(m2), f'margin_censored__{kid}': mc, f'near_flag__{kid}': bool(abs(m) < 0.020) if m == m else None,
                      f'crit_gen__{kid}': sorted({q['crit_gen'] for q in c['cct_probes'] if q['res'] == 'unstable'})})
        y, M, inc = g.primary_label(cs, S_STAR); y2, M2, _ = g.primary_label(cs, S_STAR, g.THETA_S)
        live = [cs[k] for k in S_STAR if cs[k] != 'incompatible']           # §5.2: sansür ve kısmi bayrakları v1.3 §6.3'teki gibi
        L.update(y_star_prim=y, M_prim_cyc=cyc(M), y_star_prim_200=y2, M_prim_200_cyc=cyc(M2), prim_incompatible=inc,
                 M_prim_censored=(g.margin(min(live, key=lambda c: g.margin(c, g.THETA)[0] if g.margin(c, g.THETA)[0] == g.margin(c, g.THETA)[0] else np.inf), g.THETA)[1] is not None) if live else None,
                 M_prim_partial=any(c['cct_status'] == 'fail_none' for c in live) if live else None,
                 y_star_sys4=None if any(v == 'incompatible' for v in cs.values()) else g.system_label([g.kappa_label(v, g.THETA) for v in cs.values()]))
        labels[op] = L
    jdump(labels, 'labels.json')
    jdump(dict(points=[dict(p, h_true=g.h_full(p)) for p in anchors + nbrs]), 'points.json')

    # ---- testler, ölçütler (κ başına; karar sayıları yalnız eğitim bölmesinden) ve rapor
    def t10(c):
        st = {q['tc'] for q in c['cct_probes'] if q['res'] == 'stable'}; un = {q['tc'] for q in c['cct_probes'] if q['res'] == 'unstable'}
        return (c['cct_lo'] is None or round(c['cct_lo'], 6) in st) and (c['cct_hi'] is None or round(c['cct_hi'], 6) in un)
    G1 = [op for op in cpts if cpts[op]['G'] == 1]; TR = [op for op in G1 if cpts[op]['split'] == 'train']
    T = {}
    T['T1'] = dict(pass_=all(p['h_mismatch'] < 1e-5 for p in anchors + nbrs), max=max(p['h_mismatch'] for p in anchors + nbrs))
    T['T8'] = dict(pass_=g.file_sha(P('split_assignment.json')) == g.SPLIT_SHA)
    T['T10'] = dict(pass_=all(t10(c) for c in C.values()))
    T['T11'] = dict(pass_=all(p['flat_ok'] for p in g1 + sub), flat_rate=flat_rate,
                    reasons={r: sum(p['flat_reason'] == r for p in allflat) for r in {p['flat_reason'] for p in allflat}})
    T['T12'] = dict(pass_=all(c['cct_lo'] < c['cct_hi'] and c['cct_hi'] - c['cct_lo'] <= g.TOL + 1e-9 for c in C.values() if c['cct_status'] == 'ok'))
    t13 = jl_read('t13_repro.jsonl'); st13 = [r for r in t13 if r['part'] == 'static']; td13 = [r for r in t13 if r['part'] == 'tds']
    T['T13'] = dict(pass_=bool(st13) and all(all(v for k, v in s.items() if k != 'op') for s in st13[0]['points'])
                    and len(td13) == len(KIDS) and all(json.dumps(r['orig_probes']) == json.dumps(r['repro_probes']) for r in td13))
    T['T15'] = dict(pass_=t15['inconsistencies'] == 0 and all(v['complete_searches'] >= T15_MIN_COMPLETE for k, v in t15['by_kappa'].items() if k in KIDS), **t15)
    per_k = {}
    for kid in KIDS:
        ks = [op for op in TR if f'{op}|{kid}' in C]; ys = [labels[op][f'y_star__{kid}'] for op in ks]; det = [y for y in ys if y is not None]
        unst = [q for op in G1 if f'{op}|{kid}' in C for q in C[f'{op}|{kid}']['cct_probes'] if q['res'] == 'unstable']
        per_k[kid] = dict(n_train=len(ks), solver_undet=sum(g.crit_fail(C[f'{op}|{kid}']) for op in ks) / max(len(ks), 1),
                          determined=len(det) / max(len(ks), 1), unsafe_share=(det.count(0) / len(det)) if det else None,
                          above_range=sum(C[f'{op}|{kid}']['cct_status'] == 'above_range' for op in ks) / max(len(ks), 1),
                          crit_gen={str(b): sum(q['crit_gen'] == b for q in unst) for b in sorted({q['crit_gen'] for q in unst}, key=str)},   # tüm kararsız denemeler (eski sayım; bilgi)
                          crit_gen_by_search=crit_gen_stats(C, cpts, TR, kid),                                                               # §4.2 sayım birimi (arama başına)
                          t15_incons=t15['by_kappa'][kid]['inconsistencies'],
                          tds_per_search=float(np.mean([C[f'{op}|{kid}']['search_n'] for op in ks])) if ks else None)
        pk_ = per_k[kid]
        pk_['solver_ok'] = pk_['solver_undet'] <= 0.05
        pk_['class_ok'] = pk_['determined'] >= 0.95 and pk_['unsafe_share'] is not None and 0.10 <= pk_['unsafe_share'] <= 0.90
    lim_rate = float(np.mean([bool(p.get('limiter_changes')) for p in allflat_nt if 'limiter_changes' in p]))   # §8: test dışı
    rep = dict(manifest=man, tests=T, per_kappa=per_k, flat_rate=flat_rate, flat_rate_all_splits_report_only=flat_rate_all, limiter_rate=lim_rate, n_tds=n_tds, crashes=n_crash(),
               wall_s_this_session=round(time.time() - T0, 1),
               n_points=dict(candidates=len(cands), anchors=len(anchors), nbrs=len(nbrs), g1=len(g1), n1_subset=len(sub), searches=len(C)),
               a10=dict(n=len(Sres), settled=sum(r['settled'] for r in Sres.values()), detail=list(Sres.values())),
               a10_subset_row=a10_row(Sres, sj_type), a1=a1, solver_pattern=solver_pattern(C, KIDS), proc_plan=PLAN,
               max_worker_rss_gb=round(MAX_RSS[0], 3), max_worker_private_gb=round(MAX_PRIV[0], 3), worker_blas=WORKER_BLAS)
    if MODE == 'pilot':                                  # §10.3 pilot ölçütleri ve §5.3 bağlayıcı çift seçimi (yalnız eğitim grupları)
        kept = [k for k in KIDS if per_k[k]['solver_ok'] and per_k[k]['class_ok']]
        cg = {k: per_k[k]['crit_gen_by_search'] for k in KIDS}                              # §4.2 madde 1–3: arama başına sayım, pilot eğitim grupları, G = 1
        dom_ok = [k for k in kept if cg[k]['dominance_ok']]                                 # baskınlık ≥ %60; altındaki κ S* adayı dışında (ihtiyatlı okuma)
        pcrit = {k: cg[k]['majority_machine'] for k in dom_ok}
        machines = sorted(set(pcrit.values()))                                              # sözleşme yorumu: taban ölçütünde makine sayısı yalnız dondurulabilen (≥ %60) κ'lardan
        trd = [op for op in TR if all(f'{op}|{k}' in C for k in dom_ok)]
        names = ['alpha'] + [f'Pg{b}' for b in g.GEN_BUS] + [f'Qg{b}' for b in g.GEN_BUS] + ['sumPV']
        X = np.array([[cpts[op]['alpha']] + cpts[op]['pg'] + cpts[op]['qg'] + [sum(cpts[op]['pv'])] for op in trd]) if trd else np.zeros((0, len(names)))
        sel = (pair_selection({k: [labels[op][f'y_star__{k}'] for op in trd] for k in dom_ok}, X, names, dom_ok, pcrit=pcrit,
                              gid=[cpts[op]['group_id'] for op in trd], B=BOOT_B, rng=rng_of(11)) if len(dom_ok) >= 2 and len(trd) else dict(table=[], selected=None))
        low = [k for k in kept if k not in dom_ok]                                          # §4.2 madde 3: κ başına (ikincil) taban çizgisinin yedek değişkeni
        fbf = fallback_features(cpts, TR) if low else {}
        fallback = {}
        for k in low:
            ks = [op for op in sorted(TR) if f'{op}|{k}' in C and labels[op][f'y_star__{k}'] is not None]
            fallback[k] = best_single_var(np.array([fbf[op] for op in ks]), FB_NAMES, [1 - labels[op][f'y_star__{k}'] for op in ks]) if ks else None
        crash_rate = n_crash() / max(n_tds, 1)
        crit = dict(flat_rate=(flat_rate, flat_rate >= 0.90), tests=all(v['pass_'] for v in T.values()), t15=all(per_k[k]['t15_incons'] == 0 for k in KIDS),
                    limiter=(lim_rate, lim_rate <= 0.05), floor=(len(kept), len(machines), len(kept) >= 3 and len(machines) >= 3),
                    pair=(sel['selected'], sel['selected'] is not None))
        freeze_cand = dict(                                                                 # §4.2 madde 5 alanları; on_kayit/ieee39_freeze.json = bu aday, kullanıcı/gate onayı ve --finalize-freeze sonrası
            status='candidate (pilot çıktısı; onay sonrası --finalize-freeze ile on_kayit/ieee39_freeze.json olur)', pilot_generator_version=V,
            kappa_set=kept, excluded_kappa=[k for k in KIDS if k not in kept], S_star=sel['selected'],
            crash_threshold=max(3, math.ceil(2 * crash_rate * FULL_BUDGET)),
            crash_threshold_basis=dict(crashes=n_crash(), n_tds=n_tds, rate=crash_rate, full_budget=FULL_BUDGET,
                                       rule='öneri (sözleşme yorumu: §10.4 eşiğin kuralını vermiyor): max(3, ⌈2 × oran × 75.000⌉); onaylayan --crash-threshold ile değiştirebilir'),
            crit_gen_by_kappa=cg, crit_gen_count_unit=COUNT_UNIT,
            p_crit_frozen={k: pcrit.get(k) for k in kept}, dominance_share={k: cg[k]['dominance_share'] for k in kept}, dominance_threshold=DOMINANCE_MIN,
            majority_machine_by_kappa={k: cg[k]['majority_machine'] for k in kept},
            fallback_variable_by_kappa={k: fallback.get(k) for k in kept}, fallback_candidates=FB_NAMES,
            fallback_variable_note=('sözleşme yorumu: yedek değişken (adı) dondurulur; eşiği ve yönü tam üretimin eğitim bölmesinde yeniden seçilir (v0.2 §5.4 1(b)). '
                                    'Yedek P̂/Q̂ pilot noktaları için tek deterministik gürültülü WLS örneğinden (rng_of(12, i)) gelir; pilot SSE kaydı üretmez.'),
            pair_table=sel['table'], pair_candidates_kappa=dom_ok, pair_bootstrap=dict(B=BOOT_B, seed_key=[11], interval='%2,5–%97,5', units=['point', 'group']))
        jdump(freeze_cand, 'ieee39_freeze_candidate.json')
        rep.update(pilot=dict(kept_kappa=kept, excluded_kappa=[k for k in KIDS if k not in kept], dominance_ok_kappa=dom_ok, critical_machines=machines,
                              pair_selection=sel, fallback_variable_by_kappa=fallback, criteria=crit, go_to_user=not all(v if isinstance(v, bool) else v[-1] for v in crit.values()),
                              crash_rate=crash_rate, freeze_candidate_file='ieee39_freeze_candidate.json',
                              note='κ kümesi ve S* dondurma kaydıyla (on_kayit/ieee39_freeze.json) kullanıcı/gate kararından sonra donar'))
    else:
        s_ok = all(per_k[k]['solver_ok'] for k in S_STAR)
        crit = dict(flat_rate=(flat_rate, flat_rate >= 0.90), tests=all(v['pass_'] for v in T.values()), limiter=(lim_rate, lim_rate <= 0.05),
                    solver={k: per_k[k]['solver_ok'] for k in KIDS}, t15={k: per_k[k]['t15_incons'] == 0 for k in KIDS})
        rep.update(criteria=crit, primary_analysis='yapılabilir' if s_ok else 'yapılamadı (S*\'teki bir κ çözücü ölçütünü geçmedi; §10.3 yedek)',
                   secondary_kappa=[k for k in KIDS if per_k[k]['solver_ok']])
    jdump(rep, 'report.json'); runlog('done', n_tds=n_tds)
    log('ÖZET', 'TDS', n_tds, json.dumps(rep.get('pilot', {}).get('criteria', rep.get('criteria')), default=str))
