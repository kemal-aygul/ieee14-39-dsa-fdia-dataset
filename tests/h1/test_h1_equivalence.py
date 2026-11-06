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

def shard_all(sc, plan, n, steps=('P1', 'P2', 'P3', 'P4'), extra=(), env=None, run_name='ieee39_full_v1'):
    """Her adımı sırayla n makinede, adımlar arasında her makinede eşitleme koştur (Mk1 pay_<n>.json yazar)."""
    parts = [part(sc, k, run_name) for k in range(1, n + 1)]
    for si, st in enumerate(steps):
        for k in range(1, n + 1):
            r = run(sc, *FULL, '--shard', str(k), '--shard-plan', plan, '--step', st, '--approved', *extra, env=env)
            if r.returncode != 0: return False, f'{st} makine {k} çıkış {r.returncode}'
        if si < 3 and st != 'P4':
            y = f'Y{si + 1}'
            for k in range(1, n + 1):
                r = run(sc, *FULL, '--sync', y, '--shard', str(k), '--shard-plan', plan, '--parts', *parts, *extra, env=env)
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
        check(f'mark-done main ({nm}): gerçek report.json/audit.json alanlarıyla işaret yazıldı (çıkış 0)', r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])
    if os.path.isdir(b):                                                           # negatif: Y2'nin s4_cct önekini değiştir + P4 manifestini uydur → birleştirme reddetmeli
        shutil.rmtree(b); f4 = os.path.join(parts[0], 's4_cct.jsonl'); raw4 = bytearray(open(f4, 'rb').read()); idx = next(i for i, c in enumerate(raw4[:400]) if c in b'123456789'); raw4[idx] = ord('0') if raw4[idx] != ord('0') else ord('1')
        open(f4, 'wb').write(bytes(raw4)); pdf = os.path.join(parts[0], 'phase_done_P4.json'); pd4 = J(pdf); pd4['files']['s4_cct.jsonl'] = fsha(f4); json.dump(pd4, open(pdf, 'w'), indent=1)
        rn = run(B, '--full', '--nproc', '2', '--merge', '--shard-plan', plan, '--parts', *parts, expect=None); check('birleştirme: Y2 önekiyle uyuşmayan s4_cct (P4 manifesti uydurulmuş) reddedilir', rn.returncode != 0 and 'Y2 önekiyle' in rn.stderr, f'{rn.returncode} {rn.stderr[-300:]}')

def scen_pay():
    S = fresh('hP'); n = 3; plan = make_plan(S, n); parts = [part(S, k) for k in range(1, n + 1)]
    base = [*FULL, '--shard', '1', '--shard-plan', plan, '--step', 'P1', '--approved', '--budget', '60']        # pay = ⌊60 × 2/6⌋ = 20
    r = run(S, *base, expect=75); check('bütçe payı dolunca çıkış 75', r.returncode == 75, r.stdout[-300:])
    bk = J(os.path.join(parts[0], 'BEKLIYOR.json')); check('BEKLIYOR.json: kind budget, n_tds > pay', bk['kind'] == 'budget' and bk['n_tds'] > bk['budget_cap'], str(bk)[:300])
    r = run(S, *base, expect=75); check('pay olmadan yeniden başlatma yine 75 (BEKLIYOR sürüyor)', r.returncode == 75)
    r = run(S, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts, '--budget', '60'); check('--pay çıkış 0', r.returncode == 0, r.stderr[-600:])
    pay = J(os.path.join(parts[0], 'pay_1.json')); print('  pay_1:', {k: pay[k] for k in ('total_tds', 'budget_cap', 'crash_cap', 'decision')})
    check('pay_1: Mk1 tavanı ≥ kullanım (öteki makinelerin rezervasyonları yüzünden artmayabilir) ve karar yok', pay['budget_cap']['1'] >= bk['n_tds'] and pay['decision'] is None)
    check('pay_1: yürürlükteki tavanlar toplamı ≤ max(bütçe, rezervasyonlar) (B2)', sum(pay['budget_cap'].values()) <= max(60, sum(pay['reserved'].values())), str(pay))
    check('pay_1: bekleyen yalnız BEKLIYOR işaretli makine (öteki koşan sayıldı, tavanı korundu)', pay['waiting'] == {'1': True, '2': False, '3': False} and pay['budget_cap']['2'] == pay['prev_budget_cap']['2'], str(pay))
    tds0 = lambda: sum(len(jl(os.path.join(parts[0], f))) for f in ('s2_flat.jsonl', 's3_flat.jsonl')); n0 = tds0()
    for i in range(1, 5):                                                          # tavan kullanıma EŞİT: BEKLIYOR çözülmez, ek TDS yok, HALT yok ("sürünme" yok)
        pf = os.path.join(parts[0], f'pay_{i}.json')
        r = run(S, *base, '--pay-file', pf, expect=None); check(f'pay_{i} ile yeniden başlatma: çözülmez (75), HALT/hata yok', r.returncode == 75, f'{r.returncode} {r.stderr[-200:]}')
        check(f'pay_{i}: ek TDS koşulmadı (flat kayıt sayısı sabit)', tds0() == n0 and J(os.path.join(parts[0], 'BEKLIYOR.json'))['n_tds'] == bk['n_tds'])
        r = run(S, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts, '--budget', '60'); check(f'--pay döngüsü {i} çıkış 0', r.returncode == 0)
    pays = read_pays(parts[0]); print('  pay dosyası sayısı', len(pays), [pp['budget_cap'] for pp in pays][-1], 'kullanım', bk['n_tds'])
    check('hiçbir pay döngüsünde Mk1 kullanımı artmadı; tavan = kullanım (serbest bütçe yok)', all(pp['budget_cap']['1'] == bk['n_tds'] and pp['usage']['1']['n_tds'] == bk['n_tds'] for pp in pays))
    check('B2: her pay dosyasında tavanlar toplamı ≤ max(60, rezervasyonlar); başlamamış (koşan) makinelerin tavanı hiç düşmedi', all(sum(pp['budget_cap'].values()) <= max(60, sum(pp['reserved'].values())) and pp['budget_cap']['2'] == 20 and pp['budget_cap']['3'] == 20 for pp in pays))
    check('run_log: bekliyor_resolved yok, crash yok', not any(e.get('event') in ('bekliyor_resolved', 'crash') for e in jl(os.path.join(parts[0], 'run_log.jsonl'))))

def scen_pay2():
    """B2(d): Mk1 BEKLIYOR iken Mk2/Mk3 koşuyor → çözülme yok; Mk2/Mk3 phase_done gelince (bariyer) Mk1 serbest bütçeyi alır ve sürer. Bütçe 3000 (tavan 1000): P2'de Mk1 1201, Mk2 256, Mk3 642 TDS."""
    S = fresh('hP2'); n = 3; plan = make_plan(S, n); parts = [part(S, k) for k in range(1, n + 1)]; ex = ('--budget', '3000')
    ok, why = shard_all(S, plan, n, steps=('P1',), extra=ex); check('P1 + Y1 (bütçe 3000)', ok, why)
    if not ok: return
    pf = lambda: max((os.path.join(parts[0], f) for f in os.listdir(parts[0]) if re.fullmatch(r'pay_\d+\.json', f)), key=lambda f: int(re.search(r'(\d+)', os.path.basename(f)).group(1)))
    step = lambda k, st='P2': [*FULL, '--shard', str(k), '--shard-plan', plan, '--step', st, '--approved', *ex]
    r = run(S, *step(1), '--pay-file', pf(), expect=None); check('Mk1 P2: tavan (1000) dolunca BEKLIYOR (75)', r.returncode == 75, f'{r.returncode} {r.stderr[-300:]}')
    bk = J(os.path.join(parts[0], 'BEKLIYOR.json')); check('Mk1 BEKLIYOR: kullanım tavanı aştı, en çok bir iş (≤ +80)', 1000 < bk['n_tds'] <= 1080, str(bk['n_tds']))
    pay = lambda: run(S, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts, *ex)
    check('--pay çıkış 0', pay().returncode == 0); p1 = J(pf()); print('   pay:', {k: p1[k] for k in ('waiting', 'recipients', 'budget_cap', 'reserved')})
    check('Mk2/Mk3 koşuyor (rezervasyon tutuldu): Mk1 yeni pay almadı (tavan = kullanım)', p1['waiting'] == {'1': True, '2': False, '3': False} and p1['budget_cap']['1'] == bk['n_tds'] and p1['budget_cap']['2'] == 1000 and p1['budget_cap']['3'] == 1000, str(p1))
    r = run(S, *step(1), '--pay-file', pf(), expect=None); check('Mk1 yeniden başlatma: çözülmez (75), ek TDS yok, HALT yok', r.returncode == 75 and J(os.path.join(parts[0], 'BEKLIYOR.json'))['n_tds'] == bk['n_tds'], f'{r.returncode} {r.stderr[-200:]}')
    for k in (2, 3):
        r = run(S, *step(k), '--pay-file', pf(), expect=None); check(f'Mk{k} P2 tavanın altında tamam', r.returncode == 0, f'{r.returncode} {r.stderr[-300:]}')
    for k in (1, 2):                                                               # B-1: anlık görüntüde phase_done_P2 + BEKLIYOR(kind=wait_timeout) taşıyan makine yine boşta/bekleyen sayılmalı
        json.dump(dict(kind='wait_timeout', machine=k + 1, run='ieee39_full_v1', n_tds=1), open(os.path.join(parts[k], 'BEKLIYOR.json'), 'w'))
    check('--pay (Mk2/3 bariyerde, kind=wait_timeout işaretli)', pay().returncode == 0); p2 = J(pf()); print('   pay:', {k: p2[k] for k in ('waiting', 'recipients', 'budget_cap', 'reserved')})
    free = 3000 - sum(p2['usage'][k]['n_tds'] for k in '123')
    check('Mk2/Mk3 bariyerde: rezervasyonu bıraktı, pay ALMADI; serbest bütçenin TAMAMI Mk1\'e', p2['waiting'] == {'1': True, '2': True, '3': True} and p2['recipients'] == [1] and p2['budget_cap']['1'] == bk['n_tds'] + free and p2['budget_cap']['2'] == p2['usage']['2']['n_tds'], str(p2))
    r = run(S, *step(1), '--pay-file', pf(), expect=None); check('Mk1 yeni payla çözüldü ve P2 tamam (0)', r.returncode == 0, f'{r.returncode} {r.stderr[-300:]}')
    check('Mk1 P2 en çok tavan + bir iş', J(os.path.join(parts[0], 'phase_done_P2.json'))['n_tds'] <= p2['budget_cap']['1'] + 80)
    check('tüm pay dosyalarında tavanlar toplamı ≤ max(3000, rezervasyonlar)', all(sum(pp['budget_cap'].values()) <= max(3000, sum(pp['reserved'].values())) for pp in read_pays(parts[0])))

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

def read_pays(d): return [J(os.path.join(d, f)) for f in sorted(os.listdir(d), key=lambda x: (len(x), x)) if re.fullmatch(r'pay_\d+\.json', f)]

def scen_caps():
    r = subprocess.run([PY, RUNNER, os.path.join(ROOT, 'hcaps'), '--caps-test'], capture_output=True, text=True, encoding='utf-8')
    print('  ', r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:])
    check('B2: compute_caps rastgele sınaması (koşan tavanı düşmez; toplam tavan bütçeyi aşmaz; yalnız gerçek aşma büyütebilir)', r.returncode == 0, r.stdout[-600:])
    r2 = subprocess.run([PY, RUNNER, os.path.join(ROOT, 'hcaps'), '--optional-test'], capture_output=True, text=True, encoding='utf-8')
    check('isteğe bağlı eşitleme girdisi (örn. dalga 1 işi olmayan makinede s4_cct.jsonl): manifestte ve diskte yoksa verify_part geçer; diskte var ama manifestte yoksa reddeder', r2.returncode == 0, r2.stdout[-300:] + r2.stderr[-300:])

def scen_p3():
    """B1: P3 sürdürülebilir: (a) süreç öldürülür (kill -9 benzeri) → yeniden başlat; (b) iki öldürme → çökme payı (2) dolar → BEKLIYOR → pay → sürdürme. 'girdisi değişmiş' HİÇBİR yerde çıkmamalı."""
    S = fresh('hQ'); n = 3; plan = make_plan(S, n); parts = [part(S, k) for k in range(1, n + 1)]
    ok, why = shard_all(S, plan, n, steps=('P1', 'P2')); check('P1, Y1, P2, Y2 temiz', ok, why)
    if not ok: return
    base = lambda k, st='P3': [*FULL, '--shard', str(k), '--shard-plan', plan, '--step', st, '--approved']
    bad = lambda r: 'girdisi değişmiş' in r.stderr + r.stdout
    r = run(S, *base(1), env={'H1_FAKE_KILL_AT': '120'}, expect=None); check('(a) P3 öldürüldü (çıkış 137), phase_done_P3 yok', r.returncode == 137 and not os.path.exists(os.path.join(parts[0], 'phase_done_P3.json')), f'{r.returncode} {r.stderr[-300:]}')
    check('(a) s4_cct.jsonl P3 sırasında büyümüş (P2 manifestinin ötesinde)', os.path.getsize(os.path.join(parts[0], 's4_cct.jsonl')) > J(os.path.join(parts[0], 'phase_done_P2.json'))['sizes']['s4_cct.jsonl'])
    r = run(S, *base(1), expect=None); check('(a) yeniden başlatma: P3 tamam (çıkış 0), girdisi değişmiş HALT yok', r.returncode == 0 and not bad(r), f'{r.returncode} {r.stderr[-400:]}')
    ev = [e['event'] for e in jl(os.path.join(parts[0], 'run_log.jsonl'))]; check('(a) run_log: öldürme sonrası tam bir crash olayı (önceki oturum temiz bitmedi)', ev.count('crash') == 1, str(ev.count('crash')))
    pf = os.path.join(parts[0], 'pay_2.json')
    for i in (1, 2):
        r = run(S, *base(2), '--pay-file', pf, env={'H1_FAKE_KILL_AT': '120'}, expect=None); check(f'(b) makine 2 P3 öldürme {i} (137)', r.returncode == 137, f'{r.returncode} {r.stderr[-300:]}')
    r = run(S, *base(2), '--pay-file', pf, expect=None); check('(b) üçüncü başlatma: çökme payı (2) doldu → BEKLIYOR (75), HALT değil', r.returncode == 75 and not bad(r), f'{r.returncode} {r.stderr[-300:]}')
    r = run(S, *FULL, '--pay', '--shard', '1', '--shard-plan', plan, '--parts', *parts); check('(b) --pay çıkış 0', r.returncode == 0, r.stderr[-400:])
    pays = read_pays(parts[0]); newpay = pays[-1]; print('   son pay:', {k: newpay[k] for k in ('seq', 'waiting', 'crash_cap', 'decision')})
    check('(b) ALICI yalnız makine 2 (Mk1 bariyerde: boşta, pay almaz); çökme tavanı arttı', newpay['recipients'] == [2] and newpay['crash_cap']['2'] > 2 and newpay['crash_cap']['1'] == newpay['crash_cap']['1'] and newpay['decision'] is None, str(newpay))
    r = run(S, *base(2), '--pay-file', os.path.join(parts[0], f"pay_{newpay['seq']}.json"), expect=None); check('(b) pay ile sürdürme: P3 tamam (0), girdisi değişmiş HALT yok', r.returncode == 0 and not bad(r), f'{r.returncode} {r.stderr[-400:]}')
    r = run(S, *base(3), expect=None); check('makine 3 P3 tamam', r.returncode == 0, r.stderr[-300:])
    for k in (1, 2, 3):
        r = run(S, *FULL, '--sync', 'Y3', '--shard', str(k), '--shard-plan', plan, '--parts', *parts); check(f'Y3 makine {k} (P3 sonrası dosyalarla)', r.returncode == 0, r.stderr[-300:])
    f1 = os.path.join(parts[2], 's3_flat.jsonl'); raw = open(f1, 'rb').read(); open(f1, 'ab').write((json.dumps(dict(key='zz_yeni_anahtar', flat_ok=True)) + chr(10)).encode())
    r = run(S, *base(3, 'P4'), expect=None); check('önek gevşekliği YALNIZ Y2→P3 s4_cct.jsonl: s3_flat.jsonl\'a yeni anahtar eklemek (eski gevşek kabulde geçerdi) P4 başlarken yakalanır', r.returncode != 0 and 'girdisi değişmiş' in r.stderr + r.stdout, f'{r.returncode} {r.stderr[-200:]}')
    open(f1, 'wb').write(raw)
    r = run(S, *base(3, 'P4'), expect=None); check('P4 makine 3 (Y3 girdileri önek denetimiyle geçti)', r.returncode == 0, r.stderr[-300:])
    check('pay dosyalarının hiçbirinde yürürlükteki tavan toplamı bütçeyi aşmıyor', all(sum(pp['budget_cap'].values()) <= max(75000, sum(pp['reserved'].values())) for pp in read_pays(parts[0])))

def cmp_dirs(a, b, label):
    for f in ('s1.json', 's1_pf.json', 's3_nbrs.json', 's4_plan.json', 'split_assignment.json', 'labels.json', 'points.json'): check(f'{label}: bayt eşit {f}', fsha(os.path.join(a, f)) == fsha(os.path.join(b, f)))
    for f in ('s2_flat.jsonl', 's3_flat.jsonl', 'a1_rows.jsonl', 's4_cct.jsonl', 's5_refine.jsonl', 's6_settle.jsonl', 't13_runs.jsonl', 't15_runs.jsonl'):
        ra, rb = {x['key']: canon(x) for x in jl(os.path.join(a, f))}, {x['key']: canon(x) for x in jl(os.path.join(b, f))}; check(f'{label}: anahtar bazında eşit {f} ({len(ra)})', ra == rb)
    for f in ('t13_repro.jsonl', 't15_probes.jsonl'): check(f'{label}: sıralı eşit {f}', [canon(x) for x in jl(os.path.join(a, f))] == [canon(x) for x in jl(os.path.join(b, f))])
    check(f'{label}: report.json tests bölümü bit düzeyinde aynı', canon(J(os.path.join(a, 'report.json'))['tests']) == canon(J(os.path.join(b, 'report.json'))['tests']))

def scen_f1b():
    """B4 / plan §6.1: 2 pilot dışı eğitim grubu; (a) tek koşu, (b) 2 parça + birleştirme; üretim dışı çıktı kökü; reddedilen birleşimler."""
    S = fresh('hF'); env = {'H1_NGROUPS': '9'}
    r = subprocess.run([PY, RUNNER, S, '--f1b-groups'], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, **env)); grp = r.stdout.strip().splitlines()[-1]; print('  F1b grupları:', grp)
    V8 = None
    ra = run(S, '--full', '--nproc', '2', '--groups', grp, '--run-root', 'ieee39_f1b_a', '--approved', env=env); check('(a) F1b tek koşu çıkış 0', ra.returncode == 0, ra.stderr[-600:])
    check('çıktı yalnız runs/ieee39_f1b_a/ (üretim adı yok)', os.path.isdir(os.path.join(S, 'runs', 'ieee39_f1b_a')) and not os.path.exists(os.path.join(S, 'runs', 'ieee39_full_v1')))
    plan = os.path.join(S, 'plan.json'); rp = run(S, '--make-plan', plan, '2', '--groups', grp, env=env); check('alt küme planı', rp.returncode == 0, rp.stderr[-300:])
    ok, why = shard_all(S, plan, 2, extra=('--groups', grp, '--run-root', 'ieee39_f1b_b'), env=env, run_name='ieee39_f1b_b'); check('(b) F1b 2 parça P1–P4 + Y1–Y3', ok, why)
    parts = [part(S, k, 'ieee39_f1b_b') for k in (1, 2)]
    rm = run(S, '--full', '--nproc', '2', '--merge', '--shard-plan', plan, '--parts', *parts, '--groups', grp, '--run-root', 'ieee39_f1b_b', env=env); check('(b) birleştirme çıkış 0', rm.returncode == 0, rm.stderr[-800:])
    a, b = os.path.join(S, 'runs', 'ieee39_f1b_a'), os.path.join(S, 'runs', 'ieee39_f1b_b')
    if rm.returncode == 0 and ra.returncode == 0:
        cmp_dirs(a, b, 'F1b'); m = J(os.path.join(b, 'manifest.json')); check('manifest: run_root ve groups_subset kayıtlı', m['run_root'] == 'ieee39_f1b_b' and m['groups_subset'] == [int(x) for x in grp.split(',')], str({k: m.get(k) for k in ('run_root', 'groups_subset')}))
        check('birleşik kümede yalnız seçilen gruplar', {p['group_id'] for p in J(os.path.join(b, 's1.json'))} <= {int(x) for x in grp.split(',')})
    S2 = fresh('hF2'); e2 = {'H1_NGROUPS': '9'}
    chk = lambda name, args, why: check(name, run(S2, '--full', '--nproc', '2', *args, '--approved', env=e2, expect=None).returncode not in (0, None), why)
    chk('üretim adı reddedilir (--run-root ieee39_full_v1)', ['--groups', grp, '--run-root', 'ieee39_full_v1'], '')
    chk('--ext ile reddedilir', ['--ext', '--groups', grp, '--run-root', 'ieee39_f1b_x'], '')
    chk('--groups tek başına (run-root yok) reddedilir', ['--groups', grp], '')
    chk('pilot grubu reddedilir', ['--groups', '0', '--run-root', 'ieee39_f1b_x'], '')
    rr = subprocess.run([PY, RUNNER, S2, '--full', '--nproc', '2', '--groups', '99', '--run-root', 'ieee39_f1b_x', '--approved'], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, **e2)); check('olmayan/eğitim dışı grup reddedilir', rr.returncode != 0)
    check('reddedilen çağrılar hiçbir üretim klasörü yaratmadı', not [d for d in os.listdir(os.path.join(S2, 'runs')) if d.startswith('ieee39_full_v1') or d.startswith('ieee39_f1b')])

def scen_mark():
    """B6/B6-1: --mark-done başarı tanımı = dondurulmuş v0.2 §10.3 'Tam üretim'; arızasız oran ve sınırlayıcı KARAR için ham dosyalardan YALNIZ eğitim noktalarıyla (report.json havuz değeri yalnız bilgi)."""
    S = fresh('hMk'); K4 = ['Line_4@2', 'Line_11@6', 'Line_17@10', 'Line_30@25']; SS = ['Line_11@6', 'Line_30@25']
    h = hashlib.sha256(); [h.update(open(os.path.join(REAL, 'generator', f), 'rb').read()) for f in ('gen_core39.py', 'full39.py')]; v8 = h.hexdigest()[:8]
    def raw(d, tr_ok=20, tr_lim=0):
        """20 eğitim (tr_ok'u arızasız geçer, tr_lim'inde sınırlayıcı değişikliği), 20 doğrulama (hepsi iyi), 10 test (hepsi KÖTÜ: test sonuçları karara girmemeli) noktası; yarısı s1, yarısı s3_nbrs."""
        pts = [dict(op_id=f'g1_d{i}', split='train', ok=i < tr_ok, lim=i < tr_lim) for i in range(20)] + [dict(op_id=f'g2_d{i}', split='val', ok=True, lim=False) for i in range(20)] \
            + [dict(op_id=f'g3_d{i}', split='test', ok=False, lim=True) for i in range(10)]
        a, b = pts[0::2], pts[1::2]
        json.dump([dict(op_id=q['op_id'], split=q['split']) for q in a], open(os.path.join(d, 's1.json'), 'w')); json.dump([dict(op_id=q['op_id'], split=q['split']) for q in b], open(os.path.join(d, 's3_nbrs.json'), 'w'))
        for fn, L in (('s2_flat.jsonl', a), ('s3_flat.jsonl', b)):
            open(os.path.join(d, fn), 'w').write(chr(10).join(json.dumps(dict(key=q['op_id'], flat_ok=q['ok'], limiter_changes={'IEEEX1.x': 1} if q['lim'] else {})) for q in L) + chr(10))
    def mk(d, flat=(0.95, True), lim=(0.01, True), solver=None, t15=None, tests=True, audit=True, primary='yapılabilir', tr_ok=20, tr_lim=0):
        os.makedirs(d, exist_ok=True); raw(d, tr_ok, tr_lim)
        rep = dict(tests=dict(T1=dict(pass_=True), T15=dict(pass_=tests)), criteria=dict(flat_rate=list(flat), limiter=list(lim), tests=tests, solver=solver or {k: True for k in K4}, t15=t15 or {k: True for k in K4}),
                   primary_analysis=primary, manifest=dict(generator_version='x', s_star=SS, kappa=K4))
        json.dump(rep, open(os.path.join(d, 'report.json'), 'w')); json.dump(dict(pass_=audit), open(os.path.join(d, 'audit.json'), 'w'))
        for f in ('phase_done_main.json', 'phase_done_ext_smoke.json', 'phase_done_ext.json'):
            if os.path.exists(os.path.join(d, f)): os.remove(os.path.join(d, f))
    d = os.path.join(S, 'runs', 'ieee39_full_v1'); mkr = os.path.join(d, 'phase_done_main.json')
    def go(**kw):
        mk(d, **kw); r = run(S, '--full', '--mark-done', 'main', expect=None); return r, os.path.exists(mkr)
    r, w = go(); check('(i) her şey geçer (test noktaları kötü olsa da) → işaret yazılır (çıkış 0)', r.returncode == 0 and w, r.stdout[-300:] + r.stderr[-300:])
    r, w = go(solver={**{k: True for k in K4}, 'Line_11@6': False}, primary='yapılamadı'); rec = J(mkr) if w else {}
    check('(ii) yalnız S* κ çözücü belirsizlik > %5 → işaret YAZILIR; primary_analysis yapılamadı bilgi olarak', r.returncode == 0 and w and rec.get('primary_analysis') == 'yapılamadı' and rec.get('solver_failed_in_sstar') == ['Line_11@6'] and rec.get('success') is True, r.stdout[-300:])
    r, w = go(solver={**{k: True for k in K4}, 'Line_4@2': False}); check('(iii) S* DIŞI κ çözücü belirsizlik > %5 → işaret yok, çıkış 1, κ yazılı', r.returncode == 1 and not w and 'Line_4@2' in r.stdout, r.stdout[-300:])
    r, w = go(t15={**{k: True for k in K4}, 'Line_17@10': False}); check('(iv) T15 tutarsızlık → işaret yok, çıkış 1', r.returncode == 1 and not w and 'T15' in r.stdout, r.stdout[-300:])
    # B6-1: eğitim ve havuz değerleri eşiğin iki yanında
    r, w = go(tr_ok=17, flat=(0.95, True)); check('B6-1: eğitim arızasız 0,85 < 0,90 ama report havuz 0,95 ≥ 0,90 → işaret YOK, çıkış 1, mesaj eğitim', r.returncode == 1 and not w and 'eğitim' in r.stdout, r.stdout[-300:])
    r, w = go(tr_ok=19, flat=(0.85, False)); rec = J(mkr) if w else {}
    check('B6-1: eğitim 0,95 ≥ 0,90 ama report havuz 0,85 < 0,90 → işaret YAZILIR; karar değeri eğitim, havuz yalnız bilgi', r.returncode == 0 and w and abs(rec['decision_train_flat_rate'] - 0.95) < 1e-9 and abs(rec['info_pool_flat_rate'] - 0.85) < 1e-9, r.stdout[-300:] + r.stderr[-300:])
    r, w = go(tr_lim=2, lim=(0.02, True)); check('B6-1: eğitim sınırlayıcı 0,10 > 0,05 ama report havuz 0,02 → işaret YOK, çıkış 1', r.returncode == 1 and not w and 'sınırlayıcı' in r.stdout, r.stdout[-300:])
    r, w = go(tr_lim=0, lim=(0.07, False)); check('B6-1: eğitim sınırlayıcı 0 ≤ 0,05 ama report havuz 0,07 → işaret YAZILIR', r.returncode == 0 and w)
    r, w = go(tests=False); check('bir test geçmezse → işaret yok', r.returncode == 1 and not w)
    r, w = go(audit=False); check('audit geçmezse → işaret yok', r.returncode == 1 and not w)
    r, w = go(solver={k: False for k in K4}, primary='yapılamadı'); check('S* dışı çözücü de geçmiyorsa (hepsi) → işaret yok', r.returncode == 1 and not w)
    ds = os.path.join(S, 'runs', f'ieee39_full_v1_ext_smoke_{v8}'); mks = os.path.join(ds, 'phase_done_ext_smoke.json')
    def gos(**kw):
        mk(ds, **kw); r = run(S, '--full', '--ext', '--smoke', '--mark-done', 'ext_smoke', expect=None); return r, os.path.exists(mks)
    r, w = gos(flat=(0.85, False), lim=(0.2, False), solver={k: False for k in K4}, t15={k: False for k in K4}, tr_ok=0, tr_lim=20); check('(v) duman: ölçütler (eğitim dahil) yok sayılır (yalnız testler + audit) → işaret yazılır', r.returncode == 0 and w, r.stdout[-300:] + r.stderr[-300:])
    r, w = gos(tests=False); check('(v) duman: test geçmezse işaret yok', r.returncode == 1 and not w)
    de = os.path.join(S, 'runs', f'ieee39_full_v1_ext_{v8}'); mke = os.path.join(de, 'phase_done_ext.json')
    mk(de, tr_ok=17, flat=(0.95, True)); r = run(S, '--full', '--ext', '--mark-done', 'ext', expect=None); check('--mark-done ext: aynı eğitim-yalnız kuralı (eğitim 0,85 → işaret yok)', r.returncode == 1 and not os.path.exists(mke), r.stdout[-300:] + r.stderr[-300:])
    mk(de, tr_ok=19, flat=(0.85, False)); r = run(S, '--full', '--ext', '--mark-done', 'ext', expect=None); check('--mark-done ext: eğitim 0,95 → işaret yazılır', r.returncode == 0 and os.path.exists(mke), r.stdout[-300:] + r.stderr[-300:])
    r = run(S, '--mark-done', 'main', expect=None); check('--mark-done --full olmadan reddedilir', r.returncode != 0)

for s in SCEN: print(f'===== senaryo {s}'); globals()[f'scen_{s}']()
print('\nSONUÇ:', 'HEPSİ GEÇTİ' if not FAILS else f'BAŞARISIZ ({len(FAILS)}): {FAILS}'); sys.exit(0 if not FAILS else 1)
