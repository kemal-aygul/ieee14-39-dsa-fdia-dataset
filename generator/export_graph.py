# Graf (GNN) veri dönüştürücüsü: IEEE14 ve IEEE39 statik kayıtlarından graf ürünü (plan_taslak/GRAF_VERI_EKI_PLANI.md v0.3.1, adım G1).
#   python export_graph.py --system {ieee14,ieee39} --sa-dir DIR --sb-dir DIR --out runs/<sistem>_graph_v1[...] [--groups all|train|0,1,5] [--stages a,b]
# Tek dosya iki sistemi constants.json üzerinden işler. Yalnız NumPy. Kaynak klasörlere ve gen_core/static modüllerine dokunmaz:
#   - static39/static içe aktarılmaz (OUT kilitli klasörü gösterir); kanonik x_hat işlevi NB ve REF'ten genel olarak yeniden yazıldı (G-A6);
#   - tüm yazmalar yalnız --out klasörüne gider; --out varsa ve boş değilse program reddeder;
#   - kaynak grup dosyaları access_log.jsonl'a yol + SHA-256 + rol + bölme ile yazılır; test grubu dosyaları yalnız export/structural-check/count rolüyle açılır;
#   - yalnız izinli alanlar okunur (z, sigma, mask_avail, x_hat, r_N, J, iters, topology_id) + süzgeç/sayım için (record_id, split, se_code, attack_family, feasible);
#     kâhin/etiket alanları (z_clean, h_true, x_true, a, x_target, ...) açılmaz (NpzFile anahtar başına tembel okur).
# Test hijyeni: test bölmesinde yalnız sayım; norm_train.json yalnız S-a eğitim bölmesinden.
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # AGENTS kural 7: BLAS = 1 (numpy içe aktarımından önce)
import sys, io, json, time, zipfile, hashlib, argparse, platform
import numpy as np

SCHEMA_VERSION = '1.0'
PLAN_NAME = 'plan_taslak/GRAF_VERI_EKI_PLANI.md'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
TEST_ROLES = ('export', 'structural-check', 'count')           # test grubu dosyası yalnız bu rollerle açılır (plan §5)
FEATURE_SCHEMA = {'ieee14': 'feature_schema_1.3.0.json', 'ieee39': 'feature_schema_ieee39_1.3.0.json'}
SYSTEM_NB = {'ieee14': 14, 'ieee39': 39}
LOCK_FILES = {   # sistem → (kök kilit, S-a eki, S-b eki); {v8} kaynak statik sürüm8
    'ieee14': ('on_kayit/analiz_kumesi_kilidi_ieee14.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json'),
    'ieee39': ('on_kayit/analiz_kumesi_kilidi_ieee39.json', 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json', 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json')}
LOCK_FILES_KEY = {'a': 'static_a_files', 'b': 'static_b_files'}
ROLE_KINDS = ('V', 'P', 'Q', 'Pf', 'Qf', 'Pg', 'Qg')
NODE_KINDS = ('V', 'P', 'Q'); EDGE_KINDS = ('Pf', 'Qf'); GEN_KINDS = ('Pg', 'Qg')
IDENTITY_FIELDS = ('record_id',)                                 # kimlik sütunu istisnası (sözleşme :289 emsali); model girdisi değil
# Kaynak kayıtta saklanıp graf dosyasına taşınmayan, ama düz şemada izinli olan alanlar (graf izin listesi dışı; tamlık kuralı için açıkça anılır)
NOT_CARRIED = ('r', 'se_code', 'kappa_id', 'channel_meta', 'topology_id')
CARRIED_SOURCE = ('z', 'sigma', 'mask_avail', 'x_hat', 'r_N', 'J', 'iters')
READ_FOR_FILTER = ('record_id', 'split', 'se_code', 'attack_family', 'topology_id')   # yalnız süzgeç/sayım/edge_active için okunur; çıktıya girmez
SIGN_KINDS = ('none', 'wrap_only', 'sign_only', 'both')

# ---------------------------------------------------------------- yardımcılar
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def rel_path(p):
    p = os.path.abspath(p)
    if p == REPO or p.startswith(REPO + os.sep): return os.path.relpath(p, REPO).replace(os.sep, '/')
    return p.replace(os.sep, '/')

def jdump(obj, path):
    with open(path, 'w', encoding='utf-8', newline='\n') as f: json.dump(obj, f, indent=1, ensure_ascii=False, sort_keys=True)
    return path

def write_npz(path, arrays):
    """Belirlenimci npz: sıralı anahtarlar, sabit zaman damgası (1980-01-01), sabit sıkıştırma düzeyi, sabit create_system. np.load ile okunur."""
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for k in sorted(arrays):
            a = np.ascontiguousarray(arrays[k])
            if a.dtype.kind == 'O': raise ValueError(f'nesne dizisi yazılamaz: {k}')
            buf = io.BytesIO(); np.lib.format.write_array(buf, a, allow_pickle=False)
            zi = zipfile.ZipInfo(k + '.npy', date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED; zi.create_system = 3; zi.external_attr = 0o600 << 16
            zf.writestr(zi, buf.getvalue(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    return path

class AccessLog:
    """Erişim günlüğü (static39.py:112-140 emsali; kendi çıktı klasörüne yazar). Her açılan kaynak dosya: yol, SHA-256, rol, (kayıt dosyaları için) bölme."""
    def __init__(self, path):
        self.path = path; self.sha = {}; self.n = 0
    def log(self, path, role, split=None):
        h = file_sha(path); self.sha[os.path.abspath(path)] = h
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), path=rel_path(path), sha256=h, role=role)
        if split is not None: e['split'] = split
        with open(self.path, 'a', encoding='utf-8', newline='\n') as f: f.write(json.dumps(e, ensure_ascii=False) + '\n')
        self.n += 1
        return h
    def open_group(self, path, role, split):
        if split in ('test', 'cal') and role not in TEST_ROLES: raise RuntimeError(f'{split} bölmesi grup dosyası {role} rolüyle açılamaz: {path}')
        self.log(path, role, split)
        return np.load(path, allow_pickle=False)
    def read_json(self, path, role):
        self.log(path, role)
        with open(path, encoding='utf-8') as f: return json.load(f)

# ---------------------------------------------------------------- ağ (constants.json türevleri)
class Net:
    """constants.json'dan graf yapısı. Kanal düzeni KIND sırasıyla: V, P, Q (NB), Pf, Qf (NL, F ucunda), Pg, Qg (GEN_BUS sırasıyla)."""
    def __init__(self, c, system):
        self.system = system
        self.NB, self.NL, self.REF = int(c['NB']), int(c['NL']), int(c['REF'])
        if self.NB != SYSTEM_NB[system]: raise ValueError(f'NB {self.NB} != {SYSTEM_NB[system]} ({system})')
        self.F = np.array(c['F'], np.int64); self.T = np.array(c['T'], np.int64)
        self.GHK, self.BHK, self.BH, self.TAP, self.PHI = [np.array(c[k], np.float64) for k in ('GHK', 'BHK', 'BH', 'TAP', 'PHI')]
        self.SH_BUS = np.array(c['SH_BUS'], np.int64); self.SH_G = np.array(c['SH_G'], np.float64); self.SH_B = np.array(c['SH_B'], np.float64)
        self.LINE_IDX = [str(x) for x in c['LINE_IDX']]
        self.GEN_BUS = np.array(c['GEN_BUS'], np.int64); self.NG = len(self.GEN_BUS)
        if len(set(self.GEN_BUS.tolist())) != self.NG: raise ValueError('GEN_BUS yinelenen bara içeriyor')
        self.PQ_BUS = np.array(c['PQ_BUS'], np.int64); self.PV_BUS = np.array(c['PV_BUS'], np.int64)
        self.KIND = list(c['KIND']); self.RTU = np.array(c['RTU'], np.int64); self.M_WLS = int(c['M_WLS']); self.N_ST = int(c['N_ST'])
        self.ZI = np.array(c['ZI'], np.int64); self.NC = len(self.KIND)
        NB, NL, NG = self.NB, self.NL, self.NG
        exp = ['V'] * NB + ['P'] * NB + ['Q'] * NB + ['Pf'] * NL + ['Qf'] * NL + ['Pg'] * NG + ['Qg'] * NG
        if self.KIND != exp: raise ValueError('KIND düzeni beklenen V,P,Q,Pf,Qf,Pg,Qg düzeniyle uyuşmuyor')
        if self.M_WLS != 3 * NB + 2 * NL or self.N_ST != 2 * NB - 1: raise ValueError('M_WLS / N_ST tutarsız')
        if len(c['SIG']) != self.NC or len(self.RTU) != self.NC: raise ValueError('SIG/RTU uzunluğu KIND ile uyuşmuyor')
        if self.REF != int(self.GEN_BUS[0]): raise ValueError('GEN_BUS[0] != REF')
        # kanal → hedef (düğüm ya da kenar) eşlemesi ve RTU doğrulaması
        off = {'V': 0, 'P': NB, 'Q': 2 * NB, 'Pf': 3 * NB, 'Qf': 3 * NB + NL, 'Pg': 3 * NB + 2 * NL, 'Qg': 3 * NB + 2 * NL + NG}
        n_of = {'V': NB, 'P': NB, 'Q': NB, 'Pf': NL, 'Qf': NL, 'Pg': NG, 'Qg': NG}
        self.chan = {}
        for k in ROLE_KINDS:
            ch = off[k] + np.arange(n_of[k])
            if k in ('V', 'P', 'Q'): tgt = np.arange(NB)
            elif k in ('Pf', 'Qf'): tgt = np.arange(NL)
            else: tgt = self.GEN_BUS.copy()
            expected_rtu = self.F if k in ('Pf', 'Qf') else (self.GEN_BUS if k in GEN_KINDS else np.arange(NB))
            if not np.array_equal(self.RTU[ch], expected_rtu): raise ValueError(f'RTU {k} beklenenle uyuşmuyor')
            self.chan[k] = (ch, tgt)
        # ZI düğümleri: sanal P/Q kanalları aynı baralarda
        zp = sorted(int(x) - NB for x in self.ZI if NB <= x < 2 * NB); zq = sorted(int(x) - 2 * NB for x in self.ZI if 2 * NB <= x < 3 * NB)
        if zp != zq or len(zp) + len(zq) != len(self.ZI): raise ValueError('ZI kanalları P/Q çiftleri değil')
        self.ZI_BUSES = np.array(zp, np.int64)
        for key in ('B7',):
            if key in c and self.ZI_BUSES.tolist() != [int(c[key])]: raise ValueError('B7 ile ZI bara uyuşmazlığı')
        if 'ZI_BUS_IDX' in c and sorted(int(x) for x in c['ZI_BUS_IDX']) != self.ZI_BUSES.tolist(): raise ValueError('ZI_BUS_IDX ile ZI kanalları uyuşmuyor')
        zi_mask = np.zeros(self.NC, bool); zi_mask[self.ZI] = True; self.zi_mask = zi_mask
        # düğüm statik özellikleri
        na = np.zeros((NB, 6)); na[self.PQ_BUS, 0] = 1; na[self.GEN_BUS, 1] = 1; na[self.REF, 2] = 1; na[self.ZI_BUSES, 3] = 1
        np.add.at(na[:, 4], self.SH_BUS, self.SH_G); np.add.at(na[:, 5], self.SH_BUS, self.SH_B)
        self.node_attr = na
        self.node_attr_names = ['is_load', 'is_gen', 'is_slack', 'is_zi', 'shunt_G', 'shunt_B']
        self.edge_attr = np.stack([self.GHK, self.BHK, self.BH, self.TAP, self.PHI], 1)
        self.edge_attr_names = ['GHK', 'BHK', 'BH', 'TAP', 'PHI']
        # sütun tabloları
        nc, ec = [], []
        def col(lst, name, unit, nanp, kind, field): lst.append(dict(name=name, unit=unit, nan_possible=nanp, kind=kind, field=field))
        for k in NODE_KINDS:
            col(nc, f'z_{k}', 'pu', True, k, 'z'); col(nc, f'mask_{k}', '0/1', False, k, 'mask_avail'); col(nc, f'sigma_{k}', 'pu', False, k, 'sigma')
        col(nc, 'xhat_theta', 'rad', False, 'theta', 'x_hat'); col(nc, 'xhat_V', 'pu', False, 'V', 'x_hat')
        for k in NODE_KINDS: col(nc, f'rN_{k}', 'boyutsuz (normalize artık)', True, k, 'r_N')
        for k in GEN_KINDS:
            col(nc, f'z_{k}', 'pu', True, k, 'z'); col(nc, f'mask_{k}', '0/1', False, k, 'mask_avail'); col(nc, f'sigma_{k}', 'pu', True, k, 'sigma')
        for k in EDGE_KINDS:
            col(ec, f'z_{k}', 'pu', True, k, 'z'); col(ec, f'mask_{k}', '0/1', False, k, 'mask_avail'); col(ec, f'sigma_{k}', 'pu', False, k, 'sigma'); col(ec, f'rN_{k}', 'boyutsuz (normalize artık)', True, k, 'r_N')
        self.node_cols, self.edge_cols = nc, ec
        self.ncol = {d['name']: i for i, d in enumerate(nc)}; self.ecol = {d['name']: i for i, d in enumerate(ec)}
        self.nonref = np.array([k for k in range(NB) if k != self.REF]); self.theta_idx = np.where(self.nonref < self.REF, self.nonref, self.nonref - 1)

    def channel_map(self):
        """Her z kanalının (düğüm | kenar, indeks, sütun) karşılığı; r_N kanalı = z kanalı (< M_WLS)."""
        rows = []
        for k in ROLE_KINDS:
            ch, tgt = self.chan[k]
            for c, t in zip(ch, tgt):
                scope = 'edge' if k in EDGE_KINDS else 'node'
                cols = self.ecol if scope == 'edge' else self.ncol
                d = dict(channel=int(c), kind=k, scope=scope, index=int(t), z_col=f'z_{k}', mask_col=f'mask_{k}', sigma_col=f'sigma_{k}',
                         zi_virtual=bool(self.zi_mask[c]))
                if c < self.M_WLS: d['rN_channel'] = int(c); d['rN_col'] = f'rN_{k}'
                else: d['rN_channel'] = None; d['rN_col'] = None
                rows.append(d)
        rows.sort(key=lambda d: d['channel'])
        return dict(schema_version=SCHEMA_VERSION, system=self.system, n_channels=self.NC, n_wls=self.M_WLS, node_columns=[d['name'] for d in self.node_cols],
                    edge_columns=[d['name'] for d in self.edge_cols], channels=rows,
                    x_hat_layout=dict(theta='non-ref bus order (state vector first NB-1 entries; ref bus theta fixed 0.0 in node column xhat_theta)', V='all buses (state vector last NB entries)', ref=self.REF))

# ---------------------------------------------------------------- kanonik x_hat (G-A6; S8 §2 madde 1 + sarma)
def wrap2pi(d): return d - 2 * np.pi * np.round(d / (2 * np.pi))     # static39.t16_wrap ile aynı ifade

def canon_xhat(x, NB, REF):
    """Genel kanonik biçim; x (n, 2NB-1) = [θ (NB−1; ref çıkarılmış), V (NB)]. static39.t16_canon ve ardından t16_wrap(θ dilimi) ile bit düzeyinde aynı aritmetik.
    (a) V_ref < 0 ⇒ V_ref → −V_ref, ref dışı θ → θ + π (hepsi çevrilir); (b) ref dışı V_k < 0 ⇒ (V_k, θ_k) → (−V_k, θ_k + π); sonra θ sarılır.
    Döner (kanonik kopya, flip (n, NB) bool, sınıf kodu (n,): 0 yok, 1 yalnız 2π, 2 yalnız işaret, 3 ikisi).
    2π bileşeni: ham θ'nın [−π, π] dışında olması (işaretten bağımsız); işaret bileşeni: herhangi bir barada fazör işareti çevrilmesi."""
    x = np.array(x, np.float64, copy=True)
    if x.ndim != 2 or x.shape[1] != 2 * NB - 1: raise ValueError(f'x_hat şekli {x.shape}, beklenen (n, {2 * NB - 1})')
    n = x.shape[0]
    oth = np.array([k for k in range(NB) if k != REF]); ti = np.where(oth < REF, oth, oth - 1); vi = NB - 1 + oth
    raw_theta = x[:, :NB - 1].copy()
    flip = np.zeros((n, NB), bool)
    vref = x[:, NB - 1 + REF]; neg_ref = vref < 0
    x[:, ti] = np.where(neg_ref[:, None], x[:, ti] + np.pi, x[:, ti])
    x[:, NB - 1 + REF] = np.where(neg_ref, -vref, vref)
    flip[neg_ref, :] = True
    neg = x[:, vi] < 0
    x[:, ti] = np.where(neg, x[:, ti] + np.pi, x[:, ti])
    x[:, vi] = np.where(neg, -x[:, vi], x[:, vi])
    flip[:, oth] ^= neg
    x[:, :NB - 1] = wrap2pi(x[:, :NB - 1])
    wrapflag = np.any(wrap2pi(raw_theta) != raw_theta, axis=1)
    signflag = flip.any(axis=1)
    kind = np.where(wrapflag & signflag, 3, np.where(signflag, 2, np.where(wrapflag, 1, 0)))
    return x, flip, kind

# ---------------------------------------------------------------- topoloji ve dönüşüm
def parse_topology(topo, line_idx):
    """'base' → edge_active hepsi 1; 'n1:<LINE_IDX>' → ilgili hat 0. Bilinmeyen kimlik hata."""
    n = len(topo); NL = len(line_idx); act = np.ones((n, NL), np.uint8); pos = {name: i for i, name in enumerate(line_idx)}
    for i, t in enumerate(topo):
        t = str(t)
        if t == 'base': continue
        if not t.startswith('n1:') or t[3:] not in pos: raise ValueError(f'topology_id çözümlenemedi: {t}')
        act[i, pos[t[3:]]] = 0
    return act

def op_id_of(record_id):
    """record_id = '<a|b>:<op_id>:<noise_id>[:<aile>]'; op_id = ikinci parça; grup = int(op_id.split('_')[0][1:])."""
    return str(record_id).split(':')[1]

def group_of_record(record_id): return int(op_id_of(record_id).split('_')[0][1:])

def to_graph(net, z, sg, mk, xh, rn):
    """Düz vektörler → (x_node (n,NB,k), x_edge (n,NL,k)); kaynak değerleri aynen (NaN dahil). Yapısal olarak var olmayan değerler NaN, maske 0."""
    n = z.shape[0]
    xn = np.full((n, net.NB, len(net.node_cols)), np.nan); xe = np.full((n, net.NL, len(net.edge_cols)), np.nan)
    for d in net.node_cols:                                   # maske sütunları yapısal yokta 0
        if d['field'] == 'mask_avail': xn[:, :, net.ncol[d['name']]] = 0.0
    for d in net.edge_cols:
        if d['field'] == 'mask_avail': xe[:, :, net.ecol[d['name']]] = 0.0
    for k in ROLE_KINDS:
        ch, tgt = net.chan[k]
        X, cols = (xe, net.ecol) if k in EDGE_KINDS else (xn, net.ncol)
        X[:, tgt, cols[f'z_{k}']] = z[:, ch]; X[:, tgt, cols[f'sigma_{k}']] = sg[:, ch]; X[:, tgt, cols[f'mask_{k}']] = mk[:, ch].astype(np.float64)
        if k not in GEN_KINDS: X[:, tgt, cols[f'rN_{k}']] = rn[:, ch]          # r_N yalnız WLS kanalları (V,P,Q,Pf,Qf)
    th = np.zeros((n, net.NB)); th[:, net.nonref] = xh[:, net.theta_idx]
    xn[:, :, net.ncol['xhat_theta']] = th; xn[:, :, net.ncol['xhat_V']] = xh[:, net.NB - 1:]
    return xn, xe

def graph_to_flat(net, xn, xe):
    """Ters dönüşüm (G-T1): graf sütunlarından z, sigma, mask_avail (bool), r_N, x_hat (kanonik) düz vektörleri."""
    n = xn.shape[0]
    z = np.full((n, net.NC), np.nan); sg = np.full((n, net.NC), np.nan); mk = np.zeros((n, net.NC), bool); rn = np.full((n, net.M_WLS), np.nan)
    for k in ROLE_KINDS:
        ch, tgt = net.chan[k]
        X, cols = (xe, net.ecol) if k in EDGE_KINDS else (xn, net.ncol)
        z[:, ch] = X[:, tgt, cols[f'z_{k}']]; sg[:, ch] = X[:, tgt, cols[f'sigma_{k}']]; mk[:, ch] = X[:, tgt, cols[f'mask_{k}']] != 0
        if k not in GEN_KINDS: rn[:, ch] = X[:, tgt, cols[f'rN_{k}']]
    xh = np.empty((n, net.N_ST))
    xh[:, :net.NB - 1] = _theta_back(net, xn)
    xh[:, net.NB - 1:] = xn[:, :, net.ncol['xhat_V']]
    return z, sg, mk, rn, xh

def _theta_back(net, xn):
    out = np.empty((xn.shape[0], net.NB - 1))
    out[:, net.theta_idx] = xn[:, net.nonref, net.ncol['xhat_theta']]
    return out

def same_bits(a, b):
    """Bit düzeyinde eşitlik (NaN yük deseni dahil)."""
    a = np.ascontiguousarray(a); b = np.ascontiguousarray(b)
    if a.shape != b.shape or a.dtype != b.dtype: return False
    return a.tobytes() == b.tobytes()

# ---------------------------------------------------------------- şema
def load_forbid(system, alog):
    """Plan §2/G-T4: yasak liste = IKI düz şemanın (IEEE14 1.3.0 ve IEEE39 1.3.0-39) forbid listelerinin birleşimi (her iki sistem için) + taşınmayan kaynak alanları.
    Döner (düz yasak küme, kategoriler sözlüğü, {şema dosyası: SHA})."""
    cats = {}; shas = {}
    for sysname in sorted(FEATURE_SCHEMA):
        fs = alog.read_json(os.path.join(REPO, FEATURE_SCHEMA[sysname]), 'schema'); shas[FEATURE_SCHEMA[sysname]] = alog.sha[os.path.abspath(os.path.join(REPO, FEATURE_SCHEMA[sysname]))]
        for cat, v in fs['forbid'].items(): cats.setdefault(cat, set()).update(v)
    cats['not_carried_source'] = set(NOT_CARRIED)        # kaynakta saklanır, graf dosyasına taşınmaz → yasak liste (plan §2 tamlık kuralı)
    forbid = set()
    for v in cats.values(): forbid |= v
    return forbid, {k: sorted(v) for k, v in sorted(cats.items())}, shas

STATIC_KEYS = ['edge_index', 'edge_attr', 'edge_attr_names', 'line_idx', 'node_attr', 'node_attr_names', 'gen_bus', 'ref_bus', 'zi_buses', 'zi_channels']
RECORD_KEYS = ['record_id', 'x_node', 'x_edge', 'edge_active', 'J', 'iters']

def build_schema(net, forbid, cats, source_fields, fs_sha):
    node_names = [d['name'] for d in net.node_cols]; edge_names = [d['name'] for d in net.edge_cols]
    allow_names = sorted(set(STATIC_KEYS) | set(RECORD_KEYS) | set(net.node_attr_names) | set(net.edge_attr_names) | set(node_names) | set(edge_names))
    return dict(
        schema_version=SCHEMA_VERSION, system=net.system, plan=PLAN_NAME, plan_version='0.3.1',
        allow=dict(graph_static=STATIC_KEYS, graph_records=RECORD_KEYS, node_columns=node_names, edge_columns=edge_names,
                   node_static_columns=net.node_attr_names, edge_static_columns=net.edge_attr_names, all_names=allow_names),
        identity_exception=list(IDENTITY_FIELDS),
        identity_note='record_id yalnız kimlik sütunudur; yasak listede kalır, model girdisi değildir; pyg_loader onu düğüm/kenar özelliğine koymaz.',
        carried_source_fields=list(CARRIED_SOURCE), derived_fields=dict(edge_active='topology_id (base | n1:<LINE_IDX>) → 1/0; topology_id taşınmaz'),
        forbid=sorted(forbid), forbid_categories=cats, forbid_sources=sorted(FEATURE_SCHEMA.values()), feature_schema_sha256=fs_sha,
        completeness_rule='kaynak kayıtta saklanan ve izinli olmayan her alan yasak listededir (taşınmayan alanlar not_carried_source kategorisinde); record_id kimlik istisnasıdır',
        source_fields_checked=sorted(source_fields),
        node_columns=[dict(d) for d in net.node_cols], edge_columns=[dict(d) for d in net.edge_cols],
        record_id_parse='record_id = "<a|b>:<op_id>:<noise_id>[:<aile>]"; op_id = record_id.split(":")[1]; grup = int(op_id.split("_")[0][1:]); DSA etiketleri op_id ile anahtarlanır (etiket dosyalarında record_id ile eşlenir).',
        value_semantics=dict(
            nan_fill='Graf dosyası kaynak değerleri aynen saklar (NaN dahil; G-A7). DoS ile düşen kanallarda mask_avail = 0, z = NaN, r_N = NaN. Doldurma (0) ve ek sonlu-maske sütunları yalnız pyg_loader içinde yapılır.',
            structural_absence='Jeneratörü olmayan düğümlerde z_Pg/z_Qg/sigma_Pg/sigma_Qg NaN, mask_Pg/mask_Qg 0 (statik is_gen bayrağı ayırt eder). r_N yalnız WLS kanallarında (V,P,Q,Pf,Qf) vardır.',
            zi='Sanal (ZI) kanallarda z = 0, sigma = 1e-4 (kaynak değer aynen); norm_train.json bu kanalları ölçeklemeye almaz (zi_channels).',
            ref_theta='Ref bara açısı durum vektöründe yoktur; xhat_theta ref düğümünde 0.0 sabittir (G-T1 x_hat karşılaştırması ref dışı θ üzerindedir).',
            s_b_z='S-b düzeninde z saldırılı ölçümdür (z_clean + a; DoS’ta NaN); z_clean, a, mask_true yasaktır.',
            edge_signals='Pf/Qf yalnız başlangıç ucunda (F) ölçülür; kenar sinyali yönlüdür (G-A1). Kesik hat: edge_active = 0, z/sigma/mask/r_N kaynakla aynı (G-A2).',
            x_hat='Kanonik: V_ref<0 ise tüm fazörler −1 ile çarpılır; ref dışı V_k<0 ise (V_k,θ_k)→(−V_k,θ_k+π); θ [−π,π] aralığına sarılır (G-A6). Ham x_hat kaynak kayıtta kalır.',
            canon_kinds=dict(definition='2π türü: ham θ (kanonikleştirmeden önce) [−π, π] dışında olan en az bir ref dışı bara açısı, işaret çevrilmesinden bağımsız; işaret türü: herhangi bir barada fazör işareti çevrilmesi (V_ref < 0 ya da ref dışı V_k < 0). Sınıflar: none, wrap_only (yalnız 2π), sign_only (yalnız işaret), both.',
                             wrap_rule='raw_theta != theta - 2*pi*round(theta/(2*pi)) (herhangi bir ref dışı bara)', sign_rule='any flip'),
            graph_level='J (WLS amaç fonksiyonu) ve iters bit düzeyinde kaynaktan; se_code taşınmaz (G-A4 süzgeci hep ok).'),
        policy=dict(G_A5='Bu veri GNN modeli eğitmez. Bir GNN modeli yalnız M2 (IEEE14) ya da M-39 ön kaydına yeni bir kol olarak girmişse ön kayıtlı kol sayılır; girmemişse sonuçları keşiftir [E].'),
        row_filter=dict(S_a='se_code == ok', S_b='feasible == 1 and se_code == ok', rule='features_primary.npz ile aynı satır kümesi (G-A4)'),
        units=dict(V='pu', P='pu', Q='pu', Pf='pu', Qf='pu', Pg='pu', Qg='pu', theta='rad', sigma='pu', rN='boyutsuz', J='boyutsuz', mask='0/1'),
    )

def check_schema(schema, static_keys, record_keys, node_columns, edge_columns, source_fields):
    """G-T4 ve üretim sonu kontrolü. Döner ihlal listesi (boşsa geçti)."""
    errs = []; allow = set(schema['allow']['all_names']); forbid = set(schema['forbid']); ident = set(schema['identity_exception'])
    carried = set(schema['carried_source_fields'])
    for nm in sorted((allow & forbid) - ident): errs.append(f'şema izin listesinde yasak ad: {nm}')
    for where, names in (('graph_static anahtarı', static_keys), ('graph_records anahtarı', record_keys), ('düğüm sütunu', node_columns), ('kenar sütunu', edge_columns)):
        for nm in names:
            if nm in ident: continue
            if nm in forbid: errs.append(f'{where} yasak: {nm}')
            elif nm not in allow: errs.append(f'{where} izin listesinde yok: {nm}')
    for nm in schema['allow']['all_names']:                  # eksiksizlik: izin listesindeki her ad dosyalarda kullanılıyor
        used = set(static_keys) | set(record_keys) | set(node_columns) | set(edge_columns) | set(schema['allow']['node_static_columns']) | set(schema['allow']['edge_static_columns'])
        if nm not in used: errs.append(f'izin listesinde olup kullanılmayan ad: {nm}')
    for f in source_fields:                                   # tamlık kuralı
        if f in carried or f in ident or f in forbid: continue
        errs.append(f'tamlık kuralı ihlali: kaynak alanı {f} ne izinli ne yasak')
    return sorted(set(errs))

# ---------------------------------------------------------------- norm istatistikleri (yalnız S-a eğitim)
class Acc:
    def __init__(self): self.n = 0; self.mean = 0.0; self.m2 = 0.0; self.lo = np.inf; self.hi = -np.inf
    def update(self, v):
        v = np.asarray(v, np.float64).ravel()
        if v.size == 0: return
        n2 = v.size; m2 = float(v.mean()); s2 = float(((v - m2) ** 2).sum())
        d = m2 - self.mean; n = self.n + n2
        self.mean += d * n2 / n; self.m2 += s2 + d * d * self.n * n2 / n; self.n = n
        self.lo = min(self.lo, float(v.min())); self.hi = max(self.hi, float(v.max()))
    def out(self):
        if self.n == 0: return dict(n=0, mean=None, std=None, min=None, max=None)
        return dict(n=self.n, mean=self.mean, std=float(np.sqrt(self.m2 / self.n)), min=self.lo, max=self.hi)

class NormAcc:
    def __init__(self, net):
        self.net = net; self.z = {k: Acc() for k in ROLE_KINDS}; self.rn = {k: Acc() for k in ROLE_KINDS if k not in GEN_KINDS}
        self.theta = Acc(); self.V = Acc(); self.n_records = 0; self.groups = []
    def update(self, gid, z, mk, rn, xh_canon):
        net = self.net; self.groups.append(gid); self.n_records += z.shape[0]
        for k in ROLE_KINDS:
            ch = net.chan[k][0]; ch = ch[~net.zi_mask[ch]]                     # ZI kanalları ölçeklemeye girmez
            zz = z[:, ch]; ok = mk[:, ch] & np.isfinite(zz); self.z[k].update(zz[ok])
            if k not in GEN_KINDS:
                rr = rn[:, ch]; ok = mk[:, ch] & np.isfinite(rr); self.rn[k].update(rr[ok])
        self.theta.update(xh_canon[:, :net.NB - 1]); self.V.update(xh_canon[:, net.NB - 1:])
    def out(self):
        net = self.net
        return dict(schema_version=SCHEMA_VERSION, scope='S-a train only (mask_avail = 1 ve sonlu değerler; ZI kanalları hariç)', n_records=self.n_records,
                    groups=sorted(self.groups), std_ddof=0,
                    z={k: self.z[k].out() for k in ROLE_KINDS}, r_N={k: self.rn[k].out() for k in self.rn},
                    x_hat_canonical=dict(theta=self.theta.out(), V=self.V.out()),
                    zi_channels=dict(excluded_from_scaling=True, channels=[int(c) for c in net.ZI], buses=[int(b) for b in net.ZI_BUSES],
                                     note='z ≡ 0, sigma = 1e-4 sabit; istatistik hesaplanmaz ve ölçekleme uygulanmaz'))

# ---------------------------------------------------------------- grup işleme
def count_add(d, *keys):
    for k in keys[:-1]: d = d.setdefault(k, {})
    d[keys[-1]] = d.get(keys[-1], 0) + 1

def process_group(net, stage, gid, src_path, split, alog, out_dir, norm, rep, source_fields, locked=None):
    t0 = time.time()
    d = alog.open_group(src_path, 'export', split)
    if locked is not None:                                  # fail-closed: kaynak grup dosyası SHA'sı ek kilitteki SHA ile aynı olmalı
        nm = os.path.basename(src_path); got = alog.sha[os.path.abspath(src_path)]
        if nm not in locked: raise SystemExit(f'kaynak grup dosyası ek kilitte yok: {nm}')
        if locked[nm] != got: raise SystemExit(f'kaynak grup dosyası SHA kilitteki ile uyuşmuyor: {nm} {got} != {locked[nm]}')
    need = list(READ_FOR_FILTER) + list(CARRIED_SOURCE) + (['feasible'] if stage == 'b' else [])
    miss = [k for k in need if k not in d.files]
    if miss: raise ValueError(f'{src_path}: eksik alanlar {miss}')
    source_fields |= set(d.files)
    A = {k: d[k] for k in need}
    n = len(A['record_id'])
    if set(A['split'].tolist()) != {split}: raise ValueError(f'{src_path}: kayıt split değerleri constants.json grup bölmesiyle ({split}) uyuşmuyor')
    for r in A['record_id'][:1].tolist() + A['record_id'][-1:].tolist():
        if group_of_record(r) != gid or str(r)[0] != stage: raise ValueError(f'{src_path}: record_id grubu/aşaması dosyayla uyuşmuyor ({r})')
    ok = A['se_code'] == 'ok'
    if stage == 'a': keep = ok
    else: keep = ok & (A['feasible'] == 1)
    S = rep['stages'][stage]['splits'].setdefault(split, dict(n_source=0, n_exported=0, excluded={}, exported_by_family={}, canon={k: 0 for k in SIGN_KINDS}))
    S['n_source'] += n
    for i in np.flatnonzero(~keep):
        fam = str(A['attack_family'][i])
        if stage == 'b' and A['feasible'][i] != 1: reason = 'infeasible'
        else: reason = 'se_' + str(A['se_code'][i])
        count_add(S['excluded'], fam, reason)
    sel = np.flatnonzero(keep)
    for fam in np.unique(A['attack_family'][sel]).tolist(): S['exported_by_family'][fam] = S['exported_by_family'].get(fam, 0) + int((A['attack_family'][sel] == fam).sum())
    S['n_exported'] += len(sel)
    z, sg, mk, xh, rn = A['z'][sel], A['sigma'][sel], A['mask_avail'][sel].astype(bool), A['x_hat'][sel], A['r_N'][sel]
    if z.shape[1] != net.NC or sg.shape[1] != net.NC or mk.shape[1] != net.NC or xh.shape[1] != net.N_ST or rn.shape[1] != net.M_WLS: raise ValueError(f'{src_path}: boyut uyuşmazlığı')
    if not np.isfinite(xh).all(): raise ValueError(f'{src_path}: süzgeçten geçen satırda sonlu olmayan x_hat')
    if not np.isfinite(sg).all(): raise ValueError(f'{src_path}: sigma sonlu değil')
    if len(sel) and not np.isfinite(A['J'][sel]).all(): raise ValueError(f'{src_path}: J sonlu değil')
    xc, flip, kind = canon_xhat(xh, net.NB, net.REF)
    for ki, kn in enumerate(SIGN_KINDS): S['canon'][kn] += int((kind == ki).sum())
    if split == 'train':                                          # örnek kimlikler yalnız eğitimden
        ex = rep['stages'][stage].setdefault('alias_examples_train', {k: [] for k in SIGN_KINDS[1:]})
        for ki, kn in enumerate(SIGN_KINDS):
            if ki and len(ex[kn]) < 20: ex[kn] += A['record_id'][sel][kind == ki].tolist()[:20 - len(ex[kn])]
    act = parse_topology(A['topology_id'][sel], net.LINE_IDX)
    xn, xe = to_graph(net, z, sg, mk, xc, rn)
    outp = os.path.join(out_dir, f'graph_records_{"sa" if stage == "a" else "sb"}_g{gid}.npz')
    write_npz(outp, dict(record_id=A['record_id'][sel].astype(str), x_node=xn, x_edge=xe, edge_active=act, J=A['J'][sel].astype(np.float64), iters=A['iters'][sel].astype(np.int64)))
    if stage == 'a' and split == 'train': norm.update(gid, z, mk, rn, xc)
    rep['groups'][f'{stage}_g{gid}'] = dict(split=split, n_source=int(n), n_exported=int(len(sel)), seconds=round(time.time() - t0, 3), out_bytes=os.path.getsize(outp))
    return outp

def select_groups(spec, group_splits):
    gs = {int(k): v for k, v in group_splits.items()}
    if spec == 'all': return sorted(gs)
    if spec == 'train': return sorted(g for g, s in gs.items() if s == 'train')
    ids = [int(x) for x in spec.split(',') if x.strip() != '']
    bad = [g for g in ids if g not in gs]
    if bad: raise ValueError(f'constants.json grup listesinde olmayan grup: {bad}')
    return sorted(set(ids))

def run_export(system, sa_dir, sb_dir, out, groups='all', stages=None, log=print):
    t_start = time.time()
    out = os.path.abspath(out)
    if os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)): raise SystemExit(f'--out mevcut ve boş değil, reddedildi: {out}')
    src = {'a': sa_dir, 'b': sb_dir}
    stages = [s for s in (stages or ['a', 'b']) if src.get(s)]
    if not stages: raise SystemExit('en az bir kaynak klasör (--sa-dir / --sb-dir) gerekli')
    for s in stages:
        if not os.path.isdir(src[s]): raise SystemExit(f'kaynak klasör yok: {src[s]}')
        if os.path.abspath(src[s]) == out or os.path.abspath(out).startswith(os.path.abspath(src[s]) + os.sep): raise SystemExit('--out kaynak klasörün içinde olamaz')
    os.makedirs(out, exist_ok=True)
    alog = AccessLog(os.path.join(out, 'access_log.jsonl'))
    consts = {}; msha = {}
    for s in stages:
        consts[s] = alog.read_json(os.path.join(src[s], 'constants.json'), 'constants')
        man = alog.read_json(os.path.join(src[s], 'manifest.json'), 'source-manifest'); msha[s] = man
    ref_stage = stages[0]; c0 = consts[ref_stage]
    for s in stages[1:]:
        for k in ('NB', 'NL', 'REF', 'F', 'T', 'GHK', 'BHK', 'BH', 'TAP', 'PHI', 'SH_BUS', 'SH_G', 'SH_B', 'KIND', 'RTU', 'LINE_IDX', 'GEN_BUS', 'ZI', 'PQ_BUS', 'PV_BUS', 'group_splits'):
            if consts[s][k] != c0[k]: raise SystemExit(f'S-a / S-b constants.json uyuşmuyor: {k}')
    net = Net(c0, system)
    gids = select_groups(groups, c0['group_splits'])
    forbid, cats, fs_sha = load_forbid(system, alog)
    v8 = {s: str(msha[s].get('generator_version', ''))[:8] for s in stages}
    if len(set(v8.values())) != 1: raise SystemExit(f'S-a / S-b kaynak sürüm8 uyuşmuyor: {v8}')
    # kilitler (plan §2/§5): kök kilit + Sa/Sb ekleri rol 'lock' ile okunur; kaynak dosya SHA'ları ek kilitle eşleşmeli (fail-closed)
    lk_root, lk_sa, lk_sb = [p.format(v8=sorted(set(v8.values()))[0]) for p in LOCK_FILES[system]]
    lock_paths = {'root': lk_root, 'a': lk_sa, 'b': lk_sb}; lock_sha = {}; locked = {}; lock_notes = {}
    root_p = os.path.join(REPO, lk_root)
    if not os.path.exists(root_p): raise SystemExit(f'kök kilit yok: {lk_root}')
    alog.read_json(root_p, 'lock'); lock_sha[lk_root] = alog.sha[os.path.abspath(root_p)]
    for s in stages:
        ap = os.path.join(REPO, lock_paths[s])
        if not os.path.exists(ap): raise SystemExit(f'ek kilit yok: {lock_paths[s]}')
        L = alog.read_json(ap, 'lock'); lock_sha[lock_paths[s]] = alog.sha[os.path.abspath(ap)]
        if os.path.basename(str(L.get('run_dir', '')).rstrip('/')) != os.path.basename(os.path.abspath(src[s]).rstrip(os.sep)): raise SystemExit(f"kilit run_dir ({L.get('run_dir')}) kaynak klasörle ({src[s]}) uyuşmuyor")
        locked[s] = {k: v for k, v in L[LOCK_FILES_KEY[s]].items()}
        pl_rel = L.get('parent_lock'); pl_abs = os.path.join(REPO, pl_rel) if pl_rel else None
        if pl_abs and os.path.exists(pl_abs): alog.log(pl_abs, 'lock'); pl_ok = bool(L.get('parent_lock_sha') == alog.sha[os.path.abspath(pl_abs)])
        else: pl_ok = False
        lock_notes[s] = dict(run_dir=L['run_dir'], parent_lock=pl_rel, parent_lock_sha_ok=pl_ok)           # S-b ekinin ebeveyni S-a ekidir; kök kilit root_lock_sha ile taşınır
        if 'root_lock_sha' in L: lock_notes[s]['root_lock_sha_ok'] = bool(L['root_lock_sha'] == lock_sha[lk_root])
        for nm in ('constants.json', 'manifest.json'):
            fp = os.path.join(src[s], nm)
            if nm in locked[s]:
                if locked[s][nm] != alog.sha[os.path.abspath(fp)]: raise SystemExit(f'{nm} SHA kilitteki ile uyuşmuyor ({s})')
            else: lock_notes[s].setdefault('not_in_lock', []).append(nm)
    rep = dict(schema_version=SCHEMA_VERSION, system=system, groups_spec=groups, group_ids=gids, stages={s: dict(splits={}) for s in stages}, groups={})
    norm = NormAcc(net); source_fields = set()
    static = dict(edge_index=np.stack([net.F, net.T]).astype(np.int64), edge_attr=net.edge_attr, edge_attr_names=np.array(net.edge_attr_names),
                  line_idx=np.array(net.LINE_IDX), node_attr=net.node_attr, node_attr_names=np.array(net.node_attr_names), gen_bus=net.GEN_BUS,
                  ref_bus=np.array([net.REF], np.int64), zi_buses=net.ZI_BUSES, zi_channels=net.ZI)
    write_npz(os.path.join(out, 'graph_static.npz'), static)
    for s in stages:
        for gid in gids:
            split = c0['group_splits'][str(gid)]
            p = os.path.join(src[s], f'records_g{gid}.npz')
            if not os.path.exists(p): raise SystemExit(f'kaynak grup dosyası yok: {p}')
            process_group(net, s, gid, p, split, alog, out, norm, rep, source_fields, locked[s])
            g = rep['groups'][f'{s}_g{gid}']
            log(f'[{system} S-{s} g{gid} {split}] {g["n_exported"]}/{g["n_source"]} satır, {g["seconds"]} s')
    schema = build_schema(net, forbid, cats, source_fields, fs_sha)
    errs = check_schema(schema, STATIC_KEYS, RECORD_KEYS, [d['name'] for d in net.node_cols], [d['name'] for d in net.edge_cols], source_fields)
    if errs: raise SystemExit('şema denetimi başarısız: ' + '; '.join(errs))
    jdump(schema, os.path.join(out, 'graph_schema_1.0.json'))
    jdump(net.channel_map(), os.path.join(out, 'channel_map.json'))
    if 'a' in stages: jdump(norm.out(), os.path.join(out, 'norm_train.json'))
    rep['source_row_counts_total'] = {s: sum(v['n_source'] for v in rep['stages'][s]['splits'].values()) for s in stages}
    rep['exported_row_counts_total'] = {s: sum(v['n_exported'] for v in rep['stages'][s]['splits'].values()) for s in stages}
    rep['runtime_s'] = round(time.time() - t_start, 2); rep['created_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    jdump(rep, os.path.join(out, 'report.json'))
    # manifest (en son); veri dosyalarının SHA'ları
    files = {fn: file_sha(os.path.join(out, fn)) for fn in sorted(os.listdir(out)) if fn not in ('manifest.json', 'report.json', 'access_log.jsonl')}
    plan_p = os.path.join(REPO, PLAN_NAME)
    man = dict(schema_version=SCHEMA_VERSION, system=system, plan=PLAN_NAME, plan_sha256=file_sha(plan_p) if os.path.exists(plan_p) else None,
               code_sha256=file_sha(os.path.abspath(__file__)), code_file='generator/export_graph.py', source_v8=sorted(set(v8.values()))[0],
               sources={s: dict(dir=rel_path(src[s]), constants_sha256=alog.sha[os.path.abspath(os.path.join(src[s], 'constants.json'))],
                                manifest_sha256=alog.sha[os.path.abspath(os.path.join(src[s], 'manifest.json'))], generator_version=msha[s].get('generator_version'),
                                run_dir=lock_notes[s]['run_dir'], group_files={f"{lock_notes[s]['run_dir'].rstrip('/')}/records_g{g}.npz": alog.sha[os.path.abspath(os.path.join(src[s], f'records_g{g}.npz'))] for g in gids}) for s in stages},
               locks=lock_sha, lock_notes=lock_notes,
               feature_schemas=sorted(FEATURE_SCHEMA.values()), feature_schema_sha256=fs_sha, group_ids=gids, groups_spec=groups, stages=stages, files=files,
               numpy=np.__version__, python=platform.python_version(), blas_env={k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
               access_log_entries=alog.n)
    jdump(man, os.path.join(out, 'manifest.json'))
    return rep

def main(argv=None):
    ap = argparse.ArgumentParser(description='IEEE14/IEEE39 graf veri dönüştürücüsü (G1)')
    ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39'])
    ap.add_argument('--sa-dir'); ap.add_argument('--sb-dir')
    ap.add_argument('--out', required=True)
    ap.add_argument('--groups', default='all', help='all | train | virgülle grup listesi (kod sınaması için eğitim grupları)')
    ap.add_argument('--stages', default='a,b')
    a = ap.parse_args(argv)
    for v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[v] = '1'
    run_export(a.system, a.sa_dir, a.sb_dir, a.out, a.groups, [s for s in a.stages.split(',') if s])

if __name__ == '__main__':
    main()
