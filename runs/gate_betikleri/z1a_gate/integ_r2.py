# Gate round 2: synthetic full-run (all groups) exporter -> auditor, plus full-run-only mutation probes.
import os, sys, json, shutil, hashlib, io, contextlib, importlib.util
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('integ', os.path.join(D, 'integ_lib.py')); IL = importlib.util.module_from_spec(spec); spec.loader.exec_module(IL)
LA, AL = IL.LA, IL.AL
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def aud(root, leak, rule=True):
    buf = io.StringIO()
    args = [leak, '--system', 'ieee14', '--repo-root', root] + (['--near-dup-rule', 'binom'] if rule else [])
    with contextlib.redirect_stdout(buf): code = AL.main(args)
    a = jl(os.path.join(leak, 'audit.json'))
    bad = [(c['id'], x['name'], x['auditor'], x['exporter']) for c in a['checks'] for x in c['comparisons'] if x['status'] in ('mismatch', 'missing_required')]
    viol = [(c['id'], v['what'][:70]) for c in a['checks'] for v in c['violations']]
    return code, a['verdict'], a['failed'], a['unverified'], bad[:4], viol[:3], a
base = sys.argv[1]
roots = {}
for name, dup in (('clean', False), ('dupval', True)):
    root = os.path.join(base, 'integ_' + name); L = IL.build(root, dup); roots[name] = root
    leak = os.path.join(root, 'runs', 'ieee14_leakage_v1')
    rep = LA.run_audit(L, leak, 'all')
    c2 = rep['checks']['check2']
    print('=====', name, 'exporter all_pass', rep['all_pass'], {k: v['pass_'] for k, v in rep['checks'].items()}, '| val', {k: c2['splits']['val'][k] for k in ('n', 'k', 'n_below', 'p_value', 'pass_')})
    tpg = rep['checks']['check3']['descriptive']['points_per_group_by_group_split']['test']; print('  test points_per_group keys:', sorted(tpg))
    m = jl(os.path.join(leak, 'manifest.json')); print('  manifest files map:', sorted(m['files']), 'binds:', all(sha(os.path.join(leak, f)) == s for f, s in m['files'].items()))
    code, v, f, u, bad, viol, a = aud(root, leak, True)
    print('  auditor (binom) exit', code, 'verdict', v, 'failed', f, 'unverified', u, 'bad', bad, 'viol', viol)
    print('  manifest audit:', a['manifest']['status'], 'unlisted', a['manifest']['unlisted'], 'notes', a['manifest']['notes'])
    print('  decision_rule:', next(c for c in a['checks'] if c['id'] == 2)['recomputed']['decision_rule'])
    if name == 'dupval':
        d2 = os.path.join(root, 'runs', 'noflag'); shutil.copytree(leak, d2, ignore=shutil.ignore_patterns('audit*'))
        code, v, f, u, bad, viol, a = aud(root, d2, False)
        print('  auditor WITHOUT --near-dup-rule on dupval: exit', code, 'verdict', v, 'failed', f)
# full-run-only mutation probes on a copy of the clean output
root = roots['clean']; src = os.path.join(root, 'runs', 'ieee14_leakage_v1')
def resync(d):
    m = jl(os.path.join(d, 'manifest.json')); m['files'] = {f: sha(os.path.join(d, f)) for f in ('access_log.jsonl', 'report.json')}
    json.dump(m, open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), indent=1, sort_keys=True)
def edit(fn, sync=True):
    def f(d):
        p = os.path.join(d, 'report.json'); r = jl(p); fn(r['checks']); json.dump(r, open(p, 'w', encoding='utf-8'), indent=1, sort_keys=True, ensure_ascii=False)
        if sync: resync(d)
    return f
sv = lambda c, s: c['check2']['splits'][s]
probes = [
    ('val n_below +1 only (k unchanged)', edit(lambda c: sv(c, 'val').__setitem__('n_below', sv(c, 'val')['n_below'] + 1))),
    ('val k +1 only (n_below unchanged)', edit(lambda c: sv(c, 'val').__setitem__('k', sv(c, 'val')['k'] + 1))),
    ('cal p_value *0.5', edit(lambda c: sv(c, 'cal').__setitem__('p_value', sv(c, 'cal')['p_value'] * 0.5))),
    ('val pass_ True->False', edit(lambda c: sv(c, 'val').__setitem__('pass_', False))),
    ('check2 pass_ True->False', edit(lambda c: c['check2'].__setitem__('pass_', False))),
    ('val n_groups_with_any_below 0->1 (info only per [K])', edit(lambda c: sv(c, 'val').__setitem__('n_groups_with_any_below', 1))),
    ('anchors_skipped_label_ne_authority add test:1', edit(lambda c: c['check2'].__setitem__('anchors_skipped_label_ne_authority', {'test': 1}))),
    ('test n_anchors_counted -1', edit(lambda c: c['check2']['test'].__setitem__('n_anchors_counted', c['check2']['test']['n_anchors_counted'] - 1))),
    ('test points_per_group total -1', edit(lambda c: c['check3']['descriptive']['points_per_group_by_group_split']['test'].__setitem__('total', c['check3']['descriptive']['points_per_group_by_group_split']['test']['total'] - 1))),
    ('test min/max re-added (ints)', edit(lambda c: c['check3']['descriptive']['points_per_group_by_group_split']['test'].update(min=12, max=12))),
    ('c5 5.4 n -1', edit(lambda c: next(i for i in c['check5']['items'] if i['id'] == '5.4')['detail'].__setitem__('n', 1))),
    ('c5 5.1d status partial->verified', edit(lambda c: next(i for i in c['check5']['items'] if i['id'] == '5.1d').__setitem__('status', 'verified'))),
    ('report.json tampered after manifest (val k+1, no resync)', edit(lambda c: sv(c, 'val').__setitem__('k', sv(c, 'val')['k'] + 1), sync=False)),
]
for i, (lab, fn) in enumerate(probes):
    d = os.path.join(root, 'runs', f'probe{i:02d}'); shutil.copytree(src, d, ignore=shutil.ignore_patterns('audit*')); fn(d)
    code, v, f, u, bad, viol, a = aud(root, d, True)
    print(f'[P{i:02d}] {lab}: exit {code} verdict {v} failed {f} unverified {u[:2]} bad {bad[:2]} manifest {a["manifest"]["status"]} {a["manifest"]["mismatches"][:1] and a["manifest"]["mismatches"][0].get("path")}')
