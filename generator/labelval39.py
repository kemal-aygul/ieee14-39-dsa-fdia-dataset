# IEEE39 L-val etiket doğrulaması (plan v4 satır L-val; inceleme #2 ve E1). Eğitim bölmesinden güvenli etiketli (cct_lo ≥ θ) aramalar seçilir; cct_lo'yu belirleyen deneme
# iki ayrı koşuyla yeniden koşulur: (1) g.TPOST çalışma zamanında 15 s, (2) hstep = 1/480. Çevrilme = o koşulda θ'daki deneme kararlı değil. gen_core39.py DEĞİŞMEZ.
#   python labelval39.py [--runs-root DIR] [--n 100] [--unsafe-subsample K]        → varsayılan --dry: örnek ve maliyet yazılır, ANDES içe aktarılmaz, hiçbir şey yazılmaz
#   python labelval39.py --approved [...] [--resume]                               → runs/ieee39_labelval_v1/ (manifest, trials.jsonl, report.json); kullanıcı TDS onayı gerekir (plan §2)
#   python labelval39.py --selftest                                                → sentetik veri + taklit probe; TDS yok
#   --ext-run ieee39_full_v1_ext_<sürüm8> | --no-ext (60 grup yedeği) | --onkayit DIR (ieee39_freeze.json, split_assignment_ieee39_ext.json) | --synthetic-inputs (yalnız --dry; SHA sabitleri atlanır)
# RNG anahtarı: SeedSequence(20261105, spawn_key=(3901, 1)) güvenli örnek, (3901, 2) güvensiz alt örnek. Mevcut anahtarlarla (0–12, 30–32, 105–109, 406, 408, 998, 999) çakışmaz.
# θ kaynağı: gen_core39.py kaynağından (AST) THETA = 0,250 s (dondurulmuş tanım; v0.2). Test/kal/doğrulama satırları ham anahtarda (grup → bölme) atlanır, AYRIŞTIRILMAZ.
# Çıkış klasörü yalnız <runs-root>/ieee39_labelval_v1; ieee39_full_v1* hiçbir koşulda yazılmaz. BLAS = 1; tek süreç.
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
import sys
if not __debug__: raise SystemExit('labelval39: -O ile çalıştırılamaz')
import json, re, ast, glob, time, math, hashlib, platform, tempfile, shutil, subprocess, operator
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
GEN_CORE_SHA = 'e6de3220c705a626bd43861a56f06fb2defe3f990d10031c8b0035746a988533'
MAIN_SPLIT_SHA = '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17'
EXT_SPLIT_SHA = '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04'
FREEZE_SHA = 'cbf194f4792a52107f891763e00a1a975b968a2104618b96ef553b5f5f61ca7f'
RUN_MAIN, OUT_NAME = 'ieee39_full_v1', 'ieee39_labelval_v1'
SEED, KEY_SAFE, KEY_UNSAFE = 20261105, (3901, 1), (3901, 2)
TPOST_ALT, H_ALT = 15.0, 1 / 480
BAND_EDGES = (0.005, 0.02, 0.10)                        # güvenli örnek marj bantları: cct_lo − θ (s); 4 bant, eşit kota (θ yakını doğal sıklığına göre fazla örneklenir)
NEAR = 0.020                                            # near_flag: |marj| < 20 ms (full39.py:1401 ile aynı)
MIN_N = 100                                             # plan: ≥ 100 arama (--approved'da zorunlu)
SPLIT_RE = re.compile(r'"key"\s*:\s*"g(\d+)_([^"|]*)\|([^"]+)"')
VOLATILE = ('manifest_id', 'created', 'python', 'numpy', 'platform')   # manifest_id bunlar hariç içerikten türetilir (write_lock39.LV_VOLATILE ile aynı)
OPS = {ast.Div: operator.truediv, ast.Mult: operator.mul, ast.Add: operator.add, ast.Sub: operator.sub}

def manifest_id(man): return hashlib.sha256(json.dumps({k: v for k, v in man.items() if k not in VOLATILE}, sort_keys=True).encode('utf-8')).hexdigest()
def die(m): sys.exit(f'DURDU (fail-closed): {m}')
def file_sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl_append(p, o):
    with open(p, 'a', encoding='utf-8') as fo: fo.write(json.dumps(o, ensure_ascii=False) + chr(10))
def q_us(t): return None if t is None else round(t * 1e6)

def src_consts(path, names=('THETA', 'THETA_S', 'TF', 'TPOST', 'H0')):
    """gen_core39.py'den sayısal sabitler (AST; modül içe aktarılmaz → ANDES gerekmez)."""
    def val(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool): return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](val(n.left), val(n.right))
        raise ValueError('sayısal olmayan ifade')
    out = {}
    for n in ast.parse(open(path, encoding='utf-8').read()).body:
        if not isinstance(n, ast.Assign): continue
        t = n.targets[0]
        pairs = [(t, n.value)] if isinstance(t, ast.Name) else list(zip(t.elts, n.value.elts)) if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) else []
        for e, v in pairs:
            if isinstance(e, ast.Name) and e.id in names: out[e.id] = val(v)
    miss = [k for k in names if k not in out]
    if miss: die(f'gen_core39.py kaynağında sabit okunamadı: {miss}')
    return out

def margin(c, th):
    lo, hi = c['cct_lo'], c['cct_hi']
    if lo is not None and hi is not None: return (lo + hi) / 2 - th
    if lo is not None: return lo - th
    if hi is not None: return hi - th
    return float('nan')
def label(c, th):
    """gen_core39.kappa_label ile aynı: 1 güvenli, 0 güvensiz, None belirsiz."""
    if c['cct_lo'] is not None and q_us(c['cct_lo']) >= q_us(th): return 1
    if c['cct_hi'] is not None and q_us(c['cct_hi']) <= q_us(th): return 0
    return None
def find_trial(c, res, tc):
    """cct_probes içinde bu sınırı belirleyen SON deneme (res ve tc eşleşir)."""
    hit = [p for p in c['cct_probes'] if p['res'] == res and q_us(p['tc']) == q_us(tc)]
    return hit[-1] if hit else None
def band_of(m):
    return sum(m >= e for e in BAND_EDGES)

# ---------------------------------------------------------------- girdiler (yalnız eğitim bölmesi)
def load_splits(path, expect_sha):
    if not os.path.exists(path): die(f'bölme dosyası yok: {path}')
    if expect_sha is not None and file_sha(path) != expect_sha: die(f'bölme dosyası SHA uyuşmuyor: {path}')
    return {int(G['group_id']): G['split'] for G in json.load(open(path, encoding='utf-8'))}

def iter_train(path, split_of, kset, st):
    """Ham satırdan anahtar (grup → bölme) okunur; eğitim dışı satır AYRIŞTIRILMADAN atlanır (test hijyeni)."""
    for line in open(path, encoding='utf-8'):
        if not line.strip(): continue
        m = SPLIT_RE.search(line)
        if not m: die(f'ham satırda anahtar okunamadı: {path}')
        gid, kid = int(m.group(1)), m.group(3)
        sp = split_of.get(gid)
        if sp is None: die(f'grup {gid} bölme dosyasında yok: {path}')
        if sp != 'train': st['skipped_' + sp] = st.get('skipped_' + sp, 0) + 1; continue
        if kid not in kset: st['skipped_other_kappa'] = st.get('skipped_other_kappa', 0) + 1; continue
        r = json.loads(line); st['parsed_train'] = st.get('parsed_train', 0) + 1
        if r.get('key') != f'g{gid}_{m.group(2)}|{kid}': die(f'ham anahtar ile satır anahtarı farklı: {path}')
        yield r

def load_candidates(runs_root, run_name, split_of, kset, st):
    """s4 + s5 (s5 iyileştirmesi s4'ü ezer; full39.py ile aynı birleştirme). Döner: {anahtar: arama kaydı}."""
    C = {}
    for name in ('s4_cct.jsonl', 's5_refine.jsonl'):
        p = os.path.join(runs_root, run_name, name)
        if not os.path.exists(p): die(f'girdi yok: {p}')
        for r in iter_train(p, split_of, kset, st): C[r['key']] = r
    return C

def build_pools(C, run_label, th, sstar):
    safe, unsafe, skipped = [], [], 0
    for key in sorted(C):
        c = C[key]; y = label(c, th)
        if y is None: continue
        m = margin(c, th); kid = c['kappa']
        d = dict(key=key, kid=kid, run=run_label, op=key.split('|')[0], sstar=kid in sstar, near=bool(abs(m) < NEAR), margin=m, c=c)
        if y == 1: d['trial'] = find_trial(c, 'stable', c['cct_lo']); d['band'] = band_of(c['cct_lo'] - th); d['m_lo'] = c['cct_lo'] - th
        else: d['trial'] = find_trial(c, 'unstable', c['cct_hi'])
        if d['trial'] is None: skipped += 1; continue
        (safe if y == 1 else unsafe).append(d)
    return safe, unsafe, skipped

def build_sample(safe, n, rng):
    """Marj bandına tabakalı (eşit kota), band içinde: S* κ önce, near_flag önce, sonra RNG. Boş kota en yakın banttan doldurulur. Döner: seçilen liste (sıralı)."""
    safe = sorted(safe, key=lambda d: d['key']); u = rng.random(len(safe))
    for d, x in zip(safe, u): d['rank'] = (not d['sstar'], not d['near'], float(x))
    nb = len(BAND_EDGES) + 1; quota = [n // nb + (i < n % nb) for i in range(nb)]
    chosen = []
    for b in range(nb): chosen += sorted([d for d in safe if d['band'] == b], key=lambda d: d['rank'])[:quota[b]]
    ids = {d['key'] for d in chosen}
    rest = sorted([d for d in safe if d['key'] not in ids], key=lambda d: (d['band'], d['rank']))
    chosen += rest[:max(0, n - len(chosen))]
    return sorted(chosen, key=lambda d: d['key'])

def build_unsafe(unsafe, k, rng):
    """E1: güvensiz etiketli, θ yakını (near_flag) aramalar; S* önce, |marj| küçük önce. cct_hi denemesi zaten h = 1/480 ile koşmuş aramalar dışlanır (özdeş yeniden koşu bilgi katmaz)."""
    unsafe = sorted([d for d in unsafe if d['near'] and not math.isclose(d['trial']['h'], H_ALT)], key=lambda d: d['key']); u = rng.random(len(unsafe))
    for d, x in zip(unsafe, u): d['rank'] = (not d['sstar'], abs(d['margin']), float(x))
    return sorted(sorted(unsafe, key=lambda d: d['rank'])[:k], key=lambda d: d['key'])

def cost_ratio(K, tc, delay, h, tpost):
    """Üretim denemesine (aynı tc, H0, TPOST = 5) göre benzetim adımı oranı ≈ TDS eşdeğeri."""
    return ((K['TF'] + tc + delay + tpost) / h) / ((K['TF'] + tc + delay + K['TPOST']) / K['H0'])

def plan_units(d, direction, K):
    """Bir arama için yeniden koşular: [(koşu adı, tc, h, gecikme, tpost)]. Özdeş (h = 1/480 zaten) koşu atlanır."""
    r = d['trial']; tc, h, dl = r['tc'], r['h'], r.get('trip_delay_ms', 0.0) / 1000
    if direction == 'safe':
        out = [('tpost15', tc, h, dl, TPOST_ALT)]
        if not math.isclose(h, H_ALT): out.append(('h480', tc, H_ALT, dl, K['TPOST']))
        return out
    return [('unsafe_h480', tc, H_ALT, dl, K['TPOST'])] if not math.isclose(h, H_ALT) else []

def estimate(sample, unsafe, K):
    runs = eq = 0.0
    for d, dr in [(d, 'safe') for d in sample] + [(d, 'unsafe') for d in unsafe]:
        for _, tc, h, dl, tp in plan_units(d, dr, K): runs += 1; eq += cost_ratio(K, tc, dl, h, tp)
    return dict(n_runs=int(runs), tds_equivalent=round(eq, 1), note='takip denemeleri (yalnız sınır ihlalinde θ\'da bir deneme) dahil değil; h = 1/480 → 4×, TPOST = 15 → ≈ 2,6×')

def load_points(runs, run_names, chosen):
    """Örnekteki noktalar (yalnız eğitim; points.json'dan yalnız seçilenler tutulur). Dry ve onaylı kipte aynı (G dökümü için)."""
    pts = {}
    for r in run_names:
        lab = 'main' if r == RUN_MAIN else 'ext'; mine = {d['op'] for d in chosen if d['run'] == lab}; pp = os.path.join(runs, r, 'points.json')
        if not os.path.exists(pp): die(f'girdi yok: {pp}')
        for p in json.load(open(pp, encoding='utf-8'))['points']:
            if p['op_id'] in mine:
                if p.get('split') != 'train': die(f"nokta eğitim bölmesinde değil: {p['op_id']}")
                pts[p['op_id']] = p
    if {d['op'] for d in chosen} - set(pts): die('örnekteki bazı noktalar points.json içinde yok')
    return pts

def check_phase_done(runs, rn):
    """Onaylı kipte: girdi koşusunun phase_done_<main|ext>.json'ı var, success = true ve listelediği s4/s5/points SHA'ları şimdiki dosyalarla aynı. Döner: phase_done SHA'sı."""
    p = os.path.join(runs, rn, f"phase_done_{'main' if rn == RUN_MAIN else 'ext'}.json")
    if not os.path.exists(p): die(f'phase_done yok: {p}')
    pd = json.load(open(p, encoding='utf-8'))
    if pd.get('success') is not True: die(f'{rn}: phase_done success = true değil')
    bad = [f for f in ('s4_cct.jsonl', 's5_refine.jsonl', 'points.json') if f in (pd.get('files') or {}) and file_sha(os.path.join(runs, rn, f)) != pd['files'][f]]
    if bad: die(f'{rn}: phase_done.files SHA güncel dosyalarla uyuşmuyor: {bad}')
    return file_sha(p)

# ---------------------------------------------------------------- koşturma
class Backend:
    """Gerçek çekirdek: gen_core39 içe aktarılır (ANDES); TPOST modül sabiti çalışma zamanında değiştirilir."""
    def __init__(self, th):
        sys.path.insert(0, HERE); import gen_core39 as g
        if 'TPOST' not in g.probe.__code__.co_names: die('g.probe TPOST modül sabitini okumuyor (çalışma zamanı geçersiz kılma etkisiz olurdu)')
        if g.probe.__globals__ is not vars(g): die('g.probe farklı bir modül sözlüğünde')
        if g.THETA != th: die(f'g.THETA {g.THETA} ≠ kaynaktan okunan θ {th}')
        if file_sha(g.__file__) != GEN_CORE_SHA: die('yüklenen gen_core39 modülünün SHA değeri beklenenden farklı')
        self.g = g; self.probe = g.probe; self.kap_of = g.kap_of
    @property
    def TPOST(self): return self.g.TPOST
    @TPOST.setter
    def TPOST(self, v): self.g.TPOST = v

def run_probe(be, pts, d, name, tc, h, dl, tp, K):
    """Tek probe (yeniden deneme yok); TPOST geçici olarak tp, sonunda geri yüklenir."""
    old = be.TPOST; be.TPOST = tp; t0 = time.time()
    try:
        try: r = be.probe(pts[d['op']], be.kap_of(d['kid']), tc, hstep=h, delay=dl); err = None
        except Exception as e: r = dict(res='error'); err = repr(e)[:300]
        seen = be.TPOST
    finally: be.TPOST = old
    return dict(run=name, tc=tc, h=h, delay=dl, tpost=tp, tpost_seen=seen, tf=K['TF'] + tc + dl + tp, res=r.get('res'), maxdev=r.get('maxdev'), exit=r.get('exit'), unstable_then_fail=r.get('unstable_then_fail'),
                error=err, wall_s=round(time.time() - t0, 2))

def run_unit(be, pts, d, direction, plan, K, th):
    """Bir (arama, koşu) birimi. Güvenli: kararlı olmayan sonuç tc > θ ise θ'da takip denemesi (aynı koşul) çevrilmeyi belirler. Güvensiz (E1): kararlı sonuç için aynı mantık ters yönde."""
    name, tc, h, dl, tp = plan; bad = 'unstable' if direction == 'safe' else 'stable'
    t1 = run_probe(be, pts, d, name, tc, h, dl, tp, K); fu = None
    if t1['res'] not in ('stable', 'unstable'): out = 'inconclusive'
    elif t1['res'] != bad: out = 'confirmed'
    elif q_us(tc) == q_us(th): out = 'flip'
    else:
        fu = run_probe(be, pts, d, name + '_theta', th, h, dl, tp, K)
        out = 'inconclusive' if fu['res'] not in ('stable', 'unstable') else ('flip' if fu['res'] == bad else 'bound_violation')
    return dict(id=f"{d['key']}|{name}", key=d['key'], kappa=d['kid'], direction=direction, run=name, outcome=out, trial=t1, followup=fu)

def summarize(units, sample, unsafe, K, th, dry_est):
    probes = [t for u in units for t in (u['trial'], u['followup']) if t]
    eq = sum(cost_ratio(K, t['tc'], t['delay'], t['h'], t['tpost']) for t in probes)
    flips = [dict(key=u['key'], kappa=u['kappa'], direction=u['direction'], run=u['run'], tc=u['trial']['tc'], result=u['trial']['res'], followup=(u['followup'] or {}).get('res')) for u in units if u['outcome'] == 'flip']
    safe_u = [u for u in units if u['direction'] == 'safe']; keys_done = {u['key'] for u in safe_u}
    bad_keys = {u['key'] for u in safe_u if u['outcome'] == 'inconclusive'}
    n_conc = len(keys_done - bad_keys)                  # tüm koşuları sonuçlu aramalar (üçler kuralı paydası)
    per_k = {}
    for u in units:
        e = per_k.setdefault(u['kappa'], dict(units=0, flips=0, bound_violations=0, inconclusive=0)); e['units'] += 1
        e['flips'] += u['outcome'] == 'flip'; e['bound_violations'] += u['outcome'] == 'bound_violation'; e['inconclusive'] += u['outcome'] == 'inconclusive'
    by_run = {r: dict(n=sum(u['run'] == r for u in units), flips=sum(u['run'] == r and u['outcome'] == 'flip' for u in units)) for r in sorted({u['run'] for u in units})}
    incon = sum(u['outcome'] == 'inconclusive' for u in units); tf15 = [t for t in probes if t['run'].startswith('tpost15')]
    return dict(theta=th, n_safe_sampled=len(sample), n_unsafe_sampled=len(unsafe), n_units=len(units), by_run=by_run, per_kappa=per_k,
                flips_at_theta=dict(count=len(flips), list=flips), bound_violations=dict(count=sum(u['outcome'] == 'bound_violation' for u in units), list=[u['key'] + '|' + u['run'] for u in units if u['outcome'] == 'bound_violation'], note='yalnız rapor; geçme ölçütüne girmez'),
                tf_tpost15=dict(n=len(tf15), all_match_formula=bool(all(abs(t['tf'] - (K['TF'] + t['tc'] + t['delay'] + TPOST_ALT)) < 1e-9 and t['tpost_seen'] == TPOST_ALT for t in tf15)), formula='tf = TF + tc + delay + 15', max_tf=max([t['tf'] for t in tf15], default=None)),
                inconclusive=dict(count=incon, list=[u['id'] for u in units if u['outcome'] == 'inconclusive']),
                rule_of_three=dict(n=n_conc, upper_95_pct_bound=(3 / n_conc) if n_conc else None, exact_upper_95=(1 - 0.05 ** (1 / n_conc)) if n_conc else None,
                                   basis='güvenli etiketli aramalar (tüm koşuları sonuçlu); çevrilme oranı için tek yönlü %95 üst sınır; veri kartı iddia sınırına yazılır'),
                cost=dict(n_probe_calls=len(probes), tds_equivalent=round(eq, 1), simulated_s=round(sum(K['TF'] + t['tc'] + t['delay'] + t['tpost'] for t in probes), 1), estimate_before_run=dry_est),
                directionality=('güvensiz→güvenli yönü ' + ('yalnız E1 alt örneğinde sınandı' if unsafe else 'sınanmadı (tek yönlülük iddia sınırına yazılır)')),
                criterion=dict(rule='θ = 250 ms\'de 0 etiket çevrilmesi (ve sonuçsuz koşu yok)', flips=len(flips), inconclusive=incon, pass_=bool(not flips and not incon)))

def check_out(out, run_dirs, resume):
    """Çıkış klasörü koruması: ad ieee39_labelval_v1; ieee39_full_v1* ve girdi koşuları içinde değil; dolu ise yalnız eşleşen --resume."""
    real = os.path.realpath(out)
    if os.path.basename(real) != OUT_NAME: return f'çıkış klasörü adı {OUT_NAME} olmalı: {out}'
    for part in real.replace('\\', '/').split('/'):
        if part.startswith(RUN_MAIN) or part == 'on_kayit': return f'çıkış yolu {part} içinde olamaz: {out}'
    for r in run_dirs:
        rr = os.path.realpath(r)
        if real == rr or real.startswith(rr + os.sep): return f'çıkış klasörü girdi koşusunun içinde: {r}'
    if os.path.isdir(out) and os.listdir(out):
        if not resume: return f'çıkış klasörü dolu ve --resume yok: {out}'
        if not os.path.exists(os.path.join(out, 'manifest.json')): return f'--resume için manifest.json yok: {out}'
    elif resume and not os.path.isdir(out): return f'--resume için klasör yok: {out}'
    return None

def argval(a, name, default=None): return a[a.index(name) + 1] if name in a else default

def main(argv=None, backend_factory=None):
    a = list(sys.argv[1:] if argv is None else argv); approved = '--approved' in a; synth = '--synthetic-inputs' in a
    if approved and ('--dry' in a or synth): die('--approved ile --dry / --synthetic-inputs birlikte verilemez (SHA sabitleri atlanamaz)')
    n = int(argval(a, '--n', MIN_N)); k_un = int(argval(a, '--unsafe-subsample', 0))
    if approved and n < MIN_N: die(f'--n ≥ {MIN_N} olmalı (plan)')
    pinned = not synth
    runs = os.path.abspath(argval(a, '--runs-root', os.path.join(PROJ, 'runs'))); onk = os.path.abspath(argval(a, '--onkayit', os.path.join(PROJ, 'on_kayit')))
    gc = os.path.join(HERE, 'gen_core39.py')
    if file_sha(gc) != GEN_CORE_SHA: die('gen_core39.py SHA beklenenden farklı')
    K = src_consts(gc); th = K['THETA']
    fz = os.path.join(onk, 'ieee39_freeze.json')
    if pinned and file_sha(fz) != FREEZE_SHA: die('ieee39_freeze.json SHA uyuşmuyor')
    fr = json.load(open(fz, encoding='utf-8')); sstar, kset = list(fr['S_star']), list(fr['kappa_set'])
    if not sstar or not set(sstar) <= set(kset): die('freeze: S_star ⊆ kappa_set değil')
    run_names = [RUN_MAIN]
    if '--no-ext' not in a:
        ext = argval(a, '--ext-run')
        if ext is None:
            c = sorted(os.path.basename(x) for x in glob.glob(os.path.join(runs, RUN_MAIN + '_ext_*')) if re.fullmatch(RUN_MAIN + r'_ext_[0-9a-f]{8}', os.path.basename(x)) and os.path.isdir(x))
            if len(c) != 1: die(f'ek koşu klasörü belirsiz ({c}); --ext-run ya da --no-ext verin')
            ext = c[0]
        if not re.fullmatch(RUN_MAIN + r'_ext_[0-9a-f]{8}', ext): die(f'ek koşu adı geçersiz: {ext}')
        run_names.append(ext)
    splits = {}
    for r in run_names:
        sp = load_splits(os.path.join(runs, r, 'split_assignment.json') if r == RUN_MAIN else os.path.join(onk, 'split_assignment_ieee39_ext.json'),
                         (MAIN_SPLIT_SHA if r == RUN_MAIN else EXT_SPLIT_SHA) if pinned else None)
        if set(sp) & set(splits): die('bölme dosyalarında grup kimlikleri çakışıyor')
        splits[r] = sp
    st = {}; safe, unsafe, skipped = [], [], 0
    for r in run_names:
        s_, u_, k_ = build_pools(load_candidates(runs, r, splits[r], set(kset), st), 'main' if r == RUN_MAIN else 'ext', th, sstar); safe += s_; unsafe += u_; skipped += k_
    if approved and len(safe) < n: die(f'güvenli etiketli eğitim araması {len(safe)} < --n {n}')
    sample = build_sample(safe, n, np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=KEY_SAFE)))
    uns = build_unsafe(unsafe, k_un, np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=KEY_UNSAFE))) if k_un else []
    excl = sum(d['near'] and math.isclose(d['trial']['h'], H_ALT) for d in unsafe)
    if k_un and (not uns or (approved and len(uns) < k_un)): die(f'--unsafe-subsample {k_un}: uygun güvensiz near-θ arama {len(uns)} (h = 1/480 ile koşmuş {excl} dışlandı)')
    pts = load_points(runs, run_names, sample + uns)
    by_g = {str(g): sum(pts[d['op']].get('G') == g for d in sample) for g in (1, 0)}
    est = estimate(sample, uns, K); out = os.path.join(runs, OUT_NAME)
    prob = check_out(out, [os.path.join(runs, r) for r in run_names], '--resume' in a)
    desc = dict(mode='approved' if approved else 'dry', inputs_pinned=pinned, theta=th, rng=dict(seed=SEED, spawn_key_safe=list(KEY_SAFE), spawn_key_unsafe=list(KEY_UNSAFE)), runs=run_names, s_star=sstar,
                read_stats=st, pool=dict(safe=len(safe), safe_sstar=sum(d['sstar'] for d in safe), safe_near=sum(d['near'] for d in safe), unsafe_near_pool=sum(d['near'] for d in unsafe), skipped_no_trial=skipped),
                sample=dict(n=len(sample), requested=n, short=len(sample) < n, by_band={b: sum(d['band'] == b for d in sample) for b in range(len(BAND_EDGES) + 1)},
                            by_G=by_g, by_kappa={k: sum(d['kid'] == k for d in sample) for k in kset}, near=sum(d['near'] for d in sample), s_star=sum(d['sstar'] for d in sample), keys=[d['key'] for d in sample]),
                unsafe_subsample=dict(n=len(uns), excluded_already_h480=int(excl), keys=[d['key'] for d in uns]), estimate=est, out_dir=out, out_dir_problem=prob)
    if not approved:
        if '--quiet' not in a: print(json.dumps(desc, ensure_ascii=False, indent=1))
        return desc
    if prob: die(prob)
    pdsha = {r: check_phase_done(runs, r) for r in run_names}
    man = dict(script='generator/labelval39.py', script_sha=file_sha(os.path.abspath(__file__)), gen_core39_sha=GEN_CORE_SHA, freeze_sha=file_sha(fz), consts=K, rng=desc['rng'], n=n, unsafe_subsample=k_un, runs=run_names,
               inputs={f'{r}/{f}': file_sha(os.path.join(runs, r, f)) for r in run_names for f in ('s4_cct.jsonl', 's5_refine.jsonl', 'points.json')},
               phase_done_sha=pdsha, split_sha=dict(main=MAIN_SPLIT_SHA, ext=EXT_SPLIT_SHA), sample_keys=desc['sample']['keys'], unsafe_keys=desc['unsafe_subsample']['keys'], estimate=est)
    man['manifest_id'] = manifest_id(man)
    mp, tp = os.path.join(out, 'manifest.json'), os.path.join(out, 'trials.jsonl')
    if '--resume' in a:
        if json.load(open(mp, encoding='utf-8')).get('manifest_id') != man['manifest_id']: die('--resume: manifest_id uyuşmuyor (kod/girdi/örnek değişmiş)')
    else:
        os.makedirs(out, exist_ok=True); man.update(created=time.strftime('%Y-%m-%d %H:%M:%S'), python=platform.python_version(), numpy=np.__version__, platform=platform.platform())
        json.dump(man, open(mp, 'w', encoding='utf-8'), indent=1)
    be = (backend_factory or (lambda: Backend(th)))()
    units = [json.loads(l) for l in open(tp, encoding='utf-8')] if os.path.exists(tp) else []; done = {u['id'] for u in units}
    for d, dr in [(d, 'safe') for d in sample] + [(d, 'unsafe') for d in uns]:
        for plan in plan_units(d, dr, K):
            if f"{d['key']}|{plan[0]}" in done: continue
            u = run_unit(be, pts, d, dr, plan, K, th); jl_append(tp, u); units.append(u)
            if '--quiet' not in a: print(time.strftime('%H:%M:%S'), u['id'], u['outcome'], flush=True)
    rep = summarize(units, sample, uns, K, th, est); rep['manifest_id'] = man['manifest_id']; rep['sample'] = dict(by_G=by_g, excluded_unsafe_already_h480=int(excl))
    json.dump(rep, open(os.path.join(out, 'report.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    if '--quiet' not in a: print(json.dumps(dict(flips=rep['flips_at_theta']['count'], inconclusive=rep['inconclusive']['count'], pass_=rep['criterion']['pass_'], cost=rep['cost']['tds_equivalent'])))
    return rep

# ---------------------------------------------------------------- selftest (sentetik veri + taklit probe; TDS yok)
H0_ = 1 / 120
def _mk_search(g, d, kid, lo, hi, status='ok', h=H0_, extra=None):
    """Sentetik arama kaydı: lo/hi sınırlarını belirleyen kararlı/kararsız deneme cct_probes içinde."""
    pr = []
    if lo is not None: pr.append(dict(tc=lo, h=h, trip_delay_ms=0.0, res='stable', maxdev=100.0, exit=0, attempt=0))
    if hi is not None: pr.append(dict(tc=hi, h=h, trip_delay_ms=0.0, res='unstable', maxdev=300.0, exit=0, attempt=0))
    return dict(kappa=kid, cct_status=status, cct_lo=lo, cct_hi=hi, had_fail=False, n_tds=len(pr), cct_probes=pr, key=f'g{g}_d{d}|{kid}', **(extra or {}))

def _write_tree(root, rows_main, rows_ext, groups_main, groups_ext, extra_lines=None):
    onk = os.path.join(root, 'on_kayit'); os.makedirs(onk, exist_ok=True)
    json.dump(dict(S_star=['Line_17@10', 'Line_4@2'], kappa_set=['Line_4@2', 'Line_11@6', 'Line_17@10']), open(os.path.join(onk, 'ieee39_freeze.json'), 'w'))
    for r, G, rows in ((RUN_MAIN, groups_main, rows_main), (RUN_MAIN + '_ext_297bb456', groups_ext, rows_ext)):
        d = os.path.join(root, 'runs', r); os.makedirs(d, exist_ok=True)
        sp = [dict(group_id=g, band=0, alpha=0.9, lj=[], split=s) for g, s in G]
        json.dump(sp, open(os.path.join(d if r == RUN_MAIN else onk, 'split_assignment.json' if r == RUN_MAIN else 'split_assignment_ieee39_ext.json'), 'w'))
        with open(os.path.join(d, 's4_cct.jsonl'), 'w', encoding='utf-8') as f4, open(os.path.join(d, 's5_refine.jsonl'), 'w', encoding='utf-8') as f5:
            for x in rows: f4.write(json.dumps(x) + chr(10))
            for x in (extra_lines or {}).get(r, []): f4.write(x + chr(10))
        open(os.path.join(d, 's5_refine.jsonl'), 'a').close()
        json.dump(dict(points=[dict(op_id=x['key'].split('|')[0], split='train', G=1 if int(x['key'].split('_d')[1].split('|')[0]) < 2 else 0) for x in rows]), open(os.path.join(d, 'points.json'), 'w'))
        json.dump(dict(success=True, kind='main' if r == RUN_MAIN else 'ext', files={f: file_sha(os.path.join(d, f)) for f in ('s4_cct.jsonl', 's5_refine.jsonl', 'points.json')}),
                  open(os.path.join(d, 'phase_done_main.json' if r == RUN_MAIN else 'phase_done_ext.json'), 'w'))

def _backend_dies(th):
    try: Backend(th); return False
    except SystemExit: return True

class _Stub:
    """Taklit backend: probe çağrılarını ve o andaki TPOST'u kaydeder; ``rule(key, tc, h, tpost)`` sonucu belirler."""
    def __init__(self, rule): self.TPOST = 5.0; self.calls = []; self.rule = rule
    def kap_of(self, kid): return (kid.split('@')[0], int(kid.split('@')[1]))
    def probe(self, pt, kappa, tcl, hstep=H0_, delay=0.0):
        key = f"{pt['op_id']}|{kappa[0]}@{kappa[1]}"; self.calls.append((key, round(tcl, 6), hstep, delay, self.TPOST))
        return dict(tc=round(tcl, 6), h=hstep, res=self.rule(key, round(tcl, 6), hstep, self.TPOST), maxdev=1.0, exit=0, unstable_then_fail=False)

def selftest():
    res = {}; tmp = tempfile.mkdtemp(prefix='labelval_selftest_'); rng = np.random.default_rng(7)
    try:
        K = src_consts(os.path.join(HERE, 'gen_core39.py')); th = K['THETA']
        res['theta_from_source'] = bool(th == 0.25 and K['TPOST'] == 5.0 and math.isclose(K['H0'], 1 / 120))
        gm = [(g, 'train') for g in range(0, 8)] + [(8, 'val'), (9, 'cal'), (10, 'test'), (11, 'test')]; ge = [(60, 'train'), (61, 'train'), (62, 'test')]
        rows_m, rows_e = [], []
        for rows, gs in ((rows_m, [g for g, _ in gm]), (rows_e, [g for g, _ in ge])):
            for g in gs:
                for kid in ('Line_17@10', 'Line_4@2', 'Line_11@6'):
                    for d in range(3):
                        lo = float(rng.choice([0.25, 0.252, 0.26, 0.30, 0.45, 0.5])); hi = None if lo == 0.5 else lo + 0.0025
                        rows.append(_mk_search(g, d, kid, lo, hi, 'above_range' if hi is None else 'ok'))
                    rows.append(_mk_search(g, 9, kid, 0.23, 0.2475))        # güvensiz (hi ≤ θ), near
                    rows.append(_mk_search(g, 8, kid, None, 0.02, 'below_range'))   # güvensiz, near değil
                    rows.append(_mk_search(g, 7, kid, 0.23, 0.2475, h=1 / 480))     # güvensiz near ama cct_hi denemesi zaten h = 1/480 (E1'de dışlanır)
        poison = {RUN_MAIN: ['{"kappa": "Line_4@2", "key": "g10_d0|Line_4@2", BOZUK JSON'], RUN_MAIN + '_ext_297bb456': ['{"key": "g62_d0|Line_4@2" BOZUK']}
        root = os.path.join(tmp, 'k'); _write_tree(root, rows_m, rows_e, gm, ge, poison); rr = os.path.join(root, 'runs'); onk = os.path.join(root, 'on_kayit')
        base = ['--runs-root', rr, '--onkayit', onk, '--synthetic-inputs']
        # 1) eğitim-dışı ham satırlar ayrıştırılmadı (bozuk test satırı hata vermedi)
        d1 = main(base + ['--dry', '--quiet', '--n', '40', '--unsafe-subsample', '5'])
        ks = d1['sample']['keys'] + d1['unsafe_subsample']['keys']; gids = {int(k.split('_')[0][1:]) for k in ks}
        res['train_only'] = bool(gids <= set(range(8)) | {60, 61} and d1['read_stats'].get('skipped_test', 0) >= 2 and d1['read_stats'].get('skipped_val', 0) > 0 and d1['read_stats'].get('skipped_cal', 0) > 0)
        res['unsafe_excludes_already_h480'] = bool(d1['unsafe_subsample']['excluded_already_h480'] > 0 and not any('_d7|' in k for k in d1['unsafe_subsample']['keys']) and d1['unsafe_subsample']['n'] == 5)
        res['dry_reports_G_breakdown'] = bool(sum(d1['sample']['by_G'].values()) == d1['sample']['n'] and d1['sample']['by_G']['1'] > 0 and d1['sample']['by_G']['0'] > 0)
        res['test_rows_not_parsed'] = bool(d1['read_stats']['parsed_train'] > 0 and not gids & {8, 9, 10, 11, 62})
        # 2) S* önceliği ve tabakalama
        small = main(base + ['--dry', '--quiet', '--n', '12']); big = main(base + ['--dry', '--quiet', '--n', '400'])
        res['sstar_priority'] = bool(small['sample']['by_kappa']['Line_11@6'] == 0 and small['sample']['s_star'] == 12)
        res['sstar_all_then_rest'] = bool(big['sample']['s_star'] == big['pool']['safe_sstar'] and big['sample']['by_kappa']['Line_11@6'] > 0 and big['sample']['n'] == big['pool']['safe'])
        res['stratified_quota'] = bool(small['sample']['by_band'] == {0: 3, 1: 3, 2: 3, 3: 3})
        res['sample_deterministic'] = bool(main(base + ['--dry', '--quiet', '--n', '12'])['sample']['keys'] == small['sample']['keys'])
        res['near_oversampled'] = bool(small['sample']['near'] / 12 > small['pool']['safe_near'] / small['pool']['safe'])
        res['dry_cost_estimate'] = bool(small['estimate']['n_runs'] == 24 and abs(small['estimate']['tds_equivalent'] - 12 * (4 + cost_ratio(K, 0.25, 0, H0_, TPOST_ALT))) < 40)
        res['dry_writes_nothing'] = bool(not os.path.exists(os.path.join(rr, OUT_NAME)))
        py = [sys.executable, '-B', '-X', 'utf8', os.path.abspath(__file__)]
        r = subprocess.run(py + base + ['--n', '10'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        res['dry_cli_prints_sample_and_cost'] = bool(r.returncode == 0 and '"estimate"' in r.stdout and '"keys"' in r.stdout and 'andes' not in r.stderr.lower())
        res['approved_with_synthetic_rejected'] = bool(subprocess.run(py + base + ['--approved'], capture_output=True, text=True).returncode != 0)
        ap = ['--runs-root', rr, '--onkayit', onk, '--approved', '--quiet']
        def dies(argv, **kw):
            try: main(argv, **kw); return False
            except SystemExit: return True
        res['approved_needs_n_min'] = dies(ap + ['--n', '12'], backend_factory=lambda: _Stub(lambda *x: 'stable'))
        res['approved_rejects_unpinned_inputs'] = dies(ap + ['--n', '100'], backend_factory=lambda: _Stub(lambda *x: 'stable'))
        # 3) onaylı akış: sentetik girdilerin SHA'ları geçici olarak sabit yerine konur (MIN_N yalnız burada düşürülür)
        G = globals(); old = {k: G[k] for k in ('FREEZE_SHA', 'MAIN_SPLIT_SHA', 'EXT_SPLIT_SHA', 'MIN_N')}
        G.update(FREEZE_SHA=file_sha(os.path.join(onk, 'ieee39_freeze.json')), MAIN_SPLIT_SHA=file_sha(os.path.join(rr, RUN_MAIN, 'split_assignment.json')),
                 EXT_SPLIT_SHA=file_sha(os.path.join(onk, 'split_assignment_ieee39_ext.json')), MIN_N=24)
        try:
            tgt = main(base + ['--dry', '--quiet', '--n', '24'])['sample']['keys'][0]
            flip = lambda key, tc, h, tp: 'unstable' if (key == tgt and tp == TPOST_ALT) else 'stable'
            stub = []; fac = lambda: stub.append(_Stub(flip)) or stub[-1]
            out = os.path.join(rr, OUT_NAME); A = ap + ['--n', '24', '--unsafe-subsample', '3']
            pdp = os.path.join(rr, RUN_MAIN, 'phase_done_main.json'); pd0 = open(pdp, 'rb').read(); os.remove(pdp)
            res['approved_needs_phase_done'] = dies(A, backend_factory=fac)
            json.dump(dict(success=False), open(pdp, 'w')); res['approved_refuses_failed_phase_done'] = dies(A, backend_factory=fac)
            pj = json.loads(pd0); pj['files']['s4_cct.jsonl'] = '0' * 64; json.dump(pj, open(pdp, 'w')); res['approved_refuses_phase_done_sha_mismatch'] = dies(A, backend_factory=fac)
            open(pdp, 'wb').write(pd0); res['phase_done_failures_create_no_output'] = bool(not os.path.exists(out) and not stub)
            rep = main(A, backend_factory=fac)
            res['approved_runs_and_reports'] = bool(os.path.exists(os.path.join(out, 'manifest.json')) and os.path.exists(os.path.join(out, 'trials.jsonl')) and os.path.exists(os.path.join(out, 'report.json')) and rep['n_safe_sampled'] == 24 and rep['n_unsafe_sampled'] == 3)
            res['manifest_records_phase_done_and_id'] = bool(manifest_id(json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8'))) == rep['manifest_id'] and len(json.load(open(os.path.join(out, 'manifest.json'), encoding='utf-8'))['phase_done_sha']) == 2)
            res['report_has_G_and_bound_violations'] = bool(set(rep['sample']['by_G']) == {'1', '0'} and set(rep['bound_violations']) >= {'count', 'list'})
            res['tf_effective_recorded'] = bool(rep['tf_tpost15']['n'] > 0 and rep['tf_tpost15']['all_match_formula'] and all(abs(t['tf'] - (K['TF'] + t['tc'] + t['delay'] + t['tpost'])) < 1e-9 for u in map(json.loads, open(os.path.join(out, 'trials.jsonl'), encoding='utf-8')) for t in (u['trial'], u['followup']) if t))
            res['flip_detected'] = bool(any(f['key'] == tgt and f['run'] == 'tpost15' for f in rep['flips_at_theta']['list']) and not rep['criterion']['pass_'])
            res['cost_counts_probes'] = bool(rep['cost']['n_probe_calls'] == len(stub[0].calls) and rep['cost']['tds_equivalent'] > 0 and rep['rule_of_three']['n'] == 24)
            res['tpost_override_scoped'] = bool(stub[0].TPOST == 5.0 and all((c[4] == TPOST_ALT) == (c[2] != H_ALT) for c in stub[0].calls))
            res['guard_nonempty_refused'] = dies(A, backend_factory=fac)
            n_before = len(stub[0].calls); rep2 = main(A + ['--resume'], backend_factory=fac)
            res['resume_skips_done'] = bool(len(stub[1].calls) == 0 and n_before > 0 and rep2['flips_at_theta']['count'] == rep['flips_at_theta']['count'])
            res['resume_mismatch_refused'] = dies(ap + ['--n', '25', '--unsafe-subsample', '3', '--resume'], backend_factory=fac)
            shutil.rmtree(out)
            # 4) senaryolar (iç API): sınır ihlali, takip denemesi, sonuçsuz, güvensiz→güvenli
            pts = {x['key'].split('|')[0]: dict(op_id=x['key'].split('|')[0]) for x in rows_m + rows_e}
            safe, unsafe, _ = build_pools(load_candidates(rr, RUN_MAIN, {g: s for g, s in gm}, {'Line_4@2', 'Line_11@6', 'Line_17@10'}, {}), 'main', th, ['Line_17@10', 'Line_4@2'])
            smp = build_sample(safe, 24, np.random.default_rng(1)); uns = build_unsafe(unsafe, 4, np.random.default_rng(2)); unk = {d['key'] for d in uns}
            def go(rule):
                be = _Stub(rule); units = [run_unit(be, pts, d, dr, p, K, th) for d, dr in [(d, 'safe') for d in smp] + [(d, 'unsafe') for d in uns] for p in plan_units(d, dr, K)]
                return be, units, summarize(units, smp, uns, K, th, estimate(smp, uns, K))
            hi = next(d for d in smp if d['c']['cct_lo'] > th + 1e-9); at = next(d for d in smp if q_us(d['c']['cct_lo']) == q_us(th))
            base_r = lambda key: 'unstable' if key in unk else 'stable'          # güvensiz aramalar güvensiz kalır
            be0, u0, r0 = go(lambda key, tc, h, tp: base_r(key))
            res['no_flips_pass'] = bool(r0['flips_at_theta']['count'] == 0 and r0['criterion']['pass_'] and r0['rule_of_three']['upper_95_pct_bound'] == 3 / 24)
            res['tpost_override_per_run'] = bool(be0.TPOST == 5.0 and all((c[4] == TPOST_ALT) == (c[2] != H_ALT) for c in be0.calls))
            _, _, r1 = go(lambda key, tc, h, tp: 'unstable' if (key == hi['key'] and h == H_ALT and tc > th + 1e-9) else base_r(key))
            res['bound_violation_not_flip'] = bool(r1['flips_at_theta']['count'] == 0 and r1['bound_violations']['count'] == 1 and r1['criterion']['pass_'])
            _, _, r2 = go(lambda key, tc, h, tp: 'unstable' if (key == hi['key'] and h == H_ALT) else base_r(key))
            res['followup_theta_flip'] = bool(r2['flips_at_theta']['count'] == 1 and r2['flips_at_theta']['list'][0]['followup'] == 'unstable')
            _, _, r3 = go(lambda key, tc, h, tp: 'unstable' if (key == at['key'] and h == H_ALT) else base_r(key))
            res['flip_at_theta_trial'] = bool(r3['flips_at_theta']['count'] == 1 and r3['flips_at_theta']['list'][0]['followup'] is None)
            _, _, r4 = go(lambda key, tc, h, tp: 'fail' if (key == at['key'] and h == H_ALT) else base_r(key))
            res['inconclusive_fails_closed'] = bool(r4['inconclusive']['count'] == 1 and not r4['criterion']['pass_'])
            ud = uns[0]; _, _, r5 = go(lambda key, tc, h, tp: 'stable' if key == ud['key'] else base_r(key))
            res['unsafe_to_safe_flip'] = bool(any(f['direction'] == 'unsafe' and f['key'] == ud['key'] for f in r5['flips_at_theta']['list']))
        finally: G.update(old)
        # 4b) gerçek Backend çalışma zamanı korumaları (gen_core39 içe aktarılır; probe çağrılmaz)
        try:
            be_ = Backend(th); res['backend_runtime_guards_ok'] = bool(be_.TPOST == K['TPOST'] and 'TPOST' in be_.g.probe.__code__.co_names)
            res['backend_theta_mismatch_refused'] = _backend_dies(th + 0.01)
        except Exception as e: res['backend_runtime_guards_ok'] = False; res['backend_error'] = repr(e)[:200]
        # 5) çıkış klasörü korumaları
        out = os.path.join(rr, OUT_NAME)
        res['guard_name'] = check_out(os.path.join(rr, 'baska'), [], False) is not None
        res['guard_full_v1'] = check_out(os.path.join(rr, RUN_MAIN + '_x', OUT_NAME), [], False) is not None and check_out(os.path.join(rr, RUN_MAIN, OUT_NAME), [os.path.join(rr, RUN_MAIN)], False) is not None
        res['guard_on_kayit'] = check_out(os.path.join(root, 'on_kayit', OUT_NAME), [], False) is not None
        os.makedirs(out); open(os.path.join(out, 'x'), 'w').write('x')
        res['guard_nonempty'] = check_out(out, [], False) is not None and check_out(out, [], True) is not None      # dolu + manifest yok → resume da reddedilir
        open(os.path.join(out, 'manifest.json'), 'w').write('{}')
        res['guard_resume_ok'] = check_out(out, [], True) is None
        shutil.rmtree(out); res['guard_empty_ok'] = check_out(out, [], False) is None and check_out(out, [], True) is not None
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return dict(pass_=bool(all(res.values())), checks=res, failed=[k for k, v in res.items() if not v])

if __name__ == '__main__':
    if '--selftest' in sys.argv:
        r = selftest(); print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(0 if r['pass_'] else 1)
    main()
