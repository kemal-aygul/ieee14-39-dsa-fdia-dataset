# Independent write/read spy. usage: spy_run.py <producer|auditor> <system> <allowed_write_dir> <spy_json_out> -- <tool args...>
import sys, os, json, zipfile, re
REPO = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset'
tool, system, allowed, spy_out = sys.argv[1:5]; targs = sys.argv[sys.argv.index('--') + 1:]
allowed = os.path.normcase(os.path.abspath(allowed))
EV = {'write': [], 'read': [], 'other': [], 'members': []}
def _hook(ev, args):
    if ev == 'open':
        p, mode, flags = (list(args) + [None, None, None])[:3]
        if not isinstance(p, (str, bytes, os.PathLike)): return
        p = os.fspath(p); p = p.decode() if isinstance(p, bytes) else p
        w = False
        if isinstance(mode, str): w = any(ch in mode for ch in 'wax+')
        elif isinstance(flags, int): w = bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        (EV['write'] if w else EV['read']).append(os.path.abspath(p))
    elif ev in ('os.mkdir', 'os.rename', 'os.replace', 'os.remove', 'os.rmdir', 'os.truncate', 'os.chmod', 'os.utime', 'shutil.copyfile', 'shutil.rmtree', 'shutil.move', 'os.link', 'os.symlink'):
        EV['other'].append([ev, [os.fspath(a) if isinstance(a, (str, os.PathLike)) else repr(a) for a in args]])
sys.addaudithook(_hook)
_orig_open = zipfile.ZipFile.open
def _zopen(self, name, mode='r', *a, **k):
    if mode == 'r':
        EV['members'].append([os.path.abspath(str(self.filename)), name if isinstance(name, str) else name.filename])
    return _orig_open(self, name, mode, *a, **k)
zipfile.ZipFile.open = _zopen
sys.path.insert(0, os.path.join(REPO, 'generator'))
if tool == 'producer':
    import localization_labels as T
else:
    import audit_localization as T
try: rc = T.main(targs)
except SystemExit as e: rc = e.code
# --- analysis
C = json.load(open(os.path.join(REPO, 'runs', 'static_b_0411896d' if system == 'ieee14' else 'ieee39_static_b_88d748d4', 'constants.json'), encoding='utf-8'))
splits = {int(k): v for k, v in C['group_splits'].items()}
nc = os.path.normcase
bad_w = sorted({p for p in EV['write'] if not (nc(p) == allowed or nc(p).startswith(allowed + os.sep))})
bad_o = [e for e in EV['other'] if not all(nc(os.path.abspath(x)).startswith(allowed) for x in e[1] if isinstance(x, str) and (os.sep in x or '/' in x))]
SA = {'record_id', 'split', 'group_id', 'attack_family', 'c_A', 'dos', 'se_code', 'mask_true'}
SB = SA | {'feasible', 'c', 'target_buses', 'changed_buses'}
LBL = {'record_id', 'y_target', 'y_changed', 'y_channel', 'bus_label_defined'}
mem = {}
for f, m in EV['members']: mem.setdefault(f, set()).add(m[:-4] if m.endswith('.npy') else m)
viol = []; opened_groups = {}
for f, ms in mem.items():
    d = os.path.basename(os.path.dirname(f)); b = os.path.basename(f)
    mrec = re.fullmatch(r'records_g(\d+)\.npz', b); mgr = re.fullmatch(r'graph_records_s([ab])_g(\d+)\.npz', b); mlb = re.fullmatch(r'labels_loc_s([ab])_g(\d+)\.npz', b)
    if mrec:
        g = int(mrec.group(1)); st = 'a' if '_a_' in d or d.startswith('static_a') else 'b'
        allowed_k = SA if st == 'a' else SB
        opened_groups.setdefault(splits[g], set()).add(('src', st, g))
        if ms - allowed_k: viol.append([f, sorted(ms - allowed_k)])
    elif mgr:
        g = int(mgr.group(2)); opened_groups.setdefault(splits[g], set()).add(('graph', mgr.group(1), g))
        if ms - {'record_id'}: viol.append([f, sorted(ms - {'record_id'})])
    elif mlb:
        if ms - LBL: viol.append([f, sorted(ms - LBL)])
    else: viol.append([f, 'unexpected npz', sorted(ms)])
# any non-npz open of a records file not through zipfile? check all reads of records_g / graph files for group split
read_split = {}
for p in EV['read']:
    b = os.path.basename(p); m = re.fullmatch(r'(?:records|graph_records_s[ab])_g(\d+)\.npz', b)
    if m: read_split.setdefault(splits[int(m.group(1))], set()).add(b)
res = dict(tool=tool, rc=rc, n_write_events=len(EV['write']), writes_outside_allowed=bad_w, other_fs_events_outside=bad_o, n_other=len(EV['other']),
           write_targets=sorted({os.path.relpath(p, allowed) if nc(p).startswith(allowed) else p for p in EV['write']})[:12],
           key_violations=viol, members_seen=sorted({m for ms in mem.values() for m in ms}),
           opened_by_split={k: len(v) for k, v in opened_groups.items()}, raw_reads_by_split={k: len(v) for k, v in read_split.items()})
json.dump(res, open(spy_out, 'w', encoding='utf-8'), indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k != 'write_targets'}, default=str)[:3000])
