# §6.4 (B2) istatistikleri: pilotta κ1 etiketinin slack P ile ayrılması. TDS yok.
# Girdi: runs/pilot_v1 (labels.json, s2.json, s3.json). Çıktı: runs/pilot_v1/b2_stats.json
#   python b2_stats.py
import os, json, numpy as np

PILOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'pilot_v1'))
THETA = 0.250

def jload(n): return json.load(open(os.path.join(PILOT, n), encoding='utf-8'))
def q(x): return None if x is None else round(x * 1e6)
def lab(lo, hi):                                  # v1.2 kuralı (B1)
    if lo is not None and q(lo) >= q(THETA): return 1
    if hi is not None and q(hi) <= q(THETA): return 0
    return None
def rank(a): return np.argsort(np.argsort(a)).astype(float)

if __name__ == '__main__':
    L = jload('labels.json'); ops = sorted(L)
    pts = {p['op_id']: p for p in jload('s2.json')['candidates']}; pts.update({p['op_id']: p for p in jload('s3.json')})
    y = np.array([lab(L[op]['cct'][0][1], L[op]['cct'][0][2]) for op in ops], dtype=float)
    sp = np.array([pts[op]['pg'][0] for op in ops])             # pg[0] = slack (bara 1) P, pu
    m = ~np.isnan(y); u = 1 - y[m]; s = sp[m]                   # u: 1 = güvensiz
    a, b = s[u == 1], s[u == 0]
    auc = float(np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a]))
    cand = np.unique(s); acc = [float(((s >= t) == (u == 1)).mean()) for t in cand]
    k = int(np.argmax(acc))
    ok = [i for i, op in enumerate(ops) if L[op]['cct'][0][0] == 'ok']
    mid = np.array([(L[ops[i]]['cct'][0][1] + L[ops[i]]['cct'][0][2]) / 2 for i in ok])
    rho = float(np.corrcoef(rank(mid), rank(sp[ok]))[0, 1])
    res = dict(n=int(m.sum()), n_unsafe=int(u.sum()), auc_slackP=auc, best_threshold=float(cand[k]), best_acc=acc[k],
               spearman_cct_slackP=rho, n_spearman=len(ok), note='etiket: κ1, θ = 250 ms, v1.2 kuralı; Spearman yalnız ok aramalarda')
    json.dump(res, open(os.path.join(PILOT, 'b2_stats.json'), 'w', encoding='utf-8'), indent=1)
    print(res)
