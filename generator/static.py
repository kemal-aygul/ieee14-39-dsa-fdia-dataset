# Ek S (S-a) ve Ek S-b (S-b0) statik türev sürücüsü. TDS yok; tek süreç.
#   python static.py --stage a --approved        → runs/static_a_<sürüm8>/
#   python static.py --stage b --approved        → runs/static_b_<sürüm8>/  (S-a çıktısını SHA ile okur)
#   --sa-dir DIR  S-a klasörünü açıkça verir. --t13b-child iç kullanım (T13b ayrı süreç).
#   --smoke N     yalnız ilk N eğitim grubu → runs/static_<a|b>_smoke_<sürüm8>/ (kod doğrulama; success hep false; onay gerekmez)
# Kod sınaması ayrı dosyadadır (code_test_static.py); --codetest burada yoktur.
import os, sys, json, time, platform, subprocess, hashlib, glob, numpy as np
from scipy.stats import kstest, chi2
import gen_core as g
import static_core as sc

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.normpath(os.path.join(ROOT, '..', 'runs'))
LOCK_PATH = os.path.normpath(os.path.join(ROOT, '..', 'on_kayit', 'analiz_kumesi_kilidi_ieee14.json'))
SA_LOCK_PATH = os.path.normpath(os.path.join(ROOT, '..', 'on_kayit', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json'))
MAIN_POINTS = os.path.join(RUNS, 'full_v1', 'points.json')
EXT_POINTS = os.path.join(RUNS, 'full_v1_ext_1342feda', 'points.json')
MAIN_SPLIT = os.path.join(RUNS, 'full_v1', 'split_assignment.json')
EXT_SPLIT = os.path.normpath(os.path.join(ROOT, '..', 'on_kayit', 'split_assignment_ext.json'))
EK_S_PATH = os.path.normpath(os.path.join(ROOT, '..', 'on_kayit', 'EK_S_STATIK_TEMIZ.md'))
EK_SB_PATH = os.path.normpath(os.path.join(ROOT, '..', 'on_kayit', 'EK_Sb_SIBER_TUREVLER.md'))
SCHEMA_130 = os.path.normpath(os.path.join(ROOT, '..', 'feature_schema_1.3.0.json'))
GEN_CORE_SHA = '2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829'
LOCK_SHA = 'e9f2826625a7233d9403f0666a7ec654088cc34947628d66b7227e2f57fc6cf7'
MAIN_SPLIT_SHA = 'd7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f'
EXT_SPLIT_SHA = 'a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5'
SEED = sc.SEED
N_GROUPS, N_POINTS, N_NOISE = 120, 3600, 4
FAMS = ['C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3']
SIGMA_SOURCE = ('Ek S §3 (A6): V %1, P %2, Q %3, Pf %2, Qf %3, Pg %2, Qg %3 pu; '
                'gen_core.SIG_OF ile aynı; sanal bölme 7 P=Q=0 σ=1e-4')
BUDGET_A, BUDGET_B = 3600.0, 8 * 3600.0
# G1 kanal kümesi (v1.3 §6.4 kural 2): bara 1 V, P, Q; Line_1/Line_2 Pf, Qf; G1 telemetrisi (slack Pg, Qg)
_l1, _l2 = g.LINE_IDX.index('Line_1'), g.LINE_IDX.index('Line_2')
G1_CHANNELS = [int(x) for x in (g.REF, g.NB + g.REF, 2 * g.NB + g.REF, 3 * g.NB + _l1, 3 * g.NB + _l2,
                                3 * g.NB + g.NL + _l1, 3 * g.NB + g.NL + _l2, g.M_WLS, g.M_WLS + 5)]

def argval(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

STAGE = argval('--stage', 'a'); assert STAGE in ('a', 'b'), '--stage a|b'
SMOKE = int(argval('--smoke', 0))                       # --smoke N: yalnız ilk N EĞİTİM grubu; runs/static_<a|b>_smoke_<sürüm8>/ (onay gerekmez, test grubu üretilmez)
V = g.code_version(['gen_core.py', 'static_core.py', 'static.py']); V8 = V[:8]
OUT = os.path.join(RUNS, ('static_a_' if STAGE == 'a' else 'static_b_') + ('smoke_' if SMOKE else '') + V8)
T13B_CHILD = '--t13b-child' in sys.argv

def P(n): return os.path.join(OUT, n)
def file_sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jdump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), indent=1, default=g._jdef)
def jload(n): return json.load(open(P(n), encoding='utf-8'))
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def runlog(event, **kw): g.jsonl_append(P('run_log.jsonl'), dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), stage=STAGE, event=event, **kw))
def stop(reason, **kw):
    runlog('stop', reason=reason, **kw); jdump(dict(stopped=reason, **kw), 'stop.json'); sys.exit(f'DURDU: {reason} {kw}')

# ---------------------------------------------------------------- girdi ve SHA denetimleri
def check_inputs():
    assert file_sha(os.path.join(ROOT, 'gen_core.py')) == GEN_CORE_SHA, 'gen_core.py değişmiş'
    assert file_sha(LOCK_PATH) == LOCK_SHA, 'kilit dosyası değişmiş'
    lock = json.load(open(LOCK_PATH, encoding='utf-8'))
    for rel, p in (('runs/full_v1/points.json', MAIN_POINTS), ('runs/full_v1_ext_1342feda/points.json', EXT_POINTS),
                   ('runs/full_v1/split_assignment.json', MAIN_SPLIT), ('on_kayit/split_assignment_ext.json', EXT_SPLIT)):
        assert lock['sha256'][rel] == file_sha(p), f'kilit SHA uyuşmuyor: {rel}'
    assert file_sha(MAIN_SPLIT) == MAIN_SPLIT_SHA and file_sha(EXT_SPLIT) == EXT_SPLIT_SHA
    assert file_sha(os.path.join(ROOT, 'gen_core.py')) == lock['sha256']['generator/gen_core.py']
    return lock, sc.load_schema_130()

def load_points():
    pm = json.load(open(MAIN_POINTS, encoding='utf-8'))['points']
    pe = json.load(open(EXT_POINTS, encoding='utf-8'))['points']
    assert len(pm) == 1800 and len(pe) == 1800, 'nokta sayısı 1800+1800 değil'
    gm = {int(G['group_id']): G for G in json.load(open(MAIN_SPLIT, encoding='utf-8'))}
    ge = {int(G['group_id']): G for G in json.load(open(EXT_SPLIT, encoding='utf-8'))}
    assert set(gm) == set(range(0, 60)) and set(ge) == set(range(60, 120))
    pts = []
    for run, pp in (('main', pm), ('ext', pe)):
        for p in pp:
            gid = int(p['group_id']); G = gm.get(gid) or ge.get(gid)
            assert G is not None and p['split'] == G['split'], f'bölme uyuşmuyor {p["op_id"]}'
            gid2, did, pi = sc.split_op(p['op_id'])
            assert gid2 == gid and did == int(p['dispatch_id']) and pi == sc.pidx_of(p['op_id']), f'pidx {p["op_id"]}'
            pts.append(p)
    assert len(pts) == N_POINTS and len({p['op_id'] for p in pts}) == N_POINTS
    gp = {}
    for p in pts: gp.setdefault(int(p['group_id']), []).append(p)
    for gid, ps in gp.items():
        assert len(ps) == 30, f'grup {gid} nokta sayısı {len(ps)}'
        assert sorted((int(p['dispatch_id']), sc.pidx_of(p['op_id'])) for p in ps) == \
               [(d, j) for d in range(5) for j in range(6)], f'grup {gid} pidx/düzen'
    groups = sorted(gm.values(), key=lambda x: int(x['group_id'])) + sorted(ge.values(), key=lambda x: int(x['group_id']))
    splits = {int(G['group_id']): G['split'] for G in groups}
    assert len(splits) == N_GROUPS and len(set(splits.values())) == 4
    byop = {p['op_id']: p for p in pts}
    return pts, byop, groups, splits

def group_points(pts):
    gp = {}
    for p in pts: gp.setdefault(int(p['group_id']), []).append(p)
    for gid in gp: gp[gid].sort(key=lambda p: (int(p['dispatch_id']), sc.pidx_of(p['op_id'])))
    return gp

def write_constants(pts, groups):
    C = dict(NB=sc.NB, NL=sc.NL, REF=sc.REF, B7=int(g.B7), M_WLS=sc.M, N_ST=sc.NST, ZI=sc.ZI, SIG=sc.SIG,
             KIND=sc.KIND, ATTACKABLE=g.ATTACKABLE, RTU=g.RTU, PV_BUS=g.PV_BUS, PQ_BUS=g.PQ_BUS, P0=g.P0, Q0=g.Q0,
             PV_LO=g.PV_LO, PV_HI=g.PV_HI, QMIN=g.QMIN, QMAX=g.QMAX, F=g.F, T=g.T, GHK=g.GHK, BHK=g.BHK, BH=g.BH,
             TAP=g.TAP, PHI=g.PHI, SH_BUS=g.SH_BUS, SH_G=g.SH_G, SH_B=g.SH_B, LINE_IDX=g.LINE_IDX,
             VLO=sc.VLO, VHI=sc.VHI, Q_MARGIN=sc.Q_MARGIN, P_UP=[[k, v] for k, v in sc.P_UP.items()],
             Q_RAT=[[k, v] for k, v in sc.Q_RAT.items()], GEN_BUS=sc.GEN_BUS,
             GEN_TEL=[[k, v] for k, v in sc.GEN_TEL.items()], PURE=sc.PURE, MIXED=sc.MIXED,
             PQ_INDEX=[[k, v] for k, v in sc.PQ_INDEX.items()], PV_INDEX=[[k, v] for k, v in sc.PV_INDEX.items()],
             SENSOR=sc.SENSOR, KAPPA_ID=sc.KAPPA_ID, G1_CHANNELS=G1_CHANNELS, n_points=len(pts), n_groups=len(groups),
             group_splits={str(int(G['group_id'])): G['split'] for G in groups},
             group_band={str(int(G['group_id'])): int(G['band']) for G in groups},
             flat_start=sc.flat_start(), thr=dict(obs_ratio=1e-8, omega=1e-10, rn=3.0, chi2_q=0.99, zi_leak=1e-4,
                                                  band=(0.9, 1.1), k2=1e-8, rel=1e-9, q_margin=sc.Q_MARGIN))
    json.dump(C, open(P('constants.json'), 'w', encoding='utf-8'), indent=1, default=g._jdef)

# ---------------------------------------------------------------- genel yardımcılar
def write_index(groups, stage):
    lines = []
    for G in sorted(groups, key=lambda x: int(x['group_id'])):
        gid = int(G['group_id']); fn = f'records_g{gid}.npz'
        if not os.path.exists(P(fn)): continue
        recs = sc.load_records(P(fn))
        lines.append(dict(stage=stage, group_id=gid, split=G['split'], file=fn, n=len(recs),
                          sha256=file_sha(P(fn)), n_feasible=int(sum(int(r.get('feasible', 1)) for r in recs)),
                          n_ok=int(sum(r['se_code'] == 'ok' for r in recs))))
    with open(P('records_index.jsonl'), 'w', encoding='utf-8') as fo:
        for x in lines: fo.write(json.dumps(x, default=g._jdef) + '\n')
    return lines

def pip_freeze():
    try:
        fr = subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout
        open(P('env_pip_freeze.txt'), 'w', encoding='utf-8').write(fr)
    except Exception as e: log('pip freeze alınamadı', e)

def init_out(man):
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(P('manifest.json')):
        old = jload('manifest.json')
        if old.get('generator_version') != V: sys.exit('çıktı klasörü başka bir kod sürümüne ait; durduruldu')
        runlog('resume', note='kaldığı yerden sürdürme'); return old, True
    if os.listdir(OUT): sys.exit(f'çıktı klasörü dolu: {OUT}')
    jdump(man, 'manifest.json'); runlog('start', generator_version=V)
    pip_freeze()
    return man, False

def smoke_groups(groups):
    return [G for G in groups if G['split'] == 'train'][:SMOKE] if SMOKE else groups

def t7_all(cols, schema, stored_fields, recs):
    """T7: pozitif + 3 negatif (alpha sütunu; izin listesine yasak ad - şemanın geçici kopyası; tamlık ihlali) + NaN'a duyarlı içerik sınaması."""
    pos = sc.t7_check_130(cols, schema, stored_fields)
    neg1 = sc.t7_check_130(cols + ['alpha'], schema, stored_fields)
    neg2 = sc.t7_check_130(cols, dict(schema, allow=schema['allow'] + ['dos']), stored_fields)
    neg3 = sc.t7_check_130(cols, schema, tuple(stored_fields) + ('bilinmeyen_alan',))
    cont = sc.content_check_nan(recs)
    return dict(pass_=bool(pos['pass_'] and not neg1['pass_'] and not neg2['pass_'] and not neg3['pass_'] and cont['pass_']),
                positive=pos, negative_column=neg1, negative_schema=neg2, negative_completeness=neg3, content=cont, columns=cols)

def t8_report(groups_all, splits, recs):
    """T8: hiçbir group_id birden fazla bölmede yok; kayıtların bölmesi points.json/bölme dosyalarındaki ile aynı."""
    by = {}
    for r in recs: by.setdefault(int(r['group_id']), set()).add(r['split'])
    bad = [gid for gid, v in by.items() if len(v) != 1 or next(iter(v)) != splits[gid]]
    gsplit = cat_counts([G['split'] for G in groups_all])
    ok = not bad and gsplit == dict(train=72, val=18, cal=12, test=18) and len(splits) == 120
    return dict(pass_=bool(ok), bad_groups=bad[:10], n_groups_per_split=gsplit, n_groups_in_records=len(by))

def q(a, ps=(0, 1, 5, 25, 50, 75, 95, 99, 100)):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    return {} if a.size == 0 else {f'p{p}': float(np.percentile(a, p)) for p in ps}

def cat_counts(vals):
    out = {}
    for v in vals: out[str(v)] = out.get(str(v), 0) + 1
    return out

def point_u(p): return np.array(p['u'], float)

def t2_all(pts):
    """T2: gürültüsüz h_true ile düz başlangıçlı WLS x*'ı bulur (bütün noktalar)."""
    rows = []
    for p in pts:
        u = point_u(p); xt = g.pack(np.array(p['th'], float), np.array(p['V'], float))
        s = g.wls(np.array(p['h_true'], float)[:sc.M], u)
        err = float(np.max(np.abs(s['x_hat'] - xt))) if s['se_code'] == 'ok' else float('inf')
        rows.append(dict(op_id=p['op_id'], split=p['split'], se_code=s['se_code'], err=err))
    return rows

def t2_report(rows):
    nt = [r for r in rows if r['split'] != 'test']; te = [r for r in rows if r['split'] == 'test']
    return dict(pass_=all(r['err'] < 1e-6 for r in rows), max_err=float(max((r['err'] for r in nt), default=float('nan'))),
                n=len(rows), by_split={s: dict(n=sum(r['split'] == s for r in rows), fail=sum(r['split'] == s and r['err'] >= 1e-6 for r in rows))
                                       for s in ('train', 'val', 'cal', 'test')},
                test=dict(n=len(te), pass_=bool(all(r['err'] < 1e-6 for r in te))),
                nontest=dict(n=len(nt), pass_=bool(all(r['err'] < 1e-6 for r in nt)), max_err=float(max((r['err'] for r in nt), default=float('nan')))))

def t16(recs, byop, rng_key, n=200):
    r16 = sc.rng_of(rng_key); pool = sorted([r for r in recs if r['split'] != 'test'], key=lambda r: r['record_id'])
    if not pool: return dict(pass_=False, n=0, note='test dışı kayıt yok')
    sel = [pool[int(i)] for i in r16.choice(len(pool), min(n, len(pool)), replace=False)]
    return t16_run(sel, byop, r16)

def t16_run(sel, byop, r16):
    """Seçilen kayıtlarda 2 bozulmuş başlangıç (V ~ U[0,95; 1,05], θ ~ U[-0,1; 0,1]); yakınsayanlarda max|Δx̂| < 1e-4."""
    diffs = []; skipped = 0; nonconv = 0
    for r in sel:
        if not np.isfinite(np.asarray(r['x_hat'], float)).any(): skipped += 1; continue
        u = point_u(byop[r['op_id']]); mask = np.asarray(r['mask_avail'], bool)
        for _ in range(2):
            x0 = np.r_[r16.uniform(-0.1, 0.1, sc.NB - 1), r16.uniform(0.95, 1.05, sc.NB)]
            s = sc.wls_masked(np.array(r['z'], float), u, mask, x0=x0)
            if s['se_code'] == 'ok': diffs.append(float(np.max(np.abs(s['x_hat'] - np.asarray(r['x_hat'], float)))))
            else: nonconv += 1
    return dict(pass_=bool(diffs and max(diffs) < 1e-4), max_diff=float(max(diffs)) if diffs else None,
                n=len(diffs), selected=len(sel), skipped=skipped, nonconv_from_perturbed=nonconv)

# ---------------------------------------------------------------- T13b alt süreç
def t13b_anchors():
    ops = []
    for run in ('full_v1', 'full_v1_ext_1342feda'):
        p = os.path.join(RUNS, run, 't13_repro.jsonl')
        for line in open(p, encoding='utf-8'):
            r = json.loads(line)
            if r.get('part') == 'static':
                ops += [x['op'] for x in r['points']]
    assert len(ops) == 10 and len(set(ops)) == 10, 'T13a çapaları 10 değil'
    return ops

def t13b_child(args):
    stage = argval('--stage', 'a'); out = argval('--t13b-out'); anchors = argval('--anchors', '').split(',')
    assert stage in ('a', 'b') and out and anchors
    check_inputs(); pts, byop, groups, splits = load_points(); gp = group_points(pts)
    sel = []
    for op in anchors:
        p = byop[op]; recs = [sc.clean_record(p, k) for k in range(N_NOISE)]; sel += recs
    if stage == 'b':
        mags = sc.magnitude_pool(pts); ctx = sc.DerivCtx(mags); outrecs = []
        clean_by = {(r['op_id'], r['noise_id']): r for r in sel}
        for op in anchors:
            p = byop[op]
            for k in range(N_NOISE):
                c = clean_by[(op, k)]
                for fam in FAMS: outrecs.append(sc.build_derivative(c, p, fam, ctx)[0])
        sel = outrecs
    sc.save_records(out, sel, sc.A_FIELDS if stage == 'a' else sc.B_FIELDS)
    print(json.dumps(dict(stage=stage, n=len(sel), out=out)))

def run_t13b(stage, ops=None):
    """T13b: 10 çapanın temiz (S-a) ya da bütün türev (S-b) kayıtları ayrı süreçte yeniden üretilir; bit düzeyinde karşılaştırılır.
    t13b_repro.jsonl ham dosyası: kayıt başına depolanan ve yeniden üretilen satır SHA-256'ları (npz_row_hash); yeniden üretilen kayıtlar
    t13b_repro_records.npz'de kalır. Denetçi iki özeti de dosyalardan bağımsız yeniden hesaplar."""
    ops = ops or t13b_anchors(); tmp = P('t13b_repro_records.npz'); fields = sc.A_FIELDS if stage == 'a' else sc.B_FIELDS
    cmd = [sys.executable, os.path.abspath(__file__), '--t13b-child', '--stage', stage, '--t13b-out', tmp, '--anchors', ','.join(ops)]
    log('T13b alt süreç', stage, len(ops), 'çapa')
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0: stop('t13b_child', stderr=r.stderr[-2000:], stdout=r.stdout[-2000:])
    dc = np.load(tmp, allow_pickle=False); cc = {k: dc[k] for k in dc.files}; crow = {str(v): i for i, v in enumerate(cc['record_id'])}
    lines = []; ok = True
    for op in ops:
        gid = int(op.split('_')[0][1:]); fn = P(f'records_g{gid}.npz')
        if not os.path.exists(fn):
            ok = False; lines.append(dict(stage=stage, anchor=op, record_id=None, same=False, why='group_file_missing')); continue
        ds = np.load(fn, allow_pickle=False); sc_ = {k: ds[k] for k in ds.files}
        rows = [i for i in range(len(sc_['record_id'])) if str(sc_['op_id'][i]) == op]
        if len(rows) != (N_NOISE if stage == 'a' else N_NOISE * len(FAMS)): ok = False
        for i in rows:
            rid = str(sc_['record_id'][i]); ci = crow.get(rid)
            hs = sc.npz_row_hash(sc_, i, fields); hr = sc.npz_row_hash(cc, ci, fields) if ci is not None else None
            same = bool(hr is not None and hs == hr and sc.record_diff(sc.load_records_row(sc_, i), sc.load_records_row(cc, ci), fields) == [])
            ok &= same; lines.append(dict(stage=stage, anchor=op, record_id=rid, stored_sha256=hs, repro_sha256=hr, same=same))
    with open(P('t13b_repro.jsonl'), 'w', encoding='utf-8') as fo:
        for x in lines: fo.write(json.dumps(x, default=g._jdef) + '\n')
        fo.write(json.dumps(dict(stage=stage, summary=True, pass_=bool(ok), n_anchors=len(ops), n_records=len(lines))) + '\n')
    return dict(pass_=bool(ok), n_anchors=len(ops), n_records=len(lines), n_diff=sum(not x['same'] for x in lines))

# ---------------------------------------------------------------- S-a
def run_a():
    lock, schema = check_inputs()
    pts, byop, groups, splits = load_points(); gp = group_points(pts)
    man = dict(stage='a', generator_version=V, gen_core_sha=GEN_CORE_SHA, static_core_sha=file_sha(os.path.join(ROOT, 'static_core.py')),
               static_sha=file_sha(os.path.join(ROOT, 'static.py')), case_sha=g.CASE_SHA, seed=SEED,
               split_sha_main=MAIN_SPLIT_SHA, split_sha_ext=EXT_SPLIT_SHA, feature_schema_sha=schema['sha'],
               lock_sha=LOCK_SHA, points_sha_main=file_sha(MAIN_POINTS), points_sha_ext=file_sha(EXT_POINTS),
               sigma_source=SIGMA_SOURCE, q_limit_source=g.Q_LIMIT_SOURCE,
               ek_s_sha=file_sha(EK_S_PATH), ek_sb_sha=file_sha(EK_SB_PATH), n_points=N_POINTS, n_groups=N_GROUPS,
               noise_per_point=N_NOISE, files={}, n_records=0, budget_s=BUDGET_A, smoke=SMOKE, python=platform.python_version(),
               andes=g.andes.__version__, numpy=np.__version__, platform=platform.platform())
    man, resumed = init_out(man)
    if not resumed: write_constants(pts, groups)
    T0 = time.time()
    groups_all = groups; groups = smoke_groups(groups_all)        # --smoke N: yalnız ilk N eğitim grubu
    pts_run = [p for G in groups for p in gp[int(G['group_id'])]]
    # T2 önce: ilk 50 test dışı nokta başarısızsa dur
    t2rows = t2_all(pts_run); t2 = t2_report(t2rows)
    nt_ops = [p['op_id'] for G in groups if G['split'] != 'test' for p in gp[int(G['group_id'])]]
    t2by = {r['op_id']: r for r in t2rows}
    nt_order = [t2by[op] for op in nt_ops]
    if any(r['err'] >= 1e-6 for r in nt_order[:50]): stop('t2_first50', max_err=max(r['err'] for r in nt_order[:50]))
    log('T2', t2['pass_'], 'max', t2['max_err'])
    nonconv = []; checked2000 = False; stop_reason = None
    for G in groups:
        gid = int(G['group_id']); fn = f'records_g{gid}.npz'
        if not os.path.exists(P(fn)):
            recs = [sc.clean_record(p, k) for p in gp[gid] for k in range(N_NOISE)]
            sha = sc.save_records(P(fn), recs, sc.A_FIELDS); man['files'][fn] = dict(n=len(recs), sha256=sha)
            man['n_records'] = int(man.get('n_records', 0)) + len(recs); jdump(man, 'manifest.json')
            log('grup', gid, G['split'], len(recs), 'kayıt')
        else:
            recs = sc.load_records(P(fn)); assert len(recs) == 30 * N_NOISE, f'{fn} kayıt sayısı'
            man['files'][fn] = dict(n=len(recs), sha256=file_sha(P(fn))); jdump(man, 'manifest.json')
        if G['split'] != 'test':
            for r in recs:
                if len(nonconv) < 2000: nonconv.append(r['se_code'] != 'ok')
            if not checked2000 and len(nonconv) >= 2000:
                checked2000 = True
                rate = float(np.mean(nonconv[:2000]))
                if rate > 0.005: stop_reason = ('nonconv_first2000', rate)
        if time.time() - T0 > BUDGET_A: stop_reason = ('budget', time.time() - T0)
        if stop_reason: break
    if stop_reason:
        runlog('interrupt', reason=stop_reason[0]); log('DURDU', stop_reason)
    # tüm kayıtlar
    allr = []
    for G in groups:
        fn = f"records_g{int(G['group_id'])}.npz"
        if os.path.exists(P(fn)): allr += sc.load_records(P(fn))
    idx = write_index(groups, 'a')
    # dışa aktarım ve T7
    cols = sc.export_rows([r for r in allr if r['se_code'] == 'ok'], P('features_primary.npz'))      # se_code ≠ ok sonraki modüllere geçmez
    T7 = t7_all(cols, schema, sc.A_FIELDS, allr)
    T8 = t8_report(groups_all, splits, allr)
    T0a = sc.s_t0_check(allr, byop, 50)
    T16a = t16(allr, byop, 306, 200)
    T13 = run_t13b('a', None if not SMOKE else [f"g{int(G['group_id'])}_d0" for G in groups[:2]])
    # T3 ve bölme istatistikleri (test dışı)
    by = {}
    for s in ('train', 'val', 'cal', 'test'):
        rs = [r for r in allr if r['split'] == s]
        if s == 'test':
            by[s] = dict(n=len(rs), se_code=cat_counts([r['se_code'] for r in rs]))
            continue
        ok = [r for r in rs if r['se_code'] == 'ok']
        Js = np.array([r['J'] for r in ok], float)
        ks = kstest(Js, chi2(sc.M - sc.NST).cdf) if len(Js) > 1 else None
        err = [float(np.max(np.abs(np.array(r['x_hat']) - np.array(r['x_true'])))) for r in ok]
        vir = [float(x) for r in ok for x in (np.array(r['r'])[sc.ZI])]
        by[s] = dict(n=len(rs), conv_rate=float(np.mean([r['se_code'] == 'ok' for r in rs])) if rs else None,
                     se_code=cat_counts([r['se_code'] for r in rs]), iters=cat_counts([r['iters'] for r in rs]),
                     J_mean=float(np.mean(Js)) if len(Js) else None, J_ks_p=float(ks.pvalue) if ks is not None else None,
                     x_err=q(err), virt_res=q(vir))
        if s == 'train':
            p1 = []
            for r in ok:
                p1.append(float(g.hx(np.array(r['x_hat'], float), point_u(byop[r['op_id']]))[sc.NB] - np.array(r['h_true'])[sc.NB]))
            by[s]['P1_err'] = q(p1)
    Jall = np.array([r['J'] for r in allr if r['split'] != 'test' and r['se_code'] == 'ok'], float)
    ksall = kstest(Jall, chi2(sc.M - sc.NST).cdf) if len(Jall) > 1 else None
    T3 = dict(pass_=bool(ksall is not None and ksall.pvalue > 0.01), p=float(ksall.pvalue) if ksall is not None else None,
              n=int(len(Jall)), mean_J=float(np.mean(Jall)) if len(Jall) else None,
              by_split={s: by[s].get('J_ks_p') for s in ('train', 'val', 'cal')})
    tests = dict(T2=t2, T3=T3, T7=T7, T8=T8, T13b_a=T13, T16=T16a, S_T0=T0a)
    crit = dict(tests=all(v['pass_'] for v in tests.values()) and not SMOKE, no_stop=stop_reason is None,
                nonconv_first2000=float(np.mean(nonconv[:2000])) if len(nonconv) >= 2000 else None)
    rep = dict(manifest=man, tests=tests, criteria=crit, success=bool(crit['tests'] and crit['no_stop']),
               stop=stop_reason, by_split=by, sensor_count=dict(wls=80, telemetry=10, total=90, virtual=2),
               n_records=len(allr), n_points=len(pts_run), wall_s=round(time.time() - T0, 1), resumed=resumed, smoke=SMOKE,
               records_index=idx)
    jdump(rep, 'report.json'); runlog('done', success=rep['success'], n_records=len(allr))
    log('ÖZET S-a', rep['success'], {k: v['pass_'] for k, v in tests.items()}, 'kayıt', len(allr))
    return rep

# ---------------------------------------------------------------- S-b
def locate_sa():
    """S-a klasörü: yalnız okunur. Gerçek koşuda: success=true, audit PASS, aynı kod sürümü, kilit eki Sa (SHA'lar yeniden hesaplanır)."""
    d = argval('--sa-dir')
    if d is None:
        pat = 'static_a_smoke_*' if SMOKE else 'static_a_[0-9a-f]*'
        cands = [x for x in glob.glob(os.path.join(RUNS, pat)) if os.path.exists(os.path.join(x, 'manifest.json'))]
        if len(cands) != 1: sys.exit(f'S-a klasörü belirsiz ({len(cands)}); --sa-dir verin')
        d = cands[0]
    d = os.path.abspath(d)
    man = json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8'))
    if man.get('generator_version') != V: sys.exit('S-a farklı kod sürümüyle üretilmiş')
    rep_p = os.path.join(d, 'report.json'); aud_p = os.path.join(d, 'audit.json'); annex = None
    if not SMOKE:
        if not (os.path.exists(rep_p) and json.load(open(rep_p, encoding='utf-8')).get('success') is True):
            sys.exit('S-a report.json success=true değil')
        if not (os.path.exists(aud_p) and json.load(open(aud_p, encoding='utf-8')).get('pass_') is True):
            sys.exit('S-a audit.json PASS değil')
        if not os.path.exists(SA_LOCK_PATH): sys.exit('S-a kilit eki yok: on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json')
        annex = json.load(open(SA_LOCK_PATH, encoding='utf-8'))
        if annex.get('parent_lock_sha') != LOCK_SHA: sys.exit('S-a kilit eki parent_lock_sha uyuşmuyor')
        # kilit eki Sa biçimi (gate notu B1): 'static_a_files' = {dosya adı: SHA-256}; manifest, report, audit ve 120 kayıt dosyası
        # zorunludur; her biri S-a klasöründe yeniden hesaplanır. Eksik ya da uyuşmayan tek dosya bile durdurur.
        files = annex.get('static_a_files')
        if not isinstance(files, dict): sys.exit("S-a kilit ekinde 'static_a_files' yok")
        need = ['manifest.json', 'report.json', 'audit.json'] + sorted(os.path.basename(f) for f in glob.glob(os.path.join(d, 'records_g*.npz')))
        n_rec = sum(1 for k in need if k.startswith('records_g'))
        if n_rec != 120: sys.exit(f'S-a klasöründe 120 kayıt dosyası beklenirken {n_rec} var')
        missing = [k for k in need if k not in files]
        if missing: sys.exit(f'S-a kilit ekinde eksik dosya: {missing[:5]}')
        mism = [k for k in need if file_sha(os.path.join(d, k)) != files[k]]
        if mism: sys.exit(f'S-a kilit eki SHA uyuşmuyor: {mism[:5]}')
    return d, man, annex, rep_p, aud_p

def b_scan(groups, sa_dir, byop):
    """Üretilmiş S-b kayıtlarını bir kez tarar: yapısal ihlal sayıları (bütün bölmeler; yalnız geçti/kaldı), istatistikler yalnız test dışı."""
    st = dict(n_all=0, split_n={s: 0 for s in ('train', 'val', 'cal', 'test')}, tried={}, feasible={}, tries_sum={}, accepted={},
              feasible_reason={}, stealth={}, nan_mask_bad=0, unobs_est_bad=0, virt_nan=0, zc_bad=0, xbad=0, resid_nan_bad=0,
              supp_bad=0, zi_a_bad=0, band_bad=0, leak_bad=0, tel_bad=0, c3_bad=0, t8_bad=0, norms=[], tel_norms=[], g1_touch=0, g1_n=0,
              d1_30=[0, 0], d2_2=[0, 0], dof={}, ncrit={}, unobs={}, dos_stealth={})
    for G in groups:
        gid = int(G['group_id']); fn = P(f'records_g{gid}.npz')
        if not os.path.exists(fn): continue
        recs = sc.load_records(fn); pmap = {c['record_id']: c for c in sc.load_records(os.path.join(sa_dir, f'records_g{gid}.npz'))}
        for r in recs:
            st['n_all'] += 1; st['split_n'][r['split']] += 1
            pc = pmap.get(r['parent_record_id'])
            if pc is None or pc['group_id'] != r['group_id'] or pc['split'] != r['split'] or r['op_id'] != pc['op_id']: st['t8_bad'] += 1
            mask = np.asarray(r['mask_avail'], bool); z = np.asarray(r['z'], float); zc = np.asarray(r['z_clean'], float)
            a = np.asarray(r['a'], float); f = r['attack_family']
            if not np.array_equal(mask, ~np.isnan(z)): st['nan_mask_bad'] += 1
            if np.any(np.isnan(z[sc.ZI])) or not mask[sc.ZI].all(): st['virt_nan'] += 1
            if r['se_code'] == 'unobservable' and np.isfinite(np.asarray(r['x_hat'], float)).any(): st['unobs_est_bad'] += 1
            if r['se_code'] == 'ok':
                rr = np.asarray(r['r'], float)[:sc.M]; rn = np.asarray(r['r_N'], float)[:sc.M]
                if not (np.array_equal(np.isnan(rr), ~mask[:sc.M]) and np.array_equal(np.isnan(rn), ~mask[:sc.M])): st['resid_nan_bad'] += 1
            if not (np.array_equal(z[mask], zc[mask] + a[mask]) and np.all(np.isnan(z[~mask]))): st['zc_bad'] += 1
            if np.array_equal(np.asarray(r['x_hat'], float), np.asarray(r['x_true'], float)): st['xbad'] += 1
            if np.any(a[sc.ZI] != 0): st['zi_a_bad'] += 1
            if r['feasible'] == 1 and r['c_A'] == 1:
                supp = np.where(a != 0)[0]
                am = sc.access_mask(f, json.loads(r['access_rtus']) if f == 'C2-R' else None)
                if supp.size == 0 or not np.all(am[supp]): st['supp_bad'] += 1
                if f != 'C1':
                    nrm = float(np.linalg.norm(a[:sc.M] / sc.SIG[:sc.M])); tm = float(r['target_magnitude'])
                    if not (0.9 * tm <= nrm <= 1.1 * tm): st['band_bad'] += 1
                    if not (float(r['zi_leak']) <= 1e-4): st['leak_bad'] += 1
                    at = a.copy(); at[sc.M:] = 0.0; ex, _ = sc.apply_telemetry_T1(at, zc)
                    if not np.array_equal(ex[sc.M:], a[sc.M:]): st['tel_bad'] += 1
                if f == 'C3':
                    okc, first = sc.c3_check(np.asarray(pc['x_hat'], float), np.asarray(r['c'], float), point_u(byop[r['op_id']]), zc, a=a)   # taban: ebeveynin S-a x̂'sı
                    if not okc: st['c3_bad'] += 1
            if r['split'] == 'test': continue
            # ---- buradan sonrası yalnız test dışı
            tried = r['feasible_reason'] != 'parent_se_not_ok'
            if tried:
                st['tried'][f] = st['tried'].get(f, 0) + 1; st['tries_sum'][f] = st['tries_sum'].get(f, 0) + int(r['n_tries'])
                if r['feasible'] == 1: st['accepted'][f] = st['accepted'].get(f, 0) + 1
            if r['feasible'] == 1: st['feasible'][f] = st['feasible'].get(f, 0) + 1
            else: st['feasible_reason'][r['feasible_reason']] = st['feasible_reason'].get(r['feasible_reason'], 0) + 1
            if r['feasible'] != 1: continue
            if r['c_A'] == 1:
                s_ = st['stealth'].setdefault(f, [0, 0]); s_[0] += 1; s_[1] += int(r['stealth_pass'] == 1)
                if f != 'C1':
                    st['norms'].append(float(np.linalg.norm(a[:sc.M] / sc.SIG[:sc.M])))
                    st['tel_norms'].append(float(np.linalg.norm(a[sc.M:] / sc.SIG[sc.M:])))     # telemetri bileşeni ayrıca raporlanır (Ek S-b §3.1)
                st['g1_n'] += 1; st['g1_touch'] += int(np.any(a[G1_CHANNELS] != 0))
            if r['dos'] == 1:
                key = f"{f}:{r['dos_rate']:.2f}" if f == 'D1' else (f"D2:k{len(json.loads(r['rtu_lost']))}" if f == 'D2' else 'D3')
                u_ = st['unobs'].setdefault(key, [0, 0]); u_[0] += 1; u_[1] += int(r['se_code'] == 'unobservable')
                st['dof'].setdefault(f, {}); st['dof'][f][str(r['dof'])] = st['dof'][f].get(str(r['dof']), 0) + 1
                st['ncrit'].setdefault(f, {}); st['ncrit'][f][str(r['n_critical'])] = st['ncrit'][f].get(str(r['n_critical']), 0) + 1
    return st

def run_b():
    lock, schema = check_inputs()
    sa_dir, sa_man, annex, sa_rep, sa_aud = locate_sa()
    pts, byop, groups_all, splits = load_points(); gp = group_points(pts)
    mags = sc.magnitude_pool(pts); ctx = sc.DerivCtx(mags)                # yalnız split != 'test' (magnitude_pool içinde)
    log('büyüklük havuzu', len(mags), 'medyan', float(np.median(mags)))
    man = dict(stage='b', generator_version=V, gen_core_sha=GEN_CORE_SHA, static_core_sha=file_sha(os.path.join(ROOT, 'static_core.py')),
               static_sha=file_sha(os.path.join(ROOT, 'static.py')), case_sha=g.CASE_SHA, seed=SEED,
               split_sha_main=MAIN_SPLIT_SHA, split_sha_ext=EXT_SPLIT_SHA, feature_schema_sha=schema['sha'],
               lock_sha=LOCK_SHA, points_sha_main=file_sha(MAIN_POINTS), points_sha_ext=file_sha(EXT_POINTS),
               sigma_source=SIGMA_SOURCE, q_limit_source=g.Q_LIMIT_SOURCE, ek_s_sha=file_sha(EK_S_PATH),
               ek_sb_sha=file_sha(EK_SB_PATH), n_points=N_POINTS, n_groups=N_GROUPS, families=FAMS,
               max_records=N_POINTS * N_NOISE * len(FAMS), magnitude_pool_n=int(len(mags)), files={}, n_records=0,
               budget_s=BUDGET_B, smoke=SMOKE, static_a_dir=sa_dir, static_a_manifest_sha=file_sha(os.path.join(sa_dir, 'manifest.json')),
               static_a_generator_version=sa_man['generator_version'],
               static_a_report_sha=file_sha(sa_rep) if os.path.exists(sa_rep) else None,
               static_a_audit_sha=file_sha(sa_aud) if os.path.exists(sa_aud) else None,
               static_a_lock_annex_sha=file_sha(SA_LOCK_PATH) if os.path.exists(SA_LOCK_PATH) else None,
               python=platform.python_version(), andes=g.andes.__version__, numpy=np.__version__, platform=platform.platform())
    man, resumed = init_out(man)
    if not resumed: write_constants(pts, groups_all)
    groups = smoke_groups(groups_all)
    T0 = time.time(); stop_reason = None
    c3_first = []; c3_checked = False; unobs = dict(d1_30=[0, 0], d2_2=[0, 0])
    for G in groups:
        gid = int(G['group_id']); fn = f'records_g{gid}.npz'; spa = os.path.join(sa_dir, fn)
        if not os.path.exists(spa): stop('sa_missing', file=fn)
        assert file_sha(spa) == sa_man['files'][fn]['sha256'], f'S-a SHA uyuşmuyor {fn}'
        if not os.path.exists(P(fn)):
            clean = sc.load_records(spa); assert len(clean) == 30 * N_NOISE
            recs = []; logl = []
            for c in clean:
                p = byop[c['op_id']]
                for fam in FAMS:
                    r, lg = sc.build_derivative(c, p, fam, ctx); recs.append(r); logl.append(lg)
            sha = sc.save_records(P(fn), recs, sc.B_FIELDS)
            man['files'][fn] = dict(n=len(recs), sha256=sha); man['n_records'] = int(man.get('n_records', 0)) + len(recs)
            with open(P(f'attack_log_g{gid}.jsonl'), 'w', encoding='utf-8') as fo:
                for x in logl: fo.write(json.dumps(x, default=g._jdef) + '\n')
            jdump(man, 'manifest.json'); log('grup', gid, G['split'], len(recs), 'türev', round(time.time() - T0, 1), 's')
        else:
            recs = sc.load_records(P(fn)); assert len(recs) == 30 * N_NOISE * len(FAMS), f'{fn} kayıt sayısı'
            man['files'][fn] = dict(n=len(recs), sha256=file_sha(P(fn))); jdump(man, 'manifest.json')
            if not os.path.exists(P(f'attack_log_g{gid}.jsonl')):
                with open(P(f'attack_log_g{gid}.jsonl'), 'w', encoding='utf-8') as fo:
                    for r in recs:
                        fo.write(json.dumps(dict(record_id=r['record_id'], family=r['attack_family'], feasible=int(r['feasible']),
                                                 reason=r['feasible_reason'], n_tries=int(r['n_tries']), tries=[]), default=g._jdef) + '\n')
        if G['split'] != 'test':                                           # durdurma istatistikleri yalnız test dışı
            for r in recs:
                if r['attack_family'] == 'C3' and r['feasible_reason'] != 'parent_se_not_ok' and len(c3_first) < 500: c3_first.append(int(r['feasible']))
                if r['attack_family'] == 'D1' and abs(float(r['dos_rate']) - 0.30) < 1e-12:
                    unobs['d1_30'][0] += 1; unobs['d1_30'][1] += int(r['se_code'] == 'unobservable')
                if r['attack_family'] == 'D2' and len(json.loads(r['rtu_lost'])) == 2:
                    unobs['d2_2'][0] += 1; unobs['d2_2'][1] += int(r['se_code'] == 'unobservable')
            if not c3_checked and len(c3_first) >= 500:
                c3_checked = True
                if np.mean(c3_first) < 0.5: stop_reason = ('c3_accept_first500', float(np.mean(c3_first)))
            if unobs['d1_30'][0] >= 100 and unobs['d1_30'][1] / unobs['d1_30'][0] > 0.10: stop_reason = ('d1_unobs', unobs['d1_30'])
            if unobs['d2_2'][0] >= 100 and unobs['d2_2'][1] / unobs['d2_2'][0] > 0.05: stop_reason = ('d2_unobs', unobs['d2_2'])
        if time.time() - T0 > BUDGET_B: stop_reason = ('budget', time.time() - T0)
        if stop_reason: break
    if stop_reason: runlog('interrupt', reason=stop_reason[0]); log('DURDU', stop_reason)
    idx = write_index(groups, 'b')
    with open(P('attack_log.jsonl'), 'w', encoding='utf-8') as fo:
        for G in groups:
            f = P(f"attack_log_g{int(G['group_id'])}.jsonl")
            if os.path.exists(f): fo.write(open(f, encoding='utf-8').read())
    st = b_scan(groups, sa_dir, byop)
    # ---- özellik dışa aktarımı (yalnız feasible = 1 ve se_code = ok; test kayıtları da yazılır, kullanılmaz)
    exp = {k: [] for k in g.EXPORT_FEATURES}
    for G in groups:
        fn = P(f"records_g{int(G['group_id'])}.npz")
        if not os.path.exists(fn): continue
        for r in sc.load_records(fn):
            if r['feasible'] == 1 and r['se_code'] == 'ok':
                for k in ('topology_id', 'kappa_id', 'z', 'sigma', 'mask_avail', 'x_hat', 'r', 'r_N', 'J', 'se_code'): exp[k].append(r[k])
                exp['channel_meta'].append(g.KIND); exp['iters'].append(int(r['iters']))
    out = dict(topology_id=np.array(exp['topology_id']), kappa_id=np.array(exp['kappa_id']), z=np.array(exp['z'], float),
               sigma=np.array(exp['sigma'], float), mask_avail=np.array(exp['mask_avail'], bool),
               channel_meta=np.array(exp['channel_meta'], dtype=str), x_hat=np.array(exp['x_hat'], float),
               r=np.array(exp['r'], float), r_N=np.array(exp['r_N'], float), J=np.array(exp['J'], float),
               iters=np.array(exp['iters'], np.int64), se_code=np.array(exp['se_code'], dtype=str))
    np.savez_compressed(P('features_primary.npz'), **out)
    cols = list(np.load(P('features_primary.npz'), allow_pickle=False).files)
    n_export = len(exp['J']); del exp, out                   # bellek: T13b alt süreci (~3 GB) başlamadan önce serbest bırak (gate notu N1)
    t7pos = sc.t7_check_130(cols, schema, sc.B_FIELDS)
    t7neg1 = sc.t7_check_130(cols + ['alpha'], schema, sc.B_FIELDS)
    t7neg2 = sc.t7_check_130(cols, dict(schema, allow=schema['allow'] + ['dos']), sc.B_FIELDS)
    t7neg3 = sc.t7_check_130(cols, schema, tuple(sc.B_FIELDS) + ('bilinmeyen_alan',))
    T7 = dict(pass_=bool(t7pos['pass_'] and not t7neg1['pass_'] and not t7neg2['pass_'] and not t7neg3['pass_']
                         and st['zc_bad'] == 0 and st['xbad'] == 0),
              positive=t7pos, negative_column=t7neg1, negative_schema=t7neg2, negative_completeness=t7neg3,
              content=dict(z_mismatch=st['zc_bad'], x_hat_equals_true=st['xbad'], n=st['n_all']), n_export=n_export, columns=cols)
    T4 = dict(pass_=bool(st['supp_bad'] == 0 and st['zi_a_bad'] == 0 and st['band_bad'] == 0 and st['leak_bad'] == 0
                         and st['tel_bad'] == 0 and st['c3_bad'] == 0),
              support_violations=st['supp_bad'], virtual_a_nonzero=st['zi_a_bad'], band_violations=st['band_bad'],
              zi_leak_violations=st['leak_bad'], telemetry_violations=st['tel_bad'], c3_relative_violations=st['c3_bad'])
    T6 = dict(pass_=bool(st['nan_mask_bad'] == 0 and st['unobs_est_bad'] == 0 and st['virt_nan'] == 0 and st['resid_nan_bad'] == 0),
              nan_mask_bad=st['nan_mask_bad'], unobs_est_bad=st['unobs_est_bad'], virtual_nan=st['virt_nan'], resid_nan_bad=st['resid_nan_bad'])
    T8 = dict(pass_=bool(st['t8_bad'] == 0), parent_mismatch=st['t8_bad'], n_groups_per_split=cat_counts([G['split'] for G in groups_all]))
    fam_rate = {f: (st['accepted'].get(f, 0) / st['tried'][f] if st['tried'].get(f) else None) for f in FAMS}
    fam_try_rate = {f: (st['accepted'].get(f, 0) / st['tries_sum'][f] if st['tries_sum'].get(f) else None) for f in FAMS}
    T5 = dict(report=dict(stealth_pass={f: dict(n=v[0], pass_n=v[1], rate=v[1] / v[0]) for f, v in st['stealth'].items()},
                          feasible_reason=st['feasible_reason'], tried=st['tried'], feasible=st['feasible'],
                          family_accept_rate=fam_rate, per_try_accept_rate=fam_try_rate,
                          c2r_accept_rate=fam_rate['C2-R'], c3_accept_rate=fam_rate['C3'],
                          c3_accept_first500=float(np.mean(c3_first)) if len(c3_first) >= 500 else None,
                          unobservable_rate={k: dict(n=v[0], unobservable=v[1], rate=v[1] / v[0]) for k, v in st['unobs'].items()},
                          g1_touch=dict(touch=st['g1_touch'], n=st['g1_n']),
                          attack_norm=q(st['norms']), telemetry_norm=q(st['tel_norms']), event_norm=q(mags)))
    ops13 = None if not SMOKE else [f"g{int(G['group_id'])}_d0" for G in groups[:2]]
    # S-T0: wls_masked tam maskede g.wls ile aynı (S-a'nın ilk grubundan 50 temiz kayıt)
    g0 = int(groups[0]['group_id']); T0b = sc.s_t0_check(sc.load_records(os.path.join(sa_dir, f'records_g{g0}.npz')), byop, 50)
    T13 = run_t13b('b', ops13)
    # T16: saldırılı/DoS kayıtlarından (feasible = 1, se_code = ok) test dışı 200'lük alt küme
    pool = []
    for G in groups:
        fn = P(f"records_g{int(G['group_id'])}.npz")
        if G['split'] == 'test' or not os.path.exists(fn): continue
        d = np.load(fn, allow_pickle=False)
        pool += [(int(G['group_id']), i) for i in range(len(d['record_id']))
                 if str(d['split'][i]) != 'test' and int(d['feasible'][i]) == 1 and str(d['se_code'][i]) == 'ok']
    r16 = sc.rng_of(308); sel = []; cache = {}
    for i in sorted(int(i) for i in (r16.choice(len(pool), min(200, len(pool)), replace=False) if pool else [])):
        gid, k = pool[i]
        if gid not in cache: cache = {gid: sc.load_records(P(f'records_g{gid}.npz'))}
        sel.append(cache[gid][k])
    T16 = t16_run(sel, byop, r16)
    tests = dict(T4=T4, T5=T5, T6=T6, T7=T7, T8=T8, T13b_b=T13, T16=T16, S_T0=T0b)
    crit = dict(tests=bool(all(v['pass_'] for v in tests.values() if 'pass_' in v)) and not SMOKE, no_stop=stop_reason is None,
                complete=bool(len(idx) == len(groups) and all(x['n'] == 30 * N_NOISE * len(FAMS) for x in idx)))
    rep = dict(manifest=man, tests=tests, criteria=crit, success=bool(crit['tests'] and crit['no_stop'] and crit['complete']),
               stop=stop_reason, by_split=st['split_n'], n_records=st['n_all'], n_export=n_export, wall_s=round(time.time() - T0, 1),
               resumed=resumed, smoke=SMOKE, records_index=idx, dof_by_family=st['dof'], n_critical_by_family=st['ncrit'])
    jdump(rep, 'report.json'); runlog('done', success=rep['success'], n_records=st['n_all'])
    log('ÖZET S-b', rep['success'], {k: v.get('pass_', 'report') for k, v in tests.items()}, 'kayıt', st['n_all'])
    return rep

if __name__ == '__main__':
    if T13B_CHILD: t13b_child(sys.argv); sys.exit(0)
    if '--codetest' in sys.argv: sys.exit('kod sınaması ayrı dosyada: code_test_static.py')
    if '--approved' not in sys.argv and not SMOKE: sys.exit('üretim koşusu kullanıcı onayı gerektirir: --approved (ya da --smoke N: yalnız eğitim grupları, ayrı klasör)')
    rep = run_a() if STAGE == 'a' else run_b()
    sys.exit(0 if rep['success'] else 2)
