# Z1-a sızıntı ve yakın-kopya denetimi (plan_taslak/ZENGINLESTIRME_PLANI_Z1.md v0.2.1, §1 Z1-a; kararlar A-Z1…A-Z10 [K, 12 Kasım 2026]).
#   python leakage_audit.py --system {ieee14,ieee39} --out runs/<sistem>_leakage_v1 [--groups train|all|0,1,5]
# Göreli yollar (--out dahil) depo köküne göre çözülür. TDS yoktur; yalnız mevcut kayıtlardan kimlik ve üretim girdisi okunur.
#
# TEST HİJYENİ [K, AGENTS kural 1; plan §0 ve §1 Z1-a]:
#   - Test ve kalibrasyon kayıt dosyaları (records_g*.npz) yalnız 'structural-check' rolüyle açılır; NpzFile anahtar başına tembel okur ve
#     yalnız KIMLIK_ANAHTARLARI okunur (record_id, op_id, group_id, split, seed_key, parent_record_id, topology_id). Ölçüm/kâhin alanları
#     (z, sigma, x_hat, r, r_N, J, z_clean, h_true, x_true, a, c, ...) hiçbir bölmede ve hiçbir yolda okunmaz; AçıcıGünlük bunu zorlar.
#   - points.json: türetilmiş durum alanları (th, V, pg, qg, slack_p, slack_q, h_true, ...) JSON ayrıştırıcısı tarafından AYRIŞTIRILIR
#     (dosya tek parça JSON'dur) ama object_pairs_hook içinde hemen atılır; hiçbiri bir değişkene bağlanmaz, kullanılmaz ya da tutulmaz
#     (YALNIZ izin listesindeki anahtarlar tutulur). Test satırlarında (otorite bölmesi 'test', satır etiketi 'test' ya da grup bilinmiyorsa)
#     yalnız kimlik anahtarları tutulur (alpha, lj, pv, u dahil hiçbir üretim girdisi tutulmaz: A-Z6); A-Z6 koruması satır etiketine değil
#     bölme dosyalarındaki otorite bölmesine dayanır. Kalibrasyonda alpha/lj/pv yalnız çapa satırlarında ve yalnız denetim 2 için tutulur.
#   - Test için hiçbir mesafe ya da istatistik hesaplanmaz; yalnız sayım ve kimlik eşleşmesi. Test α/lj değerleri bölme dosyasında bulunur,
#     ayrıştırılır ve hemen atılır (tutulmaz).
#   - S-b parametreleri: attack_log.jsonl'den yalnız record_id okunur (satırın başındaki anahtar; düzenli ifade). seed_key, parent_record_id,
#     topology_id attack_log'da YOKTUR; yalnız kayıt npz'sindedir ve yukarıdaki anahtar-süzgeçli okumayla alınır.
# Yazma güvenliği: --out var ve boş değilse reddedilir; hiçbir şey --out dışına yazılmaz. Veri çıktılarında zaman damgası yoktur.
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # AGENTS kural 7
sys.dont_write_bytecode = True
import re, json, math, ast, hashlib, argparse, platform, collections
import numpy as np

SCHEMA = 'leakage_audit/1'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
CODE_REL = 'generator/leakage_audit.py'

# ---------------------------------------------------------------- sabitler (sonuca bakılarak değiştirilmez; koşu kartında dondurulur)
NEAR_PCTL = 1.0            # [A-Z1] eşik: eğitimde gruplar arası en yakın komşu mesafesinin 1. yüzdeliği (np.percentile, 'linear')
NEAR_RATE = 0.01           # [A-Z1] eğitim içi beklenen eşik altı oranı (yüzdelik tanımı gereği %1)
BINOM_ALPHA = 0.01         # [Ö; planda yok] denetim 2 geçti/kaldı ölçütü: tek yönlü kesin binom p >= BINOM_ALPHA. Kartta sabitlenmelidir.
SPLITS = ('train', 'val', 'cal', 'test')
NONTEST = ('train', 'val', 'cal')
HYGIENE_ROLES = ('count', 'structural-check')          # test/cal kayıt dosyası yalnız bu rollerle açılır
NPZ_KEYS_ALLOWED = ('record_id', 'op_id', 'group_id', 'split', 'seed_key', 'parent_record_id', 'topology_id')
POINT_ID_KEYS = ('op_id', 'group_id', 'dispatch_id', 'band', 'split', 'parent_id', 'event_type')
POINT_VEC_KEYS = ('alpha', 'lj', 'pv')                 # yalnız test dışı çapalarda ve yalnız denetim 2 için
POINT_ALLOW = frozenset(POINT_ID_KEYS) | frozenset(POINT_VEC_KEYS)
POINT_FORBIDDEN = ('th', 'V', 'pg', 'qg', 'slack_p', 'slack_q', 'h_true')    # hiçbir bölmede okunmaz (kod sınaması bunu doğrular)

# ---------------------------------------------------------------- sistem yerleşimi (depo köküne göreli)
def default_layout(system, repo=REPO):
    if system == 'ieee14':
        return dict(system='ieee14', repo=repo,
                    points=['runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json'],
                    split_files=['runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json'],
                    sa_dir='runs/static_a_0411896d', sb_dir='runs/static_b_0411896d',
                    locks=['on_kayit/analiz_kumesi_kilidi_ieee14.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json',
                           'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json'],
                    sa_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', sb_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json',
                    pool_code='generator/static_core.py', pool_func='magnitude_pool', pool_sha_key='static_core_sha',
                    graph_dir='runs/ieee14_graph_v1', graph_code='generator/export_graph.py',
                    m1_dir='runs/m1_dsa_v1', m1_code='generator/m1a_dsa.py')
    if system == 'ieee39':
        v8 = '88d748d4'
        return dict(system='ieee39', repo=repo,
                    points=['runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json'],
                    split_files=['on_kayit/split_assignment_ieee39.json', 'on_kayit/split_assignment_ieee39_ext.json'],
                    sa_dir='runs/ieee39_static_a_' + v8, sb_dir='runs/ieee39_static_b_' + v8,
                    locks=['on_kayit/analiz_kumesi_kilidi_ieee39.json', f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json',
                           f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json', f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_{v8}.json'],
                    sa_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json', sb_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json',
                    pool_code='generator/static_core39.py', pool_func='magnitude_pool', pool_sha_key='static_core39_sha',
                    graph_dir='runs/ieee39_graph_v1_' + v8, graph_code='generator/export_graph.py',
                    m1_dir=None, m1_code=None)
    raise SystemExit(f'bilinmeyen sistem: {system}')

# ---------------------------------------------------------------- yardımcılar
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def text_sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()

def exact_binom_sf(k, n, p):
    """P(X >= k), X ~ Binom(n, p): tek yönlü kesin test p-değeri (H1: oran > p). Logaritma uzayında kesin toplam."""
    if k <= 0: return 1.0
    if k > n: return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    t = [math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq) for i in range(k, n + 1)]
    return float(min(1.0, math.fsum(t)))

def _nc(p): return os.path.normcase(os.path.abspath(p)).lower()

class Out:
    """--out klasörü: var ve boş değilse reddedilir; yazmalar yalnız bu kökün altına gider. forbid: kaynak klasörler (altında --out olamaz; büyük/küçük harf duyarsız)."""
    def __init__(self, path, repo, forbid=()):
        self.root = os.path.abspath(path)
        for fb in forbid:
            if _nc(self.root) == _nc(fb) or _nc(self.root).startswith(_nc(fb) + os.sep): raise SystemExit(f'--out kaynak klasör altında olamaz: {self.root}')
        if os.path.exists(self.root) and (not os.path.isdir(self.root) or os.listdir(self.root)):
            raise SystemExit(f'--out mevcut ve boş değil, reddedildi: {self.root}')
        rr = os.path.abspath(repo)
        bad = [os.path.join(rr, 'on_kayit')]
        for b in bad:
            if _nc(self.root) == _nc(b) or _nc(self.root).startswith(_nc(b) + os.sep): raise SystemExit(f'--out on_kayit altında olamaz: {self.root}')
        if self.root == rr or rr.startswith(self.root + os.sep): raise SystemExit(f'--out depo kökü ya da üst klasörü olamaz: {self.root}')
        os.makedirs(self.root, exist_ok=True)
    def path(self, name):
        p = os.path.abspath(os.path.join(self.root, name))
        if not p.startswith(self.root + os.sep): raise RuntimeError(f'--out dışına yazma girişimi: {p}')
        return p
    def write_json(self, name, obj):
        with open(self.path(name), 'w', encoding='utf-8', newline='\n') as f: json.dump(obj, f, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False)
    def append_line(self, name, obj):
        with open(self.path(name), 'a', encoding='utf-8', newline='\n') as f: f.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + '\n')

class AccessLog:
    """Her açılan kaynak dosya: göreli yol, SHA-256, rol, bölme (+ okunan npz anahtarları). Zaman damgası yok (belirlenimci)."""
    def __init__(self, out, repo):
        self.out, self.repo, self.entries = out, os.path.abspath(repo), []
    def rel(self, p):
        p = os.path.abspath(p)
        return os.path.relpath(p, self.repo).replace(os.sep, '/') if p.startswith(self.repo + os.sep) else p.replace(os.sep, '/')
    def log(self, path, role, split=None, keys=None):
        if split in ('test', 'cal') and role not in HYGIENE_ROLES:
            raise RuntimeError(f'{split} dosyası {role} rolüyle açılamaz: {path}')
        h = file_sha(path)
        e = dict(path=self.rel(path), sha256=h, role=role, split=split)
        if keys is not None: e['keys'] = sorted(keys)
        self.entries.append(e); self.out.append_line('access_log.jsonl', e)
        return h
    def npz(self, path, role, split, keys):
        bad = [k for k in keys if k not in NPZ_KEYS_ALLOWED]
        if bad: raise RuntimeError(f'izin listesi dışı npz anahtarı istendi: {bad}')
        sha = self.log(path, role, split, keys)
        res = {}
        with np.load(path, allow_pickle=False) as z:
            for k in keys:
                if k not in z.files: raise ValueError(f'{path}: eksik anahtar {k}')
                res[k] = z[k].tolist()          # NpzFile anahtar başına tembel okur; yalnız istenen üyeler okunur
        return res, sha
    def json_file(self, path, role, split=None):
        sha = self.log(path, role, split)
        with open(path, encoding='utf-8') as f: return json.load(f), sha

# ---------------------------------------------------------------- anahtar süzgeçli ayrıştırıcılar
def _points_hook(sel_groups, group_split):
    def hook(pairs):
        # Yalnız izin listesindeki anahtarlar tutulur; th, V, pg, qg, slack_p, slack_q, h_true vb. değerler ayrıştırılır ama hemen atılır.
        d = {k: v for k, v in pairs if k in POINT_ALLOW or k == 'points'}
        if 'points' in d: return d
        if 'op_id' not in d: return {}
        g = int(d.get('group_id', -1))
        if g not in sel_groups: return {'_drop': True}
        auth = group_split.get(g)                              # otorite bölmesi: bölme dosyaları (satır etiketi değil)
        if auth is None or auth == 'test' or d.get('split') == 'test' or d.get('event_type') != 'none':
            for k in POINT_VEC_KEYS: d.pop(k, None)       # test/bilinmeyen grup: hiçbir üretim girdisi tutulmaz (A-Z6); olay satırı: vektör gerekmez
        return d
    return hook

def load_points(path, sel_groups, alog, group_split=None):
    sha = alog.log(path, 'structural-check', 'mixed')
    with open(path, encoding='utf-8') as f: obj = json.load(f, object_pairs_hook=_points_hook(sel_groups, group_split or {}))
    pts = [p for p in obj['points'] if not p.get('_drop')]
    for p in pts:
        if set(p) - POINT_ALLOW: raise RuntimeError('points satırında izin dışı anahtar kaldı')
    return pts, sha

def _split_hook(keep_params):
    keep = ('group_id', 'band', 'split', 'alpha', 'lj')
    def hook(pairs):
        d = {k: v for k, v in pairs if k in keep}
        if d.get('split') == 'test' or not keep_params(int(d.get('group_id', -1)), d.get('split')):
            d.pop('alpha', None); d.pop('lj', None)       # test ve seçili olmayan grupların α/lj değerleri okunur okunmaz atılır
        return d
    return hook

def load_split_file(path, keep_params, alog):
    sha = alog.log(path, 'structural-check', 'mixed')
    with open(path, encoding='utf-8') as f: rows = json.load(f, object_pairs_hook=_split_hook(keep_params))
    return rows, sha

def spec_predicate(spec):
    """Seçim belirtiminden (group_id, bölme) → seçili mi. 'train': yalnız eğitim grupları; 'all': hepsi; liste: verilen gruplar."""
    if spec == 'all': return lambda g, s: True
    if spec == 'train': return lambda g, s: s == 'train'
    ids = {int(x) for x in spec.split(',') if x.strip() != ''}
    return lambda g, s: g in ids

_RID = re.compile(r'^\{"record_id":\s*"([^"]+)"')
def load_attack_log_ids(path, sel_groups, alog):
    """attack_log.jsonl: yalnız record_id (satır başındaki anahtar); diğer alanlar (target_*, access_rtus, ...) ayrıştırılmaz."""
    sha = alog.log(path, 'structural-check', 'mixed')
    ids = []; n_all = 0
    with open(path, encoding='utf-8') as f:
        for line in f:
            m = _RID.match(line)
            if not m: raise ValueError(f'{path}: satır record_id ile başlamıyor')
            n_all += 1
            g = group_of_id(m.group(1))
            if g is not None and g in sel_groups: ids.append(m.group(1))
    return ids, n_all, sha

_GID = re.compile(r'^(?:[ab]:)?g(\d+)_')
def group_of_id(s):
    m = _GID.match(str(s))
    return int(m.group(1)) if m else None

def parse_rec(rid):
    """'a:g2_d0:0' -> ('a','g2_d0','0',None); 'b:g2_d0:0:C1' -> ('b','g2_d0','0','C1')."""
    p = str(rid).split(':')
    return (p[0], p[1] if len(p) > 1 else None, p[2] if len(p) > 2 else None, p[3] if len(p) > 3 else None)

# ---------------------------------------------------------------- veri toplama
class Data: pass

def select_groups(spec, group_split):
    if spec == 'all': return sorted(group_split)
    if spec == 'train': return sorted(g for g, s in group_split.items() if s == 'train')
    ids = [int(x) for x in spec.split(',') if x.strip() != '']
    bad = [g for g in ids if g not in group_split]
    if bad: raise SystemExit(f'bölme dosyasında olmayan grup: {bad}')
    return sorted(set(ids))

def collect(L, groups_spec, alog, log=print):
    R = lambda rel: os.path.join(L['repo'], rel)
    D = Data(); D.sha = {}
    # 1) grup düzeyi bölme otoritesi (yalnız group_id, band, split; α/lj test dışı seçili gruplarda)
    pred = spec_predicate(groups_spec)
    rows_all = []
    for rel in L['split_files']:
        rows, sha = load_split_file(R(rel), pred, alog); D.sha[rel] = sha
        rows_all.append((rel, rows))
    D.split_file_rows = {}
    for rel, rows in rows_all:
        for r in rows: D.split_file_rows.setdefault(int(r['group_id']), []).append((rel, r.get('split'), r.get('band')))
    group_split = {g: v[0][1] for g, v in D.split_file_rows.items()}
    D.group_split = group_split
    D.sel = set(select_groups(groups_spec, group_split))
    D.groups_spec = groups_spec
    D.subset = groups_spec != 'all'
    # α/lj: test dışı seçili gruplar için bölme dosyasından (denetim 3 bilgi amaçlı tutarlılık)
    D.split_params = {}
    for rel, rows in rows_all:
        for r in rows:
            g = int(r['group_id'])
            if g in D.sel and 'alpha' in r: D.split_params[g] = (float(r['alpha']), [float(x) for x in r['lj']])
    # 2) sabit tablolar: constants.json (yalnız group_splits ve group_band)
    D.const = {}
    for st in ('a', 'b'):
        c, sha = alog.json_file(R(L['sa_dir'] if st == 'a' else L['sb_dir']) + '/constants.json', 'structural-check', 'mixed')
        D.const[st] = dict(split={int(k): v for k, v in c['group_splits'].items()}, band={int(k): int(v) for k, v in c['group_band'].items()})
        D.sha['constants_' + st] = sha
        del c
    # 3) points
    D.points = []
    D.points_by_file = {}
    for rel in L['points']:
        pts, sha = load_points(R(rel), D.sel, alog, group_split); D.sha[rel] = sha
        D.points += pts; D.points_by_file[rel] = len(pts)
    # 4) kayıt dizinleri ve kayıt kimlikleri (anahtar süzgeçli npz)
    D.index = {}; D.rec = {'a': [], 'b': []}; D.rec_files = {'a': 0, 'b': 0}
    D.locked_sha = {}
    for st, dname, lockkey, lockfiles in (('a', 'sa_dir', 'sa_lock', 'static_a_files'), ('b', 'sb_dir', 'sb_lock', 'static_b_files')):
        d = R(L[dname])
        lock = None
        if L.get(lockkey) and os.path.exists(R(L[lockkey])):
            lock, sha = alog.json_file(R(L[lockkey]), 'metadata'); D.sha[L[lockkey]] = sha
        D.locked_sha[st] = dict(lock.get(lockfiles, {})) if lock else {}
        idx = {}
        sha = alog.log(d + '/records_index.jsonl', 'structural-check', 'mixed')
        with open(d + '/records_index.jsonl', encoding='utf-8') as f:
            for line in f:
                e = json.loads(line)
                if e.get('stage') != st: raise ValueError(f'records_index aşaması {e.get("stage")} != {st}')
                idx[int(e['group_id'])] = e
        D.index[st] = idx
        keys = ['record_id', 'op_id', 'group_id', 'split', 'seed_key', 'topology_id'] + (['parent_record_id'] if st == 'b' else [])
        for g in sorted(D.sel):
            if g not in idx: raise SystemExit(f'records_index.jsonl\'de grup {g} yok ({st})')
            e = idx[g]; sp = e['split']
            role = 'structural-check' if sp in ('test', 'cal') else 'identity-read'
            arr, sha = alog.npz(os.path.join(d, e['file']), role, sp, keys)
            if sha != e['sha256']: raise SystemExit(f'kaynak grup dosyası SHA records_index ile uyuşmuyor: {e["file"]}')
            lk = D.locked_sha[st].get(e['file'])
            if lk is not None and lk != sha: raise SystemExit(f'kaynak grup dosyası SHA ek kilitteki ile uyuşmuyor: {e["file"]}')
            n = len(arr['record_id'])
            if n != int(e['n']): raise SystemExit(f'{e["file"]}: satır sayısı records_index ile uyuşmuyor')
            for k in keys:
                if len(arr[k]) != n: raise SystemExit(f'{e["file"]}: {k} uzunluğu uyuşmuyor')
            for i in range(n):
                D.rec[st].append(dict(file_group=g, file_split=sp, record_id=arr['record_id'][i], op_id=arr['op_id'][i], group_id=int(arr['group_id'][i]),
                                      split=arr['split'][i], seed_key=arr['seed_key'][i], topology_id=arr['topology_id'][i],
                                      parent=(arr['parent_record_id'][i] if st == 'b' else None)))
            D.rec_files[st] += 1
    # 5) attack_log.jsonl (yalnız record_id)
    D.alog_ids, D.alog_n_all, sha = load_attack_log_ids(R(L['sb_dir']) + '/attack_log.jsonl', D.sel, alog); D.sha['attack_log'] = sha
    lk = D.locked_sha['b'].get('attack_log.jsonl')
    if lk is not None and lk != sha: raise SystemExit('attack_log.jsonl SHA ek kilitteki ile uyuşmuyor')
    return D

# ---------------------------------------------------------------- denetimler
def _pairs_key(splits): return '|'.join(sorted(splits))

def check1(D):
    """Kimlik ve köken: aynı anahtarın iki bölmede görünmesi (yalnız eşleşme sayısı)."""
    fam = collections.defaultdict(lambda: collections.defaultdict(set))
    dup_same = collections.Counter()
    seen_pts = collections.Counter(p['op_id'] for p in D.points)
    dup_same['op_id_points'] = sum(1 for v in seen_pts.values() if v > 1)
    for p in D.points:
        fam['op_id'][p['op_id']].add(p['split'])
        if p.get('parent_id') is not None: fam['points_parent_id'][p['parent_id']].add(p['split'])
    sa_split = {r['record_id']: r['split'] for r in D.rec['a']}
    for st in ('a', 'b'):
        seen = collections.Counter(r['record_id'] for r in D.rec[st]); dup_same['record_id_' + st] = sum(1 for v in seen.values() if v > 1)
        seen = collections.Counter(r['seed_key'] for r in D.rec[st]); dup_same['seed_key_' + st] = sum(1 for v in seen.values() if v > 1)
        for r in D.rec[st]:
            fam['op_id'][r['op_id']].add(r['split']); fam['record_id'][r['record_id']].add(r['split']); fam['seed_key'][r['seed_key']].add(r['split'])
            if r['parent'] is not None:
                fam['parent_record_id'][r['parent']].add(r['split'])
                if r['parent'] in sa_split: fam['parent_record_id'][r['parent']].add(sa_split[r['parent']])      # zincir: ebeveyn S-a kaydının bölmesi de
    # attack_log kaynağı: kayıt kimliğinin grubunun (sabit tablo) bölmesi
    al_split = D.const['b']['split']
    al_missing_group = 0
    for rid in D.alog_ids:
        g = group_of_id(rid)
        if g not in al_split: al_missing_group += 1; continue
        fam['record_id'][rid].add(al_split[g])
    npz_b = collections.Counter(r['record_id'] for r in D.rec['b'])
    set_npz = set(npz_b); set_log = set(D.alog_ids)
    fams = {}; ok = True; examples = {}
    for name in ('op_id', 'record_id', 'seed_key', 'parent_record_id', 'points_parent_id'):
        m = fam[name]; cross = {k: v for k, v in m.items() if len(v) > 1}
        pairs = collections.Counter(_pairs_key(v) for v in cross.values())
        fams[name] = dict(n_keys=len(m), n_cross_split=len(cross), pairs=dict(sorted(pairs.items())))
        ex = [k for k, v in sorted(cross.items()) if v <= {'train', 'val'}][:3]
        if ex: examples[name] = ex                       # örnek yalnız test/cal içermeyen eşleşmelerden
        if cross: ok = False
    src = dict(n_attack_log_ids=len(set_log), n_records_b_npz=len(set_npz), in_log_not_in_npz=len(set_log - set_npz), in_npz_not_in_log=len(set_npz - set_log),
               n_attack_log_lines_all_groups=D.alog_n_all, n_attack_log_duplicate_ids=len(D.alog_ids) - len(set_log),
               attack_log_group_not_in_constants=al_missing_group)
    src_ok = (src['in_log_not_in_npz'] == 0 and src['in_npz_not_in_log'] == 0 and al_missing_group == 0)
    ok = ok and src_ok
    by_split = {st: {s: sum(1 for r in D.rec[st] if r['split'] == s) for s in SPLITS} for st in ('a', 'b')}
    by_split['points'] = {s: sum(1 for p in D.points if p['split'] == s) for s in SPLITS}
    return dict(id=1, name='kimlik_ve_koken', pass_=bool(ok), families=fams, attack_log_vs_records=src, duplicates_within_same_key_family=dict(sorted(dup_same.items())),
                rows_by_split=by_split, examples_train_val_only=examples, evidence='[S] kimlik eşleşme sayıları; test/cal yalnız sayım')

def check2(D):
    """Yakın kopya: yalnız çapa (event_type == none); (α, lj, pv); bileşen başına yalnız eğitimden standartlaştırma; aynı grup dışlanır.
    Test için mesafe HESAPLANMAZ (A-Z6)."""
    gs = D.group_split
    all_anchors = [p for p in D.points if p.get('event_type') == 'none']
    # otorite bölmesi (bölme dosyaları) esastır; satır etiketi otoriteden farklı olan çapalar mesafe hesabına GİRMEZ (yalnız sayılır)
    anchors = []; skipped = collections.Counter()
    for p in all_anchors:
        auth = gs.get(int(p['group_id']))
        if auth is None or p['split'] != auth: skipped[p['split']] += 1; continue
        anchors.append(dict(p, split=auth))
    cnt = collections.Counter(p['split'] for p in anchors)
    for p in all_anchors:
        auth = gs.get(int(p['group_id']))
        if auth == 'test' and 'alpha' in p: raise RuntimeError('A-Z6: otorite testi olan çapada üretim girdisi tutulmuş')
    def vec(p): return [float(p['alpha'])] + [float(x) for x in p['lj']] + [float(x) for x in p['pv']]
    tr = [p for p in anchors if p['split'] == 'train']
    res = dict(id=2, name='yakin_kopya', anchors_by_split={s: int(cnt.get(s, 0)) for s in SPLITS}, anchors_skipped_label_ne_authority={s: int(skipped.get(s, 0)) for s in SPLITS if skipped.get(s, 0)},
               params=dict(vector='(alpha, lj, pv)', event_type='none', standardize='train only (ddof=0)', exclude='same-group pairs', threshold_pctl=NEAR_PCTL,
                           expected_rate=NEAR_RATE, binom_alpha=BINOM_ALPHA, test='A-Z6: test icin mesafe hesaplanmaz'),
               test=dict(status='not_computed_A-Z6', n_anchors_counted=int(cnt.get('test', 0))), evidence='[S] hesap; eşik kuralı [Ö] A-Z1')
    if len(tr) < 2 or len({p['group_id'] for p in tr}) < 2:
        res.update(status='skipped_no_train_cross_group', pass_=True, splits={}); return res
    X = np.array([vec(p) for p in tr]); gtr = np.array([p['group_id'] for p in tr])
    mu = X.mean(0); sd = X.std(0); const_comp = int((sd == 0).sum()); sd = np.where(sd == 0, 1.0, sd)
    Z = (X - mu) / sd
    def nn(Zq, gq):
        d2 = ((Zq[:, None, :] - Z[None, :, :]) ** 2).sum(-1); d = np.sqrt(d2)
        d[gq[:, None] == gtr[None, :]] = np.inf
        return d.min(1)
    d_tr = nn(Z, gtr)
    thr = float(np.percentile(d_tr, NEAR_PCTL))
    res.update(status='computed', n_train_anchors=len(tr), n_train_groups=int(len(set(gtr.tolist()))), n_const_components=const_comp, dim=int(X.shape[1]),
               threshold=thr, train_in_sample=dict(n=len(tr), n_below=int((d_tr < thr).sum()), frac=float((d_tr < thr).mean())), splits={})
    ok = True
    for sp in ('val', 'cal'):                     # cal: yalnız üretim girdileri (α, lj, pv); ölçüm alanı yok
        Q = [p for p in anchors if p['split'] == sp]
        if not Q: res['splits'][sp] = dict(status='not_selected', n=0); continue
        Zq = (np.array([vec(p) for p in Q]) - mu) / sd; gq = np.array([p['group_id'] for p in Q])
        dq = nn(Zq, gq)
        if not np.isfinite(dq).all(): res['splits'][sp] = dict(status='no_cross_group_neighbour', n=len(Q)); continue
        below = dq < thr; k = int(below.sum()); n = len(Q)
        pv = exact_binom_sf(k, n, NEAR_RATE)
        gb = sorted({int(g) for g in gq[below].tolist()})
        res['splits'][sp] = dict(status='computed', n=n, k=k, n_below=k, frac=k / n, p_value=pv, pass_=bool(pv >= BINOM_ALPHA), n_groups=int(len(set(gq.tolist()))), n_groups_with_any_below=len(gb))
        ok = ok and pv >= BINOM_ALPHA
    res['pass_'] = bool(ok)
    return res

def check3(D):
    """Grup bütünlüğü (T8'in bağımsız tekrarı): her grubun bütün kayıtları tek bölmede; bütün otoriteler aynı grup bölmesini söylüyor."""
    gs = D.group_split
    multi_file = sorted(g for g in D.sel if len({s for _, s, _ in D.split_file_rows.get(g, [])}) > 1 or len(D.split_file_rows.get(g, [])) > 1)
    label_conflict = []
    for g in sorted(D.sel):
        labs = {'split_file': gs[g], 'constants_a': D.const['a']['split'].get(g), 'constants_b': D.const['b']['split'].get(g),
                'index_a': D.index['a'][g]['split'], 'index_b': D.index['b'][g]['split']}
        if len(set(labs.values())) > 1: label_conflict.append(g)
    rows = collections.Counter({k: 0 for k in ('points_split_ne_group', 'points_opid_group_mismatch', 'records_a_split_ne_group', 'records_a_groupid_ne_file_group', 'records_a_id_group_mismatch',
                                              'records_b_split_ne_group', 'records_b_groupid_ne_file_group', 'records_b_id_group_mismatch', 'attack_log_split_ne_group')}); groups_split_rows = set()
    for p in D.points:
        g = int(p['group_id'])
        if p['split'] != gs.get(g): rows['points_split_ne_group'] += 1; groups_split_rows.add(g)
        og = group_of_id(p['op_id'])
        if og != g: rows['points_opid_group_mismatch'] += 1
    for st in ('a', 'b'):
        for r in D.rec[st]:
            g = r['file_group']
            if r['split'] != gs.get(g): rows[f'records_{st}_split_ne_group'] += 1; groups_split_rows.add(g)
            if r['group_id'] != g: rows[f'records_{st}_groupid_ne_file_group'] += 1
            if group_of_id(r['record_id']) != g or group_of_id(r['op_id']) != g: rows[f'records_{st}_id_group_mismatch'] += 1
    for rid in D.alog_ids:
        g = group_of_id(rid)
        if g in D.sel and D.const['b']['split'].get(g) != gs.get(g): rows['attack_log_split_ne_group'] += 1; groups_split_rows.add(g)
    pts_unknown = sorted({int(p['group_id']) for p in D.points if int(p['group_id']) not in gs})
    # bilgi (geçti/kaldıya girmez): band ve α/lj tutarlılığı, kapsam
    band_mm = 0; pts_band = collections.defaultdict(set)
    for p in D.points: pts_band[int(p['group_id'])].add(int(p['band']))
    for g in D.sel:
        b = {x for _, _, x in D.split_file_rows.get(g, []) if x is not None}
        if pts_band.get(g) and (pts_band[g] != b or D.const['b']['band'].get(g) not in b): band_mm += 1
    par_mm = 0; par_cmp = 0
    anc = {}
    for p in D.points:
        if p.get('event_type') == 'none' and 'alpha' in p: anc.setdefault(int(p['group_id']), (float(p['alpha']), [float(x) for x in p['lj']]))
    for g, v in anc.items():
        if g in D.split_params:
            par_cmp += 1
            if D.split_params[g] != v: par_mm += 1
    cov = dict(groups_without_points=len(D.sel - {int(p['group_id']) for p in D.points}))
    ppg = collections.defaultdict(collections.Counter)
    for p in D.points: ppg[int(p['group_id'])][p['split']] += 1
    pts_per_group = {}
    for s_ in SPLITS:
        v = [sum(c_.values()) for g, c_ in ppg.items() if gs.get(g) == s_]
        pts_per_group[s_] = dict(n_groups=len(v), total=int(sum(v))) if s_ == 'test' else dict(n_groups=len(v), min=(min(v) if v else None), max=(max(v) if v else None), total=int(sum(v)))      # test: yalnız sayım
    band_groups = {s_: dict(sorted(collections.Counter(int(next(iter(b_))) for g, b_ in pts_band.items() if gs.get(g) == s_ and len(b_) == 1).items())) for s_ in SPLITS}
    band_points = {s_: dict(sorted(collections.Counter(int(p['band']) for p in D.points if p['split'] == s_).items())) for s_ in SPLITS}
    desc = dict(points_per_group_by_group_split=pts_per_group, groups_by_band_by_split=band_groups, points_by_band_by_row_split=band_points)
    n_by = {s: sum(1 for g in D.sel if gs[g] == s) for s in SPLITS}
    ok = not (multi_file or label_conflict or sum(rows.values()) or pts_unknown)
    return dict(id=3, name='grup_butunlugu', pass_=bool(ok), groups_checked=len(D.sel), groups_by_split=n_by,
                groups_in_multiple_split_file_entries=len(multi_file), groups_with_authority_label_conflict=len(label_conflict),
                groups_with_rows_in_other_split=len(groups_split_rows), row_mismatch_counts=dict(sorted(rows.items())), points_groups_not_in_split_files=len(pts_unknown),
                descriptive=desc, info_only=dict(band_mismatch_groups=band_mm, alpha_lj_points_vs_split_file_compared=par_cmp, alpha_lj_mismatch=par_mm, **cov),
                authorities=['on_kayit/split_assignment*.json (veya runs/*/split_assignment.json)', 'constants.json group_splits (S-a, S-b)', 'records_index.jsonl', 'points.json split', 'kayıt npz split', 'attack_log.jsonl (kayıt kimliği -> grup)'],
                evidence='[S] T8 bağımsız tekrarı')

def check4(D):
    """S-b türevi ile ebeveyn S-a kaydı aynı bölmede (ve aynı grupta); ek olarak points olay satırı ile ebeveyn çapa. Yalnız sayım (test dahil)."""
    sa = {r['record_id']: r for r in D.rec['a']}
    c = collections.Counter({k: 0 for k in ('n_derivatives', 'parent_missing', 'parent_split_mismatch', 'parent_group_mismatch', 'parent_id_pattern_mismatch')}); topo = 0
    by_split = {s: collections.Counter() for s in SPLITS}
    for r in D.rec['b']:
        c['n_derivatives'] += 1; by_split.setdefault(r['split'], collections.Counter())['n_derivatives'] += 1
        par = sa.get(r['parent'])
        if par is None: c['parent_missing'] += 1; by_split[r['split']]['parent_missing'] += 1; continue
        if par['split'] != r['split']: c['parent_split_mismatch'] += 1; by_split[r['split']]['cross_split'] += 1
        if par['file_group'] != r['file_group']: c['parent_group_mismatch'] += 1; by_split[r['split']]['cross_group'] += 1
        pk = parse_rec(r['record_id'])
        if r['parent'] != f'a:{pk[1]}:{pk[2]}': c['parent_id_pattern_mismatch'] += 1
        if par['topology_id'] != r['topology_id']: topo += 1
    byop = {p['op_id']: p for p in D.points}
    pc = collections.Counter({k: 0 for k in ('n_event_points', 'parent_missing', 'parent_split_mismatch', 'parent_group_mismatch')})
    pby = {s: collections.Counter() for s in SPLITS}
    for p in D.points:
        if p.get('parent_id') is None: continue
        pc['n_event_points'] += 1; pby.setdefault(p['split'], collections.Counter())['n_event_points'] += 1
        par = byop.get(p['parent_id'])
        if par is None: pc['parent_missing'] += 1; pby[p['split']]['parent_missing'] += 1; continue
        if par['split'] != p['split']: pc['parent_split_mismatch'] += 1; pby[p['split']]['cross_split'] += 1
        if par['group_id'] != p['group_id']: pc['parent_group_mismatch'] += 1; pby[p['split']]['cross_group'] += 1
    bad = sum(v for k, v in c.items() if k != 'n_derivatives') + sum(v for k, v in pc.items() if k != 'n_event_points')
    counts = dict(n_derivatives=c['n_derivatives'], n_parent_missing=c['parent_missing'], n_cross_split=c['parent_split_mismatch'], n_cross_group=c['parent_group_mismatch'],
                  n_parent_id_pattern_mismatch=c['parent_id_pattern_mismatch'], n_event_points=pc['n_event_points'], n_event_parent_missing=pc['parent_missing'],
                  n_event_cross_split=pc['parent_split_mismatch'], n_event_cross_group=pc['parent_group_mismatch'])
    keys = ('n_derivatives', 'parent_missing', 'cross_split', 'cross_group')
    pkeys = ('n_event_points', 'parent_missing', 'cross_split', 'cross_group')
    return dict(id=4, name='turev_ebeveyn_bolmesi', pass_=bool(bad == 0), counts=counts,
                counts_by_derivative_split={s: {k: int(by_split[s][k]) for k in keys} for s in SPLITS},
                event_counts_by_split={s: {k: int(pby[s][k]) for k in pkeys} for s in SPLITS},
                sb_derivatives=dict(sorted(c.items())), points_events=dict(sorted(pc.items())),
                info_only=dict(topology_id_differs_from_parent=topo), evidence='[S] sayım (test dahil yalnız sayım)')

# ---- denetim 5: havuz ve istatistik kökeni (kayıtlı SHA'lar, manifest ve kod metni)
def _pool_exclusion(src_path, func):
    """magnitude_pool gövdesinde test dışlaması: p['split']=='test' → continue ya da 'not in stat_splits' (varsayılan demet 'test' içermez)."""
    tree = ast.parse(open(src_path, encoding='utf-8').read())
    fn = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == func), None)
    if fn is None: return None, 'işlev bulunamadı'
    defaults = {}
    a = fn.args
    for arg, dflt in zip(a.args[len(a.args) - len(a.defaults):], a.defaults):
        try: defaults[arg.arg] = ast.literal_eval(dflt)
        except Exception: pass
    for n in ast.walk(fn):
        if isinstance(n, ast.If) and any(isinstance(b, ast.Continue) for b in n.body) and isinstance(n.test, ast.Compare) and len(n.test.ops) == 1:
            t = n.test; op = t.ops[0]; left = ast.unparse(t.left); right = t.comparators[0]
            if 'split' in left and isinstance(op, ast.Eq) and isinstance(right, ast.Constant) and right.value == 'test':
                return True, "p['split'] == 'test' → continue"
            if 'split' in left and isinstance(op, ast.NotIn) and isinstance(right, ast.Name) and right.id in defaults:
                inc = list(defaults[right.id])
                return ('test' not in inc), f'split not in {right.id}={inc} → continue'
    return False, 'test dışlaması bulunamadı'

def _st(id_, topic, status, evidence, detail=None):
    return dict(id=id_, topic=topic, status=status, evidence=evidence, detail=detail or {})

def check5(D, L, alog):
    R = lambda rel: os.path.join(L['repo'], rel)
    items = []
    gs = D.group_split
    train_groups = {g for g, s in gs.items() if s == 'train'}
    sbm_path = R(L['sb_dir']) + '/manifest.json'
    sbm, sha = alog.json_file(sbm_path, 'structural-check', 'mixed')
    # 5.1 büyüklük havuzu
    ex, why = _pool_exclusion(R(L['pool_code']), L['pool_func']) if os.path.exists(R(L['pool_code'])) else (None, 'kod dosyası yok')
    items.append(_st('5.1a', 'büyüklük havuzu: kod yolu test dışlıyor', 'verified' if ex else ('contradiction' if ex is False else 'unverifiable'),
                     '[S] kod metni (ast); ' + why, dict(file=L['pool_code'], func=L['pool_func'])))
    cur = file_sha(R(L['pool_code'])) if os.path.exists(R(L['pool_code'])) else None
    rec = sbm.get(L['pool_sha_key'])
    items.append(_st('5.1b', 'havuz kodu SHA: manifest kaydı = geçerli dosya', 'verified' if (cur and rec == cur) else 'unverifiable',
                     '[S] S-b manifest.json ↔ dosya SHA', dict(manifest=rec, current=cur)))
    pts_sha_ok = []
    for i, rel in enumerate(L['points']):
        key = 'points_sha_main' if i == 0 else 'points_sha_ext'
        pts_sha_ok.append(sbm.get(key) == D.sha.get(rel))
    spl_ok = []
    for i, rel in enumerate(L['split_files']):
        key = 'split_sha_main' if i == 0 else 'split_sha_ext'
        spl_ok.append(sbm.get(key) == D.sha.get(rel))
    items.append(_st('5.1c', 'havuzun kurulduğu points/bölme dosyaları = bugün okunanlar', 'verified' if all(pts_sha_ok + spl_ok) else 'contradiction',
                     '[S] manifest points_sha_*/split_sha_* ↔ okunan dosya SHA', dict(points=pts_sha_ok, splits=spl_ok)))
    pool_n = sbm.get('magnitude_pool_n')
    if D.subset or pool_n is None:
        items.append(_st('5.1d', 'havuz boyutu: test dışı aday sayısı üst sınırı', 'unverifiable', 'alt küme koşusu ya da manifest alanı yok', dict(manifest_pool_n=pool_n)))
    else:
        byop = {p['op_id']: p for p in D.points}
        cand = collections.Counter(p['split'] for p in D.points if p.get('event_type') in ('drift', 'loadstep') and p.get('parent_id') in byop)
        nontest = sum(cand[s] for s in NONTEST)
        if pool_n > nontest: stt = 'contradiction'
        else: stt = 'partial'
        items.append(_st('5.1d', 'havuz boyutu: test dışı aday sayısı üst sınırı', stt,
                         '[S] sayım; G = 1 süzgeci (kâhin alanı) okunmadığından yalnız üst sınır uyumu doğrulanır',
                         dict(manifest_pool_n=int(pool_n), candidates_by_split={s: int(cand.get(s, 0)) for s in SPLITS}, nontest_upper_bound=int(nontest),
                              note='havuz val ve cal değerlerini de içerir (S-K3 yalnız testi dışlar)')))
    # 5.2 norm_train.json
    nt_path = R(L['graph_dir']) + '/norm_train.json'
    if os.path.exists(nt_path):
        nt, _ = alog.json_file(nt_path, 'metadata')
        g_in = {int(x) for x in nt.get('groups', [])}
        bad_g = sorted(g_in - train_groups)
        stt = 'contradiction' if bad_g else 'verified'
        det = dict(n_groups=len(g_in), groups_not_train=len(bad_g), scope=nt.get('scope'), n_records=nt.get('n_records'))
        if not D.subset:
            exp = sum(int(D.index['a'][g]['n']) for g in g_in if g in D.index['a'])
            det['n_records_expected_from_index'] = exp
            if nt.get('n_records') != exp: stt = 'contradiction'
        items.append(_st('5.2a', 'norm_train.json: yalnız eğitim grupları', stt, '[S] norm_train.json groups ↔ bölme otoritesi', det))
        gm, _ = alog.json_file(R(L['graph_dir']) + '/manifest.json', 'structural-check', 'mixed')
        gc = R(L['graph_code'])
        txt = open(gc, encoding='utf-8').read() if os.path.exists(gc) else ''
        guard = bool(re.search(r"split == 'train'\s*:\s*norm\.update", txt))
        same = bool(txt) and gm.get('code_sha256') == file_sha(gc)
        items.append(_st('5.2b', 'norm_train.json üreticisi: norm.update yalnız eğitimde; kod SHA = kayıtlı', 'verified' if (guard and same) else ('contradiction' if not guard and txt else 'unverifiable'),
                         '[S] kod metni + graf manifest code_sha256', dict(guard_found=guard, code_sha_matches=same)))
    else:
        items.append(_st('5.2a', 'norm_train.json: yalnız eğitim grupları', 'unverifiable', 'norm_train.json bulunamadı'))
    # 5.3 θ ve P̂_1 eşiği (M1-a; yalnız IEEE14)
    if not L.get('m1_dir'):
        items.append(_st('5.3', 'θ / P̂_1 eşiği', 'not_applicable', '[S, DURUM] IEEE39 için M-39 sözleşmesi ve model koşusu yok; eşik üretilmemiştir'))
    else:
        m1 = R(L['m1_dir'])
        if not os.path.exists(m1 + '/access_log.jsonl'):
            items.append(_st('5.3', 'θ / P̂_1 eşiği', 'unverifiable', 'M1-a erişim günlüğü bulunamadı'))
        else:
            alog.log(m1 + '/access_log.jsonl', 'metadata')
            rs = collections.Counter(); paths = set()
            for line in open(m1 + '/access_log.jsonl', encoding='utf-8'):
                e = json.loads(line); k = str(e.get('kind', ''))
                if k.startswith('records:'): rs[k.split(':', 1)[1]] += 1; paths.add(e.get('path'))
            m1m, _ = alog.json_file(m1 + '/manifest.json', 'metadata')
            nopen = (m1m.get('data') or {}).get('n_record_files_opened')
            bad_sp = sorted(s for s in rs if s not in ('train', 'val'))
            stt = 'contradiction' if bad_sp else 'partial'
            items.append(_st('5.3', 'θ / P̂_1 eşiği: M1-a yalnız train/val kayıt dosyası açtı', stt,
                             '[S] M1-a access_log.jsonl + manifest; eşiğin satır düzeyinde (yalnız eğitim) kurulduğu kod okumasıyla [E] desteklenir, kayıtlı çıktıdan doğrulanamaz',
                             dict(record_entries_by_split=dict(sorted(rs.items())), unique_record_paths=len(paths), manifest_n_record_files_opened=nopen,
                                  non_train_val_splits=bad_sp, thresholds_in='threshold_theta*.json, oof_threshold.json (n_unsafe_train alanı var)')))
            mc = R(L['m1_code']);
            if os.path.exists(mc):
                code_rec = (m1m.get('code') or {}).get(os.path.basename(mc))
                items.append(_st('5.3b', 'M1-a kodu SHA: manifest kaydı = geçerli dosya', 'verified' if code_rec == file_sha(mc) else 'unverifiable', '[S] manifest code ↔ dosya SHA'))
    # 5.4 T3 havuzu (S-a raporu)
    rp = R(L['sa_dir']) + '/report.json'
    if os.path.exists(rp):
        rep, _ = alog.json_file(rp, 'structural-check', 'mixed')       # S-a report.json bölmeye göre istatistik içerir (test dahil olabilir): yalnız T3 anahtar adları ve n kullanılır
        t3 = (rep.get('tests') or {}).get('T3')
        if not t3: items.append(_st('5.4', 'T3 havuzu', 'unverifiable', 'raporda T3 yok'))
        else:
            bs = sorted((t3.get('by_split') or {}).keys())
            bad_sp = [s for s in bs if s not in NONTEST]
            det = dict(by_split_keys=bs, n=t3.get('n'))
            stt = 'contradiction' if (bad_sp or not bs) else 'verified'
            if stt == 'verified' and not D.subset:
                exp = sum(int(D.index['a'][g]['n']) for g in D.sel if gs[g] in NONTEST); det['n_expected_nontest_from_index'] = exp
                if t3.get('n') != exp: stt = 'contradiction'
            elif stt == 'verified': stt = 'partial'
            items.append(_st('5.4', 'T3 havuzu: yalnız test dışı bölmeler (train/val/cal)', stt, '[S] S-a report.json tests.T3', det))
    else:
        items.append(_st('5.4', 'T3 havuzu', 'unverifiable', 'S-a report.json bulunamadı'))
    contrad = [i['id'] for i in items if i['status'] == 'contradiction']
    unv = [i['id'] for i in items if i['status'] in ('unverifiable',)]
    part = [i['id'] for i in items if i['status'] == 'partial']
    return dict(id=5, name='havuz_ve_istatistik_koken', pass_=bool(not contrad), contradictions=contrad, partially_verified=part, unverifiable=unv, items=items,
                note='pass_ = doğrulanabilir hiçbir maddede çelişki yok; kapsam sınırı items[].status alanında ("partial", "unverifiable") açıktır [S/E]')

# ---------------------------------------------------------------- koşu
def run_audit(L, out_path, groups_spec='all', log=print):
    forbid = [os.path.join(L['repo'], os.path.dirname(x)) for x in L['points'] + L['split_files']] + [os.path.join(L['repo'], L[k]) for k in ('sa_dir', 'sb_dir', 'graph_dir', 'm1_dir') if L.get(k)]
    forbid = [f for f in forbid if _nc(f) not in (_nc(L['repo']), _nc(os.path.join(L['repo'], 'on_kayit')))]       # kök ve on_kayit zaten ayrıca korunur (on_kayit bölme dosyası klasörü)
    out = Out(out_path, L['repo'], forbid)
    alog = AccessLog(out, L['repo'])
    D = collect(L, groups_spec, alog, log)
    # türetilmiş alanların hiçbir noktada tutulmadığının kanıtı (belleğe alınan satırların anahtar birleşimi)
    kept = set()
    for p in D.points: kept |= set(p)
    forbidden_kept = sorted(kept & set(POINT_FORBIDDEN))
    if forbidden_kept: raise RuntimeError(f'yasak alanlar bellekte: {forbidden_kept}')
    checks = [check1(D), check2(D), check3(D), check4(D), check5(D, L, alog)]
    by_role = collections.Counter((e['role'], e['split']) for e in alog.entries)
    rep = dict(schema=SCHEMA, system=L['system'], groups_spec=groups_spec, subset_run=bool(D.subset),
               n_groups_processed=len(D.sel), groups_processed_by_split={s: sum(1 for g in D.sel if D.group_split[g] == s) for s in SPLITS},
               checks={f'check{c["id"]}': c for c in checks}, all_pass=bool(all(c['pass_'] for c in checks)),
               test_hygiene=dict(file_opens_by_role_split={f'{r}|{s}': n for (r, s), n in sorted(by_role.items(), key=lambda x: str(x))},
                                 test_cal_record_files_opened_with_roles=sorted({e['role'] for e in alog.entries if e['split'] in ('test', 'cal') and e['path'].endswith('.npz')}),
                                 npz_keys_ever_requested=sorted({k for e in alog.entries for k in e.get('keys', [])}),
                                 points_keys_retained=sorted(kept), points_forbidden_keys_retained=forbidden_kept,
                                 test_distance_computed=False),
               notes=['Denetim 2 geçti/kaldı ölçütü (binom p >= %.2f) plana yazılı değildir; [Ö], koşu kartında sabitlenmelidir.' % BINOM_ALPHA,
                      'Aynı grubun çapaları α ve lj paylaşır; çapa düzeyi binom testi bağımsız gözlem varsayar (n çapa sayısıdır, etkin örnek grup sayısına yakındır).',
                      'seed_key, parent_record_id ve topology_id attack_log.jsonl içinde yoktur; yalnız kayıt npz anahtarlarından (anahtar süzgeçli) okunmuştur.'])
    out.write_json('report.json', rep)
    # manifest
    code_sha = file_sha(os.path.join(HERE, 'leakage_audit.py'))
    src = {}
    for e in alog.entries: src[e['path']] = e['sha256']
    locks = {}
    for rel in L['locks']:
        pth = os.path.join(L['repo'], rel)
        if os.path.exists(pth): locks[rel] = file_sha(pth)
    files = dict(sorted(dict(zip(('access_log.jsonl', 'report.json'), (file_sha(out.path('access_log.jsonl')), file_sha(out.path('report.json'))))).items()))
    man = dict(schema=SCHEMA, files=files, system=L['system'], groups_spec=groups_spec, code=dict(file=CODE_REL, sha256=code_sha),
               params=dict(near_pctl=NEAR_PCTL, near_rate=NEAR_RATE, binom_alpha=BINOM_ALPHA, npz_keys_allowed=list(NPZ_KEYS_ALLOWED), point_keys_allowed=sorted(POINT_ALLOW)),
               source_files=dict(sorted(src.items())), lock_files=dict(sorted(locks.items())), n_access_entries=len(alog.entries),
               access_log_sha256=file_sha(out.path('access_log.jsonl')), env=dict(python=platform.python_version(), numpy=np.__version__))
    out.write_json('manifest.json', man)
    return rep

def main():
    ap = argparse.ArgumentParser(description='Z1-a sızıntı ve yakın-kopya denetimi')
    ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39'])
    ap.add_argument('--out', required=True)
    ap.add_argument('--groups', default='all', help='all | train | virgülle ayrılmış grup numaraları (kod sınaması için)')
    a = ap.parse_args()
    out = a.out if os.path.isabs(a.out) else os.path.join(REPO, a.out)
    rep = run_audit(default_layout(a.system), out, a.groups)
    for k, c in rep['checks'].items(): print(k, c['name'], 'PASS' if c['pass_'] else 'FAIL')
    print('all_pass', rep['all_pass'])
    return 0 if rep['all_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
