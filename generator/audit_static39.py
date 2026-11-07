# IEEE39 statik adım bağımsız denetçisi (S-a39: Ek S §6.2; S-b39: Ek S-b §8; sözleşme §6.6). audit_static.py'nin IEEE39 uyarlaması.
# generator modüllerini (gen_core39, static_core39, static39) İÇE AKTARMAZ. Yalnız numpy/scipy; ağ sabitleri koşu klasöründeki constants.json'dan,
# noktalar kilitli points.json dosyalarından okunur. h(x), Jacobian, WLS artıkları, C3 göreli kuralları, telemetri T1 kuralı ve jeneratör sınırları
# burada bağımsız yazılmıştır: C3/telemetri sınırları SÖZLEŞME §6.3 TABLOSUNDAN bu dosyada elle yazılmıştır (constants.json'dan okunmaz) — kodun
# vakadan türettiği sınırlar sözleşmeden sapıyorsa denetim kalır (IEEE14 gate B2 ve sözleşme §6.3 son paragraf).
#   python audit_static39.py <run_dir> [--runs-root DIR]     → <run_dir>/audit.json; geçişte çıkış kodu 0.
# --runs-root yoksa girdi koşuları <run_dir>'in üst klasöründe aranır (runs/ieee39_full_v1, runs/ieee39_full_v1_ext_297bb456).
# Test bölmesi: yalnız biçim/yapı sınamaları (geçti/kaldı) ve sayımlar; istatistikler yalnız split != 'test'.
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import sys
if not __debug__: raise SystemExit('audit_static39: -O ile çalıştırılamaz')
import re, json, hashlib, glob, numpy as np
from scipy.stats import kstest, chi2, norm

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
RUN_MAIN, RUN_EXT = 'ieee39_full_v1', 'ieee39_full_v1_ext_297bb456'
STAT = ('train', 'val', 'cal')
# Sözleşme §6.3 jeneratör sınırları (bara adı: P_lo, P_hi, QMIN, QMAX) — elle yazılmış; kodun vakadan türettiğiyle karşılaştırılır.
CG = {30: (5.72, 10.4, -0.58084, 1.5318), 31: (3.575, 6.5, -1.22665, 4.29804), 32: (4.125, 7.5, -1.80218, 4.46722), 33: (3.751, 6.82, -2.1378, 5.48208),
      34: (3.025, 5.5, -1.88028, 6.11495), 35: (3.8335, 6.97, -2.34972, 5.93788), 36: (3.2725, 5.95, -2.49132, 5.68372), 37: (3.102, 5.64, -2.16122, 4.43468),
      38: (4.7575, 8.65, -3.56889, 8.34775), 39: (3.0, 9.0, -1.73261, 5.7485)}
ZI_LABELS = [1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22]
MIXED_LABELS = [31, 39]
PURE_GEN_LABELS = [30, 32, 33, 34, 35, 36, 37, 38]
V_WIN = (0.90, 1.10); Q_MARGIN = 0.09; K2_TOL = 1e-8; ALPHA_MAX = 1.05; LJ = 0.05
C2R_RANGE = (8, 11); D2_KS = (2, 4)
FAMS_ = ['C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3']

def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def q(a, ps=(0, 5, 50, 95, 100)):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    return {} if a.size == 0 else {f'p{p}': float(np.percentile(a, p)) for p in ps}

# ---------------------------------------------------------------- ağ (constants.json'dan; yalnız ağ verisi)
def const(run):
    C = jload(os.path.join(run, 'constants.json'))
    for k in ('SIG', 'P0', 'Q0', 'GHK', 'BHK', 'BH', 'TAP', 'PHI', 'SH_G', 'SH_B'): C[k] = np.asarray(C[k], float)
    for k in ('ZI', 'RTU', 'PV_BUS', 'PQ_BUS', 'F', 'T', 'SH_BUS', 'BUS_LABEL'): C[k] = np.asarray(C[k], int)
    C['ATTACKABLE'] = np.asarray(C['ATTACKABLE'], bool); C['KIND'] = np.asarray(C['KIND'])
    for k in ('NB', 'NL', 'REF', 'M_WLS', 'N_ST', 'NTEL'): C[k] = int(C[k])
    C['SENSOR'] = np.where(C['ATTACKABLE'])[0]                       # bağımsız: sensör = saldırılabilir kanallar
    C['group_splits'] = {int(k): v for k, v in C['group_splits'].items()}
    C['points_per_group'] = {int(k): int(v) for k, v in C['points_per_group'].items()}
    lab = list(C['BUS_LABEL']); C['LAB'] = lab
    C['GEN_BUS'] = [C['REF']] + [int(b) for b in C['PV_BUS']]        # telemetri sırası: slack, PV (bağımsız yeniden kurulum)
    C['TEL'] = {b: j for j, b in enumerate(C['GEN_BUS'])}
    C['IDX'] = {l: lab.index(l) for l in lab}                        # ad → dizin
    pq = {int(b): i for i, b in enumerate(C['PQ_BUS'])}
    C['PQ_I'] = pq
    C['MIXED_B'] = [C['IDX'][l] for l in MIXED_LABELS]; C['PURE_B'] = [C['IDX'][l] for l in PURE_GEN_LABELS]
    C['LOAD_B'] = [b for b in pq if b not in C['GEN_BUS']]
    C['ZI_B'] = [C['IDX'][l] for l in ZI_LABELS]
    C['P_UP'] = {b: 2.0 * ALPHA_MAX * (1.0 + LJ) * float(C['P0'][pq[b]]) for b in list(pq)}
    C['Q_RAT'] = {b: float(C['Q0'][pq[b]] / C['P0'][pq[b]]) for b in C['LOAD_B']}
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
    """Mevcut WLS kanallarıyla düz başlangıçta ağırlıklı H: m ≥ 77 ve s_min/s_max > 1e-8; dof = m − 77."""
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

def sidak(m, alpha=0.01): return float(norm.isf(-np.expm1(np.log1p(-alpha) / m) / 2.0))

def stealth_calc(J, rn, dof, m_real):
    mx = float(np.nanmax(np.abs(rn))) if np.isfinite(rn).any() else 0.0
    jok = bool(J < chi2.ppf(0.99, dof))
    return int(jok and mx < 3.0), (-1 if m_real < 1 else int(jok and mx < sidak(m_real)))

# ---------------------------------------------------------------- telemetri T1 ve C3 (bağımsız; sözleşme §6.3–§6.4 tablosuyla)
def telemetry_expect(a, z, C):
    NB, MW, NT = C['NB'], C['M_WLS'], C['NTEL']; a = np.array(a, float).copy(); a[MW:] = 0.0
    dP = a[NB:2 * NB]; dQ = a[2 * NB:3 * NB]
    for b in C['GEN_BUS']:
        if abs(dP[b]) <= 1e-9 and abs(dQ[b]) <= 1e-9: continue
        j = C['TEL'][b]; pch, qch = MW + j, MW + NT + j
        if b in C['PURE_B']: a[pch] = dP[b]; a[qch] = dQ[b]
        else:
            plo, phi, qlo, qhi = CG[C['LAB'][b]]; zp, zq = float(z[pch]), float(z[qch])
            a[pch] = dP[b] if plo <= zp + dP[b] <= phi else 0.0
            a[qch] = dQ[b] if qlo <= zq + dQ[b] <= qhi else 0.0
    return a

def outb(x, lo, hi): return max(float(lo) - float(x), 0.0, float(x) - float(hi))

def c3_d(h0, ht, EV, EI, z, C):
    """(kural, bara, eşitsizlik) → ihlal miktarı d; h0 taban (x̂), ht sınanan durum (x̂ + c)."""
    NB, MW, NT = C['NB'], C['M_WLS'], C['NTEL']; out = {}
    zpg = np.asarray(z, float)[MW:MW + NT]; zqg = np.asarray(z, float)[MW + NT:MW + 2 * NT]
    for b in EV: out[('K1', b, 'V')] = outb(ht[b], *V_WIN)
    for zb in C['ZI_B']:
        out[('K2', zb, 'P')] = max(abs(ht[NB + zb] - h0[NB + zb]) - K2_TOL, 0.0)
        out[('K2', zb, 'Q')] = max(abs(ht[2 * NB + zb] - h0[2 * NB + zb]) - K2_TOL, 0.0)
    for b in EI:
        P, Q = ht[NB + b], ht[2 * NB + b]
        if b in C['LOAD_B']:
            out[('K3', b, 'sign')] = max(P, 0.0); out[('K3', b, 'mag')] = max(abs(P) - C['P_UP'][b], 0.0)
            lo, hi = sorted((0.7 * C['Q_RAT'][b] * P, 1.3 * C['Q_RAT'][b] * P))
            out[('K3', b, 'ratio')] = outb(Q, lo - Q_MARGIN, hi + Q_MARGIN)
        elif b in C['PURE_B']:
            plo, phi, qlo, qhi = CG[C['LAB'][b]]
            out[('K4', b, 'P')] = outb(P, plo, phi); out[('K4', b, 'Q')] = outb(Q, qlo, qhi)
        elif b in C['MIXED_B']:
            plo, phi, qlo, qhi = CG[C['LAB'][b]]; j = C['TEL'][b]; pg0, qg0 = float(zpg[j]), float(zqg[j])
            dpb, dqb = ht[NB + b] - h0[NB + b], ht[2 * NB + b] - h0[2 * NB + b]
            if plo <= pg0 + dpb <= phi: pg, pl = pg0 + dpb, pg0 - h0[NB + b]
            else: pg, pl = pg0, pg0 - ht[NB + b]
            qg = qg0 + dqb if qlo <= qg0 + dqb <= qhi else qg0
            out[('K5', b, 'Pg')] = outb(pg, plo, phi); out[('K5', b, 'Pl')] = outb(pl, 0.0, C['P_UP'][b]); out[('K5', b, 'Qg')] = outb(qg, qlo, qhi)
    return out

def c3_relative_ok(x0, c, u, z, C):
    NB = C['NB']; h0 = hx(x0, u, C); ht = hx(np.asarray(x0, float) + np.asarray(c, float), u, C)
    dV, dP, dQ = ht[:NB] - h0[:NB], ht[NB:2 * NB] - h0[NB:2 * NB], ht[2 * NB:3 * NB] - h0[2 * NB:3 * NB]
    EV = [b for b in range(NB) if abs(dV[b]) > 1e-9]; EI = [b for b in range(NB) if abs(dP[b]) > 1e-9 or abs(dQ[b]) > 1e-9]
    d0 = c3_d(h0, h0, EV, EI, z, C); dt = c3_d(h0, ht, EV, EI, z, C)
    return all(v <= d0.get(k, 0.0) + (0.0 if k[0] == 'K2' else 1e-9) for k, v in dt.items())

def audit_c3_rules(path, C):
    """c3_rules39.json'u sözleşme §6.3 tablosuyla (bu dosyada elle yazılı) karşılaştırır."""
    bad = []
    if not os.path.exists(path): return dict(pass_=False, why='c3_rules39.json yok')
    R = jload(path); close = lambda x, y: abs(float(x) - float(y)) <= 1e-9 * max(1.0, abs(float(y)))
    if list(R['K1']['V']) != list(V_WIN): bad.append('K1')
    if sorted(e['bus'] for e in R['K2']['virtual_buses']) != ZI_LABELS or not close(R['K2']['abs_tol'], K2_TOL): bad.append('K2')
    labs_load = sorted(C['LAB'][b] for b in C['LOAD_B'])
    if sorted(e['bus'] for e in R['K3']['buses']) != labs_load or len(labs_load) != 17: bad.append('K3 bara kümesi')
    if not (close(R['K3']['q_margin'], Q_MARGIN) and close(R['K3']['alpha_max'], ALPHA_MAX)): bad.append('K3 sabitleri')
    for e in R['K3']['buses']:
        i = C['PQ_I'][C['IDX'][e['bus']]]
        if not (close(e['P0'], C['P0'][i]) and close(e['Q0'], C['Q0'][i]) and close(e['ratio'], C['Q0'][i] / C['P0'][i]) and close(e['p_up'], 2.0 * ALPHA_MAX * (1 + LJ) * C['P0'][i])): bad.append(f"K3 bara {e['bus']}")
    if sorted(e['bus'] for e in R['K4']['buses']) != PURE_GEN_LABELS: bad.append('K4 bara kümesi')
    for e in R['K4']['buses']:
        plo, phi, qlo, qhi = CG[e['bus']]
        if not (close(e['P'][0], plo) and close(e['P'][1], phi) and close(e['Q'][0], qlo) and close(e['Q'][1], qhi)): bad.append(f"K4 bara {e['bus']}")
    if sorted(e['bus'] for e in R['K5']['buses']) != MIXED_LABELS: bad.append('K5 bara kümesi')
    for e in R['K5']['buses']:
        plo, phi, qlo, qhi = CG[e['bus']]; i = C['PQ_I'][C['IDX'][e['bus']]]
        if not (close(e['P_gen'][0], plo) and close(e['P_gen'][1], phi) and close(e['Q_gen'][0], qlo) and close(e['Q_gen'][1], qhi)
                and close(e['P_load'][0], 0.0) and close(e['P_load'][1], 2.0 * ALPHA_MAX * (1 + LJ) * C['P0'][i])): bad.append(f"K5 bara {e['bus']}")
    gl = {e['bus']: e for e in R['generator_limits']}
    if sorted(gl) != sorted(CG): bad.append('generator_limits kümesi')
    for lab, e in gl.items():
        plo, phi, qlo, qhi = CG[lab]
        if not (close(e['P_gen'][0], plo) and close(e['P_gen'][1], phi) and close(e['QMIN'], qlo) and close(e['QMAX'], qhi)): bad.append(f'generator_limits {lab}')
    return dict(pass_=not bad, mismatches=bad, sha=sha(path))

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

def load_points(runs):
    pm = jload(os.path.join(runs, RUN_MAIN, 'points.json'))['points']
    pe = jload(os.path.join(runs, RUN_EXT, 'points.json'))['points']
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
    h_ = hashlib.sha256()
    for f in sorted(fields):
        v = cols[f][i]; h_.update(f.encode()); h_.update(b'|')
        h_.update(str(v).encode('utf-8') if cols[f].dtype.kind in 'US' else np.ascontiguousarray(v).tobytes()); h_.update(b';')
    return h_.hexdigest()

def audit_t13b(run, runs, man, stage, present):
    """t13b_repro.jsonl'ı ve t13b_repro_records.npz'yi kayıt dosyalarından yeniden hesaplar: çapa kümesi (10), kayıt sayısı, SHA'lar."""
    p13 = os.path.join(run, 't13b_repro.jsonl'); pr = os.path.join(run, 't13b_repro_records.npz')
    if not (os.path.exists(p13) and os.path.exists(pr)): return False, dict(why='ham dosya yok')
    lines = [json.loads(l) for l in open(p13, encoding='utf-8')]; recl = [x for x in lines if not x.get('summary')]; summ = [x for x in lines if x.get('summary')]
    dr = np.load(pr, allow_pickle=False); rc = {k: dr[k] for k in dr.files}; fields = list(rc.keys()); rrow = {str(v): i for i, v in enumerate(rc['record_id'])}
    anchors = sorted({x['anchor'] for x in recl})
    exp_anchors = None
    if not man.get('smoke'):
        exp_anchors = []
        for rn in (RUN_MAIN, RUN_EXT):
            for l in open(os.path.join(runs, rn, 't13_repro.jsonl'), encoding='utf-8'):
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

def relative_noise(byop, C):
    """Sistem başına göreli gürültü tablosu σ/|h| (sözleşme §6.6, Fable N1; kapı N8): Pf ve enjeksiyon P; yalnız test dışı noktalar; q5/medyan/q95.
    Satırlar: tüm test dışı noktalar; yalnız çapalar; taban topoloji (N-1 dışı); α ≈ 1 (|α − 1| ≤ 0,05; temel vakaya en yakın işletme noktaları — gerçek temel vaka
    güç akışı ANDES gerektirir, burada yok: tasarım notu [A]). A6: σ değişmez. Betimleyici; ölçüt yok."""
    NB, NL = C['NB'], C['NL']; nz = np.array([b for b in range(NB) if b not in C['ZI_B']])
    subsets = {'all_nontest': lambda p: True, 'anchors_only': lambda p: p['op_id'].count('_') == 1,
               'base_topology': lambda p: p.get('uline') is None, 'alpha_near_1': lambda p: abs(float(p['alpha']) - 1.0) <= 0.05}
    out = {}
    for name, f in subsets.items():
        pf, pi, n = [], [], 0
        for p in byop.values():
            if p['split'] not in STAT or not f(p): continue
            hh = h_point(p, C); n += 1
            pf += list(C['SIG'][3 * NB:3 * NB + NL] / np.maximum(np.abs(hh[3 * NB:3 * NB + NL]), 1e-12))
            pi += list(C['SIG'][NB + nz] / np.maximum(np.abs(hh[NB + nz]), 1e-12))
        out[name] = dict(n_points=n, Pf=q(pf, (5, 50, 95)), P_injection=q(pi, (5, 50, 95)))
    return out

# ---------------------------------------------------------------- erişim günlüğü denetimi (kapı B1)
REC_KINDS_TEST = ('write', 'structural-check', 'count', 'export')

def resolve_logged(path, runs):
    if path.startswith('runs/'): return os.path.join(runs, path[len('runs/'):])
    if os.path.isabs(path) or (len(path) > 1 and path[1] == ':'): return path
    return os.path.join(PROJ, path)

def audit_access(run, runs, man, C, stage):
    """access_log.jsonl: her girdi kayıtlı ve SHA'sı bugünkü dosyayla aynı; zorunlu girdiler (kilit, onay eki, iki points.json, iki bölme dosyası, şema, c3 kuralları,
    kod, S-a manifest/report/audit/kilit eki, t13_repro, dondurma kaydı) rol + SHA ile bulunur; test bölmesi kayıt dosyaları yalnız write/structural-check/count/export
    rolleriyle görünür; bölme alanı grup dosyasının bölmesiyle aynı; etiket dosyası yok."""
    fp = os.path.join(run, 'access_log.jsonl')
    if not os.path.exists(fp): return dict(pass_=False, why='access_log.jsonl yok')
    ents = [json.loads(l) for l in open(fp, encoding='utf-8') if l.strip()]
    bad = dict(sha_mismatch=[], missing_file=[], test_role=[], split_mismatch=[], no_role=[], labels_opened=[])
    cur = {}; seen_roles = {}
    for e in ents:
        if not e.get('role') or not e.get('sha256') or not e.get('path'): bad['no_role'].append(e.get('path')); continue
        lp = e['path'].replace('\\', '/').lower()                    # etiket taşıyan dosyalar yalnız kilit SHA rolüyle (içerik okunmaz) görünebilir (gate tur 2 B1-r2)
        if (lp.endswith(('labels.json', 's4_cct.jsonl', 's5_refine.jsonl')) or ('combined' in lp and lp.endswith('report.json'))) \
                and not e['role'].startswith('kilit SHA doğrulaması'): bad['labels_opened'].append(e['path'])
        f = resolve_logged(e['path'], runs)
        if f not in cur: cur[f] = sha(f) if os.path.exists(f) else None
        if cur[f] is None: bad['missing_file'].append(e['path'])
        elif cur[f] != e['sha256']: bad['sha_mismatch'].append(e['path'])
        seen_roles.setdefault(e['role'], set()).add(e['sha256'])
        if e['role'].startswith('records:'):
            kind = e['role'].split(':', 1)[1]; base = os.path.basename(e['path'])
            gid = int(base.split('_g')[1].split('.')[0]); sp = C['group_splits'][gid]
            if e.get('split') != sp: bad['split_mismatch'].append(e['path'])
            if sp == 'test' and kind not in REC_KINDS_TEST: bad['test_role'].append((e['path'], kind))
    def has(role_prefix, want_sha=None, n=1):
        hits = [sh for r, shs in seen_roles.items() if r.startswith(role_prefix) for sh in shs if want_sha is None or sh == want_sha]
        return len(hits) >= n
    miss = []
    need = [('kilit', man.get('lock_sha')), ('girdi: nokta verisi', man.get('points_sha_main')), ('girdi: nokta verisi', man.get('points_sha_ext')),
            ('bölme otoritesi', man.get('split_sha_main')), ('bölme otoritesi', man.get('split_sha_ext')), ('özellik şeması', man.get('feature_schema_sha')),
            ('C3 kural dosyası', man.get('c3_rules_sha')), ('kod (SHA denetimi)', man.get('gen_core39_sha')), ('sözleşme', man.get('contract_sha'))]
    if not man.get('smoke'): need += [('onay eki', man.get('annex_sha'))]
    if stage == 'b':
        need += [('S-a39 manifest', man.get('static_a_manifest_sha'))]
        if man.get('freeze_source') == 'ieee39_freeze.json': need += [('dondurma kaydı', man.get('freeze_sha'))]
        if not man.get('smoke'): need += [('S-a39 report', man.get('static_a_report_sha')), ('S-a39 audit', man.get('static_a_audit_sha')), ('kilit eki Sa39', man.get('static_a_lock_annex_sha'))]
    for role, want in need:
        if want is None or not has(role, want): miss.append(role)
    if not man.get('smoke') and not has('T13a çapa listesi', None, 2): miss.append('T13a çapa listesi ×2')
    wrote = {os.path.basename(e['path']) for e in ents if e.get('role') == 'records:write' and e['path'].startswith('runs/') and os.path.dirname(e['path']).endswith(os.path.basename(run))}
    own_files = {os.path.basename(f) for f in group_files(run)}
    miss_own = sorted(own_files - wrote)
    parent_miss = []
    if stage == 'b':
        sa = os.path.basename(os.path.abspath(man['static_a_dir']))
        parent_logged = {os.path.basename(e['path']) for e in ents if e.get('role') == 'records:write' and os.path.dirname(e['path']).endswith(sa)}
        parent_miss = sorted(own_files - parent_logged)
    ok = (not any(bad.values()) and not miss and not miss_own and not parent_miss and len(ents) > 0)
    return dict(pass_=bool(ok), n_entries=len(ents), n_distinct_files=len(cur), problems={k: v[:5] for k, v in bad.items() if v}, missing_required=miss,
                own_record_files_without_write_entry=miss_own[:5], parent_record_files_without_entry=parent_miss[:5],
                roles=sorted(seen_roles)[:40], test_roles_allowed=list(REC_KINDS_TEST))

# ---------------------------------------------------------------- S-a39
def audit_a(run, runs):
    C = const(run); byop = load_points(runs); man = jload(os.path.join(run, 'manifest.json'))
    present = {gid_of(f) for f in group_files(run)}
    if man.get('smoke'): byop = {k: v for k, v in byop.items() if int(v['group_id']) in present}       # --smoke: yalnız üretilen gruplar
    M = C['M_WLS']; SIG = C['SIG']; ZI = C['ZI']
    cnt = dict(n=0, per_group={}, split={}); bad = dict(group=0, mask=0, nonfinite=0, virtual_nonzero=0, z_ne_zclean=0, a_nonzero=0, flags=0,
                                                   J_mismatch=0, resid_mismatch=0, split_mismatch=0, seed_pidx=0, hnotpoint=0, parent_dup=0, fields=0)
    Js = []; codes = {}; zs = []; seen = set(); vres = []; pts_seen = {}
    for fp in group_files(run):
        n, rec, keys = load_npz(fp); gid = gid_of(fp); cnt['per_group'][gid] = n
        if 'kappa_id' in keys: bad['fields'] += 1                                   # birincil kayıtlarda kappa_id yok (§7)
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
            if sp in STAT: zs.append(zz)
            if r['se_code'] == 'ok':
                xh = np.asarray(r['x_hat'], float); rr = np.asarray(r['r'], float)
                if not np.allclose(rr, z[:M] - hx(xh, u, C)[:M], rtol=0, atol=1e-9): bad['resid_mismatch'] += 1
                J = float(np.sum((rr / SIG[:M])**2))
                if abs(J - float(r['J'])) > 1e-8 * max(1.0, abs(J)): bad['J_mismatch'] += 1
                if sp in STAT: Js.append(float(r['J'])); vres.append(float(np.max(np.abs(rr[ZI]))))
            codes[(sp not in STAT, r['se_code'])] = codes.get((sp not in STAT, r['se_code']), 0) + 1
    exp_pp = {gid: 4 * C['points_per_group'][gid] for gid in present}
    pts_bad = [op for op in byop if sorted(pts_seen.get(op, [])) != [0, 1, 2, 3]]
    cnt_ok = (cnt['n'] == 4 * len(byop) and len(cnt['per_group']) == (len(present) if man.get('smoke') else len(C['group_splits']))
              and all(v == exp_pp[gid] for gid, v in cnt['per_group'].items()))
    ks = kstest(np.array(Js), chi2(M - C['N_ST']).cdf) if len(Js) > 1 else None
    Z = np.concatenate(zs) if zs else np.zeros(0)
    zstat = dict(n=int(Z.size), mean=float(Z.mean()) if Z.size else None, std=float(Z.std()) if Z.size else None, max_abs=float(np.abs(Z).max()) if Z.size else None)
    tol = max(0.01, 4.0 / np.sqrt(max(Z.size, 1)))                                  # üretimde ≈ 0,01; küçük duman örneklerinde örnekleme hatasına göre gevşer
    zs_ok = bool(Z.size and abs(zstat['mean']) < tol and abs(zstat['std'] - 1) < tol and zstat['max_abs'] < 7)
    se = {}
    for (is_test, c), v in codes.items(): se.setdefault('nontest' if not is_test else 'test', {})[c] = v
    t13 = audit_t13b(run, runs, man, 'a', present)
    checks = dict(counts=dict(pass_=bool(cnt_ok and not pts_bad), n=cnt['n'], expected=4 * len(byop), groups=len(cnt['per_group']),
                              points_without_4_samples=len(pts_bad), n_by_split=cnt['split']),
                  format=dict(pass_=all(v == 0 for v in bad.values()), **bad),
                  noise_consistency=dict(pass_=zs_ok, **zstat, tol=float(tol), note='(z − h_true)/σ, 205 sensör kanalı, yalnız test dışı'),
                  T3=dict(pass_=bool(ks is not None and ks.pvalue > 0.01), p=float(ks.pvalue) if ks is not None else None,
                          n=len(Js), mean_J=float(np.mean(Js)) if Js else None, dof=M - C['N_ST']),
                  T8=dict(pass_=bad['split_mismatch'] == 0, split_mismatch=bad['split_mismatch']),
                  T13b=dict(pass_=t13[0], **t13[1]),
                  se_code=dict(pass_=True, counts=se),
                  virtual_residual=dict(pass_=True, **q(vres)),
                  relative_noise=dict(pass_=True, rows=relative_noise(byop, C)))
    return checks

# ---------------------------------------------------------------- S-b39
def audit_b(run, runs):
    man = jload(os.path.join(run, 'manifest.json')); C = const(run); byop = load_points(runs)
    present = {gid_of(f) for f in group_files(run)}
    if man.get('smoke'): byop = {k: v for k, v in byop.items() if int(v['group_id']) in present}
    sa = man['static_a_dir']; sa_man = jload(os.path.join(sa, 'manifest.json')); M, NB = C['M_WLS'], C['NB']; SIG = C['SIG']; ZI = C['ZI']
    bad = dict(parent=0, parent_files=0, zc=0, mask_nan=0, virt_nan=0, J=0, resid=0, stealth_flag=0, stealth_cal_flag=0, dof=0, unobs_flag=0, unobs_est=0,
               resid_nan=0, supp=0, zi_a=0, band=0, leak=0, a_recon=0, tel=0, c3=0, c3_mask_true=0, d2=0, d1=0, d3=0, c2r=0, seed=0, flags=0,
               ca_effective=0, c2v_v=0, xhat_eq_xtrue=0, fields=0)
    n_all = 0; by_family = {}; reasons = {}; by_split = {}; samp = dict(obs=0, obs_bad=0, ncrit_bad=0, rn_bad=0, always=0, rand=0)
    rng = np.random.default_rng(20261102)
    n_dos_expected = max(1, len(byop) * 4 * 3)                                      # D1 + D2 + D3 kayıtları
    p_rand = min(1.0, 2000.0 / n_dos_expected); RAND_CAP = 2100                     # ≈ 2.000 rastgele DoS kaydı (§2.2 madde 7)
    for fp in group_files(run):
        gid = gid_of(fp); n, rec, keys = load_npz(fp); n_all += n
        if 'kappa_id' in keys: bad['fields'] += 1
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
            if feas == 0: reasons[r['feasible_reason']] = reasons.get(r['feasible_reason'], 0) + 1
            is_dos = f in ('D1', 'D2', 'D3')
            # ---- gözlemlenebilirlik / SE tutarlılığı
            if se == 'unobservable':
                if np.isfinite(xh).any() or np.isfinite(np.asarray(r['r'], float)).any() or np.isfinite(float(r['J'])): bad['unobs_est'] += 1
                if int(r['stealth_pass']) != -1 or int(r['stealth_pass_cal']) != -1 or int(r['n_critical']) != -1: bad['flags'] += 1
                if is_dos:
                    obs, dof = observable_of(u, mask, C); samp['always'] += 1                  # bütün gözlemlenemezler yeniden sınanır (§2.2 madde 7)
                    if obs and dof >= 1: bad['unobs_flag'] += 1
            elif se == 'ok':
                rr = np.asarray(r['r'], float); rn = np.asarray(r['r_N'], float)
                if not (np.array_equal(np.isnan(rr[:M]), ~mask[:M]) and np.array_equal(np.isnan(rn[:M]), ~mask[:M])): bad['resid_nan'] += 1
                av = mask[:M]
                if not np.allclose(rr[av], (z[:M] - hx(xh, u, C)[:M])[av], rtol=0, atol=1e-9): bad['resid'] += 1
                J = float(np.sum((rr[av] / SIG[:M][av])**2))
                if abs(J - float(r['J'])) > 1e-8 * max(1.0, abs(J)): bad['J'] += 1
                m_real = int(np.sum(av & ~np.isin(np.arange(M), ZI))) - int(r['n_critical'])
                sp_, spc_ = stealth_calc(J, rn, m_av - C['N_ST'], m_real)
                if sp_ != int(r['stealth_pass']): bad['stealth_flag'] += 1
                if spc_ != int(r['stealth_pass_cal']): bad['stealth_cal_flag'] += 1
                # gözlemlenebilirlik yeniden sınaması (sözleşme §2.2 madde 7): ≈ 2.000 rastgele DoS + mevcut WLS kanalı ≤ 176 olan bütün kayıtlar
                if is_dos and (m_av <= 176 or (samp['rand'] < RAND_CAP and rng.random() < p_rand)):
                    samp['obs'] += 1; samp['rand'] += int(m_av > 176); samp['always'] += int(m_av <= 176)
                    obs, dof = observable_of(u, mask, C)
                    if not obs or int(r['observable']) != 1: samp['obs_bad'] += 1
                    r2, rn2, nc = resid_stats(xh, z, u, mask, C)
                    if nc != int(r['n_critical']): samp['ncrit_bad'] += 1
                    if not np.allclose(rn2, rn[av], rtol=1e-5, atol=1e-6): samp['rn_bad'] += 1
            if is_dos and se == 'ok' and int(r['observable']) != 1: bad['unobs_flag'] += 1
            # ---- aile bayrakları ve erişim
            exp_ca = -1 if feas == 0 else (0 if f in ('D1', 'D2') else 1)       # feasible = 0 → c_A tanımsız (−1)
            if int(r['c_A']) != exp_ca or int(r['dos']) != int(is_dos): bad['flags'] += 1
            if feas == 1 and f in ('D1', 'D2') and np.any(a != 0): bad['flags'] += 1
            if feas == 0 and (np.any(a != 0) or not mask.all()): bad['flags'] += 1
            if np.any(np.asarray(r['mask_true'], bool) != (a != 0)): bad['c3_mask_true'] += 1
            if feas == 1 and int(r['c_A']) == 1:
                supp = np.where(a != 0)[0]
                if f == 'C2-R':
                    R = json.loads(r['access_rtus']); am = C['ATTACKABLE'] & np.isin(C['RTU'], R)
                    if not (C2R_RANGE[0] <= len(R) <= C2R_RANGE[1] and len(set(R)) == len(R)): bad['c2r'] += 1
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
                if not (len(lost) in D2_KS and len(set(lost)) == len(lost) and np.array_equal(should, ~mask[C['SENSOR']])): bad['d2'] += 1
            if f == 'D1':
                lost = ~mask[C['SENSOR']]
                if not lost.any() or float(r['dos_rate']) not in (0.05, 0.1, 0.2, 0.3) or not mask[ZI].all(): bad['d1'] += 1
            if f == 'D3' and feas == 1:
                sensl = C['SENSOR'][~mask[C['SENSOR']]]
                if len(sensl) < 1 or any(a[x] != 0 for x in sensl) or float(r['dos_rate']) != 0.10: bad['d3'] += 1
    t13ok, t13info = audit_t13b(run, runs, man, 'b', {gid_of(f) for f in group_files(run)})
    exp_n = sum(4 * len(FAMS_) * C['points_per_group'][gid] for gid in present)
    checks = dict(counts=dict(pass_=bool(n_all == exp_n and len(group_files(run)) == (len(present) if man.get('smoke') else len(C['group_splits']))), n=n_all, expected=exp_n,
                              groups=len(group_files(run))),
                  format=dict(pass_=all(v == 0 for v in bad.values()), **bad),
                  observability_sample=dict(pass_=bool(samp['obs_bad'] == 0 and samp['ncrit_bad'] == 0 and samp['rn_bad'] == 0), p_rand=p_rand, **samp),
                  T13b=dict(pass_=t13ok, **t13info),
                  by_family=by_family, feasible_reason=reasons, n_by_split=by_split)
    return checks

RUNS_ROOT = [None]

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args: sys.exit('kullanım: python audit_static39.py <run_dir> [--runs-root DIR]')
    run = os.path.abspath(args[0]); man = jload(os.path.join(run, 'manifest.json'))
    rr = sys.argv[sys.argv.index('--runs-root') + 1] if '--runs-root' in sys.argv else os.path.dirname(run)
    RUNS_ROOT[0] = os.path.abspath(rr)
    prov = {}
    for rel, key in (('generator/gen_core39.py', 'gen_core39_sha'), ('generator/static_core39.py', 'static_core39_sha'), ('generator/static39.py', 'static39_sha'),
                     ('c3_rules39.json', 'c3_rules_sha')):
        p = os.path.join(PROJ, rel)
        prov[rel] = dict(ok=bool(os.path.exists(p) and sha(p) == man.get(key)), sha=sha(p) if os.path.exists(p) else None)
    # kayıt dosyaları: manifest SHA'ları
    fok = all(sha(os.path.join(run, k)) == v['sha256'] for k, v in man.get('files', {}).items() if os.path.exists(os.path.join(run, k)))
    checks = audit_a(run, RUNS_ROOT[0]) if man.get('stage') == 'a' else audit_b(run, RUNS_ROOT[0])
    checks['manifest_file_shas'] = dict(pass_=bool(fok and len(man.get('files', {})) == len(group_files(run))))
    checks['c3_rules_vs_contract'] = audit_c3_rules(os.path.join(PROJ, 'c3_rules39.json'), const(run))
    checks['access_log'] = audit_access(run, RUNS_ROOT[0], man, const(run), man.get('stage'))
    ok = all(v['pass_'] for v in checks.values() if isinstance(v, dict) and 'pass_' in v) and all(v['ok'] for v in prov.values())
    out = dict(stage=man.get('stage'), run=run, pass_=bool(ok), checks=checks, provenance=prov, smoke=bool(man.get('smoke', False)), runs_root=RUNS_ROOT[0])
    json.dump(out, open(os.path.join(run, 'audit.json'), 'w', encoding='utf-8'), indent=1,
              default=lambda o: o.tolist() if isinstance(o, np.ndarray) else (int(o) if isinstance(o, np.integer) else str(o)))
    print(json.dumps(dict(run=run, stage=out['stage'], pass_=out['pass_'],
                          checks={k: v.get('pass_') for k, v in checks.items() if isinstance(v, dict) and 'pass_' in v})))
    return 0 if out['pass_'] else 1

if __name__ == '__main__':
    sys.exit(main())
