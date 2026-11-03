# IEEE39 eki v0.2 §5.1, §5.3, §5.4 tablolarının yeniden üretimi (fizibilite v2 verisi; TDS yok).
# Girdi: runs/feas39_v2/{points.json, flat.json, probes.jsonl}. Çıktı: runs/feas39_v2/pairs.json
#   python feas39_pairs.py
import os, json, itertools, collections, numpy as np

RUN = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'feas39_v2'))
GENS = [39, 30, 31, 32, 33, 34, 35, 36, 37, 38]                   # pg/qg sırası (feas39.py)
KAPPA = ['Line_4@2', 'Line_11@6', 'Line_17@10', 'Line_30@25']
P_CRIT = {'Line_4@2': 30, 'Line_11@6': 31, 'Line_17@10': 32, 'Line_30@25': 37}

def jl(n): return json.load(open(os.path.join(RUN, n), encoding='utf-8'))
def disc(s, u):
    a, b = s[u == 1], s[u == 0]
    if not len(a) or not len(b): return float('nan')
    r = np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a]); return float(max(r, 1 - r))
def best_thr(s, u, both=True):
    """En büyük dengeli doğruluk veren eşik ve yön (u: 1 = güvensiz). Eşitlikte küçük eşik."""
    best = (-1, None, None)
    for t in np.unique(s):
        for d in ((1, -1) if both else (1,)):
            pr = (s >= t) if d == 1 else (s <= t)
            ba = 0.5 * (pr[u == 1].mean() + (~pr)[u == 0].mean())
            if ba > best[0] + 1e-12: best = (float(ba), float(t), d)
    return best
def metrics(pred, u):
    return dict(bal_acc=float(0.5 * (pred[u == 1].mean() + (~pred)[u == 0].mean())), false_safe=float((~pred)[u == 1].mean()))

if __name__ == '__main__':
    pts = jl('points.json')
    for p, f in zip(pts, jl('flat.json')): p.update(f)
    pts = {p['op_id']: p for p in pts if p['flat_ok']}; ops = sorted(pts)
    R = collections.defaultdict(dict)
    for ln in open(os.path.join(RUN, 'probes.jsonl'), encoding='utf-8'):
        r = json.loads(ln); R[r['kappa']][r['key'].split('|')[0]] = r['y']
    names = ['alpha'] + [f'Pg{b}' for b in GENS] + [f'Qg{b}' for b in GENS] + ['sumPV']
    X = np.array([[pts[o]['alpha']] + pts[o]['pg'] + pts[o]['qg'] + [sum(pts[o]['pv'])] for o in ops])
    col = {n: j for j, n in enumerate(names)}
    out = dict(per_kappa={}, pairs=[], baselines={})
    for k in KAPPA:
        u = np.array([R[k][o] == 0 for o in ops])
        D = {n: disc(X[:, j], u) for j, n in enumerate(names)}; b = max(D, key=lambda n: D[n] if D[n] == D[n] else 0)
        out['per_kappa'][k] = dict(unsafe=float(u.mean()), best_var=b, best_disc=D[b])
    for S in itertools.combinations(KAPPA, 2):
        ys = [0 if any(R[k][o] == 0 for k in S) else (1 if all(R[k][o] == 1 for k in S) else None) for o in ops]
        m = np.array([y is not None for y in ys]); u = np.array([1 - y for y in ys if y is not None])
        D = {n: disc(X[m, j], u) for j, n in enumerate(names)}; b = max(D, key=lambda n: D[n] if D[n] == D[n] else 0)
        out['pairs'].append(dict(pair=list(S), minority=float(min(u.mean(), 1 - u.mean())), undet=int((~m).sum()), best_var=b, best_disc=D[b]))
    out['pairs'].sort(key=lambda r: (r['best_disc'], -r['minority'], r['pair']))
    S = out['pairs'][0]['pair']; out['S_star'] = S
    u = np.array([any(R[k][o] == 0 for k in S) for o in ops])
    pred = np.zeros(len(ops), bool); thr = {}
    for k in S:                                                      # (a) bileşik: her κ eşiği kendi etiketine göre
        s = X[:, col[f'Pg{P_CRIT[k]}']]; ba, t, d = best_thr(s, np.array([R[k][o] == 0 for o in ops]), both=False)
        thr[k] = t; pred |= s >= t
    out['baselines']['composite'] = dict(thresholds=thr, **metrics(pred, u), note='örneklem içi, iyimser')
    cands = [f'Pg{b}' for b in GENS] + [f'Qg{b}' for b in GENS]   # (b) en iyi tek değişken
    best = max(((best_thr(X[:, col[n]], u), n) for n in cands), key=lambda r: r[0][0])
    (ba, t, d), n = best; s = X[:, col[n]]; pr = (s >= t) if d == 1 else (s <= t)
    out['baselines']['single'] = dict(var=n, threshold=t, direction=d, **metrics(pr, u), note='örneklem içi, iyimser')
    json.dump(out, open(os.path.join(RUN, 'pairs.json'), 'w', encoding='utf-8'), indent=1)
    for k, v in out['per_kappa'].items(): print(k, v)
    for r in out['pairs']: print(r)
    print('S*', S, out['baselines'])
