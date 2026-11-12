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

import audit_leakage as AL, contextlib
root = os.path.abspath(sys.argv[1]); leak = os.path.join(root, 'runs', 'ieee14_leakage_v1')
for f in ('audit.json', 'audit_access_log.jsonl'):
    if os.path.exists(os.path.join(leak, f)): os.remove(os.path.join(leak, f))
members.clear(); writes.clear(); reads.clear()
buf = io.StringIO()
with contextlib.redirect_stdout(buf): code = AL.main([leak, '--system', 'ieee14', '--repo-root', root, '--near-dup-rule', 'binom'])
print(buf.getvalue().splitlines()[0])
tc = {os.path.basename(os.path.dirname(p)) + '/' + os.path.basename(p): sorted(v) for p, v in members.items() if any(p.endswith('records_g%d.npz' % g) for g in (5, 9, 10, 11))}
print('test/cal npz members read by auditor:', tc)
print('writes outside leak_dir:', sorted({(p, m) for p, m in writes if not p.startswith(leak + os.sep)}))
