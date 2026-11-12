import os, sys, importlib.util
D = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('integ', os.path.join(D, 'integ_lib.py')); IL = importlib.util.module_from_spec(spec); spec.loader.exec_module(IL)
LA = IL.LA; root = os.path.join(sys.argv[1], 'outguard'); L = IL.build(root, False)
for rel in ('runs/static_a_abcdef01/sub', 'RUNS/STATIC_B_ABCDEF01/sub', 'runs/full_v1/x', 'On_Kayit/x', 'runs/ieee14_graph_v1/x', 'runs/m1_dsa_v1/x'):
    p = os.path.join(root, *rel.split('/'))
    try: LA.run_audit(L, p, 'all'); r = 'ACCEPTED'
    except SystemExit as e: r = 'refused'
    print(rel, r, 'exists_after=', os.path.exists(p))
