# IEEE39 T14 raporu (v1.3 §12 T14; IEEE39 v0.2 §10.2 "κ × bölme bazında, birincil etiket için de"; v0.2:28,30 "Yapı aynen").
# TDS yok; koşu dosyalarını yalnız okur; mevcut hiçbir dosyayı değiştirmez. combined_report39.py'ye dokunmaz (B1 kapısı seçenek b: ayrı, kapılı betik).
#   python t14_report39.py [--runs-root DIR] [--ext-run ieee39_full_v1_ext_<sürüm8>] [--out DOSYA] [--overwrite]   → <runs-root>/ieee39_combined_v1/t14.json
#   python t14_report39.py --selftest                                                                                (sentetik satırlarla; koşu dosyası gerekmez)
# Rapor amaçlıdır (v1.3 §12.1; v0.2:244), karar girmez. TEST HİJYENİ: test bölmesinde yalnız SAYIM (n, güvensiz, güvenli, belirsiz, çözücü hatası sayısı, retry_bounds,
# retry_bound_labels); oran yok. Oranlar yalnız train/val/cal. Test hücresi, hesaplandıktan sonra TEST_KEYS dışındaki her alandan arındırılır (yapısal koruma).
# Birim: kayıt (op_id) başına bir κ araması (anahtar 'op|κ'); S4 + S5 bindirmesi (full39.py own_C/satır 765-767). Kapsam: G == 1 (etiketli nüfus; combined_report39.py g1 ile aynı).
# G == 0 (N-1 alt kümesi, 50 nokta) ayrı bölümde (IEEE14 full.py:333-335 tüm aramaları sayar; burada etiketli nüfustan ayrı tutulur).
import os, sys, json, hashlib, re, glob, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
def die(m): sys.exit(f'DURDU (fail-closed): {m}')
def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

# ---- dondurulmuş tanımlar (gen_core39.py satır 41: THETA = 0.250; kappa_label/crit_fail/system_label/primary_label satır ~338-380 birebir)
THETA = 0.250
SPLITS = ('train', 'val', 'cal', 'test'); STAT = ('train', 'val', 'cal')
MAIN_SPLIT_SHA = '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17'      # on_kayit/split_assignment_ieee39.json
EXT_SPLIT_SHA = '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04'       # on_kayit/split_assignment_ieee39_ext.json
GUARDED_INPUTS = ('s4_cct.jsonl', 's5_refine.jsonl', 'points.json', 'split_assignment.json', 'labels.json')   # phase_done_<k>.json files{} ile SHA eşitliği zorunlu
# test hücresinin alanları (yalnız sayım; v1.3 §13.2, AGENTS.md test hijyeni)
TEST_KEYS = ('n', 'unsafe', 'safe', 'undetermined', 'crit_fail', 'retry_bounds', 'retry_bound_labels')
ADDITIVE = ('n', 'unsafe', 'safe', 'undetermined', 'had_fail', 'crit_fail', 'crit_fail_blocks_label', 'retry_bounds', 'retry_bound_labels', 'retry_any_label_ieee14_def', 'incompatible')

def q_us(t): return None if t is None else round(t * 1e6)

def kappa_label(c, theta=THETA):
    """1 güvenli, 0 güvensiz, None belirsiz (gen_core39.kappa_label)."""
    if c['cct_lo'] is not None and q_us(c['cct_lo']) >= q_us(theta): return 1
    if c['cct_hi'] is not None and q_us(c['cct_hi']) <= q_us(theta): return 0
    return None

def system_label(ys):
    if any(y == 0 for y in ys): return 0
    if all(y == 1 for y in ys): return 1
    return None

def crit_fail(c, theta=THETA):
    """Çözücü kaynaklı belirsizlik: fail_none ya da θ'yı belirleyemeyen fail_partial (gen_core39.crit_fail)."""
    return c['cct_status'] == 'fail_none' or (c['cct_status'] == 'fail_partial' and kappa_label(c, theta) is None)

def retry_bound_flags(c):
    """(lo_retry, hi_retry): sınırı veren sonuçlu deneme yeniden-deneme turundan (attempt > 0) mu geliyor? gen_core39.py:40 RETRY, probe_retry: attempt alanı.
    Ölçüt full.py:306-312 retry_bound ile aynı: attempt>0 ve res stable/unstable ve tc == round(sınır, 6)."""
    lo_r = hi_r = False
    for q in c['cct_probes']:
        if q.get('attempt', 0) > 0:
            if q['res'] == 'stable' and c['cct_lo'] is not None and round(c['cct_lo'], 6) == q['tc']: lo_r = True
            if q['res'] == 'unstable' and c['cct_hi'] is not None and round(c['cct_hi'], 6) == q['tc']: hi_r = True
    return lo_r, hi_r

def retry_label_decided(c, y):
    """θ'daki belirli etiketi veren sınır yeniden denemeden mi? y=1 ⇒ cct_lo, y=0 ⇒ cct_hi belirler (kappa_label)."""
    if y is None: return False
    lo_r, hi_r = retry_bound_flags(c)
    return lo_r if y == 1 else hi_r

# ---- hücre
def empty_cell(): return dict(n=0, unsafe=0, safe=0, undetermined=0, cct_status={}, had_fail=0, crit_fail=0, crit_fail_blocks_label=0, retry_bounds=0, retry_bound_labels=0, retry_any_label_ieee14_def=0, incompatible=0)

def add_label(cell, y):
    cell['n'] += 1
    if y == 0: cell['unsafe'] += 1
    elif y == 1: cell['safe'] += 1
    else: cell['undetermined'] += 1

def finalize(cell, split):
    """Oranlar yalnız train/val/cal; test yalnız TEST_KEYS."""
    if split == 'test': return {k: cell[k] for k in TEST_KEYS}
    n = cell['n']; det = cell['unsafe'] + cell['safe']
    cell = dict(cell, cct_status=dict(sorted(cell['cct_status'].items())))
    cell['class_ratio_unsafe_of_determined'] = cell['unsafe'] / det if det else None
    cell['class_ratio_unsafe_of_n'] = cell['unsafe'] / n if n else None
    cell['class_ratio_safe_of_n'] = cell['safe'] / n if n else None
    cell['undetermined_ratio'] = cell['undetermined'] / n if n else None
    cell['solver_fail_ratio'] = cell['crit_fail'] / n if n else None
    cell['had_fail_ratio'] = cell['had_fail'] / n if n else None
    return cell

def kappa_cells(rows, kid, with_labels=True):
    """rows: [(split, {kid: arama ya da None(uyumsuz)})]. κ başına bölme hücreleri."""
    cells = {s: empty_cell() for s in SPLITS}
    for split, cs in rows:
        c = cs.get(kid); cell = cells[split]
        if c is None: cell['incompatible'] += 1; continue
        y = kappa_label(c); add_label(cell, y)
        cell['cct_status'][c['cct_status']] = cell['cct_status'].get(c['cct_status'], 0) + 1
        cell['had_fail'] += bool(c['had_fail']); cf = crit_fail(c); cell['crit_fail'] += cf
        cell['crit_fail_blocks_label'] += bool(cf and y is None)
        lo_r, hi_r = retry_bound_flags(c); cell['retry_bounds'] += int(lo_r) + int(hi_r)
        cell['retry_bound_labels'] += bool(retry_label_decided(c, y))
        cell['retry_any_label_ieee14_def'] += bool((lo_r or hi_r) and y is not None)         # IEEE14 full.py:335 tanımı (gevşek): aramada herhangi bir yeniden-deneme sınırı VE belirli etiket
    return {s: finalize(cells[s], s) for s in SPLITS}

def primary_cells(rows, s_star):
    """Birincil etiket (yalnız S* κ'ları): n, sınıf sayıları y_star_prim üzerinden. cct_status: S* aramaları üzerinden (n × |S*| arama). had_fail/crit_fail: S*'ta en az bir κ'da olan nokta sayısı.
    retry_bounds: S* aramalarındaki toplam sınır sayısı. retry_bound_labels: birincil etiketi belirleyen κ'lardan (y=0: güvensiz κ'lar, y=1: tüm κ'lar) en az birinin belirleyici sınırı yeniden denemeden."""
    cells = {s: empty_cell() for s in SPLITS}
    for split, cs in rows:
        cell = cells[split]
        if any(cs.get(k) is None for k in s_star): add_label(cell, None); cell['incompatible'] += 1; continue      # prim_incompatible (full39.py:1401)
        ks = {k: cs[k] for k in s_star}; yk = {k: kappa_label(c) for k, c in ks.items()}; y = system_label(list(yk.values())); add_label(cell, y)
        for c in ks.values():
            cell['cct_status'][c['cct_status']] = cell['cct_status'].get(c['cct_status'], 0) + 1
            lo_r, hi_r = retry_bound_flags(c); cell['retry_bounds'] += int(lo_r) + int(hi_r)
        cell['had_fail'] += any(c['had_fail'] for c in ks.values())
        cf = any(crit_fail(c) for c in ks.values()); cell['crit_fail'] += cf; cell['crit_fail_blocks_label'] += bool(cf and y is None)
        if y is not None:
            deciding = [c for k, c in ks.items() if yk[k] == y] if y == 0 else list(ks.values())
            cell['retry_bound_labels'] += any(retry_label_decided(c, y) for c in deciding)
            cell['retry_any_label_ieee14_def'] += any(sum(retry_bound_flags(c)) for c in ks.values())
    return {s: finalize(cells[s], s) for s in SPLITS}

def add_cells(a, b):
    """a + b, yalnız ADDITIVE alanlar (+ cct_status sözlüğü). Test hücresinde yalnız mevcut alanlar."""
    out = {k: a[k] + b[k] for k in ADDITIVE if k in a and k in b}
    if 'cct_status' in a and 'cct_status' in b:
        out['cct_status'] = {s: a['cct_status'].get(s, 0) + b['cct_status'].get(s, 0) for s in sorted(set(a['cct_status']) | set(b['cct_status']))}
    return out

def check_equal(comb, summed, where):
    for s in SPLITS:
        for k, v in summed[s].items():
            if comb[s].get(k) != v: die(f'birleşik ≠ ana + ek: {where}/{s}/{k}: birleşik {comb[s].get(k)!r}, ana+ek {v!r}')

def check_additive(comb, main, ext, where):
    check_equal(comb, {s: add_cells(main[s], ext[s]) for s in SPLITS}, where)

# ---- girdi
def load_run(root, run, kind, freeze, onk):
    d = os.path.join(root, run)
    if not os.path.isdir(d): die(f'koşu klasörü yok: {d}')
    pd_path = os.path.join(d, f'phase_done_{kind}.json')
    if not os.path.exists(pd_path): die(f'phase_done_{kind}.json yok: {d}')
    pd = json.load(open(pd_path, encoding='utf-8')); files = pd.get('files')
    if not isinstance(files, dict): die(f'{pd_path}: files{{}} yok')
    shas = {}
    for name in GUARDED_INPUTS:
        p = os.path.join(d, name)
        if not os.path.exists(p): die(f'girdi yok: {p}')
        shas[name] = sha(p)
        if files.get(name) != shas[name]: die(f'{run}/{name} SHA {shas[name]} ≠ phase_done_{kind}.json files kaydı {files.get(name)}')
    want_split = MAIN_SPLIT_SHA if kind == 'main' else EXT_SPLIT_SHA
    onk_split = sha(os.path.join(onk, 'split_assignment_ieee39.json' if kind == 'main' else 'split_assignment_ieee39_ext.json'))
    if not (shas['split_assignment.json'] == want_split == onk_split): die(f'{run}: split_assignment SHA {shas["split_assignment.json"]}, sabit {want_split}, on_kayit {onk_split} eşit değil')
    man = json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8'))
    if man.get('kappa') != freeze['kappa_set']: die(f'{run}: manifest κ {man.get("kappa")} ≠ dondurulmuş {freeze["kappa_set"]}')
    if man.get('s_star') is not None and sorted(man['s_star']) != sorted(freeze['S_star']): die(f'{run}: manifest S* {man["s_star"]} ≠ dondurulmuş {freeze["S_star"]}')
    if man.get('theta') is not None and abs(float(man['theta']) - THETA) > 1e-12: die(f'{run}: manifest θ {man["theta"]} ≠ {THETA}')
    groups = json.load(open(os.path.join(d, 'split_assignment.json'), encoding='utf-8')); gsplit = {int(G['group_id']): G['split'] for G in groups}
    if len(gsplit) != len(groups): die(f'{run}: split_assignment yinelenen group_id')
    pts = {p['op_id']: dict(G=p['G'], group_id=int(p['group_id']), split=p['split']) for p in json.load(open(os.path.join(d, 'points.json'), encoding='utf-8'))['points']}
    for op, p in pts.items():
        if gsplit.get(p['group_id']) != p['split']: die(f'{run}: {op} bölmesi points.json {p["split"]} ≠ split_assignment {gsplit.get(p["group_id"])}')
        p['split'] = gsplit[p['group_id']]                                                  # bölme kaynağı: split_assignment.json
    C = {}
    for line in open(os.path.join(d, 's4_cct.jsonl'), encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            if r['key'] in C: die(f'{run}: s4_cct yinelenen anahtar {r["key"]}')
            C[r['key']] = r
    for line in open(os.path.join(d, 's5_refine.jsonl'), encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            if r['key'] not in C: die(f'{run}: s5_refine anahtarı s4_cct\'de yok: {r["key"]}')
            C[r['key']] = r                                                                  # S5 bindirmesi (full39.py:765-767)
    return dict(dir=d, pd=pd, shas=shas, man=man, pts=pts, C=C, groups=groups, labels=json.load(open(os.path.join(d, 'labels.json'), encoding='utf-8')), pd_sha=sha(pd_path))

def build_rows(run, kids):
    """G==1: her κ araması şart. G==0: eksik κ = uyumsuz (None). Döner: (rows1, rows0) = [(split, {κ: arama|None})]."""
    by_op = {}
    for key, c in run['C'].items():
        op, kid = key.split('|')[:2]
        if op not in run['pts']: die(f'{run["dir"]}: arama anahtarı {key} points.json\'da yok')
        if c['kappa'] != kid: die(f'{key}: kappa alanı {c["kappa"]} ≠ anahtar')
        by_op.setdefault(op, {})[kid] = c
    r1, r0, ops1 = [], [], []
    for op, p in run['pts'].items():
        cs = {k: by_op.get(op, {}).get(k) for k in kids}
        if p['G'] == 1:
            if any(v is None for v in cs.values()): die(f'{run["dir"]}: G=1 {op} için eksik κ araması')
            r1.append((p['split'], cs)); ops1.append(op)
        elif any(v is not None for v in cs.values()): r0.append((p['split'], cs))
    return r1, r0, ops1

def verify_against_labels(run, rows1, ops1, kids, s_star, where):
    """Yeniden hesaplanan etiket/durum, labels.json ile birebir (yalnız eşleşme; test değerleri raporlanmaz)."""
    bad = 0
    for (split, cs), op in zip(rows1, ops1):
        L = run['labels'][op]
        for k in kids:
            c = cs[k]
            if (kappa_label(c), c['cct_status'], bool(c['had_fail'])) != (L[f'y_star__{k}'], L[f'cct_status__{k}'], bool(L[f'had_fail__{k}'])): bad += 1
        if system_label([kappa_label(cs[k]) for k in s_star]) != L['y_star_prim']: bad += 1
    if bad: die(f'{where}: labels.json ile {bad} uyuşmazlık (etiket/durum/had_fail)')

def compare_report(cells_k, cells_p, lt, where):
    """combined_v1/report.json label_tables ile: train/val/cal tam (n, unsafe, safe, undet); test yalnız n."""
    def cmp(cell, ref, w):
        for s in SPLITS:
            pairs = [('n', 'n')] if s == 'test' else [('n', 'n'), ('unsafe', 'unsafe'), ('safe', 'safe'), ('undetermined', 'undet')]
            for a, b in pairs:
                if cell[s][a] != ref[s][b]: die(f'{where}/{w}/{s}/{a}: t14 {cell[s][a]} ≠ report.json {ref[s][b]}')
    cmp(cells_p, lt['primary'], 'primary')
    for k, cell in cells_k.items(): cmp(cell, lt['by_kappa'][k]['y_star'], k)

# ---- ana akış
def compute(runs, kids, s_star):
    """runs: {ad: load_run çıktısı}. Döner: {ad|combined: {by_kappa, primary, n_minus1_subset_g0_by_kappa}} (+ satırlar doğrulanır)."""
    res = {}; pool1, pool0 = [], []
    for name, run in runs.items():
        r1, r0, ops1 = build_rows(run, kids)
        verify_against_labels(run, r1, ops1, kids, s_star, name)
        res[name] = dict(by_kappa={k: kappa_cells(r1, k) for k in kids}, primary=primary_cells(r1, s_star), n_minus1_subset_g0_by_kappa={k: kappa_cells(r0, k) for k in kids})
        pool1 += r1; pool0 += r0
    if len(runs) > 1:
        res['combined'] = dict(by_kappa={k: kappa_cells(pool1, k) for k in kids}, primary=primary_cells(pool1, s_star), n_minus1_subset_g0_by_kappa={k: kappa_cells(pool0, k) for k in kids})
        parts = [res[n] for n in runs]
        def total(get):
            acc = get(parts[0])
            for p in parts[1:]: acc = {s: add_cells(acc[s], get(p)[s]) for s in SPLITS}
            return acc
        for sec in ('by_kappa', 'n_minus1_subset_g0_by_kappa'):
            for k in kids: check_equal(res['combined'][sec][k], total(lambda p: p[sec][k]), f'{sec}/{k}')
        check_equal(res['combined']['primary'], total(lambda p: p['primary']), 'primary')
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--runs-root', default=os.path.join(PROJ, 'runs')); ap.add_argument('--ext-run'); ap.add_argument('--out')
    ap.add_argument('--overwrite', action='store_true'); ap.add_argument('--selftest', action='store_true'); a = ap.parse_args()
    if a.selftest: return selftest()
    root = os.path.abspath(a.runs_root); onk = os.path.join(PROJ, 'on_kayit')
    out_path = os.path.abspath(a.out) if a.out else os.path.join(root, 'ieee39_combined_v1', 't14.json')
    if os.path.exists(out_path) and not a.overwrite: die(f'{out_path} var; üzerine yazmak için --overwrite')
    ext = a.ext_run
    if ext is None:
        c = sorted(os.path.basename(x) for x in glob.glob(os.path.join(root, 'ieee39_full_v1_ext_*')) if re.fullmatch(r'ieee39_full_v1_ext_[0-9a-f]{8}', os.path.basename(x)) and os.path.isdir(x))
        if len(c) != 1: die(f'ek koşu klasörü belirsiz ({c}); --ext-run verin')
        ext = c[0]
    if not re.fullmatch(r'ieee39_full_v1_ext_[0-9a-f]{8}', ext): die(f'ek koşu adı beklenen biçimde değil: {ext}')
    freeze_path = os.path.join(onk, 'ieee39_freeze.json'); freeze = json.load(open(freeze_path, encoding='utf-8'))
    kids = list(freeze['kappa_set']); s_star = list(freeze['S_star'])
    if 'Line_30@25' in kids or freeze.get('excluded_kappa') != ['Line_30@25']: die('dondurma kaydı beklenen κ kümesini vermiyor')
    runs = dict(main=load_run(root, 'ieee39_full_v1', 'main', freeze, onk), ext=load_run(root, ext, 'ext', freeze, onk))
    gm = {G['group_id'] for G in runs['main']['groups']}; ge = {G['group_id'] for G in runs['ext']['groups']}
    if gm & ge or len(gm | ge) != 120: die(f'ana/ek group_id ayrık değil ya da toplam 120 değil ({len(gm)}, {len(ge)}, kesişim {len(gm & ge)})')
    if set(runs['main']['pts']) & set(runs['ext']['pts']): die('ana/ek op_id kesişimi var')
    res = compute(runs, kids, s_star)
    rep_path = os.path.join(root, 'ieee39_combined_v1', 'report.json')
    if not os.path.exists(rep_path): die(f'combined_v1/report.json yok: {rep_path}')
    rep = json.load(open(rep_path, encoding='utf-8'))
    for name, lt in (('main', rep['main']['label_tables']), ('ext', rep['ext']['label_tables']), ('combined', rep['combined']['label_tables'])):
        compare_report(res[name]['by_kappa'], res[name]['primary'], lt, name)
    defs = {}
    for rel in ('VERI_URETIMI_TANIMLARI_v1.3.md', 'VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md', 'IEEE39_VERI_SOZLESMESI.md', 'IEEE39_EK60_BAGLAYICILIK_KARTI.md', 'ieee39_freeze.json',
                'split_assignment_ieee39.json', 'split_assignment_ieee39_ext.json'):
        p = os.path.join(onk, rel); defs[rel] = dict(path=f'on_kayit/{rel}', sha=sha(p) if os.path.exists(p) else None)
    out = dict(
        manifest=dict(script_sha=sha(os.path.abspath(__file__)), runs_root=root, theta=THETA, kappa_set=kids, s_star=s_star, excluded_kappa=freeze['excluded_kappa'],
                      runs=dict(main='ieee39_full_v1', ext=ext),
                      input_file_sha={n: dict(files=r['shas'], phase_done_sha=r['pd_sha'], phase_done_files_equal=True) for n, r in runs.items()},
                      combined_v1_report_json_sha=sha(rep_path), frozen_definitions=defs),
        checks=dict(input_sha_equals_phase_done=True, split_sha_equals_onkayit=True, labels_json_recomputed_match=True, combined_equals_main_plus_ext=True,
                    class_counts_equal_combined_v1_report_nontest_and_n_test=True, scope='G==1 etiketli nüfus; G==0 (N-1 alt kümesi) ayrı bölümde'),
        definitions=dict(
            n='bölmede G=1 nokta sayısı (κ başına bir arama; birincil için nokta)',
            class_counts='kappa_label / system_label (gen_core39.py); θ = 0.250; S* = ' + '+'.join(s_star),
            solver_fail='crit_fail (gen_core39.py): fail_none ya da θ\'yı belirleyemeyen fail_partial; birincilde S*\'ta en az bir κ\'da',
            crit_fail_blocks_label='crit_fail ve etiket belirsiz',
            retry_bounds='cct_lo/cct_hi sınırı, deneme alanı attempt>0 olan (RETRY gen_core39.py:40) ve sonucu sınırı veren denemeden geliyor (full.py:306-312)',
            retry_bound_labels='θ\'daki belirli etiketi veren sınır (y=1: cct_lo, y=0: cct_hi) yeniden denemeden; birincilde belirleyen κ\'lardan en az biri',
            retry_any_label_ieee14_def='gevşek (IEEE14 full.py:335): aramada herhangi bir yeniden-deneme sınırı VE belirli etiket',
            ratios='yalnız train/val/cal: class_ratio_unsafe_of_determined = güvensiz/(güvensiz+güvenli); *_of_n = /n; undetermined_ratio = belirsiz/n; solver_fail_ratio = crit_fail/n',
            test_cell='yalnız ' + ', '.join(TEST_KEYS)),
        notes=['rapor amaçlıdır (v1.3 §12.1; v0.2:244), karar girmez',
               'settled A10 ek koşu 19/20 (g117_d1_n14, N-1 Line_31, finished=True; sözleşme §4.1(2) yalnız rapor)',
               'Line_30@25 dondurulmuş κ dışında, raporlanmaz'],
        main=res['main'], ext=res['ext'], combined=res['combined'])
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(out, open(out_path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(json.dumps(dict(out=out_path, out_sha=sha(out_path), script_sha=out['manifest']['script_sha']), ensure_ascii=False))
    for k in kids:
        for s in STAT:
            c = res['combined']['by_kappa'][k][s]
            print(f'{k:10s} {s:5s} n={c["n"]} unsafe={c["unsafe"]} safe={c["safe"]} undet={c["undetermined"]} crit_fail={c["crit_fail"]} retry_bounds={c["retry_bounds"]} retry_labels={c["retry_bound_labels"]} unsafe/det={c["class_ratio_unsafe_of_determined"]:.4f} undet_r={c["undetermined_ratio"]:.4f} fail_r={c["solver_fail_ratio"]:.4f}')
        print(f'{k:10s} test  {res["combined"]["by_kappa"][k]["test"]}')

# ---- selftest (sentetik; TDS ve koşu dosyası yok)
def _pr(tc, res, attempt=0): return dict(tc=tc, res=res, attempt=attempt)
def _srch(kid, status, lo, hi, probes, had_fail=False): return dict(kappa=kid, cct_status=status, cct_lo=lo, cct_hi=hi, had_fail=had_fail, cct_probes=probes)

def _ieee14_retry_bound(c):                                   # full.py:306-312 birebir kopya (karşılaştırma için)
    b = []
    for q in c['cct_probes']:
        if q.get('attempt', 0) > 0 and q['res'] in ('stable', 'unstable'):
            if (q['res'] == 'stable' and c['cct_lo'] is not None and round(c['cct_lo'], 6) == q['tc']) or (q['res'] == 'unstable' and c['cct_hi'] is not None and round(c['cct_hi'], 6) == q['tc']): b.append(q['tc'])
    return b

def selftest():
    A, B = 'Line_4@2', 'Line_17@10'
    s_safe = _srch(A, 'ok', 0.30, 0.3025, [_pr(0.30, 'stable'), _pr(0.3025, 'unstable')])                                       # y=1, retry yok
    s_safe_r = _srch(A, 'ok', 0.30, 0.3025, [_pr(0.30, 'fail'), _pr(0.30, 'stable', 1), _pr(0.3025, 'unstable')])               # y=1, lo yeniden denemeden
    s_uns_r = _srch(A, 'ok', 0.2, 0.205, [_pr(0.2, 'stable'), _pr(0.205, 'fail'), _pr(0.205, 'fail', 1), _pr(0.205, 'unstable', 2)])  # y=0, hi yeniden denemeden
    s_hi_only_r = _srch(A, 'ok', 0.30, 0.3025, [_pr(0.30, 'stable'), _pr(0.3025, 'fail'), _pr(0.3025, 'unstable', 1)])         # y=1 (hi retry etiketi belirlemez)
    s_fp_undet = _srch(A, 'fail_partial', 0.20, 0.30, [_pr(0.2, 'stable'), _pr(0.3, 'unstable')], had_fail=True)                  # θ=0.25 içinde, belirsiz ⇒ crit_fail
    s_fp_det = _srch(A, 'fail_partial', 0.26, 0.40, [_pr(0.26, 'stable'), _pr(0.4, 'unstable')], had_fail=True)                   # y=1 belirli, crit_fail değil
    s_none = _srch(A, 'fail_none', None, None, [_pr(0.02, 'fail'), _pr(0.02, 'fail', 1), _pr(0.02, 'fail', 2)], had_fail=True)    # crit_fail, belirsiz
    for c in (s_safe, s_safe_r, s_uns_r, s_hi_only_r, s_fp_undet, s_fp_det, s_none):
        assert sum(retry_bound_flags(c)) == len(_ieee14_retry_bound(c)), c
    assert [kappa_label(c) for c in (s_safe, s_safe_r, s_uns_r, s_hi_only_r, s_fp_undet, s_fp_det, s_none)] == [1, 1, 0, 1, None, 1, None]
    assert [crit_fail(c) for c in (s_fp_undet, s_fp_det, s_none, s_safe)] == [True, False, True, False]
    assert retry_bound_flags(s_safe_r) == (True, False) and retry_bound_flags(s_uns_r) == (False, True) and retry_bound_flags(s_hi_only_r) == (False, True)
    assert retry_label_decided(s_safe_r, 1) and retry_label_decided(s_uns_r, 0) and not retry_label_decided(s_hi_only_r, 1) and not retry_label_decided(s_none, None)
    # satırlar: A her aramayla, B sabit güvenli; train 3, test 2, G0 yok
    def B_(c=None): return _srch(B, 'ok', 0.30, 0.3025, [_pr(0.30, 'stable'), _pr(0.3025, 'unstable')])
    rows_main = [('train', {A: s_safe_r, B: B_()}), ('train', {A: s_uns_r, B: B_()}), ('train', {A: s_fp_undet, B: B_()}), ('test', {A: s_none, B: B_()}), ('test', {A: s_hi_only_r, B: B_()})]
    rows_ext = [('val', {A: s_fp_det, B: B_()}), ('test', {A: s_uns_r, B: None})]                                                  # B None: uyumsuz ⇒ birincil belirsiz
    ca = kappa_cells(rows_main, A); tr = ca['train']
    assert (tr['n'], tr['unsafe'], tr['safe'], tr['undetermined'], tr['crit_fail'], tr['retry_bounds'], tr['retry_bound_labels'], tr['had_fail']) == (3, 1, 1, 1, 1, 2, 2, 1), tr
    assert tr['cct_status'] == {'fail_partial': 1, 'ok': 2} and abs(tr['solver_fail_ratio'] - 1 / 3) < 1e-12 and tr['class_ratio_unsafe_of_determined'] == 0.5 and abs(tr['undetermined_ratio'] - 1 / 3) < 1e-12
    assert tr['retry_any_label_ieee14_def'] == 2 and tr['crit_fail_blocks_label'] == 1
    te = ca['test']                                                                                                              # test: yalnız sayım, oran/durum yok
    assert set(te) == set(TEST_KEYS) and te == dict(n=2, unsafe=0, safe=1, undetermined=1, crit_fail=1, retry_bounds=1, retry_bound_labels=0), te
    for c in (kappa_cells(rows_main, B), primary_cells(rows_main, [A, B]), primary_cells(rows_ext, [A, B])): assert set(c['test']) == set(TEST_KEYS), c['test']
    pm = primary_cells(rows_main, [A, B])['train']                  # y: A=1,B=1→1 ; A=0→0 ; A=None,B=1→None
    assert (pm['n'], pm['safe'], pm['unsafe'], pm['undetermined'], pm['crit_fail'], pm['crit_fail_blocks_label'], pm['retry_bound_labels'], pm['retry_bounds']) == (3, 1, 1, 1, 1, 1, 2, 2), pm
    pe = primary_cells(rows_ext, [A, B]); assert pe['test']['undetermined'] == 1 and pe['val']['safe'] == 1
    comb = kappa_cells(rows_main + rows_ext, A)
    for s in SPLITS:
        want = add_cells(kappa_cells(rows_main, A)[s], kappa_cells(rows_ext, A)[s])
        for k, v in want.items(): assert comb[s][k] == v, (s, k)
    check_additive(comb, kappa_cells(rows_main, A), kappa_cells(rows_ext, A), 'selftest')
    bad = dict(comb); bad['train'] = dict(comb['train'], n=comb['train']['n'] + 1)
    try: check_additive(bad, kappa_cells(rows_main, A), kappa_cells(rows_ext, A), 'selftest'); raise AssertionError('uyuşmazlık yakalanmadı')
    except SystemExit: pass
    # G=0 olmayan satırda uyumsuz B sayılır
    assert kappa_cells(rows_ext, B)['test'] == dict(n=0, unsafe=0, safe=0, undetermined=0, crit_fail=0, retry_bounds=0, retry_bound_labels=0)
    assert kappa_cells(rows_ext, B)['val']['n'] == 1
    print('SELFTEST GEÇTİ')

if __name__ == '__main__': main()
