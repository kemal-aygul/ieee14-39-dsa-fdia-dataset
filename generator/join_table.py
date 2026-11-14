# Z1-d A4 birlestirme tablosu uretici (on_kayit/Z1D_BIRLESTIRME_KARTI.md, SHA 4209f6c0...; tek otorite).
#   python join_table.py --system {ieee14,ieee39} --out runs/<sistem>_join_v1 [--groups all|train|0,1,5]
# --groups yalniz kod sinamasi icindir (asil kosu 'all'). Goreli yollar (--out dahil) depo kokune gore cozulur. TDS yoktur; yeni kayit/etiket/ozellik uretilmez.
#
# TEST HIJYENI [AGENTS kural 1; kart §1, §4]:
#   - Okuma listesi bir IZIN LISTESIDIR (kart §4); listede olmayan alan hic acilmaz:
#       kayit dosyalari  : S-a record_id, op_id, group_id, split, pidx, noise_id, se_code; S-b ek olarak parent_record_id, feasible
#       attack_log       : her satirdan yalniz record_id (object_pairs_hook ile yalniz bu anahtar tutulur; evrensel satir sonu)
#       graf/yerelleştirme/katman : yalniz record_id
#       labels.json      : yalniz ust duzey anahtarlar (object_pairs_hook anahtar listesi doner; degerler ayristirmada atilir; parse_float/int/constant None)
#       points.json      : her ogeden yalniz op_id, group_id, split
#       constants.json   : yalniz group_splits
#       features_primary : IEEE39'da yalniz record_id; IEEE14'te yalniz topology_id
#     IEEE14 features_primary eslemesi (dosyada kimlik yok; kayit dosyalarindan topology_id OKUNMAZ, kart §4 izin listesi): satir sayisi esitligi + topoloji sinifi (base/n1) op_id
#     sonekinden (^g\d+_d\d+_n1\d+$ = N-1) + op_id ici ve asamalar arasi sabitlik (fp topology_id ayni op_id'nin butun satirlarinda ayni); hat kimligi dogrulanmaz.
#   - Roller: egitim dahil butun bolmeler 'structural-check'. Bu paket hicbir bolmede istatistik hesaplamaz; yalniz sayim ve gecti/kaldi yazilir.
#     Karma bolmeli dosyalar (labels.json, points.json, strata_ids.npz, features_primary.npz) erisim gunlugune split = 'mixed' ile yazilir.
#   - --groups alt kumesinde secilmeyen gruplarin kayit/graf/yerelleştirme/attack_log dosyalari ACILMAZ; fp_row/strata_row ofsetleri icin
#     secilmeyen gruplarin satir kumesi boyutu yalniz strata_ids.npz'in record_id dizisinden (sayim olarak) turetilir.
# DURDURMA [kart §5, §8]: SourceDataDefect (cikis 3: kaynak veri/on kosul ihlali), ConsistencyDefect (4: ic tutarlilik = kod kusuru), LockMismatch (5: SHA/kilit uyusmazligi).
#   Hicbir dosya yazilmaz ve --out olusturulmaz. --out varsa (bos bile olsa) uretici yazmadan durur.
# Veri ciktilarinda zaman damgasi yoktur. npz np.savez_compressed ile yazilir (numpy uyeleri sabit tarihle yazar: bayt duzeyinde yeniden uretilebilir).
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'      # AGENTS kural 7
sys.dont_write_bytecode = True
import re, json, hashlib, argparse, platform
from collections import Counter
import numpy as np

SCHEMA = 'join_table/1'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
CODE_REL = 'generator/join_table.py'
CARD_REL = 'on_kayit/Z1D_BIRLESTIRME_KARTI.md'
CARD_SHA = '4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d'

SPLITS = ('train', 'val', 'cal', 'test')
ROLE = 'structural-check'                                        # kart §4: egitim dahil butun bolmeler
STAGES = ('a', 'b')
REC_KEYS_A = ('record_id', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'se_code')                 # kart §4 kayit dosyalari
REC_KEYS_B = REC_KEYS_A + ('parent_record_id', 'feasible')
N1_OP = re.compile(r'g[0-9]+_d[0-9]+_n1[0-9]+')                  # N-1 op_id soneki (IEEE14 features_primary topoloji sinifi vekili)
ID_KEYS = ('record_id',)
POINT_KEYS = ('op_id', 'group_id', 'split')
CONST_KEYS = ('group_splits',)
FP_KEY = {'ieee14': 'topology_id', 'ieee39': 'record_id'}        # kart §4 features_primary
FP_EVIDENCE = {'ieee14': 'kod ve yapi (static.py:90, 326-332, 538-546): satir sayisi + topoloji sinifi (base/n1) op_id sonekinden + op_id ici/asamalar arasi sabitlik; hat kimligi ve satir kimligi dogrulanmadi',
               'ieee39': 'record_id (bit duzeyinde dizi esitligi)'}
FAMILIES_B = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
NOISE_K = (0, 1, 2, 3)                                           # kart §2 k = 0..3
KINDS = ('dsa_labels', 'points', 'records_a', 'records_b', 'attack_log', 'graph', 'loc', 'strata', 'features_primary')
PER_GROUP = {'a': 120, 'b': 1080}                                # kart §5
EXPECTED_ROWS = {'a': 14400, 'b': 129600}                        # kart §3 (yalniz --groups all)
EXPECTED_ROWSET = {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}            # kart §5 (yalniz --groups all)
EXPECTED_DESIGN = dict(dsa_ops=3100, dsa_rows_ge0={'a': 12400, 'b': 111600}, dsa_rows_neg={'a': 2000, 'b': 18000})    # kart §5 (yalniz --groups all)
LABEL_KEYS_PER_FILE = 1550                                       # kart §5
COLUMNS = ('record_id', 'stage', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'parent_record_id', 'rec_file', 'rec_row', 'alog_file', 'alog_line', 'dsa_file',
           'in_row_set', 'graph_file', 'graph_row', 'loc_file', 'loc_row', 'strata_row', 'fp_file', 'fp_row')          # kart §3 sirasi
DTYPES = dict(record_id='U', stage='<U2', op_id='U', group_id=np.int64, split='<U5', pidx=np.int64, noise_id=np.int64, parent_record_id='U', rec_file=np.int32, rec_row=np.int64,
              alog_file=np.int32, alog_line=np.int64, dsa_file=np.int32, in_row_set=np.bool_, graph_file=np.int32, graph_row=np.int64, loc_file=np.int32, loc_row=np.int64,
              strata_row=np.int64, fp_file=np.int32, fp_row=np.int64)

class JoinDefect(Exception):
    exit_code = 2
class SourceDataDefect(JoinDefect):      # kart §5: on kosul/kaynak veri kusuru; hicbir sey yazilmaz, kullaniciya gidilir
    exit_code = 3
class ConsistencyDefect(JoinDefect):     # ic tutarlilik ihlali = kod kusuru
    exit_code = 4
class LockMismatch(JoinDefect):          # fail-closed: kaynak SHA'si kilitle uyusmuyor ya da kilit eksik
    exit_code = 5

# ---------------------------------------------------------------- yardimcilar
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def _nc(p): return os.path.normcase(os.path.realpath(os.path.abspath(p)))

def jbytes(obj): return (json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n').encode('utf-8')

_NONE = lambda s: None

def _keys_hook(pairs):                    # labels.json: her nesne yalniz anahtar listesine indirgenir; degerler atilir
    return [k for k, _ in pairs]

def _rid_hook(pairs):                     # attack_log: yalniz record_id tutulur
    return dict((k, v) for k, v in pairs if k == 'record_id')

def parse_rid(rid, stage):
    """Kart §2: S-a a:{op_id}:{k}; S-b b:{op_id}:{k}:{aile}. Doner (op_id, group_id)."""
    p = str(rid).split(':')
    if stage == 'a':
        if len(p) != 3 or p[0] != 'a': raise SourceDataDefect(f'record_id S-a bicimi a:{{op_id}}:{{k}} degil ({rid})')
    else:
        if len(p) != 4 or p[0] != 'b' or p[3] not in FAMILIES_B: raise SourceDataDefect(f'record_id S-b bicimi b:{{op_id}}:{{k}}:{{aile}} degil ({rid})')
    if not re.fullmatch(r'[0-9]', p[2]) or int(p[2]) not in NOISE_K: raise SourceDataDefect(f'record_id gurultu indeksi k 0..3 degil ({rid})')
    op = p[1]
    m = re.fullmatch(r'g([0-9]+)(?:_[^:]*)?', op)
    if not m: raise SourceDataDefect(f'op_id cozulemedi ({rid})')
    return op, int(op.split('_')[0][1:])

# ---------------------------------------------------------------- yapilandirma
def default_layout(system, repo=REPO):
    if system == 'ieee14':
        main, ext = 'runs/full_v1', 'runs/full_v1_ext_1342feda'
        lay = dict(sa_dir='runs/static_a_0411896d', sb_dir='runs/static_b_0411896d', graph_dir='runs/ieee14_graph_v1', loc_dir='runs/ieee14_localization_v1', strata_dir='runs/ieee14_strata_v1',
                   root_lock='on_kayit/analiz_kumesi_kilidi_ieee14.json', sa_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', sb_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json',
                   g_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json', z1c_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json', z1b_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json')
    elif system == 'ieee39':
        v8 = '88d748d4'; main, ext = 'runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_297bb456'
        lay = dict(sa_dir=f'runs/ieee39_static_a_{v8}', sb_dir=f'runs/ieee39_static_b_{v8}', graph_dir=f'runs/ieee39_graph_v1_{v8}', loc_dir='runs/ieee39_localization_v1', strata_dir='runs/ieee39_strata_v1',
                   root_lock='on_kayit/analiz_kumesi_kilidi_ieee39.json', sa_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json', sb_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json',
                   g_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_{v8}.json', z1c_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_{v8}.json', z1b_lock=f'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_{v8}.json')
    else: raise SystemExit(f'bilinmeyen sistem: {system}')
    lay.update(system=system, repo=repo, labels_main=f'{main}/labels.json', labels_ext=f'{ext}/labels.json', points_main=f'{main}/points.json', points_ext=f'{ext}/points.json',
               card=CARD_REL, card_sha=CARD_SHA, per_group=dict(PER_GROUP), expected_rows=dict(EXPECTED_ROWS), expected_rowset=dict(EXPECTED_ROWSET[system]),
               expected_design=dict(EXPECTED_DESIGN), label_keys_per_file=LABEL_KEYS_PER_FILE)
    return lay

# ---------------------------------------------------------------- erisim gunlugu (bellekte; yalniz basarili kosuda yazilir; zaman damgasi yok)
class Reader:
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
        if split is not None and role != ROLE: raise RuntimeError(f'{split} bolmesi dosyasi {role} roluyle acilamaz: {path}')
        h = self.hash(path)
        e = dict(path=self.rel(path), sha256=h, role=role)
        if split is not None: e['split'] = split
        if keys is not None: e['keys'] = sorted(keys)
        self.entries.append(e)
        return h
    def bind(self, path, role, split, keys, lock_sha, what):
        """Dosyayi gunluge yazar, SHA'yi baglayan kilitle kiyaslar (fail-closed); okuma yalniz bundan sonra. Doner SHA."""
        if not os.path.exists(path): raise SourceDataDefect(f'dosya yok: {path}')
        h = self.log(path, role, split, keys)
        if lock_sha is None: raise LockMismatch(f'{what}: baglayan kilitte yok: {os.path.basename(path)}')
        if h != lock_sha: raise LockMismatch(f'{what}: SHA baglayan kilitle uyusmuyor: {os.path.basename(path)}')
        return h
    def npz(self, path, split, keys, allowed, lock_sha, what):
        bad = [k for k in keys if k not in allowed]
        if bad: raise RuntimeError(f'izin listesi disi npz anahtari istendi: {bad}')
        self.bind(path, ROLE, split, keys, lock_sha, what)
        with np.load(path, allow_pickle=False) as z:
            miss = [k for k in keys if k not in z.files]
            if miss: raise SourceDataDefect(f'{path}: eksik alanlar {miss}')
            return {k: z[k] for k in keys}
    def log_text(self):
        return ''.join(json.dumps(e, ensure_ascii=False, sort_keys=True) + '\n' for e in self.entries)

class OutDir:
    def __init__(self, path, repo, forbid):
        self.root = os.path.abspath(path); rr = os.path.abspath(repo)
        for fb in forbid:
            if _nc(self.root) == _nc(fb) or _nc(self.root).startswith(_nc(fb) + os.sep): raise SystemExit(f'--out kaynak klasor altinda olamaz: {self.root}')
        ok_ = os.path.join(rr, 'on_kayit')
        if _nc(self.root) == _nc(ok_) or _nc(self.root).startswith(_nc(ok_) + os.sep): raise SystemExit(f'--out on_kayit altinda olamaz: {self.root}')
        if _nc(self.root) == _nc(rr) or _nc(rr).startswith(_nc(self.root) + os.sep): raise SystemExit(f'--out depo koku ya da ust klasoru olamaz: {self.root}')
        self.check_absent()
    def check_absent(self):
        if os.path.exists(self.root): raise SystemExit(f'--out mevcut, uretici yazmadan durdu (kart §6): {self.root}')
    def prepare(self): self.check_absent(); os.makedirs(self.root, exist_ok=False)
    def path(self, name):
        p = os.path.abspath(os.path.join(self.root, name))
        if not p.startswith(self.root + os.sep): raise RuntimeError(f'--out disina yazma girisimi: {p}')
        return p

class FileTable:
    """files.json: dizin = liste konumu. SHA = baglayan kilitteki deger (disk SHA'sina esitligi Reader.bind'de sinanir)."""
    def __init__(self): self.items = []; self.by_path = {}
    def add(self, rel, sha, kind):
        if kind not in KINDS: raise ConsistencyDefect(f'bilinmeyen dosya turu {kind}')
        if rel in self.by_path:
            i = self.by_path[rel]
            if self.items[i]['sha256'] != sha or self.items[i]['kind'] != kind: raise ConsistencyDefect(f'files.json yinelenen giris celisiyor: {rel}')
            return i
        self.by_path[rel] = len(self.items); self.items.append(dict(index=len(self.items), path=rel, sha256=sha, kind=kind)); return self.by_path[rel]

# ---------------------------------------------------------------- girdi okuyuculari
def read_labels_keys(path):
    with open(path, encoding='utf-8') as f:
        keys = json.load(f, object_pairs_hook=_keys_hook, parse_float=_NONE, parse_int=_NONE, parse_constant=_NONE)
    if not isinstance(keys, list) or any(not isinstance(k, str) for k in keys): raise SourceDataDefect(f'{path}: ust duzey nesne degil')
    return keys

def read_points(path):
    def hook(d): return {k: d.get(k) for k in POINT_KEYS} if 'op_id' in d else d
    with open(path, encoding='utf-8') as f: obj = json.load(f, object_hook=hook)
    pts = obj.get('points') if isinstance(obj, dict) else None
    if not isinstance(pts, list): raise SourceDataDefect(f'{path}: "points" listesi yok')
    out = []
    for q in pts:
        if not isinstance(q, dict) or set(q) != set(POINT_KEYS) or not isinstance(q['op_id'], str) or not isinstance(q['split'], str) or isinstance(q['group_id'], bool) or not isinstance(q['group_id'], int):
            raise SourceDataDefect(f'{path}: points ogesi op_id/group_id/split biciminde degil')
        out.append((q['op_id'], q['group_id'], q['split']))
    return out

def read_attack_ids(path):
    """Kart §4/§5: her satirdan yalniz record_id; satir = evrensel satir sonuyla (CRLF dahil) okunan metin satiri."""
    ids = []
    with open(path, encoding='utf-8', newline=None) as f:
        for ln in f:
            ln = ln.rstrip('\n')
            try: o = json.loads(ln, object_pairs_hook=_rid_hook, parse_float=_NONE, parse_int=_NONE, parse_constant=_NONE)
            except ValueError: raise SourceDataDefect(f'{path}: satir {len(ids)} JSON degil')
            if not isinstance(o, dict) or not isinstance(o.get('record_id'), str): raise SourceDataDefect(f'{path}: satir {len(ids)} record_id yok')
            ids.append(o['record_id'])
    return ids

def select_groups(spec, group_splits):
    gs = dict(group_splits)
    if spec == 'all': return sorted(gs)
    if spec == 'train': return sorted(g for g, s in gs.items() if s == 'train')
    try: ids = [int(x) for x in str(spec).split(',') if x.strip() != '']
    except ValueError: raise SourceDataDefect(f'gecersiz --groups: {spec}')
    bad = [g for g in ids if g not in gs]
    if bad: raise SourceDataDefect(f'constants.json grup listesinde olmayan grup: {bad}')
    if not ids: raise SourceDataDefect('--groups bos')
    return sorted(set(ids))

def _u(a, what):
    if not isinstance(a, np.ndarray) or a.ndim != 1 or a.dtype.kind != 'U': raise SourceDataDefect(f'{what} <U dizisi degil')
    return a

def _same_ids(a, b):
    return a.shape == b.shape and np.array_equal(a.astype(str), b.astype(str))

# ---------------------------------------------------------------- koşu
def run_join(layout, out, groups='all', log=print):
    repo = os.path.abspath(layout['repo']); R = lambda p: p if os.path.isabs(p) else os.path.join(repo, p)
    D = {k: R(layout[k]) for k in ('sa_dir', 'sb_dir', 'graph_dir', 'loc_dir', 'strata_dir')}
    srcdirs = list(D.values()) + [os.path.dirname(R(layout['labels_main'])), os.path.dirname(R(layout['labels_ext']))]
    od = OutDir(out, repo, srcdirs)
    rd = Reader(repo); system = layout['system']; ft = FileTable()
    # --- kart ve kilitler (hepsi bu noktada, hicbir sey yazilmadan)
    card_p = R(layout['card'])
    if not os.path.exists(card_p): raise LockMismatch(f'kart yok: {layout["card"]}')
    csha = rd.log(card_p, 'card')
    if layout.get('card_sha') and csha != layout['card_sha']: raise LockMismatch(f'kart SHA beklenenle uyusmuyor: {csha} != {layout["card_sha"]}')
    lock = {}; lock_sha = {}
    for nm in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock', 'z1c_lock', 'z1b_lock'):
        p = R(layout[nm])
        if not os.path.exists(p): raise LockMismatch(f'kilit yok: {layout[nm]}')
        rd.log(p, 'lock'); lock_sha[rd.rel(p)] = rd.sha[os.path.abspath(p)]
        try:
            with open(p, encoding='utf-8') as f: lock[nm] = json.load(f)
        except ValueError: raise LockMismatch(f'kilit JSON degil: {layout[nm]}')
        if not isinstance(lock[nm], dict): raise LockMismatch(f'kilit nesne degil: {layout[nm]}')
    bn = lambda p: os.path.basename(str(p).rstrip('/\\'))
    for nm, key, d, field in (('sa_lock', 'static_a_files', D['sa_dir'], 'run_dir'), ('sb_lock', 'static_b_files', D['sb_dir'], 'run_dir'), ('g_lock', 'graph_files', D['graph_dir'], 'graph_dir'),
                              ('z1c_lock', 'files', D['loc_dir'], 'dir'), ('z1b_lock', 'files', D['strata_dir'], 'dir')):
        L = lock[nm]
        if bn(L.get(field, '')) != bn(d): raise LockMismatch(f'{nm} {field} ({L.get(field)}) kaynak klasorle ({d}) uyusmuyor')
        if not isinstance(L.get(key), dict): raise LockMismatch(f'{nm}: {key} yok')
    for nm in ('z1c_lock', 'z1b_lock'):
        if lock[nm].get('package') != ('Z1c' if nm == 'z1c_lock' else 'Z1b') or lock[nm].get('system') != system: raise LockMismatch(f'{nm} paket/sistem uyusmuyor')
        if not isinstance(lock[nm].get('lock_files'), dict): raise LockMismatch(f'{nm}: lock_files yok')
    sha_of = lambda nm: rd.sha[os.path.abspath(R(layout[nm]))]
    for nm in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock'):                   # Z1c ve Z1b kilitlerinin kayitli kilit SHA'lari diskle ayni
        rel = rd.rel(R(layout[nm]))
        for zn in ('z1c_lock', 'z1b_lock'):
            if lock[zn]['lock_files'].get(rel) != sha_of(nm): raise LockMismatch(f'{zn}: lock_files {rel} diskle uyusmuyor ya da yok')
    if lock['z1b_lock']['lock_files'].get(rd.rel(R(layout['z1c_lock']))) != sha_of('z1c_lock'): raise LockMismatch('z1b_lock: Z1c kilidi SHA diskle uyusmuyor ya da yok')
    for key, nm in (('root_lock_sha', 'root_lock'), ('sa_lock_sha', 'sa_lock'), ('sb_lock_sha', 'sb_lock')):
        if key in lock['g_lock'] and lock['g_lock'][key] != sha_of(nm): raise LockMismatch(f'G kilidindeki {key} diskle uyusmuyor')
    root_sha = lock['root_lock'].get('sha256')
    if not isinstance(root_sha, dict): raise LockMismatch('ana kilitte sha256 yok')
    LA, LB, LG = lock['sa_lock']['static_a_files'], lock['sb_lock']['static_b_files'], lock['g_lock']['graph_files']
    LL, LS = lock['z1c_lock']['files'], lock['z1b_lock']['files']
    # --- constants.json (S-b klasoru; SHA'si Sb ek kilidinde): yalniz group_splits
    cpath = os.path.join(D['sb_dir'], 'constants.json')
    rd.bind(cpath, ROLE, None, CONST_KEYS, LB.get('constants.json'), 'constants.json')
    with open(cpath, encoding='utf-8') as f: consts = json.load(f)
    if not isinstance(consts, dict) or not isinstance(consts.get('group_splits'), dict): raise SourceDataDefect('constants.json group_splits yok')
    try: gsplit = {int(k): v for k, v in consts['group_splits'].items()}
    except ValueError: raise SourceDataDefect('group_splits anahtarlari tamsayi degil')
    del consts
    if not gsplit or set(gsplit.values()) - set(SPLITS): raise SourceDataDefect('group_splits bos ya da gecersiz bolme degeri iceriyor')
    gids = select_groups(groups, gsplit); full = groups == 'all'
    # --- points ve labels (karma bolmeli; split = mixed)
    pts = {}; points_sha = {}
    for nm in ('points_main', 'points_ext'):
        p = R(layout[nm]); rel = rd.rel(p)
        points_sha[rel] = rd.bind(p, ROLE, 'mixed', POINT_KEYS, root_sha.get(rel), 'points.json')
        ft.add(rel, points_sha[rel], 'points')
    for nm in ('points_main', 'points_ext'):
        p = R(layout[nm]); rel = rd.rel(p)
        for op, g, sp in read_points(p):
            if op in pts: raise SourceDataDefect(f'{rel}: op_id points birlesiminde birden fazla ({op})')
            m = re.fullmatch(r'g([0-9]+)(?:_[^:]*)?', op)
            if not m or int(op.split('_')[0][1:]) != g: raise SourceDataDefect(f'{rel}: points group_id op_id ile uyusmuyor ({op})')
            if g not in gsplit or gsplit[g] != sp: raise SourceDataDefect(f'{rel}: points split/group_id constants.json group_splits ile tutarsiz ({op})')
            pts[op] = (g, sp)
    dsa = {}; label_sha = {}; label_keysets = []
    for i, nm in enumerate(('labels_main', 'labels_ext')):
        p = R(layout[nm]); rel = rd.rel(p)
        label_sha[rel] = rd.bind(p, ROLE, 'mixed', ('op_id',), root_sha.get(rel), 'labels.json')
        fi = ft.add(rel, label_sha[rel], 'dsa_labels')
        ks = read_labels_keys(p)
        if len(set(ks)) != len(ks): raise SourceDataDefect(f'{rel}: yinelenen anahtar')
        if len(ks) != layout['label_keys_per_file']: raise SourceDataDefect(f'{rel}: anahtar sayisi {len(ks)}, beklenen {layout["label_keys_per_file"]}')
        miss = [k for k in ks if k not in pts]
        if miss: raise SourceDataDefect(f'{rel}: labels anahtari points.json birlesiminde yok ({len(miss)} adet)')
        label_keysets.append(set(ks))
        for k in ks: dsa[k] = fi
    if label_keysets[0] & label_keysets[1]: raise SourceDataDefect('iki labels.json anahtar kumesi ayrik degil')
    # --- katman ve ozellik dosyalari (karma; yalniz record_id / IEEE14 features_primary topology_id)
    sp_ = os.path.join(D['strata_dir'], 'strata_ids.npz'); rel_s = rd.rel(sp_)
    S = rd.npz(sp_, 'mixed', ID_KEYS, ID_KEYS, LS.get('strata_ids.npz'), 'strata_ids.npz'); strata_ids = _u(S['record_id'], 'strata record_id')
    strata_file = ft.add(rel_s, LS['strata_ids.npz'], 'strata')
    strata_cnt = Counter(); last = (-1, -1)
    for r in strata_ids.tolist():
        p = r.split(':')
        if len(p) < 2 or p[0] not in STAGES: raise SourceDataDefect(f'strata record_id biciminde degil ({r})')
        try: g = int(p[1].split('_')[0][1:])
        except ValueError: raise SourceDataDefect(f'strata op_id cozulemedi ({r})')
        if g not in gsplit: raise SourceDataDefect(f'strata grubu constants.json grup listesinde yok ({r})')
        k = (STAGES.index(p[0]), g)
        if k < last: raise SourceDataDefect('strata satir sirasi (asama, group_id artan) degil')
        last = k; strata_cnt[(p[0], g)] += 1
    FPK = FP_KEY[system]; fp = {}; fp_file = {}
    for st in STAGES:
        pth = os.path.join(D['sa_dir' if st == 'a' else 'sb_dir'], 'features_primary.npz'); rel = rd.rel(pth)
        fp[st] = _u(rd.npz(pth, 'mixed', (FPK,), (FPK,), (LA if st == 'a' else LB).get('features_primary.npz'), f'features_primary S-{st}')[FPK], f'features_primary {FPK}')
        fp_file[st] = ft.add(rel, (LA if st == 'a' else LB)['features_primary.npz'], 'features_primary')
    # --- grup dosyalari: once S-a, sonra S-b (parent_record_id icin tum secili S-a kimlikleri gerekir)
    res = {}; rowset_cnt = {}; a_ids = set(); all_ids = set(); op_seen = set(); topo_of = {}
    rec_keys = {'a': REC_KEYS_A, 'b': REC_KEYS_B}
    extra = ()
    for stage in STAGES:
        for gid in gids:
            split = gsplit[gid]; nm = f'records_g{gid}.npz'
            rp = os.path.join(D['sa_dir' if stage == 'a' else 'sb_dir'], nm); rrel = rd.rel(rp)
            lk = (LA if stage == 'a' else LB).get(nm)
            keys = rec_keys[stage] + extra
            A = rd.npz(rp, split, keys, keys, lk, f'kayit dosyasi S-{stage}')
            n = len(A['record_id'])
            for k in keys:
                if len(A[k]) != n: raise SourceDataDefect(f'{rp}: {k} uzunlugu uyusmuyor')
            if n != layout['per_group'][stage]: raise SourceDataDefect(f'{rp}: satir sayisi {n}, beklenen {layout["per_group"][stage]}')
            for k in ('record_id', 'op_id', 'split', 'se_code') + (('parent_record_id',) if stage == 'b' else ()) + extra: _u(A[k], f'{rp}: {k}')
            for k in ('group_id', 'pidx', 'noise_id') + (('feasible',) if stage == 'b' else ()):
                if A[k].dtype.kind not in 'iu' or A[k].ndim != 1: raise SourceDataDefect(f'{rp}: {k} tamsayi dizisi degil')
            rid = A['record_id']; rl = rid.tolist(); ol = A['op_id'].tolist()
            if len(set(rl)) != n or (all_ids & set(rl)): raise SourceDataDefect(f'{rp}: record_id sistem icinde tekil degil')
            all_ids.update(rl)
            if stage == 'a': a_ids.update(rl)
            gl = A['group_id'].tolist(); sl = A['split'].tolist()
            for r, o, g, s in zip(rl, ol, gl, sl):
                op, g_ = parse_rid(r, stage)
                if op != o or g_ != g or g != gid: raise SourceDataDefect(f'{rp}: op_id/group_id record_id cozumuyle ya da dosyayla uyusmuyor ({r})')
                if s != split: raise SourceDataDefect(f'{rp}: kayit split degeri constants.json group_splits ile uyusmuyor ({r})')
                if o not in pts or pts[o] != (gid, split): raise SourceDataDefect(f'{rp}: op_id points birlesiminde yok ya da split/group_id tutarsiz ({r})')
            se_ok = A['se_code'] == 'ok'
            if stage == 'b':
                if not np.isin(A['feasible'], (0, 1)).all(): raise SourceDataDefect(f'{rp}: feasible {{0,1}} disinda')
                keep = se_ok & (A['feasible'] == 1)
                if (A['parent_record_id'] == '').any(): raise SourceDataDefect(f'{rp}: bos parent_record_id')
            else: keep = se_ok
            rec_i = ft.add(rrel, lk, 'records_' + stage); alog_i = -1
            if stage == 'b':
                ap = os.path.join(D['sb_dir'], f'attack_log_g{gid}.jsonl'); an = f'attack_log_g{gid}.jsonl'
                rd.bind(ap, ROLE, split, ID_KEYS, LB.get(an), 'attack_log')
                alog_i = ft.add(rd.rel(ap), LB[an], 'attack_log')
                al = read_attack_ids(ap)
                if len(al) != n or al != rl: raise SourceDataDefect(f'{ap}: attack_log satir i record_id degeri kayit dosyasi satiri i ile ayni degil')
            sel = np.flatnonzero(keep); ids_rs = rid[sel]
            gi = li = -1
            for kind, d, lockd, fn_tpl in (('graph', D['graph_dir'], LG, 'graph_records_s%s_g%d.npz'), ('loc', D['loc_dir'], LL, 'labels_loc_s%s_g%d.npz')):
                fn = fn_tpl % (stage, gid); pth = os.path.join(d, fn)
                G = rd.npz(pth, split, ID_KEYS, ID_KEYS, lockd.get(fn), kind + ' dosyasi')
                if not _same_ids(_u(G['record_id'], f'{pth}: record_id'), ids_rs): raise SourceDataDefect(f'{pth}: record_id dizisi satir kumesinin kaynak siradaki dizisiyle ayni degil')
                idx = ft.add(rd.rel(pth), lockd[fn], kind)
                if kind == 'graph': gi = idx
                else: li = idx
            rank = np.where(keep, np.cumsum(keep) - 1, -1).astype(np.int64)
            res[(stage, gid)] = dict(A=A, keep=keep, rank=rank, n=n, rec_i=rec_i, alog_i=alog_i, graph_i=gi, loc_i=li, ids_rs=ids_rs)
            rowset_cnt[(stage, gid)] = int(keep.sum())
            if stage == 'b':
                par = A['parent_record_id'].tolist()
                bad = [r for r in par if r not in a_ids]
                if bad: raise SourceDataDefect(f'{rp}: parent_record_id var olan bir S-a kaydi degil ({len(bad)} adet)')
            log(f'[{system} S-{stage} g{gid} {split}] {n} kayit, satir kumesi {rowset_cnt[(stage, gid)]}')
    # --- satir kumesi boyutlari: islenen gruplar kayittan; secilmeyenler strata sayimindan (yalniz sayim)
    cnt = {}
    for st in STAGES:
        for g in sorted(gsplit):
            if (st, g) in rowset_cnt:
                if strata_cnt.get((st, g), 0) != rowset_cnt[(st, g)]: raise SourceDataDefect(f'strata sayimi satir kumesiyle uyusmuyor (S-{st} g{g})')
                cnt[(st, g)] = rowset_cnt[(st, g)]
            else: cnt[(st, g)] = strata_cnt.get((st, g), 0)
    order_all = [(st, g) for st in STAGES for g in sorted(gsplit)]
    strata_off = {}; o = 0
    for k in order_all: strata_off[k] = o; o += cnt[k]
    if len(strata_ids) != o: raise SourceDataDefect('strata_ids.npz satir sayisi toplam satir kumesi ile uyusmuyor')
    fp_off = {}
    for st in STAGES:
        o = 0
        for g in sorted(gsplit): fp_off[(st, g)] = o; o += cnt[(st, g)]
        if len(fp[st]) != o: raise SourceDataDefect(f'features_primary S-{st} satir sayisi {len(fp[st])} != satir kumesi toplami {o}')
    fp_topo_of_op = {}
    for (stage, gid), r in res.items():
        c = cnt[(stage, gid)]; so = strata_off[(stage, gid)]; fo = fp_off[(stage, gid)]
        if not _same_ids(strata_ids[so:so + c], r['ids_rs']): raise SourceDataDefect(f'strata record_id dizisi satir kumesiyle ayni degil (S-{stage} g{gid})')
        if system == 'ieee39':
            if not _same_ids(fp[stage][fo:fo + c], r['ids_rs']): raise SourceDataDefect(f'features_primary record_id dizisi satir kumesiyle ayni degil (S-{stage} g{gid})')
        else:       # IEEE14: kayit dosyalarindan topology_id okunmaz; satir sayisi yukarida sinandi; topoloji sinifi op_id sonekinden; op_id ici/asamalar arasi sabitlik
            fv = fp[stage][fo:fo + c].tolist(); ov = r['A']['op_id'][r['keep']].tolist()
            for v, o in zip(fv, ov):
                n1 = N1_OP.fullmatch(o) is not None
                if (v == 'base') == n1 or (n1 and not (v.startswith('n1:') and len(v) > 3)): raise SourceDataDefect(f'features_primary topology_id sinifi op_id sonekiyle uyusmuyor (S-{stage} g{gid})')
                if fp_topo_of_op.setdefault(o, v) != v: raise SourceDataDefect(f'features_primary topology_id ayni op_id icinde ya da asamalar arasinda sabit degil (S-{stage} g{gid})')
    # --- tablo: once sa, sonra sb; group_id artan; grup icinde kaynak sirasi (kart §3)
    cols_by = {c: [] for c in COLUMNS}
    for stage in STAGES:
        for gid in gids:
            r = res[(stage, gid)]; A = r['A']; n = r['n']; keep = r['keep']; rank = r['rank']
            dsa_f = np.array([dsa.get(o, -1) for o in A['op_id'].tolist()], np.int32)
            neg = np.full(n, -1, np.int64)
            c = dict(record_id=A['record_id'], stage=np.full(n, 's' + stage, '<U2'), op_id=A['op_id'], group_id=np.full(n, gid, np.int64), split=A['split'].astype('<U5'),
                     pidx=A['pidx'].astype(np.int64), noise_id=A['noise_id'].astype(np.int64),
                     parent_record_id=A['parent_record_id'] if stage == 'b' else np.full(n, '', '<U1'),
                     rec_file=np.full(n, r['rec_i'], np.int32), rec_row=np.arange(n, dtype=np.int64),
                     alog_file=np.full(n, r['alog_i'], np.int32), alog_line=np.arange(n, dtype=np.int64) if stage == 'b' else neg.copy(), dsa_file=dsa_f, in_row_set=keep.copy(),
                     graph_file=np.where(keep, r['graph_i'], -1).astype(np.int32), graph_row=rank.copy(), loc_file=np.where(keep, r['loc_i'], -1).astype(np.int32), loc_row=rank.copy(),
                     strata_row=np.where(keep, strata_off[(stage, gid)] + rank, -1).astype(np.int64),
                     fp_file=np.where(keep, fp_file[stage], -1).astype(np.int32), fp_row=np.where(keep, fp_off[(stage, gid)] + rank, -1).astype(np.int64))
            for k in COLUMNS: cols_by[k].append(c[k])
    tab = {k: np.concatenate(v) for k, v in cols_by.items()}
    del cols_by
    N = len(tab['record_id'])
    for k in COLUMNS:
        if len(tab[k]) != N: raise ConsistencyDefect('sutun uzunluklari esit degil')
        dt = DTYPES[k]
        if dt == 'U':
            if tab[k].dtype.kind != 'U': raise ConsistencyDefect(f'{k} <U degil')
        elif tab[k].dtype != np.dtype(dt): raise ConsistencyDefect(f'{k} dtype {tab[k].dtype} != {np.dtype(dt)}')
    if len(set(tab['record_id'].tolist())) != N: raise ConsistencyDefect('record_id tablo genelinde yinelenen')
    ins = tab['in_row_set']
    for k in ('graph_row', 'loc_row', 'strata_row', 'fp_row', 'graph_file', 'loc_file', 'fp_file'):
        if ((tab[k] >= 0) != ins).any(): raise ConsistencyDefect(f'in_row_set <=> {k} >= 0 ihlali')
    sb_ = tab['stage'] == 'sb'
    if ((tab['alog_file'] >= 0) != sb_).any() or ((tab['alog_line'] >= 0) != sb_).any() or (tab['rec_file'] < 0).any() or (tab['rec_row'] < 0).any(): raise ConsistencyDefect('rec/alog gostergeleri asama kuralina uymuyor')
    if (tab['dsa_file'] >= len(ft.items)).any() or (tab['rec_file'] >= len(ft.items)).any(): raise ConsistencyDefect('dosya dizini files.json disinda')
    # --- sayimlar (yalniz sayim) ve beklenen sayilar (yalniz --groups all)
    rows_stage = {'S-a': int((tab['stage'] == 'sa').sum()), 'S-b': int(sb_.sum())}
    rowset_stage = {'S-a': int((ins & ~sb_).sum()), 'S-b': int((ins & sb_).sum())}
    dsa_ge0 = tab['dsa_file'] >= 0
    dsa_stage = {'S-a': int((dsa_ge0 & ~sb_).sum()), 'S-b': int((dsa_ge0 & sb_).sum())}
    neg_stage = {'S-a': int((~dsa_ge0 & ~sb_).sum()), 'S-b': int((~dsa_ge0 & sb_).sum())}
    if full:
        ex = layout.get('expected_rows')
        if ex and rows_stage != {'S-a': ex['a'], 'S-b': ex['b']}: raise SourceDataDefect(f'kart §3 beklenen satir sayilari {ex}, bulunan {rows_stage}')
        ex = layout.get('expected_rowset')
        if ex and rowset_stage != {'S-a': ex['a'], 'S-b': ex['b']}: raise SourceDataDefect(f'kart §5 beklenen satir kumesi sayilari {ex}, bulunan {rowset_stage}')
        ed = layout.get('expected_design')
        if ed:
            if len(dsa) != ed['dsa_ops']: raise SourceDataDefect(f'DSA anahtari olan op_id {len(dsa)}, beklenen {ed["dsa_ops"]}')
            if dsa_stage != {'S-a': ed['dsa_rows_ge0']['a'], 'S-b': ed['dsa_rows_ge0']['b']} or neg_stage != {'S-a': ed['dsa_rows_neg']['a'], 'S-b': ed['dsa_rows_neg']['b']}:
                raise SourceDataDefect(f'dsa_file satir sayilari beklenenle uyusmuyor: >=0 {dsa_stage}, -1 {neg_stage}')
    crow = []
    for sp in SPLITS:
        for st in STAGES:
            m = (tab['split'] == sp) & (tab['stage'] == 's' + st)
            if not m.any(): continue
            crow.append([sp, 's' + st, int(m.sum()), int((m & ins).sum()), int((m & dsa_ge0).sum()), int(len(np.unique(tab['op_id'][m & dsa_ge0])))])
    if sum(r[2] for r in crow) != N: raise ConsistencyDefect('sayim toplami satir sayisiyla uyusmuyor')
    counts = dict(columns=['split', 'stage', 'n_rows', 'n_in_row_set', 'n_dsa_file_ge0', 'n_dsa_distinct_op_id'], rows=crow,
                  rule='bolme x asama basina: satir sayisi; satir kumesindeki satir sayisi; dsa_file >= 0 olan satir sayisi; DSA anahtari olan farkli op_id sayisi; yalniz sayim; kart §6')
    # --- yazma oncesi tum dosya bilgileri
    src = {k: {it['path']: it['sha256'] for it in ft.items if it['kind'] == k} for k in KINDS}
    report = dict(schema=SCHEMA, system=system, groups_spec=groups, group_ids=gids, card_file=CARD_REL, card_sha256=csha, n_table_rows=N, rows=dict(sorted(rows_stage.items())),
                  rows_in_row_set=dict(sorted(rowset_stage.items())), rows_dsa_file_ge0=dict(sorted(dsa_stage.items())), rows_dsa_file_neg=dict(sorted(neg_stage.items())),
                  n_dsa_op_ids=len(dsa), n_files=len(ft.items), points_union_n=len(pts), counts=counts, fp_mapping=dict(key=FPK, evidence=FP_EVIDENCE[system]),
                  preconditions=dict(passed=True, expected_counts_checked=bool(full), note='kart §5 on kosullarinin hepsi saglandi (aksi kosuyu durdurur ve hicbir sey yazilmaz)'),
                  hygiene=dict(role_all_splits=ROLE, statistics='yok; yalniz sayim ve gecti/kaldi', mixed_split_files=['labels.json', 'points.json', 'strata_ids.npz', 'features_primary.npz'],
                               reads=dict(records_a=list(REC_KEYS_A), records_b=list(REC_KEYS_B), ieee14_fp_topology_proxy='row count + base/n1 class from op_id suffix + within-op/cross-stage constancy; record topology_id not read; line identity not verified', attack_log=['record_id'], graph=['record_id'], loc=['record_id'],
                                          strata=['record_id'], labels=['top-level keys'], points=list(POINT_KEYS), constants=list(CONST_KEYS), features_primary_key=FPK)),
                  source_sha256=dict(card=csha, locks=dict(sorted(lock_sha.items())), constants=rd.sha[os.path.abspath(cpath)], files={k: dict(sorted(v.items())) for k, v in src.items() if v}))
    schema = build_schema(system, csha)
    # --- yazma asamasi
    od.prepare()
    np.savez_compressed(od.path('join_table.npz'), allow_pickle=False, **{c: tab[c] for c in COLUMNS})
    with open(od.path('files.json'), 'wb') as f: f.write(jbytes(dict(schema='join_files/1', system=system, files=ft.items)))
    with open(od.path('schema.json'), 'wb') as f: f.write(jbytes(schema))
    with open(od.path('report.json'), 'wb') as f: f.write(jbytes(report))
    with open(od.path('access_log.jsonl'), 'w', encoding='utf-8', newline='\n') as f: f.write(rd.log_text())
    files = {fn: file_sha(od.path(fn)) for fn in sorted(os.listdir(od.root)) if fn != 'manifest.json'}
    man = dict(schema=SCHEMA, system=system, code_file=CODE_REL, code_sha256=file_sha(os.path.abspath(__file__)), card_file=CARD_REL, card_sha256=csha, groups_spec=groups, group_ids=gids,
               columns=list(COLUMNS), files=files, n_table_rows=N, input_files={k: dict(sorted(v.items())) for k, v in src.items() if v}, constants_sha256=rd.sha[os.path.abspath(cpath)],
               locks=dict(sorted(lock_sha.items())), numpy=np.__version__, python=platform.python_version(),
               blas_env={k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')}, access_log_entries=len(rd.entries))
    with open(od.path('manifest.json'), 'wb') as f: f.write(jbytes(man))
    return report

def build_schema(system, card_sha):
    col = lambda n, dt, v, m='': dict(name=n, dtype=dt, value=v, missing=m)
    columns = [col('record_id', '<U', 'kaynak deger'), col('stage', '<U2', "'sa' / 'sb'"), col('op_id', '<U', "record_id'den cozulur; kayittaki op_id ile esit"),
               col('group_id', 'int64', "op_id'den cozulur; kayittaki group_id ile esit"), col('split', '<U5', "kayittaki deger; constants.json group_splits ile esit"),
               col('pidx', 'int64', 'kayittaki deger'), col('noise_id', 'int64', 'kayittaki deger'), col('parent_record_id', '<U', "S-b'de kayittaki deger", "S-a'da ''"),
               col('rec_file', 'int32', 'kayit dosyasi dizini (files.json)'), col('rec_row', 'int64', 'kayit dosyasi satiri (0 tabanli)'),
               col('alog_file', 'int32', "S-b'de attack_log dosyasi dizini", "S-a'da -1"), col('alog_line', 'int64', "S-b'de attack_log 0 tabanli satir", "S-a'da -1"),
               col('dsa_file', 'int32', "op_id bir labels.json anahtariysa o dosyanin dizini", 'degilse -1'),
               col('in_row_set', 'bool', "S-a'da se_code = ok; S-b'de feasible = 1 ve se_code = ok"),
               col('graph_file', 'int32', 'satir kumesindeyse graf dosyasi dizini', 'satir kumesinde degilse -1'), col('graph_row', 'int64', 'graf dosyasi satiri', 'satir kumesinde degilse -1'),
               col('loc_file', 'int32', 'satir kumesindeyse yerellestirme dosyasi dizini', 'satir kumesinde degilse -1'), col('loc_row', 'int64', 'yerellestirme dosyasi satiri', 'satir kumesinde degilse -1'),
               col('strata_row', 'int64', 'satir kumesindeyse strata_ids.npz satiri', 'satir kumesinde degilse -1'),
               col('fp_file', 'int32', "satir kumesindeyse asamanin features_primary.npz dosyasi dizini", 'satir kumesinde degilse -1'),
               col('fp_row', 'int64', "satir kumesindeyse asamanin features_primary.npz satiri", 'satir kumesinde degilse -1')]
    return dict(
        schema='join_schema/1', system=system, card_file=CARD_REL, card_sha256=card_sha, table_file='join_table.npz', files_json='files.json', columns=columns, column_order=list(COLUMNS),
        record_id_resolution=dict(rule='S-a: record_id = a:{op_id}:{k}, k = 0..3 (gurultu ornegi). S-b: record_id = b:{op_id}:{k}:{aile}; parent_record_id S-a kaydidir. op_id = record_id.split(":")[1]; group_id = int(op_id.split("_")[0][1:]). '
                                       'Ayni kural generator/export_graph.py:203-207 ile belgelidir.',
                                  attack_family_note="record_id'nin dorduncu parcasi attack_family'dir ve c_A'yi belirler; ayri aile sutunu bu yuzden yoktur."),
        dsa_key='DSA etiketinin anahtari op_id seklindedir; ayri anahtar sutunu yoktur; dsa_file >= 0 anahtarin var oldugunu gosterir.',
        order_and_row_set=dict(rows='sistemin butun kayitlari (S-a 14.400, S-b 129.600; toplam 144.000); kayitlar suzulmez, satir kumesi suzgeci in_row_set sutunuyla gosterilir',
                               order="once 'sa' sonra 'sb'; group_id artan; grup icinde kaynak records_g<N>.npz sirasi",
                               row_set="S-a'da se_code = ok; S-b'de feasible = 1 ve se_code = ok; graf, yerellestirme, katman ve features_primary satirlari yalniz satir kumesi icin vardir; "
                                       'bu dosyalarin satir sirasi satir kumesinin kaynak siradaki sirasidir (graf/yerellestirme/katman: record_id dizisi bit duzeyinde ayni; strata_ids.npz: once sa sonra sb)'),
        features_primary_mapping=dict(system=system, key=FP_KEY[system], evidence=FP_EVIDENCE[system],
                                      note=("IEEE39: features_primary.npz'de record_id vardir; eslestirme kimlikle dogrulanmistir." if system == 'ieee39' else
                                            "IEEE14: features_primary.npz'de kimlik yoktur; esleme uretim kodunun sirasindan gelir (static.py:90, 326-332, 538-546: gruplar artan, grup icinde kayit sirasi, satir kumesi suzgeci); "
                                            "sinanan: asama basina satir sayisi esitligi; topoloji sinifi (base/n1) op_id sonekinden (g<N>_d<M>_n1<j> = N-1; features_primary topology_id 'base' <=> N-1 degil, N-1 icin 'n1:' + hat adi); "
                                            "features_primary topology_id degerinin ayni op_id'nin butun satirlarinda ve S-a/S-b asamalari arasinda sabit olmasi. Kayit dosyalarindan topology_id okunmaz (kart §4); hat kimligi ve satir kimligi dogrulanmamistir. "
                                            "Esleme kimlikle degil kod ve yapiyla dogrulanmistir.")),
        files_json_kinds=list(KINDS),
        usage_notes=[
            "(i) Tablonun hicbir sutunu model girdisi degildir; kimlikler, bolme ve in_row_set (feasible'dan turer) meta alandir (on_kayit/M1_MODELLEME_5_9.md §1.2). "
            "record_id'nin dorduncu parcasi attack_family'dir ve c_A'yi belirler; ayri aile sutunu bu yuzden yoktur.",
            "(ii) dsa_file >= 0 yalniz anahtarin varligini gosterir, DSA kapsamini gostermez: her dosyadaki 50 N-1 noktasi G = 0'dir; kapsam suzgeci ilgili on kayitta etiket dosyasindaki G ile uygulanir.",
            '(iii) Test ve kalibrasyon satirlarinin gostergeleri on kayitli tek acilistan (IEEE14 M2-c, IEEE39 M-39) once izlenmez.'],
        hygiene='tabloda etiket ya da olcum degeri yoktur (y*, CCT, marj, G, c, a, z, x_hat, J, y_target ve benzerleri kopyalanmaz); yalniz kimlik, bolme ve dosya/satir gostergeleri.')

def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-d A4 birlestirme tablosu ureticisi')
    ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39'])
    ap.add_argument('--out', required=True)
    ap.add_argument('--groups', default='all', help='all | train | virgulle grup listesi (yalniz kod sinamasi icin; asil kosu all)')
    a = ap.parse_args(argv)
    out = a.out if os.path.isabs(a.out) else os.path.join(REPO, a.out)
    try: rep = run_join(default_layout(a.system), out, a.groups)
    except JoinDefect as e:
        print(f'DURDU [{type(e).__name__}]: {e}', file=sys.stderr); return e.exit_code
    print(json.dumps(dict(system=a.system, groups=a.groups, n_table_rows=rep['n_table_rows'], rows=rep['rows'], rows_in_row_set=rep['rows_in_row_set'], n_files=rep['n_files']), ensure_ascii=False))
    return 0

if __name__ == '__main__':
    sys.exit(main())
