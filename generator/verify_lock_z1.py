"""Z1a eki kilidi (_ek_Z1a) bagimsiz dogrulayicisi (sizinti denetimi: leakage_audit.py ihracati + audit_leakage.py denetimi).
Yalniz standart kutuphane. leakage_audit.py / audit_leakage.py / write_lock_z1.py'yi ICE AKTARMAZ ve OKUMAZ (yalniz disktaki SHA'larini hesaplar).
verify_locks.py / verify_locks39.py / verify_lock_graph.py DEGISTIRILMEZ; bu dosya onlarin Z1a eslenigidir.

Kullanim:  python verify_lock_z1.py [--root DIR] [--runs-root DIR] [--package {Z1a,Z1c,Z1b,all}] [--require TOKENLAR]
           python verify_lock_z1.py --selftest [--workdir DIR]       (sentetik kilit + sizinti klasoru + bozulmalar)
  --root        depo koku (varsayilan: bu dosyanin ust klasoru)
  --runs-root   runs/ klasorunun yeri (varsayilan: <root>/runs); kilitteki 'runs/...' yollari buraya eslenir
  --require     bu sistemler icin _ek_Z1a kilidi ZORUNLU (yoksa hata). Zorunlu olmayan sistemin kilidi yoksa "henuz yazilmadi" denir, hata sayilmaz;
                VAR olan kilit her zaman tam dogrulanir.
Aranan dosyalar: on_kayit/analiz_kumesi_kilidi_<sistem>_ek_Z1a*.json  (ieee14: ..._ek_Z1a.json; ieee39: ..._ek_Z1a_<8hex>.json)

Her kilit icin (hata mesajlari [K#] oneki tasir):
  K0 yapi        KEYS tablosundaki her anahtar var ve tipi dogru (package == 'Z1a', locked_at 'YYYY-MM-DD HH:MM:SS', exporter/auditor kod dosyalari sabit yollar,
                 exporter_code_current_sha_matches true); SHA'lar 64 hane hex; gate VE decisions bos degil; open_items liste (bos olabilir).
  K1 klasor      dir = runs/<sistem>_leakage_v1; klasorde TAM olarak 5 dosya (report.json, manifest.json, access_log.jsonl, audit.json, audit_access_log.jsonl);
                 kilitteki her dosya SHA'si diskle ayni; fazladan/eksik dosya ve alt klasor yok; n_files == len(files) == 5.
  K2 denetim     audit.json: verdict == "PASS"; failed ve unverified bos; her kontrol durumu PASS; code_sha256 == kilitteki auditor SHA;
                 check 2 (id 2) recomputed.decision_rule.applied == true ve alpha == 0.01 ve split_pass tum true; audit.system == sistem.
                 Kilitteki ozet alanlari (audit_verdict/failed/unverified/n_checks, check2_rule_applied/alpha/split_pass, groups_spec == 'all') hem kendi basina
                 gecerli hem audit.json ile BIREBIR tutarli olmali.
  K3 ihracat     report.json: all_pass == true; system == sistem; subset_run true DEGIL; groups_spec == kilitteki groups_spec;
                 manifest.json code.sha256 == kilitteki exporter SHA.
  K4 manifest    manifest.files (report.json ve access_log.jsonl'i kapsar) diskle ayni; access_log_sha256 (varsa) = files['access_log.jsonl'];
                 manifest.source_files ve manifest.lock_files SHA'lari diskle ayni (bos olamaz); manifest.system == sistem; manifest.groups_spec == kilitteki.
  K5 kayitli SHA kilitteki source_files, lock_files, plan_file ve card_file SHA'lari diskle ayni; card on_kayit/ altinda; n_source_files/n_lock_files sayilari dogru.
  K6 kimlik      kilitteki system == dosya adindaki sistem; IEEE39'da source_v8 8 hane hex ve == dosya adi son eki ve == source_files'taki runs/ieee39_static_a_<v8>/ yolu;
                 IEEE14'te source_v8 null.
  K7 kod kaymasi (UYARI, hata degil): diskteki exporter/auditor/writer kodu kilitteki SHA'dan farkliysa uyari;
                 kilit kosuya baglidir (K2/K3 kosunun kendi kod SHA'larini zaten bagliyor).
Cikis 0 = tum denetimler gecti (uyarilar olabilir); 1 = en az bir hata.

PAKETLER VE CLI TASARIMI
  --package {Z1a,Z1c,Z1b,all}   dogrulanacak paket (varsayilan all: secilen paketlerin VAR olan her kilidi tam dogrulanir; kilit yoksa yalniz "henuz yazilmadi").
  --require TOKENLAR        virgullu; her belirtec bir (paket, sistem) hedefi: bu kilit YOKSA hata.
                              ieee14 | ieee39        -> Z1a hedefi (GERIYE UYUMLU: eski `--require ieee14,ieee39` cagrilari ayni anlama gelir, Z1c'yi zorunlu kilmaz)
                              Z1a:ieee14 | Z1c:ieee39 | Z1b:ieee14 -> o paketin o sistemi
                              Z1a | Z1c | Z1b         -> o paketin iki sistemi
                            --package ile secilmeyen bir paketi istemek hatadir (cikis != 0). Ornek: --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39
  Z1a = sizinti denetimi klasoru runs/<sistem>_leakage_v1 (5 dosya). Z1c = yerellestirme etiketi klasoru runs/<sistem>_localization_v1 (2*120 etiket npz + 6 sabit dosya = 246).

Z1c kilidi (K0-K7; kodlar Z1a ile ayni anlamda, Z1a kurallari DEGISMEDI; anahtarlar CKEYS tablosunda):
  K0 yapi        CKEYS anahtarlari ve tipleri; package == 'Z1c'; kod dosyalari sabit yollar; card_def_file == on_kayit/Z1C_TANIM_KARTI.md; decisions/gate bos degil.
  K1 klasor      dir = runs/<sistem>_localization_v1; kilitteki files == diskteki TUM dosyalar (fazla/eksik/alt klasor yok), SHA'lar tutar; 120 S-a + 120 S-b etiket
                 dosyasi (labels_loc_s<a|b>_g<N>.npz), ayni grup kumesi, 6 sabit dosya; n_files == 246.
  K2 denetim     audit.json: pass_ true, synthetic false, groups_spec 'all', failed_checks ve warnings bos, her kontrol pass_ true, code_sha256 == kilit auditor SHA,
                 loc_dir == <sistem>_localization_v1, system, n_checks == len(checks); kilitteki audit_verdict/failed/unverified/n_checks/rows_total audit.json ile ve
                 kart §2 toplamlariyla birebir tutarli.
  K3 ihracat     report.json: system, groups_spec 'all', epsilon == 1e-6, card_sha256 == tanim karti pini, rows_total == kilit audit_rows_total;
                 manifest code_sha256 / code_file == kilit exporter SHA / yolu.
  K4 manifest    groups_spec 'all', epsilon, card_sha256 (pin), card_file; files (manifest/audit haric tum dosyalar) diskle ayni; source_files, graph_record_files,
                 locks diskle ayni; KILIDIN kopyalari (source_files, graph_record_files, lock_files, files) manifest haritalarina BIREBIR esit (Z1-L L5 acigi).
  K5 kayitli SHA source/lock/graph kayit dosyalari, plan, card (card_file == on_kayit/Z1C_KOSU_EKI.md TAM; tanim karti ve Z1a karti reddedilir) ve card_def (== pin) SHA'lari diskle ayni; sayilar dogru.
  K6 kimlik      Z1a ile ayni (source_v8 ieee14'te null; ieee39'da dosya adi son eki ve runs/ieee39_static_a_<v8>/ yollariyla ayni).
  K7 kod kaymasi exporter/auditor/writer SHA'si degismisse yalniz UYARI.

Z1b kilidi (Z0-Z7; Z1b_KILIT_SPEC §3/§4; anahtarlar ZKEYS tablosunda; Z1a/Z1c kurallari DEGISMEDI; yazici koduna BAKILMADAN yazildi):
  Z1b = degerlendirme katmanlari klasoru runs/<sistem>_strata_v1 (6 dosya: strata_ids.npz, report.json, manifest.json, access_log.jsonl, audit.json, audit_access_log.jsonl).
  Aranan dosyalar: on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json ; on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json
  Z0 yapi        ZKEYS tam anahtar kumesi (fazla/eksik hata) ve tipler; package 'Z1b'; sabit yollar (kod, plan, tanim karti, ozet, constants, dir); card_file == on_kayit/Z1B_KOSU_EKI.md TAM;
                 card_def_sha256 == pin; files/points_files/lock_files sabit anahtar kumeleri (6 / 2 / 5); gate ve decisions bos olmayan metin; kimlik (system, source_v8 ieee14'te null,
                 ieee39'da 88d748d4 == dosya adi son eki).
  Z1 klasor      kilitteki files == diskteki TUM dosyalar (tam 6; fazla/eksik/alt klasor yok); SHA'lar tutar.
  Z2 denetim     audit.json: pass_ true, delivery_verdict true, groups_spec 'all', failed_checks bos, her kontrol pass_ true, n_checks == len(checks), system, code_sha256 == kilit auditor SHA;
                 kilitteki audit_verdict/n_checks/failed/warnings audit.json ile birebir.
  Z3 uretim      report.json: card_sha256 == pin, system, groups_spec 'all', rows_total == kart §6 toplamlari == kilit, k4 == kilit k4; manifest: code_sha256 == kilit producer SHA (P-3), card_sha256 == pin.
  Z4 manifest    manifest.files diskle ve kilit files ile ayni (strata_ids.npz/report.json/access_log.jsonl zorunlu; manifest kendisi ve beklenmeyen ad yok); manifest.points_files / constants_sha256 /
                 locks == kilit points_files / constants_sha256 / lock_files.
  Z5 kayitli SHA points (ayrica ana kilitteki sha256 ile), constants (ayrica Sb kilidi static_b_files[constants.json] ile), 5 kaynak kilit, plan, card, card_def, codetest, codetest raporu
                 (yol runs/strata_codetest_<ilk8 producer SHA>/report.json, all_pass true, kod SHA == producer), selftest ve ozet yazicisi SHA'lari diskle ayni.
  Z6 ozet        ozet var ve SHA == kilit; anahtar kumesi tam (19); run_files == files; k4/counts/counts_l3/rows_total == report.json; card_def_sha256 == pin; annex_sha256 == kilit card_sha256;
                 audit_verdict 'PASS'; strata/val_note/run_dir/schema/system/source_v8 sabit degerleri.
  Z7 kod kaymasi uretici/denetci/kilit yazicisi/ozet yazicisi diskte degismisse yalniz UYARI.
"""
import argparse, hashlib, json, os, re, shutil, sys, tempfile

HEX64 = re.compile(r'[0-9a-f]{64}')
HEX8 = re.compile(r'[0-9a-f]{8}')
SYSTEMS = ('ieee14', 'ieee39')
FOLDER_FILES = ('report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl')
EXPORTER_CODE = 'generator/leakage_audit.py'
AUDITOR_CODE = 'generator/audit_leakage.py'
ALPHA = 0.01

# ---------------------------------------------------------------------------------------------------------------------------
# KILIT ANAHTAR TABLOSU. Dogrulayicinin kilit sozlugunde ARADIGI tek yer burasi; mantiksal ad -> kilit JSON'undaki anahtar.
# Yazici (write_lock_z1.py) semasi farkliysa YALNIZ SAG TARAFI (tirnakli degerleri) guncelleyin. Sezgisel/otomatik eslestirme yoktur:
# tablodaki anahtar kilitte yoksa K0 hatasi verilir. Beklenen tipler yaninda.
KEYS = {
    'locked_at':     'locked_at',             # str 'YYYY-MM-DD HH:MM:SS'
    'scope':         'scope',                 # str, bos degil
    'package':       'package',               # str == 'Z1a'
    'system':        'system',                # str: 'ieee14' | 'ieee39'
    'source_v8':     'source_v8',             # ieee39: 8 hane hex; ieee14: null
    'folder':        'dir',                   # str: 'runs/<sistem>_leakage_v1' (depo-goreli, '/')
    'files':         'files',                 # dict {dosya adi: SHA-256}; anahtar kumesi tam olarak FOLDER_FILES
    'n_files':       'n_files',               # int == len(files) == 5
    'exporter_code_file': 'exporter_code_file',   # str == 'generator/leakage_audit.py'
    'exporter_code_sha': 'exporter_code_sha256',  # str, SHA-256
    'exporter_match':    'exporter_code_current_sha_matches',  # bool, true
    'auditor_code_file': 'auditor_code_file',     # str == 'generator/audit_leakage.py'
    'auditor_code_sha':  'auditor_code_sha256',   # str, SHA-256
    'a_verdict':     'audit_verdict',         # str == 'PASS' ve audit.json verdict ile ayni
    'a_failed':      'audit_failed',          # liste == [] ve audit.json failed ile ayni
    'a_unverified':  'audit_unverified',      # liste == [] ve audit.json unverified ile ayni
    'a_n_checks':    'audit_n_checks',        # int == len(audit.json checks)
    'c2_applied':    'check2_rule_applied',   # bool, true; audit.json check 2 decision_rule.applied ile ayni
    'c2_alpha':      'check2_alpha',          # sayi == 0.01; decision_rule.alpha ile ayni
    'c2_split_pass': 'check2_split_pass',     # dict {val, cal: true}; decision_rule.split_pass ile ayni
    'groups_spec':   'groups_spec',           # str == 'all'; report.json ve manifest.json groups_spec ile ayni
    'source_files':  'source_files',          # dict {depo-goreli yol: SHA-256}, bos degil
    'n_source_files': 'n_source_files',       # int == len(source_files)
    'lock_files':    'lock_files',            # dict {depo-goreli yol: SHA-256}, bos degil
    'n_lock_files':  'n_lock_files',          # int == len(lock_files)
    'gate':          'gate',                  # str veya liste, bos degil
    'decisions':     'decisions',             # str veya liste, bos degil (yazici zorunlu tutar)
    'open_items':    'open_items',            # liste (bos olabilir)
    'plan':          'plan_file',             # str: plan dosyasi yolu (depo-goreli)
    'plan_sha':      'plan_sha256',           # str, SHA-256
    'card':          'card_file',             # str: kosu karti yolu; on_kayit/ altinda olmali
    'card_sha':      'card_sha256',           # str, SHA-256
    'writer':        'writer',                # str: yazici yolu (depo-goreli)
    'writer_sha':    'writer_sha256',         # str, SHA-256
}
HEX_KEYS = ('exporter_code_sha', 'auditor_code_sha', 'writer_sha', 'plan_sha', 'card_sha')
STR_KEYS = ('locked_at', 'scope', 'package', 'system', 'folder', 'exporter_code_file', 'auditor_code_file', 'a_verdict', 'groups_spec', 'plan', 'card', 'writer')
DICT_KEYS = ('files', 'source_files', 'lock_files', 'c2_split_pass')
INT_KEYS = ('n_files', 'a_n_checks', 'n_source_files', 'n_lock_files')
BOOL_KEYS = ('exporter_match', 'c2_applied')
LIST_KEYS = ('a_failed', 'a_unverified', 'open_items')
# ---------------------------------------------------------------------------------------------------------------------------


def sha_of(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''): h.update(blk)
    return h.hexdigest()


def load_json(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


def verify_z1a(root, runs, require, out=print):
    """Z1a kilitleri. require: sistem adlari. Doner (ok, uyarilar). Tum denetim sonuclarini out() ile yazar."""
    bad, warns = [], []
    d = os.path.join(root, 'on_kayit')

    def P(rel):
        """Depo-goreli yolu diske esler ('runs/...' -> runs koku). Mutlak yol veya '..' icerirse None."""
        if not isinstance(rel, str) or not rel: return None
        r = rel.replace('\\', '/')
        if os.path.isabs(r) or re.match(r'[A-Za-z]:', r) or '..' in r.split('/'): return None
        return os.path.join(runs, r[len('runs/'):]) if r.startswith('runs/') else os.path.join(root, r)

    n_locks = 0
    for system in SYSTEMS:
        pat = r'analiz_kumesi_kilidi_ieee14_ek_Z1a\.json' if system == 'ieee14' else r'analiz_kumesi_kilidi_ieee39_ek_Z1a_[0-9a-f]{8}\.json'
        listing = sorted(os.listdir(d)) if os.path.isdir(d) else []
        found = [f for f in listing if re.fullmatch(pat, f)]
        for f in listing:                      # Z1a adli ama bicimi bozuk dosya sessizce yok sayilmaz
            if f.startswith(f'analiz_kumesi_kilidi_{system}_ek_Z1a') and f not in found: bad.append(f'{system}/{f}: [K6] Z1a kilit dosya adi bicimi gecersiz')
        if not found:
            if system in require: bad.append(f'{system}: _ek_Z1a kilidi yok (--require)')
            else: out(f'{system}: _ek_Z1a kilidi henuz yazilmadi (zorunlu degil)')
            continue
        for fn in found:
            n_locks += 1; tag = f'{system}/{fn}'; b0 = len(bad)

            def F(code, msg): bad.append(f'{tag}: [{code}] {msg}')
            try: J = load_json(os.path.join(d, fn))
            except Exception as ex: F('K0', f'kilit okunamadi {ex!r}'); out(f'FAIL  {tag}'); continue
            if not isinstance(J, dict): F('K0', 'kilit bir sozluk degil'); out(f'FAIL  {tag}'); continue
            g = lambda name: J.get(KEYS[name])
            # ---- K0 yapi
            ok0 = True
            for name, key in KEYS.items():
                if key not in J: F('K0', f'zorunlu anahtar yok: {key} ({name})'); ok0 = False
            for name in HEX_KEYS:
                if KEYS[name] in J and not (isinstance(g(name), str) and HEX64.fullmatch(g(name))): F('K0', f'{KEYS[name]} gecerli SHA-256 degil'); ok0 = False
            for name in STR_KEYS:
                if KEYS[name] in J and not (isinstance(g(name), str) and g(name)): F('K0', f'{KEYS[name]} bos/metin degil'); ok0 = False
            for name in DICT_KEYS:
                if KEYS[name] in J and not (isinstance(g(name), dict) and g(name)): F('K0', f'{KEYS[name]} bos/sozluk degil'); ok0 = False
            for name in ('gate', 'decisions'):
                if KEYS[name] in J and not (isinstance(g(name), (str, list)) and len(g(name)) > 0): F('K0', f'{KEYS[name]} bos'); ok0 = False
            for name in INT_KEYS:
                if KEYS[name] in J and not (isinstance(g(name), int) and not isinstance(g(name), bool) and g(name) >= 0): F('K0', f'{KEYS[name]} tam sayi degil'); ok0 = False
            for name in BOOL_KEYS:
                if KEYS[name] in J and g(name) is not True: F('K0', f'{KEYS[name]} true degil'); ok0 = False
            for name in LIST_KEYS:
                if KEYS[name] in J and not isinstance(g(name), list): F('K0', f'{KEYS[name]} liste degil'); ok0 = False
            if isinstance(g('package'), str) and g('package') != 'Z1a': F('K0', f'package {g("package")!r} != Z1a'); ok0 = False
            if isinstance(g('locked_at'), str) and not re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', g('locked_at')): F('K0', f'locked_at bicimi YYYY-MM-DD HH:MM:SS degil: {g("locked_at")!r}'); ok0 = False
            if isinstance(g('exporter_code_file'), str) and g('exporter_code_file') != EXPORTER_CODE: F('K0', f'exporter_code_file {g("exporter_code_file")!r} != {EXPORTER_CODE}'); ok0 = False
            if isinstance(g('auditor_code_file'), str) and g('auditor_code_file') != AUDITOR_CODE: F('K0', f'auditor_code_file {g("auditor_code_file")!r} != {AUDITOR_CODE}'); ok0 = False
            if not ok0: out(f'FAIL  {tag}'); continue         # tipler guvenilmezken bagimli denetimler calistirilmaz
            # ---- K6 kimlik
            if g('system') != system: F('K6', f'kilitteki system {g("system")!r} != dosya adindaki sistem {system!r}')
            v8 = g('source_v8')
            if system == 'ieee14':
                if v8 is not None: F('K6', f'ieee14 icin source_v8 null olmali: {v8!r}')
            elif not (isinstance(v8, str) and HEX8.fullmatch(v8)): F('K6', f'source_v8 8 haneli hex degil: {v8!r}')
            else:
                m_ = re.fullmatch(r'analiz_kumesi_kilidi_ieee39_ek_Z1a_([0-9a-f]{8})\.json', fn)
                if not m_ or m_.group(1) != v8: F('K6', f'dosya adi son eki != kilitteki source_v8 ({v8})')
                vs = {m.group(1) for pth in g('source_files') for m in [re.match(r'runs/ieee39_static_a_([0-9a-f]{8})/', pth.replace('\\', '/'))] if m}
                if vs != {v8}: F('K6', f'source_files icindeki runs/ieee39_static_a_<v8>/ yollari {sorted(vs)} != source_v8 ({v8})')
            # ---- K1 klasor
            folder = g('folder'); files = g('files')
            if g('n_files') != len(files) or len(files) != len(FOLDER_FILES): F('K1', f'n_files ({g("n_files")}) != len(files) ({len(files)}) / {len(FOLDER_FILES)}')
            if folder.replace('\\', '/').rstrip('/') != f'runs/{system}_leakage_v1': F('K1', f'dir {folder!r} != runs/{system}_leakage_v1')
            if set(files) != set(FOLDER_FILES): F('K1', f'kilitteki dosya kumesi tam 5 dosya degil: fazla={sorted(set(files) - set(FOLDER_FILES))} eksik={sorted(set(FOLDER_FILES) - set(files))}')
            gd = P(folder)
            ondisk = set()
            if gd is None or not os.path.isdir(gd): F('K1', f'dir diskte yok: {folder}'); gd = None
            else:
                ondisk = {f for f in os.listdir(gd) if os.path.isfile(os.path.join(gd, f))}
                sub = [f for f in os.listdir(gd) if os.path.isdir(os.path.join(gd, f))]
                if sub: F('K1', f'klasorde alt klasor var: {sorted(sub)[:3]}')
                extra = sorted(ondisk - set(FOLDER_FILES))
                if extra: F('K1', f'kilitte olmayan fazladan dosya: {extra[:5]}')
                for name in FOLDER_FILES:
                    if name not in ondisk: F('K1', f'eksik dosya (diskte yok): {name}')
                for name, h in files.items():
                    if not (isinstance(h, str) and HEX64.fullmatch(h)): F('K1', f'{name} icin SHA gecersiz'); continue
                    if name in ondisk and sha_of(os.path.join(gd, name)) != h: F('K1', f'SHA uyusmuyor: {name}')
            have = lambda n: gd is not None and n in ondisk
            # ---- K2 denetim
            if g('a_verdict') != 'PASS': F('K2', f'kilitte audit_verdict {g("a_verdict")!r} (PASS olmali)')
            for nm in ('a_failed', 'a_unverified'):
                if g(nm): F('K2', f'kilitte {KEYS[nm]} bos degil: {g(nm)[:3]}')
            if isinstance(g('c2_alpha'), bool) or not isinstance(g('c2_alpha'), (int, float)) or g('c2_alpha') != ALPHA: F('K2', f'kilitte check2_alpha {g("c2_alpha")!r} (== {ALPHA} olmali)')
            if not all(v is True for v in g('c2_split_pass').values()): F('K2', f'kilitte check2_split_pass tum true degil: {g("c2_split_pass")!r}')
            if g('groups_spec') != 'all': F('K2', f'kilitte groups_spec {g("groups_spec")!r} (all olmali)')
            if have('audit.json'):
                try:
                    AJ = load_json(os.path.join(gd, 'audit.json'))
                    if not isinstance(AJ, dict): raise ValueError('sozluk degil')
                    if AJ.get('verdict') != 'PASS': F('K2', f'audit.json verdict {AJ.get("verdict")!r} (PASS olmali)')
                    for k in ('failed', 'unverified'):
                        if not isinstance(AJ.get(k), list): F('K2', f'audit.json {k} liste degil/yok')
                        elif AJ[k]: F('K2', f'audit.json {k} bos degil: {AJ[k][:3]}')
                    if AJ.get('system') != system: F('K2', f'audit.json system {AJ.get("system")!r} != {system!r}')
                    cs = AJ.get('code_sha256')
                    if not (isinstance(cs, str) and HEX64.fullmatch(cs)): F('K2', 'audit.json code_sha256 yok/gecersiz (denetim kodu kosuya baglanmamis)')
                    elif cs != g('auditor_code_sha'): F('K2', 'audit.json code_sha256 != kilitteki auditor SHA (kilitteki denetim kodu bu kosuyu uretmedi)')
                    if AJ.get('verdict') != g('a_verdict'): F('K2', f'kilit audit_verdict {g("a_verdict")!r} != audit.json verdict {AJ.get("verdict")!r}')
                    for nm, ak in (('a_failed', 'failed'), ('a_unverified', 'unverified')):
                        if AJ.get(ak) != g(nm): F('K2', f'kilit {KEYS[nm]} {g(nm)!r} != audit.json {ak} {AJ.get(ak)!r}')
                    chk = AJ.get('checks')
                    if not (isinstance(chk, list) and chk and all(isinstance(c, dict) for c in chk)): F('K2', 'audit.json checks liste degil/bos')
                    else:
                        if g('a_n_checks') != len(chk): F('K2', f'kilit audit_n_checks {g("a_n_checks")} != audit.json kontrol sayisi {len(chk)}')
                        for c in chk:
                            if c.get('status') != 'PASS': F('K2', f'audit.json kontrol {c.get("id")!r} durumu {c.get("status")!r} (PASS olmali)')
                        c2 = [c for c in chk if c.get('id') == 2]
                        if len(c2) != 1: F('K2', f'audit.json check 2 sayisi {len(c2)} (1 olmali)')
                        else:
                            dr = (c2[0].get('recomputed') or {}).get('decision_rule') if isinstance(c2[0].get('recomputed'), dict) else None
                            if not isinstance(dr, dict): F('K2', 'check 2 recomputed.decision_rule yok')
                            else:
                                if dr.get('applied') is not True: F('K2', 'check 2 karar kurali uygulanmamis (decision_rule.applied true degil)')
                                if dr.get('applied') != g('c2_applied'): F('K2', 'kilit check2_rule_applied != audit.json decision_rule.applied')
                                if dr.get('alpha') != g('c2_alpha'): F('K2', f'kilit check2_alpha {g("c2_alpha")!r} != audit.json decision_rule.alpha {dr.get("alpha")!r}')
                                if dr.get('split_pass') != g('c2_split_pass'): F('K2', f'kilit check2_split_pass {g("c2_split_pass")!r} != audit.json decision_rule.split_pass {dr.get("split_pass")!r}')
                                al = dr.get('alpha')
                                if isinstance(al, bool) or not isinstance(al, (int, float)) or al != ALPHA: F('K2', f'check 2 karar kurali alpha {al!r} (== {ALPHA} olmali)')
                                sp = dr.get('split_pass')
                                if not (isinstance(sp, dict) and sp and all(v is True for v in sp.values())): F('K2', f'check 2 split_pass tum true degil/yok: {sp!r}')
                except Exception as ex: F('K2', f'audit.json okunamadi/gecersiz {ex!r}')
            # ---- K3 ihracat + K4 manifest
            if have('report.json'):
                try:
                    RJ = load_json(os.path.join(gd, 'report.json'))
                    if RJ.get('all_pass') is not True: F('K3', 'report.json all_pass true degil')
                    if RJ.get('system') != system: F('K3', f'report.json system {RJ.get("system")!r} != {system!r}')
                    if RJ.get('subset_run') is True: F('K3', 'report.json subset_run true (tam kosu olmali)')
                    if RJ.get('groups_spec') != g('groups_spec'): F('K3', f'report.json groups_spec {RJ.get("groups_spec")!r} != kilit {g("groups_spec")!r}')
                except Exception as ex: F('K3', f'report.json okunamadi/gecersiz {ex!r}')
            if have('manifest.json'):
                try:
                    MJ = load_json(os.path.join(gd, 'manifest.json'))
                    if not isinstance(MJ, dict): raise ValueError('sozluk degil')
                    code = MJ.get('code')
                    mc = code.get('sha256') if isinstance(code, dict) else None
                    if not (isinstance(mc, str) and HEX64.fullmatch(mc)): F('K3', 'manifest.json code.sha256 yok/gecersiz')
                    elif mc != g('exporter_code_sha'): F('K3', 'manifest.json code.sha256 != kilitteki exporter SHA')
                    if MJ.get('system') != system: F('K4', f'manifest.json system {MJ.get("system")!r} != {system!r}')
                    if MJ.get('groups_spec') != g('groups_spec'): F('K4', f'manifest.json groups_spec {MJ.get("groups_spec")!r} != kilit {g("groups_spec")!r}')
                    mf = MJ.get('files')
                    if not isinstance(mf, dict): F('K4', 'manifest.json files sozluk degil/yok')
                    else:
                        for need in ('report.json', 'access_log.jsonl'):
                            if need not in mf: F('K4', f'manifest.files {need} icermiyor')
                        for name, h in mf.items():
                            if name not in FOLDER_FILES or name == 'manifest.json': F('K4', f'manifest.files beklenmeyen girdi: {name}'); continue
                            if not (isinstance(h, str) and HEX64.fullmatch(h)): F('K4', f'manifest.files {name} SHA gecersiz'); continue
                            if name not in ondisk: F('K4', f'manifest.files dosyasi diskte yok: {name}')
                            elif sha_of(os.path.join(gd, name)) != h: F('K4', f'manifest.files SHA diskle uyusmuyor: {name}')
                        al = MJ.get('access_log_sha256')
                        if al is not None and al != mf.get('access_log.jsonl'): F('K4', 'manifest access_log_sha256 != files[access_log.jsonl]')
                    for sect in ('source_files', 'lock_files'):
                        sv = MJ.get(sect)
                        if not (isinstance(sv, dict) and sv): F('K4', f'manifest.{sect} bos/sozluk degil'); continue
                        for pth, h in sv.items():
                            fp = P(pth)
                            if fp is None or not (isinstance(h, str) and HEX64.fullmatch(h)): F('K4', f'manifest.{sect} gecersiz girdi: {pth}'); continue
                            if not os.path.isfile(fp): F('K4', f'manifest.{sect} dosyasi diskte yok: {pth}')
                            elif sha_of(fp) != h: F('K4', f'manifest.{sect} SHA diskle uyusmuyor: {pth}')
                except Exception as ex: F('K4', f'manifest.json okunamadi/gecersiz {ex!r}')
            # ---- K5 kayitli SHA'lar
            for nm, sect in (('n_source_files', 'source_files'), ('n_lock_files', 'lock_files')):
                if g(nm) != len(g(sect)): F('K5', f'{KEYS[nm]} ({g(nm)}) != len({KEYS[sect]}) ({len(g(sect))})')
            for sect in ('source_files', 'lock_files'):
                for pth, h in g(sect).items():
                    fp = P(pth)
                    if fp is None or not (isinstance(h, str) and HEX64.fullmatch(h)): F('K5', f'{KEYS[sect]} gecersiz girdi: {pth}'); continue
                    if not os.path.isfile(fp): F('K5', f'{KEYS[sect]} dosyasi diskte yok: {pth}')
                    elif sha_of(fp) != h: F('K5', f'{KEYS[sect]} SHA diskle uyusmuyor: {pth}')
            for what in ('plan', 'card'):
                pth = g(what); fp = P(pth)
                if fp is None: F('K5', f'{KEYS[what]} yolu gecersiz: {pth!r}'); continue
                if what == 'card' and not pth.replace('\\', '/').startswith('on_kayit/'): F('K5', f'card_file on_kayit/ altinda degil: {pth}')
                if not os.path.isfile(fp): F('K5', f'{what} dosyasi diskte yok: {pth}')
                elif sha_of(fp) != g(what + '_sha'): F('K5', f'{what} SHA diskle uyusmuyor: {pth}')
            # ---- K7 kod kaymasi (yalniz uyari)
            for key, rel in (('auditor_code_sha', g('auditor_code_file')), ('exporter_code_sha', g('exporter_code_file')), ('writer_sha', g('writer'))):
                fp = P(rel)
                if fp is None or not os.path.isfile(fp): warns.append(f'{tag}: [K7] {rel} diskte yok, {KEYS[key]} dogrulanamadi')
                elif sha_of(fp) != g(key): warns.append(f'{tag}: [K7] {KEYS[key]} ({g(key)[:12]}...) != disktaki {rel} ({sha_of(fp)[:12]}...): kod kilitten sonra DEGISMIS (kilit kosuya bagli kalir)')
            out(f'{"FAIL" if len(bad) > b0 else "PASS"}  {tag}')
    for w in warns: out('WARN  ' + w)
    for b in bad: out('FAIL  ' + b)
    out(f'verify_lock_z1: {n_locks} kilit dogrulandi, {len(bad)} hata, {len(warns)} uyari')
    return not bad, warns


# ===========================================================================================================================
# Z1c (yerellestirme etiketi) paketi: _ek_Z1c kilidi. Z1a koduna dokunmaz; ayri anahtar tablosu (CKEYS) ve ayri dogrulayici.
# Yazici (write_lock_z1.py) Z1c semasi: yayimlanmis anahtar sirasi ile CKEYS. Farkliysa YALNIZ SAG TARAFI guncelleyin.
LOC_EXPORTER = 'generator/localization_labels.py'
LOC_AUDITOR = 'generator/audit_localization.py'
CARD_DEF = 'on_kayit/Z1C_TANIM_KARTI.md'
CARD_RUN = 'on_kayit/Z1C_KOSU_EKI.md'                          # Z1c kosu eki: card_file TAM bu yol olmali (baska kart / Z1a karti reddedilir)
CARD_DEF_SHA = 'a608efbb8cdca17a6b7aa781475622db8775d2a08d0de60f8b9aff1e127b2bc1'     # dondurulmus tanim karti pini (kart SHA'si)
EPS_LOC = 1e-6
N_GROUPS = 120                                                  # her asamada (S-a, S-b) etiket dosyasi sayisi (kart §2; tam kosu)
LOC_FIXED = ('schema.json', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl')
MANIFEST_EXCLUDED = ('manifest.json', 'audit.json', 'audit_access_log.jsonl')     # manifest.files bunlari icermez (manifest kendisi; denetim sonradan yazilir)
LABEL_RE = re.compile(r'labels_loc_s([ab])_g(\d+)\.npz')
EXPECTED_ROWS = {'ieee14': {'a': 14400, 'b': 115262}, 'ieee39': {'a': 14400, 'b': 116800}}     # kart §2 (tam kosu toplamlari)

CKEYS = {
    'locked_at':     'locked_at',             # str 'YYYY-MM-DD HH:MM:SS'
    'scope':         'scope',                 # str, bos degil
    'package':       'package',               # str == 'Z1c'
    'system':        'system',                # 'ieee14' | 'ieee39'
    'source_v8':     'source_v8',             # ieee39: 8 hane hex; ieee14: null
    'folder':        'dir',                   # 'runs/<sistem>_localization_v1'
    'files':         'files',                 # dict {ad: SHA}: klasorun TUM dosyalari (2*N_GROUPS etiket + 6 sabit = 246)
    'n_files':       'n_files',               # int == len(files)
    'exporter_code_file': 'exporter_code_file',   # == 'generator/localization_labels.py'
    'exporter_code_sha': 'exporter_code_sha256',
    'exporter_match':    'exporter_code_current_sha_matches',   # true
    'auditor_code_file': 'auditor_code_file',     # == 'generator/audit_localization.py'
    'auditor_code_sha':  'auditor_code_sha256',
    'a_verdict':     'audit_verdict',         # 'PASS' (audit.json pass_ true ile ayni)
    'a_failed':      'audit_failed',          # [] (audit.json failed_checks ile ayni)
    'a_unverified':  'audit_unverified',      # []
    'a_n_checks':    'audit_n_checks',        # int == audit.json n_checks == len(checks)
    'a_rows_total':  'audit_rows_total',      # {a, b}: audit.json rows toplamlari, report.rows_total ve kart §2 ile ayni
    'groups_spec':   'groups_spec',           # 'all'
    'source_files':  'source_files',          # {yol: SHA} == manifest.source_files
    'n_source_files': 'n_source_files',
    'lock_files':    'lock_files',            # {yol: SHA} (kok, G, Sa, Sb = 4) == manifest.locks
    'n_lock_files':  'n_lock_files',
    'graph_record_files': 'graph_record_files',   # {yol: SHA} == manifest.graph_record_files
    'n_graph_record_files': 'n_graph_record_files',
    'gate':          'gate',
    'decisions':     'decisions',
    'open_items':    'open_items',
    'plan':          'plan_file',
    'plan_sha':      'plan_sha256',
    'card':          'card_file',             # kosu eki; on_kayit/ altinda
    'card_sha':      'card_sha256',
    'card_def':      'card_def_file',         # == 'on_kayit/Z1C_TANIM_KARTI.md'
    'card_def_sha':  'card_def_sha256',       # == CARD_DEF_SHA (pin)
    'writer':        'writer',
    'writer_sha':    'writer_sha256',
}
C_HEX = ('exporter_code_sha', 'auditor_code_sha', 'writer_sha', 'plan_sha', 'card_sha', 'card_def_sha')
C_STR = ('locked_at', 'scope', 'package', 'system', 'folder', 'exporter_code_file', 'auditor_code_file', 'a_verdict', 'groups_spec', 'plan', 'card', 'card_def', 'writer')
C_DICT = ('files', 'source_files', 'lock_files', 'graph_record_files', 'a_rows_total')
C_INT = ('n_files', 'a_n_checks', 'n_source_files', 'n_lock_files', 'n_graph_record_files')
C_LIST = ('a_failed', 'a_unverified', 'open_items')
# ===========================================================================================================================


def _mkP(root, runs):
    def P(rel):
        """Depo-goreli yolu diske esler ('runs/...' -> runs koku). Mutlak yol veya '..' icerirse None."""
        if not isinstance(rel, str) or not rel: return None
        r = rel.replace('\\', '/')
        if os.path.isabs(r) or re.match(r'[A-Za-z]:', r) or '..' in r.split('/'): return None
        return os.path.join(runs, r[len('runs/'):]) if r.startswith('runs/') else os.path.join(root, r)
    return P


def _num_eq(x, v): return isinstance(x, (int, float)) and not isinstance(x, bool) and x == v


def verify_z1c(root, runs, require, out=print):
    """Z1c kilitleri. require: sistem adlari (bu sistemler icin kilit ZORUNLU). Doner (ok, uyarilar)."""
    bad, warns = [], []
    d = os.path.join(root, 'on_kayit'); P = _mkP(root, runs); n_locks = 0
    for system in SYSTEMS:
        pat = r'analiz_kumesi_kilidi_ieee14_ek_Z1c\.json' if system == 'ieee14' else r'analiz_kumesi_kilidi_ieee39_ek_Z1c_[0-9a-f]{8}\.json'
        listing = sorted(os.listdir(d)) if os.path.isdir(d) else []
        found = [f for f in listing if re.fullmatch(pat, f)]
        for f in listing:
            if f.startswith(f'analiz_kumesi_kilidi_{system}_ek_Z1c') and f not in found: bad.append(f'Z1c/{system}/{f}: [K6] Z1c kilit dosya adi bicimi gecersiz')
        if not found:
            if system in require: bad.append(f'Z1c/{system}: _ek_Z1c kilidi yok (--require)')
            else: out(f'Z1c/{system}: _ek_Z1c kilidi henuz yazilmadi (zorunlu degil)')
            continue
        for fn in found:
            n_locks += 1; tag = f'Z1c/{system}/{fn}'; b0 = len(bad)

            def F(code, msg): bad.append(f'{tag}: [{code}] {msg}')
            try: J = load_json(os.path.join(d, fn))
            except Exception as ex: F('K0', f'kilit okunamadi {ex!r}'); out(f'FAIL  {tag}'); continue
            if not isinstance(J, dict): F('K0', 'kilit bir sozluk degil'); out(f'FAIL  {tag}'); continue
            g = lambda name: J.get(CKEYS[name])
            # ---- K0 yapi
            ok0 = True
            for name, key in CKEYS.items():
                if key not in J: F('K0', f'zorunlu anahtar yok: {key} ({name})'); ok0 = False
            for name in C_HEX:
                if CKEYS[name] in J and not (isinstance(g(name), str) and HEX64.fullmatch(g(name))): F('K0', f'{CKEYS[name]} gecerli SHA-256 degil'); ok0 = False
            for name in C_STR:
                if CKEYS[name] in J and not (isinstance(g(name), str) and g(name)): F('K0', f'{CKEYS[name]} bos/metin degil'); ok0 = False
            for name in C_DICT:
                if CKEYS[name] in J and not (isinstance(g(name), dict) and g(name)): F('K0', f'{CKEYS[name]} bos/sozluk degil'); ok0 = False
            for name in C_INT:
                if CKEYS[name] in J and not (isinstance(g(name), int) and not isinstance(g(name), bool) and g(name) >= 0): F('K0', f'{CKEYS[name]} tam sayi degil'); ok0 = False
            for name in C_LIST:
                if CKEYS[name] in J and not isinstance(g(name), list): F('K0', f'{CKEYS[name]} liste degil'); ok0 = False
            for name in ('gate', 'decisions'):
                if CKEYS[name] in J and not (isinstance(g(name), (str, list)) and len(g(name)) > 0): F('K0', f'{CKEYS[name]} bos'); ok0 = False
            if CKEYS['exporter_match'] in J and g('exporter_match') is not True: F('K0', f'{CKEYS["exporter_match"]} true degil'); ok0 = False
            ar = g('a_rows_total')
            if isinstance(ar, dict) and (set(ar) != {'a', 'b'} or not all(isinstance(v, int) and not isinstance(v, bool) for v in ar.values())): F('K0', f'{CKEYS["a_rows_total"]} {{a, b}} tam sayi degil'); ok0 = False
            if isinstance(g('package'), str) and g('package') != 'Z1c': F('K0', f'package {g("package")!r} != Z1c'); ok0 = False
            if isinstance(g('locked_at'), str) and not re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', g('locked_at')): F('K0', f'locked_at bicimi YYYY-MM-DD HH:MM:SS degil: {g("locked_at")!r}'); ok0 = False
            for nm, fixed in (('exporter_code_file', LOC_EXPORTER), ('auditor_code_file', LOC_AUDITOR), ('card_def', CARD_DEF)):
                if isinstance(g(nm), str) and g(nm) != fixed: F('K0', f'{CKEYS[nm]} {g(nm)!r} != {fixed}'); ok0 = False
            if not ok0: out(f'FAIL  {tag}'); continue
            # ---- K6 kimlik
            if g('system') != system: F('K6', f'kilitteki system {g("system")!r} != dosya adindaki sistem {system!r}')
            v8 = g('source_v8')
            if system == 'ieee14':
                if v8 is not None: F('K6', f'ieee14 icin source_v8 null olmali: {v8!r}')
            elif not (isinstance(v8, str) and HEX8.fullmatch(v8)): F('K6', f'source_v8 8 haneli hex degil: {v8!r}')
            else:
                m_ = re.fullmatch(r'analiz_kumesi_kilidi_ieee39_ek_Z1c_([0-9a-f]{8})\.json', fn)
                if not m_ or m_.group(1) != v8: F('K6', f'dosya adi son eki != kilitteki source_v8 ({v8})')
                vs = {m.group(1) for pth in g('source_files') for m in [re.match(r'runs/ieee39_static_a_([0-9a-f]{8})/', pth.replace('\\', '/'))] if m}
                if vs != {v8}: F('K6', f'source_files icindeki runs/ieee39_static_a_<v8>/ yollari {sorted(vs)} != source_v8 ({v8})')
            # ---- K1 klasor
            folder = g('folder'); files = g('files')
            n_exp = 2 * N_GROUPS + len(LOC_FIXED)
            if g('n_files') != len(files) or len(files) != n_exp: F('K1', f'n_files ({g("n_files")}) / len(files) ({len(files)}) / beklenen {n_exp} tutarsiz')
            if folder.replace('\\', '/').rstrip('/') != f'runs/{system}_localization_v1': F('K1', f'dir {folder!r} != runs/{system}_localization_v1')
            gd = P(folder); ondisk = set(); lab = None
            if gd is None or not os.path.isdir(gd): F('K1', f'dir diskte yok: {folder}'); gd = None
            else:
                ondisk = {f for f in os.listdir(gd) if os.path.isfile(os.path.join(gd, f))}
                sub = [f for f in os.listdir(gd) if os.path.isdir(os.path.join(gd, f))]
                if sub: F('K1', f'klasorde alt klasor var: {sorted(sub)[:3]}')
                extra = sorted(ondisk - set(files))
                if extra: F('K1', f'kilitte olmayan fazladan dosya: {extra[:5]} (n={len(extra)})')
                for name in sorted(set(files) - ondisk): F('K1', f'eksik dosya (diskte yok): {name}')
                for name, h in files.items():
                    if not (name in LOC_FIXED or LABEL_RE.fullmatch(name)): F('K1', f'kilitte beklenmeyen dosya adi: {name}')
                    if not (isinstance(h, str) and HEX64.fullmatch(h)): F('K1', f'{name} icin SHA gecersiz'); continue
                    if name in ondisk and sha_of(os.path.join(gd, name)) != h: F('K1', f'SHA uyusmuyor: {name}')
                for name in LOC_FIXED:
                    if name not in ondisk: F('K1', f'sabit dosya diskte yok: {name}')
                lab = {st: {int(m.group(2)) for f in ondisk for m in [LABEL_RE.fullmatch(f)] if m and m.group(1) == st} for st in 'ab'}
                for st in 'ab':
                    if len(lab[st]) != N_GROUPS: F('K1', f'S-{st} etiket dosyasi sayisi {len(lab[st])} (beklenen {N_GROUPS})')
                if lab['a'] != lab['b']: F('K1', 'S-a ve S-b etiket dosyalarinin grup kumeleri ayni degil')
            have = lambda n: gd is not None and n in ondisk
            gids = sorted(lab['a']) if lab else None
            # ---- K2 denetim
            if g('a_verdict') != 'PASS': F('K2', f'kilitte audit_verdict {g("a_verdict")!r} (PASS olmali)')
            for nm in ('a_failed', 'a_unverified'):
                if g(nm): F('K2', f'kilitte {CKEYS[nm]} bos degil: {g(nm)[:3]}')
            if g('groups_spec') != 'all': F('K2', f'kilitte groups_spec {g("groups_spec")!r} (all olmali)')
            if g('a_rows_total') != EXPECTED_ROWS[system]: F('K2', f'kilitte audit_rows_total {g("a_rows_total")!r} != kart §2 {EXPECTED_ROWS[system]!r}')
            AJ = None
            if have('audit.json'):
                try:
                    AJ = load_json(os.path.join(gd, 'audit.json'))
                    if not isinstance(AJ, dict): raise ValueError('sozluk degil')
                    if AJ.get('pass_') is not True: F('K2', 'audit.json pass_ true degil')
                    if AJ.get('synthetic') is not False: F('K2', f'audit.json synthetic {AJ.get("synthetic")!r} (false olmali)')
                    if AJ.get('groups_spec') != 'all': F('K2', f'audit.json groups_spec {str(AJ.get("groups_spec"))[:40]!r} (all olmali)')
                    for k in ('failed_checks', 'warnings'):
                        if not isinstance(AJ.get(k), list): F('K2', f'audit.json {k} liste degil/yok')
                        elif AJ[k]: F('K2', f'audit.json {k} bos degil: {AJ[k][:3]}')
                    if AJ.get('system') != system: F('K2', f'audit.json system {AJ.get("system")!r} != {system!r}')
                    if AJ.get('loc_dir') != f'{system}_localization_v1': F('K2', f'audit.json loc_dir {AJ.get("loc_dir")!r} != {system}_localization_v1')
                    cs = AJ.get('code_sha256')
                    if not (isinstance(cs, str) and HEX64.fullmatch(cs)): F('K2', 'audit.json code_sha256 yok/gecersiz (denetim kodu kosuya baglanmamis)')
                    elif cs != g('auditor_code_sha'): F('K2', 'audit.json code_sha256 != kilitteki auditor SHA (kilitteki denetim kodu bu kosuyu uretmedi)')
                    chk = AJ.get('checks')
                    if not (isinstance(chk, dict) and chk and all(isinstance(c, dict) for c in chk.values())): F('K2', 'audit.json checks sozluk degil/bos')
                    else:
                        for nm, c in chk.items():
                            if c.get('pass_') is not True: F('K2', f'audit.json kontrol {nm!r} pass_ true degil')
                        if AJ.get('n_checks') != len(chk): F('K2', f'audit.json n_checks {AJ.get("n_checks")!r} != kontrol sayisi {len(chk)}')
                        if g('a_n_checks') != len(chk): F('K2', f'kilit audit_n_checks {g("a_n_checks")} != audit.json kontrol sayisi {len(chk)}')
                    if g('a_verdict') != ('PASS' if AJ.get('pass_') is True else 'FAIL'): F('K2', f'kilit audit_verdict {g("a_verdict")!r} audit.json pass_ ile celisiyor')
                    if AJ.get('failed_checks') != g('a_failed'): F('K2', f'kilit audit_failed {g("a_failed")!r} != audit.json failed_checks {AJ.get("failed_checks")!r}')
                    rows = AJ.get('rows')
                    if not (isinstance(rows, dict) and rows and all(isinstance(v, int) and not isinstance(v, bool) for v in rows.values())): F('K2', 'audit.json rows sozluk degil/gecersiz')
                    else:
                        tot = {st: sum(v for k, v in rows.items() if k.endswith('/' + st)) for st in 'ab'}
                        if tot != g('a_rows_total'): F('K2', f'kilit audit_rows_total {g("a_rows_total")!r} != audit.json rows toplami {tot!r}')
                except Exception as ex: F('K2', f'audit.json okunamadi/gecersiz {ex!r}')
            # ---- K3 ihracat (report.json) ve K4 manifest
            RJ = MJ = None
            if have('report.json'):
                try:
                    RJ = load_json(os.path.join(gd, 'report.json'))
                    if RJ.get('system') != system: F('K3', f'report.json system {RJ.get("system")!r} != {system!r}')
                    if RJ.get('groups_spec') != 'all': F('K3', f'report.json groups_spec {RJ.get("groups_spec")!r} (all olmali)')
                    if not _num_eq(RJ.get('epsilon'), EPS_LOC): F('K3', f'report.json epsilon {RJ.get("epsilon")!r} (== {EPS_LOC} olmali)')
                    if RJ.get('card_sha256') != CARD_DEF_SHA: F('K3', 'report.json card_sha256 != tanim karti pini')
                    rt = RJ.get('rows_total')
                    if not (isinstance(rt, dict) and {'a': rt.get('S-a'), 'b': rt.get('S-b')} == g('a_rows_total')): F('K3', f'report.json rows_total {rt!r} != kilit audit_rows_total {g("a_rows_total")!r}')
                    if not (isinstance(RJ.get('schema'), str) and RJ['schema']): F('K3', 'report.json schema yok')
                except Exception as ex: F('K3', f'report.json okunamadi/gecersiz {ex!r}')
            if have('manifest.json'):
                try:
                    MJ = load_json(os.path.join(gd, 'manifest.json'))
                    if not isinstance(MJ, dict): raise ValueError('sozluk degil')
                    mc = MJ.get('code_sha256')
                    if not (isinstance(mc, str) and HEX64.fullmatch(mc)): F('K3', 'manifest.json code_sha256 yok/gecersiz')
                    elif mc != g('exporter_code_sha'): F('K3', 'manifest.json code_sha256 != kilitteki exporter SHA')
                    if MJ.get('code_file') != g('exporter_code_file'): F('K3', f'manifest.json code_file {MJ.get("code_file")!r} != kilit exporter_code_file')
                    if RJ is not None and RJ.get('schema') != MJ.get('schema'): F('K3', 'report.json schema != manifest.json schema')
                    if RJ is not None and RJ.get('group_ids') != MJ.get('group_ids'): F('K3', 'report.json group_ids != manifest.json group_ids')
                    if MJ.get('system') != system: F('K4', f'manifest.json system {MJ.get("system")!r} != {system!r}')
                    if MJ.get('groups_spec') != 'all': F('K4', f'manifest.json groups_spec {MJ.get("groups_spec")!r} (all olmali)')
                    if not _num_eq(MJ.get('epsilon'), EPS_LOC): F('K4', f'manifest.json epsilon {MJ.get("epsilon")!r} (== {EPS_LOC} olmali)')
                    if MJ.get('card_sha256') != CARD_DEF_SHA: F('K4', 'manifest.json card_sha256 != tanim karti pini')
                    if MJ.get('card_file') != g('card_def'): F('K4', f'manifest.json card_file {MJ.get("card_file")!r} != kilit card_def_file')
                    if gids is not None and MJ.get('group_ids') != gids: F('K4', 'manifest.json group_ids != klasordeki etiket dosyalarinin grup kumesi')
                    mf = MJ.get('files')
                    if not (isinstance(mf, dict) and mf): F('K4', 'manifest.files sozluk degil/bos')
                    else:
                        for name, h in mf.items():
                            if name in MANIFEST_EXCLUDED: F('K4', f'manifest.files {name} icermemeli'); continue
                            if not (isinstance(h, str) and HEX64.fullmatch(h)): F('K4', f'manifest.files {name} SHA gecersiz'); continue
                            if name not in ondisk: F('K4', f'manifest.files dosyasi diskte yok: {name}')
                            elif sha_of(os.path.join(gd, name)) != h: F('K4', f'manifest.files SHA diskle uyusmuyor: {name}')
                        for name in sorted(set(ondisk) - set(MANIFEST_EXCLUDED) - set(mf)): F('K4', f'manifest.files klasordeki dosyayi kapsamiyor: {name}')
                        if {k: v for k, v in files.items() if k not in MANIFEST_EXCLUDED} != mf: F('K4', 'kilit files (manifest/audit haric) != manifest.files')
                    for sect, lkey in (('source_files', 'source_files'), ('graph_record_files', 'graph_record_files'), ('locks', 'lock_files')):
                        sv = MJ.get(sect)
                        if not (isinstance(sv, dict) and sv): F('K4', f'manifest.{sect} bos/sozluk degil'); continue
                        for pth, h in sv.items():
                            fp = P(pth)
                            if fp is None or not (isinstance(h, str) and HEX64.fullmatch(h)): F('K4', f'manifest.{sect} gecersiz girdi: {pth}'); continue
                            if not os.path.isfile(fp): F('K4', f'manifest.{sect} dosyasi diskte yok: {pth}')
                            elif sha_of(fp) != h: F('K4', f'manifest.{sect} SHA diskle uyusmuyor: {pth}')
                        if sv != g(lkey): F('K4', f'kilit {CKEYS[lkey]} != manifest.{sect} (sozlukler ayni degil)')
                except Exception as ex: F('K4', f'manifest.json okunamadi/gecersiz {ex!r}')
            # ---- K5 kayitli SHA'lar
            for nm, sect in (('n_source_files', 'source_files'), ('n_lock_files', 'lock_files'), ('n_graph_record_files', 'graph_record_files')):
                if g(nm) != len(g(sect)): F('K5', f'{CKEYS[nm]} ({g(nm)}) != len({CKEYS[sect]}) ({len(g(sect))})')
            for sect in ('source_files', 'graph_record_files'):
                if len(g(sect)) != 2 * N_GROUPS: F('K5', f'{CKEYS[sect]} girdi sayisi {len(g(sect))} (beklenen {2 * N_GROUPS})')
            if len(g('lock_files')) != 4: F('K5', f'lock_files girdi sayisi {len(g("lock_files"))} (kok, G, Sa, Sb = 4 olmali)')
            else:
                bn = sorted(os.path.basename(p.replace('\\', '/')) for p in g('lock_files'))
                want_root = f'analiz_kumesi_kilidi_{system}.json'; want_ek = [f'analiz_kumesi_kilidi_{system}_ek_{x}' for x in ('G', 'Sa', 'Sb')]
                if want_root not in bn or any(sum(b_.startswith(w) for b_ in bn) != 1 for w in want_ek): F('K5', f'lock_files kok/G/Sa/Sb kilitlerini (her biri bir kez) icermiyor: {bn}')
            for sect in ('source_files', 'lock_files', 'graph_record_files'):
                for pth, h in g(sect).items():
                    fp = P(pth)
                    if fp is None or not (isinstance(h, str) and HEX64.fullmatch(h)): F('K5', f'{CKEYS[sect]} gecersiz girdi: {pth}'); continue
                    if not os.path.isfile(fp): F('K5', f'{CKEYS[sect]} dosyasi diskte yok: {pth}')
                    elif sha_of(fp) != h: F('K5', f'{CKEYS[sect]} SHA diskle uyusmuyor: {pth}')
            for what in ('plan', 'card', 'card_def'):
                pth = g(what); fp = P(pth)
                if fp is None: F('K5', f'{CKEYS[what]} yolu gecersiz: {pth!r}'); continue
                if what == 'card' and not pth.replace('\\', '/').startswith('on_kayit/'): F('K5', f'card_file on_kayit/ altinda degil: {pth}')
                if what == 'card' and pth.replace('\\', '/') != CARD_RUN: F('K5', f'card_file {pth!r} != {CARD_RUN} (Z1c kosu eki olmali; tanim karti ve Z1a karti kabul edilmez)')
                if not os.path.isfile(fp): F('K5', f'{CKEYS[what]} dosyasi diskte yok: {pth}')
                elif sha_of(fp) != g(what + '_sha'): F('K5', f'{what} SHA diskle uyusmuyor: {pth}')
            if g('card_def_sha') != CARD_DEF_SHA: F('K5', f'card_def_sha256 != tanim karti pini ({CARD_DEF_SHA[:12]}...)')
            # ---- K7 kod kaymasi (yalniz uyari)
            for key, rel in (('auditor_code_sha', g('auditor_code_file')), ('exporter_code_sha', g('exporter_code_file')), ('writer_sha', g('writer'))):
                fp = P(rel)
                if fp is None or not os.path.isfile(fp): warns.append(f'{tag}: [K7] {rel} diskte yok, {CKEYS[key]} dogrulanamadi')
                elif sha_of(fp) != g(key): warns.append(f'{tag}: [K7] {CKEYS[key]} ({g(key)[:12]}...) != disktaki {rel} ({sha_of(fp)[:12]}...): kod kilitten sonra DEGISMIS (kilit kosuya bagli kalir)')
            out(f'{"FAIL" if len(bad) > b0 else "PASS"}  {tag}')
    for w in warns: out('WARN  ' + w)
    for b in bad: out('FAIL  ' + b)
    out(f'verify_lock_z1[Z1c]: {n_locks} kilit dogrulandi, {len(bad)} hata, {len(warns)} uyari')
    return not bad, warns


# ===========================================================================================================================
# Z1b (degerlendirme katmanlari) paketi: _ek_Z1b kilidi. Z1a/Z1c koduna dokunmaz; ayri anahtar tablosu (ZKEYS) ve ayri dogrulayici.
# Sema: kok ajanin Z1B_KILIT_SPEC sartnamesi (§3 kilit, §2 ozet, §4 dogrulayici). Yazici koduna BAKILMADAN yazilmistir.
ZB_PRODUCER = 'generator/strata_ids.py'
ZB_AUDITOR = 'generator/audit_strata.py'
ZB_CODETEST = 'generator/code_test_strata.py'
ZB_SELFTEST = 'generator/selftest_audit_strata.py'
ZB_SUMMARY_WRITER = 'generator/write_strata_summary.py'
ZB_WRITER = 'generator/write_lock_z1.py'
ZB_PLAN = 'plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'
ZB_CARD_DEF = 'on_kayit/Z1B_TANIM_KARTI.md'
ZB_CARD_RUN = 'on_kayit/Z1B_KOSU_EKI.md'                      # Z1b kosu eki: card_file TAM bu yol olmali (tanim karti ve baska kartlar reddedilir)
ZB_CARD_DEF_SHA = '5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848'     # dondurulmus tanim karti pini
ZB_FILES = ('strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl', 'audit.json', 'audit_access_log.jsonl')
ZB_MANIFEST_FILES = ('strata_ids.npz', 'report.json', 'access_log.jsonl')      # uretici manifest.files'inin zorunlu cekirdegi (audit dosyalari manifestten SONRA yazilir)
ZB_SCOPE = 'Z1-b değerlendirme katmanları'
ZB_V8 = {'ieee14': None, 'ieee39': '88d748d4'}
ZB_ROWS = {'ieee14': {'S-a': 14400, 'S-b': 115262}, 'ieee39': {'S-a': 14400, 'S-b': 116800}}     # kart §6 (tam kosu toplamlari)
ZB_STRATA = {'K1': 'group_band', 'K2': 'topology_id: base/n1', 'K3': 'attack_family', 'K4': 'target_magnitude tersilleri (kart §3)',
             'K5': 'dos_rate (D1), len(rtu_lost) (D2)', 'K6': 'points.json event_type'}
ZB_VAL_NOTE = 'Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır (kart §1).'
ZB_SUMMARY_SCHEMA = 'z1b_summary_v1'
ZB_SUMMARY_KEYS = ('schema', 'system', 'source_v8', 'card_def_file', 'card_def_sha256', 'annex_file', 'annex_sha256', 'strata', 'k4', 'counts', 'counts_l3',
                   'rows_total', 'run_dir', 'run_files', 'audit_n_checks', 'audit_verdict', 'val_note', 'writer_file', 'writer_sha256')


def _zb_sys(system):
    v8 = ZB_V8[system]; sfx = '' if v8 is None else f'_{v8}'; s39 = '39' if system == 'ieee39' else ''
    pts = ('runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json') if system == 'ieee14' else ('runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json')
    return dict(
        v8=v8, run_dir=f'runs/{system}_strata_v1',
        summary=f'on_kayit/DEGERLENDIRME_KATMANLARI_{system}{sfx}.json',
        lock_name=f'analiz_kumesi_kilidi_{system}_ek_Z1b{sfx}.json',
        root_lock=f'on_kayit/analiz_kumesi_kilidi_{system}.json',
        sb_lock=f'on_kayit/analiz_kumesi_kilidi_{system}_ek_Sb{s39}{sfx}.json',
        locks=(f'on_kayit/analiz_kumesi_kilidi_{system}.json', f'on_kayit/analiz_kumesi_kilidi_{system}_ek_G{sfx}.json',
               f'on_kayit/analiz_kumesi_kilidi_{system}_ek_Sa{s39}{sfx}.json', f'on_kayit/analiz_kumesi_kilidi_{system}_ek_Sb{s39}{sfx}.json',
               f'on_kayit/analiz_kumesi_kilidi_{system}_ek_Z1c{sfx}.json'),
        points=pts,
        constants=('runs/static_b_0411896d/constants.json' if system == 'ieee14' else 'runs/ieee39_static_b_88d748d4/constants.json'))


# Kilit anahtar tablosu (sartname §3; mantiksal ad = kilit anahtari). Fazla/eksik anahtar Z0 hatasi.
ZKEYS = {k: k for k in (
    'locked_at', 'scope', 'package', 'system', 'source_v8', 'dir', 'files', 'n_files',
    'producer_code_file', 'producer_code_sha256', 'auditor_code_file', 'auditor_code_sha256',
    'codetest_file', 'codetest_sha256', 'codetest_report_file', 'codetest_report_sha256', 'selftest_file', 'selftest_sha256',
    'audit_verdict', 'audit_n_checks', 'audit_failed', 'audit_warnings', 'rows_total', 'k4', 'points_files',
    'constants_file', 'constants_sha256', 'lock_files', 'n_lock_files', 'summary_file', 'summary_sha256',
    'summary_writer_file', 'summary_writer_sha256', 'plan_file', 'plan_sha256', 'card_file', 'card_sha256',
    'card_def_file', 'card_def_sha256', 'gate', 'decisions', 'open_items', 'writer', 'writer_sha256')}
Z_HEX = ('producer_code_sha256', 'auditor_code_sha256', 'codetest_sha256', 'codetest_report_sha256', 'selftest_sha256', 'constants_sha256', 'summary_sha256',
         'summary_writer_sha256', 'plan_sha256', 'card_sha256', 'card_def_sha256', 'writer_sha256')
Z_STR = ('locked_at', 'scope', 'package', 'system', 'dir', 'producer_code_file', 'auditor_code_file', 'codetest_file', 'codetest_report_file', 'selftest_file',
         'audit_verdict', 'constants_file', 'summary_file', 'summary_writer_file', 'plan_file', 'card_file', 'card_def_file', 'gate', 'decisions', 'writer')
Z_DICT = ('files', 'k4', 'rows_total', 'points_files', 'lock_files')
Z_HEXMAP = ('files', 'points_files', 'lock_files')
Z_INT = ('n_files', 'audit_n_checks', 'n_lock_files')
Z_LIST = ('audit_failed', 'audit_warnings', 'open_items')
Z_FIXED = (('producer_code_file', ZB_PRODUCER), ('auditor_code_file', ZB_AUDITOR), ('codetest_file', ZB_CODETEST), ('selftest_file', ZB_SELFTEST),
           ('summary_writer_file', ZB_SUMMARY_WRITER), ('plan_file', ZB_PLAN), ('card_def_file', ZB_CARD_DEF), ('writer', ZB_WRITER))
# ===========================================================================================================================


def verify_z1b(root, runs, require, out=print):
    """Z1b kilitleri (Z0-Z7). require: sistem adlari (bu sistemler icin kilit ZORUNLU). Doner (ok, uyarilar)."""
    bad, warns = [], []
    d = os.path.join(root, 'on_kayit'); P = _mkP(root, runs); n_locks = 0
    for system in SYSTEMS:
        S = _zb_sys(system)
        pat = r'analiz_kumesi_kilidi_ieee14_ek_Z1b\.json' if system == 'ieee14' else r'analiz_kumesi_kilidi_ieee39_ek_Z1b_[0-9a-f]{8}\.json'
        listing = sorted(os.listdir(d)) if os.path.isdir(d) else []
        found = [f for f in listing if re.fullmatch(pat, f)]
        for f in listing:
            if f.startswith(f'analiz_kumesi_kilidi_{system}_ek_Z1b') and f not in found: bad.append(f'Z1b/{system}/{f}: [Z0] Z1b kilit dosya adi bicimi gecersiz')
        if not found:
            if system in require: bad.append(f'Z1b/{system}: _ek_Z1b kilidi yok (--require)')
            else: out(f'Z1b/{system}: _ek_Z1b kilidi henuz yazilmadi (zorunlu degil)')
            continue
        for fn in found:
            n_locks += 1; tag = f'Z1b/{system}/{fn}'; b0 = len(bad)

            def F(code, msg): bad.append(f'{tag}: [{code}] {msg}')
            try: J = load_json(os.path.join(d, fn))
            except Exception as ex: F('Z0', f'kilit okunamadi {ex!r}'); out(f'FAIL  {tag}'); continue
            if not isinstance(J, dict): F('Z0', 'kilit bir sozluk degil'); out(f'FAIL  {tag}'); continue
            g = lambda name: J.get(ZKEYS[name])
            # ---- Z0 yapi
            ok0 = True
            for name, key in ZKEYS.items():
                if key not in J: F('Z0', f'zorunlu anahtar yok: {key}'); ok0 = False
            for key in sorted(set(J) - set(ZKEYS.values())): F('Z0', f'beklenmeyen fazladan anahtar: {key}'); ok0 = False
            for name in Z_HEX:
                if name in J and not (isinstance(g(name), str) and HEX64.fullmatch(g(name))): F('Z0', f'{name} gecerli SHA-256 degil'); ok0 = False
            for name in Z_STR:
                if name in J and not (isinstance(g(name), str) and g(name).strip()): F('Z0', f'{name} bos/metin degil'); ok0 = False
            for name in Z_DICT:
                if name in J and not (isinstance(g(name), dict) and g(name)): F('Z0', f'{name} bos/sozluk degil'); ok0 = False
            for name in Z_HEXMAP:
                if isinstance(g(name), dict) and not all(isinstance(k, str) and isinstance(v, str) and HEX64.fullmatch(v) for k, v in g(name).items()): F('Z0', f'{name} degerleri SHA-256 degil'); ok0 = False
            for name in Z_INT:
                if name in J and not (isinstance(g(name), int) and not isinstance(g(name), bool) and g(name) >= 0): F('Z0', f'{name} tam sayi degil'); ok0 = False
            for name in Z_LIST:
                if name in J and not isinstance(g(name), list): F('Z0', f'{name} liste degil'); ok0 = False
            for name in ('audit_failed', 'audit_warnings', 'open_items'):
                if isinstance(g(name), list) and not all(isinstance(x, str) for x in g(name)): F('Z0', f'{name} ogeleri metin degil'); ok0 = False
            if 'source_v8' in J and g('source_v8') is not None and not isinstance(g('source_v8'), str): F('Z0', 'source_v8 null/metin degil'); ok0 = False
            if g('package') != 'Z1b' and isinstance(g('package'), str): F('Z0', f'package {g("package")!r} != Z1b'); ok0 = False
            if isinstance(g('locked_at'), str) and not re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', g('locked_at')): F('Z0', f'locked_at bicimi YYYY-MM-DD HH:MM:SS degil: {g("locked_at")!r}'); ok0 = False
            if isinstance(g('scope'), str) and ZB_SCOPE not in g('scope'): F('Z0', f'scope {ZB_SCOPE!r} icermiyor: {g("scope")!r}'); ok0 = False
            for nm, fixed in Z_FIXED:
                if isinstance(g(nm), str) and g(nm) != fixed: F('Z0', f'{nm} {g(nm)!r} != {fixed}'); ok0 = False
            if isinstance(g('card_file'), str) and g('card_file') != ZB_CARD_RUN: F('Z0', f'card_file {g("card_file")!r} != {ZB_CARD_RUN} (Z1b kosu eki olmali; tanim karti ve diger kartlar kabul edilmez)'); ok0 = False
            if isinstance(g('card_def_sha256'), str) and g('card_def_sha256') != ZB_CARD_DEF_SHA: F('Z0', f'card_def_sha256 != tanim karti pini ({ZB_CARD_DEF_SHA[:12]}...)'); ok0 = False
            if isinstance(g('dir'), str) and g('dir').replace('\\', '/').rstrip('/') != S['run_dir']: F('Z0', f'dir {g("dir")!r} != {S["run_dir"]}'); ok0 = False
            if isinstance(g('constants_file'), str) and g('constants_file') != S['constants']: F('Z0', f'constants_file {g("constants_file")!r} != {S["constants"]}'); ok0 = False
            if isinstance(g('summary_file'), str) and g('summary_file') != S['summary']: F('Z0', f'summary_file {g("summary_file")!r} != {S["summary"]}'); ok0 = False
            if isinstance(g('files'), dict) and set(g('files')) != set(ZB_FILES): F('Z0', f'files anahtar kumesi tam 6 dosya degil: fazla={sorted(set(g("files")) - set(ZB_FILES))} eksik={sorted(set(ZB_FILES) - set(g("files")))}'); ok0 = False
            if isinstance(g('points_files'), dict) and set(g('points_files')) != set(S['points']): F('Z0', f'points_files yollari {sorted(g("points_files"))} != {sorted(S["points"])}'); ok0 = False
            if isinstance(g('lock_files'), dict) and set(g('lock_files')) != set(S['locks']): F('Z0', f'lock_files yollari sabit 5 kaynak kilit degil: fazla={sorted(set(g("lock_files")) - set(S["locks"]))} eksik={sorted(set(S["locks"]) - set(g("lock_files")))}'); ok0 = False
            if isinstance(g('rows_total'), dict) and set(g('rows_total')) != {'S-a', 'S-b'}: F('Z0', f'rows_total anahtarlari {sorted(g("rows_total"))} != [S-a, S-b]'); ok0 = False
            if isinstance(g('k4'), dict) and not {'n', 'q1_hex', 'q2_hex'} <= set(g('k4')): F('Z0', 'k4 n/q1_hex/q2_hex icermiyor'); ok0 = False
            # kimlik (Z1c K6 kurali): system == dosya adindaki sistem; source_v8 ieee14'te null; ieee39'da 8 hane hex == dosya adi son eki == sabit v8
            if g('system') != system: F('Z0', f'kilitteki system {g("system")!r} != dosya adindaki sistem {system!r}'); ok0 = False
            v8 = g('source_v8')
            if system == 'ieee14':
                if 'source_v8' in J and v8 is not None: F('Z0', f'ieee14 icin source_v8 null olmali: {v8!r}'); ok0 = False
            elif 'source_v8' in J:
                if not (isinstance(v8, str) and HEX8.fullmatch(v8)): F('Z0', f'source_v8 8 haneli hex degil: {v8!r}'); ok0 = False
                else:
                    m_ = re.fullmatch(r'analiz_kumesi_kilidi_ieee39_ek_Z1b_([0-9a-f]{8})\.json', fn)
                    if not m_ or m_.group(1) != v8: F('Z0', f'dosya adi son eki != kilitteki source_v8 ({v8})'); ok0 = False
                    if v8 != ZB_V8[system]: F('Z0', f'source_v8 {v8!r} != sabit {ZB_V8[system]!r}'); ok0 = False
            if g('n_files') != 6 or (isinstance(g('files'), dict) and len(g('files')) != 6): F('Z0', f'n_files ({g("n_files")}) / len(files) != 6'); ok0 = False
            if g('n_lock_files') != 5 or (isinstance(g('lock_files'), dict) and len(g('lock_files')) != 5): F('Z0', f'n_lock_files ({g("n_lock_files")}) / len(lock_files) != 5'); ok0 = False
            if not ok0: out(f'FAIL  {tag}'); continue         # tipler guvenilmezken bagimli denetimler calistirilmaz
            files = g('files'); folder = S['run_dir']
            # ---- Z1 klasor
            gd = P(folder); ondisk = set()
            if gd is None or not os.path.isdir(gd): F('Z1', f'dir diskte yok: {folder}'); gd = None
            else:
                ondisk = {f for f in os.listdir(gd) if os.path.isfile(os.path.join(gd, f))}
                sub = [f for f in os.listdir(gd) if os.path.isdir(os.path.join(gd, f))]
                if sub: F('Z1', f'klasorde alt klasor var: {sorted(sub)[:3]}')
                extra = sorted(ondisk - set(ZB_FILES))
                if extra: F('Z1', f'kilitte olmayan fazladan dosya: {extra[:5]}')
                for name in ZB_FILES:
                    if name not in ondisk: F('Z1', f'eksik dosya (diskte yok): {name}')
                for name, h in files.items():
                    if name in ondisk and sha_of(os.path.join(gd, name)) != h: F('Z1', f'SHA uyusmuyor: {name}')
            have = lambda n: gd is not None and n in ondisk
            # ---- Z2 denetim (audit.json)
            AJ = None
            if g('audit_verdict') != 'PASS': F('Z2', f'kilitte audit_verdict {g("audit_verdict")!r} (PASS olmali)')
            if g('audit_failed') != []: F('Z2', f'kilitte audit_failed bos degil: {g("audit_failed")[:3]}')
            if have('audit.json'):
                try:
                    AJ = load_json(os.path.join(gd, 'audit.json'))
                    if not isinstance(AJ, dict): raise ValueError('sozluk degil')
                    if AJ.get('pass_') is not True: F('Z2', 'audit.json pass_ true degil')
                    if AJ.get('delivery_verdict') is not True: F('Z2', f'audit.json delivery_verdict {AJ.get("delivery_verdict")!r} (true olmali)')
                    if AJ.get('groups_spec') != 'all': F('Z2', f'audit.json groups_spec {str(AJ.get("groups_spec"))[:40]!r} (all olmali)')
                    fc = AJ.get('failed_checks')
                    if not isinstance(fc, list): F('Z2', 'audit.json failed_checks liste degil/yok')
                    elif fc: F('Z2', f'audit.json failed_checks bos degil: {fc[:3]}')
                    if AJ.get('system') != system: F('Z2', f'audit.json system {AJ.get("system")!r} != {system!r}')
                    cs = AJ.get('code_sha256')
                    if not (isinstance(cs, str) and HEX64.fullmatch(cs)): F('Z2', 'audit.json code_sha256 yok/gecersiz (denetim kodu kosuya baglanmamis)')
                    elif cs != g('auditor_code_sha256'): F('Z2', 'audit.json code_sha256 != kilitteki auditor_code_sha256 (kilitteki denetim kodu bu kosuyu uretmedi)')
                    chk = AJ.get('checks')
                    if not (isinstance(chk, dict) and chk and all(isinstance(c, dict) for c in chk.values())): F('Z2', 'audit.json checks sozluk degil/bos')
                    else:
                        for nm, c in chk.items():
                            if c.get('pass_') is not True: F('Z2', f'audit.json kontrol {nm!r} pass_ true degil')
                        if AJ.get('n_checks') != len(chk): F('Z2', f'audit.json n_checks {AJ.get("n_checks")!r} != kontrol sayisi {len(chk)}')
                        if g('audit_n_checks') != len(chk): F('Z2', f'kilit audit_n_checks {g("audit_n_checks")} != audit.json kontrol sayisi {len(chk)}')
                    if g('audit_verdict') != ('PASS' if AJ.get('pass_') is True else 'FAIL'): F('Z2', f'kilit audit_verdict {g("audit_verdict")!r} audit.json pass_ ile celisiyor')
                    if AJ.get('failed_checks') != g('audit_failed'): F('Z2', f'kilit audit_failed {g("audit_failed")!r} != audit.json failed_checks {AJ.get("failed_checks")!r}')
                    if AJ.get('n_checks') != g('audit_n_checks'): F('Z2', f'kilit audit_n_checks {g("audit_n_checks")!r} != audit.json n_checks {AJ.get("n_checks")!r}')
                    if not (isinstance(AJ.get('warnings'), list) and AJ['warnings'] == g('audit_warnings')): F('Z2', f'kilit audit_warnings != audit.json warnings ({AJ.get("warnings")!r})')
                    rows = AJ.get('rows')               # N-5: audit.json bolme toplamlari == rows_total
                    if not (isinstance(rows, dict) and rows and all(isinstance(v, int) and not isinstance(v, bool) for v in rows.values())): F('Z2', 'audit.json rows sozluk degil/gecersiz')
                    else:
                        tot = {f'S-{st}': sum(v for k, v in rows.items() if k.endswith('/' + st)) for st in 'ab'}
                        if tot != g('rows_total'): F('Z2', f'audit.json rows bolme toplamlari {tot!r} != kilit rows_total {g("rows_total")!r}')
                except Exception as ex: F('Z2', f'audit.json okunamadi/gecersiz {ex!r}'); AJ = None
            # B-1: denetimin okudugu baytlara bag (audit_access_log.jsonl 'audit-read' girdileri == kilit files == disk)
            if have('audit_access_log.jsonl'):
                try:
                    want = ('strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl'); gd_n = os.path.normcase(os.path.abspath(gd)); seen = {}
                    with open(os.path.join(gd, 'audit_access_log.jsonl'), encoding='utf-8') as fh:
                        for ln, line in enumerate(fh, 1):
                            if not line.strip(): continue
                            e = json.loads(line)
                            if not isinstance(e, dict): raise ValueError(f'satir {ln} sozluk degil')
                            if e.get('role') != 'audit-read': continue
                            pth = e.get('path')
                            if not isinstance(pth, str) or not pth: F('Z2', f'audit_access_log satir {ln}: audit-read yolu gecersiz'); continue
                            cands = [pth] if os.path.isabs(pth) or re.match(r'[A-Za-z]:', pth) else [os.path.join(root, pth), P(pth)]
                            hit = next((c for c in cands if c and os.path.normcase(os.path.dirname(os.path.abspath(c))) == gd_n), None)
                            if hit is None: continue                       # koşu klasorune cozulmeyen audit-read girdisi bu kuralin konusu degil
                            seen.setdefault(os.path.basename(hit), set()).add(e.get('sha256'))
                    if set(seen) != set(want): F('Z2', f'audit_access_log audit-read girdileri tam {list(want)} degil: fazla={sorted(set(seen) - set(want))} eksik={sorted(set(want) - set(seen))}')
                    for nm, hs in sorted(seen.items()):
                        if len(hs) != 1: F('Z2', f'audit_access_log {nm} icin celisen yinelenen SHA girdileri: {sorted(map(str, hs))}'); continue
                        h = next(iter(hs))
                        if not (isinstance(h, str) and HEX64.fullmatch(h)): F('Z2', f'audit_access_log {nm} SHA gecersiz'); continue
                        if nm in files and h != files[nm]: F('Z2', f'denetimin okudugu {nm} SHA != kilit files (denetimden sonra degismis)')
                        if nm in ondisk and h != sha_of(os.path.join(gd, nm)): F('Z2', f'denetimin okudugu {nm} SHA != diskteki (denetimden sonra degismis)')
                except Exception as ex: F('Z2', f'audit_access_log.jsonl okunamadi/gecersiz {ex!r}')
            # ---- Z3 uretim (report.json, manifest.json kod/kart baglari)
            RJ = MJ = None
            if g('rows_total') != ZB_ROWS[system]: F('Z3', f'kilitte rows_total {g("rows_total")!r} != kart §6 {ZB_ROWS[system]!r}')
            if have('report.json'):
                try:
                    RJ = load_json(os.path.join(gd, 'report.json'))
                    if not isinstance(RJ, dict): raise ValueError('sozluk degil')
                    if RJ.get('card_sha256') != ZB_CARD_DEF_SHA: F('Z3', 'report.json card_sha256 != tanim karti pini')
                    if RJ.get('system') != system: F('Z3', f'report.json system {RJ.get("system")!r} != {system!r}')
                    if RJ.get('groups_spec') != 'all': F('Z3', f'report.json groups_spec {str(RJ.get("groups_spec"))[:40]!r} (all olmali)')
                    if RJ.get('rows_total') != ZB_ROWS[system]: F('Z3', f'report.json rows_total {RJ.get("rows_total")!r} != kart §6 {ZB_ROWS[system]!r}')
                    if RJ.get('rows_total') != g('rows_total'): F('Z3', f'report.json rows_total != kilit rows_total ({g("rows_total")!r})')
                    if RJ.get('k4') != g('k4'): F('Z3', 'report.json k4 != kilit k4')
                    if AJ is not None:                  # N-5: report k4 == audit.json train_only.cuts (bagimsiz yeniden hesap)
                        tc = ((AJ.get('train_only') or {}).get('cuts') if isinstance(AJ.get('train_only'), dict) else None)
                        k4r = RJ.get('k4') if isinstance(RJ.get('k4'), dict) else {}
                        if not isinstance(tc, dict): F('Z3', 'audit.json train_only.cuts yok')
                        elif {'n': k4r.get('n'), 'q1_hex': k4r.get('q1_hex'), 'q2_hex': k4r.get('q2_hex'), 'numpy': k4r.get('numpy_version')} != {k: tc.get(k) for k in ('n', 'q1_hex', 'q2_hex', 'numpy')}:
                            F('Z3', 'report.json k4 (n, q1_hex, q2_hex, numpy_version) != audit.json train_only.cuts')
                except Exception as ex: F('Z3', f'report.json okunamadi/gecersiz {ex!r}'); RJ = None
            if have('manifest.json'):
                try:
                    MJ = load_json(os.path.join(gd, 'manifest.json'))
                    if not isinstance(MJ, dict): raise ValueError('sozluk degil')
                    mc = MJ.get('code_sha256')
                    if not (isinstance(mc, str) and HEX64.fullmatch(mc)): F('Z3', 'manifest.json code_sha256 yok/gecersiz')
                    elif mc != g('producer_code_sha256'): F('Z3', 'manifest.json code_sha256 != kilitteki producer_code_sha256 (P-3)')
                    if MJ.get('card_sha256') != ZB_CARD_DEF_SHA: F('Z3', 'manifest.json card_sha256 != tanim karti pini')
                    if MJ.get('system') != system: F('Z3', f'manifest.json system {MJ.get("system")!r} != {system!r}')
                    if MJ.get('groups_spec') != 'all': F('Z3', f'manifest.json groups_spec {str(MJ.get("groups_spec"))[:40]!r} (all olmali)')
                    if 'code_file' in MJ and MJ['code_file'] != ZB_PRODUCER: F('Z3', f'manifest.json code_file {MJ["code_file"]!r} != {ZB_PRODUCER}')
                except Exception as ex: F('Z3', f'manifest.json okunamadi/gecersiz {ex!r}'); MJ = None
            # ---- Z4 manifest
            if MJ is not None:
                mf = MJ.get('files')
                if not (isinstance(mf, dict) and mf): F('Z4', 'manifest.files sozluk degil/bos')
                else:
                    for need in ZB_MANIFEST_FILES:
                        if need not in mf: F('Z4', f'manifest.files {need} icermiyor')
                    if set(mf) != set(ZB_MANIFEST_FILES): F('Z4', f'manifest.files tam 3 uretici dosyasi degil: fazla={sorted(set(mf) - set(ZB_MANIFEST_FILES))} eksik={sorted(set(ZB_MANIFEST_FILES) - set(mf))}')
                    for name, h in mf.items():
                        if name not in ZB_FILES or name == 'manifest.json': F('Z4', f'manifest.files beklenmeyen girdi: {name}'); continue
                        if not (isinstance(h, str) and HEX64.fullmatch(h)): F('Z4', f'manifest.files {name} SHA gecersiz'); continue
                        if name not in ondisk: F('Z4', f'manifest.files dosyasi diskte yok: {name}')
                        elif sha_of(os.path.join(gd, name)) != h: F('Z4', f'manifest.files SHA diskle uyusmuyor: {name}')
                        if files.get(name) != h: F('Z4', f'manifest.files SHA != kilit files: {name}')
                if MJ.get('points_files') != g('points_files'): F('Z4', 'manifest.points_files != kilit points_files')
                if MJ.get('constants_sha256') != g('constants_sha256'): F('Z4', 'manifest.constants_sha256 != kilit constants_sha256')
                if MJ.get('locks') != g('lock_files'): F('Z4', 'manifest.locks != kilit lock_files')
                for sect in ('source_files', 'graph_record_files'):
                    if sect in MJ and not (isinstance(MJ[sect], dict) and all(isinstance(v, str) and HEX64.fullmatch(v) for v in MJ[sect].values())): F('Z4', f'manifest.{sect} gecersiz')
            # ---- Z5 kayitli SHA'lar
            def disk_eq(label, rel, want):
                fp = P(rel)
                if fp is None: F('Z5', f'{label} yolu gecersiz: {rel!r}'); return None
                if not os.path.isfile(fp): F('Z5', f'{label} dosyasi diskte yok: {rel}'); return None
                h = sha_of(fp)
                if h != want: F('Z5', f'{label} SHA diskle uyusmuyor: {rel}')
                return fp
            for rel, h in g('points_files').items(): disk_eq('points_files', rel, h)
            rootp = P(S['root_lock'])
            if rootp and os.path.isfile(rootp):
                try:
                    shas = (load_json(rootp) or {}).get('sha256')
                    if not isinstance(shas, dict): F('Z5', 'ana kilitte sha256 sozlugu yok')
                    else:
                        for rel, h in g('points_files').items():
                            if shas.get(rel) != h: F('Z5', f'points_files SHA ana kilitteki degerle ayni degil: {rel}')
                except Exception as ex: F('Z5', f'ana kilit okunamadi {ex!r}')
            disk_eq('constants', g('constants_file'), g('constants_sha256'))
            sbp = P(S['sb_lock'])
            if sbp and os.path.isfile(sbp):
                try:
                    sbf = (load_json(sbp) or {}).get('static_b_files')
                    if not (isinstance(sbf, dict) and isinstance(sbf.get('constants.json'), str)): F('Z5', 'Sb kilidinde static_b_files[constants.json] yok')
                    elif sbf['constants.json'] != g('constants_sha256'): F('Z5', 'constants_sha256 != Sb kilidindeki static_b_files[constants.json]')
                except Exception as ex: F('Z5', f'Sb kilidi okunamadi {ex!r}')
            for rel, h in g('lock_files').items(): disk_eq('lock_files', rel, h)
            disk_eq('plan', g('plan_file'), g('plan_sha256'))
            disk_eq('card', g('card_file'), g('card_sha256'))
            disk_eq('card_def', g('card_def_file'), g('card_def_sha256'))
            disk_eq('codetest', g('codetest_file'), g('codetest_sha256'))
            disk_eq('selftest', g('selftest_file'), g('selftest_sha256'))
            disk_eq('summary_writer', g('summary_writer_file'), g('summary_writer_sha256'))
            want_ct = f'runs/strata_codetest_{g("producer_code_sha256")[:8]}/report.json'
            if g('codetest_report_file') != want_ct: F('Z5', f'codetest_report_file {g("codetest_report_file")!r} != {want_ct}')
            cfp = disk_eq('codetest_report', g('codetest_report_file'), g('codetest_report_sha256'))
            if cfp:
                try:
                    CT = load_json(cfp)
                    if not isinstance(CT, dict): raise ValueError('sozluk degil')
                    if CT.get('all_pass') is not True: F('Z5', 'kod sinamasi raporu all_pass true degil')
                    cts = [x for x in (CT.get('code_sha256'), (CT.get('code') or {}).get('sha256') if isinstance(CT.get('code'), dict) else None) if x is not None]
                    if not cts: F('Z5', 'kod sinamasi raporunda kod SHA yok (code.sha256 / code_sha256)')
                    elif any(c != g('producer_code_sha256') for c in cts): F('Z5', 'kod sinamasi raporu kod SHA != kilitteki producer_code_sha256')
                    if CT.get('test_code_sha256') != g('codetest_sha256'): F('Z5', 'kod sinamasi raporundaki test_code_sha256 yok/!= kilitteki codetest_sha256 (rapor kilitli sinama koduyla uretilmemis)')
                except Exception as ex: F('Z5', f'kod sinamasi raporu okunamadi/gecersiz {ex!r}')
            # ---- Z6 ozet
            sp = P(g('summary_file')); SJ = None
            if sp is None or not os.path.isfile(sp): F('Z6', f'ozet dosyasi diskte yok: {g("summary_file")}')
            else:
                if sha_of(sp) != g('summary_sha256'): F('Z6', f'ozet SHA diskle/kilitle uyusmuyor: {g("summary_file")}')
                try:
                    SJ = load_json(sp)
                    if not isinstance(SJ, dict): raise ValueError('sozluk degil')
                except Exception as ex: F('Z6', f'ozet okunamadi/gecersiz {ex!r}'); SJ = None
            if SJ is not None:
                if set(SJ) != set(ZB_SUMMARY_KEYS): F('Z6', f'ozet anahtar kumesi tam degil: fazla={sorted(set(SJ) - set(ZB_SUMMARY_KEYS))} eksik={sorted(set(ZB_SUMMARY_KEYS) - set(SJ))}')
                sg = SJ.get
                if sg('schema') != ZB_SUMMARY_SCHEMA: F('Z6', f'ozet schema {sg("schema")!r} != {ZB_SUMMARY_SCHEMA!r}')
                if sg('system') != system: F('Z6', f'ozet system {sg("system")!r} != {system!r}')
                if sg('source_v8') != g('source_v8'): F('Z6', f'ozet source_v8 {sg("source_v8")!r} != kilit {g("source_v8")!r}')
                if sg('card_def_file') != ZB_CARD_DEF: F('Z6', f'ozet card_def_file {sg("card_def_file")!r} != {ZB_CARD_DEF}')
                if sg('card_def_sha256') != ZB_CARD_DEF_SHA: F('Z6', 'ozet card_def_sha256 != tanim karti pini')
                if sg('annex_file') != ZB_CARD_RUN: F('Z6', f'ozet annex_file {sg("annex_file")!r} != {ZB_CARD_RUN}')
                if sg('annex_sha256') != g('card_sha256'): F('Z6', 'ozet annex_sha256 != kilit card_sha256')
                if sg('strata') != ZB_STRATA: F('Z6', 'ozet strata sabit sozlukle ayni degil')
                if sg('run_dir') != folder: F('Z6', f'ozet run_dir {sg("run_dir")!r} != {folder}')
                if sg('run_files') != files: F('Z6', 'ozet run_files != kilit files')
                if sg('audit_verdict') != 'PASS': F('Z6', f'ozet audit_verdict {sg("audit_verdict")!r} (PASS olmali)')
                if sg('audit_n_checks') != g('audit_n_checks') or isinstance(sg('audit_n_checks'), bool): F('Z6', f'ozet audit_n_checks {sg("audit_n_checks")!r} != kilit {g("audit_n_checks")!r}')
                if sg('val_note') != ZB_VAL_NOTE: F('Z6', 'ozet val_note sabit metinle ayni degil')
                if sg('writer_file') != ZB_SUMMARY_WRITER: F('Z6', f'ozet writer_file {sg("writer_file")!r} != {ZB_SUMMARY_WRITER}')
                if sg('writer_sha256') != g('summary_writer_sha256'): F('Z6', 'ozet writer_sha256 != kilit summary_writer_sha256')
                if SJ.get('k4') != g('k4'): F('Z6', 'ozet k4 != kilit k4')
                if RJ is None: F('Z6', 'report.json okunamadigindan ozet k4/counts/counts_l3/rows_total ile karsilastirilamadi')
                else:
                    for k in ('k4', 'counts', 'counts_l3', 'rows_total'):
                        if k not in RJ: F('Z6', f'report.json {k} yok')
                        elif SJ.get(k) != RJ[k]: F('Z6', f'ozet {k} != report.json {k}')
            # ---- Z7 kod kaymasi (yalniz uyari)
            for key, rel in (('producer_code_sha256', g('producer_code_file')), ('auditor_code_sha256', g('auditor_code_file')), ('writer_sha256', g('writer')), ('summary_writer_sha256', g('summary_writer_file'))):
                fp = P(rel)
                if fp is None or not os.path.isfile(fp): warns.append(f'{tag}: [Z7] {rel} diskte yok, {key} dogrulanamadi')
                elif sha_of(fp) != g(key): warns.append(f'{tag}: [Z7] {key} ({g(key)[:12]}...) != disktaki {rel} ({sha_of(fp)[:12]}...): kod kilitten sonra DEGISMIS (kilit kosuya bagli kalir)')
            out(f'{"FAIL" if len(bad) > b0 else "PASS"}  {tag}')
    for w in warns: out('WARN  ' + w)
    for b in bad: out('FAIL  ' + b)
    out(f'verify_lock_z1[Z1b]: {n_locks} kilit dogrulandi, {len(bad)} hata, {len(warns)} uyari')
    return not bad, warns


PACKAGES = ('Z1a', 'Z1c', 'Z1b')


def parse_require(tokens):
    """--require belirteclerini {(paket, sistem)} kumesine cevirir. Belirtec bicimleri:
         ieee14 | ieee39        -> Z1a (GERIYE UYUMLU: eski cagrilar degismedi)
         Z1a:ieee14, Z1c:ieee39, Z1b:ieee14 -> o paketin o sistemi
         Z1a | Z1c | Z1b        -> o paketin iki sistemi
    """
    out = set()
    for t in tokens:
        t = t.strip()
        if not t: continue
        if t in SYSTEMS: out.add(('Z1a', t))
        elif t in PACKAGES: out.update((t, s) for s in SYSTEMS)
        elif ':' in t and t.split(':', 1)[0] in PACKAGES and t.split(':', 1)[1] in SYSTEMS: out.add((t.split(':', 1)[0], t.split(':', 1)[1]))
        else: raise ValueError(f'gecersiz --require belirteci: {t!r} (ieee14|ieee39|Z1a|Z1c|Z1b|<paket>:<sistem>)')
    return out


def verify(root, runs, require, out=print, packages=PACKAGES):
    """Secilen paketlerin kilitlerini dogrular. require: belirtec iterable'i (bkz. parse_require). Doner (ok, uyarilar)."""
    req = parse_require(require)
    if any(p not in packages for p, _ in req): raise ValueError(f'--require, --package ile secilmeyen bir paketi istiyor: {sorted(p for p, _ in req if p not in packages)}')
    oks, warns = [], []
    for pkg, fn in (('Z1a', verify_z1a), ('Z1c', verify_z1c), ('Z1b', verify_z1b)):
        if pkg not in packages: continue
        ok, w = fn(root, runs, tuple(s for p, s in req if p == pkg), out); oks.append(ok); warns += w
    return all(oks), warns


# ------------------------------------------------------------ oz sinama (sentetik kilit; yazicinin YAYIMLANMIS semasina gore, KEYS tablosundan uretilir)
def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f: f.write(data if isinstance(data, bytes) else json.dumps(data, indent=1).encode())


def _edit(path, fn):
    J = load_json(path); fn(J)
    with open(path, 'w', encoding='utf-8') as f: json.dump(J, f, indent=1, ensure_ascii=False)


V8 = dict(ieee14=None, ieee39='abcd1234')
WRITER = 'generator/write_lock_z1.py'
PLAN = 'plan_taslak/Z1_PLAN.md'


def lock_name(system, v8=None):
    return 'analiz_kumesi_kilidi_ieee14_ek_Z1a.json' if system == 'ieee14' else f'analiz_kumesi_kilidi_ieee39_ek_Z1a_{v8 or V8[system]}.json'


def build_synth(base):
    """Sentetik depo koku: kodlar, kaynak/kilit dosyalari, plan, kart, her sistem icin 5 dosyali sizinti klasoru ve _ek_Z1a kilidi."""
    for n, c in ((EXPORTER_CODE, b'# sentetik exporter\n'), (AUDITOR_CODE, b'# sentetik auditor\n'), (WRITER, b'# sentetik writer\n'), (PLAN, b'plan\n')): _write(os.path.join(base, n), c)
    for system in SYSTEMS:
        v8 = V8[system]
        src = {f'on_kayit/split_assignment_{system}.json': b'{"s": 1}'}
        src[f'runs/ieee39_static_a_{v8}/points.json' if system == 'ieee39' else 'runs/full_v1/points.json'] = b'{"p": 1}'
        lks = {f'on_kayit/analiz_kumesi_kilidi_{system}.json': b'{"k": 1}', f'on_kayit/analiz_kumesi_kilidi_{system}_ek_Sa.json': b'{"k": 2}'}
        for p, c in {**src, **lks}.items(): _write(os.path.join(base, p), c)
        card = f'on_kayit/Z1_KARTI_{system}.md'; _write(os.path.join(base, card), f'kart {system}\n'.encode())
        gd = os.path.join(base, 'runs', f'{system}_leakage_v1')
        sha = lambda p: sha_of(os.path.join(base, p))
        _write(os.path.join(gd, 'access_log.jsonl'), b'{"path": "x", "role": "stat"}\n')
        _write(os.path.join(gd, 'report.json'), dict(all_pass=True, schema='leakage_audit/1', system=system, subset_run=False, groups_spec='all'))
        _write(os.path.join(gd, 'manifest.json'), dict(
            schema='leakage_audit/1', system=system, groups_spec='all', code=dict(file=EXPORTER_CODE, sha256=sha(EXPORTER_CODE)),
            files={n: sha_of(os.path.join(gd, n)) for n in ('report.json', 'access_log.jsonl')}, access_log_sha256=sha_of(os.path.join(gd, 'access_log.jsonl')),
            source_files={p: sha(p) for p in src}, lock_files={p: sha(p) for p in lks}))
        _write(os.path.join(gd, 'audit.json'), dict(
            tool='audit_leakage', code_sha256=sha(AUDITOR_CODE), system=system, verdict='PASS', failed=[], unverified=[],
            checks=[dict(id=i, name=f'c{i}', status='PASS', recomputed=(dict(decision_rule=dict(applied=True, alpha=0.01, split_pass=dict(val=True, cal=True))) if i == 2 else {})) for i in range(1, 6)]))
        _write(os.path.join(gd, 'audit_access_log.jsonl'), b'{"path": "runs/x", "role": "audit-read"}\n')
        files = {n: sha_of(os.path.join(gd, n)) for n in FOLDER_FILES}
        K = KEYS
        J = {K['locked_at']: '2026-11-12 12:00:00', K['scope']: 'sentetik kapsam', K['package']: 'Z1a', K['system']: system, K['source_v8']: v8,
             K['folder']: f'runs/{system}_leakage_v1', K['files']: files, K['n_files']: len(files),
             K['exporter_code_file']: EXPORTER_CODE, K['exporter_code_sha']: sha(EXPORTER_CODE), K['exporter_match']: True,
             K['auditor_code_file']: AUDITOR_CODE, K['auditor_code_sha']: sha(AUDITOR_CODE),
             K['a_verdict']: 'PASS', K['a_failed']: [], K['a_unverified']: [], K['a_n_checks']: 5,
             K['c2_applied']: True, K['c2_alpha']: 0.01, K['c2_split_pass']: dict(val=True, cal=True), K['groups_spec']: 'all',
             K['source_files']: {p: sha(p) for p in src}, K['n_source_files']: len(src), K['lock_files']: {p: sha(p) for p in lks}, K['n_lock_files']: len(lks),
             K['gate']: 'sentetik gate metni', K['decisions']: 'sentetik kararlar', K['open_items']: [],
             K['plan']: PLAN, K['plan_sha']: sha(PLAN), K['card']: card, K['card_sha']: sha(card),
             K['writer']: WRITER, K['writer_sha']: sha(WRITER)}
        _write(os.path.join(base, 'on_kayit', lock_name(system)), J)
    return base


def _cases_z1a(work):
    res = []
    K = KEYS
    def run(base, require=()):
        lines = []; ok, warns = verify(base, os.path.join(base, 'runs'), require, out=lines.append, packages=('Z1a',)); return ok, warns, lines
    base0 = os.path.join(work, 'base'); build_synth(base0)
    lockp = lambda b, sy='ieee14': os.path.join(b, 'on_kayit', lock_name(sy))
    gdp = lambda b, sy='ieee14': os.path.join(b, 'runs', f'{sy}_leakage_v1')
    def refresh(b, sy='ieee14', manifest=False):
        """Kilitteki klasor SHA'larini (ve istenirse manifest.files'i) diskten yeniden hesapla: yalniz hedef kurali denemek icin."""
        gd = gdp(b, sy)
        if manifest: _edit(os.path.join(gd, 'manifest.json'), lambda J: J['files'].update({n: sha_of(os.path.join(gd, n)) for n in J['files']}))
        _edit(lockp(b, sy), lambda J: J[K['files']].update({n: sha_of(os.path.join(gd, n)) for n in FOLDER_FILES}))
    def edit_in(name, fn, sy='ieee14', manifest=False):
        def f(b): _edit(os.path.join(gdp(b, sy), name), fn); refresh(b, sy, manifest)
        return f
    def lk(fn, sy='ieee14'): return lambda b: _edit(lockp(b, sy), fn)
    def setk(name, val, sy='ieee14'): return lk(lambda J: J.__setitem__(K[name], val), sy)
    ok, warns, lines = run(base0, ('ieee14', 'ieee39')); res.append(('dogru kilit: iki sistem PASS, uyari yok', ok and not warns and sum(l.startswith('PASS') for l in lines) == 2))
    res.append(('ieee14 dogru kilidinde source_v8 null', load_json(lockp(base0))[K['source_v8']] is None))
    def mut(name, fn, code, expect=None, sy='ieee14', expect_ok=False, expect_warn=None):
        b = os.path.join(work, 'm_' + name); shutil.copytree(base0, b); fn(b); ok_, warns_, lines_ = run(b, (sy,))
        fl = [l for l in lines_ if l.startswith('FAIL  ')]
        good = (ok_ == expect_ok) and (code is None or any(f'[{code}]' in l and (expect is None or expect in l) for l in fl)) and (expect_warn is None or any(expect_warn in w for w in warns_))
        res.append((f'bozulma {name}: ' + ('PASS beklenir' if expect_ok else f'FAIL beklenir [{code}]') + ('' if expect_warn is None else f'; uyari {expect_warn}'), good))
    # K1
    mut('tampered_folder_file', lambda b: open(os.path.join(gdp(b), 'access_log.jsonl'), 'ab').write(b'x'), 'K1', 'SHA uyusmuyor: access_log.jsonl')
    mut('extra_file', lambda b: open(os.path.join(gdp(b), 'ekstra.txt'), 'w').write('x'), 'K1', 'fazladan')
    mut('missing_file', lambda b: os.remove(os.path.join(gdp(b), 'audit_access_log.jsonl')), 'K1', 'eksik dosya')
    mut('subfolder', lambda b: os.makedirs(os.path.join(gdp(b), 'alt')), 'K1', 'alt klasor')
    mut('lock_files_set_not_five', lk(lambda J: J[K['files']].pop('audit_access_log.jsonl')), 'K1', 'tam 5 dosya')
    mut('dir_wrong_name', setk('folder', 'runs/ieee14_leakage_v2'), 'K1', 'dir')
    mut('n_files_wrong', setk('n_files', 4), 'K1', 'n_files')
    # K2: audit.json
    mut('verdict_pass_partial', edit_in('audit.json', lambda J: J.__setitem__('verdict', 'PASS_PARTIAL')), 'K2', 'PASS_PARTIAL')
    mut('unverified_nonempty', edit_in('audit.json', lambda J: J.__setitem__('unverified', ['check3: x'])), 'K2', 'unverified')
    mut('failed_nonempty', edit_in('audit.json', lambda J: J.__setitem__('failed', ['check1_x'])), 'K2', 'failed')
    mut('auditor_code_sha_mismatch', setk('auditor_code_sha', '1' * 64), 'K2', 'auditor SHA')
    mut('audit_json_code_sha_differs', edit_in('audit.json', lambda J: J.__setitem__('code_sha256', '2' * 64)), 'K2', 'code_sha256')
    mut('decision_rule_not_applied', edit_in('audit.json', lambda J: J['checks'][1]['recomputed']['decision_rule'].__setitem__('applied', False)), 'K2', 'uygulanmamis')
    mut('decision_rule_alpha_005', edit_in('audit.json', lambda J: J['checks'][1]['recomputed']['decision_rule'].__setitem__('alpha', 0.05)), 'K2', 'alpha')
    mut('decision_rule_missing', edit_in('audit.json', lambda J: J['checks'][1]['recomputed'].pop('decision_rule')), 'K2', 'decision_rule yok')
    mut('check_status_not_pass', edit_in('audit.json', lambda J: J['checks'][2].__setitem__('status', 'UNVERIFIED')), 'K2', 'durumu')
    # K2: kilit ozet alanlari audit.json ile celisir (audit.json PASS ve gecerli; yalniz kilit alani degisir)
    mut('summary_verdict_disagrees', setk('a_verdict', 'PASS_PARTIAL'), 'K2', 'audit_verdict')
    mut('summary_failed_disagrees', setk('a_failed', ['check1_x']), 'K2', 'audit_failed')
    mut('summary_unverified_disagrees', setk('a_unverified', ['check3: x']), 'K2', 'audit_unverified')
    mut('summary_n_checks_disagrees', setk('a_n_checks', 4), 'K2', 'audit_n_checks')
    mut('summary_c2_alpha_disagrees', setk('c2_alpha', 0.05), 'K2', 'check2_alpha')
    mut('summary_c2_alpha_disagrees_valid_looking', edit_in('audit.json', lambda J: J['checks'][1]['recomputed']['decision_rule'].__setitem__('alpha', 0.010000001)), 'K2', 'alpha')
    mut('summary_c2_split_pass_disagrees', setk('c2_split_pass', dict(val=True)), 'K2', 'check2_split_pass')
    mut('summary_c2_split_pass_false', setk('c2_split_pass', dict(val=True, cal=False)), 'K2', 'check2_split_pass')
    mut('summary_groups_spec_not_all', setk('groups_spec', 'train'), 'K2', 'groups_spec')
    def audit_json_failed_lock_consistent(b):     # audit.json VE kilit ayni sekilde bozuk: yine de reddedilmeli (K2 kendi basina)
        edit_in('audit.json', lambda J: J.__setitem__('verdict', 'FAIL'))(b); _edit(lockp(b), lambda J: J.__setitem__(K['a_verdict'], 'FAIL'))
    mut('audit_and_lock_both_fail_consistently', audit_json_failed_lock_consistent, 'K2', 'PASS olmali')
    # K3
    mut('report_all_pass_false', edit_in('report.json', lambda J: J.__setitem__('all_pass', False), manifest=True), 'K3', 'all_pass')
    mut('report_subset_run', edit_in('report.json', lambda J: J.__setitem__('subset_run', True), manifest=True), 'K3', 'subset_run')
    mut('report_groups_spec_differs', edit_in('report.json', lambda J: J.__setitem__('groups_spec', 'train'), manifest=True), 'K3', 'groups_spec')
    mut('manifest_code_sha_differs', edit_in('manifest.json', lambda J: J['code'].__setitem__('sha256', '3' * 64)), 'K3', 'exporter SHA')
    mut('exporter_code_sha_lock_differs', setk('exporter_code_sha', '4' * 64), 'K3', 'exporter SHA')
    # K4
    mut('manifest_files_sha_wrong', edit_in('manifest.json', lambda J: J['files'].__setitem__('report.json', '5' * 64)), 'K4', 'manifest.files SHA')
    mut('manifest_files_missing_report', edit_in('manifest.json', lambda J: J['files'].pop('report.json')), 'K4', 'report.json icermiyor')
    mut('manifest_source_sha_wrong', edit_in('manifest.json', lambda J: J['source_files'].__setitem__(next(iter(J['source_files'])), '6' * 64)), 'K4', 'manifest.source_files SHA')
    mut('manifest_lock_sha_wrong', edit_in('manifest.json', lambda J: J['lock_files'].__setitem__(next(iter(J['lock_files'])), '7' * 64)), 'K4', 'manifest.lock_files SHA')
    mut('manifest_groups_spec_differs', edit_in('manifest.json', lambda J: J.__setitem__('groups_spec', 'train')), 'K4', 'groups_spec')
    # K5
    mut('wrong_source_sha', lk(lambda J: J[K['source_files']].__setitem__(next(iter(J[K['source_files']])), '8' * 64)), 'K5', 'source_files SHA')
    mut('wrong_lock_sha', lk(lambda J: J[K['lock_files']].__setitem__(next(iter(J[K['lock_files']])), '9' * 64)), 'K5', 'lock_files SHA')
    mut('source_file_tampered_on_disk', lambda b: open(os.path.join(b, 'runs', 'full_v1', 'points.json'), 'ab').write(b' '), 'K5', 'source_files SHA')
    mut('wrong_plan_sha', setk('plan_sha', 'a' * 64), 'K5', 'plan SHA')
    mut('tampered_card', lambda b: open(os.path.join(b, 'on_kayit', 'Z1_KARTI_ieee14.md'), 'ab').write(b'x'), 'K5', 'card SHA')
    def card_outside(b):
        shutil.copy(os.path.join(b, 'on_kayit', 'Z1_KARTI_ieee14.md'), os.path.join(b, 'plan_taslak', 'kart.md'))
        _edit(lockp(b), lambda J: J.__setitem__(K['card'], 'plan_taslak/kart.md'))
    mut('card_outside_on_kayit', card_outside, 'K5', 'on_kayit/ altinda degil')
    mut('card_path_traversal', setk('card', 'on_kayit/../plan_taslak/Z1_PLAN.md'), 'K5', 'card_file yolu gecersiz')
    mut('n_source_files_wrong', setk('n_source_files', 99), 'K5', 'n_source_files')
    mut('n_lock_files_wrong', setk('n_lock_files', 99), 'K5', 'n_lock_files')
    # K6
    mut('wrong_system_in_filename', setk('system', 'ieee39'), 'K6', 'dosya adindaki sistem')
    mut('wrong_v8_filename', lambda b: os.rename(lockp(b, 'ieee39'), os.path.join(b, 'on_kayit', lock_name('ieee39', 'deadbeef'))), 'K6', 'son eki', sy='ieee39')
    mut('wrong_v8_in_lock', setk('source_v8', 'deadbeef', 'ieee39'), 'K6', 'son eki', sy='ieee39')
    mut('ieee39_v8_null', setk('source_v8', None, 'ieee39'), 'K6', '8 haneli hex', sy='ieee39')
    mut('ieee14_v8_not_null', setk('source_v8', '0411896d'), 'K6', 'null olmali')
    def v8_vs_source_path(b):          # dosya adi ve source_v8 ayni, ama source_files yolundaki v8 baska
        sy = 'ieee39'; old = f'runs/ieee39_static_a_{V8[sy]}/points.json'; new = 'runs/ieee39_static_a_deadbeef/points.json'
        _edit(lockp(b, sy), lambda J: J[K['source_files']].__setitem__(new, J[K['source_files']].pop(old)))
    mut('ieee39_v8_differs_from_source_files_path', v8_vs_source_path, 'K6', 'source_files icindeki', sy='ieee39')
    mut('bad_filename_format', lambda b: os.rename(lockp(b, 'ieee39'), os.path.join(b, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Z1a_XYZ.json')), 'K6', 'bicimi gecersiz', sy='ieee39')
    # K0
    for name, key in KEYS.items():
        mut(f'missing_key_{name}', lambda b, key=key: _edit(lockp(b), lambda J: J.pop(key)), 'K0', f'zorunlu anahtar yok: {key}')
    mut('empty_gate', setk('gate', ''), 'K0', 'gate')
    mut('empty_decisions_string', setk('decisions', ''), 'K0', 'decisions')
    mut('empty_decisions_list', setk('decisions', []), 'K0', 'decisions')
    mut('bad_hex_value', setk('writer_sha', 'zz'), 'K0', 'writer_sha256')
    mut('open_items_not_list', setk('open_items', 'x'), 'K0', 'open_items')
    mut('package_not_z1a', setk('package', 'Z1b'), 'K0', 'package')
    mut('locked_at_bad_format', setk('locked_at', '12.11.2026'), 'K0', 'locked_at')
    mut('exporter_file_wrong', setk('exporter_code_file', 'generator/other.py'), 'K0', 'exporter_code_file')
    mut('auditor_file_wrong', setk('auditor_code_file', 'generator/other.py'), 'K0', 'auditor_code_file')
    mut('exporter_match_false', setk('exporter_match', False), 'K0', 'exporter_code_current_sha_matches')
    mut('n_files_is_string', setk('n_files', '5'), 'K0', 'n_files')
    mut('open_items_nonempty_ok', setk('open_items', ['acik madde']), None, expect_ok=True)
    # K7: yalniz uyari
    mut('exporter_code_drift_warn_only', lambda b: open(os.path.join(b, EXPORTER_CODE), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='exporter_code_sha256')
    mut('auditor_code_drift_warn_only', lambda b: open(os.path.join(b, AUDITOR_CODE), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='auditor_code_sha256')
    mut('writer_drift_warn_only', lambda b: open(os.path.join(b, WRITER), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='writer_sha256')
    # --require
    d = os.path.join(work, 'm_nolock'); shutil.copytree(base0, d); os.remove(lockp(d, 'ieee39'))
    ok, warns, lines = run(d, ('ieee14', 'ieee39')); res.append(('--require ieee39 ve ieee39 kilidi yok: FAIL', not ok and any('ieee39' in l and '--require' in l for l in lines)))
    ok, warns, lines = run(d, ()); res.append(('--require yok: ieee39 yoklugu hata degil', ok and any('henuz yazilmadi' in l for l in lines)))
    res.append(('CLI main(--require ieee14,ieee39) kilit yokken cikis 1', main(['--root', d, '--require', 'ieee14,ieee39']) == 1))
    res.append(('CLI main(--require ieee14) kilit varken cikis 0', main(['--root', d, '--require', 'ieee14']) == 0))
    return res


SYN_CARD_DEF = b'sentetik tanim karti\n'


def build_synth_c(base, system):
    """Z1c sentetik depo koku (tek sistem): kodlar, 4 kilit, kaynak + graf kayit dosyalari, etiket klasoru (2*N_GROUPS npz + 6 sabit dosya), _ek_Z1c kilidi."""
    n = N_GROUPS; v8 = V8[system]; K = CKEYS
    for rel, c in ((LOC_EXPORTER, b'# sentetik localization_labels\n'), (LOC_AUDITOR, b'# sentetik audit_localization\n'), (WRITER, b'# sentetik writer\n'),
                   (PLAN, b'plan\n'), (CARD_DEF, SYN_CARD_DEF)): _write(os.path.join(base, rel), c)
    card = CARD_RUN; _write(os.path.join(base, card), b'sentetik kosu eki\n')
    sfx = '' if system == 'ieee14' else f'_{v8}'; s39 = '39' if system == 'ieee39' else ''
    lks = {f'on_kayit/analiz_kumesi_kilidi_{system}.json': b'{"k": 1}', f'on_kayit/analiz_kumesi_kilidi_{system}_ek_G{sfx}.json': b'{"k": 3}',
           f'on_kayit/analiz_kumesi_kilidi_{system}_ek_Sa{s39}{sfx}.json': b'{"k": 2}', f'on_kayit/analiz_kumesi_kilidi_{system}_ek_Sb{s39}{sfx}.json': b'{"k": 4}'}
    tag = (lambda st: f'ieee39_static_{st}_{v8}') if system == 'ieee39' else (lambda st: f'static_{st}_0411896d')
    src, grf = {}, {}
    for st in 'ab':
        for i in range(n):
            src[f'runs/{tag(st)}/records_g{i}.npz'] = f'src {st}{i}'.encode()
            grf[f'runs/{system}_graph_v1/graph_records_s{st}_g{i}.npz'] = f'grf {st}{i}'.encode()
    for p, c in {**lks, **src, **grf}.items(): _write(os.path.join(base, p), c)
    sha = lambda p: sha_of(os.path.join(base, p))
    gd = os.path.join(base, 'runs', f'{system}_localization_v1')
    for st in 'ab':
        for i in range(n): _write(os.path.join(gd, f'labels_loc_s{st}_g{i}.npz'), f'lab {st}{i}'.encode())
    _write(os.path.join(gd, 'schema.json'), dict(schema='localization_labels/1'))
    _write(os.path.join(gd, 'access_log.jsonl'), b'{"path": "x", "role": "export"}\n')
    tot = EXPECTED_ROWS[system]
    _write(os.path.join(gd, 'report.json'), dict(system=system, groups_spec='all', schema='localization_labels/1', epsilon=EPS_LOC, card_sha256=CARD_DEF_SHA,
                                                   rows_total={'S-a': tot['a'], 'S-b': tot['b']}, group_ids=list(range(n))))
    mfiles = {f: sha_of(os.path.join(gd, f)) for f in sorted(os.listdir(gd)) if f not in MANIFEST_EXCLUDED}
    _write(os.path.join(gd, 'manifest.json'), dict(
        schema='localization_labels/1', system=system, groups_spec='all', code_file=LOC_EXPORTER, code_sha256=sha(LOC_EXPORTER), card_file=CARD_DEF, card_sha256=CARD_DEF_SHA,
        epsilon=EPS_LOC, group_ids=list(range(n)), access_log_entries=3, files=mfiles,
        source_files={p: sha(p) for p in src}, graph_record_files={p: sha(p) for p in grf}, locks={p: sha(p) for p in lks}))
    rows = {}
    for st in 'ab':
        q = tot[st] // 4; rows.update({f'train/{st}': tot[st] - 3 * q, f'val/{st}': q, f'cal/{st}': q, f'test/{st}': q})
    nchk = 27
    _write(os.path.join(gd, 'audit.json'), dict(tool='audit_localization', system=system, loc_dir=f'{system}_localization_v1', synthetic=False, groups_spec='all',
                                                  checks={f'chk{i}': dict(pass_=True) for i in range(nchk)}, warnings=[], code_sha256=sha(LOC_AUDITOR), rows=rows,
                                                  pass_=True, n_checks=nchk, failed_checks=[]))
    _write(os.path.join(gd, 'audit_access_log.jsonl'), b'{"path": "runs/x", "role": "audit-read"}\n')
    files = {f: sha_of(os.path.join(gd, f)) for f in sorted(os.listdir(gd))}
    J = {K['locked_at']: '2026-11-12 12:00:00', K['scope']: 'sentetik kapsam', K['package']: 'Z1c', K['system']: system, K['source_v8']: v8,
         K['folder']: f'runs/{system}_localization_v1', K['files']: files, K['n_files']: len(files),
         K['exporter_code_file']: LOC_EXPORTER, K['exporter_code_sha']: sha(LOC_EXPORTER), K['exporter_match']: True,
         K['auditor_code_file']: LOC_AUDITOR, K['auditor_code_sha']: sha(LOC_AUDITOR),
         K['a_verdict']: 'PASS', K['a_failed']: [], K['a_unverified']: [], K['a_n_checks']: nchk, K['a_rows_total']: dict(tot), K['groups_spec']: 'all',
         K['source_files']: {p: sha(p) for p in src}, K['n_source_files']: len(src), K['lock_files']: {p: sha(p) for p in lks}, K['n_lock_files']: len(lks),
         K['graph_record_files']: {p: sha(p) for p in grf}, K['n_graph_record_files']: len(grf),
         K['gate']: 'sentetik gate metni', K['decisions']: 'sentetik kararlar', K['open_items']: [],
         K['plan']: PLAN, K['plan_sha']: sha(PLAN), K['card']: card, K['card_sha']: sha(card),
         K['card_def']: CARD_DEF, K['card_def_sha']: sha(CARD_DEF), K['writer']: WRITER, K['writer_sha']: sha(WRITER)}
    sname = 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json' if system == 'ieee14' else f'analiz_kumesi_kilidi_ieee39_ek_Z1c_{v8}.json'
    _write(os.path.join(base, 'on_kayit', sname), J)
    return base


def lock_name_c(system, v8=None):
    return 'analiz_kumesi_kilidi_ieee14_ek_Z1c.json' if system == 'ieee14' else f'analiz_kumesi_kilidi_ieee39_ek_Z1c_{v8 or V8[system]}.json'


def _cases_z1c(work):
    global N_GROUPS
    res = []; C = CKEYS
    bases = {sy: build_synth_c(os.path.join(work, 'c_' + sy), sy) for sy in SYSTEMS}
    lockp = lambda b, sy='ieee14': os.path.join(b, 'on_kayit', lock_name_c(sy))
    gdp = lambda b, sy='ieee14': os.path.join(b, 'runs', f'{sy}_localization_v1')
    def run(b, require=(), packages=('Z1c',)):
        lines = []; ok, warns = verify(b, os.path.join(b, 'runs'), require, out=lines.append, packages=packages); return ok, warns, lines
    for sy in SYSTEMS:
        ok, warns, lines = run(bases[sy], ('Z1c:' + sy,)); res.append((f'Z1c dogru kilit {sy}: PASS, uyari yok', ok and not warns and any(l.startswith('PASS') for l in lines)))
    res.append(('Z1c ieee14 dogru kilidinde source_v8 null', load_json(lockp(bases['ieee14']))[C['source_v8']] is None))
    def refresh(b, sy, manifest=False):
        gd = gdp(b, sy)
        if manifest: _edit(os.path.join(gd, 'manifest.json'), lambda J: J['files'].update({n: sha_of(os.path.join(gd, n)) for n in J['files']}))
        _edit(lockp(b, sy), lambda J: J[C['files']].update({n: sha_of(os.path.join(gd, n)) for n in J[C['files']] if os.path.isfile(os.path.join(gd, n))}))
    def edit_in(name, fn, sy='ieee14', manifest=False):
        def f(b): _edit(os.path.join(gdp(b, sy), name), fn); refresh(b, sy, manifest)
        return f
    def lk(fn, sy='ieee14'): return lambda b: _edit(lockp(b, sy), fn)
    def setk(name, val, sy='ieee14'): return lk(lambda J: J.__setitem__(C[name], val), sy)
    def mut(name, fn, code, expect=None, sy='ieee14', expect_ok=False, expect_warn=None):
        b = os.path.join(work, 'mc_' + name); shutil.copytree(bases[sy], b); fn(b); ok_, warns_, lines_ = run(b, ('Z1c:' + sy,))
        fl = [l for l in lines_ if l.startswith('FAIL  ')]
        good = (ok_ == expect_ok) and (code is None or any(f'[{code}]' in l and (expect is None or expect in l) for l in fl)) and (expect_warn is None or any(expect_warn in w for w in warns_))
        res.append((f'Z1c bozulma {name}: ' + ('PASS beklenir' if expect_ok else f'FAIL beklenir [{code}]') + ('' if expect_warn is None else f'; uyari {expect_warn}'), good))
    first = lambda dct: next(iter(dct))
    # K1 klasor
    mut('tampered_label_file', lambda b: open(os.path.join(gdp(b), 'labels_loc_sa_g0.npz'), 'ab').write(b'x'), 'K1', 'SHA uyusmuyor: labels_loc_sa_g0.npz')
    mut('tampered_schema', lambda b: open(os.path.join(gdp(b), 'schema.json'), 'ab').write(b' '), 'K1', 'SHA uyusmuyor: schema.json')
    mut('extra_file', lambda b: open(os.path.join(gdp(b), 'ekstra.txt'), 'w').write('x'), 'K1', 'fazladan')
    mut('missing_label_on_disk', lambda b: os.remove(os.path.join(gdp(b), 'labels_loc_sb_g3.npz')), 'K1', 'eksik dosya')
    mut('missing_audit_access_log', lambda b: os.remove(os.path.join(gdp(b), 'audit_access_log.jsonl')), 'K1', 'eksik dosya')
    mut('subfolder', lambda b: os.makedirs(os.path.join(gdp(b), 'alt')), 'K1', 'alt klasor')
    mut('n_files_wrong', setk('n_files', 7), 'K1', 'n_files')
    mut('dir_wrong', setk('folder', 'runs/ieee14_localization_v2'), 'K1', 'dir')
    mut('lock_files_lacks_schema', lk(lambda J: J[C['files']].pop('schema.json')), 'K1', 'fazladan')
    def label_short(b):
        os.remove(os.path.join(gdp(b), 'labels_loc_sa_g5.npz')); _edit(lockp(b), lambda J: J[C['files']].pop('labels_loc_sa_g5.npz'))
    mut('sa_label_count_short', label_short, 'K1', 'S-a etiket dosyasi sayisi')
    def label_sets_differ(b):
        os.rename(os.path.join(gdp(b), 'labels_loc_sb_g5.npz'), os.path.join(gdp(b), 'labels_loc_sb_g50.npz'))
        _edit(lockp(b), lambda J: J[C['files']].__setitem__('labels_loc_sb_g50.npz', J[C['files']].pop('labels_loc_sb_g5.npz')))
    mut('sa_sb_group_sets_differ', label_sets_differ, 'K1', 'grup kumeleri')
    def bad_name(b):
        os.rename(os.path.join(gdp(b), 'labels_loc_sb_g5.npz'), os.path.join(gdp(b), 'labels_loc_sc_g5.npz'))
        _edit(lockp(b), lambda J: J[C['files']].__setitem__('labels_loc_sc_g5.npz', J[C['files']].pop('labels_loc_sb_g5.npz')))
    mut('unexpected_file_name', bad_name, 'K1', 'beklenmeyen dosya adi')
    # K2 denetim
    mut('audit_pass_false', edit_in('audit.json', lambda J: J.__setitem__('pass_', False)), 'K2', 'pass_ true degil')
    mut('audit_synthetic_true', edit_in('audit.json', lambda J: J.__setitem__('synthetic', True)), 'K2', 'synthetic')
    mut('audit_groups_spec_subset', edit_in('audit.json', lambda J: J.__setitem__('groups_spec', [1, 2, 3])), 'K2', 'groups_spec')
    mut('audit_failed_checks_nonempty', edit_in('audit.json', lambda J: J.__setitem__('failed_checks', ['chk1'])), 'K2', 'failed_checks')
    mut('audit_warnings_nonempty', edit_in('audit.json', lambda J: J.__setitem__('warnings', ['uyari'])), 'K2', 'warnings')
    mut('audit_one_check_fails', edit_in('audit.json', lambda J: J['checks']['chk3'].__setitem__('pass_', False)), 'K2', "'chk3'")
    mut('audit_json_code_sha_differs', edit_in('audit.json', lambda J: J.__setitem__('code_sha256', '2' * 64)), 'K2', 'code_sha256')
    mut('lock_auditor_sha_mismatch', setk('auditor_code_sha', '1' * 64), 'K2', 'auditor SHA')
    mut('audit_loc_dir_wrong', edit_in('audit.json', lambda J: J.__setitem__('loc_dir', 'baska_klasor')), 'K2', 'loc_dir')
    mut('audit_system_wrong', edit_in('audit.json', lambda J: J.__setitem__('system', 'ieee39')), 'K2', 'audit.json system')
    mut('audit_n_checks_field_wrong', edit_in('audit.json', lambda J: J.__setitem__('n_checks', 26)), 'K2', 'n_checks')
    mut('summary_verdict_disagrees', setk('a_verdict', 'FAIL'), 'K2', 'audit_verdict')
    mut('summary_failed_disagrees', setk('a_failed', ['chk1']), 'K2', 'audit_failed')
    mut('summary_unverified_nonempty', setk('a_unverified', ['x']), 'K2', 'audit_unverified')
    mut('summary_n_checks_disagrees', setk('a_n_checks', 26), 'K2', 'audit_n_checks')
    mut('summary_rows_total_not_card', setk('a_rows_total', dict(a=1, b=2)), 'K2', 'kart')
    mut('summary_rows_total_vs_audit_rows', edit_in('audit.json', lambda J: J['rows'].__setitem__('train/a', J['rows']['train/a'] - 1)), 'K2', 'audit.json rows toplami')
    mut('summary_groups_spec_not_all', setk('groups_spec', 'train'), 'K2', 'groups_spec')
    # K3 report + exporter
    mut('report_groups_spec', edit_in('report.json', lambda J: J.__setitem__('groups_spec', 'train'), manifest=True), 'K3', 'groups_spec')
    mut('report_epsilon', edit_in('report.json', lambda J: J.__setitem__('epsilon', 1e-5), manifest=True), 'K3', 'epsilon')
    mut('report_card_sha', edit_in('report.json', lambda J: J.__setitem__('card_sha256', 'c' * 64), manifest=True), 'K3', 'card_sha256')
    mut('report_system', edit_in('report.json', lambda J: J.__setitem__('system', 'ieee39'), manifest=True), 'K3', 'report.json system')
    mut('report_rows_total_differs', edit_in('report.json', lambda J: J['rows_total'].__setitem__('S-a', 1), manifest=True), 'K3', 'rows_total')
    mut('manifest_code_sha_differs', edit_in('manifest.json', lambda J: J.__setitem__('code_sha256', '3' * 64)), 'K3', 'exporter SHA')
    mut('lock_exporter_sha_differs', setk('exporter_code_sha', '4' * 64), 'K3', 'exporter SHA')
    mut('manifest_code_file_wrong', edit_in('manifest.json', lambda J: J.__setitem__('code_file', 'generator/baska.py')), 'K3', 'code_file')
    # K4 manifest
    mut('manifest_groups_spec', edit_in('manifest.json', lambda J: J.__setitem__('groups_spec', 'train')), 'K4', 'groups_spec')
    mut('manifest_epsilon', edit_in('manifest.json', lambda J: J.__setitem__('epsilon', 1e-5)), 'K4', 'epsilon')
    mut('manifest_card_sha', edit_in('manifest.json', lambda J: J.__setitem__('card_sha256', 'c' * 64)), 'K4', 'card_sha256')
    mut('manifest_card_file', edit_in('manifest.json', lambda J: J.__setitem__('card_file', 'on_kayit/baska.md')), 'K4', 'card_file')
    mut('manifest_group_ids_differ', edit_in('manifest.json', lambda J: J['group_ids'].pop()), 'K4', 'group_ids')
    mut('manifest_files_sha_wrong', edit_in('manifest.json', lambda J: J['files'].__setitem__('report.json', '5' * 64)), 'K4', 'manifest.files SHA')
    mut('manifest_files_lists_audit', edit_in('manifest.json', lambda J: J['files'].__setitem__('audit.json', '5' * 64)), 'K4', 'icermemeli')
    mut('manifest_files_lacks_schema', edit_in('manifest.json', lambda J: J['files'].pop('schema.json')), 'K4', 'kapsamiyor')
    mut('manifest_source_sha_wrong', edit_in('manifest.json', lambda J: J['source_files'].__setitem__(first(J['source_files']), '6' * 64)), 'K4', 'manifest.source_files SHA')
    mut('manifest_graph_sha_wrong', edit_in('manifest.json', lambda J: J['graph_record_files'].__setitem__(first(J['graph_record_files']), '7' * 64)), 'K4', 'manifest.graph_record_files SHA')
    mut('manifest_locks_sha_wrong', edit_in('manifest.json', lambda J: J['locks'].__setitem__(first(J['locks']), '8' * 64)), 'K4', 'manifest.locks SHA')
    # kilit kopyasi manifest'ten farkli (Z1-L L5 acigi)
    mut('lock_source_files_differs_from_manifest', lk(lambda J: J[C['source_files']].__setitem__(first(J[C['source_files']]), '9' * 64)), 'K4', 'kilit source_files != manifest.source_files')
    mut('lock_graph_files_differs_from_manifest', lk(lambda J: J[C['graph_record_files']].__setitem__(first(J[C['graph_record_files']]), '9' * 64)), 'K4', 'kilit graph_record_files != manifest.graph_record_files')
    mut('lock_lock_files_differs_from_manifest', lk(lambda J: J[C['lock_files']].__setitem__(first(J[C['lock_files']]), '9' * 64)), 'K4', 'kilit lock_files != manifest.locks')
    mut('lock_files_differs_from_manifest_files', lk(lambda J: J[C['files']].__setitem__('schema.json', 'a' * 64)), 'K4', 'kilit files')
    def lock_src_extra_key(b):         # kilit kopyasinda manifest'te olmayan ekstra (ama diskte var) girdi
        _edit(lockp(b), lambda J: J[C['source_files']].__setitem__('runs/ek/yok.npz', '1' * 64))
    mut('lock_source_files_extra_entry', lock_src_extra_key, 'K4', 'kilit source_files != manifest.source_files')
    # K5 kayitli SHA, kartlar
    mut('wrong_plan_sha', setk('plan_sha', 'a' * 64), 'K5', 'plan SHA')
    mut('tampered_card_addendum', lambda b: open(os.path.join(b, 'on_kayit', 'Z1C_KOSU_EKI.md'), 'ab').write(b'x'), 'K5', 'card SHA')
    def card_outside(b):
        shutil.copy(os.path.join(b, 'on_kayit', 'Z1C_KOSU_EKI.md'), os.path.join(b, 'plan_taslak', 'eki.md'))
        _edit(lockp(b), lambda J: J.__setitem__(C['card'], 'plan_taslak/eki.md'))
    mut('card_outside_on_kayit', card_outside, 'K5', 'on_kayit/ altinda degil')
    mut('card_path_traversal', setk('card', 'on_kayit/../plan_taslak/Z1_PLAN.md'), 'K5', 'card_file yolu gecersiz')
    def card_is_def(b): _edit(lockp(b), lambda J: (J.__setitem__(C['card'], CARD_DEF), J.__setitem__(C['card_sha'], J[C['card_def_sha']])))
    mut('card_addendum_is_definition_card', card_is_def, 'K5', 'Z1c kosu eki olmali')
    def card_is_z1a_run_card(b):       # kilit Z1a kosu kartina baglanmis (dosya diskte var, SHA tutarli): yine reddedilmeli
        z1a_card = os.path.join(b, 'on_kayit', 'Z1_KARTI_ieee14.md'); _write(z1a_card, b'z1a kart\n')
        _edit(lockp(b), lambda J: (J.__setitem__(C['card'], 'on_kayit/Z1_KARTI_ieee14.md'), J.__setitem__(C['card_sha'], sha_of(z1a_card))))
    mut('card_file_is_z1a_run_card', card_is_z1a_run_card, 'K5', 'Z1c kosu eki olmali')
    def card_other_name(b):            # on_kayit/ altinda ama baska ad (SHA tutarli)
        other = os.path.join(b, 'on_kayit', 'Z1C_KOSU_EKI_ieee14.md'); shutil.copy(os.path.join(b, 'on_kayit', 'Z1C_KOSU_EKI.md'), other)
        _edit(lockp(b), lambda J: J.__setitem__(C['card'], 'on_kayit/Z1C_KOSU_EKI_ieee14.md'))
    mut('card_file_other_name_under_on_kayit', card_other_name, 'K5', 'Z1c kosu eki olmali')
    mut('card_def_sha_not_pin_in_lock', setk('card_def_sha', 'd' * 64), 'K5', 'pini')
    mut('card_def_tampered_on_disk', lambda b: open(os.path.join(b, CARD_DEF), 'ab').write(b'x'), 'K5', 'card_def SHA diskle')
    mut('card_def_file_other_path', setk('card_def', 'on_kayit/baska_tanim.md'), 'K0', 'card_def_file')
    mut('n_source_files_wrong', setk('n_source_files', 1), 'K5', 'n_source_files')
    mut('n_graph_record_files_wrong', setk('n_graph_record_files', 1), 'K5', 'n_graph_record_files')
    mut('n_lock_files_wrong', setk('n_lock_files', 99), 'K5', 'n_lock_files')
    def lock_files_three(b):
        def f(J): J[C['lock_files']].pop(first(J[C['lock_files']])); J[C['n_lock_files']] = 3
        _edit(lockp(b), f)
    mut('lock_files_only_three', lock_files_three, 'K5', 'girdi sayisi')
    mut('source_files_disk_tampered', lambda b: open(os.path.join(b, 'runs', 'static_a_0411896d', 'records_g0.npz'), 'ab').write(b'x'), 'K5', 'source_files SHA')
    mut('graph_record_disk_tampered', lambda b: open(os.path.join(b, 'runs', 'ieee14_graph_v1', 'graph_records_sa_g0.npz'), 'ab').write(b'x'), 'K5', 'graph_record_files SHA')
    # K6 kimlik
    mut('wrong_system_in_filename', setk('system', 'ieee39'), 'K6', 'dosya adindaki sistem')
    mut('wrong_v8_filename', lambda b: os.rename(lockp(b, 'ieee39'), os.path.join(b, 'on_kayit', lock_name_c('ieee39', 'deadbeef'))), 'K6', 'son eki', sy='ieee39')
    mut('wrong_v8_in_lock', setk('source_v8', 'deadbeef', 'ieee39'), 'K6', 'son eki', sy='ieee39')
    mut('ieee39_v8_null', setk('source_v8', None, 'ieee39'), 'K6', '8 haneli hex', sy='ieee39')
    mut('ieee14_v8_not_null', setk('source_v8', '0411896d'), 'K6', 'null olmali')
    def v8_vs_source_path(b):
        old = f'runs/ieee39_static_a_{V8["ieee39"]}/records_g0.npz'
        _edit(lockp(b, 'ieee39'), lambda J: J[C['source_files']].__setitem__('runs/ieee39_static_a_deadbeef/records_g0.npz', J[C['source_files']].pop(old)))
    mut('ieee39_v8_differs_from_source_files_path', v8_vs_source_path, 'K6', 'source_files icindeki', sy='ieee39')
    mut('bad_filename_format', lambda b: os.rename(lockp(b, 'ieee39'), os.path.join(b, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Z1c_XYZ.json')), 'K6', 'bicimi gecersiz', sy='ieee39')
    # K0 yapi
    for name, key in CKEYS.items():
        mut(f'missing_key_{name}', lambda b, key=key: _edit(lockp(b), lambda J: J.pop(key)), 'K0', f'zorunlu anahtar yok: {key}')
    mut('empty_gate', setk('gate', ''), 'K0', 'gate')
    mut('empty_decisions_string', setk('decisions', ''), 'K0', 'decisions')
    mut('empty_decisions_list', setk('decisions', []), 'K0', 'decisions')
    mut('bad_hex_value', setk('writer_sha', 'zz'), 'K0', 'writer_sha256')
    mut('open_items_not_list', setk('open_items', 'x'), 'K0', 'open_items')
    mut('package_is_z1a', setk('package', 'Z1a'), 'K0', 'package')
    mut('locked_at_bad_format', setk('locked_at', '12.11.2026'), 'K0', 'locked_at')
    mut('exporter_file_wrong', setk('exporter_code_file', 'generator/leakage_audit.py'), 'K0', 'exporter_code_file')
    mut('auditor_file_wrong', setk('auditor_code_file', 'generator/audit_leakage.py'), 'K0', 'auditor_code_file')
    mut('exporter_match_false', setk('exporter_match', False), 'K0', 'exporter_code_current_sha_matches')
    mut('rows_total_bad_keys', setk('a_rows_total', dict(a=14400, c=1)), 'K0', 'audit_rows_total')
    mut('open_items_nonempty_ok', setk('open_items', ['acik madde']), None, expect_ok=True)
    # K7 yalniz uyari
    mut('exporter_code_drift_warn_only', lambda b: open(os.path.join(b, LOC_EXPORTER), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='exporter_code_sha256')
    mut('auditor_code_drift_warn_only', lambda b: open(os.path.join(b, LOC_AUDITOR), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='auditor_code_sha256')
    mut('writer_drift_warn_only', lambda b: open(os.path.join(b, WRITER), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='writer_sha256')
    # paket / --require tasarimi
    merged = os.path.join(work, 'merged'); build_synth(merged)
    for sy in SYSTEMS: shutil.copytree(bases[sy], merged, dirs_exist_ok=True)
    ok, warns, lines = run(merged, ('Z1a', 'Z1c'), packages=PACKAGES)
    res.append(('iki paket birlikte (Z1a + Z1c, iki sistem): PASS, uyari yok', ok and not warns and sum(l.startswith('PASS') for l in lines) == 4))
    d = os.path.join(work, 'mc_nolock39'); shutil.copytree(merged, d); os.remove(lockp(d, 'ieee39'))
    ok, warns, lines = run(d, ('Z1c:ieee39',), packages=PACKAGES); res.append(('--require Z1c:ieee39, Z1c ieee39 kilidi yok: FAIL (Z1a etkilenmez)', not ok and any('Z1c/ieee39' in l and '--require' in l for l in lines)))
    ok, warns, lines = run(d, ('ieee14', 'ieee39', 'Z1c:ieee14'), packages=PACKAGES); res.append(('--require ieee14,ieee39 (eski bicim = Z1a): Z1c ieee39 yoklugu hata degil', ok and any('Z1c/ieee39' in l and 'henuz yazilmadi' in l for l in lines)))
    ok, warns, lines = run(d, ('Z1c',), packages=PACKAGES); res.append(('--require Z1c (iki sistem): ieee39 yok -> FAIL', not ok))
    d2 = os.path.join(work, 'mc_noz1a'); shutil.copytree(merged, d2); os.remove(os.path.join(d2, 'on_kayit', lock_name('ieee14')))
    ok, warns, lines = run(d2, ('ieee14',), packages=PACKAGES); res.append(('--require ieee14 (Z1a) ve Z1a ieee14 kilidi yok: FAIL', not ok and any(l.startswith('FAIL') and 'ieee14' in l and '--require' in l for l in lines)))
    ok, warns, lines = run(d2, (), packages=('Z1c',)); res.append(('--package Z1c: Z1a kilidi eksikligi gormezden gelinir', ok))
    try: run(merged, ('Z1c:ieee14',), packages=('Z1a',)); sec = False
    except ValueError: sec = True
    res.append(('--package Z1a iken Z1c hedefi istemek: hata (ValueError)', sec))
    try: parse_require(('ieee40',)); sec = False
    except ValueError: sec = True
    res.append(('parse_require gecersiz belirteci reddeder', sec))
    res.append(('CLI main(--require Z1c:ieee14,Z1c:ieee39) iki kilit varken cikis 0', main(['--root', merged, '--require', 'Z1c:ieee14,Z1c:ieee39']) == 0))
    res.append(('CLI main(--require Z1c) ieee39 kilidi yokken cikis 1', main(['--root', d, '--require', 'Z1c']) == 1))
    res.append(('CLI main(--package Z1c --require Z1c:ieee14) cikis 0', main(['--root', merged, '--package', 'Z1c', '--require', 'Z1c:ieee14']) == 0))
    try: main(['--root', merged, '--package', 'Z1a', '--require', 'Z1c']); sec = False
    except SystemExit as e: sec = bool(e.code)
    res.append(('CLI main(--package Z1a --require Z1c) hata ile cikar', sec))
    # tam boyut: N_GROUPS = 120 (246 dosya) ile varsayilan sabitler
    saved = N_GROUPS
    try:
        N_GROUPS = 120; full = build_synth_c(os.path.join(work, 'c_full'), 'ieee14')
        ok, warns, lines = run(full, ('Z1c:ieee14',)); nfiles = len(load_json(lockp(full))[C['files']])
        res.append((f'tam boyut (N_GROUPS=120): Z1c ieee14 PASS, n_files == {nfiles} == 246', ok and not warns and nfiles == 246))
    finally: N_GROUPS = saved
    return res


SYN_CARD_DEF_B = b'sentetik Z1b tanim karti\n'


def build_synth_b(base, system):
    """Z1b sentetik depo koku (tek sistem; sartname §2/§3 semasi): kodlar, kartlar, plan, 5 kaynak kilit, points + constants, 6 dosyali strata klasoru,
    kod sinamasi raporu, ozet ve _ek_Z1b kilidi. Pin (ZB_CARD_DEF_SHA) cagiran tarafindan sentetik tanim kartina ayarlanmis olmali."""
    S = _zb_sys(system); pin = hashlib.sha256(SYN_CARD_DEF_B).hexdigest()
    for rel in (ZB_PRODUCER, ZB_AUDITOR, ZB_CODETEST, ZB_SELFTEST, ZB_SUMMARY_WRITER, ZB_WRITER): _write(os.path.join(base, rel), f'# sentetik {rel}\n'.encode())
    _write(os.path.join(base, ZB_PLAN), b'plan\n'); _write(os.path.join(base, ZB_CARD_DEF), SYN_CARD_DEF_B); _write(os.path.join(base, ZB_CARD_RUN), b'sentetik Z1b kosu eki\n')
    sha = lambda p: sha_of(os.path.join(base, p))
    for p in S['points']: _write(os.path.join(base, p), f'{{"points": [], "p": "{p}"}}'.encode())
    _write(os.path.join(base, S['constants']), b'{"constants": 1}')
    _write(os.path.join(base, S['root_lock']), dict(sha256={p: sha(p) for p in S['points']}))
    _write(os.path.join(base, S['sb_lock']), dict(static_b_files={'constants.json': sha(S['constants'])}))
    for p in S['locks']:
        if not os.path.exists(os.path.join(base, p)): _write(os.path.join(base, p), f'{{"k": "{p}"}}'.encode())
    lock_sha = {p: sha(p) for p in S['locks']}; pts = {p: sha(p) for p in S['points']}
    gd = os.path.join(base, S['run_dir'])
    k4 = dict(n=51840, q1_hex='0x1.4a5befe2e66a6p+1', q2_hex='0x1.205a764bb7c51p+3', numpy_version='2.3.5')
    counts = dict(columns=['split', 'stage', 'n'], rows=[['train', 'sa', 8640], ['val', 'sb', 12]]); counts_l3 = dict(columns=['topology_id', 'n'], rows=[['base', 7200]])
    _write(os.path.join(gd, 'strata_ids.npz'), b'npz-sentetik')
    _write(os.path.join(gd, 'access_log.jsonl'), b'{"path": "x", "role": "stat"}\n')
    _write(os.path.join(gd, 'report.json'), dict(schema='strata_ids/1', system=system, groups_spec='all', card_sha256=pin, k4=k4, counts=counts, counts_l3=counts_l3, rows_total=dict(ZB_ROWS[system])))
    _write(os.path.join(gd, 'manifest.json'), dict(
        schema='strata_ids/1', system=system, groups_spec='all', code_file=ZB_PRODUCER, code_sha256=sha(ZB_PRODUCER), card_file=ZB_CARD_DEF, card_sha256=pin,
        files={n: sha_of(os.path.join(gd, n)) for n in ZB_MANIFEST_FILES}, points_files=pts, constants_sha256=sha(S['constants']), locks=lock_sha,
        source_files={'runs/x/records_g0.npz': '1' * 64}, graph_record_files={'runs/y/graph_records_sa_g0.npz': '2' * 64}))
    arows = {}
    for st, key in (('a', 'S-a'), ('b', 'S-b')): q = 1000; arows.update({f'train/{st}': ZB_ROWS[system][key] - 3 * q, f'val/{st}': q, f'cal/{st}': q, f'test/{st}': q})
    _write(os.path.join(gd, 'audit.json'), dict(tool='audit_strata 1.0', system=system, code_sha256=sha(ZB_AUDITOR), groups_spec='all', delivery_verdict=True, pass_=True, n_checks=5,
                                                failed_checks=[], warnings=['sentetik uyari metni'], checks={f'chk{i}': dict(pass_=True) for i in range(5)}, rows=arows,
                                                train_only=dict(cuts=dict(n=k4['n'], q1_hex=k4['q1_hex'], q2_hex=k4['q2_hex'], numpy=k4['numpy_version']))))
    alog = [dict(t='2026-11-13 12:00:00', path=f'{S["run_dir"]}/{n}', sha256=sha_of(os.path.join(gd, n)), role='audit-read') for n in ('strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl')]
    alog += [dict(t='2026-11-13 12:00:00', path=ZB_CARD_DEF, sha256=pin, role='lock'), dict(t='2026-11-13 12:00:00', path=S['run_dir'] + '/strata_ids.npz', sha256='0' * 64, role='count')]
    _write(os.path.join(gd, 'audit_access_log.jsonl'), ''.join(json.dumps(e) + '\n' for e in alog).encode())
    files = {n: sha_of(os.path.join(gd, n)) for n in ZB_FILES}
    psha = sha(ZB_PRODUCER)
    ctrep = f'runs/strata_codetest_{psha[:8]}/report.json'
    _write(os.path.join(base, ctrep), dict(all_pass=True, code=dict(file=ZB_PRODUCER, sha256=psha), test_code_sha256=sha(ZB_CODETEST)))
    summ = dict(schema=ZB_SUMMARY_SCHEMA, system=system, source_v8=S['v8'], card_def_file=ZB_CARD_DEF, card_def_sha256=pin, annex_file=ZB_CARD_RUN, annex_sha256=sha(ZB_CARD_RUN),
                strata=dict(ZB_STRATA), k4=k4, counts=counts, counts_l3=counts_l3, rows_total=dict(ZB_ROWS[system]), run_dir=S['run_dir'], run_files=dict(files),
                audit_n_checks=5, audit_verdict='PASS', val_note=ZB_VAL_NOTE, writer_file=ZB_SUMMARY_WRITER, writer_sha256=sha(ZB_SUMMARY_WRITER))
    _write(os.path.join(base, S['summary']), summ)
    J = dict(locked_at='2026-11-13 12:00:00', scope=f'{system.upper()} {ZB_SCOPE}', package='Z1b', system=system, source_v8=S['v8'], dir=S['run_dir'], files=dict(files), n_files=6,
             producer_code_file=ZB_PRODUCER, producer_code_sha256=psha, auditor_code_file=ZB_AUDITOR, auditor_code_sha256=sha(ZB_AUDITOR),
             codetest_file=ZB_CODETEST, codetest_sha256=sha(ZB_CODETEST), codetest_report_file=ctrep, codetest_report_sha256=sha(ctrep),
             selftest_file=ZB_SELFTEST, selftest_sha256=sha(ZB_SELFTEST), audit_verdict='PASS', audit_n_checks=5, audit_failed=[], audit_warnings=['sentetik uyari metni'],
             rows_total=dict(ZB_ROWS[system]), k4=k4, points_files=pts, constants_file=S['constants'], constants_sha256=sha(S['constants']),
             lock_files=lock_sha, n_lock_files=5, summary_file=S['summary'], summary_sha256=sha(S['summary']),
             summary_writer_file=ZB_SUMMARY_WRITER, summary_writer_sha256=sha(ZB_SUMMARY_WRITER), plan_file=ZB_PLAN, plan_sha256=sha(ZB_PLAN),
             card_file=ZB_CARD_RUN, card_sha256=sha(ZB_CARD_RUN), card_def_file=ZB_CARD_DEF, card_def_sha256=pin,
             gate='sentetik gate metni', decisions='sentetik kararlar', open_items=[], writer=ZB_WRITER, writer_sha256=sha(ZB_WRITER))
    assert set(J) == set(ZKEYS.values()), sorted(set(J) ^ set(ZKEYS.values()))
    _write(os.path.join(base, 'on_kayit', S['lock_name']), J)
    return base


def _cases_z1b(work):
    res = []; K = ZKEYS
    bases = {sy: build_synth_b(os.path.join(work, 'b_' + sy), sy) for sy in SYSTEMS}
    SS = {sy: _zb_sys(sy) for sy in SYSTEMS}
    lockp = lambda b, sy='ieee14': os.path.join(b, 'on_kayit', SS[sy]['lock_name'])
    gdp = lambda b, sy='ieee14': os.path.join(b, SS[sy]['run_dir'])
    sump = lambda b, sy='ieee14': os.path.join(b, SS[sy]['summary'])
    mp = lambda b, sy='ieee14': os.path.join(gdp(b, sy), 'manifest.json')
    def run(b, require=(), packages=('Z1b',)):
        lines = []; ok, warns = verify(b, os.path.join(b, 'runs'), require, out=lines.append, packages=packages); return ok, warns, lines
    for sy in SYSTEMS:
        ok, warns, lines = run(bases[sy], ('Z1b:' + sy,)); res.append((f'Z1b dogru kilit {sy}: PASS, uyari yok', ok and not warns and any(l.startswith('PASS') for l in lines)))
    res.append(('Z1b ieee14 dogru kilidinde source_v8 null; ieee39 88d748d4', load_json(lockp(bases['ieee14']))['source_v8'] is None and load_json(lockp(bases['ieee39'], 'ieee39'))['source_v8'] == '88d748d4'))
    def alog_refresh(b, sy):
        """audit_access_log.jsonl'deki audit-read SHA'larini diskteki dosyalara esitler (yalniz hedef kurali denemek icin)."""
        gd = gdp(b, sy); ap_ = os.path.join(gd, 'audit_access_log.jsonl'); out_ = []
        for line in open(ap_, encoding='utf-8'):
            e = json.loads(line)
            if e.get('role') == 'audit-read' and os.path.isfile(os.path.join(gd, os.path.basename(e['path']))): e['sha256'] = sha_of(os.path.join(gd, os.path.basename(e['path'])))
            out_.append(json.dumps(e) + '\n')
        open(ap_, 'wb').write(''.join(out_).encode())
    def resync(b, sy='ieee14', folder=True, audit=True):
        """Yalniz hedef kurali denemek icin: manifest.files, (audit-read SHA'lari,) kilit files, ozet run_files ve ozet SHA'sini diskten yeniden hesapla.
        audit=False: denetim kaydi DENETIMDEN SONRA degisen dosyalari gormezden gelir (B-1 bozmalari)."""
        gd = gdp(b, sy)
        if folder:
            mfs = {n: sha_of(os.path.join(gd, n)) for n in load_json(mp(b, sy))['files'] if os.path.isfile(os.path.join(gd, n))}
            if any(load_json(mp(b, sy))['files'][n] != h for n, h in mfs.items()): _edit(mp(b, sy), lambda J: J['files'].update(mfs))      # bayt degisimini yalniz gerekirse yap
            if audit: alog_refresh(b, sy)
            _edit(lockp(b, sy), lambda J: J['files'].update({n: sha_of(os.path.join(gd, n)) for n in J['files'] if os.path.isfile(os.path.join(gd, n))}))
            _edit(sump(b, sy), lambda J: J.__setitem__('run_files', load_json(lockp(b, sy))['files']))
        _edit(lockp(b, sy), lambda J: J.__setitem__('summary_sha256', sha_of(sump(b, sy))))
    def edit_in(name, fn, sy='ieee14'):
        def f(b): _edit(os.path.join(gdp(b, sy), name), fn); resync(b, sy)
        return f
    def man(fn, folder=True):
        def f(b): _edit(mp(b), fn); resync(b, folder=folder)
        return f
    def lk(fn, sy='ieee14'): return lambda b: _edit(lockp(b, sy), fn)
    def setk(name, val, sy='ieee14'): return lk(lambda J: J.__setitem__(K[name], val), sy)
    def summ(fn, sy='ieee14'):
        def f(b): _edit(sump(b, sy), fn); resync(b, sy, folder=False)
        return f
    def sumset(key, val, sy='ieee14'): return summ(lambda J: J.__setitem__(key, val), sy)
    def mut(name, fn, code, expect=None, sy='ieee14', expect_ok=False, expect_warn=None):
        b = os.path.join(work, 'mb_' + name); shutil.copytree(bases[sy], b); fn(b); ok_, warns_, lines_ = run(b, ('Z1b:' + sy,))
        fl = [l for l in lines_ if l.startswith('FAIL  ')]
        good = (ok_ == expect_ok) and (code is None or any(f'[{code}]' in l and (expect is None or expect in l) for l in fl)) and (expect_warn is None or any(expect_warn in w for w in warns_))
        res.append((f'Z1b bozulma {name}: ' + ('PASS beklenir' if expect_ok else f'FAIL beklenir [{code}]') + ('' if expect_warn is None else f'; uyari {expect_warn}'), good))
    first = lambda dct: next(iter(dct))
    app = lambda rel: (lambda b: open(os.path.join(b, rel), 'ab').write(b'x'))
    # ---- Z1 klasor
    for n in ZB_FILES: mut(f'tampered_{n}', lambda b, n=n: open(os.path.join(gdp(b), n), 'ab').write(b'x'), 'Z1', f'SHA uyusmuyor: {n}')
    mut('extra_file', lambda b: open(os.path.join(gdp(b), 'ekstra.txt'), 'w').write('x'), 'Z1', 'fazladan')
    mut('missing_file', lambda b: os.remove(os.path.join(gdp(b), 'audit_access_log.jsonl')), 'Z1', 'eksik dosya')
    mut('subfolder', lambda b: os.makedirs(os.path.join(gdp(b), 'alt')), 'Z1', 'alt klasor')
    mut('lock_files_set_five', lk(lambda J: J['files'].pop('audit_access_log.jsonl')), 'Z0', 'tam 6 dosya')
    mut('lock_files_set_seven', lk(lambda J: J['files'].__setitem__('ekstra.txt', 'a' * 64)), 'Z0', 'tam 6 dosya')
    mut('n_files_wrong', setk('n_files', 5), 'Z0', 'n_files')
    mut('dir_wrong_name', setk('dir', 'runs/ieee14_strata_v2'), 'Z0', 'dir')
    mut('dir_is_other_system', setk('dir', 'runs/ieee39_strata_v1'), 'Z0', 'dir')
    mut('folder_missing', lambda b: shutil.rmtree(gdp(b)), 'Z1', 'dir diskte yok')
    # ---- Z2 denetim
    mut('audit_pass_false', edit_in('audit.json', lambda J: J.__setitem__('pass_', False)), 'Z2', 'pass_ true degil')
    mut('audit_delivery_verdict_false', edit_in('audit.json', lambda J: J.__setitem__('delivery_verdict', False)), 'Z2', 'delivery_verdict')
    mut('audit_delivery_verdict_missing', edit_in('audit.json', lambda J: J.pop('delivery_verdict')), 'Z2', 'delivery_verdict')
    mut('audit_groups_spec_list', edit_in('audit.json', lambda J: J.__setitem__('groups_spec', [1, 2, 3])), 'Z2', 'groups_spec')
    mut('audit_failed_checks_nonempty', edit_in('audit.json', lambda J: J.__setitem__('failed_checks', ['chk1'])), 'Z2', 'failed_checks')
    mut('audit_one_check_fails', edit_in('audit.json', lambda J: J['checks']['chk3'].__setitem__('pass_', False)), 'Z2', "'chk3'")
    mut('audit_n_checks_field_wrong', edit_in('audit.json', lambda J: J.__setitem__('n_checks', 4)), 'Z2', 'n_checks')
    mut('audit_json_code_sha_differs', edit_in('audit.json', lambda J: J.__setitem__('code_sha256', '2' * 64)), 'Z2', 'code_sha256')
    mut('lock_auditor_sha_mismatch', setk('auditor_code_sha256', '1' * 64), 'Z2', 'auditor_code_sha256')
    mut('audit_system_wrong', edit_in('audit.json', lambda J: J.__setitem__('system', 'ieee39')), 'Z2', 'audit.json system')
    mut('summary_verdict_disagrees', setk('audit_verdict', 'FAIL'), 'Z2', 'audit_verdict')
    mut('summary_failed_disagrees', setk('audit_failed', ['chk1']), 'Z2', 'audit_failed')
    mut('summary_n_checks_disagrees', setk('audit_n_checks', 4), 'Z2', 'audit_n_checks')
    mut('summary_warnings_disagrees', setk('audit_warnings', ['baska uyari']), 'Z2', 'audit_warnings')
    mut('summary_warnings_empty_vs_audit', setk('audit_warnings', []), 'Z2', 'audit_warnings')
    def audit_and_lock_fail(b): edit_in('audit.json', lambda J: J.__setitem__('pass_', False))(b); _edit(lockp(b), lambda J: J.__setitem__('audit_verdict', 'FAIL'))
    mut('audit_and_lock_both_fail_consistently', audit_and_lock_fail, 'Z2', 'PASS olmali')
    # B-1: denetimin okudugu baytlara bag (audit_access_log.jsonl audit-read girdileri == kilit files == disk). audit=False: kayit denetimden SONRAKI degisikligi gormez.
    def late(name, fn, sy='ieee14'):
        def f(b): fn(os.path.join(gdp(b, sy), name)); resync(b, sy, audit=False)
        return f
    def jedit(fn): return lambda path: _edit(path, fn)
    def raw_append(path): open(path, 'ab').write(b'x')
    def alog_edit(fn, sy='ieee14'):
        def f(b):
            ap_ = os.path.join(gdp(b, sy), 'audit_access_log.jsonl'); es = [json.loads(l) for l in open(ap_, encoding='utf-8')]; es = fn(es)
            open(ap_, 'wb').write(''.join(json.dumps(e) + '\n' for e in es).encode()); resync(b, sy, audit=False)
        return f
    mut('report_counts_changed_after_audit_all_resynced', late('report.json', jedit(lambda J: J['counts']['rows'].__setitem__(0, ['train', 'sa', 8639]))), 'Z2', 'denetimin okudugu report.json SHA != kilit files')
    mut('report_changed_after_audit_total_kept', late('report.json', jedit(lambda J: J['counts']['rows'].insert(0, ['train', 'sa', 0]))), 'Z2', 'denetimin okudugu report.json')
    mut('npz_changed_after_audit', late('strata_ids.npz', raw_append), 'Z2', 'denetimin okudugu strata_ids.npz SHA != kilit files')
    mut('access_log_changed_after_audit', late('access_log.jsonl', raw_append), 'Z2', 'denetimin okudugu access_log.jsonl')
    mut('manifest_changed_after_audit', late('manifest.json', jedit(lambda J: J.__setitem__('numpy', '0'))), 'Z2', 'denetimin okudugu manifest.json')
    for nm in ('strata_ids.npz', 'report.json', 'manifest.json', 'access_log.jsonl'):
        mut(f'audit_read_missing_{nm}', alog_edit(lambda es, nm=nm: [e for e in es if not (e['role'] == 'audit-read' and e['path'].endswith('/' + nm))]), 'Z2', f'eksik=[{nm!r}]')
    mut('audit_read_all_missing', alog_edit(lambda es: [e for e in es if e['role'] != 'audit-read']), 'Z2', 'audit-read girdileri tam')
    mut('audit_read_extra_name', alog_edit(lambda es: es + [dict(path='runs/ieee14_strata_v1/audit.json', sha256='1' * 64, role='audit-read')]), 'Z2', 'fazla=')
    mut('audit_read_conflicting_duplicate', alog_edit(lambda es: es + [dict(path='runs/ieee14_strata_v1/report.json', sha256='1' * 64, role='audit-read')]), 'Z2', 'celisen yinelenen')
    mut('audit_read_conflicting_duplicate_second_correct', alog_edit(lambda es: [dict(path='runs/ieee14_strata_v1/report.json', sha256='1' * 64, role='audit-read')] + es), 'Z2', 'celisen yinelenen')
    mut('audit_read_sha_not_hex', alog_edit(lambda es: [dict(e, sha256='zz') if e['role'] == 'audit-read' and e['path'].endswith('/report.json') else e for e in es]), 'Z2', 'SHA gecersiz')
    mut('audit_read_sha_missing', alog_edit(lambda es: [{k: v for k, v in e.items() if k != 'sha256'} if e['role'] == 'audit-read' and e['path'].endswith('/report.json') else e for e in es]), 'Z2', 'SHA gecersiz')
    mut('audit_log_bad_json_line', lambda b: (open(os.path.join(gdp(b), 'audit_access_log.jsonl'), 'ab').write(b'{bozuk\n'), resync(b, audit=False)), 'Z2', 'audit_access_log.jsonl okunamadi')
    mut('audit_read_duplicate_same_sha_ok', alog_edit(lambda es: es + [dict(e) for e in es if e['role'] == 'audit-read']), None, expect_ok=True)
    mut('audit_read_identical_sha_other_folder_ignored_ok', alog_edit(lambda es: es + [dict(path='runs/baska_klasor/report.json', sha256='1' * 64, role='audit-read')]), None, expect_ok=True)
    mut('audit_read_non_audit_role_in_folder_ignored_ok', alog_edit(lambda es: es + [dict(path='runs/ieee14_strata_v1/audit.json', sha256='1' * 64, role='count')]), None, expect_ok=True)
    def alog_absolute(es, b=None): return es
    def to_abs(b):
        ap_ = os.path.join(gdp(b), 'audit_access_log.jsonl'); es = [json.loads(l) for l in open(ap_, encoding='utf-8')]
        for e in es:
            if e['role'] == 'audit-read': e['path'] = os.path.join(gdp(b), os.path.basename(e['path'])).replace('\\', '/')
        open(ap_, 'wb').write(''.join(json.dumps(e) + '\n' for e in es).encode()); resync(b, audit=False)
    mut('audit_read_absolute_paths_ok', to_abs, None, expect_ok=True)
    # N-5: audit.json rows bolme toplamlari / train_only.cuts
    mut('audit_rows_sum_differs_from_rows_total', edit_in('audit.json', lambda J: J['rows'].__setitem__('train/a', J['rows']['train/a'] - 1)), 'Z2', 'rows bolme toplamlari')
    mut('audit_rows_missing', edit_in('audit.json', lambda J: J.pop('rows')), 'Z2', 'rows')
    mut('audit_train_only_cuts_differ', edit_in('audit.json', lambda J: J['train_only']['cuts'].__setitem__('q2_hex', '0x1.0p+0')), 'Z3', 'train_only.cuts')
    mut('audit_train_only_numpy_differs', edit_in('audit.json', lambda J: J['train_only']['cuts'].__setitem__('numpy', '0.0')), 'Z3', 'train_only.cuts')
    mut('audit_train_only_missing', edit_in('audit.json', lambda J: J.pop('train_only')), 'Z3', 'train_only.cuts yok')
    # ---- Z3 uretim
    mut('report_card_sha', edit_in('report.json', lambda J: J.__setitem__('card_sha256', 'c' * 64)), 'Z3', 'report.json card_sha256')
    mut('report_system', edit_in('report.json', lambda J: J.__setitem__('system', 'ieee39')), 'Z3', 'report.json system')
    mut('report_groups_spec', edit_in('report.json', lambda J: J.__setitem__('groups_spec', 'train')), 'Z3', 'report.json groups_spec')
    mut('report_rows_total_not_card', edit_in('report.json', lambda J: J['rows_total'].__setitem__('S-a', 8640)), 'Z3', 'report.json rows_total')
    mut('lock_rows_total_not_card', setk('rows_total', {'S-a': 8640, 'S-b': 69157}), 'Z3', 'kart §6')
    mut('lock_rows_total_ieee39_value_in_ieee14', setk('rows_total', dict(ZB_ROWS['ieee39'])), 'Z3', 'kart §6')
    mut('report_k4_differs_from_lock', edit_in('report.json', lambda J: J['k4'].__setitem__('q1_hex', '0x1.0p+0')), 'Z3', 'report.json k4 != kilit k4')
    mut('lock_k4_differs_from_report', lk(lambda J: J['k4'].__setitem__('n', 1)), 'Z3', 'report.json k4 != kilit k4')
    mut('manifest_code_sha_differs', edit_in('manifest.json', lambda J: J.__setitem__('code_sha256', '3' * 64)), 'Z3', 'producer_code_sha256')
    mut('lock_producer_sha_differs', setk('producer_code_sha256', '4' * 64), 'Z3', 'producer_code_sha256')
    mut('manifest_card_sha', edit_in('manifest.json', lambda J: J.__setitem__('card_sha256', 'c' * 64)), 'Z3', 'manifest.json card_sha256')
    mut('manifest_system', edit_in('manifest.json', lambda J: J.__setitem__('system', 'ieee39')), 'Z3', 'manifest.json system')
    mut('manifest_groups_spec', edit_in('manifest.json', lambda J: J.__setitem__('groups_spec', ['1'])), 'Z3', 'manifest.json groups_spec')
    # ---- Z4 manifest
    mut('manifest_files_sha_wrong', man(lambda J: J['files'].__setitem__('report.json', '5' * 64), folder=False), 'Z4', 'manifest.files SHA diskle')
    mut('manifest_files_missing_report', man(lambda J: J['files'].pop('report.json')), 'Z4', 'report.json icermiyor')
    mut('manifest_files_missing_npz', man(lambda J: J['files'].pop('strata_ids.npz')), 'Z4', 'strata_ids.npz icermiyor')
    mut('manifest_files_lists_manifest', man(lambda J: J['files'].__setitem__('manifest.json', '5' * 64), folder=False), 'Z4', 'beklenmeyen girdi')
    mut('manifest_files_unexpected_name', man(lambda J: J['files'].__setitem__('baska.bin', '5' * 64), folder=False), 'Z4', 'beklenmeyen girdi')
    mut('manifest_files_includes_audit_json', man(lambda J: J['files'].__setitem__('audit.json', '5' * 64), folder=False), 'Z4', 'tam 3 uretici dosyasi')
    mut('manifest_files_sha_vs_lock_files', lk(lambda J: J['files'].__setitem__('access_log.jsonl', '6' * 64)), 'Z1', 'SHA uyusmuyor: access_log.jsonl')
    mut('manifest_points_files_differ', man(lambda J: J['points_files'].__setitem__(first(J['points_files']), '7' * 64)), 'Z4', 'manifest.points_files')
    mut('manifest_constants_differ', man(lambda J: J.__setitem__('constants_sha256', '8' * 64)), 'Z4', 'manifest.constants_sha256')
    mut('manifest_locks_differ', man(lambda J: J['locks'].__setitem__(first(J['locks']), '9' * 64)), 'Z4', 'manifest.locks')
    mut('manifest_locks_missing_one', man(lambda J: J['locks'].pop(first(J['locks']))), 'Z4', 'manifest.locks')
    mut('manifest_source_files_not_hex', man(lambda J: J['source_files'].__setitem__('runs/x/records_g0.npz', 'zz')), 'Z4', 'source_files')
    # ---- Z5 kayitli SHA
    mut('points_file_tampered_on_disk', lambda b: open(os.path.join(b, SS['ieee14']['points'][0]), 'ab').write(b' '), 'Z5', 'points_files SHA diskle')
    def relock(b, rel, key):               # kaynak kilidi degisti: kilit lock_files + manifest.locks tutarli yenilenir (yalniz Z5 kurali denenir)
        s = sha_of(os.path.join(b, rel)); _edit(lockp(b), lambda J: J['lock_files'].__setitem__(rel, s)); _edit(mp(b), lambda J: J['locks'].__setitem__(rel, s)); resync(b)
    def points_lock_main_differs(b):       # points kilitte/manifestte/diskte tutarli, ama ana kilitteki deger baska
        rel = SS['ieee14']['points'][0]; _edit(os.path.join(b, SS['ieee14']['root_lock']), lambda J: J['sha256'].__setitem__(rel, 'a' * 64)); relock(b, SS['ieee14']['root_lock'], None)
    mut('points_sha_differs_from_main_lock', points_lock_main_differs, 'Z5', 'ana kilitteki degerle')
    mut('constants_tampered_on_disk', lambda b: open(os.path.join(b, SS['ieee14']['constants']), 'ab').write(b' '), 'Z5', 'constants SHA diskle')
    def constants_sb_differs(b):
        _edit(os.path.join(b, SS['ieee14']['sb_lock']), lambda J: J['static_b_files'].__setitem__('constants.json', 'b' * 64)); relock(b, SS['ieee14']['sb_lock'], None)
    mut('constants_sha_differs_from_sb_lock', constants_sb_differs, 'Z5', 'Sb kilidindeki')
    def sb_without_constants(b):
        _edit(os.path.join(b, SS['ieee14']['sb_lock']), lambda J: J.pop('static_b_files')); relock(b, SS['ieee14']['sb_lock'], None)
    mut('sb_lock_lacks_constants_entry', sb_without_constants, 'Z5', 'static_b_files')
    mut('wrong_lock_sha', lk(lambda J: J['lock_files'].__setitem__(first(J['lock_files']), '9' * 64)), 'Z5', 'lock_files SHA')
    mut('lock_file_tampered_on_disk', lambda b: open(os.path.join(b, SS['ieee14']['locks'][1]), 'ab').write(b' '), 'Z5', 'lock_files SHA')
    mut('lock_files_missing_z1c', lk(lambda J: (J['lock_files'].pop(SS['ieee14']['locks'][4]), J.__setitem__('n_lock_files', 4))), 'Z0', 'sabit 5 kaynak kilit')
    mut('lock_files_extra_entry', lk(lambda J: (J['lock_files'].__setitem__('on_kayit/baska_kilit.json', 'a' * 64), J.__setitem__('n_lock_files', 6))), 'Z0', 'sabit 5 kaynak kilit')
    mut('n_lock_files_wrong', setk('n_lock_files', 4), 'Z0', 'n_lock_files')
    mut('points_files_path_wrong', lk(lambda J: J['points_files'].__setitem__('runs/baska/points.json', J['points_files'].pop(first(J['points_files'])))), 'Z0', 'points_files yollari')
    mut('wrong_plan_sha', setk('plan_sha256', 'a' * 64), 'Z5', 'plan SHA')
    mut('plan_tampered', app(ZB_PLAN), 'Z5', 'plan SHA')
    mut('tampered_card_addendum', app(ZB_CARD_RUN), 'Z5', 'card SHA')
    mut('card_def_tampered_on_disk', app(ZB_CARD_DEF), 'Z5', 'card_def SHA diskle')
    mut('codetest_tampered', app(ZB_CODETEST), 'Z5', 'codetest SHA diskle')
    mut('selftest_tampered', app(ZB_SELFTEST), 'Z5', 'selftest SHA diskle')
    mut('summary_writer_tampered', app(ZB_SUMMARY_WRITER), 'Z5', 'summary_writer SHA diskle')
    mut('wrong_codetest_sha_in_lock', setk('codetest_sha256', 'a' * 64), 'Z5', 'codetest SHA')
    mut('wrong_selftest_sha_in_lock', setk('selftest_sha256', 'a' * 64), 'Z5', 'selftest SHA')
    mut('wrong_summary_writer_sha_in_lock', setk('summary_writer_sha256', 'a' * 64), 'Z5', 'summary_writer SHA')
    ctp = lambda b: os.path.join(b, load_json(lockp(b))['codetest_report_file'])
    mut('codetest_report_tampered', lambda b: open(ctp(b), 'ab').write(b' '), 'Z5', 'codetest_report SHA')
    def ct_edit(fn):
        def f(b): _edit(ctp(b), fn); _edit(lockp(b), lambda J: J.__setitem__('codetest_report_sha256', sha_of(ctp(b))))
        return f
    mut('codetest_report_all_pass_false', ct_edit(lambda J: J.__setitem__('all_pass', False)), 'Z5', 'all_pass')
    mut('codetest_report_code_sha_differs', ct_edit(lambda J: J['code'].__setitem__('sha256', 'e' * 64)), 'Z5', 'kod SHA')
    mut('codetest_report_no_code_sha', ct_edit(lambda J: J.pop('code')), 'Z5', 'kod SHA yok')
    def ct_wrong_path(b):
        old = ctp(b); new = os.path.join(b, 'runs', 'strata_codetest_deadbeef', 'report.json'); os.makedirs(os.path.dirname(new)); shutil.copy(old, new)
        _edit(lockp(b), lambda J: J.__setitem__('codetest_report_file', 'runs/strata_codetest_deadbeef/report.json'))
    mut('codetest_report_path_not_producer_sha8', ct_wrong_path, 'Z5', 'codetest_report_file')
    mut('codetest_report_test_code_sha_differs', ct_edit(lambda J: J.__setitem__('test_code_sha256', 'f' * 64)), 'Z5', 'test_code_sha256')
    mut('codetest_report_test_code_sha_missing', ct_edit(lambda J: J.pop('test_code_sha256')), 'Z5', 'test_code_sha256')
    # ---- Z0 yapi (kartlar, sabit yollar, tipler)
    def card_is_def(b): _edit(lockp(b), lambda J: (J.__setitem__('card_file', ZB_CARD_DEF), J.__setitem__('card_sha256', J['card_def_sha256'])))
    mut('card_addendum_is_definition_card', card_is_def, 'Z0', 'Z1b kosu eki olmali')
    def card_is_other(b):
        o = os.path.join(b, 'on_kayit', 'Z1C_KOSU_EKI.md'); _write(o, b'z1c eki\n'); _edit(lockp(b), lambda J: (J.__setitem__('card_file', 'on_kayit/Z1C_KOSU_EKI.md'), J.__setitem__('card_sha256', sha_of(o))))
    mut('card_file_is_z1c_run_card', card_is_other, 'Z0', 'Z1b kosu eki olmali')
    def card_other_name(b):
        o = os.path.join(b, 'on_kayit', 'Z1B_KOSU_EKI_ieee14.md'); shutil.copy(os.path.join(b, ZB_CARD_RUN), o); _edit(lockp(b), lambda J: J.__setitem__('card_file', 'on_kayit/Z1B_KOSU_EKI_ieee14.md'))
    mut('card_file_other_name_under_on_kayit', card_other_name, 'Z0', 'Z1b kosu eki olmali')
    mut('card_path_traversal', setk('card_file', 'on_kayit/../plan_taslak/ZENGINLESTIRME_PLANI_Z1.md'), 'Z0', 'card_file')
    mut('card_def_sha_not_pin_in_lock', setk('card_def_sha256', 'd' * 64), 'Z0', 'pini')
    mut('card_def_file_other_path', setk('card_def_file', 'on_kayit/baska_tanim.md'), 'Z0', 'card_def_file')
    for nm, bad_val in (('producer_code_file', 'generator/other.py'), ('auditor_code_file', 'generator/other.py'), ('codetest_file', 'generator/other.py'), ('selftest_file', 'generator/other.py'),
                        ('summary_writer_file', 'generator/other.py'), ('plan_file', 'plan_taslak/baska.md'), ('writer', 'generator/other.py'),
                        ('constants_file', 'runs/static_b_0411896d/baska.json'), ('summary_file', 'on_kayit/DEGERLENDIRME_KATMANLARI_baska.json')):
        mut(f'fixed_path_wrong_{nm}', setk(nm, bad_val), 'Z0', nm)
    for key in ZKEYS.values(): mut(f'missing_key_{key}', lambda b, key=key: _edit(lockp(b), lambda J: J.pop(key)), 'Z0', f'zorunlu anahtar yok: {key}')
    mut('extra_key', lk(lambda J: J.__setitem__('fazladan', 1)), 'Z0', 'fazladan anahtar')
    mut('empty_gate', setk('gate', ''), 'Z0', 'gate')
    mut('blank_gate', setk('gate', '   '), 'Z0', 'gate')
    mut('gate_is_list', setk('gate', ['x']), 'Z0', 'gate')
    mut('empty_decisions_string', setk('decisions', ''), 'Z0', 'decisions')
    mut('decisions_is_list', setk('decisions', []), 'Z0', 'decisions')
    mut('bad_hex_value', setk('writer_sha256', 'zz'), 'Z0', 'writer_sha256')
    mut('bad_hex_in_files_map', lk(lambda J: J['files'].__setitem__('report.json', 'zz')), 'Z0', 'files degerleri')
    mut('open_items_not_list', setk('open_items', 'x'), 'Z0', 'open_items')
    mut('open_items_item_not_str', setk('open_items', [1]), 'Z0', 'open_items')
    mut('package_not_z1b', setk('package', 'Z1c'), 'Z0', 'package')
    mut('locked_at_bad_format', setk('locked_at', '12.11.2026'), 'Z0', 'locked_at')
    mut('scope_wrong', setk('scope', 'baska kapsam'), 'Z0', 'scope')
    mut('n_files_is_string', setk('n_files', '6'), 'Z0', 'n_files')
    mut('audit_failed_not_list', setk('audit_failed', 'x'), 'Z0', 'audit_failed')
    mut('audit_warnings_item_not_str', setk('audit_warnings', [1]), 'Z0', 'audit_warnings')
    mut('rows_total_bad_keys', setk('rows_total', {'a': 14400, 'b': 115262}), 'Z0', 'rows_total anahtarlari')
    mut('k4_missing_q1', lk(lambda J: J['k4'].pop('q1_hex')), 'Z0', 'k4')
    mut('open_items_nonempty_ok', setk('open_items', ['acik madde']), None, expect_ok=True)
    # ---- kimlik (Z0)
    mut('wrong_system_in_lock', setk('system', 'ieee39'), 'Z0', 'dosya adindaki sistem')
    mut('wrong_v8_filename', lambda b: os.rename(lockp(b, 'ieee39'), os.path.join(b, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Z1b_deadbeef.json')), 'Z0', 'son eki', sy='ieee39')
    mut('wrong_v8_in_lock', setk('source_v8', 'deadbeef', 'ieee39'), 'Z0', 'son eki', sy='ieee39')
    mut('ieee39_v8_null', setk('source_v8', None, 'ieee39'), 'Z0', '8 haneli hex', sy='ieee39')
    mut('ieee14_v8_not_null', setk('source_v8', '0411896d'), 'Z0', 'null olmali')
    def v8_all_deadbeef(b):                # dosya adi ve source_v8 tutarli ama sabit 88d748d4 degil
        _edit(lockp(b, 'ieee39'), lambda J: J.__setitem__('source_v8', 'deadbeef')); os.rename(lockp(b, 'ieee39'), os.path.join(b, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Z1b_deadbeef.json'))
    mut('ieee39_v8_consistent_but_not_fixed', v8_all_deadbeef, 'Z0', 'sabit', sy='ieee39')
    mut('bad_filename_format', lambda b: os.rename(lockp(b, 'ieee39'), os.path.join(b, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_Z1b_XYZ.json')), 'Z0', 'bicimi gecersiz', sy='ieee39')
    # ---- Z6 ozet
    mut('summary_missing', lambda b: os.remove(sump(b)), 'Z6', 'ozet dosyasi diskte yok')
    mut('summary_tampered_sha_mismatch', lambda b: open(sump(b), 'ab').write(b' '), 'Z6', 'ozet SHA')
    mut('summary_extra_key', summ(lambda J: J.__setitem__('fazladan', 1)), 'Z6', 'anahtar kumesi')
    for key in ZB_SUMMARY_KEYS: mut(f'summary_missing_key_{key}', summ(lambda J, key=key: J.pop(key)), 'Z6', 'anahtar kumesi')
    mut('summary_not_json_object', lambda b: (open(sump(b), 'w').write('[1]'), resync(b, folder=False)), 'Z6', 'ozet okunamadi')
    mut('summary_schema_wrong', sumset('schema', 'z1b_summary_v2'), 'Z6', 'schema')
    mut('summary_system_wrong', sumset('system', 'ieee39'), 'Z6', 'ozet system')
    mut('summary_source_v8_wrong', sumset('source_v8', 'deadbeef'), 'Z6', 'source_v8')
    mut('summary_card_def_file_wrong', sumset('card_def_file', 'on_kayit/baska.md'), 'Z6', 'card_def_file')
    mut('summary_card_def_sha_not_pin', sumset('card_def_sha256', 'd' * 64), 'Z6', 'card_def_sha256')
    mut('summary_annex_file_wrong', sumset('annex_file', ZB_CARD_DEF), 'Z6', 'annex_file')
    mut('summary_annex_sha_differs', sumset('annex_sha256', 'd' * 64), 'Z6', 'annex_sha256')
    mut('summary_strata_differs', summ(lambda J: J['strata'].__setitem__('K1', 'baska')), 'Z6', 'strata')
    mut('summary_run_dir_wrong', sumset('run_dir', 'runs/ieee14_strata_v2'), 'Z6', 'run_dir')
    mut('summary_run_files_differs', summ(lambda J: J['run_files'].__setitem__('report.json', '1' * 64)), 'Z6', 'run_files')
    mut('summary_run_files_missing_entry', summ(lambda J: J['run_files'].pop('audit.json')), 'Z6', 'run_files')
    mut('summary_k4_differs', summ(lambda J: J['k4'].__setitem__('n', 1)), 'Z6', 'ozet k4')
    mut('summary_counts_differs', summ(lambda J: J['counts']['rows'].__setitem__(0, ['train', 'sa', 1])), 'Z6', 'ozet counts != report.json counts')
    mut('summary_counts_l3_differs', summ(lambda J: J['counts_l3']['rows'].pop()), 'Z6', 'counts_l3')
    mut('summary_rows_total_differs', summ(lambda J: J['rows_total'].__setitem__('S-a', 1)), 'Z6', 'rows_total')
    mut('summary_audit_verdict_not_pass', sumset('audit_verdict', 'FAIL'), 'Z6', 'audit_verdict')
    mut('summary_audit_n_checks_differs', sumset('audit_n_checks', 4), 'Z6', 'audit_n_checks')
    mut('summary_val_note_differs', sumset('val_note', 'baska not'), 'Z6', 'val_note')
    mut('summary_writer_file_wrong', sumset('writer_file', 'generator/baska.py'), 'Z6', 'writer_file')
    mut('summary_writer_sha_differs', sumset('writer_sha256', 'a' * 64), 'Z6', 'ozet writer_sha256')
    def summary_vs_report(b):              # report.json degisir (kilit/manifest/ozet SHA'lari tutarli yenilenir), ozet eski kalir
        _edit(os.path.join(gdp(b), 'report.json'), lambda J: J['counts_l3']['rows'].__setitem__(0, ['base', 1])); resync(b)
    mut('report_changed_summary_stale', summary_vs_report, 'Z6', 'counts_l3')
    # ---- Z7 kod kaymasi: yalniz uyari
    mut('producer_drift_warn_only', app(ZB_PRODUCER), None, expect_ok=True, expect_warn='producer_code_sha256')
    mut('auditor_drift_warn_only', app(ZB_AUDITOR), None, expect_ok=True, expect_warn='auditor_code_sha256')
    mut('writer_drift_warn_only', app(ZB_WRITER), None, expect_ok=True, expect_warn='writer_sha256')
    mut('writer_file_missing_warn_only', lambda b: os.remove(os.path.join(b, ZB_WRITER)), None, expect_ok=True, expect_warn='diskte yok')
    # ---- paket / --require tasarimi
    merged = os.path.join(work, 'merged_b'); build_synth(merged)
    for sy in SYSTEMS: shutil.copytree(bases[sy], merged, dirs_exist_ok=True)
    ok, warns, lines = run(merged, ('Z1b:ieee14', 'Z1b:ieee39'))
    res.append(('Z1b iki sistem birlikte: PASS, uyari yok', ok and not warns and sum(l.startswith('PASS') for l in lines) == 2))
    d = os.path.join(work, 'mb_nolock39'); shutil.copytree(merged, d); os.remove(lockp(d, 'ieee39'))
    ok, warns, lines = run(d, ('Z1b:ieee39',)); res.append(('--require Z1b:ieee39, kilit yok: FAIL', not ok and any('Z1b/ieee39' in l and '--require' in l for l in lines)))
    ok, warns, lines = run(d, ('Z1b:ieee14',)); res.append(('--require Z1b:ieee14 (kilit var), ieee39 yok ama zorunlu degil: PASS', ok and any('Z1b/ieee39' in l and 'henuz yazilmadi' in l for l in lines)))
    ok, warns, lines = run(d, ('Z1b',)); res.append(('--require Z1b (iki sistem): ieee39 yok -> FAIL', not ok))
    ok, warns, lines = run(d, ('ieee14', 'ieee39'), packages=PACKAGES)
    res.append(('--require ieee14,ieee39 (eski bicim = Z1a) ve Z1b ieee39 yok: Z1b hata uretmez', not any(l.startswith('FAIL') and 'Z1b/' in l for l in lines)))
    try: run(merged, ('Z1b:ieee14',), packages=('Z1a', 'Z1c')); sec = False
    except ValueError: sec = True
    res.append(('--package Z1a,Z1c iken Z1b hedefi istemek: hata (ValueError)', sec))
    ok, warns, lines = run(merged, (), packages=PACKAGES); res.append(('--package all, --require yok: Z1b ayri paket olarak PASS (iki sistem)', sum(l.startswith('PASS') and 'Z1b/' in l for l in lines) == 2))
    res.append(('parse_require Z1b:ieee14 ve Z1b kabul eder', parse_require(('Z1b:ieee14',)) == {('Z1b', 'ieee14')} and parse_require(('Z1b',)) == {('Z1b', 'ieee14'), ('Z1b', 'ieee39')}))
    try: parse_require(('Z1d:ieee14',)); sec = False
    except ValueError: sec = True
    res.append(('parse_require bilinmeyen paketi reddeder', sec))
    res.append(('CLI main(--package Z1b --require Z1b:ieee14,Z1b:ieee39) iki kilit varken cikis 0', main(['--root', merged, '--package', 'Z1b', '--require', 'Z1b:ieee14,Z1b:ieee39']) == 0))
    res.append(('CLI main(--package Z1b --require Z1b) ieee39 kilidi yokken cikis 1', main(['--root', d, '--package', 'Z1b', '--require', 'Z1b']) == 1))
    try: main(['--root', merged, '--package', 'Z1a', '--require', 'Z1b']); sec = False
    except SystemExit as e: sec = bool(e.code)
    res.append(('CLI main(--package Z1a --require Z1b) hata ile cikar', sec))
    return res


def selftest(work):
    global N_GROUPS, CARD_DEF_SHA, ZB_CARD_DEF_SHA
    orig = (N_GROUPS, CARD_DEF_SHA, ZB_CARD_DEF_SHA)
    res = _cases_z1a(os.path.join(work, 'z1a'))
    real_card = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', CARD_DEF)
    if os.path.isfile(real_card): res.append(('gercek Z1C_TANIM_KARTI.md SHA\'si CARD_DEF_SHA pini ile ayni', sha_of(real_card) == orig[1]))
    real_card_b = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', ZB_CARD_DEF)
    if os.path.isfile(real_card_b): res.append(('gercek Z1B_TANIM_KARTI.md SHA\'si ZB_CARD_DEF_SHA pini ile ayni', sha_of(real_card_b) == orig[2]))
    try:
        N_GROUPS = 6; CARD_DEF_SHA = hashlib.sha256(SYN_CARD_DEF).hexdigest()       # yalniz oz sinama: kucuk grup sayisi + sentetik kart pini
        res += _cases_z1c(os.path.join(work, 'z1c'))
    finally: N_GROUPS, CARD_DEF_SHA = orig[0], orig[1]
    try:
        ZB_CARD_DEF_SHA = hashlib.sha256(SYN_CARD_DEF_B).hexdigest()                # yalniz oz sinama: sentetik Z1b tanim karti pini
        res += _cases_z1b(os.path.join(work, 'z1b'))
    finally: ZB_CARD_DEF_SHA = orig[2]
    print('== verify_lock_z1 oz sinama (sentetik kilitler; Z1a + Z1c + Z1b; yazicilarin yayimlanmis/sartname semalari) ==')
    fails = []
    for name, good in res:
        print(('PASS ' if good else 'FAIL ') + name)
        if not good: fails.append(name)
    print(f'ozet: {len(res) - len(fails)}/{len(res)} beklenti karsilandi' + ('' if not fails else f'; BASARISIZ: {fails}'))
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1 ekleri (_ek_Z1a sizinti denetimi, _ek_Z1c yerellestirme etiketi, _ek_Z1b degerlendirme katmanlari) kilit dogrulayicisi',
                                 epilog='--require belirtecleri: ieee14|ieee39 (= Z1a, geriye uyumlu), Z1a:ieee14|Z1c:ieee39|Z1b:ieee14 (paket:sistem), Z1a|Z1c|Z1b (paketin iki sistemi). Virgulle ayrilir.')
    ap.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); ap.add_argument('--runs-root', default=None)
    ap.add_argument('--package', default='all', choices=('Z1a', 'Z1c', 'Z1b', 'all'), help='dogrulanacak paket (varsayilan all: VAR olan her kilit dogrulanir)')
    ap.add_argument('--require', default=''); ap.add_argument('--selftest', action='store_true'); ap.add_argument('--workdir', default=None)
    a = ap.parse_args(argv)
    if a.selftest:
        work = a.workdir or tempfile.mkdtemp(prefix='verify_lock_z1_selftest_')
        if a.workdir and os.path.isdir(work): shutil.rmtree(work)
        os.makedirs(work, exist_ok=True)
        rc = selftest(work)
        if not a.workdir: shutil.rmtree(work, ignore_errors=True)
        return rc
    root = os.path.abspath(a.root); runs = os.path.abspath(a.runs_root or os.path.join(root, 'runs'))
    packages = PACKAGES if a.package == 'all' else (a.package,)
    try: ok, _ = verify(root, runs, tuple(x for x in a.require.split(',') if x.strip()), packages=packages)
    except ValueError as ex: sys.exit(str(ex))
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
