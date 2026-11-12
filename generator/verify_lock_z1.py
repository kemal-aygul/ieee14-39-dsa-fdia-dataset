"""Z1a eki kilidi (_ek_Z1a) bagimsiz dogrulayicisi (sizinti denetimi: leakage_audit.py ihracati + audit_leakage.py denetimi).
Yalniz standart kutuphane. leakage_audit.py / audit_leakage.py / write_lock_z1.py'yi ICE AKTARMAZ ve OKUMAZ (yalniz disktaki SHA'larini hesaplar).
verify_locks.py / verify_locks39.py / verify_lock_graph.py DEGISTIRILMEZ; bu dosya onlarin Z1a eslenigidir.

Kullanim:  python verify_lock_z1.py [--root DIR] [--runs-root DIR] [--require ieee14,ieee39]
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


def verify(root, runs, require, out=print):
    """Doner (ok, uyarilar). Tum denetim sonuclarini out() ile yazar."""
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


def selftest(work):
    res = []
    K = KEYS
    def run(base, require=()):
        lines = []; ok, warns = verify(base, os.path.join(base, 'runs'), require, out=lines.append); return ok, warns, lines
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
    print('== verify_lock_z1 oz sinama (sentetik kilit; yazicinin yayimlanmis semasi) ==')
    fails = []
    for name, good in res:
        print(('PASS ' if good else 'FAIL ') + name)
        if not good: fails.append(name)
    print(f'ozet: {len(res) - len(fails)}/{len(res)} beklenti karsilandi' + ('' if not fails else f'; BASARISIZ: {fails}'))
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description='Z1a eki (_ek_Z1a) kilit dogrulayicisi')
    ap.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); ap.add_argument('--runs-root', default=None)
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
    req = tuple(x.strip() for x in a.require.split(',') if x.strip())
    if any(x not in SYSTEMS for x in req): sys.exit('--require ieee14,ieee39')
    ok, _ = verify(root, runs, req)
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
