"""F1b eşdeğerlik sınaması (plan §6.1; Mk1; TDS harcar, kullanıcı onayıyla).

Gruplar (önceden kurala bağlı, sonuçtan bağımsız): band 0'ın pilot dışı ilk iki EĞİTİM grubu
(H1 sınaması `--f1b-groups` ile aynı kural: band 0 eğitim gruplarının [2:4] dilimi) → 4, 5.
(a) tek koşu  : full39.py --full --groups 4,5 --run-root ieee39_f1b_a
(b) 2 parça   : her adım P1–P4 iki parçada, aralarda Y1–Y3 eşitleme, sonra --merge (run-root ieee39_f1b_b)
Kabul (plan §6.1): s1/s1_pf/s3_nbrs/s4_plan/split/labels/points bayt eşit; anahtarlı jsonl'lar anahtar bazında eşit;
t13_repro/t15_probes sıralı eşit; report.json tests bölümü aynı (tests/h1/test_h1_equivalence.py cmp_dirs ile aynı liste).
Her TDS komutu `bash generator/ieee39_makine.sh 1 --lock-run -- …` ile (talimat §2d). Sonuç: runs/ieee39_f1b/f1b_compare.json.
Kullanım (repo kökünden): <ANDES python> runs/ieee39_f1b/f1b_kosu.py
"""
import hashlib, json, os, subprocess, sys, time

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PY = sys.executable
BASH = os.environ.get('GIT_BASH', r'C:\Program Files\Git\bin\bash.exe')
OUT = os.path.join(REPO, 'runs', 'ieee39_f1b')
PLAN = os.path.join(OUT, 'f1b_plan.json')
GROUPS = '4,5'
os.chdir(REPO)


def log(*a):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(str(x) for x in a)
    print(line, flush=True)
    open(os.path.join(OUT, 'f1b_kosu.log'), 'a', encoding='utf-8').write(line + '\n')


def full(*a, tds=True):
    cmd = [PY, 'generator/full39.py', '--full', '--groups', GROUPS, *a]
    if tds: cmd = [BASH, 'generator/ieee39_makine.sh', '1', '--lock-run', '--', *cmd]
    log('KOMUT', ' '.join(a))
    r = subprocess.run(cmd, env=dict(os.environ, PYTHONIOENCODING='utf-8', ANDES_PY=PY))   # --lock-run find_py ANDES_PY'yi ister (sürücü:330)
    log('ÇIKIŞ', r.returncode)
    if r.returncode != 0: sys.exit(f'F1b durdu: {" ".join(a)} çıkış {r.returncode}')


def jl(p): return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else []
def canon(x): return json.dumps(x, sort_keys=True)
def fsha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None


def compare(a, b):
    res = {}
    for f in ('s1.json', 's1_pf.json', 's3_nbrs.json', 's4_plan.json', 'split_assignment.json', 'labels.json', 'points.json'):
        res[f] = dict(kind='bayt', ok=fsha(os.path.join(a, f)) is not None and fsha(os.path.join(a, f)) == fsha(os.path.join(b, f)))
    for f in ('s2_flat.jsonl', 's3_flat.jsonl', 'a1_rows.jsonl', 's4_cct.jsonl', 's5_refine.jsonl', 's6_settle.jsonl', 't13_runs.jsonl', 't15_runs.jsonl'):
        ra = {x['key']: canon(x) for x in jl(os.path.join(a, f))}; rb = {x['key']: canon(x) for x in jl(os.path.join(b, f))}
        res[f] = dict(kind='anahtar', n=len(ra), ok=ra == rb)
    for f in ('t13_repro.jsonl', 't15_probes.jsonl'):
        res[f] = dict(kind='sıralı', ok=[canon(x) for x in jl(os.path.join(a, f))] == [canon(x) for x in jl(os.path.join(b, f))])
    ta = json.load(open(os.path.join(a, 'report.json'), encoding='utf-8'))['tests']; tb = json.load(open(os.path.join(b, 'report.json'), encoding='utf-8'))['tests']
    res['report.json:tests'] = dict(kind='bölüm', ok=canon(ta) == canon(tb))
    return res


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(PLAN):
        json.dump(dict(schema='ieee39_shard_plan/1', n_machines=2, github={'1': 'kemal-aygul', '2': 'kemal-aygul'},
                       note='F1b için üretim dışı parça planı (aynı makine, 2 parça); on_kayit/ieee39_shard_plan.json DEĞİL',
                       runs=dict(main={'1': [4], '2': [5]}, ext={'1': [], '2': []})), open(PLAN, 'w', encoding='utf-8'), indent=1)
    A = os.path.join(REPO, 'runs', 'ieee39_f1b_a'); B = os.path.join(REPO, 'runs', 'ieee39_f1b_b')
    parts = [os.path.join(REPO, 'runs', f'ieee39_f1b_b_parca{k}') for k in (1, 2)]
    log('=== F1b başladı; kod sürümü', fsha('generator/full39.py')[:16])
    full('--run-root', 'ieee39_f1b_a', '--approved')                                          # (a) tek koşu (kaldığı yerden sürer)
    for i, st in enumerate(('P1', 'P2', 'P3', 'P4')):                                          # (b) 2 parça
        for k in (1, 2):
            full('--run-root', 'ieee39_f1b_b', '--shard', str(k), '--shard-plan', PLAN, '--step', st, '--approved')
        if st != 'P4':
            for k in (1, 2):
                full('--run-root', 'ieee39_f1b_b', '--sync', f'Y{i + 1}', '--shard', str(k), '--shard-plan', PLAN, '--parts', *parts, tds=False)
    full('--run-root', 'ieee39_f1b_b', '--merge', '--shard-plan', PLAN, '--parts', *parts, tds=False)
    res = compare(A, B)
    out = dict(groups=[4, 5], a=os.path.relpath(A, REPO), b=os.path.relpath(B, REPO), plan_sha=fsha(PLAN),
               full39_sha=fsha('generator/full39.py'), gen_core39_sha=fsha('generator/gen_core39.py'), freeze_sha=fsha('on_kayit/ieee39_freeze.json'),
               python=PY, env=subprocess.run([PY, '-c', 'import sys,andes,numpy,scipy,kvxopt;print(sys.version.split()[0],andes.__version__,numpy.__version__,scipy.__version__,kvxopt.__version__)'], capture_output=True, text=True).stdout.strip(),
               results=res, all_ok=all(v['ok'] for v in res.values()), t=time.strftime('%Y-%m-%d %H:%M:%S'))
    json.dump(out, open(os.path.join(OUT, 'f1b_compare.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log('=== F1b bitti; all_ok =', out['all_ok'])
    sys.exit(0 if out['all_ok'] else 1)
