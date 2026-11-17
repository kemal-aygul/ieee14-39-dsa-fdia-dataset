"""Bütünlük doğrulaması: kilitler, dondurulmuş belgeler ve çekirdek kod SHA-256'larını bu klasörde yeniden hesaplar.

Kullanım:  python verify_locks.py            (yalnız standart kütüphane)
Çıkış 0 = her şey eşleşti; 1 = en az bir uyuşmazlık ya da eksik dosya.
Büyük veri dosyaları (DATA_MANIFEST.md) repoda değildir: yoksa "arşivde" sayılır, varsa SHA'sı denetlenir.
"""
import hashlib, json, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
def P(rel): return os.path.join(ROOT, rel)
def sha(rel): return hashlib.sha256(open(P(rel), 'rb').read()).hexdigest()

RELEASE = set()
if os.path.exists(P('data_release_sha256.json')):
    RELEASE = set(json.load(open(P('data_release_sha256.json'), encoding='utf-8')))

bad, ok, archived = [], 0, 0
def check(rel, want, where):
    global ok, archived
    if not os.path.exists(P(rel)):
        if rel in RELEASE: archived += 1; return
        bad.append(f'{where}: eksik {rel}'); return
    got = sha(rel)
    if not got.startswith(want): bad.append(f'{where}: SHA uyuşmuyor {rel} ({got[:16]} ≠ {want[:16]})')
    else: ok += 1

# 1) IEEE14 ana kilit
L = json.load(open(P('on_kayit/analiz_kumesi_kilidi_ieee14.json'), encoding='utf-8'))
for rel, h in L['sha256'].items(): check(rel, h, 'ana kilit IEEE14')
# 2) kilit eki Sa ve Sb (üst dosya zinciriyle)
Sa = json.load(open(P('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json'), encoding='utf-8'))
check('on_kayit/analiz_kumesi_kilidi_ieee14.json', Sa['parent_lock_sha'], 'Sa üst kilit')
for n, h in Sa['static_a_files'].items(): check(Sa['run_dir'] + '/' + n, h, 'kilit eki Sa')
Sb = json.load(open(P('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json'), encoding='utf-8'))
check('on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json', Sb['parent_lock_sha'], 'Sb üst kilit')
for n, h in Sb['static_b_files'].items(): check(Sb['run_dir'] + '/' + n, h, 'kilit eki Sb')
# 3) dondurulmuş belgeler ve çekirdekler (PROJECT_STATE / dondurma kayıtlarındaki değerler)
FROZEN = {
    'generator/gen_core.py': '2dae164122cc640c', 'generator/gen_core39.py': 'e6de3220c705a626',
    'on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md': '1f5ce8d0', 'on_kayit/EK_S_STATIK_TEMIZ.md': '567d7546', 'on_kayit/EK_Sb_SIBER_TUREVLER.md': 'cec5d55b',
    'feature_schema_1.3.0.json': 'b6cc2516',
    'on_kayit/EK_M1a_KOSU_KARTI.md': '52d96aac7e674ce3', 'on_kayit/M1_MODELLEME_5_9.md': '00bb7ee1a3807170',
    'on_kayit/EK_M1b_KOSU_KARTI.md': '4406c9ed5d783716b54872f79a0c19a4606d56e09da67880d56a4974be8a0bf3', 'on_kayit/DONDURMA_KAYDI_M1b.md': 'd75e9b91b20e5ac35d51ec85d4d1a45cfaf3b2088b00c894d333488ad4bd5019',
    'on_kayit/chain_manifest_ieee14_dsa.json': '97f0963f6715fe97a54e5e61b904622e9bbaf7cae7c81af33ccf06c41fa265e5',
    'on_kayit/IEEE39_VERI_SOZLESMESI.md': '35e7810f942ef0d1', 'on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md': '3de0e46926c8ee76',
    'on_kayit/DONDURMA_KAYDI_IEEE39_SOZLESME.md': '43bac5509f5e39c9',
    'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5.md': 'ed7ebe68a410c036a7e4fc4642ad8deae9840683cda53091dcc3f851370059dc',
    'on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5a.md': 'f0ed157c89f4418b3912fd9229ff9a222e0efd6a4b6df824202edc2ef59c8937',
    'on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md': '35e9f919b68ca309877aa222b09b5273579288290aa827bf67eb86832a2ec8b1',
    'on_kayit/split_assignment_ieee39.json': '6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17',
    'on_kayit/split_assignment_ieee39_ext.json': '0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04',
    'on_kayit/split_assignment_ext.json': 'a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5',
    'on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md': '87c5b7312a0c490387eae7b3d37820d62fe4b13fd14446c54c729af75a1fbb1b',
    'on_kayit/ieee39_freeze.json': 'cbf194f4792a52107f891763e00a1a975b968a2104618b96ef553b5f5f61ca7f',
    'generator/freeze39_karar.py': '6a739ea7514aa18f52679b50c55b60d957e24d95de96bf5fc0aa8b82cf821ab1',
    'on_kayit/ieee39_shard_plan.json': '36bb95f319344ce1d3294814648e3837e5248c5b58e9c1fefc5ebd898c6f57b4',
    'generator/make_shard_plan39.py': '73f6daa19afccba1ddeccb6949c2f843e1142fbf4848a5103b06e430aaba32e7',
    'runs/ieee39_f1b/f1b_compare.json': '501bc1416afba434f11f290561f5645162cd37897bfb1cd847f623346e9823c0',
    'runs/ieee39_codetest_v1/manifest.json': '04c0767b30be3edc', 'runs/ieee39_codetest_v1/report.json': '0e2b73495194c180',
    'runs/ieee39_ba3/ba3_compare.json': 'f2b6b06e', 'kaynaklar/case39/case39.m': '440833f9',
}
for rel, h in FROZEN.items(): check(rel, h, 'dondurulmuş')
# 3b) M1 zincir manifesti, DSA bileşeni (EK_M1a §13)
CM = json.load(open(P('on_kayit/chain_manifest_ieee14_dsa.json'), encoding='utf-8'))
for rel, h in {**CM['kosu_klasoru_sha256'], **CM['kart']}.items(): check(rel, h, 'zincir DSA')
for n, h in CM['kod_sha256'].items(): check('generator/' + n, h, 'zincir DSA kod')
# 4) σ kaynak arşivi kendi SHA256SUMS listesiyle
for line in open(P('kaynaklar/sigma/SHA256SUMS'), encoding='utf-8'):
    h, name = line.split(maxsplit=1); check('kaynaklar/sigma/' + name.strip().lstrip('*'), h, 'σ arşivi')

print(f'eşleşen {ok}, arşivde (repoda değil) {archived}, sorun {len(bad)}')
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
