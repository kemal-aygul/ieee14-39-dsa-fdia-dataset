# Gate scratch: independent spy (zipfile member level + file-write level) around worker-1 leakage_audit.run_audit.
import os, sys, io, json, builtins, zipfile, shutil, collections
GEN = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/generator'
sys.path.insert(0, GEN); sys.dont_write_bytecode = True
import numpy as np
import leakage_audit as LA

members = collections.defaultdict(set)      # npz path -> members decompressed
writes, reads = [], []
_zopen = zipfile.ZipFile.open
def zopen(self, name, mode='r', *a, **k):
    members[os.path.abspath(str(self.filename))].add(name if isinstance(name, str) else name.filename)
    return _zopen(self, name, mode, *a, **k)
zipfile.ZipFile.open = zopen
_open = builtins.open
def sopen(file, mode='r', *a, **k):
    p = os.path.abspath(file) if isinstance(file, (str, bytes, os.PathLike)) else repr(file)
    (writes if any(c in mode for c in 'wax+') else reads).append((p, mode))
    return _open(file, mode, *a, **k)
builtins.open = sopen; io.open = sopen
_osopen = os.open
def sosopen(path, flags, *a, **k):
    if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC): writes.append((os.path.abspath(path), 'os.open'))
    return _osopen(path, flags, *a, **k)
os.open = sosopen
for fn in ('remove', 'unlink', 'rename', 'replace', 'rmdir'):
    orig = getattr(os, fn)
    def mk(orig, fn):
        def f(*a, **k): writes.append((os.path.abspath(a[0]), 'os.' + fn)); return orig(*a, **k)
        return f
    setattr(os, fn, mk(orig, fn))
_mk = os.makedirs
def smk(p, *a, **k): writes.append((os.path.abspath(p), 'makedirs')); return _mk(p, *a, **k)
os.makedirs = smk

mode, out = sys.argv[1], os.path.abspath(sys.argv[2])
if mode == 'real14': L = LA.default_layout('ieee14'); spec = 'train'
elif mode == 'real39': L = LA.default_layout('ieee39'); spec = 'train'
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import importlib.util
    spec_ = importlib.util.spec_from_file_location('integ', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'integ_lib.py'))
    m = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(m)
    L = m.build(sys.argv[3], False); spec = 'all'
members.clear(); writes.clear(); reads.clear()
rep = LA.run_audit(L, out, spec)
outside = sorted({(p, m_) for p, m_ in writes if not (p == out or p.startswith(out + os.sep))})
allm = collections.Counter(x for s in members.values() for x in s)
logged = {e['path'] for e in (json.loads(l) for l in _open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8'))}
repo = os.path.abspath(L['repo'])
rel = lambda p: os.path.relpath(p, repo).replace(os.sep, '/') if p.startswith(repo + os.sep) else p
unlogged = sorted({rel(p) for p, _ in reads if not p.startswith(out) and rel(p) not in logged and not p.endswith('.py') or (p.endswith('.py') and rel(p) not in logged and 'generator' in p and 'leakage_audit' not in p)})
print('all_pass', rep['all_pass'], 'npz files opened', len(members))
print('zip members ever decompressed:', dict(allm))
print('writes outside --out:', outside)
print('reads not in access_log (non-out):', unlogged[:30], len(unlogged))
if mode == 'synth':
    spl = {}
    for e in (json.loads(l) for l in _open(os.path.join(out, 'access_log.jsonl'), encoding='utf-8')):
        if e['path'].endswith('.npz'): spl.setdefault(e['split'], set()).add(e['role'])
    print('npz roles by split:', {k: sorted(v) for k, v in spl.items()})
    tc = [p for p in members if any(('records_g%d.npz' % g) in p.replace(os.sep, '/') for g in (5, 9, 10, 11))]
    print('test/cal npz members:', {os.path.basename(os.path.dirname(p)) + '/' + os.path.basename(p): sorted(members[p]) for p in tc})
