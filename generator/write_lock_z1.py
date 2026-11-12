# Z1 zenginleştirme eki kilit yazıcısı (plan_taslak/ZENGINLESTIRME_PLANI_Z1.md §3): denetlenmiş bir Z1 paket çıktısından `_ek_Z1x` kilidini yazar. Yalnız standart kütüphane.
#   python write_lock_z1.py --package Z1a --system {ieee14,ieee39} --dir runs/<ad> --card on_kayit/<kart>.md --gate "<metin>" --decisions "<metin>" [--open-item T ...] [--dry] [--lock-dir DIR] [--root DIR]
# Çıktı (asla üzerine yazmaz), Z1a için:
#   IEEE14: <lock-dir>/analiz_kumesi_kilidi_ieee14_ek_Z1a.json
#   IEEE39: <lock-dir>/analiz_kumesi_kilidi_ieee39_ek_Z1a_<v8>.json     (v8 = manifest.json source_v8; yoksa S-a kaynak klasör adındaki 8 hex)
# Pakete özgü kurallar PACKAGES tablosundadır (Z1c, Z1d sonradan eklenir). Fail-closed ön koşullar (biri sağlanmazsa hiçbir şey yazılmaz, çıkış kodu 1), Z1a:
#   1. klasör var; alt klasör yok; içinde TAM OLARAK report.json, manifest.json, access_log.jsonl, audit.json, audit_access_log.jsonl var (başka dosya yok).
#   2. audit.json: verdict == 'PASS'; failed == []; unverified == []; groups_subset yok (tüm gruplar); sistem ve leak_dir bu klasör; code_sha256 = diskteki generator/audit_leakage.py SHA'sı;
#      5 denetimin hepsi PASS ve ek bölümler (access_log, manifest, report_hygiene, sources) PASS; denetim 2 karar kuralı α = 0,01 ile uygulanmış (checks[id 2].recomputed.decision_rule) ve val/cal geçmiş.
#   3. report.json: all_pass true (ve system uyuşur, subset_run değil, groups_spec 'all').
#   4. manifest.json: code.sha256 = diskteki generator/leakage_audit.py SHA'sı; files haritası tam olarak report.json + access_log.jsonl ve diskle aynı; access_log_sha256 diskle aynı;
#      source_files ve lock_files boş değil, her SHA diskteki dosyayla aynı (yollar kök-göreli, kök dışına çıkamaz); lock_files sistemin kök + Sa + Sb kilitlerini kapsar; groups_spec 'all'.
#   5. audit_access_log.jsonl: klasördeki her dosyanın kaydı varsa SHA diskle aynı; report.json, manifest.json, access_log.jsonl kaydı ZORUNLU (kapsam).
#   6. --card var ve <root>/on_kayit/ altında; plan dosyası var; --gate ve --decisions boş değil; çıktı kilit dosyası (ve aynı paket+sistem için başka bir kilit) yok; kilit klasörü paket klasörünün içinde değil.
# Z1c (yerelleştirme etiketleri; kart on_kayit/Z1C_TANIM_KARTI.md SHA a608efbb…; --card YALNIZ koşu eki on_kayit/Z1C_KOSU_EKI.md olabilir (başka kart reddedilir); tanım kartı yol+SHA ayrıca card_def_* anahtarlarında):
#   klasör runs/<sistem>_localization_v1: labels_loc_sa_g<N>.npz ve labels_loc_sb_g<N>.npz (her biri 120 grup, 240 dosya) + schema.json, report.json, manifest.json, access_log.jsonl, audit.json, audit_access_log.jsonl; başka dosya yok.
#   audit.json (audit_localization.py biçimi): pass_ true, synthetic false, groups_spec 'all', failed_checks [], warnings [], code_sha256 = diskteki generator/audit_localization.py SHA'sı, loc_dir = klasör adı,
#     27 zorunlu denetimin hepsi pass_ ve atlanmamış, row_totals.rows = kart §2 sayıları, label_files tam, z0_residue_measured tüm eğitim gruplarını kapsıyor.
#   report.json/manifest.json: groups_spec 'all', schema localization_labels/1, epsilon 1e-6, card_sha256 = dondurulmuş kart (ve diskteki kart aynı SHA'da), manifest code_sha256 = diskteki generator/localization_labels.py SHA'sı;
#     manifest.files = klasörün manifest.json + denetim çıktıları dışındaki bütün dosyaları (diskle aynı SHA); source_files, graph_record_files (her biri 240) ve locks (kök + G + Sa + Sb) diskle aynı SHA; group_ids = klasördeki grup kümesi.
#   audit_access_log.jsonl: audit.json ve audit_access_log.jsonl dışındaki HER klasör dosyası kayıtlı ve SHA'sı diskle aynı.
# Yazım atomiktir (geçici dosya + os.link/rename; hedef varsa reddedilir). Yazdıktan sonra yeniden okunur ve SHA-256 basılır. --dry: ön koşullar ve içerik denetlenir, dosya yazılmaz.
# `on_kayit/` altındaki mevcut dosyalar değiştirilmez; --lock-dir yalnız çıktı klasörünü değiştirir (test için).
import os, re, sys, json, time, hashlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
PLAN_REL = 'plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'
WRITER_REL = 'generator/write_lock_z1.py'
HEX64 = re.compile(r'^[0-9a-f]{64}$')
HEX8 = re.compile(r'^[0-9a-f]{8}$')

class Refuse(Exception): pass

def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)

def need(cond, msg):
    if not cond: raise Refuse(msg)

def same_path(a, b): return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))

def inside(child, parent):
    c = os.path.normcase(os.path.realpath(child)); p = os.path.normcase(os.path.realpath(parent))
    return c == p or c.startswith(p.rstrip(os.sep) + os.sep)

def resolve_rel(root, rel, what):
    """kök-göreli yol -> mutlak yol; mutlak yol ya da kök dışına çıkan yol reddedilir."""
    need(isinstance(rel, str) and rel != '', f'{what}: yol boş/dizge değil')
    need(not os.path.isabs(rel) and not re.match(r'^[A-Za-z]:', rel), f'{what}: mutlak yol olamaz: {rel}')
    p = os.path.join(root, *re.split(r'[\\/]', rel))
    need(inside(p, root), f'{what}: yol kök dışına çıkıyor: {rel}')
    return p

# ----------------------------------------------------------------------------- Z1a denetim kuralları
def z1a_audit_rules(aud, system, gdir, root, cur_auditor_sha):
    need(aud.get('verdict') == 'PASS', f"audit.json verdict {aud.get('verdict')!r} ≠ 'PASS'")
    need(aud.get('failed') == [], f"audit.json failed boş değil: {aud.get('failed')!r}")
    need(aud.get('unverified') == [], f"audit.json unverified boş değil ({len(aud.get('unverified') or [])} madde)" if isinstance(aud.get('unverified'), list) else 'audit.json unverified liste değil')
    need(aud.get('groups_subset') is None, 'audit.json groups_subset dolu (denetim kısmi grup kümesiyle koştu)')
    need(aud.get('system') == system, f"audit.json sistemi ({aud.get('system')!r}) ≠ {system}")
    ld = aud.get('leak_dir')
    need(isinstance(ld, str) and ld != '', 'audit.json leak_dir yok')
    ld_abs = ld if os.path.isabs(ld) or re.match(r'^[A-Za-z]:', ld) else os.path.join(root, *re.split(r'[\\/]', ld))
    need(same_path(ld_abs, gdir), f'audit.json leak_dir ({ld}) başka bir klasörü denetlemiş')
    a_sha = aud.get('code_sha256')
    need(isinstance(a_sha, str) and HEX64.match(a_sha), 'audit.json code_sha256 yok/biçimsiz')
    need(a_sha == cur_auditor_sha, 'audit.json code_sha256 diskteki generator/audit_leakage.py SHA değeriyle uyuşmuyor (denetim koşusundan sonra denetçi değişmiş)')
    checks = aud.get('checks'); need(isinstance(checks, list) and checks, 'audit.json checks yok')
    byid = {}
    for c in checks:
        need(isinstance(c, dict) and isinstance(c.get('id'), int), 'audit.json checks öğesi biçimsiz')
        need(c['id'] not in byid, f"audit.json checks içinde yinelenen id {c['id']}"); byid[c['id']] = c
    need(sorted(byid) == [1, 2, 3, 4, 5], f'audit.json checks id kümesi 1..5 değil: {sorted(byid)}')
    for i, c in sorted(byid.items()): need(c.get('status') == 'PASS', f"audit.json check{i} status {c.get('status')!r} ≠ 'PASS'")
    for k in ('access_log', 'manifest', 'report_hygiene', 'sources'):
        need(isinstance(aud.get(k), dict) and aud[k].get('status') == 'PASS', f'audit.json {k} bölümü PASS değil')
    c2 = byid[2]
    dr = (c2.get('recomputed') or {}).get('decision_rule')
    need(isinstance(dr, dict) and dr.get('applied') is True, 'audit.json denetim 2 karar kuralı uygulanmamış (--near-dup-rule binom yok)')
    al = dr.get('alpha'); need(isinstance(al, (int, float)) and not isinstance(al, bool) and abs(al - 0.01) < 1e-12, f'audit.json denetim 2 karar kuralı alpha {al!r} ≠ 0.01')
    sp = dr.get('split_pass'); need(isinstance(sp, dict) and {'val', 'cal'} <= set(sp), f'audit.json denetim 2 split_pass val ve cal içermiyor: {sp!r}')
    need(all(v is True for v in sp.values()), f'audit.json denetim 2 split_pass geçmeyen bölme: {sp!r}')
    cmp_ = {x.get('name'): x.get('status') for x in (c2.get('comparisons') or []) if isinstance(x, dict)}
    for n in ('rule.val.pass', 'rule.cal.pass', 'rule.check2.pass'):
        need(cmp_.get(n) == 'match', f'audit.json denetim 2 karşılaştırması {n} match değil: {cmp_.get(n)!r}')
    return dict(audit_verdict='PASS', audit_failed=[], audit_unverified=[], audit_n_checks=len(byid),
                extra=dict(check2_rule_applied=True, check2_alpha=0.01, check2_split_pass=sp))

def z1a_report_rules(rep, system, root):
    need(isinstance(rep, dict), 'report.json nesne değil')
    need(rep.get('all_pass') is True, 'report.json all_pass true değil')
    need(rep.get('system') == system, f"report.json sistemi ({rep.get('system')!r}) ≠ {system}")
    need(not rep.get('subset_run'), 'report.json subset_run true (kısmi grup kümesi)')
    need(rep.get('groups_spec') == 'all', f"report.json groups_spec {rep.get('groups_spec')!r} ≠ 'all'")

def z1a_lock_names(system, v8):
    if system == 'ieee14': return ['analiz_kumesi_kilidi_ieee14.json', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'analiz_kumesi_kilidi_ieee14_ek_Sb.json']
    return ['analiz_kumesi_kilidi_ieee39.json', f'analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json', f'analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json']

def z1a_source_v8(system, man):
    """ieee39: manifest source_v8, yoksa S-a kaynak klasör adı (runs/ieee39_static_a_<v8>/...). ieee14: None."""
    if system != 'ieee39': return None
    mv = man.get('source_v8')
    found = set()
    for k in man.get('source_files') or {}:
        m = re.match(r'^runs/ieee39_static_a_([0-9a-f]{8})/', str(k).replace('\\', '/'))
        if m: found.add(m.group(1))
    if mv is not None:
        need(isinstance(mv, str) and HEX8.match(mv), 'manifest.json source_v8 biçimsiz')
        need(not found or found == {mv}, f'manifest.json source_v8 ({mv}) S-a kaynak klasörleriyle uyuşmuyor: {sorted(found)}')
        return mv
    need(len(found) == 1, f'ieee39 source_v8 manifest.json içinde yok ve S-a kaynak klasöründen türetilemedi: {sorted(found)}')
    return next(iter(found))


def verify_sha_map(root, d, what, sec):
    """{kök-göreli yol: sha256} -> doğrulanmış sözlük (yollar kök içinde, dosya var, SHA diskle aynı)."""
    need(isinstance(d, dict) and len(d) > 0, f'{what} {sec} yok/boş')
    out = {}
    for rel, sh in d.items():
        p = resolve_rel(root, rel, f'{what} {sec}')
        need(isinstance(sh, str) and HEX64.match(sh), f'{what} {sec} SHA biçimsiz: {rel}')
        need(os.path.isfile(p), f'{what} {sec} dosyası diskte yok: {rel}')
        need(sha_file(p) == sh, f'{what} {sec} SHA diskteki ile uyuşmuyor: {rel}')
        out[rel.replace('\\', '/')] = sh
    return out

def z1a_folder_rules(entries, system, P):
    extra = sorted(set(entries) - P['folder_files']); missing = sorted(P['folder_files'] - set(entries))
    need(not missing, f'klasörde zorunlu dosya(lar) yok: {missing}')
    need(not extra, f'klasörde beklenmeyen dosya(lar) var: {extra}')
    return {}

def z1a_manifest_rules(man, system, gdir, root, files_disk, cur_ex, P, folder_info):
    # manifest
    need(man.get('system') == system, f"manifest.json sistemi ({man.get('system')!r}) ≠ {system}")
    need(man.get('groups_spec') == P['manifest_groups_spec'], f"manifest.json groups_spec {man.get('groups_spec')!r} ≠ {P['manifest_groups_spec']!r}")
    code = man.get('code'); need(isinstance(code, dict), 'manifest.json code yok')
    need(code.get('file') == P['exporter_code'], f"manifest.json code.file {code.get('file')!r} ≠ {P['exporter_code']!r}")
    need(isinstance(code.get('sha256'), str) and HEX64.match(code['sha256']), 'manifest.json code.sha256 yok/biçimsiz')
    need(code['sha256'] == cur_ex, f"manifest.json code.sha256 diskteki {P['exporter_code']} SHA değeriyle uyuşmuyor (dışa aktarımdan sonra dışa aktarıcı değişmiş)")
    mf = man.get('files'); need(isinstance(mf, dict) and set(mf) == P['manifest_files'], f"manifest.json files anahtarları {sorted(mf) if isinstance(mf, dict) else mf!r} ≠ {sorted(P['manifest_files'])}")
    for fn, sh in mf.items(): need(files_disk.get(fn) == sh, f'manifest.json files SHA diskteki ile uyuşmuyor: {fn}')
    if 'access_log_sha256' in man: need(man['access_log_sha256'] == files_disk['access_log.jsonl'], 'manifest.json access_log_sha256 diskteki ile uyuşmuyor')
    src = {}; lks = {}
    for sec, dst in (('source_files', src), ('lock_files', lks)):
        d = man.get(sec); need(isinstance(d, dict) and len(d) > 0, f'manifest.json {sec} yok/boş')
        for rel, sh in d.items():
            p = resolve_rel(root, rel, f'manifest.json {sec}')
            need(isinstance(sh, str) and HEX64.match(sh), f'manifest.json {sec} SHA biçimsiz: {rel}')
            need(os.path.isfile(p), f'manifest.json {sec} dosyası diskte yok: {rel}')
            need(sha_file(p) == sh, f'manifest.json {sec} SHA diskteki ile uyuşmuyor: {rel}')
            dst[rel.replace('\\', '/')] = sh
    v8 = P['source_v8'](system, man)
    if P['needs_v8'][system]: need(isinstance(v8, str) and HEX8.match(v8), 'source_v8 belirlenemedi')
    lb = {os.path.basename(r): r for r in lks}
    for nm in P['lock_names'](system, v8): need(nm in lb, f'manifest.json lock_files gerekli kilidi içermiyor: {nm}')
    return dict(src=src, lks=lks, v8=v8, groups_spec=man.get('groups_spec'), extra_after_locks={}, extra_card={})

def z1a_audit_log_cover(files_disk, P): return set(P['audit_log_must_cover'])

# ----------------------------------------------------------------------------- Z1c (yerelleştirme etiketleri; on_kayit/Z1C_TANIM_KARTI.md)
Z1C_CARD_REL = 'on_kayit/Z1C_TANIM_KARTI.md'
Z1C_CARD_SHA = 'a608efbb8cdca17a6b7aa781475622db8775d2a08d0de60f8b9aff1e127b2bc1'
Z1C_EXPECTED_ROWS = {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}   # kart §2
Z1C_N_GROUPS = 120                                                                                # grup sayısı: 240 etiket dosyası = 120 S-a + 120 S-b
Z1C_FIXED_FILES = {'schema.json', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl'}
Z1C_LABEL_RE = re.compile(r'^labels_loc_(sa|sb)_g(\d+)\.npz$')
Z1C_REQUIRED_CHECKS = ('constants', 'label_files', 'structure_source', 'preconditions', 'layout_dtypes_shapes', 'row_set', 'row_order', 'labels_y_target', 'labels_y_changed',
                       'labels_y_channel', 'labels_bus_label_defined', 'family_C1_defined_false', 'family_defined_true', 'family_zero_labels', 'consistency', 'source_sha_vs_lock',
                       'row_totals', 'report_present', 'report_counts', 'report_coverage', 'report_hygiene', 'schema_json', 'manifest', 'producer_access_log', 'locks',
                       'z0_residue_measured', 'own_access')

def z1c_folder_rules(entries, system, P):
    labels = [e for e in entries if Z1C_LABEL_RE.match(e)]
    rest = set(entries) - set(labels)
    missing = sorted(Z1C_FIXED_FILES - rest); extra = sorted(rest - Z1C_FIXED_FILES)
    need(not missing, f'klasörde zorunlu dosya(lar) yok: {missing}')
    need(not extra, f'klasörde beklenmeyen dosya(lar) var: {extra}')
    g = {'sa': set(), 'sb': set()}
    for e in labels:
        m = Z1C_LABEL_RE.match(e); g[m.group(1)].add(int(m.group(2)))
    need(len(g['sa']) == Z1C_N_GROUPS and len(g['sb']) == Z1C_N_GROUPS and len(labels) == 2 * Z1C_N_GROUPS,
         f"etiket dosyası sayısı S-a {len(g['sa'])} / S-b {len(g['sb'])} (her biri {Z1C_N_GROUPS} olmalı; kısmi koşu)")
    need(g['sa'] == g['sb'], 'S-a ve S-b etiket dosyalarının grup kümeleri farklı')
    return dict(label_groups=sorted(g['sa']), n_label_files=len(labels))

def z1c_audit_rules(aud, system, gdir, root, cur_auditor_sha):
    need(aud.get('pass_') is True, 'audit.json pass_ true değil')
    need(aud.get('synthetic') is False, 'audit.json sentetik denetim (synthetic false değil)')
    need(aud.get('system') == system, f"audit.json sistemi ({aud.get('system')!r}) ≠ {system}")
    need(aud.get('loc_dir') == os.path.basename(os.path.abspath(gdir)), f"audit.json loc_dir ({aud.get('loc_dir')!r}) başka bir klasörü denetlemiş")
    need(aud.get('groups_spec') == 'all', "audit.json groups_spec 'all' değil (denetim --groups ile kısmi koştu)")
    need(aud.get('failed_checks') == [], f"audit.json failed_checks boş değil: {aud.get('failed_checks')!r}")
    need(aud.get('warnings') == [], f"audit.json warnings boş değil: {aud.get('warnings')!r}")
    a_sha = aud.get('code_sha256')
    need(isinstance(a_sha, str) and HEX64.match(a_sha), 'audit.json code_sha256 yok/biçimsiz')
    need(a_sha == cur_auditor_sha, 'audit.json code_sha256 diskteki generator/audit_localization.py SHA değeriyle uyuşmuyor (denetim koşusundan sonra denetçi değişmiş)')
    ch = aud.get('checks'); need(isinstance(ch, dict) and ch, 'audit.json checks yok')
    need(aud.get('n_checks') == len(ch), 'audit.json n_checks ≠ checks sayısı')
    miss = [k for k in Z1C_REQUIRED_CHECKS if k not in ch]; need(not miss, f'audit.json zorunlu denetim(ler) yok: {miss}')
    for k, v in ch.items():
        need(isinstance(v, dict) and v.get('pass_') is True, f'audit.json {k} geçmedi')
        need(not v.get('skipped'), f'audit.json {k} atlanmış (doğrulanmamış)')
    rt = ch['row_totals'].get('rows'); need(rt == Z1C_EXPECTED_ROWS[system], f'audit.json row_totals rows {rt!r} ≠ {Z1C_EXPECTED_ROWS[system]!r}')
    lf = ch['label_files']
    need(lf.get('expected') == 2 * Z1C_N_GROUPS and lf.get('present') == 2 * Z1C_N_GROUPS and lf.get('missing') == [] and lf.get('unexpected') == [], f'audit.json label_files tam değil: {lf!r}')
    need(ch['z0_residue_measured'].get('covers_all_train_groups') is True, 'audit.json z0_residue_measured tüm eğitim gruplarını kapsamıyor')
    return dict(audit_verdict='PASS', audit_failed=[], audit_unverified=[], audit_n_checks=len(ch), extra=dict(audit_rows_total=rt))

def z1c_report_rules(rep, system, root):
    need(isinstance(rep, dict), 'report.json nesne değil')
    need(rep.get('system') == system, f"report.json sistemi ({rep.get('system')!r}) ≠ {system}")
    need(rep.get('groups_spec') == 'all', f"report.json groups_spec {rep.get('groups_spec')!r} ≠ 'all'")
    need(rep.get('schema') == 'localization_labels/1', f"report.json schema {rep.get('schema')!r}")
    need(rep.get('card_sha256') == Z1C_CARD_SHA, 'report.json card_sha256 dondurulmuş kartın SHA değeri değil')
    e = rep.get('epsilon'); need(isinstance(e, (int, float)) and not isinstance(e, bool) and e == 1e-6, f'report.json epsilon {e!r} ≠ 1e-06')
    ex = Z1C_EXPECTED_ROWS[system]; rt = rep.get('rows_total')
    need(isinstance(rt, dict) and rt == {'S-a': ex['a'], 'S-b': ex['b']}, f'report.json rows_total {rt!r} beklenen satır sayılarıyla uyuşmuyor')

def z1c_lock_names(system, v8):
    if system == 'ieee14': return ['analiz_kumesi_kilidi_ieee14.json', 'analiz_kumesi_kilidi_ieee14_ek_G.json', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json', 'analiz_kumesi_kilidi_ieee14_ek_Sb.json']
    return ['analiz_kumesi_kilidi_ieee39.json', f'analiz_kumesi_kilidi_ieee39_ek_G_{v8}.json', f'analiz_kumesi_kilidi_ieee39_ek_Sa39_{v8}.json', f'analiz_kumesi_kilidi_ieee39_ek_Sb39_{v8}.json']

def z1c_manifest_rules(man, system, gdir, root, files_disk, cur_ex, P, folder_info):
    M = 'manifest.json'
    need(man.get('system') == system, f"{M} sistemi ({man.get('system')!r}) ≠ {system}")
    need(man.get('groups_spec') == 'all', f"{M} groups_spec {man.get('groups_spec')!r} ≠ 'all'")
    need(man.get('schema') == 'localization_labels/1', f"{M} schema {man.get('schema')!r}")
    need(man.get('code_file') == P['exporter_code'], f"{M} code_file {man.get('code_file')!r} ≠ {P['exporter_code']!r}")
    cs = man.get('code_sha256'); need(isinstance(cs, str) and HEX64.match(cs), f'{M} code_sha256 yok/biçimsiz')
    need(cs == cur_ex, f"{M} code_sha256 diskteki {P['exporter_code']} SHA değeriyle uyuşmuyor (dışa aktarımdan sonra üretici değişmiş)")
    need(man.get('card_file') == Z1C_CARD_REL, f"{M} card_file {man.get('card_file')!r} ≠ {Z1C_CARD_REL!r}")
    need(man.get('card_sha256') == Z1C_CARD_SHA, f'{M} card_sha256 dondurulmuş kartın SHA değeri değil')
    cp = os.path.join(root, *Z1C_CARD_REL.split('/')); need(os.path.isfile(cp), f'tanım kartı diskte yok: {Z1C_CARD_REL}')
    need(sha_file(cp) == Z1C_CARD_SHA, f'diskteki tanım kartı SHA değeri dondurulmuş değerle uyuşmuyor: {Z1C_CARD_REL}')
    e = man.get('epsilon'); need(isinstance(e, (int, float)) and not isinstance(e, bool) and e == 1e-6, f'{M} epsilon {e!r} ≠ 1e-06')
    gid = man.get('group_ids'); need(isinstance(gid, list) and all(isinstance(x, int) and not isinstance(x, bool) for x in gid), f'{M} group_ids yok/biçimsiz')
    need(gid == sorted(set(gid)) and len(gid) == Z1C_N_GROUPS, f'{M} group_ids {len(gid)} grup (sıralı, tekil, {Z1C_N_GROUPS} olmalı)')
    need(gid == folder_info['label_groups'], f'{M} group_ids klasördeki etiket dosyalarının grup kümesiyle uyuşmuyor')
    mf = man.get('files'); expect = set(files_disk) - {'manifest.json', 'audit.json', 'audit_access_log.jsonl'}
    need(isinstance(mf, dict) and set(mf) == expect, f"{M} files anahtarları klasör dosyalarıyla (manifest.json ve denetim çıktıları hariç) uyuşmuyor: eksik {sorted(expect - set(mf or {}))[:5]}, fazla {sorted(set(mf or {}) - expect)[:5]}")
    for fn, sh in mf.items(): need(files_disk.get(fn) == sh, f'{M} files SHA diskteki ile uyuşmuyor: {fn}')
    with open(os.path.join(gdir, 'access_log.jsonl'), encoding='utf-8') as f: nl = sum(1 for l in f if l.strip())
    need(man.get('access_log_entries') == nl, f"{M} access_log_entries ({man.get('access_log_entries')!r}) ≠ access_log.jsonl satır sayısı ({nl})")
    src = verify_sha_map(root, man.get('source_files'), M, 'source_files')
    gr = verify_sha_map(root, man.get('graph_record_files'), M, 'graph_record_files')
    lks = verify_sha_map(root, man.get('locks'), M, 'locks')
    need(len(src) == 2 * Z1C_N_GROUPS and len(gr) == 2 * Z1C_N_GROUPS, f'{M} source_files ({len(src)}) / graph_record_files ({len(gr)}) sayısı {2 * Z1C_N_GROUPS} değil')
    v8 = P['source_v8'](system, man)
    if P['needs_v8'][system]: need(isinstance(v8, str) and HEX8.match(v8), 'source_v8 belirlenemedi')
    lb = {os.path.basename(r): r for r in lks}
    for nm in P['lock_names'](system, v8): need(nm in lb, f'{M} locks gerekli kilidi içermiyor: {nm}')
    return dict(src=src, lks=lks, v8=v8, groups_spec=man.get('groups_spec'), extra_after_locks=dict(graph_record_files=gr, n_graph_record_files=len(gr)),
                extra_card=dict(card_def_file=Z1C_CARD_REL, card_def_sha256=Z1C_CARD_SHA))

def z1c_audit_log_cover(files_disk, P): return set(files_disk) - {'audit.json', 'audit_access_log.jsonl'}

# ----------------------------------------------------------------------------- paket tablosu (Z1c, Z1d buraya eklenir)
PACKAGES = {
    'Z1a': dict(
        lock_name={'ieee14': 'analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'ieee39': 'analiz_kumesi_kilidi_ieee39_ek_Z1a_{v8}.json'},
        lock_glob=lambda system: re.compile(r'^analiz_kumesi_kilidi_%s_ek_Z1a(_[0-9a-f]{8})?\.json$' % system),
        needs_v8={'ieee14': False, 'ieee39': True},
        scope='{SYS} sızıntı ve yakın-kopya denetimi eki (Z1-a): dışa aktarım + bağımsız denetim; kaynak kilitlerin türev eki',
        folder_files={'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl'},
        exporter_code='generator/leakage_audit.py', auditor_code='generator/audit_leakage.py',
        manifest_files={'report.json', 'access_log.jsonl'},
        audit_log_must_cover={'report.json', 'manifest.json', 'access_log.jsonl'},
        audit_rules=z1a_audit_rules, report_rules=z1a_report_rules, lock_names=z1a_lock_names, source_v8=z1a_source_v8,
        manifest_groups_spec='all', folder_rules=z1a_folder_rules, manifest_rules=z1a_manifest_rules, audit_log_cover=z1a_audit_log_cover,
        json_files=('audit.json', 'manifest.json', 'report.json'), card_role='koşu kartı'),
    'Z1c': dict(
        lock_name={'ieee14': 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json', 'ieee39': 'analiz_kumesi_kilidi_ieee39_ek_Z1c_{v8}.json'},
        lock_glob=lambda system: re.compile(r'^analiz_kumesi_kilidi_%s_ek_Z1c(_[0-9a-f]{8})?\.json$' % system),
        needs_v8={'ieee14': False, 'ieee39': True},
        scope='{SYS} saldırı yerelleştirme etiketleri eki (Z1-c): üretici + bağımsız denetim; kaynak kilitlerin türev eki',
        exporter_code='generator/localization_labels.py', auditor_code='generator/audit_localization.py',
        audit_rules=z1c_audit_rules, report_rules=z1c_report_rules, lock_names=z1c_lock_names, source_v8=z1a_source_v8,
        folder_rules=z1c_folder_rules, manifest_rules=z1c_manifest_rules, audit_log_cover=z1c_audit_log_cover,
        json_files=('audit.json', 'manifest.json', 'report.json', 'schema.json'), card_role='koşu eki', card_rel='on_kayit/Z1C_KOSU_EKI.md'),
}

def audited_shas(gdir, root):
    audited = {}
    p = os.path.join(gdir, 'audit_access_log.jsonl')
    with open(p, encoding='utf-8') as f:
        for ln, line in enumerate(f, 1):
            if not line.strip(): continue
            try: e = json.loads(line)
            except ValueError: raise Refuse(f'audit_access_log.jsonl satır {ln} çözümlenemedi')
            pth = e.get('path'); sh = e.get('sha256') if isinstance(e, dict) else None
            if not isinstance(pth, str) or not isinstance(sh, str): continue
            full = pth if (os.path.isabs(pth) or re.match(r'^[A-Za-z]:', pth)) else os.path.join(root, *re.split(r'[\\/]', pth))
            if same_path(os.path.dirname(full), gdir): audited.setdefault(os.path.basename(full), set()).add(sh)
    return audited

def check_preconditions(pkg, system, gdir, root):
    P = PACKAGES[pkg]
    need(os.path.isdir(gdir), f'klasör yok: {gdir}')
    entries = sorted(os.listdir(gdir))
    subs = [e for e in entries if os.path.isdir(os.path.join(gdir, e))]
    need(not subs, f'klasörde alt klasör var: {subs}')
    folder_info = P['folder_rules'](entries, system, P)
    files_disk = {e: sha_file(os.path.join(gdir, e)) for e in entries}
    for fn in P['json_files']:
        try: jload(os.path.join(gdir, fn))
        except ValueError: raise Refuse(f'{fn} JSON olarak çözümlenemedi')
    man = jload(os.path.join(gdir, 'manifest.json')); aud = jload(os.path.join(gdir, 'audit.json')); rep = jload(os.path.join(gdir, 'report.json'))
    need(isinstance(man, dict) and isinstance(aud, dict), 'manifest.json/audit.json nesne değil')
    # kod SHA'ları
    ex_p = os.path.join(root, P['exporter_code']); au_p = os.path.join(root, P['auditor_code'])
    need(os.path.isfile(ex_p), f"{P['exporter_code']} yok"); need(os.path.isfile(au_p), f"{P['auditor_code']} yok")
    cur_ex = sha_file(ex_p); cur_au = sha_file(au_p)
    # denetim ve rapor
    audit_info = P['audit_rules'](aud, system, gdir, root, cur_au)
    P['report_rules'](rep, system, root)
    mr = P['manifest_rules'](man, system, gdir, root, files_disk, cur_ex, P, folder_info)
    # denetim günlüğü
    audited = audited_shas(gdir, root)
    for fn in sorted(P['audit_log_cover'](files_disk, P)): need(fn in audited, f'audit_access_log.jsonl klasör dosyasını kaydetmemiş (denetlenmemiş): {fn}')
    for fn, shs in audited.items():
        if fn in files_disk: need(shs == {files_disk[fn]}, f'denetlenen dosya SHA diskteki ile uyuşmuyor (denetimden sonra değişmiş): {fn}')
    return dict(man=man, aud=aud, files_disk=files_disk, src=mr['src'], lks=mr['lks'], v8=mr['v8'], groups_spec=mr['groups_spec'], ex_sha=cur_ex, au_sha=cur_au, audit_info=audit_info,
                extra_after_locks=mr['extra_after_locks'], extra_card=mr['extra_card'])

def rel_to_root(p, root):
    ap = os.path.abspath(p)
    try: r = os.path.relpath(ap, root).replace(os.sep, '/')
    except ValueError: r = '..'
    return ap.replace(os.sep, '/') if r.startswith('..') else r

def build_lock(pkg, system, gdir, root, pre, gate, decisions, open_items, card_p, plan_p):
    P = PACKAGES[pkg]
    need(sha_file(os.path.join(root, P['exporter_code'])) == pre['ex_sha'], f"{P['exporter_code']} SHA denetim sırasında değişti")
    need(sha_file(os.path.join(root, P['auditor_code'])) == pre['au_sha'], f"{P['auditor_code']} SHA denetim sırasında değişti")
    writer = os.path.abspath(__file__)
    L = dict(locked_at=time.strftime('%Y-%m-%d %H:%M:%S'), scope=P['scope'].format(SYS=system.upper()),
             package=pkg, system=system, source_v8=pre['v8'], dir=rel_to_root(gdir, root),
             files=pre['files_disk'], n_files=len(pre['files_disk']),
             exporter_code_file=P['exporter_code'], exporter_code_sha256=pre['ex_sha'], exporter_code_current_sha_matches=True,
             auditor_code_file=P['auditor_code'], auditor_code_sha256=pre['au_sha'],
             audit_verdict=pre['audit_info']['audit_verdict'], audit_failed=pre['audit_info']['audit_failed'], audit_unverified=pre['audit_info']['audit_unverified'],
             audit_n_checks=pre['audit_info']['audit_n_checks'], **pre['audit_info']['extra'], groups_spec=pre['groups_spec'],
             source_files=pre['src'], n_source_files=len(pre['src']), lock_files=pre['lks'], n_lock_files=len(pre['lks']), **pre['extra_after_locks'],
             gate=gate, decisions=decisions, open_items=list(open_items),
             plan_file=PLAN_REL, plan_sha256=sha_file(plan_p),
             card_file=rel_to_root(card_p, root), card_sha256=sha_file(card_p), **pre['extra_card'],
             writer=WRITER_REL, writer_sha256=sha_file(writer))
    return L

def atomic_write_new(path, text):
    need(not os.path.exists(path), f'çıktı kilit dosyası zaten var, üzerine yazılmaz: {path}')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f'.tmp{os.getpid()}'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f: f.write(text); f.flush(); os.fsync(f.fileno())
    try:
        try: os.link(tmp, path)                                   # hedef varsa FileExistsError
        except FileExistsError: raise Refuse(f'çıktı kilit dosyası zaten var, üzerine yazılmaz: {path}')
        except OSError:                                           # hard link desteklenmiyor: rename (Windows'ta hedef varsa hata verir)
            need(not os.path.exists(path), f'çıktı kilit dosyası zaten var, üzerine yazılmaz: {path}')
            try: os.rename(tmp, path); tmp = None
            except FileExistsError: raise Refuse(f'çıktı kilit dosyası zaten var, üzerine yazılmaz: {path}')
    finally:
        if tmp and os.path.exists(tmp): os.remove(tmp)

def run(argv=None):
    ap = argparse.ArgumentParser(description='Z1 eki kilit yazıcısı')
    ap.add_argument('--package', required=True, choices=sorted(PACKAGES)); ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39'])
    ap.add_argument('--dir', required=True, help='denetlenmiş paket klasörü (runs/<...>)'); ap.add_argument('--card', required=True, help='koşu kartı (on_kayit/ altında)')
    ap.add_argument('--gate', required=True, help='gate metni (boş olamaz)'); ap.add_argument('--decisions', required=True, help='kararlar metni (boş olamaz)')
    ap.add_argument('--open-item', action='append', default=[]); ap.add_argument('--dry', action='store_true')
    ap.add_argument('--lock-dir', default=None, help='çıktı klasörü (varsayılan: <root>/on_kayit)'); ap.add_argument('--root', default=PROJ, help='depo kökü (kod, kilit, plan, kart yolları)')
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root); gdir = os.path.abspath(a.dir)
    ldir = os.path.abspath(a.lock_dir) if a.lock_dir else os.path.join(root, 'on_kayit')
    need(a.gate.strip() != '', '--gate boş olamaz'); need(a.decisions.strip() != '', '--decisions boş olamaz')
    need(all(isinstance(x, str) and x.strip() != '' for x in a.open_item), '--open-item boş olamaz')
    need(not inside(ldir, gdir), 'kilit klasörü paket klasörünün içinde/aynı olamaz')
    card_p = os.path.abspath(a.card)
    need(os.path.isfile(card_p), f'kart dosyası yok: {a.card}')
    need(inside(card_p, os.path.join(root, 'on_kayit')), f'kart <root>/on_kayit/ altında olmalı: {a.card}')
    P = PACKAGES[a.package]
    if P.get('card_rel'): need(same_path(card_p, os.path.join(root, *P['card_rel'].split('/'))), f"{a.package} için --card yalnız {P['card_rel']} olabilir: {a.card}")
    plan_p = os.path.join(root, *PLAN_REL.split('/')); need(os.path.isfile(plan_p), f'plan dosyası yok: {PLAN_REL}')
    P = PACKAGES[a.package]
    pre = check_preconditions(a.package, a.system, gdir, root)
    out = os.path.join(ldir, P['lock_name'][a.system].format(v8=pre['v8']))
    need(not os.path.exists(out), f'çıktı kilit dosyası zaten var, üzerine yazılmaz: {out}')
    if os.path.isdir(ldir):
        pat = P['lock_glob'](a.system); other = [f for f in os.listdir(ldir) if pat.match(f)]
        need(not other, f'aynı paket ve sistem için kilit zaten var, ikinci kilit yazılmaz: {other}')
    L = build_lock(a.package, a.system, gdir, root, pre, a.gate, a.decisions, a.open_item, card_p, plan_p)
    text = json.dumps(L, indent=1, ensure_ascii=False) + '\n'
    if a.dry:
        print(text); print('DRY: yazılmadı:', out); return 0
    atomic_write_new(out, text)
    chk = jload(out); need(chk == L, 'yazılan dosya yeniden okunduğunda içerik farklı')
    print(f'yazıldı: {out}\nsha256: {sha_file(out)}')
    return 0

if __name__ == '__main__':
    try: sys.exit(run())
    except Refuse as e:
        print(f'REDDEDİLDİ: {e}', file=sys.stderr); sys.exit(1)
