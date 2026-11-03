# Veri üretimi: içerik, yaklaşım ve rehberle ilişki

**Ekip için açıklamalı not. 2 Kasım 2026, sürüm 2**

> **Özet.** Bu not, "Siber Saldırı Altında SSE Tabanlı Pre-disturbance DSA" rehberinin (v3.1) işlem zinciri için ürettiğimiz veri kümesini anlatır. Şu soruları yanıtlar: veri kümesinde ne var, nasıl üretildi, neden böyle üretildi ve rehberle hangi noktalarda aynı, hangi noktalarda farklı. İlk küme IEEE14 ANDES vakasıdır. Dinamik adımı (işletme noktaları, CCT ve etiketler) tamamlandı ve analiz kümesi kilitlendi. Ölçüm, SSE ve saldırı türevleri ayrı bir statik adımda üretilecek. IEEE39 genişletmesi hazırlık aşamasındadır.

**Belgenin statüsü.** Bu bir açıklama notudur; karar, ön kayıt ya da sonuç belgesi değildir.
- Bağlayıcı tanımlar `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` dosyasındadır: 1 Kasım 2026 20:39'da donduruldu, SHA-256 `1f5ce8d0…`. Bu notta "v1.3 §x" olarak anılır.
- IEEE39 eki `VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md`; "39 §x" olarak anılır.
- Rehber, `exploration/rehber_v3.1_metin.txt`'teki çıkarılmış metinden "R §x" olarak anılır.
- Güncel durum `docs/PROJECT_STATE.md`'dedir.

**Kanıt etiketleri.**

| Etiket | Anlamı |
|---|---|
| [R] | Rehber hükmü |
| [K] | Ekip ya da kullanıcı kararı |
| [Ö] | Önerilen yöntem ya da çalışma varsayımı |
| [S] | Bu projede ölçülmüş sonuç (dosyası saklı) |

**Örneklerin statüsü.** Bölüm 2.1–2.2'deki iki CCT araması gerçek kayıtlardır; ana koşunun **eğitim** bölmesinden alındılar. Bölüm 2.3–2.4'teki ölçüm ve saldırı örneği öğreticidir, çünkü o adım henüz üretilmedi. Test bölmesindeki kayıtlara bu notta hiç atıf yapılmaz.

---

## Okuyucuya: Bu notu nasıl kullanacağız?

- **Bölüm 1** veri kümesinin ne olduğunu sade bir dille anlatır.
- **Bölüm 2** bir kaydın üretimini baştan sona gerçek bir örnek üzerinden izler.
- **Bölüm 3** genel yaklaşımımızı ve iş akışını özetler.
- **Bölüm 4–11** üretimin adımlarını rehberin biçiminde anlatır: amaç, girdi, yapılacak iş, nasıl yorumlanacağı, açıklamalı örnek, teslim ve geçiş koşulu, rehberle ilişki.
- **Bölüm 12–13** IEEE14'ün bilinen sınırını ve IEEE39 genişletmesini açıklar.
- **Bölüm 14** rehberle karşılaştırmayı tablolar hâlinde verir. **Bölüm 15** ayrıldığımız yerlerin gerekçelerini toplar.
- **Bölüm 16–17** başlıca hataları ve bugünkü durumu verir.
- **Ekler** doldurulmuş deney kartlarını ve terim sözlüğünü içerir.

Durum ayrımı rehberdekiyle aynıdır:
- **Seçilen yaklaşım:** uygulanmış ya da dondurulmuş.
- **Önerilen başlangıç:** [Ö] ile işaretli çalışma varsayımı.
- **Karar verilecek:** açık kararlar (A6, A8, A9 vb.).

---

## 1. Veri kümesinin sade anlatımı

### 1.1 Veri kümesi neyi temsil ediyor?

Rehberin zinciri, bir işletme anında toplanan ölçümlerden yola çıkar. Önce SSE ile durum kestirilir, sonra saldırı aranır, gerekirse ölçümler onarılır ve son olarak öğrenilmiş bir DSA modeli "bu noktada seçilen arıza olursa sistem kararlı kalır mı?" sorusunu yanıtlar (R §5).

Bu zinciri geliştirmek ve sınamak için her kayıtta aynı anda üç şey bulunmalıdır:
1. **Gerçek fiziksel durum** (kâhin bilgisi). Etiket bundan hesaplanır, model bunu görmez.
2. **Çevrimiçi görülebilen bilgi.** Gürültülü ölçümler, SSE çıktıları, topoloji ve değerlendirilen arıza.
3. **İki bağımsız etiket.**
   - DSA etiketi y*: 1 güvenli, 0 güvensiz.
   - Saldırı etiketi c_A: 0 temiz, 1 saldırılı (R §18.2).

Veri kümemiz bu üçünü aynı kayıtta, köken bilgileriyle birlikte tutar (v1.3 §10).

### 1.2 Bir kayıt nasıl doğar?

Her kayıt aşağıdaki yolu izler.

```
yük seviyesi (grup) → üretim dağılımı (çapa) → fiziksel olay komşusu (nokta)
    → güç akışı + arızasız benzetim kontrolü
    → κ1 arızası için CCT araması → θ = 250 ms'de y* ve marj      [dinamik adım: TAMAM]
    → h(x*) + gürültü (4 örnek) → SSE → saldırı / DoS türevleri    [statik adım: ONAY BEKLİYOR]
```

- **Grup:** Bir yük seviyesi. Ortak çarpan α ile tanımlanır ve bölmenin birimidir.
- **Çapa:** Bir gruptaki 5 farklı üretim dağılımından biri.
- **Nokta:** Çapanın kendisi ya da çapadan türeyen 5 komşudan biri: 1 kayma, 3 yük basamağı, 1 N-1 hat açma.

### 1.3 Sürekli hâl ve pre-disturbance burada ne demek?

Her nokta bir **sürekli hâldir** (V1; R §4.2-2). Bir yük basamağı ya da hat açma "olmuşsa", sistemin yeni dengeye oturduğu kabul edilir. Kayıt, olayın kendisini değil, olaydan sonraki sürekli hâli temsil eder.

DSA sorusu bu sürekli hâlde, **henüz olmamış** bir arıza (κ) için sorulur. Pre-disturbance budur. Rehber de fiziksel değişimleri ayrı bir sınıf yapmaz; onlar temiz ve saldırılı örneklerin altındaki fiziksel durumdur (V6; R §2.5, §12).

### 1.4 Tek cümleyle yaklaşımımız

**Önce tanım, sonra veri.** Her kural, eşik ve bölme veri görülmeden yazıldı, bağımsız denetimden (gate) geçti ve donduruldu. Sonra küçük adımlarla üretildi: pilot → kod sınaması → duman → tam üretim. Her adımın geçme ölçütü önceden yazılıydı. Etiket her zaman gerçek fiziksel noktadan hesaplanır ve test bölmesine hiçbir karar aşamasında bakılmaz.

---

## 2. Uçtan uca açıklamalı örnek

### 2.1 Güvenli tarafta, sınıra çok yakın bir nokta [S]

Kayıt: ana koşu, grup 50, çapa `g50_d0`, eğitim bölmesi.

**İşletme noktası.**
- Yük çarpanı α = 1,174; en yüksek α bandı.
- PV üretimleri 0,47 / 0,18 / 0,52 / 0,70 pu.
- Güç akışı slack (G1) üretimini 0,798 pu buldu.
- Gerilimler 1,002–1,030 pu.
- Nokta, referans güç akışından sonraki ilk rastgele dağılım denemesinde kabul edildi.
- 5 s arızasız benzetimde açı ve hız sapması 0 çıktı.

**CCT araması.** κ1 arızası: Line_1 (1–2), bara 1'de üç fazlı kısa devre, t_f = 1,0 s. Temizleme süresi t_cl için sırayla şu denemeler yapıldı:

| Sıra | t_cl (ms) | Sonuç | Max açı (COI'ye göre) | Yorum |
|---|---|---|---|---|
| 1 | 20 | kararlı | 46° | Alt uç |
| 2 | 500 | kararsız | 10.780° | Üst uç; aralık [20, 500] |
| 3 | 260 | kararsız | 1.328° | |
| 4 | 140 | kararlı | 69° | |
| 5 | 200 | kararlı | 87° | |
| 6 | 230 | kararlı | 99° | |
| 7 | 245 | kararlı | 108° | |
| 8 | 252,5 | kararsız | 1.327° | |
| 9 | 248,75 | kararlı | 111° | Aralık [248,75; 252,5] ≤ 5 ms → dur |

Bulunan aralık θ = 250 ms'yi içeriyor. Bu yüzden **iyileştirme geçişi** tam 250 ms'de tek bir deneme yaptı. Sonuç kararlı oldu, dolayısıyla cct_lo = 250 ms (v1.3 §6.3).

**Etiketler.**

| Alan | Değer | Açıklama |
|---|---|---|
| y* | 1 (güvenli) | cct_lo = 250 ms ≥ θ |
| Marj | +1,25 ms (0,075 periyot) | [250; 252,5] aralığının orta noktası − θ |
| Sınıra yakın bayrağı | Var | \|M\| < 20 ms |
| İkincil etiket (θ_s = 200 ms) | 1 (güvenli) | Marj +51,25 ms |

> **Ne öğreniyoruz?** İkili arama 5 ms'lik bir aralık bulur. Eşik bu aralığın içine düşerse etiket belirsiz kalırdı. İyileştirme geçişi bunu tek bir doğrudan denemeyle çözer. Marjın işareti her zaman etiketle tutarlıdır.

### 2.2 Güvensiz tarafta ve çözücü hatalı bir nokta [S]

Kayıt: ana koşu, grup 58, çapa `g58_d4`, eğitim bölmesi. α = 1,193; slack P = 0,784 pu.

Arama 20 ms'de kararlı başladı. 500 ms denemesinde ise ANDES çözücüsü hata verdi.
- Hata anında açı yalnız 162°'ye ulaşmıştı, 180° ölçütünü geçmemişti.
- Bu yüzden deneme **ne kararlı ne kararsız sayıldı**.

Yeniden deneme sırası uygulandı (v1.3 §6.2):

| Deneme | Ayar | Sonuç |
|---|---|---|
| 1 | h = 1/120 s | Çözücü hatası (çıkış 1), max açı 162° |
| 2 | h = 1/480 s | Çözücü hatası, max açı 162° |
| 3 | h = 1/120 s, hat açma 1 ms gecikmeli | Kararsız, 1.327°; geçerli üst sınır |

Gecikme kayda yazıldı: `trip_delay_ms` = 1. Arama sonra normal sürdü ve [248,75; 252,5] ms aralığında durdu. İyileştirme geçişinde 250 ms denemesi **kararsız** çıktı, dolayısıyla cct_hi = 250 ms.

**Etiketler.**

| Alan | Değer | Açıklama |
|---|---|---|
| y* | 0 (güvensiz) | cct_hi = 250 ms ≤ θ; 1 µs nicemleme ile |
| Marj | −0,625 ms | |
| İkincil etiket (θ_s = 200 ms) | 1 (güvenli) | |

Aynı nokta iki eşikte farklı etiket alır. İkincil etiketin varlık nedeni budur: sonucun θ seçimine duyarlılığını göstermek.

> **Ne öğreniyoruz?**
> - Rehber "sayısal çözücü başarısızlığı da kararsız üst sınır olarak kullanılmaz" der (R §7.4).
> - Biz buna yeniden deneme sırasını ve her denemenin kaydını ekledik. Sessiz yeniden deneme yoktur.
> - T10 testi her sınırın gerçekten tamamlanmış bir benzetimden geldiğini iki yönlü sınar.

### 2.3 Ölçüm ve SSE (öğretici; statik adım henüz üretilmedi)

`g50_d0` noktasında gerçek durumdan gürültüsüz ölçüm vektörü h(x*) hesaplandı; bu vektör zaten saklı. Statik adımda şunlar yapılacak:
- Bu vektöre 4 ayrı gürültü örneği eklenecek: z = h(x*) + v. Taslak σ değerleri V için 0,01 pu, P için 0,02 pu, Q için 0,03 pu.
- Her örnek için 82 kanallık WLS ile durum kestirilecek.
- Gürültü düşük olduğu için P̂_1'in (bara 1 aktif enjeksiyon kestirimi) gerçek değer 0,798 pu'ya çok yakın çıkması beklenir.

Öğrenilmiş DSA bu kestirimden y* = 1 sonucunu öğrenmelidir. Ancak bu nokta sınıra çok yakın olduğu için (marj +1,25 ms) sınırdaki küçük bir kestirim hatası bile sınıfı değiştirebilir.

### 2.4 Saldırı (öğretici)

C2 ailesinden sinsi bir saldırı düşünelim:
- Saldırgan, bara 1 çevresindeki kanalları a = h(x̂ + c) − h(x̂) biçiminde ve tutarlı olarak değiştirsin.
- Amaç, P̂_1'i 0,85 pu'ya çekmek olsun.

Fiziksel nokta değişmez; y* = 1 kalır. Ancak DSA bozulmuş kestirimde "güvensiz" diyebilir. Bu bir **yanlış güvensiz** karardır. Ters yön de mümkündür: güvensiz bir nokta saldırıyla güvenli gösterilebilir. Bu, **yanlış güvenli** karardır ve daha tehlikelidir.

Kayıtta saldırının şu bilgileri saklanır:
- etiketi c_A = 1 ve gerçek maskesi `mask_true`;
- ailesi ve erişim modeli;
- artık testinden geçip geçmediği (`stealth_pass`).

Etiket y* ise değişmez; saldırılı kestirimden yeniden benzetim yapılmaz (R §11; v1.3 §6.3). Hangi yönün ne sıklıkla oluştuğu ölçülecektir; burada varsayılmaz.

### 2.5 Fiziksel değişimde ne olur?

`g50_d0`'ın komşularından biri bir yük basamağıdır: örneğin bir yük barasında +10 MW. Bu komşu yeni bir sürekli hâldir.
- Saldırı etiketi 0'dır; temizdir.
- Ölçümleri çapadan farklıdır.
- Kendi CCT'si ve etiketi vardır.

Sınıflandırıcı fiziksel değişimi saldırıyla karıştırmamalıdır. Bu yüzden komşular hem temiz hem saldırılı türevleriyle veri kümesinde bulunur. Saldırılar her olay türünün üstüne bindirilir; böylece olay türü saldırı için kısa yol olamaz (v1.3 §9).

---

## 3. Yaklaşımımız ve iş akışı

### 3.1 İlkeler

1. **Tanım önce gelir.** Veri Üretimi Tanımları v1 → v1.1 → v1.2 → v1.3 sürümleri bağımsız gate denetiminden geçti. v1.3 dondurulduktan sonra değiştirilmedi. Rehberin "ilk somut görevi" de budur (R §20).
2. **Kanıt türü her iddiada yazılır.** [R], [K], [Ö], [S] ayrımı bu yüzden tutulur. Ölçülmüş sonuç ile varsayım karıştırılmaz.
3. **Etiket fizikten gelir.** CCT ve marj model girdisi olamaz. Etiket gerçek x*'tan hesaplanır, saldırılı kestirimden hesaplanmaz.
4. **Sızıntıya karşı yapısal önlem alınır.**
   - Bölme grup düzeyinde ve türevlerden önce yapılır.
   - Bölme dosyaları veri görülmeden SHA ile kayda geçer.
   - θ yalnız pilotun eğitim verisinde seçilir.
   - Analiz kümesi test değerlendirmesinden önce kilitlenir.
5. **Her şey yeniden üretilebilir.** Kayıtlarda tohumlar, kod/vaka/şema SHA'ları, ortam dökümü ve koşu günlüğü bulunur. Ham günlükler bağımsız betiklerle yeniden hesaplanır (`audit_raw.py`).
6. **Başarısızlık sessizce düzeltilmez.** Çözücü hatası, kesinti ve sürdürme kayda yazılır. Ölçütü geçmeyen bir sonuç "başarılı" diye raporlanmaz.

### 3.2 Gerçekleşen iş akışı (IEEE14)

| Aşama | İçerik | Sonuç |
|---|---|---|
| Fizibilite ve keşif | Q politikası, dağılım aralıkları, κ taraması (12 aday), SSE ve sınıflandırıcı duman testleri | κ1 seçildi; C2 için C3 gerekliliği görüldü [S] |
| Tanımlar v1 → v1.3 | Ölçüm, SSE, saldırılar, κ, θ, bölme, testler, koşu kartları | Gate PASS; v1.3 donduruldu (1 Kasım 20:39) |
| Pilot (v1.1) | 6 eğitim grubu, 30 çapa, 150 nokta | θ = 250 ms seçildi (azınlık payı 0,5'e en yakın); güvensiz %26,7 [S] |
| Kod sınaması v1.2 | ≈ 200 TDS; S1–S7 ve T testleri | Geçti |
| Duman koşuları | 1 grup; ≈ 280–300 TDS | Geçti |
| Ana koşu (`full_v1`) | 60 grup, 300 çapa, 1.800 nokta | 16.117 TDS; bütün ölçütler geçti [S] |
| Ek koşu (`full_v1_ext_1342feda`) | Ayrı tohumla 60 ek grup | 16.361 TDS; ölçütler geçti; bir bellek kesintisi kurala uygun sürdürüldü [S] |
| Ortak rapor gate | Ana, ek ve birleşik; A1 eki | 1. tur BLOCK (A1 eksik), 2. tur PASS |
| Analiz kümesi kilidi | Birleşik 120 grup (dal a) | 2 Kasım 09:32, `on_kayit/analiz_kumesi_kilidi_ieee14.json` |

---

## 4. Adım A: Kapsamı ve varsayımları sabitleme

*Rehberdeki karşılığı: Adım 1 (R §6) ve ilk sürümün varsayımları (R §4.2).*

**Amaç.** Ekibin aynı fiziksel soruyu aynı varsayımlarla çözmesi.

**Girdi.** Rehber v3.1, ANDES IEEE14 vakası ve ön fizibilite ölçümleri.

**Yapılacak iş.** Kapsamı ve varsayımları tek bir belgeye yazmak (v1.3 §1–§2).

**Varsayımlar (v1.3 §2):**

| # | Varsayım | Dayanak |
|---|---|---|
| V1 | Her örnek bir sürekli hâldir. Geçmiş fiziksel değişim temizlenmiş, yeni sürekli hâle oturulmuştur. | R §1.3, §4.2-7 |
| V2 | Topoloji ve kesici durumu güvenilirdir. Saldırılar bütünlüğü, DoS erişilebilirliği hedefler. | R §4.2; DoS [K] |
| V3 | Güvenlik konusu geçici rotor açısı kararlılığıdır; κ temizlenebilir bir kısa devredir. | R §4.2-5, §7.3 |
| V4 | Tek slack bara vardır; AGC oturmuş ve frekans nominal kabul edilir. | R §8.2; [K] |
| V5 | Snapshot çifti (t−1, t) yalnız yan deney içindir. | [K] |
| V6 | Fiziksel olay ayrı bir sınıflandırıcı sınıfı değildir. | R §2.5, §12 |

**Kapsam dışı:**
- DSE ve zaman serisi;
- küçük işaret kararlılığı;
- jeneratör çıkışı olayı;
- şönt açma;
- PowerFactory;
- birden fazla benchmark (IEEE39 ayrı bir genişletmedir).

**Nasıl yorumlayacağız?** Rehber ilk deney için şunu önerir: "tek benchmark, tek sürekli hâl üretim yöntemi, tek arıza yeri, belirli temizleme/açma düzeni" (R §6). Biz bu önerinin içinde kaldık. Tek ekimiz DoS'tur. Rehber ilk saldırıları ölçüm bütünlüğüyle sınırlar (R §4.2-4). DoS, projenin ve kitap bölümünün kapsamı gereği eklendi ve ayrı aile koduyla tutuldu.

**Teslim ve geçiş koşulu.** Dondurulmuş v1.3 (SHA `1f5ce8d0…`) ve gate PASS kaydı.

---

## 5. Adım B: Model ve simülasyon öncesi kontroller

*Rehberdeki karşılığı: R §7.1–§7.2.*

**Amaç.** Kabul edilen her noktanın vaka modeliyle ve dengeli başladığını göstermek.

**Girdi.** ANDES 2.0.0, Python 3.12.10, numpy 2.3.5 ve IEEE14 vakası (SHA `ed5a7551…`).

**Yapılacak iş.** Her aday nokta için sırayla (v1.3 §4):
1. Güç akışı yakınsamalıdır.
2. Sınırlar sağlanmalıdır:
   - gerilim [0,94; 1,06] pu;
   - P_slack ∈ [0,5; 1,05] pu;
   - PV Q sınırları aşılırsa birim PQ'ya geçer (`pv2pq`).
3. Dinamik başlatma yapılır.
   - ANDES, türbin sınırını sessizce yükseltirse (`allow_adjust`) nokta reddedilir.
   - Bu durum, TGOV1 VMAX/VMIN değerlerinin vaka değerleriyle karşılaştırılmasıyla bulunur; uyarı metnine güvenilmez.
4. 5 s arızasız benzetim yapılır: max|δ(t) − δ(0)| < 0,1° ve max|ω − 1| < 1e-4 olmalıdır.

**Nasıl yorumlayacağız?** Rehberin uyardığı gibi, güç akışının yakınsaması dinamik modelin dengeli başladığını göstermez (R §7.2). Ayrıca keşifte ANDES'in bazı noktalarda türbin VMAX'ını sessizce yükselttiğini gördük [S]. Bu noktalar vaka modeliyle değil, değiştirilmiş bir modelle benzetilmiş olurdu. Bu yüzden slack VMAX bir ret ölçütü oldu.

> **Açıklamalı örnek: Q sınırı kaynağı.** Vaka dosyasındaki PV Q sınırları (örneğin bara 2 için Qmax 0,15) MATPOWER `case14` ile uyuşmuyor. Biz UW PSTCA / MATPOWER değerlerini kullandık (bara 2 için Qmax 0,50) ve kaynağı her kayıtta `q_limit_source` alanına yazdık (v1.3 §4).

**Teslim ve geçiş koşulu.**
- Ana ve ek koşuda arızasız benzetim geçme oranı 1,0 oldu; sınırlayıcı değişikliği 0 [S].
- T1 ve T11 geçti.
- **Yapılamayan:** Hat yüklenmesi denetlenemiyor, çünkü vakada `rate_a = 0`. Dal akışları kaydediliyor (R §8.2'den sapma; açıkça belgeli).

---

## 6. Adım C: İşletme noktaları ve fiziksel olaylar

*Rehberdeki karşılığı: Adım 3 (R §8.1–§8.2).*

**Amaç.** DSA'nın öğrenmesi için hem yük hem üretim dağılımı bakımından çeşitli ve iki sınıfı da içeren noktalar üretmek.

**Girdi.** Adım B kontrolleri ve önceden kayıtlı bölme dosyası.

**Yapılacak iş.**

| Konu | Uygulama | Dayanak |
|---|---|---|
| Yük | Ortak α ∈ [0,9; 1,2], P ve Q birlikte; bara başına ±%5. Üç α bandı | R §8.1; [K] |
| Dağılım | Her yük seviyesinde 5 dağılım. PV p ~ U[0,1; 0,8] (bara 2, 3) ve U[0,3; 0,8] (bara 6, 8) pu; farkı slack karşılar | R §8.2; [K] |
| Grup ve çapa | Ana koşu: 60 grup × 5 = 300 çapa. Ek koşu: +60 grup (300 çapa). Grup başına 8 aday; arızasız benzetimi geçen ilk 5'i çapa olur | v1.3 §4, §13.3 |
| Kayma komşusu | α ×U[0,98; 1,02], bara ×U[0,99; 1,01], PV + N(0; 0,01) | v1.3 §5 |
| Yük basamağı komşuları | 11 yük barası × {2, 5, 10, 20} MW × ±. Azalış ≤ %80, artış ≤ %100 bara yükü. Çapa başına 3 tane, farklı büyüklüklerde | v1.3 §5 |
| N-1 komşusu | Ada oluşturmayan 19 daldan biri. Yeni topoloji olduğu için G = 0 (kapsam dışı) | v1.3 §5, §6.3 |

**Nasıl yorumlayacağız?**
- Rehber, her yük için yalnız tek bir ekonomik OPF çözümü almanın çeşitlilik sağlamadığını söyler (R §8.2). Aynı yükte farklı dağılımlar, kararlılık sınırının iki yanına düşebilmelidir.
- Fizibilitede CCT'nin işletme noktasıyla güçlü biçimde değiştiğini ölçtük:
  - α = 1,0'da CCT 219–600 ms;
  - α = 1,2'de 31–211 ms.

  Güvensiz sınıfın oluşması için α'yı 1,2'ye kadar genişletmek gerekti [S].
- Yük basamakları "zor negatif" örneklerdir: topoloji aynıdır ve ölçümler değişir, ama saldırı yoktur.

> **Açıklamalı örnek: Olay kataloğunun uygulanabilirliği (A1 eki, [S]).**
> - Her grubun ilk çapasında (120 çapa) 88 yük basamağının hepsi güç akışıyla denendi:
>   - ortalama 56'sı geçerli (en az 31, ortanca 59);
>   - geçersizlerin çoğu büyüklük kuralı yüzünden elendi, kalanı slack sınırına takıldı.
> - 19 N-1'in ortalama 18,97'si geçerli.
> - Her çapada en az üç farklı büyüklükte yük basamağı ve en az bir N-1 kullanılabildi.
> - Dağılımların güç akışı kabul oranı %79–84.

**Teslim ve geçiş koşulu.** Her koşuda 300/300 çapanın 5 komşusu tam (1.800 nokta). A1 sayımı raporlandı. Kayıtlar köken bağıyla saklandı (`parent_id`).

---

## 7. Adım D: Arıza, CCT araması ve etiketler

*Rehberdeki karşılığı: R §7.3–§7.6 ve Adım 5'in etiket kısmı (R §10).*

**Amaç.** Her nokta için referans CCT, marj ve sınıf etiketi üretmek.

**Girdi.** Adım C noktaları ve κ tanımı.

### 7.1 Arıza (κ)

- Tek arıza κ1: Line_1 (1–2), bara 1'de üç fazlı kısa devre.
- t_f = 1,0 s; xf = 0,01 pu, rf = 0.
- Temizleme anında arıza kalkar ve dal açılır.
- Taban CCT 219–224 ms (v1.3 §6.1).

**Neden tek κ?**
- Pilotta (150 nokta) sistem etiketi 150 noktanın hepsinde κ1 etiketine eşitti. Öteki dört aday κ hiçbir noktada sonucu belirlemedi [S].
- 12 adaylı κ taramasında yalnız bara 1'e bitişik arızalarda 250 ms'de yeterli güvensiz örnek oluştu [S].
- Rehber de "tek topoloji ve tek olay senaryosunda τ, κ sabit konfigürasyon olabilir" der (R §10).

**Neden xf = 0,01?** xf = 1e-4 temizleme anında çözücü hatası verdi. Karar olarak kaydedildi.

### 7.2 CCT araması

- **Yöntem.** İkili arama [20; 500] ms, tolerans 5 ms, h = 1/120 s. h = 1/480 s ile 8 aramada aynı aralıklar elde edildi [S].
- **Neden ikili arama?** Rehber önce simülasyon programının hazır CCT işlevini önerir (R §7.4). ANDES 2.0'da böyle bir işlev yok. Bu yüzden rehberin tarif ettiği alternatif yol (ikili arama) uygulandı.
- **Kararlılık ölçütü.** Benzetim t_f + t_cl + 5 s'ye kadar sürer. COI'ye göre (eylemsizlikle ağırlıklı) herhangi bir makinenin açısı 180°'yi geçerse deneme kararsızdır.
- **Çözücü hatası.** Hata, yeniden denemelerden sonra da sürerse hiçbir yönde sınır üretmez. Açı 180°'yi hatadan önce geçmişse deneme kararsız sayılır ve `unstable_then_fail` bayrağı alır.
- **Durum kodları.**

| Kod | Anlamı |
|---|---|
| `ok` | Başarılı denemelerden ≤ 5 ms'lik aralık elde edildi |
| `above_range` | 500 ms'de kararlı |
| `below_range` | 20 ms'de kararsız |
| `fail_partial` | Aralık kapanmadı, ama en az bir sınır var |
| `fail_none` | Hiç sınır yok |

### 7.3 Etiketler

- **Eşik θ = 250 ms (15 periyot).** Bütün κ için ortaktır.
  - Aday aralık 200–250 ms; yedek koruma mertebesinde temizleme ve pay.
  - Seçim kuralı pilottan önce kaydedildi: pilotun eğitim verisinde azınlık payını 0,5'e en yakın yapan değer.
  - Literatürle tutarlı bir çalışma varsayımıdır, standarttan türetilmemiştir: ENTSO-E 2017, Türkiye Şebeke Yönetmeliği, SEL kesici arızası uygulaması.
- **Etiket kuralı.** Süreler 1 µs'ye nicemlenerek karşılaştırılır.
  - cct_lo ≥ θ ise y* = 1 (güvenli).
  - cct_hi ≤ θ ise y* = 0 (güvensiz).
  - Aralık θ'yı içeriyorsa tam θ'da tek bir doğrudan deneme yapılır (iyileştirme geçişi).
- **Marj.** M = CCT − θ. Tek yönlü sonuçlarda sansürlü olarak yazılır. |M| < 20 ms ise sınıra yakın bayrağı konur.
- **İkincil etiket θ_s = 200 ms.** Aynı kurallarla hesaplanır. Birincil sonuçlar yalnız θ = 250 ms'den raporlanır. 200 ms aynı ardışık düzenle ayrı, önceden kayıtlı bir ikincil analizdir. İki eşik arasında sonuca bakarak seçim yapılmaz.
- **Kayıt birimi.** Periyot (60 Hz). Ham günlükler saniye cinsindendir.

**Nasıl yorumlayacağız?** Rehber etiketi marjın işaretiyle tanımlar ve "esas alınan temizleme süresini" bize bırakır (R §7.6, §10). Biz bu süreyi tek ve sabit bir θ olarak seçtik. Marjı da aralık bilgisini koruyarak yazdık. Böylece "CCT 5 ms hassasiyetle bilinir" gerçeği etikete taşınır: θ'yı kesen aralıklar iyileştirilir, kalanlar belirsiz olarak tutulur.

**Teslim ve geçiş koşulu [S].**
- Ana ve ek koşuda belirsiz etiket 0.
- Eğitim bölmesinde azınlık (güvensiz) payı: ana 0,31, ek 0,35, birleşik 0,33. Ölçüt ≥ 0,15.
- Çözücü yüzünden belirlenemeyen arama 0.
- T10, T12, T14 ve T15 geçti. T15'te 424 + 460 bağımsız denetim yapıldı; 0 tutarsızlık.
- N-1 noktalarından her koşuda 50'lik bir alt kümede de κ1 CCT'si hesaplandı (kapsam testi için).

---

## 8. Adım E: Ölçüm modeli ve kayıt şeması

*Rehberdeki karşılığı: R §8.3–§8.4, §3.2.*

**Amaç.** Her kanalı ve her alanı rolüyle tanımlamak; model girdisine kâhin bilgisinin sızmasını yapısal olarak engellemek.

### 8.1 Ölçüm modeli (v1.3 §7)

| Grup | Kanallar | σ (taslak) | Saldırılabilir |
|---|---|---|---|
| Bara gerilimi | V, 14 bara | 0,01 pu | Evet (V-güvenli erişim modelinde hayır) |
| Enjeksiyon | P, Q; bara 7 dışındaki 13 bara | 0,02 / 0,03 pu | Evet |
| Dal akışı | P, Q; gönderen uç, 20 dal | 0,02 / 0,03 pu | Evet |
| Sanal ölçüm | Bara 7 P = Q = 0 | 1e-4 | Hayır |
| Jeneratör telemetrisi | P, Q; 5 makine | 0,02 / 0,03 pu | Evet |

- WLS seti 82 kanaldır; durum boyutu 27, rank 27 [S].
- Jeneratör telemetrisi SSE dışında ayrı bir gruptur.
  - Telemetri eklenince, karma baralarda yük ile üretimi ayırt etme doğruluğu 0,19'dan 0,98–1,00'e çıktı [S].
- z = h(x*) + v. Nokta başına 4 bağımsız gürültü örneği alınır.
- Gürültüsüz h(x*) yalnız kâhin alanında saklanır (R §8.3, §13.5).
- h(x) ANDES hat denklemleriyle yazıldı. Güç akışı enjeksiyonlarıyla uyumu < 1e-5 (T1) [S].

### 8.2 Kayıt şeması (v1.3 §10)

Her alanın bir rolü vardır:

| Rol | Örnek alanlar | Model girdisi olabilir mi? |
|---|---|---|
| Özellik | `z`, `sigma`, `mask_avail`, `x_hat`, `r`, `r_N`, `J`, `topology_id`, `kappa_id` | Evet (izin listesi) |
| Etiket | `y_star`, marjlar, `G`, `c_A`, `mask_true` | Hayır |
| Meta | Kimlikler, köken SHA'ları, bölme, geçerlilik kodları | Hayır |
| Kâhin | `x_true`, `h_true`, `z_clean`, `a`, `alpha`, `dispatch`, olay bilgisi | Hayır |

- İzin listesi koddan bağımsız, elle yazılmış bir dosyada tutulur (`feature_schema.json`).
- T7 testi dışa aktarılan sütunları bu listeyle karşılaştırır. Negatif sınamada, girdiye `alpha` eklenmiş bir kopya testten **kalmalıdır**.

> **Açıklamalı örnek: Neden `alpha` kâhindir?** Gerçek yük çarpanı ve gerçek dağılım, saldırının bozamayacağı bilgilerdir. Bunlar DSA'ya verilirse model saldırı yolunu tümüyle atlar ve saldırıya karşı sahte bir dayanıklılık gösterir. Rehber de gerçek CCT ve marjın girdi olmasını yasaklar (R §10). Biz bu yasağı bütün fiziksel gerçek değerlere genişlettik.

**Teslim ve geçiş koşulu.** Şema dosyası SHA'sı koşu kartında; T7 pozitif ve negatif sınamaları geçti (kod sınaması v1.2).

---

## 9. Adım F: SSE

*Rehberdeki karşılığı: Adım 4 (R §9).*

**Amaç.** Ölçümlerden durumu rehberin istediği biçimde kestirmek ve kalite bilgisini kaydetmek.

**Yapılacak iş (v1.3 §8).**
- WLS Gauss-Newton; düz başlangıç (V = 1, θ = 0). Gerçek durumdan başlatılmaz.
- Doğrulama alt kümesinde 2 bozulmuş başlangıç daha denenir; kestirimler arasındaki fark raporlanır (T16).
- Yakınsama ölçütü: max|Δx| < 1e-6, en çok 20 iterasyon.
- Çıktılar: x̂, r, r_N, J, iterasyon sayısı, yakınsama kodu.
- Yakınsamayan kayıt ayrı kodlanır ve DSA akışına girmez (R §12.1).
- DoS'ta gözlemlenebilirlik mevcut kanallarla sınanır; gözlemlenemiyorsa kestirim üretilmez.

**Nasıl yorumlayacağız?**
- Rehber, küçük artığın doğruluk kanıtı olmadığını ve büyük artığın tek başına saldırı göstermediğini vurgular (R §9, §19).
- Bu yüzden r_N'ye dayalı bir eşik (en büyük r_N > 3) yalnız bir kalite işaretidir; sınıflandırıcının yerine geçmez.
- σ = 1e-4 sanal ölçümler J ve artık dağılımını etkileyebilir. Bu, yorumda açıkça belirtilecek.

**Teslim ve geçiş koşulu.** Keşifte düz başlangıçla ≈ 5.000 SSE koşuldu; yakınsamama 0 [S]. Statik adımda T2, T3 ve T16 geçmelidir.

---

## 10. Adım G: Siber türevler (FDIA ve DoS)

*Rehberdeki karşılığı: Adım 6 (R §11), maskeler (R §12.1).*

**Amaç.** Her temiz kaydın saldırılı eşleniklerini, erişim ve sinsilik bilgisiyle üretmek.

**Yapılacak iş (v1.3 §9).** z_atk = z_clean + a; erişim kümesi A dışında a = 0 (R §11).

| Kod | Aile | Tanım | Rehberle ilişki |
|---|---|---|---|
| C1 | Sabit ofset | 1–3 kanal, ±10–20σ | Rehberin ilk ailesi |
| C2 | Sinsi FDIA (ana) | a = h(x̂ + c) − h(x̂); saldırgan gerçek durumu bilmez | Uyarlama [K] |
| C2o | Sinsi FDIA (kâhin) | a = h(x* + c) − h(x*) | Rehber tanımıyla birebir |
| C3 | Akla yatkın sinsi FDIA | Hedef durum işletme zarfında: yükler ≥ 0, jeneratörler sınır içinde | Ek [K] |
| D1 | DoS | Rastgele kanal kaybı; NaN + `mask_avail` | Ek [K] |
| D2 | DoS | Tüm RTU kaybı | Ek [K] |
| D3 | FDIA + DoS | Birlikte | Ek [K] |

**Erişim modelleri:**
- tam erişim;
- 3–4 rastgele RTU (saldırı yapılamıyorsa `feasible = 0` kaydedilir);
- V genlikleri güvenli.

**Sinsi saldırıların kurgusu:**
- Hedef 1–3 bara seçilir.
- Sanal ölçüm Newton düzeltmesiyle korunur.
- Saldırı büyüklüğü ‖a/σ‖, fiziksel olayların ‖Δh/σ‖ dağılımından örneklenir. Böylece saldırı büyüklüğü olay büyüklüğüyle örtüşür ve sınıflandırıcı yalnız "büyüklüğe" bakarak ayırt edemez (R §12).
- Sinsilik varsayılmaz, sınanır: `stealth_pass`.

**Maskeler.** Erişim (`mask_access`), gerçek saldırı (`mask_true`) ve onarım maskesi ayrı tutulur (R §12.1).

> **Açıklamalı örnek: C3 neden gerekli? [S]**
> - Keşif deneyinde rastgele yönlü C2 saldırılarında artık tabanlı yöntemlerin AUC'si 0,50 çıktı; saldırı gerçekten sinsiydi.
> - Basit bir MLP ise ≈ 0,78 AUC aldı. Bu başarı, büyük ölçüde mantıksız hedef durumlardan (örneğin negatif yük) geliyordu.
> - Gerçekçi bir saldırgan böyle bir hedef seçmez. C3 bu kısa yolu kapatır.

**Karar verilecek.**
- **A6:** σ değerleri.
- **A8:** Saldırıda jeneratör telemetrisinin tutarlı biçimde değiştirilip değiştirilmeyeceği.
  - Bara 1 ve 8'de yük yoktur. Buradaki enjeksiyonu değiştiren ama telemetriyi değiştirmeyen bir saldırı kendi kendini ele verir.
- **A9:** DoS tanımının ayrıntıları.

Statik adım bu üç karar kapanmadan başlamaz.

**Teslim ve geçiş koşulu.** T4, T5, T6 ve T13b; tahmini ≈ 130.000 kayıt.

---

## 11. Adım H: Bölme, sızıntı önlemleri ve kabul testleri

*Rehberdeki karşılığı: R §3.3, §11, §19.*

### 11.1 Bölme (v1.3 §11, §13.3)

- **Grup** yük seviyesidir. Bir grubun bütün çapaları, komşuları, gürültü örnekleri ve türevleri aynı bölmededir. Aynı yükteki dağılımlar birbirinin "dağılım değişimi" komşusudur; ayrı bölmelere düşerlerse test kolaylaşır (R §8.4).
- **Oranlar:** eğitim / doğrulama / kalibrasyon / test = 60 / 15 / 10 / 15.
  - Ana koşu 36 / 9 / 6 / 9 grup.
  - Birleşik küme 72 / 18 / 12 / 18 grup.
  - Bölmeler α bandına göre katmanlıdır.
- **Önceden kayıt.** Bölme dosyaları üretimden önce SHA ile kaydedildi:
  - ana `d7838a87…`;
  - ek `a3b6fd0d…`; ana koşuda henüz hiçbir CCT yokken, 1 Kasım 19:39.
- **Pilot** yalnız eğitim gruplarından yapıldı. θ seçimi test, doğrulama ve kalibrasyon verisini hiç görmedi.
- **Ek koşu bağlayıcıdır.** Ek koşuyu kullanma kararı ana koşunun test sonuçlarına bakılarak verilemezdi. Ek koşu ölçütleri geçmeseydi analiz 60 grupla yapılacaktı. Bu kural önceden kayıtlıydı (v1.3 §13.3).
- **Kilit.** Analiz kümesi, birleşik 120 grup (dal a) olarak 2 Kasım 09:32'de kilitlendi. Kilit, herhangi bir DSA test değerlendirmesinden önce yapıldı.

### 11.2 Kabul testleri (v1.3 §12)

| Test | Ne sınar? | Dinamik adım sonucu [S] |
|---|---|---|
| T1 | h(x*) ile ANDES güç akışı uyumu < 1e-5 | Geçti (≈ 4e-7) |
| T2, T3, T16 | SSE doğruluğu, J ~ χ² uyumu, başlangıç duyarlılığı | Statik adımda |
| T4–T6 | Saldırı desteği, sinsilik raporu, DoS maske tutarlılığı | Statik adımda |
| T7 | İzin listesi ve kâhin sızıntısı (pozitif + negatif) | Kod sınamasında geçti |
| T8 | Hiçbir grup birden fazla bölmede değil; birleşik 120 grup ayrık | Geçti |
| T9 | DSA eğitimine yalnız G = 1 | Eğitim aşamasında |
| T10 | Her CCT sınırı gerçek bir benzetimden geliyor | Geçti |
| T11 | Arızasız benzetim ve sınırlayıcı | Geçti (oran 1,0) |
| T12 | Aralık ≤ 5 ms | Geçti |
| T13 | Aynı tohumla bit düzeyinde yeniden üretim | Geçti |
| T14 | Bölme bazında sınıf, belirsiz ve çözücü hata sayıları | Raporlandı |
| T15 | Tek geçiş varsayımının bağımsız denetimi (R §7.4) | Geçti; 0 tutarsızlık |

Ham T13/T15 dosyaları `audit_raw.py` ile bağımsız olarak yeniden hesaplandı; iki koşuda da PASS. Gate, etiketleri ham CCT aralıklarından yeniden türetti; 0 fark.

---

## 12. Bilinen sınır: tek kritik makine (B2)

**Ölçülmüş sonuç [S].** κ1 etiketi, bara 1 (slack) makinesinin yüklenmesiyle neredeyse belirlenir.
- Pilotta CCT ile slack P arasındaki Spearman ρ = −0,96.
- Slack P tek başına etiketi AUC 0,99 ile ayırır.
- Ana ve ek koşunun eğitim bölmesinde de AUC 0,994–0,995 çıktı.

**Fiziksel neden (yorum) [Ö].** Beş makinenin anma gücü ve xd′'sü aynıdır. Bara 1 makinesi hem en düşük ataletli (M = 8; ötekiler 10–13) hem en yüklüdür.

**Kabul [K].** Vaka parametreleri istenen etiket davranışını elde etmek için değiştirilmez. Bunun yerine üç rapor kuralı önceden kayıtlıdır (v1.3 §6.4):
1. **Zorunlu taban çizgisi.** Öğrenilmiş DSA, P̂_1 ≥ t eşik kuralıyla aynı kilitli test bölmesinde karşılaştırılır.
   - t yalnız eğitim bölmesinde seçilir.
   - Geçmek için temiz testte dengeli doğruluk daha yüksek, yanlış güvenli oranı ise daha yüksek değil olmalıdır.
2. **Saldırı etkisinin katmanlanması.** G1 kanallarına dokunan ve dokunmayan saldırılar ayrı raporlanır.
3. **İddia sınırı.** Sonuçlar "tek kritik makineli IEEE14" içindir; çok makineli genelleme iddia edilmez.

> **Nasıl yorumlayacağız?** Rehber "hem güvenli hem güvensiz örnek bulunmalıdır" der (R §6); bu sağlandı. Ama iki sınıfın bulunması, öğrenilecek ilişkinin zengin olduğunu göstermez. B2 sınırı, öğrenilmiş DSA'nın tek bir eşikten daha iyi olduğunu göstermeyi zorlaştırır. IEEE39 genişletmesinin ana nedeni budur.

---

## 13. IEEE39 genişletmesi (hazırlık aşamasında)

**Amaç.** Birden fazla kritik makinesi olan bir sistemde, öğrenilmiş DSA'nın basit fiziksel taban çizgilerini geçip geçmediğini sınamak.

| Konu | IEEE14 (v1.3) | IEEE39 (39 eki) |
|---|---|---|
| Vaka | IEEE14, 5 makine | ANDES ieee39 varyantı; 10 makine, 19 PQ yükü, 60 Hz |
| Yük ve dağılım | α ∈ [0,9; 1,2]; PV 0,1–0,8 pu | α ∈ [0,80; 1,05]; PV 0,55–1,00 × pmax; gerilim [0,90; 1,10] |
| Arıza | Tek κ1, xf = 0,01 | 4 κ: Line_4@2, Line_11@6, Line_17@10, Line_30@25; xf = 0,001 (kalan gerilim IEEE14 ile eşleşsin diye) |
| Birincil etiket | κ1 etiketi | Önceden kayıtlı κ çifti S* üzerinde birleşik etiket. Geçici S* = {Line_11@6, Line_30@25}; kritik makineler 31 ve 37. Kesin seçim pilotun eğitim verisinde |
| Taban çizgisi | P̂_1 eşiği | (a) Bileşik fiziksel taban çizgisi: her κ için kritik makine gücü eşiği. (b) En iyi tek değişken |
| Ölçüm | 82 kanallık WLS; n = 27 | 209 kanallık WLS (12 sıfır enjeksiyonlu bara); n = 77; z = 229 |
| Bölme | 60 + 60 grup | 60 grup; tohum 20261104; dosya önceden kayıtlı |
| Durum | Dinamik adım tamam, kilitli | Kod gate'ten geçti; kod sınamasında A10 yük basamağı başarısız; pilot onay bekliyor |

**Kod sınamasındaki sorun [S].**
- 100 MW yük basamağı benzetimi iki parçada koşuyor. 1/120 s'lik adımlar toplanınca ilk parça t = 1,0'a değil t = 0,9999999999999989'a ulaşıyor.
- ANDES kalan 1e-15 s'lik adımı atamıyor ("time step reduced to zero").
- Fiziksel bir kararsızlık değil, sayısal bir kusur. CCT aramaları bu yolu kullanmadığı için etkilenmiyor.
- Düzeltme yeni bir gate turu ve kod sınamasının yinelenmesini gerektiriyor.

**Rehber karşısındaki yeri.** Rehber tek benchmark öngörür (R §4.2-1). IEEE39 ayrı bir genişletmedir; iki küme birleştirilmez (39 §12). Bu statünün ekipçe yazılı olarak teyit edilmesi önerilir.

---

## 14. Rehberle karşılaştırma

**Durum sütunu:**
- **Aynı:** rehber hükmü olduğu gibi uygulandı.
- **Uyarlandı:** hüküm uygulandı; rehberin bırakmadığı ayrıntı ya da sayı bizce verildi.
- **Farklı:** rehberden bilinçli olarak ayrıldık.
- **Ek:** rehberde yok.
- **Sonraki aşama:** rehberde var, ama veri üretiminin değil sonraki modüllerin konusu.

### 14.1 Kapsam ve varsayımlar

| Konu | Rehber | Bizde | Durum | Not |
|---|---|---|---|---|
| Benchmark | Tek benchmark (R §4.2-1); sistem adı yok | IEEE14 (v1.3 §1) | Uyarlandı | Sistem seçimi bizim [K] |
| Sürekli hâl | Her örnek sürekli hâl; arıza sırasında akış çalıştırılmaz (R §4.2-2) | Aynı (V1) | Aynı | |
| Topoloji | Güvenilir kabul edilir (R §4.2-3) | Aynı; N-1 noktaları G = 0 | Aynı | |
| Saldırı türü | "İlk saldırılar ölçüm bütünlüğünü hedefler" (R §4.2-4) | Bütünlük (FDIA) **ve** erişilebilirlik (DoS) | Farklı / Ek | DoS'un rehberde dayanağı yok; proje ve kitap bölümü kapsamı gereği [K] |
| DSA türü | Geçici rotor açısı kararlılığı, sınırlı olay kümesi (R §4.2-5) | Aynı (V3) | Aynı | |
| Olay sonrası | Yeni sürekli hâle ulaşan nokta değerlendirilir (R §4.2-7) | Olaylar çapanın geçmişi; oturma 20 olayda doğrulandı (A10) | Uyarlandı | Örneklemle işlemselleştirildi [Ö] |
| Fiziksel değişim sınıfı | Ayrı sınıf değil (R §2.5, §12) | Aynı (V6) | Aynı | Snapshot çifti notundaki üç sınıflı yapı terk edildi |
| Snapshot | Geçmiş zorunlu değil (R §12) | Tek snapshot; çift yalnız yan deney (V5) | Aynı | |

### 14.2 İşletme noktaları

| Konu | Rehber | Bizde | Durum | Not |
|---|---|---|---|---|
| Yük değişimi | Ortak çarpan, sonra bölgesel değişim (R §8.1) | α ∈ [0,9; 1,2] + bara ±%5 | Uyarlandı | Aralık [K] |
| Dağılım çeşitliliği | Birden çok dağılım; tek OPF yetmez (R §8.2) | Yük seviyesi başına 5 dağılım | Uyarlandı | |
| Dengeleme | Tek slack ya da dağıtılmış; yöntem kaydedilir (R §8.2) | Tek slack (V4) | Uyarlandı | Slack VMAX ret ölçütü |
| Güç akışı kontrolleri | Denge, jeneratör sınırları, gerilim, hat yüklenmesi (R §8.2) | İlk üçü uygulanıyor; hat yüklenmesi denetlenemiyor | Rehberde var, bizde yok | Vakada `rate_a = 0`; dal akışları kaydediliyor |
| Ön denge | Arızasız kısa benzetim (R §7.2) | 5 s; 0,1° / 1e-4 eşikleri; TGOV1 sınır değişikliği ret | Uyarlandı | Eşikler [Ö] |
| Genişletme | Yakın dağılımlarda grup genişletilir (R §8.4) | +60 grup (120) | Uyarlandı | Test güven aralığını daraltmak için [K] |

### 14.3 Arıza, CCT ve etiket

| Konu | Rehber | Bizde | Durum | Not |
|---|---|---|---|---|
| κ sayısı | İlk deney: tek arıza yeri; "τ, κ sabit konfigürasyon olabilir" (R §6, §10) | Tek κ1 (Line_1@1) | Aynı | Pilotta sistem etiketi 150/150 κ1'e eşitti [S] |
| CCT yolu | Öncelik hazır CCT işlevi; yoksa ikili arama (R §7.4) | İkili arama [20, 500] ms, 5 ms | Uyarlandı | ANDES 2.0'da hazır CCT işlevi yok |
| Çözücü hatası | Kararsız üst sınır sayılmaz (R §7.4) | Aynı + yeniden deneme sırası; T10 sınar | Aynı | |
| Tek geçiş varsayımı | İkili arama tek geçiş varsayar (R §7.4) | T15 ile bağımsız denetlendi | Aynı | 0 tutarsızlık [S] |
| Kararlılık ölçütü | 180° gibi eşik test sisteminde yörüngeyle kontrol edilir (R §7.5) | COI'ye göre 180° | Uyarlandı | Eşiğin yörüngeyle ayrıca doğrulanması belgelenmedi (açık nokta) |
| Etiket yönü | 1 güvenli, 0 güvensiz (R §5.1) | Aynı | Aynı | |
| Etiket kuralı | Marjın işareti: M = t_CCT − t_temizleme (R §7.6) | Sabit θ; aralık tabanlı kural + iyileştirme geçişi | Uyarlandı | Ölçüm belirsizliğini doğru taşır |
| Temizleme süresi θ | Rehber sayı vermez; rehberde θ bara açısı sembolüdür (R §9) | θ = 250 ms; θ_s = 200 ms | Ek | Literatüre dayalı çalışma varsayımı. **Ad çakışması** |
| Sınıra yakın örnek | İşaretlenir; eşik verilmez (R §7.6) | \|M\| < 20 ms | Uyarlandı | [Ö] |
| Sınıf dengesi | İki sınıf da bulunmalı (R §6) | Azınlık ≥ %15; ölçülen 0,31–0,35 | Uyarlandı | |
| Kâhin bilgisi | CCT ve marj sınıflandırıcıya girdi olmaz (R §10) | Bütün fiziksel gerçek değerlere genişletildi; T7 | Aynı | |
| Etiket kaynağı | Saldırılı kestirimden etiket üretilmez (R §11, §17) | Etiket gerçek x*'tan | Aynı | |

### 14.4 Ölçüm, SSE ve saldırılar

| Konu | Rehber | Bizde | Durum | Not |
|---|---|---|---|---|
| Ölçüm modeli | z = h(x) + v, Cov(v) = R (R §8.3); σ sayısı yok | V 0,01, P 0,02, Q 0,03 pu; sanal ölçüm 1e-4 | Uyarlandı | σ taslak (A6 açık) |
| Sanal ölçüm | Türetilmiş ölçüm bağımsız sensör sayılmaz (R §8.3) | Bara 7 P = Q = 0, σ 1e-4, saldırılamaz | Uyarlandı | Artık dağılımına etkisi yorumda belirtilmeli |
| Jeneratör telemetrisi | Rehberde ayrıca ele alınmaz | SSE dışında ayrı grup | Ek | Karma bara ayrımı için [S] |
| SSE | WLS; artık, J, normalize artık (R §9) | WLS Gauss-Newton, düz başlangıç, ek başlangıç denemesi (T16) | Aynı | |
| Yakınsamama | Sonraki adıma geçilmez, neden kaydedilir (R §5, §12.1) | Ayrı kod; DSA'ya girmez | Aynı | |
| Normalize artık eşiği | Normalize artık tanımlanır, eşik verilmez; büyük artık tek başına saldırı kanıtı değildir (R §9) | En büyük r_N > 3 sınaması | Uyarlandı | 209 kanallı IEEE39'da temiz veride ≈ %40 yanlış alarm; karar bekliyor |
| Saldırı sırası | Önce sabit sapma, sonra sinsi (R §6, §11) | C1 → C2 / C2o / C3 | Aynı | |
| Sinsi saldırı | a = h(x* + c) − h(x*) (R §11) | C2o birebir; C2 x̂ tabanlı | Uyarlandı | C2 ve C3 [K] eki |
| C3 | Yok | Hedef durum işletme zarfında | Ek | Mantıksız hedef kısa yolunu kapatır [S] |
| Saldırı büyüklüğü | Fiziksel değişim temiz sınıfta da bulunur (R §12) | ‖a/σ‖, olayların ‖Δh/σ‖ dağılımından | Uyarlandı | Büyüklük kısa yolunu kapatır |
| Sinsilik | Varsayılmaz, artık testiyle gösterilir (R §11) | `stealth_pass` alanı | Aynı | |
| Saldırgan erişimi | Kurgu yazılır (R §6) | Üç erişim modeli | Uyarlandı | |
| Maskeler | Erişim / gerçek / onarım ayrı (R §12.1) | Aynı | Aynı | |
| Saldırı ve olay | Fiziksel değişim temiz sınıfta bulunur (R §12) | Saldırı her olay türüne bindirilir | Uyarlandı | Olay türü kısa yol olmasın diye [K] |

### 14.5 Bölme, kayıt ve değerlendirme

| Konu | Rehber | Bizde | Durum | Not |
|---|---|---|---|---|
| Grup bölme | Türevlerden önce, grup düzeyinde (R §3.3, §11) | Grup = yük seviyesi; T8 sınar | Aynı | |
| Dört bölme | Eğitim / doğrulama / kalibrasyon / test (R §3.3) | 72 / 18 / 12 / 18 grup | Aynı | Oranlar [Ö] |
| Önceden kayıt | Rehberde ayrıntı yok | Bölme dosyaları ve kurallar veri görülmeden SHA ile kayıtlı; analiz kümesi kilidi | Ek | Test sızıntısına karşı |
| İki etiket | Saldırı etiketi ve DSA etiketi ayrı (R §18.2) | Ayrı roller | Aynı | |
| Köken | Kayıt kodları (R §8.4) | Kayıt başına SHA alanları, ortam dökümü, koşu günlüğü | Aynı | |
| Kabul testleri | Doğrulama ilkeleri (R §7.4, §9, §19) | T1–T16 makine sınamaları; bağımsız ham dosya denetimi | Ek | |
| Taban çizgisi | Yok | DSA, sabit eşik kuralıyla (P̂_1) karşılaştırılır | Ek | B2 sınırı nedeniyle zorunlu |
| Onarım, yeniden SSE, Tscore | Ayrıntılı (R §13–§16) | Veri bu adımlar için alan tutar; yöntemler üretilmez | Sonraki aşama | |
| Metrikler | R §17.1 | Veri adımında yalnız T14 sayıları ve taban çizgisi kuralı | Sonraki aşama | |

---

## 15. Rehberden ayrıldığımız yerler ve gerekçeleri

1. **DoS türevleri (Farklı / Ek).**
   - Rehber ilk sürümü ölçüm bütünlüğüyle sınırlar.
   - DoS'u ekledik, çünkü proje ve kitap bölümü PMU/SCADA erişilebilirlik kaybını kapsıyor [K].
   - DoS ayrı aile koduyla tutulur; rehberin bütünlük zinciri ondan etkilenmez ve DoS'suz bir alt küme her zaman ayrılabilir.
2. **Sabit temizleme eşiği θ (Ek).**
   - Rehber marjın işaretini kullanır ama temizleme süresini sabitlemez.
   - Tek κ'lı ve önceden kayıtlı bir veri kümesi için sabit bir θ gerekiyordu.
   - 250 ms literatürle tutarlı bir çalışma varsayımıdır, standarttan türetilmemiştir. 200 ms duyarlılık analizi olarak tutulur.
3. **C2 ve C3 sinsi saldırıları (Uyarlandı / Ek).**
   - Rehberin x* tabanlı tanımı kâhin bilgisi gerektirir; bunu C2o olarak tuttuk.
   - Gerçekçi saldırgan için x̂ tabanlı C2 ve akla yatkın hedefli C3 eklendi.
4. **Hat yüklenmesi denetimi (yapılamıyor).** Vakada hat sınırı yok; açık sınır olarak raporlanır.
5. **CCT için ikili arama.** Rehber hazır işlevi öncelikli sayar, ama ANDES'te böyle bir işlev yok. Rehberin alternatif yolu uygulanır: ikili arama, çözücü hatasını sınır saymama ve tek geçiş denetimi.
6. **Jeneratör telemetrisi (Ek).** Karma baralarda yük ile üretimi ayırmak ve A8 tutarlılık sınamasını yapabilmek için.
7. **IEEE39 (Ek).** Rehber tek benchmark öngörür. IEEE39, IEEE14'ün tek kritik makine sınırını aşmak için ayrı bir genişletmedir; kümeler birleştirilmez.

---

## 16. Başlıca hatalar ve önleyici kontroller

*Rehberdeki karşılığı: R §19. Aşağıdakiler bu projede ya karşılaşılan ya da bilerek önlenen hatalardır.*

| Hata | Önleyici kontrol |
|---|---|
| Çözücü hatasını "kararsız" ya da "kararlı" saymak | Yeniden deneme sırası; başarısız deneme sınır üretmez; T10 iki yönlü sınar |
| ANDES'in türbin sınırını sessizce yükseltmesiyle değişmiş modeli benzetmek | Başlatmadan sonra TGOV1 VMAX/VMIN karşılaştırması; değişirse ret (T11) |
| Aynı yükün dağılımlarını eğitim ve teste dağıtmak | Grup = yük seviyesi; türevlerden önce bölme; T8 |
| Kâhin alanını (`alpha`, `dispatch`, CCT) model girdisine sızdırmak | Elle yazılmış izin listesi; T7 negatif sınaması |
| θ'yı ya da kuralları test sonucuna bakarak seçmek | θ pilotun eğitim verisinde seçildi ve donduruldu; ek koşu kararı bağlayıcı; analiz kümesi kilidi |
| İkili aramanın tek geçiş varsayımına körü körüne güvenmek | T15 bağımsız denetimi (cct_lo − 10 ms, cct_hi + 10 ms ve rastgele üst denemeler) |
| Eşik aralığın içine düşünce etiketi rastgele belirlemek | θ'da doğrudan iyileştirme denemesi; belirsizler silinmez, sayılır |
| Kesintiden sonra koşuyu sessizce yeniden başlatmak | Anahtar bazında sürdürme; `interrupt` / `resume` olayları günlükte |
| Eşzamanlı süreçlerle bellek sınırını aşmak | Bir koşu sürerken başka çok süreçli iş başlatılmaz (01:07 olayından ders) |
| İki parçalı benzetimde kayan nokta artığı (IEEE39 A10) | Düzeltme gate'e gidecek; kod sınaması bu tür kusuru yakalamak için var |
| Tek kritik makineli bir etikette öğrenilmiş modelin üstünlüğünü abartmak | Zorunlu P̂_1 taban çizgisi; G1 kanallarına göre katmanlama; iddia sınırı |
| Rastgele yönlü sinsi saldırıda mantıksız hedef durumu öğrenmek | C3 ailesi; saldırı büyüklüğünün olay dağılımından örneklenmesi |

---

## 17. Bugünkü durum ve sıradaki işler

**Tamamlanan (IEEE14, dinamik adım) [S].**
- Ana ve ek koşu başarıyla bitti; birleşik 120 grup ortak gate'ten geçti.
- Analiz kümesi kilitlendi: `on_kayit/analiz_kumesi_kilidi_ieee14.json`, SHA `e9f28266…`.

**Karar verilecek.**
1. **A6 / A8 / A9:** σ değerleri, saldırıda telemetri tutarlılığı, DoS tanımı. IEEE14 statik adımının önkoşuludur.
2. **IEEE39 A10 düzeltmesi:** `gen_core39` yük basamağı yolu, gate ve kod sınamasının yinelenmesi. IEEE39 pilotunun önkoşuludur.
3. **IEEE39 pilot onayı.**
4. **r_N > 3 kuralı:** 209 kanalda temiz veride ≈ %40 yanlış alarm.

**Açık noktalar.**
- 180° kararlılık eşiğinin yörüngelerle ayrıca gösterilmesi (R §7.5).
- Sanal ölçümlerin J ve artık dağılımına etkisinin yorumda belirtilmesi.
- **Ad çakışmaları:** Yayın metninde ayrı semboller kullanılmalı.
  - θ: rehberde bara açısı, bizde temizleme eşiği.
  - G: rehberde katı geçerlilik göstergesi, bizde kapsam göstergesi.
- IEEE39'un rehber karşısındaki statüsünün yazılı teyidi.

---

## Ek A. Doldurulmuş deney kartları

*Rehberdeki karşılığı: Ek A. Değerler koşu klasörlerinin `manifest.json`, `report.json` ve `run_log.jsonl` dosyalarındandır.*

| Alan | Ana koşu | Ek koşu |
|---|---|---|
| Klasör | `runs/full_v1/` | `runs/full_v1_ext_1342feda/` |
| Gruplar | 0–59 (60) | 60–119 (60) |
| Bölme tohumu / SHA | 20261031 / `d7838a87…` | 20261103 / `a3b6fd0d…` |
| Nokta tohumu | 20261031 | 20261031 (grup kimlikleri farklı, akışlar ayrık) |
| Kod sürümü (`generator_version`) | `be3f2970…` | `1342feda…` |
| Çekirdek (`gen_core.py`) | `2dae1641…` | `2dae1641…` (aynı) |
| Vaka | IEEE14, `ed5a7551…` | Aynı |
| Ortam | ANDES 2.0.0, Python 3.12.10, numpy 2.3.5; 6 süreç | Aynı (pip dökümü bayt düzeyinde aynı) |
| Arıza ve temizleme | κ1 Line_1@1; θ = 250 ms, θ_s = 200 ms | Aynı |
| Nokta sayısı | 300 çapa, 1.800 nokta | 300 çapa, 1.800 nokta |
| TDS | 16.117 (bütçe 20.000) | 16.361 (bütçe 20.000) |
| Arızasız geçme / belirsiz / sınırlayıcı | 1,0 / 0 / 0 | 1,0 / 0 / 0 |
| Eğitim azınlık payı | 0,31 | 0,35 |
| T15 | 424 denetim, 0 tutarsızlık | 460 denetim, 0 tutarsızlık |
| Ham denetim (`audit_raw.py`) | PASS | PASS |
| Olaylar | — | 01:07 bellek kesintisi → kurala uygun sürdürme |
| Kullanım | Birleşik 120 grup, dal (a), kilitli | Aynı |

## Ek B. Terimler

| Terim | Bu nottaki anlamı |
|---|---|
| Grup | Bir yük seviyesi (`group_id` = `load_id`); bölmenin birimi |
| Çapa | Bir gruptaki üretim dağılımlarından biri; komşuların kaynağı |
| Komşu | Çapadan türeyen fiziksel olay noktası: kayma, yük basamağı, N-1 |
| α | Bütün yüklere uygulanan ortak yük çarpanı |
| κ | Değerlendirilen olası arıza (contingency) |
| θ, θ_s | Temizleme süresi eşiği (250 ms) ve duyarlılık eşiği (200 ms). Rehberdeki bara açısı θ ile karıştırılmamalı |
| CCT | Kritik arıza temizleme süresi; [cct_lo, cct_hi] aralığı olarak saklanır |
| Marj (M) | CCT − θ; periyot cinsinden; sansürlü olabilir |
| y*, y*_200 | DSA etiketi (1 güvenli, 0 güvensiz), θ ve θ_s'de |
| G | Kapsam göstergesi: 1 taban topoloji, 0 N-1. Rehberdeki G (katı geçerlilik) ile karıştırılmamalı |
| c_A | Saldırı etiketi |
| Kâhin alanı | Yalnız etiket üretimi ve değerlendirmede kullanılan gerçek değerler |
| COI | Eylemsizlik merkezi; açı sapması buna göre ölçülür |
| TDS | Zaman alanı benzetimi (ANDES) |
| Gate | Bağımsız denetim kapısı; PASS ya da BLOCK verir |
| Kilit | Analiz kümesinin test değerlendirmesinden önce SHA'larla sabitlenmesi |
| B2 | IEEE14'teki tek kritik makine sınırı |
| A6 / A8 / A9 | Açık kararlar: σ, telemetri tutarlılığı, DoS |
