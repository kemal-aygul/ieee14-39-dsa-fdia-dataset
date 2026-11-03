# İP-2.2 olay ayırt edici için veri fizibilitesi

**Durum:** Fizibilite notu, 28 Ekim 2026. Bu bir karar değildir. Ölçülmüş tek kanıt §8'deki 4 keşif koşusudur; proje verisi üretilmedi.
**Kaynaklar:** İP-2 dokümanı §9–14, §19–21 (`../26_Ekim_2026_IP2_Izleme_Onarim_Kestirim_Guncel.pdf`); başvuru §2.1 ve İP-1/İP-2 tabloları; `VERI_SOZLESMESI.md` v0.2.

## 1. Sınıflandırıcının ihtiyacı

İP-2.2'nin üç sınıfı vardır: Normal, Physical Event ve Cyber Manipulation. Asıl zorluk Physical ile Cyber'ı ayırmaktır (İP-2 dokümanı §9). Başvuru bu ayrımda >%95 Accuracy/F1 hedefler ve dağılım dışı (OOD) senaryoları da ister. Bu iki ifade başvuru hedefidir, bulgu değildir.

Veri şu dört karşılaştırmayı aynı köklerden besleyebilmelidir:
- M0: SSE-BDD,
- M1: snapshot ML,
- M2–M3: zaman pencereli modeller,
- M4: SSE özellikleri eklenmiş model.

Ayrıca iki ölçüm gerekir:
- yanlış sınıflandırmalar iki yönde ayrı ayrı (Physical→Cyber ve Cyber→Physical),
- olay başlangıcından güvenilir sınıfa kadar geçen tespit gecikmesi, T_detect (§20–21).

## 2. Ana sonuç: yalnız statik veri yetmez

Sözleşme v0.2'deki statik anlık görüntü kümesi SSE ve BDD için uygundur. Sınıflandırıcının ana verisi olarak yetersiz kalır:

1. Doğru bildirilmiş bir topoloji değişimi (P1), başka topolojideki normal bir örnekten anlık görüntüde ayırt edilemez. Denetim bulgusu da bunu gösterdi.
2. Fiziksel olayların ayırt edici izi geçici süreçtedir: frekans sapması, RoCoF, rotor salınımı, bütün kanallarda dinamik olarak tutarlı değişim. Statik görüntüde bu iz yoktur.
3. Başvurudaki rampa FDIA ile M2–M3 modelleri zaman ister. Tespit gecikmesi ancak zaman ekseninde ölçülür.
4. Sinsi (stealthy) FDIA tek anlık görüntüde SSE'yi kandırabilir. Onu yakalama umudu, ardışık durumların dinamik modelle tutarsız olmasıdır (İP-2 dokümanı §7.6).

**Öneri:** Tek bir ortak **dinamik yörünge havuzu** (ANDES TDS, PMU hızında) kurulsun. Snapshot görünümü (SSE, M0, M1) ve pencere görünümü (M2–M5) aynı havuzdan türetilsin. Böylece sözleşme v0.2, bu havuzun SSE/snapshot görünümüne dönüşür. Bölmeler ve etiketler tek kaynaktan gelir, iki ayrı veri kümesi arasında sızıntı oluşmaz.

## 3. Fiziksel olaylar (ANDES karşılıkları)

| Aile | ANDES aracı | Değişkenler | Not |
| --- | --- | --- | --- |
| Bara arızası | `Fault` (bus, tf, tc, rf, xf) | yer, temizleme süresi, empedans | xf gerçekçi tutulur; kitap bölümü xf = 0,05'i dondurmuştu (D34) |
| Hat açma/kapama | `Toggle` (Line) | hat, açma zamanı, tekrar kapama | Ada oluşturan hat dışlanır |
| Jeneratör çıkışı | `Toggle` (GENROU) | jeneratör | Kararsız yörünge çıkabilir (§8) |
| Yük basamağı | `Alter` (PQ) | bara, büyüklük | Normal yük oynamasından büyük seçilir |
| Şönt anahtarlama | `Toggle`/`Alter` (Shunt) | bara | İsteğe bağlı |

Olay başlangıcı her yörüngede rastgele seçilir. Sabit olursa (örneğin hep t = 1 s), sınıflandırıcı zamandan etiket öğrenebilir. Kesici durum kanalı ayrı bir özelliktir ve bildirilip bildirilmediği bir senaryo değişkenidir.

## 4. Siber manipülasyonlar

İzleme katmanı bu fazda kontrol çevriminde değildir. Bu yüzden ölçüm saldırıları fiziği değiştirmez ve temiz yörüngenin üzerine **sonradan** bindirilebilir. Bindirme ucuzdur: tek fiziksel yörüngeden çok sayıda saldırı varyantı çıkar. Kapalı çevrim (İP-4/5) bu varsayımın dışındadır.

| Kod | Aile | Zorluk |
| --- | --- | --- |
| C-a | Basamak / rampa FDIA, stealthy olmayan | Kolay–orta |
| C-b | Anlık görüntü bazlı AC-stealthy FDIA: her k'da a_k = h(x̂_k + c_k) − h(x̂_k) | SSE'yi kandırır; dinamik olarak tutarsız olabilir |
| C-c | Dinamik tutarlı stealthy: saldırgan dinamik modeli de kullanır | En zor; OOD/stres adayı, uygulanabilirliği ayrıca incelenir |
| C-d | Tekrar oynatma (replay): aynı bölmedeki geçmiş bir normal pencerenin oynatılması | Fiziksel değişimi gizler |
| C-e | Olay taklidi: kaydedilmiş bir arıza imzasının veya sahte kesici durumunun enjeksiyonu | Physical↔Cyber karışmasının en zor hâli; şablonlar ayrı havuzdan |
| D-a | DoS: rastgele veya patlama biçiminde paket kaybı | NaN + maske |
| D-b | DoS: hedefli kanal susturma (jeneratör baraları) | Başvuruda adı geçiyor |
| D-c | DoS: donmuş / bayat veri (son değerin tekrarı) | Gerçekçi; NaN'den farklı iz bırakır |
| X | Physical + Cyber birlikte | Yalnız stres testi |

Kritik risk **kestirme yol öğrenmedir.** Bindirilen saldırı, gerçek veride olmayan izler bırakabilir: gürültüsüz kanal, süreksizlik, sabit genlik. Bunu önlemek için:
- gürültü saldırıdan **sonra** ve bütün kanallara aynı modelle eklenir,
- saldırı başlangıcı ve genliği rastgele seçilir,
- basit bir "artifact" sınayıcısıyla (örneğin yalnız gürültü istatistiği kullanan bir model) kontrol edilir.

## 5. Ölçüm modeli

- **PMU kanalları:** bara V ve θ, frekans, RoCoF, gerekirse hat akımı. ANDES 2.0.0'da `PMU` (Ta, Tv filtreli), `BusFreq` ve `BusROCOF` modelleri var; doğrulandı. Diğer seçenek, DAE çıktısından son işlemle ölçüm üretmektir.
- **Raporlama hızı:** ANDES vakaları 60 Hz'dir; TDS varsayılan çıktı adımı 1/30 s'dir (ölçüldü). PMU hızı (30 veya 60 fps) karar bekliyor.
- **Gürültü:** PMU gürültüsü TVE cinsinden tanımlanmalıdır. IEEE C37.118.1'in %1 TVE sınırı başlangıç kaynağı olabilir; künye doğrulanacak.
- **SCADA kanalları:** Snapshot SSE için P/Q ve |V|. Gerçekte saniyeler mertebesinde yenilenirler. PMU ile aynı hıza mı alınacakları karar bekliyor.

## 6. Etiket ve bölme

- **Etiket düzeyleri:** yörünge (olay ailesi, başlangıç zamanı), örnek (k anındaki sınıf) ve pencere.
- **Pencere etiket kuralı:** Başlangıçtan önceki pencere Normal sayılır. Başlangıcı içeren pencereler "geçiş" bayrağıyla işaretlenir. T_detect, başlangıçtan ölçülür.
- **Kâhin alanları:** temiz sinyal, a, c, saldırı maskesi ve gerçek topoloji. Etiket ve değerlendirmede kullanılır, özellik olamaz.
- **Bölme birimi:** fiziksel yörünge ve onun işletme noktası. Bir yörüngenin bütün bindirmeleri, pencereleri ve snapshot'ları aynı bölmede kalır. Replay kaynakları aynı bölmeden alınır. Taklit şablonları ayrı bir şablon havuzundan gelir.
- **OOD eksenleri:** görülmemiş olay yeri veya türü, saldırı hedefi, saldırı ailesi (C-c, C-e), genlik, gürültü düzeyi, topoloji, yük aralığı.

## 7. "50.000+ senaryo" sayımı

Bindirme sayesinde 50.000 örneğe IEEE14'te kolay ulaşılır. Ancak bindirme varyantları bağımsız fiziksel senaryo değildir. Raporda iki sayı ayrı verilmelidir:
- benzersiz fiziksel yörünge sayısı,
- toplam etiketli senaryo sayısı.

## 8. Ölçülmüş kanıt (keşif, 28 Ekim 2026)

Kurulum: ANDES 2.0.0, `book chapter/.venv-andes`. Hazır vakaların kendi olayları kullanıldı, tf = 10 s, varsayılan yapılandırma. Betik: oturum scratchpad'indeki `feas_tds.py`. Proje verisi değildir.

| Vaka (SHA-256 önek) | Olay | exit | Bitiş | Duvar süresi | max abs(ω−1) |
| --- | --- | --- | --- | --- | --- |
| `ieee14_full` (ed5a7551ca) | yok | 0 | 10,0 s | 1,35 s | 0 |
| `ieee14_fault` (1a23244877) | bara 9 arızası, 1,0–1,1 s | 0 | 10,0 s | 1,08 s | 4,9e-3 |
| `ieee14_linetrip` (a50b73f4f8) | Line_1, açma 1,0 s / kapama 1,1 s | 0 | 10,0 s | 0,82 s | 1,7e-3 |
| `ieee14_gentrip` (8d24583c6d) | GENROU_2 çıkışı, 1,0 s | **1** | **3,53 s** | 0,42 s | 5,0e-3 |

Yorum:
- Fiziksel olay imzaları ölçülebilir büyüklükte; tek yörünge yaklaşık 1 saniye sürüyor (h = 1/30 s).
- 10.000 yörünge tek çekirdekte kabaca 3 saat eder. Bu bir tahmindir.
- Kitap bölümü 1/960 s integrasyon adımını dondurmuştu (D32). Bu adım seçilirse maliyet artar; pilotta ölçülmelidir.
- Jeneratör çıkışı ANDES'in kararlılık ölçütünü (`TDS.criteria`) ihlal edip durdu. Bu yörüngeler sessizce atılmaz: ya "kararsız" etiketiyle tutulur ya da gerekçesiyle dışlanır (karar bekliyor).
- Daha önce `ieee39_full` ve `wecc_full` olaysız benzetimde exit 1 vermişti. IEEE39'a geçmeden önce bu teşhis edilmelidir.

## 9. Riskler

| Risk | Etki | Önlem |
| --- | --- | --- |
| Bindirme izinden kestirme öğrenme | Şişkin F1 | §4'teki önlemler ve artifact sınayıcısı |
| Sabit olay başlangıcı veya genliği | Zamandan etiket öğrenme | Rastgeleleştirme |
| Aynı yörüngenin türevlerinin bölmeler arasında sızması | Şişkin test | Yörünge düzeyinde bölme |
| IEEE14 küçük ve düşük ataletli değil | Genellenemez | Hedef şebekelerde yeniden doğrulama; iddia sınırı |
| Dinamik tutarlı stealthy saldırının (C-c) zorluğu | Sonuç belirsiz | OOD/stres olarak tut; ana hedefe katma |
| Kararsız yörüngeler | Sınıf tanımı karışır | Ayrı etiket veya gerekçeli dışlama |

## 10. Önerilen sıra

1. **F0-a:** Sözleşmeyi "dinamik havuz + iki görünüm" olarak v0.3'e güncelle. Statik SSE görünümü v0.2'deki kurallarla korunur.
2. **F0-b, duman testi:** 1 işletme noktası; her fiziksel olay ailesinden 1 yörünge; her siber aileden 1 bindirme. Etiket, sızıntı ve artifact testleri yapılır. Koşu sayısı önceden bildirilir.
3. **F0-c, pilot:** Örneğin 50–100 fiziksel yörünge ve bindirmeleri. Koşu sayısı 20'yi aşacağı için onay gerekir. Maliyet ölçümü ve tam boyut önerisi bu adımda çıkar.
4. **F1:** M0–M3 tabanları ve kilitli test.

## 11. Ekip kararları

| No | Karar | Öneri |
| --- | --- | --- |
| E1 | Dinamik havuz + iki görünüm yaklaşımı | Kabul |
| E2 | PMU raporlama hızı ve integrasyon adımı | 30 fps çıktı; integrasyon adımı pilotta 1/30 ile 1/960 karşılaştırılarak |
| E3 | Fiziksel olay aileleri ve parametre aralıkları (kaynaklı) | Arıza, hat açma, jeneratör çıkışı, yük basamağı |
| E4 | Siber aileler; C-c ve C-e ana kümede mi, OOD'de mi | C-a, C-b, C-d, D-a…D-c ana; C-c, C-e OOD/stres |
| E5 | Kararsız yörüngeler | Ayrı etiketle tut |
| E6 | DoS ayrı sınıf mı | Cyber içinde alt sınıf |
| E7 | PMU gürültü modeli ve kaynağı | TVE tabanlı; künye doğrulanacak |
| E8 | Pencere uzunlukları ve geçiş penceresi kuralı | Pilotta 2–3 uzunluk |
