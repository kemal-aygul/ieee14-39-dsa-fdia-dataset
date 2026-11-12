# Gate round 2: TEST-group anchor row labelled 'val' / 'train' in points.json -> exporter must not retain or use its vector; auditor behaviour.
import os, sys, json, io, contextlib, importlib.util
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('integ', os.path.join(D, 'integ_lib.py')); IL = importlib.util.module_from_spec(spec); spec.loader.exec_module(IL)
LA, AL, ST = IL.LA, IL.AL, IL.ST
for lab in ('val', 'train'):
    root = os.path.join(sys.argv[1], 'mis_' + lab); L = IL.build(root, False)
    pp = os.path.join(root, 'runs', f'full_v1_ext_{ST.V8}', 'points.json'); d = json.load(open(pp))
    tg = [g for g, s in ST.SPLIT.items() if s == 'test'][0]
    row = next(p for p in d['points'] if p['group_id'] == tg and p['event_type'] == 'none'); row['split'] = lab
    json.dump(d, open(pp, 'w')); ST.write_sa_manifest(root)
    seen = []; orig = LA.check2
    def spy(D_):
        seen.extend((p['op_id'], p['split'], 'pv' in p or 'alpha' in p) for p in D_.points if p['group_id'] == tg and p.get('event_type') == 'none')
        return orig(D_)
    LA.check2 = spy
    out = os.path.join(root, 'runs', 'ieee14_leakage_v1'); rep = LA.run_audit(L, out, 'all'); LA.check2 = orig
    c2 = rep['checks']['check2']
    print(f'== test g{tg} anchor labelled {lab!r}: rows seen by check2 (op, label, vector retained) = {seen}')
    print(f'   exporter: anchors_by_split={c2["anchors_by_split"]} skipped={c2["anchors_skipped_label_ne_authority"]} train_n={c2.get("n_train_anchors")} val_n={c2["splits"]["val"]["n"]} pass={ {k: v["pass_"] for k, v in rep["checks"].items()} }')
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): code = AL.main([out, '--system', 'ieee14', '--repo-root', root, '--near-dup-rule', 'binom'])
    a = json.load(open(os.path.join(out, 'audit.json'), encoding='utf-8'))
    print(f'   auditor: exit {code} verdict {a["verdict"]} failed {a["failed"]} unverified {a["unverified"][:2]} hygiene {a["report_hygiene"]["status"]}')
