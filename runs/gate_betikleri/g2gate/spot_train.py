# Bagimsiz yalniz-egitim noktasal denetim (G2 sonuc gate'i). Yalniz train gruplari acilir. Depoya yazmaz.
import json, numpy as np, re
R = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
G = R + '/runs/ieee14_graph_v1'
C = json.load(open(R + '/runs/static_a_0411896d/constants.json', encoding='utf-8'))
GS = {int(k): v for k, v in C['group_splits'].items()}
TR = sorted(g for g, s in GS.items() if s == 'train')
CM = json.load(open(G + '/channel_map.json', encoding='utf-8'))
NB, NL, REF = C['NB'], C['NL'], C['REF']; NC = len(C['KIND']); MW = 3 * NB + 2 * NL
ncol = {n: i for i, n in enumerate(CM['node_columns'])}; ecol = {n: i for i, n in enumerate(CM['edge_columns'])}
def same(a, b): a = np.ascontiguousarray(a); b = np.ascontiguousarray(b); return a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()
def canon(x):
    x = x.copy(); oth = [k for k in range(NB) if k != REF]; ti = [k if k < REF else k - 1 for k in oth]; vi = [NB - 1 + k for k in oth]
    ref = NB - 1 + REF; a = x[:, ref] < 0
    x[:, ti] = np.where(a[:, None], x[:, ti] + np.pi, x[:, ti]); x[:, ref] = np.abs(x[:, ref]) * np.where(a, 1, 1)
    neg = x[:, vi] < 0; x[:, ti] = np.where(neg, x[:, ti] + np.pi, x[:, ti]); x[:, vi] = np.where(neg, -x[:, vi], x[:, vi])
    th = x[:, :NB - 1]; x[:, :NB - 1] = th - 2 * np.pi * np.round(th / (2 * np.pi)); return x
opened = []
res = {}
for st, sdir in (('a', 'static_a_0411896d'), ('b', 'static_b_0411896d')):
    for g in (TR[0], TR[-1]):
        assert GS[g] == 'train'
        sp = f'{R}/runs/{sdir}/records_g{g}.npz'; gp = f'{G}/graph_records_s{st}_g{g}.npz'; opened += [sp, gp]
        D = np.load(sp, allow_pickle=False); Gr = np.load(gp, allow_pickle=False)
        assert set(np.unique(D['split'].astype(str))) == {'train'}
        keep = D['se_code'].astype(str) == 'ok'
        if st == 'b': keep &= D['feasible'] == 1
        ok = {}
        ok['record_id'] = np.array_equal(Gr['record_id'].astype(str), D['record_id'].astype(str)[keep])
        XN, XE = Gr['x_node'], Gr['x_edge']; n = keep.sum()
        z = np.full((n, NC), np.nan); sg = np.full((n, NC), np.nan); mk = np.zeros((n, NC)); rn = np.full((n, MW), np.nan)
        for r in CM['channels']:
            X, cols = (XE, ecol) if r['scope'] == 'edge' else (XN, ncol); c = r['channel']; i = r['index']
            z[:, c] = X[:, i, cols[r['z_col']]]; sg[:, c] = X[:, i, cols[r['sigma_col']]]; mk[:, c] = X[:, i, cols[r['mask_col']]]
            if r['rN_col']: rn[:, r['rN_channel']] = X[:, i, cols[r['rN_col']]]
        ok['z'] = same(z, D['z'][keep].astype(np.float64)); ok['sigma'] = same(sg, D['sigma'][keep].astype(np.float64))
        ok['mask'] = np.array_equal(mk != 0, D['mask_avail'][keep].astype(bool)); ok['r_N'] = same(rn, D['r_N'][keep].astype(np.float64))
        xh = np.empty((n, 2 * NB - 1)); oth = [k for k in range(NB) if k != REF]
        xh[:, :NB - 1] = XN[:, oth, ncol['xhat_theta']]; xh[:, NB - 1:] = XN[:, :, ncol['xhat_V']]
        ok['x_hat_canon'] = same(xh, canon(D['x_hat'][keep].astype(np.float64))); ok['ref_theta0'] = bool((XN[:, REF, ncol['xhat_theta']] == 0).all())
        ok['J'] = same(Gr['J'], D['J'][keep].astype(np.float64)); ok['iters'] = np.array_equal(Gr['iters'], D['iters'][keep].astype(np.int64))
        tid = D['topology_id'].astype(str)[keep]; ea = np.ones((n, NL), np.int64)
        for k, t in enumerate(tid):
            if t != 'base': ea[k, C['LINE_IDX'].index(t[3:])] = 0
        ok['edge_active'] = np.array_equal(Gr['edge_active'].astype(np.int64), ea); ok['n_n1'] = int((tid != 'base').sum())
        ok['keys'] = sorted(Gr.files) == sorted(['record_id', 'x_node', 'x_edge', 'edge_active', 'J', 'iters'])
        res[f'{st}_g{g}'] = (int(n), ok)
S = np.load(G + '/graph_static.npz', allow_pickle=False); opened.append(G + '/graph_static.npz')
st_ok = dict(edge_index=np.array_equal(S['edge_index'], np.array([C['F'], C['T']])), edge_attr=same(S['edge_attr'], np.stack([np.array(C[k], np.float64) for k in ('GHK', 'BHK', 'BH', 'TAP', 'PHI')], 1)),
             line_idx=list(S['line_idx'].astype(str)) == [str(x) for x in C['LINE_IDX']], ref=int(S['ref_bus'][0]) == REF, gen_bus=list(S['gen_bus']) == list(C['GEN_BUS']))
for k, v in res.items(): print(k, 'n', v[0], {a: b for a, b in v[1].items()})
print('graph_static', st_ok)
# norm_train: z_V ve z_P (ZI haric) yalniz S-a train 72 grup, bagimsiz
N = json.load(open(G + '/norm_train.json', encoding='utf-8'))
KIND = C['KIND']; ZI = set(C['ZI'])
vals = {k: [] for k in ('V', 'P', 'Pf')}
for g in TR:
    sp = f'{R}/runs/static_a_0411896d/records_g{g}.npz'; opened.append(sp); D = np.load(sp, allow_pickle=False)
    keep = D['se_code'].astype(str) == 'ok'; z = D['z'][keep].astype(np.float64); m = D['mask_avail'][keep].astype(bool)
    for k in vals:
        ch = [c for c in range(len(KIND)) if KIND[c] == k and c not in ZI]; zz = z[:, ch]; mm = m[:, ch] & np.isfinite(zz); vals[k].append(zz[mm])
for k, L in vals.items():
    v = np.concatenate(L); d = N['z'][k]
    print('norm', k, 'n', v.size == d['n'], 'mean_err', abs(v.mean() - d['mean']), 'std0_err', abs(v.std() - d['std']), 'min', v.min() == d['min'], 'max', v.max() == d['max'])
print('opened files:', len(opened), 'all train/static:', all(('graph_static' in p) or GS[int(re.search(r'_g(\d+)\.npz$', p).group(1))] == 'train' for p in opened))
