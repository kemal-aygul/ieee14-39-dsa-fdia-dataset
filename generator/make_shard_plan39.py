"""IEEE39 parça planı üreticisi (plan §10; H2). TDS yok; sonuçtan bağımsız, yalnız dondurulmuş bölme dosyalarından.

Kural (plan §10, D-5 eşit seçenek): her koşunun grupları (bant, bölme, grup kimliği) sırasına dizilir; bölme sırası
train, val, cal, test. i'inci grup (0'dan) Mk(((i + bant) mod 4) + 1)'e verilir. Bant başına kaydırma, harfiyen i mod 4'ün
her bantta aynı deseni tekrarlayıp bazı makinelere hiç test/kalibrasyon/doğrulama grubu düşürmemesini önler (gate önerisi,
6 Kasım; plan §10'a işlendi). Sonuç: makine başına 15 grup, her banttan tam 5, eğitim 9, doğrulama 2–3, kalibrasyon 1–2,
test 2–3. Kural sonuçtan bağımsızdır. Ana koşu: on_kayit/split_assignment_ieee39.json
(grup 0–59); ek koşu: on_kayit/split_assignment_ieee39_ext.json (grup 60–119). Şema full39.py:474–477 ('ieee39_shard_plan/1').

Kullanım: python generator/make_shard_plan39.py --github 1=<login> 2=<login> '3=*' '4=*' [--out <yol>] [--check]
  '*' (tırnaklı; bash glob'u önlemek için): o makinede yazma yetkili herhangi bir GitHub kullanıcısı (sürücü login_ok).
  --check: yazmaz, planı ve denge tablosunu basar. Varsayılan çıktı on_kayit/ieee39_shard_plan.json; dosya varsa üzerine yazmaz.
"""
import hashlib, json, os, re, sys
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
N = 4
SPLIT_ORDER = {'train': 0, 'val': 1, 'cal': 2, 'test': 3}
SRC = {'main': ('on_kayit/split_assignment_ieee39.json', '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17'),
       'ext': ('on_kayit/split_assignment_ieee39_ext.json', '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04')}


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def assign(groups):
    order = sorted(groups, key=lambda G: (G['band'], SPLIT_ORDER[G['split']], G['group_id']))
    by = {str(k): [] for k in range(1, N + 1)}
    for i, G in enumerate(order): by[str((i + G['band']) % N + 1)].append(G['group_id'])
    return {k: sorted(v) for k, v in by.items()}, order


def main():
    a = sys.argv[1:]
    if '--github' not in a: sys.exit('--github 1=<login> … 4=<login> zorunlu')
    gh = {}
    for x in a[a.index('--github') + 1:]:
        if x.startswith('--'): break
        k, _, v = x.partition('=')
        if k not in {str(i) for i in range(1, N + 1)} or not (v == '*' or re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})', v)): sys.exit(f'geçersiz --github öğesi: {x}')
        gh[k] = v
    if sorted(gh) != [str(i) for i in range(1, N + 1)]: sys.exit('dört makinenin hepsi için login gerekli')
    runs, bal = {}, {}
    for run, (rel, want) in SRC.items():
        p = os.path.join(ROOT, rel)
        if sha(p) != want: sys.exit(f'{rel} SHA beklenen değil')
        groups = json.load(open(p, encoding='utf-8'))
        runs[run], order = assign(groups)
        info = {G['group_id']: G for G in groups}
        bal[run] = {k: dict(n=len(v), band=dict(Counter(info[x]['band'] for x in v)), split=dict(Counter(info[x]['split'] for x in v))) for k, v in runs[run].items()}
        allg = sorted(x for v in runs[run].values() for x in v)
        if allg != sorted(info): sys.exit(f'{run}: gruplar tam ve ayrık bölünmedi')
    plan = dict(schema='ieee39_shard_plan/1', n_machines=N, github=gh, runs=runs,
                rule='plan §10 eşit (D-5): (bant, bölme[train,val,cal,test], gid) sırası, i → Mk(((i + bant) mod 4)+1); generator/make_shard_plan39.py',
                sources={run: dict(file=rel, sha256=want) for run, (rel, want) in SRC.items()})
    print(json.dumps(dict(github=gh, herhangi_kullanici=[k for k, v in gh.items() if v == '*'], denge=bal), ensure_ascii=False, indent=1))
    if '--check' in a: return
    out = a[a.index('--out') + 1] if '--out' in a else os.path.join(ROOT, 'on_kayit', 'ieee39_shard_plan.json')
    with open(out, 'x', encoding='utf-8', newline='\n') as f: json.dump(plan, f, indent=1, ensure_ascii=False); f.write('\n')
    print('yazıldı', out, sha(out))


if __name__ == '__main__':
    main()
