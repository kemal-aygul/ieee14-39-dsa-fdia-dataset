# write_lock_z1.py test harness. Runs ONLY in scratch roots outside the repo (built from copies of the 413e2711 real train outputs + a synthetic audit.json).
#   python test_write_lock_z1.py [--scratch DIR]        exit 0 iff all cases pass
import os, sys, json, shutil, subprocess, hashlib, time, copy, argparse
REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')).replace('\\', '/')
ap = argparse.ArgumentParser(); ap.add_argument('--scratch', default=None); A = ap.parse_args()
SCR = (A.scratch or os.environ.get('Z1_SCRATCH') or 'C:/Users/kemal/AppData/Local/Temp/claude/313f99077fce4cd0/e3212fb4-8708-4263-9995-5aab8b05e190/scratchpad').replace('\\', '/')
SC = f"{SCR}/wlz1_{time.strftime('%H%M%S')}"
assert not os.path.normcase(os.path.abspath(SC)).startswith(os.path.normcase(os.path.abspath(REPO))), 'scratch must be outside the repo'
W = f'{REPO}/generator/write_lock_z1.py'
SRC = {'ieee14': f'{REPO}/runs/leakage_codetest_413e2711/real_ieee14_train', 'ieee39': f'{REPO}/runs/leakage_codetest_413e2711/real_ieee39_train'}
CARD_SRC = f'{REPO}/plan_taslak/Z1A_KOSU_KARTI.md'; PLAN_SRC = f'{REPO}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8'), indent=1)
def tree_sig(d):
    out = {}
    for b, _, fs in os.walk(d):
        for f in fs: p = os.path.join(b, f); out[os.path.relpath(p, d)] = (os.path.getsize(p), os.path.getmtime(p))
    return out
REAL_ONK = tree_sig(f'{REPO}/on_kayit'); REAL_GEN = tree_sig(f'{REPO}/generator')
os.makedirs(SC, exist_ok=True)
res = []
FILES = ['report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl']

def synth_audit(root, system, g):
    leak_dir = os.path.relpath(g, root).replace(os.sep, '/')
    cmp2 = [dict(name=n, auditor=True, exporter=True, report_path=None, status='match') for n in ('rule.val.pass', 'rule.cal.pass', 'rule.check2.pass')]
    checks = [dict(id=i, name=n, status='PASS', violations=[], mismatches=[], unverified_required=[], comparisons=(cmp2 if i == 2 else []), notes=[],
                   recomputed=(dict(decision_rule=dict(applied=True, alpha=0.01, split_pass=dict(val=True, cal=True))) if i == 2 else {}))
              for i, n in ((1, 'identity_provenance'), (2, 'near_duplicates'), (3, 'group_integrity'), (4, 'sb_vs_parent_split'), (5, 'pool_statistic_provenance'))]
    return dict(tool='audit_leakage 1.0', code_sha256=sha(f'{root}/generator/audit_leakage.py'), system=system, session='synthetic-test', leak_dir=leak_dir, verdict='PASS', failed=[], unverified=[],
                groups_subset=None, checks=checks, access_log=dict(status='PASS'), manifest=dict(status='PASS'), report_hygiene=dict(status='PASS'), sources=dict(status='PASS'))

def write_audit(root, system, g, rel_paths=True, mutate=None):
    a = synth_audit(root, system, g)
    jd(a, f'{g}/audit.json')
    with open(f'{g}/audit_access_log.jsonl', 'w') as f:
        for fn in ('report.json', 'manifest.json', 'access_log.jsonl'):
            p = f'{g}/{fn}'; path = os.path.relpath(p, root).replace(os.sep, '/') if rel_paths else os.path.abspath(p).replace(os.sep, '/')
            f.write(json.dumps(dict(t='x', session='s', tool='audit_leakage 1.0', path=path, role='structural-check', split='mixed', sha256=sha(p))) + '\n')
        f.write(json.dumps(dict(t='x', tool='audit_leakage 1.0', path='generator/static_core.py', role='structural-check', sha256='0' * 64)) + '\n')   # klasör dışı: yok sayılmalı

def make_root(tag, system):
    root = f'{SC}/{tag}/root'
    for d in ('generator', 'on_kayit', 'plan_taslak'): os.makedirs(f'{root}/{d}')
    for f in ('leakage_audit.py', 'audit_leakage.py'): shutil.copy(f'{REPO}/generator/{f}', f'{root}/generator/{f}')
    shutil.copy(PLAN_SRC, f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'); shutil.copy(CARD_SRC, f'{root}/on_kayit/Z1A_KOSU_KARTI.md')
    g = f'{root}/runs/{system}_leakage_v1'; os.makedirs(g)
    for f in ('report.json', 'manifest.json', 'access_log.jsonl'): shutil.copy(f'{SRC[system]}/{f}', f'{g}/{f}')
    m = jl(f'{g}/manifest.json')
    m['code']['sha256'] = sha(f'{root}/generator/leakage_audit.py'); m['groups_spec'] = 'all'
    for rel in list(m['lock_files']): shutil.copy(f'{REPO}/{rel}', f'{root}/{rel}')
    keep = {}
    for rel, s in m['source_files'].items():
        p = f'{REPO}/{rel}'
        if os.path.getsize(p) < 1_000_000: os.makedirs(os.path.dirname(f'{root}/{rel}'), exist_ok=True); shutil.copy(p, f'{root}/{rel}'); keep[rel] = s
    m['source_files'] = keep
    jd(m, f'{g}/manifest.json')
    r = jl(f'{g}/report.json'); r['subset_run'] = False; r['groups_spec'] = 'all'; r['all_pass'] = True; jd(r, f'{g}/report.json')
    m = jl(f'{g}/manifest.json'); m['files']['report.json'] = sha(f'{g}/report.json'); m['files']['access_log.jsonl'] = sha(f'{g}/access_log.jsonl'); jd(m, f'{g}/manifest.json')
    return root, g

def build(tag, system, pre=None, post=None, rel_paths=True):
    """pre(g, root): modifies manifest/report etc. BEFORE audit files are written. post(g, root): modifies AFTER (audit already bound)."""
    root, g = make_root(tag, system)
    if pre: pre(g, root)
    write_audit(root, system, g, rel_paths)
    if post: post(g, root)
    return root, g

def run(root, g, system='ieee14', extra=(), card='on_kayit/Z1A_KOSU_KARTI.md', gate='scratch gate', decisions='scratch decisions', omit=(), ldir=None, package='Z1a', dir_=None):
    ldir = ldir or f'{root}/on_kayit_out'
    cmd = [sys.executable, '-I', '-X', 'utf8', W, '--package', package, '--system', system, '--dir', dir_ or g, '--lock-dir', ldir, '--root', root,
           '--open-item', 'oi-1', '--open-item', 'oi-2', *extra]
    if card is not None and 'card' not in omit: cmd += ['--card', card if os.path.isabs(card) else f'{root}/{card}']
    if 'gate' not in omit: cmd += ['--gate', gate]
    if 'decisions' not in omit: cmd += ['--decisions', decisions]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'))
    return r.returncode, (r.stdout + r.stderr).strip(), ldir

def wrote(ldir): return os.path.isdir(ldir) and any(not f.endswith('.tmp') and '.tmp' not in f for f in os.listdir(ldir))

def case(name, system, expect, pre=None, post=None, text=None, run_kw=None, rel_paths=True):
    root, g = build(name, system, pre, post, rel_paths)
    code, out, ldir = run(root, g, system, **(run_kw or {}))
    w = wrote(ldir)
    if expect == 'write': ok = code == 0 and w
    elif expect == 'dry': ok = code == 0 and not w and 'DRY' in out
    else: ok = code != 0 and not w and (text is None or text in out)
    res.append(dict(case=name, system=system, expected=expect, exit=code, wrote=w, ok=bool(ok), msg=(out.splitlines()[-1][:170] if out else '')))
    return root, g, ldir, out

# helpers for mutations
def aud(fn):
    def m_(g, root):
        a = jl(f'{g}/audit.json'); fn(a); jd(a, f'{g}/audit.json')
    return m_
def man(fn):
    def m_(g, root):
        m = jl(f'{g}/manifest.json'); fn(m); jd(m, f'{g}/manifest.json')
    return m_
def rewrite_log(fn):
    def m_(g, root):
        rows = [json.loads(l) for l in open(f'{g}/audit_access_log.jsonl') if l.strip()]; rows = fn(rows)
        open(f'{g}/audit_access_log.jsonl', 'w').write(''.join(json.dumps(r) + '\n' for r in rows))
    return m_
def c2(a): return [c for c in a['checks'] if c['id'] == 2][0]

# ------------------------------------------------------------------ positive writes
contents = {}
for s in ('ieee14', 'ieee39'):
    root, g, ldir, out = case(f'positive_{s}', s, 'write', run_kw=dict())
    run_ = [f for f in os.listdir(ldir)] if os.path.isdir(ldir) else []
    if run_:
        L = jl(f'{ldir}/{run_[0]}'); m = jl(f'{g}/manifest.json')
        exp = 'analiz_kumesi_kilidi_ieee14_ek_Z1a.json' if s == 'ieee14' else 'analiz_kumesi_kilidi_ieee39_ek_Z1a_88d748d4.json'
        contents[s] = L
        chk = dict(name_ok=run_ == [exp], files_all=sorted(L['files']) == sorted(FILES) and L['n_files'] == 5, files_sha=all(sha(f'{g}/{k}') == v for k, v in L['files'].items()),
                   exporter=L['exporter_code_sha256'] == sha(f'{root}/generator/leakage_audit.py') == m['code']['sha256'] and L['exporter_code_current_sha_matches'] is True,
                   auditor=L['auditor_code_sha256'] == sha(f'{root}/generator/audit_leakage.py') == jl(f'{g}/audit.json')['code_sha256'],
                   src_lock=L['source_files'] == m['source_files'] and L['lock_files'] == m['lock_files'] and all(sha(f'{root}/{k}') == v for k, v in {**L['source_files'], **L['lock_files']}.items()),
                   text=L['gate'] == 'scratch gate' and L['decisions'] == 'scratch decisions' and L['open_items'] == ['oi-1', 'oi-2'],
                   writer=L['writer'] == 'generator/write_lock_z1.py' and L['writer_sha256'] == sha(W),
                   plan=L['plan_file'] == 'plan_taslak/ZENGINLESTIRME_PLANI_Z1.md' and L['plan_sha256'] == sha(f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'),
                   card=L['card_file'] == 'on_kayit/Z1A_KOSU_KARTI.md' and L['card_sha256'] == sha(f'{root}/on_kayit/Z1A_KOSU_KARTI.md'),
                   head=L['package'] == 'Z1a' and L['system'] == s and L['dir'] == f'runs/{s}_leakage_v1' and L['source_v8'] == (None if s == 'ieee14' else '88d748d4'),
                   audit=L['audit_verdict'] == 'PASS' and L['audit_failed'] == [] and L['audit_unverified'] == [] and L['check2_alpha'] == 0.01 and L['check2_rule_applied'] is True,
                   printed_sha=sha(f'{ldir}/{run_[0]}') in out, no_tmp=not any('.tmp' in x for x in os.listdir(ldir)))
        res.append(dict(case=f'positive_content_{s}', ok=all(chk.values()), checks=chk, out_name=run_[0]))
# absolute audit-log paths + dry
case('positive_abs_logpaths_ieee14', 'ieee14', 'write', rel_paths=False)
case('dry_ieee14', 'ieee14', 'dry', run_kw=dict(extra=['--dry']))
case('dry_ieee39', 'ieee39', 'dry', run_kw=dict(extra=['--dry']))
# v8 from manifest present (and consistent)
case('positive_v8_in_manifest_ieee39', 'ieee39', 'write', pre=man(lambda m: m.__setitem__('source_v8', '88d748d4')))
case('refuse_v8_manifest_mismatch_ieee39', 'ieee39', 'refuse', pre=man(lambda m: m.__setitem__('source_v8', 'deadbeef')), text='source_v8')
def no_v8(m): m['source_files'] = {k: v for k, v in m['source_files'].items() if 'static_a_' not in k}
case('refuse_v8_underivable_ieee39', 'ieee39', 'refuse', pre=man(no_v8), text='source_v8')

# ------------------------------------------------------------------ audit.json refusals
for s in ('ieee14', 'ieee39'):
    case(f'refuse_pass_partial_{s}', s, 'refuse', post=aud(lambda a: a.__setitem__('verdict', 'PASS_PARTIAL')), text='PASS_PARTIAL')
case('refuse_fail_verdict', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('verdict', 'FAIL')), text="'FAIL'")
case('refuse_unverified_nonempty', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('unverified', ['check1: x'])), text='unverified')
case('refuse_failed_nonempty', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('failed', ['check3_x'])), text='failed')
case('refuse_groups_subset', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('groups_subset', [1, 2])), text='groups_subset')
case('refuse_auditor_code_sha_mismatch', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('code_sha256', '0' * 64)), text='audit_leakage.py')
def edit_auditor(g, root): open(f'{root}/generator/audit_leakage.py', 'a').write('\n# changed after audit\n')
case('refuse_auditor_changed_on_disk', 'ieee14', 'refuse', post=edit_auditor, text='audit_leakage.py')
case('refuse_audit_system_mismatch', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('system', 'ieee39')), text='sistemi')
case('refuse_audit_leakdir_other', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('leak_dir', 'runs/other_dir')), text='leak_dir')
case('refuse_check2_rule_not_applied', 'ieee14', 'refuse', post=aud(lambda a: c2(a)['recomputed']['decision_rule'].__setitem__('applied', False)), text='karar kuralı')
case('refuse_check2_alpha_005', 'ieee14', 'refuse', post=aud(lambda a: c2(a)['recomputed']['decision_rule'].__setitem__('alpha', 0.05)), text='alpha')
case('refuse_check2_rule_missing', 'ieee14', 'refuse', post=aud(lambda a: c2(a)['recomputed'].pop('decision_rule')), text='karar kuralı')
case('refuse_check2_split_pass_cal_missing', 'ieee14', 'refuse', post=aud(lambda a: c2(a)['recomputed']['decision_rule']['split_pass'].pop('cal')), text='split_pass')
case('refuse_check2_split_pass_false', 'ieee14', 'refuse', post=aud(lambda a: c2(a)['recomputed']['decision_rule']['split_pass'].__setitem__('val', False)), text='split_pass')
case('refuse_check_status_fail', 'ieee14', 'refuse', post=aud(lambda a: a['checks'][2].__setitem__('status', 'UNVERIFIED')), text='check3')
case('refuse_extra_section_fail', 'ieee14', 'refuse', post=aud(lambda a: a['report_hygiene'].__setitem__('status', 'FAIL')), text='report_hygiene')
case('refuse_audit_checks_missing', 'ieee14', 'refuse', post=aud(lambda a: a.__setitem__('checks', a['checks'][:4])), text='1..5')

# ------------------------------------------------------------------ folder content refusals
def add_extra(g, root): open(f'{g}/notes.txt', 'w').write('x')
case('refuse_extra_file', 'ieee14', 'refuse', post=add_extra, text='beklenmeyen')
def add_extra_pre(g, root): open(f'{g}/notes.txt', 'w').write('x')
case('refuse_extra_file_before_audit', 'ieee14', 'refuse', pre=add_extra_pre, text='beklenmeyen')
def add_sub(g, root): os.makedirs(f'{g}/sub')
case('refuse_subfolder', 'ieee14', 'refuse', post=add_sub, text='alt klasör')
case('refuse_missing_file', 'ieee14', 'refuse', post=lambda g, root: os.remove(f'{g}/access_log.jsonl'), text='yok')
def lock_inside(g, root): open(f'{g}/analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'w').write('{}')
case('refuse_lock_file_inside_dir', 'ieee14', 'refuse', post=lock_inside, text='beklenmeyen')

# ------------------------------------------------------------------ report.json
def tamper_report(g, root):
    r = jl(f'{g}/report.json'); r['n_groups_processed'] = 999; jd(r, f'{g}/report.json')
case('refuse_tampered_report', 'ieee14', 'refuse', post=tamper_report, text='report.json')
def report_fail_pre(g, root):
    r = jl(f'{g}/report.json'); r['all_pass'] = False; jd(r, f'{g}/report.json')
    m = jl(f'{g}/manifest.json'); m['files']['report.json'] = sha(f'{g}/report.json'); jd(m, f'{g}/manifest.json')
case('refuse_report_all_pass_false', 'ieee14', 'refuse', pre=report_fail_pre, text='all_pass')
def report_subset_pre(g, root):
    r = jl(f'{g}/report.json'); r['subset_run'] = True; jd(r, f'{g}/report.json')
    m = jl(f'{g}/manifest.json'); m['files']['report.json'] = sha(f'{g}/report.json'); jd(m, f'{g}/manifest.json')
case('refuse_report_subset_run', 'ieee14', 'refuse', pre=report_subset_pre, text='subset_run')
def report_sys_pre(g, root):
    r = jl(f'{g}/report.json'); r['system'] = 'ieee39'; jd(r, f'{g}/report.json')
    m = jl(f'{g}/manifest.json'); m['files']['report.json'] = sha(f'{g}/report.json'); jd(m, f'{g}/manifest.json')
case('refuse_report_system_mismatch', 'ieee14', 'refuse', pre=report_sys_pre, text='sistemi')
def tamper_access_log(g, root): open(f'{g}/access_log.jsonl', 'a').write('\n')
case('refuse_tampered_access_log', 'ieee14', 'refuse', post=tamper_access_log, text='access_log.jsonl')

# ------------------------------------------------------------------ manifest
case('refuse_exporter_code_sha_mismatch', 'ieee14', 'refuse', pre=man(lambda m: m['code'].__setitem__('sha256', '0' * 64)), text='leakage_audit.py')
def edit_exporter(g, root): open(f'{root}/generator/leakage_audit.py', 'a').write('\n# changed after export\n')
case('refuse_exporter_changed_on_disk', 'ieee14', 'refuse', post=edit_exporter, text='leakage_audit.py')
case('refuse_manifest_groups_spec_train', 'ieee14', 'refuse', pre=man(lambda m: m.__setitem__('groups_spec', 'train')), text='groups_spec')
case('refuse_manifest_files_wrong_keys', 'ieee14', 'refuse', pre=man(lambda m: m['files'].pop('access_log.jsonl')), text='files anahtarları')
case('refuse_manifest_files_sha_mismatch', 'ieee14', 'refuse', pre=man(lambda m: m['files'].__setitem__('report.json', '1' * 64)), text='files SHA')
case('refuse_manifest_access_log_sha_field', 'ieee14', 'refuse', pre=man(lambda m: m.__setitem__('access_log_sha256', '2' * 64)), text='access_log_sha256')
def src_mismatch(m):
    k = sorted(m['source_files'])[0]; m['source_files'][k] = '3' * 64
case('refuse_source_sha_mismatch', 'ieee14', 'refuse', pre=man(src_mismatch), text='source_files SHA')
case('refuse_source_sha_mismatch_ieee39', 'ieee39', 'refuse', pre=man(src_mismatch), text='source_files SHA')
def src_changed_disk(g, root):
    m = jl(f'{g}/manifest.json'); k = sorted(m['source_files'])[0]; open(f'{root}/{k}', 'ab').write(b' ')
case('refuse_source_file_changed_on_disk', 'ieee14', 'refuse', post=src_changed_disk, text='source_files SHA')
def src_missing(m): m['source_files']['runs/nonexistent/points.json'] = '4' * 64
case('refuse_source_file_missing', 'ieee14', 'refuse', pre=man(src_missing), text='diskte yok')
def src_traverse(m): m['source_files']['../outside.txt'] = '4' * 64
case('refuse_source_path_traversal', 'ieee14', 'refuse', pre=man(src_traverse), text='kök dışına')
case('refuse_source_files_empty', 'ieee14', 'refuse', pre=man(lambda m: m.__setitem__('source_files', {})), text='source_files')
def lock_mismatch(m): k = sorted(m['lock_files'])[0]; m['lock_files'][k] = '5' * 64
case('refuse_lock_sha_mismatch', 'ieee14', 'refuse', pre=man(lock_mismatch), text='lock_files SHA')
def lock_changed_disk(g, root):
    m = jl(f'{g}/manifest.json'); k = sorted(m['lock_files'])[0]; open(f'{root}/{k}', 'ab').write(b' ')
case('refuse_lock_file_changed_on_disk', 'ieee14', 'refuse', post=lock_changed_disk, text='lock_files SHA')
def lock_drop_sb(m): m['lock_files'] = {k: v for k, v in m['lock_files'].items() if '_ek_Sb' not in k}
case('refuse_lock_files_missing_sb', 'ieee14', 'refuse', pre=man(lock_drop_sb), text='gerekli kilidi')
case('refuse_lock_files_missing_sb_ieee39', 'ieee39', 'refuse', pre=man(lock_drop_sb), text='gerekli kilidi')
case('refuse_manifest_system_mismatch', 'ieee14', 'refuse', pre=man(lambda m: m.__setitem__('system', 'ieee39')), text='sistemi')

# ------------------------------------------------------------------ audit access log
case('refuse_auditlog_missing_coverage', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [r for r in rows if not r['path'].endswith('report.json')]), text='kaydetmemiş')
case('refuse_auditlog_missing_manifest_entry', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [r for r in rows if not r['path'].endswith('manifest.json')]), text='kaydetmemiş')
def stale(rows):
    for r in rows:
        if r['path'].endswith('report.json'): r['sha256'] = '6' * 64
    return rows
case('refuse_auditlog_stale_sha', 'ieee14', 'refuse', post=rewrite_log(stale), text='denetlenen dosya SHA')
case('refuse_auditlog_dup_conflicting_sha', 'ieee14', 'refuse', post=rewrite_log(lambda rows: rows + [dict(rows[0], sha256='7' * 64)]), text='denetlenen dosya SHA')
case('refuse_auditlog_unparsable', 'ieee14', 'refuse', post=lambda g, root: open(f'{g}/audit_access_log.jsonl', 'a').write('{bad json\n'), text='çözümlenemedi')

# ------------------------------------------------------------------ args / card / overwrite / lock dir
case('refuse_empty_decisions', 'ieee14', 'refuse', run_kw=dict(decisions='   '), text='--decisions')
case('refuse_empty_gate', 'ieee14', 'refuse', run_kw=dict(gate=''), text='--gate')
case('refuse_missing_decisions_arg', 'ieee14', 'refuse', run_kw=dict(omit=('decisions',)))
case('refuse_missing_gate_arg', 'ieee14', 'refuse', run_kw=dict(omit=('gate',)))
case('refuse_missing_card_arg', 'ieee14', 'refuse', run_kw=dict(omit=('card',)))
case('refuse_card_file_missing', 'ieee14', 'refuse', run_kw=dict(card='on_kayit/YOK_KART.md'), text='kart dosyası yok')
def card_outside_pre(g, root): open(f'{root}/plan_taslak/Z1A_KOSU_KARTI.md', 'w').write('card in plan_taslak')
case('refuse_card_outside_on_kayit', 'ieee14', 'refuse', pre=card_outside_pre, run_kw=dict(card='plan_taslak/Z1A_KOSU_KARTI.md'), text='on_kayit')
def card_dotdot_pre(g, root): open(f'{os.path.dirname(root)}/outside_card.md', 'w').write('x')
case('refuse_card_dotdot_escape', 'ieee14', 'refuse', pre=card_dotdot_pre, run_kw=dict(card='on_kayit/../../outside_card.md'), text='on_kayit')
case('refuse_plan_missing', 'ieee14', 'refuse', pre=lambda g, root: os.remove(f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'), text='plan dosyası')
case('refuse_package_unknown', 'ieee14', 'refuse', run_kw=dict(package='Z9x'))
# overwrite: write once (ok), then again (refuse, file bytes unchanged); other-name second lock
root, g = build('overwrite_ieee14', 'ieee14')
c1, o1, ld = run(root, g, 'ieee14'); f = f'{ld}/analiz_kumesi_kilidi_ieee14_ek_Z1a.json'; s1 = sha(f) if os.path.exists(f) else None
c2_, o2, _ = run(root, g, 'ieee14', decisions='different decisions')
res.append(dict(case='refuse_overwrite_existing_lock', system='ieee14', ok=(c1 == 0 and c2_ != 0 and 'zaten var' in o2 and sha(f) == s1 and not any('.tmp' in x for x in os.listdir(ld))), exit=c2_, msg=o2.splitlines()[-1][:170]))
root, g = build('overwrite_dry_ieee14', 'ieee14')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'w').write('{"pre": "existing"}')
c3, o3, ld3 = run(root, g, 'ieee14', extra=['--dry'])
res.append(dict(case='refuse_overwrite_existing_lock_dry', system='ieee14', ok=(c3 != 0 and 'zaten var' in o3 and open(f'{ld3}/analiz_kumesi_kilidi_ieee14_ek_Z1a.json').read() == '{"pre": "existing"}'), exit=c3, msg=o3.splitlines()[-1][:170]))
root, g = build('second_lock_ieee39', 'ieee39')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/analiz_kumesi_kilidi_ieee39_ek_Z1a_deadbeef.json', 'w').write('{}')
c4, o4, ld4 = run(root, g, 'ieee39')
res.append(dict(case='refuse_second_lock_same_package_system', system='ieee39', ok=(c4 != 0 and 'ikinci kilit' in o4 and sorted(os.listdir(ld4)) == ['analiz_kumesi_kilidi_ieee39_ek_Z1a_deadbeef.json']), exit=c4, msg=o4.splitlines()[-1][:170]))
root, g = build('lockdir_inside', 'ieee14')
c5, o5, ld5 = run(root, g, 'ieee14', ldir=f'{g}/sub_lock')
res.append(dict(case='refuse_lock_dir_inside_package_dir', system='ieee14', ok=(c5 != 0 and not os.path.exists(f'{g}/sub_lock')), exit=c5, msg=o5.splitlines()[-1][:170]))
root, g = build('sys_mismatch', 'ieee14')
c6, o6, ld6 = run(root, g, 'ieee39')
res.append(dict(case='refuse_cli_system_mismatch', system='ieee39', ok=(c6 != 0 and not wrote(ld6)), exit=c6, msg=o6.splitlines()[-1][:170]))
root, g = build('no_dir', 'ieee14')
c7, o7, ld7 = run(root, g, 'ieee14', dir_=f'{root}/runs/does_not_exist')
res.append(dict(case='refuse_dir_missing', system='ieee14', ok=(c7 != 0 and not wrote(ld7)), exit=c7, msg=o7.splitlines()[-1][:170]))

# ====================================================================== Z1c (localization labels)
Z1C_CARD = f'{REPO}/on_kayit/Z1C_TANIM_KARTI.md'; Z1C_SHA = 'a608efbb8cdca17a6b7aa781475622db8775d2a08d0de60f8b9aff1e127b2bc1'
assert sha(Z1C_CARD) == Z1C_SHA, 'real Z1C_TANIM_KARTI.md changed'
NGRP = 120
SRC_DIRS = {'ieee14': ('runs/static_a_0411896d', 'runs/static_b_0411896d', 'runs/ieee14_graph_v1'), 'ieee39': ('runs/ieee39_static_a_88d748d4', 'runs/ieee39_static_b_88d748d4', 'runs/ieee39_graph_v1_88d748d4')}
ROWS_C = {'ieee14': (14400, 115262), 'ieee39': (14400, 116800)}
LOCKS_C = {'ieee14': ['analiz_kumesi_kilidi_ieee14.json', 'analiz_kumesi_kilidi_ieee14_ek_G.json', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'analiz_kumesi_kilidi_ieee14_ek_Sb.json'],
           'ieee39': ['analiz_kumesi_kilidi_ieee39.json', 'analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json', 'analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json', 'analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json']}
CHECKS_C = ['constants', 'label_files', 'structure_source', 'preconditions', 'layout_dtypes_shapes', 'row_set', 'row_order', 'labels_y_target', 'labels_y_changed', 'labels_y_channel',
            'labels_bus_label_defined', 'family_C1_defined_false', 'family_defined_true', 'family_zero_labels', 'consistency', 'source_sha_vs_lock', 'row_totals', 'report_present',
            'report_counts', 'report_coverage', 'report_hygiene', 'schema_json', 'manifest', 'producer_access_log', 'locks', 'z0_residue_measured', 'own_access']
def wr(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data if isinstance(data, bytes) else data.encode())

def make_root_c(tag, system, pre_rep=None, pre_man=None, pre_files=None):
    root = f'{SC}/{tag}/root'
    for d in ('generator', 'on_kayit', 'plan_taslak'): os.makedirs(f'{root}/{d}')
    for f in ('localization_labels.py', 'audit_localization.py'): shutil.copy(f'{REPO}/generator/{f}', f'{root}/generator/{f}')
    shutil.copy(PLAN_SRC, f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'); shutil.copy(Z1C_CARD, f'{root}/on_kayit/Z1C_TANIM_KARTI.md'); wr(f'{root}/on_kayit/Z1C_KOSU_EKI.md', 'scratch run addendum')
    for f in LOCKS_C[system]: shutil.copy(f'{REPO}/on_kayit/{f}', f'{root}/on_kayit/{f}')
    sa, sb, gd = SRC_DIRS[system]; src = {}; gr = {}
    for n in range(NGRP):
        for d in (sa, sb): rel = f'{d}/records_g{n}.npz'; wr(f'{root}/{rel}', f'src {rel}'); src[rel] = sha(f'{root}/{rel}')
        for st in ('sa', 'sb'): rel = f'{gd}/graph_records_{st}_g{n}.npz'; wr(f'{root}/{rel}', f'graph {rel}'); gr[rel] = sha(f'{root}/{rel}')
    g = f'{root}/runs/{system}_localization_v1'; os.makedirs(g)
    for n in range(NGRP):
        for st in ('sa', 'sb'): wr(f'{g}/labels_loc_{st}_g{n}.npz', f'labels {st} {n} {system}')
    wr(f'{g}/schema.json', json.dumps(dict(card='on_kayit/Z1C_TANIM_KARTI.md', epsilon=1e-6)))
    wr(f'{g}/access_log.jsonl', ''.join(json.dumps(dict(path=f'x{i}', role='export', sha256='0' * 64)) + '\n' for i in range(5)))
    if pre_files: pre_files(g, root)
    rep = dict(schema='localization_labels/1', system=system, groups_spec='all', epsilon=1e-6, card_sha256=Z1C_SHA, rows_total={'S-a': ROWS_C[system][0], 'S-b': ROWS_C[system][1]},
               group_ids=list(range(NGRP)), findings=dict(empty_y_target_attack_records=0))
    if pre_rep: pre_rep(rep)
    wr(f'{g}/report.json', json.dumps(rep, indent=1))
    files = {fn: sha(f'{g}/{fn}') for fn in sorted(os.listdir(g))}
    m = dict(access_log_entries=5, blas_env=['MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'], card_file='on_kayit/Z1C_TANIM_KARTI.md', card_sha256=Z1C_SHA,
             code_file='generator/localization_labels.py', code_sha256=sha(f'{root}/generator/localization_labels.py'), constants_sha256='1' * 64, epsilon=1e-6, files=files,
             graph_record_files=gr, group_ids=list(range(NGRP)), groups_spec='all', locks={f'on_kayit/{f}': sha(f'{root}/on_kayit/{f}') for f in LOCKS_C[system]}, numpy='2.3.5',
             python='3.12.10', schema='localization_labels/1', source_files=src, system=system)
    if pre_man: pre_man(m, g, root)
    wr(f'{g}/manifest.json', json.dumps(m, indent=1, sort_keys=True))
    return root, g

def write_audit_c(root, system, g, rel_paths=True):
    ch = {k: dict(pass_=True) for k in CHECKS_C}
    ch['row_totals'] = dict(pass_=True, rows=dict(a=ROWS_C[system][0], b=ROWS_C[system][1]))
    ch['label_files'] = dict(pass_=True, expected=2 * NGRP, present=2 * NGRP, missing=[], unexpected=[])
    ch['z0_residue_measured'] = dict(pass_=True, covers_all_train_groups=True, n_train_groups=72)
    a = dict(tool='audit_localization 1.0', system=system, loc_dir=os.path.basename(g), t='x', synthetic=False, checks=ch, warnings=[], groups_spec='all',
             code_sha256=sha(f'{root}/generator/audit_localization.py'), pass_=True, n_checks=len(ch), failed_checks=[])
    jd(a, f'{g}/audit.json')
    with open(f'{g}/audit_access_log.jsonl', 'w') as f:
        for fn in sorted(os.listdir(g)):
            if fn in ('audit.json', 'audit_access_log.jsonl'): continue
            p = f'{g}/{fn}'; path = os.path.relpath(p, root).replace(os.sep, '/') if rel_paths else os.path.abspath(p).replace(os.sep, '/')
            f.write(json.dumps(dict(t='x', session='s', tool='audit_localization 1.0', path=path, sha256=sha(p), role='audit-read' if not fn.startswith('labels_') else 'structural-check')) + '\n')
        f.write(json.dumps(dict(t='x', tool='audit_localization 1.0', path='runs/static_a_0411896d/records_g0.npz', sha256='0' * 64, role='structural-check', split='train')) + '\n')   # klasör dışı: yok sayılmalı

def build_c(tag, system, post=None, rel_paths=True, **kw):
    root, g = make_root_c(tag, system, **kw)
    write_audit_c(root, system, g, rel_paths)
    if post: post(g, root)
    return root, g

def case_c(name, system, expect, post=None, text=None, run_kw=None, rel_paths=True, **kw):
    root, g = build_c(name, system, post, rel_paths, **kw)
    code, out, ldir = run(root, g, system, **{**dict(package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md'), **(run_kw or {})})
    w = wrote(ldir)
    if expect == 'write': ok = code == 0 and w
    elif expect == 'dry': ok = code == 0 and not w and 'DRY' in out
    else: ok = code != 0 and not w and (text is None or text in out)
    res.append(dict(case=name, system=system, expected=expect, exit=code, wrote=w, ok=bool(ok), msg=(out.splitlines()[-1][:170] if out else '')))
    return root, g, ldir, out
def audc(fn):
    def m_(g, root):
        a = jl(f'{g}/audit.json'); fn(a); jd(a, f'{g}/audit.json')
    return m_
def repc(fn):
    def m_(rep): fn(rep)
    return m_
def manc(fn):
    def m_(m, g, root): fn(m)
    return m_

# ---- positive
for s in ('ieee14', 'ieee39'):
    root, g, ldir, out = case_c(f'c_positive_{s}', s, 'write')
    names = os.listdir(ldir) if os.path.isdir(ldir) else []
    if names:
        L = jl(f'{ldir}/{names[0]}'); m = jl(f'{g}/manifest.json')
        exp = 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json' if s == 'ieee14' else 'analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json'
        chk = dict(name_ok=names == [exp], n_files=L['n_files'] == 246 == len(L['files']) == len(os.listdir(g)), files_sha=all(sha(f'{g}/{k}') == v for k, v in L['files'].items()),
                   exporter=L['exporter_code_sha256'] == sha(f'{root}/generator/localization_labels.py') == m['code_sha256'] and L['exporter_code_file'] == 'generator/localization_labels.py' and L['exporter_code_current_sha_matches'] is True,
                   auditor=L['auditor_code_sha256'] == sha(f'{root}/generator/audit_localization.py') == jl(f'{g}/audit.json')['code_sha256'] and L['auditor_code_file'] == 'generator/audit_localization.py',
                   src=L['source_files'] == m['source_files'] and L['n_source_files'] == 240, graph=L['graph_record_files'] == m['graph_record_files'] and L['n_graph_record_files'] == 240,
                   locks=L['lock_files'] == m['locks'] and L['n_lock_files'] == 4 and all(sha(f'{root}/{k}') == v for k, v in L['lock_files'].items()),
                   text=L['gate'] == 'scratch gate' and L['decisions'] == 'scratch decisions' and L['open_items'] == ['oi-1', 'oi-2'],
                   writer=L['writer'] == 'generator/write_lock_z1.py' and L['writer_sha256'] == sha(W),
                   plan=L['plan_sha256'] == sha(f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'),
                   card=L['card_file'] == 'on_kayit/Z1C_KOSU_EKI.md' and L['card_sha256'] == sha(f'{root}/on_kayit/Z1C_KOSU_EKI.md'),
                   card_def=L['card_def_file'] == 'on_kayit/Z1C_TANIM_KARTI.md' and L['card_def_sha256'] == Z1C_SHA,
                   head=L['package'] == 'Z1c' and L['system'] == s and L['dir'] == f'runs/{s}_localization_v1' and L['source_v8'] == (None if s == 'ieee14' else '88d748d4') and L['groups_spec'] == 'all',
                   audit=L['audit_verdict'] == 'PASS' and L['audit_failed'] == [] and L['audit_unverified'] == [] and L['audit_n_checks'] == 27 and L['audit_rows_total'] == dict(a=ROWS_C[s][0], b=ROWS_C[s][1]),
                   printed_sha=sha(f'{ldir}/{names[0]}') in out, no_tmp=not any('.tmp' in x for x in os.listdir(ldir)))
        res.append(dict(case=f'c_positive_content_{s}', ok=all(chk.values()), checks=chk, out_name=names[0]))
case_c('c_positive_abs_logpaths_ieee14', 'ieee14', 'write', rel_paths=False)
case_c('c_dry_ieee14', 'ieee14', 'dry', run_kw=dict(extra=['--dry']))
case_c('c_dry_ieee39', 'ieee39', 'dry', run_kw=dict(extra=['--dry']))
case_c('c_positive_v8_in_manifest_ieee39', 'ieee39', 'write', pre_man=manc(lambda m: m.__setitem__('source_v8', '88d748d4')))
case_c('c_refuse_v8_manifest_mismatch_ieee39', 'ieee39', 'refuse', pre_man=manc(lambda m: m.__setitem__('source_v8', 'deadbeef')), text='source_v8')
_sd = SRC_DIRS['ieee39']; SRC_DIRS['ieee39'] = ('runs/ieee39_sa_noversion', _sd[1], _sd[2])
case_c('c_refuse_v8_underivable_ieee39', 'ieee39', 'refuse', text='source_v8')
SRC_DIRS['ieee39'] = _sd

# ---- audit.json refusals
for s in ('ieee14', 'ieee39'):
    case_c(f'c_refuse_pass_false_{s}', s, 'refuse', post=audc(lambda a: (a.__setitem__('pass_', False), a.__setitem__('failed_checks', ['consistency']))), text='pass_')
case_c('c_refuse_pass_false_only', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('pass_', False)), text='pass_')
case_c('c_refuse_synthetic_true', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('synthetic', True)), text='sentetik')
case_c('c_refuse_synthetic_missing', 'ieee14', 'refuse', post=audc(lambda a: a.pop('synthetic')), text='sentetik')
case_c('c_refuse_groups_list', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('groups_spec', [0, 1, 2])), text='groups_spec')
case_c('c_refuse_failed_checks_nonempty', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('failed_checks', ['consistency'])), text='failed_checks')
case_c('c_refuse_warnings_nonempty', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('warnings', ['schema.json icinde eps alani bulunamadi'])), text='warnings')
case_c('c_refuse_auditor_code_sha_mismatch', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('code_sha256', '0' * 64)), text='audit_localization.py')
case_c('c_refuse_auditor_changed_on_disk', 'ieee14', 'refuse', post=lambda g, root: open(f'{root}/generator/audit_localization.py', 'a').write('\n# changed after audit\n'), text='audit_localization.py')
case_c('c_refuse_audit_system_mismatch', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('system', 'ieee39')), text='sistemi')
case_c('c_refuse_audit_locdir_other', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('loc_dir', 'other_dir')), text='loc_dir')
case_c('c_refuse_check_failed', 'ieee14', 'refuse', post=audc(lambda a: a['checks']['consistency'].__setitem__('pass_', False)), text='consistency')
case_c('c_refuse_check_skipped', 'ieee14', 'refuse', post=audc(lambda a: a['checks']['row_set'].__setitem__('skipped', True)), text='atlanmış')
case_c('c_refuse_required_check_missing', 'ieee14', 'refuse', post=audc(lambda a: (a['checks'].pop('own_access'), a.__setitem__('n_checks', len(a['checks'])))), text='zorunlu denetim')
case_c('c_refuse_n_checks_mismatch', 'ieee14', 'refuse', post=audc(lambda a: a.__setitem__('n_checks', 5)), text='n_checks')
case_c('c_refuse_row_totals_wrong', 'ieee14', 'refuse', post=audc(lambda a: a['checks']['row_totals'].__setitem__('rows', dict(a=8640, b=69157))), text='row_totals')
case_c('c_refuse_row_totals_skipped_subset_note', 'ieee14', 'refuse', post=audc(lambda a: a['checks']['row_totals'].update(skipped=True)), text='atlanmış')
case_c('c_refuse_label_files_incomplete', 'ieee14', 'refuse', post=audc(lambda a: a['checks']['label_files'].update(present=100, missing=['labels_loc_sa_g1.npz'])), text='label_files')
case_c('c_refuse_z0_not_all_groups', 'ieee14', 'refuse', post=audc(lambda a: a['checks']['z0_residue_measured'].__setitem__('covers_all_train_groups', False)), text='z0_residue')

# ---- folder content
case_c('c_refuse_extra_file', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/notes.txt', 'x'), text='beklenmeyen')
case_c('c_refuse_extra_file_before_audit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{g}/notes.txt', 'x'), text='beklenmeyen')
case_c('c_refuse_extra_label_like_file', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/labels_loc_sc_g1.npz', 'x'), text='beklenmeyen')
case_c('c_refuse_subfolder', 'ieee14', 'refuse', post=lambda g, root: os.makedirs(f'{g}/sub'), text='alt klasör')
case_c('c_refuse_missing_schema', 'ieee14', 'refuse', post=lambda g, root: os.remove(f'{g}/schema.json'), text='zorunlu dosya')
case_c('c_refuse_missing_label_file', 'ieee14', 'refuse', post=lambda g, root: os.remove(f'{g}/labels_loc_sb_g7.npz'), text='etiket dosyası sayısı')
case_c('c_refuse_sa_sb_group_sets_differ', 'ieee14', 'refuse', post=lambda g, root: (os.remove(f'{g}/labels_loc_sb_g7.npz'), wr(f'{g}/labels_loc_sb_g500.npz', 'x')), text='grup kümeleri')
case_c('c_refuse_missing_labels_partial_run', 'ieee14', 'refuse', pre_files=lambda g, root: [os.remove(f'{g}/labels_loc_{st}_g{n}.npz') for st in ('sa', 'sb') for n in range(72, NGRP)], text='kısmi koşu')
case_c('c_refuse_lock_file_inside_dir', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/analiz_kumesi_kilidi_ieee14_ek_Z1c.json', '{}'), text='beklenmeyen')

# ---- report.json
def rep_edit(fn, text):
    def pre(rep): fn(rep)
    return pre
case_c('c_refuse_report_system', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('system', 'ieee39'), text='sistemi')
case_c('c_refuse_report_groups_spec', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('groups_spec', 'train'), text='groups_spec')
case_c('c_refuse_report_card_sha', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('card_sha256', '9' * 64), text='card_sha256')
case_c('c_refuse_report_epsilon', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('epsilon', 1e-5), text='epsilon')
case_c('c_refuse_report_rows_total', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('rows_total', {'S-a': 8640, 'S-b': 69157}), text='rows_total')
case_c('c_refuse_tampered_report', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/report.json', json.dumps(dict(jl(f'{g}/report.json'), n_tamper=1))), text='report.json')
case_c('c_refuse_tampered_label_file', 'ieee14', 'refuse', post=lambda g, root: open(f'{g}/labels_loc_sa_g3.npz', 'ab').write(b'x'), text='labels_loc_sa_g3.npz')
case_c('c_refuse_tampered_schema', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/schema.json', '{"epsilon": 0.5}'), text='schema.json')
case_c('c_refuse_tampered_access_log', 'ieee14', 'refuse', post=lambda g, root: open(f'{g}/access_log.jsonl', 'a').write('\n'), text='access_log.jsonl')

# ---- manifest
case_c('c_refuse_manifest_groups_spec', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('groups_spec', 'train')), text='groups_spec')
case_c('c_refuse_manifest_system', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('system', 'ieee39')), text='sistemi')
case_c('c_refuse_manifest_schema', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('schema', 'x/1')), text='schema')
case_c('c_refuse_manifest_code_sha', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('code_sha256', '0' * 64)), text='localization_labels.py')
case_c('c_refuse_manifest_code_file', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('code_file', 'generator/other.py')), text='code_file')
case_c('c_refuse_producer_changed_on_disk', 'ieee14', 'refuse', post=lambda g, root: open(f'{root}/generator/localization_labels.py', 'a').write('\n# changed after run\n'), text='localization_labels.py')
case_c('c_refuse_manifest_card_sha', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('card_sha256', '8' * 64)), text='card_sha256')
case_c('c_refuse_manifest_card_file', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('card_file', 'on_kayit/Z1C_KOSU_EKI.md')), text='card_file')
case_c('c_refuse_def_card_changed_on_disk', 'ieee14', 'refuse', post=lambda g, root: open(f'{root}/on_kayit/Z1C_TANIM_KARTI.md', 'a').write('\nedit\n'), text='tanım kartı')
case_c('c_refuse_def_card_missing_on_disk', 'ieee14', 'refuse', post=lambda g, root: os.remove(f'{root}/on_kayit/Z1C_TANIM_KARTI.md'), text='tanım kartı')
case_c('c_refuse_manifest_epsilon', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('epsilon', 1e-5)), text='epsilon')
case_c('c_refuse_manifest_group_ids_short', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('group_ids', list(range(72)))), text='group_ids')
case_c('c_refuse_manifest_group_ids_mismatch_folder', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('group_ids', list(range(1, NGRP + 1)))), text='group_ids')
case_c('c_refuse_manifest_files_key_missing', 'ieee14', 'refuse', pre_man=manc(lambda m: m['files'].pop('labels_loc_sa_g5.npz')), text='files anahtarları')
case_c('c_refuse_manifest_files_extra_key', 'ieee14', 'refuse', pre_man=manc(lambda m: m['files'].__setitem__('manifest.json', '1' * 64)), text='files anahtarları')
case_c('c_refuse_manifest_files_sha', 'ieee14', 'refuse', pre_man=manc(lambda m: m['files'].__setitem__('labels_loc_sb_g9.npz', '1' * 64)), text='files SHA')
case_c('c_refuse_manifest_access_log_entries', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('access_log_entries', 6)), text='access_log_entries')
def c_src_bad(m): m['source_files'][sorted(m['source_files'])[0]] = '3' * 64
case_c('c_refuse_source_sha_mismatch', 'ieee14', 'refuse', pre_man=manc(c_src_bad), text='source_files SHA')
case_c('c_refuse_source_sha_mismatch_ieee39', 'ieee39', 'refuse', pre_man=manc(c_src_bad), text='source_files SHA')
def c_gr_bad(m): m['graph_record_files'][sorted(m['graph_record_files'])[0]] = '3' * 64
case_c('c_refuse_graph_sha_mismatch', 'ieee14', 'refuse', pre_man=manc(c_gr_bad), text='graph_record_files SHA')
case_c('c_refuse_source_changed_on_disk', 'ieee14', 'refuse', post=lambda g, root: open(f'{root}/runs/static_a_0411896d/records_g3.npz', 'ab').write(b'x'), text='source_files SHA')
case_c('c_refuse_graph_changed_on_disk', 'ieee14', 'refuse', post=lambda g, root: open(f'{root}/runs/ieee14_graph_v1/graph_records_sb_g3.npz', 'ab').write(b'x'), text='graph_record_files SHA')
case_c('c_refuse_source_missing_on_disk', 'ieee14', 'refuse', post=lambda g, root: os.remove(f'{root}/runs/static_b_0411896d/records_g3.npz'), text='diskte yok')
case_c('c_refuse_source_count', 'ieee14', 'refuse', pre_man=manc(lambda m: m['source_files'].pop(sorted(m['source_files'])[0])), text='source_files')
case_c('c_refuse_source_path_traversal', 'ieee14', 'refuse', pre_man=manc(lambda m: m['source_files'].__setitem__('../outside.npz', '4' * 64)), text='kök dışına')
case_c('c_refuse_graph_files_empty', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('graph_record_files', {})), text='graph_record_files')
case_c('c_refuse_locks_sha_mismatch', 'ieee14', 'refuse', pre_man=manc(lambda m: m['locks'].__setitem__(sorted(m['locks'])[0], '5' * 64)), text='locks SHA')
case_c('c_refuse_lock_changed_on_disk', 'ieee14', 'refuse', post=lambda g, root: open(f'{root}/on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'ab').write(b' '), text='locks SHA')
case_c('c_refuse_locks_missing_G', 'ieee14', 'refuse', pre_man=manc(lambda m: m.__setitem__('locks', {k: v for k, v in m['locks'].items() if '_ek_G' not in k})), text='gerekli kilidi')
case_c('c_refuse_locks_missing_Sb_ieee39', 'ieee39', 'refuse', pre_man=manc(lambda m: m.__setitem__('locks', {k: v for k, v in m['locks'].items() if '_ek_Sb' not in k})), text='gerekli kilidi')

# ---- audit access log
case_c('c_refuse_auditlog_missing_label_entry', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [r for r in rows if not r['path'].endswith('labels_loc_sa_g11.npz')]), text='kaydetmemiş')
case_c('c_refuse_auditlog_missing_manifest_entry', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [r for r in rows if not r['path'].endswith('manifest.json')]), text='kaydetmemiş')
case_c('c_refuse_auditlog_missing_schema_entry', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [r for r in rows if not r['path'].endswith('schema.json')]), text='kaydetmemiş')
def c_stale(rows):
    for r in rows:
        if r['path'].endswith('labels_loc_sb_g2.npz'): r['sha256'] = '6' * 64
    return rows
case_c('c_refuse_auditlog_stale_sha', 'ieee14', 'refuse', post=rewrite_log(c_stale), text='denetlenen dosya SHA')
case_c('c_refuse_auditlog_dup_conflicting', 'ieee14', 'refuse', post=rewrite_log(lambda rows: rows + [dict(rows[0], sha256='7' * 64)]), text='denetlenen dosya SHA')
case_c('c_refuse_auditlog_unparsable', 'ieee14', 'refuse', post=lambda g, root: open(f'{g}/audit_access_log.jsonl', 'a').write('{bad\n'), text='çözümlenemedi')

# ---- args / card / overwrite / lock dir
case_c('c_refuse_empty_decisions', 'ieee14', 'refuse', run_kw=dict(decisions=' '), text='--decisions')
case_c('c_refuse_empty_gate', 'ieee14', 'refuse', run_kw=dict(gate=''), text='--gate')
case_c('c_refuse_missing_decisions_arg', 'ieee14', 'refuse', run_kw=dict(omit=('decisions',)))
case_c('c_refuse_missing_gate_arg', 'ieee14', 'refuse', run_kw=dict(omit=('gate',)))
case_c('c_refuse_missing_card_arg', 'ieee14', 'refuse', run_kw=dict(omit=('card',)))
case_c('c_refuse_card_missing', 'ieee14', 'refuse', run_kw=dict(card='on_kayit/YOK.md'), text='kart dosyası yok')
case_c('c_refuse_card_outside_on_kayit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/plan_taslak/Z1C_KOSU_EKI.md', 'x'), run_kw=dict(card='plan_taslak/Z1C_KOSU_EKI.md'), text='on_kayit')
case_c('c_refuse_card_is_definition_card', 'ieee14', 'refuse', run_kw=dict(card='on_kayit/Z1C_TANIM_KARTI.md'), text='yalnız on_kayit/Z1C_KOSU_EKI.md')
case_c('c_refuse_card_is_z1a_card', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/Z1A_KOSU_KARTI.md', 'x'), run_kw=dict(card='on_kayit/Z1A_KOSU_KARTI.md'), text='yalnız on_kayit/Z1C_KOSU_EKI.md')
case_c('c_refuse_card_is_definition_card_ieee39', 'ieee39', 'refuse', run_kw=dict(card='on_kayit/Z1C_TANIM_KARTI.md'), text='yalnız on_kayit/Z1C_KOSU_EKI.md')
case_c('c_refuse_card_other_file_in_on_kayit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/BASKA.md', 'x'), run_kw=dict(card='on_kayit/BASKA.md'), text='yalnız on_kayit/Z1C_KOSU_EKI.md')
root, g = build_c('c_overwrite', 'ieee14')
k1, o1, ld = run(root, g, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md'); f = f'{ld}/analiz_kumesi_kilidi_ieee14_ek_Z1c.json'; s1 = sha(f) if os.path.exists(f) else None
k2, o2, _ = run(root, g, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md', decisions='different')
res.append(dict(case='c_refuse_overwrite_existing_lock', ok=(k1 == 0 and k2 != 0 and 'zaten var' in o2 and sha(f) == s1 and not any('.tmp' in x for x in os.listdir(ld))), exit=k2, msg=o2.splitlines()[-1][:170]))
root, g = build_c('c_second_lock', 'ieee39')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/analiz_kumesi_kilidi_ieee39_ek_Z1c_deadbeef.json', 'w').write('{}')
k3, o3, ld3 = run(root, g, 'ieee39', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md')
res.append(dict(case='c_refuse_second_lock_same_package_system', ok=(k3 != 0 and 'ikinci kilit' in o3 and os.listdir(ld3) == ['analiz_kumesi_kilidi_ieee39_ek_Z1c_deadbeef.json']), exit=k3, msg=o3.splitlines()[-1][:170]))
root, g = build_c('c_z1a_lock_present_ok', 'ieee14')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'w').write('{}')
k4, o4, ld4 = run(root, g, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md')
res.append(dict(case='c_positive_with_existing_z1a_lock_in_dir', ok=(k4 == 0 and sorted(os.listdir(ld4)) == ['analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json']), exit=k4, msg=o4.splitlines()[-1][:170]))
root, g = build_c('c_lockdir_inside', 'ieee14')
k5, o5, ld5 = run(root, g, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md', ldir=f'{g}/sub_lock')
res.append(dict(case='c_refuse_lock_dir_inside_package_dir', ok=(k5 != 0 and not os.path.exists(f'{g}/sub_lock')), exit=k5, msg=o5.splitlines()[-1][:170]))
root, g = build_c('c_sys_mismatch', 'ieee14')
k6, o6, ld6 = run(root, g, 'ieee39', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md')
res.append(dict(case='c_refuse_cli_system_mismatch', ok=(k6 != 0 and not wrote(ld6)), exit=k6, msg=o6.splitlines()[-1][:170]))
# a Z1a-shaped folder given to Z1c (and vice versa) is refused
root, g = build('c_z1a_folder_as_z1c', 'ieee14'); wr(f'{root}/on_kayit/Z1C_KOSU_EKI.md', 'x')
k7, o7, ld7 = run(root, g, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md')
res.append(dict(case='c_refuse_z1a_folder_given_to_z1c', ok=(k7 != 0 and not wrote(ld7) and 'zorunlu dosya' in o7), exit=k7, msg=o7.splitlines()[-1][:170]))
root, g = build_c('z1a_given_c_folder', 'ieee14')
k8, o8, ld8 = run(root, g, 'ieee14', package='Z1a', card='on_kayit/Z1C_KOSU_EKI.md')
res.append(dict(case='c_refuse_z1c_folder_given_to_z1a', ok=(k8 != 0 and not wrote(ld8)), exit=k8, msg=o8.splitlines()[-1][:170]))

# ---- real-format conformance (train-only run of the real producer + auditor in scratch; repo is read-only; test/cal are NOT opened by these code-test commands beyond the tools' own count/structural roles)
PYX = sys.executable
RL = f'{SC}/real_l14'
envx = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')
r1 = subprocess.run([PYX, '-X', 'utf8', f'{REPO}/generator/localization_labels.py', '--system', 'ieee14', '--out', RL, '--groups', 'train'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=envx)
if r1.returncode == 0:
    gl = ','.join(map(str, jl(f'{RL}/manifest.json')['group_ids']))
    r2 = subprocess.run([PYX, '-X', 'utf8', f'{REPO}/generator/audit_localization.py', RL, '--system', 'ieee14', '--groups', gl], capture_output=True, text=True, encoding='utf-8', errors='replace', env=envx)
    ok_real = r2.returncode == 0 and os.path.exists(f'{RL}/audit.json')
else: ok_real = False
res.append(dict(case='c_real_train_run_produced', ok=ok_real, msg='producer+auditor train-only scratch run'))
if ok_real:
    rm = jl(f'{RL}/manifest.json'); ra = jl(f'{RL}/audit.json'); rr = jl(f'{RL}/report.json')
    root_t, g_t = make_root_c('c_conf_template', 'ieee14'); write_audit_c(root_t, 'ieee14', g_t); sm = jl(f'{g_t}/manifest.json'); sa_ = jl(f'{g_t}/audit.json')
    conf = dict(manifest_keys=set(rm) == set(sm), audit_check_names=set(ra['checks']) == set(sa_['checks']) == set(CHECKS_C),
                audit_top_keys=all(k in ra for k in ('pass_', 'synthetic', 'loc_dir', 'groups_spec', 'failed_checks', 'warnings', 'code_sha256', 'n_checks', 'system', 'checks')),
                report_keys=all(k in rr for k in ('system', 'groups_spec', 'schema', 'card_sha256', 'epsilon', 'rows_total')),
                files_cover=set(rm['files']) == set(os.listdir(RL)) - {'manifest.json', 'audit.json', 'audit_access_log.jsonl'},
                fields_present=ra['checks']['row_totals'].get('rows') is not None and 'expected' in ra['checks']['label_files'] and 'covers_all_train_groups' in ra['checks']['z0_residue_measured'],
                audit_log_covers=all(fn in {os.path.basename(json.loads(l)['path']) for l in open(f'{RL}/audit_access_log.jsonl')} for fn in os.listdir(RL) if fn not in ('audit.json', 'audit_access_log.jsonl')))
    res.append(dict(case='c_real_format_conformance', ok=all(conf.values()), checks=conf))
    # real partial train-only output must be refused by the writer (kısmi koşu); scratch root only
    root_p = f'{SC}/c_real_partial/root'
    for d in ('generator', 'on_kayit', 'plan_taslak'): os.makedirs(f'{root_p}/{d}')
    for f in ('localization_labels.py', 'audit_localization.py'): shutil.copy(f'{REPO}/generator/{f}', f'{root_p}/generator/{f}')
    shutil.copy(PLAN_SRC, f'{root_p}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'); shutil.copy(Z1C_CARD, f'{root_p}/on_kayit/Z1C_TANIM_KARTI.md'); wr(f'{root_p}/on_kayit/Z1C_KOSU_EKI.md', 'x')
    gp = f'{root_p}/runs/ieee14_localization_v1'; shutil.copytree(RL, gp)
    k9, o9, ld9 = run(root_p, gp, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md')
    res.append(dict(case='c_refuse_real_partial_train_output', ok=(k9 != 0 and not wrote(ld9) and 'kısmi koşu' in o9), exit=k9, msg=o9.splitlines()[-1][:170]))

# ------------------------------------------------------------------ hygiene
onk_same = tree_sig(f'{REPO}/on_kayit') == REAL_ONK; gen_same = tree_sig(f'{REPO}/generator') == REAL_GEN
res.append(dict(case='real_on_kayit_untouched', ok=onk_same)); res.append(dict(case='real_generator_untouched', ok=gen_same))
n_ok = sum(1 for r in res if r['ok'])
for r in res: print(('PASS ' if r['ok'] else 'FAIL ') + r['case'] + ('' if r['ok'] else '  ' + json.dumps({k: v for k, v in r.items() if k != 'case'}, ensure_ascii=False)[:400]))
print(f'\nscratch: {SC}\n{n_ok}/{len(res)} passed')
sys.exit(0 if n_ok == len(res) else 1)
