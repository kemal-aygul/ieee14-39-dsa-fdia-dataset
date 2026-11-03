# Tam üretim — dinamik adım (Tanımlar v1.2 §13.2). 60 grup × 5 çapa; komşular; arızasız benzetim; κ1 CCT;
# θ/θ_s iyileştirmesi; A10 oturma doğrulaması; T13a, T15 ham kayıtları; etiketler. Statik türev adımı ayrıdır.
# Kaldığı yerden sürer (anahtar bazında); her başlatma/sürdürme/durma run_log.jsonl'a yazılır.
#   python full.py --dry        TDS'siz kuru çalıştırma (yalnız güç akışı) → runs/full_v1_dry/
#   python full.py --approved   koşu / sürdürme → runs/full_v1/ (kullanıcı onayı olmadan TDS koşmaz)
#   python full.py --smoke --approved   uçtan uca duman koşusu: 1 eğitim grubu (en yüksek α bandı) → runs/full_v1_smoke_<sürüm8>/
#   --ext ile (Tanımlar v1.3 §13.3): 60 ek grup (kimlik 60–119, bölme tohumu 20261103) → runs/full_v1_ext[_dry|_smoke]_<sürüm8>/
#   --nproc N, --budget N: süreç sayısı ve TDS bütçesi (sürüme girmez; run_log.jsonl'a yazılır)
import os, sys, json, time, platform, subprocess, numpy as np, psutil
from multiprocessing import Pool
import andes
import gen_core as g

def argval(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

ROOT = os.path.dirname(os.path.abspath(__file__))
DRY = '--dry' in sys.argv
SMOKE = '--smoke' in sys.argv and not DRY
EXT = '--ext' in sys.argv
V8 = g.code_version(['gen_core.py', 'full.py'])[:8]
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', ('full_v1_ext' if EXT else 'full_v1') + ('_dry' if DRY else '_smoke' if SMOKE else '')
                                    + ('_' + V8 if EXT or DRY or SMOKE else '')))
SEED = 20261031
GEN_CORE_SHA = '2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829'   # kod sınaması v1.2'de sınanan çekirdek
EXT_SPLIT_SEED, EXT_GID0 = 20261103, 60
EXT_SPLIT_SHA = 'a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5'  # on_kayit/split_assignment_ext.json
FROZEN_DEF = os.path.join(ROOT, '..', 'on_kayit', 'VERI_URETIMI_TANIMLARI_v1.3.md')
FROZEN_DEF_SHA, FROZEN_DEF_TIME = '1f5ce8d056503a6bcf935bce016dc70461d01a4214ada0f3e9bec0aa40826ff5', '2026-11-01 20:39:10'
KOFF = 100 if EXT else 0                             # koşu düzeyi anahtarlar: ana 8/9/5/6, ek 108/109/105/106
N_DISPATCH, N_SPARE = 5, 3
N_N1_CCT = 50
TDS_BUDGET = argval('--budget', 20000)
STOP_AFTER, STOP_FAIL, STOP_FLAT = 200, 0.05, 0.80
NPROC = argval('--nproc', 6)
MEM_LIMIT_GB = 12.0
N_SETTLE = (10, 10)                                  # A10: 20 MW yük basamağı, büyük N-1
SETTLE_T, SETTLE_WIN, SETTLE_DDEG, SETTLE_DW = 20.0, 2.0, 0.1, 1e-4
KAP = g.KAPPA[0]
F_HZ = float(g._net.config.freq)                     # 60 Hz (vaka); etiket birimi periyot
assert F_HZ == 60.0, 'vaka frekansı 60 Hz değil'
if SMOKE: N_N1_CCT, TDS_BUDGET, N_SETTLE = 2, argval('--budget', 700), (2, 2)
N_T15_OK, T15_MIN_COMPLETE = (5, 3) if SMOKE else (20, 15)

def P(n): return os.path.join(OUT, n)
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def jload(n): return json.load(open(P(n), encoding='utf-8'))
def jl_read(n): return [json.loads(l) for l in open(P(n), encoding='utf-8')] if os.path.exists(P(n)) else []
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def runlog(event, **kw): g.jsonl_append(P('run_log.jsonl'), dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), event=event, **kw))
def rng_of(*key): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=key))
def stop(reason, **kw):
    runlog('stop', reason=reason, **kw); jdump(dict(stopped=reason, **kw), 'stop.json'); sys.exit(f'DURDU: {reason} {kw}')
def mem_gb(): return sum(p.memory_info().rss for p in [psutil.Process()] + psutil.Process().children(recursive=True)) / 2**30

# ---------------------------------------------------------------- iş birimleri (süreç havuzunda)
def s1_job(G):
    rng = rng_of(1, G['group_id'], 1); out = []
    for k in range(N_DISPATCH + N_SPARE):
        pt, n_pf = g.sample_dispatch(G['alpha'], G['lj'], rng)
        if pt is None: continue
        pt.update(op_id=f"g{G['group_id']}_d{k}", group_id=G['group_id'], band=G['band'], split=G['split'], dispatch_id=k,
                  event_type='none', G=1, n_pf=n_pf)
        out.append(pt)
    return out

def nbr_job(a):
    out = []
    for j, q in enumerate(g.neighbours(a, rng_of(1, a['group_id'], 10 + a['dispatch_id']), kappa_lines=[KAP[0]])):
        q.update(op_id=f"{a['op_id']}_{q['event_type']}{j}", parent_id=a['op_id'], group_id=a['group_id'], band=a['band'],
                 split=a['split'], dispatch_id=a['dispatch_id']); q.setdefault('G', 1); out.append(q)
    return out

def flat_job(args): key, p = args; r = g.flat_run(p); r['op_id'] = key; return r
def cct_job(args): key, pt = args; c = g.cct_search(pt, KAP); c['key'] = key; return c
def refine_job(args): key, pt, c = args; c = g.refine_at(pt, KAP, c); c['key'] = key; return c

def build_event(parent, ev):
    """A10: ebeveyn noktası + t = 1 s'de olay (N-1: dal açma; yük basamağı: PQ sabit empedansına Alter)."""
    ss = andes.load(g.CASE, no_output=True, default_config=True, setup=False, config_option=['PV.pv2pq=1'], autogen_stale=False)
    if ev['type'] == 'n1':
        ss.add('Toggle', dict(idx='T1', name='T1', model='Line', dev=ev['branch'], t=1.0))
    ss.setup()
    p, q = g.load_pq(parent)
    for i, ix in enumerate(ss.PQ.idx.v): ss.PQ.set('p0', ix, p[i], attr='v'); ss.PQ.set('q0', ix, q[i], attr='v')
    for i, ix in enumerate(ss.PV.idx.v):
        ss.PV.set('qmax', ix, g.QMAX[i], attr='v'); ss.PV.set('qmin', ix, g.QMIN[i], attr='v'); ss.PV.set('p0', ix, parent['pv'][i], attr='v')
    if parent.get('uline') is not None: ss.Line.set_status(g.LINE_IDX[parent['uline']], 0)
    ss.PFlow.run()
    return ss

def settle_job(args):
    """A10: 20 s olay benzetimi. Oturdu: çıkış 0, sonlu, son 2 s'de COI'ye göre açılar < 0,1° ve ω < 1e-4 değişir."""
    key, parent, ev = args
    ss = build_event(parent, ev)
    if not ss.PFlow.converged: return dict(key=key, settled=False, reason='pf_nonconv', n_tds=0)
    c = ss.TDS.config; c.tf = SETTLE_T; c.tstep = g.H0; c.criteria = 0; c.no_tqdm = 1; ss.TDS.init()
    if ev['type'] == 'loadstep':                     # TDS'de yük sabit empedans (ANDES varsayılanı): t = 1 s'de Req/Xeq artırılır
        k = ev['pq']; v0 = float(ss.Bus.v.v[int(g.PQ_BUS[k])])
        dp = ev['mw'] / 100; dq = dp * g.Q0[k] / g.P0[k]
        ss.TDS.config.tf = 1.0; ss.TDS.run()
        ss.PQ.Req.v[k] += dp / v0**2; ss.PQ.Xeq.v[k] += dq / v0**2
        ss.TDS.config.tf = SETTLE_T; ss.TDS.run()
    else:
        ss.TDS.run()
    t = np.array(ss.dae.ts.t); x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]; w = x[:, ss.GENROU.omega.a]; M = np.array(ss.GENROU.M.v)
    fin = bool(np.isfinite(x).all()) and t[-1] >= SETTLE_T - 1e-6
    rel = np.degrees(d - ((d @ M) / M.sum())[:, None]); win = t >= SETTLE_T - SETTLE_WIN
    ddeg = float(np.abs(rel[win] - rel[-1]).max()) if fin else float('nan'); dw = float(np.abs(w[win] - w[-1]).max()) if fin else float('nan')
    ok = fin and ss.exit_code == 0 and ddeg < SETTLE_DDEG and dw < SETTLE_DW
    return dict(key=key, event=ev, settled=bool(ok), exit=int(ss.exit_code), win_ddeg=ddeg, win_dw=dw,
                w_end=float(w[-1].mean()) if fin else float('nan'), max_rel_deg=float(np.abs(rel).max()) if fin else float('nan'), n_tds=1)

def run_pool(fn, jobs, outname, keyf, budget_left=None):
    """Kaldığı yerden süren havuz: sonuçları jsonl'a anında yazar."""
    done = {keyf(r): r for r in jl_read(outname)}
    todo = [j for j in jobs if j[0] not in done]
    if not todo: return done, 0
    used = 0
    with Pool(NPROC) as pool:
        for r in pool.imap_unordered(fn, todo):
            g.jsonl_append(P(outname), r); done[keyf(r)] = r; used += r.get('n_tds', 1)
            if len(done) % 100 == 0:
                log(outname, len(done), '/', len(jobs), 'bellek', round(mem_gb(), 2), 'GB')
                if mem_gb() > MEM_LIMIT_GB: pool.terminate(); stop('memory', gb=mem_gb())
            if budget_left is not None and used > budget_left: pool.terminate(); stop('budget', used=used)
    return done, used

def crit_fail(c):
    return c['cct_status'] == 'fail_none' or (c['cct_status'] == 'fail_partial' and g.kappa_label(c, g.THETA) is None)

def n1_subset(n1_pts, groups):
    """A10 dışı N-1 CCT alt kümesi: 50 nokta, bölmelere grup sayısıyla orantılı (en büyük kalan; eşitlikte bölme sırası)."""
    order = ['train', 'val', 'cal', 'test']; ng = {s: sum(G['split'] == s for G in groups) for s in order}
    raw = {s: N_N1_CCT * ng[s] / len(groups) for s in order}; n = {s: int(raw[s]) for s in order}
    for s in sorted(order, key=lambda s: (-(raw[s] - n[s]), order.index(s)))[:N_N1_CCT - sum(n.values())]: n[s] += 1
    rng = rng_of(KOFF + 8); out = []
    for s in order:
        pool_s = sorted([p for p in n1_pts if p['split'] == s], key=lambda p: p['op_id'])
        out += [pool_s[i] for i in sorted(rng.choice(len(pool_s), min(n[s], len(pool_s)), replace=False))]
    return out, n

if __name__ == '__main__':
    if not DRY and '--approved' not in sys.argv: sys.exit('TDS koşusu kullanıcı onayı gerektirir: --approved (ya da --dry)')
    os.makedirs(OUT, exist_ok=True)
    assert g.file_sha(os.path.join(ROOT, 'gen_core.py')) == GEN_CORE_SHA, 'gen_core.py kod sınamasındaki sürüm değil'
    if EXT:
        assert g.file_sha(FROZEN_DEF) == FROZEN_DEF_SHA, 'dondurulmuş Tanımlar v1.3 değişmiş'
        if not DRY:                                  # §13.3 ön koşulu: ana koşu success = true
            mr = json.load(open(os.path.join(ROOT, '..', 'runs', 'full_v1', 'report.json'), encoding='utf-8'))
            assert mr['success'] is True, 'ana koşu success = true değil (§13.3 (v))'
    schema = g.load_schema()
    V = g.code_version(['gen_core.py', 'full.py'])
    SPLIT_SHA = EXT_SPLIT_SHA if EXT else g.SPLIT_SHA
    man = dict(generator_version=V, gen_core_sha=GEN_CORE_SHA, case_sha=g.CASE_SHA, split_sha=SPLIT_SHA, feature_schema_sha=schema['sha'],
               ext=EXT, split_seed=EXT_SPLIT_SEED if EXT else SEED, run_keys=[KOFF + k for k in (8, 9, 5, 6)],
               frozen_def_sha=FROZEN_DEF_SHA if EXT else None, seed=SEED, q_limit_source=g.Q_LIMIT_SOURCE, theta=g.THETA, theta_s=g.THETA_S, label_unit=f'cycle ({F_HZ:g} Hz)', theta_cyc=g.THETA * F_HZ, theta_s_cyc=g.THETA_S * F_HZ, kappa=f'{KAP[0]}@{KAP[1]}', dry=DRY, smoke=SMOKE,
               python=platform.python_version(), andes=andes.__version__, numpy=np.__version__, platform=platform.platform(),
               cpu=platform.processor(), nproc=NPROC, ram_gb=round(psutil.virtual_memory().total / 2**30, 1), tds_budget=TDS_BUDGET)
    if os.path.exists(P('manifest.json')):
        if jload('manifest.json')['generator_version'] != V: sys.exit('çıktı klasörü başka bir kod sürümüne ait; durduruldu')
        runlog('resume', note='kaldığı yerden sürdürme', nproc=NPROC, budget=TDS_BUDGET)
    elif os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    else:
        jdump(man, 'manifest.json'); runlog('start', dry=DRY, nproc=NPROC, budget=TDS_BUDGET)
        if EXT: runlog('frozen_definitions', path='on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md', sha=FROZEN_DEF_SHA, frozen_at=FROZEN_DEF_TIME)
        try: open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout)
        except Exception as e: log('pip freeze alınamadı', e)
    T0 = time.time()

    # ---- bölme (T8)
    groups = g.split_assignment(SEED)
    if EXT:                                          # aynı kurallar, tohum 20261103, kimlik +60
        main_ids = {G['group_id'] for G in groups}
        groups = [dict(G, group_id=G['group_id'] + EXT_GID0) for G in g.split_assignment(EXT_SPLIT_SEED)]
        assert not main_ids & {G['group_id'] for G in groups}, 'ek grup kimlikleri ana gruplarla çakışıyor'
    if not os.path.exists(P('split_assignment.json')): json.dump(groups, open(P('split_assignment.json'), 'w', encoding='utf-8'), indent=1)
    if g.file_sha(P('split_assignment.json')) != SPLIT_SHA: stop('split_sha')
    groups_run = [G for G in groups if G['split'] == 'train' and G['band'] == 2][:1] if SMOKE else groups

    # ---- S1: dağılım adayları (yalnız güç akışı)
    if not os.path.exists(P('s1.json')):
        with Pool(NPROC) as pool: cands = [p for r in pool.map(s1_job, groups_run) for p in r]
        jdump(cands, 's1.json')
    cands = jload('s1.json'); log('S1 aday', len(cands))

    if DRY:
        anchors = []                                     # kuru: her grubun ilk 5 adayı (arızasız benzetim yok)
        for G in groups_run: anchors += [p for p in cands if p['group_id'] == G['group_id']][:N_DISPATCH]
        with Pool(NPROC) as pool: nbrs = [q for r in pool.map(nbr_job, anchors) for q in r]
        jdump(nbrs, 's3_dry.json')
        g1 = anchors + [q for q in nbrs if q['G'] == 1]; n1 = [q for q in nbrs if q['G'] == 0 and not q.get('kappa_incompatible')]
        sub, nsub = n1_subset(n1, groups)
        da = [q['alpha'] for q in nbrs if q['event_type'] == 'drift']
        ls20 = [q for q in nbrs if q['event_type'] == 'loadstep' and abs(q['event_mw']) == 20]
        rep = dict(anchors=len(anchors), groups_short=[G['group_id'] for G in groups if sum(p['group_id'] == G['group_id'] for p in anchors) < N_DISPATCH],
                   neighbours={e: sum(q['event_type'] == e for q in nbrs) for e in ('drift', 'loadstep', 'n1')}, g1_points=len(g1),
                   n1_points=sum(q['G'] == 0 for q in nbrs), n1_kappa_incompatible=sum(bool(q.get('kappa_incompatible')) for q in nbrs),
                   n1_subset=nsub, drift_alpha=[min(da), max(da)], loadstep20=len(ls20),
                   tds_estimate=dict(flat=len(cands) + len(nbrs), cct=round((len(g1) + N_N1_CCT) * 9.0), t15=4 * (20 + round(0.06 * (len(g1) + N_N1_CCT))),
                                     refine=round(0.0133 * (len(g1) + N_N1_CCT) * 1.05), settle=sum(N_SETTLE), t13=10),
                   wall_s=round(time.time() - T0, 1))
        rep['tds_estimate']['total'] = sum(rep['tds_estimate'].values())
        jdump(rep, 'dry_report.json'); runlog('dry_done'); log('KURU', rep); sys.exit(0)

    n_tds = 0
    # ---- S2: aday arızasız benzetimi → grup başına ilk 5 geçen aday çapa
    fl, u = run_pool(flat_job, [(p['op_id'], p) for p in cands], 's2_flat.jsonl', lambda r: r['op_id'])
    for p in cands: p.update(fl[p['op_id']])
    n_tds += sum('flat_exit' in f for f in fl.values())
    anchors = []
    for G in groups_run:
        ok = [p for p in cands if p['group_id'] == G['group_id'] and p['flat_ok']]; anchors += ok[:N_DISPATCH]
        if len(ok) < N_DISPATCH: runlog('warn', msg=f"grup {G['group_id']} yalnız {len(ok)} geçerli çapa")
    log('S2 çapa', len(anchors), 'TDS', n_tds)

    # ---- S3: komşular (güç akışı) + arızasız benzetim
    if not os.path.exists(P('s3_nbrs.json')):
        with Pool(NPROC) as pool: nb = [q for r in pool.map(nbr_job, anchors) for q in r]
        jdump(nb, 's3_nbrs.json')
    nbrs = jload('s3_nbrs.json')
    fl3, u = run_pool(flat_job, [(q['op_id'], q) for q in nbrs], 's3_flat.jsonl', lambda r: r['op_id'])
    for q in nbrs: q.update(fl3[q['op_id']])
    n_tds += sum('flat_exit' in f for f in fl3.values())
    allflat = cands + nbrs; flat_rate = float(np.mean([p['flat_ok'] for p in allflat]))
    log('S3 komşu', len(nbrs), 'arızasız geçme', round(flat_rate, 4), 'TDS', n_tds)
    if flat_rate < STOP_FLAT: stop('flat_rate', flat_rate=flat_rate)

    g1 = anchors + [q for q in nbrs if q['G'] == 1 and q['flat_ok']]
    n1ok = [q for q in nbrs if q['G'] == 0 and q['flat_ok'] and not q.get('kappa_incompatible')]
    sub, nsub = n1_subset(n1ok, groups_run)
    cpts = {p['op_id']: p for p in g1 + sub}
    jdump(dict(g1=[p['op_id'] for p in g1], n1_subset=[p['op_id'] for p in sub], n1_split=nsub), 's4_plan.json')

    # ---- S4: κ1 CCT (durdurma koşulu ilk 200 aramadan sonra)
    done = {c['key']: c for c in jl_read('s4_cct.jsonl')}; n_cct = sum(c['n_tds'] for c in done.values())
    todo = [(op, p) for op, p in cpts.items() if op not in done]
    log('S4 arama', len(cpts), 'yapılmış', len(done), 'kalan', len(todo))
    if todo:
        with Pool(NPROC) as pool:
            for c in pool.imap_unordered(cct_job, todo):
                g.jsonl_append(P('s4_cct.jsonl'), c); done[c['key']] = c; n_cct += c['n_tds']; nd = len(done)
                if nd % 100 == 0: log('S4', nd, '/', len(cpts), 'TDS', n_tds + n_cct, 'kritik hata', sum(crit_fail(x) for x in done.values()), 'bellek', round(mem_gb(), 2))
                if nd == STOP_AFTER and sum(crit_fail(x) for x in done.values()) / nd > STOP_FAIL: pool.terminate(); stop('solver_fail', n=nd)
                if mem_gb() > MEM_LIMIT_GB: pool.terminate(); stop('memory', gb=mem_gb())
                if n_tds + n_cct > TDS_BUDGET: pool.terminate(); stop('budget', n_tds=n_tds + n_cct)
    n_tds += n_cct; C = dict(done)
    for c in C.values(): c['search_n'] = c['n_tds']

    # ---- S5: θ ve θ_s'de doğrudan iyileştirme
    rj = [(op, cpts[op], c) for op, c in C.items() if g.straddles(c, g.THETA) or g.straddles(c, g.THETA_S)]
    R, u = run_pool(refine_job, rj, 's5_refine.jsonl', lambda r: r['key'])
    for op, r in R.items(): r['search_n'] = C[op]['search_n']; C[op] = r; n_tds += r['refine_tds']
    log('S5 iyileştirilen', len(R), 'TDS', n_tds)

    # ---- S6: A10 oturma doğrulaması (20 olay)
    byop = {p['op_id']: p for p in anchors + nbrs}
    def dh(q): return float(np.linalg.norm((g.h_full(q)[:g.M_WLS] - g.h_full(byop[q['parent_id']])[:g.M_WLS]) / g.SIG[:g.M_WLS]))
    rs = rng_of(KOFF + 9)
    ls = sorted([q for q in nbrs if q['event_type'] == 'loadstep' and abs(q['event_mw']) == 20 and q['flat_ok']], key=lambda q: q['op_id'])
    n1b = sorted([q for q in nbrs if q['event_type'] == 'n1' and q['flat_ok']], key=lambda q: (-dh(q), q['op_id']))[:N_SETTLE[1]]
    pick = [ls[i] for i in sorted(rs.choice(len(ls), min(N_SETTLE[0], len(ls)), replace=False))] + n1b
    sj = [(q['op_id'], byop[q['parent_id']], dict(type='loadstep', pq=int(q['lstep'][0]), mw=q['event_mw'])
           if q['event_type'] == 'loadstep' else dict(type='n1', branch=q['event_branch'])) for q in pick]
    Sres, u = run_pool(settle_job, sj, 's6_settle.jsonl', lambda r: r['key']); n_tds += sum(r['n_tds'] for r in Sres.values())

    # ---- T13a: 5 çapa güç akışı + h(x*) bit düzeyinde; 1 κ1 araması
    r13 = rng_of(KOFF + 5); pk = [anchors[i] for i in r13.choice(len(anchors), 5, replace=False)]; same = []
    for a in pk:
        b = g.pf_point(dict(alpha=a['alpha'], lj=a['lj'], pv=a['pv']))
        same.append(dict(op=a['op_id'], th=b['th'] == a['th'], V=b['V'] == a['V'], h=bool(np.array_equal(g.h_full(b), g.h_full(a)))))
    okk = sorted(op for op, c in C.items() if c['cct_status'] == 'ok' and not c.get('refined_at_theta'))
    op13 = okk[int(r13.integers(len(okk)))]
    if not any(r['part'] == 'tds' for r in jl_read('t13_repro.jsonl')):
        g.jsonl_append(P('t13_repro.jsonl'), dict(part='static', points=same))
        c13 = g.cct_search(cpts[op13], KAP)
        g.jsonl_append(P('t13_repro.jsonl'), dict(part='tds', key=op13, orig_probes=C[op13]['cct_probes'][:C[op13]['search_n']], repro_probes=c13['cct_probes']))
    n_tds += sum(len(r['repro_probes']) for r in jl_read('t13_repro.jsonl') if r['part'] == 'tds')     # sürdürmede de sayılır

    # ---- T15: 20 rastgele ok + bütün unstable_then_fail aramaları
    if not os.path.exists(P('t15_probes.jsonl')):
        jobs = g.t15_plan([(op, cpts[op], KAP, c) for op, c in sorted(C.items())], rng_of(KOFF + 6), n_ok=N_T15_OK)
        with Pool(NPROC) as pool:
            for k in pool.imap_unordered(g.t15_job, jobs): g.jsonl_append(P('t15_probes.jsonl'), k)
    K = jl_read('t15_probes.jsonl'); t15 = g.t15_summary(K); n_tds += t15['n_tds']

    # ---- etiketler
    # Kayıt birimi periyot (kullanıcı kararı, 1 Kasım): t[cyc] = t[s] × f, f = 60 Hz. Arama günlüğü (s4_cct.jsonl) benzetim saatinde, saniyedir.
    def cyc(t): return None if t is None or t != t else round(t * F_HZ, 6)
    labels = {}
    for op, c in C.items():
        m, mc = g.margin(c, g.THETA); m2, mc2 = g.margin(c, g.THETA_S); y = g.kappa_label(c, g.THETA); y2 = g.kappa_label(c, g.THETA_S)
        labels[op] = dict(unit=f'cycle ({F_HZ:g} Hz)', cct_status=c['cct_status'], cct_lo_cyc=cyc(c['cct_lo']), cct_hi_cyc=cyc(c['cct_hi']),
                          had_fail=c['had_fail'], refined_at_theta_cyc=[cyc(t) for t in (c.get('refined_at_theta') or [])], theta_cyc=cyc(g.THETA),
                          y_star=y, margin_cyc=cyc(m), margin_censored=mc, near_flag=bool(abs(m) < 0.020) if m == m else None,
                          y_star_sys=y, M_min_cyc=cyc(m), M_min_censored=mc is not None, M_min_partial=c['cct_status'] == 'fail_none',
                          theta_s_cyc=cyc(g.THETA_S), y_star_200=y2, margin_200_cyc=cyc(m2), y_star_sys_200=y2, M_min_200_cyc=cyc(m2),
                          G=cpts[op]['G'], split=cpts[op]['split'], group_id=cpts[op]['group_id'])
    jdump(labels, 'labels.json')
    jdump(dict(points=[{k: v for k, v in p.items()} | dict(h_true=g.h_full(p)) for p in anchors + nbrs]), 'points.json')

    # ---- testler ve rapor
    def t10(c):
        st = {q['tc'] for q in c['cct_probes'] if q['res'] == 'stable'}; un = {q['tc'] for q in c['cct_probes'] if q['res'] == 'unstable'}
        return (c['cct_lo'] is None or round(c['cct_lo'], 6) in st) and (c['cct_hi'] is None or round(c['cct_hi'], 6) in un)
    def retry_bound(c):
        b = []
        for q in c['cct_probes']:
            if q.get('attempt', 0) > 0 and q['res'] in ('stable', 'unstable'):
                if (q['res'] == 'stable' and c['cct_lo'] is not None and round(c['cct_lo'], 6) == q['tc']) or \
                   (q['res'] == 'unstable' and c['cct_hi'] is not None and round(c['cct_hi'], 6) == q['tc']): b.append(q['tc'])
        return b
    G1 = [op for op in C if cpts[op]['G'] == 1]
    T = {}
    T['T1'] = dict(pass_=all(p['h_mismatch'] < 1e-5 for p in anchors + nbrs), max=max(p['h_mismatch'] for p in anchors + nbrs))
    T['T8'] = dict(pass_=g.file_sha(P('split_assignment.json')) == SPLIT_SHA)
    if EXT:                                          # birleşik 120 grup: ayrık kimlik, bant başına 24/6/4/6
        allg = g.split_assignment(SEED) + groups; ids = [G['group_id'] for G in allg]
        cnt = {b: {s: sum(G['band'] == b and G['split'] == s for G in allg) for s in ('train', 'val', 'cal', 'test')} for b in sorted({G['band'] for G in allg})}
        T['T8']['combined'] = dict(n_groups=len(ids), disjoint=len(set(ids)) == len(ids), by_band=cnt)
        T['T8']['pass_'] = T['T8']['pass_'] and len(set(ids)) == len(ids) == 120 and all(c == dict(train=24, val=6, cal=4, test=6) for c in cnt.values())
    T['T10'] = dict(pass_=all(t10(c) for c in C.values()))
    T['T11'] = dict(pass_=all(p['flat_ok'] for p in g1 + sub), flat_rate=flat_rate,
                    reasons={r: sum(p['flat_reason'] == r for p in allflat) for r in {p['flat_reason'] for p in allflat}})
    T['T12'] = dict(pass_=all(c['cct_lo'] < c['cct_hi'] and c['cct_hi'] - c['cct_lo'] <= g.TOL + 1e-9 for c in C.values() if c['cct_status'] == 'ok'))
    t13 = jl_read('t13_repro.jsonl'); st13 = next(r for r in t13 if r['part'] == 'static'); td13 = next(r for r in t13 if r['part'] == 'tds')
    T['T13'] = dict(pass_=all(all(v for k, v in s.items() if k != 'op') for s in st13['points']) and json.dumps(td13['orig_probes']) == json.dumps(td13['repro_probes']))
    by_split = {}
    for s in ('train', 'val', 'cal', 'test'):
        ys = [labels[op]['y_star'] for op in G1 if labels[op]['split'] == s]; ys2 = [labels[op]['y_star_200'] for op in G1 if labels[op]['split'] == s]
        by_split[s] = dict(n=len(ys), unsafe=ys.count(0), undet=ys.count(None), unsafe_200=ys2.count(0), undet_200=ys2.count(None))
    rb = {op: retry_bound(c) for op, c in C.items()}
    T['T14'] = dict(report=dict(by_split=by_split, status={s: sum(c['cct_status'] == s for c in C.values()) for s in {c['cct_status'] for c in C.values()}},
                                solver_crit_fail=sum(crit_fail(c) for c in C.values()), retry_bounds=sum(len(v) for v in rb.values()),
                                retry_bound_labels=sum(bool(v) and labels[op]['y_star'] is not None for op, v in rb.items())))
    T['T15'] = dict(pass_=t15['inconsistencies'] == 0 and t15['complete_searches'] >= T15_MIN_COMPLETE, **t15)
    lim_rate = float(np.mean([bool(p.get('limiter_changes')) for p in allflat if 'limiter_changes' in p]))
    undet = sum(labels[op]['y_star'] is None for op in G1) / max(len(G1), 1)
    tr = by_split['train']; minority_train = min(tr['unsafe'], tr['n'] - tr['unsafe'] - tr['undet']) / max(tr['n'] - tr['undet'], 1)
    crit = dict(tests=all(v['pass_'] for v in T.values() if 'pass_' in v), flat_rate=(flat_rate, flat_rate >= 0.90), undet=(undet, undet <= 0.05),
                t15=(t15['inconsistencies'], t15['inconsistencies'] == 0), limiter=(lim_rate, lim_rate <= 0.05),
                minority_train=(minority_train, minority_train >= 0.15))
    crit_gen = {}
    for c in C.values():
        for q in c['cct_probes']:
            if q['res'] == 'unstable': crit_gen[str(q.get('crit_gen'))] = crit_gen.get(str(q.get('crit_gen')), 0) + 1
    ok_ = lambda v: v if isinstance(v, bool) else v[1]
    rep = dict(manifest=man, tests=T, criteria=crit, success=all(ok_(v) for v in crit.values()), n_tds=n_tds,
               criteria_except_minority=all(ok_(v) for k, v in crit.items() if k != 'minority_train'),   # §13.3 (c): ek koşuda minority_train yalnız rapor
               wall_s_this_session=round(time.time() - T0, 1), n_points=dict(candidates=len(cands), anchors=len(anchors), nbrs=len(nbrs), g1=len(g1), n1_subset=len(sub)),
               a1=dict(dispatch_pf_per_candidate=float(np.mean([p['n_pf'] for p in cands])), neighbours={e: sum(q['event_type'] == e for q in nbrs) for e in ('drift', 'loadstep', 'n1')}),
               a10=dict(n=len(Sres), settled=sum(r['settled'] for r in Sres.values()), detail=list(Sres.values())), crit_gen_unstable=crit_gen,
               limiter_rate=lim_rate, b2_train_auc_slackP=None)
    tr_ops = [op for op in G1 if labels[op]['split'] == 'train' and labels[op]['y_star'] is not None]
    if tr_ops:
        s = np.array([cpts[op]['slack_p'] for op in tr_ops]); yu = np.array([labels[op]['y_star'] == 0 for op in tr_ops])
        a, b = s[yu], s[~yu]
        if len(a) and len(b): rep['b2_train_auc_slackP'] = float(np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a]))
    jdump(rep, 'report.json'); runlog('done', success=rep['success'], n_tds=n_tds)
    log('ÖZET', 'başarı', rep['success'], 'ölçütler', crit, 'TDS', n_tds)
