---
title: "IEEE39 DSA–FDIA–DoS veri kümesi"
date: "23 Kasım 2026"
lang: tr
---

Bu belge `VERI_KARTI_IEEE39.md` (v1.2, 19 Kasım 2026) dosyasının sadeleştirilmiş anlatımıdır. Yeni ölçüm ya da istatistik içermez. "Veri kartı §x" IEEE39 veri kartını gösterir. IEEE14 ile ortak kavramlar için `02_IEEE14_VERI_KUMESI` ve `01_ALAN_BAGLAMI` dosyalarına bakın. IEEE14 ve IEEE39 kümeleri ayrıdır, birleştirilmez; sistemler arası tespit edilebilirlik karşılaştırması yapılmaz.

# 1. Sistem ve hedefin durumu

ANDES `ieee39_full` varyantı: 39 bara, 46 dal (12'si transformatör), 10 jeneratör (GENROU, TGOV1N, IEEEX1, IEEEST), 19 yük (yaklaşık 5.856 MW), bara 39 slack (dış şebeke eşdeğeri). Vaka SHA-256 değeri `9c2048dc94201ee48ffe816de65d53831fa1f4b0e7fdf32f24c50f1017edcfe5`'tir (Veri kartı §1).

**Hedef ve sonucu.** IEEE39, IEEE14'ün tek kritik makine sınırını aşmak için hedeflenmiştir. Hedef tam karşılanmamıştır:

- Dondurulmuş arıza kümesi 3 $\kappa$'dır: Line_4@2, Line_11@6 ve Line_17@10.
- Kritik makineler yalnız ikidir (30 ve 32).
- Pilot taban ölçütü (en az 3 $\kappa$ ve 3 farklı kritik makine) geçmemiştir; kayıt `failed_criteria = ["floor"]` yazar. Kullanıcı 6 Kasım 2026'da "uygundur bu şekilde devam edelim" demiş, aday aynen donmuş ve sapma kaydı P1 yazılmıştır.
- Teknik rapordaki "dört arıza $\kappa$" ifadesi 19 Kasım 2026'da düzeltilmiştir: 4 $\kappa$ aday kümeydi; Line_30@25 pilotta elendi (güvensiz payı %4, [%10; %90] dışında).

Ortam: ANDES 2.0.0, Python 3.12.10, numpy 2.3.5. BLAS iş parçacığı 1'e sabitlenmiştir; $r_N$'nin bit düzeyinde tekrarlanabilirliği bunu ister.

# 2. Üretim

## 2.1 Dinamik adım

- **Gruplar.** 120 grup = 72/18/12/18 (eğitim/doğrulama/kalibrasyon/test), 3.600 nokta. Ana koşu `runs/ieee39_full_v1/` (60 grup, 51.582 TDS, çökme 0) ve ek koşu `runs/ieee39_full_v1_ext_297bb456/` (grup 60–119, 51.734 TDS, çökme 0). Çapa başına 6 nokta vardır (çapa, kayma, 3 yük basamağı, N-1); yük basamağı 10–100 MW'tır. Birleşik 120 grup 10 Kasım 2026 09:57:49'da kilitlenmiştir.
- **Arıza.** Üç fazlı kısa devre t = 1,0 s, $x_f$ = 0,001 pu (IEEE14'teki 0,01 pu IEEE39'da farklı şiddet verdiği için değiştirilmiştir). Zaman penceresi 5 s, adım 1/120 s.
- **$\kappa$ kümesi ve S\*.** Pilot (7.045 TDS, çökme 0) 4 adaydan 3'ünü bıraktı. Birincil DSA etiketi S\* = {Line_17@10, Line_4@2} çiftinin birleşimidir: çiftlerden biri güvensizse nokta güvensizdir. Dondurulmuş kritik makineler: Line_4@2 için 30, Line_11@6 için 32, Line_17@10 için 32; baskınlık payı 0,72 / 0,627 / 0,933 (eşik 0,60).
- **Etiket.** $\theta = 250$ ms, $\theta_s = 200$ ms; $y^* = 1$ güvenli, $y^* = 0$ güvensiz. S\* birleşik etiketi birincil, $\kappa$ başına etiketler ikincildir.
- **Geçerlilik.** Arızasız benzetim geçme 1,0; sınırlayıcı değişikliği 0; $\kappa$ başına çözücü belirsizliği 0 (yalnız eğitim). T15: ana koşuda 4.224, ek koşuda 4.176 sınama; tutarsızlık 0; çözümsüz sınama 107 ve 97 (yalnız bilgi; çoğu Line_11@6).

## 2.2 S-a39: temiz ölçüm ve WLS

- 3.600 × 4 = 14.400 kayıt (`runs/ieee39_static_a_88d748d4/`).
- **Ölçüm modeli.** 229 kanal: 205 gerçek sensör ve 24 sanal kanal. WLS 209 kanal ve 77 durum bileşeni kullanır (38 açı ve 39 genlik). Sanal ölçüm 12 baradadır (1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22; P = Q = 0, $\sigma = 10^{-4}$). $\sigma$ değerleri IEEE14 ile aynıdır (V 0,01; P 0,02; Q 0,03; Pf 0,02; Qf 0,03; Pg 0,02; Qg 0,03).
- Statik adım kod sürümü "sürüm8" `88d748d4`'tür; dinamik koşu sürümü `297bb456`'dır. S8 sözleşme değişikliği (x̂ kanonikleştirme, T16 sınıflaması) sonrası statik koşular sürüm8 ile yeniden koşulmuştur. Eski S-a39 kilit eki (`1e2ab319`) geçersiz kılınmıştır ve kanıt olarak kalır; bu klasör ekip arşivlerine girmez (yalnız kısıtlı klasörde: `ieee39_v1_core.zip` içinde).

## 2.3 S-b39: FDIA ve DoS türevleri

- `runs/ieee39_static_b_88d748d4/`: 129.600 türev (9 aile × 14.400). Eğitim, doğrulama, kalibrasyon, test: 77.760 / 19.440 / 12.960 / 19.440. Dışa aktarılan 116.800.
- Dışa aktarılmayan kayıtlar: 129.600 → 116.800; bunların 12.236'sı `feasible = 0` kayıttır ve `c_A = −1` ile saklanmıştır. Eğitimde dışa aktarılmayanlar: C2-R 6.662 ve C3 699 (uygulanamaz); D1 68 (yakınsamadı) ve 99 (gözlemlenemez); D2 1 ve 165; D3 1 ve 1.
- 144 eğitim türevi tohumdan bit düzeyinde yeniden üretilmiştir (BLAS = 1).

## 2.4 Türev ekler

Graf eki (G), Z1-a, Z1-c, Z1-b ve Z1-d A4, IEEE14 ile aynı yapıdadır ve yeni benzetim yapmaz (Veri kartı §2.5). Ekip arşivlerinde yalnız G ve Z1-c büyük dosyaları ile şemaları vardır; Z1-a, Z1-b (kimlik listeleri) ve Z1-d (birleştirme tablosu) ekip arşivlerine girmez.

# 3. Aile tablosu

Aile tanımları IEEE14 ile aynıdır (`02_IEEE14_VERI_KUMESI` §3): C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2 ve D3; `c_A` ve `dos` değerleri aynıdır. IEEE39'a özgü ayarlar:

| Aile | IEEE39 ayarı |
|---|---|
| C2-R | Erişim 39 RTU'nun $\lvert R \rvert \in \{8, \ldots, 11\}$'i |
| D2 | RTU kaybı $k \in \{2, 4\}$; gözlemlenemezlik eşiği %15 |
| C3 | Göreli kurallar IEEE39 bara sınıflarına uyarlanmıştır (`c3_rules39.json`) |

Temiz kayıt `c_A = 0` ve `dos = 0` olandır. D1 ve D2 negatif sınıftadır.

# 4. Bölmeler ve sayımlar

**Birim gruptur.** Bölme her bantta aynı oranla yapılır (24/6/4/6 grup); toplam 72/18/12/18 grup. Roller IEEE14'tekiyle aynıdır: eğitim model parametreleri ve eşikler; doğrulama seçim; kalibrasyon yalnız güven skoru kalibrasyonu; test ön kayıttan sonra bir kez. IEEE39 kalibrasyonu S-a39 ve S-b39 üretim aşamalarında «test dışı» sayılır (karar A-1).

Bölme dosyaları: ana 60 grup `on_kayit/split_assignment_ieee39.json` (SHA `6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17`, tohum 20261104); ek 60 grup `on_kayit/split_assignment_ieee39_ext.json` (SHA öneki `0b7340f8…`, tohum 20261107). İkisi de hiçbir IEEE39 üretim etiketi yokken önceden kaydedilmiştir. Test grupları IEEE14'ten farklıdır; her sistemin kendi haritası kullanılır.

**Bölme × aşama sayımları** (yalnız sayım; Veri kartı §4.1):

| Bölme | S-a satır | S-a satır kümesi | S-b satır | S-b satır kümesi |
|---|---|---|---|---|
| eğitim | 8.640 | 8.640 | 77.760 | 70.064 |
| doğrulama | 2.160 | 2.160 | 19.440 | 17.525 |
| kalibrasyon | 1.440 | 1.440 | 12.960 | 11.683 |
| test | 2.160 | 2.160 | 19.440 | 17.528 |

# 5. Değerlendirme katmanları

Katman tanımları IEEE14 ile aynıdır: K1 yük bandı (`group_band`), K2 topoloji (`topology_id`), K3 aile (`attack_family`), K4 saldırı büyüklüğü (`target_magnitude`), K5 DoS düzeyi (`dos_rate`; D2 $k \in \{2, 4\}$), K6 olay tipi (`event_type`). Bunlar dağılım içi dilimlerdir; «OOD» denmez. Kimlik listeleri (`strata_ids.npz`) ekip arşivlerine girmez.

K4 kesim noktaları eğitim S-b kayıtlarından (n = 51.840) bulunmuştur; onluk karşılığı yaklaşık 25,96 ve 56,21'dir. Kesişimler ve dışarıda bırakma kolu M-39 ön kaydına bırakılmıştır.

**Uygulanabilirlik süzgecinin bulgusu (yalnız eğitim).** C3'te yüksek dilimde tutulma 0,765'tir (pay 0,332'den 0,276'ya düşer; IEEE14'ten güçlü). C2-R'de 8.640 kayıttan 1.978'i (%22,9) tutulur; dilimlerde yaklaşık tekdüzedir (0,212 / 0,238 / 0,237), hücre başına yaklaşık 600–700. D3 8.638/8.640; D1 ve D2 %98,1; C1, C2-F, C2-V ve C2o %100.

# 6. Etiketler

## 6.1 DSA etiketleri

- **Birincil etiket** S\* birleşimidir (`y_star_prim`); $\kappa$ başına etiketler ikincildir (`y_star` için $\kappa$ ekli adlar). Birincil kullanımda `kappa_id` girdi değildir.
- Etiket alanları CCT sınırlarını, durum kodunu ve marjı içerir; adlar şemadaki `etiket` ve `etiket_kappa` kategorilerindedir. IEEE39 `labels` $\kappa$ başına kritik makineyi `crit_gen__<kappa>` alanında taşır; birincil etiket adları `etiket_birincil` kategorisindedir (kaynak: `feature_schema_ieee39_1.3.0.json` ve kod sınaması türevi). CCT, $\theta$ ve marj periyot biriminde yazılır ($\theta$ = 15 periyot = 250 ms, $\theta_s$ = 12 periyot = 200 ms); ham arama günlüğü `s4_cct.jsonl` saniye cinsindendir (Tanım belgesi `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md`).
- **$\kappa$ sayısı uyarısı.** Dinamik şema `feature_schema_ieee39.json` 4 $\kappa$ listeler (Line_30@25 dahil); statik şema `feature_schema_ieee39_1.3.0.json` 3 $\kappa$ listeler. Statik yasak listedeki «$\kappa$ ekli etiket 52» adı 4 $\kappa$ × 13 addır; bu sayıyı 3 $\kappa$ ile ilişkilendirmeyin. Hangi şemanın okunduğuna dikkat edin.
- DSA kapsamı $G = 1$ noktalardır; her etiket dosyasındaki 50 N-1 noktası $G = 0$'dır.
- **$\theta_s$ = 200 ms ikincil etiketi iki $\kappa$'da dejeneredir** (bkz. §7.3).
- Pilot klasörü `runs/ieee39_pilot_v1/` ekip arşivlerine girmez (yalnız kısıtlı klasörde: pilot depo arşivinde); pilot `labels.json` içindeki `y_star_prim` geçici S\* ile hesaplandığı için birincil etiket kaynağı değildir.

## 6.2 Saldırı etiketi `c_A` ve DoS bayrağı

`c_A` = 1 saldırı var, 0 saldırı yok, −1 uygulanamaz (dışa aktarımda yoktur). `dos` = 1 ölçüm kaybı var. `mask_true` saldırılan kanalları gösterir. Saldırı günlüğü `attack_log_g<N>.jsonl` dosyalarındadır. Kayıtlarda ayrıca IEEE39'a özgü `stealth_pass_cal` (kanal sayısına göre ayarlanmış test sonucu) bulunur.

## 6.3 Konum etiketleri (Z1-c)

Dosyalar `runs/ieee39_localization_v1/labels_loc_<sa|sb>_g<N>.npz` ve `schema.json`; satır kümesi graf eki ile aynıdır (S-a 14.400; S-b 116.800).

| Alan | Tür | Anlam |
|---|---|---|
| `record_id` | metin | Graf kayıt dosyasındaki dizi ile bit düzeyinde aynı |
| `y_target` | bool, kayıt × 39 | Birincil: hedef bara ve $m_b > \varepsilon$; REF içermez |
| `y_changed` | bool, kayıt × 39 | İkincil: $m_b > \varepsilon$; REF (bara 39, indeks 38) dahil |
| `y_channel` | bool, kayıt × 229 | `mask_true` aynen |
| `bus_label_defined` | bool | C1 için `false`; diğerleri `true` |

Tanım: $m_b = \max(|c_{\theta,b}|, |c_{V,b}|) / \max|c|$; $\varepsilon = 10^{-6}$ göreli. IEEE39'da sayısal kalıntı ile gerçek değişim arasında kesin boşluk yoktur; $\varepsilon$'a yakın etiketler $\varepsilon$ seçimine duyarlıdır ve $\varepsilon$ sabit kalmıştır. REF kararı (12 Kasım 2026): `y_changed` REF'i dahil eder; IEEE39'da tam erişimli saldırıların yaklaşık üçte ikisinde REF ikincil etikette işaretlenir; birincil etiket REF içermez.

Bulgular: boş `y_target` 699 kayıttır ve hepsi C2-V'dir (eğitim 424, doğrulama 87, kalibrasyon 72, test 116; yalnız sayım). REF $\in$ `y_changed` olan kayıt 40.005'tir (eğitim: C2-F 6.079, C2o 6.082, C3 5.623, D3 6.106; C2-R ve C2-V 0). $m_b \leq \varepsilon$ kalan hedef bara (bütün bölmeler): C2-R 3.777, C2-V 9.963; diğer ailelerde 0. Boş `y_target` kayıtlarının ölçütte ele alınışı M-39 ön kaydına bırakılmıştır.

## 6.4 Etiket güveni (L-val)

L-val, IEEE39'a eklenmiş etiket doğrulama koşusudur (10 Kasım 2026; n = 100, K = 20).

- **Sonuç.** 100 sonuç veren güvenli arama (ana 56 / ek 44) için etiket çevrilmesi 0; sonuçsuz 0; kesin üst %95 sınır %3,0. Ayrıca 20 güvensiz arama incelenmiştir.
- **Sınır ihlali.** 2 birimde sınır (CCT değeri) yeniden üretilemedi; ikisi de $h = 1/480$ koşusunda, $G = 1$ (grup 20, dağılım 4, yük basamağı 1 noktası, Line_17@10: marj 2,5 ms; grup 77, dağılım 0 çapa noktası, Line_4@2: marj 13,75 ms).
- **İddia sınırları.** Kapsam yalnız eğitim bölmesindeki güvenli S\* etiketleridir (Line_4@2 = 57, Line_17@10 = 43); üçler kuralı sınırı popülasyon için değildir. Line_11@6 doğrulanmamıştır. Güvenli→güvensiz yönü sınanmıştır; ters yön yalnız zayıf kanıtla ($K = 20$, 0 çevrilme, üst sınır %15) sınanmıştır. `tf_tpost15` formülden türetilmiştir, ölçülmemiştir. Doğrulanan etiket $y^*$'tır; `cct_lo` ve marj regresyon hedefleri doğrulanmamıştır.

# 7. Bilinen sınırlar

Bu bölüm veri kartı §5 ve §5.3'ün hepsini kısaltarak aktarır.

## 7.1 Z1 A5 listesindeki dokuz madde (Veri kartı §5.1)

1. **Kapsam ve iddia sınırları (§5.1.1).**
   - Sonuçlar ANDES `ieee39_full` varyantı içindir; sistemler arası tespit edilebilirlik iddiası yapılmaz.
   - Birincil etiket iki kritik makineye (30 ve 32) dayanır; "üç ya da daha fazla makine" denmez.
   - Line_11@6'nın kritik makinesi 31/32 arasında karışıktır; baskınlık payı ana koşuda 0,610, 120 grubun birleşik eğitiminde yaklaşık 0,575'tir (0,60 eşiğinin altında; iddia sınırı). Line_11@6 S\* dışındadır. Bu $\kappa$'da çözücü başarısızlık bölgesi yaklaşık 290 ms üstündedir (eğitimde 94/900 arama `fail_partial`) ve marjlar aralıkla sansürlüdür.
   - $\sigma$ ve $\theta$ çalışma varsayımlarıdır; saldırı modeli statiktir.
   - Temiz kayıtlarda klasik kötü veri testi çok sık yanlış alarm verir: eski `stealth_pass` yanlış alarmı %37,2; ayarlı `stealth_pass_cal` %1,78 (test dışı, n = 12.240). DoS altında eski %25,7–35,5, cal %1,67–2,25; C2, C3 ve D3'te `stealth_pass_cal` $\approx$ %98'dir.
   - Gözlemlenemez kayıtlar (test dışı): D1 p = 0,30 için %4,07; D2 k = 4 için %4,83; sayılar D1 138, D2 238, D3 1; C1'in yalnız telemetriye dokunan kayıtları 431/12.240.
   - DSA etki payı hesaplanmamıştır; yalnız betimleyici $|\Delta \hat{P}_{crit}|$ vardır (M-39'a ertelendi).
2. **x̂ notu (§5.1.2).** Kaynak kayıttaki $\hat{x}$ kanonik değildir: yaklaşık %0,07 kayıtta radyal bara açısı $2\pi$ kaymıştır; nadiren V < 0 ve $\theta$ $\pi$ kaymıştır. Graf dosyasındaki $\hat{x}$ kanoniktir (eğitimde S-b 72/70.064 kayıt değişti; S-a 0/8.640). T16 için bir «cep kaydı» vardır (bir D1 kaydı; radyal bara 34'te eşit J'li iki gerçek kök); üretimde 400/400 aynı çözüm bulunmuştur.
3. **C2-R kabulü (§5.1.3).** %22,9 (0,2290; test dışı); `feasible = 0` payı %77,1, deneme başına kabul %1,37. Uygulanabilir C2-R kaydı eğitimde 1.978, doğrulamada 497, kalibrasyonda 328'dir; toplam 2.803 = 1.978 + 497 + 328 ve 2.803/12.240 = %22,9. Sözleşmedeki $\approx$ %2–5 beklentisi düşük kalmıştır. IEEE14 karşılığı %3,6 ve %3,75'tir.
4. **$\sigma$ ölçeklenmedi (§5.1.4).** Aynı $\sigma$ değerleri kullanılmıştır. Ölçülen medyan $\sigma/|P_f|$ %0,93'tür. Teknik rapor ölçüm gürültüsünün akışlara göre IEEE14'ten yaklaşık 17 kat küçük olduğunu belirtir (bu çalışmada yeniden hesaplanmamıştır). 209 WLS kanalında klasik testin temiz yanlış alarmı yaklaşık %40'tır; ayarlı (Šidák) ikinci test tanımlanmıştır.
5. **Tek kritik makine (§5.1.5).** IEEE14 sınırı bu sistem için geçerli değildir; karşılığı iki kritik makinedir. Bileşik fiziksel taban çizgisi pilot eğitim örnekleminde S\* etiketinde dengeli doğruluk 0,988 verir (150 nokta, gerçek Pg, örneklem içi, iyimser, ön kayıtlı değil; keşif). Temiz testte öğrenilmiş DSA'nın bu tabanı geçmesine dayanan «çok makineli» üstünlük pratikte sınanamaz (kalan pay $\approx$ 0,01, MDE 0,08–0,12; öneri).
6. **ANDES varyantı (§5.1.6).** ANDES varyantı MATPOWER `case39`'dan belirgin farklıdır: toplam yük 58,56 pu'ya karşı 62,54 pu (P); 8 barada yük farkı; Q sınırları ANDES'te çok daha geniştir. Sonuçlar yalnız ANDES varyantı için geçerlidir.
7. **Büyüklük havuzu val/cal değerlerini de içerir (§5.1.7).** Havuz (2.040 öğe) yalnız testi dışlar; doğrulama ve kalibrasyon bölmelerinin saldırı büyüklükleri havuzdan bağımsız değildir (kaynak beyanından çıkan okuma; ayrıca ölçülmemiştir).
8. **`features_primary` eşleme kuralı (§5.1.8).** `features_primary.npz` test satırlarını içerir (S-b: 17.528, sayım) ve satır kimliği taşımaz; ekip arşivlerinde yoktur. IEEE39'da eşleme `record_id` iledir; IEEE14'teki satır sırası kuralı uygulanmaz.
9. **`changed_buses` uyumsuzluğu (§5.1.9).** Kayıtlı `changed_buses` sayısal kalıntı içerir ve REF'i dışlar; bara etiketi için `y_target` / `y_changed` kullanılır. Kalıntı oranı (eğitim): C2-F 0,897; C2-R 0,734; C2-V 0,887; C2o 0,893; C3 0,891; D3 0,893. $m_b \leq \varepsilon$ olan `changed_buses` barası 932.085'tir (eğitim 559.419; doğrulama 139.716; kalibrasyon 93.708; test 139.242; sayım). REF $\in$ `y_changed`: 40.005 kayıt.

## 7.2 Diğer sınırlar (Veri kartı §5.2)

- **CCT değeri ve marj.** CCT değeri ve marj iddiası 5 s penceresi ve $h = 1/120$ ile elde edilmiştir; L-val'de 2 birimde sınır yeniden üretilemedi. $\theta = 250$ ms'deki $y^*$ etiketi örnek kapsamında doğrulanmıştır; `cct_lo` ve marj regresyon hedefleri doğrulanmamıştır.
- Kilitten sonra bulunan hata yeni sürüm klasörüyle ele alınır. Ana kilidin `writer_sha256`'sı güncel yazıcı betiğiyle uyuşmaz; kilit kendi SHA'ları ve B2 gate'iyle geçerlidir.
- Bazı günlükler graf dosyalarını mutlak yolla kaydeder; POSIX yol sınıflaması yalnız öz sınamada sınanmıştır.
- Dinamik ve statik şemadaki $\kappa$ sayısı farkı (§6.1) dikkat ister.
- S-a39 ve S-b39 süre kestirimleri döngüyü %18–22 büyük/küçük kestirmiştir; denetim gözlemlenebilirlik örneklemi önerilenden küçüktür (rastgele 1.655, toplam 8.345; 0 uyuşmazlık).
- A10'da 20 olaydan 19'u oturdu (yalnız rapor). T15 `by_kappa` alanında dondurulmamış Line_30@25 sıfırlarla listelenir (kozmetik).
- IEEE14'ün `retry_bound_labels` alanı IEEE39'daki `retry_any_label_ieee14_def` alanına karşılık gelir; ad aynı, anlam farklıdır.

## 7.3 Bağımsız veri incelemesi bulguları (Veri kartı §5.3)

**Sınıf önseli ve maske kısa yolu (§5.3.1).** Eğitimde dışa aktarılan satırlar (toplam 78.704):

| Aile kümesi (eğitim) | Satır | `c_A = 1` | Pozitif payı |
|---|---|---|---|
| Temiz, C1, C2-F, C2-R, C2-V, C2o, C3 | 53.119 | 44.479 | %83,7 |
| D1, D2, D3 | 25.585 | 8.638 | %33,8 |

D1 ve D3'te en az bir kanal kaybı kuralla, D2'de yapı gereği sağlanır; diğer ailelerde `mask_avail` tamdır. Maske doluluğu tek başına pozitif önselini yaklaşık 50 puan kaydırır. Yalnız maske taban çizgisi havuzda 0,804, temiz ve C* altkümesinde 0,499'dur (keşif ölçümü). D3'te eksik bir kanal saldırılmamış demektir: konum etiketi için yapısal ipucu. Öneri: DoS altındaki sonuçlar «yalnız maske» taban çizgisiyle birlikte verilir; tam maskeli altküme ayrıca raporlanır.

**$\theta_s$ = 200 ms ikincil etiketi iki $\kappa$'da dejenere (§5.3.2).** Güvensiz/n sayımları:

| $\kappa$ | Eğitim | Doğrulama | Kalibrasyon | Test (yalnız sayım) |
|---|---|---|---|---|
| Line_4@2 | 0/1.800 | 0/450 | 0/300 | 0/450 |
| Line_11@6 | 0/1.800 | 0/450 | 0/300 | 0/450 |
| Line_17@10 | 166/1.800 | 37/450 | 31/300 | 62/450 |

200 ms'de S\* birleşik etiketi fiilen yalnız Line_17@10'un etiketidir; Line_4@2 ve Line_11@6 için $\theta_s$ analizi yapılamaz. Dondurulmuş tanım `y_star_prim_200`'ü ayrı raporlanan ikincil analiz olarak tanımlar. Bu analizin Line_17@10 sınırıyla nasıl raporlanacağı açık karardır. Analizin kaldırılması ya da yeni bir $\theta_s$ değeri sözleşme değişikliği ve kullanıcı kararı ister; sonuca bakılarak seçilen bir eşik yalnız keşif olarak raporlanabilir.

**Sinsi saldırının yönü (§5.3.3).** Hedef barların $\theta$ ve V bileşenleri bağımsız N(0,1) çekilir, vektör sanal ölçüm kısıtına izdüşürülür ve hedef büyüklüğe ölçeklenir. Büyüklük eşlenir, yön eşlenmez; saldırı gerçek olayların P–Q–V bağını taşımaz. Bir model bu farkı öğrenerek C2 ve C3'ü ayırabilir (çıkarım); etkisi ölçülmemiştir. Öneri: yalnız eğitim bölmesinde saldırı yönü ile olay yönü ilişkisini ölçen bir denetim.

**C2-R seçilim etkisi (§5.3.4).** Kabul edilen C2-R kayıtları (%22,9) 8–11 RTU erişimiyle tutarlı gizlenebilen hedeflerdir; sonuçlar bu koşullu dağılım için okunur.

**Kritik kanallar (§5.3.5).** $\Omega_{ii} \leq 10^{-10}$ olan kanallarda $r_N = 0$ yazılır. Test dışı kayıtlarda `n_critical` $\geq$ 1 olanlar: D1 835, D2 302, D3 51 (her aile n = 12.240). Bu kanallardaki saldırı kalıntıyla yapısal olarak tespit edilemez; `y_channel` «tespit edilebilir» bayrağı taşımaz.

**Dağıtım hijyeni (§5.3.6).** Test gruplarının kayıtları özel release arşivlerinde diğer bölmelerle birlikte durur; hijyen süreçle korunur. Kart dış paylaşımdan önce iki öneri yazar: test bölmesinin ayrı varlık olarak paketlenmesi ve SHA listelerine bölme sütunu eklenmesi (öneri). Bu paket test gruplarını ekip arşivlerine koymaz; ancak testi ayrı varlık olarak paketlemez: test, kısıtlı klasördeki özgün release arşivlerinde diğer bölmelerle birlikte durur (Paket kartı, karar A-D1). Release SHA listelerinde bölme sütunu yoktur. Kamuya açık yayım ayrı kullanıcı onayı ister.

# 8. Ekip arşivlerindeki dosyalar

Dosyalar Paket kartı §3a sınıflarına göre verilir. Yollar depo göreli yollarıdır; arşiv kökü `ieee39_egitim_dogrulama/` ya da `ieee39_kalibrasyon/` altında aynı yollar korunur. Pilot klasörü (`runs/ieee39_pilot_v1/`) ve geçersiz kılınmış eski S-a39 klasörü (`runs/ieee39_static_a_1e2ab319/`) ekip arşivlerine girmez (yalnız kısıtlı klasörde: pilot depo arşivinde, eski S-a39 klasörü `ieee39_v1_core.zip` içinde).

## G: grup başına dosyalar (her desen 120 grup; ekip arşivlerinde 90 + 12 grup)

| Desen | İçerik |
|---|---|
| `runs/ieee39_static_a_88d748d4/records_g<N>.npz` | S-a39 kayıtları |
| `runs/ieee39_static_b_88d748d4/records_g<N>.npz` | S-b39 kayıtları |
| `runs/ieee39_static_b_88d748d4/attack_log_g<N>.jsonl` | S-b39 saldırı günlüğü |
| `runs/ieee39_graph_v1_88d748d4/graph_records_sa_g<N>.npz` | S-a graf kayıtları |
| `runs/ieee39_graph_v1_88d748d4/graph_records_sb_g<N>.npz` | S-b graf kayıtları |
| `runs/ieee39_localization_v1/labels_loc_sa_g<N>.npz` | S-a konum etiketleri |
| `runs/ieee39_localization_v1/labels_loc_sb_g<N>.npz` | S-b konum etiketleri |

Eğitim + doğrulama arşivinde 90 grup × 7 desen = 630 dosya, kalibrasyon arşivinde 12 × 7 = 84 dosya beklenir.

## K2: karışık dosyalar (süzülmüş türev)

`runs/ieee39_full_v1/` ve `runs/ieee39_full_v1_ext_297bb456/` altında `labels.json` (op_id anahtarlı sözlük), `points.json` (`points[]` öğeleri) ve `s4_cct.jsonl` (IEEE39'da anahtar `<op_id>|<kappa>` (arıza adı: Line_4@2, Line_11@6 ya da Line_17@10)). Her biri `<ad>.egitim_dogrulama.<uzantı>` ve `<ad>.kalibrasyon.<uzantı>` türevleri olarak gelir; test satırları hiçbir türeve girmez.

## K2b: bölme dosyası (karartılmış türev)

Aynı iki klasördeki `split_assignment.json`. Eğitim + doğrulama türevi bütün grupları taşır; kalibrasyon ve test gruplarında yalnız `group_id`, `band` ve `split` kalır. Kalibrasyon türevi, kalibrasyon gruplarını da aynen taşır.

## K4: sabitler, şemalar ve yalnız eğitim istatistiği

- `runs/ieee39_graph_v1_88d748d4/graph_static.npz`, `channel_map.json`, `graph_schema_1.0.json`, `norm_train.json`
- `runs/ieee39_localization_v1/schema.json`
- `runs/ieee39_static_a_88d748d4/constants.json`, `runs/ieee39_static_b_88d748d4/constants.json`
- `feature_schema_ieee39.json`, `feature_schema_ieee39_1.3.0.json`

Ekip arşivlerine girmeyenler (X): `features_primary.npz`, birleşik `attack_log.jsonl`, `join_table`, `strata_ids`, L-val ve birleşik raporlar, `t14`, ham dinamik dosyalar, kilitler ve raporlar. Bunlar yalnız `KISITLI_tam_veri/` içindeki release arşivlerindedir (`ieee39_v1_core.zip`, `ieee39_v1_static_b.zip`).

# 9. Kaynaklar

IEEE39 veri kartı v1.2 (`VERI_KARTI_IEEE39.md`); Teknik rapor (`TEKNIK_RAPOR.md`, §3.5, §7 ve §11 19 Kasım düzeltmeleriyle); Paket kartı v0.4.2; `feature_schema_ieee39_1.3.0.json`. Release: `data-ieee39-v1` (özel). `TEKNIK_RAPOR.pdf` bayattır ve ekip belgelerine girmez; yalnız kısıtlı klasördeki depo arşivinde ham anlık görüntünün parçası olarak bulunur; markdown sürümü esastır (Paket kartı §5).
