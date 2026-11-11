# Graf dönüştürücü kod sınaması: G-T1…G-T7 (plan_taslak/GRAF_VERI_EKI_PLANI.md v0.3.1, §4). Yalnız EĞİTİM grupları ve sentetik veri; test/cal gruplarına dokunulmaz.
#   C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe generator/code_test_graph.py [--out-root DIR]
#   Çıktı: runs/graph_codetest_<kısaSHA>/report.json (all_pass). Klasör varsa ve boş değilse reddeder.
# G-T3 gen_core / gen_core39 gerektirir (andes; .venv-andes). static39 içe aktarılmaz: t16_canon/t16_wrap/t16_dist işlevleri static39.py kaynağından AST ile
# çıkarılıp sc.NB/sc.REF ad alanıyla çalıştırılır (kaynak SHA'sı raporda); böylece modül düzeyi OUT/kilit yan etkileri oluşmaz.
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import sys, ast, json, time, types, argparse, hashlib, traceback, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import export_graph as eg
import pyg_loader as pl

SYSTEMS = {
    'ieee14': dict(sa='runs/static_a_0411896d', sb='runs/static_b_0411896d', gen_core='gen_core', groups=None, ngroups=3),
    'ieee39': dict(sa='runs/ieee39_static_a_88d748d4', sb='runs/ieee39_static_b_88d748d4', gen_core='gen_core39', groups=[0, 1, 5], ngroups=3),
}
ALIAS = {'ieee39': dict(sign=('b', 0, 'b:g0_d3_n14:3:D1'), wrap=('b', 5, 'b:g5_d2:0:D1'))}

def sha_file(p): return eg.file_sha(p)
def rp(*a): return os.path.join(REPO, *a)

# ---------------------------------------------------------------- static39 kaynak işlevleri (AST)
def static39_funcs(NB, REF):
    p = os.path.join(HERE, 'static39.py'); src = open(p, encoding='utf-8').read(); tree = ast.parse(src)
    want = {'t16_canon', 't16_wrap', 't16_dist'}; nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want]
    if {n.name for n in nodes} != want: raise RuntimeError('static39.py içinde t16_canon/t16_wrap/t16_dist bulunamadı')
    ns = dict(np=np, sc=types.SimpleNamespace(NB=NB, REF=REF))
    exec(compile(ast.Module(body=nodes, type_ignores=[]), p, 'exec'), ns)
    return ns, sha_file(p)

def ref_canon(ns, x, NB):
    """Referans: static39.t16_wrap(t16_canon(x)[0]) yalnız θ diliminde (plan G-A6)."""
    k = ns['t16_canon'](x)[0]; k[:NB - 1] = ns['t16_wrap'](k[:NB - 1]); return k

# ---------------------------------------------------------------- bağımsız h (graf kenar parametreleri; karmaşık gerilim/akım formu)
def h_from_graph(static, th, V, act):
    """[V, P, Q, Pf, Qf]; kenar/şönt parametreleri graph_static.npz'den; gen_core.h'den farklı (karmaşık akım) formülasyon. th, V: (NB,); act: (NL,)."""
    F, T = static['edge_index']; g, b, bh, tap, phi = static['edge_attr'].T
    names = [str(x) for x in static['node_attr_names']]; na = static['node_attr']; G = na[:, names.index('shunt_G')]; B = na[:, names.index('shunt_B')]
    y = g + 1j * b; vf = V[F] * np.exp(1j * th[F]); vt = V[T] * np.exp(1j * th[T])
    If = (y + 1j * bh) * vf / tap**2 - y * vt * np.exp(1j * phi) / tap
    It = (y + 1j * bh) * vt - y * vf * np.exp(-1j * phi) / tap
    Sf = act * vf * np.conj(If); St = act * vt * np.conj(It)
    S = np.zeros(len(V), complex); np.add.at(S, F, Sf); np.add.at(S, T, St); S += V**2 * (G - 1j * B)
    return np.r_[V, S.real, S.imag, Sf.real, Sf.imag]

# ---------------------------------------------------------------- çalışma ortamı
class Ctx:
    def __init__(self, out_root):
        self.out_root = out_root; self.res = {}; self.alog = eg.AccessLog(os.path.join(out_root, 'access_log_codetest.jsonl'))
    def src(self, system, stage): return rp(SYSTEMS[system]['sa' if stage == 'a' else 'sb'])

def read_src(ctx, path, split, fields):
    d = ctx.alog.open_group(path, 'structural-check', split)
    if split == 'test': raise RuntimeError('kod sınaması test grubu açamaz')
    return {k: d[k] for k in fields}

def setup_system(ctx, system):
    c = json.load(open(os.path.join(ctx.src(system, 'a'), 'constants.json'), encoding='utf-8'))
    ctx.alog.log(os.path.join(ctx.src(system, 'a'), 'constants.json'), 'constants')
    net = eg.Net(c, system)
    gs = SYSTEMS[system]['groups']
    if gs is None: gs = sorted(int(k) for k, v in c['group_splits'].items() if v == 'train')[:SYSTEMS[system]['ngroups']]
    for g in gs:
        if c['group_splits'][str(g)] != 'train': raise RuntimeError(f'{system} g{g} eğitim grubu değil')
    return c, net, gs

def run_exports(ctx, system, gs):
    outs = []
    for i in (1, 2):
        out = os.path.join(ctx.out_root, f'exp_{system}_{i}')
        rep = eg.run_export(system, ctx.src(system, 'a'), ctx.src(system, 'b'), out, ','.join(map(str, gs)), ['a', 'b'], log=lambda *a: None)
        outs.append((out, rep))
    return outs

def eligible(stage, d):
    ok = d['se_code'] == 'ok'
    return ok if stage == 'a' else ok & (d['feasible'] == 1)

# ---------------------------------------------------------------- testler
def unreferenced_cells_ok(out, rec, net):
    """Bağımsız kapsam denetimi: on-disk channel_map.json ve x_hat sütunlarının başvurduğu hücreler dışındaki her hücre boş (NaN / maske 0)."""
    cm = json.load(open(os.path.join(out, 'channel_map.json'), encoding='utf-8')); ncn = cm['node_columns']; ecn = cm['edge_columns']
    refn = np.zeros(rec['x_node'].shape[1:], bool); refe = np.zeros(rec['x_edge'].shape[1:], bool)
    for d in cm['channels']:
        M, cols = (refe, ecn) if d['scope'] == 'edge' else (refn, ncn)
        for key in ('z_col', 'mask_col', 'sigma_col'): M[d['index'], cols.index(d[key])] = True
        if d['rN_col']: M[d['index'], cols.index(d['rN_col'])] = True
    th, vv = ncn.index('xhat_theta'), ncn.index('xhat_V')
    for k in range(rec['x_node'].shape[1]):
        refn[k, vv] = True; refn[k, th] = True        # ref düğümünde xhat_theta = 0.0 sabiti ayrıca doğrulanır (xhat_theta_ref_zero)
    mn = np.array([nm.startswith('mask_') for nm in ncn]); me = np.array([nm.startswith('mask_') for nm in ecn])
    xn, xe = rec['x_node'], rec['x_edge']
    un_n = ~refn; un_e = ~refe
    ok_n = bool(np.all(np.isnan(xn[:, un_n & ~mn[None, :]])) and np.all(xn[:, un_n & mn[None, :]] == 0))
    ok_e = bool(np.all(np.isnan(xe[:, un_e & ~me[None, :]])) and np.all(xe[:, un_e & me[None, :]] == 0))
    # referanslı hücrelerde x_hat dışındaki sütunlar için NaN yalnız z / r_N sütunlarında olabilir (DoS)
    return dict(unreferenced_node_cells_empty=ok_n, unreferenced_edge_cells_empty=ok_e, xhat_theta_ref_zero=bool(np.all(xn[:, net.REF, th] == 0)),
                n_unreferenced_node_cells=int(un_n.sum()), n_unreferenced_edge_cells=int(un_e.sum()))

def t1(ctx, system, net, c, gs, out):
    """G-T1: iki yönlü dönüşüm."""
    ns, _ = static39_funcs(net.NB, net.REF); det = []; ok_all = True; maxd = 0.0
    for stage in 'ab':
        for g in gs:
            d = read_src(ctx, os.path.join(ctx.src(system, stage), f'records_g{g}.npz'), 'train',
                         ['record_id', 'se_code', 'z', 'sigma', 'mask_avail', 'x_hat', 'r_N', 'J', 'iters'] + (['feasible'] if stage == 'b' else []))
            sel = np.flatnonzero(eligible(stage, d))
            with np.load(os.path.join(out, f'graph_records_{"sa" if stage == "a" else "sb"}_g{g}.npz'), allow_pickle=False) as r: rec = {k: r[k] for k in r.files}
            z, sg, mk, rn, xh = eg.graph_to_flat(net, rec['x_node'], rec['x_edge'])
            e = dict(stage=stage, group=g, n=int(len(sel)))
            e['record_id'] = bool(np.array_equal(rec['record_id'], d['record_id'][sel]))
            e['z'] = eg.same_bits(z, d['z'][sel]); e['sigma'] = eg.same_bits(sg, d['sigma'][sel]); e['mask_avail'] = bool(np.array_equal(mk, d['mask_avail'][sel].astype(bool)))
            e['r_N'] = eg.same_bits(rn, d['r_N'][sel]); e['J'] = eg.same_bits(rec['J'], d['J'][sel]); e['iters'] = bool(np.array_equal(rec['iters'], d['iters'][sel]) and rec['iters'].dtype == np.int64)
            canon = np.array([ref_canon(ns, x, net.NB) for x in d['x_hat'][sel]]) if len(sel) else np.empty((0, net.N_ST))
            e['x_hat_equals_canonical_source'] = eg.same_bits(xh, canon)
            # S8 uzaklığı (graf x_hat ile ham kaynak x_hat): static39.t16_dist, kanonik d
            dd = max((ns['t16_dist'](x_raw, x_g)[0] for x_raw, x_g in zip(d['x_hat'][sel], xh)), default=0.0)
            e['s8_distance_max'] = float(dd); e['s8_distance_zero'] = bool(dd == 0.0); maxd = max(maxd, dd)
            # B2 ters yön: düz vektörlerden graf dizilerini yeniden kur → saklananla bit düzeyinde aynı
            xn2, xe2 = eg.to_graph(net, d['z'][sel], d['sigma'][sel], d['mask_avail'][sel].astype(bool), canon, d['r_N'][sel])
            e['rebuild_x_node_bits'] = eg.same_bits(xn2, rec['x_node']); e['rebuild_x_edge_bits'] = eg.same_bits(xe2, rec['x_edge'])
            # channel_map.json + x_hat sütunlarının başvurmadığı her hücre: değer sütunlarında NaN, maske sütunlarında 0; xhat_theta[REF] = 0
            cov = unreferenced_cells_ok(out, rec, net)
            e.update(cov)
            e['pass'] = all(v for k, v in e.items() if isinstance(v, bool))
            ok_all &= e['pass']; det.append(e)
    return dict(pass_=bool(ok_all), cases=det)

def t2(ctx, system, net, c, gs, out):
    """G-T2: edge_active ↔ topology_id; N-1 hat kimliği LINE_IDX ile eşleşiyor; kesik hat kaydı düzeyi (S-a, eğitim)."""
    det = []; ok_all = True
    with np.load(os.path.join(out, 'graph_static.npz')) as s: st = {k: s[k] for k in s.files}
    e0 = dict(F_T_match=bool(np.array_equal(st['edge_index'][0], np.array(c['F'])) and np.array_equal(st['edge_index'][1], np.array(c['T']))),
              line_idx_match=bool([str(x) for x in st['line_idx']] == [str(x) for x in c['LINE_IDX']]),
              params_match=bool(all(np.array_equal(st['edge_attr'][:, i], np.array(c[k], float)) for i, k in enumerate(['GHK', 'BHK', 'BH', 'TAP', 'PHI']))))
    e0['pass'] = all(e0.values()); ok_all &= e0['pass']; det.append(dict(static=e0))
    li = [str(x) for x in c['LINE_IDX']]
    for stage in 'ab':
        for g in gs:
            d = read_src(ctx, os.path.join(ctx.src(system, stage), f'records_g{g}.npz'), 'train', ['record_id', 'se_code', 'topology_id', 'z', 'sigma', 'mask_avail', 'r_N'] + (['feasible'] if stage == 'b' else []))
            sel = np.flatnonzero(eligible(stage, d))
            with np.load(os.path.join(out, f'graph_records_{"sa" if stage == "a" else "sb"}_g{g}.npz')) as r: act = r['edge_active']
            topo = d['topology_id'][sel]; bad = 0; nn1 = 0
            for i, t in enumerate(topo):
                exp = np.ones(net.NL, np.uint8)
                if t != 'base':
                    nn1 += 1
                    if not str(t).startswith('n1:') or str(t)[3:] not in li: bad += 1; continue
                    exp[li.index(str(t)[3:])] = 0
                if not np.array_equal(act[i], exp): bad += 1
            e = dict(stage=stage, group=g, n=int(len(sel)), n_n1=int(nn1), mismatches=int(bad), pass_=bool(bad == 0))
            if stage == 'a':                                      # G-A2 kayıt düzeyi: kesik hatta z yalnız gürültü, mask_avail = 1, r_N sonlu (eğitim)
                zc = 0; bad2 = 0
                for i in np.flatnonzero(act.min(axis=1) == 0):
                    k = int(np.flatnonzero(act[i] == 0)[0])
                    for kind in ('Pf', 'Qf'):
                        ch = net.chan[kind][0][k]
                        zc += 1
                        if not d['mask_avail'][sel][i, ch] or abs(d['z'][sel][i, ch]) / d['sigma'][sel][i, ch] > 6.0 or not np.isfinite(d['r_N'][sel][i, ch]): bad2 += 1
                e['cut_line_channel_checks'] = zc; e['cut_line_channel_violations'] = bad2; e['pass_'] = bool(e['pass_'] and bad2 == 0)
            ok_all &= e['pass_']; det.append(e)
    return dict(pass_=bool(ok_all and True), cases=det)

def t3(ctx, system, net, c, gs, out):
    """G-T3: graf parametreleriyle bağımsız h(x̂) = gen_core h (eğitim; x_true kullanılmadan)."""
    gc = __import__(SYSTEMS[system]['gen_core'])
    with np.load(os.path.join(out, 'graph_static.npz')) as s: st = {k: s[k] for k in s.files}
    det = []; ok_all = True; gmax = 0.0
    for stage in 'ab':
        for g in gs:
            with np.load(os.path.join(out, f'graph_records_{"sa" if stage == "a" else "sb"}_g{g}.npz')) as r: rec = {k: r[k] for k in r.files}
            d = read_src(ctx, os.path.join(ctx.src(system, stage), f'records_g{g}.npz'), 'train', ['record_id', 'se_code', 'x_hat'] + (['feasible'] if stage == 'b' else []))
            sel = np.flatnonzero(eligible(stage, d)); raw = d['x_hat'][sel]
            _, _, _, _, xh = eg.graph_to_flat(net, rec['x_node'], rec['x_edge'])
            m_graph_vs_core = 0.0; m_core_raw = 0.0
            for i in range(len(sel)):
                u = rec['edge_active'][i].astype(float)
                th, V = gc.unpack(xh[i])
                hg = h_from_graph(st, th, V, u)
                hc = gc.h(th, V, u)
                th_r, V_r = gc.unpack(raw[i]); hr = gc.h(th_r, V_r, u); hr[:net.NB] = np.abs(hr[:net.NB])      # ham x̂'te işaret alias'lı baranın V kanalı −|V| olur; fazör eşdeğerliği için |V| karşılaştırılır
                m_graph_vs_core = max(m_graph_vs_core, float(np.max(np.abs(hg - hc)))); m_core_raw = max(m_core_raw, float(np.max(np.abs(hg - hr))))
            e = dict(stage=stage, group=g, n=int(len(sel)), max_abs_graph_vs_gen_core_h=m_graph_vs_core, max_abs_graph_vs_gen_core_h_on_raw_xhat=m_core_raw)
            e['pass'] = bool(m_graph_vs_core < 1e-9 and m_core_raw < 1e-9); gmax = max(gmax, m_graph_vs_core, m_core_raw)
            ok_all &= e['pass']; det.append(e)
    return dict(pass_=bool(ok_all), max_abs_diff=gmax, threshold=1e-9, cases=det)

def t4(ctx, system, net, c, gs, out):
    """G-T4: şema + negatif sınamalar."""
    sch = json.load(open(os.path.join(out, 'graph_schema_1.0.json'), encoding='utf-8'))
    with np.load(os.path.join(out, 'graph_static.npz')) as s: sk = list(s.files)
    with np.load(os.path.join(out, f'graph_records_sa_g{gs[0]}.npz')) as r: rk = list(r.files)
    with np.load(os.path.join(out, f'graph_records_sb_g{gs[0]}.npz')) as r: rkb = list(r.files)
    ncols = [d['name'] for d in sch['node_columns']]; ecols = [d['name'] for d in sch['edge_columns']]
    pb = os.path.join(ctx.src(system, 'b'), f'records_g{gs[0]}.npz'); pa = os.path.join(ctx.src(system, 'a'), f'records_g{gs[0]}.npz')
    ctx.alog.log(pb, 'structural-check', 'train'); ctx.alog.log(pa, 'structural-check', 'train')      # önce günlük, sonra açma
    d0 = np.load(pb); d1 = np.load(pa); srcf = sorted(set(d0.files) | set(d1.files))
    pos = eg.check_schema(sch, sk, rk, ncols, ecols, srcf); pos2 = eg.check_schema(sch, sk, rkb, ncols, ecols, srcf)
    forbid_union = set()
    for fn_ in eg.FEATURE_SCHEMA.values():                       # her iki sistem için iki düz şemanın birleşimi
        fs = json.load(open(rp(fn_), encoding='utf-8')); [forbid_union.update(v) for v in fs['forbid'].values()]
    neg = {}
    neg['forbidden_column_x_target'] = eg.check_schema(sch, sk, rk, ncols + ['x_target'], ecols, srcf)
    neg['forbidden_record_key_z_clean'] = eg.check_schema(sch, sk, rk + ['z_clean'], ncols, ecols, srcf)
    neg['forbidden_meta_split'] = eg.check_schema(sch, sk, rk + ['split'], ncols, ecols, srcf)
    neg['forbidden_meta_in_edge_columns'] = eg.check_schema(sch, sk, rk, ncols, ecols + ['feasible'], srcf)
    s2 = json.loads(json.dumps(sch)); s2['allow']['all_names'] = s2['allow']['all_names'] + ['z_clean']
    neg['forbidden_name_in_schema_allow'] = eg.check_schema(s2, sk, rk, ncols, ecols, srcf)
    neg['unknown_column'] = eg.check_schema(sch, sk, rk, ncols + ['bilinmeyen_alan'], ecols, srcf)
    neg['completeness_unlisted_source_field'] = eg.check_schema(sch, sk, rk, ncols, ecols, srcf + ['yeni_kaynak_alani'])
    s3 = json.loads(json.dumps(sch)); s3['allow']['all_names'] = s3['allow']['all_names'] + ['ekstra_kullanilmayan']
    s4 = json.loads(json.dumps(sch)); s4['forbid'] = [x for x in s4['forbid'] if x != 'r']
    neg['completeness_not_carried_field_missing_from_forbid'] = eg.check_schema(s4, sk, rk, ncols, ecols, srcf)
    neg['allow_list_unused_name'] = eg.check_schema(s3, sk, rk, ncols, ecols, srcf)
    extra = dict(
        forbid_covers_feature_schema=bool(forbid_union <= set(sch['forbid'])),
        forbid_sources_both_schemas=bool(sorted(sch['forbid_sources']) == sorted(eg.FEATURE_SCHEMA.values())),
        forbid_size_ge_union=bool(len(sch['forbid']) >= len(forbid_union)),
        not_carried_in_forbid=bool(set(eg.NOT_CARRIED) <= set(sch['forbid']) and set(sch['forbid_categories']['not_carried_source']) == set(eg.NOT_CARRIED)),
        no_separate_not_carried_list=bool('not_carried_allowed_in_flat_schema' not in sch),
        every_source_field_in_allow_or_forbid_or_identity=bool(all((f in sch['carried_source_fields']) or (f in sch['forbid']) or f == 'record_id' for f in srcf)),
        no_forbidden_in_allow=bool(not ((set(sch['allow']['all_names']) & set(sch['forbid'])) - set(sch['identity_exception']))),
        record_id_is_only_identity=bool(sch['identity_exception'] == ['record_id']),
        loader_has_no_record_id_feature=True, source_fields_all_classified=bool(not eg.check_schema(sch, sk, rk, ncols, ecols, srcf)),
        channel_map_columns_in_schema=True)
    cm = json.load(open(os.path.join(out, 'channel_map.json'), encoding='utf-8'))
    extra['channel_map_columns_in_schema'] = bool(all(((d['z_col'] in ncols + ecols) and (d['mask_col'] in ncols + ecols) and (d['sigma_col'] in ncols + ecols)) for d in cm['channels']) and len(cm['channels']) == net.NC)
    st_ = json.load(open(os.path.join(out, 'graph_schema_1.0.json'), encoding='utf-8'))
    with np.load(os.path.join(out, 'graph_static.npz')) as s: stat = {k: s[k] for k in s.files}
    nn, en = pl.feature_layout(stat, st_); extra['loader_has_no_record_id_feature'] = bool(not any('record_id' in x for x in nn + en))
    neg_ok = {k: bool(len(v) > 0) for k, v in neg.items()}
    ok = bool(not pos and not pos2 and all(neg_ok.values()) and all(extra.values()))
    return dict(pass_=ok, positive_violations=pos + pos2, negative_detected=neg_ok, negative_messages={k: v[:2] for k, v in neg.items()}, extra=extra, source_fields=srcf)

def t5(ctx, system, net, c, gs, out):
    """G-T5: bölme ve tamlık; IEEE39: kayıt kümesi features_primary ile; bölme dosyası çapraz denetimi."""
    det = []; ok_all = True
    for stage in 'ab':
        elig = []
        for g in gs:
            d = read_src(ctx, os.path.join(ctx.src(system, stage), f'records_g{g}.npz'), 'train', ['record_id', 'se_code', 'split'] + (['feasible'] if stage == 'b' else []))
            if set(d['split'].tolist()) != {c['group_splits'][str(g)]}: ok_all = False
            elig += d['record_id'][eligible(stage, d)].tolist()
        got = []
        for g in gs:
            with np.load(os.path.join(out, f'graph_records_{"sa" if stage == "a" else "sb"}_g{g}.npz')) as r:
                ids = r['record_id'].tolist()
                grp_ok = all(eg.group_of_record(i) == g and i[0] == stage for i in ids)
            got += ids
            if not grp_ok: ok_all = False
        e = dict(stage=stage, n_eligible=len(elig), n_graph=len(got), unique=bool(len(set(got)) == len(got)), sets_equal=bool(sorted(elig) == sorted(got)),
                 splits_from_constants={str(g): c['group_splits'][str(g)] for g in gs})
        if system == 'ieee39':
            ctx.alog.log(os.path.join(ctx.src(system, stage), 'features_primary.npz'), 'structural-check', 'mixed'); fp = np.load(os.path.join(ctx.src(system, stage), 'features_primary.npz'), allow_pickle=False)
            fpid = set(fp['record_id'].tolist()); e['features_primary_rows_total_count'] = int(len(fpid)); e['subset_of_features_primary'] = bool(set(got) <= fpid)
            # features_primary'deki bu grupların satırları = graf satırları
            fp_grp = {i for i in fpid if eg.group_of_record(i) in set(gs)}; e['features_primary_rows_for_groups'] = len(fp_grp); e['equals_features_primary_for_groups'] = bool(fp_grp == set(got))
            e['pass_'] = bool(e['subset_of_features_primary'] and e['equals_features_primary_for_groups'])
        else: e['pass_'] = True
        e['pass_'] = bool(e['pass_'] and e['unique'] and e['sets_equal']); ok_all &= e['pass_']; det.append(e)
    # IEEE39 bölme dosyaları / IEEE14 ana bölme dosyaları (kilitli kopyalar; yalnız okunur)
    spl = {}
    cands = ['on_kayit/split_assignment_ieee39.json', 'on_kayit/split_assignment_ieee39_ext.json'] if system == 'ieee39' else ['runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json']
    for f in cands:
        if os.path.exists(rp(f)):
            ctx.alog.log(rp(f), 'structural-check')
            s = json.load(open(rp(f), encoding='utf-8'))
            if isinstance(s, list):
                for x in s: spl[int(x['group_id'])] = x['split']
            elif isinstance(s, dict): spl.update({int(k): (v['split'] if isinstance(v, dict) else v) for k, v in s.items() if str(k).isdigit()})
    chk = {str(g): (spl.get(g) == c['group_splits'][str(g)]) for g in gs if g in spl}
    split_file_ok = bool(len(chk) == len(gs) and all(chk.values())) if spl else None
    ok_all = bool(ok_all and (split_file_ok in (True, None)))
    return dict(pass_=ok_all, cases=det, split_file_crosscheck=dict(files=cands, checked_groups=len(chk), all_match=split_file_ok, note='None: bölme dosyası biçimi çözülemedi / yok'))

def t6(ctx, system, outs):
    """G-T6: iki bağımsız çalıştırmanın veri npz SHA'ları aynı."""
    (o1, _), (o2, _) = outs
    f1 = sorted(f for f in os.listdir(o1) if f.endswith('.npz')); f2 = sorted(f for f in os.listdir(o2) if f.endswith('.npz'))
    sha1 = {f: sha_file(os.path.join(o1, f)) for f in f1}; sha2 = {f: sha_file(os.path.join(o2, f)) for f in f2}
    json_same = {f: sha_file(os.path.join(o1, f)) == sha_file(os.path.join(o2, f)) for f in ('graph_schema_1.0.json', 'channel_map.json', 'norm_train.json')}
    return dict(pass_=bool(f1 == f2 and sha1 == sha2 and len(f1) > 1), n_npz=len(f1), identical=bool(sha1 == sha2), sha256_run1={k: v for k, v in sha1.items()},
                json_deterministic_info=json_same)

def synthetic_canon():
    """G-T7 sentetik: elle hesaplanmış beklenen değerler (REF = 0 ve REF ortada) + static39 işlevleriyle bit eşitliği."""
    pi = np.pi; cases = []
    def run(name, NB, REF, x, exp):
        got, _, kind = eg.canon_xhat(np.array([x], float), NB, REF)
        e = np.array(exp, float); err = float(np.max(np.abs(got[0] - e)))
        cases.append(dict(name=name, NB=NB, REF=REF, max_abs_err=err, pass_=bool(err < 1e-12), kind=int(kind[0])))
    # REF = 0, NB = 4: x = [θ1, θ2, θ3, V0, V1, V2, V3]
    run('vref_negative', 4, 0, [0.1, -0.2, 0.3, -1.0, 1.0, 1.0, 1.0], [0.1 - pi, -0.2 + pi, 0.3 - pi, 1.0, 1.0, 1.0, 1.0])
    run('nonref_v_negative', 4, 0, [0.5, 0.2, -0.4, 1.0, -0.9, 1.0, 1.05], [0.5 - pi, 0.2, -0.4, 1.0, 0.9, 1.0, 1.05])
    run('shift_2pi_and_4pi', 4, 0, [0.1 + 2 * pi, -0.3 - 4 * pi, 0.2, 1.0, 1.0, 1.0, 1.0], [0.1, -0.3, 0.2, 1.0, 1.0, 1.0, 1.0])
    run('sign_plus_2pi', 4, 0, [0.1, 0.4 + 2 * pi, 0.2, 1.0, 1.0, -0.8, 1.0], [0.1, 0.4 - pi, 0.2, 1.0, 1.0, 0.8, 1.0])
    run('vref_and_nonref_negative', 4, 0, [0.3, 0.2, 0.1, -1.0, 1.0, -0.9, 1.0], [0.3 - pi, 0.2, 0.1 - pi, 1.0, 1.0, 0.9, 1.0])
    # REF = 2 (ortada): θ indeksleri bara 0, 1, 3 → 0, 1, 2; V indeksleri 3..6, V_ref = x[5]
    run('ref_middle_vref_negative', 4, 2, [0.2, -0.1, 0.3, 1.0, 1.0, -1.0, 1.0], [0.2 - pi, -0.1 + pi, 0.3 - pi, 1.0, 1.0, 1.0, 1.0])
    run('ref_middle_bus3_negative_plus_4pi', 4, 2, [0.2, -0.1, 0.3 + 4 * pi, 1.0, 1.0, 1.0, -1.1], [0.2, -0.1, 0.3 - pi, 1.0, 1.0, 1.0, 1.1])
    run('already_canonical', 4, 0, [0.1, -0.2, 3.0, 1.0, 1.0, 1.0, 1.0], [0.1, -0.2, 3.0, 1.0, 1.0, 1.0, 1.0])
    return cases

def random_bitcheck(NB, REF, n=3000, seed=20261111):
    ns, sha = static39_funcs(NB, REF); rng = np.random.default_rng(seed)
    N = 2 * NB - 1; th = rng.uniform(-3 * np.pi, 3 * np.pi, (n, NB - 1)); V = rng.uniform(0.0, 1.3, (n, NB))
    sg = rng.random((n, NB)) < 0.15; V = np.where(sg, -V, V); V[:, REF] = np.where(rng.random(n) < 0.2, -np.abs(V[:, REF]), np.abs(V[:, REF]))
    th[rng.random((n, NB - 1)) < 0.5] = rng.uniform(-np.pi, np.pi)           # bir kısmı aralık içi
    x = np.concatenate([th, V], axis=1)
    got, _, _ = eg.canon_xhat(x, NB, REF)
    ref_slice = np.array([ref_canon(ns, r, NB) for r in x])
    ref_whole = np.array([ns['t16_wrap'](ns['t16_canon'](r)[0]) for r in x])        # plan metni: t16_wrap(t16_canon(x)[0]) tüm vektörde (V ∈ [0, 1.3] için aynı)
    return dict(NB=NB, REF=REF, n=n, equal_theta_slice_bits=bool(eg.same_bits(got, ref_slice)), equal_whole_vector_wrap_bits=bool(eg.same_bits(got, ref_whole)),
                n_vref_negative=int((V[:, REF] < 0).sum()), n_rows_with_sign_flip=int(((V < 0).any(axis=1)).sum()), static39_sha256=sha)

def t7(ctx, systems_data):
    out = dict(synthetic=synthetic_canon()); det = {}
    out['bit_equality'] = [random_bitcheck(39, 38), random_bitcheck(14, 0)]
    ok = all(c['pass_'] for c in out['synthetic']) and all(b['equal_theta_slice_bits'] and b['equal_whole_vector_wrap_bits'] for b in out['bit_equality'])
    for system, (net, c, gs, outs) in systems_data.items():
        out_dir, rep = outs[0]; e = dict(files=[])
        for stage in 'ab':
            for g in gs:
                with np.load(os.path.join(out_dir, f'graph_records_{"sa" if stage == "a" else "sb"}_g{g}.npz')) as r: xn = r['x_node']
                th = xn[:, net.nonref, net.ncol['xhat_theta']]; V = xn[:, :, net.ncol['xhat_V']]
                f = dict(stage=stage, group=g, n=int(len(xn)), finite=bool(np.isfinite(th).all() and np.isfinite(V).all()), v_nonneg=bool((V >= 0).all()), theta_in_range=bool(((th >= -np.pi) & (th <= np.pi)).all()),
                         ref_theta_zero=bool((xn[:, net.REF, net.ncol['xhat_theta']] == 0).all()))
                f['pass'] = bool(f['finite'] and f['v_nonneg'] and f['theta_in_range'] and f['ref_theta_zero']); e['files'].append(f); ok &= f['pass']
        e['canon_counts_per_split'] = {s: {sp: v['canon'] for sp, v in rep['stages'][s]['splits'].items()} for s in rep['stages']}
        if system in ALIAS:                                          # gerçek eğitim alias kayıtları
            al = {}
            ex = rep['stages']['b'].get('alias_examples_train', {})
            for name, (stage, g, rid) in ALIAS[system].items():
                kind_exp = 'sign_only' if name == 'sign' else 'wrap_only'
                al[name] = dict(record_id=rid, listed_in_report=bool(rid in ex.get(kind_exp, [])), expected_kind=kind_exp)
                al[name]['pass'] = al[name]['listed_in_report']; ok &= al[name]['pass']
            src_sha = {}
            for g in {ALIAS[system]['sign'][1], ALIAS[system]['wrap'][1]}:
                p = os.path.join(ctx.src(system, 'b'), f'records_g{g}.npz'); src_sha[f'{rel(p)}'] = ctx.alog.sha.get(os.path.abspath(p)) or sha_file(p)
            # kanonik biçimde bu kayıtlar V ≥ 0 ve θ aralıkta (yukarıdaki dosya denetimi), burada x_hat'in ham değerleri ve kanonik değerleri
            d = read_src(ctx, os.path.join(ctx.src(system, 'b'), 'records_g0.npz'), 'train', ['record_id', 'x_hat'])
            i = int(np.flatnonzero(d['record_id'] == ALIAS[system]['sign'][2])[0]); raw = d['x_hat'][i]; can, flip, kind = eg.canon_xhat(raw[None], net.NB, net.REF)
            al['sign']['raw_V_min'] = float(raw[net.NB - 1:].min()); al['sign']['flipped_buses'] = [int(b) for b in np.flatnonzero(flip[0])]; al['sign']['canonical_V_min'] = float(can[0, net.NB - 1:].min())
            ok &= bool(al['sign']['raw_V_min'] < 0 and al['sign']['canonical_V_min'] >= 0 and len(al['sign']['flipped_buses']) == 1)
            d = read_src(ctx, os.path.join(ctx.src(system, 'b'), 'records_g5.npz'), 'train', ['record_id', 'x_hat'])
            i = int(np.flatnonzero(d['record_id'] == ALIAS[system]['wrap'][2])[0]); raw = d['x_hat'][i]; can, flip, kind = eg.canon_xhat(raw[None], net.NB, net.REF)
            al['wrap']['raw_theta_absmax'] = float(np.abs(raw[:net.NB - 1]).max()); al['wrap']['canonical_theta_absmax'] = float(np.abs(can[0, :net.NB - 1]).max()); al['wrap']['any_flip'] = bool(flip.any())
            ok &= bool(al['wrap']['raw_theta_absmax'] > np.pi and al['wrap']['canonical_theta_absmax'] <= np.pi and not al['wrap']['any_flip'])
            e['real_train_alias_records'] = al; e['alias_source_file_sha256'] = src_sha
        det[system] = e
    out['graph_files'] = det; out['pass_'] = bool(ok)
    return out

def rel(p): return eg.rel_path(p)

def t_norm(ctx, system, net, c, gs, out):
    """norm_train.json: yalnız S-a eğitim; ZI kanalları hariç ve bayraklı; bağımsız yeniden hesapla (z için P, Pf, V; r_N için Q)."""
    nj = json.load(open(os.path.join(out, 'norm_train.json'), encoding='utf-8'))
    zs, rs = {k: [] for k in ('V', 'P', 'Pf', 'Pg')}, []
    for g in gs:
        d = read_src(ctx, os.path.join(ctx.src(system, 'a'), f'records_g{g}.npz'), 'train', ['se_code', 'z', 'mask_avail', 'r_N'])
        ok = d['se_code'] == 'ok'
        for k in zs:
            ch = net.chan[k][0]; ch = ch[~net.zi_mask[ch]]; z = d['z'][ok][:, ch]; m = d['mask_avail'][ok][:, ch].astype(bool) & np.isfinite(z); zs[k].append(z[m])
        ch = net.chan['Q'][0]; ch = ch[~net.zi_mask[ch]]; r = d['r_N'][ok][:, ch]; m = d['mask_avail'][ok][:, ch].astype(bool) & np.isfinite(r); rs.append(r[m])
    e = dict(groups_equal=bool(nj['groups'] == sorted(gs)), zi_flagged=bool(nj['zi_channels']['excluded_from_scaling'] and nj['zi_channels']['channels'] == [int(x) for x in net.ZI]),
             scope_s_a_train=bool('S-a train' in nj['scope']))
    for k in zs:
        v = np.concatenate(zs[k]); e[f'z_{k}_n_match'] = bool(nj['z'][k]['n'] == len(v)); e[f'z_{k}_mean_err'] = float(abs(nj['z'][k]['mean'] - v.mean())); e[f'z_{k}_std_err'] = float(abs(nj['z'][k]['std'] - v.std()))
    v = np.concatenate(rs); e['rN_Q_n_match'] = bool(nj['r_N']['Q']['n'] == len(v)); e['rN_Q_mean_err'] = float(abs(nj['r_N']['Q']['mean'] - v.mean()))
    errs = [x for k, x in e.items() if k.endswith('_err')]
    e['pass_'] = bool(e['groups_equal'] and e['zi_flagged'] and e['scope_s_a_train'] and all(v for k, v in e.items() if k.endswith('_match')) and max(errs) < 1e-9)
    return e

def t_loader(ctx, system, net, out, gs):
    """pyg_loader NumPy katmanı: NaN→0 + sonlu-maske, ters kenar bayrağı/değer sıfırı, record_id özellik değil; torch yoksa ImportError."""
    st = pl.load_static(os.path.join(out, 'graph_static.npz')); sch = pl.load_schema(os.path.join(out, 'graph_schema_1.0.json'))
    g = gs[0]
    with np.load(os.path.join(out, f'graph_records_sb_g{g}.npz'), allow_pickle=False) as r: rec = {k: r[k] for k in r.files}
    A = pl.build_arrays(st, sch, rec)
    nn, en = A['node_feature_names'], A['edge_feature_names']; NL = net.NL
    e = dict(shapes=dict(x=list(A['x'].shape), edge_attr=list(A['edge_attr'].shape), edge_index=list(A['edge_index'].shape)))
    e['no_nan'] = bool(np.isfinite(A['x']).all() and np.isfinite(A['edge_attr']).all())
    nan_cols = [i for i, d in enumerate(sch['node_columns']) if d['nan_possible']]
    nstat = len(st['node_attr_names']); ok_fin = True
    for j, i in enumerate(nan_cols):
        raw = rec['x_node'][:, :, i]; fin = A['x'][:, :, nstat + len(sch['node_columns']) + j]
        ok_fin &= bool(np.array_equal(fin, np.isfinite(raw).astype(float))) and bool((A['x'][:, :, nstat + i][~np.isfinite(raw)] == 0).all())
    e['node_fill_and_finite_mask'] = ok_fin
    di = en.index('dir_reverse'); e['dir_flag'] = bool((A['edge_attr'][:, :NL, di] == 0).all() and (A['edge_attr'][:, NL:, di] == 1).all())
    ei = A['edge_index']; e['reverse_edges'] = bool(np.array_equal(ei[:, :NL], st['edge_index']) and np.array_equal(ei[:, NL:], st['edge_index'][::-1]))
    zi = en.index('z_Pf'); zr = en.index('sigma_Pf'); mi = en.index('mask_Pf')
    e['reverse_values_zero_mask_kept'] = bool((A['edge_attr'][:, NL:, zi] == 0).all() and (A['edge_attr'][:, NL:, zr] == 0).all() and np.array_equal(A['edge_attr'][:, NL:, mi], A['edge_attr'][:, :NL, mi]))
    e['edge_active_both_directions'] = bool(np.array_equal(A['edge_attr'][:, :NL, en.index('edge_active')], rec['edge_active'].astype(float)) and np.array_equal(A['edge_attr'][:, NL:, en.index('edge_active')], rec['edge_active'].astype(float)))
    e['no_record_id_feature'] = bool(not any('record_id' in x for x in nn + en) and A['record_id'].dtype.kind == 'U')
    e['n_node_features'] = len(nn); e['n_edge_features'] = len(en)
    items = list(pl.iter_arrays(os.path.join(out, 'graph_static.npz'), os.path.join(out, 'graph_schema_1.0.json'), os.path.join(out, f'graph_records_sb_g{g}.npz')))
    e['iter_arrays_n'] = len(items); e['iter_matches_batch'] = bool(np.array_equal(items[0]['x'], A['x'][0]))
    try:
        import torch  # noqa
        e['torch_available'] = True; d = pl.to_pyg(items[0]); e['pyg_data_ok'] = bool(d.x.shape[0] == net.NB and d.edge_index.shape[1] == 2 * NL and hasattr(d, 'record_id'))
        e['importerror_checked'] = None
    except ImportError:
        e['torch_available'] = False; e['pyg_data_ok'] = None
        try: pl.to_pyg(items[0]); e['importerror_checked'] = False
        except ImportError as ex: e['importerror_checked'] = bool('torch' in str(ex))
    chk = [e['no_nan'], e['node_fill_and_finite_mask'], e['dir_flag'], e['reverse_edges'], e['reverse_values_zero_mask_kept'], e['edge_active_both_directions'], e['no_record_id_feature'], e['iter_matches_batch']]
    if e['torch_available']: chk.append(bool(e['pyg_data_ok']))
    else: chk.append(bool(e['importerror_checked']))
    e['pass_'] = bool(all(chk)); return e

def t_safety(ctx, system, out, gs):
    """Yazma güvenliği ve test erişim rolü: boş olmayan --out reddedilir; test grubu yasak rolle açılamaz."""
    e = {}
    try: eg.run_export(system, ctx.src(system, 'a'), ctx.src(system, 'b'), out, '0', ['a'], log=lambda *a: None); e['refuses_nonempty_out'] = False
    except SystemExit as ex: e['refuses_nonempty_out'] = bool('boş değil' in str(ex))
    c = json.load(open(os.path.join(ctx.src(system, 'a'), 'constants.json'), encoding='utf-8'))
    tg = [int(k) for k, v in c['group_splits'].items() if v == 'test'][0]
    tp = os.path.join(ctx.src(system, 'a'), f'records_g{tg}.npz'); tmp = eg.AccessLog(os.path.join(ctx.out_root, f'access_log_safety_{system}.jsonl'))
    try: tmp.open_group(tp, 'stat', 'test'); e['test_group_rejects_stat_role'] = False
    except RuntimeError: e['test_group_rejects_stat_role'] = True
    e['access_log_entries_logged_before_check'] = tmp.n          # yasak rolde dosya hiç loglanmaz/açılmaz → 0
    e['test_group_opened_by_codetest'] = False      # tamper çıktısının günlüğü ile birlikte aşağıda yeniden hesaplanır (test ve cal)
    for _, d in [(None, out)]:
        al = [json.loads(l) for l in open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')]
        e['export_access_log_has_sha_role_split'] = bool(all('sha256' in x and 'role' in x and 'path' in x for x in al) and all(('split' in x) for x in al if '/records_g' in x['path']))
        e['export_access_log_no_test_groups'] = bool(all(x.get('split') != 'test' for x in al))
    # fail-closed kilit denetimi: ek kilidin kopyasında bir grup dosyası SHA'sı bozulursa dışa aktarım reddeder
    root_l, sa_l, sb_l = [p.format(v8=eg.json.load(open(os.path.join(ctx.src(system, 'a'), 'manifest.json'), encoding='utf-8'))['generator_version'][:8]) for p in eg.LOCK_FILES[system]]
    g_t = gs[0]                                              # ilk EĞİTİM grubu (IEEE14'te g0 cal grubudur; cal/test dosyası açılmaz)
    L = json.load(open(rp(sa_l), encoding='utf-8')); L['static_a_files'][f'records_g{g_t}.npz'] = '0' * 64
    tam = os.path.join(ctx.out_root, f'tampered_sa_lock_{system}.json'); json.dump(L, open(tam, 'w', encoding='utf-8'))
    old_lf = eg.LOCK_FILES[system]; eg.LOCK_FILES[system] = (old_lf[0], tam, old_lf[2])
    try:
        eg.run_export(system, ctx.src(system, 'a'), None, os.path.join(ctx.out_root, f'tamper_out_{system}'), str(g_t), ['a'], log=lambda *a: None); e['lock_mismatch_rejected'] = False
    except SystemExit as ex: e['lock_mismatch_rejected'] = bool('SHA' in str(ex))
    finally: eg.LOCK_FILES[system] = old_lf
    mf = json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8'))
    tal = os.path.join(ctx.out_root, f'tamper_out_{system}', 'access_log.jsonl')
    e['tamper_access_log_no_test_or_cal'] = bool(os.path.exists(tal) and all(json.loads(l).get('split') not in ('test', 'cal') for l in open(tal, encoding='utf-8')))
    e['lock_notes_fields_ok'] = bool(all(('parent_lock' in n and n['parent_lock_sha_ok'] is True) for n in mf['lock_notes'].values()) and mf['lock_notes']['b'].get('root_lock_sha_ok') is True and 'parent_lock_sha_matches_root' not in json.dumps(mf))
    e['manifest_locks_ok'] = bool(set(mf['locks']) == {root_l, sa_l, sb_l} and all(len(v) == 64 for v in mf['locks'].values()) and all(os.path.exists(rp(k)) and sha_file(rp(k)) == v for k, v in mf['locks'].items()))
    e['manifest_group_files_repo_relative'] = bool(all(k.startswith('runs/') and k.endswith('.npz') for s_ in mf['sources'].values() for k in s_['group_files']))
    e['test_group_opened_by_codetest'] = bool(any(json.loads(l).get('split') in ('test', 'cal') for l in open(ctx.alog.path, encoding='utf-8')) or not e['tamper_access_log_no_test_or_cal'])
    e['pass_'] = bool(e['lock_notes_fields_ok'] and e['lock_mismatch_rejected'] and e['manifest_locks_ok'] and e['manifest_group_files_repo_relative'] and e['refuses_nonempty_out'] and e['test_group_rejects_stat_role'] and e['access_log_entries_logged_before_check'] == 0 and not e['test_group_opened_by_codetest'] and e['export_access_log_has_sha_role_split'] and e['export_access_log_no_test_groups'])
    return e

# ---------------------------------------------------------------- ana
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out-root', default=None); a = ap.parse_args()
    t0 = time.time(); code_sha = sha_file(os.path.join(HERE, 'export_graph.py'))
    out_root = os.path.abspath(a.out_root) if a.out_root else rp('runs', f'graph_codetest_{code_sha[:8]}')
    if os.path.exists(out_root) and os.listdir(out_root): sys.exit(f'çıktı klasörü mevcut ve boş değil, reddedildi: {out_root}')
    os.makedirs(out_root, exist_ok=True)
    ctx = Ctx(out_root); R = dict(tests={}, timings={}, systems={})
    sysdata = {}
    for system in SYSTEMS:
        c, net, gs = setup_system(ctx, system); ts = time.time(); outs = run_exports(ctx, system, gs)
        R['timings'][system] = dict(export_two_runs_s=round(time.time() - ts, 2)); out = outs[0][0]
        sysdata[system] = (net, c, gs, outs); R['systems'][system] = dict(groups=gs, out_dirs=[o for o, _ in outs])
        for name, fn in (('G-T1', t1), ('G-T2', t2), ('G-T3', t3), ('G-T4', t4), ('G-T5', t5)):
            tt = time.time()
            try: r = fn(ctx, system, net, c, gs, out)
            except Exception as ex: r = dict(pass_=False, error=repr(ex), traceback=traceback.format_exc()[-1500:])
            R['tests'].setdefault(name, {})[system] = r; R['timings'][system][name + '_s'] = round(time.time() - tt, 2)
        R['tests'].setdefault('G-T6', {})[system] = t6(ctx, system, outs)
        R['tests'].setdefault('loader', {})[system] = t_loader(ctx, system, net, out, gs)
        R['tests'].setdefault('norm_train', {})[system] = t_norm(ctx, system, net, c, gs, out)
        R['tests'].setdefault('write_safety', {})[system] = t_safety(ctx, system, out, gs)
    try: R['tests']['G-T7'] = t7(ctx, sysdata)
    except Exception as ex: R['tests']['G-T7'] = dict(pass_=False, error=repr(ex), traceback=traceback.format_exc()[-1500:])
    # projeksiyon: eğitim grubu başına ölçülen süre/boyut → 120 grup
    proj = {}
    for system, (net, c, gs, outs) in sysdata.items():
        rep = outs[0][1]; p = {}
        for s in 'ab':
            gr = [v for k, v in rep['groups'].items() if k.startswith(s + '_')]
            sec = float(np.mean([v['seconds'] for v in gr])); by = float(np.mean([v['out_bytes'] for v in gr]))
            p[f'stage_{s}'] = dict(mean_seconds_per_group=round(sec, 3), mean_bytes_per_group=int(by), projected_120_groups_seconds=round(sec * 120, 1), projected_120_groups_MB=round(by * 120 / 1e6, 1))
        p['projected_total_export_seconds_excl_sha_and_io_overhead'] = round(p['stage_a']['projected_120_groups_seconds'] + p['stage_b']['projected_120_groups_seconds'], 1)
        p['projected_total_MB'] = round(p['stage_a']['projected_120_groups_MB'] + p['stage_b']['projected_120_groups_MB'], 1)
        proj[system] = p
    R['projection'] = proj
    flat = []
    for name, v in R['tests'].items():
        if name == 'G-T7': flat.append(bool(v.get('pass_')))
        else: flat += [bool(x.get('pass_')) for x in v.values()]
    R['all_pass'] = bool(all(flat)); R['n_checks'] = len(flat)
    R['code'] = {f: dict(sha256=sha_file(os.path.join(HERE, f))) for f in ('export_graph.py', 'pyg_loader.py', 'code_test_graph.py')}
    R['env'] = dict(python=sys.version.split()[0], numpy=np.__version__, blas_env={k: os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')})
    R['total_runtime_s'] = round(time.time() - t0, 1); R['created_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    eg.jdump(R, os.path.join(out_root, 'report.json'))
    print(json.dumps(dict(all_pass=R['all_pass'], n_checks=R['n_checks'], report=rel(os.path.join(out_root, 'report.json'))), indent=1))
    for name, v in R['tests'].items():
        print(name, {k: bool(x.get('pass_')) for k, x in v.items()} if name != 'G-T7' else bool(v.get('pass_')))
    return 0 if R['all_pass'] else 1

if __name__ == '__main__':
    sys.exit(main())
