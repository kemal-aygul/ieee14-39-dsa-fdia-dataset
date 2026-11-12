# Read-only integrity check for B4 gate (S-b39 88d748d4). Writes nothing; stdout only.
import hashlib, json, os, sys
sys.stdout.reconfigure(encoding='utf-8')
C = r'C:\ieee39\ieee14-39-dsa-fdia-dataset'
E = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def tree(d):
    out = {}; sub = []
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isdir(p): sub.append(n)
        else: out[n] = sha(p)
    return out, sub
# 1) S-b39 production C: vs E:
SB = 'ieee39_static_b_88d748d4'
tc, sc_ = tree(os.path.join(C, 'runs', SB)); te, se_ = tree(os.path.join(E, 'runs', SB))
print('SB C files', len(tc), 'subdirs', sc_, '| E files', len(te), 'subdirs', se_)
print('SB C==E names', set(tc) == set(te), 'differing', sorted(k for k in set(tc) | set(te) if tc.get(k) != te.get(k)))
for k in ('report.json', 'audit.json', 'manifest.json', 'features_primary.npz', 'access_log.jsonl', 'run_log.jsonl', 'records_index.jsonl', 'constants.json', 'env_pip_freeze.txt', 't13b_repro.jsonl', 't13b_repro_records.npz', 'attack_log.jsonl'):
    print('SB', k, tc.get(k))
m = json.load(open(os.path.join(C, 'runs', SB, 'manifest.json'), encoding='utf-8'))
mf = m['files']; badm = [k for k, v in mf.items() if tc.get(k) != v['sha256']]
print('SB manifest.files n', len(mf), 'mismatch vs disk', badm, 'n sum', sum(v['n'] for v in mf.values()))
idx = [json.loads(l) for l in open(os.path.join(C, 'runs', SB, 'records_index.jsonl'), encoding='utf-8')]
badi = [r['file'] for r in idx if tc.get(r['file']) != r['sha256']]
print('SB records_index n', len(idx), 'mismatch vs disk', badi)
expected = {f'records_g{g}.npz' for g in range(120)} | {f'attack_log_g{g}.jsonl' for g in range(120)} | {'access_log.jsonl','attack_log.jsonl','audit.json','constants.json','env_pip_freeze.txt','features_primary.npz','manifest.json','records_index.jsonl','report.json','run_log.jsonl','t13b_repro.jsonl','t13b_repro_records.npz'}
print('SB unexpected files', sorted(set(tc) - expected), 'missing', sorted(expected - set(tc)), 'stop.json present', 'stop.json' in tc)
raw = open(os.path.join(C, 'runs', SB, 'env_pip_freeze.txt'), 'rb').read()
print('pip freeze file', hashlib.sha256(raw).hexdigest()[:16], 'LF', hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()[:16], 'manifest', m['pip_freeze_sha256'][:16])
# 2) Sa39 production vs new Sa39 lock annex (both drives)
SA = 'ieee39_static_a_88d748d4'
for root in (C, E):
    ap = os.path.join(root, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json')
    ann = json.load(open(ap, encoding='utf-8')); pin = ann['static_a_files']
    t, sd = tree(os.path.join(root, 'runs', SA))
    bad = [k for k in pin if t.get(k) != pin[k]]; extra = sorted(set(t) - set(pin))
    print(f'SA {root[:2]} annex {sha(ap)[:16]} run_dir {ann.get("run_dir")} pinned {len(pin)} files {len(t)} mismatch {bad} extra {extra} subdirs {sd}')
    print('   manifest/report/audit pinned', pin.get('manifest.json','')[:12], pin.get('report.json','')[:12], pin.get('audit.json','')[:12])
# 3) old Sa39 (1e2ab319) vs old annex
for root in (C, E):
    ap = os.path.join(root, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Sa39.json')
    if not os.path.exists(ap): print('OLD annex missing on', root[:2]); continue
    ann = json.load(open(ap, encoding='utf-8')); pin = ann['static_a_files']
    t, sd = tree(os.path.join(root, 'runs', 'ieee39_static_a_1e2ab319'))
    bad = [k for k in pin if t.get(k) != pin[k]]; extra = sorted(set(t) - set(pin))
    print(f'OLD SA {root[:2]} annex {sha(ap)[:16]} pinned {len(pin)} files {len(t)} mismatch {bad} extra {extra}')
# 4) other old/related runs: report/audit/manifest/features SHAs, C vs E
for run in ('ieee39_static_b_smoke_88d748d4', 'ieee39_static_b_smoke_1e2ab319', 'ieee39_static_a_smoke_88d748d4', 'ieee39_static_a_smoke_1e2ab319', 'ieee39_static_codetest_88d748d4', 'ieee39_static_codetest_1e2ab319', 'ieee39_static_codetest_1e2ab319_preC4'):
    a, _ = tree(os.path.join(C, 'runs', run)); b, _ = tree(os.path.join(E, 'runs', run))
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    print(run, 'C', len(a), 'E', len(b), 'diff', diff[:6], '| report', a.get('report.json', '')[:12], 'audit', a.get('audit.json', '')[:12], 'manifest', a.get('manifest.json', '')[:12], 'fp', a.get('features_primary.npz', '')[:12])
