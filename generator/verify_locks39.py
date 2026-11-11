"""IEEE39 kilit doğrulaması: ana kilit IEEE39, kilit ekleri Sa39 ve Sb39 ve listelenen SHA-256'ları bu depoda (ya da --root ile gösterilen klonda) yeniden hesaplar.
verify_locks.py (IEEE14) DEĞİŞTİRİLMEZ; bu dosya onun IEEE39 eşleniğidir (sözleşme §8).

Kullanım:  python verify_locks39.py [--root DIR] [--runs-root DIR] [--require main|sa|sb]
  --root       depo kökü (varsayılan: bu dosyanın üst klasörü; kök ajan C: klonunu gösterebilir)
  --runs-root  runs/ klasörünün yeri (varsayılan: <root>/runs); kilitlerdeki 'runs/…' yolları buraya eşlenir
  --require    en az hangi kilit zincirinin bulunması zorunlu: main (varsayılan; yalnız ana kilit), sa (ana + Sa39), sb (ana + Sa39 + Sb39).
               S8: Sa39/Sb39 adları sürüm8 son ekli (_ek_Sa39_<v8>.json); <v8> = sha256(gen_core39.py + static_core39.py + static39.py)[:8] (write_lock39.Ctx.version ile aynı).
               Eski son eksiz _ek_Sa39.json "geçersiz kılınmış kanıt"tır: SHA'sı sabit denetlenir, --require'ı KARŞILAMAZ.
               Zorunlu olmayan ek yoksa "henüz yazılmadı" denir ve hata sayılmaz; VAR olan kilit her zaman tam doğrulanır (boş geçemez).
Yalnız standart kütüphane. Çıkış 0 = her şey eşleşti; 1 = en az bir uyuşmazlık/eksik dosya.
Büyük veri dosyaları (DATA_MANIFEST.md) repoda olmayabilir: yoksa ve data_release_sha256.json'da listeliyse "arşivde" sayılır; varsa SHA'sı denetlenir.
"""
import hashlib, json, os, re, sys

def argval(name, default=None): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
ROOT = os.path.abspath(argval('--root', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))
RUNS = os.path.abspath(argval('--runs-root', os.path.join(ROOT, 'runs')))
REQUIRE = argval('--require', 'main')
if REQUIRE not in ('main', 'sa', 'sb'): sys.exit('--require main|sa|sb')

def P(rel):
    rel = rel.replace('\\', '/')
    return os.path.join(RUNS, rel[len('runs/'):]) if rel.startswith('runs/') else os.path.join(ROOT, rel)
def sha(rel): return hashlib.sha256(open(P(rel), 'rb').read()).hexdigest()

RELEASE = set()
if os.path.exists(os.path.join(ROOT, 'data_release_sha256.json')):
    RELEASE = set(json.load(open(os.path.join(ROOT, 'data_release_sha256.json'), encoding='utf-8')))

bad, ok, archived, notes = [], 0, 0, []
def check(rel, want, where):
    global ok, archived
    if not isinstance(want, str) or len(want) < 8: bad.append(f'{where}: geçersiz SHA değeri {rel}'); return
    if not os.path.exists(P(rel)):
        if rel in RELEASE: archived += 1; return
        bad.append(f'{where}: eksik {rel}'); return
    got = sha(rel)
    if not got.startswith(want): bad.append(f'{where}: SHA uyuşmuyor {rel} ({got[:16]} ≠ {want[:16]})')
    else: ok += 1

def load(rel):
    return json.load(open(P(rel), encoding='utf-8'))

def current_version():
    """write_lock39.Ctx.version / gen_core39.code_version(['gen_core39.py', 'static_core39.py', 'static39.py']) ile aynı (stdlib): bu kökteki üç dosyanın bayt birleşiminin SHA-256'sı."""
    hs = hashlib.sha256()
    for f in ('gen_core39.py', 'static_core39.py', 'static39.py'):
        fp = os.path.join(ROOT, 'generator', f)
        if not os.path.exists(fp): sys.exit(f'sürüm hesaplanamadı: {fp} yok')
        hs.update(open(fp, 'rb').read())
    return hs.hexdigest()
V8 = current_version()[:8]
LOCK = 'on_kayit/analiz_kumesi_kilidi_ieee39.json'
SA = f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{V8}.json'      # S8: yalnız bunlar --require sa|sb'yi karşılar
SB = f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{V8}.json'
SA_OLD = 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json'         # S8 ile geçersiz kılınmış kanıt (AGENTS kural 2: değiştirilmez); --require'ı karşılamaz
SA_OLD_SHA = '626fb6f136ba35fc65cc171daa0ca9b784d99429303875bcd8925fec132553ef'

# Açık kabul kümesi (S7 / §3(c) 60 grup yedeği): static39.py ile AYNI metin (code_test_static39 AST ile sınar). Kilit "ne diyorsa o" değildir.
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
class _Fail(Exception): pass
def _fail(m): raise _Fail(m)
ACC = None; N_GROUPS = None

# 1) ana kilit IEEE39
if not os.path.exists(P(LOCK)):
    bad.append(f'ana kilit yok: {LOCK}')
    L = None
else:
    L = load(LOCK)
    if not isinstance(L.get('sha256'), dict) or not L['sha256']: bad.append('ana kilit: sha256 sözlüğü yok ya da boş')
    else:
        for rel, h in L['sha256'].items(): check(rel, h, 'ana kilit IEEE39')
    def _ext_gv(v8):                                           # ek koşu manifest.json: generator_version[:8] = klasör adındaki sürüm8
        mp = P(f'runs/ieee39_full_v1_ext_{v8}/manifest.json')
        return json.load(open(mp, encoding='utf-8')).get('generator_version') if os.path.exists(mp) else None
    try: ACC = accept_set(L.get('analysis_set', {}), _ext_gv, lambda v8: os.path.exists(os.path.join(ROOT, 'generator', 'v39_ext', v8, 'full39.py')), _fail); N_GROUPS = ACC['n_groups']
    except _Fail as e: bad.append(f'ana kilit: {e}')
    if L.get('dsa_test_evaluation_before_lock') is not False: bad.append('ana kilit: dsa_test_evaluation_before_lock = false değil')

def check_annex(rel, files_key, parent_rel, label, root_rel=None):
    """Ek: üst dosyanın SHA'sı + klasör dosya listesi. Boş/eksik liste kabul edilmez (IEEE14 gate B1 dersi): manifest, report, audit ve kayıt dosyaları zorunlu."""
    A = load(rel)
    if not os.path.exists(P(parent_rel)): bad.append(f'{label}: üst dosya yok {parent_rel}'); return A
    check(parent_rel, A.get('parent_lock_sha', ''), f'{label} üst dosya')
    if root_rel is not None:                                   # Sb39: ana kilide de bağlı olmalı (IEEE14 Sb ekindeki root_lock_sha)
        if not os.path.exists(P(root_rel)): bad.append(f'{label}: kök kilit yok {root_rel}')
        else: check(root_rel, A.get('root_lock_sha', ''), f'{label} kök kilit (root_lock_sha)')
    if A.get('parent_files_unchanged') is not True: bad.append(f'{label}: parent_files_unchanged = true değil')
    files = A.get(files_key); rd = A.get('run_dir')
    if not isinstance(files, dict) or not files or not rd: bad.append(f'{label}: {files_key}/run_dir yok ya da boş'); return A
    need = {'manifest.json', 'report.json', 'audit.json'}
    miss = sorted(need - set(files))
    if miss: bad.append(f'{label}: dosya listesinde eksik {miss}')
    n_rec = sum(1 for n in files if n.startswith('records_g') and n.endswith('.npz'))
    if N_GROUPS is not None and n_rec != N_GROUPS: bad.append(f'{label}: {N_GROUPS} kayıt dosyası beklenirken listede {n_rec}')
    for n, h in files.items(): check(rd + '/' + n, h, label)
    return A

# 2a) geçersiz kılınmış eski Sa39 (son eksiz): SHA sabit; yalnız kanıt olarak denetlenir, zinciri ya da --require'ı karşılamaz
if not os.path.exists(P(SA_OLD)): bad.append(f'geçersiz kılınmış kanıt eksik: {SA_OLD}')
elif sha(SA_OLD) != SA_OLD_SHA: bad.append(f'geçersiz kılınmış kanıt SHA uyuşmuyor: {SA_OLD} ({sha(SA_OLD)[:16]} ≠ {SA_OLD_SHA[:16]})')
else:
    ok += 1; notes.append(f'{SA_OLD}: geçersiz kılınmış kanıt (S8; SHA doğrulandı; --require\'ı karşılamaz)')
    try: _od = json.load(open(P(SA_OLD), encoding='utf-8')).get('run_dir')
    except ValueError: _od = None; bad.append(f'geçersiz kılınmış kanıt JSON değil: {SA_OLD}')
    if isinstance(_od, str) and os.path.isdir(P(_od)): check_annex(SA_OLD, 'static_a_files', LOCK, 'geçersiz kılınmış kanıt (eski Sa39)')
    else: notes.append(f'eski Sa39 sabitlenmiş dosyaları atlandı (run_dir yok: {_od!r})')
# 2) kilit eki Sa39 ve Sb39 (üst dosya zinciriyle; yalnız bu sürümün son ekli adları)
sa_exists, sb_exists = os.path.exists(P(SA)), os.path.exists(P(SB))
if sa_exists: check_annex(SA, 'static_a_files', LOCK, 'kilit eki Sa39')
elif REQUIRE in ('sa', 'sb'): bad.append(f'kilit eki Sa39 zorunlu ama yok (yalnız sürüm son ekli kabul edilir): {SA}')
else: notes.append('kilit eki Sa39 henüz yazılmadı')
if sb_exists:
    if not sa_exists: bad.append('Sb39 var ama Sa39 yok (zincir kopuk)')
    else: check_annex(SB, 'static_b_files', SA, 'kilit eki Sb39', root_rel=LOCK)
elif REQUIRE == 'sb': bad.append(f'kilit eki Sb39 zorunlu ama yok (yalnız sürüm son ekli kabul edilir): {SB}')
else: notes.append('kilit eki Sb39 henüz yazılmadı')

# 3) dondurulmuş IEEE39 belgeleri ve çekirdek (verify_locks.py FROZEN listesindeki IEEE39 girdileri; değerler dondurma kayıtlarından)
FROZEN = {
    'generator/gen_core39.py': 'e6de3220c705a626',
    'on_kayit/IEEE39_VERI_SOZLESMESI.md': '35e7810f942ef0d1', 'on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md': '3de0e46926c8ee76',
    'on_kayit/DONDURMA_KAYDI_IEEE39_SOZLESME.md': '43bac5509f5e39c9',
    'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5.md': 'ed7ebe68a410c036a7e4fc4642ad8deae9840683cda53091dcc3f851370059dc',
    'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5a.md': 'f0ed157c89f4418b3912fd9229ff9a222e0efd6a4b6df824202edc2ef59c8937',
    'on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md': '35e9f919b68ca309877aa222b09b5273579288290aa827bf67eb86832a2ec8b1',
    'on_kayit/split_assignment_ieee39.json': '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17',
    'on_kayit/split_assignment_ieee39_ext.json': '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04',
    'on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md': '87c5b7312a0c490387eae7b3d37820d62fe4b13fd14446c54c729af75a1fbb1b',
    'on_kayit/ieee39_freeze.json': 'cbf194f4792a52107f891763e00a1a975b968a2104618b96ef553b5f5f61ca7f',
    'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md': '18866b7af44a53dc8e773dc5c7451b5e46ee119430db8ccba921ed53e2aa75b5',
    'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md': '6ca1bb35dcb2b1f2d2d7f4fa9986ba4aa46e34adb3501b2fcc17e36ccfe980f4',
    'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md': '70169642e82fa79d7ce2d04938ba6ed4946e8daaf92821cf201699fe0940ceee',
    'on_kayit/IEEE39_TEK_MAKINE_KARAR_KAYDI_K1.md': '379d8a682c4d450f92c6328a0994ab96e93907b0dd87dbea2bf771372e85e92c',
    'on_kayit/ieee39_shard_plan.json': '36bb95f319344ce1d3294814648e3837e5248c5b58e9c1fefc5ebd898c6f57b4',
    'on_kayit/EK_S_STATIK_TEMIZ.md': '567d7546', 'on_kayit/EK_Sb_SIBER_TUREVLER.md': 'cec5d55b',
    'on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md': '1f5ce8d0',
}
for rel, h in FROZEN.items(): check(rel, h, 'dondurulmuş')
# 4) σ kaynak arşivi kendi SHA256SUMS listesiyle (ortak)
sums = P('kaynaklar/sigma/SHA256SUMS')
if os.path.exists(sums):
    for line in open(sums, encoding='utf-8'):
        if not line.strip(): continue
        h, name = line.split(maxsplit=1); check('kaynaklar/sigma/' + name.strip().lstrip('*'), h, 'σ arşivi')
else: bad.append('σ arşivi SHA256SUMS yok')

print(f'eşleşen {ok}, arşivde (repoda değil) {archived}, sorun {len(bad)}')
for n in notes: print('  not: ' + n)
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
