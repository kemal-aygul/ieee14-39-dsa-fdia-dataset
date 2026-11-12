# Read-only integrity check (gate reviewer). Writes nothing; prints to stdout only.
import hashlib, json, os, sys
sys.stdout.reconfigure(encoding='utf-8')
C = r'C:\ieee39\ieee14-39-dsa-fdia-dataset'
E = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset'
OLD, NEW = 'ieee39_static_a_1e2ab319', 'ieee39_static_a_88d748d4'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def tree(d):
    out = {}; subdirs = []
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isdir(p): subdirs.append(n)
        else: out[n] = sha(p)
    return out, subdirs
ann = json.load(open(os.path.join(E, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Sa39.json'), encoding='utf-8'))
pin = ann['static_a_files']
print('old annex sha', sha(os.path.join(E, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Sa39.json')), 'run_dir', ann['run_dir'], 'n pinned', len(pin))
for root in (C, E):
    t, sd = tree(os.path.join(root, 'runs', OLD))
    bad = [k for k in pin if t.get(k) != pin[k]]; extra = sorted(set(t) - set(pin))
    print(f'OLD {root}: files {len(t)} subdirs {sd} mismatched_or_missing {bad} extra {extra}')
tc, sdc = tree(os.path.join(C, 'runs', NEW)); te, sde = tree(os.path.join(E, 'runs', NEW))
print(f'NEW C: files {len(tc)} subdirs {sdc}; E: files {len(te)} subdirs {sde}')
print('NEW C==E same names', set(tc) == set(te), 'differing', sorted(k for k in set(tc) | set(te) if tc.get(k) != te.get(k)))
for k in ('report.json', 'audit.json', 'manifest.json', 'features_primary.npz', 'access_log.jsonl', 'run_log.jsonl', 'records_index.jsonl', 'constants.json', 'env_pip_freeze.txt', 't13b_repro.jsonl', 't13b_repro_records.npz'):
    print('NEW', k, tc.get(k))
for k in ('report.json', 'audit.json', 'manifest.json', 'features_primary.npz'):
    print('OLD', k, pin.get(k))
# manifest files dict vs disk (new)
m = json.load(open(os.path.join(C, 'runs', NEW, 'manifest.json'), encoding='utf-8'))
mf = m['files']; badm = [k for k, v in mf.items() if tc.get(k) != v['sha256']]
print('manifest.files n', len(mf), 'sha mismatches vs disk', badm, 'n_records sum', sum(v['n'] for v in mf.values()))
# pip freeze: file vs manifest (LF-normalised)
raw = open(os.path.join(C, 'runs', NEW, 'env_pip_freeze.txt'), 'rb').read()
print('pip freeze file sha', hashlib.sha256(raw).hexdigest(), 'LF-normalised sha', hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest(), 'manifest', m['pip_freeze_sha256'])
