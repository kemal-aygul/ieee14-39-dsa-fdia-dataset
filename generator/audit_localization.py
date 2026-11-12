# Z1-c saldiri yerellestirme etiketlerinin BAGIMSIZ denetcisi (on_kayit/Z1C_TANIM_KARTI.md; AGENTS kural 5).
# generator/ altindan HICBIR SEY ice aktarmaz (localization_labels.py, static_core*.py, export_graph.py dahil); yalniz numpy + standart kutuphane.
# Etiketler karttan (§3 aile kurali, §3 m_b ifadesi, eps = 1e-6, '> eps') ve kaynak kayitlardan (c, target_buses, changed_buses, mask_true, attack_family, c_A, dos)
# yeniden turetilir; uretici ciktisiyla (labels_loc_<sa|sb>_g<N>.npz) bit duzeyinde karsilastirilir.
#   python audit_localization.py <loc_dir> --system {ieee14,ieee39} [--groups 0,3,5-7] [--proj-root DIR] [--overwrite] [--synthetic]
# Kaynak / graf / kilit yollari kilit zincirinden okunur: on_kayit/analiz_kumesi_kilidi_<sistem>_ek_G*.json -> sa_lock, sb_lock, graph_dir; Sa/Sb kilitleri -> run_dir.
# Yazdigi tek yerler: <loc_dir>/audit.json ve <loc_dir>/audit_access_log.jsonl (--overwrite olmadan mevcut dosyanin ustune yazmaz).
# Test hijyeni: test ve cal bolmeleri icin yalniz esitlik / gecti-kaldi / sayim; dagilim istatistigi (histogram, eps yakinligi, Z0 kalinti orani) YALNIZ train icin hesaplanir.
#   Test ve cal dosyalari yalniz 'structural-check' rolu ile acilir; yalniz §4'te sayilan alanlar okunur (mask_avail okunmaz).
# Cikis kodu: gecerse 0, kalirsa 1, mevcut audit.json varsa ve --overwrite yoksa 2.
import os, sys, re, json, hashlib, time, argparse
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
VERSION = 'audit_localization 1.0'
HEX64 = re.compile(r'[0-9a-f]{64}')
EPS = 1e-6                                                         # kart §3 (A-Z8): her iki sistemde, goreli; karsilastirma m_b > EPS
EDGES = np.array([float(f'1e-{k}') for k in range(16, 0, -1)] + [1.0], np.float64)   # [1e-16, ..., 1e-1, 1.0] (17 kenar)
RESTRICTED = ('test', 'cal')
SPLITS = ('train', 'val', 'cal', 'test')
FAM_SA = {'clean': (0, 0)}                                         # attack_family -> (c_A, dos)
FAM_SB = {'C1': (1, 0), 'C2-F': (1, 0), 'C2-R': (1, 0), 'C2-V': (1, 0), 'C2o': (1, 0), 'C3': (1, 0), 'D1': (0, 1), 'D2': (0, 1), 'D3': (1, 1)}
BUS_FAMS = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')             # bara etiketi tanimli saldiri aileleri (c'den hesaplanir)
ZERO_FAMS = ('clean', 'D1', 'D2')                                  # tum etiketler sifir; bus_label_defined true
ALL_FAMS = ('clean', 'C1') + BUS_FAMS[:5] + ('D1', 'D2', 'D3')
EXPECTED_ROWS = {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}   # kart §2
EXPECTED_DIMS = {'ieee14': (14, 0, 92), 'ieee39': (39, 38, 229)}   # NB, REF, NC (kart §3)
LOCK_G = {'ieee14': 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json', 'ieee39': 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json'}
LABEL_KEYS = ('record_id', 'y_target', 'y_changed', 'y_channel', 'bus_label_defined')
SRC_FIELDS_B = ('record_id', 'split', 'group_id', 'attack_family', 'c_A', 'dos', 'feasible', 'se_code', 'c', 'target_buses', 'changed_buses', 'mask_true')   # kart §4
SRC_FIELDS_A = ('record_id', 'split', 'group_id', 'attack_family', 'c_A', 'dos', 'se_code', 'mask_true')
TAG = {'a': 'sa', 'b': 'sb'}
RID = re.compile(r'^[a-z]+:g(\d+)_')
ASSUMPTIONS = [
    'F1 etiket npz: tam olarak record_id, y_target, y_changed, y_channel, bus_label_defined anahtarlari (kart §3); dosya adi labels_loc_<sa|sb>_g<N>.npz, loc_dir icinde duz.',
    'F2 record_id dtype graf dosyasindaki record_id dtype ile ayni olmali (kart: bit duzeyinde ayni).',
    'F3 loc_dir icindeki dosyalar: report.json, manifest.json, access_log.jsonl, schema.json (kart §6). Eksik dosya basarisizliktir.',
    'F4 report.json: aile ve bolme adlari yol belirteci (anahtar) olarak gecer ya da liste-of-sozluk satirlarinda family/split alanlari olarak; metrikler son anahtar ad(lar)i ile '
    'esleştirilir (esnek takma ad kumeleri, bkz. METRICS). Bulunamayan sayi report_coverage kontrolunu kaldirir, bulunan ama farkli sayi report_counts kontrolunu kaldirir.',
    'F5 histogram: yalniz train, yolunda "hist" gecen yaprak; grup belirteci target / non_target / ref; deger 19 uzunluklu liste [sifir, (0,1e-16), searchsorted dilim 1..17] '
    'ya da 18 uzunluklu liste (searchsorted dilim 0..17, sifir ve (0,1e-16) birlikte). Aile duzeyinde ya da tum ailelerin toplami olarak aranir.',
    'F6 eps yakinligi: yalniz train, yolunda "prox" / "near" gecen yaprak; grup belirteci aynisi; deger [(1e-7,1e-6], (1e-6,1e-5]] ikili listesi ya da yolunda 1e-7/1e-5 gecen iki skaler.',
    'F7 test/cal icin raporda yolunda test/cal gecen yapraklarda: hist/prox/near/edges/bin/mean/std/min/max/median/quantile/percentile/dist/mb adli anahtar, tamsayi olmayan sayi ya da >= 3 elemanli sayi listesi dagilim sayilir ve basarisizliktir.',
    'F8 manifest.json: (yol, sha256) ciftleri genel olarak taranir (sozluk {ad: sha} ya da {path/file/name, sha256}); records_g*.npz kaynak, graph_records_* graf, analiz_kumesi_kilidi_* kilit (PROJ goreli), digerleri loc_dir icinde cozulur. '
    'Her etiket npz\'si, Sa/Sb/G kilitleri ve (kosulan grup kumesi icin) her kaynak/graf dosyasinin SHA\'si manifestte bulunmali ve diskle eslesmeli.',
    'F9 uretici access_log.jsonl: satirlar {path, sha256, role, [split]}; split yoksa grup eki constants group_splits ile cozulur; kaynak stage\'i yolun ust klasor adindan (sa_dir/sb_dir taban adi) bulunur.',
    'F10 kaynak/graf/kilit dosyalari: kilit zinciri on_kayit/analiz_kumesi_kilidi_<sistem>_ek_G*.json {sa_lock, sa_lock_sha, sb_lock, sb_lock_sha, graph_dir, graph_files}; '
    'Sa kilidi {run_dir, static_a_files{ad: sha}}, Sb kilidi {run_dir, static_b_files{ad: sha}} (kilit adlarindaki dizin: PROJ goreli).',
    'F11 mask_true ⊆ mask_avail (D3) kart §4 okuma listesinde olmadigi icin denetlenmez.',
    'F12 beklenen grup kumesi constants.json group_splits anahtarlaridir (her iki asama); --groups ile daraltilir.',
    'F13 schema.json icinde adinda "eps" gecen sayisal bir alan varsa 1e-6 olmali; yoksa uyari.',
]


def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


_SHA = {}
def sha_file(p):
    p = os.path.abspath(p)
    if p not in _SHA:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for blk in iter(lambda: f.read(1 << 20), b''): h.update(blk)
        _SHA[p] = h.hexdigest()
    return _SHA[p]


class AccessLog:
    """Denetcinin kendi erisim gunlugu. Test/cal dosyalari yalniz 'structural-check' rolu ile acilabilir (kart §4)."""
    def __init__(self, session): self.buf = []; self.session = session
    def log(self, path, role, split=None, rel=None):
        if split in RESTRICTED and role != 'structural-check': raise RuntimeError(f'{split} bolmesi dosyasi {role} rolu ile acilamaz: {path}')
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), session=self.session, tool=VERSION, path=(rel or path).replace(os.sep, '/'), sha256=sha_file(path), role=role)
        if split is not None: e['split'] = split
        self.buf.append(e); return e['sha256']


class Tally:
    """Kontrol adi -> sayi ve ilgili grup adlari; bolme basina basarisiz grup kumesi."""
    def __init__(self): self.n = defaultdict(int); self.g = defaultdict(set); self.ctx = (None, None); self.fail_groups = defaultdict(set); self.fail_by_split = defaultdict(lambda: defaultdict(int))
    def add(self, name, n=1):
        n = int(n)
        if n <= 0: return
        grp, split = self.ctx
        self.n[name] += n
        if grp: self.g[name].add(grp); self.fail_groups[split].add(grp)
        if split: self.fail_by_split[name][split] += n
    def count(self, name): return self.n.get(name, 0)
    def groups(self, name): return sorted(self.g.get(name, ()))[:25]


def norm_tok(s): return re.sub(r'[^a-z0-9]+', '_', str(s).lower()).strip('_')


def parse_groups(s):
    out = set()
    for tok in s.split(','):
        tok = tok.strip()
        if not tok: continue
        if '-' in tok: a, b = tok.split('-'); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(tok))
    return out


def parse_list(s):
    """target_buses / changed_buses JSON dizesi -> int listesi; gecersizse None."""
    try: v = json.loads(str(s))
    except Exception: return None
    if not isinstance(v, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in v): return None
    return v


def theta_col(b, REF): return b if b < REF else b - 1


# ---------------------------------------------------------------- etiketlerin kaynaktan bagimsiz yeniden turetilmesi (kart §3)
def derive(st, Fd, NB, REF, NC, V, need_dist=False):
    """Fd: secili (filtreli) satirlarin kaynak alanlari. V: Tally (ctx ayarli).
    Doner (E, stats, dist): E beklenen etiket dizileri (+ cmask), stats aile -> sayac sozlugu, dist (yalniz need_dist) aile -> histogram/yakinlik/Z0 kalinti sayilari."""
    n = len(Fd['record_id']); fam = np.asarray(Fd['attack_family']).astype(str)
    E = dict(y_target=np.zeros((n, NB), bool), y_changed=np.zeros((n, NB), bool), y_channel=np.zeros((n, NC), bool), defined=np.zeros(n, bool),
             cmask=np.zeros((n, NB), bool), fam=fam)
    stats, dist = {}, {}
    mt = np.asarray(Fd['mask_true'], bool)
    cA = np.asarray(Fd['c_A']).astype(np.int64); dos = np.asarray(Fd['dos']).astype(np.int64)
    table = FAM_SA if st == 'a' else FAM_SB
    NST = 2 * NB - 1
    for f in sorted(set(fam.tolist())):
        ix = np.where(fam == f)[0]; m = len(ix)
        s = stats[f] = defaultdict(int); s['n'] = m
        if f not in table: V.add('struct_unknown_family', m); continue
        V.add('struct_c_A_dos', int(((cA[ix] != table[f][0]) | (dos[ix] != table[f][1])).sum()))
        E['defined'][ix] = (f != 'C1'); s['defined'] = m if f != 'C1' else 0
        if f in ZERO_FAMS:
            V.add('struct_mask_true_zero', int(mt[ix].any(axis=1).sum()))      # temiz / D1 / D2: mask_true tum sifir; y_channel tablo geregi sifir
        else: E['y_channel'][ix] = mt[ix]
        if st == 'a': continue                                                 # S-a: c / target_buses / changed_buses alanlari yok
        c = np.asarray(Fd['c'], np.float64)[ix]
        tb, cb = np.asarray(Fd['target_buses']).astype(str)[ix], np.asarray(Fd['changed_buses']).astype(str)[ix]
        if f in ('C1', 'D1', 'D2'):
            V.add('struct_zero_c', int((c != 0).any(axis=1).sum()))
            V.add('struct_empty_lists', sum(1 for a_, b_ in zip(tb, cb) if parse_list(a_) != [] or parse_list(b_) != []))
            continue
        # --- bara etiketi tanimli saldiri aileleri
        ac = np.abs(c); mx = ac.max(axis=1)
        pre = np.isfinite(c).all(axis=1) & (mx > 0)
        V.add('pre_c_finite_nonzero', int((~pre).sum()))
        with np.errstate(all='ignore'):
            mb = np.empty((m, NB), np.float64)
            for b in range(NB):
                if b == REF: mb[:, b] = ac[:, NB - 1 + b] / mx                                      # abs(c[V_REF]) / max(abs(c))
                else: mb[:, b] = np.maximum(ac[:, theta_col(b, REF)], ac[:, NB - 1 + b]) / mx       # max(abs(c[th_b]), abs(c[V_b])) / max(abs(c))
        mb[~pre] = 0.0
        yc = mb > EPS
        tm = np.zeros((m, NB), bool); cm = np.zeros((m, NB), bool)
        bad_t = bad_c = ref_in_c = 0
        for r in range(m):
            t = parse_list(tb[r]); k = parse_list(cb[r])
            if t is None or len(t) == 0 or len(set(t)) != len(t) or any(not (0 <= b < NB) or b == REF for b in t): bad_t += 1
            if t is not None:
                for b in t:
                    if 0 <= b < NB: tm[r, b] = True
            if k is None: bad_c += 1
            else:
                for b in k:
                    if 0 <= b < NB: cm[r, b] = True
                if REF in k: ref_in_c += 1
        V.add('pre_target_buses', bad_t); V.add('pre_changed_buses_parse', bad_c); V.add('pre_ref_in_changed_buses', ref_in_c)
        yt = tm & yc
        nonref = np.ones(NB, bool); nonref[REF] = False
        E['y_target'][ix] = yt; E['y_changed'][ix] = yc; E['cmask'][ix] = cm
        empty_c = int((~yc.any(axis=1)).sum()); V.add('pre_empty_y_changed', empty_c)
        V.add('pre_changed_not_in_changed_buses', int((yc & ~cm)[:, nonref].sum()))
        s['y_target_sum'] = int(yt.sum()); s['y_changed_sum'] = int(yc.sum()); s['empty_y_target'] = int((~yt.any(axis=1)).sum()); s['empty_y_changed'] = empty_c
        s['target_le_eps'] = int((tm & ~yc).sum()); s['a'] = int((cm & ~yc).sum()); s['b'] = int(yc[:, REF].sum()); s['extra'] = int((yc & ~cm)[:, nonref].sum())
        if need_dist:
            d = dist[f] = dict(hist={}, prox={}, z0_rows=0, n=m)
            groups = dict(target=tm, nontarget=~tm & nonref[None, :], ref=np.broadcast_to(~nonref[None, :], (m, NB)))
            for gname, gm in groups.items():
                sel = mb[gm & pre[:, None]]
                zero = int((sel == 0).sum()); sub = int(((sel > 0) & (sel < 1e-16)).sum())
                idx = np.searchsorted(EDGES, sel, side='right'); bc = np.bincount(idx, minlength=len(EDGES) + 1)
                d['hist'][gname] = [zero, sub] + [int(x) for x in bc[1:]]                              # 19 dilim: sifir, (0,1e-16), searchsorted 1..17
                d['prox'][gname] = [int(((sel > 1e-7) & (sel <= 1e-6)).sum()), int(((sel > 1e-6) & (sel <= 1e-5)).sum())]
            # Z0 olcusu: changed_buses icindeki en az bir REF disi barada max(|c_th|,|c_V|) < 1e-9 * max|c|
            with np.errstate(all='ignore'):
                mxb = np.empty((m, NB))
                for b in range(NB): mxb[:, b] = ac[:, NB - 1 + b] if b == REF else np.maximum(ac[:, theta_col(b, REF)], ac[:, NB - 1 + b])
                res = (cm & nonref[None, :] & (mxb < 1e-9 * mx[:, None])).any(axis=1)
            d['z0_rows'] = int(res.sum())
    return E, stats, dist


# ---------------------------------------------------------------- rapor ayristirma (esnek)
DISC = ('family', 'attack_family', 'split', 'stage', 'group', 'name', 'key')
def flat(o, path=()):
    out = []
    if isinstance(o, dict):
        for k, v in o.items(): out += flat(v, path + (norm_tok(k),))
    elif isinstance(o, list):
        if o and all(isinstance(x, dict) for x in o):
            for i, x in enumerate(o):
                ctx = tuple(norm_tok(x[k]) for k in DISC if k in x and isinstance(x[k], (str, int)) and not isinstance(x[k], bool))
                out += flat({k: v for k, v in x.items() if k not in DISC}, path + (ctx or (f'i{i}',)))
        elif all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in o): out.append((path, list(o)))
        else:
            for i, x in enumerate(o): out += flat(x, path + (f'i{i}',))
    else: out.append((path, o))
    return out


def has_split(path, s):
    for t in path:
        if t == s or t.startswith(s + '_') or t.endswith('_' + s) or (s == 'cal' and t.startswith('calib')): return True
    return False


# metrik: (takma adlar, tum anahtar sozcukler, herhangi biri, haric)
METRICS = dict(
    n=(('n_records', 'n', 'count', 'records', 'n_rows', 'rows', 'num_records', 'n_rec'), (), (), ()),
    defined=((), ('defined',), (), ('not', 'undefined')),
    y_target_sum=((), ('y_target',), (), ('empty', 'eps', 'below', 'le_', 'residu', 'not')),
    y_changed_sum=((), ('y_changed',), (), ('empty', 'ref', 'eps', 'below', 'le_', 'residu', 'not', 'changed_buses')),
    empty_y_target=((), ('empty', 'target'), (), ()),
    empty_y_changed=((), ('empty', 'changed'), (), ()),
    target_le_eps=((), ('target',), ('eps', 'below', 'le_', 'leq', 'residu'), ('empty',)),
    a=(('a', 'a_residue', 'residue_a'), ('changed_buses',), ('eps', 'below', 'le_', 'leq', 'residu'), ('not', 'y_changed')),
    b=(('b',), ('ref',), ('changed',), ('not',)),
    extra=((), ('not', 'changed'), (), ('empty',)),
)
REQ_ALL = ('n', 'defined', 'y_target_sum', 'y_changed_sum')
REQ_BUS = ('empty_y_target', 'empty_y_changed', 'target_le_eps', 'a', 'b')
MINE_KEY = dict(n='n', defined='defined', y_target_sum='y_target_sum', y_changed_sum='y_changed_sum', empty_y_target='empty_y_target', empty_y_changed='empty_y_changed',
                target_le_eps='target_le_eps', a='a', b='b', extra='extra')


def mmatch(spec, s):
    al, allk, anyk, exc = spec
    if s in al: return True
    if not allk: return False
    return all(k in s for k in allk) and (not anyk or any(k in s for k in anyk)) and not any(e in s for e in exc)


def lookup(leaves, fam, split, spec):
    ft = norm_tok(fam); res = []
    for path, v in leaves:
        if isinstance(v, (list, dict, str)) or isinstance(v, bool) or v is None: continue
        if ft not in path or not has_split(path, split): continue
        cands = [path[-1]] + ([path[-2] + '_' + path[-1]] if len(path) > 1 else [])
        if any(mmatch(spec, c) for c in cands): res.append(v)
    return res


def grp_of(path):
    for t in path:
        if ('non' in t and 'target' in t) or t in ('other', 'off_target', 'hedef_disi'): return 'nontarget'
    for t in path:
        if t == 'ref' or t.startswith('ref_') or t.endswith('_ref'): return 'ref'
    for t in path:
        if 'target' in t: return 'target'
    return None


def dist_leaves(leaves, kind, fam=None):
    """kind 'hist' ya da 'prox'; fam None -> yolunda hicbir aile adi gecmeyen (toplam) yapraklar. Yalniz train / bolmesiz yapraklar. Doner {grup: [(yol, deger)]}."""
    famt = {norm_tok(f) for f in ALL_FAMS}; out = defaultdict(list)
    for path, v in leaves:
        if any(has_split(path, s) for s in ('test', 'cal', 'val')): continue
        if kind == 'hist' and not any('hist' in t for t in path): continue
        if kind == 'prox' and not any(('prox' in t or 'near' in t) for t in path): continue
        if fam is not None and norm_tok(fam) not in path: continue
        if fam is None and any(t in famt for t in path): continue
        g = grp_of(path)
        if g: out[g].append((path, v))
    return out


def prox_value(entries):
    """eps yakinligi yapraklarindan [lo, hi] ya da None."""
    for path, v in entries:
        if isinstance(v, list) and len(v) == 2: return [int(v[0]), int(v[1])]
    lo = hi = None
    for path, v in entries:
        j = '_'.join(path)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if re.search(r'1e_0?7', j) and not re.search(r'1e_0?5', j): lo = int(v)
            elif re.search(r'1e_0?5', j): hi = int(v)
    return [lo, hi] if lo is not None and hi is not None else None


HYG_TOK = ('hist', 'prox', 'near', 'edges', 'bins', 'mean', 'std', 'min', 'max', 'median', 'quantile', 'percentile', 'dist', 'mb')
def report_hygiene(leaves):
    """Raporda test/cal yolu altinda dagilim degeri var mi (kart §4). Doner (ihlal sayisi, ornek yollar)."""
    bad = []
    for path, v in leaves:
        if not any(has_split(path, s) for s in RESTRICTED): continue
        why = None
        if any(h == t or t.startswith(h + '_') or t.endswith('_' + h) or (h in ('hist', 'prox', 'dist') and h in t) for t in path for h in HYG_TOK): why = 'dagilim anahtari'
        elif isinstance(v, list) and len(v) >= 3: why = 'sayi listesi'
        elif isinstance(v, float) and not float(v).is_integer(): why = 'tamsayi olmayan sayi'
        if why: bad.append('.'.join(path) + f' ({why})')
    return len(bad), bad[:10]


def walk_manifest(o, pairs, hexset):
    if isinstance(o, dict):
        pk = next((k for k in ('path', 'file', 'name', 'filename') if isinstance(o.get(k), str)), None)
        sk = next((k for k in ('sha256', 'sha', 'sha_256') if isinstance(o.get(k), str) and HEX64.fullmatch(o[k])), None)
        if pk and sk: pairs.append((o[pk], o[sk]))
        for k, v in o.items():
            if isinstance(v, str) and HEX64.fullmatch(v):
                hexset.add(v)
                if ('.' in str(k) or '/' in str(k)) and k != sk: pairs.append((str(k), v))
            else: walk_manifest(v, pairs, hexset)
    elif isinstance(o, list):
        for v in o: walk_manifest(v, pairs, hexset)
    elif isinstance(o, str) and HEX64.fullmatch(o): hexset.add(o)


def find_eps(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if 'eps' in norm_tok(k) and isinstance(v, (int, float)) and not isinstance(v, bool): return v
            r = find_eps(v)
            if r is not None: return r
    elif isinstance(o, list):
        for v in o:
            r = find_eps(v)
            if r is not None: return r
    return None


# ---------------------------------------------------------------- denetim
def run_audit(loc_dir, system, groups=None, proj=PROJ, synthetic=False, overwrite=False, verbose=True):
    loc_dir = os.path.abspath(loc_dir); proj = os.path.abspath(proj)
    out_audit, out_log = os.path.join(loc_dir, 'audit.json'), os.path.join(loc_dir, 'audit_access_log.jsonl')
    if not overwrite and (os.path.exists(out_audit) or os.path.exists(out_log)):
        raise FileExistsError(f'{out_audit} ya da {out_log} var; --overwrite olmadan uzerine yazilmaz')
    session = hashlib.sha256((str(time.time()) + loc_dir).encode()).hexdigest()[:8]
    LOG = AccessLog(session)
    R = dict(tool=VERSION, system=system, loc_dir=os.path.basename(loc_dir), t=time.strftime('%Y-%m-%d %H:%M:%S'), synthetic=bool(synthetic), checks={}, warnings=[],
             format_assumptions=ASSUMPTIONS, groups_spec='all' if groups is None else sorted(groups))
    R['code_sha256'] = sha_file(os.path.abspath(__file__))
    CH = R['checks']
    def check(name, ok, **kw): CH[name] = dict(pass_=bool(ok), **kw)
    def warn(m): R['warnings'].append(m)
    P = lambda *a: os.path.join(loc_dir, *a)
    rel = lambda p: os.path.relpath(p, proj).replace(os.sep, '/') if os.path.abspath(p).startswith(proj) else os.path.abspath(p)

    # ---- kilit zinciri: G kilidi -> Sa/Sb kilitleri -> kaynak / graf dizinleri
    lock_bad = []
    try:
        gp = os.path.join(proj, LOCK_G[system]); GL = jload(gp); LOG.log(gp, 'lock', rel=rel(gp))
        sa_p, sb_p = os.path.join(proj, GL['sa_lock']), os.path.join(proj, GL['sb_lock'])
        for p_, key in ((sa_p, 'sa_lock_sha'), (sb_p, 'sb_lock_sha')):
            LOG.log(p_, 'lock', rel=rel(p_))
            if sha_file(p_) != GL.get(key): lock_bad.append(f'{os.path.basename(p_)} SHA\'si G kilidindeki {key} ile uyusmuyor')
        SAL, SBL = jload(sa_p), jload(sb_p)
        sa_dir, sb_dir, gr_dir = (os.path.join(proj, SAL['run_dir']), os.path.join(proj, SBL['run_dir']), os.path.join(proj, GL['graph_dir']))
        LSA, LSB, LGR = SAL['static_a_files'], SBL['static_b_files'], GL['graph_files']
        lock_paths = {'G': gp, 'Sa': sa_p, 'Sb': sb_p}
    except Exception as ex:
        check('locks', False, why=f'kilit zinciri okunamadi: {ex!r}'); return finish(R, CH, LOG, out_audit, out_log, None)
    SRCDIR = dict(a=sa_dir, b=sb_dir); LOCKMAP = dict(a=LSA, b=LSB)
    try:
        Ca_p, Cb_p = os.path.join(sa_dir, 'constants.json'), os.path.join(sb_dir, 'constants.json')
        Ca, C = jload(Ca_p), jload(Cb_p)
        LOG.log(Ca_p, 'structural-check', rel=rel(Ca_p)); LOG.log(Cb_p, 'structural-check', rel=rel(Cb_p))
        NB, NL, REF = int(C['NB']), int(C['NL']), int(C['REF']); NC = len(C['KIND'])
        splits = {int(k): str(v) for k, v in C['group_splits'].items()}
        same = all(json.dumps(Ca.get(k), sort_keys=True) == json.dumps(C.get(k), sort_keys=True) for k in ('NB', 'NL', 'REF', 'KIND', 'group_splits'))
        for nm_, p_, LK in (('a', Ca_p, LSA), ('b', Cb_p, LSB)):
            if 'constants.json' in LK and LK['constants.json'] != sha_file(p_): lock_bad.append(f'constants.json SHA\'si {nm_} kilidiyle uyusmuyor')
    except Exception as ex:
        check('constants', False, why=f'constants.json okunamadi: {ex!r}'); return finish(R, CH, LOG, out_audit, out_log, None)
    dims_ok = True if synthetic else (EXPECTED_DIMS[system] == (NB, REF, NC))
    check('constants', same and dims_ok and NB >= 3 and 0 <= REF < NB, sa_sb_equal=bool(same), dims=dict(NB=NB, NL=NL, REF=REF, NC=NC), expected=None if synthetic else EXPECTED_DIMS[system])

    # ---- beklenen grup kumesi, dosya kumeleri
    gset = sorted(g for g in splits if groups is None or g in groups)
    def lbl_path(st, g): return P(f'labels_loc_{TAG[st]}_g{g}.npz')
    present = sorted(fn for fn in os.listdir(loc_dir) if re.fullmatch(r'labels_loc_.*\.npz', fn))
    exp_names = {f'labels_loc_{TAG[st]}_g{g}.npz' for st in 'ab' for g in gset}
    missing_files = sorted(exp_names - set(present)); unexpected_files = sorted(set(present) - exp_names) if groups is None else []
    check('label_files', not missing_files and not unexpected_files, expected=len(exp_names), present=len(present), missing=missing_files[:20], unexpected=unexpected_files[:20])

    V = Tally(); CNT = defaultdict(lambda: defaultdict(int)); HIST = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    Z0 = defaultdict(lambda: [0, 0]); ROWS = defaultdict(int); n_groups = defaultdict(int); train_groups_done = set()
    PROX = defaultdict(lambda: defaultdict(lambda: [0, 0])); HISTD = defaultdict(lambda: defaultdict(lambda: np.zeros(len(EDGES) + 2, np.int64)))
    src_sha_bad = []; gr_sha_bad = []; src_files_used = {}; gr_files_used = {}
    for st in 'ab':
        for g in gset:
            split = splits[g]; grp = f'{TAG[st]}:g{g}'; V.ctx = (grp, split); n_groups[split] += 1
            sp = os.path.join(SRCDIR[st], f'records_g{g}.npz'); gpth = os.path.join(gr_dir, f'graph_records_{TAG[st]}_g{g}.npz'); lp = lbl_path(st, g)
            if not os.path.isfile(sp): V.add('struct_source_missing'); continue
            LOG.log(sp, 'structural-check', split=split, rel=rel(sp)); src_files_used[sp] = os.path.basename(sp)
            if LOCKMAP[st].get(os.path.basename(sp)) != sha_file(sp): src_sha_bad.append(grp); V.add('src_sha_vs_lock')
            D = np.load(sp, allow_pickle=False)
            fields = SRC_FIELDS_A if st == 'a' else SRC_FIELDS_B
            if any(k not in D.files for k in fields): V.add('struct_source_fields'); continue
            Fall = {k: D[k] for k in fields}
            rid = Fall['record_id'].astype(str); se = Fall['se_code'].astype(str)
            sel = (se == 'ok') if st == 'a' else ((Fall['feasible'].astype(np.int64) == 1) & (se == 'ok'))
            gs = np.unique(Fall['split'].astype(str)); gi = np.unique(Fall['group_id'])
            if len(gs) != 1 or gs[0] != split or len(gi) != 1 or int(gi[0]) != g: V.add('struct_split_group')
            Fd = {k: v[sel] for k, v in Fall.items()}
            n = int(sel.sum())
            if n and Fd['mask_true'].shape != (n, NC): V.add('struct_mask_true_shape'); continue
            if any(RID.match(x) is None or int(RID.match(x).group(1)) != g for x in Fd['record_id'].astype(str)): V.add('struct_record_id_group')
            if len(np.unique(Fd['record_id'])) != n: V.add('struct_record_id_dup')
            if st == 'b' and n and Fd['c'].shape != (n, 2 * NB - 1): V.add('struct_c_shape'); continue
            # S-b'de saf 'clean' / c_A=0&dos=0 satiri olmamali (kart §3) -> derive icinde c_A/dos denetimi ve bilinmeyen aile
            E, stats, dist = derive(st, Fd, NB, REF, NC, V, need_dist=(split == 'train')) if n else (None, {}, {})
            for f, s in stats.items():
                for k, v in s.items(): CNT[(split, f)][k] += v
            ROWS[(split, st)] += n
            if split == 'train':
                train_groups_done.add((st, g))
                for f, d in dist.items():
                    Z0[f][0] += d['z0_rows']; Z0[f][1] += d['n']
                    for gname in ('target', 'nontarget', 'ref'):
                        HISTD[f][gname] += np.array(d['hist'][gname], np.int64)
                        PROX[f][gname][0] += d['prox'][gname][0]; PROX[f][gname][1] += d['prox'][gname][1]
            # ---- graf record_id
            if not os.path.isfile(gpth):
                if n: V.add('rowset_graph_missing')
                gr_rid = None
            else:
                LOG.log(gpth, 'structural-check', split=split, rel=rel(gpth)); gr_files_used[gpth] = os.path.basename(gpth)
                if LGR.get(os.path.basename(gpth)) != sha_file(gpth): gr_sha_bad.append(grp); V.add('graph_sha_vs_lock')
                gr_rid = np.load(gpth, allow_pickle=False)['record_id']
                if gr_rid.shape != (n,) or not np.array_equal(gr_rid.astype(str), Fd['record_id'].astype(str)): V.add('rowset_graph_vs_source')
            # ---- uretici etiket dosyasi
            if not os.path.isfile(lp): continue
            LOG.log(lp, 'structural-check', split=split, rel=rel(lp))
            Pz = np.load(lp, allow_pickle=False)
            keys = set(Pz.files)
            if keys != set(LABEL_KEYS): V.add('layout_keys');
            ok_l = {}
            want = dict(record_id=None, y_target=(n, NB), y_changed=(n, NB), y_channel=(n, NC), bus_label_defined=(n,))
            for k, shp in want.items():
                if k not in keys: continue
                a = Pz[k]
                if k == 'record_id':
                    if a.dtype.kind != 'U' or a.ndim != 1: V.add('layout_dtype_shape'); continue
                    ok_l[k] = a; continue
                if a.dtype != np.bool_: V.add('layout_dtype_shape'); continue
                if a.shape != shp: V.add('layout_dtype_shape'); continue
                ok_l[k] = a
            aligned = False
            if 'record_id' in ok_l and gr_rid is not None:
                pr = ok_l['record_id']
                if pr.dtype != gr_rid.dtype: V.add('layout_record_id_dtype')
                if pr.shape != gr_rid.shape or sorted(pr.tolist()) != sorted(gr_rid.tolist()): V.add('row_set')
                elif not np.array_equal(pr, gr_rid): V.add('row_order')
                else: aligned = True
            if not aligned or E is None: continue
            for k, ek in (('y_target', 'y_target'), ('y_changed', 'y_changed'), ('y_channel', 'y_channel'), ('bus_label_defined', 'defined')):
                if k in ok_l: V.add('labels_' + k, int((ok_l[k] != E[ek]).reshape(n, -1).any(axis=1).sum()))
            if all(k in ok_l for k in ('y_target', 'y_changed', 'y_channel', 'bus_label_defined')):
                Pt, Pc, Pch, Pd = (ok_l[k] for k in ('y_target', 'y_changed', 'y_channel', 'bus_label_defined'))
                fam = E['fam']; nonref = np.ones(NB, bool); nonref[REF] = False
                V.add('family_C1_defined_false', int(((fam == 'C1') & Pd).sum()))
                V.add('family_defined_true', int(((fam != 'C1') & ~Pd).sum()))
                zr = np.isin(fam, ZERO_FAMS)
                V.add('family_zero_labels', int(((zr | (fam == 'C1')) & (Pt.any(axis=1) | Pc.any(axis=1))).sum()) + int((zr & Pch.any(axis=1)).sum()))
                bf = np.isin(fam, BUS_FAMS)
                V.add('consistency_target_subset_changed', int((Pt & ~Pc).any(axis=1).sum()))
                V.add('consistency_changed_nonempty', int((bf & Pd & ~Pc.any(axis=1)).sum()))
                V.add('consistency_changed_in_changed_buses', int((Pc & ~E['cmask'])[:, nonref].sum()))
                V.add('consistency_target_no_ref', int(Pt[:, REF].sum()))
    V.ctx = (None, None)

    # ---- kontrol ozetleri
    def vcheck(name, keys, **kw): check(name, all(V.count(k) == 0 for k in keys), counts={k: V.count(k) for k in keys if V.count(k)}, groups=sorted({x for k in keys for x in V.groups(k)})[:25], **kw)
    vcheck('structure_source', ['struct_unknown_family', 'struct_c_A_dos', 'struct_mask_true_zero', 'struct_zero_c', 'struct_empty_lists', 'struct_source_missing', 'struct_source_fields',
                               'struct_split_group', 'struct_mask_true_shape', 'struct_record_id_group', 'struct_record_id_dup', 'struct_c_shape'])
    vcheck('preconditions', ['pre_c_finite_nonzero', 'pre_target_buses', 'pre_changed_buses_parse', 'pre_ref_in_changed_buses', 'pre_empty_y_changed', 'pre_changed_not_in_changed_buses'])
    vcheck('layout_dtypes_shapes', ['layout_keys', 'layout_dtype_shape', 'layout_record_id_dtype'])
    vcheck('row_set', ['row_set', 'rowset_graph_missing', 'rowset_graph_vs_source'])
    vcheck('row_order', ['row_order'])
    for k in ('y_target', 'y_changed', 'y_channel', 'bus_label_defined'): vcheck('labels_' + k, ['labels_' + k], note='uretici dizisi ile kaynaktan yeniden turetilen dizi bit duzeyinde esit')
    vcheck('family_C1_defined_false', ['family_C1_defined_false']); vcheck('family_defined_true', ['family_defined_true']); vcheck('family_zero_labels', ['family_zero_labels'])
    vcheck('consistency', ['consistency_target_subset_changed', 'consistency_changed_nonempty', 'consistency_changed_in_changed_buses', 'consistency_target_no_ref'])
    vcheck('source_sha_vs_lock', ['src_sha_vs_lock', 'graph_sha_vs_lock'])
    if groups is None and not synthetic:
        tot = {s: sum(ROWS[(sp, s)] for sp in SPLITS) for s in 'ab'}
        check('row_totals', tot == EXPECTED_ROWS[system], rows=tot, expected=EXPECTED_ROWS[system])
    else: check('row_totals', True, skipped=True, rows={s: sum(ROWS[(sp, s)] for sp in SPLITS) for s in 'ab'}, note='grup alt kumesi ya da sentetik kip: toplam beklentisi atlandi')

    # ---- sayimlar (audit.json'a; test/cal icin yalniz sayim)
    counts = {sp: {} for sp in SPLITS}
    for (sp, f), d in CNT.items(): counts[sp][f] = dict(d)
    # ---- uretici raporu
    rep_present = os.path.isfile(P('report.json')); leaves = []
    if rep_present:
        LOG.log(P('report.json'), 'audit-read', rel=rel(P('report.json')))
        try: REP = jload(P('report.json')); leaves = flat(REP)
        except Exception as ex: rep_present = False; warn(f'report.json okunamadi: {ex!r}')
    mism, nf, ok_n = [], [], 0
    for sp in SPLITS:
        for f, s in counts[sp].items():
            if f not in ALL_FAMS or s.get('n', 0) == 0: continue
            req = REQ_ALL + (REQ_BUS if f in BUS_FAMS else ())
            for mk in req + (('extra',) if f in BUS_FAMS else ()):
                vals = lookup(leaves, f, sp, METRICS[mk]); mine = int(s.get(MINE_KEY[mk], 0))
                if not vals:
                    if mk in req: nf.append(f'{sp}/{f}/{mk}')
                elif any(int(v) == mine and float(v) == mine for v in vals): ok_n += 1
                else: mism.append(f'{sp}/{f}/{mk}: rapor {vals[:3]} ≠ denetim {mine}')
    # histogram + eps yakinligi (yalniz train)
    train_cnt = counts['train']; hist_ok = hist_bad = hist_nf = 0; hist_msgs = []
    for kind in ('hist', 'prox'):
        for gname in ('target', 'nontarget', 'ref'):
            fam_found = {}; any_fam = False
            for f in BUS_FAMS:
                if train_cnt.get(f, {}).get('n', 0) == 0: continue
                ent = dist_leaves(leaves, kind, f).get(gname)
                if ent: any_fam = True; fam_found[f] = ent
            if any_fam:
                for f in BUS_FAMS:
                    if train_cnt.get(f, {}).get('n', 0) == 0: continue
                    ent = fam_found.get(f)
                    mine19 = [int(x) for x in HISTD[f][gname]] if f in HISTD else None
                    mine = mine19 if kind == 'hist' else (PROX[f][gname] if f in PROX else None)
                    st_ = cmp_dist(kind, ent, mine19, mine)
                    if st_ == 'ok': hist_ok += 1
                    elif st_ == 'nf': hist_nf += 1; hist_msgs.append(f'{kind}/{f}/{gname}: raporda yok')
                    else: hist_bad += 1; hist_msgs.append(f'{kind}/{f}/{gname}: {st_}')
            else:
                ent = dist_leaves(leaves, kind, None).get(gname)
                tot19 = sum((HISTD[f][gname] for f in HISTD), np.zeros(len(EDGES) + 2, np.int64)); tp = [sum(PROX[f][gname][i] for f in PROX) for i in (0, 1)]
                st_ = cmp_dist(kind, ent, [int(x) for x in tot19], [int(x) for x in tot19] if kind == 'hist' else tp)
                if st_ == 'ok': hist_ok += 1
                elif st_ == 'nf': hist_nf += 1; hist_msgs.append(f'{kind}/toplam/{gname}: raporda yok')
                else: hist_bad += 1; hist_msgs.append(f'{kind}/toplam/{gname}: {st_}')
    check('report_present', rep_present)
    check('report_counts', rep_present and not mism and hist_bad == 0, n_matched=ok_n + hist_ok, mismatches=mism[:30] + [m for m in hist_msgs if 'raporda yok' not in m][:20])
    check('report_coverage', rep_present and not nf and hist_nf == 0, not_found=nf[:40], hist_not_found=[m for m in hist_msgs if 'raporda yok' in m][:20], note='rapor anahtar adlari belirsiz (F4-F6); eslesmeyen sayilar uretici cikti bicimiyle uzlastirilmali')
    nh, hex_ = report_hygiene(leaves); check('report_hygiene', rep_present and nh == 0, n_violations=nh, examples=hex_)

    # ---- schema.json
    sch_ok = os.path.isfile(P('schema.json')); eps_found = None; sch_msg = ''
    if sch_ok:
        LOG.log(P('schema.json'), 'audit-read', rel=rel(P('schema.json')))
        try: eps_found = find_eps(jload(P('schema.json')))
        except Exception as ex: sch_ok = False; sch_msg = repr(ex)
    if eps_found is None and sch_ok: warn('schema.json icinde eps alani bulunamadi')
    check('schema_json', sch_ok and (eps_found is None or float(eps_found) == EPS), eps=eps_found, why=sch_msg)

    # ---- manifest
    mf_bad = []; mf_cover = dict(labels=0, locks=0, sources=0, graph=0)
    if not os.path.isfile(P('manifest.json')): mf_bad.append('manifest.json yok')
    else:
        LOG.log(P('manifest.json'), 'audit-read', rel=rel(P('manifest.json')))
        try:
            MF = jload(P('manifest.json')); pairs = []; hexset = set(); walk_manifest(MF, pairs, hexset)
            listed = {}
            for pth, h in pairs:
                bn = os.path.basename(str(pth)); disk = None
                m_rec = re.fullmatch(r'records_g(\d+)\.npz', bn)
                if m_rec:
                    d_ = os.path.basename(os.path.dirname(str(pth)).replace('\\', '/'))
                    stg = 'a' if d_ == os.path.basename(sa_dir) else ('b' if d_ == os.path.basename(sb_dir) else None)
                    disk = os.path.join(SRCDIR[stg], bn) if stg else None
                    if disk is None: mf_bad.append(f'kaynak yolu cozulemedi: {pth}'); continue
                elif re.fullmatch(r'graph_records_.*\.npz', bn): disk = os.path.join(gr_dir, bn)
                elif bn.startswith('analiz_kumesi_kilidi_'): disk = next((c for c in (os.path.join(proj, str(pth)), os.path.join(proj, 'on_kayit', bn)) if os.path.isfile(c)), None)
                else: disk = P(bn)
                if disk is None or not os.path.isfile(disk): mf_bad.append(f'manifestte listelenen dosya diskte yok: {pth}'); continue
                if sha_file(disk) != h: mf_bad.append(f'manifest SHA diskle uyusmuyor: {pth}')
                listed[os.path.basename(disk)] = h
            for fn in sorted(exp_names & set(present)):
                if fn not in listed: mf_bad.append(f'etiket dosyasi manifestte yok: {fn}')
                else: mf_cover['labels'] += 1
            for nm_, p_ in lock_paths.items():
                if sha_file(p_) in hexset: mf_cover['locks'] += 1
                else: mf_bad.append(f'{nm_} kilidinin SHA\'si manifestte yok')
            for p_ in src_files_used:
                if sha_file(p_) in hexset: mf_cover['sources'] += 1
                else: mf_bad.append(f'kaynak SHA manifestte yok: {os.path.basename(p_)}')
            for p_ in gr_files_used:
                if sha_file(p_) in hexset: mf_cover['graph'] += 1
                else: mf_bad.append(f'graf SHA manifestte yok: {os.path.basename(p_)}')
        except Exception as ex: mf_bad.append(f'manifest.json cozulemedi: {ex!r}')
    check('manifest', not mf_bad, problems=mf_bad[:25], n_problems=len(mf_bad), covered=mf_cover)

    # ---- uretici erisim gunlugu
    al_bad = []; al_n = 0; seen_src = set(); seen_gr = set()
    if not os.path.isfile(P('access_log.jsonl')): al_bad.append('access_log.jsonl yok')
    else:
        LOG.log(P('access_log.jsonl'), 'audit-read', rel=rel(P('access_log.jsonl')))
        with open(P('access_log.jsonl'), encoding='utf-8') as f:
            for ln, line in enumerate(f, 1):
                if not line.strip(): continue
                try: e = json.loads(line)
                except Exception: al_bad.append(f'satir {ln}: JSON degil'); continue
                al_n += 1; pth = str(e.get('path', '')).replace('\\', '/'); bn = os.path.basename(pth); role = e.get('role'); sha = e.get('sha256') or e.get('sha')
                m_rec = re.fullmatch(r'records_g(\d+)\.npz', bn); m_gr = re.fullmatch(r'graph_records_(sa|sb)_g(\d+)\.npz', bn)
                if m_rec:
                    g = int(m_rec.group(1)); d_ = os.path.basename(os.path.dirname(pth)); stg = 'a' if d_ == os.path.basename(sa_dir) else ('b' if d_ == os.path.basename(sb_dir) else None)
                    sp = e.get('split') or splits.get(g)
                    if stg is None: al_bad.append(f'satir {ln}: kaynak asamasi cozulemedi {pth}'); continue
                    seen_src.add((stg, g))
                    if sp in RESTRICTED and role != 'export': al_bad.append(f'satir {ln}: {sp} kaynak dosyasi {role} rolu ile acilmis (yalniz export): {bn}')
                    if sha != LOCKMAP[stg].get(bn): al_bad.append(f'satir {ln}: kaynak SHA kilitle uyusmuyor: {bn}')
                elif m_gr:
                    g = int(m_gr.group(2)); stg = 'a' if m_gr.group(1) == 'sa' else 'b'; seen_gr.add((stg, g))
                    if role != 'structural-check': al_bad.append(f'satir {ln}: graf dosyasi {role} rolu ile acilmis (yalniz structural-check): {bn}')
                    if sha != LGR.get(bn): al_bad.append(f'satir {ln}: graf SHA G kilidiyle uyusmuyor: {bn}')
        miss = sorted(f'{TAG[s]}:g{g}' for s in 'ab' for g in gset if (s, g) not in seen_src)
        missg = sorted(f'{TAG[s]}:g{g}' for s in 'ab' for g in gset if (s, g) not in seen_gr)
        if miss: al_bad.append(f'{len(miss)} kaynak dosyasi gunlukte yok: {miss[:5]}')
        if missg: al_bad.append(f'{len(missg)} graf dosyasi gunlukte yok: {missg[:5]}')
    check('producer_access_log', not al_bad, n_entries=al_n, problems=al_bad[:25], n_problems=len(al_bad))
    check('locks', not lock_bad, problems=lock_bad[:10], locks={k: rel(v) for k, v in lock_paths.items()})

    # ---- Z0 olcusu (yalniz train) ve yalniz-train dagilimlar
    all_train = {(s, g) for s in 'ab' for g in splits if splits[g] == 'train'}
    train_complete = all_train <= train_groups_done
    z0 = {f: dict(n_train=int(v[1]), n_with_nonref_residue=int(v[0]), fraction=(v[0] / v[1] if v[1] else None)) for f, v in sorted(Z0.items())}
    check('z0_residue_measured', train_complete and all(f in Z0 for f in BUS_FAMS), covers_all_train_groups=bool(train_complete), n_train_groups=len({g for s, g in train_groups_done}),
          note='Z0 olcusu: changed_buses icinde max(|c_th|,|c_V|) < 1e-9*max|c| olan en az bir REF disi bara bulunan kayit orani (kart §4)')
    # ---- kendi erisim denetimi (test/cal yalniz structural-check)
    bad_own = [e for e in LOG.buf if e.get('split') in RESTRICTED and e['role'] != 'structural-check']
    check('own_access', not bad_own, n_entries=len(LOG.buf))

    R['counts'] = counts
    R['train_only'] = dict(histogram_bins=['zero', '(0,1e-16)'] + [f'searchsorted_{i}' for i in range(1, len(EDGES) + 1)], edges=[float(x) for x in EDGES],
                           histogram={f: {g: [int(x) for x in HISTD[f][g]] for g in ('target', 'nontarget', 'ref')} for f in sorted(HISTD)},
                           eps_proximity={f: {g: PROX[f][g] for g in ('target', 'nontarget', 'ref')} for f in sorted(PROX)}, z0_residue=z0)
    R['z0_residue'] = z0
    R['per_split_group_pass_fail'] = {sp: dict(groups=n_groups[sp], groups_fail=len(V.fail_groups[sp]), groups_pass=n_groups[sp] - len(V.fail_groups[sp])) for sp in SPLITS}
    R['rows'] = {f'{sp}/{s}': ROWS[(sp, s)] for sp in SPLITS for s in 'ab'}
    return finish(R, CH, LOG, out_audit, out_log, True)


def cmp_dist(kind, entries, mine19, mine):
    """Rapor yapraklari ile denetim degeri: 'ok' | 'nf' | mesaj."""
    if not entries: return 'nf'
    if kind == 'hist':
        lst = [v for _, v in entries if isinstance(v, list)]
        if not lst: return 'nf'
        for v in lst:
            if len(v) == len(mine19) and [int(x) for x in v] == mine19: return 'ok'
            if len(v) == len(mine19) - 1 and [int(x) for x in v] == [mine19[0] + mine19[1]] + mine19[2:]: return 'ok'
        return f'rapor {lst[0][:6]}... ≠ denetim {mine19[:6]}...'
    v = prox_value(entries)
    if v is None: return 'nf'
    return 'ok' if v == list(mine) else f'rapor {v} ≠ denetim {list(mine)}'


def finish(R, CH, LOG, out_audit, out_log, ran):
    R['pass_'] = bool(CH) and all(c['pass_'] for c in CH.values())
    R['n_checks'] = len(CH); R['failed_checks'] = sorted(k for k, v in CH.items() if not v['pass_'])
    with open(out_audit, 'w', encoding='utf-8') as f: json.dump(R, f, indent=1, ensure_ascii=False, default=str)
    with open(out_log, 'w', encoding='utf-8') as f:
        for e in LOG.buf: f.write(json.dumps(e, ensure_ascii=False) + '\n')
    return R


def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-c yerellestirme etiketleri bagimsiz denetcisi')
    ap.add_argument('loc_dir'); ap.add_argument('--system', required=True, choices=('ieee14', 'ieee39'))
    ap.add_argument('--groups', default=None, help='ornek: 0,3,5-7 (kod sinamasi / egitim alt kumesi)')
    ap.add_argument('--proj-root', default=PROJ); ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--synthetic', action='store_true', help='yalniz kendi sinamasi: boyut ve toplam beklentisi atlanir')
    a = ap.parse_args(argv)
    try: R = run_audit(a.loc_dir, a.system, groups=parse_groups(a.groups) if a.groups else None, proj=a.proj_root, synthetic=a.synthetic, overwrite=a.overwrite)
    except FileExistsError as ex: print('HATA:', ex); return 2
    for k, v in R['checks'].items(): print(f"{'PASS' if v['pass_'] else 'FAIL'}  {k}")
    print('AUDIT', 'PASS' if R['pass_'] else 'FAIL', '->', os.path.join(a.loc_dir, 'audit.json'))
    return 0 if R['pass_'] else 1


if __name__ == '__main__': sys.exit(main())
