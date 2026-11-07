# IEEE39 üretimi: dağıtık yürütmeden tek makineli koşuya geçiş (karar kaydı K1)

**Durum:** dondurulmuş, 7 Kasım 2026, kök ajan. Gate (Opus) tur 1 BLOCK, tur 2 PASS; kullanıcı somut listeye "Evet, başlat" dedi. Taslak `plan_taslak/IEEE39_TEK_MAKINE_KARAR_KAYDI.md`; bu dosyadan yalnız bu satırla ayrılır. SHA'sı `docs/DURUM.md`'dedir.

## 1. Karar [K]

Kullanıcı, 7 Kasım 2026: "hepsini mk1'de koşalım o halde".

Bağlam [S]: dağıtık üretim 6 Kasım 21:45'te açıldı (`main` `0d405a9`). Mk1, F0 makine kabulünü (22:02, PASS) ve P1'i (22:15; 495 TDS, 0 çökme) bitirdi; Y1'de öteki üç parçanın P1 işaretini bekledi (`%LOCALAPPDATA%\ieee39\mk1\surucu.log`). Mk2 başlamadı (`origin/uretim/ieee39-mk2` yalnız makine bilgisi); Mk3 ve Mk4'ün kullanıcıları belli değil.

Kök ajanın sunduğu üç seçenekten kullanıcının seçtiği üçüncüsünün metni (birebir):

> 3. **Hepsini Mk1'de koşmak.** Dağıtık yapı yerine tek makineli koşu (`full39.py --full`) kullanılır. Bellek kuralı (S5) süreç sayısını yaklaşık 4 ile sınırladığı için ana koşu Mk1'de yaklaşık 40 saat [Ö], ek koşuyla birlikte 3–4 gün sürer. Bunun için de bir karar kaydı ve gate gerekir.

Öteki seçenekler: (1) öteki makineleri başlatmak; (2) iki makineli yeni parça planı (S6a).

## 2. Ne değişir, ne değişmez

**Değişen yalnız yürütmedir** (sınıf: yalnız yürütme):
- Ana ve ek koşu Mk1'de **tek koşu kipinde** yürür.
- `full39.py --full` H1'den önce tasarlanıp dondurulan tek koşu yoludur. H1 kipleri bir eklemedir; bu kipte devreye girmez (`full39.py:35–36`; H1 bayrağı yoksa `h1_validate` hemen döner, `:541–543`; H1 manifest alanları yalnız H1 kiplerinde, `:1218`).
- `--full --ext` (ek 60 grup): EK60 kartında tasarlandı (`on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md`, 3 Kasım), H1'de kodlanıp kod gate'inden geçti, `generator/v39_ext/297bb456/` altında arşivli. Tek koşu ön koşulları parça kipi dışında uygulanır (`:588–592`).
- S6 (dağıtık yürütme protokolü), `on_kayit/ieee39_shard_plan.json` ve `generator/ieee39_makine.sh` sürücü akışı **kullanılmaz**. Dosyalar dondurulmuş hâlleriyle kalır (AGENTS kural 2).
- **Bu kayıt, yürütme için şu dondurulmuş ifadelerin yerine geçer:** S6 §3 "S6 ana ve ek koşuya aynen uygulanır" ve plan §1 (dağıtık yürütme), S6 §3 son madde ve DURUM [K, 6 Kasım] "Mk1'in üretim parçası C: klonundan prompt v6 ile" (yer aynı kalır, akış tek koşu olur; §4).

**Değişmeyenler:** tanımlar, eşikler, κ kümesi, S*, kritik makineler, bölmeler, bütçe (75.000 TDS, koşu başına; `full39.py:73`), çökme eşiği (3; `on_kayit/ieee39_freeze.json`), başarı tanımı (v0.2 §10.3; `--mark-done`), S5 süreç kuralı, kod (`full39.py`, `gen_core39.py`; sürüm8 `297bb456`). Tek koşu, F1b'nin dağıtık yürütmeyi karşılaştırdığı referans yoldur; sonuç F1b'ye ya da makineler arası eşdeğerliğe dayanmaz.

## 3. Önceki dağıtık çıktıların yeri

- Mk1 F0 (`runs/ieee39_codetest_mk1/`, ≈ 350 TDS) ve P1 parçası (`runs/ieee39_full_v1_parca1/`, 495 TDS, 0 çökme, 15 grup) `C:\ieee39\ieee39-uretim-mk1\` ağacında ve `origin/uretim/ieee39-mk1` dalında kanıt olarak kalır. Veri setine girmez; tek koşu bunları okumaz.
- Bu TDS'ler tek koşunun bütçesine ve çökme sayısına girmez (bütçe koşu klasörü başınadır); harcanan toplam TDS raporunda ayrıca yazılır.
- Mk1 sürücüsü `TERM` ile, Y1 beklemesi sırasında (TDS yokken) durdurulur: Git Bash `/usr/bin/kill -W -s TERM <surucu.lock pid>` (talimat §2c). Bu bir çökme değildir. Sonra `surucu.lock`'un kalktığı, günlükte `sinyal alındı` satırı ve artık `ieee39_makine.sh` sürecinin kalmadığı denetlenir.

## 4. Yürütme

**Yer ve ortam:** `C:\ieee39\ieee14-39-dsa-fdia-dataset` (NTFS klonu; bu kaydın `main` push'undan sonra `git pull --ff-only`; adım 1'den önce `full39.py` `a2212536…` ve `gen_core39.py` `e6de3220…` SHA'ları yeniden denetlenir). Yorumlayıcı `ANDES_PY = C:\ieee39\ieee14-39-dsa-fdia-dataset\.venv-andes\Scripts\python.exe`: Python 3.12.10, ANDES 2.0.0, numpy 2.3.5, scipy 1.17.0, kvxopt 1.3.3.3 (`runs/ieee39_codetest_v2` ile birebir [S, 6 Kasım]). Her TDS komutu `--lock-run` sarmalayıcısıyla (talimat §2d), arka planda ve günlük dosyasıyla başlatılır:
`bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/full39.py <bayraklar>`.
Aynı anda tek büyük koşu (AGENTS kural 7). Makine fişte ve uyanık, Windows Update duraklatılmış olmalıdır.

| # | Adım | Bayraklar / komut | Çıktı | TDS [Ö] |
|---|---|---|---|---|
| 1 | Ana koşu | `--full --approved --rss-gb 0.44` | `runs/ieee39_full_v1/` | ≤ 75.000 (tahmin ≈ 67.000: kuru kestirim 59.599 × pilot oranı 1,118) |
| 2 | Ana denetim | `audit_raw39.py runs/ieee39_full_v1` → sonuç gate'i → `full39.py --full --mark-done main` | `phase_done_main.json` | 0 |
| 3 | Ek kuru çalıştırma | `--full --ext --dry` | `runs/ieee39_full_v1_ext_dry_297bb456/` | 0 (300 çapa, eksik grup yok; EK60 §2 ön koşul 2) |
| 4 | Ek duman | `--full --ext --smoke --approved --rss-gb 0.44` → `audit_raw39.py runs/ieee39_full_v1_ext_smoke_297bb456` → `--full --ext --smoke --mark-done ext_smoke` | `runs/ieee39_full_v1_ext_smoke_297bb456/` | ≈ 1.200 |
| 5 | Ek koşu | `--full --ext --approved --rss-gb 0.44` | `runs/ieee39_full_v1_ext_297bb456/` | ≤ 75.000 |
| 6 | Ek denetim | `audit_raw39.py runs/ieee39_full_v1_ext_297bb456` → gate → `--full --ext --mark-done ext` → birleşik rapor gate'i ve kilit | – | 0 |

- `--rss-gb 0.44`: pilotta ölçülen en büyük işçi RSS 0,438 GB [S, `runs/ieee39_pilot_v1/report.json`]; yalnız süreç sayısı kuralının RAM terimine girer (en çok 4 süreç, S5).
- Süre [Ö]: ana koşu ≈ 35–40 saat (pilot verimi ≈ 1.900 TDS/sa; 3 ve 4 süreçli oturumların karışımı). C: boş alanı ≥ 10 GB tutulur, ek koşu benzer.
- **Durmalar:** S5 bellek/commit durması (`stop.json`) çökme sayılmaz; bellek boşalınca aynı komutla sürdürülür. Öteki her durma (bütçe, crash_limit, çözücü, flat_rate; EK60 §3 (b) (iii)–(v)) ve her gate ya da `--mark-done` başarısızlığı kullanıcıya gider. Koşu elle öldürülmez: sürdürmede çökme sayılır (`full39.py:1232`) ve `--lock-run` sarmalayıcısı öldürülürse python süreci kilitsiz yetim kalır.

**Onay kapsamı:** kullanıcının 7 Kasım kararı (§1, seçenek 3 metni ana ve ek koşuyu ve 3–4 günlük süreyi açıkça içerir) ana ve ek koşunun dinamik TDS'sini (adım 1, 4, 5) kapsar. Bu karar, EK60 §2 (4) / §3 (b)'nin istediği ek koşu kullanıcı onayıdır ve hiçbir ana koşu sonucundan önce verilmiştir; ek koşu `run_log.jsonl`'una ve DURUM'a yazılır. Adımlar arasındaki gate ve `--mark-done` ölçütleri geçmeden sonraki adıma geçilmez. Statik iş ve Release yayımlama bu onayın dışındadır. Başlatmadan önce kullanıcıya somut liste (komutlar, TDS tavanları, süre, `main` push) bir kez gösterilir ve tek "evet" alınır (6 Kasım emsali).

## 5. Ekip makineleri

Dağıtık üretim durduruldu. AGENTS.md "IEEE39 dağıtık üretim" bölümüne, `IEEE39_AJAN_PROMPTU.md` durum notuna ve `IEEE39_MAKINE_TALIMATI.md` başlığına durdurma notu eklenir: ekip makinelerinde sürücü başlatılmaz, TDS koşulmaz; ajan durumu bildirir ve durur. Not ancak `origin/main`'e gelince etkili olur: bu kayıt ve not, Mk1 sürücüsü durdurulmadan önce `main`'e commit edilip gönderilir (kullanıcının "evet"i kapsamında). Mk2'de çalışan sürücü yoktur [S].

## 6. Kanıt sınırı

Bu kayıt hiçbir tanımı değiştirmez. Tek koşu sonucu, F1b'ye ya da makineler arası eşdeğerliğe dayanmaz.
