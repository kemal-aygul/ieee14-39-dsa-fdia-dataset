# IEEE39 fizibilite ölçütleri F0–F4 (IEEE39_FIZIBILITE.md). TDS yok. Çıktı: runs/feas39_v1/eval.json
#   python feas39_eval.py
import os, json, collections, numpy as np

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'feas39_v2' if '--v2' in __import__('sys').argv else 'feas39_v1'))
GENS = [39, 30, 31, 32, 33, 34, 35, 36, 37, 38]          # pg/qg sırası: slack (39) + PV (30–38)
GEN_MODEL_BUS = [30, 31, 32, 33, 34, 35, 36, 37, 38, 39]  # GENROU sırası (crit_gen indeksi)

def jl(n): return json.load(open(os.path.join(OUT, n), encoding='utf-8'))
def disc(s, y):
    a, b = s[y == 1], s[y == 0]
    if len(a) == 0 or len(b) == 0: return float('nan')
    r = np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a]); return float(max(r, 1 - r))

if __name__ == '__main__':
    pts = jl('points.json'); fl = jl('flat.json')
    for p, f in zip(pts, fl): p.update(f)
    ok = [p for p in pts if p['flat_ok']]; byop = {p['op_id']: p for p in ok}
    R = collections.defaultdict(dict)
    for ln in open(os.path.join(OUT, 'probes.jsonl'), encoding='utf-8'):
        r = json.loads(ln); R[r['kappa']][r['key'].split('|')[0]] = r
    ops = sorted(byop); n_all = sum(len(v) for v in R.values())
    fails = sum(r['res'] == 'fail' for v in R.values() for r in v.values())
    per = {}
    for k, d in R.items():
        ys = [d[op]['y'] for op in ops if op in d]; det = [y for y in ys if y is not None]
        crit = collections.Counter(GEN_MODEL_BUS[d[op]['probes'][-1]['crit_gen']] for op in ops if op in d and d[op]['y'] == 0)
        md = [d[op]['probes'][-1].get('maxdev') for op in ops if op in d and d[op]['y'] == 1]
        per[k] = dict(det_rate=len(det) / len(ys), unsafe=float(np.mean([y == 0 for y in det])) if det else None, crit_gen=dict(crit),
                      stable_maxdev_med=float(np.median(md)) if md else None)
        per[k]['eligible'] = per[k]['det_rate'] >= 0.95 and per[k]['unsafe'] is not None and 0.10 <= per[k]['unsafe'] <= 0.90
    elig = [k for k in per if per[k]['eligible']]
    crit_all = collections.Counter()
    for k in elig: crit_all.update(per[k]['crit_gen'])
    names = ['alpha'] + [f'Pg{b}' for b in GENS] + [f'Qg{b}' for b in GENS] + ['sumPV']
    X = np.array([[byop[op]['alpha']] + byop[op]['pg'] + byop[op]['qg'] + [sum(byop[op]['pv'])] for op in ops])
    sysl = []
    for op in ops:
        ys = [R[k][op]['y'] for k in elig]
        sysl.append(0 if 0 in ys else (1 if all(y == 1 for y in ys) else None))
    m = np.array([y is not None for y in sysl]); yy = np.array([1 - y for y in sysl if y is not None])
    D = {v: disc(X[m, j], yy) for j, v in enumerate(names)} if elig else {}
    best_v = max(D, key=lambda v: D[v] if D[v] == D[v] else 0) if D else None
    F = dict(F0=(len(ok) / len(pts), len(ok) / len(pts) >= 0.80),
             F1=(len(elig), len(elig) >= 4),
             F2=(len(crit_all), len(crit_all) >= 3),
             F3=(None if best_v is None else (best_v, D[best_v]), best_v is not None and D[best_v] <= 0.90),
             F4=(fails / n_all if n_all else None, n_all > 0 and fails / n_all <= 0.05))
    res = dict(n_points=len(pts), n_flat_ok=len(ok), per_kappa=per, eligible=elig, crit_gens=dict(crit_all),
               sys_unsafe=float(yy.mean()) if len(yy) else None, sys_undet=int((~m).sum()), disc=D, criteria=F,
               feasible=all(v[1] for v in F.values()))
    json.dump(res, open(os.path.join(OUT, 'eval.json'), 'w', encoding='utf-8'), indent=1)
    print('arızasız', len(ok), '/', len(pts), 'TGOV1N ayarı', sum(p['tgov_adjust'] for p in pts))
    for k, v in per.items(): print(k, 'güvensiz', None if v['unsafe'] is None else round(v['unsafe'], 3), 'belirli', round(v['det_rate'], 3),
                                   'kritik', v['crit_gen'], 'kararlı ortanca sapma', v['stable_maxdev_med'], 'uygun', v['eligible'])
    print('sistem güvensiz', res['sys_unsafe'], 'belirsiz', res['sys_undet'])
    print('ayırıcılık ilk 5', sorted(((round(x, 3), v) for v, x in D.items() if x == x), reverse=True)[:5])
    for f, v in F.items(): print(f, v)
    print('FİZİBİL', res['feasible'])
