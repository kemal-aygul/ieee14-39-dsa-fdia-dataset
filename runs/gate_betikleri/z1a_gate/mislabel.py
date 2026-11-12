# Gate scratch: a TEST-group anchor row whose points.json split label says 'val' -> does worker 1 keep its (alpha, lj, pv) and use it in check 2?
import os, sys, json, importlib.util
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('integ', os.path.join(D, 'integ_lib.py')); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import leakage_audit as LA, selftest_audit_leakage as ST
root = sys.argv[1]; L = m.build(root, False)
pp = os.path.join(root, 'runs', f'full_v1_ext_{ST.V8}', 'points.json'); d = json.load(open(pp))
tg = [g for g, s in ST.SPLIT.items() if s == 'test'][0]
row = next(p for p in d['points'] if p['group_id'] == tg and p['event_type'] == 'none'); row['split'] = 'val'
json.dump(d, open(pp, 'w'))
out = os.path.join(root, '_out_w1')
seen = []
orig = LA.check2
def spy(D_):
    seen.extend((p['op_id'], p['split'], 'pv' in p) for p in D_.points if p['group_id'] == tg and p.get('event_type') == 'none')
    return orig(D_)
LA.check2 = spy
rep = LA.run_audit(L, out, 'all')
print('test group', tg, 'anchor rows seen by check2 (op_id, row split label, vector retained):', seen)
print('check2 val n =', rep['checks']['check2']['splits']['val']['n'], '(clean val anchors = 8); check3 pass_', rep['checks']['check3']['pass_'])
