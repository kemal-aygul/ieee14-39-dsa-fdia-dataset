# Z1-b değerlendirme katmanları kimlik tablosu üreticisi (on_kayit/Z1B_TANIM_KARTI.md, SHA 5427db95…; tek otorite).
#   python strata_ids.py --system {ieee14,ieee39} --out runs/<sistem>_strata_v1 [--groups all|train|0,1,5]
# --groups yalnız kod sınaması içindir (asıl koşu 'all'). Göreli yollar (--out dahil) depo köküne göre çözülür. TDS yoktur.
#
# TEST HİJYENİ [AGENTS kural 1; kart §6]:
#   - Kayıt dosyalarından yalnız kart §6 aşama başına okuma listesi okunur (npz anahtar başına tembel; z, x̂, c, a, J ve diğer ölçüm alanları hiç açılmaz).
#     S-a: record_id, op_id, split, group_id, topology_id, attack_family, se_code.  S-b: ek olarak feasible, target_magnitude, dos_rate, rtu_lost.
#   - points.json tümüyle ayrıştırılır; ayrıştırma sırasında her öğeden yalnız op_id ve event_type tutulur (object_hook, generator/audit_leakage.py:130-135 emsali).
#   - Roller (kart §6): eğitim = 'stat' (K4 kesim noktaları yalnız eğitim S-b'den); doğrulama, kalibrasyon ve test = 'structural-check'. Test/cal dosyası başka rolle açılamaz.
#     points.json: 'structural-check', bölme başına bir erişim günlüğü satırı.
#   - Test/cal/val için hiçbir istatistik hesaplanmaz; target_magnitude yalnız dilim atamak ve (geçti/kaldı) ön koşul sınamak için kullanılır, çıktıya yazılmaz.
#     Hata iletilerinde test/cal/val için değer yoktur. Sayım dışında hiçbir sayısal özet yazılmaz.
# DURDURMA [kart §6, §8]: SourceDataDefect (çıkış 3: kaynak veri/ön koşul ihlali), ConsistencyDefect (4: iç tutarlılık = kod kusuru), LockMismatch (5: SHA/kilit uyuşmazlığı).
#   Hiçbir dosya yazılmaz ve --out oluşturulmaz. --out varsa (boş bile olsa) üretici yazmadan durur (kart §5).
# Veri çıktılarında zaman damgası yoktur (erişim günlüğü, rapor, manifest). npz, kart gereği np.savez_compressed ile yazılır; numpy üyeleri sabit tarihle (1980-01-01) yazar,
#   bu yüzden npz bayt düzeyinde de yeniden üretilebilirdir (kod sınaması npz SHA eşitliğini sınar).
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # AGENTS kural 7
sys.dont_write_bytecode = True
import re, json, hashlib, argparse, platform
from collections import Counter
import numpy as np

SCHEMA = 'strata_ids/1'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
CODE_REL = 'generator/strata_ids.py'
CARD_REL = 'on_kayit/Z1B_TANIM_KARTI.md'
CARD_SHA = '5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848'

SPLITS = ('train', 'val', 'cal', 'test')
ROLE_BY_SPLIT = {'train': 'stat', 'val': 'structural-check', 'cal': 'structural-check', 'test': 'structural-check'}      # kart §6 roller
TEST_ROLES = ('structural-check', 'count')                       # test/cal dosyası yalnız bu rollerle açılır
S_A_KEYS = ('record_id', 'op_id', 'split', 'group_id', 'topology_id', 'attack_family', 'se_code')               # kart §6 S-a okuma listesi
S_B_KEYS = S_A_KEYS + ('feasible', 'target_magnitude', 'dos_rate', 'rtu_lost')                                  # kart §6 S-b okuma listesi
GRAPH_KEYS = ('record_id',)                                      # kart §5a sıra: graf dosyasından yalnız record_id
POINT_KEYS = ('op_id', 'event_type')
EVENTS = ('none', 'drift', 'loadstep', 'n1')
STAGE_FAMILIES = {'a': ('clean',), 'b': ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')}
FAMILIES = ('clean', 'C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
K4_FAMILIES = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')       # kart §2 K4
BUS_LABEL_DEFINED = {f: (f != 'C1') for f in FAMILIES}           # kart §2 (Z1-c §3 aile kuralı): C1 için false
D1_RATES = (0.05, 0.10, 0.20, 0.30)                              # kart §6: tam eşitlik
D3_RATE = 0.10
EXPECTED_ROWS = {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}      # kart §6 (yalnız --groups all için sınanır)
EXPECTED_POINTS = 3600                                           # kart §6
D2_K_DEFAULT = {'ieee14': (1, 2)}                                # kart §6: IEEE14 {1, 2}; IEEE39 constants.json D2_K
SYSTEM_NB = {'ieee14': 14, 'ieee39': 39}
LOCK_KEY = {'a': 'static_a_files', 'b': 'static_b_files'}
COLUMNS = ('record_id', 'stage', 'split', 'group_id', 'band', 'topo', 'topology_id', 'family', 'mag_bin', 'dos_p', 'rtu_k', 'event', 'bus_label_defined')      # kart §5a sırası

class StrataDefect(Exception):
    exit_code = 2
class SourceDataDefect(StrataDefect):      # kart §6: ön koşul/kaynak veri kusuru; hiçbir şey yazılmaz, kullanıcıya gidilir
    exit_code = 3
class ConsistencyDefect(StrataDefect):     # iç tutarlılık ihlali = kod kusuru
    exit_code = 4
class LockMismatch(StrataDefect):          # fail-closed: kaynak/graf/points/kart SHA'sı kilitle uyuşmuyor ya da kilit eksik
    exit_code = 5

# ---------------------------------------------------------------- yardımcılar
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def _nc(p): return os.path.normcase(os.path.realpath(os.path.abspath(p)))

def jbytes(obj): return (json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')

def parse_int_list(s, what, rid):
    try: v = json.loads(str(s))
    except Exception: raise SourceDataDefect(f'{rid}: {what} JSON değil')
    if not isinstance(v, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in v): raise SourceDataDefect(f'{rid}: {what} tamsayı listesi değil')
    return v

def k4_cutpoints(pool):
    """Kart §3: q1, q2 = numpy.quantile(x, [1/3, 2/3], method='linear'), x float64. Döner (n, q1, q2)."""
    x = np.asarray(pool, np.float64)
    if x.ndim != 1 or x.size == 0 or not np.isfinite(x).all(): raise SourceDataDefect('K4 kesim noktası kaynağı boş ya da sonlu değil')
    q = np.quantile(x, [1 / 3, 2 / 3], method='linear')
    return int(x.size), float(q[0]), float(q[1])

def assign_bins(m, cuts):
    """Kart §3: mag_bin = int(numpy.searchsorted(numpy.array([q1, q2]), m, side='left')); 0 = m ≤ q1, 1 = q1 < m ≤ q2, 2 = m > q2 (eşitlik alt dilime)."""
    return np.searchsorted(np.array(cuts, np.float64), np.asarray(m, np.float64), side='left').astype(np.int8)

# ---------------------------------------------------------------- yapılandırma (sistem yerleşimi; yollar depo köküne göreli ya da mutlak)
def default_layout(system, repo=REPO):
    if system == 'ieee14':
        return dict(system=system, repo=repo, sa_dir='runs/static_a_0411896d', sb_dir='runs/static_b_0411896d', graph_dir='runs/ieee14_graph_v1',
                    points_main='runs/full_v1/points.json', points_ext='runs/full_v1_ext_1342feda/points.json',
                    root_lock='on_kayit/analiz_kumesi_kilidi_ieee14.json', sa_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json',
                    sb_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json', g_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json',
                    z1c_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json',
                    card=CARD_REL, card_sha=CARD_SHA, nb_expected=SYSTEM_NB[system], expected_rows=EXPECTED_ROWS[system], expected_points=EXPECTED_POINTS,
                    d2_k=D2_K_DEFAULT['ieee14'])
    if system == 'ieee39':
        v8 = '88d748d4'
        return dict(system=system, repo=repo, sa_dir=f'runs/ieee39_static_a_{v8}', sb_dir=f'runs/ieee39_static_b_{v8}', graph_dir=f'runs/ieee39_graph_v1_{v8}',
                    points_main='runs/ieee39_full_v1/points.json', points_ext='runs/ieee39_full_v1_ext_297bb456/points.json',
                    root_lock='on_kayit/analiz_kumesi_kilidi_ieee39.json', sa_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json',
                    sb_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json', g_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_{v8}.json',
                    z1c_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_{v8}.json',
                    card=CARD_REL, card_sha=CARD_SHA, nb_expected=SYSTEM_NB[system], expected_rows=EXPECTED_ROWS[system], expected_points=EXPECTED_POINTS,
                    d2_k=None)
    raise SystemExit(f'bilinmeyen sistem: {system}')

# ---------------------------------------------------------------- erişim günlüğü (bellekte; yalnız başarılı koşuda yazılır; zaman damgası yok)
class Reader:
    """Her açılan dosya: yol, SHA-256, rol, bölme, (npz/points için) okunan anahtarlar. Kayıt dosyasının rolü bölmeden belirlenir (ROLE_BY_SPLIT); graf dosyası her bölmede 'structural-check';
    test/cal başka rolle açılamaz."""
    def __init__(self, repo):
        self.repo = os.path.abspath(repo); self.entries = []; self.sha = {}
    def rel(self, p):
        p = os.path.abspath(p)
        return os.path.relpath(p, self.repo).replace(os.sep, '/') if (p == self.repo or p.startswith(self.repo + os.sep)) else p.replace(os.sep, '/')
    def hash(self, path):
        ap = os.path.abspath(path)
        if ap not in self.sha: self.sha[ap] = file_sha(path)
        return self.sha[ap]
    def log(self, path, role, split=None, keys=None):
        if split in ('test', 'cal') and role not in TEST_ROLES: raise RuntimeError(f'{split} bölmesi dosyası {role} rolüyle açılamaz: {path}')
        h = self.hash(path)
        e = dict(path=self.rel(path), sha256=h, role=role)
        if split is not None: e['split'] = split
        if keys is not None: e['keys'] = sorted(keys)
        self.entries.append(e)
        return h
    def npz(self, path, split, keys, allowed, locks, what, role=None):
        """locks: [(ad, kilitteki SHA ya da None)]; hepsi dosya SHA'sıyla eşit olmalı (fail-closed). Yalnız `keys` okunur."""
        bad = [k for k in keys if k not in allowed]
        if bad: raise RuntimeError(f'izin listesi dışı npz anahtarı istendi: {bad}')
        role = role or ROLE_BY_SPLIT[split]
        h = self.log(path, role, split, keys)
        for nm, ls in locks:
            if ls is None: raise LockMismatch(f'{what} {nm} kilidinde yok: {os.path.basename(path)}')
            if h != ls: raise LockMismatch(f'{what} SHA {nm} kilidindeki ile uyuşmuyor: {os.path.basename(path)}')
        with np.load(path, allow_pickle=False) as z:
            miss = [k for k in keys if k not in z.files]
            if miss: raise SourceDataDefect(f'{path}: eksik alanlar {miss}')
            return {k: z[k] for k in keys}
    def json_file(self, path, role):
        self.log(path, role)
        with open(path, encoding='utf-8') as f: return json.load(f)
    def log_text(self):
        return ''.join(json.dumps(e, ensure_ascii=False, sort_keys=True) + '\n' for e in self.entries)

# ---------------------------------------------------------------- yazma güvenliği
class OutDir:
    def __init__(self, path, repo, forbid):
        self.root = os.path.abspath(path); rr = os.path.abspath(repo)
        for fb in forbid:
            if _nc(self.root) == _nc(fb) or _nc(self.root).startswith(_nc(fb) + os.sep): raise SystemExit(f'--out kaynak klasör altında olamaz: {self.root}')
        ok_ = os.path.join(rr, 'on_kayit')
        if _nc(self.root) == _nc(ok_) or _nc(self.root).startswith(_nc(ok_) + os.sep): raise SystemExit(f'--out on_kayit altında olamaz: {self.root}')
        if _nc(self.root) == _nc(rr) or _nc(rr).startswith(_nc(self.root) + os.sep): raise SystemExit(f'--out depo kökü ya da üst klasörü olamaz: {self.root}')
        self.check_absent()
    def check_absent(self):
        if os.path.exists(self.root): raise SystemExit(f'--out mevcut, üretici yazmadan durdu (kart §5): {self.root}')
    def prepare(self): self.check_absent(); os.makedirs(self.root, exist_ok=False)
    def path(self, name):
        p = os.path.abspath(os.path.join(self.root, name))
        if not p.startswith(self.root + os.sep): raise RuntimeError(f'--out dışına yazma girişimi: {p}')
        return p

# ---------------------------------------------------------------- sabitler ve points
class Ctx:
    """constants.json'dan yalnız: NB, LINE_IDX, D2_K, group_splits, group_band."""
    def __init__(self, c, nb_expected, d2_k_layout):
        self.NB = int(c['NB'])
        if nb_expected is not None and self.NB != nb_expected: raise SourceDataDefect(f'NB {self.NB} != {nb_expected}')
        self.line_idx = [str(x) for x in c['LINE_IDX']]
        self.group_splits = {int(k): v for k, v in c['group_splits'].items()}; self.group_band = {int(k): int(v) for k, v in c['group_band'].items()}
        if set(self.group_splits) != set(self.group_band): raise SourceDataDefect('group_splits ve group_band grup kümeleri aynı değil')
        if set(self.group_splits.values()) - set(SPLITS): raise SourceDataDefect('group_splits geçersiz bölme değeri içeriyor')
        if set(self.group_band.values()) - {0, 1, 2}: raise SourceDataDefect('group_band değerleri {0, 1, 2} dışında')
        k = d2_k_layout if d2_k_layout is not None else c.get('D2_K')
        if k is None: raise SourceDataDefect('D2 k kümesi yok (constants.json D2_K)')
        self.d2_k = tuple(sorted(int(x) for x in k))
        self.topo_ok = {'base'} | {f'n1:{x}' for x in self.line_idx}

def load_points(rd, layout, R, man_a, lock_root):
    """Kart §2 K6: iki points.json dosyası tümüyle ayrıştırılır; her öğeden yalnız op_id ve event_type tutulur (object_hook). SHA bağı: S-a manifest points_sha_main/ext ve ana kilit."""
    events = {}; shas = {}
    def hook(d):
        if 'op_id' in d: return {'op_id': d['op_id'], 'event_type': d.get('event_type')}       # durum alanları (th, V, pg, qg, slack_*, h_true, ...) ayrıştırmada atılır
        return d
    for nm, mkey in (('points_main', 'points_sha_main'), ('points_ext', 'points_sha_ext')):
        p = R(layout[nm]); rel = rd.rel(p)
        if not os.path.exists(p): raise SourceDataDefect(f'dosya yok: {p}')
        h = rd.hash(p)
        for s in SPLITS: rd.log(p, 'structural-check', s, POINT_KEYS)        # kart §2 rol: bölme başına bir erişim günlüğü satırı
        if mkey not in man_a: raise LockMismatch(f'S-a manifest\'te {mkey} yok')
        if h != man_a[mkey]: raise LockMismatch(f'{rel} SHA S-a manifest {mkey} ile uyuşmuyor')
        ls = (lock_root.get('sha256') or {}).get(rel)
        if ls is None: raise LockMismatch(f'{rel} ana kilitte yok')
        if h != ls: raise LockMismatch(f'{rel} SHA ana kilitteki ile uyuşmuyor')
        shas[rel] = h
        with open(p, encoding='utf-8') as f: obj = json.load(f, object_hook=hook)
        pts = obj.get('points') if isinstance(obj, dict) else None
        if not isinstance(pts, list): raise SourceDataDefect(f'{rel}: "points" listesi yok')
        for q in pts:
            if not isinstance(q, dict) or set(q) != set(POINT_KEYS) or not isinstance(q['op_id'], str): raise SourceDataDefect(f'{rel}: points öğesi op_id/event_type biçiminde değil')
            if q['event_type'] not in EVENTS: raise SourceDataDefect(f'{rel}: geçersiz event_type')
            if q['op_id'] in events: raise SourceDataDefect(f'{rel}: yinelenen op_id (birleşimde) {q["op_id"]}')
            events[q['op_id']] = q['event_type']
    if len(events) != layout['expected_points']: raise SourceDataDefect(f'points birleşiminde {len(events)} öğe, beklenen {layout["expected_points"]}')
    n_man = man_a.get('n_points', (man_a.get('layout') or {}).get('n_points'))
    if n_man != layout['expected_points']: raise SourceDataDefect(f'S-a manifest n_points {n_man} != {layout["expected_points"]}')
    return events, shas

# ---------------------------------------------------------------- grup okuma ve ön koşullar
def read_group(rd, ctx, events, stage, gid, split, src_path, graph_path, locks_src, locks_graph):
    """Bir (aşama, grup) dosyasını okur, §6 ön koşullarını sınar ve satır kümesi için sütunları kurar. Döner (sütunlar, mag, pool);
    mag: satır kümesi için float64 (K4 dışında NaN), pool: yalnız EĞİTİM S-b için K4 aile + sonlu target_magnitude (satır kümesi/se_code/feasible süzgeci yok), diğer bölmelerde None."""
    keys = S_A_KEYS if stage == 'a' else S_B_KEYS
    A = rd.npz(src_path, split, keys, keys, locks_src, 'kaynak grup dosyası')
    n = len(A['record_id'])
    for k in keys:
        if len(A[k]) != n: raise SourceDataDefect(f'{src_path}: {k} uzunluğu uyuşmuyor')
    for k in ('record_id', 'op_id', 'split', 'topology_id', 'attack_family', 'se_code') + (('rtu_lost',) if stage == 'b' else ()):
        if A[k].dtype.kind != 'U': raise SourceDataDefect(f'{src_path}: {k} <U dizisi değil')
    if len(set(A['record_id'].tolist())) != n: raise SourceDataDefect(f'{src_path}: yinelenen record_id')
    if set(A['split'].tolist()) - {split}: raise SourceDataDefect(f'{src_path}: kayıt split değerleri grup bölmesiyle ({split}) uyuşmuyor')
    if n and (A['group_id'] != gid).any(): raise SourceDataDefect(f'{src_path}: group_id grup {gid} ile uyuşmuyor')
    for r, o in zip(A['record_id'].tolist(), A['op_id'].tolist()):
        p = str(r).split(':')
        if len(p) < 2 or p[0] != stage or not p[1].startswith(f'g{gid}_') or not str(o).startswith(f'g{gid}_'): raise SourceDataDefect(f'{src_path}: record_id/op_id grubu ya da aşaması dosyayla uyuşmuyor ({r})')
    fam_all = A['attack_family']
    if stage == 'a' and (fam_all != 'clean').any(): raise SourceDataDefect(f'{src_path}: S-a dosyasında attack_family clean değil')
    ok = A['se_code'] == 'ok'
    keep = ok if stage == 'a' else (ok & (A['feasible'] == 1))                 # kart §5 satır kümesi
    sel = np.flatnonzero(keep); ns = len(sel)
    # --- K4 kesim noktası havuzu (kart §3): yalnız eğitim S-b; K4 ailesi ∧ sonlu target_magnitude; feasible/se_code süzgeci yok
    pool = None
    if stage == 'b' and split == 'train':
        tm_all = np.asarray(A['target_magnitude'], np.float64)
        pool = tm_all[np.isin(fam_all, K4_FAMILIES) & np.isfinite(tm_all)].copy()
    # --- graf dosyası: satır kümesi record_id sırası bit düzeyinde aynı (kart §5a)
    G = rd.npz(graph_path, split, GRAPH_KEYS, GRAPH_KEYS, locks_graph, 'graf kayıt dosyası', role='structural-check')
    gr = G['record_id']; src_ids = A['record_id'][sel]
    if gr.ndim != 1 or gr.dtype.kind != 'U': raise SourceDataDefect(f'{graph_path}: record_id <U dizisi değil')
    if gr.shape != src_ids.shape or not np.array_equal(gr.astype(str), src_ids.astype(str)):
        raise SourceDataDefect(f'{src_path}: satır kümesi graf kayıt dosyasıyla uyuşmuyor ({ns} satır, graf {len(gr)})')
    # --- kart §6 ön koşulları: HER kayıt için (satır kümesi dışındakiler dahil); yalnız target_magnitude sınaması satır kümesindedir (kart §6:197)
    rid_all = A['record_id']
    for f in np.unique(fam_all).tolist():
        if f not in STAGE_FAMILIES[stage]: raise SourceDataDefect(f'{src_path}: S-{stage} dosyasında beklenmeyen aile {f!r}')
    topo_all = A['topology_id']
    for t in np.unique(topo_all).tolist():
        if t not in ctx.topo_ok: raise SourceDataDefect(f'{src_path}: geçersiz topology_id {t!r}')
    n1_all = topo_all != 'base'
    ev_all = []
    for o, r in zip(A['op_id'].tolist(), rid_all.tolist()):
        if o not in events: raise SourceDataDefect(f'{src_path}: op_id points birleşiminde yok ({r})')
        ev_all.append(events[o])
    ev_all = np.array(ev_all, dtype='<U8')
    if ((ev_all == 'n1') != n1_all).any(): raise SourceDataDefect(f'{src_path}: event_type = n1 ⇔ topology_id ≠ base ihlali')
    dos_all = np.full(n, np.nan, np.float64); rtu_all = np.full(n, -1, np.int8)
    if stage == 'b':
        dr = np.asarray(A['dos_rate'], np.float64); rl = A['rtu_lost']
        d1 = fam_all == 'D1'; d3 = fam_all == 'D3'; oth = ~(d1 | d3)
        if d1.any() and not np.isin(dr[d1], D1_RATES).all(): raise SourceDataDefect(f'{src_path}: D1 dos_rate {D1_RATES} kümesinde değil')
        if d3.any() and not (dr[d3] == D3_RATE).all(): raise SourceDataDefect(f'{src_path}: D3 dos_rate 0.10 değil')
        if oth.any() and not np.isnan(dr[oth]).all(): raise SourceDataDefect(f'{src_path}: D1/D3 dışında dos_rate NaN değil')
        dos_all[d1] = dr[d1]
        d2 = fam_all == 'D2'
        if (~d2).any() and (rl[~d2] != '[]').any(): raise SourceDataDefect(f'{src_path}: D2 dışında rtu_lost \'[]\' değil')
        for i in np.flatnonzero(d2).tolist():
            v = parse_int_list(rl[i], 'rtu_lost', rid_all[i])
            if len(set(v)) != len(v) or any(x < 0 or x >= ctx.NB for x in v) or len(v) not in ctx.d2_k: raise SourceDataDefect(f'{src_path}: D2 rtu_lost geçersiz (yinelenen/aralık dışı/uzunluk) ({rid_all[i]})')
            rtu_all[i] = len(v)
    # --- çıktı sütunları: satır kümesinden
    fam = fam_all[sel]; topology = topo_all[sel]; topo = np.where(topology == 'base', 'base', 'n1').astype('<U4'); ev = ev_all[sel]
    dos_p = dos_all[sel]; rtu_k = rtu_all[sel]; mag = np.full(ns, np.nan, np.float64)
    if stage == 'b':
        tm = np.asarray(A['target_magnitude'], np.float64)[sel]
        k4 = np.isin(fam, K4_FAMILIES)
        if k4.any() and not (np.isfinite(tm[k4]).all() and (tm[k4] > 0).all()): raise SourceDataDefect(f'{src_path}: K4 ailelerinde target_magnitude sonlu ve > 0 değil')
        if (~k4).any() and not np.isnan(tm[~k4]).all(): raise SourceDataDefect(f'{src_path}: C1/D1/D2 kayıtlarında target_magnitude NaN değil')
        mag[k4] = tm[k4]
    cols = dict(record_id=src_ids, stage=np.full(ns, 's' + stage, dtype='<U2'), split=np.full(ns, split, dtype='<U5'), group_id=np.full(ns, gid, np.int64),
                band=np.full(ns, ctx.group_band[gid], np.int64), topo=topo, topology_id=topology, family=fam.astype('<U5'),
                dos_p=dos_p, rtu_k=rtu_k, event=ev, bus_label_defined=np.array([BUS_LABEL_DEFINED[f] for f in fam.tolist()], bool))
    return cols, mag, pool, dict(n_source=n, n_rows=ns)

def select_groups(spec, group_splits):
    gs = dict(group_splits)
    if spec == 'all': return sorted(gs)
    if spec == 'train': return sorted(g for g, s in gs.items() if s == 'train')
    try: ids = [int(x) for x in str(spec).split(',') if x.strip() != '']
    except ValueError: raise SourceDataDefect(f'geçersiz --groups: {spec}')
    bad = [g for g in ids if g not in gs]
    if bad: raise SourceDataDefect(f'constants.json grup listesinde olmayan grup: {bad}')
    return sorted(set(ids))

def finalize_group(cols, mag, cuts):
    """mag_bin atar; ham target_magnitude burada yok edilir (çıktıya yazılmaz)."""
    n = len(cols['record_id']); mb = np.full(n, -1, np.int8)
    k4 = np.isin(cols['family'], K4_FAMILIES)
    if k4.any(): mb[k4] = assign_bins(mag[k4], cuts)
    cols = dict(cols); cols['mag_bin'] = mb
    return cols

# ---------------------------------------------------------------- koşu
def run_strata(layout, out, groups='all', log=print):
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
    for nm in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock', 'z1c_lock'):
        p = R(layout[nm])
        if not os.path.exists(p): raise LockMismatch(f'kilit yok: {layout[nm]}')
        lock[nm] = rd.json_file(p, 'lock'); lock_sha[rd.rel(p)] = rd.sha[os.path.abspath(p)]
    for nm, d, key in (('sa_lock', sa_dir, 'a'), ('sb_lock', sb_dir, 'b')):
        L = lock[nm]
        if os.path.basename(str(L.get('run_dir', '')).rstrip('/')) != os.path.basename(d.rstrip(os.sep + '/')): raise LockMismatch(f"kilit run_dir ({L.get('run_dir')}) kaynak klasörle ({d}) uyuşmuyor")
        if not isinstance(L.get(LOCK_KEY[key]), dict): raise LockMismatch(f'{nm}: {LOCK_KEY[key]} yok')
    Lg = lock['g_lock']
    if os.path.basename(str(Lg.get('graph_dir', '')).rstrip('/')) != os.path.basename(graph_dir.rstrip(os.sep + '/')): raise LockMismatch(f"G kilidi graph_dir ({Lg.get('graph_dir')}) graf klasörüyle ({graph_dir}) uyuşmuyor")
    if not isinstance(Lg.get('graph_files'), dict): raise LockMismatch('G kilidinde graph_files yok')
    for nm, key in (('root_lock', 'root_lock_sha'), ('sa_lock', 'sa_lock_sha'), ('sb_lock', 'sb_lock_sha')):       # G kilidi kayıtlı kilit SHA'ları (varsa) diskle aynı
        if key in Lg and Lg[key] != rd.sha[os.path.abspath(R(layout[nm]))]: raise LockMismatch(f'G kilidindeki {key} diskle uyuşmuyor')
    Lz = lock['z1c_lock']
    if Lz.get('package') != 'Z1c' or Lz.get('system') != layout['system']: raise LockMismatch('Z1c kilidi paket/sistem uyuşmuyor')
    if not isinstance(Lz.get('source_files'), dict) or not isinstance(Lz.get('graph_record_files'), dict) or not isinstance(Lz.get('lock_files'), dict): raise LockMismatch('Z1c kilidinde source_files/graph_record_files/lock_files yok')
    for nm in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock'):                   # Z1c kilidinin kayıtlı kilit SHA'ları diskle aynı
        rel = rd.rel(R(layout[nm]))
        if Lz['lock_files'].get(rel) != rd.sha[os.path.abspath(R(layout[nm]))]: raise LockMismatch(f'Z1c kilidindeki {rel} SHA diskle/uyuşmuyor ya da yok')
    locked_src = {'a': lock['sa_lock'][LOCK_KEY['a']], 'b': lock['sb_lock'][LOCK_KEY['b']]}
    locked_graph = Lg['graph_files']
    # --- constants.json (S-b koşu klasöründen; SHA'sı Sb ek kilidinde) ve S-a manifest (SHA'sı Sa ek kilidinde)
    cpath = os.path.join(sb_dir, 'constants.json'); consts = rd.json_file(cpath, 'constants')
    if locked_src['b'].get('constants.json') is None: raise LockMismatch('constants.json Sb kilidinde yok')
    if locked_src['b']['constants.json'] != rd.sha[os.path.abspath(cpath)]: raise LockMismatch('constants.json SHA S-b kilidindeki ile uyuşmuyor')
    mpath = os.path.join(sa_dir, 'manifest.json'); man_a = rd.json_file(mpath, 'manifest')
    if locked_src['a'].get('manifest.json') is None: raise LockMismatch('S-a manifest Sa kilidinde yok')
    if locked_src['a']['manifest.json'] != rd.sha[os.path.abspath(mpath)]: raise LockMismatch('S-a manifest SHA Sa kilidindeki ile uyuşmuyor')
    ctx = Ctx(consts, layout.get('nb_expected'), layout.get('d2_k'))
    events, points_sha = load_points(rd, layout, R, man_a, lock['root_lock'])
    gids = select_groups(groups, ctx.group_splits)
    if not any(ctx.group_splits[g] == 'train' for g in gids): raise SourceDataDefect('seçilen gruplarda eğitim grubu yok: K4 kesim noktası hesaplanamaz')
    # --- okuma: önce YALNIZ eğitim grupları (kesim noktaları), sonra diğer bölmeler (dilim ataması)
    def paths(stage, gid):
        nm = f'records_g{gid}.npz'; gm = f'graph_records_s{stage}_g{gid}.npz'
        sp = os.path.join(sa_dir if stage == 'a' else sb_dir, nm); gp = os.path.join(graph_dir, gm)
        for p in (sp, gp):
            if not os.path.exists(p): raise SourceDataDefect(f'dosya yok: {p}')
        lsrc = [('Sa/Sb', locked_src[stage].get(nm)), ('Z1c', Lz['source_files'].get(rd.rel(sp)))]
        lgr = [('G', locked_graph.get(gm)), ('Z1c', Lz['graph_record_files'].get(rd.rel(gp)))]
        return sp, gp, lsrc, lgr
    results = {}; held = {}; pool_parts = []; rowstats = {}
    for gid in [g for g in gids if ctx.group_splits[g] == 'train']:
        for stage in ('a', 'b'):
            sp, gp, lsrc, lgr = paths(stage, gid)
            cols, mag, pool, rs = read_group(rd, ctx, events, stage, gid, 'train', sp, gp, lsrc, lgr)
            held[(stage, gid)] = (cols, mag); rowstats.setdefault(stage, {}).setdefault('train', dict(n_source=0, n_rows=0))
            for k in rs: rowstats[stage]['train'][k] += rs[k]
            if pool is not None: pool_parts.append(pool)
            log(f'[{layout["system"]} S-{stage} g{gid} train] {rs["n_rows"]} satır')
    n_k4, q1, q2 = k4_cutpoints(np.concatenate(pool_parts) if pool_parts else np.zeros(0))       # kart §3: yalnız eğitim dosyalarından
    cuts = (q1, q2)
    if not q1 <= q2: raise ConsistencyDefect('q1 > q2')
    for key, (cols, mag) in held.items(): results[key] = finalize_group(cols, mag, cuts)
    del held
    for gid in [g for g in gids if ctx.group_splits[g] != 'train']:
        split = ctx.group_splits[gid]
        for stage in ('a', 'b'):
            sp, gp, lsrc, lgr = paths(stage, gid)
            cols, mag, pool, rs = read_group(rd, ctx, events, stage, gid, split, sp, gp, lsrc, lgr)
            results[(stage, gid)] = finalize_group(cols, mag, cuts); del mag      # ham büyüklük burada biter
            rowstats.setdefault(stage, {}).setdefault(split, dict(n_source=0, n_rows=0))
            for k in rs: rowstats[stage][split][k] += rs[k]
            log(f'[{layout["system"]} S-{stage} g{gid} {split}] {rs["n_rows"]} satır')
    for stage in rowstats:
        for sp_ in rowstats[stage].values(): sp_['n_excluded'] = sp_['n_source'] - sp_['n_rows']
    # --- tablo: önce sa, sonra sb; group_id artan; grup içinde kaynak sırası (kart §5a)
    order = [(s, g) for s in ('a', 'b') for g in gids]
    tab = {c: np.concatenate([results[k][c] for k in order]) for c in COLUMNS}
    dt = dict(record_id=None, stage='<U2', split='<U5', group_id=np.int64, band=np.int64, topo='<U4', topology_id=None, family='<U5', mag_bin=np.int8, dos_p=np.float64, rtu_k=np.int8, event='<U8', bus_label_defined=np.bool_)
    for c in COLUMNS:
        if dt[c] is not None and tab[c].dtype != np.dtype(dt[c]): raise ConsistencyDefect(f'{c} dtype {tab[c].dtype} != {dt[c]}')
        if dt[c] is None and tab[c].dtype.kind != 'U': raise ConsistencyDefect(f'{c} <U değil')
    N = len(tab['record_id'])
    if any(len(tab[c]) != N for c in COLUMNS): raise ConsistencyDefect('sütun uzunlukları eşit değil')
    if len(set(tab['record_id'].tolist())) != N: raise SourceDataDefect('record_id tablo genelinde yinelenen')
    if ((tab['mag_bin'] >= 0) != np.isin(tab['family'], K4_FAMILIES)).any() or not np.isin(tab['mag_bin'], (-1, 0, 1, 2)).all(): raise ConsistencyDefect('mag_bin yalnız K4 ailelerinde ve {0,1,2} olmalı')
    exp = layout.get('expected_rows')
    rows_total = {f'S-{s}': sum(v['n_rows'] for v in rowstats[s].values()) for s in sorted(rowstats)}
    if groups == 'all' and exp:
        got = {s: sum(v['n_rows'] for v in rowstats[s].values()) for s in rowstats}
        if got != exp: raise SourceDataDefect(f'kart §6 beklenen satır sayıları {exp}, bulunan {got}')
    # --- §5b sayımlar (yalnız sıfır olmayan hücreler)
    cnt = Counter(zip(tab['split'].tolist(), tab['stage'].tolist(), tab['band'].tolist(), tab['topo'].tolist(), tab['family'].tolist(), tab['mag_bin'].tolist(),
                      [None if x != x else float(x) for x in tab['dos_p'].tolist()], tab['rtu_k'].tolist(), tab['event'].tolist()))
    key_order = sorted(cnt, key=lambda k: (SPLITS.index(k[0]), k[1], k[2], k[3], FAMILIES.index(k[4]), k[5], -1.0 if k[6] is None else k[6], k[7], EVENTS.index(k[8])))
    l3 = Counter(zip(tab['topology_id'].tolist(), tab['family'].tolist(), tab['split'].tolist()))
    counts = dict(columns=['split', 'stage', 'K1_band', 'K2_topo', 'K3_family', 'K4_mag_bin', 'K5_dos_p', 'K5_rtu_k', 'K6_event', 'n'], rows=[list(k) + [cnt[k]] for k in key_order],
                  rule='her (split, stage, K1, K2, K3, K4, K5, K6) için kayıt sayısı; yalnız sıfır olmayan hücreler; K4 = -1 ve K5 = null/-1 tanımsız; kart §5b')
    l3rows = sorted(l3, key=lambda k: (k[0], FAMILIES.index(k[1]), SPLITS.index(k[2])))
    counts_l3 = dict(columns=['topology_id', 'K3_family', 'split', 'n'], rows=[list(k) + [l3[k]] for k in l3rows], rule='L3 adayları: topology_id × K3 × bölme; kart §5b')
    if sum(r[-1] for r in counts['rows']) != N or sum(r[-1] for r in counts_l3['rows']) != N: raise ConsistencyDefect('sayım toplamı satır sayısıyla uyuşmuyor')
    src_rec = {rd.rel(os.path.join(sa_dir if s == 'a' else sb_dir, f'records_g{g}.npz')): rd.hash(os.path.join(sa_dir if s == 'a' else sb_dir, f'records_g{g}.npz')) for s in ('a', 'b') for g in gids}
    gr_rec = {rd.rel(os.path.join(graph_dir, f'graph_records_s{s}_g{g}.npz')): rd.hash(os.path.join(graph_dir, f'graph_records_s{s}_g{g}.npz')) for s in ('a', 'b') for g in gids}
    report = dict(schema=SCHEMA, system=layout['system'], groups_spec=groups, group_ids=gids, card_file=CARD_REL, card_sha256=csha,
                  k4=dict(source='split = train S-b kayıtları; attack_family ∈ K4_families ∧ target_magnitude sonlu; feasible/se_code süzgeci yok; bütün K4 aileleri birlikte havuzlanır (kart §3)',
                          K4_families=list(K4_FAMILIES), quantile="numpy.quantile(x, [1/3, 2/3], method='linear'), x float64", assignment="int(numpy.searchsorted(numpy.array([q1, q2]), m, side='left')); eşitlik alt dilime; tanımsız −1",
                          n=n_k4, q1_hex=float(q1).hex(), q2_hex=float(q2).hex(), numpy_version=np.__version__),
                  rows={f'S-{s}': dict(sorted(v.items())) for s, v in sorted(rowstats.items())}, rows_total=rows_total, n_table_rows=N,
                  preconditions=dict(passed=True, row_counts_checked=bool(groups == 'all' and exp), expected_rows=exp if groups == 'all' else None, points_union_n=len(events), points_expected=layout['expected_points'],
                                     note='kart §6 ön koşullarının hepsi sağlandı (aksi koşuyu durdurur ve hiçbir şey yazılmaz)'),
                  source_sha256=dict(card=csha, locks=dict(sorted(lock_sha.items())), constants=rd.sha[os.path.abspath(cpath)], sa_manifest=rd.sha[os.path.abspath(mpath)],
                                     points=dict(sorted(points_sha.items())), records=dict(sorted(src_rec.items())), graph_records=dict(sorted(gr_rec.items()))),
                  counts=counts, counts_l3=counts_l3,
                  hygiene=dict(test_cal_val_statistics='yalnız sayım ve geçti/kaldı; target_magnitude yalnız dilim atamak için okundu, yazılmadı', k4_cutpoints_source='yalnız eğitim (stat)',
                               record_reads=dict(S_a=list(S_A_KEYS), S_b=list(S_B_KEYS), graph=list(GRAPH_KEYS), points=list(POINT_KEYS), role_by_split=ROLE_BY_SPLIT)))
    # --- yazma aşaması
    od.prepare()
    np.savez_compressed(od.path('strata_ids.npz'), allow_pickle=False, **{c: tab[c] for c in COLUMNS})       # kart §5a: sütun sırası = COLUMNS
    for fn, obj in (('report.json', report),):
        with open(od.path(fn), 'wb') as f: f.write(jbytes(obj))
    with open(od.path('access_log.jsonl'), 'w', encoding='utf-8', newline='\n') as f: f.write(rd.log_text())
    files = {fn: file_sha(od.path(fn)) for fn in sorted(os.listdir(od.root)) if fn != 'manifest.json'}
    man = dict(schema=SCHEMA, system=layout['system'], code_file=CODE_REL, code_sha256=file_sha(os.path.abspath(__file__)), card_file=CARD_REL, card_sha256=csha,
               groups_spec=groups, group_ids=gids, columns=list(COLUMNS), files=files, n_table_rows=N, source_files=dict(sorted(src_rec.items())), graph_record_files=dict(sorted(gr_rec.items())),
               points_files=dict(sorted(points_sha.items())), constants_sha256=rd.sha[os.path.abspath(cpath)], sa_manifest_sha256=rd.sha[os.path.abspath(mpath)], locks=dict(sorted(lock_sha.items())),
               numpy=np.__version__, python=platform.python_version(), blas_env={k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')},
               access_log_entries=len(rd.entries))
    with open(od.path('manifest.json'), 'wb') as f: f.write(jbytes(man))
    return report

def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-b değerlendirme katmanları kimlik tablosu üreticisi')
    ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39'])
    ap.add_argument('--out', required=True)
    ap.add_argument('--groups', default='all', help='all | virgülle grup listesi (yalnız kod sınaması için; asıl koşu all)')
    a = ap.parse_args(argv)
    out = a.out if os.path.isabs(a.out) else os.path.join(REPO, a.out)
    try: rep = run_strata(default_layout(a.system), out, a.groups)
    except StrataDefect as e:
        print(f'DURDU [{type(e).__name__}]: {e}', file=sys.stderr); return e.exit_code
    print(json.dumps(dict(system=a.system, groups=a.groups, rows_total=rep['rows_total'], k4_n=rep['k4']['n'], k4_q1_hex=rep['k4']['q1_hex'], k4_q2_hex=rep['k4']['q2_hex']), ensure_ascii=False))
    return 0

if __name__ == '__main__':
    sys.exit(main())
