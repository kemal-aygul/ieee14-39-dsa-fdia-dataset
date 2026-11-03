# Veri Üretimi Tanımları — IEEE39 eki v0.2 (taslak)

**Durum:** v0.2, 1 Kasım 2026. Gate: tur 1 BLOCK (v0.1), tur 2 BLOCK, tur 3 **PASS** (yalnız yazılı tanımlar; kod sınaması, pilot ve üretim ayrıca kullanıcı onayı gerektirir).
- v0.1 gate turu 1: BLOCK (B1–B6). v0.2 bu bulgulara ve kullanıcının hedef kararına [K, "C"] göre yeniden yazıldı. v0.1 tarihsel kayıt olarak saklanır.
- Veri üretilmedi. Bu belge hiçbir benzetimi yetkilendirmez.

**Bağlam:**
- IEEE14 kümesinde DSA etiketi tek kritik makineye bağlıdır (dondurulmuş IEEE14 tanımları `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` §6.4). IEEE39 bunun ötesine geçmek için ikinci sistemdir.
- IEEE39'da veri üretme kararı IEEE14 sonuçlarından sonra verilecekti.
- Kullanıcı kararları, 1 Kasım: benzetimsiz hazırlık şimdi yapılsın [K]; birincil DSA hedefi önceden kayıtlı iki arızalı bir kümenin birleşik etiketi, arıza başına etiketler ikincil olsun [K, "C"].
- Üretim ayrıca onaya bağlıdır.

**Kanıt etiketleri:** [R] rehber, [K] kullanıcı kararı, [Ö] önerilen yöntem / varsayım, [E] keşif ölçümü, [S] ölçülmüş sonuç (koşu yolu ile), [A] açık karar.

## 1. Dondurulmuş IEEE14 tanımlarıyla ilişki

Sistemden bağımsız kurallar `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md`'den (SHA `1f5ce8d0…`) alınır. Çelişkide bu ek IEEE39 için geçerlidir.

| Konu | v1.3 | IEEE39 |
|---|---|---|
| Varsayımlar V1–V6 | §2 | Aynen |
| CCT araması: ikili arama [20; 500] ms, tolerans 5 ms, yeniden deneme sırası, başarısız deneme sınır üretmez, 180° COI ölçütü, `unstable_then_fail` | §6.2 | Aynen; her κ için ayrı arama |
| κ etiketi: 1 = güvenli, `cct_hi ≤ θ`, 1 µs nicemleme, θ'da doğrudan iyileştirme, marj, sansür, sınıra yakın bayrağı | §6.3 | Aynen; κ başına |
| θ = 250 ms (15 periyot), θ_s = 200 ms (12 periyot), kayıt birimi periyot | §6.3 | Aynen (vaka 60 Hz) |
| Sistem etiketi, M_min | §6.3 | **Yeniden tanımlandı:** birincil etiket yalnız seçilen κ çiftinin üzerinden (§5.3) |
| Tek kritik makine sınırı ve rapor kuralları | §6.4 | **Yeniden tanımlandı:** §5.4 |
| Grup bazlı bölme, bant katmanlaması | §11 | Aynen; yeni tohum ve α bantları (§3, §9) |
| T1–T16, `audit_raw.py`, ham T13/T15 | §12 | κ başına uyarlandı (§10.2) |
| Pilot ölçütleri | §12.1 | κ başına uyarlandı (§10.3). §12.1'deki "κ kümesi kullanıcıyla yeniden değerlendirilir" kuralının yerini §5.3 ve §10.3 alır |
| Koşu kartı yapısı, sürdürme, köken alanları, ortam dökümü | §13.2 | Yapı aynen; sayılar ve kökler §10.4'te |
| Ek grup genişletmesi ve bağlayıcılık | §13.3 | **Devralınmaz.** IEEE39 için genişletme istenirse pilottan önce kendi bağlayıcılık kartıyla ön kaydı gerekir (B-K2) |
| İşletme noktası, olaylar, ölçüm modeli, saldırı kanalları, arıza seti, şema, maliyet | §4–§10 | Bu ekte |

## 2. Vaka ve ortam

| Öğe | Değer |
|---|---|
| Vaka | ANDES `ieee39/ieee39_full.xlsx` ("ANDES ieee39 varyantı"), SHA-256 `9c2048dc94201ee48ffe816de65d53831fa1f4b0e7fdf32f24c50f1017edcfe5` [E] |
| Sistem [E] | 39 bara (28'i 345 kV); 46 dal (12'si transformatör); 19 PQ yükü (5.856 MW, 1.735 Mvar; bara 39'da 400 MW, bara 31'de 80 MW); 9 PV + slack (bara 39, dış şebeke eşdeğeri, M = 1199); şönt bara 4 ve 5; 60 Hz; 100 MVA tabanı |
| Diğer modeller [E] | GENROU, TGOV1N, IEEEX1, IEEEST, BusFreq (her biri × 10); Area × 2; ACEc × 1 (ANDES yüklemede `bias` değerini düzeltiyor; benzetimde etkisiz olduğu kod sınamasında doğrulanır, B-A7) |
| Vakadaki olay | `Toggler_1` (t = 12 s'de GENROU_1 açma): bellekte kapatılır, vaka dosyasına yazılmaz |
| Adım | h = 1/120 s. [E] h = 1/30 s'de arızasız benzetim bitişte "time step reduced to zero" ile çıkış 1 verdi |
| Veri uyarısı | 9 GENROU'da `xl ≤ xd2` tipik sınır uyarısı; vaka verisi olduğu gibi kullanılır |
| Hat sınırı | `rate_a = 0`; hat yüklenmesi denetlenemez, dal akışları kaydedilir |
| Sınırlayıcı izleme | TGOV1N VMAX/VMIN değişirse nokta reddedilir. IEEEX1 ve IEEEST parametre değişiklikleri `limiter_warnings` alanına yazılır; oran ≤ %5 olmalıdır (v1.3 §4 ve §12.1 ile aynı) |
| Kod | IEEE14 çekirdeği dondurulmuştur. IEEE39 için ayrı çekirdek `generator/gen_core39.py` ve sürücü `generator/full39.py` yazılır. Ortak kısımlar kopyalanır; kaynak dosyanın SHA'sı kayda geçer. Süreç sayısı (`--nproc`) ve bütçe (`--budget`) `generator_version`'a girmeyen komut satırı parametreleridir; değerleri her başlatmada `run_log.jsonl`'a yazılır |

## 3. İşletme noktaları

Fizibilite taramasının (`IEEE39_FIZIBILITE.md`, v2) örnekleme kuralları esas alınır. O taramada 40 noktanın 40'ı arızasız benzetimi geçti ve TGOV1N ayarlaması olmadı [S, `runs/feas39_v2/`].

| Konu | Tanım | Kaynak |
|---|---|---|
| Yük | Ortak α ~ U[0,80; 1,05], P ve Q birlikte; bara başına ±%5. Bantlar [0,80; 0,883), [0,883; 0,967), [0,967; 1,05]. Not: fizibilite kabul edilen noktalarda α < 0,86 örneklemedi; en düşük bant pilotta ilk kez sınanır | [Ö] |
| Dağılım | Her PV için p ~ U[0,55; 1,00] × pmax (vaka pmax) | [Ö]; fizibilite |
| Slack penceresi | P_slack ∈ [3; 9] pu; ön süzgeç kayıpları ≈ %1 kabul eder | [Ö]; fizibilite |
| Gerilim | Bütün baralar [0,90; 1,10] pu. Neden: temel vaka zaten bara 6'da V = 1,073 pu veriyor [E]; IEEE14'ün [0,94; 1,06] penceresi değiştirilmemiş vakayı reddederdi | [Ö] |
| Q sınırları | ANDES ieee39 varyantının PV qmax/qmin değerleri. Bu varyantın yükleri MATPOWER `case39`'dan farklı olabilir (yük toplamı doğrulanmadı); bu yüzden kaynak "ANDES varyantı" olarak kaydedilir (B-A3) | [Ö] |
| Q politikası | `PV.pv2pq = 1` | v1.3 ile aynı |
| Geçerlilik | Güç akışı yakınsar → sınırlar sağlanır → dinamik başlatma (TGOV1N değişirse ret) → 5 s arızasız benzetim: max\|δ(t)−δ(0)\| < 0,1° ve max\|ω−1\| < 1e-4 | v1.3 §4. Fizibilitede eşik 1° idi; burada v1.3 eşiği uygulanır |
| Çapa | 60 yük seviyesi × 5 dağılım = 300 çapa. Grup başına 8 aday; arızasız benzetimi geçen ilk 5'i çapa olur | [Ö] |

## 4. Fiziksel olaylar

Çapa başına 1 kayma, 3 yük basamağı ve 1 N-1 (v1.3 §5 yapısı). Büyüklükler keyfî önerilerdir [Ö]. Pilotta yalnız raporlanır, değiştirilmez.

| Olay | Tanım |
|---|---|
| Kayma | α ×U[0,98; 1,02]; α aralık dışına çıkarsa yeniden çekilir. Bara ×U[0,99; 1,01]. PV + N(0; 0,05) pu; aralık dışına düşerse yeniden çekilir. Gerekçe: 0,05 pu, IEEE39 PV aralığı genişliğinin %1,1–2'sidir; IEEE14'te 0,01 pu aralığın %1,4–2'siydi |
| Yük basamağı | 19 yük barası × {10, 25, 50, 100} MW × ±. Azalış ≤ %80, artış ≤ %100 bara yükü. Ortalama bara yüküne (308 MW) göre %3–32; IEEE14'te %10–100 idi |
| N-1 | 46 dal − 11 ada oluşturan dal = 35 dal. Ada oluşturanlar: Line_22 (16–19 hattı), Line_35–37 ve Line_40–46 (transformatörler) [E]. κ dalı açık olan nokta yalnız o κ için `kappa_incompatible` alır |
| Oturma doğrulaması (A10) | v1.3 §5 ölçütü. Koşu başına 20 olay: tohumla seçilen 10 adet 100 MW yük basamağı ve ‖Δh/σ‖'si en büyük 10 N-1 |

## 5. Arızalar ve etiketler [K "C"][Ö]

### 5.1 Arıza tanımı ve κ kümesi

- **Arıza:** Üç fazlı kısa devre, t_f = 1,0 s, **xf = 0,001 pu**, rf = 0. Temizleme anında arıza kalkar ve κ dalı açılır.
  - xf'nin gerekçesi:
    - [E, 4 TDS; Line_17@10, α 1,047]: xf = 0,01 arıza barasında 0,365 pu kalan gerilim bıraktı.
    - [S, `runs/feas39_v2/probes.jsonl`]: xf = 0,001 ile 40 noktalık taramada ortanca kalan gerilim 0,056 pu oldu (%5 / %95: 0,037 / 0,186). Bu, IEEE14'teki ≈ 0,05 pu ile eşleşiyor.
- **κ kümesi (4):**
  - **Seçim:** Fizibilitede uygun çıkan 5 κ arasından "her kritik makine için, o makinenin en sık kritik makine olduğu κ" kuralıyla seçildi. Eşitlikte makinenin payı belirleyicidir.
  - **Zaman:** Kural fizibilite verisi görüldükten sonra yazıldı; üretim verisinden önce kayıtlıdır.

| κ | Dal | Güvensiz pay [S] | Kritik makine (kararsız denemelerde) [S] | Tek değişkenli ayırıcılık [S] |
|---|---|---|---|---|
| Line_4@2 | 2–25 | %32,5 | 30 (13/13) | Pg30 1,000 |
| Line_11@6 | 6–7 | %25 | 31 (7/10) | Pg31 0,897 |
| Line_17@10 | 10–13 | %47,5 | 32 (16/19) | Pg32 1,000 |
| Line_30@25 | 25–26 | %22,5 | 37 (9/9) | Pg37 0,989 |

Kaynak: `runs/feas39_v2/pairs.json` (`generator/feas39_pairs.py`; 40 nokta, gerçek Pg; ayırıcılık max(AUC, 1 − AUC), kaba). Line_3@2 (%40; makine 30 ve 37) yeni bir makine eklemediği için dışarıda kaldı.

### 5.2 Etiketler

- **κ başına (ikincil):** Her κ için v1.3 §6.3 kuralları: `y_star__κ`, marj, sansür, sınıra yakın bayrağı, θ_s alanları.
- **Birincil etiket:** Önceden kayıtlı κ çifti S* üzerinde birleşik etiket. Herhangi bir κ ∈ S* güvensizse 0; ikisi de güvenliyse 1; aksi hâlde belirsiz. Marj M_S* = min_{κ∈S*} M_κ. Sansür ve kısmi bayrakları v1.3 §6.3'teki gibidir.
- Dört κ'nın birleşik etiketi yalnız raporlanır.
- θ_s = 200 ms için birincil etiket `y_star_prim_200` aynı kuralla tanımlanır. İkincil analizdir, ayrı raporlanır.
- G = 0 (N-1) noktalarında S*'teki bir κ `kappa_incompatible` ise birincil etiket `prim_incompatible` olur. Bu kayıtlar birincil analize girmez; G = 0 kayıtlar DSA eğitimine zaten girmez.

### 5.3 Birincil çiftin seçim kuralı (fizibilite sonrası yazıldı; üretim verisinden önce kayıtlı)

1. **Adaylar:** §5.1'deki 4 κ'dan oluşan 6 çift. Her çiftteki iki κ'nın baskın kritik makineleri farklıdır.
2. **Kısıtlar:** Birleşik etikette azınlık payı ≥ %15; belirsiz ≤ %5.
3. **Amaç:** En güçlü tek değişkenli ayırıcılığı, max_v max(AUC, 1 − AUC), en küçük olan çift seçilir. v ∈ {α, Pg × 10, Qg × 10, ΣP_PV}.
4. **Eşitlik bozma:** Azınlık payı büyük olan seçilir; sonra κ adlarının alfabetik sırası.
5. **Uygulama:** Kural önce fizibilite verisine uygulanır (geçici seçim, aşağıda). Sonra pilotun eğitim gruplarına yeniden uygulanır. Pilot sonucu bağlayıcıdır ve tam üretimden önce dondurulur. Test, doğrulama ve kalibrasyon verisi kullanılmaz.
6. **Taban:** Pilotta hiçbir çift kısıtları sağlamazsa ya da §10.3'e göre 3'ten az κ kalırsa üretim durur ve kullanıcıya gidilir.

**Fizibilite verisine uygulama (geçici)** [S, `runs/feas39_v2/pairs.json`, `generator/feas39_pairs.py`, 40 nokta]:

| Çift | Azınlık | En güçlü tek değişken |
|---|---|---|
| **Line_11@6 + Line_30@25** | %47,5 | Pg33 0,757 |
| Line_4@2 + Line_11@6 | %50 | Pg30 0,832 |
| Line_17@10 + Line_30@25 | %40 | Pg32 0,867 |
| Line_4@2 + Line_30@25 | %47,5 | Qg30 0,895 |
| Line_4@2 + Line_17@10 | %37,5 | Pg32 0,928 |
| Line_11@6 + Line_17@10 | %45 | Pg32 0,949 |

Geçici S* = {Line_11@6, Line_30@25}. Kritik makineler 31 ve 37'dir.

### 5.4 Taban çizgileri, katmanlama ve iddia sınırı (v1.3 §6.4'ün karşılığı)

1. **Birincil etiket için iki zorunlu taban çizgisi:**
   - **(a) Bileşik fiziksel taban çizgisi:**
     - Kural: S*'teki herhangi bir κ için P_crit(κ) ≥ t_κ ise güvensiz.
     - P_crit(κ) ve t_κ §5.4 kural 2'deki gibidir; her t_κ eğitim bölmesinde, temiz kayıtlarda, `y_star__κ`'ya göre seçilir.
     - Değerlendirme `y_star_prim` üzerinedir.
     - [S, fizibilite, 40 nokta, gerçek Pg, örneklem içi ve iyimser]: dengeli doğruluk 0,90, yanlış güvenli oranı 0,105 (`generator/feas39_pairs.py` → `runs/feas39_v2/pairs.json`).
   - **(b) En iyi tek değişken:**
     - Aday değişkenler ve sıra: SSE kestiriminden P̂_30 … P̂_39, Q̂_30 … Q̂_39, sonra telemetri P_G30 … P_G39, Q_G30 … Q_G39.
     - Değişken, yön ve eşik yalnız eğitim bölmesinde, temiz kayıtlarda seçilir; ölçüt en büyük dengeli doğruluktur.
     - Eşitlikte önce listedeki sıra, sonra küçük eşik.
     - [S, fizibilite, aynı koşullarda]: dengeli doğruluk 0,79 (Pg37; aynı dosya).
   - Karşılaştırma ve geçme tanımı v1.3 §6.4 kural 1 ile aynıdır: aynı kilitli test bölmesi; temiz ve her saldırı ailesi için ayrı; dengeli doğruluk, yanlış güvenli ve yanlış güvensiz oranı; grup bootstrap aralıkları. 60 grupla test bölmesi 9 gruptur; aralıklar geniş olacaktır (§13.3 devralınmadı; genişletme B-K2).
2. **κ başına etiketler için zorunlu taban çizgisi:**
   - Değişken κ'ya göre sabittir: kritik makinenin P'si. Line_4@2 → P̂_30, Line_17@10 → P̂_32, Line_30@25 → P̂_37; bu baralarda yük yoktur, değer SSE enjeksiyon kestiriminden alınır. Line_11@6 → telemetri P_G31, çünkü bara 31'de 80 MW yük vardır.
   - Yön: P ≥ t ise güvensiz.
   - Eşik κ başına, eğitim bölmesinde, temiz kayıtlarda seçilir.
   - Raporlama: κ başına ve havuzlanmış.
3. **Saldırı etkisi katmanlanır:** DSA kararını değiştiren saldırılar, S*'teki her κ'nın kritik makine kanal kümesine dokunup dokunmadıklarına göre ayrı raporlanır.
   - Kanal kümesi: makine barasının P ve Q enjeksiyonu; o baraya bağlı dalların akışları; makinenin P ve Q telemetrisi; bara gerilimi.
   - Her katmanın paydası verilir.
4. **İddia sınırı:**
   - κ başına etiketler neredeyse tek değişkenlidir.
   - "Çok makineli" iddiası yalnız birincil etiket için yapılır. Öğrenilmiş DSA'nın bu iddiayı desteklemesi için bileşik fiziksel taban çizgisini, 1(a), geçmesi gerekir. Geçemezse bu açıkça raporlanır: birincil etiket büyük ölçüde iki eşiğin birleşimidir.
   - Tek bir arıza içinde çok makineli etkileşim iddia edilmez.
   - Sonuçlar ANDES ieee39 varyantı içindir.

## 6. Ölçüm modeli ve SSE

| Grup | Kanal | Saldırılabilir |
|---|---|---|
| Bara gerilimi | V, 39 bara | Evet |
| Enjeksiyon | P, Q; sıfır enjeksiyonlu olmayan 27 bara × 2 = 54 | Evet |
| Sanal ölçüm | Sıfır enjeksiyonlu 12 bara (1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22) × P, Q = 24; σ = 1e-4. Bara 5'te yalnız şönt vardır; devralınan h(x) şöntü ağ modeline kattığı için enjeksiyonu sıfırdır | Hayır |
| Dal akışı | P, Q; gönderen uç, 46 × 2 = 92 | Evet |
| Jeneratör telemetrisi | P, Q; 10 × 2 = 20; SSE dışında | Evet (A8) |

- **WLS kümesi:** 39 + 54 + 24 + 92 = 209 kanal. Durum boyutu n = 77. Fazlalık 2,71 (IEEE14: 3,04).
- **z:** 229 kanal (39 V + 39 P + 39 Q + 46 Pf + 46 Qf + 10 Pg + 10 Qg).
- **Kod sınamasında doğrulanacaklar (B-A2):**
  - gözlemlenebilirlik ve WLS rank;
  - σ = 1e-4 sanal ölçümlerle kazanç matrisinin koşul sayısı;
  - T2 (gürültüsüz ölçümle x*'ın bulunması).
- **σ:** IEEE14 ile aynı taslak değerler. Not (A6): σ ölçeklenmediği için IEEE39'da fiziksel olayların ‖Δh/σ‖ değeri IEEE14'tekinden büyüktür. A6 iki sistem için birlikte kapanır.
- **Gürültü örneği:** nokta başına 4.
- **SSE:** v1.3 §8 ile aynı.
- **RTU:** Her bara bir RTU'dur. Bara gerilimi, enjeksiyon ve o baradan çıkan dal akışları aynı RTU'dadır.

## 7. Siber türevler

- v1.3 §9 ile aynı aileler (C1, C2, C2o, C3, D1–D3) ve erişim modelleri: tam erişim; 3–4 rastgele RTU; V güvenli.
- Not: 39 RTU'dan 3–4'ü, IEEE14'teki 14 RTU'dan 3–4'üne göre daha küçük bir saldırgan payıdır.
- Telemetri tutarlılığı yüksüz 8 jeneratör barasında sınanabilir (IEEE14'te 2 barada).
- A8 ve A9 iki sistem için ortak karardır.

## 8. Kayıt şeması

- **Ayrı şema dosyası** `feature_schema_ieee39.json` yazılır. İzin listesi v1.3 §10 ile aynı adları taşır; boyutlar farklıdır: `z` 229, `x_hat` 77, `r` / `r_N` 209.
- **Birincil veri (nokta-kayıt satırı):** Etiket yalnız `y_star_prim` (S* üzerinde) alanından alınır. `kappa_id` bu satırlarda yoktur.
- **İkincil veri (kayıt × κ satırı):**
  - Her kayıt 4 κ satırına açılır. Etiket yalnız o satırın `y_star__κ` alanından alınır.
  - `kappa_id`, 4 κ üzerinde sabit sıralı bir tek-sıcak kodlamadır; sırası şema dosyasında yazılır.
  - Bir noktanın bütün κ satırları aynı gruptadır ve aynı bölmede kalır.
- **Yasak listeye eklenir:** Şema dosyasında adlar tek tek yazılır.
  - Her κ için: `y_star__κ`, `y_star_200__κ`, `cct_lo_cyc__κ`, `cct_hi_cyc__κ`, `cct_status__κ`, `had_fail__κ`, `refined_at_theta_cyc__κ`, `margin_cyc__κ`, `margin_200_cyc__κ`, `margin_censored__κ`, `near_flag__κ`, `crit_gen__κ`.
  - Ayrıca: `y_star_prim`, `y_star_prim_200`, `M_prim_cyc`, `M_prim_200_cyc`, `y_star_sys4`, `M_min*`, `prim_incompatible`.
- **T7 için ek negatif sınama:** κ ekli bir etiket sütunu girdiye eklenince T7 başarısız olmalıdır.

## 9. Bölme

- v1.3 §11 kuralları uygulanır: 60 grup; bant başına 12 / 3 / 2 / 3; grup = yük seviyesi.
- Bölme tohumu **20261104**. Bölme dosyası `on_kayit/split_assignment_ieee39.json`, bu belge gate PASS aldıktan sonra ve pilottan önce kaydedilir; SHA-256 değeri kayda geçer. Dosya grupların α ve yük sapmalarını da sabitler.
- Nokta düzeyi ana tohum **20261105**. Anahtarlar v1.3 ile aynı yapıdadır: `(1, gid, 1)` ve `(1, gid, 10 + dispatch_id)`.
- Koşu düzeyi seçim anahtarları: 8 (N-1 alt kümesi), 9 (A10), 5 (T13), 6 (T15).
- Pilot yalnız eğitim gruplarından yapılır.

## 10. Testler, pilot ve koşu kartları

### 10.1 Maliyet [E, doğrulanmadı]

Hız ≈ 1,2 s/TDS (fizibilite: 509 TDS / ≈ 10,5 dk, 6 süreç). Arama başına ≈ 9 TDS varsayılır (IEEE14 κ1 ölçümü). 4 κ.

| Adım | Kapsam | TDS | Süre |
|---|---|---|---|
| Kod sınaması | 1 çapa + 5 komşu × 4 κ, T13a, T15 yordamı, rank / koşul sayısı, A10 mekanizması | ≈ 350 | ≈ 10 dk |
| Pilot | 6 eğitim grubu, ≈ 150 nokta × 4 κ = 600 arama; T15 κ başına | ≈ 7.000 | ≈ 2,5 sa |
| Tam üretim (60 grup) | 1.550 nokta × 4 κ = 6.200 arama; arızasız ≈ 2.000; T15 κ başına ≈ 1.800; iyileştirme, A10, T13 | ≈ 60.000 | ≈ 20 sa |

### 10.2 Testlerin κ başına uyarlanması

- **T10, T12:** Her κ araması için ayrı.
- **T13a:** 5 çapada güç akışı ve h(x*) bit düzeyinde. Bir çapanın 4 κ araması `cct_probes` düzeyinde yeniden üretilir (≈ 36 TDS).
- **T14:** κ × bölme bazında. Birincil etiket için de bölme bazında.
- **T15:** κ başına 20 rastgele `ok` arama ve bütün `unstable_then_fail` aramaları; her aramaya 4 denetim. Geçerli sayılmak için κ başına en az 15 tam arama gerekir. Ham kayıt `t15_probes.jsonl` dosyasına, κ alanıyla birlikte yazılır.
- **N-1 alt kümesi:** 50 nokta, bütün κ'lar için ortak. Bir κ dalı açık olan nokta o κ için `kappa_incompatible` alır ve öteki κ'lar için alt kümede kalır.

### 10.3 Pilot ve tam üretim ölçütleri

Ölçütler κ başına değerlendirilir, havuzlanmaz. Bir karara dayanak olan sayılar yalnız eğitim bölmesinden alınır.

**Pilot (yalnız eğitim grupları):**

| Ölçüt | Eşik | Bir κ'da geçmezse |
|---|---|---|
| Arızasız benzetim geçme oranı (nokta bazında) | ≥ %90 | Pilot durur, kullanıcıya gidilir |
| Çözücü kaynaklı belirsizlik (`fail_none` ya da θ'yı belirleyemeyen `fail_partial`) | κ başına ≤ %5 | O κ dışarıda kalır |
| Belirli etiket ve güvensiz pay | κ başına belirli ≥ %95 ve güvensiz pay [%10; %90] | O κ dışarıda kalır |
| Birincil çift (S*) | §5.3 kalan κ'lara uygulanır: azınlık ≥ %15, belirsiz ≤ %5 | Çift yoksa kullanıcıya gidilir |
| Taban | En az 3 κ ve 3 farklı kritik makine | Kullanıcıya gidilir |
| T15 | κ başına 0 tutarsızlık | Kullanıcıya gidilir |
| Sınırlayıcı değişikliği (IEEEX1, IEEEST) | ≤ %5 | Kullanıcıya gidilir |

Pilottan sonra κ kümesi ve S* dondurulur. Dondurma kaydı SHA ve zamanla `docs/PROJECT_STATE.md`'ye yazılır.

**Tam üretim (dondurulmuş κ kümesi ve S*):**
- κ kümesi ve S* değiştirilmez; yeniden seçim yapılmaz.
- Bir ölçüt geçmezse koşu durur ya da kullanıcıya gidilir. Ölçütler: arızasız benzetim geçme oranı ≥ %90; κ başına çözücü kaynaklı belirsizlik ≤ %5; κ başına T15'te 0 tutarsızlık; sınırlayıcı değişikliği ≤ %5.
- **Önceden kayıtlı yedek:** S*'teki bir κ çözücü kaynaklı belirsizlik ölçütünü geçmezse birincil analiz "yapılamadı" olarak raporlanır. Yerine başka bir çift konmaz. İkincil analiz (κ başına) geçen κ'larla yapılır.
- Sınıf payı ölçütleri tam üretimde yalnız raporlanır. Test, doğrulama ve kalibrasyon sayıları hiçbir karara girmez (v1.3 §13.2).
- **Durdurma:** Her κ'nın ilk 50 aramasından sonra çözücü kaynaklı belirsizlik > %15 ise koşu durur ve rapor edilir.

### 10.4 Koşu kartı alanları

| Alan | Kod sınaması | Pilot | Tam üretim |
|---|---|---|---|
| Çıktı kökü | `runs/ieee39_codetest_v1/` | `runs/ieee39_pilot_v1/` | `runs/ieee39_full_v1/` |
| Bütçe | ≤ 600 TDS | ≤ 9.000 TDS | ≤ 75.000 TDS |
| Süreç ve bellek | 6 süreç, 12 GB | Aynı | Aynı |
| Tohumlar | §9 | §9 | §9 |
| Onay | Kullanıcı | Kullanıcı | Kullanıcı |

**Çökme politikası (B-A1):**
- Bir süreç çökmesi (çıkış 139 gibi) kesinti sayılır. v1.3 §13.2'deki sürdürme kuralı uygulanır ve her olay `run_log.jsonl`'a yazılır.
- Yarıda kalan anahtarlar, kaldığı yerden sürdürmede deterministik olarak yeniden hesaplanır.
- Kod sınamasında ve pilotta 3. çökmede koşu durur ve kullanıcıya gidilir. Pilotta çökme oranı ölçülür; tam üretimin çökme eşiği bu orana göre pilottan sonra, tam üretimden önce kayda geçer. Fizibilitede oran 509 TDS'de 1 idi; 60 bin TDS'lik koşuda sabit 3 eşiği gereksiz yere tetiklenebilir.
- Kod sınamasından önce fizibilitedeki çökme yeniden üretilmeye çalışılır. Yeniden üretilemezse bu politika geçerli kalır ve not edilir.

## 11. Kullanıcı kararları ve açık işler

| # | Konu | Durum |
|---|---|---|
| B-K1 | κ sayısı | Kapandı: 4 (her kritik makineye bir κ); birincil hedef S* çifti [K "C"] |
| B-K2 | Grup sayısı / genişletme | Kapandı [K, 1 Kasım]: önce 60 grup. Genişletme (120 grup) istenirse pilottan önce kendi bağlayıcılık kartıyla ön kayıt gerekir; pilottan sonra genişletme kararı verilmez |
| B-K3 | Zaman | Öneri: kod sınaması ve pilot IEEE14 ek koşusundan sonra |
| B-A1 | Fizibilitedeki çökme | §10.4 politikası; kod sınamasından önce yeniden üretme denemesi |
| B-A2 | Gözlemlenebilirlik, rank, koşul sayısı | Kod sınaması |
| B-A3 | Q sınırları ve yükler: ANDES varyantı ile MATPOWER `case39` karşılaştırması | Pilottan önce; yalnız kayıt amaçlı |
| B-A4 | Olay büyüklükleri | Donduruldu (§4); pilotta yalnız rapor |
| B-A5 | CCT arama aralığının yeterliliği (`above_range` payı, κ başına) | Pilot raporu |
| B-A6 | Arama başına TDS ve hız | Pilot; tam üretim kestirimi yenilenir |
| B-A7 | ACEc ve Area modellerinin benzetimde etkisizliği | Kod sınaması |

## 12. Sınırlar

- κ seti ve S* çifti 40 noktalık fizibilite verisine dayanır (ayırıcılık ±0,05 mertebesinde kaba). S* pilotta yeniden seçilir.
- θ'nın literatür yorumu (yedek koruma + pay) çalışma varsayımıdır. Türk yönetmeliğindeki 140 ms 400/154 kV içindir; bu vaka 345 kV ve 60 Hz'dir [Ö].
- IEEE39 ve IEEE14 kümeleri aynı yöntemle üretilir, ama ayrıdır ve birleştirilmez.

## 13. Kapsam ve iddia sınırları

Bu bölüm `VERI_SOZLESMESI.md` v0.2 §1'deki IEEE14 kapsam sınırlarını IEEE39'a uyarlar. Bölüm, gate PASS'ten sonra eklendi; hiçbir kuralı değiştirmez.

- **Proje kapsamı:** Bu IEEE39 kümesi İP-1'in resmî veri havuzu değildir. Sonuçları NE68, WECC240 ve ACTIVSg hedeflerine taşınmaz. Proje iş paketleri, kitap bölümü (`book chapter/`) ve önceki yayınlar ayrı kapsamdır; bu küme onların verisini, bölmelerini ve test kümesini kullanmaz.
- **Kapsamda olanlar:**
  - Geçici rotor açısı kararlılığı etiketleri. Bunlar dinamik benzetimle (CCT) üretilir, ama bir olay öncesi güvenlik değerlendirmesinin etiketleridir; dinamik olay sınıflandırması değildir.
  - Sınırlı ve sabit bir olay senaryosu kümesi (4 κ) [R §4.2-5].
- **İddia edilmeyecekler:**
  - düşük atalet davranışı;
  - gerçek zamanlılık;
  - DSE;
  - başvurudaki >%95 Accuracy/F1 hedefinin karşılandığı;
  - gerçek bir SCADA/PMU ağına genellenebilirlik;
  - κ kümesi dışındaki arızalara, başka topolojilere ya da başka işletme aralıklarına genelleme;
  - tek bir arıza içinde çok makineli etkileşim (§5.4);
  - MATPOWER `case39` ile eşdeğerlik (vaka ANDES varyantıdır);
  - IEEE14 ve IEEE39 sonuçlarının tek bir veri kümesi gibi birleştirilmesi.

