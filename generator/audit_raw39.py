# IEEE39 ham T13/T15 dosyalarının bağımsız denetimi (audit_raw.py'nin κ başına uyarlaması; gen_core39 içe aktarılmaz).
# Kod sınaması ve pilot/tam üretim düzenini okur: t15_probes.jsonl (κ alanlı), t13_repro.jsonl (statik + κ başına bir TDS satırı).
#   python audit_raw39.py <koşu klasörü>      → <klasör>/audit.json
import os, sys, json

def jl(p): return [json.loads(l) for l in open(p, encoding='utf-8')]

if __name__ == '__main__':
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
