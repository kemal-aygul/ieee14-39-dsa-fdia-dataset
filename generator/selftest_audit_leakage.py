# audit_leakage.py self-test: builds a SYNTHETIC repo tree (12 groups; points, split files, S-a/S-b npz + attack_log, locks) plus a FAKE exporter output
# (report.json, access_log.jsonl, manifest.json, norm_train.json) written in the format ASSUMED by the auditor (see audit.json format_assumptions).
# Shows (1) a correct export passes with 0 unverified, (2) each planted mutation is caught by the NAMED check.
# The fake exporter below is an independent plain-python implementation (loops, math.comb, own percentile); it imports nothing from generator/ except the sibling
# audit_leakage module (used only to run the auditor and its two guards). Writes only into a temporary work folder.
#   python selftest_audit_leakage.py [--workdir DIR] [--keep]       exit code 0: all expectations met
import os, sys, json, math, shutil, hashlib, tempfile, argparse, io, contextlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_leakage as al

V8 = 'abcdef01'
SPLIT = {0: 'train', 1: 'train', 2: 'train', 3: 'train', 4: 'val', 5: 'cal', 6: 'train', 7: 'train', 8: 'val', 9: 'cal', 10: 'test', 11: 'test'}
ND, NNOISE, FAMS = 4, 2, ['C1', 'C2-F']
NLJ, NPV = 3, 2
LEAK_REL = 'runs/ieee14_leakage_v1'


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def wjson(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: json.dump(o, f)
def P(root, rel): return os.path.join(root, *rel.split('/'))


# ------------------------------------------------------------------ synthetic sources
def build_sources(root, seed=7):
    rng = np.random.default_rng(seed); groups = {}
    for g in SPLIT:
        groups[g] = dict(group_id=g, band=g % 3, alpha=float(rng.uniform(0.8, 1.05)), lj=[round(float(x), 6) for x in rng.uniform(0.95, 1.05, NLJ)], split=SPLIT[g])
    pts = {0: [], 1: []}
    for g in SPLIT:
        for d in range(ND):
            pv = [float(x) for x in rng.uniform(0.5, 2.0, NPV)]
            base = dict(alpha=groups[g]['alpha'], lj=groups[g]['lj'], pv=pv, th=[0.1] * 3, V=[1.0] * 3, pg=[1.0], qg=[0.1], slack_p=0.5, slack_q=0.1, h_true=[0.0] * 4,
                        group_id=g, band=groups[g]['band'], split=SPLIT[g], dispatch_id=d, valid=True)
            anchor = dict(base, op_id=f'g{g}_d{d}', event_type='none')
            drift = dict(base, op_id=f'g{g}_d{d}_drift0', event_type='drift', parent_id=f'g{g}_d{d}')
            n1 = dict(base, op_id=f'g{g}_d{d}_n10', event_type='n1', parent_id=f'g{g}_d{d}', uline=3, event_branch='Line_4')
            pts[0 if g < 6 else 1] += [anchor, drift, n1]
    const = dict(NB=3, group_splits={str(g): SPLIT[g] for g in SPLIT}, group_band={str(g): groups[g]['band'] for g in SPLIT}, n_points=12 * len(SPLIT), n_groups=len(SPLIT), SIG=[1.0])
    wjson(P(root, 'runs/full_v1/points.json'), dict(points=pts[0])); wjson(P(root, f'runs/full_v1_ext_{V8}/points.json'), dict(points=pts[1]))
    wjson(P(root, 'runs/full_v1/split_assignment.json'), [groups[g] for g in range(6)]); wjson(P(root, 'on_kayit/split_assignment_ext.json'), [groups[g] for g in range(6, 12)])
    wjson(P(root, f'runs/static_a_{V8}/constants.json'), const)
    for x, d in (('Sa', f'runs/static_a_{V8}'), ('Sb', f'runs/static_b_{V8}')): wjson(P(root, f'on_kayit/analiz_kumesi_kilidi_ieee14_ek_{x}.json'), dict(run_dir=d))
    ia, ib, log = [], [], []
    for g in SPLIT:
        ra, rb = dict(record_id=[], op_id=[], group_id=[], split=[], seed_key=[], topology_id=[], attack_family=[], parent_record_id=[]), None
        rb = {k: [] for k in ra}
        for d in range(ND):
            for n in range(NNOISE):
                op = f'g{g}_d{d}'; rid = f'a:{op}:{n}'
                for k, v in (('record_id', rid), ('op_id', op), ('group_id', g), ('split', SPLIT[g]), ('seed_key', f'[30, {g}, {d}, 0, {n}]'), ('topology_id', 'base'), ('attack_family', 'clean')): ra[k].append(v)
                for fi, fam in enumerate(FAMS):
                    brid = f'b:{op}:{n}:{fam}'
                    for k, v in (('record_id', brid), ('op_id', op), ('group_id', g), ('split', SPLIT[g]), ('seed_key', f'[31, {fi + 1}, {g}, {d}, {n}]'), ('topology_id', 'base'), ('attack_family', fam), ('parent_record_id', rid)): rb[k].append(v)
                    log.append(dict(record_id=brid, family=fam, feasible=1, target_magnitude=1.5, target_buses=[1], access_rtus=[]))
        for stage, rr, lst, d_ in (('a', ra, ia, f'runs/static_a_{V8}'), ('b', rb, ib, f'runs/static_b_{V8}')):
            if stage == 'a': rr = {k: v for k, v in rr.items() if k != 'parent_record_id'}
            arrs = {k: np.array(v) for k, v in rr.items()}; arrs['z'] = rng.normal(size=(len(rr['record_id']), 5)); arrs['x_hat'] = rng.normal(size=(len(rr['record_id']), 3))
            fp = P(root, f'{d_}/records_g{g}.npz'); os.makedirs(os.path.dirname(fp), exist_ok=True); np.savez(fp, **arrs)
            lst.append(dict(stage=stage, group_id=g, split=SPLIT[g], file=f'records_g{g}.npz', n=len(rr['record_id']), sha256=sha(fp)))
    for stage, lst in (('a', ia), ('b', ib)):
        with open(P(root, f'runs/static_{stage}_{V8}/records_index.jsonl'), 'w') as f:
            for r in lst: f.write(json.dumps(r) + '\n')
    with open(P(root, f'runs/static_b_{V8}/attack_log.jsonl'), 'w') as f:
        for r in log: f.write(json.dumps(r) + '\n')
    write_sa_manifest(root)
    return groups, pts


def write_sa_manifest(root):
    wjson(P(root, f'runs/static_a_{V8}/manifest.json'), dict(points_sha_main=sha(P(root, 'runs/full_v1/points.json')), points_sha_ext=sha(P(root, f'runs/full_v1_ext_{V8}/points.json')),
                                                         split_sha_main=sha(P(root, 'runs/full_v1/split_assignment.json')), split_sha_ext=sha(P(root, 'on_kayit/split_assignment_ext.json'))))


# ------------------------------------------------------------------ FAKE exporter (plain python, independent of the auditor)
def pct_linear(vals, q):
    s = sorted(vals); pos = q / 100 * (len(s) - 1); lo = int(math.floor(pos)); hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def fake_export(root, groups, pts):
    leak = P(root, LEAK_REL); os.makedirs(leak, exist_ok=True)
    anchors = {s: [] for s in ('train', 'val', 'cal')}
    for p in pts[0] + pts[1]:
        if p['event_type'] == 'none' and p['split'] != 'test': anchors[p['split']].append((p['group_id'], [p['alpha']] + p['lj'] + p['pv']))
    tr = anchors['train']; dim = len(tr[0][1]); n = len(tr)
    mean = [sum(v[i] for _, v in tr) / n for i in range(dim)]; std = [math.sqrt(sum((v[i] - mean[i]) ** 2 for _, v in tr) / n) for i in range(dim)]
    z = lambda v: [(v[i] - mean[i]) / std[i] for i in range(dim)]
    dist = lambda a, b: math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
    Ztr = [(g, z(v)) for g, v in tr]
    nn_tr = [min(dist(a, b) for g2, b in Ztr if g2 != g) for g, a in Ztr]
    thr = pct_linear(nn_tr, 1.0)
    def below(s):
        d = [min(dist(z(v), b) for _, b in Ztr) for _, v in anchors[s]]; k = sum(1 for x in d if x < thr); m = len(d)
        pv = sum(math.comb(m, i) * 0.01 ** i * 0.99 ** (m - i) for i in range(k, m + 1)) if k > 0 else 1.0
        return dict(n=m, n_below=k, fraction_below=k / m, p_value=pv)
    gps = {s: sum(1 for g in groups if groups[g]['split'] == s) for s in ('train', 'val', 'cal', 'test')}
    n_der = sum(ND * NNOISE * len(FAMS) for _ in groups)
    ppath = ['runs/full_v1/points.json', f'runs/full_v1_ext_{V8}/points.json']
    wjson(os.path.join(leak, 'norm_train.json'), dict(mean=mean, std=std))
    n_test_anch = sum(1 for p in pts[0] + pts[1] if p['event_type'] == 'none' and p['split'] == 'test')
    SP = ('train', 'val', 'cal', 'test'); bys = lambda per_group: {sp: per_group * gps[sp] for sp in SP}
    nA = ND * NNOISE; nB = nA * len(FAMS); nEv = 2 * ND; ng = len(groups)
    zero4 = lambda: {sp: 0 for sp in SP}
    def side(v):
        return dict(n=v['n'], n_below=v['n_below'], fraction_below=v['fraction_below'], p_value=v['p_value'], pass_=bool(v['p_value'] >= 0.01))
    vb, cb = below('val'), below('cal')
    rep = dict(system='ieee14', schema='leakage_audit/1', all_pass=True, checks=dict(
        check1=dict(families=dict(op_id=dict(n_cross_split=0, n_keys=ng * 3 * ND), parent_record_id=dict(n_cross_split=0, n_keys=ng * nA), points_parent_id=dict(n_cross_split=0, n_keys=ng * ND),
                                  record_id=dict(n_cross_split=0, n_keys=ng * (nA + nB)), seed_key=dict(n_cross_split=0, n_keys=ng * (nA + nB))),
                    attack_log_vs_records=dict(attack_log_group_not_in_constants=0, in_log_not_in_npz=0, in_npz_not_in_log=0, n_attack_log_duplicate_ids=0, n_attack_log_ids=ng * nB,
                                               n_attack_log_lines_all_groups=ng * nB, n_records_b_npz=ng * nB),
                    duplicates_within_same_key_family=dict(op_id_points=0, record_id_a=0, record_id_b=0, seed_key_a=0, seed_key_b=0),
                    rows_by_split=dict(a=bys(nA), b=bys(nB), points=bys(3 * ND)), pass_=True),
        check2=dict(anchors_by_split={sp: (len(anchors[sp]) if sp != 'test' else n_test_anch) for sp in SP}, n_train_anchors=n, threshold=thr, pass_=bool(vb['p_value'] >= 0.01 and cb['p_value'] >= 0.01),
                    params=dict(expected_rate=0.01, standardize='train only (ddof=0)', threshold_pctl=1.0, test='A-Z6: test icin mesafe hesaplanmaz'),
                    splits=dict(val=side(vb), cal=side(cb)), test=dict(n_anchors_counted=n_test_anch, status='not_computed_A-Z6'),
                    train_in_sample=dict(n=n, n_below=sum(1 for x in nn_tr if x < thr), frac=sum(1 for x in nn_tr if x < thr) / n)),
        check3=dict(groups_by_split=gps, groups_checked=ng, groups_in_multiple_split_file_entries=0, groups_with_authority_label_conflict=0, groups_with_rows_in_other_split=0,
                    points_groups_not_in_split_files=0, pass_=True,
                    row_mismatch_counts=dict(attack_log_split_ne_group=0, points_opid_group_mismatch=0, points_split_ne_group=0, records_a_groupid_ne_file_group=0, records_a_id_group_mismatch=0,
                                             records_a_split_ne_group=0, records_b_groupid_ne_file_group=0, records_b_id_group_mismatch=0, records_b_split_ne_group=0),
                    info_only=dict(alpha_lj_mismatch=0, alpha_lj_points_vs_split_file_compared=sum(1 for g in groups if groups[g]['split'] != 'test'), band_mismatch_groups=0, groups_without_points=0)),
        check4=dict(counts=dict(n_cross_group=0, n_cross_split=0, n_derivatives=ng * nB, n_event_cross_group=0, n_event_cross_split=0, n_event_parent_missing=0, n_event_points=ng * nEv,
                                n_parent_id_pattern_mismatch=0, n_parent_missing=0),
                    counts_by_derivative_split={sp: dict(cross_group=0, cross_split=0, n_derivatives=nB * gps[sp], parent_missing=0) for sp in SP},
                    event_counts_by_split={sp: dict(cross_group=0, cross_split=0, n_event_points=nEv * gps[sp], parent_missing=0) for sp in SP},
                    points_events=dict(n_event_points=ng * nEv, parent_group_mismatch=0, parent_missing=0, parent_split_mismatch=0),
                    sb_derivatives=dict(n_derivatives=ng * nB, parent_group_mismatch=0, parent_id_pattern_mismatch=0, parent_missing=0, parent_split_mismatch=0),
                    info_only=dict(topology_id_differs_from_parent=0), pass_=True),
        check5=dict(sources=[dict(path=p, sha256=sha(P(root, p))) for p in ppath],
                    pools=dict(magnitude_pool=dict(splits_used=['train', 'val', 'cal'], excluded_splits=['test'], note='S-K3: test excluded'),
                               norm_train=dict(path=f'{LEAK_REL}/norm_train.json', sha256=sha(os.path.join(leak, 'norm_train.json')), splits_used=['train'])))))
    wjson(os.path.join(leak, 'report.json'), rep)
    ents = []
    rel = lambda p: p
    for p in ppath:
        for s in ('train', 'val', 'cal'): ents.append(dict(path=p, sha256=sha(P(root, p)), role='stat', split=s))
        ents.append(dict(path=p, sha256=sha(P(root, p)), role='count', split='test'))
    for stage in ('a', 'b'):
        for g in SPLIT:
            fp = f'runs/static_{stage}_{V8}/records_g{g}.npz'
            ents.append(dict(path=fp, sha256=sha(P(root, fp)), role='count' if SPLIT[g] in ('test', 'cal') else 'stat', split=SPLIT[g]))
    with open(os.path.join(leak, 'access_log.jsonl'), 'w') as f:
        for e in ents: f.write(json.dumps(e) + '\n')
    write_manifest(root)


def write_manifest(root):
    leak = P(root, LEAK_REL)
    wjson(os.path.join(leak, 'manifest.json'), dict(system='ieee14', files={fn: sha(os.path.join(leak, fn)) for fn in ('report.json', 'access_log.jsonl', 'norm_train.json')},
                                                   sources={p: sha(P(root, p)) for p in ('runs/full_v1/points.json', f'runs/full_v1_ext_{V8}/points.json')}, access_log_entries=0))


# ------------------------------------------------------------------ mutations
def edit_report(root, fn, resync=True):
    p = os.path.join(P(root, LEAK_REL), 'report.json'); r = json.load(open(p)); fn(r); wjson(p, r)
    if resync: write_manifest(root)


def edit_access(root, fn, resync=True):
    p = os.path.join(P(root, LEAK_REL), 'access_log.jsonl'); L = [json.loads(l) for l in open(p)]; fn(L)
    with open(p, 'w') as f:
        for e in L: f.write(json.dumps(e) + '\n')
    if resync: write_manifest(root)


def edit_npz(root, stage, g, fn):
    d = f'runs/static_{stage}_{V8}'; fp = P(root, f'{d}/records_g{g}.npz')
    with np.load(fp, allow_pickle=False) as z: arrs = {k: (z[k].astype('<U64') if z[k].dtype.kind == 'U' else z[k].copy()) for k in z.files}
    fn(arrs); np.savez(fp, **arrs)
    ip = P(root, f'{d}/records_index.jsonl'); rows = [json.loads(l) for l in open(ip)]
    for r in rows:
        if r['group_id'] == g: r['sha256'] = sha(fp)
    with open(ip, 'w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')


def m_seed_leak(root): edit_npz(root, 'a', 0, lambda a: a['seed_key'].__setitem__(0, '[30, 10, 0, 0, 0]'))                       # train record carries a test seed_key
def m_record_leak(root): edit_npz(root, 'a', 1, lambda a: a['record_id'].__setitem__(0, 'a:g11_d0:0'))                           # train record_id == a test record_id
def m_threshold(root): edit_report(root, lambda r: r['checks']['check2'].__setitem__('threshold', r['checks']['check2']['threshold'] * 1.001))
def m_val_count(root): edit_report(root, lambda r: r['checks']['check2']['splits']['val'].__setitem__('n_below', r['checks']['check2']['splits']['val']['n_below'] + 1))
def m_test_dist(root): edit_report(root, lambda r: r['checks']['check2'].__setitem__('test', dict(nn_distance=0.3172, n_anchors=8)))
def m_test_count_below(root): edit_report(root, lambda r: r['checks']['check2'].__setitem__('test', dict(n_below_threshold=1)))
def m_test_stat(root): edit_access(root, lambda L: L.append(dict(path=f'runs/static_b_{V8}/records_g10.npz', sha256=sha(P(root, f'runs/static_b_{V8}/records_g10.npz')), role='stat', split='test')))
def m_mislabel(root): edit_access(root, lambda L: L.append(dict(path=f'runs/static_a_{V8}/records_g11.npz', sha256=sha(P(root, f'runs/static_a_{V8}/records_g11.npz')), role='stat', split='train')))
def m_cal_stat_records(root): edit_access(root, lambda L: L.append(dict(path=f'runs/static_a_{V8}/records_g5.npz', role='stat', split='cal')))
def m_deriv_split(root): edit_npz(root, 'b', 0, lambda a: a['parent_record_id'].__setitem__(0, 'a:g10_d0:0'))                      # derivative parent lives in a test group
def m_stale_manifest(root):
    p = os.path.join(P(root, LEAK_REL), 'report.json')
    with open(p, 'a') as f: f.write('\n ')                                                                                         # report changed after the manifest was written
def m_group_two_splits(root):
    p = P(root, 'on_kayit/split_assignment_ext.json'); d = json.load(open(p)); d.append(dict(d[4], split='train')); wjson(p, d); write_sa_manifest(root)   # group 10 listed as test and train
def m_pool_test(root): edit_report(root, lambda r: r['checks']['check5']['pools']['magnitude_pool'].__setitem__('splits_used', ['train', 'val', 'cal', 'test']))
def m_pool_sha(root): edit_report(root, lambda r: r['checks']['check5']['pools']['norm_train'].__setitem__('sha256', '0' * 63 + '1'))
def m_idread_test(root): edit_access(root, lambda L: L.append(dict(path=f'runs/static_b_{V8}/records_g10.npz', sha256=sha(P(root, f'runs/static_b_{V8}/records_g10.npz')), role='identity-read', split='test')))
def m_idread_cal(root): edit_access(root, lambda L: L.append(dict(path=f'runs/static_b_{V8}/records_g5.npz', sha256=sha(P(root, f'runs/static_b_{V8}/records_g5.npz')), role='identity-read', split='cal')))
def m_forbidden_key(root): edit_report(root, lambda r: r['checks']['check2'].__setitem__('slack_p', 0.5))

CHK = dict(c1='check1_identity_provenance', c2='check2_near_duplicates', c3='check3_group_integrity', c4='check4_sb_vs_parent_split', c5='check5_pool_statistic_provenance',
           acc='access_log', man='manifest', hyg='report_hygiene')
MUTS = [  # (label, function, expected check names that must be in `failed`, required-by-task)
    ('planted identity leak (seed_key train<-test)', m_seed_leak, ['c1'], True),
    ('wrong threshold', m_threshold, ['c2'], True),
    ('wrong val count', m_val_count, ['c2'], True),
    ('test distance field present (float)', m_test_dist, ['hyg'], True),
    ('test opened with role stat', m_test_stat, ['acc'], True),
    ('derivative (S-b parent) in a different split', m_deriv_split, ['c4'], True),
    ('stale manifest SHA', m_stale_manifest, ['man'], True),
    ('extra: planted record_id leak', m_record_leak, ['c1'], False),
    ('extra: test below-threshold COUNT field', m_test_count_below, ['hyg'], False),
    ('extra: test file access mislabelled as train', m_mislabel, ['acc'], False),
    ('extra: cal record file opened with role stat', m_cal_stat_records, ['acc'], False),
    ('extra: group listed in two splits', m_group_two_splits, ['c3'], False),
    ('extra: pool claims to use test split', m_pool_test, ['c5'], False),
    ('extra: wrong claimed pool SHA', m_pool_sha, ['c5'], False),
    ('extra: forbidden measurement key in report', m_forbidden_key, ['hyg'], False),
    ('extra: role identity-read on a test file', m_idread_test, ['acc'], False),
    ('extra: role identity-read on a cal file', m_idread_cal, ['acc'], False),
]


def run_auditor(root, extra=(), clean=True):
    buf = io.StringIO()
    if clean:
        for fn in ('audit.json', 'audit_access_log.jsonl'):
            fp = os.path.join(P(root, LEAK_REL), fn)
            if os.path.exists(fp): os.remove(fp)
    with contextlib.redirect_stdout(buf): code = al.main([P(root, LEAK_REL), '--system', 'ieee14', '--repo-root', root, *extra])
    if not os.path.exists(os.path.join(P(root, LEAK_REL), 'audit.json')): return code, dict(verdict='NO_OUTPUT', failed=[], unverified=[], checks=[]), buf.getvalue()
    return code, json.load(open(os.path.join(P(root, LEAK_REL), 'audit.json'))), buf.getvalue()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workdir'); ap.add_argument('--keep', action='store_true'); a = ap.parse_args()
    work = a.workdir or tempfile.mkdtemp(prefix='selftest_leak_'); os.makedirs(work, exist_ok=True)
    base = os.path.join(work, 'base'); shutil.rmtree(base, ignore_errors=True)
    groups, pts = build_sources(base); fake_export(base, groups, pts)
    ok = True; lines = []
    # guards
    try: al.load_npz_keys(P(base, f'runs/static_a_{V8}/records_g0.npz'), ['z']); g1 = False
    except RuntimeError: g1 = True
    try: al.AccessLog('x', base).log(P(base, f'runs/static_a_{V8}/records_g10.npz'), 'stat', 'test'); g2 = False
    except RuntimeError: g2 = True
    try: al.AccessLog('x', base).log(P(base, f'runs/static_a_{V8}/records_g5.npz'), 'stat', 'cal'); g3 = False
    except RuntimeError: g3 = True
    lines.append(f"guard: npz key 'z' refused: {g1}; test+stat refused: {g2}; cal record file+stat refused: {g3}"); ok &= g1 and g2 and g3
    # correct export
    code, au, _ = run_auditor(base)
    good = code == 0 and au['verdict'] == 'PASS' and not au['failed'] and not au['unverified']
    lines.append(f"correct export: exit {code}, verdict {au['verdict']}, failed {au['failed']}, unverified {au['unverified']}  -> {'OK' if good else 'UNEXPECTED'}"); ok &= good
    if not good: lines.append(json.dumps([c for c in au['checks'] if c['status'] != 'PASS'], indent=1)[:4000])
    cmp_n = sum(len(c['comparisons']) for c in au['checks']); lines.append(f"  comparisons made against the fake report: {cmp_n}; auditor code_sha256 {au['code_sha256']}")
    tcheck = [e for e in open(os.path.join(P(base, LEAK_REL), 'audit_access_log.jsonl'))]
    bad_roles = [json.loads(e) for e in tcheck if json.loads(e)['split'] == 'test' and json.loads(e)['role'] not in ('count', 'structural-check')]
    lines.append(f"  audit_access_log: {len(tcheck)} entries; test entries with non count/structural role: {len(bad_roles)}"); ok &= not bad_roles
    # role identity-read is accepted for train/val only (negative control: must still PASS)
    d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
    edit_access(d, lambda L: L.append(dict(path=f'runs/static_b_{V8}/records_g0.npz', sha256=sha(P(d, f'runs/static_b_{V8}/records_g0.npz')), role='identity-read', split='train')))
    code, au, _ = run_auditor(d); okc = code == 0 and not au['failed']
    lines.append(f"control: identity-read on a train file -> exit {code}, failed {au['failed']} -> {'OK' if okc else 'UNEXPECTED'}"); ok &= okc
    # report-hygiene unit cases in the exporter's real-style layout (prose notes, status strings, test_hygiene block, stage keys a/b)
    good_rep = dict(checks=dict(check1=dict(rows_by_split=dict(a=dict(test=0, train=8), b=dict(test=0, train=9)), families=dict(op_id=dict(n_cross_split=0))),
                                check2=dict(params=dict(test='A-Z6: test icin mesafe hesaplanmaz'), test=dict(n_anchors_counted=0, status='not_computed_A-Z6'), threshold=2.39, splits=dict(val=dict(n=0, status='not_selected')))),
                    test_hygiene=dict(test_distance_computed=False, npz_keys_ever_requested=['record_id', 'seed_key'], test_cal_record_files_opened_with_roles=[]))
    def hyg(fn):
        r = json.loads(json.dumps(good_rep)); fn(r); return al.audit_report_hygiene(r)['status']
    cases = [('real-style report passes', lambda r: None, 'PASS'),
             ('float under test fails', lambda r: r['checks']['check2']['test'].__setitem__('mean', 0.3), 'FAIL'),
             ('numeric string under test fails', lambda r: r['checks']['check2']['test'].__setitem__('status', 'dist=0.31'), 'FAIL'),
             ('test_distance_computed true fails', lambda r: r['test_hygiene'].__setitem__('test_distance_computed', True), 'FAIL'),
             ('array under key a (measurement) fails', lambda r: r['checks']['check1'].__setitem__('a', [0.1, 0.2]), 'FAIL'),
             ('integer below-count under test fails', lambda r: r['checks']['check2']['test'].__setitem__('n_below', 2), 'FAIL')]
    for lab, fn, exp_ in cases:
        got = hyg(fn); c_ok = got == exp_; ok &= c_ok; lines.append(f"hygiene unit: {lab}: {got} (expected {exp_}) -> {'OK' if c_ok else 'UNEXPECTED'}")
    # subset run (--groups train): val/cal/test groups not scanned; fake report written for the full set must still pass the train-restricted comparisons only where claimed
    # ---- B3: one mutation per published exporter count key (value + 1 in report.json, manifest resynced, pass_ left True) -> the owning check must fail
    def leaves(o, path=()):
        if isinstance(o, dict):
            for k, v in o.items(): yield from leaves(v, path + (k,))
        elif isinstance(o, (int, float)) and not isinstance(o, bool): yield path
    rpt = json.load(open(os.path.join(P(base, LEAK_REL), 'report.json')))
    keyed = []
    for ck, sub in (('check1', ('attack_log_vs_records', 'duplicates_within_same_key_family', 'rows_by_split', 'families')),
                    ('check3', ('row_mismatch_counts', 'info_only', 'groups_by_split')),
                    ('check4', ('counts', 'counts_by_derivative_split', 'event_counts_by_split', 'sb_derivatives', 'points_events', 'info_only'))):
        for lf in leaves({k: v for k, v in rpt['checks'][ck].items() if k in sub}): keyed.append((ck, lf))
    for ck, k in ('check3', ('groups_with_authority_label_conflict',)), ('check3', ('groups_with_rows_in_other_split',)), ('check3', ('points_groups_not_in_split_files',)), ('check3', ('groups_checked',)), ('check3', ('groups_in_multiple_split_file_entries',)):
        keyed.append((ck, k))
    miss = []; nk_ = 0
    for ck, lf in keyed:
        d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
        def bump(r, ck=ck, lf=lf):
            o = r['checks'][ck]
            for k in lf[:-1]: o = o[k]
            o[lf[-1]] = o[lf[-1]] + 1
        edit_report(d, bump); code, au, _ = run_auditor(d); nk_ += 1
        want = {'check1': CHK['c1'], 'check3': CHK['c3'], 'check4': CHK['c4']}[ck]
        if not (code == 1 and want in au['failed']): miss.append(f'{ck}.{"/".join(lf)} -> {au["failed"]}')
    lines.append(f"per-key count mutations (check1 {sum(1 for c, _ in keyed if c == 'check1')}, check3 {sum(1 for c, _ in keyed if c == 'check3')}, check4 {sum(1 for c, _ in keyed if c == 'check4')} keys; +1 each): {nk_ - len(miss)}/{nk_} caught by the owning check"
                 + ('' if not miss else '; MISSED: ' + '; '.join(miss)))
    ok &= not miss
    # ---- pass_ flags flipped with counts unchanged (check1/3/4): must be caught as mismatch of the claim vs the auditor's recomputation (pass is True in truth) -> flip to False
    for ck, want in (('check1', CHK['c1']), ('check3', CHK['c3']), ('check4', CHK['c4'])):
        d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
        edit_report(d, lambda r, ck=ck: r['checks'][ck].__setitem__('pass_', False)); code, au, _ = run_auditor(d)
        c_ok = code == 1 and want in au['failed']; ok &= c_ok; lines.append(f"mutation pass_ of {ck} claimed False while data are clean: failed {au['failed']} -> {'CAUGHT' if c_ok else 'MISSED'}")
    # ---- B1(b): exporter naming the below-threshold count 'k' instead of 'n_below' is parsed (control must PASS)
    d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
    def to_k(r):
        for sp in ('val', 'cal'): v = r['checks']['check2']['splits'][sp]; v['k'] = v.pop('n_below')
    edit_report(d, to_k); code, au, _ = run_auditor(d); c_ok = code == 0 and not au['unverified'] and not au['failed']; ok &= c_ok
    lines.append(f"control: below-threshold count reported as 'k' -> exit {code}, failed {au['failed']}, unverified {len(au['unverified'])} -> {'OK' if c_ok else 'UNEXPECTED'}")
    # ---- B4: decision rule parameter (--near-dup-rule binom): pass_ flags compared with p >= 0.01 per split
    d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
    code, au, _ = run_auditor(d, ['--near-dup-rule', 'binom']); c_ok = code == 0 and au['checks'][1]['recomputed']['decision_rule']['applied']; ok &= c_ok
    lines.append(f"rule binom control (pass_ flags consistent): exit {code}, verdict {au['verdict']} -> {'OK' if c_ok else 'UNEXPECTED'}")
    for lab, fn in (('splits.val.pass_ flipped', lambda r: r['checks']['check2']['splits']['val'].__setitem__('pass_', not r['checks']['check2']['splits']['val']['pass_'])),
                    ('check2.pass_ flipped', lambda r: r['checks']['check2'].__setitem__('pass_', not r['checks']['check2']['pass_']))):
        d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d); edit_report(d, fn)
        code, au, _ = run_auditor(d, ['--near-dup-rule', 'binom']); c_ok = code == 1 and CHK['c2'] in au['failed']; ok &= c_ok
        lines.append(f"rule binom mutation {lab}: failed {au['failed']} -> {'CAUGHT' if c_ok else 'MISSED'}")
    # rule semantics at the design sizes (exact binomial tail): val n=90 fails at k>=5, cal n=60 at k>=4
    from fractions import Fraction
    th = {n_: min(k_ for k_ in range(0, n_ + 1) if al.exact_binom_sf(k_, n_, Fraction(1, 100)) < 0.01) for n_ in (90, 60)}
    c_ok = th == {90: 5, 60: 4}; ok &= c_ok; lines.append(f"rule thresholds p<0.01: n=90 -> k>={th[90]}, n=60 -> k>={th[60]} (expected 5 and 4) -> {'OK' if c_ok else 'UNEXPECTED'}")
    # ---- non-blocking: overwrite refusal, explicit --sa-dir/--sb-dir, points.json key filtering keyed on the authority split
    d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
    code1, au1, _ = run_auditor(d, clean=False)                                   # base copy already holds audit.json -> must refuse
    c_ok = code1 == 2; ok &= c_ok; lines.append(f"existing audit.json is not overwritten without --overwrite: exit {code1} -> {'OK' if c_ok else 'UNEXPECTED'}")
    code2, au2, _ = run_auditor(d, ['--overwrite', '--sa-dir', P(d, f'runs/static_a_{V8}'), '--sb-dir', P(d, f'runs/static_b_{V8}')], clean=False)
    c_ok = code2 == 0 and au2['verdict'] == 'PASS'; ok &= c_ok; lines.append(f"explicit --sa-dir/--sb-dir + --overwrite: exit {code2}, verdict {au2['verdict']} -> {'OK' if c_ok else 'UNEXPECTED'}")
    d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
    pj = P(d, f'runs/full_v1_ext_{V8}/points.json'); jj = json.load(open(pj))
    for q in jj['points']:
        if q['group_id'] == 10: q['split'] = 'train'                             # row label lies; the authority (split file) says test
    wjson(pj, jj)
    class AA: pass
    srcs_ = dict(points=[P(d, 'runs/full_v1'), P(d, f'runs/full_v1_ext_{V8}')])
    Gt = {g: dict(split=SPLIT[g], band=g % 3, alpha=0.0, lj=[]) for g in SPLIT}
    rows = al.load_points(srcs_, Gt, al.AccessLog('t', d))
    leaked = [r for r in rows if r['group_id'] in (10, 11) and ('pv' in r or 'alpha' in r or 'lj' in r)]
    forb = [r for r in rows if any(k in r for k in ('th', 'V', 'pg', 'qg', 'slack_p', 'slack_q', 'h_true'))]
    c_ok = not leaked and not forb; ok &= c_ok
    lines.append(f"points.json hook: test-group vectors retained {len(leaked)} (row label forged to 'train'), derived-state keys retained {len(forb)} -> {'OK' if c_ok else 'UNEXPECTED'}")
    # mutations
    for label, fn, exp, req in MUTS:
        d = os.path.join(work, 'mut'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d)
        fn(d); code, au, _ = run_auditor(d)
        names = [CHK[e] for e in exp]; caught = code == 1 and all(n in au['failed'] for n in names)
        lines.append(f"mutation {'[task]' if req else '[extra]'} {label}: exit {code}, verdict {au['verdict']}, failed {au['failed']}; expected {names} -> {'CAUGHT' if caught else 'MISSED'}"); ok &= caught
    lines.append('SELFTEST ' + ('PASS' if ok else 'FAIL'))
    print('\n'.join(lines))
    with open(os.path.join(work, 'selftest_result.txt'), 'w', encoding='utf-8') as f: f.write('\n'.join(lines) + '\n')
    if not a.keep and not a.workdir: shutil.rmtree(work, ignore_errors=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
