# Gate scratch: full-run (all groups) integration of worker-1 exporter -> worker-2 auditor on a SYNTHETIC repo in real layout.
import os, sys, json, shutil, hashlib, io, contextlib
GEN = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/generator'
sys.path.insert(0, GEN)
sys.dont_write_bytecode = True
import numpy as np
import selftest_audit_leakage as ST
import leakage_audit as LA
import audit_leakage as AL

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def wj(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: json.dump(o, f)
def w(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(t)

V8 = ST.V8
def build(root, dup_val=False):
    if os.path.exists(root): shutil.rmtree(root)
    groups, pts = ST.build_sources(root)
    P = lambda rel: os.path.join(root, *rel.split('/'))
    if dup_val:
        # val group 4 becomes an exact copy of train group 0 (alpha, lj in split file and points; pv per dispatch)
        sp = P('runs/full_v1/split_assignment.json'); rows = json.load(open(sp))
        g0 = next(r for r in rows if r['group_id'] == 0)
        for r in rows:
            if r['group_id'] == 4: r['alpha'] = g0['alpha']; r['lj'] = list(g0['lj'])
        wj(sp, rows)
        pp = P('runs/full_v1/points.json'); d = json.load(open(pp))
        src = {p['dispatch_id']: p for p in d['points'] if p['group_id'] == 0 and p['event_type'] == 'none'}
        for p in d['points']:
            if p['group_id'] == 4:
                p['alpha'] = g0['alpha']; p['lj'] = list(g0['lj']); p['pv'] = list(src[p['dispatch_id']]['pv'])
        wj(pp, d)
        ST.write_sa_manifest(root)
    sa, sb = f'runs/static_a_{V8}', f'runs/static_b_{V8}'
    shutil.copy(P(sa + '/constants.json'), P(sb + '/constants.json'))
    w(P('generator/static_core.py'), "def magnitude_pool(points, stat_splits=('train', 'val', 'cal')):\n    out = []\n    for p in points:\n        if p['split'] not in stat_splits: continue\n        out.append(1)\n    return out\n")
    w(P('generator/export_graph.py'), "def f(norm, split, gid):\n    if split == 'train': norm.update(gid)\n")
    w(P('generator/m1a_dsa.py'), "# m1 stub\n")
    wj(P(sb + '/manifest.json'), dict(static_core_sha=sha(P('generator/static_core.py')), magnitude_pool_n=10,
         points_sha_main=sha(P('runs/full_v1/points.json')), points_sha_ext=sha(P(f'runs/full_v1_ext_{V8}/points.json')),
         split_sha_main=sha(P('runs/full_v1/split_assignment.json')), split_sha_ext=sha(P('on_kayit/split_assignment_ext.json'))))
    train = [g for g, s in ST.SPLIT.items() if s == 'train']
    na = ST.ND * ST.NNOISE
    wj(P('runs/ieee14_graph_v1/norm_train.json'), dict(groups=train, n_records=na * len(train), scope='S-a train only'))
    wj(P('runs/ieee14_graph_v1/manifest.json'), dict(code_file='generator/export_graph.py', code_sha256=sha(P('generator/export_graph.py'))))
    ents = [dict(kind='records:train', path=f'{sa}/records_g{g}.npz') for g in train] + [dict(kind='records:val', path=f'{sa}/records_g{g}.npz') for g, s in ST.SPLIT.items() if s == 'val']
    w(P('runs/m1_dsa_v1/access_log.jsonl'), '\n'.join(json.dumps(e) for e in ents) + '\n')
    wj(P('runs/m1_dsa_v1/manifest.json'), dict(data=dict(n_record_files_opened=len(ents)), code={'m1a_dsa.py': sha(P('generator/m1a_dsa.py'))}))
    nontest = [g for g, s in ST.SPLIT.items() if s != 'test']
    wj(P(sa + '/report.json'), dict(tests=dict(T3=dict(n=na * len(nontest), by_split=dict(train=0.5, val=0.5, cal=0.5)))))
    L = dict(system='ieee14', repo=root, points=['runs/full_v1/points.json', f'runs/full_v1_ext_{V8}/points.json'],
             split_files=['runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json'], sa_dir=sa, sb_dir=sb,
             locks=['on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json'],
             sa_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', sb_lock='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json',
             pool_code='generator/static_core.py', pool_func='magnitude_pool', pool_sha_key='static_core_sha',
             graph_dir='runs/ieee14_graph_v1', graph_code='generator/export_graph.py', m1_dir='runs/m1_dsa_v1', m1_code='generator/m1a_dsa.py')
    return L

def run_aud(root, leak, extra=()):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = AL.main([leak, '--system', 'ieee14', '--repo-root', root] + list(extra))
    return code, json.load(open(os.path.join(leak, 'audit.json'), encoding='utf-8')), buf.getvalue()

base = sys.argv[1]
for name, dup in (('clean', False), ('dupval', True)):
    root = os.path.join(base, 'integ_' + name)
    L = build(root, dup)
    leak = os.path.join(root, 'runs', 'ieee14_leakage_v1')
    rep = LA.run_audit(L, leak, 'all')
    print('=====', name, 'exporter all_pass', rep['all_pass'], {k: c['pass_'] for k, c in rep['checks'].items()})
    c2 = rep['checks']['check2']; print('  exporter c2 thr', c2.get('threshold'), 'val', c2['splits'].get('val'), 'cal', c2['splits'].get('cal'))
    print('  exporter c5', {i['id']: i['status'] for i in rep['checks']['check5']['items']})
    code, au, out = run_aud(root, leak)
    print('  auditor exit', code, 'verdict', au['verdict'], 'failed', au['failed'])
    print('  unverified', au['unverified'])
    for c in au['checks']:
        bad = [x for x in c['comparisons'] if x['status'] in ('mismatch', 'missing_required')]
        print('   check', c['id'], c['status'], 'viol', c['violations'], 'bad', [(x['name'], x['auditor'], x['exporter'], x['status']) for x in bad][:8])
        if c['id'] == 2:
            print('    c2 cmp', [(x['name'], x['status'], x['report_path']) for x in c['comparisons']])
            print('    c2 recomputed val', c['recomputed'].get('val'), 'cal', c['recomputed'].get('cal'))
    for k in ('access_log', 'manifest', 'report_hygiene', 'sources'): print('  ', k, au[k]['status'], au[k].get('violations', au[k].get('mismatches'))[:3] if isinstance(au[k].get('violations', au[k].get('mismatches')), list) else '')
