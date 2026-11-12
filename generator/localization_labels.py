# Z1-c saldırı yerelleştirme etiketi üreticisi (on_kayit/Z1C_TANIM_KARTI.md, SHA a608efbb…; tek otorite).
#   python localization_labels.py --system {ieee14,ieee39} --out runs/<sistem>_localization_v1 [--groups train|all|0,1,5]
# --groups yalnız kod sınaması içindir (asıl koşu 'all'). Göreli yollar (--out dahil) depo köküne göre çözülür. TDS yoktur.
#
# TEST HİJYENİ [AGENTS kural 1; kart §4]:
#   - Kaynak grup dosyaları (S-a ve S-b, her bölme) yalnız 'export' rolüyle açılır. NpzFile anahtar başına tembel okur; yalnız kart §4'teki alan listesi okunur
#     (S-a: record_id, split, group_id, attack_family, c_A, dos, se_code, mask_true; S-b: ek olarak feasible, c, target_buses, changed_buses).
#     S-a etiketleri c, target_buses, changed_buses ve feasible okunmadan kurulur. Graf kayıt dosyalarından yalnız record_id okunur ('structural-check').
#   - Kaynak grup dosyası SHA'sı Sa/Sb ek kilidindeki ile, graf kayıt dosyası SHA'sı _ek_G kilidindeki ile eşleşmezse koşu hiçbir şey yazmadan durur.
#   - Test ve cal için yalnız sayımlar raporlanır; m_b histogramı ve ε yakınlığı yalnız eğitimde hesaplanır.
# DURDURMA [kart §7]: kaynak veri kusuru (SourceDataDefect) ve tutarlılık ihlali (ConsistencyDefect) koşuyu durdurur; hiçbir dosya yazılmaz ve --out oluşturulmaz.
#   Boş y_target yalnız sayılır (bulgu). Yazma güvenliği: --out var ve boş değilse, on_kayit altındaysa ya da bir kaynak klasörün (S-a, S-b, graf) altındaysa reddedilir.
# Veri çıktılarında zaman damgası yoktur (belirlenimci yazım; erişim günlüğü dahil).
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # AGENTS kural 7
sys.dont_write_bytecode = True
import io, json, zipfile, hashlib, argparse, platform
import numpy as np

SCHEMA = 'localization_labels/1'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
CODE_REL = 'generator/localization_labels.py'
CARD_REL = 'on_kayit/Z1C_TANIM_KARTI.md'
CARD_SHA = 'a608efbb8cdca17a6b7aa781475622db8775d2a08d0de60f8b9aff1e127b2bc1'

EPS = 1e-6                                                       # [K, A-Z8] göreli eşik; karşılaştırma m_b > EPS (kart §3)
HIST_EDGES = [1e-16, 1e-15, 1e-14, 1e-13, 1e-12, 1e-11, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0]   # kart §5 (sabit sayılar)
PROX_BINS = (('(1e-7,1e-6]', 1e-7, 1e-6), ('(1e-6,1e-5]', 1e-6, 1e-5))
TEST_ROLES = ('export', 'structural-check', 'count')             # test/cal dosyası yalnız bu rollerle açılır
SYSTEM_NB = {'ieee14': 14, 'ieee39': 39}
EXPECTED_ROWS = {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}      # kart §2 (yalnız --groups all için sınanır)
S_A_KEYS = ('record_id', 'split', 'group_id', 'attack_family', 'c_A', 'dos', 'se_code', 'mask_true')
S_B_KEYS = ('record_id', 'split', 'group_id', 'attack_family', 'c_A', 'dos', 'feasible', 'se_code', 'c', 'target_buses', 'changed_buses', 'mask_true')
GRAPH_KEYS = ('record_id',)
LOCK_KEY = {'a': 'static_a_files', 'b': 'static_b_files'}
# aile tablosu (kart §3): aile -> (c_A, dos, bus_label_defined, yalnız S-b)
FAMILIES = {'clean': (0, 0, True), 'C1': (1, 0, False), 'C2-F': (1, 0, True), 'C2-R': (1, 0, True), 'C2-V': (1, 0, True), 'C2o': (1, 0, True), 'C3': (1, 0, True),
            'D1': (0, 1, True), 'D2': (0, 1, True), 'D3': (1, 1, True)}
STAGE_FAMILIES = {'a': ('clean',), 'b': ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')}
HIST_GROUPS = ('target', 'non_target', 'ref')                     # hedef / hedef dışı REF dışı / REF (kart §5)
ATTACK_FAMILIES = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')     # bara düzeyi etiket kurulan (m_b hesaplanan) aileler
ZERO_C_FAMILIES = ('C1', 'D1', 'D2')                              # c ≡ 0 ve boş listeler yapısal olarak sınanan aileler
MASK_ZERO_FAMILIES = ('clean', 'D1', 'D2')                        # mask_true tüm sıfır olan aileler (y_channel tüm sıfır)

class LabelDefect(Exception):
    exit_code = 2
class SourceDataDefect(LabelDefect):       # kart §7: kaynak veri kusuru; koşu durur, kullanıcıya gidilir
    exit_code = 3
class ConsistencyDefect(LabelDefect):      # kart §7: tutarlılık ihlali = kod kusuru; koşu durur
    exit_code = 4
class LockMismatch(LabelDefect):           # fail-closed: kaynak/graf/kart SHA'sı kilitle uyuşmuyor ya da kilit eksik
    exit_code = 5

# ---------------------------------------------------------------- yardımcılar
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def _nc(p): return os.path.normcase(os.path.realpath(os.path.abspath(p)))

def jbytes(obj): return (json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')

def write_npz(path, arrays):
    """Belirlenimci npz (export_graph.write_npz emsali): sıralı anahtarlar, sabit zaman damgası (1980-01-01), sabit sıkıştırma, sabit create_system."""
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for k in sorted(arrays):
            a = np.ascontiguousarray(arrays[k])
            if a.dtype.kind == 'O': raise ValueError(f'nesne dizisi yazılamaz: {k}')
            buf = io.BytesIO(); np.lib.format.write_array(buf, a, allow_pickle=False)
            zi = zipfile.ZipInfo(k + '.npy', date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED; zi.create_system = 3; zi.external_attr = 0o600 << 16
            zf.writestr(zi, buf.getvalue(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    return path

# ---------------------------------------------------------------- yapılandırma (sistem yerleşimi; yollar depo köküne göreli ya da mutlak)
def default_layout(system, repo=REPO):
    if system == 'ieee14':
        return dict(system=system, repo=repo, sa_dir='runs/static_a_0411896d', sb_dir='runs/static_b_0411896d', graph_dir='runs/ieee14_graph_v1',
                    root_lock='on_kayit/analiz_kumesi_kilidi_ieee14.json', sa_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json',
                    sb_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json', g_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json',
                    card=CARD_REL, card_sha=CARD_SHA, nb_expected=SYSTEM_NB[system], expected_rows=EXPECTED_ROWS[system])
    if system == 'ieee39':
        v8 = '88d748d4'
        return dict(system=system, repo=repo, sa_dir=f'runs/ieee39_static_a_{v8}', sb_dir=f'runs/ieee39_static_b_{v8}', graph_dir=f'runs/ieee39_graph_v1_{v8}',
                    root_lock='on_kayit/analiz_kumesi_kilidi_ieee39.json', sa_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json',
                    sb_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json', g_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_{v8}.json',
                    card=CARD_REL, card_sha=CARD_SHA, nb_expected=SYSTEM_NB[system], expected_rows=EXPECTED_ROWS[system])
    raise SystemExit(f'bilinmeyen sistem: {system}')

# ---------------------------------------------------------------- erişim günlüğü (bellekte; yalnız başarılı koşuda yazılır; zaman damgası yok)
class Reader:
    """Her açılan dosya: yol, SHA-256, rol, bölme, (npz için) okunan anahtarlar. Test/cal dosyası yalnız TEST_ROLES ile açılır; yalnız izinli anahtarlar okunur."""
    def __init__(self, repo):
        self.repo = os.path.abspath(repo); self.entries = []; self.sha = {}
    def rel(self, p):
        p = os.path.abspath(p)
        return os.path.relpath(p, self.repo).replace(os.sep, '/') if (p == self.repo or p.startswith(self.repo + os.sep)) else p.replace(os.sep, '/')
    def log(self, path, role, split=None, keys=None):
        if split in ('test', 'cal') and role not in TEST_ROLES: raise RuntimeError(f'{split} bölmesi dosyası {role} rolüyle açılamaz: {path}')
        h = file_sha(path); self.sha[os.path.abspath(path)] = h
        e = dict(path=self.rel(path), sha256=h, role=role)
        if split is not None: e['split'] = split
        if keys is not None: e['keys'] = sorted(keys)
        self.entries.append(e)
        return h
    def npz(self, path, role, split, keys, allowed, locked_sha, what):
        bad = [k for k in keys if k not in allowed]
        if bad: raise RuntimeError(f'izin listesi dışı npz anahtarı istendi: {bad}')
        h = self.log(path, role, split, keys)
        if locked_sha is None: raise LockMismatch(f'{what} kilitte yok: {os.path.basename(path)}')
        if h != locked_sha: raise LockMismatch(f'{what} SHA kilitteki ile uyuşmuyor: {os.path.basename(path)} {h} != {locked_sha}')
        with np.load(path, allow_pickle=False) as z:
            miss = [k for k in keys if k not in z.files]
            if miss: raise SourceDataDefect(f'{path}: eksik alanlar {miss}')
            return {k: z[k] for k in keys}
    def json_file(self, path, role):
        self.log(path, role)
        with open(path, encoding='utf-8') as f: return json.load(f)
    def log_text(self):
        return ''.join(json.dumps(e, ensure_ascii=False, sort_keys=True) + '\n' for e in self.entries)

# ---------------------------------------------------------------- ağ (constants.json'dan yalnız boyutlar)
class Net:
    def __init__(self, c, nb_expected=None):
        self.NB, self.REF, self.N_ST = int(c['NB']), int(c['REF']), int(c['N_ST']); self.NC = len(c['KIND'])
        if nb_expected is not None and self.NB != nb_expected: raise SourceDataDefect(f'NB {self.NB} != {nb_expected}')
        if self.N_ST != 2 * self.NB - 1: raise SourceDataDefect('N_ST != 2NB-1')
        if not 0 <= self.REF < self.NB: raise SourceDataDefect('REF aralık dışı')
        self.nonref = np.array([k for k in range(self.NB) if k != self.REF], np.int64)
        self.theta_idx = np.where(self.nonref < self.REF, self.nonref, self.nonref - 1)      # θ_b → b (b < REF), b−1 (b > REF)

def m_matrix(net, c):
    """Kart §3: m_b = max(|c[θ_b]|, |c[V_b]|) / max|c|; REF: |c[V_REF]| / max|c|. float64; c (n, N_ST), her satırda sonlu ve max|c| > 0 (çağıran sağlar)."""
    ac = np.abs(np.asarray(c, np.float64)); mx = ac.max(axis=1); NB = net.NB
    m = np.empty((ac.shape[0], NB), np.float64)
    m[:, net.nonref] = np.maximum(ac[:, net.theta_idx], ac[:, NB - 1 + net.nonref]) / mx[:, None]
    m[:, net.REF] = ac[:, NB - 1 + net.REF] / mx
    return m

def parse_bus_list(s, what, rid):
    try: v = json.loads(str(s))
    except Exception as e: raise SourceDataDefect(f'{rid}: {what} JSON değil ({s!r}): {e}')
    if not isinstance(v, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in v): raise SourceDataDefect(f'{rid}: {what} tamsayı listesi değil ({s!r})')
    return v

# ---------------------------------------------------------------- sayımlar
class Stats:
    COUNT_KEYS = ('n', 'bus_label_defined', 'y_target_size_total', 'y_changed_size_total', 'empty_y_target', 'empty_y_changed',
                  'target_buses_le_eps', 'changed_buses_le_eps', 'ref_in_y_changed', 'y_changed_nonref_not_in_changed_buses')
    def __init__(self):
        self.fam = {}; self.rows = {}
        nb = len(HIST_EDGES) + 1
        self.hist = {g: dict(exact_zero=0, bins=np.zeros(nb, np.int64), prox=[0] * len(PROX_BINS), total=0) for g in HIST_GROUPS}
    def add_fam(self, stage, fam, split, **kw):
        d = self.fam.setdefault(stage, {}).setdefault(fam, {}).setdefault(split, {k: 0 for k in self.COUNT_KEYS})
        for k, v in kw.items(): d[k] += int(v)
    def add_rows(self, stage, split, n_source, n_rows):
        d = self.rows.setdefault(stage, {}).setdefault(split, dict(n_source=0, n_rows=0, n_excluded=0))
        d['n_source'] += int(n_source); d['n_rows'] += int(n_rows); d['n_excluded'] += int(n_source - n_rows)
    def add_hist(self, split, m, Tm, net):
        """YALNIZ eğitim (kart §4/§5): m_b histogramı ve ε yakınlığı; hedef / hedef dışı REF dışı / REF ayrı."""
        if split != 'train': raise RuntimeError('histogram ve ε yakınlığı yalnız eğitimde hesaplanır')
        nonref = np.ones(m.shape[1], bool); nonref[net.REF] = False
        groups = {'target': m[Tm], 'non_target': m[(~Tm) & nonref[None, :]], 'ref': m[:, net.REF]}
        for g, v in groups.items():
            h = self.hist[g]; h['total'] += int(v.size); h['exact_zero'] += int((v == 0).sum())
            pos = v[v > 0]
            h['bins'] += np.bincount(np.searchsorted(np.array(HIST_EDGES), pos, side='right'), minlength=len(HIST_EDGES) + 1).astype(np.int64)
            for j, (_, lo, hi) in enumerate(PROX_BINS): h['prox'][j] += int(((v > lo) & (v <= hi)).sum())
    def hist_report(self):
        labels = ['(0,1e-16)'] + [f'[{HIST_EDGES[i]:g},{HIST_EDGES[i + 1]:g})' for i in range(len(HIST_EDGES) - 1)] + [f'[{HIST_EDGES[-1]:g},inf)']
        out = dict(scope='yalnız eğitim bölmesi; test/cal için hesaplanmaz', edges=HIST_EDGES, bin_labels=labels,
                   rule="dilim = np.searchsorted(edges, m_b, side='right'); m_b = 0 ayrı sayılır (hist[0]); 0 < m_b < 1e-16 → hist[1]; ...; m_b = 1 → hist[18] (son dilim)",
                   hist_layout='hist = [m_b == 0] + [searchsorted dilimi 0..17] (19 uzunluk); prox = [(1e-7,1e-6], (1e-6,1e-5]]', prox_labels=[x[0] for x in PROX_BINS],
                   groups_note='target: b ∈ target_buses; non_target: hedef olmayan REF dışı baralar; ref: REF barası', groups={})
        for g, h in self.hist.items():
            out['groups'][g] = dict(total=h['total'], exact_zero=h['exact_zero'], hist=[h['exact_zero']] + [int(x) for x in h['bins']], prox=[int(x) for x in h['prox']])
        return out

# ---------------------------------------------------------------- grup işleme
def process_group(rd, net, stage, gid, split, src_path, graph_path, locked_src, locked_graph, stats):
    keys = S_A_KEYS if stage == 'a' else S_B_KEYS
    A = rd.npz(src_path, 'export', split, keys, keys, locked_src, 'kaynak grup dosyası')
    n = len(A['record_id'])
    for k in keys:
        if len(A[k]) != n: raise SourceDataDefect(f'{src_path}: {k} uzunluğu {len(A[k])} != {n}')
    if len(set(A['record_id'].tolist())) != n: raise SourceDataDefect(f'{src_path}: yinelenen record_id')
    if set(A['split'].tolist()) - {split}: raise SourceDataDefect(f'{src_path}: kayıt split değerleri grup bölmesiyle ({split}) uyuşmuyor')
    if n and (A['group_id'] != gid).any(): raise SourceDataDefect(f'{src_path}: group_id grup {gid} ile uyuşmuyor')
    for r in A['record_id'].tolist():
        p = str(r).split(':')
        if len(p) < 2 or p[0] != stage or not p[1].startswith(f'g{gid}_'): raise SourceDataDefect(f'{src_path}: record_id grubu/aşaması dosyayla uyuşmuyor ({r})')
    if A['mask_true'].dtype != np.bool_ or A['mask_true'].ndim != 2 or A['mask_true'].shape != (n, net.NC): raise SourceDataDefect(f'{src_path}: mask_true bool ({n}, {net.NC}) değil')
    if stage == 'b':
        if A['c'].dtype != np.float64 or A['c'].shape != (n, net.N_ST): raise SourceDataDefect(f'{src_path}: c float64 ({n}, {net.N_ST}) değil')
    ok = A['se_code'] == 'ok'
    keep = ok if stage == 'a' else (ok & (A['feasible'] == 1))                 # kart §2 satır kümesi
    sel = np.flatnonzero(keep); ns = len(sel)
    stats.add_rows(stage, split, n, ns)
    # --- satır kümesi: graf kayıt dosyasındaki record_id ile aynı (değer ve sıra); etiket dosyası graf dizisini aynen taşır
    G = rd.npz(graph_path, 'structural-check', split, GRAPH_KEYS, GRAPH_KEYS, locked_graph, 'graf kayıt dosyası')
    gid_rec = G['record_id']; src_ids = A['record_id'][sel]
    if gid_rec.ndim != 1 or gid_rec.dtype.kind != 'U': raise SourceDataDefect(f'{graph_path}: record_id <U dizisi değil')
    if gid_rec.shape != src_ids.shape or not np.array_equal(gid_rec.astype(str), src_ids.astype(str)):
        raise SourceDataDefect(f'{src_path}: kart §2 satır kümesi graf kayıt dosyasıyla uyuşmuyor ({ns} satır, graf {len(gid_rec)})')
    fam = A['attack_family'][sel]; c_A = A['c_A'][sel]; dos = A['dos'][sel]; mt = A['mask_true'][sel]
    # --- aile ve c_A/dos yapısal denetimi (kart §3 aile kuralı)
    allowed = STAGE_FAMILIES[stage]
    for f in np.unique(fam).tolist():
        if f not in allowed: raise SourceDataDefect(f'{src_path}: S-{stage} satır kümesinde beklenmeyen aile {f!r}')
        m_f = fam == f; ca, ds, _ = FAMILIES[f]
        if (c_A[m_f] != ca).any() or (dos[m_f] != ds).any(): raise SourceDataDefect(f'{src_path}: {f} için c_A/dos beklenen {ca}/{ds} değil')
    NB = net.NB
    y_target = np.zeros((ns, NB), bool); y_changed = np.zeros((ns, NB), bool); bld = np.zeros(ns, bool)
    y_channel = np.zeros((ns, net.NC), bool)
    for f in allowed:
        if (fam == f).any(): bld[fam == f] = FAMILIES[f][2]
        if f in ('C1',) or f in ATTACK_FAMILIES: y_channel[fam == f] = mt[fam == f]        # y_channel = mask_true (C1 ve saldırı aileleri)
    for f in MASK_ZERO_FAMILIES:
        if f in allowed and mt[fam == f].any(): raise SourceDataDefect(f'{src_path}: {f} kaydında mask_true tüm sıfır değil')
    per = {f: dict(n=int((fam == f).sum())) for f in np.unique(fam).tolist()}
    if stage == 'b':
        c = A['c'][sel]; tb_s = A['target_buses'][sel]; cb_s = A['changed_buses'][sel]; rid = src_ids
        for f in ZERO_C_FAMILIES:                                              # C1, D1, D2: c ≡ 0 ve boş listeler
            idx = np.flatnonzero(fam == f)
            if not len(idx): continue
            if not (c[idx] == 0).all(): raise SourceDataDefect(f'{src_path}: {f} kaydında c ≡ 0 değil (NaN dahil)')
            for i in idx.tolist():
                if parse_bus_list(tb_s[i], 'target_buses', rid[i]) or parse_bus_list(cb_s[i], 'changed_buses', rid[i]): raise SourceDataDefect(f'{src_path}: {f} kaydında target_buses/changed_buses boş değil ({rid[i]})')
        aidx = np.flatnonzero(np.isin(fam, ATTACK_FAMILIES))
        if len(aidx):
            ca = c[aidx]
            if not np.isfinite(ca).all(axis=1).all(): raise SourceDataDefect(f'{src_path}: saldırı kaydında c sonlu değil')
            if not (np.abs(ca).max(axis=1) > 0).all(): raise SourceDataDefect(f'{src_path}: saldırı kaydında max|c| = 0 (stealthy aile c ≡ 0)')
            na = len(aidx); Tm = np.zeros((na, NB), bool); Cm = np.zeros((na, NB), bool)
            for j, i in enumerate(aidx.tolist()):
                tb = parse_bus_list(tb_s[i], 'target_buses', rid[i]); cb = parse_bus_list(cb_s[i], 'changed_buses', rid[i])
                if not tb or len(set(tb)) != len(tb) or any(x < 0 or x >= NB or x == net.REF for x in tb): raise SourceDataDefect(f'{src_path}: geçersiz target_buses {tb} ({rid[i]}; boş/yinelenen/aralık dışı/REF)')
                if any(x < 0 or x >= NB for x in cb): raise SourceDataDefect(f'{src_path}: changed_buses aralık dışı {cb} ({rid[i]})')
                Tm[j, tb] = True; Cm[j, cb] = True
            m = m_matrix(net, ca)
            yc = m > EPS; yt = Tm & yc
            if (~yc.any(axis=1)).any(): raise ConsistencyDefect(f'{src_path}: boş y_changed (max|c| bileşeninin barasında m_b = 1 olmalıydı)')
            if (yt & ~yc).any(): raise ConsistencyDefect(f'{src_path}: y_target ⊄ y_changed')
            if Cm[:, net.REF].any(): raise ConsistencyDefect(f'{src_path}: REF kaynak changed_buses içinde')
            notin = yc & ~Cm; notin[:, net.REF] = False
            if notin.any(): raise ConsistencyDefect(f'{src_path}: y_changed ∖ {{REF}} ⊄ changed_buses ({int(notin.sum())} bara)')
            y_target[aidx] = yt; y_changed[aidx] = yc
            for f in np.unique(fam[aidx]).tolist():
                mf = fam[aidx] == f
                per[f].update(y_target_size_total=int(yt[mf].sum()), y_changed_size_total=int(yc[mf].sum()), empty_y_target=int((~yt[mf].any(axis=1)).sum()), empty_y_changed=0,
                              target_buses_le_eps=int((Tm[mf] & ~yc[mf]).sum()), changed_buses_le_eps=int((Cm[mf] & ~yc[mf]).sum()), ref_in_y_changed=int(yc[mf][:, net.REF].sum()),
                              y_changed_nonref_not_in_changed_buses=int(notin[mf].sum()))
            if split == 'train': stats.add_hist(split, m, Tm, net)
    for f, d in per.items():
        stats.add_fam(stage, f, split, n=d['n'], bus_label_defined=d['n'] if FAMILIES[f][2] else 0, **{k: v for k, v in d.items() if k not in ('n',)})
    if (y_target & ~y_changed).any(): raise ConsistencyDefect('y_target ⊄ y_changed')
    return dict(record_id=gid_rec, y_target=y_target, y_changed=y_changed, y_channel=y_channel, bus_label_defined=bld)

def select_groups(spec, group_splits):
    gs = {int(k): v for k, v in group_splits.items()}
    if spec == 'all': return sorted(gs)
    if spec == 'train': return sorted(g for g, s in gs.items() if s == 'train')
    ids = [int(x) for x in str(spec).split(',') if x.strip() != '']
    bad = [g for g in ids if g not in gs]
    if bad: raise SourceDataDefect(f'constants.json grup listesinde olmayan grup: {bad}')
    return sorted(set(ids))

# ---------------------------------------------------------------- yazma güvenliği
class OutDir:
    def __init__(self, path, repo, forbid):
        self.root = os.path.abspath(path); rr = os.path.abspath(repo)
        for fb in forbid:
            if _nc(self.root) == _nc(fb) or _nc(self.root).startswith(_nc(fb) + os.sep): raise SystemExit(f'--out kaynak klasör altında olamaz: {self.root}')
        ok_ = os.path.join(rr, 'on_kayit')
        if _nc(self.root) == _nc(ok_) or _nc(self.root).startswith(_nc(ok_) + os.sep): raise SystemExit(f'--out on_kayit altında olamaz: {self.root}')
        if _nc(self.root) == _nc(rr) or _nc(rr).startswith(_nc(self.root) + os.sep): raise SystemExit(f'--out depo kökü ya da üst klasörü olamaz: {self.root}')
        self.check_empty()
    def check_empty(self):
        if os.path.exists(self.root) and (not os.path.isdir(self.root) or os.listdir(self.root)): raise SystemExit(f'--out mevcut ve boş değil, reddedildi: {self.root}')
    def prepare(self): self.check_empty(); os.makedirs(self.root, exist_ok=True)
    def path(self, name):
        p = os.path.abspath(os.path.join(self.root, name))
        if not p.startswith(self.root + os.sep): raise RuntimeError(f'--out dışına yazma girişimi: {p}')
        return p

# ---------------------------------------------------------------- şema
def build_schema(net, system, groups_spec):
    return dict(
        schema=SCHEMA, system=system, card=CARD_REL, card_sha256=CARD_SHA, epsilon=EPS, epsilon_rule='m_b > 1e-6 (göreli; ε·max|c| çarpımlı biçim kullanılmaz) [K, A-Z8]',
        m_b_expression='max(abs(c[θ_b]), abs(c[V_b])) / max(abs(c)); REF: abs(c[V_REF]) / max(abs(c)); float64',
        state_vector=dict(layout='c = [θ (NB−1; ref açısı çıkarılmış, rad), V (NB, pu)]', N_ST=net.N_ST, NB=net.NB, REF=net.REF, theta_col='b (b < REF), b−1 (b > REF)', v_col='NB−1+b'),
        bus_index='0 tabanlı; graf düğüm sırasıyla aynı (constants.json); target_buses JSON dizesi, değerler 0 tabanlı (dönüşüm yok)',
        ref_decision='[K, 12 Kasım 2026] y_changed REF dahil ("A-Z3 aynen"); y_target REF içermez (target_buses REF dışlar); saklanan changed_buses REF içermez ve etiket olarak kullanılmaz',
        row_set=dict(S_a='se_code == ok', S_b='feasible == 1 and se_code == ok', rule='features_primary ve graf kayıt dosyalarıyla aynı satır kümesi; record_id graf kayıt dosyasındaki diziyle bit düzeyinde aynı',
                     expected_rows=EXPECTED_ROWS.get(system)),
        files=dict(pattern='labels_loc_<sa|sb>_g<N>.npz', arrays=dict(
            record_id=dict(dtype='<U (graf kayıt dosyasıyla aynı)', shape='(n,)'),
            y_target=dict(dtype='bool', shape=f'(n, {net.NB})', meaning='birincil: b ∈ target_buses ve m_b > ε; REF içermez'),
            y_changed=dict(dtype='bool', shape=f'(n, {net.NB})', meaning='ikincil: m_b > ε; REF dahil'),
            y_channel=dict(dtype='bool', shape=f'(n, {net.NC})', meaning='kanal düzeyi: mask_true = supp(a) (C1 ve saldırı aileleri); temiz, D1, D2 tüm sıfır'),
            bus_label_defined=dict(dtype='bool', shape='(n,)', meaning='bara düzeyi etiketin tanımlı olup olmadığı (aile kuralı)'))),
        family_rule={f: dict(c_A=v[0], dos=v[1], bus_label_defined=v[2], stage=('a' if f == 'clean' else 'b'),
                             y_target_y_changed=('tüm sıfır' if f in ('clean', 'C1', 'D1', 'D2') else '§3 tanımına göre'),
                             y_channel=('tüm sıfır' if f in MASK_ZERO_FAMILIES else 'mask_true'),
                             structural_check=({'clean': 'attack_family=clean, c_A=0, dos=0, mask_true tüm sıfır; c/target_buses/changed_buses okunmaz', 'C1': 'c ≡ 0, target_buses/changed_buses = []',
                                                'D1': 'c ≡ 0, listeler [], mask_true tüm sıfır', 'D2': 'c ≡ 0, listeler [], mask_true tüm sıfır'}.get(f, 'c sonlu ve max|c| > 0; target_buses geçerli (boş değil, yinelenmez, {0..NB−1}∖{REF})')))
                     for f, v in FAMILIES.items()},
        preconditions_and_consistency='kart §3; kaynak veri kusuru (§7: durur, yazılmaz) ve tutarlılık ihlali (§7: kod kusuru, durur); boş y_target yalnız sayılır',
        reads=dict(S_a=list(S_A_KEYS), S_b=list(S_B_KEYS), graph=list(GRAPH_KEYS), role_source='export', role_graph='structural-check'),
        histogram=dict(edges=HIST_EDGES, rule="np.searchsorted(edges, m_b, side='right'); exact_zero ve (0,1e-16) ayrı; yalnız eğitim"), groups_spec=groups_spec)

# ---------------------------------------------------------------- koşu
def run_labels(layout, out, groups='all', log=print):
    repo = os.path.abspath(layout['repo']); R = lambda p: p if os.path.isabs(p) else os.path.join(repo, p)
    sa_dir, sb_dir, graph_dir = R(layout['sa_dir']), R(layout['sb_dir']), R(layout['graph_dir'])
    od = OutDir(out, repo, [sa_dir, sb_dir, graph_dir])
    rd = Reader(repo)
    # --- kart ve kilitler (hepsi bu noktada, hiçbir şey yazılmadan)
    card_p = R(layout['card'])
    if not os.path.exists(card_p): raise LockMismatch(f'kart yok: {layout["card"]}')
    csha = rd.log(card_p, 'card')
    if layout.get('card_sha') and csha != layout['card_sha']: raise LockMismatch(f'kart SHA beklenenle uyuşmuyor: {csha} != {layout["card_sha"]}')
    lock = {}; lock_sha = {}
    for nm in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock'):
        p = R(layout[nm])
        if not os.path.exists(p): raise LockMismatch(f'kilit yok: {layout[nm]}')
        lock[nm] = rd.json_file(p, 'lock'); lock_sha[rd.rel(p)] = rd.sha[os.path.abspath(p)]
    for nm, d, key in (('sa_lock', sa_dir, 'a'), ('sb_lock', sb_dir, 'b')):
        L = lock[nm]
        if os.path.basename(str(L.get('run_dir', '')).rstrip('/')) != os.path.basename(d.rstrip(os.sep + '/')): raise LockMismatch(f"kilit run_dir ({L.get('run_dir')}) kaynak klasörle ({d}) uyuşmuyor")
        if LOCK_KEY[key] not in L: raise LockMismatch(f'{nm}: {LOCK_KEY[key]} yok')
    Lg = lock['g_lock']
    if os.path.basename(str(Lg.get('graph_dir', '')).rstrip('/')) != os.path.basename(graph_dir.rstrip(os.sep + '/')): raise LockMismatch(f"G kilidi graph_dir ({Lg.get('graph_dir')}) graf klasörüyle ({graph_dir}) uyuşmuyor")
    if 'graph_files' not in Lg: raise LockMismatch('G kilidinde graph_files yok')
    for nm, key in (('root_lock', 'root_lock_sha'), ('sa_lock', 'sa_lock_sha'), ('sb_lock', 'sb_lock_sha')):       # G kilidi kayıtlı kilit SHA'ları (varsa) diskle aynı
        if key in Lg and Lg[key] != rd.sha[os.path.abspath(R(layout[nm]))]: raise LockMismatch(f'G kilidindeki {key} diskle uyuşmuyor')
    locked_src = {'a': lock['sa_lock'][LOCK_KEY['a']], 'b': lock['sb_lock'][LOCK_KEY['b']]}
    locked_graph = Lg['graph_files']
    cpath = os.path.join(sb_dir, 'constants.json')
    consts = rd.json_file(cpath, 'constants')
    if 'constants.json' in locked_src['b'] and locked_src['b']['constants.json'] != rd.sha[os.path.abspath(cpath)]: raise LockMismatch('constants.json SHA S-b kilidindeki ile uyuşmuyor')
    net = Net(consts, layout.get('nb_expected'))
    group_splits = {int(k): v for k, v in consts['group_splits'].items()}
    gids = select_groups(groups, group_splits)
    # --- etiketler (bellekte; hata olursa hiçbir şey yazılmaz)
    stats = Stats(); results = {}
    for stage in ('a', 'b'):
        for gid in gids:
            split = group_splits[gid]; nm = f'records_g{gid}.npz'; gm = f'graph_records_s{stage}_g{gid}.npz'
            sp = os.path.join(sa_dir if stage == 'a' else sb_dir, nm); gp = os.path.join(graph_dir, gm)
            for p in (sp, gp):
                if not os.path.exists(p): raise SourceDataDefect(f'dosya yok: {p}')
            results[(stage, gid)] = process_group(rd, net, stage, gid, split, sp, gp, locked_src[stage].get(nm), locked_graph.get(gm), stats)
            log(f'[{layout["system"]} S-{stage} g{gid} {split}] {len(results[(stage, gid)]["record_id"])} satır')
    exp = layout.get('expected_rows')
    if groups == 'all' and exp:
        got = {s: sum(v['n_rows'] for v in stats.rows[s].values()) for s in stats.rows}
        if got != exp: raise SourceDataDefect(f'kart §2 beklenen satır sayıları {exp}, bulunan {got}')
    # --- rapor
    n_findings = sum(d['empty_y_target'] for s in stats.fam.values() for f in s.values() for d in f.values())
    report = dict(schema=SCHEMA, system=layout['system'], groups_spec=groups, group_ids=gids, epsilon=EPS, card_sha256=csha,
                  rows={f'S-{s}': dict(sorted(v.items())) for s, v in sorted(stats.rows.items())},
                  rows_total={f'S-{s}': sum(x['n_rows'] for x in v.values()) for s, v in sorted(stats.rows.items())},
                  by_family_split={f'S-{s}': {f: dict(sorted(v.items())) for f, v in sorted(fs.items())} for s, fs in sorted(stats.fam.items())},
                  findings=dict(empty_y_target_attack_records=int(n_findings), note='kart §3 bulgusu (kusur değil); boş y_changed ve y_changed∖{REF} ⊄ changed_buses 0 olmak zorundadır (aksi koşuyu durdurur)'),
                  train_only=stats.hist_report(),
                  difference_to_stored_changed_buses=dict(a_changed_buses_with_m_le_eps='by_family_split[*][*][*].changed_buses_le_eps (sayısal kalıntı)', b_records_with_ref_in_y_changed='by_family_split[*][*][*].ref_in_y_changed (yapısal REF dışlaması)',
                                                          y_changed_nonref_not_in_changed_buses_total=int(sum(d['y_changed_nonref_not_in_changed_buses'] for s in stats.fam.values() for f in s.values() for d in f.values()))),
                  hygiene=dict(test_cal_statistics='yalnız sayım; histogram/ε yakınlığı yalnız eğitim', source_role='export', graph_role='structural-check'))
    # --- yazma aşaması
    od.prepare()
    files = {}
    for (stage, gid), arr in sorted(results.items()):
        fn = f'labels_loc_s{stage}_g{gid}.npz'; write_npz(od.path(fn), arr)
    schema = build_schema(net, layout['system'], groups)
    for fn, obj in (('schema.json', schema), ('report.json', report)):
        with open(od.path(fn), 'wb') as f: f.write(jbytes(obj))
    with open(od.path('access_log.jsonl'), 'w', encoding='utf-8', newline='\n') as f: f.write(rd.log_text())
    files = {fn: file_sha(od.path(fn)) for fn in sorted(os.listdir(od.root)) if fn != 'manifest.json'}
    src_files = {s: {rd.rel(os.path.join(sa_dir if s == 'a' else sb_dir, f'records_g{g}.npz')): rd.sha[os.path.abspath(os.path.join(sa_dir if s == 'a' else sb_dir, f'records_g{g}.npz'))] for g in gids} for s in ('a', 'b')}
    gr_files = {rd.rel(os.path.join(graph_dir, f'graph_records_s{s}_g{g}.npz')): rd.sha[os.path.abspath(os.path.join(graph_dir, f'graph_records_s{s}_g{g}.npz'))] for s in ('a', 'b') for g in gids}
    man = dict(schema=SCHEMA, system=layout['system'], code_file=CODE_REL, code_sha256=file_sha(os.path.abspath(__file__)), card_file=CARD_REL, card_sha256=csha,
               epsilon=EPS, groups_spec=groups, group_ids=gids, files=files, source_files=dict(sorted(src_files['a'].items()) + sorted(src_files['b'].items())),
               graph_record_files=dict(sorted(gr_files.items())), constants_sha256=rd.sha[os.path.abspath(cpath)], locks=dict(sorted(lock_sha.items())),
               numpy=np.__version__, python=platform.python_version(), blas_env={k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
               access_log_entries=len(rd.entries))
    with open(od.path('manifest.json'), 'wb') as f: f.write(jbytes(man))
    return report

def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-c saldırı yerelleştirme etiketi üreticisi')
    ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39'])
    ap.add_argument('--out', required=True)
    ap.add_argument('--groups', default='all', help='all | train | virgülle grup listesi (yalnız kod sınaması için; asıl koşu all)')
    a = ap.parse_args(argv)
    out = a.out if os.path.isabs(a.out) else os.path.join(REPO, a.out)
    try: rep = run_labels(default_layout(a.system), out, a.groups)
    except LabelDefect as e:
        print(f'DURDU [{type(e).__name__}]: {e}', file=sys.stderr); return e.exit_code
    print(json.dumps(dict(system=a.system, groups=a.groups, rows_total=rep['rows_total'], empty_y_target=rep['findings']['empty_y_target_attack_records']), ensure_ascii=False))
    return 0

if __name__ == '__main__':
    sys.exit(main())
