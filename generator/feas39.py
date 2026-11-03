# IEEE39 fizibilite taraması (IEEE39_FIZIBILITE.md, önceden kayıtlı). IEEE14 üretim kodundan bağımsızdır.
# Aşamalar: noktaları örnekle (PF) → arızasız benzetim → 12 aday κ × nokta, θ = 250 ms'de tek deneme.
# Kaldığı yerden sürer. Çıktı: runs/feas39_v1/.
#   python feas39.py --dry   yalnız örnekleme (TDS yok)
#   python feas39.py         çalıştır
import os, sys, json, time, hashlib, numpy as np
from multiprocessing import Pool
import andes

ROOT = os.path.dirname(os.path.abspath(__file__))
V2 = '--v2' in sys.argv                                              # v2: xf = 0,001 (arıza şiddeti IEEE14 ile eşlenir)
OUT = os.path.normpath(os.path.join(ROOT, '..', 'runs', 'feas39_v2' if V2 else 'feas39_v1'))
CASE = andes.get_case('ieee39/ieee39_full.xlsx')
CASE_SHA = '9c2048dc94201ee48ffe816de65d53831fa1f4b0e7fdf32f24c50f1017edcfe5'
SEED = 20261101
N_PTS = 40
ALPHA = (0.80, 1.05); LJ = 0.05; PV_FRAC = (0.55, 1.00); SLACK_WIN = (3.0, 9.0); VWIN = (0.90, 1.10)
TF, TPOST, H0, XF, LIM_DEG, THETA = 1.0, 5.0, 1 / 120, 0.001 if V2 else 0.01, 180.0, 0.250
RETRY = [(1 / 120, 0.0), (1 / 480, 0.0), (1 / 120, 0.001)]
BUDGET = 700
NPROC = 6
CANDS = [('Line_3', 2), ('Line_11', 6), ('Line_12', 6), ('Line_17', 10), ('Line_21', 16), ('Line_27', 22),
         ('Line_28', 22), ('Line_29', 23), ('Line_30', 25), ('Line_34', 29), ('Line_2', 39), ('Line_4', 2)]

def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def P(n): return os.path.join(OUT, n)
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1)
def jload(n): return json.load(open(P(n), encoding='utf-8'))
def ver():
    return hashlib.sha256(open(os.path.join(ROOT, 'feas39.py'), 'rb').read()).hexdigest()

def build(pt, kappa=None, tcl=None, delay=0.0):
    ss = andes.load(CASE, no_output=True, default_config=True, setup=False, config_option=['PV.pv2pq=1'], autogen_stale=False)
    if kappa is not None:
        line, fbus = kappa
        ss.add('Fault', dict(idx='F1', name='F1', bus=fbus, tf=TF, tc=TF + tcl, xf=XF, rf=0.0))
        ss.add('Toggle', dict(idx='T1', name='T1', model='Line', dev=line, t=TF + tcl + delay))
    ss.setup()
    ss.Toggle.set_status('Toggler_1', 0)                      # vakadaki t = 12 s jeneratör açma olayı kapalı
    for i, ix in enumerate(ss.PQ.idx.v):
        ss.PQ.set('p0', ix, pt['p0'][i], attr='v'); ss.PQ.set('q0', ix, pt['q0'][i], attr='v')
    for i, ix in enumerate(ss.PV.idx.v): ss.PV.set('p0', ix, pt['pv'][i], attr='v')
    ss.PFlow.run()
    return ss

def sample(rng, base):
    for _ in range(500):
        a = rng.uniform(*ALPHA); lj = rng.uniform(1 - LJ, 1 + LJ, len(base['p0']))
        pv = (rng.uniform(*PV_FRAC, len(base['pmax'])) * np.array(base['pmax'])).tolist()
        p0 = (np.array(base['p0']) * a * lj).tolist(); q0 = (np.array(base['q0']) * a * lj).tolist()
        est = sum(p0) * 1.01 - sum(pv)                                    # kayıplar ≈ %1 ön süzgeç
        if not (SLACK_WIN[0] <= est <= SLACK_WIN[1]): continue
        pt = dict(alpha=a, p0=p0, q0=q0, pv=pv); ss = build(pt)
        if not ss.PFlow.converged: continue
        sp = float(ss.Slack.p.v[0]); v = ss.Bus.v.v
        if not (SLACK_WIN[0] <= sp <= SLACK_WIN[1] and VWIN[0] <= v.min() and v.max() <= VWIN[1]): continue
        pt.update(slack_p=sp, slack_q=float(ss.Slack.q.v[0]), pg=[sp] + [float(x) for x in pv],
                  qg=[float(ss.Slack.q.v[0])] + [float(x) for x in ss.PV.q.v], vmin=float(v.min()), vmax=float(v.max()))
        return pt
    return None

def flat_job(pt):
    ss = build(pt); vm0 = ss.TGOV1N.VMAX.v.copy() if ss.TGOV1N.n else None
    c = ss.TDS.config; c.tf = 5.0; c.tstep = H0; c.criteria = 0; c.no_tqdm = 1
    ss.TDS.init(); lim = bool(vm0 is not None and not np.allclose(vm0, ss.TGOV1N.VMAX.v)); ss.TDS.run()
    x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]
    dev = float(np.degrees(np.abs(d - d[0]).max())) if len(d) else float('nan')
    return dict(flat_exit=int(ss.exit_code), flat_dev=dev, tgov_adjust=lim, flat_ok=bool(ss.exit_code == 0 and dev < 1.0 and not lim))

def probe(pt, kappa, tcl, hstep, delay):
    ss = build(pt, kappa, tcl, delay)
    if not ss.PFlow.converged: return dict(res='fail', exit=-1)
    c = ss.TDS.config; c.tf = TF + tcl + delay + TPOST; c.tstep = hstep; c.criteria = 0; c.no_tqdm = 1
    ss.TDS.run()
    t = np.array(ss.dae.ts.t); x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]; M = np.array(ss.GENROU.M.v)
    fin = np.isfinite(d).all(1); d = d[fin]
    dev = np.degrees(np.abs(d - ((d @ M) / M.sum())[:, None])) if len(d) else np.full((1, 10), np.nan)
    finished = ss.exit_code == 0 and t[-1] >= c.tf - 1e-6 and bool(fin.all())
    cross = bool(np.nanmax(dev) > LIM_DEG) if np.isfinite(dev).any() else False
    crit_gen = int(np.nanargmax(dev.max(0))) if np.isfinite(dev).any() else -1
    y = np.array(ss.dae.ts.y); w = (t > TF + 0.01) & (t < TF + tcl - 0.01)
    vf = float(np.nanmean(y[w, ss.Bus.v.a[list(ss.Bus.idx.v).index(kappa[1])]])) if w.any() else float('nan')
    return dict(res='unstable' if cross else ('stable' if finished else 'fail'), exit=int(ss.exit_code),
                maxdev=round(float(np.nanmax(dev)), 2), crit_gen=crit_gen, h=hstep, delay=delay, v_fault=round(vf, 4), xf=XF)

def probe_job(args):
    key, pt, kap = args; log_ = []
    for k, (h, dl) in enumerate(RETRY):
        r = probe(pt, kap, THETA, h, dl); r['attempt'] = k; log_.append(r)
        if r['res'] != 'fail': break
    res = log_[-1]['res']
    return dict(key=key, kappa=f'{kap[0]}@{kap[1]}', res=res, y={'stable': 1, 'unstable': 0}.get(res), n_tds=len(log_), probes=log_)

def connected_without(ss, line):
    import collections
    adj = collections.defaultdict(set)
    for i in range(ss.Line.n):
        if ss.Line.idx.v[i] == line: continue
        a, b = ss.Line.bus1.v[i], ss.Line.bus2.v[i]; adj[a].add(b); adj[b].add(a)
    seen = {ss.Bus.idx.v[0]}; st = [ss.Bus.idx.v[0]]
    while st:
        a = st.pop()
        for b in adj[a] - seen: seen.add(b); st.append(b)
    return len(seen) == ss.Bus.n

if __name__ == '__main__':
    import hashlib as _h
    assert _h.sha256(open(CASE, 'rb').read()).hexdigest() == CASE_SHA, 'vaka SHA uyuşmuyor'
    os.makedirs(OUT, exist_ok=True)
    man = dict(version=ver(), case_sha=CASE_SHA, seed=SEED, theta=THETA, cands=CANDS)
    if os.path.exists(P('manifest.json')) and jload('manifest.json')['version'] != man['version']: sys.exit('Kod sürümü değişmiş.')
    jdump(man, 'manifest.json')
    ss0 = andes.load(CASE, no_output=True, default_config=True, autogen_stale=False)
    for line, fb in CANDS:
        i = list(ss0.Line.idx.v).index(line)
        assert fb in (ss0.Line.bus1.v[i], ss0.Line.bus2.v[i]), (line, fb)
        assert connected_without(ss0, line), f'{line} açılınca ada oluşuyor'
    base = dict(p0=list(ss0.PQ.p0.v), q0=list(ss0.PQ.q0.v), pmax=list(ss0.PV.pmax.v))
    if not os.path.exists(P('points.json')):
        rng = np.random.default_rng(SEED); pts = []
        for j in range(N_PTS):
            pt = sample(rng, base)
            if pt is None: sys.exit('örnekleme başarısız')
            pt['op_id'] = f'p{j:02d}'; pts.append(pt)
        jdump(pts, 'points.json')
    pts = jload('points.json')
    a = np.array([p['alpha'] for p in pts]); s = np.array([p['slack_p'] for p in pts])
    log('nokta', len(pts), 'α', a.min().round(3), a.max().round(3), 'slack', s.min().round(2), s.max().round(2))
    if '--dry' in sys.argv: sys.exit(0)
    if not os.path.exists(P('flat.json')):
        with Pool(NPROC) as pool: fl = pool.map(flat_job, pts)
        jdump(fl, 'flat.json')
    fl = jload('flat.json')
    for p, f in zip(pts, fl): p.update(f)
    ok = [p for p in pts if p['flat_ok']]
    log('arızasız geçme', len(ok), '/', len(pts), 'TGOV1N ayarı', sum(p['tgov_adjust'] for p in pts))
    jobs = [(f"{p['op_id']}|{i}", p, k) for p in ok for i, k in enumerate(CANDS)]
    done = {}
    if os.path.exists(P('probes.jsonl')):
        for ln in open(P('probes.jsonl'), encoding='utf-8'): r = json.loads(ln); done[r['key']] = r
    todo = [j for j in jobs if j[0] not in done]; n_tds = len(pts) + sum(r['n_tds'] for r in done.values())
    if todo:
        with Pool(NPROC) as pool, open(P('probes.jsonl'), 'a', encoding='utf-8') as fo:
            for r in pool.imap_unordered(probe_job, todo):
                fo.write(json.dumps(r) + '\n'); fo.flush(); done[r['key']] = r; n_tds += r['n_tds']
                if len(done) % 60 == 0: log(len(done), '/', len(jobs), 'TDS', n_tds, 'başarısız', sum(x['res'] == 'fail' for x in done.values()))
                if n_tds > BUDGET: pool.terminate(); jdump(dict(stopped='budget', n_tds=n_tds), 'stop.json'); sys.exit('DURDU: bütçe')
    log('bitti', 'TDS', n_tds, 'başarısız', sum(x['res'] == 'fail' for x in done.values()))
