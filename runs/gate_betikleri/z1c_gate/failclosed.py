import sys, os, json, shutil
REPO = r'E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset'
sys.path.insert(0, os.path.join(REPO, 'generator'))
import localization_labels as ll
S = sys.argv[1]; system = sys.argv[2]; g = int(sys.argv[3])
base = ll.default_layout(system)
res = {}
def case(name, edit=None, lay_edit=None):
    d = os.path.join(S, 'fc_' + name); shutil.rmtree(d, ignore_errors=True); os.makedirs(os.path.join(d, 'on_kayit'))
    lay = dict(base); lay['repo'] = REPO
    for k in ('root_lock', 'sa_lock', 'sb_lock', 'g_lock'):
        dst = os.path.join(d, 'on_kayit', os.path.basename(base[k])); shutil.copyfile(os.path.join(REPO, base[k]), dst); lay[k] = dst
    for k in ('sa_dir', 'sb_dir', 'graph_dir'): lay[k] = os.path.join(REPO, base[k])
    lay['card'] = os.path.join(REPO, ll.CARD_REL)
    if edit: edit(lay)
    if lay_edit: lay_edit(lay)
    out = os.path.join(d, 'out')
    try:
        ll.run_labels(lay, out, str(g), log=lambda *a: None); got = 'OK'; code = 0
    except ll.LabelDefect as e: got = type(e).__name__; code = e.exit_code
    except SystemExit as e: got = 'SystemExit'; code = 1
    res[name] = dict(result=got, exit=code, out_exists=os.path.exists(out))
    print(name, res[name])
def J(p): return json.load(open(p, encoding='utf-8'))
def W(p, o): json.dump(o, open(p, 'w', encoding='utf-8'))
case('baseline_copy_locks')
def e1(lay):
    o = J(lay['sb_lock']); o['static_b_files']['records_g%d.npz' % g] = '0' * 64; W(lay['sb_lock'], o)
case('sb_source_sha_wrong', e1)
def e2(lay):
    o = J(lay['g_lock']); o['graph_files']['graph_records_sb_g%d.npz' % g] = '1' * 64; W(lay['g_lock'], o)
case('graph_sha_wrong', e2)
def e3(lay):
    o = J(lay['sb_lock']); o['static_b_files']['constants.json'] = '2' * 64; W(lay['sb_lock'], o)
case('constants_sha_wrong (G lock sb_lock_sha also stale)', e3)
def e3b(lay):
    o = J(lay['sb_lock']); del o['static_b_files']['constants.json']; W(lay['sb_lock'], o)
    G = J(lay['g_lock']); del G['sb_lock_sha']; W(lay['g_lock'], G)
case('PROBE constants_entry_absent_and_G_sb_lock_sha_absent', e3b)
def e4(lay):
    o = J(lay['sa_lock']); o['note'] = 'x'; W(lay['sa_lock'], o)
case('sa_lock_edited_G_sha_stale', e4)
def e5(lay): lay['card_sha'] = '3' * 64
case('card_sha_wrong', None, e5)
def e6(lay):
    o = J(lay['sa_lock']); del o['static_a_files']['records_g%d.npz' % g]; W(lay['sa_lock'], o)
case('sa_entry_missing', e6)
json.dump(res, open(os.path.join(S, 'failclosed_%s.json' % system), 'w'), indent=1)
