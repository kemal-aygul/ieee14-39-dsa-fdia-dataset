# Gate reviewer's own label derivation (card §3) on a few TRAIN groups; compares to producer output and auditor derive().
import sys, os, json
import numpy as np
REPO = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset'
sys.path.insert(0, os.path.join(REPO, 'generator'))
import audit_localization as al   # only for derive() comparison
LAY = {'ieee14': ('runs/static_a_0411896d', 'runs/static_b_0411896d', 'runs/ieee14_graph_v1'),
       'ieee39': ('runs/ieee39_static_a_88d748d4', 'runs/ieee39_static_b_88d748d4', 'runs/ieee39_graph_v1_88d748d4')}
BUSF = {'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3'}
def mine(system, g, prod_dir):
    sa, sb, gr = (os.path.join(REPO, p) for p in LAY[system])
    C = json.load(open(os.path.join(sb, 'constants.json'), encoding='utf-8'))
    NB, REF, NC = int(C['NB']), int(C['REF']), len(C['KIND'])
    assert C['group_splits'][str(g)] == 'train', 'TRAIN ONLY'
    out = {}
    for st, d in (('a', sa), ('b', sb)):
        z = np.load(os.path.join(d, f'records_g{g}.npz'), allow_pickle=False)
        rid = z['record_id']; se = z['se_code']; fam = z['attack_family']; mt = z['mask_true']
        if st == 'b':
            feas = z['feasible']; c = z['c']; tbs = z['target_buses']; cbs = z['changed_buses']
        rows = [i for i in range(len(rid)) if str(se[i]) == 'ok' and (st == 'a' or int(feas[i]) == 1)]
        n = len(rows)
        yt = np.zeros((n, NB), bool); yc = np.zeros((n, NB), bool); ych = np.zeros((n, NC), bool); bld = np.zeros(n, bool)
        cnt = {}
        for j, i in enumerate(rows):
            f = str(fam[i]); k = cnt.setdefault(f, dict(n=0, yt=0, yc=0, empty_t=0, ref=0, tle=0, cble=0))
            k['n'] += 1
            bld[j] = (f != 'C1')
            if f in BUSF or f == 'C1': ych[j] = mt[i]
            if f in BUSF:
                cv = [float(x) for x in c[i]]
                mx = max(abs(x) for x in cv)
                tb = json.loads(str(tbs[i])); cb = json.loads(str(cbs[i]))
                for b in range(NB):
                    if b == REF: m = abs(cv[NB - 1 + REF]) / mx
                    else:
                        th = b if b < REF else b - 1
                        m = max(abs(cv[th]), abs(cv[NB - 1 + b])) / mx
                    yc[j, b] = m > 1e-6
                    yt[j, b] = (b in tb) and yc[j, b]
                k['yt'] += int(yt[j].sum()); k['yc'] += int(yc[j].sum()); k['empty_t'] += int(not yt[j].any()); k['ref'] += int(yc[j, REF])
                k['tle'] += sum(1 for b in tb if not yc[j, b]); k['cble'] += sum(1 for b in cb if not yc[j, b])
        grid = np.load(os.path.join(gr, f'graph_records_s{st}_g{g}.npz'), allow_pickle=False)['record_id']
        assert np.array_equal(grid.astype(str), rid[rows].astype(str)), 'row set/order vs graph'
        out[st] = dict(record_id=grid, y_target=yt, y_changed=yc, y_channel=ych, bus_label_defined=bld, cnt=cnt, NB=NB, REF=REF, NC=NC)
        # compare with producer output
        P = np.load(os.path.join(prod_dir, f'labels_loc_s{st}_g{g}.npz'), allow_pickle=False)
        eq = {k: bool(P[k].dtype == out[st][k].dtype and P[k].shape == out[st][k].shape and np.array_equal(P[k], out[st][k])) for k in ('record_id', 'y_target', 'y_changed', 'y_channel', 'bus_label_defined')}
        eq['record_id_bytes'] = P['record_id'].tobytes() == grid.tobytes() and P['record_id'].dtype == grid.dtype
        eq['files'] = sorted(P.files)
        # compare with auditor derive()
        fields = al.SRC_FIELDS_A if st == 'a' else al.SRC_FIELDS_B
        Fall = {k: z[k] for k in fields}
        sel = (Fall['se_code'].astype(str) == 'ok') if st == 'a' else ((Fall['feasible'].astype(np.int64) == 1) & (Fall['se_code'].astype(str) == 'ok'))
        Fd = {k: v[sel] for k, v in Fall.items()}
        V = al.Tally(); E, stats, dist = al.derive(st, Fd, NB, REF, NC, V, need_dist=False)
        eqa = {k: bool(np.array_equal(E[ek], out[st][k])) for k, ek in (('y_target', 'y_target'), ('y_changed', 'y_changed'), ('y_channel', 'y_channel'), ('bus_label_defined', 'defined'))}
        print(json.dumps(dict(system=system, group=g, stage=st, n=n, NB=NB, REF=REF, vs_producer=eq, vs_auditor_derive=eqa, auditor_violations=dict(V.n),
                              ones=dict(y_target=int(yt.sum()), y_changed=int(yc.sum()), ref_col=int(yc[:, REF].sum()), y_channel=int(ych.sum())), counts=cnt)))
if __name__ == '__main__':
    system = sys.argv[1]; prod = sys.argv[2]
    for g in [int(x) for x in sys.argv[3].split(',')]: mine(system, g, prod)
