# Z1-d A4 birlestirme tablosunun BAGIMSIZ denetcisi (on_kayit/Z1D_BIRLESTIRME_KARTI.md §6 "Bagimsiz denetim"; AGENTS kural 5).
# BAGIMSIZLIK: uretici betiklerden (join_table.py, code_test_join.py) HICBIR SEY ice aktarmaz, onlari acmaz; generator/ altindan hicbir modul ice aktarmaz. Yalniz numpy + standart kutuphane.
# Her sey karttan ve kaynak dosyalardan yeniden turetilir; uretici ciktisiyla (join_table.npz, files.json, report.json, manifest.json, access_log.jsonl, schema.json) karsilastirilir.
#   python audit_join.py <run_dir> --system {ieee14,ieee39} [--groups 0,3,5-7] [--proj-root DIR] [--overwrite]
# Yazdigi tek yerler: <run_dir>/audit.json ve <run_dir>/audit_access_log.jsonl (--overwrite olmadan mevcut dosyanin ustune yazmaz).
# Test hijyeni (kart §1, §4, §6): roller egitim/dogrulama 'structural-check', test/kalibrasyon 'count'; karma bolmeli dosyalar (labels.json, points.json, strata_ids.npz, features_primary.npz) split = 'mixed',
#   rol 'count'. Okunan alanlar kart §4 izin listesiyle sinirlidir (kayit: record_id, op_id, group_id, split, pidx, noise_id, parent_record_id, feasible, se_code; attack_log/graf/yerellestirme/katman:
#   yalniz record_id; labels.json: yalniz ust duzey anahtarlar; points.json: op_id, group_id, split; constants.json: group_splits; features_primary: IEEE39 record_id, IEEE14 topology_id).
#   audit.json yalniz esitlik sonucu ve sayim icerir; uyusmazlik ornekleri (record_id) yalniz egitim/dogrulama satirlari icin yazilir.
# --groups: yalniz kod sinamasi icin. Uretici tablosu AYNI grup alt kumesi uzerinde kurulmus olmalidir (satirlar yalniz secilen gruplar; strata_row ve fp_row tam dosyadaki gercek konumdur); bu kipte
#   toplam/tasarim sayisi beklentileri ve tam dosya sira esitligi atlanir (satir basina gosterge izleme ve dosya-basina sira esitligi korunur) ve audit.json 'delivery_verdict' = false olur.
# Cikis kodu: gecerse 0, kalirsa 1, mevcut audit.json varsa ve --overwrite yoksa 2.
import os, sys, re, json, hashlib, time, argparse
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
VERSION = 'audit_join 1.0'
HEX64 = re.compile(r'[0-9a-f]{64}')
CARD_REL = 'on_kayit/Z1D_BIRLESTIRME_KARTI.md'
CARD_SHA = '4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d'   # dondurulmus kartin tam SHA-256 degeri (gorev tanimi)
SPLITS = ('train', 'val', 'cal', 'test')
RESTRICTED = ('test', 'cal')
ROLE_FOR = dict(train='structural-check', val='structural-check', cal='count', test='count')   # kart §6 denetci rolleri
FAMS_B = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
TAG = {'a': 'sa', 'b': 'sb'}
KINDS = ('dsa_labels', 'points', 'records_a', 'records_b', 'attack_log', 'graph', 'loc', 'strata', 'features_primary')
OUT_FILES = ('join_table.npz', 'files.json', 'report.json', 'manifest.json', 'access_log.jsonl', 'schema.json')
COLUMNS = ('record_id', 'stage', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'parent_record_id', 'rec_file', 'rec_row', 'alog_file', 'alog_line', 'dsa_file', 'in_row_set',
           'graph_file', 'graph_row', 'loc_file', 'loc_row', 'strata_row', 'fp_file', 'fp_row')
DTYPE = dict(record_id=('U', None), stage=('U', '<U2'), op_id=('U', None), group_id=('i', 'int64'), split=('U', '<U5'), pidx=('i', 'int64'), noise_id=('i', 'int64'),
             parent_record_id=('U', None), rec_file=('i', 'int32'), rec_row=('i', 'int64'), alog_file=('i', 'int32'), alog_line=('i', 'int64'), dsa_file=('i', 'int32'),
             in_row_set=('b', 'bool'), graph_file=('i', 'int32'), graph_row=('i', 'int64'), loc_file=('i', 'int32'), loc_row=('i', 'int64'), strata_row=('i', 'int64'),
             fp_file=('i', 'int32'), fp_row=('i', 'int64'))
REC_FIELDS = ('record_id', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'se_code')          # kart §4: S-a okuma listesi
REC_FIELDS_B = REC_FIELDS + ('parent_record_id', 'feasible')                                     # S-b okuma listesi
ALLOWED_FIELDS = {   # kart §4 izin listesi; uretici erisim gunlugundeki 'fields'/'keys' bu kumelerin altkumesi olmali (ad bicimleri normalize edilir)
    'records_a': set(REC_FIELDS), 'records_b': set(REC_FIELDS_B), 'attack_log': {'record_id'}, 'graph': {'record_id'}, 'loc': {'record_id'}, 'strata': {'record_id'},
    'dsa_labels': {'op_id', 'keys', 'toplevelkeys', 'topkeys', 'opids', 'toplevel'}, 'points': {'op_id', 'group_id', 'split'}, 'constants': {'group_splits'},
    'features_primary': {'record_id', 'topology_id'}}
MIXED_KINDS = ('dsa_labels', 'points', 'strata')            # kart §1: split = mixed zorunlu
EXP_FULL = dict(n_a_group=120, n_b_group=1080, rows_a=14400, rows_b=129600, n_groups=120, n_points=3600, n_keys_file=1550, n_dsa_ops=3100,
                dsa_rows_a=12400, dsa_rows_b=111600, nodsa_a=2000, nodsa_b=18000)


def _sys(sfx, s39, d_dsa, sa, sb, gr, loc, strata, fp_mode, rowset):
    k = lambda n: f'on_kayit/analiz_kumesi_kilidi_{n}.json'
    nm = 'ieee39' if s39 else 'ieee14'
    return dict(name=nm, dsa=d_dsa, sa=sa, sb=sb, graph=gr, loc=loc, strata=strata, fp_mode=fp_mode,
                locks=dict(root=k(nm), Sa=k(f'{nm}_ek_Sa{"39" if s39 else ""}{sfx}'), Sb=k(f'{nm}_ek_Sb{"39" if s39 else ""}{sfx}'), G=k(f'{nm}_ek_G{sfx}'),
                           Z1c=k(f'{nm}_ek_Z1c{sfx}'), Z1b=k(f'{nm}_ek_Z1b{sfx}')),
                exp=dict(EXP_FULL, rowset_a=rowset[0], rowset_b=rowset[1]))


SYS = {
    'ieee14': _sys('', False, ('runs/full_v1', 'runs/full_v1_ext_1342feda'), 'runs/static_a_0411896d', 'runs/static_b_0411896d', 'runs/ieee14_graph_v1',
                   'runs/ieee14_localization_v1', 'runs/ieee14_strata_v1', 'topology_id', (14400, 115262)),
    'ieee39': _sys('_88d748d4', True, ('runs/ieee39_full_v1', 'runs/ieee39_full_v1_ext_297bb456'), 'runs/ieee39_static_a_88d748d4', 'runs/ieee39_static_b_88d748d4',
                   'runs/ieee39_graph_v1_88d748d4', 'runs/ieee39_localization_v1', 'runs/ieee39_strata_v1', 'record_id', (14400, 116800)),
}
ASSUMPTIONS = [
    'J1 files.json bicimi kartta sabit degildir: (a) giris listesi ya da {"files"|"entries"|...: liste}, her oge {path|rel_path|yol|file|name, sha256|sha, kind|type|tur}; (b) yol -> {sha256, kind} sozlugu (ekleme sirasi dizindir). '
    'Tablodaki tamsayi dizin = listedeki konum. Yollar depo kokune goreli, "/" ayiracli kabul edilir ("./" onegi ve depo icindeki mutlak yollar normalize edilir). Dizin siralamasi kartta sabit degildir: '
    'denetci beklenen tabloyu uretici files.json\'u yol -> dizin eslemesiyle kurar; sira bilgi olarak yazilir. files.json kumesi beklenen dosya kumesine (9 tur) esit olmali: eksik ya da fazla oge hatadir.',
    'J2 beklenen dosya kumesi: labels.json x2 (dsa_labels), points.json x2, records_a x120, records_b x120, attack_log x120, graph x240, loc x240, strata x1, features_primary x2 (S-a ve S-b); '
    '--groups kipinde yalniz secilen gruplarin dosyalari (+ tam dosyalar). Yollar kart §2 klasorleri + kilitteki dosya adlari; SHA kart §2 bagli kilitlerden (labels/points: kok kilit sha256; records_a/fp_a: Sa kilidi '
    'static_a_files; records_b/attack_log/fp_b: Sb kilidi static_b_files; graph: G kilidi graph_files; loc: Z1c kilidi files; strata: Z1b kilidi files).',
    'J3 tablo satirlari: sistemin BUTUN kayitlari (S-a 14.400 + S-b 129.600), suzulmez; sira sa/sb, group_id artan, kaynak records_g<N>.npz sirasi. rec_row = kayit dosyasindaki 0 tabanli satir; alog_line = S-b\'de kayit satiri ile ayni '
    '0 tabanli satir (attack_log satir i = kayit satir i, kart §5); graph_row/loc_row = o dosyanin satir kumesi icindeki sirasi; strata_row = strata_ids.npz\'deki genel sira (sa grup grup, sonra sb); fp_row = asamanin '
    'features_primary.npz\'sindeki satir (asama icinde satir kumesi sirasi). --groups kipinde strata_row ve fp_row, tam dosyadaki gercek konumdur (strata/fp record_id aramasindan; IEEE14 fp_row = strata_row - n_sa_satir_kumesi).',
    'J4 IEEE14 features_primary dosyasinda kimlik yoktur (kart §5): sinanan (i) asama basina satir sayisi = satir kumesi sayisi, (ii) fp topology_id dizisi satir kumesinin kaynak sirasiyla uyumu. Kayit dosyalarinin topology_id alani '
    'kart §4 izin listesinde olmadigi icin okunmaz; (ii) yalniz izin listesindeki alanlarla ve egitim verisinde gozlenen kurala dayanir: topology_id == "base" <=> op_id N-1 soneki (_n<sayi>) tasimiyor (ext_fp_topology_proxy; kart '
    'disi yorum, kok uzlastirir).',
    'J5 ext_noise_id_k ve ext_parent_matches_id kartta acik degildir: record_id\'nin k parcasi == kayittaki noise_id; S-b parent_record_id == "a:{op_id}:{k}" (egitim verisinde gozlenen kural; kart §2 "k = 0...3 (gurultu ornegi)"). '
    'Kart disi yorum; kok uzlastirir.',
    'J6 report.json anahtar adlari kartta sabit degildir. Sayimlar (bolme x asama: satir, satir kumesi, dsa_file>=0 satir, DSA anahtarli farkli op_id) su bicimlerde aranir: {split, stage, <metrik adi>: sayi} satir listeleri, '
    '{columns, rows} tablolari ya da bolme ve asama adlariyla (ornek train/sa ya da ic ice sozluk) anahtarlanmis sozlukler. Metrik adi belirteclerle sinif: "dsa" + (op|ops|distinct) -> dsa_ops; "dsa" -> dsa_rows; '
    'row+set -> in_row_set; n|rows|count|satir|total -> rows. Bulunamayan metrik ilgili report_counts_* kontrolunu kaldirir. Kart SHA\'si deger olarak (anahtardan bagimsiz) aranir.',
    'J7 manifest.json: (yol, sha256) ciftleri ve her hex-64 degeri genel olarak taranir; .py (kod) girdileri bu denetcide DISKTEN DOGRULANMAZ (uretici kodu bu is paketinde acilmaz). Cikti dosyalari (join_table.npz, files.json, report.json, '
    'access_log.jsonl, schema.json) manifestte listelenmeli ve diskle eslesmeli; kart ve kart-adli kilit dosyalarinin SHA\'lari hex kumesinde bulunmali; python ve numpy surumu anahtar adinda "python"/"numpy" gecen yaprak olarak aranir. '
    'Kaynak dosya SHA\'larinin manifestte tek tek bulunmamasi uyaridir (files.json bunlari tasir).',
    'J8 uretici access_log.jsonl: satirlar {path, sha256|sha, role, [split], [fields|keys]}. Veri dosyalari (kayit, attack_log, graf, yerellestirme, katman, labels, points, features_primary, constants) yalniz structural-check; '
    'labels/points/strata icin split = mixed zorunlu (features_primary icin mixed degilse uyari); kayit/attack_log/graf/yerellestirme icin split verilmisse constants group_splits ile esit; her beklenen dosya SHA\'si eslesen en az bir satirla '
    'bulunmali; fields/keys varsa kart §4 izin listesinin altkumesi. Kilit, kart ve cikti dosyalari satirlari rol denetimi disindadir. Listede olmayan baska veri dosyasi satiri hatadir.',
    'J9 schema.json: sutun adlari (sozluk anahtari ya da name|ad|column alani olarak) 21 sutunun hepsini kapsamali; files.json dokuz turunun adi metinde gecmeli. Kullanim notlari (i)-(iii) ve cozum kurali makine ile sinanmaz.',
    'J10 denetci erisim gunlugu: karma bolmeli dosyalar split = mixed ve rol = count ile yazilir (test/kalibrasyon verisi icerdikleri icin en kisitli rol); constants.json ve kilitler/kart rol lock/structural-check.',
    'J11 labels.json ust duzey bicimi: {op_id: deger}; object_pairs_hook ile yalniz ust duzey anahtarlar (tekrarlar dahil) tutulur. points.json: {"points": [...]} ya da liste; her ogeden yalniz op_id, group_id, split.',
]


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


def norm_tok(s): return re.sub(r'[^a-z0-9]+', '_', str(s).lower()).strip('_')
def split_tokens(s): return [t for t in re.split(r'[^a-z0-9]+', str(s).lower()) if t]


def parse_groups(s):
    out = set()
    for tok in s.split(','):
        tok = tok.strip()
        if not tok: continue
        if '-' in tok: a, b = tok.split('-'); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(tok))
    return out


class AccessLog:
    """Denetcinin erisim gunlugu. Roller: egitim/dogrulama 'structural-check', test/kalibrasyon 'count' (kart §6); karma bolmeli dosyalar split='mixed', rol 'count'.
    kind in (records, alog, graph, loc) icin bolme-rol eslesmesi zorunludur."""
    def __init__(self, session): self.buf = []; self.session = session
    def log(self, path, role, split=None, rel=None, kind=None, fields=None):
        if kind in ('records', 'alog', 'graph', 'loc') and role != ROLE_FOR[split]: raise RuntimeError(f'{split} bolmesi {kind} dosyasi {role} rolu ile acilamaz (beklenen {ROLE_FOR[split]}): {path}')
        if split in RESTRICTED and role != 'count': raise RuntimeError(f'{split} bolmesi dosyasi {role} rolu ile acilamaz: {path}')
        if split == 'mixed' and role != 'count': raise RuntimeError(f'karma bolmeli dosya {role} rolu ile acilamaz: {path}')
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), session=self.session, tool=VERSION, path=(rel or path).replace(os.sep, '/'), sha256=sha_file(path), role=role)
        if split is not None: e['split'] = split
        if fields is not None: e['fields'] = list(fields)
        self.buf.append(e); return e['sha256']


class Tally:
    def __init__(self): self.n = defaultdict(int); self.g = defaultdict(set); self.ctx = None
    def add(self, name, n=1):
        n = int(n)
        if n <= 0: return
        self.n[name] += n
        if self.ctx: self.g[name].add(self.ctx)
    def count(self, name): return self.n.get(name, 0)
    def groups(self, name): return sorted(self.g.get(name, ()))[:25]


# ---------------------------------------------------------------- okuyucular (kart §4 izin listesi)
def load_label_keys(path):
    """labels.json: yalniz ust duzey anahtarlar. Degerler ayristirma sirasinda atilir (object_pairs_hook)."""
    with open(path, encoding='utf-8') as f: o = json.load(f, object_pairs_hook=lambda pairs: tuple(k for k, _ in pairs))
    if not isinstance(o, tuple): raise ValueError('labels.json ust duzeyi sozluk degil')
    return o


def load_points(path):
    """points.json: her ogeden yalniz op_id, group_id, split (kart §4). Durum alanlari hic tutulmaz."""
    def hook(pairs):
        d = dict(pairs)
        if 'op_id' in d: return {'op_id': d['op_id'], 'group_id': d.get('group_id'), 'split': d.get('split')}
        if isinstance(d.get('points'), list): return {'points': d['points']}
        return {}
    with open(path, encoding='utf-8') as f: o = json.load(f, object_pairs_hook=hook)
    pts = o['points'] if isinstance(o, dict) and 'points' in o else o
    return [(p['op_id'], p['group_id'], p['split']) for p in pts]


def load_alog_ids(path):
    """attack_log: evrensel satir sonu (CRLF dahil) ile okunan metin satiri; her satirdan yalniz record_id (object_pairs_hook). Doner (ids, bozuk_satir_sayisi, bos_satir_sayisi)."""
    ids = []; bad = 0
    hook = lambda pairs: {k: v for k, v in pairs if k == 'record_id'}
    with open(path, encoding='utf-8') as f:          # newline=None: evrensel satir sonu
        for line in f:
            try: o = json.loads(line, object_pairs_hook=hook)
            except Exception: ids.append(None); bad += 1; continue
            r = o.get('record_id') if isinstance(o, dict) else None
            if not isinstance(r, str): bad += 1
            ids.append(r)
    return ids, bad


RID_A = re.compile(r'^a:([^:]+):(\d+)$')
RID_B = re.compile(r'^b:([^:]+):(\d+):([^:]+)$')
N1_OP = re.compile(r'_n\d+$')


def parse_rid(r):
    """record_id -> (asama, op_id, k, aile) ya da None. kart §2: a:{op_id}:{k} ; b:{op_id}:{k}:{aile}."""
    m = RID_A.match(r)
    if m: return ('a', m.group(1), int(m.group(2)), None)
    m = RID_B.match(r)
    if m: return ('b', m.group(1), int(m.group(2)), m.group(3))
    return None


def group_of_op(op):
    try: return int(op.split('_')[0][1:])
    except Exception: return -1


def norm_path(p, proj):
    p = str(p).replace('\\', '/')
    while p.startswith('./'): p = p[2:]
    if os.path.isabs(p):
        ap = os.path.abspath(p).replace(os.sep, '/'); pr = os.path.abspath(proj).replace(os.sep, '/').rstrip('/') + '/'
        if ap.startswith(pr): p = ap[len(pr):]
    return p


# ---------------------------------------------------------------- uretici dosyalarinin ayristirilmasi
def parse_files_json(obj, proj):
    """Doner [(yol, sha, kind)] (listedeki konum = dizin) ya da None."""
    if isinstance(obj, dict):
        for k in ('files', 'entries', 'dosyalar', 'items', 'list'):
            if isinstance(obj.get(k), (list, dict)): obj = obj[k]; break
    out = []
    pk, sk, kk = ('path', 'rel_path', 'relpath', 'yol', 'file', 'name', 'filename'), ('sha256', 'sha', 'sha_256'), ('kind', 'type', 'tur', 'tür', 'role')
    if isinstance(obj, list):
        for e in obj:
            if not isinstance(e, dict): return None
            p = next((e[k] for k in pk if isinstance(e.get(k), str)), None); s = next((e[k] for k in sk if isinstance(e.get(k), str)), None); kd = next((e[k] for k in kk if isinstance(e.get(k), str)), None)
            if p is None: return None
            out.append((norm_path(p, proj), s, kd))
        return out
    if isinstance(obj, dict):
        for p, e in obj.items():
            if isinstance(e, dict):
                s = next((e[k] for k in sk if isinstance(e.get(k), str)), None); kd = next((e[k] for k in kk if isinstance(e.get(k), str)), None)
            elif isinstance(e, str): s, kd = e, None
            else: return None
            out.append((norm_path(p, proj), s, kd))
        return out
    return None


def expand_tables(o):
    if isinstance(o, dict):
        if isinstance(o.get('columns'), list) and isinstance(o.get('rows'), list) and all(isinstance(c, str) for c in o['columns']) and all(isinstance(r, list) and len(r) == len(o['columns']) for r in o['rows']):
            return [dict(zip(o['columns'], r)) for r in o['rows']]
        return {k: expand_tables(v) for k, v in o.items()}
    if isinstance(o, list): return [expand_tables(x) for x in o]
    return o


STAGE_TOK = {'sa': 'sa', 'sb': 'sb', 'a': 'sa', 'b': 'sb'}
def metric_of(name):
    t = split_tokens(name); s = set(t); j = '_'.join(t)
    if 'dsa' in s:
        if s & {'op', 'ops', 'opid', 'opids', 'distinct', 'farkli', 'unique'}: return 'dsa_ops'
        return 'dsa_rows'
    if ('row' in s and 'set' in s) or 'rowset' in s or ('in' in s and 'set' in s): return 'in_row_set'
    if s & {'n', 'rows', 'row', 'count', 'satir', 'sayi', 'total', 'records', 'nrows'}: return 'rows'
    return None


def _isint(v): return isinstance(v, int) and not isinstance(v, bool)


def extract_cells(REP):
    """report.json'dan {(bolme, asama): {metrik: sayi}} ve celiskiler. Doner (cells, conflicts)."""
    cells = defaultdict(dict); conflicts = []
    def put(sp, stg, met, val):
        if sp not in SPLITS or stg not in ('sa', 'sb') or met is None or not _isint(val): return
        prev = cells[(sp, stg)].get(met)
        if prev is not None and prev != val: conflicts.append(f'{sp}/{stg}/{met}: {prev} != {val}')
        cells[(sp, stg)][met] = val
    def rec(o, sp, stg, met):
        if isinstance(o, dict):
            for k, v in o.items():
                toks = split_tokens(k); nsp, nstg, nmet = sp, stg, met
                if toks and all(t in SPLITS or t in STAGE_TOK for t in toks):
                    for t in toks:
                        if t in SPLITS: nsp = t
                        else: nstg = STAGE_TOK[t]
                mk = metric_of(k)
                if mk: nmet = mk
                if _isint(v): put(nsp, nstg, mk or nmet, v)
                else: rec(v, nsp, nstg, nmet)
        elif isinstance(o, list):
            if o and all(isinstance(x, dict) for x in o) and all(isinstance(x.get('split'), str) for x in o):
                for d in o:
                    stg = STAGE_TOK.get(norm_tok(d.get('stage', d.get('asama', ''))))
                    for k, v in d.items():
                        if _isint(v): put(d['split'], stg, metric_of(k), v)
            else:
                for x in o: rec(x, sp, stg, met)
    rec(expand_tables(REP), None, None, None)
    return cells, conflicts


def all_hex_values(o, acc=None):
    acc = set() if acc is None else acc
    if isinstance(o, dict):
        for v in o.values(): all_hex_values(v, acc)
    elif isinstance(o, list):
        for v in o: all_hex_values(v, acc)
    elif isinstance(o, str) and HEX64.fullmatch(o): acc.add(o)
    return acc


def find_key_values(o, pred, acc=None):
    acc = [] if acc is None else acc
    if isinstance(o, dict):
        for k, v in o.items():
            if pred(norm_tok(k)) and isinstance(v, (str, int, float)) and not isinstance(v, bool): acc.append(v)
            find_key_values(v, pred, acc)
    elif isinstance(o, list):
        for x in o: find_key_values(x, pred, acc)
    return acc


HYG_TOK = ('hist', 'quantile', 'percentile', 'mean', 'std', 'median', 'min', 'max', 'q1', 'q2', 'cut', 'edges', 'tercile', 'tertile', 'dist', 'magnitude')
def report_hygiene(REP):
    """test/cal dugumlerinde sayim disi deger var mi. Doner (ihlal sayisi, ornek yollar)."""
    bad = []
    def rec(o, path, restr):
        if isinstance(o, dict):
            sp = next((v for k, v in o.items() if norm_tok(k) == 'split' and isinstance(v, str)), None)
            for k, v in o.items():
                nk = norm_tok(k); r = restr or (sp in RESTRICTED) or (nk in RESTRICTED) or nk.startswith('calib') or any(t in RESTRICTED for t in nk.split('_'))
                if r and any(h in nk.split('_') or (h in ('hist', 'quantile', 'magnitude', 'percentile', 'median') and h in nk) for h in HYG_TOK): bad.append('.'.join(path + (nk,)) + ' (dagilim anahtari)')
                rec(v, path + (nk,), r)
        elif isinstance(o, list):
            if restr and len(o) >= 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in o) and not all(isinstance(x, int) for x in o): bad.append('.'.join(path) + ' (sayi listesi)')
            for i, x in enumerate(o): rec(x, path + (f'i{i}',), restr)
        elif restr and isinstance(o, float) and o == o and not o.is_integer(): bad.append('.'.join(path) + ' (tamsayi olmayan sayi)')
    rec(expand_tables(REP), (), False)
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


def schema_names(SC):
    names = set()
    def rec(o):
        if isinstance(o, dict):
            for k, v in o.items(): names.add(str(k)); rec(v)
            for nk in ('name', 'ad', 'column', 'sutun', 'col'):
                if isinstance(o.get(nk), str): names.add(o[nk])
        elif isinstance(o, list):
            for x in o: rec(x)
    rec(SC); return names


# ---------------------------------------------------------------- saf on kosul fonksiyonlari (birim sinanabilir)
def check_identity(st, F, g, splits_g, n_exp):
    """Bir (asama, grup) kaynak dosyasi icin kart §5 kimlik kosullari. F: izin listesindeki alanlar. Doner {sayac_adi: sayi}. Tekillik/parent varligi cagiranda."""
    V = Counter(); n = len(F['record_id'])
    if n != n_exp: V['pre_row_counts'] += 1
    if any(len(F[k]) != n for k in F): V['pre_source_fields'] += 1; return V
    rid = F['record_id'].astype(str).tolist(); op = F['op_id'].astype(str).tolist(); sp = F['split'].astype(str); gid = np.asarray(F['group_id']).astype(np.int64)
    V['pre_split_group'] += int((sp != splits_g).sum()) + int((gid != g).sum())
    for i in range(n):
        d = parse_rid(rid[i])
        if d is None or d[0] != st or not (0 <= d[2] <= 3) or (st == 'b' and d[3] not in FAMS_B): V['pre_record_id'] += 1; continue
        if d[1] != op[i]: V['pre_record_id'] += 1
        if group_of_op(d[1]) != int(gid[i]) or group_of_op(op[i]) != g: V['pre_split_group'] += 1
        if d[2] != int(F['noise_id'][i]): V['ext_noise_id_k'] += 1
        if st == 'b' and str(F['parent_record_id'][i]) != f'a:{d[1]}:{d[2]}': V['ext_parent_matches_id'] += 1
    return V


def row_set_mask(st, F):
    se = F['se_code'].astype(str)
    if st == 'a': return se == 'ok'
    return (np.asarray(F['feasible']).astype(np.int64) == 1) & (se == 'ok')


def seq_equal(a, b):
    """Bit duzeyinde dizi esitligi (U dizileri: deger ve uzunluk)."""
    return a is not None and b is not None and len(a) == len(b) and bool(np.array_equal(np.asarray(a).astype(str), np.asarray(b).astype(str)))


def count_split_cells(split_arr, stage_arr, in_set, dsa_file, op_arr):
    """(bolme, asama) -> dict(rows, in_row_set, dsa_rows, dsa_ops). Yalniz sayim."""
    out = {}
    for sp in SPLITS:
        for stg in ('sa', 'sb'):
            m = (split_arr == sp) & (stage_arr == stg)
            if not m.any(): continue
            d = m & (dsa_file >= 0)
            out[(sp, stg)] = dict(rows=int(m.sum()), in_row_set=int((m & in_set).sum()), dsa_rows=int(d.sum()), dsa_ops=len(set(op_arr[d].tolist())))
    return out


# ---------------------------------------------------------------- denetim
def run_audit(run_dir, system, groups=None, proj=PROJ, overwrite=False, cfg=None):
    run_dir = os.path.abspath(run_dir); proj = os.path.abspath(proj); S = cfg if cfg is not None else SYS[system]; EX = S['exp']
    out_audit, out_log = os.path.join(run_dir, 'audit.json'), os.path.join(run_dir, 'audit_access_log.jsonl')
    if not overwrite and (os.path.exists(out_audit) or os.path.exists(out_log)):
        raise FileExistsError(f'{out_audit} ya da {out_log} var; --overwrite olmadan uzerine yazilmaz')
    LOG = AccessLog(hashlib.sha256((str(time.time()) + run_dir).encode()).hexdigest()[:8]); full = groups is None
    R = dict(tool=VERSION, system=system, run_dir=os.path.basename(run_dir), t=time.strftime('%Y-%m-%d %H:%M:%S'), checks={}, warnings=[], format_assumptions=ASSUMPTIONS,
             groups_spec='all' if full else sorted(groups), delivery_verdict=full, card_sha256_expected=CARD_SHA)
    R['code_sha256'] = sha_file(os.path.abspath(__file__))
    CH = R['checks']
    def check(name, ok, **kw): CH[name] = dict(pass_=bool(ok), **kw)
    def warn(m): R['warnings'].append(m)
    P = lambda *a: os.path.join(run_dir, *a)
    rel = lambda p: os.path.relpath(p, proj).replace(os.sep, '/') if os.path.abspath(p).startswith(proj) else os.path.abspath(p)
    pj = lambda r: os.path.join(proj, r)
    fin = lambda: finish(R, CH, LOG, out_audit, out_log)

    # ---- kart
    card_p = pj(CARD_REL)
    try: card_sha = sha_file(card_p); LOG.log(card_p, 'lock', rel=CARD_REL)
    except Exception as ex: check('card', False, why=repr(ex)); return fin()
    check('card', card_sha == CARD_SHA, sha256=card_sha, expected=CARD_SHA)

    # ---- kart-adli kilitler ve zincir
    lock_bad = []; LK = {}; LKP = {}
    try:
        for nm, r_ in S['locks'].items():
            p_ = pj(r_); LOG.log(p_, 'lock', rel=r_); LK[nm] = jload(p_); LKP[nm] = p_
        RL, SAL, SBL, GL, ZL, BL = LK['root'], LK['Sa'], LK['Sb'], LK['G'], LK['Z1c'], LK['Z1b']
        for key, nm in (('sa_lock_sha', 'Sa'), ('sb_lock_sha', 'Sb'), ('root_lock_sha', 'root')):
            if GL.get(key) != sha_file(LKP[nm]): lock_bad.append(f'{nm} kilit SHA\'si G kilidindeki {key} ile uyusmuyor')
        for gl_key, nm in (('sa_lock', 'Sa'), ('sb_lock', 'Sb'), ('root_lock', 'root')):
            if GL.get(gl_key) != S['locks'][nm]: lock_bad.append(f'G kilidindeki {gl_key} = {GL.get(gl_key)} (kart: {S["locks"][nm]})')
        for nm, L_ in (('Z1c', ZL), ('Z1b', BL)):
            lf = L_.get('lock_files')
            if not isinstance(lf, dict): lock_bad.append(f'{nm} kilidinde lock_files yok'); continue
            for r_, h in lf.items():
                if not os.path.isfile(pj(r_)) or sha_file(pj(r_)) != h: lock_bad.append(f'{nm} kilidi lock_files SHA\'si diskle uyusmuyor: {r_}')
        for r_ in (S['locks'][k] for k in ('root', 'G', 'Sa', 'Sb', 'Z1c')):
            if r_ not in (BL.get('lock_files') or {}) and r_ != S['locks']['Z1b']: lock_bad.append(f'Z1b kilidi lock_files kart-adli kilidi icermiyor: {r_}')
        for nm, got, want in (('Sa run_dir', SAL.get('run_dir'), S['sa']), ('Sb run_dir', SBL.get('run_dir'), S['sb']), ('G graph_dir', GL.get('graph_dir'), S['graph']),
                              ('Z1c dir', ZL.get('dir'), S['loc']), ('Z1b dir', BL.get('dir'), S['strata'])):
            if got != want: lock_bad.append(f'{nm} = {got} (kart §2: {want})')
        for d_ in S['dsa']:
            if d_ not in (RL.get('analysis_set') or {}).get('runs', []): lock_bad.append(f'kok kilit analysis_set.runs {d_} icermiyor')
        LSA, LSB, LGR, LZ, LB, LRS = SAL['static_a_files'], SBL['static_b_files'], GL['graph_files'], ZL['files'], BL['files'], RL['sha256']
    except Exception as ex:
        check('locks', False, why=f'kilit zinciri okunamadi: {ex!r}', problems=lock_bad[:10]); return fin()

    # ---- constants.json (S-b klasorunden; SHA Sb kilidinde); S-a constants Sa kilidinde listeliyse esitlik
    try:
        Cb_p = pj(S['sb'] + '/constants.json'); Cb = jload(Cb_p); LOG.log(Cb_p, 'structural-check', rel=rel(Cb_p), fields=['group_splits'])
        if LSB.get('constants.json') != sha_file(Cb_p): lock_bad.append('constants.json SHA\'si Sb kilidiyle uyusmuyor')
        splits = {int(k): str(v) for k, v in Cb['group_splits'].items()}
        same = True; note = 'S-a constants.json Sa kilidinde listeli degil: karsilastirma atlandi'; Ca_p = pj(S['sa'] + '/constants.json')
        if 'constants.json' in LSA and os.path.isfile(Ca_p):
            Ca = jload(Ca_p); LOG.log(Ca_p, 'structural-check', rel=rel(Ca_p), fields=['group_splits'])
            if LSA['constants.json'] != sha_file(Ca_p): lock_bad.append('S-a constants.json SHA\'si Sa kilidiyle uyusmuyor')
            same = json.dumps(Ca.get('group_splits'), sort_keys=True) == json.dumps(Cb['group_splits'], sort_keys=True); note = 'S-a ve S-b constants group_splits ' + ('esit' if same else 'farkli')
    except Exception as ex:
        check('constants', False, why=f'constants.json okunamadi: {ex!r}'); return fin()
    gset = sorted(g for g in splits if full or g in groups)
    check('constants', same and set(splits.values()) <= set(SPLITS) and (not full or len(splits) == EX['n_groups']) and (full or bool(gset)), note=note, n_groups=len(splits),
          split_group_counts={sp: sum(1 for v in splits.values() if v == sp) for sp in SPLITS})
    check('locks', not lock_bad, problems=lock_bad[:10], n_problems=len(lock_bad), locks={k: rel(v) for k, v in LKP.items()})

    # ---- beklenen dosya listesi (J2): yol -> (tur, kilit SHA)
    EXPF = {}; exp_order = []
    def addf(path, kind, sha):
        EXPF[path] = (kind, sha); exp_order.append(path)
    for d_ in S['dsa']:
        addf(f'{d_}/labels.json', 'dsa_labels', LRS.get(f'{d_}/labels.json'))
    for d_ in S['dsa']:
        addf(f'{d_}/points.json', 'points', LRS.get(f'{d_}/points.json'))
    for g in gset: addf(f'{S["sa"]}/records_g{g}.npz', 'records_a', LSA.get(f'records_g{g}.npz'))
    for g in gset: addf(f'{S["sb"]}/records_g{g}.npz', 'records_b', LSB.get(f'records_g{g}.npz'))
    for g in gset: addf(f'{S["sb"]}/attack_log_g{g}.jsonl', 'attack_log', LSB.get(f'attack_log_g{g}.jsonl'))
    for st in 'ab':
        for g in gset: addf(f'{S["graph"]}/graph_records_{TAG[st]}_g{g}.npz', 'graph', LGR.get(f'graph_records_{TAG[st]}_g{g}.npz'))
    for st in 'ab':
        for g in gset: addf(f'{S["loc"]}/labels_loc_{TAG[st]}_g{g}.npz', 'loc', LZ.get(f'labels_loc_{TAG[st]}_g{g}.npz'))
    addf(f'{S["strata"]}/strata_ids.npz', 'strata', LB.get('strata_ids.npz'))
    addf(f'{S["sa"]}/features_primary.npz', 'features_primary', LSA.get('features_primary.npz'))
    addf(f'{S["sb"]}/features_primary.npz', 'features_primary', LSB.get('features_primary.npz'))
    no_lock = [p for p, (k, h) in EXPF.items() if not (isinstance(h, str) and HEX64.fullmatch(h))]
    disk_bad = []; missing_src = []
    for p, (k, h) in EXPF.items():
        if not os.path.isfile(pj(p)): missing_src.append(p); continue
        if h is not None and sha_file(pj(p)) != h: disk_bad.append(p)
    check('source_files_sha', not no_lock and not disk_bad and not missing_src, n_expected_files=len(EXPF), lock_entry_missing=no_lock[:10], disk_mismatch=disk_bad[:10], file_missing=missing_src[:10],
          note='her beklenen kaynak dosyanin diskteki SHA-256 degeri bagli kilitteki degerle esit (kart §5 son madde)')
    kind_of = {p: k for p, (k, h) in EXPF.items()}

    # ---- points.json (op_id, group_id, split) ve labels.json (yalniz anahtarlar)
    pts = {}; pts_dup = 0; pts_n = 0; pts_bad = 0; pts_file_of = {}; LKEYS = []; lab_problems = []
    for d_ in S['dsa']:
        pth = pj(f'{d_}/points.json')
        if not os.path.isfile(pth): continue
        LOG.log(pth, 'count', split='mixed', rel=rel(pth), fields=['op_id', 'group_id', 'split'])
        for o, gid_, sp_ in load_points(pth):
            pts_n += 1
            if o in pts: pts_dup += 1
            pts[o] = (gid_, sp_); pts_file_of[o] = d_
            if not (isinstance(o, str) and group_of_op(o) == gid_ and splits.get(gid_) == sp_): pts_bad += 1
    for d_ in S['dsa']:
        pth = pj(f'{d_}/labels.json')
        if not os.path.isfile(pth): LKEYS.append(()); lab_problems.append(f'{d_}/labels.json yok'); continue
        LOG.log(pth, 'count', split='mixed', rel=rel(pth), fields=['op_id'])
        try: LKEYS.append(load_label_keys(pth))
        except Exception as ex: LKEYS.append(()); lab_problems.append(f'{d_}/labels.json okunamadi: {ex!r}')
    LSET = [set(k) for k in LKEYS]
    # ---- kaynak kayit dosyalari
    REC = {}; ALOG = {}; GRID = {}; LRID = {}; V = Tally(); src_missing = []; alog_bad = []; alog_cr = 0
    for st in 'ab':
        for g in gset:
            sp = splits[g]; role = ROLE_FOR[sp]; V.ctx = f'{TAG[st]}:g{g}'
            pth = pj(f'{S["sa" if st == "a" else "sb"]}/records_g{g}.npz')
            if not os.path.isfile(pth): V.add('pre_source_files'); src_missing.append(rel(pth)); continue
            flds = REC_FIELDS if st == 'a' else REC_FIELDS_B
            LOG.log(pth, role, split=sp, rel=rel(pth), kind='records', fields=flds)
            try: D = np.load(pth, allow_pickle=False); REC[(st, g)] = {k: D[k] for k in flds if k in D.files}
            except Exception: V.add('pre_source_files'); continue
            if any(k not in REC[(st, g)] for k in flds): V.add('pre_source_fields'); REC.pop((st, g)); continue
            if st == 'b':
                ap = pj(f'{S["sb"]}/attack_log_g{g}.jsonl')
                if os.path.isfile(ap):
                    LOG.log(ap, role, split=sp, rel=rel(ap), kind='alog', fields=['record_id'])
                    ids, nb = load_alog_ids(ap); ALOG[g] = ids
                    if nb: V.add('pre_alog_lines', nb)
                    with open(ap, 'rb') as fb:
                        if b'\r' in fb.read(): alog_cr += 1
                else: V.add('pre_source_files'); src_missing.append(rel(ap))
            for tag_, d_, store, kd in (('graph', S['graph'], GRID, 'graph'), ('loc', S['loc'], LRID, 'loc')):
                fp_ = pj(f'{d_}/{"graph_records" if kd == "graph" else "labels_loc"}_{TAG[st]}_g{g}.npz')
                if not os.path.isfile(fp_): V.add('pre_source_files'); src_missing.append(rel(fp_)); continue
                LOG.log(fp_, role, split=sp, rel=rel(fp_), kind=kd, fields=['record_id'])
                try: store[(st, g)] = np.load(fp_, allow_pickle=False)['record_id']
                except Exception: V.add('pre_source_files')
    V.ctx = None
    # ---- strata ve features_primary (karma bolmeli; yalniz kimlik alanlari)
    STR = None; FPI = {}; fp_err = []
    sp_ = pj(f'{S["strata"]}/strata_ids.npz')
    if os.path.isfile(sp_):
        LOG.log(sp_, 'count', split='mixed', rel=rel(sp_), fields=['record_id'])
        try: STR = np.load(sp_, allow_pickle=False)['record_id'].astype(str)
        except Exception as ex: fp_err.append(f'strata_ids.npz: {ex!r}')
    for st in 'ab':
        fp_ = pj(f'{S["sa" if st == "a" else "sb"]}/features_primary.npz')
        if not os.path.isfile(fp_): continue
        LOG.log(fp_, 'count', split='mixed', rel=rel(fp_), fields=[S['fp_mode']])
        try: FPI[st] = np.load(fp_, allow_pickle=False)[S['fp_mode']].astype(str)
        except Exception as ex: fp_err.append(f'{rel(fp_)}: {ex!r}')

    # ---- on kosullar (kart §5)
    rows_per = {}; tot_rows = {'a': 0, 'b': 0}; tot_set = {'a': 0, 'b': 0}; seen_rid = set(); dup_rid = 0; parent_missing = 0; a_ids = set(); opset = Counter(); op_bad_union = 0
    SEL = {}
    for st in 'ab':
        for g in gset:
            F = REC.get((st, g))
            if F is None: continue
            V.ctx = f'{TAG[st]}:g{g}'
            for k, v in check_identity(st, F, g, splits[g], EX['n_a_group'] if st == 'a' else EX['n_b_group']).items(): V.add(k, v)
            n = len(F['record_id']); rows_per[(st, g)] = n; tot_rows[st] += n
            SEL[(st, g)] = row_set_mask(st, F); tot_set[st] += int(SEL[(st, g)].sum())
            rl = F['record_id'].astype(str).tolist()
            dup_rid += sum(1 for x in rl if x in seen_rid) + (len(rl) - len(set(rl))); seen_rid.update(rl)
            if st == 'a': a_ids.update(rl)
            for o in F['op_id'].astype(str).tolist():
                if o not in pts: op_bad_union += 1
                elif pts[o] != (group_of_op(o), splits[g]): op_bad_union += 1
            if st == 'a': opset.update(set(F['op_id'].astype(str).tolist()))
    for g in gset:
        F = REC.get(('b', g))
        if F is not None: parent_missing += sum(1 for x in F['parent_record_id'].astype(str).tolist() if x not in a_ids)
    V.ctx = None
    V.add('pre_record_id', dup_rid); V.add('pre_record_id', parent_missing)
    vk = lambda name, keys, **kw: check(name, all(V.count(k) == 0 for k in keys), counts={k: V.count(k) for k in keys if V.count(k)}, groups=sorted({x for k in keys for x in V.groups(k)})[:25], **kw)
    vk('pre_source_files', ['pre_source_files', 'pre_source_fields'], missing=src_missing[:10], note='kayit/attack_log/graf/yerellestirme dosyalari mevcut ve izin listesi alanlari tam')
    # satir sayilari
    cnt_bad = V.count('pre_row_counts')
    tot_ok = True
    if full:
        tot_ok = tot_rows == dict(a=EX['rows_a'], b=EX['rows_b']) and tot_set == dict(a=EX['rowset_a'], b=EX['rowset_b'])
    check('pre_row_counts', cnt_bad == 0 and tot_ok, rows=tot_rows, rowset=tot_set, expected=(dict(rows_a=EX['rows_a'], rows_b=EX['rows_b'], rowset_a=EX['rowset_a'], rowset_b=EX['rowset_b']) if full else 'atlandi (alt kume)'),
          files_with_wrong_row_count=cnt_bad, note=f'grup basina S-a {EX["n_a_group"]}, S-b {EX["n_b_group"]}; toplam ve satir kumesi sayilari')
    vk('pre_split_group', ['pre_split_group'], note='kayit split/group_id = constants group_splits / dosya grubu; op_id cozumu group_id ile esit')
    vk('pre_record_id', ['pre_record_id'], note='a:/b: oneki, k 0..3, S-b ailesi 9 aileden biri, op_id cozumu = kayit op_id, sistem icinde tekillik, S-b parent_record_id var olan S-a kaydi')
    union_ok = (pts_dup == 0 and pts_bad == 0 and (not full or (pts_n == EX['n_points'] and len(pts) == EX['n_points'])) and op_bad_union == 0)
    check('pre_points_union', union_ok, union_size=len(pts), entries=pts_n, duplicate_op_ids=pts_dup, inconsistent_points=pts_bad, record_op_not_in_union_or_inconsistent=op_bad_union,
          expected=EX['n_points'] if full else 'atlandi', note='her op_id iki points.json dosyasinin birlesiminde tam bir kez; points split/group_id = constants; kayit op_id\'leri birlesimde')
    # attack_log
    al_bad = []; al_lines_bad = 0
    for g in gset:
        F = REC.get(('b', g)); ids = ALOG.get(g)
        if F is None or ids is None: al_bad.append(g); continue
        if not seq_equal(ids if all(isinstance(x, str) for x in ids) else None, F['record_id']): al_bad.append(g)
    check('pre_alog_lines', V.count('pre_alog_lines') == 0 and not al_bad, files_mismatched=len(al_bad), groups=al_bad[:25], malformed_lines=V.count('pre_alog_lines'), files_with_CR=alog_cr,
          note='attack_log satir i (evrensel satir sonu, CRLF dahil) record_id = kayit dosyasi satir i; satir sayisi esit')
    # graf / yerellestirme: dosya basina sira
    for nm, store in (('pre_graph_order', GRID), ('pre_loc_order', LRID)):
        bad = []
        for st in 'ab':
            for g in gset:
                F = REC.get((st, g)); r = store.get((st, g))
                if F is None or r is None or not seq_equal(r, F['record_id'][SEL[(st, g)]]): bad.append(f'{TAG[st]}:g{g}')
        check(nm, not bad, files_mismatched=len(bad), mismatched=bad[:25], n_files=2 * len(gset), note='dosyadaki record_id dizisi = satir kumesinin kaynak siradaki record_id dizisi (bit duzeyinde)')
    # strata / features_primary: tam esitlik (tam kipte), alt kumede satir basina izleme
    exp_all = None
    if full and all(('a', g) in REC and ('b', g) in REC for g in gset):
        exp_all = np.concatenate([REC[(st, g)]['record_id'].astype(str)[SEL[(st, g)]] for st in 'ab' for g in gset])
    if full: check('pre_strata_order', STR is not None and exp_all is not None and seq_equal(STR, exp_all), rows_file=None if STR is None else int(len(STR)), rows_expected=None if exp_all is None else int(len(exp_all)),
                   note='strata_ids.npz record_id dizisi = satir kumesinin kaynak siradaki dizisi (bit duzeyinde)')
    else:
        check('pre_strata_order', STR is not None, skipped=True, note='alt kume: tam dizi esitligi atlandi; satir basina izleme ptr_strata ile')
    fp_det = {}; fp_ok = True
    for st in 'ab':
        F_ok = all((st, g) in REC for g in gset)
        if st not in FPI: fp_ok = False; fp_det[TAG[st]] = 'dosya okunamadi'; continue
        if full and F_ok:
            exp_st = np.concatenate([REC[(st, g)]['record_id'].astype(str)[SEL[(st, g)]] for g in gset]); n_exp = int(len(exp_st))
            if len(FPI[st]) != n_exp: fp_ok = False
            fp_det[TAG[st]] = dict(rows_file=int(len(FPI[st])), rows_expected=n_exp)
            if S['fp_mode'] == 'record_id' and not seq_equal(FPI[st], exp_st): fp_ok = False; fp_det[TAG[st]]['record_id_equal'] = False
        else: fp_det[TAG[st]] = dict(rows_file=int(len(FPI[st])), skipped=True)
    # IEEE14 vekili: fp topology_id <=> op_id N-1 soneki (yalniz izin listesi alanlari)
    tp_bad = 0
    if S['fp_mode'] == 'topology_id' and full:
        for st in 'ab':
            if st not in FPI or not all((st, g) in REC for g in gset): continue
            ops = np.concatenate([REC[(st, g)]['op_id'].astype(str)[SEL[(st, g)]] for g in gset])
            if len(ops) == len(FPI[st]):
                isn = np.array([bool(N1_OP.search(o)) for o in ops.tolist()], bool); tb = np.char.startswith(FPI[st], 'n1:')
                tp_bad += int(((FPI[st] == 'base') == isn).sum()) + int((isn & ~tb).sum())
    check('pre_fp_rows', fp_ok and not fp_err, detail=fp_det, mode=S['fp_mode'], problems=fp_err[:5],
          note='IEEE39: fp record_id dizisi = satir kumesi dizisi; IEEE14: kimlik yok, yalniz satir sayisi esitligi (kod ve yapiyla dogrulanmis esleme, kart §5)')
    if S['fp_mode'] == 'topology_id':
        check('ext_fp_topology_proxy', tp_bad == 0, violations=tp_bad, skipped=not full, note='KART DISI YORUM (J4): fp topology_id == base <=> op_id N-1 soneki yok')
    # DSA anahtarlari
    ds_bad = list(lab_problems); lab_notinpts = 0
    for i, ks in enumerate(LKEYS):
        if len(ks) != len(LSET[i]): ds_bad.append(f'{S["dsa"][i]}/labels.json: yinelenen anahtar')
        if full and len(ks) != EX['n_keys_file']: ds_bad.append(f'{S["dsa"][i]}/labels.json: anahtar sayisi {len(ks)} (beklenen {EX["n_keys_file"]})')
        lab_notinpts += sum(1 for k in ks if k not in pts)
        if not all(isinstance(k, str) for k in ks): ds_bad.append('anahtar str degil')
    if lab_notinpts: ds_bad.append(f'{lab_notinpts} labels anahtari points.json\'da yok')
    if len(LSET) == 2 and LSET[0] & LSET[1]: ds_bad.append(f'iki labels dosyasinin anahtar kumeleri ayrik degil ({len(LSET[0] & LSET[1])} ortak)')
    check('pre_dsa_keys', not ds_bad, problems=ds_bad[:10], n_keys=[len(k) for k in LKEYS], note='her anahtar points.json\'da; kumeler ayrik; dosya basina 1.550')

    # ---- uretici dosyalari ve files.json
    files = {n_: P(n_) for n_ in OUT_FILES}
    miss_f = [n_ for n_, p_ in files.items() if not os.path.isfile(p_)]
    check('producer_files', not miss_f, missing=miss_f)
    FL = None; FIDX = {}; fj_problems = []
    if os.path.isfile(files['files.json']):
        LOG.log(files['files.json'], 'audit-read', rel=rel(files['files.json']))
        try: FL = parse_files_json(jload(files['files.json']), proj)
        except Exception as ex: fj_problems.append(f'files.json okunamadi: {ex!r}')
    if FL is None and not fj_problems: fj_problems.append('files.json bicimi cozulemedi (J1)')
    check('files_json_parse', FL is not None and not fj_problems, problems=fj_problems, n_entries=None if FL is None else len(FL))
    fj_set_bad = []; fj_sha_bad = []; fj_kind_bad = []
    if FL is not None:
        paths = [p for p, s, k in FL]
        if len(set(paths)) != len(paths): fj_set_bad.append('yinelenen yol')
        FIDX = {p: i for i, (p, s, k) in enumerate(FL)}
        miss = sorted(set(EXPF) - set(paths)); extra = sorted(set(paths) - set(EXPF))
        if miss: fj_set_bad.append(f'{len(miss)} beklenen dosya files.json\'da yok: {miss[:3]}')
        if extra: fj_set_bad.append(f'{len(extra)} fazla oge: {extra[:3]}')
        for p, s, k in FL:
            if p not in EXPF: continue
            if k != EXPF[p][0]: fj_kind_bad.append(p)
            if s != EXPF[p][1]: fj_sha_bad.append(p)
            elif not os.path.isfile(pj(p)) or sha_file(pj(p)) != s: fj_sha_bad.append(p)
        order_note = 'beklenen kart sirasi (tur gruplari)' if paths == [p for p in exp_order if p in set(paths)] else 'sira kart sirasindan farkli (bilgi; denetci yol -> dizin eslemesini kullanir)'
    else: order_note = 'files.json yok'
    check('files_json_set', FL is not None and not fj_set_bad, problems=fj_set_bad[:5], n_expected=len(EXPF), n_entries=None if FL is None else len(FL), order=order_note)
    check('files_json_sha', FL is not None and not fj_sha_bad, n_mismatch=len(fj_sha_bad), mismatched=fj_sha_bad[:5], note='files.json SHA = bagli kilitteki deger = diskteki SHA-256')
    check('files_json_kinds', FL is not None and not fj_kind_bad, n_mismatch=len(fj_kind_bad), mismatched=fj_kind_bad[:5], kinds=list(KINDS))

    # ---- beklenen tabloyu kaynaktan yeniden insa et
    fi = lambda path: FIDX.get(path, -2)
    strata_pos = None; fp_pos = {}
    if not full:
        if STR is not None: strata_pos = {r: i for i, r in enumerate(STR.tolist())}
        for st in 'ab':
            if st in FPI and S['fp_mode'] == 'record_id': fp_pos[st] = {r: i for i, r in enumerate(FPI[st].tolist())}
    n_sa_strata = int(np.char.startswith(STR, 'a:').sum()) if STR is not None else 0
    HAS = []; parts = {c: [] for c in COLUMNS}; strata_rank = 0; fp_rank = {'a': 0, 'b': 0}; slices = []
    for st in 'ab':
        for g in gset:
            F = REC.get((st, g))
            if F is None: continue
            n = len(F['record_id']); rid = F['record_id'].astype(str); rl = rid.tolist(); sel = SEL[(st, g)]; cum = np.cumsum(sel) - 1
            dec = [parse_rid(x) for x in rl]
            op = np.array([d[1] if d else '' for d in dec], dtype=str) if n else np.array([], str)
            gid = np.array([group_of_op(o) for o in op.tolist()], np.int64)
            rpath = f'{S["sa" if st == "a" else "sb"]}/records_g{g}.npz'
            col = {}
            col['record_id'] = rid; col['stage'] = np.full(n, TAG[st], '<U2'); col['op_id'] = op; col['group_id'] = gid; col['split'] = F['split'].astype(str)
            col['pidx'] = np.asarray(F['pidx']).astype(np.int64); col['noise_id'] = np.asarray(F['noise_id']).astype(np.int64)
            col['parent_record_id'] = F['parent_record_id'].astype(str) if st == 'b' else np.full(n, '', str)
            col['rec_file'] = np.full(n, fi(rpath), np.int32); col['rec_row'] = np.arange(n, dtype=np.int64)
            if st == 'b': col['alog_file'] = np.full(n, fi(f'{S["sb"]}/attack_log_g{g}.jsonl'), np.int32); col['alog_line'] = np.arange(n, dtype=np.int64)
            else: col['alog_file'] = np.full(n, -1, np.int32); col['alog_line'] = np.full(n, -1, np.int64)
            dsa = np.full(n, -1, np.int32); hasd = np.zeros(n, bool)
            for j, o in enumerate(op.tolist()):
                for i_, d_ in enumerate(S['dsa']):
                    if i_ < len(LSET) and o in LSET[i_]: dsa[j] = fi(f'{d_}/labels.json'); hasd[j] = True; break
            col['dsa_file'] = dsa; col['in_row_set'] = sel.copy(); HAS.append(hasd)
            col['graph_file'] = np.where(sel, fi(f'{S["graph"]}/graph_records_{TAG[st]}_g{g}.npz'), -1).astype(np.int32); col['graph_row'] = np.where(sel, cum, -1).astype(np.int64)
            col['loc_file'] = np.where(sel, fi(f'{S["loc"]}/labels_loc_{TAG[st]}_g{g}.npz'), -1).astype(np.int32); col['loc_row'] = np.where(sel, cum, -1).astype(np.int64)
            if full: srow = np.where(sel, strata_rank + cum, -1).astype(np.int64)
            else: srow = np.array([strata_pos.get(rl[j], -3) if (sel[j] and strata_pos is not None) else (-3 if sel[j] else -1) for j in range(n)], np.int64)
            col['strata_row'] = srow
            col['fp_file'] = np.where(sel, fi(f'{S["sa" if st == "a" else "sb"]}/features_primary.npz'), -1).astype(np.int32)
            if full: frow = np.where(sel, fp_rank[st] + cum, -1).astype(np.int64)
            elif S['fp_mode'] == 'record_id': frow = np.array([fp_pos.get(st, {}).get(rl[j], -3) if sel[j] else -1 for j in range(n)], np.int64)
            else: frow = np.where(sel, np.where(srow >= 0, srow - (0 if st == 'a' else n_sa_strata), -3), -1).astype(np.int64)
            col['fp_row'] = frow
            strata_rank += int(sel.sum()); fp_rank[st] += int(sel.sum())
            for c in COLUMNS: parts[c].append(col[c])
            slices.append((st, g, n))
    MY = {c: (np.concatenate(parts[c]) if parts[c] else np.array([], dtype=DTYPE[c][1] or '<U1')) for c in COLUMNS}
    N = len(MY['record_id']); MYH = np.concatenate(HAS) if HAS else np.zeros(0, bool)     # DSA anahtari var (dosya dizininden bagimsiz)
    # tasarim sayilari (kart §5 son ikinci madde) ve yeniden hesaplanan sayimlar
    mine_cells = count_split_cells(MY['split'], MY['stage'], MY['in_row_set'], np.where(MYH, 0, -1), MY['op_id'])
    dsa_ops_all = len(set(MY['op_id'][MYH].tolist()))
    st_a = MY['stage'] == 'sa'; st_b = MY['stage'] == 'sb'
    dsa_a = int((MYH & st_a).sum()); dsa_b = int((MYH & st_b).sum())
    nod_a = int((~MYH & st_a).sum()); nod_b = int((~MYH & st_b).sum())
    if full: check('pre_design_counts', dsa_ops_all == EX['n_dsa_ops'] and (dsa_a, dsa_b, nod_a, nod_b) == (EX['dsa_rows_a'], EX['dsa_rows_b'], EX['nodsa_a'], EX['nodsa_b']), dsa_op_ids=dsa_ops_all,
                   dsa_rows=dict(sa=dsa_a, sb=dsa_b), no_dsa_rows=dict(sa=nod_a, sb=nod_b),
                   expected=dict(dsa_op_ids=EX['n_dsa_ops'], dsa_rows=dict(sa=EX['dsa_rows_a'], sb=EX['dsa_rows_b']), no_dsa_rows=dict(sa=EX['nodsa_a'], sb=EX['nodsa_b'])))
    else: check('pre_design_counts', True, skipped=True, dsa_op_ids=dsa_ops_all, dsa_rows=dict(sa=dsa_a, sb=dsa_b), no_dsa_rows=dict(sa=nod_a, sb=nod_b), note='alt kume: beklenti atlandi')
    ext_bad = dict(noise=V.count('ext_noise_id_k'), parent=V.count('ext_parent_matches_id'))
    check('ext_noise_id_k', ext_bad['noise'] == 0, violations=ext_bad['noise'], note='KART DISI YORUM (J5): record_id k parcasi = noise_id')
    check('ext_parent_matches_id', ext_bad['parent'] == 0, violations=ext_bad['parent'], note='KART DISI YORUM (J5): parent_record_id = a:{op_id}:{k}')

    # ---- join_table.npz: yerlesim ve sutun sutun, satir satir karsilastirma
    PT = None; layout_bad = []; key_bad = []
    if os.path.isfile(files['join_table.npz']):
        LOG.log(files['join_table.npz'], 'audit-read', rel=rel(files['join_table.npz']))
        try:
            Z = np.load(files['join_table.npz'], allow_pickle=False); keys = list(Z.files)
            if set(keys) != set(COLUMNS) or len(keys) != len(COLUMNS): key_bad.append(f'eksik: {sorted(set(COLUMNS) - set(keys))}; fazla: {sorted(set(keys) - set(COLUMNS))}')
            elif tuple(keys) != COLUMNS: warn(f'join_table.npz sutun sirasi kart §3 sirasindan farkli: {keys}')
            PT = {}
            for c in COLUMNS:
                if c not in keys: continue
                a = Z[c]; kind, exact = DTYPE[c]
                if a.ndim != 1: layout_bad.append(f'{c}: ndim {a.ndim}'); continue
                if kind == 'U' and a.dtype.kind != 'U': layout_bad.append(f'{c}: dtype {a.dtype} (beklenen <U)'); continue
                if exact and a.dtype != np.dtype(exact): layout_bad.append(f'{c}: dtype {a.dtype} (beklenen {exact})'); continue
                if kind != 'U' and a.dtype.kind not in 'ib': layout_bad.append(f'{c}: dtype {a.dtype}'); continue
                PT[c] = a
            if PT:
                ln = {len(a) for a in PT.values()}
                if len(ln) > 1: layout_bad.append(f'sutun uzunluklari farkli: {sorted(ln)}')
        except Exception as ex: layout_bad.append(f'join_table.npz okunamadi: {ex!r}'); PT = None
    check('layout_keys', not key_bad and PT is not None, problems=key_bad, n_columns_expected=len(COLUMNS))
    check('layout_dtypes_shapes', not layout_bad and PT is not None and len(PT) == len(COLUMNS), problems=layout_bad[:15], n_expected_rows=N)
    row_set_ok = False
    if PT is not None and 'record_id' in PT:
        pr = PT['record_id']
        if pr.shape != MY['record_id'].shape or sorted(pr.astype(str).tolist()) != sorted(MY['record_id'].tolist()):
            check('row_set', False, producer_rows=int(pr.shape[0]), expected_rows=N); check('row_order', False, note='satir kumesi farkli: siralama dogrulanamadi')
        else:
            row_set_ok = True; check('row_set', True, rows=N)
            check('row_order', bool(np.array_equal(pr.astype(str), MY['record_id'])), note='once sa sonra sb, group_id artan, grup icinde kaynak sirasi')
    else: check('row_set', False, note='record_id sutunu yok'); check('row_order', False, note='record_id sutunu yok')
    for c in COLUMNS:
        a = None if PT is None else PT.get(c)
        if a is None or a.shape != MY[c].shape: check('col_' + c, False, note='sutun yok/bicim hatali: dogrulanamadi'); continue
        b = MY[c]; neq = np.asarray(a != b)
        per = {sp: int(neq[MY['split'] == sp].sum()) for sp in SPLITS}; tot_n = int(neq.sum()); ex = {}
        if tot_n and c != 'record_id':
            tr = np.where(neq & (MY['split'] != 'test') & (MY['split'] != 'cal'))[0][:3]; ex = {'train_val_ornek_record_id': [str(MY['record_id'][i]) for i in tr]}
        check('col_' + c, tot_n == 0, n_rows=N, n_mismatch_by_split=per, **ex)

    # ---- her gostergeyi bütün satirlarda izle (uretici tablosu, uretici files.json): orneklem yok
    def split_counts(bad_mask): return {sp: int(bad_mask[PT['split'] == sp].sum()) for sp in SPLITS}
    FPATH = [p for p, s, k in FL] if FL is not None else []; FKIND = [k for p, s, k in FL] if FL is not None else []
    ptr_ready = PT is not None and len(PT) == len(COLUMNS) and FL is not None and len({len(a) for a in PT.values()}) == 1
    NP = len(PT['record_id']) if PT else 0
    cache = {}
    def ids_of(fidx, kind):
        key = (fidx, kind)
        if key not in cache:
            p = pj(FPATH[fidx])
            if not os.path.isfile(p): cache[key] = None
            elif kind == 'rec_ids': cache[key] = np.load(p, allow_pickle=False)['record_id'].astype(str)
            elif kind == 'alog': cache[key] = np.array([x if x is not None else '' for x in load_alog_ids(p)[0]], dtype=str)
            elif kind == 'rid': cache[key] = np.load(p, allow_pickle=False)['record_id'].astype(str)
            elif kind == 'fp_tid': cache[key] = np.load(p, allow_pickle=False)['topology_id'].astype(str)
        return cache[key]
    def follow(name, fcol, rcol, mask, want_kind, kind, note, chk_empty=True):
        """mask: gostergenin dolu olmasi gereken satirlar. Dolu satirda: dizin araligi, dosya turu, satir araligi, hedefteki record_id esitligi. Bos satirda: -1."""
        if not ptr_ready: check(name, False, note='tablo ya da files.json okunamadi: izlenemedi'); return
        f = PT[fcol].astype(np.int64) if fcol else np.full(NP, -1, np.int64); r = PT[rcol].astype(np.int64); n = len(r)
        bad = np.zeros(n, bool); why = Counter()
        empty = ~mask
        bd = (empty & ((f != -1) | (r != -1))) if chk_empty else np.zeros(n, bool)
        why['dolu_olmamasi_gereken_satirda_gosterge'] = int(bd.sum()); bad |= bd
        m = mask.copy()
        if fcol:
            rng = m & ((f < 0) | (f >= len(FPATH))); why['dizin_araligi_disi'] = int(rng.sum()); bad |= rng; m &= ~rng
            kd = np.zeros(n, bool); idx = np.where(m)[0]
            for u in np.unique(f[idx]):
                if want_kind(int(u)) is False: kd |= (f == u) & m
            why['dosya_turu_yanlis'] = int(kd.sum()); bad |= kd; m &= ~kd
            fu = np.unique(f[np.where(m)[0]])
        else: fu = np.array([0])
        for u in fu:
            if fcol: sel = m & (f == u); tid = ids_of(int(u), kind)
            else: sel = m; tid = STR
            if tid is None: why['hedef_dosya_yok'] += int(sel.sum()); bad |= sel; continue
            rr = r[sel]; inr = (rr >= 0) & (rr < len(tid)); ii = np.where(sel)[0]
            why['satir_araligi_disi'] += int((~inr).sum()); bad[ii[~inr]] = True
            good = ii[inr]
            if kind == 'fp_tid':
                ops = PT['op_id'][good].astype(str); isn = np.array([bool(N1_OP.search(o)) for o in ops.tolist()], bool)
                tt = tid[r[good]]; mism = (tt == 'base') == isn
                why['hedef_eslesmiyor'] += int(mism.sum()); bad[good[mism]] = True
            else:
                mism = tid[r[good]] != PT['record_id'][good].astype(str); why['hedef_eslesmiyor'] += int(mism.sum()); bad[good[mism]] = True
        check(name, not bad.any(), n_rows=n, n_bad_by_split=split_counts(bad), reasons={k: v for k, v in why.items() if v}, note=note)
    if ptr_ready:
        in_set = PT['in_row_set'].astype(bool); sb_ = PT['stage'].astype(str) == 'sb'
        ISRC = lambda cmp: (lambda u: FKIND[u] == cmp)
        sa_m = ~sb_
        # records: iki asama icin ayri izleme (tur records_a/records_b); sonuc tek kontrolda birlesir
        tmpR = {}
        for nm_, mk, kd in (('a', sa_m, 'records_a'), ('b', sb_, 'records_b')):
            follow('_t_rec_' + nm_, 'rec_file', 'rec_row', mk, (lambda kd_: (lambda u: FKIND[u] == kd_))(kd), 'rec_ids', '', chk_empty=False)
            tmpR[nm_] = CH.pop('_t_rec_' + nm_)
        # kayit satirindaki ek alanlar (izin listesi) tabloyla esit mi
        extra_bad = np.zeros(NP, bool); extra_n = Counter()
        if all(tmpR[k]['pass_'] for k in 'ab'):
            f = PT['rec_file'].astype(np.int64); r = PT['rec_row'].astype(np.int64)
            for u in np.unique(f):
                p = pj(FPATH[int(u)]); sel = np.where(f == u)[0]; stg = 'b' if FKIND[int(u)] == 'records_b' else 'a'
                D = np.load(p, allow_pickle=False); flds = REC_FIELDS_B if stg == 'b' else REC_FIELDS
                for tc, sc in (('group_id', 'group_id'), ('split', 'split'), ('pidx', 'pidx'), ('noise_id', 'noise_id'), ('op_id', 'op_id')) + ((('parent_record_id', 'parent_record_id'),) if stg == 'b' else ()):
                    arr = D[sc]; bm = arr[r[sel]].astype(str) != PT[tc][sel].astype(str) if arr.dtype.kind in 'US' else arr[r[sel]] != PT[tc][sel]
                    extra_bad[sel[bm]] = True; extra_n[tc] += int(bm.sum())
                if stg == 'a' and np.any(PT['parent_record_id'][sel].astype(str) != ''): extra_bad[sel[PT['parent_record_id'][sel].astype(str) != '']] = True; extra_n['parent_record_id'] += 1
                se = D['se_code'].astype(str)[r[sel]]; fe = (D['feasible'].astype(np.int64)[r[sel]] == 1) if stg == 'b' else np.ones(len(sel), bool)
                bm = PT['in_row_set'][sel].astype(bool) != ((se == 'ok') & fe); extra_bad[sel[bm]] = True; extra_n['in_row_set'] += int(bm.sum())
        ok_rec = all(tmpR[k]['pass_'] for k in 'ab') and not extra_bad.any()
        check('ptr_records', ok_rec, n_rows=NP, n_bad_by_split=split_counts(extra_bad) if extra_bad.any() else {sp: 0 for sp in SPLITS}, reasons={**{f'{k}': v['reasons'] for k, v in tmpR.items() if v['reasons']}, **{k: v for k, v in extra_n.items() if v}},
              note='rec_file/rec_row -> kayit dosyasi satiri: record_id, op_id, group_id, split, pidx, noise_id, parent_record_id esit; in_row_set = feasible/se_code kurali')
        follow('ptr_attack_log', 'alog_file', 'alog_line', sb_, ISRC('attack_log'), 'alog', 'alog_file/alog_line -> attack_log satirindaki record_id = tablo record_id (S-b); S-a -1')
        follow('ptr_graph', 'graph_file', 'graph_row', in_set, ISRC('graph'), 'rid', 'graph_file/graph_row -> graf dosyasi satirindaki record_id = tablo record_id; satir kumesi disi -1')
        follow('ptr_loc', 'loc_file', 'loc_row', in_set, ISRC('loc'), 'rid', 'loc_file/loc_row -> yerellestirme dosyasi satirindaki record_id = tablo record_id; satir kumesi disi -1')
        if STR is not None:
            follow('ptr_strata', None, 'strata_row', in_set, None, 'strata', 'strata_row -> strata_ids.npz satirindaki record_id = tablo record_id; satir kumesi disi -1')
        else: check('ptr_strata', False, note='strata_ids.npz okunamadi')
        if S['fp_mode'] == 'record_id': follow('ptr_features_primary', 'fp_file', 'fp_row', in_set, ISRC('features_primary'), 'rid', 'fp_file/fp_row -> features_primary satirindaki record_id = tablo record_id; satir kumesi disi -1')
        else:
            follow('ptr_features_primary', 'fp_file', 'fp_row', in_set, ISRC('features_primary'), 'fp_tid',
                   'IEEE14: fp_file/fp_row -> satir araligi ve topology_id uyumu (kimlik yok; kart §5; J4 vekili); satir kumesi disi -1')
            # fp_row'un asama icinde satir kumesi sirasi oldugu col_fp_row ile sinanir; ek olarak dosya yolu asamaya ozgu olmali
        fpf = PT['fp_file'].astype(np.int64)
        want_idx = np.where(sb_, FIDX.get(f'{S["sb"]}/features_primary.npz', -2), FIDX.get(f'{S["sa"]}/features_primary.npz', -2)).astype(np.int64)
        fp_path_bad = int((in_set & (fpf != want_idx)).sum())
        check('ptr_fp_stage_file', fp_path_bad == 0, n_bad=fp_path_bad, note='fp_file: S-a satiri icin S-a, S-b satiri icin S-b features_primary.npz')
        # DSA gostergesi
        dbad = np.zeros(NP, bool); dwhy = Counter(); f = PT['dsa_file'].astype(np.int64); ops = PT['op_id'].astype(str); opl = ops.tolist()
        pos_label = {}
        for u in np.unique(f):
            if u == -1: continue
            if u < 0 or u >= len(FPATH) or FKIND[int(u)] != 'dsa_labels': dbad |= (f == u); dwhy['dizin_ya_da_tur_yanlis'] += int((f == u).sum()); continue
            ks = set(load_label_keys(pj(FPATH[int(u)]))) if os.path.isfile(pj(FPATH[int(u)])) else None
            if ks is None: dbad |= (f == u); dwhy['hedef_dosya_yok'] += int((f == u).sum()); continue
            idx = np.where(f == u)[0]; mm = np.array([opl[i] not in ks for i in idx], bool); dbad[idx[mm]] = True; dwhy['anahtar_yok'] += int(mm.sum())
        any_set = set().union(*LSET) if LSET else set()
        idx = np.where(f == -1)[0]; mm = np.array([opl[i] in any_set for i in idx], bool); dbad[idx[mm]] = True; dwhy['anahtar_var_ama_-1'] += int(mm.sum())
        check('ptr_dsa', not dbad.any(), n_rows=NP, n_bad_by_split=split_counts(dbad), reasons={k: v for k, v in dwhy.items() if v}, note='dsa_file >= 0 <=> op_id o dosyanin labels.json ust duzey anahtari; aksi -1')
        # on kosul: in_row_set <=> gostergeler >= 0
        iff_bad = np.zeros(NP, bool)
        for c in ('graph_row', 'loc_row', 'strata_row', 'fp_row'): iff_bad |= (PT[c].astype(np.int64) >= 0) != in_set
        for c in ('graph_file', 'loc_file', 'fp_file'): iff_bad |= (PT[c].astype(np.int64) >= 0) != in_set
        sent_bad = np.zeros(NP, bool)
        for c in ('alog_file', 'alog_line'): sent_bad |= (PT[c].astype(np.int64) == -1) != ~sb_
        check('pre_in_row_set_iff', not iff_bad.any() and not sent_bad.any(), n_bad_by_split=split_counts(iff_bad | sent_bad), note='in_row_set <=> graph/loc/strata/fp gostergeleri >= 0; S-a\'da attack_log gostergeleri -1 ve S-b\'de >= 0 (kart §3, §5)')
    else:
        for nm in ('ptr_records', 'ptr_attack_log', 'ptr_graph', 'ptr_loc', 'ptr_strata', 'ptr_features_primary', 'ptr_fp_stage_file', 'ptr_dsa', 'pre_in_row_set_iff'): check(nm, False, note='tablo ya da files.json okunamadi: izlenemedi')

    # ---- uretici raporu
    REP = None; rep_ok = False
    if os.path.isfile(files['report.json']):
        LOG.log(files['report.json'], 'audit-read', rel=rel(files['report.json']))
        try: REP = jload(files['report.json']); rep_ok = isinstance(REP, dict)
        except Exception as ex: warn(f'report.json okunamadi: {ex!r}')
    check('report_present', rep_ok)
    REPx = REP if rep_ok else {}
    hexes = all_hex_values(REPx)
    check('report_card_sha', rep_ok and card_sha in hexes, card_sha256=card_sha, note='rapor, dondurulmus kartin tam SHA-256 degerini tasimali')
    cells, conflicts = extract_cells(REPx) if rep_ok else ({}, [])
    for met in ('rows', 'in_row_set', 'dsa_rows', 'dsa_ops'):
        diffs = []; found = 0
        for key, mc in mine_cells.items():
            got = cells.get(key, {}).get(met)
            if got is None: diffs.append((key, 'raporda yok'))
            else:
                found += 1
                if got != mc[met]: diffs.append((key, 'farkli'))
        for key, d in cells.items():
            if key not in mine_cells and d.get(met, 0) != 0: diffs.append((key, 'denetcide bos hucre raporda dolu'))
        check('report_counts_' + met, rep_ok and not diffs and not conflicts and found > 0, n_cells_mine=len(mine_cells), n_cells_found_in_report=found, n_different=len(diffs),
              different=[f'{k[0]}/{k[1]}: {w}' for k, w in diffs[:8]], conflicts=conflicts[:5], note='bolme x asama basina sayim (J6); uyusmazlikta degerler yazilmaz')
    nh, hx = report_hygiene(REPx); check('report_hygiene', rep_ok and nh == 0, n_violations=nh, examples=hx)
    npv = find_key_values(REPx, lambda k: 'numpy' in k)
    if npv and all(str(v) != np.__version__ for v in npv): warn(f'rapordaki numpy surumu {npv[:2]} bu denetcinin numpy {np.__version__} surumunden farkli')

    # ---- manifest
    mf_bad = []; mf_cover = dict(outputs=0, locks=0, card=0, source_sha_in_manifest=0); code_pairs = []
    if not os.path.isfile(files['manifest.json']): mf_bad.append('manifest.json yok')
    else:
        LOG.log(files['manifest.json'], 'audit-read', rel=rel(files['manifest.json']))
        try:
            MF = jload(files['manifest.json']); pairs = []; hexset = set(); walk_manifest(MF, pairs, hexset); listed = {}
            for pth, h in pairs:
                pp = norm_path(pth, proj); bn = os.path.basename(pp)
                if bn.endswith('.py'): code_pairs.append(pp); continue
                disk = None
                if pp in EXPF: disk = pj(pp)
                elif bn in OUT_FILES: disk = P(bn)
                else: disk = next((c_ for c_ in (pj(pp), P(bn)) if os.path.isfile(c_)), None)
                if disk is None or not os.path.isfile(disk): continue          # yol cozulemeyen/diskte olmayan girdi: yalniz bilinen dosyalar dogrulanir
                if sha_file(disk) != h: mf_bad.append(f'manifest SHA diskle uyusmuyor: {pth}')
                listed.setdefault(bn, h)
            for fn in OUT_FILES:
                if fn in ('manifest.json', 'audit.json'): continue
                if fn not in listed: mf_bad.append(f'cikti dosyasi manifestte yok: {fn}')
                else: mf_cover['outputs'] += 1
            for nm_, p_ in LKP.items():
                if sha_file(p_) in hexset: mf_cover['locks'] += 1
                else: mf_bad.append(f'{nm_} kilidinin SHA\'si manifestte yok')
            if card_sha in hexset: mf_cover['card'] = 1
            else: mf_bad.append('kart SHA\'si manifestte yok')
            mf_cover['source_sha_in_manifest'] = sum(1 for p in EXPF if os.path.isfile(pj(p)) and sha_file(pj(p)) in hexset)
            if mf_cover['source_sha_in_manifest'] < len(EXPF): warn(f"{len(EXPF) - mf_cover['source_sha_in_manifest']} kaynak dosya SHA'si manifestte tek tek yok (files.json tasir)")
            if not find_key_values(MF, lambda k: 'python' in k): mf_bad.append('python surumu manifestte yok')
            if not find_key_values(MF, lambda k: 'numpy' in k): mf_bad.append('numpy surumu manifestte yok')
        except Exception as ex: mf_bad.append(f'manifest.json cozulemedi: {ex!r}')
    check('manifest', not mf_bad, problems=mf_bad[:25], n_problems=len(mf_bad), covered=mf_cover, code_entries_not_verified=code_pairs[:4], note='kod (.py) SHA\'lari bu denetcide diskten dogrulanmaz (J7)')

    # ---- schema.json
    sc_bad = []; sc_kinds_bad = []
    if os.path.isfile(files['schema.json']):
        LOG.log(files['schema.json'], 'audit-read', rel=rel(files['schema.json']))
        try:
            SC = jload(files['schema.json']); nm_set = schema_names(SC); txt = json.dumps(SC, ensure_ascii=False)
            sc_bad = [c for c in COLUMNS if c not in nm_set]; sc_kinds_bad = [k for k in KINDS if not re.search(r'(?<![A-Za-z0-9_])' + re.escape(k) + r'(?![A-Za-z0-9_])', txt)]
            for c in COLUMNS:                                       # dtype sozlugu bilgi amaclidir
                if c in nm_set and PT is not None and c in PT and str(PT[c].dtype) not in txt and DTYPE[c][1] and DTYPE[c][1] not in txt: warn(f'schema.json {c} icin dtype {DTYPE[c][1]} bulunamadi')
        except Exception as ex: sc_bad = [f'schema.json okunamadi: {ex!r}']
    else: sc_bad = ['schema.json yok']
    check('schema_columns', not sc_bad, missing=sc_bad[:25], n_columns=len(COLUMNS), note='sutun adlari (J9)')
    check('schema_kinds', not sc_kinds_bad, missing=sc_kinds_bad, kinds=list(KINDS))

    # ---- uretici erisim gunlugu
    pa_bad = []; pa_n = 0; seen_p = {}
    exp_by_path = dict(EXPF); skip_names = ('analiz_kumesi_kilidi_', 'Z1D_BIRLESTIRME_KARTI')
    if not os.path.isfile(files['access_log.jsonl']): pa_bad.append('access_log.jsonl yok')
    else:
        LOG.log(files['access_log.jsonl'], 'audit-read', rel=rel(files['access_log.jsonl']))
        with open(files['access_log.jsonl'], encoding='utf-8') as f:
            for ln, line in enumerate(f, 1):
                if not line.strip(): continue
                try: e = json.loads(line)
                except Exception: pa_bad.append(f'satir {ln}: JSON degil'); continue
                pa_n += 1; pth = norm_path(e.get('path', ''), proj); bn = os.path.basename(pth); role = e.get('role'); sh = e.get('sha256') or e.get('sha'); spl = e.get('split')
                flds = e.get('fields', e.get('keys'))
                if any(bn.startswith(s_) for s_ in skip_names) or bn in OUT_FILES or role in ('lock', 'audit-read'): continue
                if pth in exp_by_path: kd = exp_by_path[pth][0]; want = exp_by_path[pth][1]
                elif bn == 'constants.json' and pth in (f'{S["sa"]}/constants.json', f'{S["sb"]}/constants.json'): kd = 'constants'; want = LSB.get('constants.json') if pth.startswith(S['sb']) else LSA.get('constants.json')
                else: pa_bad.append(f'satir {ln}: okuma listesi disi dosya: {pth}'); continue
                seen_p.setdefault(pth, []).append(sh)
                if role != 'structural-check': pa_bad.append(f'satir {ln}: {bn} {role} rolu ile acilmis (yalniz structural-check)')
                if sh != want: pa_bad.append(f'satir {ln}: SHA kilitle uyusmuyor: {pth}')
                if kd in MIXED_KINDS and spl != 'mixed': pa_bad.append(f'satir {ln}: {kd} dosyasi split={spl} (beklenen mixed): {pth}')
                if kd == 'features_primary' and spl not in (None, 'mixed'): warn(f'features_primary satiri split={spl} (karma bolmeli dosya; mixed beklenir)')
                if kd in ('records_a', 'records_b', 'attack_log', 'graph', 'loc') and spl is not None:
                    m_ = re.search(r'_g(\d+)\.(?:npz|jsonl)$', bn)
                    if m_ and splits.get(int(m_.group(1))) != spl: pa_bad.append(f'satir {ln}: {pth} split={spl} (constants: {splits.get(int(m_.group(1)))})')
                if isinstance(flds, list):
                    allowed = {norm_tok(x).replace('_', '') for x in ALLOWED_FIELDS[kd]} if kd != 'constants' else {'groupsplits'}
                    allowed |= {x for x in ALLOWED_FIELDS[kd]}
                    bad_f = [x for x in flds if x not in ALLOWED_FIELDS[kd] and norm_tok(x).replace('_', '') not in allowed]
                    if bad_f: pa_bad.append(f'satir {ln}: okuma listesi disi alan {sorted(bad_f)}: {pth}')
        miss_cov = [p for p in EXPF if p not in seen_p]
        if miss_cov: pa_bad.append(f'{len(miss_cov)} dosya gunlukte yok: {miss_cov[:3]}')
        for p, shs in seen_p.items():
            if p in EXPF and EXPF[p][1] not in shs: pa_bad.append(f'{p}: gunlukte kilitle eslesen SHA yok')
        if f'{S["sb"]}/constants.json' not in seen_p: pa_bad.append('S-b constants.json gunlukte yok')
    check('producer_access_log', not pa_bad, n_entries=pa_n, problems=pa_bad[:25], n_problems=len(pa_bad), note='J8')

    # ---- kendi erisim denetimi
    bad_own = [e for e in LOG.buf if (e.get('split') in RESTRICTED and e['role'] != 'count') or (e.get('split') == 'mixed' and e['role'] != 'count')
               or (e.get('split') in ('train', 'val') and e['role'] != 'structural-check')]
    check('own_access', not bad_own, n_entries=len(LOG.buf), roles=dict(ROLE_FOR))

    # ---- audit.json icerigi: yalniz sayimlar
    R['counts'] = [dict(split=k[0], stage=k[1], **v) for k, v in sorted(mine_cells.items(), key=lambda kv: (SPLITS.index(kv[0][0]), kv[0][1]))]
    R['rows'] = {f'{k[0]}/{k[1]}': v['rows'] for k, v in mine_cells.items()}
    R['totals'] = dict(rows=dict(sa=int(st_a.sum()), sb=int(st_b.sum())), in_row_set=dict(sa=int((MY['in_row_set'] & st_a).sum()), sb=int((MY['in_row_set'] & st_b).sum())), dsa_op_ids=dsa_ops_all,
                       dsa_rows=dict(sa=dsa_a, sb=dsa_b), no_dsa_rows=dict(sa=nod_a, sb=nod_b))
    R['n_rows'] = N; R['n_files_expected'] = len(EXPF); R['n_groups'] = len(gset)
    return fin()


def finish(R, CH, LOG, out_audit, out_log):
    R['pass_'] = bool(CH) and all(c['pass_'] for c in CH.values())
    R['n_checks'] = len(CH); R['failed_checks'] = sorted(k for k, v in CH.items() if not v['pass_'])
    with open(out_audit, 'w', encoding='utf-8') as f: json.dump(R, f, indent=1, ensure_ascii=False, default=str)
    with open(out_log, 'w', encoding='utf-8') as f:
        for e in LOG.buf: f.write(json.dumps(e, ensure_ascii=False) + '\n')
    return R


def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-d A4 birlestirme tablosu bagimsiz denetimi')
    ap.add_argument('run_dir'); ap.add_argument('--system', required=True, choices=('ieee14', 'ieee39'))
    ap.add_argument('--groups', default=None, help='yalniz kod sinamasi: ornek 0,3,5-7 (uretici tablosu ayni alt kume uzerinde kurulmus olmali)')
    ap.add_argument('--proj-root', default=PROJ); ap.add_argument('--overwrite', action='store_true')
    a = ap.parse_args(argv)
    try: R = run_audit(a.run_dir, a.system, groups=parse_groups(a.groups) if a.groups else None, proj=a.proj_root, overwrite=a.overwrite)
    except FileExistsError as ex: print('HATA:', ex); return 2
    for k, v in R['checks'].items(): print(f"{'PASS' if v['pass_'] else 'FAIL'}  {k}")
    print('AUDIT', 'PASS' if R['pass_'] else 'FAIL', '->', os.path.join(a.run_dir, 'audit.json'))
    return 0 if R['pass_'] else 1


if __name__ == '__main__': sys.exit(main())
