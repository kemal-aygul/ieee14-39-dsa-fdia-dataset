# audit_localization.py oz sinamasi (Z1-c): sentetik kaynak (S-a/S-b, 5 grup: g0 train, g1 val, g2 test, g3 cal, g4 train; NB=5, REF=2, 12 kanal) + elle yazilmis,
# kart §3/§6 duzenine uygun SAHTE uretici ciktisi kurar; denetimin gectigini ve her bozulmada ADI BELLI kontrolle kaldigini gosterir.
# Bu dosya localization_labels.py'yi KULLANMAZ ve ice aktarmaz; sahte uretici burada kartin metninden skaler (satir satir) yazilmistir.
# generator/ altindan yalniz kardes audit_localization.py ice aktarilir. Yazdigi tek yer: gecici calisma klasoru (--workdir ile degistirilir).
#   python selftest_audit_localization.py [--workdir DIR] [--keep]      cikis kodu 0: tum beklentiler karsilandi
import os, sys, json, shutil, hashlib, tempfile, argparse, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_localization as al

NB, REF, NL = 5, 2, 4
NC = 12
KIND = ['V'] * 5 + ['P'] * 5 + ['Pg'] * 2
SPL = {0: 'train', 1: 'val', 2: 'test', 3: 'cal', 4: 'train'}
SB_FAMS = ['C1', 'C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D1', 'D2', 'D3']
BUS = ['C2-F', 'C2-R', 'C2-V', 'C2o', 'C3', 'D3']
CA_DOS = {'C1': (1, 0), 'C2-F': (1, 0), 'C2-R': (1, 0), 'C2-V': (1, 0), 'C2o': (1, 0), 'C3': (1, 0), 'D1': (0, 1), 'D2': (0, 1), 'D3': (1, 1)}
LOCKNAMES = dict(G='analiz_kumesi_kilidi_ieee14_ek_G.json', Sa='analiz_kumesi_kilidi_ieee14_ek_Sa.json', Sb='analiz_kumesi_kilidi_ieee14_ek_Sb.json')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f: h.update(f.read())
    return h.hexdigest()


def tcol(b): return b if b < REF else b - 1


def make_c(spec):
    """spec: {('V'|'T', bara): deger}. c = [theta (NB-1) | V (NB)]."""
    c = [0.0] * (2 * NB - 1)
    for (k, b), v in spec.items():
        if k == 'V': c[NB - 1 + b] = v
        else: c[tcol(b)] = v
    return c


def source_row(fam, i, g, rng):
    """Bir S-b satiri: (c, target_buses, mask_true, feasible). i <= 4 ozel (kosul) satirlari."""
    nonref = [b for b in range(NB) if b != REF]
    if fam in ('C1', 'D1', 'D2'):
        mt = [bool(x) for x in rng.integers(0, 2, NC)] if fam == 'C1' else [False] * NC
        return [0.0] * (2 * NB - 1), [], mt, 1
    if i == 0: c = make_c({('V', 0): 1.0, ('T', 3): 1e-6}); tb = [3, 0]                      # m_3 tam olarak 1e-6: '>' ile false, '>=' ile true
    elif i == 1: c = make_c({('V', REF): 0.5, ('V', 1): 1.0, ('V', 4): 0.3}); tb = [1, 4]     # REF y_changed'de
    elif i == 2: c = make_c({('V', 1): 1.0, ('T', 4): 1e-12}); tb = [1, 4]                    # sayisal kalinti (a) ve Z0 kalintisi
    elif i == 3: c = make_c({('V', 3): 1.0, ('T', 4): 1e-9}); tb = [4]                        # bos y_target; 1e-9 < 1e-9 degil (Z0 kalintisi sayilmaz)
    elif i == 4: c = make_c({('V', 0): 1.0, ('T', 1): 5e-7, ('T', 4): 5e-6}); tb = [1, 4, 0]  # eps yakinligi: (1e-7,1e-6] ve (1e-6,1e-5]
    else:
        nz = [int(b) for b in rng.choice(nonref, size=2, replace=False)]
        c = make_c({('V', nz[0]): float(rng.uniform(0.2, 0.9)), ('T', nz[1]): float(rng.uniform(0.2, 0.9))}); tb = [nz[1], nz[0]]
    mt = [bool(x) for x in rng.integers(0, 2, NC)]
    feas = 0 if (fam == 'C2-R' and i == 5) else 1
    if feas == 0: c = [0.0] * (2 * NB - 1); tb = []
    return c, tb, mt, feas


def build_source(root):
    rng = np.random.default_rng(20261112)
    sa, sb, gr = (os.path.join(root, 'runs', n) for n in ('fx_sa', 'fx_sb', 'fx_graph')); [os.makedirs(d) for d in (sa, sb, gr)]
    C = dict(NB=NB, NL=NL, REF=REF, KIND=KIND, group_splits={str(k): v for k, v in SPL.items()}, n_groups=len(SPL))
    for d in (sa, sb): json.dump(C, open(os.path.join(d, 'constants.json'), 'w'))
    S = {}                                                       # (st, g) -> dict(fields, sel, fam_rows)
    for g in SPL:
        # ---- S-a
        n = 8
        rid = np.array([f'a:g{g}_d0:{i}' for i in range(n)]); se = np.array(['ok'] * n); se[5] = 'ng'
        da = dict(record_id=rid, split=np.array([SPL[g]] * n), group_id=np.full(n, g, np.int64), attack_family=np.array(['clean'] * n), c_A=np.zeros(n, np.int64),
                  dos=np.zeros(n, np.int64), se_code=se, mask_true=np.zeros((n, NC), bool), mask_avail=np.ones((n, NC), bool), z=rng.normal(0, 1, (n, NC)))
        np.savez_compressed(os.path.join(sa, f'records_g{g}.npz'), **da); S[('a', g)] = da
        # ---- S-b
        recs = []
        for fam in SB_FAMS:
            for i in range(6):
                c, tb, mt, feas = source_row(fam, i, g, rng)
                cb = [b for b in range(NB) if b != REF and (c[tcol(b)] != 0 or c[NB - 1 + b] != 0)]
                cA, dos = (-1, 0) if feas == 0 else CA_DOS[fam]
                se_ = 'unobservable' if (fam == 'D2' and i == 5) else 'ok'
                recs.append(dict(rid=f'b:g{g}_{fam}:{i}', fam=fam, cA=cA, dos=dos, feas=feas, se=se_, c=c, tb=json.dumps(tb), cb=json.dumps(cb), mt=mt))
        n = len(recs)
        db = dict(record_id=np.array([r['rid'] for r in recs]), split=np.array([SPL[g]] * n), group_id=np.full(n, g, np.int64), attack_family=np.array([r['fam'] for r in recs]),
                  c_A=np.array([r['cA'] for r in recs], np.int64), dos=np.array([r['dos'] for r in recs], np.int64), feasible=np.array([r['feas'] for r in recs], np.int64),
                  se_code=np.array([r['se'] for r in recs]), c=np.array([r['c'] for r in recs], np.float64), target_buses=np.array([r['tb'] for r in recs]),
                  changed_buses=np.array([r['cb'] for r in recs]), mask_true=np.array([r['mt'] for r in recs], bool), mask_avail=np.ones((n, NC), bool))
        np.savez_compressed(os.path.join(sb, f'records_g{g}.npz'), **db); S[('b', g)] = db
    # ---- graf kayit dosyalari (yalniz record_id + dolgu): filtreli satirlar
    for (st, g), d in S.items():
        sel = (d['se_code'] == 'ok') if st == 'a' else ((d['feasible'] == 1) & (d['se_code'] == 'ok'))
        np.savez_compressed(os.path.join(gr, f'graph_records_{al.TAG[st]}_g{g}.npz'), record_id=d['record_id'][sel], x_node=np.zeros((int(sel.sum()), NB, 2)))
    # ---- kilitler
    ok = os.path.join(root, 'on_kayit'); os.makedirs(ok)
    files = lambda d, pats: {fn: sha(os.path.join(d, fn)) for fn in sorted(os.listdir(d)) if fn.startswith(pats)}
    SAL = dict(run_dir='runs/fx_sa', static_a_files=files(sa, ('records_', 'constants'))); SBL = dict(run_dir='runs/fx_sb', static_b_files=files(sb, ('records_', 'constants')))
    json.dump(SAL, open(os.path.join(ok, LOCKNAMES['Sa']), 'w')); json.dump(SBL, open(os.path.join(ok, LOCKNAMES['Sb']), 'w'))
    GL = dict(sa_lock='on_kayit/' + LOCKNAMES['Sa'], sa_lock_sha=sha(os.path.join(ok, LOCKNAMES['Sa'])), sb_lock='on_kayit/' + LOCKNAMES['Sb'], sb_lock_sha=sha(os.path.join(ok, LOCKNAMES['Sb'])),
              graph_dir='runs/fx_graph', graph_files=files(gr, ('graph_records_',)))
    json.dump(GL, open(os.path.join(ok, LOCKNAMES['G']), 'w'))
    return S, dict(sa=sa, sb=sb, gr=gr, ok=ok), SAL, SBL, GL


# ------------------------------------------------------------ sahte uretici (kart §3 metninden skaler)
def mb_of(c, b):
    mx = max(abs(x) for x in c)
    if b == REF: return abs(c[NB - 1 + b]) / mx
    return max(abs(c[tcol(b)]), abs(c[NB - 1 + b])) / mx


def fake_labels(S, ge=False):
    """Her (st, g) icin etiket dizileri ve rapor sayaclari. ge=True: bozulma (esik >=)."""
    out = {}; stats = {}
    for (st, g), d in S.items():
        sel = (d['se_code'] == 'ok') if st == 'a' else ((d['feasible'] == 1) & (d['se_code'] == 'ok'))
        ix = np.where(sel)[0]; n = len(ix)
        yt = np.zeros((n, NB), bool); yc = np.zeros((n, NB), bool); ych = np.zeros((n, NC), bool); df = np.zeros(n, bool)
        for r, k in enumerate(ix):
            fam = str(d['attack_family'][k]); df[r] = fam != 'C1'
            if fam == 'C1': ych[r] = d['mask_true'][k]
            if fam in BUS:
                ych[r] = d['mask_true'][k]; c = [float(x) for x in d['c'][k]]; tb = json.loads(str(d['target_buses'][k]))
                for b in range(NB):
                    m = mb_of(c, b); yc[r, b] = (m >= 1e-6) if ge else (m > 1e-6); yt[r, b] = (b in tb) and yc[r, b]
        out[(st, g)] = dict(record_id=d['record_id'][sel].copy(), y_target=yt, y_changed=yc, y_channel=ych, bus_label_defined=df)
    return out


def fake_report(S):
    """Rapor: aile x bolme sayilari (tum bolmeler) + yalniz egitim histogram / eps yakinligi (skaler dongu)."""
    rep = dict(eps=1e-6, per_family={sp: {} for sp in ('train', 'val', 'test', 'cal')}, train_only=dict(histogram={}, eps_proximity={}))
    edges = al.EDGES
    H = {}; PX = {}
    for (st, g), d in S.items():
        sp = SPL[g]; sel = (d['se_code'] == 'ok') if st == 'a' else ((d['feasible'] == 1) & (d['se_code'] == 'ok'))
        for k in np.where(sel)[0]:
            fam = str(d['attack_family'][k]); e = rep['per_family'][sp].setdefault(fam, dict(n_records=0, bus_label_defined=0, y_target_sum=0, y_changed_sum=0, empty_y_target=0, empty_y_changed=0,
                                                                                         target_le_eps=0, changed_buses_le_eps=0, ref_in_y_changed=0))
            e['n_records'] += 1; e['bus_label_defined'] += int(fam != 'C1')
            if fam not in BUS: continue
            c = [float(x) for x in d['c'][k]]; tb = json.loads(str(d['target_buses'][k])); cb = json.loads(str(d['changed_buses'][k]))
            ms = [mb_of(c, b) for b in range(NB)]; yc = [m > 1e-6 for m in ms]; yt = [(b in tb) and yc[b] for b in range(NB)]
            e['y_target_sum'] += sum(yt); e['y_changed_sum'] += sum(yc); e['empty_y_target'] += int(not any(yt)); e['empty_y_changed'] += int(not any(yc))
            e['target_le_eps'] += sum(1 for b in tb if not yc[b]); e['changed_buses_le_eps'] += sum(1 for b in cb if not yc[b]); e['ref_in_y_changed'] += int(yc[REF])
            if sp == 'train':
                h = H.setdefault(fam, dict(target=[0] * 19, non_target=[0] * 19, ref=[0] * 19)); p = PX.setdefault(fam, dict(target=[0, 0], non_target=[0, 0], ref=[0, 0]))
                for b in range(NB):
                    grp = 'ref' if b == REF else ('target' if b in tb else 'non_target'); m = ms[b]
                    if m == 0: h[grp][0] += 1
                    elif m < 1e-16: h[grp][1] += 1
                    else: h[grp][1 + int(np.searchsorted(edges, m, side='right'))] += 1
                    if 1e-7 < m <= 1e-6: p[grp][0] += 1
                    if 1e-6 < m <= 1e-5: p[grp][1] += 1
    rep['train_only']['histogram'] = H; rep['train_only']['eps_proximity'] = PX
    return rep


def write_outputs(root, dirs, S, SAL, SBL, GL, mut):
    loc = os.path.join(root, 'runs', 'ieee14_localization_v1'); os.makedirs(loc, exist_ok=True)
    labels = fake_labels(S, ge=mut.get('ge', False))
    if 'labels' in mut: mut['labels'](labels)
    for (st, g), L in labels.items():
        if mut.get('drop_file') == (st, g): continue
        np.savez(os.path.join(loc, f'labels_loc_{al.TAG[st]}_g{g}.npz'), **L)
    rep = fake_report(S)
    if 'report' in mut: mut['report'](rep)
    json.dump(rep, open(os.path.join(loc, 'report.json'), 'w')); json.dump(dict(eps=1e-6, fields=['y_target'], family_rule='kart §3'), open(os.path.join(loc, 'schema.json'), 'w'))
    acc = []
    for (st, g) in S:
        sp = SPL[g]; src = os.path.join(dirs['sa' if st == 'a' else 'sb'], f'records_g{g}.npz'); gp = os.path.join(dirs['gr'], f'graph_records_{al.TAG[st]}_g{g}.npz')
        acc.append(dict(path=os.path.relpath(src, root).replace(os.sep, '/'), sha256=sha(src), role='export', split=sp))
        acc.append(dict(path=os.path.relpath(gp, root).replace(os.sep, '/'), sha256=sha(gp), role='structural-check', split=SPL[g]))
    if 'access' in mut: mut['access'](acc)
    with open(os.path.join(loc, 'access_log.jsonl'), 'w') as f:
        for e in acc: f.write(json.dumps(e) + '\n')
    files = {fn: sha(os.path.join(loc, fn)) for fn in sorted(os.listdir(loc)) if fn.endswith('.npz') or fn in ('report.json', 'schema.json')}
    mf = dict(files=files, locks={'on_kayit/' + v: sha(os.path.join(dirs['ok'], v)) for v in LOCKNAMES.values()},
              sources={os.path.relpath(os.path.join(dirs['sa' if st == 'a' else 'sb'], f'records_g{g}.npz'), root).replace(os.sep, '/'): sha(os.path.join(dirs['sa' if st == 'a' else 'sb'], f'records_g{g}.npz')) for (st, g) in S})
    mf['graph'] = {os.path.relpath(os.path.join(dirs['gr'], f'graph_records_{al.TAG[st]}_g{g}.npz'), root).replace(os.sep, '/'): sha(os.path.join(dirs['gr'], f'graph_records_{al.TAG[st]}_g{g}.npz')) for (st, g) in S}
    if 'manifest' in mut: mut['manifest'](mf)
    json.dump(mf, open(os.path.join(loc, 'manifest.json'), 'w'))
    return loc


# ------------------------------------------------------------ bozulmalar
def _flip_y_target(L):
    a = L[('b', 0)]['y_target']; i = [k for k, r in enumerate(L[('b', 0)]['record_id']) if '_C2-F:5' in r][0]; a[i, 1] = ~a[i, 1]
def _drop_ref(L):
    L[('b', 4)]['y_changed'][:, REF] = False
def _c1_defined(L):
    ids = L[('b', 0)]['record_id']; L[('b', 0)]['bus_label_defined'][[k for k, r in enumerate(ids) if '_C1:' in r][0]] = True
def _d1_nonzero(L):
    ids = L[('b', 0)]['record_id']; L[('b', 0)]['y_target'][[k for k, r in enumerate(ids) if '_D1:' in r][0], 0] = True
def _missing_row(L):
    d = L[('b', 0)]
    for k in list(d): d[k] = np.delete(d[k], 3, axis=0)
def _swap_rows(L):
    d = L[('b', 0)]
    for k in list(d): d[k][[0, 1]] = d[k][[1, 0]]
def _wrong_hist(rep): rep['train_only']['histogram']['C2-F']['target'][5] += 1
def _test_hist(rep): rep['test'] = dict(histogram={'C2-F': {'target': [1] * 19}})
def _test_stat(acc):
    for e in acc:
        if e['split'] == 'test' and e['path'].endswith('records_g2.npz') and 'fx_sb' in e['path']: e['role'] = 'stat'
def _stale_manifest(mf): mf['files']['labels_loc_sb_g0.npz'] = '0' * 64
def _wrong_dtype(L): L[('b', 0)]['y_target'] = L[('b', 0)]['y_target'].astype(np.uint8)
def _wrong_count(rep): rep['per_family']['test']['C2-F']['y_changed_sum'] += 1
def _drop_report_key(rep): del rep['per_family']['train']['C3']['ref_in_y_changed']

MUTATIONS = [   # (ad, mut sozlugu, beklenen kaynamasi gereken kontrol)
    ('flipped_y_target_bit', dict(labels=_flip_y_target), 'labels_y_target'),
    ('ref_dropped_from_y_changed', dict(labels=_drop_ref), 'labels_y_changed'),
    ('threshold_ge_instead_of_gt', dict(ge=True), 'labels_y_changed'),
    ('C1_row_bus_label_defined_true', dict(labels=_c1_defined), 'family_C1_defined_false'),
    ('D1_row_nonzero_label', dict(labels=_d1_nonzero), 'family_zero_labels'),
    ('missing_row', dict(labels=_missing_row), 'row_set'),
    ('row_order_swapped', dict(labels=_swap_rows), 'row_order'),
    ('wrong_histogram_count', dict(report=_wrong_hist), 'report_counts'),
    ('test_histogram_in_report', dict(report=_test_hist), 'report_hygiene'),
    ('test_opened_with_stat', dict(access=_test_stat), 'producer_access_log'),
    ('stale_manifest_sha', dict(manifest=_stale_manifest), 'manifest'),
    ('wrong_dtype', dict(labels=_wrong_dtype), 'layout_dtypes_shapes'),
    ('wrong_count_in_test_report', dict(report=_wrong_count), 'report_counts'),
    ('report_key_missing', dict(report=_drop_report_key), 'report_coverage'),
    ('label_file_missing', dict(drop_file=('b', 3)), 'label_files'),
]


def run_case(workdir, name, mut):
    root = os.path.join(workdir, name); os.makedirs(root)
    S, dirs, SAL, SBL, GL = build_source(root)
    loc = write_outputs(root, dirs, S, SAL, SBL, GL, mut)
    return loc, root, S


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workdir', default=None); ap.add_argument('--keep', action='store_true'); a = ap.parse_args()
    wd = os.path.abspath(a.workdir) if a.workdir else tempfile.mkdtemp(prefix='selftest_audit_loc_')
    os.makedirs(wd, exist_ok=True); fails = []
    def expect(cond, msg):
        print(('OK    ' if cond else 'FAIL  ') + msg)
        if not cond: fails.append(msg)
    # ---- dogru cikti gecmeli
    loc, root, S = run_case(wd, 'correct', {})
    R = al.run_audit(loc, 'ieee14', proj=root, synthetic=True)
    expect(R['pass_'], f"dogru cikti: tum kontroller gecti ({R['n_checks']} kontrol; kalanlar: {R['failed_checks']})")
    if not R['pass_']:
        for k in R['failed_checks']: print('   ', k, json.dumps(R['checks'][k], ensure_ascii=False)[:600])
    # bilinen sayilar (sentetik kurulum): 2 egitim grubu; her bus ailesinde ozel satirlar
    z0 = R['z0_residue']; cnt = R['counts']
    expect(all(z0[f]['n_with_nonref_residue'] == 2 for f in al.BUS_FAMS) and z0['C2-F']['n_train'] == 12 and z0['C2-R']['n_train'] == 10, f"Z0 kalinti sayilari beklenen (2/aile): {z0['C2-F']} {z0['C2-R']}")
    expect(cnt['train']['C2-F']['empty_y_target'] == 2 and cnt['train']['C2-F']['b'] == 2 and cnt['train']['C2-F']['a'] == 8 and cnt['test']['C2-F']['empty_y_target'] == 1, f"bos y_target / (a) / (b) sayilari beklenen: {cnt['train']['C2-F']}")
    expect(cnt['train']['C1']['defined'] == 0 and cnt['train']['clean']['defined'] == 14 and cnt['train']['D2']['n'] == 10, 'C1 defined 0, clean defined n, D2 (unobservable dislanir) n=10')
    s = json.dumps({sp: cnt[sp] for sp in ('test', 'cal')})
    expect('[' not in s and 'hist' not in s and 'prox' not in s, 'audit.json test/cal bolumu yalniz sayim (liste/histogram yok)')
    expect(all(e['role'] == 'structural-check' for e in map(json.loads, open(os.path.join(loc, 'audit_access_log.jsonl'))) if e.get('split') in ('test', 'cal')), 'kendi erisim gunlugu: test/cal yalniz structural-check')
    expect(set(os.listdir(loc)) >= {'audit.json', 'audit_access_log.jsonl'} and R['code_sha256'] == sha(al.__file__), 'audit.json code_sha256 tasir; audit_access_log.jsonl yazildi')
    # ---- uzerine yazma reddi
    try: al.run_audit(loc, 'ieee14', proj=root, synthetic=True); expect(False, 'mevcut audit.json varken --overwrite olmadan reddetmeli')
    except FileExistsError: expect(True, 'mevcut audit.json varken --overwrite olmadan reddeder')
    expect(al.main([loc, '--system', 'ieee14', '--proj-root', root, '--synthetic']) == 2, 'CLI: overwrite yokken cikis kodu 2')
    R2 = al.run_audit(loc, 'ieee14', proj=root, synthetic=True, overwrite=True); expect(R2['pass_'], '--overwrite ile yeniden kosum gecer')
    # ---- bozulmalar: ADI BELLI kontrolle kalmali, baska bir kontrolde de kalabilir ama beklenen kontrol kalmali
    for name, mut, want in MUTATIONS:
        loc, root, _ = run_case(wd, name, mut)
        R = al.run_audit(loc, 'ieee14', proj=root, synthetic=True)
        expect((not R['pass_']) and (not R['checks'][want]['pass_']), f"bozulma '{name}': kaldi, kontrol '{want}' kaldi (tum kalanlar: {R['failed_checks']})")
    # ---- bozulmamis ciktiyi bozulma kosularinin disinda baska kontrol(ler) kaldirmamali: dogru cikti tam gecmeli (yukarida)
    if not a.keep and not a.workdir: shutil.rmtree(wd, ignore_errors=True)
    print('\nSONUC:', 'TUM BEKLENTILER KARSILANDI' if not fails else f'{len(fails)} BEKLENTI KARSILANMADI'); return 0 if not fails else 1


if __name__ == '__main__': sys.exit(main())
