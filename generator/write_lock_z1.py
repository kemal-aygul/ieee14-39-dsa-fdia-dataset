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
# Z1b (değerlendirme katmanları; tanım kartı on_kayit/Z1B_TANIM_KARTI.md SHA 5427db95…; --card YALNIZ koşu eki on_kayit/Z1B_KOSU_EKI.md; tanım kartı yol+SHA ayrıca card_def_* anahtarlarında):
#   klasör runs/<sistem>_strata_v1 (TAM 6 dosya: strata_ids.npz, report.json, manifest.json, access_log.jsonl, audit.json, audit_access_log.jsonl; alt klasör yok); özet on_kayit/DEGERLENDIRME_KATMANLARI_*.json (önceden write_strata_summary.py ile yazılmış olmalı).
#   Ön denetimler: audit.json pass_/delivery_verdict true, groups_spec 'all', failed_checks [], atlanmış denetim yok, code_sha256 = diskteki audit_strata.py; manifest code_sha256 = diskteki strata_ids.py (P-3), card_sha256 = pin;
#     rows_total = kart §6; özet dosyası write_strata_summary.py çıktısıyla bayt düzeyinde aynı; points_files (manifest = ana kilit = disk), constants_sha256 (manifest = Sb kilidi = disk), 5 kaynak kilit (manifest.locks = disk);
#     audit_access_log.jsonl role=='audit-read' girdileri TAM {strata_ids.npz, report.json, manifest.json, access_log.jsonl} ve SHA'ları diskle aynı (denetimden sonra değişen bayt reddedilir);
#     kod sınaması raporu all_pass true ve code.sha256 = diskteki strata_ids.py SHA'sı.
# Z1d (birleştirme tablosu; tanım kartı on_kayit/Z1D_BIRLESTIRME_KARTI.md SHA 4209f6c0…; --card YALNIZ koşu eki on_kayit/Z1D_KOSU_EKI.md; şartname plan_taslak/Z1D_KILIT_SPEC.md; tanım kartı yol+SHA card_def_* anahtarlarında):
#   klasör runs/<sistem>_join_v1 (TAM 8 dosya: join_table.npz, files.json, schema.json, report.json, manifest.json, access_log.jsonl, audit.json, audit_access_log.jsonl; alt klasör yok); ayrı özet dosyası yok.
#   Ön denetimler: audit.json pass_/delivery_verdict true, groups_spec 'all', failed_checks [], atlanmış denetim yok, n_checks == len(checks), code_sha256 = diskteki audit_join.py, card_sha256_expected = pin;
#     manifest code_sha256 = diskteki join_table.py (P-3), card_sha256 = pin, groups_spec 'all', python 3.12.10, numpy 2.3.5, files TAM 5 üretici dosyası (diskle aynı), locks == 6 kaynak kilit (diskle aynı);
#     report.json: card_sha256 pin, groups_spec 'all', n_table_rows 144000, rows / rows_in_row_set / rows_dsa_file_ge0 / n_dsa_op_ids kart §5 değerleri, counts aşama toplamları bunlarla aynı;
#     files.json: her girdinin SHA'sı diskle aynı; audit_access_log.jsonl role=='audit-read' girdileri TAM {join_table.npz, files.json, schema.json, report.json, manifest.json, access_log.jsonl} ve SHA'ları diskle aynı;
#     kod sınaması raporu (runs/join_codetest_<üretici SHA ilk 8>/report.json) all_pass true, code.sha256 = üretici, test_code_sha256 = diskteki code_test_join.py.
#     kilit `counts` = report.json counts (bölme × aşama, aynen); report.json counts ile audit.json counts hücre hücre eşit (S-1).
#     files.json tür sayıları tam koşu (dsa_labels 2, points 2, records_a/b 120, attack_log 120, graph/loc 240, strata 1, features_primary 2) ve girdiler manifest.input_files ile aynı; audit.json totals/counts report.json ile aynı.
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

# ----------------------------------------------------------------------------- Z1b (değerlendirme katmanları; on_kayit/Z1B_TANIM_KARTI.md)
Z1B_CARD_DEF_REL = 'on_kayit/Z1B_TANIM_KARTI.md'
Z1B_CARD_DEF_PIN = '5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848'
Z1B_ANNEX_REL = 'on_kayit/Z1B_KOSU_EKI.md'
Z1B_SUMMARY_SCHEMA = 'z1b_summary_v1'
Z1B_N_GROUPS = 120
Z1B_EXPECTED_ROWS = {'ieee14': {'S-a': 14400, 'S-b': 115262}, 'ieee39': {'S-a': 14400, 'S-b': 116800}}   # kart §6
Z1B_FOLDER_FILES = {'strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl'}
Z1B_PRODUCER_REL = 'generator/strata_ids.py'; Z1B_AUDITOR_REL = 'generator/audit_strata.py'; Z1B_CODETEST_REL = 'generator/code_test_strata.py'
Z1B_SELFTEST_REL = 'generator/selftest_audit_strata.py'; Z1B_SUMMARY_WRITER_REL = 'generator/write_strata_summary.py'
Z1B_STRATA = {'K1': 'group_band', 'K2': 'topology_id: base/n1', 'K3': 'attack_family', 'K4': 'target_magnitude tersilleri (kart §3)',
              'K5': 'dos_rate (D1), len(rtu_lost) (D2)', 'K6': 'points.json event_type'}
Z1B_VAL_NOTE = 'Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır (kart §1).'
Z1B_SUMMARY_KEYS = {'schema', 'system', 'source_v8', 'card_def_file', 'card_def_sha256', 'annex_file', 'annex_sha256', 'strata', 'k4', 'counts', 'counts_l3', 'rows_total', 'run_dir', 'run_files',
                    'audit_n_checks', 'audit_verdict', 'val_note', 'writer_file', 'writer_sha256'}
Z1B_REQUIRED_CHECKS = ('card', 'constants', 'points_binding', 'source_files_sha', 'graph_files_sha', 'labels_loc_sha', 'cuts_defined', 'pre_source_fields', 'pre_split_group', 'pre_record_id',
                       'pre_family', 'pre_target_magnitude', 'pre_dos_rate', 'pre_rtu_lost', 'pre_topology_id', 'pre_points', 'pre_event', 'pre_row_totals', 'order_vs_graph', 'order_vs_labels_loc',
                       'producer_files', 'layout_keys', 'layout_dtypes_shapes', 'row_set', 'row_order', 'col_record_id', 'col_stage', 'col_split', 'col_group_id', 'col_band', 'col_topo',
                       'col_topology_id', 'col_family', 'col_mag_bin', 'col_dos_p', 'col_rtu_k', 'col_event', 'col_bus_label_defined', 'report_present', 'report_card_sha', 'report_cuts',
                       'report_numpy', 'report_source_shas', 'report_counts_5b', 'report_counts_l3', 'report_hygiene', 'manifest', 'producer_access_log', 'locks', 'own_access')
def _z1b_sys(system):
    if system == 'ieee14':
        v8 = None; lk = lambda n: f'on_kayit/analiz_kumesi_kilidi_ieee14{n}.json'
        return dict(v8=v8, run_dir='runs/ieee14_strata_v1', summary='on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json',
                    points=('runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json'), constants='runs/static_b_0411896d/constants.json',
                    root_lock=lk(''), sb_lock=lk('_ek_Sb'),
                    locks=[lk(''), lk('_ek_G'), lk('_ek_Sa'), lk('_ek_Sb'), lk('_ek_Z1c')])
    v8 = '88d748d4'; lk = lambda n: f'on_kayit/analiz_kumesi_kilidi_ieee39{n}.json'
    return dict(v8=v8, run_dir='runs/ieee39_strata_v1', summary='on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json',
                points=('runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json'), constants='runs/ieee39_static_b_88d748d4/constants.json',
                root_lock=lk(''), sb_lock=lk(f'_ek_Sb39_{v8}'),
                locks=[lk(''), lk(f'_ek_G_{v8}'), lk(f'_ek_Sa39_{v8}'), lk(f'_ek_Sb39_{v8}'), lk(f'_ek_Z1c_{v8}')])

def _is_int(x): return isinstance(x, int) and not isinstance(x, bool)

def _read_json_strict(p, what):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except (ValueError, OSError) as e: raise Refuse(f'{what} okunamadı/JSON olarak çözümlenemedi: {e}')

Z1B_AUDIT_READ_FILES = {'strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl'}

def check_audit_read(gdir, root, files, expected):
    """Kart B-1/R-1 (şartname §6): audit_access_log.jsonl içinde role == 'audit-read' olan ve koşu klasörüne çözülen girdiler TAM olarak `expected` kümesini kapsar (Z1b: Z1B_AUDIT_READ_FILES; Z1d: Z1D_AUDIT_READ_FILES);
    her dosya için kayıtlı SHA tek ve diskteki SHA'ya eşittir (denetimin okuduğu baytlar = bugünkü baytlar; çelişen yinelenen SHA reddedilir)."""
    got = {}
    with open(os.path.join(gdir, 'audit_access_log.jsonl'), encoding='utf-8') as f:
        for ln, line in enumerate(f, 1):
            if not line.strip(): continue
            try: e = json.loads(line)
            except ValueError: raise Refuse(f'audit_access_log.jsonl satır {ln} çözümlenemedi')
            if not isinstance(e, dict) or e.get('role') != 'audit-read': continue
            pth = e.get('path'); sh = e.get('sha256')
            need(isinstance(pth, str) and isinstance(sh, str), f'audit_access_log.jsonl satır {ln}: audit-read girdisi path/sha256 içermiyor')
            full = pth if (os.path.isabs(pth) or re.match(r'^[A-Za-z]:', pth)) else os.path.join(root, *re.split(r'[\\/]', pth))
            if same_path(os.path.dirname(full), gdir): got.setdefault(os.path.basename(full), set()).add(sh)
    miss = sorted(expected - set(got)); extra = sorted(set(got) - expected)
    need(not miss, f'audit_access_log.jsonl audit-read kaydı yok (denetlenmemiş): {miss}')
    need(not extra, f'audit_access_log.jsonl beklenmeyen audit-read kaydı: {extra}')
    for fn in sorted(expected): need(got[fn] == {files[fn]}, f'audit-read SHA diskteki ile uyuşmuyor ya da çelişkili (denetimden sonra değişmiş): {fn}')

def z1b_check_audit_read(gdir, root, files): return check_audit_read(gdir, root, files, Z1B_AUDIT_READ_FILES)

def z1b_check(system, gdir, root, card_p):
    """Z1b ön denetimleri (hepsi yazmadan önce; biri tutmazsa Refuse). Kilit kurmak için gereken her şeyi döndürür."""
    S = _z1b_sys(system); R = lambda rel: os.path.join(root, *rel.split('/'))
    need(same_path(gdir, R(S['run_dir'])), f"--dir yalnız {S['run_dir']} olabilir: {gdir}")
    need(os.path.isdir(gdir), f'klasör yok: {gdir}')
    entries = sorted(os.listdir(gdir))
    subs = [e for e in entries if os.path.isdir(os.path.join(gdir, e))]
    need(not subs, f'klasörde alt klasör var: {subs}')
    missing = sorted(Z1B_FOLDER_FILES - set(entries)); extra = sorted(set(entries) - Z1B_FOLDER_FILES)
    need(not missing, f'klasörde zorunlu dosya(lar) yok: {missing}'); need(not extra, f'klasörde beklenmeyen dosya(lar) var: {extra}')
    files_disk = {e: sha_file(os.path.join(gdir, e)) for e in entries}
    rep = _read_json_strict(os.path.join(gdir, 'report.json'), 'report.json'); man = _read_json_strict(os.path.join(gdir, 'manifest.json'), 'manifest.json')
    aud = _read_json_strict(os.path.join(gdir, 'audit.json'), 'audit.json')
    need(isinstance(rep, dict) and isinstance(man, dict) and isinstance(aud, dict), 'report.json/manifest.json/audit.json nesne değil')
    # kod dosyaları
    code = {}
    for k, rel in (('producer', Z1B_PRODUCER_REL), ('auditor', Z1B_AUDITOR_REL), ('codetest', Z1B_CODETEST_REL), ('selftest', Z1B_SELFTEST_REL), ('summary_writer', Z1B_SUMMARY_WRITER_REL)):
        need(os.path.isfile(R(rel)), f'{rel} yok'); code[k] = sha_file(R(rel))
    # tanım kartı ve koşu eki
    need(os.path.isfile(R(Z1B_CARD_DEF_REL)), f'tanım kartı diskte yok: {Z1B_CARD_DEF_REL}')
    card_def_sha = sha_file(R(Z1B_CARD_DEF_REL)); need(card_def_sha == Z1B_CARD_DEF_PIN, f'diskteki tanım kartı SHA değeri pinle uyuşmuyor: {Z1B_CARD_DEF_REL}')
    # --- audit.json
    need(aud.get('pass_') is True, 'audit.json pass_ true değil')
    need(aud.get('delivery_verdict') is True, 'audit.json delivery_verdict true değil (kısmi/--groups koşusu teslim edilemez)')
    need(aud.get('groups_spec') == 'all', f"audit.json groups_spec {aud.get('groups_spec')!r} ≠ 'all'")
    need(aud.get('failed_checks') == [], f"audit.json failed_checks boş değil: {aud.get('failed_checks')!r}")
    need(aud.get('system') == system, f"audit.json sistemi ({aud.get('system')!r}) ≠ {system}")
    need(aud.get('run_dir') == os.path.basename(gdir.rstrip('/\\')), f"audit.json run_dir ({aud.get('run_dir')!r}) başka bir klasörü denetlemiş")
    need(isinstance(aud.get('code_sha256'), str) and HEX64.match(aud['code_sha256']), 'audit.json code_sha256 yok/biçimsiz')
    need(aud['code_sha256'] == code['auditor'], f'audit.json code_sha256 diskteki {Z1B_AUDITOR_REL} SHA değeriyle uyuşmuyor (denetim koşusundan sonra denetçi değişmiş)')
    need(aud.get('card_sha256_expected') == Z1B_CARD_DEF_PIN, 'audit.json card_sha256_expected pin değil')
    ch = aud.get('checks'); need(isinstance(ch, dict) and ch, 'audit.json checks yok')
    need(_is_int(aud.get('n_checks')) and aud['n_checks'] == len(ch), 'audit.json n_checks ≠ checks sayısı')
    miss = [k for k in Z1B_REQUIRED_CHECKS if k not in ch]; need(not miss, f'audit.json zorunlu denetim(ler) yok: {miss}')
    for k, v in ch.items():
        need(isinstance(v, dict) and v.get('pass_') is True, f'audit.json {k} geçmedi')
        need(not v.get('skipped'), f'audit.json {k} atlanmış (doğrulanmamış)')
    w = aud.get('warnings'); need(isinstance(w, list) and all(isinstance(x, str) for x in w), 'audit.json warnings metin listesi değil')
    # --- report.json
    need(rep.get('system') == system, f"report.json sistemi ({rep.get('system')!r}) ≠ {system}")
    need(rep.get('groups_spec') == 'all', f"report.json groups_spec {rep.get('groups_spec')!r} ≠ 'all'")
    need(rep.get('schema') == 'strata_ids/1', f"report.json schema {rep.get('schema')!r}")
    need(rep.get('card_file') == Z1B_CARD_DEF_REL, f"report.json card_file {rep.get('card_file')!r} ≠ {Z1B_CARD_DEF_REL!r}")
    need(rep.get('card_sha256') == Z1B_CARD_DEF_PIN, 'report.json card_sha256 pin değil')
    rt = rep.get('rows_total'); need(rt == Z1B_EXPECTED_ROWS[system] and all(_is_int(v) for v in (rt or {}).values()), f'report.json rows_total {rt!r} ≠ {Z1B_EXPECTED_ROWS[system]!r} (kart §6)')
    n_rows = sum(rt.values()); need(rep.get('n_table_rows') == n_rows, f"report.json n_table_rows ({rep.get('n_table_rows')!r}) ≠ rows_total toplamı ({n_rows})")
    pc = rep.get('preconditions'); need(isinstance(pc, dict) and pc.get('passed') is True and pc.get('row_counts_checked') is True, 'report.json preconditions geçmedi ya da satır sayıları denetlenmemiş')
    k4 = rep.get('k4'); need(isinstance(k4, dict) and _is_int(k4.get('n')) and k4['n'] > 0 and isinstance(k4.get('q1_hex'), str) and isinstance(k4.get('q2_hex'), str) and isinstance(k4.get('numpy_version'), str), 'report.json k4 düğümü eksik/biçimsiz')
    for k in ('counts', 'counts_l3'):
        need(isinstance(rep.get(k), dict) and isinstance(rep[k].get('rows'), list), f'report.json {k} yok/biçimsiz')
        need(sum(r[-1] for r in rep[k]['rows']) == n_rows, f'report.json {k} toplamı satır sayısıyla uyuşmuyor')
    gid = rep.get('group_ids'); need(isinstance(gid, list) and all(_is_int(x) for x in gid) and gid == sorted(set(gid)) and len(gid) == Z1B_N_GROUPS, f'report.json group_ids {Z1B_N_GROUPS} grup (sıralı, tekil) değil')
    # --- audit.json ile report.json tutarlılığı
    cuts = (aud.get('train_only') or {}).get('cuts'); need(isinstance(cuts, dict), 'audit.json train_only.cuts yok')
    need((cuts.get('n'), cuts.get('q1_hex'), cuts.get('q2_hex'), cuts.get('numpy')) == (k4['n'], k4['q1_hex'], k4['q2_hex'], k4['numpy_version']), 'audit.json train_only.cuts report.json k4 ile uyuşmuyor')
    ar = aud.get('rows'); need(isinstance(ar, dict), 'audit.json rows yok')
    need(sum(v for k_, v in ar.items() if k_.endswith('/a')) == rt['S-a'] and sum(v for k_, v in ar.items() if k_.endswith('/b')) == rt['S-b'] and aud.get('n_rows') == n_rows, 'audit.json satır sayıları report.json rows_total ile uyuşmuyor')
    # --- manifest.json (P-3 dahil)
    need(man.get('system') == system, f"manifest.json sistemi ({man.get('system')!r}) ≠ {system}")
    need(man.get('schema') == 'strata_ids/1', f"manifest.json schema {man.get('schema')!r}")
    need(man.get('groups_spec') == 'all', f"manifest.json groups_spec {man.get('groups_spec')!r} ≠ 'all'")
    need(man.get('code_file') == Z1B_PRODUCER_REL, f"manifest.json code_file {man.get('code_file')!r} ≠ {Z1B_PRODUCER_REL!r}")
    need(isinstance(man.get('code_sha256'), str) and HEX64.match(man['code_sha256']), 'manifest.json code_sha256 yok/biçimsiz')
    need(man['code_sha256'] == code['producer'], f'manifest.json code_sha256 diskteki {Z1B_PRODUCER_REL} SHA değeriyle uyuşmuyor (koşudan sonra üretici değişmiş)')
    need(man.get('card_file') == Z1B_CARD_DEF_REL, f"manifest.json card_file {man.get('card_file')!r} ≠ {Z1B_CARD_DEF_REL!r}")
    need(man.get('card_sha256') == Z1B_CARD_DEF_PIN, 'manifest.json card_sha256 pin değil')
    need(man.get('group_ids') == gid, 'manifest.json group_ids report.json ile uyuşmuyor')
    need(man.get('n_table_rows') == n_rows, 'manifest.json n_table_rows rows_total toplamı değil')
    mf = man.get('files'); want = {'strata_ids.npz', 'report.json', 'access_log.jsonl'}
    need(isinstance(mf, dict) and set(mf) == want, f"manifest.json files anahtarları {sorted(mf) if isinstance(mf, dict) else mf!r} ≠ {sorted(want)}")
    for fn, sh in mf.items(): need(files_disk.get(fn) == sh, f'manifest.json files SHA diskteki ile uyuşmuyor: {fn}')
    with open(os.path.join(gdir, 'access_log.jsonl'), encoding='utf-8') as f: nl = sum(1 for l in f if l.strip())
    need(man.get('access_log_entries') == nl, f"manifest.json access_log_entries ({man.get('access_log_entries')!r}) ≠ access_log.jsonl satır sayısı ({nl})")
    # points.json: manifest = disk = ana kilit
    root_lock = _read_json_strict(R(S['root_lock']), S['root_lock']) if os.path.isfile(R(S['root_lock'])) else None
    need(isinstance(root_lock, dict) and isinstance(root_lock.get('sha256'), dict), f"ana kilit yok/biçimsiz: {S['root_lock']}")
    mp = man.get('points_files'); need(isinstance(mp, dict) and sorted(mp) == sorted(S['points']), f"manifest.json points_files anahtarları {sorted(mp) if isinstance(mp, dict) else mp!r} ≠ {sorted(S['points'])}")
    points = {}
    for rel in S['points']:
        need(os.path.isfile(R(rel)), f'points dosyası diskte yok: {rel}'); sh = sha_file(R(rel))
        need(mp[rel] == sh, f'points_files SHA manifest ile diskte uyuşmuyor: {rel}'); need(root_lock['sha256'].get(rel) == sh, f'points_files SHA ana kilitteki değerle uyuşmuyor: {rel}')
        points[rel] = sh
    # constants.json: manifest = disk = Sb kilidi
    sb_lock = _read_json_strict(R(S['sb_lock']), S['sb_lock']) if os.path.isfile(R(S['sb_lock'])) else None
    need(isinstance(sb_lock, dict) and isinstance(sb_lock.get('static_b_files'), dict), f"Sb kilidi yok/biçimsiz: {S['sb_lock']}")
    need(os.path.isfile(R(S['constants'])), f"constants.json diskte yok: {S['constants']}"); csha = sha_file(R(S['constants']))
    need(man.get('constants_sha256') == csha, 'constants_sha256 manifest ile diskte uyuşmuyor'); need(sb_lock['static_b_files'].get('constants.json') == csha, 'constants_sha256 Sb kilidindeki değerle uyuşmuyor')
    # kaynak kilitler: manifest.locks = disk
    ml = man.get('locks'); need(isinstance(ml, dict) and sorted(ml) == sorted(S['locks']), f"manifest.json locks anahtarları {sorted(ml) if isinstance(ml, dict) else ml!r} ≠ {sorted(S['locks'])}")
    locks = {}
    for rel in S['locks']:
        need(os.path.isfile(R(rel)), f'kaynak kilit diskte yok: {rel}'); sh = sha_file(R(rel)); need(ml[rel] == sh, f'lock_files SHA manifest ile diskte uyuşmuyor: {rel}'); locks[rel] = sh
    # kod sınaması raporu
    ct_rel = f"runs/strata_codetest_{code['producer'][:8]}/report.json"
    need(os.path.isfile(R(ct_rel)), f'kod sınaması raporu yok: {ct_rel}')
    ct = _read_json_strict(R(ct_rel), ct_rel); need(isinstance(ct, dict), 'kod sınaması raporu nesne değil')
    need(ct.get('all_pass') is True, 'kod sınaması raporu all_pass true değil')
    cc = ct.get('code'); need(isinstance(cc, dict) and cc.get('file') == Z1B_PRODUCER_REL and cc.get('sha256') == code['producer'], 'kod sınaması raporu code.sha256 diskteki üretici SHA değeriyle uyuşmuyor')
    need(ct.get('test_code_sha256') == code['codetest'], f'kod sınaması raporu test_code_sha256 diskteki {Z1B_CODETEST_REL} SHA değeriyle uyuşmuyor')
    need(ct.get('card_sha256') == Z1B_CARD_DEF_PIN, 'kod sınaması raporu card_sha256 pin değil')
    z1b_check_audit_read(gdir, root, files_disk)
    # --- --card = koşu eki; özet dosyası write_strata_summary.py çıktısıyla bayt düzeyinde aynı olmalı
    need(same_path(card_p, R(Z1B_ANNEX_REL)), f'Z1b için --card yalnız {Z1B_ANNEX_REL} olabilir')
    sum_p = R(S['summary']); need(os.path.isfile(sum_p), f"özet dosyası yok (önce write_strata_summary.py): {S['summary']}")
    sum_sha = sha_file(sum_p); sobj = _read_json_strict(sum_p, S['summary']); need(isinstance(sobj, dict), 'özet dosyası nesne değil')
    need(set(sobj) == Z1B_SUMMARY_KEYS, f'özet anahtar kümesi §2 ile uyuşmuyor: eksik {sorted(Z1B_SUMMARY_KEYS - set(sobj))}, fazla {sorted(set(sobj) - Z1B_SUMMARY_KEYS)}')
    exp = dict(schema=Z1B_SUMMARY_SCHEMA, system=system, source_v8=S['v8'], card_def_file=Z1B_CARD_DEF_REL, card_def_sha256=card_def_sha, annex_file=Z1B_ANNEX_REL, annex_sha256=sha_file(card_p),
               strata=dict(Z1B_STRATA), k4=rep['k4'], counts=rep['counts'], counts_l3=rep['counts_l3'], rows_total=rep['rows_total'], run_dir=S['run_dir'], run_files=files_disk,
               audit_n_checks=aud['n_checks'], audit_verdict='PASS', val_note=Z1B_VAL_NOTE, writer_file=Z1B_SUMMARY_WRITER_REL, writer_sha256=code['summary_writer'])
    bad = sorted(k for k in exp if sobj.get(k) != exp[k]); need(not bad, f'özet içeriği koşu klasörü/kartlar/diskle tutarsız: {bad}')
    with open(sum_p, 'rb') as f: raw = f.read()
    need(raw == (json.dumps(exp, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8'), 'özet dosyası write_strata_summary.py biçiminde değil (bayt düzeyinde fark)')
    return dict(S=S, files_disk=files_disk, code=code, rep=rep, aud=aud, points=points, constants_sha=csha, locks=locks, ct_rel=ct_rel, ct_sha=sha_file(R(ct_rel)), sum_sha=sum_sha, card_def_sha=card_def_sha)

def z1b_build(system, gdir, root, pre, gate, decisions, open_items, card_p, plan_p):
    S = pre['S']; code = pre['code']; R = lambda rel: os.path.join(root, *rel.split('/'))
    for k, rel in (('producer', Z1B_PRODUCER_REL), ('auditor', Z1B_AUDITOR_REL), ('codetest', Z1B_CODETEST_REL), ('selftest', Z1B_SELFTEST_REL), ('summary_writer', Z1B_SUMMARY_WRITER_REL)):
        need(sha_file(R(rel)) == code[k], f'{rel} SHA denetim sırasında değişti')
    aud = pre['aud']; rep = pre['rep']
    return dict(locked_at=time.strftime('%Y-%m-%d %H:%M:%S'), scope='Z1-b değerlendirme katmanları',
                package='Z1b', system=system, source_v8=S['v8'], dir=rel_to_root(gdir, root), files=pre['files_disk'], n_files=len(pre['files_disk']),
                producer_code_file=Z1B_PRODUCER_REL, producer_code_sha256=code['producer'], auditor_code_file=Z1B_AUDITOR_REL, auditor_code_sha256=code['auditor'],
                codetest_file=Z1B_CODETEST_REL, codetest_sha256=code['codetest'], codetest_report_file=pre['ct_rel'], codetest_report_sha256=pre['ct_sha'],
                selftest_file=Z1B_SELFTEST_REL, selftest_sha256=code['selftest'],
                audit_verdict='PASS', audit_n_checks=aud['n_checks'], audit_failed=[], audit_warnings=list(aud['warnings']),
                rows_total=rep['rows_total'], k4=rep['k4'], points_files=pre['points'], constants_file=S['constants'], constants_sha256=pre['constants_sha'],
                lock_files=pre['locks'], n_lock_files=len(pre['locks']), summary_file=S['summary'], summary_sha256=pre['sum_sha'],
                summary_writer_file=Z1B_SUMMARY_WRITER_REL, summary_writer_sha256=code['summary_writer'],
                plan_file=PLAN_REL, plan_sha256=sha_file(plan_p), card_file=rel_to_root(card_p, root), card_sha256=sha_file(card_p),
                card_def_file=Z1B_CARD_DEF_REL, card_def_sha256=pre['card_def_sha'],
                gate=gate, decisions=decisions, open_items=list(open_items), writer=WRITER_REL, writer_sha256=sha_file(os.path.abspath(__file__)))

# ----------------------------------------------------------------------------- Z1d (birleştirme tablosu; on_kayit/Z1D_BIRLESTIRME_KARTI.md; şartname plan_taslak/Z1D_KILIT_SPEC.md)
Z1D_CARD_DEF_REL = 'on_kayit/Z1D_BIRLESTIRME_KARTI.md'
Z1D_CARD_DEF_PIN = '4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d'
Z1D_ANNEX_REL = 'on_kayit/Z1D_KOSU_EKI.md'
Z1D_N_GROUPS = 120
Z1D_PYTHON = '3.12.10'; Z1D_NUMPY = '2.3.5'
Z1D_FOLDER_FILES = {'join_table.npz', 'files.json', 'schema.json', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl'}
Z1D_AUDIT_READ_FILES = {'join_table.npz', 'files.json', 'schema.json', 'report.json', 'manifest.json', 'access_log.jsonl'}
Z1D_MANIFEST_FILES = {'join_table.npz', 'files.json', 'schema.json', 'report.json', 'access_log.jsonl'}
Z1D_PRODUCER_REL = 'generator/join_table.py'; Z1D_AUDITOR_REL = 'generator/audit_join.py'; Z1D_CODETEST_REL = 'generator/code_test_join.py'; Z1D_SELFTEST_REL = 'generator/selftest_audit_join.py'
Z1D_SCHEMA = 'join_table/1'; Z1D_FILES_SCHEMA = 'join_files/1'
Z1D_KINDS = {'dsa_labels', 'points', 'records_a', 'records_b', 'attack_log', 'graph', 'loc', 'strata', 'features_primary'}
Z1D_SPLITS = ('train', 'val', 'cal', 'test')
Z1D_COUNT_COLUMNS = ['split', 'stage', 'n_rows', 'n_in_row_set', 'n_dsa_file_ge0', 'n_dsa_distinct_op_id']
Z1D_N_TABLE_ROWS = 144000; Z1D_N_DSA_OP_IDS = 3100
Z1D_ROWS = {'S-a': 14400, 'S-b': 129600}                                                                   # kart §3, §5
Z1D_ROWS_DSA_GE0 = {'S-a': 12400, 'S-b': 111600}; Z1D_ROWS_DSA_NEG = {'S-a': 2000, 'S-b': 18000}          # kart §5 (her sistem)
Z1D_ROWS_IN_ROW_SET = {'ieee14': {'S-a': 14400, 'S-b': 115262}, 'ieee39': {'S-a': 14400, 'S-b': 116800}}   # kart §5 (Z1c/Z1b ile aynı)
Z1D_SCOPE = 'Z1-d birleştirme tablosu'
Z1D_KIND_COUNTS = {'dsa_labels': 2, 'points': 2, 'records_a': 120, 'records_b': 120, 'attack_log': 120, 'graph': 240, 'loc': 240, 'strata': 1, 'features_primary': 2}   # kart §2 / audit_join J2 (tam koşu)
def _z1d_sys(system):
    if system == 'ieee14':
        v8 = None; lk = lambda n: f'on_kayit/analiz_kumesi_kilidi_ieee14{n}.json'
        return dict(v8=v8, run_dir='runs/ieee14_join_v1', locks=[lk(''), lk('_ek_Sa'), lk('_ek_Sb'), lk('_ek_G'), lk('_ek_Z1c'), lk('_ek_Z1b')])
    v8 = '88d748d4'; lk = lambda n: f'on_kayit/analiz_kumesi_kilidi_ieee39{n}.json'
    return dict(v8=v8, run_dir='runs/ieee39_join_v1', locks=[lk(''), lk(f'_ek_Sa39_{v8}'), lk(f'_ek_Sb39_{v8}'), lk(f'_ek_G_{v8}'), lk(f'_ek_Z1c_{v8}'), lk(f'_ek_Z1b_{v8}')])

def _int_map(d, expect, what):
    """{'S-a': int, 'S-b': int} düğümü: anahtarlar tam, değerler (bool/float olmayan) tamsayı ve beklenene eşit."""
    need(isinstance(d, dict) and set(d) == set(expect) and all(_is_int(v) for v in d.values()), f'report.json {what} {d!r} biçimsiz (beklenen anahtarlar {sorted(expect)}, tamsayı değerler)')
    need(d == expect, f'report.json {what} {d!r} ≠ {expect!r} (kart §5)')

def z1d_counts(rep, rows, rowset, ge0, n_ops):
    """counts düğümü (bölme × aşama): aşama toplamları rows / rows_in_row_set / rows_dsa_file_ge0 / n_dsa_op_ids ile aynı (şartname §2 son madde)."""
    c = rep.get('counts')
    need(isinstance(c, dict) and c.get('columns') == Z1D_COUNT_COLUMNS and isinstance(c.get('rows'), list) and c['rows'], f'report.json counts yok/biçimsiz (columns {Z1D_COUNT_COLUMNS})')
    tot = {'sa': [0, 0, 0, 0], 'sb': [0, 0, 0, 0]}; seen = set()
    for r in c['rows']:
        need(isinstance(r, list) and len(r) == 6 and isinstance(r[0], str) and isinstance(r[1], str) and all(_is_int(x) and x >= 0 for x in r[2:]), f'report.json counts satırı biçimsiz: {r!r}')
        need(r[0] in Z1D_SPLITS and r[1] in tot, f'report.json counts satırı bilinmeyen bölme/aşama: {r[:2]!r}')
        need((r[0], r[1]) not in seen, f'report.json counts yinelenen bölme×aşama: {r[:2]!r}'); seen.add((r[0], r[1]))
        need(r[3] <= r[2] and r[4] <= r[2] and r[5] <= r[4], f'report.json counts satırı tutarsız (alt küme sayısı üst kümeden büyük): {r!r}')
        for i in range(4): tot[r[1]][i] += r[2 + i]
    for st, lab in (('sa', 'S-a'), ('sb', 'S-b')):
        want = [rows[lab], rowset[lab], ge0[lab], n_ops]
        need(tot[st] == want, f'report.json counts aşama toplamları ({lab}) {tot[st]!r} ≠ rows/rows_in_row_set/rows_dsa_file_ge0/n_dsa_op_ids {want!r}')

def z1d_check(system, gdir, root, card_p):
    """Z1d ön denetimleri (şartname §2; hepsi yazmadan önce, biri tutmazsa Refuse). Kilit kurmak için gereken her şeyi döndürür."""
    S = _z1d_sys(system); R = lambda rel: os.path.join(root, *rel.split('/'))
    need(same_path(gdir, R(S['run_dir'])), f"--dir yalnız {S['run_dir']} olabilir: {gdir}")
    need(os.path.isdir(gdir), f'klasör yok: {gdir}')
    entries = sorted(os.listdir(gdir))
    subs = [e for e in entries if os.path.isdir(os.path.join(gdir, e))]
    need(not subs, f'klasörde alt klasör var: {subs}')
    missing = sorted(Z1D_FOLDER_FILES - set(entries)); extra = sorted(set(entries) - Z1D_FOLDER_FILES)
    need(not missing, f'klasörde zorunlu dosya(lar) yok: {missing}'); need(not extra, f'klasörde beklenmeyen dosya(lar) var: {extra}')
    files_disk = {e: sha_file(os.path.join(gdir, e)) for e in entries}
    J = lambda fn: _read_json_strict(os.path.join(gdir, fn), fn)
    rep = J('report.json'); man = J('manifest.json'); aud = J('audit.json'); fj = J('files.json'); sch = J('schema.json')
    need(all(isinstance(x, dict) for x in (rep, man, aud, fj, sch)), 'report.json/manifest.json/audit.json/files.json/schema.json nesne değil')
    # kod dosyaları
    code = {}
    for k, rel in (('producer', Z1D_PRODUCER_REL), ('auditor', Z1D_AUDITOR_REL), ('codetest', Z1D_CODETEST_REL), ('selftest', Z1D_SELFTEST_REL)):
        need(os.path.isfile(R(rel)), f'{rel} yok'); code[k] = sha_file(R(rel))
    # tanım kartı (pin)
    need(os.path.isfile(R(Z1D_CARD_DEF_REL)), f'tanım kartı diskte yok: {Z1D_CARD_DEF_REL}')
    card_def_sha = sha_file(R(Z1D_CARD_DEF_REL)); need(card_def_sha == Z1D_CARD_DEF_PIN, f'diskteki tanım kartı SHA değeri pinle uyuşmuyor: {Z1D_CARD_DEF_REL}')
    # kaynak kilitler (lock_files): 6, diskle aynı
    locks = {}
    for rel in sorted(S['locks']):
        need(os.path.isfile(R(rel)), f'kaynak kilit diskte yok: {rel}'); locks[rel] = sha_file(R(rel))
    need(len(locks) == 6, 'kaynak kilit sayısı 6 değil')
    # --- audit.json
    need(aud.get('pass_') is True, 'audit.json pass_ true değil')
    need(aud.get('delivery_verdict') is True, 'audit.json delivery_verdict true değil (kısmi/--groups koşusu teslim edilemez)')
    need(aud.get('groups_spec') == 'all', f"audit.json groups_spec {aud.get('groups_spec')!r} ≠ 'all'")
    need(aud.get('failed_checks') == [], f"audit.json failed_checks boş değil: {aud.get('failed_checks')!r}")
    need(aud.get('system') == system, f"audit.json sistemi ({aud.get('system')!r}) ≠ {system}")
    need(aud.get('run_dir') == os.path.basename(gdir.rstrip('/\\')), f"audit.json run_dir ({aud.get('run_dir')!r}) başka bir klasörü denetlemiş")
    need(isinstance(aud.get('code_sha256'), str) and HEX64.match(aud['code_sha256']), 'audit.json code_sha256 yok/biçimsiz')
    need(aud['code_sha256'] == code['auditor'], f'audit.json code_sha256 diskteki {Z1D_AUDITOR_REL} SHA değeriyle uyuşmuyor (denetim koşusundan sonra denetçi değişmiş)')
    need(aud.get('card_sha256_expected') == Z1D_CARD_DEF_PIN, 'audit.json card_sha256_expected pin değil')
    ch = aud.get('checks'); need(isinstance(ch, dict) and ch, 'audit.json checks yok')
    need(_is_int(aud.get('n_checks')) and aud['n_checks'] == len(ch), 'audit.json n_checks ≠ checks sayısı')
    for k, v in ch.items():
        need(isinstance(v, dict) and v.get('pass_') is True, f'audit.json {k} geçmedi')
        need(not v.get('skipped'), f'audit.json {k} atlanmış (doğrulanmamış)')
    w = aud.get('warnings'); need(isinstance(w, list) and all(isinstance(x, str) for x in w), 'audit.json warnings metin listesi değil')
    # --- report.json
    need(rep.get('system') == system, f"report.json sistemi ({rep.get('system')!r}) ≠ {system}")
    need(rep.get('groups_spec') == 'all', f"report.json groups_spec {rep.get('groups_spec')!r} ≠ 'all'")
    need(rep.get('schema') == Z1D_SCHEMA, f"report.json schema {rep.get('schema')!r} ≠ {Z1D_SCHEMA!r}")
    need(rep.get('card_file') == Z1D_CARD_DEF_REL, f"report.json card_file {rep.get('card_file')!r} ≠ {Z1D_CARD_DEF_REL!r}")
    need(rep.get('card_sha256') == Z1D_CARD_DEF_PIN, 'report.json card_sha256 pin değil')
    need(_is_int(rep.get('n_table_rows')) and rep['n_table_rows'] == Z1D_N_TABLE_ROWS, f"report.json n_table_rows {rep.get('n_table_rows')!r} ≠ {Z1D_N_TABLE_ROWS}")
    _int_map(rep.get('rows'), Z1D_ROWS, 'rows')
    _int_map(rep.get('rows_in_row_set'), Z1D_ROWS_IN_ROW_SET[system], 'rows_in_row_set')
    _int_map(rep.get('rows_dsa_file_ge0'), Z1D_ROWS_DSA_GE0, 'rows_dsa_file_ge0')
    _int_map(rep.get('rows_dsa_file_neg'), Z1D_ROWS_DSA_NEG, 'rows_dsa_file_neg')
    need(_is_int(rep.get('n_dsa_op_ids')) and rep['n_dsa_op_ids'] == Z1D_N_DSA_OP_IDS, f"report.json n_dsa_op_ids {rep.get('n_dsa_op_ids')!r} ≠ {Z1D_N_DSA_OP_IDS}")
    z1d_counts(rep, Z1D_ROWS, Z1D_ROWS_IN_ROW_SET[system], Z1D_ROWS_DSA_GE0, Z1D_N_DSA_OP_IDS)
    pc = rep.get('preconditions'); need(isinstance(pc, dict) and pc.get('passed') is True and pc.get('expected_counts_checked') is True, 'report.json preconditions geçmedi ya da beklenen sayılar denetlenmemiş (kısmi koşu)')
    gid = rep.get('group_ids'); need(isinstance(gid, list) and all(_is_int(x) for x in gid) and gid == sorted(set(gid)) and len(gid) == Z1D_N_GROUPS, f'report.json group_ids {Z1D_N_GROUPS} grup (sıralı, tekil) değil')
    # --- audit.json ile report.json tutarlılığı
    need(_is_int(aud.get('n_rows')) and aud['n_rows'] == rep['n_table_rows'], 'audit.json n_rows report.json n_table_rows ile uyuşmuyor')
    ar_rows = aud.get('rows'); need(isinstance(ar_rows, dict) and all(_is_int(v) for v in ar_rows.values()), 'audit.json rows yok/biçimsiz')
    need(sum(v for k_, v in ar_rows.items() if k_.endswith('/sa')) == rep['rows']['S-a'] and sum(v for k_, v in ar_rows.items() if k_.endswith('/sb')) == rep['rows']['S-b'], 'audit.json satır sayıları report.json rows ile uyuşmuyor')
    # audit.json totals / counts / n_groups / n_files_expected = report.json (gerçek denetçi biçimi)
    tt = aud.get('totals'); need(isinstance(tt, dict), 'audit.json totals yok/biçimsiz')
    for k_, rk in (('rows', 'rows'), ('in_row_set', 'rows_in_row_set'), ('dsa_rows', 'rows_dsa_file_ge0'), ('no_dsa_rows', 'rows_dsa_file_neg')):
        need(isinstance(tt.get(k_), dict) and set(tt[k_]) == {'sa', 'sb'} and all(_is_int(v) for v in tt[k_].values()), f'audit.json totals.{k_} geçersiz/yok')
        need(tt[k_] == {'sa': rep[rk]['S-a'], 'sb': rep[rk]['S-b']}, f'audit.json totals.{k_} {tt[k_]!r} report.json {rk} ile uyuşmuyor')
    need(_is_int(tt.get('dsa_op_ids')) and tt['dsa_op_ids'] == rep['n_dsa_op_ids'], f"audit.json totals.dsa_op_ids {tt.get('dsa_op_ids')!r} ≠ report.json n_dsa_op_ids")
    ac = aud.get('counts'); need(isinstance(ac, list) and ac, 'audit.json counts yok/biçimsiz')
    atot = {'sa': [0, 0, 0, 0], 'sb': [0, 0, 0, 0]}
    for r in ac:
        need(isinstance(r, dict) and r.get('stage') in atot and all(_is_int(r.get(x)) for x in ('rows', 'in_row_set', 'dsa_rows', 'dsa_ops')), f'audit.json counts satırı biçimsiz: {r!r}')
        for i, x in enumerate(('rows', 'in_row_set', 'dsa_rows', 'dsa_ops')): atot[r['stage']][i] += r[x]
    for st, lab in (('sa', 'S-a'), ('sb', 'S-b')):
        want = [rep['rows'][lab], rep['rows_in_row_set'][lab], rep['rows_dsa_file_ge0'][lab], rep['n_dsa_op_ids']]
        need(atot[st] == want, f'audit.json counts aşama toplamları ({lab}) {atot[st]!r} ≠ report.json {want!r}')
    # S-1: report.json counts ile audit.json counts (bölme, aşama) hücre hücre eşit: rows, in_row_set, dsa_rows (= n_dsa_file_ge0), dsa_ops (= n_dsa_distinct_op_id)
    acell = {}
    for r in ac:
        key = (r.get('split'), r['stage']); need(key not in acell, f'audit.json counts yinelenen bölme×aşama: {key!r}')
        acell[key] = [r['rows'], r['in_row_set'], r['dsa_rows'], r['dsa_ops']]
    rcell = {(r[0], r[1]): list(r[2:]) for r in rep['counts']['rows']}
    need(set(acell) == set(rcell), f'audit.json counts (bölme, aşama) kümesi report.json counts ile aynı değil: yalnız audit {sorted(set(acell) - set(rcell), key=str)}, yalnız report {sorted(set(rcell) - set(acell), key=str)}')
    for key in sorted(rcell): need(acell[key] == rcell[key], f'audit.json counts hücresi {key!r} {acell[key]!r} ≠ report.json counts {rcell[key]!r} (rows, in_row_set, dsa_rows, dsa_ops)')
    need(_is_int(aud.get('n_groups')) and aud['n_groups'] == Z1D_N_GROUPS, f"audit.json n_groups {aud.get('n_groups')!r} ≠ {Z1D_N_GROUPS}")
    need(_is_int(aud.get('n_files_expected')) and aud['n_files_expected'] == rep.get('n_files'), 'audit.json n_files_expected ≠ report.json n_files')
    # --- manifest.json (P-3 dahil)
    need(man.get('system') == system, f"manifest.json sistemi ({man.get('system')!r}) ≠ {system}")
    need(man.get('schema') == Z1D_SCHEMA, f"manifest.json schema {man.get('schema')!r} ≠ {Z1D_SCHEMA!r}")
    need(man.get('groups_spec') == 'all', f"manifest.json groups_spec {man.get('groups_spec')!r} ≠ 'all'")
    need(man.get('code_file') == Z1D_PRODUCER_REL, f"manifest.json code_file {man.get('code_file')!r} ≠ {Z1D_PRODUCER_REL!r}")
    need(isinstance(man.get('code_sha256'), str) and HEX64.match(man['code_sha256']), 'manifest.json code_sha256 yok/biçimsiz')
    need(man['code_sha256'] == code['producer'], f'manifest.json code_sha256 diskteki {Z1D_PRODUCER_REL} SHA değeriyle uyuşmuyor (koşudan sonra üretici değişmiş)')
    need(man.get('card_file') == Z1D_CARD_DEF_REL, f"manifest.json card_file {man.get('card_file')!r} ≠ {Z1D_CARD_DEF_REL!r}")
    need(man.get('card_sha256') == Z1D_CARD_DEF_PIN, 'manifest.json card_sha256 pin değil')
    need(man.get('python') == Z1D_PYTHON, f"manifest.json python {man.get('python')!r} ≠ {Z1D_PYTHON!r}")
    need(man.get('numpy') == Z1D_NUMPY, f"manifest.json numpy {man.get('numpy')!r} ≠ {Z1D_NUMPY!r}")
    need(man.get('group_ids') == gid, 'manifest.json group_ids report.json ile uyuşmuyor')
    need(_is_int(man.get('n_table_rows')) and man['n_table_rows'] == Z1D_N_TABLE_ROWS, 'manifest.json n_table_rows beklenen toplam değil')
    mf = man.get('files')
    need(isinstance(mf, dict) and set(mf) == Z1D_MANIFEST_FILES, f"manifest.json files anahtarları {sorted(mf) if isinstance(mf, dict) else mf!r} ≠ {sorted(Z1D_MANIFEST_FILES)}")
    for fn, sh in mf.items(): need(files_disk.get(fn) == sh, f'manifest.json files SHA diskteki ile uyuşmuyor: {fn}')
    with open(os.path.join(gdir, 'access_log.jsonl'), encoding='utf-8') as f: nl = sum(1 for l in f if l.strip())
    need(_is_int(man.get('access_log_entries')) and man['access_log_entries'] == nl, f"manifest.json access_log_entries ({man.get('access_log_entries')!r}) ≠ access_log.jsonl satır sayısı ({nl})")
    ml = man.get('locks'); need(isinstance(ml, dict) and sorted(ml) == sorted(locks), f"manifest.json locks anahtarları {sorted(ml) if isinstance(ml, dict) else ml!r} ≠ lock_files {sorted(locks)}")
    for rel in locks: need(ml[rel] == locks[rel], f'lock_files SHA manifest ile diskte uyuşmuyor: {rel}')
    # --- files.json: her girdinin SHA'sı diskle aynı
    need(fj.get('schema') == Z1D_FILES_SCHEMA, f"files.json schema {fj.get('schema')!r} ≠ {Z1D_FILES_SCHEMA!r}")
    need(fj.get('system') == system, f"files.json sistemi ({fj.get('system')!r}) ≠ {system}")
    ents = fj.get('files'); need(isinstance(ents, list) and ents, 'files.json files yok/boş')
    need(_is_int(rep.get('n_files')) and rep['n_files'] == len(ents), f"report.json n_files ({rep.get('n_files')!r}) ≠ files.json girdi sayısı ({len(ents)})")
    seen = set()
    for i, e in enumerate(ents):
        need(isinstance(e, dict) and _is_int(e.get('index')) and e['index'] == i and e.get('kind') in Z1D_KINDS and isinstance(e.get('path'), str) and isinstance(e.get('sha256'), str) and HEX64.match(e['sha256']),
             f'files.json girdi {i} biçimsiz (index/kind/path/sha256)')
        need(e['path'] not in seen, f"files.json yinelenen yol: {e['path']}"); seen.add(e['path'])
        p = resolve_rel(root, e['path'], 'files.json'); need(os.path.isfile(p), f"files.json dosyası diskte yok: {e['path']}")
        need(sha_file(p) == e['sha256'], f"files.json SHA diskteki ile uyuşmuyor: {e['path']}")
    kc = {}
    for e in ents: kc[e['kind']] = kc.get(e['kind'], 0) + 1
    need(kc == Z1D_KIND_COUNTS, f'files.json tür sayıları {dict(sorted(kc.items()))!r} ≠ beklenen tam koşu {Z1D_KIND_COUNTS!r}')
    inp = man.get('input_files'); need(isinstance(inp, dict) and set(inp) == set(Z1D_KIND_COUNTS), 'manifest.json input_files yok/biçimsiz (9 tür)')
    byk = {k_: {} for k_ in Z1D_KIND_COUNTS}
    for e in ents: byk[e['kind']][e['path']] = e['sha256']
    need(byk == inp, 'files.json girdileri manifest.json input_files ile aynı değil')
    # --- kod sınaması raporu
    ct_rel = f"runs/join_codetest_{code['producer'][:8]}/report.json"
    need(os.path.isfile(R(ct_rel)), f'kod sınaması raporu yok: {ct_rel}')
    ct = _read_json_strict(R(ct_rel), ct_rel); need(isinstance(ct, dict), 'kod sınaması raporu nesne değil')
    need(ct.get('all_pass') is True, 'kod sınaması raporu all_pass true değil')
    cc = ct.get('code'); need(isinstance(cc, dict) and cc.get('file') == Z1D_PRODUCER_REL and cc.get('sha256') == code['producer'], 'kod sınaması raporu code.sha256 diskteki üretici SHA değeriyle uyuşmuyor')
    need(ct.get('test_code_sha256') == code['codetest'], f'kod sınaması raporu test_code_sha256 diskteki {Z1D_CODETEST_REL} SHA değeriyle uyuşmuyor')
    need(ct.get('card_sha256') == Z1D_CARD_DEF_PIN, 'kod sınaması raporu card_sha256 pin değil')
    check_audit_read(gdir, root, files_disk, Z1D_AUDIT_READ_FILES)
    # --- --card = koşu eki
    need(same_path(card_p, R(Z1D_ANNEX_REL)), f'Z1d için --card yalnız {Z1D_ANNEX_REL} olabilir')
    return dict(S=S, files_disk=files_disk, code=code, rep=rep, aud=aud, locks=locks, ct_rel=ct_rel, ct_sha=sha_file(R(ct_rel)), card_def_sha=card_def_sha)

def z1d_build(system, gdir, root, pre, gate, decisions, open_items, card_p, plan_p):
    S = pre['S']; code = pre['code']; R = lambda rel: os.path.join(root, *rel.split('/'))
    for k, rel in (('producer', Z1D_PRODUCER_REL), ('auditor', Z1D_AUDITOR_REL), ('codetest', Z1D_CODETEST_REL), ('selftest', Z1D_SELFTEST_REL)):
        need(sha_file(R(rel)) == code[k], f'{rel} SHA denetim sırasında değişti')
    aud = pre['aud']; rep = pre['rep']
    return dict(locked_at=time.strftime('%Y-%m-%d %H:%M:%S'), scope=Z1D_SCOPE,
                package='Z1d', system=system, source_v8=S['v8'], dir=rel_to_root(gdir, root), files=pre['files_disk'], n_files=len(pre['files_disk']),
                producer_code_file=Z1D_PRODUCER_REL, producer_code_sha256=code['producer'], auditor_code_file=Z1D_AUDITOR_REL, auditor_code_sha256=code['auditor'],
                codetest_file=Z1D_CODETEST_REL, codetest_sha256=code['codetest'], codetest_report_file=pre['ct_rel'], codetest_report_sha256=pre['ct_sha'],
                selftest_file=Z1D_SELFTEST_REL, selftest_sha256=code['selftest'],
                audit_verdict='PASS', audit_n_checks=aud['n_checks'], audit_failed=[], audit_warnings=list(aud['warnings']),
                n_table_rows=rep['n_table_rows'], rows=rep['rows'], rows_in_row_set=rep['rows_in_row_set'], rows_dsa_file_ge0=rep['rows_dsa_file_ge0'], n_dsa_op_ids=rep['n_dsa_op_ids'], counts=rep['counts'],
                lock_files=pre['locks'], n_lock_files=len(pre['locks']), files_json_sha256=pre['files_disk']['files.json'],
                plan_file=PLAN_REL, plan_sha256=sha_file(plan_p), card_file=rel_to_root(card_p, root), card_sha256=sha_file(card_p),
                card_def_file=Z1D_CARD_DEF_REL, card_def_sha256=pre['card_def_sha'],
                gate=gate, decisions=decisions, open_items=list(open_items), writer=WRITER_REL, writer_sha256=sha_file(os.path.abspath(__file__)))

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
    'Z1b': dict(     # kendi ön denetim/kilit kurma yolu var (z1b_check / z1b_build); generic check_preconditions/build_lock kullanılmaz
        lock_name={'ieee14': 'analiz_kumesi_kilidi_ieee14_ek_Z1b.json', 'ieee39': 'analiz_kumesi_kilidi_ieee39_ek_Z1b_{v8}.json'},
        lock_glob=lambda system: re.compile(r'^analiz_kumesi_kilidi_%s_ek_Z1b(_[0-9a-f]{8})?\.json$' % system),
        needs_v8={'ieee14': False, 'ieee39': True}, card_role='koşu eki', card_rel='on_kayit/Z1B_KOSU_EKI.md'),
    'Z1d': dict(     # Z1b gibi kendi ön denetim/kilit kurma yolu var (z1d_check / z1d_build)
        lock_name={'ieee14': 'analiz_kumesi_kilidi_ieee14_ek_Z1d.json', 'ieee39': 'analiz_kumesi_kilidi_ieee39_ek_Z1d_{v8}.json'},
        lock_glob=lambda system: re.compile(r'^analiz_kumesi_kilidi_%s_ek_Z1d(_[0-9a-f]{8})?\.json$' % system),
        needs_v8={'ieee14': False, 'ieee39': True}, card_role='koşu eki', card_rel='on_kayit/Z1D_KOSU_EKI.md'),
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
    if a.package == 'Z1b': pre = z1b_check(a.system, gdir, root, card_p); pre['v8'] = pre['S']['v8']
    elif a.package == 'Z1d': pre = z1d_check(a.system, gdir, root, card_p); pre['v8'] = pre['S']['v8']
    else: pre = check_preconditions(a.package, a.system, gdir, root)
    out = os.path.join(ldir, P['lock_name'][a.system].format(v8=pre['v8']))
    need(not os.path.exists(out), f'çıktı kilit dosyası zaten var, üzerine yazılmaz: {out}')
    if os.path.isdir(ldir):
        pat = P['lock_glob'](a.system); other = [f for f in os.listdir(ldir) if pat.match(f)]
        need(not other, f'aynı paket ve sistem için kilit zaten var, ikinci kilit yazılmaz: {other}')
    if a.package == 'Z1b': L = z1b_build(a.system, gdir, root, pre, a.gate, a.decisions, a.open_item, card_p, plan_p)
    elif a.package == 'Z1d': L = z1d_build(a.system, gdir, root, pre, a.gate, a.decisions, a.open_item, card_p, plan_p)
    else: L = build_lock(a.package, a.system, gdir, root, pre, a.gate, a.decisions, a.open_item, card_p, plan_p)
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
