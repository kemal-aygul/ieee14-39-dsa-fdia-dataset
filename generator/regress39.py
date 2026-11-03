# IEEE39 D1 gerileme karşılaştırması (sözleşme §4.1 madde 3 ve 4; gate N12, Fable N6). TDS koşmaz; yalnız iki kod sınaması klasörünü okur.
# Karşılaştırmayı kök değil bağımsız denetim yapar; bu betik gen_core39 içe aktarmaz.
#   python regress39.py <yeni klasör> [<eski klasör>]       eski varsayılan: runs/ieee39_codetest_v1  → <yeni>/regress39.json (çıkış 0 = PASS)
# 1) Zorunlu, bit düzeyinde (A10 hariç): T13 statik (t13_repro.jsonl statik satırı, features_*.npz, split, TDS'siz test sonuçları) ve
#    S1 CCT çıktıları (s1_cct.jsonl, s1_flat.jsonl, s1_refine_forced.jsonl; report.json tests.S1/T10/T11/T12 ve cct).
# 2) Bilgi amaçlı (kapıya girmez): T13 TDS satırları, T15 ham kaydı, B-A1, B-A7, A10 N-1 satırı (N-1 yolu değişmemeli).
# 3) A10 olay zamanı (Fable N6): yük basamağı kaydında olay t = 1,0 ızgara noktasında uygulanmış mı (Req değişiminin ilk zaman indeksi);
#    ölçülen Δω (effect_w) raporlanır. Geçme ölçütü code_test39'dakiyle aynıdır (bitti ∧ effect_w > 1e-5 / effect_deg > 0,01); settled yalnız rapor.
# Ek zorunlu koşullar: YENİ manifest gen_core39_sha == şimdiki gen_core39.py SHA'sı; YENİ generator_version ≠ ESKİ; YENİ report.json'da all_pass anahtarı var ve true.
# Statik klasör (code_test39.py --static): yalnız açık `--static-only` bayrağıyla karşılaştırılır; sonuç 'PARTIAL' ve çıkış kodu ≠ 0 (2). Bayraksız, eksik TDS
# dosyaları (s1_cct.jsonl vb.) FAIL'dir. Çıkış: 0 PASS, 1 FAIL, 2 PARTIAL.
import os, sys, json, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC_ONLY = '--static-only' in sys.argv
_pos = [a for a in sys.argv[1:] if not a.startswith('--')]
NEW = os.path.normcase(os.path.realpath(_pos[0]))
OLD = os.path.normcase(os.path.realpath(_pos[1] if len(_pos) > 1 else os.path.join(HERE, '..', 'runs', 'ieee39_codetest_v1')))  # büyük/küçük harf ve bağlantı farkıyla NEW == OLD atlatılamaz (kod gate notu 1)

if NEW == OLD: sys.exit('YENİ ve ESKİ klasör aynı olamaz (regress39.json YENİ klasöre yazılır; mevcut koşulara yazılmaz)')

def jl(d, n):
    p = os.path.join(d, n)
    return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else None
def js(d, n):
    p = os.path.join(d, n)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
def canon(x): return json.dumps(x, sort_keys=True)               # float repr bire bir; NaN 'NaN'
def by_key(rows): return None if rows is None else {r['key']: r for r in rows}
def fbytes(d, n):
    p = os.path.join(d, n)
    return open(p, 'rb').read() if os.path.exists(p) else None

def _eq(a, b):
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        a, b = np.asarray(a), np.asarray(b)
        if a.dtype == object or b.dtype == object:
            return a.shape == b.shape and all(_eq(x, y) for x, y in zip(a.ravel(), b.ravel()))
        return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()
    return type(a) == type(b) and repr(a) == repr(b)

def npz_same(n):
    po, pn = os.path.join(OLD, n), os.path.join(NEW, n)
    if not (os.path.exists(po) and os.path.exists(pn)): return dict(same=None, note='dosya yok')
    with np.load(po, allow_pickle=True) as fo, np.load(pn, allow_pickle=True) as fn:
        if sorted(fo.files) != sorted(fn.files): return dict(same=False, note='sütunlar farklı', old=sorted(fo.files), new=sorted(fn.files))
        bad = [k for k in fo.files if not _eq(fo[k], fn[k])]
    return dict(same=not bad, different_columns=bad)

def keyed_same(name):
    """Anahtar bazında jsonl karşılaştırma (süreç tamamlanma sırası önemsiz)."""
    o, n = by_key(jl(OLD, name)), by_key(jl(NEW, name))
    if o is None or n is None: return dict(same=None, note='dosya yok', old=o is not None, new=n is not None)
    diff = sorted(k for k in set(o) | set(n) if k not in o or k not in n or canon(o[k]) != canon(n[k]))
    return dict(same=not diff, n_old=len(o), n_new=len(n), different_keys=diff[:20])

def report_same(keys):
    o, n = js(OLD, 'report.json'), js(NEW, 'report.json')
    if o is None or n is None: return dict(same=None, note='report.json yok')
    miss = [k for k in keys if k not in o['tests'] or k not in n['tests']]
    bad = [k for k in keys if k not in miss and canon(o['tests'][k]) != canon(n['tests'][k])]
    return dict(same=not bad and not miss, different=bad, missing=miss)

out = dict(old=OLD, new=NEW)
mo, mn = js(OLD, 'manifest.json'), js(NEW, 'manifest.json')
out['manifest_diff'] = {k: [mo.get(k), mn.get(k)] for k in sorted(set(mo) | set(mn)) if mo.get(k) != mn.get(k)} if mo and mn else None
core_sha = hashlib.sha256(open(os.path.join(HERE, 'gen_core39.py'), 'rb').read()).hexdigest()
out['provenance'] = dict(
    new_core_sha_matches_current=bool(mn and mn.get('gen_core39_sha') == core_sha), current_gen_core39_sha=core_sha,
    new_generator_version_differs=bool(mn and mo and mn.get('generator_version') != mo.get('generator_version')))
rn0 = js(NEW, 'report.json')
out['all_pass_key'] = dict(present=bool(rn0 and 'all_pass' in rn0), value=None if not rn0 else rn0.get('all_pass'))
out['manifest_note'] = 'generator_version ve gen_core39_sha (ve --out/nproc/budget kaynaklı alanlar) farklı olması beklenir; öteki fark varsa incelenir'

# ---- 1) zorunlu
static_tests = ('T8', 'S2', 'T1', 'T2', 'B_A2', 'T3', 'T4', 'T5', 'T16', 'T13_static', 'S5')
so = [r for r in (jl(OLD, 't13_repro.jsonl') or []) if r['part'] == 'static']; sn = [r for r in (jl(NEW, 't13_repro.jsonl') or []) if r['part'] == 'static']
req = dict(
    t13_static_row=dict(same=bool(so) and bool(sn) and canon(so) == canon(sn)),
    split_assignment=dict(same=fbytes(OLD, 'split_assignment.json') is not None and fbytes(OLD, 'split_assignment.json') == fbytes(NEW, 'split_assignment.json')),
    features_primary=npz_same('features_codetest_primary.npz'), features_secondary=npz_same('features_codetest_secondary.npz'),
    static_tests=report_same(static_tests))
tds_present = not STATIC_ONLY                        # bayraksız: TDS dosyaları zorunlu; eksikse karşılaştırma same=None → FAIL
if tds_present:
    req.update(s1_cct=keyed_same('s1_cct.jsonl'), s1_flat=keyed_same('s1_flat.jsonl'), s1_refine_forced=keyed_same('s1_refine_forced.jsonl'),
               s1_report_tests=report_same(('S1', 'T10', 'T11', 'T12')))
    ro, rn = js(OLD, 'report.json'), js(NEW, 'report.json')
    req['report_cct'] = dict(same=bool(ro and rn and canon(ro.get('cct')) == canon(rn.get('cct'))))
out['required'] = req

# ---- 2) bilgi amaçlı
if tds_present:
    to = {r['key']: r for r in (jl(OLD, 't13_repro.jsonl') or []) if r['part'] == 'tds'}; tn = {r['key']: r for r in (jl(NEW, 't13_repro.jsonl') or []) if r['part'] == 'tds'}
    out['informational'] = dict(
        t13_tds_rows=dict(same=bool(to) and canon(to) == canon(tn)), t13_runs=keyed_same('t13_runs.jsonl'), t15_probes=canon(jl(OLD, 't15_probes.jsonl')) == canon(jl(NEW, 't15_probes.jsonl')),
        t15_runs=keyed_same('t15_runs.jsonl'), b_a1=keyed_same('ba1_feas.jsonl'), b_a7=keyed_same('ba7_acec.jsonl'),
        note='N-1/CCT yolları değişmedi; ba1/ba7/t13 TDS/t15 farkı beklenmez (deterministik), fark gate\'e bildirilir')

# ---- 3) A10 olay zamanı
a10 = {}
if tds_present:
    so_, sn_ = by_key(jl(OLD, 's6_settle.jsonl')) or {}, by_key(jl(NEW, 's6_settle.jsonl')) or {}
    ls, n1 = sn_.get('a10_loadstep'), sn_.get('a10_n1')
    if ls is not None:
        ec = ls.get('event_check') or {}
        eff = ls.get('effect_w')
        a10['loadstep'] = dict(finished=bool(ls.get('finished')), exit=ls.get('exit'), effect_w=eff, effect_pass=bool(eff is not None and eff == eff and eff > 1e-5),
                               settled_report_only=ls.get('settled'), delta_omega_measured=eff, event_check=ec,
                               t_apply_is_1_0=ec.get('t_apply') == 1.0, req_change_first_index=ec.get('event_index_first_post'),
                               req_changed_by_expected=ec.get('req_changed'), xeq_changed_by_expected=ec.get('xeq_changed'), event_on_grid=ec.get('event_on_grid'),
                               old_v1_finished=(so_.get('a10_loadstep') or {}).get('finished'))
        a10['loadstep']['pass_'] = bool(a10['loadstep']['finished'] and a10['loadstep']['effect_pass'] and ec.get('event_on_grid'))
    if n1 is not None:
        e2 = n1.get('effect_deg')
        a10['n1'] = dict(finished=bool(n1.get('finished')), effect_deg=e2, effect_pass=bool(e2 is not None and e2 == e2 and e2 > 0.01), settled_report_only=n1.get('settled'),
                         identical_to_old=canon(so_.get('a10_n1')) == canon(n1))
        a10['n1']['pass_'] = bool(a10['n1']['finished'] and a10['n1']['effect_pass'])
    a10['pass_'] = set(a10) >= {'loadstep', 'n1'} and a10['loadstep']['pass_'] and a10['n1']['pass_']
out['a10_event_time'] = a10 if tds_present else dict(note='--static-only: TDS yok, A10 denetlenemez')

def flat(d):
    for v in d.values():
        if isinstance(v, dict) and 'same' in v: yield v['same']
        elif isinstance(v, dict): yield from flat(v)
req_ok = all(x is True for x in flat(req))
prov_ok = all(out['provenance'][k] for k in ('new_core_sha_matches_current', 'new_generator_version_differs'))
allpass_ok = out['all_pass_key']['present'] and out['all_pass_key']['value'] is True
if STATIC_ONLY:
    out['result'] = 'PARTIAL'; code = 2
    out['verdict'] = f'PARTIAL (--static-only: yalnız statik bölümler; bit düzeyi={req_ok}, köken={prov_ok}); TDS/A10/all_pass denetlenmedi'
else:
    out['result'] = 'PASS' if (req_ok and prov_ok and allpass_ok and a10.get('pass_')) else 'FAIL'; code = 0 if out['result'] == 'PASS' else 1
    out['verdict'] = f"{out['result']} (bit düzeyi={req_ok}, köken={prov_ok}, all_pass={allpass_ok}, A10 olay zamanı={a10.get('pass_')})"
out['pass_'] = out['result'] == 'PASS'
json.dump(out, open(os.path.join(NEW, 'regress39.json'), 'w', encoding='utf-8'), indent=1, default=str)
print(json.dumps({k: out[k] for k in ('result', 'verdict', 'provenance', 'all_pass_key', 'required', 'a10_event_time')}, indent=1, default=str)[:6000])
sys.exit(code)
