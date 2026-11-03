# IEEE14 ana + ek + birleşik rapor (v1.3 §13.3 "Rapor" satırı; ortak gate denetimi için). TDS yok; koşu dosyalarını yalnız okur.
#   python combined_report.py  → runs/combined_v1/report.json
# Bölme bazında sınıf sayıları §13.2 rapor kartının gereğidir; θ ve kurallar bu sayılara bakılarak değiştirilmez.
import os, sys, json, hashlib
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs')
RUNS = dict(main='full_v1', ext='full_v1_ext_1342feda')
OUT = os.path.join(ROOT, 'combined_v1')
SPLITS = ('train', 'val', 'cal', 'test')

def jload(run, name): return json.load(open(os.path.join(ROOT, run, name), encoding='utf-8'))
def sha(path): return hashlib.sha256(open(path, 'rb').read()).hexdigest()

def by_split(lab):
    out = {}
    for s in SPLITS:
        ys = [l['y_star'] for l in lab if l['split'] == s]; ys2 = [l['y_star_200'] for l in lab if l['split'] == s]
        out[s] = dict(n=len(ys), unsafe=ys.count(0), undet=ys.count(None), unsafe_200=ys2.count(0), undet_200=ys2.count(None))
    return out

def auc_slack(lab, pts):                             # §6.4 tek değişkenli ayırıcılık (slack P), yalnız eğitim bölmesi
    tr = [(pts[op]['slack_p'], l['y_star'] == 0) for op, l in lab.items() if l['split'] == 'train' and l['y_star'] is not None]
    s = np.array([x for x, _ in tr]); yu = np.array([u for _, u in tr]); a, b = s[yu], s[~yu]
    return float(np.mean([(x > b).mean() + 0.5 * (x == b).mean() for x in a])) if len(a) and len(b) else None

def alpha_gaps(groups):                              # her test grubu için en yakın eğitim grubunun α uzaklığı
    tr = np.array([G['alpha'] for G in groups if G['split'] == 'train'])
    d = [float(np.abs(tr - G['alpha']).min()) for G in groups if G['split'] == 'test']
    return dict(n_test=len(d), min=min(d), median=float(np.median(d)), max=max(d), per_test=sorted(round(x, 6) for x in d))

R, L, P, Gs = {}, {}, {}, {}
per_run = {}
for k, run in RUNS.items():
    rep = jload(run, 'report.json'); aud = jload(run, 'audit.json'); lab = jload(run, 'labels.json')
    pts = {p['op_id']: p for p in jload(run, 'points.json')['points']}; groups = jload(run, 'split_assignment.json')
    g1 = {op: l for op, l in lab.items() if l['G'] == 1}
    R[k], L[k], P[k], Gs[k] = rep, g1, pts, groups
    bs = by_split(g1.values())
    assert bs == rep['tests']['T14']['report']['by_split'], f'{k}: by_split rapordan farklı'
    per_run[k] = dict(run=run, generator_version=rep['manifest']['generator_version'], split_sha=rep['manifest']['split_sha'],
                      success=rep['success'], criteria=rep['criteria'], criteria_except_minority=rep.get('criteria_except_minority'),
                      audit_raw_pass=aud['pass_'], n_tds=rep['n_tds'], n_points=rep['n_points'], a1=rep['a1'],
                      a10=dict(n=rep['a10']['n'], settled=rep['a10']['settled']), crit_gen_unstable=rep['crit_gen_unstable'],
                      limiter_rate=rep['limiter_rate'], t14=rep['tests']['T14']['report'], t15={x: rep['tests']['T15'][x] for x in ('checks', 'inconsistencies', 'complete_searches', 'unresolved_fail')},
                      b2_train_auc_slackP=rep['b2_train_auc_slackP'], b2_recomputed=auc_slack(g1, pts), alpha_gaps=alpha_gaps(groups),
                      tests_pass={t: v.get('pass_') for t, v in rep['tests'].items()})

# birleşik
m, e = R['main']['manifest'], R['ext']['manifest']
same = {f: m[f] == e[f] for f in ('gen_core_sha', 'case_sha', 'seed', 'feature_schema_sha', 'q_limit_source') if f in m}
env_same = open(os.path.join(ROOT, RUNS['main'], 'env_pip_freeze.txt'), 'rb').read() == open(os.path.join(ROOT, RUNS['ext'], 'env_pip_freeze.txt'), 'rb').read()
allg = Gs['main'] + Gs['ext']; ids = [G['group_id'] for G in allg]
ops_overlap = sorted(set(L['main']) & set(L['ext']))
lab_c = list(L['main'].values()) + list(L['ext'].values()); pts_c = {**P['main'], **P['ext']}
bs_c = by_split(lab_c); tr = bs_c['train']
minority_train = min(tr['unsafe'], tr['n'] - tr['unsafe'] - tr['undet']) / max(tr['n'] - tr['undet'], 1)
undet = sum(l['y_star'] is None for l in lab_c) / len(lab_c)
by_band = {b: {s: sum(G['band'] == b and G['split'] == s for G in allg) for s in SPLITS} for b in sorted({G['band'] for G in allg})}
combined = dict(
    provenance_same=same, env_pip_freeze_same=env_same,
    t8=dict(n_groups=len(ids), disjoint=len(set(ids)) == len(ids), by_band=by_band, ext_report_t8=R['ext']['tests']['T8']),
    op_id_overlap=len(ops_overlap), n_g1=len(lab_c), by_split=bs_c, undet_rate=undet, minority_train=minority_train,
    b2_train_auc_slackP=auc_slack({**{op: l for op, l in L['main'].items()}, **{op: l for op, l in L['ext'].items()}}, pts_c),
    alpha_gaps=alpha_gaps(allg), n_tds=R['main']['n_tds'] + R['ext']['n_tds'],
    crit_gen_unstable={c: R['main']['crit_gen_unstable'].get(c, 0) + R['ext']['crit_gen_unstable'].get(c, 0)
                       for c in sorted(set(R['main']['crit_gen_unstable']) | set(R['ext']['crit_gen_unstable']))})
out = dict(note='v1.3 §13.3 Rapor: ana, ek, birleşik. Birincil analiz kümesi (dal a) birleşik 120 grup; kilit ortak gate PASS sonrası.',
           frozen_definitions=dict(path='on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md', sha=sha(os.path.join(ROOT, '..', 'on_kayit', 'VERI_URETIMI_TANIMLARI_v1.3.md'))),
           script_sha=sha(os.path.abspath(__file__)), main=per_run['main'], ext=per_run['ext'], combined=combined)
os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'report.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(json.dumps(dict(main_success=per_run['main']['success'], ext_cem=per_run['ext']['criteria_except_minority'],
                      audits=(per_run['main']['audit_raw_pass'], per_run['ext']['audit_raw_pass']), combined_t8=combined['t8']['disjoint'],
                      overlap=combined['op_id_overlap'], same=same, env=env_same, minority_train=round(minority_train, 4),
                      undet=undet, auc=combined['b2_train_auc_slackP'], gaps=combined['alpha_gaps']['median']), ensure_ascii=False))
