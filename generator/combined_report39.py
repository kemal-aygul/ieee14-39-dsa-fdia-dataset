# IEEE39 ana + ek + birleşik rapor (EK60 bağlayıcılık kartı §2 "Rapor": ana, ek ve birleşik; tek rapor gate'i üçünü birlikte kapsar; en yakın eğitim–test α
# uzaklıkları; birleşik 120 grupta T8 ve bölme bazında sınıf sayıları). combined_report.py'nin (IEEE14) IEEE39 uyarlaması. TDS yok; koşu dosyalarını yalnız okar.
#   python combined_report39.py [--runs-root DIR]   → <runs-root>/ieee39_combined_v1/report.json
# Bölme bazında sınıf sayıları rapor kartının gereğidir; θ ve kurallar bu sayılara bakılarak değiştirilmez. Test bölmesinde yalnız SAYIM (n, güvensiz, belirsiz);
# AUC, azınlık payı, belirsizlik oranı gibi istatistikler yalnız eğitim ya da test dışı (test hariç) kayıtlarla.
import os, sys, json, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
def argval(name, default=None): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
ROOT = os.path.abspath(argval('--runs-root', os.path.join(PROJ, 'runs')))
RUNS = dict(main='ieee39_full_v1', ext='ieee39_full_v1_ext_297bb456')
OUT = os.path.join(ROOT, 'ieee39_combined_v1')
SPLITS = ('train', 'val', 'cal', 'test')
STAT = ('train', 'val', 'cal')
BAND_EXPECT = dict(train=24, val=6, cal=4, test=6)               # EK60 §2: bant başına 24 / 6 / 4 / 6 (toplam 72 / 18 / 12 / 18)
MAIN_SPLIT_SHA = '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17'
EXT_SPLIT_SHA = '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04'

def jload(run, name): return json.load(open(os.path.join(ROOT, run, name), encoding='utf-8'))
def sha(path): return hashlib.sha256(open(path, 'rb').read()).hexdigest()
def opt(run, name):
    p = os.path.join(ROOT, run, name); return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

def counts(ys):
    return dict(n=len(ys), unsafe=sum(y == 0 for y in ys), safe=sum(y == 1 for y in ys), undet=sum(y is None for y in ys))

def by_split(lab, key):
    return {s: counts([l[key] for l in lab if l['split'] == s]) for s in SPLITS}

def label_tables(lab, kappas):
    """Birincil (y_star_prim, y_star_prim_200) ve κ başına (y_star__κ, y_star_200__κ) bölme bazında sınıf sayıları (test için yalnız sayım)."""
    t = dict(primary=by_split(lab, 'y_star_prim'), primary_200=by_split(lab, 'y_star_prim_200'))
    t['by_kappa'] = {k: dict(y_star=by_split(lab, f'y_star__{k}'), y_star_200=by_split(lab, f'y_star_200__{k}')) for k in kappas}
    return t

def auc_slack(lab, pts):
    """Betimleyici: tek değişkenli ayırıcılık (slack P) — yalnız eğitim bölmesi; y_star_prim (0 = güvensiz)."""
    tr = [(pts[op]['slack_p'], l['y_star_prim'] == 0) for op, l in lab.items() if l['split'] == 'train' and l.get('y_star_prim') is not None]
    s = np.array([x for x, _ in tr]); yu = np.array([u for _, u in tr]); a, b = s[yu], s[~yu]
    return float(np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a])) if len(a) and len(b) else None

def alpha_gaps(groups):
    """Her test grubu için en yakın eğitim grubunun α uzaklığı (grup tasarımı; etiket içermez)."""
    tr = np.array([G['alpha'] for G in groups if G['split'] == 'train'])
    d = [float(np.abs(tr - G['alpha']).min()) for G in groups if G['split'] == 'test']
    return dict(n_test=len(d), min=min(d), median=float(np.median(d)), max=max(d), per_test=sorted(round(x, 6) for x in d))

def layout(pts):
    gp = {}
    for p in pts.values(): gp[int(p['group_id'])] = gp.get(int(p['group_id']), 0) + 1
    return dict(n_points=len(pts), n_groups=len(gp), groups_with_30=sum(v == 30 for v in gp.values()), groups_below_30=sorted(k for k, v in gp.items() if v < 30))

R, L, P, Gs = {}, {}, {}, {}
per_run = {}
for k, run in RUNS.items():
    rep = jload(run, 'report.json'); aud = jload(run, 'audit.json'); lab = jload(run, 'labels.json')
    pts = {p['op_id']: p for p in jload(run, 'points.json')['points']}; groups = jload(run, 'split_assignment.json')
    g1 = {op: l for op, l in lab.items() if l['G'] == 1}
    R[k], L[k], P[k], Gs[k] = rep, g1, pts, groups
    man = rep['manifest']; kids = man['kappa']
    tabs = label_tables(list(g1.values()), kids)
    pk_check = {}                                                # raporun κ başına eğitim sayıları etiket dosyasından yeniden hesaplanır
    for kid in kids:
        tr = [l[f'y_star__{kid}'] for l in g1.values() if l['split'] == 'train' and f'y_star__{kid}' in l]
        det = [y for y in tr if y is not None]
        pk_check[kid] = dict(n_train_labels=len(tr), n_train_report=rep['per_kappa'][kid]['n_train'],
                             unsafe_share_labels=(det.count(0) / len(det)) if det else None, unsafe_share_report=rep['per_kappa'][kid]['unsafe_share'],
                             match=bool(len(tr) == rep['per_kappa'][kid]['n_train'] and ((det.count(0) / len(det)) if det else None) == rep['per_kappa'][kid]['unsafe_share']))
    pd = opt(run, f"phase_done_{k}.json")
    per_run[k] = dict(run=run, generator_version=man['generator_version'], split_sha=man['split_sha'], split_sha_expected=MAIN_SPLIT_SHA if k == 'main' else EXT_SPLIT_SHA,
                      split_sha_ok=bool(man['split_sha'] == (MAIN_SPLIT_SHA if k == 'main' else EXT_SPLIT_SHA)),
                      tests_pass={t: v.get('pass_') for t, v in rep['tests'].items()}, criteria=rep.get('criteria'), primary_analysis=rep.get('primary_analysis'),
                      secondary_kappa=rep.get('secondary_kappa'), audit_raw_pass=aud['pass_'], n_tds=rep['n_tds'], crashes=rep.get('crashes'), n_points=rep['n_points'],
                      layout=layout(pts), a1=rep.get('a1'), a10=dict(n=rep['a10']['n'], settled=rep['a10']['settled']), a10_subset_row=rep.get('a10_subset_row'),
                      per_kappa={kid: {x: rep['per_kappa'][kid].get(x) for x in ('n_train', 'solver_undet', 'determined', 'unsafe_share', 'above_range', 'solver_ok', 'class_ok', 't15_incons', 'tds_per_search')}
                                 for kid in kids},
                      crit_gen_by_search={kid: rep['per_kappa'][kid].get('crit_gen_by_search') for kid in kids}, per_kappa_label_check=pk_check,
                      flat_rate=rep.get('flat_rate'), flat_rate_all_splits_report_only=rep.get('flat_rate_all_splits_report_only'), limiter_rate=rep.get('limiter_rate'),
                      solver_pattern=rep.get('solver_pattern'), t15={x: rep['tests']['T15'][x] for x in ('checks', 'inconsistencies', 'complete_searches', 'unresolved_fail')},
                      label_tables=tabs, auc_slackP_primary_train_descriptive=auc_slack(g1, pts), alpha_gaps=alpha_gaps(groups),
                      phase_done=None if pd is None else dict(success=pd.get('success'), criteria_failed=pd.get('criteria_failed'), solver_failed_in_sstar=pd.get('solver_failed_in_sstar'),
                                                              sha=sha(os.path.join(ROOT, run, f'phase_done_{k}.json'))),
                      file_sha=dict(report=sha(os.path.join(ROOT, run, 'report.json')), audit=sha(os.path.join(ROOT, run, 'audit.json')),
                                    labels=sha(os.path.join(ROOT, run, 'labels.json')), points=sha(os.path.join(ROOT, run, 'points.json'))))

# birleşik
m, e = R['main']['manifest'], R['ext']['manifest']
same = {f: m.get(f) == e.get(f) for f in ('gen_core39_sha', 'source_core_sha', 'case_sha', 'seed', 'feature_schema_sha', 'q_limit_source', 'freeze_sha', 'kappa', 's_star', 'theta', 'theta_s', 'xf')
        if f in m or f in e}
env_same = open(os.path.join(ROOT, RUNS['main'], 'env_pip_freeze.txt'), 'rb').read() == open(os.path.join(ROOT, RUNS['ext'], 'env_pip_freeze.txt'), 'rb').read()
allg = Gs['main'] + Gs['ext']; ids = [G['group_id'] for G in allg]
ops_overlap = sorted(set(L['main']) & set(L['ext']))
lab_c = list(L['main'].values()) + list(L['ext'].values()); pts_c = {**P['main'], **P['ext']}
kids = m['kappa']; tabs_c = label_tables(lab_c, kids); trp = tabs_c['primary']['train']
det_tr = trp['n'] - trp['undet']
minority_train = min(trp['unsafe'], trp['safe']) / max(det_tr, 1)
nt = [l for l in lab_c if l['split'] in STAT]
undet_primary = sum(l['y_star_prim'] is None for l in nt) / max(len(nt), 1)
by_band = {b: {s: sum(G['band'] == b and G['split'] == s for G in allg) for s in SPLITS} for b in sorted({G['band'] for G in allg})}
split_totals = {s: sum(G['split'] == s for G in allg) for s in SPLITS}
t8_ok = bool(len(set(ids)) == len(ids) == 120 and split_totals == dict(train=72, val=18, cal=12, test=18) and all(v == BAND_EXPECT for v in by_band.values()))
combined = dict(
    provenance_same=same, env_pip_freeze_same=env_same,
    t8=dict(pass_=t8_ok, n_groups=len(ids), disjoint=len(set(ids)) == len(ids), split_totals=split_totals, by_band=by_band, expected_per_band=BAND_EXPECT,
            ext_report_t8=R['ext']['tests']['T8'], main_report_t8=R['main']['tests']['T8']),
    op_id_overlap=len(ops_overlap), n_g1=len(lab_c), label_tables=tabs_c, minority_train_primary=minority_train, undet_rate_primary_nontest=undet_primary,
    auc_slackP_primary_train_descriptive=auc_slack({**L['main'], **L['ext']}, pts_c), alpha_gaps=alpha_gaps(allg), n_tds=R['main']['n_tds'] + R['ext']['n_tds'],
    s_star=m.get('s_star'), kappa_set=kids, layout=layout(pts_c),
    crit_gen_counts_by_kappa={kid: {c: int(sum((R[k]['per_kappa'][kid].get('crit_gen_by_search') or {}).get('counts', {}).get(c, 0) for k in RUNS))
                                    for c in sorted({c for k in RUNS for c in ((R[k]['per_kappa'][kid].get('crit_gen_by_search') or {}).get('counts', {}))})} for kid in kids},
    all_phase_done_success=bool(all((per_run[k]['phase_done'] or {}).get('success') is True for k in RUNS)),
    all_audits_pass=bool(all(per_run[k]['audit_raw_pass'] for k in RUNS)))
defs = {}
for rel in ('IEEE39_VERI_SOZLESMESI.md', 'VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md', 'IEEE39_EK60_BAGLAYICILIK_KARTI.md', 'ieee39_freeze.json'):
    p = os.path.join(PROJ, 'on_kayit', rel); defs[rel] = sha(p) if os.path.exists(p) else None
out = dict(note='EK60 kartı §2 Rapor: ana, ek, birleşik. Birincil analiz kümesi (dal a) birleşik 120 grup; kilit ortak gate PASS sonrası (sözleşme §8). Test bölmesinde yalnız sayım.',
           frozen_definitions={k: dict(path=f'on_kayit/{k}', sha=v) for k, v in defs.items()}, runs_root=ROOT,
           script_sha=sha(os.path.abspath(__file__)), main=per_run['main'], ext=per_run['ext'], combined=combined)
os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'report.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=lambda o: o.tolist() if isinstance(o, np.ndarray) else (int(o) if isinstance(o, np.integer) else float(o) if isinstance(o, np.floating) else str(o)))
print(json.dumps(dict(main_primary=per_run['main']['primary_analysis'], ext_primary=per_run['ext']['primary_analysis'],
                      audits=(per_run['main']['audit_raw_pass'], per_run['ext']['audit_raw_pass']), combined_t8=combined['t8']['pass_'], overlap=combined['op_id_overlap'],
                      same=same, env=env_same, minority_train_primary=round(minority_train, 4), undet_primary=undet_primary, gaps_median=combined['alpha_gaps']['median']), ensure_ascii=False))
