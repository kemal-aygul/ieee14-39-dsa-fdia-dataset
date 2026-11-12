# Gate Z1c-L: FULL-SCALE synthetic repo in the real ieee14/ieee39 layout (120 groups, card §2 row totals, real dims from the locked constants.json).
# Synthetic records only; no real record/graph file is read or copied. Real constants.json is read for NB/REF/N_ST/KIND only.
import os, sys, json, shutil, hashlib
import numpy as np
REPO = r'E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset'
ROWS = {'ieee14': (14400, 115262), 'ieee39': (14400, 116800)}
REAL_CONST = {'ieee14': 'runs/static_b_0411896d/constants.json', 'ieee39': 'runs/ieee39_static_b_88d748d4/constants.json'}
LAY = {'ieee14': dict(sa='runs/static_a_0411896d', sb='runs/static_b_0411896d', gd='runs/ieee14_graph_v1', root='on_kayit/analiz_kumesi_kilidi_ieee14.json',
                      sal='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', sbl='on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json', gl='on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json'),
       'ieee39': dict(sa='runs/ieee39_static_a_88d748d4', sb='runs/ieee39_static_b_88d748d4', gd='runs/ieee39_graph_v1_88d748d4', root='on_kayit/analiz_kumesi_kilidi_ieee39.json',
                      sal='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json', sbl='on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json', gl='on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json')}
NG = 120
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def split_of(g): r = g % 20; return 'train' if r < 12 else 'val' if r < 15 else 'cal' if r < 17 else 'test'
FAM = {'clean': (0, 0), 'C1': (1, 0), 'C2-F': (1, 0), 'C2-R': (1, 0), 'C2-V': (1, 0), 'C2o': (1, 0), 'C3': (1, 0), 'D1': (0, 1), 'D2': (0, 1), 'D3': (1, 1)}
def templates(NB, REF):
    N = 2 * NB - 1
    tcol = lambda b: b if b < REF else b - 1
    vcol = lambda b: NB - 1 + b
    def cv(th=None, v=None):
        c = np.zeros(N)
        for b, x in (th or {}).items(): assert b != REF; c[tcol(b)] = x
        for b, x in (v or {}).items(): c[vcol(b)] = x
        return c
    return [('C2-F', cv({1: 1e-3}, {3: 5e-4}), '[1, 4]', '[1, 3]', (0, 1, 3)), ('C2-R', cv({2: 5e-4}, {3: 1e-3}), '[3]', '[2, 3]', (10,)),
            ('C2-V', cv({5: 4e-4}, {6: 2e-4}), '[5, 6]', '[5, 6]', (20, 21)), ('C2o', cv({4: 1.0}, {7: 1e-3}), '[4]', '[4, 7]', (5, 6)),
            ('C3', cv({3: 1e-3}), '[3]', '[3]', (30, 31)), ('D3', cv({8: 1e-3}), '[8]', '[8]', (7,)),
            ('C1', cv(), '[]', '[]', (2, 4)), ('D1', cv(), '[]', '[]', ()), ('D2', cv(), '[]', '[]', ())], N
def build_system(root, system):
    L = LAY[system]; R = lambda rel: os.path.join(root, *rel.split('/'))
    consts = json.load(open(os.path.join(REPO, *REAL_CONST[system].split('/')), encoding='utf-8'))
    NB, REF, NC = int(consts['NB']), int(consts['REF']), len(consts['KIND'])
    consts.update(group_splits={str(g): split_of(g) for g in range(NG)}, group_band={str(g): g % 3 for g in range(NG)})
    TPL, N = templates(NB, REF); assert consts['N_ST'] == N
    for d in (L['sa'], L['sb'], L['gd']): os.makedirs(R(d), exist_ok=True)
    for d in (L['sa'], L['sb']): json.dump(consts, open(R(d + '/constants.json'), 'w', encoding='utf-8'))
    na, nb = ROWS[system]; per_b = [nb // NG + (1 if g < nb % NG else 0) for g in range(NG)]; assert sum(per_b) == nb and na == 120 * NG
    sa_files, sb_files, g_files = {}, {}, {}
    for g in range(NG):
        sp = split_of(g)
        # S-a: 120 kept clean rows + 1 excluded (se_code != ok)
        n = 121; ses = ['ok'] * 120 + ['no']
        a = dict(record_id=np.array([f'a:g{g}_d{k}:0' for k in range(n)]), split=np.array([sp] * n), group_id=np.full(n, g, np.int64), attack_family=np.array(['clean'] * n),
                 se_code=np.array(ses), mask_true=np.zeros((n, NC), bool), c_A=np.zeros(n, np.int64), dos=np.zeros(n, np.int64),
                 c=np.full((n, N), np.nan), target_buses=np.array(['GARBAGE'] * n), changed_buses=np.array(['GARBAGE'] * n), feasible=np.zeros(n, np.int64),
                 z_clean=np.full((n, 5), 777.0), a=np.full((n, 5), 777.0), x_true=np.full((n, 5), 777.0))
        np.savez(R(f"{L['sa']}/records_g{g}.npz"), **a); sa_files[f'records_g{g}.npz'] = sha(R(f"{L['sa']}/records_g{g}.npz"))
        np.savez(R(f"{L['gd']}/graph_records_sa_g{g}.npz"), record_id=a['record_id'][:120], x_node=np.zeros((120, 2)))
        # S-b: per_b[g] kept rows cycling templates + 3 excluded (feasible 0 / c_A -1; se_code no)
        kb = per_b[g]; rows = []
        for k in range(kb):
            fam, c, tb, cb, mk = TPL[k % len(TPL)]; s = 1.0 + 1e-4 * (k % 97)
            rows.append((f'b:g{g}_d{k}:0:{fam}', fam, c * s, tb, cb, mk, FAM[fam][0], FAM[fam][1], 1, 'ok'))
        rows.append((f'b:g{g}_x0:0:C2-F', 'C2-F', np.zeros(N), '[1]', '[]', (), -1, 0, 0, 'ok'))
        rows.append((f'b:g{g}_x1:0:C3', 'C3', np.full(N, np.nan), '[]', '[]', (), 1, 0, 1, 'no'))
        rows.append((f'b:g{g}_x2:0:D1', 'D1', np.zeros(N), '[]', '[]', (), 0, 1, 0, 'ok'))
        m = len(rows); mask = np.zeros((m, NC), bool)
        for i, r in enumerate(rows):
            for ch in r[5]: mask[i, ch] = True
        b = dict(record_id=np.array([r[0] for r in rows]), split=np.array([sp] * m), group_id=np.full(m, g, np.int64), attack_family=np.array([r[1] for r in rows]),
                 se_code=np.array([r[9] for r in rows]), mask_true=mask, c_A=np.array([r[6] for r in rows], np.int64), dos=np.array([r[7] for r in rows], np.int64),
                 c=np.array([r[2] for r in rows]).reshape(m, N), target_buses=np.array([r[3] for r in rows]), changed_buses=np.array([r[4] for r in rows]),
                 feasible=np.array([r[8] for r in rows], np.int64), z_clean=np.full((m, 5), 777.0), a=np.full((m, 5), 777.0), x_true=np.full((m, 5), 777.0))
        np.savez(R(f"{L['sb']}/records_g{g}.npz"), **b); sb_files[f'records_g{g}.npz'] = sha(R(f"{L['sb']}/records_g{g}.npz"))
        np.savez(R(f"{L['gd']}/graph_records_sb_g{g}.npz"), record_id=b['record_id'][:kb], x_node=np.zeros((kb, 2)))
        for st in ('sa', 'sb'): g_files[f'graph_records_{st}_g{g}.npz'] = sha(R(f"{L['gd']}/graph_records_{st}_g{g}.npz"))
    sb_files['constants.json'] = sha(R(L['sb'] + '/constants.json'))
    jd = lambda rel, o: json.dump(o, open(R(rel), 'w', encoding='utf-8'))
    jd(L['root'], dict(synthetic_root=system)); jd(L['sal'], dict(run_dir=L['sa'], static_a_files=sa_files)); jd(L['sbl'], dict(run_dir=L['sb'], static_b_files=sb_files))
    jd(L['gl'], dict(graph_dir=L['gd'], graph_files=g_files, root_lock=L['root'], sa_lock=L['sal'], sb_lock=L['sbl'], parent_lock=L['sbl'], root_lock_sha=sha(R(L['root'])),
                     sa_lock_sha=sha(R(L['sal'])), sb_lock_sha=sha(R(L['sbl'])), parent_lock_sha=sha(R(L['sbl']))))
def build(root, systems=('ieee14', 'ieee39')):
    if os.path.exists(root): shutil.rmtree(root)
    for d in ('generator', 'plan_taslak', 'on_kayit'): os.makedirs(os.path.join(root, d))
    for f in ('localization_labels.py', 'audit_localization.py', 'write_lock_z1.py', 'verify_lock_z1.py'): shutil.copy(os.path.join(REPO, 'generator', f), os.path.join(root, 'generator', f))
    shutil.copy(os.path.join(REPO, 'plan_taslak', 'ZENGINLESTIRME_PLANI_Z1.md'), os.path.join(root, 'plan_taslak', 'ZENGINLESTIRME_PLANI_Z1.md'))
    shutil.copy(os.path.join(REPO, 'on_kayit', 'Z1C_TANIM_KARTI.md'), os.path.join(root, 'on_kayit', 'Z1C_TANIM_KARTI.md'))
    open(os.path.join(root, 'on_kayit', 'Z1C_KOSU_EKI.md'), 'w', encoding='utf-8').write('# scratch Z1c run addendum (stand-in)\n')
    for s in systems: build_system(root, s)
if __name__ == '__main__':
    build(sys.argv[1], tuple(sys.argv[2].split(',')) if len(sys.argv) > 2 else ('ieee14', 'ieee39')); print('built', sys.argv[1])
