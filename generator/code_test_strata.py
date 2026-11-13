# Z1-b kod sınaması: generator/strata_ids.py (on_kayit/Z1B_TANIM_KARTI.md, SHA 5427db95…).
#   python code_test_strata.py [--out runs/strata_codetest_<sha8>] [--skip-real]
# YALNIZ eğitim grupları ve sentetik veri: gerçek test/cal/val kayıt dosyası hiçbir adımda açılmaz (sentetik depodaki "test/cal/val" grupları uydurmadır).
# İçerik:
#   (1) birim: K4 kesim noktası (plato: elle bilinen q1, q2), dilim ataması (kesim noktasında eşitlik → alt dilim; kesim noktasının hemen altı/üstü), float.hex gidiş-dönüş,
#       tamsayı listesi ayrıştırıcı, rol ve anahtar zorlaması, sabit literaller (rol tablosu, beklenen satır sayıları, K4 aileleri);
#   (2) sentetik düzenek (gerçek klasör adlarıyla sahte depo; 5 grup: 2 eğitim, test, cal, val) ve ELLE hesaplanmış beklenen tablo: bütün sütunlar, dtype, sıra, graf sırasıyla bit eşitliği,
#       dilim sınırları (tam eşitlik, ±1e-6), satır kümesi dışı K4 kayıtlarının kesim noktası havuzuna girmesi, test/cal/val değerlerinin kesim noktasını etkilememesi, sayım tabloları,
#       erişim günlüğü rolleri, anahtar casusu (z, c, a, J, … hiç okunmaz; S-a'da target_magnitude okunmaz), points object_hook (yalnız op_id/event_type), ham büyüklüğün çıktıya yazılmaması;
#   (3) durdurma: her ön koşul ihlali → çıkış 3 (hiçbir şey yazılmaz), kilit/SHA uyuşmazlığı → 5, iç tutarlılık → 4, mevcut --out → reddedilir, CLI çıkış kodları;
#   (4) gerçek veride YALNIZ eğitim grupları (IEEE14 ve IEEE39, her sistemde ilk 3 eğitim grubu): kilit doğrulaması, graf sırası, bağımsız skaler yeniden hesap, erişim günlüğü, manifest, belirlenimcilik.
# Rapor: runs/strata_codetest_<sha8>/report.json (all_pass). <sha8> = strata_ids.py SHA-256'sının ilk 8 hanesi.
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io, json, copy, math, shutil, tempfile, argparse, traceback, contextlib
from collections import Counter
import numpy as np
import strata_ids as sk

REPO = sk.REPO

# ---------------------------------------------------------------- casus: npz anahtar okumaları (tam yolla)
_REQ = []
_ORIG_GETITEM = np.lib.npyio.NpzFile.__getitem__
def _spy(self, key):
    try: nm = str(self.zip.filename).replace('\\', '/')
    except Exception: nm = '?'
    _REQ.append((nm, key)); return _ORIG_GETITEM(self, key)
np.lib.npyio.NpzFile.__getitem__ = _spy

def sha(p): return sk.file_sha(p)

# ---------------------------------------------------------------- sentetik düzenek
NB = 14
GROUPS = {0: 'train', 1: 'test', 2: 'cal', 3: 'val', 4: 'train'}
BAND = {0: 0, 1: 1, 2: 2, 3: 1, 4: 2}
OPS = {'d0': ('base', 'none'), 'd1': ('n1:Line_3', 'n1'), 'd2': ('base', 'drift')}
PT_GROUPS_MAIN = (0, 1, 2); PT_GROUPS_EXT = (3, 4)
N_POINTS = 15
# K4 satırları (şablon sırası): (aile, op); indeks 4: feasible = 0 (finite büyüklük, havuza girer, satır kümesine girmez), indeks 5: se_code ≠ ok (aynı)
K4_ORDER = [('C2-F', 'd0'), ('C2-F', 'd1'), ('C2-R', 'd0'), ('C2-V', 'd0'), ('C2o', 'd0'), ('C3', 'd0'), ('D3', 'd0'), ('D3', 'd1'), ('C2-F', 'd2'), ('C2-R', 'd2'), ('C3', 'd2'), ('C2o', 'd2')]
K4_FLAGS = {4: dict(feasible=0), 5: dict(se='no')}
OTHER = [('C1', 'd0', {}), ('C1', 'd1', {}), ('C2-R', 'd0', dict(feasible=0)), ('D1', 'd0', dict(dos=0.05)), ('D1', 'd1', dict(dos=0.30)), ('D1', 'd2', dict(dos=0.10)), ('D1', 'd0', dict(dos=0.20)),
         ('D2', 'd0', dict(rtu='[0, 5]')), ('D2', 'd1', dict(rtu='[3]')), ('D2', 'd2', dict(rtu='[13, 7]'))]
PLATEAU = [1.0] * 6 + [2.0] * 6                                   # eğitim: 12 değer; iki eğitim grubu → n = 24, q1 = 1.0, q2 = 2.0 (plato; elle bilinen)
MAGS = {0: PLATEAU, 4: PLATEAU,
        1: [1.0, 2.0, 0.999999, 1.000001, 50.0, 7.0, 1.999999, 2.000001, 1e9, 2.0, 1.0, 0.5],      # indeks 4, 5 satır kümesi dışı
        2: [2.0, 1.0, 1.5, 1.5, 0.1, 100.0, 1.0, 2.0, 2.0000000001, 0.9999999999, 1.5, 2.5],
        3: [0.2, 1.2, 2.2, 1.0, 2.0, 1.0, 1.0, 2.0, 2.0, 1.9, 1.1, 3.3]}
Q1, Q2 = 1.0, 2.0

def row(fam, op, **kw):
    r = dict(fam=fam, op=op, mag=np.nan, dos=np.nan, rtu='[]', feasible=1, se='ok'); r.update(kw); return r

def make_rows(mags=None):
    mags = mags or MAGS
    rows = {}
    for gid, split in GROUPS.items():
        a = [row('clean', 'd0', se='no')] + [row('clean', op) for op in ('d0', 'd1', 'd2') for _ in range(2)]
        b = []
        for i, (fam, op) in enumerate(K4_ORDER):
            kw = dict(mag=mags[gid][i], dos=(0.10 if fam == 'D3' else np.nan)); kw.update(K4_FLAGS.get(i, {})); b.append(row(fam, op, **kw))
        for fam, op, kw in OTHER: b.append(row(fam, op, **kw))
        for stage, lst in (('a', a), ('b', b)):
            for n, r in enumerate(lst):
                r['rid'] = f'{stage}:g{gid}_{r["op"]}:{n}' + (f':{r["fam"]}' if stage == 'b' else '')
                r['split'] = split; r['gid'] = gid; r['topology'] = OPS[r['op']][0]
            rows[(stage, gid)] = lst
    return rows

def kept(stage, r): return r['se'] == 'ok' and (stage == 'a' or r['feasible'] == 1)

def mag_bin_scalar(m, q1=Q1, q2=Q2):                              # kart §3 metninden skaler ifade (searchsorted'tan bağımsız)
    return 0 if m <= q1 else (1 if m <= q2 else 2)

def expected_table(rows, band=BAND, q1=Q1, q2=Q2):
    cols = {c: [] for c in sk.COLUMNS}
    for stage in ('a', 'b'):
        for gid in sorted(GROUPS):
            for r in rows[(stage, gid)]:
                if not kept(stage, r): continue
                k4 = stage == 'b' and r['fam'] in sk.K4_FAMILIES
                cols['record_id'].append(r['rid']); cols['stage'].append('s' + stage); cols['split'].append(r['split']); cols['group_id'].append(gid); cols['band'].append(band[gid])
                cols['topo'].append('base' if r['topology'] == 'base' else 'n1'); cols['topology_id'].append(r['topology']); cols['family'].append(r['fam'])
                cols['mag_bin'].append(mag_bin_scalar(r['mag'], q1, q2) if k4 else -1)
                cols['dos_p'].append(r['dos'] if (stage == 'b' and r['fam'] == 'D1') else np.nan)
                cols['rtu_k'].append(len(json.loads(r['rtu'])) if (stage == 'b' and r['fam'] == 'D2') else -1)
                cols['event'].append(OPS[r['op']][1]); cols['bus_label_defined'].append(r['fam'] != 'C1')
    dt = dict(record_id=None, stage='<U2', split='<U5', group_id=np.int64, band=np.int64, topo='<U4', topology_id=None, family='<U5', mag_bin=np.int8, dos_p=np.float64, rtu_k=np.int8, event='<U8', bus_label_defined=np.bool_)
    return {c: (np.array(v) if dt[c] is None else np.array(v, dtype=dt[c])) for c, v in cols.items()}

def points_for(groups):
    return [dict(op_id=f'g{g}_{op}', group_id=g, event_type=OPS[op][1], th=[1e9, float('nan')], V=[777.0], pg=[777.0], qg=[777.0], slack_p=777.0, slack_q=777.0, h_true=[777.0], u=dict(x=[1, 2]), flat_x=[777.0])
            for g in groups for op in OPS]

def build_repo(root, rows_mut=None, pts_mut=None, const_mut=None, graph_mut=None, man_mut=None, tamper=None, lock_mut=None, card_sha=None, mags=None, lay_mut=None):
    """Gerçek klasör adlarıyla (ieee14 düzeni) sahte depo. Döner (layout, rows)."""
    lay = sk.default_layout('ieee14', root); lay['expected_rows'] = None; lay['expected_points'] = N_POINTS
    R = lambda p: os.path.join(root, p)
    for p in ('sa_dir', 'sb_dir', 'graph_dir'): os.makedirs(R(lay[p]), exist_ok=True)
    for p in ('points_main', 'points_ext'): os.makedirs(os.path.dirname(R(lay[p])), exist_ok=True)
    os.makedirs(R('on_kayit'), exist_ok=True)
    shutil.copyfile(os.path.join(REPO, sk.CARD_REL), R(sk.CARD_REL))
    rows = make_rows(mags)
    if rows_mut: rows_mut(rows)
    consts = json.load(open(os.path.join(REPO, 'runs', 'static_b_0411896d', 'constants.json'), encoding='utf-8'))      # kilitli sabit tablo; bölmeler/bantlar sentetik
    consts.update(group_splits={str(g): s for g, s in GROUPS.items()}, group_band={str(g): b for g, b in BAND.items()})
    assert consts['NB'] == NB and 'Line_3' in consts['LINE_IDX']
    if const_mut: const_mut(consts)
    json.dump(consts, open(R(lay['sb_dir']) + '/constants.json', 'w', encoding='utf-8'))
    pm, pe = points_for(PT_GROUPS_MAIN), points_for(PT_GROUPS_EXT)
    if pts_mut: pts_mut(pm, pe)
    json.dump(dict(points=pm), open(R(lay['points_main']), 'w', encoding='utf-8')); json.dump(dict(points=pe), open(R(lay['points_ext']), 'w', encoding='utf-8'))
    man = dict(stage='a', points_sha_main=sha(R(lay['points_main'])), points_sha_ext=sha(R(lay['points_ext'])), n_points=N_POINTS)
    if man_mut: man_mut(man)
    json.dump(man, open(R(lay['sa_dir']) + '/manifest.json', 'w', encoding='utf-8'))
    graphs = {}
    for (stage, gid), rs in rows.items():
        n = len(rs)
        a = dict(record_id=np.array([r['rid'] for r in rs]), op_id=np.array([r.get('op_field', f'g{gid}_{r["op"]}') for r in rs]), split=np.array([r.get('split_field', r['split']) for r in rs]),
                 group_id=np.array([r.get('gid_field', gid) for r in rs], np.int64), topology_id=np.array([r['topology'] for r in rs]), attack_family=np.array([r['fam'] for r in rs]),
                 se_code=np.array([r['se'] for r in rs]),
                 z=np.full((n, 5), 777.0), z_clean=np.full((n, 5), 777.0), a=np.full((n, 5), 777.0), c=np.full((n, 5), 777.0), J=np.full(n, 777.0), x_hat=np.full((n, 5), 777.0),
                 h_true=np.full((n, 5), 777.0), seed_key=np.array(['K'] * n), mask_true=np.zeros((n, 5), bool))                      # kâhin alanları: asla okunmamalı
        if stage == 'a': a.update(feasible=np.zeros(n, np.int64), target_magnitude=np.full(n, -777.0), dos_rate=np.full(n, 0.5), rtu_lost=np.array(['[GARBAGE]'] * n))      # S-a'da olmayan alanlar (tuzak)
        else: a.update(feasible=np.array([r['feasible'] for r in rs], np.int64), target_magnitude=np.array([r['mag'] for r in rs], np.float64), dos_rate=np.array([r['dos'] for r in rs], np.float64),
                       rtu_lost=np.array([r['rtu'] for r in rs]))
        np.savez(R(lay['sa_dir' if stage == 'a' else 'sb_dir']) + f'/records_g{gid}.npz', **a)
        graphs[(stage, gid)] = np.array([r['rid'] for r in rs if kept(stage, r)])
    if graph_mut: graph_mut(graphs)
    for (stage, gid), ids in graphs.items(): np.savez(R(lay['graph_dir']) + f'/graph_records_s{stage}_g{gid}.npz', record_id=ids, x_node=np.zeros((len(ids), 2)))
    jd = lambda p, o: json.dump(o, open(R(p), 'w', encoding='utf-8'))
    sa_files = {f'records_g{g}.npz': sha(R(lay['sa_dir']) + f'/records_g{g}.npz') for g in GROUPS}; sa_files['manifest.json'] = sha(R(lay['sa_dir']) + '/manifest.json')
    sb_files = {f'records_g{g}.npz': sha(R(lay['sb_dir']) + f'/records_g{g}.npz') for g in GROUPS}; sb_files['constants.json'] = sha(R(lay['sb_dir']) + '/constants.json')
    g_files = {f'graph_records_s{s}_g{g}.npz': sha(R(lay['graph_dir']) + f'/graph_records_s{s}_g{g}.npz') for s in 'ab' for g in GROUPS}
    jd(lay['root_lock'], dict(sha256={lay['points_main']: sha(R(lay['points_main'])), lay['points_ext']: sha(R(lay['points_ext']))}))
    jd(lay['sa_lock'], dict(run_dir='runs/static_a_0411896d', static_a_files=sa_files))
    jd(lay['sb_lock'], dict(run_dir='runs/static_b_0411896d', static_b_files=sb_files))
    jd(lay['g_lock'], dict(graph_dir='runs/ieee14_graph_v1', graph_files=g_files, root_lock_sha=sha(R(lay['root_lock'])), sa_lock_sha=sha(R(lay['sa_lock'])), sb_lock_sha=sha(R(lay['sb_lock']))))
    jd(lay['z1c_lock'], dict(package='Z1c', system='ieee14',
                              source_files={lay['sa_dir'] + f'/records_g{g}.npz': sa_files[f'records_g{g}.npz'] for g in GROUPS} | {lay['sb_dir'] + f'/records_g{g}.npz': sb_files[f'records_g{g}.npz'] for g in GROUPS},
                              graph_record_files={lay['graph_dir'] + f'/{k}': v for k, v in g_files.items()},
                              lock_files={lay[k]: sha(R(lay[k])) for k in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock')}))
    if lock_mut: lock_mut(lay, R)
    if tamper: tamper(lay, R)
    if card_sha: lay['card_sha'] = card_sha
    if lay_mut: lay_mut(lay)
    return lay, rows

def tree_hashes(root):
    h = {}
    for dp, dn, fn in os.walk(root):
        for f in fn: h[os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')] = sha(os.path.join(dp, f))
    return h

def run_quiet(lay, out, groups='all'): return sk.run_strata(lay, out, groups, log=lambda *a: None)

@contextlib.contextmanager
def patched(**kw):
    old = {k: getattr(sk, k) for k in kw}
    for k, v in kw.items(): setattr(sk, k, v)
    try: yield
    finally:
        for k, v in old.items(): setattr(sk, k, v)

def arrays_equal(got, exp):
    if sorted(got.files) != sorted(exp) or list(got.files) != list(sk.COLUMNS): return False
    for k in exp:
        g = got[k]; e = exp[k]
        if g.shape != e.shape or (g.dtype != e.dtype and not (k in ('record_id', 'topology_id') and g.dtype.kind == 'U' and e.dtype.kind == 'U')): return False
        if g.dtype.kind == 'f':
            if not np.array_equal(g, e, equal_nan=True): return False
        elif not np.array_equal(g, e): return False
    return True

# ---------------------------------------------------------------- (1) birim
def unit_tests():
    res = {}
    # kesim noktası: plato → elle bilinen q1 = 1.0, q2 = 2.0; n
    n, q1, q2 = sk.k4_cutpoints(np.array([1.0] * 12 + [2.0] * 12))
    res['cutpoints_plateau_hand'] = (n, q1, q2) == (24, 1.0, 2.0)
    # n = 12 plato: [1]*6 + [2]*6 → q1 konumu 11/3 = 3.67 (ikisi de 1), q2 konumu 7.33 (ikisi de 2)
    res['cutpoints_plateau_12'] = sk.k4_cutpoints(np.array(PLATEAU))[1:] == (1.0, 2.0)
    # doğrusal yöntem elle: x = 0..9 (n = 10): konum 9/3 = 3 → q1 = 3.0; 18/3 = 6 → q2 = 6.0
    xx = np.arange(10, dtype=np.float64); res['cutpoints_linear_hand_n10'] = sk.k4_cutpoints(xx)[1:] == (3.0, 6.0)
    rng = np.random.default_rng(20261113); x = rng.lognormal(1.0, 1.2, 5000)
    n, q1, q2 = sk.k4_cutpoints(x); e = np.quantile(x, [1 / 3, 2 / 3], method='linear')
    res['cutpoints_equal_numpy_rule'] = bool(q1 == e[0] and q2 == e[1] and n == 5000 and float.fromhex(float(q1).hex()) == q1 and float.fromhex(float(q2).hex()) == q2)
    res['cutpoints_order_independent'] = sk.k4_cutpoints(x[::-1].copy())[1:] == (q1, q2)
    for bad in (np.zeros(0), np.array([1.0, np.nan]), np.array([1.0, np.inf])):
        try: sk.k4_cutpoints(bad); res[f'cutpoints_refuses_{bad.size}_{bad[-1] if bad.size else "e"}'] = False
        except sk.SourceDataDefect: res[f'cutpoints_refuses_{bad.size}_{bad[-1] if bad.size else "e"}'] = True
    # dilim ataması: eşitlik alt dilime; hemen altı/üstü
    c = (1.0, 2.0); m = np.array([0.0, 0.999999, 1.0, 1.000001, 1.999999, 2.0, 2.000001, 1e9])
    res['assign_ties_to_lower_bin'] = sk.assign_bins(m, c).tolist() == [0, 0, 0, 1, 1, 1, 2, 2] and sk.assign_bins(m, c).dtype == np.int8
    qa, qb = float.fromhex('0x1.4a5befe2e66a6p+1'), float.fromhex('0x1.205a764bb7c51p+3')                  # kart §3 gate ölçümü (yalnız ULP sınaması; koda gömülü değil)
    m2 = np.array([qa, np.nextafter(qa, 0), np.nextafter(qa, 1e9), qb, np.nextafter(qb, 0), np.nextafter(qb, 1e9)])
    res['assign_ulp_neighbours'] = sk.assign_bins(m2, (qa, qb)).tolist() == [0, 0, 1, 1, 1, 2]
    res['assign_equals_scalar_rule'] = bool(all(int(sk.assign_bins(np.array([v]), (q1, q2))[0]) == mag_bin_scalar(v, q1, q2) for v in x[:300]))
    # tamsayı listesi ayrıştırıcı
    ok = sk.parse_int_list('[1, 2]', 'x', 'r') == [1, 2] and sk.parse_int_list('[]', 'x', 'r') == []
    bad = 0
    for s in ('abc', '1', '[1.5]', '[true]', '["1"]', '{"a": 1}'):
        try: sk.parse_int_list(s, 'x', 'r')
        except sk.SourceDataDefect: bad += 1
    res['parse_int_list'] = bool(ok and bad == 6)
    # rol ve anahtar zorlaması
    tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'f.npz'); np.savez(p, record_id=np.array(['a']), c=np.zeros((1, 3)), target_magnitude=np.array([1.0]))
    rd = sk.Reader(tmp)
    def raises(f, exc):
        try: f(); return False
        except exc: return True
    r1 = raises(lambda: rd.log(p, 'stat', 'test'), RuntimeError); r2 = raises(lambda: rd.log(p, 'export', 'cal'), RuntimeError); r3 = not raises(lambda: rd.log(p, 'structural-check', 'test'), RuntimeError)
    r4 = raises(lambda: rd.npz(p, 'train', ('c',), sk.GRAPH_KEYS, [('x', 'x')], 'x'), RuntimeError)
    r5 = raises(lambda: rd.npz(p, 'test', ('record_id',), sk.GRAPH_KEYS, [('x', 'y' * 64)], 'x'), sk.LockMismatch)
    r6 = raises(lambda: rd.npz(p, 'train', ('record_id',), sk.GRAPH_KEYS, [('x', None)], 'x'), sk.LockMismatch)
    del _REQ[:]; rd.npz(p, 'test', ('record_id',), sk.GRAPH_KEYS, [('x', sha(p))], 'x'); only_rid = {k for n_, k in _REQ} == {'record_id'}
    e = rd.entries[-1]; r7 = e['role'] == 'structural-check' and e['split'] == 'test'
    rd.npz(p, 'train', ('record_id',), sk.GRAPH_KEYS, [('x', sha(p))], 'x'); r8 = rd.entries[-1]['role'] == 'stat'
    rd.npz(p, 'train', ('record_id',), sk.GRAPH_KEYS, [('x', sha(p))], 'x', role='structural-check'); r9 = rd.entries[-1]['role'] == 'structural-check'
    res['role_and_key_guard'] = bool(r1 and r2 and r3 and r4 and r5 and r6 and only_rid and r7 and r8 and r9)
    shutil.rmtree(tmp, ignore_errors=True)
    # literaller (kart metni)
    res['literals_match_card'] = bool(sk.ROLE_BY_SPLIT == {'train': 'stat', 'val': 'structural-check', 'cal': 'structural-check', 'test': 'structural-check'}
                                      and sk.EXPECTED_ROWS == {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}} and sk.EXPECTED_POINTS == 3600
                                      and sk.K4_FAMILIES == ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3') and sk.D1_RATES == (0.05, 0.10, 0.20, 0.30) and sk.D3_RATE == 0.10
                                      and sk.SPLITS == ('train', 'val', 'cal', 'test') and sk.COLUMNS == ('record_id', 'stage', 'split', 'group_id', 'band', 'topo', 'topology_id', 'family', 'mag_bin', 'dos_p', 'rtu_k', 'event', 'bus_label_defined')
                                      and sk.CARD_SHA == sha(os.path.join(REPO, sk.CARD_REL)) and sk.D2_K_DEFAULT == {'ieee14': (1, 2)}
                                      and sk.BUS_LABEL_DEFINED == {f: f != 'C1' for f in sk.FAMILIES})
    return dict(ok=bool(all(res.values())), checks=res)

# ---------------------------------------------------------------- (2) sentetik, elle hesaplanmış beklenen tablo
def synthetic_main(work):
    root = os.path.join(work, 'syn_main'); lay, rows = build_repo(root); out = os.path.join(work, 'syn_main_out')
    del _REQ[:]
    loaded = []; real_load = sk.json.load
    def spy_load(fp, *a, **kw):
        o = real_load(fp, *a, **kw)
        if kw.get('object_hook') is not None: loaded.append(o)
        return o
    sk.json.load = spy_load
    try: rep = run_quiet(lay, out, 'all')
    finally: sk.json.load = real_load
    req = list(_REQ); res = {}
    exp = expected_table(rows); got = np.load(os.path.join(out, 'strata_ids.npz'), allow_pickle=False)
    res['table_equals_hand_computed'] = dict(ok=bool(arrays_equal(got, exp)), n_rows=int(len(exp['record_id'])), columns_in_order=list(got.files) == list(sk.COLUMNS))
    # graf dosyalarıyla sıra: her (aşama, grup) için tablo kaydı sırası graf record_id sırasıyla bit düzeyinde aynı
    gok = True
    cat = {'a': [], 'b': []}
    for stage in 'ab':
        for gid in sorted(GROUPS):
            gr = np.load(os.path.join(root, lay['graph_dir'], f'graph_records_s{stage}_g{gid}.npz'))['record_id']
            m = (got['stage'] == 's' + stage) & (got['group_id'] == gid); sub = got['record_id'][m]
            gok &= (sub.tobytes() == gr.astype(sub.dtype).tobytes() and len(sub) == len(gr))
    gok &= bool((got['stage'][:int((got['stage'] == 'sa').sum())] == 'sa').all() and (np.diff(got['group_id'][got['stage'] == 'sa']) >= 0).all() and (np.diff(got['group_id'][got['stage'] == 'sb']) >= 0).all())
    res['order_equals_graph_record_id_order'] = dict(ok=bool(gok))
    # kesim noktaları: elle (1.0, 2.0), n = 24 (2 eğitim grubu × 12 K4 satırı; satır kümesi dışı sonlu K4 kayıtlar dahil, NaN dışı)
    k = rep['k4']
    res['k4_cutpoints_hand'] = dict(ok=bool(k['n'] == 24 and k['q1_hex'] == float(1.0).hex() and k['q2_hex'] == float(2.0).hex() and k['numpy_version'] == np.__version__ and rep['card_sha256'] == sk.CARD_SHA),
                                    n=k['n'], q1_hex=k['q1_hex'], q2_hex=k['q2_hex'])
    # satır kümesi dışındaki K4 kayıtlar havuzda: satır kümesine bakılsaydı n = 20 olurdu
    n_rowset = sum(1 for g in (0, 4) for r in rows[('b', g)] if kept('b', r) and r['fam'] in sk.K4_FAMILIES and np.isfinite(r['mag']))
    res['pool_has_no_rowset_filter'] = dict(ok=bool(k['n'] == 24 and n_rowset == 20), n_pool=k['n'], n_rowset_only=n_rowset)
    # sayımlar: bağımsız Counter
    cnt = Counter()
    for stage in ('a', 'b'):
        for gid in sorted(GROUPS):
            for r in rows[(stage, gid)]:
                if not kept(stage, r): continue
                k4 = stage == 'b' and r['fam'] in sk.K4_FAMILIES
                cnt[(r['split'], 's' + stage, BAND[gid], 'base' if r['topology'] == 'base' else 'n1', r['fam'], mag_bin_scalar(r['mag']) if k4 else -1,
                     (r['dos'] if (stage == 'b' and r['fam'] == 'D1') else None), (len(json.loads(r['rtu'])) if (stage == 'b' and r['fam'] == 'D2') else -1), OPS[r['op']][1])] += 1
    got_cnt = Counter({tuple(r[:-1]): r[-1] for r in rep['counts']['rows']})
    l3 = Counter((r['topology'], r['fam'], r['split']) for stage in ('a', 'b') for gid in GROUPS for r in rows[(stage, gid)] if kept(stage, r))
    got_l3 = Counter({tuple(r[:-1]): r[-1] for r in rep['counts_l3']['rows']})
    res['counts_equal_independent'] = dict(ok=bool(cnt == got_cnt and l3 == got_l3 and sum(got_cnt.values()) == len(exp['record_id']) and all(v > 0 for v in got_cnt.values())), n_cells=len(got_cnt), n_l3_cells=len(got_l3))
    # dilim sınırları test/cal/val'de (elle): tablo ham büyüklükten değil beklenenden kontrol edildi; özel olarak test grubu (1) K4 sırası
    t = got['split'] == 'test'; tb = got['mag_bin'][t & (got['stage'] == 'sb')]
    sel_k4 = np.isin(got['family'][t & (got['stage'] == 'sb')], sk.K4_FAMILIES)
    # elle: değerler 1.0, 2.0, 0.999999, 1.000001, 1.999999, 2.000001, 1e9, 2.0, 1.0, 0.5 (indeks 4, 5 dışarıda), q1 = 1.0, q2 = 2.0
    res['test_group_bins_hand'] = dict(ok=bool(tb[sel_k4].tolist() == [0, 1, 0, 1, 1, 2, 2, 1, 0, 0]), bins=tb[sel_k4].tolist())
    # test/cal/val değerleri kesim noktasını etkilemez: bu üç bölmenin büyüklükleri 1e6 yapıldığında k4 ve eğitim dilimleri aynı
    root2 = os.path.join(work, 'syn_alt'); mg2 = {g: ([1e6] * 12 if GROUPS[g] != 'train' else MAGS[g]) for g in GROUPS}
    lay2, rows2 = build_repo(root2, mags=mg2); rep2 = run_quiet(lay2, os.path.join(work, 'syn_alt_out'), 'all'); got2 = np.load(os.path.join(work, 'syn_alt_out', 'strata_ids.npz'))
    tr = got['split'] == 'train'
    res['cutpoints_independent_of_nontrain_values'] = dict(ok=bool(rep2['k4'] == rep['k4'] and all(np.array_equal(got[c][tr], got2[c][tr], equal_nan=(got[c].dtype.kind == 'f')) for c in sk.COLUMNS)
                                                                   and (got2['mag_bin'][~tr & (got2['stage'] == 'sb') & np.isin(got2['family'], sk.K4_FAMILIES)] == 2).all()))
    # erişim günlüğü
    log = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
    recs = [e for e in log if e['path'].endswith('.npz')]
    rec_src = [e for e in recs if 'graph_records' not in e['path']]; rec_gr = [e for e in recs if 'graph_records' in e['path']]
    split_of = lambda e: GROUPS[int(os.path.basename(e['path']).rsplit('_g', 1)[1].split('.')[0])]
    pts = [e for e in log if e['path'].endswith('points.json')]
    res['access_log_roles'] = dict(ok=bool(len(rec_src) == 10 and len(rec_gr) == 10 and all(e['role'] == ('stat' if e['split'] == 'train' else 'structural-check') and e['split'] == split_of(e) for e in rec_src)
                                           and all(e['role'] == 'structural-check' and e['split'] == split_of(e) for e in rec_gr)
                                           and len(pts) == 8 and all(e['role'] == 'structural-check' and e['keys'] == ['event_type', 'op_id'] for e in pts) and {e['split'] for e in pts} == set(sk.SPLITS)
                                           and Counter(e['split'] for e in pts) == Counter({s: 2 for s in sk.SPLITS})
                                           and all(set(e['keys']) <= set(sk.S_A_KEYS if '/static_a_' in e['path'] else sk.S_B_KEYS) for e in rec_src) and all(e['keys'] == ['record_id'] for e in rec_gr)
                                           and {e['split'] for e in rec_src if e['role'] != 'stat'} == {'test', 'cal', 'val'} and all(len(e['sha256']) == 64 for e in log)
                                           and sum(e['role'] == 'lock' for e in log) == 5 and sum(e['role'] == 'constants' for e in log) == 1 and sum(e['role'] == 'manifest' for e in log) == 1 and sum(e['role'] == 'card' for e in log) == 1))
    # anahtar casusu
    forbidden = {'z', 'z_clean', 'a', 'c', 'J', 'x_hat', 'h_true', 'seed_key', 'mask_true', 'x_node', 'x_true', 'r', 'r_N', 'sigma', 'x_target', 'target_buses', 'changed_buses', 'access_rtus', 'parent_record_id'}
    keys_seen = sorted({k for n_, k in req}); ssa = [(n_, k) for n_, k in req if '/static_a_' in n_]; sgr = [(n_, k) for n_, k in req if 'graph_records' in n_]
    sb = [(n_, k) for n_, k in req if '/static_b_' in n_]
    res['key_spy'] = dict(ok=bool(not (set(keys_seen) & forbidden) and set(keys_seen) <= set(sk.S_B_KEYS) and all(k in sk.S_A_KEYS for n_, k in ssa) and not any(k in ('feasible', 'target_magnitude', 'dos_rate', 'rtu_lost') for n_, k in ssa)
                                      and all(k == 'record_id' for n_, k in sgr) and len(sgr) == 10 and sum(k == 'target_magnitude' for n_, k in sb) == 5 and len(ssa) == 5 * len(sk.S_A_KEYS)), keys_seen=keys_seen)
    # points object_hook: ayrıştırma sonucunda yalnız op_id/event_type
    pj = [o for o in loaded if isinstance(o, dict) and 'points' in o]
    res['points_object_hook_keeps_only_op_id_event'] = dict(ok=bool(len(pj) == 2 and all(set(q) == {'op_id', 'event_type'} for o in pj for q in o['points']) and sum(len(o['points']) for o in pj) == N_POINTS))
    # ham büyüklük çıktıda yok: yalnız dos_p ve sayımlar; test/cal/val'e özgü ayırt edici değerler hiçbir çıktı dosyasında geçmez
    txt = ''.join(open(os.path.join(out, f), encoding='utf-8').read() for f in ('report.json', 'manifest.json', 'access_log.jsonl'))
    needles = ['1.000001', '0.999999', '1.999999', '2.000001', '1000000000.0', '2.0000000001', '0.9999999999', '2.5', '3.3', '2.2', '50.0', '100.0']
    float_cols = [c for c in sk.COLUMNS if got[c].dtype.kind == 'f']
    res['raw_target_magnitude_not_written'] = dict(ok=bool(not any(nd in txt for nd in needles) and float_cols == ['dos_p'] and set(np.unique(got['dos_p'][~np.isnan(got['dos_p'])]).tolist()) <= set(sk.D1_RATES)
                                                           and 'target_magnitude' not in got.files))
    # manifest
    man = json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8')); on_disk = sorted(f for f in os.listdir(out) if f != 'manifest.json')
    res['manifest_binds_files'] = dict(ok=bool(sorted(man['files']) == on_disk == ['access_log.jsonl', 'report.json', 'strata_ids.npz'] and all(sha(os.path.join(out, f)) == h for f, h in man['files'].items())
                                               and man['code_sha256'] == sha(sk.__file__) and man['card_sha256'] == sk.CARD_SHA and man['groups_spec'] == 'all' and len(man['source_files']) == 10 and len(man['graph_record_files']) == 10
                                               and len(man['locks']) == 5 and len(man['points_files']) == 2 and man['columns'] == list(sk.COLUMNS) and man['access_log_entries'] == len(log) and man['n_table_rows'] == len(exp['record_id'])))
    res['report_fields'] = dict(ok=bool(rep['source_sha256']['points'] == man['points_files'] and rep['source_sha256']['records'] == man['source_files'] and rep['source_sha256']['graph_records'] == man['graph_record_files']
                                        and rep['preconditions']['passed'] is True and rep['rows_total'] == {'S-a': sum(kept('a', r) for g in GROUPS for r in rows[('a', g)]), 'S-b': sum(kept('b', r) for g in GROUPS for r in rows[('b', g)])}
                                        and rep['rows']['S-b']['train']['n_source'] == 2 * len(rows[('b', 0)]) and rep['rows']['S-b']['train']['n_excluded'] == 2 * 3 and rep['n_table_rows'] == len(exp['record_id'])))
    res['no_timestamps'] = dict(ok=bool(not any(k in txt for k in ('"t":', 'created', 'utc', 'locked_at'))))
    res['npz_allow_pickle_false'] = dict(ok=bool(all(got[k].dtype.kind != 'O' for k in got.files)))
    return dict(ok=bool(all(v['ok'] for v in res.values())), checks=res), (root, lay, out)

def determinism_synthetic(work, ctx):
    root, lay, out1 = ctx; out2 = os.path.join(work, 'syn_main_out2'); run_quiet(lay, out2, 'all')
    g1 = np.load(os.path.join(out1, 'strata_ids.npz')); g2 = np.load(os.path.join(out2, 'strata_ids.npz'))
    same_arrays = list(g1.files) == list(g2.files) and all(g1[k].dtype == g2[k].dtype and np.array_equal(g1[k], g2[k], equal_nan=g1[k].dtype.kind == 'f') for k in g1.files)
    same_txt = all(open(os.path.join(out1, f), 'rb').read() == open(os.path.join(out2, f), 'rb').read() for f in ('report.json', 'access_log.jsonl'))
    m1 = json.load(open(os.path.join(out1, 'manifest.json'))); m2 = json.load(open(os.path.join(out2, 'manifest.json')))
    return dict(ok=bool(same_arrays and same_txt and m1 == m2 and sha(os.path.join(out1, 'strata_ids.npz')) == sha(os.path.join(out2, 'strata_ids.npz'))), arrays_equal=bool(same_arrays), report_and_access_log_bytes_equal=bool(same_txt), manifest_equal_including_npz_sha=bool(m1 == m2 and sha(os.path.join(out1, 'strata_ids.npz')) == sha(os.path.join(out2, 'strata_ids.npz'))))

# ---------------------------------------------------------------- (3) durdurma
def expect_fail(work, name, exc, groups='all', patch=None, **kw):
    root = os.path.join(work, 'f_' + name); lay, rows = build_repo(root, **kw); out = os.path.join(work, 'f_' + name + '_out')
    try:
        with patched(**(patch or {})):
            try: run_quiet(lay, out, groups); got = None; msg = ''
            except sk.StrataDefect as e: got = type(e); msg = str(e)[-200:]
    finally: pass
    return dict(ok=bool(got is exc and not os.path.exists(out) and not os.path.exists(out + '.npz')), raised=(got.__name__ if got else None), expected=exc.__name__, out_exists=os.path.exists(out), message=msg)

def get_row(rows, stage, gid, fam, op=None, k=0):
    c = [r for r in rows[(stage, gid)] if r['fam'] == fam and (op is None or r['op'] == op)]; return c[k]

def stop_tests(work):
    S, C, L = sk.SourceDataDefect, sk.ConsistencyDefect, sk.LockMismatch; res = {}
    def mut(stage, gid, family, op=None, k=0, **kw):
        def f(rows): get_row(rows, stage, gid, family, op, k).update(kw)
        return f
    def multi(*fs):
        def f(rows):
            for g in fs: g(rows)
        return f
    # --- ön koşul ihlalleri (çıkış 3) — eğitim, test, cal, val gruplarında
    for g in (0, 1, 2, 3):
        res[f'K4_target_NaN_g{g}'] = expect_fail(work, f'k4nan{g}', S, rows_mut=mut('b', g, 'C2-F', 'd0', mag=np.nan))
    for nm, v in (('zero', 0.0), ('negative', -1.0), ('inf', np.inf)):
        res[f'K4_target_{nm}'] = expect_fail(work, f'k4{nm}', S, rows_mut=mut('b', 0, 'C2-V', mag=v))
        res[f'K4_target_{nm}_test'] = expect_fail(work, f'k4{nm}t', S, rows_mut=mut('b', 1, 'C2-V', mag=v))
    res['C1_target_finite'] = expect_fail(work, 'c1m', S, rows_mut=mut('b', 0, 'C1', mag=1.0))
    res['D1_target_finite'] = expect_fail(work, 'd1m', S, rows_mut=mut('b', 2, 'D1', mag=1.0))
    res['D2_target_finite'] = expect_fail(work, 'd2m', S, rows_mut=mut('b', 3, 'D2', mag=1.0))
    res['S_a_family_not_clean'] = expect_fail(work, 'saf', S, rows_mut=mut('a', 0, 'clean', k=1, fam='C1'))
    res['S_a_family_not_clean_in_excluded_row'] = expect_fail(work, 'saf2', S, rows_mut=mut('a', 0, 'clean', k=0, fam='D1'))
    res['S_a_family_not_clean_test'] = expect_fail(work, 'saf3', S, rows_mut=mut('a', 1, 'clean', k=1, fam='C2-F'))
    res['S_b_clean_family'] = expect_fail(work, 'sbc', S, rows_mut=mut('b', 0, 'C1', k=0, fam='clean'))
    # --- R-1: ihlal satır kümesi DIŞINDAKİ (feasible = 0 ya da se_code ≠ ok) kayıtta; kart §6:196-205 her kayıt için (yalnız target_magnitude satır kümesinde)
    for g in (0, 1, 2, 3):
        for kind, kw in (('infeasible', dict(feasible=0)), ('se_not_ok', dict(se='no'))):
            res[f'excl_{kind}_D1_rate_g{g}'] = expect_fail(work, f'ex1{kind}{g}', S, rows_mut=mut('b', g, 'D1', k=0, dos=0.15, **kw))
            res[f'excl_{kind}_rtu_dup_g{g}'] = expect_fail(work, f'ex2{kind}{g}', S, rows_mut=mut('b', g, 'D2', k=0, rtu='[1, 1]', **kw))
            res[f'excl_{kind}_topology_g{g}'] = expect_fail(work, f'ex3{kind}{g}', S, rows_mut=mut('b', g, 'C2-F', 'd0', k=0, topology='n1:Line_99', **kw))
            res[f'excl_{kind}_family_g{g}'] = expect_fail(work, f'ex4{kind}{g}', S, rows_mut=mut('b', g, 'C1', k=0, fam='Z9', **kw))
            res[f'excl_{kind}_op_not_in_points_g{g}'] = expect_fail(work, f'ex5{kind}{g}', S, rows_mut=mut('b', g, 'C1', k=0, op_field='g%d_d9' % g, **kw))
            res[f'excl_{kind}_event_n1_mismatch_g{g}'] = expect_fail(work, f'ex6{kind}{g}', S, rows_mut=mut('b', g, 'C1', k=0, topology='n1:Line_3', **kw))
    for kind, kw in (('infeasible', dict(feasible=0)), ('se_not_ok', dict(se='no'))):
        res[f'excl_{kind}_D3_rate'] = expect_fail(work, f'ex7{kind}', S, rows_mut=mut('b', 1, 'D3', k=0, dos=0.2, **kw))
        res[f'excl_{kind}_nonD1D3_rate'] = expect_fail(work, f'ex8{kind}', S, rows_mut=mut('b', 2, 'C1', k=0, dos=0.05, **kw))
        res[f'excl_{kind}_nonD2_rtu'] = expect_fail(work, f'ex9{kind}', S, rows_mut=mut('b', 3, 'C1', k=0, rtu='[1]', **kw))
        res[f'excl_{kind}_D2_len3'] = expect_fail(work, f'ex10{kind}', S, rows_mut=mut('b', 1, 'D2', k=1, rtu='[1, 2, 3]', **kw))
    res['excl_S_a_topology_invalid'] = expect_fail(work, 'ex11', S, rows_mut=mut('a', 1, 'clean', k=0, topology='foo'))             # k=0: se_code ≠ ok satırı
    res['excl_S_a_op_not_in_points'] = expect_fail(work, 'ex12', S, rows_mut=mut('a', 2, 'clean', k=0, op_field='g2_d9'))
    res['excl_S_a_event_mismatch'] = expect_fail(work, 'ex13', S, rows_mut=mut('a', 3, 'clean', k=0, topology='n1:Line_3'))
    # satır kümesi dışındaki K4 kaydında target_magnitude ihlali HATA DEĞİLDİR (yalnız satır kümesi; kart §6:197)
    root = os.path.join(work, 'f_excl_mag_ok'); lay, rows = build_repo(root, rows_mut=mut('b', 1, 'C2-R', 'd0', k=1, mag=-5.0)); out = os.path.join(work, 'f_excl_mag_ok_out')
    try: run_quiet(lay, out, 'all'); em = os.path.exists(os.path.join(out, 'manifest.json'))
    except Exception: em = False
    res['excl_target_magnitude_violation_is_not_a_precondition'] = dict(ok=bool(em))
    res['S_b_unknown_family'] = expect_fail(work, 'unk', S, rows_mut=mut('b', 0, 'C1', k=0, fam='Z9'))
    for r_ in (0.15, 0.0, 0.1000001, np.nan):
        res[f'D1_rate_{r_}'] = expect_fail(work, f'd1r{r_}', S, rows_mut=mut('b', 0, 'D1', k=0, dos=r_))
    res['D1_rate_invalid_test'] = expect_fail(work, 'd1rt', S, rows_mut=mut('b', 1, 'D1', k=0, dos=0.15))
    res['D3_rate_0.2'] = expect_fail(work, 'd3r', S, rows_mut=mut('b', 0, 'D3', k=0, dos=0.2))
    res['D3_rate_NaN'] = expect_fail(work, 'd3n', S, rows_mut=mut('b', 0, 'D3', k=0, dos=np.nan))
    res['C2F_rate_not_NaN'] = expect_fail(work, 'c2r', S, rows_mut=mut('b', 0, 'C2-F', 'd0', dos=0.1))
    res['C1_rate_not_NaN'] = expect_fail(work, 'c1r', S, rows_mut=mut('b', 0, 'C1', k=0, dos=0.05))
    for nm, rl in (('dup', '[1, 1]'), ('range', '[14, 2]'), ('negative', '[-1]'), ('len3', '[1, 2, 3]'), ('empty', '[]'), ('nonjson', 'abc'), ('float', '[1.5]'), ('bool', '[true, 2]'), ('scalar', '3')):
        res[f'D2_rtu_{nm}'] = expect_fail(work, f'rtu{nm}', S, rows_mut=mut('b', 0, 'D2', k=0, rtu=rl))
    res['D2_rtu_len_valid_but_test_invalid'] = expect_fail(work, 'rtut', S, rows_mut=mut('b', 1, 'D2', k=0, rtu='[1, 2, 3]'))
    res['nonD2_rtu_nonempty'] = expect_fail(work, 'rtun', S, rows_mut=mut('b', 0, 'C2-R', 'd0', k=0, rtu='[1]'))
    for nm, tid in (('unknown_line', 'n1:Line_99'), ('garbage', 'foo'), ('empty_n1', 'n1:'), ('prefix', 'N1:Line_3')):
        res[f'topology_{nm}'] = expect_fail(work, f'top{nm}', S, rows_mut=mut('b', 0, 'C2-R', 'd2', k=0, topology=tid))
    res['topology_invalid_S_a'] = expect_fail(work, 'topa', S, rows_mut=mut('a', 2, 'clean', k=2, topology='n1:Line_99'))
    res['row_split_mismatch_train'] = expect_fail(work, 'spl', S, rows_mut=mut('b', 0, 'C1', k=0, split_field='test'))
    res['row_split_mismatch_test'] = expect_fail(work, 'splt', S, rows_mut=mut('b', 1, 'C1', k=0, split_field='train'))
    res['group_id_mismatch'] = expect_fail(work, 'gidm', S, rows_mut=mut('b', 0, 'C1', k=0, gid_field=7))
    res['record_id_group_mismatch'] = expect_fail(work, 'ridg', S, rows_mut=mut('b', 0, 'C1', k=0, rid='b:g9_d0:0:C1'))
    res['record_id_stage_mismatch'] = expect_fail(work, 'rids', S, rows_mut=mut('b', 0, 'C1', k=0, rid='a:g0_d0:0:C1'))
    res['op_id_group_mismatch'] = expect_fail(work, 'opg', S, rows_mut=mut('b', 0, 'C1', k=0, op_field='g3_d0'))
    def dup_rid(rows):
        a, b = [r for r in rows[('b', 0)] if r['fam'] == 'C1'][:2]; b['rid'] = a['rid']
    res['duplicate_record_id'] = expect_fail(work, 'dupr', S, rows_mut=dup_rid)
    res['band_out_of_range'] = expect_fail(work, 'band', S, const_mut=lambda c: c['group_band'].update({'0': 3}))
    res['group_splits_bad_value'] = expect_fail(work, 'gsb', S, const_mut=lambda c: c['group_splits'].update({'0': 'dev'}))
    res['group_sets_differ'] = expect_fail(work, 'gsd', S, const_mut=lambda c: c['group_band'].pop('2'))
    res['NB_mismatch'] = expect_fail(work, 'nb', S, const_mut=lambda c: c.update(NB=15))
    res['D2_K_missing_for_system_without_default'] = expect_fail(work, 'd2k', S, lay_mut=lambda lay: lay.update(d2_k=None))
    # event_type ⇔ topology
    def ev_mut(i, ev):
        def f(pm, pe): [q for q in pm if q['op_id'] == i][0]['event_type'] = ev
        return f
    res['event_n1_but_base_topology'] = expect_fail(work, 'evn1', S, pts_mut=ev_mut('g0_d0', 'n1'))
    res['event_none_but_n1_topology'] = expect_fail(work, 'evnone', S, pts_mut=ev_mut('g0_d1', 'none'))
    res['event_mismatch_test_group'] = expect_fail(work, 'evt', S, pts_mut=ev_mut('g1_d1', 'drift'))
    res['event_type_invalid'] = expect_fail(work, 'evinv', S, pts_mut=ev_mut('g0_d0', 'foo'))
    res['event_type_missing'] = expect_fail(work, 'evmiss', S, pts_mut=lambda pm, pe: pm[0].pop('event_type'))
    res['op_id_not_in_points'] = expect_fail(work, 'opnf', S, rows_mut=mut('b', 0, 'C1', k=0, op_field='g0_d9'))
    res['points_duplicate_op_id_across_files'] = expect_fail(work, 'pdup', S, pts_mut=lambda pm, pe: pe.append(dict(op_id='g0_d0', event_type='none')))
    res['points_duplicate_op_id_within_file'] = expect_fail(work, 'pdup2', S, pts_mut=lambda pm, pe: pm.append(dict(pm[0])))
    res['points_count_16'] = expect_fail(work, 'p16', S, pts_mut=lambda pm, pe: pe.append(dict(op_id='g9_d0', event_type='none')))
    res['points_count_14'] = expect_fail(work, 'p14', S, pts_mut=lambda pm, pe: pe.pop())
    res['points_item_not_dict'] = expect_fail(work, 'pnd', S, pts_mut=lambda pm, pe: pm.__setitem__(0, 'g0_d0'))
    res['manifest_n_points_mismatch'] = expect_fail(work, 'mnp', S, man_mut=lambda m: m.update(n_points=14))
    # graf sırası ve satır kümesi
    def reorder(g): g[('b', 0)] = g[('b', 0)][::-1].copy()
    res['graph_record_id_order_mismatch_train'] = expect_fail(work, 'gord', S, graph_mut=reorder)
    def reorder_t(g): g[('b', 1)] = g[('b', 1)][::-1].copy()
    res['graph_record_id_order_mismatch_test'] = expect_fail(work, 'gordt', S, graph_mut=reorder_t)
    def dropgr(g): g[('a', 1)] = g[('a', 1)][:-1].copy()
    res['graph_row_count_mismatch'] = expect_fail(work, 'gcnt', S, graph_mut=dropgr)
    def swapgr(g): g[('a', 0)] = g[('a', 0)].astype('<U40')[:-1].tolist() + ['a:g0_d0:99']; g[('a', 0)] = np.array(g[('a', 0)])
    res['graph_record_id_value_mismatch'] = expect_fail(work, 'gval', S, graph_mut=swapgr)
    res['graph_file_missing'] = expect_fail(work, 'gmiss', S, tamper=lambda lay, R: os.remove(R(lay['graph_dir']) + '/graph_records_sb_g3.npz'))
    res['source_file_missing'] = expect_fail(work, 'smiss', S, tamper=lambda lay, R: os.remove(R(lay['sb_dir']) + '/records_g2.npz'))
    res['row_counts_mismatch_all'] = expect_fail(work, 'rows', S, lay_mut=lambda lay: lay.update(expected_rows={'a': 1, 'b': 1}))
    res['no_train_group_selected'] = expect_fail(work, 'notrain', S, groups='1,2,3')
    res['unknown_group_selected'] = expect_fail(work, 'unkg', S, groups='0,77')
    res['bad_groups_spec'] = expect_fail(work, 'badspec', S, groups='x')
    # --- kilit / SHA uyuşmazlıkları (çıkış 5)
    def retamper(rel_key, base):
        def f(lay, R):
            p = R(lay[rel_key]) + base; d = dict(np.load(p, allow_pickle=False)); d['extra'] = np.arange(3); np.savez(p, **d)
        return f
    res['source_sha_mismatch_train_S_b'] = expect_fail(work, 'ssb0', L, tamper=retamper('sb_dir', '/records_g0.npz'))
    res['source_sha_mismatch_test_S_b'] = expect_fail(work, 'ssb1', L, tamper=retamper('sb_dir', '/records_g1.npz'))
    res['source_sha_mismatch_cal_S_a'] = expect_fail(work, 'ssa2', L, tamper=retamper('sa_dir', '/records_g2.npz'))
    res['source_sha_mismatch_val_S_a'] = expect_fail(work, 'ssa3', L, tamper=retamper('sa_dir', '/records_g3.npz'))
    res['graph_sha_mismatch'] = expect_fail(work, 'shagr', L, tamper=retamper('graph_dir', '/graph_records_sb_g2.npz'))
    def tam_points(lay, R): open(R(lay['points_main']), 'a').write(' ')
    res['points_sha_mismatch_with_manifest_and_lock'] = expect_fail(work, 'ptam', L, tamper=tam_points)
    def man_only(lay, R):
        p = R(lay['sa_dir']) + '/manifest.json'; m = json.load(open(p)); m['points_sha_main'] = '0' * 64; json.dump(m, open(p, 'w'))
    res['sa_manifest_sha_vs_lock'] = expect_fail(work, 'mtam', L, tamper=man_only)
    res['points_sha_vs_manifest_only'] = expect_fail(work, 'pman', L, man_mut=lambda m: m.update(points_sha_ext='0' * 64))
    def root_entry(lay, R):
        p = R(lay['root_lock']); o = json.load(open(p)); o['sha256'][lay['points_ext']] = '1' * 64; json.dump(o, open(p, 'w'))
    res['points_sha_vs_root_lock'] = expect_fail(work, 'prl', L, lock_mut=root_entry)
    def root_missing(lay, R):
        p = R(lay['root_lock']); o = json.load(open(p)); o['sha256'].pop(lay['points_main']); json.dump(o, open(p, 'w'))
    res['points_entry_missing_in_root_lock'] = expect_fail(work, 'prm', L, lock_mut=root_missing)
    def const_tam(lay, R): open(R(lay['sb_dir']) + '/constants.json', 'a').write(' ')
    res['constants_sha_mismatch'] = expect_fail(work, 'ctam', L, tamper=const_tam)
    def const_nolock(lay, R):
        p = R(lay['sb_lock']); o = json.load(open(p)); o['static_b_files'].pop('constants.json'); json.dump(o, open(p, 'w'))
    res['constants_not_in_Sb_lock'] = expect_fail(work, 'cnl', L, lock_mut=const_nolock)
    def man_nolock(lay, R):
        p = R(lay['sa_lock']); o = json.load(open(p)); o['static_a_files'].pop('manifest.json'); json.dump(o, open(p, 'w'))
    res['sa_manifest_not_in_Sa_lock'] = expect_fail(work, 'mnl', L, lock_mut=man_nolock)
    def drop_entry(lay, R):
        p = R(lay['sb_lock']); o = json.load(open(p)); del o['static_b_files']['records_g3.npz']; json.dump(o, open(p, 'w'))
    res['Sb_lock_entry_missing'] = expect_fail(work, 'lkmiss', L, lock_mut=drop_entry)
    def drop_entry_a(lay, R):
        p = R(lay['sa_lock']); o = json.load(open(p)); del o['static_a_files']['records_g1.npz']; json.dump(o, open(p, 'w'))
    res['Sa_lock_entry_missing'] = expect_fail(work, 'lkmissa', L, lock_mut=drop_entry_a)
    def drop_g(lay, R):
        p = R(lay['g_lock']); o = json.load(open(p)); del o['graph_files']['graph_records_sa_g2.npz']; json.dump(o, open(p, 'w'))
    res['G_lock_entry_missing'] = expect_fail(work, 'lkg', L, lock_mut=drop_g)
    def bad_rundir(lay, R):
        p = R(lay['sa_lock']); o = json.load(open(p)); o['run_dir'] = 'runs/baska'; json.dump(o, open(p, 'w'))
    res['Sa_lock_run_dir_mismatch'] = expect_fail(work, 'lkrd', L, lock_mut=bad_rundir)
    def bad_gdir(lay, R):
        p = R(lay['g_lock']); o = json.load(open(p)); o['graph_dir'] = 'runs/baska'; json.dump(o, open(p, 'w'))
    res['G_lock_graph_dir_mismatch'] = expect_fail(work, 'lkgd', L, lock_mut=bad_gdir)
    def g_rec_sha(lay, R):
        p = R(lay['g_lock']); o = json.load(open(p)); o['sb_lock_sha'] = '2' * 64; json.dump(o, open(p, 'w'))
    res['G_lock_records_other_lock_sha_mismatch'] = expect_fail(work, 'lkgs', L, lock_mut=g_rec_sha)
    def z_src(lay, R):
        p = R(lay['z1c_lock']); o = json.load(open(p)); o['source_files'][lay['sb_dir'] + '/records_g1.npz'] = '3' * 64; json.dump(o, open(p, 'w'))
    res['Z1c_lock_source_sha_mismatch'] = expect_fail(work, 'z1s', L, lock_mut=z_src)
    def z_src_missing(lay, R):
        p = R(lay['z1c_lock']); o = json.load(open(p)); del o['source_files'][lay['sa_dir'] + '/records_g0.npz']; json.dump(o, open(p, 'w'))
    res['Z1c_lock_source_entry_missing'] = expect_fail(work, 'z1sm', L, lock_mut=z_src_missing)
    def z_gr(lay, R):
        p = R(lay['z1c_lock']); o = json.load(open(p)); o['graph_record_files'][lay['graph_dir'] + '/graph_records_sa_g3.npz'] = '4' * 64; json.dump(o, open(p, 'w'))
    res['Z1c_lock_graph_sha_mismatch'] = expect_fail(work, 'z1g', L, lock_mut=z_gr)
    def z_gr_missing(lay, R):
        p = R(lay['z1c_lock']); o = json.load(open(p)); del o['graph_record_files'][lay['graph_dir'] + '/graph_records_sb_g4.npz']; json.dump(o, open(p, 'w'))
    res['Z1c_lock_graph_entry_missing'] = expect_fail(work, 'z1gm', L, lock_mut=z_gr_missing)
    def z_lf(lay, R):
        p = R(lay['z1c_lock']); o = json.load(open(p)); o['lock_files'][lay['sb_lock']] = '5' * 64; json.dump(o, open(p, 'w'))
    res['Z1c_lock_lock_files_mismatch'] = expect_fail(work, 'z1l', L, lock_mut=z_lf)
    def z_pkg(lay, R):
        p = R(lay['z1c_lock']); o = json.load(open(p)); o['package'] = 'Z1a'; json.dump(o, open(p, 'w'))
    res['Z1c_lock_wrong_package'] = expect_fail(work, 'z1p', L, lock_mut=z_pkg)
    def z_sys(lay, R):
        p = R(lay['z1c_lock']); o = json.load(open(p)); o['system'] = 'ieee39'; json.dump(o, open(p, 'w'))
    res['Z1c_lock_wrong_system'] = expect_fail(work, 'z1y', L, lock_mut=z_sys)
    res['Z1c_lock_file_missing'] = expect_fail(work, 'z1f', L, lock_mut=lambda lay, R: os.remove(R(lay['z1c_lock'])))
    res['G_lock_file_missing'] = expect_fail(work, 'gf', L, lock_mut=lambda lay, R: os.remove(R(lay['g_lock'])))
    res['root_lock_file_missing'] = expect_fail(work, 'rf', L, lock_mut=lambda lay, R: os.remove(R(lay['root_lock'])))
    res['card_sha_mismatch'] = expect_fail(work, 'card', L, card_sha='0' * 64)
    res['card_file_tampered'] = expect_fail(work, 'cardt', L, tamper=lambda lay, R: open(R(lay['card']), 'a').write(' '))
    # --- iç tutarlılık (çıkış 4): yamalı kod yolları
    res['consistency_mag_bin_wrong_for_K4'] = expect_fail(work, 'cons1', C, patch=dict(assign_bins=lambda m, c: np.full(len(m), -1, np.int8)))
    res['consistency_mag_bin_out_of_range'] = expect_fail(work, 'cons2', C, patch=dict(assign_bins=lambda m, c: np.full(len(m), 3, np.int8)))
    res['consistency_q1_gt_q2'] = expect_fail(work, 'cons3', C, patch=dict(k4_cutpoints=lambda x: (len(x), 2.0, 1.0)))
    # --- nothing written in the repo tree either
    root = os.path.join(work, 'f_nowrite'); lay, rows = build_repo(root, rows_mut=mut('b', 1, 'C2-F', 'd0', mag=np.nan)); h1 = tree_hashes(root)
    try: run_quiet(lay, os.path.join(work, 'f_nowrite_out'), 'all'); nw = False
    except sk.SourceDataDefect: nw = tree_hashes(root) == h1 and not os.path.exists(os.path.join(work, 'f_nowrite_out'))
    res['nothing_written_on_precondition_failure'] = dict(ok=bool(nw))
    # --- yalnız eğitim alt kümesi: bozuk test grubu açılmaz
    root = os.path.join(work, 'f_subset'); lay, rows = build_repo(root, rows_mut=mut('b', 1, 'C2-F', 'd0', mag=np.nan), tamper=retamper('sb_dir', '/records_g1.npz')); out = os.path.join(work, 'f_subset_out')
    try:
        run_quiet(lay, out, '0,4'); lg = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
        sub_ok = bool(all(e.get('split', 'train') == 'train' for e in lg if e['path'].endswith('.npz')) and sum(e['path'].endswith('.npz') for e in lg) == 8
                      and np.load(os.path.join(out, 'strata_ids.npz'))['split'].tolist().count('train') == len(np.load(os.path.join(out, 'strata_ids.npz'))['split']))
    except Exception: sub_ok = False
    res['groups_train_subset_does_not_open_test'] = dict(ok=bool(sub_ok))
    return dict(ok=bool(all(v['ok'] for v in res.values())), n=len(res), checks=res)

# ---------------------------------------------------------------- yazma güvenliği ve CLI çıkış kodları
def safety_tests(work):
    res = {}
    root = os.path.join(work, 'safe'); lay, rows = build_repo(root); R = lambda p: os.path.join(root, p)
    def refuses(out):
        try: run_quiet(lay, out, 'all'); return False
        except SystemExit: return True
    d = os.path.join(work, 'safe_nonempty'); os.makedirs(d); open(os.path.join(d, 'x'), 'w').write('x')
    res['nonempty_out'] = refuses(d) and os.listdir(d) == ['x']
    e = os.path.join(work, 'safe_emptydir'); os.makedirs(e)
    res['existing_empty_out_refused'] = refuses(e) and os.listdir(e) == []
    res['on_kayit'] = refuses(os.path.join(root, 'on_kayit', 'yeni')) and not os.path.exists(os.path.join(root, 'on_kayit', 'yeni'))
    res['under_S_a'] = refuses(os.path.join(root, lay['sa_dir'], 'sub')); res['under_S_b'] = refuses(os.path.join(root, lay['sb_dir'], 'sub')); res['under_graph'] = refuses(os.path.join(root, lay['graph_dir'], 'sub'))
    res['equal_source_dir'] = refuses(os.path.join(root, lay['sb_dir'])); res['repo_root'] = refuses(root); res['repo_parent'] = refuses(os.path.dirname(root))
    f = os.path.join(work, 'safe_file'); open(f, 'w').write('x'); res['out_is_file'] = refuses(f) and open(f).read() == 'x'
    h1 = tree_hashes(root); out_ok = os.path.join(work, 'safe_ok'); run_quiet(lay, out_ok, 'all'); res['sources_unchanged'] = (tree_hashes(root) == h1)
    res['second_run_same_out_refused'] = refuses(out_ok) and sorted(os.listdir(out_ok)) == ['access_log.jsonl', 'manifest.json', 'report.json', 'strata_ids.npz']
    # CLI çıkış kodları (default_layout yamalı)
    def cli(lay_, out, patch=None, groups='all'):
        buf_o, buf_e = io.StringIO(), io.StringIO()
        with patched(default_layout=lambda system, repo=None: lay_, **(patch or {})), contextlib.redirect_stdout(buf_o), contextlib.redirect_stderr(buf_e):
            try: code = sk.main(['--system', 'ieee14', '--out', out, '--groups', groups])
            except SystemExit as se_: code = ('SystemExit', str(se_.code)[:40])
        return code, buf_o.getvalue(), buf_e.getvalue()
    root2 = os.path.join(work, 'cli0'); lay0, _ = build_repo(root2); o0 = os.path.join(work, 'cli0_out')
    c0 = cli(lay0, o0); res['cli_exit_0'] = bool(c0[0] == 0 and os.path.exists(os.path.join(o0, 'manifest.json')) and json.loads(c0[1].strip().splitlines()[-1])['k4_n'] == 24)
    c0b = cli(lay0, o0); res['cli_existing_out_refused'] = isinstance(c0b[0], tuple) and c0b[0][0] == 'SystemExit'
    root3 = os.path.join(work, 'cli3'); lay3, _ = build_repo(root3, rows_mut=lambda rows: get_row(rows, 'b', 1, 'C2-F', 'd0').update(mag=np.nan)); c3 = cli(lay3, os.path.join(work, 'cli3_out'))
    res['cli_exit_3_source_defect'] = bool(c3[0] == 3 and 'SourceDataDefect' in c3[2] and not os.path.exists(os.path.join(work, 'cli3_out')))
    root5 = os.path.join(work, 'cli5'); lay5, _ = build_repo(root5, card_sha='0' * 64); c5 = cli(lay5, os.path.join(work, 'cli5_out'))
    res['cli_exit_5_lock_mismatch'] = bool(c5[0] == 5 and 'LockMismatch' in c5[2] and not os.path.exists(os.path.join(work, 'cli5_out')))
    root4 = os.path.join(work, 'cli4'); lay4, _ = build_repo(root4); c4 = cli(lay4, os.path.join(work, 'cli4_out'), patch=dict(assign_bins=lambda m, c: np.full(len(m), -1, np.int8)))
    res['cli_exit_4_consistency'] = bool(c4[0] == 4 and 'ConsistencyDefect' in c4[2] and not os.path.exists(os.path.join(work, 'cli4_out')))
    res['exit_code_constants'] = bool((sk.SourceDataDefect.exit_code, sk.ConsistencyDefect.exit_code, sk.LockMismatch.exit_code) == (3, 4, 5))
    # hata iletilerinde test/cal/val için değer yok: K4 hatası test grubunda → ileti büyüklük değeri içermez
    root6 = os.path.join(work, 'cli6'); lay6, _ = build_repo(root6, rows_mut=lambda rows: get_row(rows, 'b', 1, 'C2-V', None).update(mag=-123.456)); c6 = cli(lay6, os.path.join(work, 'cli6_out'))
    res['error_message_has_no_target_value_test_group'] = bool(c6[0] == 3 and '123.456' not in c6[2])
    return dict(ok=bool(all(v if isinstance(v, bool) else v['ok'] for v in res.values())), checks={k: (bool(v) if not isinstance(v, dict) else v) for k, v in res.items()})

# ---------------------------------------------------------------- (4) gerçek veri (yalnız eğitim)
def real_tests(work, n_groups=3, repeat_system='ieee14'):
    out_all = {}
    for system in ('ieee14', 'ieee39'):
        lay = sk.default_layout(system); R = lambda p: os.path.join(REPO, p)
        consts = json.load(open(R(lay['sb_dir']) + '/constants.json', encoding='utf-8'))
        gs = {int(k): v for k, v in consts['group_splits'].items()}; train = sorted(g for g, s in gs.items() if s == 'train'); pick = train[:n_groups]; spec = ','.join(map(str, pick))
        out = os.path.join(work, f'real_{system}'); del _REQ[:]
        rep = run_quiet(lay, out, spec); req = list(_REQ)
        res = {}
        got = np.load(os.path.join(out, 'strata_ids.npz'), allow_pickle=False)
        # --- bağımsız skaler yeniden hesap (yalnız eğitim grupları)
        ev = {}
        def hook(d): return {'op_id': d['op_id'], 'event_type': d.get('event_type')} if 'op_id' in d else d
        for nm in ('points_main', 'points_ext'):
            for q in json.load(open(R(lay[nm]), encoding='utf-8'), object_hook=hook)['points']: ev[q['op_id']] = q['event_type']
        pool = []; per = {}
        for stage in 'ab':
            for g in pick:
                d = np.load(R(lay['sa_dir' if stage == 'a' else 'sb_dir']) + f'/records_g{g}.npz', allow_pickle=False)
                ks = sk.S_A_KEYS if stage == 'a' else sk.S_B_KEYS; D = {k: d[k] for k in ks}; per[(stage, g)] = D
                if stage == 'b':
                    for i in range(len(D['record_id'])):
                        m = float(D['target_magnitude'][i])
                        if D['attack_family'][i] in sk.K4_FAMILIES and math.isfinite(m): pool.append(m)
        xs = np.array(pool, np.float64); e = np.quantile(xs, [1 / 3, 2 / 3], method='linear'); q1, q2 = float(e[0]), float(e[1])
        res['k4_cutpoints_independent'] = dict(ok=bool(rep['k4']['n'] == len(pool) and rep['k4']['q1_hex'] == q1.hex() and rep['k4']['q2_hex'] == q2.hex() and rep['k4']['numpy_version'] == np.__version__), n=len(pool), q1_hex=q1.hex(), q2_hex=q2.hex())
        exp = {c: [] for c in sk.COLUMNS}; n_graph = {'a': 0, 'b': 0}; gr_ok = True
        for stage in 'ab':
            for g in pick:
                D = per[(stage, g)]; gr = np.load(R(lay['graph_dir']) + f'/graph_records_s{stage}_g{g}.npz', allow_pickle=False)['record_id']; ids = []
                for i in range(len(D['record_id'])):
                    if D['se_code'][i] != 'ok' or (stage == 'b' and int(D['feasible'][i]) != 1): continue
                    f = str(D['attack_family'][i]); tid = str(D['topology_id'][i]); ids.append(str(D['record_id'][i]))
                    exp['record_id'].append(str(D['record_id'][i])); exp['stage'].append('s' + stage); exp['split'].append('train'); exp['group_id'].append(g); exp['band'].append(int(consts['group_band'][str(g)]))
                    exp['topo'].append('base' if tid == 'base' else 'n1'); exp['topology_id'].append(tid); exp['family'].append(f)
                    m = float(D['target_magnitude'][i]) if stage == 'b' else float('nan')
                    exp['mag_bin'].append(mag_bin_scalar(m, q1, q2) if f in sk.K4_FAMILIES else -1)
                    exp['dos_p'].append(float(D['dos_rate'][i]) if (stage == 'b' and f == 'D1') else float('nan'))
                    exp['rtu_k'].append(len(json.loads(str(D['rtu_lost'][i]))) if (stage == 'b' and f == 'D2') else -1)
                    exp['event'].append(ev[str(D['op_id'][i])]); exp['bus_label_defined'].append(f != 'C1')
                gr_ok &= (gr.tolist() == ids); n_graph[stage] += len(ids)
        dt = dict(record_id=None, stage='<U2', split='<U5', group_id=np.int64, band=np.int64, topo='<U4', topology_id=None, family='<U5', mag_bin=np.int8, dos_p=np.float64, rtu_k=np.int8, event='<U8', bus_label_defined=np.bool_)
        expa = {c: (np.array(v) if dt[c] is None else np.array(v, dtype=dt[c])) for c, v in exp.items()}
        res['table_equals_independent_recomputation'] = dict(ok=bool(arrays_equal(got, expa)), n_rows=int(len(expa['record_id'])), groups=pick)
        res['record_id_equals_graph_files'] = dict(ok=bool(gr_ok and n_graph == {'a': rep['rows_total']['S-a'], 'b': rep['rows_total']['S-b']}), rows=n_graph)
        # bit düzeyi: grup başına tablo record_id baytları = graf dosyası baytları
        bit = True
        for stage in 'ab':
            for g in pick:
                gr = np.load(R(lay['graph_dir']) + f'/graph_records_s{stage}_g{g}.npz')['record_id']; sub = got['record_id'][(got['stage'] == 's' + stage) & (got['group_id'] == g)]
                bit &= (sub.astype(gr.dtype).tobytes() == gr.tobytes())
        res['record_id_bit_identical_to_graph'] = dict(ok=bool(bit))
        res['dtypes_and_column_order'] = dict(ok=bool(list(got.files) == list(sk.COLUMNS) and {k: str(got[k].dtype) for k in got.files if got[k].dtype.kind != 'U'} == dict(group_id='int64', band='int64', mag_bin='int8', dos_p='float64', rtu_k='int8', bus_label_defined='bool')
                                                      and [got[k].dtype.str for k in ('stage', 'split', 'topo', 'family', 'event')] == ['<U2', '<U5', '<U4', '<U5', '<U8'] and got['record_id'].dtype.kind == 'U' and got['topology_id'].dtype.kind == 'U'))
        # erişim günlüğü: yalnız seçilen eğitim grupları; roller; points 8 satır; kilitler
        al = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
        npze = [e_ for e_ in al if e_['path'].endswith('.npz')]
        gid_of = lambda e_: int(os.path.basename(e_['path']).rsplit('_g', 1)[1].split('.')[0])
        src = [e_ for e_ in npze if 'graph_records' not in e_['path']]; grs = [e_ for e_ in npze if 'graph_records' in e_['path']]
        opened = {gid_of(e_) for e_ in npze}; non_train = {g for g, s in gs.items() if s != 'train'}
        res['access_log_train_only_and_roles'] = dict(ok=bool(all(e_['split'] == 'train' for e_ in npze) and all(e_['role'] == 'stat' for e_ in src) and all(e_['role'] == 'structural-check' for e_ in grs)
                                                              and len(src) == 2 * len(pick) and len(grs) == 2 * len(pick) and opened == set(pick) and not (opened & non_train)
                                                              and sum(e_['path'].endswith('points.json') for e_ in al) == 8 and all(e_['role'] == 'structural-check' for e_ in al if e_['path'].endswith('points.json'))
                                                              and sum(e_['role'] == 'lock' for e_ in al) == 5), n_npz_entries=len(npze), n_non_train_groups=len(non_train))
        keys_seen = sorted({k for n_, k in req}); allowed = set(sk.S_B_KEYS)
        forbidden = {'z', 'sigma', 'z_clean', 'a', 'x_true', 'h_true', 'x_target', 'x_hat', 'r', 'r_N', 'J', 'c', 'mask_avail', 'mask_access', 'mask_true', 'seed_key', 'access_rtus', 'x_node', 'x_edge', 'target_buses', 'changed_buses', 'parent_record_id'}
        ssa = [(n_, k) for n_, k in req if '/static_a_' in n_ or '/ieee39_static_a_' in n_]
        res['runtime_key_spy'] = dict(ok=bool(set(keys_seen) <= allowed and not (set(keys_seen) & forbidden) and all(k in sk.S_A_KEYS for n_, k in ssa) and not any(k in ('feasible', 'target_magnitude', 'dos_rate', 'rtu_lost') for n_, k in ssa)
                                              and all(k == 'record_id' for n_, k in req if 'graph_records' in n_)), keys_seen=keys_seen)
        man = json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8')); on_disk = sorted(f for f in os.listdir(out) if f != 'manifest.json')
        res['manifest'] = dict(ok=bool(sorted(man['files']) == on_disk and all(sha(os.path.join(out, f)) == h for f, h in man['files'].items()) and man['groups_spec'] == spec and man['code_sha256'] == sha(sk.__file__)
                                       and man['card_sha256'] == sk.CARD_SHA and len(man['locks']) == 5 and len(man['source_files']) == 2 * len(pick) and len(man['graph_record_files']) == 2 * len(pick) and len(man['points_files']) == 2))
        res['locks_verified_real'] = dict(ok=bool(len(man['locks']) == 5 and rep['preconditions']['passed'] and rep['preconditions']['points_union_n'] == 3600 and rep['preconditions']['row_counts_checked'] is False))
        res['hygiene_no_nontrain_values'] = dict(ok=bool(set(got['split'].tolist()) == {'train'} and 'target_magnitude' not in got.files and not any(nd in open(os.path.join(out, 'report.json'), encoding='utf-8').read() for nd in ('target_magnitude":',))))
        # K4 aile × dilim sayısı (yalnız eğitim, bilgi amaçlı; kart §3 gerekçe)
        fam_bin = Counter(zip(got['family'][got['mag_bin'] >= 0].tolist(), got['mag_bin'][got['mag_bin'] >= 0].tolist()))
        res['info_k4_family_by_bin_train_subset'] = dict(ok=True, counts={f'{f}:{b}': n_ for (f, b), n_ in sorted(fam_bin.items())})
        if system == repeat_system:
            out2 = os.path.join(work, f'real_{system}_2'); run_quiet(lay, out2, spec); g2 = np.load(os.path.join(out2, 'strata_ids.npz'))
            same = all(np.array_equal(got[k], g2[k], equal_nan=got[k].dtype.kind == 'f') and got[k].dtype == g2[k].dtype for k in got.files)
            same_txt = all(open(os.path.join(out, f), 'rb').read() == open(os.path.join(out2, f), 'rb').read() for f in ('report.json', 'access_log.jsonl'))
            res['determinism_repeat'] = dict(ok=bool(same and same_txt and list(got.files) == list(g2.files) and sha(os.path.join(out, 'strata_ids.npz')) == sha(os.path.join(out2, 'strata_ids.npz'))))
        out_all[system] = dict(ok=bool(all(v['ok'] for v in res.values())), checks=res)
    return dict(ok=bool(all(v['ok'] for v in out_all.values())), systems=out_all)

# ---------------------------------------------------------------- ana
def main():
    ap = argparse.ArgumentParser(description='Z1-b kimlik tablosu üreticisi kod sınaması')
    ap.add_argument('--out'); ap.add_argument('--skip-real', action='store_true', help='yalnız geliştirme: gerçek veri adımını atlar (all_pass false olur)')
    a = ap.parse_args()
    code_sha = sha(sk.__file__); out = a.out or os.path.join(REPO, 'runs', f'strata_codetest_{code_sha[:8]}')
    if os.path.exists(out) and os.listdir(out): raise SystemExit(f'çıktı klasörü mevcut ve boş değil: {out}')
    os.makedirs(out, exist_ok=True); work = tempfile.mkdtemp(prefix='strata_ct_')
    rep = dict(code=dict(file=sk.CODE_REL, sha256=code_sha), test_code_sha256=sha(os.path.abspath(__file__)), card_sha256=sk.CARD_SHA, numpy=np.__version__,
               scope='yalnız eğitim grupları ve sentetik veri; gerçek test/cal/val kayıt dosyası açılmadı')
    try:
        rep['unit'] = unit_tests()
        rep['synthetic'], ctx = synthetic_main(work)
        rep['synthetic_determinism'] = determinism_synthetic(work, ctx)
        rep['stop_cases'] = stop_tests(work)
        rep['write_safety_and_cli'] = safety_tests(work)
        if a.skip_real: rep['real_train_only'] = dict(ok=False, status='skipped (--skip-real)')
        else: rep['real_train_only'] = real_tests(work)
        parts = ('unit', 'synthetic', 'synthetic_determinism', 'stop_cases', 'write_safety_and_cli', 'real_train_only')
        rep['all_pass'] = bool(all(rep[p]['ok'] for p in parts))
    except Exception:
        rep['error'] = traceback.format_exc(); rep['all_pass'] = False
    finally: shutil.rmtree(work, ignore_errors=True)
    with open(os.path.join(out, 'report.json'), 'w', encoding='utf-8', newline='\n') as f: json.dump(rep, f, indent=1, ensure_ascii=False, sort_keys=True, default=str)
    print(json.dumps({k: (rep[k].get('ok') if isinstance(rep.get(k), dict) else rep.get(k)) for k in ('unit', 'synthetic', 'synthetic_determinism', 'stop_cases', 'write_safety_and_cli', 'real_train_only', 'all_pass', 'error') if k in rep}, ensure_ascii=False))
    return 0 if rep['all_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
