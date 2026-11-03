# θ_s = 200 ms duyarlılık etiketi (Tanımlar §6.3, ikincil analiz). Pilot çıktılarından türetilir:
# s4_cct.jsonl + s5_refine.json (250 ms iyileştirmesi) taban alınır; 200 ms'de belirsiz kalan aramalar
# aynı iyileştirme kuralıyla (g.refine, 1 ms) bölünür. Yeni dosyalar: s5_refine_200.json, labels_theta200.json.
#   python label_theta200.py
import os, json, time, numpy as np
from multiprocessing import Pool
import gen_core as g

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'pilot_v1'))
THETA_S = 0.200
NPROC = 6

def P(name): return os.path.join(OUT, name)
def jload(name): return json.load(open(P(name), encoding='utf-8'))
def jdump(obj, name): json.dump(obj, open(P(name), 'w', encoding='utf-8'), indent=1)
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def refine_job(args): key, pt, kap, c = args; c = g.refine(pt, kap, c); c['key'] = key; return c

def m_min(cs, th):
    ms = [(g.margin(c, th), c) for c in cs]
    defined = [(m, cens) for (m, cens), c in ms if not np.isnan(m)]
    if not defined: return dict(M_min=None, M_min_censored=None, M_min_partial=True)
    m, cens = min(defined, key=lambda x: x[0])
    return dict(M_min=m, M_min_censored=cens, M_min_partial=len(defined) < len(cs))

if __name__ == '__main__':
    C = {}
    for ln in open(P('s4_cct.jsonl'), encoding='utf-8'): c = json.loads(ln); C[c['key']] = c
    for r in jload('s5_refine.json'): C[r['key']] = r
    S2 = jload('s2.json'); cands = {p['op_id']: p for p in S2['candidates']}
    pts = {**{a: cands[a] for a in S2['anchors']}, **{q['op_id']: q for q in jload('s3.json')}}
    if not os.path.exists(P('s5_refine_200.json')):
        rj = [(k, pts[k.split('|')[0]], g.KAPPA[int(k.split('|')[1])], c) for k, c in C.items()
              if g.kappa_label(c, THETA_S) is None and c['cct_lo'] is not None and c['cct_hi'] is not None]
        log('200 ms iyileştirme', len(rj), 'arama')
        with Pool(NPROC) as pool: R = pool.map(refine_job, rj) if rj else []
        jdump(R, 's5_refine_200.json')
    R = jload('s5_refine_200.json')
    for r in R: C[r['key']] = r
    ops = sorted({k.split('|')[0] for k in C}); K = len(g.KAPPA)
    labels = {}
    for op in ops:
        cs = [C[f'{op}|{i}'] for i in range(K)]
        yk = [g.kappa_label(c, THETA_S) for c in cs]
        labels[op] = dict(cct=[(c['cct_status'], c['cct_lo'], c['cct_hi']) for c in cs], y_star_200=yk,
                          margin_200=[g.margin(c, THETA_S) for c in cs], y_star_sys_200=g.system_label(yk), **{k + '_200': v for k, v in m_min(cs, THETA_S).items()})
    jdump(dict(theta_s=THETA_S, refine_tds=sum(r['refine_tds'] for r in R), labels=labels), 'labels_theta200.json')
    ys = [v['y_star_sys_200'] for v in labels.values()]; det = [y for y in ys if y is not None]
    log('θ_s 200 ms', 'nokta', len(ys), 'belirsiz sistem', sum(y is None for y in ys), 'belirsiz κ', sum(y is None for v in labels.values() for y in v['y_star_200']),
        'güvensiz pay', round(float(np.mean([y == 0 for y in det])), 4), 'iyileştirme TDS', sum(r['refine_tds'] for r in R))
