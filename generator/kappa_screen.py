# κ taraması (KAPPA_TARAMASI.md): pilotun 150 G = 1 noktasında 12 aday κ için θ = 250 ms'de tek deneme.
# Kaldığı yerden sürer (screen.jsonl). Çıktı: runs/kappa_screen_v1/.
#   python kappa_screen.py
import os, sys, json, time, hashlib
from multiprocessing import Pool
import gen_core as g

ROOT = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'pilot_v1'))
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'kappa_screen_v1'))
THETA = 0.250
BUDGET = 2200
NPROC = 6
CANDS = [('Line_2', 1), ('Line_3', 2), ('Line_5', 2), ('Line_3', 3), ('Line_6', 3), ('Line_19', 6),
         ('Line_10', 6), ('Line_8', 6), ('Line_9', 6), ('Line_11', 7), ('Line_17', 7), ('Line_7', 4)]

def jload(path): return json.load(open(path, encoding='utf-8'))
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def ver():
    hs = hashlib.sha256()
    for f in ('gen_core.py', 'kappa_screen.py'): hs.update(open(os.path.join(ROOT, f), 'rb').read())
    return hs.hexdigest()

def job(args):
    key, pt, kap = args; plog = []
    res = g.probe_retry(pt, kap, THETA, plog)
    y = {'stable': 1, 'unstable': 0}.get(res)
    return dict(key=key, kappa=f'{kap[0]}@{kap[1]}', res=res, y=y, n_tds=len(plog), probes=plog)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    man = dict(version=ver(), theta=THETA, cands=CANDS, pilot=PILOT)
    mp = os.path.join(OUT, 'manifest.json')
    if os.path.exists(mp) and jload(mp)['version'] != man['version']: sys.exit('Kod sürümü değişmiş; çıktı klasörünü elle ele alın.')
    json.dump(man, open(mp, 'w', encoding='utf-8'), indent=1)
    S2 = jload(os.path.join(PILOT, 's2.json')); cands = {p['op_id']: p for p in S2['candidates']}
    anchors = [cands[i] for i in S2['anchors']]
    nbrs = jload(os.path.join(PILOT, 's3.json'))
    g1 = anchors + [q for q in nbrs if q['G'] == 1 and q['flat_ok']]
    jobs, na = [], []
    for p in g1:
        for i, k in enumerate(CANDS):
            key = f"{p['op_id']}|n{i}"
            if p.get('uline') is not None and g.LINE_IDX[p['uline']] == k[0]: na.append(key)
            else: jobs.append((key, p, k))
    done = {}
    sp = os.path.join(OUT, 'screen.jsonl')
    if os.path.exists(sp):
        for ln in open(sp, encoding='utf-8'): r = json.loads(ln); done[r['key']] = r
    todo = [j for j in jobs if j[0] not in done]
    n_tds = sum(r['n_tds'] for r in done.values())
    log('nokta', len(g1), 'deneme', len(jobs), 'uygulanamaz', len(na), 'yapılmış', len(done), 'kalan', len(todo))
    if todo:
        with Pool(NPROC) as pool, open(sp, 'a', encoding='utf-8') as fo:
            for r in pool.imap_unordered(job, todo):
                fo.write(json.dumps(r) + '\n'); fo.flush(); done[r['key']] = r; n_tds += r['n_tds']
                if len(done) % 150 == 0: log(len(done), '/', len(jobs), 'TDS', n_tds, 'başarısız', sum(x['res'] == 'fail' for x in done.values()))
                if n_tds > BUDGET:
                    pool.terminate(); json.dump(dict(stopped='budget', n_tds=n_tds), open(os.path.join(OUT, 'stop.json'), 'w')); sys.exit('DURDU: bütçe')
    json.dump(dict(na=na, n_tds=n_tds), open(os.path.join(OUT, 'na.json'), 'w', encoding='utf-8'), indent=1)
    log('bitti', 'TDS', n_tds, 'başarısız', sum(x['res'] == 'fail' for x in done.values()))
