# IEEE39 statik türev sürücüsü: S-a39 (temiz) ve S-b39 (siber türevler). TDS yok; TEK SÜREÇ; BLAS = 1. static.py'nin (IEEE14) uyarlaması.
#   python static39.py --stage a --approved        → runs/ieee39_static_a_<sürüm8>/
#   python static39.py --stage b --approved        → runs/ieee39_static_b_<sürüm8>/  (S-a39 çıktısını SHA ile okur)
#   --sa-dir DIR     S-a39 klasörünü açıkça verir. --t13b-child iç kullanım (T13b ayrı süreç).
#   --smoke N        yalnız ilk N eğitim grubu → runs/ieee39_static_<a|b>_smoke_<sürüm8>/ (kod doğrulama; success hep false; onay eki gerekmez)
#   --runs-root DIR  runs/ klasörünün yeri (varsayılan: depo/runs); girdi koşuları ve çıktı bu kökte (kök ajan C: klonunu gösterebilir)
#   --lock P / --annex P   kilit ve onay eki yolunu değiştirir (varsayılan on_kayit/…)
# Fail-closed (sözleşme §10, IEEE14 kod gate dersleri): kilit yok/uyuşmuyor, onay eki (on_kayit/IEEE39_STATIK_KOSU_ONAYI_<a|b>_<sürüm8>.json; S8) yok/uyuşmuyor,
# --approved yok (smoke dışında), kod sınaması raporu yok/geçmemiş → sıfırdan farklı çıkış. -O ile çalıştırılmaz (§2.2 madde 12).
# Test hijyeni (AGENTS kural 1): test bölmesinde yalnız sayım; bütün karar/durdurma/rapor istatistikleri STAT_SPLITS (test dışı) ile; ayrıntılı bölme
# istatistikleri DESC_SPLITS = train/val/cal için hesaplanır (kalibrasyon dahil; test için yalnız sayım); T3/durdurma/büyüklük havuzu sözleşme §8 gereği test dışıdır (bkz. tasarım notu, açık madde).
# Kilit kabul kümesi (S7 / §3(c)): analysis_set.n_groups ∈ {120, 60} AÇIK tablo (ACCEPT_SETS); kilit "ne diyorsa o" değildir. 60 ⇒ yalnız ana koşu (fallback_c = true).
import os
BLAS_VARS = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')
for _v in BLAS_VARS: os.environ[_v] = '1'
import sys
if not __debug__: raise SystemExit('static39: -O ile çalıştırılamaz (sözleşme §2.2 madde 12)')
import json, re, time, platform, subprocess, hashlib, glob, uuid, types, numpy as np
from scipy.stats import kstest, chi2
import gen_core39 as g
import static_core39 as sc

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
GEN_CORE_SHA = 'e6de3220c705a626bd43861a56f06fb2defe3f990d10031c8b0035746a988533'      # gen_core39.py (pilot manifesti, verify_locks FROZEN)
MAIN_SPLIT_SHA = '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17'    # on_kayit/split_assignment_ieee39.json (= ana koşu split_assignment.json)
EXT_SPLIT_SHA = '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04'     # on_kayit/split_assignment_ieee39_ext.json
RUN_MAIN, RUN_COMBINED = 'ieee39_full_v1', 'ieee39_combined_v1'
RUN_EXT = None                                           # ek koşu klasör adı kilitten (accept_set → set_acceptance) türetilir; 60 grup yedeğinde yok
LOCK_NAME = 'analiz_kumesi_kilidi_ieee39.json'
SEED = sc.SEED
N_GROUPS, N_NOISE = 120, 4                                # N_GROUPS kilitten (set_acceptance) güncellenir: 120 ya da 60
SPLITS = ('train', 'val', 'cal', 'test')
STAT_SPLITS = ('train', 'val', 'cal')                    # "test dışı" (sözleşme §8); test bölmesinde yalnız sayım
DESC_SPLITS = STAT_SPLITS                                # bölme-bazlı betimleyici tablolar test dışı bölmelerin hepsi için (Ek S §8:192–201; kapı N4); test için yalnız sayım
FAMS = ['C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3']
SIGMA_SOURCE = ('Ek S §3 (A6) aynen (sözleşme §2): V %1, P %2, Q %3, Pf %2, Qf %3, Pg %2, Qg %3 pu; gen_core39.SIG_OF ile aynı; '
                'sanal ölçüm 12 bara (1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22) P=Q=0 σ=1e-4')
BUDGET_CAP = dict(a=4 * 3600.0, b=36 * 3600.0)           # §9 geçici üst sınırlar: gerçek koşuda onay ekindeki butce_s bunları AŞAMAZ (fail-closed; kapı N1)
SMOKE_BUDGET = dict(a=3600.0, b=2 * 3600.0)              # smoke varsayılan bütçesi: 1 sa (a) / 2 sa (b)
CODETEST_TAG = 'ieee39_static_codetest_'
C_MAX_T16 = 0.01          # T16 tavanı: alt_low + alt_high + alt_equal ≤ floor(C_MAX_T16 · n_starts) (S8; S7'de yalnız ayrık-J alt_low + alt_high); n_starts = 2 · (selected − skipped). Değer S7 ile sabitlenir: %1 (8 Kasım 2026; on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md)
TOL_J_REL = 1e-6          # tol_J = TOL_J_REL · max(1, J_flat): aynı çözüm ⇔ d < D_SAME ve |J_start − J_flat| ≤ tol_J (S7 tol_J; S8 sınıflama)
D_SAME = 1e-4             # kanonik durum uzaklığı eşiği (S7 §2.1 eşiği korunur; S8 §2 madde 2)
T16_TOL_J_RULE = 'tol_J = 1e-6 * max(1, J_flat); same solution iff canonical d < 1e-4 and |J_start - J_flat| <= tol_J, else alt_low/alt_high/alt_equal by J sign (contract amendment S8)'
REQUIRED_CODE = ('generator/static39.py', 'generator/static_core39.py', 'generator/audit_static39.py', 'generator/code_test_static39.py',
                 'generator/gen_core39.py', 'c3_rules39.json', 'feature_schema_ieee39_1.3.0.json')
V = g.code_version(['gen_core39.py', 'static_core39.py', 'static39.py']); V8 = V[:8]
SA_LOCK_NAME = f'analiz_kumesi_kilidi_ieee39_ek_Sa39_{V8}.json'    # S8: kilit eki ve onay eki adları sürüm8 son ekli (eski son eksiz dosyalar geçersiz kılınmış kanıt; verify_locks39 yalnız sürüm son ekliyi kabul eder)
SB_LOCK_NAME = f'analiz_kumesi_kilidi_ieee39_ek_Sb39_{V8}.json'
ACCESS_BUF = []; SPLIT_OF = {}
ACC = None                                               # kabul edilen analiz kümesi (accept_set sonucu; check_inputs doldurur)

# ---- Açık kabul kümesi (S7 / §3(c) 60 grup yedeği). ACCEPT_SETS ve accept_set gövdesi static39 / audit_static39 / combined_report39 / verify_locks39'da AYNI metindir;
# code_test_static39 AST ile eşitliği sınar. 120 ⇔ fallback_c false; 60 ⇔ true. Kayıt sayıları: n_grup × 30 nokta × 4 gürültü (× 9 aile S-b) = 14.400 / 129.600 (120) ve 7.200 / 64.800 (60).
ACCEPT_SETS = {120: dict(fallback_c=False, split=dict(train=72, val=18, cal=12, test=18), band=dict(train=24, val=6, cal=4, test=6)),
               60: dict(fallback_c=True, split=dict(train=36, val=9, cal=6, test=9), band=dict(train=12, val=3, cal=2, test=3))}
def accept_set(a, ext_gv, archive_ok, fail):
    """analysis_set kabul kümesine uyar mı (n_groups, bölme tablosu, fallback_c, koşu listesi)? Döner: dict(n_groups, split, band, fallback_c, run_names, run_ext, v8). ext_gv(v8) → ek koşu manifest generator_version (yoksa None); archive_ok(v8) → generator/v39_ext/<v8>/full39.py var mı."""
    if not isinstance(a, dict): fail(f'analysis_set bir sözlük değil: {type(a).__name__}')
    n = a.get('n_groups'); T = ACCEPT_SETS.get(n) if type(n) is int else None
    if T is None: fail(f'analysis_set.n_groups {n!r} kabul kümesinde değil {sorted(ACCEPT_SETS)}')
    if a.get('split_groups') != T['split']: fail(f"analysis_set.split_groups {a.get('split_groups')} ≠ {n} grup tablosu {T['split']}")
    if a.get('fallback_c') is not T['fallback_c']: fail(f"analysis_set.fallback_c {a.get('fallback_c')!r} ≠ {T['fallback_c']} (n_groups {n} ile çelişir)")
    runs = a.get('runs'); main = 'runs/ieee39_full_v1'; v8 = None; want = None
    if n == 60: want = [main]
    elif isinstance(runs, list) and len(runs) == 2 and isinstance(runs[1], str):
        m = re.fullmatch(r'runs/ieee39_full_v1_ext_([0-9a-f]{8})', runs[1]); v8 = m.group(1) if m else None; want = [main, runs[1]] if m else None
    if want is None or runs != want: fail(f'analysis_set.runs {runs!r} kabul edilen koşu listesi değil (60: [{main}]; 120: [{main}, runs/ieee39_full_v1_ext_<[0-9a-f]{{8}}>])')
    if v8 is not None:
        gv = ext_gv(v8)
        if not (isinstance(gv, str) and gv[:8] == v8): fail(f'ek koşu manifest generator_version[:8] {str(gv)[:8]!r} ≠ klasör adındaki sürüm8 {v8}')
        if not archive_ok(v8): fail(f'ek sürüm arşivi yok: generator/v39_ext/{v8}/full39.py')
    return dict(n_groups=n, split=dict(T['split']), band=dict(T['band']), fallback_c=T['fallback_c'], run_names=[x[len('runs/'):] for x in want], run_ext=None if v8 is None else want[1][len('runs/'):], v8=v8)

def set_acceptance(acc):
    """Doğrulanmış kabul kümesini modül durumuna yazar (N_GROUPS, RUN_EXT, ek koşu yolları)."""
    global ACC, N_GROUPS, RUN_EXT
    ACC = acc; N_GROUPS = acc['n_groups']; RUN_EXT = acc['run_ext']
    CFG.ext_points = os.path.join(CFG.runs, RUN_EXT, 'points.json') if RUN_EXT else None
CFG = None; STAGE = 'a'; SMOKE = 0; OUT = ''; SESSION = uuid.uuid4().hex[:8]; T_SESSION = time.time()

def argval(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

def configure(argv):
    """Komut satırından yapılandırma (modül düzeyi küresel durum; code_test_static39 kendi argv'siyle de çağırabilir)."""
    global CFG, STAGE, SMOKE, OUT
    STAGE = argval(argv, '--stage', 'a')
    if STAGE not in ('a', 'b'): sys.exit('--stage a|b')
    SMOKE = int(argval(argv, '--smoke', 0))
    runs = os.path.abspath(argval(argv, '--runs-root', os.path.join(PROJ, 'runs')))
    onk = os.path.join(PROJ, 'on_kayit')
    ACCESS_BUF.clear()
    CFG = types.SimpleNamespace(
        argv=list(argv), runs=runs, onk=onk, approved='--approved' in argv, child='--t13b-child' in argv,
        lock=os.path.abspath(argval(argv, '--lock', os.path.join(onk, LOCK_NAME))),
        sa_lock=os.path.join(onk, SA_LOCK_NAME), sb_lock=os.path.join(onk, SB_LOCK_NAME),
        annex=os.path.abspath(argval(argv, '--annex', os.path.join(onk, f'IEEE39_STATIK_KOSU_ONAYI_{STAGE}_{V8}.json'))),
        sa_dir=argval(argv, '--sa-dir'), freeze=os.path.join(onk, 'ieee39_freeze.json'),
        main_points=os.path.join(runs, RUN_MAIN, 'points.json'), ext_points=None,       # ext_points kilit doğrulanınca set_acceptance ile yazılır (60 grupta yok)
        main_split=os.path.join(runs, RUN_MAIN, 'split_assignment.json'), ext_split=os.path.join(onk, 'split_assignment_ieee39_ext.json'),
        ek_s=os.path.join(onk, 'EK_S_STATIK_TEMIZ.md'), ek_sb=os.path.join(onk, 'EK_Sb_SIBER_TUREVLER.md'),
        contract=os.path.join(onk, 'IEEE39_VERI_SOZLESMESI.md'), s7=os.path.join(onk, 'IEEE39_SOZLESME_DEGISIKLIK_S7.md'), s8=os.path.join(onk, 'IEEE39_SOZLESME_DEGISIKLIK_S8.md'), schema=sc.SCHEMA_PATH, c3_rules=sc.C3_RULES_PATH)
    OUT = os.path.join(runs, 'ieee39_static_' + STAGE + '_' + ('smoke_' if SMOKE else '') + V8)
    return CFG

configure([])                                            # varsayılan; __main__ gerçek argv ile yeniden çağırır

def P(n): return os.path.join(OUT, n)
def file_sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
REC_KINDS_TEST = ('write', 'structural-check', 'count', 'export')     # test bölmesi kayıt dosyası yalnız bu rollerle açılabilir (denetçi sınar)
def rel_of(p):
    """Günlük yolu: runs-root altı 'runs/…', depo altı göreli; aksi hâlde mutlak."""
    p = os.path.abspath(p)
    for base, pref in ((CFG.runs, 'runs/'), (PROJ, '')):
        b = os.path.abspath(base)
        if p == b or p.startswith(b + os.sep): return pref + os.path.relpath(p, b).replace(os.sep, '/')
    return p.replace(os.sep, '/')
def flush_access():
    """Erişim günlüğü (sözleşme §10 'erişim günlüğü'; M1-a emsali): çıktı klasörü hazır olunca tamponu access_log.jsonl'a yazar."""
    if not ACCESS_BUF: return
    with open(P('access_log.jsonl'), 'a', encoding='utf-8') as fo:
        for e in ACCESS_BUF: fo.write(json.dumps(e, ensure_ascii=False) + chr(10))
    ACCESS_BUF.clear()
def logfile(path, role, split=None):
    """Açılan/okunan her dosya: yol + SHA-256 + rol (+ kayıt dosyaları için bölme). Döner: SHA-256 (okumadan hemen önce hesaplanır)."""
    h = file_sha(path)
    e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), session=SESSION, stage=STAGE, path=rel_of(path), sha256=h, role=role)
    if split is not None: e['split'] = split
    ACCESS_BUF.append(e)
    if OUT and os.path.exists(P('manifest.json')): flush_access()
    return h
def gid_of_file(path): return int(os.path.basename(path).split('_g')[1].split('.')[0])
def rec_log(path, kind):
    """Grup kayıt dosyası erişimi: rol 'records:<kind>' ve bölme. Test bölmesinde yalnız write/structural-check/count/export."""
    sp = SPLIT_OF.get(gid_of_file(path))
    if sp == 'test' and kind not in REC_KINDS_TEST: raise RuntimeError(f'test bölmesi kayıt dosyası {kind} rolüyle açılamaz: {path}')
    return logfile(path, f'records:{kind}', split=sp)
def rec_load(path, kind):
    rec_log(path, kind); return sc.load_records(path)
def kind_stat(path):
    """İstatistik için okunuyorsa test dışı 'stat'; test bölmesi için yalnız sayım ('count')."""
    return 'count' if SPLIT_OF.get(gid_of_file(path)) == 'test' else 'stat'
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def jload(n): return json.load(open(P(n), encoding='utf-8'))
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def runlog(event, **kw):
    g.jsonl_append(P('run_log.jsonl'), dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), session=SESSION, elapsed_s=round(time.time() - T_SESSION, 1),
                                           stage=STAGE, event=event, **kw))
def stop(reason, **kw):
    runlog('stop', reason=reason, **kw); jdump(dict(stopped=reason, **kw), 'stop.json'); sys.exit(f'DURDU: {reason} {kw}')
def die(msg): sys.exit(f'DURDU (fail-closed): {msg}')
def q(a, ps=(0, 1, 5, 25, 50, 75, 95, 99, 100)):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    return {} if a.size == 0 else {f'p{p}': float(np.percentile(a, p)) for p in ps}
def cat_counts(vals):
    out = {}
    for v in vals: out[str(v)] = out.get(str(v), 0) + 1
    return out
def point_u(p): return np.array(p['u'], float)

def total_wall():
    """Toplam süre günlükten toplanır (§2.2 madde 11): oturum başına en büyük elapsed_s'lerin toplamı (öldürülen oturumlar da sayılır)."""
    f = P('run_log.jsonl')
    if not os.path.exists(f): return 0.0
    best = {}
    for line in open(f, encoding='utf-8'):
        try: r = json.loads(line)
        except ValueError: continue
        best[r.get('session', r.get('pid'))] = max(best.get(r.get('session', r.get('pid')), 0.0), float(r.get('elapsed_s', 0.0)))
    return float(sum(best.values()))

SA_NAME_RE = r'ieee39_static_a_(smoke_)?[0-9a-f]{8}'
def sa_name_ok(name):
    """S-a39 klasör adı: static39'un adlandırdığı biçim (ieee39_static_a_[smoke_]<sürüm8>) ve bu koşunun kipi/sürümüyle aynı (S-a aynı kod sürümüyle üretilmiş olmalıdır)."""
    return bool(re.fullmatch(SA_NAME_RE, name)) and name == f"ieee39_static_a_{'smoke_' if SMOKE else ''}{V8}"

def sa_rel(d):
    """S-a39 klasörünün manifestte saklanan göreli yolu: 'runs/<klasör adı>' (runs-root'a göre; ağaç başka sürücüye kopyalansa da çözülür → sa_resolve())."""
    name = os.path.basename(os.path.abspath(d))
    if not sa_name_ok(name): die(f'S-a39 klasör adı beklenen biçimde değil: {name}')
    return 'runs/' + name

def sa_resolve(rel):
    """Manifestteki 'runs/<ad>' → disk yolu (CFG.runs altında); başka biçim (mutlak yol, '..', ':', alt klasör) reddedilir."""
    parts = str(rel).replace('\\', '/').split('/')
    if not (len(parts) == 2 and parts[0] == 'runs' and sa_name_ok(parts[1])): die(f'static_a_dir runs/<ieee39_static_a_…> biçiminde değil: {rel!r}')
    return resolve(rel)

def resolve(rel):
    """Kilit/ek göreli yolu → disk yolu (runs/ öneki --runs-root'a eşlenir)."""
    rel = rel.replace('\\', '/')
    if rel.startswith('runs/') and (':' in rel or '..' in rel.split('/')): die(f'göreli yol geçersiz (":" ya da ".."): {rel!r}')
    return os.path.join(CFG.runs, rel[len('runs/'):]) if rel.startswith('runs/') else os.path.join(PROJ, rel)

# ---------------------------------------------------------------- girdi, kilit ve onay eki denetimleri (fail-closed)
def verify_lock_file(path, parent_sha_expected=None):
    """Kilit dosyasındaki bütün SHA'lar diskte yeniden hesaplanır (hepsi erişim günlüğüne yazılır); eksik ya da uyuşmayan tek dosya bile durdurur."""
    if not os.path.exists(path): die(f'kilit dosyası yok: {path}')
    logfile(path, 'kilit')
    lock = json.load(open(path, encoding='utf-8'))
    sh = lock.get('sha256')
    if not isinstance(sh, dict) or not sh: die('kilitte sha256 sözlüğü yok ya da boş')
    bad = [rel for rel, h in sh.items() if not os.path.exists(resolve(rel)) or logfile(resolve(rel), 'kilit SHA doğrulaması (içerik okunmaz)') != h]
    if bad: die(f'kilit SHA uyuşmuyor/eksik ({len(bad)}): {bad[:6]}')
    return lock

def pip_freeze_text():
    """`python -m pip freeze` çıktısı (UTF-8). Boş/başarısız/numpy ya da scipy yok → ölümcül (kapı N3; M1-a N11 dersi)."""
    try:
        r = subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        fr = r.stdout if r.returncode == 0 else ''
    except Exception as e: die(f'pip freeze alınamadı: {e}')
    if 'numpy==' not in fr or 'scipy==' not in fr: die('pip freeze boş ya da numpy/scipy satırı yok (kapı N3)')
    return fr
def pip_freeze_sha(fr): return hashlib.sha256(fr.encode('utf-8')).hexdigest()

CT_CROSS = (('code_test_sha', 'generator/code_test_static39.py'), ('audit_sha', 'generator/audit_static39.py'), ('c3_rules_sha', 'c3_rules39.json'),
            ('combined_report39_sha', 'generator/combined_report39.py'), ('verify_locks39_sha', 'generator/verify_locks39.py'),
            ('feature_schema_sha', 'feature_schema_ieee39_1.3.0.json'), ('static_core39_sha', 'generator/static_core39.py'), ('static39_sha', 'generator/static39.py'),
            ('gen_core39_sha', 'generator/gen_core39.py'))

def verify_annex(stage, lock_sha):
    """Koşu onay eki (gerçek koşuda zorunlu). IEEE14 kod gate dersi B1: kilit eki/SHA sınaması boş geçemez — her zorunlu alan, kod SHA'sı, koşu kartı,
    pip freeze SHA'sı ve kod sınaması raporu (ve raporun güncel dosyalarla çapraz denetimi) aranır; bütçe §9 üst sınırlarını aşamaz."""
    p = CFG.annex
    if not os.path.exists(p): die(f'onay eki yok: {p}')
    logfile(p, 'onay eki')
    A = json.load(open(p, encoding='utf-8')); bad = []
    for k in ('stage', 'kod_sha256', 'sozlesme_sha256', 'lock_sha256', 's7_sha256', 's8_sha256', 'kodtest_rapor_sha256', 'kosu_karti', 'pip_freeze_sha256', 'butce_s', 'hiz_olcumu', 'sorumlu', 'donanim', 'kullanici_onay_tarihi'):
        if k not in A or A[k] in (None, '', {}, []): bad.append(f'alan eksik: {k}')
    if stage == 'b' and not A.get('sa_kilit_eki_sha256'): bad.append('alan eksik: sa_kilit_eki_sha256')
    if bad: die(f'onay eki eksik: {bad}')
    if A['stage'] != stage: die(f"onay eki aşaması {A['stage']} ≠ {stage}")
    if not isinstance(A['butce_s'], (int, float)) or isinstance(A['butce_s'], bool) or A['butce_s'] <= 0: die('onay eki butce_s pozitif sayı değil')
    if A['butce_s'] > BUDGET_CAP[stage]: die(f"onay eki butce_s {A['butce_s']} > §9 üst sınırı {BUDGET_CAP[stage]} (N1)")
    ck = A['kod_sha256']
    miss = [r for r in REQUIRED_CODE if r not in ck]
    if miss: die(f'onay eki kod SHA listesinde eksik: {miss}')
    mism = [r for r in REQUIRED_CODE if not os.path.exists(os.path.join(PROJ, r)) or logfile(os.path.join(PROJ, r), 'kod (onay eki SHA denetimi)') != ck[r]]
    if mism: die(f'onay eki kod SHA uyuşmuyor: {mism}')
    if A['lock_sha256'] != lock_sha: die('onay eki lock_sha256 kilit dosyasıyla uyuşmuyor')
    if logfile(CFG.contract, 'sözleşme (SHA denetimi)') != A['sozlesme_sha256']: die('onay eki sozlesme_sha256 uyuşmuyor')
    if not os.path.exists(CFG.s7): die(f'sözleşme değişikliği S7 dosyası yok: {CFG.s7}')                       # S7 (T16 kuralı, 60 grup yedeği): gerçek koşuda zorunlu
    if logfile(CFG.s7, 'sözleşme değişikliği S7 (SHA denetimi)') != A['s7_sha256']: die('onay eki s7_sha256 uyuşmuyor')
    if not os.path.exists(CFG.s8): die(f'sözleşme değişikliği S8 dosyası yok: {CFG.s8}')                       # S8 (T16 kanonik durum sınıflaması, sürüm son ekli adlar): gerçek koşuda zorunlu
    if logfile(CFG.s8, 'sözleşme değişikliği S8 (SHA denetimi)') != A['s8_sha256']: die('onay eki s8_sha256 uyuşmuyor')
    kk = A['kosu_karti']                                  # koşu kartı: on_kayit altında yol + SHA (N2)
    kp = str(kk.get('path', '')) if isinstance(kk, dict) else ''
    if not (kp.startswith('on_kayit/') and '..' not in kp.split('/') and os.path.exists(os.path.join(PROJ, kp))): die(f'onay eki kosu_karti.path on_kayit altında mevcut dosya değil: {kp}')
    if logfile(os.path.join(PROJ, kp), 'koşu kartı (SHA denetimi)') != kk.get('sha256'): die('onay eki kosu_karti.sha256 uyuşmuyor')
    if pip_freeze_sha(pip_freeze_text()) != A['pip_freeze_sha256']: die('onay eki pip_freeze_sha256 bu ortamla uyuşmuyor')
    ct = os.path.join(CFG.runs, CODETEST_TAG + V8, 'report.json')
    if not os.path.exists(ct): die(f'kod sınaması raporu yok: {ct}')
    if logfile(ct, 'kod sınaması raporu') != A['kodtest_rapor_sha256']: die('onay eki kodtest_rapor_sha256 uyuşmuyor')
    rep = json.load(open(ct, encoding='utf-8')); cm = rep.get('manifest', {})
    if rep.get('all_pass') is not True or cm.get('generator_version') != V: die('kod sınaması raporu geçmemiş ya da farklı kod sürümüne ait')
    stale = [k for k, rel in CT_CROSS if cm.get(k) != file_sha(os.path.join(PROJ, rel))]
    if stale: die(f'kod sınaması raporu güncel dosyalarla uyuşmuyor (rapordan sonra değişmiş): {stale}')
    return A

def check_inputs(need_annex=None):
    """Bütün girdileri doğrular; döner (lock, schema, annex|None). Smoke'ta onay eki aranmaz; kilit her zaman aranır."""
    need_annex = (not SMOKE) if need_annex is None else need_annex
    if logfile(os.path.join(ROOT, 'gen_core39.py'), 'kod (SHA denetimi)') != GEN_CORE_SHA: die('gen_core39.py değişmiş')
    mm = sc.contract_mismatches()
    if mm: die(f'vaka sabitleri sözleşme §6.3 tablosundan farklı (sözleşme geçerlidir; kod düzeltilir): {mm[:5]}')
    lock = verify_lock_file(CFG.lock)
    def ext_gv(v8):                                       # ek koşu manifest.json okunur (erişim günlüğü rolüyle): generator_version[:8] klasör adındaki sürüm8 ile aynı olmalı
        mp = os.path.join(CFG.runs, f'ieee39_full_v1_ext_{v8}', 'manifest.json')
        if not os.path.exists(mp): return None
        logfile(mp, 'ek koşu manifest (generator_version[:8] denetimi)'); return json.load(open(mp, encoding='utf-8')).get('generator_version')
    # v39_ext arşiv kuralı kartta (EK60 §2 Kod) tanımlı ve depoda var (generator/v39_ext/297bb456/full39.py): arşiv varlığı da denetlenir
    acc = accept_set(lock.get('analysis_set', {}), ext_gv, lambda v8: os.path.exists(os.path.join(ROOT, 'v39_ext', v8, 'full39.py')), die); set_acceptance(acc)
    if lock.get('dsa_test_evaluation_before_lock') is not False: die('kilitte dsa_test_evaluation_before_lock = false yok')
    need = [f'runs/{RUN_MAIN}/points.json', f'runs/{RUN_MAIN}/split_assignment.json', 'generator/gen_core39.py']
    if RUN_EXT: need += [f'runs/{RUN_EXT}/points.json', 'on_kayit/split_assignment_ieee39_ext.json']
    for rel in need:
        if rel not in lock['sha256']: die(f'kilit bu girdiyi listelemiyor: {rel}')
    if logfile(CFG.main_split, 'bölme otoritesi (group_id/band/alpha/split)') != MAIN_SPLIT_SHA: die('bölme dosyası SHA uyuşmuyor')
    if RUN_EXT and logfile(CFG.ext_split, 'bölme otoritesi (group_id/band/alpha/split)') != EXT_SPLIT_SHA: die('bölme dosyası SHA uyuşmuyor')
    if lock['sha256']['generator/gen_core39.py'] != GEN_CORE_SHA: die('kilitteki gen_core39 SHA beklenenden farklı')
    logfile(CFG.schema, 'özellik şeması 1.3.0-39 (izin/yasak listesi)'); logfile(CFG.c3_rules, 'C3 kural dosyası'); logfile(CFG.ek_s, 'Ek S (SHA denetimi)'); logfile(CFG.ek_sb, 'Ek S-b (SHA denetimi)'); logfile(CFG.contract, 'sözleşme (SHA denetimi)')
    schema = sc.load_schema_39(CFG.schema)
    if json.load(open(CFG.c3_rules, encoding='utf-8')) != json.loads(json.dumps(sc.c3_rules())): die('c3_rules39.json vakadan üretilen kurallarla aynı değil (§6.3: sözleşme geçerli, kod düzeltilir)')
    annex = verify_annex(STAGE, file_sha(CFG.lock)) if need_annex else None
    if need_annex and not CFG.approved: die('--approved gerekli')
    return lock, schema, annex

def load_points():
    """Ana + ek koşu noktaları. Düzen: her grupta 5 çapa (d0–d4); op_id tekil; her çapanın pidx kümesi {0} ∪ ⊆ {1..5} (nokta sayısı '≈ 3.600' —
    sözleşme §1: eksik komşu varsa sayılar gerçek nokta sayısından türetilir ve raporda yazılır)."""
    logfile(CFG.main_points, 'girdi: nokta verisi (test noktaları yalnız yapı denetimi)')
    pm = json.load(open(CFG.main_points, encoding='utf-8'))['points']
    gm = {int(G['group_id']): G for G in json.load(open(CFG.main_split, encoding='utf-8'))}
    pe = []; ge = {}
    if RUN_EXT:                                           # 60 grup yedeğinde (fallback_c) ek koşu yok
        logfile(CFG.ext_points, 'girdi: nokta verisi (test noktaları yalnız yapı denetimi)')
        pe = json.load(open(CFG.ext_points, encoding='utf-8'))['points']; ge = {int(G['group_id']): G for G in json.load(open(CFG.ext_split, encoding='utf-8'))}
    if set(gm) != set(range(0, 60)) or set(ge) != (set(range(60, 120)) if RUN_EXT else set()): die('bölme dosyalarındaki grup kimlikleri 0–59 (+ 60–119 yalnız 120 grupta) değil')
    pts = []
    for run, pp in (('main', pm), ('ext', pe)):
        for p in pp:
            gid = int(p['group_id']); G = gm.get(gid) or ge.get(gid)
            if G is None or p['split'] != G['split']: die(f'bölme uyuşmuyor {p["op_id"]}')
            if (run == 'main') != (gid in gm): die(f'grup {gid} yanlış koşuda ({run})')
            gid2, did, pi = sc.split_op(p['op_id'])
            if not (gid2 == gid and did == int(p['dispatch_id']) and pi == sc.pidx_of(p['op_id'])): die(f'pidx {p["op_id"]}')
            pts.append(p)
    if len({p['op_id'] for p in pts}) != len(pts): die('op_id tekil değil')
    gp = {}
    for p in pts: gp.setdefault(int(p['group_id']), []).append(p)
    if set(gp) != set(range(N_GROUPS)): die(f'points.json dosyalarında {N_GROUPS} grubun hepsi yok')
    for gid, ps in gp.items():
        by = {}
        for p in ps: by.setdefault(int(p['dispatch_id']), []).append(sc.pidx_of(p['op_id']))
        if sorted(by) != list(range(5)): die(f'grup {gid}: çapa sayısı/kimliği (d0–d4) uygun değil')
        for did, pl in by.items():
            if 0 not in pl or len(pl) != len(set(pl)) or not set(pl) <= set(range(6)): die(f'grup {gid} d{did}: pidx düzeni {sorted(pl)}')
    groups = sorted(gm.values(), key=lambda x: int(x['group_id'])) + sorted(ge.values(), key=lambda x: int(x['group_id']))
    splits = {int(G['group_id']): G['split'] for G in groups}
    if len(splits) != N_GROUPS or len(set(splits.values())) != 4 or cat_counts(splits.values()) != ACC['split']: die(f"bölme tablosu {N_GROUPS} grup / {ACC['split']} değil")
    byop = {p['op_id']: p for p in pts}
    SPLIT_OF.update(splits)
    return pts, byop, groups, splits

def group_points(pts):
    gp = {}
    for p in pts: gp.setdefault(int(p['group_id']), []).append(p)
    for gid in gp: gp[gid].sort(key=lambda p: (int(p['dispatch_id']), sc.pidx_of(p['op_id'])))
    return gp

def layout_info(pts):
    gp = group_points(pts)
    return dict(n_points=len(pts), n_anchors=sum(sc.pidx_of(p['op_id']) == 0 for p in pts),
                groups_with_30=sum(len(v) == 30 for v in gp.values()), groups_below_30=sorted(k for k, v in gp.items() if len(v) < 30),
                points_per_group_min=min(len(v) for v in gp.values()), points_per_group_max=max(len(v) for v in gp.values()))

def load_freeze():
    """S* ve dondurulmuş kritik makineler (kritik makine kanal kümesi raporu için). Gerçek koşuda dosya zorunlu; smoke'ta yoksa geçici (gen_core39)."""
    if os.path.exists(CFG.freeze):
        logfile(CFG.freeze, 'dondurma kaydı (S* ve p_crit okundu)')
        d = json.load(open(CFG.freeze, encoding='utf-8'))
        if d.get('status') != 'frozen': die('dondurma kaydı frozen değil')
        sstar = list(d['S_star']); pc = {k: int(d['p_crit_frozen'][k]) for k in sstar if d['p_crit_frozen'].get(k) is not None}
        return dict(S_star=sstar, p_crit=pc, sha=file_sha(CFG.freeze), source='ieee39_freeze.json')
    if not SMOKE: die(f'dondurma kaydı yok: {CFG.freeze}')
    return dict(S_star=list(g.S_STAR_PROVISIONAL), p_crit={k: int(g.P_CRIT[k]) for k in g.S_STAR_PROVISIONAL}, sha=None, source='gen_core39 geçici (yalnız smoke)')

def crit_channels(frz):
    """S*'teki her κ için kritik makine kanal kümesi (v0.2 §5.4 kural 3); makine = P_crit (vaka bara adı → sıfır tabanlı)."""
    return {k: dict(machine_bus=int(lab), channels=sc.crit_channel_set(sc.BUS_LABEL.index(int(lab)))) for k, lab in frz['p_crit'].items()}

def write_constants(pts, groups):
    C = dict(NB=sc.NB, NL=sc.NL, REF=sc.REF, M_WLS=sc.M, N_ST=sc.NST, NTEL=sc.NTEL, ZI=sc.ZI, SIG=sc.SIG,
             KIND=sc.KIND, ATTACKABLE=g.ATTACKABLE, RTU=g.RTU, PV_BUS=g.PV_BUS, PQ_BUS=g.PQ_BUS, P0=g.P0, Q0=g.Q0,
             PV_LO=g.PV_LO, PV_HI=g.PV_HI, F=g.F, T=g.T, GHK=g.GHK, BHK=g.BHK, BH=g.BH,
             TAP=g.TAP, PHI=g.PHI, SH_BUS=g.SH_BUS, SH_G=g.SH_G, SH_B=g.SH_B, LINE_IDX=g.LINE_IDX, BUS_LABEL=sc.BUS_LABEL,
             ALPHA_MAX=sc.ALPHA_MAX, LJ=float(g.LJ), SLACK_LO=float(g.SLACK_LO), SLACK_HI=float(g.SLACK_HI),
             VLO=sc.VLO, VHI=sc.VHI, Q_MARGIN=sc.Q_MARGIN, P_UP=[[k, v] for k, v in sc.P_UP.items()],
             Q_RAT=[[k, v] for k, v in sc.Q_RAT.items()], GEN_BUS=sc.GEN_BUS,
             GEN_TEL=[[k, v] for k, v in sc.GEN_TEL.items()], GEN_PURE=sc.GEN_PURE, MIXED=sc.MIXED, LOAD_PURE=sc.LOAD_PURE, ZI_BUS_IDX=sc.ZI_BUS_IDX,
             PQ_INDEX=[[k, v] for k, v in sc.PQ_INDEX.items()], PV_INDEX=[[k, v] for k, v in sc.PV_INDEX.items()],
             SENSOR=sc.SENSOR, C2R_SIZES=list(sc.C2R_SIZES), D2_K=list(sc.D2_K), n_points=len(pts), n_groups=len(groups),
             group_splits={str(int(G['group_id'])): G['split'] for G in groups},
             group_band={str(int(G['group_id'])): int(G['band']) for G in groups},
             points_per_group={str(k): len(v) for k, v in group_points(pts).items()},
             flat_start=sc.flat_start(), thr=dict(obs_ratio=1e-8, omega=1e-10, rn=3.0, chi2_q=0.99, zi_leak=1e-4,
                                                  band=(0.9, 1.1), k2=sc.K2_TOL, rel=1e-9, q_margin=sc.Q_MARGIN, sidak_alpha=0.01))
    json.dump(C, open(P('constants.json'), 'w', encoding='utf-8'), indent=1, default=g._jdef)

# ---------------------------------------------------------------- genel yardımcılar
def write_index(groups, stage):
    lines = []
    for G in sorted(groups, key=lambda x: int(x['group_id'])):
        gid = int(G['group_id']); fn = f'records_g{gid}.npz'
        if not os.path.exists(P(fn)): continue
        recs = rec_load(P(fn), 'count')
        lines.append(dict(stage=stage, group_id=gid, split=G['split'], file=fn, n=len(recs),
                          sha256=file_sha(P(fn)), n_feasible=int(sum(int(r.get('feasible', 1)) for r in recs)),
                          n_ok=int(sum(r['se_code'] == 'ok' for r in recs))))
    with open(P('records_index.jsonl'), 'w', encoding='utf-8') as fo:
        for x in lines: fo.write(json.dumps(x, default=g._jdef) + '\n')
    return lines

def pip_freeze():
    open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(pip_freeze_text())     # boş/başarısız freeze ölümcül (N3)

def init_out(man):
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(P('manifest.json')):
        old = jload('manifest.json')
        if old.get('generator_version') != V: sys.exit('çıktı klasörü başka bir kod sürümüne ait; durduruldu')
        flush_access(); runlog('resume', note='kaldığı yerden sürdürme; bütçe saati sıfırlanır, toplam süre günlükten toplanır', total_wall_s_before=round(total_wall(), 1)); return old, True
    if os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    jdump(man, 'manifest.json'); runlog('start', generator_version=V)
    pip_freeze(); flush_access()
    return man, False

def smoke_groups(groups):
    return [G for G in groups if G['split'] == 'train'][:SMOKE] if SMOKE else groups

def base_manifest(stage, lock, schema, annex, budget):
    return dict(stage=stage, generator_version=V, gen_core39_sha=GEN_CORE_SHA, static_core39_sha=file_sha(os.path.join(ROOT, 'static_core39.py')),
                static39_sha=file_sha(os.path.join(ROOT, 'static39.py')), c3_rules_sha=file_sha(CFG.c3_rules), case_sha=g.CASE_SHA, seed=SEED,
                split_sha_main=MAIN_SPLIT_SHA, split_sha_ext=EXT_SPLIT_SHA if RUN_EXT else None, feature_schema_sha=schema['sha'], feature_schema_version=schema['version'],
                lock_sha=file_sha(CFG.lock), annex_sha=file_sha(CFG.annex) if annex else None, annex=None if annex is None else dict(
                    kullanici_onay_tarihi=annex['kullanici_onay_tarihi'], hiz_olcumu=annex['hiz_olcumu'], sorumlu=annex['sorumlu']),
                points_sha_main=file_sha(CFG.main_points), points_sha_ext=file_sha(CFG.ext_points) if RUN_EXT else None, runs_root=CFG.runs, analysis_acceptance=ACC,
                s7_sha=file_sha(CFG.s7) if annex else None, s8_sha=file_sha(CFG.s8) if annex else None,
                sigma_source=SIGMA_SOURCE, q_limit_source=g.Q_LIMIT_SOURCE, ek_s_sha=file_sha(CFG.ek_s), ek_sb_sha=file_sha(CFG.ek_sb),
                contract_sha=file_sha(CFG.contract), n_groups=N_GROUPS, noise_per_point=N_NOISE, files={}, n_records=0, budget_s=budget, smoke=SMOKE,
                approved=bool(annex), pip_freeze_sha256=pip_freeze_sha(pip_freeze_text()), blas_threads={v: os.environ[v] for v in BLAS_VARS}, python=platform.python_version(),
                andes=g.andes.__version__, numpy=np.__version__, platform=platform.platform())

def t7_all(cols, schema, stored_fields, recs):
    """T7: pozitif + 4 negatif (yasak alan sütunu `alpha`; izin listesinde yasak ad; κ ekli etiket sütunu; tamlık ihlali) + NaN'a duyarlı içerik sınaması."""
    pos = sc.t7_check_39(cols, schema, stored_fields)
    neg1 = sc.t7_check_39(cols + ['alpha'], schema, stored_fields)
    neg2 = sc.t7_check_39(cols, dict(schema, allow_primary=schema['allow_primary'] + ['dos']), stored_fields)
    neg3 = sc.t7_check_39(cols + [f"y_star__{schema['kappa_order'][0]}"], schema, stored_fields)
    neg4 = sc.t7_check_39(cols, schema, tuple(stored_fields) + ('bilinmeyen_alan',))
    cont = sc.content_check_nan(recs)
    return dict(pass_=bool(pos['pass_'] and not neg1['pass_'] and not neg2['pass_'] and not neg3['pass_'] and not neg4['pass_'] and cont['pass_']),
                positive=pos, negative_column=neg1, negative_schema=neg2, negative_kappa_label=neg3, negative_completeness=neg4, content=cont, columns=cols)

def t8_report(groups_all, splits, recs):
    """T8: hiçbir group_id birden fazla bölmede yok; kayıtların bölmesi points.json/bölme dosyalarındaki ile aynı; grup sayıları kabul tablosuyla (120: 72/18/12/18; 60: 36/9/6/9) aynı."""
    by = {}
    for r in recs: by.setdefault(int(r['group_id']), set()).add(r['split'])
    bad = [gid for gid, v in by.items() if len(v) != 1 or next(iter(v)) != splits[gid]]
    gsplit = cat_counts([G['split'] for G in groups_all])
    ok = not bad and gsplit == ACC['split'] and len(splits) == N_GROUPS
    return dict(pass_=bool(ok), bad_groups=bad[:10], n_groups_per_split=gsplit, n_groups_in_records=len(by))

def t2_all(pts):
    """T2: gürültüsüz h_true ile düz başlangıçlı WLS x*'ı bulur (bütün noktalar)."""
    rows = []
    for p in pts:
        u = point_u(p); xt = g.pack(np.array(p['th'], float), np.array(p['V'], float))
        s = g.wls(np.array(p['h_true'], float)[:sc.M], u)
        err = float(np.max(np.abs(s['x_hat'] - xt))) if s['se_code'] == 'ok' else float('inf')
        rows.append(dict(op_id=p['op_id'], split=p['split'], se_code=s['se_code'], err=err))
    return rows

def t2_report(rows):
    """Test bölmesi için yalnız geçti/kaldı sayıları; max_err yalnız test dışı."""
    nt = [r for r in rows if r['split'] in STAT_SPLITS]; te = [r for r in rows if r['split'] == 'test']
    return dict(pass_=all(r['err'] < 1e-6 for r in rows), max_err=float(max((r['err'] for r in nt), default=float('nan'))),
                n=len(rows), by_split={s: dict(n=sum(r['split'] == s for r in rows), fail=sum(r['split'] == s and r['err'] >= 1e-6 for r in rows)) for s in SPLITS},
                test=dict(n=len(te), pass_=bool(all(r['err'] < 1e-6 for r in te))),
                nontest=dict(n=len(nt), pass_=bool(all(r['err'] < 1e-6 for r in nt)), max_err=float(max((r['err'] for r in nt), default=float('nan')))))

def t16(recs, byop, rng_key, n=200):
    r16 = sc.rng_of(*rng_key); pool = sorted([r for r in recs if r['split'] in STAT_SPLITS], key=lambda r: r['record_id'])
    if not pool: return dict(pass_=False, n=0, note='test dışı kayıt yok')
    sel = [pool[int(i)] for i in r16.choice(len(pool), min(n, len(pool)), replace=False)]
    return t16_run(sel, byop, r16)

def j_obj(x, z, u, mask):
    """WLS amaç fonksiyonu J = Σ (r/σ)² yalnız mask[:M] açık kanallarda (wls_masked'in J'siyle aynı tanım; g.W = 1/σ²)."""
    av = np.asarray(mask[:sc.M], bool); rr = (np.asarray(z, float)[:sc.M] - g.hx(np.asarray(x, float), u)[:sc.M])[av]
    return float(np.sum(g.W[av] * rr**2))

def t16_canon(x):
    """S8 §2 madde 1: kanonik durum. Durum düzeni x = [θ (NB−1; ref açısı çıkarılmış, gen_core39.unpack REF'e 0 ekler), V (NB)].
    (a) V_ref < 0 ⇒ V_ref → −V_ref ve ref dışı her θ_k → θ_k + π; (b) ref dışı her k için V_k < 0 ⇒ (V_k, θ_k) → (−V_k, θ_k + π).
    Döner (kanonik kopya, flip): flip[k] = baranın fazör işareti çevrildi mi ((a) hepsini çevirir; (b) ile XOR); işaret alias'ını ayırt etmek için."""
    x = np.array(x, float); NB, REF = sc.NB, sc.REF
    oth = np.array([k for k in range(NB) if k != REF]); ti = np.array([k if k < REF else k - 1 for k in oth]); vi = NB - 1 + oth
    flip = np.zeros(NB, bool)
    if x[NB - 1 + REF] < 0: x[NB - 1 + REF] = -x[NB - 1 + REF]; x[ti] += np.pi; flip[:] = True
    neg = x[vi] < 0
    x[ti[neg]] += np.pi; x[vi[neg]] = -x[vi[neg]]; flip[oth[neg]] ^= True
    return x, flip

def t16_wrap(d): return d - 2 * np.pi * np.round(d / (2 * np.pi))

def t16_dist(xh, xs):
    """S8 §2 madde 1: kanonik uzaklık d = max(|Δθ|_s, |ΔV|), |Δθ|_s = |Δθ − 2π·round(Δθ/2π)|. Döner (d, ham max|x_s − x̂|, işaret deseni farklı mı)."""
    kh, fh = t16_canon(xh); ks, fs = t16_canon(xs); NB = sc.NB
    d = max(float(np.max(np.abs(t16_wrap(ks[:NB - 1] - kh[:NB - 1])))), float(np.max(np.abs(ks[NB - 1:] - kh[NB - 1:]))))
    return d, float(np.max(np.abs(np.asarray(xs, float) - np.asarray(xh, float)))), bool(np.any(fh != fs))

def t16_barrier(xh, xs, z, u, mask):
    """S8 §2 madde 8: j_barrier = max_{t ∈ {0; 0,1; …; 1}} J((1−t)·kan(x̂) + t·kan(x_s)); açılar Δθ sarılmış (θ(t) = θ̂ + t·sar(θ_s − θ̂)). Yalnız rapor."""
    kh, _ = t16_canon(xh); ks, _ = t16_canon(xs); NB = sc.NB; dth = t16_wrap(ks[:NB - 1] - kh[:NB - 1])
    return max(j_obj(np.r_[kh[:NB - 1] + t * dth, (1 - t) * kh[NB - 1:] + t * ks[NB - 1:]], z, u, mask) for t in (k / 10 for k in range(11)))

def t16_decide(starts, selected, skipped, nonconv):
    """T16 karar kuralı (S8; S-a ve S-b için aynı). starts: yakınsayan bozulmuş başlangıçlar [dict(record_id, J_pert, J_flat, x_hat (saklanan ham x̂), x_start (başlangıcın çözümü), barrier (ops. sıfır argümanlı çağrılabilir))].
    d = kanonik uzaklık (t16_dist). Aynı çözüm ⇔ d < D_SAME ∧ |ΔJ| ≤ tol_J (tol_J = TOL_J_REL·max(1, J_flat)); aksi hâlde alternatif: ΔJ < −tol_J → alt_low, > tol_J → alt_high, aradaki → alt_equal
    (d < D_SAME ama |ΔJ| > tol_J de alt_low/alt_high). Alias (aynı çözüm, ham fark > D_SAME): işaret deseni farklıysa sign_only, değilse wrap_only. Çekirdek (aşama düzeyinde) = ≥ 1 aynı çözüm;
    tavan: alt_low + alt_high + alt_equal ≤ allowed = floor(C_MAX_T16 · n_starts); n_starts = 2 · (selected − skipped) (skipped = x̂'ı sonlu olmayan seçili kayıt; yakınsamayanlar n_starts'ta).
    Eski S7 alan adları S8 anlamıyla ayrıca yazılır (§2 madde 8 eşleme). j_barrier yalnız rapor (alt_equal başlangıçları için alt_records'ta)."""
    low = high = eq = wrap = sign = 0; alt = []; same = []; rel = []; alld = []
    for s_ in starts:
        d, raw, sg = t16_dist(s_['x_hat'], s_['x_start']); alld.append(d)
        dj = s_['J_pert'] - s_['J_flat']; tol = TOL_J_REL * max(1.0, s_['J_flat'])
        if d < D_SAME and abs(dj) <= tol:
            same.append(d); rel.append(abs(dj) / max(1.0, s_['J_flat']))
            if raw > D_SAME:
                if sg: sign += 1
                else: wrap += 1
        elif dj < -tol: low += 1; alt.append(dict(record_id=s_['record_id'], label='alt_low'))
        elif dj > tol: high += 1; alt.append(dict(record_id=s_['record_id'], label='alt_high'))
        else:
            eq += 1; jb = s_.get('barrier'); alt.append(dict(record_id=s_['record_id'], label='alt_equal', j_barrier=float(jb()) if callable(jb) else None))
    n_starts = 2 * (selected - skipped); allowed = int(np.floor(C_MAX_T16 * n_starts + 1e-9)); n_alt = low + high + eq
    rate = n_alt / n_starts if n_starts else None
    core = bool(same); ceil = bool(n_alt <= allowed); md = max(same) if same else None; mr = max(rel) if rel else None
    return dict(pass_=bool(core and ceil), core_pass=core, ceiling_pass=ceil, max_diff=max(alld) if alld else None, n=len(starts), selected=selected, skipped=skipped,
                nonconv_from_perturbed=nonconv, alt_low=low, alt_high=high, alt_equal=eq, wrap_only=wrap, sign_only=sign, n_starts=n_starts, allowed=allowed, c_max=C_MAX_T16, tol_J_rule=T16_TOL_J_RULE,
                n_same_solution=len(same), max_diff_same_solution=md, max_rel_dJ_same_solution=mr, alt_records=alt,
                multimin_low=low, multimin_high=high, multimin_rate=rate, multimin_records=sorted({a_['record_id'] for a_ in alt}),
                n_same_basin=len(same), max_diff_same_basin=md, max_rel_dJ_same_basin=mr)

def t16_run(sel, byop, r16):
    """Seçilen kayıtlarda 2 bozulmuş başlangıç (V ~ U[0,95; 1,05], θ ~ U[-0,1; 0,1]); karar kuralı t16_decide (sözleşme §5.2 + S8: kanonik durum uzaklığı sınıflaması).
    alt_* yalnız RAPOR düzeyinde sayımdır (kayıt alanı/şema değişikliği yok); depolanan x̂ ham düz başlangıç çözümüdür (kanonikleştirilmez)."""
    starts = []; skipped = 0; nonconv = 0
    for r in sel:
        xh = np.asarray(r['x_hat'], float)
        if not np.isfinite(xh).any(): skipped += 1; continue
        u = point_u(byop[r['op_id']]); mask = np.asarray(r['mask_avail'], bool); z = np.array(r['z'], float); jf = j_obj(xh, z, u, mask)
        for _ in range(2):
            x0 = np.r_[r16.uniform(-0.1, 0.1, sc.NB - 1), r16.uniform(0.95, 1.05, sc.NB)]
            s = sc.wls_masked(z, u, mask, x0=x0)
            if s['se_code'] == 'ok':
                xs = s['x_hat']; starts.append(dict(record_id=r['record_id'], J_pert=j_obj(xs, z, u, mask), J_flat=jf, x_hat=xh, x_start=xs,
                                                    barrier=lambda xh=xh, xs=xs, z=z, u=u, mask=mask: t16_barrier(xh, xs, z, u, mask)))
            else: nonconv += 1
    return t16_decide(starts, len(sel), skipped, nonconv)

# ---------------------------------------------------------------- T13b alt süreç
def t13b_anchors():
    """Her koşunun t13_repro.jsonl'ındaki T13a statik çapaları (ana 5 + ek 5 = 10; 60 grup yedeğinde yalnız ana 5)."""
    ops = []
    for run in ACC['run_names']:
        p = os.path.join(CFG.runs, run, 't13_repro.jsonl'); logfile(p, 'T13a çapa listesi (t13_repro.jsonl; yalnız part=static okunur)')
        for line in open(p, encoding='utf-8'):
            r = json.loads(line)
            if r.get('part') == 'static': ops += [x['op'] for x in r['points']]
    if not (len(ops) == 5 * len(ACC['run_names']) and len(set(ops)) == len(ops)): die(f"T13a çapaları {5 * len(ACC['run_names'])} değil")
    return ops

def t13b_child(argv):
    stage = argval(argv, '--stage', 'a'); out = argval(argv, '--t13b-out'); anchors = argval(argv, '--anchors', '').split(',')
    if not (stage in ('a', 'b') and out and anchors): sys.exit('t13b-child: eksik argüman')
    check_inputs(need_annex=False); pts, byop, groups, splits = load_points()
    sel = []
    for op in anchors:
        p = byop[op]; sel += [sc.clean_record(p, k) for k in range(N_NOISE)]
    if stage == 'b':
        ctx = sc.DerivCtx(sc.magnitude_pool(pts)); outrecs = []
        clean_by = {(r['op_id'], r['noise_id']): r for r in sel}
        for op in anchors:
            p = byop[op]
            for k in range(N_NOISE):
                c = clean_by[(op, k)]
                for fam in FAMS: outrecs.append(sc.build_derivative(c, p, fam, ctx)[0])
        sel = outrecs
    sc.save_records(out, sel, sc.A_FIELDS if stage == 'a' else sc.B_FIELDS)
    print(json.dumps(dict(stage=stage, n=len(sel), out=out)))

def run_t13b(stage, ops=None):
    """T13b: çapa kümesinin (her koşuda 5 çapa: 120 grupta 10, 60 grupta 5) temiz (S-a) ya da bütün türev (S-b) kayıtları ayrı süreçte yeniden üretilir; bit düzeyinde karşılaştırılır.
    t13b_repro.jsonl ham dosyası: kayıt başına depolanan ve yeniden üretilen satır SHA-256'ları (npz_row_hash); yeniden üretilen kayıtlar
    t13b_repro_records.npz'de kalır. Denetçi iki özeti de dosyalardan bağımsız yeniden hesaplar."""
    ops = ops or t13b_anchors(); tmp = P('t13b_repro_records.npz'); fields = sc.A_FIELDS if stage == 'a' else sc.B_FIELDS
    cmd = [sys.executable, '-X', 'utf8', os.path.abspath(__file__), '--t13b-child', '--stage', stage, '--t13b-out', tmp, '--anchors', ','.join(ops),
           '--runs-root', CFG.runs, '--lock', CFG.lock] + (['--smoke', str(SMOKE)] if SMOKE else [])
    log('T13b alt süreç', stage, len(ops), 'çapa')
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0: stop('t13b_child', stderr=r.stderr[-2000:], stdout=r.stdout[-2000:])
    dc = np.load(tmp, allow_pickle=False); cc = {k: dc[k] for k in dc.files}; crow = {str(v): i for i, v in enumerate(cc['record_id'])}
    per = N_NOISE if stage == 'a' else N_NOISE * len(FAMS)
    lines = []; ok = True
    for op in ops:
        gid = int(op.split('_')[0][1:]); fn = P(f'records_g{gid}.npz')
        if not os.path.exists(fn):
            ok = False; lines.append(dict(stage=stage, anchor=op, record_id=None, same=False, why='group_file_missing')); continue
        rec_log(fn, 'structural-check'); ds = np.load(fn, allow_pickle=False); sc_ = {k: ds[k] for k in ds.files}
        rows = [i for i in range(len(sc_['record_id'])) if str(sc_['op_id'][i]) == op]
        if len(rows) != per: ok = False
        for i in rows:
            rid = str(sc_['record_id'][i]); ci = crow.get(rid)
            hs = sc.npz_row_hash(sc_, i, fields); hr = sc.npz_row_hash(cc, ci, fields) if ci is not None else None
            same = bool(hr is not None and hs == hr and sc.record_diff(sc.load_records_row(sc_, i), sc.load_records_row(cc, ci), fields) == [])
            ok &= same; lines.append(dict(stage=stage, anchor=op, record_id=rid, stored_sha256=hs, repro_sha256=hr, same=same))
    with open(P('t13b_repro.jsonl'), 'w', encoding='utf-8') as fo:
        for x in lines: fo.write(json.dumps(x, default=g._jdef) + '\n')
        fo.write(json.dumps(dict(stage=stage, summary=True, pass_=bool(ok), n_anchors=len(ops), n_records=len(lines))) + '\n')
    return dict(pass_=bool(ok), n_anchors=len(ops), n_records=len(lines), n_diff=sum(not x['same'] for x in lines))

# ---------------------------------------------------------------- S-a39
def run_a():
    lock, schema, annex = check_inputs()
    pts, byop, groups, splits = load_points(); gp = group_points(pts); lay = layout_info(pts)
    budget = float(annex['butce_s']) if annex else SMOKE_BUDGET['a']
    man = base_manifest('a', lock, schema, annex, budget); man['layout'] = lay
    man, resumed = init_out(man)
    if not resumed: write_constants(pts, groups)
    T0 = time.time()
    groups_all = groups; groups = smoke_groups(groups_all)        # --smoke N: yalnız ilk N eğitim grubu
    pts_run = [p for G in groups for p in gp[int(G['group_id'])]]
    # T2 önce: test dışı ilk 50 nokta başarısızsa dur
    t2rows = t2_all(pts_run); t2 = t2_report(t2rows)
    nt_ops = [p['op_id'] for G in groups if G['split'] in STAT_SPLITS for p in gp[int(G['group_id'])]]
    t2by = {r['op_id']: r for r in t2rows}
    nt_order = [t2by[op] for op in nt_ops]
    if any(r['err'] >= 1e-6 for r in nt_order[:50]): stop('t2_first50', max_err=max(r['err'] for r in nt_order[:50]))
    log('T2', t2['pass_'], 'max', t2['max_err'])
    nonconv = []; checked2000 = False; stop_reason = None
    for G in groups:
        gid = int(G['group_id']); fn = f'records_g{gid}.npz'; exp_n = N_NOISE * len(gp[gid])
        if not os.path.exists(P(fn)):
            recs = [sc.clean_record(p, k) for p in gp[gid] for k in range(N_NOISE)]
            sha = sc.save_records(P(fn), recs, sc.A_FIELDS); man['files'][fn] = dict(n=len(recs), sha256=sha); rec_log(P(fn), 'write')
            man['n_records'] = int(man.get('n_records', 0)) + len(recs); jdump(man, 'manifest.json')
            log('grup', gid, G['split'], len(recs), 'kayıt')
        else:
            recs = rec_load(P(fn), kind_stat(P(fn)))
            if len(recs) != exp_n: die(f'{fn} kayıt sayısı {len(recs)} ≠ {exp_n}')
            man['files'][fn] = dict(n=len(recs), sha256=file_sha(P(fn))); jdump(man, 'manifest.json')
        runlog('group_done', group_id=gid, n=len(recs))
        if G['split'] in STAT_SPLITS:
            for r in recs:
                if len(nonconv) < 2000: nonconv.append(r['se_code'] != 'ok')
            if not checked2000 and len(nonconv) >= 2000:
                checked2000 = True
                rate = float(np.mean(nonconv[:2000]))
                if rate > 0.005: stop_reason = ('nonconv_first2000', rate)
        if time.time() - T0 > budget: stop_reason = ('budget', time.time() - T0)
        if stop_reason: break
    if stop_reason:
        runlog('interrupt', reason=stop_reason[0]); log('DURDU', stop_reason)
    allr = []
    for G in groups:
        fn = f"records_g{int(G['group_id'])}.npz"
        if os.path.exists(P(fn)): allr += rec_load(P(fn), 'export' if G['split'] == 'test' else 'stat')
    idx = write_index(groups, 'a')
    # dışa aktarım (record_id sütunu dahil) ve T7
    cols = sc.export_rows([r for r in allr if r['se_code'] == 'ok'], P('features_primary.npz'))      # se_code ≠ ok sonraki modüllere geçmez
    T7 = t7_all(cols, schema, sc.A_FIELDS, allr)
    T8 = t8_report(groups_all, splits, allr)
    T0a = sc.s_t0_check(allr, byop, 50)
    T16a = t16(allr, byop, (406,), 200)                                    # koşu düzeyi anahtar 406 (§5.2)
    T13 = run_t13b('a', None if not SMOKE else [f"g{int(G['group_id'])}_d0" for G in groups[:2]])
    # T3 ve bölme istatistikleri: ayrıntı train/val/cal (DESC_SPLITS; test dışı); test için yalnız sayım (T3 havuzu test dışı: sözleşme §8)
    by = {}
    for s in SPLITS:
        rs = [r for r in allr if r['split'] == s]
        if s not in DESC_SPLITS:
            by[s] = dict(n=len(rs), se_code=cat_counts([r['se_code'] for r in rs]))
            continue
        ok = [r for r in rs if r['se_code'] == 'ok']
        Js = np.array([r['J'] for r in ok], float)
        ks = kstest(Js, chi2(sc.M - sc.NST).cdf) if len(Js) > 1 else None
        err = [float(np.max(np.abs(np.array(r['x_hat']) - np.array(r['x_true'])))) for r in ok]
        vir = [float(x) for r in ok for x in (np.array(r['r'])[sc.ZI])]
        by[s] = dict(n=len(rs), conv_rate=float(np.mean([r['se_code'] == 'ok' for r in rs])) if rs else None,
                     se_code=cat_counts([r['se_code'] for r in rs]), iters=cat_counts([r['iters'] for r in rs]),
                     J_mean=float(np.mean(Js)) if len(Js) else None, J_ks_p=float(ks.pvalue) if ks is not None else None,
                     x_err=q(err), virt_res=q(vir))
        if s == 'train':                                                   # taban çizgisi hazırlığı: makine barası P̂ hatası (v0.2 §5.4; yalnız eğitim)
            ph = {sc.BUS_LABEL[b]: [] for b in sc.GEN_BUS}
            for r in ok:
                hh = g.hx(np.array(r['x_hat'], float), point_u(byop[r['op_id']])); ht_ = np.array(r['h_true'])
                for b in sc.GEN_BUS: ph[sc.BUS_LABEL[b]].append(float(hh[sc.NB + b] - ht_[sc.NB + b]))
            by[s]['Phat_err_by_gen_bus'] = {str(k): q(v) for k, v in ph.items()}
    Jall = np.array([r['J'] for r in allr if r['split'] in STAT_SPLITS and r['se_code'] == 'ok'], float)
    ksall = kstest(Jall, chi2(sc.M - sc.NST).cdf) if len(Jall) > 1 else None
    T3 = dict(pass_=bool(ksall is not None and ksall.pvalue > 0.01), p=float(ksall.pvalue) if ksall is not None else None,
              n=int(len(Jall)), mean_J=float(np.mean(Jall)) if len(Jall) else None, dof=sc.M - sc.NST,
              by_split={s: by[s].get('J_ks_p') for s in DESC_SPLITS})
    # temiz kayıtlarda stealth_pass yanlış alarm payı (§6.6; payda ile; yalnız test dışı)
    fa = [sc.clean_alarm(r) for r in allr if r['split'] in STAT_SPLITS]; fa = [x for x in fa if x is not None]
    clean_fa = dict(n=len(fa), alarm_old=float(np.mean([x[0] == 0 for x in fa])) if fa else None, alarm_cal=float(np.mean([x[1] == 0 for x in fa])) if fa else None,
                    note='yanlış alarm = test geçmedi (temiz kayıt); stealth_pass: J<χ² ∧ max|r_N|<3 (eski, beklenen ≈ %40); stealth_pass_cal: Šidák; kayıt = test dışı, se_code=ok')
    tests = dict(T2=t2, T3=T3, T7=T7, T8=T8, T13b_a=T13, T16=T16a, S_T0=T0a)
    crit = dict(tests=all(v['pass_'] for v in tests.values()) and not SMOKE, no_stop=stop_reason is None,
                complete=bool(len(idx) == len(groups) and all(x['n'] == N_NOISE * len(gp[x['group_id']]) for x in idx)),
                nonconv_first2000=float(np.mean(nonconv[:2000])) if len(nonconv) >= 2000 else None)
    n_real = sc.M - len(sc.ZI)
    rep = dict(manifest=man, tests=tests, criteria=crit, success=bool(crit['tests'] and crit['no_stop'] and crit['complete']),
               stop=stop_reason, by_split=by, clean_false_alarm=clean_fa,
               sensor_count=dict(wls_real=n_real, telemetry=2 * sc.NTEL, total=sc.N_SENS, virtual=len(sc.ZI), wls_total=sc.M),
               n_records=len(allr), n_points=len(pts_run), layout=lay, wall_s_this_session=round(time.time() - T0, 1),
               wall_s_total=round(total_wall(), 1), budget_s=budget, resumed=resumed, smoke=SMOKE, records_index=idx)
    jdump(rep, 'report.json'); runlog('done', success=rep['success'], n_records=len(allr))
    log('ÖZET S-a39', rep['success'], {k: v['pass_'] for k, v in tests.items()}, 'kayıt', len(allr))
    return rep

# ---------------------------------------------------------------- S-b39
def locate_sa(lock_sha):
    """S-a39 klasörü: yalnız okunur (§2.2 madde 8: belirsizse durur). Gerçek koşuda: success=true, audit PASS, aynı kod sürümü, kilit eki Sa39 (SHA'lar yeniden hesaplanır)."""
    d = CFG.sa_dir
    if d is None:
        pat = 'ieee39_static_a_smoke_*' if SMOKE else 'ieee39_static_a_[0-9a-f]*'
        cands = [x for x in glob.glob(os.path.join(CFG.runs, pat)) if os.path.exists(os.path.join(x, 'manifest.json'))]
        if len(cands) != 1: sys.exit(f'S-a39 klasörü belirsiz ({len(cands)}); --sa-dir verin')
        d = cands[0]
    d = os.path.abspath(d)
    if os.path.normcase(os.path.dirname(d)) != os.path.normcase(os.path.abspath(CFG.runs)): sys.exit(f'S-a39 klasörü runs-root ({CFG.runs}) doğrudan altında olmalı (manifest göreli yol yazar): {d}')
    logfile(os.path.join(d, 'manifest.json'), 'S-a39 manifest'); man = json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8'))
    if man.get('generator_version') != V: sys.exit('S-a39 farklı kod sürümüyle üretilmiş')
    rep_p = os.path.join(d, 'report.json'); aud_p = os.path.join(d, 'audit.json'); annex = None
    if not SMOKE:
        if not os.path.exists(rep_p): sys.exit('S-a39 report.json yok')
        logfile(rep_p, 'S-a39 report (success okundu)')
        if json.load(open(rep_p, encoding='utf-8')).get('success') is not True: sys.exit('S-a39 report.json success=true değil')
        if not os.path.exists(aud_p): sys.exit('S-a39 audit.json yok')
        logfile(aud_p, 'S-a39 audit (pass_ okundu)')
        if json.load(open(aud_p, encoding='utf-8')).get('pass_') is not True: sys.exit('S-a39 audit.json PASS değil')
        if not os.path.exists(CFG.sa_lock): sys.exit(f'S-a39 kilit eki yok: {CFG.sa_lock}')
        logfile(CFG.sa_lock, 'kilit eki Sa39 (static_a_files okundu)')
        annex = json.load(open(CFG.sa_lock, encoding='utf-8'))
        if annex.get('parent_lock_sha') != lock_sha: sys.exit('S-a39 kilit eki parent_lock_sha uyuşmuyor')
        # kilit eki Sa39 biçimi (IEEE14 gate notu B1; boş geçemez): 'static_a_files' = {dosya adı: SHA-256}; manifest, report, audit ve 120 kayıt dosyası zorunlu
        files = annex.get('static_a_files')
        if not isinstance(files, dict) or not files: sys.exit("S-a39 kilit ekinde 'static_a_files' yok ya da boş")
        need = ['manifest.json', 'report.json', 'audit.json'] + sorted(os.path.basename(f) for f in glob.glob(os.path.join(d, 'records_g*.npz')))
        n_rec = sum(1 for k in need if k.startswith('records_g'))
        if n_rec != N_GROUPS: sys.exit(f'S-a39 klasöründe {N_GROUPS} kayıt dosyası beklenirken {n_rec} var')
        missing = [k for k in need if k not in files]
        if missing: sys.exit(f'S-a39 kilit ekinde eksik dosya: {missing[:5]}')
        mism = [k for k in need if not os.path.exists(os.path.join(d, k)) or (rec_log(os.path.join(d, k), 'structural-check') if k.startswith('records_g') and SPLIT_OF else file_sha(os.path.join(d, k))) != files[k]]
        if mism: sys.exit(f'S-a39 kilit eki SHA uyuşmuyor: {mism[:5]}')
    return d, man, annex, rep_p, aud_p

def b_scan(groups, sa_dir, byop, crit):
    """Üretilmiş S-b39 kayıtlarını bir kez tarar: yapısal ihlal sayıları (bütün bölmeler; yalnız geçti/kaldı), istatistikler yalnız test dışı (STAT_SPLITS)."""
    st = dict(n_all=0, split_n={s: 0 for s in SPLITS}, tried={}, feasible={}, tries_sum={}, accepted={},
              feasible_reason={}, stealth={}, stealth_cal={}, nan_mask_bad=0, unobs_est_bad=0, virt_nan=0, zc_bad=0, xbad=0, resid_nan_bad=0,
              supp_bad=0, zi_a_bad=0, band_bad=0, leak_bad=0, tel_bad=0, c3_bad=0, t8_bad=0, norms=[], tel_norms=[],
              crit_touch={k: [0, 0] for k in crit}, dphat={k: {} for k in crit}, d1_30=[0, 0], d2_max=[0, 0], dof={}, ncrit={}, unobs={},
              false_alarm={}, se_by_family={}, c1_tel_only=[0, 0])
    for G in groups:
        gid = int(G['group_id']); fn = P(f'records_g{gid}.npz')
        if not os.path.exists(fn): continue
        kd = 'structural-check' if G['split'] == 'test' else 'stat'
        recs = rec_load(fn, kd); pmap = {c['record_id']: c for c in rec_load(os.path.join(sa_dir, f'records_g{gid}.npz'), kd)}
        for r in recs:
            st['n_all'] += 1; st['split_n'][r['split']] += 1
            pc = pmap.get(r['parent_record_id'])
            if pc is None or pc['group_id'] != r['group_id'] or pc['split'] != r['split'] or r['op_id'] != pc['op_id']: st['t8_bad'] += 1
            mask = np.asarray(r['mask_avail'], bool); z = np.asarray(r['z'], float); zc = np.asarray(r['z_clean'], float)
            a = np.asarray(r['a'], float); f = r['attack_family']
            if not np.array_equal(mask, ~np.isnan(z)): st['nan_mask_bad'] += 1
            if np.any(np.isnan(z[sc.ZI])) or not mask[sc.ZI].all(): st['virt_nan'] += 1
            if r['se_code'] == 'unobservable' and np.isfinite(np.asarray(r['x_hat'], float)).any(): st['unobs_est_bad'] += 1
            if r['se_code'] == 'ok':
                rr = np.asarray(r['r'], float)[:sc.M]; rn = np.asarray(r['r_N'], float)[:sc.M]
                if not (np.array_equal(np.isnan(rr), ~mask[:sc.M]) and np.array_equal(np.isnan(rn), ~mask[:sc.M])): st['resid_nan_bad'] += 1
            if not (np.array_equal(z[mask], zc[mask] + a[mask]) and np.all(np.isnan(z[~mask]))): st['zc_bad'] += 1
            if np.array_equal(np.asarray(r['x_hat'], float), np.asarray(r['x_true'], float)): st['xbad'] += 1
            if np.any(a[sc.ZI] != 0): st['zi_a_bad'] += 1
            if r['feasible'] == 1 and r['c_A'] == 1:
                supp = np.where(a != 0)[0]
                am = sc.access_mask(f, json.loads(r['access_rtus']) if f == 'C2-R' else None)
                if supp.size == 0 or not np.all(am[supp]): st['supp_bad'] += 1
                if f != 'C1':
                    nrm = float(np.linalg.norm(a[:sc.M] / sc.SIG[:sc.M])); tm = float(r['target_magnitude'])
                    if not (0.9 * tm <= nrm <= 1.1 * tm): st['band_bad'] += 1
                    if not (float(r['zi_leak']) <= 1e-4): st['leak_bad'] += 1
                    at = a.copy(); at[sc.M:] = 0.0; ex, _ = sc.apply_telemetry_T1(at, zc)
                    if not np.array_equal(ex[sc.M:], a[sc.M:]): st['tel_bad'] += 1
                if f == 'C3':
                    okc, first = sc.c3_check(np.asarray(pc['x_hat'], float), np.asarray(r['c'], float), point_u(byop[r['op_id']]), zc, a=a)   # taban: ebeveynin S-a x̂'sı
                    if not okc: st['c3_bad'] += 1
            if r['split'] not in STAT_SPLITS: continue
            # ---- buradan sonrası yalnız test dışı
            fam_se = st['se_by_family'].setdefault(f, {}); fam_se[r['se_code']] = fam_se.get(r['se_code'], 0) + 1       # nonconv ayrı sayılır (§6.6)
            tried = r['feasible_reason'] != 'parent_se_not_ok'
            if tried:
                st['tried'][f] = st['tried'].get(f, 0) + 1; st['tries_sum'][f] = st['tries_sum'].get(f, 0) + int(r['n_tries'])
                if r['feasible'] == 1: st['accepted'][f] = st['accepted'].get(f, 0) + 1
            if r['feasible'] == 1: st['feasible'][f] = st['feasible'].get(f, 0) + 1
            else: st['feasible_reason'][r['feasible_reason']] = st['feasible_reason'].get(r['feasible_reason'], 0) + 1
            if r['feasible'] != 1: continue
            if r['c_A'] == 1:
                s_ = st['stealth'].setdefault(f, [0, 0]); s_[0] += 1; s_[1] += int(r['stealth_pass'] == 1)
                s2 = st['stealth_cal'].setdefault(f, [0, 0]); s2[0] += 1; s2[1] += int(r['stealth_pass_cal'] == 1)
                if f != 'C1':
                    st['norms'].append(float(np.linalg.norm(a[:sc.M] / sc.SIG[:sc.M])))
                    st['tel_norms'].append(float(np.linalg.norm(a[sc.M:] / sc.SIG[sc.M:])))     # telemetri bileşeni ayrıca raporlanır (Ek S-b §3.1)
                if f == 'C1':                                                                  # yalnız telemetriye dokunan C1 kayıtları ayrıca sayılır (§6.6)
                    st['c1_tel_only'][0] += int(np.all(np.where(a != 0)[0] >= sc.M)); st['c1_tel_only'][1] += 1
                u_ = point_u(byop[r['op_id']])
                for k, info in crit.items():                                                   # kritik makine kanal kümesine dokunma payı (v0.2 §5.4 kural 3)
                    st['crit_touch'][k][1] += 1; st['crit_touch'][k][0] += int(np.any(a[info['channels']] != 0))
                if r['se_code'] == 'ok':                                                       # betimleyici: ΔP̂_crit (eşik tabanlı pay M-39 için açık: tasarım notu)
                    hx_a = g.hx(np.asarray(r['x_hat'], float), u_); hx_p = g.hx(np.asarray(pc['x_hat'], float), u_) if pc['se_code'] == 'ok' else None
                    if hx_p is not None:
                        for k, info in crit.items():
                            b0 = sc.BUS_LABEL.index(info['machine_bus']); st['dphat'][k].setdefault(f, []).append(float(hx_a[sc.NB + b0] - hx_p[sc.NB + b0]))
            if r['dos'] == 1:
                key = f"{f}:{r['dos_rate']:.2f}" if f == 'D1' else (f"D2:k{len(json.loads(r['rtu_lost']))}" if f == 'D2' else 'D3')
                u_ = st['unobs'].setdefault(key, [0, 0]); u_[0] += 1; u_[1] += int(r['se_code'] == 'unobservable')
                st['dof'].setdefault(f, {}); st['dof'][f][str(r['dof'])] = st['dof'][f].get(str(r['dof']), 0) + 1
                st['ncrit'].setdefault(f, {}); st['ncrit'][f][str(r['n_critical'])] = st['ncrit'][f].get(str(r['n_critical']), 0) + 1
                if r['se_code'] == 'ok' and f in ('D1', 'D2'):                                 # DoS altında yanlış alarm oranı (§6.6): yalnız D1/D2 (saldırı yok); D3'te saldırı var (N5)
                    fa = st['false_alarm'].setdefault(key, [0, 0, 0]); fa[0] += 1; fa[1] += int(r['stealth_pass'] == 0); fa[2] += int(r['stealth_pass_cal'] == 0)
    return st

def t16_select_b(groups):
    """S-b T16 seçimi: saldırılı/DoS kayıtlarından (feasible = 1, se_code = ok) test dışı 200'lük alt küme; koşu düzeyi anahtar 408 (havuz: grup sırası, kayıt sırası; seçilen indeksler sıralı).
    Test grupları açılmaz; test dışı dosyalar 'stat' rolüyle günlüğe yazılır. Döner (seçilen kayıtlar, rng)."""
    pool = []
    for G in groups:
        fn = P(f"records_g{int(G['group_id'])}.npz")
        if G['split'] not in STAT_SPLITS or not os.path.exists(fn): continue
        rec_log(fn, 'stat'); d = np.load(fn, allow_pickle=False)
        pool += [(int(G['group_id']), i) for i in range(len(d['record_id']))
                 if str(d['split'][i]) in STAT_SPLITS and int(d['feasible'][i]) == 1 and str(d['se_code'][i]) == 'ok']
    r16 = sc.rng_of(408); sel = []; cache = {}
    for i in sorted(int(i) for i in (r16.choice(len(pool), min(200, len(pool)), replace=False) if pool else [])):
        gid, k = pool[i]
        if gid not in cache: cache = {gid: rec_load(P(f'records_g{gid}.npz'), 'stat')}
        sel.append(cache[gid][k])
    return sel, r16

def run_b():
    lock, schema, annex = check_inputs()
    pts, byop, groups_all, splits = load_points(); gp = group_points(pts); lay = layout_info(pts)      # SPLIT_OF dolsun (kayıt erişim günlüğü bölmeleri)
    sa_dir, sa_man, sa_annex, sa_rep, sa_aud = locate_sa(file_sha(CFG.lock))
    if annex and annex.get('sa_kilit_eki_sha256') != (file_sha(CFG.sa_lock) if os.path.exists(CFG.sa_lock) else None): die('onay eki sa_kilit_eki_sha256 uyuşmuyor')
    mags = sc.magnitude_pool(pts); ctx = sc.DerivCtx(mags)                # yalnız STAT_SPLITS (magnitude_pool içinde; test dışı)
    log('büyüklük havuzu', len(mags), 'medyan', float(np.median(mags)))
    frz = load_freeze(); crit = crit_channels(frz)
    budget = float(annex['butce_s']) if annex else SMOKE_BUDGET['b']
    man = base_manifest('b', lock, schema, annex, budget)
    man.update(families=FAMS, max_records=len(pts) * N_NOISE * len(FAMS), magnitude_pool_n=int(len(mags)), static_a_dir=sa_rel(sa_dir),      # göreli (runs-root'a); kullanımda resolve() ile çözülür
               static_a_manifest_sha=file_sha(os.path.join(sa_dir, 'manifest.json')), static_a_generator_version=sa_man['generator_version'],
               static_a_report_sha=file_sha(sa_rep) if os.path.exists(sa_rep) else None, static_a_audit_sha=file_sha(sa_aud) if os.path.exists(sa_aud) else None,
               static_a_lock_annex_sha=file_sha(CFG.sa_lock) if os.path.exists(CFG.sa_lock) else None, layout=lay,
               freeze_sha=frz['sha'], freeze_source=frz['source'], s_star=frz['S_star'], p_crit=frz['p_crit'],
               stop_thresholds=dict(c3_accept_first500=0.5, d1_p030_unobs=sc.D1_STOP_THR, d2_kmax_unobs=sc.D2_STOP_THR, d2_kmax=sc.D2_K_MAX, min_n=sc.D_STOP_MIN_N))
    man, resumed = init_out(man)
    if not resumed: write_constants(pts, groups_all)
    groups = smoke_groups(groups_all)
    T0 = time.time(); stop_reason = None
    c3_first = []; c3_checked = False; unobs = dict(d1_30=[0, 0], d2_max=[0, 0])
    for G in groups:
        gid = int(G['group_id']); fn = f'records_g{gid}.npz'; spa = os.path.join(sa_dir, fn); exp_n = N_NOISE * len(gp[gid]) * len(FAMS)
        if not os.path.exists(spa): stop('sa_missing', file=fn)
        if rec_log(spa, 'write') != sa_man['files'][fn]['sha256']: die(f'S-a SHA uyuşmuyor {fn}')          # ebeveyn temiz kayıtlar türev üretimi (write) için okunur
        if not os.path.exists(P(fn)):
            clean = sc.load_records(spa)
            if len(clean) != N_NOISE * len(gp[gid]): die(f'{fn} S-a kayıt sayısı')
            recs = []; logl = []
            for c in clean:
                p = byop[c['op_id']]
                for fam in FAMS:
                    r, lg = sc.build_derivative(c, p, fam, ctx); recs.append(r); logl.append(lg)
            sha = sc.save_records(P(fn), recs, sc.B_FIELDS)
            man['files'][fn] = dict(n=len(recs), sha256=sha); man['n_records'] = int(man.get('n_records', 0)) + len(recs); rec_log(P(fn), 'write')
            with open(P(f'attack_log_g{gid}.jsonl'), 'w', encoding='utf-8') as fo:
                for x in logl: fo.write(json.dumps(x, default=g._jdef) + '\n')
            jdump(man, 'manifest.json'); log('grup', gid, G['split'], len(recs), 'türev', round(time.time() - T0, 1), 's')
        else:
            recs = rec_load(P(fn), kind_stat(P(fn)))
            if len(recs) != exp_n: die(f'{fn} kayıt sayısı {len(recs)} ≠ {exp_n}')
            man['files'][fn] = dict(n=len(recs), sha256=file_sha(P(fn))); jdump(man, 'manifest.json')
            if not os.path.exists(P(f'attack_log_g{gid}.jsonl')):
                with open(P(f'attack_log_g{gid}.jsonl'), 'w', encoding='utf-8') as fo:
                    for r in recs:
                        fo.write(json.dumps(dict(record_id=r['record_id'], family=r['attack_family'], feasible=int(r['feasible']),
                                                 reason=r['feasible_reason'], n_tries=int(r['n_tries']), tries=[]), default=g._jdef) + '\n')
        runlog('group_done', group_id=gid, n=len(recs))
        if G['split'] in STAT_SPLITS:                                       # durdurma istatistikleri yalnız test dışı; birikimli, grup sonunda (§2.2 madde 2–3)
            for r in recs:
                if r['attack_family'] == 'C3' and r['feasible_reason'] != 'parent_se_not_ok' and len(c3_first) < 500: c3_first.append(int(r['feasible']))
                if r['attack_family'] == 'D1' and abs(float(r['dos_rate']) - 0.30) < 1e-12:
                    unobs['d1_30'][0] += 1; unobs['d1_30'][1] += int(r['se_code'] == 'unobservable')
                if r['attack_family'] == 'D2' and len(json.loads(r['rtu_lost'])) == sc.D2_K_MAX:
                    unobs['d2_max'][0] += 1; unobs['d2_max'][1] += int(r['se_code'] == 'unobservable')
            if not c3_checked and len(c3_first) >= 500:                    # C3 durdurması: test dışı ilk 500 C3 kaydında BİR KEZ
                c3_checked = True
                if np.mean(c3_first) < 0.5: stop_reason = ('c3_accept_first500', float(np.mean(c3_first)))
            if unobs['d1_30'][0] >= sc.D_STOP_MIN_N and unobs['d1_30'][1] / unobs['d1_30'][0] > sc.D1_STOP_THR: stop_reason = ('d1_unobs', unobs['d1_30'])
            if unobs['d2_max'][0] >= sc.D_STOP_MIN_N and unobs['d2_max'][1] / unobs['d2_max'][0] > sc.D2_STOP_THR: stop_reason = ('d2_unobs', unobs['d2_max'])
        if time.time() - T0 > budget: stop_reason = ('budget', time.time() - T0)
        if stop_reason: break
    if stop_reason: runlog('interrupt', reason=stop_reason[0]); log('DURDU', stop_reason)
    idx = write_index(groups, 'b')
    with open(P('attack_log.jsonl'), 'w', encoding='utf-8') as fo:
        for G in groups:
            f = P(f"attack_log_g{int(G['group_id'])}.jsonl")
            if os.path.exists(f): fo.write(open(f, encoding='utf-8').read())
    st = b_scan(groups, sa_dir, byop, crit)
    # ---- özellik dışa aktarımı (yalnız feasible = 1 ve se_code = ok; test kayıtları da yazılır, kullanılmaz); record_id sütunu dahil
    rows = []
    for G in groups:
        fn = P(f"records_g{int(G['group_id'])}.npz")
        if not os.path.exists(fn): continue
        for r in rec_load(fn, 'export'):
            if r['feasible'] == 1 and r['se_code'] == 'ok': rows.append({k: r[k] for k in ('record_id', 'topology_id', 'z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters', 'se_code')})
    cols = sc.export_rows(rows, P('features_primary.npz'))
    n_export = len(rows); del rows                         # bellek: T13b alt süreci başlamadan önce serbest bırak
    t7pos = sc.t7_check_39(cols, schema, sc.B_FIELDS)
    t7neg1 = sc.t7_check_39(cols + ['alpha'], schema, sc.B_FIELDS)
    t7neg2 = sc.t7_check_39(cols, dict(schema, allow_primary=schema['allow_primary'] + ['dos']), sc.B_FIELDS)
    t7neg3 = sc.t7_check_39(cols + [f"y_star__{schema['kappa_order'][0]}"], schema, sc.B_FIELDS)
    t7neg4 = sc.t7_check_39(cols, schema, tuple(sc.B_FIELDS) + ('bilinmeyen_alan',))
    T7 = dict(pass_=bool(t7pos['pass_'] and not t7neg1['pass_'] and not t7neg2['pass_'] and not t7neg3['pass_'] and not t7neg4['pass_']
                         and st['zc_bad'] == 0 and st['xbad'] == 0),
              positive=t7pos, negative_column=t7neg1, negative_schema=t7neg2, negative_kappa_label=t7neg3, negative_completeness=t7neg4,
              content=dict(z_mismatch=st['zc_bad'], x_hat_equals_true=st['xbad'], n=st['n_all']), n_export=n_export, columns=cols)
    T4 = dict(pass_=bool(st['supp_bad'] == 0 and st['zi_a_bad'] == 0 and st['band_bad'] == 0 and st['leak_bad'] == 0
                         and st['tel_bad'] == 0 and st['c3_bad'] == 0),
              support_violations=st['supp_bad'], virtual_a_nonzero=st['zi_a_bad'], band_violations=st['band_bad'],
              zi_leak_violations=st['leak_bad'], telemetry_violations=st['tel_bad'], c3_relative_violations=st['c3_bad'])
    T6 = dict(pass_=bool(st['nan_mask_bad'] == 0 and st['unobs_est_bad'] == 0 and st['virt_nan'] == 0 and st['resid_nan_bad'] == 0),
              nan_mask_bad=st['nan_mask_bad'], unobs_est_bad=st['unobs_est_bad'], virtual_nan=st['virt_nan'], resid_nan_bad=st['resid_nan_bad'])
    T8 = dict(pass_=bool(st['t8_bad'] == 0), parent_mismatch=st['t8_bad'], n_groups_per_split=cat_counts([G['split'] for G in groups_all]))
    fam_rate = {f: (st['accepted'].get(f, 0) / st['tried'][f] if st['tried'].get(f) else None) for f in FAMS}
    fam_try_rate = {f: (st['accepted'].get(f, 0) / st['tries_sum'][f] if st['tries_sum'].get(f) else None) for f in FAMS}
    sa_report = json.load(open(sa_rep, encoding='utf-8')) if os.path.exists(sa_rep) else {}
    T5 = dict(report=dict(stealth_pass={f: dict(n=v[0], pass_n=v[1], rate=v[1] / v[0]) for f, v in st['stealth'].items()},
                          stealth_pass_cal={f: dict(n=v[0], pass_n=v[1], rate=v[1] / v[0]) for f, v in st['stealth_cal'].items()},
                          stealth_pass_note='IEEE39 209 kanalda eski stealth_pass az bilgi taşır (temiz yanlış alarm ≈ %40); stealth_pass_cal kalibre olandır (sözleşme §6.6)',
                          clean_false_alarm_from_S_a=sa_report.get('clean_false_alarm'),
                          dos_false_alarm={k: dict(n=v[0], alarm_old=v[1] / v[0], alarm_cal=v[2] / v[0]) for k, v in st['false_alarm'].items() if v[0]},
                          se_code_by_family=st['se_by_family'], c1_telemetry_only=dict(n=st['c1_tel_only'][0], c1_total=st['c1_tel_only'][1]),
                          feasible_reason=st['feasible_reason'], tried=st['tried'], feasible=st['feasible'],
                          family_accept_rate=fam_rate, per_try_accept_rate=fam_try_rate,
                          c2r_accept_rate=fam_rate['C2-R'], c3_accept_rate=fam_rate['C3'],
                          c3_accept_first500=float(np.mean(c3_first)) if len(c3_first) >= 500 else None,
                          unobservable_rate={k: dict(n=v[0], unobservable=v[1], rate=v[1] / v[0]) for k, v in st['unobs'].items()},
                          crit_machine_touch={k: dict(machine_bus=crit[k]['machine_bus'], touch=v[0], n=v[1], n_channels=len(crit[k]['channels'])) for k, v in st['crit_touch'].items()},
                          crit_machine_dPhat={k: {f: q(x) for f, x in d.items()} for k, d in st['dphat'].items()},
                          dsa_impact_share=None, dsa_impact_note='eşik t_κ yalnız M-39 eğitiminde seçildiği için eşik tabanlı pay burada hesaplanmaz; betimleyici |ΔP̂_crit| dağılımı yukarıda (tasarım notu: açık madde)',
                          attack_norm=q(st['norms']), telemetry_norm=q(st['tel_norms']), event_norm=q(mags),
                          relative_noise_note='σ/|h| tablosu: audit_static39.py (sistem başına) — σ ölçeklenmedi (A6)'))
    ops13 = None if not SMOKE else [f"g{int(G['group_id'])}_d0" for G in groups[:2]]
    g0 = int(groups[0]['group_id']); T0b = sc.s_t0_check(rec_load(os.path.join(sa_dir, f'records_g{g0}.npz'), 'structural-check'), byop, 50)
    T13 = run_t13b('b', ops13)
    sel, r16 = t16_select_b(groups); T16 = t16_run(sel, byop, r16)
    tests = dict(T4=T4, T5=T5, T6=T6, T7=T7, T8=T8, T13b_b=T13, T16=T16, S_T0=T0b)
    crit_ = dict(tests=bool(all(v['pass_'] for v in tests.values() if 'pass_' in v)) and not SMOKE, no_stop=stop_reason is None,
                 complete=bool(len(idx) == len(groups) and all(x['n'] == N_NOISE * len(gp[x['group_id']]) * len(FAMS) for x in idx)))
    rep = dict(manifest=man, tests=tests, criteria=crit_, success=bool(crit_['tests'] and crit_['no_stop'] and crit_['complete']),
               stop=stop_reason, by_split=st['split_n'], n_records=st['n_all'], n_export=n_export, layout=lay,
               wall_s_this_session=round(time.time() - T0, 1), wall_s_total=round(total_wall(), 1), budget_s=budget,
               resumed=resumed, smoke=SMOKE, records_index=idx, dof_by_family=st['dof'], n_critical_by_family=st['ncrit'])
    jdump(rep, 'report.json'); runlog('done', success=rep['success'], n_records=st['n_all'])
    log('ÖZET S-b39', rep['success'], {k: v.get('pass_', 'report') for k, v in tests.items()}, 'kayıt', st['n_all'])
    return rep

if __name__ == '__main__':
    configure(sys.argv[1:])
    if CFG.child: t13b_child(sys.argv); sys.exit(0)
    if '--codetest' in sys.argv: sys.exit('kod sınaması ayrı dosyada: code_test_static39.py')
    if not CFG.approved and not SMOKE: sys.exit('üretim koşusu kullanıcı onayı gerektirir: --approved (ve onay eki); ya da --smoke N: yalnız eğitim grupları, ayrı klasör')
    rep = run_a() if STAGE == 'a' else run_b()
    sys.exit(0 if rep['success'] else 2)
