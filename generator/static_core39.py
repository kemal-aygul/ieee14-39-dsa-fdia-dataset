# IEEE39 statik türev çekirdeği: S-a39 (gürültülü temiz ölçüm + WLS-SSE) ve S-b39 (C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3).
# static_core.py'nin (IEEE14) IEEE39 uyarlaması: on_kayit/IEEE39_VERI_SOZLESMESI.md §2.2 (1–12), §5–§7. gen_core39.py yalnız içe aktarılır
# (değiştirilmez); gen_core (IEEE14) içe aktarılmaz. Kayıt yazımı ve dışa aktarım burada; sürücü static39.py, denetçi audit_static39.py,
# kod sınaması code_test_static39.py. Tasarım notu ve karar eşlemesi: plan_taslak/IEEE39_STATIK_KOD_NOTU.md.
import os
BLAS_VARS = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')
for _v in BLAS_VARS: os.environ[_v] = '1'              # sözleşme §9 / AGENTS kural 7: BLAS = 1; numpy'dan önce (zorla, setdefault değil)
import sys
if not __debug__: raise SystemExit('static_core39: -O ile çalıştırılamaz (sözleşme §2.2 madde 12; assert\'ler kapı sayılmaz)')
import re, json, hashlib, numpy as np
from scipy.stats import chi2, norm
import gen_core39 as g

SEED = 20261105                                          # IEEE39 nokta tohumu (sözleşme §5.2; v0.2 §9)
HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.normpath(os.path.join(HERE, '..', 'feature_schema_ieee39_1.3.0.json'))
C3_RULES_PATH = os.path.normpath(os.path.join(HERE, '..', 'c3_rules39.json'))
M, NB, NL, NST = g.M_WLS, g.NB, g.NL, g.N_ST             # 209, 39, 46, 77
NTEL = 10                                                # jeneratör telemetri makinesi sayısı (sıra: slack 39, sonra PV 30 … 38)
ZI = np.asarray(g.ZI, int)                               # 24 sanal kanal (12 sıfır enjeksiyonlu bara × P, Q)
KIND = g.KIND
SIG = g.SIG
SENSOR = np.where(g.ATTACKABLE)[0]                       # 205 sensör kanalı (185 gerçek WLS + 20 telemetri; sanal kanallar hariç)
REF = int(g.REF)
BUS_LABEL = [int(x) for x in g._net.Bus.idx.v]           # sıfır tabanlı dizin → vaka bara adı (1 … 39)
GEN_BUS = [REF] + [int(b) for b in g.PV_BUS]             # sıfır tabanlı: slack (ad 39), PV (ad 30 … 38) — telemetri sırası
GEN_TEL = {b: j for j, b in enumerate(GEN_BUS)}
PQ_INDEX = {int(b): i for i, b in enumerate(g.PQ_BUS)}
PV_INDEX = {int(b): i for i, b in enumerate(g.PV_BUS)}
GEN_PURE = [b for b in GEN_BUS if b not in PQ_INDEX]     # saf üretim baraları: ad 30, 32–38 (sözleşme §6.3 K4, §6.4)
MIXED = [b for b in GEN_BUS if b in PQ_INDEX]            # karma baralar: ad 31 (PV + yük) ve 39 (slack + yük) (K5; A8-K3 ayrışımı)
LOAD_PURE = [int(b) for b in g.PQ_BUS if int(b) not in GEN_BUS]   # saf yük baraları: 17 bara (K3)
ZI_BUS_IDX = [int(g.BIDX[b]) for b in g.ZI_BUSES]        # 12 sanal bara (sıfır tabanlı); K2
ALPHA_MAX = float(g.ALPHA_MAX)                           # 1,05 (IEEE39 aralığı; K3/K5)
P_UP = {b: 2.0 * ALPHA_MAX * (1.0 + float(g.LJ)) * float(g.P0[PQ_INDEX[b]]) for b in LOAD_PURE + MIXED}   # 2,0 × α_max × 1,05 × P0_k
Q_RAT = {b: float(g.Q0[PQ_INDEX[b]] / g.P0[PQ_INDEX[b]]) for b in LOAD_PURE}   # Q0/P0 (bara 24'te Q0 < 0 → oran < 0)
VLO, VHI = float(g.VLO), float(g.VHI)                    # K1: [0,90; 1,10]
Q_MARGIN = 3.0 * 0.03                                    # 0,09 pu = 3 σ_Q (K3)
K2_TOL = 1e-8                                            # K2: pay yok (§2.2 madde 4)
N_SENS = len(SENSOR)
MAX_TRIES = 20
C2R_SIZES = (8, 9, 10, 11)                               # A39-1 (a) [K, 3 Kasım]: |R| ∈ {8,9,10,11}, eşit olasılık
D2_K = (2, 4)                                            # A39-2 (c) [K, 3 Kasım]: k ∈ {2, 4}, olasılık 2/3 ve 1/3
D2_K_MAX = max(D2_K)
D2_STOP_THR, D1_STOP_THR = 0.15, 0.10                    # durdurma eşikleri: D2 en büyük k > %15 (A39-2 (c)); D1 p = 0,30 > %10 (§6.5)
D_STOP_MIN_N = 100                                       # §2.2 madde 3: en az 100 kayıt

# GEN_LIM: jeneratör sınırları (K4, K5, §6.4 T1) VAKADAN tanımlanır (gen_core39'da modül düzeyinde QMIN/QMAX yok; sözleşme §6.3 son paragraf).
# p: P_gen aralığı (PV: [0,55; 1,00] × pmax; slack: [SLACK_LO, SLACK_HI]); q: [qmin, qmax] (vaka).
_PVQMIN = np.asarray(g._net.PV.qmin.v, float); _PVQMAX = np.asarray(g._net.PV.qmax.v, float)
GEN_LIM = {int(b): dict(p=(float(g.PV_LO[j]), float(g.PV_HI[j])), q=(float(_PVQMIN[j]), float(_PVQMAX[j]))) for j, b in enumerate(g.PV_BUS)}
GEN_LIM[REF] = dict(p=(float(g.SLACK_LO), float(g.SLACK_HI)), q=(float(g._net.Slack.qmin.v[0]), float(g._net.Slack.qmax.v[0])))

# Sözleşme §6.3 jeneratör sınırları tablosu (ad: P_lo, P_hi, QMIN, QMAX). Vakadan türetilen GEN_LIM bununla karşılaştırılır; fark varsa sözleşme
# geçerlidir ve kod düzeltilir (§6.3: "Fark varsa sözleşme geçerlidir"). Tablo burada AYRICA elle yazılmıştır (vakadan türetilmez).
CONTRACT_GEN = {30: (5.72, 10.4, -0.58084, 1.5318), 31: (3.575, 6.5, -1.22665, 4.29804), 32: (4.125, 7.5, -1.80218, 4.46722),
                33: (3.751, 6.82, -2.1378, 5.48208), 34: (3.025, 5.5, -1.88028, 6.11495), 35: (3.8335, 6.97, -2.34972, 5.93788),
                36: (3.2725, 5.95, -2.49132, 5.68372), 37: (3.102, 5.64, -2.16122, 4.43468), 38: (4.7575, 8.65, -3.56889, 8.34775),
                39: (3.0, 9.0, -1.73261, 5.7485)}
CONTRACT_ZI_LABELS = [1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22]
CONTRACT_MIXED_LABELS = [31, 39]
CONTRACT_GEN_PURE_LABELS = [30, 32, 33, 34, 35, 36, 37, 38]

def contract_mismatches(tol=1e-9):
    """Vakadan türetilen sabitler ile sözleşme §6.3 tablosu/sınıfları arasındaki farklar (boş liste = uyumlu)."""
    bad = []
    for b in GEN_BUS:
        lab = BUS_LABEL[b]; want = CONTRACT_GEN.get(lab)
        if want is None: bad.append(f'bara {lab}: sözleşme tablosunda yok'); continue
        got = (*GEN_LIM[b]['p'], *GEN_LIM[b]['q'])
        for nm, x, y in zip(('P_lo', 'P_hi', 'QMIN', 'QMAX'), got, want):
            if abs(x - y) > tol * max(1.0, abs(y)): bad.append(f'bara {lab} {nm}: vaka {x} ≠ sözleşme {y}')
    if sorted(CONTRACT_GEN) != sorted(BUS_LABEL[b] for b in GEN_BUS): bad.append('jeneratör bara kümesi sözleşmeyle aynı değil')
    if sorted(BUS_LABEL[b] for b in MIXED) != CONTRACT_MIXED_LABELS: bad.append(f'karma baralar {sorted(BUS_LABEL[b] for b in MIXED)} ≠ {CONTRACT_MIXED_LABELS}')
    if sorted(BUS_LABEL[b] for b in GEN_PURE) != CONTRACT_GEN_PURE_LABELS: bad.append('saf üretim baraları sözleşmeyle aynı değil')
    if sorted(BUS_LABEL[b] for b in ZI_BUS_IDX) != CONTRACT_ZI_LABELS: bad.append('sanal bara kümesi sözleşmeyle aynı değil')
    if len(LOAD_PURE) != 17: bad.append(f'saf yük barası sayısı {len(LOAD_PURE)} ≠ 17')
    if [BUS_LABEL[b] for b in GEN_BUS] != [int(x) for x in g.GEN_BUS]: bad.append('GEN_BUS sırası gen_core39.GEN_BUS ile aynı değil')
    if not (VLO == 0.90 and VHI == 1.10): bad.append('K1 penceresi [0,90; 1,10] değil')
    if abs(ALPHA_MAX - 1.05) > 1e-12 or abs(g.LJ - 0.05) > 1e-12: bad.append('α_max/LJ ≠ 1,05/0,05')
    return bad

# ---------------------------------------------------------------- yardımcılar
def rng_of(*key):
    return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=key))

_ANCHOR = re.compile(r'^g(\d+)_d(\d+)$')
_NBR = re.compile(r'^g(\d+)_d(\d+)_(drift|loadstep|n1)(\d+)$')

def pidx_of(op_id):
    """Çapa 0; komşu 1 + sonek sırası (drift0→1, loadstep1→2, loadstep2→3, loadstep3→4, n14→5)."""
    m = _ANCHOR.match(op_id)
    if m: return 0
    m = _NBR.match(op_id)
    if not m: raise ValueError(f'op_id çözülemedi: {op_id}')
    return 1 + int(m.group(4))

def split_op(op_id):
    """(gid, dispatch_id, pidx) — op_id sonek eşlemesi (S-T11)."""
    m = _ANCHOR.match(op_id)
    if m: return int(m.group(1)), int(m.group(2)), 0
    m = _NBR.match(op_id)
    if not m: raise ValueError(f'op_id çözülemedi: {op_id}')
    return int(m.group(1)), int(m.group(2)), 1 + int(m.group(4))

def flat_start(): return np.r_[np.zeros(NB - 1), np.ones(NB)]

def chi2_crit(dof): return float(chi2.ppf(0.99, dof))

def sidak_z(m, alpha=0.01):
    """Šidák: m bağımsız |N(0,1)|'in en büyüğünün aşma olasılığı alpha ⇒ z = Φ⁻¹((1 + (1−α)^(1/m)) / 2) (sözleşme §6.6 stealth_pass_cal)."""
    return float(norm.isf(-np.expm1(np.log1p(-alpha) / m) / 2.0))

def stealth_flags(J, rN, dof, m_real):
    """(stealth_pass, stealth_pass_cal). stealth_pass = J < χ²(0,99; dof) ∧ max|r_N| < 3 (eski, süreklilik için); stealth_pass_cal: eşik z_Šidák(m; %1),
    m = mevcut gerçek WLS kanalı − n_critical (sözleşme §6.6). m < 1 ise −1 (tanımsız)."""
    rn = np.abs(np.asarray(rN, float)); rn = rn[np.isfinite(rn)]; mx = float(rn.max()) if rn.size else 0.0
    jok = bool(J < chi2_crit(dof))
    sp = int(jok and mx < 3.0)
    spc = -1 if m_real < 1 else int(jok and mx < sidak_z(m_real))
    return sp, spc

def _nan_arr(n): return np.full(n, np.nan)

_ZI_IN_WLS = np.isin(np.arange(M), ZI)

# ---------------------------------------------------------------- WLS (maskeli)
def wls_masked(z, u, mask, x0=None, maxit=20, tol=1e-6):
    """g.wls ile aynı işlem sırası; yalnız mask[:M] açık WLS kanalları kullanılır.
    Tam maskede ve x0 yokken g.wls(z,u) ile bit düzeyinde aynıdır (S-T0)."""
    avail = np.asarray(mask[:M], bool)
    zw = z[:M]
    xs = flat_start() if x0 is None else np.array(x0, float)
    try:
        for it in range(maxit):
            Hm = g.jac(xs, u)[avail, :]; rr = (zw - g.hx(xs, u))[avail]; Wa = g.W[avail]
            G = Hm.T @ (Wa[:, None] * Hm)
            try: dx = np.linalg.solve(G, Hm.T @ (Wa * rr))
            except np.linalg.LinAlgError: return dict(se_code='singular', iters=it + 1, dof=int(avail.sum()) - NST)
            xs = xs + dx
            if np.max(np.abs(dx)) < tol: break
        else: return dict(se_code='nonconv', iters=maxit, dof=int(avail.sum()) - NST)
        Hm = g.jac(xs, u)[avail, :]; rr = (zw - g.hx(xs, u))[avail]; Wa = g.W[avail]
        G = Hm.T @ (Wa[:, None] * Hm)
        Om = np.diag(1 / Wa) - Hm @ np.linalg.solve(G, Hm.T); dO = np.diag(Om)
    except np.linalg.LinAlgError:
        return dict(se_code='singular', iters=maxit, dof=int(avail.sum()) - NST)
    r = _nan_arr(M); r[avail] = rr
    r_N = _nan_arr(M)
    r_N[avail] = np.where(dO > 1e-10, rr / np.sqrt(np.clip(dO, 1e-12, None)), 0.0)
    av_idx = np.where(avail)[0]
    n_crit = int(np.sum((dO <= 1e-10) & ~np.isin(av_idx, ZI)))
    return dict(se_code='ok', x_hat=xs, r=r, r_N=r_N, J=float(np.sum(Wa * rr**2)), iters=it + 1,
                dof=int(avail.sum()) - NST, n_critical=n_crit, omega=dO, avail=avail)

_HFLAT = {}
def flat_jac(u):
    """Düz başlangıçta Jacobian; dal durumu u başına önbellek (aynı girdi → aynı değer; yalnız hız)."""
    k = np.asarray(u, float).tobytes(); H = _HFLAT.get(k)
    if H is None:
        if len(_HFLAT) > 64: _HFLAT.clear()
        H = g.jac(flat_start(), u); _HFLAT[k] = H
    return H

def observability(u, mask):
    """Ağırlıklı H'nin tekil değerleri: s_min/s_max > 1e-8 ve m_avail ≥ 77 (sözleşme §6.5 gözlemlenebilirlik)."""
    avail = np.asarray(mask[:M], bool); m = int(avail.sum()); dof = m - NST
    if m < NST: return False, dof
    H = flat_jac(u)[avail, :]
    Hw = np.sqrt(g.W[avail])[:, None] * H
    sv = np.linalg.svd(Hw, compute_uv=False)
    if not np.isfinite(sv).all() or sv.max() <= 0: return False, dof
    return bool(sv.min() / sv.max() > 1e-8), dof

def se_eval(z, u, mask):
    """Gözlemlenebilirlik + WLS; alanlar kayıt sözlüğüne yazılır. Gözlemlenemez: stealth_pass = stealth_pass_cal = n_critical = −1 (§2.2 madde 5)."""
    obs, dof = observability(u, mask)
    out = dict(dof=int(dof), observable=int(obs))
    if (not obs) or dof < 1:
        out.update(se_code='unobservable', x_hat=_nan_arr(NST), r=_nan_arr(M), r_N=_nan_arr(M),
                   J=float('nan'), iters=0, n_critical=-1, stealth_pass=-1, stealth_pass_cal=-1)
        return out
    s = wls_masked(z, u, mask)
    out.update(iters=int(s.get('iters', 0)), se_code=s['se_code'], n_critical=s.get('n_critical', -1))
    if s['se_code'] == 'ok':
        m_real = int(np.sum(np.asarray(mask[:M], bool) & ~_ZI_IN_WLS)) - int(s['n_critical'])
        sp, spc = stealth_flags(s['J'], s['r_N'], dof, m_real)
        out.update(x_hat=s['x_hat'], r=s['r'], r_N=s['r_N'], J=float(s['J']), stealth_pass=sp, stealth_pass_cal=spc)
    else:
        out.update(x_hat=_nan_arr(NST), r=_nan_arr(M), r_N=_nan_arr(M), J=float('nan'), stealth_pass=-1, stealth_pass_cal=-1)
    return out

# ---------------------------------------------------------------- sinsi saldırı (§6.1)
def _angle_col(i): return int(i) if int(i) < REF else int(i) - 1
def _v_col(i): return NB - 1 + int(i)

def attack_stealthy_masked(x0, u, target, rng, mask_mode, bus_pool, with_c=False, hz=None):
    """g.attack_stealthy'nin maskeli yeniden yazımı. Dönen: (a, zi_leak, tb, reason[, c]).
    mask_mode: 'full' bütün durum sütunları izinli; 'angle' izinli sütunlar bütün 38 açı sütunu (V sütunları sıfır; çekiliş hedef baraların
    açılarında, Newton/izdüşüm düzeltmesi bütün açı sütunlarında; §2.2 madde 1); 'tb' izinli sütunlar çekilen hedef baraların açı+V sütunları (C2-R).
    hz: önceden hesaplanmış jac(x0,u)[ZI] (aynı değer). Hedef bara kümesi slack (bara 39) hariç 38 bara (çağıran havuzu verir)."""
    if mask_mode not in ('full', 'angle', 'tb'): raise ValueError(f'mask_mode: {mask_mode}')
    pool = list(bus_pool)
    nt = int(rng.integers(1, min(3, len(pool)) + 1))
    tb = rng.choice(pool, nt, replace=False)
    tb = [int(b) for b in tb]
    acols = [_angle_col(b) for b in tb]; vcols = [_v_col(b) for b in tb]
    draw_cols = np.array(acols, int) if mask_mode == 'angle' else np.array(acols + vcols, int)
    if mask_mode == 'angle': allowed = np.array([_angle_col(b) for b in range(NB) if b != REF], int)
    elif mask_mode == 'tb': allowed = np.array(acols + vcols, int)
    else: allowed = np.arange(NST)
    Hz = g.jac(x0, u)[ZI] if hz is None else hz
    rk = np.linalg.matrix_rank(Hz) if mask_mode == 'full' else np.linalg.matrix_rank(Hz[:, allowed])
    if rk == len(allowed):
        c = np.zeros(NST)
        return (np.zeros(len(KIND)), float('nan'), tb, 'null_space_trivial', c) if with_c else (np.zeros(len(KIND)), float('nan'), tb, 'null_space_trivial')
    c = np.zeros(NST); c[draw_cols] = rng.normal(0, 1, len(draw_cols))
    if mask_mode == 'full':
        c = c - np.linalg.pinv(Hz) @ (Hz @ c)
    else:
        c[allowed] = c[allowed] - np.linalg.pinv(Hz[:, allowed]) @ (Hz[:, allowed] @ c[allowed])
    for _ in range(3):
        a = g.hx(x0 + c, u) - g.hx(x0, u); a[ZI] = 0
        c *= target / max(np.linalg.norm(a / SIG[:M]), 1e-12)
    for _ in range(5):
        if mask_mode == 'full':
            dz = g.hx(x0 + c, u)[ZI] - g.hx(x0, u)[ZI]
            c -= np.linalg.pinv(g.jac(x0 + c, u)[ZI]) @ dz
        else:
            Jz = g.jac(x0 + c, u)[ZI][:, allowed]
            dz = g.hx(x0 + c, u)[ZI] - g.hx(x0, u)[ZI]
            c[allowed] -= np.linalg.pinv(Jz) @ dz
    aw = g.hx(x0 + c, u) - g.hx(x0, u)
    leak = float(np.max(np.abs(aw[ZI]) / SIG[ZI])); aw[ZI] = 0
    a = np.zeros(len(KIND)); a[:M] = aw
    nrm = float(np.linalg.norm(a[:M] / SIG[:M]))
    if not (0.9 * target <= nrm <= 1.1 * target): reason = 'magnitude_out_of_band'
    elif leak > 1e-4: reason = 'zi_leak'
    else: reason = None
    return (a, leak, tb, reason, c) if with_c else (a, leak, tb, reason)

def attack_reject_reason(a, leak, target):
    """S-T13: bant ve sızıntı reddi (saldırı kurucusuyla aynı sıra)."""
    nrm = float(np.linalg.norm(np.asarray(a[:M], float) / SIG[:M]))
    if not (0.9 * target <= nrm <= 1.1 * target): return 'magnitude_out_of_band', nrm
    if leak > 1e-4: return 'zi_leak', nrm
    return None, nrm

# ---------------------------------------------------------------- telemetri T1 (§6.4)
def telemetry_expect(a, z):
    """a'nın enjeksiyon değişimlerinden telemetri kanallarını kurar; (a_yeni, değişen_kanallar).
    Saf üretim baraları (30, 32–38): a_Pg = ΔP_inj, a_Qg = ΔQ_inj. Karma 31 ve 39 (slack dahil): A8-K3 — değişim üretime (sınır içinde kalırsa), aksi hâlde yüke."""
    a = np.array(a, float)
    dP = a[NB:2 * NB]; dQ = a[2 * NB:3 * NB]
    changed = []
    for b in GEN_BUS:
        if abs(dP[b]) <= 1e-9 and abs(dQ[b]) <= 1e-9: continue
        j = GEN_TEL[b]; pch, qch = M + j, M + NTEL + j
        if b in GEN_PURE:
            a[pch] = dP[b]; a[qch] = dQ[b]
        else:
            (plo, phi), (qlo, qhi) = GEN_LIM[b]['p'], GEN_LIM[b]['q']
            zpg, zqg = float(z[pch]), float(z[qch])
            a[pch] = dP[b] if plo <= zpg + dP[b] <= phi else 0.0
            a[qch] = dQ[b] if qlo <= zqg + dQ[b] <= qhi else 0.0
        if a[pch] != 0: changed.append(int(pch))
        if a[qch] != 0: changed.append(int(qch))
    return a, changed

def apply_telemetry_T1(a, z):
    a, changed = telemetry_expect(a, z)
    return a, changed

def access_ok(a, allowed_mask):
    """supp(a) ⊆ A; sanal kanallar hiçbir erişimde yok."""
    supp = np.where(np.asarray(a, float) != 0)[0]
    return bool(np.all(allowed_mask[supp])) if supp.size else True, (int(supp[0]) if supp.size else None)

# ---------------------------------------------------------------- C3 göreli kurallar (§6.3)
def _out(x, lo, hi): return max(float(lo) - float(x), 0.0, float(x) - float(hi))

def _affected(h0, ht):
    dV, dP, dQ = ht[:NB] - h0[:NB], ht[NB:2 * NB] - h0[NB:2 * NB], ht[2 * NB:3 * NB] - h0[2 * NB:3 * NB]
    EV = [b for b in range(NB) if abs(dV[b]) > 1e-9]
    EI = [b for b in range(NB) if abs(dP[b]) > 1e-9 or abs(dQ[b]) > 1e-9]
    return EV, EI

def c3_values(h0, ht, EV, EI, z):
    """Etkilenen baralarda (kural, bara, eşitsizlik) → d. h0 taban, ht sınanan durum. K1 V, K2 12 sanal bara, K3 17 saf yük, K4 saf üretim, K5 karma 31/39."""
    zpg = np.asarray(z, float)[M:M + NTEL]; zqg = np.asarray(z, float)[M + NTEL:M + 2 * NTEL]
    keys, vals = [], []
    def add(k, v): keys.append(k); vals.append(float(v))
    for b in sorted(EV): add(('K1', b, 'V'), _out(ht[b], VLO, VHI))
    for zb in ZI_BUS_IDX:                                                # K2: her sanal bara için P ve Q (pay yok; |Δ| ≤ 1e-8)
        add(('K2', zb, 'P'), max(abs(ht[NB + zb] - h0[NB + zb]) - K2_TOL, 0.0))
        add(('K2', zb, 'Q'), max(abs(ht[2 * NB + zb] - h0[2 * NB + zb]) - K2_TOL, 0.0))
    for b in sorted(EI):
        P, Q = ht[NB + b], ht[2 * NB + b]
        if b in Q_RAT:                                                   # saf yük (K3)
            add(('K3', b, 'sign'), max(P, 0.0))
            add(('K3', b, 'mag'), max(abs(P) - P_UP[b], 0.0))
            lo, hi = sorted((0.7 * Q_RAT[b] * P, 1.3 * Q_RAT[b] * P))    # min/max tanımı: Q0 < 0 yükleri de kapsar
            add(('K3', b, 'ratio'), _out(Q, lo - Q_MARGIN, hi + Q_MARGIN))
        elif b in GEN_PURE:                                              # saf üretim (K4)
            add(('K4', b, 'P'), _out(P, *GEN_LIM[b]['p'])); add(('K4', b, 'Q'), _out(Q, *GEN_LIM[b]['q']))
        elif b in MIXED:                                                 # karma (K5): A8-K3 ayrışımı
            j = GEN_TEL[b]; pg0, qg0 = float(zpg[j]), float(zqg[j])
            (plo, phi), (qlo, qhi) = GEN_LIM[b]['p'], GEN_LIM[b]['q']
            dpb, dqb = ht[NB + b] - h0[NB + b], ht[2 * NB + b] - h0[2 * NB + b]
            if plo <= pg0 + dpb <= phi:
                pg = pg0 + dpb; pl = pg0 - h0[NB + b]
            else:
                pg = pg0; pl = pg0 - ht[NB + b]
            qg = qg0 + dqb if qlo <= qg0 + dqb <= qhi else qg0
            add(('K5', b, 'Pg'), _out(pg, plo, phi))
            add(('K5', b, 'Pl'), _out(pl, 0.0, P_UP[b]))
            add(('K5', b, 'Qg'), _out(qg, qlo, qhi))
    return keys, vals, dict(zip(keys, vals))

def c3_violations(xh, c, u, z):
    """Kolaylık: taban ve hedef ihlal sözlükleri; eşikler x_t'nin etkilediği baralar."""
    h0 = g.hx(xh, u); ht = g.hx(np.asarray(xh, float) + np.asarray(c, float), u)
    EV, EI = _affected(h0, ht)
    _, _, d0 = c3_values(h0, h0, EV, EI, z)
    kt, vt, dt = c3_values(h0, ht, EV, EI, z)
    return dict(base=d0, target=dt, keys=kt, vals=vt, EV=EV, EI=EI)

def c3_check_h(h0, ht, z, a=None):
    """Göreli K1–K6, h vektörleri üzerinden (h0 = h(x̂), ht = h(x_t)). (ok, ilk_ihlal 'K<n>:bara:eşitsizlik'; bara sıfır tabanlı).
    Yalnız etkilenen baralarda; her (bara, eşitsizlik) için d(x_t) ≤ d(x̂) + 1e-9 (K2 için ≤ 0: mutlak 1e-8 sınırı). c = 0 her zaman geçer."""
    EV, EI = _affected(h0, ht)
    _, _, d0 = c3_values(h0, h0, EV, EI, z)
    kt, vt, dt = c3_values(h0, ht, EV, EI, z)
    for k, v in zip(kt, vt):
        if v > d0.get(k, 0.0) + (0.0 if k[0] == 'K2' else 1e-9):
            return False, f'{k[0]}:{k[1]}:{k[2]}'
    if a is not None:                                    # K6: supp(a) ⊆ A (tam erişim; sanal kanal yok) ve telemetri §6.4'e göre
        aa = np.asarray(a, float)
        if not np.isfinite(aa).all() or np.any(aa[ZI] != 0): return False, 'K6:virtual'
        az = aa.copy(); az[M:] = 0.0
        exp, _ = telemetry_expect(az, z)
        if not np.array_equal(exp[M:], aa[M:]): return False, 'K6:telemetry'
    return True, ''

def c3_check(xh, c, u, z, a=None):
    """Göreli K1–K6 (sözleşme §6.3): x̂ tabanı, c saldırı yönü. (ok, ilk_ihlal)."""
    return c3_check_h(g.hx(xh, u), g.hx(np.asarray(xh, float) + np.asarray(c, float), u), z, a)

def changed_buses_of(c):
    c = np.asarray(c, float); out = []
    for i in range(NB):
        if i == REF: continue
        if c[_angle_col(i)] != 0 or c[_v_col(i)] != 0: out.append(i)
    return out

def c3_rules():
    """Kural listesi (bara kümeleri, sınır değerleri) vakadan; c3_rules39.json içeriği. Gate bunu sözleşme §6.3 tablosuyla karşılaştırır.
    Baralar hem vaka adıyla ('bus', 1 tabanlı) hem sıfır tabanlı dizinle ('index') yazılır."""
    def ent(b, **kw): return dict(bus=BUS_LABEL[b], index=int(b), **kw)
    return dict(
        version='c3_rules39/1', source='on_kayit/IEEE39_VERI_SOZLESMESI.md §6.3 (göreli kural; K1–K6) ve §6.4',
        generated_by='static_core39.c3_rules() (vaka verisinden); code_test_static39.py aynı işlevle yeniden üretip bu dosyayla karşılaştırır',
        relative_rule=dict(tolerance=1e-9, k2_tolerance=K2_TOL, note='her bara ve eşitsizlik için d(x_t) ≤ d(x̂) + 1e-9; yalnız etkilenen baralarda; c = 0 her zaman geçer; K2: |Δ| ≤ 1e-8 (pay yok)'),
        K1=dict(V=[VLO, VHI]),
        K2=dict(virtual_buses=[ent(b) for b in ZI_BUS_IDX], channels='P ve Q', abs_tol=K2_TOL),
        K3=dict(alpha_max=ALPHA_MAX, load_jitter=float(g.LJ), p_up_factor='2.0 × alpha_max × (1 + LJ) × P0_k', q_ratio_band=[0.7, 1.3],
                q_margin=Q_MARGIN, q_band_rule='Q ∈ [min, max](0,7·r·P ; 1,3·r·P) ± 0,09 (r = Q0/P0; Q0 < 0 yükleri kapsar)',
                buses=[ent(b, P0=float(g.P0[PQ_INDEX[b]]), Q0=float(g.Q0[PQ_INDEX[b]]), ratio=Q_RAT[b], p_up=P_UP[b]) for b in LOAD_PURE]),
        K4=dict(buses=[ent(b, P=list(GEN_LIM[b]['p']), Q=list(GEN_LIM[b]['q'])) for b in GEN_PURE]),
        K5=dict(buses=[ent(b, kind='slack' if b == REF else 'pv', P_gen=list(GEN_LIM[b]['p']), Q_gen=list(GEN_LIM[b]['q']),
                           P0=float(g.P0[PQ_INDEX[b]]), P_load=[0.0, P_UP[b]], telemetry_index=GEN_TEL[b]) for b in MIXED],
                rule='A8-K3: ΔP_inj önce üretime (P_gen sınır içinde kalırsa), aksi hâlde yüke; Q_gen için aynı, sınır dışında yüke (Q için yük sınırı yok)'),
        K6=dict(rule='supp(a) ⊆ A; sanal kanallarda a = 0; telemetri §6.4 kuralına uygun'),
        generator_limits=[dict(bus=BUS_LABEL[b], index=int(b), P_gen=list(GEN_LIM[b]['p']), QMIN=GEN_LIM[b]['q'][0], QMAX=GEN_LIM[b]['q'][1]) for b in GEN_BUS],
        classes=dict(load_pure=[BUS_LABEL[b] for b in LOAD_PURE], gen_pure=[BUS_LABEL[b] for b in GEN_PURE], mixed=[BUS_LABEL[b] for b in MIXED],
                     virtual=[BUS_LABEL[b] for b in ZI_BUS_IDX]),
        telemetry_order=[BUS_LABEL[b] for b in GEN_BUS])

# ---------------------------------------------------------------- kayıt şemaları
# `kappa_id` kayıtta saklanmaz: birincil satırlarda yoktur (sözleşme §7); ikincil (kayıt × κ) satırlar M-39'da açılır.
A_FIELDS = ('record_id', 'op_id', 'group_id', 'split', 'noise_id', 'pidx', 'dispatch_id', 'seed_key',
            'attack_family', 'c_A', 'dos', 'mask_avail', 'mask_true', 'mask_access', 'z', 'sigma', 'x_hat', 'r', 'r_N', 'J',
            'iters', 'se_code', 'z_clean', 'h_true', 'x_true', 'a', 'topology_id')
B_FIELDS = ('record_id', 'op_id', 'group_id', 'split', 'noise_id', 'pidx', 'dispatch_id', 'seed_key',
            'attack_family', 'access_model', 'c_A', 'dos', 'dos_family', 'dos_rate', 'rtu_lost',
            'feasible', 'feasible_reason', 'n_tries', 'first_violation', 'target_buses', 'changed_buses',
            'target_magnitude', 'access_rtus', 'parent_record_id', 'mask_avail', 'mask_true', 'mask_access',
            'z', 'sigma', 'z_clean', 'a',
            'h_true', 'x_true', 'x_hat', 'x_target', 'c', 'r', 'r_N', 'J', 'iters', 'se_code', 'dof', 'n_critical',
            'observable', 'stealth_pass', 'stealth_pass_cal', 'telemetry_consistent', 'zi_leak', 'topology_id')
INT_SCALAR = {'group_id', 'noise_id', 'pidx', 'dispatch_id', 'c_A', 'dos', 'feasible', 'n_tries', 'iters', 'dof',
              'n_critical', 'observable', 'stealth_pass', 'stealth_pass_cal', 'telemetry_consistent'}
FLOAT_SCALAR = {'J', 'dos_rate', 'target_magnitude', 'zi_leak'}
BOOL_ARR = {'mask_avail', 'mask_true', 'mask_access'}
FLOAT_ARR = {'z', 'sigma', 'z_clean', 'a', 'h_true', 'x_hat', 'x_true', 'x_target', 'c', 'r', 'r_N'}

def topology_id_of(pt):
    return 'base' if pt.get('uline') is None else f"n1:{g.LINE_IDX[int(pt['uline'])]}"

def _as_str(v):
    if isinstance(v, str): return v
    return json.dumps(v, default=g._jdef)

def save_records(path, recs, fields):
    out = {}
    for f in fields:
        vals = [r[f] for r in recs]
        if f in BOOL_ARR: out[f] = np.array(vals, bool)
        elif f in FLOAT_ARR: out[f] = np.array(vals, float)
        elif f in INT_SCALAR: out[f] = np.array([int(v) if v is not None and v == v else -1 for v in vals], np.int64)
        elif f in FLOAT_SCALAR: out[f] = np.array([float(v) if v is not None else np.nan for v in vals], float)
        else: out[f] = np.array([_as_str(v) for v in vals], dtype=str)
    tmp = path + '.tmp.npz'
    np.savez_compressed(tmp, **out)
    os.replace(tmp, path)
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()

def load_records_row(cols, i):
    """Önceden yüklenmiş sütun sözlüğünden (np.load içeriği) i. satırı kayıt sözlüğü olarak döndürür."""
    return {f: (str(v[i]) if v.dtype.kind in 'US' else (v[i].item() if v.ndim == 1 else v[i])) for f, v in cols.items()}

def load_records(path):
    d = np.load(path, allow_pickle=False)
    n = len(d['record_id']); recs = [dict() for _ in range(n)]
    for f in d.files:
        arr = d[f]
        if arr.ndim == 1 and arr.dtype.kind in 'US':
            for i, v in enumerate(arr): recs[i][f] = str(v)
        elif arr.ndim == 1:
            for i, v in enumerate(arr): recs[i][f] = arr[i].item() if hasattr(arr[i], 'item') else arr[i]
        else:
            for i in range(n): recs[i][f] = arr[i]
    return recs

def record_hash(rec, fields):
    h = hashlib.sha256()
    for f in fields:
        v = rec[f]
        if isinstance(v, np.ndarray):
            a = np.ascontiguousarray(v); h.update(str(a.dtype).encode()); h.update(str(a.shape).encode()); h.update(a.tobytes())
        else: h.update(repr(v).encode())
    return h.hexdigest()

def npz_row_hash(cols, i, fields):
    """Kayıt dosyasındaki i. satırın kanonik SHA-256'sı (T13b ham dosyası; denetçi aynı tanımı bağımsız uygular):
    alanlar ada göre sıralı; ad|değer baytları; dizi → ham bayt, metin → utf-8."""
    h = hashlib.sha256()
    for f in sorted(fields):
        v = cols[f][i]; h.update(f.encode()); h.update(b'|')
        h.update(str(v).encode('utf-8') if cols[f].dtype.kind in 'US' else np.ascontiguousarray(v).tobytes()); h.update(b';')
    return h.hexdigest()

def record_diff(a, b, fields):
    """Alan alan bit düzeyinde karşılaştırma (diziler bayt bayt; NaN dahil); farklı alanların listesi."""
    bad = []
    for f in fields:
        va, vb = a[f], b[f]
        if isinstance(va, np.ndarray) or isinstance(vb, np.ndarray):
            xa, xb = np.ascontiguousarray(va), np.ascontiguousarray(vb)
            if xa.dtype != xb.dtype or xa.shape != xb.shape or xa.tobytes() != xb.tobytes(): bad.append(f)
        elif isinstance(va, float) or isinstance(vb, float):
            if np.float64(va).tobytes() != np.float64(vb).tobytes(): bad.append(f)
        elif va != vb: bad.append(f)
    return bad

# ---------------------------------------------------------------- temiz kayıt (S-a39)
def clean_record(pt, k):
    gid = int(pt['group_id']); did = int(pt['dispatch_id']); op = pt['op_id']; pi = pidx_of(op)
    if pi != split_op(op)[2]: raise ValueError(f'pidx tutarsız: {op}')
    u = np.array(pt['u'], float)
    rng = rng_of(30, gid, did, pi, k)                    # gürültü anahtarı (30, gid, did, pidx, k) — Ek S ile aynı yapı
    z = g.measure(pt, rng)
    s = g.wls(z, u)
    xt = g.pack(np.array(pt['th'], float), np.array(pt['V'], float))
    ht = np.array(pt['h_true'], float)
    rec = dict(record_id=f'a:{op}:{k}', op_id=op, group_id=gid, split=pt['split'], noise_id=k, pidx=pi,
               dispatch_id=did, seed_key=json.dumps([30, gid, did, pi, k]), attack_family='clean', c_A=0, dos=0,
               mask_avail=np.ones(len(KIND), bool), mask_true=np.zeros(len(KIND), bool), mask_access=g.ATTACKABLE.copy(),
               z=z, sigma=SIG.copy(), z_clean=z.copy(), h_true=ht,
               x_true=xt, a=np.zeros(len(KIND)), topology_id=topology_id_of(pt))
    if s['se_code'] == 'ok':
        rec.update(x_hat=s['x_hat'], r=s['r'], r_N=s['r_N'], J=float(s['J']))
    else:
        rec.update(x_hat=_nan_arr(NST), r=_nan_arr(M), r_N=_nan_arr(M), J=float('nan'))
    rec.update(iters=int(s['iters']), se_code=s['se_code'])
    return rec

def clean_alarm(rec):
    """Temiz S-a kaydında (eski stealth_pass, stealth_pass_cal): yanlış alarm payı raporu (§6.6). Tam maske; n_critical = r_N'si tam 0 olan gerçek kanallar."""
    if rec['se_code'] != 'ok': return None
    rN = np.asarray(rec['r_N'], float)
    ncrit = int(np.sum((rN[~_ZI_IN_WLS] == 0.0)))
    return stealth_flags(float(rec['J']), rN, M - NST, int(np.sum(~_ZI_IN_WLS)) - ncrit)

def s_t0_check(recs, byop, n=50):
    """S-T0: wls_masked tam maskede g.wls ile bit düzeyinde aynı (S-a kayıtlarının z'si, ilk n kayıt)."""
    rows = []
    for r in recs[:n]:
        u = np.array(byop[r['op_id']]['u'], float); z = np.array(r['z'], float)
        a = g.wls(z, u); b = wls_masked(z, u, np.ones(len(KIND), bool))
        same = a['se_code'] == b['se_code'] and (a['se_code'] != 'ok' or (
            np.array_equal(a['x_hat'], b['x_hat']) and np.array_equal(a['r'], b['r']) and np.array_equal(a['r_N'], b['r_N'])
            and a['J'] == b['J'] and a['iters'] == b['iters']))
        rows.append(bool(same))
    return dict(pass_=bool(rows and all(rows)), n=len(rows), same=int(sum(rows)))

# ---------------------------------------------------------------- S-b39 kayıt kurucusu
F_FDIA = {'C1': 1, 'C2-F': 2, 'C2-R': 3, 'C2-V': 4, 'C2o': 5, 'C3': 6, 'D3': 7}      # alt anahtarlar (Ek S-b §6; sözleşme §6.1)
F_DOS = {'D1': 1, 'D2': 2, 'D3': 3}
STEALTH_FAMS = ('C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3')

class DerivCtx:
    def __init__(self, mags):
        self.mags = np.asarray(mags, float)
        if self.mags.size == 0: raise ValueError('saldırı büyüklüğü havuzu boş')

def access_mask(fam, R=None):
    """A: saldırılabilir kanallar (sanal hariç). C2-V: V kanalları hariç. C2-R: RTU'su R'de olanlar (telemetri dahil). DoS: erişim yok."""
    m = g.ATTACKABLE.copy()
    if fam == 'C2-V': m &= (KIND != 'V')
    elif fam == 'C2-R': m &= np.isin(g.RTU, list(R) if R is not None else [])
    elif fam in ('D1', 'D2'): m[:] = False
    return m

def _base_b(clean, fam, access):
    rec = dict(record_id=f"b:{clean['op_id']}:{clean['noise_id']}:{fam}", op_id=clean['op_id'],
               group_id=int(clean['group_id']), split=clean['split'], noise_id=int(clean['noise_id']),
               pidx=int(clean['pidx']), dispatch_id=int(clean['dispatch_id']), seed_key='', attack_family=fam,
               access_model=access, c_A=0, dos=0, dos_family='', dos_rate=float('nan'), rtu_lost='[]',
               feasible=0, feasible_reason='', n_tries=0, first_violation='', target_buses='[]',
               changed_buses='[]', target_magnitude=float('nan'), access_rtus='[]',
               parent_record_id=clean['record_id'], mask_avail=np.ones(len(KIND), bool), mask_true=np.zeros(len(KIND), bool),
               mask_access=access_mask(fam),
               z=np.array(clean['z_clean'], float), sigma=SIG.copy(), z_clean=np.array(clean['z_clean'], float),
               a=np.zeros(len(KIND)), h_true=np.array(clean['h_true'], float), x_true=np.array(clean['x_true'], float),
               x_hat=_nan_arr(NST), x_target=_nan_arr(NST), c=np.zeros(NST), r=_nan_arr(M), r_N=_nan_arr(M),
               J=float('nan'), iters=0, se_code='', dof=0, n_critical=-1, observable=0, stealth_pass=-1, stealth_pass_cal=-1,
               telemetry_consistent=0, zi_leak=float('nan'), topology_id=clean['topology_id'])
    if fam == 'D3': rec.update(dos=1, dos_family='D3', dos_rate=0.10)
    elif fam in ('D1', 'D2'): rec.update(dos=1, dos_family=fam)
    return rec

def _fill_se(rec, z, u, mask):
    rec['mask_avail'] = np.asarray(mask, bool); rec['z'] = np.asarray(z, float)
    rec.update(se_eval(rec['z'], u, rec['mask_avail']))
    return rec

def _fail(rec, u, reason, n_tries, first='', tries=(), target=np.nan, tb=()):
    """feasible = 0: saldırı yok (a = 0); z = z_clean; SE temiz veri üzerinden (kayıt sonraki modüllere geçmez).
    c_A = −1 (tanımsız): kayıt temiz bir kaydın kopyasıdır ama ne temiz ne saldırılıdır; "temiz = c_A 0 ∧ dos 0" süzgecine girmez (§2.2 son paragraf)."""
    rec.update(feasible=0, feasible_reason=reason, n_tries=int(n_tries), first_violation=first, target_magnitude=target,
               target_buses=json.dumps([int(x) for x in tb]), telemetry_consistent=0, c_A=-1)
    _fill_se(rec, rec['z_clean'], u, np.ones(len(KIND), bool))
    return rec, dict(record_id=rec['record_id'], family=rec['attack_family'], feasible=0, reason=reason, n_tries=int(n_tries),
                     tries=list(tries), first_violation=first, target_magnitude=target, target_buses=[int(x) for x in tb],
                     access_rtus=json.loads(rec['access_rtus']))

def _success(rec, u, zc, a, c, x0, mask, n_tries, tries, leak=np.nan, target=np.nan, tb=(), first='', tel=0):
    a = np.asarray(a, float)
    rec.update(feasible=1, feasible_reason='', n_tries=int(n_tries), first_violation=first, target_magnitude=target,
               target_buses=json.dumps([int(x) for x in tb]), zi_leak=leak, telemetry_consistent=int(tel), a=a, mask_true=(a != 0))
    rec['c_A'] = int(rec['attack_family'] not in ('D1', 'D2'))
    if c is not None:
        c = np.asarray(c, float); rec['c'] = c; rec['x_target'] = np.asarray(x0, float) + c
        rec['changed_buses'] = json.dumps(changed_buses_of(c))
    mask = np.asarray(mask, bool); z = np.where(mask, zc + a, np.nan)
    _fill_se(rec, z, u, mask)
    return rec, dict(record_id=rec['record_id'], family=rec['attack_family'], feasible=1, reason='', n_tries=int(n_tries),
                     tries=list(tries), first_violation=first, target_magnitude=target, target_buses=[int(x) for x in tb],
                     access_rtus=json.loads(rec['access_rtus']), zi_leak=leak)

def _stealth_loop(rec, u, zc, x0, mode, pool, rng, ctx, fam, c3=False, amask=None):
    """Ortak sinsi saldırı döngüsü (Ek S-b §3.1–3.3; sözleşme §6.1): hedef büyüklük bir kez çekilir; en çok 20 deneme, her ret sayılır.
    Sıra: §3.1 reddi → T1 telemetri → C2-R erişim (supp ⊆ A(R)) → C3 K1–K6. first_violation: ilk ihlal edilen C3 kuralı
    (K<n>:bara:eşitsizlik) ya da C2-R'de ilk erişim dışı kanal (ch<i>); hiç yoksa ilk §3.1 ret nedeni."""
    target = float(rng.choice(ctx.mags)); tries = []; first_s31 = None; first_rule = None
    hz = g.jac(x0, u)[ZI]
    for t in range(MAX_TRIES):
        a, leak, tb, reason, c = attack_stealthy_masked(x0, u, target, rng, mode, pool, with_c=True, hz=hz)
        if reason is not None:
            tries.append(reason); first_s31 = first_s31 or reason; continue
        a, _ = apply_telemetry_T1(a, zc)
        if amask is not None:
            okacc, badch = access_ok(a, amask)
            if not okacc:
                tries.append(f'access:{badch}'); first_rule = first_rule or f'ch{badch}'; continue
        if c3:
            okc3, first = c3_check(x0, c, u, zc, a=a)
            if not okc3:
                tries.append(f'c3:{first}'); first_rule = first_rule or first; continue
        return _success(rec, u, zc, a, c, x0, np.ones(len(KIND), bool), t + 1, tries + ['ok'], leak=leak, target=target,
                        tb=tb, tel=1)
    reason = 'c3_infeasible' if c3 else ('rtu_infeasible' if fam == 'C2-R' else 'attack_infeasible')
    return _fail(rec, u, reason, MAX_TRIES, first=first_rule or first_s31 or '', tries=tries, target=target)

def _loss_mask(pool_ch, p, rng, exempt=None):
    """D1/D3 kaybı: her kanal bağımsız p olasılıkla; hiç kayıp yoksa yeniden çekilir (muaf olmayan kanallar arasında)."""
    ch = np.asarray(pool_ch, int)
    if exempt is not None: ch = ch[~np.asarray(exempt)[ch]]
    for _ in range(100000):
        lost = rng.random(len(ch)) < p
        if lost.any(): break
    mask = np.ones(len(KIND), bool); mask[ch[lost]] = False
    return mask

def build_derivative(clean, pt, fam, ctx):
    """Bir temiz S-a39 kaydının tek türevi: (kayıt, deneme günlüğü). feasible = 0 kaydı da döner (neden kodlu)."""
    u = np.array(pt['u'], float); zc = np.array(clean['z_clean'], float); ok = clean['se_code'] == 'ok'
    gid, did, pi, ni = int(clean['group_id']), int(clean['dispatch_id']), int(clean['pidx']), int(clean['noise_id'])
    all_b = [i for i in range(NB) if i != REF]                          # hedef havuzu: slack (bara 39) hariç 38 bara
    access = {'C1': 'full', 'C2-F': 'full', 'C2-R': 'rtu', 'C2-V': 'v_safe', 'C2o': 'full', 'C3': 'full', 'D1': 'none',
              'D2': 'none', 'D3': 'full'}[fam]
    rec = _base_b(clean, fam, access)
    if fam in F_FDIA: rec['seed_key'] = json.dumps([31, F_FDIA[fam], gid, did, pi, ni])
    if fam == 'D3': rec['seed_key'] = json.dumps([[31, 7, gid, did, pi, ni], [32, 3, gid, did, pi, ni]])
    if fam in ('D1', 'D2'): rec['seed_key'] = json.dumps([32, F_DOS[fam], gid, did, pi, ni])
    if fam == 'C1':
        rng = rng_of(31, 1, gid, did, pi, ni); a = g.attack_offset(rng)
        return _success(rec, u, zc, a, None, None, np.ones(len(KIND), bool), 1, ['ok'])
    if fam == 'C2o':                                    # kâhin: x* tabanı; her kayıtta denenir
        rng = rng_of(31, 5, gid, did, pi, ni)
        return _stealth_loop(rec, u, zc, np.array(clean['x_true'], float), 'full', all_b, rng, ctx, fam)
    if fam in ('C2-F', 'C2-V', 'C3', 'D3', 'C2-R') and not ok:
        return _fail(rec, u, 'parent_se_not_ok', 0)
    xh = np.array(clean['x_hat'], float) if ok else None
    if fam in ('C2-F', 'C3'):
        rng = rng_of(31, F_FDIA[fam], gid, did, pi, ni)
        return _stealth_loop(rec, u, zc, xh, 'full', all_b, rng, ctx, fam, c3=(fam == 'C3'))
    if fam == 'C2-V':
        rng = rng_of(31, 4, gid, did, pi, ni)
        return _stealth_loop(rec, u, zc, xh, 'angle', all_b, rng, ctx, fam, amask=access_mask('C2-V'))
    if fam == 'C2-R':                                   # A39-1 (a): |R| ∈ {8, 9, 10, 11}, eşit olasılık; yapısal ön süzgeç YOK (§6.2 kesin karar)
        rng = rng_of(31, 3, gid, did, pi, ni)
        k = int(rng.integers(C2R_SIZES[0], C2R_SIZES[-1] + 1)); R = sorted(int(x) for x in rng.choice(np.arange(NB), k, replace=False))
        rec['access_rtus'] = json.dumps(R); rec['mask_access'] = access_mask('C2-R', R)
        cand = [b for b in R if b != REF]
        if not cand: return _fail(rec, u, 'rtu_no_target', 0)
        return _stealth_loop(rec, u, zc, xh, 'tb', cand, rng, ctx, fam, amask=rec['mask_access'])
    if fam == 'D1':
        rng = rng_of(32, 1, gid, did, pi, ni); p = float(rng.choice([0.05, 0.10, 0.20, 0.30]))
        mask = _loss_mask(SENSOR, p, rng); rec['dos_rate'] = p
        return _success(rec, u, zc, np.zeros(len(KIND)), None, None, mask, 1, ['ok'])
    if fam == 'D2':                                     # A39-2 (c): k ∈ {2, 4}, olasılık 2/3 ve 1/3
        rng = rng_of(32, 2, gid, did, pi, ni); k = D2_K[0] if rng.random() < 2.0 / 3.0 else D2_K[1]
        rtus = sorted(int(x) for x in rng.choice(np.arange(NB), k, replace=False))
        mask = np.ones(len(KIND), bool); mask[SENSOR[np.isin(g.RTU[SENSOR], rtus)]] = False; rec['rtu_lost'] = json.dumps(rtus)
        return _success(rec, u, zc, np.zeros(len(KIND)), None, None, mask, 1, ['ok'])
    if fam == 'D3':
        rng = rng_of(31, 7, gid, did, pi, ni)
        rec2, lg = _stealth_loop(rec, u, zc, xh, 'full', all_b, rng, ctx, fam)
        if not rec2['feasible']: return rec2, lg
        a = np.array(rec2['a'], float); supp = a != 0
        mask = _loss_mask(SENSOR, 0.10, rng_of(32, 3, gid, did, pi, ni), exempt=supp)       # supp(a) kayıptan muaf
        z = np.where(mask, zc + a, np.nan); _fill_se(rec2, z, u, mask)
        return rec2, lg
    raise ValueError(f'bilinmeyen aile: {fam}')

# ---------------------------------------------------------------- şema 1.3.0-39 / T7
def load_schema_39(path=SCHEMA_PATH):
    """feature_schema_ieee39_1.3.0.json: birincil izin listesi 11 alan (kappa_id yok), ikincil 12; yasak listesi ad bazında (sözleşme §7)."""
    raw = open(path, 'rb').read(); s = json.loads(raw)
    return dict(allow=list(s['allow']), allow_primary=list(s['allow_primary']), allow_secondary=list(s['allow_secondary']),
                forbid=sorted({n for v in s['forbid'].values() for n in v}), kappa_order=s.get('kappa_order'), dims=s.get('dims'),
                sha=hashlib.sha256(raw).hexdigest(), version=s.get('version'))

ID_COLUMNS = ('record_id',)                              # dışa aktarımda kimlik sütunu (§7): yasak listede kalır, model girdisi değildir

def t7_check_39(columns, schema, stored_fields=(), allow_key='allow_primary', id_columns=ID_COLUMNS):
    """T7 + tamlık: model sütunları (kimlik sütunları hariç) izin listesiyle birebir; yasak ad yok; kimlik sütunu yasak listede ve dosyada var;
    saklanan ve izin listesinde olmayan her alan yasak listede olmalı (tamlık)."""
    cols = list(columns); idc = [c for c in cols if c in id_columns]; model_cols = [c for c in cols if c not in id_columns]
    allow = set(schema[allow_key]); forbid = set(schema['forbid'])
    allow_all = set(schema['allow']) | set(schema.get('allow_primary', ())) | set(schema.get('allow_secondary', ()))
    bad_cols = sorted(set(model_cols) & forbid); bad_schema = sorted(allow_all & forbid)
    unlisted = sorted({f for f in stored_fields if f not in allow_all and f not in forbid})
    ids_ok = all(c in forbid for c in idc)
    ok = (sorted(model_cols) == sorted(schema[allow_key]) and len(cols) == len(set(cols)) and not bad_cols and not bad_schema
          and not unlisted and ids_ok)
    return dict(pass_=bool(ok), forbidden_in_columns=bad_cols, forbidden_in_schema=bad_schema, unlisted_stored=unlisted,
                missing=sorted(allow - set(model_cols)), extra=sorted(set(model_cols) - allow), id_columns=idc, ids_in_forbid=bool(ids_ok))

def content_check_nan(recs):
    """T7 içerik: mevcut kanallarda z = z_clean + a; NaN'lı x_hat x_true'dan farklı sayılır."""
    zbad = xbad = nn = 0
    for r in recs:
        avail = np.asarray(r['mask_avail'], bool); z = np.asarray(r['z'], float)
        zc = np.asarray(r['z_clean'], float); a = np.asarray(r['a'], float)
        okz = np.array_equal(z[avail], zc[avail] + a[avail]) and bool(np.all(np.isnan(z[~avail])))
        if not okz: zbad += 1
        xh = np.asarray(r['x_hat'], float); xt = np.asarray(r['x_true'], float)
        if np.array_equal(xh, xt): xbad += 1
        if not np.isfinite(xh).any(): nn += 1
    return dict(pass_=zbad == 0 and xbad == 0, z_mismatch=int(zbad), x_hat_equals_true=int(xbad), x_hat_all_nan=int(nn), n=len(recs))

def export_rows(rows, path):
    """features_primary.npz: model sütunları tam olarak g.EXPORT_PRIMARY (11; kappa_id yok) + kimlik sütunu record_id (§7; N8 dersi)."""
    n = len(rows)
    out = dict(record_id=np.array([str(r['record_id']) for r in rows], dtype=str),
               topology_id=np.array([str(r['topology_id']) for r in rows]),
               z=np.array([r['z'] for r in rows], float),
               sigma=np.array([r['sigma'] for r in rows], float),
               mask_avail=np.array([np.asarray(r['mask_avail'], bool) for r in rows], bool),
               channel_meta=np.array([g.KIND] * n, dtype=str),
               x_hat=np.array([r['x_hat'] for r in rows], float),
               r=np.array([r['r'] for r in rows], float),
               r_N=np.array([r['r_N'] for r in rows], float),
               J=np.array([r['J'] for r in rows], float),
               iters=np.array([r['iters'] for r in rows], np.int64),
               se_code=np.array([str(r['se_code']) for r in rows], dtype=str))
    np.savez_compressed(path, **out)
    with np.load(path, allow_pickle=False) as f: return list(f.files)

# ---------------------------------------------------------------- saldırı büyüklüğü havuzu
def magnitude_pool(points, stat_splits=('train', 'val', 'cal')):
    """G=1 kayma/yük basamağı komşuları; yalnız test dışı (sözleşme §6.1). ‖(h(q)-h(ebeveyn))/σ‖, WLS kanalları.
    Çekiliş sırası tekrarlanabilir olsun diye noktalar op_id'ye göre sıralanır (çağıranın sırasından bağımsız)."""
    pts = sorted(points, key=lambda p: p['op_id'])
    byop = {p['op_id']: p for p in pts}; vals = []
    for p in pts:
        if p['split'] not in stat_splits: continue
        if p.get('event_type') not in ('drift', 'loadstep') or p.get('G') != 1: continue
        par = byop.get(p.get('parent_id'))
        if par is None: continue
        d = (g.h_full(p)[:M] - g.h_full(par)[:M]) / SIG[:M]
        vals.append(float(np.linalg.norm(d)))
    return np.array(vals, float)

# ---------------------------------------------------------------- kritik makine kanal kümesi (v0.2 §5.4 kural 3)
def crit_channel_set(bus0):
    """Makine barasının (sıfır tabanlı) kanal kümesi: P ve Q enjeksiyonu; o baraya bağlı dalların (gönderen uç) Pf/Qf akışları; makinenin Pg/Qg telemetrisi; bara gerilimi."""
    b = int(bus0); ch = [b, NB + b, 2 * NB + b]
    for k in range(NL):
        if int(g.F[k]) == b or int(g.T[k]) == b: ch += [3 * NB + k, 3 * NB + NL + k]
    j = GEN_TEL.get(b)
    if j is not None: ch += [M + j, M + NTEL + j]
    return sorted(set(int(x) for x in ch))
