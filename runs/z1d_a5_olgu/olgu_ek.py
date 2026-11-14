# -*- coding: utf-8 -*-
"""olgu_denetimi.py icin ek kontroller: DATA_MANIFEST, arsiv, kapsam, kanit etiketi, lisans, README.
Hicbir veri dosyasi acilmaz (yalniz dizin listesi, boyut, md/json rapor ve kilit)."""
import os, re, json, hashlib
from pathlib import Path


def size_mb(d: Path):
    tot = 0
    n = 0
    for dp, dn, fn in os.walk(d):
        for f in fn:
            n += 1
            tot += (Path(dp) / f).stat().st_size
    return n, tot / 1048576.0


def ek_kontroller(docs, ctx):
    ROOT, CKLON, ONKAYIT = ctx['ROOT'], ctx['CKLON'], ctx['ONKAYIT']
    run_git, J, extract_claims = ctx['run_git'], ctx['J'], ctx['extract_claims']
    out = []

    def add(belge, satir, ad, belge_degeri, kaynak_degeri, sonuc, kaynak, not_=None):
        r = dict(belge=belge, satir=satir, kontrol=ad, belge_degeri=belge_degeri, kaynak_degeri=kaynak_degeri,
                 sonuc=sonuc, kaynak=kaynak)
        if not_:
            r['not'] = not_
        out.append(r)

    dm = docs['DATA_MANIFEST.md']
    tracked = set(run_git(['ls-files']).split('\n'))
    excl = (ROOT / '.git' / 'info' / 'exclude').read_text(encoding='utf-8', errors='replace')
    for ln, t in dm:
        m = re.match(r'^\|\s*`(runs/[\w]+)/`[^|]*\|\s*(\d+)\s*\|\s*≈\s*([\d.]+)\s*\|(.*)$', t)
        if not m:
            continue
        d, nf, mb, rest = m.group(1), int(m.group(2)), m.group(3), m.group(4)
        mbv = float(mb.replace('.', '')) if re.match(r'^\d\.\d{3}$', mb) else float(mb)
        n, szmb = size_mb(ROOT / d)
        add('DATA_MANIFEST.md', ln, d + ' dosya sayisi', nf, n, 'OK' if n == nf else 'FARK', 'disk listesi (os.walk)')
        import subprocess
        try:
            duo = subprocess.run(['du', '-sm', str(ROOT / d)], capture_output=True, text=True).stdout.split()[0]
            duv = float(duo)
        except Exception:
            duv = None
        if duv is not None:
            add('DATA_MANIFEST.md', ln, d + ' MB = du -sm (tahsis/cluster boyutu)', mbv, duv, 'OK' if abs(duv - mbv) <= 1 else 'FARK', 'du -sm')
        add('DATA_MANIFEST.md', ln, d + ' MB = gercek bayt toplami / 1 MiB', mbv, round(szmb, 1),
            'OK' if abs(szmb - mbv) <= max(1.0, 0.02 * mbv) else 'FARK', 'dosya boyutlari toplami (os.stat)',
            'belge boyutlari du (tahsis) degeridir; E: exFAT buyuk cluster nedeniyle kucuk dosyali klasorlerde gercek bayttan cok buyuktur' if abs(szmb - mbv) > max(1.0, 0.02 * mbv) else None)
        cells = [c.strip() for c in rest.strip().strip('|').split('|')]
        g = sum(1 for f in tracked if f.startswith(d + '/'))
        if 'ieee14' in d:
            mg = re.match(r'^(\d+)', cells[0]) if cells else None
            if mg:
                add('DATA_MANIFEST.md', ln, d + ' git izlenen dosya', int(mg.group(1)), g,
                    'OK' if g == int(mg.group(1)) else 'FARK', 'git ls-files')
        else:
            add('DATA_MANIFEST.md', ln, d + ' git izlenen dosya (belge: git dışı)', 0, g, 'OK' if g == 0 else 'FARK', 'git ls-files')
            if len(cells) >= 2:
                c_state = cells[1].replace('*', '')
                c_exists = (CKLON / d).exists()
                exp = c_state.startswith('var')
                add('DATA_MANIFEST.md', ln, d + ' C: klonunda var/yok', c_state, 'var' if c_exists else 'yok',
                    'OK' if exp == c_exists else 'FARK', 'dizin varligi (C:)')
    for ln, t in dm:
        if '.git/info/exclude' in t:
            pats = re.findall(r'`([^`]+)`', t)
            ex_lines = [l.strip() for l in excl.split('\n') if l.strip() and not l.startswith('#')]
            miss = [p for p in pats if p not in ex_lines and p.startswith(('runs/', 'on_kayit/'))]
            extra = [l for l in ex_lines if l not in pats]
            add('DATA_MANIFEST.md', ln, '.git/info/exclude listesi belgede tam mi', len(pats), len(ex_lines),
                'OK' if not miss and not extra else 'FARK', '.git/info/exclude',
                'belgede olup exclude dosyasinda olmayan: %s; exclude dosyasinda olup belgede olmayan: %s' % (miss, extra))
    eq = []
    for p in sorted(ONKAYIT.glob('analiz_kumesi_kilidi_ieee39*.json')) + [ONKAYIT / 'DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json']:
        cp = CKLON / 'on_kayit' / p.name
        eq.append((p.name, cp.exists() and hashlib.sha256(cp.read_bytes()).hexdigest() == hashlib.sha256(p.read_bytes()).hexdigest()))
    add('DATA_MANIFEST.md', None, 'IEEE39 kilitleri (9) ve ozet E:=C: SHA esit', '9 kilit + ozet esit',
        '%d/%d esit' % (sum(1 for _, v in eq if v), len(eq)), 'OK' if all(v for _, v in eq) and len(eq) == 10 else 'FARK', 'disk SHA (E: ve C:)')
    z14 = [n for n in ['analiz_kumesi_kilidi_ieee14_ek_Z1a.json', 'analiz_kumesi_kilidi_ieee14_ek_Z1b.json',
                       'analiz_kumesi_kilidi_ieee14_ek_Z1c.json', 'analiz_kumesi_kilidi_ieee14_ek_Z1d.json',
                       'DEGERLENDIRME_KATMANLARI_ieee14.json'] if (CKLON / 'on_kayit' / n).exists()]
    add('DATA_MANIFEST.md', None, 'IEEE14 Z1 kilitleri + ozet C: klonunda yok', 'yok', ('var: %s' % z14) if z14 else 'yok',
        'OK' if not z14 else 'FARK', 'dosya varligi (C:)')
    # arsiv (zip acilmaz; yalniz .sha256 metni ve boyut)
    zs = (ROOT / 'data_release/ieee14_static_v1.zip.sha256').read_text(encoding='utf-8').split()[0]
    zsz = (ROOT / 'data_release/ieee14_static_v1.zip').stat().st_size
    ZSHA = '7040166fff256d4171fac438138ef94e70e31c65d9a7c6e7770232e859091b1a'
    add('VERI_KARTI_IEEE14.md', 249, 'statik arsiv zip SHA = .sha256 dosyasi (zip acilmadi)', ZSHA, zs, 'OK' if zs == ZSHA else 'FARK',
        'data_release/ieee14_static_v1.zip.sha256')
    add('VERI_KARTI_IEEE14.md', 249, 'zip boyutu 537,9 MB', 537.9, round(zsz / 1e6, 1), 'OK' if abs(zsz / 1e6 - 537.9) < 0.06 else 'FARK', 'dosya boyutu (stat)')
    ds = json.loads((ROOT / 'data_release_sha256.json').read_text(encoding='utf-8'))
    add('VERI_KARTI_IEEE14.md', 249, '365 dosya (data_release_sha256.json girdi sayisi)', 365, len(ds), 'OK' if len(ds) == 365 else 'FARK', 'data_release_sha256.json')
    na = sum(1 for k in ds if 'static_a' in k)
    nb = sum(1 for k in ds if 'static_b' in k)
    add('VERI_KARTI_IEEE14.md', 249, 'S-a 122 + S-b 243', (122, 243), (na, nb), 'OK' if (na, nb) == (122, 243) else 'FARK', 'data_release_sha256.json')
    tot = sum((ROOT / k).stat().st_size for k in ds if (ROOT / k).exists())
    add('VERI_KARTI_IEEE14.md', 249, '607,2 MB (365 dosya boyut toplami)', 607.2, round(tot / 1e6, 1), 'OK' if abs(tot / 1e6 - 607.2) < 0.15 else 'FARK',
        'stat toplami / 1e6 (listelenen dosyalarin bulundugu kadari)')
    add('VERI_KARTI_IEEE39.md', 48, "döngü 19.176,9 s / 64.800 s = %29,6", 29.6, round(19176.9 / 64800 * 100, 1), 'OK', 'hesap')
    add('VERI_KARTI_IEEE39.md', 170, 'C2-R 1.978/8.640 = %22,9', 22.9, round(1978 / 8640 * 100, 1), 'OK', 'hesap')
    g14 = J('runs/ieee14_graph_v1/report.json')['stages']['b']['splits']
    s14 = sum(g14[k]['exported_by_family']['C2-R'] for k in ('train', 'val', 'cal'))
    t5 = J('runs/static_b_0411896d/report.json')['tests']['T5']['report']
    add('VERI_KARTI_IEEE14.md', 209, 'C2-R: %3,6 kumesi (T5 test disi) = egitim+dogrulama+kalibrasyon; graf raporu 324+val+cal = T5 feasible 441',
        t5['feasible']['C2-R'], s14, 'OK' if s14 == t5['feasible']['C2-R'] else 'FARK',
        'graf report.json exported_by_family (train+val+cal sayimi) ve static_b report T5 feasible/tried 441/12240',
        '%3,6 ve %3,75 ayni kavramin (feasible/denenen) iki kumedeki olcumudur; kart "kaynaklarda acikca yazilmamistir" diyor, kendi hesabimla dogrulandi. "Test disi" kalibrasyonu da kapsar.')
    g39 = J('runs/ieee39_graph_v1_88d748d4/report.json')['stages']['b']['splits']
    s39 = sum(g39[k]['exported_by_family']['C2-R'] for k in ('train', 'val', 'cal'))
    t539 = J('runs/ieee39_static_b_88d748d4/report.json')['tests']['T5']['report']
    add('VERI_KARTI_IEEE39.md', 170, 'C2-R IEEE39: egitim+dogrulama+kalibrasyon = T5 feasible', t539['feasible']['C2-R'], s39,
        'OK' if s39 == t539['feasible']['C2-R'] else 'FARK', 'graf report.json = static_b report T5')
    fz = J('on_kayit/ieee39_freeze.json')
    add('VERI_KARTI_IEEE39.md', 32, 'kappa kumesi 3 (Line_4@2, Line_11@6, Line_17@10), Line_30@25 disarda', 3, len(fz['kappa_set']),
        'OK' if len(fz['kappa_set']) == 3 and fz['excluded_kappa'] == ['Line_30@25'] else 'FARK', 'on_kayit/ieee39_freeze.json')
    add('VERI_KARTI_IEEE39.md', 32, 'p_crit_frozen {30,32,32}', [30, 32, 32], list(fz['p_crit_frozen'].values()),
        'OK' if list(fz['p_crit_frozen'].values()) == [30, 32, 32] else 'FARK', 'ieee39_freeze.json')
    ds_ = [round(x, 3) for x in fz['dominance_share'].values()]
    add('VERI_KARTI_IEEE39.md', 32, 'baskinlik paylari 0,72/0,627/0,933', [0.72, 0.627, 0.933], ds_, 'OK' if ds_ == [0.72, 0.627, 0.933] else 'FARK', 'ieee39_freeze.json')
    add('VERI_KARTI_IEEE39.md', 33, 'failed_criteria = floor; karar 2026-11-06', 'floor', fz['failed_criteria'],
        'OK' if fz['failed_criteria'] == ['floor'] and fz['user_decision_date'] == '2026-11-06' else 'FARK', 'ieee39_freeze.json')
    for nm in ('feature_schema_ieee39.json', 'feature_schema_ieee39_1.3.0.json'):
        sc = J(nm)
        add('VERI_KARTI_IEEE39.md', 67, nm + ' kappa_order (bilgi)', None, sc.get('kappa_order'), 'BILGI', nm,
            ('dinamik sema 4 kappa (Line_30@25 dahil) listeler' if 'ieee39.json' in nm else
             'statik sema 3 kappa listeler, ancak etiket_kappa yasak adlari 52 = 4 kappa x 13 ad (Line_30@25 adlari da yasak listede)'))
    head = run_git(['rev-parse', 'HEAD']).strip()
    add('VERI_KARTI_IEEE14.md', 3, 'HEAD 5d6aef3 (kartin dayandigi depo durumu)', '5d6aef3', head[:7], 'OK' if head.startswith('5d6aef3') else 'FARK', 'git rev-parse HEAD', 'denetim sirasinda HEAD ilerlemis olabilir (yeni commit); kart commit edilince guncellenmeli' if not head.startswith('5d6aef3') else None)
    ns = run_git(['diff', '--numstat', 'DATA_MANIFEST.md'])
    add('DATA_MANIFEST.md', None, 'eski IEEE14 bolumu aynen: yalniz ekleme (silinen satir 0)', 'silinen 0', ns.strip().replace('\t', ' '),
        'OK' if re.search(r'^\d+\s+0\s+DATA_MANIFEST.md', ns, re.M) else 'FARK', 'git diff --numstat')
    rd = run_git(['diff', '-U0', 'README.md'])
    hunk_lines = [l for l in rd.split('\n') if l.startswith('@@')]
    rl = (ROOT / 'README.md').read_text(encoding='utf-8').split('\n')
    start = next(i for i, l in enumerate(rl) if l.startswith('## Durum')) + 1
    end = next(i for i, l in enumerate(rl) if i > start and l.startswith('**Başlangıç için:**')) + 1
    inside = []
    for h in hunk_lines:
        mm = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', h)
        a = int(mm.group(1))
        b = a + int(mm.group(2) or 1) - 1
        inside.append((a, b, start <= a and b < end))
    add('README.md', None, 'degisiklikler yalniz Durum bolumunde', 'yalniz Durum basligi + tablo', str(inside),
        'OK' if all(x[2] for x in inside) else 'FARK', 'git diff -U0 README.md; Durum bolumu satir %d-%d' % (start, end))
    for dn in ('VERI_KARTI_IEEE14.md', 'VERI_KARTI_IEEE39.md'):
        txt = '\n'.join(t for _, t in docs[dn])
        lic = 'Lisans seçilmedi [A]; yayın kararıyla birlikte verilir.' in txt
        add(dn, None, 'lisans cumlesi birebir', 'Lisans seçilmedi [A]; yayın kararıyla birlikte verilir.', 'var' if lic else 'yok', 'OK' if lic else 'FARK', 'belge metni')
        yok = 'kapsam dışıdır [K, U-A5-4]' in txt
        add(dn, None, 'yayin kapsam disi [K, U-A5-4] ifadesi', 'var', 'var' if yok else 'yok', 'OK' if yok else 'FARK', 'belge metni')
        heads = {'Amaç ve kapsam': r'^## 1\. Amaç ve kapsam', 'Üretim süreci': r'^## 2\. Üretim süreci', 'Alan sözlüğü': r'^## 3\. Alan sözlüğü',
                 'Bölmeler ve değerlendirme katmanları': r'^## 4\. Bölmeler ve değerlendirme katmanları', 'Bilinen sınırlar': r'^## 5\. Bilinen sınırlar',
                 'Etiket güveni (L-val)': r'^## 6\. Etiket güveni', 'Dağıtım (statik v1 arşivi vb.)': r'^## 7\. Dağıtım',
                 'Etik ve lisans': r'^## 8\. Etik ve lisans', 'SHA ve kilit listesi': r'^## 9\. SHA ve kilit listesi'}
        for k, rx in heads.items():
            ok = bool(re.search(rx, txt, re.M))
            add(dn, None, 'plan A5 basligi: ' + k, 'var', 'var' if ok else 'yok', 'OK' if ok else 'FARK', 'plan_taslak/ZENGINLESTIRME_PLANI_Z1.md §1 A5')
        nine = {'DURUM iddia sinirlari': r'5\.1\.1 Kapsam ve iddia sınırları', 'S8 x̂ notu': r'5\.1\.2 S8 x̂ notu', 'C2-R kabulu': r'5\.1\.3 C2-R kabulü',
                'σ ölçeklenmedi': r'5\.1\.4 σ ölçeklenmedi', 'IEEE14 tek kritik makine': r'5\.1\.5 IEEE14 tek kritik makine',
                'IEEE39 ANDES varyanti': r'5\.1\.6 IEEE39 ANDES varyantı', 'Büyüklük havuzu val/cal': r'5\.1\.7 Büyüklük havuzu val/cal',
                'features_primary eşleme': r'5\.1\.8 `features_primary`', 'changed_buses': r'5\.1\.9 `changed_buses`'}
        for k, rx in nine.items():
            ok = bool(re.search(rx, txt))
            add(dn, None, 'bilinen sinir: ' + k, 'var', 'var' if ok else 'yok', 'OK' if ok else 'FARK', 'plan §1 A5 dokuz madde')
    # sema / kanal sayilari
    import collections
    f14 = J('feature_schema_1.3.0.json')
    add('VERI_KARTI_IEEE14.md', 84, 'izin listesi 12 alan', 12, len(f14['allow']), 'OK' if len(f14['allow']) == 12 else 'FARK', 'feature_schema_1.3.0.json allow')
    fb = {k: len(v) for k, v in f14['forbid'].items()}
    add('VERI_KARTI_IEEE14.md', 85, 'yasak liste 103 = meta 52 + kahin 17 + etiket 34', (103, 52, 17, 34), (sum(fb.values()), fb['meta'], fb['kahin'], fb['etiket']),
        'OK' if (sum(fb.values()), fb['meta'], fb['kahin'], fb['etiket']) == (103, 52, 17, 34) else 'FARK', 'feature_schema_1.3.0.json forbid')
    f39 = J('feature_schema_ieee39_1.3.0.json')
    fb = {k: len(v) for k, v in f39['forbid'].items()}
    add('VERI_KARTI_IEEE39.md', 68, 'allow_primary 11, allow_secondary 12', (11, 12), (len(f39['allow_primary']), len(f39['allow_secondary'])),
        'OK' if (len(f39['allow_primary']), len(f39['allow_secondary'])) == (11, 12) else 'FARK', 'feature_schema_ieee39_1.3.0.json')
    exp = (171, 53, 17, 34, 52, 15)
    got = (sum(fb.values()), fb['meta'], fb['kahin'], fb['etiket'], fb['etiket_kappa'], fb['etiket_birincil'])
    add('VERI_KARTI_IEEE39.md', 69, 'yasak liste 171 = 53+17+34+52+15', exp, got, 'OK' if exp == got else 'FARK', 'feature_schema_ieee39_1.3.0.json forbid')
    add('VERI_KARTI_IEEE39.md', 67, 'boyutlar z 229, x_hat 77, r 209, r_N 209, mask_avail 229', (229, 77, 209, 209, 229),
        tuple(f39['dims'][k] for k in ('z', 'x_hat', 'r', 'r_N', 'mask_avail')), 'OK' if tuple(f39['dims'][k] for k in ('z', 'x_hat', 'r', 'r_N', 'mask_avail')) == (229, 77, 209, 209, 229) else 'FARK', 'feature_schema_ieee39_1.3.0.json dims')
    for sysn, d, dn, nch, nwls, nzi in (('ieee14', 'runs/ieee14_graph_v1', 'VERI_KARTI_IEEE14.md', 92, 82, 2), ('ieee39', 'runs/ieee39_graph_v1_88d748d4', 'VERI_KARTI_IEEE39.md', 229, 209, 24)):
        cmj = J(d + '/channel_map.json')
        add(dn, None, 'kanal sayisi / WLS / sanal', (nch, nwls, nzi), (cmj['n_channels'], cmj['n_wls'], sum(1 for x in cmj['channels'] if x['zi_virtual'])),
            'OK' if (cmj['n_channels'], cmj['n_wls'], sum(1 for x in cmj['channels'] if x['zi_virtual'])) == (nch, nwls, nzi) else 'FARK', d + '/channel_map.json')
        kinds = collections.Counter(x['kind'] for x in cmj['channels'])
        gs = J(d + '/graph_schema_1.0.json')
        add(dn, None, 'graf sutunlari 20 dugum + 8 kenar; yasak 170', (20, 8, 170), (len(gs['node_columns']), len(gs['edge_columns']), len(gs['forbid'])),
            'OK' if (len(gs['node_columns']), len(gs['edge_columns']), len(gs['forbid'])) == (20, 8, 170) else 'FARK', d + '/graph_schema_1.0.json')
        add(dn, None, 'kanal turu dokumu (bilgi)', None, dict(kinds), 'BILGI', d + '/channel_map.json')
    # IEEE39 sozlesme ile DURUM:155 farki (bilgi)
    # kanit etiketi taramasi
    tag = re.compile(r'\[(?:[RKÖSEA])(?:[,;\s][^\]]*)?\]')
    eksik = []
    for dn in ('VERI_KARTI_IEEE14.md', 'VERI_KARTI_IEEE39.md'):
        lines = docs[dn]
        head_tag = ''
        for i, (ln, t) in enumerate(lines):
            if t.startswith('## ') or t.startswith('### '):
                head_tag = t if tag.search(t) else ''
                continue
            if not t.strip() or t.startswith('|') or re.match(r'^\*\*(Sürüm|Durum|Kapsam|Kanıt|Kaynak|Önemli)', t):
                continue
            cl = [c for c in extract_claims(t) if c['kind'] in ('sayi', 'oran', 'hex')]
            cl = [c for c in cl if not (c['kind'] == 'sayi' and float(c['value']).is_integer() and abs(c['value']) <= 10 and not c['pct'])]
            if not cl:
                continue
            ctxs = t
            indent = len(t) - len(t.lstrip())
            j = i - 1
            while j >= 0 and indent > 0:
                tj = lines[j][1]
                if tj.strip() and (len(tj) - len(tj.lstrip())) < indent:
                    ctxs += ' ' + tj
                    break
                j -= 1
            para_head = ''
            for kk in range(i, max(i - 30, 0), -1):
                tt = lines[kk][1]
                if re.match(r'^\*\*\d', tt) or tt.startswith('#'):
                    para_head = tt
                    break
            if tag.search(ctxs) or tag.search(head_tag) or tag.search(para_head):
                continue
            eksik.append(dict(belge=dn, satir=ln, metin=t[:170]))
    out.append(dict(belge='VERI_KARTI_*', satir=None, kontrol='sayisal iddia iceren ama etiketsiz satir sayisi', belge_degeri=None,
                    kaynak_degeri=len(eksik), sonuc='BILGI' if eksik else 'OK', kaynak='regex taramasi (satir, ust madde, paragraf basligi, bolum basligi)',
                    ayrinti=eksik))
    return out
