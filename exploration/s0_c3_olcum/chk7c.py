# Round-2 probe (PILOT train-only records): C3 acceptance under the new relative rules (Ek S-b §3.3),
# construction = gen_core.attack_stealthy (mask 'full'), §3.1 rejections (band [0.9,1.1], zi_leak <= 1e-4),
# d evaluated per (bus, inequality). One magnitude per record; new direction/targets per try; <= 20 tries.
import sys, json, numpy as np, collections
sys.path.insert(0, r'E:/1001 projesi 2026/ip2_faz0_sse_fdia_dos/generator')
import gen_core as g
R = r'E:/1001 projesi 2026/ip2_faz0_sse_fdia_dos/runs/pilot_v1/'
s2 = json.load(open(R + 's2.json', encoding='utf-8')); s3 = json.load(open(R + 's3.json', encoding='utf-8'))
pts = {p['op_id']: p for p in s2['candidates'] + s3}
mags = [float(np.linalg.norm((g.h_full(q)[:g.M_WLS] - g.h_full(pts[q['parent_id']])[:g.M_WLS]) / g.SIG[:g.M_WLS]))
        for q in s3 if q.get('flat_ok') and q['G'] == 1 and q['parent_id'] in pts]
d = np.load(R + 'records.npz', allow_pickle=True)
idx = [k for k in range(len(d['attack_family'])) if d['attack_family'][k] == 'clean' and d['se_code'][k] == 'ok']
NB = g.NB; pq = list(g.PQ_BUS); pvb = list(g.PV_BUS)
pure = [3, 4, 8, 9, 10, 11, 12, 13]; mixed = [1, 2, 5]
Pup = {b: 2.0 * 1.2 * 1.05 * g.P0[pq.index(b)] for b in pure + mixed}
rat = {b: g.Q0[pq.index(b)] / g.P0[pq.index(b)] for b in pure}
def out(x, lo, hi): return max(lo - x, 0.0, x - hi)
def viol(V, P, Q, zPg, zQg, dP, dQ, EV, EI, Pref=None):
    """dict (rule, bus, ineq) -> d; dP,dQ = change vectors (0 for baseline)."""
    v = {}
    for b in EV: v[('K1', b, 'V')] = out(V[b], 0.94, 1.06)
    for b in EI:
        if b in pure:
            v[('K3', b, 'sign')] = max(P[b], 0.0); v[('K3', b, 'mag')] = max(abs(P[b]) - Pup[b], 0.0)
            if MODE=='v3':
                lo, hi = sorted((0.7 * rat[b] * P[b], 1.3 * rat[b] * P[b])); v[('K3', b, 'ratio')] = out(Q[b], lo - 0.09, hi + 0.09)
            elif MODE=='v0' or (MODE=='v1' and abs(Pref[b])>=0.06):
                r = Q[b] / P[b] if P[b] != 0 else np.inf; v[('K3', b, 'ratio')] = out(r, 0.7 * rat[b], 1.3 * rat[b])
        elif b == 0: v[('K4', 0, 'P')] = out(P[0], 0.5, 1.05); v[('K4', 0, 'Q')] = max(abs(Q[0]) - 1, 0.0)
        elif b == 7: v[('K4', 7, 'P')] = out(P[7], 0.3, 0.8); v[('K4', 7, 'Q')] = out(Q[7], -0.06, 0.24)
        elif b in mixed:
            j = pvb.index(b); pg0, qg0 = zPg[1 + j], zQg[1 + j]
            if g.PV_LO[j] <= pg0 + dP[b] <= g.PV_HI[j]: pg, pl = pg0 + dP[b], pg0 - (P[b] - dP[b])
            else: pg, pl = pg0, pg0 - P[b]
            qg = qg0 + dQ[b] if g.QMIN[j] <= qg0 + dQ[b] <= g.QMAX[j] else qg0
            v[('K5', b, 'Pg')] = out(pg, g.PV_LO[j], g.PV_HI[j]); v[('K5', b, 'Pl')] = out(pl, 0.0, Pup[b]); v[('K5', b, 'Qg')] = out(qg, g.QMIN[j], g.QMAX[j])
    return v
import os; MODE=os.environ.get('MODE','v0')
rng = np.random.default_rng(20261102)
first = collections.Counter(); ntry = 0; nacc_try = 0; rec_ok = 0; nrec = 0; rej31 = collections.Counter()
for i in idx[::3]:
    op = d['op_id'][i]; p = pts[op]; u = np.array(p['u']); xh = np.array(d['x_hat'][i], float); z = np.array(d['z'][i], float)
    h0 = g.hx(xh, u); V0, P0_, Q0_ = h0[:NB], h0[NB:2*NB], h0[2*NB:3*NB]
    zPg = z[g.M_WLS:g.M_WLS + 5]; zQg = z[g.M_WLS + 5:]
    target = float(rng.choice(mags)); ok = False; nrec += 1
    for t in range(20):
        a, leak, tb = g.attack_stealthy(xh, u, target, rng); ntry += 1
        nrm = np.linalg.norm(a[:g.M_WLS] / g.SIG[:g.M_WLS])
        if not (0.9 * target <= nrm <= 1.1 * target): rej31['band'] += 1; first['band'] += (t == 0); continue
        if leak > 1e-4: rej31['leak'] += 1; continue
        dV, dP, dQ = a[:NB], a[NB:2*NB], a[2*NB:3*NB]
        EV = [b for b in range(NB) if abs(dV[b]) > 1e-9]; EI = [b for b in range(NB) if b != g.B7 and (abs(dP[b]) > 1e-9 or abs(dQ[b]) > 1e-9)]
        vb = viol(V0, P0_, Q0_, zPg, zQg, np.zeros(NB), np.zeros(NB), EV, EI, P0_)
        vt = viol(V0 + dV, P0_ + dP, Q0_ + dQ, zPg, zQg, dP, dQ, EV, EI, P0_)
        bad = [k for k in vt if vt[k] > vb[k] + 1e-9]
        if bad:
            if t == 0:
                for k in bad: first[(k[0], k[2])] += 1
            continue
        nacc_try += 1; ok = True; break
    rec_ok += ok
print('mags pool n', len(mags), 'median', round(float(np.median(mags)), 2))
print(f'records {nrec}; per-record C3 acceptance (<=20 tries) {rec_ok}/{nrec} = {rec_ok/nrec:.3f}; per-try {nacc_try}/{ntry} = {nacc_try/ntry:.3f}')
print('§3.1 rejections', dict(rej31))
print('first-try violated (rule, ineq) counts:', dict(first.most_common(12)))
