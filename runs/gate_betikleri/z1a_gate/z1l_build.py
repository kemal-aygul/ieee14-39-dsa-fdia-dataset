# Gate Z1-L: synthetic repo root in the REAL layout (ieee14 + ieee39 names), real generator copies, plan + card copies. No real data copied.
import os, sys, json, shutil, hashlib
import numpy as np
REPO = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
SPLIT = {0: 'train', 1: 'train', 2: 'train', 3: 'train', 4: 'val', 5: 'cal', 6: 'train', 7: 'train', 8: 'val', 9: 'cal', 10: 'test', 11: 'test'}
ND, NNOISE, FAMS = 4, 2, ['C1', 'C2-F']
LAY = {
 'ieee14': dict(pts=['runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json'], spl=['runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json'],
                sa='runs/static_a_0411896d', sb='runs/static_b_0411896d',
                locks=['on_kayit/analiz_kumesi_kilidi_ieee14.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json'],
                core='generator/static_core.py', core_key='static_core_sha', graph='runs/ieee14_graph_v1', m1='runs/m1_dsa_v1', nlj=3, npv=2, seed=7),
 'ieee39': dict(pts=['runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json'], spl=['on_kayit/split_assignment_ieee39.json', 'on_kayit/split_assignment_ieee39_ext.json'],
                sa='runs/ieee39_static_a_88d748d4', sb='runs/ieee39_static_b_88d748d4',
                locks=['on_kayit/analiz_kumesi_kilidi_ieee39.json', 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json', 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json', 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json'],
                core='generator/static_core39.py', core_key='static_core39_sha', graph='runs/ieee39_graph_v1_88d748d4', m1=None, nlj=4, npv=3, seed=11),
}
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def W(root, rel, obj):
    p = os.path.join(root, *rel.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(obj if isinstance(obj, str) else json.dumps(obj))
    return p
def build_system(root, system, dup_val=False):
    L = LAY[system]; rng = np.random.default_rng(L['seed']); R = lambda rel: os.path.join(root, *rel.split('/'))
    groups = {g: dict(group_id=g, band=g % 3, alpha=float(rng.uniform(0.8, 1.05)), lj=[round(float(x), 6) for x in rng.uniform(0.95, 1.05, L['nlj'])], split=SPLIT[g]) for g in SPLIT}
    pvs = {(g, d): [float(x) for x in rng.uniform(0.5, 2.0, L['npv'])] for g in SPLIT for d in range(ND)}
    if dup_val:                                          # val group 4 = exact copy of train group 0 (data finding, not a code defect)
        groups[4].update(alpha=groups[0]['alpha'], lj=list(groups[0]['lj']))
        for d in range(ND): pvs[(4, d)] = list(pvs[(0, d)])
    pts = {0: [], 1: []}
    for g in SPLIT:
        for d in range(ND):
            base = dict(alpha=groups[g]['alpha'], lj=groups[g]['lj'], pv=pvs[(g, d)], th=[0.1] * 3, V=[1.0] * 3, pg=[1.0], qg=[0.1], slack_p=0.5, slack_q=0.1, h_true=[0.0] * 4,
                        group_id=g, band=groups[g]['band'], split=SPLIT[g], dispatch_id=d)
            pts[0 if g < 6 else 1] += [dict(base, op_id=f'g{g}_d{d}', event_type='none'), dict(base, op_id=f'g{g}_d{d}_drift0', event_type='drift', parent_id=f'g{g}_d{d}'),
                                       dict(base, op_id=f'g{g}_d{d}_n10', event_type='n1', parent_id=f'g{g}_d{d}', uline=3, event_branch='Line_4')]
    W(root, L['pts'][0], dict(points=pts[0])); W(root, L['pts'][1], dict(points=pts[1]))
    W(root, L['spl'][0], [groups[g] for g in range(6)]); W(root, L['spl'][1], [groups[g] for g in range(6, 12)])
    const = dict(NB=3, group_splits={str(g): SPLIT[g] for g in SPLIT}, group_band={str(g): groups[g]['band'] for g in SPLIT}, n_points=12 * len(SPLIT), n_groups=len(SPLIT))
    for dd in (L['sa'], L['sb']): W(root, dd + '/constants.json', const)
    log = []; idx = {'a': [], 'b': []}
    for g in SPLIT:
        ra = {k: [] for k in ('record_id', 'op_id', 'group_id', 'split', 'seed_key', 'topology_id', 'attack_family')}; rb = {k: [] for k in list(ra) + ['parent_record_id']}
        for d in range(ND):
            for n in range(NNOISE):
                op = f'g{g}_d{d}'; rid = f'a:{op}:{n}'
                for k, v in (('record_id', rid), ('op_id', op), ('group_id', g), ('split', SPLIT[g]), ('seed_key', f'[30, {g}, {d}, 0, {n}]'), ('topology_id', 'base'), ('attack_family', 'clean')): ra[k].append(v)
                for fi, fam in enumerate(FAMS):
                    brid = f'b:{op}:{n}:{fam}'
                    for k, v in (('record_id', brid), ('op_id', op), ('group_id', g), ('split', SPLIT[g]), ('seed_key', f'[31, {fi + 1}, {g}, {d}, {n}]'), ('topology_id', 'base'), ('attack_family', fam), ('parent_record_id', rid)): rb[k].append(v)
                    log.append(dict(record_id=brid, family=fam, feasible=1, target_magnitude=1.5, target_buses=[1], access_rtus=[]))
        for st, rr, dd in (('a', ra, L['sa']), ('b', rb, L['sb'])):
            arrs = {k: np.array(v) for k, v in rr.items()}; m = len(rr['record_id']); arrs['z'] = rng.normal(size=(m, 5)); arrs['x_hat'] = rng.normal(size=(m, 3))
            fp = R(f'{dd}/records_g{g}.npz'); os.makedirs(os.path.dirname(fp), exist_ok=True); np.savez(fp, **arrs)
            idx[st].append(dict(stage=st, group_id=g, split=SPLIT[g], file=f'records_g{g}.npz', n=m, sha256=sha(fp)))
    for st, dd in (('a', L['sa']), ('b', L['sb'])): W(root, dd + '/records_index.jsonl', ''.join(json.dumps(r) + '\n' for r in idx[st]))
    W(root, L['sb'] + '/attack_log.jsonl', ''.join(json.dumps(r) + '\n' for r in log))
    return L
def build_meta(root, system):
    L = LAY[system]; R = lambda rel: os.path.join(root, *rel.split('/'))
    W(root, L['core'], "def magnitude_pool(points, stat_splits=('train', 'val', 'cal')):\n    out = []\n    for p in points:\n        if p['split'] not in stat_splits: continue\n        out.append(1)\n    return out\n")
    W(root, 'generator/export_graph.py', "def f(norm, split, gid):\n    if split == 'train': norm.update(gid)\n")
    shas = dict(points_sha_main=sha(R(L['pts'][0])), points_sha_ext=sha(R(L['pts'][1])), split_sha_main=sha(R(L['spl'][0])), split_sha_ext=sha(R(L['spl'][1])))
    W(root, L['sa'] + '/manifest.json', shas); W(root, L['sb'] + '/manifest.json', dict(shas, **{L['core_key']: sha(R(L['core']))}, magnitude_pool_n=10))
    nA = ND * NNOISE; train = [g for g, s in SPLIT.items() if s == 'train']; nontest = [g for g, s in SPLIT.items() if s != 'test']
    W(root, L['sa'] + '/report.json', dict(tests=dict(T3=dict(n=nA * len(nontest), by_split=dict(train=0.5, val=0.5, cal=0.5)))))
    W(root, L['graph'] + '/norm_train.json', dict(groups=train, n_records=nA * len(train), scope='S-a train only'))
    W(root, L['graph'] + '/manifest.json', dict(code_file='generator/export_graph.py', code_sha256=sha(R('generator/export_graph.py'))))
    if L['m1']:
        W(root, 'generator/m1a_dsa.py', '# m1 stub\n')
        ents = [dict(kind='records:train', path=f"{L['sa']}/records_g{g}.npz") for g in train] + [dict(kind='records:val', path=f"{L['sa']}/records_g{g}.npz") for g, s in SPLIT.items() if s == 'val']
        W(root, L['m1'] + '/access_log.jsonl', ''.join(json.dumps(e) + '\n' for e in ents))
        W(root, L['m1'] + '/manifest.json', dict(data=dict(n_record_files_opened=len(ents)), code={'m1a_dsa.py': sha(R('generator/m1a_dsa.py'))}))
    W(root, L['locks'][0], dict(synthetic_root_lock=system)); W(root, L['locks'][1], dict(run_dir=L['sa'])); W(root, L['locks'][2], dict(run_dir=L['sb'])); W(root, L['locks'][3], dict(synthetic_graph_lock=system))
def build(root, dup_val_systems=()):
    if os.path.exists(root): shutil.rmtree(root)
    os.makedirs(os.path.join(root, 'generator')); os.makedirs(os.path.join(root, 'plan_taslak')); os.makedirs(os.path.join(root, 'on_kayit'))
    for f in ('leakage_audit.py', 'audit_leakage.py', 'write_lock_z1.py', 'verify_lock_z1.py'): shutil.copy(os.path.join(REPO, 'generator', f), os.path.join(root, 'generator', f))
    shutil.copy(os.path.join(REPO, 'plan_taslak', 'ZENGINLESTIRME_PLANI_Z1.md'), os.path.join(root, 'plan_taslak', 'ZENGINLESTIRME_PLANI_Z1.md'))
    shutil.copy(os.path.join(REPO, 'plan_taslak', 'Z1A_KOSU_KARTI.md'), os.path.join(root, 'on_kayit', 'Z1A_KOSU_KARTI.md'))
    for s in ('ieee14', 'ieee39'): build_system(root, s, s in dup_val_systems)
    for s in ('ieee14', 'ieee39'): build_meta(root, s)        # code stubs after both systems (export_graph shared)
if __name__ == '__main__':
    build(sys.argv[1], tuple(x for x in (sys.argv[2] if len(sys.argv) > 2 else '').split(',') if x))
    print('built', sys.argv[1])
