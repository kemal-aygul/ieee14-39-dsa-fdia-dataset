# audit_graph.py oz sinamasi: sentetik kaynak (S-a/S-b, 2 grup: g0 train, g1 test; NB=4, REF=1, NL=3, 22 kanal) + elle yapilmis, plana uygun
# DOGRU graf dizini kurar; denetimin gectigini ve 7 (+ ek) bozulmada ADI BELLI kontrolle kaldigini gosterir.
# Bu dosya export_graph.py'yi KULLANMAZ ve ice aktarmaz; graf yazimi burada bagimsiz (satir satir) yazilmistir. generator/ altindan hicbir sey ice aktarmaz
# (yalniz kardes audit_graph.py). Yazdigi tek yer: gecici calisma klasoru (varsayilan: sistem gecici klasoru; --workdir ile degistirilir).
#   python selftest_audit_graph.py [--workdir DIR] [--keep]       cikis kodu 0: tum beklentiler karsilandi
import os, sys, json, math, shutil, hashlib, tempfile, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_graph as ag

NB, REF, NL = 4, 1, 3
F, T = [0, 1, 2], [1, 2, 3]
KIND = ['V'] * 4 + ['P'] * 4 + ['Q'] * 4 + ['Pf'] * 3 + ['Qf'] * 3 + ['Pg'] * 2 + ['Qg'] * 2
NCH, MW = len(KIND), 18
GEN_BUS = [1, 3]; PV_BUS = [3]; PQ_BUS = [0, 2, 3]; ZI = [6, 10]
LINES = ['Line_1', 'Line_2', 'Line_3']
SPLITS = {'0': 'train', '1': 'test'}
NODE_COLS = ['z_V', 'z_P', 'z_Q', 'sigma_V', 'sigma_P', 'sigma_Q', 'mask_V', 'mask_P', 'mask_Q', 'rN_V', 'rN_P', 'rN_Q', 'theta_hat', 'V_hat',
             'z_Pg', 'z_Qg', 'sigma_Pg', 'sigma_Qg', 'mask_Pg', 'mask_Qg']
EDGE_COLS = ['z_Pf', 'z_Qf', 'sigma_Pf', 'sigma_Qf', 'mask_Pf', 'mask_Qf', 'rN_Pf', 'rN_Qf']
ALT_REP = {}
# gercek exporter semasindaki Turkce tanim (value_semantics.canon_kinds.definition) birebir
TR_DEF = ('2π türü: ham θ (kanonikleştirmeden önce) [−π, π] dışında olan en az bir ref dışı bara açısı, işaret çevrilmesinden bağımsız; işaret türü: herhangi bir barada '
          'fazör işareti çevrilmesi (V_ref < 0 ya da ref dışı V_k < 0). Sınıflar: none, wrap_only (yalnız 2π), sign_only (yalnız işaret), both.')
FEATURE_FORBID_14 = None   # gercek feature schema dosyalari kullanilir (depo kokunden)


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


# ------------------------------------------------------------ baginsiz skaler kanonik referans (satir satir; audit'in vektorel surumunden ayri yazildi)
def canon_row(x, nb, ref):
    x = [float(v) for v in x]
    th_of = {k: (k if k < ref else k - 1) for k in range(nb) if k != ref}
    if x[nb - 1 + ref] < 0:
        x[nb - 1 + ref] = -x[nb - 1 + ref]
        for k, i in th_of.items(): x[i] = x[i] + math.pi
    for k, i in th_of.items():
        if x[nb - 1 + k] < 0:
            x[nb - 1 + k] = -x[nb - 1 + k]; x[i] = x[i] + math.pi
    for i in range(nb - 1): x[i] = x[i] - 2 * math.pi * float(np.round(x[i] / (2 * math.pi)))
    return np.array(x)


def kinds_alt_of_row(x, nb, ref):
    """Alternatif (reddedilmesi gereken) tanim: sarma, isaret adimlarindan SONRA tetiklenir mi."""
    x = [float(v) for v in x]; th_of = {k: (k if k < ref else k - 1) for k in range(nb) if k != ref}
    sign = x[nb - 1 + ref] < 0 or any(x[nb - 1 + k] < 0 for k in range(nb) if k != ref)
    if x[nb - 1 + ref] < 0:
        for k, i in th_of.items(): x[i] += math.pi
    for k, i in th_of.items():
        if x[nb - 1 + k] < 0: x[i] += math.pi
    return sign, any(float(np.round(x[i] / (2 * math.pi))) != 0 for i in range(nb - 1))


def kinds_of_row(x, nb, ref):
    sign = x[nb - 1 + ref] < 0 or any(x[nb - 1 + k] < 0 for k in range(nb) if k != ref)
    wrap = any(float(np.round(x[i] / (2 * math.pi))) != 0 for i in range(nb - 1))
    return sign, wrap


# ------------------------------------------------------------ sentetik kaynak
def make_constants():
    return dict(NB=NB, NL=NL, REF=REF, M_WLS=MW, KIND=KIND, ZI=ZI, ZI_BUS_IDX=[2], GEN_BUS=GEN_BUS, PV_BUS=PV_BUS, PQ_BUS=PQ_BUS, F=F, T=T,
                GHK=[1.0, 2.0, 3.0], BHK=[-4.0, -5.0, -6.0], BH=[0.0, 0.02, 0.0], TAP=[1.0, 1.0, 0.98], PHI=[0.0, 0.0, 0.01], SH_BUS=[0], SH_G=[0.01], SH_B=[0.2],
                LINE_IDX=LINES, group_splits=SPLITS, n_groups=2)


def make_source(stage, g, rng):
    N = 12 if stage == 'a' else 10
    th = rng.uniform(-0.4, 0.4, (N, 3)); V = rng.uniform(0.95, 1.05, (N, 4))
    th[1, 1] = 3.1; V[1, 2] = -1.0                                  # isaret alias'i (yalniz isaret)
    th[2, 0] += 2 * math.pi                                         # yalniz 2pi
    th[3, 2] = 3.0 + 2 * math.pi; V[3, 3] = -1.02                   # ikisi birlikte
    th[4, :] = 2.9 + rng.uniform(-0.1, 0.1, 3); V[4, REF] = -1.0    # V_ref < 0
    xh = np.concatenate([th, V], axis=1)
    se = np.array(['ok'] * N, dtype='<U2'); feas = np.ones(N, np.int64)
    bad = 5 if stage == 'a' else 7
    se[bad] = 'ng'; xh[bad, :] = np.nan
    if stage == 'b': feas[6] = 0
    z = rng.normal(0, 1, (N, NCH)); sigma = rng.uniform(0.01, 0.05, (N, NCH)); rN = rng.normal(0, 1, (N, MW))
    for c in ZI: z[:, c] = 0.0; sigma[:, c] = 1e-4
    mask = np.ones((N, NCH), bool)
    mask[8, 2] = False; z[8, 2] = np.nan; rN[8, 2] = np.nan         # DoS ile dusen WLS kanali
    mask[8, 20] = False; z[8, 20] = np.nan                          # DoS ile dusen telemetri kanali
    top = np.array(['base'] * N, dtype='<U10'); top[9] = 'n1:Line_2'
    if N > 10: top[10] = 'n1:Line_3'
    d = dict(record_id=np.array([(f'a:g{g}_d0:{i}' if stage == 'a' else f'b:g{g}_d3_n14:{i}:D1') for i in range(N)]), op_id=np.array([f'op{i}' for i in range(N)]),
             group_id=np.full(N, g, np.int64), split=np.array([SPLITS[str(g)]] * N), noise_id=np.arange(N), pidx=np.arange(N), dispatch_id=np.zeros(N, np.int64),
             seed_key=np.array(['k'] * N), attack_family=np.array(['D1' if stage == 'b' else 'C0'] * N), c_A=np.zeros(N, np.int64), dos=np.zeros(N, np.int64),
             mask_avail=mask, mask_true=mask.copy(), mask_access=mask.copy(), z=z, sigma=sigma, x_hat=xh, r=rng.normal(0, 1, (N, MW)), r_N=rN,
             J=rng.uniform(1, 5, N), iters=rng.integers(3, 8, N).astype(np.int64), se_code=se, z_clean=z + 0.1, h_true=z + 0.2, x_true=xh + 0.1,
             a=np.zeros((N, NCH)), topology_id=top)
    d['J'][bad] = np.nan
    if stage == 'b':
        d.update(access_model=np.array(['m'] * N), dos_family=np.array(['f'] * N), dos_rate=np.zeros(N), rtu_lost=np.array(['[]'] * N), feasible=feas,
                 feasible_reason=np.array(['ok'] * N), n_tries=np.ones(N, np.int64), first_violation=np.array(['-'] * N), target_buses=np.array(['[]'] * N),
                 changed_buses=np.array(['[]'] * N), target_magnitude=np.zeros(N), access_rtus=np.array(['[]'] * N), parent_record_id=np.array(['p'] * N),
                 x_target=xh + 0.3, c=np.zeros((N, 7)), dof=np.zeros(N, np.int64), n_critical=np.zeros(N, np.int64), observable=np.ones(N, np.int64),
                 stealth_pass=np.zeros(N, np.int64), stealth_pass_cal=np.zeros(N, np.int64), telemetry_consistent=np.ones(N, np.int64), zi_leak=np.zeros(N))
    return d


# ------------------------------------------------------------ elle yapilmis DOGRU graf dizini (plan §2)
def build_fixture(root):
    sa, sb, gd = (os.path.join(root, n) for n in ('fixture_sa', 'fixture_sb', 'graph')); [os.makedirs(d) for d in (sa, sb, gd)]
    C = make_constants()
    for d in (sa, sb): json.dump(C, open(os.path.join(d, 'constants.json'), 'w'), indent=1)
    rng = np.random.default_rng(20261111)
    src = {}
    for st, d in (('a', sa), ('b', sb)):
        for g in (0, 1):
            data = make_source(st, g, rng); p = os.path.join(d, f'records_g{g}.npz'); np.savez_compressed(p, **data); src[(st, g)] = (p, data)
    for st, d in (('a', sa), ('b', sb)):                          # features_primary.npz: filtreli satirlar, grup sirasinda (g0, g1)
        parts = []
        for g in (0, 1):
            D = src[(st, g)][1]; ok = (D['se_code'] == 'ok') if st == 'a' else ((D['feasible'] == 1) & (D['se_code'] == 'ok')); parts.append((D, np.where(ok)[0]))
        cat = lambda k: np.concatenate([D[k][ix] for D, ix in parts], axis=0)
        np.savez_compressed(os.path.join(d, 'features_primary.npz'), record_id=cat('record_id'), topology_id=cat('topology_id'), z=cat('z'), sigma=cat('sigma'), mask_avail=cat('mask_avail'),
                            channel_meta=np.array([KIND] * len(cat('J'))), x_hat=cat('x_hat'), r=cat('r'), r_N=cat('r_N'), J=cat('J'), iters=cat('iters'), se_code=cat('se_code'))
    lk = os.path.join(root, 'locks'); os.makedirs(lk)
    for nm in ('analiz_kumesi_kilidi_ieee14.json', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'analiz_kumesi_kilidi_ieee14_ek_Sb.json'): open(os.path.join(lk, nm), 'w').write(json.dumps(dict(sentetik=nm)))
    log = []
    node_names = NODE_COLS; edge_names = EDGE_COLS
    cmap = []
    for ch, k in enumerate(KIND):
        if k in ('Pf', 'Qf'):
            ent = 'edge'; idx = (ch - 12) % 3; cols = dict(z=EDGE_COLS.index('z_' + k), sigma=EDGE_COLS.index('sigma_' + k), mask_avail=EDGE_COLS.index('mask_' + k), r_N=EDGE_COLS.index('rN_' + k))
            names = {s: EDGE_COLS[v] for s, v in cols.items()}
        elif k in ('Pg', 'Qg'):
            ent = 'node'; idx = GEN_BUS[ch - (18 if k == 'Pg' else 20)]
            names = dict(z='z_' + k, sigma='sigma_' + k, mask_avail='mask_' + k, r_N=None)
        else:
            ent = 'node'; idx = ch % 4; names = dict(z='z_' + k, sigma='sigma_' + k, mask_avail='mask_' + k, r_N='rN_' + k)
        cmap.append(dict(channel=ch, kind=k, entity=ent, index=idx, columns=names))
    json.dump(dict(version='1.0', channels=cmap, x_hat=dict(theta='theta_hat', V='V_hat')), open(os.path.join(gd, 'channel_map.json'), 'w'), indent=1)
    forbid = set()
    for fp in ('feature_schema_1.3.0.json', 'feature_schema_ieee39_1.3.0.json'):
        S = json.load(open(os.path.join(ag.PROJ, fp), encoding='utf-8'))
        for v in S['forbid'].values(): forbid |= set(v)
    forbid |= {'r', 'se_code', 'kappa_id', 'channel_meta', 'topology_id'}      # tasinmayan alanlar da forbid listesinde (B1)
    fld = lambda n: 'mask_avail' if n.startswith('mask') else ('sigma' if n.startswith('sigma') else ('r_N' if n.startswith('rN') else ('x_hat' if n in ('theta_hat', 'V_hat') else 'z')))
    json.dump(dict(version='1.0', node_columns=[dict(name=n, field=fld(n)) for n in NODE_COLS], edge_columns=[dict(name=n, field=fld(n)) for n in EDGE_COLS],
                   value_semantics=dict(canon_kinds=dict(definition=TR_DEF, sign_rule='any flip')), allow=dict(graph_static=['edge_index', 'edge_attr', 'node_attr', 'line_idx'], graph_records=['x_node', 'x_edge', 'edge_active', 'J', 'iters']),
                   identity_columns=['record_id'], forbid=sorted(forbid), columns=dict(x_node=NODE_COLS, x_edge=EDGE_COLS)), open(os.path.join(gd, 'graph_schema_1.0.json'), 'w'), indent=1)
    # graph_static
    ea = np.array([C['GHK'], C['BHK'], C['BH'], C['TAP'], C['PHI']]).T
    flag = lambda idx: np.isin(np.arange(NB), idx).astype(float)
    shg = np.zeros(NB); shb = np.zeros(NB); shg[0] = 0.01; shb[0] = 0.2
    na = np.stack([flag(PQ_BUS), flag(GEN_BUS), flag([REF]), flag([2]), shg, shb], axis=1)
    np.savez_compressed(os.path.join(gd, 'graph_static.npz'), edge_index=np.array([F, T], np.int64), edge_attr=ea, node_attr=na, line_idx=np.array(LINES))
    # graph_records + norm + report
    rep = {sp: dict(wrap_only=0, sign_only=0, both=0) for sp in ('train', 'test')}; rep_alt = {sp: dict(wrap_only=0, sign_only=0, both=0) for sp in ('train', 'test')}
    ALT_REP.clear(); ALT_REP.update(rep_alt)
    normv = {k: [] for k in ag.KINDS}
    for (st, g), (p, D) in sorted(src.items()):
        ok = (D['se_code'] == 'ok') if st == 'a' else ((D['feasible'] == 1) & (D['se_code'] == 'ok'))
        rows = np.where(ok)[0]; n = len(rows)
        XN = np.full((n, NB, len(NODE_COLS)), np.nan); XE = np.full((n, NL, len(EDGE_COLS)), np.nan)
        XN[:, :, [6, 7, 8, 18, 19]] = 0.0
        EA = np.ones((n, NL), np.int8)
        for r_i, i in enumerate(rows):
            for e in cmap:
                ch = e['channel']; arr = XN if e['entity'] == 'node' else XE; nm = NODE_COLS if e['entity'] == 'node' else EDGE_COLS
                arr[r_i, e['index'], nm.index(e['columns']['z'])] = D['z'][i, ch]
                arr[r_i, e['index'], nm.index(e['columns']['sigma'])] = D['sigma'][i, ch]
                arr[r_i, e['index'], nm.index(e['columns']['mask_avail'])] = float(D['mask_avail'][i, ch])
                if e['columns']['r_N'] is not None: arr[r_i, e['index'], nm.index(e['columns']['r_N'])] = D['r_N'][i, ch]
            xc = canon_row(D['x_hat'][i], NB, REF)
            XN[r_i, REF, 12] = 0.0
            for k in range(NB):
                if k != REF: XN[r_i, k, 12] = xc[k if k < REF else k - 1]
                XN[r_i, k, 13] = xc[NB - 1 + k]
            t = str(D['topology_id'][i])
            if t != 'base': EA[r_i, LINES.index(t.split(':')[1])] = 0
            sg, wr = kinds_of_row(D['x_hat'][i], NB, REF)
            if sg or wr:
                sp = SPLITS[str(g)]; rep[sp]['both' if (sg and wr) else ('sign_only' if sg else 'wrap_only')] += 1
            sg2, wr2 = kinds_alt_of_row(D['x_hat'][i], NB, REF)
            if sg2 or wr2: rep_alt[SPLITS[str(g)]]['both' if (sg2 and wr2) else ('sign_only' if sg2 else 'wrap_only')] += 1
        np.savez_compressed(os.path.join(gd, f'graph_records_{st}_g{g}.npz'), record_id=D['record_id'][rows], x_node=XN, x_edge=XE, edge_active=EA, J=D['J'][rows], iters=D['iters'][rows])
        if st == 'a' and SPLITS[str(g)] == 'train':
            for ch, k in enumerate(KIND):
                if ch in ZI: continue
                for i in rows:
                    if D['mask_avail'][i, ch] and np.isfinite(D['z'][i, ch]): normv[k].append(float(D['z'][i, ch]))
    json.dump(dict(train_groups=[0], zi_channels_excluded=ZI, kinds={k: dict(mean=float(np.mean(v)), std=float(np.std(v)), n=len(v)) for k, v in normv.items()}),
              open(os.path.join(gd, 'norm_train.json'), 'w'), indent=1)
    json.dump(dict(canonicalisation=rep, note='G-A4 haric tutma sayilari vb. bu sentetik raporda yok'), open(os.path.join(gd, 'report.json'), 'w'), indent=1)
    # erisim gunlugu (disaridan acilan her kaynak dosya: yol, sha, rol, bolme)
    with open(os.path.join(gd, 'access_log.jsonl'), 'w') as f:
        for (st, g), (p, D) in sorted(src.items()):
            f.write(json.dumps(dict(t='2026-11-11 12:00:00', session='fix', stage=st, path=f'{os.path.basename(os.path.dirname(p))}/records_g{g}.npz', sha256=sha(p), role='export', split=SPLITS[str(g)])) + '\n')
        for d in (sa, sb): f.write(json.dumps(dict(t='x', session='fix', path=f'{os.path.basename(d)}/constants.json', sha256=sha(os.path.join(d, 'constants.json')), role='constants')) + '\n')
    refresh_manifest(gd, sa, sb)
    return dict(root=root, sa=sa, sb=sb, gd=gd)


def refresh_manifest(gd, sa, sb):
    srcs = {f'{os.path.basename(d)}/{fn}': sha(os.path.join(d, fn)) for d in (sa, sb) for fn in sorted(os.listdir(d))}
    files = {fn: sha(os.path.join(gd, fn)) for fn in sorted(os.listdir(gd)) if fn.endswith('.npz') or fn in ('channel_map.json', 'graph_schema_1.0.json', 'norm_train.json', 'report.json')}
    lk = os.path.join(os.path.dirname(gd), 'locks')
    locks = {f'locks/{fn}': sha(os.path.join(lk, fn)) for fn in sorted(os.listdir(lk))}
    json.dump(dict(source_files=srcs, files=files, locks=locks, code_sha256='0' * 64, note='sentetik'), open(os.path.join(gd, 'manifest.json'), 'w'), indent=1)


# ------------------------------------------------------------ bozulmalar
def edit_npz(path, fn):
    d = dict(np.load(path, allow_pickle=False)); fn(d); np.savez_compressed(path, **d)

def m_drop_row(fx):
    def f(d):
        for k in ('record_id', 'x_node', 'x_edge', 'edge_active', 'J', 'iters'): d[k] = np.delete(d[k], 3, axis=0)
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)

def m_flip_xhat_sign(fx):
    def f(d): d['x_node'][2, 0, 13] = -d['x_node'][2, 0, 13]
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)

def m_unwrapped_theta(fx):
    def f(d): d['x_node'][1, 2, 12] = d['x_node'][1, 2, 12] + 2 * math.pi
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)

def m_forbidden_column(fx):
    def f(d): d['z_clean'] = np.zeros_like(d['J'])
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)

def m_wrong_edge_active(fx):
    def f(d): d['edge_active'][0, 1] = 0
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)

def m_test_stat_role(fx):
    p = os.path.join(fx['gd'], 'access_log.jsonl'); L = [json.loads(l) for l in open(p)]
    for e in L:
        if e['path'].endswith('records_g1.npz') and e['path'].startswith('fixture_sa'): e['role'] = 'stat'
    open(p, 'w').write(''.join(json.dumps(e) + '\n' for e in L))

def m_bad_norm(fx):
    p = os.path.join(fx['gd'], 'norm_train.json'); J = json.load(open(p)); J['kinds']['V']['mean'] *= 1.000001; json.dump(J, open(p, 'w'))

def m_report_counts(fx):
    p = os.path.join(fx['gd'], 'report.json'); J = json.load(open(p)); J['canonicalisation']['train']['both'] += 1; json.dump(J, open(p, 'w'))

def m_edge_attr(fx):
    def f(d): d['edge_attr'][1, 3] = 0.97
    edit_npz(os.path.join(fx['gd'], 'graph_static.npz'), f)

def m_channel_map_swap(fx):
    p = os.path.join(fx['gd'], 'channel_map.json'); J = json.load(open(p)); c = J['channels']; c[12]['index'], c[13]['index'] = c[13]['index'], c[12]['index']; json.dump(J, open(p, 'w'))

def m_nan_moved(fx):
    def f(d): d['x_node'][7, 0, 0] = np.nan if np.isfinite(d['x_node'][7, 0, 0]) else 0.0     # NaN konumu degisir
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)

def m_se_code_carried(fx):
    def f(d): d['se_code'] = np.array(['ok'] * len(d['J']))
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)

def m_test_row_dropped(fx):
    def f(d):
        for k in ('record_id', 'x_node', 'x_edge', 'edge_active', 'J', 'iters'): d[k] = np.delete(d[k], 0, axis=0)
    edit_npz(os.path.join(fx['gd'], 'graph_records_b_g1.npz'), f)

def m_stale_manifest(fx):          # dosya degisir, manifest yenilenmez
    def f(d): d['J'] = d['J'] + 1e-3
    edit_npz(os.path.join(fx['gd'], 'graph_records_b_g0.npz'), f)

def m_wrong_source_sha_in_log(fx):
    p = os.path.join(fx['gd'], 'access_log.jsonl'); L = [json.loads(l) for l in open(p)]; L[0]['sha256'] = '1' * 64
    open(p, 'w').write(''.join(json.dumps(e) + '\n' for e in L))

def _edit_json(path, fn): J = json.load(open(path)); fn(J); json.dump(J, open(path, 'w'), indent=1)

def m_forbid_missing_secode(fx): _edit_json(os.path.join(fx['gd'], 'graph_schema_1.0.json'), lambda J: J['forbid'].remove('se_code'))
def m_forbid_missing_topology(fx): _edit_json(os.path.join(fx['gd'], 'graph_schema_1.0.json'), lambda J: J['forbid'].remove('topology_id'))
def m_forbid_missing_r(fx): _edit_json(os.path.join(fx['gd'], 'graph_schema_1.0.json'), lambda J: J['forbid'].remove('r'))
def m_unmapped_value(fx):
    def f(d): d['x_node'][0, 0, NODE_COLS.index('z_Pg')] = 0.5            # dugum 0 jeneratorsuz: z_Pg haritalanmamis
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)
def m_unmapped_mask(fx):
    def f(d): d['x_node'][0, 0, NODE_COLS.index('mask_Qg')] = 1.0
    edit_npz(os.path.join(fx['gd'], 'graph_records_a_g0.npz'), f)
def m_unmapped_test_group(fx):
    def f(d): d['x_node'][0, 0, NODE_COLS.index('sigma_Pg')] = 0.02
    edit_npz(os.path.join(fx['gd'], 'graph_records_b_g1.npz'), f)
def m_fp_row_dropped(fx):
    p = os.path.join(fx['sa'], 'features_primary.npz'); d = dict(np.load(p)); np.savez_compressed(p, **{k: v[:-1] for k, v in d.items()})
def m_fp_order(fx):
    p = os.path.join(fx['sb'], 'features_primary.npz'); d = dict(np.load(p)); r = d['record_id'].copy(); r[[0, 1]] = r[[1, 0]]; d['record_id'] = r; np.savez_compressed(p, **d)
def m_cm_no_sigma(fx): _edit_json(os.path.join(fx['gd'], 'channel_map.json'), lambda J: J['channels'][0]['columns'].__setitem__('sigma', None))
def m_lock_entry_removed(fx): _edit_json(os.path.join(fx['gd'], 'manifest.json'), lambda J: J['locks'].pop('locks/analiz_kumesi_kilidi_ieee14_ek_Sb.json'))
def m_lock_tampered(fx): open(os.path.join(fx['root'], 'locks', 'analiz_kumesi_kilidi_ieee14.json'), 'w').write('{"degisti": 1}')
def m_norm_zi_missing(fx): _edit_json(os.path.join(fx['gd'], 'norm_train.json'), lambda J: J.pop('zi_channels_excluded'))
def m_report_other_definition(fx):
    _edit_json(os.path.join(fx['gd'], 'report.json'), lambda J: J.__setitem__('canonicalisation', json.loads(json.dumps(ALT_REP))))

MUTATIONS = [  # (ad, islev, beklenen kalan kontrol, manifesti yenile?)
    ('dropped_row', m_drop_row, 'counts_completeness', True),
    ('flipped_xhat_sign', m_flip_xhat_sign, 'round_trip', True),
    ('unwrapped_theta', m_unwrapped_theta, 'canonical_form', True),
    ('forbidden_column_added', m_forbidden_column, 'schema', True),
    ('wrong_edge_active', m_wrong_edge_active, 'topology', True),
    ('test_access_role_stat', m_test_stat_role, 'access_log', True),
    ('bad_norm_value', m_bad_norm, 'normalisation', True),
    # ek bozulmalar
    ('report_kind_counts_wrong', m_report_counts, 'canonical_report_counts', True),
    ('edge_attr_wrong', m_edge_attr, 'graph_static', True),
    ('channel_map_swapped', m_channel_map_swap, 'channel_map', True),
    ('nan_position_moved', m_nan_moved, 'round_trip', True),
    ('se_code_carried', m_se_code_carried, 'schema', True),
    ('test_group_row_dropped', m_test_row_dropped, 'counts_completeness', True),
    ('stale_manifest_sha', m_stale_manifest, 'manifest_file_shas', False),
    ('access_log_wrong_sha', m_wrong_source_sha_in_log, 'access_log', True),
    # gate G1 tur 1 kapanislari (B1, B2, B3, N3, N4, N5, kilitler)
    ('not_carried_missing_from_forbid', m_forbid_missing_secode, 'schema', True),
    ('topology_id_missing_from_forbid', m_forbid_missing_topology, 'schema', True),
    ('r_missing_from_forbid', m_forbid_missing_r, 'schema', True),
    ('unmapped_value_cell_leak', m_unmapped_value, 'unmapped_cells', True),
    ('unmapped_mask_cell_nonzero', m_unmapped_mask, 'unmapped_cells', True),
    ('unmapped_cell_leak_test_group', m_unmapped_test_group, 'unmapped_cells', True),
    ('features_primary_row_dropped', m_fp_row_dropped, 'features_primary_rows', True),
    ('features_primary_order_swapped', m_fp_order, 'features_primary_rows', True),
    ('channel_map_sigma_col_missing', m_cm_no_sigma, 'channel_map', True),
    ('locks_entry_removed', m_lock_entry_removed, 'locks', False),
    ('lock_file_tampered', m_lock_tampered, 'locks', False),
    ('norm_zi_flag_missing', m_norm_zi_missing, 'normalisation', True),
    ('report_uses_other_kind_definition', m_report_other_definition, 'canonical_report_counts', True),
]


def canon_unit_tests():
    pi = math.pi; res = []
    def chk(name, x, nb, ref, exp):
        got = ag.canonicalise(np.array([x], float), nb, ref)[0][0]
        ref_row = canon_row(x, nb, ref)
        ok = bool(np.allclose(got, exp, rtol=0, atol=1e-12)) and bool(np.array_equal(got.view(np.uint64), ref_row.view(np.uint64)))
        res.append((name, ok))
    chk('A V_ref<0 (REF=1)', [0.1, -0.2, 0.3, 1.0, -1.0, 1.0, 1.0], 4, 1, [0.1 - pi, pi - 0.2, 0.3 - pi, 1.0, 1.0, 1.0, 1.0])
    chk('B V_k<0 (REF=1)', [0.1, -0.2, 0.3, 1.0, 1.0, -1.0, 1.0], 4, 1, [0.1, pi - 0.2, 0.3, 1.0, 1.0, 1.0, 1.0])
    chk('C 2pi/4pi shifts', [0.1 + 2 * pi, -0.2 - 4 * pi, 0.3, 1.0, 1.0, 1.0, 1.0], 4, 1, [0.1, -0.2, 0.3, 1.0, 1.0, 1.0, 1.0])
    chk('D sign + 2pi', [0.1, -0.2 + 2 * pi, 0.3, 1.0, 1.0, -1.0, 1.0], 4, 1, [0.1, pi - 0.2, 0.3, 1.0, 1.0, 1.0, 1.0])
    chk('E REF=0, V_ref<0 and V_2<0', [0.5, -0.5, -1.0, 1.0, -1.0], 3, 0, [0.5 - pi, -0.5, 1.0, 1.0, 1.0])
    rng = np.random.default_rng(7)
    for nb, ref in ((14, 0), (39, 38), (6, 3)):
        X = np.concatenate([rng.uniform(-8, 8, (400, nb - 1)), rng.uniform(-1.2, 1.2, (400, nb))], axis=1)
        G = ag.canonicalise(X, nb, ref)[0]; Rr = np.array([canon_row(x, nb, ref) for x in X])
        res.append((f'random NB={nb} REF={ref}: vectorised == scalar reference (bit)', bool(np.array_equal(G.view(np.uint64), Rr.view(np.uint64)))))
        res.append((f'random NB={nb} REF={ref}: V>=0 and theta in [-pi,pi]', bool((G[:, nb - 1:] >= 0).all() and (np.abs(G[:, :nb - 1]) <= math.pi).all())))
    return res


def definition_tests():
    res = []
    mk = lambda txt: dict(value_semantics=dict(canon_kinds=dict(definition=txt)))
    res.append(('Turkce ham-theta tanimi (gercek sema metni) -> raw', ag.stated_kind_definition(mk(TR_DEF)) == 'raw'))
    res.append(('Ingilizce raw/regardless tanimi -> raw', ag.stated_kind_definition(dict(canonical_kind_definition='sign = any bus flipped; 2pi = raw theta outside [-pi, pi], regardless of flip')) == 'raw'))
    res.append(('isaret adimlarindan sonra sarma tanimi -> after_sign', ag.stated_kind_definition(mk('2pi turu: isaret adimlarindan sonra sarma tetiklenir; isaret = herhangi bara cevrildi')) == 'after_sign'))
    res.append(('tanim yok -> None', ag.stated_kind_definition(dict(version='1.0', note='bos')) is None))
    b = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audit_graph.py'), 'rb').read()
    res.append(('audit_graph.py icinde kontrol karakteri (0x00-0x08, 0x0b, 0x0c, 0x0e-0x1f) yok', not any(c < 32 and c not in (9, 10, 13) for c in b)))
    import tempfile as _t
    d = _t.mkdtemp(); fp = os.path.join(d, 'x.npz'); np.savez_compressed(fp, J=np.zeros(37), z=np.zeros((5, 3)))
    res.append(('npz_shape: baslik okuma J=(37,), z=(5,3)', ag.npz_shape(fp, 'J') == (37,) and ag.npz_shape(fp, 'z') == (5, 3)))
    shutil.rmtree(d, ignore_errors=True)
    return res


def snapshot(*dirs):
    return {d: {fn: sha(os.path.join(d, fn)) for fn in sorted(os.listdir(d))} for d in dirs}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workdir', default=None); ap.add_argument('--keep', action='store_true'); a = ap.parse_args()
    work = a.workdir or tempfile.mkdtemp(prefix='audit_graph_selftest_'); os.makedirs(work, exist_ok=True)
    failures = []
    print('== kanonik birim sinamalari (elle hesaplanmis beklenen degerler + bagimsiz skaler referans) ==')
    for name, ok in canon_unit_tests():
        print(('PASS ' if ok else 'FAIL ') + name)
        if not ok: failures.append('canon:' + name)
    print('\n== tanim cozumleme, kontrol karakteri, npz basligi ==')
    for name, ok in definition_tests():
        print(('PASS ' if ok else 'FAIL ') + name)
        if not ok: failures.append('def:' + name)
    base = os.path.join(work, 'base'); fx = build_fixture(base)
    pre = snapshot(fx['sa'], fx['sb']); pre_g = set(os.listdir(fx['gd']))
    print('\n== dogru fikstur: denetim GECMELI ==')
    R = ag.run_audit(fx['gd'], 'ieee14', fx['sa'], fx['sb'], synthetic=True)
    for k, v in R['checks'].items(): print(('PASS ' if v['pass_'] else 'FAIL ') + k)
    if not R['pass_']: failures.append('baseline'); print(json.dumps({k: v for k, v in R['checks'].items() if not v['pass_']}, indent=1, default=str)[:3000])
    if R['checks']['canonical_report_counts'].get('definition_stated_in_schema') != 'raw': failures.append('fikstur: definition_stated_in_schema raw degil'); print('FAIL definition_stated_in_schema')
    else: print("PASS fikstur: definition_stated_in_schema = 'raw' (Turkce tanim)")
    post_g = set(os.listdir(fx['gd'])); new = sorted(post_g - pre_g)
    if new != ['audit.json', 'audit_access_log.jsonl']: failures.append('yazma guvenligi: beklenmeyen yeni dosyalar ' + str(new))
    if snapshot(fx['sa'], fx['sb']) != pre: failures.append('yazma guvenligi: kaynak klasorleri degisti')
    print('yazma guvenligi: graf klasorune eklenen dosyalar =', new, '; kaynak klasorleri degismedi =', snapshot(fx['sa'], fx['sb']) == pre)
    # test hijyeni: test kaydi sayilari audit.json'a yazilmamali
    A = json.load(open(os.path.join(fx['gd'], 'audit.json')))
    okc_ = A.get('code_sha256') == sha(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audit_graph.py'))
    print('audit.json code_sha256 = disktaki audit_graph.py SHA-256:', 'PASS' if okc_ else 'FAIL')
    if not okc_: failures.append('audit.json code_sha256')
    cc = A['checks']['counts_completeness']
    hyg = cc['rows_src_filtered'].get('a:g1') is None and cc['rows_graph'].get('a:g1') is None and cc['rows_src_filtered'].get('a:g0') is not None
    hyg &= not any(k.split(':')[1] == 'test' for k in A['checks']['canonical_report_counts'].get('audit_counts_nonrestricted', {}))
    print('test hijyeni (audit.json test icin satir/tur sayisi yazmaz):', 'PASS' if hyg else 'FAIL')
    if not hyg: failures.append('test hijyeni')
    try:
        ag.AccessLog('x').log(os.path.join(fx['sa'], 'records_g1.npz'), 'stat', split='test'); failures.append('AccessLog test+stat reddetmedi'); print('FAIL AccessLog test+stat')
    except RuntimeError: print('PASS AccessLog: test dosyasi stat rolu ile acilamaz (RuntimeError)')
    lg = [json.loads(l) for l in open(os.path.join(fx['gd'], 'audit_access_log.jsonl'))]
    bad_roles = [e for e in lg if e.get('split') == 'test' and e['role'] not in ag.TEST_ROLES_OK]
    print('audit_access_log.jsonl: giris =', len(lg), '; test girisleri yalniz izinli rollerle =', not bad_roles)
    if bad_roles: failures.append('audit_access_log test rolu')
    for sp_ in ('test', 'cal'):
        try: ag.AccessLog('x').log(os.path.join(fx['sa'], 'records_g1.npz'), 'stat', split=sp_); failures.append(f'AccessLog {sp_}+stat reddetmedi'); print(f'FAIL AccessLog {sp_}+stat')
        except RuntimeError: print(f'PASS AccessLog: {sp_} dosyasi stat rolu ile acilamaz (RuntimeError)')
    print('\n== bozulmalar: ADI BELLI kontrolle KALMALI ==')
    summary = []
    for name, fn, expect, refresh in MUTATIONS:
        d = os.path.join(work, 'mut_' + name); shutil.copytree(base, d)
        for x in ('audit.json', 'audit_access_log.jsonl'):
            p = os.path.join(d, 'graph', x)
            if os.path.exists(p): os.remove(p)
        mfx = dict(root=d, sa=os.path.join(d, 'fixture_sa'), sb=os.path.join(d, 'fixture_sb'), gd=os.path.join(d, 'graph'))
        fn(mfx)
        if refresh: refresh_manifest(mfx['gd'], mfx['sa'], mfx['sb'])
        M = ag.run_audit(mfx['gd'], 'ieee14', mfx['sa'], mfx['sb'], synthetic=True)
        failed = M['failed_checks']; ok = (not M['pass_']) and expect in failed
        print(('PASS ' if ok else 'FAIL ') + f'{name:28s} beklenen={expect:26s} kalan={failed}')
        summary.append((name, expect, failed, ok))
        if not ok: failures.append('mutation:' + name)
    print('\n== ozet ==', 'TUM BEKLENTILER KARSILANDI' if not failures else 'BASARISIZ: ' + str(failures))
    if not a.keep and not a.workdir: shutil.rmtree(work, ignore_errors=True)
    return 0 if not failures else 1


if __name__ == '__main__': sys.exit(main())
