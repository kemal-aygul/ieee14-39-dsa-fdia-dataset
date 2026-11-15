# Z1-d A6 taban skorlari BAGIMSIZ denetcisi (on_kayit/Z1D_TABAN_KARTI.md §6 maddeler 1-9; §4.5 hesap tanimlari; AGENTS kural 5).
# BAGIMSIZLIK: uretici baseline_z1.py okunmaz/ice aktarilmaz/kopyalanmaz. Tek sartname dondurulmus kart (SHA 5a4cc30b...). generator/ altindan YALNIZ kartin zorunlu kildigi
#   salt-okunur ice aktarimlar: audit_static.py / audit_static39.py (hx, const) ve export_graph.py (canon_xhat, op_id_of). canon_xhat ayrica burada KENDI kodumla yeniden yazilip sinanir.
#   python -B audit_baseline_z1.py <run_dir> --system {ieee14,ieee39} --groups {all|0,3,5-7} [--code-test] [--proj-root DIR] [--skip-refit] [--skip-bootstrap] [--n-boot N]
# Girdi: <run_dir> (= runs/<sys>_baseline_v1/) icindeki oof_t1.npz, oof_t2.npz, folds.json, hp_trials.jsonl, report.json, manifest.json, access_log.jsonl.
# Yazdigi tek yerler: <run_dir>/audit.json ve <run_dir>/audit_access_log.jsonl (VARSA HICBIR SEY ACMADAN DURUR, cikis 2; --overwrite yoktur).
# Cikis kodu: gecerse 0, kalirsa 1, mevcut denetim ciktisi varsa 2.
# ERISIM (kart §2, §6): yalniz egitim grubu kayit/yerellestirme dosyalari (rol 'stat'); constants.json, strata/join/localization report.json, kilitler, sema (rol 'structural-check'/'lock').
#   Dogrulama/kalibrasyon/test grup dosyalari ve karma dosyalar (features_primary, join_table, strata_ids, labels.json, points.json, norm_train.json) HICBIR ROLLE ACILMAZ; bolme != train
#   ya da egitim disi grup istegi, hicbir dosya acilmadan hata verir. Kayit dosyasindan yalniz kart §2.1 uyeleri okunur (oracle uyeleri: z_clean, h_true, x_true, a, c, mask_true, ... ACILMAZ).
# KIPLER: tam kip (varsayilan) 72 egitim grubu ve kart §2.2 mutlak sayilarini ister; --groups ALT KUME (yalniz kod sinamasi; rapor sayilarina esitlik atlanir); --code-test sentetik evren
#   (72 grup ve mutlak sayi beklentisi atlanir, rapor esitlikleri korunur). Her iki kipte audit.json 'delivery_verdict' = false.
#
# ===== BEKLENEN SOZLESME (uretici cikti biçimi: sema baseline_z1/1; ayrintisi uretici ek belgesi OUTPUT_CONTRACT.md; burada denetcinin okudugu alanlar) =====
# Anahtar adlari normalize edilir ('M-LR-full−topo' == 'M-LR-full-topo'). Kollar: B-J, B-LNR, M-MASK, M-LR-res, M-LR-full, M-LR-full-topo, M-MLP, K-SHUF (T1); L-LNR, L-LR (T2).
# Kok kararlari (kartin sustugu): LR skoru decision_function, MLP skoru cikis logiti (manifest.score_type); p >= 0.5 <=> skor >= 0; olcekleyici NaN-duyarli ddof=0, std < 10 eps -> 1, donusumden sonra NaN -> 0;
#   K-SHUF grubun T1 satirlari tek dizi/tek permutation; satir sirasi once S-a sonra S-b (artan group_id, grup ici kayit sirasi); grup sayisi < 8 ise (yalniz kod sinamasi) grup anahtari op_id (sahte grup),
#   bootstrap grup sirasi np.unique; T2 ic katlari T1 ic grup->kat atamasindan; egitimde tek sinifli bara sabit logit ±20.
# oof_t1.npz : record_id, fold (int64), score__<KOL>, decision__<KOL> (K-SHUF'ta decision yok), M-MLP: score__M-MLP__s<tohum>/decision__M-MLP__s<tohum> (tohum 20261110..14).
# oof_t2.npz : record_id, fold, bus_ids (REF disi artan bara indisleri), score__L-LNR, score__L-LR (n2, NB-1) (L-LR logit).
# folds.json : outer{group_to_fold, groups, per_fold[{fold,n_groups_test,n_groups_train,n_rows_test,n_rows_train,band_groups_test}]}, inner{per_outer_fold[{outer_fold,group_to_inner_fold,n_rows[3]}]}.
# hp_trials.jsonl : arama satirlari {arm, outer_fold, config, seed, inner_auc|inner_macro_auc, mean_inner_auc|mean_inner_macro_auc, selected, ...} (dis kat basina 6) + {role:'outer_refit', config, seed} (MLP 5 tohum).
# report.json : schema baseline_z1/1; t1[<KOL>] {roc_auc, pr_auc (M={value,ci95,n_boot_undefined}; M-MLP ek min,max,per_seed), roc_auc_per_fold, primary{capture_at_fpr5, realized_oof_false_alarm, outer_fold_thresholds},
#   secondary{pooled_threshold, capture_pooled_thr, realized_false_alarm_pooled_thr}, layers{K1_band,K2_topo,K3_family,K4_mag,K5_dos,K6_event,stealth_pass[_cal|_old]}{duzey}{c_A=0|c_A=1}{n, decision_rate_primary M}, chosen_*};
#   t2[<KOL>] {attack_set|all_t2_rows {macro_auc, n_undefined_buses, per_bus_auc{bara}{defined,n_pos,value,ci95,n_boot_undefined}, n_rows}, record_level{top1,top3,oracle_k,jaccard}, false_bus_selection_rate}; counts{...}.
# manifest.json : seeds{outer_fold,inner_fold,model[5],search_seed,bootstrap,k_shuf}, feature_source_fields, features{<gorunum>:[{block,n_cols,sources}]}, input_files[{path,sha256,role,split}], imported_code, versions, score_type,
#   group_ids, peak_mem_bytes. access_log.jsonl : satir basina {path, sha256, role, [split], [members]}.
# ============================================================================================================
import os, sys
sys.dont_write_bytecode = True                                    # generator/__pycache__ olusmasin
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import re, json, math, hashlib, time, argparse, importlib.util, warnings, platform
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
VERSION = 'audit_baseline_z1 1.0'
CARD_REL = 'on_kayit/Z1D_TABAN_KARTI.md'
CARD_SHA = '5a4cc30bc54a5325d9ada011481a1c9ee3f1ec6d69f06def6598a2214e79072a'
PINS = dict(python='3.12.10', numpy='2.3.5', sklearn='1.7.2', scipy='1.17.0')                      # kart §7
SEEDS = dict(outer=20261110, inner=20261111, model=[20261110, 20261111, 20261112, 20261113, 20261114], bootstrap=20261112, kshuf=20261115)   # kart §4.2, §4.3, §4.5
N_OUTER, N_INNER, N_BOOT = 5, 3, 1000
LR_GRID = [1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0]
MLP_GRID = [((64,), 1e-4), ((64,), 1e-3), ((64,), 1e-2), ((128, 64), 1e-4), ((128, 64), 1e-3), ((128, 64), 1e-2)]
ARMS_T1 = ('B-J', 'B-LNR', 'M-MASK', 'M-LR-res', 'M-LR-full', 'M-LR-full-topo', 'M-MLP', 'K-SHUF')
ARMS_T2 = ('L-LNR', 'L-LR')
LEARNED_HP = ('M-MASK', 'M-LR-res', 'M-LR-full', 'M-LR-full-topo', 'M-MLP', 'L-LR')
FAM_ALL = ('clean', 'C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
FAM_POS = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')          # c_A = 1 (Z1C §3 aile kurali)
FAM_NEG = ('clean', 'D1', 'D2')                                       # c_A = 0
ATTACK_T2 = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')              # kart §2.2 (i)
K4_FAMS = ATTACK_T2
D1_RATES = (0.05, 0.10, 0.20, 0.30)
EVENTS = ('none', 'drift', 'loadstep', 'n1')
EXPECT = {'ieee14': dict(sa=8640, sb=69157, t2=69157, excl=8603), 'ieee39': dict(sa=8640, sb=70064, t2=70064, excl=7696)}   # kart §2.2 (yalniz tam kipte)
N_TRAIN_FULL = 72
TOL_MET, TOL_PF, TOL_REFIT, TOL_H = 1e-12, 1e-9, 1e-6, 1e-8
FORBIDDEN_FILES = ('features_primary.npz', 'join_table.npz', 'strata_ids.npz', 'labels.json', 'points.json', 'norm_train.json')
REC_A = ('record_id', 'group_id', 'split', 'attack_family', 'c_A', 'se_code', 'z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters', 'topology_id')   # kart §2.1
REC_B = REC_A + ('feasible', 'stealth_pass', 'target_magnitude', 'dos_rate', 'rtu_lost')
LAB_M = ('record_id', 'y_target', 'bus_label_defined')
ALLOWED_MEMBERS = dict(a=set(REC_A), b=set(REC_B) | {'stealth_pass_cal'}, loc=set(LAB_M))
FEATURE_INPUTS = ('z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters', 'topology_id')    # ozellik kurucunun alabilecegi izinli uyeler (kart §3)
NOT_INPUT = ('c_A', 'y_target', 'bus_label_defined', 'record_id', 'group_id', 'split', 'feasible', 'attack_family', 'stealth_pass', 'stealth_pass_cal', 'target_magnitude', 'dos_rate', 'rtu_lost', 'se_code')
DERIVED_OK = {'constants_json', 'abs_rn', 'top1', 'top2', 'kind_max_k', 'logj', 'mask_frac', 'topo_onehot', 'canon_xhat', 'canon_x_hat', 'z_over_sigma', 'constants.json', 'constants', 'x_hat_canonical'}

S14 = dict(NB=14, REF=0, schema='feature_schema_1.3.0.json', allow_key='allow', sa_dir='runs/static_a_0411896d', sb_dir='runs/static_b_0411896d', loc_dir='runs/ieee14_localization_v1',
           sa_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', sb_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json', z1c='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json',
           z1b='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json', z1d='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1d.json', strata_dir='runs/ieee14_strata_v1', join_dir='runs/ieee14_join_v1',
           static_mod='audit_static.py', cal=False)
S39 = dict(NB=39, REF=38, schema='feature_schema_ieee39_1.3.0.json', allow_key='allow_primary', sa_dir='runs/ieee39_static_a_88d748d4', sb_dir='runs/ieee39_static_b_88d748d4',
           loc_dir='runs/ieee39_localization_v1', sa_lock='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json', sb_lock='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json',
           z1c='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json', z1b='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json',
           z1d='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1d_88d748d4.json', strata_dir='runs/ieee39_strata_v1', join_dir='runs/ieee39_join_v1', static_mod='audit_static39.py', cal=True)
SYS = dict(ieee14=S14, ieee39=S39)


class AuditStop(Exception):
    def __init__(self, check, msg): super().__init__(msg); self.check = check; self.msg = msg


# ---------------------------------------------------------------- genel yardimcilar
def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


_SHA = {}
def sha_file(p):
    p = os.path.abspath(p); st = os.stat(p); key = (p, st.st_mtime_ns, st.st_size)
    if key not in _SHA:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for blk in iter(lambda: f.read(1 << 20), b''): h.update(blk)
        _SHA[key] = h.hexdigest()
    return _SHA[key]


def norm_tok(s):
    s = str(s).strip().lower().replace('−', '-').replace('–', '-').replace('—', '-')
    s = re.sub(r'^-(?=\d)', 'neg', s)
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')


def parse_groups(s):
    out = set()
    for tok in s.split(','):
        tok = tok.strip()
        if not tok: continue
        if '-' in tok: a, b = tok.split('-'); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(tok))
    return out


def load_mod(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def isnum(v): return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool)


def same_num(a, b, tol):
    a = float('nan') if a is None else float(a); b = float('nan') if b is None else float(b)
    if math.isnan(a) and math.isnan(b): return True
    if math.isnan(a) or math.isnan(b): return False
    if a == b: return True
    return abs(a - b) <= tol * max(1.0, abs(b))


def dflt(o):
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, np.ndarray): return o.tolist()
    return str(o)


# ---------------------------------------------------------------- erisim gunlugu (denetci)
class AccessLog:
    """Denetcinin erisim gunlugu. Veri dosyalari (kayit/etiket) YALNIZ train bolmesi ve rol 'stat'; constants/rapor 'structural-check'; kilit/kart/sema 'lock'."""
    def __init__(self, session): self.buf = []; self.session = session

    def log(self, path, role, split=None, rel=None, kind=None, members=None):
        base = os.path.basename(path)
        if base in FORBIDDEN_FILES: raise RuntimeError(f'karma/yasak dosya acilamaz: {path}')
        if kind in ('records', 'labels') and (split != 'train' or role != 'stat'): raise RuntimeError(f'{kind} dosyasi yalniz train+stat ile acilir: {path} ({split}, {role})')
        if split is not None and split != 'train': raise RuntimeError(f'train disi bolme acilamaz: {path} ({split})')
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), session=self.session, tool=VERSION, path=(rel or path).replace(os.sep, '/'), sha256=sha_file(path), role=role)
        if split is not None: e['split'] = split
        if kind is not None: e['kind'] = kind
        if members is not None: e['members'] = list(members)
        self.buf.append(e); return e['sha256']


# ---------------------------------------------------------------- rapor yaprak cozumleyici (anahtar adlari esnek)
ALT = {
    'roc_auc': {'roc_auc', 'auroc'}, 'pr_auc': {'pr_auc', 'prauc', 'ap', 'average_precision'}, 'capture': {'capture', 'capture_rate', 'tpr', 'recall', 'detection_rate'},
    'false_alarm': {'false_alarm', 'false_alarm_rate', 'fpr', 'realised_fpr', 'realized_fpr', 'fa'}, 'threshold': {'threshold', 'thr', 'esik'}, 'secondary': {'secondary', 'sec', 'ikincil'},
    'lo': {'lo', 'low', 'lower', 'ci_lo', 'p2_5', '0'}, 'hi': {'hi', 'high', 'upper', 'ci_hi', 'p97_5', '1'}, 'boot': {'boot', 'bootstrap', 'ci'}, 'n': {'n', 'n_rows', 'count'},
    'fold': {'fold', 'folds', 'outer_fold', 'kat'}, 'strata': {'strata', 'stratum', 'layers', 'katman', 'katmanlar'}, 'mean': {'mean', 'avg', 'ortalama'}, 'min': {'min'}, 'max': {'max'},
    'macro_auc': {'macro_auc', 'macro'}, 'n_undefined': {'n_undefined', 'undefined', 'n_undef'}, 'per_bus_auc': {'per_bus_auc', 'per_bus', 'by_bus', 'bus_auc'},
    'top1': {'top1', 'top_1'}, 'top3': {'top3', 'top_3'}, 'oracle_k': {'oracle_k', 'kahin_k'}, 'jaccard': {'jaccard'}, 'false_bus_rate': {'false_bus_rate', 'false_bus_selection_rate', 'yanlis_bara'},
    'attack': {'attack', 'saldiri'}, 'all': {'all', 'all_t2', 'hepsi'}, 'chi2_rate': {'chi2_rate', 'chi2'}, 'n_clipped': {'n_clipped', 'clipped'}, 'clean': {'clean', 'temiz'},
}
VAR_ALT = {'k1_band': {'k1_band', 'k1', 'band'}, 'k2_topo': {'k2_topo', 'k2', 'topo', 'topology'}, 'k3_family': {'k3_family', 'k3', 'family'}, 'k4_mag': {'k4_mag', 'k4', 'k4_mag_bin', 'mag_bin'},
           'k5_dos_d1': {'k5_dos_d1', 'k5_d1', 'dos_d1', 'd1_rate'}, 'k5_dos_d2': {'k5_dos_d2', 'k5_d2', 'dos_d2', 'd2_k'}, 'k6_event': {'k6_event', 'k6', 'event'},
           'stealth': {'stealth', 'stealth_pass'}, 'stealth_cal': {'stealth_cal', 'stealth_pass_cal'}}
ALT.update(VAR_ALT)
ALT['t1'] = {'t1'}; ALT['t2'] = {'t2'}
ARM_NORM = [norm_tok(a) for a in ARMS_T1 + ARMS_T2]
KNOWN = set(ARM_NORM) | {'t1', 't2'}
for _k, _s in ALT.items():
    if _k not in ('lo', 'hi'): KNOWN |= _s
KNOWN -= {'0', '1', 'n', 'count', 'all', 'macro', 'fa', 'ap', 'n_rows', 'ci'}                         # cok genel jetonlar: yalniz gerekirse (ALT ile) eslenir, dislama yapmaz
KNOWN |= {'k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'band', 'topo', 'family', 'event'}
KNOWN -= {'band', 'topo', 'family', 'event'}                                                         # yalin sozcukler dislama yapmasin (yalniz k1..k6 ve bilesikler)
FAM_TOK = {norm_tok(f) for f in FAM_ALL}
KNOWN |= FAM_TOK


def expand_tok(t):
    t = norm_tok(t)
    if t in KNOWN: return {t}
    parts = [p for p in t.split('_') if p]; out = {t}
    for i in range(len(parts)):
        for j in range(i + 1, len(parts) + 1): out.add('_'.join(parts[i:j]))
    return out


def flatten(o, path=(), acc=None):
    acc = [] if acc is None else acc
    if isinstance(o, dict):
        for k, v in o.items(): flatten(v, path + (norm_tok(k),), acc)
    elif isinstance(o, list):
        for i, v in enumerate(o): flatten(v, path + (str(i),), acc)
    elif isnum(o) or o is None: acc.append((path, float('nan') if o is None else float(o)))
    return acc


class ReportIndex:
    def __init__(self, obj):
        self.leaves = flatten(obj)
        self.exp = []; self.tokidx = defaultdict(set); self.known = []
        for i, (p, v) in enumerate(self.leaves):
            P = set()
            for t in p: P |= expand_tok(t)
            self.exp.append(P); self.known.append(frozenset(P & KNOWN))
            for t in P: self.tokidx[t].add(i)

    def candidates(self, variant):
        """variant: token dizisi; her oge bir kanonik ad (ALT'ta aranir) ya da jeton kumesi. Doner uyan yaprak indisleri (bilinen-jeton dislamasi uygulanmis)."""
        alts = []
        for t in variant:
            if isinstance(t, (set, frozenset)): alts.append(set(t))
            else: alts.append(set(ALT[t]) if t in ALT else {norm_tok(t)})
        R = set().union(*alts) if alts else set()
        sets = []
        for a in alts:
            s = set()
            for tk in a: s |= self.tokidx.get(tk, set())
            sets.append(s)
        if not sets: return []
        c = set.intersection(*sorted(sets, key=len))
        return sorted(i for i in c if self.known[i] <= R)


def find_nodes(obj, variant_alts, path=()):
    """Sozluk/liste agacinda yol jetonlari variant_alts'i (herhangi sirada) saglayan ilk dugumleri (yaprak olmayanlar dahil) dondurur."""
    res = []
    def rec(o, p):
        toks = set()
        for t in p: toks |= expand_tok(t)
        if p and all(toks & a for a in variant_alts): res.append((p, o))
        if isinstance(o, dict):
            for k, v in o.items(): rec(v, p + (norm_tok(k),))
        elif isinstance(o, list) and len(p) < 8:
            for i, v in enumerate(o): rec(v, p + (str(i),))
    rec(obj, path); return res


# ---------------------------------------------------------------- hizli agirlikli ROC-AUC / AP (bootstrap icin; nokta kestirimleri sklearn ile)
class Ranker:
    """Skor vektoru ve ikili hedef icin bir kez siralar; her agirlik vektoru icin AUC/AP O(N). Esit skorlar tek kume; sklearn ile 1e-12 icinde esit olmali (denetimde sinanir)."""
    def __init__(self, score, y):
        score = np.asarray(score, np.float64); self.o = np.argsort(score, kind='stable'); s = score[self.o]
        brk = np.ones(len(s), bool); brk[1:] = s[1:] != s[:-1]
        self.gid = np.cumsum(brk) - 1; self.ng = int(self.gid[-1]) + 1 if len(s) else 0; self.y = np.asarray(y)[self.o].astype(np.float64)

    def auc_ap(self, w):
        wo = np.asarray(w, np.float64)[self.o]; wp = wo * self.y; wn = wo - wp
        gp = np.bincount(self.gid, weights=wp, minlength=self.ng); gn = np.bincount(self.gid, weights=wn, minlength=self.ng)
        Wp = gp.sum(); Wn = gn.sum()
        if Wp <= 0 or Wn <= 0: return float('nan'), float('nan')
        cn = np.cumsum(gn) - gn
        auc = float((gp * (cn + 0.5 * gn)).sum() / (Wp * Wn))
        gpd = gp[::-1]; tp = np.cumsum(gpd); fp = np.cumsum(gn[::-1]); den = tp + fp
        prec = np.divide(tp, den, out=np.zeros_like(tp), where=den > 0)
        return auc, float((gpd / Wp * prec).sum())


def roc_pr(y, s):
    from sklearn.metrics import roc_auc_score, average_precision_score
    y = np.asarray(y)
    if y.min() == y.max(): return float('nan'), float('nan')
    return float(roc_auc_score(y, s)), float(average_precision_score(y, s))


# ---------------------------------------------------------------- kendi canon_xhat (export_graph.canon_xhat ile capraz sinama)
def my_wrap(d): return d - 2 * np.pi * np.round(d / (2 * np.pi))


def my_canon(x, NB, REF):
    x = np.array(x, np.float64, copy=True); oth = [k for k in range(NB) if k != REF]; ti = [k if k < REF else k - 1 for k in oth]; vi = [NB - 1 + k for k in oth]
    neg_ref = x[:, NB - 1 + REF] < 0
    for c in ti: x[neg_ref, c] = x[neg_ref, c] + np.pi
    x[neg_ref, NB - 1 + REF] = -x[neg_ref, NB - 1 + REF]
    for t, v in zip(ti, vi):
        ng = x[:, v] < 0
        x[ng, t] = x[ng, t] + np.pi; x[ng, v] = -x[ng, v]
    x[:, :NB - 1] = my_wrap(x[:, :NB - 1])
    return x


# ---------------------------------------------------------------- ag baglami ve ozellikler
class Net:
    def __init__(self, Craw, Cmod, hx_fn):
        self.raw = Craw; self.C = Cmod; self.hx = hx_fn
        self.NB = int(Craw['NB']); self.NL = int(Craw['NL']); self.REF = int(Craw['REF']); self.M = int(Craw['M_WLS']); self.NST = int(Craw['N_ST'])
        self.KIND = np.asarray(Craw['KIND']); self.NC = len(self.KIND); self.att = np.asarray(Craw['ATTACKABLE'], bool)
        self.F = np.asarray(Craw['F'], int); self.T = np.asarray(Craw['T'], int); self.lines = [str(x) for x in Craw['LINE_IDX']]; self.RTU = np.asarray(Craw['RTU'], int)
        self.kinds = []                                                                                    # KIND[:M] ilk gorunus sirasi
        for k in self.KIND[:self.M]:
            if k not in self.kinds: self.kinds.append(str(k))
        self.kind_cols = [np.where(self.KIND[:self.M] == k)[0] for k in self.kinds]
        self._u = {}
        self.nonref = [b for b in range(self.NB) if b != self.REF]
        self.chan_buses = []                                                                               # kart §4.1 L-LNR: kanal -> bara kumesi
        for i in range(self.M):
            if i < 3 * self.NB: self.chan_buses.append((i % self.NB,))
            elif i < 3 * self.NB + self.NL: l = i - 3 * self.NB; self.chan_buses.append((int(self.F[l]), int(self.T[l])))
            else: l = i - 3 * self.NB - self.NL; self.chan_buses.append((int(self.F[l]), int(self.T[l])))

    def u_of(self, tid):
        if tid not in self._u:
            u = np.ones(self.NL)
            if tid != 'base':
                m = re.fullmatch(r'n1:(.+)', tid)
                if m is None or m.group(1) not in self.lines: raise AuditStop('features', f'topology_id cozumlenemedi: {tid}')
                u[self.lines.index(m.group(1))] = 0.0
            self._u[tid] = u
        return self._u[tid]

    def check_structure(self):
        """kart §4.1: KIND[:M_WLS] blok sirasi, V/P/Q'da RTU=i mod NB, Pf/Qf'de RTU=F[l]."""
        NB, NL, M = self.NB, self.NL, self.M; bad = []
        exp = ['V'] * NB + ['P'] * NB + ['Q'] * NB + ['Pf'] * NL + ['Qf'] * NL
        if M != 3 * NB + 2 * NL or list(self.KIND[:M]) != exp: bad.append('KIND[:M_WLS] blok sirasi V,P,Q,Pf,Qf degil')
        if any(self.RTU[i] != i % NB for i in range(3 * NB)): bad.append('V/P/Q icin RTU[i] != i mod NB')
        if any(self.RTU[3 * NB + l] != self.F[l] or self.RTU[3 * NB + NL + l] != self.F[l] for l in range(NL)): bad.append('Pf/Qf icin RTU != F[l]')
        if self.att[:M].sum() == M: bad.append('sanal kanal (ATTACKABLE=false) yok')
        return bad


def build_blocks(Nt, A, with_h=True):
    """Ozellik kurucu: YALNIZ izinli uyeleri (FEATURE_INPUTS) ve ag sabitlerini alir. A: {z, sigma, mask_avail, x_hat, r, r_N, J, iters, topology_id}. Hedef/anahtar/raporlama alanlari BURAYA GELMEZ.
    Doner: blok sozlugu + h tutarlilik istatistigi. Eksik kanal kurali (kart §3): mask=0 WLS kanalinda z:=h(x_hat) [ham x_hat], r:=0, r_N:=0; eksik telemetri z/sigma NaN kalir (olcekleme sonrasi 0)."""
    extra = set(A) - set(FEATURE_INPUTS)
    if extra: raise AuditStop('features', f'ozellik kuruculuya izinsiz uye verildi: {sorted(extra)}')
    M, NC, NB, REF = Nt.M, Nt.NC, Nt.NB, Nt.REF
    z = np.array(A['z'], np.float64); sg = np.asarray(A['sigma'], np.float64); mk = np.asarray(A['mask_avail'], bool); xh = np.asarray(A['x_hat'], np.float64)
    r = np.asarray(A['r'], np.float64); rN = np.array(A['r_N'], np.float64); n = z.shape[0]
    if z.shape[1] != NC or mk.shape[1] != NC or r.shape[1] != M: raise AuditStop('features', f'kanal boyutlari uyusmuyor: z {z.shape}, mask {mk.shape}, r {r.shape}, NC {NC}, M {M}')
    av = mk[:, :M]; hdiff = 0.0; hch = 0
    for i in range(n):
        hv = Nt.hx(xh[i], Nt.u_of(str(A['topology_id'][i])), Nt.C)[:M]
        a = av[i]
        if a.any():
            d = np.abs(hv[a] - (z[i, :M][a] - r[i][a])); hdiff = max(hdiff, float(d.max())); hch += int(a.sum())
        if not a.all(): z[i, :M][~a] = hv[~a]
    rN[:, :] = np.where(av, rN, 0.0)                                                                        # eksik kanal r_N := 0
    rN[:, ~Nt.att[:M]] = 0.0                                                                                # sanal/ZI kanallar sifir
    ab = np.abs(rN)
    part = np.partition(ab, -2, axis=1)[:, -2:]; top1 = part.max(1); top2 = part.min(1)
    kmax = np.stack([ab[:, c].max(1) for c in Nt.kind_cols], 1)
    zs = z / sg
    canon = None
    return dict(n=n, mask=mk.astype(np.float64), mask_frac=mk.mean(1), rN=rN, ab=ab, top1=top1, top2=top2, kmax=kmax, logJ=np.log1p(np.asarray(A['J'], np.float64)),
                iters=np.asarray(A['iters'], np.float64), zs=zs, xhat_raw=xh, h_maxdiff=hdiff, h_nch=hch, topo=np.array([str(t) for t in A['topology_id']]), J=np.asarray(A['J'], np.float64), av=av)


def canon_block(Nt, B, canon_fn):
    return canon_fn(B['xhat_raw'], Nt.NB, Nt.REF)[0]


def assemble(view, B, xc, vocab):
    n = B['n']
    if view == 'V-mask': return np.column_stack([B['mask'], B['mask_frac']])
    res = np.column_stack([B['rN'], B['ab'], B['top1'], B['top2'], B['kmax'], B['logJ'], B['iters'], B['mask']])
    if view == 'V-res': return res
    parts = [res, B['zs'], xc]
    if view == 'V-full':
        oh = np.zeros((n, len(vocab)))
        idx = {t: j for j, t in enumerate(vocab)}
        for i, t in enumerate(B['topo']):
            j = idx.get(t)
            if j is not None: oh[i, j] = 1.0
        parts.append(oh)
    elif view != 'V-full-topo': raise ValueError(view)
    return np.column_stack(parts)


def check_finite(X, Nt, view):
    """Eksik kural sonrasi NaN/inf: yalniz z/sigma blogunda eksik TELEMETRI kanalinda NaN serbest (olcekleme sonrasi 0); ±inf hicbir yerde serbest degil."""
    if np.isinf(X).any(): return 'inf'
    bad = np.isnan(X)
    if bad.any():
        if view not in ('V-full', 'V-full-topo'): return 'nan'
        c0 = 2 * Nt.M + 1 + 1 + len(Nt.kinds) + 1 + 1 + Nt.NC                                              # V-res genislik
        zcols = np.arange(c0 + Nt.M, c0 + Nt.NC)
        allowed = np.zeros(X.shape[1], bool); allowed[zcols] = True
        if (bad & ~allowed[None, :]).any(): return 'nan'
    return None


def fit_scaler(X):
    with np.errstate(all='ignore'):
        mu = np.nanmean(X, axis=0); sd = np.sqrt(np.nanmean((X - mu) ** 2, axis=0))
    mu = np.where(np.isfinite(mu), mu, 0.0); sd = np.where(np.isfinite(sd) & (sd >= 10 * np.finfo(np.float64).eps), sd, 1.0)
    return mu, sd


def apply_scaler(X, mu, sd):
    Z = (X - mu) / sd; Z[np.isnan(Z)] = 0.0; return Z


def fit_lr(X, y, C):
    from sklearn.linear_model import LogisticRegression
    m = LogisticRegression(penalty='l2', C=C, solver='lbfgs', max_iter=2000, class_weight='balanced')
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); m.fit(X, y)
    return m


def topo_vocab(topo): return sorted(set(topo.tolist()))


# ---------------------------------------------------------------- veri yukleme (yalniz egitim, kart §2)
def expected_family_cA(fam): return 1 if fam in FAM_POS else 0


def stage_name(st): return {'a': 'S-a', 'b': 'S-b'}[st]


def read_npz(path, members, LOG, role, split, kind, rel, lock_sha, check):
    if not os.path.isfile(path): raise AuditStop(check, f'dosya yok: {rel}')
    sh = sha_file(path)
    if lock_sha is None or sh != lock_sha: raise AuditStop('locks', f'SHA kilitle uyusmuyor: {rel} (disk {sh[:12]} kilit {str(lock_sha)[:12]})')
    z = np.load(path, allow_pickle=False); miss = [m for m in members if m not in z.files]
    if miss: raise AuditStop(check, f'{rel}: eksik uyeler {miss}')
    out = {m: z[m] for m in members}
    LOG.log(path, role, split=split, rel=rel, kind=kind, members=members)
    return out


# ---------------------------------------------------------------- ana denetim
def run_audit(run_dir, system, groups=None, proj=PROJ, code_test=False, skip_refit=False, skip_boot=False, n_boot=None):
    run_dir = os.path.abspath(run_dir); proj = os.path.abspath(proj); S = SYS[system]
    out_audit, out_log = os.path.join(run_dir, 'audit.json'), os.path.join(run_dir, 'audit_access_log.jsonl')
    if os.path.exists(out_audit) or os.path.exists(out_log): raise FileExistsError(f'{out_audit} ya da {out_log} var; hicbir sey acmadan durdu')
    partial = bool(code_test or groups is not None or skip_refit or skip_boot or (n_boot not in (None, N_BOOT)))
    if n_boot is not None and n_boot != N_BOOT and not (code_test or groups is not None): raise ValueError('--n-boot yalniz --code-test/--groups ile degistirilebilir')
    nb = N_BOOT if n_boot is None else int(n_boot)
    LOG = AccessLog(hashlib.sha256((str(time.time()) + run_dir).encode()).hexdigest()[:8])
    R = dict(tool=VERSION, system=system, run_dir=os.path.basename(run_dir), t=time.strftime('%Y-%m-%d %H:%M:%S'), checks={}, warnings=[], info={}, card_sha256_expected=CARD_SHA,
             mode=dict(code_test=bool(code_test), groups='all' if groups is None else sorted(groups), skip_refit=skip_refit, skip_bootstrap=skip_boot, n_boot=nb), delivery_verdict=not partial)
    R['code_sha256'] = sha_file(os.path.abspath(__file__)); CH = R['checks']
    def check(name, _ok, **kw): CH[name] = dict(pass_=bool(_ok), **kw)
    def warn(m): R['warnings'].append(m)
    P = lambda *a: os.path.join(run_dir, *a)
    pj = lambda r: os.path.join(proj, r)
    relp = lambda p: os.path.relpath(p, proj).replace(os.sep, '/') if os.path.abspath(p).startswith(proj) else os.path.abspath(p)
    try:
        _run(R, LOG, S, system, run_dir, proj, groups, code_test, skip_refit, skip_boot, nb, partial, check, warn, P, pj, relp)
    except AuditStop as ex:
        check(ex.check, False, why=ex.msg)
    except Exception as ex:
        import traceback
        check('runtime_stop', False, why=f'{type(ex).__name__}: {ex}', trace=traceback.format_exc()[-1500:])
    return finish(R, CH, LOG, out_audit, out_log)


def finish(R, CH, LOG, out_audit, out_log):
    R['pass_'] = bool(CH) and all(c['pass_'] for c in CH.values())
    R['n_checks'] = len(CH); R['failed_checks'] = sorted(k for k, v in CH.items() if not v['pass_'])
    with open(out_audit, 'w', encoding='utf-8') as f: json.dump(R, f, indent=1, ensure_ascii=False, default=dflt)
    with open(out_log, 'w', encoding='utf-8') as f:
        for e in LOG.buf: f.write(json.dumps(e, ensure_ascii=False) + '\n')
    return R


def lock_files(p):
    return jload(p)


def _run(R, LOG, S, system, run_dir, proj, groups, code_test, skip_refit, skip_boot, nb, partial, check, warn, P, pj, relp):
    t0 = time.time(); NBUS, REF = S['NB'], S['REF']
    subset = groups is not None
    # ---- ortam (kart §7)
    import numpy, sklearn, scipy
    ver = dict(python=platform.python_version(), numpy=numpy.__version__, sklearn=sklearn.__version__, scipy=scipy.__version__)
    check('environment', ver == PINS, versions=ver, expected=PINS)
    # ---- kart
    card_p = pj(CARD_REL)
    if not os.path.isfile(card_p): raise AuditStop('card', 'kart dosyasi yok')
    LOG.log(card_p, 'lock', rel=CARD_REL); check('card', sha_file(card_p) == CARD_SHA, sha256=sha_file(card_p), expected=CARD_SHA)
    # ---- kilitler
    SA, SB, ZC, ZB, ZD = (jload(pj(S[k])) for k in ('sa_lock', 'sb_lock', 'z1c', 'z1b', 'z1d'))
    for k in ('sa_lock', 'sb_lock', 'z1c', 'z1b', 'z1d'): LOG.log(pj(S[k]), 'lock', rel=S[k])
    fa, fb, fl = SA['static_a_files'], SB['static_b_files'], ZC['files']
    # ---- constants (Sb kilidindeki SHA), egitim gruplari
    cp = pj(S['sb_dir'] + '/constants.json')
    if not os.path.isfile(cp): raise AuditStop('constants', 'constants.json yok')
    if sha_file(cp) != fb.get('constants.json'): raise AuditStop('locks', 'constants.json SHA Sb kilidindeki degerle uyusmuyor')
    LOG.log(cp, 'structural-check', rel=relp(cp), members=['<tum constants.json>']); Craw = jload(cp)
    gsplit = {int(k): v for k, v in Craw['group_splits'].items()}; gband = {int(k): int(v) for k, v in Craw['group_band'].items()}
    train_all = sorted(g for g, v in gsplit.items() if v == 'train')
    if subset:
        bad = sorted(set(groups) - set(train_all))
        if bad: raise AuditStop('constants', f'--groups egitim disi grup iceriyor: {bad} (hicbir dosya acilmadi)')
        train = sorted(groups)
    else: train = train_all
    bandcnt = Counter(gband[g] for g in train)
    check('constants', (code_test or subset or (len(train) == N_TRAIN_FULL and all(bandcnt[b] == 24 for b in (0, 1, 2)))) and all(gband[g] in (0, 1, 2) for g in train) and int(Craw['NB']) == NBUS and int(Craw['REF']) == REF,
          n_train=len(train), band_counts=dict(bandcnt), NB=Craw['NB'], REF=Craw['REF'], train_groups_head=train[:8])
    train_set = set(train); allsplit_groups = set(gsplit)
    # ---- cikti dosyalari
    names = ('oof_t1.npz', 'oof_t2.npz', 'folds.json', 'hp_trials.jsonl', 'report.json', 'manifest.json', 'access_log.jsonl')
    miss = [n for n in names if not os.path.isfile(P(n))]
    if miss: raise AuditStop('outputs_present', f'uretici ciktilari eksik: {miss}')
    check('outputs_present', True, files={n: sha_file(P(n)) for n in names})
    for n in names: LOG.log(P(n), 'audit-read', rel='<run_dir>/' + n, kind='producer_output')
    # ---- sayim raporlari (kilitle SHA)
    def rep(path, shav, key):
        if not os.path.isfile(path): raise AuditStop('locks', f'rapor yok: {relp(path)}')
        if sha_file(path) != shav: raise AuditStop('locks', f'rapor SHA kilitle uyusmuyor: {relp(path)}')
        LOG.log(path, 'structural-check', rel=relp(path), members=['<sayim raporu>']); return jload(path)
    JR = rep(pj(S['join_dir'] + '/report.json'), ZD['files'].get('report.json'), 'join')
    LR_ = rep(pj(S['loc_dir'] + '/report.json'), ZC['files'].get('report.json'), 'loc')
    STR = rep(pj(S['strata_dir'] + '/report.json'), ZB['files'].get('report.json'), 'strata')
    check('locks_chain', True, note='constants.json/join/localization/strata raporlari kilit SHA ile eslesti; kayit ve etiket dosyalari acilirken ayri ayri sinanir')
    # ---- ag + h (kart §3)
    smod = load_mod(os.path.join(ROOT, S['static_mod']), 'audit_static_ro'); xmod = load_mod(os.path.join(ROOT, 'export_graph.py'), 'export_graph_ro')
    Cmod = smod.const(pj(S['sb_dir'])); Nt = Net(Craw, Cmod, smod.hx)
    sb_bad = Nt.check_structure()
    # ---- kayit ve etiket dosyalari (egitim)
    rows = load_train_rows(S, Nt, train, gsplit, gband, fa, fb, fl, LOG, pj, relp, system, warn)
    A = rows['A']; N = len(A['record_id']); cA = A['c_A']
    # satir kumesi ve sayim dogrulamalari
    cnt_info = {}
    # K6 + K2
    ev = np.empty(N, dtype='<U8'); bad_ev = 0
    for i, rid in enumerate(A['record_id']):
        op = xmod.op_id_of(str(rid)); m0 = re.fullmatch(r'g(\d+)_d(\d+)', op); m1 = re.fullmatch(r'g(\d+)_d(\d+)_(drift|loadstep|n1)(\d+)', op)
        if m0: ev[i] = 'none'
        elif m1: ev[i] = m1.group(3)
        else: ev[i] = ''; bad_ev += 1
    n1_mis = int(((ev == 'n1') != (A['topology_id'] != 'base')).sum())
    A['event'] = ev
    ops = np.array([xmod.op_id_of(str(r)) for r in A['record_id']])
    pseudo = len(train) < 8                                                   # sozlesme: grup sayisi < 8 -> op_id sahte grup (yalniz gelistirme alt kumesi)
    gk = ops if pseudo else A['group_id']
    ref_k6 = dict(unparsable_record_op_id=bad_ev, n1_vs_topology_mismatch=n1_mis)
    # ---- satir kumesi sayilari
    n_sa = int((A['stage'] == 'a').sum()); n_sb = int((A['stage'] == 'b').sum()); t2m = A['bld']; n_t2 = int(t2m.sum())
    fam_counts = {}
    for st in ('a', 'b'):
        for fam in FAM_ALL:
            m = (A['stage'] == st) & (A['family'] == fam)
            if m.any(): fam_counts[(st, fam)] = dict(n=int(m.sum()), bld=int((m & A['bld']).sum()), empty=int((m & A['bld'] & (cA == 1) & (A['ysum'] == 0)).sum()))
    ok_counts = True; msgs = []
    if not subset:
        jc = [r for r in JR['counts']['rows'] if r[0] == 'train']; cols = JR['counts']['columns']; ji = {(r[1]): dict(zip(cols, r)) for r in jc}
        for st, key in (('a', 'sa'), ('b', 'sb')):
            exp = ji[key]['n_in_row_set']; got = n_sa if st == 'a' else n_sb
            if exp != got: ok_counts = False; msgs.append(f'join n_in_row_set {key}: rapor {exp} != denetci {got}')
        lf = LR_['by_family_split']
        for (st, fam), d in fam_counts.items():
            e = lf[stage_name(st)][fam]['train']
            for a, b in (('n', 'n'), ('bus_label_defined', 'bld'), ('empty_y_target', 'empty')):
                if e[a] != d[b]: ok_counts = False; msgs.append(f'localization {stage_name(st)}/{fam}/{a}: rapor {e[a]} != denetci {d[b]}')
        for st in ('a', 'b'):
            for fam in {f for (s_, f) in fam_counts if s_ == st}: pass
        exc_rep = LR_['rows']['S-b']['train']['n_excluded']
        if rows['n_excluded']['b'] != exc_rep: ok_counts = False; msgs.append(f"S-b dislanan: rapor {exc_rep} != denetci {rows['n_excluded']['b']}")
        if rows['n_excluded']['a'] != LR_['rows']['S-a']['train']['n_excluded']: ok_counts = False; msgs.append('S-a dislanan sayisi rapordan farkli')
        if not code_test:
            ex = EXPECT[system]
            if (n_sa, n_sb, n_t2, rows['n_excluded']['b']) != (ex['sa'], ex['sb'], ex['t2'], ex['excl']): ok_counts = False; msgs.append(f'kart §2.2 mutlak sayilar: {(n_sa, n_sb, n_t2, rows["n_excluded"]["b"])} != {tuple(ex.values())}')
    check('rowset_counts', ok_counts and rows['cA_family_bad'] == 0 and rows['ids_bad'] == 0, skipped_report_equality=subset, n_sa=n_sa, n_sb=n_sb, n_t2=n_t2, n_excluded=rows['n_excluded'],
          excluded_by_family=rows['excl_by_family'], by_family={f'{k[0]}/{k[1]}': v for k, v in fam_counts.items()}, problems=msgs, cA_family_violations=rows['cA_family_bad'], record_id_group_violations=rows['ids_bad'])
    check('k6_preconditions', bad_ev == 0 and n1_mis == 0, **ref_k6)
    # ---- K3 x K6 (madde 9)
    mine = Counter(zip(A['family'].tolist(), ev.tolist()))
    st_cols = STR['counts']['columns']; ix = {c: i for i, c in enumerate(st_cols)}
    theirs = Counter()
    for r in STR['counts']['rows']:
        if r[ix['split']] == 'train': theirs[(r[ix['K3_family']], r[ix['K6_event']])] += int(r[ix['n']])
    k3k6_ok = (dict(mine) == dict(theirs)) if not subset else None
    check('strata_k3k6', True if subset else k3k6_ok, skipped=subset, mine_cells=len(mine), report_cells=len(theirs), diff=None if subset or k3k6_ok else {str(k): (mine.get(k, 0), theirs.get(k, 0)) for k in set(mine) | set(theirs) if mine.get(k, 0) != theirs.get(k, 0)})
    # ---- K4 kesim noktalari
    q1 = q2 = None
    for p_, v in flatten_strings(STR.get('k4', {})):
        if any('q1' in t for t in p_) and v.startswith(('0x', '-0x')): q1 = float.fromhex(v)
        if any('q2' in t for t in p_) and v.startswith(('0x', '-0x')): q2 = float.fromhex(v)
    if q1 is None or q2 is None: raise AuditStop('strata_k3k6', 'strata report.json k4 q1/q2 hex bulunamadi')
    # ---- folds (madde 1, 8)
    from sklearn.model_selection import StratifiedGroupKFold
    def sgkf(nsp, seed, y, g):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore'); res = {}
            for k, (tr, te) in enumerate(StratifiedGroupKFold(n_splits=nsp, shuffle=True, random_state=seed).split(np.zeros((len(y), 1)), y, g)):
                for gg in np.unique(g[te]): res[str(gg)] = k
        return res
    band_row = A['band']; gks = np.array([str(x) for x in gk])
    outer_mine = sgkf(N_OUTER, SEEDS['outer'], band_row, gk)
    FJ = jload(P('folds.json'))
    try:
        oj = FJ['outer']; outer_theirs = {str(k): int(v) for k, v in oj['group_to_fold'].items()}
        inner_theirs = {int(e['outer_fold']): {str(k): int(v) for k, v in e['group_to_inner_fold'].items()} for e in FJ['inner']['per_outer_fold']}
        flag_pseudo = 'SAHTE' in str(oj.get('groups', ''))
    except (KeyError, TypeError, ValueError, AttributeError) as ex: raise AuditStop('folds', f'folds.json baseline_z1/1 biciminde degil: {ex!r}')
    reproduced = outer_theirs == outer_mine; use_theirs = False
    if not reproduced and pseudo and set(outer_theirs) == set(gks.tolist()) and all(0 <= f < N_OUTER for f in outer_theirs.values()):
        use_theirs = True; warn('sahte grup (op_id) dis kat atamasi yeniden uretilemedi; folds.json atamasi kullanildi (yalniz gelistirme alt kumesi)')
    outer_use = outer_theirs if use_theirs else outer_mine
    foldrow = np.array([outer_use[g] for g in gks], np.int64); inner_mine = {}
    for k in range(N_OUTER):
        tr = np.where(foldrow != k)[0]; inner_mine[k] = sgkf(N_INNER, SEEDS['inner'], band_row[tr], gk[tr])
    inner_ok = all(inner_theirs.get(k) == inner_mine[k] for k in range(N_OUTER))
    if not inner_ok and use_theirs and all(set(inner_theirs.get(k, {})) == {g for g, f in outer_use.items() if f != k} for k in range(N_OUTER)): inner_mine = inner_theirs; warn('ic kat atamasi yeniden uretilemedi; folds.json atamasi kullanildi'); inner_ok_eff = True
    else: inner_ok_eff = inner_ok
    gband_of = dict(zip(gks.tolist(), band_row.tolist())); per_fold = {}; stat_msgs = []
    pf_theirs = {int(e['fold']): e for e in oj.get('per_fold', [])}
    for k in range(N_OUTER):
        gk_k = sorted(g for g, f in outer_use.items() if f == k); m = foldrow == k
        per_fold[k] = dict(n_groups_test=len(gk_k), n_groups_train=len(outer_use) - len(gk_k), n_rows_test=int(m.sum()), n_rows_train=int((~m).sum()), band_groups_test={str(b): int(sum(1 for g in gk_k if gband_of[g] == b)) for b in (0, 1, 2) if any(gband_of[g] == b for g in gk_k)}, n_pos=int(cA[m].sum()))
        e = pf_theirs.get(k)
        if e is None: stat_msgs.append(f'folds.json per_fold {k} yok'); continue
        for nm in ('n_groups_test', 'n_groups_train', 'n_rows_test', 'n_rows_train'):
            if e.get(nm) != per_fold[k][nm]: stat_msgs.append(f'per_fold {k} {nm}: rapor {e.get(nm)} != denetci {per_fold[k][nm]}')
        if {str(a): int(b) for a, b in e.get('band_groups_test', {}).items()} != per_fold[k]['band_groups_test']: stat_msgs.append(f'per_fold {k} band_groups_test farkli')
    pio = {int(e['outer_fold']): e for e in FJ['inner']['per_outer_fold']}
    for k in range(N_OUTER):
        trk = np.where(foldrow != k)[0]; ifo = np.array([inner_mine[k][g] for g in gks[trk]]); mine_n = [int((ifo == j).sum()) for j in range(N_INNER)]
        if pio.get(k, {}).get('n_rows') != mine_n: stat_msgs.append(f'inner {k} n_rows: rapor {pio.get(k, {}).get("n_rows")} != denetci {mine_n}')
    disj = len(outer_use) == len(set(gks.tolist())) and set(outer_use) == set(gks.tolist()) and all(0 <= f < N_OUTER for f in outer_use.values())
    inner_disj = all(set(inner_mine[k]) == {g for g, f in outer_use.items() if f != k} for k in range(N_OUTER))
    check('folds', disj and inner_disj and (reproduced or use_theirs) and inner_ok_eff and not stat_msgs and flag_pseudo == pseudo, outer_equal=reproduced, inner_equal=inner_ok, pseudo_groups=pseudo, producer_pseudo_flag=flag_pseudo,
          fallback_to_folds_json_used=use_theirs, groups_disjoint_cover=disj and inner_disj, per_outer_fold=per_fold, problems=stat_msgs[:10],
          inner_sizes={k: dict(Counter(inner_mine[k].values())) for k in range(N_OUTER)})
    # ---- oof dosyalari
    O1 = np.load(P('oof_t1.npz'), allow_pickle=False); O2 = np.load(P('oof_t2.npz'), allow_pickle=False)
    s1, d1, rid1, fold1 = parse_oof(O1, 't1'); s2, _, rid2, fold2 = parse_oof(O2, 't2')
    mlp_seeds = sorted(k[1] for k in s1 if k[0] == 'm_mlp')
    exp_seeds = SEEDS['model']
    oof_ok = True; oof_msgs = []
    if not np.array_equal(rid1.astype(str), A['record_id'].astype(str)): oof_ok = False; oof_msgs.append('oof_t1 record_id satir kumesi/sirasi denetcinin T1 kumesinden farkli')
    if not np.array_equal(fold1.astype(np.int64), foldrow): oof_ok = False; oof_msgs.append('oof_t1 fold, denetcinin dis kat atamasindan farkli')
    ids2 = np.where(t2m)[0]
    if 'bus_ids' in O2.files and [int(x) for x in O2['bus_ids']] != list(Nt.nonref): oof_ok = False; oof_msgs.append('oof_t2 bus_ids REF disi artan bara indisi degil')
    if not np.array_equal(rid2.astype(str), A['record_id'][ids2].astype(str)): oof_ok = False; oof_msgs.append('oof_t2 record_id = T1 ∩ bus_label_defined (ayni sira) degil')
    if not np.array_equal(fold2.astype(np.int64), foldrow[ids2]): oof_ok = False; oof_msgs.append('oof_t2 fold uyusmuyor')
    need = ['b_j', 'b_lnr', 'm_mask', 'm_lr_res', 'm_lr_full', 'm_lr_full_topo', 'k_shuf']
    for a in need:
        if (a, None) not in s1: oof_ok = False; oof_msgs.append(f'score__{a} yok')
    for a in need[:-1]:
        if (a, None) not in d1: oof_ok = False; oof_msgs.append(f'decision__{a} yok')
    if mlp_seeds != exp_seeds: oof_ok = False; oof_msgs.append(f'M-MLP tohumlari {mlp_seeds} != {exp_seeds}')
    for s_ in exp_seeds:
        if ('m_mlp', s_) not in d1: oof_ok = False; oof_msgs.append(f'decision__M-MLP__s{s_} yok')
    for key, arr in list(s1.items()) + list(d1.items()):
        if np.asarray(arr).shape != (N,) or not np.isfinite(np.asarray(arr, np.float64)).all(): oof_ok = False; oof_msgs.append(f'oof_t1 {key} boyut/sonlulik')
    for a in ('l_lnr', 'l_lr'):
        if (a, None) not in s2: oof_ok = False; oof_msgs.append(f'oof_t2 score__{a} yok')
    S2 = {}
    for a in ('l_lnr', 'l_lr'):
        if (a, None) in s2:
            m_ = np.asarray(s2[(a, None)], np.float64)
            if m_.ndim == 2 and m_.shape == (len(ids2), NBUS): m_ = np.delete(m_, REF, axis=1)
            if m_.shape != (len(ids2), NBUS - 1) or not np.isfinite(m_).all(): oof_ok = False; oof_msgs.append(f'oof_t2 {a} boyut/sonlulik {m_.shape}')
            else: S2[a] = m_
    check('oof_integrity', oof_ok, problems=oof_msgs, n_t1=N, n_t2=len(ids2), mlp_seeds=mlp_seeds)
    if not oof_ok: raise AuditStop('oof_integrity', 'oof dosyalari kartla uyusmuyor; sonraki hesaplar yapilamaz: ' + '; '.join(oof_msgs[:4]))
    # ---- ozellikler (izinli uyeler -> bloklar)
    allowed = {k: A[k] for k in FEATURE_INPUTS}
    B = build_blocks(Nt, allowed)
    xc_imp = canon_block(Nt, B, xmod.canon_xhat); xc_my = my_canon(B['xhat_raw'], NBUS, REF)
    canon_diff = float(np.abs(xc_imp - xc_my).max())
    fin = {v: None for v in ('V-mask', 'V-res', 'V-full', 'V-full-topo')}
    vocab_all = topo_vocab(B['topo'])
    for v in fin: fin[v] = check_finite(assemble(v, B, xc_imp, vocab_all), Nt, v)
    check('features_integrity', not sb_bad and B['h_maxdiff'] <= TOL_H and canon_diff <= 1e-12 and all(x is None for x in fin.values()),
          structure_problems=sb_bad, h_consistency_max_abs=B['h_maxdiff'], h_channels_checked=B['h_nch'], canon_xhat_vs_independent_max_abs=canon_diff, nan_inf=fin,
          input_members_only=sorted(FEATURE_INPUTS), non_input_fields_never_passed=list(NOT_INPUT))
    # ---- parametresiz kollar (tum satirlar) ve esikleri
    ab = B['ab']; av = B['av']; dof = av.sum(1) - Nt.NST
    dof_bad = int((dof <= 0).sum())
    from scipy.stats import chi2
    if dof_bad: raise AuditStop('param_free', f'dof <= 0 olan {dof_bad} satir')
    with np.errstate(all='ignore'):
        bj = np.minimum(-chi2.logsf(B['J'], dof), 700.0)
    bln = B['top1'].copy()
    pf = {'b_j': bj, 'b_lnr': bln}
    msgs = []; pf_diff = {}
    for a, mine_s in pf.items():
        got = np.asarray(s1[(a, None)], np.float64); d = float(np.max(np.abs(got - mine_s))); pf_diff[a] = d
        if d > TOL_PF * max(1.0, float(np.abs(mine_s).max())): msgs.append(f'{a} skorlari yeniden hesaptan farkli (maks |fark| {d:.3g})')
    # L-LNR
    L_lnr = np.zeros((N, NBUS - 1))
    for j, b in enumerate(Nt.nonref):
        ch = [i for i in range(Nt.M) if b in Nt.chan_buses[i]]
        if ch: L_lnr[:, j] = ab[:, ch].max(1)
    if 'l_lnr' in S2:
        d = float(np.max(np.abs(S2['l_lnr'] - L_lnr[ids2]))); pf_diff['l_lnr'] = d
        if d > TOL_PF: msgs.append(f'L-LNR skorlari yeniden hesaptan farkli (maks |fark| {d:.3g})')
    # esikler (B-J, B-LNR): dis kat k icin egitim katlarinin temiz skorlarinin 0.95 niceligi ('higher'); karar tekrari
    thr_pf = {a: {} for a in pf}; dec_msgs = []
    for a, sc in pf.items():
        for k in range(N_OUTER):
            tr = (foldrow != k) & (cA == 0); thr = float(np.quantile(sc[tr], 0.95, method='higher')); thr_pf[a][k] = thr
            te = foldrow == k
            if not np.array_equal(np.asarray(d1[(a, None)])[te].astype(bool), sc[te] >= thr): dec_msgs.append(f'{a} kat {k}: decision != 1[skor>=esik]')
            if a == 'b_j' and thr == 700.0: dec_msgs.append(f'B-J kat {k} esigi 700.0 (kart §4.1: durur)')
    check('param_free_arms', not msgs and not dec_msgs, max_abs_score_diff=pf_diff, problems=msgs + dec_msgs, thresholds={a: {k: v for k, v in t.items()} for a, t in thr_pf.items()},
          note='B-J, B-LNR (T1) ve L-LNR (T2) parametresiz: tum satirlarda kaynaktan yeniden hesaplandi')
    # ---- esik ve karar tutarliligi (ogrenilmis kollar): tek esikle ayrilabilirlik
    sep_msgs = []; sep_thr = {}
    for (a, sd), sc in s1.items():
        if a in ('b_j', 'b_lnr'): continue
        dkey = (a, sd)
        if dkey not in d1:
            if a != 'k_shuf': sep_msgs.append(f'{a} icin decision yok')
            continue
        dec = np.asarray(d1[dkey]).astype(bool); sc = np.asarray(sc, np.float64)
        for k in range(N_OUTER):
            te = foldrow == k; s_k = sc[te]; d_k = dec[te]
            lo = s_k[~d_k].max() if (~d_k).any() else -np.inf; hi = s_k[d_k].min() if d_k.any() else np.inf
            if not (lo < hi): sep_msgs.append(f'{a}{"" if sd is None else "/"+str(sd)} kat {k}: decision tek esikle ayrilamiyor')
            sep_thr[(a, sd, k)] = (float(lo), float(hi))
    check('decision_threshold_consistency', not sep_msgs, problems=sep_msgs[:12], n_checked=len(sep_thr))
    # ---- rapor
    RP = jload(P('report.json'))
    rep_msgs = []
    if RP.get('schema') != 'baseline_z1/1': rep_msgs.append(f"report.json schema {RP.get('schema')!r} != baseline_z1/1")
    if RP.get('train_only') is not True: rep_msgs.append('report.json train_only != true')
    if RP.get('system') != system: rep_msgs.append('report.json system farkli')
    if not partial and not (RP.get('full_run') is True and RP.get('dev_pseudo_groups') is False): rep_msgs.append('tam kipte report.full_run=true ve dev_pseudo_groups=false olmali')
    if subset and RP.get('full_run') is True: rep_msgs.append('alt kume kosusu full_run=true diyor')
    if RP.get('dev_pseudo_groups') is not pseudo: rep_msgs.append(f"report.dev_pseudo_groups {RP.get('dev_pseudo_groups')!r} != denetci {pseudo}")
    if RP.get('group_ids') is not None and [int(x) for x in RP['group_ids']] != train: rep_msgs.append('report.group_ids egitim grup listesinden farkli')
    PCm = RP.get('counts', {}); cm = []
    def eqc(name, got, exp):
        if got != exp: cm.append(f'{name}: rapor {got!r} != denetci {exp!r}')
    eqc('n_rows_T1', PCm.get('n_rows_T1'), N); eqc('n_S_a', PCm.get('n_S_a'), n_sa); eqc('n_S_b', PCm.get('n_S_b'), n_sb); eqc('n_T2', PCm.get('n_T2'), n_t2)
    eqc('n_c_A1', PCm.get('n_c_A1'), int((cA == 1).sum())); eqc('n_c_A0', PCm.get('n_c_A0'), int((cA == 0).sum())); eqc('n_excluded_S_b', PCm.get('n_excluded_S_b'), rows['n_excluded']['b'])
    for st in ('a', 'b'):
        eqc(f'family_in_row_set.{st}', PCm.get('family_in_row_set', {}).get(st), {f: d['n'] for (s_, f), d in fam_counts.items() if s_ == st})
        eqc(f'excluded_by_family.{st}', {f: int(sum(v.values())) for f, v in PCm.get('excluded_by_family_and_reason', {}).get(st, {}).items()}, rows['excl_by_family'][st])
    emp = {f: int(sum(d['empty'] for (s_, f2), d in fam_counts.items() if f2 == f)) for f in ATTACK_T2}
    eqc('empty_y_target_attack_rows_by_family', PCm.get('empty_y_target_attack_rows_by_family'), emp)
    check('report_header_counts', not rep_msgs and not cm, problems=rep_msgs + cm, note='report.json basligi, full_run/pseudo bayraklari ve counts blogu denetcinin sayimiyla karsilastirildi')
    try: R['info']['producer_extra_fields'] = dict(layer_notes=RP.get('layer_notes'), constant_bus_models_inner=RP.get('t2', {}).get('L-LR', {}).get('constant_bus_models_inner'), nonconverged_fits=RP.get('t2', {}).get('L-LR', {}).get('nonconverged_fits'))
    except AttributeError: pass                                                  # bilinmeyen/ek uretici alanlari yok sayilir, yalniz bilgi olarak kaydedilir
    # ---- esik: rapordaki dis kat esikleriyle karar tutarliligi (butun kollar)
    thr_msgs = []; thr_rep = {}
    armname = {'b_j': 'B-J', 'b_lnr': 'B-LNR', 'm_mask': 'M-MASK', 'm_lr_res': 'M-LR-res', 'm_lr_full': 'M-LR-full', 'm_lr_full_topo': 'M-LR-full-topo', 'm_mlp': 'M-MLP'}
    for (a, sd), sc in s1.items():
        if a not in armname or (a, sd) not in d1: continue
        try:
            th = RP['t1'][armname[a]]['primary']['outer_fold_thresholds']
            if sd is not None: th = th[SEEDS['model'].index(sd)]
            th = [float(x) for x in th]
        except (KeyError, IndexError, ValueError, TypeError): thr_msgs.append(f'{armname[a]}{"" if sd is None else "/s" + str(sd)}: rapor esikleri okunamadi'); continue
        thr_rep[(a, sd)] = th; sc_ = np.asarray(sc, np.float64); dd = np.asarray(d1[(a, sd)]).astype(bool)
        for k in range(N_OUTER):
            te = foldrow == k
            if not np.array_equal(dd[te], sc_[te] >= th[k]): thr_msgs.append(f'{armname[a]}{"" if sd is None else "/s" + str(sd)} kat {k}: decision != 1[skor >= rapor esigi]')
    check('decision_vs_report_thresholds', not thr_msgs, problems=thr_msgs[:12], n_arms_checked=len(thr_rep))
    # ---- hp_trials (kart §4.3)
    hp = hp_check(P('hp_trials.jsonl'), RP)
    check('hp_trials', not hp['problems'], problems=hp['problems'][:15], n_trials=hp['n'], selected={f'{a}/{k}': v for (a, k), v in hp['selected_rule'].items()} if hp['n'] else {})
    # ---- yeniden uydurma: dis kat 0 (madde 3)
    if skip_refit: warn('--skip-refit: kat 0 yeniden uydurma atlandi (delivery_verdict false)')
    else: refit_checks(R, check, warn, Nt, A, B, xc_imp, foldrow, inner_mine, s1, d1, hp, thr_pf, bj, bln, cA, band_row, gk, S, thr_rep.get(('m_lr_full', None), [None])[0])
    # ---- metrikler
    leaves, info = build_metrics(Nt, A, B, s1, d1, S2, ids2, foldrow, gk, cA, q1, q2, system, S, mlp_seeds, thr_pf, bj, dof, nb, skip_boot)
    R['info']['metrics_summary'] = info
    cmp_ = compare_leaves(RP, leaves)
    cats = {'core': 'metrics_core', 'fold': 'metrics_fold', 'secondary': 'metrics_secondary', 'strata': 'metrics_strata', 'boot': 'metrics_bootstrap', 't2': 'metrics_t2'}
    agg = defaultdict(lambda: dict(n=0, ok=0, missing=0, ambiguous=0, mismatch=0, max_abs=0.0, fails=[], optional_missing=0))
    for c, s_ in cmp_.items():
        a = agg[cats.get(c, c)]
        for k in ('n', 'ok', 'missing', 'ambiguous', 'mismatch'): a[k] += s_[k]
        a['max_abs'] = max(a['max_abs'], s_['max_abs']); a['fails'] += s_['fails'][:12]; a['optional_missing'] += s_['optional_missing']
    for name in ('metrics_core', 'metrics_fold', 'metrics_secondary', 'metrics_strata', 'metrics_bootstrap', 'metrics_t2'):
        a = agg.get(name)
        if a is None: a = dict(n=0, ok=0, missing=0, ambiguous=0, mismatch=0, max_abs=0.0, fails=[], optional_missing=0)
        a['fails'] = a['fails'][:15]
        if skip_boot and name == 'metrics_bootstrap': check(name, True, skipped=True, **{k: v for k, v in a.items()})
        else: check(name, a['n'] > 0 and a['missing'] == 0 and a['mismatch'] == 0, tol=TOL_MET, **a)
    # ---- K-SHUF (madde 6)
    ks = np.asarray(s1[('k_shuf', None)], np.float64); ks_auc = roc_pr(cA, ks)[0]
    check('kshuf_auc', ks_auc <= 0.55, auc=ks_auc, limit=0.55)
    # ---- izin listesi (madde 5), tohumlar (madde 8), manifest, erisim gunlugu (madde 1)
    MF = jload(P('manifest.json'))
    schema = jload(pj(S['schema'])); LOG.log(pj(S['schema']), 'lock', rel=S['schema'])
    allow = set(schema[S['allow_key']]) - {'kappa_id', 'channel_meta'}; forbid = set(x for v in schema['forbid'].values() for x in v)
    allow_check(MF, allow, forbid, check, warn)
    seeds_check(MF, FJ, mlp_seeds, check, warn)
    manifest_misc(MF, P, names, ver, check, warn, pj, train, ROOT)
    access_check(P('access_log.jsonl'), S, train, train_set, allsplit_groups, fa, fb, fl, sha_file(cp), STR, JR, LR_, check, warn, partial, system, pj, relp, subset, ZD, ZC, ZB)
    R['info']['seconds'] = round(time.time() - t0, 1)
    R['info']['t1_rows'] = N; R['info']['t2_rows'] = len(ids2); R['info']['k4_cuts'] = [q1.hex(), q2.hex()]
    R['info']['assumptions'] = ASSUMPTIONS


ASSUMPTIONS = [
    'F1 (kok karari) LR skoru = decision_function, MLP skoru = cikis logiti; p >= 0.5 <=> skor >= 0; manifest.score_type.',
    'F2 StandardScaler: ddof=0; NaN (eksik telemetri z/sigma) fit sirasinda yok sayilir, donusumde 0 yapilir (kart §3 "olcekleme sonrasi 0" okumasi).',
    'F3 T1 satir sirasi: once S-a (artan group_id, grup ici kayit sirasi) sonra S-b; dis kat y = group_band, groups = group_id (kart §4.2).',
    'F4 K-SHUF: grup basina T1 c_A dizisi = grubun T1 satirlari (S-a sonra S-b) T1 sirasiyla; rng.permutation her grupta artan group_id sirasiyla; kat 0 icin yeniden uydurma denetlenir.',
    'F5 K3/K6/K1/K2/K4/K5/stealth katman hucreleri: n, capture (c_A=1 satirlarda decision ortalamasi), false_alarm (c_A=0 satirlarda); bos hucre yaprak uretmez; M-MLP katmanlari tohum ortalamasi.',
    'F6 T2 "all" kumesi yalniz bara basina AUC icin (kart §2.2 (ii)); kayit duzeyi metrikler ve Jaccard yalniz saldiri kumesinde, bos y_target cikarilarak.',
    'F7 report.json baseline_z1/1 sozlesmesi kesin yollarla okunur (getp); eksik zorunlu yaprak FAIL. ci95 ve n_boot_undefined bootstrap ile yeniden hesaplanir (grup yeterli istatistikleri, Ranker).',
    'F8 (kok karari) sahte grup: grup sayisi < 8 ise grup anahtari op_id (record_id ikinci parca); bootstrap grup sirasi np.unique (sozluksel). Yeniden uretilemezse folds.json atamasi kullanilir (yalniz alt kume).',
    'F9 Olcekleyici: NaN yok sayilarak ddof=0; std < 10*eps -> 1; tumu NaN sutun ortalama 0 std 1; donusumden sonra NaN -> 0.',
]


def flatten_strings(o, path=()):
    if isinstance(o, dict):
        for k, v in o.items(): yield from flatten_strings(v, path + (norm_tok(k),))
    elif isinstance(o, str): yield path, o


def pick(d, names):
    if not isinstance(d, dict): raise AuditStop('folds', 'folds.json bir sozluk degil')
    nm = {norm_tok(k): k for k in d}
    for n in names:
        if norm_tok(n) in nm: return d[nm[norm_tok(n)]]
    raise AuditStop('folds', f'folds.json alani yok: {names}')


def parse_assign(o):
    if not isinstance(o, dict): raise AuditStop('folds', 'atama bir sozluk degil')
    vals = list(o.values())
    if vals and all(isinstance(v, list) for v in vals):
        res = {}
        for k, v in o.items():
            for g in v: res[int(g)] = int(k)
        return res
    return {int(k): int(v) for k, v in o.items()}


def parse_oof(Z, task):
    sc, dc = {}, {}; rid = fold = None
    for k in Z.files:
        n = norm_tok(k)
        if n == 'record_id': rid = Z[k]; continue
        if n in ('fold', 'kat', 'outer_fold'): fold = Z[k]; continue
        m = re.match(r'^(score|skor|decision|karar)_+(.+)$', n)
        if not m: continue
        kind = 'score' if m.group(1) in ('score', 'skor') else 'decision'; rest = m.group(2); arm = None; seed = None
        for a in sorted(ARM_NORM, key=len, reverse=True):
            if rest == a: arm = a; break
            if rest.startswith(a + '_'):
                mm = re.fullmatch(r's?(\d{8})', rest[len(a) + 1:])
                if mm: arm = a; seed = int(mm.group(1)); break
        if arm is None: continue
        (sc if kind == 'score' else dc)[(arm, seed)] = Z[k]
    if rid is None or fold is None: raise AuditStop('oof_integrity', f'oof_{task}.npz record_id/fold yok')
    return sc, dc, rid, fold


def cfg_of(rec):
    c = rec.get('config')
    if not isinstance(c, dict): c = rec
    d = {}
    for k, v in c.items():
        n = norm_tok(k)
        if n == 'c': d['C'] = float(v)
        elif n in ('hidden_layer_sizes', 'hidden'): d['h'] = tuple(int(x) for x in (v if isinstance(v, (list, tuple)) else [v]))
        elif n == 'alpha': d['alpha'] = float(v)
    return d


def hp_check(path, RP=None):
    probs = []; trials = defaultdict(list); n = 0; refits = defaultdict(list)
    with open(path, encoding='utf-8') as f:
        for ln, line in enumerate(f):
            if not line.strip(): continue
            try: rec = json.loads(line)
            except Exception: probs.append(f'satir {ln + 1}: JSON degil'); continue
            n += 1
            arm = norm_tok(rec.get('arm', rec.get('kol', '')))
            if rec.get('role') == 'outer_refit':
                fk0 = [k for k in rec if norm_tok(k) in ('outer_fold', 'fold', 'kat')]
                if fk0: refits[(arm, int(rec[fk0[0]]))].append(dict(cfg=cfg_of(rec), seed=rec.get('seed')))
                continue
            fk = [k for k in rec if norm_tok(k) in ('outer_fold', 'fold', 'kat')]
            if arm not in [norm_tok(a) for a in LEARNED_HP] or not fk: probs.append(f'satir {ln + 1}: kol/kat taninmadi'); continue
            mean = None
            for k in rec:
                if norm_tok(k) in ('mean_auc', 'mean_inner_auc', 'inner_auc_mean', 'mean_inner_macro_auc', 'score', 'mean'): mean = float(rec[k])
            lst = None
            for k in rec:
                if norm_tok(k) in ('inner_auc', 'inner_aucs', 'inner_macro_auc', 'fold_auc', 'aucs'): lst = [float(x) for x in rec[k]]
            if lst is not None:
                if len(lst) != N_INNER: probs.append(f'{arm}: inner_auc {len(lst)} deger (beklenen {N_INNER})')
                if mean is None: mean = float(np.mean(lst))
                elif abs(float(np.mean(lst)) - mean) > 1e-15: probs.append(f'{arm} kat {rec[fk[0]]}: mean_auc != mean(inner_auc) (float64 tam esitlik)')
            if mean is None: probs.append(f'satir {ln + 1}: ortalama AUC yok'); continue
            trials[(arm, int(rec[fk[0]]))].append(dict(cfg=cfg_of(rec), mean=mean, sel=bool(rec.get('selected', False)), has_sel='selected' in rec))
    sel_rule = {}
    for a in LEARNED_HP:
        an = norm_tok(a)
        for k in range(N_OUTER):
            T = trials.get((an, k), [])
            if len(T) != 6: probs.append(f'{a} kat {k}: {len(T)} deneme (beklenen 6)'); continue
            if an == 'm_mlp':
                grid = {(h, al) for h, al in MLP_GRID}; got = {(t['cfg'].get('h'), t['cfg'].get('alpha')) for t in T}
                best = sorted(T, key=lambda t: (-t['mean'], sum(t['cfg'].get('h', (0,))), -t['cfg'].get('alpha', 0)))[0]
            else:
                grid = set(LR_GRID); got = {t['cfg'].get('C') for t in T}
                best = sorted(T, key=lambda t: (-t['mean'], t['cfg'].get('C', 1e9)))[0]
            if got != grid: probs.append(f'{a} kat {k}: yapilandirma izgarasi kartla uyusmuyor ({sorted(map(str, got))})')
            sel_rule[(a, k)] = best['cfg']
            rf = refits.get((an, k), []); need_n = 5 if an == 'm_mlp' else 1
            if len(rf) != need_n: probs.append(f'{a} kat {k}: dis yeniden uydurma satiri {len(rf)} (beklenen {need_n})')
            elif any(r['cfg'] != best['cfg'] for r in rf): probs.append(f'{a} kat {k}: dis yeniden uydurma yapilandirmasi secilenden farkli')
            elif an == 'm_mlp' and sorted(int(r['seed']) for r in rf) != SEEDS['model']: probs.append(f'{a} kat {k}: dis yeniden uydurma tohumlari {SEEDS["model"]} degil')
            if RP is not None:
                try:
                    if an == 'm_mlp': rc = RP['t1']['M-MLP']['chosen_configs_per_outer_fold'][k]; got = dict(h=tuple(int(x) for x in rc['hidden_layer_sizes']), alpha=float(rc['alpha']))
                    elif an == 'l_lr': got = dict(C=float(RP['t2']['L-LR']['chosen_C_per_outer_fold'][k]))
                    else: got = dict(C=float(RP['t1'][a]['chosen_C_per_outer_fold'][k]))
                    if got != best['cfg']: probs.append(f'{a} kat {k}: report secilen yapilandirma {got} != kural {best["cfg"]}')
                except (KeyError, IndexError, TypeError, ValueError): probs.append(f'{a} kat {k}: report secilen yapilandirma okunamadi')
            flagged = [t for t in T if t['sel']]
            if any(t['has_sel'] for t in T):
                if len(flagged) != 1: probs.append(f'{a} kat {k}: {len(flagged)} secili yapilandirma')
                elif flagged[0]['cfg'] != best['cfg']: probs.append(f'{a} kat {k}: secili yapilandirma secim kuralindan farkli')
    return dict(problems=probs, n=n, selected_rule=sel_rule)


# ---------------------------------------------------------------- egitim satirlarini yukle
def load_train_rows(S, Nt, train, gsplit, gband, fa, fb, fl, LOG, pj, relp, system, warn):
    NBUS = Nt.NB; keys = ('record_id', 'group_id', 'split', 'attack_family', 'c_A', 'se_code', 'z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'iters', 'topology_id')
    cols = defaultdict(list); ids_bad = 0; cA_bad = 0; n_excl = {'a': 0, 'b': 0}; excl_fam = {'a': Counter(), 'b': Counter()}
    meta_keys = ['record_id', 'group_id', 'attack_family', 'c_A', 'topology_id', 'stage', 'band', 'stealth_pass', 'stealth_pass_cal', 'target_magnitude', 'dos_rate', 'rtu_lost', 'bld', 'ysum', 'Y']
    for st in ('a', 'b'):
        for g in train:
            members = list(REC_A) if st == 'a' else list(REC_B) + (['stealth_pass_cal'] if S['cal'] else [])
            lk = fa if st == 'a' else fb
            fn = f'records_g{g}.npz'; d = S['sa_dir'] if st == 'a' else S['sb_dir']
            Rz = read_npz(pj(f'{d}/{fn}'), members, LOG, 'stat', 'train', 'records', f'{d}/{fn}', lk.get(fn), 'sources')
            n = len(Rz['record_id']); rid = Rz['record_id'].astype(str); fam = Rz['attack_family'].astype(str); se = Rz['se_code'].astype(str)
            if (Rz['split'].astype(str) != 'train').any() or (np.asarray(Rz['group_id']) != g).any(): raise AuditStop('sources', f'{fn}: split/group_id beklenenden farkli')
            for x in rid:
                m = re.match(r'^([ab]):g(\d+)_', x)
                if m is None or m.group(1) != st or int(m.group(2)) != g: ids_bad += 1
            if len(set(rid.tolist())) != n: ids_bad += 1
            sel = (se == 'ok') if st == 'a' else ((se == 'ok') & (np.asarray(Rz['feasible']).astype(np.int64) == 1))
            n_excl[st] += int((~sel).sum())
            for f_ in fam[~sel]: excl_fam[st][str(f_)] += 1
            cA = np.asarray(Rz['c_A']).astype(np.int64)
            if not np.isin(cA[sel], (0, 1)).all(): raise AuditStop('rowset_counts', f'{fn}: c_A {{0,1}} disinda')
            cA_bad += int(sum(1 for c_, f_ in zip(cA[sel], fam[sel]) if c_ != expected_family_cA(str(f_))))
            # yerellestirme etiketi (kayit dosyasindaki satir kumesi sirasiyla)
            lfn = f'labels_loc_s{st}_g{g}.npz'
            Lz = read_npz(pj(f"{S['loc_dir']}/{lfn}"), list(LAB_M), LOG, 'stat', 'train', 'labels', f"{S['loc_dir']}/{lfn}", fl.get(lfn), 'sources')
            if not np.array_equal(Lz['record_id'].astype(str), rid[sel]): raise AuditStop('rowset_counts', f'{lfn}: record_id kayit satir kumesiyle ayni degil')
            Y = np.asarray(Lz['y_target']).astype(bool); bld = np.asarray(Lz['bus_label_defined']).astype(bool)
            if Y.shape != (int(sel.sum()), NBUS): raise AuditStop('rowset_counts', f'{lfn}: y_target sekli {Y.shape}')
            if Y[:, Nt.REF].any(): raise AuditStop('rowset_counts', f'{lfn}: REF sutununda 1 var')
            for k in keys:
                if k in ('record_id', 'group_id', 'attack_family', 'c_A', 'topology_id'): continue
                if k in ('split', 'se_code'): continue
                cols[k].append(np.asarray(Rz[k])[sel])
            cols['record_id'].append(rid[sel]); cols['group_id'].append(np.full(int(sel.sum()), g, np.int64)); cols['attack_family'].append(fam[sel]); cols['c_A'].append(cA[sel])
            cols['topology_id'].append(Rz['topology_id'].astype(str)[sel]); cols['stage'].append(np.full(int(sel.sum()), st)); cols['band'].append(np.full(int(sel.sum()), gband[g], np.int64))
            ns = int(sel.sum())
            cols['stealth_pass'].append(np.asarray(Rz['stealth_pass'])[sel].astype(np.int64) if st == 'b' else np.full(ns, -9, np.int64))
            cols['stealth_pass_cal'].append(np.asarray(Rz['stealth_pass_cal'])[sel].astype(np.int64) if (st == 'b' and S['cal']) else np.full(ns, -9, np.int64))
            cols['target_magnitude'].append(np.asarray(Rz['target_magnitude'], np.float64)[sel] if st == 'b' else np.full(ns, np.nan))
            cols['dos_rate'].append(np.asarray(Rz['dos_rate'], np.float64)[sel] if st == 'b' else np.full(ns, np.nan))
            cols['rtu_lost'].append(Rz['rtu_lost'].astype(str)[sel] if st == 'b' else np.full(ns, '[]'))
            cols['bld'].append(bld); cols['ysum'].append(Y.sum(1)); cols['Y'].append(np.delete(Y, Nt.REF, axis=1))
    A = {}
    for k, v in cols.items(): A[k] = np.concatenate(v) if v[0].ndim == 1 else np.concatenate(v, axis=0)
    A['family'] = A['attack_family']
    return dict(A=A, ids_bad=ids_bad, cA_family_bad=cA_bad, n_excluded=n_excl, excl_by_family={st: dict(c) for st, c in excl_fam.items()})


# ---------------------------------------------------------------- yeniden uydurma (madde 3)
def refit_checks(R, check, warn, Nt, A, B, xc, foldrow, inner_mine, s1, d1, hp, thr_pf, bj, bln, cA, band_row, gid, S, rep_thr0=None):
    k0 = 0; tr = np.where(foldrow != k0)[0]; te = np.where(foldrow == k0)[0]
    # B-J (kat 0): skor + esik zaten tum satirlarda; burada ayrica kat 0 esigi ve yakalama bagimsiz yeniden
    got = np.asarray(s1[('b_j', None)], np.float64)
    d_bj = float(np.max(np.abs(got[te] - bj[te])))
    thr_bj = float(np.quantile(bj[tr][cA[tr] == 0], 0.95, method='higher'))
    dec_ok = np.array_equal(np.asarray(d1[('b_j', None)])[te].astype(bool), bj[te] >= thr_bj)
    check('refit_fold0_b_j', d_bj <= TOL_REFIT and dec_ok, max_abs_score_diff=d_bj, threshold=thr_bj, decision_equal=bool(dec_ok), tol=TOL_REFIT)
    # M-LR-full kat 0
    sel_cfg = hp['selected_rule'].get(('M-LR-full', 0))
    if sel_cfg is None: check('refit_fold0_m_lr_full', False, why='hp_trials secili C bulunamadi'); return
    C = sel_cfg['C']; y = cA
    voc = topo_vocab(B['topo'][tr]); Xtr = assemble('V-full', sub_blocks(B, tr), xc[tr], voc); Xte = assemble('V-full', sub_blocks(B, te), xc[te], voc)
    mu, sd = fit_scaler(Xtr); m = fit_lr(apply_scaler(Xtr, mu, sd), y[tr], C)
    Zte = apply_scaler(Xte, mu, sd); dfn = m.decision_function(Zte); pr = dfn; prb = m.predict_proba(Zte)[:, 1]
    gotm = np.asarray(s1[('m_lr_full', None)], np.float64)[te]
    d_p = float(np.max(np.abs(gotm - pr))); d_d = float(np.max(np.abs(gotm - prb)))
    # inner OOF -> esik
    oof = np.zeros(len(tr)); gtr = gid[tr]; im = inner_mine[k0]; ifold = np.array([im[str(g)] for g in gtr])
    for j in range(N_INNER):
        itr = np.where(ifold != j)[0]; ite = np.where(ifold == j)[0]; gi = tr[itr]; gt = tr[ite]
        v2 = topo_vocab(B['topo'][gi]); X1 = assemble('V-full', sub_blocks(B, gi), xc[gi], v2); X2 = assemble('V-full', sub_blocks(B, gt), xc[gt], v2)
        mu2, sd2 = fit_scaler(X1); m2 = fit_lr(apply_scaler(X1, mu2, sd2), y[gi], C); oof[ite] = m2.decision_function(apply_scaler(X2, mu2, sd2))
    thr = float(np.quantile(oof[y[tr] == 0], 0.95, method='higher'))
    dec_mine = pr >= thr; dec_got = np.asarray(d1[('m_lr_full', None)])[te].astype(bool)
    lo, hi = None, None
    ok_s = d_p <= TOL_REFIT
    thr_ok = rep_thr0 is None or abs(rep_thr0 - thr) <= TOL_REFIT * max(1.0, abs(thr))
    check('refit_fold0_m_lr_full', ok_s and np.array_equal(dec_mine, dec_got) and thr_ok, selected_C=C, max_abs_score_diff_decision_function=d_p, max_abs_diff_vs_predict_proba=d_d, tol=TOL_REFIT,
          threshold_recomputed=thr, report_threshold=rep_thr0, threshold_equal=bool(thr_ok), decision_equal=bool(np.array_equal(dec_mine, dec_got)), n_decision_diff=int((dec_mine != dec_got).sum()),
          note='skor turu LR decision_function (kok karari)')
    R['info']['m_lr_full_fold0_threshold'] = thr
    # K-SHUF kat 0
    ks_cfg = hp['selected_rule'].get(('M-LR-full', 0)); rng = np.random.default_rng(SEEDS['kshuf']); ysh = y[tr].copy()
    for g in np.unique(gid[tr]):
        idx = np.where(gid[tr] == g)[0]; ysh[idx] = rng.permutation(ysh[idx])
    mu3, sd3 = fit_scaler(Xtr); m3 = fit_lr(apply_scaler(Xtr, mu3, sd3), ysh, ks_cfg['C']); pk = m3.decision_function(Zte)
    gks_ = np.asarray(s1[('k_shuf', None)], np.float64)[te]; d_k = float(np.max(np.abs(gks_ - pk)))
    check('refit_fold0_kshuf', d_k <= TOL_REFIT, max_abs_score_diff=d_k, tol=TOL_REFIT, auc_fold0_true_labels=roc_pr(y[te], pk)[0])


def sub_blocks(B, idx):
    out = {}
    for k, v in B.items():
        if isinstance(v, np.ndarray) and v.shape[:1] == (B['n'],): out[k] = v[idx]
        else: out[k] = v
    out['n'] = len(idx); return out


# ---------------------------------------------------------------- metrik kataloğu (yeniden hesap) -> (kategori, yol, deger) yaprak listesi; report.json sozlesmesi baseline_z1/1
def getp(o, path):
    for k in path:
        if o is None: return None
        if isinstance(o, list):
            if not isinstance(k, int) or k >= len(o): raise KeyError(k)
            o = o[k]
        elif isinstance(o, dict):
            if k not in o: raise KeyError(k)
            o = o[k]
        else: raise KeyError(k)
    return o


def compare_leaves(RP, leaves):
    out = defaultdict(lambda: dict(n=0, ok=0, missing=0, ambiguous=0, mismatch=0, max_abs=0.0, fails=[], optional_missing=0))
    for cat, path, val, label, req in leaves:
        S_ = out[cat]
        try: v = getp(RP, path)
        except KeyError:
            if req:
                S_['n'] += 1; S_['missing'] += 1
                if len(S_['fails']) < 12: S_['fails'].append(f'eksik: {label} yol={".".join(map(str, path))}')
            else: S_['optional_missing'] += 1
            continue
        S_['n'] += 1
        if isinstance(val, (bool, np.bool_)): ok = (v is bool(val))
        elif isnum(v) or v is None:
            ok = same_num(v, val, TOL_MET)
            if v is not None and not math.isnan(float(val)) and not math.isnan(float(v)): S_['max_abs'] = max(S_['max_abs'], abs(float(v) - float(val)))
        else: ok = False
        if ok: S_['ok'] += 1
        else:
            S_['mismatch'] += 1
            if len(S_['fails']) < 12: S_['fails'].append(f'fark: {label} rapor={v!r} denetci={val!r}')
    return {k: dict(v) for k, v in out.items()}


def pct(v):
    v = np.asarray(v, np.float64); ok = np.isfinite(v); nund = int((~ok).sum())
    if not ok.any(): return float('nan'), float('nan'), nund
    lo, hi = np.percentile(v[ok], [2.5, 97.5]); return float(lo), float(hi), nund


def chi2_ppf95(dof):
    from scipy.stats import chi2
    return chi2.ppf(0.95, dof)


def strata_cells(A, q1, q2, system, S):
    """(katman adi, duzey etiketi, maske) -- report.json 'layers' adlandirmasi (K1_band, K2_topo, K3_family, K4_mag, K5_dos, K6_event, stealth_pass[_cal|_old])."""
    cells = []; fam = A['family']; st = A['stage']
    for b in (0, 1, 2): cells.append(('K1_band', str(b), A['band'] == b))
    for t in ('base', 'n1'): cells.append(('K2_topo', t, (A['topology_id'] == 'base') == (t == 'base')))
    for f in FAM_ALL: cells.append(('K3_family', f, fam == f))
    tm = A['target_magnitude']; k4 = np.isin(fam, K4_FAMS) & np.isfinite(tm) & (st == 'b')
    mb = np.searchsorted(np.array([q1, q2], np.float64), np.where(np.isfinite(tm), tm, 0.0), side='left')
    for b in (0, 1, 2): cells.append(('K4_mag', str(b), k4 & (mb == b)))
    dr = A['dos_rate']
    for r_ in D1_RATES: cells.append(('K5_dos', f'D1:p={r_:g}', (fam == 'D1') & (np.abs(dr - r_) < 1e-12)))
    ln = np.array([(len(json.loads(x)) if f == 'D2' else -1) for x, f in zip(A['rtu_lost'], fam)])
    for k_ in sorted(set(ln[ln >= 0].tolist())): cells.append(('K5_dos', f'D2:k={k_}', ln == k_))
    for e in EVENTS: cells.append(('K6_event', e, A['event'] == e))
    sb = st == 'b'
    if S['cal']:
        for v_ in (-1, 0, 1): cells.append(('stealth_pass_cal', str(v_), sb & (A['stealth_pass_cal'] == v_)))
        for v_ in (-1, 0, 1): cells.append(('stealth_pass_old', str(v_), sb & (A['stealth_pass'] == v_)))
    else:
        for v_ in (-1, 0, 1): cells.append(('stealth_pass', str(v_), sb & (A['stealth_pass'] == v_)))
    return [(v, l, m) for v, l, m in cells if m.any()]


def rate_boot(CNT, num_g, den_g):
    n = CNT @ num_g; d = CNT @ den_g
    return np.where(d > 0, n / np.where(d > 0, d, 1.0), np.nan)


def build_metrics(Nt, A, B, s1, d1, S2, ids2, foldrow, gk, cA, q1, q2, system, S, mlp_seeds, thr_pf, bj, dof, nb, skip_boot):
    N = len(cA); leaves = []; info = {}; pos = cA == 1; neg = ~pos
    def L(cat, path, val, label, req=True): leaves.append((cat, tuple(path), val, label, req))
    def MET(cat, base, val, label, ci=None, nund=None, req=True, extra=None):
        L(cat, base + ('value',), val, label, req)
        if ci is not None:
            L('boot', base + ('ci95', 0), ci[0], label + ' ci_lo', req); L('boot', base + ('ci95', 1), ci[1], label + ' ci_hi', req); L('boot', base + ('n_boot_undefined',), nund, label + ' n_undef', req)
        if extra:
            for nm, v in extra.items():
                if nm == 'per_seed':
                    for i, x in enumerate(v): L(cat, base + ('per_seed', i), x, f'{label} seed{i}', req)
                else: L(cat, base + (nm,), v, f'{label} {nm}', req)
    keys = [('b_j', None), ('b_lnr', None), ('m_mask', None), ('m_lr_res', None), ('m_lr_full', None), ('m_lr_full_topo', None), ('k_shuf', None)] + [('m_mlp', s) for s in sorted(mlp_seeds)]
    ARMNAME = {'b_j': 'B-J', 'b_lnr': 'B-LNR', 'm_mask': 'M-MASK', 'm_lr_res': 'M-LR-res', 'm_lr_full': 'M-LR-full', 'm_lr_full_topo': 'M-LR-full-topo', 'm_mlp': 'M-MLP', 'k_shuf': 'K-SHUF'}
    SC = {k: np.asarray(s1[k], np.float64) for k in keys}; DEC = {k: np.asarray(d1[k]).astype(bool) for k in keys if k in d1}
    PT = {}
    for k in keys:
        sc = SC[k]; o = {}; o['roc'], o['pr'] = roc_pr(cA, sc)
        o['thr2'] = float(np.quantile(sc[neg], 0.95, method='higher')); o['d2'] = sc >= o['thr2']; o['d'] = DEC.get(k)
        o['roc_fold'] = [roc_pr(cA[foldrow == f], sc[foldrow == f])[0] for f in range(N_OUTER)]
        PT[k] = o
    cells = strata_cells(A, q1, q2, system, S); info['n_strata_cells'] = len(cells)
    G, gidx = np.unique(gk, return_inverse=True); nG = len(G)
    CNT = None; BS = {}
    if not skip_boot:
        rng = np.random.default_rng(SEEDS['bootstrap']); draws = [rng.integers(0, nG, size=nG) for _ in range(nb)]
        CNT = np.stack([np.bincount(i, minlength=nG) for i in draws]).astype(np.float64)
        Pg = np.bincount(gidx, weights=pos.astype(float), minlength=nG); Ng = np.bincount(gidx, weights=neg.astype(float), minlength=nG)
        for k in keys:
            rk = Ranker(SC[k], cA); au_ = np.full(nb, np.nan); ap_ = np.full(nb, np.nan)
            for b in range(nb): au_[b], ap_[b] = rk.auc_ap(CNT[b][gidx])
            BS[(k, 'roc')] = au_; BS[(k, 'pr')] = ap_
            if k in DEC:
                d = DEC[k]; d2 = PT[k]['d2']
                BS[(k, 'cap')] = rate_boot(CNT, np.bincount(gidx, weights=(d & pos).astype(float), minlength=nG), Pg)
                BS[(k, 'fa')] = rate_boot(CNT, np.bincount(gidx, weights=(d & neg).astype(float), minlength=nG), Ng)
                BS[(k, 'cap2')] = rate_boot(CNT, np.bincount(gidx, weights=(d2 & pos).astype(float), minlength=nG), Pg)
                BS[(k, 'fa2')] = rate_boot(CNT, np.bincount(gidx, weights=(d2 & neg).astype(float), minlength=nG), Ng)
    def cib(arrs):
        if CNT is None: return None, None
        a = np.mean(np.stack(arrs), axis=0) if len(arrs) > 1 else arrs[0]; lo, hi, nu = pct(a); return (lo, hi), nu
    def cibk(ks_, key_):
        return cib([BS[(k, key_)] for k in ks_]) if CNT is not None else (None, None)
    # ---- T1 kol metrikleri
    for arm_key in ('b_j', 'b_lnr', 'm_mask', 'm_lr_res', 'm_lr_full', 'm_lr_full_topo', 'k_shuf', 'm_mlp'):
        a = ARMNAME[arm_key]; multi = arm_key == 'm_mlp'; ks = [(arm_key, s) for s in sorted(mlp_seeds)] if multi else [(arm_key, None)]
        if not ks: continue
        base = ('t1', a)
        def agg(f):
            v = np.array([f(PT[k]) for k in ks])
            return (float(np.mean(v)), dict(per_seed=[float(x) for x in v], min=float(np.min(v)), max=float(np.max(v)))) if multi else (float(v[0]), None)
        for nm, key_ in (('roc_auc', 'roc'), ('pr_auc', 'pr')):
            val, ex = agg(lambda p: p[key_]); ci, nu = cibk(ks, key_)
            MET('core', base + (nm,), val, f'{a} {nm}', ci, nu, extra=ex)
        for f in range(N_OUTER):
            v = np.mean([PT[k]['roc_fold'][f] for k in ks])
            L('fold', base + ('roc_auc_per_fold', f), float(v), f'{a} roc_auc_per_fold {f}')
        if arm_key == 'k_shuf': continue
        for nm, key_, sel in (('capture_at_fpr5', 'cap', pos), ('realized_oof_false_alarm', 'fa', neg)):
            val, ex = agg(lambda p: float(p['d'][sel].mean())); ci, nu = cibk(ks, key_)
            MET('core', base + ('primary', nm), val, f'{a} {nm}', ci, nu, extra=ex)
        if arm_key in ('b_j', 'b_lnr'):
            for f in range(N_OUTER): L('fold', base + ('primary', 'outer_fold_thresholds', f), thr_pf[arm_key][f], f'{a} fold {f} threshold')
        if multi:
            for i, k in enumerate(ks): L('secondary', base + ('secondary', 'pooled_threshold', i), PT[k]['thr2'], f'{a} pooled_threshold s{i}')
        else: L('secondary', base + ('secondary', 'pooled_threshold'), PT[ks[0]]['thr2'], f'{a} pooled_threshold')
        for nm, key_, sel in (('capture_pooled_thr', 'cap2', pos), ('realized_false_alarm_pooled_thr', 'fa2', neg)):
            val, ex = agg(lambda p: float(p['d2'][sel].mean())); ci, nu = cibk(ks, key_)
            MET('secondary', base + ('secondary', nm), val, f'{a} {nm}', ci, nu, extra=ex)
        for layer, lev, m in cells:
            for cname, cmask in (('c_A=0', neg), ('c_A=1', pos)):
                mm = m & cmask; n_ = int(mm.sum())
                if n_ == 0: continue
                bb = base + ('layers', layer, lev, cname)
                L('strata', bb + ('n',), float(n_), f'{a} {layer}/{lev}/{cname} n')
                vals = np.array([float(PT[k]['d'][mm].mean()) for k in ks]); val = float(vals.mean())
                ex = dict(per_seed=[float(x) for x in vals], min=float(vals.min()), max=float(vals.max())) if multi else None
                ci = nu = None
                if CNT is not None:
                    den = np.bincount(gidx[mm], minlength=nG).astype(float)
                    ci, nu = cib([rate_boot(CNT, np.bincount(gidx[mm], weights=PT[k]['d'][mm].astype(float), minlength=nG), den) for k in ks])
                MET('strata', bb + ('decision_rate_primary',), val, f'{a} {layer}/{lev}/{cname}', ci, nu, extra=ex)
    chi_thr = chi2_ppf95(dof); clip = bj >= 700.0
    for nm, m in (('clean', neg), ('attack', pos)):
        L('core', ('t1', 'B-J', 'chi2_info', f'rate_J_ge_chi2_0_95_{nm}'), float((B['J'][m] >= chi_thr[m]).mean()), f'B-J chi2 rate {nm}')
        L('core', ('t1', 'B-J', 'clipped_at_700', nm), float(clip[m].sum()), f'B-J clipped {nm}')
    L('core', ('t1', 'B-J', 'chi2_info', 'dof_min'), float(dof.min()), 'B-J dof_min'); L('core', ('t1', 'B-J', 'chi2_info', 'dof_max'), float(dof.max()), 'B-J dof_max')
    # ---- T2
    t2 = t2_prepare(Nt, A, ids2, S2, cA, gidx[ids2])
    T2B = t2_boot(t2, CNT, nb) if CNT is not None else None
    SETN = dict(attack='attack_set', all='all_t2_rows')
    for a in t2['arms']:
        base = ('t2', a)
        for st_ in ('attack', 'all'):
            M_ = t2['metrics'][a][st_]; bb = base + (SETN[st_],); ci = nu = None
            if T2B is not None: lo, hi, nu = pct(T2B[(a, st_, 'macro')]); ci = (lo, hi)
            MET('t2', bb + ('macro_auc',), M_['macro_auc'], f'{a} {st_} macro_auc', ci, nu)
            L('t2', bb + ('n_undefined_buses',), M_['n_undefined'], f'{a} {st_} n_undefined_buses'); L('t2', bb + ('n_rows',), M_['n_rows'], f'{a} {st_} n_rows')
            for j, b in enumerate(Nt.nonref):
                pb = bb + ('per_bus_auc', str(b)); v = M_['per_bus'][j]
                L('t2', pb + ('defined',), bool(v['defined']), f'{a} {st_} bus{b} defined'); L('t2', pb + ('n_pos',), float(v['n_pos']), f'{a} {st_} bus{b} n_pos')
                ci2 = nu2 = None
                if T2B is not None: lo, hi, nu2 = pct(T2B[(a, st_, 'bus', j)]); ci2 = (lo, hi)
                MET('t2', pb, v['auc'], f'{a} {st_} bus{b}', ci2, nu2)
        rl = base + ('record_level',); R_ = t2['metrics'][a]['record']
        L('t2', rl + ('n_attack_rows_with_target',), float(R_['n_with']), f'{a} n_attack_rows_with_target'); L('t2', rl + ('n_attack_rows_empty_y_target_excluded',), float(R_['n_empty']), f'{a} n_empty_excluded')
        for nm in [x for x in ('top1', 'top3', 'oracle_k', 'jaccard') if x in R_]:
            ci = nu = None
            if T2B is not None: lo, hi, nu = pct(T2B[(a, 'rec', nm)]); ci = (lo, hi)
            MET('t2', rl + (nm,), R_[nm], f'{a} {nm}', ci, nu)
        if a == 'L-LR':
            ci = nu = None
            if T2B is not None: lo, hi, nu = pct(T2B[(a, 'rec', 'false_bus')]); ci = (lo, hi)
            MET('t2', base + ('false_bus_selection_rate',), t2['metrics'][a]['false_bus'], 'L-LR false_bus_selection_rate', ci, nu)
            L('t2', base + ('false_bus_selection_rate', 'n_rows'), float(t2['metrics'][a]['n_neg']), 'L-LR false_bus n_rows')
    info['t1_primary_pooled'] = {f'{ARMNAME[k[0]]}{"" if k[1] is None else "/s" + str(k[1])}': dict(roc_auc=PT[k]['roc'], pr_auc=PT[k]['pr'], **({} if PT[k]['d'] is None else dict(capture=float(PT[k]['d'][pos].mean()), false_alarm=float(PT[k]['d'][neg].mean())))) for k in keys}
    info['t2_point'] = {a: {st_: {m_: v for m_, v in t2['metrics'][a][st_].items() if m_ != 'per_bus'} for st_ in ('attack', 'all')} for a in t2['arms']}
    info['n_leaves'] = len(leaves); info['n_groups_bootstrap'] = nG
    fvs = 0.0
    for k in keys:
        r_ = Ranker(SC[k], cA); au_, ap_ = r_.auc_ap(np.ones(N)); fvs = max(fvs, abs(au_ - PT[k]['roc']), abs(ap_ - PT[k]['pr']))
    info['fast_vs_sklearn_max_abs'] = fvs
    return leaves, info


# ---------------------------------------------------------------- T2
def t2_prepare(Nt, A, ids2, S2, cA, g2):
    from sklearn.metrics import roc_auc_score
    Y = A['Y'][ids2]; c2 = cA[ids2]; n2 = len(ids2); nbus = Y.shape[1]
    att = c2 == 1; negrows = c2 == 0; ne = Y.sum(1) > 0
    sets = dict(attack=att, all=np.ones(n2, bool)); arms = [a for a in ('L-LNR', 'L-LR') if norm_tok(a) in S2]
    P = dict(arms=arms, metrics={}, Y=Y, att=att, neg=negrows, ne=ne, g2=g2, n2=n2, sets=sets, rk={}, vr={}, false_sel={})
    for a in arms:
        sc = S2[norm_tok(a)]; M_ = dict(attack={}, all={}, record={}); P['metrics'][a] = M_
        order = np.argsort(-sc, axis=1, kind='stable'); Yo = np.take_along_axis(Y, order, axis=1); cs = np.cumsum(Yo, axis=1)
        k_ = Y.sum(1); idx = np.arange(n2)
        rec = dict(top1=Yo[:, :1].any(1).astype(np.float64), top3=Yo[:, :3].any(1).astype(np.float64), oracle_k=np.where(k_ > 0, cs[idx, np.maximum(k_, 1) - 1] / np.maximum(k_, 1), np.nan))
        if a == 'L-LR':
            Sel = sc >= 0.0; inter = (Sel & Y).sum(1); uni = (Sel | Y).sum(1)                       # logit >= 0  <=>  p >= 0.5
            rec['jaccard'] = np.where(uni > 0, inter / np.maximum(uni, 1), np.nan); P['false_sel'][a] = Sel.any(1).astype(np.float64)
        P['vr'][a] = rec
        for st_, m in sets.items():
            aucs = []; rks = []; bus = []
            for j in range(nbus):
                yj = Y[m, j].astype(np.int8); npos = int(yj.sum())
                if yj.min() == yj.max(): aucs.append(float('nan')); rks.append(None); bus.append(dict(defined=False, n_pos=npos, auc=float('nan'))); continue
                v = float(roc_auc_score(yj, sc[m, j])); aucs.append(v); rks.append(Ranker(sc[m, j], yj)); bus.append(dict(defined=True, n_pos=npos, auc=v))
            P['rk'][(a, st_)] = rks; arr = np.array(aucs)
            M_[st_].update(macro_auc=float(np.nanmean(arr)) if np.isfinite(arr).any() else float('nan'), n_undefined=float(np.isnan(arr).sum()), per_bus=bus, n_rows=float(m.sum()))
        m = att & ne
        for nm, v in rec.items(): M_['record'][nm] = float(np.nanmean(v[m])) if m.any() else float('nan')
        M_['record']['n_with'] = int(m.sum()); M_['record']['n_empty'] = int((att & ~ne).sum())
        if a == 'L-LR': M_['false_bus'] = float(P['false_sel'][a][negrows].mean()) if negrows.any() else float('nan'); M_['n_neg'] = int(negrows.sum())
    return P


def t2_boot(P, CNT, nb):
    out = {}; g2 = P['g2']; nG = CNT.shape[1]
    for a in P['arms']:
        for st_, m in P['sets'].items():
            rks = P['rk'][(a, st_)]; macro = np.full(nb, np.nan); busv = {j: np.full(nb, np.nan) for j, r_ in enumerate(rks) if r_ is not None}
            for j in range(len(rks)):
                if rks[j] is None: out[(a, st_, 'bus', j)] = np.full(nb, np.nan)
            for b in range(nb):
                ws = CNT[b][g2][m]; vals = []
                for j, r_ in enumerate(rks):
                    if r_ is None: continue
                    v = r_.auc_ap(ws)[0]; busv[j][b] = v; vals.append(v)
                vv = np.array(vals); macro[b] = np.nanmean(vv) if np.isfinite(vv).any() else np.nan
            out[(a, st_, 'macro')] = macro
            for j, arr in busv.items(): out[(a, st_, 'bus', j)] = arr
        m = P['att'] & P['ne']; den = np.bincount(g2[m], minlength=nG).astype(float)
        for nm, v in P['vr'][a].items(): out[(a, 'rec', nm)] = rate_boot(CNT, np.bincount(g2[m], weights=np.where(np.isfinite(v[m]), v[m], 0.0), minlength=nG), den)
        if a == 'L-LR':
            mn = P['neg']; out[(a, 'rec', 'false_bus')] = rate_boot(CNT, np.bincount(g2[mn], weights=P['false_sel'][a][mn], minlength=nG), np.bincount(g2[mn], minlength=nG).astype(float))
    return out


# ---------------------------------------------------------------- izin listesi, tohumlar, manifest, erisim
def allow_check(MF, allow, forbid, check, warn):
    srcs = [MF[k] for k in MF if norm_tok(k) in ('feature_sources', 'features_sources', 'feature_source_fields', 'features')]
    if not srcs: check('allowlist', False, why='manifest.json feature_source_fields/features yok'); return
    toks = set()
    def walk(o):
        if isinstance(o, dict) and any(norm_tok(k) == 'sources' for k in o):
            for k, v in o.items():
                if norm_tok(k) == 'sources': walk(v)
        elif isinstance(o, dict):
            for k, v in o.items():
                if norm_tok(k) in ('sources', 'source_fields', 'kaynak', 'fields'): walk(v)
                elif isinstance(v, (list, dict)): walk(v)
                elif isinstance(v, str): toks.add(v)
        elif isinstance(o, list):
            for x in o:
                if isinstance(x, str): toks.add(x)
                else: walk(x)
        elif isinstance(o, str): toks.add(o)
    walk(srcs)
    low = {t.strip() for t in toks}; norm = {norm_tok(t): t for t in low}
    forb_hit = sorted(t for t in low if t in forbid or norm_tok(t) in {norm_tok(f) for f in forbid})
    unknown = sorted(t for t in low if t not in allow and norm_tok(t) not in {norm_tok(a) for a in allow} and norm_tok(t) not in DERIVED_OK)
    extra_banned = sorted(t for t in low if norm_tok(t) in ('kappa_id', 'channel_meta'))
    check('allowlist', not forb_hit and not unknown and not extra_banned, sources=sorted(low), forbid_intersection=forb_hit, unknown_sources=unknown, banned_by_card=extra_banned,
          allow_used=sorted(t for t in low if t in allow))


def seeds_check(MF, FJ, mlp_seeds, check, warn):
    RI = ReportIndex(MF); want = [('outer', SEEDS['outer'], {'outer', 'outer_cv', 'outer_fold', 'outer_seed', 'dis', 'dis_kat'}),
                                 ('inner', SEEDS['inner'], {'inner', 'inner_cv', 'inner_fold', 'inner_seed', 'ic', 'ic_kat'}),
                                 ('bootstrap', SEEDS['bootstrap'], {'bootstrap', 'boot', 'boot_seed', 'bootstrap_seed'}), ('kshuf', SEEDS['kshuf'], {'kshuf', 'k_shuf', 'kshuf_seed', 'k_shuf_seed', 'shuffle'})]
    ok = True; det = {}
    for nm, val, alt in want:
        nodes = [(p, v) for p, v in find_nodes(MF, [alt]) if not isinstance(v, (dict, list)) and isnum(v) and abs(v) >= 1e7]
        hit = [p for p, v in nodes if isnum(v) and int(v) == val]; det[nm] = dict(found=['.'.join(p) for p in hit][:3], expected=val)
        if not hit: ok = False
        bad = [p for p, v in nodes if isnum(v) and int(v) != val]
        if bad: ok = False; det[nm]['conflicting'] = ['.'.join(p) for p in bad][:3]
    nodes = find_nodes(MF, [{'model', 'model_init', 'model_seeds', 'init', 'tohum', 'seeds_model', 'model_init_seeds'}])
    mh = [p for p, v in nodes if isinstance(v, list) and [int(x) for x in v if isnum(x)] == SEEDS['model']]
    det['model'] = dict(found=['.'.join(p) for p in mh][:3], expected=SEEDS['model'])
    if not mh: ok = False
    check('seeds', ok and mlp_seeds == SEEDS['model'], **det, oof_mlp_seeds=mlp_seeds)


def manifest_misc(MF, P, names, ver, check, warn, pj, train, ROOT_):
    probs = []
    RI = ReportIndex(MF)
    hexes = {}
    def walk(o, path=()):
        if isinstance(o, dict):
            for k, v in o.items(): walk(v, path + (str(k),))
        elif isinstance(o, list):
            for i, v in enumerate(o): walk(v, path + (str(i),))
        elif isinstance(o, str) and re.fullmatch(r'[0-9a-f]{64}', o): hexes[path] = o
    walk(MF)
    for n in names:
        if n == 'manifest.json': continue
        base = n; found = [(p, h) for p, h in hexes.items() if any(x == base or x.endswith('/' + base) for x in p)]
        if not found: warn(f'manifest.json {n} SHA girdisi yok (dogrulanamadi)'); continue
        if n == 'access_log.jsonl': continue                     # gunluk manifestten sonra kapanmis olabilir; yine de varsa dogrula
        for p, h in found:
            if h != sha_file(P(n)): probs.append(f'{n}: manifest SHA diskle uyusmuyor')
    for n in ('access_log.jsonl',):
        for p, h in [(p, h) for p, h in hexes.items() if any(x == n or x.endswith('/' + n) for x in p)]:
            if h != sha_file(P(n)): probs.append(f'{n}: manifest SHA diskle uyusmuyor')
    vnodes = {}
    for key, want in (('python', PINS['python']), ('numpy', PINS['numpy']), ('scikit_learn', PINS['sklearn']), ('scipy', PINS['scipy'])):
        alt = {key, 'sklearn'} if key == 'scikit_learn' else {key}
        for p, v in find_nodes(MF, [alt]):
            if isinstance(v, str) and re.match(r'^\d+\.\d+', v) and not v.startswith(want[:len(want)]):
                if want.startswith(v) or v.startswith(want): continue
                probs.append(f'manifest surum {".".join(p)}={v} != {want}')
    mem = [(p, v) for p, v in RI.leaves if 'peak' in p[-1] or any('peak' in t for t in p)]
    mem = [(p, v) for p, v in mem if any('mem' in t or 'rss' in t or 'bellek' in t for t in p)]
    if not mem: warn('manifest.json tepe bellek girdisi yok')
    for p, v in mem:
        jt = '_'.join(p); val = v * 1e9 if 'gb' in jt and 'mb' not in jt else (v * (1 << 20) if ('mb' in jt or 'mib' in jt) else v)
        if val > 6e9: probs.append(f'tepe bellek {v} > 6 GB')
    # baseline_z1/1: kart, girdi dosyalari, ice aktarilan kod, grup listesi, skor turu
    try:
        if MF['card']['sha256'] != CARD_SHA: probs.append('manifest card.sha256 kart SHA degil')
        for e in MF.get('input_files', []):
            pp = pj(e['path'])
            if not os.path.isfile(pp): probs.append(f"manifest girdisi diskte yok: {e['path']}"); continue
            if e['sha256'] != sha_file(pp): probs.append(f"manifest girdi SHA diskle uyusmuyor: {e['path']}")
        for mod, h in MF.get('imported_code', {}).items():
            pp = os.path.join(ROOT_, os.path.basename(mod))
            if os.path.isfile(pp) and h != sha_file(pp): probs.append(f'manifest imported_code {mod} SHA diskle uyusmuyor')
        if MF.get('group_ids') is not None and [int(x) for x in MF['group_ids']] != list(train): probs.append('manifest group_ids egitim grup listesinden farkli')
        if MF.get('score_type') != {'LR': 'decision_function', 'MLP': 'logit'}: probs.append(f"manifest score_type {MF.get('score_type')!r}")
    except (KeyError, TypeError, ValueError) as ex: probs.append(f'manifest baseline_z1/1 alani eksik/bozuk: {ex!r}')
    check('manifest', not probs, problems=probs)


def access_check(path, S, train, train_set, allsplit_groups, fa, fb, fl, cons_sha, STR, JR, LR_, check, warn, partial, system, pj, relp, subset, ZD, ZC, ZB):
    probs = []; seen = set(); unrec = []
    rx_rec = re.compile(r'(?:^|/)(' + re.escape(S['sa_dir']) + '|' + re.escape(S['sb_dir']) + r')/records_g(\d+)\.npz$'); rx_lab = re.compile(r'(?:^|/)' + re.escape(S['loc_dir']) + r'/labels_loc_(sa|sb)_g(\d+)\.npz$')
    n = 0
    with open(path, encoding='utf-8') as f:
        for ln, line in enumerate(f):
            if not line.strip(): continue
            try: e = json.loads(line)
            except Exception: probs.append(f'satir {ln + 1}: JSON degil'); continue
            n += 1; p = str(e.get('path', '')).replace('\\', '/'); role = e.get('role'); split = e.get('split'); shv = e.get('sha256', e.get('sha'))
            mem = None
            for k in ('members', 'fields', 'keys', 'names'):
                if k in e: mem = e[k]
            base = p.split('/')[-1]
            if base in FORBIDDEN_FILES or '/graph_records' in p or 'graph_records_' in base: probs.append(f'yasak/karma dosya acilmis: {p}'); continue
            if split not in (None, 'train'): probs.append(f'train disi bolme: {p} ({split})'); continue
            m1 = rx_rec.search(p); m2 = rx_lab.search(p)
            if m1 or m2:
                g = int((m1 or m2).group(2))
                if g not in train_set: probs.append(f'egitim disi (ya da kapsam disi) grup dosyasi acilmis: {p}'); continue
                if role != 'stat': probs.append(f'veri dosyasi rol {role!r} ile acilmis (beklenen stat): {p}')
                if m1:
                    st = 'a' if m1.group(1) == S['sa_dir'] else 'b'; lk = fa if st == 'a' else fb; key = f'records_g{g}.npz'; allowed = ALLOWED_MEMBERS[st]; seen.add(('rec', st, g))
                else:
                    st = m2.group(1)[1]; lk = fl; key = f'labels_loc_s{st}_g{g}.npz'; allowed = ALLOWED_MEMBERS['loc']; seen.add(('lab', st, g))
                if shv != lk.get(key): probs.append(f'SHA kilitle uyusmuyor: {p}')
                if mem is not None:
                    bad = sorted(set(mem) - allowed)
                    if bad: probs.append(f'izinsiz uyeler okunmus: {p} {bad}')
                else: probs.append(f'uye listesi yok: {p}')
                continue
            if base == 'constants.json':
                if role not in ('structural-check',): probs.append(f'constants.json rol {role!r}')
                if shv != cons_sha: probs.append('constants.json SHA uyusmuyor'); continue
                continue
            if re.search(r'records_g\d+\.npz$|labels_loc_s[ab]_g\d+\.npz$', p): probs.append(f'tanimsiz dizinde kayit/etiket dosyasi: {p}'); continue
            unrec.append(p)
    # kapsam: her egitim grubu icin 4 dosya (stat)
    if n == 0: probs.append('erisim gunlugu bos')
    if not partial or True:
        missing = [(k, st, g) for g in train for k, st in (('rec', 'a'), ('rec', 'b'), ('lab', 'a'), ('lab', 'b')) if (k, st, g) not in seen]
        if missing: probs.append(f'{len(missing)} egitim grup dosyasi gunlukte yok (ornek {missing[:3]})')
    if unrec: warn(f'access_log.jsonl: {len(set(unrec))} tanimlanamayan yol (kilit/sema/kod olabilir): {sorted(set(unrec))[:4]}')
    check('access_log', not probs, n_entries=n, problems=probs[:15], n_unrecognised_paths=len(set(unrec)))


# ---------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-d A6 taban skorlari bagimsiz denetcisi')
    ap.add_argument('run_dir'); ap.add_argument('--system', required=True, choices=('ieee14', 'ieee39'))
    ap.add_argument('--groups', required=True, help="ZORUNLU (kart §2.1): 'all' (tam kip, 72 egitim grubu) ya da alt kume 0,3,5-7 (yalniz kod sinamasi); verilmezse hicbir dosya acilmadan cikis 2")
    ap.add_argument('--code-test', action='store_true'); ap.add_argument('--proj-root', default=PROJ)
    ap.add_argument('--skip-refit', action='store_true'); ap.add_argument('--skip-bootstrap', action='store_true'); ap.add_argument('--n-boot', type=int, default=None)
    a = ap.parse_args(argv)                                                   # --groups eksikse argparse hicbir dosya acmadan cikis 2 verir
    if a.groups.strip().lower() == 'all': grp = None
    else:
        try: grp = parse_groups(a.groups)
        except ValueError: grp = set()
        if not grp: print(f"HATA: --groups 'all' ya da grup listesi olmali (verilen: {a.groups!r}); hicbir dosya acilmadi"); return 2
    try: R = run_audit(a.run_dir, a.system, groups=grp, proj=a.proj_root, code_test=a.code_test, skip_refit=a.skip_refit, skip_boot=a.skip_bootstrap, n_boot=a.n_boot)
    except FileExistsError as ex: print('HATA:', ex); return 2
    for k, v in R['checks'].items(): print(f"{'PASS' if v['pass_'] else 'FAIL'}  {k}")
    print('AUDIT', 'PASS' if R['pass_'] else 'FAIL', '->', os.path.join(a.run_dir, 'audit.json'))
    return 0 if R['pass_'] else 1


if __name__ == '__main__': sys.exit(main())
