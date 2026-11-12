import sys, os, json, shutil
REPO = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset'
sys.path.insert(0, os.path.join(REPO, 'generator'))
import code_test_localization as ct
import localization_labels as ll
import audit_localization as al
S = sys.argv[1]
root = os.path.join(S, 'synfull_repo'); shutil.rmtree(root, ignore_errors=True)
lay, rows = ct.build_repo(root)
out = os.path.join(root, 'runs', 'ieee14_localization_v1')
rep = ll.run_labels(lay, out, 'all', log=lambda *a: None)
def walk(o, p=()):
    if isinstance(o, dict):
        for k, v in o.items(): yield from walk(v, p + (k,))
    else: yield p, o
tc = [(p, v) for p, v in walk(rep) if any(x in ('test', 'cal') for x in p)]
print('test/cal leaves:', len(tc), 'non-int:', [p for p, v in tc if not isinstance(v, int)])
print('test/cal key names:', sorted({p[-1] for p, v in tc}))
R = al.run_audit(out, 'ieee14', proj=root, synthetic=True)
print('audit pass', R['pass_'], R['failed_checks'])
A = json.load(open(os.path.join(out, 'audit.json'), encoding='utf-8'))
tcA = [(p, v) for p, v in walk(A) if any(x in ('test', 'cal') for x in p)]
print('audit test/cal leaves non-int:', [(p, v) for p, v in tcA if not isinstance(v, (int, bool))][:10])
print('audit test/cal key names:', sorted({p[-1] for p, v in tcA}))
