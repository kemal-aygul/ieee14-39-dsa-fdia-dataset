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

# ====================================================================== Z1b (değerlendirme katmanları; write_strata_summary.py + Z1b kilit paketi)
# Sentetik, tam ölçekli biçimli koşu klasörleri (geçici dizin, repoda değil): gerçek kod dosyaları kopyalanır; kayıt/npz içerikleri yapaydır (yazıcılar yalnız SHA ve JSON alanlarına bakar).
Z1B_PIN = '5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848'
Z1B_CARD = f'{REPO}/on_kayit/Z1B_TANIM_KARTI.md'
assert sha(Z1B_CARD) == Z1B_PIN, 'real Z1B_TANIM_KARTI.md changed'
Z1B_CODE = ['strata_ids.py', 'audit_strata.py', 'code_test_strata.py', 'selftest_audit_strata.py', 'write_strata_summary.py']
ROWS_B = {'ieee14': (14400, 115262), 'ieee39': (14400, 116800)}
Z1B_FOLDER = ['strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl']
CHECKS_B = ['card', 'constants', 'points_binding', 'source_files_sha', 'graph_files_sha', 'labels_loc_sha', 'cuts_defined', 'pre_source_fields', 'pre_split_group', 'pre_record_id', 'pre_family',
            'pre_target_magnitude', 'pre_dos_rate', 'pre_rtu_lost', 'pre_topology_id', 'pre_points', 'pre_event', 'pre_row_totals', 'order_vs_graph', 'order_vs_labels_loc', 'producer_files',
            'layout_keys', 'layout_dtypes_shapes', 'row_set', 'row_order', 'col_record_id', 'col_stage', 'col_split', 'col_group_id', 'col_band', 'col_topo', 'col_topology_id', 'col_family',
            'col_mag_bin', 'col_dos_p', 'col_rtu_k', 'col_event', 'col_bus_label_defined', 'report_present', 'report_card_sha', 'report_cuts', 'report_numpy', 'report_source_shas',
            'report_counts_5b', 'report_counts_l3', 'report_hygiene', 'manifest', 'producer_access_log', 'locks', 'own_access']
assert len(CHECKS_B) == 50
def _lkb(sys_, n): return f'on_kayit/analiz_kumesi_kilidi_{sys_}{n}.json'
SYS_B = {
    'ieee14': dict(v8=None, points=['runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json'], constants='runs/static_b_0411896d/constants.json',
                   locks=[_lkb('ieee14', ''), _lkb('ieee14', '_ek_G'), _lkb('ieee14', '_ek_Sa'), _lkb('ieee14', '_ek_Sb'), _lkb('ieee14', '_ek_Z1c')],
                   summary='on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json', lock_out='analiz_kumesi_kilidi_ieee14_ek_Z1b.json'),
    'ieee39': dict(v8='88d748d4', points=['runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json'], constants='runs/ieee39_static_b_88d748d4/constants.json',
                   locks=[_lkb('ieee39', ''), _lkb('ieee39', '_ek_G_88d748d4'), _lkb('ieee39', '_ek_Sa39_88d748d4'), _lkb('ieee39', '_ek_Sb39_88d748d4'), _lkb('ieee39', '_ek_Z1c_88d748d4')],
                   summary='on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json', lock_out='analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json'),
}
ZKEYS = {'locked_at', 'scope', 'package', 'system', 'source_v8', 'dir', 'files', 'n_files', 'producer_code_file', 'producer_code_sha256', 'auditor_code_file', 'auditor_code_sha256', 'codetest_file',
         'codetest_sha256', 'codetest_report_file', 'codetest_report_sha256', 'selftest_file', 'selftest_sha256', 'audit_verdict', 'audit_n_checks', 'audit_failed', 'audit_warnings', 'rows_total', 'k4',
         'points_files', 'constants_file', 'constants_sha256', 'lock_files', 'n_lock_files', 'summary_file', 'summary_sha256', 'summary_writer_file', 'summary_writer_sha256', 'plan_file', 'plan_sha256',
         'card_file', 'card_sha256', 'card_def_file', 'card_def_sha256', 'gate', 'decisions', 'open_items', 'writer', 'writer_sha256'}
SKEYS = {'schema', 'system', 'source_v8', 'card_def_file', 'card_def_sha256', 'annex_file', 'annex_sha256', 'strata', 'k4', 'counts', 'counts_l3', 'rows_total', 'run_dir', 'run_files', 'audit_n_checks',
         'audit_verdict', 'val_note', 'writer_file', 'writer_sha256'}
ANNEX_B = 'on_kayit/Z1B_KOSU_EKI.md'

def make_root_b(tag, system, pre_rep=None, pre_man=None, pre_aud=None, pre_files=None, abs_log=False):
    root = f'{SC}/{tag}/root'; S = SYS_B[system]
    for d in ('generator', 'on_kayit', 'plan_taslak'): os.makedirs(f'{root}/{d}')
    for f in Z1B_CODE: shutil.copy(f'{REPO}/generator/{f}', f'{root}/generator/{f}')
    shutil.copy(PLAN_SRC, f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'); shutil.copy(Z1B_CARD, f'{root}/on_kayit/Z1B_TANIM_KARTI.md'); wr(f'{root}/{ANNEX_B}', 'scratch Z1b run addendum')
    for rel in S['points']: wr(f'{root}/{rel}', f'points {rel}')
    wr(f'{root}/{S["constants"]}', '{"NB": 14, "scratch": true}')
    for rel in S['locks']:
        if rel == S['locks'][0]: body = dict(sha256={p: sha(f'{root}/{p}') for p in S['points']})
        elif rel == S['locks'][3]: body = dict(static_b_files={'constants.json': sha(f'{root}/{S["constants"]}')})
        else: body = dict(name=rel)
        wr(f'{root}/{rel}', json.dumps(body, indent=1))
    g = f'{root}/runs/{system}_strata_v1'; os.makedirs(g)
    wr(f'{g}/strata_ids.npz', b'NPZ-scratch-' + system.encode() * 20)
    wr(f'{g}/access_log.jsonl', ''.join(json.dumps(dict(path=f'x{i}', role='structural-check', sha256='0' * 64)) + '\n' for i in range(7)))
    if pre_files: pre_files(g, root)
    ra, rb = ROWS_B[system]; n = ra + rb
    rep = dict(schema='strata_ids/1', system=system, groups_spec='all', group_ids=list(range(120)), card_file='on_kayit/Z1B_TANIM_KARTI.md', card_sha256=Z1B_PIN,
               k4=dict(source='x', K4_families=['C2-F'], quantile='q', assignment='a', n=51840, q1_hex='0x1.4a5befe2e66a6p+1', q2_hex='0x1.205a764bb7c51p+3', numpy_version='2.3.5'),
               rows={'S-a': {'train': dict(n_rows=8640)}, 'S-b': {'train': dict(n_rows=69157)}}, rows_total={'S-a': ra, 'S-b': rb}, n_table_rows=n,
               preconditions=dict(passed=True, row_counts_checked=True, expected_rows={'S-a': ra, 'S-b': rb}, points_union_n=3600, points_expected=3600, note='x'),
               counts=dict(columns=['split', 'stage', 'n'], rows=[['train', 'sa', 8640], ['val', 'sa', ra - 8640], ['train', 'sb', rb - 1]] + [['test', 'sb', 1]], rule='x'),
               counts_l3=dict(columns=['topology_id', 'K3_family', 'split', 'n'], rows=[['base', 'clean', 'train', ra], ['base', 'C1', 'train', rb]], rule='x'),
               hygiene=dict(x='y'), source_sha256=dict(card=Z1B_PIN))
    if pre_rep: pre_rep(rep)
    wr(f'{g}/report.json', json.dumps(rep, indent=1, ensure_ascii=False))
    prod = sha(f'{root}/generator/strata_ids.py'); ct_rel = f'runs/strata_codetest_{prod[:8]}/report.json'
    wr(f'{root}/{ct_rel}', json.dumps(dict(all_pass=True, card_sha256=Z1B_PIN, code=dict(file='generator/strata_ids.py', sha256=prod), test_code_sha256=sha(f'{root}/generator/code_test_strata.py'), numpy='2.3.5')))
    m = dict(schema='strata_ids/1', system=system, code_file='generator/strata_ids.py', code_sha256=prod, card_file='on_kayit/Z1B_TANIM_KARTI.md', card_sha256=Z1B_PIN, groups_spec='all',
             group_ids=list(range(120)), columns=['record_id'], files={fn: sha(f'{g}/{fn}') for fn in ('strata_ids.npz', 'report.json', 'access_log.jsonl')}, n_table_rows=n,
             source_files={'runs/x/records_g0.npz': '1' * 64}, graph_record_files={'runs/x/graph_records_sa_g0.npz': '2' * 64}, points_files={p: sha(f'{root}/{p}') for p in S['points']},
             constants_sha256=sha(f'{root}/{S["constants"]}'), sa_manifest_sha256='3' * 64, locks={p: sha(f'{root}/{p}') for p in S['locks']}, numpy='2.3.5', python='3.12.10',
             blas_env=dict(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1'), access_log_entries=7)
    if pre_man: pre_man(m, g, root)
    wr(f'{g}/manifest.json', json.dumps(m, indent=1, sort_keys=True))
    ch = {k: dict(pass_=True) for k in CHECKS_B}
    aud = dict(tool='audit_strata 1.0', system=system, run_dir=os.path.basename(g), t='x', checks=ch, warnings=['144 Z1c etiket dosyasi SHA uretici manifestinde yok'], format_assumptions=[], groups_spec='all',
               delivery_verdict=True, card_sha256_expected=Z1B_PIN, code_sha256=sha(f'{root}/generator/audit_strata.py'), counts_5b=[], counts_l3=[],
               rows={'train/a': 8640, 'val/a': ra - 8640, 'cal/a': 0, 'test/a': 0, 'train/b': 69157, 'val/b': 30000, 'cal/b': 10000, 'test/b': rb - 69157 - 40000},
               train_only=dict(cuts=dict(n=51840, q1_hex='0x1.4a5befe2e66a6p+1', q2_hex='0x1.205a764bb7c51p+3', numpy='2.3.5')), n_rows=n, pass_=True, n_checks=len(ch), failed_checks=[])
    if pre_aud: pre_aud(aud)
    jd(aud, f'{g}/audit.json')
    ar = lambda fn: f'{g}/{fn}' if abs_log else f'runs/{system}_strata_v1/{fn}'
    rows = [dict(t='x', tool='audit_strata 1.0', path=rel, sha256=sha(f'{root}/{rel}'), role='lock') for rel in S['locks']]
    rows += [dict(t='x', tool='audit_strata 1.0', path=f'y{i}', role='count', sha256='0' * 64) for i in range(3)]
    rows += [dict(t='x', tool='audit_strata 1.0', path=ar(fn), sha256=sha(f'{g}/{fn}'), role='audit-read') for fn in ('strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl')]
    rows += [dict(t='x', tool='audit_strata 1.0', path='runs/other_dir/report.json', sha256='0' * 64, role='audit-read')]    # baska klasor: yok sayilmali
    wr(f'{g}/audit_access_log.jsonl', ''.join(json.dumps(r) + '\n' for r in rows))
    return root, g

def run_sum(root, g, system, annex=ANNEX_B, extra=(), dir_=None, omit=()):
    cmd = [sys.executable, '-I', '-X', 'utf8', f'{root}/generator/write_strata_summary.py', '--system', system, '--root', root, *extra]
    if dir_ == '__OTHER__': dir_ = f'{root}/runs/other_dir'
    if dir_ == '__IEEE39__': dir_ = f'{root}/runs/ieee39_strata_v1'
    if 'dir' not in omit: cmd += ['--dir', dir_ or g]
    if 'annex' not in omit: cmd += ['--annex', annex if os.path.isabs(annex) else f'{root}/{annex}']
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'))
    return r.returncode, (r.stdout + r.stderr).strip(), f'{root}/{SYS_B[system]["summary"]}'
def no_tmp_b(root): return not any('.tmp' in f for f in os.listdir(f'{root}/on_kayit'))

def build_b(tag, system, post=None, summary=True, **hooks):
    root, g = make_root_b(tag, system, **hooks)
    if summary:
        c, o, sp = run_sum(root, g, system); assert c == 0, f'summary build failed for {tag}: {o}'
    if post: post(g, root)
    return root, g

def case_b(name, system, expect, post=None, text=None, run_kw=None, **kw):
    root, g = build_b(name, system, post, **kw)
    code, out, ldir = run(root, g, system, **{**dict(package='Z1b', card=ANNEX_B), **(run_kw or {})})
    w = wrote(ldir)
    if expect == 'write': ok = code == 0 and w
    elif expect == 'dry': ok = code == 0 and not w and 'DRY' in out
    else: ok = code != 0 and not w and (text is None or text in out)
    res.append(dict(case=name, system=system, expected=expect, exit=code, wrote=w, ok=bool(ok), msg=(out.splitlines()[-1][:170] if out else '')))
    return root, g, ldir, out

def case_s(name, system, expect, post=None, text=None, run_kw=None, **kw):
    """write_strata_summary.py vakası (özet henüz yok)."""
    root, g = build_b(name, system, post, summary=False, **kw)
    code, out, sp = run_sum(root, g, system, **(run_kw or {}))
    w = os.path.exists(sp) or not no_tmp_b(root)
    if expect == 'write': ok = code == 0 and os.path.exists(sp) and no_tmp_b(root)
    elif expect == 'dry': ok = code == 0 and not w and 'DRY' in out
    else: ok = code != 0 and not w and (text is None or text in out)
    res.append(dict(case=name, system=system, expected=expect, exit=code, wrote=w, ok=bool(ok), msg=(out.splitlines()[-1][:170] if out else '')))
    return root, g, sp, out

def jmut(rel_fn):
    def mk(fn):
        def m_(g, root):
            p = rel_fn(g, root); o = jl(p); fn(o); jd(o, p)
        return m_
    return mk
repb = jmut(lambda g, root: f'{g}/report.json'); manb = jmut(lambda g, root: f'{g}/manifest.json'); audb = jmut(lambda g, root: f'{g}/audit.json')
def sumb(system, canonical=True):
    def mk(fn):
        def m_(g, root):
            p = f'{root}/{SYS_B[system]["summary"]}'; o = jl(p); fn(o)
            open(p, 'wb').write((json.dumps(o, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8') if canonical else json.dumps(o).encode('utf-8'))
        return m_
    return mk
def append(path_fn, txt='\n# changed\n'):
    def m_(g, root): open(path_fn(g, root), 'a', encoding='utf-8').write(txt)
    return m_
def remove(path_fn):
    def m_(g, root): os.remove(path_fn(g, root))
    return m_
def both(*fns):
    def m_(g, root):
        for f in fns: f(g, root)
    return m_
def aud_check(name, **kv):
    return audb(lambda a: a['checks'][name].update(kv))

# ---- write_strata_summary.py: positive / dry / format
for s in ('ieee14', 'ieee39'):
    root, g, sp, out = case_s(f'b_sum_positive_{s}', s, 'write')
    if os.path.exists(sp):
        o = jl(sp); rep = jl(f'{g}/report.json'); raw = open(sp, 'rb').read()
        chk = dict(keys=set(o) == SKEYS, canon=raw == (json.dumps(o, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8'),
                   head=o['schema'] == 'z1b_summary_v1' and o['system'] == s and o['source_v8'] == SYS_B[s]['v8'] and o['run_dir'] == f'runs/{s}_strata_v1' and o['audit_verdict'] == 'PASS' and o['audit_n_checks'] == 50,
                   cards=o['card_def_file'] == 'on_kayit/Z1B_TANIM_KARTI.md' and o['card_def_sha256'] == Z1B_PIN == sha(f'{root}/on_kayit/Z1B_TANIM_KARTI.md') and o['annex_file'] == ANNEX_B and o['annex_sha256'] == sha(f'{root}/{ANNEX_B}'),
                   strata=o['strata'] == {'K1': 'group_band', 'K2': 'topology_id: base/n1', 'K3': 'attack_family', 'K4': 'target_magnitude tersilleri (kart §3)', 'K5': 'dos_rate (D1), len(rtu_lost) (D2)', 'K6': 'points.json event_type'},
                   copies=o['k4'] == rep['k4'] and o['counts'] == rep['counts'] and o['counts_l3'] == rep['counts_l3'] and o['rows_total'] == rep['rows_total'] == dict(zip(('S-a', 'S-b'), ROWS_B[s])),
                   run_files=o['run_files'] == {f: sha(f'{g}/{f}') for f in Z1B_FOLDER} and sorted(o['run_files']) == sorted(Z1B_FOLDER),
                   val_note=o['val_note'] == 'Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır (kart §1).',
                   writer=o['writer_file'] == 'generator/write_strata_summary.py' and o['writer_sha256'] == sha(f'{root}/generator/write_strata_summary.py') == sha(f'{REPO}/generator/write_strata_summary.py'),
                   printed_sha=sha(sp) in out, name_ok=sp.endswith(SYS_B[s]['summary']))
        res.append(dict(case=f'b_sum_positive_content_{s}', ok=all(chk.values()), checks=chk))
case_s('b_sum_dry_ieee14', 'ieee14', 'dry', run_kw=dict(extra=['--dry']))
case_s('b_sum_dry_ieee39', 'ieee39', 'dry', run_kw=dict(extra=['--dry']))
root, g = build_b('b_sum_overwrite', 'ieee14', summary=False)
k1, o1, sp = run_sum(root, g, 'ieee14'); s1 = sha(sp) if os.path.exists(sp) else None
k2, o2, _ = run_sum(root, g, 'ieee14')
k2d, o2d, _ = run_sum(root, g, 'ieee14', extra=['--dry'])
res.append(dict(case='b_sum_refuse_overwrite_existing', ok=(k1 == 0 and k2 != 0 and k2d != 0 and 'zaten var' in o2 and 'zaten var' in o2d and sha(sp) == s1 and no_tmp_b(root)), msg=o2.splitlines()[-1][:170]))
# ---- write_strata_summary.py: refusals (hiçbir şey yazılmaz)
case_s('b_sum_refuse_pass_false', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('pass_', False), text='pass_')
case_s('b_sum_refuse_delivery_false', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('delivery_verdict', False), text='delivery_verdict')
case_s('b_sum_refuse_groups_list', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('groups_spec', [1, 2, 3]), text='groups_spec')
case_s('b_sum_refuse_failed_checks', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('failed_checks', ['row_set']), text='failed_checks')
case_s('b_sum_refuse_check_failed', 'ieee14', 'refuse', pre_aud=lambda a: a['checks']['row_set'].__setitem__('pass_', False), text='row_set')
case_s('b_sum_refuse_check_skipped', 'ieee14', 'refuse', pre_aud=lambda a: a['checks']['pre_row_totals'].__setitem__('skipped', True), text='atlanmış')
case_s('b_sum_refuse_audit_system', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('system', 'ieee39'), text='sistemi')
case_s('b_sum_refuse_audit_code_sha', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('code_sha256', '0' * 64), text='audit_strata.py')
case_s('b_sum_refuse_auditor_changed_on_disk', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/audit_strata.py'), text='audit_strata.py')
case_s('b_sum_refuse_report_card_sha', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('card_sha256', '9' * 64), text='card_sha256')
case_s('b_sum_refuse_manifest_card_sha', 'ieee14', 'refuse', pre_man=lambda m, g, root: m.__setitem__('card_sha256', '9' * 64), text='card_sha256')
case_s('b_sum_refuse_def_card_changed_on_disk', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/on_kayit/Z1B_TANIM_KARTI.md'), text='tanım kartı')
case_s('b_sum_refuse_rows_total_wrong', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('rows_total', {'S-a': 8640, 'S-b': 69157}), text='rows_total')
case_s('b_sum_refuse_rows_total_other_system', 'ieee39', 'refuse', pre_rep=lambda r: r.__setitem__('rows_total', {'S-a': 14400, 'S-b': 115262}), text='rows_total')
case_s('b_sum_refuse_report_system', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('system', 'ieee39'), text='sistemi')
case_s('b_sum_refuse_manifest_files_sha', 'ieee14', 'refuse', pre_man=lambda m, g, root: m['files'].__setitem__('strata_ids.npz', '1' * 64), text='files SHA')
case_s('b_sum_refuse_extra_file', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{g}/notes.txt', 'x'), text='beklenmeyen')
case_s('b_sum_refuse_subfolder', 'ieee14', 'refuse', post=lambda g, root: os.makedirs(f'{g}/sub'), text='alt klasör')
case_s('b_sum_refuse_missing_file', 'ieee14', 'refuse', post=remove(lambda g, root: f'{g}/audit_access_log.jsonl'), text='zorunlu dosya')
case_s('b_sum_refuse_annex_is_def_card', 'ieee14', 'refuse', run_kw=dict(annex='on_kayit/Z1B_TANIM_KARTI.md'), text='--annex yalnız')
case_s('b_sum_refuse_annex_other', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/BASKA.md', 'x'), run_kw=dict(annex='on_kayit/BASKA.md'), text='--annex yalnız')
case_s('b_sum_refuse_annex_missing', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/{ANNEX_B}'), text='koşu eki')
case_s('b_sum_refuse_dir_other', 'ieee14', 'refuse', run_kw=dict(dir_='__OTHER__'), text='--dir yalnız')
case_s('b_sum_refuse_dir_wrong_system', 'ieee14', 'refuse', run_kw=dict(dir_='__IEEE39__'), text='--dir yalnız')
case_s('b_sum_refuse_missing_args', 'ieee14', 'refuse', run_kw=dict(omit=('annex',)))
case_s('b_sum_refuse_report_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/report.json', '{bad'), text='report.json')

# ---- Z1b kilidi: pozitif yazımlar
for s in ('ieee14', 'ieee39'):
    root, g, ldir, out = case_b(f'b_positive_{s}', s, 'write')
    names = os.listdir(ldir) if os.path.isdir(ldir) else []
    if names:
        L = jl(f'{ldir}/{names[0]}'); S = SYS_B[s]; rep = jl(f'{g}/report.json'); man_ = jl(f'{g}/manifest.json'); aud_ = jl(f'{g}/audit.json'); prod = sha(f'{root}/generator/strata_ids.py')
        chk = dict(name_ok=names == [S['lock_out']], keys=set(L) == ZKEYS, scope=L['scope'] == 'Z1-b değerlendirme katmanları',
                   head=L['package'] == 'Z1b' and L['system'] == s and L['source_v8'] == S['v8'] and L['dir'] == f'runs/{s}_strata_v1',
                   files=L['files'] == {f: sha(f'{g}/{f}') for f in Z1B_FOLDER} and L['n_files'] == 6 == len(os.listdir(g)),
                   producer=L['producer_code_file'] == 'generator/strata_ids.py' and L['producer_code_sha256'] == prod == man_['code_sha256'],
                   auditor=L['auditor_code_file'] == 'generator/audit_strata.py' and L['auditor_code_sha256'] == sha(f'{root}/generator/audit_strata.py') == aud_['code_sha256'],
                   codetest=L['codetest_file'] == 'generator/code_test_strata.py' and L['codetest_sha256'] == sha(f'{root}/generator/code_test_strata.py')
                            and L['codetest_report_file'] == f'runs/strata_codetest_{prod[:8]}/report.json' and L['codetest_report_sha256'] == sha(f'{root}/{L["codetest_report_file"]}'),
                   selftest=L['selftest_file'] == 'generator/selftest_audit_strata.py' and L['selftest_sha256'] == sha(f'{root}/generator/selftest_audit_strata.py'),
                   audit=L['audit_verdict'] == 'PASS' and L['audit_n_checks'] == 50 and L['audit_failed'] == [] and L['audit_warnings'] == aud_['warnings'],
                   rows_k4=L['rows_total'] == rep['rows_total'] and L['k4'] == rep['k4'],
                   points=L['points_files'] == man_['points_files'] == {p: sha(f'{root}/{p}') for p in S['points']} and len(L['points_files']) == 2,
                   constants=L['constants_file'] == S['constants'] and L['constants_sha256'] == man_['constants_sha256'] == sha(f'{root}/{S["constants"]}'),
                   locks=L['lock_files'] == man_['locks'] == {p: sha(f'{root}/{p}') for p in S['locks']} and L['n_lock_files'] == 5,
                   summary=L['summary_file'] == S['summary'] and L['summary_sha256'] == sha(f'{root}/{S["summary"]}'),
                   summary_writer=L['summary_writer_file'] == 'generator/write_strata_summary.py' and L['summary_writer_sha256'] == sha(f'{root}/generator/write_strata_summary.py') == jl(f'{root}/{S["summary"]}')['writer_sha256'],
                   plan=L['plan_file'] == 'plan_taslak/ZENGINLESTIRME_PLANI_Z1.md' and L['plan_sha256'] == sha(f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'),
                   card=L['card_file'] == ANNEX_B and L['card_sha256'] == sha(f'{root}/{ANNEX_B}'),
                   card_def=L['card_def_file'] == 'on_kayit/Z1B_TANIM_KARTI.md' and L['card_def_sha256'] == Z1B_PIN,
                   text=L['gate'] == 'scratch gate' and L['decisions'] == 'scratch decisions' and L['open_items'] == ['oi-1', 'oi-2'],
                   writer=L['writer'] == 'generator/write_lock_z1.py' and L['writer_sha256'] == sha(W),
                   printed_sha=sha(f'{ldir}/{names[0]}') in out, no_tmp=not any('.tmp' in x for x in os.listdir(ldir)))
        res.append(dict(case=f'b_positive_content_{s}', ok=all(chk.values()), checks=chk, out_name=names[0]))
case_b('b_dry_ieee14', 'ieee14', 'dry', run_kw=dict(extra=['--dry']))
case_b('b_dry_ieee39', 'ieee39', 'dry', run_kw=dict(extra=['--dry']))

# ---- Z1b kilidi: audit.json
for s in ('ieee14', 'ieee39'):
    case_b(f'b_refuse_pass_false_{s}', s, 'refuse', post=audb(lambda a: (a.__setitem__('pass_', False), a.__setitem__('failed_checks', ['row_set']))), text='pass_')
case_b('b_refuse_pass_false_only', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('pass_', False)), text='pass_')
case_b('b_refuse_delivery_verdict_false', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('delivery_verdict', False)), text='delivery_verdict')
case_b('b_refuse_delivery_verdict_missing', 'ieee14', 'refuse', post=audb(lambda a: a.pop('delivery_verdict')), text='delivery_verdict')
case_b('b_refuse_groups_subset_run', 'ieee14', 'refuse', post=audb(lambda a: (a.__setitem__('groups_spec', [2, 3, 4]), a.__setitem__('delivery_verdict', False))), text='delivery_verdict')
case_b('b_refuse_groups_list_with_delivery_true', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('groups_spec', [2, 3, 4])), text='groups_spec')
case_b('b_refuse_failed_checks_nonempty', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('failed_checks', ['row_set'])), text='failed_checks')
case_b('b_refuse_check_failed', 'ieee14', 'refuse', post=aud_check('row_order', pass_=False), text='row_order')
case_b('b_refuse_check_skipped', 'ieee14', 'refuse', post=aud_check('pre_row_totals', skipped=True), text='atlanmış')
case_b('b_refuse_required_check_missing', 'ieee14', 'refuse', post=audb(lambda a: (a['checks'].pop('own_access'), a.__setitem__('n_checks', len(a['checks'])))), text='zorunlu denetim')
case_b('b_refuse_n_checks_mismatch', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('n_checks', 49)), text='n_checks')
case_b('b_refuse_auditor_code_sha_mismatch', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('code_sha256', '0' * 64)), text='audit_strata.py')
case_b('b_refuse_auditor_changed_on_disk', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/audit_strata.py'), text='audit_strata.py')
case_b('b_refuse_audit_system_mismatch', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('system', 'ieee39')), text='sistemi')
case_b('b_refuse_audit_run_dir_other', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('run_dir', 'ieee14')), text='run_dir')
case_b('b_refuse_audit_card_expected', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('card_sha256_expected', '0' * 64)), text='card_sha256_expected')
case_b('b_refuse_audit_warnings_not_text', 'ieee14', 'refuse', post=audb(lambda a: a.__setitem__('warnings', [1, 2])), text='warnings')
case_b('b_refuse_audit_cuts_vs_report', 'ieee14', 'refuse', post=audb(lambda a: a['train_only']['cuts'].__setitem__('q1_hex', '0x1.0p+0')), text='train_only.cuts')
case_b('b_refuse_audit_rows_vs_report', 'ieee14', 'refuse', post=audb(lambda a: a['rows'].__setitem__('train/a', 8641)), text='satır sayıları')
case_b('b_refuse_audit_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/audit.json', '{bad'), text='audit.json')

# ---- Z1b kilidi: klasör içeriği
case_b('b_refuse_extra_file', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/notes.txt', 'x'), text='beklenmeyen')
case_b('b_refuse_extra_file_before_audit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{g}/notes.txt', 'x'), summary=False, text='beklenmeyen')
case_b('b_refuse_subfolder', 'ieee14', 'refuse', post=lambda g, root: os.makedirs(f'{g}/sub'), text='alt klasör')
for fn in Z1B_FOLDER: case_b(f'b_refuse_missing_{fn.split(".")[0]}', 'ieee14', 'refuse', post=remove(lambda g, root, fn=fn: f'{g}/{fn}'), text='zorunlu dosya')
case_b('b_refuse_lock_file_inside_dir', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/analiz_kumesi_kilidi_ieee14_ek_Z1b.json', '{}'), text='beklenmeyen')

# ---- Z1b kilidi: report.json
case_b('b_refuse_report_system', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('system', 'ieee39')), text='sistemi')
case_b('b_refuse_report_groups_spec', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('groups_spec', 'train')), text='groups_spec')
case_b('b_refuse_report_schema', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('schema', 'x/1')), text='schema')
case_b('b_refuse_report_card_sha', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('card_sha256', '9' * 64)), text='card_sha256')
case_b('b_refuse_report_rows_total_ieee14', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('rows_total', {'S-a': 8640, 'S-b': 69157})), text='rows_total')
case_b('b_refuse_report_rows_total_ieee39_with_ieee14_counts', 'ieee39', 'refuse', post=repb(lambda r: r.__setitem__('rows_total', {'S-a': 14400, 'S-b': 115262})), text='rows_total')
case_b('b_refuse_report_rows_total_ieee14_with_ieee39_counts', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('rows_total', {'S-a': 14400, 'S-b': 116800})), text='rows_total')
case_b('b_refuse_report_rows_total_sa_off_by_one', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('rows_total', {'S-a': 14401, 'S-b': 115262})), text='rows_total')
case_b('b_refuse_report_n_table_rows', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('n_table_rows', 5)), text='n_table_rows')
case_b('b_refuse_report_row_counts_unchecked', 'ieee14', 'refuse', post=repb(lambda r: r['preconditions'].__setitem__('row_counts_checked', False)), text='preconditions')
case_b('b_refuse_report_k4_missing', 'ieee14', 'refuse', post=repb(lambda r: r.pop('k4')), text='k4')
case_b('b_refuse_report_k4_n_zero', 'ieee14', 'refuse', post=repb(lambda r: r['k4'].__setitem__('n', 0)), text='k4')
case_b('b_refuse_report_counts_sum', 'ieee14', 'refuse', post=repb(lambda r: r['counts']['rows'][0].__setitem__(-1, 1)), text='counts')
case_b('b_refuse_report_counts_l3_sum', 'ieee14', 'refuse', post=repb(lambda r: r['counts_l3']['rows'][0].__setitem__(-1, 1)), text='counts_l3')
case_b('b_refuse_report_group_ids_short', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('group_ids', list(range(72)))), text='group_ids')
case_b('b_refuse_tampered_report', 'ieee14', 'refuse', post=repb(lambda r: r.__setitem__('n_tamper', 1)), text='files SHA')
case_b('b_refuse_tampered_access_log', 'ieee14', 'refuse', post=append(lambda g, root: f'{g}/access_log.jsonl', '\n'), text='files SHA')
case_b('b_refuse_tampered_npz', 'ieee14', 'refuse', post=append(lambda g, root: f'{g}/strata_ids.npz', 'x'), text='files SHA')

# ---- Z1b kilidi: manifest.json (P-3 dahil)
case_b('b_refuse_manifest_system', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('system', 'ieee39')), text='sistemi')
case_b('b_refuse_manifest_groups_spec_train', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('groups_spec', 'train')), text='groups_spec')
case_b('b_refuse_manifest_schema', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('schema', 'x/1')), text='schema')
case_b('b_refuse_manifest_code_sha_P3', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('code_sha256', '0' * 64)), text='strata_ids.py')
case_b('b_refuse_manifest_code_file', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('code_file', 'generator/other.py')), text='code_file')
case_b('b_refuse_producer_changed_on_disk_P3', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/strata_ids.py'), text='strata_ids.py')
case_b('b_refuse_manifest_card_sha', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('card_sha256', '8' * 64)), text='card_sha256')
case_b('b_refuse_manifest_card_file', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('card_file', ANNEX_B)), text='card_file')
case_b('b_refuse_manifest_group_ids', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('group_ids', list(range(1, 121)))), text='group_ids')
case_b('b_refuse_manifest_n_table_rows', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('n_table_rows', 7)), text='n_table_rows')
case_b('b_refuse_manifest_files_key_missing', 'ieee14', 'refuse', post=manb(lambda m: m['files'].pop('access_log.jsonl')), text='files anahtarları')
case_b('b_refuse_manifest_files_extra_key', 'ieee14', 'refuse', post=manb(lambda m: m['files'].__setitem__('audit.json', '1' * 64)), text='files anahtarları')
case_b('b_refuse_manifest_files_sha', 'ieee14', 'refuse', post=manb(lambda m: m['files'].__setitem__('report.json', '1' * 64)), text='files SHA')
case_b('b_refuse_manifest_access_log_entries', 'ieee14', 'refuse', post=manb(lambda m: m.__setitem__('access_log_entries', 8)), text='access_log_entries')
case_b('b_refuse_manifest_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/manifest.json', '{bad'), text='manifest.json')
for s in ('ieee14', 'ieee39'):
    S = SYS_B[s]
    case_b(f'b_refuse_points_sha_manifest_{s}', s, 'refuse', post=manb(lambda m, S=S: m['points_files'].__setitem__(S['points'][0], '1' * 64)), text='points_files SHA')
    case_b(f'b_refuse_points_changed_on_disk_{s}', s, 'refuse', post=append(lambda g, root, S=S: f'{root}/{S["points"][1]}'), text='points_files SHA')
    case_b(f'b_refuse_points_main_lock_mismatch_{s}', s, 'refuse', post=lambda g, root, S=S: wr(f'{root}/{S["locks"][0]}', json.dumps(dict(sha256={S['points'][0]: sha(f'{root}/{S["points"][0]}'), S['points'][1]: '5' * 64}))), text='ana kilit')
    case_b(f'b_refuse_constants_sha_manifest_{s}', s, 'refuse', post=manb(lambda m: m.__setitem__('constants_sha256', '1' * 64)), text='constants_sha256')
    case_b(f'b_refuse_constants_changed_on_disk_{s}', s, 'refuse', post=append(lambda g, root, S=S: f'{root}/{S["constants"]}'), text='constants_sha256')
    case_b(f'b_refuse_constants_sb_lock_mismatch_{s}', s, 'refuse', post=lambda g, root, S=S: wr(f'{root}/{S["locks"][3]}', json.dumps(dict(static_b_files={'constants.json': '6' * 64}))), text='Sb kilidi')
    case_b(f'b_refuse_lock_missing_z1c_{s}', s, 'refuse', post=manb(lambda m, S=S: m['locks'].pop(S['locks'][4])), text='locks anahtarları')
    case_b(f'b_refuse_lock_sha_manifest_{s}', s, 'refuse', post=manb(lambda m, S=S: m['locks'].__setitem__(S['locks'][2], '5' * 64)), text='lock_files SHA')
    case_b(f'b_refuse_lock_changed_on_disk_{s}', s, 'refuse', post=append(lambda g, root, S=S: f'{root}/{S["locks"][1]}', ' '), text='lock_files SHA')
    case_b(f'b_refuse_lock_missing_on_disk_{s}', s, 'refuse', post=remove(lambda g, root, S=S: f'{root}/{S["locks"][4]}'), text='kaynak kilit')
case_b('b_refuse_points_key_missing', 'ieee14', 'refuse', post=manb(lambda m: m['points_files'].pop(SYS_B['ieee14']['points'][1])), text='points_files anahtarları')
case_b('b_refuse_points_missing_on_disk', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/{SYS_B["ieee14"]["points"][0]}'), text='points dosyası')
case_b('b_refuse_root_lock_missing', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/{SYS_B["ieee14"]["locks"][0]}'), text='ana kilit')

# ---- Z1b kilidi: kod sınaması raporu ve kod dosyaları
def ct_path(root): return f'{root}/runs/strata_codetest_{sha(f"{root}/generator/strata_ids.py")[:8]}/report.json'
case_b('b_refuse_codetest_report_missing', 'ieee14', 'refuse', post=lambda g, root: os.remove(ct_path(root)), text='kod sınaması raporu yok')
case_b('b_refuse_codetest_all_pass_false', 'ieee14', 'refuse', post=lambda g, root: jd(dict(jl(ct_path(root)), all_pass=False), ct_path(root)), text='all_pass')
case_b('b_refuse_codetest_all_pass_missing', 'ieee14', 'refuse', post=lambda g, root: jd({k: v for k, v in jl(ct_path(root)).items() if k != 'all_pass'}, ct_path(root)), text='all_pass')
case_b('b_refuse_codetest_code_sha_mismatch', 'ieee14', 'refuse', post=lambda g, root: jd(dict(jl(ct_path(root)), code=dict(file='generator/strata_ids.py', sha256='0' * 64)), ct_path(root)), text='code.sha256')
case_b('b_refuse_codetest_test_code_sha', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/code_test_strata.py'), text='code_test_strata.py')
case_b('b_refuse_codetest_card_sha', 'ieee14', 'refuse', post=lambda g, root: jd(dict(jl(ct_path(root)), card_sha256='0' * 64), ct_path(root)), text='card_sha256')
for f in ('selftest_audit_strata.py', 'code_test_strata.py', 'audit_strata.py', 'strata_ids.py', 'write_strata_summary.py'):
    case_b(f'b_refuse_code_file_missing_{f.split(".")[0]}', 'ieee14', 'refuse', post=remove(lambda g, root, f=f: f'{root}/generator/{f}'), text=f'{f} yok')
case_b('b_refuse_card_def_changed_on_disk', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/on_kayit/Z1B_TANIM_KARTI.md'), text='tanım kartı')
case_b('b_refuse_card_def_missing_on_disk', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/on_kayit/Z1B_TANIM_KARTI.md'), text='tanım kartı')

# ---- Z1b kilidi: özet dosyası
S14 = SYS_B['ieee14']
case_b('b_refuse_summary_missing', 'ieee14', 'refuse', summary=False, text='özet dosyası yok')
case_b('b_refuse_summary_deleted', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/{S14["summary"]}'), text='özet dosyası yok')
case_b('b_refuse_summary_extra_key', 'ieee14', 'refuse', post=sumb('ieee14')(lambda o: o.__setitem__('extra', 1)), text='anahtar kümesi')
case_b('b_refuse_summary_key_missing', 'ieee14', 'refuse', post=sumb('ieee14')(lambda o: o.pop('val_note')), text='anahtar kümesi')
for k, v in (('schema', 'z1b_summary_v2'), ('system', 'ieee39'), ('source_v8', '88d748d4'), ('card_def_file', 'x'), ('card_def_sha256', '0' * 64), ('annex_file', 'x'), ('annex_sha256', '0' * 64), ('strata', {'K1': 'x'}),
             ('k4', {'n': 1}), ('counts', {}), ('counts_l3', {}), ('rows_total', {'S-a': 1, 'S-b': 2}), ('run_dir', 'runs/ieee39_strata_v1'), ('run_files', {}), ('audit_n_checks', 49), ('audit_verdict', 'FAIL'),
             ('val_note', 'x'), ('writer_file', 'x'), ('writer_sha256', '0' * 64)):
    case_b(f'b_refuse_summary_{k}_wrong', 'ieee14', 'refuse', post=sumb('ieee14')(lambda o, k=k, v=v: o.__setitem__(k, v)), text='özet içeriği')
case_b('b_refuse_summary_run_files_sha', 'ieee14', 'refuse', post=sumb('ieee14')(lambda o: o['run_files'].__setitem__('report.json', '1' * 64)), text='özet içeriği')
case_b('b_refuse_summary_k4_hex', 'ieee14', 'refuse', post=sumb('ieee14')(lambda o: o['k4'].__setitem__('q1_hex', '0x1.0p+0')), text='özet içeriği')
case_b('b_refuse_summary_counts_cell', 'ieee14', 'refuse', post=sumb('ieee14')(lambda o: o['counts']['rows'][0].__setitem__(-1, 1)), text='özet içeriği')
case_b('b_refuse_summary_noncanonical_format', 'ieee14', 'refuse', post=sumb('ieee14', canonical=False)(lambda o: None), text='biçiminde değil')
case_b('b_refuse_summary_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{root}/{S14["summary"]}', '{bad'), text='çözümlenemedi')
case_b('b_refuse_summary_writer_changed_on_disk', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/write_strata_summary.py'), text='özet içeriği')
case_b('b_refuse_annex_changed_after_summary', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/{ANNEX_B}', 'edit'), text='özet içeriği')
case_b('b_refuse_summary_ieee39_name_for_ieee14', 'ieee14', 'refuse', post=lambda g, root: (shutil.move(f'{root}/{S14["summary"]}', f'{root}/on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json')), text='özet dosyası yok')

# ---- Z1b: denetimin okuduğu baytlara bağ (kart B-1/R-1, şartname §6): audit_access_log.jsonl role == 'audit-read'
def resync(system):
    """Denetimden SONRA değiştirilmiş report/npz/access_log/manifest için manifest.files ve (varsa) özeti yeniden eşitler: yalnız audit-read bağı yakalayabilir."""
    def m_(g, root):
        m = jl(f'{g}/manifest.json'); m['files'] = {fn: sha(f'{g}/{fn}') for fn in ('strata_ids.npz', 'report.json', 'access_log.jsonl')}; jd(m, f'{g}/manifest.json')
        p = f'{root}/{SYS_B[system]["summary"]}'
        if os.path.exists(p):
            o = jl(p); rep = jl(f'{g}/report.json')
            for k in ('k4', 'counts', 'counts_l3', 'rows_total'): o[k] = rep[k]
            o['run_files'] = {f: sha(f'{g}/{f}') for f in Z1B_FOLDER}
            open(p, 'wb').write((json.dumps(o, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8'))
    return m_
def resync_sum(system):
    """Yalnız özetin run_files'ını (audit_access_log.jsonl SHA'sı değişti) yeniden eşitler; koşu klasöründeki denetlenmiş baytlara dokunmaz."""
    def m_(g, root):
        p = f'{root}/{SYS_B[system]["summary"]}'; o = jl(p); o['run_files'] = {f: sha(f'{g}/{f}') for f in Z1B_FOLDER}
        open(p, 'wb').write((json.dumps(o, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8'))
    return m_
def swap_counts(r): r['counts']['rows'][0][-1] -= 1; r['counts']['rows'][1][-1] += 1
def drop_ar(name): return rewrite_log(lambda rows: [r for r in rows if not (r.get('role') == 'audit-read' and r['path'].endswith('/' + name))])
def stale_ar(name, sh='6' * 64):
    def f(rows):
        for r in rows:
            if r.get('role') == 'audit-read' and r['path'].endswith('/' + name): r['sha256'] = sh
        return rows
    return rewrite_log(f)
def dup_ar(name):
    def f(rows):
        d = [r for r in rows if r.get('role') == 'audit-read' and r['path'].endswith('/' + name)][0]
        return rows + [dict(d, sha256='7' * 64)]
    return rewrite_log(f)
def dup_ar_same(name):
    def f(rows):
        d = [r for r in rows if r.get('role') == 'audit-read' and r['path'].endswith('/' + name)][0]
        return rows + [dict(d)]
    return rewrite_log(f)

for s in ('ieee14', 'ieee39'):
    case_b(f'b_refuse_ar_report_changed_after_audit_resynced_{s}', s, 'refuse', post=both(repb(swap_counts), resync(s)), text='audit-read')
    case_b(f'b_refuse_ar_npz_changed_after_audit_resynced_{s}', s, 'refuse', post=both(append(lambda g, root: f'{g}/strata_ids.npz', 'x'), resync(s)), text='audit-read')
    case_s(f'b_sum_refuse_ar_report_changed_after_audit_{s}', s, 'refuse', post=both(repb(swap_counts), resync(s)), text='audit-read')
    case_s(f'b_sum_refuse_ar_npz_changed_after_audit_{s}', s, 'refuse', post=both(append(lambda g, root: f'{g}/strata_ids.npz', 'x'), resync(s)), text='audit-read')
case_b('b_refuse_ar_access_log_changed_after_audit_resynced', 'ieee14', 'refuse', post=both(append(lambda g, root: f'{g}/access_log.jsonl', '\n'), resync('ieee14')), text='audit-read')
case_b('b_refuse_ar_manifest_changed_after_audit_resynced', 'ieee14', 'refuse', post=both(manb(lambda m: m.__setitem__('note', 'edited after audit')), resync('ieee14')), text='audit-read')
case_s('b_sum_refuse_ar_manifest_changed_after_audit', 'ieee14', 'refuse', post=both(manb(lambda m: m.__setitem__('note', 'edited after audit')), resync('ieee14')), text='audit-read')
case_s('b_sum_refuse_ar_access_log_changed_after_audit', 'ieee14', 'refuse', post=both(append(lambda g, root: f'{g}/access_log.jsonl', '\n'), resync('ieee14')), text='audit-read')
for fn in ('strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl'):
    tag = fn.split('.')[0]
    case_b(f'b_refuse_ar_entry_missing_{tag}', 'ieee14', 'refuse', post=drop_ar(fn), text='audit-read kaydı yok')
    case_s(f'b_sum_refuse_ar_entry_missing_{tag}', 'ieee14', 'refuse', post=drop_ar(fn), text='audit-read kaydı yok')
    case_b(f'b_refuse_ar_entry_stale_sha_{tag}', 'ieee14', 'refuse', post=stale_ar(fn), text='audit-read SHA')
    case_b(f'b_refuse_ar_entry_conflicting_dup_{tag}', 'ieee14', 'refuse', post=dup_ar(fn), text='audit-read SHA')
    case_s(f'b_sum_refuse_ar_entry_conflicting_dup_{tag}', 'ieee14', 'refuse', post=dup_ar(fn), text='audit-read SHA')
case_b('b_positive_ar_identical_duplicate_ok', 'ieee14', 'write', post=both(dup_ar_same('report.json'), resync_sum('ieee14')))
case_b('b_refuse_ar_extra_entry_audit_json', 'ieee14', 'refuse', post=rewrite_log(lambda rows: rows + [dict(role='audit-read', path='runs/ieee14_strata_v1/audit.json', sha256='0' * 64)]), text='beklenmeyen audit-read')
case_s('b_sum_refuse_ar_extra_entry_audit_json', 'ieee14', 'refuse', post=rewrite_log(lambda rows: rows + [dict(role='audit-read', path='runs/ieee14_strata_v1/audit.json', sha256='0' * 64)]), text='beklenmeyen audit-read')
case_b('b_refuse_ar_role_changed_to_stat', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [dict(r, role='stat') if (r.get('role') == 'audit-read' and r['path'].endswith('/report.json')) else r for r in rows]), text='audit-read kaydı yok')
case_b('b_refuse_ar_log_unparsable', 'ieee14', 'refuse', post=lambda g, root: open(f'{g}/audit_access_log.jsonl', 'a').write('{bad json\n'), text='çözümlenemedi')
case_s('b_sum_refuse_ar_log_unparsable', 'ieee14', 'refuse', post=lambda g, root: open(f'{g}/audit_access_log.jsonl', 'a').write('{bad json\n'), text='çözümlenemedi')
case_b('b_refuse_ar_log_empty', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/audit_access_log.jsonl', ''), text='audit-read kaydı yok')
case_b('b_refuse_ar_entries_point_to_other_folder', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [dict(r, path=r['path'].replace('ieee14_strata_v1', 'elsewhere')) if r.get('role') == 'audit-read' else r for r in rows]), text='audit-read kaydı yok')
case_b('b_positive_ar_abs_logpaths_ieee14', 'ieee14', 'write', abs_log=True)
case_b('b_positive_ar_abs_logpaths_ieee39', 'ieee39', 'write', abs_log=True)
case_s('b_sum_positive_ar_abs_logpaths_ieee14', 'ieee14', 'write', abs_log=True)

# ---- Z1b kilidi: argümanlar / kart / üzerine yazma / kilit klasörü
case_b('b_refuse_empty_decisions', 'ieee14', 'refuse', run_kw=dict(decisions='   '), text='--decisions')
case_b('b_refuse_empty_gate', 'ieee14', 'refuse', run_kw=dict(gate=''), text='--gate')
case_b('b_refuse_missing_decisions_arg', 'ieee14', 'refuse', run_kw=dict(omit=('decisions',)))
case_b('b_refuse_missing_gate_arg', 'ieee14', 'refuse', run_kw=dict(omit=('gate',)))
case_b('b_refuse_missing_card_arg', 'ieee14', 'refuse', run_kw=dict(omit=('card',)))
case_b('b_refuse_card_missing', 'ieee14', 'refuse', run_kw=dict(card='on_kayit/YOK.md'), text='kart dosyası yok')
case_b('b_refuse_card_is_definition_card', 'ieee14', 'refuse', run_kw=dict(card='on_kayit/Z1B_TANIM_KARTI.md'), text='yalnız on_kayit/Z1B_KOSU_EKI.md')
case_b('b_refuse_card_is_definition_card_ieee39', 'ieee39', 'refuse', run_kw=dict(card='on_kayit/Z1B_TANIM_KARTI.md'), text='yalnız on_kayit/Z1B_KOSU_EKI.md')
case_b('b_refuse_card_is_z1c_eki', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/Z1C_KOSU_EKI.md', 'x'), run_kw=dict(card='on_kayit/Z1C_KOSU_EKI.md'), text='yalnız on_kayit/Z1B_KOSU_EKI.md')
case_b('b_refuse_card_is_z1a_card', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/Z1A_KOSU_KARTI.md', 'x'), run_kw=dict(card='on_kayit/Z1A_KOSU_KARTI.md'), text='yalnız on_kayit/Z1B_KOSU_EKI.md')
case_b('b_refuse_card_other_file_in_on_kayit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/BASKA.md', 'x'), run_kw=dict(card='on_kayit/BASKA.md'), text='yalnız on_kayit/Z1B_KOSU_EKI.md')
case_b('b_refuse_card_outside_on_kayit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/plan_taslak/Z1B_KOSU_EKI.md', 'x'), run_kw=dict(card='plan_taslak/Z1B_KOSU_EKI.md'), text='on_kayit')
case_b('b_refuse_plan_missing', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'), text='plan dosyası')
root, g = build_b('b_overwrite', 'ieee14')
k1, o1, ld = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B); f = f'{ld}/{SYS_B["ieee14"]["lock_out"]}'; s1 = sha(f) if os.path.exists(f) else None
k2, o2, _ = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B, decisions='different')
res.append(dict(case='b_refuse_overwrite_existing_lock', ok=(k1 == 0 and k2 != 0 and 'zaten var' in o2 and sha(f) == s1 and not any('.tmp' in x for x in os.listdir(ld))), exit=k2, msg=o2.splitlines()[-1][:170]))
root, g = build_b('b_overwrite_dry', 'ieee14')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/{SYS_B["ieee14"]["lock_out"]}', 'w').write('{"pre": "existing"}')
k3, o3, ld3 = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B, extra=['--dry'])
res.append(dict(case='b_refuse_overwrite_existing_lock_dry', ok=(k3 != 0 and 'zaten var' in o3 and open(f'{ld3}/{SYS_B["ieee14"]["lock_out"]}').read() == '{"pre": "existing"}'), exit=k3, msg=o3.splitlines()[-1][:170]))
root, g = build_b('b_second_lock', 'ieee39')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/analiz_kumesi_kilidi_ieee39_ek_Z1b_deadbeef.json', 'w').write('{}')
k4_, o4, ld4 = run(root, g, 'ieee39', package='Z1b', card=ANNEX_B)
res.append(dict(case='b_refuse_second_lock_same_package_system', ok=(k4_ != 0 and 'ikinci kilit' in o4 and os.listdir(ld4) == ['analiz_kumesi_kilidi_ieee39_ek_Z1b_deadbeef.json']), exit=k4_, msg=o4.splitlines()[-1][:170]))
root, g = build_b('b_other_pkg_locks_ok', 'ieee14')
os.makedirs(f'{root}/on_kayit_out')
for nm in ('analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json'): open(f'{root}/on_kayit_out/{nm}', 'w').write('{}')
k5, o5, ld5 = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B)
res.append(dict(case='b_positive_with_existing_z1a_z1c_locks_in_dir', ok=(k5 == 0 and len(os.listdir(ld5)) == 3 and SYS_B['ieee14']['lock_out'] in os.listdir(ld5)), exit=k5, msg=o5.splitlines()[-1][:170]))
root, g = build_b('b_lockdir_inside', 'ieee14')
k6, o6, ld6 = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B, ldir=f'{g}/sub_lock')
res.append(dict(case='b_refuse_lock_dir_inside_package_dir', ok=(k6 != 0 and not os.path.exists(f'{g}/sub_lock')), exit=k6, msg=o6.splitlines()[-1][:170]))
root, g = build_b('b_sys_mismatch', 'ieee14')
k7, o7, ld7 = run(root, g, 'ieee39', package='Z1b', card=ANNEX_B)
res.append(dict(case='b_refuse_cli_system_mismatch', ok=(k7 != 0 and not wrote(ld7)), exit=k7, msg=o7.splitlines()[-1][:170]))
root, g = build_b('b_dir_missing', 'ieee14')
k8, o8, ld8 = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B, dir_=f'{root}/runs/does_not_exist')
res.append(dict(case='b_refuse_dir_missing', ok=(k8 != 0 and not wrote(ld8)), exit=k8, msg=o8.splitlines()[-1][:170]))
root, g = build_b('b_dir_other_name', 'ieee14')
shutil.copytree(g, f'{root}/runs/copy_strata_v1')
k9, o9, ld9 = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B, dir_=f'{root}/runs/copy_strata_v1')
res.append(dict(case='b_refuse_dir_not_fixed_path', ok=(k9 != 0 and not wrote(ld9) and '--dir yalnız' in o9), exit=k9, msg=o9.splitlines()[-1][:170]))
# Z1c-shaped folder given to Z1b and a Z1b-shaped folder given to Z1a/Z1c are refused
root, g = build_c('b_z1c_folder_as_z1b', 'ieee14'); wr(f'{root}/on_kayit/Z1B_KOSU_EKI.md', 'x')
k10, o10, ld10 = run(root, g, 'ieee14', package='Z1b', card=ANNEX_B)
res.append(dict(case='b_refuse_z1c_folder_given_to_z1b', ok=(k10 != 0 and not wrote(ld10)), exit=k10, msg=o10.splitlines()[-1][:170]))
root, g = build_b('z1c_given_b_folder', 'ieee14'); wr(f'{root}/on_kayit/Z1C_KOSU_EKI.md', 'x')
k11, o11, ld11 = run(root, g, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md')
res.append(dict(case='b_refuse_z1b_folder_given_to_z1c', ok=(k11 != 0 and not wrote(ld11)), exit=k11, msg=o11.splitlines()[-1][:170]))
k12, o12, ld12 = run(root, g, 'ieee14', package='Z1a', card='on_kayit/Z1B_KOSU_EKI.md', ldir=f'{root}/on_kayit_out2')
res.append(dict(case='b_refuse_z1b_folder_given_to_z1a', ok=(k12 != 0 and not wrote(ld12)), exit=k12, msg=o12.splitlines()[-1][:170]))

# ---- gerçek biçim uyumu: scratchpad'deki gerçek eğitim-yalnız (--groups) üretici+denetçi çıktısı (varsa). Yazıcılar bu klasörü reddetmelidir (delivery_verdict false); anahtar kümeleri sentetik klasörle karşılaştırılır.
REAL_B = f'{SCR}/z1b_integ2/ieee14'
if os.path.isdir(REAL_B) and all(os.path.exists(f'{REAL_B}/{f}') for f in Z1B_FOLDER):
    root_t, g_t = make_root_b('b_conf_template', 'ieee14'); rm = jl(f'{REAL_B}/manifest.json'); rr = jl(f'{REAL_B}/report.json'); ra_ = jl(f'{REAL_B}/audit.json')
    sm = jl(f'{g_t}/manifest.json'); sr = jl(f'{g_t}/report.json'); sa_ = jl(f'{g_t}/audit.json')
    conf = dict(manifest_keys=set(sm) == set(rm), report_keys=set(sr) == set(rr), audit_keys=set(sa_) == set(ra_), audit_checks=set(ra_['checks']) == set(sa_['checks']) == set(CHECKS_B),
                k4_keys=set(rr['k4']) == set(sr['k4']), audit_rows_keys=set(ra_['rows']) == set(sa_['rows']), audit_cuts_keys=set(ra_['train_only']['cuts']) == set(sa_['train_only']['cuts']),
                manifest_files=sorted(rm['files']) == sorted(sm['files']) == ['access_log.jsonl', 'report.json', 'strata_ids.npz'], locks_keys=sorted(rm['locks']) == sorted(SYS_B['ieee14']['locks']),
                points_keys=sorted(rm['points_files']) == sorted(SYS_B['ieee14']['points']), counts_shape=set(rr['counts']) == set(sr['counts']) and set(rr['counts_l3']) == set(sr['counts_l3']),
                preconditions_keys=set(rr['preconditions']) == set(sr['preconditions']), rows_total_shape=set(rr['rows_total']) == set(sr['rows_total']))
    res.append(dict(case='b_real_format_conformance', ok=all(conf.values()), checks=conf))
    root_p = f'{SC}/b_real_partial/root'
    for d in ('generator', 'on_kayit', 'plan_taslak'): os.makedirs(f'{root_p}/{d}')
    for f in Z1B_CODE: shutil.copy(f'{REPO}/generator/{f}', f'{root_p}/generator/{f}')
    shutil.copy(PLAN_SRC, f'{root_p}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'); shutil.copy(Z1B_CARD, f'{root_p}/on_kayit/Z1B_TANIM_KARTI.md'); wr(f'{root_p}/{ANNEX_B}', 'x')
    gp = f'{root_p}/runs/ieee14_strata_v1'; shutil.copytree(REAL_B, gp)
    kc, oc, spc = run_sum(root_p, gp, 'ieee14')
    res.append(dict(case='b_sum_refuse_real_partial_train_output', ok=(kc != 0 and not os.path.exists(spc) and 'delivery_verdict' in oc), exit=kc, msg=oc.splitlines()[-1][:170]))
    kl, ol, ldl = run(root_p, gp, 'ieee14', package='Z1b', card=ANNEX_B)
    res.append(dict(case='b_refuse_real_partial_train_output', ok=(kl != 0 and not wrote(ldl) and 'delivery_verdict' in ol), exit=kl, msg=ol.splitlines()[-1][:170]))

# ====================================================================== Z1d (birleştirme tablosu; şartname plan_taslak/Z1D_KILIT_SPEC.md; Z1d kilit paketi)
# Sentetik, tam ölçekli biçimli koşu klasörleri (geçici dizin, repoda değil): gerçek kod dosyaları kopyalanır; npz ve kaynak dosya içerikleri yapaydır (yazıcı yalnız SHA ve JSON alanlarına bakar).
Z1D_PIN = '4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d'
Z1D_CARD = f'{REPO}/on_kayit/Z1D_BIRLESTIRME_KARTI.md'
assert sha(Z1D_CARD) == Z1D_PIN, 'real Z1D_BIRLESTIRME_KARTI.md changed'
Z1D_CODE = ['join_table.py', 'audit_join.py', 'code_test_join.py', 'selftest_audit_join.py']
ANNEX_D = 'on_kayit/Z1D_KOSU_EKI.md'
Z1D_FOLDER = ['join_table.npz', 'files.json', 'schema.json', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl']
Z1D_AUDIT_READ = ['join_table.npz', 'files.json', 'schema.json', 'report.json', 'manifest.json', 'access_log.jsonl']
Z1D_MANIFEST_FILES_T = ['join_table.npz', 'files.json', 'schema.json', 'report.json', 'access_log.jsonl']
CHECKS_D = ['card', 'constants', 'locks', 'source_files_sha', 'pre_source_files', 'pre_row_counts', 'pre_split_group', 'pre_record_id', 'pre_points_union', 'pre_alog_lines', 'pre_graph_order',
            'pre_loc_order', 'pre_strata_order', 'pre_fp_rows', 'ext_fp_topology_proxy', 'pre_dsa_keys', 'producer_files', 'files_json_parse', 'files_json_set', 'files_json_sha', 'files_json_kinds',
            'pre_design_counts', 'ext_noise_id_k', 'ext_parent_matches_id', 'layout_keys', 'layout_dtypes_shapes', 'row_set', 'row_order', 'col_record_id', 'col_stage', 'col_op_id', 'col_group_id',
            'col_split', 'col_pidx', 'col_noise_id', 'col_parent_record_id', 'col_rec_file', 'col_rec_row', 'col_alog_file', 'col_alog_line', 'col_dsa_file', 'col_in_row_set', 'col_graph_file',
            'col_graph_row', 'col_loc_file', 'col_loc_row', 'col_strata_row', 'col_fp_file', 'col_fp_row', 'ptr_records', 'ptr_attack_log', 'ptr_graph', 'ptr_loc', 'ptr_strata',
            'ptr_features_primary', 'ptr_fp_stage_file', 'ptr_dsa', 'pre_in_row_set_iff', 'report_present', 'report_card_sha', 'report_counts_rows', 'report_counts_in_row_set',
            'report_counts_dsa_rows', 'report_counts_dsa_ops', 'report_hygiene', 'manifest', 'schema_columns', 'schema_kinds', 'producer_access_log', 'own_access']
assert len(CHECKS_D) == 70 and len(set(CHECKS_D)) == 70
def checks_d(system): return [k for k in CHECKS_D if not (system == 'ieee39' and k == 'ext_fp_topology_proxy')]   # gerçek çıktı: ext_fp_topology_proxy yalnız IEEE14 denetiminde var (69 / 70)
def _lkd(sys_, n): return f'on_kayit/analiz_kumesi_kilidi_{sys_}{n}.json'
SYS_D = {
    'ieee14': dict(v8=None, locks=[_lkd('ieee14', ''), _lkd('ieee14', '_ek_Sa'), _lkd('ieee14', '_ek_Sb'), _lkd('ieee14', '_ek_G'), _lkd('ieee14', '_ek_Z1c'), _lkd('ieee14', '_ek_Z1b')],
                   lock_out='analiz_kumesi_kilidi_ieee14_ek_Z1d.json', rowset_b=115262, rowset_b_split=[69157, 15368, 15368, 15369]),
    'ieee39': dict(v8='88d748d4', locks=[_lkd('ieee39', ''), _lkd('ieee39', '_ek_Sa39_88d748d4'), _lkd('ieee39', '_ek_Sb39_88d748d4'), _lkd('ieee39', '_ek_G_88d748d4'), _lkd('ieee39', '_ek_Z1c_88d748d4'),
                                  _lkd('ieee39', '_ek_Z1b_88d748d4')],
                   lock_out='analiz_kumesi_kilidi_ieee39_ek_Z1d_88d748d4.json', rowset_b=116800, rowset_b_split=[69157, 15881, 15881, 15881]),
}
DKEYS = {'locked_at', 'scope', 'package', 'system', 'source_v8', 'dir', 'files', 'n_files', 'producer_code_file', 'producer_code_sha256', 'auditor_code_file', 'auditor_code_sha256', 'codetest_file',
         'codetest_sha256', 'codetest_report_file', 'codetest_report_sha256', 'selftest_file', 'selftest_sha256', 'audit_verdict', 'audit_n_checks', 'audit_failed', 'audit_warnings', 'n_table_rows',
         'rows', 'rows_in_row_set', 'rows_dsa_file_ge0', 'n_dsa_op_ids', 'counts', 'lock_files', 'n_lock_files', 'files_json_sha256', 'plan_file', 'plan_sha256', 'card_file', 'card_sha256', 'card_def_file',
         'card_def_sha256', 'gate', 'decisions', 'open_items', 'writer', 'writer_sha256'}
assert len(DKEYS) == 42
SPLITS_D = ('train', 'val', 'cal', 'test')
KINDS_D = ['points', 'dsa_labels', 'records_a', 'records_b', 'attack_log', 'graph', 'loc', 'strata', 'features_primary']

def counts_d(system):
    S = SYS_D[system]
    sa = [[8640, 8640, 7440, 1860], [1920, 1920, 1653, 413], [1920, 1920, 1653, 413], [1920, 1920, 1654, 414]]
    sb = [[77760, S['rowset_b_split'][0], 66960, 1860], [17280, S['rowset_b_split'][1], 14880, 413], [17280, S['rowset_b_split'][2], 14880, 413], [17280, S['rowset_b_split'][3], 14880, 414]]
    rows = [[sp, 'sa', *sa[i]] for i, sp in enumerate(SPLITS_D)] + [[sp, 'sb', *sb[i]] for i, sp in enumerate(SPLITS_D)]
    return dict(columns=['split', 'stage', 'n_rows', 'n_in_row_set', 'n_dsa_file_ge0', 'n_dsa_distinct_op_id'], rows=rows, rule='x')

def make_root_d(tag, system, pre_rep=None, pre_man=None, pre_aud=None, pre_files=None, pre_fj=None, abs_log=False, base=None):
    root = f'{base or SC}/{tag}/root'; S = SYS_D[system]
    for d in ('generator', 'on_kayit', 'plan_taslak'): os.makedirs(f'{root}/{d}')
    for f in Z1D_CODE: shutil.copy(f'{REPO}/generator/{f}', f'{root}/generator/{f}')
    shutil.copy(PLAN_SRC, f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'); shutil.copy(Z1D_CARD, f'{root}/on_kayit/Z1D_BIRLESTIRME_KARTI.md'); wr(f'{root}/{ANNEX_D}', 'scratch Z1d run addendum')
    for rel in S['locks']: wr(f'{root}/{rel}', json.dumps(dict(name=rel), indent=1))
    g = f'{root}/runs/{system}_join_v1'; os.makedirs(g)
    # files.json: sentetik kaynak dosyaları (her tür için 2 dosya)
    ents = []
    def add_ent(k, j):
        rel = f'runs/src_{system}/{k}_{j}.dat'; body = f'source {k} {j} {system}'.encode(); wr(f'{root}/{rel}', body); ents.append(dict(index=len(ents), kind=k, path=rel, sha256=hashlib.sha256(body).hexdigest()))
    for k, n in (('points', 2), ('dsa_labels', 2), ('strata', 1), ('features_primary', 2)):          # tam 120-grup koşu: 847 girdi (gerçek üretici sırası: önce tekil dosyalar, sonra grup grup)
        for j in range(n): add_ent(k, j)
    for gi in range(120):
        for k in ('records_a', 'graph', 'loc', 'records_b', 'attack_log', 'graph', 'loc'): add_ent(k, f'{gi}_{len(ents)}')
    assert len(ents) == 847
    fj = dict(files=ents, schema='join_files/1', system=system)
    if pre_fj: pre_fj(fj, root)
    wr(f'{g}/files.json', json.dumps(fj, indent=1))
    wr(f'{g}/join_table.npz', b'NPZ-scratch-' + system.encode() * 20)
    wr(f'{g}/schema.json', json.dumps({k: ('join_table/1' if k == 'schema' else system if k == 'system' else 'x') for k in ('card_file', 'card_sha256', 'column_order', 'columns', 'dsa_key', 'features_primary_mapping',
                                      'files_json', 'files_json_kinds', 'hygiene', 'order_and_row_set', 'record_id_resolution', 'schema', 'system', 'table_file', 'usage_notes')}, indent=1))
    wr(f'{g}/access_log.jsonl', ''.join(json.dumps(dict(path=f'x{i}', role='structural-check', sha256='0' * 64)) + '\n' for i in range(7)))
    if pre_files: pre_files(g, root)
    rep = dict(schema='join_table/1', system=system, groups_spec='all', group_ids=list(range(120)), card_file='on_kayit/Z1D_BIRLESTIRME_KARTI.md', card_sha256=Z1D_PIN, n_table_rows=144000,
               rows={'S-a': 14400, 'S-b': 129600}, rows_in_row_set={'S-a': 14400, 'S-b': S['rowset_b']}, rows_dsa_file_ge0={'S-a': 12400, 'S-b': 111600}, rows_dsa_file_neg={'S-a': 2000, 'S-b': 18000},
               n_dsa_op_ids=3100, n_files=len(fj['files']) if isinstance(fj.get('files'), list) else 0, points_union_n=3600, counts=counts_d(system),
               fp_mapping=dict(key='topology_id', evidence='x'), preconditions=dict(passed=True, expected_counts_checked=True, note='x'), hygiene=dict(statistics='yok'),
               source_sha256=dict(card=Z1D_PIN, locks={}, constants='0' * 64, files={}))
    if pre_rep: pre_rep(rep)
    wr(f'{g}/report.json', json.dumps(rep, indent=1, ensure_ascii=False))
    prod = sha(f'{root}/generator/join_table.py'); ct_rel = f'runs/join_codetest_{prod[:8]}/report.json'
    wr(f'{root}/{ct_rel}', json.dumps(dict(all_pass=True, card_sha256=Z1D_PIN, code=dict(file='generator/join_table.py', sha256=prod), test_code_sha256=sha(f'{root}/generator/code_test_join.py'), numpy='2.3.5')))
    m = dict(schema='join_table/1', system=system, code_file='generator/join_table.py', code_sha256=prod, card_file='on_kayit/Z1D_BIRLESTIRME_KARTI.md', card_sha256=Z1D_PIN, groups_spec='all',
             group_ids=list(range(120)), columns=['record_id'], files={fn: sha(f'{g}/{fn}') for fn in Z1D_MANIFEST_FILES_T}, n_table_rows=144000,
             input_files={k: {e['path']: e['sha256'] for e in sorted((x for x in fj['files'] if isinstance(x, dict) and x.get('kind') == k), key=lambda x: x['path'])} for k in sorted(KINDS_D)},
             constants_sha256='1' * 64, locks={p: sha(f'{root}/{p}') for p in S['locks']}, numpy='2.3.5', python='3.12.10', blas_env=dict(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1'),
             access_log_entries=7)
    if pre_man: pre_man(m, g, root)
    wr(f'{g}/manifest.json', json.dumps(m, indent=1, sort_keys=True))
    ch = {k: dict(pass_=True) for k in checks_d(system)}
    aud = dict(tool='audit_join 1.0', system=system, run_dir=os.path.basename(g), t='x', checks=ch, warnings=['uyari metni'], format_assumptions=['J1'], groups_spec='all', delivery_verdict=True,
               card_sha256_expected=Z1D_PIN, code_sha256=sha(f'{root}/generator/audit_join.py'), counts=[dict(split=r[0], stage=r[1], rows=r[2], in_row_set=r[3], dsa_rows=r[4], dsa_ops=r[5]) for r in counts_d(system)['rows']],
               rows={'train/sa': 8640, 'val/sa': 1920, 'cal/sa': 1920, 'test/sa': 1920, 'train/sb': 77760, 'val/sb': 17280, 'cal/sb': 17280, 'test/sb': 17280},
               totals=dict(rows={'sa': 14400, 'sb': 129600}, in_row_set={'sa': 14400, 'sb': S['rowset_b']}, dsa_op_ids=3100, dsa_rows={'sa': 12400, 'sb': 111600}, no_dsa_rows={'sa': 2000, 'sb': 18000}),
               n_rows=144000, n_files_expected=len(fj['files']) if isinstance(fj.get('files'), list) else 0, n_groups=120,
               pass_=True, n_checks=len(ch), failed_checks=[])
    if pre_aud: pre_aud(aud)
    jd(aud, f'{g}/audit.json')
    ar = lambda fn: f'{g}/{fn}' if abs_log else f'runs/{system}_join_v1/{fn}'
    rows = [dict(t='x', tool='audit_join 1.0', path=rel, sha256=sha(f'{root}/{rel}'), role='lock') for rel in S['locks']]
    rows += [dict(t='x', tool='audit_join 1.0', path=f'y{i}', role='count', sha256='0' * 64) for i in range(3)]
    rows += [dict(t='x', tool='audit_join 1.0', path=ar(fn), sha256=sha(f'{g}/{fn}'), role='audit-read') for fn in Z1D_AUDIT_READ]
    rows += [dict(t='x', tool='audit_join 1.0', path='runs/other_dir/report.json', sha256='0' * 64, role='audit-read')]    # başka klasör: yok sayılmalı
    wr(f'{g}/audit_access_log.jsonl', ''.join(json.dumps(r) + '\n' for r in rows))
    return root, g

def build_d(tag, system, post=None, **hooks):
    root, g = make_root_d(tag, system, **hooks)
    if post: post(g, root)
    return root, g

def case_d(name, system, expect, post=None, text=None, run_kw=None, **kw):
    root, g = build_d(name, system, post, **kw)
    code, out, ldir = run(root, g, system, **{**dict(package='Z1d', card=ANNEX_D), **(run_kw or {})})
    w = wrote(ldir)
    if expect == 'write': ok = code == 0 and w
    elif expect == 'dry': ok = code == 0 and not w and 'DRY' in out
    else: ok = code != 0 and not w and (text is None or text in out)
    res.append(dict(case=name, system=system, expected=expect, exit=code, wrote=w, ok=bool(ok), msg=(out.splitlines()[-1][:170] if out else '')))
    return root, g, ldir, out

repd = jmut(lambda g, root: f'{g}/report.json'); mand = jmut(lambda g, root: f'{g}/manifest.json'); audd = jmut(lambda g, root: f'{g}/audit.json')
fjd = jmut(lambda g, root: f'{g}/files.json'); schd = jmut(lambda g, root: f'{g}/schema.json')
def aud_check_d(name, **kv): return audd(lambda a: a['checks'][name].update(kv))
def _rm_both(a, b): return both(a, b)

# ---- Z1d kilidi: pozitif yazımlar
for s in ('ieee14', 'ieee39'):
    root, g, ldir, out = case_d(f'd_positive_{s}', s, 'write')
    names = os.listdir(ldir) if os.path.isdir(ldir) else []
    if names:
        L = jl(f'{ldir}/{names[0]}'); S = SYS_D[s]; rep = jl(f'{g}/report.json'); man_ = jl(f'{g}/manifest.json'); aud_ = jl(f'{g}/audit.json'); prod = sha(f'{root}/generator/join_table.py')
        chk = dict(name_ok=names == [S['lock_out']], keys=set(L) == DKEYS, scope=L['scope'] == 'Z1-d birleştirme tablosu',
                   head=L['package'] == 'Z1d' and L['system'] == s and L['source_v8'] == S['v8'] and L['dir'] == f'runs/{s}_join_v1',
                   files=L['files'] == {f: sha(f'{g}/{f}') for f in Z1D_FOLDER} and sorted(L['files']) == sorted(Z1D_FOLDER) and L['n_files'] == 8 == len(os.listdir(g)),
                   producer=L['producer_code_file'] == 'generator/join_table.py' and L['producer_code_sha256'] == prod == man_['code_sha256'],
                   auditor=L['auditor_code_file'] == 'generator/audit_join.py' and L['auditor_code_sha256'] == sha(f'{root}/generator/audit_join.py') == aud_['code_sha256'],
                   codetest=L['codetest_file'] == 'generator/code_test_join.py' and L['codetest_sha256'] == sha(f'{root}/generator/code_test_join.py')
                            and L['codetest_report_file'] == f'runs/join_codetest_{prod[:8]}/report.json' and L['codetest_report_sha256'] == sha(f'{root}/{L["codetest_report_file"]}'),
                   selftest=L['selftest_file'] == 'generator/selftest_audit_join.py' and L['selftest_sha256'] == sha(f'{root}/generator/selftest_audit_join.py'),
                   audit=L['audit_verdict'] == 'PASS' and L['audit_n_checks'] == len(checks_d(s)) == aud_['n_checks'] and L['audit_failed'] == [] and L['audit_warnings'] == aud_['warnings'] == ['uyari metni'],
                   counts=L['n_table_rows'] == rep['n_table_rows'] == 144000 and L['rows'] == rep['rows'] == {'S-a': 14400, 'S-b': 129600} and L['rows_in_row_set'] == rep['rows_in_row_set']
                          == {'S-a': 14400, 'S-b': S['rowset_b']} and L['rows_dsa_file_ge0'] == rep['rows_dsa_file_ge0'] == {'S-a': 12400, 'S-b': 111600} and L['n_dsa_op_ids'] == rep['n_dsa_op_ids'] == 3100
                          and L['counts'] == rep['counts'] == counts_d(s),
                   locks=L['lock_files'] == man_['locks'] == {p: sha(f'{root}/{p}') for p in S['locks']} and L['n_lock_files'] == 6 and len(L['lock_files']) == 6,
                   files_json=L['files_json_sha256'] == sha(f'{g}/files.json') == L['files']['files.json'],
                   plan=L['plan_file'] == 'plan_taslak/ZENGINLESTIRME_PLANI_Z1.md' and L['plan_sha256'] == sha(f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'),
                   card=L['card_file'] == ANNEX_D and L['card_sha256'] == sha(f'{root}/{ANNEX_D}'),
                   card_def=L['card_def_file'] == 'on_kayit/Z1D_BIRLESTIRME_KARTI.md' and L['card_def_sha256'] == Z1D_PIN == sha(f'{root}/on_kayit/Z1D_BIRLESTIRME_KARTI.md'),
                   text=L['gate'] == 'scratch gate' and L['decisions'] == 'scratch decisions' and L['open_items'] == ['oi-1', 'oi-2'],
                   writer=L['writer'] == 'generator/write_lock_z1.py' and L['writer_sha256'] == sha(W),
                   printed_sha=sha(f'{ldir}/{names[0]}') in out, no_tmp=not any('.tmp' in x for x in os.listdir(ldir)))
        res.append(dict(case=f'd_positive_content_{s}', ok=all(chk.values()), checks=chk, out_name=names[0]))
case_d('d_dry_ieee14', 'ieee14', 'dry', run_kw=dict(extra=['--dry']))
case_d('d_dry_ieee39', 'ieee39', 'dry', run_kw=dict(extra=['--dry']))

# ---- Z1d kilidi: audit.json
for s in ('ieee14', 'ieee39'):
    case_d(f'd_refuse_pass_false_{s}', s, 'refuse', post=audd(lambda a: (a.__setitem__('pass_', False), a.__setitem__('failed_checks', ['row_set']))), text='pass_')
case_d('d_refuse_pass_false_only', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('pass_', False)), text='pass_')
case_d('d_refuse_pass_missing', 'ieee14', 'refuse', post=audd(lambda a: a.pop('pass_')), text='pass_')
case_d('d_refuse_delivery_verdict_false', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('delivery_verdict', False)), text='delivery_verdict')
case_d('d_refuse_delivery_verdict_missing', 'ieee14', 'refuse', post=audd(lambda a: a.pop('delivery_verdict')), text='delivery_verdict')
case_d('d_refuse_groups_subset_run', 'ieee14', 'refuse', post=audd(lambda a: (a.__setitem__('groups_spec', [2, 3, 4]), a.__setitem__('delivery_verdict', False))), text='delivery_verdict')
case_d('d_refuse_groups_list_with_delivery_true', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('groups_spec', [2, 3, 4])), text='groups_spec')
case_d('d_refuse_groups_train_with_delivery_true', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('groups_spec', 'train')), text='groups_spec')
case_d('d_refuse_failed_checks_nonempty', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('failed_checks', ['row_set'])), text='failed_checks')
case_d('d_refuse_failed_checks_missing', 'ieee14', 'refuse', post=audd(lambda a: a.pop('failed_checks')), text='failed_checks')
case_d('d_refuse_check_failed', 'ieee14', 'refuse', post=aud_check_d('row_order', pass_=False), text='row_order')
case_d('d_refuse_check_pass_missing', 'ieee14', 'refuse', post=audd(lambda a: a['checks']['row_order'].pop('pass_')), text='row_order')
case_d('d_refuse_check_skipped', 'ieee14', 'refuse', post=aud_check_d('pre_design_counts', skipped=True), text='atlanmış')
case_d('d_refuse_check_not_object', 'ieee14', 'refuse', post=audd(lambda a: a['checks'].__setitem__('row_set', True)), text='row_set')
case_d('d_refuse_checks_empty', 'ieee14', 'refuse', post=audd(lambda a: (a.__setitem__('checks', {}), a.__setitem__('n_checks', 0))), text='checks')
case_d('d_refuse_checks_is_list', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('checks', [dict(pass_=True)])), text='checks')
case_d('d_refuse_n_checks_mismatch', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('n_checks', 69)), text='n_checks')
case_d('d_refuse_n_checks_float', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('n_checks', 70.0)), text='n_checks')
case_d('d_refuse_auditor_code_sha_mismatch', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('code_sha256', '0' * 64)), text='audit_join.py')
case_d('d_refuse_auditor_code_sha_missing', 'ieee14', 'refuse', post=audd(lambda a: a.pop('code_sha256')), text='code_sha256')
case_d('d_refuse_auditor_changed_on_disk', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/audit_join.py'), text='audit_join.py')
case_d('d_refuse_audit_system_mismatch', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('system', 'ieee39')), text='sistemi')
case_d('d_refuse_audit_run_dir_other', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('run_dir', 'ieee14')), text='run_dir')
case_d('d_refuse_audit_card_expected', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('card_sha256_expected', '0' * 64)), text='card_sha256_expected')
case_d('d_refuse_audit_warnings_not_text', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('warnings', [1, 2])), text='warnings')
case_d('d_refuse_audit_warnings_not_list', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('warnings', 'x')), text='warnings')
case_d('d_positive_audit_warnings_empty', 'ieee14', 'write', post=audd(lambda a: a.__setitem__('warnings', [])))
case_d('d_refuse_audit_n_rows_vs_report', 'ieee14', 'refuse', post=audd(lambda a: a.__setitem__('n_rows', 143999)), text='n_rows')
case_d('d_refuse_audit_rows_vs_report_sa', 'ieee14', 'refuse', post=audd(lambda a: a['rows'].__setitem__('train/sa', 8641)), text='satır sayıları')
case_d('d_refuse_audit_rows_vs_report_sb', 'ieee14', 'refuse', post=audd(lambda a: a['rows'].__setitem__('train/sb', 77761)), text='satır sayıları')
case_d('d_refuse_audit_rows_missing', 'ieee14', 'refuse', post=audd(lambda a: a.pop('rows')), text='audit.json rows')
case_d('d_refuse_audit_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/audit.json', '{bad'), text='audit.json')
case_d('d_refuse_audit_not_object', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/audit.json', '[1]'), text='nesne')

# ---- Z1d kilidi: klasör içeriği
case_d('d_refuse_extra_file', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/notes.txt', 'x'), text='beklenmeyen')
case_d('d_refuse_extra_file_before_audit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{g}/notes.txt', 'x'), text='beklenmeyen')
case_d('d_refuse_subfolder', 'ieee14', 'refuse', post=lambda g, root: os.makedirs(f'{g}/sub'), text='alt klasör')
for fn in Z1D_FOLDER: case_d(f'd_refuse_missing_{fn.split(".")[0]}', 'ieee14', 'refuse', post=remove(lambda g, root, fn=fn: f'{g}/{fn}'), text='zorunlu dosya')
case_d('d_refuse_lock_file_inside_dir', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/analiz_kumesi_kilidi_ieee14_ek_Z1d.json', '{}'), text='beklenmeyen')
case_d('d_refuse_constants_json_inside_dir', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/constants.json', '{}'), text='beklenmeyen')

# ---- Z1d kilidi: report.json
case_d('d_refuse_report_system', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('system', 'ieee39')), text='sistemi')
case_d('d_refuse_report_groups_spec', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('groups_spec', 'train')), text='groups_spec')
case_d('d_refuse_report_schema', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('schema', 'x/1')), text='schema')
case_d('d_refuse_report_card_file', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('card_file', ANNEX_D)), text='card_file')
case_d('d_refuse_report_card_sha', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('card_sha256', '9' * 64)), text='card_sha256')
case_d('d_refuse_report_n_table_rows', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('n_table_rows', 143999)), text='n_table_rows')
case_d('d_refuse_report_n_table_rows_train_only', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('n_table_rows', 86400)), text='n_table_rows')
case_d('d_refuse_report_rows_sa_off_by_one', 'ieee14', 'refuse', post=repd(lambda r: r['rows'].__setitem__('S-a', 14401)), text='rows')
case_d('d_refuse_report_rows_sb_off_by_one', 'ieee14', 'refuse', post=repd(lambda r: r['rows'].__setitem__('S-b', 129599)), text='rows')
case_d('d_refuse_report_rows_float', 'ieee14', 'refuse', post=repd(lambda r: r['rows'].__setitem__('S-a', 14400.0)), text='rows')
case_d('d_refuse_report_rows_missing_key', 'ieee14', 'refuse', post=repd(lambda r: r['rows'].pop('S-b')), text='rows')
case_d('d_refuse_report_rows_extra_key', 'ieee14', 'refuse', post=repd(lambda r: r['rows'].__setitem__('S-c', 1)), text='rows')
case_d('d_refuse_report_rows_missing', 'ieee14', 'refuse', post=repd(lambda r: r.pop('rows')), text='rows')
case_d('d_refuse_report_rowset_ieee14_sb_off_by_one', 'ieee14', 'refuse', post=repd(lambda r: r['rows_in_row_set'].__setitem__('S-b', 115263)), text='rows_in_row_set')
case_d('d_refuse_report_rowset_ieee14_sa_off_by_one', 'ieee14', 'refuse', post=repd(lambda r: r['rows_in_row_set'].__setitem__('S-a', 14399)), text='rows_in_row_set')
case_d('d_refuse_report_rowset_ieee14_with_ieee39_counts', 'ieee14', 'refuse', post=repd(lambda r: r['rows_in_row_set'].__setitem__('S-b', 116800)), text='rows_in_row_set')
case_d('d_refuse_report_rowset_ieee39_with_ieee14_counts', 'ieee39', 'refuse', post=repd(lambda r: r['rows_in_row_set'].__setitem__('S-b', 115262)), text='rows_in_row_set')
case_d('d_refuse_report_rowset_missing', 'ieee39', 'refuse', post=repd(lambda r: r.pop('rows_in_row_set')), text='rows_in_row_set')
case_d('d_refuse_report_dsa_ge0_sa', 'ieee14', 'refuse', post=repd(lambda r: r['rows_dsa_file_ge0'].__setitem__('S-a', 12401)), text='rows_dsa_file_ge0')
case_d('d_refuse_report_dsa_ge0_sb', 'ieee14', 'refuse', post=repd(lambda r: r['rows_dsa_file_ge0'].__setitem__('S-b', 111599)), text='rows_dsa_file_ge0')
case_d('d_refuse_report_dsa_ge0_missing', 'ieee14', 'refuse', post=repd(lambda r: r.pop('rows_dsa_file_ge0')), text='rows_dsa_file_ge0')
case_d('d_refuse_report_dsa_neg_wrong', 'ieee14', 'refuse', post=repd(lambda r: r['rows_dsa_file_neg'].__setitem__('S-b', 17999)), text='rows_dsa_file_neg')
case_d('d_refuse_report_dsa_neg_missing', 'ieee14', 'refuse', post=repd(lambda r: r.pop('rows_dsa_file_neg')), text='rows_dsa_file_neg')
case_d('d_refuse_report_n_dsa_op_ids', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('n_dsa_op_ids', 1860)), text='n_dsa_op_ids')
case_d('d_refuse_report_n_dsa_op_ids_missing', 'ieee14', 'refuse', post=repd(lambda r: r.pop('n_dsa_op_ids')), text='n_dsa_op_ids')
case_d('d_refuse_report_precond_expected_unchecked', 'ieee14', 'refuse', post=repd(lambda r: r['preconditions'].__setitem__('expected_counts_checked', False)), text='preconditions')
case_d('d_refuse_report_precond_failed', 'ieee14', 'refuse', post=repd(lambda r: r['preconditions'].__setitem__('passed', False)), text='preconditions')
case_d('d_refuse_report_group_ids_short', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('group_ids', list(range(72)))), text='group_ids')
case_d('d_refuse_report_n_files', 'ieee14', 'refuse', pre_rep=lambda r: r.__setitem__('n_files', 511), text='n_files')
# counts düğümü (bölme × aşama): aşama toplamları
for ci, cn in ((2, 'n_rows'), (3, 'n_in_row_set'), (4, 'n_dsa_file_ge0'), (5, 'n_dsa_distinct_op_id')):
    dl = 1 if ci == 2 else -1
    case_d(f'd_refuse_report_counts_sum_{cn}_sa', 'ieee14', 'refuse', post=repd(lambda r, ci=ci, dl=dl: r['counts']['rows'][0].__setitem__(ci, r['counts']['rows'][0][ci] + dl)), text='aşama toplamları')
    case_d(f'd_refuse_report_counts_sum_{cn}_sb', 'ieee14', 'refuse', post=repd(lambda r, ci=ci, dl=dl: r['counts']['rows'][4].__setitem__(ci, r['counts']['rows'][4][ci] + dl)), text='aşama toplamları')
case_d('d_refuse_report_counts_missing', 'ieee14', 'refuse', post=repd(lambda r: r.pop('counts')), text='counts')
case_d('d_refuse_report_counts_columns', 'ieee14', 'refuse', post=repd(lambda r: r['counts'].__setitem__('columns', ['split', 'stage', 'n'])), text='counts')
case_d('d_refuse_report_counts_row_short', 'ieee14', 'refuse', post=repd(lambda r: r['counts']['rows'][0].pop()), text='counts')
case_d('d_refuse_report_counts_row_float', 'ieee14', 'refuse', post=repd(lambda r: r['counts']['rows'][0].__setitem__(2, 8640.0)), text='counts')
case_d('d_refuse_report_counts_duplicate_cell', 'ieee14', 'refuse', post=repd(lambda r: r['counts']['rows'].append(list(r['counts']['rows'][0]))), text='counts')
case_d('d_refuse_report_counts_unknown_split', 'ieee14', 'refuse', post=repd(lambda r: r['counts']['rows'][0].__setitem__(0, 'dev')), text='counts')
case_d('d_refuse_report_counts_unknown_stage', 'ieee14', 'refuse', post=repd(lambda r: r['counts']['rows'][0].__setitem__(1, 'sc')), text='counts')
case_d('d_refuse_report_counts_subset_exceeds', 'ieee14', 'refuse', post=repd(lambda r: (r['counts']['rows'][0].__setitem__(2, 8639), r['counts']['rows'][1].__setitem__(2, 1921))), text='counts')
case_d('d_positive_counts_swap_rows_between_splits', 'ieee14', 'write', pre_rep=lambda r: (r['counts']['rows'].__setitem__(0, ['train', 'sa', *r['counts']['rows'][1][2:]]), r['counts']['rows'].__setitem__(1, ['val', 'sa', 8640, 8640, 7440, 1860])),
       pre_aud=lambda a: (a['counts'].__setitem__(0, dict(a['counts'][0], rows=1920, in_row_set=1920, dsa_rows=1653, dsa_ops=413)), a['counts'].__setitem__(1, dict(a['counts'][1], rows=8640, in_row_set=8640, dsa_rows=7440, dsa_ops=1860))))
case_d('d_refuse_tampered_report', 'ieee14', 'refuse', post=repd(lambda r: r.__setitem__('n_tamper', 1)), text='files SHA')
case_d('d_refuse_tampered_access_log', 'ieee14', 'refuse', post=append(lambda g, root: f'{g}/access_log.jsonl', '\n'), text='files SHA')
case_d('d_refuse_tampered_npz', 'ieee14', 'refuse', post=append(lambda g, root: f'{g}/join_table.npz', 'x'), text='files SHA')
case_d('d_refuse_tampered_schema', 'ieee14', 'refuse', post=schd(lambda o: o.__setitem__('n_tamper', 1)), text='files SHA')
case_d('d_refuse_tampered_files_json', 'ieee14', 'refuse', post=fjd(lambda o: o.__setitem__('n_tamper', 1)), text='files SHA')
case_d('d_refuse_report_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/report.json', '{bad'), text='report.json')
case_d('d_refuse_schema_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/schema.json', '{bad'), text='schema.json')
case_d('d_refuse_files_json_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/files.json', '{bad'), text='files.json')

# ---- Z1d kilidi: manifest.json (P-3 dahil)
case_d('d_refuse_manifest_system', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('system', 'ieee39')), text='sistemi')
case_d('d_refuse_manifest_groups_spec_train', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('groups_spec', 'train')), text='groups_spec')
case_d('d_refuse_manifest_schema', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('schema', 'x/1')), text='schema')
case_d('d_refuse_manifest_code_sha_P3', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('code_sha256', '0' * 64)), text='join_table.py')
case_d('d_refuse_manifest_code_file', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('code_file', 'generator/other.py')), text='code_file')
case_d('d_refuse_producer_changed_on_disk_P3', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/join_table.py'), text='join_table.py')
case_d('d_refuse_manifest_card_sha', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('card_sha256', '8' * 64)), text='card_sha256')
case_d('d_refuse_manifest_card_file', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('card_file', ANNEX_D)), text='card_file')
case_d('d_refuse_manifest_python', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('python', '3.12.9')), text='python')
case_d('d_refuse_manifest_numpy', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('numpy', '2.3.4')), text='numpy')
case_d('d_refuse_manifest_python_missing', 'ieee14', 'refuse', post=mand(lambda m: m.pop('python')), text='python')
case_d('d_refuse_manifest_group_ids', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('group_ids', list(range(1, 121)))), text='group_ids')
case_d('d_refuse_manifest_n_table_rows', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('n_table_rows', 7)), text='n_table_rows')
case_d('d_refuse_manifest_files_key_missing', 'ieee14', 'refuse', post=mand(lambda m: m['files'].pop('access_log.jsonl')), text='files anahtarları')
case_d('d_refuse_manifest_files_key_files_json_missing', 'ieee14', 'refuse', post=mand(lambda m: m['files'].pop('files.json')), text='files anahtarları')
case_d('d_refuse_manifest_files_extra_key', 'ieee14', 'refuse', post=mand(lambda m: m['files'].__setitem__('audit.json', '1' * 64)), text='files anahtarları')
case_d('d_refuse_manifest_files_extra_key_manifest', 'ieee14', 'refuse', post=mand(lambda m: m['files'].__setitem__('manifest.json', '1' * 64)), text='files anahtarları')
for fn in Z1D_MANIFEST_FILES_T: case_d(f'd_refuse_manifest_files_sha_{fn.split(".")[0]}', 'ieee14', 'refuse', post=mand(lambda m, fn=fn: m['files'].__setitem__(fn, '1' * 64)), text='files SHA')
case_d('d_refuse_manifest_access_log_entries', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('access_log_entries', 8)), text='access_log_entries')
case_d('d_refuse_manifest_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/manifest.json', '{bad'), text='manifest.json')
for s in ('ieee14', 'ieee39'):
    S = SYS_D[s]
    for i, nm in enumerate(('root', 'sa', 'sb', 'g', 'z1c', 'z1b')):
        case_d(f'd_refuse_lock_missing_in_manifest_{nm}_{s}', s, 'refuse', post=mand(lambda m, S=S, i=i: m['locks'].pop(S['locks'][i])), text='locks anahtarları')
        case_d(f'd_refuse_lock_sha_manifest_{nm}_{s}', s, 'refuse', post=mand(lambda m, S=S, i=i: m['locks'].__setitem__(S['locks'][i], '5' * 64)), text='lock_files SHA')
        case_d(f'd_refuse_lock_changed_on_disk_{nm}_{s}', s, 'refuse', post=append(lambda g, root, S=S, i=i: f'{root}/{S["locks"][i]}', ' '), text='lock_files SHA')
        case_d(f'd_refuse_lock_missing_on_disk_{nm}_{s}', s, 'refuse', post=remove(lambda g, root, S=S, i=i: f'{root}/{S["locks"][i]}'), text='kaynak kilit')
case_d('d_refuse_lock_extra_in_manifest', 'ieee14', 'refuse', post=mand(lambda m: m['locks'].__setitem__('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1a.json', '5' * 64)), text='locks anahtarları')
case_d('d_refuse_lock_ieee39_name_in_ieee14_manifest', 'ieee14', 'refuse', post=mand(lambda m: m.__setitem__('locks', {k.replace('ieee14', 'ieee39'): v for k, v in m['locks'].items()})), text='locks anahtarları')
case_d('d_refuse_manifest_locks_missing', 'ieee14', 'refuse', post=mand(lambda m: m.pop('locks')), text='locks anahtarları')

# ---- Z1d kilidi: files.json (her girdinin SHA'sı diskle aynı; biçim)
case_d('d_refuse_fj_entry_sha_wrong', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'][3].__setitem__('sha256', '2' * 64), text='files.json SHA')
case_d('d_refuse_fj_entry_sha_malformed', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'][3].__setitem__('sha256', 'xyz'), text='biçimsiz')
case_d('d_refuse_fj_entry_file_missing_on_disk', 'ieee14', 'refuse', pre_fj=lambda fj, root: os.remove(f"{root}/{fj['files'][4]['path']}"), text='diskte yok')
case_d('d_refuse_fj_entry_changed_on_disk', 'ieee14', 'refuse', pre_fj=lambda fj, root: open(f"{root}/{fj['files'][5]['path']}", 'a').write('x'), text='files.json SHA')
case_d('d_refuse_fj_entry_changed_on_disk_after_audit', 'ieee14', 'refuse', post=lambda g, root: open(f"{root}/{jl(f'{g}/files.json')['files'][0]['path']}", 'a').write('x'), text='files.json SHA')
case_d('d_refuse_fj_duplicate_path', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'][1].__setitem__('path', fj['files'][0]['path']), text='yinelenen')
case_d('d_refuse_fj_index_wrong', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'][2].__setitem__('index', 7), text='biçimsiz')
case_d('d_refuse_fj_kind_unknown', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'][2].__setitem__('kind', 'labels'), text='biçimsiz')
case_d('d_refuse_fj_path_traversal', 'ieee14', 'refuse', pre_fj=lambda fj, root: (wr(f'{os.path.dirname(root)}/outside.dat', 'o'), fj['files'][0].update(path='../outside.dat', sha256=sha(f'{os.path.dirname(root)}/outside.dat'))), text='kök dışına')
case_d('d_refuse_fj_path_absolute', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'][0].update(path=f"{root}/{fj['files'][0]['path']}"), text='mutlak')
case_d('d_refuse_fj_schema', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj.__setitem__('schema', 'join_files/2'), text='files.json schema')
case_d('d_refuse_fj_system', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj.__setitem__('system', 'ieee39'), text='files.json sistemi')
case_d('d_refuse_fj_files_empty', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj.__setitem__('files', []), text='files.json files')
case_d('d_refuse_fj_files_not_list', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj.__setitem__('files', {'a': 1}), text='files.json files')
case_d('d_refuse_fj_entry_not_object', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'].__setitem__(0, 'x'), text='biçimsiz')
case_d('d_refuse_fj_n_entries_vs_report', 'ieee14', 'refuse', pre_fj=lambda fj, root: None, pre_rep=lambda r: r.__setitem__('n_files', 17), text='n_files')

# files.json tam koşu tür sayıları, manifest.input_files bağı, audit.json totals/counts
case_d('d_refuse_fj_kind_count_short', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj['files'].pop(), text='tür sayıları')
case_d('d_refuse_fj_kind_count_train_only_shape', 'ieee14', 'refuse', pre_fj=lambda fj, root: fj.__setitem__('files', [dict(e, index=i) for i, e in enumerate(e for e in fj['files'] if e['kind'] in ('points', 'dsa_labels', 'strata', 'features_primary'))]), text='tür sayıları')
case_d('d_refuse_fj_kind_count_extra_strata', 'ieee14', 'refuse', pre_fj=lambda fj, root: (wr(f'{root}/runs/src_x/strata_extra.dat', 'e'), fj['files'].append(dict(index=len(fj['files']), kind='strata', path='runs/src_x/strata_extra.dat', sha256=sha(f'{root}/runs/src_x/strata_extra.dat')))), text='tür sayıları')
case_d('d_refuse_input_files_sha_differs', 'ieee14', 'refuse', pre_man=lambda m, g, root: m['input_files']['graph'].__setitem__(sorted(m['input_files']['graph'])[0], '3' * 64), text='input_files')
case_d('d_refuse_input_files_path_missing', 'ieee14', 'refuse', pre_man=lambda m, g, root: m['input_files']['loc'].pop(sorted(m['input_files']['loc'])[0]), text='input_files')
case_d('d_refuse_input_files_extra_path', 'ieee14', 'refuse', pre_man=lambda m, g, root: m['input_files']['records_a'].__setitem__('runs/other.dat', '3' * 64), text='input_files')
case_d('d_refuse_input_files_kind_missing', 'ieee14', 'refuse', pre_man=lambda m, g, root: m['input_files'].pop('attack_log'), text='input_files')
case_d('d_refuse_input_files_kind_extra', 'ieee14', 'refuse', pre_man=lambda m, g, root: m['input_files'].__setitem__('other', {}), text='input_files')
case_d('d_refuse_input_files_missing', 'ieee14', 'refuse', pre_man=lambda m, g, root: m.pop('input_files'), text='input_files')
for tk, tv in (('rows', {'sa': 14400, 'sb': 129599}), ('in_row_set', {'sa': 14400, 'sb': 1}), ('dsa_rows', {'sa': 12399, 'sb': 111600}), ('no_dsa_rows', {'sa': 2000, 'sb': 17999})):
    case_d(f'd_refuse_audit_totals_{tk}_wrong', 'ieee14', 'refuse', pre_aud=lambda a, tk=tk, tv=tv: a['totals'].__setitem__(tk, tv), text=f'totals.{tk}')
    case_d(f'd_refuse_audit_totals_{tk}_missing', 'ieee14', 'refuse', pre_aud=lambda a, tk=tk: a['totals'].pop(tk), text=f'totals.{tk}')
case_d('d_refuse_audit_totals_dsa_op_ids_wrong', 'ieee14', 'refuse', pre_aud=lambda a: a['totals'].__setitem__('dsa_op_ids', 1860), text='totals.dsa_op_ids')
case_d('d_refuse_audit_totals_dsa_op_ids_missing', 'ieee14', 'refuse', pre_aud=lambda a: a['totals'].pop('dsa_op_ids'), text='totals.dsa_op_ids')
case_d('d_refuse_audit_totals_missing', 'ieee14', 'refuse', pre_aud=lambda a: a.pop('totals'), text='audit.json totals')
case_d('d_refuse_audit_totals_train_only_values', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('totals', dict(rows={'sa': 8640, 'sb': 77760}, in_row_set={'sa': 8640, 'sb': 69157}, dsa_op_ids=1860, dsa_rows={'sa': 7440, 'sb': 66960}, no_dsa_rows={'sa': 1200, 'sb': 10800})), text='totals')
case_d('d_refuse_audit_counts_cell_wrong', 'ieee14', 'refuse', pre_aud=lambda a: a['counts'][0].__setitem__('rows', a['counts'][0]['rows'] + 1), text='audit.json counts')
case_d('d_refuse_audit_counts_missing', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('counts', []), text='audit.json counts')
case_d('d_refuse_audit_n_groups', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('n_groups', 72), text='n_groups')
case_d('d_refuse_audit_n_files_expected', 'ieee14', 'refuse', pre_aud=lambda a: a.__setitem__('n_files_expected', 511), text='n_files_expected')

# ---- Z1d kilidi: kod sınaması raporu ve kod dosyaları
def ct_path_d(root): return f'{root}/runs/join_codetest_{sha(f"{root}/generator/join_table.py")[:8]}/report.json'
case_d('d_refuse_codetest_report_missing', 'ieee14', 'refuse', post=lambda g, root: os.remove(ct_path_d(root)), text='kod sınaması raporu yok')
case_d('d_refuse_codetest_report_unparsable', 'ieee14', 'refuse', post=lambda g, root: wr(ct_path_d(root), '{bad'), text='runs/join_codetest')
case_d('d_refuse_codetest_all_pass_false', 'ieee14', 'refuse', post=lambda g, root: jd(dict(jl(ct_path_d(root)), all_pass=False), ct_path_d(root)), text='all_pass')
case_d('d_refuse_codetest_all_pass_missing', 'ieee14', 'refuse', post=lambda g, root: jd({k: v for k, v in jl(ct_path_d(root)).items() if k != 'all_pass'}, ct_path_d(root)), text='all_pass')
case_d('d_refuse_codetest_code_sha_mismatch', 'ieee14', 'refuse', post=lambda g, root: jd(dict(jl(ct_path_d(root)), code=dict(file='generator/join_table.py', sha256='0' * 64)), ct_path_d(root)), text='code.sha256')
case_d('d_refuse_codetest_code_file_wrong', 'ieee14', 'refuse', post=lambda g, root: jd(dict(jl(ct_path_d(root)), code=dict(file='generator/other.py', sha256=sha(f'{root}/generator/join_table.py'))), ct_path_d(root)), text='code.sha256')
case_d('d_refuse_codetest_test_code_sha', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/generator/code_test_join.py'), text='code_test_join.py')
case_d('d_refuse_codetest_test_code_sha_missing', 'ieee14', 'refuse', post=lambda g, root: jd({k: v for k, v in jl(ct_path_d(root)).items() if k != 'test_code_sha256'}, ct_path_d(root)), text='test_code_sha256')
case_d('d_refuse_codetest_card_sha', 'ieee14', 'refuse', post=lambda g, root: jd(dict(jl(ct_path_d(root)), card_sha256='0' * 64), ct_path_d(root)), text='card_sha256')
case_d('d_refuse_codetest_report_wrong_producer_prefix', 'ieee14', 'refuse', post=lambda g, root: shutil.move(os.path.dirname(ct_path_d(root)), f'{root}/runs/join_codetest_deadbeef'), text='kod sınaması raporu yok')
for f in ('selftest_audit_join.py', 'code_test_join.py', 'audit_join.py', 'join_table.py'):
    case_d(f'd_refuse_code_file_missing_{f.split(".")[0]}', 'ieee14', 'refuse', post=remove(lambda g, root, f=f: f'{root}/generator/{f}'), text=f'{f} yok')
case_d('d_positive_selftest_edit_recorded_in_lock', 'ieee14', 'write', post=append(lambda g, root: f'{root}/generator/selftest_audit_join.py'))   # öz-sınama SHA'sı yalnız kilide yazılır (kabul)
case_d('d_refuse_card_def_changed_on_disk', 'ieee14', 'refuse', post=append(lambda g, root: f'{root}/on_kayit/Z1D_BIRLESTIRME_KARTI.md'), text='tanım kartı')
case_d('d_refuse_card_def_missing_on_disk', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/on_kayit/Z1D_BIRLESTIRME_KARTI.md'), text='tanım kartı')

# ---- Z1d: denetimin okuduğu baytlara bağ (Z1b §6 emsali): audit_access_log.jsonl role == 'audit-read'
def resync_d(system):
    """Denetimden SONRA değiştirilmiş dosyalar için manifest.files'ı yeniden eşitler (yalnız audit-read bağı yakalayabilir)."""
    def m_(g, root):
        m = jl(f'{g}/manifest.json'); m['files'] = {fn: sha(f'{g}/{fn}') for fn in Z1D_MANIFEST_FILES_T}; jd(m, f'{g}/manifest.json')
    return m_
def swap_counts_d(r):
    a, b = r['counts']['rows'][0], r['counts']['rows'][1]; r['counts']['rows'][0] = [a[0], a[1], *b[2:]]; r['counts']['rows'][1] = [b[0], b[1], *a[2:]]
def drop_ar_d(name): return rewrite_log(lambda rows: [r for r in rows if not (r.get('role') == 'audit-read' and r['path'].endswith('/' + name))])
def stale_ar_d(name, sh='6' * 64):
    def f(rows):
        for r in rows:
            if r.get('role') == 'audit-read' and r['path'].endswith('/' + name): r['sha256'] = sh
        return rows
    return rewrite_log(f)
def dup_ar_d(name, same=False):
    def f(rows):
        d = [r for r in rows if r.get('role') == 'audit-read' and r['path'].endswith('/' + name)][0]
        return rows + [dict(d) if same else dict(d, sha256='7' * 64)]
    return rewrite_log(f)
for s in ('ieee14', 'ieee39'):
    case_d(f'd_refuse_ar_report_changed_after_audit_resynced_{s}', s, 'refuse', post=both(repd(lambda r: r['hygiene'].__setitem__('note', 'edited after audit')), resync_d(s)), text='audit-read')
    case_d(f'd_refuse_ar_npz_changed_after_audit_resynced_{s}', s, 'refuse', post=both(append(lambda g, root: f'{g}/join_table.npz', 'x'), resync_d(s)), text='audit-read')
case_d('d_refuse_ar_access_log_changed_after_audit_resynced', 'ieee14', 'refuse', post=both(append(lambda g, root: f'{g}/access_log.jsonl', '\n'), resync_d('ieee14')), text='audit-read')
case_d('d_refuse_ar_manifest_changed_after_audit_resynced', 'ieee14', 'refuse', post=both(mand(lambda m: m.__setitem__('note', 'edited after audit')), resync_d('ieee14')), text='audit-read')
case_d('d_refuse_ar_schema_changed_after_audit_resynced', 'ieee14', 'refuse', post=both(schd(lambda o: o.__setitem__('note', 'edited after audit')), resync_d('ieee14')), text='audit-read')
case_d('d_refuse_ar_files_json_changed_after_audit_resynced', 'ieee14', 'refuse', post=both(fjd(lambda o: o.__setitem__('note', 'edited after audit')), resync_d('ieee14')), text='audit-read')
for fn in Z1D_AUDIT_READ:
    tag = fn.split('.')[0]
    case_d(f'd_refuse_ar_entry_missing_{tag}', 'ieee14', 'refuse', post=drop_ar_d(fn), text='audit-read kaydı yok')
    case_d(f'd_refuse_ar_entry_stale_sha_{tag}', 'ieee14', 'refuse', post=stale_ar_d(fn), text='audit-read SHA')
    case_d(f'd_refuse_ar_entry_conflicting_dup_{tag}', 'ieee14', 'refuse', post=dup_ar_d(fn), text='audit-read SHA')
case_d('d_positive_ar_identical_duplicate_ok', 'ieee14', 'write', post=dup_ar_d('report.json', same=True))
case_d('d_refuse_ar_extra_entry_audit_json', 'ieee14', 'refuse', post=rewrite_log(lambda rows: rows + [dict(role='audit-read', path='runs/ieee14_join_v1/audit.json', sha256='0' * 64)]), text='beklenmeyen audit-read')
case_d('d_refuse_ar_extra_entry_unknown_file', 'ieee14', 'refuse', post=rewrite_log(lambda rows: rows + [dict(role='audit-read', path='runs/ieee14_join_v1/other.bin', sha256='0' * 64)]), text='beklenmeyen audit-read')
case_d('d_refuse_ar_role_changed_to_stat', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [dict(r, role='stat') if (r.get('role') == 'audit-read' and r['path'].endswith('/report.json')) else r for r in rows]), text='audit-read kaydı yok')
case_d('d_refuse_ar_log_unparsable', 'ieee14', 'refuse', post=lambda g, root: open(f'{g}/audit_access_log.jsonl', 'a').write('{bad json\n'), text='çözümlenemedi')
case_d('d_refuse_ar_log_empty', 'ieee14', 'refuse', post=lambda g, root: wr(f'{g}/audit_access_log.jsonl', ''), text='audit-read kaydı yok')
case_d('d_refuse_ar_entry_without_sha', 'ieee14', 'refuse', post=rewrite_log(lambda rows: rows + [dict(role='audit-read', path='runs/ieee14_join_v1/report.json')]), text='path/sha256')
case_d('d_refuse_ar_entries_point_to_other_folder', 'ieee14', 'refuse', post=rewrite_log(lambda rows: [dict(r, path=r['path'].replace('ieee14_join_v1', 'elsewhere')) if r.get('role') == 'audit-read' else r for r in rows]), text='audit-read kaydı yok')
case_d('d_positive_ar_abs_logpaths_ieee14', 'ieee14', 'write', abs_log=True)
case_d('d_positive_ar_abs_logpaths_ieee39', 'ieee39', 'write', abs_log=True)

# B-1/S-1: lock counts = report counts; report.json counts ile audit.json counts hücre hücre eşit (aşama toplamları korunur)
def move_cell(rows, col):
    """sb/train ve sb/val hücrelerinde (col) 1 birim kaydır: aşama toplamı sabit, alt küme ≤ üst küme korunur."""
    rows[4][col] -= 1; rows[5][col] += 1
def resync_ar_d(g, root):
    """audit_access_log.jsonl'daki audit-read SHA'larını bugünkü dosyalara eşitler (yalnız S-1 yakalayabilir)."""
    rows = [json.loads(l) for l in open(f'{g}/audit_access_log.jsonl') if l.strip()]
    for r in rows:
        if r.get('role') == 'audit-read' and os.path.basename(r['path']) in Z1D_AUDIT_READ: r['sha256'] = sha(f"{g}/{os.path.basename(r['path'])}")
    open(f'{g}/audit_access_log.jsonl', 'w').write(''.join(json.dumps(r) + '\n' for r in rows))
for ci, cn in ((2, 'rows'), (3, 'in_row_set'), (4, 'dsa_rows'), (5, 'dsa_ops')):
    case_d(f'd_refuse_s1_audit_counts_cell_moved_{cn}', 'ieee14', 'refuse', pre_aud=lambda a, cn=cn: (a['counts'][4].__setitem__(cn, a['counts'][4][cn] - 1), a['counts'][5].__setitem__(cn, a['counts'][5][cn] + 1)), text='audit.json counts hücresi')
    case_d(f'd_refuse_s1_report_counts_cell_moved_resynced_{cn}', 'ieee14', 'refuse', post=both(repd(lambda r, ci=ci: move_cell(r['counts']['rows'], ci)), resync_d('ieee14'), resync_ar_d), text='audit.json counts hücresi')
case_d('d_refuse_s1_audit_counts_duplicate_cell', 'ieee14', 'refuse', pre_aud=lambda a: a['counts'][3].__setitem__('split', 'train'), text='yinelenen')
case_d('d_refuse_s1_audit_counts_cell_set_differs', 'ieee14', 'refuse', pre_aud=lambda a: a['counts'][3].__setitem__('split', 'dev'), text='kümesi')

# ---- Z1d kilidi: argümanlar / kart / üzerine yazma / kilit klasörü
case_d('d_refuse_empty_decisions', 'ieee14', 'refuse', run_kw=dict(decisions='   '), text='--decisions')
case_d('d_refuse_empty_gate', 'ieee14', 'refuse', run_kw=dict(gate=''), text='--gate')
case_d('d_refuse_missing_decisions_arg', 'ieee14', 'refuse', run_kw=dict(omit=('decisions',)))
case_d('d_refuse_missing_gate_arg', 'ieee14', 'refuse', run_kw=dict(omit=('gate',)))
case_d('d_refuse_missing_card_arg', 'ieee14', 'refuse', run_kw=dict(omit=('card',)))
case_d('d_refuse_card_missing', 'ieee14', 'refuse', run_kw=dict(card='on_kayit/YOK.md'), text='kart dosyası yok')
case_d('d_refuse_card_is_definition_card', 'ieee14', 'refuse', run_kw=dict(card='on_kayit/Z1D_BIRLESTIRME_KARTI.md'), text='yalnız on_kayit/Z1D_KOSU_EKI.md')
case_d('d_refuse_card_is_definition_card_ieee39', 'ieee39', 'refuse', run_kw=dict(card='on_kayit/Z1D_BIRLESTIRME_KARTI.md'), text='yalnız on_kayit/Z1D_KOSU_EKI.md')
case_d('d_refuse_card_is_z1b_eki', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/Z1B_KOSU_EKI.md', 'x'), run_kw=dict(card='on_kayit/Z1B_KOSU_EKI.md'), text='yalnız on_kayit/Z1D_KOSU_EKI.md')
case_d('d_refuse_card_is_z1c_eki', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/Z1C_KOSU_EKI.md', 'x'), run_kw=dict(card='on_kayit/Z1C_KOSU_EKI.md'), text='yalnız on_kayit/Z1D_KOSU_EKI.md')
case_d('d_refuse_card_is_z1a_card', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/Z1A_KOSU_KARTI.md', 'x'), run_kw=dict(card='on_kayit/Z1A_KOSU_KARTI.md'), text='yalnız on_kayit/Z1D_KOSU_EKI.md')
case_d('d_refuse_card_other_file_in_on_kayit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/on_kayit/BASKA.md', 'x'), run_kw=dict(card='on_kayit/BASKA.md'), text='yalnız on_kayit/Z1D_KOSU_EKI.md')
case_d('d_refuse_card_outside_on_kayit', 'ieee14', 'refuse', pre_files=lambda g, root: wr(f'{root}/plan_taslak/Z1D_KOSU_EKI.md', 'x'), run_kw=dict(card='plan_taslak/Z1D_KOSU_EKI.md'), text='on_kayit')
case_d('d_refuse_plan_missing', 'ieee14', 'refuse', post=remove(lambda g, root: f'{root}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'), text='plan dosyası')
root, g = build_d('d_overwrite', 'ieee14')
k1, o1, ld = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D); f = f'{ld}/{SYS_D["ieee14"]["lock_out"]}'; s1 = sha(f) if os.path.exists(f) else None
k2, o2, _ = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D, decisions='different')
res.append(dict(case='d_refuse_overwrite_existing_lock', ok=(k1 == 0 and k2 != 0 and 'zaten var' in o2 and sha(f) == s1 and not any('.tmp' in x for x in os.listdir(ld))), exit=k2, msg=o2.splitlines()[-1][:170]))
root, g = build_d('d_overwrite_dry', 'ieee14')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/{SYS_D["ieee14"]["lock_out"]}', 'w').write('{"pre": "existing"}')
k3, o3, ld3 = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D, extra=['--dry'])
res.append(dict(case='d_refuse_overwrite_existing_lock_dry', ok=(k3 != 0 and 'zaten var' in o3 and open(f'{ld3}/{SYS_D["ieee14"]["lock_out"]}').read() == '{"pre": "existing"}'), exit=k3, msg=o3.splitlines()[-1][:170]))
root, g = build_d('d_second_lock', 'ieee39')
os.makedirs(f'{root}/on_kayit_out'); open(f'{root}/on_kayit_out/analiz_kumesi_kilidi_ieee39_ek_Z1d_deadbeef.json', 'w').write('{}')
k4d, o4d, ld4 = run(root, g, 'ieee39', package='Z1d', card=ANNEX_D)
res.append(dict(case='d_refuse_second_lock_same_package_system', ok=(k4d != 0 and 'ikinci kilit' in o4d and os.listdir(ld4) == ['analiz_kumesi_kilidi_ieee39_ek_Z1d_deadbeef.json']), exit=k4d, msg=o4d.splitlines()[-1][:170]))
root, g = build_d('d_other_pkg_locks_ok', 'ieee14')
os.makedirs(f'{root}/on_kayit_out')
for nm in ('analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'analiz_kumesi_kilidi_ieee14_ek_Z1b.json', 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json'): open(f'{root}/on_kayit_out/{nm}', 'w').write('{}')
k5d, o5d, ld5 = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D)
res.append(dict(case='d_positive_with_existing_z1a_z1b_z1c_locks_in_dir', ok=(k5d == 0 and len(os.listdir(ld5)) == 4 and SYS_D['ieee14']['lock_out'] in os.listdir(ld5)), exit=k5d, msg=o5d.splitlines()[-1][:170]))
root, g = build_d('d_lockdir_inside', 'ieee14')
k6d, o6d, ld6 = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D, ldir=f'{g}/sub_lock')
res.append(dict(case='d_refuse_lock_dir_inside_package_dir', ok=(k6d != 0 and not os.path.exists(f'{g}/sub_lock')), exit=k6d, msg=o6d.splitlines()[-1][:170]))
root, g = build_d('d_sys_mismatch', 'ieee14')
k7d, o7d, ld7 = run(root, g, 'ieee39', package='Z1d', card=ANNEX_D)
res.append(dict(case='d_refuse_cli_system_mismatch', ok=(k7d != 0 and not wrote(ld7)), exit=k7d, msg=o7d.splitlines()[-1][:170]))
root, g = build_d('d_sys_mismatch_39', 'ieee39')
k7e, o7e, ld7e = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D)
res.append(dict(case='d_refuse_cli_system_mismatch_39_as_14', ok=(k7e != 0 and not wrote(ld7e)), exit=k7e, msg=o7e.splitlines()[-1][:170]))
root, g = build_d('d_dir_missing', 'ieee14')
k8d, o8d, ld8 = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D, dir_=f'{root}/runs/does_not_exist')
res.append(dict(case='d_refuse_dir_missing', ok=(k8d != 0 and not wrote(ld8)), exit=k8d, msg=o8d.splitlines()[-1][:170]))
root, g = build_d('d_dir_other_name', 'ieee14')
shutil.copytree(g, f'{root}/runs/copy_join_v1')
k9d, o9d, ld9 = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D, dir_=f'{root}/runs/copy_join_v1')
res.append(dict(case='d_refuse_dir_not_fixed_path', ok=(k9d != 0 and not wrote(ld9) and '--dir yalnız' in o9d), exit=k9d, msg=o9d.splitlines()[-1][:170]))
root, g = build_d('d_dir_ieee39_name_for_ieee14', 'ieee14')
shutil.copytree(g, f'{root}/runs/ieee39_join_v1')
k9e, o9e, ld9e = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D, dir_=f'{root}/runs/ieee39_join_v1')
res.append(dict(case='d_refuse_dir_other_system_path', ok=(k9e != 0 and not wrote(ld9e) and '--dir yalnız' in o9e), exit=k9e, msg=o9e.splitlines()[-1][:170]))
# Z1b-biçimli klasör Z1d'ye, Z1d-biçimli klasör Z1a/Z1b/Z1c'ye verilirse reddedilir
root, g = build_b('d_z1b_folder_as_z1d', 'ieee14'); wr(f'{root}/{ANNEX_D}', 'x'); shutil.copy(Z1D_CARD, f'{root}/on_kayit/Z1D_BIRLESTIRME_KARTI.md')
shutil.copytree(g, f'{root}/runs/ieee14_join_v1')
k10d, o10d, ld10 = run(root, g, 'ieee14', package='Z1d', card=ANNEX_D, dir_=f'{root}/runs/ieee14_join_v1')
res.append(dict(case='d_refuse_z1b_folder_given_to_z1d', ok=(k10d != 0 and not wrote(ld10)), exit=k10d, msg=o10d.splitlines()[-1][:170]))
root, g = build_d('z1b_given_d_folder', 'ieee14'); wr(f'{root}/on_kayit/Z1B_KOSU_EKI.md', 'x')
k11d, o11d, ld11 = run(root, g, 'ieee14', package='Z1b', card='on_kayit/Z1B_KOSU_EKI.md')
res.append(dict(case='d_refuse_z1d_folder_given_to_z1b', ok=(k11d != 0 and not wrote(ld11)), exit=k11d, msg=o11d.splitlines()[-1][:170]))
wr(f'{root}/on_kayit/Z1C_KOSU_EKI.md', 'x')
k12d, o12d, ld12 = run(root, g, 'ieee14', package='Z1c', card='on_kayit/Z1C_KOSU_EKI.md', ldir=f'{root}/on_kayit_out2')
res.append(dict(case='d_refuse_z1d_folder_given_to_z1c', ok=(k12d != 0 and not wrote(ld12)), exit=k12d, msg=o12d.splitlines()[-1][:170]))
k13d, o13d, ld13 = run(root, g, 'ieee14', package='Z1a', card='on_kayit/Z1B_KOSU_EKI.md', ldir=f'{root}/on_kayit_out3')
res.append(dict(case='d_refuse_z1d_folder_given_to_z1a', ok=(k13d != 0 and not wrote(ld13)), exit=k13d, msg=o13d.splitlines()[-1][:170]))
# --card Z1d koşu eki başka paketlere verilirse reddedilir
root, g = build_d('d_annex_given_to_z1b', 'ieee14')
k14d, o14d, ld14 = run(root, g, 'ieee14', package='Z1b', card=ANNEX_D)
res.append(dict(case='d_refuse_z1d_annex_given_to_z1b', ok=(k14d != 0 and not wrote(ld14) and 'yalnız on_kayit/Z1B_KOSU_EKI.md' in o14d), exit=k14d, msg=o14d.splitlines()[-1][:170]))
k15d, o15d, ld15 = run(root, g, 'ieee14', package='Z1c', card=ANNEX_D, ldir=f'{root}/on_kayit_out2')
res.append(dict(case='d_refuse_z1d_annex_given_to_z1c', ok=(k15d != 0 and not wrote(ld15) and 'yalnız on_kayit/Z1C_KOSU_EKI.md' in o15d), exit=k15d, msg=o15d.splitlines()[-1][:170]))

# ---- Z1d: gerçek biçim uyumu: scratchpad'deki gerçek eğitim-yalnız (--groups train) üretici+denetçi çıktısı (varsa). Yazıcı bu klasörü reddetmelidir (delivery_verdict false); anahtar kümeleri sentetik klasörle karşılaştırılır.
for s in ('ieee14', 'ieee39'):
    REAL_D = f'{SCR}/z1d_integ2/{s}'
    if os.path.isdir(REAL_D) and all(os.path.exists(f'{REAL_D}/{f}') for f in Z1D_FOLDER):
        root_t, g_t = make_root_d(f'd_conf_template_{s}', s); rm = jl(f'{REAL_D}/manifest.json'); rr = jl(f'{REAL_D}/report.json'); ra_ = jl(f'{REAL_D}/audit.json')
        sm = jl(f'{g_t}/manifest.json'); sr = jl(f'{g_t}/report.json'); sa_ = jl(f'{g_t}/audit.json'); rf = jl(f'{REAL_D}/files.json'); sf = jl(f'{g_t}/files.json'); rs = jl(f'{REAL_D}/schema.json'); ss = jl(f'{g_t}/schema.json')
        ralog = [json.loads(l) for l in open(f'{REAL_D}/audit_access_log.jsonl', encoding='utf-8') if l.strip()]
        conf = dict(manifest_keys=set(sm) == set(rm), report_keys=set(sr) == set(rr), audit_keys=set(sa_) == set(ra_), audit_checks=set(ra_['checks']) == set(sa_['checks']) == set(checks_d(s)),
                    files_json_keys=set(rf) == set(sf) and set(rf['files'][0]) == set(sf['files'][0]) and rf['schema'] == sf['schema'] and {e['kind'] for e in rf['files']} == set(KINDS_D),
                    schema_keys=set(rs) == set(ss), manifest_files=sorted(rm['files']) == sorted(sm['files']) == sorted(Z1D_MANIFEST_FILES_T), locks_keys=sorted(rm['locks']) == sorted(SYS_D[s]['locks']),
                    counts_shape=rr['counts']['columns'] == sr['counts']['columns'] and all(len(r) == 6 for r in rr['counts']['rows']), rows_keys=all(set(rr[k]) == {'S-a', 'S-b'} for k in ('rows', 'rows_in_row_set', 'rows_dsa_file_ge0', 'rows_dsa_file_neg')),
                    preconditions_keys=set(rr['preconditions']) == set(sr['preconditions']), audit_rows_keys=all(k.split('/')[1] in ('sa', 'sb') for k in ra_['rows']),
                    audit_read_set={os.path.basename(e['path']) for e in ralog if e.get('role') == 'audit-read'} == set(Z1D_AUDIT_READ),
                    manifest_versions=(rm['python'], rm['numpy']) == ('3.12.10', '2.3.5'), manifest_access_log_entries=rm['access_log_entries'] == sum(1 for l in open(f'{REAL_D}/access_log.jsonl', encoding='utf-8') if l.strip()))
        res.append(dict(case=f'd_real_format_conformance_{s}', ok=all(conf.values()), checks=conf))
        root_p = f'{SC}/d_real_partial_{s}/root'
        for d in ('generator', 'on_kayit', 'plan_taslak'): os.makedirs(f'{root_p}/{d}')
        for f in Z1D_CODE: shutil.copy(f'{REPO}/generator/{f}', f'{root_p}/generator/{f}')
        shutil.copy(PLAN_SRC, f'{root_p}/plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'); shutil.copy(Z1D_CARD, f'{root_p}/on_kayit/Z1D_BIRLESTIRME_KARTI.md'); wr(f'{root_p}/{ANNEX_D}', 'x')
        for rel in SYS_D[s]['locks']: wr(f'{root_p}/{rel}', json.dumps(dict(name=rel)))
        gp = f'{root_p}/runs/{s}_join_v1'; shutil.copytree(REAL_D, gp)
        kl, ol, ldl = run(root_p, gp, s, package='Z1d', card=ANNEX_D)
        res.append(dict(case=f'd_refuse_real_partial_train_output_{s}', ok=(kl != 0 and not wrote(ldl) and 'delivery_verdict' in ol), exit=kl, msg=ol.splitlines()[-1][:170]))

# ---- Z1d: yazıcının pozitif sentetik kökleri (kilit yazılmamış; kök ajan çapraz denemeyi bunlarla yapar). Her çalıştırmada yeniden kurulur.
POS_D = f'{SCR}/z1d_positive_roots'
if os.path.isdir(POS_D): shutil.rmtree(POS_D)
for s in ('ieee14', 'ieee39'):
    pr, pg = make_root_d(s, s, base=POS_D)
    res.append(dict(case=f'd_positive_root_left_{s}', ok=os.path.isdir(pg) and sorted(os.listdir(pg)) == sorted(Z1D_FOLDER), root=pr))

# ------------------------------------------------------------------ hygiene
onk_same = tree_sig(f'{REPO}/on_kayit') == REAL_ONK; gen_same = tree_sig(f'{REPO}/generator') == REAL_GEN
def _diff(a, b): return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
res.append(dict(case='real_on_kayit_untouched', ok=onk_same, changed=_diff(REAL_ONK, tree_sig(f'{REPO}/on_kayit')) if not onk_same else []))
res.append(dict(case='real_generator_untouched', ok=gen_same, changed=_diff(REAL_GEN, tree_sig(f'{REPO}/generator')) if not gen_same else []))
n_ok = sum(1 for r in res if r['ok'])
for r in res: print(('PASS ' if r['ok'] else 'FAIL ') + r['case'] + ('' if r['ok'] else '  ' + json.dumps({k: v for k, v in r.items() if k != 'case'}, ensure_ascii=False)[:400]))
print(f'\nscratch: {SC}\n{n_ok}/{len(res)} passed')
sys.exit(0 if n_ok == len(res) else 1)
