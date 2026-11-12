# Z1-a kod sınaması: generator/leakage_audit.py (plan_taslak/ZENGINLESTIRME_PLANI_Z1.md v0.2.1 §1 Z1-a).
#   python code_test_leakage.py [--out runs/leakage_codetest_<sha8>] [--skip-real]
# İçerik:
#   (1) birim sınamaları (kesin binom, anahtar süzgeçli ayrıştırıcılar, yazma güvenliği, rol zorlaması);
#   (2) sentetik düzeneklerde tohumlanmış sızıntılar: her biri doğru denetim tarafından yakalanmalı ve ÖNCEDEN BİLDİRİLEN denetim kümesine
#       atfedilmelidir (temiz düzenekte hiçbir denetim kalmamalı: yanlış alarm yok);
#   (3) gerçek veride yalnız eğitim grupları koşusu (IEEE14 ve IEEE39): sayımlar, yalnız izinli npz anahtarlarının okunduğu (NpzFile
#       __getitem__ casusuyla çalışma zamanında doğrulanır), test/cal/val kayıt dosyasının açılmadığı, belirlenimcilik.
# Rapor: runs/leakage_codetest_<sha8>/report.json (all_pass). <sha8> = leakage_audit.py SHA-256'sının ilk 8 hanesi.
import os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import json, math, shutil, tempfile, hashlib, argparse, traceback
import numpy as np
import leakage_audit as LA

REPO = LA.REPO

# ---------------------------------------------------------------- casus: npz anahtar okumaları
_REQ = []
_ORIG_GETITEM = np.lib.npyio.NpzFile.__getitem__
def _spy(self, key):
    _REQ.append(key); return _ORIG_GETITEM(self, key)
np.lib.npyio.NpzFile.__getitem__ = _spy

def tree_hashes(root, skip_prefix=None):
    h = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            if skip_prefix and p.startswith(skip_prefix): continue
            h[os.path.relpath(p, root)] = LA.file_sha(p)
    return h

# ---------------------------------------------------------------- sentetik düzenek
GOOD_POOL = "def magnitude_pool(points):\n    vals = []\n    for p in points:\n        if p['split'] == 'test': continue\n        vals.append(1.0)\n    return vals\n"
BAD_POOL = "def magnitude_pool(points):\n    vals = []\n    for p in points:\n        vals.append(1.0)\n    return vals\n"
GOOD_GRAPH = "def f(norm, stage, split, gid):\n    if stage == 'a' and split == 'train': norm.update(gid)\n"
M1_CODE = "# m1a stub\n"
SPL_OF = {g: ('train' if g < 6 else 'val' if g < 8 else 'cal' if g < 10 else 'test') for g in range(12)}
OPS = [f'd{k}' for k in range(4)] + [f'd{k}_drift0' for k in range(3)]       # d3 çocuksuz çapa
FAMS = ('C1', 'C2-F')

def _w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(text)

def _jw(path, obj): _w(path, json.dumps(obj, ensure_ascii=False))

def build(root, plant=None):
    """Sentetik depo kökü (gerçek yerleşimin küçültülmüşü). plant: tohumlanan sızıntı adı ya da None (temiz)."""
    rng = np.random.RandomState(7)
    gp = {}
    for g in range(12):
        sh = {'train': 0.0, 'val': 3.0, 'cal': 6.0, 'test': 9.0}[SPL_OF[g]]
        gp[g] = dict(alpha=0.5 + 0.3 * rng.rand() + sh, lj=[float(1.0 + 0.05 * rng.randn() + sh) for _ in range(3)], pv=[[float(x) for x in rng.rand(2)] for _ in range(4)], band=g % 3)
    copy_map = {'dup_val': {6: 0, 7: 1}, 'dup_cal': {8: 2, 9: 3}, 'dup_test': {10: 4, 11: 5}}.get(plant, {})
    for dst, src in copy_map.items(): gp[dst] = dict(gp[src], band=gp[dst]['band'])
    gsplit = dict(SPL_OF)
    # --- points
    pts = {0: [], 1: []}
    rows_by_op = {}
    if plant == 'test_anchor_label_val': gp[10] = dict(gp[4], band=gp[10]['band'])
    for g in range(12):
        fi = 0 if g < 8 else 1
        for k in range(4):
            r = dict(alpha=gp[g]['alpha'], lj=gp[g]['lj'], pv=gp[g]['pv'][k], u=[1.0, 1.0], th=['SENTINEL_TH'], V=['SENTINEL_V'], pg=[9.9], qg=[9.9], slack_p=9.9, slack_q=9.9, h_true=['SENTINEL_H'],
                     op_id=f'g{g}_d{k}', group_id=g, band=gp[g]['band'], split=gsplit[g], dispatch_id=k, event_type='none', limiter_changes={})
            pts[fi].append(r); rows_by_op[r['op_id']] = r
            if k < 3:
                e = dict(r, op_id=f'g{g}_d{k}_drift0', event_type='drift', event_mw=None, parent_id=f'g{g}_d{k}', pv=list(gp[g]['pv'][k]))
                pts[fi].append(e); rows_by_op[e['op_id']] = e
    # --- kayıtlar
    rec = {}
    for st in ('a', 'b'):
        for g in range(12):
            L = []
            for oi, op in enumerate(OPS):
                for n in range(2):
                    if st == 'a':
                        L.append(dict(record_id=f'a:g{g}_{op}:{n}', op_id=f'g{g}_{op}', group_id=g, split=gsplit[g], seed_key=f'[30, {g}, {oi}, {n}]', topology_id='base'))
                    else:
                        for fi_, fam in enumerate(FAMS):
                            L.append(dict(record_id=f'b:g{g}_{op}:{n}:{fam}', op_id=f'g{g}_{op}', group_id=g, split=gsplit[g], seed_key=f'[31, {fi_}, {g}, {oi}, {n}]', topology_id='base',
                                          parent_record_id=f'a:g{g}_{op}:{n}'))
            rec[(st, g)] = L
    cb = {g: gsplit[g] for g in range(12)}                      # constants group_splits (S-a, S-b)
    ca = dict(cb); cbb = dict(cb)
    idx_split = {'a': dict(gsplit), 'b': dict(gsplit)}
    alog_drop = None; split_extra = None
    pool_n = 30; pool_code = GOOD_POOL; norm_groups = list(range(6)); t3_keys = ['train', 'val', 'cal']; m1_extra = []; man_tamper = False
    # --- tohumlanan sızıntılar
    if plant == 'seed_dup':                                       # denetim 1
        rec[('b', 6)][0]['seed_key'] = rec[('b', 0)][0]['seed_key']
    elif plant == 'opid_dup':                                     # denetim 1 (+3: kimlik-grup uyuşmazlığı)
        rec[('b', 6)][0]['op_id'] = 'g0_d0'
    elif plant == 'recid_dup':                                    # denetim 1 (+3)
        rec[('a', 6)][0]['record_id'] = 'a:g0_d0:0'
    elif plant == 'parent_chain':                                 # denetim 1 + 4: eğitim türevi val ebeveynine bağlı
        rec[('b', 0)][0]['parent_record_id'] = 'a:g6_d0:0'
    elif plant == 'attack_log_gap':                               # denetim 1: attack_log'da eksik kayıt
        alog_drop = rec[('b', 2)][5]['record_id']
    elif plant == 'const_a_flip':                                 # denetim 3
        ca[2] = 'val'
    elif plant == 'index_b_flip':                                 # denetim 3
        idx_split['b'][3] = 'val'
    elif plant == 'row_split_leaf':                               # denetim 1 + 3 + 4: çocuksuz S-b satırının bölmesi val
        rec[('b', 1)][-1]['split'] = 'val'
    elif plant == 'point_row_split':                              # denetim 1 + 3: çocuksuz çapa satırı val
        rows_by_op['g0_d3']['split'] = 'val'
    elif plant == 'group_in_two_files':                           # denetim 3
        split_extra = 11
    elif plant == 'dangling_parent':                              # denetim 4
        rec[('b', 0)][0]['parent_record_id'] = 'a:g0_d0:9'
    elif plant == 'cross_group_parent':                           # denetim 4: aynı bölme, başka grup
        rec[('b', 0)][0]['parent_record_id'] = 'a:g1_d0:0'
    elif plant == 'point_dangling_parent':                        # denetim 4
        rows_by_op['g0_d0_drift0']['parent_id'] = 'g0_d99'
    elif plant == 'pool_n_big':                                   # denetim 5
        pool_n = 36
    elif plant == 'pool_code_bad':                                # denetim 5
        pool_code = BAD_POOL
    elif plant == 'norm_has_val':                                 # denetim 5
        norm_groups = list(range(7))
    elif plant == 't3_has_test':                                  # denetim 5
        t3_keys = ['train', 'val', 'cal', 'test']
    elif plant == 'm1_test_open':                                 # denetim 5
        m1_extra = [dict(kind='records:test', path='runs/static_a_0411896d/records_g10.npz')]
    elif plant == 'manifest_points_sha':                          # denetim 5
        man_tamper = True
    elif plant == 'test_anchor_label_val':                        # A-Z6: otorite bölmesi test, satır etiketi val; mesafe hesaplanmamalı (denetim 1 + 3 etiket çelişkisini yakalar)
        gp[10] = dict(gp[4], band=gp[10]['band'])
        rows_by_op['g10_d3']['split'] = 'val'
    # --- yaz
    runs = os.path.join(root, 'runs'); sa = os.path.join(runs, 'static_a_0411896d'); sb = os.path.join(runs, 'static_b_0411896d')
    _jw(os.path.join(runs, 'full_v1', 'points.json'), dict(points=pts[0])); _jw(os.path.join(runs, 'full_v1_ext_1342feda', 'points.json'), dict(points=pts[1]))
    def sprow(g): return dict(group_id=g, band=gp[g]['band'], alpha=gp[g]['alpha'], lj=gp[g]['lj'], split=gsplit[g])
    main_rows = [sprow(g) for g in range(8)]; ext_rows = [sprow(g) for g in range(8, 12)]
    if split_extra is not None: main_rows.append(sprow(split_extra))
    _jw(os.path.join(runs, 'full_v1', 'split_assignment.json'), main_rows); _jw(os.path.join(root, 'on_kayit', 'split_assignment_ext.json'), ext_rows)
    for st, d, cs in (('a', sa, ca), ('b', sb, cbb)):
        _jw(os.path.join(d, 'constants.json'), dict(NB=3, P0=[0.1, 0.2], group_splits={str(g): s for g, s in cs.items()}, group_band={str(g): gp[g]['band'] for g in range(12)}))
        lines = []
        for g in range(12):
            L = rec[(st, g)]
            arr = dict(record_id=np.array([r['record_id'] for r in L]), op_id=np.array([r['op_id'] for r in L]), group_id=np.array([r['group_id'] for r in L], np.int64),
                       split=np.array([r['split'] for r in L]), seed_key=np.array([r['seed_key'] for r in L]), topology_id=np.array([r['topology_id'] for r in L]),
                       z=rng.rand(len(L), 5), x_hat=rng.rand(len(L), 3), a=rng.rand(len(L), 5))      # z, x_hat, a: okunmaması gereken yem alanlar
            if st == 'b': arr['parent_record_id'] = np.array([r['parent_record_id'] for r in L])
            fn = f'records_g{g}.npz'; os.makedirs(d, exist_ok=True); np.savez(os.path.join(d, fn), **arr)
            lines.append(json.dumps(dict(stage=st, group_id=g, split=idx_split[st][g], file=fn, n=len(L), sha256=LA.file_sha(os.path.join(d, fn)))))
        _w(os.path.join(d, 'records_index.jsonl'), '\n'.join(lines) + '\n')
    al = []
    for g in range(12):
        for r in rec[('b', g)]:
            if r['record_id'] == alog_drop: continue
            al.append(json.dumps(dict(record_id=r['record_id'], family=r['record_id'].split(':')[3], feasible=1, target_buses=[1], target_magnitude=1.5, access_rtus=[])))
    _w(os.path.join(sb, 'attack_log.jsonl'), '\n'.join(al) + '\n')
    # --- denetim 5 girdileri
    _w(os.path.join(root, 'generator', 'static_core.py'), pool_code); _w(os.path.join(root, 'generator', 'export_graph.py'), GOOD_GRAPH); _w(os.path.join(root, 'generator', 'm1a_dsa.py'), M1_CODE)
    P = lambda *a: os.path.join(root, *a)
    shas = dict(static_core_sha=LA.file_sha(P('generator', 'static_core.py')),
                points_sha_main=('0' * 64 if man_tamper else LA.file_sha(P('runs', 'full_v1', 'points.json'))), points_sha_ext=LA.file_sha(P('runs', 'full_v1_ext_1342feda', 'points.json')),
                split_sha_main=LA.file_sha(P('runs', 'full_v1', 'split_assignment.json')), split_sha_ext=LA.file_sha(P('on_kayit', 'split_assignment_ext.json')))
    _jw(os.path.join(sa, 'manifest.json'), dict(stage='a', **shas))        # gerçek S-a manifestinde de aynı SHA alanları vardır
    _jw(os.path.join(sb, 'manifest.json'), dict(static_core_sha=LA.file_sha(P('generator', 'static_core.py')), magnitude_pool_n=pool_n,
                                                 points_sha_main=('0' * 64 if man_tamper else LA.file_sha(P('runs', 'full_v1', 'points.json'))), points_sha_ext=LA.file_sha(P('runs', 'full_v1_ext_1342feda', 'points.json')),
                                                 split_sha_main=LA.file_sha(P('runs', 'full_v1', 'split_assignment.json')), split_sha_ext=LA.file_sha(P('on_kayit', 'split_assignment_ext.json'))))
    n_a = lambda gs: sum(len(rec[('a', g)]) for g in gs)
    _jw(os.path.join(sa, 'report.json'), dict(tests=dict(T3=dict(n=n_a([g for g in range(12) if SPL_OF[g] != 'test']), by_split={k: 0.5 for k in t3_keys}))))
    gd = os.path.join(runs, 'ieee14_graph_v1')
    _jw(os.path.join(gd, 'norm_train.json'), dict(groups=norm_groups, n_records=n_a(norm_groups), scope='S-a train only'))
    _jw(os.path.join(gd, 'manifest.json'), dict(code_sha256=LA.file_sha(P('generator', 'export_graph.py')), code_file='generator/export_graph.py'))
    md = os.path.join(runs, 'm1_dsa_v1')
    ent = [dict(kind='records:train', path=f'runs/static_a_0411896d/records_g{g}.npz') for g in range(6)] + [dict(kind='records:val', path=f'runs/static_a_0411896d/records_g{g}.npz') for g in (6, 7)] + m1_extra
    _w(os.path.join(md, 'access_log.jsonl'), '\n'.join(json.dumps(e) for e in ent) + '\n')
    _jw(os.path.join(md, 'manifest.json'), dict(data=dict(n_record_files_opened=8), code={'m1a_dsa.py': LA.file_sha(P('generator', 'm1a_dsa.py'))}))
    return LA.default_layout('ieee14', root)          # düzenek gerçek IEEE14 yerleşimiyle aynı adları kullanır (kilit dosyaları yoksa atlanır)

# plant → (beklenen kaldığı denetimler, birincil denetim)  [tasarım gerekçesiyle bildirilir; eşik/tanım sonuca bakılarak değiştirilmez].
# Not: 'point_dangling_parent' denetim 5.1d'yi de düşürür: havuz üst sınırı 'ebeveyni var olan' olay sayısına dayanır (30 → 29 < manifest 30);
# bu, ilk bildirimde gözden kaçan bir yan etkidir (bildirim düzeltildi; denetleyici davranışı değişmedi).
PLANTS = {
    'dup_val':               ({2}, 2), 'dup_cal': ({2}, 2),
    'dup_test':              (set(), None), 'test_anchor_label_val': ({1, 3}, 3),                       # A-Z6: test için mesafe hesaplanmaz → hiçbir denetim kalmaz
    'seed_dup':              ({1}, 1), 'attack_log_gap': ({1}, 1),
    'opid_dup':              ({1, 3}, 1), 'recid_dup': ({1, 3, 4}, 1), 'parent_chain': ({1, 4}, 1),
    'const_a_flip':          ({3}, 3), 'index_b_flip': ({3}, 3), 'group_in_two_files': ({3}, 3),
    'row_split_leaf':        ({1, 3, 4}, 3), 'point_row_split': ({1, 3}, 3),
    'dangling_parent':       ({4}, 4), 'cross_group_parent': ({4}, 4), 'point_dangling_parent': ({4, 5}, 4),
    'pool_n_big':            ({5}, 5), 'pool_code_bad': ({5}, 5), 'norm_has_val': ({5}, 5), 't3_has_test': ({5}, 5), 'm1_test_open': ({5}, 5), 'manifest_points_sha': ({5}, 5),
}

def failed_checks(rep): return {c['id'] for c in rep['checks'].values() if not c['pass_']}

def run_fixture(tmp, name, plant):
    root = os.path.join(tmp, name); os.makedirs(root)
    L = build(root, plant)
    before = tree_hashes(root)
    out = os.path.join(root, '_out')
    n0 = len(_REQ)
    rep = LA.run_audit(L, out, 'all')
    req = set(_REQ[n0:])
    after = tree_hashes(root, skip_prefix=out + os.sep)
    return rep, L, root, out, req, before == after

# ---------------------------------------------------------------- sınamalar
def unit_tests(tmp):
    res = {}
    # kesin binom
    ok = abs(LA.exact_binom_sf(8, 8, 0.01) - 1e-16) < 1e-24 and LA.exact_binom_sf(0, 5, 0.01) == 1.0 and abs(LA.exact_binom_sf(1, 6, 0.01) - (1 - 0.99 ** 6)) < 1e-12
    try:
        from scipy.stats import binomtest
        sc = all(abs(LA.exact_binom_sf(k, n, 0.01) - binomtest(k, n, 0.01, alternative='greater').pvalue) < 1e-9 * max(1e-300, binomtest(k, n, 0.01, alternative='greater').pvalue) + 1e-15
                 for n, k in ((90, 0), (90, 1), (90, 3), (90, 7), (60, 2), (60, 5), (360, 9)))
        res['binom_vs_scipy'] = bool(sc)
    except ImportError:
        res['binom_vs_scipy'] = None
    res['binom_known_values'] = bool(ok)
    # anahtar süzgeçli points ayrıştırıcı
    pth = os.path.join(tmp, 'hook_points.json')
    _jw(pth, dict(points=[
        dict(op_id='g0_d0', group_id=0, split='train', event_type='none', alpha=0.1, lj=[1.0], pv=[0.2], th=['S'], V=['S'], pg=[1], qg=[1], slack_p=1, slack_q=1, h_true=['S'], u=[1], limiter_changes={'alpha': 5}),
        dict(op_id='g1_d0', group_id=1, split='test', event_type='none', alpha=0.1, lj=[1.0], pv=[0.2], th=['S'], u=[1]),
        dict(op_id='g0_d0_drift0', group_id=0, split='train', event_type='drift', parent_id='g0_d0', alpha=0.1, lj=[1.0], pv=[0.2], event_mw=None),
        dict(op_id='g2_d0', group_id=2, split='val', event_type='none', alpha=0.3, lj=[1.0], pv=[0.2])]))
    d = os.path.join(tmp, 'hook_out')
    out = LA.Out(d, tmp); al = LA.AccessLog(out, tmp)
    pts, _ = LA.load_points(pth, {0, 1}, al, {0: 'train', 1: 'test', 2: 'val'})
    byop = {p['op_id']: p for p in pts}
    res['hook_forbidden_fields_dropped'] = all(not (set(p) & set(LA.POINT_FORBIDDEN)) for p in pts) and 'u' not in pts[0]
    res['hook_test_row_identity_only'] = set(byop['g1_d0']) <= set(LA.POINT_ID_KEYS) and 'alpha' not in byop['g1_d0']
    res['hook_event_row_no_vector'] = 'pv' not in byop['g0_d0_drift0'] and 'alpha' in byop['g0_d0']
    res['hook_unselected_group_dropped'] = 'g2_d0' not in byop
    # B2: A-Z6 koruması otorite bölmesine dayanır (satır etiketi 'val' olsa da otorite 'test' ise vektör tutulmaz; bilinmeyen grup da)
    _jw(pth + '2', dict(points=[dict(op_id='g1_d0', group_id=1, split='val', event_type='none', alpha=0.1, lj=[1.0], pv=[0.2]),
                                 dict(op_id='g7_d0', group_id=7, split='train', event_type='none', alpha=0.1, lj=[1.0], pv=[0.2]),
                                 dict(op_id='g0_d0', group_id=0, split='train', event_type='none', alpha=0.1, lj=[1.0], pv=[0.2])]))
    p2, _ = LA.load_points(pth + '2', {0, 1, 7}, al, {0: 'train', 1: 'test'})
    b2 = {p['op_id']: p for p in p2}
    res['hook_authority_test_label_val_dropped'] = 'alpha' not in b2['g1_d0'] and 'pv' not in b2['g1_d0']
    res['hook_unknown_group_dropped'] = 'alpha' not in b2['g7_d0']
    res['hook_train_authority_keeps_vector'] = 'alpha' in b2['g0_d0']
    res['hook_nested_dict_not_leaked'] = 'limiter_changes' not in byop['g0_d0']
    # split dosyası: test α/lj atılır
    sp = os.path.join(tmp, 'hook_split.json')
    _jw(sp, [dict(group_id=0, band=0, alpha=0.1, lj=[1.0], split='train'), dict(group_id=1, band=1, alpha=0.2, lj=[1.0], split='test')])
    rows, _ = LA.load_split_file(sp, LA.spec_predicate('all'), al)
    res['split_file_test_params_dropped'] = ('alpha' in rows[0]) and ('alpha' not in rows[1] and 'lj' not in rows[1])
    rows, _ = LA.load_split_file(sp, LA.spec_predicate('train'), al)
    res['split_file_train_mode_params_only_train'] = ('alpha' in rows[0]) and ('alpha' not in rows[1])
    # rol zorlaması ve anahtar zorlaması
    npz = os.path.join(tmp, 'x.npz'); np.savez(npz, record_id=np.array(['a']), z=np.array([1.0]))
    def raises(f, exc):
        try: f()
        except exc: return True
        except BaseException: return False
        return False
    res['role_guard_test_identity_read'] = raises(lambda: al.npz(npz, 'identity-read', 'test', ['record_id']), RuntimeError)
    res['role_guard_cal_export'] = raises(lambda: al.npz(npz, 'export', 'cal', ['record_id']), RuntimeError)
    res['role_ok_test_structural'] = al.npz(npz, 'structural-check', 'test', ['record_id'])[0]['record_id'] == ['a']
    res['key_guard_measurement_field'] = raises(lambda: al.npz(npz, 'identity-read', 'train', ['z']), RuntimeError)
    # yazma güvenliği
    ne = os.path.join(tmp, 'nonempty'); os.makedirs(ne); _w(os.path.join(ne, 'f.txt'), 'x')
    res['out_refuses_nonempty'] = raises(lambda: LA.Out(ne, tmp), SystemExit)
    res['out_refuses_on_kayit'] = raises(lambda: LA.Out(os.path.join(tmp, 'on_kayit', 'z'), tmp), SystemExit)
    res['out_path_escape_blocked'] = raises(lambda: out.path('../escape.json'), RuntimeError)
    src = os.path.join(tmp, 'Runs', 'Static_A')
    res['out_refuses_under_source_dir_case_insensitive'] = raises(lambda: LA.Out(os.path.join(tmp, 'runs', 'static_a', 'x'), tmp, [src]), SystemExit)
    res['out_empty_existing_ok'] = (lambda: (os.makedirs(os.path.join(tmp, 'emptyok')), LA.Out(os.path.join(tmp, 'emptyok'), tmp), True)[-1])()
    return res

def scenario_tests(tmp):
    out = {}
    rep, L, root, o, req, no_outside = run_fixture(tmp, 'clean', None)
    out['clean'] = dict(expected=[], failed=sorted(failed_checks(rep)), ok=(not failed_checks(rep) and rep['all_pass']), no_write_outside_out=no_outside,
                        npz_keys_requested=sorted(req), npz_keys_ok=req <= set(LA.NPZ_KEYS_ALLOWED), test_cal_roles=rep['test_hygiene']['test_cal_record_files_opened_with_roles'],
                        decoy_fields_never_read=not (req & {'z', 'x_hat', 'a'}), forbidden_points_keys=rep['test_hygiene']['points_forbidden_keys_retained'])
    out['clean']['ok'] = bool(out['clean']['ok'] and no_outside and out['clean']['npz_keys_ok'] and out['clean']['decoy_fields_never_read'] and not out['clean']['forbidden_points_keys']
                              and out['clean']['test_cal_roles'] == ['structural-check'])
    mf = json.load(open(os.path.join(o, 'manifest.json'), encoding='utf-8'))['files']
    out['clean']['manifest_files_keys'] = sorted(mf)
    out['clean']['ok'] = bool(out['clean']['ok'] and mf == {f: LA.file_sha(os.path.join(o, f)) for f in ('access_log.jsonl', 'report.json')})
    c4 = rep['checks']['check4']['counts']
    out['clean']['check4_counts'] = c4
    out['clean']['ok'] = bool(out['clean']['ok'] and c4['n_parent_missing'] == 0 and c4['n_cross_split'] == 0 and c4['n_cross_group'] == 0 and c4['n_event_parent_missing'] == 0
                              and c4['n_event_cross_split'] == 0 and c4['n_event_cross_group'] == 0 and c4['n_derivatives'] == 12 * 7 * 2 * 2 and c4['n_event_points'] == 36)
    c1 = rep['checks']['check2']
    out['clean']['check2_summary'] = dict(threshold=c1['threshold'], val=c1['splits']['val'], cal=c1['splits']['cal'], test=c1['test'])
    # belirlenimcilik: aynı düzenek iki kez
    root2 = os.path.join(tmp, 'clean_b'); os.makedirs(root2); L2 = build(root2, None)
    LA.run_audit(L2, os.path.join(root2, '_out'), 'all')
    same = all(open(os.path.join(o, f), 'rb').read() == open(os.path.join(root2, '_out', f), 'rb').read() for f in ('report.json', 'manifest.json', 'access_log.jsonl'))
    out['determinism_fixture'] = dict(ok=bool(same))
    # kaçak zamanı: dosyalarda zaman damgası alanı yok
    txt = open(os.path.join(o, 'access_log.jsonl'), encoding='utf-8').read() + open(os.path.join(o, 'manifest.json'), encoding='utf-8').read()
    out['no_timestamp_keys'] = dict(ok=('"t":' not in txt and '"time' not in txt and 'locked_at' not in txt))
    # tohumlanan sızıntılar
    pl = {}
    for name, (expected, primary) in PLANTS.items():
        rep, L, root, o2, req, no_outside = run_fixture(tmp, 'pl_' + name, name)
        f = failed_checks(rep)
        det = (primary in f) if primary is not None else True
        pl[name] = dict(expected_failed=sorted(expected), primary=primary, failed=sorted(f), primary_detected=bool(det), attribution_exact=bool(f == expected),
                        no_write_outside_out=no_outside, ok=bool(det and f == expected and no_outside))
        c4 = rep['checks']['check4']['counts']
        want4 = {'parent_chain': dict(n_cross_split=1), 'dangling_parent': dict(n_parent_missing=1), 'cross_group_parent': dict(n_cross_group=1),
                 'point_dangling_parent': dict(n_event_parent_missing=1)}.get(name)
        if want4 is not None:
            pl[name]['check4_counts_expected'] = want4
            pl[name]['check4_counts_ok'] = bool(all(c4[k] >= v for k, v in want4.items()) and (name != 'dangling_parent' or c4['n_parent_missing'] == 1))
            pl[name]['ok'] = bool(pl[name]['ok'] and pl[name]['check4_counts_ok'])
        mf = json.load(open(os.path.join(o2, 'manifest.json'), encoding='utf-8'))['files']
        pl[name]['manifest_binds_files'] = bool(mf == {f: LA.file_sha(os.path.join(o2, f)) for f in ('access_log.jsonl', 'report.json')})
        pl[name]['ok'] = bool(pl[name]['ok'] and pl[name]['manifest_binds_files'])
        if name == 'test_anchor_label_val':
            c2 = rep['checks']['check2']
            pl[name]['check2'] = dict(val_n=c2['splits']['val']['n'], test=c2['test'], skipped=c2['anchors_skipped_label_ne_authority'])
            pl[name]['label_val_anchor_not_computed'] = bool(c2['splits']['val']['n'] == 8 and c2['anchors_skipped_label_ne_authority'] == {'val': 1} and c2['test']['n_anchors_counted'] == 7)
            pl[name]['ok'] = bool(pl[name]['ok'] and pl[name]['label_val_anchor_not_computed'])
        if name.startswith('dup_'):
            s = rep['checks']['check2']['splits']
            pl[name]['check2'] = dict(val=s['val'], cal=s['cal'], test=rep['checks']['check2']['test'])
    # dup_val: yalnız val kalır; dup_cal: yalnız cal kalır (cal ve val bağımsız)
    pl['dup_val']['only_val_fails'] = bool(pl['dup_val']['check2']['val'].get('pass_') is False and pl['dup_val']['check2']['cal'].get('pass_') is True)
    pl['dup_cal']['only_cal_fails'] = bool(pl['dup_cal']['check2']['cal'].get('pass_') is False and pl['dup_cal']['check2']['val'].get('pass_') is True)
    pl['dup_test']['test_not_computed'] = bool(pl['dup_test']['check2']['test']['status'] == 'not_computed_A-Z6')
    pl['dup_val']['ok'] = bool(pl['dup_val']['ok'] and pl['dup_val']['only_val_fails'])
    pl['dup_cal']['ok'] = bool(pl['dup_cal']['ok'] and pl['dup_cal']['only_cal_fails'])
    pl['dup_test']['ok'] = bool(pl['dup_test']['ok'] and pl['dup_test']['test_not_computed'])
    out['planted'] = pl
    # yazma güvenliği: boş olmayan --out reddedilir (denetim koşusu düzeyi)
    root = os.path.join(tmp, 'wsafe'); os.makedirs(root); L = build(root, None)
    os.makedirs(os.path.join(root, '_out')); _w(os.path.join(root, '_out', 'x'), 'x')
    try: LA.run_audit(L, os.path.join(root, '_out'), 'all'); r = False
    except SystemExit: r = True
    out['run_refuses_nonempty_out'] = dict(ok=r)
    return out

def _run_auditor(root, leak):
    import subprocess
    aud = os.path.join(HERE, 'audit_leakage.py')
    env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1')
    pr = subprocess.run([sys.executable, aud, '--system', 'ieee14', '--repo-root', root, '--sa-dir', os.path.join(root, 'runs', 'static_a_0411896d'), '--sb-dir', os.path.join(root, 'runs', 'static_b_0411896d'),
                         '--near-dup-rule', 'binom', leak], capture_output=True, text=True, encoding='utf-8', env=env, timeout=1800)
    out = (pr.stdout or '') + (pr.stderr or '')
    import re
    m = re.search(r'verdict (\S+?);', out)
    verdict = m.group(1) if m else None
    c2 = None
    try:
        a = json.load(open(os.path.join(leak, 'audit.json'), encoding='utf-8'))
        verdict = a.get('verdict', verdict)
        c2 = next((c.get('status') for c in a.get('checks', []) if c.get('id') == 2), None)
    except Exception: pass
    return pr.returncode, verdict, c2, '\n'.join(out.strip().splitlines()[-25:])

def integration_test(tmp):
    """B1c: sentetik düzenek, tüm gruplar (--groups yok) bu araçla dışa aktarılır; bağımsız denetçi (generator/audit_leakage.py) HİÇ --groups verilmeden ve --near-dup-rule binom ile koşar.
    Durum 1 (temiz): çıkış 0, denetçi PASS (PASS_PARTIAL değil), dışa aktarıcı all_pass. Durum 2 (val yakın-kopya sızıntısı tohumlu: val çapalarının 8/8'i eğitimden kopya):
    dışa aktarıcı check2.pass_ = false VE denetçi PASS değil (check 2 FAIL). Denetçinin kaynağı okunmaz; yalnız komut satırı arayüzü ve çıktısı kullanılır."""
    aud = os.path.join(HERE, 'audit_leakage.py')
    if not os.path.exists(aud): return dict(ok=False, status='auditor_missing')
    res = dict(status='ran', groups_arg_given=False, near_dup_rule='binom', auditor_file_sha256=LA.file_sha(aud))
    root = os.path.join(tmp, 'integ'); os.makedirs(root); L = build(root, None)
    leak = os.path.join(root, '_out')
    rep = LA.run_audit(L, leak, 'all')
    rc, verdict, c2, tail = _run_auditor(root, leak)
    res['clean'] = dict(ok=bool(rc == 0 and verdict == 'PASS' and rep['all_pass']), returncode=rc, auditor_verdict=verdict, auditor_check2=c2, export_all_pass=rep['all_pass'], output_tail=tail)
    root2 = os.path.join(tmp, 'integ_leak'); os.makedirs(root2); L2 = build(root2, 'dup_val')
    leak2 = os.path.join(root2, '_out')
    rep2 = LA.run_audit(L2, leak2, 'all')
    rc2, verdict2, c22, tail2 = _run_auditor(root2, leak2)
    s2 = rep2['checks']['check2']['splits']['val']
    res['planted_val_dup'] = dict(ok=bool(rep2['checks']['check2']['pass_'] is False and rep2['all_pass'] is False and verdict2 is not None and verdict2 != 'PASS' and c22 == 'FAIL' and rc2 != 0),
                                  export_check2_pass=rep2['checks']['check2']['pass_'], export_val=dict(k=s2['k'], n=s2['n'], p_value=s2['p_value']), returncode=rc2,
                                  auditor_verdict=verdict2, auditor_check2=c22, output_tail=tail2)
    res['ok'] = bool(res['clean']['ok'] and res['planted_val_dup']['ok'])
    return res

def real_tests(code_out, systems=('ieee14', 'ieee39')):
    res = {}
    exp = {'ieee14': dict(points_train=72 * 30, a=72 * 120, b=72 * 1080, dim=16), 'ieee39': dict(points_train=72 * 30, a=72 * 120, b=72 * 1080, dim=29)}
    for sysn in systems:
        n0 = len(_REQ)
        o = os.path.join(code_out, f'real_{sysn}_train')
        rep = LA.run_audit(LA.default_layout(sysn), o, 'train')
        req = set(_REQ[n0:])
        acc = [json.loads(l) for l in open(os.path.join(o, 'access_log.jsonl'), encoding='utf-8')]
        rec_entries = [e for e in acc if os.path.basename(e['path']).startswith('records_g') and e['path'].endswith('.npz')]
        c = rep['checks']; e = exp[sysn]
        r = dict(all_pass=rep['all_pass'], n_groups=rep['n_groups_processed'], groups_by_split=rep['groups_processed_by_split'],
                 rows_points_train=c['check1']['rows_by_split']['points']['train'], rows_a_train=c['check1']['rows_by_split']['a']['train'], rows_b_train=c['check1']['rows_by_split']['b']['train'],
                 n_record_files_opened=len(rec_entries), record_file_splits=sorted({x['split'] for x in rec_entries}), record_file_roles=sorted({x['role'] for x in rec_entries}),
                 npz_keys_requested=sorted(req), check2_threshold=c['check2'].get('threshold'), check2_dim=c['check2'].get('dim'),
                 check2_train_in_sample=c['check2'].get('train_in_sample'), check5_statuses={i['id']: i['status'] for i in c['check5']['items']},
                 non_train_rows={s: c['check1']['rows_by_split']['points'][s] + c['check1']['rows_by_split']['a'][s] + c['check1']['rows_by_split']['b'][s] for s in ('val', 'cal', 'test')},
                 attack_log_ids=c['check1']['attack_log_vs_records']['n_attack_log_ids'], check4_counts=c['check4']['counts'],
                 manifest_binds=bool(json.load(open(os.path.join(o, 'manifest.json'), encoding='utf-8'))['files'] == {f_: LA.file_sha(os.path.join(o, f_)) for f_ in ('access_log.jsonl', 'report.json')}))
        r['ok'] = bool(r['all_pass'] and r['n_groups'] == 72 and r['groups_by_split'] == dict(train=72, val=0, cal=0, test=0)
                       and r['rows_points_train'] == e['points_train'] and r['rows_a_train'] == e['a'] and r['rows_b_train'] == e['b']
                       and r['n_record_files_opened'] == 144 and r['record_file_splits'] == ['train'] and r['record_file_roles'] == ['identity-read']
                       and set(r['npz_keys_requested']) <= set(LA.NPZ_KEYS_ALLOWED) and not (set(r['npz_keys_requested']) & {'z', 'x_hat', 'a', 'h_true', 'x_true', 'r', 'r_N', 'J', 'c', 'z_clean'})
                       and r['check2_threshold'] is not None and r['check2_threshold'] > 0 and r['check2_dim'] == e['dim']
                       and all(v == 0 for v in r['non_train_rows'].values()) and r['attack_log_ids'] == 72 * 1080
                       and r['manifest_binds'] and r['check4_counts']['n_derivatives'] == e['b'] and r['check4_counts']['n_event_points'] == 1800 and r['check4_counts']['n_cross_split'] == 0
                       and not c['check5']['contradictions'] and rep['test_hygiene']['points_forbidden_keys_retained'] == [])
        res[sysn] = r
    # belirlenimcilik (IEEE14, ikinci koşu bayt düzeyinde aynı)
    o2 = os.path.join(code_out, 'real_ieee14_train_repeat')
    LA.run_audit(LA.default_layout('ieee14'), o2, 'train')
    o1 = os.path.join(code_out, 'real_ieee14_train')
    res['determinism_ieee14'] = dict(ok=all(open(os.path.join(o1, f), 'rb').read() == open(os.path.join(o2, f), 'rb').read() for f in ('report.json', 'manifest.json', 'access_log.jsonl')))
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    ap.add_argument('--skip-real', action='store_true')
    ap.add_argument('--skip-integration', action='store_true', help='yalnız geliştirme: tümleşik adımı atlar (all_pass false olur)')
    a = ap.parse_args()
    code_sha = LA.file_sha(os.path.join(HERE, 'leakage_audit.py'))
    out = a.out or os.path.join(REPO, 'runs', f'leakage_codetest_{code_sha[:8]}')
    out = out if os.path.isabs(out) else os.path.join(REPO, out)
    if os.path.exists(out) and os.listdir(out): raise SystemExit(f'--out mevcut ve boş değil, reddedildi: {out}')
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='leakage_ct_')
    rep = dict(schema='leakage_codetest/1', code_under_test=dict(file=LA.CODE_REL, sha256=code_sha), tests_file=dict(file='generator/code_test_leakage.py', sha256=LA.file_sha(os.path.abspath(__file__))))
    try:
        rep['unit'] = unit_tests(tmp)
        rep['unit_ok'] = bool(all(v is not False for v in rep['unit'].values()))
        sc = scenario_tests(tmp); rep['scenarios'] = sc
        rep['scenarios_ok'] = bool(sc['clean']['ok'] and sc['determinism_fixture']['ok'] and sc['no_timestamp_keys']['ok'] and sc['run_refuses_nonempty_out']['ok'] and all(v['ok'] for v in sc['planted'].values()))
        if a.skip_integration: rep['integration'] = 'skipped'; rep['integration_ok'] = False
        else:
            rep['integration'] = integration_test(tmp); rep['integration_ok'] = bool(rep['integration']['ok'])
        if a.skip_real: rep['real'] = 'skipped'; rep['real_ok'] = False
        else:
            rr = real_tests(out); rep['real'] = rr
            rep['real_ok'] = bool(all(v['ok'] for v in rr.values()))
        rep['all_pass'] = bool(rep['unit_ok'] and rep['scenarios_ok'] and rep['real_ok'] and rep['integration_ok'])
    except BaseException:
        rep['error'] = traceback.format_exc(); rep['all_pass'] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(out, 'report.json'), 'w', encoding='utf-8', newline='\n') as f: json.dump(rep, f, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False, default=lambda o: o if not isinstance(o, set) else sorted(o))
    print('unit_ok', rep.get('unit_ok'), 'scenarios_ok', rep.get('scenarios_ok'), 'real_ok', rep.get('real_ok'), 'integration_ok', rep.get('integration_ok'), 'all_pass', rep['all_pass'])
    if 'error' in rep: print(rep['error'])
    return 0 if rep['all_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
