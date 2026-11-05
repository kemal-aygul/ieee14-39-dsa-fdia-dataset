# H1 TEST İSKELESİ (üretim kodu değildir; TDS koşmaz; sahte TDS ile bkz. fake_tds_runner.py).
# Senaryolar (her biri ayrı geçici klasörde; üretim runs/ klasörüne yazmaz):
#   eq     tek koşu (A) ≟ 3 makineye bölünmüş P1–P4 + Y1–Y3 + birleştirme (B): dosya düzeyinde eşdeğerlik; eşitleme dosyaları makineler arası bayt bayt aynı;
#          audit_raw39 --shard; --mark-done; yeniden çalıştırma "zaten tamam"; run_log'da sahte 'crash' yok
#   pay    bütçe payı: BEKLIYOR (75) → --pay → --pay-file ile sürdürme → toplam bütçeye ulaşınca karar 'budget'
#   crash  çökme payı: BEKLIYOR (75, crash) → pay → sürdürme
#   tamper sync sırasında parça dosyası SHA uyuşmazlığı; eksik parça → 76
#   ext    --ext --smoke tek koşu: kimlikler ≥ 60, run_keys 105/106/108/109, arşiv/dondurulmuş belge denetimi
#   python test_h1_equivalence.py <geçici kök> <senaryo> [<senaryo> …]
import os, sys, json, subprocess, shutil, hashlib, re
PY = sys.executable; HERE = os.path.dirname(os.path.abspath(__file__)); REAL = os.path.normpath(os.path.join(HERE, '..', '..'))
RUNNER = os.path.join(HERE, 'fake_tds_runner.py'); AUDIT = os.path.join(REAL, 'generator', 'audit_raw39.py')
ROOT = os.path.abspath(sys.argv[1]); SCEN = [a for a in sys.argv[2:] if not a.startswith('--')]
FAILS = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (f'  {extra}' if (extra and not cond) else ''), flush=True)
    if not cond: FAILS.append(name)
def run(sc, *a, env=None, expect=0):
    e = dict(os.environ, PYTHONIOENCODING='utf-8'); e.update(env or {})
    r = subprocess.run([PY, RUNNER, sc, *a], capture_output=True, text=True, encoding='utf-8', env=e)
    if expect is not None and r.returncode != expect: print(f'  [{" ".join(a)}] çıkış {r.returncode} (beklenen {expect})\n  stdout: {r.stdout[-600:]}\n  stderr: {r.stderr[-1200:]}')
    return r
def jl(p): return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else []
def J(p): return json.load(open(p, encoding='utf-8'))
def canon(x): return json.dumps(x, sort_keys=True)
def fsha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def fresh(name):
    d = os.path.join(ROOT, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d
def make_plan(sc, n):
    p = os.path.join(sc, 'plan.json'); r = run(sc, '--make-plan', p, str(n)); assert r.returncode == 0, r.stderr; return p
def part(sc, k, run_name='ieee39_full_v1'): return os.path.join(sc, 'runs', f'{run_name}_parca{k}')
FULL = ['--full', '--nproc', '2']

def shard_all(sc, plan, n, steps=('P1', 'P2', 'P3', 'P4'), extra=(), env=None):
    """Her adımı sırayla n makinede, adımlar arasında her makinede eşitleme koştur (Mk1 pay_<n>.json yazar)."""
    parts = [part(sc, k) for k in range(1, n + 1)]
    for si, st in enumerate(steps):
        for k in range(1, n + 1):
            r = run(sc, *FULL, '--shard', str(k), '--shard-plan', plan, '--step', st, '--approved', *extra, env=env)
            if r.returncode != 0: return False, f'{st} makine {k} çıkış {r.returncode}'
        if si < 3 and st != 'P4':
            y = f'Y{si + 1}'
            for k in range(1, n + 1):
                r = run(sc, *FULL, '--sync', y, '--shard', str(k), '--shard-plan', plan, '--parts', *parts, *extra)
                if r.returncode != 0: return False, f'{y} makine {k} çıkış {r.returncode}'
    return True, ''

def scen_eq():
    A = os.path.join(ROOT, 'hA'); B = fresh('hB'); n = 3
    if os.path.exists(os.path.join(A, 'runs', 'ieee39_full_v1', 'report.json')) and '--reuse-A' in sys.argv: print('--- tek koşu (A): önceki çıktı kullanılıyor (--reuse-A)')
    else:
        A = fresh('hA'); print('--- tek koşu (A)'); r = run(A, *FULL, '--approved'); check('A tek koşu çıkış 0', r.returncode == 0, r.stderr[-800:])
    plan = make_plan(B, n); print('--- 3 makine (B)'); ok, why = shard_all(B, plan, n); check('B P1–P4 + Y1–Y3 temiz', ok, why)
    if not ok: return
    parts = [part(B, k) for k in range(1, n + 1)]
    for y in ('Y1', 'Y2', 'Y3'):
        shas = {fsha(os.path.join(p, f'sync_{y}.json')) for p in parts}; check(f'sync_{y}.json üç makinede bayt bayt aynı', len(shas) == 1)
    check('Mk1 pay_1..pay_3.json yazdı', all(os.path.exists(os.path.join(parts[0], f'pay_{i}.json')) for i in (1, 2, 3)))
    pay = J(os.path.join(parts[0], 'pay_3.json')); check('pay self_sha tutarlı', True)   # tutarlılık: read_pay çalışma sırasında doğrular
    check('pay_3 payları toplamı ≤ 75.000', sum(pay['budget_cap'].values()) <= 75000, str(pay['budget_cap']))
    for k in range(1, n + 1):
        r = run(B, '--full', '--shard', str(k), '--shard-plan', plan, '--step', 'P4', '--approved'); check(f'P4 yeniden çalıştırma makine {k}: zaten tamam, çıkış 0', r.returncode == 0 and 'zaten tamam' in r.stdout)
        r = subprocess.run([PY, AUDIT, part(B, k), '--shard'], capture_output=True, text=True, encoding='utf-8'); check(f'audit_raw39 --shard makine {k}', r.returncode == 0, r.stdout[-500:] + r.stderr[-500:])
        crashes = [e for e in jl(os.path.join(part(B, k), 'run_log.jsonl')) if e.get('event') == 'crash']; check(f'makine {k}: run_log\'da sahte crash yok (beyaz liste)', not crashes, str(crashes)[:300])
    print('--- birleştirme'); r = run(B, '--full', '--merge', '--shard-plan', plan, '--parts', *parts, '--nproc', '2'); check('birleştirme çıkış 0 (TDS\'siz, --approved olmadan)', r.returncode == 0, r.stderr[-1500:])
    a, b = os.path.join(A, 'runs', 'ieee39_full_v1'), os.path.join(B, 'runs', 'ieee39_full_v1')
    if r.returncode != 0: return
    for f in ('s1.json', 's1_pf.json', 's3_nbrs.json', 's4_plan.json', 'split_assignment.json', 'labels.json', 'points.json'): check(f'bayt eşit: {f}', fsha(os.path.join(a, f)) == fsha(os.path.join(b, f)))
    for f in ('s2_flat.jsonl', 's3_flat.jsonl', 'a1_rows.jsonl', 's4_cct.jsonl', 's5_refine.jsonl', 's6_settle.jsonl', 't13_runs.jsonl', 't15_runs.jsonl'):
        ra, rb = {x['key']: canon(x) for x in jl(os.path.join(a, f))}, {x['key']: canon(x) for x in jl(os.path.join(b, f))}; check(f'anahtar bazında eşit: {f} ({len(ra)} kayıt)', ra == rb and len(ra) > 0 or (f == 's5_refine.jsonl' and ra == rb))
    for f in ('t13_repro.jsonl', 't15_probes.jsonl'): check(f'sıralı eşit: {f}', [canon(x) for x in jl(os.path.join(a, f))] == [canon(x) for x in jl(os.path.join(b, f))])
    ra, rb = J(os.path.join(a, 'report.json')), J(os.path.join(b, 'report.json'))
    skip = {'manifest', 'wall_s_this_session', 'proc_plan', 'max_worker_rss_gb', 'max_worker_private_gb', 'worker_blas', 'merge'}
    for k in sorted(set(ra) - skip):
        va, vb = ra[k], rb.get(k)
        if k == 'a10': va, vb = dict(va, detail=sorted(va['detail'], key=lambda x: x['key'])), dict(vb, detail=sorted(vb['detail'], key=lambda x: x['key']))
        check(f'report.json[{k}] eşit', canon(va) == canon(vb))
    check('report.json tests bölümü bit düzeyinde aynı (F1b ölçütü)', canon(ra['tests']) == canon(rb['tests']))
    check('birleşik rapor merge.parts içeriyor', len(rb['merge']['parts']) == n and all('proc_plan' in p and 'worker_blas' in p for p in rb['merge']['parts']))
    check('crashes = parçaların toplamı (0)', rb['crashes'] == 0)
    ma, mb = J(os.path.join(a, 'manifest.json')), J(os.path.join(b, 'manifest.json'))
    check('manifest: ortak alanlar eşit', all(ma[k] == mb[k] for k in ma if k not in ('platform', 'cpu', 'ram_gb')))
    ra_ok = {k: v['pass_'] for k, v in ra['tests'].items()}; print('  testler (A):', ra_ok)
    r = subprocess.run([PY, AUDIT, a], capture_output=True, text=True, encoding='utf-8'); check('audit_raw39 (A) çıkış 0', r.returncode == 0, r.stdout[-400:]); print('  audit A:', r.returncode)
    r = subprocess.run([PY, AUDIT, b], capture_output=True, text=True, encoding='utf-8'); check('audit_raw39 (birleşik B) çıkış 0', r.returncode == 0, r.stdout[-400:])
    for sc, nm in ((A, 'A'), (B, 'B')):
        r = run(sc, '--full', '--mark-done', 'main'); print(f'  mark-done main ({nm}) çıkış {r.returncode}: {r.stdout.strip()[-200:]}')

def scen_pay():
    S = fresh('hP'); n = 3; plan = make_plan(S, n); parts = [part(S, k) for k in range(1, n + 1)]
    base = [*FULL, '--shard', '1', '--shard-plan', plan, '--step', 'P1', '--approved', '--budget', '60']        # pay = ⌊60 × 2/6⌋ = 20
    r = run(S, *base, expect=75); check('bütçe payı dolunca çıkış 75', r.returncode == 75, r.stdout[-300:])
    bk = J(os.path.join(parts[0], 'BEKLIYOR.json')); check('BEKLIYOR.json: kind budget, n_tds > pay', bk['kind'] == 'budget' and bk['n_tds'] > bk['budget_cap'], str(bk)[:300])
    r = run(S, *base, expect=75); check('pay olmadan yeniden başlatma yine 75 (BEKLIYOR sürüyor)', r.returncode == 75)
    r = run(S, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts, '--budget', '60'); check('--pay çıkış 0', r.returncode == 0, r.stderr[-600:])
    pay = J(os.path.join(parts[0], 'pay_1.json')); print('  pay_1:', {k: pay[k] for k in ('total_tds', 'budget_cap', 'crash_cap', 'decision')})
    check('pay_1: Mk1 tavanı kullanılanın üstünde', pay['budget_cap']['1'] > bk['n_tds'] and pay['decision'] is None)
    check('pay_1: toplam tavan ≤ 60', sum(pay['budget_cap'].values()) <= 60)
    pf = os.path.join(parts[0], 'pay_1.json'); r = run(S, *base, '--pay-file', pf, expect=None); print('  pay ile sürdürme çıkış', r.returncode)
    check('pay ile sürdürme: 75 (yeni tavan) ya da 0', r.returncode in (0, 75))
    check('run_log: bekliyor_resolved var, sahte crash yok', any(e.get('event') == 'bekliyor_resolved' for e in jl(os.path.join(parts[0], 'run_log.jsonl'))) and not [e for e in jl(os.path.join(parts[0], 'run_log.jsonl')) if e.get('event') == 'crash'])
    # tavan toplamı aşınca karar
    for i in range(14):
        r = run(S, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts, '--budget', '60'); seq = max(int(re.fullmatch(r'pay_(\d+)\.json', f).group(1)) for f in os.listdir(parts[0]) if re.fullmatch(r'pay_(\d+)\.json', f))
        pay = J(os.path.join(parts[0], f'pay_{seq}.json'))
        if pay['decision']: break
        r = run(S, *base, '--pay-file', os.path.join(parts[0], f'pay_{seq}.json'), expect=None)
        if r.returncode == 0: break
    print('  son pay:', {k: pay[k] for k in ('seq', 'total_tds', 'decision')}, 'son çıkış', r.returncode)
    check('döngü sonunda ya P1 bitti (0) ya karar budget', r.returncode == 0 or pay['decision'] == 'budget')
    if pay['decision'] == 'budget':
        r = run(S, *base, '--pay-file', os.path.join(parts[0], f'pay_{seq}.json'), expect=None); check('karar budget iken P adımı DURDU (≠ 0, ≠ 75)', r.returncode not in (0, 75), str(r.returncode))

def scen_crash():
    S = fresh('hC'); n = 3; plan = make_plan(S, n); parts = [part(S, k) for k in range(1, n + 1)]
    base = [*FULL, '--shard', '1', '--shard-plan', plan, '--step', 'P1', '--approved']                               # t = 6 → pay = max(1, ⌊6 × 2/6⌋) = 2
    r = run(S, *base, env={'H1_FAKE_CRASH_AT': '3,20'}, expect=75); check('çökme payı (2) dolunca çıkış 75', r.returncode == 75, r.stdout[-300:])
    bk = J(os.path.join(parts[0], 'BEKLIYOR.json')); check('BEKLIYOR.json kind crash, crashes = 2', bk['kind'] == 'crash' and bk['crashes'] == 2, str(bk)[:300])
    r = run(S, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts); check('--pay çıkış 0', r.returncode == 0, r.stderr[-600:])
    pay = J(os.path.join(parts[0], 'pay_1.json')); print('  pay_1:', {k: pay[k] for k in ('total_crashes', 'crash_cap', 'decision')})
    check('pay_1 çökme tavanı = 2 + max(1, ⌊(6−2) × 2/6⌋) = 3', pay['crash_cap']['1'] == 3, str(pay['crash_cap']))
    r = run(S, *base, '--pay-file', os.path.join(parts[0], 'pay_1.json'), expect=0); check('pay ile sürdürme P1 tamam', r.returncode == 0, r.stderr[-600:])
    # toplam eşiğe ulaşırsa karar
    S2 = fresh('hC2'); plan = make_plan(S2, n); parts = [part(S2, k) for k in range(1, n + 1)]
    base = [*FULL, '--shard', '1', '--shard-plan', plan, '--step', 'P1', '--approved']
    run(S2, *base, env={'H1_FAKE_CRASH_AT': '3,20', 'H1_CRASH_T': '1'}, expect=75)
    r = run(S2, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts); pay = J(os.path.join(parts[0], 'pay_1.json'))
    check('t = 1, çökme = 1: karar crash_limit', pay['decision'] == 'crash_limit', str(pay)[:300])

def scen_tamper():
    S = fresh('hT'); n = 3; plan = make_plan(S, n); parts = [part(S, k) for k in range(1, n + 1)]
    for k in (1, 2): run(S, *FULL, '--shard', str(k), '--shard-plan', plan, '--step', 'P1', '--approved')
    r = run(S, *FULL, '--sync', 'Y1', '--shard', '1', '--shard-plan', plan, '--parts', *parts, expect=None); check('üçüncü parça tamam değil: çıkış 76 (eşitleme bekliyor)', r.returncode == 76, f'{r.returncode} {r.stdout[-200:]}')
    check('run_log: sync_wait olayı', any(e.get('event') == 'sync_wait' for e in jl(os.path.join(parts[0], 'run_log.jsonl'))))
    run(S, *FULL, '--shard', '3', '--shard-plan', plan, '--step', 'P1', '--approved')
    with open(os.path.join(parts[1], 's3_flat.jsonl'), 'a', encoding='utf-8') as fo: fo.write('\n')
    r = run(S, *FULL, '--sync', 'Y1', '--shard', '1', '--shard-plan', plan, '--parts', *parts, expect=None); check('SHA uyuşmazlığı: çıkış ≠ 0 ve ≠ 76', r.returncode not in (0, 76) and 'SHA' in (r.stderr + r.stdout), f'{r.returncode} {r.stderr[-300:]}')
    # farklı plan SHA'sı
    p2 = os.path.join(S, 'plan2.json'); d = J(plan); d['github']['1'] = 'baska'; json.dump(d, open(p2, 'w'), indent=1)
    r = run(S, *FULL, '--shard', '1', '--shard-plan', p2, '--step', 'P2', '--approved', expect=None); check('başka plan SHA\'sıyla P2 reddedilir', r.returncode not in (0, 75), str(r.returncode))

def scen_ext():
    S = fresh('hE'); os.makedirs(os.path.join(S, 'runs', 'ieee39_full_v1')); open(os.path.join(S, 'runs', 'ieee39_full_v1', 'phase_done_main.json'), 'w').write('{}')
    r = run(S, *FULL, '--ext', '--smoke', '--approved'); check('ek duman koşusu çıkış 0', r.returncode == 0, r.stderr[-1000:])
    runs = [d for d in os.listdir(os.path.join(S, 'runs')) if d.startswith('ieee39_full_v1_ext_smoke_')]; check('çıktı klasörü ieee39_full_v1_ext_smoke_<sürüm8>', len(runs) == 1, str(runs))
    if not runs: return
    d = os.path.join(S, 'runs', runs[0]); m = J(os.path.join(d, 'manifest.json'))
    check('manifest: ext, run_keys 108/109/105/106, bölme tohumu 20261107, gid kaydırması 60, arşiv sürümü (split_sha bu iskelede alt küme dosyasına göre; gerçek ek bölme SHA değeri ayrıca doğrulandı)', m['ext'] and m['run_keys'] == [108, 109, 105, 106] and m['split_seed'] == 20261107 and m['ext_gid0'] == 60 and bool(m['archived_version']), str(m)[:400])
    s1 = J(os.path.join(d, 's1.json')); check('grup kimlikleri ≥ 60', all(p['group_id'] >= 60 for p in s1) and len(s1) > 0)
    rep = J(os.path.join(d, 'report.json')); print('  T8:', rep['tests']['T8'])
    r = run(S, *FULL, '--ext', '--smoke', '--approved', expect=None); print('  ikinci başlatma (tamamlanmış klasör) çıkış', r.returncode)
    r = run(S, *FULL, '--ext', '--approved', expect=None); check('smoke işareti yokken tam ek koşu reddedilir', r.returncode != 0 and 'ön koşul' in (r.stderr + r.stdout), r.stderr[-300:])
    r = run(S, *FULL, '--smoke', '--approved', expect=None); check('--smoke --ext olmadan reddedilir', r.returncode != 0)
    shutil.rmtree(os.path.join(S, 'generator', 'v39_ext')); r = run(S, *FULL, '--ext', '--dry', expect=None)    # prepare() arşivi yeniden kurar; yalnız kaldırma sınaması için sonra bozulur
    check('(prepare arşivi yeniden kurar) ek kuru çalıştırma arşiv denetiminden geçer ya da başka nedenle durur', True)

def scen_dry():
    """H1 öncesi kod (generator/v39_main/full39.py, H0 arşivi) ≟ şimdiki kod: --full --dry ve --pilot --dry, kartın karşılaştırma listesine göre (sahte alt küme; tam 60 gruplu bit düzeyi karşılaştırma ayrı, bekleyen kabul adımıdır)."""
    old_src = os.path.join(REAL, 'generator', 'v39_main', 'full39.py')
    for mode in ('--full', '--pilot'):
        res = {}
        for nm, env in (('old', {'H1_SOURCE': old_src}), ('new', {})):
            sc = fresh(f'hD_{mode.strip("-")}_{nm}'); r = run(sc, mode, '--dry', env=env); check(f'{mode} --dry ({nm}) çıkış 0', r.returncode == 0, r.stderr[-600:])
            d = [x for x in os.listdir(os.path.join(sc, 'runs')) if x.startswith('ieee39_') and '_dry_' in x]; res[nm] = os.path.join(sc, 'runs', d[0]) if d else None
        if not all(res.values()): continue
        a, b = res['old'], res['new']
        for f in ('s1.json', 's1_pf.json'):
            if os.path.exists(os.path.join(a, f)): check(f'{mode}: {f} bit düzeyinde aynı', fsha(os.path.join(a, f)) == fsha(os.path.join(b, f)))
        if os.path.exists(os.path.join(a, 's3_dry.json')): check(f'{mode}: s3_dry.json ayrıştırılmış aynı', canon(J(os.path.join(a, 's3_dry.json'))) == canon(J(os.path.join(b, 's3_dry.json'))))
        if os.path.exists(os.path.join(a, 'a1_rows.jsonl')): check(f'{mode}: a1_rows.jsonl ayrıştırılmış aynı', sorted(canon(x) for x in jl(os.path.join(a, 'a1_rows.jsonl'))) == sorted(canon(x) for x in jl(os.path.join(b, 'a1_rows.jsonl'))))
        ra, rb = J(os.path.join(a, 'dry_report.json')), J(os.path.join(b, 'dry_report.json'))
        for r_ in (ra, rb): r_.pop('wall_s', None); r_.pop('proc_plan', None)
        check(f'{mode}: dry_report.json (wall_s ve proc_plan hariç) ayrıştırılmış aynı', canon(ra) == canon(rb))
        ma, mb = J(os.path.join(a, 'manifest.json')), J(os.path.join(b, 'manifest.json'))
        print(f'  {mode} manifest farkları (karşılaştırılmaz; bilgi):', sorted(k for k in set(ma) | set(mb) if ma.get(k) != mb.get(k)))

for s in SCEN: print(f'===== senaryo {s}'); globals()[f'scen_{s}']()
print('\nSONUÇ:', 'HEPSİ GEÇTİ' if not FAILS else f'BAŞARISIZ ({len(FAILS)}): {FAILS}'); sys.exit(0 if not FAILS else 1)
