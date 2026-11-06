# IEEE39 ham T13/T15 dosyalarının bağımsız denetimi (audit_raw.py'nin κ başına uyarlaması; gen_core39 içe aktarılmaz).
# Kod sınaması ve pilot/tam üretim düzenini okur: t15_probes.jsonl (κ alanlı), t13_repro.jsonl (statik + κ başına bir TDS satırı).
#   python audit_raw39.py <koşu klasörü>      → <klasör>/audit.json
#   python audit_raw39.py <parça klasörü> --shard   H1 (plan §5.8, talimat §3): dağıtık üretimin makine parçası: phase_done_P4.json SHA'ları; bu makinenin T15 denetimleri
#       (sync_Y3.json'daki iş listesiyle birebir, tutarsızlık yok); T13 statik kayıtları (çapaların kendi makinesinde) ve (op13 bu makinedeyse) κ başına TDS kaydı → <klasör>/audit.json
#       (parça klasöründe report.json yoktur; küresel ölçütler — κ başına ≥ 15 tam arama, T13 tek statik kayıt — birleştirmede, tek koşu denetimiyle sınanır). Çıkış 0 = geçti.
import os, sys, json, hashlib

def jl(p): return [json.loads(l) for l in open(p, encoding='utf-8')]

def shard_audit(run):
    J = lambda n: json.load(open(os.path.join(run, n), encoding='utf-8'))
    pdf = os.path.join(run, 'phase_done_P4.json')
    if not os.path.exists(pdf): out = dict(pass_=False, reason='phase_done_P4.json yok (parça tamamlanmamış)'); json.dump(out, open(os.path.join(run, 'audit.json'), 'w', encoding='utf-8'), indent=1); print(out); return 1
    pd = J('phase_done_P4.json'); k = pd['shard']
    def ok_file(n, h):
        p = os.path.join(run, n)
        if not os.path.exists(p): return False
        data = open(p, 'rb').read(); sz = pd.get('sizes', {}).get(n)
        if sz is None: return hashlib.sha256(data).hexdigest() == h
        return len(data) == sz and hashlib.sha256(data).hexdigest() == h
    bad = [n for n, h in pd['files'].items() if not ok_file(n, h)]
    s3 = J('sync_Y3.json'); man = J('manifest.json'); kids = man['kappa']
    mine = [j for j in s3['t15']['jobs'] if j['owner'] == k]; rows = jl(os.path.join(run, 't15_probes.jsonl')) if os.path.exists(os.path.join(run, 't15_probes.jsonl')) else []
    match = len(rows) == len(mine) and all(r['key'] == j['key'] and r['expect'] == j['expect'] and r['kappa'] == j['kappa'] for r, j in zip(rows, mine))
    incons = sum(r['probes'][-1]['res'] not in ('fail', r['expect']) for r in rows)
    t13 = jl(os.path.join(run, 't13_repro.jsonl')) if os.path.exists(os.path.join(run, 't13_repro.jsonl')) else []
    st = [r for r in t13 if r['part'] == 'static_shard']; td = [r for r in t13 if r['part'] == 'tds']; op13 = s3['t13']['op13']
    want = [e['op'] for e in s3['t13']['pk'] if e['owner'] == k]
    if op13: static_ok = len(st) == 1 and [e['point']['op'] for e in st[0]['points']] == want and all(all(v for kk, v in e['point'].items() if kk != 'op') for e in st[0]['points'])
    else: static_ok = not st
    kk = [r['kappa'] for r in td]
    if op13 and s3['t13']['op13_owner'] == k: tds_ok = len(td) == len(kids) and sorted(kk) == sorted(kids) and all(json.dumps(r['orig_probes']) == json.dumps(r['repro_probes']) for r in td)
    else: tds_ok = not td
    out = dict(shard=k, files_checked=len(pd['files']), sha_mismatch=bad, t15_rows=len(rows), t15_jobs_expected=len(mine), t15_matches_sync=match, t15_inconsistencies=incons,
               t13_static_ok=static_ok, t13_tds_ok=tds_ok, t13_tds_rows=len(td), pass_=not bad and match and incons == 0 and static_ok and tds_ok)
    json.dump(out, open(os.path.join(run, 'audit.json'), 'w', encoding='utf-8'), indent=1); print(out); return 0 if out['pass_'] else 1

if __name__ == '__main__':
    if '--shard' in sys.argv: sys.exit(shard_audit([a for a in sys.argv[1:] if not a.startswith('--')][0]))
    run = sys.argv[1]; rep = json.load(open(os.path.join(run, 'report.json'), encoding='utf-8'))['tests']
    rows = jl(os.path.join(run, 't15_probes.jsonl'))
    def summ(rs):
        incons = sum(r['probes'][-1]['res'] not in ('fail', r['expect']) for r in rs); comp = {}
        for r in rs: comp.setdefault(r['key'], []).append(r['probes'][-1]['res'] != 'fail')
        return dict(checks=len(rs), inconsistencies=incons, complete_searches=sum(all(v) for v in comp.values()),
                    unresolved_fail=sum(r['probes'][-1]['res'] == 'fail' for r in rs), n_tds=sum(len(r['probes']) for r in rs))
    t15 = summ(rows); by_k = {k: summ([r for r in rows if r['kappa'] == k]) for k in sorted({r['kappa'] for r in rows})}
    t15_match = all(rep['T15'][k] == v for k, v in t15.items()) and all(rep['T15']['by_kappa'].get(k) == v for k, v in by_k.items())
    t13 = jl(os.path.join(run, 't13_repro.jsonl'))
    st = [r for r in t13 if r['part'] == 'static']; td = [r for r in t13 if r['part'] == 'tds']
    if 'run1' in st[0]: static_same = len(st) == 1 and st[0]['run1'] == st[0]['run2']                    # kod sınaması düzeni
    else: static_same = len(st) == 1 and all(all(v for k, v in s.items() if k != 'op') for s in st[0]['points'])
    kappas = [r['kappa'] for r in td]
    tds_same = len(td) >= 1 and len(set(kappas)) == len(kappas) and all(json.dumps(r['orig_probes']) == json.dumps(r['repro_probes']) for r in td)
    if 'T13_static' in rep: t13_match = static_same == rep['T13_static']['pass_'] and tds_same == rep['T13_tds']['pass_'] and len(td) == rep['T13_tds']['n']
    else: t13_match = (static_same and tds_same) == rep['T13']['pass_']
    out = dict(t15=t15, t15_by_kappa=by_k, t15_matches_report=t15_match, t13_static_same=static_same, t13_tds_same=tds_same,
               t13_rows=len(td), t13_kappas=kappas, t13_matches_report=t13_match,
               pass_=t15_match and t13_match and t15['inconsistencies'] == 0 and static_same and tds_same)
    json.dump(out, open(os.path.join(run, 'audit.json'), 'w', encoding='utf-8'), indent=1)
    print(out)
    sys.exit(0 if out['pass_'] else 1)
