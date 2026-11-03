# IEEE39 üretim çekirdeği (VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md; sistemden bağımsız kurallar dondurulmuş v1.3'ten).
# Kaynak: gen_core.py (SHA 2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829) kopyalanıp uyarlandı;
# IEEE14 çekirdeği değiştirilmez. Uyarlananlar: vaka ve Toggler_1 (§2), işletme noktası ve olaylar (§3–4),
# 4 κ ve birincil etiket (§5), ölçüm modeli (§6), şema (§8), bölme (§9), κ başına T15 (§10.2).
# Vaka dosyasına yazılmaz.
import os, json, andes, numpy as np, hashlib
from scipy.stats import chi2
andes.config_logger(stream_level=50)
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE_CORE_SHA = '2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829'

CASE = andes.get_case('ieee39/ieee39_full.xlsx')
CASE_SHA = hashlib.sha256(open(CASE, 'rb').read()).hexdigest()
CASE_SHA_EXPECTED = '9c2048dc94201ee48ffe816de65d53831fa1f4b0e7fdf32f24c50f1017edcfe5'
assert CASE_SHA == CASE_SHA_EXPECTED, 'vaka dosyası değişmiş'
CASE_EVENT_OFF = 'Toggler_1'                 # vakadaki t = 12 s GENROU_1 açma olayı; bellekte kapatılır (§2)

# §3 işletme noktası
ALPHA_MIN, ALPHA_MAX = 0.80, 1.05
ALPHA_BANDS = [(0.80, 0.883), (0.883, 0.967), (0.967, 1.05)]
LJ = 0.05                                    # bara başına ±%5
PV_FRAC = (0.55, 1.00)                       # × vaka pmax
SLACK_LO, SLACK_HI = 3.0, 9.0
LOSS_PREFILTER = 1.01                        # ön süzgeç: slack ≈ ΣP_yük × 1,01 − ΣP_PV
VLO, VHI = 0.90, 1.10
Q_LIMIT_SOURCE = 'ANDES ieee39 varyantı (ieee39_full.xlsx PV qmax/qmin)'
FLAT_T, FLAT_DDEG, FLAT_DW = 5.0, 0.1, 1e-4
LIMITER_MODELS = ('TGOV1N', 'IEEEX1', 'IEEEST')
LIMITER_REJECT = 'TGOV1N.'                   # bu modelde değişiklik → ret; ötekiler limiter_warnings

# §5 κ ve CCT (arama kuralları v1.3 §6.2 ile aynı)
KAPPA = [('Line_4', 2), ('Line_11', 6), ('Line_17', 10), ('Line_30', 25)]
KAPPA_IDS = [f'{l}@{b}' for l, b in KAPPA]
P_CRIT = {'Line_4@2': 30, 'Line_11@6': 31, 'Line_17@10': 32, 'Line_30@25': 37}   # §5.4 kural 2
S_STAR_PROVISIONAL = ['Line_11@6', 'Line_30@25']                                 # §5.3 geçici; pilotta bağlayıcı seçim
TF, TPOST, XF = 1.0, 5.0, 0.001
LO, HI, TOL = 0.020, 0.500, 0.005
LIM_DEG = 180.0
H0 = 1 / 120
RETRY = [(1 / 120, 0.0), (1 / 480, 0.0), (1 / 120, 0.001)]   # (adım, hat açma gecikmesi)
MAX_PROBES = 25
THETA, THETA_S = 0.250, 0.200
SPLIT_SEED = 20261104
SPLIT_FILE = os.path.normpath(os.path.join(HERE, '..', 'on_kayit', 'split_assignment_ieee39.json'))
SPLIT_SHA = '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17'   # ön kayıt 2 Kasım 00:51:31 (CRLF)

# ---------------------------------------------------------------- ağ ve ölçüm modeli (§6)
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
NPQ = len(P0); NPV = len(PV_BUS)
PMAX = np.array(_net.PV.pmax.v, float)
PV_LO, PV_HI = PV_FRAC[0] * PMAX, PV_FRAC[1] * PMAX
GEN_BUS = [int(_net.Slack.bus.v[0])] + [int(b) for b in _net.PV.bus.v]          # telemetri sırası: 39, 30 … 38
assert (NB, NL, NPQ, NPV) == (39, 46, 19, 9) and GEN_BUS == [39, 30, 31, 32, 33, 34, 35, 36, 37, 38]

def h(th, V, u):
    """[V(39), P(39), Q(39), Pf(46), Qf(46)], ANDES Line kurallarıyla; u = dal durumu."""
    d = th[F] - th[T] - PHI; it = 1 / TAP
    Pf = u * (V[F]**2 * GHK * it**2 - V[F] * V[T] * (GHK * np.cos(d) + BHK * np.sin(d)) * it)
    Qf = u * (-V[F]**2 * (BH + BHK) * it**2 - V[F] * V[T] * (GHK * np.sin(d) - BHK * np.cos(d)) * it)
    Pt = u * (V[T]**2 * GHK - V[F] * V[T] * (GHK * np.cos(d) - BHK * np.sin(d)) * it)
    Qt = u * (-V[T]**2 * (BH + BHK) + V[F] * V[T] * (GHK * np.sin(d) + BHK * np.cos(d)) * it)
    P = np.zeros(NB); Q = np.zeros(NB)
    np.add.at(P, F, Pf); np.add.at(P, T, Pt); np.add.at(Q, F, Qf); np.add.at(Q, T, Qt)
    np.add.at(P, SH_BUS, V[SH_BUS]**2 * SH_G); np.add.at(Q, SH_BUS, -V[SH_BUS]**2 * SH_B)
    return np.r_[V, P, Q, Pf, Qf]

M_WLS = 3 * NB + 2 * NL                      # 209
N_ST = 2 * NB - 1                            # 77
KIND = np.array(['V'] * NB + ['P'] * NB + ['Q'] * NB + ['Pf'] * NL + ['Qf'] * NL + ['Pg'] * 10 + ['Qg'] * 10)
SIG_OF = {'V': 0.01, 'P': 0.02, 'Q': 0.03, 'Pf': 0.02, 'Qf': 0.03, 'Pg': 0.02, 'Qg': 0.03}   # IEEE14 taslak σ (A6)
SIG = np.array([SIG_OF[k] for k in KIND])
# sıfır enjeksiyonlu baralar: yükü ve jeneratörü olmayanlar (bara 5'te yalnız şönt; h şöntü ağ modeline katar)
ZI_BUSES = sorted(int(b) for b in _net.Bus.idx.v if b not in set(_net.PQ.bus.v) and b not in set(GEN_BUS))
assert ZI_BUSES == [1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22], ZI_BUSES
ZI = np.r_[[NB + BIDX[b] for b in ZI_BUSES], [2 * NB + BIDX[b] for b in ZI_BUSES]]; SIG[ZI] = 1e-4
ATTACKABLE = np.ones(len(KIND), bool); ATTACKABLE[ZI] = False
W = 1 / SIG[:M_WLS]**2
RTU = np.r_[np.arange(NB), np.arange(NB), np.arange(NB), F, F, [REF], PV_BUS, [REF], PV_BUS]
assert len(KIND) == 229 and M_WLS == 209 and N_ST == 77

def unpack(xs): return np.insert(xs[:NB - 1], REF, 0.0), xs[NB - 1:]
def pack(th, V): return np.r_[np.delete(th - th[REF], REF), V]
def hx(xs, u): th, V = unpack(xs); return h(th, V, u)
def jac(xs, u, eps=1e-6):
    J = np.empty((M_WLS, N_ST))
    for k in range(N_ST):
        e = np.zeros(N_ST); e[k] = eps; J[:, k] = (hx(xs + e, u) - hx(xs - e, u)) / (2 * eps)
    return J

def connected(skip):
    skip = set(skip) if isinstance(skip, (set, list, tuple)) else {skip}
    adj = {i: set() for i in range(NB)}
    for k in range(NL):
        if k not in skip: adj[F[k]].add(T[k]); adj[T[k]].add(F[k])
    seen = {0}; st = [0]
    while st:
        a = st.pop()
        for b in adj[a] - seen: seen.add(b); st.append(b)
    return len(seen) == NB
N1_LINES = [k for k in range(NL) if connected(k)]           # 35 dal (§4)
assert len(N1_LINES) == 35

# ---------------------------------------------------------------- işletme noktası (§3)
def build(pt, kappa=None, tcl=None, delay=0.0):
    ss = andes.load(CASE, no_output=True, default_config=True, setup=False, config_option=['PV.pv2pq=1'], autogen_stale=False)
    if kappa is not None:
        line, fbus = kappa
        ss.add('Fault', dict(idx='F1', name='F1', bus=fbus, tf=TF, tc=TF + tcl, xf=XF, rf=0.0))
        ss.add('Toggle', dict(idx='T1', name='T1', model='Line', dev=line, t=TF + tcl + delay))
    ss.setup()
    ss.Toggle.set_status(CASE_EVENT_OFF, 0)
    p, q = load_pq(pt)
    for i, ix in enumerate(ss.PQ.idx.v): ss.PQ.set('p0', ix, p[i], attr='v'); ss.PQ.set('q0', ix, q[i], attr='v')
    for i, ix in enumerate(ss.PV.idx.v): ss.PV.set('p0', ix, pt['pv'][i], attr='v')
    if pt.get('uline') is not None: ss.Line.set_status(LINE_IDX[pt['uline']], 0)
    ss.PFlow.run()
    return ss

def load_pq(pt):
    if pt.get('p_abs') is not None: return np.array(pt['p_abs'], float), np.array(pt['q_abs'], float)   # B-A1: fizibilite noktası aynen
    p = P0 * pt['alpha'] * np.asarray(pt['lj']); q = Q0 * pt['alpha'] * np.asarray(pt['lj'])
    if pt.get('lstep') is not None:
        k, dp = pt['lstep']; q[k] += dp * Q0[k] / P0[k]; p[k] += dp
    return p, q

def pf_point(pt):
    """Güç akışı ve statik geçerlilik (§3). Dönen sözlük `pt`'yi genişletir."""
    ss = build(pt); out = dict(pt)
    if not ss.PFlow.converged: out.update(valid=False, reason='pf_nonconv'); return out
    th = np.array(ss.Bus.a.v); V = np.array(ss.Bus.v.v); u = np.ones(NL)
    if pt.get('uline') is not None: u[pt['uline']] = 0.0
    qg = np.array(ss.PV.get('q', ss.PV.idx.v)); ps = float(ss.Slack.get('p', ss.Slack.idx.v)[0]); qs = float(ss.Slack.get('q', ss.Slack.idx.v)[0])
    qmax, qmin = np.array(ss.PV.qmax.v), np.array(ss.PV.qmin.v)
    conv = [int(i) for i in np.where(np.abs(V[PV_BUS] - np.array(ss.PV.v0.v)) > 1e-4)[0]]
    out.update(th=(th - th[REF]).tolist(), V=V.tolist(), u=u.tolist(), pg=[ps] + list(pt['pv']), qg=[qs] + qg.tolist(),
               slack_p=ps, slack_q=qs, vmin=float(V.min()), vmax=float(V.max()), pv2pq=conv,
               q_resid_viol=bool(np.any(qg > qmax + 1e-4) | np.any(qg < qmin - 1e-4)))
    # T1: kendi h(x)'imiz ANDES PF enjeksiyonlarını üretiyor mu (bara 31 ve 39'da yük + jeneratör)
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
    """§3 geçerlilik: dinamik başlatma, sınırlayıcı değişikliği tespiti, 5 s arızasız benzetim (1 TDS)."""
    ss = build(pt); out = {}
    if not ss.PFlow.converged: return dict(flat_ok=False, flat_reason='pf_nonconv')
    before = _limiter_snapshot(ss); ss.TDS.config.tf = FLAT_T; ss.TDS.config.tstep = H0
    ss.TDS.config.criteria = 0; ss.TDS.config.no_tqdm = 1; ss.TDS.init()
    after = _limiter_snapshot(ss)
    changed = {f'{m}.{k}': int(np.sum(~np.isclose(before[(m, k)], after[(m, k)]))) for (m, k) in before
               if not np.allclose(before[(m, k)], after[(m, k)])}
    out['limiter_changes'] = changed
    if any(k.startswith(LIMITER_REJECT) for k in changed): out.update(flat_ok=False, flat_reason='tgov_adjust'); return out
    ss.TDS.run()
    x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]; w = x[:, ss.GENROU.omega.a]
    out.update(flat_exit=int(ss.exit_code), flat_dev_delta=float(np.degrees(np.abs(d - d[0]).max())), flat_dev_omega=float(np.abs(w - 1).max()))
    ok = out['flat_exit'] == 0 and out['flat_dev_delta'] < FLAT_DDEG and out['flat_dev_omega'] < FLAT_DW
    out.update(flat_ok=bool(ok), flat_reason='ok' if ok else 'flat_drift')
    return out

# ---------------------------------------------------------------- A10 oturma doğrulaması (§4; v1.3 §5)
SETTLE_T, SETTLE_WIN, SETTLE_DDEG, SETTLE_DW = 20.0, 2.0, 0.1, 1e-4

def build_event(parent, ev):
    """Ebeveyn noktası + t = 1 s'de olay (N-1: dal açma; yük basamağı: PQ sabit empedansına ekleme)."""
    ss = andes.load(CASE, no_output=True, default_config=True, setup=False, config_option=['PV.pv2pq=1'], autogen_stale=False)
    if ev['type'] == 'n1':
        ss.add('Toggle', dict(idx='T1', name='T1', model='Line', dev=ev['branch'], t=1.0))
    elif ev['type'] == 'loadstep':                   # D1 (A10 düzeltmesi): olay ANDES Alter ile, aynı koşuda, t = 1 s anahtarlama zamanında
        for nm, src in (('AL_R', 'Req'), ('AL_X', 'Xeq')):   # tutar PF sonrası (settle_run) yazılır; Req/Xeq: TDS'de sabit empedans
            ss.add('Alter', dict(idx=nm, name=nm, model='PQ', dev=_net.PQ.idx.v[ev['pq']], src=src, attr='v', method='+', amount=0.0, t=1.0))
    ss.setup()
    ss.Toggle.set_status(CASE_EVENT_OFF, 0)
    p, q = load_pq(parent)
    for i, ix in enumerate(ss.PQ.idx.v): ss.PQ.set('p0', ix, p[i], attr='v'); ss.PQ.set('q0', ix, q[i], attr='v')
    for i, ix in enumerate(ss.PV.idx.v): ss.PV.set('p0', ix, parent['pv'][i], attr='v')
    if parent.get('uline') is not None: ss.Line.set_status(LINE_IDX[parent['uline']], 0)
    ss.PFlow.run()
    return ss

def settle_run(key, parent, ev):
    """20 s olay benzetimi. Oturdu: çıkış 0, sonlu, son 2 s'de COI'ye göre açılar < 0,1° ve ω < 1e-4 değişir (1 TDS).
    A10 düzeltmesi (sözleşme §4.1, D1): yük basamağı artık tek koşuda ANDES `Alter` ile uygulanır.
    Eski yol (ilk parça tf = 1,0, ikinci parça sonra) 120 adımda t = 0,9999999999999989'a ulaşıyor, ANDES son adımı 1,1e-15 s ile
    atmaya çalışıyor, Newton yakınsamıyordu (olay hiç uygulanmıyordu). Seçim gerekçesi: ızgara hizalama yolu ANDES'in `min(h, tf − t)`
    kuralını yeniden kurmayı gerektirir ve kayan noktalı t birikimine bağımlıdır; `Alter` ise anahtarlama zamanı (switch_times) mekanizmasını
    kullanır, bu mekanizma N-1 `Toggle` yolunda ve CCT'deki t_f = 1,0 arızasında (Fault) zaten kanıtlanmıştır: adım olay zamanına tam kırpılır
    (t == 1,0 birebir; ANDES ±1e-4 s komşu kesme noktaları da ekler), olay o noktada uygulanır, sonra h = 1/120 sürer. Olay Req/Xeq üzerinden uygulanır (p0 üzerinden değil; v1.3 §5 ile aynı:
    TDS'de PQ sabit empedans). Etki: Req += ΔP/V0², Xeq += ΔQ/V0² (eski satırların aynısı)."""
    ss = build_event(parent, ev)
    if not ss.PFlow.converged: return dict(key=key, settled=False, reason='pf_nonconv', n_tds=0)
    c = ss.TDS.config; c.tf = SETTLE_T; c.tstep = H0; c.criteria = 0; c.no_tqdm = 1
    evrec = None
    if ev['type'] == 'loadstep':
        k = ev['pq']; v0 = float(ss.Bus.v.v[int(PQ_BUS[k])])
        dp = ev['mw'] / 100; dq = dp * Q0[k] / P0[k]
        ss.Alter.set('amount', 'AL_R', dp / v0**2); ss.Alter.set('amount', 'AL_X', dq / v0**2)
        evrec = dict(pq=int(k), v0=v0, d_req=float(dp / v0**2), d_xeq=float(dq / v0**2))
        _cb = ss.Alter.t.callback
        def _hook(is_time):                          # olayın uygulandığı gerçek DAE zamanı ve Req/Xeq önce-sonra (kod gate: t = 1,0 ızgara noktası)
            if bool(np.any(is_time)) and 't_apply' not in evrec:
                evrec.update(t_apply=float(ss.dae.t), req_before=float(ss.PQ.Req.v[k]), xeq_before=float(ss.PQ.Xeq.v[k]))
            r = _cb(is_time)
            if 'req_before' in evrec and 'req_after' not in evrec: evrec.update(req_after=float(ss.PQ.Req.v[k]), xeq_after=float(ss.PQ.Xeq.v[k]))
            return r
        ss.Alter.t.callback = _hook
    ss.TDS.init(); ss.TDS.run()
    t = np.array(ss.dae.ts.t); x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]; w = x[:, ss.GENROU.omega.a]; M = np.array(ss.GENROU.M.v)
    fin = bool(np.isfinite(x).all()) and t[-1] >= SETTLE_T - 1e-6
    rel = np.degrees(d - ((d @ M) / M.sum())[:, None]); win = t >= SETTLE_T - SETTLE_WIN
    ddeg = float(np.abs(rel[win] - rel[-1]).max()) if fin else float('nan'); dw = float(np.abs(w[win] - w[-1]).max()) if fin else float('nan')
    ok = fin and ss.exit_code == 0 and ddeg < SETTLE_DDEG and dw < SETTLE_DW
    pre = t < 1.0                                    # olay etkisi: olay öncesine göre açı ve ω değişimi (olayın etkisiz olmadığını gösterir)
    eff_deg = float(np.abs(rel[-1] - rel[pre][-1]).max()) if fin and pre.any() else float('nan')
    eff_w = float(np.abs(w[-1] - w[pre][-1]).max()) if fin and pre.any() else float('nan')
    out = dict(key=key, event=ev, settled=bool(ok), finished=bool(fin and ss.exit_code == 0), effect_deg=eff_deg, effect_w=eff_w,
               exit=int(ss.exit_code), win_ddeg=ddeg, win_dw=dw,
               w_end=float(w[-1].mean()) if fin else float('nan'), max_rel_deg=float(np.abs(rel).max()) if fin else float('nan'), n_tds=1)
    if evrec is not None:                            # olay-zamanı kanıtı (yalnız rapor; geçme ölçütüne girmez): Req değişiminin ilk zaman indeksi
        i1 = np.flatnonzero(t == 1.0); dt = np.diff(t)
        evrec.update(event_index_last_pre=int(i1[0]) if len(i1) == 1 else None,           # t == 1,0 örneği (olaydan önceki son örnek)
                     event_index_first_post=int(i1[0]) + 1 if len(i1) == 1 and i1[0] + 1 < len(t) else None,   # Req'in yeni değerle koştuğu ilk adım
                     t_first_post=float(t[i1[0] + 1]) if len(i1) == 1 and i1[0] + 1 < len(t) else None,
                     min_dt=float(dt.min()) if len(dt) else None, n_steps=int(len(t)))
        evrec['req_changed'] = bool('req_after' in evrec and abs(evrec['req_after'] - evrec['req_before'] - evrec['d_req']) <= 1e-12 * max(1.0, abs(evrec['req_after'])))
        # sözleşme yorumu: 'Req değişiminin ilk zaman indeksi t = 1,0 ızgara noktasında' = t == 1,0 örneği tam ve ondan sonraki ilk örnek olay sonrası. ANDES switch_times her olayın ±1e-4 s komşusunu da adım kesme noktası yapar: t = 1,0 örneği tam, ilk sonraki örnek 1,0001 s'dir
        evrec['xeq_changed'] = bool('xeq_after' in evrec and abs(evrec['xeq_after'] - evrec['xeq_before'] - evrec['d_xeq']) <= 1e-12 * max(1.0, abs(evrec['xeq_after'])))
        evrec['event_on_grid'] = bool(evrec.get('t_apply') == 1.0 and evrec['event_index_first_post'] is not None
                                      and 0.0 < evrec['t_first_post'] - 1.0 <= H0 + 1e-9 and evrec['req_changed'] and evrec['xeq_changed'])
        out['event_check'] = evrec
    return out

# ---------------------------------------------------------------- CCT (v1.3 §6.2, κ başına)
def probe(pt, kappa, tcl, hstep=H0, delay=0.0):
    ss = build(pt, kappa, tcl, delay)
    rec = dict(tc=round(tcl, 6), h=hstep, trip_delay_ms=delay * 1000)
    if not ss.PFlow.converged: rec.update(res='fail', exit=-1, maxdev=float('nan'), unstable_then_fail=False, crit_gen=None, v_fault=None); return rec
    c = ss.TDS.config; c.tf = TF + tcl + delay + TPOST; c.tstep = hstep; c.criteria = 0; c.no_tqdm = 1
    ss.TDS.run()
    t = np.array(ss.dae.ts.t); x = np.array(ss.dae.ts.x); d = x[:, ss.GENROU.delta.a]; M = np.array(ss.GENROU.M.v)
    fin_rows = np.isfinite(d).all(1); d = d[fin_rows]
    devm = np.degrees(np.abs(d - ((d @ M) / M.sum())[:, None])) if len(d) else np.full((1, len(M)), np.nan)
    dev = devm.max(1)
    finished = ss.exit_code == 0 and t[-1] >= c.tf - 1e-6 and bool(fin_rows.all()) and np.isfinite(x).all()
    cross = bool(np.nanmax(dev) > LIM_DEG) if np.isfinite(dev).any() else False
    res = 'unstable' if cross else ('stable' if finished else 'fail')
    crit = int(ss.GENROU.bus.v[int(np.nanargmax(np.nanmax(devm, 0)))]) if np.isfinite(devm).any() else None
    # arıza süresince arıza barası gerilimi (§5.1: her denemede ölçülüp kaydedilir)
    y = np.array(ss.dae.ts.y); w = (t > TF + 0.01) & (t < TF + tcl - 0.01)
    vf = float(np.nanmean(y[w, ss.Bus.v.a[list(ss.Bus.idx.v).index(kappa[1])]])) if w.any() else None
    rec.update(res=res, exit=int(ss.exit_code), maxdev=round(float(np.nanmax(dev)), 3), unstable_then_fail=bool(cross and not finished),
               crit_gen=crit, v_fault=None if vf is None else round(vf, 4))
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

def q_us(t): return None if t is None else round(t * 1e6)       # 1 µs nicemleme

def straddles(c, theta):
    return c['cct_lo'] is not None and c['cct_hi'] is not None and q_us(c['cct_lo']) < q_us(theta) < q_us(c['cct_hi'])

def refine_at(pt, kappa, c, thetas=(THETA, THETA_S)):
    """θ'yı içeren aramada tam θ'da tek doğrudan deneme (önce θ, sonra θ_s)."""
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
    """y* = 1 güvenli, 0 güvensiz, None belirsiz (v1.3 §6.3)."""
    if c['cct_lo'] is not None and q_us(c['cct_lo']) >= q_us(theta): return 1
    if c['cct_hi'] is not None and q_us(c['cct_hi']) <= q_us(theta): return 0
    return None

def margin(c, theta):
    lo, hi = c['cct_lo'], c['cct_hi']
    if lo is not None and hi is not None: return (lo + hi) / 2 - theta, ('interval' if c['cct_status'] == 'fail_partial' else None)
    if lo is not None: return lo - theta, 'lower'
    if hi is not None: return hi - theta, 'upper'
    return float('nan'), None

def system_label(ys):
    """Birleşik etiket (§5.2): bir κ güvensizse 0; hepsi güvenliyse 1; aksi hâlde belirsiz."""
    if any(y == 0 for y in ys): return 0
    if all(y == 1 for y in ys): return 1
    return None

def crit_fail(c, theta=THETA):
    """Çözücü kaynaklı belirsizlik (§10.3): fail_none ya da θ'yı belirleyemeyen fail_partial."""
    return c['cct_status'] == 'fail_none' or (c['cct_status'] == 'fail_partial' and kappa_label(c, theta) is None)

def primary_label(cs, s_star, theta=THETA):
    """cs: {κ: arama sonucu ya da 'incompatible'}. (y_prim, M_prim, prim_incompatible)."""
    if any(cs.get(k) == 'incompatible' for k in s_star): return None, float('nan'), True
    ys = [kappa_label(cs[k], theta) for k in s_star]; ms = [margin(cs[k], theta)[0] for k in s_star]
    return system_label(ys), (float(np.nanmin(ms)) if np.isfinite(ms).any() else float('nan')), False

# ---------------------------------------------------------------- ölçüm ve SSE (v1.3 §8)
def h_full(pt):
    """209 WLS kanalı + 20 jeneratör telemetrisi; 12 sıfır enjeksiyonlu baranın sanal ölçümü tam sıfır."""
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

def gain_diagnostics(pt):
    """B-A2: gözlemlenebilirlik (rank) ve kazanç matrisinin koşul sayısı, gerçek durumda."""
    u = np.array(pt['u']); Hm = jac(pack(np.array(pt['th']), np.array(pt['V'])), u); G = Hm.T @ (W[:, None] * Hm)
    sv = np.linalg.svd(Hm * np.sqrt(W)[:, None], compute_uv=False)
    return dict(rank_H=int(np.linalg.matrix_rank(Hm)), n_state=N_ST, cond_G=float(np.linalg.cond(G)),
                sv_min=float(sv[-1]), sv_max=float(sv[0]))

J_CRIT = float(chi2.ppf(0.99, M_WLS - N_ST)); RN_CRIT = 3.0

# ---------------------------------------------------------------- siber türevler (v1.3 §9)
def attack_offset(rng):
    a = np.zeros(len(KIND)); k = rng.integers(1, 4); ch = rng.choice(np.where(ATTACKABLE)[0], k, replace=False)
    a[ch] = rng.choice([-1, 1], k) * rng.uniform(10, 20, k) * SIG[ch]
    return a

def attack_stealthy(x0, u, target, rng):
    """a = h(x0 + c) − h(x0) WLS kanallarında; sanal ölçümler Newton düzeltmesiyle korunur. Telemetriye dokunulmaz."""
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

# ---------------------------------------------------------------- dağılım ve komşular (§3–4)
def sample_dispatch(alpha, lj, rng, window=(SLACK_LO, SLACK_HI), max_draws=2000, max_pf=40):
    """PV ~ U[0,55; 1,00] × pmax. Ön süzgeç (fizibilite kuralı): ΣP_yük × 1,01 − ΣP_PV pencerede; kabul güç akışıyla.
    Ön süzgeç ucuz olduğu için çekiliş sınırı 2000, güç akışı sınırı 40."""
    load = float(np.sum(P0 * alpha * np.asarray(lj))); n_pf = 0
    for _ in range(max_draws):
        pv = rng.uniform(PV_LO, PV_HI)
        est = load * LOSS_PREFILTER - pv.sum()
        if not (window[0] <= est <= window[1]): continue
        pt = pf_point(dict(alpha=alpha, lj=lj, pv=pv.round(6).tolist())); n_pf += 1
        if pt['valid'] and window[0] <= pt['slack_p'] <= window[1]: return pt, n_pf
        if n_pf >= max_pf: break
    return None, n_pf

LSTEP_MW = [10, 25, 50, 100]
PV_DRIFT_SD = 0.05
def drift(anchor, rng):
    """Kayma komşusu (§4): PV + N(0; 0,05) (aralık dışı → yeniden), α × U[0,98; 1,02] (aralık dışı → yeniden), bara × U[0,99; 1,01]."""
    for _ in range(50):
        pv = np.array(anchor['pv']) + rng.normal(0, PV_DRIFT_SD, NPV)
        if np.any(pv < PV_LO) or np.any(pv > PV_HI): continue
        a = anchor['alpha'] * rng.uniform(0.98, 1.02)
        lj = (np.array(anchor['lj']) * rng.uniform(0.99, 1.01, NPQ)).round(6).tolist()
        if not (ALPHA_MIN <= a <= ALPHA_MAX): continue
        pt = pf_point(dict(alpha=a, lj=lj, pv=pv.round(6).tolist()))
        if pt['valid']: pt.update(event_type='drift', event_mw=None); return pt
    return None

def neighbours(anchor, rng, kappa_lines=()):
    """1 kayma + 3 yük basamağı + 1 N-1 (§4). Yalnız güç akışı. kappa_incompatible: açık dalın κ'ları (liste)."""
    out = []; base = dict(alpha=anchor['alpha'], lj=anchor['lj'], pv=anchor['pv'])
    pt = drift(anchor, rng)
    if pt is not None: out.append(pt)
    p_bus = P0 * anchor['alpha'] * np.array(anchor['lj'])
    cat = [(k, s * mw) for k in range(NPQ) for mw in LSTEP_MW for s in (-1, 1)
           if (s < 0 and mw / 100 <= 0.8 * p_bus[k]) or (s > 0 and mw / 100 <= 1.0 * p_bus[k])]
    mags = list(rng.permutation(LSTEP_MW)); got = 0
    for mw in mags:
        if got == 3: break
        opts = [c for c in cat if abs(c[1]) == mw]; rng.shuffle(opts)
        for k, dmw in opts:
            pt = pf_point(dict(base, lstep=(int(k), dmw / 100)))
            if pt['valid']:
                pt.update(event_type='loadstep', event_bus=int(_net.PQ.bus.v[k]), event_mw=dmw, event_rel=float(dmw / 100 / p_bus[k]))
                out.append(pt); got += 1; break
    for k in rng.permutation(N1_LINES):                            # N-1 (G = 0)
        pt = pf_point(dict(base, uline=int(k)))
        if pt['valid']:
            # κ uyumsuz: κ dalı zaten açık ya da κ temizlemesi açık dalla birlikte ada oluşturur (v1.3 §6.1: temizleme sonrası bağlı ağ)
            pt.update(event_type='n1', event_branch=LINE_IDX[k], G=0, G_reason='topology_out_of_scope',
                      kappa_incompatible=[f'{l}@{b}' for l, b in KAPPA if l in kappa_lines
                                          and (l == LINE_IDX[k] or not connected({int(k), LINE_IDX.index(l)}))])
            out.append(pt); break
    return out

# ---------------------------------------------------------------- özellik şeması (§8, T7)
SCHEMA_PATH = os.path.normpath(os.path.join(HERE, '..', 'feature_schema_ieee39.json'))
def load_schema(path=SCHEMA_PATH):
    raw = open(path, 'rb').read(); s = json.loads(raw)
    return dict(allow=list(s['allow']), allow_primary=list(s['allow_primary']), allow_secondary=list(s['allow_secondary']),
                forbid=sorted({n for v in s['forbid'].values() for n in v}), kappa_order=s['kappa_order'], dims=s['dims'], sha=hashlib.sha256(raw).hexdigest())

EXPORT_SECONDARY = ['topology_id', 'kappa_id', 'z', 'sigma', 'mask_avail', 'channel_meta', 'x_hat', 'r', 'r_N', 'J', 'iters', 'se_code']
EXPORT_PRIMARY = [n for n in EXPORT_SECONDARY if n != 'kappa_id']          # §8: birincil satırlarda kappa_id yok
EXPORT_FEATURES = EXPORT_SECONDARY

def kappa_onehot(kid, order):
    v = np.zeros(len(order), int); v[order.index(kid)] = 1; return v

def export_features(rows, path, cols=EXPORT_FEATURES):
    np.savez_compressed(path, **{k: np.array([r.get(k) for r in rows], dtype=object) for k in cols})
    with np.load(path, allow_pickle=True) as f: return list(f.files)

def t7_check(columns, schema, allow_key='allow'):
    allow = schema[allow_key]
    bad_cols = sorted(set(columns) & set(schema['forbid'])); bad_schema = sorted(set(allow) & set(schema['forbid']))
    ok = sorted(columns) == sorted(allow) and len(columns) == len(set(columns)) and not bad_cols and not bad_schema
    return dict(pass_=bool(ok), forbidden_in_columns=bad_cols, forbidden_in_schema=bad_schema,
                missing=sorted(set(allow) - set(columns)), extra=sorted(set(columns) - set(allow)))

def content_check(recs):
    zbad = sum(not np.array_equal(r['z'], r['z_clean'] + r['a']) for r in recs)
    xbad = sum('x_hat' in r and np.array_equal(r['x_hat'], r['x_true']) for r in recs)
    return dict(pass_=zbad == 0 and xbad == 0, z_mismatch=int(zbad), x_hat_equals_true=int(xbad), n=len(recs))

# ---------------------------------------------------------------- köken ve ham kayıtlar
def file_sha(path): return hashlib.sha256(open(path, 'rb').read()).hexdigest()
def code_version(files):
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

def kap_of(kid): return next(k for k in KAPPA if f'{k[0]}@{k[1]}' == kid)

def t15_job(args):
    """T15 tek denetim: (anahtar, nokta, κ, süre, yedek süre, beklenen). Başarısızsa bir kez yedek süreyle."""
    key, pt, kap, tcl, alt, expect = args; out = []
    for t in ([tcl] + ([alt] if alt is not None else [])):
        r = probe(pt, kap, t); out.append(r)
        if r['res'] != 'fail': break
    return dict(key=key, kappa=f'{kap[0]}@{kap[1]}', expect=expect, probes=out)

def t15_plan(searches, rng, n_ok=20):
    """searches: [(anahtar, nokta, κ, c)] tek κ için. n_ok rastgele ok + bütün unstable_then_fail; arama başına 4 denetim."""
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
    """Ham T15 satırlarından sonuç; κ başına ayrıca."""
    def summ(rs):
        incons = [r for r in rs if r['probes'][-1]['res'] not in ('fail', r['expect'])]
        comp = {}
        for r in rs: comp.setdefault(r.get('search_key', r['key']), []).append(r['probes'][-1]['res'] != 'fail')
        return dict(checks=len(rs), inconsistencies=len(incons), complete_searches=sum(all(v) for v in comp.values()),
                    unresolved_fail=sum(r['probes'][-1]['res'] == 'fail' for r in rs), n_tds=sum(len(r['probes']) for r in rs))
    out = summ(rows); out['by_kappa'] = {k: summ([r for r in rows if r['kappa'] == k]) for k in KAPPA_IDS}
    return out

# ---------------------------------------------------------------- bölme (§9)
def split_assignment(seed=SPLIT_SEED):
    """60 yük seviyesi; α bandı başına 20, band içinde tekdüze; band başına 12/3/2/3 grup (v1.3 §11)."""
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(0,)))
    groups = []; gid = 0
    for b, (lo, hi) in enumerate(ALPHA_BANDS):
        lab = ['train'] * 12 + ['val'] * 3 + ['cal'] * 2 + ['test'] * 3; rng.shuffle(lab)
        for j in range(20):
            groups.append(dict(group_id=gid, band=b, alpha=float(rng.uniform(lo, hi)),
                               lj=rng.uniform(1 - LJ, 1 + LJ, NPQ).round(6).tolist(), split=lab[j])); gid += 1
    return groups
