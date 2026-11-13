# Z1-b dondurulmuş özet yazıcısı (on_kayit/Z1B_TANIM_KARTI.md §5 "Dondurulmuş özet", §7 adım 9): denetlenmiş bir Z1-b koşu klasöründen `on_kayit/DEGERLENDIRME_KATMANLARI_*.json` özetini yazar. Yalnız standart kütüphane.
#   python write_strata_summary.py --system {ieee14,ieee39} --dir runs/<sistem>_strata_v1 --annex on_kayit/Z1B_KOSU_EKI.md [--dry] [--root DIR]
# Çıktı (asla üzerine yazmaz):
#   IEEE14: <root>/on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json
#   IEEE39: <root>/on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json
# Sıra: ÖNCE bütün denetimler (biri tutmazsa hiçbir şey yazılmaz, çıkış 1), SONRA özet yazılır (x kipi: UTF-8, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n'; geçici dosya + os.link/rename, hedef varsa reddedilir).
# Denetimler: klasörde TAM 6 dosya (alt klasör yok); audit.json pass_ true, delivery_verdict true, groups_spec 'all', failed_checks [], hiçbir denetim atlanmamış/başarısız, code_sha256 = diskteki generator/audit_strata.py SHA'sı;
#   tanım kartı diskte ve SHA'sı pine eşit; report.json ve manifest.json kart SHA'sı pin; report.json rows_total = kart §6 sayıları; manifest.files diskle aynı; --annex yalnız on_kayit/Z1B_KOSU_EKI.md.
#   audit_access_log.jsonl: role == 'audit-read' girdileri TAM {strata_ids.npz, report.json, manifest.json, access_log.jsonl} dosyalarını kapsar ve SHA'ları diskle aynıdır (denetimden sonra değişen bayt reddedilir).
# Özet yalnız report.json'daki sayımları, kesim noktalarını ve dosya SHA'larını taşır; test/kalibrasyon için sayım dışında değer yoktur. --dry: yalnız içeriği stdout'a basar.
import os, re, sys, json, hashlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
HEX64 = re.compile(r'^[0-9a-f]{64}$')

CARD_DEF_REL = 'on_kayit/Z1B_TANIM_KARTI.md'
CARD_DEF_PIN = '5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848'
ANNEX_REL = 'on_kayit/Z1B_KOSU_EKI.md'
WRITER_REL = 'generator/write_strata_summary.py'
AUDITOR_REL = 'generator/audit_strata.py'
SCHEMA = 'z1b_summary_v1'
N_GROUPS = 120
FOLDER_FILES = {'strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl'}
EXPECTED_ROWS = {'ieee14': {'S-a': 14400, 'S-b': 115262}, 'ieee39': {'S-a': 14400, 'S-b': 116800}}   # kart §6
SYSTEMS = {
    'ieee14': dict(run_dir='runs/ieee14_strata_v1', summary='on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json', source_v8=None),
    'ieee39': dict(run_dir='runs/ieee39_strata_v1', summary='on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json', source_v8='88d748d4'),
}
STRATA = {'K1': 'group_band', 'K2': 'topology_id: base/n1', 'K3': 'attack_family', 'K4': 'target_magnitude tersilleri (kart §3)',
          'K5': 'dos_rate (D1), len(rtu_lost) (D2)', 'K6': 'points.json event_type'}
VAL_NOTE = 'Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır (kart §1).'
REQUIRED_CHECKS = ('card', 'constants', 'points_binding', 'source_files_sha', 'graph_files_sha', 'labels_loc_sha', 'cuts_defined', 'pre_source_fields', 'pre_split_group', 'pre_record_id',
                   'pre_family', 'pre_target_magnitude', 'pre_dos_rate', 'pre_rtu_lost', 'pre_topology_id', 'pre_points', 'pre_event', 'pre_row_totals', 'order_vs_graph', 'order_vs_labels_loc',
                   'producer_files', 'layout_keys', 'layout_dtypes_shapes', 'row_set', 'row_order', 'col_record_id', 'col_stage', 'col_split', 'col_group_id', 'col_band', 'col_topo',
                   'col_topology_id', 'col_family', 'col_mag_bin', 'col_dos_p', 'col_rtu_k', 'col_event', 'col_bus_label_defined', 'report_present', 'report_card_sha', 'report_cuts',
                   'report_numpy', 'report_source_shas', 'report_counts_5b', 'report_counts_l3', 'report_hygiene', 'manifest', 'producer_access_log', 'locks', 'own_access')

class Refuse(Exception): pass

def need(cond, msg):
    if not cond: raise Refuse(msg)

def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def jload(p):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except (ValueError, OSError) as e:
        raise Refuse(f'{os.path.basename(p)} okunamadı/JSON olarak çözümlenemedi: {e}')

def same_path(a, b): return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))

def is_int(x): return isinstance(x, int) and not isinstance(x, bool)

AUDIT_READ_FILES = {'strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl'}

def check_audit_read(gdir, root, files):
    """Kart B-1/R-1 (şartname §6): audit_access_log.jsonl içinde role == 'audit-read' olan ve koşu klasörüne çözülen girdiler TAM olarak AUDIT_READ_FILES'i kapsar;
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
    miss = sorted(AUDIT_READ_FILES - set(got)); extra = sorted(set(got) - AUDIT_READ_FILES)
    need(not miss, f'audit_access_log.jsonl audit-read kaydı yok (denetlenmemiş): {miss}')
    need(not extra, f'audit_access_log.jsonl beklenmeyen audit-read kaydı: {extra}')
    for fn in sorted(AUDIT_READ_FILES): need(got[fn] == {files[fn]}, f'audit-read SHA diskteki ile uyuşmuyor ya da çelişkili (denetimden sonra değişmiş): {fn}')

def check_all(system, gdir, root, annex_p):
    """Bütün denetimler; yazma yok. Özet nesnesini döndürür."""
    S = SYSTEMS[system]
    need(same_path(gdir, os.path.join(root, *S['run_dir'].split('/'))), f"--dir yalnız {S['run_dir']} olabilir: {gdir}")
    need(os.path.isdir(gdir), f'klasör yok: {gdir}')
    entries = sorted(os.listdir(gdir))
    subs = [e for e in entries if os.path.isdir(os.path.join(gdir, e))]
    need(not subs, f'klasörde alt klasör var: {subs}')
    missing = sorted(FOLDER_FILES - set(entries)); extra = sorted(set(entries) - FOLDER_FILES)
    need(not missing, f'klasörde zorunlu dosya(lar) yok: {missing}'); need(not extra, f'klasörde beklenmeyen dosya(lar) var: {extra}')
    files = {e: sha_file(os.path.join(gdir, e)) for e in entries}
    rep = jload(os.path.join(gdir, 'report.json')); man = jload(os.path.join(gdir, 'manifest.json')); aud = jload(os.path.join(gdir, 'audit.json'))
    need(isinstance(rep, dict) and isinstance(man, dict) and isinstance(aud, dict), 'report.json/manifest.json/audit.json nesne değil')
    # kartlar
    cdp = os.path.join(root, *CARD_DEF_REL.split('/')); need(os.path.isfile(cdp), f'tanım kartı diskte yok: {CARD_DEF_REL}')
    card_def_sha = sha_file(cdp); need(card_def_sha == CARD_DEF_PIN, f'diskteki tanım kartı SHA değeri pinle uyuşmuyor: {CARD_DEF_REL}')
    need(os.path.isfile(annex_p), f'koşu eki diskte yok: {ANNEX_REL}')
    # denetçi
    au_p = os.path.join(root, *AUDITOR_REL.split('/')); need(os.path.isfile(au_p), f'{AUDITOR_REL} yok')
    # audit.json
    need(aud.get('pass_') is True, 'audit.json pass_ true değil')
    need(aud.get('delivery_verdict') is True, 'audit.json delivery_verdict true değil (kısmi/--groups koşusu teslim edilemez)')
    need(aud.get('groups_spec') == 'all', f"audit.json groups_spec {aud.get('groups_spec')!r} ≠ 'all'")
    need(aud.get('failed_checks') == [], f"audit.json failed_checks boş değil: {aud.get('failed_checks')!r}")
    need(aud.get('system') == system, f"audit.json sistemi ({aud.get('system')!r}) ≠ {system}")
    need(aud.get('run_dir') == os.path.basename(gdir.rstrip('/\\')), f"audit.json run_dir ({aud.get('run_dir')!r}) başka bir klasörü denetlemiş")
    need(aud.get('code_sha256') == sha_file(au_p), f'audit.json code_sha256 diskteki {AUDITOR_REL} SHA değeriyle uyuşmuyor (denetimden sonra denetçi değişmiş)')
    need(aud.get('card_sha256_expected') == CARD_DEF_PIN, 'audit.json card_sha256_expected pin değil')
    ch = aud.get('checks'); need(isinstance(ch, dict) and ch, 'audit.json checks yok')
    need(aud.get('n_checks') == len(ch) and is_int(aud.get('n_checks')), 'audit.json n_checks ≠ checks sayısı')
    miss = [k for k in REQUIRED_CHECKS if k not in ch]; need(not miss, f'audit.json zorunlu denetim(ler) yok: {miss}')
    for k, v in ch.items():
        need(isinstance(v, dict) and v.get('pass_') is True, f'audit.json {k} geçmedi')
        need(not v.get('skipped'), f'audit.json {k} atlanmış (doğrulanmamış)')
    need(isinstance(aud.get('warnings'), list) and all(isinstance(w, str) for w in aud['warnings']), 'audit.json warnings metin listesi değil')
    # report.json
    need(rep.get('system') == system, f"report.json sistemi ({rep.get('system')!r}) ≠ {system}")
    need(rep.get('groups_spec') == 'all', f"report.json groups_spec {rep.get('groups_spec')!r} ≠ 'all'")
    need(rep.get('card_sha256') == CARD_DEF_PIN, 'report.json card_sha256 pin değil')
    need(rep.get('rows_total') == EXPECTED_ROWS[system], f"report.json rows_total {rep.get('rows_total')!r} ≠ {EXPECTED_ROWS[system]!r} (kart §6)")
    for k in ('k4', 'counts', 'counts_l3'): need(isinstance(rep.get(k), dict), f'report.json {k} yok/nesne değil')
    gid = rep.get('group_ids'); need(isinstance(gid, list) and all(is_int(x) for x in gid) and gid == sorted(set(gid)) and len(gid) == N_GROUPS, f'report.json group_ids {N_GROUPS} grup (sıralı, tekil) değil')
    # manifest.json
    need(man.get('system') == system, f"manifest.json sistemi ({man.get('system')!r}) ≠ {system}")
    need(man.get('groups_spec') == 'all', f"manifest.json groups_spec {man.get('groups_spec')!r} ≠ 'all'")
    need(man.get('card_sha256') == CARD_DEF_PIN, 'manifest.json card_sha256 pin değil')
    mf = man.get('files'); want = {'strata_ids.npz', 'report.json', 'access_log.jsonl'}
    need(isinstance(mf, dict) and set(mf) == want, f"manifest.json files anahtarları {sorted(mf) if isinstance(mf, dict) else mf!r} ≠ {sorted(want)}")
    for fn, sh in mf.items(): need(files.get(fn) == sh, f'manifest.json files SHA diskteki ile uyuşmuyor: {fn}')
    check_audit_read(gdir, root, files)
    return dict(schema=SCHEMA, system=system, source_v8=S['source_v8'], card_def_file=CARD_DEF_REL, card_def_sha256=card_def_sha, annex_file=ANNEX_REL, annex_sha256=sha_file(annex_p),
                strata=dict(STRATA), k4=rep['k4'], counts=rep['counts'], counts_l3=rep['counts_l3'], rows_total=rep['rows_total'], run_dir=S['run_dir'], run_files=files,
                audit_n_checks=aud['n_checks'], audit_verdict='PASS', val_note=VAL_NOTE, writer_file=WRITER_REL, writer_sha256=sha_file(os.path.abspath(__file__)))

def atomic_write_new(path, data):
    need(not os.path.exists(path), f'özet dosyası zaten var, üzerine yazılmaz: {path}')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f'.tmp{os.getpid()}'
    with open(tmp, 'xb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
    try:
        try: os.link(tmp, path)                                   # hedef varsa FileExistsError
        except FileExistsError: raise Refuse(f'özet dosyası zaten var, üzerine yazılmaz: {path}')
        except OSError:                                           # hard link desteklenmiyor: rename (Windows'ta hedef varsa hata verir)
            need(not os.path.exists(path), f'özet dosyası zaten var, üzerine yazılmaz: {path}')
            try: os.rename(tmp, path); tmp = None
            except FileExistsError: raise Refuse(f'özet dosyası zaten var, üzerine yazılmaz: {path}')
    finally:
        if tmp and os.path.exists(tmp): os.remove(tmp)

def run(argv=None):
    ap = argparse.ArgumentParser(description='Z1-b dondurulmuş özet yazıcısı')
    ap.add_argument('--system', required=True, choices=sorted(SYSTEMS)); ap.add_argument('--dir', required=True, help='denetlenmiş koşu klasörü (runs/<sistem>_strata_v1)')
    ap.add_argument('--annex', required=True, help=f'koşu eki (yalnız {ANNEX_REL})'); ap.add_argument('--dry', action='store_true')
    ap.add_argument('--root', default=PROJ, help='depo kökü (kart, denetçi, koşu eki ve çıktı yolları)')
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root); gdir = os.path.abspath(a.dir); annex_p = os.path.abspath(a.annex)
    need(same_path(annex_p, os.path.join(root, *ANNEX_REL.split('/'))), f'--annex yalnız {ANNEX_REL} olabilir: {a.annex}')
    out = os.path.join(root, *SYSTEMS[a.system]['summary'].split('/'))
    need(not os.path.exists(out), f'özet dosyası zaten var, üzerine yazılmaz: {out}')
    obj = check_all(a.system, gdir, root, annex_p)                # önce bütün denetimler
    text = json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    if a.dry:
        print(text); print('DRY: yazılmadı:', out); return 0
    data = text.encode('utf-8')
    atomic_write_new(out, data)
    with open(out, 'rb') as f: need(f.read() == data, 'yazılan dosya yeniden okunduğunda içerik farklı')
    print(f'yazıldı: {out}\nsha256: {sha_file(out)}')
    return 0

if __name__ == '__main__':
    try: sys.exit(run())
    except Refuse as e:
        print(f'REDDEDİLDİ: {e}', file=sys.stderr); sys.exit(1)
