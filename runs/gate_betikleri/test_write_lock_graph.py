import os, sys, json, shutil, subprocess, hashlib, time
ONLY_NEG = '--only-negative' in sys.argv
REPO = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
SCR = r'C:/Users/kemal/AppData/Local/Temp/claude/313f99077fce4cd0/e3212fb4-8708-4263-9995-5aab8b05e190/scratchpad'
SC = SCR + '/wlg_' + time.strftime('%H%M%S')
SRC = REPO + '/runs/graph_codetest_ca53d953'
REALA = SCR + '/realaud'
W = REPO + '/generator/write_lock_graph.py'
LOCKS = ['analiz_kumesi_kilidi_ieee14.json', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'analiz_kumesi_kilidi_ieee14_ek_Sb.json',
         'analiz_kumesi_kilidi_ieee39.json', 'analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json', 'analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
os.makedirs(SC, exist_ok=True)
res = []
def run(system, gdir, ldir, root, extra=(), decisions='scratch decisions', omit_decisions=False):
    cmd = [sys.executable, '-I', '-X', 'utf8', root + '/generator/write_lock_graph.py' if False else W, '--system', system, '--graph-dir', gdir, '--gate', 'scratch test gate',
           '--lock-dir', ldir, '--root', root, '--open-item', 'oi-1', '--open-item', 'oi-2', *extra]
    if not omit_decisions: cmd += ['--decisions', decisions]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'))
    return r.returncode, (r.stdout + r.stderr).strip()
def make_root(tag):
    root = f'{SC}/{tag}/root'; os.makedirs(root + '/generator'); os.makedirs(root + '/on_kayit')
    for f in ('audit_graph.py', 'export_graph.py', 'pyg_loader.py'): shutil.copy(f'{REPO}/generator/{f}', f'{root}/generator/{f}')
    for f in LOCKS: shutil.copy(f'{REPO}/on_kayit/{f}', f'{root}/on_kayit/{f}')
    return root
def write_audit(g, root, system, rel=False):
    name = os.path.basename(g)
    for fn in ('audit.json', 'audit_access_log.jsonl'):
        if os.path.exists(os.path.join(g, fn)): os.remove(os.path.join(g, fn))
    json.dump(dict(tool='audit_graph 1.0', system=system, graph_dir=name, pass_=True, synthetic=False, n_checks=16, failed_checks=[], code_sha256=sha(root + '/generator/audit_graph.py'),
                   checks=dict(features_primary_rows=dict(pass_=True, per_stage=dict(a=dict(n_graph=1, n_src=1), b=dict(n_graph=1, n_src=1))))), open(g + '/audit.json', 'w'))
    with open(g + '/audit_access_log.jsonl', 'w') as f:
        for fn in sorted(os.listdir(g)):
            if fn in ('audit.json', 'audit_access_log.jsonl'): continue
            p = os.path.join(g, fn); path = os.path.relpath(p, root).replace(os.sep, '/') if rel else os.path.abspath(p).replace(os.sep, '/')
            f.write(json.dumps(dict(t='x', tool='audit_graph 1.0', path=path, sha256=sha(p), role='audit-read')) + '\n')
        f.write(json.dumps(dict(t='x', tool='audit_graph 1.0', path='static_a_0411896d/constants.json', sha256='0' * 64, role='structural-check')) + '\n')   # kaynak dosyası: yok sayılmalı
def mk(system, tag, mutate=None, real_audit=False, rel=False):
    name = f'exp_{system}_1'; root = make_root(tag)
    base = f'{root}/runs/{tag}' if rel else f'{SC}/{tag}/g'; os.makedirs(base, exist_ok=True); g = f'{base}/{name}'
    shutil.copytree((REALA if real_audit else SRC) + '/' + name, g)
    m = json.load(open(g + '/manifest.json'))
    if not real_audit: m['groups_spec'] = 'all'          # tüm-grup durumu benzetimi
    ctx = dict(system=system, root=root); post = bool(getattr(mutate, 'post', False))
    if mutate and not post: mutate(g, m, ctx)
    json.dump(m, open(g + '/manifest.json', 'w'), indent=1)
    if not real_audit: write_audit(g, root, system, rel)        # denetim, manifest yazıldıktan SONRA (gerçek denetim de manifest.json'u okur)
    if mutate and post:
        mutate(g, m, ctx); json.dump(m, open(g + '/manifest.json', 'w'), indent=1)
    return g, f'{SC}/{tag}/on_kayit_scratch', root
def case(name, system, expect, mutate=None, real_audit=False, extra=(), expect_text=None, ldir_inside=False, rel=False, **kw):
    g, ld, root = mk(system, name, mutate, real_audit, rel)
    if ldir_inside: ld = os.path.join(g, 'sub_lock')
    code, out = run(system, g, ld, root, extra, **kw)
    wrote = os.path.isdir(ld) and bool(os.listdir(ld)) and not ldir_inside
    if expect == 'write': ok = code == 0 and wrote
    elif expect == 'dry': ok = code == 0 and not wrote
    else: ok = code != 0 and not wrote and (expect_text is None or expect_text in out)
    res.append(dict(case=name, system=system, expected=expect, exit=code, wrote=wrote, ok=bool(ok), msg=out.splitlines()[-1][:170] if out else ''))
    return g, ld, out, root
def aud(fn):
    def m_(g, m, ctx):
        a = json.load(open(g + '/audit.json')); fn(a); json.dump(a, open(g + '/audit.json', 'w'))
    m_.post = True
    return m_
def rewrite_log(g, fn):
    rows = [json.loads(l) for l in open(g + '/audit_access_log.jsonl') if l.strip()]; rows = fn(rows)
    open(g + '/audit_access_log.jsonl', 'w').write(''.join(json.dumps(r) + '\n' for r in rows))
if not ONLY_NEG:
    for s in ('ieee14', 'ieee39'):
        g, ld, out, root = case(f'positive_{s}', s, 'write')
        f = os.listdir(ld); L = json.load(open(os.path.join(ld, f[0]), encoding='utf-8')); m = json.load(open(g + '/manifest.json'))
        exp_name = 'analiz_kumesi_kilidi_ieee14_ek_G.json' if s == 'ieee14' else f"analiz_kumesi_kilidi_ieee39_ek_G_{m['source_v8']}.json"
        chk = dict(name_ok=f == [exp_name], files_all=sorted(L['graph_files']) == sorted(os.listdir(g)),
                   includes_logs=all(x in L['graph_files'] for x in ('access_log.jsonl', 'audit.json', 'audit_access_log.jsonl')),
                   files_sha_ok=all(sha(os.path.join(g, k)) == v for k, v in L['graph_files'].items()), graph_code=L['graph_code_sha256'] == m['code_sha256'] and L['graph_code_current_sha_matches'] is True,
                   audit_code=L['audit_code_sha256'] == sha(root + '/generator/audit_graph.py') == json.load(open(g + '/audit.json'))['code_sha256'],
                   locks=all(sha(root + '/' + L[k]) == L[k + '_sha'] for k in ('root_lock', 'sa_lock', 'sb_lock')), writer=L['writer_sha256'] == sha(W),
                   gate=L['gate'] == 'scratch test gate' and L['decisions'] == 'scratch decisions' and L['open_items'] == ['oi-1', 'oi-2'],
                   printed_sha=(sha(os.path.join(ld, f[0])) in out), parent=L['parent_lock'] == L['sb_lock'], no_tmp=not any('.tmp' in x for x in os.listdir(ld)))
        res.append(dict(case=f'positive_content_{s}', ok=all(chk.values()), checks=chk, out_name=f[0]))
        before = sha(os.path.join(ld, f[0])); code, out2 = run(s, g, ld, root)
        res.append(dict(case=f'refuse_overwrite_{s}', ok=bool(code == 1 and sha(os.path.join(ld, f[0])) == before and 'üzerine yazılmaz' in out2), exit=code))
    case('positive_relative_audit_log_paths', 'ieee14', 'write', rel=True)
    case('dry_run_no_write', 'ieee14', 'dry', extra=('--dry',))
# ---- fail-closed
for s in ('ieee14', 'ieee39'):
    case(f'audit_pass_false_{s}', s, 'refuse', aud(lambda a: a.update(pass_=False)), expect_text='pass_')
case('audit_stage_skipped', 'ieee14', 'refuse', aud(lambda a: a['checks']['features_primary_rows']['per_stage']['a'].update(skipped='--groups ile kismi')), expect_text='atlanmış')
case('audit_per_stage_empty', 'ieee14', 'refuse', aud(lambda a: a['checks']['features_primary_rows'].update(per_stage={})), expect_text='per_stage')
case('audit_fpr_missing', 'ieee14', 'refuse', aud(lambda a: a['checks'].pop('features_primary_rows')), expect_text='features_primary_rows')
case('audit_synthetic_true', 'ieee14', 'refuse', aud(lambda a: a.update(synthetic=True)), expect_text='sentetik')
case('audit_wrong_system', 'ieee14', 'refuse', aud(lambda a: a.update(system='ieee39')), expect_text='sistemi')
case('audit_other_graph_dir', 'ieee14', 'refuse', aud(lambda a: a.update(graph_dir='baska_klasor')), expect_text='başka')
# B-L2: denetimin kilide bağlanması
case('audit_code_sha256_missing', 'ieee14', 'refuse', aud(lambda a: a.pop('code_sha256')), expect_text='code_sha256 yok')
case('audit_code_sha256_malformed', 'ieee39', 'refuse', aud(lambda a: a.update(code_sha256='abc')), expect_text='code_sha256 yok')
case('audit_code_sha256_wrong', 'ieee14', 'refuse', aud(lambda a: a.update(code_sha256='0' * 64)), expect_text='uyuşmuyor')
def audit_py_changed(g, m, ctx): open(ctx['root'] + '/generator/audit_graph.py', 'a').write('\n# denetimden sonra değiştirildi\n')
audit_py_changed.post = True
case('audit_graph_py_changed_after_audit', 'ieee14', 'refuse', audit_py_changed, expect_text='code_sha256 diskteki')
def audited_file_changed(g, m, ctx):          # denetlenen dosya denetimden sonra değişti; manifest.files da güncellendi → yalnız denetim günlüğü bağı yakalar
    p = g + '/graph_static.npz'; open(p, 'ab').write(b'x'); m['files']['graph_static.npz'] = sha(p)
audited_file_changed.post = True
case('audited_file_changed_after_audit', 'ieee14', 'refuse', audited_file_changed, expect_text='denetlenen graf dosyası SHA')
def log_drop(g, m, ctx): rewrite_log(g, lambda rows: [r for r in rows if not r['path'].endswith('report.json')])
log_drop.post = True
case('audit_log_missing_graph_file', 'ieee14', 'refuse', log_drop, expect_text='denetlenmemiş')
def log_conflict(g, m, ctx):
    def f(rows): return rows + [dict(rows[0], sha256='2' * 64)]
    rewrite_log(g, f)
log_conflict.post = True
case('audit_log_conflicting_sha_entry', 'ieee14', 'refuse', log_conflict, expect_text='denetlenen graf dosyası SHA')
def log_bad(g, m, ctx): open(g + '/audit_access_log.jsonl', 'a').write('{bozuk\n')
log_bad.post = True
case('audit_log_unparsable_line', 'ieee14', 'refuse', log_bad, expect_text='çözümlenemedi')
def graph_code_changed(g, m, ctx): open(ctx['root'] + '/generator/export_graph.py', 'a').write('\n# dışa aktarımdan sonra değiştirildi\n')
case('graph_code_changed_after_export', 'ieee14', 'refuse', graph_code_changed, expect_text='export_graph.py SHA')
case('graph_code_changed_after_export_39', 'ieee39', 'refuse', graph_code_changed, expect_text='export_graph.py SHA')
# B-L1
case('decisions_empty', 'ieee14', 'refuse', decisions='   ', expect_text='--decisions boş')
case('decisions_omitted', 'ieee14', 'refuse', omit_decisions=True, expect_text='--decisions')
# gerçek (kısmi) denetim çıktıları
case('REAL_audit_json_partial_groups', 'ieee14', 'refuse', real_audit=True, expect_text='atlanmış')
case('REAL_audit_json_partial_groups_39', 'ieee39', 'refuse', real_audit=True, expect_text='atlanmış')
# manifest ve klasör
case('manifest_groups_spec_partial', 'ieee14', 'refuse', lambda g, m, c: m.update(groups_spec='2,3,4'), expect_text='groups_spec')
def lk_sha(g, m, c): k = sorted(m['locks'])[0]; m['locks'][k] = '0' * 64
case('manifest_lock_sha_mismatch', 'ieee14', 'refuse', lk_sha, expect_text='kilit SHA')
def lk_drop(g, m, c): m['locks'].pop(sorted(m['locks'])[0])
case('manifest_locks_missing_one', 'ieee14', 'refuse', lk_drop, expect_text='3 kilit')
def lk_nofile(g, m, c): k = sorted(m['locks'])[0]; m['locks'][k + '.yok'] = m['locks'].pop(k)
case('manifest_lock_file_absent', 'ieee14', 'refuse', lk_nofile, expect_text='diskte yok')
def files_bad(g, m, c): k = sorted(m['files'])[0]; m['files'][k] = '1' * 64
case('manifest_files_sha_mismatch', 'ieee14', 'refuse', files_bad, expect_text='files SHA')
def file_tamper(g, m, c): open(g + '/norm_train.json', 'a').write(' ')
file_tamper.post = True
case('graph_file_modified_after_audit_and_manifest', 'ieee14', 'refuse', file_tamper, expect_text='denetlenen graf dosyası SHA')
def subdir(g, m, c): os.makedirs(g + '/alt')
subdir.post = True
case('subfolder_present', 'ieee14', 'refuse', subdir, expect_text='alt klasör')
def lockin(g, m, c): open(g + '/analiz_kumesi_kilidi_ieee14_ek_G.json', 'w').write('{}')
lockin.post = True
case('lock_file_inside_graph_dir', 'ieee14', 'refuse', lockin, expect_text='kilit dosyası graf')
def noaudlog(g, m, c): os.remove(g + '/audit_access_log.jsonl')
noaudlog.post = True
case('missing_audit_access_log', 'ieee14', 'refuse', noaudlog, expect_text='audit_access_log')
case('lock_dir_inside_graph_dir', 'ieee14', 'refuse', ldir_inside=True, expect_text='içinde')
def srcv8(g, m, c): m.pop('source_v8')
case('manifest_source_v8_missing', 'ieee39', 'refuse', srcv8, expect_text='source_v8')
g, ld, root = mk('ieee14', 'empty_gate')
r = subprocess.run([sys.executable, '-I', '-X', 'utf8', W, '--system', 'ieee14', '--graph-dir', g, '--gate', ' ', '--decisions', 'd', '--lock-dir', ld, '--root', root], capture_output=True, text=True, encoding='utf-8', errors='replace')
res.append(dict(case='empty_gate', ok=bool(r.returncode == 1 and not os.path.isdir(ld)), exit=r.returncode))
res.append(dict(case='real_on_kayit_untouched', ok=bool(not [f for f in os.listdir(REPO + '/on_kayit') if '_ek_G' in f])))
json.dump(res, open(SC + '/results.json', 'w'), indent=1, ensure_ascii=False)
for r in res: print('PASS' if r['ok'] else 'FAIL', r['case'], r.get('exit', ''), r.get('msg', '')[:130])
print('ALL_OK', all(r['ok'] for r in res), len(res), 'only_negative' if ONLY_NEG else 'full', SC)
