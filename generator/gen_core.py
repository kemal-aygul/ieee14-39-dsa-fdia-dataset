# Veri Üretimi Tanımları v1.2 — üretim çekirdeği (IEEE14, ANDES 2.0.0). v1.1 hâli: generator/v11/.
# İşletme noktası (§4), arızasız benzetim + sınırlayıcı denetimi (§4), CCT araması (§6.2), etiketler (§6.3),
# ölçüm modeli (§7), WLS-SSE (§8), siber türevler C1/C2/C2o (§9), özellik şeması (§10, T7), ham T13/T15 kayıtları (§12).
# v1.2: tek κ; `cct_hi ≤ θ` (1 µs); θ'da doğrudan iyileştirme; `crit_gen`; kaymada α sınırı; koddan bağımsız özellik şeması.
# Vaka dosyasına yazılmaz.
import os, json, andes, numpy as np, hashlib
from scipy.stats import chi2
andes.config_logger(stream_level=50)
HERE = os.path.dirname(os.path.abspath(__file__))

CASE = andes.get_case('ieee14/ieee14_full.xlsx')
CASE_SHA = hashlib.sha256(open(CASE, 'rb').read()).hexdigest()
CASE_SHA_EXPECTED = 'ed5a7551ca9258fba9988fc8bdf9d66842f786141d607b99f389a1b6c52bc137'
assert CASE_SHA == CASE_SHA_EXPECTED, 'vaka dosyası değişmiş'

# §4 işletme noktası
ALPHA_BANDS = [(0.9, 1.0), (1.0, 1.1), (1.1, 1.2)]
LJ = 0.05                                    # bara başına ±%5
PV_LO = np.array([0.1, 0.1, 0.3, 0.3])       # PV sırası: bara 2, 3, 6, 8 (TGOV1 VMIN 6, 8'de)
PV_HI = np.array([0.8, 0.8, 0.8, 0.8])
SLACK_LO, SLACK_HI = 0.5, 1.05               # slack TGOV1 VMAX
VLO, VHI = 0.94, 1.06
QMIN = np.array([-0.40, 0.0, -0.06, -0.06]); QMAX = np.array([0.50, 0.40, 0.24, 0.24])
Q_LIMIT_SOURCE = 'UW PSTCA IEEE14 / MATPOWER case14'
FLAT_T, FLAT_DDEG, FLAT_DW = 5.0, 0.1, 1e-4
LIMITER_MODELS = ('TGOV1', 'ESST3A', 'EXST1')

# §6 κ ve CCT
KAPPA = [('Line_1', 1)]                                       # v1.2: tek κ (§6.1)
TF, TPOST, XF = 1.0, 5.0, 0.01
LO, HI, TOL = 0.020, 0.500, 0.005
LIM_DEG = 180.0
H0 = 1 / 120
RETRY = [(1 / 120, 0.0), (1 / 480, 0.0), (1 / 120, 0.001)]   # (adım, hat açma gecikmesi)
MAX_PROBES = 25
THETA, THETA_S = 0.250, 0.200                                 # ana etiket ve ikincil etiket (§6.3); iyileştirme bu sırayla
ALPHA_MIN, ALPHA_MAX = 0.9, 1.2
SPLIT_SHA = 'd7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f'

# ---------------------------------------------------------------- ağ ve ölçüm modeli (§7)
_net = andes.load(CASE, no_output=True, default_config=True, setup=True, autogen_stale=False)
L = _net.Line; NB = _net.Bus.n; NL = L.n
BIDX = {b: i for i, b in enumerate(_net.Bus.idx.v)}
LINE_IDX = list(L.idx.v)
F = np.array([BIDX[b] for b in L.bus1.v]); T = np.array([BIDX[b] for b in L.bus2.v])
_r, _x, _bc, TAP, PHI = [np.array(getattr(L, k).v, float) for k in ('r', 'x', 'b', 'tap', 'phi')]
_y = 1 / ((_r + 1e-8) + 1j * (_x + 1e-8)); GHK, BHK = _y.real, _y.imag; BH = 0.5 * _bc
SH_BUS = np.array([BIDX[b] for b in _net.Shunt.bus.v]); SH_G = np.array(_net.Shunt.g.v); SH_B = np.array(_net.Shunt.b.v)
REF = BIDX[_net.Slack.bus.v[0]]
PQ_BUS = np.array([BIDX[b] for b in _net.PQ.bus.v]); P0 = np.array(_net.PQ.p0.v); Q0 = np.array(_net.PQ.q0.v)
PV_BUS = np.array([BIDX[b] for b in _net.PV.bus.v])
NPQ = len(P0)

def h(th, V, u):
    """[V(14), P(14), Q(14), Pf(20), Qf(20)], ANDES Line kurallarıyla; u = dal durumu."""
    d = th[F] - th[T] - PHI; it = 1 / TAP
    Pf = u * (V[F]**2 * GHK * it**2 - V[F] * V[T] * (GHK * np.cos(d) + BHK * np.sin(d)) * it)
    Qf = u * (-V[F]**2 * (BH + BHK) * it**2 - V[F] * V[T] * (GHK * np.sin(d) - BHK * np.cos(d)) * it)
    Pt = u * (V[T]**2 * GHK - V[F] * V[T] * (GHK * np.cos(d) - BHK * np.sin(d)) * it)
    Qt = u * (-V[T]**2 * (BH + BHK) + V[F] * V[T] * (GHK * np.sin(d) + BHK * np.cos(d)) * it)
    P = np.zeros(NB); Q = np.zeros(NB)
    np.add.at(P, F, Pf); np.add.at(P, T, Pt); np.add.at(Q, F, Qf); np.add.at(Q, T, Qt)
    np.add.at(P, SH_BUS, V[SH_BUS]**2 * SH_G); np.add.at(Q, SH_BUS, -V[SH_BUS]**2 * SH_B)
    return np.r_[V, P, Q, Pf, Qf]

M_WLS = 3 * NB + 2 * NL                      # 82; bara 7 P, Q sanal ölçüm
N_ST = 2 * NB - 1                            # 27
KIND = np.array(['V'] * NB + ['P'] * NB + ['Q'] * NB + ['Pf'] * NL + ['Qf'] * NL + ['Pg'] * 5 + ['Qg'] * 5)
SIG_OF = {'V': 0.01, 'P': 0.02, 'Q': 0.03, 'Pf': 0.02, 'Qf': 0.03, 'Pg': 0.02, 'Qg': 0.03}   # taslak σ (A6)
SIG = np.array([SIG_OF[k] for k in KIND])
B7 = BIDX[7]
ZI = np.array([NB + B7, 2 * NB + B7]); SIG[ZI] = 1e-4
ATTACKABLE = np.ones(len(KIND), bool); ATTACKABLE[ZI] = False
W = 1 / SIG[:M_WLS]**2
RTU = np.r_[np.arange(NB), np.arange(NB), np.arange(NB), F, F, [REF], PV_BUS, [REF], PV_BUS]

def unpack(xs): return np.insert(xs[:NB - 1], REF, 0.0), xs[NB - 1:]
def pack(th, V): return np.r_[np.delete(th - th[REF], REF), V]
def hx(xs, u): th, V = unpack(xs); return h(th, V, u)
def jac(xs, u, eps=1e-6):
    J = np.empty((M_WLS, N_ST))
    for k in range(N_ST):
        e = np.zeros(N_ST); e[k] = eps; J[:, k] = (hx(xs + e, u) - hx(xs - e, u)) / (2 * eps)
    return J

def connected(skip):
    adj = {i: set() for i in range(NB)}
    for k in range(NL):
        if k != skip: adj[F[k]].add(T[k]); adj[T[k]].add(F[k])
    seen = {0}; st = [0]
    while st:
        a = st.pop()
        for b in adj[a] - seen: seen.add(b); st.append(b)
    return len(seen) == NB
N1_LINES = [k for k in range(NL) if connected(k)]           # 19 dal

# ---------------------------------------------------------------- işletme noktası (§4)
def build(pt, kappa=None, tcl=None, delay=0.0):
    ss = andes.load(CASE, no_output=True, default_config=True, setup=False, config_option=['PV.pv2pq=1'], autogen_stale=False)
    if kappa is not None:
        line, fbus = kappa
        ss.add('Fault', dict(idx='F1', name='F1', bus=fbus, tf=TF, tc=TF + tcl, xf=XF, rf=0.0))
        ss.add('Toggle', dict(idx='T1', name='T1', model='Line', dev=line, t=TF + tcl + delay))
    ss.setup()
    p, q = load_pq(pt)
    for i, ix in enumerate(ss.PQ.idx.v): ss.PQ.set('p0', ix, p[i], attr='v'); ss.PQ.set('q0', ix, q[i], attr='v')
    for i, ix in enumerate(ss.PV.idx.v):
        ss.PV.set('qmax', ix, QMAX[i], attr='v'); ss.PV.set('qmin', ix, QMIN[i], attr='v'); ss.PV.set('p0', ix, pt['pv'][i], attr='v')
    if pt.get('uline') is not None: ss.Line.set_status(LINE_IDX[pt['uline']], 0)
    ss.PFlow.run()
    return ss

def load_pq(pt):
    p = P0 * pt['alpha'] * np.asarray(pt['lj']); q = Q0 * pt['alpha'] * np.asarray(pt['lj'])
    if pt.get('lstep') is not None:
        k, dp = pt['lstep']; q[k] += dp * Q0[k] / P0[k]; p[k] += dp
    return p, q

def pf_point(pt):
    """Güç akışı ve statik geçerlilik (§4 adım 1–2). Dönen sözlük `pt`'yi genişletir."""
    ss = build(pt); out = dict(pt)
    if not ss.PFlow.converged: out.update(valid=False, reason='pf_nonconv'); return out
    th = np.array(ss.Bus.a.v); V = np.array(ss.Bus.v.v); u = np.ones(NL)
    if pt.get('uline') is not None: u[pt['uline']] = 0.0
    qg = np.array(ss.PV.get('q', ss.PV.idx.v)); ps = float(ss.Slack.get('p', ss.Slack.idx.v)[0]); qs = float(ss.Slack.get('q', ss.Slack.idx.v)[0])
    conv = [int(i) for i in np.where(np.abs(V[PV_BUS] - np.array(ss.PV.v0.v)) > 1e-4)[0]]
    out.update(th=(th - th[REF]).tolist(), V=V.tolist(), u=u.tolist(), pg=[ps] + list(pt['pv']), qg=[qs] + qg.tolist(),
               slack_p=ps, slack_q=qs, vmin=float(V.min()), vmax=float(V.max()), pv2pq=conv,
               q_resid_viol=bool(np.any(qg > QMAX + 1e-4) | np.any(qg < QMIN - 1e-4)))
    # T1: kendi h(x)'imiz ANDES PF enjeksiyonlarını üretiyor mu
    p, q = load_pq(pt); zz = h(np.array(out['th']), V, u)
    Ps = np.zeros(NB); Qs = np.zeros(NB)
    np.add.at(Ps, PQ_BUS, -p); np.add.at(Qs, PQ_BUS, -q); np.add.at(Ps, PV_BUS, pt['pv']); np.add.at(Qs, PV_BUS, qg)
    mis = np.r_[np.delete(zz[NB:2 * NB] - Ps, REF), np.delete(zz[2 * NB:3 * NB] - Qs, np.r_[REF, PV_BUS])]
    out['h_mismatch'] = float(np.max(np.abs(mis)))
    if not (VLO <= V.min() and V.max() <= VHI): out.update(valid=False, reason='v_limit'); return out
    if not (SLACK_LO <= ps <= SLACK_HI): out.update(valid=False, reason='slack_p'); return out
    out.update(valid=True, reason='ok'); return out

def _limiter_snapshot(ss):
    snap = {}
    for mn in LIMITER_MODELS:
        mdl = getattr(ss, mn)
        for k, p in mdl.params.items():
            if isinstance(getattr(p, 'v', None), np.ndarray) and np.issubdtype(p.v.dtype, np.number): snap[(mn, k)] = p.v.copy()
    return snap

def flat_run(pt):
    """§4 adım 3–4: dinamik başlatma, sınırlayıcı değişikliği tespiti, 5 s arızasız benzetim (1 TDS)."""
    ss = build(pt); out = {}
    if not ss.PFlow.converged: return dict(flat_ok=False, flat_reason='pf_nonconv')
    before = _limiter_snapshot(ss); ss.TDS.config.tf = FLAT_T; ss.TDS.config.tstep = H0
    ss.TDS.config.criteria = 0; ss.TDS.config.no_tqdm = 1; ss.TDS.init()
    after = _limiter_snapshot(ss)
    changed = {f'{m}.{k}': int(np.sum(~np.isclose(before[(m, k)], after[(m, k)]))) for (m, k) in before
               if not np.allclose(before[(m, k)], after[(m, k)])}
    out['limiter_changes'] = changed
    if any(k.startswith('TGOV1.') for k in changed): out.update(flat_ok=False, flat_reason='tgov_adjust'); return out
    ss.TDS.run()
    x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]; w = x[:, ss.GENROU.omega.a]
    out.update(flat_exit=int(ss.exit_code), flat_dev_delta=float(np.degrees(np.abs(d - d[0]).max())), flat_dev_omega=float(np.abs(w - 1).max()))
    ok = out['flat_exit'] == 0 and out['flat_dev_delta'] < FLAT_DDEG and out['flat_dev_omega'] < FLAT_DW
    out.update(flat_ok=bool(ok), flat_reason='ok' if ok else 'flat_drift')
    return out

# ---------------------------------------------------------------- CCT (§6.2)
def probe(pt, kappa, tcl, hstep=H0, delay=0.0):
    ss = build(pt, kappa, tcl, delay)
    rec = dict(tc=round(tcl, 6), h=hstep, trip_delay_ms=delay * 1000)
    if not ss.PFlow.converged: rec.update(res='fail', exit=-1, maxdev=float('nan'), unstable_then_fail=False, crit_gen=None); return rec
    c = ss.TDS.config; c.tf = TF + tcl + delay + TPOST; c.tstep = hstep; c.criteria = 0; c.no_tqdm = 1
    ss.TDS.run()
    t = np.array(ss.dae.ts.t); x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]; M = np.array(ss.GENROU.M.v)
    fin_rows = np.isfinite(d).all(1); d = d[fin_rows]
    devm = np.degrees(np.abs(d - ((d @ M) / M.sum())[:, None])) if len(d) else np.full((1, len(M)), np.nan)
    dev = devm.max(1)
    finished = ss.exit_code == 0 and t[-1] >= c.tf - 1e-6 and bool(fin_rows.all()) and np.isfinite(x).all()
    cross = bool(np.nanmax(dev) > LIM_DEG) if np.isfinite(dev).any() else False
    res = 'unstable' if cross else ('stable' if finished else 'fail')
    # crit_gen: COI'ye göre en büyük sapmalı makinenin barası (v1.2, §6.4); her denemede kaydedilir
    crit = int(ss.GENROU.bus.v[int(np.nanargmax(np.nanmax(devm, 0)))]) if np.isfinite(devm).any() else None
    rec.update(res=res, exit=int(ss.exit_code), maxdev=round(float(np.nanmax(dev)), 3), unstable_then_fail=bool(cross and not finished),
               crit_gen=crit)
    return rec

def probe_retry(pt, kappa, tcl, log):
    for k, (hs, dl) in enumerate(RETRY):
        r = probe(pt, kappa, tcl, hs, dl); r['attempt'] = k; log.append(r)
        if r['res'] != 'fail': return r['res']
    return 'fail'

def cct_search(pt, kappa):
    """İkili arama; başarısız deneme hiçbir yönde sınır üretmez."""
    log = []; had_fail = False
    def done(status, lo, hi):
        return dict(kappa=f'{kappa[0]}@{kappa[1]}', cct_status=status, cct_lo=lo, cct_hi=hi, had_fail=had_fail,
                    n_tds=len(log), cct_probes=log)
    r = probe_retry(pt, kappa, LO, log)
    if r == 'unstable': return done('below_range', None, LO)
    if r == 'fail': had_fail = True; return done('fail_none', None, None)
    lo, hi, ut = LO, None, HI
    r = probe_retry(pt, kappa, HI, log)
    if r == 'stable': return done('above_range', HI, None)
    if r == 'unstable': hi = HI
    else: had_fail = True
    n = 2
    while ut - lo > TOL + 1e-12 and n < MAX_PROBES:
        mid = (lo + ut) / 2; r = probe_retry(pt, kappa, mid, log); n += 1
        if r == 'stable': lo = mid
        elif r == 'unstable': hi = ut = mid
        else: had_fail = True; ut = mid
    if hi is not None and hi - lo <= TOL + 1e-12: return done('ok', lo, hi)
    return done('fail_partial', lo, hi)

def q_us(t): return None if t is None else round(t * 1e6)       # 1 µs nicemleme (B1)

def straddles(c, theta):
    """Aralık θ'yı kesin içeriyor mu: cct_lo < θ < cct_hi (iki sınır da var)."""
    return c['cct_lo'] is not None and c['cct_hi'] is not None and q_us(c['cct_lo']) < q_us(theta) < q_us(c['cct_hi'])

def refine_at(pt, kappa, c, thetas=(THETA, THETA_S)):
    """v1.2 iyileştirme (§6.3, N4): θ'yı içeren aramada tam θ'da tek doğrudan deneme (önce θ, sonra θ_s).
    Kararlı → cct_lo = θ; kararsız → cct_hi = θ; yeniden denemelerden sonra başarısız → sınır yok, had_fail."""
    c = dict(c); log = list(c['cct_probes']); n0 = len(log); done = list(c.get('refined_at_theta') or [])
    for th in thetas:
        if not straddles(c, th): continue
        r = probe_retry(pt, kappa, th, log); done.append(th)
        if r == 'stable': c['cct_lo'] = th
        elif r == 'unstable': c['cct_hi'] = th
        else: c['had_fail'] = True
    c.update(cct_probes=log, n_tds=len(log), refined_at_theta=done, refine_tds=c.get('refine_tds', 0) + len(log) - n0)
    return c

def kappa_label(c, theta):
    """y* = 1 güvenli, 0 güvensiz, None belirsiz (§6.3; v1.2: cct_hi ≤ θ → 0, 1 µs nicemleme)."""
    if c['cct_lo'] is not None and q_us(c['cct_lo']) >= q_us(theta): return 1
    if c['cct_hi'] is not None and q_us(c['cct_hi']) <= q_us(theta): return 0
    return None

def margin(c, theta):
    """(M, margin_censored). İki sınır: son aralığın orta noktası; fail_partial'da sansür 'interval'."""
    lo, hi = c['cct_lo'], c['cct_hi']
    if lo is not None and hi is not None: return (lo + hi) / 2 - theta, ('interval' if c['cct_status'] == 'fail_partial' else None)
    if lo is not None: return lo - theta, 'lower'
    if hi is not None: return hi - theta, 'upper'
    return float('nan'), None

def system_label(ys):
    if any(y == 0 for y in ys): return 0
    if all(y == 1 for y in ys): return 1
    return None

# ---------------------------------------------------------------- ölçüm ve SSE (§7–8)
def h_full(pt):
    """82 WLS kanalı + 10 jeneratör telemetrisi; bara 7 sanal ölçümü tam sıfır."""
    hh = np.r_[h(np.array(pt['th']), np.array(pt['V']), np.array(pt['u'])), pt['pg'], pt['qg']]
    hh[ZI] = 0.0
    return hh

def measure(pt, rng):
    z = h_full(pt) + rng.normal(0, SIG); z[ZI] = 0.0
    return z

def wls(z, u, x0=None, maxit=20, tol=1e-6):
    xs = np.r_[np.zeros(NB - 1), np.ones(NB)] if x0 is None else np.array(x0, float)
    zw = z[:M_WLS]
    for it in range(maxit):
        Hm = jac(xs, u); rr = zw - hx(xs, u); G = Hm.T @ (W[:, None] * Hm)
        try: dx = np.linalg.solve(G, Hm.T @ (W * rr))
        except np.linalg.LinAlgError: return dict(se_code='singular', iters=it + 1)
        xs = xs + dx
        if np.max(np.abs(dx)) < tol: break
    else: return dict(se_code='nonconv', iters=maxit)
    Hm = jac(xs, u); rr = zw - hx(xs, u); G = Hm.T @ (W[:, None] * Hm)
    Om = np.diag(1 / W) - Hm @ np.linalg.solve(G, Hm.T); dO = np.diag(Om)
    rn = np.where(dO > 1e-10, rr / np.sqrt(np.clip(dO, 1e-12, None)), 0.0)
    return dict(se_code='ok', x_hat=xs, r=rr, r_N=rn, J=float(np.sum(W * rr**2)), iters=it + 1)

J_CRIT = float(chi2.ppf(0.99, M_WLS - N_ST)); RN_CRIT = 3.0

# ---------------------------------------------------------------- siber türevler (§9)
def attack_offset(rng):
    a = np.zeros(len(KIND)); k = rng.integers(1, 4); ch = rng.choice(np.where(ATTACKABLE)[0], k, replace=False)
    a[ch] = rng.choice([-1, 1], k) * rng.uniform(10, 20, k) * SIG[ch]
    return a

def attack_stealthy(x0, u, target, rng):
    """a = h(x0 + c) − h(x0) WLS kanallarında; bara 7 sanal ölçümü Newton düzeltmesiyle korunur.
    Jeneratör telemetrisine dokunulmaz (a = 0)."""
    Hm = jac(x0, u); nt = rng.integers(1, 4); tb = rng.choice([i for i in range(NB) if i != REF], nt, replace=False)
    cols = [(i if i < REF else i - 1) for i in tb] + [NB - 1 + i for i in tb]
    c = np.zeros(N_ST); c[cols] = rng.normal(0, 1, len(cols))
    Hz = Hm[ZI]; c = c - np.linalg.pinv(Hz) @ (Hz @ c)
    for _ in range(3):
        a = hx(x0 + c, u) - hx(x0, u); a[ZI] = 0; c *= target / max(np.linalg.norm(a / SIG[:M_WLS]), 1e-12)
    for _ in range(5):
        dz = hx(x0 + c, u)[ZI] - hx(x0, u)[ZI]; c -= np.linalg.pinv(jac(x0 + c, u)[ZI]) @ dz
    aw = hx(x0 + c, u) - hx(x0, u); leak = float(np.max(np.abs(aw[ZI]) / SIG[ZI])); aw[ZI] = 0
    a = np.zeros(len(KIND)); a[:M_WLS] = aw
    return a, leak, [int(b) for b in tb]

# ---------------------------------------------------------------- dağılım ve komşular (§4–5)
def sample_dispatch(alpha, lj, rng, window=(SLACK_LO, SLACK_HI), max_tries=200):
    """PV ~ U[PV_LO, PV_HI]; slack penceresi dışındakiler yeniden örneklenir.
    Doğrusal ön süzgeç: slack ≈ ps_ref − (ΣPV − ΣPV_ref); kabul her zaman güç akışıyla."""
    ref = dict(alpha=alpha, lj=lj, pv=list((PV_LO + PV_HI) / 2)); r0 = pf_point(ref)
    if 'slack_p' not in r0: return None, 0
    n_pf = 1
    for _ in range(max_tries):
        pv = rng.uniform(PV_LO, PV_HI)
        est = r0['slack_p'] - (pv.sum() - np.sum(ref['pv']))
        if not (window[0] - 0.05 <= est <= window[1] + 0.05): continue
        pt = pf_point(dict(alpha=alpha, lj=lj, pv=pv.round(6).tolist())); n_pf += 1
        if pt['valid'] and window[0] <= pt['slack_p'] <= window[1]: return pt, n_pf
    return None, n_pf

LSTEP_MW = [2, 5, 10, 20]
def drift(anchor, rng):
    """Kayma komşusu (§5). v1.2 (N7): α ∉ [0,9; 1,2] ise yeniden örneklenir. Çekiliş sırası v1.1 ile aynıdır."""
    for _ in range(50):
        pv = np.array(anchor['pv']) + rng.normal(0, 0.01, 4)
        if np.any(pv < PV_LO) or np.any(pv > PV_HI): continue
        a = anchor['alpha'] * rng.uniform(0.98, 1.02)
        lj = (np.array(anchor['lj']) * rng.uniform(0.99, 1.01, NPQ)).round(6).tolist()
        if not (ALPHA_MIN <= a <= ALPHA_MAX): continue
        pt = pf_point(dict(alpha=a, lj=lj, pv=pv.round(6).tolist()))
        if pt['valid']: pt.update(event_type='drift', event_mw=None); return pt
    return None

def neighbours(anchor, rng, kappa_lines=()):
    """1 kayma + 3 yük basamağı + 1 N-1 (§5). Yalnız güç akışı; arızasız benzetim ayrıca yapılır."""
    out = []; base = dict(alpha=anchor['alpha'], lj=anchor['lj'], pv=anchor['pv'])
    pt = drift(anchor, rng)
    if pt is not None: out.append(pt)
    p_bus = P0 * anchor['alpha'] * np.array(anchor['lj'])
    cat = [(k, s * mw) for k in range(NPQ) for mw in LSTEP_MW for s in (-1, 1)
           if (s < 0 and mw / 100 <= 0.8 * p_bus[k]) or (s > 0 and mw / 100 <= 1.0 * p_bus[k])]
    mags = list(rng.permutation(LSTEP_MW)); got = 0
    for mw in mags:                                                # 3 yük basamağı, farklı büyüklükler
        if got == 3: break
        opts = [c for c in cat if abs(c[1]) == mw]; rng.shuffle(opts)
        for k, dmw in opts:
            pt = pf_point(dict(base, lstep=(int(k), dmw / 100)))
            if pt['valid']:
                pt.update(event_type='loadstep', event_bus=int(PQ_BUS[k]), event_mw=dmw, event_rel=float(dmw / 100 / p_bus[k]))
                out.append(pt); got += 1; break
    for k in rng.permutation(N1_LINES):                            # N-1 (G = 0)
        pt = pf_point(dict(base, uline=int(k)))
        if pt['valid']:
            pt.update(event_type='n1', event_branch=LINE_IDX[k], G=0, G_reason='topology_out_of_scope',
                      kappa_incompatible=LINE_IDX[k] in kappa_lines)
            out.append(pt); break
    return out

# ---------------------------------------------------------------- özellik şeması (§10, T7; v1.2 B3)
# İzin ve yasak listeleri koddan bağımsız, elle yazılmış feature_schema.json'dan okunur. Dışa aktarıcının sütun
# listesi (EXPORT_FEATURES) ayrıca elle yazılmıştır; T7 ikisini karşılaştırır.
SCHEMA_PATH = os.path.normpath(os.path.join(HERE, '..', 'feature_schema.json'))
def load_schema(path=SCHEMA_PATH):
    raw = open(path, 'rb').read(); s = json.loads(raw)
    return dict(allow=list(s['allow']), forbid=sorted({n for v in s['forbid'].values() for n in v}), sha=hashlib.sha256(raw).hexdigest())

EXPORT_FEATURES = ['topology_id', 'kappa_id', 'z', 'sigma', 'mask_avail', 'channel_meta', 'x_hat', 'r', 'r_N', 'J', 'iters', 'se_code']

def export_features(rows, path):
    """Model girdi dosyası: yalnız EXPORT_FEATURES sütunları. Yazılan dosyanın sütun adlarını döndürür."""
    np.savez_compressed(path, **{k: np.array([r.get(k) for r in rows], dtype=object) for k in EXPORT_FEATURES})
    with np.load(path, allow_pickle=True) as f: return list(f.files)

def t7_check(columns, schema):
    """T7: sütunlar izin listesiyle birebir aynı; yasak ad yok; şemanın kendisi yasak ad içermiyor."""
    bad_cols = sorted(set(columns) & set(schema['forbid'])); bad_schema = sorted(set(schema['allow']) & set(schema['forbid']))
    ok = sorted(columns) == sorted(schema['allow']) and len(columns) == len(set(columns)) and not bad_cols and not bad_schema
    return dict(pass_=bool(ok), forbidden_in_columns=bad_cols, forbidden_in_schema=bad_schema,
                missing=sorted(set(schema['allow']) - set(columns)), extra=sorted(set(columns) - set(schema['allow'])))

def content_check(recs):
    """T7 içerik sınaması (v1.2): z = z_clean + a; gürültülü kayıtta x_hat ≠ x_true."""
    zbad = sum(not np.array_equal(r['z'], r['z_clean'] + r['a']) for r in recs)
    xbad = sum('x_hat' in r and np.array_equal(r['x_hat'], r['x_true']) for r in recs)
    return dict(pass_=zbad == 0 and xbad == 0, z_mismatch=int(zbad), x_hat_equals_true=int(xbad), n=len(recs))

# ---------------------------------------------------------------- köken ve ham kayıtlar (§12 T13/T15, §13.2)
def file_sha(path): return hashlib.sha256(open(path, 'rb').read()).hexdigest()
def code_version(files):
    """generator_version: dosyaların sabit sırayla birleştirilmiş içeriğinin SHA-256'sı."""
    hs = hashlib.sha256()
    for f in files: hs.update(open(os.path.join(HERE, f), 'rb').read())
    return hs.hexdigest()

def jsonl_append(path, obj):
    with open(path, 'a', encoding='utf-8') as fo: fo.write(json.dumps(obj, default=_jdef) + '\n')
def _jdef(o):
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return str(o)

def t15_job(args):
    """T15 tek denetim: (anahtar, nokta, κ, süre, yedek süre, beklenen). Başarısızsa bir kez yedek süreyle."""
    key, pt, kap, tcl, alt, expect = args; out = []
    for t in ([tcl] + ([alt] if alt is not None else [])):
        r = probe(pt, kap, t); out.append(r)
        if r['res'] != 'fail': break
    return dict(key=key, expect=expect, probes=out)

def t15_plan(searches, rng, n_ok=20):
    """searches: [(anahtar, nokta, κ, c)]. 20 rastgele ok arama + bütün unstable_then_fail aramaları; arama başına 4 denetim."""
    ok = [s for s in searches if s[3]['cct_status'] == 'ok']
    utf = [s for s in searches if any(q.get('unstable_then_fail') for q in s[3]['cct_probes'])]
    pick = [ok[k] for k in rng.choice(len(ok), min(n_ok, len(ok)), replace=False)] if ok else []
    pk = {s[0] for s in pick}; sel = pick + [s for s in utf if s[0] not in pk]; jobs = []
    for key, pt, kap, c in sel:
        if c['cct_lo'] is None or c['cct_hi'] is None: continue
        lo, hi = c['cct_lo'], c['cct_hi']; rr = rng.uniform(hi, HI, 5)
        jobs += [(key, pt, kap, lo - 0.010, None, 'stable'), (key, pt, kap, min(hi + 0.010, HI), rr[0], 'unstable'),
                 (key, pt, kap, rr[1], rr[2], 'unstable'), (key, pt, kap, rr[3], rr[4], 'unstable')]
    return jobs

def t15_summary(rows):
    """Ham T15 satırlarından sonuç (ayrı denetim betiği de aynı kuralı uygular)."""
    incons = [r for r in rows if r['probes'][-1]['res'] not in ('fail', r['expect'])]
    comp = {}
    for r in rows: comp.setdefault(r['key'], []).append(r['probes'][-1]['res'] != 'fail')
    return dict(checks=len(rows), inconsistencies=len(incons), complete_searches=sum(all(v) for v in comp.values()),
                unresolved_fail=sum(r['probes'][-1]['res'] == 'fail' for r in rows), n_tds=sum(len(r['probes']) for r in rows))

# ---------------------------------------------------------------- bölme (§11)
def split_assignment(seed=20261031):
    """60 yük seviyesi; α bandı başına 20, band içinde tekdüze; band başına 12/3/2/3 grup."""
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(0,)))
    groups = []; gid = 0
    for b, (lo, hi) in enumerate(ALPHA_BANDS):
        lab = ['train'] * 12 + ['val'] * 3 + ['cal'] * 2 + ['test'] * 3; rng.shuffle(lab)
        for j in range(20):
            groups.append(dict(group_id=gid, band=b, alpha=float(rng.uniform(lo, hi)),
                               lj=rng.uniform(1 - LJ, 1 + LJ, NPQ).round(6).tolist(), split=lab[j])); gid += 1
    return groups
