# Z1-d A4 kod sinamasi: generator/join_table.py (on_kayit/Z1D_BIRLESTIRME_KARTI.md, SHA 4209f6c0...).
#   python code_test_join.py [--out runs/join_codetest_<sha8>] [--skip-real]
# YALNIZ egitim gruplari ve sentetik veri: gercek test/cal/val kayit/graf/yerellestirme/attack_log dosyasi hicbir adimda acilmaz
# (sentetik depodaki "test/cal/val" gruplari uydurmadir; gercek veri adimi yalniz constants.json'da 'train' olan ilk 3 grupla calisir).
# Icerik:
#   (1) birim: kayit kimligi cozumu, attack_log okuyucu (LF/CRLF/CR, NaN, bos satir), labels anahtar okuyucu (degerler atilir), grup secimi, FileTable, sabit literaller (kart);
#   (2) sentetik duzenek (IEEE14 ve IEEE39 yerlesimi; 5 grup: 2 egitim, test, cal, val) ve ELLE hesaplanmis beklenen tablo: butun sutunlar, dtype, sira, dosya dizinleri (files.json yoluyla),
#       sayimlar, erisim gunlugu (rol, bolme, anahtarlar, mixed), anahtar casusu, json casuslari (labels/points/attack_log'dan deger gelmez), cikti dosyalarinda sizinti yok, manifest, schema, belirlenimcilik;
#   (3) alt kume: --groups egitim alt kumesinde secilmeyen gruplarin dosyalari acilmaz (silinmis olsalar da kosu gecer) ve satirlar tam kosuyla ayni cozumlenir;
#   (4) durdurma: her on kosul ihlali -> cikis 3 (hicbir sey yazilmaz), kilit/SHA uyusmazligi -> 5, ic tutarlilik -> 4, mevcut --out reddedilir, CLI cikis kodlari;
#   (5) gercek veri, YALNIZ egitim gruplari (IEEE14 ve IEEE39, ilk 3 egitim grubu): kilit dogrulamasi, bagimsiz yeniden hesap, erisim gunlugu, anahtar casusu, belirlenimcilik (npz SHA dahil).
# Rapor: runs/join_codetest_<sha8>/report.json (all_pass). <sha8> = join_table.py SHA-256'sinin ilk 8 hanesi.
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io, re, json, copy, shutil, tempfile, argparse, traceback, contextlib
from collections import Counter
import numpy as np
import join_table as jt

REPO = jt.REPO
SYSTEMS = ('ieee14', 'ieee39')

# ---------------------------------------------------------------- casus: npz anahtar okumalari (tam yolla)
_REQ = []
_ORIG_GETITEM = np.lib.npyio.NpzFile.__getitem__
def _spy(self, key):
    try: nm = str(self.zip.filename).replace('\\', '/')
    except Exception: nm = '?'
    _REQ.append((nm, key)); return _ORIG_GETITEM(self, key)
np.lib.npyio.NpzFile.__getitem__ = _spy

def sha(p): return jt.file_sha(p)

# ---------------------------------------------------------------- sentetik duzenek
GROUPS = {0: 'train', 1: 'test', 2: 'cal', 3: 'val', 4: 'train'}
OPSUF = ('d0', 'd1_n11'); NOISE = (0, 1); FAMS = ('C1', 'C2-F', 'D1')
PER = {'a': 4, 'b': 12}
LAB_MAIN = ('g0_d0', 'g1_d0', 'g2_d1_n11'); LAB_EXT = ('g3_d0', 'g4_d0', 'g4_d1_n11')
MAIN_G, EXT_G = (0, 1, 2), (3, 4)
NEEDLES = ('777.0', '7.77', '31337.0', '4242.5', 'y_secret', 'SECRETTOPO', '0.123456')       # etiket/olcum izleri: hicbir cikti dosyasinda gecmemeli

def make_rows():
    rows = {}
    for gid, split in GROUPS.items():
        a = []; b = []
        for oi, op in enumerate(OPSUF):
            for k in NOISE:
                a.append(dict(rid=f'a:g{gid}_{op}:{k}', op=f'g{gid}_{op}', gid=gid, split=split, pidx=oi, noise=k, se='ok', topo='base' if op == 'd0' else 'n1:Line_3'))
        for oi, op in enumerate(OPSUF):
            for k in NOISE:
                for f in FAMS:
                    b.append(dict(rid=f'b:g{gid}_{op}:{k}:{f}', op=f'g{gid}_{op}', gid=gid, split=split, pidx=oi, noise=k, se='ok', feasible=1, parent=f'a:g{gid}_{op}:{k}', topo='base' if op == 'd0' else 'n1:Line_3'))
        a[1]['se'] = 'no'; b[2]['feasible'] = 0; b[5]['se'] = 'no'; b[7]['feasible'] = 0
        if gid in (1, 3): a[3]['se'] = 'no'
        rows[('a', gid)] = a; rows[('b', gid)] = b
    return rows

def kept(stage, r): return r['se'] == 'ok' and (stage == 'a' or r['feasible'] == 1)

def rpath(lay, stage, gid): return f"{lay['sa_dir' if stage == 'a' else 'sb_dir']}/records_g{gid}.npz"

def build_repo(root, system='ieee14', rows_mut=None, pts_mut=None, lab_mut=None, const_mut=None, graph_mut=None, loc_mut=None, strata_mut=None, fp_mut=None, alog_mut=None, alog_crlf=False,
               tamper=None, lock_mut=None, card_sha=None, lay_mut=None, rec_mut=None):
    """Gercek klasor adlariyla sahte depo. Doner (layout, rows)."""
    lay = jt.default_layout(system, root); lay.update(per_group=dict(PER), expected_rows=None, expected_rowset=None, expected_design=None, label_keys_per_file=3)
    R = lambda p: os.path.join(root, p)
    for p in ('sa_dir', 'sb_dir', 'graph_dir', 'loc_dir', 'strata_dir'): os.makedirs(R(lay[p]), exist_ok=True)
    for p in ('points_main', 'points_ext'): os.makedirs(os.path.dirname(R(lay[p])), exist_ok=True)
    os.makedirs(R('on_kayit'), exist_ok=True)
    shutil.copyfile(os.path.join(REPO, jt.CARD_REL), R(jt.CARD_REL))
    rows = make_rows()
    if rows_mut: rows_mut(rows)
    consts = dict(NB=14, group_splits={str(g): s for g, s in GROUPS.items()}, group_band={str(g): 0 for g in GROUPS}, SIG=[777.0], P0=[777.0])
    if const_mut: const_mut(consts)
    json.dump(consts, open(R(lay['sb_dir']) + '/constants.json', 'w', encoding='utf-8'))
    def pts(gs): return [dict(op_id=f'g{g}_{op}', group_id=g, split=GROUPS[g], th=[1e9, float('nan')], V=[777.0], pg=[777.0], slack_p=777.0, dispatch_id=3, u=dict(x=[1, 2])) for g in gs for op in OPSUF]
    pm, pe = pts(MAIN_G), pts(EXT_G)
    if pts_mut: pts_mut(pm, pe)
    json.dump(dict(points=pm), open(R(lay['points_main']), 'w', encoding='utf-8')); json.dump(dict(points=pe), open(R(lay['points_ext']), 'w', encoding='utf-8'))
    lm = {o: dict(y_secret=7.77, G=1, cct=0.123456, nested=dict(m=float('nan'), z=[777.0, 31337])) for o in LAB_MAIN}; le = {o: dict(y_secret=7.77, G=0, cct=4242.5, nested=dict(m=float('nan'))) for o in LAB_EXT}
    if lab_mut: lab_mut(lm, le)
    json.dump(lm, open(R(lay['labels_main']), 'w', encoding='utf-8')); json.dump(le, open(R(lay['labels_ext']), 'w', encoding='utf-8'))
    graphs = {}; locs = {}; alogs = {}; fpa = {'a': dict(rid=[], topo=[]), 'b': dict(rid=[], topo=[])}; strata = []
    for stage in ('a', 'b'):
        for gid in sorted(GROUPS):
            rs = rows[(stage, gid)]; n = len(rs)
            a = dict(record_id=np.array([r['rid'] for r in rs]), op_id=np.array([r.get('op_field', r['op']) for r in rs]), group_id=np.array([r.get('gid_field', r['gid']) for r in rs], np.int64),
                     split=np.array([r.get('split_field', r['split']) for r in rs]), pidx=np.array([r['pidx'] for r in rs], np.int64), noise_id=np.array([r['noise'] for r in rs], np.int64),
                     se_code=np.array([r['se'] for r in rs]), topology_id=np.array([r['topo'] for r in rs]),
                     z=np.full((n, 3), 777.0), z_clean=np.full((n, 3), 777.0), a=np.full((n, 3), 777.0), c=np.full((n, 3), 777.0), J=np.full(n, 777.0), x_hat=np.full((n, 3), 777.0),
                     h_true=np.full((n, 3), 777.0), seed_key=np.array(['K'] * n), mask_true=np.zeros((n, 3), bool), attack_family=np.array(['SECRETTOPO'] * n), target_magnitude=np.full(n, 31337.0))
            if stage == 'b': a.update(parent_record_id=np.array([r['parent'] for r in rs]), feasible=np.array([r['feasible'] for r in rs], np.int64))
            if rec_mut: rec_mut(stage, gid, a)
            np.savez(R(rpath(lay, stage, gid)), **a)
            ids = [r['rid'] for r in rs if kept(stage, r)]
            graphs[(stage, gid)] = np.array(ids); locs[(stage, gid)] = np.array(ids)
            strata_part = list(ids)
            if stage == 'b':
                alogs[gid] = [json.dumps(dict(record_id=r['rid'], family=r['rid'].split(':')[-1], feasible=r['feasible'], target_magnitude=float('nan'), target_buses=[1, 2], zi_leak=0.5, tries=['ok'], extra=dict(record_id='NESTED')))
                              for r in rs]
            fpa[stage]['rid'] += ids; fpa[stage]['topo'] += [r['topo'] for r in rs if kept(stage, r)]
            strata.append((stage, gid, ids))
    if graph_mut: graph_mut(graphs)
    if loc_mut: loc_mut(locs)
    for (stage, gid), ids in graphs.items(): np.savez(R(lay['graph_dir']) + f'/graph_records_s{stage}_g{gid}.npz', record_id=ids, x_node=np.full((len(ids), 2), 777.0))
    for (stage, gid), ids in locs.items(): np.savez(R(lay['loc_dir']) + f'/labels_loc_s{stage}_g{gid}.npz', record_id=ids, y_target=np.full((len(ids), 2), 777.0))
    if alog_mut: alog_mut(alogs)
    for gid, lines in alogs.items():
        with open(R(lay['sb_dir']) + f'/attack_log_g{gid}.jsonl', 'w', encoding='utf-8', newline='') as f: f.write(('\r\n' if alog_crlf else '\n').join(lines) + ('\r\n' if alog_crlf else '\n'))
    sids = [i for s, g, ids in strata if s == 'a' for i in ids] + [i for s, g, ids in strata if s == 'b' for i in ids]
    if strata_mut: sids = strata_mut(sids) or sids
    np.savez(R(lay['strata_dir']) + '/strata_ids.npz', record_id=np.array(sids), mag_bin=np.zeros(len(sids), np.int8))
    fpd = {s: dict(topology_id=np.array(fpa[s]['topo']), z=np.full((len(fpa[s]['rid']), 3), 777.0), J=np.full(len(fpa[s]['rid']), 777.0)) for s in 'ab'}
    if system == 'ieee39':
        for s in 'ab': fpd[s]['record_id'] = np.array(fpa[s]['rid'])
    if fp_mut: fp_mut(fpd)
    for s in 'ab': np.savez(R(lay['sa_dir' if s == 'a' else 'sb_dir']) + '/features_primary.npz', **fpd[s])
    jd = lambda p, o: json.dump(o, open(R(p), 'w', encoding='utf-8'))
    sa_files = {f'records_g{g}.npz': sha(R(rpath(lay, 'a', g))) for g in GROUPS}; sa_files['features_primary.npz'] = sha(R(lay['sa_dir']) + '/features_primary.npz')
    sb_files = {f'records_g{g}.npz': sha(R(rpath(lay, 'b', g))) for g in GROUPS}; sb_files['features_primary.npz'] = sha(R(lay['sb_dir']) + '/features_primary.npz')
    sb_files['constants.json'] = sha(R(lay['sb_dir']) + '/constants.json')
    for g in GROUPS: sb_files[f'attack_log_g{g}.jsonl'] = sha(R(lay['sb_dir']) + f'/attack_log_g{g}.jsonl')
    g_files = {f'graph_records_s{s}_g{g}.npz': sha(R(lay['graph_dir']) + f'/graph_records_s{s}_g{g}.npz') for s in 'ab' for g in GROUPS}
    l_files = {f'labels_loc_s{s}_g{g}.npz': sha(R(lay['loc_dir']) + f'/labels_loc_s{s}_g{g}.npz') for s in 'ab' for g in GROUPS}
    jd(lay['root_lock'], dict(sha256={lay[k]: sha(R(lay[k])) for k in ('labels_main', 'labels_ext', 'points_main', 'points_ext')}))
    jd(lay['sa_lock'], dict(run_dir=lay['sa_dir'], static_a_files=sa_files)); jd(lay['sb_lock'], dict(run_dir=lay['sb_dir'], static_b_files=sb_files))
    jd(lay['g_lock'], dict(graph_dir=lay['graph_dir'], graph_files=g_files, root_lock_sha=sha(R(lay['root_lock'])), sa_lock_sha=sha(R(lay['sa_lock'])), sb_lock_sha=sha(R(lay['sb_lock']))))
    lf = {lay[k]: sha(R(lay[k])) for k in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock')}
    jd(lay['z1c_lock'], dict(package='Z1c', system=system, dir=lay['loc_dir'], files=l_files, lock_files=dict(lf)))
    lf2 = dict(lf); lf2[lay['z1c_lock']] = sha(R(lay['z1c_lock']))
    jd(lay['z1b_lock'], dict(package='Z1b', system=system, dir=lay['strata_dir'], files={'strata_ids.npz': sha(R(lay['strata_dir']) + '/strata_ids.npz')}, lock_files=lf2))
    if lock_mut:
        lock_mut(lay, R)
        if not getattr(lock_mut, 'norefresh', False): refresh_chain(lay, R)       # bagimli kilitlerdeki kayitli kilit SHA'larini yeniden hesapla: yalniz hedeflenen kilit hatasi kalir
    if tamper: tamper(lay, R)
    if card_sha: lay['card_sha'] = card_sha
    if lay_mut: lay_mut(lay)
    return lay, rows

def refresh_chain(lay, R, fix_g=True):
    jl = lambda k: json.load(open(R(lay[k]), encoding='utf-8')); jd = lambda k, o: json.dump(o, open(R(lay[k]), 'w', encoding='utf-8'))
    if fix_g:
        g = jl('g_lock'); g.update(root_lock_sha=sha(R(lay['root_lock'])), sa_lock_sha=sha(R(lay['sa_lock'])), sb_lock_sha=sha(R(lay['sb_lock']))); jd('g_lock', g)
    lf = {lay[k]: sha(R(lay[k])) for k in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock')}
    z = jl('z1c_lock'); z['lock_files'] = dict(lf); jd('z1c_lock', z)
    z = jl('z1b_lock'); z['lock_files'] = dict(lf, **{lay['z1c_lock']: sha(R(lay['z1c_lock']))}); jd('z1b_lock', z)

def tree_hashes(root):
    h = {}
    for dp, dn, fn in os.walk(root):
        for f in fn: h[os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')] = sha(os.path.join(dp, f))
    return h

def run_quiet(lay, out, groups='all'): return jt.run_join(lay, out, groups, log=lambda *a: None)

@contextlib.contextmanager
def patched(**kw):
    old = {k: getattr(jt, k) for k in kw}
    for k, v in kw.items(): setattr(jt, k, v)
    try: yield
    finally:
        for k, v in old.items(): setattr(jt, k, v)

def load_out(out):
    z = np.load(os.path.join(out, 'join_table.npz'), allow_pickle=False)
    files = json.load(open(os.path.join(out, 'files.json'), encoding='utf-8'))['files']
    return z, files

def resolve(z, files, cols=None):
    """Dosya dizinlerini yola cevirir (karsilastirma icin)."""
    pth = lambda i: '' if i < 0 else files[int(i)]['path']
    out = {}
    for c in (cols or jt.COLUMNS):
        a = z[c]
        out[c] = [pth(i) for i in a.tolist()] if c.endswith('_file') else a.tolist()
    return out

def expected_table(rows, lay, files, gids=None):
    """ELLE hesaplanmis beklenen tablo (skaler dongu; uretici kodundan bagimsiz). files: cikti files.json listesi (yol -> dizin)."""
    gids = sorted(GROUPS) if gids is None else sorted(gids)
    ix = {f['path']: f['index'] for f in files}
    P = lambda p: ix[p]
    lab = {o: P(lay['labels_main']) for o in LAB_MAIN}; lab.update({o: P(lay['labels_ext']) for o in LAB_EXT})
    cols = {c: [] for c in jt.COLUMNS}
    glob_s = {'a': {}, 'b': {}}                    # asama -> (gid) -> ilk strata konumu
    # strata ve fp ofsetleri TUM gruplardan (elle)
    scount = {(s, g): sum(1 for r in rows[(s, g)] if kept(s, r)) for s in 'ab' for g in GROUPS}
    soff = {}; o = 0
    for s in 'ab':
        for g in sorted(GROUPS): soff[(s, g)] = o; o += scount[(s, g)]
    foff = {}
    for s in 'ab':
        o = 0
        for g in sorted(GROUPS): foff[(s, g)] = o; o += scount[(s, g)]
    for s in 'ab':
        for g in gids:
            rank = 0
            for i, r in enumerate(rows[(s, g)]):
                k = kept(s, r)
                cols['record_id'].append(r['rid']); cols['stage'].append('s' + s); cols['op_id'].append(r['op']); cols['group_id'].append(g); cols['split'].append(r['split']); cols['pidx'].append(r['pidx'])
                cols['noise_id'].append(r['noise']); cols['parent_record_id'].append(r['parent'] if s == 'b' else '')
                cols['rec_file'].append(P(rpath(lay, s, g))); cols['rec_row'].append(i)
                cols['alog_file'].append(P(lay['sb_dir'] + f'/attack_log_g{g}.jsonl') if s == 'b' else -1); cols['alog_line'].append(i if s == 'b' else -1)
                cols['dsa_file'].append(lab.get(r['op'], -1)); cols['in_row_set'].append(k)
                cols['graph_file'].append(P(lay['graph_dir'] + f'/graph_records_s{s}_g{g}.npz') if k else -1); cols['graph_row'].append(rank if k else -1)
                cols['loc_file'].append(P(lay['loc_dir'] + f'/labels_loc_s{s}_g{g}.npz') if k else -1); cols['loc_row'].append(rank if k else -1)
                cols['strata_row'].append(soff[(s, g)] + rank if k else -1)
                cols['fp_file'].append(P(lay['sa_dir' if s == 'a' else 'sb_dir'] + '/features_primary.npz') if k else -1); cols['fp_row'].append(foff[(s, g)] + rank if k else -1)
                rank += int(k)
    return cols

def arrays_equal_resolved(z, files, exp, expfiles_map=None):
    """z: cikti tablosu, exp: elle beklenen (dosya sutunlari dizin olarak files'a gore hesaplanmis)."""
    if list(z.files) != list(jt.COLUMNS): return False
    for c in jt.COLUMNS:
        a = z[c]
        if a.tolist() != list(exp[c]): return False
        d = jt.DTYPES[c]
        if d == 'U':
            if a.dtype.kind != 'U': return False
        elif a.dtype != np.dtype(d): return False
    return True

# ---------------------------------------------------------------- (1) birim
def raises(f, exc):
    try: f(); return False
    except exc: return True

def unit_tests():
    res = {}
    good = [('a:g0_d0:0', 'a', ('g0_d0', 0)), ('a:g59_d4_n14:3', 'a', ('g59_d4_n14', 59)), ('b:g7_d1_drift2:1:C2-F', 'b', ('g7_d1_drift2', 7)), ('b:g119_d0:0:C1', 'b', ('g119_d0', 119))]
    res['parse_rid_good'] = all(jt.parse_rid(r, s) == e for r, s, e in good)
    bad = [('a:g0_d0', 'a'), ('b:g0_d0:0:C1', 'a'), ('a:g0_d0:0', 'b'), ('a:g0_d0:4', 'a'), ('a:g0_d0:x', 'a'), ('a:g0_d0:0:C1', 'a'), ('b:g0_d0:0', 'b'), ('b:g0_d0:0:Z9', 'b'), ('b:g0_d0:0:clean', 'b'),
           ('a:x0_d0:0', 'a'), ('a:g_d0:0', 'a'), ('c:g0_d0:0', 'a'), ('a::0', 'a'), ('b:g0_d0:10:C1', 'b')]
    res['parse_rid_bad'] = all(raises(lambda r=r, s=s: jt.parse_rid(r, s), jt.SourceDataDefect) for r, s in bad)
    tmp = tempfile.mkdtemp()
    def wr(name, data):
        p = os.path.join(tmp, name); open(p, 'wb').write(data); return p
    L = lambda *ls, sep=b'\n': sep.join(ls) + sep
    row = lambda i: ('{"record_id": "r%d", "target_magnitude": NaN, "x": [1, 2.5, Infinity], "n": {"record_id": "NESTED"}}' % i).encode()
    res['attack_log_lf_crlf_cr'] = (jt.read_attack_ids(wr('lf', L(row(0), row(1)))) == ['r0', 'r1'] and jt.read_attack_ids(wr('crlf', L(row(0), row(1), sep=b'\r\n'))) == ['r0', 'r1']
                                    and jt.read_attack_ids(wr('cr', L(row(0), row(1), sep=b'\r'))) == ['r0', 'r1'] and jt.read_attack_ids(wr('nolast', row(0) + b'\n' + row(1))) == ['r0', 'r1'])
    res['attack_log_blank_line_defect'] = raises(lambda: jt.read_attack_ids(wr('blank', row(0) + b'\n\n' + row(1) + b'\n')), jt.SourceDataDefect)
    res['attack_log_bad_json_defect'] = raises(lambda: jt.read_attack_ids(wr('bad', b'{"record_id": \n')), jt.SourceDataDefect)
    res['attack_log_no_record_id_defect'] = raises(lambda: jt.read_attack_ids(wr('nor', b'{"x": 1}\n')), jt.SourceDataDefect) and raises(lambda: jt.read_attack_ids(wr('nor2', b'[1]\n')), jt.SourceDataDefect)
    res['attack_log_nested_record_id_not_used'] = jt.read_attack_ids(wr('nest', L(row(5)))) == ['r5']
    p = wr('lab.json', json.dumps({'g0_d0': {'y_secret': 7.77, 'n': {'a': float('nan'), 'b': [1, 2.5]}}, 'g1_d0': {'cct': 4242.5}}).encode())
    res['labels_keys_only'] = jt.read_labels_keys(p) == ['g0_d0', 'g1_d0']
    res['labels_list_toplevel_defect'] = raises(lambda: jt.read_labels_keys(wr('lab2.json', b'[1, 2]')), jt.SourceDataDefect)
    res['labels_dup_keys_listed'] = jt.read_labels_keys(wr('lab3.json', b'{"a": 1, "a": 2}')) == ['a', 'a']
    seen = []
    ptsf = wr('pts.json', json.dumps(dict(points=[dict(op_id='g0_d0', group_id=0, split='train', th=[1.0], V=[2.0], u=dict(x=1))])).encode())
    res['points_three_keys'] = jt.read_points(ptsf) == [('g0_d0', 0, 'train')]
    res['points_bad_item'] = (raises(lambda: jt.read_points(wr('p1.json', json.dumps(dict(points=['x'])).encode())), jt.SourceDataDefect)
                              and raises(lambda: jt.read_points(wr('p2.json', json.dumps(dict(points=[dict(op_id='g0_d0', group_id=0)])).encode())), jt.SourceDataDefect)
                              and raises(lambda: jt.read_points(wr('p3.json', json.dumps(dict(points=[dict(op_id='g0_d0', group_id='0', split='train')])).encode())), jt.SourceDataDefect)
                              and raises(lambda: jt.read_points(wr('p4.json', json.dumps(dict(nope=[])).encode())), jt.SourceDataDefect))
    gs = {0: 'train', 1: 'test', 2: 'train', 3: 'val'}
    res['select_groups'] = (jt.select_groups('all', gs) == [0, 1, 2, 3] and jt.select_groups('train', gs) == [0, 2] and jt.select_groups('3,0,3', gs) == [0, 3]
                            and raises(lambda: jt.select_groups('9', gs), jt.SourceDataDefect) and raises(lambda: jt.select_groups('x', gs), jt.SourceDataDefect) and raises(lambda: jt.select_groups(',', gs), jt.SourceDataDefect))
    ft = jt.FileTable(); i0 = ft.add('a/b', 'h' * 64, 'graph'); i1 = ft.add('a/c', 'g' * 64, 'loc'); i2 = ft.add('a/b', 'h' * 64, 'graph')
    res['file_table'] = bool(i0 == 0 and i1 == 1 and i2 == 0 and raises(lambda: ft.add('a/b', 'x' * 64, 'graph'), jt.ConsistencyDefect) and raises(lambda: ft.add('a/z', 'x' * 64, 'nokind'), jt.ConsistencyDefect))
    # rol ve anahtar zorlamasi
    pz = os.path.join(tmp, 'f.npz'); np.savez(pz, record_id=np.array(['a']), c=np.zeros((1, 3)), topology_id=np.array(['base']))
    rd = jt.Reader(tmp)
    r1 = raises(lambda: rd.log(pz, 'stat', 'test'), RuntimeError); r2 = raises(lambda: rd.log(pz, 'export', 'train'), RuntimeError); r3 = not raises(lambda: rd.log(pz, 'structural-check', 'test'), RuntimeError)
    r4 = raises(lambda: rd.npz(pz, 'train', ('c',), jt.ID_KEYS, sha(pz), 'x'), RuntimeError)
    r5 = raises(lambda: rd.npz(pz, 'test', ('record_id',), jt.ID_KEYS, 'y' * 64, 'x'), jt.LockMismatch); r6 = raises(lambda: rd.npz(pz, 'train', ('record_id',), jt.ID_KEYS, None, 'x'), jt.LockMismatch)
    del _REQ[:]; rd.npz(pz, 'test', ('record_id',), jt.ID_KEYS, sha(pz), 'x'); only = {k for n_, k in _REQ} == {'record_id'}
    e = rd.entries[-1]; r7 = e['role'] == 'structural-check' and e['split'] == 'test' and e['keys'] == ['record_id']
    r8 = raises(lambda: rd.bind(os.path.join(tmp, 'yok.npz'), 'structural-check', 'train', None, 'x', 'x'), jt.SourceDataDefect)
    res['role_and_key_guard'] = bool(r1 and r2 and r3 and r4 and r5 and r6 and only and r7 and r8)
    shutil.rmtree(tmp, ignore_errors=True)
    exp_cols = ['record_id', 'stage', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'parent_record_id', 'rec_file', 'rec_row', 'alog_file', 'alog_line', 'dsa_file', 'in_row_set',
                'graph_file', 'graph_row', 'loc_file', 'loc_row', 'strata_row', 'fp_file', 'fp_row']
    exp_dt = dict(record_id='U', stage='<U2', op_id='U', group_id='int64', split='<U5', pidx='int64', noise_id='int64', parent_record_id='U', rec_file='int32', rec_row='int64', alog_file='int32',
                  alog_line='int64', dsa_file='int32', in_row_set='bool', graph_file='int32', graph_row='int64', loc_file='int32', loc_row='int64', strata_row='int64', fp_file='int32', fp_row='int64')
    nd = lambda d: 'U' if d == 'U' else np.dtype(d).str
    res['literals_match_card'] = bool(list(jt.COLUMNS) == exp_cols and {c: nd(d) for c, d in jt.DTYPES.items()} == {c: nd(d) for c, d in exp_dt.items()}
                                      and jt.CARD_SHA == sha(os.path.join(REPO, jt.CARD_REL)) and jt.CARD_SHA.startswith('4209f6c0') and jt.SPLITS == ('train', 'val', 'cal', 'test') and jt.ROLE == 'structural-check'
                                      and jt.PER_GROUP == {'a': 120, 'b': 1080} and jt.EXPECTED_ROWS == {'a': 14400, 'b': 129600} and jt.EXPECTED_ROWSET == {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}
                                      and jt.EXPECTED_DESIGN == dict(dsa_ops=3100, dsa_rows_ge0={'a': 12400, 'b': 111600}, dsa_rows_neg={'a': 2000, 'b': 18000}) and jt.LABEL_KEYS_PER_FILE == 1550
                                      and jt.KINDS == ('dsa_labels', 'points', 'records_a', 'records_b', 'attack_log', 'graph', 'loc', 'strata', 'features_primary') and jt.FP_KEY == {'ieee14': 'topology_id', 'ieee39': 'record_id'}
                                      and jt.REC_KEYS_A == ('record_id', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'se_code') and jt.REC_KEYS_B == jt.REC_KEYS_A + ('parent_record_id', 'feasible')
                                      and jt.POINT_KEYS == ('op_id', 'group_id', 'split') and jt.CONST_KEYS == ('group_splits',) and jt.NOISE_K == (0, 1, 2, 3)
                                      and (jt.SourceDataDefect.exit_code, jt.ConsistencyDefect.exit_code, jt.LockMismatch.exit_code) == (3, 4, 5))
    for s in SYSTEMS:
        lay = jt.default_layout(s)
        res[f'default_layout_{s}'] = bool(lay['card_sha'] == jt.CARD_SHA and lay['expected_rowset'] == jt.EXPECTED_ROWSET[s] and all(os.path.exists(os.path.join(REPO, lay[k])) for k in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock', 'z1c_lock', 'z1b_lock', 'card')))
    res['default_layout_ieee39_uses_88d748d4_locks'] = '88d748d4' in jt.default_layout('ieee39')['sa_lock'] and 'Sa39_88d748d4' in jt.default_layout('ieee39')['sa_lock'] and '88d748d4' in jt.default_layout('ieee39')['sb_lock']
    return dict(ok=bool(all(res.values())), checks=res)

# ---------------------------------------------------------------- (2) sentetik: elle hesaplanmis beklenen tablo
def synthetic_main(work, system):
    root = os.path.join(work, f'syn_{system}'); lay, rows = build_repo(root, system); out = os.path.join(work, f'syn_{system}_out')
    del _REQ[:]
    loaded = []; real_load = jt.json.load; real_loads = jt.json.loads
    def spy_load(fp, *a, **kw):
        o = real_load(fp, *a, **kw)
        if kw.get('object_hook') is not None or kw.get('object_pairs_hook') is not None: loaded.append((kw.get('object_hook') is not None, o))
        return o
    lines = []
    def spy_loads(s, *a, **kw):
        o = real_loads(s, *a, **kw)
        if kw.get('object_pairs_hook') is not None: lines.append(o)
        return o
    jt.json.load = spy_load; jt.json.loads = spy_loads
    try: rep = run_quiet(lay, out, 'all')
    finally: jt.json.load = real_load; jt.json.loads = real_loads
    req = list(_REQ); res = {}
    z, files = load_out(out)
    exp = expected_table(rows, lay, files)
    res['table_equals_hand_computed'] = dict(ok=bool(arrays_equal_resolved(z, files, exp)), n_rows=len(exp['record_id']), columns_in_order=list(z.files) == list(jt.COLUMNS))
    # files.json: kesin kume, tur, SHA = kilit = disk
    exp_paths = {}
    for k in ('labels_main', 'labels_ext'): exp_paths[lay[k]] = 'dsa_labels'
    for k in ('points_main', 'points_ext'): exp_paths[lay[k]] = 'points'
    for s in 'ab':
        for g in GROUPS:
            exp_paths[rpath(lay, s, g)] = 'records_' + s; exp_paths[lay['graph_dir'] + f'/graph_records_s{s}_g{g}.npz'] = 'graph'; exp_paths[lay['loc_dir'] + f'/labels_loc_s{s}_g{g}.npz'] = 'loc'
            if s == 'b': exp_paths[lay['sb_dir'] + f'/attack_log_g{g}.jsonl'] = 'attack_log'
        exp_paths[lay['sa_dir' if s == 'a' else 'sb_dir'] + '/features_primary.npz'] = 'features_primary'
    exp_paths[lay['strata_dir'] + '/strata_ids.npz'] = 'strata'
    res['files_json'] = dict(ok=bool({f['path']: f['kind'] for f in files} == exp_paths and [f['index'] for f in files] == list(range(len(files))) and all(f['sha256'] == sha(os.path.join(root, f['path'])) for f in files)
                                 and all(set(f) == {'index', 'path', 'sha256', 'kind'} for f in files)), n_files=len(files))
    sraw = json.load(open(os.path.join(out, 'files.json'), encoding='utf-8'))
    res['files_json_envelope'] = dict(ok=bool(sraw['system'] == system and sraw['schema'] == 'join_files/1' and list(sraw) == sorted(sraw)))
    # dtype ozeti: etiket/olcum degeri tasiyan float sutunu yok
    res['no_float_columns'] = dict(ok=bool(all(z[c].dtype.kind in 'USiub' for c in z.files)))
    # sayimlar: bagimsiz
    cnt = Counter(); dsa_ops = {}
    for s in 'ab':
        for g in GROUPS:
            for r in rows[(s, g)]:
                key = (r['split'], 's' + s); cnt[key + ('n',)] += 1; cnt[key + ('rs',)] += int(kept(s, r))
                if r['op'] in LAB_MAIN + LAB_EXT: cnt[key + ('dsa',)] += 1; dsa_ops.setdefault(key, set()).add(r['op'])
    got = {(r[0], r[1]): r[2:] for r in rep['counts']['rows']}
    ok_counts = all(got[(sp, 's' + s)] == [cnt[(sp, 's' + s, 'n')], cnt[(sp, 's' + s, 'rs')], cnt[(sp, 's' + s, 'dsa')], len(dsa_ops.get((sp, 's' + s), ()))] for sp in jt.SPLITS for s in 'ab' if (sp, 's' + s) in got)
    res['counts_equal_independent'] = dict(ok=bool(ok_counts and sum(v[0] for v in got.values()) == len(exp['record_id']) and len(got) == 8), cells=len(got))
    tot = lambda f: {f'S-{s}': sum(1 for g in GROUPS for r in rows[(s, g)] if f(s, r)) for s in 'ab'}
    res['report_totals'] = dict(ok=bool(rep['rows'] == tot(lambda s, r: True) and rep['rows_in_row_set'] == tot(kept) and rep['rows_dsa_file_ge0'] == tot(lambda s, r: r['op'] in LAB_MAIN + LAB_EXT)
                                        and rep['rows_dsa_file_neg'] == tot(lambda s, r: r['op'] not in LAB_MAIN + LAB_EXT) and rep['n_dsa_op_ids'] == 6 and rep['points_union_n'] == 10 and rep['n_files'] == len(files)
                                        and rep['card_sha256'] == jt.CARD_SHA and rep['preconditions']['passed'] is True and rep['preconditions']['expected_counts_checked'] is True and rep['n_table_rows'] == len(exp['record_id'])))
    # erisim gunlugu
    log = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
    const_e = [e for e in log if e['path'].endswith('constants.json')]
    data = [e for e in log if e['role'] == 'structural-check' and not e['path'].endswith('constants.json')]
    mixed = [e for e in data if e['split'] == 'mixed']; per = [e for e in data if e['split'] != 'mixed']
    gsplit_of = lambda e: GROUPS[int(e['path'].rsplit('_g', 1)[1].split('.')[0])]
    mixed_paths = sorted(os.path.basename(e['path']) for e in mixed)
    res['access_log'] = dict(ok=bool(len(per) == 5 * 7 and all(e['split'] == gsplit_of(e) for e in per) and all(e['role'] == 'structural-check' for e in data)
                                      and mixed_paths == sorted(['labels.json', 'labels.json', 'points.json', 'points.json', 'strata_ids.npz', 'features_primary.npz', 'features_primary.npz'])
                                      and sum(e['role'] == 'lock' for e in log) == 6 and sum(e['role'] == 'constants' for e in log) == 0 and sum(e['role'] == 'card' for e in log) == 1
                                      and all(len(e['sha256']) == 64 for e in log) and len(log) == len(data) + 8 and len(const_e) == 1 and const_e[0]['role'] == 'structural-check' and const_e[0]['keys'] == ['group_splits'] and 'split' not in const_e[0]
                                      and all(e['keys'] == ['record_id'] for e in per if 'records_g' not in e['path']) and all(e['keys'] == sorted(jt.REC_KEYS_A) for e in per if 'static_a' in e['path'] and 'records_g' in e['path'])
                                      and all(e['keys'] == sorted(jt.REC_KEYS_B) for e in per if 'static_b' in e['path'] and 'records_g' in e['path'])
                                      and all(e['keys'] == [jt.FP_KEY[system]] for e in mixed if 'features_primary' in e['path']) and all(e['keys'] == ['record_id'] for e in mixed if 'strata' in e['path'])
                                      and all(e['keys'] == ['op_id'] for e in mixed if 'labels.json' in e['path']) and all(e['keys'] == sorted(jt.POINT_KEYS) for e in mixed if 'points.json' in e['path'])
                                      and {e['split'] for e in per} == set(jt.SPLITS)), n_entries=len(log))
    # anahtar casusu
    forbidden = {'z', 'z_clean', 'a', 'c', 'J', 'x_hat', 'h_true', 'seed_key', 'mask_true', 'attack_family', 'target_magnitude', 'x_node', 'y_target', 'mag_bin', 'sigma', 'r', 'r_N'}
    seen = sorted({k for n_, k in req}); allowed_all = set(jt.REC_KEYS_B) | {'topology_id'}
    ssa = [k for n_, k in req if 'static_a' in n_ and 'records_g' in n_]; ssb = [k for n_, k in req if 'static_b' in n_ and 'records_g' in n_]
    fpk = [k for n_, k in req if 'features_primary' in n_]; rid_only = [k for n_, k in req if any(t in n_ for t in ('graph_records', 'labels_loc', 'strata_ids'))]
    res['key_spy'] = dict(ok=bool(not (set(seen) & forbidden) and set(seen) <= allowed_all and set(ssa) == set(jt.REC_KEYS_A)
                                  and set(ssb) == set(jt.REC_KEYS_B) and set(fpk) == {jt.FP_KEY[system]} and len(fpk) == 2 and set(rid_only) == {'record_id'}
                                  and 'topology_id' not in set(ssa) | set(ssb)), keys_seen=seen)
    # json casuslari: labels ust duzey anahtar listesi; points ogeleri 3 anahtar; attack_log satirlari yalniz record_id
    lab_objs = [o for h, o in loaded if not h and isinstance(o, list)]
    pt_objs = [o for h, o in loaded if h and isinstance(o, dict) and 'points' in o]
    res['labels_values_discarded'] = dict(ok=bool(len(lab_objs) == 2 and all(all(isinstance(k, str) for k in o) for o in lab_objs) and sorted(sum(lab_objs, [])) == sorted(LAB_MAIN + LAB_EXT)))
    res['points_hook_keeps_three_keys'] = dict(ok=bool(len(pt_objs) == 2 and all(set(q) == {'op_id', 'group_id', 'split'} for o in pt_objs for q in o['points']) and sum(len(o['points']) for o in pt_objs) == 10))
    al_objs = [o for o in lines if isinstance(o, dict)]
    res['attack_log_only_record_id'] = dict(ok=bool(len(al_objs) == 5 * PER['b'] and all(set(o) == {'record_id'} for o in al_objs)))
    # sizinti: etiket/olcum izi cikti dosyalarinda yok; zaman damgasi yok
    txt = ''.join(open(os.path.join(out, f), encoding='utf-8').read() for f in ('report.json', 'manifest.json', 'access_log.jsonl', 'schema.json', 'files.json'))
    allstr = ' '.join(np.concatenate([z[c].astype(str) for c in z.files if z[c].dtype.kind == 'U']).tolist())
    res['no_leak_in_outputs'] = dict(ok=bool(not any(nd in txt for nd in NEEDLES) and not any(nd in allstr for nd in NEEDLES)))
    res['no_timestamps'] = dict(ok=bool(not any(k in txt for k in ('"t":', 'created', 'utc', 'locked_at', 'timestamp'))))
    # manifest
    man = json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8')); on_disk = sorted(f for f in os.listdir(out) if f != 'manifest.json')
    res['manifest_binds_files'] = dict(ok=bool(sorted(man['files']) == on_disk == ['access_log.jsonl', 'files.json', 'join_table.npz', 'report.json', 'schema.json'] and all(sha(os.path.join(out, f)) == h for f, h in man['files'].items())
                                               and man['code_sha256'] == sha(jt.__file__) and man['card_sha256'] == jt.CARD_SHA and man['groups_spec'] == 'all' and man['columns'] == list(jt.COLUMNS)
                                               and man['numpy'] == np.__version__ and isinstance(man['python'], str) and man['python'].count('.') >= 1 and len(man['locks']) == 6
                                               and man['access_log_entries'] == len(log) and man['n_table_rows'] == len(exp['record_id']) and man['constants_sha256'] == sha(os.path.join(root, lay['sb_dir'], 'constants.json'))
                                               and {k: len(v) for k, v in man['input_files'].items()} == {'dsa_labels': 2, 'points': 2, 'records_a': 5, 'records_b': 5, 'attack_log': 5, 'graph': 10, 'loc': 10, 'strata': 1, 'features_primary': 2}))
    # schema.json
    sc = json.load(open(os.path.join(out, 'schema.json'), encoding='utf-8')); text = json.dumps(sc, ensure_ascii=False)
    res['schema_content'] = dict(ok=bool([c['name'] for c in sc['columns']] == list(jt.COLUMNS) and [c['dtype'] for c in sc['columns']] == ['<U', '<U2', '<U', 'int64', '<U5', 'int64', 'int64', '<U', 'int32', 'int64', 'int32', 'int64', 'int32', 'bool',
                                                                                                                                       'int32', 'int64', 'int32', 'int64', 'int64', 'int32', 'int64']
                                  and sc['card_sha256'] == jt.CARD_SHA and sc['files_json_kinds'] == list(jt.KINDS) and 'int(op_id.split("_")[0][1:])' in sc['record_id_resolution']['rule'] and 'a:{op_id}:{k}' in sc['record_id_resolution']['rule']
                                  and 'b:{op_id}:{k}:{aile}' in sc['record_id_resolution']['rule'] and 'export_graph.py:203-207' in sc['record_id_resolution']['rule'] and len(sc['usage_notes']) == 3
                                  and 'model girdisi degildir' in sc['usage_notes'][0] and 'M1_MODELLEME_5_9.md' in sc['usage_notes'][0] and "G = 0'dir" in sc['usage_notes'][1] and 'M2-c' in sc['usage_notes'][2] and 'M-39' in sc['usage_notes'][2]
                                  and 'once' in sc['order_and_row_set']['order'] and sc['features_primary_mapping']['key'] == jt.FP_KEY[system]
                                  and (('kimlikle dogrulanmistir' in sc['features_primary_mapping']['note']) if system == 'ieee39' else ('kod ve yapiyla dogrulanmistir' in sc['features_primary_mapping']['note']))
                                  and all('missing' in c for c in sc['columns']) and sc['columns'][7]['missing'] == "S-a'da ''" and sc['columns'][12]['missing'] == 'degilse -1'))
    res['npz_allow_pickle_false'] = dict(ok=bool(all(z[k].dtype.kind != 'O' for k in z.files) and 'allow_pickle' not in z.files))
    return dict(ok=bool(all(v['ok'] for v in res.values())), checks=res), (root, lay, out)

def determinism_synthetic(work, ctx):
    root, lay, out1 = ctx; out2 = os.path.join(work, os.path.basename(out1) + '_2'); run_quiet(lay, out2, 'all')
    same = {f: open(os.path.join(out1, f), 'rb').read() == open(os.path.join(out2, f), 'rb').read() for f in sorted(os.listdir(out1))}
    npz_same = sha(os.path.join(out1, 'join_table.npz')) == sha(os.path.join(out2, 'join_table.npz'))
    return dict(ok=bool(all(same.values()) and npz_same and sorted(os.listdir(out1)) == sorted(os.listdir(out2))), bytes_equal=same, npz_sha_equal=bool(npz_same))

def crlf_equivalence(work, system):
    r1 = os.path.join(work, f'crlf_a_{system}'); r2 = os.path.join(work, f'crlf_b_{system}'); lay1, _ = build_repo(r1, system); lay2, _ = build_repo(r2, system, alog_crlf=True)
    o1 = os.path.join(work, f'crlf_a_out_{system}'); o2 = os.path.join(work, f'crlf_b_out_{system}'); run_quiet(lay1, o1, 'all'); run_quiet(lay2, o2, 'all')
    z1, f1 = load_out(o1); z2, f2 = load_out(o2)
    return dict(ok=bool(resolve(z1, f1) == resolve(z2, f2)))

# ---------------------------------------------------------------- (3) alt kume
def subset_tests(work, system):
    res = {}
    root = os.path.join(work, f'sub_{system}'); lay, rows = build_repo(root, system); R = lambda p: os.path.join(root, p)
    full_out = os.path.join(work, f'sub_{system}_full'); run_quiet(lay, full_out, 'all'); zf, ff = load_out(full_out)
    removed = []
    for g in GROUPS:
        if GROUPS[g] == 'train': continue
        for s in 'ab':
            for p in (rpath(lay, s, g), lay['graph_dir'] + f'/graph_records_s{s}_g{g}.npz', lay['loc_dir'] + f'/labels_loc_s{s}_g{g}.npz'):
                os.remove(R(p)); removed.append(p)
        os.remove(R(lay['sb_dir'] + f'/attack_log_g{g}.jsonl'))
    out = os.path.join(work, f'sub_{system}_out'); rep = run_quiet(lay, out, 'train'); z, f = load_out(out)
    al = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
    trn = lambda e: 'split' in e and e['split'] == 'train'
    res['subset_runs_without_nontrain_files'] = dict(ok=bool(set(z['split'].tolist()) == {'train'} and rep['group_ids'] == [0, 4] and len(z['record_id']) == 2 * (PER['a'] + PER['b'])))
    grp_e = [e for e in al if e.get('split') not in (None, 'mixed')]
    res['subset_opens_only_train_group_files'] = dict(ok=bool(all(e['split'] == 'train' for e in grp_e) and {int(e['path'].rsplit('_g', 1)[1].split('.')[0]) for e in grp_e} == {0, 4} and len(grp_e) == 14), n=len(grp_e))
    # satirlar tam kosuyla ayni cozumlenir (dosya dizinleri yola cevrilerek; strata_row/fp_row ofsetleri dahil)
    rf = resolve(zf, ff); rs = resolve(z, f); idx = [i for i, g in enumerate(rf['group_id']) if g in (0, 4)]
    res['subset_rows_equal_full_run_rows'] = dict(ok=bool(all([rf[c][i] for i in idx] == rs[c] for c in jt.COLUMNS)), n=len(idx))
    exp = expected_table(rows, lay, f, gids=(0, 4))
    res['subset_equals_hand_computed'] = dict(ok=bool(arrays_equal_resolved(z, f, exp)))
    # strata-sayimiyla ofset: strata'dan satir kumesi sayimi yanlis olursa durur
    def strata_wrong(sids): return [i for i in sids if not i.startswith('a:g1_d0')]
    rootb = os.path.join(work, f'sub_{system}_bad'); layb, _ = build_repo(rootb, system, strata_mut=strata_wrong)
    res['subset_unselected_group_strata_count_vs_feature_rows_defect'] = dict(ok=bool(raises(lambda: run_quiet(layb, os.path.join(work, 'sub_bad_out'), 'train'), jt.SourceDataDefect)))
    # secilen grubun strata blogu bozulursa (egitim grubu 0) durur
    def strata_drop0(sids): return [i for i in sids if not i.startswith('a:g0_d0:0')]
    rootc = os.path.join(work, f'sub_{system}_bad0'); layc, _ = build_repo(rootc, system, strata_mut=strata_drop0)
    res['subset_selected_group_strata_mismatch_defect'] = dict(ok=bool(raises(lambda: run_quiet(layc, os.path.join(work, 'sub_bad0_out'), '0,4'), jt.SourceDataDefect)))
    return dict(ok=bool(all(v['ok'] for v in res.values())), checks=res)

# ---------------------------------------------------------------- (4) durdurma
MSG = [('rid_noise', 'gurultu'), ('rid_prefix', ('record_id', 'strata ')), ('rid_', 'record_id'), ('op_id_field', 'op_id/group_id'), ('group_id_field', 'op_id/group_id'), ('record_split', 'split degeri'), ('op_not_in_points', 'points birlesiminde'),
       ('parent_', 'parent_record_id'), ('feasible_not', 'feasible'), ('duplicate_record_id_in_file', 'tekil'), ('rows_per_group', 'satir sayisi'), ('rows_total', 'beklenen satir'), ('rowset_total', 'satir kumesi sayilari'),
       ('design_dsa_ops', 'DSA anahtari'), ('design_dsa_rows', 'dsa_file'), ('attack_log_not_json', 'JSON'), ('attack_log_blank', 'JSON'), ('attack_log_no_record_id', 'record_id yok'), ('attack_log_', 'attack_log satir'),
       ('graph_', 'record_id dizisi'), ('loc_', 'record_id dizisi'), ('strata_within', 'strata record_id dizisi'), ('strata_', ('strata ', 'strata_ids.npz satir')), ('fp_key', 'eksik alanlar'), ('fp_topology_line', 'sabit degil'), ('fp_topology', 'sinifi'), ('fp_', 'features_primary '), ('points_duplicate', 'birden fazla'), ('points_group_id_vs', 'group_id op_id'),
       ('points_split', 'split'), ('points_item', 'points ogesi'), ('points_missing', 'points ogesi'), ('points_group_id_not', 'points ogesi'), ('labels_key_not', 'points.json birlesiminde yok'), ('labels_key_count', 'anahtar sayisi'),
       ('labels_files_overlap', 'ayrik'), ('constants_bad', 'bolme'), ('constants_group_splits', 'group_splits'), ('constants_key', 'tamsayi'), ('constants_group_missing', 'constants'), ('groups_unknown', 'grup'),
       ('groups_bad', 'gecersiz'), ('groups_empty', 'bos'), ('sha_', 'SHA baglayan kilitle'), ('card_', 'kart SHA'), ('lock_entry_missing', 'baglayan kilitte yok'), ('lock_wrong_value', 'SHA baglayan kilitle'),
       ('lock_run_dir', 'run_dir'), ('lock_graph_dir', 'graph_dir'), ('lock_z1c_dir', 'dir'), ('lock_z1b_dir', 'dir'), ('lock_z1c_package', 'paket'), ('lock_z1b_package', 'paket'), ('lock_z1c_system', 'paket/sistem'),
       ('lock_z1b_system', 'paket/sistem'), ('lock_z1c_lock_files', 'lock_files'), ('lock_z1b_lock_files', ('lock_files', 'Z1c kilidi SHA')), ('lock_g_sb', 'G kilidindeki'), ('lock_chain_unrefreshed', 'lock_files'), ('lock_file_missing', 'kilit yok'),
       ('lock_not_json', 'JSON'), ('consistency_dtype', 'dtype'), ('consistency_unknown', 'dosya turu')]
def msg_fragment(name):
    for pre, frag in MSG:
        if name.startswith(pre): return frag
    return None

def expect_fail(work, name, exc, system='ieee14', groups='all', patch=None, **kw):
    root = os.path.join(work, 'f_' + name); lay, rows = build_repo(root, system, **kw); out = os.path.join(work, 'f_' + name + '_out')
    h1 = tree_hashes(root)
    with patched(**(patch or {})):
        try: run_quiet(lay, out, groups); got = None; msg = ''
        except jt.JoinDefect as e: got = type(e); msg = str(e).replace(root, '')
    frag = msg_fragment(name)
    return dict(ok=bool(got is exc and not os.path.exists(out) and tree_hashes(root) == h1 and (frag is None or any(f_ in msg for f_ in ((frag,) if isinstance(frag, str) else frag)))), raised=(got.__name__ if got else None), expected=exc.__name__, out_exists=os.path.exists(out), message=msg, fragment=frag)

def stop_tests(work):
    S, C, L = jt.SourceDataDefect, jt.ConsistencyDefect, jt.LockMismatch; res = {}
    def mut(stage, gid, i, **kw):
        def f(rows): rows[(stage, gid)][i].update(kw)
        return f
    for system in SYSTEMS:
        sfx = '' if system == 'ieee14' else '_39'
        T = lambda nm, exc, **kw: res.__setitem__(nm + sfx, expect_fail(work, nm + sfx, exc, system=system, **kw))
        # --- kayit kimligi ve alanlari (cikis 3) — egitim ve egitim disi (sentetik) gruplarda
        for g in (0, 1, 2, 3):
            T(f'rid_format_a_g{g}', S, rows_mut=mut('a', g, 0, rid=f'a:g{g}_d0:0:C1'))
            T(f'rid_format_b_g{g}', S, rows_mut=mut('b', g, 0, rid=f'b:g{g}_d0:0'))
            T(f'rid_noise_k_g{g}', S, rows_mut=mut('a', g, 2, rid=f'a:g{g}_d1:7'))
            T(f'rid_family_unknown_g{g}', S, rows_mut=mut('b', g, 1, rid=f'b:g{g}_d0:0:Z9'))
            T(f'rid_prefix_g{g}', S, rows_mut=mut('b', g, 3, rid=f'a:g{g}_d0:1:C1'))
            T(f'op_id_field_mismatch_g{g}', S, rows_mut=mut('a', g, 1, op_field=f'g{g}_d9'))
            T(f'group_id_field_mismatch_g{g}', S, rows_mut=mut('b', g, 1, gid_field=9))
            T(f'record_split_vs_constants_g{g}', S, rows_mut=mut('a', g, 0, split_field='train' if GROUPS[g] != 'train' else 'test'))
            T(f'op_not_in_points_g{g}', S, rows_mut=lambda rows, g=g: [rows[(s, g)][0].update(op=f'g{g}_d7', rid=rows[(s, g)][0]['rid'].replace('_d0', '_d7')) for s in 'ab'])
            T(f'parent_not_in_S_a_g{g}', S, rows_mut=mut('b', g, 0, parent=f'a:g{g}_d0:3'))
            T(f'parent_other_group_not_selected_g{g}', S, rows_mut=mut('b', g, 4, parent='a:g99_d0:0'))
            T(f'feasible_not_binary_g{g}', S, rows_mut=mut('b', g, 0, feasible=2))
        def dup(rows): rows[('b', 0)][1]['rid'] = rows[('b', 0)][0]['rid']
        T('duplicate_record_id_in_file', S, rows_mut=dup)
        T('record_id_collision_across_groups_any_check', S, rows_mut=mut('a', 4, 0, rid='a:g0_d0:0'))
        T('rows_per_group_mismatch', S, lay_mut=lambda lay: lay.update(per_group={'a': 5, 'b': 12}))
        T('rows_per_group_mismatch_b', S, lay_mut=lambda lay: lay.update(per_group={'a': 4, 'b': 13}))
        T('rows_total_mismatch_all', S, lay_mut=lambda lay: lay.update(expected_rows={'a': 1, 'b': 1}))
        T('rowset_total_mismatch_all', S, lay_mut=lambda lay: lay.update(expected_rowset={'a': 1, 'b': 1}))
        T('design_dsa_ops_mismatch_all', S, lay_mut=lambda lay: lay.update(expected_design=dict(dsa_ops=7, dsa_rows_ge0={'a': 1, 'b': 1}, dsa_rows_neg={'a': 1, 'b': 1})))
        T('design_dsa_rows_mismatch_all', S, lay_mut=lambda lay: lay.update(expected_design=dict(dsa_ops=6, dsa_rows_ge0={'a': 1, 'b': 1}, dsa_rows_neg={'a': 1, 'b': 1})))
        # --- attack_log (satir i = kayit satiri i)
        def swap_lines(al): al[1][0], al[1][1] = al[1][1], al[1][0]
        T('attack_log_order_mismatch_test_group', S, alog_mut=swap_lines)
        def swap0(al): al[0][0], al[0][1] = al[0][1], al[0][0]
        T('attack_log_order_mismatch_train_group', S, alog_mut=swap0)
        T('attack_log_line_missing', S, alog_mut=lambda al: al[2].pop())
        T('attack_log_extra_line', S, alog_mut=lambda al: al[3].append(al[3][0]))
        T('attack_log_value_mismatch', S, alog_mut=lambda al: al[4].__setitem__(0, json.dumps(dict(record_id='b:g4_d0:0:XX'))))
        T('attack_log_not_json', S, alog_mut=lambda al: al[0].__setitem__(2, '{"record_id": '))
        T('attack_log_blank_line', S, alog_mut=lambda al: al[0].insert(1, ''))
        T('attack_log_no_record_id', S, alog_mut=lambda al: al[1].__setitem__(0, json.dumps(dict(family='C1'))))
        # --- graf, yerellestirme, katman, ozellik dizileri
        for g in (0, 1):
            T(f'graph_order_mismatch_g{g}', S, graph_mut=lambda gr, g=g: gr.__setitem__(('b', g), gr[('b', g)][::-1].copy()))
            T(f'loc_order_mismatch_g{g}', S, loc_mut=lambda lc, g=g: lc.__setitem__(('a', g), lc[('a', g)][::-1].copy()))
            T(f'graph_row_count_g{g}', S, graph_mut=lambda gr, g=g: gr.__setitem__(('a', g), gr[('a', g)][:-1].copy()))
            T(f'loc_value_mismatch_g{g}', S, loc_mut=lambda lc, g=g: lc.__setitem__(('b', g), np.array(lc[('b', g)].tolist()[:-1] + ['b:g%d_d0:0:ZZ' % g])))
        T('strata_order_mismatch', S, strata_mut=lambda s: s[:2] + s[2:4][::-1] + s[4:])
        T('strata_within_group_swap', S, strata_mut=lambda s: [s[1], s[0]] + s[2:])
        T('strata_within_group_value_mismatch', S, strata_mut=lambda s: ['a:g0_d9:0'] + s[1:])
        T('strata_group_order_defect', S, strata_mut=lambda s: s[::-1])
        T('strata_row_count_mismatch', S, strata_mut=lambda s: s[:-1])
        T('strata_extra_row', S, strata_mut=lambda s: s + ['b:g2_d0:0:C1'])
        T('strata_invalid_id', S, strata_mut=lambda s: s[:1] + ['junk'] + s[2:])
        T('strata_unknown_group', S, strata_mut=lambda s: s + ['b:g77_d0:0:C1'])
        if system == 'ieee39':
            T('fp_record_id_mismatch_a', S, fp_mut=lambda d: d['a'].update(record_id=d['a']['record_id'][::-1].copy()))
            T('fp_record_id_mismatch_b', S, fp_mut=lambda d: d['b'].update(record_id=np.array(d['b']['record_id'].tolist()[:-1] + ['b:g4_d1:1:ZZ'])))
        else:
            T('fp_topology_mismatch_a', S, fp_mut=lambda d: d['a'].update(topology_id=np.array(['n1:Other'] + d['a']['topology_id'].tolist()[1:])))
            T('fp_topology_mismatch_b', S, fp_mut=lambda d: d['b'].update(topology_id=d['b']['topology_id'][::-1].copy()))
            def swap_cls(d):
                t = d['a']['topology_id'].tolist(); i0 = t.index('base'); i1 = next(i for i, v in enumerate(t) if v != 'base'); t[i0], t[i1] = t[i1], t[i0]; d['a'].update(topology_id=np.array(t))
            T('fp_topology_class_swap', S, fp_mut=swap_cls)
            def setfirst_n1(d, val):
                t = d['a']['topology_id'].tolist(); i1 = next(i for i, v in enumerate(t) if v != 'base'); t[i1] = val; d['a'].update(topology_id=np.array(t))
            T('fp_topology_missing_n1_prefix', S, fp_mut=lambda d: setfirst_n1(d, 'Line_3'))
            T('fp_topology_n1_prefix_only', S, fp_mut=lambda d: setfirst_n1(d, 'n1:'))
            T('fp_topology_line_change_within_op', S, fp_mut=lambda d: setfirst_n1(d, 'n1:Line_9'))
            T('fp_topology_line_change_across_stage', S, fp_mut=lambda d: d['b'].update(topology_id=np.array([('n1:Line_9' if v != 'base' else v) for v in d['b']['topology_id'].tolist()])))
            T('fp_topology_base_for_n1_op_all', S, fp_mut=lambda d: d['a'].update(topology_id=np.array(['base'] * len(d['a']['topology_id']))))
        T('fp_row_count_less_a', S, fp_mut=lambda d: d['a'].update(**{k: v[:-1] for k, v in d['a'].items()}))
        T('fp_row_count_more_b', S, fp_mut=lambda d: d['b'].update(**{k: np.concatenate([v, v[-1:]]) for k, v in d['b'].items()}))
        T('fp_key_missing', S, fp_mut=lambda d: d['a'].pop('record_id' if system == 'ieee39' else 'topology_id'))
        # --- points / labels / constants
        T('points_duplicate_across_files', S, pts_mut=lambda pm, pe: pe.append(dict(pm[0])))
        T('points_duplicate_within_file', S, pts_mut=lambda pm, pe: pm.append(dict(pm[0])))
        T('points_group_id_vs_op_id', S, pts_mut=lambda pm, pe: pm[0].update(group_id=3))
        T('points_split_vs_constants', S, pts_mut=lambda pm, pe: pe[0].update(split='train'))
        T('points_split_vs_constants_test', S, pts_mut=lambda pm, pe: [q.update(split='cal') for q in pm if q['group_id'] == 1])
        T('points_item_not_dict', S, pts_mut=lambda pm, pe: pm.__setitem__(0, 'g0_d0'))
        T('points_missing_split', S, pts_mut=lambda pm, pe: pm[0].pop('split'))
        T('points_group_id_not_int', S, pts_mut=lambda pm, pe: pm[1].update(group_id='0'))
        T('labels_key_not_in_points', S, lab_mut=lambda lm, le: (lm.pop('g0_d0'), lm.update({'g0_d9': {}})))
        T('labels_key_count_mismatch', S, lab_mut=lambda lm, le: le.pop('g4_d1_n11'))
        T('labels_files_overlap', S, lab_mut=lambda lm, le: (le.pop('g4_d1_n11'), le.update({'g0_d0': {}})))
        T('constants_bad_split_value', S, const_mut=lambda c: c['group_splits'].update({'0': 'dev'}))
        T('constants_group_splits_missing', S, const_mut=lambda c: c.pop('group_splits'))
        T('constants_key_not_int', S, const_mut=lambda c: c['group_splits'].update({'x': 'train'}))
        T('constants_group_missing_for_points', S, const_mut=lambda c: c['group_splits'].pop('3'))
        T('groups_unknown_group', S, groups='0,77')
        T('groups_bad_spec', S, groups='x')
        T('groups_empty_spec', S, groups=',')
        # --- kilit / SHA uyusmazliklari (cikis 5)
        def retamper(path_fn):
            def f(lay, R):
                p = R(path_fn(lay)); d = dict(np.load(p, allow_pickle=False)); d['extra'] = np.arange(3); np.savez(p, **d)
            return f
        def apptam(path_fn):
            def f(lay, R): open(R(path_fn(lay)), 'a').write(' ')
            return f
        for st in 'ab':
            for g in (0, 1, 2):
                T(f'sha_records_{st}_g{g}', L, tamper=retamper(lambda lay, st=st, g=g: rpath(lay, st, g)))
        for g in (0, 1):
            T(f'sha_attack_log_g{g}', L, tamper=apptam(lambda lay, g=g: lay['sb_dir'] + f'/attack_log_g{g}.jsonl'))
            T(f'sha_graph_g{g}', L, tamper=retamper(lambda lay, g=g: lay['graph_dir'] + f'/graph_records_sb_g{g}.npz'))
            T(f'sha_loc_g{g}', L, tamper=retamper(lambda lay, g=g: lay['loc_dir'] + f'/labels_loc_sa_g{g}.npz'))
        T('sha_strata', L, tamper=retamper(lambda lay: lay['strata_dir'] + '/strata_ids.npz'))
        T('sha_fp_a', L, tamper=retamper(lambda lay: lay['sa_dir'] + '/features_primary.npz'))
        T('sha_fp_b', L, tamper=retamper(lambda lay: lay['sb_dir'] + '/features_primary.npz'))
        T('sha_labels_main', L, tamper=apptam(lambda lay: lay['labels_main']))
        T('sha_labels_ext', L, tamper=apptam(lambda lay: lay['labels_ext']))
        T('sha_points_main', L, tamper=apptam(lambda lay: lay['points_main']))
        T('sha_points_ext', L, tamper=apptam(lambda lay: lay['points_ext']))
        T('sha_constants', L, tamper=apptam(lambda lay: lay['sb_dir'] + '/constants.json'))
        T('card_sha_mismatch', L, card_sha='0' * 64)
        T('card_file_tampered', L, tamper=apptam(lambda lay: jt.CARD_REL))
        def lockdel(lk, field, key):
            def f(lay, R):
                p = R(lay[lk]); o = json.load(open(p)); del o[field][key]; json.dump(o, open(p, 'w'))
            return f
        T('lock_entry_missing_records_a', L, lock_mut=lockdel('sa_lock', 'static_a_files', 'records_g1.npz'))
        T('lock_entry_missing_records_b', L, lock_mut=lockdel('sb_lock', 'static_b_files', 'records_g0.npz'))
        T('lock_entry_missing_attack_log', L, lock_mut=lockdel('sb_lock', 'static_b_files', 'attack_log_g2.jsonl'))
        T('lock_entry_missing_fp_a', L, lock_mut=lockdel('sa_lock', 'static_a_files', 'features_primary.npz'))
        T('lock_entry_missing_fp_b', L, lock_mut=lockdel('sb_lock', 'static_b_files', 'features_primary.npz'))
        T('lock_entry_missing_constants', L, lock_mut=lockdel('sb_lock', 'static_b_files', 'constants.json'))
        T('lock_entry_missing_graph', L, lock_mut=lockdel('g_lock', 'graph_files', 'graph_records_sa_g3.npz'))
        T('lock_entry_missing_loc', L, lock_mut=lockdel('z1c_lock', 'files', 'labels_loc_sb_g4.npz'))
        T('lock_entry_missing_strata', L, lock_mut=lockdel('z1b_lock', 'files', 'strata_ids.npz'))
        def rootdel(key):
            def f(lay, R):
                p = R(lay['root_lock']); o = json.load(open(p)); del o['sha256'][lay[key]]; json.dump(o, open(p, 'w'))
            return f
        T('lock_entry_missing_labels', L, lock_mut=rootdel('labels_ext'))
        T('lock_entry_missing_points', L, lock_mut=rootdel('points_main'))
        def lockset(lk, field, key, val):
            def f(lay, R):
                p = R(lay[lk]); o = json.load(open(p)); (o[field] if field else o)[key] = val; json.dump(o, open(p, 'w'))
            return f
        T('lock_wrong_value_records_a', L, lock_mut=lockset('sa_lock', 'static_a_files', 'records_g0.npz', '1' * 64))
        T('lock_wrong_value_loc', L, lock_mut=lockset('z1c_lock', 'files', 'labels_loc_sa_g2.npz', '2' * 64))
        T('lock_wrong_value_strata', L, lock_mut=lockset('z1b_lock', 'files', 'strata_ids.npz', '3' * 64))
        T('lock_run_dir_sa', L, lock_mut=lockset('sa_lock', None, 'run_dir', 'runs/baska'))
        T('lock_run_dir_sb', L, lock_mut=lockset('sb_lock', None, 'run_dir', 'runs/baska'))
        T('lock_graph_dir', L, lock_mut=lockset('g_lock', None, 'graph_dir', 'runs/baska'))
        T('lock_z1c_dir', L, lock_mut=lockset('z1c_lock', None, 'dir', 'runs/baska'))
        T('lock_z1b_dir', L, lock_mut=lockset('z1b_lock', None, 'dir', 'runs/baska'))
        T('lock_z1c_package', L, lock_mut=lockset('z1c_lock', None, 'package', 'Z1a'))
        T('lock_z1b_package', L, lock_mut=lockset('z1b_lock', None, 'package', 'Z1c'))
        T('lock_z1c_system', L, lock_mut=lockset('z1c_lock', None, 'system', 'ieee39' if system == 'ieee14' else 'ieee14'))
        T('lock_z1b_system', L, lock_mut=lockset('z1b_lock', None, 'system', 'ieee39' if system == 'ieee14' else 'ieee14'))
        def norefresh(f): f.norefresh = True; return f
        T('lock_z1c_lock_files_mismatch', L, lock_mut=norefresh(lambda lay, R: lockset('z1c_lock', 'lock_files', lay['sb_lock'], '5' * 64)(lay, R)))
        T('lock_z1b_lock_files_mismatch', L, lock_mut=norefresh(lambda lay, R: lockset('z1b_lock', 'lock_files', lay['z1c_lock'], '6' * 64)(lay, R)))
        T('lock_z1b_lock_files_root_mismatch', L, lock_mut=norefresh(lambda lay, R: lockset('z1b_lock', 'lock_files', lay['root_lock'], '8' * 64)(lay, R)))
        T('lock_g_sb_lock_sha', L, lock_mut=norefresh(lambda lay, R: (lockset('g_lock', None, 'sb_lock_sha', '7' * 64)(lay, R), refresh_chain(lay, R, fix_g=False))))
        T('lock_chain_unrefreshed_root_edit', L, lock_mut=norefresh(rootdel('labels_ext')))
        for lk in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock', 'z1c_lock', 'z1b_lock'):
            T(f'lock_file_missing_{lk}', L, tamper=lambda lay, R, lk=lk: os.remove(R(lay[lk])))
        T('lock_not_json', L, tamper=lambda lay, R: open(R(lay['sa_lock']), 'w').write('nope'))
        # --- ic tutarlilik (cikis 4): yamali kod yollari
        T('consistency_dtype_group_id', C, patch=dict(DTYPES=dict(jt.DTYPES, group_id=np.int32)))
        T('consistency_dtype_in_row_set', C, patch=dict(DTYPES=dict(jt.DTYPES, in_row_set=np.int8)))
        T('consistency_unknown_kind', C, patch=dict(KINDS=('points',)))
    res = {k: v for k, v in res.items() if v is not None}
    # --- hicbir sey yazilmadi: depo agaci ve --out (expect_fail zaten sinar); acik bir ornek
    return dict(ok=bool(all(v['ok'] for v in res.values())), n=len(res), checks=res)

# ---------------------------------------------------------------- yazma guvenligi ve CLI cikis kodlari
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
    for nm in ('sa_dir', 'sb_dir', 'graph_dir', 'loc_dir', 'strata_dir'): res['under_' + nm] = refuses(os.path.join(root, lay[nm], 'sub'))
    res['under_labels_dir'] = refuses(os.path.join(root, os.path.dirname(lay['labels_main']), 'sub'))
    res['equal_source_dir'] = refuses(os.path.join(root, lay['sb_dir'])); res['repo_root'] = refuses(root); res['repo_parent'] = refuses(os.path.dirname(root))
    f = os.path.join(work, 'safe_file'); open(f, 'w').write('x'); res['out_is_file'] = refuses(f) and open(f).read() == 'x'
    h1 = tree_hashes(root); out_ok = os.path.join(work, 'safe_ok'); run_quiet(lay, out_ok, 'all'); res['sources_unchanged'] = (tree_hashes(root) == h1)
    res['second_run_same_out_refused'] = refuses(out_ok) and sorted(os.listdir(out_ok)) == ['access_log.jsonl', 'files.json', 'join_table.npz', 'manifest.json', 'report.json', 'schema.json']
    res['existing_out_refused_before_any_read'] = False
    with patched(file_sha=lambda p: (_ for _ in ()).throw(RuntimeError('okuma'))):
        try: run_quiet(lay, out_ok, 'all')
        except SystemExit: res['existing_out_refused_before_any_read'] = True
        except Exception: pass
    def cli(lay_, out, patch=None, groups='all'):
        buf_o, buf_e = io.StringIO(), io.StringIO()
        with patched(default_layout=lambda system, repo=None: lay_, **(patch or {})), contextlib.redirect_stdout(buf_o), contextlib.redirect_stderr(buf_e):
            try: code = jt.main(['--system', 'ieee14', '--out', out, '--groups', groups])
            except SystemExit as se_: code = ('SystemExit', str(se_.code)[:40])
        return code, buf_o.getvalue(), buf_e.getvalue()
    root2 = os.path.join(work, 'cli0'); lay0, _ = build_repo(root2); o0 = os.path.join(work, 'cli0_out')
    c0 = cli(lay0, o0); res['cli_exit_0'] = bool(c0[0] == 0 and os.path.exists(os.path.join(o0, 'manifest.json')) and json.loads(c0[1].strip().splitlines()[-1])['n_table_rows'] == 5 * (PER['a'] + PER['b']))
    c0b = cli(lay0, o0); res['cli_existing_out_refused'] = isinstance(c0b[0], tuple) and c0b[0][0] == 'SystemExit'
    root3 = os.path.join(work, 'cli3'); lay3, _ = build_repo(root3, rows_mut=lambda rows: rows[('b', 1)][0].update(feasible=2)); c3 = cli(lay3, os.path.join(work, 'cli3_out'))
    res['cli_exit_3_source_defect'] = bool(c3[0] == 3 and 'SourceDataDefect' in c3[2] and not os.path.exists(os.path.join(work, 'cli3_out')))
    root5 = os.path.join(work, 'cli5'); lay5, _ = build_repo(root5, card_sha='0' * 64); c5 = cli(lay5, os.path.join(work, 'cli5_out'))
    res['cli_exit_5_lock_mismatch'] = bool(c5[0] == 5 and 'LockMismatch' in c5[2] and not os.path.exists(os.path.join(work, 'cli5_out')))
    root4 = os.path.join(work, 'cli4'); lay4, _ = build_repo(root4); c4 = cli(lay4, os.path.join(work, 'cli4_out'), patch=dict(DTYPES=dict(jt.DTYPES, group_id=np.int32)))
    res['cli_exit_4_consistency'] = bool(c4[0] == 4 and 'ConsistencyDefect' in c4[2] and not os.path.exists(os.path.join(work, 'cli4_out')))
    root6 = os.path.join(work, 'cli6'); lay6, _ = build_repo(root6, lab_mut=lambda lm, le: lm.update({'g0_d9': {'cct': 4242.5}}))
    c6 = cli(lay6, os.path.join(work, 'cli6_out')); res['error_message_has_no_label_value'] = bool(c6[0] == 3 and '4242' not in c6[2])
    return dict(ok=bool(all(res.values())), checks={k: bool(v) for k, v in res.items()})

# ---------------------------------------------------------------- (5) gercek veri (yalniz egitim)
def real_tests(work, n_groups=3):
    out_all = {}
    for system in SYSTEMS:
        lay = jt.default_layout(system); R = lambda p: os.path.join(REPO, p)
        consts = json.load(open(R(lay['sb_dir']) + '/constants.json', encoding='utf-8'))
        gs = {int(k): v for k, v in consts['group_splits'].items()}; del consts
        pick = sorted(g for g, s in gs.items() if s == 'train')[:n_groups]; spec = ','.join(map(str, pick))
        assert all(gs[g] == 'train' for g in pick)
        out = os.path.join(work, f'real_{system}'); del _REQ[:]
        rep = run_quiet(lay, out, spec); req = list(_REQ); res = {}
        z, files = load_out(out); ix = {f['path']: f['index'] for f in files}
        # --- bagimsiz yeniden hesap (yalniz secilen egitim gruplari)
        sids = np.load(R(lay['strata_dir']) + '/strata_ids.npz', allow_pickle=False)['record_id'].tolist(); spos = {r: i for i, r in enumerate(sids)}
        fpk = jt.FP_KEY[system]
        fpv = {s: np.load(R(lay['sa_dir' if s == 'a' else 'sb_dir']) + '/features_primary.npz', allow_pickle=False)[fpk].tolist() for s in 'ab'}
        fpos = {s: ({r: i for i, r in enumerate(fpv[s])} if system == 'ieee39' else None) for s in 'ab'}
        labk = {}
        for nm, kk in (('labels_main', 'labels_main'), ('labels_ext', 'labels_ext')):
            for k in json.load(open(R(lay[nm]), encoding='utf-8'), object_pairs_hook=lambda ps: [k for k, _ in ps]): labk[k] = R(lay[nm])
        cstage = {s: Counter() for s in 'ab'}
        for r in sids: cstage[r[0]][int(r.split(':')[1].split('_')[0][1:])] += 1
        exp = {c: [] for c in jt.COLUMNS}; ok_rows = True; topo_ok = True; topo_of_op = {}
        for s in 'ab':
            for g in pick:
                d = np.load(R(lay['sa_dir' if s == 'a' else 'sb_dir']) + f'/records_g{g}.npz', allow_pickle=False)
                K = jt.REC_KEYS_A if s == 'a' else jt.REC_KEYS_B
                D = {k: d[k].tolist() for k in K}
                al = []
                if s == 'b':
                    for ln in open(R(lay['sb_dir']) + f'/attack_log_g{g}.jsonl', encoding='utf-8'): al.append(json.loads(ln, object_pairs_hook=lambda ps: {k_: v_ for k_, v_ in ps if k_ == 'record_id'})['record_id'])
                    ok_rows &= al == D['record_id']
                rank = 0; fp_base = sum(v for gg, v in cstage[s].items() if gg < g)
                for i in range(len(D['record_id'])):
                    k = D['se_code'][i] == 'ok' and (s == 'a' or D['feasible'][i] == 1)
                    exp['record_id'].append(D['record_id'][i]); exp['stage'].append('s' + s); exp['op_id'].append(D['op_id'][i]); exp['group_id'].append(g); exp['split'].append(D['split'][i])
                    exp['pidx'].append(D['pidx'][i]); exp['noise_id'].append(D['noise_id'][i]); exp['parent_record_id'].append(D['parent_record_id'][i] if s == 'b' else '')
                    exp['rec_file'].append(ix[lay['sa_dir' if s == 'a' else 'sb_dir'] + f'/records_g{g}.npz']); exp['rec_row'].append(i)
                    exp['alog_file'].append(ix[lay['sb_dir'] + f'/attack_log_g{g}.jsonl'] if s == 'b' else -1); exp['alog_line'].append(i if s == 'b' else -1)
                    exp['dsa_file'].append(ix[os.path.relpath(labk[D['op_id'][i]], REPO).replace(os.sep, '/')] if D['op_id'][i] in labk else -1); exp['in_row_set'].append(bool(k))
                    exp['graph_file'].append(ix[lay['graph_dir'] + f'/graph_records_s{s}_g{g}.npz'] if k else -1); exp['graph_row'].append(rank if k else -1)
                    exp['loc_file'].append(ix[lay['loc_dir'] + f'/labels_loc_s{s}_g{g}.npz'] if k else -1); exp['loc_row'].append(rank if k else -1)
                    exp['strata_row'].append(spos[D['record_id'][i]] if k else -1)
                    exp['fp_file'].append(ix[lay['sa_dir' if s == 'a' else 'sb_dir'] + '/features_primary.npz'] if k else -1)
                    fr = (fpos[s][D['record_id'][i]] if system == 'ieee39' else fp_base + rank) if k else -1
                    exp['fp_row'].append(fr)
                    if k and system == 'ieee14':       # topoloji sinifi vekili (kayit topology_id OKUNMAZ): base <=> N-1 degil; n1 icin 'n1:' + ad; op_id ici/asamalar arasi sabitlik
                        v = fpv[s][fr]; n1 = re.fullmatch(r'g[0-9]+_d[0-9]+_n1[0-9]+', D['op_id'][i]) is not None
                        topo_ok &= ((v == 'base') != n1) and (not n1 or (v.startswith('n1:') and len(v) > 3)) and topo_of_op.setdefault(D['op_id'][i], v) == v
                    rank += int(k)
        res['table_equals_independent_recomputation'] = dict(ok=bool(arrays_equal_resolved(z, files, exp) and ok_rows), n_rows=len(exp['record_id']), groups=pick)
        res['fp_topology_proxy_ieee14'] = dict(ok=bool(topo_ok), n_ops=len(topo_of_op)) if system == 'ieee14' else dict(ok=True, note='IEEE39: record_id esitligi tabloda')
        res['group_ids_train_only'] = dict(ok=bool(set(z['split'].tolist()) == {'train'} and sorted(set(z['group_id'].tolist())) == pick))
        # files.json: SHA = kilit = disk
        lk = {}
        for nm in ('sa_lock', 'sb_lock', 'g_lock', 'z1c_lock', 'z1b_lock', 'root_lock'): lk[nm] = json.load(open(R(lay[nm]), encoding='utf-8'))
        res['files_json_sha_equals_lock_and_disk'] = dict(ok=bool(all(f['sha256'] == sha(R(f['path'])) for f in files) and len(files) == 7 + 7 * len(pick)
                                                                  and all(f['sha256'] == lk['root_lock']['sha256'][f['path']] for f in files if f['kind'] in ('dsa_labels', 'points'))
                                                                  and all(f['sha256'] == lk['g_lock']['graph_files'][os.path.basename(f['path'])] for f in files if f['kind'] == 'graph')
                                                                  and all(f['sha256'] == lk['z1c_lock']['files'][os.path.basename(f['path'])] for f in files if f['kind'] == 'loc')
                                                                  and all(f['sha256'] == lk['z1b_lock']['files']['strata_ids.npz'] for f in files if f['kind'] == 'strata')), n_files=len(files))
        al = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
        npze = [e for e in al if e['path'].endswith('.npz') or e['path'].endswith('.jsonl')]
        grp = [e for e in npze if 'split' in e and e['split'] != 'mixed']; mixed = [e for e in al if e.get('split') == 'mixed']
        gid_of = lambda e: int(e['path'].rsplit('_g', 1)[1].split('.')[0])
        non_train = {g for g, s in gs.items() if s != 'train'}
        res['access_log_train_only_and_roles'] = dict(ok=bool(all(e['split'] == 'train' and e['role'] == 'structural-check' for e in grp) and {gid_of(e) for e in grp} == set(pick) and not ({gid_of(e) for e in grp} & non_train)
                                                              and len(grp) == 7 * len(pick) and sorted(os.path.basename(e['path']) for e in mixed) == sorted(['labels.json', 'labels.json', 'points.json', 'points.json', 'strata_ids.npz', 'features_primary.npz', 'features_primary.npz'])
                                                              and all(e['role'] == 'structural-check' for e in mixed) and sum(e['role'] == 'lock' for e in al) == 6 and sum(e['path'].endswith('constants.json') and e['role'] == 'structural-check' and 'split' not in e for e in al) == 1 and sum(e['role'] == 'constants' for e in al) == 0 and sum(e['role'] == 'card' for e in al) == 1))
        seen = sorted({k for n_, k in req}); forbidden = {'z', 'sigma', 'z_clean', 'a', 'x_true', 'h_true', 'x_target', 'x_hat', 'r', 'r_N', 'J', 'c', 'mask_avail', 'mask_access', 'mask_true', 'seed_key', 'access_rtus', 'x_node', 'x_edge',
                                                          'target_buses', 'changed_buses', 'attack_family', 'target_magnitude', 'y_target', 'y_changed', 'y_channel', 'mag_bin', 'kappa_id', 'se_code_fp', 'channel_meta', 'iters'}
        ssa = [k for n_, k in req if 'static_a' in n_ and 'records_g' in n_]; ssb = [k for n_, k in req if 'static_b' in n_ and 'records_g' in n_]
        extra = set()
        res['runtime_key_spy'] = dict(ok=bool(not (set(seen) & forbidden) and set(ssa) == set(jt.REC_KEYS_A) | extra and set(ssb) == set(jt.REC_KEYS_B) | extra
                                              and {k for n_, k in req if 'features_primary' in n_} == {fpk} and {k for n_, k in req if any(t in n_ for t in ('graph_records', 'labels_loc', 'strata_ids'))} == {'record_id'}), keys_seen=seen)
        man = json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8')); on_disk = sorted(f for f in os.listdir(out) if f != 'manifest.json')
        res['manifest'] = dict(ok=bool(sorted(man['files']) == on_disk and all(sha(os.path.join(out, f)) == h for f, h in man['files'].items()) and man['groups_spec'] == spec and man['code_sha256'] == sha(jt.__file__)
                                       and man['card_sha256'] == jt.CARD_SHA and len(man['locks']) == 6 and man['numpy'] == np.__version__ and rep['preconditions']['expected_counts_checked'] is False))
        res['counts_sanity'] = dict(ok=bool(rep['n_dsa_op_ids'] == 3100 and rep['points_union_n'] == 3600 and rep['rows'] == {'S-a': 120 * len(pick), 'S-b': 1080 * len(pick)}), rows=rep['rows'], rows_in_row_set=rep['rows_in_row_set'])
        out2 = os.path.join(work, f'real_{system}_2'); run_quiet(lay, out2, spec)
        same = {f: open(os.path.join(out, f), 'rb').read() == open(os.path.join(out2, f), 'rb').read() for f in sorted(os.listdir(out))}
        res['determinism_repeat'] = dict(ok=bool(all(same.values()) and sha(os.path.join(out, 'join_table.npz')) == sha(os.path.join(out2, 'join_table.npz'))), bytes_equal=same)
        out_all[system] = dict(ok=bool(all(v['ok'] for v in res.values())), checks=res)
    return dict(ok=bool(all(v['ok'] for v in out_all.values())), systems=out_all)

# ---------------------------------------------------------------- ana
def main():
    ap = argparse.ArgumentParser(description='Z1-d A4 birlestirme tablosu ureticisi kod sinamasi')
    ap.add_argument('--out'); ap.add_argument('--skip-real', action='store_true', help='yalniz gelistirme: gercek veri adimini atlar (all_pass false olur)')
    a = ap.parse_args()
    code_sha = sha(jt.__file__); out = a.out or os.path.join(REPO, 'runs', f'join_codetest_{code_sha[:8]}')
    if os.path.exists(out) and os.listdir(out): raise SystemExit(f'cikti klasoru mevcut ve bos degil: {out}')
    os.makedirs(out, exist_ok=True); work = tempfile.mkdtemp(prefix='join_ct_')
    rep = dict(code=dict(file=jt.CODE_REL, sha256=code_sha), test_code_sha256=sha(os.path.abspath(__file__)), card_sha256=jt.CARD_SHA, numpy=np.__version__,
               scope='yalniz egitim gruplari ve sentetik veri; gercek test/cal/val kayit/graf/yerellestirme/attack_log dosyasi acilmadi')
    try:
        rep['unit'] = unit_tests()
        syn = {}; ctxs = {}
        for s in SYSTEMS: syn[s], ctxs[s] = synthetic_main(work, s)
        rep['synthetic'] = dict(ok=bool(all(v['ok'] for v in syn.values())), systems=syn)
        rep['synthetic_determinism'] = dict(ok=True, systems={s: determinism_synthetic(work, ctxs[s]) for s in SYSTEMS}); rep['synthetic_determinism']['ok'] = bool(all(v['ok'] for v in rep['synthetic_determinism']['systems'].values()))
        rep['crlf_equivalence'] = dict(ok=True, systems={s: crlf_equivalence(work, s) for s in SYSTEMS}); rep['crlf_equivalence']['ok'] = bool(all(v['ok'] for v in rep['crlf_equivalence']['systems'].values()))
        rep['subset'] = dict(ok=True, systems={s: subset_tests(work, s) for s in SYSTEMS}); rep['subset']['ok'] = bool(all(v['ok'] for v in rep['subset']['systems'].values()))
        rep['stop_cases'] = stop_tests(work)
        rep['write_safety_and_cli'] = safety_tests(work)
        if a.skip_real: rep['real_train_only'] = dict(ok=False, status='skipped (--skip-real)')
        else: rep['real_train_only'] = real_tests(work)
        parts = ('unit', 'synthetic', 'synthetic_determinism', 'crlf_equivalence', 'subset', 'stop_cases', 'write_safety_and_cli', 'real_train_only')
        rep['all_pass'] = bool(all(rep[p]['ok'] for p in parts))
    except BaseException:
        rep['error'] = traceback.format_exc(); rep['all_pass'] = False
    finally: shutil.rmtree(work, ignore_errors=True)
    with open(os.path.join(out, 'report.json'), 'w', encoding='utf-8', newline='\n') as f: json.dump(rep, f, indent=1, ensure_ascii=False, sort_keys=True, default=str)
    print(json.dumps({k: (rep[k].get('ok') if isinstance(rep.get(k), dict) else rep.get(k)) for k in ('unit', 'synthetic', 'synthetic_determinism', 'crlf_equivalence', 'subset', 'stop_cases', 'write_safety_and_cli', 'real_train_only', 'all_pass', 'error') if k in rep}, ensure_ascii=False))
    return 0 if rep['all_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
