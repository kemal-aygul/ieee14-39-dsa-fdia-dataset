# M1-a Adım 1 (koşu kartı on_kayit/EK_M1a_KOSU_KARTI.md, v0.5 dondurulmuş): temiz öğrenilmiş DSA. M1 ortamı (.venv-m1; ANDES yok).
#   python m1a_dsa.py --approved [--out DIR]   → gerçek koşu (onay eki on_kayit/EK_M1a_KOSU_ONAYI.json zorunlu; train + val)
#   python m1a_dsa.py --dry [--out DIR]        → kuru koşu (CT8): kol başına 2 konfig × 1 tohum; YALNIZ eğitim grupları, GroupKFold ile
#                                                sahte doğrulama (val kayıt dosyaları ve val etiketleri hiç okunmaz)
# Ön koşul: <out>/derived_h_trainval.npz (m1a_derive_h.py, ANDES ortamı; kuru koşuda --splits train).
# Test ve cal grubunun kayıt dosyaları hiçbir yolda açılmaz (yükleyici dosyayı açmadan durur). Kalibrasyon bölmesi M1-a'da hiç açılmaz.
import os
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(_k, '1')   # tek süreç, tek iş parçacığı (kart §12)
import sys, json, time, copy, hashlib, platform, subprocess, warnings, numpy as np
import scipy, sklearn, joblib
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
RUNS = os.path.join(PROJ, 'runs')
ONKAYIT = os.path.join(PROJ, 'on_kayit')
CARD_PATH = os.path.join(ONKAYIT, 'EK_M1a_KOSU_KARTI.md')
M1_DOC_PATH = os.path.join(ONKAYIT, 'M1_MODELLEME_5_9.md')
ANNEX_PATH = os.path.join(ONKAYIT, 'EK_M1a_KOSU_ONAYI.json')
LOCK_PATH = os.path.join(ONKAYIT, 'analiz_kumesi_kilidi_ieee14.json')
SA_LOCK_PATH = os.path.join(ONKAYIT, 'analiz_kumesi_kilidi_ieee14_ek_Sa.json')
SCHEMA_PATH = os.path.join(PROJ, 'feature_schema_1.3.0.json')
SA_DIR = os.path.join(RUNS, 'static_a_0411896d')
MAIN_SPLIT = os.path.join(RUNS, 'full_v1', 'split_assignment.json')
EXT_SPLIT = os.path.join(ONKAYIT, 'split_assignment_ext.json')
LABELS = {'runs/full_v1/labels.json': os.path.join(RUNS, 'full_v1', 'labels.json'),
          'runs/full_v1_ext_1342feda/labels.json': os.path.join(RUNS, 'full_v1_ext_1342feda', 'labels.json')}
CARD_SHA = '52d96aac7e674ce3c1c4365a7cea9b870f858043af09aed5a3a71bd35b56b3a7'
M1_DOC_SHA = '00bb7ee1a38071708e1b547c35bc6024e60a86ed278a24a652359f95a9423975'
SCHEMA_SHA = 'b6cc2516a744b70edee18aa467c814291b793a244690ecc3061c88b6af325c5e'
GEN_CORE_SHA = '2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829'
LOCK_SHA = 'e9f2826625a7233d9403f0666a7ec654088cc34947628d66b7227e2f57fc6cf7'
SA_LOCK_SHA = '487ddb24149c45c00d0469e18ddeea821714486126407d58601f216143eb38fd'
MAIN_SPLIT_SHA = 'd7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f'
EXT_SPLIT_SHA = 'a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5'
EXPECT_ROWS = {'train': (1800, 7200), 'val': (450, 1800)}        # (nokta, satır), kart §4.3
NOISE = 4
TEL_CH = list(range(82, 92))                                    # z'nin 10 telemetri kanalı: Pg×5 (82–86), Qg×5 (87–91); P_G1 = z[82]
G1_EXCL = ['x_hat[13]', 'z[82]', 'z[87]']                        # A5-2: V1, P_G1, Q_G1
SEEDS = [20261110, 20261111, 20261112, 20261113, 20261114]       # kaynak: M1 taslağı §1.4 (tohumlar 20261110…20261114; kart §6.4 dondurulan tohumu 20261110 verir)
FROZEN_SEED = 20261110
HP_SEED, BOOT_SEED, BOOT_B = 20261116, 20261120, 1000
N_CFG = 30
ARMS = [('M-LR', 1), ('M-GB', 2), ('M-MLP', 3)]
LABEL_KEYS = {'theta250': 'y250', 'theta200': 'y200'}
BUDGET_S = 4 * 3600.0
OUT_FILES = ['manifest.json', 'access_log.jsonl', 'derived_h_trainval.npz', 'feature_manifest.json', 'hp_space.json', 'hp_trials.jsonl',
             'baselines.json', 'oof_threshold.json', 'report_val.json', 'b2_diag.json', 'model_dsa_theta250.joblib', 'model_dsa_theta200.joblib',
             'model_dsa_theta250.joblib.sha256', 'model_dsa_theta200.joblib.sha256', 'threshold_theta250.json', 'threshold_theta200.json',
             'model_card.md', 't7.json', 't9.json', 'run_log.jsonl']

# Okuma izinleri (kart §4.2, şema 1.3.0): özellik olarak yalnız izin listesindeki alanlar; meta alanlar yalnız süzme/gruplama/katmanlama için.
SCHEMA_ALLOW = ['topology_id', 'kappa_id', 'z', 'sigma', 'mask_avail', 'channel_meta', 'x_hat', 'r', 'r_N', 'J', 'iters', 'se_code']
META_READ = ['record_id', 'op_id', 'group_id', 'split', 'noise_id', 'pidx', 'c_A', 'dos']
FEAT_READ = ['x_hat', 'z', 'mask_avail', 'se_code', 'topology_id', 'kappa_id']

class StopRun(Exception): pass

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def _jdef(o):
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    if isinstance(o, np.bool_): return bool(o)
    return str(o)
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

class Ctx:
    """Çıktı klasörü, izinli bölmeler, günlükler, durdurma ve süre bütçesi."""
    def __init__(self, out, dry, allowed=None, budget_s=BUDGET_S):
        self.out = out; self.dry = dry; self.T0 = time.time(); self.budget_s = budget_s
        self.allowed = set(allowed) if allowed is not None else ({'train'} if dry else {'train', 'val'})
        os.makedirs(out, exist_ok=True)
    def P(self, n): return os.path.join(self.out, n)
    def jdump(self, o, n):
        if self.dry and isinstance(o, dict): o = {'dry': True, **o}
        with open(self.P(n), 'w', encoding='utf-8') as f: json.dump(o, f, indent=1, default=_jdef, ensure_ascii=False)
    def jappend(self, n, o):
        with open(self.P(n), 'a', encoding='utf-8') as f: f.write(json.dumps(o, default=_jdef, ensure_ascii=False) + '\n')
    def alog(self, **kw): self.jappend('access_log.jsonl', dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), step='dsa', **kw))
    def runlog(self, event, **kw): self.jappend('run_log.jsonl', dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), step='dsa', dry=self.dry, event=event, **kw))
    def stop(self, reason, **kw):
        self.runlog('stop', reason=reason, **kw)
        try: self.jdump(dict(stopped=reason, **kw), 'stop.json')
        except Exception: pass
        raise StopRun(f'DURDU: {reason} {kw}')
    def check_budget(self):
        if time.time() - self.T0 > self.budget_s: self.stop('duvar saati bütçesi aşıldı', limit_s=self.budget_s)

# ================================================================ SHA denetimleri
def logfile(ctx, p, kind):
    """Açılan/okunan her dosya path + SHA-256 + tür ile access_log.jsonl'a yazılır (kart §4.2 madde 5)."""
    h = sha(p); ctx.alog(path=os.path.relpath(p, PROJ).replace(os.sep, '/'), sha256=h, kind=kind); return h

def check_inputs(ctx):
    """Kod/kart/kilit/otorite SHA denetimleri; uyuşmazlık durdurur (kart §12). Kilit eki Sa'daki kayıt SHA'larını döndürür."""
    if logfile(ctx, os.path.join(ROOT, 'gen_core.py'), 'kod (SHA denetimi)') != GEN_CORE_SHA: ctx.stop('SHA: gen_core.py değişmiş')
    if logfile(ctx, CARD_PATH, 'dondurulmuş koşu kartı') != CARD_SHA: ctx.stop('SHA: dondurulmuş koşu kartı değişmiş')
    if logfile(ctx, M1_DOC_PATH, 'M1 taslağı (SHA denetimi)') != M1_DOC_SHA: ctx.stop('SHA: M1 taslağı değişmiş')
    if logfile(ctx, SCHEMA_PATH, 'özellik şeması 1.3.0 (izin/yasak listesi)') != SCHEMA_SHA: ctx.stop('SHA: feature_schema_1.3.0.json değişmiş')
    if logfile(ctx, LOCK_PATH, 'ana kilit') != LOCK_SHA: ctx.stop('SHA: ana kilit değişmiş')
    if logfile(ctx, SA_LOCK_PATH, 'kilit eki Sa (static_a_files okundu)') != SA_LOCK_SHA: ctx.stop('SHA: kilit eki Sa değişmiş')
    if logfile(ctx, MAIN_SPLIT, 'bölme otoritesi: yalnız group_id/split okundu') != MAIN_SPLIT_SHA or \
       logfile(ctx, EXT_SPLIT, 'bölme otoritesi: yalnız group_id/split okundu') != EXT_SPLIT_SHA: ctx.stop('SHA: bölme otorite dosyası değişmiş')
    lock = jload(LOCK_PATH)['sha256']
    for k, p in LABELS.items():
        if sha(p) != lock[k]: ctx.stop('SHA: etiket dosyası ana kilitle uyuşmuyor', file=k)
    return jload(SA_LOCK_PATH)['static_a_files']

ANNEX_SCHEMA = """Koşu onay eki şeması (on_kayit/EK_M1a_KOSU_ONAYI.json; m1a_derive_h.py ile aynı):
  kod_sha256 {m1a_derive_h.py, m1a_dsa.py, audit_m1a.py, code_test_m1a.py, gen_core.py: SHA-256} (beşi de zorunlu); kart_sha256;
  pip_freeze_sha256 {m1, andes} (SHA-256 of `python -m pip freeze` çıktısı, UTF-8; her ortam kendi yorumlayıcısıyla);
  kodtest_rapor_sha256 (runs/m1a_codetest/report.json; zorunlu, dosya var olmalı); sorumlu; donanim; kullanici_onay_tarihi"""
CODE_FILES = ('m1a_derive_h.py', 'm1a_dsa.py', 'audit_m1a.py', 'code_test_m1a.py', 'gen_core.py')

def check_annex(ctx):
    """Koşu onay eki (kart §12). Gerçek koşuda fail-closed: dosya, alan, beş kod SHA'sı, kart, kod sınaması raporu ve m1 pip freeze zorunlu.
    Kuru koşuda ek yoksa durum 'yok'; varsa uyuşmazlıklar yalnız kaydedilir. Dönen sözlük manifeste yazılır (annex SHA dahil)."""
    if not os.path.exists(ANNEX_PATH):
        if ctx.dry: return dict(status='yok (kuru koşu)')
        ctx.stop('onay eki yok: on_kayit/EK_M1a_KOSU_ONAYI.json')
    ah = logfile(ctx, ANNEX_PATH, 'onay eki'); A = jload(ANNEX_PATH); bad = []
    for k in ('kod_sha256', 'kart_sha256', 'pip_freeze_sha256', 'kodtest_rapor_sha256', 'sorumlu', 'donanim', 'kullanici_onay_tarihi'):
        if k not in A: bad.append('eksik alan: ' + k)
    code = A.get('kod_sha256') or {}
    for f in CODE_FILES:
        if f not in code: bad.append('kod_sha256 eksik: ' + f)
        elif not os.path.exists(os.path.join(ROOT, f)) or sha(os.path.join(ROOT, f)) != code[f]: bad.append('kod_sha256 uyuşmuyor: ' + f)
    if A.get('kart_sha256') != CARD_SHA: bad.append('kart_sha256')
    rp = os.path.join(RUNS, 'm1a_codetest', 'report.json')
    if not A.get('kodtest_rapor_sha256'): bad.append('kodtest_rapor_sha256 boş')
    elif not os.path.exists(rp): bad.append('kod sınaması raporu yok')
    elif logfile(ctx, rp, 'kod sınaması raporu') != A['kodtest_rapor_sha256']: bad.append('kodtest_rapor_sha256')
    fr = pip_freeze()
    if 'scikit-learn==' not in fr: bad.append('pip freeze boş ya da alınamadı (kod gate N11)')
    if (A.get('pip_freeze_sha256') or {}).get('m1') != hashlib.sha256(fr.encode()).hexdigest(): bad.append('pip_freeze_sha256.m1')
    if bad and not ctx.dry: ctx.stop('SHA: onay eki uyuşmuyor', alanlar=bad)
    ctx.runlog('annex', annex_sha256=ah, mismatches=bad)
    return dict(status='uyuşmuyor (kuru koşu, durdurmaz)' if bad else 'tamam', sha256=ah, mismatches=bad)

def pip_freeze():
    try: return subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout
    except Exception as e: return f'pip freeze alınamadı: {e}'

# ================================================================ yükleme katmanı (kart §4.2)
def load_constants(ctx):
    logfile(ctx, os.path.join(SA_DIR, 'constants.json'), 'meta (SHA kilitte yok)')
    C = jload(os.path.join(SA_DIR, 'constants.json'))
    gs = {int(k): v for k, v in C['group_splits'].items()}; band = {int(k): int(v) for k, v in C['group_band'].items()}
    auth = {}
    for p in (MAIN_SPLIT, EXT_SPLIT):
        for e in jload(p): auth[int(e['group_id'])] = e['split']      # yalnız group_id ve split (N16); alpha/lj okunmaz
    if auth != gs: ctx.stop('bölme uyuşmazlığı: constants.json ≠ otorite dosyaları')
    logfile(ctx, os.path.join(SA_DIR, 'records_index.jsonl'), 'meta (kilit eki Sa)')
    idx = {}
    for line in open(os.path.join(SA_DIR, 'records_index.jsonl'), encoding='utf-8'):
        e = json.loads(line); idx[int(e['group_id'])] = e
    if len(idx) != len(gs) or any(idx[k]['split'] != gs[k] for k in gs): ctx.stop('bölme uyuşmazlığı: records_index.jsonl')
    if [str(x) for x in C['KIND'][82:92]] != ['Pg'] * 5 + ['Qg'] * 5: ctx.stop('telemetri kanal düzeni beklenenden farklı')
    # N5: telemetri kanalları ve G1 dışlaması constants.json ile tutarlı olmalı
    gt = {int(a): int(b) for a, b in C['GEN_TEL']}; g1c = [int(x) for x in C['G1_CHANNELS']]; m_wls = int(C['M_WLS']); nbus = int(C['NB']); ref = int(C['REF'])
    if TEL_CH != list(range(m_wls, m_wls + 10)) or sorted(gt.values()) != list(range(5)): ctx.stop('N5: TEL_CH constants.json (M_WLS/GEN_TEL) ile tutarsız')
    pg1, qg1 = m_wls + gt[ref], m_wls + 5 + gt[ref]
    if g1c[0] != ref or g1c[-2:] != [pg1, qg1] or sorted(G1_EXCL) != sorted([f'x_hat[{nbus - 1 + ref}]', f'z[{pg1}]', f'z[{qg1}]']): ctx.stop('N5: G1 dışlaması G1_CHANNELS ile tutarsız', g1=g1c)
    return C, gs, band, idx

def open_records(ctx, gid, gs, idx, locked):
    """Bölme kilidi: izinli bölme dışındaki grubun kayıt dosyası AÇILMADAN durulur (test/cal; kuru koşuda val de)."""
    sp = gs[gid]
    if sp not in ctx.allowed: ctx.stop('test/cal ya da izinsiz bölme kayıt dosyası açma girişimi', group_id=gid, split=sp)
    fn = f'records_g{gid}.npz'; p = os.path.join(SA_DIR, fn); s = sha(p)
    if s != locked[fn] or s != idx[gid]['sha256']: ctx.stop('SHA: kayıt dosyası kilit eki Sa ile uyuşmuyor', file=fn)
    ctx.alog(path=f'runs/static_a_0411896d/{fn}', sha256=s, kind=f'records:{sp}')
    return np.load(p, allow_pickle=False), sp

def read_field(d, name, kind):
    """Alan okuma izni: 'feat' yalnız şema izin listesi, 'meta' yalnız süzme/gruplama alanları; kâhin alanları hiçbir yolda okunmaz."""
    if kind == 'feat' and name not in SCHEMA_ALLOW: raise StopRun(f'DURDU: özellik olarak izinsiz alan {name}')
    if kind == 'meta' and name not in META_READ: raise StopRun(f'DURDU: meta olarak izinsiz alan {name}')
    return d[name]

def load_labels(ctx, label_files=None):
    """Etiket dosyaları karma içeriklidir: ayrıştır → her girdinin yalnız `split`'ine bak → izinli bölme dışını hemen at (yalnız sayı).
    Saklanan alanlar: y_star, y_star_200, y_star_sys, G, near_flag, split, group_id."""
    labels = {}; dropped = 0; seen = set()
    for k, p in (label_files or LABELS).items():
        raw = jload(p)
        for op, e in raw.items():
            if op in seen: ctx.stop('etiket anahtar kümeleri ayrık değil', op_id=op)
            seen.add(op)
            if e.get('split') not in ctx.allowed: dropped += 1; continue
            labels[op] = dict(y250=e['y_star'], y200=e['y_star_200'], ysys=e['y_star_sys'], G=e['G'], near=bool(e['near_flag']),
                              split=e['split'], group_id=int(e['group_id']))
        del raw
        ctx.alog(path=k, sha256=sha(p), kind=f'karma: atılan {dropped} (kümülatif; değerleri okunmadı/saklanmadı)')
    return labels, dropped

def load_dsa(ctx, labels, gs, band, idx, locked):
    """DSA kümesi (kart §4.3): c_A=0 ∧ dos=0 ∧ se_code=ok ∧ pidx≤4 ∧ G=1; pidx≤4 ⇔ G=1 çapraz sınaması; op_id eşlemesi."""
    cols = {k: [] for k in ('record_id', 'op_id', 'group_id', 'split', 'noise_id', 'pidx', 'xhat', 'tel')}
    lab = {k: [] for k in ('y250', 'y200', 'ysys', 'G', 'near')}
    stats = dict(n_records_all=0, n_nonok=0, n_attack_or_dos=0, n_n1=0)
    for gid in sorted(k for k in gs if gs[k] in ctx.allowed):
        d, sp = open_records(ctx, gid, gs, idx, locked)
        rid, op, pidx = [read_field(d, k, 'meta') for k in ('record_id', 'op_id', 'pidx')]
        cA, dos, se = read_field(d, 'c_A', 'meta'), read_field(d, 'dos', 'meta'), read_field(d, 'se_code', 'feat')
        grp, spl, nid = [read_field(d, k, 'meta') for k in ('group_id', 'split', 'noise_id')]
        topo, kap, mav = [read_field(d, k, 'feat') for k in ('topology_id', 'kappa_id', 'mask_avail')]
        if set(spl.tolist()) != {sp} or set(grp.tolist()) != {gid}: ctx.stop('bölme uyuşmazlığı: kayıt içi split/group_id', group_id=gid)
        stats['n_records_all'] += len(rid)
        for i in range(len(rid)):                                    # pidx ≤ 4 ⇔ G = 1 çapraz sınaması (kayıt kümesine girmeyenler dahil)
            e = labels.get(str(op[i]))
            if pidx[i] <= 4:
                if e is None: ctx.stop('op_id eşleme hatası: DSA kaydının etiketi yok', op_id=str(op[i]))
                if e['G'] != 1: ctx.stop('pidx/G çapraz sınama hatası: pidx≤4 ama G≠1', op_id=str(op[i]))
                if e['split'] != sp or e['group_id'] != gid: ctx.stop('bölme uyuşmazlığı: etiket girdisi', op_id=str(op[i]))
            else:
                if e is not None and e['G'] == 1: ctx.stop('pidx/G çapraz sınama hatası: pidx>4 ama G=1', op_id=str(op[i]))
        keep = (cA == 0) & (dos == 0) & (se == 'ok') & (pidx <= 4)
        stats['n_nonok'] += int(np.sum((pidx <= 4) & (se != 'ok'))); stats['n_attack_or_dos'] += int(np.sum((cA != 0) | (dos != 0))); stats['n_n1'] += int(np.sum(pidx > 4))
        if not np.all(topo[keep] == 'base'): ctx.stop('DSA kaydı taban topolojide değil', group_id=gid)
        if not np.all(kap == 'Line_1@1'): ctx.stop('kappa_id beklenenden farklı', group_id=gid)
        z = read_field(d, 'z', 'feat')
        # kart yorumu: telemetri kanallarının mask_avail'i eksikse (NaN riski) durdurulur
        if not np.all(mav[keep][:, 82:92]): ctx.stop('telemetri kanalı kullanılamıyor (mask_avail)', group_id=gid)
        cols['record_id'] += rid[keep].tolist(); cols['op_id'] += op[keep].tolist(); cols['group_id'] += grp[keep].tolist(); cols['split'] += spl[keep].tolist()
        cols['noise_id'] += nid[keep].tolist(); cols['pidx'] += pidx[keep].tolist()
        cols['xhat'].append(read_field(d, 'x_hat', 'feat')[keep].astype(float)); cols['tel'].append(z[keep][:, 82:92].astype(float))
        for o in op[keep]:
            e = labels[str(o)]
            for k in lab: lab[k].append(e[k])
        del d
    D = dict(record_id=np.array(cols['record_id']), op_id=np.array(cols['op_id']), group_id=np.array(cols['group_id'], int),
             split=np.array(cols['split']), noise_id=np.array(cols['noise_id'], int), pidx=np.array(cols['pidx'], int),
             xhat=np.concatenate(cols['xhat']), tel=np.concatenate(cols['tel']),
             y250=np.array(lab['y250']), y200=np.array(lab['y200']), ysys=np.array(lab['ysys']), G=np.array(lab['G']), near=np.array(lab['near'], bool))
    D['band'] = np.array([band[int(g_)] for g_ in D['group_id']], int)
    for k in ('y250', 'y200', 'ysys'):
        if not np.all(np.isin(D[k], (0, 1))): ctx.stop('etiket değeri 0/1 değil', alan=k)
        D[k] = D[k].astype(int)
    for sp in ctx.allowed:                                          # beklenen sayılar (kart §4.3)
        m = D['split'] == sp; npt = len(set(D['op_id'][m].tolist()))
        if (npt, int(m.sum())) != EXPECT_ROWS[sp]: ctx.stop('beklenen satır sayısından sapma', split=sp, bulunan=(npt, int(m.sum())), beklenen=EXPECT_ROWS[sp])
    stats['n_dsa_rows'] = len(D['record_id'])
    return D, stats

def attach_derived(ctx, D):
    """Adım 0 çıktısını (derived_h_trainval.npz) record_id sırası ve sayısı denetlenerek bağlar."""
    p = ctx.P('derived_h_trainval.npz')
    if not os.path.exists(p): ctx.stop('derived_h_trainval.npz yok (önce m1a_derive_h.py)')
    z = np.load(p, allow_pickle=False)
    if sorted(z['splits'].tolist()) != sorted(ctx.allowed): ctx.stop('derived_h bölme kümesi uyuşmuyor', derived=z['splits'].tolist())
    if not np.array_equal(z['record_id'], D['record_id']): ctx.stop('derived_h record_id sırası/sayısı DSA kümesiyle uyuşmuyor')
    if str(z['gen_core_sha']) != GEN_CORE_SHA: ctx.stop('derived_h gen_core SHA uyuşmuyor')
    D['inj'] = z['inj26'].astype(float); D['p1'] = z['p1_hat'].astype(float); D['inj_buses'] = z['inj_buses'].tolist()
    ctx.alog(path=os.path.relpath(p, PROJ).replace('\\', '/'), sha256=sha(p), kind='derived_h okundu')
    return sha(p)

# ================================================================ özellikler ve T7
def build_features(D):
    """Ham sütun matrisi ve görünümler (kart §5.1). Dönen: X (n×63), sütun adları, görünüm → sütun dizinleri, sütun bildirimi."""
    xn = [f'x_hat[{i}]' for i in range(27)]; tn = [f'z[{c}]' for c in TEL_CH]
    inj_n = [f'h_P[bus{b + 1}]' for b in D['inj_buses']] + [f'h_Q[bus{b + 1}]' for b in D['inj_buses']]
    names = xn + tn + inj_n
    X = np.concatenate([D['xhat'], D['tel'], D['inj']], axis=1)
    ix = {n: i for i, n in enumerate(names)}
    qA = list(range(27)); qB = list(range(37)); qC = list(range(63))
    qBG1 = [i for i in qB if names[i] not in G1_EXCL]
    views = dict(q_A=qA, q_B=qB, q_C=qC, **{'q_B-G1': qBG1})
    decl = []
    for n in names:
        if n.startswith('x_hat'): decl.append(dict(name=n, source_fields=['x_hat'], derivation='ham alan', views=[v for v in views if ix[n] in views[v]]))
        elif n.startswith('z['): decl.append(dict(name=n, source_fields=['z'], derivation='z kanalı (jeneratör telemetrisi)', views=[v for v in views if ix[n] in views[v]]))
        else: decl.append(dict(name=n, source_fields=['x_hat', 'topology_id'], derivation='h(x̂) enjeksiyonu, gen_core.hx, u=1 (taban topoloji); Adım 0', views=['q_C']))
    return X, names, views, decl

def p1_decl():
    return dict(name='P1_hat', source_fields=['x_hat', 'topology_id'], derivation='h(x̂) bara 1 P enjeksiyonu (h dizini 14); B-P1/B-LR1 tek girdisi; Adım 0', views=['B-P1', 'B-LR1', 'incremental'])

def t7_check_cols(decl, schema_allow, schema_forbid):
    """T7 (türetilmiş sütunlar): her sütunun kaynak alanları izin listesinde, yasak listede değil; sütun adları yinelenmez."""
    bad = []
    for c in decl:
        if not c['source_fields'] or not set(c['source_fields']) <= set(schema_allow) or set(c['source_fields']) & set(schema_forbid): bad.append(c['name'])
    dup = len({c['name'] for c in decl}) != len(decl)
    return dict(pass_=bool(not bad and not dup), bad_columns=bad, duplicate_names=bool(dup))

def run_t7(ctx, decl):
    s = jload(SCHEMA_PATH); allow = s['allow']; forbid = sorted({n for v in s['forbid'].values() for n in v})
    pos = t7_check_cols(decl + [p1_decl()], allow, forbid)
    neg1 = t7_check_cols(decl + [dict(name='sızıntı', source_fields=['x_hat', 'h_true'], derivation='yasak kâhin alanı', views=[])], allow, forbid)
    neg2 = t7_check_cols(decl + [dict(name='şema_dışı', source_fields=['x_hat', 'baska_alan'], derivation='şema dışı alan', views=[])], allow, forbid)
    ok_fields = set(META_READ) & set(allow) == set()                   # meta okuma alanları özellik olamaz (şema yasak listesinde)
    res = dict(positive=pos, negative_forbidden_h_true=neg1, negative_not_in_schema=neg2, meta_fields_not_features=bool(ok_fields),
               pass_=bool(pos['pass_'] and not neg1['pass_'] and not neg2['pass_'] and ok_fields), schema_sha=SCHEMA_SHA)
    ctx.jdump(res, 't7.json')
    if not res['pass_']: ctx.stop('T7 başarısız')
    return res

def run_t9(ctx, D, stats, dropped):
    res = dict(n_rows=len(D['record_id']), n_pidx_gt4=int(np.sum(D['pidx'] > 4)), n_G_not1=int(np.sum(D['G'] != 1)),
               pidx_le4_iff_G1=bool(np.all((D['pidx'] <= 4) == (D['G'] == 1))), y_star_sys_equals_y_star=bool(np.array_equal(D['ysys'], D['y250'])),
               label_entries_dropped_count_only=int(dropped), stats=stats,
               n_points_by_split={s: len(set(D['op_id'][D['split'] == s].tolist())) for s in sorted(set(D['split'].tolist()))})
    res['pass_'] = bool(res['n_pidx_gt4'] == 0 and res['n_G_not1'] == 0 and res['pidx_le4_iff_G1'] and res['y_star_sys_equals_y_star'])
    ctx.jdump(res, 't9.json')
    if not res['pass_']: ctx.stop('T9 başarısız', **{k: res[k] for k in ('n_pidx_gt4', 'n_G_not1', 'y_star_sys_equals_y_star')})
    return res

# ================================================================ eşik, metrik, temel çizgiler
def sweep(score, y):
    """Adaylar: ardışık farklı skor değerlerinin orta noktaları; 'skor ≥ thr ⇒ güvenli'. Tamsayı sayımlar (tam eşitlik testi için)."""
    y = np.asarray(y); n_s = int((y == 1).sum()); n_u = int((y == 0).sum())
    if n_s == 0 or n_u == 0: return None
    o = np.argsort(score, kind='stable'); s = np.asarray(score)[o]; yy = y[o]
    k = np.flatnonzero(s[1:] > s[:-1])
    if k.size == 0: return None
    thr = (s[k] + s[k + 1]) / 2; thr = np.where(thr > s[k], thr, s[k + 1])
    cs_s = np.cumsum(yy == 1); cs_u = np.cumsum(yy == 0)
    tn = cs_u[k].astype(np.int64); tp = (n_s - cs_s[k]).astype(np.int64); fs = n_u - tn
    return dict(thr=thr, tp=tp, tn=tn, fs=fs, num=tp * n_u + tn * n_s, n_s=n_s, n_u=n_u)

def find_t(p1, y):
    """B-P1 (kart §6; v1.3 §6.4): P̂_1 ≥ t ⇒ güvensiz; t kayıt düzeyi BA'yı en büyük yapar; adaylar orta noktalar; eşitlikte küçük t."""
    sw = sweep(-np.asarray(p1), y)
    if sw is None: return None
    j = np.flatnonzero(sw['num'] == sw['num'].max())[-1]          # skor uzayında en büyük eşik = P1 uzayında en küçük t
    return float(-sw['thr'][j])

def find_t_pg(pg, y):
    return find_t(pg, y)                                           # B-PG1: z[82] ≥ t' ⇒ güvensiz, aynı kural

def choose_thr(p_oof, y, fs_ref):
    """Kart §7.2: kat dışı tahminlerde 'N_FS ≤ fs_ref' kısıtı altında BA'yı en büyük yapan eşik; eşitlikte küçük FS, sonra küçük eşik."""
    sw = sweep(p_oof, y)
    if sw is None: return 0.5, 'sweep_yok_0.5', None
    feas = np.flatnonzero(sw['fs'] <= fs_ref)
    if feas.size == 0: return 0.5, 'kisit_saglanamadi_0.5', None
    j = feas[np.lexsort((feas, sw['fs'][feas], -sw['num'][feas]))[0]]
    return float(sw['thr'][j]), 'tamam', dict(n_candidates=int(len(sw['thr'])), n_feasible=int(feas.size), oof_fs=int(sw['fs'][j]), oof_ba=float(sw['num'][j] / (2 * sw['n_s'] * sw['n_u'])))

def counts(y, safe):
    y = np.asarray(y); safe = np.asarray(safe).astype(bool)
    return dict(tp=int(np.sum((y == 1) & safe)), fn=int(np.sum((y == 1) & ~safe)), n_fs=int(np.sum((y == 0) & safe)), tn=int(np.sum((y == 0) & ~safe)))

def ba_fs(y, safe):
    c = counts(y, safe); ns, nu = c['tp'] + c['fn'], c['n_fs'] + c['tn']
    ba = 0.5 * (c['tp'] / ns + c['tn'] / nu) if ns and nu else None
    return dict(ba=ba, fs=(c['n_fs'] / nu if nu else None), fs_pay2=(c['n_fs'] / (c['tp'] + c['n_fs']) if (c['tp'] + c['n_fs']) else None),
                false_unsafe=(c['fn'] / ns if ns else None), **c)

def logloss(y, p, eps=1e-15):
    p = np.clip(p, eps, 1 - eps); y = np.asarray(y)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

def auc(y, s):
    return float(roc_auc_score(y, s)) if 0 < np.sum(y) < len(y) else None

def metrics_full(y, p, thr, near, pidx, op, safe_override=None, score=None):
    """Kart §7.3 (kayıt düzeyi). safe_override: eşik kuralı kolu (B-P1, B-PG1) için ŷ; bu kolda olasılık metrikleri (Brier, ECE, log-kaybı) yoktur
    ve sıralama metrikleri `score` ile hesaplanır (yüksek skor = güvenli)."""
    safe = (p >= thr) if safe_override is None else safe_override
    sc = p if score is None else score
    out = dict(thr=thr, n=int(len(y)), **ba_fs(y, safe))
    ok = auc(y, sc) is not None
    out['auc'] = auc(y, sc); out['pr_auc_safe_pos'] = float(average_precision_score(y, sc)) if ok else None
    out['pr_auc_unsafe_pos'] = float(average_precision_score(1 - y, -sc)) if ok else None       # kart yorumu: PR-AUC iki sınıf için de raporlanır
    if p is not None:
        out['brier'] = float(np.mean((p - y) ** 2))
        bins = np.minimum((p * 10).astype(int), 9); rel = []; ece = 0.0
        for b in range(10):
            m = bins == b
            if m.any(): rel.append(dict(bin=b, n=int(m.sum()), mean_p=float(p[m].mean()), frac_safe=float(y[m].mean()))); ece += m.sum() / len(y) * abs(p[m].mean() - y[m].mean())
            else: rel.append(dict(bin=b, n=0))
        out['ece10'] = float(ece); out['reliability'] = rel; out['logloss'] = logloss(y, p)
    m = near
    out['near'] = dict(n=int(m.sum()), **ba_fs(y[m], safe[m])) if m.any() else dict(n=0)
    out['by_pidx'] = {int(k): dict(n=int((pidx == k).sum()), ba=ba_fs(y[pidx == k], safe[pidx == k])['ba']) for k in np.unique(pidx)}
    ops = np.unique(op); incons = []; near_pt = []
    for o in ops:                                                  # kopya tutarsızlığı: aynı noktanın 4 kopyasından en az birinde farklı ŷ
        m2 = op == o; incons.append(len(set(safe[m2].tolist())) > 1); near_pt.append(bool(near[m2][0]))
    incons = np.array(incons); near_pt = np.array(near_pt)
    out['copy_inconsistency'] = dict(n_points=int(len(ops)), rate=float(incons.mean()), rate_near=(float(incons[near_pt].mean()) if near_pt.any() else None),
                                     rate_not_near=(float(incons[~near_pt].mean()) if (~near_pt).any() else None))
    return out

def point_level(y, p, thr, op, near, p1, t):
    """İkincil rapor (kart §7.1): 4 kopyanın ortalaması, nokta düzeyi (model ve B-P1)."""
    ops = np.unique(op); sel = [np.flatnonzero(op == o) for o in ops]
    yp = np.array([y[s][0] for s in sel]); pm = np.array([p[s].mean() for s in sel]); p1m = np.array([p1[s].mean() for s in sel])
    return dict(n_points=int(len(ops)), model=ba_fs(yp, pm >= thr), bp1=ba_fs(yp, p1m < t))

# ================================================================ modeller
def draw_hp():
    """Kart §8: kol başına rng = default_rng(SeedSequence([20261116, k])); 30 çekiliş; parametreler tablo sırasıyla."""
    sp = {}
    for arm, k in ARMS:
        rng = np.random.default_rng(np.random.SeedSequence([HP_SEED, k])); cf = []
        for _ in range(N_CFG):
            if arm == 'M-LR': cf.append(dict(C=float(10 ** rng.uniform(-3, 3))))
            elif arm == 'M-GB':
                cf.append(dict(max_depth=int(rng.integers(2, 5)), max_iter=int(rng.integers(50, 501)), learning_rate=float(np.exp(rng.uniform(np.log(0.01), np.log(0.3)))),
                               min_samples_leaf=int([20, 50, 100][int(rng.integers(0, 3))]), l2_regularization=float(10 ** rng.uniform(-4, 0))))
            else:
                nl = int(rng.integers(1, 3)); hid = [int([16, 32, 64][int(rng.integers(0, 3))]) for _ in range(nl)]   # kart yorumu: birimler yalnız kullanılan katmanlar için çekilir
                cf.append(dict(hidden=hid, alpha=float(10 ** rng.uniform(-5, -1)), lr=float(10 ** rng.uniform(-4, -2))))
        sp[arm] = dict(k=k, rng='default_rng(SeedSequence([20261116, %d]))' % k, configs=cf)
    sp['fixed'] = {'M-LR': dict(penalty='l2', solver='lbfgs', max_iter=5000, tol=1e-6),
                   'M-GB': dict(max_leaf_nodes=None, max_bins=255, early_stopping=False, loss='log_loss'),
                   'M-MLP': dict(activation='relu', solver='adam', batch_size=128, shuffle=True, early_stopping=False, max_epochs=300, patience=20, min_delta=1e-4, inner_test_size=0.1)}
    return sp

def fit_arm(arm, cfg, seed, X, y, g):
    """Dönen model sözlüğü yalnız sklearn nesneleri içerir (denetçi m1a_* içe aktarmadan yükleyebilsin). info'da yakınsama bayrakları (N8)."""
    with warnings.catch_warnings(record=True) as wl:
        warnings.simplefilter('always')
        m = _fit_arm(arm, cfg, seed, X, y, g)
    m['info']['warnings'] = sorted({w.category.__name__ for w in wl})
    return m

def _fit_arm(arm, cfg, seed, X, y, g):
    y = np.asarray(y).astype(int)
    if arm == 'M-GB':
        est = HistGradientBoostingClassifier(loss='log_loss', max_depth=cfg['max_depth'], max_iter=cfg['max_iter'], learning_rate=cfg['learning_rate'],
                                             min_samples_leaf=cfg['min_samples_leaf'], l2_regularization=cfg['l2_regularization'], max_leaf_nodes=None,
                                             max_bins=255, early_stopping=False, random_state=seed).fit(X, y)
        return dict(scaler=None, estimator=est, info=dict(n_iter=int(est.n_iter_)))
    sc = StandardScaler().fit(X); Z = sc.transform(X)               # kart yorumu: ölçekleme eğitim bölmesinin tamamıyla (iç-durdurma kısmı dahil) uydurulur
    if arm == 'M-LR':
        est = LogisticRegression(C=cfg['C'], penalty='l2', solver='lbfgs', max_iter=5000, tol=1e-6).fit(Z, y)
        return dict(scaler=sc, estimator=est, info=dict(n_iter=int(np.max(est.n_iter_)), hit_max_iter=bool(int(np.max(est.n_iter_)) >= 5000)))
    itr, ist = next(GroupShuffleSplit(n_splits=1, test_size=0.1, random_state=seed).split(Z, y, g))
    # N1: sklearn 1.7.2 tamsayı random_state'ten her partial_fit'te RNG'yi yeniden kurar (minibatch sırası her devirde aynı kalır);
    # bu yüzden model başına bir kez kurulan RandomState nesnesi verilir (her devir deterministik olarak yeniden karıştırılır).
    mlp = MLPClassifier(hidden_layer_sizes=tuple(cfg['hidden']), activation='relu', solver='adam', alpha=cfg['alpha'], batch_size=128,
                        learning_rate_init=cfg['lr'], shuffle=True, early_stopping=False, random_state=np.random.RandomState(seed))
    best = np.inf; best_w = None; best_ep = 0; cnt = 0; ep = 0
    for ep in range(1, 301):
        if ep == 1: mlp.partial_fit(Z[itr], y[itr], classes=[0, 1])
        else: mlp.partial_fit(Z[itr], y[itr])
        ll = logloss(y[ist], mlp.predict_proba(Z[ist])[:, 1])
        if ll > best - 1e-4: cnt += 1                               # kart yorumu: 'iyileşme' en iyi iç-durdurma kaybına göre mutlak 1e-4 (sklearn n_iter_no_change mantığı)
        else: cnt = 0
        if ll < best: best = ll; best_ep = ep; best_w = ([w.copy() for w in mlp.coefs_], [b.copy() for b in mlp.intercepts_])
        if cnt >= 20: break
    mlp.coefs_, mlp.intercepts_ = best_w
    return dict(scaler=sc, estimator=mlp, info=dict(n_epochs_run=int(ep), best_epoch=int(best_ep), reached_max_epochs=bool(ep == 300 and cnt < 20), inner_train_rows=int(len(itr)), inner_stop_rows=int(len(ist)), inner_stop_logloss=float(best)))

def predict_safe(m, X):
    Z = X if m['scaler'] is None else m['scaler'].transform(X)
    return m['estimator'].predict_proba(Z)[:, 1]

def oof_predict(fit, predict, X, y, g, n_splits=5):
    """GroupKFold(5, group_id) kat dışı tahminler; her katta bütün uydurma yalnız o katın eğitim kısmında (kart §7.2, N12)."""
    oof = np.full(len(y), np.nan); fold = np.full(len(y), -1)
    for f, (a, b) in enumerate(GroupKFold(n_splits=n_splits).split(X, y, g)):
        m = fit(X[a], y[a], g[a]); oof[b] = predict(m, X[b]); fold[b] = f
    return oof, fold

def bp1_oof(p1, y, g):
    safe = np.zeros(len(y), bool); ts = []
    for a, b in GroupKFold(n_splits=5).split(p1, y, g):
        t = find_t(p1[a], y[a]); ts.append(t); safe[b] = p1[b] < t  # B-P1'in t'si her katın eğitim kısmında yeniden bulunur (N11)
    return safe, ts

def lr1_fit(p1, y):
    sc = StandardScaler().fit(p1.reshape(-1, 1))
    return dict(scaler=sc, estimator=LogisticRegression(C=1e6, solver='lbfgs', max_iter=5000, tol=1e-8).fit(sc.transform(p1.reshape(-1, 1)), y), info={})   # kart yorumu: P̂_1 standartlaştırılır (cezasız uyum için sayısal koşullama)

def lr1_pred(m, p1): return m['estimator'].predict_proba(m['scaler'].transform(p1.reshape(-1, 1)))[:, 1]

# ================================================================ bootstrap ve H5 (kart §7.4)
def boot_weights(groups, bands, B=BOOT_B, seed=BOOT_SEED):
    """Doğrulama grupları band'a göre katmanlanır; her bantta kendi grupları içinden yerine koyarak çekilir.
    kart yorumu: rng = default_rng(seed); her yeniden örneklemde bantlar artan sırada, rng.integers(0, n_band, n_band)."""
    ug = np.unique(groups); gb = {int(u): int(bands[groups == u][0]) for u in ug}
    band_groups = {b: [u for u in ug if gb[int(u)] == b] for b in sorted(set(gb.values()))}
    rng = np.random.default_rng(seed); pos = {int(u): i for i, u in enumerate(ug)}
    W = np.zeros((B, len(ug)))
    for r in range(B):
        for b, gl in band_groups.items():
            ch = rng.integers(0, len(gl), len(gl))
            for c in ch: W[r, pos[int(gl[c])]] += 1
    return ug, W

def group_agg(groups, ug, ind):
    """ind: (n, k) 0/1 göstergeleri; grup başına toplamlar (G, k)."""
    pos = {int(u): i for i, u in enumerate(ug)}; gi = np.array([pos[int(x)] for x in groups]); out = np.zeros((len(ug), ind.shape[1]))
    np.add.at(out, gi, ind); return out

def arm_stats(W, groups, ug, y, safe, mask=None):
    """Her yeniden örneklem için BA ve FS (eşli, aynı satırlar); mask: alt küme (t bandı)."""
    m = np.ones(len(y), bool) if mask is None else mask
    ind = np.stack([(y == 1) & m, (y == 0) & m, (y == 1) & safe & m, (y == 0) & ~safe & m, (y == 0) & safe & m], 1).astype(float)
    S = W @ group_agg(groups, ug, ind); ns, nu, tp, tn, fs = S.T
    with np.errstate(divide='ignore', invalid='ignore'):
        ba = 0.5 * (tp / ns + tn / nu); fsr = fs / nu
    bad = (ns == 0) | (nu == 0); ba[bad] = np.nan; fsr[bad] = np.nan
    return ba, fsr

def ci(a):
    a = a[np.isfinite(a)]
    return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))] if a.size else [None, None]

def h5_decide(y, safe_m, safe_b, W, groups, ug, mask=None):
    """H5: Δ_BA aralığının alt ucu > 0 ve Δ_FS nokta değeri ≤ 0. Tanımsız: y*=0 satırı yok (kart §7.4).
    kart yorumu: y*=1 satırı da yoksa BA tanımsızdır; bu durum da 'tanımsız' sayılır (en muhafazakâr okuma)."""
    m = np.ones(len(y), bool) if mask is None else mask
    if not np.any((y == 0) & m) or not np.any((y == 1) & m): return dict(status='tanımsız', reasons=['sınıf yok'], n=int(m.sum()))
    pm, pb = ba_fs(y[m], safe_m[m]), ba_fs(y[m], safe_b[m])
    dba, dfs = pm['ba'] - pb['ba'], pm['fs'] - pb['fs']
    bm, fm = arm_stats(W, groups, ug, y, safe_m, mask); bb, fb = arm_stats(W, groups, ug, y, safe_b, mask)
    dbs, dfss = bm - bb, fm - fb; lo, hi = ci(dbs); flo, fhi = ci(dfss)
    reasons = []
    if not (lo is not None and lo > 0): reasons.append('BA farkı gösterilemedi')
    if not (dfs <= 0): reasons.append('FS daha yüksek')
    return dict(status='geçti' if not reasons else 'geçmedi', reasons=reasons, delta_ba=dba, delta_ba_ci95=[lo, hi], delta_fs=dfs, delta_fs_ci95=[flo, fhi],
                ba_model=pm['ba'], ba_bp1=pb['ba'], fs_model=pm['fs'], fs_bp1=pb['fs'], n_undefined_resamples=int(np.sum(~np.isfinite(dbs))), n=int(m.sum()))

def t_band(p1_tr, t, p1_va, k_frac=0.2):
    """Kart §5.3(a): eğitim satırlarının t'ye en yakın %20'sini içeren P̂_1 aralığı [t−δ1, t+δ2].
    kart yorumu: mutlak uzaklığa göre ceil(0,2 n) en yakın satır (kararlı sıralama); δ1, δ2 bu satırların uç değerlerinden."""
    n = len(p1_tr); k = int(np.ceil(k_frac * n)); o = np.argsort(np.abs(p1_tr - t), kind='stable')[:k]
    lo, hi = float(p1_tr[o].min()), float(p1_tr[o].max())
    return dict(lo=lo, hi=hi, delta1=float(t - lo), delta2=float(hi - t), k_rows=k), (p1_va >= lo) & (p1_va <= hi)

# ================================================================ HP arama
def sel_key(means):
    """Seçim: en büyük 5-tohum ortalama BA (p=0,5); eşitlikte küçük log-kaybı; o da eşitse küçük k (kart yorumu; 12 hane yuvarlama)."""
    return sorted(means, key=lambda r: (-round(r['ba'], 12), round(r['ll'], 12), r['k']))[0]

def run_search(ctx, S, label, arm, view, hp, seeds, ncfg):
    """arm × görünüm için konfig × tohum denemeleri; her deneme hp_trials.jsonl'a yazılır. Dönen: konfig başına ortalamalar."""
    D, part = S['D'], S['part']; cols = S['views'][view]; Xtr, Xva = S['X'][part['tr']][:, cols], S['X'][part['va']][:, cols]
    ytr, yva = S[LABEL_KEYS[label]][part['tr']], S[LABEL_KEYS[label]][part['va']]; gtr = D['group_id'][part['tr']]; res = []
    for k in range(ncfg):
        cfg = hp[arm]['configs'][k]; bas, lls, shas = [], [], []
        for sd in seeds:
            ctx.check_budget(); t0 = time.perf_counter()
            m = fit_arm(arm, cfg, sd, Xtr, ytr, gtr); ptr, pva = predict_safe(m, Xtr), predict_safe(m, Xva)
            dt = time.perf_counter() - t0; S['timing'].setdefault(f'{arm}|{view}', []).append(dt)
            mt, mv = ba_fs(ytr, ptr >= 0.5), ba_fs(yva, pva >= 0.5)
            ps = hashlib.sha256(np.ascontiguousarray(pva).tobytes()).hexdigest()[:16]
            ctx.jappend('hp_trials.jsonl', dict(dry=ctx.dry, val_is_pseudo=ctx.dry, label=label, arm=arm, view=view, k=k, config=cfg, seed=sd, info=m['info'], seconds=round(dt, 3),
                                                 train=dict(ba=mt['ba'], fs=mt['fs'], logloss=logloss(ytr, ptr), auc=auc(ytr, ptr)),
                                                 val=dict(ba=mv['ba'], fs=mv['fs'], logloss=logloss(yva, pva), auc=auc(yva, pva)), val_pred_sha=ps))
            bas.append(mv['ba']); lls.append(logloss(yva, pva)); shas.append(ps)
        res.append(dict(k=k, ba=float(np.mean(bas)), ll=float(np.mean(lls)), seed_identical=bool(len(set(shas)) == 1)))
    return res

# ================================================================ bir θ hattı
def run_line(ctx, S, label, hp, seeds, ncfg):
    D, part, X = S['D'], S['part'], S['X']; tr, va = part['tr'], part['va']; y = S[LABEL_KEYS[label]]; ytr, yva = y[tr], y[va]
    gtr, gva = D['group_id'][tr], D['group_id'][va]; p1 = D['p1']; tel0 = D['tel'][:, 0]
    out = dict(label=label)
    # --- temel çizgiler (kart §6): yalnız eğitim satırlarından
    t = find_t(p1[tr], ytr); tp_ = find_t_pg(tel0[tr], ytr); lr1 = lr1_fit(p1[tr], ytr)
    base = dict(B_P1=dict(t=t, train=ba_fs(ytr, p1[tr] < t)), B_PG1=dict(t_prime=tp_, train=ba_fs(ytr, tel0[tr] < tp_)),
                B_LR1=dict(p_thr=0.5, coef=lr1['estimator'].coef_.tolist(), intercept=lr1['estimator'].intercept_.tolist(), train=ba_fs(ytr, lr1_pred(lr1, p1[tr]) >= 0.5)))
    S['baselines'][label] = base; log(label, 'B-P1 t =', round(t, 5))
    # --- arama: q_B × üç kol
    res = {}
    for arm, _ in ARMS:
        res[arm] = run_search(ctx, S, label, arm, 'q_B', hp, seeds, ncfg); log(label, arm, 'arama tamam', round(time.time() - ctx.T0), 's')
    best_arm_cfg = {arm: sel_key(res[arm]) for arm, _ in ARMS}
    win = sorted(best_arm_cfg.items(), key=lambda kv: (-round(kv[1]['ba'], 12), round(kv[1]['ll'], 12), [a for a, _ in ARMS].index(kv[0])))[0]
    arm_w, k_w = win[0], win[1]['k']; cfg_w = hp[arm_w]['configs'][k_w]
    out['selection'] = dict(per_arm=best_arm_cfg, selected_arm=arm_w, selected_k=k_w, config=cfg_w, criterion='5-tohum ort. doğrulama kayıt-düzeyi BA (p=0,5); eşitlikte düşük log-kaybı',
                            seed_identical_LR_GB={a: all(r['seed_identical'] for r in res[a]) for a in ('M-LR', 'M-GB')})
    # --- ablation (yalnız tanısal): M-GB ve (farklıysa) seçilen kol, aynı konfigler × tohumlar
    abl = {}
    for arm in (['M-GB'] + ([arm_w] if arm_w != 'M-GB' else [])):
        for view in ('q_A', 'q_C', 'q_B-G1'):
            r = run_search(ctx, S, label, arm, view, hp, seeds, ncfg); b = sel_key(r); abl[f'{arm}|{view}'] = dict(best_k=b['k'], val_ba_mean=b['ba'], val_logloss_mean=b['ll'])
        abl[f'{arm}|q_B'] = dict(best_k=best_arm_cfg[arm]['k'], val_ba_mean=best_arm_cfg[arm]['ba'], val_logloss_mean=best_arm_cfg[arm]['ll'])
    out['ablation_diagnostic'] = abl; log(label, 'ablation tamam', round(time.time() - ctx.T0), 's')
    # --- dondurulan model ve eşik (kart §7.2)
    cols = S['views']['q_B']; Xq = X[:, cols]
    def eval_seed(sd):
        fit = lambda a, b, c: fit_arm(arm_w, cfg_w, sd, a, b, c)
        oof, fold = oof_predict(fit, predict_safe, Xq[tr], ytr, gtr)
        bsafe, bts = bp1_oof(p1[tr], ytr, gtr); fs_ref = counts(ytr, bsafe)['n_fs']
        thr, status, det = choose_thr(oof, ytr, fs_ref)
        m = fit_arm(arm_w, cfg_w, sd, Xq[tr], ytr, gtr)
        return dict(model=m, thr=thr, status=status, det=det, oof=oof, fold=fold, fs_ref=fs_ref, bsafe=bsafe, bts=bts)
    prim = eval_seed(FROZEN_SEED); m = prim['model']; thr = prim['thr']
    ptr, pva = predict_safe(m, Xq[tr]), predict_safe(m, Xq[va])
    nu_tr = int(np.sum(ytr == 0))
    ctx.runlog('line_threshold', label=label, thr=thr, status=prim['status'])
    S['oof'][label] = dict(thr=thr, status=prim['status'], detail=prim['det'], fs_ref_count=int(prim['fs_ref']), fs_ref_rate=(prim['fs_ref'] / nu_tr if nu_tr else None),
                           n_unsafe_train=nu_tr, bp1_fold_t=prim['bts'], oof_model=ba_fs(ytr, prim['oof'] >= thr), oof_bp1=ba_fs(ytr, prim['bsafe']),
                           frozen_model_train=ba_fs(ytr, ptr >= thr), seed=FROZEN_SEED,
                           note='kat dışı FS ile dondurulmuş modelin eğitim FS\'si yan yana (kart §7.2, N13)')
    # --- doğrulama (ya da kuru koşuda sahte doğrulama) değerlendirmesi
    near, pidx, op = D['near'][va], D['pidx'][va], D['op_id'][va]
    safe_m = pva >= thr; safe_b = p1[va] < t; safe_pg = tel0[va] < tp_; pl = lr1_pred(lr1, p1[va])
    rep = dict(rows=dict(n=int(len(va)), n_safe=int(np.sum(yva == 1)), n_unsafe=int(np.sum(yva == 0)), n_points=int(len(np.unique(op))), n_groups=int(len(np.unique(gva)))),
               frozen=dict(arm=arm_w, k=k_w, config=cfg_w, seed=FROZEN_SEED, view='q_B', info=m['info'], thr=thr, thr_status=prim['status']),
               model=metrics_full(yva, pva, thr, near, pidx, op), B_P1=metrics_full(yva, None, t, near, pidx, op, safe_override=safe_b, score=-p1[va]),
               B_PG1=metrics_full(yva, None, tp_, near, pidx, op, safe_override=safe_pg, score=-tel0[va]), B_LR1=metrics_full(yva, pl, 0.5, near, pidx, op))
    rep['B_P1']['note'] = 'eşik kuralı: P̂_1 ≥ t ⇒ güvensiz; olasılık metrikleri yok'; rep['B_PG1']['note'] = 'eşik kuralı: z[82] ≥ t_prime ⇒ güvensiz; olasılık metrikleri yok'
    rep['baselines_train'] = base; rep['selection'] = out['selection']; rep['ablation_diagnostic'] = out['ablation_diagnostic']
    ug, W = S['boot']
    rep['h5'] = h5_decide(yva, safe_m, safe_b, W, gva, ug)
    rep['h5_caveat'] = 'konfigürasyon ve kol doğrulamada seçildi, seçim bootstrap içinde yinelenmiyor; aralık iyimserdir; kesin değer M2-c'
    rep['point_level_secondary'] = point_level(yva, pva, thr, op, near, p1[va], t)
    # --- tohum ortalamalı H5 (ikincil): her tohumun kendi modeli, kendi kat dışı eşiği
    sh = []
    for sd in seeds:
        e = prim if sd == FROZEN_SEED else eval_seed(sd); pv = predict_safe(e['model'], Xq[va]); h = h5_decide(yva, pv >= e['thr'], safe_b, W, gva, ug)
        sh.append(dict(seed=sd, thr=e['thr'], status=h['status'], delta_ba=h.get('delta_ba'), delta_ba_ci95=h.get('delta_ba_ci95'), delta_fs=h.get('delta_fs')))
    ok = [s_ for s_ in sh if s_['delta_ba'] is not None]
    rep['h5_seed_mean_secondary'] = dict(per_seed=sh, mean_delta_ba=(float(np.mean([s_['delta_ba'] for s_ in ok])) if ok else None), mean_delta_fs=(float(np.mean([s_['delta_fs'] for s_ in ok])) if ok else None))
    # --- t bandı (kart §5.3a)
    band, inb = t_band(p1[tr], t, p1[va])
    hb = h5_decide(yva, safe_m, safe_b, W, gva, ug, mask=inb)
    rep['t_band'] = dict(band=band, n_rows_in_band=int(inb.sum()), n_safe=int(np.sum((yva == 1) & inb)), n_unsafe=int(np.sum((yva == 0) & inb)),
                         delta_ba=hb.get('delta_ba'), delta_ba_ci95=hb.get('delta_ba_ci95'), delta_fs=hb.get('delta_fs'), status=hb['status'], descriptive_only=True)
    # --- artımlı bilgi (kart §5.3b): M-GB'nin q_B'deki en iyi konfigürasyonu, [P̂_1, artıklar] girdisi, arama yok
    k_gb = best_arm_cfg['M-GB']['k']; cfg_gb = hp['M-GB']['configs'][k_gb]
    def resid_fit(a_x, a_p1):
        P = np.c_[np.ones(len(a_p1)), a_p1]; coef = np.linalg.lstsq(P, a_x, rcond=None)[0]; return coef
    def resid_apply(coef, x, pp): return np.c_[pp, x - np.c_[np.ones(len(pp)), pp] @ coef]
    def inc_fit(a, b, c):   # a = [P1 | X(37)] sütun düzeni; kat içinde artık katsayıları o katın eğitim kısmında
        coef = resid_fit(a[:, 1:], a[:, 0]); return dict(coef=coef, m=fit_arm('M-GB', cfg_gb, FROZEN_SEED, resid_apply(coef, a[:, 1:], a[:, 0]), b, c))
    def inc_pred(mm, a): return predict_safe(mm['m'], resid_apply(mm['coef'], a[:, 1:], a[:, 0]))
    A = np.c_[p1, Xq]; oofi, _ = oof_predict(inc_fit, inc_pred, A[tr], ytr, gtr)
    thr_i, st_i, _ = choose_thr(oofi, ytr, prim['fs_ref'])
    aucs = []
    for sd in seeds:
        coef = resid_fit(Xq[tr], p1[tr]); mi = fit_arm('M-GB', cfg_gb, sd, resid_apply(coef, Xq[tr], p1[tr]), ytr, gtr)
        aucs.append(auc(yva, predict_safe(mi, resid_apply(coef, Xq[va], p1[va]))))
    coef = resid_fit(Xq[tr], p1[tr]); mi = fit_arm('M-GB', cfg_gb, FROZEN_SEED, resid_apply(coef, Xq[tr], p1[tr]), ytr, gtr)
    pi = predict_safe(mi, resid_apply(coef, Xq[va], p1[va]))
    oofl, _ = oof_predict(lambda a, b, c: lr1_fit(a, b), lambda mm, a: lr1_pred(mm, a), p1[tr], ytr, gtr)
    thr_l, st_l, _ = choose_thr(oofl, ytr, prim['fs_ref'])
    safe_i, safe_l = pi >= thr_i, pl >= thr_l
    dauc = (auc(yva, pi) - auc(yva, pl)) if (auc(yva, pi) is not None) else None
    wr = W[:, np.searchsorted(ug, gva)]                              # (B, n_va) satır ağırlıkları
    dauc_b = np.array([auc_w(yva, pi, wr[b]) - auc_w(yva, pl, wr[b]) for b in range(len(wr))]) if dauc is not None else np.array([np.nan])
    hi_ = h5_decide(yva, safe_i, safe_l, W, gva, ug)
    rep['incremental_b'] = dict(config_k=k_gb, thr_inc=thr_i, thr_status_inc=st_i, thr_lr1=thr_l, thr_status_lr1=st_l, auc_inc=auc(yva, pi), auc_lr1=auc(yva, pl), delta_auc=dauc,
                                delta_auc_ci95=ci(dauc_b), delta_ba=hi_.get('delta_ba'), delta_ba_ci95=hi_.get('delta_ba_ci95'), ba_inc=hi_.get('ba_model'), ba_lr1=hi_.get('ba_bp1'),
                                auc_per_seed=aucs, seed_identical=bool(len(set(aucs)) == 1), descriptive_only=True)
    # --- model ve eşik dosyaları
    fn = {'theta250': 'model_dsa_theta250.joblib', 'theta200': 'model_dsa_theta200.joblib'}[label]
    joblib.dump(dict(label=label, arm=arm_w, view='q_B', columns=[S['names'][i] for i in cols], config=cfg_w, seed=FROZEN_SEED, scaler=m['scaler'], estimator=m['estimator'],
                     info=m['info'], thr=thr, sklearn_version=sklearn.__version__, dry=ctx.dry, kappa_id='Line_1@1', topology_id='base'), ctx.P(fn))
    s = sha(ctx.P(fn)); open(ctx.P(fn + '.sha256'), 'w').write(s + '\n'); rep['model_file'] = dict(file=fn, sha256=s)
    ctx.jdump(dict(label=label, thr=thr, status=prim['status'], rule='p_safe ≥ thr ⇒ güvenli', frozen=rep['frozen'], oof=S['oof'][label]), 'threshold_' + label + '.json')
    return rep, out

def auc_w(y, s, w):
    m = w > 0
    return float(roc_auc_score(y[m], s[m], sample_weight=w[m])) if 0 < np.sum(y[m]) < m.sum() else np.nan

# ================================================================ model kartı ve ana akış
def model_card(ctx, S, reports, man):
    L = []; ap = L.append
    ap('# Model kartı: M-1a temiz DSA' + (' (KURU KOŞU, sahte doğrulama = eğitim içi GroupKFold katı; sonuçlar bilimsel değildir)' if ctx.dry else ''))
    ap(f'- Kapsam: IEEE14 taban topoloji, κ = Line_1@1, α ∈ [0,9; 1,2], tek kritik makine; temiz (saldırısız) ölçümler; kayıt başına tek gürültü kopyası.')
    ap(f'- Girdi (q_B, 37 sütun): ' + ', '.join(S['names'][:37]) + '. `kappa_id` ve `topology_id` sabittir, girdiye konmaz.')
    ap(f'- Sayılar: eğitim {int(S["n_tr"])} satır, değerlendirme {int(S["n_va"])} satır' + (' (kuru koşuda sahte doğrulama)' if ctx.dry else ' (doğrulama)') + f'; scikit-learn {sklearn.__version__}, numpy {np.__version__}, scipy {scipy.__version__}.')
    for lb, r in reports.items():
        fz = r['frozen']; h = r['h5']; o = S['oof'][lb]
        ap(f'\n## {lb}')
        if fz['arm'] == 'M-MLP': ap("- MLP son modeli yalnız iç-eğitim kısmıyla (eğitimin ≈ %90'ı) eğitilmiştir; erken durdurma eğitim içi grup ayrımındadır.")
        ap(f'- Dondurulan model: {fz["arm"]}, konfig k={fz["k"]}, tohum {fz["seed"]}, eşik {fz["thr"]:.6f} ({fz["thr_status"]}).')
        ap(f'- Kat dışı FS: {o["oof_model"]["fs"]}; dondurulmuş modelin eğitim FS: {o["frozen_model_train"]["fs"]}; B-P1 kat dışı FS: {o["oof_bp1"]["fs"]}.')
        ap(f'- H5 sonucu: {h["status"]} ' + ('(' + '; '.join(h['reasons']) + ')' if h.get('reasons') else '') + f'; Δ_BA = {h.get("delta_ba")}, Δ_FS = {h.get("delta_fs")}.')
        ap('- Uyarı: konfigürasyon ve kol doğrulamada seçildi, seçim bootstrap içinde yinelenmiyor; aralık iyimserdir; kesin değer M2-c.')
    ap('\nTohum notu: LR ve HGB\'de tohumun etkisi yoktur (beş tohum özdeş); tohum ortalaması yalnız MLP\'de anlamlıdır.')
    ap('\nB2 notu: eğitimde slack P AUC ≈ 0,994–0,995; H5-sıfır beklenebilir. Sonuca göre κ, θ ya da veri değiştirilmez.')
    open(ctx.P('model_card.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

def main():
    argv = sys.argv
    dry = '--dry' in argv; appr = '--approved' in argv
    if dry == appr: sys.exit('Yalnız biri verilmeli: --dry (kuru koşu) ya da --approved (gerçek koşu)')
    out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(RUNS, 'm1_dsa_v1_dry' if dry else 'm1_dsa_v1')
    if dry and 'dry' not in os.path.basename(out): sys.exit('kuru koşu çıktı klasörü adı "dry" içermeli')
    if not dry and 'dry' in os.path.basename(out): sys.exit('gerçek koşu çıktı klasörü adı "dry" içermemeli')
    if appr and '--budget-h' in argv: sys.exit('--budget-h gerçek koşuda (--approved) kullanılamaz; bütçe 4 sa sabittir')
    budget = float(argv[argv.index('--budget-h') + 1]) * 3600 if '--budget-h' in argv else BUDGET_S
    existing = set(os.listdir(out)) if os.path.isdir(out) else set()
    if existing - {'derived_h_trainval.npz', 'access_log.jsonl', 'run_log.jsonl'}: sys.exit(f'çıktı klasörü dolu (başarısız koşular silinmez; yeni klasör verin): {out}')
    ctx = Ctx(out, dry, budget_s=budget)
    try:
        run(ctx)
    except StopRun as e: sys.exit(str(e))
    except MemoryError:
        try: ctx.stop('bellek hatası')
        except StopRun as e: sys.exit(str(e))

def run(ctx):
    dry = ctx.dry; ctx.runlog('start', allowed=sorted(ctx.allowed), python=sys.version.split()[0], sklearn=sklearn.__version__)
    locked = check_inputs(ctx); annex = check_annex(ctx)
    freeze = pip_freeze(); open(ctx.P('env_pip_freeze.txt'), 'w').write(freeze)
    C, gs, band, idx = load_constants(ctx)
    labels, dropped = load_labels(ctx)
    D, stats = load_dsa(ctx, labels, gs, band, idx, locked); del labels
    dsha = attach_derived(ctx, D)
    X, names, views, decl = build_features(D)
    if not (np.isfinite(X).all() and np.isfinite(D['p1']).all()): ctx.stop('özellik matrisinde NaN/sonsuz')
    ctx.jdump(dict(schema_version='1.3.0', schema_sha=SCHEMA_SHA, columns=decl + [p1_decl()], views={k: [names[i] for i in v] for k, v in views.items()},
                   fixed_inputs_not_features=['kappa_id', 'topology_id'], tel_channels=TEL_CH, derived_h_sha256=dsha), 'feature_manifest.json')
    run_t7(ctx, decl); run_t9(ctx, D, stats, dropped)
    # --- bölme: gerçek koşuda train/val; kuru koşuda eğitim içi GroupKFold ilk kat
    if not dry: part = dict(tr=np.flatnonzero(D['split'] == 'train'), va=np.flatnonzero(D['split'] == 'val'))
    else:
        a, b = next(GroupKFold(n_splits=5).split(X, groups=D['group_id'])); part = dict(tr=a, va=b)
    if set(D['group_id'][part['tr']]) & set(D['group_id'][part['va']]): ctx.stop('eğitim/değerlendirme grupları kesişiyor')
    S = dict(D=D, X=X, names=names, views=views, part=part, y250=D['y250'], y200=D['y200'], timing={}, baselines={}, oof={}, n_tr=len(part['tr']), n_va=len(part['va']))
    S['boot'] = boot_weights(D['group_id'][part['va']], D['band'][part['va']])
    # --- b2_diag (kart §5.3): eğitimde P̂_1 ~ q_B−G1 doğrusal R²
    tr = part['tr']; Xg = X[tr][:, views['q_B-G1']]; P_ = np.c_[np.ones(len(tr)), Xg]; coef = np.linalg.lstsq(P_, D['p1'][tr], rcond=None)[0]
    res_ = D['p1'][tr] - P_ @ coef; r2 = 1 - float(res_ @ res_) / float(np.sum((D['p1'][tr] - D['p1'][tr].mean()) ** 2))
    ctx.jdump(dict(r2_P1hat_on_qB_minus_G1_train=r2, n_train_rows=int(len(tr)), n_columns=int(len(views['q_B-G1'])), train_only=True,
                   note='kanal çıkarma B2 bilgisini kaldırmaz (kart §5.3)'), 'b2_diag.json')
    hp = draw_hp(); ctx.jdump(dict(seed_base=HP_SEED, n_per_arm=N_CFG, arms=hp, used_in_this_run=dict(n_configs=2 if dry else N_CFG, seeds=SEEDS[:1] if dry else SEEDS)), 'hp_space.json')
    seeds = SEEDS[:1] if dry else SEEDS; ncfg = 2 if dry else N_CFG
    man = dict(card=dict(path='on_kayit/EK_M1a_KOSU_KARTI.md', sha256=CARD_SHA), m1_doc_sha256=M1_DOC_SHA, annex=annex,
               code={f: logfile(ctx, os.path.join(ROOT, f), 'kod (manifest SHA)') for f in CODE_FILES if os.path.exists(os.path.join(ROOT, f))},
               data=dict(lock_sha=LOCK_SHA, sa_lock_sha=SA_LOCK_SHA, schema_sha=SCHEMA_SHA, split_main_sha=MAIN_SPLIT_SHA, split_ext_sha=EXT_SPLIT_SHA,
                         label_shas={k: sha(p) for k, p in LABELS.items()}, n_record_files_opened=len([1 for k in gs if gs[k] in ctx.allowed]), derived_h_sha256=dsha),
               env=dict(python=sys.version, platform=platform.platform(), numpy=np.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__, joblib=joblib.__version__,
                        pip_freeze_sha256=hashlib.sha256(freeze.encode()).hexdigest(), threads={k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')}),
               seeds=dict(train=seeds, frozen=FROZEN_SEED, hp=HP_SEED, bootstrap=BOOT_SEED, B=BOOT_B), dry=dry, mode='dry' if dry else 'approved',
               start=time.strftime('%Y-%m-%d %H:%M:%S'), budget_s=ctx.budget_s, dsa=dict(stats=stats, n_rows=int(len(D['record_id']))))
    ctx.jdump(man, 'manifest.json')
    reports = {}; hp_run = hp
    for label in ('theta250', 'theta200'):
        rep, _ = run_line(ctx, S, label, hp_run, seeds, ncfg); reports[label] = rep
        ctx.runlog('line_done', label=label, h5=rep['h5']['status'], seconds=round(time.time() - ctx.T0))
    ctx.jdump(dict(note='kayıt düzeyi; θ = 250 ms birincil, θ_s = 200 ms ayrı hat (kapıyı etkilemez)', val_is_pseudo=dry, **reports), 'report_val.json')
    ctx.jdump(S['baselines'], 'baselines.json'); ctx.jdump(S['oof'], 'oof_threshold.json')
    model_card(ctx, S, reports, man)
    # --- süre kestirimi (kuru koşudan tam koşuya): kol başına ortalama fit süresi × tam koşudaki model sayısı
    tm = {k: float(np.mean(v)) for k, v in S['timing'].items()}; per = lambda a: float(np.mean([v for k, v in tm.items() if k.startswith(a + '|')]))
    full_lo = 2 * (150 * (per('M-LR') + per('M-GB') + per('M-MLP')) + 450 * per('M-GB'))
    full_hi = full_lo + 2 * 450 * per('M-MLP')
    man.update(finished=time.strftime('%Y-%m-%d %H:%M:%S'), wall_seconds=round(time.time() - ctx.T0, 1), timing=dict(mean_fit_seconds=tm, n_fits={k: len(v) for k, v in S['timing'].items()},
               estimate_full_run_seconds=dict(low=full_lo, high=full_hi, note='yalnız deneme eğitimleri; OOF/tohum/bootstrap ek yükü hariç; kuru koşuda kol başına 2 fit ortalamasından kaba kestirim')),
               seed_identity_LR_GB={lb: reports[lb]['selection']['seed_identical_LR_GB'] for lb in reports})
    ctx.jdump(man, 'manifest.json')
    miss = [f for f in OUT_FILES if not os.path.exists(ctx.P(f))]
    ctx.runlog('done', wall_seconds=man['wall_seconds'], missing_outputs=miss)
    log('bitti', man['wall_seconds'], 's; eksik çıktı:', miss)

if __name__ == '__main__':
    main()
