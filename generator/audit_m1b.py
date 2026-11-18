# M-1b bagimsiz denetcisi (kosu karti on_kayit/EK_M1b_KOSU_KARTI.md v0.4 §13 ve §12 durdurma listesi).
# BAGIMSIZLIK: m1b_common / m1b_clf / m1b_loc / code_test_m1b / run_m1b_checks kaynak kodu bu dosyanin yazimi icin OKUNMADI ve ICE AKTARILMAZ.
# Kaynaklar: (1) dondurulmus kart; (2) plan_taslak/M1b_CIKTI_SEMASI.md (dosya yerlesimi, joblib yerlesimi, kat/bootstrap yontemi, varsayimlar A1-A25).
# Karta ve semaya gore ayrisma durumunda KART gecerlidir: kartin kurali uygulanir, ayrisma FAIL/bulgu olarak raporlanir.
# Yalniz gate'li salt-okunur modullerden ice aktarim: audit_static (const, hx), export_graph (canon_xhat).
# (Calisma zamaninda manifest.code SHA'lari icin ureticinin kod dosyalari BAYT olarak karma (SHA-256) alinir; icerikleri yorumlanmaz.)
#
#   python audit_m1b.py --run runs/m1_clf_v1 [--out DIR]            gercek kosu denetimi (dogrulama grubu dosyalari acilir)
#   python audit_m1b.py --dry --run runs/m1b_dry_ct10_d --out DIR   (--dry icin --out zorunlu; ayrica runs/m1b_dry_ct10b)   kuru kosu: yalniz EGITIM grubu dosyalari acilir; "dogrulama" = manifestteki sahte-dogrulama (egitim) grubu
# Sema SHA 313e5494... (A1 kuru kosu CV grubu, A2 birlesik S_loc, §2 kanal sutunlari 20-23, A21, A23/§7 model dosyalari yeniden yazilmaz, N1 model SHA'li dogrulama girdileri) ile uyumlu; N2: veri yuklemeden once preflight (kilit/constants/otorite/sema SHA + group_splits) basarisizsa durur; yalniz izin listesindeki yollar karma alinir.
# Cikti: <out veya run>/audit.json (pass_, dry, n_checks, checks[{name, pass, detail}], findings[]) ve audit_access_log.jsonl; gecista cikis kodu 0.
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import sys, re, json, hashlib, time, math, warnings, traceback, collections
import numpy as np
warnings.filterwarnings('ignore')
import joblib
from scipy.stats import chi2
from sklearn.model_selection import StratifiedGroupKFold, GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.normpath(os.path.join(ROOT, '..'))
sys.path.insert(0, ROOT)
import audit_static as AS          # salt okunur: const(), hx()
import export_graph as EG          # salt okunur: canon_xhat()

RUNS = os.path.join(PROJ, 'runs'); ON = os.path.join(PROJ, 'on_kayit')
SA_DIR = os.path.join(RUNS, 'static_a_0411896d'); SB_DIR = os.path.join(RUNS, 'static_b_0411896d'); LOC_DIR = os.path.join(RUNS, 'ieee14_localization_v1')
STRATA_REPORT = os.path.join(RUNS, 'ieee14_strata_v1', 'report.json')
CARD = os.path.join(ON, 'EK_M1b_KOSU_KARTI.md')
# Sayisal karsilastirma sozlesmesi (N3): puanlar (val_scores: taban/LR/HGB/MLP/yerellestirici) BIT DUZEYINDE ESIT beklenir (sema §7: bit duzeyinde yeniden uretilebilir) -> SCORE_TOL = 0.
# JSON'daki turetilmis olcutler ayni numpy islevleriyle yeniden hesaplanir: mutlak/goreli TJ = 1e-12 (JSON gidis-donusu kayipsizdir; toplama sirasi farki payi).
# Bagimsiz yeniden uydurma (M-LR kat 0, lbfgs) bit-esit beklenemez: REFIT_TOL = 1e-5 (goreli, skor olcegine).
SCORE_TOL = 0.0; TJ = 1e-12; REFIT_TOL = 1e-5
CARD_SHA_FROZEN = '4406c9ed5d783716b54872f79a0c19a4606d56e09da67880d56a4974be8a0bf3'   # v0.4 (sema belgesi ve dosya hesabi ile ayni)
LOCKS = {'root': 'analiz_kumesi_kilidi_ieee14.json', 'sa': 'analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'sb': 'analiz_kumesi_kilidi_ieee14_ek_Sb.json',
         'z1b': 'analiz_kumesi_kilidi_ieee14_ek_Z1b.json', 'z1c': 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json'}
Z1B_SUMMARY = os.path.join(ON, 'DEGERLENDIRME_KATMANLARI_ieee14.json')
SCHEMA_FILE = os.path.join(PROJ, 'feature_schema_1.3.0.json')
FORBIDDEN_BASENAMES = ('labels.json', 'points.json', 'join_table.npz', 'strata_ids.npz', 'features_primary.npz')
ORACLE_FIELDS = ('z_clean', 'h_true', 'x_true', 'a', 'c', 'mask_true', 'mask_access', 'seed_key', 'dof', 'observable', 'x_target', 'noise_id', 'pidx',
                 'dispatch_id', 'n_tries', 'first_violation', 'target_buses', 'changed_buses', 'access_rtus', 'parent_record_id', 'zi_leak', 'n_critical', 'telemetry_consistent')
ALLOWED_RECORD_MEMBERS = {'z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters', 'se_code', 'topology_id', 'kappa_id',          # kart §4.2 m5 (girdi) + sema A8 (kappa_id)
                          'c_A', 'feasible', 'record_id', 'group_id', 'split', 'op_id',                                              # hedef / satir kumesi / anahtar
                          'attack_family', 'access_model', 'stealth_pass', 'target_magnitude', 'dos_rate', 'rtu_lost', 'dos'}        # raporlama
ALLOWED_LABEL_MEMBERS = {'record_id', 'y_channel', 'y_target', 'bus_label_defined'}
CA_OF_FAMILY = {'clean': 0, 'C1': 1, 'C2-F': 1, 'C2-R': 1, 'C2-V': 1, 'C2o': 1, 'C3': 1, 'D1': 0, 'D2': 0, 'D3': 1}
CORE = ('C2-F', 'C2-R', 'C2-V', 'C3'); CSTAR = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3')
EVENTS = ('none', 'drift', 'loadstep', 'n1')
PAIRS = [('none', 'drift'), ('none', 'loadstep'), ('none', 'n1'), ('drift', 'loadstep'), ('drift', 'n1'), ('loadstep', 'n1')]
ARMS_DET = ['M-LR', 'M-MASK-LR', 'M-GB-res', 'M-GB-full', 'M-GB-z', 'M-MASK-GB', 'M-MLP']
CAND_ORDER = ['M-LR', 'M-GB-res', 'M-GB-full', 'M-MLP']
ARM_SPACE = {'M-LR': 'LR', 'M-MASK-LR': 'LR', 'M-GB-res': 'GB', 'M-GB-full': 'GB', 'M-GB-z': 'GB', 'M-MASK-GB': 'GB', 'M-MLP': 'MLP'}
ARM_VIEW = {'M-LR': 'V-res', 'M-MASK-LR': 'V-mask', 'M-GB-res': 'V-res', 'M-GB-full': 'V-full', 'M-GB-z': 'V-z', 'M-MASK-GB': 'V-mask', 'M-MLP': 'V-full'}
SPACE_K = {'LR': 1, 'GB': 2, 'MLP': 3, 'L-RES-GB': 4, 'L-MULTI': 5}
LOC_ARMS = ['L-RES-GB', 'L-MULTI']
SEARCH_SEED = 20261110; CV_SEED = 20261111; HP_SEED = 20261117; KSHUF_SEED = 20261115; LSHUF_SEED = 20261116; SUBSAMPLE_SEED = 20261118; BOOT_SEED = 20261121
BONF_PCT = [0.417, 99.583]
BASE_SCORE_ARMS = ['B-J', 'B-LNR', 'B-TEL', 'B-MASKCNT']
PKEYS = {0.05: '0.05', 0.01: '0.01', 0.10: '0.1'}


# ------------------------------------------------------------------------------------------------ yardimcilar
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()

def jl(p):
    with open(p, encoding='utf-8') as f: return json.load(f)

def jsonl(p):
    with open(p, encoding='utf-8') as f: return [json.loads(l) for l in f if l.strip()]

def rel(p): return os.path.relpath(p, PROJ).replace('\\', '/')

def isnum(x): return isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, bool)

def close(a, b, tol=1e-9):
    """None/NaN eslemesi dahil sayisal esitlik (mutlak ya da goreli tol)."""
    an = a is None or (isnum(a) and not np.isfinite(a)); bn = b is None or (isnum(b) and not np.isfinite(b))
    if an or bn: return an and bn
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(a)), abs(float(b)))

def close_list(a, b, tol=1e-9):
    if a is None or b is None: return a is None and b is None
    return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))

class Audit:
    def __init__(self, dry):
        self.dry = dry; self.checks = []; self.findings = []; self.info = {}
    def chk(self, name, ok, detail=''):
        self.checks.append(dict(name=name, **{'pass': bool(ok)}, detail=str(detail)[:1500]))
        return bool(ok)
    def skip(self, name, reason):
        self.checks.append(dict(name=name, skipped=True, reason=reason, **{'pass': None}))
    def finding(self, fid, status, detail):
        self.findings.append(dict(id=fid, status=status, detail=str(detail)[:1500]))
        if status == 'FAIL': self.chk('finding:' + fid, False, detail)
    def section(self, name, fn):
        try: fn()
        except Exception as e:
            self.chk(f'section_error:{name}', False, ''.join(traceback.format_exception_only(type(e), e)).strip() + ' | ' + traceback.format_exc()[-900:])
    def result(self):
        ran = [c for c in self.checks if not c.get('skipped')]
        fails = [c['name'] for c in ran if not c['pass']]
        return dict(pass_=bool(not fails), dry=self.dry, n_checks=len(ran), n_failed=len(fails), n_skipped=len(self.checks) - len(ran), failed=fails,
                    checks=self.checks, findings=self.findings, info=self.info)


# ------------------------------------------------------------------------------------------------ bagimsiz yukleme (yalniz egitim/dogrulama grup dosyalari)
class Loader:
    """Dosya acma kapisi: yalniz izinli bolmelerdeki grup dosyalari; her acilan dosya denetci erisim gunlugune yazilir."""
    def __init__(self, C, allowed_splits, log_path):
        self.C = C; self.allowed = set(allowed_splits); self.gs = C['group_splits']; self.log = []; self.log_path = log_path
    def gate(self, gid):
        if self.gs[gid] not in self.allowed:
            raise PermissionError(f'grup {gid} ({self.gs[gid]}) izinli bolme disi: dosya acilmadi')
    def note(self, path, role, split, members):
        self.log.append(dict(path=rel(path), role=role, split=split, members=sorted(members), sha256=sha(path)))
    def flush(self):
        with open(self.log_path, 'w', encoding='utf-8') as f:
            for e in self.log: f.write(json.dumps(e, sort_keys=True, ensure_ascii=False) + '\n')

def load_groups(L, groups, need_zx, need_struct=True):
    """Satir kumesi (S-a: se_code ok; S-b: feasible=1 & se_code ok) ve etiketler. Sira: once S-a sonra S-b, artan group_id, dosya ici sira."""
    C = L.C; out = collections.defaultdict(list); excl = {'a': collections.defaultdict(collections.Counter), 'b': collections.defaultdict(collections.Counter)}
    bad = []; struct = dict(y_eq_mask_true=True, y_subset_elig=True, rid_equal=True, clean_y_empty=True, split_field=True, group_field=True, ca_family=True, n_rows_file={})
    elig_c = C['ATTACKABLE']
    for stage, sdir, tag in (('a', SA_DIR, 'sa'), ('b', SB_DIR, 'sb')):
        for gid in sorted(groups):
            L.gate(gid); split = L.gs[gid]
            fn = os.path.join(sdir, f'records_g{gid}.npz'); fl = os.path.join(LOC_DIR, f'labels_loc_{tag}_g{gid}.npz')
            d = np.load(fn, allow_pickle=False); lab = np.load(fl, allow_pickle=False)
            mem = ['record_id', 'op_id', 'group_id', 'split', 'se_code', 'c_A', 'attack_family', 'dos', 'topology_id', 'mask_avail', 'sigma', 'J', 'iters', 'r', 'r_N']
            if need_zx: mem += ['z', 'x_hat']
            if stage == 'b': mem += ['feasible', 'access_model', 'stealth_pass', 'target_magnitude', 'dos_rate', 'rtu_lost']
            rid = d['record_id']; se = d['se_code']
            keep = (se == 'ok') if stage == 'a' else ((d['feasible'] == 1) & (se == 'ok'))
            fam = d['attack_family']
            for i in np.flatnonzero(~keep):
                why = ('feasible=0' if (stage == 'b' and d['feasible'][i] != 1) else f'se_code:{se[i]}')
                excl[stage][str(fam[i])][why] += 1
            struct['n_rows_file'][f'{tag}_g{gid}'] = int(len(rid))
            if not np.all(d['group_id'][keep] == gid): struct['group_field'] = False
            if not np.all(d['split'][keep] == split): struct['split_field'] = False
            cA = d['c_A'][keep]; fk = fam[keep]
            if not np.array_equal(cA, np.array([CA_OF_FAMILY[f] for f in fk], dtype=cA.dtype)): struct['ca_family'] = False
            # etiketler: record_id esitligi (bit duzeyinde), y_channel
            lrid = lab['record_id']; y = lab['y_channel']
            if not (len(lrid) == int(keep.sum()) and np.array_equal(lrid, rid[keep])): struct['rid_equal'] = False; bad.append(f'{tag}_g{gid}: record_id dizisi esit degil')
            mask = d['mask_avail'][keep]
            elig = mask & elig_c[None, :]
            if y.shape != (int(keep.sum()), 92): struct['y_subset_elig'] = False; bad.append(f'{tag}_g{gid}: y_channel sekli {y.shape}')
            else:
                if np.any(y & ~elig): struct['y_subset_elig'] = False
                if np.any(y[cA == 0]): struct['clean_y_empty'] = False
            lm = ['bus_label_defined', 'record_id', 'y_channel', 'y_target']
            if need_struct:
                mt = d['mask_true'][keep]
                if y.shape == mt.shape and not np.array_equal(y, mt): struct['y_eq_mask_true'] = False; bad.append(f'{tag}_g{gid}: y_channel != mask_true ({int(np.sum(y != mt))} hucre)')
                L.note(fn, 'structural-check', split, mem + ['mask_true'])
            else: L.note(fn, 'stat', split, mem)
            L.note(fl, 'stat', split, lm)
            if np.any(d['sigma'][keep] != C['SIG'][None, :]): struct['sigma_eq_const'] = False
            rec = dict(rid=rid[keep], op=d['op_id'][keep], gid=d['group_id'][keep], fam=fk, cA=cA, dos=d['dos'][keep], topo=d['topology_id'][keep],
                       mask=mask, J=d['J'][keep], iters=d['iters'][keep].astype(float), r=d['r'][keep], rN=d['r_N'][keep], y=y.copy(),
                       stage=np.full(int(keep.sum()), 0 if stage == 'a' else 1), ybus=lab['y_target'].copy(), bld=lab['bus_label_defined'].copy())
            if need_zx: rec['z'] = d['z'][keep]; rec['xh'] = d['x_hat'][keep]
            if stage == 'b':
                rec.update(sp=d['stealth_pass'][keep], tm=d['target_magnitude'][keep], dosrate=d['dos_rate'][keep], rtu=d['rtu_lost'][keep], access=d['access_model'][keep])
            else:
                n = int(keep.sum()); rec.update(sp=np.full(n, -2), tm=np.full(n, np.nan), dosrate=np.full(n, np.nan), rtu=np.full(n, '[]'), access=np.full(n, '-'))
            for k, v in rec.items(): out[k].append(v)
    D = {k: np.concatenate(v) for k, v in out.items()}
    D['excluded'] = {s: {f: dict(c) for f, c in e.items()} for s, e in excl.items()}
    D['struct'] = struct; D['struct_bad'] = bad; D['n'] = len(D['rid'])
    D['band'] = np.array([C['group_band'][int(g)] for g in D['gid']])
    ev = np.empty(D['n'], dtype='<U8')
    for i, o in enumerate(D['op']):
        if re.match(r'^g(\d+)_d(\d+)$', o): ev[i] = 'none'
        else:
            m = re.search(r'_(drift|loadstep|n1)(\d+)$', o)
            ev[i] = m.group(1) if m else '?'
    D['event'] = ev
    D['n1_consistent'] = bool(np.array_equal(ev == 'n1', D['topo'] != 'base'))
    return D


# ------------------------------------------------------------------------------------------------ bagimsiz ozellik kurulumu (kart §5, sema §2)
def kind_blocks(C):
    K = np.asarray(C['KIND'])[:82]; return {k: np.flatnonzero(K == k) for k in ('V', 'P', 'Q', 'Pf', 'Qf')}

def channel_buses(C):
    """B(i): V/P/Q kanali (i mod NB,); Pf/Qf (F[l], T[l]); telemetri kanali (82+j, 87+j) -> GEN_TEL'de j'ye karsilik gelen bara."""
    NB, NL = C['NB'], C['NL']; inv = {int(j): int(b) for b, j in C['GEN_TEL'].items()}; B = []
    for c in range(92):
        if c < 3 * NB: B.append((c % NB,))
        elif c < 82:
            l = c - 3 * NB if c < 3 * NB + NL else c - 3 * NB - NL
            B.append((int(C['F'][l]), int(C['T'][l])))
        else: B.append((inv[(c - 82) % 5],))
    return B

def h_rows(D, C):
    u_cache = {}
    def u_of(t):
        if t not in u_cache:
            u = np.ones(C['NL'])
            if t != 'base': u[C['LINE_IDX'].index(t[3:])] = 0.0
            u_cache[t] = u
        return u_cache[t]
    return np.array([AS.hx(D['xh'][i], u_of(str(D['topo'][i])), C) for i in range(D['n'])])

def build_feats(D, C, with_h=True):
    mask = D['mask']; m82 = mask[:, :82]; SIG = C['SIG']; virt = ~C['ATTACKABLE'][:82]; n = D['n']
    rN = np.where(m82, np.nan_to_num(D['rN']), 0.0); rN[:, virt] = 0.0; absr = np.abs(rN)
    srt = np.sort(absr, axis=1); top1 = srt[:, -1]; top2 = srt[:, -2]
    kb = kind_blocks(C); kmax = {k: absr[:, idx].max(axis=1) for k, idx in kb.items()}
    r0 = np.where(m82, np.nan_to_num(D['r']), 0.0); nonvirt = m82 & ~virt[None, :]
    logJ = np.log1p(np.sum(np.where(nonvirt, (r0 / SIG[:82]) ** 2, 0.0), axis=1))
    cols = {}; names = []
    def add(name, v): cols[name] = np.asarray(v, float); names.append(name)
    for i in range(82): add(f'r_N[{i}]', rN[:, i])
    for i in range(82): add(f'abs_rN[{i}]', absr[:, i])
    add('top1', top1); add('top2', top2)
    for k in ('V', 'P', 'Q', 'Pf', 'Qf'): add(f'kind_max_{k}', kmax[k])
    add('logJ', logJ); add('iters', D['iters'])
    for i in range(92): add(f'mask_avail[{i}]', mask[:, i].astype(float))
    res_names = list(names)
    mask_frac = mask.mean(axis=1); n_missing = 92 - mask.sum(axis=1)
    F = dict(cols=cols, res_names=res_names, absr=absr, rN=rN, top1=top1, top2=top2, logJ=logJ, mask_frac=mask_frac, n_missing=n_missing, r0=r0)
    if with_h:
        h = h_rows(D, C); z = D['z']
        zs = np.empty((n, 92))
        zs[:, :82] = np.where(m82, z[:, :82], h) / SIG[:82]
        zs[:, 82:] = np.where(mask[:, 82:], z[:, 82:], np.nan) / SIG[82:]
        for i in range(92): add(f'z_over_sigma[{i}]', zs[:, i])
        for i in range(82): add(f'h_over_sigma[{i}]', h[:, i] / SIG[i])
        xc = EG.canon_xhat(D['xh'], C['NB'], C['REF'])[0]
        for i in range(27): add(f'x_hat_canon[{i}]', xc[:, i])
        td = {}
        for lab, bus in (('bus1', 0), ('bus8', 7)):
            j = int(C['GEN_TEL'][bus]); cp, cq = 82 + j, 87 + j
            td[f'teldiff_P_{lab}'] = np.where(mask[:, cp], np.abs(h[:, 14 + bus] - z[:, cp]) / SIG[cp], 0.0)
            td[f'teldiff_Q_{lab}'] = np.where(mask[:, cq], np.abs(h[:, 28 + bus] - z[:, cq]) / SIG[cq], 0.0)
        for k in ('teldiff_P_bus1', 'teldiff_Q_bus1', 'teldiff_P_bus8', 'teldiff_Q_bus8'): add(k, td[k])
        F.update(h=h, zs=zs, td=td, tel=np.max(np.stack([td[k] for k in ('teldiff_P_bus1', 'teldiff_Q_bus1', 'teldiff_P_bus8', 'teldiff_Q_bus8')], 1), axis=1),
                 h_vs_zr=float(np.max(np.abs(np.where(m82, h - (np.nan_to_num(z[:, :82]) - r0), 0.0)))) if n else 0.0)
    return F

def view_names(F, C):
    res = F['res_names']; allnames = list(F['cols'].keys())
    zn = [f'z_over_sigma[{i}]' for i in range(92)]
    full = res + zn + [f'h_over_sigma[{i}]' for i in range(82)] + [f'x_hat_canon[{i}]' for i in range(27)] + ['teldiff_P_bus1', 'teldiff_Q_bus1', 'teldiff_P_bus8', 'teldiff_Q_bus8']
    return {'V-res': res, 'V-full': full, 'V-z': zn, 'V-mask': [f'mask_avail[{i}]' for i in range(92)] + ['mask_frac']}

def raw_design(entry, F, D):
    """sema §7: raw = secili ham sutunlar (+ topo_onehot sozluk sutunlari) float64; eksik telemetri z/sigma NaN."""
    cols = []
    for nme in entry['columns']:
        if nme.startswith('topo_onehot['): cols.append((D['topo'] == nme[len('topo_onehot['):-1]).astype(float))
        elif nme == 'mask_frac': cols.append(F['mask_frac'])
        else: cols.append(F['cols'][nme])
    return np.column_stack(cols)

def score_entry(entry, F, D):
    raw = raw_design(entry, F, D)
    if entry.get('scaler_mean') is not None:
        Xs = (raw - entry['scaler_mean']) / entry['scaler_std']; Xs[np.isnan(Xs)] = 0.0
    else: Xs = np.nan_to_num(raw, nan=0.0)
    est = entry['estimator']
    if entry['kind'] in ('lr', 'gb'): return est.decision_function(Xs)
    a = Xs.astype(np.float32); L = len(est.coefs_)
    for i, (W, b) in enumerate(zip(est.coefs_, est.intercepts_)):
        a = a @ W + b
        if i < L - 1: a = np.maximum(a, 0)
    return a[:, 0] if entry['kind'] == 'mlp' else a

def base_scores(F, D):
    dof = D['mask'][:, :82].sum(axis=1) - 27
    bj = np.minimum(-chi2.logsf(D['J'], dof), 700.0)
    return {'B-J': bj, 'B-LNR': F['top1'], 'B-TEL': F['tel'] if 'tel' in F else None, 'B-MASKCNT': 1.0 - F['mask_frac']}, dof

def spstar_of(D, F, dof):
    return (D['J'] < chi2.ppf(0.99, dof)) & (F['top1'] < 3.0)

def chan_rows(D, F, C):
    """kanal duzeyi ozellikler (sema §2: 24 sutun, float32); satir = (kayit, uygun kanal); kayit-buyuk, kanal artan."""
    elig = D['mask'] & C['ATTACKABLE'][None, :]; ri, ci = np.nonzero(elig); n = D['n']; absr = F['absr']; r0 = F['r0']; SIG = C['SIG']; NB = C['NB']
    B = channel_buses(C); adj = {b: set() for b in range(NB)}
    for f, t in zip(C['F'], C['T']): adj[int(f)].add(int(t)); adj[int(t)].add(int(f))
    sb = np.zeros((n, NB))
    for b in range(NB):
        idx = [i for i in range(82) if b in B[i]]; sb[:, b] = absr[:, idx].max(axis=1)
    bm = np.zeros((n, 92)); nm = np.zeros((n, 92))
    for c in range(92):
        S = set(B[c]); bm[:, c] = sb[:, list(S)].max(axis=1)
        N = sorted(set().union(*[adj[b] for b in S]) - S)
        nm[:, c] = sb[:, N].mean(axis=1) if N else 0.0
    order = np.argsort(-absr, axis=1, kind='stable'); rank = np.empty_like(order); np.put_along_axis(rank, order, np.broadcast_to(np.arange(1, 83), order.shape), axis=1)
    top1 = F['top1']; ratio = np.where(top1[:, None] > 0, absr / np.where(top1[:, None] > 0, top1[:, None], 1.0), 0.0)
    kind = np.zeros((92, 7)); kb = kind_blocks(C)
    for j, k in enumerate(('V', 'P', 'Q', 'Pf', 'Qf')): kind[kb[k], j] = 1
    kind[82:87, 5] = 1; kind[87:92, 6] = 1
    wls = ci < 82; cw = np.where(wls, ci, 0)
    X = np.zeros((len(ri), 24), np.float64)
    X[:, 0] = np.where(wls, absr[ri, cw], 0.0)
    X[:, 1] = np.where(wls, r0[ri, cw] / SIG[cw], 0.0)
    X[:, 2] = (~wls).astype(float)
    X[:, 3:10] = kind[ci]
    X[:, 10] = np.where(wls, rank[ri, cw], 83)
    X[:, 11] = np.where(wls, ratio[ri, cw], 0.0)
    X[:, 12] = bm[ri, ci]; X[:, 13] = nm[ri, ci]
    X[:, 14] = F['top1'][ri]; X[:, 15] = F['top2'][ri]; X[:, 16] = F['logJ'][ri]; X[:, 17] = F['mask_frac'][ri]; X[:, 18] = F['n_missing'][ri]
    X[:, 19] = (D['topo'][ri] != 'base').astype(float)
    for j, k in enumerate(('teldiff_P_bus1', 'teldiff_Q_bus1', 'teldiff_P_bus8', 'teldiff_Q_bus8')): X[:, 20 + j] = np.where(wls, 0.0, F['td'][k][ri])      # kart §5.3: yalniz telemetri kanali satirlarinda (kanal >= 82); WLS satirlarinda 0
    return elig, ri, ci, X.astype(np.float32)

def loc_matrix(elig, ri, ci, vals, n):
    S = np.zeros((n, 92), np.float32); S[ri, ci] = np.asarray(vals, np.float32); return S


# ------------------------------------------------------------------------------------------------ metrik / bootstrap
def qhigher(s, q): return float(np.quantile(s, q, method='higher'))

def make_W(D_gid, D_band, B, seed=BOOT_SEED):
    ug = np.unique(D_gid); G = len(ug); gb = np.array([int(D_band[D_gid == g][0]) for g in ug]); rng = np.random.default_rng(seed); W = np.zeros((B, G), np.int32)
    for b in range(B):
        for bd in (0, 1, 2):
            ix = np.flatnonzero(gb == bd)
            if len(ix) == 0: continue
            pick = rng.integers(0, len(ix), size=len(ix)); W[b] += np.bincount(ix[pick], minlength=G).astype(np.int32)
    return ug, W

def thr_boot(score, clean, gidx, W, p):
    s = score[clean]; g = gidx[clean]; order = np.argsort(s, kind='stable'); ss = s[order]; gs_ = g[order]
    cum = np.cumsum(W[:, gs_].astype(np.int64), axis=1); n = cum[:, -1]
    pos = np.ceil((n - 1) * (1.0 - p)); idx = (cum <= pos[:, None]).sum(axis=1)
    thr = ss[np.minimum(idx, len(ss) - 1)].astype(float); thr[n == 0] = np.nan
    return thr

def rate_boot(score, mask, gidx, W, thr):
    G = W.shape[1]; sel = np.flatnonzero(mask)
    if len(sel) == 0: return np.full(W.shape[0], np.nan)
    s = score[sel]; g = gidx[sel]; hit = (s[None, :] >= thr[:, None]).astype(np.float32)
    oh = np.zeros((len(sel), G), np.float32); oh[np.arange(len(sel)), g] = 1
    cnt = hit @ oh; ng = np.bincount(g, minlength=G).astype(float)
    num = (W * cnt).sum(axis=1); den = (W * ng).sum(axis=1)
    out = np.full(W.shape[0], np.nan); okk = (den > 0) & np.isfinite(thr); out[okk] = num[okk] / den[okk]
    return out

def rate_pt(score, mask, thr):
    return float(np.mean(score[mask] >= thr)) if np.any(mask) else float('nan')

def ci95(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return [float(x) for x in np.percentile(v, [2.5, 97.5])] if v.size else None

def nanfrac(*arrs):
    bad = np.zeros(len(arrs[0]), bool)
    for a in arrs: bad |= ~np.isfinite(a)
    return float(bad.mean())


# ------------------------------------------------------------------------------------------------ hiperparametre ornekleme (kart §8; sema §3)
def draw_space(space, n):
    k = SPACE_K[space]; rng = np.random.default_rng(np.random.SeedSequence([HP_SEED, k])); out = []
    lu = lambda lo, hi: float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
    ch = lambda vals: vals[int(rng.integers(0, len(vals)))]
    for i in range(n):
        if space == 'LR': out.append(dict(index=i, C=lu(1e-3, 1e4)))
        elif space in ('GB', 'L-RES-GB'):
            d = ch([3, 4, 6, 8]); it = int(rng.integers(100, 601)); lr = lu(0.02, 0.3); msl = ch([20, 50, 100, 200] if space == 'GB' else [50, 200, 1000])
            mln = ch([15, 31, 63]); l2 = lu(1e-4, 1.0)
            out.append(dict(index=i, max_depth=d, max_iter=it, learning_rate=lr, min_samples_leaf=msl, max_leaf_nodes=mln, l2_regularization=l2))
        else:
            nl = ch([1, 2]); hid = [ch([64, 128, 256]) for _ in range(nl)]; al = lu(1e-5, 1e-1); li = lu(1e-4, 1e-2)
            out.append(dict(index=i, hidden_layer_sizes=hid, alpha=al, learning_rate_init=li))
    return out

def same_cfg(a, b):
    if set(a.keys()) != set(b.keys()): return False
    for k in a:
        if isinstance(a[k], list):
            if list(a[k]) != list(b[k]): return False
        elif not close(a[k], b[k], TJ): return False
    return True

def simplicity(space, cfg):
    if space == 'LR': return (cfg['C'],)
    if space in ('GB', 'L-RES-GB'): return (cfg['max_depth'], cfg['max_iter'], cfg['max_leaf_nodes'])
    return (sum(cfg['hidden_layer_sizes']), -cfg['alpha'])

def rk(x): return -1e300 if x is None else round(float(x), 12)


# ------------------------------------------------------------------------------------------------ yerellestirme tablolari (kart §7.6)
def loc_tables(S, E, Y, rows, gidx, G, grid):
    """Grup duzeyi TP, FP (4 kural x T x G) ve P (G): kural R0, R_3, R_5, R_8; secim s >= c_L (R_K: ve uygun WLS kanallari arasinda azalan puan siralamasinda ilk K; esitlikte dusuk indeks)."""
    idx = np.flatnonzero(rows); Sr = S[idx, :82].astype(np.float64); Er = E[idx]; Yr = Y[idx, :82] & Er; g = gidx[idx]
    Sm = np.where(Er, Sr, -np.inf); order = np.argsort(-Sm, axis=1, kind='stable'); rank = np.empty_like(order)
    np.put_along_axis(rank, order, np.broadcast_to(np.arange(1, 83), order.shape), axis=1)
    T = len(grid); TP = np.zeros((4, T, G)); FP = np.zeros((4, T, G)); P = np.zeros(G)
    for gi in range(G):
        rm = (g == gi)
        if not rm.any(): continue
        s_g = Sr[rm]; e_g = Er[rm]; y_g = Yr[rm]; r_g = rank[rm]; P[gi] = y_g.sum()
        for ru, K in enumerate((None, 3, 5, 8)):
            sel = e_g if K is None else (e_g & (r_g <= K))
            pos = np.sort(s_g[sel & y_g]); neg = np.sort(s_g[sel & ~y_g])
            TP[ru, :, gi] = len(pos) - np.searchsorted(pos, grid, side='left'); FP[ru, :, gi] = len(neg) - np.searchsorted(neg, grid, side='left')
    return TP, FP, P

def select_ops(TPp, FPp, Pp, W):
    """Her agirlik satiri icin (kural, c_L) secimi: F1 en buyuk; kural-buyuk duz sira, ilk maksimum."""
    R, T, G = TPp.shape
    tp = W @ TPp.reshape(R * T, G).T; fp = W @ FPp.reshape(R * T, G).T; pt = (W @ Pp)[:, None]; fn = pt - tp
    den = 2 * tp + fp + fn; f1 = np.where(den > 0, 2 * tp / np.where(den > 0, den, 1), 0.0)
    return np.argmax(f1, axis=1)

def dec_measures(TPd, FPd, Pd, W, flat_idx):
    R, T, G = TPd.shape; ri = flat_idx // T; ti = flat_idx % T
    tp = (W * TPd[ri, ti, :]).sum(axis=1); fp = (W * FPd[ri, ti, :]).sum(axis=1); P = W @ Pd
    with np.errstate(divide='ignore', invalid='ignore'):
        prec = np.where(tp + fp > 0, tp / (tp + fp), 0.0); rec = np.where(P > 0, tp / P, np.nan); f1 = np.where(P > 0, 2 * tp / (2 * tp + fp + (P - tp)), np.nan)
    return f1, prec, rec


# ------------------------------------------------------------------------------------------------ ana denetim
# kilit SHA'lari kodda sabit (sema §1; kart §4.1 SHA listesi onekleriyle ayni)
LOCK_SHA_FROZEN = {'sa': '487ddb24149c45c00d0469e18ddeea821714486126407d58601f216143eb38fd', 'sb': '8e7eff67044cfad3b7708b9c79efc009d7699f5676424487d23c2e47f047ab94',
                   'z1b': 'c3d1fb5bce7071b6b2dca728fc1b72624a0b04e07a0a249f7080dbe4f8442f4a', 'z1c': 'f220d5d98f338f3676d8d36316fc1d10ee66555578a70cdefb42a9251612e7a2',
                   'root': 'e9f2826625a7233d9403f0666a7ec654088cc34947628d66b7227e2f57fc6cf7'}

def preflight(A):
    """N2: HICBIR veri dosyasi yuklenmeden once: kilit / constants / otorite bolme / sema SHA'lari ve group_splits capraz kontrolu. Basarisizlikta durur (veri acilmaz)."""
    ok = True
    for k, fn in LOCKS.items():
        good = os.path.exists(os.path.join(ON, fn)) and sha(os.path.join(ON, fn)) == LOCK_SHA_FROZEN[k]; ok &= good
        A.chk(f'preflight_lock_{k}_sha_frozen', good, fn)
    if not ok: return None
    lock = {k: jl(os.path.join(ON, v)) for k, v in LOCKS.items()}
    good = sha(os.path.join(SB_DIR, 'constants.json')) == lock['sb']['static_b_files']['constants.json']; ok &= good
    A.chk('preflight_constants_sha_equals_Sb_lock', good, '')
    for pth in ('runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json'):
        good = sha(os.path.join(PROJ, pth)) == lock['root']['sha256'][pth]; ok &= good; A.chk(f'preflight_authority_{os.path.basename(pth)}_sha_equals_root_lock', good, pth)
    good = sha(SCHEMA_FILE) == lock['sb']['feature_schema_sha'] == lock['sa']['feature_schema_sha']; ok &= good; A.chk('preflight_schema_sha_equals_locks', good, '')
    good = sha(CARD) == CARD_SHA_FROZEN; ok &= good; A.chk('preflight_card_sha_frozen', good, '')
    if not ok: return None
    C = AS.const(SB_DIR); gs = C['group_splits']; auth = {}
    for pth in ('runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json'):
        for r in jl(os.path.join(PROJ, pth)): auth[int(r['group_id'])] = r['split']
    good = (auth == gs); ok &= good; A.chk('preflight_group_splits_equal_authority', good, f'ayrisan={sum(1 for g in gs if auth.get(g) != gs[g])}')
    if not ok: return None
    C['group_band'] = {int(k): int(v) for k, v in jl(os.path.join(SB_DIR, 'constants.json'))['group_band'].items()}; C['SIG'] = np.asarray(C['SIG'], float)
    return C, lock

def finish(A, out, dry, t0, aborted=False):
    res = A.result(); res['elapsed_s'] = round(time.time() - t0, 1); res['aborted_before_data_load'] = aborted
    with open(os.path.join(out, 'audit.json'), 'w', encoding='utf-8') as f: json.dump(res, f, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    print(json.dumps(dict(pass_=res['pass_'], dry=dry, n_checks=res['n_checks'], n_failed=res['n_failed'], n_skipped=res['n_skipped'], failed=res['failed'][:40], aborted=aborted), ensure_ascii=False))
    sys.exit(0 if res['pass_'] else (3 if aborted else 1))

def main():
    a = sys.argv; dry = '--dry' in a
    run = os.path.abspath(a[a.index('--run') + 1]); out = os.path.abspath(a[a.index('--out') + 1]) if '--out' in a else run
    if dry and '--out' not in a: print('--dry icin --out zorunlu (denetim ciktisi kosu klasorune yazilmaz)'); sys.exit(2)
    os.makedirs(out, exist_ok=True)
    P = lambda n: os.path.join(run, n)
    t0 = time.time(); A = Audit(dry); X = {}
    pf = preflight(A)
    if pf is None: finish(A, out, dry, t0, aborted=True)
    C, lock = pf; gs = C['group_splits']
    man = jl(P('manifest.json'))
    A.chk('dry_flag_matches', bool(man.get('dry') == dry), f"manifest.dry={man.get('dry')} mod dry={dry}")
    if dry:
        train_groups = [int(g) for g in man['data']['train_groups']]; val_groups = [int(g) for g in man['data']['val_groups']]
        allowed = {'train'}
        if not all(gs.get(g) == 'train' for g in train_groups + val_groups) or set(train_groups) & set(val_groups):
            A.chk('preflight_dry_groups_are_train_split', False, f'train={train_groups} pseudo-val={val_groups}'); finish(A, out, dry, t0, aborted=True)
    else:
        train_groups = sorted(g for g in gs if gs[g] == 'train'); val_groups = sorted(g for g in gs if gs[g] == 'val'); allowed = {'train', 'val'}
    A.chk('dry_flag_matches_real_guard', bool(dry or man.get('dry') is False), '')
    L = Loader(C, allowed, os.path.join(out, 'audit_access_log.jsonl'))
    X.update(C=C, man=man, dry=dry, train_groups=train_groups, val_groups=val_groups, L=L, P=P, run=run, lock=lock)
    steps = [('manifest_and_sha', s_manifest), ('access_log', s_access), ('load_data', s_load), ('row_counts_strata', s_counts), ('folds', s_folds),
             ('hp_space_trials', s_hp), ('selection_det', s_seldet), ('selection_loc', s_selloc), ('models_and_val_scores', s_models), ('thresholds_h7', s_h7),
             ('flags_and_misc', s_flags), ('refit_mlr', s_refit), ('no_val_leak', s_noleak)]
    for nm, fn in steps: A.section(nm, lambda fn=fn: fn(A, X))
    L.flush()
    finish(A, out, dry, t0)


# ---- 1) manifest, SHA'lar, kilitler
def s_manifest(A, X):
    man = X['man']; P = X['P']; lock = X['lock']; dry = X['dry']
    A.chk('card_sha_frozen', man['card']['sha256'] == CARD_SHA_FROZEN == sha(CARD) and man['adim0']['card_sha256'] == CARD_SHA_FROZEN, f"manifest={man['card']['sha256'][:16]} dosya={sha(CARD)[:16]}")
    lk = man['data']['locks']
    A.chk('manifest_lock_shas', all(lk[k] == sha(os.path.join(ON, LOCKS[k])) for k in LOCKS), {k: (lk[k][:12], sha(os.path.join(ON, LOCKS[k]))[:12]) for k in LOCKS})
    need_code = ['m1b_common.py', 'm1b_clf.py', 'm1b_loc.py', 'baseline_z1.py', 'audit_static.py', 'export_graph.py', 'code_test_m1b.py', 'run_m1b_checks.sh', 'audit_static39.py']
    A.chk('manifest_code_has_required', all(n in man['code'] for n in need_code), [n for n in need_code if n not in man['code']])
    bad = []; self_like = []
    for f, s_ in man['code'].items():
        p_ = os.path.join(ROOT, f)
        if f in ('audit_m1b.py', 'selftest_audit_m1b.py'):          # denetci dosyalari kendi SHA'larini dogrulayamaz; fark bilgi olarak yazilir
            if not os.path.exists(p_) or sha(p_) != s_: self_like.append(f)
            continue
        if not os.path.exists(p_) or sha(p_) != s_: bad.append(f)
    A.chk('manifest_code_sha_current', not bad, f'degisen/eksik: {bad}')
    A.finding('auditor_files_sha_in_manifest', 'INFO', (f"manifest.code icindeki audit_m1b.py / selftest_audit_m1b.py SHA degeri diskteki dosyadan farkli: {self_like} (denetci yeniden yazildiysa beklenir; kosu onayi oncesi manifestin guncel denetciyle yeniden uretilmesi gerekir)." if self_like else "manifest.code icindeki denetci SHA degerleri guncel."))
    if not dry:
        req11 = ['m1b_common.py', 'm1b_clf.py', 'm1b_loc.py', 'code_test_m1b.py', 'run_m1b_checks.sh', 'baseline_z1.py', 'audit_static.py', 'audit_static39.py', 'export_graph.py', 'audit_m1b.py', 'selftest_audit_m1b.py']
        A.chk('real_manifest_code_has_all_11_files', all(f in man['code'] for f in req11), [f for f in req11 if f not in man['code']])
    ann = man['adim0']
    if dry: A.skip('approval_annex_sha', 'dry: onay eki yok (kosu karti §12; kuru kosuda beklenmez)')
    else:
        ap = os.path.join(ON, 'EK_M1b_KOSU_ONAYI.json')
        A.chk('approval_annex_sha', os.path.exists(ap) and ann.get('annex_sha256') == sha(ap), f"manifest={str(ann.get('annex_sha256'))[:16]}")
        A.chk('manifest_mismatches_empty', not ann.get('mismatches'), ann.get('mismatches'))
    outs = man['outputs']; badout = [f for f, s in outs.items() if not os.path.exists(P(f)) or sha(P(f)) != s]
    A.chk('outputs_sha_match_manifest', not badout and len(outs) >= 18, f'uyusmayan: {badout}; n={len(outs)}')
    req = ['manifest.json', 'access_log.jsonl', 'feature_manifest.json', 'hp_space.json', 'folds.json', 'hp_trials.jsonl', 'cv_selection.json', 'oof_scores.npz', 'val_scores.npz', 'baselines.json',
           'thresholds_op.json', 'report_val.json', 'report_strata.json', 'ablation.json', 'sensitivity.json', 'model_clf.joblib', 'model_loc.joblib', 'model_clf.joblib.sha256', 'model_loc.joblib.sha256',
           'model_card.md', 't7.json', 't9_clf.json', 'run_log.jsonl']
    A.chk('card_9_output_files_present', all(os.path.exists(P(f)) for f in req), [f for f in req if not os.path.exists(P(f))])
    ev = [e.get('event') for e in jsonl(P('run_log.jsonl'))]
    A.chk('run_log_complete_no_stop', ev[:1] == ['start'] and ev[-1:] == ['done'] and 'stop' not in ev and all(x in ev for x in ('train_loaded', 'dstar_selected', 'models_written')), ev)
    GIB6 = 6 * 2 ** 30
    A.chk('stop_list_memory_le_6GiB', man.get('peak_memory_bytes', 1e99) <= GIB6 and man.get('peak_memory_after_train_bytes', 1e99) <= GIB6, f"peak={man.get('peak_memory_bytes')} sinir={GIB6}")
    A.chk('no_stop_json', not os.path.exists(P('stop.json')), 'stop.json mevcut: kosu durdu (kart §12 durdurma listesi)')
    if dry: A.skip('stop_list_wallclock_within_approved_budget', 'dry: butce onayi yok')
    else:
        bud = ann.get('budget_s'); A.chk('stop_list_wallclock_within_approved_budget', bud is not None and man.get('wall_clock_s', 1e99) <= bud, f"wall={man.get('wall_clock_s')} butce={bud}")
    wr = [e for e in jsonl(P('run_log.jsonl')) if e.get('event') == 'models_written']; top_ = jl(P('thresholds_op.json'))
    cur = {f: sha(P(f)) for f in ('model_clf.joblib', 'model_loc.joblib')}
    A.chk('model_files_equal_run_log_models_written_and_thresholds_op_sha', len(wr) == 1 and all(wr[0].get(f) == cur[f] for f in cur) and top_.get('model_clf_sha256') == cur['model_clf.joblib'] and top_.get('model_loc_sha256') == cur['model_loc.joblib'],
          f"disk={ {k: v[:12] for k, v in cur.items()} } run_log={ {k: str(wr[0].get(k))[:12] for k in cur} if wr else None } thresholds_op={str(top_.get('model_clf_sha256'))[:12]},{str(top_.get('model_loc_sha256'))[:12]}")
    X['model_shas'] = cur
    mc = [f for f in ('model_clf.joblib', 'model_loc.joblib') if open(P(f + '.sha256')).read().split()[0] != sha(P(f))]
    A.chk('model_sha256_files', not mc, f'uyusmayan: {mc}')
    s = man['seeds']
    A.chk('manifest_seeds', (s['search'], s['cv'], s['bootstrap'], s['k_shuf'], s['l_shuf'], s['hp'], s['subsample']) == (SEARCH_SEED, CV_SEED, BOOT_SEED, KSHUF_SEED, LSHUF_SEED, HP_SEED, SUBSAMPLE_SEED), s)
    st = man['settings']
    if dry:
        A.skip('real_settings_30cfg_5seeds_B1000', f"dry: n_cfg={st['n_cfg']} n_seeds={st['n_seeds']} boot={st['boot']}")
        A.chk('dry_settings_declared', st['dry'] is True and st['n_cfg'] >= 1 and st['n_seeds'] >= 1, st)
    else:
        A.chk('real_settings_30cfg_5seeds_B1000', (st['n_cfg'], st['n_seeds'], st['boot']) == (30, 5, 1000) and s['model_seeds'] == [20261110 + i for i in range(5)] and st['dry'] is False, st)
    X['n_cfg'] = int(st['n_cfg']); X['n_seeds'] = int(st['n_seeds']); X['B'] = int(st['boot'])
    pf = os.path.join(PROJ, 'runs', 'venv_m1_pip_freeze.txt')
    A.info['pip_freeze_sha_manifest'] = man.get('pip_freeze_sha256'); A.info['versions'] = man.get('versions')
    A.chk('env_versions', man['versions']['sklearn'] == '1.7.2' and man['versions']['numpy'] == '2.3.5' and man['versions']['scipy'] == '1.17.0' and man['versions']['python'].startswith('3.12.10'), man['versions'])

# ---- 2) erisim gunlugu
def s_access(A, X):
    C = X['C']; gs = C['group_splits']; P = X['P']; lock = X['lock']; dry = X['dry']; man = X['man']
    acc = jsonl(P('access_log.jsonl')); allowed = {'train'} if dry else {'train', 'val'}
    grp_re = re.compile(r'(?:records|labels_loc_s[ab])_?g(\d+)\.npz$|records_g(\d+)\.npz$|labels_loc_s[ab]_g(\d+)\.npz$')
    bad_split = []; forb = []; opened = collections.defaultdict(set); badsha = []; badmem = []; bad_actual = []; badn1 = []
    exp_groups0 = set(X['train_groups']) | set(X['val_groups'])
    ALLOW = {rel(os.path.join(ON, v)) for v in LOCKS.values()} | {'runs/static_b_0411896d/constants.json', 'runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json', 'feature_schema_1.3.0.json', 'runs/ieee14_strata_v1/report.json'}
    for g_ in exp_groups0:
        for tg, sd in (('sa', 'static_a_0411896d'), ('sb', 'static_b_0411896d')):
            ALLOW.add(f'runs/{sd}/records_g{g_}.npz'); ALLOW.add(f'runs/ieee14_localization_v1/labels_loc_{tg}_g{g_}.npz')
    ms = X['model_shas']
    for e in acc:
        path = e['path']; base = os.path.basename(path); full = os.path.join(PROJ, path)
        if base in FORBIDDEN_BASENAMES or 'labels.json' in path or 'points.json' in path: forb.append(path)
        m = re.search(r'g(\d+)\.npz$', base)
        if m and (base.startswith('records_g') or base.startswith('labels_loc_s')):
            gid = int(m.group(1))
            if gs.get(gid) not in allowed: bad_split.append(f'{path} ({gs.get(gid)})')
            if e.get('split') not in allowed or e.get('split') != gs.get(gid): bad_split.append(f'{path}: log split={e.get("split")}')
            st = 'a' if ('static_a_' in path or '_sa_' in base) else 'b'
            opened[(gid, 'rec' if base.startswith('records') else 'lab', st)] = e
            if base.startswith('records'):
                key = 'static_a_files' if st == 'a' else 'static_b_files'
                if e['sha256'] != lock['sa' if st == 'a' else 'sb'][key].get(base): badsha.append(path)
                if not set(e.get('members', [])) <= ALLOWED_RECORD_MEMBERS: badmem.append((path, sorted(set(e['members']) - ALLOWED_RECORD_MEMBERS)))
            else:
                if e['sha256'] != lock['z1c']['files'].get(base): badsha.append(path)
                if not set(e.get('members', [])) <= ALLOWED_LABEL_MEMBERS: badmem.append((path, sorted(set(e['members']) - ALLOWED_LABEL_MEMBERS)))
            if e.get('role') != 'stat': badmem.append((path, f'rol={e.get("role")}'))
            has = ('model_clf_sha256' in e or 'model_loc_sha256' in e)
            if gid in set(X['val_groups']):
                if not (e.get('model_clf_sha256') == ms['model_clf.joblib'] and e.get('model_loc_sha256') == ms['model_loc.joblib']): badn1.append((path, 'dogrulama girdisi model SHA tasimiyor/uyusmuyor'))
            elif has: badn1.append((path, 'egitim girdisi model SHA tasiyor'))
        # N2: yalniz IZIN LISTESINDEKI yollar (beklenen egitim/dogrulama grup dosyalari + sabit girdiler) karma alinir; digerleri (test/cal, karma, bilinmeyen, '..' iceren) ASLA acilmaz
        if path not in ALLOW or '..' in path: continue
        if os.path.exists(full):
            if sha(full) != e['sha256']: bad_actual.append(path)
        else: bad_actual.append(path + ' (yok)')
    A.chk('access_no_test_cal_group_files', not bad_split, bad_split[:5])
    A.chk('access_no_mixed_files', not forb, forb[:5])
    A.chk('access_no_oracle_members', not badmem, badmem[:5])
    A.chk('access_record_and_labels_loc_sha_equal_lock', not badsha, badsha[:5])
    A.chk('access_logged_sha_equals_file_sha', not bad_actual, bad_actual[:5])
    A.chk('access_val_entries_carry_model_shas_N1', not badn1, badn1[:4])
    wl = {rel(os.path.join(ON, v)) for v in LOCKS.values()} | {'runs/static_b_0411896d/constants.json', 'runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json', 'feature_schema_1.3.0.json', 'runs/ieee14_strata_v1/report.json'}
    unk = [e['path'] for e in acc if not re.search(r'(records_g\d+|labels_loc_s[ab]_g\d+)\.npz$', e['path']) and e['path'] not in wl]
    A.chk('access_only_expected_nongroup_paths', not unk, unk[:5])
    roles = collections.Counter(e.get('role') for e in acc)
    A.finding('access_log_roles_schema_vs_card_4_2_m4', 'INFO', f'Kart §4.2 m4 roller: stat | structural-check; sema ayrica lock ve schema rolleri yaziyor (sayim {dict(roles)}). Kilit/sema dosyalari model verisi degil; ayrisma kosulsuz kabul edildi.')
    A.finding('kappa_id_member_read', 'INFO', 'Kayit uyeleri arasinda kappa_id var (sema A8; kart §5.1 kappa_id girdi degil, model kartina yazilir; §4.2 m5 listesinde adi gecmiyor). Oracle/kahin alani degil; kabul edildi.')
    gre = re.compile(r'(?:records_g|labels_loc_s[ab]_g)(\d+)\.npz$')
    seq = [(1 if int(gre.search(e['path']).group(1)) in set(X['val_groups']) else 0) for e in acc if gre.search(e['path'])]
    A.chk('access_train_files_logged_before_val_files', seq == sorted(seq), 'egitim grup dosyalari (ve sahte-dogrulama icin ayrilan gruplar) dogrulama dosyalarindan once acildi (kart §6.3 rol ayrimi, sema §0)')
    exp_groups = set(X['train_groups']) | set(X['val_groups'])
    need = {(g, t, s) for g in exp_groups for t in ('rec', 'lab') for s in ('a', 'b')}
    A.chk('access_all_expected_group_files_logged', need <= set(opened) and set(opened) <= need, f'eksik={sorted(need - set(opened))[:4]} fazla={sorted(set(opened) - need)[:4]}')
    if not dry:
        A.chk('expected_groups_are_all_train_val', sorted(X['train_groups']) == sorted(g for g in gs if gs[g] == 'train') and len(X['val_groups']) == 18 and
              sorted(X['val_groups']) == sorted(g for g in gs if gs[g] == 'val') and sorted(man['data']['train_groups']) == sorted(X['train_groups']) and sorted(man['data']['val_groups']) == sorted(X['val_groups']),
              f"train={len(X['train_groups'])} val={len(X['val_groups'])}")
    else:
        A.chk('dry_groups_are_train_split', all(gs[g] == 'train' for g in exp_groups) and not (set(X['train_groups']) & set(X['val_groups'])), f"train={X['train_groups']} pseudo-val={X['val_groups']}")
    # kilit, sabit, otorite, sema, strata raporu girdileri
    lk_logged = {os.path.basename(e['path']): e['sha256'] for e in acc if e.get('role') == 'lock'}
    A.chk('access_lock_entries_sha', all(v in lk_logged and lk_logged[v] == sha(os.path.join(ON, v)) for v in LOCKS.values()), {v: (v in lk_logged) for v in LOCKS.values()})
    byp = {e['path']: e for e in acc}
    cpath = 'runs/static_b_0411896d/constants.json'
    A.chk('access_constants_sha_equals_Sb_lock', cpath in byp and byp[cpath]['sha256'] == lock['sb']['static_b_files']['constants.json'] == sha(os.path.join(PROJ, cpath)), '')
    ok_auth = True
    for pth in ('runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json'):
        ok_auth &= pth in byp and byp[pth]['sha256'] == lock['root']['sha256'][pth] == sha(os.path.join(PROJ, pth))
    A.chk('access_authority_split_files_sha_equals_root_lock', ok_auth, '')
    A.chk('access_strata_report_sha_equals_Z1b_lock', 'runs/ieee14_strata_v1/report.json' in byp and byp['runs/ieee14_strata_v1/report.json']['sha256'] == lock['z1b']['files']['report.json'], '')
    A.chk('access_schema_sha', 'feature_schema_1.3.0.json' in byp and byp['feature_schema_1.3.0.json']['sha256'] == sha(SCHEMA_FILE) == man.get('schema_sha', sha(SCHEMA_FILE)), '')
    # bolme otorite capraz kontrol
    auth = {}
    for pth in ('runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json'):
        for r in jl(os.path.join(PROJ, pth)): auth[int(r['group_id'])] = r['split']
    A.chk('group_splits_constants_equal_authority', auth == gs, f'ayrisan grup sayisi={sum(1 for g in gs if auth.get(g) != gs[g])}')
    A.info['n_access_entries'] = len(acc)

# ---- 3) veri
def s_load(A, X):
    C = X['C']; L = X['L']
    A.info['audit_opens_groups'] = dict(train=X['train_groups'], val=X['val_groups'])
    Dt = load_groups(L, X['train_groups'], need_zx=True); X['Dt'] = Dt
    Dv = load_groups(L, X['val_groups'], need_zx=True); X['Dv'] = Dv
    for nm, D in (('train', Dt), ('val', Dv)):
        st = D['struct']
        A.chk(f'{nm}_y_channel_equals_mask_true', st['y_eq_mask_true'], D['struct_bad'][:3])
        A.chk(f'{nm}_y_channel_subset_eligible', st['y_subset_elig'] and st['clean_y_empty'], 'y_channel disi uygun kanal ya da saldirisiz kayitta pozitif')
        A.chk(f'{nm}_record_id_equals_labels_loc', st['rid_equal'], '')
        A.chk(f'{nm}_c_A_matches_family', st['ca_family'], '')
        A.chk(f'{nm}_split_group_fields', st['split_field'] and st['group_field'], '')
        A.chk(f'{nm}_n1_iff_topology_not_base', D['n1_consistent'] and '?' not in set(D['event'].tolist()), '')
        A.chk(f'{nm}_sigma_equals_constants', st.get('sigma_eq_const', True), '')
        A.chk(f'{nm}_clean_means_family_clean', bool(np.all((D['fam'] == 'clean') == ((D['cA'] == 0) & (D['dos'] == 0)))), '')
    A.chk('kappa_and_row_sets_nonempty', Dt['n'] > 0 and Dv['n'] > 0, f"train={Dt['n']} val={Dv['n']}")

def counts_of(D):
    n_a = int((D['stage'] == 0).sum()); n_b = int((D['stage'] == 1).sum()); return n_a, n_b

def s_counts(A, X):
    Dt, Dv = X['Dt'], X['Dv']; P = X['P']; man = X['man']; dry = X['dry']
    for nm, D, f in (('train', Dt, 't9_train.json'), ('val', Dv, None)):
        na, nb = counts_of(D)
        if nm == 'train':
            t9 = jl(P('t9_train.json'))
            A.chk('t9_train_counts_equal_audit', t9['counts']['n_sa'] == na and t9['counts']['n_sb'] == nb and t9['counts']['excluded'] == D['excluded'] and t9['n_rows'] == D['n'], f"audit=({na},{nb}) t9=({t9['counts']['n_sa']},{t9['counts']['n_sb']})")
        else:
            t9 = jl(P('t9_clf.json'))['val']
            A.chk('t9_val_counts_equal_audit', t9['counts']['n_sa'] == na and t9['counts']['n_sb'] == nb and t9['counts']['excluded'] == D['excluded'] and t9['n_rows'] == D['n'], f"audit=({na},{nb}) t9=({t9['counts']['n_sa']},{t9['counts']['n_sb']})")
    if dry:
        A.skip('row_counts_equal_card_4_3', 'dry: gercek kosu sayilari (77.797 / 19.446) kuru kosuda uygulanmaz')
    else:
        na_t, nb_t = counts_of(Dt); na_v, nb_v = counts_of(Dv)
        A.chk('row_counts_equal_card_4_3', (na_t, nb_t, na_v, nb_v) == (8640, 69157, 2160, 17286) and sum(sum(v.values()) for v in Dv['excluded']['b'].values()) == 2154,
              f'train=({na_t},{nb_t}) val=({na_v},{nb_v})')
    # katman sayilari (Z1b ozeti yalniz train/val satirlari)
    rep = jl(STRATA_REPORT); q1 = float.fromhex(rep['k4']['q1_hex']); q2 = float.fromhex(rep['k4']['q2_hex'])
    summ = jl(Z1B_SUMMARY); cols = summ['counts']['columns']
    def cells(D, split):
        c = collections.Counter()
        for i in range(D['n']):
            fam = str(D['fam'][i]); tm = D['tm'][i]
            k4 = int(np.searchsorted(np.array([q1, q2]), tm, side='left')) if (fam in ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3') and np.isfinite(tm)) else -1
            k5p = float(D['dosrate'][i]) if fam == 'D1' else None
            k5k = len(json.loads(str(D['rtu'][i]))) if fam == 'D2' else -1
            c[(split, 'sa' if D['stage'][i] == 0 else 'sb', int(D['band'][i]), 'base' if D['topo'][i] == 'base' else 'n1', fam, k4, k5p, k5k, str(D['event'][i]))] += 1
        return c
    mine_t = cells(Dt, 'train'); mine_v = cells(Dv, 'val')
    def sumcells(split):
        c = collections.Counter()
        for r in summ['counts']['rows']:
            if r[0] != split: continue                              # test/kalibrasyon satirlari okunmaz
            c[(r[0], r[1], int(r[2]), r[3], r[4], int(r[5]), (None if r[6] is None else float(r[6])), int(r[7]), r[8])] = int(r[9])
        return c
    st_t = sumcells('train'); st_v = sumcells('val')
    X['strata_cells'] = (mine_t, mine_v)
    if dry:
        # dry: egitim ve sahte-dogrulama gruplari ikisi de EGITIM bolmesindendir; her katman hucresi Z1b 'train' hucresinin alt kumesi olmali
        mv_as_train = collections.Counter({('train',) + k[1:]: v for k, v in mine_v.items()})
        sub = all(st_t.get(k, -1) >= v for k, v in mine_t.items()) and all(st_t.get(k, -1) >= v for k, v in mv_as_train.items())
        miss = [k for k, v in mine_t.items() if st_t.get(k, -1) < v][:3]
        A.chk('dry_strata_cells_subset_of_Z1b_train_cells', sub, f'ihlal ornek: {miss}')
        A.skip('strata_counts_equal_Z1b_summary_train_val', 'dry: tam esitlik yalniz gercek kosuda (dry satirlari egitim grubu alt kumesidir; yalniz alt kume iliskisi sinandi)')
    else:
        A.chk('strata_counts_equal_Z1b_summary_train', dict(mine_t) == dict(st_t), f'n_mine={sum(mine_t.values())} n_summary={sum(st_t.values())}')
        A.chk('strata_counts_equal_Z1b_summary_val', dict(mine_v) == dict(st_v), f'n_mine={sum(mine_v.values())} n_summary={sum(st_v.values())}')

# ---- 4) katlar
def s_folds(A, X):
    Dt = X['Dt']; P = X['P']; dry = X['dry']; man = X['man']
    use_gid = (not dry) or len(X['train_groups']) >= 6          # sema §0/A1: kuru kosuda >= 6 egitim grubu ise group_id, aksi halde op_id
    X['use_gid'] = use_gid
    cvg = Dt['gid'] if use_gid else np.unique(Dt['op'], return_inverse=True)[1]; X['cvg'] = cvg
    sgk = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=CV_SEED); fold = np.full(Dt['n'], -1, np.int8)
    for k, (tr, te) in enumerate(sgk.split(np.zeros(Dt['n']), Dt['band'], cvg)): fold[np.sort(te)] = k
    X['fold'] = fold; oof = np.load(P('oof_scores.npz'), allow_pickle=False); X['oof'] = oof
    A.chk('folds_reproduce_oof_fold_of_row', bool(np.array_equal(fold, oof['fold_of_row'])), f'ayrisan satir={int(np.sum(fold != oof["fold_of_row"]))}')
    A.chk('oof_row_order_equals_audit', bool(np.array_equal(oof['train_record_id'], Dt['rid']) and np.array_equal(oof['train_group_id'], Dt['gid'])), '')
    fj = jl(P('folds.json'))
    A.chk('folds_json_hashes', fj['fold_of_row_sha256'] == hashlib.sha256(fold.tobytes()).hexdigest() and fj['record_id_sha256'] == hashlib.sha256('\n'.join(Dt['rid'].tolist()).encode('utf-8')).hexdigest(), '')
    A.chk('folds_json_params', fj['n_splits'] == 3 and fj['shuffle'] is True and fj['random_state'] == CV_SEED and fj['n_rows'] == Dt['n'] and fj['n_rows_per_fold'] == [int((fold == k).sum()) for k in range(3)], '')
    single = all(len(set(fold[cvg == g].tolist())) == 1 for g in np.unique(cvg))
    A.chk('group_in_single_fold', single and fj.get('cvgroup_in_single_fold') is True, '')
    if use_gid:
        A.chk('folds_json_fold_of_group', {int(k): v for k, v in fj['fold_of_group'].items()} == {int(g): int(fold[Dt['gid'] == g][0]) for g in np.unique(Dt['gid'])}, '')
        A.chk('cv_group_is_group_id', str(fj.get('cv_group_field')).startswith('group_id'), fj.get('cv_group_field'))
        A.chk('folds_json_band_per_group', {int(k): int(v) for k, v in fj['band_per_group'].items()} == {int(g): int(Dt['band'][Dt['gid'] == g][0]) for g in np.unique(Dt['gid'])}, '')
    else:
        A.chk('dry_cv_group_adaptation_declared', 'op_id' in str(fj.get('cv_group_field')), 'dry (<6 egitim grubu): sema A1 cvgroup=op_id; kartin group_id kuralindan ayrisma yalniz kuru kosuda ve beyanli')

# ---- 5) hp_space ve hp_trials
def s_hp(A, X):
    P = X['P']; n_cfg = X['n_cfg']; n_seeds = X['n_seeds']; dry = X['dry']
    hs = jl(P('hp_space.json')); X['hs'] = hs
    A.chk('hp_space_arms_k', hs['arms_k'] == SPACE_K and hs['n_cfg'] == n_cfg, hs['arms_k'])
    ok = True; det = []
    for sp in SPACE_K:
        mine = draw_space(sp, 30); rec = hs['spaces'][sp]
        if len(rec) != n_cfg or (not dry and len(rec) != 30): ok = False; det.append(f'{sp}: n={len(rec)}')
        for i, c in enumerate(rec):
            if i >= 30 or not same_cfg(mine[i], c): ok = False; det.append(f'{sp}[{i}] ayrisiyor')
    A.chk('hp_space_regenerated', ok, det[:5])
    A.chk('hp_space_view_to_space', hs['view_to_space'] == ARM_SPACE, '')
    hpt = jsonl(P('hp_trials.jsonl')); X['hpt'] = hpt
    cnt = collections.Counter((r['stage'], r['arm']) for r in hpt); bad = []
    arms_all = ARMS_DET + LOC_ARMS
    for arm in arms_all:
        rows = [r for r in hpt if r['stage'] == 'cv_search' and r['arm'] == arm]
        got = sorted((r['config_index'], r['fold']) for r in rows); exp = [(i, f) for i in range(n_cfg) for f in range(3)]
        if got != exp or any(r['seed'] != SEARCH_SEED for r in rows): bad.append(f'{arm}: cv_search {len(rows)} satir')
        sp = ARM_SPACE.get(arm, arm)
        for r in rows:
            if not same_cfg(r['config'], hs['spaces'][sp][r['config_index']]): bad.append(f'{arm}: config_index {r["config_index"]} hp_space ile ayni degil'); break
        rf = sorted(r['seed'] for r in hpt if r['stage'] == 'refit' and r['arm'] == arm)
        if rf != [20261110 + i for i in range(n_seeds)]: bad.append(f'{arm}: refit tohumlari {rf}')
    A.chk('hp_trials_30cfg_x3folds_per_learned_arm_and_refit_seeds', not bad, bad[:6])
    for st, nm in (('ablation_fit', 4), ('kshuf_fit', 1), ('lshuf_fit', 1)):
        A.chk(f'hp_trials_{st}_count', sum(v for (s_, a_), v in cnt.items() if s_ == st) == nm, {k: v for k, v in cnt.items() if k[0] == st})
    A.chk('hp_trials_stages_allowed', set(r['stage'] for r in hpt) <= {'cv_search', 'refit', 'ablation_fit', 'kshuf_fit', 'lshuf_fit'}, '')
    A.chk('hp_trials_total_rows', len(hpt) == len(arms_all) * n_cfg * 3 + len(arms_all) * n_seeds + 6, f'{len(hpt)} vs {len(arms_all) * n_cfg * 3 + len(arms_all) * n_seeds + 6}')

# ---- 6) S_det ve secim
def sdet_fold(sc, te, clean, core_sp1, spstar):
    cl = te & clean; co = te & core_sp1; cs = te & clean & spstar
    if not cl.any() or not co.any() or not cs.any(): return None
    thr = qhigher(sc[cl], 0.95)
    cap = float(np.mean(sc[co] >= thr)); fa = float(np.mean(sc[cs] >= thr))
    return dict(s_det=cap - fa, thr=thr, capture=cap, fa=fa)

def train_pops(D):
    dof = D['mask'][:, :82].sum(axis=1) - 27
    clean = (D['cA'] == 0) & (D['dos'] == 0); core = np.isin(D['fam'], CORE); sp1 = D['sp'] == 1
    return dict(clean=clean, core=core, core_sp1=core & sp1, dof=dof)

def s_seldet(A, X):
    Dt = X['Dt']; oof = X['oof']; fold = X['fold']; cv = jl(X['P']('cv_selection.json')); X['cv'] = cv; hs = X['hs']; n_cfg = X['n_cfg']
    F = build_feats(Dt, X['C'], with_h=False); X['Ft'] = F
    pp = train_pops(Dt); spstar = spstar_of(Dt, F, pp['dof']); pp['spstar'] = spstar; X['pp'] = pp
    A.chk('cv_no_val_flag', cv.get('validation_values_present') is False, '')
    b_rows = Dt['stage'] == 1
    A.chk('stealth_pass_equals_spstar_train_Sb', bool(np.all((Dt['sp'][b_rows] == 1) == spstar[b_rows])), f"uyusmayan satir={int(np.sum((Dt['sp'][b_rows] == 1) != spstar[b_rows]))} (kayitli stealth_pass vs J<chi2.ppf(.99,dof) & top1<3; sema §10 uyum 1.0000)")
    mine = {}; bad = []; perfold_rows = {}
    for arm in ARMS_DET:
        S = oof['det__' + arm]; sp = ARM_SPACE[arm]; cfgs = []
        A.chk(f'oof_{arm}_shape_finite', S.shape == (n_cfg, Dt['n']) and bool(np.all(np.isfinite(S))), S.shape)
        for ci in range(n_cfg):
            pf = [sdet_fold(S[ci], fold == k, pp['clean'], pp['core_sp1'], spstar) for k in range(3)]
            ok = [x for x in pf if x is not None]
            sd = float(np.mean([x['s_det'] for x in ok])) if ok else None
            lab = pp['clean'] | pp['core']; auc = None
            if len(np.unique(pp['core'][lab])) == 2: auc = float(roc_auc_score(pp['core'][lab], S[ci][lab]))
            cfgs.append(dict(index=ci, s_det=sd, auc=auc, n_skip=3 - len(ok), per_fold=pf))
            for k in range(3): perfold_rows[(arm, ci, k)] = pf[k]
        mine[arm] = cfgs
        rec = cv['detector'][arm]['configs']
        for ci in range(n_cfg):
            r = rec[ci]; m = cfgs[ci]
            if not (close(r['s_det'], m['s_det'], TJ) and close(r['auc'], m['auc'], TJ) and r['n_folds_skipped'] == m['n_skip'] and same_cfg(r['config'], hs['spaces'][sp][ci])): bad.append(f'{arm}[{ci}] s_det/auc/skip/config')
            for k in range(3):
                a_, b_ = r['per_fold'][k], m['per_fold'][k]
                if (a_ is None) != (b_ is None) or (a_ is not None and not all(close(a_[f], b_[f], TJ) for f in ('s_det', 'thr', 'capture', 'fa'))): bad.append(f'{arm}[{ci}] kat {k}')
    A.chk('s_det_recomputed_equals_cv_selection', not bad, bad[:6])
    # hp_trials ile tutarlilik
    bt = []
    for r in X['hpt']:
        if r['stage'] == 'cv_search' and r['arm'] in ARMS_DET:
            m = perfold_rows[(r['arm'], r['config_index'], r['fold'])]
            if (m is None) != (r.get('s_det_fold') is None) or (m is not None and not (close(m['s_det'], r['s_det_fold'], TJ) and close(m['thr'], r['thr_fold'], TJ) and close(m['capture'], r['capture_fold'], TJ) and close(m['fa'], r['fa_fold'], TJ))): bt.append((r['arm'], r['config_index'], r['fold']))
            nte = int((fold == r['fold']).sum())
            if r['n_test'] != nte or r['n_train'] != Dt['n'] - nte: bt.append(('n', r['arm'], r['fold']))
    A.chk('hp_trials_fold_metrics_equal_recomputed', not bt, bt[:5])
    # secim kurali: kol ici
    sel = {}
    for arm in ARMS_DET:
        sp = ARM_SPACE[arm]
        key = lambda m: (-rk(m['s_det']), -rk(m['auc']), tuple(round(x, 12) if isinstance(x, float) else x for x in simplicity(sp, hs['spaces'][sp][m['index']])), m['index'])
        best = sorted(mine[arm], key=key)[0]; sel[arm] = best
    badsel = [arm for arm in ARMS_DET if cv['detector'][arm]['best_index'] != sel[arm]['index']]
    A.chk('selection_best_config_per_arm', not badsel, f'ayrisan kollar: {badsel}')
    cand = sorted(CAND_ORDER, key=lambda a: (-rk(sel[a]['s_det']), -rk(sel[a]['auc']), CAND_ORDER.index(a), sel[a]['index']))[0]
    ds = cv['dstar']; X['sel_det'] = sel; X['dstar_mine'] = cand
    A.chk('selection_dstar_arm_and_config', ds['arm'] == cand and ds['index'] == sel[cand]['index'] and close(ds['s_det'], sel[cand]['s_det'], TJ) and ds['seed'] == SEARCH_SEED, f"mine={cand}[{sel[cand]['index']}] kayit={ds['arm']}[{ds['index']}]")
    A.chk('selection_candidates_best_table', all(cv['candidates_best'][a_]['index'] == sel[a_]['index'] for a_ in CAND_ORDER) and set(cv['candidates_best']) == set(CAND_ORDER), '')
    A.chk('selection_candidate_flags', all(cv['detector'][a_]['candidate'] == (a_ in CAND_ORDER) for a_ in ARMS_DET), '')
    A.chk('selection_dstar_topology_flag_A_M1_9', ds['topology_id_is_input'] == (ARM_VIEW[cand] == 'V-full') and ((ARM_VIEW[cand] == 'V-full') or ds.get('note_A_M1_9')), f"view={ARM_VIEW[cand]} flag={ds['topology_id_is_input']} note={ds.get('note_A_M1_9')}")
    oq = []
    for arm in ARMS_DET:
        S = oof['det__' + arm][sel[arm]['index']]; q = qhigher(S[pp['clean']], 0.95)
        if not close(q, cv['detector'][arm]['oof_thr_q95_selected'], TJ): oq.append(arm)
    A.chk('oof_thr_q95_selected_recomputed', not oq, oq)
    # tie kurallari (kuru gozlem): beraberlik sayisi
    ties = sum(1 for arm in ARMS_DET for m in mine[arm] if m is not sel[arm] and rk(m['s_det']) == rk(sel[arm]['s_det']) and rk(m['auc']) == rk(sel[arm]['auc']))
    A.info['detector_exact_ties_in_key'] = ties
    # taban esikleri (egitim temiz): B-J != 700
    bs, dof = base_scores(F, Dt)
    clean = pp['clean']; Dz = Dt
    Ftel = build_feats_tel_only(Dt, X['C'], clean)
    bs['B-TEL'] = Ftel
    thr_tr = {k: qhigher(bs[k][clean], 0.95) for k in ('B-J', 'B-LNR', 'B-MASKCNT')}
    thr_tr['B-TEL'] = qhigher(Ftel[clean], 0.95)
    X['thr_train_base'] = thr_tr
    A.chk('base_train_thresholds_q95_recomputed', all(close(thr_tr[k], cv['base_train_thresholds_q95'][k], TJ) for k in thr_tr) and set(cv['base_train_thresholds_q95']) == set(thr_tr), {k: (thr_tr[k], cv['base_train_thresholds_q95'].get(k)) for k in thr_tr})
    A.chk('stop_list_BJ_train_threshold_not_700', thr_tr['B-J'] != 700.0, thr_tr['B-J'])
    A.chk('stop_list_no_nan_inf_in_train_features', bool(all(np.all(np.isfinite(v)) for v in F['cols'].values())), '')
    A.info['dstar_mine'] = f"{cand}[{sel[cand]['index']}]"

def build_feats_tel_only(D, C, rows):
    """B-TEL yalniz secili satirlar (egitim temiz) icin; diger satirlar NaN (kullanilmaz)."""
    idx = np.flatnonzero(rows); sub = dict(D); out = np.full(D['n'], np.nan)
    sub = {k: (v[idx] if isinstance(v, np.ndarray) and len(v) == D['n'] else v) for k, v in D.items()}; sub['n'] = len(idx)
    h = h_rows(sub, C); z = sub['z']; SIG = C['SIG']; mask = sub['mask']; vals = []
    for bus in (0, 7):
        j = int(C['GEN_TEL'][bus]); cp, cq = 82 + j, 87 + j
        vals.append(np.where(mask[:, cp], np.abs(h[:, 14 + bus] - z[:, cp]) / SIG[cp], 0.0)); vals.append(np.where(mask[:, cq], np.abs(h[:, 28 + bus] - z[:, cq]) / SIG[cq], 0.0))
    out[idx] = np.max(np.stack(vals, 1), axis=1); return out

# ---- 7) yerellestirici OOF ve secim
def s_selloc(A, X):
    Dt = X['Dt']; oof = X['oof']; fold = X['fold']; cv = X['cv']; hs = X['hs']; n_cfg = X['n_cfg']; C = X['C']; pp = X['pp']
    elig = Dt['mask'] & C['ATTACKABLE'][None, :]; X['elig_t'] = elig
    atk = Dt['cA'] == 1
    # S_loc satirlari: cekirdek & sp=1 kayitlarin uygun WLS kanallari, kayit-buyuk
    rows = pp['core_sp1']; ri, ci = np.nonzero(elig[:, :82] & rows[:, None]); y = Dt['y'][ri, ci]
    ok = (np.array_equal(oof['locS_rec'], ri) and np.array_equal(oof['locS_chan'], ci) and np.array_equal(oof['locS_y'], y) and np.array_equal(oof['locS_fold'], fold[ri]))
    A.chk('locS_rows_reproduced_independently', bool(ok), f'audit n={len(ri)} kayit n={len(oof["locS_rec"])}')
    mine = {}; bad = []; bt = []
    hp_ap = {(r['arm'], r['config_index'], r['fold']): r for r in X['hpt'] if r['stage'] == 'cv_search' and r['arm'] in LOC_ARMS}
    for arm in LOC_ARMS:
        S = oof['loc__' + arm]; cfgs = []; fo = fold[ri]
        for k in range(n_cfg):
            aps = []
            for f in range(3):
                m = fo == f
                aps.append(float(average_precision_score(y[m], S[k][m].astype(np.float32))) if m.any() and y[m].any() else None)
            s_loc = float(average_precision_score(y, S[k].astype(np.float32))) if y.any() else None          # kart §6.3 m3 / sema §4 A2: BIRLESTIRILMIS OOF uzerinde TEK AP
            cfgs.append(dict(index=k, s_loc=s_loc, aps=aps)); rec = cv['localizer'][arm]['configs'][k]
            if not (close(rec['s_loc'], s_loc, TJ) and all(close(a_, b_, TJ) for a_, b_ in zip(rec['ap_by_fold'], aps)) and same_cfg(rec['config'], hs['spaces'][arm][k])): bad.append(f'{arm}[{k}]')
            for f in range(3):
                r = hp_ap.get((arm, k, f))
                if r is None or not close(r['ap_fold'], aps[f], TJ): bt.append((arm, k, f))
        mine[arm] = cfgs
    A.chk('s_loc_pooled_AP_recomputed_equals_cv_selection', not bad, bad[:5])
    A.chk('hp_trials_loc_ap_fold_equals_recomputed_descriptive', not bt, bt[:5])
    for arm in LOC_ARMS:
        A.chk(f'oof_{arm}_finite', bool(np.all(np.isfinite(oof['loc__' + arm]))) and oof['loc__' + arm].shape == (n_cfg, len(ri)), '')
    def simp(arm, k): return tuple(round(x, 12) if isinstance(x, float) else x for x in simplicity(arm, hs['spaces'][arm][k]))
    sel = {}
    for arm in LOC_ARMS: sel[arm] = sorted(mine[arm], key=lambda m: (-rk(m['s_loc']), simp(arm, m['index']), m['index']))[0]
    A.chk('selection_loc_best_config_per_arm', all(cv['localizer'][a_]['best_index'] == sel[a_]['index'] for a_ in LOC_ARMS), {a_: (cv['localizer'][a_]['best_index'], sel[a_]['index']) for a_ in LOC_ARMS})
    lstar = sorted(LOC_ARMS, key=lambda a_: (-rk(sel[a_]['s_loc']), LOC_ARMS.index(a_), sel[a_]['index']))[0]
    A.chk('selection_lstar', cv['localizer']['lstar'] == lstar and cv['localizer']['lstar_index'] == sel[lstar]['index'] and close(cv['localizer']['lstar_s_loc'], sel[lstar]['s_loc'], TJ), f"mine={lstar}[{sel[lstar]['index']}] kayit={cv['localizer']['lstar']}[{cv['localizer']['lstar_index']}]")
    fm_mean = {a_: [float(np.mean([x for x in c['aps'] if x is not None])) if any(x is not None for x in c['aps']) else None for c in mine[a_]] for a_ in LOC_ARMS}
    A.info['s_loc_foldmean_descriptive_only'] = fm_mean
    X['lstar_mine'] = lstar; X['sel_loc'] = sel
    # loc_prep sayilari
    lp = cv['loc_prep']; ar = np.flatnonzero(atk)
    n_rows = int(elig[ar].sum()); n_pos = int((Dt['y'][ar] & elig[ar]).sum())
    neg = (elig[ar] & ~Dt['y'][ar]).sum(axis=1); pos = (elig[ar] & Dt['y'][ar]).sum(axis=1)
    n_search = int((pos + np.minimum(neg, 30)).sum())
    A.chk('loc_prep_counts', lp['n_atk'] == len(ar) and lp['n_rows'] == n_rows and lp['n_pos'] == n_pos and lp['n_S_rows'] == len(ri) and lp['n_search_rows'] == n_search and lp['n_pos_search'] == n_pos,
          f"audit: atk={len(ar)} rows={n_rows} pos={n_pos} S={len(ri)} search={n_search}; kayit={lp}")
    X['atk'] = atk; X['lp_n_rows'] = n_rows

# ---- 8) modeller ve dogrulama skorlari
def s_models(A, X):
    P = X['P']; C = X['C']; Dv = X['Dv']; dry = X['dry']
    mc = joblib.load(P('model_clf.joblib')); ml = joblib.load(P('model_loc.joblib')); X['mc'] = mc; X['ml'] = ml
    A.chk('models_schema_and_card', mc['schema'] == 'm1b_model_clf/1' and ml['schema'] == 'm1b_model_loc/1' and mc['card_sha256'] == CARD_SHA_FROZEN == ml['card_sha256'] and mc['sklearn_version'] == '1.7.2', '')
    A.chk('model_dstar_matches_selection', mc['dstar_arm'] == X['dstar_mine'] == mc['dstar']['arm'] and mc['dstar']['seed'] == SEARCH_SEED and same_cfg(mc['dstar']['config'], X['hs']['spaces'][ARM_SPACE[X['dstar_mine']]][X['sel_det'][X['dstar_mine']]['index']]), f"model={mc['dstar_arm']} mine={X['dstar_mine']}")
    A.chk('model_arm_configs_equal_selected', all(same_cfg(mc['arms'][a_][SEARCH_SEED]['config'], X['hs']['spaces'][ARM_SPACE[a_]][X['sel_det'][a_]['index']]) for a_ in ARMS_DET) and all(sorted(mc['arms'][a_]) == [20261110 + i for i in range(X['n_seeds'])] for a_ in ARMS_DET), '')
    A.chk('model_loc_lstar_matches_selection', ml['lstar'] == X['lstar_mine'] and ml['lstar_entry']['seed'] == SEARCH_SEED and same_cfg(ml['lstar_entry']['config'], X['hs']['spaces'][ml['lstar']][X['sel_loc'][ml['lstar']]['index']]) and
          all(same_cfg(ml['arms'][a_][SEARCH_SEED]['config'], X['hs']['spaces'][a_][X['sel_loc'][a_]['index']]) for a_ in LOC_ARMS), f"model={ml['lstar']} mine={X['lstar_mine']}")
    F = build_feats(Dv, C, with_h=True); X['Fv'] = F
    A.chk('val_h_consistency_1e-8', F['h_vs_zr'] <= 1e-8, F['h_vs_zr'])
    A.chk('val_features_finite_after_rule', bool(all(np.all(np.isfinite(v)) for k, v in F['cols'].items() if not (k.startswith('z_over_sigma[') and int(k[len('z_over_sigma['):-1]) >= 82))), 'eksik telemetri z/sigma NaN kalir (kural: olceklemeden sonra 0)')
    fm = jl(P('feature_manifest.json')); vn = view_names(F, C)
    ok = vn['V-res'] == fm['views']['V-res'] and vn['V-full'] == fm['views']['V-full'][:-1] and vn['V-z'] == fm['views']['V-z'] and vn['V-mask'] == fm['views']['V-mask']
    A.chk('feature_names_equal_manifest_views', ok, '')
    A.chk('feature_manifest_allow_forbid', set(fm['schema_allow']) == set(jl(SCHEMA_FILE)['allow']) if 'allow' in jl(SCHEMA_FILE) else True, '')
    vs = np.load(P('val_scores.npz'), allow_pickle=False); X['vs'] = vs
    A.chk('val_row_order_equals_audit', bool(np.array_equal(vs['val_record_id'], Dv['rid']) and np.array_equal(vs['val_group_id'], Dv['gid'])), '')
    bs, dof = base_scores(F, Dv); bs['B-TEL'] = F['tel']; X['dof_v'] = dof
    scores = dict(bs); worst = {}
    entries = {a_: mc['arms'][a_][SEARCH_SEED] for a_ in ARMS_DET}
    for a_, e in entries.items(): scores[a_] = score_entry(e, F, Dv)
    scores['D*'] = score_entry(mc['dstar'], F, Dv); scores['K-SHUF'] = score_entry(mc['k_shuf'], F, Dv)
    # sutun listesi, vocab uyumu
    colok = True
    for a_, e in list(entries.items()) + [('D*', mc['dstar']), ('K-SHUF', mc['k_shuf'])]:
        base = [c for c in e['columns'] if not c.startswith('topo_onehot[')]; topo = [c for c in e['columns'] if c.startswith('topo_onehot[')]
        if e['view'] == 'V-full':
            colok &= base == fm['views']['V-full'][:-1] and topo == [f'topo_onehot[{v}]' for v in e['topo_vocab']] and list(e['topo_vocab']) == sorted(e['topo_vocab'])
        else: colok &= base == fm['views'][e['view']] and not topo
    A.chk('model_columns_and_topology_input_rule', bool(colok), 'topo_onehot yalniz V-full kollarinda; sutunlar manifest gorunumleriyle ayni')
    bad = []
    for nm, s_ in scores.items():
        d = float(np.max(np.abs(s_ - vs['det__' + nm].astype(float)))); worst[nm] = d
        if not d <= SCORE_TOL: bad.append((nm, d))
    A.chk('val_scores_reproduced_from_frozen_models_and_independent_features', not bad, f'SCORE_TOL={SCORE_TOL} (bit esit); sapma: {bad[:6]}; en buyuk: {max(worst.values()):.3e}')
    A.info['val_score_max_abs_diff'] = {k: float(v) for k, v in worst.items()}
    # tohum yeniden uydurma satirlari: her tohumun girdisi yeniden puanlanir; val_scores'taki <kol>__s<tohum> ile bit esit; LR/HGB (n_train <= 200000) tohumdan bagimsiz (A21)
    ident = {}; seedbad = []; thr_rows = 200000
    for a_ in ARMS_DET:
        base = scores[a_]; ident[a_] = []
        for sd in sorted(mc['arms'][a_]):
            e = mc['arms'][a_][sd]; sc_ = score_entry(e, F, Dv)
            if sd != SEARCH_SEED:
                key = f'det__{a_}__s{sd}'
                if key not in vs.files or float(np.max(np.abs(sc_ - vs[key].astype(float)))) > SCORE_TOL: seedbad.append((a_, sd, 'val_scores'))
            if e['kind'] in ('lr', 'gb') and e['fit_info']['n_train'] <= thr_rows: ident[a_].append(bool(np.max(np.abs(sc_ - base)) == 0.0))
    A.chk('seed_refit_scores_equal_val_scores_npz', not seedbad, seedbad[:4])
    A.chk('lr_hgb_seed_identity_on_val', all(all(v) for v in ident.values()), ident)
    rec_id = X['cv']['seed_identity']; ok_rec = (all(all(v) for v in mc['seed_identity'].values()) and all(all(v) for v in rec_id['detector_lr_gb'].values())
                                                 and all(len(v) == X['n_seeds'] for v in rec_id['detector_lr_gb'].values()))
    A.chk('seed_identity_recorded_true_detectors', ok_rec, rec_id['detector_lr_gb'])
    X['seed_ident'] = ident
    # ablation girdileri (sema §3/§7): ham sutun adlari entry['columns']; J_incl_virtual: logJ yerine sanal-dahil biçim
    abl_bad = {}
    for k_, e in mc['ablations'].items():
        Fx = F
        if e.get('logJ_variant') == 'incl':
            Fx = dict(F); Fx['cols'] = dict(F['cols']); m82 = Dv['mask'][:, :82]
            Fx['cols']['logJ'] = np.log1p(np.sum(np.where(m82, (F['r0'] / C['SIG'][:82]) ** 2, 0.0), axis=1))
        s_ = score_entry(e, Fx, Dv); d = float(np.max(np.abs(s_ - vs['det__ABL-' + k_].astype(float)))); scores['ABL-' + k_] = s_
        if not d <= SCORE_TOL: abl_bad[k_] = d
    A.chk('val_ablation_scores_reproduced', not abl_bad, abl_bad)
    ab_ok = (('logJ' not in mc['ablations']['noJ']['columns']) and not any(c.startswith('teldiff') for c in mc['ablations']['no_teldiff']['columns']) and not any(c.startswith('topo_onehot[') for c in mc['ablations']['no_topo']['columns'])
             and all(same_cfg(mc['ablations'][k_]['config'], X['hs']['spaces']['GB'][X['sel_det']['M-GB-full']['index']]) for k_ in mc['ablations']) and same_cfg(mc['k_shuf']['config'], X['hs']['spaces']['GB'][X['sel_det']['M-GB-full']['index']]))
    A.chk('ablations_and_kshuf_use_selected_M_GB_full_config', ab_ok, '')
    hpt = X['hpt']; rb = []
    for a_ in ARMS_DET:
        for r in hpt:
            if r['stage'] == 'refit' and r['arm'] == a_ and r['config_index'] != X['sel_det'][a_]['index']: rb.append((a_, r['seed']))
    for a_ in LOC_ARMS:
        for r in hpt:
            if r['stage'] == 'refit' and r['arm'] == a_ and r['config_index'] != X['sel_loc'][a_]['index']: rb.append((a_, r['seed']))
    gi = X['sel_det']['M-GB-full']['index']
    rb += [(r['arm'], 'kshuf/abl') for r in hpt if r['stage'] in ('ablation_fit', 'kshuf_fit') and r['config_index'] != gi]
    rb += [(r['arm'], 'lshuf') for r in hpt if r['stage'] == 'lshuf_fit' and r['config_index'] != X['sel_loc']['L-RES-GB']['index']]
    A.chk('hp_trials_refit_rows_use_selected_config', not rb, rb[:5])
    mcard = open(P('model_card.md'), encoding='utf-8').read()
    A.chk('model_card_matches_selection', f"D*: {X['dstar_mine']} (config {X['sel_det'][X['dstar_mine']]['index']}" in mcard and f"L*: {X['lstar_mine']}" in mcard and f"scikit-learn {man_v(X)}" in mcard, mcard[:300].replace(chr(10), ' '))
    # tahminci hiperparametreleri kart §8 sabitleriyle (tum girdiler)
    allent = [(a_, sd, e) for a_ in ARMS_DET for sd, e in mc['arms'][a_].items()] + [('D*', e['seed'], e) for e in [mc['dstar']]] + [('K-SHUF', mc['k_shuf']['seed'], mc['k_shuf'])] +              [('ABL-' + k_, e['seed'], e) for k_, e in mc['ablations'].items()] + [(a_, sd, e) for a_ in LOC_ARMS for sd, e in ml['arms'][a_].items()] + [('L-SHUF', ml['l_shuf']['seed'], ml['l_shuf']), ('L*', ml['lstar_entry']['seed'], ml['lstar_entry'])]
    pbad = []; mlp_info = {'n_fit': 0, 'hit_max_epochs': 0, 'not_converged': 0}
    for nm, sd, e in allent:
        est = e['estimator']; pr = est.get_params(); c = e['config']; ok = (e['seed'] == sd)
        if e['kind'] == 'lr':
            ok &= close(pr['C'], c['C'], TJ) and pr['penalty'] == 'l2' and pr['solver'] == 'lbfgs' and pr['max_iter'] == 5000 and pr['tol'] == 1e-6 and pr['class_weight'] == 'balanced'
        elif e['kind'] == 'gb':
            ok &= (pr['loss'] == 'log_loss' and close(pr['learning_rate'], c['learning_rate'], TJ) and pr['max_iter'] == c['max_iter'] and pr['max_leaf_nodes'] == c['max_leaf_nodes'] and pr['max_depth'] == c['max_depth']
                   and pr['min_samples_leaf'] == c['min_samples_leaf'] and close(pr['l2_regularization'], c['l2_regularization'], TJ) and pr['max_bins'] == 255 and pr['early_stopping'] is False
                   and pr['class_weight'] == (None if nm in ('L-RES-GB', 'L-SHUF') or (nm == 'L*' and e['view'] == 'channel-features') else 'balanced') and pr['random_state'] == sd)
        else:
            ok &= (tuple(pr['hidden_layer_sizes']) == tuple(c['hidden_layer_sizes']) and pr['activation'] == 'relu' and pr['solver'] == 'adam' and close(pr['alpha'], c['alpha'], TJ) and pr['batch_size'] == 256
                   and close(pr['learning_rate_init'], c['learning_rate_init'], TJ) and pr['early_stopping'] is False)
            fi = e['fit_info']; mlp_info['n_fit'] += 1; mlp_info['hit_max_epochs'] += int(bool(fi.get('hit_max_epochs'))); mlp_info['not_converged'] += int(not fi.get('converged'))
            rows_ = np.arange(X['Dt']['n']) if e['kind'] == 'mlp' else np.flatnonzero(X['Dt']['cA'] == 1)
            itr, ite = next(GroupShuffleSplit(n_splits=1, test_size=0.1, random_state=sd).split(np.zeros(len(rows_)), groups=X['cvg'][rows_]))
            ok &= (fi['n_train'] == len(rows_) and fi['n_inner_train'] == len(itr) and fi['n_inner_stop'] == len(ite))      # kart §8: GroupShuffleSplit(test_size=0.1, random_state=tohum), group_id (kuru: cvgroup)
        if not ok: pbad.append((nm, sd))
    A.chk('model_estimator_params_equal_card_8_and_inner_split', not pbad, pbad[:6])
    A.info['mlp_fits'] = mlp_info
    X['scores'] = scores
    # yerellestirici skorlari
    elig, ri, ci, Xc = chan_rows(Dv, F, C); n = Dv['n']
    A.chk('val_loc_elig_equals_logged', bool(np.array_equal(elig, vs['loc_elig'])), '')
    LS = {}
    LS['L-LNR'] = np.zeros((n, 92), np.float32); LS['L-LNR'][:, :82] = F['absr']
    cA1 = Dt_atk_prior(X); LS['L-PRIOR'] = (cA1[None, :] * elig).astype(np.float32)
    A.chk('L_PRIOR_frequency_recomputed_equals_model', bool(np.max(np.abs(ml['l_prior'] - cA1)) <= TJ), f'max fark {float(np.max(np.abs(ml["l_prior"] - cA1))):.2e}')
    g = ml['arms']['L-RES-GB'][SEARCH_SEED]
    LS['L-RES-GB'] = loc_matrix(elig, ri, ci, g['estimator'].decision_function(Xc.astype(np.float64)), n)
    gs_ = ml['l_shuf']; LS['L-SHUF'] = loc_matrix(elig, ri, ci, gs_['estimator'].decision_function(Xc.astype(np.float64)), n)
    m = ml['arms']['L-MULTI'][SEARCH_SEED]
    raw = raw_design(m, F, Dv); Xs = (raw - m['scaler_mean']) / m['scaler_std']; Xs[np.isnan(Xs)] = 0.0
    a_ = Xs.astype(np.float32); Lm = len(m['estimator'].coefs_)
    for i, (W_, b_) in enumerate(zip(m['estimator'].coefs_, m['estimator'].intercepts_)):
        a_ = a_ @ W_ + b_
        if i < Lm - 1: a_ = np.maximum(a_, 0)
    LS['L-MULTI'] = np.where(elig, a_, 0).astype(np.float32)
    badl = []; wl = {}
    for nm, s in LS.items():
        d = float(np.max(np.abs(s.astype(np.float64) - vs['loc__' + nm].astype(np.float64)))); wl[nm] = d
        if not d <= SCORE_TOL: badl.append((nm, d))
    A.chk('val_loc_scores_reproduced', not badl, f'SCORE_TOL={SCORE_TOL}; sapma {badl}; ' + str(wl))
    A.info['val_loc_max_abs_diff'] = wl
    A.chk('model_loc_g1_region_and_chan_cols', list(ml['g1_channels']) == [int(x) for x in C['G1_CHANNELS']] == [0, 14, 28, 42, 43, 62, 63, 82, 87] and list(ml['l_region']) == list(ml['g1_channels']) and len(ml['chan_cols']) == 24, '')
    X['LS'] = LS; X['elig_v'] = elig
    l_res_gb_seed_check(A, X)
    # K-SHUF / L-SHUF permutasyon yeniden uretimi (hp_trials beyanlari)
    Dt = X['Dt']; rng = np.random.default_rng(KSHUF_SEED); ys = Dt['cA'].copy()
    for gid in np.unique(Dt['gid']):
        rws = np.flatnonzero(Dt['gid'] == gid); ys[rws] = Dt['cA'][rws][rng.permutation(len(rws))]
    kf = [r for r in X['hpt'] if r['stage'] == 'kshuf_fit'][0]
    A.chk('K_SHUF_permutation_reproduced', close(kf['perm_agree_with_true_fraction'], float(np.mean(ys == Dt['cA'])), TJ) and kf['rng_seed'] == KSHUF_SEED, f"audit={float(np.mean(ys == Dt['cA'])):.6f} kayit={kf['perm_agree_with_true_fraction']:.6f}")
    rng = np.random.default_rng(LSHUF_SEED); Y = Dt['y'].copy(); atk = np.flatnonzero(Dt['cA'] == 1); Yp = Y.copy()
    for gid in np.unique(Dt['gid']):
        rws = atk[Dt['gid'][atk] == gid]
        if len(rws): Yp[rws] = Y[rws][rng.permutation(len(rws))]
    el = X['elig_t'][atk]; frac = float(Yp[atk][el].mean())
    lf = [r for r in X['hpt'] if r['stage'] == 'lshuf_fit'][0]
    A.chk('L_SHUF_permutation_reproduced', close(lf['shuffled_positive_fraction'], frac, TJ) and lf['rng_seed'] == LSHUF_SEED, f"audit={frac:.6f} kayit={lf['shuffled_positive_fraction']:.6f}")


def l_res_gb_seed_check(A, X):
    """A21: L-RES-GB tohum ozdesligi yalniz fit n_satir <= 200000 icin sart; n > 200000 ise HGB bin alt orneklemi tohuma baglidir (istisna yalniz o zaman gecerli)."""
    ml = X['ml']; F = X['Fv']; Dv = X['Dv']; C = X['C']; cv = X['cv']
    elig, ri, ci, Xc = chan_rows(Dv, F, C); n = Dv['n']
    base = None; res = {}; bad = []
    for sd in sorted(ml['arms']['L-RES-GB']):
        e = ml['arms']['L-RES-GB'][sd]; S = loc_matrix(elig, ri, ci, e['estimator'].decision_function(Xc.astype(np.float64)), n); nt = int(e['fit_info']['n_train'])
        if base is None: base = S
        same = bool(np.max(np.abs(S.astype(np.float64) - base.astype(np.float64))) == 0.0); res[sd] = (nt, same)
        if sd != SEARCH_SEED and nt <= 200000 and not same: bad.append((sd, nt, 'n<=200000 iken tohuma bagli: A21 istisnasi uygulanamaz'))
    si = cv['seed_identity']; lst = si['l_res_gb']; nts = {v[0] for v in res.values()}
    X['lres_n_train'] = nts
    n_rows_mine = int(X['lp_n_rows'])
    ok_meta = (si.get('hgb_bin_subsample_threshold_rows') == 200000 and len(lst) == X['n_seeds'] and lst[0] is True and si.get('l_res_gb_n_train_rows') == n_rows_mine and nts == {n_rows_mine})
    # kayitli bayrak: n <= 200000 ise hepsi True olmali; n > 200000 ise False olan tohum val skorlarinda da (neredeyse kesin) farklilasmali
    for i, sd in enumerate(sorted(ml['arms']['L-RES-GB'])):
        if n_rows_mine <= 200000 and lst[i] is not True: bad.append((sd, 'kayit', 'n<=200000 ama seed_identity False'))
        if lst[i] is False and res[sd][1]: bad.append((sd, 'kayit', 'seed_identity False ama dogrulama skorlari ozdes'))
    A.chk('L_RES_GB_seed_identity_A21_exception_only_when_n_gt_200000', ok_meta and not bad, f'n_train(kanal satiri)={n_rows_mine}; tohum->(n_train, val-ozdes)={res}; kayit={lst}; {bad[:3]}')
    A.info['L_RES_GB_seed_identity'] = {str(k): v for k, v in res.items()}

def man_v(X): return X['man']['versions']['sklearn']

def mcx(X): return X['mc']

def Dt_atk_prior(X):
    Dt = X['Dt']; elig = X['elig_t']; atk = Dt['cA'] == 1
    num = (Dt['y'][atk] & elig[atk]).sum(axis=0).astype(float); den = elig[atk].sum(axis=0).astype(float)
    return np.where(den > 0, num / np.where(den > 0, den, 1), 0.0)

# ---- 9) esikler ve H7a/H7b/H7c
def val_pops(X):
    Dv = X['Dv']; F = X['Fv']; dof = X['dof_v']
    clean = (Dv['cA'] == 0) & (Dv['dos'] == 0); fam = Dv['fam']; sp1 = Dv['sp'] == 1
    spstar = spstar_of(Dv, F, dof)
    return dict(clean=clean, sp1=sp1, spstar=spstar, c3_sp1=(fam == 'C3') & sp1, clean_spstar=clean & spstar, core=np.isin(fam, CORE), core_sp1=np.isin(fam, CORE) & sp1)

def s_h7(A, X):
    Dv = X['Dv']; scores = X['scores']; P = X['P']; dry = X['dry']; B = X['B']; mc = X['mc']; ml = X['ml']
    pops = val_pops(X); X['vp'] = pops; clean = pops['clean']
    A.info['val_pop_sizes'] = {k: int(v.sum()) for k, v in pops.items()}
    top = jl(P('thresholds_op.json')); bl = jl(P('baselines.json')); rv = jl(P('report_val.json')); X['rv'] = rv; X['top'] = top
    # --- esikler (nokta)
    bad = []; dg = []
    for arm in list(scores):
        if arm == 'K-SHUF' or arm.startswith('ABL-'): continue
        name = 'D*' if arm == 'D*' else arm
        rec = top['operating_points'][name]
        for p, pk in PKEYS.items():
            thr = qhigher(scores[arm][clean], 1.0 - p); fa = rate_pt(scores[arm], clean, thr)
            r = rec[pk]; und = bool(arm == 'B-J' and thr == 700.0)
            if not (close(r['thr'], thr, TJ) and close(r['realized_clean_fa'], fa, TJ) and bool(r['undefined']) == und): bad.append((arm, pk))
        const = bool(np.ptp(scores[arm][clean]) == 0)
        if bool(rec['0.05']['degenerate']) != const: dg.append((arm, rec['0.05']['degenerate'], const))
    A.chk('operating_thresholds_recomputed_from_val_clean_higher', not bad, bad[:6])
    A.chk('degenerate_flag_equals_constant_clean_scores', not dg, dg[:4])
    A.chk('baselines_json_equals_thresholds_op', all(close(bl['arms'][a_][pk]['thr'], top['operating_points'][a_][pk]['thr'], TJ) for a_ in bl['arms'] for pk in PKEYS.values()), '')
    th = bl['B_J_theory']; badt = []; dofv = X['dof_v']; Jv = Dv['J']
    A.chk('B_J_theory_has_no_single_dof_threshold', 'theory_chi2' not in th and 'theory_chi2_per_record_dof' in th, list(th))
    for p_, pk in PKEYS.items():
        thr_i = chi2.ppf(1 - p_, dofv[clean]); r = th['theory_chi2_per_record_dof'][pk]
        if not (close(r['thr_min'], float(thr_i.min()), TJ) and close(r['thr_median'], float(np.median(thr_i)), TJ) and close(r['thr_max'], float(thr_i.max()), TJ) and r['dof_min'] == int(dofv[clean].min()) and r['dof_max'] == int(dofv[clean].max())): badt.append(('chi2', pk))
        rr = th['theory_rates'][pk]; m3 = pops['c3_sp1']
        if not (close(rr['clean_val'], float(np.mean(Jv[clean] >= chi2.ppf(1 - p_, dofv[clean]))), TJ) and close(rr['c3_sp1_val'], float(np.mean(Jv[m3] >= chi2.ppf(1 - p_, dofv[m3]))) if m3.any() else None, TJ)): badt.append(('rates', pk))
    A.chk('B_J_theory_per_record_dof_recomputed', not badt, badt)
    A.chk('bdd_thresholds_5pct_block', all(close(top['bdd_thresholds_5pct'][a_]['thr'], qhigher(scores[a_][clean], 0.95), TJ) for a_ in ('B-J', 'B-LNR')), '')
    A.chk('dstar_thresholds_block', top['dstar_arm'] == X['dstar_mine'] and all(close(top['dstar_thresholds'][pk]['thr'], qhigher(scores['D*'][clean], 1.0 - p), TJ) for p, pk in PKEYS.items()), '')
    # --- durust yanlis alarm (egitim-OOF esigi)
    hb = []
    cvsel = X['cv']
    for arm in scores:
        if arm == 'K-SHUF' or arm.startswith('ABL-'): continue
        if arm in BASE_SCORE_ARMS: thr = X['thr_train_base'][arm]
        elif arm == 'D*': thr = cvsel['detector'][X['dstar_mine']]['oof_thr_q95_selected']
        else: thr = cvsel['detector'][arm]['oof_thr_q95_selected']
        r = top['operating_points'][arm]['honest_fa_train_oof_thr']
        if not (close(r['thr'], thr, TJ) and close(r['realized_val_clean_fa'], rate_pt(scores[arm], clean, thr), TJ) and r['nominal'] == 0.05): hb.append(arm)
    A.chk('honest_false_alarm_train_oof_threshold', not hb, hb)
    # --- bootstrap
    Dgid = Dv['gid']; ug, W = make_W(Dgid, Dv['band'], B); gidx = np.searchsorted(ug, Dgid); G = len(ug); X['W'] = W; X['gidx'] = gidx; X['G'] = G
    A.chk('bootstrap_params', rv['bootstrap']['B'] == B and rv['bootstrap']['seed'] == BOOT_SEED and rv['n_val_groups'] == G and rv['n_val_rows'] == Dv['n'], rv['bootstrap'])
    if not dry: A.chk('val_has_18_groups_B1000', G == 18 and B == 1000, f'G={G} B={B}')
    else: A.skip('val_has_18_groups_B1000', f'dry: G={G} B={B}')
    # esik formulu dogrudan tanim ile (cogaltilmis kume + numpy.quantile higher) ilk 3 ornek
    ok_def = True
    for b in range(min(3, B)):
        rep = np.repeat(np.arange(Dv['n'])[clean], W[b][gidx[clean]]); s = scores['D*'][rep]
        ok_def &= bool(thr_boot(scores['D*'], clean, gidx, W, 0.05)[b] == np.quantile(s, 0.95, method='higher'))
    A.chk('bootstrap_threshold_formula_equals_replicated_quantile', ok_def, '')
    thr_b = {a_: thr_boot(scores[a_], clean, gidx, W, 0.05) for a_ in ('D*', 'B-J', 'B-LNR')}
    pt_thr = {a_: qhigher(scores[a_][clean], 0.95) for a_ in ('D*', 'B-J', 'B-LNR')}
    A.chk('h7a_h7b_point_thresholds_match_report', all(close(rv['h7a']['primary_C3_sp1']['thresholds_point'][a_], pt_thr[a_], TJ) for a_ in pt_thr), '')
    X['thr_b'] = thr_b; X['pt_thr'] = pt_thr
    h7a(A, X, rv); h7b(A, X, rv); h7c(A, X, rv, ml, top)
    # primary tablo (nokta) ve C+C* AUC (D*)
    prim = rv['primary_table_capture_at_5pct']; badp = []
    for arm in ('D*', 'B-J', 'B-LNR'):
        thr = qhigher(scores[arm][clean], 0.95)
        for fam in CSTAR:
            for k in (0, 1):
                m = (Dv['fam'] == fam) & (Dv['sp'] == k); v = rate_pt(scores[arm], m, thr) if m.any() else None
                if arm == 'B-J' and thr == 700.0: continue
                r = prim[arm][fam]['sp%d' % k]
                if not (close(r['value'], v, TJ) and r['n'] == int(m.sum())): badp.append((arm, fam, k))
    A.chk('primary_table_capture_points_D_BJ_BLNR', not badp, badp[:5])
    cp = rv['clean_plus_Cstar']['D*']; badc = []
    for fam in CSTAR:
        m = clean | (Dv['fam'] == fam); y = (Dv['fam'] == fam)[m]
        if y.any() and (~y).any():
            if not (close(cp[fam]['roc_auc']['value'], float(roc_auc_score(y, scores['D*'][m])), TJ) and close(cp[fam]['pr_auc']['value'], float(average_precision_score(y, scores['D*'][m])), TJ)): badc.append(fam)
    A.chk('clean_plus_Cstar_auc_points_Dstar', not badc, badc)

def delta_block(X, pop_mask, secondary=False):
    scores = X['scores']; pops = X['vp']; W = X['W']; gidx = X['gidx']; thr_b = X['thr_b']; pt_thr = X['pt_thr']
    cap = {}; ya = {}
    for a_ in ('D*', 'B-J', 'B-LNR'):
        cap[a_] = rate_boot(scores[a_], pop_mask, gidx, W, thr_b[a_]); ya[a_] = rate_boot(scores[a_], pops['clean_spstar'], gidx, W, thr_b[a_])
        if a_ == 'B-J':
            bad = thr_b[a_] == 700.0; cap[a_] = np.where(bad, np.nan, cap[a_]); ya[a_] = np.where(bad, np.nan, ya[a_])
    dJ = cap['D*'] - cap['B-J']; dL = cap['D*'] - cap['B-LNR']; d0 = cap['D*'] - ya['D*']
    pt_cap = {a_: rate_pt(scores[a_], pop_mask, pt_thr[a_]) for a_ in cap}; pt_ya = {a_: rate_pt(scores[a_], pops['clean_spstar'], pt_thr[a_]) for a_ in cap}
    return dict(dJ=dJ, dL=dL, d0=d0, pt=dict(J=pt_cap['D*'] - pt_cap['B-J'], LNR=pt_cap['D*'] - pt_cap['B-LNR'], z=pt_cap['D*'] - pt_ya['D*']), cap=cap, ya=ya, pt_cap=pt_cap, pt_ya=pt_ya,
                n_pos=int(pop_mask.sum()), n_groups=int(len(np.unique(X['Dv']['gid'][pop_mask]))))

def h7a_verdict(r, X):
    frac = nanfrac(r['dJ'], r['dL'], r['d0']); bj_thr = X['pt_thr']['B-J']
    if r['n_pos'] == 0 or bj_thr == 700.0 or frac > 0.05: return 'tanimsiz', frac, None
    los = [ci95(r['dJ'])[0], ci95(r['dL'])[0], ci95(r['d0'])[0]]
    return ('gecti' if all(x > 0 for x in los) else 'gecmedi'), frac, los

def h7a_compare(rec, r, verdict, frac):
    ok = rec['verdict'] == verdict and rec['n_positive_records'] == r['n_pos'] and close(rec['frac_samples_any_undefined'], frac, TJ) and rec['operating_point_p'] == 0.05
    for k_, kk, pk in (('J', 'dJ', 'J'), ('LNR', 'dL', 'LNR'), ('0', 'd0', 'z')):
        ok &= close(rec['delta_point'][k_], r['pt'][pk], TJ) and close_list(rec['ci95'][k_], ci95(r[kk]), TJ) and rec['n_boot_undefined'][k_] == int((~np.isfinite(r[kk])).sum())
    for a_ in ('D*', 'B-J', 'B-LNR'):
        ok &= close(rec['delta_0_all_arms'][a_]['value'], r['pt_cap'][a_] - r['pt_ya'][a_], TJ)
        ok &= close_list(rec['delta_0_all_arms'][a_]['ci'], ci95(r['cap'][a_] - r['ya'][a_]), TJ)
        ok &= close(rec['capture'][a_]['value'], r['pt_cap'][a_], TJ) and close(rec['false_alarm_clean_spstar'][a_]['value'], r['pt_ya'][a_], TJ)
        ok &= close_list(rec['capture'][a_]['ci'], ci95(r['cap'][a_]), TJ)
    return bool(ok)

def h7a(A, X, rv):
    Dv = X['Dv']; pops = X['vp']; sc = X['scores']; bad = []; info = {}
    fams = {'C3_sp1': pops['c3_sp1']}
    for fam in ('C2-F', 'C2-R', 'C2-V', 'C2o'): fams[f'{fam}_sp1'] = (Dv['fam'] == fam) & pops['sp1']
    fams['C2_combined_sp1'] = np.isin(Dv['fam'], ('C2-F', 'C2-R', 'C2-V')) & pops['sp1']
    badauc = []
    for key, m in fams.items():
        r = delta_block(X, m); verdict, frac, los = h7a_verdict(r, X)
        rec = rv['h7a']['primary_C3_sp1'] if key == 'C3_sp1' else rv['h7a']['secondary_not_gating'][key]
        if not h7a_compare(rec, r, verdict, frac): bad.append(key)
        if key != 'C3_sp1':
            mm = m | pops['clean_spstar']; y = m[mm]
            for a_ in ('B-J', 'B-LNR', 'D*'):
                v = float(roc_auc_score(y, sc[a_][mm])) if y.any() and (~y).any() else None
                if not close(rec['bdd_roc_auc_vs_clean_spstar'][a_]['value'], v, TJ): badauc.append((key, a_))
        info[key] = dict(verdict=verdict, n_pos=r['n_pos'], delta_point=r['pt'])
    A.chk('h7a_primary_C3_sp1_recomputed', 'C3_sp1' not in bad, f"mine verdict={info['C3_sp1']['verdict']} kayit={rv['h7a']['primary_C3_sp1']['verdict']}")
    A.chk('h7a_secondary_families_recomputed', not [b for b in bad if b != 'C3_sp1'] and not badauc, f'{[b for b in bad if b != "C3_sp1"]} {badauc}')
    m = pops['c3_sp1'] | pops['clean_spstar']; y = pops['c3_sp1'][m]
    aucs = {a_: (float(roc_auc_score(y, sc[a_][m])) if y.any() and (~y).any() else None) for a_ in ('B-J', 'B-LNR', 'D*')}
    rec = rv['h7a']['bdd_roc_auc_c3_sp1_vs_clean_spstar']
    A.chk('h7a_bdd_roc_auc_c3_sp1_vs_clean_spstar', all(close(rec[a_]['value'], aucs[a_], TJ) for a_ in aucs), aucs)
    X['h7a_verdict'] = info['C3_sp1']['verdict']; A.info['h7a_audit'] = info['C3_sp1']

def h7b(A, X, rv):
    Dv = X['Dv']; pops = X['vp']; scores = X['scores']; W = X['W']; gidx = X['gidx']; thr_b = X['thr_b']; pt_thr = X['pt_thr']; clean = pops['clean']; bad = []; verd = {}
    for arm in ('D*', 'B-J', 'B-LNR'):
        fa_b = {}; fa_p = {}; nev = {}
        for e in EVENTS:
            m = clean & (Dv['event'] == e); nev[e] = int(m.sum())
            fa_b[e] = rate_boot(scores[arm], m, gidx, W, thr_b[arm]); fa_p[e] = rate_pt(scores[arm], m, pt_thr[arm]) if m.any() else float('nan')
            if arm == 'B-J': fa_b[e] = np.where(thr_b[arm] == 700.0, np.nan, fa_b[e])
        diffs = {f'{a_}-{b_}': fa_b[a_] - fa_b[b_] for a_, b_ in PAIRS}
        frac = nanfrac(*diffs.values()); undefined = any(v == 0 for v in nev.values()) or frac > 0.05
        bon = {k: [float(x) for x in np.percentile(v[np.isfinite(v)], BONF_PCT)] if np.isfinite(v).any() else None for k, v in diffs.items()}
        if undefined: verdict = 'tanimsiz'
        else: verdict = 'gecti' if all(b is not None and b[0] <= 0 <= b[1] for b in bon.values()) else 'gecmedi'
        rec = rv['h7b'][arm]; ok = rec['verdict'] == verdict and rec['n_clean_by_event'] == nev and close(rec['frac_samples_any_undefined'], frac, TJ)
        for k, (a_, b_) in zip(diffs, PAIRS):
            pr = rec['pairs'][k]
            ok &= close(pr['point'], fa_p[a_] - fa_p[b_], TJ) and close_list(pr['bonferroni99_17'], bon[k], TJ) and close_list(pr['ci95_report_only'], ci95(diffs[k]), TJ)
        for e in EVENTS: ok &= close(rec['false_alarm_by_event'][e]['value'], fa_p[e], TJ) and rec['false_alarm_by_event'][e]['n'] == nev[e]
        if not ok: bad.append(arm)
        verd[arm] = verdict
    A.chk('h7b_pairs_bonferroni_0.417_99.583_recomputed', not bad, f'ayrisan: {bad}; mine={verd}')
    A.info['h7b_audit'] = verd

def h7c(A, X, rv, ml, top):
    Dv = X['Dv']; pops = X['vp']; LS = X['LS']; elig = X['elig_v']; W = X['W']; gidx = X['gidx']; G = X['G']; dry = X['dry']
    pool = (Dv['cA'] == 1) & pops['core']; dec = pool & pops['sp1']; E = elig[:, :82]; Y = Dv['y']
    lstar = ml['lstar']; arms = ['L-LNR', 'L-PRIOR', 'L-RES-GB', 'L-MULTI']; ones = np.ones((1, G)); res = {}
    T = 2000; q = np.linspace(0, 1, T)
    for arm in arms:
        S = LS[arm]; vals = S[:, :82][pool[:, None] & E].astype(np.float64)
        grid = np.quantile(vals, q) if vals.size else np.zeros(T)
        TPp, FPp, Pp = loc_tables(S, E, Y, pool, gidx, G, grid); TPd, FPd, Pd = loc_tables(S, E, Y, dec, gidx, G, grid)
        pt_idx = int(select_ops(TPp, FPp, Pp, ones.astype(np.int32))[0]); bt_idx = select_ops(TPp, FPp, Pp, W)
        f1p, prp, rcp = dec_measures(TPd, FPd, Pd, ones, np.array([pt_idx])); f1b, prb, rcb = dec_measures(TPd, FPd, Pd, W, bt_idx)
        res[arm] = dict(grid=grid, pt_idx=pt_idx, rule=pt_idx // T, gi=pt_idx % T, c_L=float(grid[pt_idx % T]), pt=(f1p[0], prp[0], rcp[0]), boot=(f1b, prb, rcb), Pd=float(Pd.sum()), bt_idx=bt_idx)
    # secilen islem noktalari
    badop = []
    for arm in arms:
        r = res[arm]; rec = top['localizer']['ops'][arm]
        if not (rec['rule_idx'] == r['rule'] and rec['grid_index'] == r['gi'] and close(rec['c_L'], r['c_L'], TJ) and (rec['K'] == (None, 3, 5, 8)[r['rule']])): badop.append((arm, (rec['rule_idx'], rec['grid_index']), (r['rule'], r['gi'])))
    A.chk('h7c_operating_points_rule_cL_reproduced', not badop, badop)
    A.chk('model_loc_joblib_has_no_c_L_rule_and_ops_in_thresholds_op_B2', 'c_L_rule' not in ml and 'c_L_rule' not in mcx(X), 'model_loc.joblib dogrulama sonrasi yeniden yazilmaz; (kural, c_L) yalniz thresholds_op.json localizer.ops icinde')
    rl = res[lstar]; rn = res['L-LNR']; dF = rl['boot'][0] - rn['boot'][0]; dP = rl['boot'][1] - rn['boot'][1]; dR = rl['boot'][2] - rn['boot'][2]
    frac = nanfrac(dF, dP, dR)
    if rl['Pd'] == 0 or frac > 0.05: verdict = 'tanimsiz'
    else:
        lo = [ci95(dF)[0], ci95(dP)[0], ci95(dR)[0]]
        verdict = 'guclu_gecti' if (lo[0] > 0 and lo[1] > 0 and lo[2] > 0) else ('gecti' if lo[0] > 0 else 'gecmedi')
    rec = rv['h7c']
    ok = rec['verdict'] == verdict and rec['lstar'] == lstar and close(rec['delta_f1_point'], rl['pt'][0] - rn['pt'][0], TJ)
    for k, d_, i in (('f1', dF, 0), ('precision', dP, 1), ('recall', dR, 2)):
        ok &= close_list(rec['ci95'][k], ci95(d_), TJ)
        ok &= close(rec['lstar_point'][k], rl['pt'][i], TJ) and close(rec['llnr_point'][k], rn['pt'][i], TJ)
    ok &= rec['selected_ops']['lstar']['rule'] in ('R0', 'R_3', 'R_5', 'R_8') and close(rec['selected_ops']['lstar']['c_L'], rl['c_L'], TJ) and close(rec['selected_ops']['llnr']['c_L'], rn['c_L'], TJ)
    A.chk('h7c_verdict_and_intervals_recomputed', ok, f"mine={verdict} dF={rl['pt'][0] - rn['pt'][0]:.6f} kayit={rec['verdict']}")
    A.info['h7c_audit'] = dict(verdict=verdict, delta_f1=float(rl['pt'][0] - rn['pt'][0]))
    # L* - L-PRIOR (rapor)
    rp = res['L-PRIOR']; dFp = rl['boot'][0] - rp['boot'][0]; dv = rv['localization']['delta_f1_vs_prior']
    A.chk('h7c_delta_f1_vs_prior', close(dv['point'], rl['pt'][0] - rp['pt'][0], TJ), '')
    # L-SHUF bayragi: karar populasyonu uygun WLS kanallari PR-AUC
    m = dec[:, None] & E; yv = Y[:, :82][m]
    ap = {nm: (float(average_precision_score(yv, LS[nm][:, :82][m].astype(np.float32))) if yv.any() else None) for nm in ('L-PRIOR', 'L-SHUF', 'L-LNR', 'L-RES-GB', 'L-MULTI')}
    d = (ap['L-SHUF'] - ap['L-PRIOR']) if yv.any() else None; flag = bool(d is not None and d > 0.05)
    pr = rv['localization']['pr_auc_decision_pop']; lf = rv['localization']['l_shuf_flag']
    A.chk('L_SHUF_flag_recomputed', close(lf['delta_pr_auc_vs_prior'], d, TJ) and lf['flag'] == flag and all(close(pr[k], ap[k], TJ) for k in ap) and int(pr['n_channel_rows']) == int(m.sum()), f'mine delta={d} flag={flag}; kayit={lf["delta_pr_auc_vs_prior"]}')
    X['flag_lshuf'] = flag; X['lshuf_delta'] = d

def s_flags(A, X):
    Dv = X['Dv']; sc = X['scores']; pops = X['vp']; rv = X['rv']; clean = pops['clean']; fam = Dv['fam']
    m = clean | np.isin(fam, CSTAR); y = (Dv['cA'] == 1)[m]
    ks = float(roc_auc_score(y, sc['K-SHUF'][m])) if y.any() and (~y).any() else None
    kflag = bool(ks is not None and ks > 0.55)
    A.chk('K_SHUF_auc_and_flag_recomputed', close(rv['k_shuf']['roc_auc_clean_vs_Cstar']['value'], ks, TJ) and rv['k_shuf']['flag'] == kflag and rv['flags']['k_shuf'] == kflag, f'mine={ks} flag={kflag}')
    m1 = clean | (fam == 'C1'); y1 = (fam == 'C1')[m1]
    c1 = float(roc_auc_score(y1, sc['D*'][m1])) if y1.any() and (~y1).any() else None; c1flag = bool(c1 is not None and c1 < 0.95)
    A.chk('C1_auc_and_flag_recomputed', close(rv['c1_check']['roc_auc_dstar_clean_vs_C1']['value'], c1, TJ) and rv['c1_check']['flag'] == c1flag and rv['flags']['c1'] == c1flag, f'mine={c1} flag={c1flag}')
    A.chk('L_SHUF_flag_in_flags', rv['flags']['l_shuf'] == X['flag_lshuf'], '')
    blocked = bool(kflag or c1flag or X['flag_lshuf'])
    A.chk('h7_claims_blocked_equals_or_of_flags', rv['flags']['h7_claims_blocked'] == blocked, f'mine={blocked}')
    A.info['nonstopping_flags'] = dict(K_SHUF_gt_0_55=kflag, K_SHUF_auc=ks, C1_lt_0_95=c1flag, C1_auc=c1, L_SHUF_minus_PRIOR_gt_0_05=X['flag_lshuf'], L_SHUF_delta=X['lshuf_delta'], h7_claims_blocked=blocked)
    A.info['final_verdicts_audit'] = dict(h7a=X.get('h7a_verdict'), h7b=A.info.get('h7b_audit'), h7c=A.info.get('h7c_audit'))
    A.chk('val_pop_structure_nonempty', int(clean.sum()) > 0, f"val clean n={int(clean.sum())}")
    if not X['dry']:
        A.chk('stop_val_clean_count_equals_card', int(clean.sum()) == 2160 and {e: int((clean & (Dv['event'] == e)).sum()) for e in EVENTS} == {'none': 360, 'drift': 360, 'loadstep': 1080, 'n1': 360}, '')
    # DoS ayri katman (D* ; p = 0.05 noktasi) ve aile x erisim modeli, yakinsama/gozlemlenemezlik tablolari
    ds = rv['dos_separate']['D*']; thr = X['pt_thr']['D*']; s_ = sc['D*']; bad = []
    for key, mk in (('D1_false_alarm_all', fam == 'D1'), ('D2_false_alarm_all', fam == 'D2'), ('D3_capture', fam == 'D3'), ('C2-F_capture_reference', fam == 'C2-F')):
        if not close(ds[key]['value'], rate_pt(s_, mk, thr) if mk.any() else None, TJ): bad.append(key)
    for lv in sorted(set(np.round(Dv['dosrate'][fam == 'D1'], 6).tolist())):
        mk = (fam == 'D1') & (np.round(Dv['dosrate'], 6) == lv)
        if not close(ds[f'D1_p={lv}_false_alarm']['value'], rate_pt(s_, mk, thr), TJ): bad.append(f'D1_p={lv}')
    ks_ = np.array([len(json.loads(str(x))) for x in Dv['rtu']])
    for k in sorted(set(ks_[fam == 'D2'].tolist())):
        mk = (fam == 'D2') & (ks_ == k)
        if not close(ds[f'D2_k={k}_false_alarm']['value'], rate_pt(s_, mk, thr), TJ): bad.append(f'D2_k={k}')
    mm = np.isin(fam, ('D1', 'D2', 'D3')); yy = (fam == 'D3')[mm]
    if not close(ds['roc_auc_D3_pos_vs_D1D2_neg']['value'], float(roc_auc_score(yy, s_[mm])), TJ): bad.append('auc_D3')
    A.chk('dos_separate_D_star_points_recomputed', not bad, bad[:5])
    am = collections.defaultdict(collections.Counter)
    for f_, a_ in zip(fam, Dv['access']):
        if f_ in CSTAR: am[str(f_)][str(a_)] += 1
    A.chk('access_model_by_family_recomputed', {k: dict(v) for k, v in am.items()} == rv['access_model_by_family']['counts'], f'audit={ {k: dict(v) for k, v in am.items()} }')
    A.chk('conv_and_observability_recomputed', rv['conv_and_observability']['train'] == X['Dt']['excluded'] and rv['conv_and_observability']['val'] == Dv['excluded'], '')
    # model karti: girdi listesi (D* ve L* sutunlarinin tamami), model SHA'lari, H7 sonuclari, bayraklar
    mcard = open(X['P']('model_card.md'), encoding='utf-8').read(); mc = X['mc']; ml = X['ml']; bad_c = []
    for lab, e in (('D*', mc['dstar']), ('L*', ml['lstar_entry'])):
        i0 = mcard.find(f'### {lab} ')
        if i0 < 0: bad_c.append((lab, 'baslik yok')); continue
        i1 = mcard.find('### ', i0 + 4); sec = mcard[i0: (i1 if i1 > 0 else len(mcard))]            # yalniz ilgili bolum
        miss = [c for c in e['columns'] if f'`{c}`' not in sec]
        if miss or f'({len(e["columns"])})' not in sec.split(chr(10))[0]: bad_c.append((lab, miss[:3], len(miss)))
    if not all(v in mcard for v in X['model_shas'].values()): bad_c.append('model SHA')
    v7 = {'a': X.get('h7a_verdict'), 'b': A.info.get('h7b_audit', {}).get('D*'), 'c': (A.info.get('h7c_audit') or {}).get('verdict')}
    if f"H7a: {v7['a']}; H7b (D*): {v7['b']}; H7c: {v7['c']}" not in mcard: bad_c.append(('H7 verdicts', v7))
    A.chk('model_card_input_list_shas_and_verdicts', not bad_c, bad_c[:4])
    A.chk('model_card_flags_equal_audit', f"'h7_claims_blocked': {A.info['nonstopping_flags']['h7_claims_blocked']}" in mcard, A.info['nonstopping_flags'])
    # t7
    t7 = jl(X['P']('t7.json')); A.chk('t7_pass_and_negative_controls_caught', t7['pass_'] is True and t7['negative_forbidden_h_true']['pass_'] is False and t7['negative_not_in_schema']['pass_'] is False and t7['positive']['pass_'] is True, '')
    A.chk('t7_schema_sha', t7['schema_sha'] == sha(SCHEMA_FILE), '')

# ---- 10) M-LR kat 0'da bagimsiz yeniden uydurma
def s_refit(A, X):
    Dt = X['Dt']; Ft = X['Ft']; fold = X['fold']; oof = X['oof']; cv = X['cv']; hs = X['hs']
    names = Ft['res_names']; M = np.column_stack([Ft['cols'][n] for n in names]); y = Dt['cA']
    tr = fold != 0; te = fold == 0
    Mt = M[tr]; mu = Mt.mean(axis=0); sd = Mt.std(axis=0)          # sema §2: ddof=0 (V-res'te NaN yok); sd < 10*eps -> 1
    sd = np.where(sd < 10 * np.finfo(float).eps, 1.0, sd)
    Z = (M - mu) / sd; Z[np.isnan(Z)] = 0.0
    bi = cv['detector']['M-LR']['best_index']; cfg = hs['spaces']['LR'][bi]
    lr = LogisticRegression(C=cfg['C'], penalty='l2', solver='lbfgs', max_iter=5000, tol=1e-6, class_weight='balanced').fit(Z[tr], y[tr])
    mine = lr.decision_function(Z[te]); ref = oof['det__M-LR'][bi][te]
    d = float(np.max(np.abs(mine - ref))); sc = float(np.max(np.abs(ref))); crit = f'REFIT_TOL={REFIT_TOL}*olcek'; ok = d <= REFIT_TOL * max(1.0, sc); floor = None
    if not ok:
        # lbfgs (tol=1e-6) sonucu yakinsama kutusu icindeki herhangi bir nokta olabilir: cozucu gurultu tabani = |fit(tol 1e-6) - fit(tol 1e-10)| (bagimsiz olculur, ayrica raporlanir)
        tight = LogisticRegression(C=cfg['C'], penalty='l2', solver='lbfgs', max_iter=50000, tol=1e-10, class_weight='balanced').fit(Z[tr], y[tr]).decision_function(Z[te])
        floor = float(np.max(np.abs(mine - tight))); ok = d <= floor; crit = f'cozucu gurultu tabani={floor:.3e}'
    A.chk('M_LR_refit_fold0_equals_OOF', ok, f'en buyuk |fark|={d:.3e} (olcek {sc:.2f}); kriter: {crit}; n_iter={int(lr.n_iter_[0])} config={bi}')
    A.info['M_LR_refit_solver_noise_floor'] = floor
    A.info['M_LR_refit_max_abs_diff'] = d

# ---- 11) dogrulama kaynakli deger yok
LEAK_KEY_RE = re.compile(r'(^|[^a-z])val($|[^a-z])|valid(?!ation_values_present)|pseudo|(^|[^a-z])test($|[^a-z])|calib', re.I)

def leaf_floats(o, out):
    if isinstance(o, dict):
        for k, v in o.items(): leaf_floats(v, out)
    elif isinstance(o, list):
        for v in o: leaf_floats(v, out)
    elif isinstance(o, float) and np.isfinite(o): out.append(o)

def all_keys(o, out):
    if isinstance(o, dict):
        for k, v in o.items(): out.append(str(k)); all_keys(v, out)
    elif isinstance(o, list):
        for v in o: all_keys(v, out)

def s_noleak(A, X):
    P = X['P']; scores = X['scores']; LSm = X['LS']; cv = X['cv']
    hp_rows = jsonl(P('hp_trials.jsonl')); hp_space = jl(P('hp_space.json')); fj = jl(P('folds.json'))
    keys = []; all_keys(hp_rows, keys); all_keys(cv, keys)
    badk = sorted({k for k in keys if LEAK_KEY_RE.search(k) and k not in ('validation_values_present', 'n_test')})   # n_test = CV test-kat boyutu
    A.chk('hp_trials_cv_selection_no_val_derived_keys', not badk and cv.get('validation_values_present') is False, badk[:8])
    arr = np.concatenate([np.asarray(s, float).ravel() for s in scores.values()]); arr = arr[np.isfinite(arr)]
    arr = arr[np.abs(arr - np.round(arr, 4)) > 1e-9]; vset = set(arr.tolist())          # tam (kayipsiz) deger eslesmesi; "basit" degerler (0, 1, 0,5 ...) disarida
    for nm in ('L-RES-GB', 'L-MULTI'):
        a_ = LSm[nm][X['elig_v']].astype(np.float64); vset |= set(a_[np.abs(a_ - np.round(a_, 3)) > 1e-7].tolist())
    leaf = []; leaf_floats(hp_rows, leaf); leaf_floats(cv, leaf)
    hit = [x for x in leaf if abs(x - round(x, 4)) > 1e-9 and x in vset]
    A.chk('hp_trials_cv_selection_no_val_derived_values', not hit, f'{len(hit)} eslesme: {hit[:4]}')
    A.chk('oof_scores_has_no_val_arrays', not any(k.startswith('val') for k in X['oof'].files), X['oof'].files[:20])
    A.info['n_leaf_floats_scanned'] = len(leaf)


if __name__ == '__main__':
    main()
