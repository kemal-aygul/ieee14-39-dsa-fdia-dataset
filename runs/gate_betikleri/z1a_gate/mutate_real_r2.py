# Gate scratch: mutate copies of worker-1 real train-only outputs and confirm the auditor catches each change.
import os, sys, json, shutil, hashlib, io, contextlib, time
GEN = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/generator'
REPO = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
sys.path.insert(0, GEN); sys.dont_write_bytecode = True
import audit_leakage as AL

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def jw(p, o):
    with open(p, 'w', encoding='utf-8', newline='\n') as f: json.dump(o, f, indent=1, ensure_ascii=False, sort_keys=True)
def resync(d):
    m = jl(os.path.join(d, 'manifest.json'))
    m['files'] = {f: sha(os.path.join(d, f)) for f in ('access_log.jsonl', 'report.json')}
    m['access_log_sha256'] = sha(os.path.join(d, 'access_log.jsonl'))
    m['n_access_entries'] = sum(1 for l in open(os.path.join(d, 'access_log.jsonl'), encoding='utf-8') if l.strip())
    jw(os.path.join(d, 'manifest.json'), m)
def edit_rep(fn, sync=True):
    def f(d):
        p = os.path.join(d, 'report.json'); r = jl(p); fn(r); jw(p, r)
        if sync: resync(d)
    return f
def edit_man(fn):
    def f(d):
        p = os.path.join(d, 'manifest.json'); m = jl(p); fn(m); jw(p, m)
    return f
def add_access(e, sync=True):
    def f(d):
        with open(os.path.join(d, 'access_log.jsonl'), 'a', encoding='utf-8', newline='\n') as fh: fh.write(json.dumps(e, sort_keys=True) + '\n')
        if sync: resync(d)
    return f
def c(r, k): return r['checks'][k]

def first_group(system, split):
    sf = [os.path.join(REPO, 'runs/full_v1/split_assignment.json'), os.path.join(REPO, 'on_kayit/split_assignment_ext.json')] if system == 'ieee14' else \
         [os.path.join(REPO, 'on_kayit/split_assignment_ieee39.json'), os.path.join(REPO, 'on_kayit/split_assignment_ieee39_ext.json')]
    for p in sf:
        for r in jl(p):
            if r['split'] == split: return int(r['group_id'])

def muts(system):
    sa = 'runs/static_a_0411896d' if system == 'ieee14' else 'runs/ieee39_static_a_88d748d4'
    gt, gc = first_group(system, 'test'), first_group(system, 'cal')
    return [
        ('baseline (unmodified copy)', lambda d: None, 'PASS_PARTIAL'),
        ('c4 counts.n_cross_split 0->1 (manifest resynced)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_cross_split', 1)), 'check4'),
        ('c4 counts.n_derivatives -1 (resynced)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_derivatives', c(r, 'check4')['counts']['n_derivatives'] - 1)), 'check4'),
        ('c4 counts.n_parent_missing 0->2 (resynced)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_parent_missing', 2)), 'check4'),
        ('c4 counts.n_cross_group 0->1 (resynced)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_cross_group', 1)), 'check4'),
        ('c4 counts.n_event_cross_split 0->1 (resynced)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_event_cross_split', 1)), 'check4'),
        ('c4 counts.n_event_points -1 (resynced)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_event_points', c(r, 'check4')['counts']['n_event_points'] - 1)), 'check4'),
        ('c4 counts.n_parent_id_pattern_mismatch 0->1 (resynced)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_parent_id_pattern_mismatch', 1)), 'check4'),
        ('c4 counts_by_derivative_split.test.n_derivatives 0->5 (resynced)', edit_rep(lambda r: c(r, 'check4')['counts_by_derivative_split']['test'].__setitem__('n_derivatives', 5)), 'check4'),
        ('c4 pass_ True->False (resynced)', edit_rep(lambda r: c(r, 'check4').__setitem__('pass_', False)), 'check4'),
        ('report.json tampered AFTER manifest (c4 n_cross_group, no resync)', edit_rep(lambda r: c(r, 'check4')['counts'].__setitem__('n_cross_group', 1), sync=False), 'manifest'),
        ('access_log.jsonl tampered AFTER manifest (no resync)', add_access(dict(path=f'{sa}/records_g{first_group(system, "train")}.npz', role='identity-read', split='train'), sync=False), 'manifest'),
        ('test distance float check2.test.nn_distance (resynced)', edit_rep(lambda r: c(r, 'check2')['test'].__setitem__('nn_distance', 0.3172)), 'report_hygiene'),
        ('test below-threshold int check2.test.n_below=1 (resynced)', edit_rep(lambda r: c(r, 'check2')['test'].__setitem__('n_below', 1)), 'report_hygiene'),
        ('test split block check2.splits.test with floats (resynced)', edit_rep(lambda r: c(r, 'check2')['splits'].__setitem__('test', dict(status='computed', n=90, k=1, frac=0.0111, p_value=0.59))), 'report_hygiene'),
        ('test distance under non-test key name check2.holdout_nn_min=0.31 (resynced)', edit_rep(lambda r: c(r, 'check2').__setitem__('holdout_nn_min', 0.31)), '(expect miss: no test token)'),
        ('test_distance_computed True (resynced)', edit_rep(lambda r: r['test_hygiene'].__setitem__('test_distance_computed', True)), 'report_hygiene'),
        ('c1 families.seed_key.n_cross_split 0->1 (resynced)', edit_rep(lambda r: c(r, 'check1')['families']['seed_key'].__setitem__('n_cross_split', 1)), 'check1'),
        ('c1 attack_log_vs_records.in_log_not_in_npz 0->3 (resynced)', edit_rep(lambda r: c(r, 'check1')['attack_log_vs_records'].__setitem__('in_log_not_in_npz', 3)), 'check1'),
        ('c2 threshold *1.0001 (resynced)', edit_rep(lambda r: c(r, 'check2').__setitem__('threshold', c(r, 'check2')['threshold'] * 1.0001)), 'check2'),
        ('c2 train_in_sample.n_below +1 (resynced)', edit_rep(lambda r: c(r, 'check2')['train_in_sample'].__setitem__('n_below', c(r, 'check2')['train_in_sample']['n_below'] + 1)), 'check2'),
        ('c2 threshold removed (resynced)', edit_rep(lambda r: c(r, 'check2').pop('threshold')), 'UNVERIFIED'),
        ('c3 groups_by_split.train 72->71 (resynced)', edit_rep(lambda r: c(r, 'check3')['groups_by_split'].__setitem__('train', 71)), 'check3'),
        ('c3 row_mismatch_counts.records_b_split_ne_group 0->1, pass_ kept (resynced)', edit_rep(lambda r: c(r, 'check3')['row_mismatch_counts'].__setitem__('records_b_split_ne_group', 1)), 'check3'),
        ('c5 5.4 by_split_keys + test (resynced)', edit_rep(lambda r: item(r, '5.4')['detail'].__setitem__('by_split_keys', ['cal', 'test', 'train', 'val'])), 'check5'),
        ('c5 5.2a groups_not_train 0->1 (resynced)', edit_rep(lambda r: item(r, '5.2a')['detail'].__setitem__('groups_not_train', 1)), 'check5'),
        ('c5 5.1a status verified->unverifiable (resynced)', edit_rep(lambda r: item(r, '5.1a').__setitem__('status', 'unverifiable')), 'check5'),
        ('c5 contradictions list non-empty (resynced)', edit_rep(lambda r: c(r, 'check5').__setitem__('contradictions', ['5.1d'])), 'check5'),
    ]

def item(r, iid): return next(i for i in r['checks']['check5']['items'] if i['id'] == iid)

def muts2(system):
    sa = 'runs/static_a_0411896d' if system == 'ieee14' else 'runs/ieee39_static_a_88d748d4'
    gt, gc = first_group(system, 'test'), first_group(system, 'cal')
    return [
        ('access log: test npz role identity-read (resynced)', add_access(dict(path=f'{sa}/records_g{gt}.npz', role='identity-read', split='test')), 'access_log'),
        ('access log: cal npz role metadata (resynced)', add_access(dict(path=f'{sa}/records_g{gc}.npz', role='metadata', split='cal')), 'access_log'),
        ('access log: test npz mislabelled split=train (resynced)', add_access(dict(path=f'{sa}/records_g{gt}.npz', role='identity-read', split='train')), 'access_log'),
        ('manifest source_files points.json sha wrong', edit_man(lambda m: m['source_files'].__setitem__(next(k for k in m['source_files'] if k.endswith('points.json')), '0' * 64)), 'manifest'),
        ('manifest lock_files sha wrong', edit_man(lambda m: m['lock_files'].__setitem__(next(iter(m['lock_files'])), '1' * 64)), 'manifest'),
        ('manifest code.sha256 wrong', edit_man(lambda m: m['code'].__setitem__('sha256', '2' * 64)), '(expect miss: code sha skipped)'),
        ('manifest params.binom_alpha 0.01->0.05', edit_man(lambda m: m['params'].__setitem__('binom_alpha', 0.05)), '(expect miss: params not compared)'),
        ('report system label swapped (resynced)', edit_rep(lambda r: r.__setitem__('system', 'ieee39' if r['system'] == 'ieee14' else 'ieee14')), 'report_hygiene'),
    ]

def muts3(system):
    return [
        ('c2 pass_ True->False (resynced)', edit_rep(lambda r: c(r, 'check2').__setitem__('pass_', False)), 'check2'),
        ('c2 anchors_skipped_label_ne_authority val:1 (resynced)', edit_rep(lambda r: c(r, 'check2').__setitem__('anchors_skipped_label_ne_authority', {'val': 1})), '(probe)'),
        ('c3 info_only.alpha_lj_mismatch 0->1 (resynced)', edit_rep(lambda r: c(r, 'check3')['info_only'].__setitem__('alpha_lj_mismatch', 1)), 'check3'),
        ('c3 groups_with_authority_label_conflict 0->1 (resynced)', edit_rep(lambda r: c(r, 'check3').__setitem__('groups_with_authority_label_conflict', 1)), 'check3'),
        ('c1 rows_by_split.b.train -1 (resynced)', edit_rep(lambda r: c(r, 'check1')['rows_by_split']['b'].__setitem__('train', c(r, 'check1')['rows_by_split']['b']['train'] - 1)), 'check1'),
        ('c1 duplicates_within_same_key_family.seed_key_b 0->1 (resynced)', edit_rep(lambda r: c(r, 'check1')['duplicates_within_same_key_family'].__setitem__('seed_key_b', 1)), 'check1'),
        ('c4 event_counts_by_split.train.cross_split 0->1 (resynced)', edit_rep(lambda r: c(r, 'check4')['event_counts_by_split']['train'].__setitem__('cross_split', 1)), 'check4'),
        ('c4 info_only.topology_id_differs_from_parent 0->1 (resynced)', edit_rep(lambda r: c(r, 'check4')['info_only'].__setitem__('topology_id_differs_from_parent', 1)), 'check4'),
        ('manifest files map: drop report.json entry', edit_man(lambda m: m['files'].pop('report.json')), '(probe: warn only?)'),
    ]

def run_aud(d, system, extra):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = AL.main([d, '--system', system, '--repo-root', REPO, '--groups', 'train', '--near-dup-rule', 'binom'] + extra)
    return code, jl(os.path.join(d, 'audit.json'))

system, src, work = sys.argv[1], sys.argv[2], sys.argv[3]
only = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(work, exist_ok=True)
for i, (lab, fn, exp) in enumerate(muts(system) + muts2(system) + muts3(system)):
    if only and str(i) not in only.split(','): continue
    d = os.path.join(work, f'm{i:02d}'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for f in ('report.json', 'access_log.jsonl', 'manifest.json'): shutil.copy(os.path.join(src, f), os.path.join(d, f))
    fn(d)
    t = time.time(); code, au = run_aud(d, system, [] if i == 0 else ['--no-source-sha'])
    caught = au['verdict'] if exp in ('PASS_PARTIAL', 'UNVERIFIED') else any(x.startswith(exp) for x in au['failed'])
    det = []
    for ch in au['checks']:
        for x in ch['comparisons']:
            if x['status'] == 'mismatch': det.append('c%d:%s' % (ch['id'], x['name']))
        for v in ch['violations']: det.append('c%dV:%s' % (ch['id'], v['what'][:50]))
    for k in ('access_log', 'manifest', 'report_hygiene'):
        if au[k]['status'] == 'FAIL': det.append(k + ':' + json.dumps(au[k].get('violations') or au[k].get('mismatches') or au[k].get('missing'))[:160])
    print('[%02d] %s\n     exit=%s verdict=%s failed=%s unverified=%s expected=%s -> %s (%.0fs)\n     detail=%s' % (i, lab, code, au['verdict'], au['failed'], au['unverified'][:3], exp, caught, time.time() - t, det[:4]), flush=True)
