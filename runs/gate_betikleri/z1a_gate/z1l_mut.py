# Gate Z1-L: post-lock tampering on copies of the e2e root; real verifier copy with --require ieee14,ieee39.
import os, sys, json, shutil, subprocess
base, work = sys.argv[1], sys.argv[2]
P = r'C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe'
L14 = 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1a.json'; L39 = 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1a_88d748d4.json'
def app(rel, b=b' '):
    def f(r): open(os.path.join(r, *rel.split('/')), 'ab').write(b)
    return f
def ed(rel, fn):
    def f(r):
        p = os.path.join(r, *rel.split('/')); J = json.load(open(p, encoding='utf-8')); fn(J); json.dump(J, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return f
M = []
for s in ('ieee14', 'ieee39'):
    for fn in ('report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl'): M.append((f'{s} folder file {fn} +1 byte', app(f'runs/{s}_leakage_v1/{fn}'), 'fail'))
M += [
 ('ieee14 folder file deleted (audit_access_log.jsonl)', lambda r: os.remove(os.path.join(r, 'runs/ieee14_leakage_v1/audit_access_log.jsonl')), 'fail'),
 ('ieee14 extra file in folder', lambda r: open(os.path.join(r, 'runs/ieee14_leakage_v1/notes.txt'), 'w').write('x'), 'fail'),
 ('ieee14 subfolder in folder', lambda r: os.makedirs(os.path.join(r, 'runs/ieee14_leakage_v1/sub')), 'fail'),
 ('card on_kayit/Z1A_KOSU_KARTI.md +1 byte', app('on_kayit/Z1A_KOSU_KARTI.md'), 'fail'),
 ('plan plan_taslak/ZENGINLESTIRME_PLANI_Z1.md +1 byte', app('plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'), 'fail'),
 ('source ieee14 points.json main +1 byte', app('runs/full_v1/points.json'), 'fail'),
 ('source ieee14 split file (on_kayit/split_assignment_ext.json)', app('on_kayit/split_assignment_ext.json'), 'fail'),
 ('source ieee14 S-b attack_log.jsonl', app('runs/static_b_0411896d/attack_log.jsonl'), 'fail'),
 ('source ieee14 S-a records_g10.npz (test group)', app('runs/static_a_0411896d/records_g10.npz', b'\0'), 'fail'),
 ('source ieee39 S-a report.json', app('runs/ieee39_static_a_88d748d4/report.json'), 'fail'),
 ('source ieee14 norm_train.json', app('runs/ieee14_graph_v1/norm_train.json'), 'fail'),
 ('source ieee14 M1-a access_log', app('runs/m1_dsa_v1/access_log.jsonl'), 'fail'),
 ('lock file ieee14 _ek_Sa', app('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json'), 'fail'),
 ('lock file ieee39 root lock', app('on_kayit/analiz_kumesi_kilidi_ieee39.json'), 'fail'),
 ('lock file ieee14 _ek_G', app('on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json'), 'fail'),
 ('Z1a lock: files[report.json] sha edited', ed(L14, lambda J: J['files'].__setitem__('report.json', 'a' * 64)), 'fail'),
 ('Z1a lock: audit_verdict FAIL', ed(L14, lambda J: J.__setitem__('audit_verdict', 'FAIL')), 'fail'),
 ('Z1a lock: check2_split_pass cal false', ed(L39, lambda J: J['check2_split_pass'].__setitem__('cal', False)), 'fail'),
 ('Z1a lock: card_sha256 edited', ed(L14, lambda J: J.__setitem__('card_sha256', 'b' * 64)), 'fail'),
 ('Z1a lock: source_files entry dropped (+n fixed)', ed(L14, lambda J: (J['source_files'].pop(next(iter(J['source_files']))), J.__setitem__('n_source_files', len(J['source_files'])))), '?'),
 ('Z1a lock: gate text edited', ed(L14, lambda J: J.__setitem__('gate', 'edited gate text')), '?'),
 ('Z1a lock: locked_at edited', ed(L14, lambda J: J.__setitem__('locked_at', '2020-01-01 00:00:00')), '?'),
 ('Z1a lock ieee39 deleted', lambda r: os.remove(os.path.join(r, *L39.split('/'))), 'fail'),
 ('Z1a lock ieee39 renamed to wrong v8', lambda r: os.rename(os.path.join(r, *L39.split('/')), os.path.join(r, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Z1a_deadbeef.json')), 'fail'),
 ('exporter code drift (generator/leakage_audit.py +comment)', app('generator/leakage_audit.py', b'\n# drift\n'), 'warn'),
 ('auditor code drift', app('generator/audit_leakage.py', b'\n# drift\n'), 'warn'),
]
for i, (lab, fn, exp) in enumerate(M):
    r = os.path.join(work, f'm{i:02d}'); shutil.rmtree(r, ignore_errors=True); shutil.copytree(base, r); fn(r)
    pr = subprocess.run([P, os.path.join(r, 'generator', 'verify_lock_z1.py'), '--require', 'ieee14,ieee39'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'))
    out = pr.stdout + pr.stderr
    fails = [l[6:][:120] for l in out.splitlines() if l.startswith('FAIL  ') and ':' in l]
    warns = [l[6:][:90] for l in out.splitlines() if l.startswith('WARN  ')]
    caught = (pr.returncode == 1) if exp == 'fail' else ((pr.returncode == 0 and bool(warns)) if exp == 'warn' else None)
    print(f'[{i:02d}] {lab}: exit {pr.returncode} expected {exp} -> {caught}\n      fails={fails[:2]} warns={warns[:1]}')
