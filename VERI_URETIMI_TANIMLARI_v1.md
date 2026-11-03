# Veri Üretimi Tanımları v1 — IEEE14, SSE tabanlı saldırı sınıflandırıcı + pre-disturbance DSA

**Durum:** v1.3, 1 Kasım 2026 (v1.3 eki: 60 ek grup ve 4 gürültü örneği; §13.3). Gate: 6 tur BLOCK, 7. tur **PASS** (1 Kasım). Dondurulmuş kopya: `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md`, SHA-256 `1f5ce8d0…`, 20:39:10. Bu canlı kopya o andan sonra yalnız durum satırı ve (c) listesindeki iki ifade inceltmesiyle değişti (§13.3'ün anlamı aynı; bağlayıcı olan dondurulmuş kopyadır). v1.2: Gate turu 1: BLOCK (4 bulgu: koşu kartı kapsamı, S4 tanımı, taban çizgisi kuralı, kanıt etiketleri). Bulgular işlendi. Gate turu 2: **PASS** (1 Kasım); küçük notları işlendi. PASS yalnız tanımları kapsar. v1.1 31 Ekim'de gate-reviewer'dan (Opus) **PASS** aldı. Pilot (`runs/pilot_v1/`) v1.1 ile koşuldu. PASS yalnız tanımları kapsar; üretim kodu ve tam üretim ayrıca onay gerektirir.

**v1.2 değişiklikleri** (pilot denetimi BLOCK bulguları B1–B5 ve N1–N10'a yanıt; kullanıcı kararı 1 Kasım: IEEE14'te tek arızayla devam):

| Bulgu | Değişiklik | Yer |
|---|---|---|
| B2 | κ kümesi tek arızaya indirildi (Line_1@1). Etiketin tek makineye bağlı olması belgelenmiş sınır olarak kabul edildi. Tek değişkenli taban çizgisi zorunlu. | §1, §6.1, §6.4 |
| B1 | Güvensiz koşulu `cct_hi ≤ θ`; karşılaştırma 1 µs'ye nicemlenir | §6.3 |
| N4 | İyileştirme ikili bölme yerine θ'da tek doğrudan deneme | §6.3 |
| B3 | T7, koddan bağımsız dondurulmuş özellik şemasına karşı sınanır; negatif sınama eklendi | §10, §12 |
| B4 | T13 ve T15 ham denemeleri diske yazılır; sonuç bu dosyalardan ayrı betikle hesaplanır | §12 |
| B5 | Tam üretim iki adıma ayrıldı (dinamik adım + statik türev adımı); dinamik adım koşu kartı, pilotun yeniden kullanım kuralı, yeni kod sınaması (S1–S7) | §13, §14 |
| N2 | θ literatürünün 69 kV / 60 Hz geçerliliği; pay 25 ms | §6.3 |
| N5 | C2'de jeneratör telemetrisi tutarlılığı A8'e bağlandı | §9, §14 |
| N7 | Kayma komşusunda α da [0,9; 1,2] içinde tutulur | §5 |
| N9 | Yeniden denemeden gelen sınırların sayısı raporlanır | §12 (T14) |
| N10 | Şema rolleri kanıt etiketleriyle çakışmasın diye adlandırıldı | §10 |
| N1, N6, N8 | θ kaynaklarının arşivi, köken alanları, A1 sayımı | §13.2, §14 |
| [K] v1.3 | 60 ek grup (120 grup, 3.600 nokta), ayrı koşu; statik adımda nokta başına 4 gürültü örneği; birincil DSA analizi birleşik 120 grup | §4, §5, §6.3, §6.4, §7, §9, §11, §12, §13, §13.2, §13.3, §14 |
| [K] 1 Kasım | CCT, θ ve marj etiket dosyasında periyot (60 Hz) cinsinden; özellik şeması yasak listesine yeni adlar eklendi (şema 1.2.1) | §6.3, §10 |

**Yerine geçtiği belge:** `VERI_SOZLESMESI.md` v0.2. Fizibilite notlarındaki (`OLAY_AYIRT_EDICI_FIZIBILITE.md`, `SNAPSHOT_CIFTI_FIZIBILITE.md`) kararlar burada birleştirildi. Çelişki varsa bu belge geçerlidir.
**Esas kaynak:** Ekip rehberi "Siber Saldırı Altında SSE Tabanlı Pre-disturbance DSA" v3.1 (29.10.2026). Bu belgede kısaca "rehber" olarak anılır.

**Kanıt türü etiketleri:**

| Etiket | Anlamı |
|---|---|
| [R] | Rehber hükmü |
| [K] | Kullanıcı kararı (30 Ekim–1 Kasım oturumları) |
| [Ö] | Önerilen yöntem veya çalışma varsayımı |
| [E] | Keşif ölçümü. Tek tohum, taslak σ; kanıt değildir. |
| [S] | Ölçülmüş sonuç: önceden kayıtlı ya da çıktısı saklanan bir koşudan. Koşu yolu yanında yazılır (v1.2). |
| [A] | Açık karar |

---

## 1. Amaç ve kapsam

Tek bir veri kümesi üretilir. Küme, rehberin işlem zincirinin bütün aşamalarında kullanılır [R][K]:

SSE → ikili saldırı sınıflandırıcısı → kanal yerelleştirme → onarım → yeniden SSE → kapsam kontrolü → DSA → Tscore

**Kapsam içi:**
- IEEE14 ANDES vakası.
- Sürekli hâl snapshot'ları.
- Geçmiş fiziksel değişimler.
- Tek κ (Line_1@1) için CCT ve marj etiketleri (v1.2; §6.1).
- Gürültülü SCADA ölçümleri ve jeneratör telemetrisi.
- WLS-SSE.
- FDIA ve DoS türevleri.

**Kapsam dışı (v1):**
- DSE ve zaman serisi.
- Küçük işaret kararlılığı etiketi.
- Jeneratör çıkışı olayı (v2).
- Şönt açma.
- PowerFactory.
- Birden fazla benchmark.

Proje iş paketleri, kitap bölümü (`book chapter/`) ve önceki yayınlar ayrı kapsamdır. Bu küme onların tamamlandığını göstermez.

## 2. Varsayımlar

| # | Varsayım | Kaynak |
|---|---|---|
| V1 | Her örnek bir sürekli hâldir. Geçmiş fiziksel değişim temizlenmiş ve yeni sürekli hâle oturulmuştur. | [R §1.3, §4.2-7] |
| V2 | Topoloji ve kesici durumu güvenilirdir. Saldırılar yalnız bütünlüğü hedefler; DoS ise erişilebilirliği. | [R §4.2][K] |
| V3 | Güvenlik konusu geçici rotor açısı kararlılığıdır. κ, temizlenebilir bir kısa devredir. | [R §4.2-5, §7.3] |
| V4 | Tek slack bara kullanılır. AGC oturmuş ve frekans nominal kabul edilir. | [R §8.2][K] |
| V5 | Snapshot çifti (t−1, t) iki sürekli hâldir; Δt yoktur. t−1 güvenilirdir. Çift görünümü yalnız yan deney içindir. | [K] |
| V6 | Fiziksel olay ayrı bir sınıflandırıcı sınıfı değildir. Temiz ve saldırılı örneklerin altındaki fiziksel durumdur. | [R §2.5, §12][K] |

## 3. Model ve ortam

| Öğe | Değer |
|---|---|
| Benzetim aracı | ANDES 2.0.0; Python 3.12.10; numpy 2.3.5 (`book chapter/.venv-andes`) |
| Vaka | `ieee14/ieee14_full.xlsx`, SHA-256 `ed5a7551ca9258fba9988fc8bdf9d66842f786141d607b99f389a1b6c52bc137` [K] |
| Dinamik modeller | GENROU ×5, TGOV1 ×5, EXST1 ×1, ESST3A ×4. Hazır Fault/Toggle olayı yok. |
| Statik veri | 11 PQ yükü (toplam 223,7 MW), 4 PV (bara 2, 3, 6, 8), slack bara 1, 20 dal, şönt (bara 9, 14) |
| Vaka dosyası | Salt okunur. Bütün değişiklikler bellekte yapılır. |

## 4. İşletme noktaları (çapalar)

| Konu | Tanım | Kaynak |
|---|---|---|
| Yük seviyesi | Ortak α ∈ [0,9; 1,2], P ve Q birlikte. Bara başına bağımsız ±%5 katsayısı. | [R §8.1][K] |
| Dağılım | Her yük seviyesinde 5 dağılım; farkı slack karşılar. Örnekleme aralıkları: bara 2 ve 3 jeneratörleri için p ~ U[0,1; 0,8] pu, bara 6 ve 8 jeneratörleri için p ~ U[0,3; 0,8] pu. Alt sınır TGOV1 VMIN = 0,3 pu'dan geliyor (bara 1, 6 ve 8 türbinleri); vakadaki PV pmin 0,1 bu sınırla tutarsız. Üst sınır 0,8 pu, vakadaki PV pmax (0,5) yerine kullanılır: pmax yalnız güç akışı verisidir. 0,8 pu ise türbin VMAX'ının (bara 2, 3: 1,2; bara 6, 8: 1,05 pu) ve makine anma gücünün (100 MVA) altındadır [K]. Slack P_e, türbin VMAX'ını (1,05 pu) aşamaz; aşan dağılım reddedilip yeniden örneklenir (kullanıcı kararı, 31 Ekim). Böylece ANDES'in başlatmada VMAX'ı sessizce yükseltmesi (`allow_adjust`) hiçbir kabul edilen noktada devreye girmez. | [R §8.2][K][Ö] |
| Çapa sayısı | 120 yük seviyesi × 5 dağılım = 600 çapa: ana koşu 60 grup (300 çapa) + ek koşu 60 grup (300 çapa; v1.3, §13.3) | [Ö][K] |
| Slack sınırı | P_slack ∈ [0,5; 1,05] pu. Üst sınır slack TGOV1 VMAX'ıdır. Slack Q kaydedilir, ret ölçütü değildir. Güç akışı ölçümüne göre (PV'ler 0,5 pu'da, 31 Ekim) [E], bu pencere her α'da PV toplamını yaklaşık 0,55 pu genişliğinde bir aralığa bağlar: α 0,9'da 0,97–1,52; α 1,2'de 1,66–2,21 pu. | [Ö] |
| Q sınırları (bara 2 / 3 / 6 / 8) | Qmax 0,50 / 0,40 / 0,24 / 0,24, Qmin −0,40 / 0 / −0,06 / −0,06 pu. Kaynak: UW PSTCA IEEE 14-bara test sistemi, MATPOWER `case14` jeneratör verisiyle aynı. Vaka dosyasındaki değerlerin (Qmax 0,15 / 0,15 / 0,10 / 0,10; Qmin −0,40 / −0,10 / −0,06 / −0,06) yerine bellekte kullanılır; bu geçersiz kılma kayda yazılır (`q_limit_source`). | [K] |
| Q politikası | Sınırı aşan PV, PQ'ya geçer (`PV.pv2pq=1`). Nokta yalnız V ∉ [0,94; 1,06] pu ise ya da slack sınırı aşılırsa reddedilir. Q sınırı yalnız arıza öncesi sürekli hâlde uygulanır; dinamik modelde aşırı uyarma sınırlayıcısı (OEL) yoktur. [E, A1] α 1,1–1,3'te güç akışı yakınsadı ve Q sınırları sağlandı; 300 rastgele noktanın 296'sı kabul edildi, 4'ü eski slack sınırı nedeniyle reddedildi. Bu sayıların çıktı dosyası saklanmadı. Pilotta ayrı raporlanmadı; tam üretim raporunda verilir (A1). | [K] |
| Hat yüklenmesi | Rehber hat yüklenmesi denetimi istiyor [R §8.2]. Vakada `rate_a = 0` olduğu için bu denetim yapılamaz; dal akışları kaydedilir. | [Ö] |
| Geçerlilik sırası | (1) Güç akışı yakınsar → (2) sınırlar sağlanır → (3) dinamik başlatma; TGOV1'de ANDES sınırlayıcı ayarlaması (`allow_adjust`) devreye girerse nokta reddedilir; tespit, başlatmadan sonra TGOV1 VMAX/VMIN değerlerinin vakadaki değerlerle karşılaştırılmasıyla yapılır (uyarı metnine güvenilmez). Diğer modellerdeki (ESST3A, EXST1) sınır değişiklikleri aynı karşılaştırmayla bulunur ve `limiter_warnings` alanına yazılır; oranları §12.1'de izlenir → (4) 5 s arızasız benzetimde max\|δ(t)−δ(0)\| < 0,1° ve max\|ω−1\| < 1e-4 [Ö]. Başarısız nokta gerekçe koduyla ayrılır; "kararsız" etiketi almaz. Sapma değerleri kayda yazılır. | [R §7.2] |

[E] Mini taramadaki bir gerilmiş dağılım, 4. adımı geçemedi: arızasız benzetimde δ 762°'ye çıktı. Kontrolün gerekliliğini gösteriyor.

[E, A1] PQ'ya geçen 4 rastgele noktanın 2'si de arızasız benzetimde kararsız çıktı. Aynı noktalar geçiş kapatıldığında da kararsız; yani neden Q politikası değil, işletme noktasının kendisi. Bu kontrol 60 rastgele noktada ölçüldü (eski örnekleme aralıklarıyla) [E]:
- Yalnız 17 nokta geçti.
- Kalan 43 noktanın hepsinde en az bir türbin VMIN sınırının altına inmiş: bara 1, 6 veya 8'de p < 0,3 pu.
- VMIN sınırının altına inen her nokta kaldı (43/43).
- Yalnız VMAX'ı aşan 12 noktanın hepsi geçti. Bunun nedeni, ANDES'in başlatmada VMAX'ı başlangıç mekanik gücüne yükseltmesi (`allow_adjust`). Bu noktalar vaka modeliyle değil, değiştirilmiş bir modelle simüle edilmiş oldu. Bu yüzden slack VMAX artık ret ölçütü.

Mekanizma şöyle: TGOV1, mekanik gücü 0,3 pu'nun altına indiremiyor. Bu yüzden başlangıçta güç dengesi bozuluyor ve bütün rotorlar birlikte kayıyor. Bu bir kararlılık sorunu değil, örnekleme ile vaka sınırları arasındaki tutarsızlık. Mini taramadaki "batı yüksek" noktası da (bara 3, 6, 8 jeneratörleri 0,1 pu'da) aynı nedenle düşmüştü.

Önlem: Yukarıdaki dağılım aralıkları uygulandı. Yeni aralıklarla arızasız benzetim pilotta 198/198 geçti [S, `runs/pilot_v1/`].

## 5. Fiziksel olaylar

Fiziksel olaylar işletme noktasının geçmişidir, bozucu değildir. Her olay, çapadan türetilen bir komşu noktadır. Kayıtta `parent_id` ile köken bağı tutulur [R §4.2-7][Ö].

| Olay | Tanım | Ayrık senaryo | Rolü | G |
|---|---|---|---|---|
| Değişimsiz | Aynı nokta, yeni gürültü | — | Normal | 1 |
| Kayma | α ×U[0,98; 1,02], bara ×U[0,99; 1,01], PV +N(0; 0,01); sonuç α ∈ [0,9; 1,2] ya da dağılım aralıklarının (§4) dışına düşerse yeniden örneklenir; slack sınırı da uygulanır. v1.2: α sınırı açıkça eklendi; pilotta 3 kayma komşusu α > 1,2 idi (N7). | Sürekli | Normal; gürültü bandı | 1 |
| Yük basamağı | 11 yük barası × {2, 5, 10, 20} MW × ±. Q sabit güç faktörüyle değişir. Azalış ≤ %80, artış ≤ %100 bara yükü. | 88 | Zor negatif; aynı topoloji | 1 |
| N-1 dal çıkışı | 20 dal − 8–7 (ada oluşturur) | 19 | Yeni topoloji; kapsam testi | 0 |

**Çapa başına komşular [Ö]:** 1 kayma + 3 yük basamağı + 1 N-1.
- Yük basamakları büyüklük bantlarına göre dengelenir, ve yalnız o noktada uygulanabilir olanlardan seçilir.
- Çapa başına 6 nokta; toplam yaklaşık 3.600 nokta (G = 1: 3.000; G = 0: 600). Ana ve ek koşunun her biri ≈ 1.800 nokta.

**Ayrık kataloğun uygulanabilirliği [E]:**

| Olay | Tabanda | Ortalama |
|---|---|---|
| Yük basamağı | 58/88 | 57 |
| N-1 | 16/19 | 15,9 |

Bu sayılar eski Q politikasıyla ölçüldü. Yeni politikayla sayım tam üretim raporunda verilir (A1).

**Dağılım değişimi:** Ayrı bir olay değildir. Aynı yükteki dağılım örnekleri bu rolü üstlenir [Ö].

**Oturma doğrulaması:** Büyük olaylardan (20 MW, büyük N-1) küçük bir alt küme seçilir. Ebeveyn noktadan olay TDS'iyle oturma doğrulanır ve `settling_verified` alanı doldurulur. Doğrulanmayan kayıtlarda bu alan false kalır [Ö].

**Oturma ölçütü (v1.2, A10; işlemsel tanım) [Ö]:**
- **Alt küme:** 10 adet 20 MW yük basamağı (tohumla rastgele) ve ‖Δh/σ‖'si en büyük 10 N-1. Hepsi arızasız benzetimi geçmiş komşular arasından seçilir.
- **Benzetim:** Ebeveyn noktadan başlar, olay t = 1 s'de uygulanır, benzetim 20 s sürer.
  - N-1: dal açılır.
  - Yük basamağı: TDS'de yük sabit empedanstır (ANDES varsayılanı). Bu yüzden basamak, Req ve Xeq'e ΔP/v0² ve ΔQ/v0² eklenerek uygulanır.
- **Oturdu sayılır:** çıkış 0, yörünge sonlu, ve son 2 s'de COI'ye göre açılar < 0,1° ve ω < 1e-4 pu değişir.
- **Sınır:** Benzetimde AGC yoktur; frekans regülatör eğimiyle yeni bir değere oturur. Bu yüzden ulaşılan nokta, komşunun (AGC varsayımlı, V4) güç akışı çözümüyle aynı değildir. Ölçüt yalnız yeni bir sürekli hâle ulaşıldığını sınar; ω sapması raporlanır.
- **Mekanizma sınaması [S, 1 Kasım; 4 geliştirme TDS'i]:** pilot g14_d0 noktasında olaysız kontrol düz kaldı. +20 MW frekansı %0,18 düşürdü, −20 MW %0,21 yükseltti; dördü de oturdu.

**Olay büyüklüğü:** Sınıf ekseni değildir, katmanlama değişkenidir. `event_mw` ve `event_rel` alanları saklanır [Ö].

[E] Ayırt edilebilirlik eşiği: taslak σ ile ≥10 MW, σ/2 ile ≥5 MW. 2 MW gürültünün altında kalıyor.

## 6. κ kümesi ve DSA etiketi

### 6.1 Olası arıza: tek κ [K, 1 Kasım]

**v1.2 kararı:** Tam üretimde tek arıza kullanılır.

| κ | Arıza (dal @ arızalı bara) | Taban CCT [E] |
|---|---|---|
| κ1 | Line_1 (1–2) @ 1 | 219–224 ms |

**Gerekçe:**
- Rehber ilk deney için "tek benchmark, tek sürekli hâl üretim yöntemi, tek arıza yeri, belirli temizleme/açma düzeni" önerir. Şartı hem güvenli hem güvensiz örnek bulunmasıdır [R §6]. "Tek topoloji ve tek olay senaryosunda τ, κ sabit konfigürasyon olabilir" [R §10].
- Pilotta (150 nokta, θ = 250 ms) sistem etiketi 150 noktanın 150'sinde κ1 etiketine eşitti [S, `runs/pilot_v1/labels.json`]. Öteki dört κ hiçbir noktada sistem etiketini belirlemedi.
- κ taraması (`KAPPA_TARAMASI.md`, 12 aday) yalnız bara 1'e bitişik üç arızayı uygun buldu [S, `runs/kappa_screen_v1/selection.json`]. Bara 3 ve 7 arızalarında 250 ms'de güvensiz örnek yok. Bara 6 arızalarında 150 noktada en çok 1 güvensiz örnek var (Line_19@6, %0,7).
- κ1, θ = 250 ms'de %26,7 güvensiz ve %100 belirli etiket verir [S, `runs/pilot_v1/b2_stats.json`]. Rehber şartını sağlar.

**Pilottaki eski κ'lar (v1.1, yalnız pilot kaydı):** κ2 1–2 @ 2, κ3 2–4 @ 2, κ4 4–5 @ 5, κ5 4–7 @ 4 (transformatör dalı). Pilot kayıtlarında kalırlar. Tam üretimde hesaplanmazlar.

**Sonraki aşamalar için adaylar (v1.2'de yok):**
- Line_2 (1–5) @ 1: θ'da %16 güvensiz (κ taraması, xf = 0,01). Eski "yedek aday" budur. Tarama yalnız 250 ms'de denedi ve orada çözücü hatası olmadı. v1.1'deki hata daha uzun temizleme sürelerindeydi; bu yüzden çözüldüğü söylenemez.
- İkinci test sistemi IEEE39 (`IEEE39_FIZIBILITE.md`, v2 FİZİBİL). Genelleme aşamasına saklanır.

**Tek κ'nın şemaya etkisi:** Sistem düzeyi alanlar (`y_star_sys`, `M_min` ve bayrakları) κ1 alanlarıyla özdeştir. Şema ve kod uyumu için tutulur. `kappa_id` sabittir; model kartında sabit olduğu yazılır [R §10].

**Arıza tanımı:**
- Üç fazlı kısa devre, t_f = 1,0 s [Ö].
- xf = 0,01 pu, rf = 0 [Ö]. Neden: xf = 1e-4 temizleme anında çözücü hatası verdi. Karar olarak kaydedildi; pilotta değişmez.
- Temizleme anında (t_f + t_cl) arıza kalkar ve dal açılır.

**Tutarlılık kuralı:** κ'nın dalı, noktada zaten açık olan N-1 dalı olamaz. Temizlemeden sonra ağ bağlı kalmalıdır. Aksi hâlde kayıt `kappa_incompatible` alır.

### 6.2 CCT araması [R §7.4–7.5][Ö]

| Ayar | Değer |
|---|---|
| Arama | İkili arama, [20; 500] ms, tolerans 5 ms [Ö]. CCT ≥ 500 ms ise `above_range` alır ve alt sınır olarak saklanır; θ ≤ 250 ms için sınıf yine belirlidir. |
| Adım | h = 1/120 s. [E, A3] 1/480 s ile karşılaştırıldı: 8 aramada CCT aralıkları birebir aynı. |
| Hata yeniden denemesi | Çözücü hatasında sırasıyla (1) h = 1/480 s, (2) h = 1/120 s ile hat açmayı 1 ms geciktirme denenir. Gecikme κ'yı az da olsa değiştirdiği için (dal, arıza kalktıktan sonra 1 ms daha bağlı kalır) her denemede `trip_delay_ms` kaydedilir. Her deneme kayda yazılır; sessiz yeniden deneme yoktur. |
| Başarısız deneme | Yeniden denemelerden sonra da başarısız olan deneme **hiçbir yönde sınır üretmez** [R §7.4]. Arama, başarısız noktayı üst uç sayarak (sınır olarak kaydetmeden) alt yarıda sürer: sonraki deneme (cct_lo + t_fail)/2. Kararlı bir deneme elde edilirse arama normal sürer. |
| Kararlılık ölçütü | Benzetim t_f + t_cl + 5 s'ye kadar sürer; ölçüt bütün koşu boyunca uygulanır: max\|δ_i − δ_COI\| > 180° (COI eylemsizlikle ağırlıklı) [Ö]. Açı 180°'yi çözücü hatasından **önce** aşmışsa deneme kararsızdır (hataya kadarki yörünge geçerli) ve `unstable_then_fail` bayrağı alır; bu denemeler T15 bağımsız denetimine öncelikle girer. |
| ANDES ölçütü | `TDS.criteria = 0` (kapalı) |
| Durum kodları | `ok`: başarılı denemelerden ≤ 5 ms'lik aralık elde edildi (arada başarısız deneme olduysa `had_fail = true`). `below_range`: 20 ms kararsız. `above_range`: 500 ms kararlı. `fail_partial`: aralık kapanmadı ama başarılı denemelerden en az bir sınır var (örneğin 500 ms başarısız ve altında kararsız deneme yok → yalnız `cct_lo`, alt sınır olarak sansürlü). `fail_none`: hiç sınır yok (örneğin 20 ms başarısız). |

**Çözücü hatası hiçbir zaman ne "kararsız" ne "kararlı" sayılmaz.** `cct_lo` yalnız başarıyla tamamlanmış kararlı bir denemeden, `cct_hi` yalnız kararsız bir denemeden gelir. `unstable_then_fail` denemesi başarılı bir "kararsız" sonuç sayılır ve `cct_hi` üretebilir. Bütün denemeler (`tc`, sonuç, max açı, h, gecikme) `cct_probes` alanında saklanır.

**Tek geçiş denetimi [R §7.4]:** İkili arama tek kararlı→kararsız geçişi varsayar. Bu varsayım T15 ile sınanır (§12).

Not: Keşif betiği `cct_scan.py` (ön tarama) başarısız denemeyi sınır olarak kaydediyordu (örneğin 600 ms'de başarısız olan bir aday "kararlı" alt sınırı aldı). §6.1'deki κ değerleri bu kayıtlara dayanmıyor; `mini_scan.py` ve `a3_step.py` doğru. Üretim kodu yukarıdaki kuralla yazılır.

[E, A2] Hata oranı taramalarda yaklaşık 1/4 arama (mini taramada geçerli 20 aramanın 4'ü). Hatalar hep arızanın kaldırıldığı anda oluşuyor. Gerilim çok düşükken (0,04–0,05 pu) uzun süren arızalarda görülüyor: temizleme süresi ≥ 0,33 s ve CCT'nin üstünde.

Yeniden deneme etkisi:
- h = 1/480 s bir vakayı düzeltti.
- 1 ms gecikme bir vakayı düzeltti.
- 3 vaka çözülmedi.

Bu yeniden deneme sonuçlarının (`a2_diag.py`, `a2b.py`) çıktı dosyası saklanmadı. Pilotta `cct_probes` ile ölçüldü; tam üretimde T14 ile raporlanır.

Kök nedenin, temizleme anındaki cebirsel yeniden başlatma olduğunu düşünüyorum; ESST3A NaN uyarısı da buna eşlik ediyor. Bu henüz kanıtlanmadı [A].

### 6.3 Etiketler (eşik seçeneği A) [K]

**Eşik θ:**
- Bütün κ için ortaktır.
- Aday aralık 200–250 ms (yedek koruma mertebesi). Kaynak (1 Kasım, literatür bulgusu):
  - Normal (birincil) temizleme: Avrupa RfG gerekçe (18) "en yaygın arıza temizleme süresi 150 ms" (ENTSO-E 2017, s. 9'da aktarılır; RfG metninin kendisi okunmadı). Türkiye Elektrik Şebeke Yönetmeliği (RG 28.05.2014/29013, Md. 18(6)): 400 ve 154 kV hatlarda azami arıza giderme süresi 140 ms (röle + kesici açma + teleiletişim). Güncel konsolide metinde (mevzuat.gov.tr, 29.12.2025 tarihli değişikliklere kadar) Md. 18(6) değişmemiş.
  - TSO güvenlik payı uygulamaları (ENTSO-E 2017): sabit +50 ms ve t_kritik − t_150ms > yaklaşık 30 ms (s. 5); hesap doğruluğu 5–10 ms (s. 4).
  - Kesici arızası / yedek koruma: ortak uygulama yok (ENTSO-E 2017, s. 4). Kesici arızasında jeneratörler "200 ms'den uzun" kısa devreye maruz kalabilir (s. 12; nitel ifade). SEL teknik yazısı (Atienza ve Moxley, "Improving Breaker Failure Clearing Times", 2009; s. 3–4, Tablo I): geleneksel şema için hesaplanmış örnekte en büyük kesici arızası temizleme süresi 13,47 periyot (≈ 225 ms, 60 Hz); hızlı kesici ve röleyle "9 periyota kadar" (≈ 150 ms) inebilir. Bu bir hesap örneği ve alt sınırdır; saha dağılımı ya da "tipik" değer değildir. Norm değildir, ikincil kaynak.
  - Kaynak dosyaları, URL, erişim tarihi ve SHA-256: `KAYNAK_KAYDI.md`, `kaynaklar/theta/` (A12, 1 Kasım).
  - Sonuç: aralığın alt ucu (200 ms) "normal temizleme + 50 ms pay" yorumuna, üst ucu (250 ms) "gecikmeli (kesici arızası/yedek) temizleme + 25 ms pay" yorumuna (225 ms'ye göre) karşılık gelir. Belgedeki anlam yedek koruma olduğu için literatür 250 ms ile tutarlıdır. 330 ms gibi bir değeri desteklemez.
  - Kaynak: ENTSO-E RG-CE SPD, "Determining generator fault clearing time for the synchronous zone of Continental Europe", v1.0, 3 Şubat 2017.
  - **Geçerlilik notu (N2):**
    - Vaka 60 Hz'dir. SEL'in 60 Hz değerleri doğrudan uyar. ENTSO-E 150 ms ve Türk yönetmeliğindeki 140 ms değerleri 50 Hz şebekelerden gelir.
    - κ1 dalı 69 kV'tur (vaka `Bus.Vn`). Türk yönetmeliğindeki 140 ms 400 ve 154 kV hatlar içindir. Daha düşük gerilimde temizleme süreleri genellikle uzundur.
    - Bu yüzden θ, literatürle tutarlı bir çalışma varsayımıdır [Ö]; bir standarttan türetilmiş değildir.
- **Seçim kuralı (v1.1'de önceden kayıtlı, pilotta uygulandı):** Aday ızgara {200, …, 250} ms. Pilot eğitim verisinde azınlık payı 0,5'e en yakın değer seçildi: θ = 250 ms. Kullanıcı kararıyla donduruldu (A5). v1.2 θ'yı değiştirmez.

**κ başına etiketler (rehber yönüyle: 1 = güvenli, 0 = güvensiz [R §2.1, §5.1, §18.1]):**
- Sınıf (y*_κ):
  - 1 (güvenli), cct_lo ≥ θ ise
  - 0 (güvensiz), cct_hi ≤ θ ise (v1.2, B1)
  - `undetermined`, cct_lo < θ < cct_hi ise ya da gereken sınır yoksa (`fail_*`)
- **Karşılaştırma (B1):** Süreler 1 µs'ye nicemlenerek karşılaştırılır: `round(t · 1e6)`. Gerekçe: θ'da tam temizlenen ve kararsız çıkan bir deneme, θ'da temizlemenin güvensiz olduğunu gösterir. v1.1'deki `cct_hi < θ` kuralı bu kaydı belirsiz bırakıyordu. Pilotta θ_s = 200 ms etiketinde 1 sistem etiketi bu yüzden belirsiz kaldı. Ana 250 ms etiketini etkilemedi, çünkü ikili arama kafesi (0,02 + 0,00375·m s) 0,25 s'ye denk gelmez; 0,20 s ise bir kafes noktasıdır [S, `runs/pilot_v1/`].
- Marj: M_κ = CCT_κ − θ.
- **Kayıt birimi (kullanıcı kararı [K], 1 Kasım):** Veri kümesindeki CCT, θ ve marj alanları **periyot** (cycle) cinsinden yazılır: t[cyc] = t[s] × 60 (vaka 60 Hz). θ = 15 periyot (250 ms), θ_s = 12 periyot (200 ms), arama toleransı 0,3 periyot (5 ms), sınıra yakın eşiği 1,2 periyot (20 ms). Arama ve benzetim saniye cinsinden yürür; ham arama günlüğü (`s4_cct.jsonl`, `cct_probes`) benzetim saatinde saniyedir. Bu belgedeki ms değerleri periyot karşılıklarıyla aynıdır; eşikler ve kurallar değişmez.
  - `ok`: CCT olarak [cct_lo, cct_hi] orta noktası.
  - `above_range`: M_κ = cct_lo − θ, alt sınırdır (`margin_censored = lower`).
  - `below_range`: M_κ = cct_hi − θ, üst sınırdır (`margin_censored = upper`).
  - `fail_partial`: tek sınır varsa o sınırdan aynı biçimde sansürlü. İki sınır varsa (aralık 5 ms'ye kapanmadan arama başarısız denemeyle bittiyse) `ok` gibi orta nokta kullanılır ve `margin_censored = interval` yazılır. `fail_none`: M_κ tanımsız (NaN).
- Sınıra yakın bayrağı: |M_κ| < 20 ms = 1,2 periyot [Ö].

**Sistem düzeyi:**
- y*_sys = 0 (güvensiz), herhangi bir κ'da y*_κ = 0 ise; y*_sys = 1 (güvenli), bütün κ'larda y*_κ = 1 ise; aksi hâlde `undetermined`.
- M_min = min_κ M_κ, M_κ'sı tanımlı κ'lar üzerinden. Katkı veren κ sansürlüyse `M_min_censored`, bir κ'nın M_κ'sı tanımsızsa (`fail_none`) `M_min_partial` işaretlenir.

**Belirsiz etiketler (v1.2, N4) [Ö]:**
- İyileştirme geçişi: aralığı θ'yı içeren (cct_lo < θ < cct_hi) her arama için tam θ'da tek doğrudan deneme yapılır.
  - Deneme kararlıysa cct_lo = θ olur ve etiket 1 olur.
  - Deneme kararsızsa cct_hi = θ olur ve etiket 0 olur.
  - Başarısızsa §6.2 yeniden deneme sırası uygulanır. Yine başarısızsa sınır üretmez; etiket `undetermined` kalır ve `had_fail = true` olur.
- Sıra: önce θ = 250 ms, sonra θ_s = 200 ms. İki deneme de aynı `cct_lo`/`cct_hi` çiftini günceller.
- Tek yönlü (sansürlü) kayıtlar iyileştirilmez. `above_range` kayıtlarının sınıfı θ ≤ 250 ms için zaten belirlidir. Tek sınırlı `fail_partial` ve `fail_none` kayıtları sınır θ'yı belirlemiyorsa `undetermined` kalır.
- v1.1'deki 1 ms'lik ikili bölmenin yerine geçer. Etiketi tek denemeyle ve kesin verir.
- `ok` durumunun 5 ms aralık tanımı (T12) iyileştirilmemiş arama için geçerlidir. İyileştirilen aramada aralık θ'nın bir yanında kapanır ve denenen θ değerleri liste olarak kaydedilir: etiket dosyasında `refined_at_theta_cyc` (periyot), ham iyileştirme günlüğünde `refined_at_theta` (saniye). Marj, son aralığın orta noktasından hesaplanır. Böylece marjın işareti etiketle tutarlı kalır.
- Hâlâ belirsiz kalan kayıtlar silinmez, `undetermined` olarak tutulur. Sayıları bölme bazında raporlanır. Tscore yalnız belirli kayıtlarda hesaplanır ve belirsiz sayısıyla birlikte verilir.

**Duyarlılık etiketi θ_s = 200 ms [K, 1 Kasım]:**
- Anlamı: "normal temizleme + 50 ms pay" yorumu (literatür, yukarıda).
- Ana etiketle aynı kurallarla hesaplanır: κ etiketi, sistem etiketi, marjlar, sansür bayrakları ve iyileştirme geçişi. İyileştirme, 200 ms'yi içeren aramalar için 200 ms'de ayrıca yapılır.
- Alanlar: `theta_s_cyc`, `y_star_200`, `margin_200_cyc`, `y_star_sys_200`, `M_min_200_cyc` (rol: etiket, ikincil; birim periyot).
- Ana etiket θ = 250 ms'dir; birincil sonuçlar yalnız ondan raporlanır. 200 ms için aynı ardışık düzen (aynı bölme, aynı hiperparametre arama kuralı, aynı kalibrasyon) baştan uygulanır. Sonuç önceden kaydedilmiş ikincil analiz olarak ayrı raporlanır; iki eşik arasında sonuca bakarak seçim yapılmaz.

**Kurallar:**
- CCT ve eşik veriye gömülmez. Sınıf her zaman saklanan sınırlardan türetilir.
- Etiket gerçek fiziksel noktadan hesaplanır. Saldırılı kestirimden yeniden benzetim yapılmaz [R §11].
- CCT, DSA modeline hiçbir zaman girdi olarak verilmez [R §10].
- κ başına eşik (seçenek B): tek κ ile (v1.2) anlamını yitirdi, kullanılmaz.

**Kapsam (G):**
- G = 1: taban topoloji noktaları.
- G = 0: N-1 noktaları; gerekçe `topology_out_of_scope`.
- DSA eğitimine yalnız G = 1 kayıtlar girer.
- N-1 noktalarından koşu başına 50 noktalık bir alt kümede (ana + ek: 100) κ1 CCT'si hesaplanır; kapsam testi deneyi içindir [Ö]. Line_1 açık olan N-1 noktası `kappa_incompatible` alır ve alt kümeye alınmaz. Alt küme, her bölmeden grup sayısıyla orantılı çekilir; her N-1 noktası çapasının bölmesinde kalır.

[E] Mini taramada CCT işletme noktasıyla güçlü biçimde değişiyor. α = 1,2'de bütün κ'larda CCT 31–211 ms, α = 1,0'da 219–600 ms. Bu yüzden α'nın 1,2'ye genişletilmesi iki sınıf için gerekli. Uyarı: α 1,1 ve 1,2 noktaları eski politikayla hesaplandı (`pv2pq = 0`, Q sınırı aşılmış; α 1,2 noktasında slack 1,29 pu, yani VMAX aşılmış). Yeni politikayla güvensiz sınıf pilotta oluştu: κ1'de %26,7 [S, `runs/pilot_v1/`].

### 6.4 Bilinen sınır: tek kritik makine (B2) [S][Ö][K]

**Ölçülmüş sonuç [S]:** κ1 etiketi, bara 1 (slack) jeneratörünün yüklenmesiyle neredeyse belirlenir.
- Pilotta κ1 CCT'si ile slack P arasında Spearman ρ = −0,960 (`ok` aramalar, n = 144).
- Slack P tek başına etiketi AUC 0,992 ile ayırır. En iyi tek eşik (≈ 0,77 pu) %97,3 doğruluk verir.
- Kaynak: `runs/pilot_v1/b2_stats.json` (`generator/b2_stats.py`; v1.2 etiket kuralı, θ = 250 ms).
- κ taramasında κ1 için Qg1 0,9925, Pg1 0,9923 (`runs/kappa_screen_v1/selection.json`).
- Hangi makinenin senkronizmayı kaybettiği IEEE14 denemelerinde kaydedilmedi. Kod v1.2 bunu kaydeder (en büyük COI sapmalı makine, `crit_gen`; S1).

**Fiziksel neden (yorum) [Ö]:** Vaka verisine dayanır; karşı-olgusal bir benzetim yapılmadı.
- Beş makinenin anma gücü (100 MVA) ve xd′'sü (0,6) aynıdır.
- Bara 1 makinesi hem en düşük ataletli (M = 8; ötekiler 10–13) hem en yüklüdür (slack P 1,05 pu'ya kadar; ötekiler ≤ 0,8 pu).

**Kabul [K, 1 Kasım]:** Sınır düzeltilmez, açıkça belgelenir. Vaka parametreleri, istenen etiket davranışını elde etmek için değiştirilmez.

**Rapor kuralları (bu veriyi kullanan her DSA sonucu için):**
1. **Taban çizgisi zorunlu.** Öğrenilmiş DSA, önceden sabitlenmiş bir eşik kuralıyla birlikte raporlanır:
   - **Değişken:** P̂_1, SSE'nin bara 1 aktif enjeksiyon kestirimi. Bara 1'de yük yoktur; bu değer G1 üretimidir. P, Q yerine pilot sonrası, fiziksel gerekçeyle seçildi (hızlandırıcı güç); ayırıcılıkları eşittir (0,9923 / 0,9925). Bu yüzden seçim veriye bakılarak yapılmış sayılmaz.
   - **Yön:** P̂_1 ≥ t ise güvensiz.
   - **Eşik t:** Yalnız eğitim bölmesinde, temiz kayıtlarda, dengeli doğruluğu en büyük yapan değer. Eşitlikte küçük t seçilir (daha temkinli).
   - **Karşılaştırma:** Öğrenilmiş DSA ile aynı kilitli test bölmesinde, temiz ve her saldırı ailesi için ayrı. Metrikler: dengeli doğruluk, yanlış güvenli oranı (y* = 0, ŷ = 1) ve yanlış güvensiz oranı.
   - **Geçme tanımı:** Temiz test bölmesinde dengeli doğruluğu daha yüksek ve yanlış güvenli oranı daha yüksek değil. Birincil analiz birleşik 120 grubun test bölmesindedir (18 grup; §13.3; yedek: §13.3(c)); farklar iki koşuyu kapsayan grup bootstrap güven aralıklarıyla verilir. Geçmiyorsa bu açıkça yazılır.
   - Telemetriden gelen P_G1 ile aynı kural ikincil taban çizgisi olarak raporlanır.
2. **Saldırı etkisi katmanlanır.** DSA kararını değiştiren saldırılar, G1 kanal kümesine dokunup dokunmadıklarına göre (supp(a) ∩ G1 ≠ ∅) ayrı raporlanır. Her katmanın paydası (saldırı sayısı) verilir. G1 kanal kümesi: bara 1 P ve Q enjeksiyonu, Line_1 ve Line_2 dal akışları (P, Q), G1 telemetrisi (P, Q) ve V1.
3. **İddia sınırı.** Sonuçlar "tek kritik makineli IEEE14 vakası" için geçerlidir. Çok makineli kararlılık sınırına genelleme iddia edilmez. Bu genelleme IEEE39 aşamasına bırakılır.

## 7. Ölçüm modeli

| Grup | Kanallar | σ (taslak) [A] | Saldırılabilir |
|---|---|---|---|
| Bara gerilimi | V, 14 bara | 0,01 pu | Evet (V-güvenli erişim modelinde hayır) |
| Enjeksiyon | P, Q; bara 7 dışındaki 13 bara × 2 | 0,02 / 0,03 pu | Evet |
| Dal akışı | P, Q; gönderen uç, 20 × 2 | 0,02 / 0,03 pu | Evet |
| Sanal ölçüm | Bara 7 P = Q = 0 | 1e-4 | Hayır |
| Jeneratör telemetrisi | P_gen, Q_gen; slack + PV, 5 × 2 | 0,02 / 0,03 pu | Evet |

**WLS seti:** 82 kanal = 14 V + 26 enjeksiyon + 40 dal akışı + 2 bara 7 sanal ölçümü. Durum boyutu n = 27, rank 27 [E].

**Jeneratör telemetrisi [K]:**
- SSE dışında ayrı bir gruptur. SSE artığıyla doğrulanmaz.
- Enjeksiyonla tutarlılık yalnız bara 8 ve slack'te (bara 1, yük yok) sınanabilir.
- Karma baralardaki (2, 3, 6) yük ve üretim belirsizliğini çözer.

[E] Telemetri eklenince karma bara tür doğruluğu 0,19'dan 0,98–1,00'e çıktı (≥10 MW).

**Ölçüm üretimi:**
- z_clean = h(x*) + v, v ~ N(0, σ²).
- Her nokta için 4 bağımsız gürültü örneği alınır (v1.3; v1.2'de 2).
- Gürültüsüz h(x*) ayrı bir alanda saklanır (yalnız kâhin) [R §8.3, §13.5].

**h(x) doğrulaması:** h(x) ANDES hat denklemleriyle yazılmıştır. Her noktada ANDES güç akışı enjeksiyonlarıyla uyumu 1e-5'in altında olmalıdır [E: sağlandı].

## 8. SSE

| Konu | Tanım |
|---|---|
| Yöntem | WLS Gauss-Newton |
| Başlangıç | Düz başlangıç (V = 1, θ = 0). Gerçek durumdan başlatılmaz [R §9]. |
| Farklı ilk tahminler | [R §9 madde 3] Doğrulama alt kümesinde (pilotta 200 kayıt, temiz ve saldırılı) düz başlangıca ek olarak 2 bozulmuş başlangıç denenir: V ~ U[0,95; 1,05], θ ~ U[−0,1; 0,1] rad. Kestirimler arasındaki en büyük fark raporlanır (T16). Üretimde yalnız düz başlangıç kullanılır. [Ö] |
| Referans açı | Durum vektöründen çıkarılır |
| Yakınsama | max\|Δx\| < 1e-6, en çok 20 iterasyon [Ö] |
| Çıktılar | x̂, r, r_N (Ω_ii ≈ 0 olan kanal hariç), J, iterasyon sayısı, yakınsama kodu |
| Yakınsamama | Ayrı kodlanır; sınıflandırıcı ve DSA akışına girmez [R §12.1] |
| DoS | Mevcut kanallarla gözlemlenebilirlik sınanır; gözlemlenemiyorsa kestirim üretilmez |

[E] Düz başlangıçta yaklaşık 5.000 SSE çalıştı, yakınsamama 0.

## 9. Siber türevler

Her temiz kaydın eşleniği üretilir: z_atk = z_clean + a, ve erişim kümesi A dışında a = 0 [R §11].

**Saldırı aileleri:**

| Kod | Aile | Tanım |
|---|---|---|
| C1 | Sabit ofset | 1–3 kanal, ±10–20σ [Ö]; ailenin kendisi [R §11] |
| C2 | Sinsi FDIA, x̂ tabanlı (ana) | a = h(x̂ + c) − h(x̂) [K] |
| C2o | Sinsi FDIA, x* tabanlı | a = h(x* + c) − h(x*); kâhin üst sınırı [K] |
| C3 | Sinsi FDIA, akla yatkın hedef durum | Hedef durum işletme zarfının içinde kalır: yükler ≥ 0 ve aralıkta, jeneratörler sınır içinde [A] |
| D1 | DoS: rastgele kanal kaybı | NaN + `mask_avail` [K] |
| D2 | DoS: tüm RTU kaybı | NaN + `mask_avail` [K] |
| D3 | FDIA + DoS | — [K] |

**Sinsi saldırıların kurgusu (C2, C2o, C3):**
- Hedef 1–3 bara seçilir.
- Bara 7 sanal ölçümü Newton düzeltmesiyle tam korunur.
- Saldırı büyüklüğü ‖a/σ‖, fiziksel değişimlerin ‖Δh/σ‖ dağılımından örneklenir; böylece büyüklükler örtüşür [R §12].
- Sinsilik varsayılmaz. Artık testinden geçip geçmediği sınanır ve `stealth_pass` olarak kaydedilir [R §11].

**Erişim modelleri [K]:**
- Tam erişim.
- 3–4 rastgele RTU. Saldırı mümkün değilse `feasible = 0` kaydedilir.
- V genlikleri güvenli.

**Jeneratör telemetrisi:** Erişim kümesine dahil edilebilir.

**Telemetri tutarlılığı (N5, v1.2) [A8]:**
- Pilottaki C2 ve C2o, h(x) kanallarını değiştirir; jeneratör telemetrisini değiştirmez.
- Bara 1 ve bara 8'de yük yoktur. Bu yüzden bu baralardaki enjeksiyonu değiştiren bir saldırı, telemetriyle çelişen bir kayıt üretir.
- §6.4 nedeniyle bu durum en çok G1 için önemlidir: DSA kararını değiştirmenin en kısa yolu G1 kestirimidir.
- Telemetrinin saldırıyla tutarlı biçimde birlikte değiştirilip değiştirilmeyeceği A8 ile birlikte kararlaştırılır. Karar C2, C2o ve C3 için aynı uygulanır.

**Maskeler:** Erişim, gerçek saldırı ve onarım maskeleri ayrı tutulur [R §12.1]. Onarım maskesi yöntem çıktısıdır.

**Saldırının fiziksel olaylarla ilişkisi:** Saldırılar her fiziksel olay türünün üstüne bindirilir. Böylece olay türü saldırı için kısa yol olamaz [K].

[E] Yalnız C1 ve rastgele yönlü C2 sınandı:
- C1: AUC ≈ 1,00.
- C2: artık tabanlı yöntemlerde AUC 0,50. MLP'nin ≈ 0,78'lik sonucu büyük ölçüde mantıksız hedef durumdan geliyor. Bu yüzden C3 gerekli.

**Kayıt sayısı (tahmin, v1.3):** ≈ 3.600 nokta × 4 gürültü × (1 temiz + yaklaşık 5 saldırı + 3 DoS) ≈ 130.000 kayıt. Temiz kayıt 14.400; DSA için G = 1 temiz kayıt 12.000 (3.000 nokta × 4). Gürültü kopyaları yeni etiket bilgisi eklemez; DSA için bağımsız örnek sayısı 3.000 noktadır. Hiçbiri yeni dinamik benzetim gerektirmez.

## 10. Kayıt şeması

Her alanın bir rolü vardır [R §3.2, §8.4]:
- **özellik:** çevrimiçi yöntemlere verilebilir.
- **etiket**
- **meta:** köken, bölme, raporlama.
- **kâhin:** yalnız etiket üretimi ve değerlendirme.

v1.2 (N10): Roller, köşeli parantezli kanıt etiketleriyle ([K], [E], [Ö]) karışmasın diye adlarıyla yazılır.

Özellik listesi bir **izin listesidir**: özellik rolü olmayan hiçbir alan model girdisi olamaz (T7).

**Dondurulmuş özellik şeması (B3, v1.2):**
- İzin listesi, üretim kodundan bağımsız olarak elle yazılmış bir dosyada tutulur: `feature_schema.json`.
- Dosya bu bölümdeki özellik rollü alanların adlarını ve boyutlarını içerir. Ayrıca elle yazılmış bir yasak ad listesi içerir: bu bölümdeki bütün kâhin, meta ve etiket alanları. SHA-256'sı koşu kartına yazılır.
- Kod bu dosyayı okur; kendi rol tablosundan izin listesi türetmez.

**Kimlikler (meta):**
- `record_id`, `op_id`, `anchor_id`, `group_id` (= `load_id`), `parent_id`
- `load_id`, `dispatch_id`, `noise_id`, `attack_id`, `split`
- Bölme anahtarı yalnız `group_id`'dir (= `load_id`); `anchor_id` bölme anahtarı değildir.

**Köken (meta):**
- `case_sha`, `generator_version` (üretim kodu dosyalarının, sabit sırayla birleştirilmiş içeriğinin SHA-256'sı; pilotta `gen_core.py` + `pilot.py`), `seed`, `split_sha`, `feature_schema_sha`, `q_limit_source`

**Fiziksel gerçek değerler (kâhin):**
- `alpha`, `load_jitter[11]`, `dispatch[4]`, `slack_pq`, `pf_flags` (PV→PQ geçen birimler, Vmin, Vmax)
- `event_type`, `event_bus|branch`, `event_mw`, `event_rel`, `balance_model`

Bunlar katmanlama ve raporlama için okunabilir, ama model girdisi olamaz. Gerçek `dispatch` DSA'ya verilirse saldırı yolu atlanır.

**Geçerlilik (meta):**
- `settling_verified`, `validity_code`, `flat_dev_delta`, `flat_dev_omega`, `limiter_warnings`

**Bağlam (özellik):**
- `topology_id`: rehber varsayımıyla güvenilir topoloji bilgisi [R §4.2].
- `kappa_id`: değerlendirilen olası arıza; DSA modeli ŷ = Fψ(q, τ, κ) biçimindedir [R §3.2, §10].

**Kapsam (etiket):** `G`, `G_reason`

**DSA (κ başına) (etiket):**
- Etiket dosyasında (birim periyot, `unit` alanı): `cct_lo_cyc`, `cct_hi_cyc`, `cct_status`, `had_fail`, `refined_at_theta_cyc`, `margin_cyc`, `margin_censored`, `y_star`, `near_flag`
- `theta_cyc`, `M_min_cyc`, `M_min_censored`, `M_min_partial`, `y_star_sys`
- İkincil (θ_s = 12 periyot, §6.3): `theta_s_cyc`, `y_star_200`, `margin_200_cyc`, `y_star_sys_200`, `M_min_200_cyc`
- Ham günlüklerde (saniye, benzetim saati; `s4_cct.jsonl` arama, `s5_refine.jsonl` iyileştirme): `cct_lo`, `cct_hi`, `refined_at_theta`, `cct_probes` (her deneme: tc, sonuç, max açı, `crit_gen`, h, `trip_delay_ms`, `unstable_then_fail`)

**Ölçüm (özellik):**
- `z` (SCADA + jeneratör telemetrisi), `sigma`, `mask_avail`, `channel_meta` (konum, yön, birim, saldırılabilirlik)

**SSE (özellik):**
- `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`

**Siber:**
- (etiket) `c_A`, `mask_true`
- (meta) `attack_family`, `access_model`, `feasible`, `stealth_pass`, `mask_access`

**Kâhin alanları (kâhin) [R §3.2]:**
- `x_true`, `h_true`, `z_clean`, `a`

## 11. Bölme

**Grup:** Yük seviyesi (`load_id`). Bir grup, o yük seviyesindeki 5 dağılımı (çapayı) ve bunlardan türeyen her şeyi (komşular, gürültü örnekleri, saldırı ve DoS türevleri) içerir. Neden: aynı yükteki dağılımlar birbirinin "dağılım değişimi" komşusudur (§5); rehber yakın dağılımlarda grubun genişletilmesini istiyor [R §8.4]. Türevler oluşturulmadan önce grup düzeyinde bölünür [R §3.3, §11].

**Oranlar:** Eğitim / doğrulama / kalibrasyon / test = 60 / 15 / 10 / 15, yani 60 grubun 36 / 9 / 6 / 9'u. α katmanlı örneklenir: üç bandın ([0,9; 1,0), [1,0; 1,1), [1,1; 1,2]) her birinde 20 yük seviyesi, band içinde tekdüze. Bölme ataması da band başına 12 / 3 / 2 / 3 gruptur. v1.3: ek koşu aynı kuralla 60 grup daha ekler (§13.3). Birleşik bölme 120 grup: 72 / 18 / 12 / 18; bant başına 40 grup, 24 / 6 / 4 / 6. Birincil DSA analizi bu birleşik bölmeyi kullanır (yedek: §13.3(c)).

**Önceden atama:** 60 grubun bölmesi pilottan önce kayıtlı bir tohumla belirlenir ve `split_assignment.json` olarak saklanır (SHA-256 kayda geçer). Pilot ve tam üretim bu atamayı devralır; sonradan değiştirilmez. v1.3: ek 60 grup ayrı bir önceden kayıtlı dosyayla eklenir (§13.3); ana atama değişmez.

**Pilot:** Yalnız eğitim bölmesine atanmış 6 grup (her α bandından 2) = 30 çapa. Böylece θ seçimi test, doğrulama ve kalibrasyon verisini hiç görmez. v1.2: Pilot kayıtları tam üretime katılmaz. Pilot grupları yeni kodla yeniden üretilir (§13.2).

**Sınıra yakın ek örnekleme:** Yalnız eğitim verisinde yapılır. Test verisi doğal dağılımda kalır [Ö].

**Dağılım dışı (OOD) havuzu:**
- N-1 noktaları (G = 0) kapsam testi için kullanılır.
- B9'daki "en yüksek yük bandı OOD olsun" önerisi düşürüldü, çünkü güvensiz sınıf o bantta oluşuyor [Ö].

## 12. Kabul testleri

| # | Test |
|---|---|
| T1 | h(x*) ile ANDES PF enjeksiyon uyumu < 1e-5 |
| T2 | Gürültüsüz ölçümle düz başlangıçlı SSE, x*'ı 1e-6 içinde bulur |
| T3 | Temiz J dağılımı χ²(m − n) ile uyumlu (KS testi, α = 0,01) |
| T4 | Bütün saldırılarda supp(a) ⊆ A; sanal ölçümde a = 0 |
| T5 | `stealth_pass` oranı aile ve erişim modeline göre raporlanır |
| T6 | DoS'ta NaN ile `mask_avail` tutarlı; gözlemlenemeyen kayıtta kestirim yok |
| T7 | (v1.2, B3) Dışa aktarılan model girdi matrisinin sütun adları `feature_schema.json` ile birebir aynıdır. Hiçbir kâhin, meta veya etiket alanı adı sütunlarda geçmez. **Negatif sınamalar:** (a) girdi matrisine bir kâhin alanı (`alpha`) eklenmiş kopya ve (b) `feature_schema.json`'un izin listesine yasak bir ad eklenmiş kopya üzerinde T7 başarısız olmalıdır. Olmazsa T7 geçersiz sayılır. Yasak ad listesi koddan değil `feature_schema.json`'dan okunur. T7 yalnız adları sınar. Doğrudan içerik sınaması: saldırılı kayıtlarda `z = z_clean + a` (erişilebilir kanallarda) ve gürültülü kayıtlarda `x_hat ≠ x_true`. |
| T8 | Hiçbir `group_id` (`load_id`) birden fazla bölmede yok; bölmeler `split_assignment.json` (ana, 0–59) ve `on_kayit/split_assignment_ext.json` (ek, 60–119) ile birebir aynı |
| T9 | DSA eğitiminde yalnız G = 1 |
| T10 | Her `cct_lo` başarıyla tamamlanmış kararlı bir denemeden, her `cct_hi` kararsız bir denemeden (`unstable_then_fail` dahil) geliyor; 180°'yi aşmadan başarısız olan hiçbir deneme sınır üretmemiş (iki yönlü, `cct_probes` üzerinden) |
| T11 | Her noktada arızasız benzetim geçilmiş; TGOV1 sınırlayıcı ayarlaması yok |
| T12 | cct_lo < cct_hi ve aralık ≤ 5 ms (ok durumunda) |
| T13 | Aynı tohumla (§13.1) yeniden üretim aynı. **T13a (dinamik adım):** 5 rastgele çapada işletme noktası ve h(x*) bit düzeyinde; 1 çapanın κ1 araması `cct_probes` düzeyinde (≈ 10 TDS). **T13b (statik adım):** aynı 5 çapada gürültülü ölçüm, SSE ve saldırı türevleri bit düzeyinde (TDS gerektirmez). (v1.2, B4) Yeniden üretilen kayıtlar `t13_repro.jsonl`'a yazılır. Sonuç bu dosyadan ayrı bir denetim betiğiyle hesaplanır. |
| T14 | Sınıf oranı, belirsiz oranı ve çözücü hata oranı bölme bazında raporlanır. (v1.2, N9) Ayrıca yeniden deneme (h = 1/480 ya da 1 ms gecikme) ile elde edilen `cct_lo`/`cct_hi` sınırlarının sayısı ve bunlardan belirlenen etiket sayısı raporlanır. |
| T15 | Tek geçiş ve bağımsız denetim [R §7.4]: rastgele 20 `ok` arama + bütün `unstable_then_fail` aramaları için 4 bağımsız benzetim: cct_lo − 10 ms, cct_hi + 10 ms ve [cct_hi; 500] ms içinden rastgele 2 süre. Beklenen: ilki kararlı, diğerleri kararsız (`unstable_then_fail` kararsız sayılır). Başarısız denetim denemesi tutarsızlık sayılmaz; raporlanır ve bir kez yeni rastgele süreyle değiştirilir. Geçerli sayılmak için en az 15 aramanın 4 denetimi de başarılı olmalıdır. (v1.2, B4) Her denetim denemesi (arama anahtarı, süre, sonuç, en büyük açı, h, gecikme) `t15_probes.jsonl`'a yazılır. Tutarsızlık sayısı bu dosyadan ayrı bir denetim betiğiyle hesaplanır. |
| T16 | SSE farklı ilk tahminler [R §9]: doğrulama alt kümesinde 3 başlangıcın kestirimleri arasındaki en büyük fark < 1e-4 (yakınsayan koşularda) |

### 12.1 Pilot geçme ölçütleri [Ö]

Pilot, aşağıdakilerin hepsi sağlanırsa geçer. Biri sağlanmazsa tam üretime geçilmez; bulgu kullanıcıya götürülür.

| Ölçüt | Eşik |
|---|---|
| T1–T16 | Pilotta uygulanabilenlerin hepsi geçer. T5 ve T14 rapordur. Pilotta uygulanamaz: T6 (DoS türevleri pilot dışında), T9 (eğitim yok). T7 pilot biçimi: dışa aktarılan özellik şeması yalnız özellik rollü alanları içerir. (Bu tablo v1.1 pilotu içindir; tam üretim ölçütleri §13.2'dedir.) |
| Arızasız benzetim geçme oranı (güç akışı kabul edilen noktalarda) | ≥ %90 |
| Çözücü hatası nedeniyle `fail_none` veya θ'yı belirleyemeyen `fail_partial` κ araması | ≤ %5 |
| İyileştirme geçişinden sonra `undetermined` sistem etiketi | ≤ %5 |
| Seçilen θ'da sistem etiketinde azınlık sınıf payı | ≥ %15 |
| κ başına iki sınıfın da bulunması | Rapor; bir κ'da hiç güvensiz örnek yoksa not edilir ve κ kümesi kullanıcıyla yeniden değerlendirilir |
| T15 tutarsızlık sayısı | 0 |
| TGOV1 dışındaki sınırlayıcı değişikliği (`limiter_warnings` dolu nokta oranı) | ≤ %5; aşarsa kullanıcıya götürülür (modeli değiştirdiği için) |
| Dağılım yayılımı | Rapor: α bandı başına PV toplamı ve her PV'nin dağılımı (düşük α'da alt sınırlara yığılma beklenir) |

## 13. Çalıştırma kapısı ve maliyet

[E] Ölçülmüş süre (ön tarama `wall` kayıtları): süreç başına TDS koşusu, model yüklemesi dahil 5,5–6,9 s; 6 paralel süreçle etkin süre ≈ 0,9–1,15 s/TDS. Model her koşuda yeniden yükleniyor; bu bir optimizasyon fırsatı.

| Adım | Koşu (tahmin) | Süre (tahmin) | Onay |
|---|---|---|---|
| Üretim kodunun sınanması (v1.1; 1 çapa × 5 κ) | 84 TDS (ölçülmüş) | 2,6 dk | Yapıldı (31 Ekim) |
| Pilot (v1.1; 150 G = 1 nokta × 5 κ) | 5.631 TDS (ölçülmüş) | 76 dk | Yapıldı (1 Kasım) |
| Kod sınaması v1.2 (§13.2) | 193 TDS (ölçülmüş) | 6,6 dk | Yapıldı (1 Kasım) |
| Tam üretim v1.2, dinamik adım (§13.2; 1.500 G = 1 nokta + 50 N-1, tek κ) | ≈ 16.500 TDS | ≈ 3,7–4 saat | Verildi (1 Kasım) |
| Ek koşu v1.3, dinamik adım (§13.3; 60 ek grup) + kuru çalıştırma + 1 gruplu duman | ≈ 16.500 + 280 TDS | ≈ 4 saat | Gerekir |
| Statik türev adımı (§13.2; ölçüm, SSE, saldırı ve DoS türevleri) | 0 TDS | — | Gerekir |

[S, `runs/pilot_v1/report.json`, `s4_cct.jsonl`] Ölçülmüş hız: 0,81 s/TDS, 6 süreç (5.631 TDS / 4.569 s). κ1 araması ortalama 9,0 TDS sürdü (150 arama). v1.2 kestirimi pilot oranlarına dayanır:
- 1.550 arama × 9 ≈ 14.000 TDS;
- arızasız benzetim ≈ 1.980 (pilotta 180 nokta için 198 aday);
- T15 ≈ 4 × (20 + 93) ≈ 450 (pilotta κ1 aramalarının 9/150'si `unstable_then_fail`);
- iyileştirme ≈ 21 (pilotta κ1'in 2/150 araması, 250 ms'de);
- A10 oturma doğrulaması ≈ 20, T13 ≈ 10 TDS.

Kestirim doğrulanmadı.

**Pilotun kapsamı (v1.1):** İşletme noktaları, arızasız benzetim, CCT ve etiketler, temiz ölçümler ve SSE, C1 / C2 / C2o türevleri. C3 ve DoS türevleri A8 ve A9 kapandıktan sonra üretilir; dinamik benzetim gerektirmezler.

### 13.1 Koşu kartı (pilot) [ML_EXPERIMENT_CONTRACT §6]

| Alan | Değer |
|---|---|
| Amaç | §12.1 ölçütlerini sınamak ve θ'yı seçmek |
| Veri | 6 eğitim grubu (30 çapa), `split_assignment.json` |
| Ana tohum | 20261031. Alt tohumlar `numpy.random.SeedSequence(20261031).spawn` ile grup ve aşama başına türetilir; her kayıtta `seed` saklanır. |
| Kod | Üretim betiği henüz yazılmadı. Pilot öncesi SHA-256'sı kayda geçer (`generator_version`); 1 çapalık sınamada uygulanabilen testlere karşı denetlenir. Bu çapa, güvensiz sınıfın yeni dağılım kurallarıyla hâlâ oluştuğunu erken görmek için yüksek yükte seçilir. |
| Ortam | §3; ANDES 2.0.0, Python 3.12.10, numpy 2.3.5; vaka SHA-256 §3 |
| Donanım | AMD Ryzen 9 7940HS (16 mantıksal çekirdek), 15 GB bellek, Windows 11; 6 paralel süreç |
| Çıktı kökü | `ip2_faz0_sse_fdia_dos/runs/pilot_v1/`; koşu öncesi var olmamalı ya da boş olmalı |
| Durdurma koşulu | İlk 100 κ aramasından sonra (`fail_none` + aralığı θ ızgarasıyla [200; 250] ms kesişen `fail_partial`) oranı > %15 ya da arızasız benzetim geçme oranı < %70 ise koşu durdurulur ve rapor edilir. θ'ya bağlı değildir. |
| Bütçe | ≤ 9.000 TDS; aşılacaksa durup onay istenir |
| Sorumlu | Onay: Kemal Aygül (kullanıcı). Yürütme: kök ajan. Pilot raporu tam üretim onayından önce gate-reviewer tarafından bağımsız denetlenir [ML_EXPERIMENT_CONTRACT §7]. |
| Başarı ölçütü | §12.1 |

Kurallar:
- Dolu bir sonuç klasörünün üstüne yazılmaz.
- Başarısız koşular sessizce yeniden denenmez.
- Doğrulanmamış bir koşu başarılı sayılmaz.

### 13.2 v1.2: kod sınaması ve tam üretim koşu kartı (B5) [ML_EXPERIMENT_CONTRACT §6]

**Pilotun yeniden kullanımı:**
- Pilot kayıtları (`runs/pilot_v1/`, kod `415c1fb5…`, 5 κ) tam üretime **katılmaz**. Geliştirme kanıtı olarak saklanır.
- 6 pilot grubu tam üretimde yeni kodla, aynı ana tohumla yeniden üretilir.
- Böylece ana koşunun bütün kayıtları tek kod sürümünden gelir. Bu kural v1.1'deki "pilot kayıtları tam üretime katılır" hükmünün yerine geçer (§11 güncellendi). v1.3: ek koşu `full.py`'nin `--ext` kipli sürümüyle koşar; birleşik veri iki `generator_version` taşır. `gen_core.py` ikisinde de aynıdır (SHA `2dae1641…`, sürücüde zorunlu denetim); yalnız `full.py` farklıdır (§13.3).

**Kod sınaması v1.2 (≈ 200 TDS, onay gerekir):** Çıktı kökü `runs/codetest_v12/` (koşudan önce yok ya da boş). Tohum 20261031 (çapa ve komşular), S4 seçimi için 20261102. Bütçe ≤ 300 TDS.

| # | Sınama | Beklenen |
|---|---|---|
| S1 | v1.1 kod sınamasının yüksek yük çapası: 6 nokta (çapa + 5 komşu), arızasız benzetim, κ1 araması, iyileştirme, `crit_gen` kaydı | T1–T4, T8, T10–T12, T16 geçer; her kararsız denemede `crit_gen` dolu; ≈ 60 TDS |
| S2 | Etiket birim sınaması (TDS yok): `cct_hi = θ` → 0; `cct_lo = θ` → 1; `cct_lo < θ < cct_hi` → belirsiz; 1 µs nicemleme | Hepsi doğru |
| S3 | Pilot etiketlerinin yeni kuralla yeniden türetilmesi (TDS yok): κ1, θ = 250 ve 200 ms | 250 ms: 40/150 güvensiz, pilot κ1 etiketiyle 0 fark. 200 ms: 25/150 güvensiz, 0 belirsiz. Ön hesap: kök ajan ve gate-reviewer, 1 Kasım, pilot dosyalarından [S]. Sınama üretim koduyla yineler. |
| S4 | Gerileme: pilotun 10 noktasında κ1 araması yeni kodla. Nokta tanımları `runs/pilot_v1/s2.json` ve `s3.json`'dan okunur (yeniden örneklenmez; N7 değişikliği tohum akışını kaydırır). Seçim tohum 20261102 ile yapılır ve kaydedilir. En az 1 `had_fail` ve en az 1 `unstable_then_fail` κ1 araması seçime zorunlu alınır. | Yalnız arama aşaması denemeleri (iyileştirme denemeleri hariç) `s4_cct.jsonl` ile pilot kaydındaki bütün alanlarda (`crit_gen` hariç) birebir aynı; ≈ 90 TDS |
| S5 | T7 pozitif ve negatif sınama (§12) | Pozitif geçer, negatif başarısız olur |
| S6 | T13 ve T15 ham dosyaları (`t13_repro.jsonl`, `t15_probes.jsonl`) yazılır; ayrı denetim betiği sonuçları dosyalardan yeniden hesaplar | Kodun bildirdiği sonuçla aynı; ≈ 30 TDS |
| S7 | Kayma komşusunda α ∈ [0,9; 1,2] (N7); pilot tohumuyla 300 çapalık örnekleme (TDS yok) | α ihlali 0 |

**Tam üretim koşu kartı:**

| Alan | Değer |
|---|---|
| Amaç | Dinamik adım: 300 çapa, ≈ 1.800 nokta, arızasız benzetim, κ1 CCT'si, etiketler (θ ve θ_s), gürültüsüz h(x*), A10 oturma doğrulaması (20 olay). Ölçüm gürültüsü, SSE, saldırı ve DoS türevleri bu adımda üretilmez (statik türev adımı, aşağıda). |
| Ön koşullar | Kod sınaması v1.2 geçti; A12 kapandı; bu tanımlar gate PASS aldı; kullanıcı onayı. |
| Tekrar | Tek üretim (her nokta bir kez); gürültü örnekleri (4, v1.3) statik adımda |
| Veri | 60 grubun hepsi. Bölme `split_assignment.json`, SHA-256 `d7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f`. Kod başlangıçta bu SHA'yı doğrular; uyuşmazsa durur. |
| Ana tohum | 20261031 (pilotla aynı; §13.1 türetme kuralı) |
| Kod | Kod sınaması v1.2'yi geçen sürüm. SHA-256 koşudan önce kayda geçer. |
| Köken (N6) | Her kayıtta `generator_version`, `case_sha`, `seed`, `split_sha`, `feature_schema_sha`, `q_limit_source`. Koşu klasöründe ortam dökümü (`pip freeze`, Python ve ANDES sürümü) ve donanım. |
| Ortam ve donanım | §3 ve §13.1 ile aynı; 6 süreç; bellek sınırı 12 GB (aşılırsa süreç sayısı düşürülür, kayda yazılır) |
| Çıktı kökü | `ip2_faz0_sse_fdia_dos/runs/full_v1/`. Koşudan önce var olmamalı ya da boş olmalı. |
| Sürdürme | Koşu anahtar bazında kaldığı yerden sürer; yinelenen anahtar yazılmaz. Her kesinti ve sürdürme, nedeni ve zamanıyla `run_log.jsonl`'a yazılır. Kesinti sessizce yeniden başlatılmaz; sürdürme için kullanıcıya bilgi verilir. |
| Durdurma koşulu | İlk 200 aramadan sonra `fail_none` + θ'yı belirleyemeyen `fail_partial` oranı > %5 ya da arızasız benzetim geçme oranı < %80 ise durur ve rapor edilir |
| Bütçe | ≤ 20.000 TDS; aşılacaksa durup onay istenir. Not (v1.3 denetimi): Ana koşuda süreç sayısı ve bütçe koda gömülüdür. Bellek ya da bütçe durdurmasında sürdürme sürüm değişikliği gerektirir; bu durumda kullanıcı karar verir. Ölçülmüş risk düşük: bellek ≈ 1,3 GB, kestirim 16.434 TDS. |
| Başarı ölçütleri | T1, T8, T10–T12, T13a, T14, T15 geçer (T2–T7, T13b, T16 statik adımın, T9 eğitimin konusudur). Arızasız benzetim ≥ %90; belirsiz etiket ≤ %5; T15 tutarsızlık 0; sınırlayıcı değişikliği ≤ %5. θ = 250 ms'de eğitim bölmesinde azınlık payı < %15 ise kullanıcıya götürülür; θ ve kurallar test bölmesi sayılarına bakılarak değiştirilmez. |
| Rapor | Bölme bazında sınıf oranı, belirsiz sayısı, T14 sayıları, güç akışı kabul oranı ve olay uygulanabilirlik sayımı (A1), `crit_gen` dağılımı, §6.4 tek değişkenli ayırıcılık (yalnız eğitim bölmesinde) |
| Sorumlu | Onay: Kemal Aygül (kullanıcı). Yürütme: kök ajan. Rapor, kullanıma açılmadan önce gate-reviewer tarafından bağımsız denetlenir. |

**Statik türev adımı (TDS yok; ayrı onay):**
- Girdi: dinamik adımın noktaları ve h(x*).
- Üretir: gürültülü ölçümler (4 örnek, v1.3), SSE, C1, C2, C2o, C3 ve D1–D3 türevleri.
- Ön koşullar: A6 (σ), A8 (C3 ve telemetri tutarlılığı; C2 ve C2o'yu da etkiler), A9 (DoS) kapanmış olmalı.
- Başarı ölçütleri: T2–T7, T8, T13b ve T16 geçer; T5 rapordur.
- Çıktı kökü ve koşu kartı, A6/A8/A9 kapandığında bu belgeye eklenir.
- v1.3: ana ve ek koşunun noktaları birlikte işlenir (3.600 nokta).

### 13.3 v1.3: ek 60 grup (genişletme) koşu kartı [K, 1 Kasım]

**Neden:** 60 grupla test bölmesi 9 grup ve yaklaşık 60 güvensiz örnek içerir. DSA yanlış güvenli oranının güven aralığı geniştir (yanlış güvenli oranı %5 iken binom %95 güven aralığı ≈ ±5,5 puan; grup kümelenmesi öncesi). Gruplar arası değişim de büyüktür (pilot: grup başına 1–11/25 güvensiz). Kullanıcı kararı: ana koşu (`full_v1`) bittikten sonra 60 ek grup ayrı bir koşuyla üretilir. Ana koşunun grupları ve bölmesi değişmez.

| Alan | Değer |
|---|---|
| Gruplar | 60 ek yük seviyesi. Kimlik 60–119. `split_assignment()` aynı kurallarla, tohum **20261103**: bant başına 20 grup; 12/3/2/3 bölme. Önceden kayıtlı dosya `on_kayit/split_assignment_ext.json`, SHA-256 `a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5`. Kod başlangıçta yeniden üretip bu SHA'yı doğrular. SHA, Windows metin kipinin CRLF satır sonlarıyla üretilmiştir (ana `SPLIT_SHA` de öyle). Ön kayıt zamanı 1 Kasım 19:39:12. O anda ana koşu yalnız güç akışı adaylarına ulaşmıştı; hiçbir CCT değeri ya da etiket yoktu (gate-reviewer doğruladı). |
| Birleşik bölme | 120 grup: 72 / 18 / 12 / 18 (bant başına 24 / 6 / 4 / 6). Ana ve ek gruplar ayrık kimliklidir; T8 birleşik küme üzerinde de uygulanır. |
| Nokta düzeyi tohumlar | Ana koşuyla aynı kural: ana tohum 20261031; anahtarlar `(1, gid, 1)` (dağılım) ve `(1, gid, 10 + dispatch_id)` (komşular). Grup kimlikleri farklı olduğu için akışlar ayrıktır. Gate-reviewer sayımı: 1.080 nokta düzeyi ve 8 koşu düzeyi anahtar, toplam 1.088 ayrı durum. |
| Koşu düzeyi seçimler | Ana koşu anahtarları 8 (N-1 CCT alt kümesi), 9 (A10), 5 (T13), 6 (T15); ek koşuda 108, 109, 105, 106. Böylece aynı akış iki kez kullanılmaz. |
| Kapsam | Ana koşunun dinamik adımıyla aynı: 300 çapa, ≈ 1.800 nokta, κ1 CCT'si, θ/θ_s etiketleri, A10 (20 olay), T13a, T15; ek 50 N-1 CCT alt kümesi. |
| Çıktı kökü | `runs/full_v1_ext_<sürüm8>/` (koşudan önce yok ya da boş; aşağıdaki "Klasörler" kuralı) |
| Kod | `full.py`'ye `--ext` kipi eklenir. Ana koşu bitmeden kod değiştirilmez; aksi hâlde ana koşunun sürdürme yolu sürüm uyuşmazlığına düşer. Yeni sürüm SHA-256 kayda geçer. Değiştirmeden önce ana koşunun `full.py`'si `generator/v12_main/` altına arşivlenir. `--ext` sürümü süreç sayısını (`--nproc`) ve TDS bütçesini (`--budget`) komut satırı parametresi olarak alır. Bu parametreler `generator_version`'a girmez; her başlatma ve sürdürmede kullanılan değerler `run_log.jsonl`'a yazılır. TDS'siz denetim: yeni `full.py` ana kipte kuru çalıştırılır; çıktı kökü `runs/full_v1_dry_<sürüm8>/`. Ürettiği `s1.json` `runs/full_v1/s1.json` ile bit düzeyinde aynı olmalıdır. `s3_dry.json`, `runs/full_v1_dry/s3_dry.json` ile ayrıştırılmış JSON içeriği bakımından aynı olmalıdır; bu dosya `edb2c853` sürümüyle üretilmişti. Uyuşmazlık görülürse önce ortam (Python, ANDES, numpy sürümleri) ana koşunun manifest değerlerine getirilir. Uyuşmazlık sürerse kod hatası sayılır ve (b)(ii) uygulanır. `--ext` sürümü `gen_core.py` SHA denetimini ve manifestteki `gen_core_sha` alanını korur. Her ek `full.py` sürümü `generator/v12_ext/<sürüm8>/` altına arşivlenir. |
| Köken | Ek koşu kayıtları: `split_sha` = `a3b6fd0d…`, bölme tohumu 20261103, nokta tohumu `seed` = 20261031, kendi `generator_version`'ı. Tekrar, ortam ve donanım, köken alanları, sürdürme kuralı ve sorumlu: §13.2 tam üretim kartıyla aynı. |
| Ön koşullar | Ana koşu bitti ve `success = true`. Ek koşunun kuru çalıştırması (TDS yok): 300 çapa, eksik grup yok. 1 ek grupla duman koşusu (≈ 280 TDS; en yüksek α bandındaki ilk eğitim grubu, ana koşudaki gibi). Dumanda geçme koşulu `tests`, `t15` ve `audit_raw.py`'dir. Belirsiz etiket ve azınlık oranları tek grupta şansa bağlı olduğu için yalnız raporlanır. Arızasız geçme oranı da %80 durdurma eşiğinin üstünde yalnız raporlanır; eşiğin altında kod `flat_rate` durdurması verir ve (c) uygulanır. Ana koşu için de `audit_raw.py runs/full_v1` geçer. Çıktılar `runs/full_v1_ext_dry_<sürüm8>/` ve `runs/full_v1_ext_smoke_<sürüm8>/`. Kullanıcı onayı (yalnız yürütme ve kaynak için; aşağıdaki bağlayıcılık kuralına bakın). |
| Bütçe ve durdurma | Ana koşuyla aynı: ≤ 20.000 TDS; çözücü, arızasız ve bellek durdurma koşulları |
| Başarı ölçütleri | §13.2 dinamik adımla aynı, ek koşu için ayrı; `minority_train` yalnız rapordur (aşağıdaki kural). Ayrıca `audit_raw.py` ek koşu klasöründe geçer. Birleşik 120 grup üzerinde T8 ve bölme bazında sınıf oranı raporlanır. |
| Rapor | Ana, ek ve birleşik; tek bir rapor denetimi (gate-reviewer) üçünü birlikte kapsar. En yakın eğitim–test α uzaklıkları raporlanır. |

**Birleştirme ve bağlayıcılık (önceden kayıtlı):**
- (a) **Birincil DSA analizi birleşik 120 grubu kullanır:** test 18 grup; grup bootstrap iki koşuyu kapsar. Koşu bazında (ana / ek) sonuçlar ikincil tanılardır.
- (b) **Ek koşu bağlayıcıdır.** Kullanıcı onayı yalnız yürütmeyi ve kaynak kullanımını kapsar; ana koşunun test bölmesi sonuçlarına bakılarak verilmez. Her karar `run_log.jsonl`'a ve `docs/PROJECT_STATE.md`'ye yazılır. Kayıt uygulanan dalın harfini verir ve yalnız ek koşunun çıktılarına atıf yapar; ana koşunun test bölmesi sayılarına bakılmaz. Tek istisna (vi)'daki etki denetimidir.
  - **Değişmezlik:** v1.3 gate PASS aldığında bu belge `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` olarak dondurulur. SHA-256'sı ve zamanı `docs/PROJECT_STATE.md`'ye ve ek koşunun `run_log.jsonl`'ına yazılır. Bu kayıttan sonra, bu genişletme kapsamında dondurulmuş tanımlar ve `gen_core.py` (SHA `2dae1641…`) değiştirilmez; yalnız `full.py` düzeltilebilir. Bu belgenin canlı kopyasındaki durum güncellemeleri (§14 gibi) dondurulmuş kopyayı değiştirmez.
  - (i) **Kod hatası tanımı:** `full.py`'nin bu tanımlardan sapması. Bir sınama, `audit_raw.py` ya da yeniden üretilebilir bir karşı örnek bunu göstermelidir. Kod tanımlara uygun çalışırken bir ölçütün geçmemesi kod hatası değildir. Bu durum `full.py` parametreleri (`N_SPARE`, durdurma eşikleri, bütçe varsayılanı vb.) yeniden ayarlanarak "düzeltilmez".
  - (ii) **Ek kuru çalıştırma, duman ya da ek koşu (i)'deki bir kod hatası yüzünden geçmezse** (ek koşu `success = true` bittikten sonra bulunan hata dahil): `full.py` düzeltilir ve adım yinelenir.
    - Ek koşunun kendisi için yineleme hakkı birdir; aynı bölme dosyası ve tohumlar kullanılır.
    - Her `full.py` düzeltmesinden sonra ana kip eşdeğerlik denetimi (Kod satırı) yeni sürümle yinelenir.
    - Hata ana kipin de koştuğu `full.py` kodundaysa (örneğin etiket derleme), önce (vi) uygulanır.
  - (iii) **Bellek durdurması:** Süreç sayısı düşürülür ve koşu sürdürülür (`--nproc`). İptal nedeni değildir.
  - (iv) **Bütçe aşımı:** Koşu durur ve kullanıcıdan bütçe artışı istenir. Onaylanırsa yeni bütçe `--budget` ile verilip koşu sürdürülür.
  - (v) **Ana koşu kullanılamaz durumdaysa** — `success = false`, `audit_raw.py runs/full_v1` geçmiyor ya da (vi)'ya göre ana kayıtları etkileyen bir hata var: (c) uygulanmaz. Kullanıcı karar verene kadar DSA analizi yapılmaz.
  - (vi) **Ortak kod ya da tanım sorunu:** Sorun `gen_core.py`'de, dondurulmuş tanımlarda ya da ana kipin de koştuğu `full.py` kodundaysa, önce (i)'deki gibi gösterilir: bir sınama, `audit_raw.py` ya da yeniden üretilebilir bir karşı örnek. Sonra ana kayıtların etkilenip etkilenmediği yeniden üretilebilir bir denetimle belirlenir.
    - Denetim TDS kullanabilir (ana CCT aramalarını yeniden koşmak gibi); TDS ek koşunun bütçesinden düşülür.
    - Denetim yalnız etkilenen kayıt sayısını raporlar; bölme bazında sınıf sayısı vermez. Kaydında ana koşu çıktılarına atıf yapılabilir.
    - Dal seçilmeden önce gate-reviewer üçünü birlikte denetler: sorunun kanıtı, yerinin sınıflandırması (`gen_core.py` / tanımlar / `full.py`) ve etki sonucu.
    - Denetim herhangi bir nedenle (bütçe, bellek dahil) tamamlanamazsa (v) uygulanır, (c) değil.
    - Ana kayıtlar etkileniyorsa (v) uygulanır.
    - Etkilenmiyorsa: sorun `gen_core.py`'de ya da tanımlardaysa (c) uygulanır (değişmezlik kuralı); yalnız `full.py`'deyse (ii) uygulanır.
- (c) **Yedek analiz kümesi (her durumu kapsar):** Yukarıdaki izinli adımlardan sonra şu üç koşul birlikte sağlanmazsa birincil analiz ana koşunun 60 grubunda (test 9 grup) yapılır ve bu açıkça raporlanır:
  - ek koşu, `gen_core.py` SHA `2dae1641…` ve dondurulmuş tanımlarla (`on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md`, SHA'sı değişmezlik kaydında) bir `report.json` üretmiş;
  - bu raporda `minority_train` dışındaki bütün `criteria` geçmiş;
  - `audit_raw.py` ek koşu klasöründe geçmiş.

  Bu, şunları da kapsar:
  - (ii)'deki tek yinelemenin de geçmemesi;
  - kod hatası olmayan bir kuru çalıştırma ya da duman başarısızlığı (örneğin bir grubun 8 adaydan 5 geçerli dağılım üretememesi);
  - §13.2 durdurmaları (`solver_fail`, `flat_rate`);
  - (vi) denetimi dışında `--nproc 1`'de de bellek sınırının aşılması;
  - (vi) denetimi dışında onaylanmayan bütçe artışı;
  - (vi)'da ana kayıtları etkilemeyen bir `gen_core.py` ya da tanım sorunu.
- **`minority_train` (ek koşu ve ek duman):** Yalnız raporlanır, geçme koşulu değildir. Tek grubun ya da ek grupların sınıf payı gruplar arasında doğal olarak çok değişir (pilot: grup başına 1–11/25). Bu nedenle ek koşunun `report.json`'unda `success = false` görünebilir; (c)'deki koşul `success` alanına değil, `minority_train` dışındaki ölçütlere bakar. §13.2'deki "azınlık < %15 ise kullanıcıya götürülür" kuralı yalnız ana koşu içindir.
- **Klasörler:** Ek kuru çalıştırma, duman ve ek koşu sürüm ekli klasörlere yazılır: `runs/full_v1_ext_dry_<sürüm8>/`, `runs/full_v1_ext_smoke_<sürüm8>/`, `runs/full_v1_ext_<sürüm8>/`. Başarısız klasörler kanıt olarak değiştirilmeden saklanır, birleştirilmez. (i)'ye göre hatası gösterilmiş bir klasör, (c)'deki üç koşulu sağlasa da kullanılmaz. Analiz, kalan klasörlerden izinli en son koşuyu kullanır.
- Birincil analizin 120 grupta yapılması, (c)'deki koşulların sağlanmasına ve (v)'in uygulanmamasına bağlıdır.
- **Analiz kümesinin kilitlenmesi:** Analiz kümesi (hangi koşu klasörleri ve 120 ya da 60 grup), birleşik rapor denetimi geçtiğinde ve herhangi bir DSA test değerlendirmesinden önce kilitlenir. Kilitten sonra bulunan bir hata yine (ii) ya da (vi) ile ele alınır. Bu, veriyi ya da analiz kümesini değiştirirse önceki ve sonraki sonuçların ikisi de raporlanır ve değişiklik test sonrası sapma olarak kaydedilir.
- (d) **Zaman kanıtı:** Bölme dosyasının ön kaydı için "Gruplar" satırına bakın (19:39:12, ana koşuda CCT değeri yokken). (b)/(c) kurallarının dondurulma zamanı, değişmezlik kaydındaki zamandır.

## 14. Açık kararlar ve işler

"Ne zaman" sütunu (v1.2): **dinamik** = tam üretimin dinamik adımından önce ya da (A1, A10) o adımın içinde kapanır; **statik** = statik türev adımından önce kapanır; **—** = kapandı.

| # | Konu | Durum ve sonraki adım | Ne zaman |
|---|---|---|---|
| A1 | Q politikası ve dağılım aralıkları | Kapandı (politika): pv2pq, VMIN alt sınırları, slack ≤ 1,05 pu, PV ≤ 0,8 pu. Pilot [S, `runs/pilot_v1/`]: arızasız benzetim 198/198 geçti; θ = 250 ms'de güvensiz sınıf %26,7. Açık (N8): güç akışı kabul oranı ve olay uygulanabilirlik sayımı pilotta ayrı raporlanmadı. Tam üretim raporunda verilir (§13.2). | dinamik |
| A2 | Çözücü hataları | Kural kapandı: başarısız deneme sınır üretmez, yeniden deneme sırası, 500 ms üst sınır. Hata oranı ölçütü §12.1'de (≤ %5); pilotta sağlandı. Kök neden açık; tam üretimde T14 ile izlenir. | — |
| A3 | Adım duyarlılığı | Kapandı: 1/120 s yeterli | — |
| A4 | Arıza empedansı | Kapandı: xf = 0,01 pu, rf = 0 (§6.1) | — |
| A5 | Eşik θ | Kapandı (1 Kasım). Pilot kuralı θ = 250 ms seçti (azınlık %26,4). Değer ızgaranın üst ucunda: güvensiz pay θ ile tekdüze artıyor, sınıflar ≈ 330 ms'de dengeleniyor. Kullanıcı kararı [K]: θ sınıf dengesine göre değil fiziksel anlamına göre konur; ızgara genişletilmez. Literatür (§6.3) yedek koruma yorumuyla 250 ms'yi destekliyor. θ = 250 ms donduruldu. Kesici arızası süresinin kaynağı ikincil (norm değil). | — |
| A6 | σ değerleri ve kaynağı | Pilot taslak σ ile koşar; etiketler σ'ya bağlı değildir. Literatür kaynağı statik adımdan önce. | statik |
| A7 | Q sınırlarının kaynağı | Kapandı: UW PSTCA / MATPOWER `case14` (§4) | — |
| A8 | C3 saldırı ailesinin tanımı; C2/C2o/C3'te jeneratör telemetrisinin tutarlılığı (§9, N5) | Kullanıcı kararı | statik |
| A9 | DoS parametreleri (kayıp oranları, RTU seçimi) | Öneri hazırlanacak | statik |
| A10 | Oturma doğrulaması alt kümesi | Pilotta uygulanmadı. Tam üretimin dinamik adımında koşu başına 20 büyük olay (20 MW yük basamağı ve büyük N-1), ≈ 20 TDS; ana + ek: 40 (§13.2, §13.3). | dinamik |
| A11 | κ kümesi | Kapandı (v1.2): tek κ, Line_1@1 (§6.1). Etiketin tek makineye bağlı olması belgelenmiş sınırdır (§6.4). | — |
| A12 | θ kaynaklarının arşivi (N1) | Kapandı (1 Kasım): 4 dosya `kaynaklar/theta/`'da, kayıt `KAYNAK_KAYDI.md`'de. İddialar sayfa bazında doğrulandı. İki düzeltme §6.3'e işlendi: SEL değeri "tipik" değil, hesap örneğidir; 5–10 ms doğruluk s. 4'tedir. θ = 250 ms kararını değiştirmez: 13,47 periyot ≈ 225 ms + 25 ms pay. | — |

## 15. Keşif kayıtları (kanıt değil)

Betikler ve çıktıları `ip2_faz0_sse_fdia_dos/exploration/clf_smoke/` klasörüne kopyalandı (31 Ekim; özgün yer oturum scratchpad'i). Rehberin çıkarılmış metni `exploration/rehber_v3.1_metin.txt`. Ayrıntılar `docs/PROJECT_STATE.md`'nin 30–31 Ekim eklerinde.

| Betik | Ne ölçüldü | Saklanan çıktı |
|---|---|---|
| `gen.py`, `build.py`, `clf.py`, `shortcut.py` | Saldırı sınıflandırıcı duman testi | Var |
| `phys.py`, `sweep_*.py` | Fiziksel olay türü ayırt edilebilirliği | Yok (telemetri sonuçları dahil) |
| `events_census.py` | Olay sayımı | Var |
| `cct_scan.py` | κ ön taraması (başarısız denemeyi sınır sayma hatası var; §6.2) | `cct_prescan*.json` |
| `mini_scan.py` | İşletme noktasına göre CCT | `cct_mini.json` |
| `a1_qpolicy.py`, `a1b.py` | Q politikası (296/300) | Yok |
| `a1c_flat.py`, `a1d_diag.py`, `a1e_gov.py` | Arızasız benzetim eleme oranı ve VMIN nedeni | `a1c_flat.log` (43/43 ve 12/12 sayımlarının çıktısı yok) |
| `a2_diag.py`, `a2b.py` | Çözücü hatası tanısı | Yok |
| `a3_step.py` | Adım duyarlılığı | `cct_step_{120,480}.json` |
| `vmax_check.py` | Slack P'nin α ve PV dağılımına bağlılığı | Yok (değerler PROJECT_STATE'te) |
