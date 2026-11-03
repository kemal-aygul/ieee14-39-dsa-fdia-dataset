# Üretim kodu sınaması (Tanımlar v1.1 §13): yüksek yüklü 1 çapa (α ≈ 1,19, slack ≈ 1,05 pu).
# Kapsam: işletme noktası + komşular, arızasız benzetim, 5 κ CCT, ölçüm/SSE, C1/C2/C2o, T1–T5, T7 (pilot biçimi),
# T8, T10–T13, T15 (yalnız yordam), T16. Çıktı: runs/codetest_v1/ (var olmamalı).
import os, sys, json, time, hashlib, numpy as np
from multiprocessing import Pool
from scipy.stats import kstest, chi2
import gen_core as g

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, '..', 'runs', 'codetest_v1')
SEED = 20261031
TDS_CAP = 150

def ver():
    hs = hashlib.sha256()
    for f in ('gen_core.py', 'code_test.py'): hs.update(open(os.path.join(ROOT, f), 'rb').read())
    return hs.hexdigest()

def child(*key): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=(999,) + key))

def static_stage():
    """TDS'siz kısım: çapa, komşular, ölçümler, SSE, saldırılar. Aynı tohumla bit düzeyinde tekrarlanabilir olmalı (T13)."""
    rng = child(1)
    lj = rng.uniform(1 - g.LJ, 1 + g.LJ, g.NPQ).round(6).tolist()
    anchor, n_pf = g.sample_dispatch(1.19, lj, rng, window=(0.95, g.SLACK_HI))
    assert anchor is not None, 'çapa bulunamadı'
    anchor.update(event_type='none', G=1)
    nbrs = g.neighbours(anchor, child(2), kappa_lines=[k[0] for k in g.KAPPA])
    for p in nbrs: p.setdefault('G', 1)
    pts = [anchor] + nbrs
    # fiziksel değişim büyüklükleri → saldırı büyüklüğü dağılımı (§9)
    h0 = g.h_full(anchor)[:g.M_WLS]
    mags = [float(np.linalg.norm((g.h_full(p)[:g.M_WLS] - h0) / g.SIG[:g.M_WLS])) for p in nbrs if p['G'] == 1]
    recs = []; rng_n = child(3); rng_a = child(4)
    for pi, p in enumerate(pts):
        u = np.array(p['u']); xt = g.pack(np.array(p['th']), np.array(p['V'])); hf = g.h_full(p)
        for ni in range(2):
            zc = g.measure(p, rng_n); sc = g.wls(zc, u)
            fams = [('clean', np.zeros(len(g.KIND)), None)]
            fams.append(('C1', g.attack_offset(rng_a), None))
            if sc['se_code'] == 'ok':
                a, lk, tb = g.attack_stealthy(sc['x_hat'], u, float(rng_a.choice(mags)), rng_a); fams.append(('C2', a, (lk, tb)))
            a, lk, tb = g.attack_stealthy(xt, u, float(rng_a.choice(mags)), rng_a); fams.append(('C2o', a, (lk, tb)))
            for fam, a, extra in fams:
                z = zc + a; s = sc if fam == 'clean' else g.wls(z, u)
                rec = dict(point=pi, noise_id=ni, attack_family=fam, c_A=int(fam != 'clean'), G=p['G'], z=z, a=a, h_true=hf,
                           se_code=s['se_code'], mask_true=(np.abs(a) > 0), mask_access=g.ATTACKABLE.copy())
                if s['se_code'] == 'ok':
                    rec.update(x_hat=s['x_hat'], J=s['J'], r_N=s['r_N'], iters=s['iters'],
                               stealth_pass=bool(s['J'] < g.J_CRIT and np.max(np.abs(s['r_N'])) < g.RN_CRIT))
                if extra: rec.update(zi_leak=extra[0], target_buses=extra[1])
                recs.append(rec)
    return dict(points=pts, mags=mags, records=recs, n_pf_dispatch=n_pf)

def same_static(A, B):
    if json.dumps(A['points'], sort_keys=True, default=str) != json.dumps(B['points'], sort_keys=True, default=str): return False
    for ra, rb in zip(A['records'], B['records']):
        for k in ('z', 'a', 'x_hat'):
            if (k in ra) != (k in rb) or (k in ra and not np.array_equal(ra[k], rb[k])): return False
    return len(A['records']) == len(B['records'])

def flat_job(p): return g.flat_run(p)
def cct_job(args): pt, kap = args; return g.cct_search(pt, kap)
def check_job(args):
    """T15: tek bir denetim denemesi; başarısızsa bir kez yeni süreyle değiştirilir."""
    pt, kap, tcl, alt, expect = args; out = []
    for t in ([tcl] + ([alt] if alt is not None else [])):
        r = g.probe(pt, kap, t); out.append(r)
        if r['res'] != 'fail': break
    return dict(kappa=f'{kap[0]}@{kap[1]}', expect=expect, probes=out)

if __name__ == '__main__':
    if os.path.exists(OUT) and os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    os.makedirs(OUT, exist_ok=True)
    T0 = time.time(); rep = dict(generator_version=ver(), case_sha=g.CASE_SHA, seed=SEED, q_limit_source=g.Q_LIMIT_SOURCE, tests={})
    tests = rep['tests']; n_tds = 0
    def log(*a): print(*a, flush=True)

    # T8: bölme ataması
    groups = g.split_assignment(SEED)
    json.dump(groups, open(os.path.join(OUT, 'split_assignment.json'), 'w'), indent=1)
    cnt = {s: sum(x['split'] == s for x in groups) for s in ('train', 'val', 'cal', 'test')}
    band_ok = all(sorted(x['split'] for x in groups if x['band'] == b) == sorted(['train'] * 12 + ['val'] * 3 + ['cal'] * 2 + ['test'] * 3) for b in range(3))
    tests['T8'] = dict(pass_=cnt == dict(train=36, val=9, cal=6, test=9) and band_ok and len({x['group_id'] for x in groups}) == 60, counts=cnt,
                       sha=hashlib.sha256(open(os.path.join(OUT, 'split_assignment.json'), 'rb').read()).hexdigest())
    log('T8', tests['T8'])

    # Statik kısım (iki kez: T13)
    S = static_stage(); S2 = static_stage()
    pts = S['points']; anchor = pts[0]
    log('anchor alpha', anchor['alpha'], 'pv', anchor['pv'], 'slack', round(anchor['slack_p'], 3), 'pv2pq', anchor['pv2pq'])
    log('neighbours', [(p['event_type'], p.get('event_mw'), p.get('event_branch')) for p in pts[1:]])
    tests['T1'] = dict(pass_=all(p['h_mismatch'] < 1e-5 for p in pts), max=max(p['h_mismatch'] for p in pts))
    noiseless = [g.wls(g.h_full(p), np.array(p['u'])) for p in pts]
    err = [float(np.max(np.abs(s['x_hat'] - g.pack(np.array(p['th']), np.array(p['V']))))) for s, p in zip(noiseless, pts)]
    tests['T2'] = dict(pass_=max(err) < 1e-6, max_err=max(err))
    rngk = child(5); Js = []
    for _ in range(200):
        s = g.wls(g.measure(anchor, rngk), np.array(anchor['u']))
        if s['se_code'] == 'ok': Js.append(s['J'])
    ks = kstest(Js, chi2(g.M_WLS - g.N_ST).cdf)
    tests['T3'] = dict(pass_=bool(ks.pvalue > 0.01), p=float(ks.pvalue), n=len(Js), mean_J=float(np.mean(Js)), dof=g.M_WLS - g.N_ST)
    att = [r for r in S['records'] if r['c_A']]
    supp_ok = all(np.all(r['mask_access'][r['mask_true']]) for r in att) and all(np.all(r['a'][g.ZI] == 0) for r in att)
    tests['T4'] = dict(pass_=bool(supp_ok), max_zi_leak_sigma=max(r.get('zi_leak', 0) for r in att))
    sp = {}
    for fam in ('C1', 'C2', 'C2o'):
        rr = [r for r in att if r['attack_family'] == fam and 'stealth_pass' in r]; sp[fam] = (sum(r['stealth_pass'] for r in rr), len(rr))
    clean = [r for r in S['records'] if not r['c_A'] and 'stealth_pass' in r]
    tests['T5'] = dict(report=True, stealth_pass={k: f'{a}/{b}' for k, (a, b) in sp.items()}, clean_pass=f"{sum(r['stealth_pass'] for r in clean)}/{len(clean)}")
    tests['T7'] = dict(pass_=all(g.ROLES[f] == 'Ö' for f in g.FEATURES) and not any(f in g.FEATURES for f in ('x_true', 'h_true', 'z_clean', 'a', 'alpha', 'dispatch')),
                       features=g.FEATURES)
    tests['SE'] = dict(nonconv=sum(r['se_code'] != 'ok' for r in S['records']), records=len(S['records']))
    sub = [r for r in S['records'] if r['se_code'] == 'ok'][:20]; rng16 = child(6); d16 = []
    for r in sub:
        p = pts[r['point']]; u = np.array(p['u'])
        for _ in range(2):
            x0 = np.r_[rng16.uniform(-0.1, 0.1, g.NB - 1), rng16.uniform(0.95, 1.05, g.NB)]
            s = g.wls(r['z'], u, x0=x0)
            d16.append(float(np.max(np.abs(s['x_hat'] - r['x_hat']))) if s['se_code'] == 'ok' else float('inf'))
    tests['T16'] = dict(pass_=max(d16) < 1e-4, max_diff=max(d16), n=len(d16))
    tests['T13_static'] = dict(pass_=same_static(S, S2))
    log('static tests', {k: v.get('pass_', v) for k, v in tests.items()}, round(time.time() - T0, 1), 's')

    # Arızasız benzetim (T11): bütün noktalar
    with Pool(6) as pool: fl = pool.map(flat_job, pts)
    n_tds += sum(1 for f in fl if 'flat_exit' in f)
    for p, f in zip(pts, fl): p.update(f)
    tests['T11'] = dict(pass_=all(f['flat_ok'] for f in fl), detail=[(p['event_type'], f['flat_reason'], f.get('flat_dev_delta'), f['limiter_changes']) for p, f in zip(pts, fl)])
    log('T11', tests['T11'])
    if not anchor['flat_ok']: json.dump(rep, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str); sys.exit('çapa arızasız benzetimi geçemedi')

    # CCT: çapa × 5 κ
    with Pool(5) as pool: C = pool.map(cct_job, [(anchor, k) for k in g.KAPPA])
    n_tds += sum(c['n_tds'] for c in C)
    for c in C: log('CCT', c['kappa'], c['cct_status'], c['cct_lo'], c['cct_hi'], 'had_fail', c['had_fail'], 'n', c['n_tds'])
    t10 = []
    for c in C:
        st = {p['tc'] for p in c['cct_probes'] if p['res'] == 'stable'}; un = {p['tc'] for p in c['cct_probes'] if p['res'] == 'unstable'}
        t10.append((c['cct_lo'] is None or round(c['cct_lo'], 6) in st) and (c['cct_hi'] is None or round(c['cct_hi'], 6) in un))
    tests['T10'] = dict(pass_=all(t10))
    tests['T12'] = dict(pass_=all(c['cct_lo'] < c['cct_hi'] and c['cct_hi'] - c['cct_lo'] <= g.TOL + 1e-9 for c in C if c['cct_status'] == 'ok'))
    labels = {}
    for th in g.THETA_GRID:
        ys = [g.kappa_label(c, th) for c in C]; labels[th] = dict(y_kappa=ys, y_sys=g.system_label(ys), M=[g.margin(c, th) for c in C])
    rep['labels'] = labels
    log('labels', {th: (v['y_kappa'], v['y_sys']) for th, v in labels.items()})

    # T15 (yalnız yordam): ok aramalarında 4 bağımsız denetim
    rng15 = child(7); jobs = []
    for kap, c in zip(g.KAPPA, C):
        if c['cct_status'] != 'ok': continue
        lo, hi = c['cct_lo'], c['cct_hi']; r2 = rng15.uniform(hi, g.HI, 4)
        jobs += [(anchor, kap, lo - 0.010, None, 'stable'), (anchor, kap, min(hi + 0.010, g.HI), r2[0], 'unstable'),
                 (anchor, kap, r2[1], r2[2], 'unstable'), (anchor, kap, r2[3], float(rng15.uniform(hi, g.HI)), 'unstable')]
    if n_tds + len(jobs) * 2 > TDS_CAP: jobs = jobs[:max(0, (TDS_CAP - n_tds) // 2)]
    with Pool(6) as pool: K = pool.map(check_job, jobs)
    n_tds += sum(len(k['probes']) for k in K)
    incons = [k for k in K if k['probes'][-1]['res'] not in ('fail', k['expect'])]
    fails = [k for k in K if k['probes'][-1]['res'] == 'fail']
    tests['T15'] = dict(procedure_only=True, checks=len(K), inconsistencies=len(incons), unresolved_fail=len(fails),
                        detail=[(k['kappa'], k['expect'], [(p['tc'], p['res']) for p in k['probes']]) for k in K])
    log('T15', {k: v for k, v in tests['T15'].items() if k != 'detail'})

    # T13 TDS kısmı: ilk ok κ aramasını tekrarla
    i13 = next((i for i, c in enumerate(C) if c['cct_status'] == 'ok'), 0)
    if n_tds + C[i13]['n_tds'] <= TDS_CAP:
        c2 = g.cct_search(anchor, g.KAPPA[i13]); n_tds += c2['n_tds']
        tests['T13_tds'] = dict(pass_=json.dumps(c2['cct_probes']) == json.dumps(C[i13]['cct_probes']), kappa=C[i13]['kappa'])
    else: tests['T13_tds'] = dict(skipped='TDS bütçesi')

    rep.update(n_tds=n_tds, wall_s=round(time.time() - T0, 1), points=pts, cct=C, mags=S['mags'], n_pf_dispatch=S['n_pf_dispatch'])
    json.dump(rep, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=lambda o: o.tolist() if isinstance(o, np.ndarray) else str(o))
    np.savez_compressed(os.path.join(OUT, 'records.npz'), **{k: np.array([r.get(k, np.nan) if k not in ('z', 'a', 'h_true') else r[k] for r in S['records']], dtype=object)
                                                             for k in ('point', 'noise_id', 'attack_family', 'c_A', 'G', 'z', 'a', 'h_true', 'J', 'se_code', 'stealth_pass')})
    log('SUMMARY', {k: (v.get('pass_') if 'pass_' in v else 'report') for k, v in tests.items()}, 'TDS', n_tds, 'wall', rep['wall_s'])
