# Gate scratch: simulate the two integration fixes on the synthetic full-run outputs and re-run the auditor (no --groups).
import os, sys, json, hashlib, io, contextlib
sys.path.insert(0, r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/generator'); sys.dont_write_bytecode = True
import audit_leakage as AL
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
base = sys.argv[1]
for name in ('clean', 'dupval'):
    root = os.path.join(base, 'integ_' + name); leak = os.path.join(root, 'runs', 'ieee14_leakage_v1')
    for f in ('audit.json', 'audit_access_log.jsonl'):
        if os.path.exists(os.path.join(leak, f)): os.remove(os.path.join(leak, f))
    rp = os.path.join(leak, 'report.json'); r = json.load(open(rp, encoding='utf-8'))
    for s in ('val', 'cal'): r['checks']['check2']['splits'][s]['n_below'] = r['checks']['check2']['splits'][s]['k']
    t = r['checks']['check3']['descriptive']['points_per_group_by_group_split']['test']; t.pop('min'); t.pop('max')
    json.dump(r, open(rp, 'w', encoding='utf-8'), indent=1, sort_keys=True, ensure_ascii=False)
    mp = os.path.join(leak, 'manifest.json'); m = json.load(open(mp, encoding='utf-8')); m['files']['report.json'] = sha(rp)
    json.dump(m, open(mp, 'w', encoding='utf-8'), indent=1, sort_keys=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = AL.main([leak, '--system', 'ieee14', '--repo-root', root])
    au = json.load(open(os.path.join(leak, 'audit.json'), encoding='utf-8'))
    c2 = next(c for c in au['checks'] if c['id'] == 2)
    print(name, 'exit', code, 'verdict', au['verdict'], 'failed', au['failed'], 'unverified', au['unverified'], '| exporter check2 pass_', r['checks']['check2']['pass_'], 'all_pass', r['all_pass'])
    print('   c2 val/cal cmp:', [(x['name'], x['status']) for x in c2['comparisons'] if x['name'].startswith(('val', 'cal'))])
    print('   c2 notes:', [n[:120] for n in c2['notes']])
