# Z1-c kod sınaması: generator/localization_labels.py (on_kayit/Z1C_TANIM_KARTI.md, SHA a608efbb…).
#   python code_test_localization.py [--out runs/localization_codetest_<sha8>] [--skip-real]
# İçerik:
#   (1) birim sınamaları: m_b ifadesi (bağımsız skaler ifadeye karşı, REF ∈ {0, ortada, son}), histogram kenar/searchsorted kuralı, ayrıştırıcı, rol ve anahtar zorlaması, yazma güvenliği;
#   (2) sentetik düzenek (gerçek klasör adlarıyla sahte depo, NB = 14, REF = 2) ve ELLE HESAPLANMIŞ beklenen etiketler: bütün aileler, REF açık/kapalı, m_b ε'un hemen üstünde/altında/tam eşikte,
#       boş y_target, eğitim-yalnız histogram; test/cal/val grupları rol ve sayım düzeyinde;
#   (3) durdurma sınamaları (hiçbiri --out oluşturmamalı): c ≡ 0 (sinsi aile), NaN c, geçersiz target_buses (REF, yinelenen, aralık dışı, negatif, boş, JSON değil, ondalık),
#       changed_buses ihlalleri, boş y_changed (ε yaması), aile/c_A/dos/mask_true yapısal ihlalleri, kaynak/graf/kart SHA uyuşmazlığı, kilit girdisi eksik, graf record_id uyuşmazlığı;
#   (4) gerçek veride yalnız EĞİTİM grupları (IEEE14 ve IEEE39): graf dosyalarıyla satır sayısı ve record_id bit düzeyinde eşitlik, izinli anahtar casusu,
#       test/cal/val dosyası açılmadığı, bağımsız skaler yeniden türetme (2 grup), manifest bağları, belirlenimcilik (IEEE14 iki koşu);
#   (5) tümleşik adım: bağımsız denetçi generator/audit_localization.py sentetik TAM koşuda (dosya yoksa atlanır).
# Rapor: runs/localization_codetest_<sha8>/report.json (all_pass). <sha8> = localization_labels.py SHA-256'sının ilk 8 hanesi.
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import json, copy, shutil, tempfile, hashlib, argparse, traceback, subprocess
import numpy as np
import localization_labels as ll

REPO = ll.REPO

# ---------------------------------------------------------------- casus: npz anahtar okumaları (dosya adıyla)
_REQ = []
_ORIG_GETITEM = np.lib.npyio.NpzFile.__getitem__
def _spy(self, key):
    try: nm = os.path.basename(str(self.zip.filename))
    except Exception: nm = '?'
    _REQ.append((nm, key)); return _ORIG_GETITEM(self, key)
np.lib.npyio.NpzFile.__getitem__ = _spy

def sha(p): return ll.file_sha(p)

# ---------------------------------------------------------------- sentetik düzenek
NB, REF, NC = 14, 2, 92; N_ST = 2 * NB - 1
def tcol(b): return b if b < REF else b - 1
def vcol(b): return NB - 1 + b
def cvec(theta=None, v=None):
    c = np.zeros(N_ST)
    for b, x in (theta or {}).items(): assert b != REF; c[tcol(b)] = x
    for b, x in (v or {}).items(): c[vcol(b)] = x
    return c
def chan(*idx):
    m = np.zeros(NC, bool); m[list(idx)] = True; return m

def T(fam, c, tb, cb, mask=(), c_A=None, dos=None, feasible=1, se='ok', yt=(), yc=(), bld=True):
    ca, ds, _ = ll.FAMILIES[fam]
    return dict(fam=fam, c=c, tb=tb, cb=cb, mask=chan(*mask), c_A=ca if c_A is None else c_A, dos=ds if dos is None else dos, feasible=feasible, se=se,
                exp=dict(yt=set(yt), yc=set(yc), bld=bld, ych=set(mask) if fam not in ll.MASK_ZERO_FAMILIES else set()))

# şablon satırlar (elle hesaplanmış): m_b = max(|θ_b|,|V_b|)/max|c|, REF = 2 → θ sütunu b<2: b, b>2: b−1; V sütunu 13+b
TEMPLATES = [
    # 0 C2-F: m_1 = 1, m_3 = 0.5; target 4 değişmedi (m = 0 ≤ ε) → y_target {1}
    T('C2-F', cvec(theta={1: 1e-3}, v={3: 5e-4}), '[1, 4]', '[1, 3]', mask=(0, 1, 3), yt={1}, yc={1, 3}),
    # 1 C2-R: REF açık: m_REF = 1 (c_V,ref en büyük), m_3 = 0.5; changed_buses REF'i yapısal dışlar
    T('C2-R', cvec(v={2: 2e-3, 3: 1e-3}), '[3]', '[3]', mask=(10,), yt={3}, yc={2, 3}),
    # 2 C2-V: REF kapalı; m_0 = 1, m_5 = 1e-9/4e-4 = 2.5e-6 > ε (V bileşeni, θ_5 = 0)
    T('C2-V', cvec(theta={0: 4e-4}, v={5: 1e-9}), '[0, 5]', '[0, 5]', mask=(20, 21), yt={0, 5}, yc={0, 5}),
    # 3 C2o: ε'un hemen üstü (1.000001e-6), hemen altı (0.999999e-6), tam eşik (1e-6, > değil); max|c| = 1.0 (θ_4)
    T('C2o', cvec(theta={4: 1.0}, v={0: 1.000001e-6, 3: 0.999999e-6, 5: 1e-6}), '[0, 3, 5]', '[0, 3, 4, 5]', mask=(5, 6), yt={0}, yc={0, 4}),
    # 4 C3: boş y_target (hedef 1: m = 2e-7 ≤ ε; hedef 5: m = 0); y_changed {3}
    T('C3', cvec(theta={3: 1e-3, 1: 2e-10}), '[1, 5]', '[1, 3]', mask=(30, 31, 32), yt=(), yc={3}),
    # 5 D3 (c_A = 1, dos = 1): m_5 = 1, m_0 = 1/3
    T('D3', cvec(theta={0: 1e-3}, v={5: 3e-3}), '[5]', '[0, 5]', mask=(7,), yt={5}, yc={0, 5}),
    # 6 C1: bus_label_defined = False, y_channel = mask_true
    T('C1', cvec(), '[]', '[]', mask=(2, 4), yt=(), yc=(), bld=False),
    # 7, 8 D1, D2 (c_A = 0, dos = 1): tüm sıfır
    T('D1', cvec(), '[]', '[]', mask=(), yt=(), yc=()),
    T('D2', cvec(), '[]', '[]', mask=(), yt=(), yc=()),
    # 9 dışlanan: feasible = 0, c_A = −1 (REF'li geçersiz target_buses içerir; satır kümesine girmez)
    T('C2-F', cvec(), '[2]', '[]', c_A=-1, feasible=0),
    # 10 dışlanan: se_code ≠ ok, c = NaN
    T('C3', np.full(N_ST, np.nan), '[]', '[]', se='no'),
]
A_TEMPLATES = [dict(fam='clean', se='ok'), dict(fam='clean', se='ok'), dict(fam='clean', se='ok'), dict(fam='clean', se='no')]
GROUPS = {0: ('train', list(range(11))), 1: ('test', [0, 3, 4, 6, 8, 9, 10]), 2: ('cal', [1, 5, 7]), 3: ('val', [2, 4])}

def make_rows():
    rows = {}
    for gid, (split, idx) in GROUPS.items():
        rows[('a', gid)] = [dict(copy.deepcopy(A_TEMPLATES[k]), rid=f'a:g{gid}_d{k}:0', split=split, gid=gid) for k in range(4)]
        rows[('b', gid)] = [dict(copy.deepcopy(TEMPLATES[k]), rid=f'b:g{gid}_d{k}:0:{TEMPLATES[k]["fam"]}', split=split, gid=gid, k=k) for k in idx]
    return rows

def kept(stage, r): return r['se'] == 'ok' and (stage == 'a' or r['feasible'] == 1)

def build_repo(root, mutate=None, graph_mutate=None, tamper=None, lock_mutate=None, card_sha=None):
    """Gerçek klasör adlarıyla (ieee14 düzeni) sahte depo. Döner (layout, rows)."""
    lay = ll.default_layout('ieee14', root); lay['expected_rows'] = None
    R = lambda p: os.path.join(root, p)
    for p in ('sa_dir', 'sb_dir', 'graph_dir'): os.makedirs(R(lay[p]), exist_ok=True)
    os.makedirs(R('on_kayit'), exist_ok=True)
    shutil.copyfile(os.path.join(REPO, ll.CARD_REL), R(ll.CARD_REL))
    rows = make_rows()
    if mutate: mutate(rows)
    consts = json.load(open(os.path.join(REPO, 'runs', 'static_b_0411896d', 'constants.json'), encoding='utf-8'))        # kilitli sabit tablo (yalnız boyutlar/ad listeleri); REF ve bölmeler sentetik
    consts.update(REF=REF, group_splits={str(g): v[0] for g, v in GROUPS.items()}, group_band={str(g): 0 for g in GROUPS})
    assert consts['NB'] == NB and consts['N_ST'] == N_ST and len(consts['KIND']) == NC
    for dk in ('sa_dir', 'sb_dir'):
        with open(R(lay[dk]) + '/constants.json', 'w', encoding='utf-8') as f: json.dump(consts, f)
    graphs = {}
    for (stage, gid), rs in rows.items():
        n = len(rs)
        a = dict(record_id=np.array([r['rid'] for r in rs]), split=np.array([r['split'] for r in rs]), group_id=np.array([r.get('gid_field', r['gid']) for r in rs], np.int64),
                 attack_family=np.array([r['fam'] for r in rs]), se_code=np.array([r['se'] for r in rs]), mask_true=np.array([r.get('mask', np.zeros(NC, bool)) for r in rs], bool).reshape(n, NC),
                 c_A=np.array([r.get('c_A', 0) for r in rs], np.int64), dos=np.array([r.get('dos', 0) for r in rs], np.int64),
                 z_clean=np.full((n, 5), 777.0), a=np.full((n, 5), 777.0), x_true=np.full((n, 5), 777.0))        # kâhin alanları: asla okunmamalı
        if stage == 'a':
            a.update(c=np.full((n, N_ST), np.nan), target_buses=np.array(['GARBAGE'] * n), changed_buses=np.array(['GARBAGE'] * n), feasible=np.zeros(n, np.int64))    # S-a'da olmayan alanlar (tuzak)
        else:
            a.update(c=np.array([r['c'] for r in rs]).reshape(n, N_ST), target_buses=np.array([r['tb'] for r in rs]), changed_buses=np.array([r['cb'] for r in rs]), feasible=np.array([r['feasible'] for r in rs], np.int64))
        np.savez(R(lay['sa_dir' if stage == 'a' else 'sb_dir']) + f'/records_g{gid}.npz', **a)
        graphs[(stage, gid)] = np.array([r['rid'] for r in rs if kept(stage, r)])
    if graph_mutate: graph_mutate(graphs)
    for (stage, gid), ids in graphs.items(): np.savez(R(lay['graph_dir']) + f'/graph_records_s{stage}_g{gid}.npz', record_id=ids, x_node=np.zeros((len(ids), 2)))
    jd = lambda p, o: json.dump(o, open(R(p), 'w', encoding='utf-8'))
    sa_files = {f'records_g{g}.npz': sha(R(lay['sa_dir']) + f'/records_g{g}.npz') for g in GROUPS}
    sb_files = {f'records_g{g}.npz': sha(R(lay['sb_dir']) + f'/records_g{g}.npz') for g in GROUPS}; sb_files['constants.json'] = sha(R(lay['sb_dir']) + '/constants.json')
    g_files = {f'graph_records_s{s}_g{g}.npz': sha(R(lay['graph_dir']) + f'/graph_records_s{s}_g{g}.npz') for s in 'ab' for g in GROUPS}
    jd(lay['root_lock'], dict(x=1)); jd(lay['sa_lock'], dict(run_dir='runs/static_a_0411896d', static_a_files=sa_files))
    jd(lay['sb_lock'], dict(run_dir='runs/static_b_0411896d', static_b_files=sb_files))
    jd(lay['g_lock'], dict(graph_dir='runs/ieee14_graph_v1', graph_files=g_files, root_lock=lay['root_lock'], sa_lock=lay['sa_lock'], sb_lock=lay['sb_lock'], parent_lock=lay['sb_lock'], root_lock_sha=sha(R(lay['root_lock'])), sa_lock_sha=sha(R(lay['sa_lock'])), sb_lock_sha=sha(R(lay['sb_lock'])), parent_lock_sha=sha(R(lay['sb_lock']))))
    if lock_mutate: lock_mutate(lay, R)
    if tamper: tamper(lay, R)
    if card_sha: lay['card_sha'] = card_sha
    return lay, rows

def expected_arrays(stage, rs):
    ks = [r for r in rs if kept(stage, r)]; n = len(ks)
    yt = np.zeros((n, NB), bool); yc = np.zeros((n, NB), bool); ych = np.zeros((n, NC), bool); bld = np.zeros(n, bool)
    for i, r in enumerate(ks):
        if stage == 'a': bld[i] = True; continue
        e = r['exp']; bld[i] = e['bld']
        for b in e['yt']: yt[i, b] = True
        for b in e['yc']: yc[i, b] = True
        for ch in e['ych']: ych[i, ch] = True
    return dict(record_id=np.array([r['rid'] for r in ks]), y_target=yt, y_changed=yc, y_channel=ych, bus_label_defined=bld)

def tree_hashes(root):
    h = {}
    for dp, dn, fn in os.walk(root):
        for f in fn: h[os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')] = sha(os.path.join(dp, f))
    return h

def run_quiet(lay, out, groups='all'):
    return ll.run_labels(lay, out, groups, log=lambda *a: None)

# ---------------------------------------------------------------- (1) birim
def scalar_m(c, nb, ref):
    """Kart §3 metninden skaler Python ifadesi (vektörel koddan bağımsız)."""
    c = [float(x) for x in c]; mx = max(abs(x) for x in c); out = []
    for b in range(nb):
        if b == ref: out.append(abs(c[nb - 1 + ref]) / mx)
        else: out.append(max(abs(c[b if b < ref else b - 1]), abs(c[nb - 1 + b])) / mx)
    return out

def unit_tests():
    res = {}
    rng = np.random.default_rng(20261112)
    for nb, ref in ((14, 0), (14, 2), (14, 13), (39, 38), (39, 0), (39, 17)):
        net = ll.Net(dict(NB=nb, REF=ref, N_ST=2 * nb - 1, KIND=['V'] * 5), None)
        c = rng.normal(size=(200, 2 * nb - 1)) * 10.0 ** rng.integers(-12, 0, size=(200, 2 * nb - 1)); c[rng.random(c.shape) < 0.3] = 0.0; c[:, 0] += 1e-3
        m = ll.m_matrix(net, c)
        bit = all(np.array_equal(m[i], np.array(scalar_m(c[i], nb, ref))) for i in range(len(c)))
        res[f'm_b_bit_exact_NB{nb}_REF{ref}'] = bit
    # histogram: kenar/searchsorted kuralı
    net = ll.Net(dict(NB=6, REF=2, N_ST=11, KIND=['V'] * 5), None); st = ll.Stats()
    vals = [0.0, 1e-17, 1e-16, 5e-16, 1e-1, 1.0, 2e-7, 1e-6]          # bara 0,1,(REF),3,4,5 yerine REF dışı 5 değer + REF sütunu
    m = np.array([[0.0, 1e-17, 7.0, 1e-16, 1e-1, 1.0]]); Tm = np.array([[True, True, False, True, True, True]])
    st.add_hist('train', m, Tm, net)
    h = st.hist['target']
    res['hist_exact_zero'] = h['exact_zero'] == 1 and h['total'] == 5
    res['hist_bins'] = (h['bins'][0] == 1 and h['bins'][1] == 1 and h['bins'][16] == 1 and h['bins'][17] == 1 and int(h['bins'].sum()) == 4)
    res['hist_ref_group'] = st.hist['ref']['total'] == 1 and int(st.hist['ref']['bins'][17]) == 1          # REF değeri 7.0 ≥ 1.0 son dilimde (yalnız dilim kuralı)
    try: st.add_hist('test', m, Tm, net); res['hist_refuses_non_train'] = False
    except RuntimeError: res['hist_refuses_non_train'] = True
    res['hist_edges_literal'] = ll.HIST_EDGES == [1e-16, 1e-15, 1e-14, 1e-13, 1e-12, 1e-11, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0] and ll.EPS == 1e-6
    # ayrıştırıcı
    ok = ll.parse_bus_list('[1, 2]', 'x', 'r') == [1, 2] and ll.parse_bus_list('[]', 'x', 'r') == []
    bad = 0
    for s in ('abc', '1', '[1.5]', '[true]', '["1"]', '{"a": 1}'):
        try: ll.parse_bus_list(s, 'x', 'r')
        except ll.SourceDataDefect: bad += 1
    res['parse_bus_list'] = bool(ok and bad == 6)
    # rol ve anahtar zorlaması
    tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'f.npz'); np.savez(p, record_id=np.array(['a']), c=np.zeros((1, 3)))
    rd = ll.Reader(tmp)
    try: rd.log(p, 'train-only', 'test'); r1 = False
    except RuntimeError: r1 = True
    try: rd.log(p, 'metadata', 'cal'); r2 = False
    except RuntimeError: r2 = True
    try: rd.log(p, 'export', 'test'); r3 = True
    except RuntimeError: r3 = False
    try: rd.npz(p, 'export', 'train', ('c',), ll.GRAPH_KEYS, 'x', 'x'); r4 = False
    except RuntimeError: r4 = True
    res['role_guard'] = bool(r1 and r2 and r3 and r4)
    shutil.rmtree(tmp, ignore_errors=True)
    # belirlenimci npz yazıcı
    tmp = tempfile.mkdtemp(); a = dict(x=np.arange(5), y=np.ones((2, 3), bool)); ll.write_npz(os.path.join(tmp, '1.npz'), a); ll.write_npz(os.path.join(tmp, '2.npz'), a)
    res['write_npz_deterministic'] = sha(os.path.join(tmp, '1.npz')) == sha(os.path.join(tmp, '2.npz')) and np.array_equal(np.load(os.path.join(tmp, '1.npz'))['y'], a['y'])
    shutil.rmtree(tmp, ignore_errors=True)
    return dict(ok=bool(all(res.values())), checks=res)

# ---------------------------------------------------------------- (2) sentetik, elle hesaplanmış etiketler
def synthetic_main(work):
    root = os.path.join(work, 'syn_main'); lay, rows = build_repo(root); out = os.path.join(work, 'syn_main_out')
    del _REQ[:]
    rep = run_quiet(lay, out, 'all'); req = list(_REQ)
    res = {}
    # etiketler elle hesaplanmış beklenenle (bit düzeyinde) eşit; record_id graf dosyasıyla bit düzeyinde aynı
    lab_ok = True; detail = {}
    for (stage, gid), rs in sorted(rows.items()):
        exp = expected_arrays(stage, rs); got = np.load(os.path.join(out, f'labels_loc_s{stage}_g{gid}.npz'))
        graph = np.load(os.path.join(root, lay['graph_dir'], f'graph_records_s{stage}_g{gid}.npz'))['record_id']
        ok = (sorted(got.files) == sorted(exp)) and all(got[k].dtype == (graph.dtype if k == 'record_id' else exp[k].dtype) and got[k].shape == exp[k].shape and np.array_equal(got[k], exp[k]) for k in exp)
        ok = ok and got['record_id'].tobytes() == graph.tobytes() and got['record_id'].dtype == graph.dtype
        detail[f'{stage}_g{gid}'] = ok; lab_ok &= ok
    res['labels_equal_hand_computed'] = dict(ok=lab_ok, per_file=detail)
    # satır sayıları
    exp_rows = {f'S-{s}': {sp: dict(n_source=sum(len(rows[(s, g)]) for g in GROUPS if GROUPS[g][0] == sp), n_rows=sum(sum(kept(s, r) for r in rows[(s, g)]) for g in GROUPS if GROUPS[g][0] == sp)) for sp in ('train', 'test', 'cal', 'val')} for s in 'ab'}
    for s in exp_rows:
        for sp in exp_rows[s]: exp_rows[s][sp]['n_excluded'] = exp_rows[s][sp]['n_source'] - exp_rows[s][sp]['n_rows']
    res['row_counts'] = dict(ok=rep['rows'] == exp_rows)
    # aile × bölme sayımları (elle): train grubunda her saldırı ailesi bir kayıt; bölme başına çarpım
    bf = rep['by_family_split']['S-b']
    c2f = bf['C2-F']['train']; c2o = bf['C2o']['train']; c3 = bf['C3']['train']; c1 = bf['C1']['train']; d3 = bf['D3']['train']; c2r = bf['C2-R']['train']
    res['family_counts_train'] = dict(ok=bool(
        c2f['n'] == 1 and c2f['y_target_size_total'] == 1 and c2f['y_changed_size_total'] == 2 and c2f['target_buses_le_eps'] == 1 and c2f['changed_buses_le_eps'] == 0 and c2f['ref_in_y_changed'] == 0 and c2f['bus_label_defined'] == 1
        and c2r['ref_in_y_changed'] == 1 and c2r['y_changed_size_total'] == 2 and c2r['y_target_size_total'] == 1
        and c2o['y_target_size_total'] == 1 and c2o['y_changed_size_total'] == 2 and c2o['target_buses_le_eps'] == 2 and c2o['changed_buses_le_eps'] == 2
        and c3['empty_y_target'] == 1 and c3['y_target_size_total'] == 0 and c3['y_changed_size_total'] == 1 and c3['target_buses_le_eps'] == 2 and c3['changed_buses_le_eps'] == 1
        and c1['n'] == 1 and c1['bus_label_defined'] == 0 and c1['y_changed_size_total'] == 0 and d3['n'] == 1 and d3['y_target_size_total'] == 1
        and all(bf[f]['train']['empty_y_changed'] == 0 and bf[f]['train']['y_changed_nonref_not_in_changed_buses'] == 0 for f in bf)))
    res['family_counts_nontrain_present'] = dict(ok=bool(all(sp in bf['C3'] for sp in ('test',)) and bf['C3']['test']['n'] == 1 and bf['C3']['test']['empty_y_target'] == 1 and bf['C2-V']['val']['n'] == 1 and bf['C2-R']['cal']['n'] == 1
                                                           and rep['findings']['empty_y_target_attack_records'] == 3 and bf['D1']['train']['bus_label_defined'] == 1 and bf['D2']['test']['n'] == 1))
    # eğitim-yalnız histogram (elle): hedef değerleri 11, REF değerleri 6 (5 sıfır, bir 1); test/cal/val değerleri girmez
    hh = rep['train_only']['groups']; t = hh['target']; r_ = hh['ref']; nt = hh['non_target']       # hist = [sıfır] + searchsorted dilim 0..17 (19 uzunluk)
    res['train_only_hist'] = dict(ok=bool(len(t['hist']) == 19 and t['total'] == 11 and t['exact_zero'] == 2 and t['hist'][0] == 2 and t['hist'][18] == 3 and t['hist'][17] == 1 and t['hist'][11] == 2 and t['hist'][12] == 3
                                          and t['prox'] == [3, 2] and r_['total'] == 6 and r_['exact_zero'] == 5 and r_['hist'][18] == 1
                                          and nt['total'] == 6 * (NB - 1) - 11 and sum(nt['hist']) == nt['total']),
                                 target=dict(total=t['total'], exact_zero=t['exact_zero'], hist=t['hist'], prox=t['prox']))
    res['hist_not_in_split_tables'] = dict(ok=bool('train_only' in rep and all('hist' not in json.dumps(v) for v in rep['by_family_split']['S-b']['C3'].values())))
    # erişim günlüğü: roller ve bölmeler
    log = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
    src = [e for e in log if e.get('keys') and e['path'].endswith('.npz')]
    src_roles = {(e['role'], e['split']) for e in src}
    res['access_roles'] = dict(ok=bool(all(e['role'] in ('export', 'structural-check') for e in src) and ('export', 'test') in src_roles and ('export', 'cal') in src_roles and ('structural-check', 'test') in src_roles
                                       and all((e['role'] == 'structural-check') == ('graph_records' in e['path']) for e in src) and len(src) == 16 and all(len(e['sha256']) == 64 for e in log)))
    # anahtar süzgeci: S-a dosyalarından yalnız izinli anahtarlar; graf dosyalarından yalnız record_id; kâhin alanları hiçbir yerde
    byfile = {}
    for n, k in req: byfile.setdefault(n, set()).add(k)
    # S-a ve S-b dosya adları aynı (records_g<N>.npz); aşama ayrımı için S-a'ya özgü tuzak okuması: c yalnız S-b'de okunur → sayım: 'c' okuma sayısı = S-b dosya sayısı (4)
    n_c = sum(1 for n, k in req if k == 'c'); n_tb = sum(1 for n, k in req if k == 'target_buses'); n_rid = sum(1 for n, k in req if k == 'record_id')
    allowed_all = set(ll.S_B_KEYS)
    res['key_filter'] = dict(ok=bool(all(k in allowed_all for n, k in req) and n_c == 4 and n_tb == 4 and not any(k in ('z_clean', 'a', 'x_true', 'x_node') for n, k in req) and n_rid == 16), n_c=n_c, n_target_buses=n_tb,
                             n_record_id=n_rid, keys_seen=sorted({k for n, k in req}))
    # S-a'ya özel kanıt: yalnız S-a koşusu (--stages yok) yerine, S-a tuzak c = NaN olduğu halde koşu geçti ve S-a etiketleri sıfır
    sa_ok = all(not np.load(os.path.join(out, f'labels_loc_sa_g{g}.npz'))['y_target'].any() and np.load(os.path.join(out, f'labels_loc_sa_g{g}.npz'))['bus_label_defined'].all() for g in GROUPS)
    res['S_a_labelled_without_c'] = dict(ok=bool(sa_ok))
    # manifest bağları
    man = json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8'))
    on_disk = sorted(f for f in os.listdir(out) if f != 'manifest.json')
    res['manifest_binds_files'] = dict(ok=bool(sorted(man['files']) == on_disk and all(sha(os.path.join(out, f)) == h for f, h in man['files'].items())
                                               and {'report.json', 'schema.json', 'access_log.jsonl'} <= set(man['files']) and sum(f.endswith('.npz') for f in man['files']) == 8
                                               and man['code_sha256'] == sha(ll.__file__) and man['card_sha256'] == ll.CARD_SHA and man['groups_spec'] == 'all' and len(man['source_files']) == 8
                                               and len(man['locks']) == 4 and len(man['graph_record_files']) == 8 and man['epsilon'] == 1e-6))
    sch = json.load(open(os.path.join(out, 'schema.json'), encoding='utf-8'))
    res['schema_fields'] = dict(ok=bool(sch['epsilon'] == 1e-6 and 'ref_decision' in sch and set(sch['family_rule']) == set(ll.FAMILIES) and sch['files']['arrays']['y_channel']['shape'] == f'(n, {NC})' and 'm_b_expression' in sch))
    res['no_timestamps'] = dict(ok=bool(not any(k in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8').read() for k in ('"t":', 'created', 'utc'))))
    return dict(ok=bool(all(v['ok'] for v in res.values())), checks=res), (root, lay, out)

# ---------------------------------------------------------------- (3) durdurma sınamaları
def expect_fail(work, name, exc, mutate=None, graph_mutate=None, tamper=None, lock_mutate=None, patch=None, card_sha=None, groups='all'):
    root = os.path.join(work, 'f_' + name); lay, rows = build_repo(root, mutate, graph_mutate, tamper, lock_mutate, card_sha); out = os.path.join(work, 'f_' + name + '_out')
    old = ll.EPS
    if patch: ll.EPS = patch
    try:
        try: run_quiet(lay, out, groups); got = None; msg = ''
        except ll.LabelDefect as e: got = type(e); msg = str(e)[-220:]
    finally: ll.EPS = old
    return dict(ok=bool(got is exc and not os.path.exists(out)), raised=(got.__name__ if got else None), expected=exc.__name__, out_exists=os.path.exists(out), message=msg)

def get_row(rows, stage, gid, k): return next(r for r in rows[(stage, gid)] if r.get('k') == k) if stage == 'b' else rows[(stage, gid)][k]

def stop_tests(work):
    S, C, L = ll.SourceDataDefect, ll.ConsistencyDefect, ll.LockMismatch; res = {}
    def mut(stage, gid, k, **kw):
        def f(rows): get_row(rows, stage, gid, k).update(kw)
        return f
    def nan_c(rows):
        r = get_row(rows, 'b', 0, 4); r['c'] = r['c'].copy(); r['c'][3] = np.nan
    res['c_zero_in_stealthy_family'] = expect_fail(work, 'c0', S, mutate=mut('b', 0, 0, c=np.zeros(N_ST)))
    res['c_zero_in_D3'] = expect_fail(work, 'c0d3', S, mutate=mut('b', 0, 5, c=np.zeros(N_ST)))
    res['c_zero_in_test_group'] = expect_fail(work, 'c0t', S, mutate=mut('b', 1, 0, c=np.zeros(N_ST)))
    res['nan_c'] = expect_fail(work, 'nanc', S, mutate=nan_c)
    for nm, tb in (('ref', '[2, 1]'), ('dup', '[1, 1]'), ('range', '[1, 14]'), ('neg', '[-1, 3]'), ('empty', '[]'), ('nonjson', 'abc'), ('float', '[1.5]'), ('bool', '[true]')):
        res[f'target_buses_{nm}'] = expect_fail(work, 'tb' + nm, S, mutate=mut('b', 0, 0, tb=tb))
    res['changed_buses_not_containing_ychanged'] = expect_fail(work, 'cb1', C, mutate=mut('b', 0, 0, cb='[1]'))
    res['changed_buses_contains_REF'] = expect_fail(work, 'cb2', C, mutate=mut('b', 0, 1, cb='[2, 3]'))
    res['changed_buses_out_of_range'] = expect_fail(work, 'cb3', S, mutate=mut('b', 0, 0, cb='[1, 3, 14]'))
    res['empty_y_changed_consistency'] = expect_fail(work, 'eps2', C, patch=2.0)
    res['C1_nonzero_c'] = expect_fail(work, 'c1c', S, mutate=mut('b', 0, 6, c=cvec(theta={1: 1e-3})))
    res['C1_target_buses_nonempty'] = expect_fail(work, 'c1t', S, mutate=mut('b', 0, 6, tb='[1]'))
    res['C1_nan_c'] = expect_fail(work, 'c1n', S, mutate=mut('b', 0, 6, c=np.full(N_ST, np.nan)))
    res['D1_nonzero_c'] = expect_fail(work, 'd1c', S, mutate=mut('b', 0, 7, c=cvec(v={3: 1e-12})))
    res['D1_changed_buses_nonempty'] = expect_fail(work, 'd1b', S, mutate=mut('b', 0, 7, cb='[3]'))
    res['D2_mask_true_nonzero'] = expect_fail(work, 'd2m', S, mutate=mut('b', 0, 8, mask=chan(3)))
    res['clean_in_S_b'] = expect_fail(work, 'cleanb', S, mutate=mut('b', 0, 8, fam='clean', c_A=0, dos=0))
    res['unknown_family'] = expect_fail(work, 'unk', S, mutate=mut('b', 0, 0, fam='Z9'))
    res['c_A_mismatch'] = expect_fail(work, 'ca', S, mutate=mut('b', 0, 0, c_A=0))
    res['dos_mismatch_D3'] = expect_fail(work, 'dos', S, mutate=mut('b', 0, 5, dos=0))
    res['c_A_minus1_in_row_set'] = expect_fail(work, 'ca-1', S, mutate=mut('b', 0, 9, feasible=1))     # feasible=1 ama c_A=-1: satır kümesine girer, aile tablosuna uymaz
    res['S_a_attack_family'] = expect_fail(work, 'sa1', S, mutate=mut('a', 0, 0, fam='C1'))
    res['S_a_mask_true_nonzero'] = expect_fail(work, 'sa2', S, mutate=mut('a', 0, 0, mask=chan(1)))
    res['row_split_mismatch'] = expect_fail(work, 'spl', S, mutate=mut('b', 0, 0, split='test'))
    res['group_id_mismatch'] = expect_fail(work, 'gidm', S, mutate=mut('b', 0, 0, gid_field=7))
    res['record_id_group_mismatch'] = expect_fail(work, 'ridg', S, mutate=mut('b', 0, 0, rid='b:g9_d0:0:C2-F'))
    def reorder(g):
        g[('b', 0)] = g[('b', 0)][::-1].copy()
    res['graph_record_id_order_mismatch'] = expect_fail(work, 'gord', S, graph_mutate=reorder)
    def dropgr(g):
        g[('a', 1)] = g[('a', 1)][:-1].copy()
    res['graph_row_count_mismatch'] = expect_fail(work, 'gcnt', S, graph_mutate=dropgr)
    def tam_src(lay, R):
        p = R(lay['sb_dir']) + '/records_g1.npz'; d = dict(np.load(p)); d['dos'] = d['dos'].copy(); d['extra'] = np.arange(3); np.savez(p, **d)
    res['source_sha_mismatch_test_group'] = expect_fail(work, 'shasrc', L, tamper=tam_src)
    def tam_src_a(lay, R):
        p = R(lay['sa_dir']) + '/records_g0.npz'; d = dict(np.load(p)); d['extra'] = np.arange(3); np.savez(p, **d)
    res['source_sha_mismatch_S_a_train'] = expect_fail(work, 'shasra', L, tamper=tam_src_a)
    def tam_gr(lay, R):
        p = R(lay['graph_dir']) + '/graph_records_sb_g2.npz'; d = dict(np.load(p)); d['extra'] = np.arange(3); np.savez(p, **d)
    res['graph_sha_mismatch'] = expect_fail(work, 'shagr', L, tamper=tam_gr)
    def drop_entry(lay, R):
        p = R(lay['sb_lock']); o = json.load(open(p)); del o['static_b_files']['records_g3.npz']; json.dump(o, open(p, 'w'))
    res['lock_entry_missing'] = expect_fail(work, 'lkmiss', L, lock_mutate=drop_entry)
    def bad_rundir(lay, R):
        p = R(lay['sa_lock']); o = json.load(open(p)); o['run_dir'] = 'runs/baska'; json.dump(o, open(p, 'w'))
    res['lock_run_dir_mismatch'] = expect_fail(work, 'lkrd', L, lock_mutate=bad_rundir)
    res['card_sha_mismatch'] = expect_fail(work, 'card', L, card_sha='0' * 64)
    # yapılandırılmış alt küme: yalnız eğitim grubu bozuk değilse test grubu hatası etkilemez (--groups train)
    root = os.path.join(work, 'f_subset'); lay, rows = build_repo(root, mutate=mut('b', 1, 0, c=np.zeros(N_ST))); out = os.path.join(work, 'f_subset_out')
    try: run_quiet(lay, out, 'train'); sub_ok = os.path.isdir(out) and not any(f.endswith('_g1.npz') for f in os.listdir(out))
    except Exception: sub_ok = False
    res['groups_train_does_not_open_test'] = dict(ok=bool(sub_ok))
    return dict(ok=bool(all(v['ok'] for v in res.values())), n=len(res), checks=res)

# ---------------------------------------------------------------- yazma güvenliği
def safety_tests(work):
    res = {}
    root = os.path.join(work, 'safe'); lay, rows = build_repo(root)
    def refuses(out):
        try: run_quiet(lay, out, 'all'); return False
        except SystemExit: return True
    d = os.path.join(work, 'safe_nonempty'); os.makedirs(d); open(os.path.join(d, 'x'), 'w').write('x')
    res['nonempty_out'] = refuses(d) and os.listdir(d) == ['x']
    res['on_kayit'] = refuses(os.path.join(root, 'on_kayit', 'yeni')) and not os.path.exists(os.path.join(root, 'on_kayit', 'yeni'))
    res['under_S_a'] = refuses(os.path.join(root, lay['sa_dir'], 'sub'))
    res['under_S_b'] = refuses(os.path.join(root, lay['sb_dir'], 'sub'))
    res['under_graph'] = refuses(os.path.join(root, lay['graph_dir'], 'sub'))
    res['equal_source_dir'] = refuses(os.path.join(root, lay['sb_dir']))
    res['repo_root'] = refuses(root)
    f = os.path.join(work, 'safe_file'); open(f, 'w').write('x'); res['out_is_file'] = refuses(f)
    e = os.path.join(work, 'safe_emptydir'); os.makedirs(e)
    try: run_quiet(lay, e, 'all'); res['empty_existing_dir_accepted'] = os.path.exists(os.path.join(e, 'manifest.json'))
    except Exception: res['empty_existing_dir_accepted'] = False
    res['sources_unchanged'] = None
    h1 = tree_hashes(root); run_quiet(lay, os.path.join(work, 'safe_out2'), 'all'); res['sources_unchanged'] = (tree_hashes(root) == h1)
    return dict(ok=bool(all(res.values())), checks=res)

# ---------------------------------------------------------------- (4) gerçek veri (yalnız eğitim)
def real_tests(work, repeat_system='ieee14'):
    out_all = {}
    for system in ('ieee14', 'ieee39'):
        lay = ll.default_layout(system); R = lambda p: os.path.join(REPO, p)
        out = os.path.join(work, f'real_{system}'); del _REQ[:]
        rep = run_quiet(lay, out, 'train'); req = list(_REQ)
        consts = json.load(open(R(lay['sb_dir']) + '/constants.json')); net = ll.Net(consts, lay['nb_expected'])
        train = sorted(int(g) for g, s in consts['group_splits'].items() if s == 'train')
        res = {}
        rows_ok = True; bits_ok = True; per_stage = {'a': 0, 'b': 0}
        for st in 'ab':
            for g in train:
                gr = np.load(R(lay['graph_dir']) + f'/graph_records_s{st}_g{g}.npz')['record_id']; lb = np.load(os.path.join(out, f'labels_loc_s{st}_g{g}.npz'))
                per_stage[st] += len(gr)
                rows_ok &= (len(lb['record_id']) == len(gr) and lb['y_target'].shape == (len(gr), net.NB) and lb['y_changed'].shape == (len(gr), net.NB) and lb['y_channel'].shape == (len(gr), net.NC) and lb['bus_label_defined'].shape == (len(gr),))
                bits_ok &= (lb['record_id'].tobytes() == gr.tobytes() and lb['record_id'].dtype == gr.dtype and all(lb[k].dtype == np.bool_ for k in ('y_target', 'y_changed', 'y_channel', 'bus_label_defined')))
        res['row_counts_match_graph_files'] = dict(ok=bool(rows_ok and per_stage == {'a': rep['rows_total']['S-a'], 'b': rep['rows_total']['S-b']}), total=per_stage, n_train_groups=len(train))
        res['record_id_bit_identical_to_graph'] = dict(ok=bool(bits_ok))
        al = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
        npze = [e for e in al if e['path'].endswith('.npz')]
        sa_n = lambda e: os.path.basename(os.path.dirname(e['path'])) == os.path.basename(lay['sa_dir'])
        sb_n = lambda e: os.path.basename(os.path.dirname(e['path'])) == os.path.basename(lay['sb_dir'])
        gr_n = lambda e: os.path.basename(os.path.dirname(e['path'])) == os.path.basename(lay['graph_dir'])
        key_ok = all((set(e['keys']) <= set(ll.S_A_KEYS)) if sa_n(e) else (set(e['keys']) <= set(ll.S_B_KEYS)) if sb_n(e) else (e['keys'] == ['record_id'] and e['role'] == 'structural-check') for e in npze)
        res['access_log_train_only_and_roles'] = dict(ok=bool(all(e['split'] == 'train' for e in npze) and all(e['role'] == 'export' for e in npze if not gr_n(e)) and key_ok and len(npze) == 4 * len(train)
                                                     and sum(sa_n(e) for e in npze) == len(train) and sum(sb_n(e) for e in npze) == len(train) and sum(gr_n(e) for e in npze) == 2 * len(train)), n_npz_entries=len(npze))
        non_train = {int(g) for g, s in consts['group_splits'].items() if s != 'train'}
        opened_groups = {int(os.path.basename(e['path']).rsplit('_g', 1)[1].split('.')[0]) for e in npze}
        res['no_non_train_file_opened'] = dict(ok=bool(not (opened_groups & non_train) and opened_groups == set(train)), n_non_train_groups=len(non_train))
        # çalışma zamanı casusu: yalnız izinli anahtarlar (kâhin alanları z_clean, a, x_true, h_true, x_target, z, ... hiç)
        keys_seen = sorted({k for n, k in req})
        forbidden = {'z', 'sigma', 'z_clean', 'a', 'x_true', 'h_true', 'x_target', 'x_hat', 'r', 'r_N', 'J', 'mask_avail', 'mask_access', 'seed_key', 'access_rtus', 'x_node', 'x_edge'}
        res['runtime_key_spy'] = dict(ok=bool(set(keys_seen) <= set(ll.S_B_KEYS) and not (set(keys_seen) & forbidden)), keys_seen=keys_seen)
        n_c = sum(1 for n, k in req if k == 'c'); n_tb = sum(1 for n, k in req if k == 'target_buses')
        res['S_a_never_reads_c_target_changed'] = dict(ok=bool(n_c == len(train) and n_tb == len(train) and sum(1 for n, k in req if k == 'changed_buses') == len(train) and sum(1 for n, k in req if k == 'feasible') == len(train)), n_c=n_c)
        # bağımsız skaler yeniden türetme (ilk 2 eğitim grubu, S-b): kart §3 metninden
        sc_ok = True; n_chk = 0
        for g in train[:2]:
            d = np.load(R(lay['sb_dir']) + f'/records_g{g}.npz'); lb = np.load(os.path.join(out, f'labels_loc_sb_g{g}.npz'))
            sel = [i for i in range(len(d['record_id'])) if d['se_code'][i] == 'ok' and d['feasible'][i] == 1]
            for j, i in enumerate(sel):
                fam = str(d['attack_family'][i])
                if fam in ll.ATTACK_FAMILIES:
                    m = scalar_m(d['c'][i], net.NB, net.REF); tb = json.loads(str(d['target_buses'][i]))
                    yc = [x > 1e-6 for x in m]; yt = [yc[b] and b in tb for b in range(net.NB)]
                    sc_ok &= (lb['y_changed'][j].tolist() == yc and lb['y_target'][j].tolist() == yt and bool(lb['bus_label_defined'][j]))
                else:
                    sc_ok &= (not lb['y_changed'][j].any() and not lb['y_target'][j].any() and bool(lb['bus_label_defined'][j]) == (fam != 'C1'))
                mt = d['mask_true'][i]
                sc_ok &= (lb['y_channel'][j].tolist() == (mt.tolist() if fam not in ll.MASK_ZERO_FAMILIES else [False] * net.NC))
                n_chk += 1
        res['independent_scalar_rederivation_2_groups'] = dict(ok=bool(sc_ok and n_chk > 1000), n_rows_checked=n_chk)
        man = json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8'))
        on_disk = sorted(f for f in os.listdir(out) if f != 'manifest.json')
        res['manifest'] = dict(ok=bool(sorted(man['files']) == on_disk and all(sha(os.path.join(out, f)) == h for f, h in man['files'].items()) and man['groups_spec'] == 'train' and man['code_sha256'] == sha(ll.__file__)
                                       and man['card_sha256'] == ll.CARD_SHA and len(man['locks']) == 4 and len(man['source_files']) == 2 * len(train) and len(man['graph_record_files']) == 2 * len(train)))
        res['finding_counts'] = dict(ok=True, empty_y_target_attack_records=rep['findings']['empty_y_target_attack_records'], y_changed_nonref_not_in_changed_buses=rep['difference_to_stored_changed_buses']['y_changed_nonref_not_in_changed_buses_total'])
        res['finding_counts']['ok'] = bool(res['finding_counts']['y_changed_nonref_not_in_changed_buses'] == 0)
        if system == repeat_system:
            out2 = os.path.join(work, f'real_{system}_2'); run_quiet(lay, out2, 'train')
            h1, h2 = tree_hashes(out), tree_hashes(out2)
            res['determinism_repeat'] = dict(ok=bool(h1 == h2 and len(h1) > 10), n_files=len(h1))
        out_all[system] = dict(ok=bool(all(v['ok'] for v in res.values())), checks=res)
    return dict(ok=bool(all(v['ok'] for v in out_all.values())), systems=out_all)

# ---------------------------------------------------------------- belirlenimcilik (sentetik)
def determinism_synthetic(work, main_ctx):
    root, lay, out1 = main_ctx; out2 = os.path.join(work, 'syn_main_out2'); run_quiet(lay, out2, 'all')
    h1, h2 = tree_hashes(out1), tree_hashes(out2)
    return dict(ok=bool(h1 == h2 and len(h1) == 12), n_files=len(h1))

# ---------------------------------------------------------------- (5) tümleşik adım: bağımsız denetçi
def integration(work, main_ctx):
    aud = os.path.join(HERE, 'audit_localization.py')
    if not os.path.exists(aud): return dict(ok=True, status='skipped', reason='generator/audit_localization.py henüz yok (adım uygulanmış, atlandı)')
    root, lay, out = main_ctx
    lab = os.path.join(work, 'syn_main_out_for_audit'); shutil.copytree(out, lab)
    # Denetçi CLI'si (kaynağı okunmadı; yalnız --help/hata çıktısındaki kullanım satırı): audit_localization.py <loc_dir> --system S --proj-root R --synthetic
    pr = subprocess.run([sys.executable, aud, lab, '--system', 'ieee14', '--proj-root', root, '--synthetic'], capture_output=True, text=True, timeout=900)
    ap = os.path.join(lab, 'audit.json'); aj = json.load(open(ap, encoding='utf-8')) if os.path.exists(ap) else None
    passed = bool(pr.returncode == 0 and aj is not None)
    return dict(ok=passed, status='ran', returncode=pr.returncode, audit_json_present=aj is not None, cli='<etiket klasörü> --system ieee14 --proj-root <sentetik depo> --synthetic',
                tail=(pr.stdout + pr.stderr)[-600:])

# ---------------------------------------------------------------- ana
def main():
    ap = argparse.ArgumentParser(description='Z1-c etiket üreticisi kod sınaması')
    ap.add_argument('--out'); ap.add_argument('--skip-real', action='store_true', help='yalnız geliştirme: gerçek veri adımını atlar (all_pass false olur)')
    a = ap.parse_args()
    code_sha = sha(ll.__file__); out = a.out or os.path.join(REPO, 'runs', f'localization_codetest_{code_sha[:8]}')
    if os.path.exists(out) and os.listdir(out): raise SystemExit(f'çıktı klasörü mevcut ve boş değil: {out}')
    os.makedirs(out, exist_ok=True); work = tempfile.mkdtemp(prefix='loc_ct_')
    rep = dict(code=dict(file=ll.CODE_REL, sha256=code_sha), test_code_sha256=sha(os.path.abspath(__file__)), card_sha256=ll.CARD_SHA)
    try:
        rep['unit'] = unit_tests()
        rep['synthetic'], ctx = synthetic_main(work)
        rep['synthetic_determinism'] = determinism_synthetic(work, ctx)
        rep['stop_cases'] = stop_tests(work)
        rep['write_safety'] = safety_tests(work)
        if a.skip_real: rep['real_train_only'] = dict(ok=False, status='skipped (--skip-real)')
        else: rep['real_train_only'] = real_tests(work)
        rep['integration_auditor'] = integration(work, ctx)
        parts = ('unit', 'synthetic', 'synthetic_determinism', 'stop_cases', 'write_safety', 'real_train_only', 'integration_auditor')
        rep['all_pass'] = bool(all(rep[p]['ok'] for p in parts))
        rep['integration_status'] = rep['integration_auditor'].get('status')
    except Exception:
        rep['error'] = traceback.format_exc(); rep['all_pass'] = False
    finally: shutil.rmtree(work, ignore_errors=True)
    with open(os.path.join(out, 'report.json'), 'w', encoding='utf-8', newline='\n') as f: json.dump(rep, f, indent=1, ensure_ascii=False, sort_keys=True, default=str)
    print(json.dumps({k: (rep[k].get('ok') if isinstance(rep.get(k), dict) else rep.get(k)) for k in ('unit', 'synthetic', 'synthetic_determinism', 'stop_cases', 'write_safety', 'real_train_only', 'integration_auditor', 'all_pass', 'error') if k in rep}, ensure_ascii=False))
    return 0 if rep['all_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
