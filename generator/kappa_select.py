# κ taraması seçim kuralı (KAPPA_TARAMASI.md, önceden kayıtlı). TDS yok.
# Girdi: runs/pilot_v1 (eski 5 κ, CCT aralıkları) + runs/kappa_screen_v1/screen.jsonl (12 aday, θ'da tek deneme).
# Çıktı: runs/kappa_screen_v1/selection.json
#   python kappa_select.py
import os, json, itertools, numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'pilot_v1'))
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'kappa_screen_v1'))
THETA = 0.250
OLD = ['Line_1@1', 'Line_1@2', 'Line_4@2', 'Line_7@5', 'Line_17@4']
VARS = ['alpha', 'Pg1', 'Pg2', 'Pg3', 'Pg6', 'Pg8', 'Qg1', 'Qg2', 'Qg3', 'Qg6', 'Qg8', 'sumPV']

def jload(p): return json.load(open(p, encoding='utf-8'))
def q(x): return None if x is None else round(x * 1e6)
def lab_old(c):                                   # (status, lo, hi); B1 düzeltmesiyle
    _, lo, hi = c
    if lo is not None and q(lo) >= q(THETA): return 1
    if hi is not None and q(hi) <= q(THETA): return 0
    return None
def auc(s, y):                                    # y: 1 = güvensiz; yön bağımsız ayırıcılık
    a, b = s[y == 1], s[y == 0]
    if len(a) == 0 or len(b) == 0: return float('nan')
    r = np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a]); return max(r, 1 - r)
def sys_lab(ys):
    if any(y == 0 for y in ys): return 0
    if all(y == 1 for y in ys): return 1
    return None

if __name__ == '__main__':
    L = jload(os.path.join(PILOT, 'labels.json')); ops = sorted(L)
    S2 = jload(os.path.join(PILOT, 's2.json')); pts = {p['op_id']: p for p in S2['candidates']}
    pts.update({p['op_id']: p for p in jload(os.path.join(PILOT, 's3.json'))})
    Y = {k: {op: lab_old(L[op]['cct'][i]) for op in ops} for i, k in enumerate(OLD)}
    scr = {}
    for ln in open(os.path.join(OUT, 'screen.jsonl'), encoding='utf-8'):
        r = json.loads(ln); scr.setdefault(r['kappa'], {})[r['key'].split('|')[0]] = r['y']
    Y.update(scr)
    X = {}
    for op in ops:
        p = pts[op]; X[op] = [p['alpha']] + list(p['pg']) + list(p['qg']) + [sum(p['pv'])]
    X = np.array([X[op] for op in ops]); grp = np.array([pts[op]['group_id'] for op in ops])

    per = {}
    for k, d in Y.items():
        ys = [d.get(op) for op in ops]; det = [y for y in ys if y is not None]
        yy = np.array([np.nan if y is None else 1 - y for y in ys])            # 1 = güvensiz
        m = ~np.isnan(yy)
        per[k] = dict(old=k in OLD, n=len(ys), det_rate=len(det) / len(ys), unsafe=float(np.mean([y == 0 for y in det])) if det else None,
                      auc={v: round(auc(X[m, j], yy[m]), 4) for j, v in enumerate(VARS)})
        per[k]['eligible'] = per[k]['det_rate'] >= 0.95 and per[k]['unsafe'] is not None and 0.10 <= per[k]['unsafe'] <= 0.90
    elig = [k for k in Y if per[k]['eligible']]

    sets = []
    for S in itertools.combinations(elig, 5):
        sy = [sys_lab([Y[k].get(op) for k in S]) for op in ops]
        und = np.mean([y is None for y in sy]); det = np.array([y is not None for y in sy])
        yy = np.array([1 - y for y in sy if y is not None]); minority = min(yy.mean(), 1 - yy.mean())
        if minority < 0.15 or und > 0.05: continue
        disc = {v: auc(X[det, j], yy) for j, v in enumerate(VARS)}
        unsafe_ops = [op for op, y in zip(ops, sy) if y == 0]
        sole = {k: sum(1 for op in unsafe_ops if Y[k].get(op) == 0 and all(Y[j].get(op) != 0 for j in S if j != k)) for k in S}
        n_bind = sum(c >= 0.05 * len(unsafe_ops) for c in sole.values())
        sets.append(dict(set=list(S), max_disc=max(disc.values()), argmax=max(disc, key=disc.get), minority=float(minority), undet=float(und),
                         n_binding=n_bind, sole=sole, n_old=sum(k in OLD for k in S)))
    sets.sort(key=lambda s: (s['max_disc'], -s['n_binding'], -s['n_old']))
    best = sets[0] if sets else None
    chosen = best if best and best['max_disc'] <= 0.90 else None
    lr = None
    if best:
        try:
            from sklearn.linear_model import LogisticRegression
            from sklearn.model_selection import GroupKFold, cross_val_predict
            from sklearn.preprocessing import StandardScaler
            from sklearn.pipeline import make_pipeline
            from sklearn.metrics import roc_auc_score
            sy = [sys_lab([Y[k].get(op) for k in best['set']]) for op in ops]; m = np.array([y is not None for y in sy])
            yy = np.array([1 - y for y in sy if y is not None])
            pr = cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), X[m], yy, groups=grp[m],
                                   cv=GroupKFold(5), method='predict_proba')[:, 1]
            lr = float(roc_auc_score(yy, pr))
        except ImportError: lr = 'sklearn yok'
    res = dict(theta=THETA, per_kappa=per, eligible=elig, n_sets=len(sets), top10=sets[:10], best=best, chosen=chosen, logreg_auc_best=lr)
    json.dump(res, open(os.path.join(OUT, 'selection.json'), 'w', encoding='utf-8'), indent=1, default=float)
    for k in Y: print(k, 'eski' if per[k]['old'] else 'yeni', 'belirli', round(per[k]['det_rate'], 3), 'güvensiz', None if per[k]['unsafe'] is None else round(per[k]['unsafe'], 3),
                      'uygun', per[k]['eligible'], 'en güçlü', max(per[k]['auc'].items(), key=lambda kv: kv[1] if kv[1] == kv[1] else 0))
    print('uygun', elig, 'küme sayısı', len(sets))
    for s in sets[:5]: print(round(s['max_disc'], 3), s['argmax'], s['set'], 'azınlık', round(s['minority'], 3), 'bağlayıcı', s['n_binding'], s['sole'])
    print('seçilen', None if chosen is None else chosen['set'], 'lojistik AUC (bilgi)', lr)
