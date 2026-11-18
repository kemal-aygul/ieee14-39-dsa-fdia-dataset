# M1-b ortak katman (koşu kartı on_kayit/EK_M1b_KOSU_KARTI.md, v0.4 dondurulmuş, SHA 4406c9ed...).
# İçerik: bölme kilitli yükleyici (§4), satır kümeleri ve katman alanları, özellik görünümleri (§5.2), kanal düzeyi özellikler (§5.3),
#         DoS/eksik kanal kuralı (§5.1, A6 kurucusu üzerinden), eşik/bootstrap yardımcıları (§7.2, §7.7), H7a/H7b/H7c karar kuralları (§7.4-§7.6),
#         yerelleştirme grup düzeyi yeterli istatistik motoru (§7.6).
# Bu dosya ÇALIŞTIRILMAZ; m1b_clf.py (sürücü), m1b_loc.py ve code_test_m1b.py içe aktarır. Gate'li A6 modülleri (baseline_z1, audit_static, export_graph) yalnız salt okunur içe aktarılır.
# TEST HİJYENİ: test/cal grup dosyaları, labels.json, points.json, join_table.npz, strata_ids.npz, features_primary.npz bu kodda hiçbir yolda açılmaz (Guard, dosya açmadan hata).
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # AGENTS kural 7 / kart §10 (numpy içe aktarımından önce)
sys.dont_write_bytecode = True
import re, json, time, hashlib, ctypes, warnings, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
if HERE not in sys.path: sys.path.insert(0, HERE)
from scipy.stats import chi2
import baseline_z1 as B                       # gate'li A6 modülü, salt okunur (özellik kurucu: build_views, nan_scale, topo_block, k6_of, net_constants)
import audit_static as _AS14                  # yalnız hx(xs, u, C) (B üzerinden de erişilir)
import export_graph as _EG                    # yalnız canon_xhat, op_id_of, group_of_record

CARD_REL = 'on_kayit/EK_M1b_KOSU_KARTI.md'
CARD_SHA = '4406c9ed5d783716b54872f79a0c19a4606d56e09da67880d56a4974be8a0bf3'
ANNEX_REL = 'on_kayit/EK_M1b_KOSU_ONAYI.json'
SCHEMA_REL = 'feature_schema_1.3.0.json'
SCHEMA_SHA = 'b6cc2516a744b70edee18aa467c814291b793a244690ecc3061c88b6af325c5e'
LAYOUT = dict(sa='runs/static_a_0411896d', sb='runs/static_b_0411896d', loc='runs/ieee14_localization_v1', strata='runs/ieee14_strata_v1')
LOCKS = {   # ad -> (yol, tam SHA-256); kart §0 başlığındaki ilk 16 hane ile uyumlu
    'sa': ('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', '487ddb24149c45c00d0469e18ddeea821714486126407d58601f216143eb38fd'),
    'sb': ('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json', '8e7eff67044cfad3b7708b9c79efc009d7699f5676424487d23c2e47f047ab94'),
    'z1b': ('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json', 'c3d1fb5bce7071b6b2dca728fc1b72624a0b04e07a0a249f7080dbe4f8442f4a'),
    'z1c': ('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json', 'f220d5d98f338f3676d8d36316fc1d10ee66555578a70cdefb42a9251612e7a2'),
    'root': ('on_kayit/analiz_kumesi_kilidi_ieee14.json', 'e9f2826625a7233d9403f0666a7ec654088cc34947628d66b7227e2f57fc6cf7'),
}
AUTH_SPLITS = {'runs/full_v1/split_assignment.json': 'd7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f',
               'on_kayit/split_assignment_ext.json': 'a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5'}

# ---------------------------------------------------------------- kart sabitleri
SEED_SEARCH, SEED_CV, SEED_BOOT, SEED_KSHUF, SEED_LSHUF, SEED_HPS, SEED_SUB = 20261110, 20261111, 20261121, 20261115, 20261116, 20261117, 20261118
MODEL_SEEDS = [20261110 + i for i in range(5)]
N_CFG, N_FOLD, N_BOOT = 30, 3, 1000
P_OPS = (0.05, 0.01, 0.10)                       # §7.2 (birincil ilk)
J_CLIP = 700.0
MLP_MAX_EPOCH, MLP_PATIENCE, MLP_MIN_DELTA = 300, 20, 1e-4      # §8
NEG_PER_REC = 30                                                # §10 arama alt örneklemesi
C_L_GRID_N = 2000                                               # §7.6
RULES = ('R0', 'R_3', 'R_5', 'R_8'); RULE_K = (None, 3, 5, 8)
BONF_PCT = (0.417, 99.583)                                      # §7.5 (kartın yazdığı yüzdelikler)
UNDEF_FRAC = 0.05
FAMS_ALL_B = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
FAMS_CSTAR = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3')       # temiz+C* (§7.3 madde 3)
FAMS_CORE = ('C2-F', 'C2-R', 'C2-V', 'C3')                      # çekirdek aileler
FAM_CA = B.FAM_CA
EVENTS = B.EVENTS
EXPECT_ROWS = {'train': dict(sa=8640, sb=69157, total=77797), 'val': dict(sa=2160, sb=17286, total=19446, excl_sb=2154)}   # §4.3 (Z1d kilidi train/val satırları; kart metni)
EXPECT_TRAIN_GROUPS, EXPECT_VAL_GROUPS = 72, 18
M_WLS_CH = 82                                                   # WLS kanal sayısı (kanal düzeyi özelliklerde telemetri ayrımı)
TEL_BUSES = (0, 7)                                              # bara 1 ve bara 8 (0-tabanlı dizin); P ve Q telemetrisi (A8 T1 / telemetry_expect: b in (0, 7))
FORBIDDEN_BASENAMES = ('labels.json', 'points.json', 'join_table.npz', 'strata_ids.npz', 'features_primary.npz')
REC_A = ['record_id', 'op_id', 'group_id', 'split', 'se_code', 'c_A', 'attack_family', 'topology_id', 'z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters', 'dos', 'kappa_id']
REC_B = REC_A + ['access_model', 'stealth_pass', 'feasible', 'target_magnitude', 'dos_rate', 'rtu_lost']
LOC_MEM = ['record_id', 'y_channel', 'y_target', 'bus_label_defined']
CHAN_COLS = ['abs_rN', 'r_over_sigma', 'is_tel', 'kind_V', 'kind_P', 'kind_Q', 'kind_Pf', 'kind_Qf', 'kind_telP', 'kind_telQ', 'rank_absrN', 'ratio_to_top1',
             'bus_max_absrN', 'nbr_mean_absrN', 'top1', 'top2', 'logJ', 'mask_frac', 'n_missing', 'topo_n1',
             'teldiff_P_bus1', 'teldiff_Q_bus1', 'teldiff_P_bus8', 'teldiff_Q_bus8']

# ---------------------------------------------------------------- durdurma sınıfları
class StopRun(Exception): code = 4
class AccessDenied(StopRun): code = 2          # test/cal/karma dosya ya da izinsiz bölme/grup: dosya açılmadan
class LockMismatchErr(StopRun): code = 5       # SHA uyuşmazlığı
class ConsistencyErr(StopRun): code = 4        # bölme, c_A⇔aile, n1⇔topoloji, satır sayısı, record_id, y_channel ⊄ uygun kanal
class BudgetErr(StopRun): code = 6             # duvar saati / bellek

# ---------------------------------------------------------------- yardımcılar
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def bytes_sha(b): return hashlib.sha256(b).hexdigest()
def arr_sha(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def jbytes(o): return (json.dumps(B.clean_json(o), indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')
def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def log(msg, t0=None): print(f'[{time.strftime("%H:%M:%S")}{"" if t0 is None else f" +{time.time() - t0:7.0f}s"}] {msg}', flush=True)

def peak_mem_bytes(): return B.peak_mem_bytes()

def pip_freeze():
    try: return subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout
    except Exception as e: return f'pip freeze alınamadı: {e}'

class Alog:
    """Erişim günlüğü (kart §4.2 madde 4): her açılan dosya yol, SHA, rol, bölme, okunan üyeler. Bellekte tutulur, Ctx.flush ile yazılır."""
    def __init__(self, repo): self.repo = os.path.abspath(repo); self.entries = []; self.sha = {}; self.sink = None; self.extra = {}
    def attach(self, path):
        """Günlüğü diske bağlar: o ana kadarki girdiler yazılır, sonraki her girdi açıldığı anda dosyaya eklenir (durma halinde de günlük diskte kalır)."""
        self.sink = path
        with open(path, 'w', encoding='utf-8') as f: f.write(self.text())
    def rel(self, p):
        p = os.path.abspath(p)
        return os.path.relpath(p, self.repo).replace(os.sep, '/') if (p == self.repo or p.startswith(self.repo + os.sep)) else p.replace(os.sep, '/')
    def hash(self, path):
        ap = os.path.abspath(path)
        if ap not in self.sha: self.sha[ap] = file_sha(path)
        return self.sha[ap]
    def add(self, path, role, split=None, members=None, sha=None):
        e = dict(path=self.rel(path), sha256=sha if sha is not None else self.hash(path), role=role)
        if split is not None: e['split'] = split
        if members is not None: e['members'] = sorted(members)
        e.update(self.extra); self.entries.append(e)
        if self.sink is not None:
            with open(self.sink, 'a', encoding='utf-8') as f: f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + chr(10))
        return e['sha256']
    def text(self): return ''.join(json.dumps(e, ensure_ascii=False, sort_keys=True) + '\n' for e in self.entries)

# ---------------------------------------------------------------- erişim koruması (CT1)
class Guard:
    """Tüm kayıt/etiket dosyası açışları buradan geçer. İzinli bölme dışındaki grup dosyası, izin verilen grup kümesi dışındaki grup (kuru koşu) ve karma dosyalar
    dosya AÇILMADAN reddedilir. `opened` yalnız gerçekten açılan yolları tutar."""
    def __init__(self, repo, group_splits, allowed_splits, alog, allowed_groups=None):
        self.repo = os.path.abspath(repo); self.gs = dict(group_splits); self.allowed = set(allowed_splits); self.alog = alog
        self.allowed_groups = None if allowed_groups is None else set(int(g) for g in allowed_groups); self.opened = []; self.denied = []
    def unlock(self, split): self.allowed.add(split)
    _pat = re.compile(r'^(?:records_g(\d+)\.npz|labels_loc_s[ab]_g(\d+)\.npz)$')
    def check(self, path):
        base = os.path.basename(path)
        if base in FORBIDDEN_BASENAMES: self.denied.append(path); raise AccessDenied(f'karma/yasak dosya açılamaz: {base}')
        m = self._pat.match(base)
        if m is None: self.denied.append(path); raise AccessDenied(f'tanınmayan veri dosyası açılamaz: {base}')
        gid = int(m.group(1) or m.group(2))
        if gid not in self.gs: self.denied.append(path); raise AccessDenied(f'bilinmeyen grup: {gid}')
        sp = self.gs[gid]
        if sp not in self.allowed: self.denied.append(path); raise AccessDenied(f'izinsiz bölme ({sp}) grup dosyası açılamaz: g{gid}')
        if self.allowed_groups is not None and gid not in self.allowed_groups: self.denied.append(path); raise AccessDenied(f'kuru koşu: adı verilmeyen grup açılamaz: g{gid}')
        return gid, sp
    def load_npz(self, path, members, expect_sha, role='stat'):
        gid, sp = self.check(path)                                    # dosya açılmadan önce
        if expect_sha is None: raise LockMismatchErr(f'bağlayan kilitte SHA yok: {os.path.basename(path)}')
        if not os.path.exists(path): raise ConsistencyErr(f'dosya yok: {path}')
        h = self.alog.hash(path)
        if h != expect_sha: raise LockMismatchErr(f'SHA kilitle uyuşmuyor: {os.path.basename(path)}')
        out = {}
        with np.load(path, allow_pickle=False) as z:
            for m in members:
                if m not in z.files: raise ConsistencyErr(f'{os.path.basename(path)}: eksik üye {m}')
                out[m] = z[m]
        self.opened.append(path); self.alog.add(path, role, sp, members, sha=h)
        return out

# ---------------------------------------------------------------- ortam: kilitler, sabitler, bölme çapraz kontrolü
class Env:
    """Hiçbir kayıt/etiket dosyası açılmadan kurulur: kilitler (SHA sabit), constants.json (Sb kilidinde SHA), bölme otorite çapraz kontrolü, şema, K4 kesimleri."""
    def __init__(self, repo, allowed_splits, allowed_groups=None):
        self.repo = os.path.abspath(repo); R = lambda p: os.path.join(self.repo, p); self.alog = Alog(self.repo)
        self.locks = {}
        for k, (rel, exp) in LOCKS.items():
            p = R(rel)
            if not os.path.exists(p): raise LockMismatchErr(f'kilit yok: {rel}')
            h = self.alog.add(p, 'lock')
            if h != exp: raise LockMismatchErr(f'kilit SHA uyuşmuyor: {rel}')
            self.locks[k] = jload(p)
        self.sa_files = self.locks['sa']['static_a_files']; self.sb_files = self.locks['sb']['static_b_files']
        self.z1c_files = self.locks['z1c']['files']; self.z1b_files = self.locks['z1b']['files']
        cp = R(LAYOUT['sb'] + '/constants.json'); h = self.alog.add(cp, 'structural-check')
        if h != self.sb_files.get('constants.json'): raise LockMismatchErr('constants.json SHA Sb kilidiyle uyuşmuyor')
        self.craw = jload(cp); self.C = B.net_constants(self.craw, 'ieee14'); C = self.C
        gs = C['group_splits']; auth = {}
        for rel, exp in AUTH_SPLITS.items():
            p = R(rel); h = self.alog.add(p, 'structural-check')
            if h != exp: raise LockMismatchErr(f'bölme otorite dosyası SHA uyuşmuyor: {rel}')
            for e in jload(p): auth[int(e['group_id'])] = e['split']        # yalnız group_id ve split alanları
        if auth != gs: raise ConsistencyErr('bölme uyuşmazlığı: constants.json group_splits ≠ otorite dosyaları')
        sp = R(SCHEMA_REL); h = self.alog.add(sp, 'schema')
        if h != SCHEMA_SHA: raise LockMismatchErr('feature_schema_1.3.0.json SHA uyuşmuyor')
        self.schema = jload(sp)
        rp = R(LAYOUT['strata'] + '/report.json'); h = self.alog.add(rp, 'structural-check')
        if h != self.z1b_files.get('report.json'): raise LockMismatchErr('strata report.json SHA Z1b kilidiyle uyuşmuyor')
        k4 = jload(rp)['k4']; self.q1, self.q2 = float.fromhex(k4['q1_hex']), float.fromhex(k4['q2_hex'])        # yalnız q1, q2
        self.guard = Guard(self.repo, gs, allowed_splits, self.alog, allowed_groups)
        self.train_groups = sorted(g for g, s in gs.items() if s == 'train'); self.val_groups = sorted(g for g, s in gs.items() if s == 'val')
        # kart §15 ve A-b3: sabitler constants.json'dan doğrulanır
        self.G1 = [int(x) for x in self.craw['G1_CHANNELS']]
        self.gen_tel = {int(a): int(b) for a, b in self.craw['GEN_TEL']}
        M = C['M_WLS']
        if sorted(self.gen_tel.values()) != list(range(5)) or [str(x) for x in C['KIND'][M:M + 10]] != ['Pg'] * 5 + ['Qg'] * 5: raise ConsistencyErr('telemetri kanal düzeni beklenenden farklı')
        for b in TEL_BUSES:
            if b not in self.gen_tel: raise ConsistencyErr(f'bara {b + 1} telemetri eşlemesi yok (GEN_TEL)')
        if len(self.G1) != 9 or any(not (0 <= c < C['NC']) for c in self.G1) or not C['ATTACKABLE'][self.G1].all(): raise ConsistencyErr('G1_CHANNELS beklenen biçimde değil')
        if str(self.craw.get('KAPPA_ID', '')) == '': raise ConsistencyErr('KAPPA_ID yok')

def parse_groups(spec, env, role):
    """role 'train' | 'val'. 'all' ya da virgüllü liste; izinli bölme dışı/bilinmeyen grup → hata (dosya açılmadan)."""
    pool = env.train_groups if role == 'train' else env.val_groups
    if spec is None or (isinstance(spec, str) and spec.strip() == ''): raise AccessDenied('grup argümanı verilmedi')
    if isinstance(spec, str) and spec.strip() == 'all': return list(pool)
    ids = [int(x) for x in (spec.split(',') if isinstance(spec, str) else spec)]
    bad = [g for g in ids if g not in set(pool)]
    if bad: raise AccessDenied(f'{role} dışı ya da bilinmeyen grup: {bad}')
    return sorted(set(ids))

# ---------------------------------------------------------------- veri yükleme (kart §4.2–§4.4)
class DS:
    """Satır kümesi veri kabı. Girdi alanları `inp` (B.Inputs; yalnız şema izin listesi), geri kalan her şey ayrı alanlardır."""
    def __init__(self, **kw): self.__dict__.update(kw)
    @property
    def n(self): return len(self.record_id)

def _k_family_check(fams, cA, where):
    for f in set(fams.tolist()):
        if f not in ('clean',) + FAMS_ALL_B: raise ConsistencyErr(f'{where}: bilinmeyen attack_family {f}')
    if not np.array_equal(cA, np.array([FAM_CA[x] for x in fams], np.int64)): raise ConsistencyErr(f'{where}: c_A ≠ attack_family beklentisi (Z1C §3)')

def load_groups(env, groups, split_role, cvgroup_mode='group_id', log_fn=None):
    """Satır kümesi (§4.3): S-a se_code=ok; S-b feasible=1 ∧ se_code=ok. Sıra: S-a sonra S-b, artan group_id, dosya içi sıra. Etiket dosyası aynı satır kümesiyle bit düzeyinde eşleşmeli (R-11)."""
    C, G = env.C, env.guard; NB, NC, M = C['NB'], C['NC'], C['M_WLS']; R = lambda p: os.path.join(env.repo, p)
    chunks = {'a': [], 'b': []}; excl = {'a': {}, 'b': {}}; kappa = set()
    for st in ('a', 'b'):
        for gid in groups:
            fn = f'records_g{gid}.npz'; sha = (env.sa_files if st == 'a' else env.sb_files).get(fn)
            f = G.load_npz(R(LAYOUT['sa' if st == 'a' else 'sb'] + '/' + fn), REC_A if st == 'a' else REC_B, sha)
            if env.C['group_splits'][gid] != split_role or not np.all(f['split'] == split_role): raise ConsistencyErr(f'g{gid}: kayıt split ≠ {split_role}')
            if not np.all(f['group_id'] == gid): raise ConsistencyErr(f'g{gid}: group_id sütunu dosya grubuyla eşleşmiyor')
            rid, se, fam = f['record_id'], f['se_code'], f['attack_family']; n = len(rid)
            rs = (se == 'ok') if st == 'a' else ((f['feasible'] == 1) & (se == 'ok'))
            for x in rid:
                if _EG.group_of_record(x) != gid: raise ConsistencyErr(f'g{gid}: record_id → group_id eşitliği bozuk ({x})')
            if not np.array_equal(np.array([_EG.op_id_of(x) for x in rid]), f['op_id']): raise ConsistencyErr(f'g{gid}: op_id ≠ record_id ikinci parçası')
            for i in np.where(~rs)[0]:
                key = ('se_code:' + str(se[i])) if se[i] != 'ok' else 'feasible=0'; d = excl[st].setdefault(str(fam[i]), {}); d[key] = d.get(key, 0) + 1
            fams = np.array([str(x) for x in fam[rs]]); cA = f['c_A'][rs].astype(np.int64)
            ok_f = ('clean',) if st == 'a' else FAMS_ALL_B
            if not set(fams.tolist()) <= set(ok_f): raise ConsistencyErr(f'g{gid} S-{st}: beklenmeyen aile')
            _k_family_check(fams, cA, f'g{gid} S-{st}')
            d = dict(record_id=rid[rs], group_id=f['group_id'][rs].astype(np.int64), op_id=f['op_id'][rs], family=fams, c_A=cA, dos=f['dos'][rs].astype(np.int64),
                     topo=np.array([str(x) for x in f['topology_id'][rs]]), stage=np.full(int(rs.sum()), st), se_code=se[rs])
            kappa |= set(f['kappa_id'].tolist())
            for k in B.INPUT_FIELDS:
                if k == 'topology_id': continue
                d[k] = f[k][rs]
            d['topology_id'] = d['topo']
            m_ = int(rs.sum())
            if st == 'b':
                d.update(stealth=f['stealth_pass'][rs].astype(np.int64), tmag=f['target_magnitude'][rs].astype(np.float64), dos_rate=f['dos_rate'][rs].astype(np.float64),
                         rtu_lost=f['rtu_lost'][rs], access_model=f['access_model'][rs], feasible=f['feasible'][rs].astype(np.int64))
            else:
                d.update(stealth=np.full(m_, -2, np.int64), tmag=np.full(m_, np.nan), dos_rate=np.full(m_, np.nan), rtu_lost=np.array(['[]'] * m_),
                         access_model=np.array([''] * m_), feasible=np.ones(m_, np.int64))
            lf = G.load_npz(R(LAYOUT['loc'] + f'/labels_loc_s{st}_g{gid}.npz'), LOC_MEM, env.z1c_files.get(f'labels_loc_s{st}_g{gid}.npz'))
            if not np.array_equal(np.asarray(lf['record_id']).astype(str), np.asarray(d['record_id']).astype(str)): raise ConsistencyErr(f'g{gid} S-{st}: labels_loc record_id ≠ satır kümesi record_id (R-11)')
            yc = np.asarray(lf['y_channel'], bool); yt = np.asarray(lf['y_target'], bool); bld = np.asarray(lf['bus_label_defined'], bool)
            if yc.shape != (m_, NC) or yt.shape != (m_, NB) or bld.shape != (m_,): raise ConsistencyErr(f'g{gid} S-{st}: etiket biçimi beklenenle uyuşmuyor')
            if yc[~(d['c_A'] == 1)].any(): raise ConsistencyErr(f'g{gid} S-{st}: saldırısız kayıtta y_channel dolu')
            d['y_channel'] = yc; d['y_target'] = yt; d['bus_label_defined'] = bld
            chunks[st].append(d)
        if log_fn: log_fn(f'S-{st}: {sum(len(d["record_id"]) for d in chunks[st])} satır yüklendi')
    keys = list(chunks['a'][0].keys()); A = {k: np.concatenate([d[k] for st in ('a', 'b') for d in chunks[st]]) for k in keys}
    n_sa = sum(len(d['record_id']) for d in chunks['a']); n_sb = sum(len(d['record_id']) for d in chunks['b'])
    if len(kappa) != 1: raise ConsistencyErr(f'kappa_id sabit değil: {sorted(kappa)}')
    topo = A['topo']; A['k6'] = B.k6_of(A['record_id'], topo)                     # n1 ⇔ topology_id ≠ base ön koşulunu da sınar
    A['band'] = np.array([C['group_band'][int(g)] for g in A['group_id']], np.int64)
    elig = A['mask_avail'] & C['ATTACKABLE'][None, :]
    if (A['y_channel'] & ~elig).any(): raise ConsistencyErr('y_channel ⊄ uygun kanal (mask_avail ∧ ATTACKABLE)')
    A['elig'] = elig
    A['cvgroup'] = A['group_id'].copy() if cvgroup_mode == 'group_id' else _op_codes(A['op_id'])
    inp = B.Inputs(**{k: A[k] for k in B.INPUT_FIELDS})
    meta = {k: v for k, v in A.items() if k not in B.INPUT_FIELDS}
    ds = DS(inp=inp, groups=list(groups), split=split_role, kappa_id=sorted(kappa)[0], **meta)
    counts = dict(n_sa=n_sa, n_sb=n_sb, n_total=n_sa + n_sb, excluded=excl, n_excluded_sb=int(sum(sum(v.values()) for v in excl['b'].values())),
                  n_excluded_sa=int(sum(sum(v.values()) for v in excl['a'].values())))
    return ds, counts

def _op_codes(op):
    u, inv = np.unique(op, return_inverse=True); return inv.astype(np.int64)

def check_expected_counts(counts, role):
    E = EXPECT_ROWS[role]; bad = []
    for nm, got, exp in (('S-a', counts['n_sa'], E['sa']), ('S-b', counts['n_sb'], E['sb']), ('toplam', counts['n_total'], E['total'])):
        if got != exp: bad.append(f'{nm}: {got} != {exp}')
    if role == 'val' and counts['n_excluded_sb'] != E['excl_sb']: bad.append(f'val S-b dışlanan: {counts["n_excluded_sb"]} != {E["excl_sb"]}')
    if bad: raise ConsistencyErr(f'{role}: beklenen satır sayıları tutmuyor: ' + '; '.join(bad))

# ---------------------------------------------------------------- özellikler (kart §5.1–§5.2)
def build_features(ds, env):
    """Yalnız ds.inp (şema izin listesi) ve ağ sabitlerini alır. V-res / V-full / V-z / V-mask + yardımcı diziler. Eksik kanal kuralı B.build_views içinde (§5.1):
    mask_avail=0 WLS kanalında z:=h(x̂), r:=0, r_N:=0; eksik telemetri z/σ ölçeklemeden sonra 0; NaN/inf kalırsa durur; h(x̂)=z−r sınaması (1e-8)."""
    C = env.C; M, NC, NB, N_ST, REF = C['M_WLS'], C['NC'], C['NB'], C['N_ST'], C['REF']; inp = ds.inp
    V0 = B.build_views(inp, C, 'ieee14')
    X0, d_res = V0['X'], V0['d_res']
    n = len(inp.J); mask = np.asarray(inp.mask_avail, bool); sig = np.asarray(inp.sigma, np.float64); avail = mask[:, :M]
    nK = len(C['KIND_IDX']); icol_logJ = 2 * M + 2 + nK
    Xres = np.array(X0[:, :d_res], copy=True)
    rr = np.divide(np.asarray(inp.r, np.float64), sig[:, :M]); virt = C['virtual']
    Jx = np.where(avail & ~virt[None, :], rr ** 2, 0.0).sum(1)            # kart §5.2: sanal hariç, izinli r ve sigma
    Jv = np.where(avail, rr ** 2, 0.0).sum(1)                              # sanal dahil (ablation)
    Xres[:, icol_logJ] = np.log1p(Jx)
    Zs = np.array(X0[:, d_res:d_res + NC], copy=True); Xc = np.array(X0[:, d_res + NC:], copy=True)
    xh = np.asarray(inp.x_hat, np.float64); H = B.compute_h(xh, np.asarray(inp.topology_id), C, B.HXF['ieee14'])
    Hs = H / sig[:, :M]
    Td = np.zeros((n, 4)); z = np.asarray(inp.z, np.float64)
    for ib, b in enumerate(TEL_BUSES):
        j = env.gen_tel[b]; pch, qch = M + j, M + 5 + j
        for iq, (ch, hidx) in enumerate(((pch, NB + b), (qch, 2 * NB + b))):
            ok = mask[:, ch]
            Td[:, 2 * ib + iq] = np.where(ok, np.abs(H[:, hidx] - np.where(ok, z[:, ch], 0.0)) / sig[:, ch], 0.0)
    Xfull0 = np.concatenate([Xres, Zs, Hs, Xc, Td], axis=1)
    names = ([f'r_N[{i}]' for i in range(M)] + [f'abs_rN[{i}]' for i in range(M)] + ['top1', 'top2'] + [f'kind_max_{k}' for k in C['KIND_ORDER']] + ['logJ', 'iters'] +
             [f'mask_avail[{i}]' for i in range(NC)])
    assert len(names) == d_res
    n_res = len(names); names += [f'z_over_sigma[{i}]' for i in range(NC)]; names += [f'h_over_sigma[{i}]' for i in range(M)]
    names += [f'x_hat_canon[{i}]' for i in range(N_ST)]; names += ['teldiff_P_bus1', 'teldiff_Q_bus1', 'teldiff_P_bus8', 'teldiff_Q_bus8']
    assert len(names) == Xfull0.shape[1]
    sl = dict(res=slice(0, n_res), z=slice(n_res, n_res + NC)); mask_frac = mask.mean(1)
    top1, top2 = Xres[:, 2 * M], Xres[:, 2 * M + 1]
    dof = V0['dof']; Jst = np.asarray(inp.J, np.float64)
    spstar = ((Jst < chi2.ppf(0.99, dof)) & (top1 < 3.0)).astype(np.int64)
    ctx = np.stack([top1, top2, Xres[:, icol_logJ], mask_frac, (NC - mask.sum(1)).astype(np.float64), (np.asarray(inp.topology_id) != B.BASE_TOPO).astype(np.float64)], 1)
    return dict(Xfull0=Xfull0, names=names, n_res=n_res, sl=sl, Xm=V0['Xm'], mask_frac=mask_frac, top1=top1, top2=top2, dof=dof, J=Jst, Jx=Jx, Jv=Jv, spstar=spstar,
                Td=Td, ctx=ctx, h_maxdiff=V0['h_maxdiff'], icol_logJ=icol_logJ, H=H, Xres_logJ_excl=np.log1p(Jx), logJ_incl=np.log1p(Jv),
                names_mask=[f'mask_avail[{i}]' for i in range(NC)] + ['mask_frac'], topo=np.asarray(inp.topology_id))

VIEWS = ('V-mask', 'V-res', 'V-full', 'V-z')
def view_columns(V, view):
    """Görünümün Xfull0 sütun dizini (V-mask ayrı matristir)."""
    n_res = V['n_res']
    if view == 'V-res': return np.arange(0, n_res)
    if view == 'V-z': return np.arange(V['sl']['z'].start, V['sl']['z'].stop)
    if view == 'V-full': return np.arange(0, V['Xfull0'].shape[1])
    raise ValueError(view)

def fit_scaler(A):
    """B.nan_scale ile aynı: ortalama/std (ddof=0) yalnız sonlu değerlerle; std < 10·eps → 1; tamamen NaN sütunda ortalama 0, std 1."""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning); mean = np.nanmean(A, axis=0); std = np.nanstd(A, axis=0)
    mean = np.where(np.isfinite(mean), mean, 0.0); std = np.where(np.isfinite(std), std, 1.0); std = np.where(std < 10 * np.finfo(np.float64).eps, 1.0, std)
    return mean, std

def apply_scaler(X, mean, std):
    Y = (X - mean) / std; Y[np.isnan(Y)] = 0.0; return Y

def topo_encode(t, vocab):
    """topo_onehot: sözlük (sıralı, yalnız eğitim satırlarından); görülmeyen değer tüm-sıfır (B.topo_block ile aynı)."""
    t = np.asarray(t); out = np.zeros((len(t), len(vocab)))
    if len(vocab):
        ci = np.searchsorted(vocab, t); okc = ci < len(vocab); ci2 = np.where(okc, ci, 0); ok2 = okc & (vocab[ci2] == t)
        out[np.where(ok2)[0], ci2[ok2]] = 1.0
    return out

def raw_design(V, view, rows, vocab=None, cols=None, topo_flag=None, logJ_variant=None):
    """Ölçekleme ÖNCESİ ham tasarım matrisi (float64; eksik telemetri z/σ NaN kalır) + sütun dizisi. V-full'de sona topo_onehot (vocab ile). cols: ablation sütun dizisi;
    logJ_variant 'incl': logJ sütunu sanal dahil biçimle değiştirilir. Eğitim, doğrulama ve dondurulmuş model puanlaması bu fonksiyonu paylaşır."""
    rows = np.asarray(rows)
    if view == 'V-mask': A = V['Xm'][rows]; ci = None
    else:
        ci = view_columns(V, view) if cols is None else np.asarray(cols); A = V['Xfull0'][rows][:, ci]
        if logJ_variant == 'incl' and V['icol_logJ'] in set(ci.tolist()):
            A = np.array(A, copy=True); A[:, int(np.where(ci == V['icol_logJ'])[0][0])] = V['logJ_incl'][rows]
    use_topo = (view == 'V-full') if topo_flag is None else topo_flag
    if use_topo: A = np.concatenate([A, topo_encode(V['topo'][rows], vocab if vocab is not None else np.array([], dtype=str))], 1)
    return np.ascontiguousarray(A, np.float64), ci

def design(V, view, tr, te, scale, cols=None, topo_flag=None, logJ_variant=None):
    """(Xtr, Xte, info): raw_design + (V-full'de eğitim satırlarından topo sözlüğü); ölçekleme yalnız `scale` (LR, MLP) ve yalnız tr üzerinde uydurulur; ağaçlarda ölçekleme yok,
    NaN (yalnız eksik telemetri z/σ) → 0. te None olabilir."""
    use_topo = (view == 'V-full') if topo_flag is None else topo_flag
    vocab = np.unique(V['topo'][np.asarray(tr)]) if use_topo else None
    A, ci = raw_design(V, view, tr, vocab, cols, topo_flag, logJ_variant)
    Bm = None if te is None else raw_design(V, view, te, vocab, cols, topo_flag, logJ_variant)[0]
    mean = std = None
    if scale:
        mean, std = fit_scaler(A); A = apply_scaler(A, mean, std)
        if Bm is not None: Bm = apply_scaler(Bm, mean, std)
    else:
        A[np.isnan(A)] = 0.0
        if Bm is not None: Bm[np.isnan(Bm)] = 0.0
    if np.isinf(A).any() or (Bm is not None and np.isinf(Bm).any()): raise ConsistencyErr('özellik matrisinde ±inf')
    return A, Bm, dict(mean=mean, std=std, topo_vocab=vocab, cols=None if ci is None else np.asarray(ci))

def entry_raw_X(V, entry, rows):
    """Dondurulmuş model girdisinin tasarımını `rows` satırları için yeniden kurar (ölçeklemeden önce); score_entry ile birlikte puanlama çağrısıdır."""
    return raw_design(V, entry['view'], rows, entry.get('topo_vocab'), entry.get('cols'), entry.get('topo_flag'), entry.get('logJ_variant'))[0]

def feature_declarations(V, C):
    """feature_manifest / T7 için sütun bildirimi: her sütunun kaynak alanları (şema izin listesi) ve türetimi."""
    M = C['M_WLS']; names = V['names']; out = []
    def add(nm, src, how, views):
        out.append(dict(name=nm, source_fields=src, derivation=how, views=views))
    for nm in names:
        if nm.startswith('r_N['): add(nm, ['r_N', 'mask_avail'], 'r_N; eksik kanal ve sanal kanal 0', ['V-res', 'V-full'])
        elif nm.startswith('abs_rN['): add(nm, ['r_N', 'mask_avail'], '|r_N|', ['V-res', 'V-full'])
        elif nm in ('top1', 'top2') or nm.startswith('kind_max_'): add(nm, ['r_N', 'mask_avail'], '|r_N| sıra/tür maksimumu', ['V-res', 'V-full'])
        elif nm == 'logJ': add(nm, ['r', 'sigma', 'mask_avail'], 'log1p(Σ (r/σ)², kullanılabilir ve sanal olmayan WLS kanalları)', ['V-res', 'V-full'])
        elif nm == 'iters': add(nm, ['iters'], 'ham', ['V-res', 'V-full'])
        elif nm.startswith('mask_avail['): add(nm, ['mask_avail'], 'ham', ['V-res', 'V-full', 'V-mask'])
        elif nm.startswith('z_over_sigma['): add(nm, ['z', 'sigma', 'mask_avail', 'x_hat', 'topology_id'], 'z/σ; eksik WLS z:=h(x̂); eksik telemetri 0', ['V-full', 'V-z'])
        elif nm.startswith('h_over_sigma['): add(nm, ['x_hat', 'topology_id', 'sigma'], 'h(x̂)/σ (audit_static.hx)', ['V-full'])
        elif nm.startswith('x_hat_canon['): add(nm, ['x_hat'], 'kanonik x̂ (export_graph.canon_xhat)', ['V-full'])
        elif nm.startswith('teldiff_'): add(nm, ['x_hat', 'topology_id', 'z', 'sigma', 'mask_avail'], '|h_enj(x̂) − z_tel|/σ_tel; kanal eksikse 0', ['V-full'])
        else: raise RuntimeError(nm)
    add('mask_frac', ['mask_avail'], 'ortalama(mask_avail)', ['V-mask'])
    add('topo_onehot', ['topology_id'], 'eğitim satırlarından sözlük', ['V-full'])
    return out

def t7_check_cols(decl, allow, forbid):
    bad = [c['name'] for c in decl if (not c['source_fields'] or not set(c['source_fields']) <= set(allow) or set(c['source_fields']) & set(forbid))]
    dup = len({c['name'] for c in decl}) != len(decl)
    return dict(pass_=bool(not bad and not dup), bad_columns=bad, duplicate_names=bool(dup))

def run_t7(decl, schema):
    allow = schema['allow']; forbid = sorted({n for v in schema['forbid'].values() for n in v})
    pos = t7_check_cols(decl, allow, forbid)
    neg1 = t7_check_cols(decl + [dict(name='sızıntı', source_fields=['x_hat', 'h_true'], derivation='yasak kâhin alanı', views=[])], allow, forbid)
    neg2 = t7_check_cols(decl + [dict(name='şema_dışı', source_fields=['x_hat', 'baska_alan'], derivation='şema dışı alan', views=[])], allow, forbid)
    rep_fields = ['c_A', 'attack_family', 'stealth_pass', 'target_magnitude', 'dos_rate', 'rtu_lost', 'y_channel', 'record_id', 'group_id', 'split', 'feasible', 'access_model', 'dos', 'op_id']
    not_feat = not (set(rep_fields) & set(allow))
    return dict(positive=pos, negative_forbidden_h_true=neg1, negative_not_in_schema=neg2, meta_fields_not_features=bool(not_feat),
                pass_=bool(pos['pass_'] and not neg1['pass_'] and not neg2['pass_'] and not_feat), schema_sha=SCHEMA_SHA)

# ---------------------------------------------------------------- dedektör taban skorları (§6.1) ve katmanlar
def score_bj(J, dof): return np.minimum(-chi2.logsf(J, dof), J_CLIP)

def baseline_scores(V):
    """B-J, B-LNR, B-TEL, B-MASKCNT skorları (§6.1)."""
    return {'B-J': score_bj(V['J'], V['dof']), 'B-LNR': np.asarray(V['top1'], np.float64), 'B-TEL': np.asarray(V['Td'].max(1), np.float64),
            'B-MASKCNT': 1.0 - np.asarray(V['mask_frac'], np.float64)}

def population_masks(ds, spstar):
    """Rapor/seçim popülasyonları (hepsi satır kümesi içinde). `stealth_pass`, `attack_family` yalnız süzgeçtir (model girdisi değil; CT2)."""
    fam, cA, dos = ds.family, ds.c_A, ds.dos
    pm = dict(clean=(cA == 0) & (dos == 0), spstar=np.asarray(spstar) == 1, sp1=(ds.stealth == 1), core=np.isin(fam, FAMS_CORE), cstar=np.isin(fam, FAMS_CSTAR),
              atk=(cA == 1), d1=(fam == 'D1'), d2=(fam == 'D2'), d3=(fam == 'D3'))
    for f in FAMS_ALL_B + ('clean',): pm['fam:' + f] = (fam == f)
    pm['clean_spstar'] = pm['clean'] & pm['spstar']; pm['core_sp1'] = pm['core'] & pm['sp1']; pm['c3_sp1'] = pm['fam:C3'] & pm['sp1']
    if not np.all(fam[pm['clean']] == 'clean'): raise ConsistencyErr('temiz (c_A=0 ∧ dos=0) kayıtlar clean ailesinden değil')
    return pm

def layer_values(ds, env, k4_deciles):
    """Tek yönlü katmanlar (§4.4, §7.3 madde 2): K1 band, K2 topoloji, K4 üçte bir dilim ve ondalık dilim, K6 olay türü, G1-dokunan."""
    n = ds.n; L = {}
    L['K1_band'] = ds.band.astype(str); L['K2_topo'] = np.where(ds.topo == B.BASE_TOPO, 'base', 'n1'); L['K6_event'] = ds.k6.astype(str)
    fin = np.isfinite(ds.tmag); k4 = np.full(n, '', dtype='<U8'); k4[fin] = np.searchsorted(np.array([env.q1, env.q2]), ds.tmag[fin], side='left').astype(str)
    L['K4_tercile'] = k4
    if k4_deciles is not None:
        kd = np.full(n, '', dtype='<U8'); kd[fin] = np.searchsorted(np.asarray(k4_deciles), ds.tmag[fin], side='left').astype(str); L['K4_decile'] = kd
    g1 = np.zeros(n, bool); G1m = np.zeros(env.C['NC'], bool); G1m[env.G1] = True
    L['G1_touch'] = np.where((ds.y_channel[:, G1m]).any(1), 'touch', 'no_touch'); L['G1_touch'][~(ds.c_A == 1)] = ''
    return L

# ---------------------------------------------------------------- eşik, nicelik, bootstrap
def q_higher(s, q):
    s = np.asarray(s, np.float64)
    return float('nan') if s.size == 0 else float(np.quantile(s, q, method='higher'))

def thr_at(clean_scores, p):
    """§7.2: thr_p = temiz skorların (1 − p) niceliği, numpy.quantile(method='higher')."""
    return q_higher(clean_scores, 1.0 - p)

def make_boot_weights(group_ids_sorted, group_band, nres=N_BOOT, seed=SEED_BOOT):
    """§7.7: doğrulama grupları α bandına göre katmanlanır; her örneklemde band 0, 1, 2 sırasıyla (artan band) kendi grupları içinden (artan group_id sırası)
    `rng.integers(0, n_band, size=n_band)` ile yerine koyarak çekilir; tek akış default_rng(20261121); W[b, g] = grup g'nin çekilme sayısı (g: artan group_id)."""
    gids = np.asarray(group_ids_sorted); G = len(gids); bands = np.array([group_band[int(g)] for g in gids])
    rng = np.random.default_rng(seed); W = np.zeros((nres, G), np.int32); idxs = {b: np.where(bands == b)[0] for b in sorted(set(bands.tolist()))}
    for k in range(nres):
        for b, ix in idxs.items():
            pick = rng.integers(0, len(ix), size=len(ix)); W[k] += np.bincount(ix[pick], minlength=G).astype(np.int32)
    return W

def wq_higher_batch(sorted_s, gid_sorted, W, q):
    """Satır tekrarlı (ağırlık = grup çekilme sayısı) temiz küme üzerinde numpy.quantile(method='higher') ile aynı sonuç, her örneklem için. NaN: küme boş."""
    Wc = W[:, gid_sorted].astype(np.int64); cum = np.cumsum(Wc, axis=1); n = cum[:, -1]
    out = np.full(W.shape[0], np.nan); ok = n > 0
    pos = np.ceil((n - 1).astype(np.float64) * np.float64(q)).astype(np.int64)
    k = (cum <= pos[:, None]).sum(1); k = np.minimum(k, len(sorted_s) - 1)
    out[ok] = sorted_s[k[ok]]
    return out

def ci_of(v, pct=(2.5, 97.5)):
    v = np.asarray(v, np.float64); f = v[np.isfinite(v)]
    if f.size == 0: return dict(ci=None, n_boot_undefined=int(len(v)))
    lo, hi = np.percentile(f, list(pct)); return dict(ci=[float(lo), float(hi)], n_boot_undefined=int(len(v) - f.size))

class Engine:
    """Doğrulama grup bootstrap motoru: eşikler her örneklemde temiz kümeden yeniden kurulur; oranlar grup düzeyi yeterli istatistiklerle (ağırlıklı sayımlar) hesaplanır."""
    def __init__(self, gidx, G, W):
        self.gidx = np.asarray(gidx); self.G = G; self.W = W; self.nres = W.shape[0]; self.cache = {}
    def prep(self, name, s, clean_mask, ps=P_OPS + (0.01, 0.02, 0.03)):
        s = np.asarray(s, np.float64); cl = np.where(clean_mask)[0]; sc = s[cl]; o = np.argsort(sc, kind='stable'); ss = sc[o]; gs = self.gidx[cl][o]
        d = dict(degenerate=bool(len(ss) > 0 and ss[0] == ss[-1]), n_clean=int(len(ss)), pt={}, bt={})
        for p in sorted(set(ps)):
            d['pt'][p] = thr_at(sc, p)
            d['bt'][p] = wq_higher_batch(ss, gs, self.W, 1.0 - p) if len(ss) else np.full(self.nres, np.nan)
        self.cache[name] = d; return d
    def thr(self, name, p, p_extra=None):
        d = self.cache[name]
        if p not in d['pt']:
            raise KeyError((name, p))
        return d['pt'][p], d['bt'][p]
    def rate(self, s, mask, thr_pt, thr_bt, undef_eq=None):
        """mask içindeki kayıtlardan skor ≥ eşik olanların payı. undef_eq: eşik bu değere eşitse (B-J 700,0) tanımsız."""
        s = np.asarray(s, np.float64); m = np.where(mask)[0]; g = self.gidx[m]; sm = s[m]
        ng = np.bincount(g, minlength=self.G).astype(np.float64)
        arrs = [np.sort(sm[g == k]) for k in range(self.G)]
        cnt_g = np.stack([ng[k] - np.searchsorted(arrs[k], thr_bt, side='left') for k in range(self.G)], 0) if len(m) else np.zeros((self.G, self.nres))
        num = np.einsum('bg,gb->b', self.W.astype(np.float64), cnt_g); den = self.W.astype(np.float64) @ ng
        with np.errstate(invalid='ignore', divide='ignore'): bt = np.where((den > 0) & np.isfinite(thr_bt), num / np.where(den > 0, den, 1.0), np.nan)
        if undef_eq is not None: bt = np.where(thr_bt == undef_eq, np.nan, bt)
        if len(m) and np.isfinite(thr_pt) and not (undef_eq is not None and thr_pt == undef_eq): pt = float((sm >= thr_pt).mean())
        else: pt = float('nan')
        return dict(pt=pt, bt=bt, n=int(len(m)), n_groups=int(len(set(g.tolist()))))

def rate_cell(eng, s, mask, name, p, undef_eq=None, with_ci=True):
    tp, tb = eng.thr(name, p); r = eng.rate(s, mask, tp, tb, undef_eq)
    out = dict(value=None if not np.isfinite(r['pt']) else r['pt'], n=r['n'], n_groups=r['n_groups'])
    if with_ci: out.update(ci_of(r['bt']))
    if not np.isfinite(r['pt']): out['undefined'] = True
    return out, r

# ---------------------------------------------------------------- karar kuralları (saf fonksiyonlar; CT8)
def _undef_frac(*arrs):
    bad = np.zeros(len(arrs[0]), bool)
    for a in arrs: bad |= ~np.isfinite(a)
    return float(bad.mean())

def h7a_decide(delta_pt, delta_bt, n_pos, bj_thr_pt_is_cap):
    """delta_pt/bt: {'J','LNR','0'}. Geçti: üç alt uç (np.percentile 2.5) birlikte > 0; geçmedi: aksi; tanımsız: pozitif yok, B-J nokta eşiği 700,0 ya da örneklerin > %5'inde herhangi Δ tanımsız."""
    ci = {k: ci_of(delta_bt[k]) for k in ('J', 'LNR', '0')}; uf = _undef_frac(*[delta_bt[k] for k in ('J', 'LNR', '0')])
    out = dict(delta_point=dict(delta_pt), ci95={k: ci[k]['ci'] for k in ci}, n_boot_undefined={k: ci[k]['n_boot_undefined'] for k in ci}, frac_samples_any_undefined=uf)
    if n_pos == 0: out.update(verdict='tanimsiz', reasons=['popülasyonda pozitif kayıt yok']); return out
    if bj_thr_pt_is_cap: out.update(verdict='tanimsiz', reasons=['B-J %5 nokta eşiği 700,0']); return out
    if uf > UNDEF_FRAC or any(ci[k]['ci'] is None for k in ci): out.update(verdict='tanimsiz', reasons=['bootstrap örneklerinin > %5\'i tanımsız']); return out
    reasons = []
    for k, nm in (('J', 'Δ_J'), ('LNR', 'Δ_LNR'), ('0', 'Δ_0')):
        if not ci[k]['ci'][0] > 0: reasons.append(f'{nm} alt ucu ≤ 0')
        if delta_pt[k] is not None and np.isfinite(delta_pt[k]) and delta_pt[k] <= 0 and k != '0': reasons.append(f'nokta değeri ≤ 0: D* {"B-J" if k == "J" else "B-LNR"} yakalamasından yüksek değil')
    out['verdict'] = 'gecti' if not [r for r in reasons if r.endswith('alt ucu ≤ 0')] else 'gecmedi'
    if out['verdict'] == 'gecmedi' and ci['0']['ci'][0] <= 0: reasons.append('D* bu katmanda şans tabanından ayrışmadı')
    out['reasons'] = reasons; return out

H7B_EVENTS = EVENTS
H7B_PAIRS = [(a, b) for i, a in enumerate(H7B_EVENTS) for b in H7B_EVENTS[i + 1:]]
def h7b_decide(pair_bt, pair_pt, n_clean_by_event):
    """pair_bt: {(e,e'): (B,)} FA_e − FA_e'. Karar: 6 Bonferroni aralığı (np.percentile [0,417; 99,583]); hepsi 0'ı içerirse geçti (kısa yol yok); biri dışlarsa geçmedi; tanımsız: olay türünde temiz kayıt yok ya da örneklerin > %5'i tanımsız."""
    out = dict(pairs={}, n_clean_by_event=dict(n_clean_by_event))
    uf = _undef_frac(*[pair_bt[p] for p in H7B_PAIRS]); out['frac_samples_any_undefined'] = uf
    for p in H7B_PAIRS:
        b99 = ci_of(pair_bt[p], BONF_PCT); b95 = ci_of(pair_bt[p])
        out['pairs'][f'{p[0]}-{p[1]}'] = dict(point=pair_pt.get(p), bonferroni99_17=b99['ci'], ci95_report_only=b95['ci'], n_boot_undefined=b99['n_boot_undefined'])
    if any(n_clean_by_event.get(e, 0) == 0 for e in H7B_EVENTS): out.update(verdict='tanimsiz', reasons=['bir olay türünde temiz doğrulama kaydı yok']); return out
    if uf > UNDEF_FRAC or any(out['pairs'][f'{p[0]}-{p[1]}']['bonferroni99_17'] is None for p in H7B_PAIRS): out.update(verdict='tanimsiz', reasons=['bootstrap örneklerinin > %5\'i tanımsız']); return out
    excl = [(k, v['bonferroni99_17']) for k, v in out['pairs'].items() if not (v['bonferroni99_17'][0] <= 0 <= v['bonferroni99_17'][1])]
    if excl: out.update(verdict='gecmedi', reasons=[f'{k}: Bonferroni aralığı 0\'ı dışlıyor ({a:.4f}, {b:.4f}); olay türü kısa yolu uyarısı' for k, (a, b) in excl])
    else: out.update(verdict='gecti', reasons=['6 Bonferroni aralığının hepsi 0\'ı içeriyor (kısa yol bulunmadı; "eşit" anlamına gelmez)'])
    return out

def h7c_decide(dF1_pt, dF1_bt, dP_bt, dR_bt, n_pos_attacked_wls):
    """Geçti: ΔF1 %95 alt ucu > 0; güçlü geçti: ayrıca Δkesinlik ve Δduyarlılık alt uçları > 0; geçmedi: ΔF1 alt ucu ≤ 0 (neden: kesinlik/duyarlılık yönü); tanımsız: karar popülasyonunda saldırılı WLS kanalı yok ya da örneklerin > %5'i tanımsız."""
    cF, cP, cR = ci_of(dF1_bt), ci_of(dP_bt), ci_of(dR_bt); uf = _undef_frac(dF1_bt, dP_bt, dR_bt)
    out = dict(delta_f1_point=dF1_pt, ci95=dict(f1=cF['ci'], precision=cP['ci'], recall=cR['ci']), n_boot_undefined=dict(f1=cF['n_boot_undefined'], precision=cP['n_boot_undefined'], recall=cR['n_boot_undefined']),
               frac_samples_any_undefined=uf)
    if n_pos_attacked_wls == 0: out.update(verdict='tanimsiz', reasons=['karar popülasyonunda saldırılı WLS kanalı yok']); return out
    if uf > UNDEF_FRAC or cF['ci'] is None: out.update(verdict='tanimsiz', reasons=['bootstrap örneklerinin > %5\'i tanımsız']); return out
    if cF['ci'][0] > 0:
        strong = cP['ci'] is not None and cR['ci'] is not None and cP['ci'][0] > 0 and cR['ci'][0] > 0
        out.update(verdict='guclu_gecti' if strong else 'gecti', reasons=[] if strong else ['Δkesinlik ya da Δduyarlılık alt ucu ≤ 0'])
    else:
        why = ['ΔF1 alt ucu ≤ 0']
        if cP['ci'] is not None: why.append('kesinlik yönü: ' + ('alt uç > 0' if cP['ci'][0] > 0 else 'alt uç ≤ 0'))
        if cR['ci'] is not None: why.append('duyarlılık yönü: ' + ('alt uç > 0' if cR['ci'][0] > 0 else 'alt uç ≤ 0'))
        out.update(verdict='gecmedi', reasons=why)
    return out

# ---------------------------------------------------------------- kanal düzeyi özellikler (§5.3)
def channel_meta_arrays(env):
    """Kanal başına: tür kodu (0 V, 1 P, 2 Q, 3 Pf, 4 Qf, 5 tel-P, 6 tel-Q), bağlı baralar B(i) (WLS: A6 eşlemesi; telemetri: GEN_TEL barası), komşu bara kümesi (hat uçlarından)."""
    C = env.C; M, NC, NB = C['M_WLS'], C['NC'], C['NB']; order = {k: i for i, k in enumerate(['V', 'P', 'Q', 'Pf', 'Qf'])}
    kc = np.zeros(NC, np.int64); bus = []
    Bch = B.chan_buses(C)
    for i in range(M): kc[i] = order[C['KIND'][i]]; bus.append(tuple(Bch[i]))
    inv = {j: b for b, j in env.gen_tel.items()}
    for j in range(5): kc[M + j] = 5; bus.append((inv[j],))
    for j in range(5): kc[M + 5 + j] = 6; bus.append((inv[j],))
    adj = [set() for _ in range(NB)]
    for f, t in zip(C['F'].tolist(), C['T'].tolist()): adj[f].add(t); adj[t].add(f)
    nbr = []
    for bs in bus:
        s = set()
        for b in bs: s |= adj[b]
        nbr.append(sorted(s - set(bs)))
    return dict(kind_code=kc, buses=bus, nbrs=nbr)

def record_context(V, ds, env):
    """Kayıt düzeyi dizi seti (n × 92 kanal): kanal özelliklerinin kaynağı (float32). Yalnız izinli girdi alanlarından türer."""
    C = env.C; M, NC, NB = C['M_WLS'], C['NC'], C['NB']; inp = ds.inp; n = len(inp.J); meta = channel_meta_arrays(env)
    mask = np.asarray(inp.mask_avail, bool); avail = mask[:, :M]
    absr = np.abs(V['Xfull0'][:, M:2 * M]).astype(np.float64)               # abs_rN (eksik kanal, sanal kanal 0)
    rsig = np.where(avail, np.divide(np.asarray(inp.r, np.float64), np.asarray(inp.sigma, np.float64)[:, :M]), 0.0)
    order = np.argsort(-absr, axis=1, kind='stable'); rank = np.empty_like(absr); rows = np.arange(n)[:, None]
    rank[rows, order] = np.arange(1, M + 1)[None, :]
    top1 = V['top1']; ratio = np.divide(absr, top1[:, None], out=np.zeros_like(absr), where=top1[:, None] > 0)
    bus_score = np.zeros((n, NB)); per = [[] for _ in range(NB)]
    for i in range(M):
        for b in meta['buses'][i]: per[b].append(i)
    for b in range(NB):
        if per[b]: bus_score[:, b] = absr[:, per[b]].max(1)
    a92 = np.zeros((n, NC), np.float32); r92 = np.zeros((n, NC), np.float32); rk92 = np.full((n, NC), M + 1, np.float32); ra92 = np.zeros((n, NC), np.float32)
    bm = np.zeros((n, NC), np.float32); nm = np.zeros((n, NC), np.float32)
    a92[:, :M] = absr; r92[:, :M] = rsig; rk92[:, :M] = rank; ra92[:, :M] = ratio
    for c in range(NC):
        bm[:, c] = bus_score[:, list(meta['buses'][c])].max(1)
        if meta['nbrs'][c]: nm[:, c] = bus_score[:, meta['nbrs'][c]].mean(1)
    elig = mask & C['ATTACKABLE'][None, :]
    return dict(a92=a92, r92=r92, rk92=rk92, ra92=ra92, bm92=bm, nm92=nm, ctx=V['ctx'].astype(np.float32), Td=V['Td'].astype(np.float32), elig=elig, kind_code=meta['kind_code'],
                bus_score=bus_score, meta=meta)

def chan_rows(Rc, rec_idx, y_channel=None):
    """rec_idx kayıtlarının uygun kanalları için (X float32 [satır × 24], rec (kayıt konumu), chan, y). Satır sırası: kayıt-büyük, kanal artan."""
    sub = np.asarray(rec_idx, np.int64); E = Rc['elig'][sub]; rr, cc = np.nonzero(E); rec = sub[rr]
    kc = Rc['kind_code'][cc]; oh = (kc[:, None] == np.arange(7)[None, :]).astype(np.float32); ctx = Rc['ctx'][rec]; Td = Rc['Td'][rec]
    X = np.empty((len(rec), len(CHAN_COLS)), np.float32)
    X[:, 0] = Rc['a92'][rec, cc]; X[:, 1] = Rc['r92'][rec, cc]; X[:, 2] = (kc >= 5).astype(np.float32); X[:, 3:10] = oh
    X[:, 10] = Rc['rk92'][rec, cc]; X[:, 11] = Rc['ra92'][rec, cc]; X[:, 12] = Rc['bm92'][rec, cc]; X[:, 13] = Rc['nm92'][rec, cc]
    X[:, 14:20] = ctx; X[:, 20:24] = Td * (cc >= M_WLS_CH)[:, None]
    y = None if y_channel is None else np.asarray(y_channel)[rec, cc]
    return X, rec, cc.astype(np.int16), y

def subsample_search_rows(rec_ids, rec_pos, chan, y, seed=SEED_SUB, k_neg=NEG_PER_REC):
    """§10: kayıtlar artan record_id (dizgi) sırasında; her kayıtta bütün pozitif kanallar ve saldırısız uygun kanallardan en çok k_neg tanesi: negatif sayısı > k_neg ise bir
    `rng.choice(negatif_satır_konumları (artan), k_neg, replace=False)`, değilse hepsi (rng çağrılmaz). rec_ids: kayıt konumu → record_id. Döner: bool maske (satırlar üzerinde)."""
    rng = np.random.default_rng(seed); keep = np.zeros(len(rec_pos), bool)
    order = np.argsort(rec_ids[np.unique(rec_pos)], kind='stable'); urec = np.unique(rec_pos)[order]     # artan record_id sırası
    starts = np.searchsorted(rec_pos, urec, side='left'); ends = np.searchsorted(rec_pos, urec, side='right')       # rec_pos kayıt-büyük sıralı
    for st, en in zip(starts, ends):
        yy = y[st:en]; keep[st:en][yy] = True; neg = np.where(~yy)[0] + st
        if len(neg) > k_neg: keep[rng.choice(neg, k_neg, replace=False)] = True
        else: keep[neg] = True
    return keep

# ---------------------------------------------------------------- yerelleştirme grup düzeyi yeterli istatistik motoru (§7.6, §7.7)
class LocEngine:
    """Havuz: kayıtlar × 82 WLS kanalı skor S (uygun olmayan -inf), uygunluk E, etiket Y, grup indeksi. (kural, c_L) ızgarası sabit; her örneklemde seçim yeniden yapılır."""
    def __init__(self, grid, G, W):
        self.grid = np.asarray(grid, np.float64); self.T = len(grid); self.G = G; self.W = W.astype(np.float64); self.nres = W.shape[0]
    def stats(self, S, E, Y, gidx, rec_mask):
        """(4, T, G) TP, FP ve (G,) P (saldırılı uygun WLS kanal sayısı) — kural sırası RULES."""
        T, G = self.T, self.G; idx = np.where(rec_mask)[0]; S = S[idx]; E = E[idx]; Y = Y[idx] & E; g = gidx[idx]
        TP = np.zeros((4, T, G)); FP = np.zeros((4, T, G)); P = np.bincount(g, weights=Y.sum(1).astype(np.float64), minlength=G)
        Sm = np.where(E, S, -np.inf)
        order = np.argsort(-Sm, axis=1, kind='stable')                       # eşitlikte düşük kanal indeksi önce
        for ri, K in enumerate(RULE_K):
            if K is None: sel = E; sc = S
            else:
                topi = order[:, :K]; rowi = np.arange(len(idx))[:, None]; sel = np.zeros_like(E); sel[rowi, topi] = True; sel &= E; sc = S
            rr, cc = np.nonzero(sel); kk = np.searchsorted(self.grid, sc[rr, cc], side='right')      # eşik t seçilir ⇔ grid[t] ≤ s ⇔ t < kk
            gg = g[rr]; yy = Y[rr, cc]
            for lab, tgt in ((True, TP[ri]), (False, FP[ri])):
                m = yy == lab; h = np.bincount(gg[m] * (T + 1) + kk[m], minlength=G * (T + 1)).reshape(G, T + 1).astype(np.float64)
                tail = np.cumsum(h[:, ::-1], axis=1)[:, ::-1]               # tail[:, k] = Σ_{k' ≥ k} h
                tgt[:, :] = tail[:, 1:].T                                    # t için Σ_{k' > t}
        return TP, FP, P
    def select_and_eval(self, selpool, decpool):
        """selpool, decpool: (TP, FP, P). Her örneklem için F1'i en büyük (kural, c_L) (bayrak sırası: kural-büyük, düşük c_L); karar havuzunda kesinlik/duyarlılık/F1. Nokta: W = 1."""
        out = {}
        for tag, W in (('pt', np.ones((1, self.G))), ('bt', self.W)):
            TP, FP, P = selpool; TPw = np.einsum('bg,rtg->brt', W, TP); FPw = np.einsum('bg,rtg->brt', W, FP); Pw = W @ P
            FN = Pw[:, None, None] - TPw; den = 2 * TPw + FPw + FN
            F1 = np.where(den > 0, 2 * TPw / np.where(den > 0, den, 1.0), 0.0).reshape(len(W), -1)
            best = np.argmax(F1, axis=1); ri, ti = best // self.T, best % self.T
            TPd, FPd, Pd = decpool
            tpd = np.einsum('bg,bg->b', W, TPd[ri, ti]); fpd = np.einsum('bg,bg->b', W, FPd[ri, ti]); pd_ = W @ Pd
            fnd = pd_ - tpd
            with np.errstate(invalid='ignore', divide='ignore'):
                prec = np.where(tpd + fpd > 0, tpd / (tpd + fpd), 0.0); rec = np.where(pd_ > 0, tpd / np.where(pd_ > 0, pd_, 1.0), np.nan)
                den2 = 2 * tpd + fpd + fnd; f1 = np.where(pd_ > 0, np.where(den2 > 0, 2 * tpd / np.where(den2 > 0, den2, 1.0), 0.0), np.nan)
            prec = np.where(pd_ > 0, prec, np.nan)
            out[tag] = dict(rule=ri, t=ti, f1=f1, prec=prec, rec=rec, tp=tpd, fp=fpd, fn=fnd, P=pd_, sel_f1=F1[np.arange(len(W)), best])
        return out

def topk_stats(S, E, Y, gidx, G, rec_mask, K):
    """Eşiksiz top-K (yalnız uygun WLS kanalları): (TP, FP, P) grup başına."""
    idx = np.where(rec_mask)[0]; S = S[idx]; E = E[idx]; Y = Y[idx] & E; g = gidx[idx]
    Sm = np.where(E, S, -np.inf); order = np.argsort(-Sm, axis=1, kind='stable')[:, :K]; sel = np.zeros_like(E); sel[np.arange(len(idx))[:, None], order] = True; sel &= E
    TP = np.bincount(g, weights=(sel & Y).sum(1).astype(np.float64), minlength=G); FP = np.bincount(g, weights=(sel & ~Y).sum(1).astype(np.float64), minlength=G)
    P = np.bincount(g, weights=Y.sum(1).astype(np.float64), minlength=G); return TP, FP, P

def prf_boot(TP, FP, P, W):
    """grup düzeyi (TP, FP, P) ve ağırlıklar W (B×G) → kesinlik, duyarlılık, F1 (B,)."""
    tp = W @ TP; fp = W @ FP; pp = W @ P
    with np.errstate(invalid='ignore', divide='ignore'):
        prec = np.where(tp + fp > 0, tp / (tp + fp), 0.0); rec = np.where(pp > 0, tp / np.where(pp > 0, pp, 1.0), np.nan)
        den = 2 * tp + fp + (pp - tp); f1 = np.where(den > 0, 2 * tp / np.where(den > 0, den, 1.0), 0.0)
    prec = np.where(pp > 0, prec, np.nan); f1 = np.where(pp > 0, f1, np.nan); return prec, rec, f1

def mask_rep(S92, E92, rule_idx, c_L):
    """Operasyonel mask_rep (§7.6): WLS kanallarında s ≥ c_L ve R_K'de en çok K (yalnız WLS sayılır; eşitlikte düşük indeks); telemetri kanallarında aynı c_L ile s ≥ c_L.
    S92, E92: (n, 92); döner bool (n, 92)."""
    M = 82; K = RULE_K[rule_idx]; out = np.zeros(E92.shape, bool)
    sel = E92[:, :M] & (S92[:, :M] >= c_L)
    if K is not None:
        Sm = np.where(E92[:, :M], S92[:, :M], -np.inf); order = np.argsort(-Sm, axis=1, kind='stable')[:, :K]
        top = np.zeros(sel.shape, bool); top[np.arange(len(sel))[:, None], order] = True; sel &= top
    out[:, :M] = sel; out[:, M:] = E92[:, M:] & (S92[:, M:] >= c_L); return out

# ---------------------------------------------------------------- yardımcı: model dosyası ve çıktı yazımı
class Ctx:
    """Çıktı klasörü, izinli bölmeler, günlükler, durdurma ve bütçe."""
    def __init__(self, out, dry, budget_s=None, mem_gib=6.0):
        self.out = out; self.dry = dry; self.t0 = time.time(); self.budget_s = budget_s; self.mem_gib = mem_gib
        if os.path.exists(out): raise StopRun(f'--out mevcut, yazmadan durdu (başarısız koşular silinmez): {out}')
        os.makedirs(out)
    def P(self, n): return os.path.join(self.out, n)
    def jdump(self, o, n):
        if self.dry and isinstance(o, dict): o = {'dry': True, **o}
        with open(self.P(n), 'wb') as f: f.write(jbytes(o))
    def jappend(self, n, o):
        with open(self.P(n), 'a', encoding='utf-8') as f: f.write(json.dumps(B.clean_json(o), ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n')
    def runlog(self, event, **kw): self.jappend('run_log.jsonl', dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), dry=self.dry, event=event, elapsed_s=round(time.time() - self.t0, 1), **kw))
    def elapsed(self): return time.time() - self.t0
    def check(self, where=''):
        pm = peak_mem_bytes()
        if self.mem_gib is not None and pm > self.mem_gib * (1 << 30): self.stop('bellek sınırı aşıldı', peak_gib=pm / (1 << 30), where=where)
        if self.budget_s is not None and self.elapsed() > self.budget_s: self.stop('duvar saati bütçesi aşıldı', limit_s=self.budget_s, where=where)
    def stop(self, reason, **kw):
        self.runlog('stop', reason=reason, **kw)
        try: self.jdump(dict(stopped=reason, **kw), 'stop.json')
        except Exception: pass
        raise StopRun(f'DURDU: {reason} {kw}')

# ================================================================ modeller (kart §6.1, §6.2, §8)
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import StratifiedGroupKFold, GroupShuffleSplit
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_auc_score, average_precision_score

DET_ARMS = {   # ad: (tür, görünüm, hp k)  — §6.1, §8 (k aileleri paylaşır)
    'M-LR': ('lr', 'V-res', 1), 'M-MASK-LR': ('lr', 'V-mask', 1),
    'M-GB-res': ('gb', 'V-res', 2), 'M-GB-full': ('gb', 'V-full', 2), 'M-GB-z': ('gb', 'V-z', 2), 'M-MASK-GB': ('gb', 'V-mask', 2),
    'M-MLP': ('mlp', 'V-full', 3)}
CANDIDATES = ['M-LR', 'M-GB-res', 'M-GB-full', 'M-MLP']          # §6.1 aday küme; sıra = basitlik sırası (§6.3 madde 2b)
LOC_ARMS = {'L-RES-GB': ('gb', 4), 'L-MULTI': ('mlp', 5)}
LOC_CANDIDATES = ['L-RES-GB', 'L-MULTI']
BASELINE_ARMS = ['B-J', 'B-LNR', 'B-TEL', 'B-MASKCNT']

def sample_hp(k, kind, loc_gb=False, n=N_CFG):
    """§8: rng = default_rng(SeedSequence([20261117, k])); n çekiliş, her çekilişte parametreler tablo sırasıyla; log-düzgün: exp(rng.uniform(log lo, log hi));
    küme seçimi: vals[rng.integers(0, len(vals))]; tamsayı aralığı: rng.integers(lo, hi + 1); MLP'de birim sayısı yalnız var olan katmanlar için çekilir."""
    rng = np.random.default_rng(np.random.SeedSequence([SEED_HPS, k])); out = []
    logu = lambda lo, hi: float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
    pick = lambda vals: vals[int(rng.integers(0, len(vals)))]
    for c in range(n):
        if kind == 'lr': cfg = dict(C=logu(1e-3, 1e4))
        elif kind == 'gb':
            cfg = dict(max_depth=int(pick([3, 4, 6, 8])), max_iter=int(rng.integers(100, 601)), learning_rate=logu(0.02, 0.3),
                       min_samples_leaf=int(pick([50, 200, 1000] if loc_gb else [20, 50, 100, 200])), max_leaf_nodes=int(pick([15, 31, 63])), l2_regularization=logu(1e-4, 1.0))
        elif kind == 'mlp':
            nl = int(pick([1, 2])); units = [int(pick([64, 128, 256])) for _ in range(nl)]
            cfg = dict(hidden_layer_sizes=units, alpha=logu(1e-5, 1e-1), learning_rate_init=logu(1e-4, 1e-2))
        else: raise ValueError(kind)
        cfg['index'] = c; out.append(cfg)
    return out

def hp_space(n=N_CFG):
    return {'LR': dict(k=1, configs=sample_hp(1, 'lr', n=n)), 'GB': dict(k=2, configs=sample_hp(2, 'gb', n=n)), 'MLP': dict(k=3, configs=sample_hp(3, 'mlp', n=n)),
            'L-RES-GB': dict(k=4, configs=sample_hp(4, 'gb', loc_gb=True, n=n)), 'L-MULTI': dict(k=5, configs=sample_hp(5, 'mlp', n=n))}

def simplicity_key(kind, cfg):
    """§6.3 madde 2(a): LR küçük C; GB küçük max_depth, sonra küçük max_iter, sonra küçük max_leaf_nodes; MLP daha az toplam gizli birim, sonra büyük alpha."""
    if kind == 'lr': return (cfg['C'],)
    if kind == 'gb': return (cfg['max_depth'], cfg['max_iter'], cfg['max_leaf_nodes'])
    return (sum(cfg['hidden_layer_sizes']), -cfg['alpha'])

def _check_no_nan(X, what):
    if not np.isfinite(X).all(): raise ConsistencyErr(f'{what}: NaN/inf (GBDT yerleşik NaN yolu kapalı; kuraldan sonra NaN kalmamalı)')

def fit_lr(X, y, cfg, seed=None):
    clf = LogisticRegression(C=cfg['C'], penalty='l2', solver='lbfgs', max_iter=5000, tol=1e-6, class_weight='balanced')
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); clf.fit(X, y)
    return clf, dict(converged=not any(issubclass(x.category, ConvergenceWarning) for x in w), n_iter=int(np.max(clf.n_iter_)))

def fit_hgb(X, y, cfg, seed, balanced=True):
    _check_no_nan(X, 'HGB girdisi')
    clf = HistGradientBoostingClassifier(loss='log_loss', learning_rate=cfg['learning_rate'], max_iter=cfg['max_iter'], max_leaf_nodes=cfg['max_leaf_nodes'], max_depth=cfg['max_depth'],
                                         min_samples_leaf=cfg['min_samples_leaf'], l2_regularization=cfg['l2_regularization'], max_bins=255, early_stopping=False,
                                         class_weight='balanced' if balanced else None, random_state=seed)
    clf.fit(X, y); return clf, dict(converged=True, n_iter=int(clf.n_iter_))

def mlp_forward(coefs, intercepts, X):
    a = X
    for i, (Wt, bt) in enumerate(zip(coefs, intercepts)):
        a = a @ Wt + bt
        if i < len(coefs) - 1: a = np.maximum(a, 0.0)
    return a

def _softplus(x): return np.logaddexp(0.0, x)

def mlp_stop_loss(logit, y, w):
    """Sınıf ağırlıklı log-kaybı (ikili: w ile ağırlıklı ortalama; çok etiketli: ağırlıksız, tüm elemanların ortalaması)."""
    l = _softplus(logit) - y * logit
    return float(np.average(l.astype(np.float64), weights=w)) if w is not None else float(np.mean(l, dtype=np.float64))

def fit_mlp_es(X, y, groups, cfg, seed, balanced=True, multilabel=False, max_epochs=MLP_MAX_EPOCH):
    """§8 erken durdurma protokolü: GroupShuffleSplit(test_size=0.1, random_state=seed) ile group üzerinden iç-eğitim/iç-durdurma; partial_fit ile devir devir (ilk çağrıda classes;
    sınıf ağırlıkları sample_weight ile); her devirden sonra iç-durdurma kümesinin sınıf-ağırlıklı log-kaybı; en çok 300 devir; 20 devir boyunca ref kayıptan mutlak 1e-4'ten fazla
    iyileşme yoksa dur; en küçük kayıplı devrin ağırlıkları geri yüklenir. X float32'ye çevrilir (MLP float32 ile eğitilir ve puanlanır).
    NOT (sklearn 1.7.2 gözlemi): partial_fit her çağrıda n_iter_'i 0'a çeker (n_iter_ = 1 kalır); devir sayısı bu kodda kendi sayacıyla tutulur."""
    X = np.ascontiguousarray(X, np.float32); gss = GroupShuffleSplit(n_splits=1, test_size=0.1, random_state=seed)
    itr, ist = next(gss.split(X, groups=groups)); Xa, Xs = X[itr], X[ist]; ya, ys = y[itr], y[ist]
    if multilabel: swa = None; sws = None; classes = np.arange(y.shape[1])
    else:
        swa = B.sw_balanced(ya) if balanced else None; classes = [0, 1]
        n_a, n1 = len(ya), int((ya == 1).sum()); n0 = n_a - n1
        sws = np.where(ys == 1, n_a / (2.0 * n1), n_a / (2.0 * n0)) if balanced else None
    clf = MLPClassifier(hidden_layer_sizes=tuple(cfg['hidden_layer_sizes']), activation='relu', solver='adam', alpha=cfg['alpha'], batch_size=256,
                        learning_rate_init=cfg['learning_rate_init'], early_stopping=False, random_state=seed)
    ref = np.inf; minl = np.inf; since = 0; best_ep = 0; best_w = None; hist = []; stopped = False
    for ep in range(1, max_epochs + 1):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', ConvergenceWarning)
            clf.partial_fit(Xa, ya, sample_weight=swa, classes=classes if ep == 1 else None)
        lg = mlp_forward(clf.coefs_, clf.intercepts_, Xs); lg = lg if multilabel else lg[:, 0]; L = mlp_stop_loss(lg, ys, sws); hist.append(L)
        if L < minl: minl = L; best_ep = ep; best_w = ([c.copy() for c in clf.coefs_], [b.copy() for b in clf.intercepts_])
        if L < ref - MLP_MIN_DELTA: ref = L; since = 0
        else:
            since += 1
            if since >= MLP_PATIENCE: stopped = True; break
    clf.coefs_, clf.intercepts_ = best_w
    info = dict(converged=bool(stopped), n_epochs_run=len(hist), best_epoch=best_ep, best_stop_loss=minl, hit_max_epochs=bool(not stopped), n_inner_train=int(len(itr)), n_inner_stop=int(len(ist)),
                inner_train_fraction=float(len(itr) / len(X)), stop_loss_curve_last=hist[-3:], t_=int(getattr(clf, 't_', -1)))
    return clf, info

def score_entry(entry, X):
    """Dondurulmuş model girdisi (joblib sözlüğü) ile puanlama. X: ölçekleme ÖNCESİ ham tasarım matrisi (design() çıktısının ölçeklenmemiş hali + topo_onehot).
    kind 'lr'/'gb' → estimator.decision_function(Xs); 'mlp' → mlp_forward(coefs_, intercepts_, Xs.astype(float32))[:, 0]; 'mlp_multi' → (n, 92) logit."""
    Xs = np.asarray(X, np.float64)
    if entry.get('scaler_mean') is not None: Xs = apply_scaler(Xs, entry['scaler_mean'], entry['scaler_std'])
    else: Xs = np.where(np.isnan(Xs), 0.0, Xs)
    est = entry['estimator']
    if entry['kind'] in ('lr', 'gb'): return np.asarray(est.decision_function(Xs), np.float64)
    out = mlp_forward(est.coefs_, est.intercepts_, Xs.astype(np.float32)); return np.asarray(out[:, 0] if entry['kind'] == 'mlp' else out)

def fit_arm(kind, X, y, cfg, seed, groups=None, balanced=True):
    if kind == 'lr': return fit_lr(X, y, cfg, seed)
    if kind == 'gb': return fit_hgb(X, y, cfg, seed, balanced)
    if kind == 'mlp': return fit_mlp_es(X, y, groups, cfg, seed, balanced)
    raise ValueError(kind)

def predict_arm(kind, clf, X):
    if kind in ('lr', 'gb'): return np.asarray(clf.decision_function(X), np.float64)
    return np.asarray(mlp_forward(clf.coefs_, clf.intercepts_, np.ascontiguousarray(X, np.float32))[:, 0], np.float64)

# ---------------------------------------------------------------- CV ve seçim ölçütleri (§6.3)
def make_folds(cvgroup, band):
    """§6.3 madde 1: StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=20261111); split(np.zeros(n), band, cvgroup). Döner (fold_of (n,), [(tr, te)...])."""
    n = len(cvgroup); folds = [(np.sort(a), np.sort(b)) for a, b in StratifiedGroupKFold(n_splits=N_FOLD, shuffle=True, random_state=SEED_CV).split(np.zeros(n), band, cvgroup)]
    fold_of = np.full(n, -1, np.int64)
    for k, (tr, te) in enumerate(folds): fold_of[te] = k
    for k, (tr, te) in enumerate(folds):
        if set(cvgroup[tr].tolist()) & set(cvgroup[te].tolist()): raise ConsistencyErr('CV: eğitim ve test grupları ayrık değil')
    if not (fold_of >= 0).all(): raise ConsistencyErr('CV: her satır tam bir test katında olmalı')
    return fold_of, folds

def s_det_fold(score, fold_te, clean, spstar, core_sp1):
    """S_det(kat) = yakalama(çekirdek ∧ stealth_pass=1, havuzlu) − YA(temiz ∧ sp*=1), eşik = kat içi temiz skorların 0,95 niceliği ('higher'). Boş küme → None."""
    s = score[fold_te]; cl = clean[fold_te]; sp = spstar[fold_te]; co = core_sp1[fold_te]
    if cl.sum() == 0: return None
    thr = q_higher(s[cl], 0.95); c1 = co; c0 = cl & sp
    cap = None if c1.sum() == 0 else float((s[c1] >= thr).mean()); fa = None if c0.sum() == 0 else float((s[c0] >= thr).mean())
    return dict(s_det=None if (cap is None or fa is None) else cap - fa, thr=thr, capture=cap, fa=fa)

def auc_safe(y, s):
    y = np.asarray(y)
    return float(roc_auc_score(y, s)) if len(y) and y.min() != y.max() else None

def pick_best_config(cands):
    """cands: [{'index', 'kind', 'cfg', 's_det', 'auc'}]. Sıra: daha yüksek S_det, daha yüksek OOF ROC-AUC, daha basit (sözlüksel), küçük indeks. S_det/AUC None → −∞."""
    def key(c):
        sd = -np.inf if c['s_det'] is None else c['s_det']; au = -np.inf if c['auc'] is None else c['auc']
        return (-sd, -au, simplicity_key(c['kind'], c['cfg']), c['index'])
    return sorted(cands, key=key)[0]

def pick_best_arm(arm_best):
    """arm_best: {kol: aday sözlüğü}; sıra: S_det, OOF ROC-AUC, kol basitlik sırası (CANDIDATES), hp indeksi."""
    def key(a):
        c = arm_best[a]; sd = -np.inf if c['s_det'] is None else c['s_det']; au = -np.inf if c['auc'] is None else c['auc']
        return (-sd, -au, CANDIDATES.index(a), c['index'])
    return sorted(arm_best, key=key)[0]

# ---------------------------------------------------------------- dondurulmuş model girdisi (joblib sözlüğü)
def make_entry(arm, kind, view, cfg, seed, clf, dinfo, info, columns, extra=None):
    """joblib girdisi: arm, kind ('lr'|'gb'|'mlp'|'mlp_multi'), view, config (hp sözlüğü), seed, estimator (sklearn nesnesi), scaler_mean/std (LR ve MLP için; ağaçlarda None),
    topo_vocab (V-full için sıralı topoloji kimlikleri, yoksa None), columns (ham tasarım sütun adları, topo_onehot sonda), fit_info, score_call (puanlama çağrısı metni)."""
    e = dict(arm=arm, kind=kind, view=view, config={k: v for k, v in cfg.items()}, seed=int(seed), estimator=clf, scaler_mean=dinfo.get('mean'), scaler_std=dinfo.get('std'),
             topo_vocab=None if dinfo.get('topo_vocab') is None else np.asarray(dinfo['topo_vocab']), columns=list(columns), fit_info=info,
             sklearn_version=sklearn.__version__, numpy_version=np.__version__,
             score_call={'lr': 'estimator.decision_function(Xs)', 'gb': 'estimator.decision_function(Xs)', 'mlp': 'mlp_forward(coefs_, intercepts_, Xs.astype(float32))[:, 0]',
                         'mlp_multi': 'mlp_forward(coefs_, intercepts_, Xs.astype(float32))  # (n, 92)'}[kind] + '; Xs = (X - scaler_mean) / scaler_std, NaN -> 0 (ölçekleyici varsa) | NaN -> 0 (ağaç)')
    if extra: e.update(extra)
    return e

def design_columns(V, view, topo_flag=None, cols=None, vocab=None):
    names = V['names_mask'] if view == 'V-mask' else [V['names'][i] for i in (view_columns(V, view) if cols is None else cols)]
    use_topo = (view == 'V-full') if topo_flag is None else topo_flag
    if use_topo: names = names + ['topo_onehot[' + str(v) + ']' for v in (vocab if vocab is not None else [])]
    return names
