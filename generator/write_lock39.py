# IEEE39 kilit ve onay eki yazıcısı (plan v4 C4; inceleme #13). IEEE14'te elle yazılan ekteki hata (DURUM:256: audit_verdict yanlış anahtardan null) bu araçla önlenir:
# alanlar dosyalardan okunur, elle yazılmaz; yazımdan sonra verify_locks39 ve static39.verify_annex eşdeğeri denetim çalışır; geçmezse yazılan dosya silinir.
#   python write_lock39.py main  --attest-no-dsa-test-eval (--labelval ieee39_labelval_v1 | --labelval-waived "<kullanıcı kararı>") [--n-groups 120|60] [--ext-run ieee39_full_v1_ext_<v8>] [--gate T] [--note T]
#        → on_kayit/analiz_kumesi_kilidi_ieee39.json (ana + ek koşu + birleşik rapor; B2). 60 grup yedeğinde (--n-groups 60) yalnız ana koşu.
#   python write_lock39.py sa --run runs/ieee39_static_a_<v8> [--gate T] [--decisions T] [--open-item T ...]   → on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_<v8>.json (B3 sonrası; S8: sürüm8 son ekli)
#   python write_lock39.py sb --run runs/ieee39_static_b_<v8> [...]                                          → ..._ek_Sb39_<v8>.json (B4 sonrası; Sa39 üzerine, root_lock_sha ile)
#   python write_lock39.py annex --stage a|b --out PATH --card on_kayit/<kart>.md --budget-s N --speed T --responsible T --hardware T --approval-date YYYY-MM-DD [--approval-note T] [--lock P] [--sa-annex P]
#        → koşu onay eki (static39.verify_annex alanları). Onay tarihi ve bütçe YALNIZ komut satırından gelir; araç onay uydurmaz. pip freeze bu yorumlayıcıdan alınır (static39 ile aynı olmalı).
# Ortak: --dry (yaz-ma, yazdır; bellek içi denetim yine çalışır), --root DIR (depo kökü), --runs-root DIR (runs/ yeri), --overwrite (yalnız on_kayit dışı çıktı için). on_kayit altında VAR olan dosya ASLA üzerine yazılmaz.
# Yalnız standart kütüphane; ANDES/numpy içe aktarılmaz; TDS yok.
import os, sys, json, re, time, hashlib, subprocess, argparse, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
GEN_CORE_SHA = 'e6de3220c705a626bd43861a56f06fb2defe3f990d10031c8b0035746a988533'      # static39.py ile aynı (code_test_static39 eşitliği sınar)
MAIN_SPLIT_SHA = '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17'
EXT_SPLIT_SHA = '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04'
S7_SHA = '6ca1bb35dcb2b1f2d2d7f4fa9986ba4aa46e34adb3501b2fcc17e36ccfe980f4'            # on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md (verify_locks39 FROZEN)
S8_SHA = '70169642e82fa79d7ce2d04938ba6ed4946e8daaf92821cf201699fe0940ceee'            # on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md (verify_locks39 FROZEN)
BUDGET_CAP = dict(a=4 * 3600.0, b=36 * 3600.0)                                         # static39.BUDGET_CAP
REQUIRED_CODE = ('generator/static39.py', 'generator/static_core39.py', 'generator/audit_static39.py', 'generator/code_test_static39.py',
                 'generator/gen_core39.py', 'c3_rules39.json', 'feature_schema_ieee39_1.3.0.json')
CT_CROSS = (('code_test_sha', 'generator/code_test_static39.py'), ('audit_sha', 'generator/audit_static39.py'), ('c3_rules_sha', 'c3_rules39.json'),
            ('combined_report39_sha', 'generator/combined_report39.py'), ('verify_locks39_sha', 'generator/verify_locks39.py'),
            ('feature_schema_sha', 'feature_schema_ieee39_1.3.0.json'), ('static_core39_sha', 'generator/static_core39.py'), ('static39_sha', 'generator/static39.py'),
            ('gen_core39_sha', 'generator/gen_core39.py'))
ANNEX_FIELDS = ('stage', 'kod_sha256', 'sozlesme_sha256', 'lock_sha256', 's7_sha256', 's8_sha256', 'kodtest_rapor_sha256', 'kosu_karti', 'pip_freeze_sha256', 'butce_s', 'hiz_olcumu', 'sorumlu', 'donanim', 'kullanici_onay_tarihi')
CODETEST_TAG = 'ieee39_static_codetest_'
RUN_MAIN, RUN_COMBINED, RUN_LABELVAL = 'ieee39_full_v1', 'ieee39_combined_v1', 'ieee39_labelval_v1'
LOCK_REL = 'on_kayit/analiz_kumesi_kilidi_ieee39.json'
SA_REL_FMT = 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json'                   # S8: kilit eki adları sürüm8 son ekli (static39.SA_LOCK_NAME / SB_LOCK_NAME ile aynı; code_test_static39 sınar)
SB_REL_FMT = 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json'
CONTRACT_REL, S7_REL, S8_REL, SCHEMA_REL = 'on_kayit/IEEE39_VERI_SOZLESMESI.md', 'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md', 'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md', 'feature_schema_ieee39_1.3.0.json'
RUN_FILES = ('labels.json', 'points.json', 'report.json', 'audit.json', 'manifest.json', 'split_assignment.json', 's4_cct.jsonl', 's5_refine.jsonl', 'env_pip_freeze.txt')   # + phase_done_<main|ext>.json
LV_VOLATILE = ('manifest_id', 'created', 'python', 'numpy', 'platform')                  # labelval39.VOLATILE ile aynı (manifest_id tarifi)
LV_MIN_N = 100
LV_INPUTS = ('s4_cct.jsonl', 's5_refine.jsonl', 'points.json')
LV_WAIVER_CLAIM = 'IEEE39 CCT etiketleri 5 s pencereyle, bağımsız doğrulamasız; yanlış-güvenli yönde yanlılık dışlanmadı'   # plan §2, veri kartı iddia sınırı (birebir)
DEFS = ('IEEE39_VERI_SOZLESMESI.md', 'VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md', 'IEEE39_EK60_BAGLAYICILIK_KARTI.md', 'ieee39_freeze.json', 'split_assignment_ieee39.json')

# ---- Açık kabul kümesi: ACCEPT_SETS ve accept_set gövdesi static39 / audit_static39 / combined_report39 / verify_locks39 ile AYNI metindir (code_test_static39 AST ile sınar).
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
def die(m): sys.exit(f'DURDU (fail-closed): {m}')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jload(p): return json.load(open(p, encoding='utf-8'))

class Ctx:
    """Depo kökü ve runs kökü: 'runs/…' yolları runs köküne, ötekiler depo köküne eşlenir (verify_locks39.P ile aynı)."""
    def __init__(self, root, runs):
        self.root = os.path.abspath(root); self.runs = os.path.abspath(runs or os.path.join(self.root, 'runs'))
    def P(self, rel):
        rel = rel.replace('\\', '/')
        return os.path.join(self.runs, rel[len('runs/'):]) if rel.startswith('runs/') else os.path.join(self.root, rel)
    def sha(self, rel): return sha(self.P(rel))
    def sa_rel(self): return SA_REL_FMT.format(v8=self.version()[:8])
    def sb_rel(self): return SB_REL_FMT.format(v8=self.version()[:8])
    def version(self):
        hs = hashlib.sha256()                                  # gen_core39.code_version(['gen_core39.py', 'static_core39.py', 'static39.py'])
        for f in ('gen_core39.py', 'static_core39.py', 'static39.py'): hs.update(open(os.path.join(self.root, 'generator', f), 'rb').read())
        return hs.hexdigest()

def check_out(ctx, path, overwrite):
    """Dondurulmuş dosya kuralı: on_kayit altında VAR olan dosya yazılmaz; başka yerde yalnız --overwrite ile."""
    p = os.path.realpath(path); onk = os.path.realpath(os.path.join(ctx.root, 'on_kayit'))
    if os.path.exists(p):
        if p == onk or p.startswith(onk + os.sep): die(f'on_kayit altında var olan dosya üzerine yazılmaz (dondurulmuş): {path}')
        if not overwrite: die(f'çıktı var (--overwrite yok): {path}')

def ext_gv_of(ctx):
    def f(v8):
        mp = ctx.P(f'runs/ieee39_full_v1_ext_{v8}/manifest.json')
        return jload(mp).get('generator_version') if os.path.exists(mp) else None
    return f
def archive_ok_of(ctx): return lambda v8: os.path.exists(os.path.join(ctx.root, 'generator', 'v39_ext', v8, 'full39.py'))

def lock_problems(ctx, lock):
    """static39.check_inputs eşdeğeri (onay eki ve erişim günlüğü hariç) + kilit SHA'larının tam eşitliği. Döner: (sorun listesi, kabul kümesi | None)."""
    bad = []; acc = None
    sh = lock.get('sha256')
    if not isinstance(sh, dict) or not sh: return ['sha256 sözlüğü yok ya da boş'], None
    for rel, h in sh.items():
        if not os.path.exists(ctx.P(rel)): bad.append(f'eksik {rel}')
        elif ctx.sha(rel) != h: bad.append(f'SHA uyuşmuyor {rel}')
    try: acc = accept_set(lock.get('analysis_set', {}), ext_gv_of(ctx), archive_ok_of(ctx), _fail)
    except _Fail as e: return bad + [f'analysis_set: {e}'], None
    if lock.get('dsa_test_evaluation_before_lock') is not False: bad.append('dsa_test_evaluation_before_lock = false değil')
    need = [f'runs/{RUN_MAIN}/points.json', f'runs/{RUN_MAIN}/split_assignment.json', 'generator/gen_core39.py']
    if acc['run_ext']: need += [f"runs/{acc['run_ext']}/points.json", 'on_kayit/split_assignment_ieee39_ext.json']
    bad += [f'kilit bu girdiyi listelemiyor: {r}' for r in need if r not in sh]
    if sh.get('generator/gen_core39.py') != GEN_CORE_SHA: bad.append('kilitteki gen_core39 SHA beklenenden farklı')
    if sh.get(f'runs/{RUN_MAIN}/split_assignment.json') != MAIN_SPLIT_SHA: bad.append('ana bölme dosyası SHA ≠ MAIN_SPLIT_SHA')
    if acc['run_ext'] and sh.get('on_kayit/split_assignment_ieee39_ext.json') != EXT_SPLIT_SHA: bad.append('ek bölme dosyası SHA ≠ EXT_SPLIT_SHA')
    return bad, acc

def run_verify(ctx, require):
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(HERE, 'verify_locks39.py'), '--root', ctx.root, '--runs-root', ctx.runs, '--require', require],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, r.stdout + r.stderr

def emit(ctx, a, rel, obj, require):
    """Dry: yazdır. Değilse yaz → verify_locks39 --require çalıştır → geçmezse yazılan dosyayı sil ve dur."""
    text = json.dumps(obj, indent=1, ensure_ascii=False)
    if a.dry: print(text); print(f'# --dry: yazılmadı ({rel})'); return 0
    path = ctx.P(rel); check_out(ctx, path, a.overwrite); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
    rc, out = run_verify(ctx, require)
    if rc != 0: os.remove(path); die(f'yazımdan sonra verify_locks39 --require {require} geçmedi; dosya silindi:\n{out}')
    print(f'yazıldı {rel} sha256 {sha(path)}\n{out.strip()}'); return 0

# ---------------------------------------------------------------- ana kilit
def cmd_main(ctx, a):
    if not a.attest_no_dsa_test_eval: die('--attest-no-dsa-test-eval gerekli: DSA test bölmesi değerlendirmesi kilitten önce yapılmadı beyanı kullanıcıdan gelir')
    if bool(a.labelval) == bool(a.labelval_waived): die('tam olarak biri gerekli: --labelval ieee39_labelval_v1 ya da --labelval-waived "<kullanıcı kararı>" (plan §2)')
    n = a.n_groups; T = ACCEPT_SETS.get(n)
    if T is None: die(f'--n-groups {n} kabul kümesinde değil {sorted(ACCEPT_SETS)}')
    ext = None
    if n == 120:
        ext = a.ext_run
        if ext is None:
            c = sorted(x for x in os.listdir(ctx.runs) if re.fullmatch(RUN_MAIN + r'_ext_[0-9a-f]{8}', x) and os.path.isdir(os.path.join(ctx.runs, x)))
            if len(c) != 1: die(f'ek koşu klasörü belirsiz ({c}); --ext-run verin')
            ext = c[0]
    elif a.ext_run: die('--n-groups 60 ile --ext-run birlikte verilemez')
    aset = dict(runs=[f'runs/{RUN_MAIN}'] + ([f'runs/{ext}'] if ext else []), n_groups=n, split_groups=dict(T['split']), fallback_c=T['fallback_c'])
    try: acc = accept_set(aset, ext_gv_of(ctx), archive_ok_of(ctx), _fail)
    except _Fail as e: die(f'analysis_set kabul kümesinde değil: {e}')
    files = []
    for k, rn in (('main', acc['run_names'][0]), ('ext', acc['run_ext'])):
        if rn is None: continue
        d = ctx.P(f'runs/{rn}'); names = list(RUN_FILES) + [f'phase_done_{k}.json']
        miss = [x for x in names if not os.path.exists(os.path.join(d, x))]
        if miss: die(f'{rn}: eksik dosya {miss}')
        if jload(os.path.join(d, 'audit.json')).get('pass_') is not True: die(f'{rn}: audit.json pass_ = true değil')
        pd = jload(os.path.join(d, f'phase_done_{k}.json'))
        if pd.get('success') is not True: die(f'{rn}: phase_done_{k}.json success = true değil')
        if 'audit_sha' in pd and pd['audit_sha'] != sha(os.path.join(d, 'audit.json')): die(f'{rn}: phase_done audit_sha audit.json ile uyuşmuyor')
        stale = [x for x, h in (pd.get('files') or {}).items() if x in names and sha(os.path.join(d, x)) != h]
        if stale: die(f'{rn}: phase_done.files SHA güncel dosyalarla uyuşmuyor (phase_done sonrası değişmiş): {stale}')
        want = MAIN_SPLIT_SHA if k == 'main' else EXT_SPLIT_SHA
        if jload(os.path.join(d, 'manifest.json')).get('split_sha') != want: die(f'{rn}: manifest split_sha ≠ ön kayıtlı bölme SHA')
        if k == 'main' and sha(os.path.join(d, 'split_assignment.json')) != want: die(f'{rn}: split_assignment.json SHA ≠ MAIN_SPLIT_SHA')
        files += [f'runs/{rn}/{x}' for x in names]
    cr = f'runs/{RUN_COMBINED}/report.json'
    if not os.path.exists(ctx.P(cr)): die(f'birleşik rapor yok: {cr}')
    c = jload(ctx.P(cr)); cc = c.get('combined', {})
    if c.get('analysis_acceptance') != json.loads(json.dumps(acc)): die('birleşik raporun analysis_acceptance değeri bu kabul kümesiyle aynı değil (farklı --n-groups/--ext-run ile üretilmiş)')
    if (cc.get('t8') or {}).get('pass_') is not True or cc.get('all_audits_pass') is not True or cc.get('all_phase_done_success') is not True: die('birleşik rapor: t8.pass_ / all_audits_pass / all_phase_done_success true değil')
    for k, rn in (('main', acc['run_names'][0]), ('ext', acc['run_ext'])):                   # birleşik rapor per_run.file_sha güncel dosyalarla aynı (varsa)
        fs = (c.get(k) or {}).get('file_sha') if rn else None
        stale = [] if not fs else [x for x, h in fs.items() if not os.path.exists(ctx.P(f'runs/{rn}/{x}.json')) or ctx.sha(f'runs/{rn}/{x}.json') != h]
        if stale: die(f'{rn}: birleşik rapor file_sha güncel dosyalarla uyuşmuyor: {stale}')
    files.append(cr)
    lv = None
    if a.labelval:
        if a.labelval != RUN_LABELVAL: die(f'--labelval {RUN_LABELVAL} olmalı')
        ld = f'runs/{a.labelval}'; names = ['manifest.json', 'trials.jsonl', 'report.json']
        miss = [x for x in names if not os.path.exists(ctx.P(f'{ld}/{x}'))]
        if miss: die(f'L-val klasöründe eksik: {miss}')
        lr = jload(ctx.P(f'{ld}/report.json')); crit = lr.get('criterion') or {}; lm = jload(ctx.P(f'{ld}/manifest.json'))
        if crit.get('pass_') is not True: die('L-val report.json criterion.pass_ = true değil (çevrilme ya da sonuçsuz koşu): B2 durur, kullanıcıya gidilir (EK60 (v)/(vi))')
        if lm.get('runs') != acc['run_names']: die(f"L-val manifest.runs {lm.get('runs')!r} ≠ analiz kümesi {acc['run_names']!r}")
        want = {f'{r}/{f}': ctx.sha(f'runs/{r}/{f}') for r in acc['run_names'] for f in LV_INPUTS if os.path.exists(ctx.P(f'runs/{r}/{f}'))}
        if len(want) != len(acc['run_names']) * len(LV_INPUTS) or lm.get('inputs') != want: die('L-val girdi SHA değerleri (manifest.inputs) koşuların şimdiki s4/s5/points dosyalarıyla aynı değil')
        mid = hashlib.sha256(json.dumps({k: v for k, v in lm.items() if k not in LV_VOLATILE}, sort_keys=True).encode('utf-8')).hexdigest()
        if not (lm.get('manifest_id') == lr.get('manifest_id') == mid): die('L-val manifest_id: report.manifest_id ≠ manifest.manifest_id ya da manifest içeriğiyle uyuşmuyor')
        if lm.get('gen_core39_sha') != GEN_CORE_SHA: die('L-val manifest.gen_core39_sha ≠ GEN_CORE_SHA')
        if not (isinstance(lr.get('n_safe_sampled'), int) and lr['n_safe_sampled'] >= LV_MIN_N): die(f"L-val n_safe_sampled {lr.get('n_safe_sampled')!r} < {LV_MIN_N}")
        if (lr.get('inconclusive') or {}).get('count') != 0: die('L-val inconclusive.count ≠ 0')
        files += [f'{ld}/{x}' for x in names]
        lv = dict(dir=ld, pass_=True, flips=crit.get('flips'), n_conclusive=(lr.get('rule_of_three') or {}).get('n'), upper_95_pct_bound=(lr.get('rule_of_three') or {}).get('upper_95_pct_bound'))
    else:
        ld = ctx.P(f'runs/{RUN_LABELVAL}')
        if os.path.isdir(ld) and os.listdir(ld): die(f'runs/{RUN_LABELVAL} var ve boş değil: biten ya da yarım L-val koşusu waiver ile gizlenemez, kullanıcıya gidilir')
        lv = dict(waived=True, user_decision=a.labelval_waived, claim_limit=LV_WAIVER_CLAIM)
    files += [f'on_kayit/{x}' for x in DEFS] + ['generator/gen_core39.py', 'generator/combined_report39.py']
    if acc['run_ext']: files += ['on_kayit/split_assignment_ieee39_ext.json', f"generator/v39_ext/{acc['v8']}/full39.py"]
    miss = [f for f in files if not os.path.exists(ctx.P(f))]
    if miss: die(f'kilide girecek dosyalar eksik: {miss}')
    lock = dict(locked_at=time.strftime('%Y-%m-%d %H:%M:%S'), scope='IEEE39 birincil DSA analiz kümesi (EK60 kartı §2; sözleşme §8 "Analiz kümesinin kilitlenmesi")', branch='a', analysis_set=aset)
    if a.gate: lock['gate'] = a.gate
    lock.update(dsa_test_evaluation_before_lock=False, label_validation=lv,
                note='Kilitten sonra bulunan hata (ii)/(vi) ile ele alınır; veri ya da analiz kümesi değişirse önceki ve sonraki sonuçlar raporlanır ve test sonrası sapma olarak kaydedilir.',
                writer='generator/write_lock39.py', writer_sha256=sha(os.path.abspath(__file__)), sha256={f: ctx.sha(f) for f in files})
    if a.note: lock['operator_note'] = a.note
    bad, _ = lock_problems(ctx, lock)
    if bad: die(f'ana kilit bellek içi denetimi geçmedi: {bad}')
    return emit(ctx, a, LOCK_REL, lock, 'main')

# ---------------------------------------------------------------- kilit ekleri Sa39 / Sb39
def annex_problems(ctx, rel, A, parent_rel, files_key, n_groups, root_rel=None):
    """Kilit eki denetimi: verify_locks39.check_annex + static39.locate_sa + IEEE14 B1 dersleri (report_success / audit_verdict kesin true; run_dir göreli)."""
    bad = []
    if not os.path.exists(ctx.P(parent_rel)): return [f'üst dosya yok {parent_rel}']
    if A.get('parent_lock_sha') != ctx.sha(parent_rel): bad.append('parent_lock_sha üst dosya SHA\'sı değil')
    if root_rel and A.get('root_lock_sha') != ctx.sha(root_rel): bad.append('root_lock_sha ana kilit SHA\'sı değil')
    if A.get('parent_files_unchanged') is not True: bad.append('parent_files_unchanged true değil')
    if A.get('report_success') is not True: bad.append('report_success true değil')
    if A.get('audit_verdict') is not True: bad.append(f"audit_verdict true değil ({A.get('audit_verdict')!r}; IEEE14 DURUM:256 hatası)")
    rd = A.get('run_dir'); files = A.get(files_key)
    if not isinstance(rd, str) or not re.fullmatch(r'runs/ieee39_static_[ab]_[0-9a-f]{8}', rd): bad.append(f'run_dir runs/<ad> biçiminde göreli değil: {rd!r}'); return bad
    if not isinstance(files, dict) or not files: return bad + [f'{files_key} yok ya da boş']
    miss = sorted({'manifest.json', 'report.json', 'audit.json'} - set(files))
    if miss: bad.append(f'dosya listesinde eksik {miss}')
    n_rec = sum(1 for k in files if k.startswith('records_g') and k.endswith('.npz'))
    if n_rec != n_groups: bad.append(f'{n_groups} kayıt dosyası beklenirken {n_rec}')
    for k, h in files.items():
        p = ctx.P(f'{rd}/{k}')
        if not os.path.exists(p) or sha(p) != h: bad.append(f'eksik/uyuşmuyor {rd}/{k}')
    return bad

def cmd_static(ctx, a, stage):
    rel = (a.run or '').replace('\\', '/')
    if not re.fullmatch(rf'runs/ieee39_static_{stage}_[0-9a-f]{{8}}', rel): die(f'--run göreli runs/ieee39_static_{stage}_<sürüm8> olmalı (duman klasörü, mutlak yol, "..", sürücü harfi reddedilir): {a.run!r}')
    d = ctx.P(rel)
    if not os.path.isdir(d): die(f'koşu klasörü yok: {d}')
    if not os.path.exists(ctx.P(LOCK_REL)): die(f'ana kilit yok: {LOCK_REL}')
    lock = jload(ctx.P(LOCK_REL)); bad, acc = lock_problems(ctx, lock)
    if bad: die(f'ana kilit doğrulanamadı: {bad}')
    if not all(os.path.exists(os.path.join(d, n)) for n in ('manifest.json', 'report.json', 'audit.json')): die('manifest.json/report.json/audit.json üçlüsü eksik')
    man, rep, aud = (jload(os.path.join(d, n)) for n in ('manifest.json', 'report.json', 'audit.json'))
    V = ctx.version(); lsha = ctx.sha(LOCK_REL)
    if man.get('stage') != stage or man.get('smoke') or rep.get('smoke'): die('manifest aşaması yanlış ya da duman koşusu')
    if man.get('generator_version') != V or V[:8] != rel[-8:]: die('koşu manifestindeki generator_version bu kod sürümüyle (ya da klasör adıyla) uyuşmuyor')
    if man.get('lock_sha') != lsha: die('koşu manifestindeki lock_sha ana kilit dosyasıyla uyuşmuyor')
    for k, f in (('feature_schema_sha', SCHEMA_REL), ('ek_s_sha', 'on_kayit/EK_S_STATIK_TEMIZ.md'), ('ek_sb_sha', 'on_kayit/EK_Sb_SIBER_TUREVLER.md')):
        if man.get(k) != ctx.sha(f): die(f'manifest {k} ≠ {f} SHA')
    if rep.get('success') is not True: die(f'report.json success = true değil ({rep.get("success")!r}): kilit eki yazılmaz')
    if os.path.exists(os.path.join(d, 'stop.json')): die('koşu klasöründe stop.json var')
    if 'pass_' not in aud or not isinstance(aud['pass_'], bool): die("audit.json'da bool 'pass_' alanı yok: audit_verdict üretilemez (IEEE14 DURUM:256 hatası)")
    if aud['pass_'] is not True: die('audit.json PASS değil: kilit eki yazılmaz')
    names = sorted(os.listdir(d))
    if any(not os.path.isfile(os.path.join(d, x)) for x in names): die('koşu klasöründe alt klasör var')
    files = {x: sha(os.path.join(d, x)) for x in names}
    if stage == 'a': parent_rel, root_rel, fkey, scope, n_par = LOCK_REL, None, 'static_a_files', 'IEEE39 statik adım S-a39 (temiz gürültülü ölçüm + WLS-SSE); ana kilide türev eki', len(lock['sha256'])
    else:
        parent_rel, root_rel, fkey, scope = ctx.sa_rel(), LOCK_REL, 'static_b_files', 'IEEE39 statik adım S-b39 (siber türevler; 9 aile); kilit eki Sa39 üzerine türev eki'
        if not os.path.exists(ctx.P(parent_rel)): die(f'kilit eki Sa39 yok: {parent_rel}')
        sa = jload(ctx.P(parent_rel)); sbad = annex_problems(ctx, parent_rel, sa, LOCK_REL, 'static_a_files', acc['n_groups'])
        if sbad: die(f'kilit eki Sa39 doğrulanamadı: {sbad}')
        if man.get('static_a_lock_annex_sha') != ctx.sha(parent_rel): die('manifest static_a_lock_annex_sha ≠ kilit eki Sa39 SHA')
        n_par = len(lock['sha256']) + len(sa['static_a_files'])
    A = dict(locked_at=time.strftime('%Y-%m-%d %H:%M:%S'), scope=scope, parent_lock=parent_rel, parent_lock_sha=ctx.sha(parent_rel))
    if root_rel: A['root_lock_sha'] = ctx.sha(root_rel)
    A.update(parent_files_unchanged=True, parent_files_checked=n_par, run_dir=rel, generator_version=V, report_success=True, audit_verdict=True,
             feature_schema_sha=ctx.sha(SCHEMA_REL), ek_s_sha=ctx.sha('on_kayit/EK_S_STATIK_TEMIZ.md'), ek_sb_sha=ctx.sha('on_kayit/EK_Sb_SIBER_TUREVLER.md'))
    if a.decisions: A['decisions'] = a.decisions
    if a.gate: A['gate'] = a.gate
    A['dsa_test_evaluation_before_lock'] = False
    A['audit_code'] = dict(audit_static39_sha=ctx.sha('generator/audit_static39.py'), code_test_static39_sha=ctx.sha('generator/code_test_static39.py'))
    if a.open_item: A['open_items'] = list(a.open_item)
    if os.path.exists(ctx.P('kaynaklar/sigma/SHA256SUMS')): A['sigma_archive'] = dict(dir='kaynaklar/sigma', sha256sums=ctx.sha('kaynaklar/sigma/SHA256SUMS'))
    A['writer'] = 'generator/write_lock39.py'; A['writer_sha256'] = sha(os.path.abspath(__file__)); A[fkey] = files
    # bellek içi denetim: dosya ve kuyruk (parent_files_checked, parent zinciri) hesaplandığı hâliyle sınanır
    out_rel = ctx.sa_rel() if stage == 'a' else ctx.sb_rel()
    bad = annex_problems(ctx, out_rel, A, parent_rel, fkey, acc['n_groups'], root_rel)
    if bad: die(f'kilit eki bellek içi denetimi geçmedi: {bad}')
    return emit(ctx, a, out_rel, A, 'sa' if stage == 'a' else 'sb')

# ---------------------------------------------------------------- koşu onay eki
def pip_freeze_sha():
    """static39.pip_freeze_text/pip_freeze_sha ile aynı: bu yorumlayıcının pip freeze çıktısı (numpy ve scipy satırı zorunlu)."""
    try:
        r = subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120); fr = r.stdout if r.returncode == 0 else ''
    except Exception as e: die(f'pip freeze alınamadı: {e}')
    if 'numpy==' not in fr or 'scipy==' not in fr: die('pip freeze boş ya da numpy/scipy satırı yok')
    return hashlib.sha256(fr.encode('utf-8')).hexdigest()

def annex_field_problems(ctx, A, stage, lock_sha, sa_sha=None):
    """static39.verify_annex eşdeğeri (gerçek koşu): alanlar, bütçe tavanı, kod/sözleşme/S7/S8/kart/pip/kod sınaması SHA'ları ve çapraz denetim."""
    bad = [f'alan eksik: {k}' for k in ANNEX_FIELDS if k not in A or A[k] in (None, '', {}, [])]
    if stage == 'b' and not A.get('sa_kilit_eki_sha256'): bad.append('alan eksik: sa_kilit_eki_sha256')
    if bad: return bad
    if A['stage'] != stage: bad.append('stage uyuşmuyor')
    b = A['butce_s']
    if not isinstance(b, (int, float)) or isinstance(b, bool) or b <= 0: bad.append('butce_s pozitif sayı değil')
    elif b > BUDGET_CAP[stage]: bad.append(f'butce_s {b} > §9 üst sınırı {BUDGET_CAP[stage]}')
    ck = A['kod_sha256']
    bad += [f'kod SHA listesinde eksik {r}' for r in REQUIRED_CODE if r not in ck]
    bad += [f'kod SHA uyuşmuyor {r}' for r in REQUIRED_CODE if r in ck and (not os.path.exists(ctx.P(r)) or ctx.sha(r) != ck[r])]
    if A['lock_sha256'] != lock_sha: bad.append('lock_sha256 kilitle uyuşmuyor')
    if A['sozlesme_sha256'] != ctx.sha(CONTRACT_REL): bad.append('sozlesme_sha256 uyuşmuyor')
    if not os.path.exists(ctx.P(S7_REL)) or ctx.sha(S7_REL) != A['s7_sha256'] or A['s7_sha256'] != S7_SHA: bad.append('s7_sha256 S7 dosyası/dondurulmuş SHA ile uyuşmuyor')
    if not os.path.exists(ctx.P(S8_REL)) or ctx.sha(S8_REL) != A['s8_sha256'] or A['s8_sha256'] != S8_SHA: bad.append('s8_sha256 S8 dosyası/dondurulmuş SHA ile uyuşmuyor')
    kk = A['kosu_karti']; kp = str(kk.get('path', '')) if isinstance(kk, dict) else ''
    if not (kp.startswith('on_kayit/') and '..' not in kp.split('/') and os.path.exists(ctx.P(kp))): bad.append(f'kosu_karti.path on_kayit altında mevcut dosya değil: {kp}')
    elif ctx.sha(kp) != kk.get('sha256'): bad.append('kosu_karti.sha256 uyuşmuyor')
    if A['pip_freeze_sha256'] != pip_freeze_sha(): bad.append('pip_freeze_sha256 bu ortamla uyuşmuyor')
    V = ctx.version(); ct = ctx.P(f'runs/{CODETEST_TAG}{V[:8]}/report.json')
    if not os.path.exists(ct): bad.append(f'kod sınaması raporu yok: {ct}')
    else:
        if sha(ct) != A['kodtest_rapor_sha256']: bad.append('kodtest_rapor_sha256 uyuşmuyor')
        rep = jload(ct); cm = rep.get('manifest', {})
        if rep.get('all_pass') is not True or cm.get('generator_version') != V: bad.append('kod sınaması raporu geçmemiş ya da farklı kod sürümüne ait')
        bad += [f'kod sınaması raporu güncel değil: {k}' for k, rel in CT_CROSS if cm.get(k) != ctx.sha(rel)]
    if stage == 'b' and sa_sha is not None and A['sa_kilit_eki_sha256'] != sa_sha: bad.append('sa_kilit_eki_sha256 Sa39 ile uyuşmuyor')
    return bad

def cmd_annex(ctx, a):
    st = a.stage; lock_p = os.path.abspath(a.lock) if a.lock else ctx.P(LOCK_REL)
    if not os.path.exists(lock_p): die(f'ana kilit yok: {lock_p}')
    try: dt = datetime.date.fromisoformat(a.approval_date[:10]) if re.match(r'\d{4}-\d{2}-\d{2}', a.approval_date) else None
    except ValueError: dt = None
    if dt is None: die(f'--approval-date YYYY-MM-DD ile başlamalı: {a.approval_date!r}')
    if dt > datetime.date.today(): die('--approval-date gelecekte olamaz')
    if isinstance(a.budget_s, bool) or not (0 < a.budget_s <= BUDGET_CAP[st]): die(f'--budget-s (0, {BUDGET_CAP[st]}] aralığında olmalı (§9 üst sınırı)')
    for nm in ('speed', 'responsible', 'hardware'):
        if not str(getattr(a, nm) or '').strip(): die(f'--{nm} boş olamaz')
    kp = a.card.replace('\\', '/')
    if not (kp.startswith('on_kayit/') and '..' not in kp.split('/') and os.path.exists(ctx.P(kp))): die(f'--card on_kayit altında mevcut dosya olmalı: {a.card!r}')
    sa_sha = None
    if st == 'b':
        sap = os.path.abspath(a.sa_annex) if a.sa_annex else ctx.P(ctx.sa_rel())
        if not os.path.exists(sap): die(f'kilit eki Sa39 yok: {sap}')
        sa_sha = sha(sap)
    A = dict(stage=st, kod_sha256={r: ctx.sha(r) for r in REQUIRED_CODE}, sozlesme_sha256=ctx.sha(CONTRACT_REL), lock_sha256=sha(lock_p), s7_sha256=ctx.sha(S7_REL), s8_sha256=ctx.sha(S8_REL),
             kodtest_rapor_sha256=None, kosu_karti=dict(path=kp, sha256=ctx.sha(kp)), pip_freeze_sha256=pip_freeze_sha(), butce_s=a.budget_s, hiz_olcumu=a.speed, sorumlu=a.responsible,
             donanim=a.hardware, kullanici_onay_tarihi=a.approval_date + (f' ({a.approval_note})' if a.approval_note else ''))
    ct = ctx.P(f'runs/{CODETEST_TAG}{ctx.version()[:8]}/report.json')
    if not os.path.exists(ct): die(f'kod sınaması raporu yok: {ct}')
    A['kodtest_rapor_sha256'] = sha(ct)
    if st == 'b': A['sa_kilit_eki_sha256'] = sa_sha
    A['writer'] = 'generator/write_lock39.py'; A['writer_sha256'] = sha(os.path.abspath(__file__))
    bad = annex_field_problems(ctx, A, st, A['lock_sha256'], sa_sha)
    if bad: die(f'onay eki bellek içi denetimi geçmedi: {bad}')
    text = json.dumps(A, indent=1, ensure_ascii=False)
    if a.dry: print(text); print('# --dry: yazılmadı'); return 0
    out = os.path.abspath(a.out); check_out(ctx, out, a.overwrite); os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8', newline='\n').write(text)
    bad = annex_field_problems(ctx, jload(out), st, sha(lock_p), sa_sha)                  # yazılan dosya yeniden okunur
    if bad: os.remove(out); die(f'yazılan onay eki denetimi geçmedi; dosya silindi: {bad}')
    print(f'yazıldı {out} sha256 {sha(out)}'); return 0

def parser():
    ap = argparse.ArgumentParser(description='IEEE39 kilit ve onay eki yazıcısı (başlık yorumuna bakın)'); sub = ap.add_subparsers(dest='cmd', required=True)
    def common(p):
        p.add_argument('--root'); p.add_argument('--runs-root'); p.add_argument('--dry', action='store_true'); p.add_argument('--overwrite', action='store_true'); p.add_argument('--gate'); return p
    m = common(sub.add_parser('main')); m.add_argument('--attest-no-dsa-test-eval', action='store_true'); m.add_argument('--labelval'); m.add_argument('--labelval-waived')
    m.add_argument('--n-groups', type=int, default=120); m.add_argument('--ext-run'); m.add_argument('--note')
    for nm in ('sa', 'sb'):
        s = common(sub.add_parser(nm)); s.add_argument('--run', required=True); s.add_argument('--decisions'); s.add_argument('--open-item', action='append')
    n = common(sub.add_parser('annex')); n.add_argument('--stage', choices=('a', 'b'), required=True); n.add_argument('--out', required=True); n.add_argument('--card', required=True)
    n.add_argument('--budget-s', type=float, required=True); n.add_argument('--speed', required=True); n.add_argument('--responsible', required=True); n.add_argument('--hardware', required=True)
    n.add_argument('--approval-date', required=True); n.add_argument('--approval-note'); n.add_argument('--lock'); n.add_argument('--sa-annex')
    return ap

def main(argv=None):
    if not __debug__: raise SystemExit('write_lock39: -O ile çalıştırılamaz')
    a = parser().parse_args(argv); ctx = Ctx(a.root or PROJ, a.runs_root)
    return cmd_main(ctx, a) if a.cmd == 'main' else cmd_annex(ctx, a) if a.cmd == 'annex' else cmd_static(ctx, a, a.cmd[1])

if __name__ == '__main__':
    sys.exit(main())
