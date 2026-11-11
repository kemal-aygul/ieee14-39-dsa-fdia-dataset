# Graf (GNN) ekinin BAGIMSIZ denetcisi (plan_taslak/GRAF_VERI_EKI_PLANI.md v0.3.1: G-A1..G-A7, G-T1..G-T7, §5; AGENTS kural 5).
# generator/ altindan HICBIR SEY ice aktarmaz (export_graph.py, static39.py, gen_core*.py dahil); yalniz numpy + standart kutuphane.
# Kanonik x_hat S8 §2 madde 1 metninden (a)/(b) + theta sarmasi (theta - 2*pi*round(theta/2pi)) olarak burada yeniden yazilmistir; NB/REF constants.json'dan.
#   python audit_graph.py <graph_dir> --system {ieee14,ieee39} --sa-dir DIR --sb-dir DIR [--groups 0,3,5-7] [--feature-schemas A.json B.json]
# Yazdigi tek yerler: <graph_dir>/audit.json ve <graph_dir>/audit_access_log.jsonl. Kaynak/kilit dosyalarina hicbir sey yazmaz.
# Test hijyeni: test (ve cal) bolmesi icin yalniz yapisal / gecti-kaldi / sayim; dagilim istatistigi (ortalama, min/max, dagilim) hesaplanmaz,
#   audit.json'da test icin yalniz gecti/kaldi ve uyusmazlik SAYILARI yer alir; test kaynak dosyalari yalniz 'structural-check' / 'count' rolleriyle acilir.
# Cikis kodu: gecerse 0, kalirsa 1.
import os, sys, re, json, hashlib, time, argparse
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
VERSION = 'audit_graph 1.0'
HEX64 = re.compile(r'[0-9a-f]{64}')
RESTRICTED = ('test', 'cal')                    # raporlamada yalniz gecti/kaldi + sayim
TEST_ROLES_OK = ('export', 'structural-check', 'count')   # plan §5: test grubu dosyalari yalniz bu rollerle
KINDS = ('V', 'P', 'Q', 'Pf', 'Qf', 'Pg', 'Qg')
EDGE_KINDS = ('Pf', 'Qf')
SIGNALS = ('z', 'sigma', 'mask_avail', 'r_N')
# Kanal sutunu / dosya adi olarak asla gorunmemesi gereken kahin-etiket adlari (plan §2; sutun adi denetimi icin ac. kume, 'theta' gibi x_hat adlari DISINDA)
LEAK_NAMES = {'z_clean', 'h_true', 'x_true', 'a', 'c', 'x_target', 'mask_true', 'mask_access', 'c_A', 'dos', 'attack_family', 'target_buses',
              'changed_buses', 'feasible', 'stealth_pass', 'stealth_pass_cal', 'split', 'se_code', 'dos_family', 'dos_rate', 'rtu_lost', 'access_model'}
# Plan §2'nin izin verdigi graf-kayit dizi anahtarlari (disindakiler: allow listesinde ise UYARI, yasak/tasinmayanlar ise HATA)
PLAN_RECORD_KEYS = {'record_id', 'x_node', 'x_edge', 'edge_active', 'J', 'iters'}
NOT_CARRIED = {'se_code', 'r', 'topology_id', 'kappa_id', 'channel_meta'}   # plan: se_code tasinmaz; allow listesi yalniz z,sigma,mask,x_hat,r_N,edge_active,J,iters
CARRIED_SOURCE = {'z', 'sigma', 'mask_avail', 'x_hat', 'r_N', 'J', 'iters', 'record_id'}   # tamlik kurali: bunlarin disindaki HER kaynak alani graf forbid listesinde olmali (B1)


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
    """Denetcinin kendi erisim gunlugu: actigi her kaynak dosya icin yol, SHA-256, rol, bolme. Test dosyasi yalniz TEST_ROLES_OK rolleriyle acilabilir."""
    def __init__(self, session): self.buf = []; self.session = session
    def log(self, path, role, split=None, rel=None):
        if split in RESTRICTED and role not in TEST_ROLES_OK: raise RuntimeError(f'{split} bolmesi dosyasi {role} rolu ile acilamaz: {path}')
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), session=self.session, tool=VERSION, path=(rel or path).replace(os.sep, '/'), sha256=sha_file(path), role=role)
        if split is not None: e['split'] = split
        self.buf.append(e); return e['sha256']


# ---------------------------------------------------------------- sabitler
def load_const(path):
    C = jload(path)
    for k in ('GHK', 'BHK', 'BH', 'TAP', 'PHI', 'SH_G', 'SH_B'): C[k] = np.asarray(C[k], float)
    for k in ('F', 'T', 'SH_BUS', 'ZI', 'GEN_BUS', 'PV_BUS', 'PQ_BUS'): C[k] = np.asarray(C[k], np.int64)
    for k in ('NB', 'NL', 'REF'): C[k] = int(C[k])
    C['KIND'] = [str(x) for x in C['KIND']]; C['LINE_IDX'] = [str(x) for x in C['LINE_IDX']]
    C['group_splits'] = {int(k): str(v) for k, v in C['group_splits'].items()}
    C['NCH'] = len(C['KIND'])
    C['M_WLS'] = int(C['M_WLS']) if 'M_WLS' in C else sum(1 for k in C['KIND'] if k not in ('Pg', 'Qg'))
    C['ZI_BUS'] = sorted({int(c) % C['NB'] for c in C['ZI']})       # sanal P/Q kanal indeksleri -> bara (V,P,Q blogu: kanal % NB)
    return C


def derived_channel_layout(C):
    """KIND dizisinden BAGIMSIZ turetilen (varlik, indeks): V/P/Q k. gecisi -> bara k; Pf/Qf k. gecisi -> dal k; Pg/Qg k. gecisi -> GEN_BUS[k] (telemetri sirasi)."""
    occ = {k: 0 for k in KINDS}; out = []
    for k in C['KIND']:
        n = occ[k]; occ[k] += 1
        if k in EDGE_KINDS: out.append(('edge', n))
        elif k in ('Pg', 'Qg'): out.append(('node', int(C['GEN_BUS'][n])))
        else: out.append(('node', n))
    return out


# ---------------------------------------------------------------- kanonik x_hat (S8 §2 madde 1 + G-A6)
def canonicalise(X, NB, REF):
    """X: (N, 2NB-1) durum vektorleri [theta (NB-1, ref cikarilmis) | V (NB)]. Doner (kanonik kopya, bayraklar: sign (V_ref<0 ya da herhangi V_k<0), wrap1 (ham theta'da 2pi kaymasi), wrap2 (isaret adimlarindan sonra sarma tetiklendi))."""
    X = np.array(X, float, copy=True); N = X.shape[0]
    oth = np.array([k for k in range(NB) if k != REF], np.int64)
    ti = np.array([k if k < REF else k - 1 for k in oth], np.int64); vi = NB - 1 + oth; ri = NB - 1 + REF
    raw_th = X[:, ti].copy()
    a = X[:, ri] < 0                                          # (a) V_ref < 0: butun fazorler -1 ile carpilir
    neg0 = X[:, vi] < 0
    sign = a | neg0.any(axis=1)
    th = X[:, ti]
    th = np.where(a[:, None], th + np.pi, th); X[:, ri] = np.where(a, -X[:, ri], X[:, ri])
    neg = X[:, vi] < 0                                        # (b) ref disi V_k < 0: (V_k, theta_k) -> (-V_k, theta_k + pi)
    th = np.where(neg, th + np.pi, th); X[:, vi] = np.where(neg, -X[:, vi], X[:, vi])
    wrap2 = (np.round(th / (2 * np.pi)) != 0).any(axis=1)
    X[:, ti] = th - 2 * np.pi * np.round(th / (2 * np.pi))    # S8 sarma islevi (t16_wrap ile ayni ifade), yalniz theta dilimi (NB-1)
    wrap1 = (np.round(raw_th / (2 * np.pi)) != 0).any(axis=1)
    return X, sign, wrap1, wrap2


def kind_counts(sign, wrap):
    """Degisen kayit sayisi turlere gore: yalniz 2pi, yalniz isaret (2pi ile birlikte olabilir degil; ikisi ayri tur), ikisi."""
    return dict(wrap_only=int((wrap & ~sign).sum()), sign_only=int((sign & ~wrap).sum()), both=int((sign & wrap).sum()))


def bits_mismatch(a, b):
    """Eleman bazinda bit duzeyi uyusmazlik maskesi (NaN konumlari ayni olmali; NaN yuklerine bakilmaz)."""
    a = np.asarray(a); b = np.asarray(b)
    if a.shape != b.shape: return np.ones(a.shape, bool)
    a = np.ascontiguousarray(a, dtype=np.float64) if a.dtype != np.float64 else np.ascontiguousarray(a)
    b = np.ascontiguousarray(b, dtype=np.float64) if b.dtype != np.float64 else np.ascontiguousarray(b)
    na, nb = np.isnan(a), np.isnan(b)
    return (na != nb) | (~na & ~nb & (a.view(np.uint64) != b.view(np.uint64)))


# ---------------------------------------------------------------- yardimcilar: sema / kanal haritasi cozumleme
def flatten_strings(o):
    """Bir JSON alt agacindaki ad listesi: liste elemanlari (str) ve sozluk anahtarlari + ic icelikler."""
    out = []
    if isinstance(o, str): out.append(o)
    elif isinstance(o, dict):
        for k, v in o.items():
            out.append(str(k)); out += flatten_strings(v)
    elif isinstance(o, (list, tuple)):
        for v in o: out += flatten_strings(v)
    return out


def forbid_names(o):
    """forbid listesi: duz liste ya da {kategori: [ad, ...]} (feature schema bicimi; kategori adlari alan degildir)."""
    if isinstance(o, dict) and o and all(isinstance(v, (list, tuple)) for v in o.values()):
        return {x for v in o.values() for x in flatten_strings(v)}
    return set(flatten_strings(o))


def allow_keys(schema):
    a = schema.get('allow')
    if a is None: return None
    s = set()
    def rec(o):
        if isinstance(o, str): s.add(o)
        elif isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, (list, tuple, dict)): rec(v)
                else: s.add(str(k))
        elif isinstance(o, (list, tuple)):
            for v in o: rec(v)
    rec(a); return s


NAME_KEYS = dict(x_node=('x_node', 'node_columns'), x_edge=('x_edge', 'edge_columns'))

def find_names(obj, entity):
    """Sema/kanal haritasinda x_node/x_edge sutun ad listesi: {'x_node'|'node_columns': [..] ya da [{'name':..}] ya da {'columns': [..]}} ya da {'columns': {'x_node': [..]}} (ozyinelemeli; sira = sutun indeksi)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in NAME_KEYS[entity]:
                if isinstance(v, list) and v and all(isinstance(x, str) for x in v): return list(v)
                if isinstance(v, list) and v and all(isinstance(x, dict) and 'name' in x for x in v): return [x['name'] for x in v]
                if isinstance(v, dict):
                    for ck in ('columns', 'cols', 'names'):
                        if isinstance(v.get(ck), list) and all(isinstance(x, str) for x in v[ck]): return list(v[ck])
        for v in obj.values():
            r = find_names(v, entity)
            if r is not None: return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_names(v, entity)
            if r is not None: return r
    return None


ALIAS = dict(entity=('entity', 'scope', 'target', 'where', 'type', 'on', 'level', 'owner', 'kind_of', 'kind'),
             index=('index', 'idx', 'node', 'edge', 'bus', 'line', 'i'),
             channel=('channel', 'ch', 'z_index', 'z_idx', 'channel_index', 'k'),
             z=('column', 'col', 'z_col', 'z_column', 'col_z', 'z', 'meas_col'),
             sigma=('sigma_col', 'sigma_column', 'col_sigma', 'sigma'),
             mask_avail=('mask_col', 'mask_column', 'mask_avail_col', 'mask_avail_column', 'col_mask', 'mask_avail', 'mask'),
             r_N=('r_N_col', 'rN_col', 'r_n_col', 'r_N_column', 'rN_column', 'col_rN', 'col_r_N', 'r_N', 'rN'))


def _get(e, names):
    for k in names:
        if k in e: return e[k]
    for sub in ('columns', 'cols'):
        if isinstance(e.get(sub), dict):
            for k in names:
                if k in e[sub]: return e[sub][k]
    return None


def find_col_meta(obj, key):
    """Sema ust duzeyinde key ('node_columns'/'edge_columns') = [{'name':..,'field':..}, ...] listesi (allow altindaki ad listelerini atlar)."""
    if isinstance(obj, dict):
        v = obj.get(key)
        if isinstance(v, list) and v and all(isinstance(x, dict) and 'name' in x for x in v): return v
        for k, w in obj.items():
            r = find_col_meta(w, key) if isinstance(w, (dict, list)) else None
            if r is not None: return r
    elif isinstance(obj, list):
        for w in obj:
            r = find_col_meta(w, key)
            if r is not None: return r
    return None


def find_static_names(obj, key):
    if isinstance(obj, dict):
        v = obj.get(key)
        if isinstance(v, list) and all(isinstance(x, str) for x in v): return set(v)
        for w in obj.values():
            r = find_static_names(w, key) if isinstance(w, (dict, list)) else None
            if r is not None: return r
    return None


def col_roles(names, meta, static):
    """Sutun adi listesine gore rol: 'mask' (field mask_avail ya da ad 'mask' ile baslar), 'static' (statik sutun listesinde), aksi 'value'. names yoksa None."""
    if names is None: return None
    fm = {m['name']: m.get('field') for m in (meta or [])}; out = []
    for n in names:
        if static and n in static: out.append('static')
        elif fm.get(n) == 'mask_avail' or (n not in fm and n.lower().startswith('mask')): out.append('mask')
        else: out.append('value')
    return out


def stated_kind_definition(schema):
    """graph_schema'da yazili 2pi-tur tanimi: yolunda kind/wrap/2pi/canon gecen bir metin 'raw|ham' (ya da 'regardless') iceriyorsa 'raw' (kinds);
    'after|sonra' ve 'sign|isaret' iceriyorsa 'after_sign' (kinds_alt); bulunamazsa None."""
    hits = []
    def rec(o, path):
        if isinstance(o, dict):
            for k, v in o.items(): rec(v, path + (str(k),))
        elif isinstance(o, list):
            for v in o: rec(v, path)
        elif isinstance(o, str) and len(o) > 15 and any(re.search(r'kind|wrap|2pi|canon', t, re.I) for t in path): hits.append(o.lower())
    rec(schema, ())
    for t in hits:
        if 'regardless' in t or re.search(r'\b(raw|ham)\b', t) or re.search(r'ba[gğ][iı]ms[iı]z', t): return 'raw'
    for t in hits:
        if re.search(r'after|sonra', t) and re.search(r'sign|isaret', t): return 'after_sign'
    return None


def parse_channel_map(cm, schema, C):
    """Doner (entries, xhat, names, errors). entries[ch] = dict(entity, index, cols={sig: int|None}). Cozulemeyen her sey errors'a yazilir."""
    errs = []
    names = {ent: (find_names(cm, ent) or find_names(schema, ent)) for ent in ('x_node', 'x_edge')}
    lst = None
    if isinstance(cm, list): lst = cm
    elif isinstance(cm, dict):
        for key in ('channels', 'z', 'map', 'channel_map', 'entries'):
            if key in cm and isinstance(cm[key], (list, dict)): lst = cm[key]; break
    if lst is None: return None, None, names, ['channel_map.json: kanal listesi bulunamadi (beklenen: liste ya da "channels" anahtari)']
    if isinstance(lst, dict):
        try: lst = [dict(v, channel=int(k)) for k, v in sorted(lst.items(), key=lambda kv: int(kv[0]))]
        except Exception: return None, None, names, ['channel_map.json: kanal sozlugunun anahtarlari tamsayi degil']
    entries = {}
    def resolve(v, ent, what, ch):
        if v is None: return None
        if isinstance(v, bool): errs.append(f'kanal {ch} {what}: bool sutun'); return None
        if isinstance(v, int): return None if v < 0 else v
        if isinstance(v, str):
            nm = names.get(ent)
            if nm and v in nm: return nm.index(v)
            errs.append(f'kanal {ch} {what}: sutun adi {v!r} cozulemedi ({ent} sutun listesi {"yok" if not nm else "icinde degil"})'); return None
        errs.append(f'kanal {ch} {what}: beklenmeyen sutun degeri {v!r}'); return None
    for pos, e in enumerate(lst):
        if not isinstance(e, dict): errs.append(f'giris {pos}: sozluk degil'); continue
        ch = _get(e, ALIAS['channel']); ch = pos if ch is None else ch
        if not isinstance(ch, int): errs.append(f'giris {pos}: kanal numarasi tamsayi degil'); continue
        ent = None
        for k in ALIAS['entity']:
            v = e.get(k)
            if isinstance(v, str) and v.lower() in ('node', 'edge', 'dugum', 'kenar'): ent = 'node' if v.lower() in ('node', 'dugum') else 'edge'; break
        idx = None
        for k in ALIAS['index']:
            if isinstance(e.get(k), int) and not isinstance(e.get(k), bool): idx = e[k]; break
        if ent is None or idx is None: errs.append(f'kanal {ch}: varlik/indeks cozulemedi'); continue
        cols = {}
        for s in SIGNALS:
            v = _get(e, ALIAS[s])
            cols[s] = resolve(v, 'x_node' if ent == 'node' else 'x_edge', s, ch)
            if s in ('z', 'sigma', 'mask_avail') and cols[s] is None: errs.append(f'kanal {ch}: {s} sutunu yok')
        if ch in entries: errs.append(f'kanal {ch} birden fazla kez tanimli')
        entries[ch] = dict(entity=ent, index=idx, cols=cols)
    xh = None
    for src in (cm, schema):
        if isinstance(src, dict):
            for key in ('x_hat', 'xhat', 'state'):
                if isinstance(src.get(key), dict): xh = src[key]; break
        if xh: break
    xcols = {}
    nn = names.get('x_node')
    def pick(spec_keys, cands, rx):
        if xh:
            for k in spec_keys:
                if k in xh: return resolve(xh[k], 'x_node', f'x_hat.{k}', -1)
        if nn:
            low = {n.lower(): i for i, n in enumerate(nn)}
            for c in cands:
                if c in low: return low[c]
            for n in nn:
                if re.search(rx, n.lower()): return nn.index(n)
        return None
    xcols['theta'] = pick(('theta', 'th', 'angle'), ('theta_hat', 'x_hat_theta', 'xhat_theta', 'theta_est', 'th_hat', 'theta'), r'hat.*(theta|th(?![a-z]))|(theta|th(?![a-z])).*hat')
    xcols['V'] = pick(('V', 'v', 'vm', 'mag'), ('v_hat', 'x_hat_v', 'xhat_v', 'v_est', 'vm_hat', 'v_mag_hat'), r'^(x_?hat_?v|v_?hat|vm_?hat)')
    if xcols['theta'] is None or xcols['V'] is None: errs.append('x_hat theta/V sutunlari cozulemedi (channel_map "x_hat": {"theta":..,"V":..} ya da sutun adi theta_hat/V_hat)')
    return entries, xcols, names, errs


# ---------------------------------------------------------------- kaynak dosya cozumleme (erisim gunlugu / manifest yollari)
class Resolver:
    def __init__(self, src_dirs, graph_dir):
        self.src = {}; self.graph_dir = os.path.abspath(graph_dir)
        for d in src_dirs:
            if d and os.path.isdir(d):
                for fn in os.listdir(d):
                    if os.path.isfile(os.path.join(d, fn)): self.src[f'{os.path.basename(os.path.abspath(d))}/{fn}'] = os.path.join(os.path.abspath(d), fn)
    def resolve(self, p):
        p = str(p).replace('\\', '/')
        if os.path.isabs(p) and os.path.isfile(p): return os.path.abspath(p)
        c = os.path.join(PROJ, p)
        if os.path.isfile(c) and not p.startswith('..'): return os.path.abspath(c)
        parts = [x for x in p.split('/') if x]
        if len(parts) >= 2 and '/'.join(parts[-2:]) in self.src: return self.src['/'.join(parts[-2:])]
        g = os.path.join(self.graph_dir, parts[-1]) if parts else None
        if g and os.path.isfile(g) and (len(parts) == 1 or parts[-2] == os.path.basename(self.graph_dir)): return g
        return None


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


# ---------------------------------------------------------------- denetim
RID = re.compile(r'^[a-z]+:g(\d+)_')

def npz_shape(path, key):
    """npz icindeki <key>.npy dizisinin sekli: yalniz npy basligi okunur, veri yuklenmez."""
    import zipfile
    with zipfile.ZipFile(path) as z, z.open(key + '.npy') as f:
        ver = np.lib.format.read_magic(f)
        hdr = np.lib.format.read_array_header_1_0(f) if ver == (1, 0) else np.lib.format.read_array_header_2_0(f)
    return tuple(hdr[0])


def parse_groups(s):
    out = set()
    for tok in s.split(','):
        tok = tok.strip()
        if not tok: continue
        if '-' in tok: a, b = tok.split('-'); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(tok))
    return out


def stage_of(tok):
    t = tok.lower()
    return t[-1] if t and t[-1] in 'ab' else None


def run_audit(graph_dir, system, sa_dir, sb_dir, groups=None, feature_schemas=None, synthetic=False, verbose=True):
    graph_dir = os.path.abspath(graph_dir); sa_dir = os.path.abspath(sa_dir); sb_dir = os.path.abspath(sb_dir)
    session = hashlib.sha256((str(time.time()) + graph_dir).encode()).hexdigest()[:8]
    LOG = AccessLog(session)
    R = dict(tool=VERSION, system=system, graph_dir=os.path.basename(graph_dir), t=time.strftime('%Y-%m-%d %H:%M:%S'), checks={}, warnings=[], assumptions_used={}, synthetic=bool(synthetic))
    CH = R['checks']
    R['code_sha256'] = sha_file(os.path.abspath(__file__))          # bu denetim kodunun SHA-256'si: kilit (audit_code_sha256) denetim kosusuna baglanir
    def check(name, ok, **kw): CH[name] = dict(pass_=bool(ok), **kw)
    def warn(msg): R['warnings'].append(msg)
    def fatal(name, why): check(name, False, why=why)
    P = lambda *a: os.path.join(graph_dir, *a)

    # ---- sabitler
    try:
        C = load_const(os.path.join(sa_dir, 'constants.json')); LOG.log(os.path.join(sa_dir, 'constants.json'), 'structural-check', rel=os.path.basename(sa_dir) + '/constants.json')
        Cb = jload(os.path.join(sb_dir, 'constants.json')); LOG.log(os.path.join(sb_dir, 'constants.json'), 'structural-check', rel=os.path.basename(sb_dir) + '/constants.json')
    except Exception as ex:
        fatal('constants', f'constants.json okunamadi: {ex!r}'); return finish(R, graph_dir, LOG, CH)
    NB, NL, REF, NCH, MW = C['NB'], C['NL'], C['REF'], C['NCH'], C['M_WLS']
    same = all(json.dumps(Cb.get(k), sort_keys=True) == json.dumps(jload(os.path.join(sa_dir, 'constants.json')).get(k), sort_keys=True) for k in ('NB', 'NL', 'REF', 'F', 'T', 'GHK', 'BHK', 'BH', 'TAP', 'PHI', 'KIND', 'LINE_IDX', 'GEN_BUS', 'SH_BUS', 'SH_G', 'SH_B', 'group_splits', 'ZI'))
    exp_dims = dict(ieee14=(14, 20, 0, 92), ieee39=(39, 46, 38, 229)).get(system)
    dims_ok = True if synthetic else (exp_dims == (NB, NL, REF, NCH))
    check('system_constants', same and dims_ok, sa_sb_constants_equal=bool(same), dims=dict(NB=NB, NL=NL, REF=REF, n_channels=NCH), expected_dims=None if synthetic else exp_dims,
          note='sentetik kip: boyut denetimi atlandi' if synthetic else '')
    layout = derived_channel_layout(C)

    # ---- sema dosyalari
    fs = feature_schemas or [os.path.join(PROJ, 'feature_schema_1.3.0.json'), os.path.join(PROJ, 'feature_schema_ieee39_1.3.0.json')]
    forbid_union = set()
    for fp in fs:
        try:
            S = jload(fp); LOG.log(fp, 'schema-read', rel=os.path.relpath(fp, PROJ) if fp.startswith(PROJ) else fp)
            forbid_union |= forbid_names(S['forbid'])
        except Exception as ex: fatal('schema', f'feature schema okunamadi {fp}: {ex!r}'); return finish(R, graph_dir, LOG, CH)
    try: GS = jload(P('graph_schema_1.0.json')); LOG.log(P('graph_schema_1.0.json'), 'audit-read')
    except Exception as ex: GS = {}; fatal('schema', f'graph_schema_1.0.json okunamadi: {ex!r}');
    try: CMJ = jload(P('channel_map.json')); LOG.log(P('channel_map.json'), 'audit-read')
    except Exception as ex: CMJ = None
    entries, xcols, names, cm_errs = (None, None, {}, ['channel_map.json okunamadi']) if CMJ is None else parse_channel_map(CMJ, GS, C)
    ELEM = dict(node=NB, edge=NL)

    # ---- kanal haritasi: yapisal + bagimsiz anlam denetimi
    cm_bad = list(cm_errs)
    if entries is not None:
        if sorted(entries) != list(range(NCH)): cm_bad.append(f'kanal kumesi 0..{NCH-1} degil (n={len(entries)})')
        slots = {}
        for ch in range(NCH):
            e = entries.get(ch)
            if e is None: continue
            if (e['entity'], e['index']) != layout[ch]: cm_bad.append(f'kanal {ch} ({C["KIND"][ch]}): harita {e["entity"]}[{e["index"]}] ≠ KIND/GEN_BUS turevi {layout[ch][0]}[{layout[ch][1]}]')
            if not (0 <= e['index'] < ELEM[e['entity']]): cm_bad.append(f'kanal {ch}: indeks aralik disi')
            if ch >= MW and e['cols'].get('r_N') is not None: cm_bad.append(f'kanal {ch}: telemetri kanali icin r_N sutunu tanimli (kaynak r_N yalniz WLS kanallarinda)')
            if ch < MW and e['cols'].get('r_N') is None: cm_bad.append(f'kanal {ch}: WLS kanali icin r_N sutunu yok')
            for s, col in e['cols'].items():
                if col is None: continue
                k = (e['entity'], e['index'], col)
                if k in slots: cm_bad.append(f'sutun cakismasi: {k} hem kanal {slots[k][0]}/{slots[k][1]} hem {ch}/{s}')
                slots[k] = (ch, s)
    check('channel_map', not cm_bad, n_problems=len(cm_bad), problems=cm_bad[:20], x_hat_columns=xcols,
          column_names_found=dict(x_node=names.get('x_node') is not None, x_edge=names.get('x_edge') is not None))

    # ---- kaynak ve graf dosya kumeleri
    def src_files(d):
        out = {}
        for fn in os.listdir(d):
            m = re.fullmatch(r'records_g(\d+)\.npz', fn)
            if m: out[int(m.group(1))] = os.path.join(d, fn)
        return out
    SRC = dict(a=src_files(sa_dir), b=src_files(sb_dir)); SRCDIR = dict(a=sa_dir, b=sb_dir)
    if groups is not None:
        for s in SRC: SRC[s] = {g: p for g, p in SRC[s].items() if g in groups}
    GF = {}
    extra_graph = []
    for fn in sorted(os.listdir(graph_dir)):
        m = re.fullmatch(r'graph_records_(.+)_g(\d+)\.npz', fn)
        if m:
            st, g = stage_of(m.group(1)), int(m.group(2))
            if st is None: extra_graph.append(fn); continue
            if groups is not None and g not in groups: continue
            GF[(st, g)] = P(fn)
    expected_keys = {(s, g) for s in SRC for g in SRC[s]}
    unexpected = sorted(f'{s}:g{g}' for (s, g) in GF if (s, g) not in expected_keys) + extra_graph
    R['assumptions_used']['graph_records_name'] = 'graph_records_<stage>_g<N>.npz; stage token a|sa|static_a... -> a, b|sb|static_b... -> b'

    # ---- toplayicilar
    cnt = dict(groups_expected=len(expected_keys), groups_missing=[], groups_unexpected=unexpected, rows_src_filtered=dict(), rows_graph=dict(),
               row_count_mismatch=[], order_mismatch=[], dup_ids=0, group_mismatch=[], split_mismatch=[], filter_excluded=dict())
    rt = {s: 0 for s in ('z', 'sigma', 'mask_avail', 'r_N', 'x_hat', 'J', 'iters', 'x_hat_ref_theta')}; rt_records = dict(fail_groups=[]); rt_examples = []
    cn = dict(nonfinite=0, v_negative_records=0, theta_out_of_range_records=0, kinds={}, kinds_alt={})
    tp = dict(bad_records=0, bad_topology_id=0, n_records=0, bad_groups=[])
    for sp in ('train', 'val', 'cal', 'test'): cn['kinds'].setdefault(sp, {}); cn['kinds_alt'].setdefault(sp, {})
    kc_by = {}                                                  # (stage, split) -> kind sayilari (her iki tanim)
    norm_vals = {k: [] for k in KINDS}                           # yalniz S-a TRAIN
    norm_rn = {k: [] for k in KINDS}; norm_xh = dict(theta=[], V=[])
    norm_groups = []
    seen = set(); key_viol = []; key_warn = []; col_leak = []; all_keys_seen = set()
    src_keys_seen = set(); rid_graph = {}; um = dict(bad_cells=0, bad_groups=[], n_groups=0, note='')
    GA = allow_keys(GS)
    ROLES = {}
    for ent_, nk_, mk_ in (('node', 'x_node', 'node_columns'), ('edge', 'x_edge', 'edge_columns')):
        st_ = find_static_names(GS, 'node_static_columns' if ent_ == 'node' else 'edge_static_columns')
        ROLES[ent_] = col_roles(names.get(nk_), find_col_meta(GS, mk_) or find_col_meta(CMJ, mk_), st_)
    slots_all = {(e_['entity'], e_['index'], c_) for e_ in (entries or {}).values() for c_ in e_['cols'].values() if c_ is not None}
    ZI = set(int(c) for c in C['ZI'])
    passes_by_split = {sp: dict(groups=0, groups_fail=0) for sp in ('train', 'val', 'cal', 'test')}

    for (st, g) in sorted(expected_keys):
        split = C['group_splits'].get(g)
        sp_path = SRC[st][g]
        def cfail(lst, msg):
            lst.append(msg if split not in RESTRICTED else f'{st}:g{g}')
        if split is None: cnt['split_mismatch'].append(f'{st}:g{g}: constants.json group_splits icinde yok'); continue
        # kaynak: tek acilis, rol structural-check (bolme ne olursa olsun)
        LOG.log(sp_path, 'structural-check', split=split, rel=os.path.basename(SRCDIR[st]) + '/' + os.path.basename(sp_path))
        D = np.load(sp_path, allow_pickle=False)
        src_keys_seen |= set(D.files)
        rid = np.array(D['record_id']).astype(str); n_src = len(rid)
        se = np.array(D['se_code']).astype(str)
        if st == 'a': sel = (se == 'ok')
        else: sel = (np.asarray(D['feasible']).astype(np.int64) == 1) & (se == 'ok')
        gsplit = np.unique(np.array(D['split']).astype(str))
        if len(gsplit) != 1 or gsplit[0] != split: cnt['split_mismatch'].append(f'{st}:g{g}: kaynak split {len(gsplit)} deger / constants {split}' if split not in RESTRICTED else f'{st}:g{g}')
        n_exp = int(sel.sum()); cnt['rows_src_filtered'][f'{st}:g{g}'] = n_exp if split not in RESTRICTED else None
        cnt['filter_excluded'][f'{st}:g{g}'] = int(n_src - n_exp) if split not in RESTRICTED else None
        gp = GF.get((st, g))
        passes_by_split[split]['groups'] += 1
        if gp is None:
            if n_exp == 0: warn(f'{st}:g{g}: filtreden gecen kayit yok ve graf dosyasi yok (kabul)'); continue
            cnt['groups_missing'].append(f'{st}:g{g}'); passes_by_split[split]['groups_fail'] += 1; continue
        LOG.log(gp, 'structural-check', split=split)
        G = np.load(gp, allow_pickle=False); gk = set(G.files); all_keys_seen |= gk
        rid_g = np.array(G['record_id']).astype(str) if 'record_id' in gk else None
        if rid_g is None: cnt['row_count_mismatch'].append(f'{st}:g{g}: record_id yok'); passes_by_split[split]['groups_fail'] += 1; continue
        cnt['rows_graph'][f'{st}:g{g}'] = int(len(rid_g)) if split not in RESTRICTED else None
        rid_graph[(st, g)] = rid_g
        grp_ok = True
        # --- tekillik, grup ve bolme (record_id'den)
        u, c = np.unique(rid_g, return_counts=True)
        if (c > 1).any(): cnt['dup_ids'] += int((c > 1).sum()); grp_ok = False
        for r_ in rid_g:
            if r_ in seen: cnt['dup_ids'] += 1; grp_ok = False
            seen.add(r_)
        pg = [RID.match(x) for x in rid_g]
        if any(m is None or int(m.group(1)) != g for m in pg): cfail(cnt['group_mismatch'], f'{st}:g{g}: graf record_id grup eki ≠ dosya grubu'); grp_ok = False
        # --- sayi ve sira
        if len(rid_g) != n_exp: cfail(cnt['row_count_mismatch'], f'{st}:g{g}: graf {len(rid_g)} ≠ kaynak(filtreli) {n_exp}' if split not in RESTRICTED else f'{st}:g{g}'); grp_ok = False; aligned = False
        elif not np.array_equal(rid_g, rid[sel]): cfail(cnt['order_mismatch'], f'{st}:g{g}: record_id listesi/sirasi farkli'); grp_ok = False; aligned = False
        else: aligned = True
        # --- graf dizi anahtarlari (sema denetimi icin)
        # --- yapisal graf okumasi
        ok_arrays = all(k in gk for k in ('x_node', 'x_edge', 'edge_active', 'J', 'iters'))
        if not ok_arrays: cfail(cnt['row_count_mismatch'], f'{st}:g{g}: x_node/x_edge/edge_active/J/iters anahtarlarindan biri yok'); passes_by_split[split]['groups_fail'] += 1; continue
        XN, XE = np.asarray(G['x_node']), np.asarray(G['x_edge']); N = len(rid_g)
        if XN.ndim != 3 or XE.ndim != 3 or XN.shape[:2] != (N, NB) or XE.shape[:2] != (N, NL):
            cfail(cnt['row_count_mismatch'], f'{st}:g{g}: x_node/x_edge sekli beklenen (N,NB,k)/(N,NL,k) degil: {XN.shape} {XE.shape}'); passes_by_split[split]['groups_fail'] += 1; continue
        X = dict(node=XN, edge=XE)
        # --- B2: haritalanmamis hucreler (channel_map ve x_hat sutunlari disindaki tum x_node/x_edge hucreleri): deger sutunlarinda NaN, maske sutunlarinda 0 olmali
        if entries is not None and not cm_bad:
            um['n_groups'] += 1; nbad = 0
            for ent_, arr_ in (('node', XN), ('edge', XE)):
                arr_ = np.asarray(arr_, np.float64); E_, K_ = arr_.shape[1], arr_.shape[2]
                U = np.ones((E_, K_), bool)
                for (e2, i2, c2) in slots_all:
                    if e2 == ent_ and c2 < K_: U[i2, c2] = False
                if ent_ == 'node' and xcols:
                    for xc_ in (xcols['theta'], xcols['V']):
                        if xc_ is not None and xc_ < K_: U[:, xc_] = False
                roles = ROLES.get(ent_)
                for j in range(K_):
                    role = (roles[j] if j < len(roles) else 'value') if roles is not None else 'unknown'
                    if role == 'static' or not U[:, j].any(): continue
                    col_ = arr_[:, :, j]; Uj = U[:, j][None, :]
                    if role == 'value': bad_ = Uj & ~np.isnan(col_)
                    elif role == 'mask': bad_ = Uj & (col_ != 0)
                    else: bad_ = Uj & ~(np.isnan(col_) | (col_ == 0))
                    nbad += int(bad_.sum())
            um['bad_cells'] += nbad
            if nbad: um['bad_groups'].append(f'{st}:g{g}'); grp_ok = False
        else: um['note'] = 'channel_map gecersiz: haritalanmamis hucre denetimi yapilamadi'
        # --- x_hat (graf): sutunlari cikar
        xg = None
        if xcols and xcols['theta'] is not None and xcols['V'] is not None and xcols['theta'] < XN.shape[2] and xcols['V'] < XN.shape[2]:
            th_g = XN[:, :, xcols['theta']]; V_g = XN[:, :, xcols['V']]
            oth = [k for k in range(NB) if k != REF]
            xg = np.concatenate([th_g[:, oth].astype(np.float64), V_g.astype(np.float64)], axis=1)
            if (th_g[:, REF] != 0).any(): rt['x_hat_ref_theta'] += int((th_g[:, REF] != 0).sum()); grp_ok = False
            # kanonik bicim (G-T7): graf kayitlarinin KENDISINDE; kaynaktan bagimsiz
            fin = np.isfinite(xg).all(axis=1); cn['nonfinite'] += int((~fin).sum())
            thg_nr = xg[:, :NB - 1]; Vg_ = xg[:, NB - 1:]
            vneg = (Vg_ < 0).any(axis=1); tbad = (np.abs(thg_nr) > np.pi).any(axis=1)
            cn['v_negative_records'] += int(vneg.sum()); cn['theta_out_of_range_records'] += int(tbad.sum())
            if vneg.any() or tbad.any() or (~fin).any(): grp_ok = False
        else: cn['nonfinite'] += N; grp_ok = False
        # --- edge_active ve topoloji (kaynak topology_id ile)
        EA = np.asarray(G['edge_active'])
        if EA.shape != (N, NL): tp['bad_records'] += N; tp['bad_groups'].append(f'{st}:g{g}'); grp_ok = False
        elif aligned:
            tid = np.array(D['topology_id']).astype(str)[sel]
            expEA = np.ones((N, NL), np.int64); bad_id = 0
            for i, t in enumerate(tid):
                if t == 'base': continue
                m = re.fullmatch(r'n1:(.+)', t)
                if m and m.group(1) in C['LINE_IDX']: expEA[i, C['LINE_IDX'].index(m.group(1))] = 0
                else: bad_id += 1; expEA[i, :] = -1
            tp['bad_topology_id'] += bad_id; tp['n_records'] += N
            badrec = ((EA.astype(np.int64) != expEA).any(axis=1)) | (~np.isin(EA, (0, 1)).all(axis=1))
            if badrec.any() or bad_id: tp['bad_records'] += int(badrec.sum()); tp['bad_groups'].append(f'{st}:g{g}'); grp_ok = False
        # --- kaynak turevleri (kanal haritasindan ve graf hizalamasindan bagimsiz): kanonik x_hat, tur sayilari, normalizasyon girdisi
        if True:
            src_z = np.asarray(D['z'], np.float64)[sel]
            Xs_raw = np.asarray(D['x_hat'], np.float64)[sel]
            Xc, sgn, w1, w2 = canonicalise(Xs_raw, NB, REF)
            for key_, w in (('kinds', w1), ('kinds_alt', w2)):
                kc = kind_counts(sgn, w); tot = kc_by.setdefault((st, split, key_), dict(wrap_only=0, sign_only=0, both=0))
                for k in tot: tot[k] += kc[k]
            if st == 'a' and split == 'train':
                LOG.log(sp_path, 'stat', split=split, rel=os.path.basename(SRCDIR[st]) + '/' + os.path.basename(sp_path))
                norm_groups.append(g)
                mk = np.asarray(D['mask_avail']).astype(bool)[sel]
                for kname in KINDS:
                    chs = [c_ for c_ in range(NCH) if C['KIND'][c_] == kname and c_ not in ZI]
                    if not chs: continue
                    zz = src_z[:, chs]; mm = mk[:, chs] & np.isfinite(zz)
                    norm_vals[kname].append(zz[mm])
                    chr_ = [c_ for c_ in chs if c_ < MW]
                    if chr_:
                        rv = np.asarray(D['r_N'], np.float64)[sel][:, chr_]; mr = mk[:, chr_] & np.isfinite(rv); norm_rn[kname].append(rv[mr])
                fin_ = np.isfinite(Xc).all(axis=1)
                norm_xh['theta'].append(Xc[fin_][:, :NB - 1].ravel()); norm_xh['V'].append(Xc[fin_][:, NB - 1:].ravel())
        # --- bire bir geri donusum (G-T1)
        if aligned and entries is not None and not cm_bad:
            Zf = {k_: np.full((N, n_), np.nan) for k_, n_ in (('z', NCH), ('sigma', NCH), ('mask_avail', NCH), ('r_N', MW))}
            colerr = False
            for ch in range(NCH):
                e = entries[ch]; arr = X[e['entity']]
                for s in SIGNALS:
                    col = e['cols'][s]
                    if col is None: continue
                    if col >= arr.shape[2]: colerr = True; continue
                    Zf[s][:, ch] = arr[:, e['index'], col]
            if colerr: rt['z'] += N; grp_ok = False
            else:
                src_s = np.asarray(D['sigma'], np.float64)[sel]; src_m = np.asarray(D['mask_avail']).astype(np.float64)[sel]
                src_r = np.asarray(D['r_N'], np.float64)[sel]
                dz = bits_mismatch(Zf['z'], src_z); dsg = bits_mismatch(Zf['sigma'], src_s); dr = bits_mismatch(Zf['r_N'], src_r)
                dm = ~(Zf['mask_avail'] == src_m)                  # maske sayisal esitlik (bool/float 0-1)
                for s, d_ in (('z', dz), ('sigma', dsg), ('mask_avail', dm), ('r_N', dr)):
                    nb_ = int(d_.sum()); rt[s] += nb_
                    if nb_ and split not in RESTRICTED and len(rt_examples) < 6:
                        i, j = map(int, np.argwhere(d_)[0]); rt_examples.append(f'{st}:g{g} {s} kayit {rid_g[i]} kanal {j}')
                    if nb_: grp_ok = False
                Jg = np.asarray(G['J']); ig = np.asarray(G['iters'])
                dJ = bits_mismatch(Jg.reshape(-1), np.asarray(D['J'], np.float64)[sel]) if Jg.shape == (N,) else np.ones(N, bool)
                di = ~(ig.astype(np.int64) == np.asarray(D['iters']).astype(np.int64)[sel]) if ig.shape == (N,) else np.ones(N, bool)
                rt['J'] += int(dJ.sum()); rt['iters'] += int(di.sum())
                if dJ.any() or di.any(): grp_ok = False
                # x_hat: kaynak x_hat'in KENDI kanonik bicimi ile bit duzeyinde esitlik
                if xg is not None:
                    dx = bits_mismatch(xg, Xc); nbx = int(dx.any(axis=1).sum()); rt['x_hat'] += nbx
                    if nbx:
                        grp_ok = False
                        if split not in RESTRICTED and len(rt_examples) < 6: rt_examples.append(f'{st}:g{g} x_hat kayit {rid_g[int(np.argwhere(dx.any(axis=1))[0][0])]}')
        elif aligned: grp_ok = False
        if not grp_ok: passes_by_split[split]['groups_fail'] += 1
    # ---------------- kontrol B2: haritalanmamis hucreler
    um_ok = (um['n_groups'] > 0 or not expected_keys) and um['bad_cells'] == 0
    check('unmapped_cells', um_ok, n_bad_cells=um['bad_cells'], bad_groups=um['bad_groups'][:20], n_groups_checked=um['n_groups'],
          note=um['note'] or 'deger sutunlari NaN, maske sutunlari 0 (rol: sema node_columns/edge_columns metadata; metadata yoksa ad "mask" ile baslar; statik sutunlar haric); sutun listesi hic yoksa NaN ya da 0 kabul')
    # ---------------- kontrol B3: features_primary ile satir kumesi esitligi (G-A4), uretim olceginde (--groups yoksa)
    fp_bad = []; fp_info = {}; fp_keys = set()
    for st in ('a', 'b'):
        fpath = os.path.join(SRCDIR[st], 'features_primary.npz')
        if not os.path.isfile(fpath):
            if not synthetic: fp_bad.append(f'{st}: features_primary.npz yok (fail closed)')
            else: fp_info[st] = dict(skipped='sentetik kip: dosya yok')
            continue
        LOG.log(fpath, 'structural-check', split='mixed', rel=os.path.basename(SRCDIR[st]) + '/features_primary.npz')
        Fz = np.load(fpath, allow_pickle=False); fp_keys |= set(Fz.files)
        if groups is not None: fp_info[st] = dict(skipped='--groups ile kismi kosu: satir esitligi atlandi (not)'); continue
        gids = sorted(g for (s_, g) in rid_graph if s_ == st)
        n_graph = int(sum(len(rid_graph[(st, g)]) for g in gids))
        if 'record_id' in Fz.files:
            frid = np.asarray(Fz['record_id']).astype(str); n_fp = int(len(frid))
            cat = np.concatenate([rid_graph[(st, g)] for g in gids]) if gids else np.array([], dtype=str)
            order_ok = bool(n_fp == n_graph and np.array_equal(frid, cat))
        elif system == 'ieee39' and not synthetic: fp_bad.append(f'{st}: features_primary.npz record_id yok (IEEE39 icin zorunlu, fail closed)'); continue
        elif 'J' in Fz.files: n_fp = int(npz_shape(fpath, 'J')[0]); order_ok = None
        else: fp_bad.append(f'{st}: features_primary.npz icinde record_id ya da J sutunu yok (fail closed)'); continue
        fp_info[st] = dict(n_graph=n_graph, n_features_primary=n_fp, count_equal=bool(n_graph == n_fp), record_id_order_equal=order_ok)
        if n_graph != n_fp: fp_bad.append(f'{st}: graf satir toplami {n_graph} ≠ features_primary {n_fp}')
        if order_ok is False and n_graph == n_fp: fp_bad.append(f'{st}: record_id sirasi features_primary ile ayni degil')
    src_keys_seen |= fp_keys
    check('features_primary_rows', not fp_bad, problems=fp_bad[:10], per_stage=fp_info, note='G-A4: graf satir sayisi = kaynak features_primary satir sayisi (IEEE39: ayrica ordered record_id listesi); --groups ile atlanir')
    # ---------------- kontrol 1: sayilar / tamlik
    cnt['dup_ids'] = int(cnt['dup_ids'])
    ok1 = not (cnt['groups_missing'] or cnt['groups_unexpected'] or cnt['row_count_mismatch'] or cnt['order_mismatch'] or cnt['dup_ids'] or cnt['group_mismatch'] or cnt['split_mismatch'])
    check('counts_completeness', ok1, **{k: (v if not isinstance(v, (list, dict)) else (v if k.startswith('rows') or k == 'filter_excluded' else v[:20])) for k, v in cnt.items()},
          note='test/cal bolmeleri icin satir sayilari yazilmaz; yalniz gecti/kaldi ve ilgili grup adi')
    # ---------------- kontrol 2: geri donusum
    ok2 = entries is not None and not cm_bad and all(v == 0 for v in rt.values()) and not cm_bad
    check('round_trip', ok2, mismatch_counts=rt, examples=rt_examples, note='z, sigma, mask_avail, r_N, J, iters kaynakla bit-ozdes (NaN konumlari dahil); x_hat kendi kanonik bicimimle; test/cal icin yalniz sayilar')
    # ---------------- kontrol 3: kanonik bicim + report.json sayimlari
    okc = cn['nonfinite'] == 0 and cn['v_negative_records'] == 0 and cn['theta_out_of_range_records'] == 0
    check('canonical_form', okc, **{k: v for k, v in cn.items() if k not in ('kinds', 'kinds_alt')}, note='V>=0, ref disi theta in [-pi,pi], x_hat sonlu; sayilar kayit sayisidir')
    # report.json kanonikleme tur sayimlari
    rep_ok, rep_info = False, {}
    try:
        REP = jload(P('report.json')); LOG.log(P('report.json'), 'audit-read')
        leaves = []
        def walk(o, path):
            if isinstance(o, dict):
                for k, v in o.items(): walk(v, path + (str(k),))
            elif isinstance(o, (int, float)) and not isinstance(o, bool): leaves.append((path, int(o)))
        alln = []
        def walk_all(o, path):
            if isinstance(o, dict):
                for k, v in o.items(): walk_all(v, path + (str(k),))
            elif isinstance(o, (int, float)) and not isinstance(o, bool): alln.append((path, int(o)))
        walk_all(REP, ())
        # yalniz yolunda canon/kanon/G-A6/G-T7 anahtari gecen yapraklar (ornek: stages.a.splits.train.canon.wrap_only)
        leaves = [(pt, n) for pt, n in alln if any(re.search(r'canon|kanon|g[-_]?a6|g[-_]?t7', t, re.I) for t in pt)]
        def kind_tok(tok):
            t = tok.lower()
            if 'both' in t or 'ikisi' in t or (('sign' in t or 'isaret' in t) and ('wrap' in t or '2pi' in t)): return 'both'
            if 'sign' in t or 'isaret' in t: return 'sign_only'
            if 'wrap' in t or '2pi' in t: return 'wrap_only'
            return None
        def split_tok(tok): return tok.lower() if tok.lower() in ('train', 'val', 'cal', 'test') else None
        rleaf = {}
        for path, n in leaves:
            ks = [kind_tok(t) for t in path if kind_tok(t)]; sps = [split_tok(t) for t in path if split_tok(t)]
            stt = [stage_of(t) for t in path if re.fullmatch(r'(a|b|sa|sb|s-a|s-b|static_a|static_b)', t.lower())]
            if ks and sps: rleaf[(stt[0] if stt else None, sps[0], ks[0])] = rleaf.get((stt[0] if stt else None, sps[0], ks[0]), 0) + n
        if not rleaf: rep_info = dict(why='report.json icinde kanonikleme tur sayimlari bulunamadi (beklenen: "canonicalisation": {split: {wrap_only, sign_only, both}})')
        else:
            stage_aware = any(k[0] is not None for k in rleaf)
            def mine(key_):
                m = {}
                for (s_, sp_, kk), tot in kc_by.items():
                    if kk != key_: continue
                    for kind_, n in tot.items(): m[(s_ if stage_aware else None, sp_, kind_)] = m.get((s_ if stage_aware else None, sp_, kind_), 0) + n
                return m
            rep_split_seen = {k[1] for k in rleaf}
            res = {}
            for key_ in ('kinds', 'kinds_alt'):
                mm = mine(key_); bad = []
                for k in set(mm) | set(rleaf):
                    if k[1] not in rep_split_seen: continue
                    if mm.get(k, 0) != rleaf.get(k, 0): bad.append(k)
                res[key_] = bad
            stated = stated_kind_definition(GS)
            if stated == 'raw': use = 'kinds'
            elif stated == 'after_sign': use = 'kinds_alt'
            else: use = 'kinds' if not res['kinds'] else ('kinds_alt' if not res['kinds_alt'] else 'kinds')
            bad = res[use]
            rep_ok = not bad
            # test/cal icin sayilar yazilmaz
            rep_info = dict(definition_stated_in_schema=stated, definition_used=('ham theta 2pi kaymasi' if use == 'kinds' else 'isaret adimindan sonra sarma tetiklendi') if rep_ok else 'ikisi de uyusmadi',
                            n_cells_compared=len([k for k in set(rleaf)]), n_cells_mismatch=len(bad),
                            mismatch_cells=[{**dict(stage=k[0], split=k[1], kind=k[2]), **({} if k[1] in RESTRICTED else dict(audit=mine(use).get(k, 0), report=rleaf.get(k, 0)))} for k in bad][:12])
            rep_info['audit_counts_nonrestricted'] = {f'{k[0] or "*"}:{k[1]}:{k[2]}': v for k, v in sorted(mine(use).items(), key=lambda kv: str(kv[0])) if k[1] not in RESTRICTED}
    except Exception as ex: rep_info = dict(why=f'report.json okunamadi/cozulemedi: {ex!r}')
    check('canonical_report_counts', rep_ok, **rep_info)
    # ---------------- kontrol 4: topoloji + graf_static
    check('topology', tp['bad_records'] == 0 and tp['bad_topology_id'] == 0 and tp['n_records'] > 0 or (tp['n_records'] == 0 and not expected_keys), bad_records=tp['bad_records'], bad_topology_id=tp['bad_topology_id'], n_records=tp['n_records'], bad_groups=tp['bad_groups'][:20])
    gs_bad = []; gs_notes = []
    try:
        ST = np.load(P('graph_static.npz'), allow_pickle=False); LOG.log(P('graph_static.npz'), 'audit-read'); sk = set(ST.files); all_keys_seen_static = set(sk)
        ei = np.asarray(ST['edge_index']) if 'edge_index' in sk else None
        if ei is None or ei.shape != (2, NL) or not (np.array_equal(ei[0], C['F']) and np.array_equal(ei[1], C['T'])): gs_bad.append('edge_index != [F;T] (2 x NL, yonlu F->T)')
        if 'line_idx' not in sk or [str(x) for x in ST['line_idx']] != C['LINE_IDX']: gs_bad.append('line_idx != LINE_IDX')
        def cols_of(dim):
            pool = []
            for k in sk:
                a = np.asarray(ST[k])
                if a.dtype.kind not in 'fiub': continue
                if a.ndim == 1 and a.shape[0] == dim: pool.append((k, 0, a))
                elif a.ndim == 2 and a.shape[0] == dim: pool += [(k, j, a[:, j]) for j in range(a.shape[1])]
            return pool
        def eq(a, exp):
            a = np.asarray(a); e = exp.astype(a.dtype) if a.dtype.kind == 'f' else exp
            return a.dtype.kind in 'fiub' and a.shape == exp.shape and np.array_equal(a.astype(np.float64), e.astype(np.float64))
        epool = cols_of(NL); EXP_E = dict(GHK=C['GHK'], BHK=C['BHK'], BH=C['BH'], TAP=C['TAP'], PHI=C['PHI'])
        planorder = [k for k in epool if k[0] not in ('edge_index',)]
        # plan sirasi: bir (NL,>=5) dizisinde ilk 5 sutun
        plan_ok = False
        for k in sk:
            a = np.asarray(ST[k])
            if a.ndim == 2 and a.shape[0] == NL and a.shape[1] >= 5 and a.dtype.kind == 'f':
                if all(eq(a[:, j], EXP_E[n]) for j, n in enumerate(('GHK', 'BHK', 'BH', 'TAP', 'PHI'))): plan_ok = True; gs_notes.append(f'kenar ozellikleri {k}[:, :5] plan sirasinda [GHK,BHK,BH,TAP,PHI]'); break
        if not plan_ok:
            for n, v in EXP_E.items():
                m = [f'{k}[{j}]' for (k, j, a) in epool if k != 'edge_index' and eq(a, v)]
                if not m: gs_bad.append(f'kenar parametresi {n} graph_static icinde yok / farkli')
                else: gs_notes.append(f'{n} -> {m[0]} (plan sirasindan farkli)')
        npool = cols_of(NB)
        shg = np.zeros(NB); shb = np.zeros(NB); np.add.at(shg, C['SH_BUS'], C['SH_G']); np.add.at(shb, C['SH_BUS'], C['SH_B'])
        for n, v in (('SH_G', shg), ('SH_B', shb)):
            if not any(eq(a, v) for (k, j, a) in npool): gs_bad.append(f'sont {n} (dugum duzeyi) graph_static icinde yok / farkli')
        def flag(idx): v = np.zeros(NB); v[list(idx)] = 1.0; return v
        flags = dict(slack=[flag([REF])], load=[flag(C['PQ_BUS'])], generator=[flag(C['GEN_BUS']), flag(C['PV_BUS'])], zi=[flag(C['ZI_BUS'])])
        for fn_, vs in flags.items():
            if not any(eq(a, v) for (k, j, a) in npool for v in vs): gs_bad.append(f'rol bayragi {fn_} graph_static icinde yok / beklenen kumeden farkli')
        for k in sk:
            if k in LEAK_NAMES: gs_bad.append(f'graph_static yasak anahtar {k}')
    except Exception as ex: gs_bad.append(f'graph_static.npz okunamadi: {ex!r}'); all_keys_seen_static = set()
    check('graph_static', not gs_bad, problems=gs_bad, notes=gs_notes)
    # ---------------- kontrol 5: sema
    sch_bad = []; sch_warn = []
    gforbid = forbid_names(GS.get('forbid', [])) if GS else set()
    if GA is None: sch_bad.append('graph_schema_1.0.json "allow" yok')
    if not GS.get('forbid'): sch_bad.append('graph_schema_1.0.json "forbid" yok')
    miss = sorted(forbid_union - gforbid)
    if miss: sch_bad.append(f'graph forbid listesi iki feature schema forbid birlesiminden eksik: {miss[:10]}{"..." if len(miss) > 10 else ""} (n={len(miss)})')
    must = {'z_clean', 'h_true', 'x_true', 'a', 'c', 'x_target', 'mask_true', 'mask_access', 'c_A', 'dos', 'attack_family', 'target_buses', 'changed_buses', 'feasible', 'stealth_pass', 'stealth_pass_cal', 'split'}
    mu = sorted(must - gforbid)
    if mu: sch_bad.append(f'graph forbid listesinde plan §2 zorunlu adlari eksik: {mu}')
    if GA is not None:
        ov = sorted((GA & forbid_union) - {'record_id'})
        if ov: sch_bad.append(f'allow listesi yasak liste ile kesisiyor: {ov}')
    keys_all = set(all_keys_seen) | set(all_keys_seen_static)
    for k in sorted(keys_all):
        if k == 'record_id': continue
        if k in forbid_union or k in LEAK_NAMES: sch_bad.append(f'yasak alan dizisi: {k}')
        elif k in NOT_CARRIED: sch_bad.append(f'plan gerekce: tasinmayan alan: {k}')
        elif GA is not None and k not in GA: sch_bad.append(f'dizi anahtari allow listesinde degil: {k}')
        elif k not in PLAN_RECORD_KEYS and k in all_keys_seen: sch_warn.append(f'graf kayit dizisi planin sayma listesi disinda (allow listesinde): {k}')
    for n_ in sorted(set(names.get('x_node') or []) | set(names.get('x_edge') or [])):
        if n_ in LEAK_NAMES: sch_bad.append(f'sutun adi yasak: {n_}')
    # tamlik (B1): kaynak kaydin (ve features_primary'nin) saklanan her alani, tasinan alanlar disinda, graf FORBID listesinde olmali (topology_id, r, se_code, kappa_id, channel_meta dahil)
    tam = sorted(f for f in src_keys_seen if f not in CARRIED_SOURCE and f not in gforbid)
    if tam: sch_bad.append(f'tamlik kurali: kaynak alani graf forbid listesinde yok: {tam}')
    check('schema', not sch_bad, problems=sch_bad[:30], warnings=sch_warn, n_keys_checked=len(keys_all), keys_seen=sorted(keys_all))
    # ---------------- kontrol 6: normalizasyon
    nb = []; ninfo = {}
    try:
        NJ = jload(P('norm_train.json')); LOG.log(P('norm_train.json'), 'audit-read')
        def stats(arrs):
            if not arrs: return None
            v = np.concatenate(arrs)
            if v.size == 0: return None
            return dict(mean=float(np.mean(v)), std0=float(np.std(v)), std1=float(np.std(v, ddof=1)) if v.size > 1 else float('nan'), n=int(v.size), min=float(v.min()), max=float(v.max()))
        comp = {k: stats(norm_vals[k]) for k in KINDS}; comp = {k: v for k, v in comp.items() if v is not None}
        # norm_train.json kanal-turu sozlugu: 'z' alt agaci varsa o; yoksa >=5 tur anahtari iceren ilk sozluk
        def find_kinds(o):
            if isinstance(o, dict):
                if sum(1 for k in KINDS if k in o) >= 5 and all(isinstance(o[k], (dict, list)) for k in KINDS if k in o): return o
                for v in o.values():
                    r = find_kinds(v)
                    if r is not None: return r
            return None
        KD = find_kinds(NJ['z']) if isinstance(NJ.get('z'), dict) else find_kinds(NJ)
        def get(d, names_):
            if isinstance(d, list): return None
            for k in names_:
                if k in d: return d[k]
            return None
        def close(a, b): return a is not None and np.isfinite(a) and abs(float(a) - b) <= 1e-12 * max(1.0, abs(b))
        def cmp_one(label, d, c):
            if isinstance(d, list): d = dict(mean=d[0], std=d[1])
            mean_ = get(d, ('mean', 'mu', 'avg')); std_ = get(d, ('std', 'sd', 'scale', 'stdev')); nn_ = get(d, ('n', 'count', 'n_values'))
            if mean_ is None or std_ is None: nb.append(f'{label}: mean/std yok'); return
            if not close(mean_, c['mean']): nb.append(f'{label}: mean {mean_} ≠ {c["mean"]}')
            if not (close(std_, c['std0']) or close(std_, c['std1'])): nb.append(f'{label}: std {std_} ≠ {c["std0"]} (ddof0) / {c["std1"]} (ddof1)')
            if nn_ is not None and int(nn_) != c['n']: nb.append(f'{label}: n {nn_} ≠ {c["n"]}')
            mn_ = get(d, ('min',)); mx_ = get(d, ('max',))
            if mn_ is not None and not close(mn_, c['min']): nb.append(f'{label}: min uyusmuyor')
            if mx_ is not None and not close(mx_, c['max']): nb.append(f'{label}: max uyusmuyor')
        if KD is None: nb.append('norm_train.json: kanal turu (V,P,Q,Pf,Qf,Pg,Qg) sozlugu bulunamadi')
        else:
            for kname in KINDS:
                if kname not in comp: continue
                d = KD.get(kname)
                if d is None: nb.append(f'{kname}: norm_train.json icinde yok'); continue
                cmp_one(f'z/{kname}', d, comp[kname])
            # ek bloklar (plan G-A3 yalniz kanal turu basina istatistik ister; r_N ve kanonik x_hat blogu varsa ayni yontemle yeniden hesaplanip karsilastirilir)
            if isinstance(NJ.get('r_N'), dict):
                KR = find_kinds(NJ['r_N']) or NJ['r_N']
                for kname in KINDS:
                    c = stats(norm_rn[kname])
                    if c is None: continue
                    if kname not in KR: nb.append(f'r_N/{kname}: norm_train.json icinde yok')
                    else: cmp_one(f'r_N/{kname}', KR[kname], c)
            xh_ = NJ.get('x_hat_canonical')
            if isinstance(xh_, dict):
                for nm in ('theta', 'V'):
                    c = stats(norm_xh[nm])
                    if c is None: continue
                    if nm not in xh_: nb.append(f'x_hat_canonical/{nm}: yok')
                    else: cmp_one(f'x_hat_canonical/{nm}', xh_[nm], c)
            extra_kinds = [k for k in KD if k in KINDS and k not in comp]
            if extra_kinds: nb.append(f'norm_train.json icinde kaynakta hesaplanamayan turler: {extra_kinds}')
            tg = None
            for k in ('train_groups', 'groups', 'source_groups'):
                if isinstance(NJ.get(k), list): tg = sorted(int(x) for x in NJ[k]); break
            if tg is not None and tg != sorted(set(norm_groups)): nb.append(f'norm_train.json grup listesi S-a train gruplariyla ayni degil (norm {len(tg)} / kaynak {len(set(norm_groups))})')
            zex = None; zflag = None; zbus = None
            for k in ('zi_channels_excluded', 'zi_excluded', 'zi_channels', 'zi'):
                v_ = NJ.get(k)
                if isinstance(v_, list): zex = sorted(int(x) for x in v_); break
                if isinstance(v_, dict):
                    zex = sorted(int(x) for x in v_.get('channels', [])) if isinstance(v_.get('channels'), list) else None
                    zflag = v_.get('excluded_from_scaling'); zbus = v_.get('buses'); break
            if zex is None: nb.append('norm_train.json: ZI kanal bayragi/listesi yok (zi_channels_excluded | zi_channels{channels,...})')
            elif zex != sorted(ZI): nb.append('norm_train.json ZI kanal listesi constants ZI ile ayni degil')
            if zflag is not None and zflag is not True: nb.append('norm_train.json zi_channels.excluded_from_scaling true degil')
            if isinstance(zbus, list) and sorted(int(x) for x in zbus) != sorted(C['ZI_BUS']): nb.append('norm_train.json ZI bara listesi ZI kanallarindan turetilenle ayni degil')
            for kname in KINDS:
                if kname in KD and isinstance(KD[kname], dict) and any(x in KD[kname] for x in ('zi', 'ZI')) : pass
        ninfo = dict(train_groups_used=len(set(norm_groups)), kinds_recomputed=sorted(comp), source='S-a train, mask_avail==1 ve sonlu, ZI kanallari haric', ddof_accepted='0 veya 1', rel_tol=1e-12)
        if not norm_groups: nb.append('S-a train grubu bulunamadi (normalizasyon yeniden hesaplanamadi)')
    except Exception as ex: nb.append(f'norm_train.json okunamadi/cozulemedi: {ex!r}')
    check('normalisation', not nb, problems=nb[:20], **ninfo)
    # ---------------- kontrol 7: erisim gunlugu + kaynak SHA'lari
    rsv = Resolver([sa_dir, sb_dir], graph_dir); ac_bad = []; ac_warn = []; n_entries = 0
    test_groups = {g for g, s_ in C['group_splits'].items() if s_ == 'test'}
    seen_src = {}                                       # kaynak kayit dosyasi -> roller
    try:
        with open(P('access_log.jsonl'), encoding='utf-8') as f: ents = [json.loads(l) for l in f if l.strip()]
        LOG.log(P('access_log.jsonl'), 'audit-read')
    except Exception as ex: ents = []; ac_bad.append(f'access_log.jsonl okunamadi: {ex!r}')
    for e in ents:
        n_entries += 1
        p_, role, sha_ = str(e.get('path', '')), str(e.get('role', '')), e.get('sha256')
        rp = rsv.resolve(p_)
        if rp is None: ac_bad.append(f'yol cozulemedi (SHA dogrulanamaz): {p_}'); continue
        if not (isinstance(sha_, str) and sha_ == sha_file(rp)): ac_bad.append(f'SHA uyusmuyor: {p_}')
        m = re.fullmatch(r'records_g(\d+)\.npz', os.path.basename(rp))
        if m and os.path.dirname(rp) in (sa_dir, sb_dir):
            g = int(m.group(1)); rl = role[len('records:'):] if role.startswith('records:') else role
            seen_src.setdefault(rp, set()).add(rl)
            is_test = (g in test_groups) or e.get('split') == 'test'
            if e.get('split') is not None and C['group_splits'].get(g) is not None and e['split'] != C['group_splits'][g]: ac_bad.append(f'gunluk bolme alani {e["split"]} ≠ constants {C["group_splits"][g]}: {os.path.basename(rp)}')
            if is_test and rl not in TEST_ROLES_OK: ac_bad.append(f'test grubu dosyasi yasak rolle acilmis: g{g} rol={role!r} (izinli {TEST_ROLES_OK})')
            if C['group_splits'].get(g) == 'cal' and rl not in TEST_ROLES_OK: ac_bad.append(f'cal grubu dosyasi yasak rolle acilmis: g{g} rol={role!r}')
    need = [p for s in SRC for p in SRC[s].values()]
    nolog = sorted(os.path.basename(os.path.dirname(p)) + '/' + os.path.basename(p) for p in need if p not in seen_src)
    if nolog: ac_bad.append(f'kaynak kayit dosyasi erisim gunlugunde yok: n={len(nolog)} ornek={nolog[:5]}')
    check('access_log', not ac_bad, problems=ac_bad[:30], n_entries=n_entries, n_source_records_logged=len(seen_src), n_source_records_expected=len(need), warnings=ac_warn)
    # ---------------- kontrol 8 (ve 7'nin manifest yarisi)
    mf_bad = []; mf_warn = []; src_bad = []; MF = None
    try:
        MF = jload(P('manifest.json')); LOG.log(P('manifest.json'), 'audit-read')
        pairs, hexset = [], set(); walk_manifest(MF, pairs, hexset)
        unresolved = 0
        mf_src_res = dict(checked=0, mismatch=0)
        for p_, h_ in pairs:
            rp = rsv.resolve(p_)
            if rp is None: unresolved += 1; continue
            if sha_file(rp) != h_:
                if os.path.dirname(rp) in (sa_dir, sb_dir) or os.path.dirname(os.path.abspath(rp)).startswith(os.path.abspath(os.path.join(PROJ, 'on_kayit'))): src_bad.append(f'manifest kaynak SHA uyusmuyor: {p_}')
                else: mf_bad.append(f'manifest dosya SHA uyusmuyor: {p_}')
        if unresolved: mf_warn.append(f'manifest girisi {unresolved} yol cozulemedi (SHA dogrulanamadi)')
        for p in need:
            if sha_file(p) not in hexset: src_bad.append(f'kaynak dosya SHA manifestte yok: {os.path.basename(os.path.dirname(p))}/{os.path.basename(p)}')
        for fn in sorted(os.listdir(graph_dir)):
            req = fn.endswith('.npz') or fn in ('channel_map.json', 'graph_schema_1.0.json', 'norm_train.json')
            if req and sha_file(P(fn)) not in hexset: mf_bad.append(f'graf dosyasinin SHA\'si manifestte yok: {fn}')
    except Exception as ex: mf_bad.append(f'manifest.json okunamadi/cozulemedi: {ex!r}')
    check('source_shas', not src_bad, problems=src_bad[:20], note='manifest kaynak SHA\'lari diskteki dosyalarla; her kaynak dosyanin SHA\'si manifestte; erisim gunlugu SHA\'lari access_log kontrolunde')
    check('manifest_file_shas', not mf_bad, problems=mf_bad[:20], warnings=mf_warn)
    # ---------------- kilitler: manifest 'locks' blogu {repo-goreli yol: sha256}; kok kilit + Sa + Sb ekleri bu sistem icin bulunmali ve diskle eslesmeli
    lk_bad = []; lk_seen = {}
    LK = MF.get('locks') if isinstance(MF, dict) else None
    if not isinstance(LK, dict) or not LK: lk_bad.append('manifest "locks" blogu yok ya da bos')
    else:
        want = {'root': lambda n: n == f'analiz_kumesi_kilidi_{system}.json', 'Sa': lambda n: n.startswith(f'analiz_kumesi_kilidi_{system}_ek_Sa'), 'Sb': lambda n: n.startswith(f'analiz_kumesi_kilidi_{system}_ek_Sb')}
        found = {k: [] for k in want}
        for pth, h in LK.items():
            h = h.get('sha256') if isinstance(h, dict) else h
            cands = [pth, os.path.join(PROJ, pth)] + ([os.path.join(os.path.dirname(graph_dir), pth)] if synthetic else [])
            fp_ = next((c for c in cands if os.path.isfile(c)), None)
            if fp_ is None: lk_bad.append(f'kilit dosyasi diskte yok: {pth}'); continue
            LOG.log(fp_, 'structural-check', rel=str(pth))
            if not (isinstance(h, str) and sha_file(fp_) == h): lk_bad.append(f'kilit SHA uyusmuyor: {pth}')
            for k, f in want.items():
                if f(os.path.basename(str(pth))): found[k].append(str(pth))
        for k, v in found.items():
            lk_seen[k] = v
            if len(v) != 1: lk_bad.append(f'{system} icin {k} kilidi manifest locks blogunda {len(v)} kez bulundu (beklenen 1)')
    check('locks', not lk_bad, problems=lk_bad[:10], found=lk_seen)
    R['per_split_group_pass_fail'] = {sp: dict(groups=v['groups'], groups_fail=v['groups_fail'], groups_pass=v['groups'] - v['groups_fail']) for sp, v in passes_by_split.items()}
    return finish(R, graph_dir, LOG, CH)


def finish(R, graph_dir, LOG, CH):
    R['pass_'] = bool(CH) and all(c['pass_'] for c in CH.values())
    R['n_checks'] = len(CH); R['failed_checks'] = sorted(k for k, v in CH.items() if not v['pass_'])
    with open(os.path.join(graph_dir, 'audit.json'), 'w', encoding='utf-8') as f: json.dump(R, f, indent=1, ensure_ascii=False, default=str)
    with open(os.path.join(graph_dir, 'audit_access_log.jsonl'), 'w', encoding='utf-8') as f:
        for e in LOG.buf: f.write(json.dumps(e, ensure_ascii=False) + '\n')
    return R


def main(argv=None):
    ap = argparse.ArgumentParser(description='Graf ekinin bagimsiz denetcisi')
    ap.add_argument('graph_dir'); ap.add_argument('--system', required=True, choices=('ieee14', 'ieee39'))
    ap.add_argument('--sa-dir', required=True); ap.add_argument('--sb-dir', required=True)
    ap.add_argument('--groups', default=None, help='ornek: 0,3,5-7 (kod sinamasi cikti kumesi)')
    ap.add_argument('--feature-schemas', nargs=2, default=None); ap.add_argument('--synthetic', action='store_true', help='yalniz kendi sinamasi: boyut denetimi atlanir')
    a = ap.parse_args(argv)
    R = run_audit(a.graph_dir, a.system, a.sa_dir, a.sb_dir, groups=parse_groups(a.groups) if a.groups else None, feature_schemas=a.feature_schemas, synthetic=a.synthetic)
    for k, v in R['checks'].items(): print(f"{'PASS' if v['pass_'] else 'FAIL'}  {k}")
    print('AUDIT', 'PASS' if R['pass_'] else 'FAIL', '->', os.path.join(a.graph_dir, 'audit.json'))
    return 0 if R['pass_'] else 1


if __name__ == '__main__': sys.exit(main())
