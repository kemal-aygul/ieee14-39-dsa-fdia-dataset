# Ham T13/T15 kayıtlarının bağımsız denetimi (Tanımlar v1.2 §12, B4). Üretim çekirdeğini içe aktarmaz.
# Girdi: <koşu klasörü>/t15_probes.jsonl, t13_repro.jsonl, report.json. Çıktı: <koşu klasörü>/audit.json
#   python audit_raw.py ../runs/codetest_v12
import os, sys, json

def rows(path): return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]

if __name__ == '__main__':
    run = sys.argv[1]
    rep = json.load(open(os.path.join(run, 'report.json'), encoding='utf-8'))['tests']
    R = rows(os.path.join(run, 't15_probes.jsonl'))
    last = [r['probes'][-1]['res'] for r in R]
    incons = sum(l != 'fail' and l != r['expect'] for l, r in zip(last, R))
    per = {}
    for l, r in zip(last, R): per.setdefault(r['key'], []).append(l != 'fail')
    t15 = dict(checks=len(R), inconsistencies=incons, complete_searches=sum(all(v) for v in per.values()),
               unresolved_fail=last.count('fail'), n_tds=sum(len(r['probes']) for r in R))
    t15_match = all(t15[k] == rep['T15'][k] for k in t15)
    R13 = rows(os.path.join(run, 't13_repro.jsonl'))
    st = [r for r in R13 if r['part'] == 'static']; td = [r for r in R13 if r['part'] == 'tds']
    if len(st) == 1 and 'run1' in st[0]: static_same = st[0]['run1'] == st[0]['run2']                       # kod sınaması biçimi
    else: static_same = len(st) == 1 and all(all(v for k, v in s.items() if k != 'op') for s in st[0]['points'])  # tam üretim biçimi (T13a)
    tds_same = len(td) == 1 and json.dumps(td[0]['orig_probes']) == json.dumps(td[0]['repro_probes'])
    if 'T13_static' in rep: t13_match = static_same == rep['T13_static']['pass_'] and tds_same == rep['T13_tds']['pass_']
    else: t13_match = (static_same and tds_same) == rep['T13']['pass_']
    out = dict(t15=t15, t15_matches_report=t15_match, t13_static_same=static_same, t13_tds_same=tds_same, t13_matches_report=t13_match,
               pass_=t15_match and t13_match and incons == 0 and static_same and tds_same)
    json.dump(out, open(os.path.join(run, 'audit.json'), 'w', encoding='utf-8'), indent=1)
    print(out)
    sys.exit(0 if out['pass_'] else 1)
