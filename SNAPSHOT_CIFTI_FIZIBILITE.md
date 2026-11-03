# Snapshot çifti ile üç sınıflı olay ayırt edici: fizibilite

**Durum:** Fizibilite notu, 30 Ekim 2026. Bu bir karar değildir. Ölçülmüş tek kanıt §7'deki doğrusal-cebir/güç akışı analizidir; proje verisi üretilmedi.
**Bağlam:** Ekip rehberi v3.1 (`Siber Saldırı Altında SSE Tabanlı Pre-disturbance DSA`, 29 Ekim 2026) ile 30 Ekim görüşmesindeki kararlar:
- Kararlılık görevi ve etiketi rehberdeki gibi: pre-disturbance DSA, CCT ve marj.
- DoS dahil.
- Topoloji ve durum bilgisi güvenilir.
- Sinsi FDIA iki tanımla tutulur: x̂ tabanlı ana tanım, x* tabanlı ayrı alt sınıf.
- Sınıflandırıcı yapısı: snapshot çifti ile Normal/Physical/Cyber (bu notta inceleniyor).

## 1. Örnek tanımı

Bir örnek, aynı işletme hattında iki ardışık SCADA/SSE anından oluşur: **(t−1, t)**.

| Girdi | İçerik |
| --- | --- |
| Güncel snapshot | z_t, x̂_t, residual, J_t, mask_t (DoS) |
| Önceki snapshot | z_{t−1}, x̂_{t−1} (§5'teki güvenilirlik varsayımıyla) |
| Fark | Δz, Δx̂ |
| Durum bilgisi | Kesici ve jeneratör durumu, t−1 ve t (güvenilir kabul edilir) |

Δt, yani SCADA tarama aralığı (örneğin 2–10 s), ekip kararıdır (K-P1).

Ayrıca **rehber DSA etiketi** y* (CCT, marj) t anındaki gerçek işletme noktasından hesaplanır. Saldırı ve olay etiketlerinden bağımsız bir alandır.

## 2. Sınıflar

| Sınıf | Alt sınıf | Tanım | Ayırt edici bilgi |
| --- | --- | --- | --- |
| Normal | N | İki an da taban topolojide; aradaki değişim §3'teki olağan seyir modeliyle uyumlu | — |
| Physical | P-a Yük basamağı | Durum değişimi yok; olay eşiğinin üstünde ayrık yük değişimi | **Asıl zorluk.** Yalnız Δ yapısıyla tanınır |
| Physical | P-b Jeneratör çıkışı | Jeneratör durumu değişir; yeni denge §4'teki modelle hesaplanır | Durum bilgisiyle neredeyse kesin |
| Physical | P-c Hat çıkışı | Kesici durumu değişir ve doğru bildirilir; yeni topoloji | Durum bilgisiyle neredeyse kesin |
| Cyber | C-on (başlangıç) | t−1 temiz, t saldırılı | Δ yapısı + snapshot özellikleri |
| Cyber | C-pe (süregelen) | t−1 ve t ikisi de saldırılı | Δ işe yaramaz; yalnız snapshot özellikleri |
| Cyber | Aileler | Sabit sapma; x̂-sinsi; x*-sinsi; **taklit** (c = makul bir yük basamağının Δx'i); DoS | — |
| Stres | X | Physical ve Cyber aynı anda | Ana eğitimde yok |

**Notlar:**
- **DoS.** Deterministik erişilebilirlik ve gözlemlenebilirlik katmanında yakalanır. Etiket olarak Cyber/DoS alt sınıfında tutulur.
- **Durumlu olaylar.** Durum bilgisi güvenilir kabul edildiği için P-b ve P-c pratikte durumdan okunur; sonuçları ayrı raporlanmalıdır. Physical sınıfının bilimsel olarak anlamlı kısmı P-a'dır.
- **Onarıma yönlendirme.** Rehberin onarım zinciri değişmez: Cyber kararı verilen örnek onarıma gider. Saldırı var/yok çıktısı üç sınıflı çıktıdan türetilir.

## 3. Olağan seyir (Normal) modeli

Normal sınıfı yanlış kurulursa sınıflandırıcı yalnız değişimin büyüklüğünü öğrenir. Rehber de bu riske işaret ediyor (Adım 7). Gereklilikler:
- Δt içinde yük değişimi ve üretim izleme (AGC veya ekonomik yeniden dağıtım) kaynaklı bir modelden çekilir. Kaynak bulunmazsa varsayım olarak açıkça yazılır (K-P2).
- **Büyüklükler örtüşmelidir.** En büyük olağan değişimler, en küçük P-a basamakları ve en küçük saldırılar aynı büyüklük bandında bulunmalıdır.
- Olay eşiği (K-P3) ve eşiğe yakın bant ayrıca etiketlenir. Bu bandın karışıklık matrisi ayrı raporlanır.

## 4. Olay sonrası denge modeli

- **Tek slack gerçekçi değil.** ANDES güç akışında jeneratör çıkışı veya yük basamağını yalnız slack bara karşılar. Gerçekte primer frekans kontrolü ve AGC değişimi jeneratörlere paylaştırır.
- **Önerilen model:** Jeneratörlerin hız regülatörü droop katılım oranlarıyla dağıtılmış slack (vakadaki TGOV1 R değerlerinden). Jeneratör sınırları uygulanır. Yöntem ve katsayılar kaydedilir (K-P4).
- **Yeni sürekli hâl kontrolü.** Rehber, olay sonrası sürekli hâle ulaşılmasını şart koşuyor (§4.2, madde 7). Bunun için bir alt kümede olay TDS'i ile oturma kontrolü yapılır. Ulaşılamayan senaryolar gerekçe koduyla dışlanır.
- **Q sınırları.** IEEE14 vakasında PV jeneratör qmax değerleri 0,10–0,15 p.u. ve uygulanmıyor (`pv2pq=0`). Q sınırı ihlali ret nedenidir.

## 5. Önceki snapshot'ın güvenilirliği

| Seçenek | Anlamı | Sonuç |
| --- | --- | --- |
| (a) t−1 temiz | Yalnız saldırı başlangıcı (C-on) | Çift yaklaşımı en güçlü hâlinde; iyimser |
| (b) t−1 de saldırılı olabilir | C-pe dahil | Gerçekçi; süregelen saldırıda çift bilgisi kaybolur |

**Öneri:** İkisi birlikte tutulsun; sonuçlar C-on ve C-pe için ayrı raporlansın. "Önceki kayıt güvenilir" varsayımı model kartına yazılır.

## 6. Hipotezler (pilotta sınanacak)

- **H1.** Snapshot çifti, tek snapshot'a göre P-a ↔ Cyber ayrımını iyileştirir. Karşılaştırma aynı veride, aynı model ailesiyle yapılır.
- **H2.** Saldırganın erişim kümesi daraldıkça taklit saldırılarının tespiti artar (§7).
- **H3.** Olay ve saldırı büyüklüğü gürültü düzeyine yaklaştıkça bütün ayrımlar zayıflar. Eşiğe yakın bant ayrıca raporlanır.
- **H4.** Süregelen saldırıda (C-pe) çiftin katkısı kaybolur.

Bu hipotezler test edilmiş sonuç değildir.

## 7. Ölçülmüş ön analiz (30 Ekim 2026, keşif)

**Kurulum:**
- `ieee14/ieee14.json` (SHA-256 önek 2c6c792c29f0), ANDES 2.0.0.
- Tam SCADA ölçüm kümesi: m = 82 (V 14, P/Q enjeksiyon 28, from-end P/Q akış 40); n = 27; rank H = 27.
- Her kanal ölçüldüğü baranın RTU'suna atandı; akış kanalı gönderen uç barasınınkine.
- Yük basamağının durum etkisi Δx, doğrusal olmayan güç akışından alındı (tek slack). Gürültü σ olarak ANDES varsayılanları kullanıldı (V 0,01; P 0,02; Q 0,03 p.u.).
- 1 + 11 + 6 güç akışı çalıştırıldı. Betik: oturum scratchpad'indeki `pair_feas.py`.

**Sinsi saldırı uzayının boyutu:**
- Tam erişim: 27, yani her c mümkün.
- V genlik kanalları güvenilirse: 13 (yalnız açı yönleri).

**Bir yük basamağını birebir taklit etmek için gereken kanallar (gürültüsüz destek):**
- 11 yük barasının hepsinde 82 kanalın 55–56'sı, **14 RTU'nun tamamı**.
- Yalnız yerel RTU'ya ya da RTU + komşulara erişen saldırgan hiçbir barada birebir taklit yapamıyor.
- V kanalları güvenilirse de birebir taklit mümkün değil.
- Bunun nedeni, yük basamağının açıları ve slack üretimini sistem genelinde değiştirmesi.

**Gürültü düzeyinde iz (|a_i| > kσ_i olan kanal sayısı):**

| ΔP | Bara | > 1σ | > 3σ | RTU (> 1σ) |
| --- | --- | --- | --- | --- |
| 0,05 p.u. (5 MW) | 4 / 9 / 14 | 4 / 5 / 6 | 0 / 0 / 0 | 2 / 4 / 5 |
| 0,20 p.u. (20 MW) | 4 / 9 / 14 | 13 / 32 / 29 | 6 / 8 / 11 | 4 / 11 / 10 |

**Yorum:**
1. **Büyük olaylar.** Fiziksel bir yük basamağının izi küresel. Erişimi sınırlı bir saldırganın onu birebir taklit etmesi gürültüsüz modelde imkânsız. Büyük basamaklarda çok sayıda kanal ve RTU gürültünün belirgin biçimde üstünde değişiyor. Bu, H1 ve H2 için olumlu bir ön işaret.
2. **Küçük olaylar.** 5 MW'lık basamak hiçbir kanalda 3σ'yı aşmıyor. Böyle olaylar Normal'den de, birkaç kanala sınırlı bir saldırıdan da tek çiftle güçlükle ayrılır. Fark ölçümünün gürültüsü √2 kat büyük olduğu için durum daha da zorlaşıyor. Olay eşiği bu nedenle gürültü düzeyine göre seçilmelidir.

**Sınırlar:** Tek slack (§4 modeli değil), ANDES varsayılan σ değerleri, tek bir taban işletme noktası. Sonuçlar dağıtılmış slack ve gerçek σ seçimiyle yeniden hesaplanmalıdır.

## 8. Maliyet

- **Güç akışı.** Bir çift için iki güç akışı gerekir. Normal çiftlerde t−1 bir önceki çiftin t'si olabilir, yani zincirleme üretim mümkün. Bu maliyet ihmal edilebilir.
- **CCT araması.** Asıl maliyet. Yalnız t anlarında yapılır: taban noktalar ve olay sonrası noktalar. Olay sonrası noktalar DSA verisini de zenginleştirir. Nokta ve κ başına yaklaşık 8–12 TDS, IEEE14'te TDS başına yaklaşık 1 s.
- **Oturma kontrolü.** §4'teki olay TDS'i, bir alt kümede örnek başına 1 TDS ekler.
- **Türevler.** FDIA, DoS ve gürültü türevleri benzetim gerektirmez.

## 9. Bölme

- Yük seviyesi grubu (α bandı) düzeyinde yapılır.
- Aynı gruptaki bütün çiftler, olay sonrası noktalar ve türevler aynı bölmede kalır.
- Taklit saldırılarında kullanılan Δx şablonları yalnız aynı bölmedeki fiziksel olaylardan alınır.

## 10. Riskler

| Risk | Önlem |
| --- | --- |
| Sınıflandırıcının değişim büyüklüğünü öğrenmesi | §3'teki örtüşen büyüklük bandı; büyüklüğe göre katmanlı rapor |
| P-b/P-c'nin durum bilgisiyle "kolay" çözülüp genel F1'i şişirmesi | Alt sınıf bazında rapor; asıl metrik P-a ↔ Cyber |
| Tek slack nedeniyle gerçek dışı olay sonrası denge | Dağıtılmış slack (§4) |
| Süregelen saldırıda çift bilgisinin kaybolması | C-pe ayrı alt grup (H4) |
| Tam erişimli sinsi taklidin kuramsal sınırı | Ayrı rapor; genel metrikten ayrılır |
| Olay eşiğinin keyfî olması | Gürültüye bağlı, kaynaklı eşik; eşiğe yakın bant ayrı |

## 11. Ekip kararları

| No | Karar | Öneri |
| --- | --- | --- |
| K-P1 | Δt (SCADA tarama aralığı) | Kaynaklı seçilsin (2–10 s mertebesi) |
| K-P2 | Olağan yük/üretim değişim modeli ve kaynağı | Rastgele yürüyüş + AGC izleme; parametreler kaynaklı |
| K-P3 | Olay eşiği (P-a için en küçük basamak) | Gürültü düzeyine bağlı; örneğin en az bir kanalda > 3σ beklenen iz |
| K-P4 | Olay sonrası dağıtılmış slack modeli | TGOV1 droop katılımı |
| K-P5 | t−1 güvenilirlik varsayımı | (a) ve (b) birlikte, ayrı rapor |
| K-P6 | Saldırgan erişim modelleri | Tam erişim; RTU yerel; RTU + komşu; V güvenilir |
| K-P7 | Pilot boyutu | Duman testinden sonra |
