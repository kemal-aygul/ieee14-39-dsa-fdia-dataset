# A1 eki (v1.3 §5, §13.2 "Rapor", §14 A1/N8): güç akışı kabul oranı ve ayrık olay kataloğunun uygulanabilirlik sayımı.
# Yalnız güç akışı (gen_core.pf_point; TDS yok). Kataloğun tamamı her çapada PF ile denenir: 88 yük basamağı
# (11 bara × {2, 5, 10, 20} MW × ±; büyüklük kuralını sağlamayanlar uygulanamaz sayılır) ve 19 N-1.
# Çapa örneği: her grubun ilk çapası (`_d0`), ana + ek 120 grup → 120 çapa (64 bin PF'lik tam sayım ≈ 12 sa süreceği için).
#   python a1_addendum.py [--nproc 4]  → runs/combined_v1/a1_addendum.json (+ a1_rows.jsonl, sürdürülebilir)
import os, sys, json, hashlib
from multiprocessing import Pool
import numpy as np
import gen_core as g

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs')
RUNS = dict(main='full_v1', ext='full_v1_ext_1342feda')
OUT = os.path.join(ROOT, 'combined_v1')
NPROC = int(sys.argv[sys.argv.index('--nproc') + 1]) if '--nproc' in sys.argv else 4

def job(a):
    run, op, anchor = a
    base = dict(alpha=anchor['alpha'], lj=anchor['lj'], pv=anchor['pv'])
    p_bus = g.P0 * anchor['alpha'] * np.array(anchor['lj'])
    ls = []
    for k in range(g.NPQ):
        for mw in g.LSTEP_MW:
            for s in (-1, 1):
                rule = (s < 0 and mw / 100 <= 0.8 * p_bus[k]) or (s > 0 and mw / 100 <= 1.0 * p_bus[k])
                if not rule: ls.append(dict(k=k, mw=s * mw, rule=False, valid=False, reason='magnitude_rule')); continue
                r = g.pf_point(dict(base, lstep=(k, s * mw / 100)))
                ls.append(dict(k=k, mw=s * mw, rule=True, valid=bool(r['valid']), reason=r.get('reason')))
    n1 = []
    for k in g.N1_LINES:
        r = g.pf_point(dict(base, uline=int(k)))
        n1.append(dict(line=g.LINE_IDX[k], valid=bool(r['valid']), reason=r.get('reason')))
    return dict(run=run, op_id=op, group_id=anchor['group_id'], band=anchor['band'], loadstep=ls, n1=n1)

def summ(rows):
    ls = np.array([sum(x['valid'] for x in r['loadstep']) for r in rows]); rule = np.array([sum(x['rule'] for x in r['loadstep']) for r in rows])
    n1 = np.array([sum(x['valid'] for x in r['n1']) for r in rows])
    reasons = {}
    for r in rows:
        for x in r['loadstep'] + r['n1']:
            if not x['valid']: reasons[x['reason']] = reasons.get(x['reason'], 0) + 1
    st = lambda v: dict(mean=round(float(v.mean()), 2), min=int(v.min()), median=float(np.median(v)), max=int(v.max()))
    return dict(n_anchors=len(rows), loadstep_valid_of_88=st(ls), loadstep_rule_ok_of_88=st(rule), n1_valid_of_19=st(n1),
                ge3_loadstep_mags=int(sum(len({abs(x['mw']) for x in r['loadstep'] if x['valid']}) >= 3 for r in rows)),
                ge1_n1=int(sum(v >= 1 for v in n1)), invalid_reasons=reasons)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); rows_path = os.path.join(OUT, 'a1_rows.jsonl')
    done = {json.loads(l)['op_id'] for l in open(rows_path, encoding='utf-8')} if os.path.exists(rows_path) else set()
    todo, accept = [], {}
    for k, run in RUNS.items():
        pts = json.load(open(os.path.join(ROOT, run, 'points.json'), encoding='utf-8'))['points']
        anchors = [p for p in pts if p['event_type'] == 'none']
        assert len(anchors) == 300
        todo += [(k, p['op_id'], p) for p in anchors if p['op_id'].endswith('_d0') and p['op_id'] not in done]
        cands = json.load(open(os.path.join(ROOT, run, 's1.json'), encoding='utf-8'))
        npf = sum(p['n_pf'] for p in cands)                 # n_pf: çapa adayı başına PF çağrısı (referans PF dahil); ön süzgeç PF'siz eler
        # her aday bir sample_dispatch çağrısıdır ve n_pf'si 1 referans PF içerir; kabul oranı rastgele dağılım PF'leri üzerinden
        accept[k] = dict(candidates=len(cands), pf_calls=int(npf), reference_pf_calls=len(cands), dispatch_pf_calls=int(npf) - len(cands),
                         pf_acceptance_rate=round(len(cands) / (npf - len(cands)), 4), accepted_per_pf_call_incl_reference=round(len(cands) / npf, 4),
                         note='ön süzgeç (doğrusal slack kestirimi) PF çağırmadan eler; bu elemeler sayılmaz',
                         anchors_with_full_neighbours=sum(1 for a in anchors if sum(q['op_id'].startswith(a['op_id'] + '_') for q in pts) == 5))
    print('kalan çapa', len(todo), flush=True)
    with Pool(NPROC) as pool, open(rows_path, 'a', encoding='utf-8') as f:
        for r in pool.imap_unordered(job, todo):
            f.write(json.dumps(r) + '\n'); f.flush()
    rows = [json.loads(l) for l in open(rows_path, encoding='utf-8')]
    assert len(rows) == 120 and len({r['op_id'] for r in rows}) == 120
    out = dict(note='A1 eki; yalnız PF, TDS yok. Örnek: her grubun _d0 çapası (120). Eski Q politikasıyla taban ölçüm: yük basamağı 58/88 (ort. 57), N-1 16/19 (ort. 15,9).',
               script_sha=hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()).hexdigest(),
               gen_core_sha=hashlib.sha256(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_core.py'), 'rb').read()).hexdigest(),
               pf_acceptance=accept,
               applicability=dict(main=summ([r for r in rows if r['run'] == 'main']), ext=summ([r for r in rows if r['run'] == 'ext']), combined=summ(rows)))
    json.dump(out, open(os.path.join(OUT, 'a1_addendum.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(json.dumps(out, ensure_ascii=False)[:2000])
