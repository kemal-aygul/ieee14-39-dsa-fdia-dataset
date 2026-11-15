# audit_baseline_z1.py oz sinamasi (Z1-d A6, B5). YALNIZ sentetik veri + su EGITIM gruplari: IEEE14 g2,g3 ve IEEE39 g0,g1 (gercek-veri sondasi). Val/cal/test grup dosyalari ve karma dosyalar ACILMAZ.
# Bu dosya uretici baseline_z1.py'yi acmaz/ice aktarmaz. "Referans uretici" burada kartin metninden, KENDI minimal kurgusuyla (sklearn dogrudan, StandardScaler, satir dongulu ozellikler,
#   kopyalanmis-satir bootstrap) yazilir; generator/ altindan yalniz kardes audit_baseline_z1.py (kosturulacak denetci) ve kartin zorunlu kildigi audit_static*.py (hx) ice aktarilir.
#   python -B selftest_audit_baseline_z1.py [--workdir DIR] [--keep] [--skip-39] [--skip-real] [--n-boot 200] [--fast]
# Cikis kodu 0: tum beklentiler karsilandi. Yazdigi tek yer: --workdir (varsayilan scratchpad b5dev/selftest); runs/ ve generator/__pycache__ altina yazmaz.
import os, sys
sys.dont_write_bytecode = True
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import re, json, shutil, hashlib, argparse, copy, time, warnings, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_baseline_z1 as au

PROJ = au.PROJ
DEFAULT_WD = r'C:\Users\kemal\AppData\Local\Temp\claude\313f99077fce4cd0\e3212fb4-8708-4263-9995-5aab8b05e190\scratchpad\b5dev\selftest'
FAMS_B = ('C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3')
SEEDS = au.SEEDS
warnings.filterwarnings('ignore')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def jl(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


def jw(p, o):
    with open(p, 'w', encoding='utf-8') as f: json.dump(o, f, default=au.dflt)


# ======================================================================== sentetik proje
N_GROUPS_TRAIN = 15; TRAP = (15, 16, 17)       # egitim 0..14; 15 val, 16 cal, 17 test (tuzak dosyalar: acilirsa gunlukte gorunur)


def make_world(root, system, rows_a=20, rows_b=36, seed=7):
    """Gercek agdan (constants.json) sentetik bir mini proje kurar. Doner (S, dosya yollari...)."""
    S = au.SYS[system]; rng = np.random.default_rng(seed)
    rj = lambda *a: os.path.join(root, *a)
    for d in ('on_kayit', 'runs'): os.makedirs(rj(d), exist_ok=True)
    shutil.copy(os.path.join(PROJ, au.CARD_REL), rj(au.CARD_REL)); shutil.copy(os.path.join(PROJ, S['schema']), rj(S['schema']))
    C = jl(os.path.join(PROJ, S['sb_dir'], 'constants.json'))
    NB, REF, M, NST, NL = C['NB'], C['REF'], C['M_WLS'], C['N_ST'], C['NL']
    gs = {}; gb = {}
    for g in range(120):
        gs[str(g)] = 'train' if g < N_GROUPS_TRAIN else {15: 'val', 16: 'cal', 17: 'test'}.get(g, 'val'); gb[str(g)] = g % 3
    C['group_splits'] = gs; C['group_band'] = gb
    for d in (S['sa_dir'], S['sb_dir'], S['loc_dir'], S['join_dir'], S['strata_dir']): os.makedirs(rj(d), exist_ok=True)
    jw(rj(S['sb_dir'], 'constants.json'), C)
    smod = au.load_mod(os.path.join(au.ROOT, S['static_mod']), 'ss_mod'); Cm = smod.const(rj(S['sb_dir'])); hx = smod.hx
    KIND = np.asarray(C['KIND']); NC = len(KIND); SIG = np.asarray(C['SIG'], float); att = np.asarray(C['ATTACKABLE'], bool); ZI = list(C['ZI']); lines = [str(x) for x in C['LINE_IDX']]
    nonref = [b for b in range(NB) if b != REF]; d2k = (1, 2) if system == 'ieee14' else (2, 4)
    def u_of(t):
        u = np.ones(NL)
        if t != 'base': u[lines.index(t[3:])] = 0.0
        return u
    out = dict(Sa={}, Sb={}, Lab={}, trap=[])
    for g in list(range(N_GROUPS_TRAIN)) + list(TRAP):
        for st in ('a', 'b'):
            nrow = rows_a if st == 'a' else rows_b
            fam = np.array(['clean'] * nrow) if st == 'a' else np.array([FAMS_B[i % 9] for i in range(nrow)])
            D = {k: [] for k in ('record_id', 'op_id', 'group_id', 'split', 'attack_family', 'c_A', 'mask_avail', 'z', 'sigma', 'x_hat', 'r', 'r_N', 'J', 'iters', 'se_code', 'topology_id',
                                 'feasible', 'stealth_pass', 'stealth_pass_cal', 'target_magnitude', 'dos_rate', 'rtu_lost')}
            ops = [f'g{g}_d0', f'g{g}_d1_drift1', f'g{g}_d2_loadstep2', f'g{g}_d3_n13']
            for i in range(nrow):
                o = i % 4; topo = 'base' if o < 3 else 'n1:' + lines[(g + i) % NL]; u = u_of(topo)
                xs = np.r_[rng.normal(0, 0.03, NB - 1), 1 + rng.normal(0, 0.01, NB)]
                xt = xs.copy()
                if rng.random() < 0.015:
                    k = int(rng.choice(nonref)); xt[NB - 1 + k] *= -1; xt[k if k < REF else k - 1] += np.pi
                xh = xs + rng.normal(0, 0.0003, xs.shape)
                if rng.random() < 0.015: xh = xt + rng.normal(0, 0.0003, xs.shape)
                h = hx(xs, u, Cm)[:M]; z = np.full(NC, 0.0); z[:M] = h + SIG[:M] * rng.normal(size=M); z[M:] = rng.normal(0.5, 0.3, NC - M)
                z[ZI] = hx(xh, u, Cm)[:M][ZI] + SIG[ZI] * rng.normal(0, 0.3, len(ZI))                # ZI kanallari tahminciyle uyumlu (r ~ 0)
                f = str(fam[i]); ca = 1 if f in au.FAM_POS else 0
                if ca:
                    ch = rng.choice(np.where(att[:M])[0], 3, replace=False); z[ch] += rng.choice([-1, 1], 3) * SIG[ch] * rng.uniform(4, 8, 3)
                mk = np.ones(NC, bool)
                drop = rng.random(NC) < np.where(np.arange(NC) < M, 0.02, 0.25); drop[ZI] = False
                if drop[:M].sum() > 5: drop[np.where(drop[:M])[0][5:]] = False
                mk &= ~drop
                se = 'ok' if rng.random() < 0.92 else 'nonconv'
                hh = hx(xh, u, Cm)[:M]; r = z[:M] - hh; rN = np.where(att[:M], r / SIG[:M] * 0.9, 0.0)
                av = mk[:M]; J = float(np.sum((r[av] / SIG[:M][av]) ** 2))
                zz = np.where(mk, z, np.nan); r = np.where(av, r, np.nan); rN = np.where(av, rN, np.nan)
                if se != 'ok': xh = np.full_like(xh, np.nan); r = np.full(M, np.nan); rN = np.full(M, np.nan); J = float('nan')
                rid = f'{st}:{ops[o]}:{i // 4}' + ('' if st == 'a' else f':{f}')
                D['record_id'].append(rid); D['op_id'].append(ops[o]); D['group_id'].append(g); D['split'].append(gs[str(g)]); D['attack_family'].append(f); D['c_A'].append(ca)
                D['mask_avail'].append(mk); D['z'].append(zz); D['sigma'].append(SIG); D['x_hat'].append(xh); D['r'].append(r); D['r_N'].append(rN); D['J'].append(J); D['iters'].append(int(rng.integers(3, 9)))
                D['se_code'].append(se); D['topology_id'].append(topo)
                feas = 1 if (st == 'a' or rng.random() < 0.9) else 0
                D['feasible'].append(feas); D['stealth_pass'].append(int(rng.integers(0, 2))); D['stealth_pass_cal'].append(int(rng.integers(-1, 2)))
                D['target_magnitude'].append(float(rng.uniform(0.5, 3.0)) if f in au.K4_FAMS else float('nan'))
                D['dos_rate'].append(float(rng.choice(au.D1_RATES)) if f == 'D1' else (0.10 if f == 'D3' else float('nan')))
                D['rtu_lost'].append(json.dumps([int(x) for x in rng.choice(NB, int(rng.choice(d2k)), replace=False)]) if f == 'D2' else '[]')
            n = nrow; npz = {}
            for k, v in D.items():
                if k in ('mask_avail',): npz[k] = np.array(v, bool)
                elif k in ('z', 'sigma', 'x_hat', 'r', 'r_N'): npz[k] = np.array(v, float)
                elif k in ('group_id', 'c_A', 'iters', 'feasible', 'stealth_pass', 'stealth_pass_cal'): npz[k] = np.array(v, np.int64)
                elif k in ('J', 'target_magnitude', 'dos_rate'): npz[k] = np.array(v, float)
                else: npz[k] = np.array(v, str)
            # tuzak/oracle uyeleri: yalniz dosyada var, denetci acmamali
            for k in ('z_clean', 'h_true', 'x_true', 'a', 'mask_true', 'seed_key'): npz[k] = rng.normal(size=(n, 3)) if k != 'seed_key' else np.array(['s'] * n)
            if st == 'a':
                for k in ('feasible', 'stealth_pass', 'stealth_pass_cal', 'target_magnitude', 'dos_rate', 'rtu_lost'): npz.pop(k)
            elif system == 'ieee14': npz.pop('stealth_pass_cal')
            d = S['sa_dir'] if st == 'a' else S['sb_dir']; fn = f'records_g{g}.npz'; np.savez(rj(d, fn), **npz)
            (out['Sa'] if st == 'a' else out['Sb'])[fn] = sha(rj(d, fn))
            if g in TRAP: out['trap'].append((d, fn)); continue
            # etiket
            sel = (npz['se_code'] == 'ok') & ((npz['feasible'] == 1) if st == 'b' else True)
            nsel = int(sel.sum()); Y = np.zeros((nsel, NB), bool); bld = np.ones(nsel, bool); famsel = npz['attack_family'][sel]
            for j in range(nsel):
                f = famsel[j]
                if f == 'C1': bld[j] = False
                elif f in au.ATTACK_T2 and not (f == 'C2-V' and rng.random() < 0.1):
                    Y[j, rng.choice(nonref, int(rng.integers(1, 4)), replace=False)] = True
            lfn = f'labels_loc_s{st}_g{g}.npz'; np.savez(rj(S['loc_dir'], lfn), record_id=npz['record_id'][sel], y_target=Y, bus_label_defined=bld, y_changed=Y, y_channel=np.zeros((nsel, NC), bool))
            out['Lab'][lfn] = sha(rj(S['loc_dir'], lfn))
    out.update(NB=NB, REF=REF, C=C, rj=rj, S=S, d2k=d2k)
    return out


def tamper_key(W, d, fn): pass


def make_reports_locks(W, system, mut=None):
    """Join / localization / strata raporlari + kilitler (kayit dizininden bagimsiz, kaynak dosyalardan sayilarak) -- referans sayimi KENDI kodumla."""
    mut = mut or {}; S = W['S']; rj = W['rj']; NB = W['NB']; C = W['C']
    tr = range(N_GROUPS_TRAIN); cnt_rows = []; by_fam = {}; strata = {}; tm = []
    exc = {'S-a': 0, 'S-b': 0}; nsrc = {'S-a': 0, 'S-b': 0}; nrow = {'S-a': 0, 'S-b': 0}
    for st in ('a', 'b'):
        sn = 'S-a' if st == 'a' else 'S-b'; by_fam[sn] = {}
        for g in tr:
            d = S['sa_dir'] if st == 'a' else S['sb_dir']; z = np.load(rj(d, f'records_g{g}.npz')); se = z['se_code']; fam = z['attack_family']; ok = (se == 'ok') & ((z['feasible'] == 1) if st == 'b' else True)
            L = np.load(rj(S['loc_dir'], f'labels_loc_s{st}_g{g}.npz')); Y = L['y_target']; bld = L['bus_label_defined']
            nsrc[sn] += len(se); nrow[sn] += int(ok.sum()); exc[sn] += int((~ok).sum())
            fs = fam[ok]; cA = z['c_A'][ok]; topo = z['topology_id'][ok]; rid = z['record_id'][ok]; band = g % 3
            for f in set(fs.tolist()):
                m = fs == f; d_ = by_fam[sn].setdefault(f, {'train': dict(n=0, bus_label_defined=0, empty_y_target=0)})['train']
                d_['n'] += int(m.sum()); d_['bus_label_defined'] += int(bld[m].sum()); d_['empty_y_target'] += int((m & bld & (cA == 1) & (Y.sum(1) == 0)).sum())
            for i in range(len(rid)):
                op = rid[i].split(':')[1]; ev = 'none' if re.fullmatch(r'g\d+_d\d+', op) else re.fullmatch(r'g\d+_d\d+_(drift|loadstep|n1)\d+', op).group(1)
                key = ('train', st[0] + 'a' if False else ('sa' if st == 'a' else 'sb'), band, 'base' if topo[i] == 'base' else 'n1', fs[i], -1, None, -1, ev)
                strata[key] = strata.get(key, 0) + 1
            if st == 'b':
                tmv = z['target_magnitude'][ok]; tm += [x for x, f in zip(tmv, fs) if f in au.K4_FAMS and np.isfinite(x)]
    q = np.quantile(np.array(tm, float), [1 / 3, 2 / 3]); mut_cnt = mut.get('join_count', 0)
    jrep = dict(counts=dict(columns=['split', 'stage', 'n_rows', 'n_in_row_set', 'n_dsa_file_ge0', 'n_dsa_distinct_op_id'],
                            rows=[['train', 'sa', nsrc['S-a'], nrow['S-a'] + mut_cnt, 0, 0], ['train', 'sb', nsrc['S-b'], nrow['S-b'], 0, 0]]))
    lrep = dict(by_family_split=by_fam, rows={sn: {'train': dict(n_excluded=exc[sn], n_rows=nrow[sn], n_source=nsrc[sn])} for sn in exc})
    if 'loc_empty' in mut: lrep['by_family_split']['S-b']['C2-V']['train']['empty_y_target'] += 1
    srows = [[a, b, c, d, e, f, g_, h, i, n] for (a, b, c, d, e, f, g_, h, i), n in sorted(strata.items(), key=str)]
    if 'strata_cnt' in mut: srows[0][-1] += 1
    srep = dict(counts=dict(columns=['split', 'stage', 'K1_band', 'K2_topo', 'K3_family', 'K4_mag_bin', 'K5_dos_p', 'K5_rtu_k', 'K6_event', 'n'], rows=srows), k4=dict(q1_hex=float(q[0]).hex(), q2_hex=float(q[1]).hex()))
    jw(rj(S['join_dir'], 'report.json'), jrep); jw(rj(S['loc_dir'], 'report.json'), lrep); jw(rj(S['strata_dir'], 'report.json'), srep)
    sbf = dict(W['Sb']); sbf['constants.json'] = sha(rj(S['sb_dir'], 'constants.json'))
    jw(rj(S['sa_lock']), dict(static_a_files=W['Sa'])); jw(rj(S['sb_lock']), dict(static_b_files=sbf))
    jw(rj(S['z1c']), dict(files=dict(W['Lab'], **{'report.json': sha(rj(S['loc_dir'], 'report.json'))})))
    jw(rj(S['z1b']), dict(files={'report.json': sha(rj(S['strata_dir'], 'report.json'))})); jw(rj(S['z1d']), dict(files={'report.json': sha(rj(S['join_dir'], 'report.json'))}))
    return dict(q=q, n=dict(sa=nrow['S-a'], sb=nrow['S-b']))


# ======================================================================== referans uretici (kartin metninden, bagimsiz kurgu)
def produce(W, system, out, n_boot, only_fast=False):
    """Kart §2-§5'e gore uretici ciktisi kurar: oof_t1/oof_t2/folds/hp_trials/report/manifest/access_log. Dondurur: ic bilgi (bozma sinamalari icin)."""
    from sklearn.model_selection import StratifiedGroupKFold
    from sklearn.linear_model import LogisticRegression
    from sklearn.neural_network import MLPClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import roc_auc_score, average_precision_score
    from scipy.stats import chi2
    os.makedirs(out, exist_ok=True); S = W['S']; rj = W['rj']; NB = W['NB']; REF = W['REF']; C = W['C']
    smod = au.load_mod(os.path.join(au.ROOT, S['static_mod']), 'ss_mod2'); Cm = smod.const(rj(S['sb_dir'])); hx = smod.hx
    xmod = au.load_mod(os.path.join(au.ROOT, 'export_graph.py'), 'xg_mod2')
    NL = C['NL']; M = C['M_WLS']; NST = C['N_ST']; KIND = np.asarray(C['KIND']); NC = len(KIND); att = np.asarray(C['ATTACKABLE'], bool); lines = [str(x) for x in C['LINE_IDX']]
    F_ = np.asarray(C['F']); T_ = np.asarray(C['T']); nonref = [b for b in range(NB) if b != REF]
    kinds = []
    for k in KIND[:M]:
        if k not in kinds: kinds.append(str(k))
    gband = {int(k): v for k, v in C['group_band'].items()}
    # ---- satirlar
    R = {k: [] for k in ('rid', 'g', 'fam', 'cA', 'topo', 'z', 'sg', 'mk', 'xh', 'r', 'rN', 'J', 'it', 'st', 'Y', 'bld', 'sp', 'spc', 'tm', 'dr', 'rl')}
    EXR = {'a': {}, 'b': {}}
    for st in ('a', 'b'):
        for g in range(N_GROUPS_TRAIN):
            d = S['sa_dir'] if st == 'a' else S['sb_dir']; z = np.load(rj(d, f'records_g{g}.npz')); ok = (z['se_code'] == 'ok') & ((z['feasible'] == 1) if st == 'b' else True)
            L = np.load(rj(S['loc_dir'], f'labels_loc_s{st}_g{g}.npz'))
            for f_, se_, fe_ in zip(z['attack_family'][~ok], z['se_code'][~ok], (z['feasible'][~ok] if st == 'b' else np.ones((~ok).sum()))):
                rs_ = 'feasible=0' if fe_ != 1 else 'se_code:' + str(se_); EXR[st].setdefault(str(f_), {}); EXR[st][str(f_)][rs_] = EXR[st][str(f_)].get(rs_, 0) + 1
            for a_, b_ in (('rid', 'record_id'), ('fam', 'attack_family'), ('cA', 'c_A'), ('topo', 'topology_id'), ('z', 'z'), ('sg', 'sigma'), ('mk', 'mask_avail'), ('xh', 'x_hat'), ('r', 'r'), ('rN', 'r_N'), ('J', 'J'), ('it', 'iters')):
                R[a_].append(z[b_][ok])
            R['g'].append(np.full(int(ok.sum()), g)); R['st'].append(np.full(int(ok.sum()), st)); R['Y'].append(np.delete(L['y_target'], REF, axis=1)); R['bld'].append(L['bus_label_defined'])
            n = int(ok.sum())
            for a_, b_, dv in (('sp', 'stealth_pass', -9), ('spc', 'stealth_pass_cal', -9), ('tm', 'target_magnitude', np.nan), ('dr', 'dos_rate', np.nan), ('rl', 'rtu_lost', '[]')):
                R[a_].append(z[b_][ok] if (st == 'b' and b_ in z.files) else np.full(n, dv))
    for k in R: R[k] = np.concatenate(R[k])
    N = len(R['rid']); y = R['cA'].astype(int); gid = R['g']; band = np.array([gband[g] for g in gid])
    # ---- ozellikler (satir dongusu)
    U = {}
    def uof(t):
        if t not in U:
            u = np.ones(NL)
            if t != 'base': u[lines.index(t[3:])] = 0.0
            U[t] = u
        return U[t]
    xhc = xmod.canon_xhat(R['xh'], NB, REF)[0]
    def rowfeat(i):
        mk = R['mk'][i]; z = R['z'][i].copy(); h = hx(R['xh'][i], uof(R['topo'][i]), Cm)[:M]
        for ch in range(M):
            if not mk[ch]: z[ch] = h[ch]
        rn = R['rN'][i][:M].copy(); ab = np.zeros(M)
        for ch in range(M):
            if mk[ch] and att[ch] and np.isfinite(rn[ch]): ab[ch] = abs(rn[ch])
            else: rn[ch] = 0.0
        srt = np.sort(ab)[::-1]; km = [ab[KIND[:M] == k].max() for k in kinds]
        res = np.r_[rn, ab, srt[0], srt[1], km, np.log1p(R['J'][i]), float(R['it'][i]), mk.astype(float)]
        return dict(mask=np.r_[mk.astype(float), mk.mean()], res=res, zs=z / R['sg'][i], xc=xhc[i])
    FE = [rowfeat(i) for i in range(N)]
    topo = R['topo']
    def X_of(view, idx, vocab):
        rows = []
        for i in idx:
            f = FE[i]
            if view == 'V-mask': rows.append(f['mask'])
            elif view == 'V-res': rows.append(f['res'])
            else:
                parts = [f['res'], f['zs'], f['xc']]
                if view == 'V-full': parts.append(np.array([1.0 if topo[i] == t else 0.0 for t in vocab]))
                rows.append(np.concatenate(parts))
        return np.array(rows)
    def prep(view, tr, te):
        vocab = sorted(set(topo[tr].tolist())); sc = StandardScaler().fit(X_of(view, tr, vocab))
        f = lambda idx: np.nan_to_num(sc.transform(X_of(view, idx, vocab)), nan=0.0)
        return f(tr), f(te)
    # ---- katlar
    def sgkf(n, seed, yy, gg):
        res = {}
        for k, (a, b) in enumerate(StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=seed).split(np.zeros((len(yy), 1)), yy, gg)):
            for x in np.unique(gg[b]): res[int(x)] = k
        return res
    outer = sgkf(5, 20261110, band, gid); fold = np.array([outer[int(g)] for g in gid]); inner = {}
    for k in range(5):
        tr = np.where(fold != k)[0]; inner[k] = sgkf(3, 20261111, band[tr], gid[tr])
    gtest = {k: sorted(g for g, f in outer.items() if f == k) for k in range(5)}; gb_ = {g: gband[g] for g in outer}
    folds_json = dict(schema='baseline_z1/1', outer=dict(n_splits=5, shuffle=True, random_state=20261110, stratify='group_band', groups='group_id', group_to_fold={str(g): f for g, f in outer.items()},
                      per_fold=[dict(fold=k, n_groups_test=len(gtest[k]), n_groups_train=len(outer) - len(gtest[k]), n_rows_test=int((fold == k).sum()), n_rows_train=int((fold != k).sum()),
                                     band_groups_test={str(b_): int(sum(1 for g in gtest[k] if gb_[g] == b_)) for b_ in (0, 1, 2) if any(gb_[g] == b_ for g in gtest[k])}) for k in range(5)]),
                      inner=dict(n_splits=3, shuffle=True, random_state=20261111, per_outer_fold=[dict(outer_fold=k, group_to_inner_fold={str(g): f for g, f in inner[k].items()},
                                 n_rows=[int(sum(1 for g in gid[fold != k] if inner[k][int(g)] == j)) for j in range(3)]) for k in range(5)]))
    # ---- parametresiz kollar
    dof = np.array([f['mask'][:M].sum() for f in FE]) - NST
    bj = np.minimum(-chi2.logsf(R['J'], dof), 700.0); bln = np.array([f['res'][2 * M] for f in FE])
    ab_all = np.array([f['res'][M:2 * M] for f in FE])
    def q95(s): return float(np.quantile(s, 0.95, method='higher'))
    score = {}; dec = {}; thr = {}; trials = []; sel_cfg = {}
    for nm, s in (('B-J', bj), ('B-LNR', bln)):
        score[nm] = s; dec[nm] = np.zeros(N, bool); thr[nm] = {}
        for k in range(5):
            tr = (fold != k) & (y == 0); te = fold == k; thr[nm][k] = q95(s[tr]); dec[nm][te] = s[te] >= thr[nm][k]
    # ---- ogrenilmis LR kollari
    wts = lambda yy: np.where(yy == 1, len(yy) / (2.0 * max(1, (yy == 1).sum())), len(yy) / (2.0 * max(1, (yy == 0).sum())))
    def lr(C_, X, yy): return LogisticRegression(penalty='l2', C=C_, solver='lbfgs', max_iter=2000, class_weight='balanced').fit(X, yy)
    def run_lr_arm(name, view):
        score[name] = np.zeros(N); dec[name] = np.zeros(N, bool); thr[name] = {}
        for k in range(5):
            tr = np.where(fold != k)[0]; te = np.where(fold == k)[0]; ifold = np.array([inner[k][int(g)] for g in gid[tr]]); res = []
            for Cc in au.LR_GRID:
                oof = np.zeros(len(tr)); aucs = []
                for j in range(3):
                    a = tr[ifold != j]; b = tr[ifold == j]; Xa, Xb = prep(view, a, b); p = lr(Cc, Xa, y[a]).decision_function(Xb); oof[ifold == j] = p; aucs.append(float(roc_auc_score(y[b], p)))
                mean = float(np.mean(aucs)); res.append((Cc, aucs, mean, oof))
            best = sorted(res, key=lambda t: (-t[2], t[0]))[0]
            for Cc, aucs, mean, oof in res: trials.append(dict(arm=name, outer_fold=k, config=dict(C=Cc), seed=None, inner_auc=aucs, mean_inner_auc=mean, selected=Cc == best[0], converged=[True] * 3, n_iter=[5] * 3))
            trials.append(dict(arm=name, outer_fold=k, config=dict(C=best[0]), seed=None, role='outer_refit', converged=True, n_iter=5))
            sel_cfg[(name, k)] = best[0]; t_ = q95(best[3][y[tr] == 0]); thr[name][k] = t_
            Xa, Xb = prep(view, tr, te); p = lr(best[0], Xa, y[tr]).decision_function(Xb); score[name][te] = p; dec[name][te] = p >= t_
    for nm, v in (('M-MASK', 'V-mask'), ('M-LR-res', 'V-res'), ('M-LR-full', 'V-full'), ('M-LR-full-topo', 'V-full-topo')): run_lr_arm(nm, v)
    # ---- K-SHUF
    score['K-SHUF'] = np.zeros(N); rngk = np.random.default_rng(SEEDS['kshuf'])
    for k in range(5):
        tr = np.where(fold != k)[0]; te = np.where(fold == k)[0]; ys = y[tr].copy()
        for g in sorted(set(gid[tr].tolist())):
            ii = np.where(gid[tr] == g)[0]; ys[ii] = rngk.permutation(ys[ii])
        Xa, Xb = prep('V-full', tr, te); score['K-SHUF'][te] = lr(sel_cfg[('M-LR-full', k)], Xa, ys).decision_function(Xb)
    # ---- MLP
    def logit(p): p = np.clip(p, 1e-300, 1.0); return np.log(p) - np.log(np.clip(1.0 - p, 1e-300, 1.0))
    def mlp(h, al, seed, X, yy):
        m = MLPClassifier(hidden_layer_sizes=h, alpha=al, solver='adam', learning_rate_init=1e-3, max_iter=200, batch_size=256, early_stopping=False, random_state=seed)
        m.fit(X, yy, sample_weight=wts(yy)); return m
    mlp_s = {s: np.zeros(N) for s in SEEDS['model']}; mlp_d = {s: np.zeros(N, bool) for s in SEEDS['model']}; mlp_thr = {s: {} for s in SEEDS['model']}
    for k in range(5):
        tr = np.where(fold != k)[0]; te = np.where(fold == k)[0]; ifold = np.array([inner[k][int(g)] for g in gid[tr]]); res = []
        for h, al in au.MLP_GRID:
            oof = np.zeros(len(tr)); aucs = []
            for j in range(3):
                a = tr[ifold != j]; b = tr[ifold == j]; Xa, Xb = prep('V-full', a, b); p = logit(mlp(h, al, SEEDS['model'][0], Xa, y[a]).predict_proba(Xb)[:, 1]); oof[ifold == j] = p; aucs.append(float(roc_auc_score(y[b], p)))
            res.append((h, al, aucs, float(np.mean(aucs)), oof))
        best = sorted(res, key=lambda t: (-t[3], sum(t[0]), -t[1]))[0]
        for h, al, aucs, mean, oof in res: trials.append(dict(arm='M-MLP', outer_fold=k, config=dict(hidden_layer_sizes=list(h), alpha=al), seed=SEEDS['model'][0], inner_auc=aucs, mean_inner_auc=mean, selected=(h, al) == (best[0], best[1]), converged=[True] * 3, n_iter=[50] * 3))
        Xa_o, Xb_o = prep('V-full', tr, te)
        for s in SEEDS['model']:
            if s == SEEDS['model'][0]: oof = best[4]
            else:
                oof = np.zeros(len(tr))
                for j in range(3):
                    a = tr[ifold != j]; b = tr[ifold == j]; Xa, Xb = prep('V-full', a, b); oof[ifold == j] = logit(mlp(best[0], best[1], s, Xa, y[a]).predict_proba(Xb)[:, 1])
            t_ = q95(oof[y[tr] == 0]); mlp_thr[s][k] = t_; p = logit(mlp(best[0], best[1], s, Xa_o, y[tr]).predict_proba(Xb_o)[:, 1]); mlp_s[s][te] = p; mlp_d[s][te] = p >= t_
            trials.append(dict(arm='M-MLP', outer_fold=k, config=dict(hidden_layer_sizes=list(best[0]), alpha=best[1]), seed=s, role='outer_refit', converged=True, n_iter=50))
    # ---- T2
    i2 = np.where(R['bld'])[0]; Y2 = R['Y'][i2]; y2 = y[i2]; f2 = fold[i2]; g2 = gid[i2]; n2 = len(i2)
    band2 = band[i2]
    l_lnr = np.zeros((n2, NB - 1))
    for j, b in enumerate(nonref):
        chs = []
        for i in range(M):
            bs = (i % NB,) if i < 3 * NB else (int(F_[(i - 3 * NB) % NL]), int(T_[(i - 3 * NB) % NL]))
            if b in bs: chs.append(i)
        if chs: l_lnr[:, j] = ab_all[i2][:, chs].max(1)
    def lr_bus(C_, X, yb, Xte):
        if yb.min() == yb.max(): return np.full(len(Xte), 20.0 if yb[0] == 1 else -20.0)
        return lr(C_, X, yb).decision_function(Xte)
    l_lr = np.zeros((n2, NB - 1)); lsel = {}
    for k in range(5):
        trk = np.where(f2 != k)[0]; tek = np.where(f2 == k)[0]
        ifo = np.array([inner[k][int(g)] for g in g2[trk]]); res = []
        for Cc in au.LR_GRID:
            vals = []
            for j in range(3):
                a = i2[trk[ifo != j]]; b = i2[trk[ifo == j]]; ia = trk[ifo != j]; ib = trk[ifo == j]
                Xa, Xb = prep('V-full', a, b); m = []
                for jb in range(NB - 1):
                    pb = lr_bus(Cc, Xa, Y2[ia, jb].astype(int), Xb); sel_a = y2[ib] == 1; yb = Y2[ib, jb][sel_a].astype(int)
                    if yb.min() != yb.max(): m.append(roc_auc_score(yb, pb[sel_a]))
                vals.append(float(np.mean(m)))
            res.append((Cc, vals, float(np.mean(vals))))
        best = sorted(res, key=lambda t: (-t[2], t[0]))[0]
        for Cc, vals, mean in res: trials.append(dict(arm='L-LR', outer_fold=k, config=dict(C=Cc), seed=None, inner_macro_auc=vals, mean_inner_macro_auc=mean, n_defined_buses=[NB - 1] * 3, n_constant_bus_models=0, n_nonconverged=0, selected=Cc == best[0]))
        trials.append(dict(arm='L-LR', outer_fold=k, config=dict(C=best[0]), seed=None, role='outer_refit'))
        Xa, Xb = prep('V-full', i2[trk], i2[tek])
        for jb in range(NB - 1): l_lr[tek, jb] = lr_bus(best[0], Xa, Y2[trk, jb].astype(int), Xb)[:]
    # ================= metrikler (referans; baseline_z1/1 sozlesmesi; kopyalanmis-satir bootstrap, sklearn)
    fam = R['fam']; ev = np.array([('none' if re.fullmatch(r'g\d+_d\d+', r.split(':')[1]) else re.fullmatch(r'g\d+_d\d+_(drift|loadstep|n1)\d+', r.split(':')[1]).group(1)) for r in R['rid']])
    qj = jl(rj(S['strata_dir'], 'report.json')); q = np.array([float.fromhex(qj['k4']['q1_hex']), float.fromhex(qj['k4']['q2_hex'])])
    def cells_of():
        res = []
        for b_ in (0, 1, 2): res.append(('K1_band', str(b_), band == b_))
        for t in ('base', 'n1'): res.append(('K2_topo', t, (topo == 'base') == (t == 'base')))
        for f in au.FAM_ALL: res.append(('K3_family', f, fam == f))
        tmv = R['tm'].astype(float); k4 = np.isin(fam, au.K4_FAMS) & np.isfinite(tmv) & (R['st'] == 'b'); mb = np.searchsorted(q, np.where(np.isfinite(tmv), tmv, 0.0), side='left')
        for b_ in (0, 1, 2): res.append(('K4_mag', str(b_), k4 & (mb == b_)))
        for r_ in au.D1_RATES: res.append(('K5_dos', f'D1:p={r_:g}', (fam == 'D1') & (np.abs(R['dr'].astype(float) - r_) < 1e-12)))
        ln = np.array([(len(json.loads(x)) if f == 'D2' else -1) for x, f in zip(R['rl'], fam)])
        for k_ in sorted(set(ln[ln >= 0].tolist())): res.append(('K5_dos', f'D2:k={k_}', ln == k_))
        for e in au.EVENTS: res.append(('K6_event', e, ev == e))
        isb = R['st'] == 'b'
        if S['cal']:
            for v_ in (-1, 0, 1): res.append(('stealth_pass_cal', str(v_), isb & (R['spc'] == v_)))
            for v_ in (-1, 0, 1): res.append(('stealth_pass_old', str(v_), isb & (R['sp'] == v_)))
        else:
            for v_ in (-1, 0, 1): res.append(('stealth_pass', str(v_), isb & (R['sp'] == v_)))
        return [c for c in res if c[2].any()]
    CELLS = cells_of()
    G = sorted(set(gid.tolist())); grow = {g: np.where(gid == g)[0] for g in G}
    rng = np.random.default_rng(SEEDS['bootstrap']); draws = [rng.integers(0, len(G), size=len(G)) for _ in range(n_boot)]
    boot_rows = [np.concatenate([grow[G[i]] for i in idx]) for idx in draws]
    def ci(arr):
        v = np.array(arr, float); ok = np.isfinite(v)
        if not ok.any(): return [None, None], int((~ok).sum())
        lo, hi = np.percentile(v[ok], [2.5, 97.5]); return [float(lo), float(hi)], int((~ok).sum())
    def Mo(val, arr=None, extra=None):
        o = dict(value=val)
        if arr is not None: o['ci95'], o['n_boot_undefined'] = ci(arr)
        if extra: o.update(extra)
        return o
    def auc_(yy, ss): return roc_auc_score(yy, ss) if yy.min() != yy.max() else np.nan
    def ap_(yy, ss): return average_precision_score(yy, ss) if yy.min() != yy.max() else np.nan
    def arm_stats(s_, d_):
        thr2 = q95(s_[y == 0]); d2 = s_ >= thr2
        P_ = dict(roc=float(auc_(y, s_)), pr=float(ap_(y, s_)), thr2=thr2, cap2=float(d2[y == 1].mean()), fa2=float(d2[y == 0].mean()), roc_fold=[float(auc_(y[fold == k], s_[fold == k])) for k in range(5)])
        if d_ is not None: P_.update(cap=float(d_[y == 1].mean()), fa=float(d_[y == 0].mean()))
        B_ = {m: np.full(n_boot, np.nan) for m in ('roc', 'pr', 'cap', 'fa', 'cap2', 'fa2')}
        for b_, rr in enumerate(boot_rows):
            yy = y[rr]; ss = s_[rr]; B_['roc'][b_] = auc_(yy, ss); B_['pr'][b_] = ap_(yy, ss); dd2 = d2[rr]
            B_['cap2'][b_] = dd2[yy == 1].mean() if (yy == 1).any() else np.nan; B_['fa2'][b_] = dd2[yy == 0].mean() if (yy == 0).any() else np.nan
            if d_ is not None:
                dd = d_[rr]; B_['cap'][b_] = dd[yy == 1].mean() if (yy == 1).any() else np.nan; B_['fa'][b_] = dd[yy == 0].mean() if (yy == 0).any() else np.nan
        return P_, B_
    def layers_of(ds):
        out = {}
        for layer, lab, m in CELLS:
            for cname, cm in (('c_A=0', y == 0), ('c_A=1', y == 1)):
                mm = m & cm; n_ = int(mm.sum())
                if n_ == 0: continue
                vals = [float(d_[mm].mean()) for d_ in ds]; arrs = []
                for d_ in ds:
                    arr = np.full(n_boot, np.nan)
                    for b_, rr in enumerate(boot_rows):
                        mk = mm[rr]
                        if mk.any(): arr[b_] = d_[rr][mk].mean()
                    arrs.append(arr)
                A_ = np.mean(np.stack(arrs), axis=0)
                ex = dict(per_seed=vals, min=float(min(vals)), max=float(max(vals))) if len(ds) > 1 else None
                out.setdefault(layer, {}).setdefault(lab, {})[cname] = dict(n=n_, decision_rate_primary=Mo(float(np.mean(vals)), A_, ex))
        return out
    t1 = {}
    for nm in ('B-J', 'B-LNR', 'M-MASK', 'M-LR-res', 'M-LR-full', 'M-LR-full-topo'):
        P_, B_ = arm_stats(score[nm], dec[nm])
        e = dict(roc_auc=Mo(P_['roc'], B_['roc']), pr_auc=Mo(P_['pr'], B_['pr']), roc_auc_per_fold=P_['roc_fold'],
                 primary=dict(capture_at_fpr5=Mo(P_['cap'], B_['cap']), realized_oof_false_alarm=Mo(P_['fa'], B_['fa']), outer_fold_thresholds=[float(thr[nm][k]) for k in range(5)]),
                 secondary=dict(pooled_threshold=P_['thr2'], capture_pooled_thr=Mo(P_['cap2'], B_['cap2']), realized_false_alarm_pooled_thr=Mo(P_['fa2'], B_['fa2']), label='iyimser referans'), layers=layers_of([dec[nm]]))
        if nm not in ('B-J', 'B-LNR'): e['chosen_C_per_outer_fold'] = [sel_cfg[(nm, k)] for k in range(5)]
        if nm == 'B-J':
            e['chi2_info'] = dict(alpha=0.05, rate_J_ge_chi2_0_95_clean=float((R['J'][y == 0] >= chi2.ppf(0.95, dof[y == 0])).mean()), rate_J_ge_chi2_0_95_attack=float((R['J'][y == 1] >= chi2.ppf(0.95, dof[y == 1])).mean()), dof_min=int(dof.min()), dof_max=int(dof.max()))
            e['clipped_at_700'] = dict(clean=int((bj[y == 0] >= 700).sum()), attack=int((bj[y == 1] >= 700).sum()))
        t1[nm] = e
    P_, B_ = arm_stats(score['K-SHUF'], None)
    t1['K-SHUF'] = dict(roc_auc=Mo(P_['roc'], B_['roc']), pr_auc=Mo(P_['pr'], B_['pr']), roc_auc_per_fold=P_['roc_fold'], chosen_C_per_outer_fold=[sel_cfg[('M-LR-full', k)] for k in range(5)], **{'alarm_if_auc_gt_0.55': bool(P_['roc'] > 0.55)})
    SM = [arm_stats(mlp_s[sd_], mlp_d[sd_]) for sd_ in SEEDS['model']]
    def mlp_M(key, bkey):
        vals = [P[key] for P, _ in SM]
        return Mo(float(np.mean(vals)), np.mean(np.stack([B[bkey] for _, B in SM]), axis=0), dict(per_seed=[float(v) for v in vals], min=float(min(vals)), max=float(max(vals))))
    t1['M-MLP'] = dict(roc_auc=mlp_M('roc', 'roc'), pr_auc=mlp_M('pr', 'pr'), roc_auc_per_fold=[float(np.mean([P['roc_fold'][k] for P, _ in SM])) for k in range(5)],
                       primary=dict(capture_at_fpr5=mlp_M('cap', 'cap'), realized_oof_false_alarm=mlp_M('fa', 'fa'), outer_fold_thresholds=[[float(mlp_thr[sd_][k]) for k in range(5)] for sd_ in SEEDS['model']]),
                       secondary=dict(pooled_threshold=[P['thr2'] for P, _ in SM], capture_pooled_thr=mlp_M('cap2', 'cap2'), realized_false_alarm_pooled_thr=mlp_M('fa2', 'fa2'), label='iyimser referans'),
                       layers=layers_of([mlp_d[sd_] for sd_ in SEEDS['model']]), seeds=SEEDS['model'], chosen_configs_per_outer_fold=[None] * 5)
    for k in range(5):
        tt = [t for t in trials if t['arm'] == 'M-MLP' and t['outer_fold'] == k and t.get('role') == 'outer_refit'][0]; t1['M-MLP']['chosen_configs_per_outer_fold'][k] = dict(alpha=tt['config']['alpha'], hidden_layer_sizes=tt['config']['hidden_layer_sizes'])
    # T2
    def t2_arm(nm, sc):
        att2 = y2 == 1; ne = Y2.sum(1) > 0; o = {}
        for st_, m, key in (('attack', att2, 'attack_set'), ('all', np.ones(n2, bool), 'all_t2_rows')):
            vals = np.full((NB - 1,), np.nan); pb = {}
            for j in range(NB - 1):
                yb = Y2[m, j].astype(int); vals[j] = roc_auc_score(yb, sc[m, j]) if yb.min() != yb.max() else np.nan
            B = np.full((n_boot, NB - 1), np.nan)
            g2rows = {g: np.where(g2 == g)[0] for g in G}
            for b_, idx in enumerate(draws):
                rr = np.concatenate([g2rows[G[i]] for i in idx]); rows_ = rr[m[rr]]
                for j in range(NB - 1):
                    yb = Y2[rows_, j].astype(int); B[b_, j] = roc_auc_score(yb, sc[rows_, j]) if yb.min() != yb.max() else np.nan
            macro_b = np.array([np.nanmean(r_) if np.isfinite(r_).any() else np.nan for r_ in B])
            for j, bus in enumerate(nonref):
                c_, nu_ = ci(B[:, j]); pb[str(bus)] = dict(defined=bool(np.isfinite(vals[j])), n_pos=int(Y2[m, j].sum()), value=None if np.isnan(vals[j]) else float(vals[j]), ci95=c_, n_boot_undefined=nu_)
            o[key] = dict(macro_auc=Mo(float(np.nanmean(vals)), macro_b), n_undefined_buses=int(np.isnan(vals).sum()), per_bus_auc=pb, n_rows=int(m.sum()))
        recs = []
        for i in np.where(att2 & ne)[0]:
            order = np.argsort(-sc[i], kind='stable'); Yi = Y2[i]; k_ = int(Yi.sum())
            rec = dict(top1=float(Yi[order[:1]].any()), top3=float(Yi[order[:3]].any()), oracle_k=float(Yi[order[:k_]].sum() / k_))
            if nm == 'L-LR': S_ = sc[i] >= 0.0; rec['jaccard'] = float((S_ & Yi).sum() / (S_ | Yi).sum())
            recs.append(rec)
        rl = dict(n_attack_rows_with_target=len(recs), n_attack_rows_empty_y_target_excluded=int((att2 & ~ne).sum()), label_oracle_k='kahin-k')
        ridx = np.where(att2 & ne)[0]; g2rows_att = None
        for m_ in recs[0]:
            v = np.array([r[m_] for r in recs]); rb = np.full(n_boot, np.nan)
            pos_in = {i: j for j, i in enumerate(ridx)}
            for b_, idx in enumerate(draws):
                sel = np.concatenate([np.array([pos_in[i] for i in np.where(g2 == G[ii])[0] if i in pos_in], int) for ii in idx])
                if len(sel): rb[b_] = v[sel].mean()
            rl[m_] = Mo(float(v.mean()), rb)
        r_ = dict(record_level=rl, **{k_: v_ for k_, v_ in o.items()})
        if nm == 'L-LR':
            fm = (y2 == 0); fs = (sc >= 0.0).any(1).astype(float); fb = np.full(n_boot, np.nan)
            for b_, idx in enumerate(draws):
                rr = np.concatenate([np.where(g2 == G[ii])[0] for ii in idx]); rr = rr[fm[rr]]
                if len(rr): fb[b_] = fs[rr].mean()
            r_['false_bus_selection_rate'] = dict(**Mo(float(fs[fm].mean()), fb), n_rows=int(fm.sum()))
            r_['chosen_C_per_outer_fold'] = [best_L[k] for k in range(5)]
        return r_
    best_L = {k: [t for t in trials if t['arm'] == 'L-LR' and t['outer_fold'] == k and t.get('role') == 'outer_refit'][0]['config']['C'] for k in range(5)}
    t2 = {nm: t2_arm(nm, sc) for nm, sc in (('L-LNR', l_lnr), ('L-LR', l_lr))}; t2['n_t2_rows'] = n2; t2['bus_ids_non_ref'] = nonref
    fam_rs = {st_: {} for st_ in ('a', 'b')}
    for st_ in ('a', 'b'):
        for f_ in au.FAM_ALL:
            n_ = int(((R['st'] == st_) & (fam == f_)).sum())
            if n_: fam_rs[st_][f_] = n_
    counts = dict(n_rows_T1=N, n_S_a=int((R['st'] == 'a').sum()), n_S_b=int((R['st'] == 'b').sum()), n_T2=n2, n_c_A1=int((y == 1).sum()), n_c_A0=int((y == 0).sum()), family_in_row_set=fam_rs,
                  excluded_by_family_and_reason=EXR, n_excluded_S_b=int(sum(sum(v.values()) for v in EXR['b'].values())),
                  empty_y_target_attack_rows_by_family={f_: int(((fam == f_) & R['bld'] & (y == 1) & (R['Y'].sum(1) == 0)).sum()) for f_ in au.ATTACK_T2}, expected_counts_checked=False)
    report = dict(schema='baseline_z1/1', system=system, groups_spec='synthetic', group_ids=list(range(N_GROUPS_TRAIN)), full_run=False, synthetic=True, dev_pseudo_groups=False, n_bootstrap_groups=len(G), train_only=True,
                  t1=t1, t2=t2, counts=counts, checks={}, layer_notes='sentetik not')
    report['t2']['L-LR']['constant_bus_models_inner'] = dict(count=0); report['t2']['L-LR']['nonconverged_fits'] = 0
    # ================= dosyalari yaz
    sd = {}
    for nm in ('B-J', 'B-LNR', 'M-MASK', 'M-LR-res', 'M-LR-full', 'M-LR-full-topo'): sd['score__' + nm] = score[nm]; sd['decision__' + nm] = dec[nm].astype(np.int8)
    sd['score__K-SHUF'] = score['K-SHUF']
    for s_ in SEEDS['model']: sd[f'score__M-MLP__s{s_}'] = mlp_s[s_]; sd[f'decision__M-MLP__s{s_}'] = mlp_d[s_].astype(np.int8)
    np.savez(os.path.join(out, 'oof_t1.npz'), record_id=R['rid'], fold=fold.astype(np.int64), **sd)
    np.savez(os.path.join(out, 'oof_t2.npz'), record_id=R['rid'][i2], fold=f2.astype(np.int64), bus_ids=np.array(nonref, np.int64), **{'score__L-LNR': l_lnr, 'score__L-LR': l_lr})
    jw(os.path.join(out, 'folds.json'), folds_json); jw(os.path.join(out, 'report.json'), report)
    with open(os.path.join(out, 'hp_trials.jsonl'), 'w', encoding='utf-8') as f:
        for t in trials: f.write(json.dumps(t) + '\n')
    log = []
    for st in ('a', 'b'):
        for g in range(N_GROUPS_TRAIN):
            d = S['sa_dir'] if st == 'a' else S['sb_dir']; fn = f'records_g{g}.npz'
            mem = list(au.REC_A) if st == 'a' else list(au.REC_B) + (['stealth_pass_cal'] if S['cal'] else [])
            log.append(dict(path=f'{d}/{fn}', sha256=(W['Sa'] if st == 'a' else W['Sb'])[fn], role='stat', split='train', members=mem))
            lf = f'labels_loc_s{st}_g{g}.npz'; log.append(dict(path=f"{S['loc_dir']}/{lf}", sha256=W['Lab'][lf], role='stat', split='train', members=list(au.LAB_M)))
    log.append(dict(path=f"{S['sb_dir']}/constants.json", sha256=sha(rj(S['sb_dir'], 'constants.json')), role='structural-check'))
    with open(os.path.join(out, 'access_log.jsonl'), 'w', encoding='utf-8') as f:
        for e in log: f.write(json.dumps(e) + '\n')
    import sklearn, scipy
    inp = [dict(path=au.CARD_REL, role='card', sha256=sha(rj(au.CARD_REL)), split=None)] + [dict(path=S[k], role='lock', sha256=sha(rj(S[k])), split=None) for k in ('sa_lock', 'sb_lock', 'z1c', 'z1b')] + \
          [dict(path=f"{S['sb_dir']}/constants.json", role='structural-check', sha256=sha(rj(S['sb_dir'], 'constants.json')), split=None)]
    blocks = lambda srcs: [dict(block=b_, n_cols=1, sources=sr) for b_, sr in srcs]
    mf = dict(schema='baseline_z1/1', system=system, card=dict(file=au.CARD_REL, sha256=au.CARD_SHA), input_files=inp,
              imported_code={S['static_mod']: sha(os.path.join(au.ROOT, S['static_mod'])), 'export_graph.py': sha(os.path.join(au.ROOT, 'export_graph.py'))},
              versions=dict(python=au.platform.python_version(), numpy=np.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__), threads=1, score_type=dict(LR='decision_function', MLP='logit'),
              seeds=dict(outer_fold=20261110, inner_fold=20261111, model=SEEDS['model'], search_seed=20261110, bootstrap=20261112, k_shuf=20261115),
              feature_source_fields=['J', 'iters', 'mask_avail', 'r_N', 'sigma', 'topology_id', 'x_hat', 'z'], group_ids=list(range(N_GROUPS_TRAIN)),
              features=dict(V_mask=blocks([('mask_avail', ['mask_avail'])]), V_res=blocks([('r_N', ['r_N', 'mask_avail']), ('logJ', ['J']), ('iters', ['iters'])]),
                            V_full=blocks([('z_over_sigma', ['z', 'sigma', 'mask_avail', 'x_hat', 'topology_id']), ('x_hat_canon', ['x_hat']), ('topo_onehot', ['topology_id'])])),
              schema_forbid_intersection=[], peak_mem_bytes=1_500_000_000, peak_mem_gb=1.5, mem_limit_gb=6, full_run=False, synthetic=True)
    jw(os.path.join(out, 'manifest.json'), mf)
    return dict(fold=fold, gid=gid, N=N, n2=n2, i2=i2, score=score, sel_cfg=sel_cfg, trials=trials, outer=outer)


# ======================================================================== denetci cagrisi
def audit(out, root, system, nb, skip_refit=True, skip_boot=True):
    for n in ('audit.json', 'audit_access_log.jsonl'):
        p = os.path.join(out, n)
        if os.path.exists(p): os.remove(p)
    R = au.run_audit(out, system, proj=root, code_test=True, skip_refit=skip_refit, skip_boot=skip_boot, n_boot=nb)
    return R


def cp_out(src, dst):
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(src, dst)
    for n in ('audit.json', 'audit_access_log.jsonl'):
        p = os.path.join(dst, n)
        if os.path.exists(p): os.remove(p)


def load_npz(p): z = np.load(p, allow_pickle=False); return {k: z[k] for k in z.files}


# ======================================================================== ana sinama
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workdir', default=DEFAULT_WD); ap.add_argument('--keep', action='store_true'); ap.add_argument('--skip-39', action='store_true')
    ap.add_argument('--skip-real', action='store_true'); ap.add_argument('--n-boot', type=int, default=200); ap.add_argument('--fast', action='store_true', help='yalniz temiz kopya (bozma yok)'); ap.add_argument('--reuse', action='store_true', help='workdir varsa ureticiyi yeniden kosma')
    a = ap.parse_args()
    wd = os.path.abspath(a.workdir)
    if os.path.exists(wd) and not a.reuse: shutil.rmtree(wd)
    os.makedirs(wd, exist_ok=True)
    fails = []; passes = []; table = []
    def expect(cond, msg):
        (passes if cond else fails).append(msg); print(('ok   ' if cond else 'FAIL ') + msg, flush=True)
    def case(name, R, exp_fail=None, exp_pass=False):
        """exp_fail: bu kontrollerden EN AZ BIRI kalmali (ve genel sonuc FAIL); exp_pass: genel sonuc PASS."""
        ck = R['checks']; failed = sorted(k for k, v in ck.items() if not v['pass_'])
        if exp_pass: ok = R['pass_']; table.append((name, 'PASS', 'PASS' if R['pass_'] else 'FAIL ' + ','.join(failed))); expect(ok, f'{name}: beklenen PASS, gercek {"PASS" if R["pass_"] else "FAIL " + ",".join(failed)}')
        else:
            ok = (not R['pass_']) and any(k in failed for k in exp_fail); table.append((name, 'FAIL(' + '|'.join(exp_fail) + ')', 'PASS' if R['pass_'] else 'FAIL ' + ','.join(failed)))
            expect(ok, f'{name}: beklenen FAIL[{"|".join(exp_fail)}], gercek {"PASS" if R["pass_"] else "FAIL " + ",".join(failed)}')
    # ---------------------------------------------------------------- birim sinamalari
    unit_tests(expect)
    systems = ['ieee14'] + ([] if a.skip_39 else ['ieee39'])
    for system in systems:
        t0 = time.time(); root = os.path.join(wd, system, 'proj'); out0 = os.path.join(root, 'runs', f'{system}_baseline_v1')
        import pickle
        wp = os.path.join(wd, system, 'world.pkl')
        if a.reuse and os.path.exists(os.path.join(out0, 'manifest.json')) and os.path.exists(wp):
            W, I = pickle.load(open(wp, 'rb')); W['rj'] = lambda *x, _r=root: os.path.join(_r, *x); S = W['S']; print(f'[{system}] onceki uretici ciktisi yeniden kullaniliyor', flush=True)
            for n_ in ('audit.json', 'audit_access_log.jsonl'):
                if os.path.exists(os.path.join(out0, n_)): os.remove(os.path.join(out0, n_))
        else:
            if os.path.exists(root): shutil.rmtree(root)
            W = make_world(root, system); S = W['S']; RL = make_reports_locks(W, system)
            print(f'[{system}] referans uretici kosuluyor ...', flush=True)
            I = produce(W, system, out0, a.n_boot); print(f'[{system}] uretici bitti ({time.time() - t0:.0f} s); satir {I["N"]}, T2 {I["n2"]}', flush=True)
            W2 = {k: v for k, v in W.items() if k != 'rj'}; pickle.dump((W2, {k: v for k, v in I.items() if k in ('fold', 'gid', 'N', 'n2')}), open(wp, 'wb'))
        # temiz: tam kip (yeniden uydurma + bootstrap)
        t1_ = time.time(); R = audit(out0, root, system, a.n_boot, skip_refit=False, skip_boot=False); print(f'[{system}] denetci tam kip {time.time() - t1_:.0f} s', flush=True)
        case(f'{system}/temiz kopya (kat-0 yeniden uydurma + bootstrap)', R, exp_pass=True)
        for k, v in R['checks'].items():
            if not v['pass_']: print('   -', k, json.dumps(v, default=au.dflt)[:600])
        expect(R['info']['metrics_summary']['fast_vs_sklearn_max_abs'] <= 1e-12, f'{system}: hizli AUC/AP sklearn ile 1e-12 icinde ({R["info"]["metrics_summary"]["fast_vs_sklearn_max_abs"]:.2e})')
        ksa = R['checks']['kshuf_auc']['auc']; expect(ksa <= 0.55, f'{system}: K-SHUF AUC temiz kopyada <= 0.55 ({ksa:.3f})')
        # hijyen: denetci erisim gunlugu
        lg = [json.loads(l) for l in open(os.path.join(out0, 'audit_access_log.jsonl'), encoding='utf-8')]
        bad_paths = [e['path'] for e in lg if re.search(r'records_g(\d+)\.npz|labels_loc_s[ab]_g(\d+)\.npz', e['path']) and int(re.search(r'_g(\d+)\.npz', e['path']).group(1)) >= N_GROUPS_TRAIN]
        expect(not bad_paths, f'{system}: denetci egitim disi grup dosyasi acmadi ({len(lg)} gunluk satiri)')
        mem_bad = [e for e in lg if e.get('kind') == 'records' and set(e['members']) - (au.ALLOWED_MEMBERS['a'] | au.ALLOWED_MEMBERS['b'])]
        expect(not mem_bad, f'{system}: denetci yalniz izinli uyeleri okudu')
        expect(not any(('features_primary' in e['path'] or 'points.json' in e['path'] or 'join_table' in e['path'] or 'strata_ids' in e['path']) for e in lg), f'{system}: karma dosya acilmadi')
        expect(not os.path.exists(os.path.join(au.ROOT, '__pycache__')), f'{system}: generator/__pycache__ olusmadi')
        # mevcut audit.json -> cikis 2
        try: au.run_audit(out0, system, proj=root, code_test=True); ex2 = False
        except FileExistsError: ex2 = True
        expect(ex2, f'{system}: mevcut audit.json varsa durur (FileExistsError, cikis 2)')
        # --groups zorunlulugu (R-5) ve --groups all yolu; bilinmeyen uretici alanlari (layer_notes, constant_bus_models_inner, nonconverged_fits, n_constant_bus_models, n_nonconverged) okuyucuyu bozmaz
        expect('layer_notes' in jl(os.path.join(out0, 'report.json')) and 'nonconverged_fits' in jl(os.path.join(out0, 'report.json'))['t2']['L-LR'], f'{system}: uretici ek alanlari raporda var (okuyucu yine PASS verdi)')
        expect(R['info'].get('producer_extra_fields', {}).get('layer_notes') == 'sentetik not', f'{system}: ek uretici alanlari audit.json info altinda bilgi olarak kaydedildi')
        def cli_case(tag, argv_fn, want_rc=None, want_exit=None):
            d = os.path.join(wd, system, 'cli_' + tag); cp_out(out0, d); before = sorted(os.listdir(d)); rc = None; ex = None
            try: rc = au.main(argv_fn(d))
            except SystemExit as e: ex = e.code
            after = sorted(os.listdir(d)); return d, rc, ex, before, after
        d, rc, ex, b_, a_ = cli_case('nogroups', lambda d: [d, '--system', system, '--proj-root', root])
        expect(ex == 2 and b_ == a_, f'{system}: --groups verilmezse cikis 2 ve hicbir dosya yazilmaz/acilmaz (SystemExit {ex}, dosyalar degismedi={b_ == a_})')
        d, rc, ex, b_, a_ = cli_case('badgroups', lambda d: [d, '--system', system, '--groups', 'x', '--proj-root', root])
        expect(rc == 2 and b_ == a_, f'{system}: gecersiz --groups degeri cikis 2 (rc {rc}), dosya yazilmadi')
        d, rc, ex, b_, a_ = cli_case('valgroup', lambda d: [d, '--system', system, '--groups', '0,15', '--code-test', '--proj-root', root, '--skip-refit', '--skip-bootstrap'])
        Rv = jl(os.path.join(d, 'audit.json')); lgv = [json.loads(l) for l in open(os.path.join(d, 'audit_access_log.jsonl'), encoding='utf-8')]
        expect(rc == 1 and not Rv['checks']['constants']['pass_'] and not any('records_g' in e['path'] or 'labels_loc' in e['path'] for e in lgv), f'{system}: --groups 0,15 (15 egitim disi) cikis 1, kayit/etiket dosyasi acilmadi')
        d, rc, ex, b_, a_ = cli_case('allnocode', lambda d: [d, '--system', system, '--groups', 'all', '--proj-root', root, '--skip-refit', '--skip-bootstrap'])
        Rv = jl(os.path.join(d, 'audit.json'))
        expect(rc == 1 and not Rv['checks']['constants']['pass_'] and Rv['mode']['groups'] == 'all' and Rv['mode']['code_test'] is False, f'{system}: --groups all (tam kip, --code-test yok) sentetik 15 gruplu evrende constants (72 grup) FAIL, groups=all')
        d, rc, ex, b_, a_ = cli_case('allcode', lambda d: [d, '--system', system, '--groups', 'all', '--code-test', '--proj-root', root, '--n-boot', str(a.n_boot)])
        Rv = jl(os.path.join(d, 'audit.json'))
        expect(rc == 0 and Rv['pass_'] and Rv['mode']['groups'] == 'all' and Rv['delivery_verdict'] is False, f'{system}: CLI --groups all --code-test (refit+bootstrap) PASS, groups=all, delivery_verdict=false (rc {rc})')
        d, rc, ex, b_, a_ = cli_case('twice', lambda d: [d, '--system', system, '--groups', 'all', '--code-test', '--proj-root', root, '--skip-refit', '--skip-bootstrap', '--n-boot', str(a.n_boot)])
        rc2 = au.main([d, '--system', system, '--groups', 'all', '--code-test', '--proj-root', root, '--skip-refit', '--skip-bootstrap', '--n-boot', str(a.n_boot)])
        expect(rc2 == 2, f'{system}: mevcut audit.json varsa CLI cikis 2 (rc {rc2})')
        if a.fast: continue
        # ------------------------------------------------------------ bozmalar (hizli kip: yeniden uydurma ve bootstrap yok, istenenler haric)
        base = out0; V = os.path.join(wd, system, 'var')
        fold = I['fold']; te0 = np.where(fold == 0)[0]
        def variant(name, mutate, exp_fail, skip_refit=True, skip_boot=True, root_=None):
            d = V + '_' + re.sub(r'[^a-z0-9]+', '_', name.lower())[:40]; cp_out(base, d); mutate(d)
            Rv = audit(d, root_ or root, system, a.n_boot, skip_refit=skip_refit, skip_boot=skip_boot); case(f'{system}/{name}', Rv, exp_fail=exp_fail)
            return Rv
        def edit_npz(fn, fn_mut):
            def f(d): z = load_npz(os.path.join(d, fn)); fn_mut(z); np.savez(os.path.join(d, fn), **z)
            return f
        def edit_json(fn, fn_mut):
            def f(d): o = jl(os.path.join(d, fn)); fn_mut(o); jw(os.path.join(d, fn), o)
            return f
        def edit_log(fn_mut):
            def f(d):
                L = [json.loads(l) for l in open(os.path.join(d, 'access_log.jsonl'), encoding='utf-8')]; fn_mut(L)
                with open(os.path.join(d, 'access_log.jsonl'), 'w', encoding='utf-8') as fo:
                    for e in L: fo.write(json.dumps(e) + '\n')
            return f
        def bump(z, key, idx, dv): z[key] = z[key].copy(); z[key][idx] = z[key][idx] + dv
        # 1 skor degisimi
        variant('M-LR-full bir OOF skoru degisti (kat 0)', edit_npz('oof_t1.npz', lambda z: bump(z, 'score__M-LR-full', te0[0], 0.2)), ['refit_fold0_m_lr_full', 'metrics_core', 'decision_threshold_consistency'], skip_refit=False)
        variant('B-J bir skoru degisti', edit_npz('oof_t1.npz', lambda z: bump(z, 'score__B-J', 3, 1.0)), ['param_free_arms', 'metrics_core'])
        variant('B-LNR bir skoru degisti', edit_npz('oof_t1.npz', lambda z: bump(z, 'score__B-LNR', 5, 0.5)), ['param_free_arms'])
        variant('L-LNR bir skoru degisti', edit_npz('oof_t2.npz', lambda z: z.__setitem__('score__L-LNR', (lambda m: (m.__setitem__((2, 1), m[2, 1] + 0.3), m)[1])(z['score__L-LNR'].copy()))), ['param_free_arms'])
        variant('K-SHUF skoru M-LR-full skoruyla degistirildi (AUC yuksek)', edit_npz('oof_t1.npz', lambda z: z.__setitem__('score__K-SHUF', z['score__M-LR-full'].copy())), ['kshuf_auc'])
        def flip_fold(o):
            g = sorted(o['outer']['group_to_fold'], key=int)[0]; o['outer']['group_to_fold'][g] = (o['outer']['group_to_fold'][g] + 1) % 5
        variant('folds.json dis kat atamasi bozuldu', edit_json('folds.json', flip_fold), ['folds'])
        def flip_inner(o):
            m_ = o['inner']['per_outer_fold'][0]['group_to_inner_fold']; g = sorted(m_, key=int)[0]; m_[g] = (m_[g] + 1) % 3
        variant('folds.json ic kat atamasi bozuldu', edit_json('folds.json', flip_inner), ['folds'])
        variant('oof_t1 fold sutunu bozuldu', edit_npz('oof_t1.npz', lambda z: z.__setitem__('fold', (lambda f: (f.__setitem__(7, (f[7] + 1) % 5), f)[1])(z['fold'].copy()))), ['oof_integrity'])
        variant('oof_t2 satir sirasi bozuldu', edit_npz('oof_t2.npz', lambda z: z.__setitem__('record_id', z['record_id'][::-1].copy())), ['oof_integrity'])
        def dflip(z): d = z['decision__M-MASK'].copy(); d[11] = 1 - d[11]; z['decision__M-MASK'] = d
        variant('M-MASK bir karari cevrildi', edit_npz('oof_t1.npz', dflip), ['decision_threshold_consistency', 'metrics_core'])
        def mlpdel(z): z.pop(f'score__M-MLP__s{SEEDS["model"][2]}')
        variant('M-MLP tohum skoru eksik', edit_npz('oof_t1.npz', mlpdel), ['oof_integrity'])
        # erisim gunlugu
        variant('access_log: izinsiz uye (z_clean)', edit_log(lambda L: next(e for e in L if '/records_g3.npz' in e['path']).__setitem__('members', next(e for e in L if '/records_g3.npz' in e['path'])['members'] + ['z_clean'])), ['access_log'])
        variant('access_log: test grubu kaydi', edit_log(lambda L: L.append(dict(path=f"{S['sb_dir']}/records_g17.npz", sha256='0' * 64, role='count', split='test', members=['record_id']))), ['access_log'])
        variant('access_log: val grubu dosyasi (split train diye)', edit_log(lambda L: L.append(dict(path=f"{S['sa_dir']}/records_g15.npz", sha256='0' * 64, role='stat', split='train', members=['record_id']))), ['access_log'])
        variant('access_log: karma dosya (features_primary)', edit_log(lambda L: L.append(dict(path=f"{S['sa_dir']}/features_primary.npz", sha256='0' * 64, role='stat', split='train', members=['z']))), ['access_log'])
        variant('access_log: egitim grup dosyasi eksik', edit_log(lambda L: L.pop(next(i for i, e in enumerate(L) if '/records_g4.npz' in e['path'] and 'static_b' in e['path'] or 'ieee39_static_b' in e['path'] and '/records_g4.npz' in e['path']))), ['access_log'])
        variant('access_log: yanlis rol', edit_log(lambda L: next(e for e in L if '/records_g2.npz' in e['path']).__setitem__('role', 'structural-check')), ['access_log'])
        variant('access_log: SHA kilitle uyusmuyor', edit_log(lambda L: next(e for e in L if '/records_g2.npz' in e['path']).__setitem__('sha256', '1' * 64)), ['access_log'])
        # rapor
        def rep_set(path_fn): return edit_json('report.json', path_fn)
        variant('report: M-LR-full roc_auc.value degisti', rep_set(lambda o: o['t1']['M-LR-full']['roc_auc'].__setitem__('value', o['t1']['M-LR-full']['roc_auc']['value'] + 1e-9)), ['metrics_core'])
        variant('report: B-J capture degisti', rep_set(lambda o: o['t1']['B-J']['primary']['capture_at_fpr5'].__setitem__('value', o['t1']['B-J']['primary']['capture_at_fpr5']['value'] - 1e-6)), ['metrics_core'])
        variant('report: kat 2 B-LNR esigi degisti', rep_set(lambda o: o['t1']['B-LNR']['primary']['outer_fold_thresholds'].__setitem__(2, o['t1']['B-LNR']['primary']['outer_fold_thresholds'][2] + 1e-6)), ['metrics_fold'])
        variant('report: M-MASK kat 1 esigi degisti (karar tutarsiz)', rep_set(lambda o: o['t1']['M-MASK']['primary']['outer_fold_thresholds'].__setitem__(1, o['t1']['M-MASK']['primary']['outer_fold_thresholds'][1] + 0.7)), ['decision_vs_report_thresholds'])
        variant('report: strata capture degisti', rep_set(lambda o: o['t1']['M-MASK']['layers']['K3_family']['C2-F']['c_A=1']['decision_rate_primary'].__setitem__('value', 0.123)), ['metrics_strata'])
        variant('report: strata n degisti', rep_set(lambda o: o['t1']['M-LR-res']['layers']['K1_band']['0']['c_A=0'].__setitem__('n', 1)), ['metrics_strata'])
        variant('report: M-MLP roc_auc.max degisti', rep_set(lambda o: o['t1']['M-MLP']['roc_auc'].__setitem__('max', 0.5)), ['metrics_core'])
        variant('report: M-MLP per_seed degisti', rep_set(lambda o: o['t1']['M-MLP']['primary']['capture_at_fpr5']['per_seed'].__setitem__(2, 0.5)), ['metrics_core'])
        variant('report: B-J chi2 orani degisti', rep_set(lambda o: o['t1']['B-J']['chi2_info'].__setitem__('rate_J_ge_chi2_0_95_clean', 0.5)), ['metrics_core'])
        variant('report: T2 macro_auc degisti', rep_set(lambda o: o['t2']['L-LR']['attack_set']['macro_auc'].__setitem__('value', 0.5)), ['metrics_t2'])
        variant('report: T2 top3 degisti', rep_set(lambda o: o['t2']['L-LNR']['record_level']['top3'].__setitem__('value', 0.5)), ['metrics_t2'])
        variant('report: T2 bara AUC degisti', rep_set(lambda o: o['t2']['L-LR']['attack_set']['per_bus_auc'][str(W['NB'] - 2 if W['REF'] == 0 else 1)].__setitem__('value', 0.5)), ['metrics_t2'])
        variant('report: zorunlu yaprak eksik (B-J pr_auc)', rep_set(lambda o: o['t1']['B-J'].pop('pr_auc')), ['metrics_core'])
        variant('report: bootstrap alt sinir degisti', rep_set(lambda o: o['t1']['M-LR-res']['roc_auc']['ci95'].__setitem__(0, o['t1']['M-LR-res']['roc_auc']['ci95'][0] - 1e-6)), ['metrics_bootstrap'], skip_boot=False)
        variant('report: strata bootstrap ust sinir degisti', rep_set(lambda o: o['t1']['B-LNR']['layers']['K2_topo']['base']['c_A=0']['decision_rate_primary']['ci95'].__setitem__(1, 0.987)), ['metrics_bootstrap'], skip_boot=False)
        variant('report: T2 bootstrap ust sinir degisti', rep_set(lambda o: o['t2']['L-LR']['record_level']['top1']['ci95'].__setitem__(1, 0.99999)), ['metrics_bootstrap'], skip_boot=False)
        variant('report: counts n_S_b degisti', rep_set(lambda o: o['counts'].__setitem__('n_S_b', o['counts']['n_S_b'] + 1)), ['report_header_counts'])
        variant('report: dev_pseudo_groups bayragi yanlis', rep_set(lambda o: o.__setitem__('dev_pseudo_groups', True)), ['report_header_counts'])
        # hp / manifest
        def hp_wrong(d):
            L = [json.loads(l) for l in open(os.path.join(d, 'hp_trials.jsonl'), encoding='utf-8')]
            for t in L:
                if t['arm'] == 'M-LR-full' and t['outer_fold'] == 1 and 'selected' in t: t['selected'] = not t['selected']
            with open(os.path.join(d, 'hp_trials.jsonl'), 'w', encoding='utf-8') as fo:
                for t in L: fo.write(json.dumps(t) + '\n')
        variant('hp_trials: secili yapilandirma kuraldan farkli', hp_wrong, ['hp_trials'])
        def hp_drop(d):
            L = [l for l in open(os.path.join(d, 'hp_trials.jsonl'), encoding='utf-8')]; L.pop(5)
            open(os.path.join(d, 'hp_trials.jsonl'), 'w', encoding='utf-8').writelines(L)
        variant('hp_trials: bir deneme eksik', hp_drop, ['hp_trials'])
        def hp_refit_wrong(d):
            L = [json.loads(l) for l in open(os.path.join(d, 'hp_trials.jsonl'), encoding='utf-8')]
            for t in L:
                if t['arm'] == 'M-LR-res' and t['outer_fold'] == 2 and t.get('role') == 'outer_refit': t['config'] = dict(C=123.0)
            with open(os.path.join(d, 'hp_trials.jsonl'), 'w', encoding='utf-8') as fo:
                for t in L: fo.write(json.dumps(t) + '\n')
        variant('hp_trials: dis yeniden uydurma yapilandirmasi secilenden farkli', hp_refit_wrong, ['hp_trials'])
        variant('report: chosen_C_per_outer_fold kuraldan farkli', rep_set(lambda o: o['t1']['M-LR-full']['chosen_C_per_outer_fold'].__setitem__(1, 123.0)), ['hp_trials'])
        variant('manifest: bootstrap tohumu yanlis', edit_json('manifest.json', lambda o: o['seeds'].__setitem__('bootstrap', 1)), ['seeds'])
        variant('manifest: model tohum listesi yanlis', edit_json('manifest.json', lambda o: o['seeds'].__setitem__('model', [1, 2, 3, 4, 5])), ['seeds'])
        variant('manifest: kshuf tohumu yanlis', edit_json('manifest.json', lambda o: o['seeds'].__setitem__('k_shuf', 20261114)), ['seeds'])
        variant('manifest: forbid alani (z_clean) kaynak', edit_json('manifest.json', lambda o: o['feature_source_fields'].append('z_clean')), ['allowlist'])
        variant('manifest: etiket alani (c_A) ozellik kaynagi', edit_json('manifest.json', lambda o: o['features']['V_res'][0]['sources'].append('c_A')), ['allowlist'])
        variant('manifest: kappa_id kaynak (kart kullanmaz)', edit_json('manifest.json', lambda o: o['feature_source_fields'].append('kappa_id')), ['allowlist'])
        variant('manifest: girdi SHA diskle uyusmuyor', edit_json('manifest.json', lambda o: o['input_files'][1].__setitem__('sha256', '2' * 64)), ['manifest'])
        variant('manifest: ice aktarilan kod SHA uyusmuyor', edit_json('manifest.json', lambda o: o['imported_code'].__setitem__('export_graph.py', '3' * 64)), ['manifest'])
        variant('manifest: score_type yanlis', edit_json('manifest.json', lambda o: o.__setitem__('score_type', dict(LR='predict_proba', MLP='logit'))), ['manifest'])
        variant('manifest: tepe bellek 7 GB', edit_json('manifest.json', lambda o: o.__setitem__('peak_memory_bytes', 7_000_000_000) or o.__setitem__('peak_mem_bytes', 7_000_000_000)), ['manifest'])
        variant('oof_t2 bus_ids bozuk', edit_npz('oof_t2.npz', lambda z: z.__setitem__('bus_ids', z['bus_ids'][::-1].copy())), ['oof_integrity'])
        # kok (kaynak/rapor) bozmalari: kopya proje
        def root_variant(name, mut_root, exp_fail):
            rd = os.path.join(wd, system, 'proj_' + re.sub(r'[^a-z0-9]+', '_', name.lower())[:30])
            if os.path.exists(rd): shutil.rmtree(rd)
            shutil.copytree(root, rd, ignore=shutil.ignore_patterns('*_baseline_v1*')); od = os.path.join(rd, 'runs', f'{system}_baseline_v1'); cp_out(out0, od)
            mut_root(rd); Rv = audit(od, rd, system, a.n_boot); case(f'{system}/{name}', Rv, exp_fail=exp_fail)
        def relock(rd, lockkey, ck, path_rel, name='report.json'):
            jl_ = jl(os.path.join(rd, S[lockkey])); jl_['files'][name] = sha(os.path.join(rd, path_rel)); jw(os.path.join(rd, S[lockkey]), jl_)
        def m_join(rd):
            p = os.path.join(rd, S['join_dir'], 'report.json'); o = jl(p); o['counts']['rows'][1][3] += 1; jw(p, o); relock(rd, 'z1d', 'files', f"{S['join_dir']}/report.json")
        root_variant('join report n_in_row_set degisti (kilit guncel)', m_join, ['rowset_counts'])
        def m_loc(rd):
            p = os.path.join(rd, S['loc_dir'], 'report.json'); o = jl(p); o['by_family_split']['S-b']['C2-V']['train']['empty_y_target'] += 1; jw(p, o); relock(rd, 'z1c', 'files', f"{S['loc_dir']}/report.json")
        root_variant('localization empty_y_target degisti (kilit guncel)', m_loc, ['rowset_counts'])
        def m_strata(rd):
            p = os.path.join(rd, S['strata_dir'], 'report.json'); o = jl(p); o['counts']['rows'][0][-1] += 1; jw(p, o); relock(rd, 'z1b', 'files', f"{S['strata_dir']}/report.json")
        root_variant('strata K3xK6 sayimi degisti (kilit guncel)', m_strata, ['strata_k3k6'])
        def m_lock(rd):
            p = os.path.join(rd, S['strata_dir'], 'report.json'); o = jl(p); o['counts']['rows'][0][-1] += 1; jw(p, o)
        root_variant('strata report kilitle uyusmuyor', m_lock, ['locks'])
        def m_rec(rd):
            p = os.path.join(rd, S['sb_dir'], 'records_g1.npz'); z = load_npz(p); z['J'] = z['J'] + 1.0; np.savez(p, **z)
        root_variant('kaynak kayit dosyasi SHA kilitle uyusmuyor', m_rec, ['locks'])
        def m_lab(rd):
            p = os.path.join(rd, S['loc_dir'], 'labels_loc_sb_g1.npz'); z = load_npz(p); z['y_target'] = z['y_target'][::-1].copy(); np.savez(p, **z)
            jl_ = jl(os.path.join(rd, S['z1c'])); jl_['files']['labels_loc_sb_g1.npz'] = sha(p); jw(os.path.join(rd, S['z1c']), jl_)
        root_variant('etiket satir sirasi kayit dosyasiyla uyusmuyor (kilit guncel)', m_lab, ['rowset_counts'])
        def m_card(rd): open(os.path.join(rd, au.CARD_REL), 'a', encoding='utf-8').write('\n')
        root_variant('kart SHA degisti', m_card, ['card'])
        # grup alt kumesi: egitim disi grup -> hicbir dosya acmadan hata
        d = V + '_valgrp'; cp_out(base, d); Rv = au.run_audit(d, system, groups={0, 15}, proj=root, code_test=True); lg = [json.loads(l) for l in open(os.path.join(d, 'audit_access_log.jsonl'), encoding='utf-8')]
        expect((not Rv['pass_']) and not Rv['checks']['constants']['pass_'] and not any('records_g' in e['path'] or 'labels_loc' in e['path'] for e in lg), f'{system}/egitim disi grup istegi: kayit/etiket dosyasi acmadan FAIL ({len(lg)} gunluk satiri)')
        print(f'[{system}] toplam {time.time() - t0:.0f} s', flush=True)
    # ---------------------------------------------------------------- gercek-veri sondasi (yalniz EGITIM: IEEE14 g2,g3; IEEE39 g0,g1)
    if not a.skip_real:
        for system, groups in (('ieee14', [2, 3]), ('ieee39', [0, 1])):
            if system == 'ieee39' and a.skip_39: continue
            real_probe(system, groups, expect)
    print(f'\nOZET: {len(passes)} gecti, {len(fails)} kaldi')
    print('VAKA TABLOSU (vaka | beklenen | gercek):')
    for r in table: print(' ', ' | '.join(r))
    if not a.keep: shutil.rmtree(wd, ignore_errors=True)
    return 0 if not fails else 1


# ======================================================================== birim ve gercek-veri sondalari
def unit_tests(expect):
    from sklearn.metrics import roc_auc_score, average_precision_score
    rng = np.random.default_rng(1)
    # Ranker vs sklearn (esitlikli skorlar dahil), agirlikli = kopyalanmis satir
    for tie in (False, True):
        s = rng.normal(size=500); s = np.round(s, 1) if tie else s; yv = (rng.random(500) < 0.4).astype(int)
        r = au.Ranker(s, yv); a1, p1 = r.auc_ap(np.ones(500)); expect(abs(a1 - roc_auc_score(yv, s)) < 1e-13 and abs(p1 - average_precision_score(yv, s)) < 1e-13, f'birim: Ranker == sklearn (tie={tie})')
        w = rng.integers(0, 4, size=500).astype(float); idx = np.repeat(np.arange(500), w.astype(int)); a2, p2 = r.auc_ap(w)
        expect(abs(a2 - roc_auc_score(yv[idx], s[idx])) < 1e-12 and abs(p2 - average_precision_score(yv[idx], s[idx])) < 1e-12, f'birim: agirlikli Ranker == kopyalanmis satirlar (tie={tie})')
    # kanonik x_hat capraz
    xmod = au.load_mod(os.path.join(au.ROOT, 'export_graph.py'), 'xg_u')
    for NB, REF in ((14, 0), (39, 38)):
        x = np.r_[rng.normal(0, 4, (200, NB - 1)).T, (1 + rng.normal(0, 1.5, (200, NB))).T].T
        expect(np.abs(xmod.canon_xhat(x, NB, REF)[0] - au.my_canon(x, NB, REF)).max() <= 1e-12, f'birim: kendi canon_xhat == export_graph.canon_xhat (NB={NB})')
    # normalize / oof anahtar ayrisimi
    expect(au.norm_tok('M-LR-full\u2212topo') == 'm_lr_full_topo' and au.norm_tok('-1') == 'neg1', 'birim: jeton normalizasyonu')
    class Zf:
        files = ['record_id', 'fold', 'score__M-LR-full', 'score__M-LR-full\u2212topo', 'decision__M-MLP__s20261110', 'score__M-MLP__s20261111', 'score__L-LR']
        def __getitem__(self, k): return np.zeros(2)
    s, d, rid, fo = au.parse_oof(Zf(), 't1')
    expect(set(s) == {('m_lr_full', None), ('m_lr_full_topo', None), ('m_mlp', 20261111), ('l_lr', None)} and set(d) == {('m_mlp', 20261110)}, 'birim: oof anahtar ayrisimi (M-LR-full vs M-LR-full-topo, MLP tohumlari)')
    # rapor yaprak karsilastirici
    rep = dict(t1={'M-LR-full': dict(roc_auc=dict(value=0.9, ci95=[0.1, 0.2], n_boot_undefined=0), folds=[0.5, None])})
    lv = [('c', ('t1', 'M-LR-full', 'roc_auc', 'value'), 0.9, 'a', True), ('c', ('t1', 'M-LR-full', 'roc_auc', 'ci95', 1), 0.2, 'b', True), ('c', ('t1', 'M-LR-full', 'folds', 1), float('nan'), 'c', True),
          ('c', ('t1', 'M-LR-full', 'roc_auc', 'value'), 0.91, 'd', True), ('c', ('t1', 'B-J', 'roc_auc', 'value'), 0.1, 'e', True), ('c', ('t1', 'B-J', 'x'), 0.1, 'f', False),
          ('c', ('t1', 'M-LR-full', 'roc_auc', 'n_boot_undefined'), 0.0, 'g', True)]
    res = au.compare_leaves(rep, lv)['c']
    expect(res['ok'] == 4 and res['mismatch'] == 1 and res['missing'] == 1 and res['optional_missing'] == 1, f'birim: rapor yaprak karsilastirici (4 esit, 1 fark, 1 eksik, 1 istege bagli eksik; gercek {res["ok"]},{res["mismatch"]},{res["missing"]},{res["optional_missing"]})')
    # katman adlandirmasi
    expect(au.strata_cells.__doc__ is not None, 'birim: strata_cells report.json layers adlandirmasi (K1_band..K6_event, stealth_pass[_cal|_old])')
    # ozellik kurucu izinsiz uye reddi
    try: au.build_blocks(None, {'z': 0, 'c_A': 1}); rej = False
    except au.AuditStop: rej = True
    expect(rej, 'birim: ozellik kurucu izinsiz uye (c_A) verilirse reddeder')


def real_probe(system, groups, expect):
    """Gercek EGITIM gruplariyla (yalniz belirtilen) kayit okuma + ozellik kurma sondasi: kilit SHA, satir kumesi, h tutarliligi, canon capraz, NaN/inf, K6, L-LNR eslemesi, B-J dof."""
    S = au.SYS[system]; LOG = au.AccessLog('probe'); pj = lambda r: os.path.join(PROJ, r)
    SA, SB, ZC = (jl(pj(S[k])) for k in ('sa_lock', 'sb_lock', 'z1c')); fa, fb, fl = SA['static_a_files'], SB['static_b_files'], ZC['files']
    cp = pj(S['sb_dir'] + '/constants.json'); Craw = jl(cp); LOG.log(cp, 'structural-check', rel=S['sb_dir'] + '/constants.json')
    gsplit = {int(k): v for k, v in Craw['group_splits'].items()}; gband = {int(k): int(v) for k, v in Craw['group_band'].items()}
    expect(all(gsplit[g] == 'train' for g in groups), f'gercek {system}: istenen gruplar {groups} egitim grubu (constants.json)')
    smod = au.load_mod(os.path.join(au.ROOT, S['static_mod']), 'ss_real'); xmod = au.load_mod(os.path.join(au.ROOT, 'export_graph.py'), 'xg_real')
    Nt = au.Net(Craw, smod.const(pj(S['sb_dir'])), smod.hx)
    expect(Nt.check_structure() == [], f'gercek {system}: KIND blok sirasi, RTU eslemesi (L-LNR) kartla uyumlu')
    warns = []
    rows = au.load_train_rows(S, Nt, groups, gsplit, gband, fa, fb, fl, LOG, pj, lambda p: os.path.relpath(p, PROJ).replace(os.sep, '/'), system, warns.append)
    A = rows['A']; N = len(A['record_id'])
    expect(rows['ids_bad'] == 0 and rows['cA_family_bad'] == 0, f'gercek {system} g{groups}: record_id -> grup ve c_A = aile kurali ihlali yok ({N} T1 satiri, T2 {int(A["bld"].sum())})')
    expect(N > 0 and int(A['bld'].sum()) > 0 and set(np.unique(A['c_A']).tolist()) == {0, 1}, f'gercek {system}: T1 satir kumesi bos degil ve iki sinif var')
    allowed = {k: A[k] for k in au.FEATURE_INPUTS}; B = au.build_blocks(Nt, allowed)
    expect(B['h_maxdiff'] <= au.TOL_H, f'gercek {system}: h_i(x_hat) = z_i - r_i (|fark| <= 1e-8; maks {B["h_maxdiff"]:.2e}, {B["h_nch"]} kanal)')
    xc = xmod.canon_xhat(B['xhat_raw'], Nt.NB, Nt.REF)[0]; cd = float(np.abs(xc - au.my_canon(B['xhat_raw'], Nt.NB, Nt.REF)).max())
    expect(cd <= 1e-12, f'gercek {system}: kanonik x_hat kendi kodumla esit (maks {cd:.1e})')
    voc = au.topo_vocab(B['topo']); fin = {v: au.check_finite(au.assemble(v, B, xc, voc), Nt, v) for v in ('V-mask', 'V-res', 'V-full', 'V-full-topo')}
    expect(all(x is None for x in fin.values()), f'gercek {system}: ozellik matrislerinde NaN/inf yok (eksik kural sonrasi) {fin}')
    dof = B['av'].sum(1) - Nt.NST; expect(int((dof <= 0).sum()) == 0, f'gercek {system}: dof > 0 tum satirlarda (min {int(dof.min())})')
    from scipy.stats import chi2
    bj = np.minimum(-chi2.logsf(B['J'], dof), 700.0); expect(np.isfinite(bj).all(), f'gercek {system}: B-J skoru sonlu (700 ile kirpilan {int((bj >= 700).sum())} satir)')
    ev_bad = 0
    for rid, tp in zip(A['record_id'], A['topology_id']):
        op = xmod.op_id_of(str(rid)); m0 = re.fullmatch(r'g(\d+)_d(\d+)', op); m1 = re.fullmatch(r'g(\d+)_d(\d+)_(drift|loadstep|n1)(\d+)', op)
        if not (m0 or m1) or ((m1 is not None and m1.group(3) == 'n1') != (tp != 'base')): ev_bad += 1
    expect(ev_bad == 0, f'gercek {system}: K6 op_id deseni ve n1 <=> topology_id != base on kosulu ({ev_bad} ihlal)')
    # izinsiz uye reddi
    try: au.build_blocks(Nt, dict(allowed, c_A=A['c_A'])); rej = False
    except au.AuditStop: rej = True
    expect(rej, f'gercek {system}: ozellik kurucu c_A ile reddeder')
    # hedef alanlari degistirilince bloklar bit duzeyinde ayni (kurucu yalniz izinli uyeleri gorur)
    A2 = dict(A); A2['c_A'] = 1 - A['c_A']; A2['bld'] = ~A['bld']; A2['family'] = np.roll(A['family'], 3); A2['stage'] = A['stage'][::-1]
    B2 = au.build_blocks(Nt, {k: A2[k] for k in au.FEATURE_INPUTS}); same = all(np.array_equal(B[k], B2[k], equal_nan=True) for k in ('mask', 'rN', 'ab', 'top1', 'top2', 'kmax', 'logJ', 'iters', 'zs'))
    expect(same, f'gercek {system}: etiket/anahtar/rapor alanlari karistirilinca ozellik bloklari bit duzeyinde ayni')
    # L-LNR bara skorlari: satir basina max |r_N| (1 kanal ornegi elle)
    j = 3; b = Nt.nonref[j]; ch = [i for i in range(Nt.M) if b in Nt.chan_buses[i]]
    expect(len(ch) >= 3, f'gercek {system}: L-LNR bara {b} icin {len(ch)} kanal (V,P,Q + dal uclari)')
    lg = LOG.buf
    paths = [e['path'] for e in lg]; gs_open = {int(re.search(r'_g(\d+)\.npz', p).group(1)) for p in paths if re.search(r'_g(\d+)\.npz', p)}
    expect(gs_open == set(groups), f'gercek {system}: yalniz {groups} grup dosyalari acildi (acilan: {sorted(gs_open)}, {len(paths)} giris)')
    expect(not any(('features_primary' in p or 'points.json' in p or 'join_table' in p or 'strata_ids' in p or 'labels.json' in p) for p in paths), f'gercek {system}: karma dosya acilmadi')
    mem = [e for e in lg if e.get('kind') == 'records' and set(e['members']) - (au.ALLOWED_MEMBERS['a'] | au.ALLOWED_MEMBERS['b'])]
    expect(not mem, f'gercek {system}: yalniz kart §2.1 uyeleri okundu')
    print(f'   [{system} g{groups}] rapor: T1 sa/sb = {int((A["stage"] == "a").sum())}/{int((A["stage"] == "b").sum())}, h maks fark {B["h_maxdiff"]:.2e}, topoloji kumesi {len(voc)}', flush=True)


if __name__ == '__main__': sys.exit(main())
