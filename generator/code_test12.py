# Kod sınaması v1.2 (Tanımlar v1.2 §13.2, S1–S7). Çıktı: runs/codetest_v12/ (koşudan önce yok ya da boş). Bütçe ≤ 300 TDS.
# Sıra: TDS'siz sınamalar (T8, S2, S3, S7, S1 statik kısmı, S5); biri geçmezse TDS'ye geçilmeden durur.
# Sonra TDS'li sınamalar (S1 arızasız + κ1 + iyileştirme, S4 gerileme, S6 ham T13/T15). Ham dosyalar ayrıca audit_raw.py ile denetlenir.
#   python code_test12.py
import os, sys, json, time, platform, subprocess, numpy as np
from multiprocessing import Pool
from scipy.stats import kstest, chi2
import gen_core as g

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'codetest_v12'))
PILOT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'pilot_v1'))
SEED, SEED_S4 = 20261031, 20261102
TDS_CAP = 300
NPROC = 6
KAP = g.KAPPA[0]

def P(n): return os.path.join(OUT, n)
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def pload(n): return json.load(open(os.path.join(PILOT, n), encoding='utf-8'))
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def rng_of(*key): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=key))       # pilot / üretim düzeni
def child(*key): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=(999,) + key))  # v1.1 kod sınaması düzeni

# ---------------------------------------------------------------- S2: etiket birim sınaması (TDS yok)
def s2():
    C = lambda lo, hi, st='ok': dict(cct_lo=lo, cct_hi=hi, cct_status=st)
    th = g.THETA
    cases = [('cct_hi = θ → 0', g.kappa_label(C(0.24625, 0.25), th), 0),
             ('cct_lo = θ → 1', g.kappa_label(C(0.25, 0.25375), th), 1),
             ('lo < θ < hi → belirsiz', g.kappa_label(C(0.2475, 0.2525), th), None),
             ('lo = θ − 0,4 µs → 1 (nicemleme)', g.kappa_label(C(0.25 - 4e-7, 0.26), th), 1),
             ('hi = θ + 0,4 µs → 0 (nicemleme)', g.kappa_label(C(0.24, 0.25 + 4e-7), th), 0),
             ('lo = θ − 0,6 µs, hi > θ → belirsiz', g.kappa_label(C(0.25 - 6e-7, 0.26), th), None),
             ('above_range → 1', g.kappa_label(C(0.5, None, 'above_range'), th), 1),
             ('below_range → 0', g.kappa_label(C(None, 0.02, 'below_range'), th), 0),
             ('fail_none → belirsiz', g.kappa_label(C(None, None, 'fail_none'), th), None),
             ('θ_s: hi = 200 ms → 0', g.kappa_label(C(0.19625, 0.2), g.THETA_S), 0),
             ('straddles(lo<θ<hi)', g.straddles(C(0.2475, 0.2525), th), True),
             ('straddles(hi = θ) değil', g.straddles(C(0.2475, 0.25), th), False),
             ('marj işareti: [θ, hi] > 0', g.margin(C(0.25, 0.2525), th)[0] > 0, True),
             ('marj işareti: [lo, θ] < 0', g.margin(C(0.2475, 0.25), th)[0] < 0, True),
             ('iki sınırlı fail_partial → interval', g.margin(C(0.2, 0.3, 'fail_partial'), th)[1], 'interval'),
             ('tek sınırlı → lower', g.margin(C(0.3, None, 'fail_partial'), th)[1], 'lower')]
    rows = [dict(case=n, got=gv, expect=e, ok=gv == e) for n, gv, e in cases]
    return dict(pass_=all(r['ok'] for r in rows), cases=rows)

# ---------------------------------------------------------------- S3: pilot κ1 etiketleri yeni kuralla (TDS yok)
def s3():
    L = pload('labels.json'); ops = sorted(L)
    r200 = {r['key'].split('|')[0]: r for r in pload('s5_refine_200.json') if r['kappa'] == 'Line_1@1'}
    def lab(op, th, src):
        st, lo, hi = L[op]['cct'][0]
        if op in src: lo, hi = src[op]['cct_lo'], src[op]['cct_hi']
        return g.kappa_label(dict(cct_lo=lo, cct_hi=hi), th)
    y250 = [lab(op, g.THETA, {}) for op in ops]; y200 = [lab(op, g.THETA_S, r200) for op in ops]
    mism = sum(a != L[op]['y_kappa'][0] for a, op in zip(y250, ops))
    res = dict(n=len(ops), unsafe_250=y250.count(0), undet_250=y250.count(None), mismatch_250=mism,
               unsafe_200=y200.count(0), undet_200=y200.count(None))
    res['pass_'] = res == dict(res, n=150, unsafe_250=40, undet_250=0, mismatch_250=0, unsafe_200=25, undet_200=0)
    return res

# ---------------------------------------------------------------- S7: kaymada α sınırı, 300 çapa (yalnız güç akışı)
def s7_job(G):
    rng = rng_of(1, G['group_id'], 1); out = []
    for k in range(5):
        pt, _ = g.sample_dispatch(G['alpha'], G['lj'], rng)
        if pt is None: out.append(dict(op=f"g{G['group_id']}_d{k}", anchor=None)); continue
        d = g.drift(pt, rng_of(1, G['group_id'], 10 + k))
        out.append(dict(op=f"g{G['group_id']}_d{k}", anchor=dict(alpha=pt['alpha'], pv=pt['pv']), drift_alpha=None if d is None else d['alpha']))
    return out

def s7(groups):
    with Pool(NPROC) as pool: R = [x for r in pool.map(s7_job, groups) for x in r]
    da = [r['drift_alpha'] for r in R if r.get('drift_alpha') is not None]
    viol = [r for r in R if r.get('drift_alpha') is not None and not (g.ALPHA_MIN <= r['drift_alpha'] <= g.ALPHA_MAX)]
    # pilot düzeniyle karşılaştırma: aynı çapalar, kayma α'sı yalnız eski ihlallerde değişmeli
    pa = {p['op_id']: p for p in pload('s2.json')['candidates']}
    pd = {q['parent_id']: q['alpha'] for q in pload('s3.json') if q['event_type'] == 'drift'}
    byop = {r['op']: r for r in R}; anc_diff, drift_changed = [], []
    for op in pload('s2.json')['anchors']:
        r = byop.get(op)
        if r is None or r['anchor'] is None or r['anchor']['alpha'] != pa[op]['alpha'] or r['anchor']['pv'] != pa[op]['pv']: anc_diff.append(op)
        elif op in pd and r['drift_alpha'] != pd[op]: drift_changed.append(dict(op=op, pilot=pd[op], new=r['drift_alpha']))
    old_viol = sorted(op for op, a in pd.items() if a > g.ALPHA_MAX)
    res = dict(n_anchor=sum(r['anchor'] is not None for r in R), n_drift=len(da), alpha_violations=len(viol),
               drift_alpha_range=[min(da), max(da)], pilot_anchor_diff=anc_diff, drift_changed=drift_changed, pilot_old_violations=old_viol)
    res['pass_'] = (res['n_anchor'] == 300 and not viol and not anc_diff and sorted(d['op'] for d in drift_changed) == old_viol)
    return res

# ---------------------------------------------------------------- S1 statik kısmı (v1.1 kod sınamasının çapası)
def static_stage():
    rng = child(1)
    lj = rng.uniform(1 - g.LJ, 1 + g.LJ, g.NPQ).round(6).tolist()
    anchor, n_pf = g.sample_dispatch(1.19, lj, rng, window=(0.95, g.SLACK_HI))
    assert anchor is not None, 'çapa bulunamadı'
    anchor.update(event_type='none', G=1)
    nbrs = g.neighbours(anchor, child(2), kappa_lines=[k[0] for k in g.KAPPA])
    for p in nbrs: p.setdefault('G', 1)
    pts = [anchor] + nbrs
    h0 = g.h_full(anchor)[:g.M_WLS]
    mags = [float(np.linalg.norm((g.h_full(p)[:g.M_WLS] - h0) / g.SIG[:g.M_WLS])) for p in nbrs if p['G'] == 1]
    recs = []; rng_n = child(3); rng_a = child(4)
    for pi, p in enumerate(pts):
        u = np.array(p['u']); xt = g.pack(np.array(p['th']), np.array(p['V']))
        topo = 'base' if p.get('uline') is None else f"n1:{g.LINE_IDX[p['uline']]}"
        for ni in range(2):
            zc = g.measure(p, rng_n); sc = g.wls(zc, u)
            fams = [('clean', np.zeros(len(g.KIND)), None), ('C1', g.attack_offset(rng_a), None)]
            if sc['se_code'] == 'ok':
                a, lk, tb = g.attack_stealthy(sc['x_hat'], u, float(rng_a.choice(mags)), rng_a); fams.append(('C2', a, (lk, tb)))
            a, lk, tb = g.attack_stealthy(xt, u, float(rng_a.choice(mags)), rng_a); fams.append(('C2o', a, (lk, tb)))
            for fam, a, extra in fams:
                z = zc + a; s = sc if fam == 'clean' else g.wls(z, u)
                rec = dict(point=pi, noise_id=ni, attack_family=fam, c_A=int(fam != 'clean'), z=z, z_clean=zc, a=a, x_true=xt,
                           mask_true=(np.abs(a) > 0), mask_access=g.ATTACKABLE.copy(), se_code=s['se_code'],
                           topology_id=topo, kappa_id=f'{KAP[0]}@{KAP[1]}', sigma=g.SIG, mask_avail=np.ones(len(g.KIND), bool),
                           channel_meta=g.KIND, iters=s.get('iters'))
                if s['se_code'] == 'ok':
                    rec.update(x_hat=s['x_hat'], r=s['r'], J=s['J'], r_N=s['r_N'],
                               stealth_pass=bool(s['J'] < g.J_CRIT and np.max(np.abs(s['r_N'])) < g.RN_CRIT))
                if extra: rec.update(zi_leak=extra[0])
                recs.append(rec)
    return dict(points=pts, mags=mags, records=recs)

def static_hash(S):
    """T13a/T13b için kanonik özet: noktalar (JSON) ve kayıt dizileri (bayt)."""
    import hashlib
    hp = hashlib.sha256(json.dumps(S['points'], sort_keys=True, default=g._jdef).encode()).hexdigest()
    hr = hashlib.sha256()
    for r in S['records']:
        for k in ('z', 'a', 'x_hat'):
            if k in r: hr.update(np.ascontiguousarray(r[k]).tobytes())
    return dict(points=hp, records=hr.hexdigest())

def flat_job(p): return g.flat_run(p)
def cct_job(args): key, pt, kap = args; c = g.cct_search(pt, kap); c['key'] = key; return c

if __name__ == '__main__':
    if os.path.exists(OUT) and os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    os.makedirs(OUT, exist_ok=True)
    T0 = time.time(); schema = g.load_schema()
    man = dict(generator_version=g.code_version(['gen_core.py', 'code_test12.py']), case_sha=g.CASE_SHA, split_sha_expected=g.SPLIT_SHA,
               feature_schema_sha=schema['sha'], seed=SEED, seed_s4=SEED_S4, q_limit_source=g.Q_LIMIT_SOURCE, tds_cap=TDS_CAP,
               python=platform.python_version(), andes=g.andes.__version__, numpy=np.__version__, platform=platform.platform())
    jdump(man, 'manifest.json')
    try:
        fr = subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout
        open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(fr)
    except Exception as e: log('pip freeze alınamadı', e)
    T = {}; n_tds = 0

    # ---- TDS'siz sınamalar
    groups = g.split_assignment(SEED)
    json.dump(groups, open(P('split_assignment.json'), 'w', encoding='utf-8'), indent=1)
    sha = g.file_sha(P('split_assignment.json'))
    T['T8'] = dict(pass_=sha == g.SPLIT_SHA, sha=sha)
    T['S2'] = s2(); T['S3'] = s3()
    log('T8', T['T8']['pass_'], 'S2', T['S2']['pass_'], 'S3', {k: v for k, v in T['S3'].items()})
    T['S7'] = s7(groups); log('S7', T['S7'])
    S = static_stage(); S2 = static_stage(); pts = S['points']; anchor = pts[0]
    log('çapa α', anchor['alpha'], 'slack', round(anchor['slack_p'], 3), 'komşular', [(p['event_type'], p.get('event_mw'), p.get('event_branch')) for p in pts[1:]])
    T['T1'] = dict(pass_=all(p['h_mismatch'] < 1e-5 for p in pts), max=max(p['h_mismatch'] for p in pts))
    err = [float(np.max(np.abs(g.wls(g.h_full(p), np.array(p['u']))['x_hat'] - g.pack(np.array(p['th']), np.array(p['V']))))) for p in pts]
    T['T2'] = dict(pass_=max(err) < 1e-6, max_err=max(err))
    rk = child(5); Js = [s['J'] for s in (g.wls(g.measure(anchor, rk), np.array(anchor['u'])) for _ in range(200)) if s['se_code'] == 'ok']
    ks = kstest(Js, chi2(g.M_WLS - g.N_ST).cdf); T['T3'] = dict(pass_=bool(ks.pvalue > 0.01), p=float(ks.pvalue), n=len(Js))
    att = [r for r in S['records'] if r['c_A']]
    T['T4'] = dict(pass_=bool(all(np.all(r['mask_access'][r['mask_true']]) and np.all(r['a'][g.ZI] == 0) for r in att)))
    T['T5'] = dict(report={f: f"{sum(r.get('stealth_pass', False) for r in S['records'] if r['attack_family'] == f)}/{sum(r['attack_family'] == f for r in S['records'])}"
                           for f in ('clean', 'C1', 'C2', 'C2o')})
    r16 = child(6); d16 = []
    for r in [r for r in S['records'] if r['se_code'] == 'ok'][:20]:
        for _ in range(2):
            s = g.wls(r['z'], np.array(pts[r['point']]['u']), x0=np.r_[r16.uniform(-0.1, 0.1, g.NB - 1), r16.uniform(0.95, 1.05, g.NB)])
            d16.append(float(np.max(np.abs(s['x_hat'] - r['x_hat']))) if s['se_code'] == 'ok' else float('inf'))
    T['T16'] = dict(pass_=max(d16) < 1e-4, max_diff=max(d16))
    h1, h2 = static_hash(S), static_hash(S2)
    g.jsonl_append(P('t13_repro.jsonl'), dict(part='static', run1=h1, run2=h2))
    T['T13_static'] = dict(pass_=h1 == h2)
    # S5: T7 pozitif + negatif + içerik
    cols = g.export_features(S['records'], P('features_codetest.npz'))
    pos = g.t7_check(cols, schema)
    neg_a = g.t7_check(cols + ['alpha'], schema)
    neg_b = g.t7_check(cols, dict(schema, allow=schema['allow'] + ['alpha']))
    cont = g.content_check(S['records'])
    T['S5'] = dict(pass_=pos['pass_'] and not neg_a['pass_'] and not neg_b['pass_'] and cont['pass_'],
                   positive=pos, negative_column=neg_a, negative_schema=neg_b, content=cont, columns=cols)
    static_keys = ('T8', 'S2', 'S3', 'S7', 'T1', 'T2', 'T3', 'T4', 'T16', 'T13_static', 'S5')
    log('TDS\'siz sınamalar', {k: T[k]['pass_'] for k in static_keys}, round(time.time() - T0, 1), 's')
    if not all(T[k]['pass_'] for k in static_keys):
        jdump(dict(manifest=man, tests=T, stopped='static_fail'), 'report.json'); sys.exit('DURDU: TDS\'siz sınama geçmedi')

    # ---- S1: arızasız benzetim + κ1 + iyileştirme
    with Pool(NPROC) as pool: fl = pool.map(flat_job, pts)
    n_tds += sum('flat_exit' in f for f in fl)
    for p, f in zip(pts, fl): p.update(f)
    T['T11'] = dict(pass_=all(f['flat_ok'] for f in fl), detail=[(p['event_type'], f['flat_reason']) for p, f in zip(pts, fl)])
    cpts = [(i, p) for i, p in enumerate(pts) if p['flat_ok'] and not p.get('kappa_incompatible')]
    with Pool(NPROC) as pool: C = pool.map(cct_job, [(f's1_p{i}', p, KAP) for i, p in cpts])
    n_tds += sum(c['n_tds'] for c in C)
    for c in C: c['search_n'] = c['n_tds']                # arama aşaması deneme sayısı (iyileştirmeden önce)
    for (i, p), c in zip(cpts, C):
        if g.straddles(c, g.THETA) or g.straddles(c, g.THETA_S):
            c2 = g.refine_at(p, KAP, c); n_tds += c2['refine_tds']; c.update(c2)
    okc = [k for k, c in enumerate(C) if c['cct_status'] == 'ok']
    forced = None
    if okc:                                               # iyileştirme yolunu zorla çalıştır: aralığın ortasında yapay θ
        c = C[okc[0]]; mid = round((c['cct_lo'] + c['cct_hi']) / 2, 6); p = cpts[okc[0]][1]
        c2 = g.refine_at(p, KAP, c, thetas=(mid,)); n_tds += c2['refine_tds']
        forced = dict(theta=mid, before=(c['cct_lo'], c['cct_hi']), after=(c2['cct_lo'], c2['cct_hi']), refined_at_theta=c2['refined_at_theta'],
                      label=g.kappa_label(c2, mid), margin=g.margin(c2, mid), ok=g.kappa_label(c2, mid) is not None and
                      (g.margin(c2, mid)[0] > 0) == (g.kappa_label(c2, mid) == 1) and c2['refine_tds'] >= 1)
    def t10(c):
        st = {q['tc'] for q in c['cct_probes'] if q['res'] == 'stable'}; un = {q['tc'] for q in c['cct_probes'] if q['res'] == 'unstable'}
        return (c['cct_lo'] is None or round(c['cct_lo'], 6) in st) and (c['cct_hi'] is None or round(c['cct_hi'], 6) in un)
    unst = [q for c in C for q in c['cct_probes'] if q['res'] == 'unstable']
    T['T10'] = dict(pass_=all(t10(c) for c in C))
    T['T12'] = dict(pass_=all(c['cct_lo'] < c['cct_hi'] and c['cct_hi'] - c['cct_lo'] <= g.TOL + 1e-9 for c in C if c['cct_status'] == 'ok'))
    T['S1'] = dict(pass_=T['T11']['pass_'] and T['T10']['pass_'] and T['T12']['pass_'] and len(unst) > 0 and all(q['crit_gen'] is not None for q in unst)
                   and (forced is not None and forced['ok']),
                   searches=[dict(key=c['key'], status=c['cct_status'], lo=c['cct_lo'], hi=c['cct_hi'], had_fail=c['had_fail'], n_tds=c['n_tds'],
                                  refined_at_theta=c.get('refined_at_theta'), y250=g.kappa_label(c, g.THETA), y200=g.kappa_label(c, g.THETA_S),
                                  m250=g.margin(c, g.THETA)) for c in C],
                   crit_gen_unstable={str(b): sum(q['crit_gen'] == b for q in unst) for b in sorted({q['crit_gen'] for q in unst}, key=str)},
                   forced_refine=forced)
    log('S1', T['S1']['pass_'], 'TDS', n_tds, [(s['key'], s['status'], s['lo'], s['hi'], s['y250']) for s in T['S1']['searches']])
    if n_tds > TDS_CAP: jdump(dict(manifest=man, tests=T, stopped='budget', n_tds=n_tds), 'report.json'); sys.exit('DURDU: bütçe')

    # ---- S4: pilot gerilemesi (10 κ1 araması; noktalar pilot dosyalarından)
    s4 = {}
    for ln in open(os.path.join(PILOT, 's4_cct.jsonl'), encoding='utf-8'):
        c = json.loads(ln)
        if c['kappa'] == 'Line_1@1': s4[c['key'].split('|')[0]] = c
    ppts = {p['op_id']: p for p in pload('s2.json')['candidates']}; ppts.update({q['op_id']: q for q in pload('s3.json')})
    rs = np.random.default_rng(SEED_S4); keys = sorted(s4)
    hf = [k for k in keys if s4[k]['had_fail']]; utf = [k for k in keys if any(q.get('unstable_then_fail') for q in s4[k]['cct_probes'])]
    sel = [hf[int(rs.integers(len(hf)))], utf[int(rs.integers(len(utf)))]]
    rest = [k for k in keys if k not in sel]; sel += [rest[i] for i in rs.choice(len(rest), 10 - len(sel), replace=False)]
    with Pool(NPROC) as pool: R4 = pool.map(cct_job, [(k, ppts[k], KAP) for k in sel])
    n_tds += sum(c['n_tds'] for c in R4)
    def strip(qs): return [{k: v for k, v in q.items() if k != 'crit_gen'} for q in qs]
    cmp4 = []
    for c in R4:
        o = s4[c['key']]
        same = json.dumps(strip(c['cct_probes']), sort_keys=True) == json.dumps(o['cct_probes'], sort_keys=True) and \
               (c['cct_status'], c['cct_lo'], c['cct_hi'], c['had_fail']) == (o['cct_status'], o['cct_lo'], o['cct_hi'], o['had_fail'])
        cmp4.append(dict(key=c['key'], same=same, n_tds=c['n_tds']))
    T['S4'] = dict(pass_=all(x['same'] for x in cmp4), selection=sel, forced=dict(had_fail=sel[0], unstable_then_fail=sel[1]), compare=cmp4)
    log('S4', T['S4']['pass_'], 'TDS', n_tds)
    if n_tds > TDS_CAP: jdump(dict(manifest=man, tests=T, stopped='budget', n_tds=n_tds), 'report.json'); sys.exit('DURDU: bütçe')

    # ---- S6: ham T15 ve T13 (TDS kısmı)
    searches = [(c['key'], p, KAP, c) for (i, p), c in zip(cpts, C)]
    jobs = g.t15_plan(searches, child(7))
    if n_tds + 2 * len(jobs) + 12 > TDS_CAP: jobs = jobs[:max(0, (TDS_CAP - n_tds - 12) // 2)]
    with Pool(NPROC) as pool: K = pool.map(g.t15_job, jobs)
    for k in K: g.jsonl_append(P('t15_probes.jsonl'), k)
    t15 = g.t15_summary(K); n_tds += t15['n_tds']
    T['T15'] = dict(pass_=t15['inconsistencies'] == 0, procedure_only=True, **t15)
    i13 = okc[0] if okc else 0
    c13 = g.cct_search(cpts[i13][1], KAP); n_tds += c13['n_tds']
    orig_probes = C[i13]['cct_probes'][:C[i13]['search_n']]
    g.jsonl_append(P('t13_repro.jsonl'), dict(part='tds', key=C[i13]['key'], orig_probes=orig_probes, repro_probes=c13['cct_probes']))
    T['T13_tds'] = dict(pass_=json.dumps(orig_probes) == json.dumps(c13['cct_probes']), key=C[i13]['key'])
    T['S6'] = dict(pass_=os.path.exists(P('t15_probes.jsonl')) and os.path.exists(P('t13_repro.jsonl')), note='sonuçlar audit_raw.py ile dosyalardan yeniden hesaplanır')

    keys_all = [k for k in T if isinstance(T[k], dict) and 'pass_' in T[k]]
    rep = dict(manifest=man, tests=T, n_tds=n_tds, wall_s=round(time.time() - T0, 1), all_pass=all(T[k]['pass_'] for k in keys_all),
               points=[{k: p.get(k) for k in ('alpha', 'pv', 'slack_p', 'event_type', 'event_mw', 'event_branch', 'G', 'flat_ok', 'kappa_incompatible')} for p in pts],
               cct=C)
    jdump(rep, 'report.json')
    log('ÖZET', {k: T[k]['pass_'] for k in keys_all}, 'TDS', n_tds, 'süre', rep['wall_s'], 's')
