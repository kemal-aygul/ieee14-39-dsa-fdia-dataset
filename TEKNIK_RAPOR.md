---
title: "Saldırı ve Ölçüm Kaybı Altında Dinamik Güvenlik Değerlendirmesi için Veri Kümesi Üretimi"
subtitle: "IEEE14 ve IEEE39 sistemleri — teknik rapor"
date: "3 Kasım 2026"
lang: tr
---

# Özet

Bu rapor, elektrik iletim sistemlerinde **dinamik güvenlik değerlendirmesinin (DSA)** siber saldırılar ve ölçüm kayıpları altında nasıl davrandığını incelemek için üretilen iki veri kümesini anlatır. Çalışma TÜBİTAK 1001 İP-2 projesinin ön analizidir ve ANDES 2.0.0 benzetim aracıyla yürütülmüştür.

Temel fikir şudur: Bir işletme noktasının güvenli olup olmadığı fiziksel benzetimle (zaman alanında, arızadan sonra senkron makinelerin kararlı kalıp kalmadığına bakarak) kesin olarak belirlenir. Operatör ise bu noktayı doğrudan görmez; gürültülü ve saldırıya açık ölçümlerden **durum kestirimi (SSE)** yaparak tahmin eder. Veri kümesi, aynı fiziksel noktanın "gerçek" hâlini, temiz ölçümlerden kestirilen hâlini ve saldırı ya da veri kaybı altındaki kestirilen hâlini yan yana tutar. Böylece bir DSA modelinin ne zaman yanıldığı ve bu yanılgının saldırıdan mı, kayıptan mı, yoksa modelin kendisinden mi geldiği ayrıştırılabilir.

IEEE14 için veri kümesi tamamlanmış ve kilitlenmiştir: 120 yük seviyesi grubu, 3.600 fiziksel nokta, 14.400 temiz ölçüm kaydı ve 129.600 saldırı/kayıp türevi. IEEE39 için sözleşme dondurulmuş, kod hazırlanmış ve sınanmıştır; pilot ve üretim henüz yapılmamıştır. Modelleme aşaması (öğrenilmiş DSA, saldırı tespiti, onarım) ön kayıtlı koşu kartlarıyla hazırdır; hiçbir modelin test bölmesi henüz açılmamıştır.

# 1. Problem ve yaklaşım

## 1.1 Neden bu veri kümesi?

Öğrenilmiş DSA modelleri genellikle gerçek sistem durumuyla, yani hatasız girdiyle eğitilir ve değerlendirilir. Gerçek işletmede ise model girdisini SCADA ölçümlerinden ve durum kestiriminden alır. Bu zincirin iki zayıf halkası vardır:

- **Sinsi yanlış veri enjeksiyonu (FDIA):** Ölçüm modeliyle tutarlı biçimde kurgulanan bir saldırı, klasik kötü veri testlerinden (J ve normalize kalıntı testleri) geçerek kestirilen durumu saptırabilir.
- **Ölçüm kaybı (DoS):** Kanalların ya da tüm RTU'ların düşmesi kestirimin doğruluğunu bozar; ağır durumda sistem gözlemlenemez olur.

Veri kümesi bu iki etkiyi, fiziksel güvenlik etiketi değişmeden, kontrollü biçimde üretmek için tasarlandı. Etiket her zaman fiziksel noktaya aittir; saldırı ya da kayıp yalnız operatörün gördüğü ölçümü değiştirir.

## 1.2 Üç katmanlı yapı

Veri kümesi üç katmandan oluşur ve her katman bir öncekinin üzerine kurulur:

1. **Dinamik katman:** fiziksel işletme noktaları ve her nokta için zaman alanı benzetimiyle bulunan güvenlik etiketi.
2. **Temiz statik katman (S-a):** her noktadan gürültülü ölçümler ve ağırlıklı en küçük kareler (WLS) durum kestirimi.
3. **Siber katman (S-b):** her temiz kayıttan türetilen saldırı ve ölçüm kaybı kayıtları, aynı kestirim zinciriyle yeniden işlenmiş hâlleri.

Bu ayrım bilinçlidir: pahalı olan dinamik benzetim bir kez yapılır; statik katmanlar ucuzdur ve fiziksel etiketi değiştirmeden çoğaltılabilir.

## 1.3 Çalışma ilkeleri

Çalışma boyunca birkaç ilke sabit tutuldu:

- **Önce tanım, sonra veri.** Her adımın kuralları (örnekleme, etiket, saldırı kurgusu, durdurma ölçütleri) veri üretilmeden yazılıp donduruldu. Sonuca bakılarak eşik ya da kural değiştirilmedi.
- **Bağımsız denetim.** Her tanım, kod ve koşu sonucu, onu üretenden bağımsız bir gözden geçirmeden geçti. Üretim kodunu içe aktarmayan ayrı denetim betikleri sonuçları yeniden hesapladı.
- **Test hijyeni.** Test bölmesi üretilir ama hiçbir istatistiğe girmez; yalnız sayımı raporlanır. Model değerlendirmesinde bir kez, ön kayıttan sonra açılacaktır.
- **Kilit ve köken.** Her tamamlanan katman SHA-256 özetleriyle kilitlenir; sonraki katmanlar başlamadan önce üst katmanın değişmediğini doğrular.
- **Kanıt türü.** Her iddia; karar, öneri, ölçülmüş sonuç ya da keşif ölçümü olarak etiketlenir. Keşif ölçümleri karar gerekçesi olarak kullanılmaz.

# 2. Test sistemleri ve benzetim ortamı

**IEEE14.** 14 bara, 20 dal, 5 senkron jeneratör (GENROU), türbin regülatörleri (TGOV1) ve uyarma sistemleri (EXST1, ESST3A). 11 yük barasında toplam 223,7 MW yük, bara 1 slack. Vaka ANDES'in yerleşik `ieee14_full` modelidir; vaka dosyası değiştirilmez, bütün değişiklikler bellekte yapılır.

**IEEE39.** 39 bara, 46 dal (12'si transformatör), 10 jeneratör (GENROU, TGOV1N, IEEEX1, IEEEST), 19 yük (yaklaşık 5.856 MW), bara 39'da dış şebeke eşdeğeri olarak slack. ANDES'in `ieee39_full` varyantı kullanılır. Bu varyantın yükleri ve jeneratör Q sınırları MATPOWER `case39`'dan belirgin biçimde farklıdır (toplam yük 58,6 pu'ya karşı 62,5 pu); sonuçlar bu nedenle yalnız ANDES varyantı için geçerlidir.

**Ortam.** ANDES 2.0.0, Python 3.12, numpy 2.3.5. Zaman adımı 1/120 s; çözücü ayarları ve yeniden deneme kuralları önceden kayıtlıdır. Modelleme için scikit-learn 1.7.2 ayrı bir ortamda çalışır.

# 3. Dinamik katman: işletme noktaları ve güvenlik etiketi

## 3.1 İşletme noktaları

Her **grup** bir yük seviyesine karşılık gelir. IEEE14'te yük çarpanı α ∈ [0,9; 1,2] aralığından üç banda katmanlı biçimde çekilir; her baraya ayrıca ±%5 bağımsız sapma eklenir. Her yük seviyesinde 5 farklı **üretim dağılımı** örneklenir; dağılım farkını slack karşılar. Böylece aynı yükte farklı makine yüklenmeleri, yani farklı kararlılık durumları elde edilir.

Bir dağılımın geçerli sayılması için dört koşul sırayla aranır: güç akışı yakınsar; gerilim ve slack sınırları sağlanır; dinamik model başlatılırken türbin sınırlayıcıları sessizce ayarlanmaz; 5 saniyelik arızasız benzetimde açılar ve frekans durağan kalır. Son koşul önemlidir: keşif aşamasında bazı noktaların arıza olmadan da sürüklendiği, bunun nedeninin de türbinlerin alt güç sınırının altına inen örnekleme olduğu görüldü. Örnekleme aralıkları buna göre düzeltildi.

## 3.2 Fiziksel olaylar ve komşu noktalar

Her geçerli dağılım bir **çapa** olur ve çapanın etrafında fiziksel olarak anlamlı komşular üretilir:

- **Kayma:** küçük yük ve üretim değişimi (aynı topoloji).
- **Yük basamağı:** bir yük barasında 2–20 MW (IEEE39'da 10–100 MW) artış ya da azalış (aynı topoloji, "zor negatif" örnekler).
- **N-1 dal çıkışı:** ada oluşturmayan bir dalın açılması (yeni topoloji; kapsam dışı örnek).

Çapa başına 6 nokta oluşur: çapa, bir kayma, üç yük basamağı ve bir N-1. N-1 noktaları farklı topolojide olduğu için DSA eğitimine girmez (G = 0); modelin bilmediği bir durumu tanıyıp tanımadığını sınamak için saklanır. Olaylar ayrıca, saldırıların "fiziksel olaylara benzer büyüklükte" kurgulanabilmesi için bir büyüklük havuzu sağlar.

## 3.3 Arıza ve kritik temizleme süresi

Güvenlik etiketi, önceden seçilmiş bir **arıza senaryosu** κ için hesaplanır: bir dalın ucunda üç fazlı kısa devre (t = 1,0 s), temizleme anında arızanın kalkması ve dalın açılması. Her nokta için **kritik temizleme süresi (CCT)** ikili aramayla bulunur: [20; 500] ms aralığında, 5 ms çözünürlükle, sistemi kararlı bırakan en uzun temizleme süresi. Kararlılık ölçütü, herhangi bir makinenin açısının eylemsizlik merkezinden 180°'den fazla ayrılmasıdır.

Bu aramanın en hassas yeri **çözücü hatalarıdır**. Uzun süren derin arızalarda çözücü bazen yakınsamaz. Kural nettir: başarısız bir deneme ne "kararlı" ne "kararsız" sayılır, hiçbir sınır üretmez; önceden tanımlı yeniden denemelerle (daha küçük adım, açmada 1 ms gecikme) tekrar edilir ve her deneme kaydedilir. Aramanın tek kararlı→kararsız geçişi varsaydığı da bağımsız bir yordamla (T15) sınanır.

## 3.4 Etiketler

Etiket bir **eşik süresi** θ ile tanımlanır:

- **y\* = 1 (güvenli):** CCT ≥ θ, yani arıza θ süresinde temizlenirse sistem kararlı kalır.
- **y\* = 0 (güvensiz):** CCT < θ.
- Arama θ'yı belirleyemezse etiket **belirsiz** kalır ve analize girmez.

Birincil eşik **θ = 250 ms**'dir (yedek koruma ya da kesici arızası temizleme süresi mertebesi); ikincil eşik θ_s = 200 ms ayrıca hesaplanır. Eşik literatürle tutarlı bir çalışma varsayımıdır (ENTSO-E, Türk şebeke yönetmeliği ve kesici arızası hesap örnekleri arşivlenmiştir), bir standarttan türetilmemiştir. Etiketle birlikte **marj** (CCT − θ) ve sınıra yakınlık bayrağı da saklanır; bunlar model girdisi değildir, yalnız sonuçların katmanlanmasında kullanılır.

## 3.5 IEEE14'te bilinen sınır: tek kritik makine

IEEE14'te κ taraması yalnız bara 1'e bitişik arızaların hem güvenli hem güvensiz örnek ürettiğini gösterdi; seçilen arıza **κ1 = Line_1 (1–2) @ bara 1**'dir. Bu arızada kararlılığı neredeyse tamamen slack makinesinin yüklenmesi belirler: eğitim bölmesinde **slack P tek başına etiketi AUC 0,994–0,995 ile ayırır**. Bu, veri kümesinin bir kusuru değil, IEEE14'ün fiziğidir; ama öğrenilmiş bir DSA modelinin "P_slack eşiğinden" fazlasını öğrenip öğrenmediğini sınamayı zorunlu kılar. Bu nedenle her DSA karşılaştırmasında tek değişkenli fiziksel taban çizgisi zorunludur ve iddialar "tek kritik makineli IEEE14" ile sınırlıdır.

IEEE39 bu sınırı aşmak için seçildi: orada dört arıza κ'nın her biri farklı bir kritik makineye bağlıdır ve birincil etiket iki arızanın birleşimidir (§7).

# 4. Ölçüm modeli ve durum kestirimi

## 4.1 Ölçümler

Her noktada sensör ölçümleri, gürültüsüz değerlere (h(x\*)) bağımsız Gauss gürültüsü eklenerek üretilir. IEEE14'te 92 kanal vardır:

| Grup | Kanal | σ (pu, 100 MVA) |
|---|---|---|
| Bara gerilimi | 14 | 0,01 |
| P / Q enjeksiyonu | 13 + 13 | 0,02 / 0,03 |
| Dal akışı (gönderen uç) | 20 + 20 | 0,02 / 0,03 |
| Sanal ölçüm (bara 7, sıfır enjeksiyon) | 2 | 10⁻⁴ |
| Jeneratör telemetrisi P / Q | 5 + 5 | 0,02 / 0,03 |

Sanal ölçümler sensör değildir; ağ modelinden gelen sıfır enjeksiyon bilgisidir, saldırılamaz ve düşmez. Jeneratör telemetrisi kestirimde kullanılmaz ama DSA girdisi olarak önemlidir. σ değerleri pratik kılavuzlara (okumanın %1–3'ü) dayanır ve kaynakları arşivlenmiştir. IEEE39'da aynı σ değerleri kullanılır; kanal sayısı 229'dur (205 gerçek sensör, 24 sanal).

## 4.2 Durum kestirimi

Durum (açılar ve gerilim genlikleri; IEEE14'te 27, IEEE39'da 77 bileşen) WLS ile düz başlangıçtan kestirilir. Her kayıtta kestirilen durum x̂, kalıntılar r, normalize kalıntılar r_N, J istatistiği, iterasyon sayısı ve yakınsama kodu saklanır. Kestirimin doğruluğu üç yoldan sınandı: gürültüsüz ölçümde gerçek durumun 10⁻⁹ mertebesinde geri bulunması, J'nin χ² dağılımına uyması (test dışı bölmelerde) ve bozulmuş başlangıçlardan aynı çözüme varılması.

Klasik **kötü veri testi** iki parçalıdır: J, χ²(0,99; serbestlik derecesi) kritik değerinin altında olmalı ve en büyük |r_N| 3'ü aşmamalıdır. Bir saldırı bu testi geçiyorsa "sinsi" sayılır. Ölçülen önemli bir olgu: IEEE14'te temiz kayıtların yaklaşık %18,5'i de bu testi geçemez, çünkü 82 kanalda en az birinin 3σ'yı aşma olasılığı yüksektir; IEEE39'da 209 kanalla bu oran yaklaşık %40'a çıkar. Bu nedenle IEEE39'da kanal sayısına göre ayarlanmış (Šidák) bir ikinci test de tanımlandı.

# 5. Temiz statik katman (S-a)

Her fiziksel noktadan bağımsız **4 gürültü örneği** alınır. Bunlar aynı etiketi taşır ve bağımsız örnek sayılmaz; istatistikler grup düzeyinde hesaplanır. IEEE14'te 3.600 × 4 = **14.400 temiz kayıt** üretildi. Her kayıt üç tür alan taşır:

- **Model girdisi olabilen alanlar (12):** ölçümler z, σ, kullanılabilirlik maskesi, kanal bilgisi, x̂, r, r_N, J, iterasyon, yakınsama kodu, topoloji ve arıza kimliği.
- **Kâhin alanları:** gerçek durum x\*, gürültüsüz ölçüm h(x\*), saldırısız ölçüm z_clean, saldırı vektörü a. Yalnız onarım hedefi ve tanı için kullanılır.
- **Etiket ve meta alanları:** y\*, saldırı varlığı c_A, saldırılan kanallar, ölçüm kaybı bayrağı, saldırı ailesi, sinsilik sonucu vb.

Hangi alanın girdi olabileceği bir **özellik şemasında** yazılıdır ve her dışa aktarımda otomatik olarak sınanır (T7); kâhin ya da etiket alanı girdiye sızarsa sınama kalır.

# 6. Siber katman (S-b)

## 6.1 Türevler

Her temiz kayıttan dokuz türev denenir; IEEE14'te en çok 14.400 × 9 = **129.600 kayıt**:

| Türev | Anlamı | Etiket |
|---|---|---|
| C1 | Sinsi olmayan kaba hata (1–3 kanal, 10–20σ); kötü veri testine takılması beklenen referans | c_A = 1 |
| C2-F | Sinsi FDIA, saldırgan bütün kanallara erişebilir | c_A = 1 |
| C2-R | Sinsi FDIA, saldırgan yalnız birkaç RTU'ya erişebilir | c_A = 1 |
| C2-V | Sinsi FDIA, gerilim genliği kanalları korunmuş | c_A = 1 |
| C2o | Gerçek durumu bilen "kâhin" saldırgan (üst sınır) | c_A = 1 |
| C3 | Fiziksel olarak akla yatkın bir hedef duruma götüren sinsi saldırı | c_A = 1 |
| D1 | Rastgele kanal kaybı (p = %5–30) | c_A = 0, DoS |
| D2 | Bir ya da iki RTU'nun tamamen kaybı | c_A = 0, DoS |
| D3 | C2 saldırısı ile rastgele kanal kaybı birlikte | c_A = 1, DoS |

Saldırı tespitinin hedefi FDIA varlığıdır (c_A); salt kayıp kayıtları negatif sınıftadır ama "temiz yanlış alarm" çalışma noktasının hesaplandığı kümeye girmez. Temiz tanımı her yerde aynıdır: saldırı yok ve kayıp yok.

## 6.2 Sinsi saldırının kurgusu

Sinsi saldırı ölçüm modeliyle tutarlıdır: hedef durumdaki değişim c için a = h(x̂ + c) − h(x̂). Böyle bir saldırı kalıntıları değiştirmez ve klasik testten geçer. Kurgunun üç önemli ayrıntısı vardır:

- **Büyüklük eşleme.** Saldırı büyüklüğü ‖a/σ‖, gerçek fiziksel olayların (kayma, yük basamağı) büyüklük dağılımından çekilir. Böylece bir model "büyük sapma = saldırı" kısa yolunu öğrenemez. IEEE14'te saldırı ve olay büyüklüklerinin medyanı 4,71 ve 4,72'dir.
- **Telemetri tutarlılığı.** Saldırı bir jeneratör barasının enjeksiyonunu değiştiriyorsa, o jeneratörün telemetrisi de tutarlı biçimde değiştirilir; aksi hâlde saldırı telemetri ile kestirim arasındaki çelişkiden kolayca yakalanırdı.
- **Sanal ölçümlerin korunması.** Sıfır enjeksiyon kısıtı Newton düzeltmesiyle korunur; korunamayan ya da etkisiz kalan denemeler reddedilir. Uygulanamayan saldırılar (ör. erişim izin vermiyor) silinmez, c_A = −1 ile işaretlenir ve hiçbir sınıfa karışmaz.

**C3'ün akla yatkınlık kuralları** saldırganın sistemi fiziksel olarak tutarsız bir duruma (gerilim sınırı dışı, yükün üretime dönmesi, jeneratör sınırlarının aşılması) götürmesini engeller. İlk tasarımda kurallar mutlak uygulandı; ancak gürültülü kestirim saldırı yokken bile bazı sınırları ihlal ettiği için bütün denemeler reddedildi. Kurallar bu yüzden **göreli** uygulanır: yalnız saldırının değiştirdiği baralarda sınanır ve kestirim zaten ihlal ediyorsa ihlalin büyümemesi yeterlidir. Böylece "saldırı yok" her zaman geçer ve ret yalnız saldırganın yaptığı değişimden doğar.

## 6.3 Ölçüm kaybı ve gözlemlenebilirlik

Kayıp kanallarda ölçüm boş (NaN) yazılır ve kullanılabilirlik maskesi 0 olur; ikisi her zaman denktir. Kalan kanallarla sistemin gözlemlenebilir olup olmadığı sayısal rank ile sınanır; gözlemlenemeyen kayıtlarda kestirim yapılmaz, kayıt saklanır ama sonraki modüllere geçmez.

## 6.4 IEEE14 S-b sonuçları (test dışı)

| Ölçüm | Değer |
|---|---|
| Sinsilik testinden geçme (C2 aileleri ve C3) | ≈ %81,5 (temiz kayıtlarla aynı) |
| Sinsilik testinden geçme (C1) | %3,4 |
| C2-R aile kabulü (3–4 RTU erişimi) | %3,6 |
| C3 aile kabulü | %97,0 |
| Gözlemlenemez oran (D1, p = 0,30 / D2, 2 RTU) | %0,40 / %0,24 |
| DoS altında yanlış alarm (D1 / D2; temiz taban %18,5) | %15,2 / %16,9 |

C2 ailelerinin geçme oranının temiz kayıtlarla aynı olması, saldırıların istatistiksel olarak görünmez olduğunu gösterir. C2-R'nin düşük kabulü beklenen bir fiziksel sonuçtur: bir baranın durumunu değiştirmek komşu baraların enjeksiyonlarını ve bağlı dal akışlarını da değiştirir; yalnız birkaç RTU'ya erişen bir saldırgan çoğu hedefi tutarlı biçimde gizleyemez.

# 7. IEEE39 genişletmesi

IEEE39'un amacı tek kritik makine sınırını aşmaktır. Fizibilite taramasında dört arıza seçildi; her birinin kararlılığı farklı bir makineye bağlıdır (makineler 30, 31, 32, 37). Ancak arıza başına etiketler yine büyük ölçüde tek değişkenlidir. Bu yüzden **birincil etiket, önceden kayıtlı bir arıza çiftinin (S\*) birleşimidir**: çiftteki arızalardan herhangi biri güvensizse nokta güvensizdir. Birincil çift, belirli kısıtlar altında en güçlü tek değişkenin ayırıcılığını en küçük yapan çift olarak, pilotun yalnız eğitim gruplarında seçilip dondurulur.

IEEE39 sözleşmesi IEEE14'te sonradan öğrenilen her dersi baştan uygular ve şu kararları içerir:

- **120 grup** (istatistiksel güç gerekçesiyle; 60 grupla öğrenilmiş DSA ile bileşik fiziksel taban çizgisi arasındaki farkı göstermek pratikte mümkün değildi). Ek 60 grubun bölme dosyası, hiçbir etiket yokken önceden kaydedildi.
- **Kritik makinelerin pilotta dondurulması:** bir arızanın kritik makinesi üretim dağılımına göre değişebildiği için, %60 baskınlık eşiğiyle pilot verisinden belirlenir.
- **Siber ayarların ölçeklenmesi:** C2-R saldırganının erişim payı IEEE14 ile aynı tutuldu (39 RTU'nun 8–11'i); D2'de 2 ya da 4 RTU kaybı ve gözlemlenemezlik eşiği vakanın yapısından, veriden önce belirlendi.
- **Bellek kuralı:** BLAS iş parçacığı 1'e sabitlendi (süreç başına bellek ayırımı 3,2 GB'tan 0,16 GB'a indi) ve süreç sayısı boş belleğe göre seçilir.

Kod sınamasında, yük basamağı olayının hiç uygulanmadığı sayısal bir kusur (zaman adımı birikiminden kaynaklanan) bulunup düzeltildi; düzeltilmiş kod bütün sınamaları geçti. Sıradaki adım pilottur.

# 8. Veri bölme ve sızıntının önlenmesi

Bölmenin birimi **gruptur** (yük seviyesi). Bir grubun bütün noktaları, gürültü kopyaları ve saldırı türevleri aynı bölmeye düşer; aksi hâlde aynı fiziksel noktanın kopyaları hem eğitimde hem testte bulunur ve model etiketi ezberleyebilir. IEEE14'te bölme:

| Bölme | Grup | Rol |
|---|---|---|
| Eğitim | 72 | Model parametreleri, taban çizgisi eşikleri |
| Doğrulama | 18 | Hiperparametre ve model seçimi |
| Kalibrasyon | 12 | Yalnız güven skoru kalibrasyonu (modellemenin sonunda) |
| Test | 18 | Ön kayıttan sonra bir kez |

Bölme her α bandında aynı oranlarla yapılır ve dosyası, hiçbir etiket yokken SHA'sıyla önceden kaydedilir. Saldırı büyüklük havuzu, χ² sınaması ve bütün durdurma kuralları yalnız test dışı kayıtlardan hesaplanır.

# 9. Doğrulama ve kalite güvencesi

Her katman için yazılı kabul testleri vardır; başlıcaları:

- **Doğruluk:** gürültüsüz ölçümde durumun geri bulunması, J'nin χ²'ye uyumu, saldırının erişim kümesi dışına çıkmaması, NaN ile maske denkliği.
- **Tekrarlanabilirlik:** seçilmiş çapaların ayrı süreçte bit düzeyinde yeniden üretilmesi; her kaydın tohumundan aynen yeniden üretilmesi.
- **Sızıntı:** özellik şemasının pozitif ve negatif sınamaları; bölmenin ebeveyn kayıtla aynı olması.
- **Arama geçerliliği:** CCT aramalarının bağımsız yordamla yeniden denetlenmesi.

Her koşudan sonra üretim kodunu kullanmayan bir **bağımsız denetim betiği** sonuçları ham kayıtlardan yeniden hesaplar, ardından bir **gate** (bağımsız gözden geçirme) sonucu onaylar. Ancak bundan sonra katman kilitlenir. Kilitten sonra bulunan bir hata eski sonucu silmez: düzeltilmiş koşu yeni bir sürüm klasörüne yazılır ve iki sonuç birlikte raporlanır.

# 10. Modelleme aşamasına geçiş

Veri kümesi şu zinciri değerlendirmek için kurulmuştur:

**temiz ölçüm → durum kestirimi → saldırı tespiti ve kanal belirleme → onarım → yeniden kestirim → kapsam kontrolü → DSA → güven skoru**

Bu zincirin her halkası ayrı bir ön kayıtlı aşamadır:

- **M1-a — temiz öğrenilmiş DSA:** kestirilen durum ve jeneratör telemetrisinden güvenlik tahmini; zorunlu karşılaştırma tek değişkenli fiziksel eşiktir (P̂_slack). Hipotez, öğrenilmiş modelin bu eşikten daha yüksek dengeli doğruluk vermesi ve yanlış güvenli oranının daha yüksek olmamasıdır. Koşu kartı, eşik seçiminin doğrulama verisinden bağımsız yapılmasını, grup düzeyinde bootstrap aralıklarını ve 30 × 5 eşit arama bütçesini önceden sabitler. Kod hazır, koşu bekliyor.
- **M1-b — saldırı tespiti ve kanal belirleme:** J ve |r_N| tabanlı klasik testlere karşı öğrenilmiş sınıflandırıcı; %5 temiz yanlış alarm çalışma noktası.
- **M1-c — onarım ve yeniden kestirim:** şüpheli kanalların ağ modeliyle onarılması ve onarımın "yapay güven" üretip üretmediğinin sınanması.
- **M2 — kapsam, güven skoru ve tek test açılışı:** N-1 noktalarıyla kapsam dışı tanıma, kalibrasyon bölmesiyle güven skoru ve bütün zincirin kilitli test bölmesinde bir kez değerlendirilmesi.

IEEE14'te tek kritik makine sınırı nedeniyle öğrenilmiş DSA'nın fiziksel eşiği geçememesi gerçek bir olasılıktır; bu sonuç olduğu gibi raporlanacaktır. IEEE39'da aynı soru birleşik etiket üzerinde sorulacaktır.

# 11. Sınırlar

- Sonuçlar IEEE14'te tek arıza ve tek kritik makine; IEEE39'da ANDES varyantı ve sabit dört arıza için geçerlidir.
- σ değerleri ve θ eşiği literatürle tutarlı çalışma varsayımlarıdır; standarttan türetilmemiştir.
- Saldırı modeli statik ve tek anlık görüntü düzeyindedir; zamana yayılan saldırılar ve iletişim ağı benzetimi kapsam dışıdır.
- IEEE39'da ölçüm gürültüsü akışlara göre yaklaşık 17 kat küçüktür; bu nedenle iki sistem arasında tespit edilebilirlik karşılaştırması yapılmaz.
- Veri kümeleri bir ön analiz içindir; gerçek SCADA/PMU ağlarına genellenebilirlik iddia edilmez.

# 12. Repo ve yeniden üretim

Repo, bütün tanımları (`on_kayit/`), üretim ve denetim kodunu (`generator/`), kanıt koşularını (`runs/`) ve kaynak arşivlerini (`kaynaklar/`) içerir. Büyük S-a/S-b kayıt dosyaları ayrı bir arşivde dağıtılır. `verify_locks.py` bütün kilitleri yeniden hesaplar; kurulum ve adım adım yeniden üretim komutları `README.md`'dedir. Ayrıntılı karar ve doğrulama günlüğü `docs/DURUM.md`'de, rehberle karşılaştırmalı ayrıntılı anlatım `VERI_URETIMI_VE_REHBER.md`'dedir.
