import json, sys, collections
p = sys.argv[1]
d = json.load(open(p, encoding='utf-8'))['points']
base = set(['alpha','lj','pv','th','V','u','pg','qg','slack_p','slack_q','vmin','vmax','pv2pq','q_resid_viol','h_mismatch','valid','reason','op_id','group_id','band','split','dispatch_id','event_type','G','n_pf','limiter_changes','flat_exit','flat_dev_delta','flat_dev_omega','flat_ok','flat_reason','h_true'])
seen = {}
for it in d:
    if it['split'] != 'train': continue
    et = it['event_type']
    if et in seen: continue
    seen[et] = it
for et, it in seen.items():
    extra = {k: (repr(v)[:150]) for k,v in it.items() if k not in base}
    print(et, it['op_id'], 'extra keys:', extra)
    print('   limiter_changes:', repr(it['limiter_changes'])[:200])
# key set union over all items (keys only)
ks = collections.Counter()
for it in d:
    ks[tuple(sorted(it.keys()))] += 1
for k,v in ks.items(): print(v, [x for x in k if x not in base])
# band values per split counts
c = collections.Counter((it['split'], it['band']) for it in d)
print(sorted(c.items()))
# dispatch_id range per split - counts only
c2 = collections.Counter((it['split'], it['dispatch_id']) for it in d)
print(sorted(c2.items()))
