# Ek S §6.2 (S-a) ve Ek S-b §8 (S-b) bağımsız denetçisi. generator modüllerini (gen_core, static_core, static) İÇE AKTARMAZ.
# Yalnız numpy/scipy; ağ sabitleri koşu klasöründeki constants.json'dan, noktalar kilitli points.json dosyalarından okunur.
# h(x), Jacobian, WLS artıkları, C3 göreli kuralları, telemetri T1 kuralı burada bağımsız yazılmıştır.
#   python audit_static.py <run_dir>     → <run_dir>/audit.json; geçişte çıkış kodu 0.
# Test bölmesi: yalnız biçim/yapı sınamaları (geçti/kaldı) ve sayımlar; istatistikler yalnız split != 'test'.
import os, sys, re, json, hashlib, glob, numpy as np
from scipy.stats import kstest, chi2

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))

def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def q(a, ps=(0, 5, 50, 95, 100)):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    return {} if a.size == 0 else {f'p{p}': float(np.percentile(a, p)) for p in ps}

# ---------------------------------------------------------------- ağ (constants.json'dan)
def const(run):
    C = jload(os.path.join(run, 'constants.json'))
    for k in ('SIG', 'P0', 'Q0', 'PV_LO', 'PV_HI', 'QMIN', 'QMAX', 'GHK', 'BHK', 'BH', 'TAP', 'PHI', 'SH_G', 'SH_B'):
        C[k] = np.asarray(C[k], float)
    for k in ('ZI', 'RTU', 'PV_BUS', 'PQ_BUS', 'F', 'T', 'SH_BUS', 'SENSOR', 'G1_CHANNELS'):
        C[k] = np.asarray(C[k], int)
    C['ATTACKABLE'] = np.asarray(C['ATTACKABLE'], bool)
    for k in ('NB', 'NL', 'REF', 'B7', 'M_WLS', 'N_ST'): C[k] = int(C[k])
    C['GEN_BUS'] = [int(x) for x in C['GEN_BUS']]; C['PURE'] = [int(x) for x in C['PURE']]; C['MIXED'] = [int(x) for x in C['MIXED']]
    C['P_UP'] = {int(k): float(v) for k, v in C['P_UP']}; C['Q_RAT'] = {int(k): float(v) for k, v in C['Q_RAT']}
    C['PQ_INDEX'] = {int(k): int(v) for k, v in C['PQ_INDEX']}; C['PV_INDEX'] = {int(k): int(v) for k, v in C['PV_INDEX']}
    C['GEN_TEL'] = {int(k): int(v) for k, v in C['GEN_TEL']}
    C['group_splits'] = {int(k): v for k, v in C['group_splits'].items()}
    C['KIND'] = np.asarray(C['KIND'])
    return C

def h(th, V, u, C):
    F, T, PHI = C['F'], C['T'], C['PHI']; GHK, BHK, BH, TAP = C['GHK'], C['BHK'], C['BH'], C['TAP']
    NB = C['NB']; d = th[F] - th[T] - PHI; it = 1 / TAP
    Pf = u * (V[F]**2 * GHK * it**2 - V[F] * V[T] * (GHK * np.cos(d) + BHK * np.sin(d)) * it)
    Qf = u * (-V[F]**2 * (BH + BHK) * it**2 - V[F] * V[T] * (GHK * np.sin(d) - BHK * np.cos(d)) * it)
    Pt = u * (V[T]**2 * GHK - V[F] * V[T] * (GHK * np.cos(d) - BHK * np.sin(d)) * it)
    Qt = u * (-V[T]**2 * (BH + BHK) + V[F] * V[T] * (GHK * np.sin(d) + BHK * np.cos(d)) * it)
    P = np.zeros(NB); Q = np.zeros(NB)
    np.add.at(P, F, Pf); np.add.at(P, T, Pt); np.add.at(Q, F, Qf); np.add.at(Q, T, Qt)
    SH = C['SH_BUS']
    np.add.at(P, SH, V[SH]**2 * C['SH_G']); np.add.at(Q, SH, -V[SH]**2 * C['SH_B'])
    return np.r_[V, P, Q, Pf, Qf]

def hx(xs, u, C):
    NB, REF = C['NB'], C['REF']; xs = np.asarray(xs, float)
    return h(np.insert(xs[:NB - 1], REF, 0.0), xs[NB - 1:], u, C)

def jac(xs, u, C, eps=1e-6):
    n = C['N_ST']; J = np.empty((C['M_WLS'], n))
    for k in range(n):
        e = np.zeros(n); e[k] = eps; J[:, k] = (hx(xs + e, u, C) - hx(xs - e, u, C)) / (2 * eps)
    return J

def flat(C): return np.r_[np.zeros(C['NB'] - 1), np.ones(C['NB'])]

def observable_of(u, mask, C):
    """Mevcut WLS kanallarıyla düz başlangıçta ağırlıklı H: m ≥ 27 ve s_min/s_max > 1e-8; dof = m − 27."""
    av = np.asarray(mask[:C['M_WLS']], bool); m = int(av.sum()); dof = m - C['N_ST']
    if m < C['N_ST']: return False, dof
    Hw = (1 / C['SIG'][:C['M_WLS']][av])[:, None] * jac(flat(C), u, C)[av]
    sv = np.linalg.svd(Hw, compute_uv=False)
    return bool(sv.min() / sv.max() > 1e-8), dof

def resid_stats(xh, z, u, mask, C):
    """Bağımsız artıklar: r = z − h(x̂); Ω; r_N; n_critical (sanal hariç)."""
    M = C['M_WLS']; av = np.asarray(mask[:M], bool); W = 1 / C['SIG'][:M]**2
    r = (np.asarray(z, float)[:M] - hx(xh, u, C)[:M])
    H = jac(np.asarray(xh, float), u, C)[av]; Wa = W[av]
    G = H.T @ (Wa[:, None] * H); Om = np.diag(1 / Wa) - H @ np.linalg.solve(G, H.T); dO = np.diag(Om)
    rn = np.where(dO > 1e-10, r[av] / np.sqrt(np.clip(dO, 1e-12, None)), 0.0)
    ncrit = int(np.sum((dO <= 1e-10) & ~np.isin(np.where(av)[0], C['ZI'])))
    return r, rn, ncrit

# ---------------------------------------------------------------- telemetri T1 ve C3 (bağımsız)
def telemetry_expect(a, z, C):
    NB, MW = C['NB'], C['M_WLS']; a = np.array(a, float).copy(); a[MW:] = 0.0
    dP = a[NB:2 * NB]; dQ = a[2 * NB:3 * NB]
    for b in C['GEN_BUS']:
        if abs(dP[b]) <= 1e-9 and abs(dQ[b]) <= 1e-9: continue
        j = C['GEN_TEL'][b]; pch, qch = MW + j, MW + 5 + j
        if b in (0, 7): a[pch] = dP[b]; a[qch] = dQ[b]
        else:
            jj = C['PV_INDEX'][b]; zp, zq = float(z[pch]), float(z[qch])
            a[pch] = dP[b] if C['PV_LO'][jj] <= zp + dP[b] <= C['PV_HI'][jj] else 0.0
            a[qch] = dQ[b] if C['QMIN'][jj] <= zq + dQ[b] <= C['QMAX'][jj] else 0.0
    return a

def outb(x, lo, hi): return max(float(lo) - float(x), 0.0, float(x) - float(hi))

def c3_d(h0, ht, EV, EI, z, C):
    """(kural, bara, eşitsizlik) → ihlal miktarı d; h0 taban (x̂), ht sınanan durum (x̂ + c)."""
    NB, B7, MW = C['NB'], C['B7'], C['M_WLS']; out = {}
    zpg = np.asarray(z, float)[MW:MW + 5]; zqg = np.asarray(z, float)[MW + 5:MW + 10]
    for b in EV: out[('K1', b, 'V')] = outb(ht[b], 0.94, 1.06)
    out[('K2', B7, 'P')] = max(abs(ht[NB + B7] - h0[NB + B7]) - 1e-8, 0.0)
    out[('K2', B7, 'Q')] = max(abs(ht[2 * NB + B7] - h0[2 * NB + B7]) - 1e-8, 0.0)
    for b in EI:
        P, Q = ht[NB + b], ht[2 * NB + b]
        if b in C['PURE']:
            out[('K3', b, 'sign')] = max(P, 0.0); out[('K3', b, 'mag')] = max(abs(P) - C['P_UP'][b], 0.0)
            lo, hi = sorted((0.7 * C['Q_RAT'][b] * P, 1.3 * C['Q_RAT'][b] * P))
            out[('K3', b, 'ratio')] = outb(Q, lo - 0.09, hi + 0.09)
        elif b == 0:
            out[('K4', b, 'P')] = outb(P, 0.5, 1.05); out[('K4', b, 'Q')] = max(abs(Q) - 1.0, 0.0)
        elif b == 7:
            out[('K4', b, 'P')] = outb(P, 0.3, 0.8); out[('K4', b, 'Q')] = outb(Q, -0.06, 0.24)
        elif b in C['MIXED']:
            j = C['PV_INDEX'][b]; pg0, qg0 = float(zpg[1 + j]), float(zqg[1 + j])
            dpb, dqb = ht[NB + b] - h0[NB + b], ht[2 * NB + b] - h0[2 * NB + b]
            if C['PV_LO'][j] <= pg0 + dpb <= C['PV_HI'][j]: pg, pl = pg0 + dpb, pg0 - h0[NB + b]
            else: pg, pl = pg0, pg0 - ht[NB + b]
            qg = qg0 + dqb if C['QMIN'][j] <= qg0 + dqb <= C['QMAX'][j] else qg0
            out[('K5', b, 'Pg')] = outb(pg, C['PV_LO'][j], C['PV_HI'][j]); out[('K5', b, 'Pl')] = outb(pl, 0.0, C['P_UP'][b])
            out[('K5', b, 'Qg')] = outb(qg, C['QMIN'][j], C['QMAX'][j])
    return out

def c3_relative_ok(x0, c, u, z, C):
    NB = C['NB']; h0 = hx(x0, u, C); ht = hx(np.asarray(x0, float) + np.asarray(c, float), u, C)
    dV, dP, dQ = ht[:NB] - h0[:NB], ht[NB:2 * NB] - h0[NB:2 * NB], ht[2 * NB:3 * NB] - h0[2 * NB:3 * NB]
    EV = [b for b in range(NB) if abs(dV[b]) > 1e-9]; EI = [b for b in range(NB) if abs(dP[b]) > 1e-9 or abs(dQ[b]) > 1e-9]
    d0 = c3_d(h0, h0, EV, EI, z, C); dt = c3_d(h0, ht, EV, EI, z, C)
    return all(v <= d0.get(k, 0.0) + (0.0 if k[0] == 'K2' else 1e-9) for k, v in dt.items())

# ---------------------------------------------------------------- dosya okuma
def gid_of(p): return int(os.path.basename(p).split('_g')[1].split('.')[0])
def group_files(run): return sorted(glob.glob(os.path.join(run, 'records_g*.npz')), key=gid_of)

def load_npz(p):
    d = np.load(p, allow_pickle=False); keys = list(d.files); cols = {k: d[k] for k in keys}; n = len(cols['record_id'])
    def rec(i):
        o = {}
        for k in keys:
            v = cols[k][i]
            o[k] = str(v) if cols[k].dtype.kind in 'US' else (v.item() if cols[k].ndim == 1 else v)
        return o
    return n, rec, keys

def load_points():
    pm = jload(os.path.join(PROJ, 'runs', 'full_v1', 'points.json'))['points']
    pe = jload(os.path.join(PROJ, 'runs', 'full_v1_ext_1342feda', 'points.json'))['points']
    return {p['op_id']: p for p in pm + pe}

_AN = re.compile(r'^g(\d+)_d(\d+)$'); _NB = re.compile(r'^g(\d+)_d(\d+)_(?:drift|loadstep|n1)(\d+)$')
def parse_op(op):
    m = _AN.match(op)
    if m: return int(m.group(1)), int(m.group(2)), 0
    m = _NB.match(op)
    if m: return int(m.group(1)), int(m.group(2)), 1 + int(m.group(3))
    raise ValueError(op)

def h_point(p, C):
    hh = np.r_[h(np.array(p['th'], float), np.array(p['V'], float), np.array(p['u'], float), C), p['pg'], p['qg']]
    hh[C['ZI']] = 0.0
    return hh

# ---------------------------------------------------------------- T13b ham dosyası (her iki aşama)
def npz_row_hash(cols, i, fields):
    h = hashlib.sha256()
    for f in sorted(fields):
        v = cols[f][i]; h.update(f.encode()); h.update(b'|')
        h.update(str(v).encode('utf-8') if cols[f].dtype.kind in 'US' else np.ascontiguousarray(v).tobytes()); h.update(b';')
    return h.hexdigest()

def audit_t13b(run, man, stage, present):
    """t13b_repro.jsonl'ı ve t13b_repro_records.npz'yi kayıt dosyalarından yeniden hesaplar: çapa kümesi (10), kayıt sayısı, SHA'lar."""
    p13 = os.path.join(run, 't13b_repro.jsonl'); pr = os.path.join(run, 't13b_repro_records.npz')
    if not (os.path.exists(p13) and os.path.exists(pr)): return False, dict(why='ham dosya yok')
    lines = [json.loads(l) for l in open(p13, encoding='utf-8')]; recl = [x for x in lines if not x.get('summary')]; summ = [x for x in lines if x.get('summary')]
    dr = np.load(pr, allow_pickle=False); rc = {k: dr[k] for k in dr.files}; fields = list(rc.keys()); rrow = {str(v): i for i, v in enumerate(rc['record_id'])}
    anchors = sorted({x['anchor'] for x in recl})
    exp_anchors = None
    if not man.get('smoke'):
        exp_anchors = []
        for rn in ('full_v1', 'full_v1_ext_1342feda'):
            for l in open(os.path.join(PROJ, 'runs', rn, 't13_repro.jsonl'), encoding='utf-8'):
                x = json.loads(l)
                if x.get('part') == 'static': exp_anchors += [y['op'] for y in x['points']]
        exp_anchors = sorted(exp_anchors)
    per = 4 if stage == 'a' else 36; bad = 0; n = 0; cache = {}
    for x in recl:
        n += 1; op = x['anchor']; gid = int(op.split('_')[0][1:])
        if x.get('record_id') is None or gid not in present: bad += 1; continue
        if gid not in cache:
            d = np.load(os.path.join(run, f'records_g{gid}.npz'), allow_pickle=False); cache[gid] = {k: d[k] for k in d.files}
        sc_ = cache[gid]; rows = [i for i in range(len(sc_['record_id'])) if str(sc_['record_id'][i]) == x['record_id']]
        ci = rrow.get(x['record_id'])
        if len(rows) != 1 or ci is None: bad += 1; continue
        hs = npz_row_hash(sc_, rows[0], fields); hr = npz_row_hash(rc, ci, fields)
        if not (hs == x['stored_sha256'] == hr == x['repro_sha256'] and x['same']): bad += 1
    cnt_ok = all(sum(1 for x in recl if x['anchor'] == a) == per for a in anchors)
    anch_ok = (len(anchors) == 10 and anchors == exp_anchors) if exp_anchors is not None else bool(anchors)
    ok = bool(recl and bad == 0 and cnt_ok and anch_ok and summ and all(x.get('pass_') for x in summ))
    return ok, dict(n_records=n, bad=bad, anchors=anchors, per_anchor_ok=cnt_ok, anchors_ok=anch_ok)

# ---------------------------------------------------------------- S-a
def audit_a(run):
    C = const(run); byop = load_points(); man = jload(os.path.join(run, 'manifest.json'))
    present = {gid_of(f) for f in group_files(run)}
    if man.get('smoke'): byop = {k: v for k, v in byop.items() if int(v['group_id']) in present}       # --smoke: yalnız üretilen gruplar
    M = C['M_WLS']; SIG = C['SIG']; ZI = C['ZI']
    cnt = dict(n=0, per_group={}, split={}); bad = dict(group=0, mask=0, nonfinite=0, virtual_nonzero=0, z_ne_zclean=0, a_nonzero=0, flags=0,
                                                   J_mismatch=0, resid_mismatch=0, split_mismatch=0, seed_pidx=0, hnotpoint=0, parent_dup=0)
    Js = []; codes = {}; zs = []; zs_test_fmt = 0; seen = set(); vres = []; pts_seen = {}
    for fp in group_files(run):
        n, rec, keys = load_npz(fp); gid = gid_of(fp); cnt['per_group'][gid] = n
        for i in range(n):
            r = rec(i); cnt['n'] += 1; sp = r['split']; cnt['split'][sp] = cnt['split'].get(sp, 0) + 1
            if r['record_id'] in seen: bad['parent_dup'] += 1
            seen.add(r['record_id'])
            p = byop[r['op_id']]; u = np.array(p['u'], float)
            g_, d_, pi_ = parse_op(r['op_id'])
            if int(r['group_id']) != gid or g_ != gid or sp != p['split'] or sp != C['group_splits'][gid]: bad['split_mismatch'] += 1
            if json.loads(r['seed_key']) != [30, g_, d_, pi_, int(r['noise_id'])] or int(r['pidx']) != pi_ or int(r['dispatch_id']) != d_: bad['seed_pidx'] += 1
            pts_seen.setdefault(r['op_id'], []).append(int(r['noise_id']))
            mask = np.asarray(r['mask_avail'], bool); z = np.asarray(r['z'], float)
            if r['attack_family'] != 'clean' or int(r['c_A']) != 0 or int(r['dos']) != 0: bad['flags'] += 1
            if not mask.all(): bad['mask'] += 1
            if not np.all(np.isfinite(z)): bad['nonfinite'] += 1
            if np.any(z[ZI] != 0): bad['virtual_nonzero'] += 1
            if not np.array_equal(z, np.asarray(r['z_clean'], float)): bad['z_ne_zclean'] += 1
            if np.any(np.asarray(r['a'], float) != 0) or np.any(np.asarray(r['mask_true'], bool)): bad['a_nonzero'] += 1
            ht = np.asarray(r['h_true'], float)
            if not np.allclose(ht, h_point(p, C), rtol=0, atol=1e-12) or not np.array_equal(ht, np.array(p['h_true'], float)): bad['hnotpoint'] += 1
            zz = (z - ht)[C['SENSOR']] / SIG[C['SENSOR']]
            if sp != 'test': zs.append(zz)
            if r['se_code'] == 'ok':
                xh = np.asarray(r['x_hat'], float); rr = np.asarray(r['r'], float)
                if not np.allclose(rr, z[:M] - hx(xh, u, C)[:M], rtol=0, atol=1e-9): bad['resid_mismatch'] += 1
                J = float(np.sum((rr / SIG[:M])**2))
                if abs(J - float(r['J'])) > 1e-8 * max(1.0, abs(J)): bad['J_mismatch'] += 1
                if sp != 'test': Js.append(float(r['J'])); vres.append(float(np.max(np.abs(rr[ZI]))))
            codes[(sp == 'test', r['se_code'])] = codes.get((sp == 'test', r['se_code']), 0) + 1
    # nokta × 4
    pts_bad = [op for op in byop if sorted(pts_seen.get(op, [])) != [0, 1, 2, 3]]
    cnt_ok = cnt['n'] == 4 * len(byop) and len(cnt['per_group']) == (len(present) if man.get('smoke') else len(C['group_splits'])) and all(v == 120 for v in cnt['per_group'].values())
    ks = kstest(np.array(Js), chi2(M - C['N_ST']).cdf) if len(Js) > 1 else None
    Z = np.concatenate(zs) if zs else np.zeros(0)
    zstat = dict(n=int(Z.size), mean=float(Z.mean()) if Z.size else None, std=float(Z.std()) if Z.size else None,
                 max_abs=float(np.abs(Z).max()) if Z.size else None)
    zs_ok = bool(Z.size and abs(zstat['mean']) < 0.01 and abs(zstat['std'] - 1) < 0.01 and zstat['max_abs'] < 7)
    se = {}
    for (is_test, c), v in codes.items(): se.setdefault('test' if is_test else 'nontest', {})[c] = v
    checks = dict(counts=dict(pass_=bool(cnt_ok and not pts_bad), n=cnt['n'], expected=4 * len(byop), groups=len(cnt['per_group']),
                              points_without_4_samples=len(pts_bad), n_by_split=cnt['split']),
                  format=dict(pass_=all(v == 0 for v in bad.values()), **bad),
                  noise_consistency=dict(pass_=zs_ok, **zstat, note='(z − h_true)/σ, 90 sensör kanalı, yalnız test dışı'),
                  T3=dict(pass_=bool(ks is not None and ks.pvalue > 0.01), p=float(ks.pvalue) if ks is not None else None,
                          n=len(Js), mean_J=float(np.mean(Js)) if Js else None),
                  T8=dict(pass_=bad['split_mismatch'] == 0, split_mismatch=bad['split_mismatch']),
                  T13b=dict(zip(('pass_', 'info'), (lambda r: (r[0], r[1]))(audit_t13b(run, man, 'a', present)))),
                  se_code=dict(pass_=True, counts=se),
                  virtual_residual=dict(pass_=True, **q(vres)))
    return checks

# ---------------------------------------------------------------- S-b
def audit_b(run):
    man = jload(os.path.join(run, 'manifest.json')); C = const(run); byop = load_points()
    present = {gid_of(f) for f in group_files(run)}
    if man.get('smoke'): byop = {k: v for k, v in byop.items() if int(v['group_id']) in present}
    sa = man['static_a_dir']; sa_man = jload(os.path.join(sa, 'manifest.json')); M, NB = C['M_WLS'], C['NB']; SIG = C['SIG']; ZI = C['ZI']
    bad = dict(parent=0, parent_files=0, zc=0, mask_nan=0, virt_nan=0, J=0, resid=0, stealth_flag=0, dof=0, unobs_flag=0, unobs_est=0,
               resid_nan=0, supp=0, zi_a=0, band=0, leak=0, a_recon=0, tel=0, c3=0, c3_mask_true=0, d2=0, d1=0, d3=0, c2r=0, seed=0, flags=0,
               ca_effective=0, c2v_v=0, xhat_eq_xtrue=0)
    n_all = 0; by_family = {}; reasons = {}; by_split = {}; samp = dict(obs=0, obs_bad=0, ncrit_bad=0, rn_bad=0)
    rng = np.random.default_rng(20261102)
    G1 = C['G1_CHANNELS']
    for fp in group_files(run):
        gid = gid_of(fp); n, rec, keys = load_npz(fp); n_all += n
        pfile = os.path.join(sa, f'records_g{gid}.npz')
        if sha(pfile) != sa_man['files'][f'records_g{gid}.npz']['sha256']: bad['parent_files'] += 1
        pn, prec, _ = load_npz(pfile); parent = {}
        for i in range(pn): r = prec(i); parent[r['record_id']] = r
        for i in range(n):
            r = rec(i); sp = r['split']; f = r['attack_family']; by_split[sp] = by_split.get(sp, 0) + 1
            by_family[f] = by_family.get(f, 0) + 1
            pc = parent.get(r['parent_record_id']); p = byop[r['op_id']]; u = np.array(p['u'], float)
            if pc is None or pc['group_id'] != r['group_id'] or pc['split'] != sp or pc['op_id'] != r['op_id'] or sp != p['split']:
                bad['parent'] += 1; continue
            g_, d_, pi_ = parse_op(r['op_id']); ni = int(r['noise_id'])
            fm = {'C1': [31, 1], 'C2-F': [31, 2], 'C2-R': [31, 3], 'C2-V': [31, 4], 'C2o': [31, 5], 'C3': [31, 6], 'D1': [32, 1], 'D2': [32, 2]}
            exp_seed = [[31, 7, g_, d_, pi_, ni], [32, 3, g_, d_, pi_, ni]] if f == 'D3' else fm[f] + [g_, d_, pi_, ni]
            if json.loads(r['seed_key']) != exp_seed: bad['seed'] += 1
            z = np.asarray(r['z'], float); zc = np.asarray(r['z_clean'], float); a = np.asarray(r['a'], float)
            mask = np.asarray(r['mask_avail'], bool); feas = int(r['feasible']); se = r['se_code']
            if not np.array_equal(zc, np.asarray(pc['z_clean'], float)) or not np.array_equal(np.asarray(r['h_true'], float), np.asarray(pc['h_true'], float)): bad['zc'] += 1
            if not np.array_equal(mask, ~np.isnan(z)): bad['mask_nan'] += 1
            if np.any(np.isnan(z[ZI])) or not mask[ZI].all(): bad['virt_nan'] += 1
            if not (np.array_equal(z[mask], zc[mask] + a[mask]) and np.all(np.isnan(z[~mask]))): bad['zc'] += 1
            if np.any(a[ZI] != 0): bad['zi_a'] += 1
            xh = np.asarray(r['x_hat'], float)
            if np.array_equal(xh, np.asarray(r['x_true'], float)): bad['xhat_eq_xtrue'] += 1
            m_av = int(mask[:M].sum())
            if int(r['dof']) != m_av - C['N_ST']: bad['dof'] += 1
            reasons_key = r['feasible_reason']
            if feas == 0: reasons[reasons_key] = reasons.get(reasons_key, 0) + 1
            # ---- gözlemlenebilirlik / SE tutarlılığı
            if se == 'unobservable':
                if np.isfinite(xh).any() or np.isfinite(np.asarray(r['r'], float)).any() or np.isfinite(float(r['J'])): bad['unobs_est'] += 1
                if f in ('D1', 'D2', 'D3'):
                    obs, dof = observable_of(u, mask, C)
                    if obs and dof >= 1: bad['unobs_flag'] += 1
            elif se == 'ok':
                rr = np.asarray(r['r'], float); rn = np.asarray(r['r_N'], float)
                if not (np.array_equal(np.isnan(rr[:M]), ~mask[:M]) and np.array_equal(np.isnan(rn[:M]), ~mask[:M])): bad['resid_nan'] += 1
                av = mask[:M]
                if not np.allclose(rr[av], (z[:M] - hx(xh, u, C)[:M])[av], rtol=0, atol=1e-9): bad['resid'] += 1
                J = float(np.sum((rr[av] / SIG[:M][av])**2))
                if abs(J - float(r['J'])) > 1e-8 * max(1.0, abs(J)): bad['J'] += 1
                fl = int(J < chi2.ppf(0.99, m_av - C['N_ST']) and np.nanmax(np.abs(rn)) < 3.0)
                if fl != int(r['stealth_pass']): bad['stealth_flag'] += 1
                if f in ('D1', 'D2', 'D3') and (samp['obs'] < 4000 and rng.random() < 0.1 or m_av < 70):
                    samp['obs'] += 1
                    obs, dof = observable_of(u, mask, C)
                    if not obs or int(r['observable']) != 1: samp['obs_bad'] += 1
                    r2, rn2, nc = resid_stats(xh, z, u, mask, C)
                    if nc != int(r['n_critical']): samp['ncrit_bad'] += 1
                    if not np.allclose(rn2, rn[av], rtol=1e-5, atol=1e-6): samp['rn_bad'] += 1
            if f in ('D1', 'D2', 'D3') and se == 'ok' and int(r['observable']) != 1: bad['unobs_flag'] += 1
            # ---- aile bayrakları ve erişim
            exp_ca = -1 if feas == 0 else (0 if f in ('D1', 'D2') else 1)       # feasible = 0 → c_A tanımsız (−1)
            if int(r['c_A']) != exp_ca or int(r['dos']) != int(f in ('D1', 'D2', 'D3')): bad['flags'] += 1
            if feas == 1 and f in ('D1', 'D2') and np.any(a != 0): bad['flags'] += 1
            if feas == 0 and (np.any(a != 0) or not mask.all()): bad['flags'] += 1
            if np.any(np.asarray(r['mask_true'], bool) != (a != 0)): bad['c3_mask_true'] += 1
            if feas == 1 and int(r['c_A']) == 1:
                supp = np.where(a != 0)[0]
                if f == 'C2-R':
                    R = json.loads(r['access_rtus']); am = C['ATTACKABLE'] & np.isin(C['RTU'], R)
                    if not (3 <= len(R) <= 4 and len(set(R)) == len(R)): bad['c2r'] += 1
                    tb = json.loads(r['target_buses'])
                    if not tb or any((b not in R) or b == C['REF'] for b in tb): bad['c2r'] += 1
                elif f == 'C2-V':
                    am = C['ATTACKABLE'] & (C['KIND'] != 'V')
                    if np.any(a[:NB] != 0): bad['c2v_v'] += 1
                else: am = C['ATTACKABLE']
                if supp.size == 0 or not np.all(am[supp]): bad['supp'] += 1
                if f != 'C1':
                    nrm = float(np.linalg.norm(a[:M] / SIG[:M])); tm = float(r['target_magnitude'])
                    if not (0.9 * tm <= nrm <= 1.1 * tm): bad['band'] += 1
                    if not (float(r['zi_leak']) <= 1e-4): bad['leak'] += 1
                    # gate notu B2: a, kayıtlı c'den bağımsız h(x) ile yeniden kurulur; sızıntı yeniden hesaplanır
                    x0 = np.asarray(r['x_true'] if f == 'C2o' else pc['x_hat'], float); cc = np.asarray(r['c'], float)
                    aw = hx(x0 + cc, u, C) - hx(x0, u, C); zi = np.asarray(C['ZI'], int)
                    leak2 = float(np.max(np.abs(aw[zi]) / SIG[zi])); aw[zi] = 0.0
                    if not np.allclose(aw, a[:M], rtol=0.0, atol=1e-12): bad['a_recon'] += 1
                    if not (leak2 <= 1e-4 and np.isclose(leak2, float(r['zi_leak']), rtol=1e-6, atol=1e-12)): bad['leak'] += 1
                    if not np.array_equal(telemetry_expect(a, zc, C)[M:], a[M:]) or int(r['telemetry_consistent']) != 1: bad['tel'] += 1
                if f == 'C3':
                    x0 = np.asarray(pc['x_hat'], float)              # taban: S-a x̂ (kayıttaki x_hat saldırılı veriden kestirimdir)
                    if not c3_relative_ok(x0, np.asarray(r['c'], float), u, zc, C): bad['c3'] += 1
            if f == 'D2':
                lost = json.loads(r['rtu_lost']); should = np.isin(C['RTU'][C['SENSOR']], lost)
                if not (len(lost) in (1, 2) and len(set(lost)) == len(lost) and np.array_equal(should, ~mask[C['SENSOR']])): bad['d2'] += 1
            if f == 'D1':
                lost = ~mask[C['SENSOR']]
                if not lost.any() or float(r['dos_rate']) not in (0.05, 0.1, 0.2, 0.3) or not mask[ZI].all(): bad['d1'] += 1
            if f == 'D3' and feas == 1:
                sensl = C['SENSOR'][~mask[C['SENSOR']]]
                if len(sensl) < 1 or any(a[x] != 0 for x in sensl) or float(r['dos_rate']) != 0.10: bad['d3'] += 1
    t13ok, t13info = audit_t13b(run, man, 'b', {gid_of(f) for f in group_files(run)})
    exp_n = len(byop) * 4 * 9
    checks = dict(counts=dict(pass_=bool(n_all == exp_n and len(group_files(run)) == (len(present) if man.get('smoke') else len(C['group_splits']))), n=n_all, expected_max=exp_n,
                              groups=len(group_files(run))),
                  format=dict(pass_=all(v == 0 for v in bad.values()), **bad),
                  observability_sample=dict(pass_=bool(samp['obs_bad'] == 0 and samp['ncrit_bad'] == 0 and samp['rn_bad'] == 0), **samp),
                  T13b=dict(pass_=t13ok, **t13info),
                  by_family=by_family, feasible_reason=reasons, n_by_split=by_split)
    return checks

def main():
    if len(sys.argv) < 2: sys.exit('kullanım: python audit_static.py <run_dir>')
    run = os.path.abspath(sys.argv[1]); man = jload(os.path.join(run, 'manifest.json'))
    prov = {}
    for rel, key in (('generator/gen_core.py', 'gen_core_sha'), ('generator/static_core.py', 'static_core_sha'), ('generator/static.py', 'static_sha')):
        p = os.path.join(PROJ, rel)
        prov[rel] = dict(ok=bool(os.path.exists(p) and sha(p) == man.get(key)), sha=sha(p) if os.path.exists(p) else None)
    # kayıt dosyaları: manifest SHA'ları
    fok = all(sha(os.path.join(run, k)) == v['sha256'] for k, v in man.get('files', {}).items() if os.path.exists(os.path.join(run, k)))
    checks = audit_a(run) if man.get('stage') == 'a' else audit_b(run)
    checks['manifest_file_shas'] = dict(pass_=bool(fok and len(man.get('files', {})) == len(group_files(run))))
    ok = all(v['pass_'] for v in checks.values() if isinstance(v, dict) and 'pass_' in v) and all(v['ok'] for v in prov.values())
    out = dict(stage=man.get('stage'), run=run, pass_=bool(ok), checks=checks, provenance=prov, smoke=bool(man.get('smoke', False)))
    json.dump(out, open(os.path.join(run, 'audit.json'), 'w', encoding='utf-8'), indent=1,
              default=lambda o: o.tolist() if isinstance(o, np.ndarray) else (int(o) if isinstance(o, np.integer) else str(o)))
    print(json.dumps(dict(run=run, stage=out['stage'], pass_=out['pass_'],
                          checks={k: v.get('pass_') for k, v in checks.items() if isinstance(v, dict) and 'pass_' in v})))
    return 0 if out['pass_'] else 1

if __name__ == '__main__':
    sys.exit(main())
