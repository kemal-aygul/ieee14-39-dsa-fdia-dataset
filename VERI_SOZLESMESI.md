# Faz 0 veri sözleşmesi: IEEE14 statik durum kestirimi + FDIA + DoS

> **Geçersizlik notu (1 Kasım 2026):** Bu taslağın yerini `VERI_URETIMI_TANIMLARI_v1.md` aldı; dondurulmuş sürümü `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md`. IEEE39 için `VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` geçerlidir. Çelişkide Tanımlar belgeleri geçerlidir.
>
> **Artık geçersiz olanlar:**
> - §3 vaka dosyası: `ieee14.json` yerine `ieee14_full.xlsx` kullanılıyor; SHA Tanımlar §3'te.
> - §3 "Bu fazda TDS ve EIG yok": CCT etiketleri için TDS kullanılıyor.
> - §1 iddia listesindeki "dinamik ya da geçici olaylar" ve "PD-SA etiketleri": geçici rotor açısı kararlılığına dayalı olay öncesi DSA etiketleri artık kapsamdadır. Dinamik olay sınıflandırması ise yine iddia edilmez.
> - §1 "Hat... statik veri kümesi" ifadesi: kümede artık dinamik benzetimden türetilmiş etiketler de var.
>
> **Hâlâ geçerli olanlar:**
> - §1 kapsam sınırları: İP-1'in resmî veri havuzu değildir; sonuçlar NE68, WECC240 ve ACTIVSg'ye taşınmaz.
> - §1 iddia edilmeyecekler: düşük atalet davranışı, DSE, gerçek zamanlılık, başvurudaki >%95 hedefi, gerçek ağa genellenebilirlik.
> - §3 kitap bölümünden ayrım.
>
> Bu sınırlar IEEE39 için IEEE39 eki §13'te yeniden yazıldı.

**Durum:** TASLAK v0.2, 28 Ekim 2026. Hiçbir veri üretilmedi. v0.1, bağımsız plan denetiminde (gate-reviewer) **BLOCK** aldı. v0.2 bu bulguları işler; kalan engeller §11'deki ekip kararlarıdır. Karar bekleyen madde uygulanmaz. Duman testi için yalnız §11'de "geçici" diye işaretli değerler kullanılabilir.
**Kapsam:** TÜBİTAK 1001 / 126E431, İP-1 veri hattının ön analizi ve İP-2 Faz 0–1 (WLS-SSE, gözlemlenebilirlik, residual/J, normal/fiziksel/FDIA/DoS davranışı). Kaynaklar: `../26_Ekim_2026_IP2_Izleme_Onarim_Kestirim_Guncel.pdf` §3–6, §9–10, §14, §19, §23.1–23.2 ve başvuru PDF'i §2.1 (Katman 0).
**Üst sözleşme:** `../docs/ML_EXPERIMENT_CONTRACT.md`. Bu dosya onu bu faaliyete uyarlar, yerine geçmez.

## 1. Amaç ve sınır

Amaç, İP-2 Faz 1 yöntemlerinin (WLS-SSE, SSE-BDD, snapshot olay ayırt edici M0–M1) geliştirilip sınanabileceği küçük bir statik veri kümesi ve onu üreten hattı kurmaktır. Veri kümesinin kökeni izlenebilir, etiketleri doğrulanmış olmalıdır. Asıl çıktı hat ve şemadır.

Bu IEEE14 kümesi **İP-1'in resmî veri havuzu değildir** (İP-2 dokümanı §14). Sonuçları NE68, WECC240 ve ACTIVSg hedeflerine taşınmaz.

**İddia edilmeyecekler:**
- düşük atalet davranışı,
- dinamik ya da geçici olaylar,
- DSE ve PD-SA etiketleri,
- gerçek zamanlılık,
- başvurudaki >%95 Accuracy/F1 hedefinin karşılandığı,
- gerçek bir PMU/SCADA ağına genellenebilirlik.

## 2. Ön kayıtlı sorular

| No | Soru | Tür | Ölçüt |
| --- | --- | --- | --- |
| Q0 | Hat; fiziği, etiketleri ve bölmeleri doğru üretiyor mu? | Veri kalitesi kapısı | §8'deki testlerin tamamı geçer; geçmezse veri kullanılmaz |
| Q1 | χ²/LNR tabanlı SSE-BDD, stealthy olmayan FDIA'yı yakalıyor, tam bilgili AC-stealthy FDIA'yı kaçırıyor mu? | Hattın sağlamasıdır; literatürde bilinen davranıştır, özgün bulgu değildir | §8 T4 |
| Q2 | DoS kanal kayıpları gözlemlenebilirliği ve kestirim hatasını nasıl etkiliyor? | Betimleyici | Kayıp türü ve oranına göre gözlemlenemez oran ve RMSE |
| Q3 | Veri, M0 ile M1'in karşılaştırılmasına yeterli mi? | Hazırlık | Her alt sınıfta ve her OOD alt kümesinde kök sayısı, §11 K10'da belirlenecek alt sınırın üstünde |

Q1 için kaynaklar (künyeleri henüz doğrulanmadı): Liu, Ning ve Reiter 2009 (DC stealthy FDIA); Hug ve Giampapa 2012 (AC FDIA). Künyeler `KAYNAK_KAYDI.md`'ye doğrulanarak eklenecek. Q1–Q3 hakkında bilimsel sonuç raporlamak ayrı bir ön kayıt ve kilitli test gerektirir.

## 3. Şebeke, yazılım ve köken

- **Simülatör:** ANDES 2.0.0, Python 3.12.10.
- **Önerilen vaka:** `ieee14/ieee14.json`. SHA-256 `2c6c792c29f0e8a13301b1b029f2289f940b0fd5a765c934c25d1ce83948bd7b` (denetçi tarafından hesaplandı; üretim sırasında yeniden doğrulanır). 14 bara, 20 hat/trafo, 100 MVA. Kaynak dosyaya yazılmaz. Vaka ve kod lisansı (ANDES GPL-3.0, hazır vaka verisi) `KAYNAK_KAYDI.md`'ye yazılır.
- **Vakanın özellikleri** (denetçi kontrolü):
  - Bara 7 sıfır enjeksiyonlu.
  - 8–7 hattı radyal.
  - Yüklemede `PV.pv2pq=0` olduğu için jeneratör Q sınırları uygulanmıyor.
- **Keşif kontrolleri (tek tohum):** 28 Ekim'de tek tohumla yapılan keşif çalıştırmasında `SE.run` ile J = 32,86 elde edildi. Tohum kaydedilmediği için bu değer kanıt sayılmaz. Denetçinin 400 tohumlu kontrolünde ortalama J 55,10, alarm oranı 0,0525 çıktı; χ²(55) ile KS testi p = 0,75. Bu iki kontrol yalnız keşif amaçlıdır.
- **Kitap bölümünden ayrım:** `book chapter/` başka bir dosya kullanıyor (`ieee14_fault.xlsx`), konusu da PMU DoS ile üretken onarım. Bu faaliyet o projenin verisini, bölmelerini ve test kümesini kullanmaz. Kod yeniden kullanılırsa dosya, hash ve lisans kaydedilir.
- **Ortam:** Proje klasöründe ayrı bir `.venv-andes` kurulması öneriliyor (K9). `book chapter/.venv-andes` yalnız keşifte kullanıldı.
- **Çözüm türü:** AC güç akışı (yarı-durağan). Bu fazda TDS ve EIG yok.

## 4. İşletme noktaları ve fiziksel olaylar

**Kimlikler:**
- `op_point_id`: bir yük/üretim çekimidir.
- `root_id`: bir işletme noktası ile bir topolojinin birleşimidir.
- Türetilmiş her örnek (gürültü, saldırı, DoS) bir köke bağlıdır. **Bölme, `op_point_id` düzeyinde yapılır** (§7).

**Yük ve üretim çekimi (K4):**
- Toplam yük ölçeği ve bara bazında bağımsız oynama uygulanır. Üretim, PV jeneratörleri arasında paylaştırılır.
- ID ve OOD aralıkları önceden ayrılır.
- Şu durumlardaki çekimler silinmez; `rejected` olarak, gerekçesiyle kaydedilir:
  - PFlow yakınsamadı,
  - jeneratör Q sınırı aşıldı (pv2pq=0 olduğu için ayrıca hesaplanır),
  - gerilim sınırı aşıldı,
  - hat yüklenme sınırı aşıldı.
  Sınır değerleri K4 kararıyla birlikte belirlenir.

**Normal sınıfı:** Taban topolojide (tüm hatlar devrede), ID aralığından çekilen işletme noktasıdır. Taban topoloji dışındaki her topoloji Physical ya da OOD tarafına ayrılır.

**Physical sınıfı:** Bir olay, aynı `op_point_id`'nin olay öncesi taban durumuna göre tanımlanır. Olay öncesi durum `pre_event_ref` alanında saklanır.
- **P1, doğru bildirilmiş topoloji değişimi.** Tek hat/trafo çıkışı vardır ve kestirimci yeni modeli kullanır. Statik anlık görüntüde P1, başka bir topolojideki Normal örnekten ayırt edilemez (İP-2 dokümanı §4). P1'in sınıflandırıcıya özellik olarak verdiği tek bilgi bildirilen topoloji durumudur (`topology_model_id`, `topology_change_flag`). Bu sınır etiket açıklamasında yazılır.
- **P2, bildirilmemiş topoloji değişimi.** Hat çıkmıştır ama kestirimci eski modeli kullanır; sonuç model uyumsuzluğudur. Statik veride asıl ayırt edilmesi zor fiziksel durum budur.
- **P3, jeneratör çıkışı veya büyük yük basamağı.** Büyüklüğü Normal'in oynama aralığının dışında seçilir (K4). Tek slack bara kaybı karşılar; bu varsayım kaydedilir.

Ada oluşturan (örneğin radyal 8–7 hattının çıkışı) veya yakınsamayan çıkışlar dışlanır ve listelenir. Görülmemiş topolojiler OOD alt kümesine yalnız P1/P2 olarak girer; Normal'in desteğiyle çakışmaz.

## 5. Ölçüm modeli ve kestirimci

**Ölçüm kümesi (K2):**
- Önerilen küme SCADA tipidir: bara gerilim genliği, P/Q enjeksiyonu, hat P/Q akışı.
- ANDES hat akışını **yalnız gönderen uçta (from-end)** ölçer (`andes/se/measurement.py`, `add_line_flow`).
- PMU açı/fazör kanalları ayrı bir yapılandırma olarak eklenebilir.

**Ölçüm yapılandırması kayıt altındadır:**
- `meas_config_id`; kanal listesi, sırası, birimi (p.u., rad), σ, fazlalık oranı m/n.
- Kanal–RTU eşlemesi: her kanal bir baraya ve RTU'ya atanır. Akış kanalı gönderen uç barasının RTU'suna aittir.

**Sıfır enjeksiyon (K2):** Bara 7'nin sıfır enjeksiyonu iki yoldan biriyle ele alınır: (a) çok küçük σ'lı sanal ölçüm, (b) eşitlik kısıtı. Seçim, bara 4, 7, 8 ve 9 çevresindeki stealthy saldırıların yapılabilirliğini belirler. Hangisi seçilirse manifest'e yazılır.

**Gürültü (K3):**
- Sıfır ortalamalı Gauss, kanal tipine göre σ.
- Başvurudaki `u_k` terimi (form §2.1) bu fazda modellenmez; bu fark açıkça yazılır.
- Yüksek gürültü OOD'sinde kestirimcinin R'si iki ayrı koşulla sınanır: R gerçek σ ile eşleşen ve eşleşmeyen. Örneğin gerçek σ yükseltildiğinde R'nin eski σ ile kalması.

**Kestirimci:**
- Proje kendi WLS çekirdeğini yazar: açık H, residual, normalize residual, J, LNR ve gözlemlenebilirlik testi.
- ANDES `SE.run` ile bir alt kümede çapraz doğrulanır.
- **Başlangıç noktası:** `SE.run` varsayılan olarak PFlow çözümünden, yani gerçek durumdan başlar (`andes/routines/se.py`, `flat_start=0`). Bu, `niter` ve `converged` alanlarına kâhin (oracle) bilgisi taşır. Bu nedenle her iki kestirimci de **düz başlangıçla** (θ = 0, V = 1) çalışır. Başlangıç türü manifest'e yazılır.
- **Açı referansı:** ANDES σ = 1e-6'lık bir referans sözde ölçüm ekler. Bu ölçüm DoS ile hiçbir zaman düşürülmez ve sayımlarda ayrı tutulur. Bunun dışında sözde ölçüm (pseudo-measurement) kullanılmaz.
- **Durum boyutu:** n = 2N − 1 = 27.
- **Örnek başına serbestlik derecesi:** dof_i = m_avail,i − n.
- **Gözlemlenebilirlik:** Mevcut kanallarla, düz başlangıç noktasındaki H üzerinde sayısal rank testi yapılır. Tolerans, tekil değer eşiği olarak duman testinden sonra sabitlenir.
- **Gözlemlenemeyen örnek veya dof ≤ 0:** Kestirim üretilmez. `observable = 0` yazılır; `x_hat`, `J`, `chi2_flag` ve `lnr_flag` NaN olur ("alarm yok" anlamına gelen 0 yazılmaz).
- **LNR:** Ω_ii ≈ 0 olan kritik ölçümler LNR testinden dışlanır ve işaretlenir.
- **BDD eşikleri:** α ve LNR eşiği K5 kararıyla belirlenir.

## 6. Tehdit modeli

Başvurunun Katman 0 tanımı `z_FDI = h(x) + u + v + a`, `z_DoS = O ⊙ (h(x) + v)` biçimindedir. Bu fazda `u` yoktur. `O ⊙` çarpımı veri kümesinde sıfırla değil, NaN ve maskeyle temsil edilir.

**Saldırganın erişim kümesi:** Saldırganın değiştirebileceği kanal kümesi `A` (bara/RTU listesi) her senaryoda önceden tanımlanır. Bir FDIA örneği yalnız supp(a) ⊆ A ise üretilir; değilse reddedilir ve gerekçesi kaydedilir. Tek bir C2 saldırısı, örneğin c bara 9, 10 ve 14'te tanımlıyken, 83 kanalın 29'una dokunabilir (denetçi kontrolü).

**Hedef baranın tanımı:** supp(c) içindeki baralardır. Saldırının dokunduğu komşu kanallar ayrıca `attack_mask` alanında tutulur.

| Kod | Aile | Tanım | Stealth etiketi |
| --- | --- | --- | --- |
| C1 | Stealthy olmayan FDIA | k ∈ A kanala seyrek ofset; genlik aralığı kanalın σ'sına göre (K6) | Hayır |
| C2 | AC-stealthy FDIA | `x̂` = aynı saldırısız gürültülü anlık görüntünün saldırganın modeliyle elde edilen WLS kestirimi (düz başlangıç). `a = h(x̂ + c) − h(x̂)`. c referans açısını içermez | Tasarım gereği evet. Gürültüde J_a ≤ J sağlanır; x̂_a, x̂ + c'ye ancak ikinci mertebe sapmayla oturur |
| C2o | Kâhin AC-stealthy (isteğe bağlı) | `a = h(x_true + c) − h(x_true)`; dağılım olarak tam, örnek bazında değil | Ayrı alt sınıf; kâhin saldırgan varsayımı açıkça yazılır |
| C3 | DC-stealthy FDIA | c yalnız açılardan oluşur; `a = H_DC c` yalnız P kanallarına uygulanır. H_DC'nin kuruluşu (r ihmal mi, tap'lar nasıl) K6'da belirlenir | "Yaklaşık". Gerçekleşen BDD sonucu ayrıca kaydedilir |
| C4 | Kusurlu bilgili stealthy | C2, saldırganın modelinde parametre ve/veya topoloji hatasıyla (hata modeli K6'da) | "Yaklaşık"; OOD adayı |
| D1 | DoS rastgele | Kanal bazında Bernoulli kayıp | — |
| D2 | DoS RTU | Bir RTU'ya ait tüm kanallar kaybolur (§5 eşlemesi) | — |
| D3 | DoS hedefli | Jeneratör baraları veya kritik ölçümler; gözlemlenebilirliği bozmaya yöneliktir | — |
| X1 | DoS + FDIA | Yalnız stres testi | — |
| X2 | Physical + Cyber | Yalnız stres testi (İP-2 dokümanı §9) | — |

**Kayıt kuralları:**
- Stealth için iki ayrı alan tutulur. Tasarım bayrağı `design_stealthy`; gerçekleşen BDD sonucu `chi2_flag` ve `lnr_flag`.
- Eşleşik ölçüm için aynı gürültü gerçeklemesinin saldırısız ve saldırılı hâli birlikte saklanır (`pair_id`).

**DoS sonucu oluşan NaN:** Tasarımın bir parçasıdır. İP-1 başarı ölçütündeki "%0 eksik veri" (form, İP-1 tablosu) üretim hattında kayıp olmaması anlamına gelir; bu NaN değerleri o kapsama girmez.

**Zaman boyutu:** Rampa FDIA zaman ister. Bu faz bağımsız anlık görüntülerden oluşur. Yarı-durağan zaman dizisi K8 kararına bağlıdır.

## 7. Şema, erişim sınıfı ve bölme

**Alanlar ve erişim sınıfları:**

| Alan | Erişim |
| --- | --- |
| `z_obs`, `mask_avail`, `topology_model_id`, `topology_change_flag`, `meas_config_id`, `x_hat`, `r`, `r_norm`, `J`, `dof`, `chi2_flag`, `lnr_flag`, `converged`, `niter`, `observable` | Özellik olabilir |
| `x_true`, `z_clean`, `a`, `c`, `attacker_base_state`, `attack_mask`, `topology_true_id`, `pre_event_ref`, `design_stealthy`, `pair_id` | **Yalnız kâhin bilgisi**: etiket ve değerlendirme için; asla özellik olarak kullanılmaz |
| `sample_id`, `root_id`, `op_point_id`, `class`, `subclass`, `noise_level`, `seed_path` | Kimlik ve etiket |

**Sınıflar:** `class ∈ {Normal, Physical, Cyber}`. Alt sınıflar: P1–P3, C1–C4, C2o, D1–D3, X1–X2. DoS'nin Cyber sınıfı içinde mi, ayrı bir sınıfta mı tutulacağı K7 kararına bağlıdır; `subclass` alanı iki seçeneği de korur.

**Dosya ve manifest:**
- Veri Parquet (önerilen) veya HDF5 biçiminde tutulur (K9).
- `manifest.json` şunları içerir: vaka SHA-256; ANDES, Python ve numpy sürümleri; BLAS iş parçacığı sayısı; kod hash'i; ölçüm yapılandırması; σ; α; başlangıç türü; tohum hiyerarşisi; reddedilen kökler ve gerekçeleri; satır sayıları; dosya hash'leri.

**Tohum:** `numpy.random.SeedSequence` hiyerarşisi kullanılır: ana tohum → işletme noktası → gürültü → saldırı → DoS.

**Bölme:**
- `op_point_id` düzeyinde yapılır; bir işletme noktasının tüm topolojileri ve türevleri aynı bölmeye düşer.
- Bölmeler: `train / val / calibration / test_locked`.
- **OOD alt kümeleri ayrı bir kök havuzundan üretilir.** Böylece hiçbir eğitim kökünün yüksek σ'lı veya C3/C4 kopyası oluşmaz.

| OOD ekseni | Seçim kuralı (önceden, tohumla sabitlenir) |
| --- | --- |
| Görülmemiş saldırı hedefi | Belirli supp(c) baraları yalnız OOD'de |
| Görülmemiş topoloji | Belirli hat çıkışları yalnız OOD'de (P1/P2) |
| Yüksek gürültü | Eğitimde olmayan σ çarpanı; R eşleşik ve eşleşmez iki koşul |
| Görülmemiş saldırı ailesi | C3 ve C4 yalnız OOD'de |
| Saldırı büyüklüğü | ‖c‖ veya C1 genliği, ID aralığının dışında |
| Görülmemiş fiziksel olay türü | Örneğin P3'ün bir türü yalnız OOD'de |
| Yük aralığı dışı | ID yük ölçeği aralığının dışında |

`test_locked` ve OOD testleri model, hiperparametre ve eşik seçiminde açılmaz; her erişim günlüğe yazılır.

## 8. Veri kalitesi kabul testleri (Q0)

Toleranslar ya burada yazılıdır ya da duman testinden sonra **pilottan önce** sabitlenip bu dosyaya işlenir.

- **T1 – Yakınsama ve ret kaydı.** Kabul edilen her kökte PFlow yakınsamıştır. Reddedilen kökler gerekçeleriyle listelenir.
- **T2 – Ölçüm fonksiyonu.**
  - (a) Projenin h fonksiyonu ile ANDES `StaticEvaluator.h` aynı x için ≤ 1e-10 p.u./rad uyumludur.
  - (b) Projenin h fonksiyonu PFlow'un enjeksiyon ve akışlarıyla PFlow toleransı düzeyinde uyumludur.
- **T3 – χ² kalibrasyonu.**
  - Normal örneklerde ve R'nin eşleşik olduğu koşulda, her pilot kökü için en az 200 gürültü gerçeklemesi alınır.
  - Alarm oranı nominal α'nın Clopper–Pearson %95 aralığı içinde olmalıdır.
  - J dağılımı χ²(dof_i) ile KS testinde p > 0,01 vermelidir.
- **T4 – FDIA davranışı.**
  - Gürültüsüz C2'de ‖x̂_a − x_true − c‖∞ ≤ 1e-8.
  - Gürültülü C2'de, eşleşik ΔJ ≤ ε_J ve ‖x̂_a − x̂ − c‖∞ ≤ ε_x olmalıdır (ε değerleri duman testinden sonra sabitlenir).
  - C1'de gözlenen ΔJ, doğrusallaştırılmış öngörü aᵀR⁻¹S a ile uyumlu olmalıdır.
  - C3 ve C4 için yalnız gerçekleşen sonuç raporlanır.
- **T5 – Çapraz doğrulama.** Projenin WLS'i ile ANDES `SE.run` (düz başlangıç, aynı R ve aynı tolerans) alt kümede ‖Δx̂‖∞ ≤ 1e-6 uyumludur.
- **T6 – DoS.**
  - NaN değerleri tam olarak `mask_avail = 0` olan kanallarda bulunur.
  - Referans sözde ölçümü hiçbir zaman düşmez.
  - `observable` alanı rank testiyle tutarlıdır.
  - Gözlemlenemeyen örneklerde kestirim alanları NaN'dir.
- **T7 – Sızıntı.** Bölmeler arasında `op_point_id` ve `root_id` kesişimi yoktur. OOD eksenleri ID bölmelerinde görünmez.
- **T8 – Etiket tutarlılığı.**
  - `class` ve `subclass` alanları `a`, `mask_avail` ve topoloji kimlikleriyle çelişmez. Örneğin Normal'de a = 0'dır ve kanal kaybı yoktur.
  - Her FDIA örneğinde supp(a) ⊆ A'dır.
- **T9 – Birim ve şema.** Açılar rad, diğer büyüklükler p.u. birimindedir. Kâhin alanları özellik tablosunda bulunmaz.
- **T10 – Yeniden üretim.** Aynı ortamda, tek iş parçacıklı BLAS ve aynı tohumla yeniden üretim bit düzeyinde aynı sonucu verir. Manifest hash'leri dosyalarla eşleşir.

## 9. Yürütme kapısı ve bütçe

**Koşu sayımı:** andes-agent-skill onay sınırı **20 koşudur**. Taban vaka, her senaryo ve her yeniden deneme ayrı sayılır. Bir PFlow ya da bir kestirim çağrısı bir koşu sayılır. Bu yüzden pilot da 20'yi aşacak ve **açık kullanıcı onayı** gerektirecektir.

| Adım | İçerik | Onay |
| --- | --- | --- |
| Duman testi | 1 işletme noktası; taban + P1 + P2 + P3 topolojileri; her alt sınıftan 1 örnek; T1–T10 | Koşu sayısı önceden bildirilir; 20'yi aşarsa kullanıcı onayı |
| Pilot | Kök sayısı ve örnek/kök sayısı duman testinden sonra önerilir; T3 için ≥200 gürültü gerçeklemesi/kök | Kullanıcı onayı |
| Tam üretim | Boyut ve sınıf oranları pilottan sonra (K10) | Ayrı kullanıcı onayı |

**İşletme bilgileri:**
- **Sorumlu:** K11.
- **Çıktı kökü:** `ip2_faz0_sse_fdia_dos/runs/<tarih>_<adım>/`. Mevcut, boş olmayan bir klasörün üzerine yazılmaz.
- **Donanım ve zaman bütçesi:** Duman testinde ölçülür. Pilot için duvar saati üst sınırı, onay isteğiyle birlikte bildirilir.
- **Durdurma kuralı:** T1–T10'dan biri başarısız olursa üretim durur. Başarısız koşu silinmez, raporlanır. Parametre değişikliği ayrı bir varyanttır ve yeni manifest gerektirir.

Uygulayan kişi veya ajan, §8 testlerinin tek denetçisi olamaz.

## 10. Kaynak kaydı

Bu dosyanın yanında `KAYNAK_KAYDI.md` tutulur. İçeriği:
- vaka dosyası, SHA-256 ve lisans,
- ANDES sürümü ve lisansı,
- yeniden kullanılan kod (varsa),
- Q1 literatürü,
- σ, yük aralıkları ve α için gösterilen kaynaklar.

## 11. Ekip kararları

K1–K5 çözülmeden ve K11 belli olmadan duman testi dışında üretim yapılmaz. Duman testinde aşağıdaki **geçici** değerler kullanılabilir; bunlar nihai veri kümesine geçmez.

| No | Karar | Duman testi için geçici değer |
| --- | --- | --- |
| K1 | Vaka dosyası | `ieee14/ieee14.json` |
| K2 | Ölçüm kümesi (SCADA / +PMU); bara 7 sıfır enjeksiyonunun ele alınışı | ANDES ile tam SCADA kümesi (V, enjeksiyon, from-end akış); bara 7 için σ = 1e-4 sanal ölçüm |
| K3 | σ ve SNR seviyeleri (kaynaklı) | ANDES varsayılanları: V 0,01; P 0,02; Q 0,03 p.u. |
| K4 | ID/OOD yük aralıkları; ret sınırları; P3 büyüklüğü | Toplam yük ölçeği 0,9–1,1; bara bazında ±%5; ret yalnız yakınsamaya göre |
| K5 | α ve LNR eşiği | α = 0,01; LNR = 3 |
| K6 | C1 genlik aralığı; H_DC kuruluşu; C4 hata modeli; erişim kümesi A | C1: 10–20σ; A: tüm kanallar; C3 ve C4 duman testinde yok |
| K7 | DoS ayrı sınıf mı? | Cyber içinde, ayrı alt sınıf |
| K8 | Yarı-durağan zaman dizisi bu fazda mı? | Hayır |
| K9 | Dosya biçimi ve proje içi ortam | Parquet; mevcut `book chapter/.venv-andes` |
| K10 | Hedef boyut, sınıf dengesi, Q3 alt sınırı | Pilottan sonra |
| K11 | Sorumlu kişi | — |
