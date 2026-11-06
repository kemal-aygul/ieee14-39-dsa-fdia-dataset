"""freeze39_karar.py sınamaları: gerçek pilot dosyalarının geçici bir kopyasında (repo değişmez). TDS yok.
Kullanım: python generator/test_freeze39_karar.py"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..'))
W = os.path.join(HERE, 'freeze39_karar.py')
PIL = os.path.join(REPO, 'runs', 'ieee39_pilot_v1')
REC = 'on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md'
OK = ['--user-decision', 'test kararı', '--decision-date', '2026-11-06', '--deviation-record', REC, '--crash-threshold-approval', 'test onayı', '--crash-threshold', '3']
sha = lambda p: __import__('hashlib').sha256(open(p, 'rb').read()).hexdigest()
res = []


def fresh():
    t = tempfile.mkdtemp(prefix='fz39_')
    os.makedirs(os.path.join(t, 'generator')); os.makedirs(os.path.join(t, 'runs', 'ieee39_pilot_v1')); os.makedirs(os.path.join(t, 'on_kayit'))
    for f in ('gen_core39.py', 'full39.py'): shutil.copy(os.path.join(HERE, f), os.path.join(t, 'generator', f))
    for f in ('ieee39_freeze_candidate.json', 'report.json', 'run_log.jsonl'): shutil.copy(os.path.join(PIL, f), os.path.join(t, 'runs', 'ieee39_pilot_v1', f))
    resign(t)
    return t


def resign(t):   # kaydı adayın ve raporun şimdiki SHA'larıyla yaz (gerçek kayıttaki bağı taklit eder)
    r = os.path.join(t, 'runs', 'ieee39_pilot_v1')
    open(os.path.join(t, REC), 'w', encoding='utf-8').write(f"sapma kaydı (test)\naday {sha(os.path.join(r, 'ieee39_freeze_candidate.json'))}\nrapor {sha(os.path.join(r, 'report.json'))}\n")


def run(t, *args):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    p = subprocess.run([sys.executable, W, '--repo', t, *args], capture_output=True, text=True, encoding='utf-8', env=env)
    return p.returncode, p.stdout + p.stderr


def case(name, cond, out=''):
    res.append(cond); print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else '\n   ' + out[-300:]))


def edit_json(path, fn):
    d = json.load(open(path, encoding='utf-8')); fn(d); json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False)


t = fresh(); fz = os.path.join(t, 'on_kayit', 'ieee39_freeze.json'); cp = os.path.join(t, 'runs', 'ieee39_pilot_v1', 'ieee39_freeze_candidate.json')
rc, o = run(t, '--check', *OK); case('check geçer, yazmaz', rc == 0 and 'denetim geçti' in o and not os.path.exists(fz), o)
rc, o = run(t, *OK); case('onaysız yazmaz', rc != 0 and '--approved' in o and not os.path.exists(fz), o)
rc, o = run(t, '--approved', *OK); case('onaylı yazar', rc == 0 and os.path.exists(fz), o)
if os.path.exists(fz):
    f = json.load(open(fz, encoding='utf-8')); c = json.load(open(cp, encoding='utf-8'))
    same = all(f[k] == v for k, v in c.items() if k not in ('status', 'crash_threshold'))
    case('aday alanları birebir', same and f['status'] == 'frozen' and f['failed_criteria'] == ['floor'] and f['crash_threshold'] == 3, json.dumps(f)[:300])
    case('sapma SHA doğru', f['deviation_record_sha256'] == __import__('hashlib').sha256(open(os.path.join(t, REC), 'rb').read()).hexdigest() and f['crash_threshold_approval'] == 'test onayı')
    ev = [json.loads(l) for l in open(os.path.join(t, 'runs', 'ieee39_pilot_v1', 'run_log.jsonl'), encoding='utf-8')]
    case('run_log olayı pid\'siz eklendi (son pid\'li olay done kalır)', ev[-1]['event'] == 'freeze_written_karar' and 'pid' not in ev[-1] and [e for e in ev if 'pid' in e][-1]['event'] == 'done')
rc, o = run(t, '--approved', *OK); case('üzerine yazmaz', rc != 0 and 'zaten var' in o, o)
shutil.rmtree(t)

def neg(name, mut, args=OK, expect=''):
    t = fresh(); mut(t); rc, o = run(t, '--check', *args)
    case(name, rc != 0 and expect in o, o); shutil.rmtree(t)

rp = lambda t: os.path.join(t, 'runs', 'ieee39_pilot_v1', 'report.json')
neg('başka ölçüt de geçmezse reddeder', lambda t: (edit_json(rp(t), lambda d: d['pilot']['criteria'].update(t15=False)), resign(t)), expect='geçmeyen ölçütler')
neg('go_to_user false ise reddeder', lambda t: (edit_json(rp(t), lambda d: d['pilot'].update(go_to_user=False)), resign(t)), expect='go_to_user')
neg('kod sürümü farklıysa reddeder', lambda t: open(os.path.join(t, 'generator', 'full39.py'), 'a').write('\n'), expect='kod sürümü')
neg("son olay done değilse reddeder", lambda t: open(os.path.join(t, 'runs', 'ieee39_pilot_v1', 'run_log.jsonl'), 'a').write('{"pid": 1, "event": "resume"}\n'), expect='done')
neg('S* yoksa reddeder', lambda t: (edit_json(os.path.join(t, 'runs', 'ieee39_pilot_v1', 'ieee39_freeze_candidate.json'), lambda d: d.update(S_star=None)), resign(t)), expect='S*')
neg('aday-rapor tutarsızsa reddeder', lambda t: (edit_json(os.path.join(t, 'runs', 'ieee39_pilot_v1', 'ieee39_freeze_candidate.json'), lambda d: d.update(S_star=list(reversed(d['S_star'])))), resign(t)), expect='tutarsız')
neg('aday elle değiştirilirse reddeder (SHA bağı)', lambda t: edit_json(os.path.join(t, 'runs', 'ieee39_pilot_v1', 'ieee39_freeze_candidate.json'), lambda d: d.update(p_crit_frozen={'Line_4@2': 31})), expect='bağlı değil')
neg('rapor değiştirilirse reddeder (SHA bağı)', lambda t: edit_json(rp(t), lambda d: d.update(x=1)), expect='bağlı değil')
neg('başka on_kayit dosyası sapma kaydı sayılmaz', lambda t: shutil.copy(os.path.join(t, REC), os.path.join(t, 'on_kayit', 'IEEE39_SOZLESME_DEGISIKLIK_S5.md')), args=[a if a != REC else 'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5.md' for a in OK], expect='yalnız on_kayit/')
def two_k(t):
    edit_json(rp(t), lambda d: (d['pilot']['criteria'].update(floor=[2, 2, False]), d['pilot'].update(kept_kappa=d['pilot']['kept_kappa'][:2])))
    edit_json(os.path.join(t, 'runs', 'ieee39_pilot_v1', 'ieee39_freeze_candidate.json'), lambda d: d.update(kappa_set=d['kappa_set'][:2])); resign(t)
neg('3 κ altında reddeder', two_k, expect='az κ')
neg('rapor sürümü ≠ aday sürümü ise reddeder', lambda t: (edit_json(rp(t), lambda d: d['manifest'].update(generator_version='x')), resign(t)), expect='manifest')
neg('çökme eşiği onay metni yoksa reddeder', lambda t: None, args=[a for a in OK if a not in ('--crash-threshold-approval', 'test onayı')], expect='approval')
neg('sapma kaydı on_kayit dışındaysa reddeder', lambda t: None, args=[a if a != REC else 'runs/IEEE39_PILOT_SAPMA_KAYDI_P1.md' for a in OK], expect='on_kayit')
neg('sapma kaydı yoksa reddeder', lambda t: os.remove(os.path.join(t, REC)), expect='sapma kaydı yok')
neg('çökme eşiği yoksa reddeder', lambda t: None, args=OK[:-2], expect='crash-threshold')
neg('karar metni yoksa reddeder', lambda t: None, args=OK[2:], expect='--user-decision')
neg('tarih biçimi yanlışsa reddeder', lambda t: None, args=[a if a != '2026-11-06' else '06.11.2026' for a in OK], expect='YYYY-MM-DD')

print(f'{sum(res)} PASS / {len(res) - sum(res)} FAIL'); sys.exit(0 if all(res) else 1)
