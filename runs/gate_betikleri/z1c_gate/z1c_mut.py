# Gate Z1c-L: post-lock tampering IN PLACE on the e2e root (each mutation reverted byte-exactly before the next); real verifier copy, --package all --require Z1c:ieee14,Z1c:ieee39.
import os, sys, json, shutil, subprocess
root = os.path.abspath(sys.argv[1]); P = r'C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe'
L14 = 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json'; L39 = 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json'; G = 'runs/ieee14_localization_v1'
A = lambda rel: os.path.join(root, *rel.split('/'))
def verify():
    pr = subprocess.run([P, A('generator/verify_lock_z1.py'), '--package', 'all', '--require', 'Z1c:ieee14,Z1c:ieee39'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'))
    out = pr.stdout + pr.stderr
    return pr.returncode, [l[6:] for l in out.splitlines() if l.startswith('FAIL  ') and ': [' in l], [l[6:] for l in out.splitlines() if l.startswith('WARN  ')]
def app(rel, b=b' '): return [('append', rel, b)]
def edit(rel, fn): return [('edit', rel, fn)]
def lk(fn, rel=L14): return edit(rel, fn)
def drop_src(J): k = sorted(J['source_files'])[0]; J['source_files'].pop(k); J['n_source_files'] = len(J['source_files'])
def swap_graph(J): k = sorted(J['graph_record_files'])[0]; J['graph_record_files'][k + '.x'] = J['graph_record_files'].pop(k)
M = [(f'label npz {G}/labels_loc_sa_g3.npz +1 byte', app(f'{G}/labels_loc_sa_g3.npz', b'\0'), 'fail')]
for fn in ('report.json', 'manifest.json', 'audit.json', 'audit_access_log.jsonl', 'schema.json', 'access_log.jsonl'): M.append((f'folder file {fn} +1 byte', app(f'{G}/{fn}'), 'fail'))
M += [
 ('source runs/static_b_0411896d/records_g5.npz +1 byte', app('runs/static_b_0411896d/records_g5.npz', b'\0'), 'fail'),
 ('source runs/static_a_0411896d/records_g117.npz (test group) +1 byte', app('runs/static_a_0411896d/records_g117.npz', b'\0'), 'fail'),
 ('graph file runs/ieee14_graph_v1/graph_records_sb_g7.npz +1 byte', app('runs/ieee14_graph_v1/graph_records_sb_g7.npz', b'\0'), 'fail'),
 ('lock file on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json +1 byte', app('on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json'), 'fail'),
 ('lock file on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json +1 byte', app('on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json'), 'fail'),
 ('definition card on_kayit/Z1C_TANIM_KARTI.md +1 byte', app('on_kayit/Z1C_TANIM_KARTI.md'), 'fail'),
 ('run addendum on_kayit/Z1C_KOSU_EKI.md +1 byte', app('on_kayit/Z1C_KOSU_EKI.md'), 'fail'),
 ('plan +1 byte', app('plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'), 'fail'),
 ('lock map: source_files entry dropped (n fixed) -> lock != manifest', lk(drop_src), 'fail'),
 ('lock map: graph_record_files key renamed', lk(swap_graph), 'fail'),
 ('lock map: lock_files entry value changed', lk(lambda J: J['lock_files'].__setitem__(sorted(J['lock_files'])[0], 'c' * 64)), 'fail'),
 ('lock: files[labels_loc_sb_g9.npz] sha changed', lk(lambda J: J['files'].__setitem__('labels_loc_sb_g9.npz', 'd' * 64)), 'fail'),
 ('lock: audit_rows_total b-1', lk(lambda J: J['audit_rows_total'].__setitem__('b', J['audit_rows_total']['b'] - 1)), 'fail'),
 ('lock: card_def_sha256 changed', lk(lambda J: J.__setitem__('card_def_sha256', 'e' * 64)), 'fail'),
 ('lock: card_file -> definition card (sha set to its sha)', lk(lambda J: (J.__setitem__('card_file', 'on_kayit/Z1C_TANIM_KARTI.md'), J.__setitem__('card_sha256', J['card_def_sha256']))), 'fail'),
 ('lock: gate text edited', lk(lambda J: J.__setitem__('gate', 'edited')), '?'),
 ('extra file in folder', [('create', f'{G}/notes.txt', b'x')], 'fail'),
 ('label file deleted', [('delete', f'{G}/labels_loc_sb_g100.npz', None)], 'fail'),
 ('ieee39 lock renamed to wrong v8', [('rename', L39, 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_deadbeef.json')], 'fail'),
 ('ieee39 lock deleted (with --require Z1c:ieee39)', [('delete', L39, None)], 'fail'),
 ('producer code drift', app('generator/localization_labels.py', b'\n# drift\n'), 'warn'),
 ('auditor code drift', app('generator/audit_localization.py', b'\n# drift\n'), 'warn'),
]
rc0, f0, w0 = verify(); print('clean baseline: exit', rc0, 'fails', f0[:2], 'warns', w0[:2])
for i, (lab, ops, exp) in enumerate(M):
    saved = []
    for op, rel, arg in ops:
        p = A(rel)
        if op in ('append', 'edit', 'delete'): saved.append((p, open(p, 'rb').read()))
        if op == 'append': open(p, 'ab').write(arg)
        elif op == 'edit': J = json.load(open(p, encoding='utf-8')); arg(J); json.dump(J, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        elif op == 'delete': os.remove(p)
        elif op == 'create': open(p, 'wb').write(arg); saved.append((p, None))
        elif op == 'rename': os.rename(p, A(arg)); saved.append(('rename', A(arg), p))
    rc, fails, warns = verify()
    for s in reversed(saved):
        if s[0] == 'rename': os.rename(s[1], s[2])
        elif s[1] is None: os.remove(s[0])
        else: open(s[0], 'wb').write(s[1])
    caught = (rc == 1) if exp == 'fail' else ((rc == 0 and bool(warns)) if exp == 'warn' else None)
    print(f'[{i:02d}] {lab}: exit {rc} expected {exp} -> {caught}\n      {[f[f.find(": [") + 2:][:110] for f in fails[:2]]} {[w[w.find("[K7]"):][:60] for w in warns[:1]]}')
rc1, f1, w1 = verify(); print('restored baseline: exit', rc1, 'fails', f1[:2], 'warns', w1[:2])
