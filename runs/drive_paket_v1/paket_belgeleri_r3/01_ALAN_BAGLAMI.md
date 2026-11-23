---
title: "Alan bağlamı: dinamik güvenlik, durum kestirimi ve siber saldırılar"
date: "23 Kasım 2026"
lang: tr
---

# Bu belge ne anlatır?

Veri kümelerini kullanmak için güç sistemleri ya da siber güvenlik uzmanı olmak gerekmez. Bu belge, ön bilgi varsaymadan, veri kümesinin dayandığı kavramları anlatır. Her kavram önce sezgiyle, sonra tanımla verilir.

Genel kavram açıklamaları ders kitabı düzeyindedir. Veri kümesine özgü her sayı ve karar veri kartlarından ve teknik rapordan alınmıştır; kaynak kısa olarak "Veri kartı §x" biçiminde gösterilir. Hedefler ile elde edilmiş bulgular ayrı tutulmuştur.

# 1. Güç sisteminde dinamik güvenlik ve geçici hal kararlılığı

## Sezgi

Bir iletim şebekesinde birçok senkron jeneratör aynı şebekeye bağlıdır. Her jeneratörün dönen bir rotoru vardır ve rotorlar şebekede birbirine "kilitli" döner. Bu kilidin göstergesi rotor açılarıdır: normal işletmede açılar birbirinden belirli bir farkla sabit kalır.

Bir hatta kısa devre olduğunu düşünün. Jeneratör şebekeye gücünü tam veremez, ama türbin rotoru döndürmeye devam eder. Rotor hızlanır ve açı açılmaya başlar. Koruma sistemi arızayı bir süre sonra temizler. Bu süre yeterince kısaysa rotorlar yeniden kilitlenir ve sistem toparlanır. Arıza fazla sürerse rotor açıları ayrılıp gider; jeneratör senkronizmayı kaybeder ve sistem kararsız olur. Bu, bir sarkacı itmeye benzer: küçük itme sarkacı yeniden dengeye getirir, büyük itme onu aşırtır.

## Tanım

- **Geçici hal kararlılığı:** büyük bir bozucu etkiden (ör. kısa devre) sonraki ilk saniyelerde jeneratörlerin senkronizmayı koruyup korumadığı.
- **Dinamik güvenlik değerlendirmesi (DSA):** bir işletme noktasının, tanımlı bir arızaya dayanıp dayanamayacağının belirlenmesi. Statik güç akışı yalnız "bu nokta dengede mi" sorusunu yanıtlar; "arıza gelirse ne olur" sorusunu yanıtlamaz.
- **Zaman alanı benzetimi (TDS):** arızalı sistemin denklemlerinin zaman içinde çözülmesi. Veri kümesinde ANDES 2.0.0 kullanılmıştır; zaman adımı 1/120 s'dir (Veri kartı §2.1).

DSA'nın fiziksel yanıtı TDS ile kesin olarak bulunur, ama pahalıdır. Öğrenilmiş DSA modelleri bu yanıtı hızlı tahmin etmeye çalışır; veri kümesi bu modellerin eğitimi ve sınanması için üretilmiştir.

# 2. Kritik temizleme süresi (CCT) ve güvenli/güvensiz etiketi

## Sezgi

Arızanın ne kadar sürdüğü belirleyicidir. Bir işletme noktası için şu soru sorulur: arızayı en geç ne kadar sürede temizlersem sistem kararlı kalır? Bu en uzun süreye **kritik temizleme süresi (CCT)** denir. Sistem arızaya ne kadar dayanıklıysa CCT o kadar uzundur.

## Nasıl bulunur?

Veri kümesinde arıza senaryosu önceden seçilmiştir: bir dalın ucunda üç fazlı kısa devre, t = 1,0 s'de. Arıza temizlendiği anda dal açılır. CCT, [20; 500] ms aralığında ikili aramayla ve 5 ms çözünürlükle bulunur. Kararsızlık ölçütü: herhangi bir makinenin açısı eylemsizlik merkezinden $180^\circ$'den fazla ayrılırsa deneme kararsız sayılır (Veri kartı §2.2).

Çözücü bazen yakınsamaz. Başarısız bir deneme ne "kararlı" ne "kararsız" sayılır; hiçbir sınır üretmez, önceden tanımlı yeniden denemelerle tekrarlanır (Veri kartı §2.2).

## Eşik ve etiket

Etiketi bir eşik süresi $\theta$ belirler:

- $\text{CCT} \geq \theta$ ise nokta **güvenlidir** ($y^* = 1$): arıza $\theta$ süresinde temizlenirse sistem kararlı kalır.
- $\text{CCT} < \theta$ ise nokta **güvensizdir** ($y^* = 0$).
- Arama $\theta$'yı belirleyemezse etiket belirsizdir ve analize girmez.

Birincil eşik $\theta = 250$ ms, ikincil eşik $\theta_s = 200$ ms'dir. $\theta$ bir standarttan türetilmemiştir; yedek koruma ya da kesici arızası temizleme süresi mertebesinde, literatürle tutarlı bir **çalışma varsayımıdır** (Veri kartı §2.2; Teknik rapor §3.4). **Marj**, CCT $-$ $\theta$ farkıdır; sonuçları katmanlamak için saklanır, model girdisi değildir.

Etiket her zaman fiziksel işletme noktasına aittir. Saldırı ya da ölçüm kaybı yalnız operatörün gördüğü ölçümleri değiştirir; etiketi değiştirmez (Teknik rapor §1.1).

IEEE14'te etiket tek bir arıza senaryosu için hesaplanır. IEEE39'da birincil etiket, önceden kayıtlı iki arızanın birleşimidir (bkz. `03_IEEE39_VERI_KUMESI`).

# 3. SCADA ölçümleri ve WLS durum kestirimi

## Sezgi

Operatör sistemin gerçek durumunu doğrudan göremez. Trafo merkezlerindeki sensörler ve uzak terminal birimleri (RTU) gerilim, güç ve akış ölçümlerini SCADA sistemine gönderir. Ölçümler gürültülüdür ve ölçüm sayısı bilinmeyen sayısından fazladır. **Durum kestirimi**, bu fazlalıktan yararlanarak ölçümlere en iyi uyan sistem durumunu bulur; ölçüm ne kadar hassassa ona o kadar güvenir.

## Tanım

Sistem durumu $x$, bara gerilim genlikleri ile açılarıdır (referans açı çıkarılır). Ölçümler

$$z = h(x) + e, \qquad e \sim N(0, R), \quad R = \mathrm{diag}(\sigma^2)$$

modeliyle yazılır. Burada $h$ ağ denklemlerinden gelen ölçüm fonksiyonu, $\sigma$ kanal başına standart sapmadır. **Ağırlıklı en küçük kareler (WLS)** şu amaç fonksiyonunu en aza indirir:

$$J(x) = \big(z - h(x)\big)^{\top} R^{-1} \big(z - h(x)\big), \qquad \hat{x} = \arg\min_x J(x).$$

Kestirimden sonra şu nicelikler saklanır:

- **Artık:** $r = z - h(\hat{x})$. Ölçümün kestirilen durumla ne kadar çeliştiğini gösterir.
- **Normalize artık:** $r_{N,i} = r_i / \sqrt{\Omega_{ii}}$; $\Omega$ artığın kovaryans matrisidir. Böylece farklı kanallar aynı ölçekte karşılaştırılır.
- **J:** artıkların toplu ölçüsüdür; ölçümler tutarlıysa $m - n$ serbestlik dereceli $\chi^2$ dağılımına uyar ($m$ kullanılabilir ölçüm, $n$ durum bileşeni sayısıdır).

## Ölçüm modeli

IEEE14'te 92 kanal vardır: gerilim (14), bara P ve Q enjeksiyonu (13 + 13), dal akışı Pf ve Qf (gönderen uç, 20 + 20), bara 7'de sanal ölçüm (2) ve jeneratör telemetrisi Pg ve Qg (5 + 5). Kestirime 82 kanal girer (80 sensör ve 2 sanal); telemetri kestirime girmez ama DSA girdisi olarak önemlidir. Durum 27 bileşendir. **Sanal ölçümler** sensör değildir: ağdan gelen "bu baranın enjeksiyonu sıfırdır" bilgisidir. Saldırılamaz ve düşmez (Veri kartı §2.3; Teknik rapor §4.1).

IEEE39'da 229 kanal vardır; kestirime 209 kanal girer ve durum 77 bileşendir (Veri kartı IEEE39 §2.3).

| Kanal türü | $\sigma$ (pu, 100 MVA) |
|---|---|
| V | 0,01 |
| P, Pf, Pg | 0,02 |
| Q, Qf, Qg | 0,03 |
| sanal | 1e-4 |

$\sigma$ değerleri pratik kılavuz düzeyindedir, standarttan türetilmemiştir ve iki sistemde aynıdır (Veri kartı §2.3).

## Kötü veri testi

Klasik kötü veri testi iki parçalıdır: $J$, $\chi^2(0{,}99;\ \text{serbestlik derecesi})$ kritik değerinin altında kalmalı ve en büyük $|r_N|$ değeri 3'ü aşmamalıdır. Test geçilirse ölçümler kestirimle tutarlı sayılır. Verideki `stealth_pass` alanı bu sonucu taşır (Ek S-b).

Bu testin bir tuzağı vardır: kanal sayısı çoksa, temiz ölçümlerde bile en az bir kanalın $3\sigma$'yı aşma olasılığı yüksektir. IEEE14'te temiz kayıtların %18,5'i testi geçemez (82 kanal; Veri kartı §5.1.1). IEEE39'da kanal sayısı 209 olduğu için bu oran yaklaşık %40'tır (Teknik rapor §4.2); veri kartında ölçülen eski testin temiz yanlış alarmı %37,2'dir (Veri kartı IEEE39 §5.1.1). IEEE39'da kanal sayısına göre ayarlanmış ikinci bir test (`stealth_pass_cal`) tanımlanmıştır; IEEE14'te yoktur.

# 4. Yanlış veri enjeksiyonu (FDIA)

## Sezgi

Saldırgan ölçümleri rastgele bozarsa ölçümler birbiriyle çelişir, artıklar büyür ve kötü veri testi alarm verir. Akıllı bir saldırgan ağ modelini bilir ve ölçümleri, gerçekte var olmayan ama kendi içinde tutarlı bir sistem durumunun ölçümleriymiş gibi değiştirir. Çelişki oluşmaz; operatör sistemin başka bir durumda olduğuna inanır.

## Tanım

Saldırgan durum kestiriminde $c$ kadar bir kayma yaratmak ister. Bunun için ölçüm vektörüne şu saldırı vektörünü ekler:

$$a = h(\hat{x} + c) - h(\hat{x}).$$

Saldırılı ölçüm $z + a$ olur. Doğrusal yaklaşımda artık değişmez; kestirilen durum ise $\hat{x} + c$'ye kayar. Doğrusal olmayan WLS'de ve kâhin saldırgan için bu eşitlik yaklaşıktır (Veri kartı §5.3.2).

## Neden sinsi?

Artık değişmediği için $J$ ve normalize artık testi saldırıyı fark etmez. Veride sinsi saldırıların testi geçme oranı temiz kayıtlarla aynıdır (IEEE14'te $\approx$ %81,5; Teknik rapor §6.4). Sonuç: operatör yanlış bir durum görür ve DSA modeli yanlış bir güvenlik kararı verebilir. Veri kümesi, bu saldırıları ayırt edebilen tespit modellerinin eğitimi ve sınanması için kurulmuştur. Saldırı kayıtları sentetiktir ve savunma araştırması amacıyla üretilmiştir (Veri kartı §8).

## Erişim modelleri

Saldırganın hangi ölçümleri değiştirebildiği **erişim modelini** belirler:

| Aile | Erişim | Anlamı |
|---|---|---|
| C1 | tam | Sinsi olmayan kaba hata: 1–3 kanal, $\pm 10$–$20\,\sigma$. Kötü veri testine takılması beklenen referans |
| C2-F | tam | Sinsi saldırı; bütün kanallara erişim |
| C2-R | birkaç RTU | Sinsi saldırı; saldırgan yalnız birkaç RTU'ya erişir (IEEE14'te 3–4; IEEE39'da 39 RTU'nun 8–11'i) |
| C2-V | V genlikleri güvenli | Sinsi saldırı; gerilim genliği kanalları korunmuş |
| C2o | tam, kâhin | Gerçek durumu bilen saldırgan; üst sınır |
| C3 | tam | Fiziksel olarak akla yatkın bir hedef duruma götüren sinsi saldırı |

Kurgunun üç ayrıntısı: saldırı büyüklüğü $\|a/\sigma\|$ gerçek fiziksel olayların büyüklük dağılımından çekilir ("büyük sapma = saldırı" kısa yolunu kapatmak için); bir jeneratör barasının enjeksiyonu değişirse telemetrisi de tutarlı değiştirilir; sanal ölçümler korunur. Saldırının yönü ise gerçek olaylarla eşlenmez (Veri kartı §5.3.3; Teknik rapor §6.2).

Tespit hedefi, FDIA varlığıdır; veride bu `c_A` etiketidir (1 = saldırı var).

# 5. Ölçüm kaybı (DoS) ve gözlemlenebilirlik

## Sezgi

Bir kanal ya da bir RTU'nun tamamı düşerse ölçüm gelmez. Kalan ölçümler sistemin durumunu hâlâ belirleyebiliyorsa kestirim sürer, ama doğruluğu azalır. Kalan ölçümler yetmiyorsa durum benzersiz bulunamaz: bilinmeyen sayısı, bağımsız denklem sayısından fazladır.

## Tanım

- Kayıp kanalda ölçüm boş (NaN) yazılır ve kullanılabilirlik maskesi `mask_avail` 0 olur; ikisi her zaman denktir.
- Sistem **gözlemlenebilirdir** ise kalan kanallar durumu belirler. Bu, ölçüm Jacobian matrisinin sayısal rankıyla sınanır. Gözlemlenemeyen kayıtlarda kestirim yapılmaz (`se_code = unobservable`); kayıt saklanır ama sonraki modüllere geçmez.
- **Kritik kanal:** artık kovaryansı $\Omega_{ii}$ en çok $10^{-10}$ olan kanaldır; bu kanallarda $r_N = 0$ yazılır. Böyle bir kanaldaki saldırı artıkla yapısal olarak tespit edilemez (Veri kartı §5.3.5).

Veri kümesinde üç DoS ailesi vardır: D1 rastgele kanal kaybı, D2 RTU kaybı, D3 sinsi saldırı ile rastgele kanal kaybının birlikte uygulanması. D1 ve D2 salt kayıp kayıtlarıdır: saldırı yoktur ve negatif sınıfta yer alırlar (Veri kartı §2.4).

# 6. Neden üç katman?

Fiziksel yanıt pahalı (TDS), ölçüm ve saldırı türevleri ucuzdur. Bu yüzden veri kümesi katman katman kurulmuştur:

| Katman | Ne içerir? | Neden ayrı? |
|---|---|---|
| Dinamik (DSA) | İşletme noktaları ve CCT tabanlı güvenlik etiketi | Pahalı benzetim bir kez yapılır; etiket fiziksel noktaya aittir |
| Temiz statik (S-a) | Her noktadan gürültülü ölçümler ve WLS kestirimi | Etiketi değiştirmeden çoğaltılabilir; her noktadan 4 gürültü örneği alınır |
| Siber türevler (S-b) | Her temiz kayıttan 9 aile: saldırı ve ölçüm kaybı | Aynı kestirim zinciriyle yeniden işlenir; saldırının DSA kararına etkisi ayrıştırılabilir |

Bunların üzerine yeni benzetim yapmayan türev ekler gelir (graf biçimi, yerelleştirme etiketleri, denetimler; Veri kartı §2.5).

Katmanların amacı, bir DSA modelinin ne zaman yanıldığının ve bu yanılgının saldırıdan, kayıptan ya da modelin kendisinden gelip gelmediğinin ayrıştırılabilmesidir (Teknik rapor Özet). Hedeflenen zincir şudur: temiz ölçüm, durum kestirimi, saldırı tespiti ve kanal belirleme, onarım, yeniden kestirim, kapsam kontrolü, DSA, güven skoru (Teknik rapor §10). Bu zincir bir modelleme planıdır; ekip arşivlerinde zincirin hiçbir halkasının model sonucu yoktur.

# 7. TÜBİTAK 1001 İP-2 bağlamı

Veri kümeleri, TÜBİTAK 1001 İP-2 ön analizi (proje no. 126E431) için ANDES 2.0.0 ile üretilmiştir. Üç iş içindir: DSA, FDIA tespiti ve DoS altında durum kestirimi (Veri kartı §1).

Kapsam sınırları:

- Bu paket bir ön analiz veri kümesidir; proje hedeflerinin gerçekleştiğini göstermez. Kitap bölümü ve proje iş paketleri ayrı kapsamdır.
- IEEE14 ve IEEE39 kümeleri ayrıdır, birleştirilmez; sistemler arası tespit edilebilirlik karşılaştırması yapılmaz.
- Gerçek SCADA ya da PMU ağlarına genellenebilirlik iddiası yoktur; saldırı modeli statiktir ve tek anlık görüntü düzeyindedir.
- IEEE14 sonuçları tek kritik makineli sistem içindir. IEEE39'un tek kritik makine sınırını aşma hedefi tam karşılanmamıştır: kritik makineler ikidir (Veri kartı IEEE39 §1).

# Kısaltmalar

| Kısaltma | Anlamı |
|---|---|
| ANDES | Kullanılan güç sistemi benzetim aracı (2.0.0) |
| CCT | Kritik temizleme süresi |
| DoS | Ölçüm kaybı (burada kanal ya da RTU kaybı) |
| DSA | Dinamik güvenlik değerlendirmesi |
| FDIA | Yanlış veri enjeksiyonu |
| RTU | Uzak terminal birimi |
| SCADA | İzleme ve veri toplama sistemi |
| TDS | Zaman alanı benzetimi |
| WLS | Ağırlıklı en küçük kareler |

# Kaynaklar

IEEE14 ve IEEE39 veri kartları v1.2 (`VERI_KARTI_IEEE14.md`, `VERI_KARTI_IEEE39.md`); Teknik rapor (`TEKNIK_RAPOR.md`); `EK_Sb_SIBER_TUREVLER.md`. `TEKNIK_RAPOR.pdf` bayattır ve ekip belgelerine girmez; yalnız kısıtlı klasördeki depo arşivinde ham anlık görüntünün parçası olarak bulunur; markdown sürümü esastır (Paket kartı §5).
