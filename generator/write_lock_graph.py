# Graf eki kilit yazıcısı (plan_taslak/GRAF_VERI_EKI_PLANI.md §5 adım 5): denetlenmiş bir graf dışa aktarımından `_ek_G` kilidini yazar. Yalnız standart kütüphane.
#   python write_lock_graph.py --system {ieee14,ieee39} --graph-dir runs/<ad> --gate "<metin>" --decisions "<metin>" [--open-item T ...] [--dry] [--lock-dir DIR] [--root DIR]
# Çıktı (asla üzerine yazmaz):
#   IEEE14: <lock-dir>/analiz_kumesi_kilidi_ieee14_ek_G.json
#   IEEE39: <lock-dir>/analiz_kumesi_kilidi_ieee39_ek_G_<v8>.json       (v8 = manifest.json source_v8)
# Fail-closed ön koşullar (biri sağlanmazsa hiçbir şey yazılmaz, çıkış kodu 1):
#   1. graf klasörü var, alt klasör içermez; manifest.json, audit.json, audit_access_log.jsonl, access_log.jsonl var; kilit dosyası kendi klasöründe yok.
#   2. audit.json: pass_ true, synthetic değil, aynı sistem, checks.features_primary_rows.pass_ true ve HİÇBİR aşamada 'skipped' yok (denetim --groups olmadan, TÜM gruplarda koştu);
#      manifest.json groups_spec = 'all'.
#   3. manifest.json `locks` yolları/SHA'ları diskteki dosyalarla aynı ve kök + Sa + Sb kilitlerini kapsar; manifest.json `files` SHA'ları graf klasöründekiyle aynı.
#   3b. audit.json code_sha256 = diskteki generator/audit_graph.py SHA'sı; audit_access_log.jsonl'daki her graf dosyası SHA'sı diskle aynı ve audit.json/audit_access_log.jsonl dışındaki her dosya kayıtlı;
#       manifest.json code_sha256 = diskteki generator/export_graph.py SHA'sı (graph_code_current_sha_matches zorunlu).
#   4. çıktı kilit dosyası yok (üzerine yazılmaz).
# Yazım atomiktir (geçici dosya + os.link/rename; hedef varsa reddedilir). Yazdıktan sonra yeniden okunur ve SHA-256 basılır. --dry: ön koşullar ve içerik denetlenir, dosya yazılmaz.
# `write_lock39.py`, `verify_locks*.py` ve `on_kayit/` altındaki dosyalar değiştirilmez; --lock-dir yalnız çıktı klasörünü değiştirir (test için).
import os, sys, json, time, hashlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
OUT_NAME = {'ieee14': 'analiz_kumesi_kilidi_ieee14_ek_G.json', 'ieee39': 'analiz_kumesi_kilidi_ieee39_ek_G_{v8}.json'}
CODE_FILES = {'graph_code': 'generator/export_graph.py', 'audit_code': 'generator/audit_graph.py', 'loader_code': 'generator/pyg_loader.py'}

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

def check_preconditions(system, gdir, root):
    need(os.path.isdir(gdir), f'graf klasörü yok: {gdir}')
    entries = sorted(os.listdir(gdir))
    subs = [e for e in entries if os.path.isdir(os.path.join(gdir, e))]
    need(not subs, f'graf klasöründe alt klasör var: {subs}')
    for fn in ('manifest.json', 'audit.json', 'audit_access_log.jsonl', 'access_log.jsonl'): need(fn in entries, f'graf klasöründe {fn} yok')
    need(not any(e.startswith('analiz_kumesi_kilidi') for e in entries), 'kilit dosyası graf klasörünün içinde olamaz')
    man = jload(os.path.join(gdir, 'manifest.json')); aud = jload(os.path.join(gdir, 'audit.json'))
    # denetim
    need(aud.get('pass_') is True, 'audit.json pass_ true değil')
    need(aud.get('synthetic') is not True, 'audit.json sentetik denetim (synthetic true)')
    need(aud.get('system') == system, f"audit.json sistemi ({aud.get('system')}) ≠ {system}")
    need(os.path.basename(str(aud.get('graph_dir', '')).rstrip('/\\')) == os.path.basename(os.path.abspath(gdir)), 'audit.json başka bir graf klasörünü denetlemiş')
    fpr = (aud.get('checks') or {}).get('features_primary_rows')
    need(isinstance(fpr, dict) and fpr.get('pass_') is True, 'audit.json checks.features_primary_rows yok ya da geçmedi')
    per = fpr.get('per_stage') or {}
    need(len(per) > 0, 'audit.json features_primary_rows.per_stage boş (satır eşitliği denetlenmemiş)')
    skipped = [s for s, v in per.items() if not isinstance(v, dict) or 'skipped' in v]
    need(not skipped, f'audit.json features_primary_rows aşama(lar)ı atlanmış (denetim --groups ile kısmi koştu): {skipped}')
    need(man.get('groups_spec') == 'all', f"manifest.json groups_spec = {man.get('groups_spec')!r} (tüm gruplar gerekir)")
    need(man.get('system') == system, f"manifest.json sistemi ({man.get('system')}) ≠ {system}")
    need(man.get('stages') and sorted(man['stages']) == ['a', 'b'], 'manifest.json aşamaları a ve b değil')
    # denetim koşusunun kilide bağlanması (B-L2): audit.json code_sha256 = diskteki generator/audit_graph.py SHA'sı; denetim günlüğündeki graf dosyası SHA'ları diskle aynı
    ap_ = os.path.join(root, CODE_FILES['audit_code']); need(os.path.exists(ap_), 'generator/audit_graph.py yok')
    cur_audit_sha = sha_file(ap_); a_sha = aud.get('code_sha256')
    need(isinstance(a_sha, str) and len(a_sha) == 64, 'audit.json code_sha256 yok')
    need(a_sha == cur_audit_sha, 'audit.json code_sha256 diskteki generator/audit_graph.py SHA değeriyle uyuşmuyor (denetim koşusundan sonra denetçi değişmiş)')
    audited = {}
    for ln, line in enumerate(open(os.path.join(gdir, 'audit_access_log.jsonl'), encoding='utf-8'), 1):
        if not line.strip(): continue
        try: e = json.loads(line)
        except ValueError: raise Refuse(f'audit_access_log.jsonl satır {ln} çözümlenemedi')
        pth = e.get('path'); sh = e.get('sha256')
        if not isinstance(pth, str) or not isinstance(sh, str): continue
        full = pth if os.path.isabs(pth) else os.path.join(root, pth)
        if os.path.normcase(os.path.abspath(os.path.dirname(full))) == os.path.normcase(os.path.abspath(gdir)):
            audited.setdefault(os.path.basename(full), set()).add(sh)
    for fn in entries:
        if fn in ('audit.json', 'audit_access_log.jsonl'): continue          # denetimin kendi çıktıları
        need(fn in audited, f'audit_access_log.jsonl graf dosyasını kaydetmemiş (denetlenmemiş): {fn}')
        need(audited[fn] == {sha_file(os.path.join(gdir, fn))}, f'denetlenen graf dosyası SHA diskteki ile uyuşmuyor (denetimden sonra değişmiş): {fn}')
    # kilitler
    locks = man.get('locks') or {}
    need(len(locks) == 3, f'manifest.json locks 3 kilit içermeli (kök, Sa, Sb): {list(locks)}')
    for rel, sha in locks.items():
        p = os.path.join(root, rel); need(os.path.exists(p), f'manifest.json kilit dosyası diskte yok: {rel}')
        need(sha_file(p) == sha, f'manifest.json kilit SHA diskteki ile uyuşmuyor: {rel}')
    root_rel = [r for r in locks if '_ek_' not in os.path.basename(r)]; sa_rel = [r for r in locks if '_ek_Sa' in os.path.basename(r)]; sb_rel = [r for r in locks if '_ek_Sb' in os.path.basename(r)]
    need(len(root_rel) == 1 and len(sa_rel) == 1 and len(sb_rel) == 1, 'manifest.json locks kök/Sa/Sb olarak ayrıştırılamadı')
    # manifest.files SHA'ları
    files_disk = {e: sha_file(os.path.join(gdir, e)) for e in entries}
    for fn, sha in (man.get('files') or {}).items():
        need(fn in files_disk and files_disk[fn] == sha, f'manifest.json files SHA diskteki ile uyuşmuyor: {fn}')
    need(len(man.get('files') or {}) > 0, 'manifest.json files boş')
    v8 = str(man.get('source_v8') or ''); need(len(v8) == 8, 'manifest.json source_v8 yok')
    return man, aud, files_disk, dict(root=root_rel[0], sa=sa_rel[0], sb=sb_rel[0]), v8, cur_audit_sha

def build_lock(system, gdir, root, man, aud, files_disk, lk, v8, gate, decisions, open_items, audit_sha):
    try: rel_g = os.path.relpath(os.path.abspath(gdir), root).replace(os.sep, '/')
    except ValueError: rel_g = '..'                                  # farklı sürücü
    if rel_g.startswith('..'): rel_g = os.path.abspath(gdir).replace(os.sep, '/')
    code = {}
    for k, rel in CODE_FILES.items():
        p = os.path.join(root, rel); code[k] = sha_file(p) if os.path.exists(p) else None
    need(code['audit_code'] == audit_sha, 'generator/audit_graph.py SHA denetim sırasında değişti')
    need(man.get('code_sha256') == code['graph_code'], 'manifest.json code_sha256 diskteki generator/export_graph.py SHA değeriyle uyuşmuyor (dışa aktarımdan sonra dönüştürücü değişmiş)')
    writer = os.path.abspath(__file__)
    L = dict(locked_at=time.strftime('%Y-%m-%d %H:%M:%S'), scope=f'{system.upper()} graf eki (G): graf veri ürünü; kaynak statik sürüm8 {v8}; kaynak kilitlerin türev eki',
             system=system, source_v8=v8,
             parent_lock=lk['sb'], parent_lock_sha=man['locks'][lk['sb']], root_lock=lk['root'], root_lock_sha=man['locks'][lk['root']],
             sa_lock=lk['sa'], sa_lock_sha=man['locks'][lk['sa']], sb_lock=lk['sb'], sb_lock_sha=man['locks'][lk['sb']],
             graph_dir=rel_g, graph_files=files_disk, n_graph_files=len(files_disk),
             graph_code_sha256=man.get('code_sha256'), graph_code_file=man.get('code_file', 'generator/export_graph.py'),
             graph_code_current_sha_matches=bool(man.get('code_sha256') == code['graph_code']),
             audit_code_sha256=audit_sha, audit_code_file=CODE_FILES['audit_code'], loader_code_sha256=code['loader_code'],
             audit_pass=True, audit_n_checks=aud.get('n_checks'), audit_covers_all_groups=True, groups_spec=man.get('groups_spec'), n_groups=len(man.get('group_ids') or []),
             plan_sha256=man.get('plan_sha256'),
             gate=gate, decisions=decisions, open_items=list(open_items),
             writer='generator/write_lock_graph.py', writer_sha256=sha_file(writer))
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
    ap = argparse.ArgumentParser(description='graf eki kilit yazıcısı')
    ap.add_argument('--system', required=True, choices=['ieee14', 'ieee39']); ap.add_argument('--graph-dir', required=True)
    ap.add_argument('--gate', required=True, help='gate metni'); ap.add_argument('--decisions', required=True, help='kararlar metni (boş olamaz)')
    ap.add_argument('--open-item', action='append', default=[]); ap.add_argument('--dry', action='store_true')
    ap.add_argument('--lock-dir', default=None, help='çıktı klasörü (varsayılan: <root>/on_kayit)'); ap.add_argument('--root', default=PROJ, help='depo kökü (manifest kilit yollarının çözümü)')
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root); gdir = os.path.abspath(a.graph_dir); ldir = os.path.abspath(a.lock_dir) if a.lock_dir else os.path.join(root, 'on_kayit')
    need(a.gate.strip() != '', '--gate boş olamaz'); need(a.decisions.strip() != '', '--decisions boş olamaz')
    need(gdir != ldir and not ldir.startswith(gdir + os.sep), 'kilit klasörü graf klasörünün içinde/aynı olamaz')
    man, aud, files_disk, lk, v8, audit_sha = check_preconditions(a.system, gdir, root)
    out = os.path.join(ldir, OUT_NAME[a.system].format(v8=v8))
    need(not os.path.exists(out), f'çıktı kilit dosyası zaten var, üzerine yazılmaz: {out}')
    L = build_lock(a.system, gdir, root, man, aud, files_disk, lk, v8, a.gate, a.decisions, a.open_item, audit_sha)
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
