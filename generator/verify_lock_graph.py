"""Graf eki kilidi (_ek_G) bagimsiz dogrulayicisi (plan_taslak/GRAF_VERI_EKI_PLANI.md §5). verify_locks.py / verify_locks39.py DEGISTIRILMEZ; bu dosya onlarin graf eki esleniktir.
Yalniz standart kutuphane. audit_graph.py'yi ve export_graph.py'yi ICE AKTARMAZ (yalniz disktaki SHA'larini hesaplar).

Kullanim:  python verify_lock_graph.py [--root DIR] [--runs-root DIR] [--require ieee14,ieee39]
           python verify_lock_graph.py --selftest [--workdir DIR]       (sentetik kilit + graf klasoru + bozulmalar)
  --root        depo koku (varsayilan: bu dosyanin ust klasoru)
  --runs-root   runs/ klasorunun yeri (varsayilan: <root>/runs); kilitteki 'runs/...' yollari buraya eslenir
  --require     bu sistemler icin _ek_G kilidi ZORUNLU (yoksa hata). Zorunlu olmayan sistemin kilidi yoksa "henuz yazilmadi" denir, hata sayilmaz;
                VAR olan kilit her zaman tam dogrulanir.
Aranan dosyalar: on_kayit/analiz_kumesi_kilidi_<sistem>_ek_G*.json  (ieee14: ..._ek_G.json; ieee39: ..._ek_G_<v8>.json)
Her kilit icin:
  1. Zorunlu anahtarlar (write_lock_graph.py'nin yazdigi sema): system, source_v8, graph_dir, graph_files (dosya adi -> SHA-256), graph_code_sha256, audit_code_sha256,
     gate, decisions (bos: HATA; bos dize, yalniz bosluk, bos liste ya da hic dolu metin ogesi olmayan liste), open_items, writer, writer_sha256; kok kilit + Sa + Sb ek kilidi (root_lock/sa_lock/sb_lock + *_sha; parent_lock = sb_lock).
     audit_pass true, audit_covers_all_groups true, groups_spec 'all', n_graph_files = len(graph_files).
  2. graph_dir'deki her dosyanin SHA'si diskle ayni; kilitte olmayan fazladan dosya yok; kilitte olup diskte olmayan dosya yok.
  3. Kayitli kok/Sa/Sb kilit SHA'lari diskle ayni.
  4. Graf klasorunde audit.json var ve pass_ = true; audit.json 'code_sha256' = kilitteki audit_code_sha256 (HATA: denetim kosusuna baglanti);
     manifest.json 'code_sha256' (varsa) = graph_code_sha256.
  4b. audit_access_log.jsonl: graf klasorundeki her dosya (audit.json ve audit_access_log.jsonl haric) denetim gunlugunde kayitli ve kayitli SHA diskle ayni
      (denetim, kilitlenen dosyalari okumus ve sonradan degismemis). Gunluk de graph_files icinde SHA ile kilitlidir (denetim 2).
      Esleme (konumdan bagimsiz): mutlaklik saf islevle belirlenir (ters egik cizgi -> '/', sonra '^[A-Za-z]:/' ya da '^/'; os.path.isabs kullanilmaz).
      (a) girdinin ust klasoru yerel graf klasoruyle ayni -> eslenir (eski kural).
      (b) degilse ve girdi mutlaksa: ust klasor '/' + graph_dir (goreli, '/'li, sondaki '/' atilmis) ile buyuk/kucuk harf duyarsiz biterse
          girdi bu graf klasorune eslenir; dosya adi son '/'den sonraki parcadir; onek = bu kuyruktan onceki kisim. graph_dir mutlaksa (b) uygulanmaz.
      Onek tekligi: kuyruk kosulunu saglayan BUTUN mutlak girdilerin onekleri ((a) ya da (b) farketmez, casefold) tek olmali; degilse HATA.
      (b) ile eslenen girdi varsa bilgi satiri 'NOT  <kilit>: <n> denetim gunlugu girdisi kayitli kokten (<onek>) depo kokune eslendi' basilir
      (uyari degildir). Bag dosya adi + SHA ile kurulur; kayitli kok oneki kanit degeri tasimaz.
  5. Kimlik: kilidin 'system' degeri dosya adindaki sistemle ayni; IEEE39'da dosya adi son eki = source_v8; manifest.json 'system' ve 'source_v8' kilidinkiyle ayni.
  6. audit_code_sha256 = disk'teki generator/audit_graph.py SHA'si. FARKLIYSA UYARI (kod kilitten sonra degismis) — hata degil.
     graph_code_sha256 / writer_sha256 de disktekiyle farkliysa ayni sekilde uyari.
Cikis 0 = tum denetimler gecti (uyarilar olabilir); 1 = en az bir hata.
"""
import argparse, hashlib, json, os, re, shutil, sys, tempfile

HEX64 = re.compile(r'[0-9a-f]{64}')
SYSTEMS = ('ieee14', 'ieee39')
LOCKPATH = re.compile(r'on_kayit/analiz_kumesi_kilidi_[A-Za-z0-9_]+\.json$')
REQ_KEYS = ('system', 'source_v8', 'graph_dir', 'graph_files', 'graph_code_sha256', 'audit_code_sha256', 'gate', 'decisions', 'open_items', 'writer', 'writer_sha256')
REQ_HEX = ('graph_code_sha256', 'audit_code_sha256', 'writer_sha256')
DRIVE_ABS = re.compile(r'[A-Za-z]:/')


def slashes(p):
    return p.replace('\\', '/')


def is_abs_path(p):
    """Platformdan bagimsiz mutlaklik: ters egik cizgiler '/'ye cevrildikten sonra '^[A-Za-z]:/' ya da '^/' ile baslayan yol mutlaktir."""
    q = slashes(p)
    return bool(DRIVE_ABS.match(q)) or q.startswith('/')


def sha_of(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''): h.update(blk)
    return h.hexdigest()


def lock_pairs(J):
    """Kilit JSON'undaki (on_kayit/analiz_kumesi_kilidi_*.json yolu, sha) ciftleri: {yol: sha}, <x>/<x>_sha, <x>_path/<x>_sha, {path, sha256} bicimleri."""
    out = []
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(k, str) and LOCKPATH.search(k.replace('\\', '/')) and isinstance(v, str) and HEX64.fullmatch(v): out.append((k.replace('\\', '/'), v))
                elif isinstance(v, str) and LOCKPATH.search(v.replace('\\', '/')):
                    base = re.sub(r'_(path|file|yol)$', '', str(k)); cand = None
                    for sk, sv in o.items():
                        if sk != k and isinstance(sv, str) and HEX64.fullmatch(sv) and 'sha' in str(sk).lower() and str(sk).startswith(base): cand = sv
                    if cand is None:
                        for sk in ('sha256', 'sha'):
                            if isinstance(o.get(sk), str) and HEX64.fullmatch(o[sk]): cand = o[sk]
                    out.append((v.replace('\\', '/'), cand))
                else: walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(J); return out


def find_files_dict(J):
    v = J.get('graph_files')
    return v if isinstance(v, dict) else None


def verify(root, runs, require, out=print):
    """Doner (ok, uyarilar). Tum denetim sonuclarini out() ile yazar."""
    bad, warns = [], []
    def P(rel):
        rel = rel.replace('\\', '/')
        return os.path.join(runs, rel[len('runs/'):]) if rel.startswith('runs/') else os.path.join(root, rel)
    release = set()
    rp = os.path.join(root, 'data_release_sha256.json')
    if os.path.exists(rp):
        try: release = set(json.load(open(rp, encoding='utf-8')))
        except Exception: pass
    n_locks = 0
    for system in SYSTEMS:
        d = os.path.join(root, 'on_kayit')
        pat = r'analiz_kumesi_kilidi_ieee14_ek_G\.json' if system == 'ieee14' else r'analiz_kumesi_kilidi_ieee39_ek_G_[0-9a-f]{8}\.json'
        found = sorted(f for f in (os.listdir(d) if os.path.isdir(d) else []) if re.fullmatch(pat, f))
        if not found:
            if system in require: bad.append(f'{system}: _ek_G kilidi yok (--require)')
            else: out(f'{system}: _ek_G kilidi henuz yazilmadi (zorunlu degil)')
            continue
        for fn in found:
            n_locks += 1; tag = f'{system}/{fn}'; b0 = len(bad)
            try: J = json.load(open(os.path.join(d, fn), encoding='utf-8'))
            except Exception as ex: bad.append(f'{tag}: kilit okunamadi {ex!r}'); continue
            if not isinstance(J, dict): bad.append(f'{tag}: kilit bir sozluk degil'); continue
            # 1. yapi
            for k in REQ_KEYS:
                if k not in J: bad.append(f'{tag}: zorunlu anahtar yok: {k}')
            for k in REQ_HEX:
                if k in J and not (isinstance(J[k], str) and HEX64.fullmatch(J[k])): bad.append(f'{tag}: {k} gecerli SHA-256 degil')
            if 'gate' in J and not (isinstance(J['gate'], (str, list)) and len(J['gate']) > 0): bad.append(f'{tag}: gate bos')
            if 'decisions' in J:
                if not isinstance(J['decisions'], (str, list)): bad.append(f'{tag}: decisions metin/liste degil')
                elif not any(isinstance(x, str) and x.strip() for x in ([J['decisions']] if isinstance(J['decisions'], str) else J['decisions'])): bad.append(f'{tag}: decisions bos')
            # kimlik (N-L1)
            if J.get('system') != system: bad.append(f'{tag}: kilitteki system {J.get("system")!r} ≠ dosya adindaki sistem {system!r}')
            v8 = J.get('source_v8')
            if not (isinstance(v8, str) and re.fullmatch(r'[0-9a-f]{8}', v8)): bad.append(f'{tag}: source_v8 8 haneli hex degil: {v8!r}')
            elif system == 'ieee39':
                m_ = re.fullmatch(r'analiz_kumesi_kilidi_ieee39_ek_G_([0-9a-f]{8})\.json', fn)
                if not m_ or m_.group(1) != v8: bad.append(f'{tag}: dosya adi son eki ≠ kilitteki source_v8 ({v8})')
            if J.get('audit_pass') is not True: bad.append(f'{tag}: audit_pass true degil')
            if J.get('audit_covers_all_groups') is not True: bad.append(f'{tag}: audit_covers_all_groups true degil')
            if J.get('groups_spec') != 'all': bad.append(f'{tag}: groups_spec {J.get("groups_spec")!r} (all olmali)')
            if isinstance(J.get('graph_files'), dict) and J.get('n_graph_files') != len(J['graph_files']): bad.append(f'{tag}: n_graph_files ≠ len(graph_files)')
            if 'open_items' in J and not isinstance(J['open_items'], list): bad.append(f'{tag}: open_items liste degil')
            if 'writer' in J and not (isinstance(J['writer'], str) and J['writer']): bad.append(f'{tag}: writer bos')
            if 'locked_at' not in J: warns.append(f'{tag}: locked_at yok')
            pairs = lock_pairs(J)
            want = {'root': lambda n: n == f'analiz_kumesi_kilidi_{system}.json', 'Sa': lambda n: n.startswith(f'analiz_kumesi_kilidi_{system}_ek_Sa'), 'Sb': lambda n: n.startswith(f'analiz_kumesi_kilidi_{system}_ek_Sb')}
            roles = {r: sorted({p for p in pairs if f(os.path.basename(p[0]))}, key=str) for r, f in want.items()}
            for r, ps in roles.items():
                if len(ps) != 1: bad.append(f'{tag}: {r} kilidi icin {len(ps)} (yol, SHA) cifti bulundu (beklenen 1)'); continue
                path, h = ps[0]
                if not (isinstance(h, str) and HEX64.fullmatch(h)): bad.append(f'{tag}: {r} kilidi ({path}) icin SHA yok/gecersiz'); continue
                fp = P(path)
                if not os.path.isfile(fp): bad.append(f'{tag}: {r} kilit dosyasi diskte yok: {path}'); continue
                if sha_of(fp) != h: bad.append(f'{tag}: {r} kilit SHA uyusmuyor: {path}')
            # 2. graf klasoru
            files = find_files_dict(J)
            gd_rel = J.get('graph_dir')
            if 'parent_lock' in J:
                sbp = roles['Sb'][0] if len(roles['Sb']) == 1 else None
                if sbp is None or (str(J['parent_lock']).replace('\\', '/'), J.get('parent_lock_sha')) != sbp: bad.append(f'{tag}: parent_lock/parent_lock_sha Sb kilidiyle ayni degil')
            if isinstance(gd_rel, str) and files is not None:
                gd = P(gd_rel)
                if not os.path.isdir(gd): bad.append(f'{tag}: graph_dir diskte yok: {gd_rel}')
                else:
                    if not gd_rel.replace('\\', '/').rstrip('/').split('/')[-1].startswith(system): warns.append(f'{tag}: graph_dir adi sistemle baslamiyor: {gd_rel}')
                    ondisk = {f for f in os.listdir(gd) if os.path.isfile(os.path.join(gd, f))}
                    sub = [f for f in os.listdir(gd) if os.path.isdir(os.path.join(gd, f))]
                    if sub: bad.append(f'{tag}: graph_dir icinde alt klasor var: {sorted(sub)[:3]}')
                    extra = sorted(ondisk - set(files))
                    if extra: bad.append(f'{tag}: kilitte olmayan fazladan dosya: {extra[:5]}{"..." if len(extra) > 5 else ""} (n={len(extra)})')
                    for name, h in files.items():
                        fp = os.path.join(gd, name)
                        if not (isinstance(h, str) and HEX64.fullmatch(h)): bad.append(f'{tag}: {name} icin SHA gecersiz'); continue
                        if not os.path.isfile(fp):
                            if f'{gd_rel.rstrip("/")}/{name}' in release: continue       # arsivde (data_release_sha256.json)
                            bad.append(f'{tag}: kilitte listeli dosya diskte yok: {name}'); continue
                        if sha_of(fp) != h: bad.append(f'{tag}: SHA uyusmuyor: {name}')
                    # 4. denetim sonucu ve manifest
                    ap = os.path.join(gd, 'audit.json')
                    if not os.path.isfile(ap): bad.append(f'{tag}: graf klasorunde audit.json yok')
                    else:
                        try:
                            AJ = json.load(open(ap, encoding='utf-8'))
                            if AJ.get('pass_') is not True: bad.append(f'{tag}: audit.json pass_ true degil')
                            if AJ.get('system') not in (None, system): bad.append(f'{tag}: audit.json sistemi ≠ {system}')
                            if not (isinstance(AJ.get('code_sha256'), str) and HEX64.fullmatch(AJ['code_sha256'])): bad.append(f'{tag}: audit.json code_sha256 yok (denetim kodu kosuya baglanmamis)')
                            elif AJ['code_sha256'] != J.get('audit_code_sha256'): bad.append(f'{tag}: audit.json code_sha256 ≠ kilitteki audit_code_sha256 (kilitteki denetim kodu denetim kosusunu uretmedi)')
                        except Exception as ex: bad.append(f'{tag}: audit.json okunamadi {ex!r}')
                    mp = os.path.join(gd, 'manifest.json')
                    if os.path.isfile(mp):
                        try:
                            MJ = json.load(open(mp, encoding='utf-8')); mc = MJ.get('code_sha256')
                            if mc is not None and mc != J.get('graph_code_sha256'): bad.append(f'{tag}: manifest.json code_sha256 ≠ kilitteki graph_code_sha256')
                            if MJ.get('system') != J.get('system'): bad.append(f'{tag}: manifest.json system {MJ.get("system")!r} ≠ kilit {J.get("system")!r}')
                            if MJ.get('source_v8') != J.get('source_v8'): bad.append(f'{tag}: manifest.json source_v8 {MJ.get("source_v8")!r} ≠ kilit {J.get("source_v8")!r}')
                        except Exception as ex: bad.append(f'{tag}: manifest.json okunamadi {ex!r}')
                    alp = os.path.join(gd, 'audit_access_log.jsonl')
                    if os.path.isfile(alp):
                        audited = {}; prefixes = {}; n_b = 0
                        gtail = None if is_abs_path(gd_rel) else '/' + slashes(gd_rel).rstrip('/')
                        gd_here = os.path.normcase(os.path.abspath(gd))
                        try:
                            for ln, line in enumerate(open(alp, encoding='utf-8'), 1):
                                if not line.strip(): continue
                                e_ = json.loads(line); pth = e_.get('path'); sh_ = e_.get('sha256')
                                if not isinstance(pth, str) or not isinstance(sh_, str): continue
                                absolute = is_abs_path(pth)
                                full = pth if absolute else P(pth)
                                q = slashes(pth); parent, _, name = q.rpartition('/')
                                tail_ok = absolute and gtail is not None and len(parent) >= len(gtail) and parent[-len(gtail):].casefold() == gtail.casefold()
                                if tail_ok:
                                    pre = parent[:len(parent) - len(gtail)]; prefixes.setdefault(pre.casefold(), pre)
                                if os.path.normcase(os.path.abspath(os.path.dirname(full))) == gd_here: audited.setdefault(os.path.basename(full), set()).add(sh_)      # (a)
                                elif tail_ok: audited.setdefault(name, set()).add(sh_); n_b += 1                                                                         # (b)
                        except Exception as ex: bad.append(f'{tag}: audit_access_log.jsonl okunamadi {ex!r}')
                        if len(prefixes) > 1: bad.append(f'{tag}: audit_access_log.jsonl birden fazla kayitli kok onegi: {sorted(prefixes.values())}')
                        if n_b > 0: out(f'NOT  {tag}: {n_b} denetim gunlugu girdisi kayitli kokten ({", ".join(sorted(prefixes.values()))}) depo kokune eslendi')
                        for fn_ in sorted(ondisk - {'audit.json', 'audit_access_log.jsonl'}):
                            if fn_ not in audited: bad.append(f'{tag}: audit_access_log.jsonl graf dosyasini kaydetmemis: {fn_}')
                            elif audited[fn_] != {sha_of(os.path.join(gd, fn_))}: bad.append(f'{tag}: denetlenen graf dosyasi SHA diskle uyusmuyor (denetimden sonra degismis): {fn_}')
                    if 'access_log.jsonl' not in files: bad.append(f'{tag}: access_log.jsonl kilitte yok (plan §5: kilit access_log.jsonl\'i tasir)')
            else: bad.append(f'{tag}: graph_files sozlugu bulunamadi / graph_dir gecersiz')
            # 5. kod SHA'lari (uyari)
            for key, rel in (('audit_code_sha256', 'generator/audit_graph.py'), ('graph_code_sha256', 'generator/export_graph.py'), ('writer_sha256', J.get('writer') if isinstance(J.get('writer'), str) else 'generator/write_lock_graph.py')):
                fp = os.path.join(root, rel)
                if isinstance(J.get(key), str) and HEX64.fullmatch(J[key]):
                    if not os.path.isfile(fp): warns.append(f'{tag}: {rel} diskte yok, {key} dogrulanamadi')
                    elif sha_of(fp) != J[key]:
                        warns.append(f'UYARI {tag}: {key} ({J[key][:12]}…) ≠ disktaki {rel} ({sha_of(fp)[:12]}…): kod kilitten sonra DEGISMIS' + (' (denetim kodu: kilit, bu denetimle uretilmedi)' if key == 'audit_code_sha256' else ''))
            out(f'{"FAIL" if len(bad) > b0 else "PASS"}  {tag}')
    for w in warns: out('WARN  ' + w)
    for b in bad: out('FAIL  ' + b)
    out(f'verify_lock_graph: {n_locks} kilit dogrulandi, {len(bad)} hata, {len(warns)} uyari')
    return not bad, warns


# ------------------------------------------------------------ oz sinama (yazici -> dogrulayici uctan uca)
HERE = os.path.dirname(os.path.abspath(__file__))


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(data if isinstance(data, bytes) else json.dumps(data, indent=1).encode())


def build_synth(base, systems=('ieee14', 'ieee39')):
    """Sentetik depo kokunde: kok/Sa/Sb kilitleri, graf klasoru (tum-grup sentetik audit.json, manifest.json) ve GERCEK write_lock_graph.py ile yazilmis _ek_G kilidi."""
    import random, subprocess
    rnd = random.Random(7)
    os.makedirs(os.path.join(base, 'on_kayit')); os.makedirs(os.path.join(base, 'generator'))
    for f in ('audit_graph.py', 'write_lock_graph.py'): shutil.copy(os.path.join(HERE, f), os.path.join(base, 'generator', f))      # gercek kopyalar (SHA'lar tutarli)
    _write(os.path.join(base, 'generator', 'export_graph.py'), b'# sentetik export_graph\n')
    code = sha_of(os.path.join(base, 'generator', 'export_graph.py')); acode = sha_of(os.path.join(base, 'generator', 'audit_graph.py'))
    v8s = dict(ieee14='0411896d', ieee39='abcd1234')
    for system in systems:
        v8 = v8s[system]; sfx = '' if system == 'ieee14' else f'_{v8}'
        lk = {'root': f'analiz_kumesi_kilidi_{system}.json', 'sa': f'analiz_kumesi_kilidi_{system}_ek_Sa{"39" if system == "ieee39" else ""}{sfx}.json',
              'sb': f'analiz_kumesi_kilidi_{system}_ek_Sb{"39" if system == "ieee39" else ""}{sfx}.json'}
        for n in lk.values(): _write(os.path.join(base, 'on_kayit', n), dict(sentetik=n, x=rnd.random()))
        gd = os.path.join(base, 'runs', f'{system}_graph_v1')
        for n in ('graph_static.npz', 'graph_records_sa_g0.npz', 'channel_map.json', 'graph_schema_1.0.json', 'norm_train.json', 'report.json', 'access_log.jsonl', 'audit_access_log.jsonl'):
            _write(os.path.join(gd, n), bytes(rnd.getrandbits(8) for _ in range(300)))
        data_files = {f: sha_of(os.path.join(gd, f)) for f in ('graph_static.npz', 'graph_records_sa_g0.npz', 'channel_map.json', 'graph_schema_1.0.json', 'norm_train.json')}
        locks = {f'on_kayit/{n}': sha_of(os.path.join(base, 'on_kayit', n)) for n in lk.values()}
        _write(os.path.join(gd, 'manifest.json'), dict(system=system, source_v8=v8, stages=['a', 'b'], groups_spec='all', group_ids=[0, 1], files=data_files, locks=locks,
                                                       code_sha256=code, code_file='generator/export_graph.py', plan_sha256='0' * 64))
        _write(os.path.join(gd, 'audit.json'), dict(pass_=True, synthetic=False, system=system, graph_dir=f'{system}_graph_v1', n_checks=16, code_sha256=acode,
                                                    checks=dict(features_primary_rows=dict(pass_=True, per_stage=dict(a=dict(count_equal=True), b=dict(count_equal=True))))))
        with open(os.path.join(gd, 'audit_access_log.jsonl'), 'w', encoding='utf-8') as fo:      # denetimin okudugu her graf dosyasi (audit.json / kendisi haric)
            for fn_ in sorted(os.listdir(gd)):
                if fn_ not in ('audit.json', 'audit_access_log.jsonl'): fo.write(json.dumps(dict(path=f'runs/{system}_graph_v1/{fn_}', sha256=sha_of(os.path.join(gd, fn_)), role='audit-read')) + '\n')
        r = subprocess.run([sys.executable, os.path.join(base, 'generator', 'write_lock_graph.py'), '--system', system, '--graph-dir', gd, '--root', base,
                            '--lock-dir', os.path.join(base, 'on_kayit'), '--gate', 'sentetik gate metni', '--decisions', 'sentetik kararlar', '--open-item', 'sentetik acik madde'],
                           capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'))
        if r.returncode != 0: raise RuntimeError(f'write_lock_graph.py {system} basarisiz: {r.stdout} {r.stderr}')
    return base


def _edit(path, fn):
    J = json.load(open(path, encoding='utf-8')); fn(J); json.dump(J, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def selftest(work):
    res = []; fails = []
    def run(base, require=()):
        lines = []; ok, warns = verify(base, os.path.join(base, 'runs'), require, out=lines.append); return ok, warns, lines
    base0 = os.path.join(work, 'base')
    try: build_synth(base0)
    except Exception as ex: print('FAIL yazici -> sentetik kilit uretimi:', ex); return 1
    lockp = lambda b, sy='ieee14': os.path.join(b, 'on_kayit', 'analiz_kumesi_kilidi_ieee14_ek_G.json' if sy == 'ieee14' else 'analiz_kumesi_kilidi_ieee39_ek_G_abcd1234.json')
    gdp = lambda d, sy='ieee14': os.path.join(d, 'runs', f'{sy}_graph_v1')
    def rehash(d, sy, name):                         # kilitteki graph_files SHA'sini yeniden hesapla (yalniz hedef kurali denemek icin)
        _edit(lockp(d, sy), lambda J: J['graph_files'].__setitem__(name, sha_of(os.path.join(gdp(d, sy), name))))
    ok, warns, lines = run(base0, ('ieee14', 'ieee39')); res.append(('yazici -> dogrulayici: iki sistemin gercek yazici kilidi PASS (uyari yok)', ok and not warns))
    J = json.load(open(lockp(base0), encoding='utf-8'))
    res.append(('yazici sema anahtarlari (graph_files, root_lock, sa_lock, sb_lock, parent_lock, system, source_v8) mevcut', all(k in J for k in ('graph_files', 'root_lock', 'sa_lock', 'sb_lock', 'parent_lock', 'system', 'source_v8'))))
    d = os.path.join(work, 'm_nolock'); shutil.copytree(base0, d); os.remove(lockp(d, 'ieee39'))
    ok, warns, lines = run(d, ('ieee14', 'ieee39')); res.append(('--require ieee39 ve ieee39 kilidi yok: FAIL', not ok and any('ieee39' in l and '--require' in l for l in lines)))
    ok, warns, lines = run(d, ()); res.append(('--require yok: ieee39 yoklugu hata degil', ok and any('henuz yazilmadi' in l for l in lines)))
    def mut(name, fn, expect, expect_ok=False, expect_warn=None, sy='ieee14'):
        d = os.path.join(work, 'm_' + name); shutil.copytree(base0, d); fn(d); ok_, warns_, lines_ = run(d, (sy,))
        good = (ok_ == expect_ok) and (expect is None or any(expect in l for l in lines_ if l.startswith('FAIL'))) and (expect_warn is None or any(expect_warn in w for w in warns_))
        res.append((f'bozulma {name}: ' + ('PASS beklenir' if expect_ok else f'FAIL beklenir ({expect})') + ('' if expect_warn is None else f'; uyari "{expect_warn}"'), good))
    mut('tampered_graph_file', lambda d: open(os.path.join(gdp(d), 'graph_static.npz'), 'ab').write(b'x'), 'SHA uyusmuyor: graph_static.npz')
    mut('extra_file', lambda d: open(os.path.join(gdp(d), 'ekstra.txt'), 'w').write('x'), 'fazladan dosya')
    mut('missing_file', lambda d: os.remove(os.path.join(gdp(d), 'norm_train.json')), 'diskte yok: norm_train.json')
    mut('tampered_root_lock', lambda d: open(os.path.join(d, 'on_kayit', 'analiz_kumesi_kilidi_ieee14.json'), 'w').write('{"degisti": 1}'), 'root kilit SHA uyusmuyor')
    mut('tampered_sa_lock', lambda d: open(os.path.join(d, 'on_kayit', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json'), 'ab').write(b' '), 'Sa kilit SHA uyusmuyor')
    for k in ('gate', 'audit_code_sha256', 'writer_sha256', 'graph_files', 'system', 'source_v8'):
        mut(f'missing_key_{k}', lambda d, k=k: _edit(lockp(d), lambda J: J.pop(k)), f'zorunlu anahtar yok: {k}')
    mut('old_schema_key_files_only', lambda d: _edit(lockp(d), lambda J: J.__setitem__('files', J.pop('graph_files'))), 'zorunlu anahtar yok: graph_files')
    mut('missing_sb_lock_ref', lambda d: _edit(lockp(d), lambda J: (J.pop('sb_lock'), J.pop('sb_lock_sha'), J.pop('parent_lock'), J.pop('parent_lock_sha'))), 'Sb kilidi icin 0')
    mut('parent_lock_differs', lambda d: _edit(lockp(d), lambda J: J.__setitem__('parent_lock', J['sa_lock'])), 'parent_lock')
    mut('bad_hex_value', lambda d: _edit(lockp(d), lambda J: J.__setitem__('graph_code_sha256', 'zz')), 'graph_code_sha256 gecerli SHA-256 degil')
    mut('n_graph_files_wrong', lambda d: _edit(lockp(d), lambda J: J.__setitem__('n_graph_files', 1)), 'n_graph_files')
    mut('groups_spec_not_all', lambda d: _edit(lockp(d), lambda J: J.__setitem__('groups_spec', '0,1')), 'groups_spec')
    def audit_failed(d):          # audit.json pass_=false ve kilitteki SHA'si guncel: yalniz pass_ kuraliyla kalmali
        _edit(os.path.join(gdp(d), 'audit.json'), lambda J: J.__setitem__('pass_', False)); rehash(d, 'ieee14', 'audit.json')
    mut('audit_not_passed_hashes_consistent', audit_failed, 'audit.json pass_ true degil')
    # B-L2: audit.json code_sha256 kilitteki audit_code_sha256 ile ayni olmali
    def audit_code_other(d):
        _edit(os.path.join(gdp(d), 'audit.json'), lambda J: J.__setitem__('code_sha256', '1' * 64)); rehash(d, 'ieee14', 'audit.json')
    mut('audit_json_code_sha_differs_from_lock', audit_code_other, 'audit.json code_sha256 ≠ kilitteki audit_code_sha256')
    def audit_code_missing(d):
        _edit(os.path.join(gdp(d), 'audit.json'), lambda J: J.pop('code_sha256')); rehash(d, 'ieee14', 'audit.json')
    mut('audit_json_code_sha_missing', audit_code_missing, 'audit.json code_sha256 yok')
    mut('audit_code_changed_on_disk_warn_only', lambda d: open(os.path.join(d, 'generator', 'audit_graph.py'), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='audit_code_sha256')
    mut('writer_changed_on_disk_warn_only', lambda d: open(os.path.join(d, 'generator', 'write_lock_graph.py'), 'ab').write(b'# degisti\n'), None, expect_ok=True, expect_warn='writer_sha256')
    def alog_drop(d):             # denetim gunlugunden bir graf dosyasi cikarilir; kilitteki SHA guncellenir
        pth = os.path.join(gdp(d), 'audit_access_log.jsonl'); L_ = [l for l in open(pth, encoding='utf-8') if 'norm_train.json' not in l]; open(pth, 'w', encoding='utf-8').write(''.join(L_)); rehash(d, 'ieee14', 'audit_access_log.jsonl')
    mut('audit_log_missing_graph_file', alog_drop, 'audit_access_log.jsonl graf dosyasini kaydetmemis: norm_train.json')
    def alog_stale(d):
        pth = os.path.join(gdp(d), 'audit_access_log.jsonl'); L_ = [json.loads(l) for l in open(pth, encoding='utf-8')]; L_[0]['sha256'] = '2' * 64
        open(pth, 'w', encoding='utf-8').write(''.join(json.dumps(e) + '\n' for e in L_)); rehash(d, 'ieee14', 'audit_access_log.jsonl')
    mut('audit_log_sha_stale', alog_stale, 'denetlenen graf dosyasi SHA diskle uyusmuyor')
    # N-L1: kimlik tutarliligi
    mut('lock_system_differs_from_filename', lambda d: _edit(lockp(d), lambda J: J.__setitem__('system', 'ieee39')), 'system')
    def v8_filename(d):           # IEEE39: dosya adi son eki kilitteki source_v8'den farkli
        os.rename(lockp(d, 'ieee39'), os.path.join(d, 'on_kayit', 'analiz_kumesi_kilidi_ieee39_ek_G_deadbeef.json'))
    mut('ieee39_filename_v8_differs_from_source_v8', v8_filename, 'son eki', sy='ieee39')
    mut('lock_source_v8_differs_from_filename', lambda d: _edit(lockp(d, 'ieee39'), lambda J: J.__setitem__('source_v8', 'deadbeef')), 'son eki', sy='ieee39')
    def man_system(d):
        _edit(os.path.join(gdp(d), 'manifest.json'), lambda J: J.__setitem__('system', 'ieee39')); rehash(d, 'ieee14', 'manifest.json')
    mut('manifest_system_differs', man_system, 'manifest.json system')
    def man_v8(d):
        _edit(os.path.join(gdp(d), 'manifest.json'), lambda J: J.__setitem__('source_v8', 'deadbeef')); rehash(d, 'ieee14', 'manifest.json')
    mut('manifest_source_v8_differs', man_v8, 'manifest.json source_v8')
    # _ek_G madde 10: bos decisions HATA
    for nm, val in (('empty_str', ''), ('blank_str', '   '), ('empty_list', []), ('blank_list', ['', ' ']), ('none_item', [None])):
        mut(f'decisions_{nm}', lambda d, val=val: _edit(lockp(d), lambda J: J.__setitem__('decisions', val)), 'decisions bos')
    def mut2(name, fn, expect_ok, expect_fail=None, note=None):      # note = (n, onek): NOT satiri tam denetlenir; PASS vakalarinda uyari olmamali
        d = os.path.join(work, 'm_' + name); shutil.copytree(base0, d); fn(d); ok_, warns_, lines_ = run(d, ('ieee14',))
        notes = [l for l in lines_ if l.startswith('NOT ')]
        good = ok_ == expect_ok and (expect_fail is None or any(expect_fail in l for l in lines_ if l.startswith('FAIL')))
        if expect_ok: good = good and not warns_
        if note is None:
            if expect_ok: good = good and not notes          # FAIL vakalarinda (b) ile eslenen girdiler icin NOT satiri basilabilir

        else: good = good and notes == [f'NOT  ieee14/analiz_kumesi_kilidi_ieee14_ek_G.json: {note[0]} denetim gunlugu girdisi kayitli kokten ({note[1]}) depo kokune eslendi'] and not any(w.startswith('NOT') or 'eslendi' in w for w in warns_)
        res.append((f'{name}: ' + ('PASS' if expect_ok else f'FAIL ({expect_fail})') + ('' if note is None else f' + NOT {note}'), good))
    mut2('decisions_list_one_filled', lambda d: _edit(lockp(d), lambda J: J.__setitem__('decisions', ['karar', ''])), True)
    # 4b konumdan bagimsiz esleme
    def relog(d, newpath, stale=None):        # gunlukteki graf girdilerini yeniden yaz: newpath(i, dosya_adi) -> yol; kilitteki gunluk SHA'si yenilenir
        pth = os.path.join(gdp(d), 'audit_access_log.jsonl'); L_ = [json.loads(l) for l in open(pth, encoding='utf-8')]; n = 0
        for i, e in enumerate(L_):
            e['path'] = newpath(i, e['path'].rsplit('/', 1)[1]); n += 1
            if stale is not None and e['path'].endswith(stale): e['sha256'] = '3' * 64
        open(pth, 'w', encoding='utf-8').write(''.join(json.dumps(e) + '\n' for e in L_)); rehash(d, 'ieee14', 'audit_access_log.jsonl'); return n
    N_LOG = sum(1 for _ in open(os.path.join(gdp(base0), 'audit_access_log.jsonl'), encoding='utf-8'))
    mut2('relocated_drive_prefix', lambda d: relog(d, lambda i, f: f'E:/baska kok/runs/ieee14_graph_v1/{f}'), True, note=(N_LOG, 'E:/baska kok'))
    mut2('relocated_posix_prefix', lambda d: relog(d, lambda i, f: f'/srv/veri/runs/ieee14_graph_v1/{f}'), True, note=(N_LOG, '/srv/veri'))
    mut2('relocated_backslash', lambda d: relog(d, lambda i, f: f'E:\\baska kok\\runs\\ieee14_graph_v1\\{f}'), True, note=(N_LOG, 'E:/baska kok'))
    mut2('relocated_uppercase_tail', lambda d: relog(d, lambda i, f: f'E:/baska kok/RUNS/IEEE14_GRAPH_V1/{f}'), True, note=(N_LOG, 'E:/baska kok'))
    mut2('relocated_two_prefixes', lambda d: relog(d, lambda i, f: f'E:/kok{i % 2}/runs/ieee14_graph_v1/{f}'), False, 'birden fazla kayitli kok onegi')
    mut2('local_plus_foreign_prefix', lambda d: relog(d, lambda i, f: (slashes(os.path.abspath(d)) if i % 2 else 'E:/baska kok') + f'/runs/ieee14_graph_v1/{f}'), False, 'birden fazla kayitli kok onegi')
    mut2('foreign_tail_boundary_xruns', lambda d: relog(d, lambda i, f: f'E:/baska kok/xruns/ieee14_graph_v1/{f}'), False, 'kaydetmemis')
    mut2('foreign_subfolder', lambda d: relog(d, lambda i, f: f'E:/baska kok/runs/ieee14_graph_v1/alt/{f}'), False, 'kaydetmemis')
    mut2('foreign_other_graph_dir', lambda d: relog(d, lambda i, f: f'E:/baska kok/runs/ieee14_graph_{"v2" if f == "norm_train.json" else "v1"}/{f}'), False, 'kaydetmemis: norm_train.json')
    mut2('foreign_stale_sha', lambda d: relog(d, lambda i, f: f'E:/baska kok/runs/ieee14_graph_v1/{f}', stale='norm_train.json'), False, 'denetlenen graf dosyasi SHA diskle uyusmuyor')
    def abs_graph_dir(d):         # kilitte mutlak graph_dir: (b) uygulanmaz
        ga = slashes(os.path.abspath(gdp(d))); relog(d, lambda i, f: f'E:/baska kok/{ga}/{f}'); _edit(lockp(d), lambda J: J.__setitem__('graph_dir', os.path.abspath(gdp(d))))
    mut2('absolute_graph_dir_no_relocation', abs_graph_dir, False, 'kaydetmemis')
    mut2('relocated_prefix_case_only', lambda d: relog(d, lambda i, f: ('E:/Baska Kok' if i % 2 else 'e:/baska kok') + f'/runs/ieee14_graph_v1/{f}'), True, note=(N_LOG, 'e:/baska kok'))
    mut2('relative_foreign_tail', lambda d: relog(d, lambda i, f: f'baska/runs/ieee14_graph_v1/{f}'), False, 'kaydetmemis')
    mut2('local_absolute_no_note', lambda d: relog(d, lambda i, f: slashes(os.path.abspath(d)) + f'/runs/ieee14_graph_v1/{f}'), True)
    cls = {'E:/a': True, 'e:\\a': True, '/a': True, '\\srv\\a': True, '\\\\srv\\a': True, 'runs/a': False, 'E:a': False, 'a/b': False}
    res.append(('is_abs_path saf sinif: ' + ', '.join(f'{k!r}={v}' for k, v in cls.items()), all(is_abs_path(k) == v for k, v in cls.items())))
    print('== verify_lock_graph oz sinama (gercek write_lock_graph.py ile uctan uca) ==')
    for name, good in res:
        print(('PASS ' if good else 'FAIL ') + name)
        if not good: fails.append(name)
    print('ozet:', 'TUM BEKLENTILER KARSILANDI' if not fails else f'BASARISIZ: {fails}')
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description='Graf eki (_ek_G) kilit dogrulayicisi')
    ap.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); ap.add_argument('--runs-root', default=None)
    ap.add_argument('--require', default=''); ap.add_argument('--selftest', action='store_true'); ap.add_argument('--workdir', default=None)
    a = ap.parse_args(argv)
    if a.selftest:
        work = a.workdir or tempfile.mkdtemp(prefix='verify_lock_graph_selftest_')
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
