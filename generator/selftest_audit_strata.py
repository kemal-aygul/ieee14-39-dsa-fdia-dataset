# audit_strata.py oz sinamasi (Z1-b): EGITIM gruplari + sentetik bozulmus kopyalar. Test/cal/val kayit dosyalari ACILMAZ.
# Bu dosya uretici betikleri (strata_ids.py, code_test_strata.py) acmaz/ice aktarmaz. Referans tablo burada kartin metninden, skaler (satir satir) dongulerle, KENDI minimal kurgusuyla yazilir;
# generator/ altindan yalniz kardes audit_strata.py ice aktarilir (kosturulacak denetci olarak). Yazdigi tek yer: calisma klasoru (--workdir; varsayilan gecici klasor).
#   python selftest_audit_strata.py [--workdir DIR] [--keep] [--groups-n 3]      cikis kodu 0: tum beklentiler karsilandi
import os, sys, re, json, math, shutil, hashlib, tempfile, argparse, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_strata as au

PROJ = au.PROJ
CFG = {
    'ieee14': dict(sa='runs/static_a_0411896d', sb='runs/static_b_0411896d', gr='runs/ieee14_graph_v1', z='runs/ieee14_localization_v1',
                   G='on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json', Sa='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', Sb='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json',
                   Z1c='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json', root='on_kayit/analiz_kumesi_kilidi_ieee14.json', d2k=(1, 2), nb=14,
                   pts=('runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json'), gate=(51840, '0x1.4a5befe2e66a6p+1', '0x1.205a764bb7c51p+3')),
    'ieee39': dict(sa='runs/ieee39_static_a_88d748d4', sb='runs/ieee39_static_b_88d748d4', gr='runs/ieee39_graph_v1_88d748d4', z='runs/ieee39_localization_v1',
                   G='on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json', Sa='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json', Sb='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json',
                   Z1c='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json', root='on_kayit/analiz_kumesi_kilidi_ieee39.json', d2k=(2, 4), nb=39,
                   pts=('runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json'), gate=(51840, '0x1.9f5395b12387bp+4', '0x1.c1b28b8ab958ap+5')),
}
K4 = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')
COLS = ('record_id', 'stage', 'split', 'group_id', 'band', 'topo', 'topology_id', 'family', 'mag_bin', 'dos_p', 'rtu_k', 'event', 'bus_label_defined')
DT = dict(record_id='<U32', stage='<U2', split='<U5', group_id='int64', band='int64', topo='<U4', topology_id='<U16', family='<U5', mag_bin='int8', dos_p='float64', rtu_k='int8', event='<U8', bus_label_defined='bool')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f: h.update(f.read())
    return h.hexdigest()


def jl(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


def train_groups(proj, system):
    C = jl(os.path.join(proj, CFG[system]['sb'], 'constants.json'))
    return C, sorted(int(k) for k, v in C['group_splits'].items() if v == 'train')


def read_events(proj, system):
    ev = {}
    for pr in CFG[system]['pts']:
        o = jl_hook(os.path.join(proj, pr))
        for p in o: ev[p['op_id']] = p['event_type']
    return ev


def jl_hook(p):
    hook = lambda d: {'op_id': d['op_id'], 'event_type': d['event_type']} if 'op_id' in d else d
    with open(p, encoding='utf-8') as f: return json.load(f, object_hook=hook)['points']


def build_reference(proj, system, groups, out, mut=None):
    """Egitim gruplari uzerinde kendi minimal kurgumla uretici ciktisi kurar: strata_ids.npz, report.json, access_log.jsonl, manifest.json. mut: bozulma sozlugu."""
    mut = mut or {}; c = CFG[system]; os.makedirs(out)
    C = jl(os.path.join(proj, c['sb'], 'constants.json')); ev = read_events(proj, system)
    GS, GB = C['group_splits'], C['group_band']
    rows = []                                                       # (satir sozlugu, ...)
    pool = []; access = []; used = dict(src=[], gr=[], lb=[])
    for st in ('a', 'b'):
        for g in groups:
            sp = os.path.join(proj, c['sa'] if st == 'a' else c['sb'], f'records_g{g}.npz'); D = np.load(sp, allow_pickle=False)
            n = len(D['record_id']); used['src'].append(sp)
            access.append(dict(path=os.path.relpath(sp, proj).replace(os.sep, '/'), sha256=sha(sp), role='stat', split='train', fields=list(au.FA if st == 'a' else au.FB)))
            gp = os.path.join(proj, c['gr'], f'graph_records_{"sa" if st == "a" else "sb"}_g{g}.npz'); used['gr'].append(gp)
            access.append(dict(path=os.path.relpath(gp, proj).replace(os.sep, '/'), sha256=sha(gp), role='structural-check', split='train', fields=['record_id']))
            used['lb'].append(os.path.join(proj, c['z'], f'labels_loc_{"sa" if st == "a" else "sb"}_g{g}.npz'))
            rid, opid, split, gid, top, fam, se = (D[k] for k in ('record_id', 'op_id', 'split', 'group_id', 'topology_id', 'attack_family', 'se_code'))
            if st == 'b':
                feas, tm, dr, rl = D['feasible'], D['target_magnitude'], D['dos_rate'], D['rtu_lost']
                for i in range(n):                                  # K4 havuzu: tum satirlar, aile K4 ve sonlu
                    if str(fam[i]) in K4 and math.isfinite(float(tm[i])): pool.append(float(tm[i]))
            for i in range(n):
                if st == 'a':
                    if str(se[i]) != 'ok': continue
                else:
                    if not (int(feas[i]) == 1 and str(se[i]) == 'ok'): continue
                r = dict(record_id=str(rid[i]), stage='sa' if st == 'a' else 'sb', split=str(split[i]), group_id=int(gid[i]), band=int(GB[str(g)]), topo='base' if str(top[i]) == 'base' else 'n1',
                         topology_id=str(top[i]), family=str(fam[i]), dos_p=float('nan'), rtu_k=-1, event=ev[str(opid[i])], bus_label_defined=str(fam[i]) != 'C1', _tm=None)
                if st == 'b':
                    if str(fam[i]) in K4: r['_tm'] = float(tm[i])
                    if str(fam[i]) == 'D1': r['dos_p'] = float(dr[i])
                    if str(fam[i]) == 'D2': r['rtu_k'] = len(json.loads(str(rl[i])))
                rows.append(r)
    # kesim noktalari: kart §3 (numpy.quantile, linear)
    q = np.quantile(np.array(pool, np.float64), [1 / 3, 2 / 3], method='linear'); q1, q2 = float(q[0]), float(q[1])
    for r in rows:
        m = r.pop('_tm')
        r['mag_bin'] = -1 if m is None else (0 if m <= q1 else (1 if m <= q2 else 2))
    T = {k: np.array([r[k] for r in rows], dtype=DT[k]) for k in COLS}
    # sayimlar (kart §5b)
    c1 = {}; c2 = {}
    for r in rows:
        k = (r['split'], r['stage'], r['band'], r['topo'], r['family'], r['mag_bin'], None if r['dos_p'] != r['dos_p'] else r['dos_p'], r['rtu_k'], r['event']); c1[k] = c1.get(k, 0) + 1
        k2 = (r['split'], r['topology_id'], r['family']); c2[k2] = c2.get(k2, 0) + 1
    cells = [dict(split=k[0], stage=k[1], band=k[2], topo=k[3], family=k[4], mag_bin=k[5], dos_p=k[6], rtu_k=k[7], event=k[8], n=v) for k, v in c1.items()]
    l3 = [dict(split=k[0], topology_id=k[1], family=k[2], n=v) for k, v in c2.items()]
    card = sha(os.path.join(proj, au.CARD_REL))
    REP = dict(card_sha256=card, cuts=dict(n=len(pool), q1=q1.hex(), q2=q2.hex(), numpy=np.__version__),
               sources=dict(points_main=sha(os.path.join(proj, c['pts'][0])), points_ext=sha(os.path.join(proj, c['pts'][1])), sa_lock=sha(os.path.join(proj, c['Sa'])),
                            sb_lock=sha(os.path.join(proj, c['Sb'])), g_lock=sha(os.path.join(proj, c['G']))),
               counts_5b=cells, counts_l3=l3)
    # points erisim satirlari: bolme basina bir (kart §2 K6; uretici structural-check)
    for pr in c['pts']:
        for sp in ('train', 'val', 'cal', 'test'): access.append(dict(path=pr, sha256=sha(os.path.join(proj, pr)), role='structural-check', split=sp, fields=['op_id', 'event_type']))
    if 'table' in mut: T = mut['table'](T, rows) or T
    if 'report' in mut: mut['report'](REP)
    if 'access' in mut: mut['access'](access)
    drop = mut.get('drop_col')
    if drop: T.pop(drop)
    np.savez_compressed(os.path.join(out, 'strata_ids.npz'), **T)
    json.dump(REP, open(os.path.join(out, 'report.json'), 'w'))
    with open(os.path.join(out, 'access_log.jsonl'), 'w') as f:
        for e in access: f.write(json.dumps(e) + '\n')
    rl = lambda p: os.path.relpath(p, proj).replace(os.sep, '/')
    MF = dict(card_file=au.CARD_REL, card_sha256=card, numpy=np.__version__,
              files={n_: sha(os.path.join(out, n_)) for n_ in ('strata_ids.npz', 'report.json', 'access_log.jsonl')},
              locks={c[k]: sha(os.path.join(proj, c[k])) for k in ('root', 'G', 'Sa', 'Sb', 'Z1c')},
              source_files={rl(p): sha(p) for p in used['src']}, graph_record_files={rl(p): sha(p) for p in used['gr']}, label_files={rl(p): sha(p) for p in used['lb']},
              points_files={pr: sha(os.path.join(proj, pr)) for pr in c['pts']})
    if 'manifest' in mut: mut['manifest'](MF)
    json.dump(MF, open(os.path.join(out, 'manifest.json'), 'w'))
    return rows, T


# ---------------------------------------------------------------- bozulmalar (her biri ADI BELLI bir kontrolu kaldirmali)
def _row(rows, pred): return next(i for i, r in enumerate(rows) if pred(r))
def _flip_mag(T, rows):
    i = _row(rows, lambda r: r['mag_bin'] >= 0); T['mag_bin'] = T['mag_bin'].copy(); T['mag_bin'][i] = (T['mag_bin'][i] + 1) % 3
def _swap(T, rows):
    i = _row(rows, lambda r: r['stage'] == 'sb'); j = i + 1
    for k in T: T[k] = T[k].copy(); T[k][[i, j]] = T[k][[j, i]]
def _event(T, rows):
    i = _row(rows, lambda r: r['event'] == 'none'); T['event'] = T['event'].copy(); T['event'][i] = 'drift'
def _dtype(T, rows): T['mag_bin'] = T['mag_bin'].astype(np.int64)
def _dtype2(T, rows): T['dos_p'] = T['dos_p'].astype(np.float32)
def _dtype3(T, rows): T['family'] = T['family'].astype('<U9')
def _drop_row(T, rows):
    for k in T: T[k] = np.delete(T[k], 7, axis=0)
def _cut_up(REP): REP['cuts']['q1'] = float(np.nextafter(float.fromhex(REP['cuts']['q1']), np.inf)).hex()
def _cut_down(REP): REP['cuts']['q2'] = float(np.nextafter(float.fromhex(REP['cuts']['q2']), -np.inf)).hex()
def _cut_n(REP): REP['cuts']['n'] += 1
def _card(REP): REP['card_sha256'] = '0' * 64
def _no_np(REP): del REP['cuts']['numpy']
def _src_sha(REP): REP['sources']['points_ext'] = '1' * 64
def _cnt(REP): REP['counts_5b'][3]['n'] += 1
def _cnt_missing(REP): del REP['counts_5b'][5]
def _l3(REP): REP['counts_l3'][0]['n'] += 1
def _hyg(REP): REP['counts_5b'].append(dict(split='test', stage='sb', band=0, topo='base', family='C2-F', mag_bin=0, dos_p=None, rtu_k=-1, event='none', n=1, mean=0.5))
def _hyg2(REP): REP['test'] = dict(quantiles=[0.1, 0.2, 0.3])
def _mf_sha(MF): k = next(iter(MF['source_files'])); MF['source_files'][k] = '2' * 64
def _mf_out(MF): MF['files']['report.json'] = '3' * 64
def _mf_lock(MF): MF['locks'].pop(next(iter(MF['locks'])))
def _al_test(acc): acc.append(dict(path='runs/static_b_0411896d/records_g1.npz', sha256='4' * 64, role='stat', split='test', fields=list(au.FB)))
def _al_field(acc): next(e for e in acc if e['path'].endswith('points.json'))['fields'] = ['op_id', 'event_type', 'th']
def _al_pts(acc): [acc.remove(e) for e in [e for e in acc if e['path'].endswith('points.json') and e['split'] == 'cal']]
def _al_graph(acc): next(e for e in acc if 'graph_records' in e['path'])['role'] = 'stat'
def _to_columns(REP):
    """Uretici bicimi: counts = {columns, rows}, counts_l3 = {columns, rows}; K4 -1, dos_p null, rtu_k -1 tanimsiz."""
    c1 = REP['counts_5b']; c3 = REP['counts_l3']
    REP['counts'] = dict(columns=['split', 'stage', 'K1_band', 'K2_topo', 'K3_family', 'K4_mag_bin', 'K5_dos_p', 'K5_rtu_k', 'K6_event', 'n'],
                         rows=[[r['split'], r['stage'], r['band'], r['topo'], r['family'], r['mag_bin'], r['dos_p'], r['rtu_k'], r['event'], r['n']] for r in c1])
    REP['counts_l3'] = dict(columns=['topology_id', 'K3_family', 'split', 'n'], rows=[[r['topology_id'], r['family'], r['split'], r['n']] for r in c3])
    del REP['counts_5b']
def _cols_n(REP): _to_columns(REP); REP['counts']['rows'][3][-1] += 1
def _cols_l3(REP): _to_columns(REP); REP['counts_l3']['rows'][0][-1] += 1
def _cols_dos(REP):
    _to_columns(REP); r = next(r for r in REP['counts']['rows'] if r[6] is not None); r[6] = float(np.nextafter(r[6], np.inf))
def _cols_dos_null(REP):
    _to_columns(REP); r = next(r for r in REP['counts']['rows'] if r[6] is not None); r[6] = None
def _cols_drop(REP): _to_columns(REP); del REP['counts']['rows'][5]
def _cols_mag(REP): _to_columns(REP); r = next(r for r in REP['counts']['rows'] if r[5] >= 0); r[5] = (r[5] + 1) % 3
def _cols_test_row(REP):
    _to_columns(REP); REP['counts']['columns'] += ['mean']; [r.append(None) for r in REP['counts']['rows']]
    REP['counts']['rows'].append(['test', 'sb', 0, 'base', 'C2-F', 0, None, -1, 'none', 1, 0.5])
def _mf_nolabels(MF): del MF['label_files']
def tamper_col(c):
    def f(T, rows):
        a = T[c].copy(); i = len(a) // 2
        if c == 'record_id': a[i] = a[i] + 'x'
        elif c == 'stage': a[i] = 'sb' if a[i] == 'sa' else 'sa'
        elif c == 'split': a[i] = 'val'
        elif c == 'group_id': a[i] += 1
        elif c == 'band': a[i] = (a[i] + 1) % 3
        elif c == 'topo': a[i] = 'n1' if a[i] == 'base' else 'base'
        elif c == 'topology_id': a[i] = 'n1:Line_99'
        elif c == 'family': a[i] = 'C1' if a[i] != 'C1' else 'C3'
        elif c == 'mag_bin': a[i] = 2 if a[i] != 2 else 0
        elif c == 'dos_p':
            j = int(np.where(~np.isnan(a))[0][0]); a[j] = np.nextafter(a[j], np.inf)
        elif c == 'rtu_k': j = int(np.where(a >= 0)[0][0]); a[j] += 1
        elif c == 'event': a[i] = 'loadstep' if a[i] != 'loadstep' else 'none'
        elif c == 'bus_label_defined': a[i] = ~a[i]
        T[c] = a
    return f


MUTATIONS = [   # (ad, mut sozlugu, kalmasi gereken kontrol)
    ('flipped_mag_bin', dict(table=_flip_mag), 'col_mag_bin'),
    ('cut_point_plus_1ulp_in_report', dict(report=_cut_up), 'report_cuts'),
    ('cut_point_minus_1ulp_in_report', dict(report=_cut_down), 'report_cuts'),
    ('cut_n_off_by_one', dict(report=_cut_n), 'report_cuts'),
    ('rows_reordered', dict(table=_swap), 'row_order'),
    ('wrong_event', dict(table=_event), 'col_event'),
    ('wrong_dtype_mag_bin_int64', dict(table=_dtype), 'layout_dtypes_shapes'),
    ('wrong_dtype_dos_p_float32', dict(table=_dtype2), 'layout_dtypes_shapes'),
    ('wrong_dtype_family_U9', dict(table=_dtype3), 'layout_dtypes_shapes'),
    ('missing_column_rtu_k', dict(drop_col='rtu_k'), 'layout_keys'),
    ('missing_row', dict(table=_drop_row), 'row_set'),
    ('wrong_source_sha_in_manifest', dict(manifest=_mf_sha), 'manifest'),
    ('wrong_output_sha_in_manifest', dict(manifest=_mf_out), 'manifest'),
    ('lock_missing_in_manifest', dict(manifest=_mf_lock), 'manifest'),
    ('wrong_card_sha_in_report', dict(report=_card), 'report_card_sha'),
    ('numpy_version_missing', dict(report=_no_np), 'report_numpy'),
    ('wrong_points_sha_in_report', dict(report=_src_sha), 'report_source_shas'),
    ('wrong_count_5b', dict(report=_cnt), 'report_counts_5b'),
    ('missing_cell_5b', dict(report=_cnt_missing), 'report_counts_5b'),
    ('wrong_count_l3', dict(report=_l3), 'report_counts_l3'),
    ('test_row_with_mean_in_report', dict(report=_hyg), 'report_hygiene'),
    ('test_quantiles_in_report', dict(report=_hyg2), 'report_hygiene'),
    ('test_opened_with_stat', dict(access=_al_test), 'producer_access_log'),
    ('points_field_outside_allowlist', dict(access=_al_field), 'producer_access_log'),
    ('points_split_row_missing', dict(access=_al_pts), 'producer_access_log'),
    ('graph_role_stat', dict(access=_al_graph), 'producer_access_log'),
    ('columns_rows_form_tampered_n', dict(report=_cols_n), 'report_counts_5b'),
    ('columns_rows_form_tampered_dos_p_1ulp', dict(report=_cols_dos), 'report_counts_5b'),
    ('columns_rows_form_dos_p_null_instead_of_value', dict(report=_cols_dos_null), 'report_counts_5b'),
    ('columns_rows_form_tampered_mag_bin', dict(report=_cols_mag), 'report_counts_5b'),
    ('columns_rows_form_missing_row', dict(report=_cols_drop), 'report_counts_5b'),
    ('columns_rows_form_tampered_l3_n', dict(report=_cols_l3), 'report_counts_l3'),
    ('columns_rows_form_test_row_with_extra_column', dict(report=_cols_test_row), 'report_hygiene'),
] + [('tampered_column_' + c, dict(table=tamper_col(c)), 'col_' + c) for c in COLS]


# ---------------------------------------------------------------- on kosul birim sinamalari (sentetik)
def unit_preconditions():
    out = []
    CT = dict(splits={0: 'train'}, bands={0: 1}, nb=14, line_set={'Line_1', 'Line_2'}, d2k=(1, 2), events={}, topo_ok=['base', 'n1:Line_1', 'n1:Line_2'])
    def mk(**ov):
        fam = ['C1', 'C2-F', 'C2-R', 'D1', 'D2', 'D3', 'C3']; n = len(fam)
        F = dict(record_id=np.array([f'b:g0_d0:{i}:{f}' for i, f in enumerate(fam)]), op_id=np.array(['g0_d0'] * n), split=np.array(['train'] * n), group_id=np.zeros(n, np.int64),
                 topology_id=np.array(['base'] * n), attack_family=np.array(fam), se_code=np.array(['ok'] * n), feasible=np.ones(n, np.int64),
                 target_magnitude=np.array([np.nan, 5.0, 3.0, np.nan, np.nan, 1.0, 2.0]), dos_rate=np.array([np.nan, np.nan, np.nan, 0.05, np.nan, 0.10, np.nan]),
                 rtu_lost=np.array(['[]', '[]', '[]', '[]', '[0, 3]', '[]', '[]']))
        F.update(ov); return F
    def run(F, events=None):
        V = au.Tally(); V.ctx = ('sb:g0', 'train'); ct = dict(CT); ct['events'] = events if events is not None else {'g0_d0': 'none'}
        D = au.derive_group('b', F, 0, 'train', ct, V, (2.0, 4.0)); return V, D
    V, D = run(mk()); out.append(('on kosul: temiz sentetik grup ihlalsiz', not V.n, dict(V.n)))
    out.append(('K4 mag_bin sentetik (5.0>q2->2, 3.0->1, 1.0->0, 2.0 esit q1->0), K4 disi -1', D['mag_bin'].tolist() == [-1, 2, 1, -1, -1, 0, 0], D['mag_bin'].tolist()))
    out.append(('K5 sentetik: D1 dos_p 0.05, D2 rtu_k 2, digerleri NaN/-1', D['dos_p'][3] == 0.05 and int(np.isnan(D['dos_p']).sum()) == 6 and D['rtu_k'].tolist() == [-1, -1, -1, -1, 2, -1, -1], D['rtu_k'].tolist()))
    tm = np.array([np.nan, 5.0, 3.0, np.nan, np.nan, 1.0, 2.0])
    cases = [
        ('K4 ailesinde NaN hedef buyukluk', mk(target_magnitude=np.where(np.arange(7) == 1, np.nan, tm)), 'pre_target_magnitude'),
        ('K4 ailesinde hedef buyukluk <= 0', mk(target_magnitude=np.where(np.arange(7) == 1, 0.0, tm)), 'pre_target_magnitude'),
        ('K4 ailesinde sonsuz hedef buyukluk', mk(target_magnitude=np.where(np.arange(7) == 1, np.inf, tm)), 'pre_target_magnitude'),
        ('C1 satirinda sonlu hedef buyukluk', mk(target_magnitude=np.where(np.arange(7) == 0, 1.0, tm)), 'pre_target_magnitude'),
        ('D1 dos_rate kumede degil (0.15)', mk(dos_rate=np.array([np.nan, np.nan, np.nan, 0.15, np.nan, 0.10, np.nan])), 'pre_dos_rate'),
        ('D1 dos_rate 0.05 yerine 0.05000000000000001', mk(dos_rate=np.array([np.nan, np.nan, np.nan, np.nextafter(0.05, 1), np.nan, 0.10, np.nan])), 'pre_dos_rate'),
        ('D3 dos_rate 0.10 degil', mk(dos_rate=np.array([np.nan, np.nan, np.nan, 0.05, np.nan, 0.20, np.nan])), 'pre_dos_rate'),
        ('C2-F satirinda dos_rate NaN degil', mk(dos_rate=np.array([np.nan, 0.1, np.nan, 0.05, np.nan, 0.10, np.nan])), 'pre_dos_rate'),
        ('D2 rtu_lost yinelenen oge', mk(rtu_lost=np.array(['[]', '[]', '[]', '[]', '[3, 3]', '[]', '[]'])), 'pre_rtu_lost'),
        ('D2 rtu_lost aralik disi (NB=14, 14)', mk(rtu_lost=np.array(['[]', '[]', '[]', '[]', '[0, 14]', '[]', '[]'])), 'pre_rtu_lost'),
        ('D2 rtu_lost uzunluk 3 (IEEE14 {1,2})', mk(rtu_lost=np.array(['[]', '[]', '[]', '[]', '[0, 1, 2]', '[]', '[]'])), 'pre_rtu_lost'),
        ('D2 rtu_lost bos', mk(rtu_lost=np.array(['[]', '[]', '[]', '[]', '[]', '[]', '[]'])), 'pre_rtu_lost'),
        ('D2 rtu_lost JSON degil', mk(rtu_lost=np.array(['[]', '[]', '[]', '[]', 'x', '[]', '[]'])), 'pre_rtu_lost'),
        ('D2 rtu_lost bool/float oge', mk(rtu_lost=np.array(['[]', '[]', '[]', '[]', '[true, 3]', '[]', '[]'])), 'pre_rtu_lost'),
        ('C3 satirinda rtu_lost "[]" degil', mk(rtu_lost=np.array(['[]', '[]', '[]', '[]', '[0, 3]', '[]', '[1]'])), 'pre_rtu_lost'),
        ('topology_id bicimi bozuk', mk(topology_id=np.array(['base', 'n1:Line_9', 'base', 'base', 'base', 'base', 'base'])), 'pre_topology_id'),
        ('S-b split alani constants ile farkli', mk(split=np.array(['train', 'val', 'train', 'train', 'train', 'train', 'train'])), 'pre_split_group'),
        ('group_id dosya grubu ile farkli', mk(group_id=np.array([0, 0, 0, 0, 0, 0, 3])), 'pre_split_group'),
        ('record_id oneki/grubu bozuk', mk(record_id=np.array(['a:g0_d0:0:C1', 'b:g5_d0:1:C2-F', 'b:g0_d0:2:C2-R', 'b:g0_d0:3:D1', 'b:g0_d0:4:D2', 'b:g0_d0:5:D3', 'b:g0_d0:6:C3'])), 'pre_record_id'),
        ('record_id yinelenen', mk(record_id=np.array(['b:g0_d0:0:C1'] * 7)), 'pre_record_id'),
        ('bilinmeyen aile', mk(attack_family=np.array(['C1', 'C2-F', 'C2-R', 'D1', 'D2', 'D3', 'X9'])), 'pre_family'),
        ('S-b icinde clean aile', mk(attack_family=np.array(['C1', 'C2-F', 'C2-R', 'D1', 'D2', 'D3', 'clean'])), 'pre_family'),
        ('op_id points birlesiminde yok', None, 'pre_points'),
        ('n1 olay tipi ama topology_id base', None, 'pre_event'),
        ('topology_id n1 ama olay tipi base', mk(topology_id=np.array(['n1:Line_1'] + ['base'] * 6)), 'pre_event'),
        ('gecersiz event_type', None, 'pre_event'),
        ('okuma listesinde eksik alan', None, 'pre_source_fields'),
    ]
    for name, F, want in cases:
        if name == 'op_id points birlesiminde yok': V, _ = run(mk(), events={})
        elif name == 'n1 olay tipi ama topology_id base': V, _ = run(mk(), events={'g0_d0': 'n1'})
        elif name == 'gecersiz event_type': V, _ = run(mk(), events={'g0_d0': 'storm'})
        elif name == 'okuma listesinde eksik alan': F = mk(); F.pop('dos_rate'); V, _ = run(F)
        else: V, _ = run(F)
        out.append((f'on kosul bozulmasi "{name}" -> {want}', V.count(want) > 0, dict(V.n)))
    # R-1: on kosullar HER kayit icin (kart §6:196-205); ihlal satir kumesi DISINDAKI satirda (feasible = 0 ya da se_code != ok) olsa da ilgili pre_* kaldirmali.
    # yalniz target_magnitude (kart §6:197 "Satir kumesinde") satir kumesiyle sinirlidir.
    EX_FEAS = np.array([1, 1, 0, 1, 1, 1, 1]); EX_SE = np.array(['ok'] * 7)                      # indeks 2 (C2-R) feasible=0
    for tag, ex in (('feasible=0', dict(feasible=np.array([1, 1, 0, 1, 1, 1, 1]))), ('se_code!=ok', dict(se_code=np.array(['ok', 'ok', 'ng', 'ok', 'ok', 'ok', 'ok'])))):
        def exrow(i, **kw):
            d = dict(feasible=np.where(np.arange(7) == i, 0, 1)) if tag == 'feasible=0' else dict(se_code=np.where(np.arange(7) == i, 'ng', 'ok'))
            d.update(kw); return mk(**d)
        dr0 = np.array([np.nan, np.nan, np.nan, 0.05, np.nan, 0.10, np.nan]); rl0 = np.array(['[]', '[]', '[]', '[]', '[0, 3]', '[]', '[]'])
        ex_cases = [
            (f'dislanan satirda topology_id bozuk ({tag})', exrow(2, topology_id=np.array(['base', 'base', 'n1:Foo', 'base', 'base', 'base', 'base'])), None, 'pre_topology_id'),
            (f'dislanan D1 satirinda dos_rate 0.15 ({tag})', exrow(3, dos_rate=np.where(np.arange(7) == 3, 0.15, dr0)), None, 'pre_dos_rate'),
            (f'dislanan D3 satirinda dos_rate 0.20 ({tag})', exrow(5, dos_rate=np.where(np.arange(7) == 5, 0.20, dr0)), None, 'pre_dos_rate'),
            (f'dislanan C3 satirinda dos_rate NaN degil ({tag})', exrow(6, dos_rate=np.where(np.arange(7) == 6, 0.10, dr0)), None, 'pre_dos_rate'),
            (f'dislanan D2 satirinda rtu_lost yinelenen ({tag})', exrow(4, rtu_lost=np.where(np.arange(7) == 4, '[3, 3]', rl0)), None, 'pre_rtu_lost'),
            (f'dislanan D2 satirinda rtu_lost uzunluk 3 ({tag})', exrow(4, rtu_lost=np.where(np.arange(7) == 4, '[0, 1, 2]', rl0)), None, 'pre_rtu_lost'),
            (f'dislanan C3 satirinda rtu_lost "[]" degil ({tag})', exrow(6, rtu_lost=np.where(np.arange(7) == 6, '[1]', rl0)), None, 'pre_rtu_lost'),
            (f'dislanan satirda op_id birlesimde yok ({tag})', exrow(2, op_id=np.array(['g0_d0', 'g0_d0', 'zz', 'g0_d0', 'g0_d0', 'g0_d0', 'g0_d0'])), {'g0_d0': 'none'}, 'pre_points'),
            (f'dislanan satirda gecersiz event_type ({tag})', exrow(2, op_id=np.array(['g0_d0', 'g0_d0', 'zz', 'g0_d0', 'g0_d0', 'g0_d0', 'g0_d0'])), {'g0_d0': 'none', 'zz': 'storm'}, 'pre_event'),
            (f'dislanan satirda event n1 ama topology_id base ({tag})', exrow(2, op_id=np.array(['g0_d0', 'g0_d0', 'zz', 'g0_d0', 'g0_d0', 'g0_d0', 'g0_d0'])), {'g0_d0': 'none', 'zz': 'n1'}, 'pre_event'),
            (f'dislanan satirda topology_id n1 ama event none ({tag})', exrow(2, topology_id=np.array(['base', 'base', 'n1:Line_1', 'base', 'base', 'base', 'base'])), None, 'pre_event'),
        ]
        for name, F, evs, want in ex_cases:
            V, D = run(F, events=evs); out.append((f'R-1 {name} -> {want}', V.count(want) > 0 and len(D['record_id']) == 6, dict(V.n)))
        # target_magnitude: yalniz satir kumesi; dislanan satirdaki NaN/<=0 K4 degeri on kosulu kaldirmaz
        tm_ex = np.array([np.nan, np.nan, 3.0, np.nan, np.nan, 1.0, 2.0])
        V, D = run(exrow(1, target_magnitude=tm_ex)); out.append((f'R-1 dislanan K4 satirinda NaN target_magnitude ({tag}) pre_target_magnitude KALDIRMAZ (kart §6:197 satir kumesi)', V.count('pre_target_magnitude') == 0 and len(D['record_id']) == 6, dict(V.n)))
    # S-a: clean olmayan aile ve n1 olay
    Fa = dict(record_id=np.array(['a:g0_d0:0', 'a:g0_d0:1']), op_id=np.array(['g0_d0'] * 2), split=np.array(['train'] * 2), group_id=np.zeros(2, np.int64), topology_id=np.array(['base'] * 2),
              attack_family=np.array(['clean', 'C1']), se_code=np.array(['ok', 'ok']))
    V = au.Tally(); V.ctx = ('sa:g0', 'train'); ct = dict(CT); ct['events'] = {'g0_d0': 'none'}; au.derive_group('a', Fa, 0, 'train', ct, V, None)
    out.append(('on kosul bozulmasi "S-a clean olmayan aile" -> pre_family', V.count('pre_family') > 0, dict(V.n)))
    # filtre: se_code != ok ve feasible=0 satirlari satir kumesinde yok
    F = mk(se_code=np.array(['ok', 'ng', 'ok', 'ok', 'ok', 'ok', 'ok']), feasible=np.array([1, 1, 0, 1, 1, 1, 1]))
    V, D = run(F); out.append(('satir kumesi suzgeci: se_code != ok ve feasible = 0 satirlari atilir (5 satir kalir)', len(D['record_id']) == 5 and not V.n, dict(V.n)))
    # erisim politikasi
    L = au.AccessLog('t'); ok = True
    for sp, role, kind in (('test', 'stat', 'records'), ('cal', 'structural-check', 'records'), ('val', 'stat', 'records'), ('train', 'count', 'records'), ('test', 'stat', 'graph'), ('cal', 'stat', None)):
        try: L.log(os.path.abspath(au.__file__), role, split=sp, kind=kind); ok = False
        except RuntimeError: pass
    for sp, role, kind in (('test', 'count', 'records'), ('cal', 'count', 'graph'), ('val', 'structural-check', 'records'), ('train', 'stat', 'records')):
        try: L.log(os.path.abspath(au.__file__), role, split=sp, kind=kind)
        except RuntimeError: ok = False
    out.append(('AccessLog: test/cal yalniz count, val structural-check, egitim stat; yanlis rol RuntimeError', ok, ''))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workdir', default=None); ap.add_argument('--keep', action='store_true'); ap.add_argument('--groups-n', type=int, default=3)
    ap.add_argument('--proj-root', default=PROJ); ap.add_argument('--skip-39', action='store_true'); a = ap.parse_args()
    wd = os.path.abspath(a.workdir) if a.workdir else tempfile.mkdtemp(prefix='selftest_audit_strata_')
    if os.path.isdir(wd) and os.listdir(wd): shutil.rmtree(wd)
    os.makedirs(wd, exist_ok=True); proj = os.path.abspath(a.proj_root); fails = []
    def expect(cond, msg):
        print(('OK    ' if cond else 'FAIL  ') + msg)
        if not cond: fails.append(msg)
    # ---- 0) kart SHA'si ve kesim noktasi sayilari (kart §3 gate olcumu; yalniz egitim, stat)
    expect(sha(os.path.join(proj, au.CARD_REL)) == au.CARD_SHA == '5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848', 'kart tam SHA-256 5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848 (diskte ve denetcide sabitli)')
    for sysn in ('ieee14', 'ieee39'):
        c = CFG[sysn]; C, tg = train_groups(proj, sysn); pool = []
        for g in tg:
            D = np.load(os.path.join(proj, c['sb'], f'records_g{g}.npz'), allow_pickle=False)
            fam = D['attack_family'].astype(str); tm = np.asarray(D['target_magnitude'], np.float64); pool.append(tm[np.isin(fam, K4) & np.isfinite(tm)])
        n, q1, q2 = au.compute_cuts(np.concatenate(pool))
        expect((n, q1.hex(), q2.hex()) == c['gate'], f'{sysn}: egitim K4 havuzu n={n}, q1={q1.hex()}, q2={q2.hex()} = kart §3 gate olcumu (numpy {np.__version__})')
    # ---- 1) on kosul / erisim birim sinamalari
    for name, cond, info in unit_preconditions(): expect(cond, name + ('' if cond else f' ({info})'))
    # ---- 2) dogru cikti gecmeli
    systems = ['ieee14'] + ([] if a.skip_39 else ['ieee39'])
    for sysn in systems:
        C, tg = train_groups(proj, sysn); groups = tg[:a.groups_n]; gs = ','.join(map(str, groups))
        out = os.path.join(wd, sysn + '_correct'); rows, T = build_reference(proj, sysn, groups, out)
        R = au.run_audit(out, sysn, groups=set(groups), proj=proj)
        expect(R['pass_'], f"{sysn} dogru cikti: tum kontroller gecti ({R['n_checks']} kontrol; kalanlar: {R['failed_checks']})")
        if not R['pass_']:
            for k in R['failed_checks']: print('   ', k, json.dumps(R['checks'][k], ensure_ascii=False, default=str)[:700])
        expect(R['n_checks'] >= 40 and R['n_rows'] == len(rows) and R['delivery_verdict'] is False, f"{sysn}: kontrol sayisi {R['n_checks']}, satir {R['n_rows']} = referans {len(rows)}, alt kume kipi delivery_verdict=false")
        al = [json.loads(x) for x in open(os.path.join(out, 'audit_access_log.jsonl'))]
        expect(all(e.get('split', 'train') == 'train' or e['role'] == 'count' for e in al) and not any(e.get('split') in ('test', 'cal') and e['path'].endswith('.npz') for e in al),
               f'{sysn}: denetci erisim gunlugu: alt kume kosusunda test/cal/val kayit dosyasi acilmadi; points satirlari count rolunde')
        expect(R['train_only']['cuts']['q1_hex'] == json.loads(open(os.path.join(out, 'report.json')).read())['cuts']['q1'], f'{sysn}: denetcinin egitim kesim noktasi (alt kume) = bagimsiz referans')
        if sysn == 'ieee14':
            try: au.run_audit(out, sysn, groups=set(groups), proj=proj); expect(False, 'mevcut audit.json varken --overwrite olmadan reddetmeli')
            except FileExistsError: expect(True, 'mevcut audit.json varken --overwrite olmadan reddeder')
            expect(au.main([out, '--system', sysn, '--groups', gs, '--proj-root', proj]) == 2, 'CLI: overwrite yokken cikis kodu 2')
            expect(au.main([out, '--system', sysn, '--groups', gs, '--proj-root', proj, '--overwrite']) == 0, 'CLI: --overwrite ile yeniden kosum cikis kodu 0')
            full = json.dumps({k: R[k] for k in ('counts_5b', 'counts_l3', 'train_only', 'checks')}, default=str)
            expect('target_magnitude' not in full.replace('"pre_target_magnitude"', '').replace('pre_target_magnitude', '') and 'mean' not in full, 'audit.json: hedef buyukluk degeri/ortalama yok (yalniz sayim ve egitim kesim noktalari)')
    # ---- 2b) uretici bicimi (columns/rows) temiz kopya ve etiket SHA'sinin manifestte olmamasi: GECMELI
    for name, mut in (('columns_rows_form_clean', dict(report=_to_columns)), ('manifest_without_label_shas', dict(manifest=_mf_nolabels)), ('columns_rows_form_and_no_label_shas', dict(report=_to_columns, manifest=_mf_nolabels))):
        C, tg = train_groups(proj, 'ieee14'); groups = tg[:a.groups_n]; out = os.path.join(wd, 'p_' + name); build_reference(proj, 'ieee14', groups, out, mut)
        R = au.run_audit(out, 'ieee14', groups=set(groups), proj=proj)
        expect(R['pass_'], f"temiz kopya '{name}': tum kontroller gecti ({R['n_checks']} kontrol; kalanlar: {R['failed_checks']}; uyarilar: {len(R['warnings'])})")
        if name != 'columns_rows_form_clean': expect(any('etiket dosyasi SHA' in w for w in R['warnings']) or 'report' in mut, f"'{name}': eksik etiket SHA'lari yalniz uyari")
    # ---- 3) bozulmalar (IEEE14): ADI BELLI kontrolle kalmali
    C, tg = train_groups(proj, 'ieee14'); groups = tg[:a.groups_n]
    for name, mut, want in MUTATIONS:
        out = os.path.join(wd, 'm_' + name)
        try: build_reference(proj, 'ieee14', groups, out, mut)
        except Exception as ex: expect(False, f"bozulma '{name}': kurulamadi {ex!r}"); continue
        R = au.run_audit(out, 'ieee14', groups=set(groups), proj=proj)
        expect((not R['pass_']) and (not R['checks'][want]['pass_']), f"bozulma '{name}': kaldi, kontrol '{want}' kaldi (kalan kontroller: {R['failed_checks']})")
    if not a.keep and not a.workdir: shutil.rmtree(wd, ignore_errors=True)
    print('\nSONUC:', 'TUM BEKLENTILER KARSILANDI' if not fails else f'{len(fails)} BEKLENTI KARSILANMADI'); return 0 if not fails else 1


if __name__ == '__main__': sys.exit(main())
