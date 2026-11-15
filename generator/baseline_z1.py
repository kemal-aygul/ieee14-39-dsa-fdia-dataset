# Z1-d A6 taban uretici (on_kayit/Z1D_TABAN_KARTI.md, SHA 5a4cc30b...; TEK sartname). Yalniz egitim, grup korumali kat disi (OOF) taban skorlar (IEEE14, IEEE39).
#   python -B baseline_z1.py --system {ieee14,ieee39} --out runs/<sistem>_baseline_v1 --groups all|<virgullu egitim grup listesi> [--time-budget-s S] [--mem-limit-gb 6]
#   python -B baseline_z1.py --system {ieee14,ieee39} --out <dizin> --synthetic        (veri dosyasi acmadan sentetik uctan uca kod sinamasi)
#   python -B baseline_z1.py --system {ieee14,ieee39} --selftest-invariance           (kart §3 R-9: raporlama/hedef alanlari karisinca ozellik matrisleri bit esit)
#   python -B baseline_z1.py --system {ieee14,ieee39} --selftest                      (iç sınamalar: R-9, agirlikli AUC/AP, K6, sayim kontrolu, L-LNR kanal haritasi, grup dogrulama)
# Ortam: .venv-m1 (py 3.12.10, numpy 2.3.5, sklearn 1.7.2, scipy 1.17.0); BLAS = 1 (AGENTS kural 7); tek surec.
#
# TEST HIJYENI [AGENTS kural 1; kart §2.1]:
#   - Grup argumani yoksa ya da egitim disi grup verilirse HICBIR kayit/etiket dosyasi acilmaz, --out olusturulmaz (constants.json yalniz 'structural-check' rolüyle, grup listesini
#     turetmek icin okunur: kart §2.1 "Liste kodda bu dosyadan turetilir").
#   - Acilan kayit npz uyeleri kartin §2.1 listesiyle sinirlidir (GroupFile.get beyaz liste; liste disi uye istenirse RuntimeError). Karma dosyalar (features_primary, join_table,
#     strata_ids, labels.json, points.json) ACILMAZ; dogrulama/kalibrasyon/test grup dosyalari hicbir rolle acilmaz.
#   - Dogrulama/kalibrasyon/test icin hicbir deger uretilmez.
# DURDURMA [kart §2.1, §3, §4.1, §7]: Stop alt siniflari: ArgErr (2), SourceDefect (3), Consistency (4), LockMismatch (5), BudgetStop (6). Veri yukleme + kontroller bittikten
#   sonra --out olusturulur; ondan once hicbir sey yazilmaz. --out varsa uretici durur (kart §7).
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # AGENTS kural 7 / kart §7 (numpy icinde aktarimindan once)
sys.dont_write_bytecode = True
import re, json, time, hashlib, argparse, platform, warnings, ctypes
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
if HERE not in sys.path: sys.path.insert(0, HERE)
import scipy
from scipy.stats import chi2 as _chi2
import sklearn
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.exceptions import ConvergenceWarning
import audit_static as _AS14           # yalniz hx (salt okunur ice aktarim; kart §3 eksik kanal kurali)
import audit_static39 as _AS39
import export_graph as _EG             # yalniz canon_xhat, op_id_of, group_of_record (salt okunur)

SCHEMA = 'baseline_z1/1'
CODE_REL = 'generator/baseline_z1.py'
CARD_REL = 'on_kayit/Z1D_TABAN_KARTI.md'
CARD_SHA = '5a4cc30bc54a5325d9ada011481a1c9ee3f1ec6d69f06def6598a2214e79072a'
HXF = {'ieee14': _AS14.hx, 'ieee39': _AS39.hx}
HX_MODULES = {'ieee14': 'generator/audit_static.py', 'ieee39': 'generator/audit_static39.py'}

# ---------------------------------------------------------------- kart sabitleri
SEED_OUTER, SEED_INNER, SEED_BOOT, SEED_SHUF = 20261110, 20261111, 20261112, 20261115          # §4.2, §4.5, §4.5.7
SEEDS_MODEL = [20261110 + i for i in range(5)]                                                  # §4.3 (M1 §1.4)
N_OUTER, N_INNER, N_BOOT, N_TRAIN_GROUPS = 5, 3, 1000, 72
CGRID = [1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0]                                                   # §4.3 LR
MLP_GRID = [((64,), 1e-2), ((64,), 1e-3), ((64,), 1e-4), ((128, 64), 1e-2), ((128, 64), 1e-3), ((128, 64), 1e-4)]   # basitlik sirasi: kucuk gizli katman, buyuk alpha (§4.3)
LR_KW = dict(penalty='l2', solver='lbfgs', max_iter=2000, class_weight='balanced')
MLP_KW = dict(solver='adam', learning_rate_init=1e-3, max_iter=200, batch_size=256, early_stopping=False)
J_CLIP = 700.0                                                                                  # §4.1
Q_THR = 0.95
FAM_A = ('clean',)
FAM_B = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
ATTACK_FAMS = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')                                       # §2.2 T2 "saldiri kumesi"
K4_FAMS = ATTACK_FAMS
FAM_CA = {'clean': 0, 'D1': 0, 'D2': 0, 'C1': 1, 'C2-F': 1, 'C2-R': 1, 'C2-V': 1, 'C2o': 1, 'C3': 1, 'D3': 1}    # §2.2 (Z1C §3 aile kurali)
EXPECT = {'ieee14': dict(sa=8640, sb=69157, t2=69157, excl_sb=8603), 'ieee39': dict(sa=8640, sb=70064, t2=70064, excl_sb=7696)}     # §2.2
PSEUDO_MIN_GROUPS = 8        # YALNIZ gelistirme alt kumesi: grup sayisi bunun altindaysa op_id sahte grup (kat sayisi yetmedigi icin); tam kosuda kullanilmaz
BASE_TOPO = 'base'
_K6_NONE = re.compile(r'^g(\d+)_d(\d+)$')
_K6_EV = re.compile(r'^g(\d+)_d(\d+)_(drift|loadstep|n1)(\d+)$')
EVENTS = ('none', 'drift', 'loadstep', 'n1')

LAYOUT = {
    'ieee14': dict(sa='runs/static_a_0411896d', sb='runs/static_b_0411896d', loc='runs/ieee14_localization_v1', strata='runs/ieee14_strata_v1',
                   sa_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', sb_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json',
                   z1b_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json', z1c_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json',
                   schema='feature_schema_1.3.0.json', allow_key='allow'),
    'ieee39': dict(sa='runs/ieee39_static_a_88d748d4', sb='runs/ieee39_static_b_88d748d4', loc='runs/ieee39_localization_v1', strata='runs/ieee39_strata_v1',
                   sa_lock='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json', sb_lock='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json',
                   z1b_lock='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json', z1c_lock='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json',
                   schema='feature_schema_ieee39_1.3.0.json', allow_key='allow_primary')}

# kayit npz uyeleri beyaz listesi (kart §2.1; baska hicbir uye okunmaz)
REC_A = ('record_id', 'group_id', 'split', 'se_code', 'c_A', 'attack_family', 'topology_id', 'z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters')
REC_B = REC_A + ('feasible', 'stealth_pass', 'target_magnitude', 'dos_rate', 'rtu_lost')
REC_B39 = REC_B + ('stealth_pass_cal',)
LOC_ALLOWED = ('record_id', 'y_target', 'bus_label_defined')
INPUT_FIELDS = ('z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters', 'topology_id')    # ozellik kurucuya verilebilen TEK alanlar (§3)

# ---------------------------------------------------------------- durdurma
class Stop(Exception): code = 4
class ArgErr(Stop): code = 2
class SourceDefect(Stop): code = 3
class Consistency(Stop): code = 4
class LockMismatch(Stop): code = 5
class BudgetStop(Stop): code = 6

# ---------------------------------------------------------------- yardimcilar
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def clean_json(o):
    if isinstance(o, dict): return {str(k): clean_json(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean_json(v) for v in o]
    if isinstance(o, np.ndarray): return clean_json(o.tolist())
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.bool_): return bool(o)
    return o

def jbytes(o): return (json.dumps(clean_json(o), indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')

def peak_mem_bytes():
    """Tepe calisma kumesi (Windows psapi PeakWorkingSetSize; psutil yok). Windows disi: resource.ru_maxrss."""
    try:
        from ctypes import wintypes as wt
        class PMC(ctypes.Structure):
            _fields_ = [('cb', wt.DWORD), ('PageFaultCount', wt.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                        ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                        ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
        k32 = ctypes.WinDLL('kernel32'); ps = ctypes.WinDLL('psapi')
        k32.GetCurrentProcess.restype = wt.HANDLE
        ps.GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(PMC), wt.DWORD]; ps.GetProcessMemoryInfo.restype = wt.BOOL
        pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
        if not ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb): raise OSError('GetProcessMemoryInfo')
        return int(pmc.PeakWorkingSetSize)
    except Exception:
        try:
            import resource; return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024
        except Exception: return -1

class Budget:
    def __init__(self, time_s, mem_gb):
        self.t0 = time.time(); self.time_s = time_s; self.mem_gb = mem_gb
    def elapsed(self): return time.time() - self.t0
    def check(self, where=''):
        pm = peak_mem_bytes()
        if self.mem_gb is not None and pm > self.mem_gb * (1 << 30): raise BudgetStop(f'bellek siniri asildi ({pm / (1 << 30):.2f} GB > {self.mem_gb} GB) @ {where}')
        if self.time_s is not None and self.elapsed() > self.time_s: raise BudgetStop(f'sure butcesi asildi ({self.elapsed():.0f} s > {self.time_s} s) @ {where}')

def log(msg, B=None):
    print(f'[{(B.elapsed() if B else 0):8.1f}s] {msg}', flush=True)

# ---------------------------------------------------------------- erisim gunlugu (bellekte; kart §2.1 son madde)
class Alog:
    def __init__(self, repo):
        self.repo = os.path.abspath(repo); self.entries = []; self.sha = {}
    def rel(self, p):
        p = os.path.abspath(p)
        return os.path.relpath(p, self.repo).replace(os.sep, '/') if (p == self.repo or p.startswith(self.repo + os.sep)) else p.replace(os.sep, '/')
    def hash(self, path):
        ap = os.path.abspath(path)
        if ap not in self.sha: self.sha[ap] = file_sha(path)
        return self.sha[ap]
    def add(self, path, role, split=None, members=None):
        e = dict(path=self.rel(path), sha256=self.hash(path), role=role)
        if split is not None: e['split'] = split
        if members is not None: e['members'] = sorted(members)
        self.entries.append(e); return e['sha256']
    def text(self): return ''.join(json.dumps(e, ensure_ascii=False, sort_keys=True) + '\n' for e in self.entries)

# ---------------------------------------------------------------- ag sabitleri (constants.json)
def net_constants(c, system):
    NB, NL, REF, M, N_ST = int(c['NB']), int(c['NL']), int(c['REF']), int(c['M_WLS']), int(c['N_ST'])
    C = dict(NB=NB, NL=NL, REF=REF, M_WLS=M, N_ST=N_ST, system=system)
    for k in ('GHK', 'BHK', 'BH', 'TAP', 'PHI', 'SH_G', 'SH_B', 'SIG'): C[k] = np.asarray(c[k], np.float64)
    for k in ('F', 'T', 'SH_BUS', 'RTU', 'ZI'): C[k] = np.asarray(c[k], np.int64)
    C['KIND'] = [str(x) for x in c['KIND']]; C['ATTACKABLE'] = np.asarray(c['ATTACKABLE'], bool)
    C['LINE_IDX'] = [str(x) for x in c['LINE_IDX']]
    C['NC'] = len(C['KIND'])
    C['group_splits'] = {int(k): v for k, v in c['group_splits'].items()}
    C['group_band'] = {int(k): int(v) for k, v in c['group_band'].items()}
    if not (len(C['SIG']) == C['NC'] == len(C['RTU']) == len(C['ATTACKABLE'])): raise SourceDefect('constants.json: SIG/RTU/ATTACKABLE/KIND uzunluklari tutarsiz')
    if M != 3 * NB + 2 * NL or N_ST != 2 * NB - 1: raise SourceDefect('constants.json: M_WLS/N_ST tutarsiz')
    # kart §4.1 L-LNR kod sinamasi: KIND[:M_WLS] blok sirasi, V/P/Q'da RTU[i] = i mod NB, Pf/Qf'de RTU[i] = F[l]
    exp = ['V'] * NB + ['P'] * NB + ['Q'] * NB + ['Pf'] * NL + ['Qf'] * NL
    if C['KIND'][:M] != exp: raise Consistency('KIND[:M_WLS] blok sirasi beklenen V,P,Q,Pf,Qf duzeniyle uyusmuyor')
    for i in range(3 * NB):
        if C['RTU'][i] != i % NB: raise Consistency(f'RTU[{i}] != i mod NB')
    for i in range(3 * NB, M):
        l = i - 3 * NB if i < 3 * NB + NL else i - 3 * NB - NL
        if C['RTU'][i] != C['F'][l]: raise Consistency(f'RTU[{i}] != F[{l}]')
    C['virtual'] = ~C['ATTACKABLE'][:M]                    # sanal kanal kumesi: ATTACKABLE disindaki WLS kanallari (§3)
    kinds = []
    for k in C['KIND'][:M]:
        if k not in kinds: kinds.append(k)
    C['KIND_ORDER'] = kinds                               # ilk gorunus sirasi (V, P, Q, Pf, Qf)
    C['KIND_IDX'] = [np.array([i for i in range(M) if C['KIND'][i] == k]) for k in kinds]
    C['NONREF'] = np.array([b for b in range(NB) if b != REF])
    return C

def chan_buses(C):
    """L-LNR (§4.1): kanal i icin bara kumesi B(i). V,P,Q: {i mod NB}; Pf: l = i-3NB -> {F[l], T[l]}; Qf: l = i-3NB-NL -> {F[l], T[l]}."""
    NB, NL, M = C['NB'], C['NL'], C['M_WLS']; B = []
    for i in range(M):
        if i < 3 * NB: B.append((i % NB,))
        else:
            l = i - 3 * NB if i < 3 * NB + NL else i - 3 * NB - NL
            B.append((int(C['F'][l]), int(C['T'][l])))
    return B

def topo_u(topo_id, C):
    if topo_id == BASE_TOPO: return np.ones(C['NL'])
    if topo_id.startswith('n1:') and topo_id[3:] in C['LINE_IDX']:
        u = np.ones(C['NL']); u[C['LINE_IDX'].index(topo_id[3:])] = 0.0; return u
    raise SourceDefect(f'topology_id cozumlenemedi: {topo_id}')

# ---------------------------------------------------------------- veri kaplari
class Inputs:
    """Ozellik kurucuya verilebilen TEK alanlar (kart §3). Hedef, anahtar, satir kumesi ve raporlama alanlari burada YOKTUR."""
    __slots__ = INPUT_FIELDS
    def __init__(self, **kw):
        for k in INPUT_FIELDS: setattr(self, k, kw[k])
    def n(self): return len(self.J)

class Data:
    """inp: Inputs; meta: kurucuya verilmeyen her sey (hedef, anahtar, raporlama alanlari)."""
    def __init__(self, inp, meta): self.inp = inp; self.meta = meta

# ---------------------------------------------------------------- kaynaklar: gercek (SHA bagli, beyaz listeli) ve sentetik
class GroupFile:
    def __init__(self, path, allowed, alog, role, split, expect_sha, what, loader=None):
        self.path = path; self.allowed = set(allowed); self.alog = alog; self.read = set(); self.role = role; self.split = split
        self.loader = loader
        if loader is None:
            if not os.path.exists(path): raise SourceDefect(f'dosya yok: {path}')
            h = alog.hash(path)
            if expect_sha is None: raise LockMismatch(f'{what}: baglayan kilitte yok: {os.path.basename(path)}')
            if h != expect_sha: raise LockMismatch(f'{what}: SHA baglayan kilitle uyusmuyor: {os.path.basename(path)}')
    def get(self, name):
        if name not in self.allowed: raise RuntimeError(f'izin listesi disi npz uyesi istendi: {name}')
        if self.loader is not None: self.read.add(name); return self.loader(name)
        with np.load(self.path, allow_pickle=False) as z:
            if name not in z.files: raise SourceDefect(f'{self.path}: eksik uye {name}')
            a = z[name]
        self.read.add(name); return a
    def close(self):
        if self.loader is None: self.alog.add(self.path, self.role, self.split, self.read)

class RealSource:
    synthetic = False
    def __init__(self, repo, system, lay, alog, C, train_groups):
        self.repo = repo; self.system = system; self.lay = lay; self.alog = alog; self.C = C; self.train = set(train_groups)
        R = lambda p: os.path.join(repo, p)
        self.sa_files = self._lock(R(lay['sa_lock']), 'static_a_files'); self.sb_files = self._lock(R(lay['sb_lock']), 'static_b_files')
        self.z1c_files = self._lock(R(lay['z1c_lock']), 'files'); self.z1b_files = self._lock(R(lay['z1b_lock']), 'files')
        self.recB = REC_B39 if system == 'ieee39' else REC_B
    def _lock(self, path, key):
        if not os.path.exists(path): raise LockMismatch(f'kilit yok: {path}')
        self.alog.add(path, 'lock')
        with open(path, encoding='utf-8') as f: d = json.load(f)
        if not isinstance(d, dict) or not isinstance(d.get(key), dict): raise LockMismatch(f'kilitte {key} yok: {path}')
        return d[key]
    def _chk(self, gid):
        if gid not in self.train: raise RuntimeError(f'egitim disi grup dosyasi acilamaz: {gid}')
    def open_record(self, stage, gid):
        self._chk(gid)
        d = self.lay['sa' if stage == 'a' else 'sb']; fn = f'records_g{gid}.npz'
        sha = (self.sa_files if stage == 'a' else self.sb_files).get(fn)
        return GroupFile(os.path.join(self.repo, d, fn), REC_A if stage == 'a' else self.recB, self.alog, 'stat', 'train', sha, f'S-{stage} {fn}')
    def open_loc(self, stage, gid):
        self._chk(gid)
        fn = f'labels_loc_s{stage}_g{gid}.npz'
        return GroupFile(os.path.join(self.repo, self.lay['loc'], fn), LOC_ALLOWED, self.alog, 'stat', 'train', self.z1c_files.get(fn), f'loc {fn}')
    def read_json_bound(self, rel, role, files, key):
        p = os.path.join(self.repo, rel)
        if not os.path.exists(p): raise SourceDefect(f'dosya yok: {p}')
        h = self.alog.add(p, role)
        if files.get(key) is None: raise LockMismatch(f'{rel}: baglayan kilitte yok')
        if h != files[key]: raise LockMismatch(f'{rel}: SHA baglayan kilitle uyusmuyor')
        with open(p, encoding='utf-8') as f: return json.load(f)
    def constants(self):
        rel = os.path.join(self.lay['sb'], 'constants.json')
        return self.read_json_bound(rel, 'structural-check', self.sb_files, 'constants.json')
    def strata_report(self):
        return self.read_json_bound(os.path.join(self.lay['strata'], 'report.json'), 'structural-check', self.z1b_files, 'report.json')
    def schema(self):
        p = os.path.join(self.repo, self.lay['schema']); self.alog.add(p, 'schema')
        with open(p, encoding='utf-8') as f: return json.load(f)

# ---------------------------------------------------------------- sentetik veri (kod sinamasi; hicbir veri dosyasi acilmaz)
def synth_data(system, C, ng_per_band=4, seed=7, big=1.0):
    """Gercek kayit/etiket dosyalarinin uye bicimini taklit eden sentetik gruplar. Ag yapisi constants.json'dan (yalniz yapi). Dondurur SynthSource."""
    rng = np.random.default_rng(seed); NB, NL, M, NC, N_ST, REF = C['NB'], C['NL'], C['M_WLS'], C['NC'], C['N_ST'], C['REF']
    hxf = HXF[system]; SIG = C['SIG']; virt = C['virtual']; ZI = C['ZI']
    train = sorted(g for g, s in C['group_splits'].items() if s == 'train'); bands = sorted(set(C['group_band'][g] for g in train))
    groups = sorted(g for b in bands for g in [x for x in train if C['group_band'][x] == b][:ng_per_band])
    wls_ok = np.array([i for i in range(M) if not virt[i]])
    files = {}; allrtus = sorted(set(C['RTU'].tolist()))
    def make(stage, gid):
        ops = [(f'g{gid}_d0', BASE_TOPO), (f'g{gid}_d1', BASE_TOPO), (f'g{gid}_d0_drift0', BASE_TOPO), (f'g{gid}_d1_loadstep0', BASE_TOPO),
               (f'g{gid}_d0_n10', 'n1:' + C['LINE_IDX'][(gid * 3) % NL])]
        fams = FAM_A if stage == 'a' else FAM_B
        rows = [(op, tp, k, fam) for (op, tp) in ops for k in range(4) for fam in fams]
        n = len(rows); rid = []; topo = []; fam_l = []
        for (op, tp, k, fam) in rows:
            rid.append(f'a:{op}:{k}' if stage == 'a' else f'b:{op}:{k}:{fam}'); topo.append(tp); fam_l.append(fam)
        rec = {}
        rec['record_id'] = np.array(rid); rec['group_id'] = np.full(n, gid, np.int64); rec['split'] = np.array(['train'] * n)
        rec['attack_family'] = np.array(fam_l); rec['c_A'] = np.array([FAM_CA[f] for f in fam_l], np.int64); rec['topology_id'] = np.array(topo)
        se = np.full(n, 'ok', dtype='<U12'); r_ = rng.random(n); se[r_ < 0.03] = 'nonconv'; se[(r_ >= 0.03) & (r_ < 0.04)] = 'unobservable'
        rec['se_code'] = se
        xh = np.empty((n, N_ST)); xh[:, :NB - 1] = rng.normal(0, 0.08, (n, NB - 1)); xh[:, NB - 1:] = 1.0 + 0.02 * rng.normal(size=(n, NB))
        for i in range(n):                                       # kanonik x_hat sinamasi: bazi satirlarda isaret cevirme / 2pi
            if rng.random() < 0.1:
                b = int(rng.integers(0, NB - 1)); xh[i, NB - 1 + (b if b < REF else b + 1)] *= -1; xh[i, b] += np.pi
            if rng.random() < 0.05: xh[i, int(rng.integers(0, NB - 1))] += 2 * np.pi
        rec['x_hat'] = xh
        H = np.empty((n, M))
        for i in range(n): H[i] = hxf(xh[i], topo_u(topo[i], C), C)[:M]
        e = rng.normal(0, 1, (n, NC)) * SIG[None, :]; e[:, ZI] = 0.0
        tgt = np.zeros((n, NB), bool); mask = np.ones((n, NC), bool)
        tel_extra = np.zeros((n, NC))
        feas = np.ones(n, np.int64); stealth = np.zeros(n, np.int64); tmag = np.full(n, np.nan); dosr = np.full(n, np.nan); rtul = np.array(['[]'] * n, dtype='<U16')
        for i, fam in enumerate(fam_l):
            if fam in ATTACK_FAMS or fam == 'C1':
                nb_ = int(rng.integers(1, 4)); tb = rng.choice(C['NONREF'], nb_, replace=False)
                ch = np.array([c for c in range(NC) if C['RTU'][c] in tb and C['ATTACKABLE'][c]], int)
                mg = float(np.exp(rng.normal(2.0, 1.0)))
                if fam in ATTACK_FAMS: tmag[i] = mg
                e[i, ch] += mg * SIG[ch] * rng.choice([-1, 1], len(ch))
                if fam != 'C1' and rng.random() > 0.05: tgt[i, tb] = True
            if fam in ('D1', 'D3'):
                p = 0.1 if fam == 'D3' else float(rng.choice([0.05, 0.1, 0.2, 0.3])); dosr[i] = p
                drop = rng.random(NC) < p; drop[ZI] = False; mask[i, drop] = False
            if fam == 'D2':
                k_ = int(rng.choice([2, 4] if system == 'ieee39' else [1, 2])); lost = sorted(int(x) for x in rng.choice(allrtus, k_, replace=False)); rtul[i] = json.dumps(lost)
                for c in range(NC):
                    if C['RTU'][c] in lost and c not in ZI: mask[i, c] = False
            if stage == 'b':
                if rng.random() < 0.05: feas[i] = 0
                stealth[i] = int(rng.integers(-1, 2))
        z = np.zeros((n, NC)); z[:, :M] = H + e[:, :M]; z[:, M:] = rng.normal(0.5, 0.1, (n, NC - M)) + e[:, M:]
        z[:, ZI] = 0.0
        r = z[:, :M] - H
        rN = np.where(virt[None, :], 0.0, r / SIG[None, :M] * 0.8 + 0.05 * rng.normal(size=(n, M)))
        avail = mask[:, :M]
        J = np.where(avail & ~virt[None, :], (r / SIG[None, :M]) ** 2, 0.0).sum(1)
        z[~mask] = np.nan; r[~avail] = np.nan; rN[~avail] = np.nan
        rec.update(z=z, sigma=np.tile(SIG, (n, 1)), mask_avail=mask, r=r, r_N=rN, J=J, iters=rng.integers(3, 7, n).astype(np.int64))
        if stage == 'b':
            rec.update(feasible=feas, stealth_pass=stealth, target_magnitude=tmag, dos_rate=dosr, rtu_lost=rtul)
            if system == 'ieee39': rec['stealth_pass_cal'] = rng.integers(-1, 2, n).astype(np.int64)
        # etiket dosyasi: satir kumesi = feasible ok & se ok
        rs = (se == 'ok') & (feas == 1)
        bld = np.array([f != 'C1' for f in fam_l]); tgt[~np.array([f in ATTACK_FAMS for f in fam_l])] = False
        loc = dict(record_id=rec['record_id'][rs], y_target=tgt[rs], bus_label_defined=bld[rs])
        return rec, loc
    class SS:
        synthetic = True
        pass
    ss = SS(); ss.groups = groups; cache = {}
    def _get(stage, gid):
        if (stage, gid) not in cache: cache[(stage, gid)] = make(stage, gid)
        return cache[(stage, gid)]
    class SF:
        def __init__(self, d): self.d = d; self.read = set()
        def get(self, name): self.read.add(name); return self.d[name]
        def close(self): pass
    ss.open_record = lambda stage, gid: SF(_get(stage, gid)[0]); ss.open_loc = lambda stage, gid: SF(_get(stage, gid)[1])
    return ss

# ---------------------------------------------------------------- satir kumesi, kontroller, veri yukleme
def parse_groups(spec, C):
    train = sorted(g for g, s in C['group_splits'].items() if s == 'train')
    if spec is None: raise ArgErr('--groups verilmedi (all ya da egitim grup listesi gerekli)')
    if str(spec).strip() == 'all': return train, True
    try: ids = [int(x) for x in str(spec).split(',') if x.strip() != '']
    except ValueError: raise ArgErr(f'gecersiz --groups: {spec}')
    if not ids: raise ArgErr('--groups bos')
    bad = [g for g in ids if g not in set(train)]
    if bad: raise ArgErr(f'egitim disi ya da bilinmeyen grup verildi: {bad}')
    return sorted(set(ids)), False

def k6_of(record_ids, topo):
    ev = np.empty(len(record_ids), dtype='<U8')
    for i, rid in enumerate(record_ids):
        op = _EG.op_id_of(rid)
        if _K6_NONE.match(op): ev[i] = 'none'
        else:
            m = _K6_EV.match(op)
            if not m: raise SourceDefect(f'K6: op_id bicimi taninmadi: {op}')
            ev[i] = m.group(3)
    isn1 = (ev == 'n1'); nb = (topo != BASE_TOPO)
    if not np.array_equal(isn1, nb): raise SourceDefect('K6 on kosulu ihlali: n1 <=> topology_id != base')
    return ev

def check_expected_counts(system, n_sa, n_sb, n_t2, excl_sb):
    E = EXPECT[system]; bad = []
    for nm, got, exp in (('S-a satir', n_sa, E['sa']), ('S-b satir', n_sb, E['sb']), ('T2 satir', n_t2, E['t2']), ('S-b dislanan', excl_sb, E['excl_sb'])):
        if got != exp: bad.append(f'{nm}: {got} != {exp}')
    if bad: raise SourceDefect('beklenen egitim satir sayilari tutmuyor: ' + '; '.join(bad))

def load_data(src, C, groups, system, full, B):
    NB, REF = C['NB'], C['REF']; chunks = {'a': [], 'b': []}; excl = {'a': {}, 'b': {}}; hv = ('ieee39' == system)
    for st in ('a', 'b'):
        for gid in groups:
            f = src.open_record(st, gid); lf = None
            try:
                rid = f.get('record_id'); sp = f.get('split'); gcol = f.get('group_id'); se = f.get('se_code'); cA = f.get('c_A'); fam = f.get('attack_family')
                n = len(rid)
                if not np.all(sp == 'train') or C['group_splits'][gid] != 'train': raise SourceDefect(f'g{gid}: split egitim degil')
                if not np.all(gcol == gid): raise SourceDefect(f'g{gid}: group_id sutunu dosya grubuyla eslesmiyor')
                if st == 'b': feas = f.get('feasible'); rs = (feas == 1) & (se == 'ok')
                else: feas = np.ones(n, np.int64); rs = (se == 'ok')
                # satir -> grup esitligi (kart §4.2)
                rsel = rid[rs]
                for x in rid:
                    if _EG.group_of_record(x) != gid: raise SourceDefect(f'g{gid}: record_id -> group_id esitligi bozuk ({x})')
                for i in np.where(~rs)[0]:
                    fam_i = str(fam[i]); key = ('se_code:' + str(se[i])) if se[i] != 'ok' else 'feasible=0'
                    d = excl[st].setdefault(fam_i, {}); d[key] = d.get(key, 0) + 1
                fams_ = np.array([str(x) for x in fam[rs]]); cAr = cA[rs]
                ok_f = FAM_A if st == 'a' else FAM_B
                if not all(x in ok_f for x in set(fams_.tolist())): raise SourceDefect(f'g{gid}: bilinmeyen attack_family')
                if not np.isin(cAr, (0, 1)).all(): raise SourceDefect(f'g{gid}: satir kumesinde c_A {{0,1}} disinda')
                if not np.array_equal(cAr, np.array([FAM_CA[x] for x in fams_], np.int64)): raise SourceDefect(f'g{gid}: c_A aile beklentisine esit degil (Z1C §3)')
                d = dict(record_id=rsel, group_id=gcol[rs], attack_family=fams_, c_A=cAr.astype(np.int64))
                for k in INPUT_FIELDS: d[k] = f.get(k)[rs]
                if st == 'b':
                    d['stealth_pass'] = f.get('stealth_pass')[rs].astype(np.int64)
                    d['stealth_pass_cal'] = f.get('stealth_pass_cal')[rs].astype(np.int64) if hv else np.full(rs.sum(), -2, np.int64)
                    d['target_magnitude'] = f.get('target_magnitude')[rs].astype(np.float64); d['dos_rate'] = f.get('dos_rate')[rs].astype(np.float64)
                    d['rtu_lost'] = f.get('rtu_lost')[rs]; d['feasible'] = feas[rs].astype(np.int64)
                else:
                    m_ = int(rs.sum())
                    d.update(stealth_pass=np.full(m_, -2, np.int64), stealth_pass_cal=np.full(m_, -2, np.int64), target_magnitude=np.full(m_, np.nan),
                             dos_rate=np.full(m_, np.nan), rtu_lost=np.array(['[]'] * m_), feasible=np.ones(m_, np.int64))
                lf = src.open_loc(st, gid)
                lrid = lf.get('record_id'); yt = lf.get('y_target'); bld = lf.get('bus_label_defined')
                if not np.array_equal(np.asarray(lrid).astype(str), np.asarray(rsel).astype(str)): raise SourceDefect(f'g{gid} S-{st}: yerellestirme record_id satir kumesiyle esit degil')
                yt = np.asarray(yt, bool); bld = np.asarray(bld, bool)
                if yt.shape != (len(rsel), NB) or bld.shape != (len(rsel),): raise SourceDefect(f'g{gid} S-{st}: etiket bicimi beklenenle uyusmuyor')
                if yt[:, REF].any(): raise SourceDefect(f'g{gid} S-{st}: y_target REF iceriyor')
                exp_bld = np.array([x != 'C1' for x in fams_]); atk = np.isin(fams_, ATTACK_FAMS)
                if not np.array_equal(bld, exp_bld): raise SourceDefect(f'g{gid} S-{st}: bus_label_defined aile kuralina uymuyor (Z1C §3)')
                if yt[~atk].any(): raise SourceDefect(f'g{gid} S-{st}: saldiri disi satirda y_target dolu')
                d['y_target'] = yt; d['bus_label_defined'] = bld; d['stage'] = np.full(len(rsel), st)
                chunks[st].append(d)
            finally:
                f.close()
                if lf is not None: lf.close()
        log(f'S-{st}: {sum(len(d["record_id"]) for d in chunks[st])} satir yuklendi', B)
    cat = lambda k: np.concatenate([d[k] for st in ('a', 'b') for d in chunks[st]])
    keys = list(chunks['a'][0].keys())
    A = {k: cat(k) for k in keys}                                  # satir sirasi: S-a sonra S-b, artan group_id, grup ici kayit sirasi (§4.2)
    n_sa = sum(len(d['record_id']) for d in chunks['a']); n_sb = sum(len(d['record_id']) for d in chunks['b'])
    n_t2 = int(A['bus_label_defined'].sum()); excl_sb = int(sum(sum(v.values()) for v in excl['b'].values()))
    if full: check_expected_counts(system, n_sa, n_sb, n_t2, excl_sb)
    topo = np.array([str(x) for x in A['topology_id']]); A['topology_id'] = topo
    A['k6_event'] = k6_of(A['record_id'], topo)
    A['band'] = np.array([C['group_band'][int(g)] for g in A['group_id']], np.int64)
    inp = Inputs(**{k: A[k] for k in INPUT_FIELDS})
    meta = {k: v for k, v in A.items() if k not in INPUT_FIELDS}
    counts = dict(n_sa=n_sa, n_sb=n_sb, n_t2=n_t2, excluded=excl, n_excluded_sb=excl_sb)
    return Data(inp, meta), counts

# ---------------------------------------------------------------- ozellikler (kart §3, §4.5.8)
def compute_h(x_hat, topo, C, hxf):
    n = len(topo); M = C['M_WLS']; uniq, inv = np.unique(topo, return_inverse=True); us = [topo_u(str(t), C) for t in uniq]
    H = np.empty((n, M))
    for i in range(n):
        o = hxf(x_hat[i], us[inv[i]], C)
        if len(o) < M: raise Consistency('hx cikti uzunlugu M_WLS altinda')
        H[i] = o[:M]
    return H

def build_views(inp, C, system):
    """Ozellik kurucu: YALNIZ Inputs ve ag sabitlerini alir (kart §3). Dondurur dict: X (V-full, topo_onehot haric; n x D0), Xm (V-mask), d_res, D0, top1, dof, h_maxdiff, blocks.
    Sutun duzeni (§4.5.8): V-res = [r_N(M), abs_rN(M), top1, top2, kind_max(5), logJ, iters, mask_avail(NC)]; V-full0 = V-res + z/sigma(NC) + kanonik x_hat(N_ST); V-mask = [mask_avail(NC), mask_frac]."""
    M, NC, NB, REF, N_ST = C['M_WLS'], C['NC'], C['NB'], C['REF'], C['N_ST']
    n = len(inp.J); mask = np.asarray(inp.mask_avail, bool); sig = np.asarray(inp.sigma, np.float64)
    if mask.shape != (n, NC) or np.asarray(inp.z).shape != (n, NC) or np.asarray(inp.r_N).shape != (n, M) or np.asarray(inp.r).shape != (n, M) or np.asarray(inp.x_hat).shape != (n, N_ST):
        raise SourceDefect('girdi dizi bicimleri beklenenle uyusmuyor')
    avail = mask[:, :M]
    dof = avail.sum(1).astype(np.int64) - N_ST
    if (dof <= 0).any(): raise SourceDefect(f'dof <= 0 olan satir bulundu ({int((dof <= 0).sum())})')
    xh = np.asarray(inp.x_hat, np.float64); topo = np.asarray(inp.topology_id)
    H = compute_h(xh, topo, C, HXF[system])
    z = np.asarray(inp.z, np.float64); r = np.asarray(inp.r, np.float64)
    # h(x_hat) = z - r siniri (kullanilabilir WLS kanallari; |fark| <= 1e-8)
    diff = np.where(avail, np.abs(H - (z[:, :M] - r)), 0.0)
    if not np.isfinite(diff).all(): raise Consistency('h(x_hat) = z - r sinamasi: kullanilabilir WLS kanalinda sonlu olmayan z ya da r')
    hmax = float(diff.max())
    if hmax > 1e-8: raise Consistency(f'h(x_hat) = z - r sinamasi basarisiz (max |fark| = {hmax:.3e} > 1e-8)')
    # eksik kanal kurali (M1 §1.5): z_i := h_i(x_hat); r_i := 0; r_N,i := 0; telemetri z/sigma := 0
    zz = z.copy(); zz[:, :M] = np.where(avail, z[:, :M], H)
    zs = zz / sig
    tel_missing = ~mask[:, M:]
    zs[:, M:] = np.where(tel_missing, np.nan, zs[:, M:])         # kok karari: eksik telemetri z/sigma NaN kalir; olcekleyici NaN-duyarli, donusumden SONRA NaN -> 0
    rN = np.where(avail, np.asarray(inp.r_N, np.float64), 0.0); rN[:, C['virtual']] = 0.0
    absr = np.abs(rN)
    part = np.partition(absr, M - 2, axis=1); top2 = part[:, M - 2]; top1 = part[:, M - 1]
    kmax = np.stack([absr[:, ix].max(1) for ix in C['KIND_IDX']], 1)
    J = np.asarray(inp.J, np.float64); logJ = np.log1p(J); iters = np.asarray(inp.iters, np.float64)
    maskf = mask.astype(np.float64); mask_frac = mask.mean(1)
    xc, _, _ = _EG.canon_xhat(xh, NB, REF)
    K = kmax.shape[1]
    blocks = [('r_N', M, ['r_N', 'mask_avail']), ('abs_rN', M, ['r_N', 'mask_avail']), ('top1', 1, ['r_N', 'mask_avail']), ('top2', 1, ['r_N', 'mask_avail']),
              ('kind_max_k', K, ['r_N', 'mask_avail']), ('logJ', 1, ['J']), ('iters', 1, ['iters']), ('mask_avail', NC, ['mask_avail']),
              ('z_over_sigma', NC, ['z', 'sigma', 'mask_avail', 'x_hat', 'topology_id']), ('x_hat_canon', N_ST, ['x_hat'])]
    parts = [rN, absr, top1[:, None], top2[:, None], kmax, logJ[:, None], iters[:, None], maskf]
    d_res = sum(p.shape[1] for p in parts)
    parts += [zs, xc]
    X = np.concatenate(parts, axis=1)
    Xm = np.concatenate([maskf, mask_frac[:, None]], 1)
    t0c, t1c = d_res + M, d_res + NC                            # z/sigma telemetri sutunlari: NaN YALNIZ mask_avail = 0 konumlarinda serbest
    tel = X[:, t0c:t1c]
    if np.isinf(X).any() or np.isinf(Xm).any() or not np.isfinite(Xm).all() or not np.isfinite(X[:, :t0c]).all() or not np.isfinite(X[:, t1c:]).all() or not np.array_equal(np.isnan(tel), tel_missing):
        raise SourceDefect('eksik kanal kuralindan sonra beklenmeyen NaN/inf kaldi (telemetri maske disi)')
    return dict(X=X, Xm=Xm, d_res=d_res, D0=X.shape[1], top1=top1, dof=dof, h_maxdiff=hmax, blocks=blocks,
                blocks_mask=[('mask_avail', NC, ['mask_avail']), ('mask_frac', 1, ['mask_avail'])], abs_cols=(M, 2 * M))

def topo_block(topo_tr, topo_te):
    """topo_onehot: sozluk yalniz egitim satirlarindan (sorted tam deger); gorulmeyen deger tum-sifir (§3)."""
    vocab = np.unique(topo_tr)                        # siralanmis
    def enc(t):
        out = np.zeros((len(t), len(vocab)))
        if len(vocab):
            ci = np.searchsorted(vocab, t); okc = ci < len(vocab); ci2 = np.where(okc, ci, 0); ok2 = okc & (vocab[ci2] == t)
            out[np.where(ok2)[0], ci2[ok2]] = 1.0
        return out
    return enc(topo_tr), enc(topo_te), vocab

def nan_scale(A, Bm):
    """NaN-duyarli StandardScaler esdegeri: ortalama/std (ddof=0) yalniz sonlu degerlerle, A (egitim) uzerinde; A ve Bm ayni donusumle olceklenir; donusumden SONRA NaN -> 0.
    std < 10*eps (sklearn _handle_zeros_in_scale) ise std=1; tamamen NaN sutunda ortalama 0, std 1. A, Bm yerinde degistirilir."""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        mean = np.nanmean(A, axis=0); std = np.nanstd(A, axis=0)
    mean = np.where(np.isfinite(mean), mean, 0.0); std = np.where(np.isfinite(std), std, 1.0); std = np.where(std < 10 * np.finfo(np.float64).eps, 1.0, std)
    for X in (A, Bm):
        X -= mean; X /= std; X[np.isnan(X)] = 0.0
    return A, Bm

def design(V, topo, view, tr, te):
    """(Xtr, Xte): gorunum matrisi + (V-full icin) fold'a ozgu topo_onehot; StandardScaler (ddof=0) yalniz tr uzerinde uydurulur."""
    if view == 'V-mask': A, Bm = V['Xm'][tr], V['Xm'][te]
    elif view == 'V-res': A, Bm = V['X'][tr, :V['d_res']], V['X'][te, :V['d_res']]
    elif view in ('V-full-topo', 'V-full'):
        A, Bm = V['X'][tr], V['X'][te]
        if view == 'V-full':
            ta, tb, _ = topo_block(topo[tr], topo[te]); A = np.concatenate([A, ta], 1); Bm = np.concatenate([Bm, tb], 1)
    else: raise RuntimeError(view)
    return nan_scale(np.ascontiguousarray(A, np.float64), np.ascontiguousarray(Bm, np.float64))

# ---------------------------------------------------------------- katlar
def make_folds(grp, band):
    n = len(grp)
    outer = [(np.sort(a), np.sort(b)) for a, b in StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=SEED_OUTER).split(np.zeros(n), band, grp)]
    inner = []
    for tr, te in outer:
        inner.append([(np.sort(a), np.sort(b)) for a, b in StratifiedGroupKFold(n_splits=N_INNER, shuffle=True, random_state=SEED_INNER).split(np.zeros(len(tr)), band[tr], grp[tr])])
    fold_of = np.full(n, -1, np.int64)
    for k, (tr, te) in enumerate(outer): fold_of[te] = k
    return outer, inner, fold_of

def check_folds(outer, inner, grp, n):
    seen = np.zeros(n, int)
    for k, (tr, te) in enumerate(outer):
        if set(grp[tr].tolist()) & set(grp[te].tolist()): raise Consistency(f'dis kat {k}: egitim ve test gruplari ayrik degil')
        if len(tr) + len(te) != n: raise Consistency('dis kat bolumu satir toplami tutmuyor')
        seen[te] += 1
        for j, (a, b) in enumerate(inner[k]):
            if set(grp[tr[a]].tolist()) & set(grp[tr[b]].tolist()): raise Consistency(f'ic kat {k}/{j}: gruplar ayrik degil')
    if not (seen == 1).all(): raise Consistency('her satir tam bir dis test katinda olmali')

# ---------------------------------------------------------------- metrikler, bootstrap
class AucPrep:
    """Agirlikli (grup bootstrap) ROC-AUC ve AP: skorlar bir kez siralanir, agirlik her ornekleme icin bincount ile islenir (esitlikler gruplanir; sklearn ile ayni tanim)."""
    def __init__(self, s, y, g):
        s = np.asarray(s, np.float64); o = np.argsort(s, kind='stable'); ss = s[o]
        self.y = np.asarray(y, np.float64)[o]; self.g = np.asarray(g)[o]
        new = np.r_[True, ss[1:] != ss[:-1]]; self.inv = np.cumsum(new) - 1; self.ng = int(self.inv[-1]) + 1 if len(ss) else 0
    def _pn(self, wg):
        w = wg[self.g]
        P = np.bincount(self.inv, weights=w * self.y, minlength=self.ng); N = np.bincount(self.inv, weights=w * (1.0 - self.y), minlength=self.ng); return P, N
    def auc(self, wg):
        P, N = self._pn(wg); Pt, Nt = P.sum(), N.sum()
        if Pt <= 0 or Nt <= 0: return np.nan
        cumN = np.cumsum(N) - N
        return float((P * (cumN + 0.5 * N)).sum() / (Pt * Nt))
    def ap(self, wg):
        P, N = self._pn(wg); Pt = P.sum()
        if Pt <= 0 or N.sum() <= 0: return np.nan
        Pd, Nd = P[::-1], N[::-1]; ctp = np.cumsum(Pd); cfp = np.cumsum(Nd); den = ctp + cfp
        prec = np.divide(ctp, den, out=np.zeros_like(ctp), where=den > 0)
        return float((Pd / Pt * prec).sum())

class Boot:
    def __init__(self, G, nres=N_BOOT, seed=SEED_BOOT):
        rng = np.random.default_rng(seed); self.W = np.empty((nres, G)); self.G = G; self.nres = nres
        for b in range(nres): self.W[b] = np.bincount(rng.integers(0, G, size=G), minlength=G)
    def ratio(self, num_g, den_g):
        num = self.W @ num_g; den = self.W @ den_g
        return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)
    def auc(self, prep): return np.array([prep.auc(self.W[b]) for b in range(self.nres)])
    def ap(self, prep): return np.array([prep.ap(self.W[b]) for b in range(self.nres)])

def ci_of(v):
    v = np.asarray(v, np.float64); f = v[np.isfinite(v)]
    if f.size == 0: return dict(ci95=None, n_boot_undefined=int(len(v)))
    lo, hi = np.percentile(f, [2.5, 97.5]); return dict(ci95=[float(lo), float(hi)], n_boot_undefined=int(len(v) - f.size))

def mdict(points, boots):
    """points: skor kumesi (tohum) basina nokta degerleri; boots: ayni sayida (nres,) dizisi. Tohum yoksa tek eleman."""
    pts = [float(x) if x is not None and np.isfinite(x) else np.nan for x in points]
    d = dict(value=float(np.nanmean(pts)) if np.isfinite(pts).any() else None)
    if len(pts) > 1:
        d.update(min=float(np.nanmin(pts)), max=float(np.nanmax(pts)), per_seed=pts)
    if boots is not None and len(boots): d.update(ci_of(np.mean(np.stack(boots, 0), 0)))
    return d

def qthr(s_clean): return float(np.quantile(s_clean, Q_THR, method='higher'))

# ---------------------------------------------------------------- model uydurma
def fit_lr(X, y, C):
    clf = LogisticRegression(C=C, **LR_KW)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); clf.fit(X, y)
    conv = not any(issubclass(x.category, ConvergenceWarning) for x in w)
    return clf, conv, int(np.max(clf.n_iter_))

def sw_balanced(y):
    n = len(y); n1 = int((y == 1).sum()); n0 = n - n1
    if n1 == 0 or n0 == 0: raise Consistency('egitim satirlarinda tek sinif (agirlik tanimsiz)')
    return np.where(y == 1, n / (2.0 * n1), n / (2.0 * n0))

def fit_mlp(X, y, cfg, seed):
    h, a = cfg
    clf = MLPClassifier(hidden_layer_sizes=h, alpha=a, random_state=seed, **MLP_KW)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always'); clf.fit(X, y, sample_weight=sw_balanced(y))
    conv = not any(issubclass(x.category, ConvergenceWarning) for x in w)
    return clf, conv, int(clf.n_iter_)

def mlp_logit(clf, X):
    """Cikis logiti (sigmoid oncesi): siralama predict_proba ile ayni, doygunluk esitligi yok."""
    a = X; L = len(clf.coefs_)
    for i in range(L):
        a = a @ clf.coefs_[i] + clf.intercepts_[i]
        if i < L - 1: a = np.maximum(a, 0.0)
    return a[:, 0]

class Timer:
    def __init__(self): self.t = {}; self.n = {}
    def add(self, k, dt, cnt=1): self.t[k] = self.t.get(k, 0.0) + dt; self.n[k] = self.n.get(k, 0) + cnt

# ---------------------------------------------------------------- T1 ogrenilmis kollar
def pick_best(mean_scores):
    best = 0
    for i in range(1, len(mean_scores)):
        if mean_scores[i] > mean_scores[best]: best = i          # esitlikte basit olan (ilk) kalir (§4.3)
    return best

def run_lr_arm(name, view, V, topo, cA, outer, inner, hp, TM, BG, collect_C=None):
    n = len(cA); oof = np.full(n, np.nan); thr = []; chosenC = []
    for k, (tr, te) in enumerate(outer):
        t0 = time.time(); ytr = cA[tr]; inner_oof = np.empty((len(CGRID), len(tr))); inner_auc = np.zeros((len(CGRID), N_INNER)); meta = {}
        for j, (a, b) in enumerate(inner[k]):
            Xa, Xb = design(V, topo, view, tr[a], tr[b])
            for ci, Cc in enumerate(CGRID):
                t1 = time.time(); clf, conv, it = fit_lr(Xa, ytr[a], Cc); s = clf.decision_function(Xb); TM.add(name + ':fit', time.time() - t1)
                inner_oof[ci, b] = s; inner_auc[ci, j] = roc_auc_score(ytr[b], s); meta[(ci, j)] = (conv, it)
            del Xa, Xb; BG.check(f'{name} k={k} j={j}')
        means = inner_auc.mean(1); best = pick_best(means)
        for ci, Cc in enumerate(CGRID):
            hp.write(dict(arm=name, outer_fold=k, config=dict(C=Cc), inner_auc=inner_auc[ci].tolist(), mean_inner_auc=float(means[ci]), selected=bool(ci == best),
                          converged=[bool(meta[(ci, j)][0]) for j in range(N_INNER)], n_iter=[meta[(ci, j)][1] for j in range(N_INNER)], seed=None))
        thr.append(qthr(inner_oof[best][ytr == 0])); chosenC.append(CGRID[best])
        Xtr, Xte = design(V, topo, view, tr, te); t1 = time.time(); clf, conv, it = fit_lr(Xtr, ytr, CGRID[best]); oof[te] = clf.decision_function(Xte); TM.add(name + ':fit', time.time() - t1)
        hp.write(dict(arm=name, outer_fold=k, config=dict(C=CGRID[best]), role='outer_refit', converged=bool(conv), n_iter=it, seed=None))
        del Xtr, Xte; BG.check(f'{name} k={k}'); log(f'{name} dis kat {k}: C={CGRID[best]} ({time.time() - t0:.1f}s)', BG)
    return dict(score=[oof], thr=[thr], C=chosenC)

def run_mlp_arm(name, view, V, topo, cA, outer, inner, hp, TM, BG):
    n = len(cA); oofs = {s: np.full(n, np.nan) for s in SEEDS_MODEL}; thrs = {s: [] for s in SEEDS_MODEL}; chosen = []
    for k, (tr, te) in enumerate(outer):
        t0 = time.time(); ytr = cA[tr]; inner_oof = np.empty((len(MLP_GRID), len(tr))); inner_auc = np.zeros((len(MLP_GRID), N_INNER)); meta = {}
        for j, (a, b) in enumerate(inner[k]):                                    # arama: yalniz tohum 20261110, 6 yapilandirma
            Xa, Xb = design(V, topo, view, tr[a], tr[b])
            for ci, cfg in enumerate(MLP_GRID):
                t1 = time.time(); clf, conv, it = fit_mlp(Xa, ytr[a], cfg, SEEDS_MODEL[0]); s = mlp_logit(clf, Xb); TM.add(name + ':fit', time.time() - t1)
                inner_oof[ci, b] = s; inner_auc[ci, j] = roc_auc_score(ytr[b], s); meta[(ci, j)] = (conv, it)
            del Xa, Xb; BG.check(f'{name} k={k} j={j}')
        means = inner_auc.mean(1); best = pick_best(means); chosen.append(MLP_GRID[best])
        for ci, cfg in enumerate(MLP_GRID):
            hp.write(dict(arm=name, outer_fold=k, config=dict(hidden_layer_sizes=list(cfg[0]), alpha=cfg[1]), inner_auc=inner_auc[ci].tolist(), mean_inner_auc=float(means[ci]),
                          selected=bool(ci == best), converged=[bool(meta[(ci, j)][0]) for j in range(N_INNER)], n_iter=[meta[(ci, j)][1] for j in range(N_INNER)], seed=SEEDS_MODEL[0]))
        thrs[SEEDS_MODEL[0]].append(qthr(inner_oof[best][ytr == 0]))               # 20261110: arama kosusu kullanilir (§4.5.5)
        for s in SEEDS_MODEL[1:]:                                                  # diger tohumlar: secilen yapilandirma ic katlarda o tohumla yeniden
            ioof = np.empty(len(tr))
            for j, (a, b) in enumerate(inner[k]):
                Xa, Xb = design(V, topo, view, tr[a], tr[b]); t1 = time.time(); clf, conv, it = fit_mlp(Xa, ytr[a], MLP_GRID[best], s); ioof[b] = mlp_logit(clf, Xb); TM.add(name + ':fit', time.time() - t1)
                del Xa, Xb; BG.check(f'{name} k={k} s={s} j={j}')
            thrs[s].append(qthr(ioof[ytr == 0]))
        Xtr, Xte = design(V, topo, view, tr, te)
        for s in SEEDS_MODEL:
            t1 = time.time(); clf, conv, it = fit_mlp(Xtr, ytr, MLP_GRID[best], s); oofs[s][te] = mlp_logit(clf, Xte); TM.add(name + ':fit', time.time() - t1)
            hp.write(dict(arm=name, outer_fold=k, config=dict(hidden_layer_sizes=list(MLP_GRID[best][0]), alpha=MLP_GRID[best][1]), role='outer_refit', converged=bool(conv), n_iter=it, seed=s))
            BG.check(f'{name} k={k} s={s}')
        del Xtr, Xte; BG.check(f'{name} k={k}'); log(f'{name} dis kat {k}: {MLP_GRID[best]} ({time.time() - t0:.1f}s)', BG)
    return dict(score=[oofs[s] for s in SEEDS_MODEL], thr=[thrs[s] for s in SEEDS_MODEL], cfg=chosen, seeds=SEEDS_MODEL)

def run_shuf_arm(V, topo, cA, outer, grp, Cs, TM, BG):
    """K-SHUF (§4.5.7): her dis katta M-LR-full icin secilmis C, ic arama yok; etiketler egitim gruplari icinde karistirilir; AUC gercek c_A'ya gore."""
    rng = np.random.default_rng(SEED_SHUF); n = len(cA); oof = np.full(n, np.nan); gkeys = np.unique(grp)
    for k, (tr, te) in enumerate(outer):
        ys = cA.copy(); trg = set(grp[tr].tolist())
        for g in gkeys:
            if g not in trg: continue
            rows = np.where(grp == g)[0]; ys[rows] = cA[rows][rng.permutation(len(rows))]
        Xtr, Xte = design(V, topo, 'V-full', tr, te); t1 = time.time(); clf, conv, it = fit_lr(Xtr, ys[tr], Cs[k]); oof[te] = clf.decision_function(Xte); TM.add('K-SHUF:fit', time.time() - t1)
        del Xtr, Xte; BG.check(f'K-SHUF k={k}')
    return dict(score=[oof], thr=[None], C=Cs)

# ---------------------------------------------------------------- T2
def run_llr_arm(V, topo, T2idx, Y2, A2, outer, inner, fold_of, hp, TM, BG):
    """L-LR: bara basina L2 LR, ortak C (6 yapilandirma); secim ic katlarda saldiri kumesinde bara basina AUC'nin makro ortalamasi (§4.3)."""
    n2 = len(T2idx); B = Y2.shape[1]; S = np.full((n2, B), np.nan); chosen = []; pos_in = -np.ones(len(fold_of), np.int64); pos_in[T2idx] = np.arange(n2)
    n_const = 0; fold2 = fold_of[T2idx]; const_buses = []
    inner_id = None; nconst_in_all = []; nonconv_search_tot = 0; nonconv_outer_tot = 0
    for k, (tr, te) in enumerate(outer):
        t0 = time.time(); inner_id = -np.ones(len(fold_of), np.int64)
        for j, (a, b) in enumerate(inner[k]): inner_id[tr[b]] = j
        tr2 = np.intersect1d(tr, T2idx); te2 = np.intersect1d(te, T2idx)
        macro = np.full((len(CGRID), N_INNER), np.nan); ndef = np.zeros((len(CGRID), N_INNER), int); nconst_inner = [0] * N_INNER; nonconv_in = np.zeros((len(CGRID), N_INNER), int)
        for j in range(N_INNER):
            a = tr2[inner_id[tr2] != j]; b = tr2[inner_id[tr2] == j]
            Xa, Xb = design(V, topo, 'V-full', a, b); Ya, Yb = Y2[pos_in[a]], Y2[pos_in[b]]; Ab = A2[pos_in[b]]
            sc_all = np.full((len(CGRID), len(b), B), np.nan)
            for bi in range(B):
                ya = Ya[:, bi].astype(int)
                if ya.min() == ya.max():                                   # tek siniflı egitim: sabit logit
                    nconst_inner[j] += 1
                    for ci in range(len(CGRID)): sc_all[ci, :, bi] = 20.0 if ya[0] == 1 else -20.0
                    continue
                for ci, Cc in enumerate(CGRID):
                    t1 = time.time(); clf, conv, it = fit_lr(Xa, ya, Cc); sc_all[ci, :, bi] = clf.decision_function(Xb); TM.add('L-LR:fit', time.time() - t1)
                    if not conv: nonconv_in[ci, j] += 1
            for ci in range(len(CGRID)):
                aucs = []
                for bi in range(B):
                    yb = Yb[Ab, bi]
                    if yb.min() == yb.max(): continue
                    aucs.append(roc_auc_score(yb, sc_all[ci][Ab, bi]))
                ndef[ci, j] = len(aucs); macro[ci, j] = float(np.mean(aucs)) if aucs else -1.0
            del Xa, Xb, sc_all; BG.check(f'L-LR k={k} j={j}')
        means = macro.mean(1); best = pick_best(means); chosen.append(CGRID[best])
        for ci, Cc in enumerate(CGRID):
            hp.write(dict(arm='L-LR', outer_fold=k, config=dict(C=Cc), inner_macro_auc=macro[ci].tolist(), mean_inner_macro_auc=float(means[ci]), n_defined_buses=ndef[ci].tolist(),
                          selected=bool(ci == best), seed=None, n_constant_bus_models=list(nconst_inner), n_nonconverged=nonconv_in[ci].tolist()))
        nconst_in_all.append(list(nconst_inner)); nonconv_search_tot += int(nonconv_in.sum())
        Xtr, Xte = design(V, topo, 'V-full', tr2, te2); Ytr = Y2[pos_in[tr2]]; pe = pos_in[te2]
        n_const_k = 0; nonconv_k = 0
        for bi in range(B):
            if bi % 5 == 4: BG.check(f'L-LR k={k} bara={bi}')
            ya = Ytr[:, bi].astype(int)
            if ya.min() == ya.max():
                S[pe, bi] = 20.0 if ya[0] == 1 else -20.0; n_const += 1; n_const_k += 1; const_buses.append((k, int(bi))); continue
            t1 = time.time(); clf, conv, it = fit_lr(Xtr, ya, CGRID[best]); S[pe, bi] = clf.decision_function(Xte); TM.add('L-LR:fit', time.time() - t1)
            if not conv: nonconv_k += 1
        nonconv_outer_tot += nonconv_k
        hp.write(dict(arm='L-LR', outer_fold=k, config=dict(C=CGRID[best]), role='outer_refit', seed=None, n_constant_bus_models=n_const_k, n_nonconverged=nonconv_k))
        del Xtr, Xte; BG.check(f'L-LR k={k}'); log(f'L-LR dis kat {k}: C={CGRID[best]} ({time.time() - t0:.1f}s)', BG)
    return dict(S=S, C=chosen, n_const_outer=n_const, const_outer=const_buses, const_inner=nconst_in_all, nonconv_search=nonconv_search_tot, nonconv_outer=nonconv_outer_tot)

def llnr_scores(absr, C, rows):
    """Bara skoru s_b = max{abs_rN_i : b in B(i)}; kanali olmayan bara 0 (§4.1). Cikti: satir x (NB-1 REF disi bara)."""
    NB = C['NB']; Bch = chan_buses(C); per = [[] for _ in range(NB)]
    for i, bs in enumerate(Bch):
        for b in bs: per[b].append(i)
    S = np.zeros((len(rows), NB))
    for b in range(NB):
        if per[b]: S[:, b] = absr[rows][:, per[b]].max(1)
    return S[:, C['NONREF']]

# ---------------------------------------------------------------- T1/T2 degerlendirme
def build_layers(meta, C):
    """T1 katman degiskenleri (§5): K1 band, K2 topoloji, K3 aile, stealth (S-b), K4 buyukluk, K5 DoS, K6 olay. Dondurur {katman: (deger_dizisi(str), uygulanabilir_maske)}."""
    n = len(meta['record_id']); L = {}
    L['K1_band'] = (meta['band'].astype(str), np.ones(n, bool))
    L['K2_topo'] = (np.where(meta['_topo'] == BASE_TOPO, 'base', 'n1'), np.ones(n, bool))
    L['K3_family'] = (meta['attack_family'].astype(str), np.ones(n, bool))
    isb = meta['stage'] == 'b'
    if C['system'] == 'ieee39':
        L['stealth_pass_cal'] = (meta['stealth_pass_cal'].astype(str), isb); L['stealth_pass_old'] = (meta['stealth_pass'].astype(str), isb)
    else: L['stealth_pass'] = (meta['stealth_pass'].astype(str), isb)
    k4 = np.isin(meta['attack_family'], K4_FAMS) & np.isfinite(meta['target_magnitude'])
    mb = np.full(n, -1, np.int64); mb[k4] = np.searchsorted(np.array(meta['_cuts']), meta['target_magnitude'][k4], side='left')
    L['K4_mag'] = (mb.astype(str), k4)
    k5 = np.full(n, '', dtype='<U16'); fam = meta['attack_family']
    d1 = fam == 'D1'; k5[d1] = np.array(['D1:p=' + format(float(x), 'g') for x in meta['dos_rate'][d1]])
    d2 = fam == 'D2'; k5[d2] = np.array(['D2:k=' + str(len(json.loads(str(x)))) for x in meta['rtu_lost'][d2]])
    L['K5_dos'] = (k5, d1 | d2)
    L['K6_event'] = (meta['k6_event'].astype(str), np.ones(n, bool))
    return L

def make_cells(L, cA, gidx, G):
    """Hucreler: (katman, deger, c_A sinifi) -> payda maskesi; grup basi payda sayilari onceden hesaplanir."""
    cells = [('overall', 'all', 0, np.ones(len(cA), bool) & (cA == 0)), ('overall', 'all', 1, cA == 1)]
    for ln, (vals, app) in L.items():
        for v in sorted(set(vals[app].tolist())):
            for c in (0, 1):
                m = app & (vals == v) & (cA == c)
                if m.any(): cells.append((ln, v, c, m))
    DEN = np.stack([np.bincount(gidx[m], minlength=G).astype(np.float64) for (_, _, _, m) in cells])
    return cells, DEN

def eval_t1(ctx, scores, thrs, with_aucs=True, is_shuf=False):
    """Bir kol: skor kumeleri listesi (tohumlar) ve her biri icin dis kat esikleri. Dondurur rapor sozlugu."""
    cA, fold_of, gidx, BT, cells, DEN, G = ctx['cA'], ctx['fold_of'], ctx['gidx'], ctx['boot'], ctx['cells'], ctx['DEN'], ctx['G']
    pts = dict(roc=[], ap=[], cap1=[], fa1=[], cap2=[], fa2=[]); bts = {k: [] for k in pts}; per_fold = []; cellp = [[] for _ in cells]; cellb = [[] for _ in cells]; thr_rep = []; thr2_rep = []
    for si, s in enumerate(scores):
        pts['roc'].append(roc_auc_score(cA, s)); pts['ap'].append(average_precision_score(cA, s))
        per_fold.append([roc_auc_score(cA[fold_of == k], s[fold_of == k]) for k in range(N_OUTER)])
        prep = AucPrep(s, cA, gidx); bts['roc'].append(BT.auc(prep)); bts['ap'].append(BT.ap(prep))
        if thrs[si] is None: continue
        thr = np.asarray(thrs[si]); thr_rep.append(thr.tolist()); d1 = s >= thr[fold_of]
        thr2 = qthr(s[cA == 0]); d2 = s >= thr2; thr2_rep.append(thr2)
        for nm, d, ti in (('1', d1, 0), ('2', d2, 1)):
            num_g = lambda m: np.bincount(gidx[m], weights=d[m].astype(np.float64), minlength=G)
            n1, n0 = (cA == 1), (cA == 0)
            pts['cap' + nm].append(float(d[n1].mean())); pts['fa' + nm].append(float(d[n0].mean()))
            bts['cap' + nm].append(BT.ratio(num_g(n1), np.bincount(gidx[n1], minlength=G).astype(float)))
            bts['fa' + nm].append(BT.ratio(num_g(n0), np.bincount(gidx[n0], minlength=G).astype(float)))
        for ci, (ln, v, c, m) in enumerate(cells):
            if ci < 2: continue
            nu = np.bincount(gidx[m], weights=d1[m].astype(np.float64), minlength=G)
            cellp[ci].append(float(d1[m].mean())); cellb[ci].append(BT.ratio(nu, DEN[ci]))
    out = dict(roc_auc=mdict(pts['roc'], bts['roc']), pr_auc=mdict(pts['ap'], bts['ap']), roc_auc_per_fold=[float(x) for x in np.mean(per_fold, 0)] if per_fold else None)
    if is_shuf: return out
    out['primary'] = dict(capture_at_fpr5=mdict(pts['cap1'], bts['cap1']), realized_oof_false_alarm=mdict(pts['fa1'], bts['fa1']), outer_fold_thresholds=thr_rep if len(thr_rep) > 1 else thr_rep[0])
    out['secondary'] = dict(capture_pooled_thr=mdict(pts['cap2'], bts['cap2']), realized_false_alarm_pooled_thr=mdict(pts['fa2'], bts['fa2']), pooled_threshold=thr2_rep if len(thr2_rep) > 1 else thr2_rep[0], label='iyimser referans (birlesik kat disi skorlarin tek esigi)')
    lay = {}
    for ci, (ln, v, c, m) in enumerate(cells):
        if ci < 2: continue
        ent = dict(n=int(m.sum()), decision_rate_primary=mdict(cellp[ci], cellb[ci]))
        lay.setdefault(ln, {}).setdefault(v, {})[f'c_A={c}'] = ent
    out['layers'] = lay
    return out

def eval_t2(ctx2, S, is_prob):
    """L-LNR / L-LR: bara basina AUC (iki kume), makro, top-k, kahin-k, Jaccard (yalniz L-LR), yanlis bara secme (yalniz L-LR)."""
    Y2, A2, fold2, gidx2, BT, G, NBb = ctx2['Y2'], ctx2['A2'], ctx2['fold2'], ctx2['gidx2'], ctx2['boot'], ctx2['G'], ctx2['Y2'].shape[1]
    out = {}
    for setname, mk in (('attack_set', A2), ('all_t2_rows', np.ones(len(A2), bool))):
        per_bus = {}; aucs = []; boots = []; nundef = 0
        for bi in range(NBb):
            y = Y2[mk, bi].astype(int); s = S[mk, bi]; bus = int(ctx2['buses'][bi])
            if y.min() == y.max(): nundef += 1; per_bus[bus] = dict(value=None, defined=False, n_pos=int(y.sum())); boots.append(np.full(BT.nres, np.nan)); aucs.append(np.nan); continue
            a = roc_auc_score(y, s); prep = AucPrep(s, y, gidx2[mk]); bb = BT.auc(prep); aucs.append(a); boots.append(bb)
            per_bus[bus] = dict(defined=True, n_pos=int(y.sum()), **mdict([a], [bb]))
        macro_pt = float(np.nanmean(aucs)) if np.isfinite(aucs).any() else None
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', RuntimeWarning); mb_ = np.nanmean(np.stack(boots, 0), 0)
        out[setname] = dict(macro_auc=dict(value=macro_pt, **ci_of(mb_)), n_undefined_buses=nundef, per_bus_auc=per_bus, n_rows=int(mk.sum()))
    # kayit duzeyi: saldiri kumesi, bos y_target'lilar cikarilir
    sel = A2 & (Y2.sum(1) > 0); n_empty = int((A2 & (Y2.sum(1) == 0)).sum()); Ys = Y2[sel]; Ss = S[sel]; g = gidx2[sel]; ns = int(sel.sum())
    order = np.argsort(-Ss, axis=1, kind='stable'); Yo = np.take_along_axis(Ys, order, 1); cs = np.cumsum(Yo, 1)
    ks = Ys.sum(1); vals = dict(top1=Yo[:, :1].any(1), top3=Yo[:, :3].any(1), oracle_k=cs[np.arange(ns), ks - 1] / ks)
    if is_prob:
        selB = Ss >= 0.0; inter = (selB & Ys).sum(1); uni = (selB | Ys).sum(1); vals['jaccard'] = inter / uni
    rec = {}
    for nm, v in vals.items():
        v = v.astype(np.float64); nu = np.bincount(g, weights=v, minlength=G); de = np.bincount(g, minlength=G).astype(np.float64)
        rec[nm] = dict(mdict([float(v.mean())], [BT.ratio(nu, de)]))
    out['record_level'] = dict(n_attack_rows_with_target=ns, n_attack_rows_empty_y_target_excluded=n_empty, **rec, label_oracle_k='kahin-k: k = gercek |y_target| (kahin etiketi)')
    if is_prob:
        neg = ~A2; fs = (S[neg] >= 0.0).any(1); g0 = gidx2[neg]; nu = np.bincount(g0, weights=fs.astype(np.float64), minlength=G); de = np.bincount(g0, minlength=G).astype(np.float64)
        out['false_bus_selection_rate'] = dict(n_rows=int(neg.sum()), **mdict([float(fs.mean())], [BT.ratio(nu, de)]))
    return out

# ---------------------------------------------------------------- R-9 degismezlik, ic sinamalar
SHUFFLE_FIELDS = ('c_A', 'y_target', 'bus_label_defined', 'record_id', 'group_id', 'feasible', 'attack_family', 'stealth_pass', 'stealth_pass_cal', 'target_magnitude', 'dos_rate', 'rtu_lost')

def prepare_views(data, C, system):
    """Tum goruntulerin ozellik matrisleri: yalniz data.inp (Inputs) ve ag sabitleri kullanilir; data.meta'ya DOKUNULMAZ. topo_onehot bloku da dahil (ornek vocab)."""
    V = build_views(data.inp, C, system); tp = np.asarray(data.inp.topology_id); a, b, vocab = topo_block(tp, tp)
    return V, a

def selftest_invariance(system, C, ng=2):
    """Kart §3 R-9: satir kumesi ve kat atamasi sabitken hedef, anahtar, satir kumesi ve raporlama alanlari karistirildiginda / sabitle degistirildiginde V-mask, V-res, V-full, V-full-topo bit esit."""
    src = synth_data(system, C, ng_per_band=ng, seed=11)
    data, _ = load_data(src, C, src.groups, system, False, None)
    base_V, base_t = prepare_views(data, C, system)
    ref = {k: (base_V[k].copy() if isinstance(base_V[k], np.ndarray) else base_V[k]) for k in ('X', 'Xm')}; ref_t = base_t.copy()
    n = len(data.inp.J); rng = np.random.default_rng(3); res = []; m0 = dict(data.meta)
    for mode in ('permute', 'constant', 'poison'):
        meta = {}
        for k, v in m0.items():
            v = np.asarray(v)
            if k in SHUFFLE_FIELDS:
                if mode == 'permute': meta[k] = v[rng.permutation(len(v))]
                elif mode == 'constant': meta[k] = np.zeros_like(v) if v.dtype.kind in 'iufb' else np.array([('x' if v.ndim == 1 else 'x')] * v.shape[0], dtype=v.dtype)
                else: meta[k] = np.full(v.shape, np.nan) if v.dtype.kind == 'f' else (np.full(v.shape, 7, v.dtype) if v.dtype.kind in 'iu' else v.copy())
            else: meta[k] = v
        d2 = Data(data.inp, meta); V2, t2 = prepare_views(d2, C, system)
        ok = (V2['X'].tobytes() == ref['X'].tobytes()) and (V2['Xm'].tobytes() == ref['Xm'].tobytes()) and (t2.tobytes() == ref_t.tobytes())
        ok_views = all(np.ascontiguousarray(V2['X'][:, :c]).tobytes() == np.ascontiguousarray(ref['X'][:, :c]).tobytes() for c in (V2['d_res'], V2['D0']))   # V-res, V-full-topo
        res.append(dict(mode=mode, bit_equal=bool(ok and ok_views)))
    # pozitif kontrol: izinli bir alan degisince matris DEGISMELI
    inp2 = Inputs(**{k: (np.array(getattr(data.inp, k), copy=True)) for k in INPUT_FIELDS}); inp2.J = inp2.J + 1.0
    V3 = build_views(inp2, C, system); pos = V3['X'].tobytes() != ref['X'].tobytes()
    res.append(dict(mode='positive_control_allowed_field_J_changed', matrix_changed=bool(pos)))
    ok = all(r.get('bit_equal', True) for r in res) and res[-1]['matrix_changed']
    return dict(pass_=bool(ok), n_rows=n, results=res, shuffled_fields=list(SHUFFLE_FIELDS))

def selftest_all(system, C):
    out = {}
    out['invariance'] = selftest_invariance(system, C)
    # agirlikli AUC/AP == sklearn (tamsayi agirlik = satir cogaltma)
    rng = np.random.default_rng(5); n = 600; s = np.round(rng.normal(size=n), 1); y = (rng.random(n) < 0.3).astype(int); g = rng.integers(0, 10, n); w = rng.integers(0, 4, 10).astype(float)
    prep = AucPrep(s, y, g); rep = np.repeat(np.arange(n), w[g].astype(int))
    a1, a2 = prep.auc(w), roc_auc_score(y[rep], s[rep]); p1, p2 = prep.ap(w), average_precision_score(y[rep], s[rep])
    out['weighted_auc_ap'] = dict(pass_=bool(abs(a1 - a2) < 1e-12 and abs(p1 - p2) < 1e-12), d_auc=abs(a1 - a2), d_ap=abs(p1 - p2))
    a3, p3 = prep.auc(np.ones(10)), prep.ap(np.ones(10))
    out['weighted_auc_ap_unit'] = dict(pass_=bool(abs(a3 - roc_auc_score(y, s)) < 1e-12 and abs(p3 - average_precision_score(y, s)) < 1e-12))
    # NaN-duyarli olcekleyici: NaN yok -> StandardScaler ile ayni; NaN var -> yalniz sonlu degerlerle, donusum sonrasi NaN -> 0
    r5 = np.random.default_rng(9); A0 = r5.normal(3, 2, (200, 6)); B0 = r5.normal(3, 2, (50, 6)); A0[:, 2] = 1.5
    sk = StandardScaler().fit(A0); An, Bn = nan_scale(A0.copy(), B0.copy())
    A1 = A0.copy(); A1[::7, 0] = np.nan; A1[:, 5] = np.nan; B1 = B0.copy(); B1[3, 1] = np.nan
    An1, Bn1 = nan_scale(A1.copy(), B1.copy()); fin = A1[:, 0][np.isfinite(A1[:, 0])]
    ok_nan = bool(np.isfinite(An1).all() and np.isfinite(Bn1).all() and abs(An1[:, 0][np.isfinite(A1[:, 0])].mean()) < 1e-12 and (An1[::7, 0] == 0).all()
                  and (An1[:, 5] == 0).all() and Bn1[3, 1] == 0.0 and abs(np.std(An1[np.isfinite(A1[:, 0]), 0]) - 1) < 1e-12)
    out['nan_scaler'] = dict(pass_=bool(np.allclose(An, sk.transform(A0), atol=1e-12) and np.allclose(Bn, sk.transform(B0), atol=1e-12) and ok_nan))
    # B-J skor: dof ve kirpma
    J = np.array([50.0, 5000.0, 1e9]); dof = np.array([55, 55, 55]); sc = np.minimum(-_chi2.logsf(J, dof), J_CLIP)
    out['bj_score'] = dict(pass_=bool(np.isfinite(sc).all() and sc[2] == J_CLIP and sc[0] < sc[1] <= J_CLIP))
    # K6 regex
    ids = np.array(['a:g0_d0:0', 'b:g3_d2_drift7:1:C3', 'b:g3_d2_loadstep0:1:C3', 'b:g3_d2_n12:1:C3']); tp = np.array(['base', 'base', 'base', 'n1:Line_3'])
    ev = k6_of(ids, tp); bad_ok = False
    try: k6_of(np.array(['a:g0_d0_foo1:0']), np.array(['base']))
    except SourceDefect: bad_ok = True
    bad2 = False
    try: k6_of(np.array(['a:g0_d0_n10:0']), np.array(['base']))
    except SourceDefect: bad2 = True
    out['k6'] = dict(pass_=bool(ev.tolist() == ['none', 'drift', 'loadstep', 'n1'] and bad_ok and bad2))
    # beklenen sayim kontrolu
    E = EXPECT[system]; ok1 = True; ok2 = False
    try: check_expected_counts(system, E['sa'], E['sb'], E['t2'], E['excl_sb'])
    except Stop: ok1 = False
    try: check_expected_counts(system, E['sa'], E['sb'] + 1, E['t2'], E['excl_sb'])
    except SourceDefect: ok2 = True
    out['expected_counts'] = dict(pass_=bool(ok1 and ok2))
    # grup dogrulama (egitim disi grup -> hata)
    val = [g for g, s_ in C['group_splits'].items() if s_ != 'train']; trn = [g for g, s_ in C['group_splits'].items() if s_ == 'train']
    r1 = r2 = r3 = False
    try: parse_groups(None, C)
    except ArgErr: r1 = True
    try: parse_groups(f'{trn[0]},{val[0]}', C)
    except ArgErr: r2 = True
    try: ok_ = parse_groups(f'{trn[0]},{trn[1]}', C)[0] == sorted([trn[0], trn[1]]); r3 = bool(ok_)
    except ArgErr: r3 = False
    out['group_validation'] = dict(pass_=bool(r1 and r2 and r3))
    # L-LNR kanal haritasi: V kanali (bara 1) -> yalniz bara 1
    NB = C['NB']; Bch = chan_buses(C); M = C['M_WLS']; ab = np.zeros((1, M)); ab[0, 1] = 5.0
    s_ = llnr_scores(ab, C, np.array([0])); pos = int(np.where(C['NONREF'] == 1)[0][0])
    out['llnr_map'] = dict(pass_=bool(s_.shape == (1, NB - 1) and s_[0, pos] == 5.0 and s_[0].sum() == 5.0 and len(Bch) == M))
    out['pass_'] = all(v.get('pass_') for v in out.values() if isinstance(v, dict))
    return out

# ---------------------------------------------------------------- ana akis
def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-d A6 taban uretici (kart: on_kayit/Z1D_TABAN_KARTI.md)')
    ap.add_argument('--system', choices=['ieee14', 'ieee39'], required=True)
    ap.add_argument('--out'); ap.add_argument('--groups'); ap.add_argument('--synthetic', action='store_true')
    ap.add_argument('--synthetic-groups-per-band', type=int, default=4)
    ap.add_argument('--selftest-invariance', action='store_true'); ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--time-budget-s', type=float, default=None); ap.add_argument('--mem-limit-gb', type=float, default=6.0)
    ap.add_argument('--repo', default=REPO)
    a = ap.parse_args(argv); system = a.system; repo = os.path.abspath(a.repo); lay = LAYOUT[system]
    BG = Budget(a.time_budget_s, a.mem_limit_gb); t_start = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())
    # kart SHA'si
    card_p = os.path.join(repo, CARD_REL)
    if not os.path.exists(card_p): raise LockMismatch(f'kart yok: {CARD_REL}')
    if file_sha(card_p) != CARD_SHA: raise LockMismatch('kart SHA beklenenle uyusmuyor')
    alog = Alog(repo); alog.add(card_p, 'card')
    synthetic = bool(a.synthetic or a.selftest or a.selftest_invariance)
    # ---- 1) argumanlar (hicbir kayit/etiket dosyasi acilmadan)
    if not (a.selftest or a.selftest_invariance):
        if not a.out: raise ArgErr('--out gerekli')
        if os.path.exists(a.out): raise ArgErr(f'--out mevcut, uretici yazmadan durdu (kart §7): {a.out}')
        if not synthetic and a.groups is None: raise ArgErr('--groups verilmedi (all ya da egitim grup listesi gerekli); hicbir dosya acilmadi')
    # constants.json: 'structural-check' (grup listesi buradan turetilir; kart §2.1)
    if not synthetic:
        # sabitler Sb kilidine bagli (kayit kaynagi olusturulmadan once egitim listesi icin)
        tmp_lock = os.path.join(repo, lay['sb_lock'])
        with open(tmp_lock, encoding='utf-8') as f: sbf = json.load(f)['static_b_files']
        cp = os.path.join(repo, lay['sb'], 'constants.json')
        if file_sha(cp) != sbf.get('constants.json'): raise LockMismatch('constants.json SHA Sb kilidiyle uyusmuyor')
        with open(cp, encoding='utf-8') as f: craw = json.load(f)
    else:
        cp = os.path.join(repo, lay['sb'], 'constants.json')
        with open(cp, encoding='utf-8') as f: craw = json.load(f)
        alog.add(cp, 'structural-check')
    C = net_constants(craw, system)
    if a.selftest or a.selftest_invariance:
        res = selftest_invariance(system, C) if a.selftest_invariance and not a.selftest else selftest_all(system, C)
        print(json.dumps(clean_json(res), indent=1, ensure_ascii=False, sort_keys=True)); return 0 if res.get('pass_') else 1
    if synthetic:
        src = synth_data(system, C, ng_per_band=a.synthetic_groups_per_band, seed=17); groups, full = src.groups, False
        if a.groups: log('--synthetic: --groups yok sayildi')
    else:
        groups, full = parse_groups(a.groups, C)
        if full and (len(groups) != N_TRAIN_GROUPS or sorted(np.bincount([C['group_band'][g] for g in groups]).tolist()) != [24, 24, 24]):
            raise SourceDefect('egitim grup sayisi 72 ya da band basina 24 degil')
        src = RealSource(repo, system, lay, alog, C, groups)
        src.alog.add(cp, 'structural-check')                       # constants.json (SHA bagli, yukarida dogrulandi)
    # sabit olmayan egitim: K4 kesim noktalari
    log(f'sistem={system} grup={len(groups)} full={full} synthetic={synthetic}', BG)
    # ---- 2) veri yukleme + kontroller (hicbir dosya yazilmaz)
    data, counts = load_data(src, C, groups, system, full, BG)
    meta = data.meta; meta['_topo'] = np.asarray(data.inp.topology_id)
    # K4 kesim noktalari
    if synthetic:
        m = meta['target_magnitude'][np.isin(meta['attack_family'], K4_FAMS) & np.isfinite(meta['target_magnitude'])]
        q1, q2 = np.quantile(m, [1 / 3, 2 / 3], method='linear'); cuts_src = 'synthetic'
    else:
        rep = src.strata_report(); q1, q2 = float.fromhex(rep['k4']['q1_hex']), float.fromhex(rep['k4']['q2_hex']); cuts_src = f"{lay['strata']}/report.json"
    meta['_cuts'] = (float(q1), float(q2))
    # sema izin listesi (R-1)
    if synthetic: schema = json.load(open(os.path.join(repo, lay['schema']), encoding='utf-8')); alog.add(os.path.join(repo, lay['schema']), 'schema')
    else: schema = src.schema()
    allow = set(schema[lay['allow_key']]); forbid = set(x for v in schema['forbid'].values() for x in v)
    if not (set(INPUT_FIELDS) <= allow) or (set(INPUT_FIELDS) & forbid): raise Consistency('ozellik kaynak alanlari sema izin listesinde degil / yasakla kesisiyor')
    # ozellikler
    t0 = time.time(); V = build_views(data.inp, C, system); t_feat = time.time() - t0
    log(f'ozellikler: V-full0 {V["X"].shape}, V-mask {V["Xm"].shape}; h(x_hat)=z-r max fark {V["h_maxdiff"]:.2e}; ({t_feat:.1f}s)', BG)
    for _k in ('z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N'): setattr(data.inp, _k, None)         # bellek: ham girdi matrisleri ozelliklerden sonra gerekmez (J, topology_id, iters kalir)
    topo = meta['_topo']; cA = meta['c_A'].astype(np.int64); n = len(cA)
    # grup anahtari (kat/bootstrap): gercek group_id; YALNIZ gelistirme alt kumesinde sahte grup = op_id
    pseudo = (not full) and (len(groups) < PSEUDO_MIN_GROUPS)
    gkey = np.array([_EG.op_id_of(r) for r in meta['record_id']]) if pseudo else meta['group_id'].astype(np.int64)
    gkeys, gidx = np.unique(gkey, return_inverse=True); G = len(gkeys)
    if full and G != N_TRAIN_GROUPS: raise Consistency('tam kosuda grup sayisi 72 olmali')
    outer, inner, fold_of = make_folds(gkey, meta['band']); check_folds(outer, inner, gkey, n)
    # veriye bagli durma kosullari (B-J esigi, T2 saldiri kumesi) --out olusturulmadan ONCE denetlenir
    dof = V['dof']; J = np.asarray(data.inp.J, np.float64)
    sBJ = np.minimum(-_chi2.logsf(J, dof), J_CLIP); thrBJ = [qthr(sBJ[tr][cA[tr] == 0]) for tr, te in outer]
    if any(t >= J_CLIP for t in thrBJ): raise Consistency('B-J: bir dis katin esigi 700.0 ya da ustu (durma kosulu)')
    t2m = meta['bus_label_defined'].astype(bool); T2idx = np.where(t2m)[0]; NBb = C['NB'] - 1
    Y2 = meta['y_target'][T2idx][:, C['NONREF']].astype(bool); A2 = np.isin(meta['attack_family'][T2idx], ATTACK_FAMS)
    if not np.array_equal(A2, cA[T2idx] == 1): raise Consistency('T2: saldiri kumesi c_A = 1 ile ayni degil')
    # ---- 3) cikti klasoru: veriye bagli durma kosullari burada biter; butce ve tek-sinif durmalari kismi cikti birakabilir
    if os.path.exists(a.out): raise ArgErr(f'--out mevcut: {a.out}')
    os.makedirs(a.out, exist_ok=False)
    def W(name, data_bytes):
        with open(os.path.join(a.out, name), 'wb') as f: f.write(data_bytes)
    with open(os.path.join(a.out, 'access_log.jsonl'), 'w', encoding='utf-8', newline='\n') as f: f.write(alog.text())
    class HP:
        def __init__(self, p): self.f = open(p, 'w', encoding='utf-8', newline='\n')
        def write(self, d): self.f.write(json.dumps(clean_json(d), ensure_ascii=False, sort_keys=True) + '\n'); self.f.flush()
        def close(self): self.f.close()
    hp = HP(os.path.join(a.out, 'hp_trials.jsonl')); TM = Timer()
    # folds.json
    gl = lambda idx: sorted(set(gkey[idx].tolist()))
    folds = dict(schema=SCHEMA, outer=dict(n_splits=N_OUTER, shuffle=True, random_state=SEED_OUTER, stratify='group_band', groups='group_id' if not pseudo else 'op_id (SAHTE GRUP: gelistirme alt kumesi)',
                 group_to_fold={str(g): int(fold_of[np.where(gkey == g)[0][0]]) for g in gkeys.tolist()},
                 per_fold=[dict(fold=k, n_groups_test=len(gl(te)), n_groups_train=len(gl(tr)), n_rows_test=int(len(te)), n_rows_train=int(len(tr)),
                                band_groups_test={str(b): len(set(gkey[te][meta['band'][te] == b].tolist())) for b in sorted(set(meta['band'].tolist()))}) for k, (tr, te) in enumerate(outer)]),
                 inner=dict(n_splits=N_INNER, shuffle=True, random_state=SEED_INNER,
                            per_outer_fold=[dict(outer_fold=k, group_to_inner_fold={str(g): j for j, (aa, bb) in enumerate(inner[k]) for g in gl(outer[k][0][bb])},
                                                 n_rows=[int(len(bb)) for aa, bb in inner[k]]) for k in range(N_OUTER)]))
    W('folds.json', jbytes(folds))
    # ---- 4) T1 dogrudan kollar
    L = build_layers(meta, C)
    cells, DEN = make_cells(L, cA, gidx, G); BT = Boot(G)
    ctx = dict(cA=cA, fold_of=fold_of, gidx=gidx, boot=BT, cells=cells, DEN=DEN, G=G)
    arms = {}; oof_arrays = {'record_id': meta['record_id'].astype(str), 'fold': fold_of}
    chi_thr = _chi2.ppf(0.95, dof); chi_flag = (J >= chi_thr)
    sBL = V['top1']; thrBL = [qthr(sBL[tr][cA[tr] == 0]) for tr, te in outer]
    arms['B-J'] = dict(score=[sBJ], thr=[thrBJ]); arms['B-LNR'] = dict(score=[sBL], thr=[thrBL])
    BG.check('dogrudan kollar')
    # ---- 5) T1 ogrenilmis kollar
    t0 = time.time(); arms['M-MASK'] = run_lr_arm('M-MASK', 'V-mask', V, topo, cA, outer, inner, hp, TM, BG)
    arms['M-LR-res'] = run_lr_arm('M-LR-res', 'V-res', V, topo, cA, outer, inner, hp, TM, BG)
    arms['M-LR-full'] = run_lr_arm('M-LR-full', 'V-full', V, topo, cA, outer, inner, hp, TM, BG)
    arms['M-LR-full-topo'] = run_lr_arm('M-LR-full-topo', 'V-full-topo', V, topo, cA, outer, inner, hp, TM, BG)
    arms['M-MLP'] = run_mlp_arm('M-MLP', 'V-full', V, topo, cA, outer, inner, hp, TM, BG)
    arms['K-SHUF'] = run_shuf_arm(V, topo, cA, outer, gkey, arms['M-LR-full']['C'], TM, BG)
    t_t1 = time.time() - t0
    # ---- 6) T2
    S_lnr = llnr_scores(V['X'][:, V['abs_cols'][0]:V['abs_cols'][1]], C, T2idx)
    t0 = time.time(); llr = run_llr_arm(V, topo, T2idx, Y2, A2, outer, inner, fold_of, hp, TM, BG); t_t2 = time.time() - t0
    hp.close()
    # ---- 7) degerlendirme (bootstrap dahil)
    t0 = time.time(); report = dict(schema=SCHEMA, system=system, card_file=CARD_REL, card_sha256=CARD_SHA, groups_spec='all' if full else (a.groups if not synthetic else 'synthetic'),
                                    group_ids=[int(g) for g in groups], full_run=bool(full), synthetic=bool(synthetic), dev_pseudo_groups=bool(pseudo), n_bootstrap_groups=int(G), train_only=True,
                                    note_evidence='kapsam: yalniz egitim, kat disi; hipotez/kabul esigi yoktur; bütün sonuclar [E] (kart §1)')
    t1res = {}
    for nm in ('B-J', 'B-LNR', 'M-MASK', 'M-LR-res', 'M-LR-full', 'M-LR-full-topo', 'M-MLP', 'K-SHUF'):
        r = eval_t1(ctx, arms[nm]['score'], arms[nm]['thr'], is_shuf=(nm == 'K-SHUF')); t1res[nm] = r
        if nm == 'M-MLP': r['seeds'] = SEEDS_MODEL; r['chosen_configs_per_outer_fold'] = [dict(hidden_layer_sizes=list(c[0]), alpha=c[1]) for c in arms[nm]['cfg']]
        elif nm in ('M-MASK', 'M-LR-res', 'M-LR-full', 'M-LR-full-topo'): r['chosen_C_per_outer_fold'] = arms[nm]['C']; r['seed_note'] = 'LR belirlenimci (lbfgs); tohum etkisi yoktur, tek uydurma'
        if nm == 'K-SHUF':
            r['chosen_C_per_outer_fold'] = arms[nm]['C']; r['alarm_if_auc_gt_0.55'] = bool(r['roc_auc']['value'] > 0.55)
        log(f'T1 {nm}: AUC={r["roc_auc"]["value"]:.4f}', BG)
    bj = t1res['B-J']; sbj = arms['B-J']['score'][0]
    bj['chi2_info'] = dict(alpha=0.05, rate_J_ge_chi2_0_95_clean=float(chi_flag[cA == 0].mean()), rate_J_ge_chi2_0_95_attack=float(chi_flag[cA == 1].mean()),
                           dof_min=int(dof.min()), dof_max=int(dof.max()), label='bilgi; birincil B-J esigi §4.4')
    bj['clipped_at_700'] = dict(clean=int(((sbj == J_CLIP) & (cA == 0)).sum()), attack=int(((sbj == J_CLIP) & (cA == 1)).sum()), clean_clipped_zero_implies_unclipped_equals_clipped_ranking=bool(((sbj == J_CLIP) & (cA == 0)).sum() == 0))
    report['t1'] = t1res
    report['layer_notes'] = ({'stealth_pass_cal': 'birincil gizlilik katmani (kart §5; IEEE39_VERI_SOZLESMESI :279, :347); -1 satirlari ayri',
                              'stealth_pass_old': 'ikincil; payda = hucre n; temiz kayitlarda ~ %40 yanlis alarm siniri (IEEE39_VERI_SOZLESMESI :275)'} if system == 'ieee39'
                             else {'stealth_pass': 'gizlilik katmani (kart §5)'})
    ctx2 = dict(Y2=Y2, A2=A2, fold2=fold_of[T2idx], gidx2=gidx[T2idx], boot=BT, G=G, buses=C['NONREF'])
    report['t2'] = {'L-LNR': eval_t2(ctx2, S_lnr, False), 'L-LR': eval_t2(ctx2, llr['S'], True)}
    report['t2']['L-LR']['chosen_C_per_outer_fold'] = llr['C']; report['t2']['L-LR']['constant_bus_models_outer'] = dict(count=llr['n_const_outer'], fold_bus=llr['const_outer'])
    report['t2']['L-LR']['constant_bus_models_inner'] = dict(count=int(sum(sum(x) for x in llr['const_inner'])), per_outer_fold=llr['const_inner'])
    report['t2']['L-LR']['nonconverged_fits'] = dict(search=int(llr['nonconv_search']), outer=int(llr['nonconv_outer']))
    report['t2']['L-LR']['seed_note'] = 'LR belirlenimci; tohum etkisi yoktur'; report['t2']['L-LR']['score_definition'] = 'logit (decision_function); p >= 0.5 <=> logit >= 0'
    report['t2']['n_t2_rows'] = int(len(T2idx)); report['t2']['bus_ids_non_ref'] = C['NONREF'].tolist()
    log('T2 degerlendirme tamam', BG)
    # sayimlar
    fam_in = {}
    for st in ('a', 'b'):
        for fam in sorted(set(meta['attack_family'][meta['stage'] == st].tolist())): fam_in.setdefault(st, {})[fam] = int(((meta['stage'] == st) & (meta['attack_family'] == fam)).sum())
    empty_y = {fam: int(((meta['attack_family'] == fam) & (meta['y_target'].sum(1) == 0)).sum()) for fam in ATTACK_FAMS}
    report['counts'] = dict(n_rows_T1=int(n), n_S_a=counts['n_sa'], n_S_b=counts['n_sb'], n_T2=counts['n_t2'], n_c_A1=int((cA == 1).sum()), n_c_A0=int((cA == 0).sum()),
                            family_in_row_set=fam_in, excluded_by_family_and_reason=counts['excluded'], n_excluded_S_b=counts['n_excluded_sb'],
                            empty_y_target_attack_rows_by_family=empty_y, expected_counts_checked=bool(full),
                            expected_counts_note=None if full else 'beklenen satir sayisi denetimleri yalniz tam kosuda zorunlu; alt kume/sentetik kipte bilgi olarak atlandi (kart §2.2)',
                            expected=EXPECT[system])
    report['checks'] = dict(h_x_hat_equals_z_minus_r_max_abs_diff=V['h_maxdiff'], dof_min=int(dof.min()), n_nan_after_missing_rule=0, record_id_group_equality='passed',
                            c_A_family_equality='passed', k6_precondition='passed', b_j_threshold_below_700='passed', virtual_channels=int(C['virtual'].sum()),
                            kind_order=C['KIND_ORDER'], K4_cuts=dict(q1_hex=float(q1).hex(), q2_hex=float(q2).hex(), source=cuts_src))
    report['hygiene'] = dict(record_members_allowed=dict(S_a=list(REC_A), S_b=list(REC_B39 if system == 'ieee39' else REC_B)), loc_members_allowed=list(LOC_ALLOWED),
                             opened_splits=['train'], not_opened=['features_primary.npz', 'join_table.npz', 'strata_ids.npz', 'labels.json', 'points.json', 'val/cal/test group files'],
                             test_cal_values='uretilmedi')
    report['timing_s'] = dict(features=t_feat, t1_learned=t_t1, t2_llr=t_t2, evaluation=time.time() - t0)
    W('report.json', jbytes(report))
    # npz'ler
    for nm in ('B-J', 'B-LNR', 'M-MASK', 'M-LR-res', 'M-LR-full', 'M-LR-full-topo', 'M-MLP', 'K-SHUF'):
        for si, s in enumerate(arms[nm]['score']):
            tag = nm if len(arms[nm]['score']) == 1 else f'{nm}__s{SEEDS_MODEL[si]}'
            oof_arrays['score__' + tag] = s
            if arms[nm]['thr'][si] is not None: oof_arrays['decision__' + tag] = (s >= np.asarray(arms[nm]['thr'][si])[fold_of]).astype(np.int8)
    np.savez_compressed(os.path.join(a.out, 'oof_t1.npz'), **oof_arrays)
    np.savez_compressed(os.path.join(a.out, 'oof_t2.npz'), record_id=meta['record_id'][T2idx].astype(str), fold=fold_of[T2idx], bus_ids=C['NONREF'], **{'score__L-LNR': S_lnr, 'score__L-LR': llr['S']})
    # manifest
    code_p = os.path.join(repo, CODE_REL)
    feat_blocks = dict(V_mask=[dict(block=b, n_cols=c, sources=s) for b, c, s in V['blocks_mask']],
                       V_res=[dict(block=b, n_cols=c, sources=s) for b, c, s in V['blocks'][:8]],
                       V_full=[dict(block=b, n_cols=c, sources=s) for b, c, s in V['blocks']] + [dict(block='topo_onehot', n_cols='fold-specific (sorted topology_id vocabulary of training rows)', sources=['topology_id'])],
                       V_full_minus_topo=[dict(block=b, n_cols=c, sources=s) for b, c, s in V['blocks']])
    used = sorted(set(x for v in feat_blocks.values() for blk in v for x in blk['sources']))
    if not (set(used) <= allow) or (set(used) & forbid): raise Consistency('manifest: ozellik kaynak alanlari izin listesi disinda')
    manifest = dict(schema=SCHEMA, system=system, code=dict(file=CODE_REL, sha256=file_sha(code_p)), card=dict(file=CARD_REL, sha256=CARD_SHA),
                    imported_code={m: file_sha(os.path.join(repo, m)) for m in (HX_MODULES[system], 'generator/export_graph.py')},
                    input_files=[dict(path=e['path'], sha256=e['sha256'], role=e['role'], split=e.get('split')) for e in alog.entries],
                    versions=dict(python=platform.python_version(), numpy=np.__version__, sklearn=sklearn.__version__, scipy=scipy.__version__, platform=platform.platform()),
                    threads={k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
                    score_type={'LR': 'decision_function', 'MLP': 'logit'}, scaler='NaN-aware mean/std (ddof=0) fitted on training folds; NaN -> 0 after transform; std < 10*eps -> 1',
                    seeds=dict(outer_fold=SEED_OUTER, inner_fold=SEED_INNER, model=SEEDS_MODEL, search_seed=SEEDS_MODEL[0], bootstrap=SEED_BOOT, k_shuf=SEED_SHUF),
                    grids=dict(C=CGRID, mlp=[dict(hidden_layer_sizes=list(h), alpha=al) for h, al in MLP_GRID], lr_kwargs=LR_KW, mlp_kwargs=MLP_KW, J_clip=J_CLIP, quantile=Q_THR, quantile_method='higher'),
                    features=feat_blocks, feature_source_fields=used, schema_allow=sorted(allow), schema_forbid_intersection=sorted(set(used) & forbid),
                    n_rows=int(n), n_groups=int(G), full_run=bool(full), synthetic=bool(synthetic), dev_pseudo_groups=bool(pseudo), group_ids=[int(g) for g in groups],
                    time_budget_s=a.time_budget_s, mem_limit_gb=a.mem_limit_gb, peak_mem_bytes=peak_mem_bytes(), peak_mem_gb=peak_mem_bytes() / (1 << 30),
                    elapsed_s=BG.elapsed(), started_utc=t_start,
                    fit_timing=dict(seconds=TM.t, n_fits=TM.n), n_rows_outer_train_mean=float(np.mean([len(tr) for tr, te in outer])), n_rows_t2=int(len(T2idx)),
                    n_features=dict(V_mask=int(V['Xm'].shape[1]), V_res=int(V['d_res']), V_full_minus_topo=int(V['D0']), topo_onehot='fold-specific'))
    W('manifest.json', jbytes(manifest))
    BG.check('bitis'); log(f'tamam: {a.out}  (tepe bellek {peak_mem_bytes() / (1 << 30):.2f} GB)', BG)
    return 0

if __name__ == '__main__':
    try: sys.exit(main())
    except Stop as e:
        print(f'DURDU [{type(e).__name__}, cikis {e.code}]: {e}', file=sys.stderr); sys.exit(e.code)
