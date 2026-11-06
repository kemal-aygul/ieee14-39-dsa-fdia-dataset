"""IEEE39 pilot dondurma yazıcısı, kullanıcı kararı + sapma kaydı yolu (sapma kaydı P1 §5).

`full39.py --finalize-freeze` pilot ölçütlerinden biri geçmediğinde (go_to_user = true) dondurmayı reddeder
(full39.py:420) ve D-8 gereği `full39.py` dondurmaya kadar değişmez. Bu betik o reddin yerine yalnız şu
durumda dondurma kaydı yazar: geçmeyen tek ölçüt `floor` ve bunun için dondurulmuş bir sapma kaydı + açık
kullanıcı kararı var. Aday dosya birebir kopyalanır; full39.py:418 (sürüm), :419 (done) ve :421 (S* var)
denetimleri aynen uygulanır. TDS yok. Yalnız standart kütüphane (ANDES yüklenmez).

Kullanım:
  python generator/freeze39_karar.py --check  --user-decision "<metin>" --decision-date YYYY-MM-DD \
      --deviation-record on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md --crash-threshold N --crash-threshold-approval "<metin>"
  python generator/freeze39_karar.py --approved <aynı argümanlar>      # yazar; üzerine yazmaz
"""
import hashlib, json, os, sys, time

ACCEPTED_FAILURES = ['floor']           # sapma kaydı P1 yalnız bu ölçütü kapsar
RECORD_NAME = 'IEEE39_PILOT_SAPMA_KAYDI_P1.md'   # yalnız bu kayıt kabul edilir
MIN_KAPPA = 3                           # v0.2 §5.3 kural 6 / sözleşme :355: 3'ten az κ ⇒ durur (P1 kapsamı dışında)
REQUIRED = ('kappa_set', 'S_star', 'crash_threshold', 'crit_gen_by_kappa', 'crit_gen_count_unit',
            'p_crit_frozen', 'dominance_share', 'fallback_variable_by_kappa')   # tam üretimin beklediği alanlar (full39.py:443)


def argval(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else default


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def fail(msg):
    sys.exit('freeze39_karar: ' + msg)


def main():
    repo = os.path.abspath(argval('--repo', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))
    gen = os.path.join(repo, 'generator')
    out = os.path.join(repo, 'runs', 'ieee39_pilot_v1')
    freeze = os.path.join(repo, 'on_kayit', 'ieee39_freeze.json')
    check = '--check' in sys.argv
    if not check and '--approved' not in sys.argv:
        fail('yazmak için kullanıcı onayı gerekir: --approved (ya da yalnız denetim: --check)')

    decision, date = argval('--user-decision'), argval('--decision-date')
    dev, ct = argval('--deviation-record'), argval('--crash-threshold')
    if not decision or not date: fail('--user-decision ve --decision-date zorunlu')
    try: time.strptime(date, '%Y-%m-%d')
    except ValueError: fail('--decision-date YYYY-MM-DD olmalı')
    if not dev: fail('--deviation-record zorunlu')
    if ct is None or not ct.isdigit() or int(ct) < 1: fail('--crash-threshold zorunlu ve pozitif tam sayı olmalı (açık onay)')
    ct_ok = argval('--crash-threshold-approval')
    if not ct_ok: fail('--crash-threshold-approval zorunlu (kullanıcının çökme eşiği onay metni)')
    dev_abs = os.path.normpath(os.path.join(repo, dev))
    if os.path.dirname(dev_abs) != os.path.join(repo, 'on_kayit'): fail('sapma kaydı on_kayit/ altında olmalı: ' + dev)
    if os.path.basename(dev_abs) != RECORD_NAME: fail(f'sapma kaydı yalnız on_kayit/{RECORD_NAME} olabilir: ' + dev)
    if not os.path.isfile(dev_abs): fail('sapma kaydı yok: ' + dev)

    cand_p, rep_p, log_p = (os.path.join(out, n) for n in ('ieee39_freeze_candidate.json', 'report.json', 'run_log.jsonl'))
    for p in (cand_p, rep_p, log_p):
        if not os.path.isfile(p): fail('pilot dosyası yok: ' + p)
    if os.path.exists(freeze): fail('dondurma kaydı zaten var; üzerine yazılmaz: ' + freeze)
    dev_txt = open(dev_abs, encoding='utf-8').read()
    for nm, p in (('ieee39_freeze_candidate.json', cand_p), ('report.json', rep_p)):
        if sha(p) not in dev_txt: fail(f'sapma kaydı bu {nm} dosyasına bağlı değil (SHA-256 {sha(p)} kayıtta yok)')
    cand = json.load(open(cand_p, encoding='utf-8'))
    rep = json.load(open(rep_p, encoding='utf-8'))

    # full39.py:418 — aday şimdiki pilot koduna ait olmalı
    hs = hashlib.sha256()
    for f in ('gen_core39.py', 'full39.py'): hs.update(open(os.path.join(gen, f), 'rb').read())
    if cand.get('pilot_generator_version') != hs.hexdigest():
        fail('aday başka bir kod sürümüne ait (pilot_generator_version ≠ şimdiki generator_version)')
    # full39.py:419 — pilot temiz bitmiş olmalı (pid'li olaylar koşunun kendisinindir)
    ev = [json.loads(l) for l in open(log_p, encoding='utf-8') if l.strip()]
    ev = [e for e in ev if 'pid' in e]
    if not ev or ev[-1].get('event') != 'done': fail("pilot temiz bitmemiş (run_log son olayı 'done' değil)")
    # full39.py:421 — S* olmalı
    if cand.get('S_star') is None: fail('aday S* içermiyor')
    if (rep.get('manifest') or {}).get('generator_version') != cand.get('pilot_generator_version'): fail('report.json manifest sürümü ≠ aday sürümü')

    # go_to_user denetiminin yerine: geçmeyen ölçütler tam olarak kabul edilenler olmalı
    pil = rep.get('pilot') or {}
    crit = pil.get('criteria') or {}
    failed = sorted(k for k, v in crit.items() if not (v if isinstance(v, bool) else v[-1]))
    if not pil.get('go_to_user'): fail('go_to_user = false: bu betik değil, full39.py --finalize-freeze kullanılır')
    if failed != ACCEPTED_FAILURES: fail(f'geçmeyen ölçütler {failed}; sapma kaydı yalnız {ACCEPTED_FAILURES} kapsar')
    fl = crit.get('floor') or [0]
    if fl[0] < MIN_KAPPA or len(cand.get('kappa_set') or []) < MIN_KAPPA:
        fail(f'{MIN_KAPPA} κ altı (az κ): v0.2 §5.3 kural 6 gereği üretim durur; P1 bu durumu kapsamaz')
    # aday ve rapor tutarlı olmalı (aday kendi raporunun ürünü)
    if cand['kappa_set'] != pil.get('kept_kappa') or cand['S_star'] != (pil.get('pair_selection') or {}).get('selected'):
        fail('aday ile report.json tutarsız (kappa_set / S_star)')
    miss = [k for k in REQUIRED if k not in cand]
    if miss: fail(f'adayda eksik alan: {miss}')

    frozen = dict(cand)
    if int(ct) != cand['crash_threshold']:
        frozen.update(crash_threshold=int(ct), crash_threshold_source='freeze39_karar.py --crash-threshold (onaylayan)')
    else:
        frozen.update(crash_threshold_source='aday önerisi, kullanıcı onayıyla (freeze39_karar.py --crash-threshold)')
    frozen.update(crash_threshold_approval=ct_ok)
    frozen.update(status='frozen', candidate_sha256=sha(cand_p), report_sha256=sha(rep_p),
                  finalized=time.strftime('%Y-%m-%d %H:%M:%S'),
                  freeze_path='user_decision_with_deviation_record', failed_criteria=failed,
                  user_decision=decision, user_decision_date=date,
                  deviation_record=os.path.relpath(dev_abs, repo).replace(os.sep, '/'), deviation_record_sha256=sha(dev_abs),
                  freeze_writer='generator/freeze39_karar.py', freeze_writer_sha256=sha(os.path.abspath(__file__)))
    if check:
        print(json.dumps({k: frozen[k] for k in ('kappa_set', 'S_star', 'crash_threshold', 'failed_criteria', 'deviation_record',
                                                 'deviation_record_sha256', 'user_decision', 'user_decision_date')}, ensure_ascii=False, indent=1))
        print('denetim geçti; yazılmadı (--check)')
        return
    try: fo = open(freeze, 'x', encoding='utf-8')
    except FileExistsError: fail('dondurma kaydı zaten var; üzerine yazılmaz: ' + freeze)
    with fo: json.dump(frozen, fo, indent=1, ensure_ascii=False)
    with open(log_p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), event='freeze_written_karar', writer='freeze39_karar.py',
                                freeze_sha=sha(freeze), crash_threshold=frozen['crash_threshold'],
                                deviation_record_sha256=frozen['deviation_record_sha256']), ensure_ascii=False) + '\n')
    print('yazıldı', freeze, sha(freeze))


if __name__ == '__main__':
    main()
