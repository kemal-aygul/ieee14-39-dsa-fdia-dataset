# Veri kümesi zenginleştirme planı Z1: sızıntı denetimi, değerlendirme katmanları, yerelleştirme görevi, veri kartı

**Durum:** v0.2.1, 12 Kasım 2026, kök ajan. **Z0 plan gate'i: tur 1 BLOCK (F1–F9), tur 2 PASS (Opus)**; v0.2.1 tur 2'nin koşullu R2-1 ve R2-2 metinlerini aynen içerir.
- **Kullanıcı kararı [K, 12 Kasım 2026]: A-Z1…A-Z10 için "Hepsi öneriyle uygun"** (§2 tablosundaki öneriler). Veri yayımı, torch/PyG kurulumu ve dışarıda bırakma kollarının ön kayda girişi ayrıca sorulur.

**İstek [K, 12 Kasım 2026].** Kullanıcı önce zenginleştirme önerilerinin en önemlilerini istedi, ardından "Bunlar için plan hazırla" dedi. Kapsamdaki dört öneri:
- E5: sızıntı ve yakın-kopya denetimi;
- E3: değerlendirme katmanları;
- E1: saldırı yerelleştirme görevi;
- A4 + A5 + A6: birleştirme tablosu, veri kartı ve taban skorlar.

Bu plan hiçbir koşuyu, sözleşme değişikliğini ya da yayımı yetkilendirmez. Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 0. Değişmezler

- **Kilitler değişmez** (AGENTS kural 2): kilitli kayıtlar, etiketler, bölmeler, eşikler ve tanımlar olduğu gibi kalır. Her iş yeni bir sürüm klasörü ve yeni bir ek kilit üretir. Örnek ad: `on_kayit/analiz_kumesi_kilidi_<sistem>_ek_Z<n>[_<v8>].json`.
- **Test hijyeni** (kural 1): test bölmesinde sayım dışında istatistik hesaplanmaz. Kalibrasyon bölmesi M1'de açılmaz (AGENTS kural 1; M1-a kartı). Bu planda test ve kalibrasyon kayıt dosyaları yalnız `count`, `structural-check` ve (yalnız Z1-c etiket üretiminde) `export` rolüyle açılır; kalibrasyonda ayrıca Z1-a denetim 2 için yalnız üretim girdileri (α, lj, pv) kullanılır; ölçüm alanlarından istatistik hesaplanmaz. Erişimler `access_log.jsonl`'a yazılır. Test, ön kayıttan sonra bir kez açılır.
- **TDS yoktur.** Bütün işler mevcut kayıtlardan, etiketlerden ve üretim parametrelerinden türetilir.
- **Ön kayıt kuralı:** IEEE14 M1-a kartı (`on_kayit/EK_M1a_KOSU_KARTI.md`) dondurulmuş ve 4 Kasım'da yalnız eğitim/doğrulama bölmeleriyle koşulmuştur; doğrulama sonuçları görülmüştür (`runs/m1_dsa_v1/`, koşu gate PASS) [S, DURUM 4 Kasım]. Kart test değerlendirmesi içermez; IEEE14'te testin tek açılışı M2-c'dir ve ön kaydı (`on_kayit/test_acilis_kaydi_ieee14.json`) henüz yazılmamıştır [S, MASTER_PLAN_IEEE14 §3]. IEEE39 için M-39 sözleşmesi yoktur [S, DURUM]. Yeni değerlendirme alt kümeleri ya da görevleri yalnız bu ön kayıtlara (IEEE14: M2-c; IEEE39: M-39) gate'ten geçerek girer; girmezlerse sonuçları keşif [E] sayılır. Dondurulmuş M1-a kartı değiştirilmez. Doğrulama bölmesinde tanımlanan her alt küme M1-a açısından seçim sonrasıdır ve öyle etiketlenir.

## 1. İş paketleri

### Z1-a. Sızıntı ve yakın-kopya denetimi (E5)

**Soru.** Eğitim, doğrulama, kalibrasyon ve test bölmeleri arasında aynı ya da çok yakın işletme noktası var mı? Varsa test sonuçları iyimser çıkar.

**Yöntem [Ö]:** denetim ölçüm değerleriyle değil, üretim girdileri ve kimliklerle yapılır. Alan izin listesi: grup düzeyi `group_id`, `band`, `alpha`, `lj` (ön kayıtlı bölme dosyası, `constants.json` `group_band`); nokta düzeyi (`points.json`) `op_id`, `dispatch_id` (çapa sırası; dağıtım değildir), `pv` (dağıtım), `event_type`, `event_bus`, `event_mw`, `lstep`, `uline`/`event_branch`, `parent_id`; kayıt düzeyi `record_id`, `parent_record_id`, `seed_key`, `topology_id`, `attack_family`, `target_buses`, `target_magnitude`, `access_rtus`, `dos_rate`, `rtu_lost` (S-b'de `attack_log*.jsonl`). `points.json`'daki türetilmiş durum alanları (`th`, `V`, `pg`, `qg`, `slack_p`, `slack_q`, `h_true`) ve kayıtlardaki z, x̂, c, a hiçbir bölmede okunmaz. Not: α, lj ve pv slack P'yi neredeyse belirler; slack P IEEE14'te etiketi AUC ≈ 0,99 ile ayırır [S, B2]; bu girdiler etiket bakımından nötr değildir.

Test hijyeni [K, AGENTS kural 1]: test bölmesinde yalnız sayım yapılır. Test kayıtları için yalnız denetim 1, 3 ve 4 (kimlik eşleşmesi, sayım) yapılır; test vektörleriyle mesafe hesaplanmaz [A-Z6]. Kalibrasyon bölmesi bu pakette yalnız üretim girdileriyle okunur; kalibrasyon kayıt dosyalarından ölçüm alanı okunmaz. Bütün erişimler `access_log.jsonl`'a yol, SHA, rol ve bölmeyle yazılır; test ve kalibrasyon dosyaları yalnız `count`/`structural-check` rolüyle açılır.

**Denetimler:**
1. Kimlik ve köken: aynı `op_id`, `record_id`, `seed_key` ya da `parent_record_id` zincirinin iki bölmede görünmesi (bütün bölmeler; yalnız eşleşme sayısı).
2. Yakın kopya (yalnız çapa düzeyi, `event_type = none`): (α, lj, pv) vektörü bileşen başına yalnız eğitimden standartlaştırılır; aynı grubun çiftleri dışlanır. Eşik: eğitimde gruplar arası en yakın komşu mesafesinin 1. yüzdeliği. Raporlanan: doğrulama ve kalibrasyon çapalarının eğitime en yakın komşu mesafesinin eşik altı oranı ile eğitim içi beklenen oranın (%1) karşılaştırması. Test için A-Z6.
3. Grup bütünlüğü (T8'in bağımsız tekrarı).
4. S-b türevi ile ebeveyn S-a kaydı aynı bölmede.
5. Havuz ve istatistik kökeni: saldırı büyüklüğü havuzu (test dışı, S-K3), `norm_train.json`, θ, P̂_1 eşiği ve T3 havuzu yalnız izinli bölmelerden mi kurulmuş (kayıtlı SHA'lar ve kod yollarıyla).

**Çıktılar:**
- `runs/<sistem>_leakage_v1/report.json`;
- bağımsız bir denetçi;
- sonuç gate'i;
- `_ek_Z1a` kilidi.

### Z1-b. Değerlendirme katmanları ve dışarıda bırakma protokolleri (E3)

**Amaç.** Mevcut rastgele grup bölmesinin yanına iki tür sabit değerlendirme tanımı eklemek: (i) **katman alt kümeleri** (dağılım içi; eğitimde de bulunan değerlerle tanımlı dilimler) ve (ii) **dışarıda bırakma protokolleri** (gerçek dağılım dışı; eğitimden bir değerin çıkarılmasını gerektirir). ML sözleşmesi madde 3 uyarınca her tanım neye göre dağılım dışı olduğunu yazar.

**Önemli:** Yeni test kaydı üretilmez. Alt kümeler mevcut test (ve doğrulama) bölmesinin içinde kayıt kimlikleriyle tanımlanır. Mevcut bölme bant, topoloji, aile ve büyüklük bakımından katmanlıdır: her bantta eğitim/doğrulama/kalibrasyon/test grubu 24/6/4/6'dır; testteki her N-1 dalı eğitimde de vardır (IEEE14 19/19, en az 11 eğitim noktası; IEEE39 34/34, en az 3) [S, sayım; `constants.json`, `points.json`]. Bu yüzden (i) dağılım dışı değildir; dağılım dışı iddia yalnız (ii) ile kurulur.

**(i) Katman alt kümeleri [Ö]:** yük bandı (`group_band`/`band` 0–2); topoloji (`topology_id` = `base` ya da `n1:<dal>`; DSA için N-1 noktaları zaten G = 0, `G_reason = topology_out_of_scope`, M2-a kapsamında); saldırı ailesi (`attack_family`); saldırı büyüklüğü: tasarım çekilişi `target_magnitude` (‖a/σ‖ hedefi), kesim noktaları test dışı büyüklük havuzundan ya da eğitim bölmesinden önceden sabitlenir; C1, D1, D2'de tanımsız.

**(ii) Dışarıda bırakma protokolleri [Ö]:** bir bant, aile ya da N-1 dalı eğitimden çıkarılır, yalnız o değer test edilir. Bunlar veri değil model protokolüdür; yeni eğitim gerektirir ve yalnız ilgili ön kayda (IEEE14 M2-c, IEEE39 M-39) ayrı kol olarak girer. Test sayıları ön kayıtta güç notuyla yazılır (örnek: IEEE14 testinde uygulanabilir C2-R kaydı 87).

**Tanım kuralı:** alt kümeler yalnız üretim girdileri ve tasarım alanlarıyla (`group_band`, `topology_id`, `attack_family`, `target_magnitude`, `event_type`) tanımlanır; ölçülen ya da kestirilen değer (z, x̂, |c|, J) kullanılmaz. Kesim noktaları test verisinden hesaplanmaz. Tanım ve kimlik listesi ön kayıttan önce dondurulur. Test ve kalibrasyon kayıtlarından yalnız bu alanlar `count`/`structural-check` rolüyle okunur ve `access_log.jsonl`'a yazılır; çıktı kimlik listesi ve sayımdır.

**Bağlayıcılık:**
- IEEE14: alt küme tanımları ve kimlik listelerinin SHA'ları M2-c ön kayıt dosyasına girer; M1-a kartı değişmez. M2 sözleşmesi dondurulmadığı için bu, M2-c ön kaydının gate'li bir maddesidir; M2-a'daki kapsam/OOD kavramıyla (G = 0, OOD skoru) ad ve içerik çakışması ön kayıtta giderilir [A-Z2].
- IEEE39: M-39 ön kaydına baştan girer.

**Çıktılar:** `on_kayit/DEGERLENDIRME_KATMANLARI_<sistem>.json` (kimlik listeleri ve tanımlar), kart gate'i ve kilit.

### Z1-c. Saldırı yerelleştirme görevi (E1)

**Amaç.** "Hangi bara saldırıya uğradı?" sorusunu resmî ikinci bir görev olarak tanımlamak. Bu görev graf ekiyle doğal olarak eşleşir: düğüm sınıflandırma.

**Var olanlar [S]:** S-b kayıtlarında `target_buses` ve `changed_buses` kâhin alanları var. Bunlar graf şemasının yasak listesindedir ve model girdisi olamaz.

**Ürün:** `runs/<sistem>_localization_v1/labels_loc_g<N>.npz`. İçerik:
- kayıt başına `record_id`;
- düğüm etiketi vektörü (NB uzunluğunda 0/1);
- hedef tanımı [A-Z3]: bara b'nin etkin değişimi m_b = max(|c_θ,b|, |c_V,b|) / max|c|, kayıttaki `c`'den hesaplanır; ε kartta koşudan önce sabitlenir.
  - birincil: etkin hedef baralar = {b ∈ `target_buses` : m_b > ε};
  - ikincil: etkin değişen baralar = {b : m_b > ε}. Saklanan `changed_buses` kesin c ≠ 0 kullanır ve sayısal kalıntıyı içerir; doğrudan etiket olarak kullanılmaz;
  - kanal düzeyi: kayıtlardaki `mask_true` (= supp(a)).

**Kurallar:**
- Etiketler graf dosyalarına girmez; `record_id` ile eşlenir (graf eki planı §2: etiketler graf dosyalarına girmez).
- Bara düzeyi etiket C2-F, C2-R, C2-V, C2o, C3 ve D3'ün saldırı kısmı için tanımlıdır. C1'de `target_buses` ve `changed_buses` boştur (c yok; ölçüm ofseti); C1 için yalnız kanal düzeyi etiket vardır.
- Temiz (`c_A = 0 ∧ dos = 0`) ve D1/D2 (`c_A = 0, dos = 1`) kayıtlarında etiket tüm sıfır vektördür (A-M1-1); D1/D2 ayrı katman olarak raporlanır.
- `c_A = −1` kayıtları ve `features_primary` dışa aktarımına girmeyen kayıtlar etiket dosyasına girmez.
- Bara sırası 0 tabanlıdır ve graf düğüm sırasıyla aynıdır (`constants.json`).
- Değerlendirme metrikleri (bara düzeyi F1, top-k isabet) ön kayda yazılır. Bu plan metrik sonucu üretmez.

**Çıktılar:** etiket dosyaları, bağımsız denetim (etiketleri `c`, `target_buses`, ε ve aile kuralından yeniden türetir ve bit düzeyinde karşılaştırır; test ve kalibrasyon için yalnız eşitlik sonucu ve sayım yazılır), gate ve `_ek_Z1c` kilidi.

- **Bilinen uyumsuzluk [S, Z0 gate'i; yalnız eğitim örneklemi: IEEE14 S-b grupları 2, 3, 4, 5, 7, 10; IEEE39 S-b grupları 0, 1, 4, 5; betikler `runs/gate_betikleri/z0gate/`]:** saklanan `changed_buses` kesin c ≠ 0 kullandığı için sayısal kalıntı içerir. Sinsi ailelerin (C2-F, C2-V, C2o, C3, D3) uygulanabilir kayıtlarında |c_b| < 1e-9·max|c| olan en az bir bara bulunma oranı aile başına IEEE14'te ≈ %39–49, IEEE39'da ≈ %89–91'dir (C2-R: 7/22 ve 97/126). IEEE14'te kalıntı (≤ 1e-16 göreli) ile gerçek değişim (≥ 1e-6) ayrıktır; IEEE39'da kesin boşluk yoktur. Bu, Ek S-b:197'deki "durumu gerçekten değişen baralar" tanımıyla uyuşmaz. DURUM'a ve veri kartının bilinen sınırlarına yazılır; veri kartındaki sayılar Z1-c'nin bağımsız denetiminde bütün eğitim bölmesinden yeniden ölçülür. Kilitler değişmez.

### Z1-d. Birleştirme tablosu, veri kartı ve taban skor çerçevesi (A4 + A5 + A6; graf eki G4 ile birleşik)

**A4. Birleştirme tablosu:** her sistem için `record_id` → `op_id` → `group_id` → bölme → etiket göstergeleri (DSA etiket dosyası yolu, SHA ve anahtarı; saldırı etiketi için kayıt dosyası ve satır; graf dosyası ve satır; yerelleştirme etiket dosyası ve satır). Tabloda etiket ya da ölçüm değeri yoktur (y*, CCT, c_A kopyalanmaz); test ve kalibrasyon satırları yalnız kimlik ve dosya göstergesiyle, `structural-check` rolüyle kurulur. Kayıt kimliğinin `op_id`'ye çözülmesi şemada belgelenir. Tablo bağımsız denetimden, sonuç gate'inden ve `_ek_Z1d` kilidinden geçer.

**A5. Veri kartı** (datasheet biçimi; her sistem için bir belge):
- amaç ve kapsam;
- üretim süreci (ANDES, TDS, WLS);
- alan sözlüğü (düz, graf ve yerelleştirme);
- bölmeler ve değerlendirme katmanları;
- bilinen sınırlar:
  - DURUM'daki iddia sınırları;
  - S8 x̂ notu;
  - C2-R kabulü: IEEE14 %3,6 (test dışı), IEEE39 %22,9 [S, DURUM 2 ve 11 Kasım];
  - σ ölçeklenmedi;
  - IEEE14 tek kritik makine;
  - IEEE39 ANDES varyantı;
  - büyüklük havuzu val/cal değerlerini de içerir (S-K3 yalnız testi dışlar);
  - `features_primary` satır eşleme kuralı;
  - `changed_buses` uyumsuzluğu (Z1-c);
- etiket güveni (L-val sonuçları);
- IEEE14 statik v1 arşivi zaten özel bir GitHub Release'tir [S, DURUM 3 Kasım];
- etik ve lisans;
- SHA ve kilit listesi.

Graf eki G4 kapsamı (veri kartı, `DATA_MANIFEST.md` güncellemesi, isteğe bağlı GNN ön kayıt kolu) Z1-d'ye taşınır. `_ek_G` kilitlerindeki açık maddeler (IEEE14 15, IEEE39 16) tek tek eşlenir: §8a 1–5, 7–9, 11, 13 veri kartına; madde 6 A6 ortam kararına; madde 10 ayrı kod değişikliği ve gate'e; madde 12 (yayın) kullanıcıya ayrı soruya; gate notları tek tek. Kilitler değişmez.

**A6. Taban skor çerçevesi:**
- Bu paket taban modellerin kodunu ve bir **taban kartını** üretir: model listesi (J-χ² eşiği, en büyük |r_N|, yalnız `mask_avail`, lojistik regresyon, küçük MLP; yerelleştirme için bara başına LR ve isteğe bağlı küçük GCN), girdi alanları (şema izin listesi), arama bütçesi, tohumlar, eşik kuralları ve metrikler. Kart gate'ten geçip dondurulur.
- Bu planda koşu yalnız eğitim bölmesinde, grup korumalı kat dışı (GroupKFold) yapılabilir; sonuçlar [E]'dir. Doğrulama koşusu IEEE14'te M1-b kartına, IEEE39'da M-39'a bırakılır.
- Test skorları yalnız M2-c (IEEE14) ya da M-39 (IEEE39) ön kaydına kol olarak giren tabanlar için tek açılışta raporlanır; GCN için G-A5 geçerlidir.
- GCN torch'lu ortam ister (G1b §8); ortam kurulumu ve indirmeler kullanıcı onayı ister.

**Yayın:** bu paketin hiçbir parçası veriyi yayımlamaz. Yayın, DOI ve lisans ayrı kullanıcı onayı ister (kural 6).

## 2. Açık kararlar

| # | Karar | Öneri [Ö] |
|---|---|---|
| A-Z1 | Yakın-kopya tanımı ve eşiği | Çapa düzeyi (α, lj, pv); yalnız eğitimden standartlaştırma; aynı grup çiftleri dışlanır; eşik eğitimde gruplar arası en yakın komşu mesafesinin 1. yüzdeliği; ölçüt: doğrulama/kalibrasyon eşik altı oranının eğitim içi orana göre fazlası. Kartta koşudan önce sabitlenir. |
| A-Z2 | Değerlendirme alt kümeleri hangi ön kayda girsin? | IEEE14: M2-c ön kaydı (`on_kayit/test_acilis_kaydi_ieee14.json`, açılıştan önce, gate'le); M1-a kartı değişmez; doğrulama alt kümeleri M1-a için seçim sonrası etiketlenir. IEEE39: M-39 ön kaydına baştan. |
| A-Z3 | Yerelleştirme hedefi | Birincil: etkin hedef baralar (`target_buses` ∩ {m_b > ε}); ikincil: etkin değişen baralar ve `mask_true`; ε = 1e-6 göreli (IEEE39'da kesin boşluk olmadığı kartta yazılır). C1 yalnız kanal düzeyi. Temiz ve D1/D2 tüm sıfır; c_A = −1 dışarıda. |
| A-Z4 | Taban skorlar hangi bölmede | Bu planda yalnız eğitimde grup korumalı kat dışı [E]; doğrulama M1-b ve M-39 kartlarında; test yalnız ön kayıtlı tek açılışta. |
| A-Z5 | Sıra | Z1-a → Z1-c → Z1-b → Z1-d. Z1-b yerelleştirme görevinin alt kümelerini de tanımlar. Z1-a'nın test çıktıları (yalnız sayım) Z1-b tanımlarını belirlemez. |
| A-Z6 | Test vektörleriyle yakın-kopya mesafesi | Yapılmaz (önerilen). Alternatif: yalnız ön kayıtlı bölme dosyasındaki grup düzeyi (α, lj) ile, mesafe saklamayan ve yalnız eşik altı sayı yazan betikle; kural 1'in yorumu olarak kullanıcı kararı ve DURUM kaydı gerekir. |
| A-Z7 | Adlandırma ve dışarıda bırakma kolları | "Katman" adı kullanılır ("OOD" M2-a OOD skoruyla çakışır). Dışarıda bırakma protokollerinden en çok biri (sistem başına) ön kayıt kolu olur; seçim M2-c / M-39 içinde yapılır. |
| A-Z8 | ε ve C1 bara etiketi | ε sistem başına kartta sabitlenir (öneri 1e-6 göreli). C1'e kanal→RTU-bara eşlemesiyle bara etiketi verilmez. |
| A-Z9 | torch/PyG kurulumu (GCN) | Ertelenir; GCN yalnız ön kayıtlı bir kol olduğunda (G-A5). İndirme ayrıca kullanıcı onayı ister. |
| A-Z10 | `changed_buses` uyumsuzluğu (bilgi) | DURUM'a ve veri kartına yazılır; kilitler değişmez. |

## 3. Sıra, süre, kapılar

| Adım | İş | Kapılar | Süre [Ö] |
|---|---|---|---|
| Z0 | Plan gate'i; A-Z1…A-Z10 kullanıcı kararları | Plan gate'i | — |
| Z1-a | Kod (worker 1) ve bağımsız denetçi (worker 2, kodu okumadan) → kod gate'i; koşu kartı (alan izin listesi, eşik, erişim rolleri) → kart gate'i → `on_kayit/` dondurma; iki sistemde koşu; denetim | Kod, kart, sonuç gate'i; `_ek_Z1a` kilidi | 0,5 gün |
| Z1-c | Kart (A-Z3 tanımı, ε) → kart gate'i; kod ve bağımsız denetçi → kod gate'i; koşu; denetim | Kart, kod, sonuç gate'i; `_ek_Z1c` kilidi | 0,5 gün |
| Z1-b | Z1-a ve Z1-c'den sonra: üretici betik ve bağımsız yeniden sayım → kod gate'i; tanım kartı → kart gate'i; kullanıcı onayı; `on_kayit/` altına 'x' kipinde yazım | Kod, kart, sonuç gate'i; kilit | 0,5 gün |
| Z1-d | Birleştirme tablosu (denetim, sonuç gate'i, kilit); veri kartı ve `DATA_MANIFEST.md` güncellemesi (belge gate'i); taban kartı ve kodu (kart ve kod gate'i); yalnız eğitim kat dışı taban koşusu varsa sonuç gate'i | Belge, kart, kod, sonuç gate'leri | 1 gün |

Her adımdan sonra `verify_locks.py`, `generator/verify_locks39.py --require sb` ve `generator/verify_lock_graph.py --require ieee14,ieee39` koşulur; yeni ek kilitler için ayrı yazıcı ve bağımsız doğrulayıcı (G1-L emsali) kod gate'inden geçer. Durum yalnız `docs/DURUM.md`'ye yazılır. Aynı anda tek büyük koşu; BLAS = 1.

Toplam ≈ 2,5 gün iş [Ö]. Koşuların her biri birkaç dakika sürer; TDS yoktur.

## 4. Kanıt sınırı

- Bu bir plan taslağıdır. Süreler ve yöntem önerileri [Ö]'dür.
- Üretim parametreleri: `points.json` (`alpha`, `lj`, `pv`, `u`, olay alanları; `topology_id` yok), S-a/S-b kayıtları ve `attack_log*.jsonl` (`topology_id`, `attack_family`, `target_buses`, `changed_buses`, `target_magnitude`, `seed_key`, `parent_record_id`), `constants.json` (`group_band`, `group_splits`) [S, Z0 gate'i].
- Taban skorlar hiçbir test sonucu iddiası taşımaz.
