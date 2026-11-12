# Z1-a leakage audit: INDEPENDENT auditor (plan_taslak/ZENGINLESTIRME_PLANI_Z1.md v0.2.1, section 0, Z1-a checks 1-5, A-Z1, A-Z6; AGENTS rule 5).
# Imports nothing from generator/ (not the exporter, not gen_core*); numpy + stdlib only. Built from the plan and the source data, NOT from the exporter's code.
#   python audit_leakage.py <leak_dir> --system {ieee14,ieee39} [--repo-root DIR] [--groups 0,3,5-7]
#          [--points-dir D ...] [--split-file F ...] [--constants F] [--sa-dir D] [--sb-dir D] [--ddof {0,1}] [--no-source-sha]
# Independently recomputes the five Z1-a checks from sources and compares them with <leak_dir>/report.json (format-flexible; see FORMAT NOTES in audit.json).
# Also audits the exporter's access_log.jsonl (test/cal roles), manifest.json SHAs and report hygiene (test: counts / pass-fail / null only).
# Writes ONLY <leak_dir>/audit.json and <leak_dir>/audit_access_log.jsonl. Exit code 0 on PASS (or PASS_PARTIAL with --groups), 1 otherwise.
# Test hygiene (AGENTS rule 1, plan A-Z6): test rows contribute ONLY identifiers/counts. No test (alpha, lj, pv) vector is retained, no test distance is computed.
# Cal: only generation inputs (alpha, lj, pv) are read for near-duplicate stats; npz record files are opened with an id-key allow-list (never measurement arrays).
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import sys, re, json, glob, math, time, hashlib, argparse, ast
from fractions import Fraction
import numpy as np

VERSION = 'audit_leakage 1.0'
ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
HEX64 = re.compile(r'^[0-9a-f]{64}$')
SPLITS = ('train', 'val', 'cal', 'test')
RESTRICTED = ('test', 'cal', 'mixed')                 # mixed-split files are treated as restricted (conservative)
TEST_ROLES_OK = ('count', 'structural-check')
REL_TOL = 1e-12
# npz keys the auditor may ever load (identifiers / group-level labels). Anything else (z, x_hat, c, a, mask_*, ...) raises.
ALLOWED_NPZ_KEYS = {'record_id', 'op_id', 'group_id', 'split', 'seed_key', 'topology_id', 'attack_family', 'parent_record_id'}
# report keys that must never appear (derived state / measurement fields, plan Z1-a)
FORBIDDEN_REPORT_KEYS = {'th', 'V', 'pg', 'qg', 'slack_p', 'slack_q', 'h_true', 'z', 'x_hat', 'z_clean', 'x_true', 'r_N', 'mask_true', 'c', 'a'}
GEN_INPUT_BASENAMES = re.compile(r'^(points\.json|split_assignment.*\.json|constants\.json)$')
MISSING = object()


def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


_SHA = {}
def sha_file(p):
    p = os.path.abspath(p)
    if p not in _SHA:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for blk in iter(lambda: f.read(1 << 20), b''): h.update(blk)
        _SHA[p] = h.hexdigest()
    return _SHA[p]


def nk(s): return re.sub(r'[^a-z0-9]+', '_', str(s).lower()).strip('_')


class AccessLog:
    """Auditor's own access log. Restricted splits (test, cal, mixed-split files) may only be opened with count/structural-check; the single exception is
    role 'stat' on CAL generation inputs (points.json / split_assignment / constants: alpha, lj, pv only)."""
    def __init__(self, session, root, no_sha=False): self.buf = []; self.session = session; self.root = root; self.no_sha = no_sha
    def rel(self, p):
        p = os.path.abspath(p)
        try: r = os.path.relpath(p, self.root)
        except ValueError: r = p                                   # different drive
        return (p if r.startswith('..') or os.path.isabs(r) else r).replace(os.sep, '/')
    def log(self, path, role, split='mixed', fields=None, sha=True):
        if split in RESTRICTED:
            ok = role in TEST_ROLES_OK or (role == 'stat' and split == 'cal' and GEN_INPUT_BASENAMES.match(os.path.basename(path)))
            if not ok: raise RuntimeError(f'{split} file may not be opened with role {role}: {path}')
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), session=self.session, tool=VERSION, path=self.rel(path), role=role, split=split)
        if sha and not (self.no_sha and path.endswith('.npz')): e['sha256'] = sha_file(path)
        if fields: e['fields'] = sorted(fields)
        self.buf.append(e); return e.get('sha256')


def load_npz_keys(path, keys):
    bad = set(keys) - ALLOWED_NPZ_KEYS
    if bad: raise RuntimeError(f'npz key(s) not in allow-list: {sorted(bad)}')
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in keys if k in z.files}


# =========================================================== discovery
def discover(system, root, a):
    R = lambda *p: os.path.join(root, *p)
    ext_re = re.compile(r'^full_v1_ext_[0-9a-f]{8}$') if system == 'ieee14' else re.compile(r'^ieee39_full_v1_ext_[0-9a-f]{8}$')
    main = R('runs', 'full_v1' if system == 'ieee14' else 'ieee39_full_v1')
    pts = a.points_dir or [main] + sorted(R('runs', d) for d in os.listdir(R('runs')) if ext_re.match(d))
    sfs = a.split_file or ([R('runs', 'full_v1', 'split_assignment.json'), R('on_kayit', 'split_assignment_ext.json')] if system == 'ieee14'
                           else [R('on_kayit', 'split_assignment_ieee39.json'), R('on_kayit', 'split_assignment_ieee39_ext.json')])
    def from_lock(x):
        cands = sorted(glob.glob(R('on_kayit', f'analiz_kumesi_kilidi_{system}_ek_S{x}*.json')))
        for lk in reversed(cands):
            rd = jload(lk).get('run_dir')
            if rd and os.path.isdir(R(*rd.split('/'))) and os.path.exists(R(*rd.split('/'), 'records_index.jsonl')): return R(*rd.split('/')), lk
        return None, None
    sa, lka = (a.sa_dir, None) if a.sa_dir else from_lock('a'); sb, lkb = (a.sb_dir, None) if a.sb_dir else from_lock('b')
    const = a.constants or (os.path.join(sa, 'constants.json') if sa else None)
    return dict(points=[os.path.abspath(p) for p in pts], split_files=[os.path.abspath(p) for p in sfs], sa=sa and os.path.abspath(sa), sb=sb and os.path.abspath(sb),
                constants=const and os.path.abspath(const), locks=[x for x in (lka, lkb) if x])


def parse_groups(s, G=None):
    """'0,3,5-7' and/or split names ('train', 'val', 'cal', 'test') -> set of group ids (split names resolved with the split-file authority G)."""
    if not s: return None
    out = set()
    for part in s.split(','):
        part = part.strip()
        if part in SPLITS: out.update(g for g, v in (G or {}).items() if v['split'] == part)
        elif '-' in part: lo, hi = part.split('-'); out.update(range(int(lo), int(hi) + 1))
        elif part: out.add(int(part))
    return out


# =========================================================== sources
def load_group_tables(srcs, AL, sources_notes):
    """gid -> dict(split, band, alpha, lj (None for test)). Test rows keep only split/band (group-level design labels)."""
    G = {}; dup_ids = 0; multi = 0; per_file = []
    for p in srcs['split_files']:
        rows = jload(p); per_file.append(p)
        for r in rows:
            g = int(r['group_id']); s = r['split']
            ent = dict(split=s, band=int(r['band']), alpha=None, lj=None)
            if s != 'test': ent['alpha'] = float(r['alpha']); ent['lj'] = [float(x) for x in r['lj']]
            if g in G:
                dup_ids += 1
                if G[g]['split'] != s: multi += 1
            else: G[g] = ent
        for s in SPLITS: AL.log(p, 'stat' if s != 'test' else 'count', s, fields=['group_id', 'band', 'split'] + (['alpha', 'lj'] if s != 'test' else []))
    return G, dup_ids, multi


def load_points(srcs, G, AL):
    """Returns list of retained rows. Non-test anchors keep (alpha-free) pv + lj/alpha for consistency; test rows keep identifiers only."""
    rows = []
    KEEP = {'op_id', 'group_id', 'dispatch_id', 'event_type', 'parent_id', 'split', 'band'}; VEC = {'alpha', 'lj', 'pv'}
    def hook(d):                                              # applied to every parsed JSON object: point dicts are cut to the allow-list at parse time
        if 'op_id' in d and 'group_id' in d:                  # derived state (th, V, pg, qg, slack_*, h_true, ...) is never retained
            sp_ = G.get(int(d['group_id']), {}).get('split')  # vectors are dropped unless the AUTHORITY split (split file) is train/val/cal; row label is not trusted
            keep = KEEP | (VEC if sp_ in ('train', 'val', 'cal') else set())
            return {k: d[k] for k in keep if k in d}
        return d
    for p in srcs['points']:
        pp = os.path.join(p, 'points.json')
        with open(pp, encoding='utf-8') as f: d = json.load(f, object_hook=hook)['points']
        for q in d:
            g = int(q['group_id']); sp = G.get(g, {}).get('split')
            r = dict(op_id=q['op_id'], group_id=g, dispatch_id=q.get('dispatch_id'), event_type=q.get('event_type'), parent_id=q.get('parent_id'),
                     split_label=q.get('split'), band_label=q.get('band'), file=pp)
            if sp in ('train', 'val', 'cal') and q.get('event_type') == 'none':
                r['pv'] = [float(x) for x in q['pv']]; r['alpha'] = float(q['alpha']); r['lj'] = [float(x) for x in q['lj']]
            rows.append(r)
        fl_ok = ['op_id', 'group_id', 'dispatch_id', 'event_type', 'parent_id', 'split', 'band']
        for s in SPLITS: AL.log(pp, 'stat' if s != 'test' else 'count', s, fields=fl_ok + (['alpha', 'lj', 'pv'] if s != 'test' else []))
    return rows


def load_constants(srcs, AL):
    c = jload(srcs['constants']); AL.log(srcs['constants'], 'count', 'mixed', fields=['group_splits', 'group_band', 'n_points', 'n_groups', 'points_per_group'])
    return dict(group_splits={int(k): v for k, v in c['group_splits'].items()}, group_band={int(k): int(v) for k, v in c['group_band'].items()},
                n_points=c.get('n_points'), n_groups=c.get('n_groups'), points_per_group=c.get('points_per_group'))


def parse_rid(rid):
    """b:g0_d0:0:C1 -> ('b', 'g0_d0', 0 as '0', 'C1'); a:g0_d0:0 -> ('a','g0_d0','0',None)."""
    parts = rid.split(':')
    return parts[0], parts[1], parts[2], (parts[3] if len(parts) > 3 else None)


def gid_of_op(op):
    m = re.match(r'g(\d+)_', op); return int(m.group(1)) if m else None


def load_records(srcs, G, AL, groups_filter):
    """Reads id-only npz keys for S-a and S-b (index files give file/group/split/sha). attack_log.jsonl gives S-b record_id/family only."""
    out = dict(a=[], b=[], index={'a': [], 'b': []}, sha_mismatch=0, missing_files=0, log_rows=[], log_dups=0, log_total=0, log_gids_all={})
    for stage, d in (('a', srcs['sa']), ('b', srcs['sb'])):
        ip = os.path.join(d, 'records_index.jsonl'); AL.log(ip, 'count', 'mixed')
        with open(ip, encoding='utf-8') as f: idx = [json.loads(l) for l in f if l.strip()]
        out['index'][stage] = idx
        for row in idx:
            g = int(row['group_id'])
            if groups_filter is not None and g not in groups_filter: continue
            fp = os.path.join(d, row['file'])
            if not os.path.exists(fp): out['missing_files'] += 1; continue
            sp = G.get(g, {}).get('split', 'mixed')
            sha = AL.log(fp, 'count', sp if sp in SPLITS else 'mixed', fields=sorted(ALLOWED_NPZ_KEYS), sha=not AL.no_sha)
            if sha is not None and row.get('sha256') and sha != row['sha256']: out['sha_mismatch'] += 1
            keys = ['record_id', 'op_id', 'group_id', 'split', 'seed_key', 'topology_id', 'attack_family'] + (['parent_record_id'] if stage == 'b' else [])
            z = load_npz_keys(fp, keys); n = len(z['record_id'])
            for i in range(n):
                out[stage].append(dict(rid=str(z['record_id'][i]), op=str(z['op_id'][i]), fgroup=g, ngroup=int(z['group_id'][i]), nsplit=str(z['split'][i]),
                                       idx_split=row.get('split'), seed=str(z['seed_key'][i]), topo=str(z['topology_id'][i]),
                                       parent=(str(z['parent_record_id'][i]) if stage == 'b' else None)))
    lp = os.path.join(srcs['sb'], 'attack_log.jsonl'); AL.log(lp, 'count', 'mixed', fields=['record_id', 'family'])
    seen = set()
    with open(lp, encoding='utf-8') as f:
        for l in f:
            if not l.strip(): continue
            r = json.loads(l); rid = r['record_id']; gg = gid_of_op(parse_rid(rid)[1])
            out['log_total'] += 1; out['log_gids_all'][gg] = out['log_gids_all'].get(gg, 0) + 1
            if groups_filter is not None and gg not in groups_filter: continue
            if rid in seen: out['log_dups'] += 1
            seen.add(rid); out['log_rows'].append((rid, r.get('family')))
    return out


# =========================================================== recomputation
def exact_binom_sf(k, n, p):
    """P(X >= k), X ~ Binomial(n, p), p a Fraction; exact rational arithmetic then correctly rounded float."""
    if k <= 0: return 1.0
    q = 1 - p; tot = Fraction(0)
    for i in range(k, n + 1): tot += math.comb(n, i) * p ** i * q ** (n - i)
    return float(tot)


PCT_METHODS = ('linear', 'lower', 'higher', 'nearest', 'midpoint')


def nn_dist(Xq, Xr, gq=None, gr=None):
    """Euclidean nearest-neighbour distance of each query row to reference rows, excluding same-group pairs when group arrays are given."""
    out = np.empty(len(Xq))
    for i in range(len(Xq)):
        d = np.sqrt(((Xr - Xq[i]) ** 2).sum(axis=1))
        if gq is not None: d = np.where(gr == gq[i], np.inf, d)
        out[i] = d.min() if np.isfinite(d.min()) else np.nan
    return out


def near_dup(points, G, ddof, p0, pct=1.0):
    """Anchor (event_type none) vectors (alpha, lj..., pv...) with group-level alpha/lj from the split file. Standardised from TRAIN only. Test never touched."""
    A = {s: [] for s in ('train', 'val', 'cal')}; gids = {s: [] for s in A}; test_anchor_n = 0
    for r in points:
        if r['event_type'] != 'none': continue
        sp = G[r['group_id']]['split']
        if sp == 'test': test_anchor_n += 1; continue
        g = G[r['group_id']]
        A[sp].append(np.r_[g['alpha'], g['lj'], r['pv']]); gids[sp].append(r['group_id'])
    X = {s: np.array(v) for s, v in A.items()}; gi = {s: np.array(v) for s, v in gids.items()}
    if len(X['train']) == 0: raise SystemExit('near-duplicate check needs train anchors; train groups not selected')
    for s_ in ('val', 'cal'):
        if len(X[s_]) == 0: X[s_] = np.zeros((0, X['train'].shape[1])); gi[s_] = np.zeros(0, int)
    res = dict(ddof=ddof, p0=p0, test_anchor_count=test_anchor_n, n_train_anchors=len(X['train']), dim=int(X['train'].shape[1]))
    def one(ddof_):
        mu = X['train'].mean(axis=0); sd = X['train'].std(axis=0, ddof=ddof_); zero = int((sd == 0).sum()); sd = np.where(sd == 0, 1.0, sd)
        Z = {s: (X[s] - mu) / sd for s in X}
        nn_tr = nn_dist(Z['train'], Z['train'], gi['train'], gi['train']); nn_tr = nn_tr[np.isfinite(nn_tr)]
        return mu, sd, zero, Z, nn_tr
    mu, sd, zero, Z, nn_tr = one(ddof)
    res.update(mean=mu.tolist(), std=sd.tolist(), zero_std_components=zero, n_train_nn=int(len(nn_tr)))
    thr = float(np.percentile(nn_tr, pct)); res['threshold'] = thr; res['percentile'] = pct; res['percentile_method'] = 'linear'
    res['train'] = dict(n=len(Z['train']), n_nn=int(len(nn_tr)), n_below=int((nn_tr < thr).sum()), fraction_below=float((nn_tr < thr).mean()))
    for s in ('val', 'cal'):
        if len(Z[s]) == 0: res[s] = dict(n=0, n_below=0, fraction_below=None, p_value=None, n_exact_duplicates=0, min_distance=None); continue
        d = nn_dist(Z[s], Z['train'], gi[s], gi['train'])    # same-group pairs excluded (val/cal groups are disjoint from train anyway; verified in check 3)
        k = int((d < thr).sum()); n = int(len(d))
        res[s] = dict(n=n, n_below=k, fraction_below=(k / n if n else None), p_value=exact_binom_sf(k, n, Fraction(p0).limit_denominator(10 ** 9) if p0 != 0.01 else Fraction(1, 100)),
                      n_exact_duplicates=int((d == 0).sum()), min_distance=float(d.min()) if n else None)
    res['test'] = None
    alt = {}
    for dd in (0, 1):
        mu2, sd2, z2, Z2, nn2 = one(dd)
        for m in PCT_METHODS:
            t2 = float(np.percentile(nn2, pct, method=m))
            alt[f'ddof{dd}_{m}'] = dict(threshold=t2, val_n_below=(int((nn_dist(Z2['val'], Z2['train']) < t2).sum()) if len(Z2['val']) else None),
                                        cal_n_below=(int((nn_dist(Z2['cal'], Z2['train']) < t2).sum()) if len(Z2['cal']) else None))
    res['alt_conventions'] = alt
    return res


# =========================================================== report lookup (format-flexible)
def bfs_find(obj, aliases, maxdepth=4, pred=None):
    """first (BFS) key matching an alias whose value satisfies pred (default: any)."""
    al = {nk(a) for a in aliases}; q = [((), obj)]
    for _ in range(maxdepth + 1):
        nxt = []
        for path, o in q:
            if isinstance(o, dict):
                for k, v in o.items():
                    if nk(k) in al and (pred is None or pred(v)): return path + (k,), v
                for k, v in o.items():
                    if isinstance(v, (dict, list)): nxt.append((path + (k,), v))
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    if isinstance(v, dict):
                        for fld in ('name', 'check', 'id', 'check_id', 'key', 'split'):
                            if fld in v and nk(v[fld]) in al: return path + (i,), v
                        nxt.append((path + (i,), v))
        q = nxt
    return None, MISSING


def scalar(v):
    if isinstance(v, dict):
        for k in ('value', 'count', 'n', 'val'):
            if k in v: return scalar(v[k])
        return MISSING
    if isinstance(v, list) and len(v) == 1: return scalar(v[0])
    return v


SPLIT_AL = {'train': ['train', 'training', 'train_in_sample', 'in_sample'], 'val': ['val', 'validation', 'valid'], 'cal': ['cal', 'calibration', 'calib'], 'test': ['test']}
CHECK_AL = {1: ['identity', 'identity_provenance', 'identity_and_provenance', 'check1', 'check_1', 'c1', '1', 'denetim1', 'kimlik', 'kimlik_ve_koken'],
            2: ['near_duplicate', 'near_duplicates', 'near_dup', 'neardup', 'nearduplicate', 'check2', 'check_2', 'c2', '2', 'denetim2', 'yakin_kopya'],
            3: ['group_integrity', 'groups', 'group', 'check3', 'check_3', 'c3', '3', 'denetim3', 'grup_butunlugu'],
            4: ['sb_vs_parent', 's_b_vs_parent', 'sb_parent', 'derivative_parent', 'derivative_vs_parent', 'parent_split', 'check4', 'check_4', 'c4', '4', 'denetim4'],
            5: ['provenance', 'pool_provenance', 'pools', 'statistic_provenance', 'stat_provenance', 'pool_and_statistic_provenance', 'check5', 'check_5', 'c5', '5', 'denetim5']}


def find_metric(sec, names, split=None):
    if sec is MISSING or sec is None or not isinstance(sec, (dict, list)): return None, MISSING
    if split is None: return bfs_find(sec, names, 3)
    spl = [nk(s) for s in SPLIT_AL[split]]; nn_ = [nk(n) for n in names]
    p, sub = bfs_find(sec, spl, 3, pred=lambda v: isinstance(v, (dict, list)))
    if isinstance(sub, (dict, list)):
        p2, v = bfs_find(sub, names, 2)
        if v is not MISSING and scalar(v) is not MISSING: return p + p2, v
    combos = [f'{s}_{n}' for s in spl for n in nn_] + [f'{n}_{s}' for s in spl for n in nn_]
    p, v = bfs_find(sec, combos, 3)
    if v is not MISSING: return p, v
    for nm in names:                                          # metric dict keyed by split (e.g. groups_per_split: {train: n}); try each alias, skip scalar hits
        p, m = bfs_find(sec, [nm], 3)
        if isinstance(m, dict):
            p2, v = bfs_find(m, spl, 1)
            if v is not MISSING: return p + p2, v
    return None, MISSING


def find_id_metric(sec, key_al, metric_al):
    """report value for e.g. key op_id, metric cross_split: nested ({op_id: {cross_split: n}}), flat (op_id_cross_split / n_op_id_cross_split) or direct (op_id: n)."""
    if sec is MISSING or not isinstance(sec, (dict, list)): return None, MISSING
    flat = []
    for k in key_al:
        for m in metric_al: flat += [f'{k}_{m}', f'n_{k}_{m}', f'{m}_{k}', f'n_{m}_{k}']
    p, v = bfs_find(sec, flat, 3)
    if v is not MISSING: return p, v
    p, v = bfs_find(sec, key_al, 3)
    if isinstance(v, dict):
        p2, w = bfs_find(v, metric_al, 2)
        if w is not MISSING: return p + p2, w
    elif v is not MISSING and not isinstance(v, (list, dict)): return p, v
    return None, MISSING


def num_eq(aud, rep):
    """aud: int/float/bool/None computed value; rep: value from report. Counts exact; floats 1e-12 relative."""
    if aud is None or rep is None: return aud is None and rep is None
    if isinstance(aud, bool) or isinstance(rep, bool): return isinstance(aud, bool) and aud == rep
    if isinstance(rep, str):
        return False
    if not isinstance(rep, (int, float)): return False
    if isinstance(aud, (int, np.integer)):
        return float(rep) == float(aud) and (isinstance(rep, int) or float(rep).is_integer())
    a, b = float(aud), float(rep)
    if a == b: return True
    return abs(a - b) <= REL_TOL * max(abs(a), abs(b))


def pass_flag(sec):
    p, v = bfs_find(sec, ['pass', 'passed', 'ok', 'status', 'verdict', 'result'], 1) if isinstance(sec, dict) else (None, MISSING)
    if v is MISSING: return p, MISSING
    if isinstance(v, bool): return p, v
    if isinstance(v, str) and nk(v) in ('pass', 'passed', 'ok', 'true'): return p, True
    if isinstance(v, str) and nk(v) in ('fail', 'failed', 'false'): return p, False
    return p, MISSING


class Check:
    def __init__(self, cid, name): self.cid = cid; self.name = name; self.cmp = []; self.violations = []; self.notes = []; self.recomputed = {}; self.section_path = None
    def compare(self, name, aud, rep_pair, required=True, kind='num'):
        p, v = rep_pair
        v = scalar(v) if v is not MISSING else v
        if v is MISSING:
            self.cmp.append(dict(name=name, auditor=aud, exporter=None, report_path=None, status='missing_required' if required else 'missing_optional')); return
        ok = num_eq(aud, v)
        self.cmp.append(dict(name=name, auditor=aud, exporter=v, report_path='/'.join(map(str, p)) if p else None, status='match' if ok else 'mismatch'))
    def violate(self, what, n):
        if n: self.violations.append(dict(what=what, n=int(n)))
    @property
    def failed(self): return bool(self.violations) or any(c['status'] == 'mismatch' for c in self.cmp)
    @property
    def unverified(self): return [c['name'] for c in self.cmp if c['status'] == 'missing_required']
    def result(self):
        return dict(id=self.cid, name=self.name, status='FAIL' if self.failed else ('UNVERIFIED' if self.unverified else 'PASS'), report_section=self.section_path,
                    violations=self.violations, mismatches=[c for c in self.cmp if c['status'] == 'mismatch'], unverified_required=self.unverified,
                    comparisons=self.cmp, notes=self.notes, recomputed=self.recomputed)


def section_of(report, n):
    p, v = bfs_find(report, CHECK_AL[n], 3)
    return p, v


# =========================================================== checks 1, 3, 4
def build_maps(G, points, rec):
    spl = lambda g: G.get(g, {}).get('split')
    ops = {}; recs = {}; seeds = {}
    for r in points: ops.setdefault(r['op_id'], set()).add(spl(r['group_id']))
    for stage in ('a', 'b'):
        for r in rec[stage]:
            ops.setdefault(r['op'], set()).add(spl(r['fgroup']))
            recs.setdefault(r['rid'], set()).add(spl(r['fgroup'])); seeds.setdefault((stage, r['seed']), set()).add(spl(r['fgroup']))
    return ops, recs, seeds


def at(sec, *path):
    """explicit path lookup in the published report layout -> (path tuple, value) or (None, MISSING)."""
    o = sec
    for k in path:
        if isinstance(o, dict) and k in o: o = o[k]
        else: return None, MISSING
    return tuple(path), o


def run_check1(G, points, rec, rep_sec, const=None, pt_dup=None):
    C = Check(1, 'identity_provenance'); ops, recs, seeds = build_maps(G, points, rec)
    # parent_record_id chains: S-b stored parent -> S-a record; every chain (parent + children) must live in one split
    a_split = {r['rid']: G.get(r['fgroup'], {}).get('split') for r in rec['a']}
    chains = {}
    for r in rec['b']:
        sp = G.get(r['fgroup'], {}).get('split'); chains.setdefault(r['parent'], set()).add(sp)
        if r['parent'] in a_split: chains[r['parent']].add(a_split[r['parent']])
    pt_anchor = {r['op_id']: G.get(r['group_id'], {}).get('split') for r in points if r['event_type'] == 'none'}
    pchains = {}
    for r in points:
        if r['parent_id'] is not None:
            s = pchains.setdefault(r['parent_id'], set()); s.add(G.get(r['group_id'], {}).get('split'))
            if r['parent_id'] in pt_anchor: s.add(pt_anchor[r['parent_id']])
    cnt = lambda m: sum(1 for v in m.values() if len(v) > 1)
    R = dict(op_id=cnt(ops), record_id=cnt(recs), seed_key=cnt(seeds), parent_record_id=cnt(chains), parent_id=cnt(pchains))
    dupp = len(points) - len({r['op_id'] for r in points}); R['op_id_duplicate_rows_in_points'] = dupp
    R['n_ids'] = dict(op_id=len(ops), record_id=len(recs), seed_key=len(seeds), parent_record_id=len(chains), parent_id=len(pchains))
    dups = dict(op_id_points=dupp)
    for st in ('a', 'b'):
        dups[f'record_id_{st}'] = len(rec[st]) - len({r['rid'] for r in rec[st]}); dups[f'seed_key_{st}'] = len(rec[st]) - len({r['seed'] for r in rec[st]})
    R['duplicates_within_same_key_family'] = dups
    log_ids = {rid for rid, _ in rec['log_rows']}; npz_ids = {r['rid'] for r in rec['b']}
    cs = (const or {}).get('group_splits', {})
    R['attack_log_vs_records'] = dict(attack_log_group_not_in_constants=sum(n for g, n in rec['log_gids_all'].items() if g not in cs), in_log_not_in_npz=len(log_ids - npz_ids),
                                      in_npz_not_in_log=len(npz_ids - log_ids), n_attack_log_duplicate_ids=rec['log_dups'], n_attack_log_ids=len(log_ids),
                                      n_attack_log_lines_all_groups=rec['log_total'], n_records_b_npz=len(rec['b']))
    spl = lambda g: G.get(g, {}).get('split')
    rows = dict(a={s: 0 for s in SPLITS}, b={s: 0 for s in SPLITS}, points={s: 0 for s in SPLITS})
    for st in ('a', 'b'):
        for r in rec[st]:
            if spl(r['fgroup']) in rows[st]: rows[st][spl(r['fgroup'])] += 1
    for r in points:
        if spl(r['group_id']) in rows['points']: rows['points'][spl(r['group_id'])] += 1
    R['rows_by_split'] = rows
    C.recomputed = R
    for k in ('op_id', 'record_id', 'seed_key', 'parent_record_id', 'parent_id'): C.violate(f'{k} appears in more than one split', R[k])
    C.violate('op_id duplicated within points rows', dupp)
    for k, v in dups.items():
        if k != 'op_id_points': C.violate(f'duplicate rows within the same key family: {k}', v)
    MET = ['cross_split', 'cross_splits', 'n_cross_split', 'matches', 'match', 'n_matches', 'n_shared', 'shared', 'overlap', 'n_overlap', 'leaks', 'n_leaks', 'multi_split', 'count', 'n']
    KEYS = dict(op_id=['op_id', 'op', 'op_ids', 'opid'], record_id=['record_id', 'record', 'record_ids', 'rec_id'], seed_key=['seed_key', 'seed', 'seed_keys'],
                parent_record_id=['parent_record_id', 'parent_record', 'parent_chain', 'parent'], parent_id=['parent_id', 'points_parent_id'])
    for k in ('op_id', 'record_id', 'seed_key', 'parent_record_id'):
        C.compare(k, R[k], find_id_metric(rep_sec, KEYS[k], MET), required=True)
    C.compare('parent_id', R['parent_id'], find_id_metric(rep_sec, KEYS['parent_id'], MET), required=False)
    NK = ['n_keys', 'n_ids', 'keys', 'n_distinct']
    for k in ('op_id', 'record_id', 'seed_key', 'parent_record_id'): C.compare(f'n_keys_{k}', R['n_ids'][k], find_id_metric(rep_sec, KEYS[k], NK), required=True)
    C.compare('n_keys_parent_id', R['n_ids']['parent_id'], find_id_metric(rep_sec, KEYS['parent_id'], NK), required=True)
    C.compare('op_id_duplicate_rows_in_points', dupp, find_metric(rep_sec, ['op_id_points']), required=True)
    # published layout: every key of attack_log_vs_records, duplicates_within_same_key_family and rows_by_split is compared (required)
    for k, v in R['attack_log_vs_records'].items(): C.compare(f'attack_log_vs_records.{k}', v, at(rep_sec, 'attack_log_vs_records', k), required=True)
    for k, v in dups.items(): C.compare(f'duplicates_within_same_key_family.{k}', v, at(rep_sec, 'duplicates_within_same_key_family', k), required=True)
    for st in ('a', 'b', 'points'):
        for s in SPLITS: C.compare(f'rows_by_split.{st}.{s}', rows[st][s], at(rep_sec, 'rows_by_split', st, s), required=True)
    C.recomputed['pass'] = not C.violations
    pp, pv = pass_flag(rep_sec)
    if pv is not MISSING: C.compare('pass', C.recomputed['pass'], (pp, pv), required=False)
    return C


def run_check3(G, dup_ids, multi, const, points, rec, srcs, sel=None, pt_groups_all=None, const_b=None):
    """sel: selected group ids (--groups) or None for all. Group counts, constants/size checks and points are restricted to the selection."""
    C = Check(3, 'group_integrity'); R = {}
    G_all = G; G = {g: v for g, v in G_all.items() if sel is None or g in sel}
    gps = {s: sorted(g for g, v in G.items() if v['split'] == s) for s in SPLITS}
    R['n_groups'] = len(G); R['groups_per_split'] = {s: len(v) for s, v in gps.items()}
    R['groups_per_split_band'] = {s: {str(b): sum(1 for g in v if G[g]['band'] == b) for b in sorted({G[g]['band'] for g in G})} for s, v in gps.items()}
    R['points_per_split'] = {s: sum(1 for r in points if G.get(r['group_id'], {}).get('split') == s) for s in SPLITS}
    R['n_group_ids_duplicated_in_split_files'] = dup_ids; R['n_groups_in_multiple_splits'] = multi
    cs = const['group_splits']; cb = const['group_band']
    R['n_constants_vs_split_file_mismatch'] = sum(1 for g in (set(G_all) | set(cs) if sel is None else set(G)) if cs.get(g) != G_all.get(g, {}).get('split') or cb.get(g) != G_all.get(g, {}).get('band'))
    mis = 0; op_mis = 0; par_mis = 0; lab_mis = 0
    pts_split_ne = 0; pts_opid = 0; alj_groups = set(); alj_cmp = set(); band_groups = set(); rows_other = set(); with_points = set()
    byg = {}
    for r in points:
        g = r['group_id']; ent = G_all.get(g); with_points.add(g)
        byg[g] = byg.get(g, 0) + 1
        if ent is None: mis += 1; continue
        if r['split_label'] != ent['split']: pts_split_ne += 1; rows_other.add(g)
        if r['band_label'] != ent['band'] or cb.get(g) != ent['band']: band_groups.add(g)
        if r['split_label'] != ent['split'] or r['band_label'] != ent['band']: mis += 1
        elif ent['split'] != 'test' and r['event_type'] == 'none' and 'alpha' in r:
            alj_cmp.add(g)
            if r['alpha'] != ent['alpha'] or r['lj'] != ent['lj']: mis += 1; alj_groups.add(g)
        if gid_of_op(r['op_id']) != g: op_mis += 1; pts_opid += 1
        if r['parent_id'] is not None and gid_of_op(r['parent_id']) != g: par_mis += 1
    R['n_points_group_mismatch'] = mis; R['n_op_group_mismatch'] = op_mis; R['n_parent_group_mismatch'] = par_mis
    exp = const.get('points_per_group')
    if isinstance(exp, dict): expn = {int(k): int(v) for k, v in exp.items()}
    else:
        npt, ng = const.get('n_points'), const.get('n_groups'); expn = {g: npt // ng for g in G} if npt and ng else {}
    R['n_group_size_mismatch'] = sum(1 for g in G if expn and byg.get(g, 0) != expn.get(g)) + sum(1 for g in byg if g not in G_all)
    rm = dict(points_opid_group_mismatch=pts_opid, points_split_ne_group=pts_split_ne)
    for stg in ('a', 'b'):
        gid_ne = id_ne = sp_ne = 0
        for r in rec[stg]:
            exp_sp = G_all.get(r['fgroup'], {}).get('split')
            if r['ngroup'] != r['fgroup']: gid_ne += 1
            if gid_of_op(r['op']) != r['fgroup'] or gid_of_op(parse_rid(r['rid'])[1]) != r['fgroup']: id_ne += 1
            if r['nsplit'] != exp_sp: sp_ne += 1; rows_other.add(r['fgroup'])
            if r['nsplit'] != exp_sp or r['idx_split'] != exp_sp or r['ngroup'] != r['fgroup'] or gid_of_op(r['op']) != r['fgroup'] or gid_of_op(parse_rid(r['rid'])[1]) != r['fgroup']: lab_mis += 1
        rm[f'records_{stg}_groupid_ne_file_group'] = gid_ne; rm[f'records_{stg}_id_group_mismatch'] = id_ne; rm[f'records_{stg}_split_ne_group'] = sp_ne
    rm['attack_log_split_ne_group'] = sum(1 for rid, _ in rec['log_rows'] if cs.get(gid_of_op(parse_rid(rid)[1])) != G_all.get(gid_of_op(parse_rid(rid)[1]), {}).get('split'))
    R['row_mismatch_counts'] = rm; R['n_record_label_mismatch'] = lab_mis
    conflict = set()
    for g in G:
        sp = G_all[g]['split']
        if cs.get(g) != sp or (const_b is not None and const_b.get(g) != sp): conflict.add(g)
    for stg in ('a', 'b'):
        for row in rec['index'][stg]:
            g = int(row['group_id'])
            if g in G and row.get('split') != G_all[g]['split']: conflict.add(g)
    R['groups_with_authority_label_conflict'] = len(conflict); R['groups_with_rows_in_other_split'] = len(rows_other & set(G))
    R['points_groups_not_in_split_files'] = len({g for g in (pt_groups_all if pt_groups_all is not None else byg) if g not in G_all})
    R['info_only'] = dict(alpha_lj_mismatch=len(alj_groups), alpha_lj_points_vs_split_file_compared=len(alj_cmp), band_mismatch_groups=len(band_groups),
                          groups_without_points=sum(1 for g in G if g not in with_points))
    C.recomputed = R
    for k in ('n_group_ids_duplicated_in_split_files', 'n_groups_in_multiple_splits', 'n_constants_vs_split_file_mismatch', 'n_points_group_mismatch', 'n_op_group_mismatch',
              'n_parent_group_mismatch', 'n_group_size_mismatch', 'n_record_label_mismatch', 'groups_with_authority_label_conflict', 'groups_with_rows_in_other_split', 'points_groups_not_in_split_files'): C.violate(k, R[k])
    for k, v in rm.items(): C.violate(f'row_mismatch_counts.{k}', v)
    C.recomputed['pass'] = not C.violations
    return C


def attach_check3_report(C, rep_sec, R):
    for s in SPLITS:
        C.compare(f'groups_{s}', R['groups_per_split'][s], find_metric(rep_sec, ['n_groups', 'groups', 'n_group', 'group_count', 'groups_per_split', 'n_groups_per_split', 'groups_by_split'], s), required=True)
    C.compare('n_groups', R['n_groups'], find_metric(rep_sec, ['n_groups', 'groups_total', 'total_groups', 'n_groups_total', 'groups_checked']), required=False)
    C.compare('n_groups_in_multiple_splits', R['n_groups_in_multiple_splits'] + R['n_group_ids_duplicated_in_split_files'],
              find_id_metric(rep_sec, ['multi_split', 'groups_in_multiple_splits', 'groups_multiple_splits', 'group_multi_split', 'cross_split_groups', 'groups_cross_split', 'groups_in_multiple_split_file_entries'], ['count', 'n', 'n_groups']), required=True)
    for k, v in R['row_mismatch_counts'].items(): C.compare(f'row_mismatch_counts.{k}', v, at(rep_sec, 'row_mismatch_counts', k), required=True)
    for k in ('groups_with_authority_label_conflict', 'groups_with_rows_in_other_split', 'points_groups_not_in_split_files'): C.compare(k, R[k], at(rep_sec, k), required=True)
    for k, v in R['info_only'].items(): C.compare(f'info_only.{k}', v, at(rep_sec, 'info_only', k), required=True)
    for s in SPLITS: C.compare(f'points_{s}', R['points_per_split'][s], find_metric(rep_sec, ['n_points', 'points', 'points_per_split', 'n_points_per_split'], s), required=False)
    for s in SPLITS:
        for b, n in R['groups_per_split_band'][s].items():
            C.compare(f'groups_{s}_band{b}', n, at(rep_sec, 'descriptive', 'groups_by_band_by_split', s, b) if b in (rep_sec.get('descriptive', {}).get('groups_by_band_by_split', {}).get(s, {}) if isinstance(rep_sec, dict) else {}) else (None, MISSING), required=False)
    pp, pv = pass_flag(rep_sec)
    if pv is not MISSING: C.compare('pass', C.recomputed['pass'], (pp, pv), required=False)


def run_check4(G, rec, rep_sec, points=None):
    C = Check(4, 'sb_vs_parent_split'); a_by = {r['rid']: r for r in rec['a']}
    spl = lambda g: G.get(g, {}).get('split')
    n = len(rec['b']); found = miss = cross = grp = der_mis = topo_diff = 0
    zero = lambda: {s: 0 for s in SPLITS}
    per = zero(); per_cross = zero(); per_grp = zero(); per_miss = zero()
    for r in rec['b']:
        sp = spl(r['fgroup']); per[sp] = per.get(sp, 0) + 1
        st, op, nz, fam = parse_rid(r['rid']); derived = f'a:{op}:{nz}'
        if r['parent'] != derived: der_mis += 1
        pr = a_by.get(r['parent'])
        if pr is None: miss += 1; per_miss[sp] = per_miss.get(sp, 0) + 1; continue
        found += 1
        if spl(pr['fgroup']) != sp: cross += 1; per_cross[sp] = per_cross.get(sp, 0) + 1
        if pr['fgroup'] != r['fgroup']: grp += 1; per_grp[sp] = per_grp.get(sp, 0) + 1
        if pr['topo'] != r['topo']: topo_diff += 1
    # events (points.json): every non-anchor point's parent_id must be an anchor point of the same group and split
    pts = points or []; byop = {r['op_id']: r for r in pts}
    ev = zero(); ev_cross = zero(); ev_grp = zero(); ev_miss = zero()
    for r in pts:
        if r['event_type'] == 'none': continue
        sp = spl(r['group_id']); ev[sp] = ev.get(sp, 0) + 1
        pr = byop.get(r['parent_id'])
        if pr is None: ev_miss[sp] = ev_miss.get(sp, 0) + 1; continue
        if spl(pr['group_id']) != sp: ev_cross[sp] = ev_cross.get(sp, 0) + 1
        if pr['group_id'] != r['group_id']: ev_grp[sp] = ev_grp.get(sp, 0) + 1
    log_ids = {rid for rid, _ in rec['log_rows']}; npz_ids = {r['rid'] for r in rec['b']}
    R = dict(n_derivatives=n, n_parent_found=found, n_parent_missing=miss, n_cross_split=cross, n_parent_group_mismatch=grp, n_parent_stored_vs_derived_mismatch=der_mis,
             derivatives_per_split=dict(per), cross_split_per_split=dict(per_cross),
             n_attack_log_rows=len(rec['log_rows']), n_in_log_not_npz=len(log_ids - npz_ids), n_in_npz_not_log=len(npz_ids - log_ids), n_attack_log_duplicate_ids=rec['log_dups'])
    R['counts'] = dict(n_cross_group=grp, n_cross_split=cross, n_derivatives=n, n_event_cross_group=sum(ev_grp.values()), n_event_cross_split=sum(ev_cross.values()),
                       n_event_parent_missing=sum(ev_miss.values()), n_event_points=sum(ev.values()), n_parent_id_pattern_mismatch=der_mis, n_parent_missing=miss)
    R['counts_by_derivative_split'] = {s: dict(cross_group=per_grp[s], cross_split=per_cross[s], n_derivatives=per[s], parent_missing=per_miss[s]) for s in SPLITS}
    R['event_counts_by_split'] = {s: dict(cross_group=ev_grp[s], cross_split=ev_cross[s], n_event_points=ev[s], parent_missing=ev_miss[s]) for s in SPLITS}
    R['sb_derivatives'] = dict(n_derivatives=n, parent_group_mismatch=grp, parent_id_pattern_mismatch=der_mis, parent_missing=miss, parent_split_mismatch=cross)
    R['points_events'] = dict(n_event_points=sum(ev.values()), parent_group_mismatch=sum(ev_grp.values()), parent_missing=sum(ev_miss.values()), parent_split_mismatch=sum(ev_cross.values()))
    R['info_only'] = dict(topology_id_differs_from_parent=topo_diff)
    C.recomputed = R
    for k, lab in (('n_cross_split', 'S-b derivative and parent S-a record in different splits'), ('n_parent_missing', 'S-b parent S-a record not found'),
                   ('n_parent_group_mismatch', 'S-b parent in a different group'), ('n_parent_stored_vs_derived_mismatch', 'stored parent_record_id != parent derived from record_id'),
                   ('n_in_log_not_npz', 'attack_log record_id absent from S-b npz'), ('n_in_npz_not_log', 'S-b npz record_id absent from attack_log'), ('n_attack_log_duplicate_ids', 'duplicate record_id in attack_log')):
        C.violate(lab, R[k])
    for k, lab in (('n_event_cross_group', 'event point parent in a different group'), ('n_event_cross_split', 'event point parent in a different split'), ('n_event_parent_missing', 'event point parent missing')):
        C.violate(lab, R['counts'][k])
    C.recomputed['pass'] = not C.violations
    pp, pv = pass_flag(rep_sec)
    # published layout: every counts.* key, per-split counts, and the duplicated sb_derivatives / points_events blocks are required comparisons
    for k, v in R['counts'].items(): C.compare(f'counts.{k}', v, at(rep_sec, 'counts', k), required=True)
    for s in SPLITS:
        for k, v in R['counts_by_derivative_split'][s].items(): C.compare(f'counts_by_derivative_split.{s}.{k}', v, at(rep_sec, 'counts_by_derivative_split', s, k), required=True)
        for k, v in R['event_counts_by_split'][s].items(): C.compare(f'event_counts_by_split.{s}.{k}', v, at(rep_sec, 'event_counts_by_split', s, k), required=True)
    for blk in ('sb_derivatives', 'points_events'):
        for k, v in R[blk].items(): C.compare(f'{blk}.{k}', v, at(rep_sec, blk, k), required=True)
    C.compare('info_only.topology_id_differs_from_parent', topo_diff, at(rep_sec, 'info_only', 'topology_id_differs_from_parent'), required=True)
    if pv is not MISSING: C.compare('pass', C.recomputed['pass'], (pp, pv), required=True)
    else: C.cmp.append(dict(name='pass', auditor=C.recomputed['pass'], exporter=None, report_path=None, status='missing_required'))
    return C


def run_check1_extra(C, rep_sec): pass


def run_check2(nd, rep_sec, rule_alpha=None):
    C = Check(2, 'near_duplicates'); C.recomputed = {k: v for k, v in nd.items() if k != 'alt_conventions'}; C.recomputed['alt_conventions'] = nd['alt_conventions']
    C.compare('threshold', nd['threshold'], find_metric(rep_sec, ['threshold', 'thr', 'tau', 'nn_threshold', 'dist_threshold', 'distance_threshold', 'near_dup_threshold', 'cutoff', 'eps']), required=True)
    for s in ('val', 'cal'):
        d = nd[s]
        if d['n'] == 0:                                     # split not selected (--groups): nothing to recompute; only the claimed anchor count is compared
            C.compare(f'{s}_n', 0, find_metric(rep_sec, ['n', 'n_anchors', 'anchors', 'n_anchor', 'count', 'n_total', 'total'], s), required=False)
            C.notes.append(f'{s}: no anchors in selected groups; below-threshold counts and p-values not recomputed'); continue
        C.compare(f'{s}_n_below', d['n_below'], find_metric(rep_sec, ['n_below', 'n_below_threshold', 'below_threshold', 'below', 'count_below', 'n_near_duplicates', 'n_near_dup', 'near_dup_count', 'near_duplicate_count', 'k', 'k_below', 'n_close'], s), required=True)
        C.compare(f'{s}_n', d['n'], find_metric(rep_sec, ['n', 'n_anchors', 'anchors', 'n_anchor', 'count', 'n_total', 'total'], s), required=True)
        C.compare(f'{s}_p_value', d['p_value'], find_metric(rep_sec, ['p_value', 'pvalue', 'p_val', 'binom_p', 'binomial_p', 'p_binom', 'p'], s), required=True)
        C.compare(f'{s}_fraction_below', d['fraction_below'], find_metric(rep_sec, ['fraction_below', 'frac_below', 'rate_below', 'below_fraction', 'below_rate', 'frac', 'fraction', 'rate', 'share'], s), required=False)
    C.compare('n_train_anchors', nd['n_train_anchors'], find_metric(rep_sec, ['n_train_anchors', 'train_anchors', 'n_train']), required=False)
    C.compare('anchors_train', nd['n_train_anchors'], find_metric(rep_sec, ['anchors_by_split'], 'train'), required=False)
    C.compare('test_anchor_count', nd['test_anchor_count'], find_metric(rep_sec, ['n_anchors_counted', 'n_anchors', 'anchor_count'], 'test'), required=False)
    C.compare('train_n_below', nd['train']['n_below'], find_metric(rep_sec, ['n_below', 'n_below_threshold', 'below_threshold', 'below', 'count_below'], 'train'), required=False)
    C.compare('train_fraction_below', nd['train']['fraction_below'], find_metric(rep_sec, ['fraction_below', 'frac_below', 'rate_below', 'below_fraction', 'below_rate', 'frac', 'fraction', 'rate'], 'train'), required=False)
    C.compare('expected_rate', nd['p0'], find_metric(rep_sec, ['expected_rate', 'expected_fraction', 'p0', 'base_rate', 'expected']), required=False)
    C.compare('percentile', nd['percentile'], find_metric(rep_sec, ['percentile', 'pct', 'quantile_pct', 'threshold_pctl', 'threshold_percentile']), required=False)
    for nm, key in (('mean', 'mean'), ('std', 'std')):
        p, v = bfs_find(rep_sec, [key, f'train_{key}', f'{key}s', f'{key}_train'], 3) if isinstance(rep_sec, (dict, list)) else (None, MISSING)
        if isinstance(v, list) and len(v) == len(nd[key]):
            ok = all(num_eq(a, b) for a, b in zip(nd[key], v))
            C.cmp.append(dict(name=f'standardization_{nm}_vector', auditor=f'len {len(v)}', exporter=f'len {len(v)}', report_path='/'.join(map(str, p)), status='match' if ok else 'mismatch'))
    # ddof diagnosis: if the report's threshold fails with the chosen ddof but matches an alternative convention, say which one
    thr_c = [c for c in C.cmp if c['name'] == 'threshold' and c['status'] == 'mismatch']
    if thr_c:
        for k, v in nd['alt_conventions'].items():
            if num_eq(v['threshold'], thr_c[0]['exporter']): C.notes.append(f'report threshold matches alternative convention {k} (auditor primary: ddof {nd["ddof"]}, linear percentile)')
    C.recomputed['test'] = None
    # decision rule (--near-dup-rule binom, NOT yet user-confirmed; off by default): per split k = #anchors with NN distance strictly < threshold, p = P(X >= k), X ~ Bin(n, 0.01);
    # FAIL iff p < alpha (default 0.01). Compared with checks.check2.pass_ and splits.<s>.pass_.
    C.recomputed['decision_rule'] = dict(applied=rule_alpha is not None, alpha=rule_alpha)
    if rule_alpha is not None:
        verdicts = {}
        for s in ('val', 'cal'):
            if nd[s]['n'] == 0: continue
            verdicts[s] = bool(nd[s]['p_value'] >= rule_alpha)
            C.compare(f'rule.{s}.pass', verdicts[s], at(rep_sec, 'splits', s, 'pass_'), required=True)
            if not verdicts[s]: C.violate(f'near-duplicate excess in {s} by the binomial rule (k={nd[s]["n_below"]}/{nd[s]["n"]}, p={nd[s]["p_value"]:.3g} < {rule_alpha})', 1)
        C.recomputed['decision_rule']['split_pass'] = verdicts
        C.compare('rule.check2.pass', all(verdicts.values()), at(rep_sec, 'pass_'), required=True)
    else: C.notes.append('decision rule not applied (--near-dup-rule none): counts and p-values are recomputed and compared; check2.pass_ is not judged')
    return C


# =========================================================== check 5 + manifest + hygiene + access log
def collect_claims(obj, path=()):
    """(path, rel_file, sha) pairs and ('splits' lists) claimed in a report subtree."""
    pairs = []; splits = []
    if isinstance(obj, dict):
        keys = list(obj)
        pk = next((k for k in ('path', 'file', 'name') if isinstance(obj.get(k), str)), None)
        sk = next((k for k in ('sha256', 'sha', 'sha_256') if isinstance(obj.get(k), str) and HEX64.match(obj[k])), None)
        if pk and sk: pairs.append((path, obj[pk], obj[sk]))
        for k, v in obj.items():
            kn = nk(k)
            if isinstance(v, str) and HEX64.match(v):
                if '.' in k or '/' in k: pairs.append((path + (k,), k, v))
                else:
                    m = re.match(r'^(.*)_(sha256|sha|sha_256)$', kn)
                    if m and not (pk and sk and k == sk):
                        for sib in (m.group(1), m.group(1) + '_path', m.group(1) + '_file'):
                            if sib in obj and isinstance(obj[sib], str): pairs.append((path + (k,), obj[sib], v)); break
            if 'split' in kn and isinstance(v, (list, str)):
                lst = [v] if isinstance(v, str) else [x for x in v if isinstance(x, str)]
                if lst and all(x in SPLITS or x in ('all', 'non_test', 'non-test') for x in lst): splits.append((path + (k,), lst))
            if isinstance(v, (dict, list)):
                p2, s2 = collect_claims(v, path + (k,)); pairs += p2; splits += s2
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, (dict, list)):
                p2, s2 = collect_claims(v, path + (i,)); pairs += p2; splits += s2
    return pairs, splits


def resolve_file(rel, bases):
    if os.path.isabs(rel) and os.path.exists(rel): return rel
    for b in bases:
        p = os.path.join(b, *re.split(r'[\\/]', rel))
        if os.path.exists(p): return p
    return None


def run_check5(rep_sec, bases, AL, G):
    C = Check(5, 'pool_statistic_provenance')
    if rep_sec is MISSING or rep_sec is None or isinstance(rep_sec, (bool, str, int, float)):
        C.notes.append(f'report section for check 5 absent or scalar ({rep_sec!r}); nothing verifiable'); C.cmp.append(dict(name='verifiable_claims', auditor='>=1', exporter=0, report_path=None, status='missing_required')); return C
    pairs, splits = collect_claims(rep_sec); ok = bad = 0; seen = set()
    for path, rel, sha in pairs:
        fp = resolve_file(rel, bases); pstr = '/'.join(map(str, path))
        if (rel, sha) in seen: continue
        seen.add((rel, sha))
        if fp is None: C.violate(f'claimed file does not exist: {rel}', 1); continue
        base = os.path.basename(fp); m = re.search(r'_g(\d+)\.(npz|jsonl)$', base); sp = 'mixed'
        if m and int(m.group(1)) in G: sp = G[int(m.group(1))]['split']
        AL.log(fp, 'structural-check', sp if sp in SPLITS else 'mixed', sha=True)
        d = sha_file(fp)
        C.cmp.append(dict(name=f'sha:{rel}', auditor=d, exporter=sha, report_path=pstr, status='match' if d == sha else 'mismatch')); ok += d == sha; bad += d != sha
    for path, lst in splits:
        pstr = '/'.join(map(str, path)); kn = [nk(x) for x in path if isinstance(x, str)]
        excl = any(re.match(r'^(excluded|exclude|forbidden|not|never|disallowed)', x) for x in kn[-1:])
        if not excl and 'test' in lst: C.violate(f'claimed split list includes test at {pstr}', 1)
        if any('norm_train' in x for x in kn) and any(s != 'train' for s in lst): C.violate(f'norm_train built from non-train splits at {pstr}: {lst}', 1)
        C.cmp.append(dict(name=f'splits:{pstr}', auditor='no test; norm_train only train', exporter=lst, report_path=pstr, status='match'))
    n_ver = len(pairs) + len(splits)
    C.recomputed = dict(n_sha_claims=len(pairs), n_sha_ok=ok, n_sha_bad=bad, n_split_claims=len(splits))
    if n_ver == 0:
        C.notes.append('no verifiable SHA/path pair or splits field found in the check-5 section'); C.cmp.append(dict(name='verifiable_claims', auditor='>=1', exporter=0, report_path=None, status='missing_required'))
    return C


# ---- check 5, items format: report.checks.check5.items = [{id, status (verified|partial|unverifiable|not_applicable), detail{...}, topic, evidence}]
# The auditor corroborates each item it can from the sources itself (code text via ast, SHAs against disk, norm_train groups against the split authority, M1-a access
# log, S-a T3 pool). An item the exporter marks 'verified' that the auditor cannot corroborate is UNVERIFIED; partial/unverifiable/not_applicable are the exporter's own scope limits.
def pool_guard_excludes_test(path, func):
    """ast: function `func` has `if <..split..> == 'test': continue` or `if <..split..> not in <tuple without test>: continue` (name resolved via the function's defaults)."""
    tree = ast.parse(open(path, encoding='utf-8').read())
    fn = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == func), None)
    if fn is None: return False
    defaults = {}
    if fn.args.defaults:
        for a_, d_ in zip(fn.args.args[-len(fn.args.defaults):], fn.args.defaults):
            if isinstance(d_, ast.Tuple): defaults[a_.arg] = [c.value for c in d_.elts if isinstance(c, ast.Constant)]
    for n in ast.walk(fn):
        if isinstance(n, ast.If) and len(n.body) == 1 and isinstance(n.body[0], ast.Continue) and isinstance(n.test, ast.Compare) and len(n.test.ops) == 1:
            t = n.test; op = t.ops[0]; comp = t.comparators[0]
            if 'split' not in ast.unparse(t.left): continue
            if isinstance(op, ast.Eq) and isinstance(comp, ast.Constant) and comp.value == 'test': return True
            lst = defaults.get(comp.id) if isinstance(comp, ast.Name) else ([c.value for c in comp.elts if isinstance(c, ast.Constant)] if isinstance(comp, (ast.Tuple, ast.List)) else None)
            if isinstance(op, ast.NotIn) and lst and 'test' not in lst and set(lst) <= {'train', 'val', 'cal'}: return True
    return False


def raw_cmp(C, name, aud, rep, path=None):
    C.cmp.append(dict(name=name, auditor=aud, exporter=rep, report_path=path, status='match' if aud == rep else 'mismatch'))


def run_check5_items(items, repo, G, srcs, AL, system, sec_path):
    C = Check(5, 'pool_statistic_provenance'); R = lambda *p: os.path.join(repo, *p)
    d39 = system == 'ieee39'
    core = R('generator', 'static_core39.py' if d39 else 'static_core.py')
    try: sbm = jload(os.path.join(srcs['sb'], 'manifest.json'))
    except Exception: sbm = {}
    try: sam = jload(os.path.join(srcs['sa'], 'manifest.json'))
    except Exception: sam = {}
    gdir = next((d for d in sorted(os.listdir(R('runs'))) if re.match(r'^ieee39_graph_v1_[0-9a-f]{8}$' if d39 else r'^ieee14_graph_v1$', d)), None)
    graph_m = jload(R('runs', gdir, 'manifest.json')) if gdir else {}
    done = []
    def split_of_path(pth):
        m = re.search(r'records_g(\d+)\.npz$', pth); return G.get(int(m.group(1)), {}).get('split') if m else None
    def missing(name, pth): C.cmp.append(dict(name=name, auditor=None, exporter=None, report_path=pth, status='missing_required'))
    for it in items:
        iid = str(it.get('id')); st = it.get('status'); det = it.get('detail') or {}; pth = f'{sec_path}/items/{iid}' if sec_path else None
        pre = f'item {iid}'
        if iid == '5.1a':
            ok = os.path.exists(core) and pool_guard_excludes_test(core, 'magnitude_pool'); AL.log(core, 'structural-check', 'mixed')
            raw_cmp(C, f'{pre}: pool code excludes test (ast of {os.path.basename(core)})', ok, st == 'verified', pth)
        elif iid == '5.1b':
            cur = sha_file(core); AL.log(core, 'structural-check', 'mixed'); man = next((v for k, v in sbm.items() if 'static_core' in k and isinstance(v, str)), None)
            raw_cmp(C, f'{pre}: disk sha == S-b manifest static_core sha', cur == man, st == 'verified', pth)
            if det.get('current'): raw_cmp(C, f'{pre}: detail.current == disk sha', cur, det['current'], pth)
            if det.get('manifest'): raw_cmp(C, f'{pre}: detail.manifest == S-b manifest sha', man, det['manifest'], pth)
        elif iid == '5.1c':
            pts = srcs['points']; sf = srcs['split_files']
            pk = [sam.get('points_sha_main'), sam.get('points_sha_ext')]; sk = [sam.get('split_sha_main'), sam.get('split_sha_ext')]
            pv = [bool(pk[i] and i < len(pts) and sha_file(os.path.join(pts[i], 'points.json')) == pk[i]) for i in range(2)]
            sv = [bool(sk[i] and i < len(sf) and sha_file(sf[i]) == sk[i]) for i in range(2)]
            if 'points' in det: raw_cmp(C, f'{pre}: points SHAs vs S-a manifest', pv, det['points'], pth)
            if 'splits' in det: raw_cmp(C, f'{pre}: split-file SHAs vs S-a manifest', sv, det['splits'], pth)
            raw_cmp(C, f'{pre}: all true', all(pv) and all(sv), st == 'verified', pth)
        elif iid == '5.2a':
            np_ = R('runs', gdir, 'norm_train.json') if gdir else None
            if np_ and os.path.exists(np_):
                n = jload(np_); AL.log(np_, 'structural-check', 'mixed'); gl = [int(g) for g in n.get('groups', [])]
                bad = sum(1 for g in gl if G.get(g, {}).get('split') != 'train')
                raw_cmp(C, f'{pre}: norm_train.json groups not in train', bad, det.get('groups_not_train'), pth)
                raw_cmp(C, f'{pre}: norm_train.json n_groups', len(gl), det.get('n_groups'), pth)
                raw_cmp(C, f'{pre}: norm_train.json n_records', n.get('n_records'), det.get('n_records'), pth)
                raw_cmp(C, f'{pre}: only train groups', bad == 0, st == 'verified', pth)
            else: missing(f'{pre}: norm_train.json not found for independent check', pth)
        elif iid == '5.2b':
            cf = graph_m.get('code_file'); cs = graph_m.get('code_sha256')
            if cf and os.path.exists(R(*cf.split('/'))):
                ok = sha_file(R(*cf.split('/'))) == cs; AL.log(R(*cf.split('/')), 'structural-check', 'mixed')
                if 'code_sha_matches' in det: raw_cmp(C, f'{pre}: graph manifest code_sha256 == disk sha of {cf}', ok, det['code_sha_matches'], pth)
                C.notes.append(f'{pre}: detail.guard_found (norm.update only on train) is not independently re-derived by the auditor')
            else: missing(f'{pre}: graph manifest/code file not found', pth)
        elif iid == '5.3':
            lp = R('runs', 'm1_dsa_v1', 'access_log.jsonl')
            if st != 'not_applicable' and os.path.exists(lp):
                AL.log(lp, 'structural-check', 'mixed')
                ents = [json.loads(l) for l in open(lp, encoding='utf-8') if l.strip()]
                recs = [(e['path'], split_of_path(e['path'])) for e in ents if re.search(r'records_g\d+\.npz$', str(e.get('path', '')))]
                by = {}
                for _, sp in recs: by[sp] = by.get(sp, 0) + 1
                if 'record_entries_by_split' in det: raw_cmp(C, f'{pre}: M1-a access log record entries by split', dict(sorted(by.items(), key=lambda kv: str(kv[0]))), det['record_entries_by_split'], pth)
                if 'unique_record_paths' in det: raw_cmp(C, f'{pre}: M1-a unique record paths', len({p_ for p_, _ in recs}), det['unique_record_paths'], pth)
                if 'non_train_val_splits' in det: raw_cmp(C, f'{pre}: M1-a non train/val splits opened', sorted({str(sp) for _, sp in recs if sp not in ('train', 'val')}), det['non_train_val_splits'], pth)
            elif st == 'not_applicable': C.notes.append(f'{pre}: exporter marks not_applicable ({str(it.get("evidence"))[:80]})')
            else: missing(f'{pre}: M1-a access log not found', pth)
        elif iid == '5.3b':
            try: m1 = jload(R('runs', 'm1_dsa_v1', 'manifest.json'))
            except Exception: m1 = None
            if m1 and isinstance(m1.get('code'), dict):
                ok = all(os.path.exists(R('generator', k)) and sha_file(R('generator', k)) == v for k, v in m1['code'].items())
                raw_cmp(C, f'{pre}: M1-a manifest code SHAs == disk', ok, st == 'verified', pth)
            else: missing(f'{pre}: M1-a manifest not found', pth)
        elif iid == '5.4':
            try: t3 = jload(os.path.join(srcs['sa'], 'report.json'))['tests']['T3']
            except Exception: t3 = None
            if t3:
                AL.log(os.path.join(srcs['sa'], 'report.json'), 'structural-check', 'mixed')
                if 'by_split_keys' in det: raw_cmp(C, f'{pre}: S-a T3 by_split keys', sorted(t3.get('by_split', {})), det['by_split_keys'], pth)
                if 'n' in det: raw_cmp(C, f'{pre}: S-a T3 n', t3.get('n'), det['n'], pth)
                raw_cmp(C, f'{pre}: T3 pool has no test entry', 'test' not in t3.get('by_split', {}), True, pth)
            else: missing(f'{pre}: S-a report T3 not found', pth)
        else:
            if st == 'verified': C.cmp.append(dict(name=f'{pre}: exporter says verified; no independent verifier in the auditor', auditor=None, exporter=st, report_path=pth, status='missing_required'))
            else: C.notes.append(f'{pre}: status {st!r} (exporter scope limit; not independently verified)')
        done.append(iid)
    n_stat = {}
    for it in items: n_stat[it.get('status')] = n_stat.get(it.get('status'), 0) + 1
    C.recomputed = dict(item_ids=done, item_status_counts=n_stat)
    C.notes.append("items with status partial/unverifiable are the exporter's own scope limits; they are reported, not failed")
    return C


def audit_manifest(leak, repo, AL):
    out = dict(status='PASS', notes=[], checked=0, mismatches=[], missing=[], unlisted=[])
    mp = os.path.join(leak, 'manifest.json')
    if not os.path.exists(mp): out.update(status='FAIL'); out['notes'].append('manifest.json missing'); return out
    m = jload(mp); AL.log(mp, 'structural-check', 'mixed')
    files = m.get('files')
    items = []
    if isinstance(files, dict): items = list(files.items())
    elif isinstance(files, list): items = [(x.get('path') or x.get('name'), x.get('sha256') or x.get('sha')) for x in files if isinstance(x, dict)]
    else: out['notes'].append("no 'files' map in manifest; looking for generic path/sha pairs only")
    for rel, sha in items:
        fp = os.path.join(leak, *re.split(r'[\\/]', str(rel)))
        out['checked'] += 1
        if not os.path.exists(fp): out['missing'].append(rel); continue
        if sha_file(fp) != sha: out['mismatches'].append(dict(path=rel, manifest=sha, disk=sha_file(fp)))
    # other path->sha / path+sha pairs anywhere in the manifest (sources, locks): resolved against repo root then leak dir. code_file/code_sha256 deliberately skipped.
    for k, v in m.items():                                   # <name>_sha256 whose file lives in leak_dir (e.g. access_log_sha256 -> access_log.jsonl)
        mm = re.match(r'^(.*)_sha256$', k)
        if mm and isinstance(v, str) and HEX64.match(v):
            for ext in ('.jsonl', '.json'):
                fp = os.path.join(leak, mm.group(1) + ext)
                if os.path.exists(fp):
                    out['checked'] += 1
                    if sha_file(fp) != v: out['mismatches'].append(dict(path=mm.group(1) + ext, manifest=v, disk=sha_file(fp)))
                    break
    if isinstance(m.get('n_access_entries'), int) and os.path.exists(os.path.join(leak, 'access_log.jsonl')):
        with open(os.path.join(leak, 'access_log.jsonl'), encoding='utf-8') as f: nl = sum(1 for l in f if l.strip())
        out['checked'] += 1
        if nl != m['n_access_entries']: out['mismatches'].append(dict(path='access_log.jsonl', what='n_access_entries', manifest=m['n_access_entries'], disk=nl))
    pairs, _ = collect_claims({k: v for k, v in m.items() if k != 'files'})
    seen = set()
    for path, rel, sha in pairs:
        if any(isinstance(x, str) and nk(x).startswith('code') for x in path) or (rel, sha) in seen: continue
        seen.add((rel, sha)); fp = resolve_file(rel, [repo, leak])
        out['checked'] += 1
        if fp is None: out['missing'].append(rel); continue
        d = sha_file(fp)
        if d != sha: out['mismatches'].append(dict(path=rel, manifest=sha, disk=d))
    listed = {str(r).replace('\\', '/') for r, _ in items}
    for fn in sorted(os.listdir(leak)):
        if fn in ('manifest.json', 'audit.json', 'audit_access_log.jsonl') or not os.path.isfile(os.path.join(leak, fn)): continue
        if fn not in listed: out['unlisted'].append(fn)
    if out['mismatches'] or out['missing']: out['status'] = 'FAIL'
    if out['unlisted']: out['notes'].append(f'files in leak_dir not bound by the manifest (warning): {out["unlisted"]}')
    if 'report.json' in out['unlisted']: out['notes'].append('report.json SHA is not recorded in the manifest, so later edits of report.json would not be detected by it')
    if out['checked'] == 0: out['status'] = 'FAIL'; out['notes'].append('manifest lists no checkable SHA')
    return out


TEST_RE = re.compile(r'(^|[^a-z])test([^a-z]|$)')
STATNAME_RE = re.compile(r'dist|nearest|(^|_)nn(_|$)|thresh|below|p_?val|binom|frac|rate|ratio|percentile|quantile|mean|std|median|(^|_)(min|max)(_|$)|score|auc|similar|distance')
VOCAB = {'pass', 'fail', 'passed', 'failed', 'ok', 'null', 'n/a', 'na', 'not_computed', 'not computed', 'skipped', 'count', 'structural-check', 'none', 'not_applicable', 'not applicable',
         'train', 'val', 'cal', 'test', 'count_only', 'counts_only'}
STATUS_STR_RE = re.compile(r'^(not[_ ]computed|not[_ ]selected|not[_ ]applicable|computed_count_only)')
NONTEST_CTX_KEYS = re.compile(r'hygiene|policy')           # e.g. 'test_hygiene': an access-hygiene block ABOUT test, not test data (its children are still scanned)
FREE_TEXT_KEYS = re.compile(r'note|reason|comment|descr|message|why|rule|policy|text|basis|explanation')


def scan_test_fields(obj, path=(), in_test=False, out=None):
    out = [] if out is None else out
    if isinstance(obj, dict):
        marker = in_test or any(nk(k) in ('split', 'partition', 'subset', 'bolme') and isinstance(v, str) and v.lower() == 'test' for k, v in obj.items())
        for k, v in obj.items():
            kt = marker or (bool(TEST_RE.search(str(k).lower())) and not NONTEST_CTX_KEYS.search(str(k).lower()))
            scan_test_fields(v, path + (k,), kt, out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj): scan_test_fields(v, path + (i,), in_test, out)
    elif in_test:
        last = next((str(x) for x in reversed(path) if isinstance(x, str)), '')
        pstr = '/'.join(map(str, path)); ln = nk(last)
        if obj is None or isinstance(obj, bool): return out
        if isinstance(obj, float): out.append((pstr, 'float (statistic) under test')); return out
        if isinstance(obj, int):
            if STATNAME_RE.search(ln): out.append((pstr, f'distance/statistic-named field under test: {last}'))
            return out
        if isinstance(obj, str):
            s = obj.strip().lower()
            if s in VOCAB or HEX64.match(s) or STATUS_STR_RE.match(s) or re.search(r'(/|\\|\.npz$|\.jsonl?$)', obj): return out
            # short prose notes (e.g. 'A-Z6: test icin mesafe hesaplanmaz'): allowed only if they carry no numeric value (decimals, exponents, 2+ digit runs, '=<digits>')
            txt = re.sub(r'A-Z\d+', '', obj)
            if re.search(r'[A-Za-z]{3}', txt) and len(obj) <= 160 and not re.search(r'\d+[.,]\d+|\de[-+]?\d|\d{2,}|=\s*-?\d', txt): return out
            if FREE_TEXT_KEYS.search(ln) and not re.search(r'\d+\.\d+|\de-\d', obj): return out
            out.append((pstr, f'unexpected string under test: {obj[:40]!r}'))
    return out


def scan_forbidden_keys(obj, path=(), out=None):
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_REPORT_KEYS and not (len(k) == 1 and isinstance(v, (dict, int, bool, str))): out.append(('/'.join(map(str, path + (k,))), f'forbidden measurement/derived-state key {k!r}'))
            scan_forbidden_keys(v, path + (k,), out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj): scan_forbidden_keys(v, path + (i,), out)
    return out


def scan_test_keys_stat_named(obj, path=(), out=None):
    """A test-related KEY NAME that is itself a distance/statistic field (e.g. 'test_nn_distance', 'test_threshold') with any non-null value."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            if TEST_RE.search(str(k).lower()) and STATNAME_RE.search(nk(k)) and v is not None and not (isinstance(v, bool) and not (v and 'comput' in nk(k))): out.append(('/'.join(map(str, path + (k,))), f'test-related distance/statistic field {k!r}'))
            scan_test_keys_stat_named(v, path + (k,), out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj): scan_test_keys_stat_named(v, path + (i,), out)
    return out


def audit_report_hygiene(report):
    viol = scan_test_fields(report) + scan_test_keys_stat_named(report) + scan_forbidden_keys(report)
    seen = set(); uniq = []
    for p, why in viol:
        if (p, why) not in seen: seen.add((p, why)); uniq.append(dict(path=p, why=why))
    return dict(status='FAIL' if uniq else 'PASS', violations=uniq)


def audit_exporter_access_log(leak, G, AL):
    res = dict(status='PASS', n_entries=0, violations=[], warnings=[], role_split_counts={})
    p = os.path.join(leak, 'access_log.jsonl')
    if not os.path.exists(p): res['status'] = 'FAIL'; res['violations'].append('access_log.jsonl missing'); return res
    AL.log(p, 'structural-check', 'mixed')
    with open(p, encoding='utf-8') as f: ents = [json.loads(l) for l in f if l.strip()]
    res['n_entries'] = len(ents)
    if not ents: res['status'] = 'FAIL'; res['violations'].append('access_log.jsonl empty')
    for i, e in enumerate(ents):
        path = str(e.get('path', '')); role = e.get('role'); sp = e.get('split'); base = os.path.basename(path)
        key = f'{role}/{sp}'; res['role_split_counts'][key] = res['role_split_counts'].get(key, 0) + 1
        if role is None: res['violations'].append(dict(entry=i, path=path, why='entry without role')); continue
        m = re.search(r'_g(\d+)\.(?:npz|jsonl)$', base); inferred = G[int(m.group(1))]['split'] if m and int(m.group(1)) in G else None
        if inferred and sp and sp != inferred: res['violations'].append(dict(entry=i, path=path, why=f'split label {sp!r} != true split {inferred!r} of the file (mislabelled access)'))
        eff = inferred or (sp if sp in SPLITS else None)
        if eff == 'test' and role not in TEST_ROLES_OK: res['violations'].append(dict(entry=i, path=path, role=role, why=f'test file opened with role {role!r} (allowed: count, structural-check)'))
        elif eff == 'cal':
            if role == 'stat' and not GEN_INPUT_BASENAMES.match(base): res['violations'].append(dict(entry=i, path=path, role=role, why="cal file opened with role 'stat' (only generation inputs allowed)"))
            elif role not in TEST_ROLES_OK and role != 'stat': res['violations'].append(dict(entry=i, path=path, role=role, why=f'cal file opened with role {role!r}'))
        elif role == 'stat' and eff not in ('train', 'val', 'cal'):
            if eff is None and re.search(r'records_g\d+|graph_records', base): res['violations'].append(dict(entry=i, path=path, role=role, why="role 'stat' on a record file with no resolvable split"))
            elif eff is None: res['warnings'].append(dict(entry=i, path=path, why="role 'stat' with unresolved/mixed split on a shared file (cannot attribute rows)"))
        if role == 'stat' and eff == 'val': res['warnings'].append(dict(entry=i, path=path, why="role 'stat' on val (allowed; spec lists only train and cal generation inputs)"))
        if sp in ('test', 'cal') and role == 'export': res['violations'].append(dict(entry=i, path=path, why="role 'export' is not a Z1-a role"))
        shaq = e.get('sha256')
        if shaq and os.path.exists(path if os.path.isabs(path) else os.path.join(AL.root, *re.split(r'[\\/]', path))):
            fp = path if os.path.isabs(path) else os.path.join(AL.root, *re.split(r'[\\/]', path))
            if not AL.no_sha or not fp.endswith('.npz'):
                if sha_file(fp) != shaq: res['violations'].append(dict(entry=i, path=path, why='logged sha256 differs from disk'))
    if res['violations']: res['status'] = 'FAIL'
    return res


def audit_source_integrity(srcs, rec, repo):
    """Source files vs the S-a manifest's recorded SHAs (points_sha_main/ext, split_sha_main/ext) and records_index SHAs."""
    out = dict(status='PASS', notes=[], mismatches=[])
    try: m = jload(os.path.join(srcs['sa'], 'manifest.json'))
    except Exception: m = {}
    pts = srcs['points']
    claims = []
    if m.get('points_sha_main') and pts: claims.append(('points main', os.path.join(pts[0], 'points.json'), m['points_sha_main']))
    if m.get('points_sha_ext') and len(pts) > 1: claims.append(('points ext', os.path.join(pts[1], 'points.json'), m['points_sha_ext']))
    sf = srcs['split_files']
    if m.get('split_sha_main') and sf: claims.append(('split main', sf[0], m['split_sha_main']))
    if m.get('split_sha_ext') and len(sf) > 1: claims.append(('split ext', sf[1], m['split_sha_ext']))
    for lab, fp, sha in claims:
        if sha_file(fp) != sha: out['mismatches'].append(dict(what=lab, path=os.path.relpath(fp, repo), manifest=sha, disk=sha_file(fp)))
    if rec['sha_mismatch']: out['mismatches'].append(dict(what='records_index sha256 vs disk', n=rec['sha_mismatch']))
    if rec['missing_files']: out['mismatches'].append(dict(what='record files listed in records_index but missing', n=rec['missing_files']))
    out['notes'].append(f'{len(claims)} manifest-recorded SHAs checked')
    if out['mismatches']: out['status'] = 'FAIL'
    return out


FORMAT_ASSUMPTIONS = [
    'report.json: five check sections found by key aliases (case/punctuation-insensitive), searched BFS to depth 3: identity|identity_provenance|check1|1 ; near_duplicate(s)|check2 ; group_integrity|groups|check3 ; sb_vs_parent|derivative_parent|check4 ; provenance|pools|check5. A list of {"name"|"check"|"id": ...} dicts is also accepted.',
    'check 1 counts = number of distinct ids appearing in >=2 splits, as {key: {cross_split|matches|...: n}} or flat key_cross_split; keys op_id, record_id, seed_key, parent_record_id (parent_id optional).',
    'check 2: threshold (scalar), per split val/cal as sub-dict or flat: n_below, n, p_value (exact one-sided upper binomial tail, p0 = 0.01), fraction; test must be null/absent; optional standardization mean/std vectors (train, ddof as per --ddof, default 0, population std).',
    'check 2 conventions fixed by the auditor: anchors = points with event_type none; vector (alpha, lj..., pv...) with alpha/lj from the pre-registered split file, pv from points.json; Euclidean distance; train-only mean/std (zero std replaced by 1); train NN excludes same-group pairs; threshold = np.percentile(train cross-group NN distances, 1) linear; below = strict <; p-value = P(X >= k), X~Bin(n, 0.01). Alternative ddof/percentile conventions are listed in audit.json (alt_conventions) for reconciliation.',
    'check 3: groups per split as groups_per_split{split} or split sub-dict n_groups; multi-split group count; points per split optional.',
    'check 4: n_cross_split (S-b derivatives whose parent S-a record is in another split, stored npz parent_record_id), optional n_derivatives/n_parent_missing.',
    'check 5: any {path|file|name + sha256} dicts, {path: sha} maps or <x>_sha256 + <x>[_path] siblings in the check-5 section are verified against disk (repo root, then leak_dir); any key containing "split" holding a list of split names must not contain test (unless key starts with excluded/forbidden/not/never) and norm_train must list train only. Check 5 is UNVERIFIED if the section has no verifiable claim.',
    'access_log.jsonl: JSON lines with path, role, optional split (inferred from records_g<N>.npz / attack_log_g<N>.jsonl via the split files when absent; a wrong label is a failure), optional sha256 (compared with disk). Test: count/structural-check only; cal: count/structural-check, and stat only on points.json/split_assignment*/constants.json; stat on an unattributable shared file is a warning.',
    'manifest.json: files = {relative name: sha256} (or list of {path, sha256}) relative to leak_dir; other path+sha pairs anywhere in the manifest resolved against repo root then leak_dir; code_file/code_sha256 are not checked (exporter code is deliberately not read). Unlisted files are a warning.',
    'report hygiene: under any key path containing the token "test" (or a dict with split == "test"): only None/bool/int counts, vocabulary strings, hex SHAs or paths; floats and statistic/distance-named keys (even integer counts such as below-threshold counts) fail. Forbidden keys (th, V, pg, qg, slack_p, slack_q, h_true, z, x_hat, ...) fail anywhere.',
    'sources (auto-discovered, override with CLI): ieee14 points = runs/full_v1 + runs/full_v1_ext_<8hex>; ieee39 = runs/ieee39_full_v1 + runs/ieee39_full_v1_ext_<8hex>; split files = runs/full_v1/split_assignment.json + on_kayit/split_assignment_ext.json (ieee14), on_kayit/split_assignment_ieee39[_ext].json (ieee39); S-a/S-b dirs from the last on_kayit/analiz_kumesi_kilidi_<system>_ek_S{a,b}*.json run_dir; constants = S-a dir constants.json.',
    'S-b ids: record_id/family from attack_log.jsonl (combined file), seed_key/parent_record_id/topology_id from the S-b npz id keys only; S-a ids from the S-a npz id keys (records_index.jsonl has no ids).',
]


def run(a):
    leak = os.path.abspath(a.leak_dir); repo = os.path.abspath(a.repo_root); t0 = time.time(); _SHA.clear()
    if not os.path.isdir(leak): print(f'leak_dir not found: {leak}'); return None, 2
    session = hashlib.sha256(f'{time.time()}{os.getpid()}'.encode()).hexdigest()[:8]
    AL = AccessLog(session, repo, no_sha=a.no_source_sha)
    for fn_ in ('audit.json', 'audit_access_log.jsonl'):
        if os.path.exists(os.path.join(leak, fn_)) and not a.overwrite: print(f'refusing to overwrite existing {fn_} in {leak} (use --overwrite)'); return None, 2
    srcs = discover(a.system, repo, a)
    for k in ('sa', 'sb', 'constants'):
        if not srcs[k] or not os.path.exists(srcs[k]): print(f'source not found: {k} = {srcs[k]}'); return None, 2
    G, dup_ids, multi = load_group_tables(srcs, AL, [])
    gfilter = parse_groups(a.groups, G)
    const = load_constants(srcs, AL)
    points = load_points(srcs, G, AL)
    pt_groups_all = {r['group_id'] for r in points}
    if gfilter is not None: points = [r for r in points if r['group_id'] in gfilter]
    const_b = None
    cbp = os.path.join(srcs['sb'], 'constants.json')
    if os.path.exists(cbp):
        const_b = {int(k): v for k, v in jload(cbp)['group_splits'].items()}; AL.log(cbp, 'count', 'mixed', fields=['group_splits'])
    rec = load_records(srcs, G, AL, gfilter)
    rp = os.path.join(leak, 'report.json')
    report = jload(rp) if os.path.exists(rp) else None
    if report is not None: AL.log(rp, 'structural-check', 'mixed')
    secs = {}
    for n in range(1, 6): secs[n] = section_of(report, n) if report is not None else (None, MISSING)
    sp = lambda n: secs[n][1]
    checks = []
    c1 = run_check1(G, points, rec, sp(1), const); c1.section_path = '/'.join(map(str, secs[1][0] or ())) or None; checks.append(c1)
    ddof = a.ddof
    nd = near_dup(points, G, ddof, 0.01)
    c2 = run_check2(nd, sp(2), a.near_dup_alpha if a.near_dup_rule == 'binom' else None); c2.section_path = '/'.join(map(str, secs[2][0] or ())) or None; checks.append(c2)
    c3 = run_check3(G, dup_ids, multi, const, points, rec, srcs, gfilter, pt_groups_all, const_b); attach_check3_report(c3, sp(3), c3.recomputed); c3.section_path = '/'.join(map(str, secs[3][0] or ())) or None; checks.append(c3)
    c4 = run_check4(G, rec, sp(4), points); c4.section_path = '/'.join(map(str, secs[4][0] or ())) or None; checks.append(c4)
    s5 = sp(5)
    if isinstance(s5, dict) and isinstance(s5.get('items'), list):
        c5 = run_check5_items(s5['items'], repo, G, srcs, AL, a.system, '/'.join(map(str, secs[5][0] or ())))
        if isinstance(s5.get('contradictions'), list) and s5['contradictions']: c5.violate('report lists contradictions in check 5', len(s5['contradictions']))
    else: c5 = run_check5(s5, [repo, leak], AL, G)
    c5.section_path = '/'.join(map(str, secs[5][0] or ())) or None; checks.append(c5)
    if report is None:
        for c in checks: c.cmp.append(dict(name='report.json', auditor='present', exporter=None, report_path=None, status='missing_required'))
    for n, c in zip(range(1, 6), checks):
        if report is not None and secs[n][1] is MISSING:
            c.notes.append(f'no section for check {n} found in report.json');
    extra = {}
    extra['access_log'] = audit_exporter_access_log(leak, G, AL)
    extra['manifest'] = audit_manifest(leak, repo, AL)
    extra['report_hygiene'] = audit_report_hygiene(report) if report is not None else dict(status='FAIL', violations=[dict(path='report.json', why='missing')])
    extra['sources'] = audit_source_integrity(srcs, rec, repo)
    if report is not None and isinstance(report.get('system'), str) and report['system'] != a.system: extra['report_hygiene']['status'] = 'FAIL'; extra['report_hygiene']['violations'].append(dict(path='system', why=f"report system {report['system']!r} != --system {a.system}"))
    failed = [f'check{c.cid}_{c.name}' for c in checks if c.failed] + [k for k, v in extra.items() if v['status'] == 'FAIL']
    unver = [f'check{c.cid}_{c.name}: {u}' for c in checks for u in c.unverified]
    partial = gfilter is not None
    verdict = 'FAIL' if failed else ('UNVERIFIED' if unver else ('PASS_PARTIAL' if partial else 'PASS'))
    with open(__file__, 'rb') as f: code_sha = hashlib.sha256(f.read()).hexdigest()
    audit = dict(tool=VERSION, code_sha256=code_sha, system=a.system, session=session, leak_dir=AL.rel(leak), verdict=verdict, failed=failed, unverified=unver,
                 groups_subset=sorted(gfilter) if partial else None, elapsed_s=round(time.time() - t0, 1),
                 source_files=dict(points=[AL.rel(p) for p in srcs['points']], split_files=[AL.rel(p) for p in srcs['split_files']], sa=AL.rel(srcs['sa']), sb=AL.rel(srcs['sb']),
                              constants=AL.rel(srcs['constants']), locks=[AL.rel(p) for p in srcs['locks']], ddof=ddof),
                 checks=[c.result() for c in checks], **extra, format_assumptions=FORMAT_ASSUMPTIONS)
    with open(os.path.join(leak, 'audit.json'), 'w', encoding='utf-8') as f: json.dump(audit, f, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o), allow_nan=False)
    with open(os.path.join(leak, 'audit_access_log.jsonl'), 'w', encoding='utf-8') as f:
        for e in AL.buf: f.write(json.dumps(e) + '\n')
    return audit, (0 if verdict in ('PASS', 'PASS_PARTIAL') else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1-a leakage audit: independent auditor')
    ap.add_argument('leak_dir'); ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39'])
    ap.add_argument('--repo-root', default=PROJ); ap.add_argument('--groups', default=None, help='restrict S-a/S-b record-file scanning, e.g. 0,3,5-7 (verdict PASS_PARTIAL)')
    ap.add_argument('--points-dir', action='append'); ap.add_argument('--split-file', action='append'); ap.add_argument('--constants'); ap.add_argument('--sa-dir'); ap.add_argument('--sb-dir')
    ap.add_argument('--overwrite', action='store_true', help='replace an existing audit.json / audit_access_log.jsonl (default: refuse)')
    ap.add_argument('--near-dup-rule', default='none', choices=['none', 'binom'], help='binom: FAIL a split iff P(X>=k), X~Bin(n,0.01) < --near-dup-alpha (not user-confirmed; default none)')
    ap.add_argument('--near-dup-alpha', type=float, default=0.01)
    ap.add_argument('--ddof', type=int, default=0, choices=[0, 1]); ap.add_argument('--no-source-sha', action='store_true', help='skip SHA-256 of record npz files')
    a = ap.parse_args(argv)
    audit, code = run(a)
    if audit is not None:
        print(f"{VERSION} {a.system}: verdict {audit['verdict']}; failed={audit['failed']}; unverified={len(audit['unverified'])}; code_sha256={audit['code_sha256'][:12]}")
        for c in audit['checks']: print(f"  check{c['id']} {c['name']}: {c['status']}")
        for k in ('access_log', 'manifest', 'report_hygiene', 'sources'): print(f"  {k}: {audit[k]['status']}")
    return code


if __name__ == '__main__':
    sys.exit(main())
