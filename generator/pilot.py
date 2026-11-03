# Pilot sürücüsü (Tanımlar v1.1 §11–§13): 6 eğitim grubu (her α bandından 2) × 5 dağılım = 30 çapa.
# Aşamalar: S1 dağılım adayları (PF) → S2 aday arızasız benzetimi → S3 komşular + arızasız benzetim →
# S4 CCT (G = 1 noktalar × 5 κ) → S5 θ seçimi + iyileştirme → S6 ölçüm/SSE/C1/C2/C2o → S7 testler ve geçme ölçütleri.
# Kaldığı yerden sürer: aşama çıktıları runs/pilot_v1/ altında; aynı kod sürümü değilse durur.
#   python pilot.py          çalıştır / sürdür
#   python pilot.py --dry    yalnız S1 (TDS yok)
import os, sys, json, time, hashlib, numpy as np
from multiprocessing import Pool
from scipy.stats import kstest, chi2
import gen_core as g

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'pilot_v1'))
SEED = 20261031
N_DISPATCH, N_SPARE = 5, 3
TDS_BUDGET = 9000
STOP_AFTER, STOP_FAIL, STOP_FLAT = 100, 0.15, 0.70
NPROC = 6

def ver():
    hs = hashlib.sha256()
    for f in ('gen_core.py', 'pilot.py'): hs.update(open(os.path.join(ROOT, f), 'rb').read())
    return hs.hexdigest()
def rng_of(*key): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=key))
def P(name): return os.path.join(OUT, name)
def jdump(obj, name): json.dump(obj, open(P(name), 'w', encoding='utf-8'), indent=1, default=lambda o: o.tolist() if isinstance(o, np.ndarray) else str(o))
def jload(name): return json.load(open(P(name), encoding='utf-8'))
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

def flat_job(p): return g.flat_run(p)
def cct_job(args): key, pt, kap = args; c = g.cct_search(pt, kap); c['key'] = key; return c
def refine_job(args): key, pt, kap, c = args; c = g.refine(pt, kap, c); c['key'] = key; return c
def check_job(args):
    key, pt, kap, tcl, alt, expect = args; out = []
    for t in ([tcl] + ([alt] if alt is not None else [])):
        r = g.probe(pt, kap, t); out.append(r)
        if r['res'] != 'fail': break
    return dict(key=key, expect=expect, probes=out)

def measure_point(p, rng_n, rng_a, mags):
    """2 gürültü örneği × (temiz, C1, C2, C2o)."""
    u = np.array(p['u']); xt = g.pack(np.array(p['th']), np.array(p['V'])); recs = []
    for ni in range(2):
        zc = g.measure(p, rng_n); sc = g.wls(zc, u)
        fams = [('clean', np.zeros(len(g.KIND)), None), ('C1', g.attack_offset(rng_a), None)]
        if sc['se_code'] == 'ok':
            a, lk, tb = g.attack_stealthy(sc['x_hat'], u, float(rng_a.choice(mags)), rng_a); fams.append(('C2', a, (lk, tb)))
        a, lk, tb = g.attack_stealthy(xt, u, float(rng_a.choice(mags)), rng_a); fams.append(('C2o', a, (lk, tb)))
        for fam, a, extra in fams:
            z = zc + a; s = sc if fam == 'clean' else g.wls(z, u)
            rec = dict(op_id=p['op_id'], noise_id=ni, attack_family=fam, c_A=int(fam != 'clean'), z=z, a=a, se_code=s['se_code'],
                       mask_true=np.abs(a) > 0)
            if s['se_code'] == 'ok':
                rec.update(x_hat=s['x_hat'], J=s['J'], r_N=s['r_N'], iters=s['iters'],
                           stealth_pass=bool(s['J'] < g.J_CRIT and np.max(np.abs(s['r_N'])) < g.RN_CRIT))
            if extra: rec.update(zi_leak=extra[0])
            recs.append(rec)
    return recs

def stage1():
    groups = g.split_assignment(SEED); jdump(groups, 'split_assignment.json')
    rs = rng_of(2); pilot = []
    for b in range(3):
        tr = [x['group_id'] for x in groups if x['band'] == b and x['split'] == 'train']
        pilot += sorted(int(i) for i in rs.choice(tr, 2, replace=False))
    cands = []
    for gid in pilot:
        G = groups[gid]; rng = rng_of(1, gid, 1)
        for k in range(N_DISPATCH + N_SPARE):
            pt, n_pf = g.sample_dispatch(G['alpha'], G['lj'], rng)
            if pt is None: log('dağılım bulunamadı', gid, k); continue
            pt.update(op_id=f'g{gid}_d{k}', group_id=gid, band=G['band'], split=G['split'], dispatch_id=k, event_type='none', G=1, n_pf=n_pf)
            cands.append(pt)
    log('S1', 'pilot grupları', pilot, 'aday', len(cands))
    return dict(pilot_groups=pilot, candidates=cands)

if __name__ == '__main__':
    dry = '--dry' in sys.argv
    os.makedirs(OUT, exist_ok=True)
    V = ver(); man = dict(generator_version=V, case_sha=g.CASE_SHA, seed=SEED, q_limit_source=g.Q_LIMIT_SOURCE)
    if os.path.exists(P('manifest.json')):
        if jload('manifest.json')['generator_version'] != V: sys.exit('çıktı klasörü başka bir kod sürümüne ait; durduruldu')
    elif os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    else: jdump(man, 'manifest.json')
    T0 = time.time(); n_tds = 0

    # S1
    if not os.path.exists(P('s1.json')): jdump(stage1(), 's1.json')
    S1 = jload('s1.json')
    if dry: log('kuru çalıştırma bitti'); sys.exit(0)

    # S2: aday arızasız benzetimi; grup başına ilk 5 geçen aday çapa olur
    if not os.path.exists(P('s2.json')):
        with Pool(NPROC) as pool: fl = pool.map(flat_job, S1['candidates'])
        for p, f in zip(S1['candidates'], fl): p.update(f)
        anchors = []
        for gid in S1['pilot_groups']:
            ok = [p for p in S1['candidates'] if p['group_id'] == gid and p['flat_ok']]
            anchors += ok[:N_DISPATCH]
            if len(ok) < N_DISPATCH: log('UYARI: grup', gid, 'yalnız', len(ok), 'geçerli çapa')
        jdump(dict(candidates=S1['candidates'], anchors=[a['op_id'] for a in anchors]), 's2.json')
    S2 = jload('s2.json'); cands = {p['op_id']: p for p in S2['candidates']}
    anchors = [cands[i] for i in S2['anchors']]; n_tds += sum('flat_exit' in p for p in S2['candidates'])
    log('S2', 'çapa', len(anchors), 'aday arızasız geçme', sum(p['flat_ok'] for p in S2['candidates']), '/', len(S2['candidates']))

    # S3: komşular + arızasız benzetim
    if not os.path.exists(P('s3.json')):
        nbrs = []
        for a in anchors:
            for j, q in enumerate(g.neighbours(a, rng_of(1, a['group_id'], 10 + a['dispatch_id']), kappa_lines=[k[0] for k in g.KAPPA])):
                q.update(op_id=f"{a['op_id']}_{q['event_type']}{j}", parent_id=a['op_id'], group_id=a['group_id'], band=a['band'],
                         split=a['split'], dispatch_id=a['dispatch_id']); q.setdefault('G', 1); nbrs.append(q)
        with Pool(NPROC) as pool: fl = pool.map(flat_job, nbrs)
        for q, f in zip(nbrs, fl): q.update(f)
        jdump(nbrs, 's3.json')
    nbrs = jload('s3.json'); n_tds += sum('flat_exit' in q for q in nbrs)
    allflat = S2['candidates'] + nbrs; flat_rate = np.mean([p['flat_ok'] for p in allflat])
    log('S3', 'komşu', len(nbrs), 'arızasız geçme (tüm noktalar)', f"{sum(p['flat_ok'] for p in allflat)}/{len(allflat)}", 'TDS', n_tds)
    if flat_rate < STOP_FLAT: jdump(dict(stopped='flat_rate', flat_rate=flat_rate), 'stop.json'); sys.exit(f'DURDU: arızasız geçme oranı {flat_rate:.2f}')
    g1 = anchors + [q for q in nbrs if q['G'] == 1 and q['flat_ok']]

    # S4: CCT, kaldığı yerden sürer
    jobs = [(f"{p['op_id']}|{i}", p, k) for p in g1 for i, k in enumerate(g.KAPPA)]
    done = {}
    if os.path.exists(P('s4_cct.jsonl')):
        for line in open(P('s4_cct.jsonl'), encoding='utf-8'): c = json.loads(line); done[c['key']] = c
    todo = [j for j in jobs if j[0] not in done]
    log('S4', 'arama', len(jobs), 'yapılmış', len(done), 'kalan', len(todo))
    def crit_fail(c):
        if c['cct_status'] == 'fail_none': return True
        if c['cct_status'] != 'fail_partial': return False
        lo = c['cct_lo'] if c['cct_lo'] is not None else g.LO; hi = c['cct_hi'] if c['cct_hi'] is not None else g.HI
        return lo < 0.250 and hi > 0.200
    n_tds_cct = sum(c['n_tds'] for c in done.values())
    if todo:
        with Pool(NPROC) as pool, open(P('s4_cct.jsonl'), 'a', encoding='utf-8') as fo:
            for c in pool.imap_unordered(cct_job, todo):
                done[c['key']] = c; n_tds_cct += c['n_tds']
                fo.write(json.dumps(c) + '\n'); fo.flush()
                nd = len(done)
                if nd % 25 == 0: log('S4', nd, '/', len(jobs), 'TDS', n_tds + n_tds_cct, 'kritik hata', sum(crit_fail(x) for x in done.values()))
                if nd == STOP_AFTER and sum(crit_fail(x) for x in done.values()) / nd > STOP_FAIL:
                    pool.terminate(); jdump(dict(stopped='solver_fail', n=nd), 'stop.json'); sys.exit('DURDU: çözücü kaynaklı belirsizlik > %15')
                if n_tds + n_tds_cct > TDS_BUDGET:
                    pool.terminate(); jdump(dict(stopped='budget', n_tds=n_tds + n_tds_cct), 'stop.json'); sys.exit('DURDU: TDS bütçesi aşıldı')
    n_tds += n_tds_cct
    C = {p['op_id']: [done[f"{p['op_id']}|{i}"] for i in range(len(g.KAPPA))] for p in g1}
    log('S4 bitti', 'TDS', n_tds)

    # S5: θ seçimi (yalnız pilot = eğitim verisi) ve iyileştirme geçişi
    def sys_labels(th, CC): return {k: g.system_label([g.kappa_label(c, th) for c in v]) for k, v in CC.items()}
    grid = {}
    for th in g.THETA_GRID:
        ys = [y for y in sys_labels(th, C).values() if y is not None]
        grid[th] = dict(n_det=len(ys), unsafe_share=float(np.mean([y == 0 for y in ys])) if ys else float('nan'))
        grid[th]['minority'] = min(grid[th]['unsafe_share'], 1 - grid[th]['unsafe_share'])
    best = max(g.THETA_GRID, key=lambda th: (-abs(grid[th]['minority'] - 0.5), th))
    theta = best if grid[best]['minority'] >= 0.15 else None
    log('S5', 'ızgara', {th: (v['n_det'], round(v['unsafe_share'], 3)) for th, v in grid.items()}, 'θ', theta)
    rep = dict(man, theta=theta, theta_grid=grid, pilot_groups=S1['pilot_groups'])
    if theta is not None:
        if not os.path.exists(P('s5_refine.json')):
            rj = [(f"{op}|{i}", next(p for p in g1 if p['op_id'] == op), g.KAPPA[i], c) for op, cs in C.items() for i, c in enumerate(cs)
                  if g.kappa_label(c, theta) is None and c['cct_lo'] is not None and c['cct_hi'] is not None]
            with Pool(NPROC) as pool: R = pool.map(refine_job, rj) if rj else []
            jdump(R, 's5_refine.json')
        R = jload('s5_refine.json'); n_tds += sum(r['refine_tds'] for r in R)
        for r in R: op, i = r['key'].split('|'); C[op][int(i)] = r
        log('S5', 'iyileştirilen arama', len(R))

    # S6: ölçüm, SSE, saldırılar (TDS yok)
    pts_all = anchors + [q for q in nbrs if q['flat_ok']]
    byop = {p['op_id']: p for p in pts_all}
    mags = [float(np.linalg.norm((g.h_full(q)[:g.M_WLS] - g.h_full(byop[q['parent_id']])[:g.M_WLS]) / g.SIG[:g.M_WLS]))
            for q in pts_all if q.get('parent_id') and q['G'] == 1]
    def sid(op): return int(hashlib.sha256(op.encode()).hexdigest()[:8], 16)      # süreçten bağımsız kararlı kimlik
    def meas_stage(p): return measure_point(p, rng_of(3, sid(p['op_id'])), rng_of(4, sid(p['op_id'])), mags)
    recs = []
    for p in pts_all: recs += meas_stage(p)
    log('S6', 'kayıt', len(recs), 'SSE yakınsamama', sum(r['se_code'] != 'ok' for r in recs))

    # S7: testler
    T = {}
    T['T1'] = dict(pass_=all(p['h_mismatch'] < 1e-5 for p in pts_all), max=max(p['h_mismatch'] for p in pts_all))
    err = []
    for p in pts_all[::5]:
        s = g.wls(g.h_full(p), np.array(p['u'])); err.append(float(np.max(np.abs(s['x_hat'] - g.pack(np.array(p['th']), np.array(p['V']))))))
    T['T2'] = dict(pass_=max(err) < 1e-6, max_err=max(err), n=len(err))
    Js = [r['J'] for r in recs if r['attack_family'] == 'clean' and r['se_code'] == 'ok']
    ks = kstest(Js, chi2(g.M_WLS - g.N_ST).cdf); T['T3'] = dict(pass_=bool(ks.pvalue > 0.01), p=float(ks.pvalue), n=len(Js), mean_J=float(np.mean(Js)))
    att = [r for r in recs if r['c_A']]
    T['T4'] = dict(pass_=all(np.all(g.ATTACKABLE[r['mask_true']]) and np.all(r['a'][g.ZI] == 0) for r in att), max_zi_leak=max(r.get('zi_leak', 0) for r in att))
    T['T5'] = dict(report={f: f"{sum(r.get('stealth_pass', False) for r in recs if r['attack_family'] == f)}/{sum(r['attack_family'] == f for r in recs)}"
                           for f in ('clean', 'C1', 'C2', 'C2o')})
    T['T6'] = 'pilotta uygulanamaz'; T['T9'] = 'pilotta uygulanamaz'
    T['T7'] = dict(pass_=all(g.ROLES[f] == 'Ö' for f in g.FEATURES))
    T['T8'] = dict(pass_=len({p['split'] for p in pts_all}) == 1 and pts_all[0]['split'] == 'train')
    allC = [c for cs in C.values() for c in cs]
    def t10(c):
        st = {p['tc'] for p in c['cct_probes'] if p['res'] == 'stable'}; un = {p['tc'] for p in c['cct_probes'] if p['res'] == 'unstable'}
        return (c['cct_lo'] is None or round(c['cct_lo'], 6) in st) and (c['cct_hi'] is None or round(c['cct_hi'], 6) in un)
    T['T10'] = dict(pass_=all(t10(c) for c in allC))
    T['T11'] = dict(pass_=all(p['flat_ok'] for p in g1), flat_rate=float(flat_rate),
                    reasons={r: sum(p['flat_reason'] == r for p in allflat) for r in {p['flat_reason'] for p in allflat}})
    T['T12'] = dict(pass_=all(c['cct_lo'] < c['cct_hi'] and c['cct_hi'] - c['cct_lo'] <= g.TOL + 1e-9 for c in allC if c['cct_status'] == 'ok'))
    st = {}
    for c in allC: st[c['cct_status']] = st.get(c['cct_status'], 0) + 1
    # T13: 5 rastgele çapada statik yeniden üretim + 1 κ araması
    r13 = rng_of(5); pick = [anchors[i] for i in r13.choice(len(anchors), 5, replace=False)]
    same = True
    for a in pick:
        b = g.pf_point(dict(alpha=a['alpha'], lj=a['lj'], pv=a['pv'])); same &= np.allclose(b['V'], a['V'], rtol=0, atol=0) and np.allclose(b['th'], a['th'], rtol=0, atol=0)
        r1 = [r for r in recs if r['op_id'] == a['op_id']]; r2 = meas_stage(a)
        same &= all(np.array_equal(x['z'], y['z']) and np.array_equal(x['a'], y['a']) for x, y in zip(r1, r2))
    okc = [(op, i) for op, cs in C.items() for i, c in enumerate(cs) if c['cct_status'] == 'ok' and not c.get('refined')]
    op, i = okc[int(r13.integers(len(okc)))]; c2 = g.cct_search(next(p for p in g1 if p['op_id'] == op), g.KAPPA[i]); n_tds += c2['n_tds']
    T['T13'] = dict(pass_=bool(same) and json.dumps(c2['cct_probes']) == json.dumps(C[op][i]['cct_probes']), static_same=bool(same))
    # T14 rapor
    if theta is not None:
        ysys = sys_labels(theta, C)
        T['T14'] = dict(report=dict(status=st, unsafe_share_kappa=[float(np.mean([g.kappa_label(cs[i], theta) == 0 for cs in C.values()])) for i in range(len(g.KAPPA))],
                                    undetermined_sys=sum(y is None for y in ysys.values()), n_sys=len(ysys),
                                    by_band={b: float(np.mean([ysys[p['op_id']] == 0 for p in g1 if p['band'] == b and ysys[p['op_id']] is not None])) for b in range(3)}))
    # T15: 20 rastgele ok arama + bütün unstable_then_fail aramaları
    r15 = rng_of(6); utf = [(op, i) for op, cs in C.items() for i, c in enumerate(cs) if any(q.get('unstable_then_fail') for q in c['cct_probes'])]
    sel = [okc[k] for k in r15.choice(len(okc), min(20, len(okc)), replace=False)] + utf
    cj = []
    for op, i in sel:
        c = C[op][i]; p = next(q for q in g1 if q['op_id'] == op); kap = g.KAPPA[i]
        if c['cct_lo'] is None or c['cct_hi'] is None: continue
        lo, hi = c['cct_lo'], c['cct_hi']; rr = r15.uniform(hi, g.HI, 5)
        cj += [(f'{op}|{i}', p, kap, lo - 0.010, None, 'stable'), (f'{op}|{i}', p, kap, min(hi + 0.010, g.HI), rr[0], 'unstable'),
               (f'{op}|{i}', p, kap, rr[1], rr[2], 'unstable'), (f'{op}|{i}', p, kap, rr[3], rr[4], 'unstable')]
    with Pool(NPROC) as pool: K = pool.map(check_job, cj)
    n_tds += sum(len(k['probes']) for k in K)
    incons = [k for k in K if k['probes'][-1]['res'] not in ('fail', k['expect'])]
    complete = {}
    for k in K: complete.setdefault(k['key'], []).append(k['probes'][-1]['res'] != 'fail')
    n_complete = sum(all(v) for v in complete.values())
    T['T15'] = dict(pass_=len(incons) == 0 and n_complete >= 15, inconsistencies=len(incons), complete_searches=n_complete,
                    unresolved_fail=sum(k['probes'][-1]['res'] == 'fail' for k in K), incons_detail=incons)
    # T16: 200 kayıt × 2 bozulmuş başlangıç
    r16 = rng_of(7); okr = [r for r in recs if r['se_code'] == 'ok']; d16 = []
    for k in r16.choice(len(okr), min(200, len(okr)), replace=False):
        r = okr[k]; p = byop[r['op_id']]
        for _ in range(2):
            s = g.wls(r['z'], np.array(p['u']), x0=np.r_[r16.uniform(-0.1, 0.1, g.NB - 1), r16.uniform(0.95, 1.05, g.NB)])
            d16.append(float(np.max(np.abs(s['x_hat'] - r['x_hat']))) if s['se_code'] == 'ok' else float('inf'))
    T['T16'] = dict(pass_=max(d16) < 1e-4, max_diff=max(d16), nonconv=sum(np.isinf(d16)), n=len(d16))

    # Geçme ölçütleri (§12.1)
    lim_rate = float(np.mean([bool(p.get('limiter_changes')) for p in allflat if 'limiter_changes' in p]))
    crit = dict(
        tests=bool(all(v.get('pass_', True) for v in T.values() if isinstance(v, dict))),
        flat_rate=(float(flat_rate), bool(flat_rate >= 0.90)),
        solver_undet=(float(np.mean([crit_fail(c) for c in allC])), bool(np.mean([crit_fail(c) for c in allC]) <= 0.05)),
        sys_undet=(None, False) if theta is None else (T['T14']['report']['undetermined_sys'] / T['T14']['report']['n_sys'], T['T14']['report']['undetermined_sys'] / T['T14']['report']['n_sys'] <= 0.05),
        minority=(None if theta is None else grid[theta]['minority'], theta is not None),
        t15=(len(incons), len(incons) == 0),
        limiter=(lim_rate, bool(lim_rate <= 0.05)))
    spread = {b: dict(pv_sum=[float(np.percentile([sum(p['pv']) for p in anchors if p['band'] == b], q)) for q in (0, 50, 100)],
                      pv_min=np.min([p['pv'] for p in anchors if p['band'] == b], 0).round(3).tolist(),
                      pv_max=np.max([p['pv'] for p in anchors if p['band'] == b], 0).round(3).tolist()) for b in range(3)}
    rep.update(tests=T, criteria=crit, pilot_pass=all(v if isinstance(v, bool) else v[1] for v in crit.values()), n_tds=n_tds,
               wall_s=round(time.time() - T0, 1), n_points=dict(anchors=len(anchors), g1=len(g1), all=len(pts_all)), cct_status=st,
               dispatch_spread=spread, limiter_rate=lim_rate)
    jdump(rep, 'report.json')
    labels = {op: dict(cct=[(c['cct_status'], c['cct_lo'], c['cct_hi']) for c in cs],
                       y_kappa=None if theta is None else [g.kappa_label(c, theta) for c in cs],
                       y_sys=None if theta is None else g.system_label([g.kappa_label(c, theta) for c in cs])) for op, cs in C.items()}
    jdump(labels, 'labels.json')
    np.savez_compressed(P('records.npz'), **{k: np.array([r.get(k) for r in recs], dtype=object)
                                             for k in ('op_id', 'noise_id', 'attack_family', 'c_A', 'z', 'a', 'x_hat', 'J', 'r_N', 'se_code', 'stealth_pass')})
    log('ÖZET', 'pilot_pass', rep['pilot_pass'], 'θ', theta, 'ölçütler', crit, 'TDS', n_tds, 'süre', rep['wall_s'])
