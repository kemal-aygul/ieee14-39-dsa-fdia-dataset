# Z1-b degerlendirme katmanlari kimlik tablosunun BAGIMSIZ yeniden sayimi / denetcisi (on_kayit/Z1B_TANIM_KARTI.md §6 "Bagimsiz yeniden sayim"; AGENTS kural 5).
# BAGIMSIZLIK: uretici betiklerden (strata_ids.py, code_test_strata.py) HICBIR SEY ice aktarmaz, onlari acmaz; generator/ altindan hicbir modul ice aktarmaz. Yalniz numpy + standart kutuphane.
# Her sey karttan ve kaynak kayitlardan yeniden turetilir; uretici ciktisiyla (strata_ids.npz, report.json, manifest.json, access_log.jsonl) karsilastirilir.
#   python audit_strata.py <run_dir> --system {ieee14,ieee39} [--groups 0,3,5-7] [--proj-root DIR] [--overwrite]
# Yazdigi tek yerler: <run_dir>/audit.json ve <run_dir>/audit_access_log.jsonl (--overwrite olmadan mevcut dosyanin ustune yazmaz).
# Test hijyeni (kart §6): roller egitim 'stat', dogrulama 'structural-check', test/kalibrasyon 'count'. test/cal icin yalniz esitlik sonucu ve sayim yazilir; dagilim istatistigi
#   (tersil, ortalama, histogram...) YALNIZ egitim icin hesaplanir. Okunan alanlar kart §6 okuma listesiyle sinirlidir; z, x_hat, c, a, J okunmaz; points.json'dan yalniz op_id ve event_type tutulur.
# --groups: yalniz kod sinamasi icin. Uretici tablosu AYNI grup alt kumesi uzerinde kurulmus olmalidir (kesim noktalari alt kumedeki egitim gruplarindan hesaplanir); bu kipte
#   satir toplami ve eksiksiz-egitim beklentisi atlanir ve audit.json 'delivery_verdict' = false olur.
# Cikis kodu: gecerse 0, kalirsa 1, mevcut audit.json varsa ve --overwrite yoksa 2.
import os, sys, re, json, math, hashlib, time, argparse, struct
from collections import defaultdict, Counter
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
VERSION = 'audit_strata 1.0'
HEX64 = re.compile(r'[0-9a-f]{64}')
CARD_REL = 'on_kayit/Z1B_TANIM_KARTI.md'
CARD_SHA = '5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848'   # dondurulmus kartin tam SHA-256 degeri (gorev tanimi)
SPLITS = ('train', 'val', 'cal', 'test')
RESTRICTED = ('test', 'cal')
ROLE_FOR = dict(train='stat', val='structural-check', cal='count', test='count')   # kart §6 rolleri (denetci)
K4_FAMS = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')              # kart §2 K4
FAM_SA = ('clean',)
FAM_SB = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
ALL_FAMS = FAM_SA + FAM_SB
D1_RATES = (0.05, 0.10, 0.20, 0.30)
EVENTS = ('none', 'drift', 'loadstep', 'n1')
TAG = {'a': 'sa', 'b': 'sb'}
RID = re.compile(r'^([ab]):g(\d+)_')
EXPECTED_ROWS = {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}   # kart §6
N_POINTS = 3600
SYS = {
    'ieee14': dict(NB=14, REF=0, root='on_kayit/analiz_kumesi_kilidi_ieee14.json', G='on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json',
                   Z1c='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json', d2k=(1, 2),
                   points=('runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json')),
    'ieee39': dict(NB=39, REF=38, root='on_kayit/analiz_kumesi_kilidi_ieee39.json', G='on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json',
                   Z1c='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json', d2k=None,      # IEEE39: constants.json D2_K
                   points=('runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json')),
}
COLUMNS = ('record_id', 'stage', 'split', 'group_id', 'band', 'topo', 'topology_id', 'family', 'mag_bin', 'dos_p', 'rtu_k', 'event', 'bus_label_defined')
DTYPE = dict(record_id=('U', None), stage=('U', '<U2'), split=('U', '<U5'), group_id=('i', 'int64'), band=('i', 'int64'), topo=('U', '<U4'),
             topology_id=('U', None), family=('U', '<U5'), mag_bin=('i', 'int8'), dos_p=('f', 'float64'), rtu_k=('i', 'int8'), event=('U', '<U8'), bus_label_defined=('b', 'bool'))
FA = ('record_id', 'op_id', 'split', 'group_id', 'topology_id', 'attack_family', 'se_code')                       # kart §6: S-a okuma listesi
FB = FA + ('feasible', 'target_magnitude', 'dos_rate', 'rtu_lost')                                                 # S-b okuma listesi
ASSUMPTIONS = [
    'F1 kart §5a: strata_ids.npz tam olarak 13 sutun (record_id, stage, split, group_id, band, topo, topology_id, family, mag_bin, dos_p, rtu_k, event, bus_label_defined); '
    'dtype: stage <U2, split <U5, topo <U4, family <U5, event <U8, group_id/band int64, mag_bin/rtu_k int8, dos_p float64, bus_label_defined bool; record_id ve topology_id kartta yalniz "<U" (genislik serbest).',
    'F2 beklenen satir sirasi: once sa sonra sb; grup artan; grup icinde kaynak sirasi (satir kumesi suzgecinden sonra). Graf (graph_records_*) ve Z1c etiket (labels_loc_*) record_id sirasi ile ayni olmali.',
    'F3 dos_p karsilastirmasi bit duzeyindedir (NaN konumlari esit, digerleri int64 gorunumu esit); -0.0 ile 0.0 farkli sayilir.',
    'F4 report.json anahtar adlari kartta sabit degildir: kesim noktasi dugumu q1/q2 (ya da q1_hex/q2_hex ya da 2 elemanli cuts listesi) ve n; numpy surumu anahtar adinda "numpy" gecen yaprak; '
    'kart SHA\'si deger olarak (anahtardan bagimsiz) aranir; §5b sayimlari {split, stage, band, topo, family, mag_bin, dos_p, rtu_k, event, n/count} satir listesi (L3: {split, topology_id, family, n}) '
    'ya da ayni alanlari "|", "/" ya da "," ile birlestiren anahtar -> sayi sozlugu olarak aranir. Eksik alan: mag_bin -1, dos_p NaN, rtu_k -1 sayilir. Bulunamayan tablo report_counts_* kontrolunu kaldirir.',
    'F5 report.json test/cal hijyeni: split = test/cal dugumlerinde (anahtar ya da split alani) tamsayi olmayan sayi (kimlik alani dos_p haric), hist/quantile/mean/std/min/max/median/q1/q2/cut/magnitude anahtari ya da >= 3 elemanli sayi listesi ihlaldir.',
    'F6 manifest.json: (yol, sha256) ciftleri ve her hex-64 degeri genel olarak taranir; .py (kod) girdileri bu denetcide DISKTEN DOGRULANMAZ (uretici kodu bu is paketinde acilmaz); kod SHA baglama kilit yazicisinin isidir. '
    'strata_ids.npz, report.json, access_log.jsonl manifestte listelenmeli ve diskle eslesmeli; kullanilan kaynak/graf/etiket/kilit/points/kart SHA\'lari hex kumesinde bulunmali.',
    'F7 uretici access_log.jsonl: satirlar {path, sha256, role, [split], [keys|fields]}. test/cal/val kaynak ve graf dosyalari yalniz structural-check; egitim S-b kaynaklari en az bir kez stat; points.json yalniz structural-check '
    've her points dosyasi icin dort bolmenin her birinde en az bir satir; keys/fields varsa okuma listesinin altkumesi (points icin {op_id, event_type}). Kaynak/graf/etiket SHA\'lari kilitlerle eslesmeli.',
    'F4b uretici bicimi: counts = {columns: [split, stage, K1_band, K2_topo, K3_family, K4_mag_bin, K5_dos_p, K5_rtu_k, K6_event, n], rows: [[...]]} ve counts_l3 = {columns: [topology_id, K3_family, split, n], rows}; '
    'bu bicim satir sozluklerine acilir; dos_p ikili (bit) esitlik, null = NaN; K4 -1, K5_rtu_k -1 tanimsiz.',
    'F8b uretici manifestinde Z1c etiket dosyasi SHA degerlerinin bulunmamasi uyaridir (hata degil): uretici yalniz graf record_id okur (kart §5a); Z1c sirasi labels_loc_sha ve order_vs_labels_loc ile ayri sinanir.',
    'F8 Z1c etiket dosyalarindan yalniz record_id okunur (np.load tembel); SHA Z1c kilidindeki files haritasiyla eslesmeli.',
    'F9 constants.json S-b kosu klasorunden (SHA\'si Sb kilidinde); S-a constants.json Sa kilidinde listeliyse ayni group_splits/group_band beklenir. D2 uzunluk kumesi: IEEE14 {1,2}, IEEE39 constants D2_K.',
    'F10 K4 kaynagi: egitim S-b dosyalarinin TUM satirlari (feasible/se_code suzgeci yok), attack_family in K4 ve target_magnitude sonlu; havuz bolmeden bagimsiz tasarim cekilisi (kart §3).',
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


def parse_groups(s):
    out = set()
    for tok in s.split(','):
        tok = tok.strip()
        if not tok: continue
        if '-' in tok: a, b = tok.split('-'); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(tok))
    return out


class AccessLog:
    """Denetcinin erisim gunlugu. Roller: egitim 'stat', dogrulama 'structural-check', test/cal 'count' (kart §6). Kaynak/graf/etiket dosyalari icin bolme-rol eslesmesi zorunludur."""
    def __init__(self, session): self.buf = []; self.session = session
    def log(self, path, role, split=None, rel=None, kind=None, fields=None):
        if kind in ('records', 'graph', 'labels') and role != ROLE_FOR[split]: raise RuntimeError(f'{split} bolmesi {kind} dosyasi {role} rolu ile acilamaz (beklenen {ROLE_FOR[split]}): {path}')
        if split in RESTRICTED and role != 'count': raise RuntimeError(f'{split} bolmesi dosyasi {role} rolu ile acilamaz: {path}')
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), session=self.session, tool=VERSION, path=(rel or path).replace(os.sep, '/'), sha256=sha_file(path), role=role)
        if split is not None: e['split'] = split
        if fields is not None: e['fields'] = list(fields)
        self.buf.append(e); return e['sha256']


class Tally:
    def __init__(self): self.n = defaultdict(int); self.g = defaultdict(set); self.ctx = (None, None)
    def add(self, name, n=1):
        n = int(n)
        if n <= 0: return
        self.n[name] += n
        if self.ctx[0]: self.g[name].add(self.ctx[0])
    def count(self, name): return self.n.get(name, 0)
    def groups(self, name): return sorted(self.g.get(name, ()))[:25]


# ---------------------------------------------------------------- kesim noktalari (kart §3)
def compute_cuts(x):
    """x: egitim K4 havuzu (float64). Doner (n, q1, q2) -- kart §3: numpy.quantile(x, [1/3, 2/3], method='linear')."""
    x = np.asarray(x, np.float64); n = int(x.size)
    if n == 0: return n, None, None
    q = np.quantile(x, [1 / 3, 2 / 3], method='linear')
    return n, float(q[0]), float(q[1])


def assign_bins(m, q1, q2):
    """kart §3: int(numpy.searchsorted(numpy.array([q1, q2]), m, side='left')); esitlik alt dilime."""
    return np.searchsorted(np.array([q1, q2], np.float64), np.asarray(m, np.float64), side='left').astype(np.int8)


# ---------------------------------------------------------------- bir (asama, grup) dosyasinin kaynaktan turetilmesi
def derive_group(st, F, g, split, CT, V, cuts=None):
    """F: dosyanin okunan alanlari (tum satirlar). CT: baglam (splits, bands, nb, line_set, d2k, events: op_id -> event). V: Tally (ctx ayarli).
    Doner: satir kumesi icin sutun sozlugu (kart §5a) ya da None."""
    fields = FA if st == 'a' else FB
    if any(k not in F for k in fields): V.add('pre_source_fields'); return None
    n_all = len(F['record_id'])
    if any(len(F[k]) != n_all for k in fields): V.add('pre_source_fields'); return None
    rid = F['record_id'].astype(str); se = F['se_code'].astype(str); fam_all = F['attack_family'].astype(str)
    # --- bolme / grup / record_id (tum dosya)
    V.add('pre_split_group', int((F['split'].astype(str) != CT['splits'][g]).sum()) + int((np.asarray(F['group_id']) != g).sum()))
    m_ = [RID.match(x) for x in rid.tolist()]
    V.add('pre_record_id', sum(1 for x in m_ if x is None or x.group(1) != st or int(x.group(2)) != g) + (n_all - len(set(rid.tolist()))))
    allowed = FAM_SA if st == 'a' else FAM_SB
    V.add('pre_family', int((~np.isin(fam_all, allowed)).sum()))
    if st == 'a': sel = se == 'ok'
    else: sel = (np.asarray(F['feasible']).astype(np.int64) == 1) & (se == 'ok')
    # Kart §6:196-205: on kosullar HER kayit icin gecerlidir (yalniz target_magnitude maddesi satir kumesiyle sinirli). Bu yuzden asagidaki turetmeler dosyanin TUM satirlarinda yapilir; tabloya satir kumesi alinir.
    n = n_all; fam = fam_all; topo_id = F['topology_id'].astype(str)
    V.add('pre_topology_id', int((~np.isin(topo_id, CT['topo_ok'])).sum()))               # kart §5a bicimi, tum kayitlar
    topo = np.where(topo_id == 'base', 'base', 'n1')
    mag = np.full(n, -1, np.int8); dos_p = np.full(n, np.nan, np.float64); rtu_k = np.full(n, -1, np.int8)
    if st == 'b':
        tm = np.asarray(F['target_magnitude'], np.float64); k4 = np.isin(fam, K4_FAMS)
        V.add('pre_target_magnitude', int((sel & k4 & ~(np.isfinite(tm) & (tm > 0))).sum()) + int((sel & ~k4 & ~np.isnan(tm)).sum()))   # yalniz satir kumesi (kart §6:197)
        ok_tm = k4 & np.isfinite(tm)
        if cuts is not None and ok_tm.any(): mag[ok_tm] = assign_bins(tm[ok_tm], cuts[0], cuts[1])
        dr = np.asarray(F['dos_rate'], np.float64); d1 = fam == 'D1'; d3 = fam == 'D3'
        V.add('pre_dos_rate', int((d1 & ~np.isin(dr, D1_RATES)).sum()) + int((d3 & ~(dr == 0.10)).sum()) + int((~d1 & ~d3 & ~np.isnan(dr)).sum()))   # tum kayitlar
        dos_p[d1] = dr[d1]
        rl = F['rtu_lost'].astype(str); bad = 0
        for i in range(n):                                                                     # tum kayitlar
            s_ = rl[i]
            if fam[i] == 'D2':
                try: v = json.loads(s_)
                except Exception: bad += 1; continue
                if (not isinstance(v, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in v) or len(set(v)) != len(v)
                        or any(not (0 <= x < CT['nb']) for x in v) or len(v) not in CT['d2k']): bad += 1; continue
                rtu_k[i] = len(v)
            elif s_ != '[]': bad += 1
        V.add('pre_rtu_lost', bad)
    # --- olay tipi (K6): op_id birlesimde bulunmali, event_type kumede, n1 <=> topology_id != base (tum kayitlar)
    ops = F['op_id'].astype(str); ev = []; miss = 0
    for o in ops.tolist():
        e = CT['events'].get(o)
        if e is None: miss += 1; ev.append('')
        else: ev.append(e)
    V.add('pre_points', miss)
    ev = np.array(ev, dtype='<U8') if n else np.array([], '<U8')
    V.add('pre_event', int((~np.isin(ev, EVENTS) & (ev != '')).sum()) + int(((ev == 'n1') != (topo_id != 'base'))[ev != ''].sum()))
    out = dict(record_id=rid, stage=np.full(n, TAG[st]), split=F['split'].astype(str), group_id=np.asarray(F['group_id']).astype(np.int64),
               band=np.full(n, CT['bands'][g], np.int64), topo=topo, topology_id=topo_id, family=fam, mag_bin=mag, dos_p=dos_p, rtu_k=rtu_k, event=ev, bus_label_defined=(fam != 'C1'))
    return {k: v[sel] for k, v in out.items()}


# ---------------------------------------------------------------- sayimlar (kart §5b)
def cell_counts(T):
    """T: sutun sozlugu (tum satirlar). Doner (tablo1: {(split, stage, band, topo, family, mag, dos_p|None, rtu, event): n}, tablo2: {(split, topology_id, family): n})."""
    c1 = Counter(); c2 = Counter()
    for sp, stg, bd, tp, fm, mg, dp, rk, ev, tid in zip(T['split'].tolist(), T['stage'].tolist(), T['band'].tolist(), T['topo'].tolist(), T['family'].tolist(), T['mag_bin'].tolist(),
                                                       T['dos_p'].tolist(), T['rtu_k'].tolist(), T['event'].tolist(), T['topology_id'].tolist()):
        c1[(sp, stg, int(bd), tp, fm, int(mg), None if (dp is None or dp != dp) else float(dp), int(rk), ev)] += 1
        c2[(sp, tid, fm)] += 1
    return c1, c2


ALIAS = dict(split='split', stage='stage', band='band', k1='band', topo='topo', k2='topo', topology='topo', family='family', k3='family', attack_family='family', mag_bin='mag_bin', k4='mag_bin',
             k1_band='band', k2_topo='topo', k3_family='family', k4_mag_bin='mag_bin', k5_dos_p='dos_p', k5_rtu_k='rtu_k', k6_event='event',
             dos_p='dos_p', k5_d1='dos_p', dos_rate='dos_p', rtu_k='rtu_k', k5_d2='rtu_k', event='event', k6='event', event_type='event', topology_id='topology_id', n='n', count='n', n_records='n', cnt='n', sayi='n')
CELL_KEYS = set(ALIAS)


def expand_tables(o):
    """{"columns": [...], "rows": [[...], ...]} bicimini satir sozluklerinin listesine acar (uretici bicimi; sutun adlari ALIAS ile eslenir). Diger dugumler aynen kopyalanir."""
    if isinstance(o, dict):
        if isinstance(o.get('columns'), list) and isinstance(o.get('rows'), list) and all(isinstance(c, str) for c in o['columns']) and all(isinstance(r, list) and len(r) == len(o['columns']) for r in o['rows']):
            return [dict(zip(o['columns'], r)) for r in o['rows']]
        return {k: expand_tables(v) for k, v in o.items()}
    if isinstance(o, list): return [expand_tables(x) for x in o]
    return o


def _bits(v): return struct.pack('<d', float(v)).hex()


def norm_row(r):
    o = {}
    for k, v in r.items():
        c = ALIAS.get(norm_tok(k))
        if c: o[c] = v
    return o


def _nan(v): return v is None or (isinstance(v, float) and v != v) or (isinstance(v, str) and v.strip().lower() in ('nan', 'none', 'null', ''))


def row_key1(o):
    try:
        stg = str(o['stage']).lower(); stg = {'a': 'sa', 'b': 'sb'}.get(stg, stg)
        dp = o.get('dos_p'); dp = None if _nan(dp) else float(dp)
        return (str(o['split']), stg, int(o['band']), str(o['topo']), str(o['family']), int(o.get('mag_bin', -1)), dp, int(o.get('rtu_k', -1)), str(o['event']))
    except (KeyError, ValueError, TypeError): return None


def row_key2(o):
    try: return (str(o['split']), str(o['topology_id']), str(o['family']))
    except KeyError: return None


def tok_norm(v):
    if v is None or (isinstance(v, float) and v != v): return 'nan'
    if isinstance(v, (int, np.integer)) and not isinstance(v, bool): return str(int(v))
    if isinstance(v, (float, np.floating)): return repr(float(v))
    s = str(v).strip().lower()
    try:
        f = float(s)
        if f == int(f) and 'nan' not in s and 'inf' not in s: return str(int(f)) if '.' not in s and 'e' not in s else repr(f)
        return repr(f)
    except (ValueError, OverflowError): return {'none': 'nan', 'null': 'nan', '': 'nan', 'a': 'sa', 'b': 'sb'}.get(s, s)


def find_tables(REP):
    """report.json icinde sayim tablolarini bulur. Doner (liste1: [Counter], liste2: [Counter]) (her aday bir Counter)."""
    t1, t2 = [], []
    REP = expand_tables(REP)
    def rec(o):
        if isinstance(o, dict):
            if o and len(o) > 3 and all(isinstance(v, int) and not isinstance(v, bool) for v in o.values()) and all(isinstance(k, str) and re.search(r'[|/,;]', k) for k in o):
                parts = {k: [tok_norm(x) for x in re.split(r'[|/,;]', k)] for k in o}
                ln = {len(v) for v in parts.values()}
                if ln == {9}: t1.append(('B', Counter({tuple(sorted(parts[k])): v for k, v in o.items()})))
                elif ln == {3}: t2.append(('B', Counter({tuple(sorted(parts[k])): v for k, v in o.items()})))
            for v in o.values(): rec(v)
        elif isinstance(o, list):
            if o and all(isinstance(x, dict) for x in o):
                rows = [norm_row(x) for x in o]
                if all('n' in r for r in rows):
                    if all(row_key1(r) is not None for r in rows): t1.append(('A', rows))
                    elif all(row_key2(r) is not None for r in rows) and not any('band' in r for r in rows): t2.append(('A', rows))
            for x in o: rec(x)
    rec(REP)
    return t1, t2


def compare_table(cands, mine, which):
    """cands: find_tables aday listesi; mine: Counter. Doner (ok, bulundu, mesaj, ayrinti)."""
    if not cands: return False, False, 'tablo raporda bulunamadi', {}
    best = None
    for kind, c in cands:
        if kind == 'A':
            keyf = row_key1 if which == 1 else row_key2; got = Counter(); dup = 0
            for r in c:
                k = keyf(r)
                if k in got: dup += 1
                got[k] += int(r['n']) if float(r['n']) == int(r['n']) else -10 ** 12
            ref = Counter({k[:6] + (None if k[6] is None else _bits(k[6]),) + k[7:] if which == 1 else k: v for k, v in mine.items()})
            if which == 1: got = Counter({(k[:6] + (None if k[6] is None else _bits(k[6]),) + k[7:]) if k is not None else k: v for k, v in got.items()})
        else:
            got = c; dup = 0
            ref = Counter({tuple(sorted(tok_norm(x) for x in k)): v for k, v in mine.items()})
        zero = sum(1 for v in got.values() if v == 0)
        keys = set(got) | set(ref); diff = [k for k in keys if got.get(k, 0) != ref.get(k, 0)]
        det = dict(n_cells_mine=len(ref), n_cells_report=len(got), n_cells_different=len(diff), duplicate_rows=dup, zero_cells_written=zero)
        if kind == 'A':
            bys = Counter(k[0] for k in diff if k is not None); det['different_by_split'] = dict(bys)
        if not diff and not dup and not zero: return True, True, 'esit', det
        if best is None or len(diff) < best[1]['n_cells_different']: best = (False, det)
    return False, True, 'sayimlar farkli ya da yinelenen/sifir hucre var', best[1]


# ---------------------------------------------------------------- rapor ayristirma
def find_cuts(REP):
    """q1/q2 dugumleri: {q1, q2 [, n]} sozlugu ya da 2 elemanli cuts listesi. Doner [(q1, q2, n)]."""
    out = []; CUTLIST = ('cuts', 'cut_points', 'cutpoints', 'kesim_noktalari', 'tersiller', 'terciles', 'tertiles', 'thresholds')
    def pick(nk, base):
        for k in (base + '_hex', base, base + '_float_hex', base + 'hex'):
            if k in nk: return nk[k]
        return None
    def rec(o):
        if isinstance(o, dict):
            nk = {norm_tok(k): v for k, v in o.items()}
            q1, q2 = pick(nk, 'q1'), pick(nk, 'q2')
            n = next((nk[k] for k in ('n', 'n_pool', 'n_source', 'pool_n', 'n_train', 'count') if k in nk and isinstance(nk[k], int) and not isinstance(nk[k], bool)), None)
            if q1 is not None and q2 is not None: out.append((q1, q2, n))
            else:
                for k in CUTLIST:
                    if k in nk and isinstance(nk[k], list) and len(nk[k]) == 2: out.append((nk[k][0], nk[k][1], n))
            for v in o.values(): rec(v)
        elif isinstance(o, list):
            for x in o: rec(x)
    rec(REP); return out


def cut_equal(v, mine):
    """v: raporda yazili (hex dizesi ya da sayi); mine: float. float.hex dizesi birebir ya da float ikili esitligi."""
    if isinstance(v, str):
        try: return v.strip() == mine.hex() and float.fromhex(v.strip()) == mine
        except ValueError: return False
    if isinstance(v, (int, float)) and not isinstance(v, bool): return struct.pack('<d', float(v)) == struct.pack('<d', mine)
    return False


def find_key_values(o, pred, acc=None):
    acc = [] if acc is None else acc
    if isinstance(o, dict):
        for k, v in o.items():
            if pred(norm_tok(k)) and isinstance(v, (str, int, float)) and not isinstance(v, bool): acc.append(v)
            find_key_values(v, pred, acc)
    elif isinstance(o, list):
        for x in o: find_key_values(x, pred, acc)
    return acc


def all_hex_values(o, acc=None):
    acc = set() if acc is None else acc
    if isinstance(o, dict):
        for v in o.values(): all_hex_values(v, acc)
    elif isinstance(o, list):
        for v in o: all_hex_values(v, acc)
    elif isinstance(o, str) and HEX64.fullmatch(o): acc.add(o)
    return acc


HYG_TOK = ('hist', 'quantile', 'percentile', 'mean', 'std', 'median', 'min', 'max', 'q1', 'q2', 'cut', 'magnitude', 'edges', 'tercile', 'tertile', 'dist')
def report_hygiene(REP):
    """test/cal dugumlerinde sayim disi deger var mi (kart §6). Doner (ihlal sayisi, ornek yollar)."""
    bad = []
    def rec(o, path, restr):
        if isinstance(o, dict):
            sp = next((v for k, v in o.items() if norm_tok(k) == 'split' and isinstance(v, str)), None)
            for k, v in o.items():
                nk = norm_tok(k); r = restr or (sp in RESTRICTED) or (nk in RESTRICTED) or nk.startswith('calib')
                if r and any(h in nk.split('_') or (h in ('hist', 'quantile', 'magnitude', 'percentile', 'median') and h in nk) for h in HYG_TOK): bad.append('.'.join(path + (nk,)) + ' (dagilim anahtari)')
                rec(v, path + (nk,), r)
        elif isinstance(o, list):
            if restr and len(o) >= 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in o): bad.append('.'.join(path) + ' (sayi listesi)')
            for i, x in enumerate(o): rec(x, path + (f'i{i}',), restr)
        elif restr and isinstance(o, float) and not o.is_integer() and not (path and path[-1] in ('dos_p', 'k5_d1', 'dos_rate', 'k5_dos_p')) and o == o: bad.append('.'.join(path) + ' (tamsayi olmayan sayi)')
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


def load_points(path):
    """Tum dosya ayristirilir; her ogeden yalniz op_id ve event_type tutulur (kart §2 K6; durum alanlari hic tutulmaz)."""
    def hook(d):
        if 'op_id' in d: return {'op_id': d['op_id'], 'event_type': d.get('event_type')}
        return d
    with open(path, encoding='utf-8') as f: o = json.load(f, object_hook=hook)
    pts = o['points'] if isinstance(o, dict) else o
    return [(p['op_id'], p['event_type']) for p in pts]


# ---------------------------------------------------------------- denetim
def run_audit(run_dir, system, groups=None, proj=PROJ, overwrite=False):
    run_dir = os.path.abspath(run_dir); proj = os.path.abspath(proj); S = SYS[system]
    out_audit, out_log = os.path.join(run_dir, 'audit.json'), os.path.join(run_dir, 'audit_access_log.jsonl')
    if not overwrite and (os.path.exists(out_audit) or os.path.exists(out_log)):
        raise FileExistsError(f'{out_audit} ya da {out_log} var; --overwrite olmadan uzerine yazilmaz')
    LOG = AccessLog(hashlib.sha256((str(time.time()) + run_dir).encode()).hexdigest()[:8])
    R = dict(tool=VERSION, system=system, run_dir=os.path.basename(run_dir), t=time.strftime('%Y-%m-%d %H:%M:%S'), checks={}, warnings=[], format_assumptions=ASSUMPTIONS,
             groups_spec='all' if groups is None else sorted(groups), delivery_verdict=groups is None, card_sha256_expected=CARD_SHA)
    R['code_sha256'] = sha_file(os.path.abspath(__file__))
    CH = R['checks']
    def check(name, ok, **kw): CH[name] = dict(pass_=bool(ok), **kw)
    def warn(m): R['warnings'].append(m)
    P = lambda *a: os.path.join(run_dir, *a)
    rel = lambda p: os.path.relpath(p, proj).replace(os.sep, '/') if os.path.abspath(p).startswith(proj) else os.path.abspath(p)
    pj = lambda r: os.path.join(proj, r)

    # ---- kart
    card_p = pj(CARD_REL)
    try: card_sha = sha_file(card_p); LOG.log(card_p, 'lock', rel=CARD_REL)
    except Exception as ex: check('card', False, why=repr(ex)); return finish(R, CH, LOG, out_audit, out_log)
    check('card', card_sha == CARD_SHA, sha256=card_sha, expected=CARD_SHA)

    # ---- kilit zinciri: G -> Sa/Sb; kok; Z1c
    lock_bad = []
    try:
        gp = pj(S['G']); GL = jload(gp); LOG.log(gp, 'lock', rel=S['G'])
        sa_p, sb_p = pj(GL['sa_lock']), pj(GL['sb_lock'])
        for p_, key in ((sa_p, 'sa_lock_sha'), (sb_p, 'sb_lock_sha')):
            LOG.log(p_, 'lock', rel=rel(p_))
            if sha_file(p_) != GL.get(key): lock_bad.append(f'{os.path.basename(p_)} SHA\'si G kilidindeki {key} ile uyusmuyor')
        rp = pj(S['root']); LOG.log(rp, 'lock', rel=S['root']); RL = jload(rp)
        if sha_file(rp) != GL.get('root_lock_sha'): lock_bad.append('kok kilit SHA\'si G kilidindeki root_lock_sha ile uyusmuyor')
        zp = pj(S['Z1c']); LOG.log(zp, 'lock', rel=S['Z1c']); ZL = jload(zp)
        for rel_l, h in ZL['lock_files'].items():
            if not os.path.isfile(pj(rel_l)) or sha_file(pj(rel_l)) != h: lock_bad.append(f'Z1c kilidindeki lock_files SHA\'si diskle uyusmuyor: {rel_l}')
        SAL, SBL = jload(sa_p), jload(sb_p)
        sa_dir, sb_dir, gr_dir, z_dir = pj(SAL['run_dir']), pj(SBL['run_dir']), pj(GL['graph_dir']), pj(ZL['dir'])
        LSA, LSB, LGR, LZ = SAL['static_a_files'], SBL['static_b_files'], GL['graph_files'], ZL['files']
        lock_paths = {'root': rp, 'G': gp, 'Sa': sa_p, 'Sb': sb_p, 'Z1c': zp}
    except Exception as ex:
        check('locks', False, why=f'kilit zinciri okunamadi: {ex!r}'); return finish(R, CH, LOG, out_audit, out_log)
    SRCDIR = dict(a=sa_dir, b=sb_dir); LOCKMAP = dict(a=LSA, b=LSB)

    # ---- constants.json (S-b klasorunden; SHA Sb kilidinde) ve S-a ile esitlik
    try:
        Cb_p = os.path.join(sb_dir, 'constants.json'); Cb = jload(Cb_p); LOG.log(Cb_p, 'structural-check', rel=rel(Cb_p))
        if LSB.get('constants.json') != sha_file(Cb_p): lock_bad.append('constants.json SHA\'si Sb kilidiyle uyusmuyor')
        splits = {int(k): str(v) for k, v in Cb['group_splits'].items()}; bands = {int(k): int(v) for k, v in Cb['group_band'].items()}
        NB = int(Cb['NB']); line_set = set(str(x) for x in Cb['LINE_IDX'])
        d2k = tuple(S['d2k']) if S['d2k'] else tuple(int(x) for x in Cb['D2_K'])
        same = True; sa_note = 'S-a constants.json Sa kilidinde listeli degil: karsilastirma atlandi'
        Ca_p = os.path.join(sa_dir, 'constants.json')
        if 'constants.json' in LSA and os.path.isfile(Ca_p):
            Ca = jload(Ca_p); LOG.log(Ca_p, 'structural-check', rel=rel(Ca_p))
            if LSA['constants.json'] != sha_file(Ca_p): lock_bad.append('constants.json SHA\'si Sa kilidiyle uyusmuyor')
            same = (json.dumps(Ca.get('group_splits'), sort_keys=True) == json.dumps(Cb['group_splits'], sort_keys=True) and json.dumps(Ca.get('group_band'), sort_keys=True) == json.dumps(Cb['group_band'], sort_keys=True))
            sa_note = 'S-a ve S-b constants group_splits/group_band esit' if same else 'S-a ve S-b constants farkli'
    except Exception as ex:
        check('constants', False, why=f'constants.json okunamadi: {ex!r}'); return finish(R, CH, LOG, out_audit, out_log)
    gset = sorted(g for g in splits if groups is None or g in groups)
    check('constants', same and NB == S['NB'] and set(bands) == set(splits) and all(b in (0, 1, 2) for b in bands.values()) and set(splits.values()) <= set(SPLITS) and (groups is not None or len(splits) == 120),
          note=sa_note, NB=NB, n_groups=len(splits), d2k=list(d2k), bands_valid=all(b in (0, 1, 2) for b in bands.values()))

    # ---- points.json: yalniz op_id ve event_type
    pts_bad = []; events = {}; n_union = 0; dup_ops = 0; pts_sha = {}; ev_bad = 0
    try:
        for pr in S['points']:
            pth = pj(pr)
            for sp in SPLITS: LOG.log(pth, 'count', split=sp, rel=pr, fields=['op_id', 'event_type'])
            lst = load_points(pth); pts_sha[pr] = sha_file(pth)
            for o, e in lst:
                n_union += 1
                if o in events: dup_ops += 1
                events[o] = e
                if e not in EVENTS: ev_bad += 1
        MS = jload(os.path.join(sa_dir, 'manifest.json')); LOG.log(os.path.join(sa_dir, 'manifest.json'), 'structural-check', rel=rel(os.path.join(sa_dir, 'manifest.json')))
        if LSA.get('manifest.json') != sha_file(os.path.join(sa_dir, 'manifest.json')): pts_bad.append('S-a manifest.json SHA\'si Sa kilidiyle uyusmuyor')
        n_pts_manifest = MS.get('n_points', (MS.get('layout') or {}).get('n_points'))
        for key, pr in (('points_sha_main', S['points'][0]), ('points_sha_ext', S['points'][1])):
            if MS.get(key) != pts_sha[pr]: pts_bad.append(f'{pr} SHA\'si S-a manifest {key} ile uyusmuyor')
            if RL['sha256'].get(pr) != pts_sha[pr]: pts_bad.append(f'{pr} SHA\'si kok kilitle uyusmuyor')
    except Exception as ex:
        pts_bad.append(f'points/manifest okunamadi: {ex!r}'); n_pts_manifest = None
    check('points_binding', not pts_bad, problems=pts_bad[:10], sha256=pts_sha, n_points_manifest=n_pts_manifest)
    union_ok = (dup_ops == 0 and n_union == N_POINTS and n_pts_manifest == N_POINTS and len(events) == N_POINTS)
    CT = dict(splits=splits, bands=bands, nb=NB, line_set=line_set, d2k=d2k, events=events, topo_ok=['base'] + ['n1:' + x for x in sorted(line_set)])

    # ---- kaynak, graf, etiket dosyalari: SHA + yukleme
    V = Tally(); src = {}; gr_rid = {}; lb_rid = {}; src_bad = []; gr_bad = []; lb_bad = []; used = dict(src=[], gr=[], lb=[])
    for st in 'ab':
        for g in gset:
            split = splits[g]; grp = f'{TAG[st]}:g{g}'; V.ctx = (grp, split)
            sp_ = os.path.join(SRCDIR[st], f'records_g{g}.npz'); gp_ = os.path.join(gr_dir, f'graph_records_{TAG[st]}_g{g}.npz'); lp_ = os.path.join(z_dir, f'labels_loc_{TAG[st]}_g{g}.npz')
            if not os.path.isfile(sp_): V.add('pre_source_missing'); continue
            fields = FA if st == 'a' else FB
            LOG.log(sp_, ROLE_FOR[split], split=split, rel=rel(sp_), kind='records', fields=fields); used['src'].append(sp_)
            if LOCKMAP[st].get(os.path.basename(sp_)) != sha_file(sp_) or ZL['source_files'].get(rel(sp_)) != sha_file(sp_): src_bad.append(grp)
            D = np.load(sp_, allow_pickle=False)
            src[(st, g)] = {k: D[k] for k in fields if k in D.files}
            if os.path.isfile(gp_):
                LOG.log(gp_, ROLE_FOR[split], split=split, rel=rel(gp_), kind='graph', fields=['record_id']); used['gr'].append(gp_)
                if LGR.get(os.path.basename(gp_)) != sha_file(gp_) or ZL['graph_record_files'].get(rel(gp_)) != sha_file(gp_): gr_bad.append(grp)
                gr_rid[(st, g)] = np.load(gp_, allow_pickle=False)['record_id']
            else: gr_bad.append(grp + ' (yok)')
            if os.path.isfile(lp_):
                LOG.log(lp_, ROLE_FOR[split], split=split, rel=rel(lp_), kind='labels', fields=['record_id']); used['lb'].append(lp_)
                if LZ.get(os.path.basename(lp_)) != sha_file(lp_): lb_bad.append(grp)
                lb_rid[(st, g)] = np.load(lp_, allow_pickle=False)['record_id']
            else: lb_bad.append(grp + ' (yok)')
    V.ctx = (None, None)
    check('source_files_sha', not src_bad and V.count('pre_source_missing') == 0, n_files=len(used['src']), mismatched=src_bad[:20], note='Sa/Sb kilidi ve Z1c kilidi source_files')
    check('graph_files_sha', not gr_bad, n_files=len(used['gr']), mismatched=gr_bad[:20], note='G kilidi graph_files ve Z1c kilidi graph_record_files')
    check('labels_loc_sha', not lb_bad, n_files=len(used['lb']), mismatched=lb_bad[:20], note='Z1c kilidi files')

    # ---- K4 kesim noktalari: yalniz egitim S-b (stat)
    pool = []
    for g in gset:
        if splits[g] != 'train' or ('b', g) not in src: continue
        Fb = src[('b', g)]
        if any(k not in Fb for k in FB): continue
        fam = Fb['attack_family'].astype(str); tm = np.asarray(Fb['target_magnitude'], np.float64)
        pool.append(tm[np.isin(fam, K4_FAMS) & np.isfinite(tm)])
    pool = np.concatenate(pool) if pool else np.array([], np.float64)
    cn, q1, q2 = compute_cuts(pool)
    del pool
    check('cuts_defined', cn > 0 and q1 is not None and q1 <= q2, n=cn, q1_hex=None if q1 is None else q1.hex(), q2_hex=None if q2 is None else q2.hex(), numpy=np.__version__,
          note='yalniz egitim bolmesi; kart §3')
    cuts = (q1, q2) if cn > 0 else None

    # ---- tablo: kaynaktan yeniden insa
    parts = {c: [] for c in COLUMNS}; ROWS = defaultdict(int); slices = []
    for st in 'ab':
        for g in gset:
            if (st, g) not in src: continue
            V.ctx = (f'{TAG[st]}:g{g}', splits[g])
            Dg = derive_group(st, src[(st, g)], g, splits[g], CT, V, cuts)
            if Dg is None: continue
            n = len(Dg['record_id']); ROWS[(splits[g], st)] += n
            for c in COLUMNS: parts[c].append(Dg[c])
            slices.append((st, g, n))
    V.ctx = (None, None)
    MY = {c: (np.concatenate(parts[c]) if parts[c] else np.array([], dtype=DTYPE[c][1] or '<U1')) for c in COLUMNS}
    N = len(MY['record_id'])
    V.add('pre_record_id', N - len(set(MY['record_id'].tolist())))
    vk = lambda name, keys, **kw: check(name, all(V.count(k) == 0 for k in keys), counts={k: V.count(k) for k in keys if V.count(k)}, groups=sorted({x for k in keys for x in V.groups(k)})[:25], **kw)
    vk('pre_source_fields', ['pre_source_fields', 'pre_source_missing'])
    vk('pre_split_group', ['pre_split_group'], note='kayit split/group_id = constants group_splits / dosya grubu')
    vk('pre_record_id', ['pre_record_id'], note='onek a:/b:, grup eki, tekillik')
    vk('pre_family', ['pre_family'], note='S-a clean; S-b dokuz aile')
    vk('pre_target_magnitude', ['pre_target_magnitude'], note='K4 ailelerinde sonlu ve > 0; C1/D1/D2 NaN (satir kumesi)')
    vk('pre_dos_rate', ['pre_dos_rate'], note='D1 {0.05,0.10,0.20,0.30} tam esitlik; D3 0.10; digerleri NaN')
    vk('pre_rtu_lost', ['pre_rtu_lost'], note='D2 yinelenmesiz tam sayi listesi, {0..NB-1}, uzunluk d2k; digerleri [] ')
    vk('pre_topology_id', ['pre_topology_id'], note='base ya da n1:+LINE_IDX')
    check('pre_points', V.count('pre_points') == 0 and union_ok, missing_op_ids=V.count('pre_points'), union_size=len(events), union_entries=n_union, duplicate_op_ids=dup_ops, manifest_n_points=n_pts_manifest,
          expected=N_POINTS, note='her kaydin op_id\'si iki points dosyasinin birlesiminde tam bir kez; birlesimde yineleme yok; 3600 oge')
    check('pre_event', V.count('pre_event') == 0 and ev_bad == 0, violations=V.count('pre_event'), bad_event_values=ev_bad, note='event_type kume uyeligi ve n1 <=> topology_id != base')
    tot = {s: sum(ROWS[(sp, s)] for sp in SPLITS) for s in 'ab'}
    if groups is None: check('pre_row_totals', tot == EXPECTED_ROWS[system], rows=tot, expected=EXPECTED_ROWS[system])
    else: check('pre_row_totals', True, skipped=True, rows=tot, note='grup alt kumesi: toplam beklentisi atlandi')

    # ---- siralama: graf ve Z1c etiket record_id sirasi
    def order_check(name, RIDS, what):
        bad = []
        off = 0
        for st, g, n in slices:
            mine_rid = MY['record_id'][off:off + n]; off += n
            r = RIDS.get((st, g))
            if r is None or r.shape != mine_rid.shape or not np.array_equal(r.astype(str), mine_rid): bad.append(f'{TAG[st]}:g{g}')
        check(name, not bad and len(slices) > 0, n_files=len(slices), mismatched=bad[:25], note=what)
    order_check('order_vs_graph', gr_rid, 'kaynaktan insa edilen satir sirasi = graph_records_<sa|sb>_g<N>.npz record_id sirasi')
    order_check('order_vs_labels_loc', lb_rid, 'kaynaktan insa edilen satir sirasi = Z1c labels_loc_<sa|sb>_g<N>.npz record_id sirasi')

    # ---- uretici dosyalari
    files = {n_: P(n_) for n_ in ('strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl')}
    miss_f = [n_ for n_, p_ in files.items() if not os.path.isfile(p_)]
    check('producer_files', not miss_f, missing=miss_f)
    PT = None; layout_bad = []; key_bad = []
    if os.path.isfile(files['strata_ids.npz']):
        LOG.log(files['strata_ids.npz'], 'audit-read', rel=rel(files['strata_ids.npz']))
        try:
            Z = np.load(files['strata_ids.npz'], allow_pickle=False); keys = set(Z.files)
            if keys != set(COLUMNS): key_bad.append(f'eksik: {sorted(set(COLUMNS) - keys)}; fazla: {sorted(keys - set(COLUMNS))}')
            PT = {}
            for c in COLUMNS:
                if c not in keys: continue
                a = Z[c]; kind, exact = DTYPE[c]
                if a.ndim != 1: layout_bad.append(f'{c}: ndim {a.ndim}'); continue
                if kind == 'U' and a.dtype.kind != 'U': layout_bad.append(f'{c}: dtype {a.dtype} (beklenen <U)'); continue
                if exact and a.dtype != np.dtype(exact): layout_bad.append(f'{c}: dtype {a.dtype} (beklenen {exact})'); continue
                PT[c] = a
            if PT:
                ln = {len(a) for a in PT.values()}
                if len(ln) > 1: layout_bad.append(f'sutun uzunluklari farkli: {sorted(ln)}')
        except Exception as ex: layout_bad.append(f'strata_ids.npz okunamadi: {ex!r}'); PT = None
    check('layout_keys', not key_bad and PT is not None, problems=key_bad)
    check('layout_dtypes_shapes', not layout_bad and PT is not None and len(PT) == len(COLUMNS), problems=layout_bad[:15], n_expected_rows=N)
    mine_c1, mine_c2 = cell_counts(MY)
    aligned = False; row_set_ok = False
    if PT is not None and 'record_id' in PT:
        pr = PT['record_id']
        if pr.shape != MY['record_id'].shape or sorted(pr.astype(str).tolist()) != sorted(MY['record_id'].tolist()): check('row_set', False, producer_rows=int(pr.shape[0]), expected_rows=N); check('row_order', False, note='satir kumesi farkli: siralama dogrulanamadi')
        else:
            row_set_ok = True; check('row_set', True, rows=N)
            aligned = bool(np.array_equal(pr.astype(str), MY['record_id']))
            check('row_order', aligned, note='once sa sonra sb, group_id artan, kaynak sirasi')
    else: check('row_set', False, note='record_id sutunu yok'); check('row_order', False, note='record_id sutunu yok')
    for c in COLUMNS:
        a = None if PT is None else PT.get(c)
        if a is None or a.shape != MY[c].shape: check('col_' + c, False, note='sutun yok/bicim hatali: dogrulanamadi'); continue
        b = MY[c]
        if c == 'dos_p': neq = (a.view(np.int64) != b.view(np.int64)) & ~(np.isnan(a) & np.isnan(b))
        else: neq = a != b
        per = {sp: int(neq[MY['split'] == sp].sum()) for sp in SPLITS}; tot_n = int(neq.sum())
        ex = {}
        if tot_n and c != 'record_id':
            tr = np.where(neq & (MY['split'] != 'test') & (MY['split'] != 'cal'))[0][:3]; ex = {'train_val_ornek_record_id': [str(MY['record_id'][i]) for i in tr]}
        check('col_' + c, tot_n == 0, n_rows=N, n_mismatch_by_split=per, **ex)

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
    cands = find_cuts(REPx); cut_msgs = []; cut_ok = False
    for rq1, rq2, rn in cands:
        e1, e2 = (q1 is not None and cut_equal(rq1, q1)), (q2 is not None and cut_equal(rq2, q2)); en = (rn == cn)
        cut_msgs.append(dict(q1_equal=bool(e1), q2_equal=bool(e2), n_equal=bool(en), report_n=rn))
        if e1 and e2 and en: cut_ok = True
    check('report_cuts', rep_ok and cut_ok, n_nodes_found=len(cands), nodes=cut_msgs[:4], mine=dict(n=cn, q1_hex=None if q1 is None else q1.hex(), q2_hex=None if q2 is None else q2.hex()),
          note='n, q1, q2 float.hex bit esitligi (kart §3)')
    npv = find_key_values(REPx, lambda k: 'numpy' in k)
    if npv and all(str(v) != np.__version__ for v in npv): warn(f'rapordaki numpy surumu {npv[:2]} bu denetcinin numpy {np.__version__} surumunden farkli (bit esitligi sonucu yukarida)')
    check('report_numpy', rep_ok and bool(npv), report_values=[str(v) for v in npv[:2]], auditor_numpy=np.__version__)
    need_hex = {'points_main': pts_sha.get(S['points'][0]), 'points_ext': pts_sha.get(S['points'][1]), 'Sa_lock': sha_file(lock_paths['Sa']), 'Sb_lock': sha_file(lock_paths['Sb']), 'G_lock': sha_file(lock_paths['G'])}
    miss_h = sorted(k for k, v in need_hex.items() if v is None or v not in hexes)
    n_src_in_rep = sum(1 for p_ in used['src'] if sha_file(p_) in hexes)
    check('report_source_shas', rep_ok and not miss_h, missing=miss_h, n_source_record_shas_in_report=n_src_in_rep, n_source_files=len(used['src']), note='kilitlerle eslesen kaynak SHA\'lari (points ana/ek, Sa/Sb/G kilitleri)')
    t1, t2 = find_tables(REPx)
    ok1, f1, m1, d1 = compare_table(t1, mine_c1, 1); ok2, f2, m2, d2 = compare_table(t2, mine_c2, 2)
    check('report_counts_5b', rep_ok and ok1, found=f1, message=m1, detail=d1, n_cells_mine=len(mine_c1), note='her bolme x asama icin (K1, topo, K3, K4, K5, K6) sifir olmayan hucre sayimlari')
    check('report_counts_l3', rep_ok and ok2, found=f2, message=m2, detail=d2, n_cells_mine=len(mine_c2), note='topology_id x K3 x bolme')
    nh, hx = report_hygiene(REPx); check('report_hygiene', rep_ok and nh == 0, n_violations=nh, examples=hx)

    # ---- manifest
    mf_bad = []; mf_cover = dict(outputs=0, locks=0, sources=0, graph=0, labels=0, points=0, card=0); code_pairs = []
    if not os.path.isfile(files['manifest.json']): mf_bad.append('manifest.json yok')
    else:
        LOG.log(files['manifest.json'], 'audit-read', rel=rel(files['manifest.json']))
        try:
            MF = jload(files['manifest.json']); pairs = []; hexset = set(); walk_manifest(MF, pairs, hexset); listed = {}
            for pth, h in pairs:
                bn = os.path.basename(str(pth).replace('\\', '/')); pp = str(pth).replace('\\', '/'); disk = None
                if bn.endswith('.py'): code_pairs.append(pp); continue
                m_rec = re.fullmatch(r'records_g(\d+)\.npz', bn)
                if m_rec:
                    d_ = os.path.basename(os.path.dirname(pp)); stg = 'a' if d_ == os.path.basename(sa_dir) else ('b' if d_ == os.path.basename(sb_dir) else None)
                    disk = os.path.join(SRCDIR[stg], bn) if stg else None
                elif re.fullmatch(r'graph_records_.*\.npz', bn): disk = os.path.join(gr_dir, bn)
                elif re.fullmatch(r'labels_loc_.*\.npz', bn): disk = os.path.join(z_dir, bn)
                else: disk = next((c_ for c_ in (pj(pp), P(bn)) if os.path.isfile(c_)), None)
                if disk is None or not os.path.isfile(disk): mf_bad.append(f'manifestte listelenen dosya diskte yok/cozulemedi: {pth}'); continue
                if sha_file(disk) != h: mf_bad.append(f'manifest SHA diskle uyusmuyor: {pth}')
                listed.setdefault(bn, h)
            for fn in ('strata_ids.npz', 'report.json', 'access_log.jsonl'):
                if fn not in listed: mf_bad.append(f'cikti dosyasi manifestte yok: {fn}')
                else: mf_cover['outputs'] += 1
            for nm_, p_ in lock_paths.items():
                if sha_file(p_) in hexset: mf_cover['locks'] += 1
                elif nm_ == 'Z1c': warn("Z1c kilidinin SHA'si manifestte yok (etiket SHA'lari ayri denetlenir)")
                else: mf_bad.append(f'{nm_} kilidinin SHA\'si manifestte yok')
            for key, ps in (('sources', used['src']), ('graph', used['gr']), ('labels', used['lb'])):
                nmiss = 0
                for p_ in ps:
                    if sha_file(p_) in hexset: mf_cover[key] += 1
                    elif key == 'labels': nmiss += 1
                    else: mf_bad.append(f'{key} SHA manifestte yok: {os.path.basename(p_)}')
                if nmiss: warn(f"{nmiss} Z1c etiket dosyasi SHA'si uretici manifestinde yok (uretici etiket dosyalarini okumaz; labels_loc_sha ve order_vs_labels_loc kontrolleri bagimsiz dogrular)")
            for pr_, h in pts_sha.items():
                if h in hexset: mf_cover['points'] += 1
                else: mf_bad.append(f'points SHA manifestte yok: {pr_}')
            if card_sha in hexset: mf_cover['card'] = 1
            else: mf_bad.append('kart SHA\'si manifestte yok')
        except Exception as ex: mf_bad.append(f'manifest.json cozulemedi: {ex!r}')
    check('manifest', not mf_bad, problems=mf_bad[:25], n_problems=len(mf_bad), covered=mf_cover, code_entries_not_verified=code_pairs[:4],
          note='kod (.py) SHA\'lari bu denetcide diskten dogrulanmaz (uretici kodu acilmaz); kilit yazicisi dogrular')

    # ---- uretici erisim gunlugu
    al_bad = []; al_n = 0; seen_src = set(); seen_gr = set(); seen_pts = defaultdict(set); stat_b = set()
    allowed_src = {'a': set(FA), 'b': set(FB)}
    if not os.path.isfile(files['access_log.jsonl']): al_bad.append('access_log.jsonl yok')
    else:
        LOG.log(files['access_log.jsonl'], 'audit-read', rel=rel(files['access_log.jsonl']))
        with open(files['access_log.jsonl'], encoding='utf-8') as f:
            for ln, line in enumerate(f, 1):
                if not line.strip(): continue
                try: e = json.loads(line)
                except Exception: al_bad.append(f'satir {ln}: JSON degil'); continue
                al_n += 1; pth = str(e.get('path', '')).replace('\\', '/'); bn = os.path.basename(pth); role = e.get('role'); sh = e.get('sha256') or e.get('sha'); flds = e.get('keys', e.get('fields'))
                m_rec = re.fullmatch(r'records_g(\d+)\.npz', bn); m_gr = re.fullmatch(r'graph_records_(sa|sb)_g(\d+)\.npz', bn); m_lb = re.fullmatch(r'labels_loc_(sa|sb)_g(\d+)\.npz', bn)
                spl = e.get('split')
                if m_rec:
                    g = int(m_rec.group(1)); d_ = os.path.basename(os.path.dirname(pth)); stg = 'a' if d_ == os.path.basename(sa_dir) else ('b' if d_ == os.path.basename(sb_dir) else None)
                    spl = spl or splits.get(g)
                    if stg is None: al_bad.append(f'satir {ln}: kaynak asamasi cozulemedi {pth}'); continue
                    seen_src.add((stg, g))
                    if spl in ('val', 'cal', 'test') and role != 'structural-check': al_bad.append(f'satir {ln}: {spl} kaynak dosyasi {role} rolu ile acilmis (yalniz structural-check): {bn}')
                    if spl == 'train':
                        if role not in ('stat', 'structural-check'): al_bad.append(f'satir {ln}: egitim kaynak dosyasi {role} rolu ile acilmis: {bn}')
                        if role == 'stat' and stg == 'b': stat_b.add(g)
                    if sh != LOCKMAP[stg].get(bn): al_bad.append(f'satir {ln}: kaynak SHA kilitle uyusmuyor: {bn}')
                    if isinstance(flds, list) and not set(flds) <= allowed_src[stg]: al_bad.append(f'satir {ln}: okuma listesi disi alan: {sorted(set(flds) - allowed_src[stg])}')
                elif m_gr:
                    g = int(m_gr.group(2)); stg = 'a' if m_gr.group(1) == 'sa' else 'b'; seen_gr.add((stg, g))
                    if role != 'structural-check': al_bad.append(f'satir {ln}: graf dosyasi {role} rolu ile acilmis (yalniz structural-check): {bn}')
                    if sh != LGR.get(bn): al_bad.append(f'satir {ln}: graf SHA G kilidiyle uyusmuyor: {bn}')
                    if isinstance(flds, list) and set(flds) != {'record_id'}: al_bad.append(f'satir {ln}: graf dosyasindan record_id disinda alan: {flds}')
                elif m_lb:
                    if role != 'structural-check': al_bad.append(f'satir {ln}: etiket dosyasi {role} rolu ile acilmis: {bn}')
                    if sh != LZ.get(bn): al_bad.append(f'satir {ln}: etiket SHA Z1c kilidiyle uyusmuyor: {bn}')
                elif bn == 'points.json':
                    if role != 'structural-check': al_bad.append(f'satir {ln}: points.json {role} rolu ile acilmis (uretici: structural-check): {pth}')
                    for pr_ in S['points']:
                        if pth.endswith(pr_):
                            if spl: seen_pts[pr_].add(spl)
                            if sh != pts_sha.get(pr_): al_bad.append(f'satir {ln}: points SHA diskle uyusmuyor: {pr_}')
                    if isinstance(flds, list) and not set(flds) <= {'op_id', 'event_type'}: al_bad.append(f'satir {ln}: points.json okuma listesi disi alan: {sorted(set(flds) - {"op_id", "event_type"})}')
                if spl in RESTRICTED and role not in ('structural-check',): al_bad.append(f'satir {ln}: {spl} bolmesi dosyasi {role} rolu ile acilmis: {bn}')
        miss = sorted(f'{TAG[s]}:g{g}' for s in 'ab' for g in gset if (s, g) not in seen_src); missg = sorted(f'{TAG[s]}:g{g}' for s in 'ab' for g in gset if (s, g) not in seen_gr)
        if miss: al_bad.append(f'{len(miss)} kaynak dosyasi gunlukte yok: {miss[:5]}')
        if missg: al_bad.append(f'{len(missg)} graf dosyasi gunlukte yok: {missg[:5]}')
        tr_miss = sorted(g for g in gset if splits[g] == 'train' and g not in stat_b)
        if tr_miss: al_bad.append(f'{len(tr_miss)} egitim S-b dosyasi stat rolu ile gunlukte yok (kart §3/§6): {tr_miss[:5]}')
        for pr_ in S['points']:
            ms = sorted(set(SPLITS) - seen_pts.get(pr_, set()))
            if ms: al_bad.append(f'{pr_}: bolme basina bir satir beklenir; eksik bolmeler {ms}')
    check('producer_access_log', not al_bad, n_entries=al_n, problems=al_bad[:25], n_problems=len(al_bad))
    check('locks', not lock_bad, problems=lock_bad[:10], locks={k: rel(v) for k, v in lock_paths.items()})

    # ---- kendi erisim denetimi
    bad_own = [e for e in LOG.buf if (e.get('split') in RESTRICTED and e['role'] != 'count') or (e.get('split') == 'val' and e['role'] not in ('structural-check', 'count')) or (e.get('split') == 'train' and e['role'] not in ('stat', 'count'))]
    check('own_access', not bad_own, n_entries=len(LOG.buf), roles=dict(ROLE_FOR))

    # ---- audit.json icerigi: sayimlar (test/cal icin yalniz sayim) ve egitim kesim noktalari
    cells = [dict(split=k[0], stage=k[1], band=k[2], topo=k[3], family=k[4], mag_bin=k[5], dos_p=k[6], rtu_k=k[7], event=k[8], n=v) for k, v in sorted(mine_c1.items(), key=lambda kv: str(kv[0]))]
    R['counts_5b'] = cells
    R['counts_l3'] = [dict(split=k[0], topology_id=k[1], family=k[2], n=v) for k, v in sorted(mine_c2.items())]
    R['rows'] = {f'{sp}/{s}': ROWS[(sp, s)] for sp in SPLITS for s in 'ab'}
    R['train_only'] = dict(cuts=dict(n=cn, q1_hex=None if q1 is None else q1.hex(), q2_hex=None if q2 is None else q2.hex(), numpy=np.__version__))
    R['n_rows'] = N
    return finish(R, CH, LOG, out_audit, out_log)


def finish(R, CH, LOG, out_audit, out_log):
    R['pass_'] = bool(CH) and all(c['pass_'] for c in CH.values())
    R['n_checks'] = len(CH); R['failed_checks'] = sorted(k for k, v in CH.items() if not v['pass_'])
    with open(out_audit, 'w', encoding='utf-8') as f: json.dump(R, f, indent=1, ensure_ascii=False, default=str)
    with open(out_log, 'w', encoding='utf-8') as f:
        for e in LOG.buf: f.write(json.dumps(e, ensure_ascii=False) + '\n')
    return R


def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-b katman kimlik tablosu bagimsiz yeniden sayimi')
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
