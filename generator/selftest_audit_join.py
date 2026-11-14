# audit_join.py oz sinamasi (Z1-d A4): EGITIM gruplari + sentetik (mini) proje + sentetik bozulmus kopyalar. Test/cal/val kayit dosyalari ACILMAZ.
# Bu dosya uretici betikleri (join_table.py, code_test_join.py) acmaz/ice aktarmaz. Referans uretici ciktisi burada kartin metninden, skaler (satir satir) dongulerle, KENDI minimal kurgusuyla yazilir;
# generator/ altindan yalniz kardes audit_join.py ice aktarilir (kosturulacak denetci olarak). Yazdigi tek yer: calisma klasoru (--workdir; varsayilan scratchpad z1d_selftest).
#   python selftest_audit_join.py [--workdir DIR] [--keep] [--groups-n 3] [--skip-real] [--skip-39]      cikis kodu 0: tum beklentiler karsilandi
# Kapsam: (1) saf islev birim sinamalari; (2) mini sentetik proje (IEEE14 ve IEEE39 biciminde; tam kip: groups=None): temiz kopyalar GECER, kaynak duzeyinde ve cikti duzeyinde her bozulma ADI BELLI
#   kontrolu kaldirir; (3) gercek proje, yalniz EGITIM gruplari (--groups kipi): temiz kopya gecer, secili bozulmalar kalir.
import os, sys, re, json, shutil, hashlib, tempfile, argparse, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_join as au

PROJ = au.PROJ
DEFAULT_WD = r'C:\Users\kemal\AppData\Local\Temp\claude\313f99077fce4cd0\e3212fb4-8708-4263-9995-5aab8b05e190\scratchpad\z1d_selftest'
COLS = ('record_id', 'stage', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'parent_record_id', 'rec_file', 'rec_row', 'alog_file', 'alog_line', 'dsa_file', 'in_row_set',
        'graph_file', 'graph_row', 'loc_file', 'loc_row', 'strata_row', 'fp_file', 'fp_row')
DT = dict(stage='<U2', split='<U5', group_id='int64', pidx='int64', noise_id='int64', rec_file='int32', rec_row='int64', alog_file='int32', alog_line='int64', dsa_file='int32', in_row_set='bool',
          graph_file='int32', graph_row='int64', loc_file='int32', loc_row='int64', strata_row='int64', fp_file='int32', fp_row='int64')
FAMS = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
SPL = ('train', 'val', 'cal', 'test')
REAL = {
    'ieee14': dict(sa='runs/static_a_0411896d', sb='runs/static_b_0411896d'), 'ieee39': dict(sa='runs/ieee39_static_a_88d748d4', sb='runs/ieee39_static_b_88d748d4'),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


_SC = {}
def sha_c(p):
    k = (os.path.abspath(p), os.stat(p).st_mtime_ns, os.stat(p).st_size)
    if k not in _SC: _SC[k] = sha(p)
    return _SC[k]


def jl(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


def jw(p, o):
    with open(p, 'w', encoding='utf-8') as f: json.dump(o, f)


def label_keys(p):
    with open(p, encoding='utf-8') as f: return json.load(f, object_pairs_hook=lambda pr: tuple(k for k, _ in pr))


# ---------------------------------------------------------------- referans uretici ciktisi (kartin metninden, skaler dongulerle)
def build_output(proj, cfg, groups, out, mut=None):
    """Kartin §2-§3 kurallariyla uretici ciktisi kurar: join_table.npz, files.json, report.json, access_log.jsonl, schema.json, manifest.json. mut: bozulma kancalari."""
    mut = mut or {}; os.makedirs(out, exist_ok=True); pj = lambda r: os.path.join(proj, r)
    C = jl(pj(cfg['sb'] + '/constants.json')); SP = {int(k): v for k, v in C['group_splits'].items()}
    gl = sorted(g for g in SP if groups is None or g in groups)
    FL = []
    def add(path, kind): FL.append((path, kind))
    for d in cfg['dsa']: add(d + '/labels.json', 'dsa_labels')
    for d in cfg['dsa']: add(d + '/points.json', 'points')
    for g in gl: add(f"{cfg['sa']}/records_g{g}.npz", 'records_a')
    for g in gl: add(f"{cfg['sb']}/records_g{g}.npz", 'records_b')
    for g in gl: add(f"{cfg['sb']}/attack_log_g{g}.jsonl", 'attack_log')
    for t in ('sa', 'sb'):
        for g in gl: add(f"{cfg['graph']}/graph_records_{t}_g{g}.npz", 'graph')
    for t in ('sa', 'sb'):
        for g in gl: add(f"{cfg['loc']}/labels_loc_{t}_g{g}.npz", 'loc')
    add(f"{cfg['strata']}/strata_ids.npz", 'strata'); add(f"{cfg['sa']}/features_primary.npz", 'features_primary'); add(f"{cfg['sb']}/features_primary.npz", 'features_primary')
    if mut.get('reverse_files'): FL = FL[::-1]
    FI = {p: i for i, (p, k) in enumerate(FL)}
    K = [set(label_keys(pj(d + '/labels.json'))) for d in cfg['dsa']]
    STRid = np.load(pj(cfg['strata'] + '/strata_ids.npz'), allow_pickle=False)['record_id'].astype(str).tolist(); spos = {r: i for i, r in enumerate(STRid)}
    n_a = sum(1 for r in STRid if r.startswith('a:'))
    fpid = {}
    if cfg['fp_mode'] == 'record_id':
        for t, d in (('a', cfg['sa']), ('b', cfg['sb'])): fpid[t] = {r: i for i, r in enumerate(np.load(pj(d + '/features_primary.npz'), allow_pickle=False)['record_id'].astype(str).tolist())}
    rows = []
    for st in 'ab':
        for g in gl:
            D = np.load(pj(f"{cfg['sa' if st == 'a' else 'sb']}/records_g{g}.npz"), allow_pickle=False)
            rid, op, gid, spl, pid, nz, se = (D[k] for k in ('record_id', 'op_id', 'group_id', 'split', 'pidx', 'noise_id', 'se_code'))
            if st == 'b': par, fe = D['parent_record_id'], D['feasible']
            rank = 0
            for i in range(len(rid)):
                r = str(rid[i]); p = r.split(':'); o = p[1]
                sel = (str(se[i]) == 'ok') if st == 'a' else (int(fe[i]) == 1 and str(se[i]) == 'ok')
                dsa = -1
                for j, d in enumerate(cfg['dsa']):
                    if o in K[j]: dsa = FI.get(d + '/labels.json', -2); break
                row = dict(record_id=r, stage='sa' if st == 'a' else 'sb', op_id=o, group_id=int(o.split('_')[0][1:]), split=str(spl[i]), pidx=int(pid[i]), noise_id=int(nz[i]),
                           parent_record_id=str(par[i]) if st == 'b' else '', rec_file=FI.get(f"{cfg['sa' if st == 'a' else 'sb']}/records_g{g}.npz", -2), rec_row=i,
                           alog_file=FI.get(f"{cfg['sb']}/attack_log_g{g}.jsonl", -2) if st == 'b' else -1, alog_line=i if st == 'b' else -1, dsa_file=dsa, in_row_set=bool(sel),
                           graph_file=-1, graph_row=-1, loc_file=-1, loc_row=-1, strata_row=-1, fp_file=-1, fp_row=-1)
                if sel:
                    t = 'sa' if st == 'a' else 'sb'
                    row.update(graph_file=FI.get(f"{cfg['graph']}/graph_records_{t}_g{g}.npz", -2), graph_row=rank, loc_file=FI.get(f"{cfg['loc']}/labels_loc_{t}_g{g}.npz", -2), loc_row=rank,
                               strata_row=spos.get(r, -3), fp_file=FI.get(f"{cfg['sa' if st == 'a' else 'sb']}/features_primary.npz", -2))
                    if cfg['fp_mode'] == 'record_id': row['fp_row'] = fpid[st].get(r, -3)
                    else: row['fp_row'] = spos.get(r, -3) - (0 if st == 'a' else n_a)
                    rank += 1
                rows.append(row)
    T = {}
    for c in COLS:
        vals = [r[c] for r in rows]
        T[c] = np.array(vals, dtype=DT[c]) if c in DT else (np.array(vals) if vals else np.array([], '<U1'))
    if 'table' in mut: T = mut['table'](T, rows) or T
    if mut.get('drop_col'): T.pop(mut['drop_col'])
    np.savez_compressed(os.path.join(out, 'join_table.npz'), **T)
    # dosya tablosu
    FJ = [dict(path=p, sha256=sha_c(pj(p)), kind=k) for p, k in FL]
    if 'files' in mut: FJ = mut['files'](FJ) or FJ
    fmt = mut.get('files_format')
    if fmt == 'dict': jw(os.path.join(out, 'files.json'), {e['path']: dict(sha256=e['sha256'], kind=e['kind']) for e in FJ})
    elif fmt == 'wrapped': jw(os.path.join(out, 'files.json'), {'files': FJ})
    else: jw(os.path.join(out, 'files.json'), FJ)
    # rapor
    cell = {}
    for r in rows:
        c_ = cell.setdefault((r['split'], r['stage']), dict(rows=0, in_row_set=0, dsa_rows=0, ops=set()))
        c_['rows'] += 1; c_['in_row_set'] += int(r['in_row_set'])
        if r['dsa_file'] >= 0: c_['dsa_rows'] += 1; c_['ops'].add(r['op_id'])
    cells = [dict(split=k[0], stage=k[1], n_rows=v['rows'], n_in_row_set=v['in_row_set'], n_dsa_rows=v['dsa_rows'], n_dsa_op_ids=len(v['ops'])) for k, v in sorted(cell.items())]
    card = sha(pj(au.CARD_REL))
    REP = dict(card_sha256=card, system=cfg['name'], counts=cells, n_rows=len(rows))
    if mut.get('report_format') == 'columns':
        REP['counts'] = dict(columns=['split', 'stage', 'rows', 'rows_in_row_set', 'rows_dsa_file_ge0', 'distinct_op_id_with_dsa_key'], rows=[[c['split'], c['stage'], c['n_rows'], c['n_in_row_set'], c['n_dsa_rows'], c['n_dsa_op_ids']] for c in cells])
    elif mut.get('report_format') == 'nested':
        REP['counts'] = {f"{c['split']}/{c['stage']}": dict(n=c['n_rows'], in_row_set=c['n_in_row_set'], dsa_file_ge0=c['n_dsa_rows'], dsa_distinct_ops=c['n_dsa_op_ids']) for c in cells}
    if 'report' in mut: mut['report'](REP)
    jw(os.path.join(out, 'report.json'), REP)
    # uretici erisim gunlugu
    acc = []
    ALLOW = dict(records_a=list(au.REC_FIELDS), records_b=list(au.REC_FIELDS_B), attack_log=['record_id'], graph=['record_id'], loc=['record_id'], strata=['record_id'], dsa_labels=['op_id'],
                 points=['op_id', 'group_id', 'split'], features_primary=[cfg['fp_mode']])
    for p, k in FL:
        e = dict(path=p, sha256=sha_c(pj(p)), role='structural-check', fields=ALLOW[k])
        m = re.search(r'_g(\d+)\.', p)
        e['split'] = 'mixed' if k in ('dsa_labels', 'points', 'strata', 'features_primary') else SP[int(m.group(1))]
        acc.append(e)
    for d in (cfg['sb'], cfg['sa']):
        if os.path.isfile(pj(d + '/constants.json')) and (d == cfg['sb'] or 'constants.json' in jl(pj(cfg['locks']['Sa'])).get('static_a_files', {})):
            acc.append(dict(path=d + '/constants.json', sha256=sha_c(pj(d + '/constants.json')), role='structural-check', fields=['group_splits']))
    for r_ in cfg['locks'].values(): acc.append(dict(path=r_, sha256=sha_c(pj(r_)), role='lock'))
    if 'access' in mut: mut['access'](acc)
    with open(os.path.join(out, 'access_log.jsonl'), 'w') as f:
        for e in acc: f.write(json.dumps(e) + '\n')
    # sema
    SCH = dict(columns=[dict(name=c, dtype=(DT.get(c) or '<U'), meaning='-1 ya da "" = yok') for c in COLS], resolution='record_id -> op_id -> group_id', order='sa, sb; group_id artan; kaynak sirasi',
               file_kinds=list(au.KINDS), notes=['hicbir sutun model girdisi degildir'])
    if 'schema' in mut: mut['schema'](SCH)
    jw(os.path.join(out, 'schema.json'), SCH)
    MF = dict(card_file=au.CARD_REL, card_sha256=card, python=sys.version.split()[0], numpy=np.__version__, locks={r_: sha_c(pj(r_)) for r_ in cfg['locks'].values()},
              files={n_: sha(os.path.join(out, n_)) for n_ in ('join_table.npz', 'files.json', 'report.json', 'access_log.jsonl', 'schema.json')})
    if 'manifest' in mut: mut['manifest'](MF)
    jw(os.path.join(out, 'manifest.json'), MF)
    return rows, T


# ---------------------------------------------------------------- mini sentetik proje
MINI_SPLITS = {0: 'train', 1: 'train', 2: 'val', 3: 'test', 4: 'cal', 5: 'train'}
def mini_ops(g): return [f'g{g}_d0', f'g{g}_d1_drift1', f'g{g}_d2_n14']


def make_mini(root, mode, mut=None):
    """6 grup x 3 op_id; S-a grup basina 12 satir, S-b 108. Kayit/attack_log/graf/yerellestirme/katman/fp dosyalari ve kart-adli kilitler. Doner cfg. mut: kaynak duzeyi bozulma kancalari."""
    mut = mut or {}
    if os.path.isdir(root): shutil.rmtree(root)
    os.makedirs(os.path.join(root, 'on_kayit')); pj = lambda r: os.path.join(root, r)
    shutil.copy(os.path.join(PROJ, au.CARD_REL), pj(au.CARD_REL))
    D = dict(dsa=('runs/m_full', 'runs/m_ext'), sa='runs/m_sa', sb='runs/m_sb', graph='runs/m_graph', loc='runs/m_loc', strata='runs/m_strata')
    for d in set(v for k, v in D.items() if k != 'dsa'): os.makedirs(pj(d))
    for d in D['dsa']: os.makedirs(pj(d))
    splits = dict(MINI_SPLITS)
    if 'constants' in mut: splits = mut['constants'](splits) or splits
    cons = dict(NB=3, group_splits={str(g): s for g, s in splits.items()}); jw(pj(D['sb'] + '/constants.json'), cons); jw(pj(D['sa'] + '/constants.json'), cons)
    pts = [dict(op_id=o, group_id=g, split=MINI_SPLITS[g], band=0, th=[0.1, 0.2], G=1, event_type='none') for g in range(6) for o in mini_ops(g)]
    if 'points' in mut: pts = mut['points'](pts) or pts
    jw(pj('runs/m_full/points.json'), dict(points=pts[:9]))
    jw(pj('runs/m_ext/points.json'), dict(points=pts[9:]))
    allops = [o for g in range(6) for o in mini_ops(g)]
    k0 = allops[:6]; k1 = allops[9:15]
    if 'labels' in mut: k0, k1 = mut['labels'](k0, k1)
    with open(pj('runs/m_full/labels.json'), 'w') as f: json.dump({k: dict(G=1, y=0.5) for k in k0}, f)
    with open(pj('runs/m_ext/labels.json'), 'w') as f: json.dump({k: dict(G=1, y=0.5) for k in k1}, f)
    SEL = {}; IDS = {}
    for st in 'ab':
        for g in range(6):
            ids = []; op = []; pid = []; nz = []; par = []; se = []; fe = []
            idx = 0
            for oi, o in enumerate(mini_ops(g)):
                for k in range(4):
                    for fam in ((None,) if st == 'a' else FAMS):
                        ids.append(f'a:{o}:{k}' if st == 'a' else f'b:{o}:{k}:{fam}'); op.append(o); pid.append(oi); nz.append(k); par.append(f'a:{o}:{k}')
                        se.append('nc' if idx % 7 == 3 else 'ok'); fe.append(0 if idx % 5 == 2 else 1); idx += 1
            A = dict(record_id=np.array(ids), op_id=np.array(op), group_id=np.full(len(ids), g, np.int64), split=np.array([splits.get(g, MINI_SPLITS[g])] * len(ids)), pidx=np.array(pid, np.int64), noise_id=np.array(nz, np.int64),
                     se_code=np.array(se), z=np.random.RandomState(g).rand(len(ids), 3))
            if st == 'b': A.update(parent_record_id=np.array(par), feasible=np.array(fe, np.int64))
            if 'rec' in mut: A = mut['rec'](st, g, A) or A
            np.savez_compressed(pj(f"{D['sa' if st == 'a' else 'sb']}/records_g{g}.npz"), **A)
            sel = (A['se_code'] == 'ok') if st == 'a' else ((A['feasible'] == 1) & (A['se_code'] == 'ok'))
            SEL[(st, g)] = sel; IDS[(st, g)] = A['record_id']
            rs = A['record_id'][sel]
            gi = rs
            if 'graph' in mut: gi = mut['graph'](st, g, gi)
            np.savez_compressed(pj(f"{D['graph']}/graph_records_{'sa' if st == 'a' else 'sb'}_g{g}.npz"), record_id=gi, J=np.zeros(len(gi)))
            li = rs
            if 'loc' in mut: li = mut['loc'](st, g, li)
            np.savez_compressed(pj(f"{D['loc']}/labels_loc_{'sa' if st == 'a' else 'sb'}_g{g}.npz"), record_id=li, y=np.zeros(len(li)))
            if st == 'b':
                lines = [json.dumps(dict(record_id=str(r), family=str(r).split(':')[3], feasible=1, tries=[dict(x=1)], target_buses=[1, 2])) for r in A['record_id']]
                if 'alog' in mut: lines = mut['alog'](g, lines)
                with open(pj(f"{D['sb']}/attack_log_g{g}.jsonl"), 'wb') as f:
                    f.write(((('\r\n' if g == 0 else '\n')).join(lines) + ('\r\n' if g == 0 else '\n')).encode('utf-8'))
    srt = np.concatenate([IDS[(st, g)][SEL[(st, g)]] for st in 'ab' for g in range(6)])
    if 'strata' in mut: srt = mut['strata'](srt)
    np.savez_compressed(pj(D['strata'] + '/strata_ids.npz'), record_id=srt, stage=np.array(['x'] * len(srt)))
    for st in 'ab':
        ids = np.concatenate([IDS[(st, g)][SEL[(st, g)]] for g in range(6)])
        if mode == 'record_id': arr = dict(record_id=ids, z=np.zeros((len(ids), 2)))
        else: arr = dict(topology_id=np.array(['n1:Line_1' if au.N1_OP.search(i.split(':')[1]) else 'base' for i in ids]), z=np.zeros((len(ids), 2)))
        if 'fp' in mut: arr = mut['fp'](st, arr) or arr
        np.savez_compressed(pj(f"{D['sa' if st == 'a' else 'sb']}/features_primary.npz"), **arr)
    # kilitler
    sa_files = {f'records_g{g}.npz': sha(pj(f"{D['sa']}/records_g{g}.npz")) for g in range(6)}; sa_files['features_primary.npz'] = sha(pj(D['sa'] + '/features_primary.npz')); sa_files['constants.json'] = sha(pj(D['sa'] + '/constants.json'))
    sb_files = {f'records_g{g}.npz': sha(pj(f"{D['sb']}/records_g{g}.npz")) for g in range(6)}; sb_files.update({f'attack_log_g{g}.jsonl': sha(pj(f"{D['sb']}/attack_log_g{g}.jsonl")) for g in range(6)})
    sb_files['features_primary.npz'] = sha(pj(D['sb'] + '/features_primary.npz')); sb_files['constants.json'] = sha(pj(D['sb'] + '/constants.json'))
    gr_files = {f'graph_records_{t}_g{g}.npz': sha(pj(f"{D['graph']}/graph_records_{t}_g{g}.npz")) for t in ('sa', 'sb') for g in range(6)}
    lc_files = {f'labels_loc_{t}_g{g}.npz': sha(pj(f"{D['loc']}/labels_loc_{t}_g{g}.npz")) for t in ('sa', 'sb') for g in range(6)}
    L = dict(root='on_kayit/lk_root.json', Sa='on_kayit/lk_sa.json', Sb='on_kayit/lk_sb.json', G='on_kayit/lk_g.json', Z1c='on_kayit/lk_z1c.json', Z1b='on_kayit/lk_z1b.json')
    shas = {}
    def wl(name, o): jw(pj(L[name]), o); shas[name] = sha(pj(L[name]))
    root_o = dict(analysis_set=dict(runs=list(D['dsa'])), sha256={f'{d}/{n}': sha(pj(f'{d}/{n}')) for d in D['dsa'] for n in ('labels.json', 'points.json')})
    lk = dict(root=root_o, Sa=dict(run_dir=D['sa'], static_a_files=sa_files), Sb=dict(run_dir=D['sb'], static_b_files=sb_files))
    if 'lock' in mut: mut['lock'](lk)
    wl('root', lk['root']); wl('Sa', lk['Sa']); wl('Sb', lk['Sb'])
    gl_o = dict(graph_dir=D['graph'], graph_files=gr_files, sa_lock=L['Sa'], sa_lock_sha=shas['Sa'], sb_lock=L['Sb'], sb_lock_sha=shas['Sb'], root_lock=L['root'], root_lock_sha=shas['root'])
    wl('G', gl_o)
    z_o = dict(dir=D['loc'], files=lc_files, lock_files={L[k]: shas[k] for k in ('root', 'G', 'Sa', 'Sb')}); wl('Z1c', z_o)
    b_o = dict(dir=D['strata'], files={'strata_ids.npz': sha(pj(D['strata'] + '/strata_ids.npz'))}, lock_files={L[k]: shas[k] for k in ('root', 'G', 'Sa', 'Sb', 'Z1c')}); wl('Z1b', b_o)
    if 'post_lock' in mut: mut['post_lock'](root)
    rs = lambda st: int(sum(int(SEL[(st, g)].sum()) for g in range(6)))
    exp = dict(n_a_group=12, n_b_group=108, rows_a=72, rows_b=648, n_groups=6, n_points=18, n_keys_file=6, n_dsa_ops=12, dsa_rows_a=48, dsa_rows_b=432, nodsa_a=24, nodsa_b=216, rowset_a=rs('a'), rowset_b=rs('b'))
    return dict(name='mini' + mode, dsa=D['dsa'], sa=D['sa'], sb=D['sb'], graph=D['graph'], loc=D['loc'], strata=D['strata'], fp_mode=mode, locks=L, exp=exp)


# ---------------------------------------------------------------- birim sinamalari (saf islevler)
def unit_tests():
    out = []
    P = au.parse_rid
    out.append(('parse_rid a/b bicimleri', P('a:g0_d0:3') == ('a', 'g0_d0', 3, None) and P('b:g59_d4_n14:1:C2-F') == ('b', 'g59_d4_n14', 1, 'C2-F') and P('x:g0_d0:1') is None and P('b:g0_d0:1') is None and P('a:g0_d0') is None, ''))
    out.append(('group_of_op', au.group_of_op('g59_d4_n14') == 59 and au.group_of_op('g0_d0') == 0 and au.group_of_op('zz') == -1, ''))
    out.append(('seq_equal: bit duzeyi dizi esitligi', au.seq_equal(np.array(['a', 'b']), np.array(['a', 'b'])) and not au.seq_equal(np.array(['a', 'b']), np.array(['b', 'a'])) and not au.seq_equal(np.array(['a']), np.array(['a', 'b'])) and not au.seq_equal(None, np.array(['a'])), ''))
    # attack_log: evrensel satir sonu
    tmp = os.path.join(tempfile.mkdtemp(prefix='ajt_'), 'x.jsonl')
    raw = b'{"record_id": "r0", "k": [1,2]}\r\n{"record_id": "r1"}\n{"k": 1, "record_id": "r2", "n": {"record_id": "inner"}}\r\n{"record_id": "r3\xe2\x80\xa8x"}\r\n'
    open(tmp, 'wb').write(raw); ids, bad = au.load_alog_ids(tmp)
    out.append(('load_alog_ids: CRLF/LF karisik, U+2028 satiri bolmez, yalniz ust duzey record_id', ids == ['r0', 'r1', 'r2', 'r3\u2028x'] and bad == 0, ids))
    open(tmp, 'wb').write(b'{"record_id": "r0"}\n\n{"a": 1}\nnot json\n'); ids, bad = au.load_alog_ids(tmp)
    out.append(('load_alog_ids: bos satir, record_id\'siz ve bozuk satir bozuk sayilir ve satir sayisi korunur', len(ids) == 4 and bad == 3, (ids, bad)))
    # labels / points hook
    open(tmp, 'w').write(json.dumps({'a': {'x': [1, 2]}, 'b': {'y': 3}, 'c': 1}))
    out.append(('load_label_keys: yalniz ust duzey anahtarlar', au.load_label_keys(tmp) == ('a', 'b', 'c'), ''))
    open(tmp, 'w').write(json.dumps({'a': 1, 'a2': 2}).replace('"a2"', '"a"'))
    out.append(('load_label_keys: tekrarlanan anahtar tekrar olarak gorunur', au.load_label_keys(tmp) == ('a', 'a'), ''))
    open(tmp, 'w').write(json.dumps({'points': [dict(op_id='g0_d0', group_id=0, split='train', th=[1, 2], u=dict(x=1)), dict(op_id='g1_d0', group_id=1, split='val', V={'op_id': 'bogus'})]}))
    out.append(('load_points: yalniz op_id, group_id, split', au.load_points(tmp) == [('g0_d0', 0, 'train'), ('g1_d0', 1, 'val')], ''))
    # kimlik kosullari
    def mkF(**ov):
        n = 4; F = dict(record_id=np.array([f'b:g0_d0:{k}:{f}' for k, f in ((0, 'C1'), (1, 'D1'), (2, 'C3'), (3, 'D3'))]), op_id=np.array(['g0_d0'] * n), group_id=np.zeros(n, np.int64), split=np.array(['train'] * n),
                        pidx=np.zeros(n, np.int64), noise_id=np.arange(n, dtype=np.int64), se_code=np.array(['ok'] * n), parent_record_id=np.array([f'a:g0_d0:{k}' for k in range(n)]), feasible=np.ones(n, np.int64))
        F.update(ov); return F
    V = au.check_identity('b', mkF(), 0, 'train', 4); out.append(('check_identity: temiz sentetik grup ihlalsiz', not +V, dict(V)))
    cases = [('S-b dosyasinda a: oneki', dict(record_id=np.array(['a:g0_d0:0', 'b:g0_d0:1:D1', 'b:g0_d0:2:C3', 'b:g0_d0:3:D3'])), 'pre_record_id'),
             ('bilinmeyen aile', dict(record_id=np.array(['b:g0_d0:0:X9', 'b:g0_d0:1:D1', 'b:g0_d0:2:C3', 'b:g0_d0:3:D3'])), 'pre_record_id'),
             ('k > 3', dict(record_id=np.array(['b:g0_d0:7:C1', 'b:g0_d0:1:D1', 'b:g0_d0:2:C3', 'b:g0_d0:3:D3'])), 'pre_record_id'),
             ('op_id cozumu kayit op_id ile farkli', dict(op_id=np.array(['g0_d0', 'g0_d1', 'g0_d0', 'g0_d0'])), 'pre_record_id'),
             ('split constants ile farkli', dict(split=np.array(['train', 'val', 'train', 'train'])), 'pre_split_group'),
             ('group_id dosya grubu ile farkli', dict(group_id=np.array([0, 0, 3, 0], np.int64)), 'pre_split_group'),
             ('noise_id != k', dict(noise_id=np.array([0, 1, 2, 0], np.int64)), 'ext_noise_id_k'),
             ('parent != a:op:k', dict(parent_record_id=np.array(['a:g0_d0:0', 'a:g0_d0:1', 'a:g0_d0:3', 'a:g0_d0:3'])), 'ext_parent_matches_id'),
             ('alan uzunluklari farkli', dict(se_code=np.array(['ok'] * 3)), 'pre_source_fields')]
    for name, ov, want in cases:
        V = au.check_identity('b', mkF(**ov), 0, 'train', 4); out.append((f'check_identity bozulmasi "{name}" -> {want}', V[want] > 0, dict(V)))
    V = au.check_identity('b', mkF(), 0, 'train', 5); out.append(('check_identity: satir sayisi beklenenden farkli -> pre_row_counts', V['pre_row_counts'] > 0, dict(V)))
    F = mkF(se_code=np.array(['ok', 'nc', 'ok', 'ok']), feasible=np.array([1, 1, 0, 1])); m = au.row_set_mask('b', F)
    out.append(('row_set_mask: S-b feasible=1 ve se_code=ok', m.tolist() == [True, False, False, True], m.tolist()))
    m = au.row_set_mask('a', dict(se_code=np.array(['ok', 'nonconv'])))
    out.append(('row_set_mask: S-a se_code=ok', m.tolist() == [True, False], ''))
    # rapor bicimleri
    cells = [dict(split='train', stage='sa', n_rows=5, n_in_row_set=4, n_dsa_rows=3, n_dsa_op_ids=2)]
    def same(rep): c, cf = au.extract_cells(rep); return c.get(('train', 'sa')) == dict(rows=5, in_row_set=4, dsa_rows=3, dsa_ops=2) and not cf
    out.append(('extract_cells: satir listesi bicimi', same(dict(c=cells)), au.extract_cells(dict(c=cells))))
    out.append(('extract_cells: columns/rows bicimi', same(dict(c=dict(columns=['split', 'stage', 'rows', 'rows_in_row_set', 'rows_dsa_file_ge0', 'distinct_op_id_with_dsa_key'], rows=[['train', 'sa', 5, 4, 3, 2]]))), ''))
    out.append(('extract_cells: bolme/asama anahtarli ic ice sozluk', same(dict(c={'train': {'sa': dict(n=5, in_row_set=4, dsa_file_ge0=3, dsa_distinct_ops=2)}})), au.extract_cells(dict(c={'train': {'sa': dict(n=5, in_row_set=4, dsa_file_ge0=3, dsa_distinct_ops=2)}}))))
    out.append(('extract_cells: train/sa bilesik anahtar', same(dict(c={'train/sa': dict(n=5, in_row_set=4, dsa_file_ge0=3, dsa_distinct_ops=2)})), ''))
    out.append(('extract_cells: metrik -> bolme -> asama sirasi', same(dict(rows={'train': {'sa': 5}}, in_row_set={'train': {'sa': 4}}, dsa_rows={'train': {'sa': 3}}, dsa_ops={'train': {'sa': 2}})), au.extract_cells(dict(rows={'train': {'sa': 5}}))))
    c, cf = au.extract_cells(dict(a=[dict(split='train', stage='sa', n_rows=5)], b=[dict(split='train', stage='sa', n_rows=6)]))
    out.append(('extract_cells: celisen degerler celiski olarak bildirilir', bool(cf), cf))
    out.append(('report_hygiene: test/cal dugumunde ortalama ve kesirli sayi ihlal', au.report_hygiene(dict(test=dict(mean=0.5)))[0] > 0 and au.report_hygiene(dict(rows=[dict(split='cal', stage='sa', n=3, x=0.25)]))[0] > 0
                and au.report_hygiene(dict(rows=[dict(split='train', stage='sa', n=3, x=0.25)]))[0] == 0 and au.report_hygiene(dict(rows=[dict(split='test', stage='sa', n=3)]))[0] == 0, ''))
    cs = au.count_split_cells(np.array(['train', 'train', 'test']), np.array(['sa', 'sa', 'sb']), np.array([True, False, True]), np.array([0, -1, 1]), np.array(['o1', 'o2', 'o3']))
    out.append(('count_split_cells', cs == {('train', 'sa'): dict(rows=2, in_row_set=1, dsa_rows=1, dsa_ops=1), ('test', 'sb'): dict(rows=1, in_row_set=1, dsa_rows=1, dsa_ops=1)}, cs))
    ff = au.parse_files_json([dict(path='./a/b', sha256='x', kind='k')], PROJ), au.parse_files_json({'a/b': dict(sha256='x', kind='k')}, PROJ), au.parse_files_json({'files': [dict(rel_path='a\\b', sha='x', type='k')]}, PROJ)
    out.append(('parse_files_json: liste, yol-sozlugu, sarmalayici; yol normalizasyonu', all(x == [('a/b', 'x', 'k')] for x in ff) and au.parse_files_json(5, PROJ) is None, ff))
    # erisim politikasi
    L = au.AccessLog('t'); ok = True; me = os.path.abspath(au.__file__)
    for sp, role, kind in (('test', 'structural-check', 'records'), ('cal', 'structural-check', 'records'), ('val', 'count', 'records'), ('train', 'count', 'graph'), ('test', 'stat', 'loc'), ('mixed', 'structural-check', None), ('cal', 'stat', None)):
        try: L.log(me, role, split=sp, kind=kind); ok = False
        except RuntimeError: pass
    for sp, role, kind in (('test', 'count', 'records'), ('cal', 'count', 'graph'), ('val', 'structural-check', 'records'), ('train', 'structural-check', 'alog'), ('mixed', 'count', None)):
        try: L.log(me, role, split=sp, kind=kind)
        except RuntimeError: ok = False
    out.append(('AccessLog: train/val structural-check, test/cal ve mixed count; yanlis rol RuntimeError', ok, ''))
    return out


# ---------------------------------------------------------------- bozulmalar
def _first(T, pred):
    return int(next(i for i in range(len(T['record_id'])) if pred(T, i)))


def tamper_col(c):
    def f(T, rows):
        a = T[c].copy()
        if c in ('record_id', 'op_id'): i = 5; a[i] = 'x' + a[i][1:]
        elif c == 'stage': i = 5; a[i] = 'sb' if a[i] == 'sa' else 'sa'
        elif c == 'split': i = 5; a[i] = 'val' if a[i] != 'val' else 'train'
        elif c in ('group_id', 'pidx', 'noise_id'): i = 5; a[i] += 1
        elif c == 'parent_record_id': i = _first(T, lambda T, i: T['stage'][i] == 'sb'); a[i] = 'x' + a[i][1:]
        elif c in ('rec_file',): i = 5; a[i] += 1
        elif c == 'rec_row': i = 5; a[i] += 1
        elif c in ('alog_file', 'alog_line'): i = _first(T, lambda T, i: T['stage'][i] == 'sb'); a[i] += 1
        elif c == 'dsa_file': i = _first(T, lambda T, i: T['dsa_file'][i] >= 0); a[i] = -1
        elif c == 'in_row_set': i = _first(T, lambda T, i: True); a[i] = ~a[i]
        else: i = _first(T, lambda T, i: bool(T['in_row_set'][i])); a[i] += 1
        T[c] = a
    return f


PTR_OF = dict(rec_file='ptr_records', rec_row='ptr_records', alog_file='ptr_attack_log', alog_line='ptr_attack_log', dsa_file='ptr_dsa', in_row_set='ptr_records', graph_file='ptr_graph', graph_row='ptr_graph',
              loc_file='ptr_loc', loc_row='ptr_loc', strata_row='ptr_strata', fp_file='ptr_fp_stage_file')


def t_dtype(c, dt):
    def f(T, rows): T[c] = T[c].astype(dt)
    return f
def t_swap(T, rows):
    i = 20
    for k in T: T[k] = T[k].copy(); T[k][[i, i + 1]] = T[k][[i + 1, i]]
def t_dup_row(T, rows):
    for k in T: T[k] = np.concatenate([T[k], T[k][:1]])
def t_drop_row(T, rows):
    for k in T: T[k] = np.delete(T[k], 7, axis=0)
def f_sha(FJ): FJ[5]['sha256'] = '0' * 64
def f_kind(FJ): FJ[5]['kind'] = 'graph'
def f_extra(FJ): FJ.append(dict(path='runs/other/x.npz', sha256='1' * 64, kind='graph'))
def f_missing(FJ): del FJ[10]
def f_dup(FJ): FJ.append(dict(FJ[3]))
def r_card(R): R['card_sha256'] = '0' * 64
def r_cnt(met):
    def f(R): R['counts'][-1][met] += 1
    return f
def r_drop(met):
    def f(R): del R['counts'][-1][met]
    return f
def r_hyg(R): R['counts'].append(dict(split='test', stage='sb', n_rows=1, n_in_row_set=1, n_dsa_rows=0, n_dsa_op_ids=0, mean=0.5))
def m_out(MF): MF['files']['report.json'] = '3' * 64
def m_lock(MF): MF['locks'].pop(next(iter(MF['locks'])))
def m_card(MF): MF['card_sha256'] = '5' * 64
def m_py(MF): del MF['python']
def m_np(MF): del MF['numpy']
def m_nosrc(MF): pass
def s_col(SC): del SC['columns'][4]
def s_kind(SC): SC['file_kinds'].remove('graph')
def a_role(acc): next(e for e in acc if e.get('path', '').endswith('points.json'))['role'] = 'count'
def a_role2(acc): next(e for e in acc if '/records_g' in e.get('path', ''))['role'] = 'stat'
def a_mixed(acc): next(e for e in acc if e.get('path', '').endswith('points.json'))['split'] = 'train'
def a_field(acc): next(e for e in acc if '/records_g' in e.get('path', ''))['fields'].append('z')
def a_field2(acc): next(e for e in acc if e.get('path', '').endswith('strata_ids.npz'))['fields'] = ['record_id', 'stage']
def a_cov(acc): acc.remove(next(e for e in acc if 'graph_records' in e.get('path', '')))
def a_sha(acc): next(e for e in acc if '/records_g' in e.get('path', ''))['sha256'] = '6' * 64
def a_unk(acc): acc.append(dict(path='runs/other/records_g1.npz', sha256='7' * 64, role='structural-check', split='train'))
def a_split(acc): e = next(e for e in acc if 'attack_log_g' in e.get('path', '')); e['split'] = 'test' if e['split'] != 'test' else 'train'
def a_const(acc): acc.remove(next(e for e in acc if e.get('path', '').endswith('constants.json')))


# ordered: (ad, uretici mut, beklenen kalan kontrol)
OUT_CASES = [
    ('wrong_dtype_group_id_int32', dict(table=t_dtype('group_id', 'int32')), 'layout_dtypes_shapes'),
    ('wrong_dtype_rec_file_int64', dict(table=t_dtype('rec_file', 'int64')), 'layout_dtypes_shapes'),
    ('wrong_dtype_stage_U3', dict(table=t_dtype('stage', '<U3')), 'layout_dtypes_shapes'),
    ('wrong_dtype_split_U6', dict(table=t_dtype('split', '<U6')), 'layout_dtypes_shapes'),
    ('wrong_dtype_in_row_set_uint8', dict(table=t_dtype('in_row_set', 'uint8')), 'layout_dtypes_shapes'),
    ('wrong_dtype_strata_row_int32', dict(table=t_dtype('strata_row', 'int32')), 'layout_dtypes_shapes'),
    ('missing_column_loc_row', dict(drop_col='loc_row'), 'layout_keys'),
    ('rows_reordered', dict(table=t_swap), 'row_order'),
    ('missing_row', dict(table=t_drop_row), 'row_set'),
    ('duplicated_row', dict(table=t_dup_row), 'row_set'),
    ('files_json_wrong_sha', dict(files=f_sha), 'files_json_sha'),
    ('files_json_wrong_kind', dict(files=f_kind), 'files_json_kinds'),
    ('files_json_extra_entry', dict(files=f_extra), 'files_json_set'),
    ('files_json_missing_entry', dict(files=f_missing), 'files_json_set'),
    ('files_json_duplicate_entry', dict(files=f_dup), 'files_json_set'),
    ('report_wrong_card_sha', dict(report=r_card), 'report_card_sha'),
    ('report_rows_off_by_one', dict(report=r_cnt('n_rows')), 'report_counts_rows'),
    ('report_in_row_set_off_by_one', dict(report=r_cnt('n_in_row_set')), 'report_counts_in_row_set'),
    ('report_dsa_rows_off_by_one', dict(report=r_cnt('n_dsa_rows')), 'report_counts_dsa_rows'),
    ('report_dsa_ops_off_by_one', dict(report=r_cnt('n_dsa_op_ids')), 'report_counts_dsa_ops'),
    ('report_metric_missing_dsa_ops', dict(report=lambda R: [c.pop('n_dsa_op_ids') for c in R['counts']]), 'report_counts_dsa_ops'),
    ('report_cell_missing_rows', dict(report=r_drop('n_rows')), 'report_counts_rows'),
    ('report_test_row_with_mean', dict(report=r_hyg), 'report_hygiene'),
    ('manifest_wrong_output_sha', dict(manifest=m_out), 'manifest'),
    ('manifest_lock_sha_missing', dict(manifest=m_lock), 'manifest'),
    ('manifest_card_sha_wrong', dict(manifest=m_card), 'manifest'),
    ('manifest_python_version_missing', dict(manifest=m_py), 'manifest'),
    ('manifest_numpy_version_missing', dict(manifest=m_np), 'manifest'),
    ('schema_column_missing', dict(schema=s_col), 'schema_columns'),
    ('schema_kind_missing', dict(schema=s_kind), 'schema_kinds'),
    ('access_points_role_count', dict(access=a_role), 'producer_access_log'),
    ('access_records_role_stat', dict(access=a_role2), 'producer_access_log'),
    ('access_points_split_not_mixed', dict(access=a_mixed), 'producer_access_log'),
    ('access_records_field_outside_allowlist', dict(access=a_field), 'producer_access_log'),
    ('access_strata_field_outside_allowlist', dict(access=a_field2), 'producer_access_log'),
    ('access_graph_entry_missing', dict(access=a_cov), 'producer_access_log'),
    ('access_wrong_sha', dict(access=a_sha), 'producer_access_log'),
    ('access_unknown_data_file', dict(access=a_unk), 'producer_access_log'),
    ('access_attack_log_split_wrong', dict(access=a_split), 'producer_access_log'),
    ('access_constants_missing', dict(access=a_const), 'producer_access_log'),
] + [('tampered_column_' + c, dict(table=tamper_col(c)), 'col_' + c) for c in COLS]
CLEAN_VARIANTS = [('clean_files_reversed_order', dict(reverse_files=True)), ('clean_files_dict_format', dict(files_format='dict')), ('clean_files_wrapped_format', dict(files_format='wrapped')),
                  ('clean_report_columns_rows', dict(report_format='columns')), ('clean_report_nested', dict(report_format='nested'))]

# kaynak duzeyi bozulmalar (mini proje): (ad, make_mini mut, kalmasi gereken kontroller (hepsi), uretici cikti mut)
def sw(a, i, j): a = a.copy(); a[[i, j]] = a[[j, i]]; return a
def _rec_edit(fn, only=('b', 1)):
    def f(st, g, A):
        if (st, g) == only: A = {k: v.copy() for k, v in A.items()}; fn(A); return A
    return f
def _se(A): A['record_id'][2] = 'x' + A['record_id'][2]
SRC_CASES = [
    ('src_graph_order_swapped', dict(graph=lambda st, g, ids: sw(ids, 0, 1) if (st, g) == ('b', 0) else ids), ['pre_graph_order']),
    ('src_loc_order_swapped', dict(loc=lambda st, g, ids: sw(ids, 0, 1) if (st, g) == ('a', 1) else ids), ['pre_loc_order']),
    ('src_graph_row_missing', dict(graph=lambda st, g, ids: ids[1:] if (st, g) == ('a', 0) else ids), ['pre_graph_order']),
    ('src_attack_log_lines_swapped', dict(alog=lambda g, ls: ls[:3] + [ls[4], ls[3]] + ls[5:] if g == 1 else ls), ['pre_alog_lines']),
    ('src_attack_log_line_missing', dict(alog=lambda g, ls: ls[:-1] if g == 2 else ls), ['pre_alog_lines']),
    ('src_attack_log_line_without_record_id', dict(alog=lambda g, ls: ls[:2] + ['{"family": "C1"}'] + ls[3:] if g == 0 else ls), ['pre_alog_lines']),
    ('src_strata_order_swapped', dict(strata=lambda ids: sw(ids, 3, 4)), ['pre_strata_order']),
    ('src_strata_row_dropped', dict(strata=lambda ids: ids[:-1]), ['pre_strata_order']),
    ('src_fp_swapped_or_short', dict(fp=lambda st, arr: ({k: (v[:-1] if st == 'b' else v) for k, v in arr.items()} if True else None)), ['pre_fp_rows']),
    ('src_labels_overlap', dict(labels=lambda k0, k1: (k0, k1[:5] + [k0[0]])), ['pre_dsa_keys']),
    ('src_labels_key_not_in_points', dict(labels=lambda k0, k1: (k0[:5] + ['g9_d9'], k1)), ['pre_dsa_keys']),
    ('src_labels_wrong_count', dict(labels=lambda k0, k1: (k0[:5], k1)), ['pre_dsa_keys']),
    ('src_points_duplicate_op', dict(points=lambda pts: pts[:8] + [dict(pts[0])] + pts[9:]), ['pre_points_union']),
    ('src_points_split_inconsistent', dict(points=lambda pts: [dict(p, split='test') if p['op_id'] == 'g0_d0' else p for p in pts]), ['pre_points_union']),
    ('src_record_id_duplicate', dict(rec=_rec_edit(lambda A: A['record_id'].__setitem__(3, A['record_id'][2]))), ['pre_record_id']),
    ('src_record_id_bad_prefix', dict(rec=_rec_edit(lambda A: A['record_id'].__setitem__(2, 'c' + A['record_id'][2][1:]))), ['pre_record_id']),
    ('src_parent_missing', dict(rec=_rec_edit(lambda A: A['parent_record_id'].__setitem__(0, 'a:g1_d0:9'))), ['pre_record_id']),
    ('src_op_id_differs_from_record_id', dict(rec=_rec_edit(lambda A: A['op_id'].__setitem__(5, 'g1_d1_drift1'))), ['pre_record_id']),
    ('src_split_differs_from_constants', dict(rec=_rec_edit(lambda A: A['split'].__setitem__(5, 'val'))), ['pre_split_group']),
    ('src_group_id_differs', dict(rec=_rec_edit(lambda A: A['group_id'].__setitem__(5, 4))), ['pre_split_group']),
    ('src_noise_id_differs_from_k', dict(rec=_rec_edit(lambda A: A['noise_id'].__setitem__(1, 3))), ['ext_noise_id_k']),
    ('src_row_count_wrong', dict(rec=lambda st, g, A: {k: v[:-1] for k, v in A.items()} if (st, g) == ('a', 3) else None), ['pre_row_counts']),
    ('src_record_file_changed_after_lock', dict(post_lock=lambda root: open(os.path.join(root, 'runs/m_full/points.json'), 'ab').write(b' ')), ['source_files_sha']),
    ('src_lock_sha_wrong', dict(lock=lambda lk: lk['Sb']['static_b_files'].__setitem__('records_g1.npz', '8' * 64)), ['source_files_sha']),
    ('src_lock_entry_missing', dict(lock=lambda lk: lk['Sb']['static_b_files'].pop('attack_log_g1.jsonl')), ['source_files_sha']),
    ('src_lock_run_dir_wrong', dict(lock=lambda lk: lk['Sa'].__setitem__('run_dir', 'runs/other')), ['locks']),
    ('src_constants_group_count_wrong', dict(constants=lambda s: {k: v for k, v in s.items() if k != 5}), ['constants']),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workdir', default=DEFAULT_WD); ap.add_argument('--keep', action='store_true'); ap.add_argument('--groups-n', type=int, default=3)
    ap.add_argument('--proj-root', default=PROJ); ap.add_argument('--skip-real', action='store_true'); ap.add_argument('--skip-39', action='store_true'); a = ap.parse_args()
    wd = os.path.abspath(a.workdir)
    if os.path.isdir(wd): shutil.rmtree(wd)
    os.makedirs(wd); proj = os.path.abspath(a.proj_root); fails = []; tally = [0]
    def expect(cond, msg):
        tally[0] += 1; print(('OK    ' if cond else 'FAIL  ') + msg)
        if not cond: fails.append(msg)
    def audit(out, system, cfg=None, groups=None):
        return au.run_audit(out, system, groups=groups, proj=(MINI_ROOT if cfg is not None else proj), cfg=cfg)
    def show(R):
        for k in R['failed_checks']: print('   ', k, json.dumps(R['checks'][k], ensure_ascii=False, default=str)[:600])
    # ---- 0) kart SHA'si
    expect(sha(os.path.join(proj, au.CARD_REL)) == au.CARD_SHA == '4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d', 'kart tam SHA-256 4209f6c0...772b8d (diskte ve denetcide sabitli)')
    # ---- 1) birim sinamalari
    for name, cond, info in unit_tests(): expect(cond, 'birim: ' + name + ('' if cond else f' ({info})'))
    # ---- 2) mini sentetik proje (tam kip)
    global MINI_ROOT
    for mode in ('record_id', 'topology_id'):
        tag = 'mini_' + mode; MINI_ROOT = os.path.join(wd, tag, 'proj'); cfg = make_mini(MINI_ROOT, mode); res = os.path.join(wd, tag, 'out')
        out = os.path.join(res, 'clean'); rows, T = build_output(MINI_ROOT, cfg, None, out)
        R = audit(out, 'mini', cfg)
        expect(R['pass_'], f"{tag} temiz: tum kontroller gecti ({R['n_checks']} kontrol; kalanlar: {R['failed_checks']})"); show(R) if not R['pass_'] else None
        expect(R['delivery_verdict'] is True and R['n_rows'] == len(rows) == 720 and R['totals']['dsa_op_ids'] == 12 and R['n_files_expected'] == 2 + 2 + 6 * 3 + 12 + 12 + 1 + 2 and R['n_checks'] >= 65,
               f"{tag}: tam kip delivery_verdict=true, satir {R['n_rows']}, dosya {R['n_files_expected']}, kontrol {R['n_checks']}")
        al = [json.loads(x) for x in open(os.path.join(out, 'audit_access_log.jsonl'))]
        pr = [e for e in al if e['role'] == 'audit-read']
        expect(len(pr) == 6 and sorted(os.path.basename(e['path']) for e in pr) == sorted(au.OUT_FILES[:5] + ('schema.json',))[:0] + sorted(['access_log.jsonl', 'files.json', 'join_table.npz', 'manifest.json', 'report.json', 'schema.json']) and all(len(e['sha256']) == 64 for e in pr),
               f'{tag}: denetci erisim gunlugu: 6 uretici cikti dosyasi audit-read ve SHA ile')
        expect(all((e.get('split') not in ('test', 'cal', 'mixed')) or e['role'] == 'count' for e in al) and all(e.get('split') not in ('train', 'val') or e['role'] == 'structural-check' for e in al),
               f'{tag}: denetci rolleri: train/val structural-check, test/cal/mixed count')
        expect(any(e.get('split') == 'mixed' for e in al) and all(len(e['sha256']) == 64 for e in al), f'{tag}: karma bolmeli dosyalar split=mixed ile ve her satirda SHA')
        full = json.dumps({k: R[k] for k in ('counts', 'totals', 'rows')}, default=str)
        expect('"z"' not in full and 'mean' not in full, f'{tag}: audit.json sayimlari yalniz sayim')
        if mode == 'record_id':
            try: au.run_audit(out, 'mini', proj=MINI_ROOT, cfg=cfg); expect(False, 'mevcut audit.json varken --overwrite olmadan reddetmeli')
            except FileExistsError: expect(True, 'mevcut audit.json varken --overwrite olmadan FileExistsError')
            R2 = au.run_audit(out, 'mini', proj=MINI_ROOT, cfg=cfg, overwrite=True); expect(R2['pass_'], '--overwrite ile yeniden kosum gecer')
        for name, mut in CLEAN_VARIANTS:
            o = os.path.join(res, name); build_output(MINI_ROOT, cfg, None, o, mut); R = audit(o, 'mini', cfg)
            expect(R['pass_'], f"{tag} temiz kopya '{name}': tum kontroller gecti (kalanlar: {R['failed_checks']})"); show(R) if not R['pass_'] else None
        for name, mut, want in OUT_CASES:
            o = os.path.join(res, 'm_' + name)
            try: build_output(MINI_ROOT, cfg, None, o, mut)
            except Exception as ex: expect(False, f"{tag} bozulma '{name}': kurulamadi {ex!r}"); continue
            R = audit(o, 'mini', cfg)
            expect((not R['pass_']) and (not R['checks'][want]['pass_']), f"{tag} bozulma '{name}': kaldi, kontrol '{want}' kaldi (kalanlar: {R['failed_checks']})")
            if name.startswith('tampered_column_') and name[16:] in PTR_OF:
                expect(not R['checks'][PTR_OF[name[16:]]]['pass_'], f"{tag} bozulma '{name}': gosterge izleme '{PTR_OF[name[16:]]}' de kaldi")
        # kaynak duzeyi bozulmalar: her biri yeni mini proje
        for name, smut, wants in SRC_CASES:
            root = os.path.join(wd, tag, 'src_' + name); MINI_ROOT = root
            try: c2 = make_mini(root, mode, smut)
            except Exception as ex: expect(False, f"{tag} kaynak bozulmasi '{name}': kurulamadi {ex!r}"); continue
            o = os.path.join(wd, tag, 'out_src_' + name)
            try: build_output(root, c2, None, o)
            except Exception as ex: expect(False, f"{tag} kaynak bozulmasi '{name}': referans cikti kurulamadi {ex!r}"); continue
            R = audit(o, 'mini', c2)
            expect((not R['pass_']) and all(not R['checks'][w]['pass_'] for w in wants), f"{tag} kaynak bozulmasi '{name}': kaldi, kontrol {wants} kaldi (kalanlar: {R['failed_checks']})")
        MINI_ROOT = os.path.join(wd, tag, 'proj')
        # CLI cikis kodlari
        if mode == 'record_id':
            o = os.path.join(res, 'cli'); build_output(MINI_ROOT, cfg, None, o)
            R = au.run_audit(o, 'mini', proj=MINI_ROOT, cfg=cfg); expect(R['pass_'] and os.path.isfile(os.path.join(o, 'audit.json')), 'CLI oncesi: temiz kopya')
            ap2 = au.main([o, '--system', 'ieee14', '--proj-root', MINI_ROOT]); expect(ap2 == 2, 'CLI: audit.json varken --overwrite yokken cikis kodu 2')
            ap3 = au.main([o, '--system', 'ieee14', '--proj-root', MINI_ROOT, '--overwrite']); expect(ap3 == 1, 'CLI: --overwrite, mini dizin gercek ieee14 yapilandirmasina uymaz -> cikis kodu 1 (denetim kaldi)')
    # ---- 3) gercek proje, yalniz egitim gruplari
    if not a.skip_real:
        for sysn in ['ieee14'] + ([] if a.skip_39 else ['ieee39']):
            c = dict(au.SYS[sysn]); C = jl(os.path.join(proj, c['sb'], 'constants.json')); tg = sorted(int(k) for k, v in C['group_splits'].items() if v == 'train')[:a.groups_n]; gs = set(tg); gstr = ','.join(map(str, tg))
            res = os.path.join(wd, 'real_' + sysn); out = os.path.join(res, 'clean'); rows, T = build_output(proj, c, gs, out)
            R = au.run_audit(out, sysn, groups=gs, proj=proj)
            expect(R['pass_'], f"{sysn} gercek egitim gruplari {tg}: temiz kopya gecti ({R['n_checks']} kontrol; kalanlar: {R['failed_checks']})")
            if not R['pass_']: show(R)
            expect(R['delivery_verdict'] is False and R['n_rows'] == len(rows) == len(tg) * 1200 and R['n_files_expected'] == 4 + len(tg) * 7 + 3, f"{sysn}: alt kume kipi delivery_verdict=false, satir {R['n_rows']}, dosya {R['n_files_expected']}")
            al = [json.loads(x) for x in open(os.path.join(out, 'audit_access_log.jsonl'))]
            expect(not any(e.get('split') in ('val', 'cal', 'test') and e['path'].endswith(('.npz', '.jsonl')) for e in al), f'{sysn}: alt kume kosusunda val/cal/test kayit, attack_log, graf, yerellestirme dosyasi acilmadi')
            if sysn == 'ieee14':
                expect(au.main([out, '--system', sysn, '--groups', gstr, '--proj-root', proj]) == 2, 'CLI: gercek, overwrite yokken cikis kodu 2')
                expect(au.main([out, '--system', sysn, '--groups', gstr, '--proj-root', proj, '--overwrite']) == 0, 'CLI: gercek, --overwrite ile cikis kodu 0')
            for name, mut, want in (('real_tampered_rec_row', dict(table=tamper_col('rec_row')), 'col_rec_row'), ('real_tampered_graph_row', dict(table=tamper_col('graph_row')), 'col_graph_row'),
                                    ('real_tampered_strata_row', dict(table=tamper_col('strata_row')), 'col_strata_row'), ('real_tampered_dsa_file', dict(table=tamper_col('dsa_file')), 'col_dsa_file'),
                                    ('real_tampered_alog_line', dict(table=tamper_col('alog_line')), 'col_alog_line'), ('real_tampered_fp_row', dict(table=tamper_col('fp_row')), 'col_fp_row'),
                                    ('real_files_json_sha', dict(files=f_sha), 'files_json_sha'), ('real_wrong_dtype', dict(table=t_dtype('rec_row', 'int32')), 'layout_dtypes_shapes'),
                                    ('real_report_rows', dict(report=r_cnt('n_rows')), 'report_counts_rows'), ('real_access_points_not_mixed', dict(access=a_mixed), 'producer_access_log')):
                o = os.path.join(res, name); build_output(proj, c, gs, o, mut); R = au.run_audit(o, sysn, groups=gs, proj=proj)
                expect((not R['pass_']) and (not R['checks'][want]['pass_']), f"{sysn} {name}: kaldi, kontrol '{want}' kaldi (kalanlar: {R['failed_checks']})")
    if not a.keep: shutil.rmtree(wd, ignore_errors=True)
    print(f'\n{tally[0]} beklenti; SONUC:', 'TUM BEKLENTILER KARSILANDI' if not fails else f'{len(fails)} BEKLENTI KARSILANMADI'); return 0 if not fails else 1


MINI_ROOT = None
if __name__ == '__main__': sys.exit(main())
