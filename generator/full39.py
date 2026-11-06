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
import os, sys, json, time, math, platform, subprocess, itertools, re, hashlib, numpy as np, psutil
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
# ---- H1 (plan IEEE39_DAGITIK_URETIM_PLANI.md §5, D-1): dağıtık kipler ve --ext. Bir EKLEMEDİR: bu bayraklardan hiçbiri verilmezse yukarıdaki ve aşağıdaki tek koşu
#      kipleri (--pilot, --full, --dry, --finalize-freeze) eskisiyle aynı davranır (ana kip kuru çalıştırması bit düzeyinde aynı kalmalıdır; kart §2 Kod satırı).
#   --ext                  ek 60 grup (kimlik 60–119, bölme tohumu 20261107, koşu anahtarları 105/106/108/109) → runs/ieee39_full_v1_ext[_dry|_smoke]_<sürüm8>/ (kart §2)
#   --smoke                (yalnız --ext ile) 1 ek eğitim grubu (en yüksek α bandındaki ilk) → runs/ieee39_full_v1_ext_smoke_<sürüm8>/
#   --shard K --shard-plan P.json --step P1|P2|P3|P4     Makine K'nın parçası → runs/<koşu>_parca<K>/ ; adım sonunda phase_done_<adım>.json (dosya listesi + SHA-256)
#   --sync Y1|Y2|Y3 --shard K --shard-plan P.json --parts D1 D2 …   eşitleme (TDS yok): deterministik sync_Y<n>.json (K = bu makinenin parçası; Mk1'de ayrıca pay_<n>.json)
#   --pay --shard 1 --shard-plan P.json --parts D1 D2 …            BEKLIYOR sonrası pay yeniden dağıtımı (yalnız Mk1; TDS yok): pay_<n>.json
#   --pay-file F           P adımlarında (Mk1'in pay_<n>.json'u): bütçe ve çökme payı; yoksa plan paylarından başlangıç payı
#   --merge --shard-plan P.json --parts D1 D2 …                    birleştirme (Mk1; TDS yok) → runs/<koşu>/ (tek koşu kodu aynı dosyalardan etiket/test/raporu yeniden üretir)
#   --mark-done main|ext|ext_smoke                                 birleşik/duman klasörü için phase_done_<ad>.json (report.json + audit.json geçtiyse; TDS yok)
#   --groups g1,g2 --run-root ieee39_f1b_<ad>   (F1b, plan §6.1; yalnız --full, --ext/--smoke/--dry olmadan): koşu yalnız bu EĞİTİM gruplarıyla (pilot dışı) ve ÜRETİM DIŞI çıktı köküyle
#                          runs/<ad>[_parca<K>]/ koşar; kök adı ieee39_f1b_ ile başlamalı (ieee39_full_v1… reddedilir); manifestte run_root ve groups_subset; parça planı bu alt kümeye göre doğrulanır
#   Çıkış kodları: 0 temiz; 75 BEKLIYOR (bütçe ya da çökme payı doldu: BEKLIYOR.json); 76 eşitleme için parçalar henüz tamam değil; öteki ≠ 0 = durdu/HALT.
EXT = '--ext' in sys.argv; SMOKE = '--smoke' in sys.argv
RUN_ROOT = argval('--run-root', ''); GROUPS_ARG = argval('--groups', '')
SHARD_K = argval('--shard', 0); SHARD = SHARD_K > 0
STEP = argval('--step', ''); SYNC = argval('--sync', ''); MERGE = '--merge' in sys.argv; PAYCMD = '--pay' in sys.argv; MARK = argval('--mark-done', '')
KOFF = 100 if EXT else 0                              # koşu düzeyi anahtarlar: ana 8/9/5/6, ek 108/109/105/106 (kart §2); nokta düzeyi anahtarlar (1, gid, …) değişmez
EXT_SPLIT_SEED, EXT_GID0 = 20261107, 60
EXT_SPLIT_SHA = '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04'    # on_kayit/split_assignment_ieee39_ext.json (kart §2)
SPLIT_FILE_RUN = os.path.normpath(os.path.join(ROOT, '..', 'on_kayit', 'split_assignment_ieee39_ext.json')) if EXT else g.SPLIT_FILE
SPLIT_SHA_RUN, SPLIT_SEED_RUN = (EXT_SPLIT_SHA, EXT_SPLIT_SEED) if EXT else (g.SPLIT_SHA, g.SPLIT_SEED)
EXT_FROZEN = {'on_kayit/IEEE39_VERI_SOZLESMESI.md': '35e7810f', 'on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md': '3de0e469',      # kart §3 (b) değişmezlik kaydı
              'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5.md': 'ed7ebe68a410c036a7e4fc4642ad8deae9840683cda53091dcc3f851370059dc',
              'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5a.md': 'f0ed157c89f4418b3912fd9229ff9a222e0efd6a4b6df824202edc2ef59c8937'}
if EXT or SHARD or MERGE or RUN_ROOT:
    _base = f'ieee39_full_v1_ext_{V8}' if EXT else 'ieee39_full_v1'
    if RUN_ROOT: _base = RUN_ROOT                     # F1b: üretim dışı kök (h1_validate adı denetler)
    elif DRY: _base = f'ieee39_full_v1_ext_dry_{V8}'
    elif SMOKE: _base = f'ieee39_full_v1_ext_smoke_{V8}'
    RUN_NAME = _base                                  # birleşik koşu klasörü adı; parça: <ad>_parca<K>
    OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', f'{RUN_NAME}_parca{SHARD_K}' if SHARD else RUN_NAME))
else: RUN_NAME = os.path.basename(OUT)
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
def stop_or_wait(reason, **kw):
    """Tek koşuda stop() ile aynı. Parça kipinde (H1) bütçe ya da çökme payı dolunca durmaz, BEKLIYOR yazar (çıkış 75); öteki nedenler yine durdurur."""
    if SHARD and reason in ('budget', 'crash_limit'): bekliyor('budget' if reason == 'budget' else 'crash', **kw)
    stop(reason, **kw)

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
        if MERGE: raise RuntimeError(f'birleştirme: {outname} içinde {len(todo)} iş eksik ({[j[0] for j in todo[:3]]}); birleştirme TDS koşmaz')
        stage = [sum(tds_of(r) for r in done.values())] if tds_of else None
        used = (lambda: Ctx.n_tds + stage[0]) if tds_of else None
        if used and used() > TDS_BUDGET: stop_or_wait('budget', stage=outname, n=len(done), tds=used())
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
                    ex.shutdown(wait=False, cancel_futures=True); stop_or_wait(why, n=len(done), tds=used() if used else None, free_commit_gb=round(fc, 2), rss_gb=round(mem_gb(), 2), mem_limit_gb=round(MEM_LIMIT_GB, 2))
            ex.shutdown()
        except BrokenProcessPool as e:
            runlog('crash', where=outname, note=str(e), remaining=len([j for j in jobs if j[0] not in done]))
            log('ÇÖKME', outname, n_crash())
            if n_crash() >= Ctx.crash_limit: stop_or_wait('crash_limit', n=n_crash())
            continue
        missing = [j[0] for j in jobs if j[0] not in done]
        if missing: raise RuntimeError(f'{outname}: iş anahtarları sonuçlarda yok: {missing[:5]}')

def n1_subset(n1_pts, groups):
    """N-1 CCT alt kümesi: bölmelere grup sayısıyla orantılı (en büyük kalan); bütün κ'lar için ortak (§10.2)."""
    order = ['train', 'val', 'cal', 'test']; ng = {s: sum(G['split'] == s for G in groups) for s in order}
    raw = {s: N_N1_CCT * ng[s] / len(groups) for s in order}; n = {s: int(raw[s]) for s in order}
    for s in sorted(order, key=lambda s: (-(raw[s] - n[s]), order.index(s)))[:N_N1_CCT - sum(n.values())]: n[s] += 1
    rng = rng_of(KOFF + 8); out = []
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

# ======================================================================================================================================================
# H1 BLOĞU — dağıtık kipler (plan §5). Yukarıdaki H1 bayrakları verilmedikçe hiçbir şey çalıştırmaz; tek koşu akışı (aşağıdaki __main__) bu blokla değişmedi.
# Yöntem: küresel kararlar (durdurma, rastgele seçim, test listeleri) tek koşudaki AYNI girdilerle ve AYNI tohumla (rng_of anahtarları değişmez) eşitleme
# noktalarında (Y1–Y3) yeniden hesaplanır; işler aramanın/noktanın makinesinde koşar; birleştirmede tek koşu akışı tamamlanmış dosyalar üzerinde
# "sürdürme" olarak çalışır (etiket, test ve rapor böylece tek koşu koduyla, kopyasız üretilir; pmap'te eksik iş varsa birleştirme hata verir, TDS koşmaz).
#
# Parça planı şeması (on_kayit/ieee39_shard_plan.json; H2'de dondurulur, burada yalnız okunur; sözleşme yorumu: plan §10 şemayı belirtmiyor):
#   {"schema": "ieee39_shard_plan/1", "n_machines": 4, "github": {"1": "<kullanıcı>", …},
#    "runs": {"main": {"1": [gid, …], "2": […], …}, "ext": {…}}}      her koşunun grupları makinelere ayrık ve tam bölünür; pay = grup sayısı / toplam
# Parça klasörleri: runs/<koşu>_parca<K>/ ; adım sonunda phase_done_<adım>.json = {dosya adı: SHA-256} (yalnız veri dosyaları: phase_done_*, BEKLIYOR*, HALT,
#   stop.json, audit.json, compare_*, pay_*, HEARTBEAT, MAKINE_TAMAM listeye girmez) + n_tds, crashes, pay (bütçe/çökme tavanı).
# Pay dosyası pay_<n>.json (yalnız Mk1 yazar; n = artan sıra): {run, shard_plan_sha, run_budget, crash_limit, usage, waiting, recipients, prev_budget_cap, reserved, budget_cap{K}, crash_cap{K}, decision, self_sha}.
#   Başlangıç (pay dosyası yok): ⌊bütçe × pay_K⌋ ve max(1, ⌊t × pay_K⌋). Parça tavana gelince BEKLIYOR.json (kind budget|crash) yazar, çıkış 75. Yeniden dağıtım (compute_caps):
#   * KOŞAN makinenin tavanı hiç düşürülmez; rezervasyonu max(verilmiş tavan, bilinen kullanım). Bekleyen (BEKLIYOR.json kind budget|crash ve yürürlükteki tavan tükenmiş) ya da boşta (bariyerde: phase_done_P<n> var,
#     Mk1'in sync_Y<n>.json'u yok; ya da P4 bitti) makine rezervasyonunu kullanıma indirir. Başka türde BEKLIYOR işareti (örn. bekleme zaman aşımı) pay işareti SAYILMAZ.
#   * Serbest bütçe = bütçe − rezervasyonlar; YALNIZ alıcılara (BEKLIYOR işaretli makineler; eşitlemede hepsi) paylarıyla orantılı ⌊serbest × pay_K / Σpay_alıcı⌋ dağıtılır, yuvarlama kalıntısı en büyük paylı
#     alıcıya verilir (kayıp yok). Bütçe tavanı K = kullanım_K + dağıtılan; alıcı olmayan bekleyen/boşta: tavan = kullanım. Çökme tavanı alıcıda çökme_K + max(1, ⌊(t − toplam çökme) × pay_K⌋), öteki aynen.
#   * Hiç koşan makine yok ve serbest bütçe 0 ise ilk alıcıya TEK iş payı (kullanım+1) verilir (tek koşudaki 'aşılınca dur'). Toplam aşım ≤ makine sayısı × bir iş; karar YALNIZ toplam kullanım > bütçe
#     (budget) ya da toplam çökme ≥ t (crash_limit) olduğunda verilir. Tavan = kullanım ise BEKLIYOR çözülmez (yalnız kullanım < tavan çözer).
# Sürücü, eşitlemede diğer parçaları "phase_done_<adım>.json'ın eklendiği commit"ten dışa aktarılmış klasörler olarak verir (--parts); böylece hızlı bir makinenin
#   sonraki adımları SHA denetimini bozmaz. Eşitleme yalnız adıma ait veri dosyalarının SHA'sını denetler (run_log vb. büyümeye devam eder).
PLAN_SCHEMA = 'ieee39_shard_plan/1'
PLAN_OWNER, PLAN_SHA, PLAN_INFO, MERGE_INFO, MERGE_SYNC = {}, None, None, {}, {}
RUN_BUDGET = None; PAY_SEQ = 0
EXIT_WAIT, EXIT_SYNC = 75, 76
DATA_EXCL = ('phase_done_', 'BEKLIYOR', 'HALT', 'stop.json', 'audit.json', 'compare_', 'pay_', 'HEARTBEAT', 'MAKINE_TAMAM')
SYNC_NEEDS = {1: ['manifest.json', 's1.json', 's2_flat.jsonl', 's3_nbrs.json', 's3_flat.jsonl'],
              2: ['manifest.json', 's4_cct.jsonl', 'sync_Y1.json'],
              3: ['manifest.json', 's1.json', 's2_flat.jsonl', 's3_nbrs.json', 's3_flat.jsonl', 's4_cct.jsonl', 's5_refine.jsonl', 'sync_Y1.json', 'sync_Y2.json']}
OPTIONAL_INPUTS = ('s5_refine.jsonl', 's4_cct.jsonl')               # eşitleme girdisi olup küçük parçalarda hiç oluşmayabilen dosyalar
MANIFEST_COMMON = ('generator_version', 'gen_core39_sha', 'freeze_sha', 'shard_plan_sha', 'split_sha', 'split_seed', 'python', 'andes', 'numpy', 'blas_threads', 'run_name', 'ext',
                   'mode', 'case_sha', 'feature_schema_sha', 'seed', 'run_keys', 'kappa', 's_star', 'run_budget', 'crash_limit', 'run_root', 'groups_subset')   # plan §5.3: dört parçada aynı olmalı
V = g.code_version(['gen_core39.py', 'full39.py'])      # __main__ aynı değeri yeniden hesaplar

def jl_tol(path):
    """jsonl oku; yazılmakta olan son satır bozuksa atla (Mk1'in çalışan parçasını okuyan --pay için)."""
    out = []
    if not os.path.exists(path): return out
    for l in open(path, encoding='utf-8'):
        try: out.append(json.loads(l))
        except ValueError: pass
    return out
def jload_abs(path): return json.load(open(path, encoding='utf-8'))
def jl_abs(path): return [json.loads(l) for l in open(path, encoding='utf-8')] if os.path.exists(path) else []
def parts_arg():
    if '--parts' not in sys.argv: return []
    i = sys.argv.index('--parts') + 1; out = []
    while i < len(sys.argv) and not sys.argv[i].startswith('--'): out.append(sys.argv[i]); i += 1
    return out
def natkey(s): return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s)]
def gid_of_key(key):
    m = re.match(r'g(\d+)_', key)
    if not m: sys.exit(f'iş anahtarından grup kimliği okunamadı: {key}')
    return int(m.group(1))

def run_groups():
    """Koşunun grupları: ana kipte g.split_assignment() (değişmedi); --ext'te tohum 20261107, kimlik +60 (IEEE14 full.py --ext ile aynı düzen)."""
    if not EXT: return g.split_assignment()
    main_ids = {G['group_id'] for G in g.split_assignment()}
    gs = [dict(G, group_id=G['group_id'] + EXT_GID0) for G in g.split_assignment(EXT_SPLIT_SEED)]
    if main_ids & {G['group_id'] for G in gs}: sys.exit('ek grup kimlikleri ana gruplarla çakışıyor')
    return gs

def subset_groups(groups):
    """F1b (plan §6.1): --groups ile koşunun grup alt kümesi. Yalnız eğitim bölmesi ve PİLOT DIŞI gruplar (test/kalibrasyon/doğrulama grubu açılmaz); yoksa grupların tamamı."""
    if not GROUPS_ARG: return groups
    want = [int(x) for x in GROUPS_ARG.split(',') if x.strip()]
    ids = {G['group_id'] for G in groups}
    pilot = {G['group_id'] for b in range(3) for G in [x for x in groups if x['split'] == 'train' and x['band'] == b][:PILOT_GROUPS_PER_BAND]}
    bad = [x for x in want if x not in ids or x in pilot or [G for G in groups if G['group_id'] == x][0]['split'] != 'train']
    if bad or not want or len(set(want)) != len(want): sys.exit(f'--groups: yalnız koşunun pilot dışı EĞİTİM grupları (yinelenmeden) verilebilir; geçersiz: {bad}')
    return [G for G in groups if G['group_id'] in set(want)]

def h1_validate():
    """Bayrak birleşimleri. Hiçbir H1 bayrağı yoksa hiçbir şey yapmaz."""
    if not (EXT or SHARD or MERGE or SYNC or PAYCMD or MARK or SMOKE or STEP or RUN_ROOT or GROUPS_ARG): return
    if bool(RUN_ROOT) != bool(GROUPS_ARG): sys.exit('--run-root ve --groups birlikte verilmeli (F1b)')
    if RUN_ROOT and (not re.fullmatch(r'ieee39_f1b_[A-Za-z0-9_.\-]+', RUN_ROOT) or EXT or SMOKE or DRY or MODE != 'full' or MARK):
        sys.exit('--run-root yalnız --full ile (--ext/--smoke/--dry/--mark-done olmadan) ve ieee39_f1b_<ad> biçiminde (üretim adları ieee39_full_v1… reddedilir)')
    if MARK and MODE != 'full': sys.exit('--mark-done yalnız --full ile')
    if EXT and MODE != 'full': sys.exit('--ext yalnız --full ile')
    if SMOKE and not EXT: sys.exit('--smoke yalnız --ext ile (kart §2 ön koşul 3)')
    if STEP and (STEP not in ('P1', 'P2', 'P3', 'P4') or not SHARD): sys.exit('--step P1|P2|P3|P4 ve --shard K birlikte verilmeli')
    if SHARD and not (STEP or SYNC or PAYCMD): sys.exit('--shard K ile --step, --sync ya da --pay verilmeli')
    if SYNC and (SYNC not in ('Y1', 'Y2', 'Y3') or not SHARD or STEP or MERGE or PAYCMD): sys.exit('--sync Y1|Y2|Y3 yalnız --shard K ve --parts ile')
    if PAYCMD and (SHARD_K != 1 or STEP or MERGE or SYNC): sys.exit('--pay yalnız Makine 1 için (--shard 1)')
    if MARK and (MARK not in ('main', 'ext', 'ext_smoke') or (MARK == 'main') == EXT or (MARK == 'ext_smoke') != SMOKE or DRY or SHARD or MERGE): sys.exit('--mark-done main | --ext ile ext | --ext --smoke ile ext_smoke')
    if (SHARD or MERGE or SYNC or PAYCMD) and (MODE != 'full' or DRY or SMOKE): sys.exit('parça/birleştirme kipleri yalnız --full, kuru olmayan, duman olmayan koşuda')
    if (SHARD or MERGE) and not argval('--shard-plan', ''): sys.exit('--shard-plan <json> gerekli')
    if (MERGE or SYNC or PAYCMD) and not parts_arg(): sys.exit('--parts <parça klasörleri> gerekli')
    if MERGE and SHARD: sys.exit('--merge ile --shard birlikte verilmez')
    if GROUPS_ARG: subset_groups(run_groups())                  # geçersiz alt küme hiçbir klasör/manifest yaratmadan reddedilir

def load_shard_plan(path, groups):
    if not path or not os.path.exists(path): sys.exit(f'parça planı yok: {path}')
    pl = json.load(open(path, encoding='utf-8'))
    if pl.get('schema') != PLAN_SCHEMA: sys.exit(f"parça planı şeması {PLAN_SCHEMA} değil")
    n = int(pl['n_machines']); run = pl['runs']['ext' if EXT else 'main']; owner = {}; by = {}
    for k in range(1, n + 1):
        gl = [int(x) for x in run[str(k)]]; by[k] = sorted(gl)
        for gid in gl:
            if gid in owner: sys.exit(f'parça planında grup {gid} iki makinede')
            owner[gid] = k
    if set(owner) != {G['group_id'] for G in groups}: sys.exit('parça planındaki gruplar koşunun gruplarıyla eşleşmiyor (her grup tam bir makinede olmalı)')
    return dict(n=n, sha=g.file_sha(path), owner=owner, by_machine=by, github=pl.get('github', {}), n_groups=len(owner))

def plan_globals(groups):
    global PLAN_INFO, PLAN_OWNER, PLAN_SHA
    PLAN_INFO = load_shard_plan(argval('--shard-plan', ''), groups); PLAN_OWNER, PLAN_SHA = PLAN_INFO['owner'], PLAN_INFO['sha']

def owner_of_op(op): return PLAN_OWNER[gid_of_key(op)]

def h1_ext_checks():
    """Kart §2 Kod satırı: ek sürüm generator/v39_ext/<sürüm8>/ altında arşivlenmiş olmalı; §3 (b) dondurulmuş tanımlar değişmemiş olmalı."""
    arch = os.path.join(ROOT, 'v39_ext', V8, 'full39.py')
    if not os.path.exists(arch) or open(arch, 'rb').read() != open(os.path.abspath(__file__), 'rb').read():
        sys.exit(f'--ext sürümü arşivlenmemiş ya da arşiv farklı: {arch} (full39.py\'nin bu sürümü generator/v39_ext/{V8}/ altına kopyalanmalı)')
    for rel, pre in EXT_FROZEN.items():
        p = os.path.join(ROOT, '..', rel)
        if not os.path.exists(p) or not g.file_sha(p).startswith(pre): sys.exit(f'dondurulmuş belge değişmiş ya da yok: {rel}')
    if not DRY and not SHARD and not MERGE:               # tek makineli ek koşu/duman: kart §2 ön koşulları (parça kipinde sürücü main'deki varlığı denetler)
        need = [os.path.join(ROOT, '..', 'runs', 'ieee39_full_v1', 'phase_done_main.json')]
        if not SMOKE: need.append(os.path.join(ROOT, '..', 'runs', f'ieee39_full_v1_ext_smoke_{V8}', 'phase_done_ext_smoke.json'))
        miss = [p for p in need if not os.path.exists(p)]
        if miss: sys.exit(f'ek koşu ön koşulu eksik (kart §2): {miss}')

def h1_manifest_fields():
    d = dict(run_name=RUN_NAME, ext=EXT, run_budget=RUN_BUDGET if (SHARD or MERGE) else TDS_BUDGET, run_root=RUN_ROOT or None,
             groups_subset=[int(x) for x in GROUPS_ARG.split(',')] if GROUPS_ARG else None)
    if SHARD or MERGE: d.update(shard_plan_sha=PLAN_SHA)
    if SHARD: d.update(shard=SHARD_K, shard_groups=PLAN_INFO['by_machine'][SHARD_K])
    if EXT: d.update(ext_split_seed=EXT_SPLIT_SEED, ext_gid0=EXT_GID0, frozen_defs=dict(EXT_FROZEN), archived_version=V8)
    return d

# ---------------------------------------------------------------- parça: TDS sayımı, BEKLIYOR, pay
def tds_by_file():
    """Parçanın dosya başına TDS sayısı (tek koşunun n_tds sayımıyla aynı birimler; T13 için t13_runs.jsonl sayılır, t13_repro.jsonl sayılmaz)."""
    return {'s2_flat.jsonl': sum('flat_exit' in r for r in jl_tol(P('s2_flat.jsonl'))), 's3_flat.jsonl': sum('flat_exit' in r for r in jl_tol(P('s3_flat.jsonl'))),
            's4_cct.jsonl': sum(r['n_tds'] for r in jl_tol(P('s4_cct.jsonl'))), 's5_refine.jsonl': sum(r['refine_tds'] for r in jl_tol(P('s5_refine.jsonl'))),
            's6_settle.jsonl': sum(r['n_tds'] for r in jl_tol(P('s6_settle.jsonl'))), 't13_runs.jsonl': sum(r['n_tds'] for r in jl_tol(P('t13_runs.jsonl'))),
            't15_runs.jsonl': sum(len(r['probes']) for r in jl_tol(P('t15_runs.jsonl')))}
def part_tds_total(): return sum(tds_by_file().values())
def n_crash_tol(): return sum(r.get('event') == 'crash' for r in jl_tol(P('run_log.jsonl')) if 'pid' in r)

def bekliyor(kind, **kw):
    """Pay doldu (plan §3): BEKLIYOR.json yaz, temiz çık (75). Karar (yeniden paylaştırma ya da koşu durdurma) Mk1 sürücüsünündür."""
    b = dict(kind=kind, machine=SHARD_K, step=STEP, run=RUN_NAME, shard_plan_sha=PLAN_SHA, n_tds=part_tds_total(), crashes=n_crash(), budget_cap=TDS_BUDGET,
             crash_cap=Ctx.crash_limit, pay_seq=PAY_SEQ, run_budget=RUN_BUDGET, time=time.strftime('%Y-%m-%d %H:%M:%S'), detail=kw)
    jdump(b, 'BEKLIYOR.json'); runlog('bekliyor', kind=kind, n_tds=b['n_tds'], crashes=b['crashes'], budget_cap=TDS_BUDGET, crash_cap=Ctx.crash_limit)
    print(f"BEKLIYOR: {kind} payı doldu (TDS {b['n_tds']}/{TDS_BUDGET}, çökme {b['crashes']}/{Ctx.crash_limit}); Mk1'den yeni pay beklenir", flush=True); sys.exit(EXIT_WAIT)

def pay_body_sha(pay): return hashlib.sha256(json.dumps({k: v for k, v in pay.items() if k != 'self_sha'}, sort_keys=True, default=g._jdef).encode('utf-8')).hexdigest()
def read_pay(path):
    pay = json.load(open(path, encoding='utf-8'))
    if pay.get('self_sha') != pay_body_sha(pay): sys.exit(f'pay dosyası bozuk (self_sha): {path}')
    return pay

def bekliyor_cozulur(kind, used, cap_b, crashes, cap_c):
    """BEKLIYOR yalnız GERÇEK artışta çözülür: bütçe türünde kullanım < tavan, çökme türünde çökme < tavan (tavan = kullanım ise çözülmez). Başka tür pay işareti değildir (False)."""
    return (kind == 'budget' and used < cap_b) or (kind == 'crash' and crashes < cap_c)

def h1_prepare():
    """Parça/birleştirme: planı yükle; parça kipinde bütçe ve çökme tavanını (pay dosyası ya da plan payı) kur; BEKLIYOR işaretini denetle."""
    global TDS_BUDGET, RUN_BUDGET, PAY_SEQ
    plan_globals(subset_groups(run_groups())); RUN_BUDGET = TDS_BUDGET
    if not SHARD: return
    if SHARD_K not in PLAN_INFO['by_machine']: sys.exit(f'parça planında makine {SHARD_K} yok')
    if os.path.exists(P(f'phase_done_{STEP}.json')): print(f'{STEP} zaten tamam (phase_done_{STEP}.json)'); sys.exit(0)      # run_log'a hiçbir şey yazmadan (manifest SHA'ları bozulmaz)
    share = len(PLAN_INFO['by_machine'][SHARD_K]) / PLAN_INFO['n_groups']
    cap_b, cap_c = math.floor(RUN_BUDGET * share), max(1, math.floor(RUN_CRASH_LIMIT * share))
    pf = argval('--pay-file', '')
    if pf:
        pay = read_pay(pf)
        if pay['run'] != RUN_NAME or pay['shard_plan_sha'] != PLAN_SHA or pay['run_budget'] != RUN_BUDGET or pay['crash_limit'] != RUN_CRASH_LIMIT: sys.exit(f'pay dosyası bu koşuya/plana ait değil: {pf}')
        PAY_SEQ = int(pay['seq']); cap_b, cap_c = int(pay['budget_cap'][str(SHARD_K)]), int(pay['crash_cap'][str(SHARD_K)])
        if pay.get('decision'): os.makedirs(OUT, exist_ok=True); stop(pay['decision'], pay_seq=PAY_SEQ, note='pay dosyası koşunun durduğunu bildiriyor')
    TDS_BUDGET, Ctx.crash_limit = cap_b, cap_c
    bk = P('BEKLIYOR.json')
    if os.path.exists(bk):
        b = jload('BEKLIYOR.json'); ok = bekliyor_cozulur(b['kind'], part_tds_total(), TDS_BUDGET, n_crash_tol(), Ctx.crash_limit)
        if PAY_SEQ <= int(b.get('pay_seq', 0)) or not ok:
            print(f"BEKLIYOR sürüyor ({b['kind']}): tavan kullanımın ÜSTÜNE çıkmadı (kullanım {part_tds_total()}, tavan {TDS_BUDGET}, çökme {n_crash_tol()}/{Ctx.crash_limit}); Mk1'den yeni pay_<n>.json gerekli (--pay-file); TDS koşulmadı", flush=True); sys.exit(EXIT_WAIT)
        os.replace(bk, P(f'BEKLIYOR_cozuldu_{PAY_SEQ}.json')); runlog('bekliyor_resolved', pay_seq=PAY_SEQ, budget_cap=TDS_BUDGET, crash_cap=Ctx.crash_limit)

def is_data_file(name): return os.path.isfile(P(name)) and not name.startswith(DATA_EXCL)
def prefix_sha(path, size):
    """Dosyanın ilk `size` baytının SHA-256'sı (dosya kısaysa None)."""
    h = hashlib.sha256(); left = size
    with open(path, 'rb') as f:
        while left > 0:
            b = f.read(min(left, 1 << 20))
            if not b: return None
            h.update(b); left -= len(b)
    return h.hexdigest()
def prefix_ok(path, size, sha, name, strict=False):
    """B1: sonraki adımlar .jsonl dosyalarına EKLER (örn. P3, s4_cct.jsonl'a): P ADIMI SÜRDÜRMESİNDE (need_sync) kaydedilen ilk `size` baytın SHA'sı değişmemeli (strict=False; .jsonl dışı dosyalar boyut dahil aynı).
    Eşitleme/birleştirme okumasında (verify_part) dosya tam kaydedilen hâlde olmalı (strict=True: boyut eşit + SHA)."""
    if not os.path.exists(path): return False
    cur = os.path.getsize(path)
    if cur < size or (cur > size and (strict or not name.endswith('.jsonl'))): return False
    return prefix_sha(path, size) == sha
def write_phase_done(step):
    n_tds = part_tds_total(); runlog('phase_done', step=step, n_tds=n_tds, crashes=n_crash())
    files = {f: g.file_sha(P(f)) for f in sorted(os.listdir(OUT)) if is_data_file(f)}; sizes = {f: os.path.getsize(P(f)) for f in files}
    jdump(dict(step=step, run=RUN_NAME, ext=EXT, shard=SHARD_K, shard_plan_sha=PLAN_SHA, groups=[G['group_id'] for G in groups_run], generator_version=V, n_tds=n_tds,
               crashes=n_crash(), budget_cap=TDS_BUDGET, crash_cap=Ctx.crash_limit, pay_seq=PAY_SEQ, max_worker_rss_gb=round(MAX_RSS[0], 3), max_worker_private_gb=round(MAX_PRIV[0], 3),
               time=time.strftime('%Y-%m-%d %H:%M:%S'), files=files, sizes=sizes), f'phase_done_{step}.json')
    print(f'{step} tamam: TDS {n_tds}, çökme {n_crash()}, dosya {len(files)}', flush=True)

def verify_part(dirp, step, only=None):
    """phase_done_<adım>.json'ı oku ve listelediği dosyaların SHA-256'sını doğrula (only: yalnız bu adlar). Yoksa None; uyuşmazlıkta durdurur."""
    f = os.path.join(dirp, f'phase_done_{step}.json')
    if not os.path.exists(f): return None
    pd = jload_abs(f)
    for name in (only if only is not None else pd['files']):
        if name not in pd['files']:
            if name in OPTIONAL_INPUTS and not os.path.exists(os.path.join(dirp, name)): continue          # parçada hiç kayıt yoksa dosya hiç oluşmaz (örn. θ'yı kesen arama yok → s5_refine.jsonl)
            sys.exit(f'{f}: {name} manifestte yok')
        p = os.path.join(dirp, name)
        if 'sizes' in pd:
            if not prefix_ok(p, pd['sizes'][name], pd['files'][name], name, strict=True): sys.exit(f'SHA uyuşmazlığı ya da dosya yok: {p} ({step}; ilk {pd["sizes"][name]} bayt)')
        elif not os.path.exists(p) or g.file_sha(p) != pd['files'][name]: sys.exit(f'SHA uyuşmazlığı ya da dosya yok: {p} ({step})')
    return pd

def load_parts(step, dirs, only=None):
    by, missing = {}, []
    for d in dirs:
        d = os.path.normpath(d); pd = verify_part(d, step, only)
        if pd is None: missing.append(d); continue
        if pd['shard'] in by: sys.exit(f"aynı makine numarası iki parçada: {pd['shard']}")
        if pd['shard_plan_sha'] != PLAN_SHA or pd['run'] != RUN_NAME: sys.exit(f'parça başka bir koşuya/plana ait: {d}')
        by[pd['shard']] = dict(dir=d, pd=pd)
    if len(by) + len(missing) != PLAN_INFO['n']: sys.exit(f"--parts {len(by) + len(missing)} klasör verdi; plan {PLAN_INFO['n']} makine istiyor")
    return by, missing

def check_manifests(by):
    """Plan §5.3: generator_version, gen_core39_sha, freeze_sha, shard_plan_sha, split_sha, python, andes, numpy, blas_threads (+ koşu kimliği alanları) dört parçada aynı."""
    mans = {k: jload_abs(os.path.join(by[k]['dir'], 'manifest.json')) for k in sorted(by)}; k0 = min(mans)
    for k, m in mans.items():
        for fld in MANIFEST_COMMON:
            a_, b_ = m.get(fld), mans[k0].get(fld)
            if fld == 'blas_threads': a_, b_ = (a_ or {}).get('effective'), (b_ or {}).get('effective')      # preset_overridden makineye özgü olabilir; etkin değerler aynı olmalı
            if fld not in m or a_ != b_: sys.exit(f'manifest uyuşmazlığı: {fld} (makine {k} ≠ makine {k0})')
        if m.get('shard') != k or m.get('shard_groups') != PLAN_INFO['by_machine'][k] or by[k]['pd']['groups'] != PLAN_INFO['by_machine'][k]: sys.exit(f'makine {k} grupları parça planıyla uyuşmuyor')
    return mans

def collect_keyed(by, name, own_check=True):
    """Parçalardaki anahtarlı jsonl'ların birleşimi; yinelenen anahtar ya da başka makinenin grubuna ait anahtar hata."""
    out = {}
    for k in sorted(by):
        for r in jl_abs(os.path.join(by[k]['dir'], name)):
            if r['key'] in out: sys.exit(f"{name}: yinelenen anahtar {r['key']}")
            if own_check:
                gid = gid_of_key(r['search_key'] if name == 't15_runs.jsonl' else r['key'])
                if PLAN_OWNER[gid] != k: sys.exit(f"{name}: {r['key']} makine {k} dosyasında ama grubu makine {PLAN_OWNER[gid]}'nin")
            out[r['key']] = r
    return out

def pick_anchors(groups, cands, warn=True):
    """Tek koşu satırları 528–531: grup başına ilk N_DISPATCH arızasız geçen aday."""
    anchors = []
    for G in groups:
        ok = [p for p in cands if p['group_id'] == G['group_id'] and p['flat_ok']]; anchors += ok[:N_DISPATCH]
        if warn and len(ok) < N_DISPATCH: runlog('warn', msg=f"grup {G['group_id']} yalnız {len(ok)} geçerli çapa")
    return anchors

def assemble_global(by, groups):
    """Parçalardan küresel (adaylar, çapalar, komşular): tek koşu S2/S3 sonrası durumu; grup kimliği sırası korunur."""
    order = {G['group_id']: i for i, G in enumerate(groups)}; cands, nbrs = [], []
    for k in sorted(by):
        own = set(by[k]['pd']['groups']); cs = jload_abs(os.path.join(by[k]['dir'], 's1.json')); ns = jload_abs(os.path.join(by[k]['dir'], 's3_nbrs.json'))
        bad = [x['op_id'] for x in cs + ns if x['group_id'] not in own]
        if bad: sys.exit(f'makine {k} dosyasında başka makinenin grubuna ait noktalar: {bad[:3]}')
        cands += cs; nbrs += ns
    fl, fl3 = collect_keyed(by, 's2_flat.jsonl'), collect_keyed(by, 's3_flat.jsonl')
    cands.sort(key=lambda p: order[p['group_id']]); nbrs.sort(key=lambda p: order[p['group_id']])       # sıralama kararlı: grup içi sıra korunur
    for p in cands:
        if p['op_id'] not in fl: sys.exit(f"s2_flat.jsonl'de {p['op_id']} yok")
        p.update({k: v for k, v in fl[p['op_id']].items() if k != 'key'})
    anchors = pick_anchors(groups, cands, warn=False)
    for q in nbrs:
        if q['op_id'] not in fl3: sys.exit(f"s3_flat.jsonl'de {q['op_id']} yok")
        q.update({k: v for k, v in fl3[q['op_id']].items() if k != 'key'})
    return cands, anchors, nbrs

def own_points(warn=False, with_nbrs=True):
    """Parçanın kendi adayları, çapaları, komşuları (tek koşu satırları 526–541 ile aynı işlem)."""
    cands = jload('s1.json'); fl = {r['key']: r for r in jl_read('s2_flat.jsonl')}
    for p in cands: p.update({k: v for k, v in fl[p['op_id']].items() if k != 'key'})
    anchors = pick_anchors(groups_run, cands, warn=warn); nbrs = None
    if with_nbrs and os.path.exists(P('s3_nbrs.json')):
        nbrs = jload('s3_nbrs.json'); fl3 = {r['key']: r for r in jl_read('s3_flat.jsonl')}
        for q in nbrs: q.update({k: v for k, v in fl3[q['op_id']].items() if k != 'key'})
    return cands, anchors, nbrs

def own_C():
    """Parçanın kendi arama sonuçları: S4 + S5 bindirmesi (tek koşu satırları 569–574)."""
    C = {r['key']: r for r in jl_read('s4_cct.jsonl')}
    for c in C.values(): c['search_n'] = c['n_tds']
    for r in jl_read('s5_refine.jsonl'): r['search_n'] = C[r['key']]['search_n']; C[r['key']] = r
    return C

# ---------------------------------------------------------------- P adımları
def stage(fn, jobs, outname, tds_of=None):
    Ctx.n_tds = sum(v for f, v in tds_by_file().items() if f != outname)               # pmap bütçe denetimi: önceki dosyaların TDS'si + bu aşama
    return pmap(fn, jobs, outname, tds_of=tds_of)

def need_sync(n, prev):
    if not os.path.exists(P(f'phase_done_{prev}.json')): sys.exit(f'önce {prev} tamamlanmalı (phase_done_{prev}.json yok)')
    if not os.path.exists(P(f'sync_Y{n}.json')): sys.exit(f'önce eşitleme gerekli: --sync Y{n} (sync_Y{n}.json yok)')
    s = jload(f'sync_Y{n}.json')
    if s['run'] != RUN_NAME or s['shard_plan_sha'] != PLAN_SHA or s['generator_version'] != V: sys.exit(f'sync_Y{n}.json başka koşuya/plana/koda ait')
    for name in SYNC_NEEDS[n]:                                                          # B1: P3, Y2'nin girdisi s4_cct.jsonl'a EKLER; ilk kaydedilen baytın SHA'sı denetlenir (sürdürme)
        if name == 'manifest.json': continue
        grow = (n == 2 and name == 's4_cct.jsonl')                                     # YALNIZ Y2→P3 geçişinde s4_cct.jsonl büyüyebilir; ötekiler tam eşit
        if name not in s['inputs'][str(SHARD_K)]:                                      # eşitleme anında dosya yoktu (isteğe bağlı girdi): şimdi de olmamalı (P3'te oluşacak s4_cct hariç)
            if os.path.exists(P(name)) and not grow: sys.exit(f'sync_Y{n}.json girdisi değişmiş: {name} (eşitlemede yoktu)')
            continue
        if not prefix_ok(P(name), int(s['input_sizes'][str(SHARD_K)][name]), s['inputs'][str(SHARD_K)][name], name, strict=not grow): sys.exit(f'sync_Y{n}.json girdisi değişmiş: {name}')
    if s.get('decision'): sys.exit(f"DURDU: sync_Y{n} kararı {s['decision']}")
    return s

def step_P1():
    if not os.path.exists(P('s1.json')):
        with ProcessPoolExecutor(NPROC) as ex: res = list(ex.map(s1_job, groups_run))
        fails = [n for _, f in res for n in f]
        jdump(dict(failed_draws=len(fails), pf_calls_failed=int(sum(fails)), failed_pf_per_draw=fails,
                   fails_by_group={str(G['group_id']): f for G, (_, f) in zip(groups_run, res)}), 's1_pf.json')    # fails_by_group: birleştirmede küresel sıra için (ek alan; birleşik dosyada yok)
        jdump([p for r, _ in res for p in r], 's1.json')
    cands = jload('s1.json'); log('S1 aday', len(cands))
    stage(flat_job, [(p['op_id'], p) for p in cands], 's2_flat.jsonl', tds_of=lambda r: int('flat_exit' in r))
    cands, anchors, _ = own_points(warn=True, with_nbrs=False)                        # S3 arızasız sonuçları henüz tamam olmayabilir (sürdürme)
    if not os.path.exists(P('s3_nbrs.json')):
        with ProcessPoolExecutor(NPROC) as ex: nb = [q for r in ex.map(nbr_job, anchors) for q in r]
        jdump(nb, 's3_nbrs.json')
    nbrs = jload('s3_nbrs.json')
    stage(flat_job, [(q['op_id'], q) for q in nbrs], 's3_flat.jsonl', tds_of=lambda r: int('flat_exit' in r))
    cands, anchors, nbrs = own_points()
    a1_anch = [a for a in anchors if a['op_id'].endswith('_d0')]                      # tam üretim: grup başına ilk çapa (tek koşu satır 549)
    pmap(a1_job, [(a['op_id'], a) for a in a1_anch], 'a1_rows.jsonl')
    write_phase_done('P1')

def own_cpts(s1):
    _, anchors, nbrs = own_points(); byop = {p['op_id']: p for p in anchors + nbrs}
    return {op: byop[op] for op in s1['cpts_order'] if op in byop}, byop

def step_P2():
    s1 = need_sync(1, 'P1'); cpts, _ = own_cpts(s1)
    jobs = [(k, cpts[k.split('|')[0]], k.split('|')[1]) for k in s1['wave1'] if owner_of_op(k.split('|')[0]) == SHARD_K]
    stage(cct_job, jobs, 's4_cct.jsonl', tds_of=lambda c: c['n_tds'])                  # dalga 1 (D-2); s4_check yok: çözücü durdurması Y2'de küresel verilir
    write_phase_done('P2')

def step_P3():
    need_sync(2, 'P2'); s1 = jload('sync_Y1.json'); cpts, byop = own_cpts(s1)          # Y2 yalnız karar verir; listeler Y1'den
    jobs = [(k, cpts[k.split('|')[0]], k.split('|')[1]) for k in s1['search_keys'] if owner_of_op(k.split('|')[0]) == SHARD_K]
    C = stage(cct_job, jobs, 's4_cct.jsonl', tds_of=lambda c: c['n_tds'])             # P3'te s4_check kapalı (Y2 yerine geçer; plan §5.1)
    for c in C.values(): c['search_n'] = c['n_tds']
    rj = [(k, cpts[k.split('|')[0]], c) for k, c in C.items() if g.straddles(c, g.THETA) or g.straddles(c, g.THETA_S)]
    stage(refine_job, rj, 's5_refine.jsonl', tds_of=lambda r: r['refine_tds'])
    sj = []
    for op in s1['settle']:                                                           # A10 oturma işleri: üst çapanın makinesinde (komşu ile ebeveyn aynı grupta)
        if owner_of_op(op) != SHARD_K: continue
        q = byop[op]; sj.append((op, byop[q['parent_id']], dict(type='loadstep', pq=int(q['lstep'][0]), mw=q['event_mw'])
                                  if q['event_type'] == 'loadstep' else dict(type='n1', branch=q['event_branch'])))
    stage(settle_job, sj, 's6_settle.jsonl', tds_of=lambda r: r['n_tds'])
    write_phase_done('P3')

def step_P4():
    s3 = need_sync(3, 'P3'); s1 = jload('sync_Y1.json'); cpts, byop = own_cpts(s1); C = own_C(); t13 = s3['t13']; op13 = t13['op13']
    if op13:                                                                          # T13a (tek koşu satırları 591–603): her çapanın statik işi kendi makinesinde
        if not any(r['part'] == 'static_shard' for r in jl_read('t13_repro.jsonl')):
            pts = []
            for i, e in enumerate(t13['pk']):
                if e['owner'] != SHARD_K: continue
                a = byop[e['op']]; b = g.pf_point(dict(alpha=a['alpha'], lj=a['lj'], pv=a['pv']))
                pts.append(dict(idx=i, point=dict(op=e['op'], th=b['th'] == a['th'], V=b['V'] == a['V'], h=bool(np.array_equal(g.h_full(b), g.h_full(a))))))
            g.jsonl_append(P('t13_repro.jsonl'), dict(part='static_shard', shard=SHARD_K, points=pts))
        if owner_of_op(op13) == SHARD_K and not any(r['part'] == 'tds' for r in jl_read('t13_repro.jsonl')):
            R13 = stage(cct_job, [(f'{op13}|{kid}|repro', cpts[op13], kid) for kid in KIDS], 't13_runs.jsonl', tds_of=lambda c: c['n_tds'])
            for kid in KIDS:
                k = f'{op13}|{kid}'
                g.jsonl_append(P('t13_repro.jsonl'), dict(part='tds', key=k, kappa=kid, orig_probes=C[k]['cct_probes'][:C[k]['search_n']], repro_probes=R13[k + '|repro']['cct_probes']))
    mine = [j for j in s3['t15']['jobs'] if j['owner'] == SHARD_K]                    # T15 (tek koşu satırları 606–614): iş, aramanın makinesinde
    K = stage(t15_job, [(f"j{j['j']}", (j['key'], cpts[j['key'].split('|')[0]], g.kap_of(j['kappa']), j['tcl'], j['alt'], j['expect'])) for j in mine], 't15_runs.jsonl',
              tds_of=lambda r: len(r['probes']))
    if not os.path.exists(P('t15_probes.jsonl')):
        for j in mine: r = K[f"j{j['j']}"]; g.jsonl_append(P('t15_probes.jsonl'), dict({k: v for k, v in r.items() if k not in ('key', 'search_key')}, key=r['search_key']))
    write_phase_done('P4')

def shard_run(step):
    if os.path.exists(P(f'phase_done_{step}.json')): print(f'{step} zaten tamam (phase_done_{step}.json)'); sys.exit(0)
    {'P1': step_P1, 'P2': step_P2, 'P3': step_P3, 'P4': step_P4}[step]()
    sys.exit(0)

# ---------------------------------------------------------------- eşitleme (Y1–Y3) ve pay
def part_kids_and_limits(mans):
    m = mans[min(mans)]; return list(m['kappa']), int(m['crash_limit']), int(m['run_budget'])

def compute_Y1(by, groups, kids):
    cands, anchors, nbrs = assemble_global(by, groups)
    allflat = cands + nbrs; nt = [p for p in allflat if p['split'] != 'test']
    flat_rate = float(np.mean([p['flat_ok'] for p in nt])); decision = dict(stop='flat_rate', flat_rate=flat_rate) if flat_rate < STOP_FLAT else None    # tek koşu satırları 542–546
    g1 = anchors + [q for q in nbrs if q['G'] == 1 and q['flat_ok']]
    n1ok = [q for q in nbrs if q['G'] == 0 and q['flat_ok']]
    sub, nsub = n1_subset(n1ok, groups)
    cpts = {p['op_id']: p for p in g1 + sub}
    jobs = [(f"{op}|{kid}", p, kid) for op, p in cpts.items() for kid in kids if kid not in (p.get('kappa_incompatible') or [])]
    wave = {kid: [k for k, p, kk in jobs if kk == kid and p['split'] != 'test'][:STOP_AFTER_K] for kid in kids}      # dalga 1 (D-2): gönderim sırasında test dışı ilk 50
    ws = {k for v in wave.values() for k in v}
    byop = {p['op_id']: p for p in anchors + nbrs}
    def dh(q): return float(np.linalg.norm((g.h_full(q)[:g.M_WLS] - g.h_full(byop[q['parent_id']])[:g.M_WLS]) / g.SIG[:g.M_WLS]))   # tek koşu satır 580
    rs = rng_of(KOFF + 9)
    ls = sorted([q for q in nbrs if q['event_type'] == 'loadstep' and abs(q['event_mw']) == 100 and q['flat_ok']], key=lambda q: q['op_id'])
    n1b = sorted([q for q in nbrs if q['event_type'] == 'n1' and q['flat_ok']], key=lambda q: (-dh(q), q['op_id']))[:N_SETTLE[1]]
    pick = [ls[i] for i in sorted(rs.choice(len(ls), min(N_SETTLE[0], len(ls)), replace=False))] + n1b
    return dict(flat_rate=flat_rate, decision=decision, g1=[p['op_id'] for p in g1], n1_subset=[p['op_id'] for p in sub], n1_split=nsub, searches=len(jobs),
                cpts_order=list(cpts), search_keys=[k for k, _, _ in jobs], wave1_by_kappa=wave, wave1=[k for k, _, _ in jobs if k in ws], settle=[q['op_id'] for q in pick])

def compute_Y2(by, y1, kids):
    C1 = collect_keyed(by, 's4_cct.jsonl'); miss = [k for k in y1['wave1'] if k not in C1]
    if miss: sys.exit(f'dalga 1 sonuçları eksik ({len(miss)}): {miss[:3]}')
    per = {}; dec = None
    for kid in kids:
        same = [C1[k] for k in y1['wave1_by_kappa'][kid]]; n = len(same)
        rate = sum(g.crit_fail(c) for c in same) / n if n else None
        fail = bool(n == STOP_AFTER_K and rate > STOP_FAIL_K)                              # tek koşu satırı 565 (yalnız tam 50 test dışı arama varsa)
        per[kid] = dict(n=n, fail_rate=rate, solver_fail=fail)
        if fail and dec is None: dec = dict(stop=f'solver_fail:{kid}', kappa=kid, fail_rate=rate)
    return dict(per_kappa=per, decision=dec)

def compute_Y3(by, groups, y1, kids):
    cands, anchors, nbrs = assemble_global(by, groups)
    C = collect_keyed(by, 's4_cct.jsonl'); R = collect_keyed(by, 's5_refine.jsonl')
    if set(C) != set(y1['search_keys']): sys.exit(f"S4 sonuçları Y1 arama listesiyle uyuşmuyor (eksik {len(set(y1['search_keys']) - set(C))}, fazla {len(set(C) - set(y1['search_keys']))})")
    if {k for k, c in C.items() if g.straddles(c, g.THETA) or g.straddles(c, g.THETA_S)} != set(R): sys.exit('S5 iyileştirme kayıtları θ/θ_s kesen aramalarla uyuşmuyor')
    for c in C.values(): c['search_n'] = c['n_tds']
    for k, r in R.items(): r['search_n'] = C[k]['search_n']; C[k] = r
    r13 = rng_of(KOFF + 5); pk = [anchors[i] for i in r13.choice(len(anchors), min(5, len(anchors)), replace=False)]
    cand13 = sorted(a['op_id'] for a in anchors if all(f"{a['op_id']}|{kid}" in C and not C[f"{a['op_id']}|{kid}"].get('refined_at_theta') for kid in kids))
    op13 = cand13[int(r13.integers(len(cand13)))] if cand13 else None
    tj = []
    for i, kid in enumerate(kids):
        srch = [(k, None, g.kap_of(kid), c) for k, c in sorted(C.items()) if c['kappa'] == kid]
        tj += g.t15_plan(srch, rng_of(KOFF + 6, i), n_ok=N_T15_OK)
    jobs = [dict(j=i, key=j[0], kappa=f'{j[2][0]}@{j[2][1]}', tcl=float(j[3]), alt=None if j[4] is None else float(j[4]), expect=j[5], owner=owner_of_op(j[0].split('|')[0]))
            for i, j in enumerate(tj)]
    return dict(t13=dict(pk=[dict(op=a['op_id'], owner=PLAN_OWNER[a['group_id']]) for a in pk], op13=op13, op13_owner=owner_of_op(op13) if op13 else None),
                t15=dict(n_jobs=len(jobs), jobs=jobs), decision=None)

def sync_wait(n, missing):
    last = (own_events() or [dict(event=None)])[-1]
    if not (last.get('event') == 'sync_wait' and last.get('y') == SYNC and last.get('missing') == missing): runlog('sync_wait', y=SYNC, missing=missing)
    print(f'{SYNC}: {len(missing)} parça henüz phase_done_P{n} taşımıyor: {missing}', flush=True); sys.exit(EXIT_SYNC)

def sync_main():
    global RUN_BUDGET
    n = int(SYNC[1]); groups = subset_groups(run_groups()); plan_globals(groups); RUN_BUDGET = TDS_BUDGET
    if not os.path.isdir(OUT): sys.exit(f'makinenin kendi parça klasörü yok: {OUT}')
    by, missing = load_parts(f'P{n}', parts_arg(), SYNC_NEEDS[n])
    if missing: sync_wait(n, missing)
    if sorted(by) != list(range(1, PLAN_INFO['n'] + 1)) or SHARD_K not in by: sys.exit('--parts planın bütün makinelerini (kendi parçan dahil) içermeli')
    mans = check_manifests(by); kids, crash_limit, run_budget = part_kids_and_limits(mans)
    if run_budget != RUN_BUDGET: sys.exit(f'--budget ({RUN_BUDGET}) parçaların run_budget değeriyle ({run_budget}) uyuşmuyor')
    if mans[SHARD_K]['generator_version'] != V: sys.exit('parçaların generator_version değeri bu kodunkiyle aynı değil')
    inputs = {str(k): {name: by[k]['pd']['files'][name] for name in SYNC_NEEDS[n] if name != 'manifest.json' and name in by[k]['pd']['files']} for k in sorted(by)}
    if any('sizes' not in by[k]['pd'] for k in by): sys.exit('phase_done dosyasında sizes yok (eski sürüm)')
    input_sizes = {str(k): {name: by[k]['pd']['sizes'][name] for name in inputs[str(k)]} for k in sorted(by)}
    y1 = None
    if n >= 2:
        sh = {by[k]['pd']['files']['sync_Y1.json'] for k in by}
        if len(sh) != 1: sys.exit('parçalardaki sync_Y1.json dosyaları farklı (eşitleme uyuşmazlığı: HALT)')
        y1 = jload_abs(os.path.join(by[SHARD_K]['dir'], 'sync_Y1.json'))
    if n == 3:
        sh = {by[k]['pd']['files']['sync_Y2.json'] for k in by}
        if len(sh) != 1: sys.exit('parçalardaki sync_Y2.json dosyaları farklı (eşitleme uyuşmazlığı: HALT)')
    body = {1: lambda: compute_Y1(by, groups, kids), 2: lambda: compute_Y2(by, y1, kids), 3: lambda: compute_Y3(by, groups, y1, kids)}[n]()
    out = dict(sync=SYNC, run=RUN_NAME, ext=EXT, shard_plan_sha=PLAN_SHA, generator_version=V, kappa=kids, inputs=inputs, input_sizes=input_sizes, **body)
    text = json.dumps(out, indent=1, default=g._jdef); fn = P(f'sync_{SYNC}.json')
    if os.path.exists(fn):
        if open(fn, encoding='utf-8').read() != text: sys.exit(f'{fn} var ve yeniden hesaplanan eşitleme dosyasından farklı (HALT)')
    else: open(fn, 'w', encoding='utf-8').write(text)
    print(f'{SYNC} yazıldı: {fn} sha={g.file_sha(fn)}', flush=True); runlog('sync_done', y=SYNC, sha=g.file_sha(fn))
    if SHARD_K == 1:                                                                  # plan §5.2: Mk1'de pay_<n>.json
        write_pay({k: dict(n_tds=by[k]['pd']['n_tds'], crashes=by[k]['pd']['crashes']) for k in by}, f'sync_{SYNC}', crash_limit, run_budget)      # hepsi bariyerde: waiting=None
    if out['decision']: stop(out['decision']['stop'], **{k: v for k, v in out['decision'].items() if k != 'stop'})
    sys.exit(0)

def latest_pay():
    """Mk1 klasöründeki (OUT) en yüksek pay_<n>.json (yürürlükteki tavanlar); yoksa None."""
    best = (0, None)
    for f in os.listdir(OUT):
        m = re.fullmatch(r'pay_(\d+)\.json', f)
        if m and int(m.group(1)) > best[0]: best = (int(m.group(1)), f)
    return read_pay(P(best[1])) if best[1] else None

def compute_caps(usage, waiting, recipients, prev_b, prev_c, run_budget, crash_limit, shares):
    """B2: yürürlükteki tavanlar toplamda bütçeyi aşmaz (yalnız gerçek tek-iş aşmaları büyütebilir). Koşan makinenin tavanı DÜŞÜRÜLMEZ, rezervasyonu max(verilmiş tavan, bilinen kullanım).
    Bekleyen/boşta makineler rezervasyonunu (kullanıma indirerek) bırakır; serbest bütçe (= bütçe − rezervasyonlar) YALNIZ `recipients` (BEKLIYOR işaretli ya da eşitlemedeki makineler) arasında,
    kalan yuvarlama dahil TAMAMEN paylaşılır. Boşta olup alıcı olmayan makine yeni pay almaz (tavan = kullanım, çökme tavanı korunur). Hiç koşan makine yok ve serbest bütçe 0 ise (toplam = bütçe)
    tek koşudaki 'aşılınca dur' anlamı için ilk alıcıya TEK bir iş payı (kullanım+1) verilir; o iş toplamı bütçenin üstüne taşır ve karar 'budget' olur. usage/waiting/prev_*/shares: {makine: değer}."""
    ks = sorted(usage); U = sum(usage[k]['n_tds'] for k in ks); T = sum(usage[k]['crashes'] for k in ks)
    dec = 'budget' if U > run_budget else ('crash_limit' if T >= crash_limit else None)            # tek koşu ve birleştirme '>' kullanır
    res = {k: (usage[k]['n_tds'] if waiting[k] else max(prev_b[k], usage[k]['n_tds'])) for k in ks}
    free = max(0, run_budget - sum(res.values())); R = [k for k in ks if k in recipients and waiting[k]]; alloc = {k: 0 for k in ks}
    if R and not dec:
        if free > 0:
            sw = sum(shares[k] for k in R)
            for k in R: alloc[k] = math.floor(free * shares[k] / sw)
            first = sorted(R, key=lambda k: (-shares[k], k))[0]; alloc[first] += free - sum(alloc.values())      # yuvarlama kalıntısı kaybolmaz
        elif not any(not waiting[k] for k in ks): alloc[R[0]] = 1
    bcap, ccap = {}, {}
    for k in ks:
        if waiting[k]:
            bcap[k] = usage[k]['n_tds'] + alloc[k]
            ccap[k] = usage[k]['crashes'] + (0 if dec else max(1, math.floor((crash_limit - T) * shares[k]))) if k in R else prev_c[k]
        else: bcap[k], ccap[k] = prev_b[k], prev_c[k]
    return bcap, ccap, dec, res, U, T

def write_pay(usage, reason, crash_limit, run_budget, waiting=None, recipients=None):
    n = PLAN_INFO['n_groups']; sh = {k: len(PLAN_INFO['by_machine'][k]) / n for k in usage}; pp = latest_pay()
    prev_b = {k: int(pp['budget_cap'][str(k)]) if pp else math.floor(run_budget * sh[k]) for k in usage}
    prev_c = {k: int(pp['crash_cap'][str(k)]) if pp else max(1, math.floor(crash_limit * sh[k])) for k in usage}
    waiting = waiting if waiting is not None else {k: True for k in usage}                          # eşitleme anında bütün makineler bariyerdedir
    recipients = recipients if recipients is not None else set(usage)                               # eşitlemede bütün makineler alıcıdır
    bcap, ccap, dec, res, U, T = compute_caps(usage, waiting, recipients, prev_b, prev_c, run_budget, crash_limit, sh)
    seq = 1 + max([int(m.group(1)) for f in os.listdir(OUT) for m in [re.fullmatch(r'pay_(\d+)\.json', f)] if m] + [0])
    pay = dict(seq=seq, run=RUN_NAME, shard_plan_sha=PLAN_SHA, run_budget=run_budget, crash_limit=crash_limit, reason=reason, usage={str(k): v for k, v in usage.items()},
               waiting={str(k): bool(v) for k, v in waiting.items()}, recipients=sorted(recipients), prev_budget_cap={str(k): v for k, v in prev_b.items()}, reserved={str(k): v for k, v in res.items()},
               total_tds=U, total_crashes=T, budget_cap={str(k): v for k, v in bcap.items()}, crash_cap={str(k): v for k, v in ccap.items()}, decision=dec, time=time.strftime('%Y-%m-%d %H:%M:%S'))
    pay['self_sha'] = pay_body_sha(pay); fn = P(f'pay_{seq}.json'); open(fn, 'w', encoding='utf-8').write(json.dumps(pay, indent=1, default=g._jdef))
    print(f'pay_{seq}.json yazıldı: toplam TDS {U}/{run_budget}, çökme {T}/{crash_limit}, karar {dec}', flush=True)    # run_log'a yazılmaz: Mk1'in çalışan parçasıyla eşzamanlı yazma olmasın
    return pay

def part_usage(d):
    """Parçanın bilinen en son kullanımı: phase_done_P*.json ve BEKLIYOR*.json kayıtlarının en büyüğü; Mk1'in kendi çalışan parçası canlı dosyalardan."""
    u = dict(n_tds=0, crashes=0)
    for f in os.listdir(d):
        if f.startswith(('phase_done_P', 'BEKLIYOR')) and f.endswith('.json'):
            r = jload_abs(os.path.join(d, f)); u = dict(n_tds=max(u['n_tds'], int(r.get('n_tds', 0))), crashes=max(u['crashes'], int(r.get('crashes', 0))))
    if os.path.samefile(d, OUT): u = dict(n_tds=max(u['n_tds'], part_tds_total()), crashes=max(u['crashes'], n_crash_tol()))
    return u

def part_state(d, prev_b, prev_c):
    """B2: 'marked' = BEKLIYOR.json var ve işaretteki tür için yürürlükteki tavan tükenmiş (bütçe: kullanım ≥ tavan; çökme: çökme ≥ tavan) → bekliyor ve yeni pay ALICISI. Tavanda payı kalmışsa
    (daha yeni pay verilmiş, makine henüz yeniden başlamamış) → 'running' (tavanı korunur). 'idle' = bariyerde (phase_done_P<n> var, Mk1'in sync_Y<n>.json'u henüz yok: kimse geçemez) ya da P4 bitti:
    rezervasyonu bırakır ama pay almaz. Başlamamış/adım ortasındaki makine 'running'."""
    if not os.path.isdir(d): return 'running'
    bk = os.path.join(d, 'BEKLIYOR.json')
    if os.path.exists(bk):
        b = jload_abs(bk)
        if b.get('kind') in ('budget', 'crash'):                                       # yalnız PAY türü işaretler pay işaretidir; başka tür (örn. wait_timeout) phase_done/sync mantığına düşer
            return 'marked' if not bekliyor_cozulur(b['kind'], int(b['n_tds']), prev_b, int(b['crashes']), prev_c) else 'running'
    steps = [int(m.group(1)) for f in os.listdir(d) for m in [re.fullmatch(r'phase_done_P(\d)\.json', f)] if m]
    if not steps: return 'running'
    n = max(steps)
    return 'idle' if (n == 4 or not os.path.exists(P(f'sync_Y{n}.json'))) else 'running'

def pay_main():
    """BEKLIYOR işareti sonrası (eşitlemeden bağımsız): bilinen kullanıma göre payları yeniden dağıt (yalnız Mk1; TDS yok)."""
    global RUN_BUDGET
    groups = subset_groups(run_groups()); plan_globals(groups); RUN_BUDGET = TDS_BUDGET; dirs = [os.path.normpath(d) for d in parts_arg()]
    if len(dirs) != PLAN_INFO['n']: sys.exit('--parts planın bütün makinelerini içermeli')
    mans = {}; usage = {}; dirs_by = {}                                                  # henüz başlamamış parça (klasör ya da manifest yok): kullanım 0; makine numarası klasör adındaki _parca<K>'dan
    for d in dirs:
        mf = os.path.join(d, 'manifest.json'); mm = re.search(r'_parca(\d+)$', d)
        if os.path.exists(mf):
            m = jload_abs(mf); kk = m['shard']; mans[kk] = m
            if m['shard_plan_sha'] != PLAN_SHA or m['run_name'] != RUN_NAME: sys.exit(f'parça başka koşuya/plana ait: {d}')
        elif mm: kk = int(mm.group(1))
        else: sys.exit(f'makine numarası belirlenemedi (manifest yok, klasör adı _parca<K> değil): {d}')
        if kk in usage: sys.exit(f'aynı makine numarası iki parçada: {kk}')
        usage[kk] = part_usage(d) if os.path.isdir(d) else dict(n_tds=0, crashes=0); dirs_by[kk] = d
    if sorted(usage) != list(range(1, PLAN_INFO['n'] + 1)) or not mans: sys.exit('parçaların makine numaraları plana uymuyor ya da hiçbir parçanın manifesti yok')
    _, crash_limit, run_budget = part_kids_and_limits(mans)
    if run_budget != RUN_BUDGET: sys.exit(f'--budget ({RUN_BUDGET}) ≠ parça run_budget ({run_budget})')
    pp = latest_pay(); n_ = PLAN_INFO['n_groups']; sh_ = {kk: len(PLAN_INFO['by_machine'][kk]) / n_ for kk in dirs_by}
    pb_ = {kk: int(pp['budget_cap'][str(kk)]) if pp else math.floor(run_budget * sh_[kk]) for kk in dirs_by}; pc_ = {kk: int(pp['crash_cap'][str(kk)]) if pp else max(1, math.floor(crash_limit * sh_[kk])) for kk in dirs_by}
    states = {kk: part_state(d_, pb_[kk], pc_[kk]) for kk, d_ in dirs_by.items()}
    write_pay(usage, 'bekliyor', crash_limit, run_budget, {kk: v != 'running' for kk, v in states.items()}, {kk for kk, v in states.items() if v == 'marked'}); sys.exit(0)

# ---------------------------------------------------------------- birleştirme
def merge_jsonl(by, name):
    d = collect_keyed(by, name); rows = [d[k] for k in sorted(d, key=natkey)]
    with open(P(name), 'w', encoding='utf-8') as fo:
        for r in rows: fo.write(json.dumps(r, default=g._jdef) + '\n')
    return d

def merge_assemble(man):
    """Plan §5.3. Parça klasörlerinin P4 manifestlerini ve manifest alanlarını denetler, dosyaları kurala göre birleştirir; sonrası tek koşu kodu."""
    global PLAN
    if os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    groups = subset_groups(run_groups()); by, missing = load_parts('P4', parts_arg())
    if missing or sorted(by) != list(range(1, PLAN_INFO['n'] + 1)): sys.exit(f'P4 tamamlanmamış parça(lar) ya da eksik makine: {missing}')
    mans = check_manifests(by); m0 = mans[min(mans)]
    for fld, cur in (('generator_version', V), ('gen_core39_sha', man.get('gen_core39_sha')), ('freeze_sha', man['freeze_sha']), ('split_sha', SPLIT_SHA_RUN), ('python', man['python']),
                     ('andes', man['andes']), ('numpy', man['numpy']), ('run_budget', RUN_BUDGET), ('crash_limit', RUN_CRASH_LIMIT), ('kappa', man['kappa'])):
        if m0[fld] != cur: sys.exit(f'parça manifesti ile birleştirme ortamı uyuşmuyor: {fld} ({m0[fld]} ≠ {cur})')
    tot_tds = sum(by[k]['pd']['n_tds'] for k in by); tot_cr = sum(by[k]['pd']['crashes'] for k in by)
    if tot_cr >= RUN_CRASH_LIMIT: stop('crash_limit', n=tot_cr, note='parçaların çökme toplamı eşiğe ulaştı (plan §3); birleştirilmez')
    if tot_tds > RUN_BUDGET: stop('budget', tds=tot_tds, note='parçaların TDS toplamı bütçeyi aştı; birleştirilmez')
    for n in (1, 2, 3):                                                               # eşitleme dosyaları dört parçada aynı olmalı; küresel listeler birleştirmede yeniden denetlenir
        if len({by[k]['pd']['files'][f'sync_Y{n}.json'] for k in by}) != 1: sys.exit(f'parçalardaki sync_Y{n}.json farklı')
        MERGE_SYNC[f'Y{n}'] = jload_abs(os.path.join(by[1]['dir'], f'sync_Y{n}.json'))
        if MERGE_SYNC[f'Y{n}'].get('decision'): sys.exit(f"sync_Y{n} koşunun durduğunu bildiriyor: {MERGE_SYNC[f'Y{n}']['decision']}")
    for k in by:                                                                      # Y2'nin s4_cct öneki ve Y3 girdileri parçalarda aynen duruyor mu (P3 yalnız ekledi)
        d_ = by[k]['dir']; y1, y2, y3 = MERGE_SYNC['Y1'], MERGE_SYNC['Y2'], MERGE_SYNC['Y3']; nm = 's4_cct.jsonl'
        if nm in y2['inputs'][str(k)] and not prefix_ok(os.path.join(d_, nm), y2['input_sizes'][str(k)][nm], y2['inputs'][str(k)][nm], nm): sys.exit(f'makine {k}: {nm} Y2 önekiyle uyuşmuyor')
        for nm1, h1_ in y1['inputs'][str(k)].items():                                  # Y1 ve Y3'ün ortak girdileri (s1, s2_flat, s3_nbrs, s3_flat) aynı kalmış olmalı
            if nm1 in y3['inputs'][str(k)] and (y3['inputs'][str(k)][nm1] != h1_ or y3['input_sizes'][str(k)][nm1] != y1['input_sizes'][str(k)][nm1]): sys.exit(f'makine {k}: {nm1} Y1 ve Y3 girdilerinde farklı')
        for nm3, sz in y3['input_sizes'][str(k)].items():
            if not prefix_ok(os.path.join(d_, nm3), sz, y3['inputs'][str(k)][nm3], nm3, strict=True): sys.exit(f'makine {k}: {nm3} Y3 girdisiyle (boyut {sz}) uyuşmuyor')
    order = {G['group_id']: i for i, G in enumerate(groups)}
    s1 = []; nb = []; pfs = {}
    for k in sorted(by):
        s1 += jload_abs(os.path.join(by[k]['dir'], 's1.json')); nb += jload_abs(os.path.join(by[k]['dir'], 's3_nbrs.json')); pfs[k] = jload_abs(os.path.join(by[k]['dir'], 's1_pf.json'))
    for L in (s1, nb): L.sort(key=lambda p: order[p['group_id']])                                    # grup kimliği sırası (tek koşu: groups_run sırası); grup içi sıra korunur
    ids = [p['op_id'] for p in s1] + [q['op_id'] for q in nb]
    if len(set(ids)) != len(ids): sys.exit('yinelenen nokta kimliği')
    fails = []
    for G in groups: fails += pfs[PLAN_OWNER[G['group_id']]]['fails_by_group'][str(G['group_id'])]
    jdump(dict(failed_draws=len(fails), pf_calls_failed=int(sum(fails)), failed_pf_per_draw=fails), 's1_pf.json'); jdump(s1, 's1.json'); jdump(nb, 's3_nbrs.json')
    for name in ('s2_flat.jsonl', 's3_flat.jsonl', 'a1_rows.jsonl', 's4_cct.jsonl', 's5_refine.jsonl', 's6_settle.jsonl', 't13_runs.jsonl', 't15_runs.jsonl'): merge_jsonl(by, name)
    st = {}; td = []                                                                  # t13_repro.jsonl: tek statik kayıt (pk sırası) + κ başına TDS kaydı (plan §5.3)
    for k in sorted(by):
        for r in jl_abs(os.path.join(by[k]['dir'], 't13_repro.jsonl')):
            if r['part'] == 'static_shard':
                for e in r['points']:
                    if e['idx'] in st: sys.exit(f"T13 statik kaydı yinelenen: {e['idx']}")
                    st[e['idx']] = e['point']
            elif r['part'] == 'tds': td.append(r)
            else: sys.exit(f"t13_repro.jsonl bilinmeyen kayıt türü: {r['part']}")
    pk = MERGE_SYNC['Y3']['t13']['pk']
    if MERGE_SYNC['Y3']['t13']['op13']:
        if sorted(st) != list(range(len(pk))) or [st[i]['op'] for i in range(len(pk))] != [e['op'] for e in pk]: sys.exit('T13 statik kayıtları Y3 çapa listesiyle uyuşmuyor')
        if len(td) != len(KIDS): sys.exit(f'T13 TDS kayıt sayısı {len(td)} ≠ κ sayısı {len(KIDS)}')
        g.jsonl_append(P('t13_repro.jsonl'), dict(part='static', points=[st[i] for i in range(len(pk))]))
        for r in td: g.jsonl_append(P('t13_repro.jsonl'), r)
    elif st or td: sys.exit('Y3 op13 yok ama T13 kayıtları var')
    with open(P('run_log.jsonl'), 'w', encoding='utf-8') as fo:                       # çökme sayısı = parçaların toplamı (tek koşu n_crash() 'pid'li olayları sayar)
        for k in sorted(by):
            for r in jl_abs(os.path.join(by[k]['dir'], 'run_log.jsonl')): fo.write(json.dumps(dict(r, part=k), default=g._jdef) + '\n')
    info = []
    for k in sorted(by):
        ev = [r for r in jl_abs(os.path.join(by[k]['dir'], 'run_log.jsonl')) if 'pid' in r]
        wb = {w['pid']: dict(w, part=k) for r in ev if r.get('event') == 'worker_blas' for w in r['workers']}; WORKER_BLAS.extend(wb.values())
        pds = [jload_abs(os.path.join(by[k]['dir'], f'phase_done_P{i}.json')) for i in (1, 2, 3, 4) if os.path.exists(os.path.join(by[k]['dir'], f'phase_done_P{i}.json'))]
        MAX_RSS[0] = max([MAX_RSS[0]] + [p['max_worker_rss_gb'] for p in pds]); MAX_PRIV[0] = max([MAX_PRIV[0]] + [p['max_worker_private_gb'] for p in pds])
        info.append(dict(shard=k, groups=len(by[k]['pd']['groups']), n_tds=by[k]['pd']['n_tds'], crashes=by[k]['pd']['crashes'], proc_plan=[r['proc_plan'] for r in ev if 'proc_plan' in r],
                         worker_blas=list(wb.values()), max_worker_rss_gb=max(p['max_worker_rss_gb'] for p in pds), max_worker_private_gb=max(p['max_worker_private_gb'] for p in pds),
                         generator_version=mans[k]['generator_version'], phase_done_sha={f'P{i}': g.file_sha(os.path.join(by[k]['dir'], f'phase_done_P{i}.json')) for i in (1, 2, 3, 4)
                                                                                         if os.path.exists(os.path.join(by[k]['dir'], f'phase_done_P{i}.json'))}))
    MERGE_INFO.update(parts=info, shard_plan_sha=PLAN_SHA, total_tds_by_parts=tot_tds, total_crashes_by_parts=tot_cr, github=PLAN_INFO['github'])
    PLAN = dict(note='birleştirme: parça başına proc_plan merge.parts içinde', per_part={i['shard']: i['proc_plan'] for i in info})
    man['merged_from'] = dict(shard_plan_sha=PLAN_SHA, parts={str(k): dict(generator_version=mans[k]['generator_version'], phase_done_P4_sha=g.file_sha(os.path.join(by[k]['dir'], 'phase_done_P4.json'))) for k in by})
    jdump(man, 'manifest.json'); runlog('start', merge=True, parts=sorted(by), shard_plan_sha=PLAN_SHA)
    try: open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout)
    except Exception as e: log('pip freeze alınamadı', e)

def merge_cross_check(**kw):
    """Birleştirmede tek koşu kodunun kendi hesapladığı küresel listeler, parçaların kullandığı Y dosyalarıyla aynı olmalı (dağıtımın tek koşuyla eşdeğerliği)."""
    y1, y3 = MERGE_SYNC['Y1'], MERGE_SYNC['Y3']; bad = []
    if 's4_plan' in kw:
        sp = kw['s4_plan']
        if not (sp['g1'] == y1['g1'] and sp['n1_subset'] == y1['n1_subset'] and sp['n1_split'] == y1['n1_split'] and sp['searches'] == y1['searches'] and kw['cpts_order'] == y1['cpts_order']): bad.append('Y1 (g1/n1_subset/searches)')
    if 'search_keys' in kw and not (kw['search_keys'] == y1['search_keys'] and kw['wave1_by_kappa'] == y1['wave1_by_kappa']): bad.append('Y1 (search_keys/wave1)')
    if 'settle' in kw and kw['settle'] != y1['settle']: bad.append('Y1 (A10 oturma listesi)')
    if 'pk' in kw and not (kw['pk'] == [e['op'] for e in y3['t13']['pk']] and kw['op13'] == y3['t13']['op13']): bad.append('Y3 (T13 çapaları/op13)')
    if 't15' in kw and not (kw['t15'] == [(j['key'], j['kappa'], j['tcl'], j['alt'], j['expect']) for j in y3['t15']['jobs']]): bad.append('Y3 (T15 iş listesi)')
    if bad: stop('merge_cross_check', mismatch=bad)

def train_rates():
    """B6-1: arızasız geçme ve sınırlayıcı oranları YALNIZ split == 'train' noktalardan, birleşik/tek koşu klasöründeki ham dosyalardan (s1.json + s3_nbrs.json noktaları, s2_flat.jsonl + s3_flat.jsonl sonuçları).
    Nokta kümesi ve ölçüler tek koşu kodundakiyle aynı (cands + nbrs; flat_ok; limiter_changes), yalnız bölme filtresi 'train' (tek koşu havuzu test dışı tüm bölmelerdir). Önce bölmeye göre süzülür:
    doğrulama/kalibrasyon/test noktalarının sonuçlarına bakılmaz ve hiçbir istatistik hesaplanmaz (v0.2 §10.3: karara dayanak sayılar yalnız eğitim bölmesinden)."""
    pts = [q for q in jload('s1.json') + jload('s3_nbrs.json') if q['split'] == 'train']
    fl = {}
    for fn in ('s2_flat.jsonl', 's3_flat.jsonl'):
        for r in jl_read(fn): fl[r['key']] = r
    miss = [q['op_id'] for q in pts if q['op_id'] not in fl]
    if miss: sys.exit(f'eğitim noktalarının arızasız sonuçları eksik ({len(miss)}): {miss[:3]}')
    flat = float(np.mean([fl[q['op_id']]['flat_ok'] for q in pts])) if pts else float('nan')
    lim = [bool(fl[q['op_id']].get('limiter_changes')) for q in pts if 'limiter_changes' in fl[q['op_id']]]
    return dict(n_train_points=len(pts), flat_rate=flat, limiter_rate=float(np.mean(lim)) if lim else float('nan'))

def mark_done():
    """Birleşik koşu ya da duman klasörü için phase_done_<ad>.json (kart §2 ön koşulları; plan §4 E2/F3a). Yazılması için report.json + audit.json geçmeli.
    BAŞARI TANIMI = dondurulmuş on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md §10.3 "Tam üretim" (kullanıcı kararı, B6); report.json'da 'success' alanı yoktur:
      success = bütün testler geçer ∧ audit_raw39 geçer ∧ arızasız benzetim geçme oranı ≥ %90 ∧ sınırlayıcı değişikliği ≤ %5 ∧ κ başına T15'te 0 tutarsızlık ∧
                S* DIŞINDAKİ her κ için çözücü kaynaklı belirsizlik ≤ %5.
    S*'teki bir κ çözücü ölçütünü geçmezse bu ENGEL DEĞİL (önceden kayıtlı yedek): birincil analiz 'yapılamadı' raporlanır (primary_analysis yalnız bilgi olarak kayda yazılır).
    Ölçütlerden biri (S* dışı κ çözücü dahil) geçmezse işaret YAZILMAZ, çıkış 1 ve hangi ölçüt/κ olduğu yazılır (karar kullanıcıya). Sınıf payı ölçütleri karara girmez.
    TEST HİJYENİ (v0.2 §10.3: karara dayanak sayılar yalnız eğitim bölmesinden; test/doğrulama/kalibrasyon sayıları hiçbir karara girmez): arızasız oran ve sınırlayıcı oranı KARAR için ham dosyalardan YALNIZ
    eğitim noktalarıyla hesaplanır (train_rates); report.json'daki test-dışı havuz değerleri (criteria.flat_rate/limiter) yalnız BİLGİ olarak kayda yazılır. Çözücü belirsizlik (criteria.solver) report.json'da
    eğitim bölmesi G = 1 aramalarından gelir (N-1 alt kümesi dışarıda; pilotla tutarlı). SÖZLEŞME YORUMU: T15 κ başına tutarsızlık (criteria.t15) ve tests bölümü (T10–T12, T15, …) bütün bölmelerin aramalarını
    kapsar (§10.2 T15 tanımı bütün aramalar; yalnız bölme bazlı istatistik değil, tutarlılık sınaması; ihtiyatlı yönde: yanlış ret olabilir, yanlış kabul olmaz). Duman: yalnız testler + audit."""
    if not (os.path.exists(P('report.json')) and os.path.exists(P('audit.json'))): sys.exit('report.json ve audit.json (audit_raw39.py) gerekli')
    rep = jload('report.json'); aud = jload('audit.json'); tests_ok = all(v['pass_'] for v in rep['tests'].values())
    cr = rep['criteria']; kids = rep['manifest']['kappa']; sstar = rep['manifest']['s_star']; why = []; tr = None
    if not SMOKE:
        tr = train_rates()
        if not tr['flat_rate'] >= 0.90: why.append(f"arızasız benzetim geçme oranı (eğitim, {tr['n_train_points']} nokta) {tr['flat_rate']:.4f} < 0,90")
        if not tr['limiter_rate'] <= 0.05: why.append(f"sınırlayıcı değişikliği oranı (eğitim) {tr['limiter_rate']:.4f} > 0,05")
        why += [f'T15 tutarsızlık: {k}' for k in kids if not cr['t15'].get(k)]
        why += [f'çözücü belirsizlik > %5 (S* dışı κ): {k}' for k in kids if k not in sstar and not cr['solver'].get(k)]
    sstar_bad = [k for k in sstar if not cr['solver'].get(k)]                              # engel DEĞİL: önceden kayıtlı yedek (birincil analiz yapılamadı)
    crit_ok = not why
    ok = bool(tests_ok and aud.get('pass_') and crit_ok)
    rec = dict(kind=MARK, run=RUN_NAME, success=ok, tests_ok=tests_ok, audit_pass=bool(aud.get('pass_')), criteria_ok=bool(crit_ok), criteria_failed=why,
               decision_train_flat_rate=None if tr is None else tr['flat_rate'], decision_train_limiter_rate=None if tr is None else tr['limiter_rate'], n_train_points=None if tr is None else tr['n_train_points'],
               info_pool_flat_rate=cr['flat_rate'][0], info_pool_limiter_rate=cr['limiter'][0],                                  # test dışı havuz (report.json): YALNIZ bilgi
               primary_analysis=rep.get('primary_analysis'), solver_failed_in_sstar=sstar_bad, s_star=sstar, generator_version=rep['manifest']['generator_version'],
               audit_sha=g.file_sha(P('audit.json')), time=time.strftime('%Y-%m-%d %H:%M:%S'),
               files={f: g.file_sha(P(f)) for f in sorted(os.listdir(OUT)) if is_data_file(f)})
    if not ok: print('işaret yazılmadı: success = false', json.dumps({k: rec[k] for k in ('tests_ok', 'audit_pass', 'criteria_ok', 'criteria_failed')}, ensure_ascii=False)); sys.exit(1)
    jdump(rec, f'phase_done_{MARK}.json'); print(f'phase_done_{MARK}.json yazıldı'); sys.exit(0)

if __name__ == '__main__':
    if '--finalize-freeze' in sys.argv: finalize_freeze()
    h1_validate()                                        # H1: bayrak birleşimleri; --sync / --pay / --mark-done TDS'siz kiplerdir (burada biter)
    if SYNC: sync_main()
    if PAYCMD: pay_main()
    if MARK: mark_done()
    if not DRY and not MERGE and '--approved' not in sys.argv: sys.exit('TDS koşusu kullanıcı onayı gerektirir: --approved (ya da --dry)')   # --merge TDS koşmaz (pmap'te iş eksikse hata verir)
    PLAN = plan_nproc()                                  # §9: koşu başında ölçülür, run_log.jsonl'a yazılır; 2'nin altındaysa koşu başlamaz (sözleşme yorumu: kuru çalıştırma da aynı kurala tabi, muafiyet yok)
    if PLAN['nproc'] < 2 and not MERGE:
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
    RUN_CRASH_LIMIT = Ctx.crash_limit                    # koşu düzeyi çökme eşiği (parça kipinde Ctx.crash_limit makine payına iner)
    if EXT: h1_ext_checks()
    if SHARD or MERGE: h1_prepare()
    os.makedirs(OUT, exist_ok=True)
    schema = g.load_schema(); V = g.code_version(['gen_core39.py', 'full39.py'])
    man = dict(generator_version=V, mode=MODE, source_core_sha=g.SOURCE_CORE_SHA, case_sha=g.CASE_SHA, split_sha=SPLIT_SHA_RUN, split_seed=SPLIT_SEED_RUN,
               feature_schema_sha=schema['sha'], seed=SEED, run_keys=[KOFF + k for k in (8, 9, 5, 6)], q_limit_source=g.Q_LIMIT_SOURCE, xf=g.XF,
               theta=g.THETA, theta_s=g.THETA_S, label_unit=f'cycle ({F_HZ:g} Hz)', theta_cyc=g.THETA * F_HZ, theta_s_cyc=g.THETA_S * F_HZ,
               kappa=KIDS, s_star=S_STAR, s_star_status='frozen' if freeze else 'provisional (§5.3; pilotta yeniden seçilir)',
               freeze_sha=g.file_sha(FREEZE) if freeze else None, crash_limit=RUN_CRASH_LIMIT, dry=DRY,
               python=platform.python_version(), andes=andes.__version__, numpy=np.__version__, platform=platform.platform(),
               cpu=platform.processor(), ram_gb=round(psutil.virtual_memory().total / 2**30, 1), blas_threads=BLAS_THREADS)
    if EXT or SHARD or MERGE or RUN_ROOT: man.update(h1_manifest_fields())          # yalnız H1 kiplerinde; tek koşu manifesti değişmez
    if not DRY:                                          # kod sınamasından geçmiş çekirdek (IEEE14 full.py GEN_CORE_SHA düzeni)
        ct = json.load(open(os.path.join(CODETEST, 'report.json'), encoding='utf-8'))
        if not ct.get('all_pass') or ct['manifest']['gen_core39_sha'] != g.file_sha(os.path.join(ROOT, 'gen_core39.py')):
            sys.exit(f'gen_core39.py kod sınamasından geçen sürüm değil ({CODETEST}/report.json; --codetest AD)')
        man['gen_core39_sha'] = ct['manifest']['gen_core39_sha']
    if MERGE: merge_assemble(man)                        # H1: parça dosyalarından tam bir koşu klasörü kurar; sonrası tek koşu kodunun sürdürmesidir (iş kalmaz, TDS yok)
    elif os.path.exists(P('manifest.json')):
        _m = jload('manifest.json')
        if _m['generator_version'] != V: sys.exit('çıktı klasörü başka bir kod sürümüne ait; durduruldu')
        if SHARD and (_m.get('shard') != SHARD_K or _m.get('shard_plan_sha') != PLAN_SHA): sys.exit('çıktı klasörü başka bir makine parçasına ya da parça planına ait; durduruldu')
        _why = blas_manifest_mismatch(_m.get('blas_threads'))
        if _why: sys.exit(f'DURDU: {_why}; çıktı klasörü başka BLAS iş parçacığı ayarıyla başlatılmış')
        last = (own_events() or [dict(event=None)])[-1]['event']
        if last not in ('done', 'stop', 'dry_done', 'crash', 'phase_done', 'sync_wait', 'bekliyor', 'sync_done', 'bekliyor_resolved'): runlog('crash', where='main', note='önceki oturum temiz bitmedi (ana süreç)')   # H1: phase_done / sync_wait / bekliyor (plan §3) ile sync_done / bekliyor_resolved temiz çıkış/ara olaylardır
        if n_crash() >= Ctx.crash_limit: stop_or_wait('crash_limit', n=n_crash())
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
    groups = run_groups()                                # ana kipte g.split_assignment(); --ext'te ek 60 grup (kimlik +60)
    if not os.path.exists(P('split_assignment.json')): json.dump(groups, open(P('split_assignment.json'), 'w', encoding='utf-8'), indent=1)
    if not (g.file_sha(P('split_assignment.json')) == SPLIT_SHA_RUN == g.file_sha(SPLIT_FILE_RUN)): stop('split_sha')
    if SMOKE: groups_run = [G for G in groups if G['split'] == 'train' and G['band'] == 2][:1]      # kart §2 ön koşul 3: en yüksek α bandındaki ilk ek eğitim grubu
    elif SHARD: groups_run = [G for G in subset_groups(groups) if PLAN_OWNER[G['group_id']] == SHARD_K]   # makine K'nın grupları (grup kimliği sırası korunur; F1b: alt küme içinden)
    elif MODE == 'pilot': groups_run = [G for b in range(3) for G in [x for x in groups if x['split'] == 'train' and x['band'] == b][:PILOT_GROUPS_PER_BAND]]
    else: groups_run = subset_groups(groups)               # --groups yoksa groups (tek koşu aynı); F1b: pilot dışı eğitim alt kümesi
    if SHARD: shard_run(STEP)                            # H1: P1–P4 (aşağıdaki tek koşu akışını çalıştırmaz); sys.exit ile biter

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
    if MERGE: merge_cross_check(s4_plan=jload('s4_plan.json'), cpts_order=list(cpts), search_keys=[j[0] for j in jobs],
                                wave1_by_kappa={kid: [j[0] for j in jobs if j[2] == kid and j[1]['split'] != 'test'][:STOP_AFTER_K] for kid in KIDS})     # H1: Y1 listeleri = bu koşunun kendi hesabı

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
    rs = rng_of(KOFF + 9)
    ls = sorted([q for q in nbrs if q['event_type'] == 'loadstep' and abs(q['event_mw']) == 100 and q['flat_ok']], key=lambda q: q['op_id'])
    n1b = sorted([q for q in nbrs if q['event_type'] == 'n1' and q['flat_ok']], key=lambda q: (-dh(q), q['op_id']))[:N_SETTLE[1]]
    pick = [ls[i] for i in sorted(rs.choice(len(ls), min(N_SETTLE[0], len(ls)), replace=False))] + n1b
    sj = [(q['op_id'], byop[q['parent_id']], dict(type='loadstep', pq=int(q['lstep'][0]), mw=q['event_mw'])
           if q['event_type'] == 'loadstep' else dict(type='n1', branch=q['event_branch'])) for q in pick]
    Sres = pmap(settle_job, sj, 's6_settle.jsonl', tds_of=lambda r: r['n_tds']); n_tds += sum(r['n_tds'] for r in Sres.values()); Ctx.n_tds = n_tds
    sj_type = {j[0]: j[2]['type'] for j in sj}
    if MERGE: merge_cross_check(settle=[q['op_id'] for q in pick])                          # H1: Y1 oturma listesi (A10)

    # ---- T13a: 5 çapa güç akışı + h(x*) bit düzeyinde; 1 çapanın 4 κ araması
    r13 = rng_of(KOFF + 5); pk = [anchors[i] for i in r13.choice(len(anchors), min(5, len(anchors)), replace=False)]; same = []
    for a in pk:
        b = g.pf_point(dict(alpha=a['alpha'], lj=a['lj'], pv=a['pv']))
        same.append(dict(op=a['op_id'], th=b['th'] == a['th'], V=b['V'] == a['V'], h=bool(np.array_equal(g.h_full(b), g.h_full(a)))))
    cand13 = sorted(a['op_id'] for a in anchors if all(f"{a['op_id']}|{kid}" in C and not C[f"{a['op_id']}|{kid}"].get('refined_at_theta') for kid in KIDS))
    op13 = cand13[int(r13.integers(len(cand13)))] if cand13 else None
    if MERGE: merge_cross_check(pk=[a['op_id'] for a in pk], op13=op13)                    # H1: Y3 T13 listesi = bu koşunun kendi hesabı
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
        tjobs += g.t15_plan(srch, rng_of(KOFF + 6, i), n_ok=N_T15_OK)
    if MERGE: merge_cross_check(t15=[(j[0], j[2][0] + '@' + str(j[2][1]), j[3], j[4], j[5]) for j in tjobs])   # H1: Y3 T15 listesi (anahtar, κ, süre, yedek süre, beklenen)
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
    T['T8'] = dict(pass_=g.file_sha(P('split_assignment.json')) == SPLIT_SHA_RUN)
    if EXT:                                              # kart §2: birleşik 120 grup, ayrık kimlik, bant başına 24/6/4/6 (IEEE14 full.py --ext T8 düzeni)
        allg = g.split_assignment() + groups; ids = [G['group_id'] for G in allg]
        cnt = {b: {s: sum(G['band'] == b and G['split'] == s for G in allg) for s in ('train', 'val', 'cal', 'test')} for b in sorted({G['band'] for G in allg})}
        T['T8']['combined'] = dict(n_groups=len(ids), disjoint=len(set(ids)) == len(ids), by_band=cnt)
        T['T8']['pass_'] = T['T8']['pass_'] and len(set(ids)) == len(ids) == 120 and all(c == dict(train=24, val=6, cal=4, test=6) for c in cnt.values())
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
    if MERGE: rep['merge'] = MERGE_INFO                  # H1: parça başına proc_plan, worker_blas, en büyük RSS (plan §5.3)
    jdump(rep, 'report.json'); runlog('done', n_tds=n_tds)
    log('ÖZET', 'TDS', n_tds, json.dumps(rep.get('pilot', {}).get('criteria', rep.get('criteria')), default=str))
