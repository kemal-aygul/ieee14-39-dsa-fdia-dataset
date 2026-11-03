# Aşama M2 — Kapsam kontrolü, Tscore ve uçtan uca deney (rehber Adım 10–12), kilitli test protokolü ve IEEE14 tamamlama iskeleti

**Taslak, 2 Kasım 2026. Yazan: Fable alt ajanı (kullanıcı isteğiyle). Statü: master plan sözleşme taslağı; karar, ön kayıt ya da sonuç belgesi değildir.** Kök ajan bu taslağı Aşama S ve M1 taslaklarıyla birleştirip gate-reviewer'a verecek (`docs/PROJECT_STATE.md`, 2 Kasım kaydı).

**Kaynaklar.** Rehber v3.1 `exploration/rehber_v3.1_metin.txt` ("R §x"); dondurulmuş tanımlar `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` ("v1.3 §x", SHA `1f5ce8d0…`); kilit `on_kayit/analiz_kumesi_kilidi_ieee14.json` (2 Kasım 09:32, dal a, 120 grup); `docs/ML_EXPERIMENT_CONTRACT.md` ("Sözleşme §x"); `MASTER_PLAN.md`; `VERI_URETIMI_VE_REHBER.md` (özet not).

**Kanıt etiketleri.** [R] rehber hükmü · [K] mevcut karar · [Ö] bu taslağın önerisi · [S] ölçülmüş sonuç, dosya yoluyla · [A] açık; kullanıcı kararı gerekir.

**Bu taslakta test bölmesine bakılmadı.** Tek istisna bir sayımdır: `runs/full_v1/labels.json` ve `runs/full_v1_ext_1342feda/labels.json` dosyalarında `split == "test"` olan kayıt sayısı koşu başına 232'dir; bu kayıtların hiçbir alanı okunmadı. Test dışı bölmelerde G = 0 (N-1) noktalarından CCT'si olanların sayısı koşu başına eğitim 30, doğrulama 8, kalibrasyon 5'tir [S, aynı dosyalar]. v1.3 §6.3'teki 50'lik alt kümeden geriye kalan 7 nokta test bölmesindedir (çıkarım, bakılmadı).

---

## 0. Ön koşullar ve bağımlılıklar

M2, S ve M1 aşamalarının çıktılarını girdi alır. Aşağıdaki varsayımlar S/M1 taslaklarında değişirse bu taslak uyarlanır.

| Girdi | Kaynak aşama | Bu taslaktaki varsayım |
|---|---|---|
| Gürültülü ölçüm, SSE çıktıları (`x_hat`, `r`, `r_N`, `J`, `se_code`), siber türevler (C1, C2, C2o, C3, D1–D3), `stealth_pass`, `mask_true`, `access_model`, `feasible` | S | v1.3 §7–§10 şeması; ≈ 130 bin kayıt; 0 TDS [K] |
| Parametreleri dondurulmuş temiz DSA (ŷ = F(q, κ1)), P̂_1 taban çizgisi eşiği t, saldırı sınıflandırıcısı, kanal belirleme, onarım (şebeke modeli; isteğe bağlı öğrenilmiş), yeniden SSE ve R_eff varsayımı | M1 | Rehber Adım 5–9 [R §10–§14]; bütün seçimler eğitim + doğrulama bölmesinde; kalibrasyon ve test bölmesine dokunulmaz [R §3.3] |
| Bölme | Kilit | 72 / 18 / 12 / 18 grup; birincil analiz 120 grup; yedek (c) uygulanmadı [K, kilit dosyası] |
| DoS zinciri (gözlemlenebilirlik kontrolü, eksik kanal politikası) | S (A9) ve M1 | DoS'ta onarım = eksik kanal doldurma ya da yalnız mevcut kanallarla SSE; yöntem M1'de seçilir [A, M1] |

**İsim çakışması (kayıtlı açık nokta).** Rehberdeki G katı geçerlilik göstergesidir [R §16.1]; bizdeki `G` kapsam göstergesidir (1 taban topoloji, 0 N-1) [K, v1.3 §6.3]. Bu taslakta rehberin G'si **`valid_flag`** adıyla anılır [Ö]:

`valid_flag = 1 ⇔ G = 1 ∧ κ = κ1 ∧ SSE geçerli (se_code = yakınsadı, gözlemlenebilir) ∧ zorunlu girdiler mevcut ∧ kapsam kontrolü (Adım 10) geçti.`

Tscore ve kabul kuralı yalnız `valid_flag = 1` kayıtlarda hesaplanır; `valid_flag = 0` "uygulanamaz" olarak saklanır, sıfır olarak değil [R §16.1].

---

## 1. Adım 10 — Kapsam ve model uygunluğu kontrolü (R §15)

### 1.1 "Kapsam içi" bu veri kümesinde ne demek?

Rehberin beş sorusu [R §15] IEEE14 için şöyle somutlaşır:

| R §15 sorusu | IEEE14 karşılığı | Çevrimiçi erişilebilir mi? |
|---|---|---|
| 1. Topoloji doğrulanmış kümede mi? | `topology_id` = taban topoloji (G = 1). N-1 noktaları (19 dal) kapsam dışı [K, v1.3 §6.3] | Evet; topoloji güvenilir varsayılır (V2) [R §4.2-3] |
| 2. Jeneratör ve kontrol bilgisi mevcut mu? | 5 makine telemetrisi (P, Q) ve `mask_avail`; DoS'ta eksik olabilir | Evet (`mask_avail`) |
| 3. Yük/üretim ve özellik aralıkları kapsamda mı? | Eğitim kümesinin G = 1 temiz kayıtlarında gözlenen **SSE tabanlı** özellik zarfı: Σ P̂_yük, P̂_g (5 makine), V̂ aralığı. Gerçek α ve `dispatch` kâhindir, kullanılamaz [K, v1.3 §10; T7] | Evet, yalnız x̂ ve telemetriden |
| 4. κ desteklenen senaryo mu? | Tek κ1 (Line_1@1). Line_1 açık N-1 noktası `kappa_incompatible` [K, v1.3 §6.3] | Evet (`kappa_id`) |
| 5. SSE sonucu ve zamanlama geçerli mi? | `se_code` yakınsadı; DoS'ta gözlemlenebilirlik sağlandı. Tek snapshot, zamanlama sorusu yok (V5) | Evet |

Rehberin uyarısı [R §15]: kapsam içinde olmak doğruluk garantisi değildir; kapsam dışı olmak da kesin yanlışlık değildir. Bu yüzden kapsam kararı bir **yönlendirme** kararıdır: kapsam dışı kayıt DSA'ya gitmez; "ek değerlendirme" (burada: TDS) kaydı alır.

### 1.2 Yöntem seçenekleri

**Birincil (deterministik model kartı kontrolü) [R §15][Ö].** Rehber ilk sürümde yeni bir model istemez. Kontrol sırası: (1) `topology_id`, (2) `kappa_id`, (3) `se_code` ve gözlemlenebilirlik, (4) özellik zarfı: her kapsam özelliği için eğitim G = 1 temiz kayıtlarındaki [min, max] aralığı, %5 genişletme payıyla [Ö]. Pay doğrulama bölmesinde temiz G = 1 kabul oranına göre seçilir; test görülmez. Çıktı: `scope_pass ∈ {0, 1}` ve `scope_reason`.

**İkincil (özellik uzaklığına dayalı OOD skoru) [R §15 "yardımcı olabilir"][Ö].** Birincil kontrolde topoloji kimliği N-1'i doğrudan yakalar; bu, OOD yeteneğini sınamaz. Önceden kayıtlı ikincil deney: `topology_id` **kör** tutulur ve yalnız SSE özelliklerinden bir uzaklık skoru (Mahalanobis ya da k-en yakın komşu uzaklığı; eğitim G = 1 temiz kayıtlarına göre) hesaplanır. Eşik doğrulama bölmesinde seçilir. Soru: topoloji bilgisi olmasaydı özellik uzaklığı N-1 noktalarını ne oranda ayırırdı? Bu, rehberin "topoloji bilgisi girdide bulunmayan tek topolojili modelin yeni topolojide kullanılabilir olduğu varsayılmaz" uyarısının [R §15] niceliksel karşılığıdır.

**Seçilmeyen.** Ayrı bir öğrenilmiş OOD sınıflandırıcısı (G = 0 örnekleriyle denetimli eğitim). Gerekçe: 19 N-1 topolojisi ile eğitilen bir sınıflandırıcı yalnız o 19'u öğrenir; "bilinmeyen topoloji" iddiası doğmaz. İlk sürümde kapsam dışı [Ö].

### 1.3 Ölçütler: kapsama ve risk

| Ölçüt | Tanım | Payda |
|---|---|---|
| Kapsam içi kabul oranı (kapsama) | `scope_pass = 1` payı, G = 1 temiz test kayıtlarında | G = 1 temiz kayıt |
| Kapsam dışı yakalama | `scope_pass = 0` payı, G = 0 test kayıtlarında (yalnız ikincil, topoloji kör) | G = 0 kayıt; CCT gerekmez |
| Yanlış dışlama | G = 1 temiz kaydın kapsam dışı sayılması | G = 1 temiz kayıt |
| Kapsam dışı risk (tanısal) | DSA G = 0 noktalarda **zorla** koşturulursa dengeli doğruluk ve yanlış güvenli oranı; yalnız κ1 CCT'si olan 50 + 50 N-1 noktası [K, v1.3 §6.3] | CCT'li G = 0 nokta; test bölmesinde ≈ 14 (sayım çıkarımı) |
| Saldırı altında kapsam dışlama | Saldırılı kayıtlarda `scope_pass = 0` payı, aile ve erişim modeline göre | Saldırılı kayıt |

Son satır önemlidir: bir saldırı özellikleri zarfın dışına itebilir. Bu dışlama bir tespittir ama sınıflandırıcının başarısı değildir; ayrı raporlanır ve B kolundaki "korumasız" sonuca karıştırılmaz (§3.2).

Risk satırındaki örnek sayısı küçüktür (≈ 14 nokta × 4 gürültü). Bu ölçüt yalnız yön gösterir; güven aralığı geniş çıkacaktır. Bu sınır raporda yazılır [Ö].

### 1.4 G = 0 noktalarının sızıntısız kullanımı

1. DSA, sınıflandırıcı, onarım ve Tscore eğitiminde G = 0 kaydı yoktur (T9) [K, v1.3 §12].
2. G = 0 noktası çapasının bölmesinde kalır [K, v1.3 §6.3]; test bölmesindeki G = 0 noktaları test açılışına kadar görülmez.
3. OOD eşiği ve zarf payı yalnız doğrulama bölmesinin G = 1 / G = 0 kayıtlarıyla seçilir (8 CCT'li + CCT'siz N-1 noktaları).
4. Tscore kalibrasyonu G = 0 kayıt içermez; `valid_flag = 0` kayıtlar "uygulanamaz" (§2).
5. Kapsam zarfı G = 0 kayıtlara bakılarak daraltılmaz; zarf yalnız G = 1 temiz eğitim kayıtlarından türetilir. Aksi hâlde "N-1'i tanıyan" bir kural öğrenilmiş olur [Ö].

**Teslim [R §15].** Model kartı (desteklenen topoloji, κ, özellik zarfı, SSE koşulları), kapsam kontrol kodu (SHA), doğrulama bölmesinde kapsama/yanlış dışlama tablosu, kapsam dışı kayıtların yönlendirme kaydı.

---

## 2. Adım 11 — Tscore ve kabul politikası (R §16)

### 2.1 Konum

Tscore rehberde **geliştirme önerisidir**: formülü ve eşiği veriden öğrenilir, önceden atanmaz [R §16.1, §16.4, Ek B]. Bu taslak o konumu korur. Tscore; kalibre edilmediği sürece olasılık değildir, kalibre edildiğinde de "doğrulanmış örnek dağılımındaki ampirik güven kestirimidir; yeni saldırılarda garantili olasılık değildir" [R §16.2]. Raporda bu cümle aynen yer alır. Keyfî ağırlıklı toplam kullanılırsa "sezgisel skor" diye adlandırılır ve olasılık gibi sunulmaz [R §16.2, §19].

### 2.2 Hedef

Hedef, nihai zincir kararının doğru olması: b_i = I(ŷ_i = y*_i) [R §16.2]. ŷ, zincirin (SSE → sınıflandırıcı → onarım → yeniden SSE → kapsam → DSA) son DSA kararıdır; y* gerçek fiziksel noktanın etiketidir (saldırılı kestirimden etiket üretilmez [K, v1.3 §6.3]). Hedef yalnız `valid_flag = 1` kayıtlarda tanımlıdır.

Hata yönleri ayrı izlenir [R §16.2]: güvenli tahmin alt kümesinde tehlikeli hata (yanlış güvenli), güvensiz tahmin alt kümesinde gereksiz alarm. Bu yüzden kalibratör, ŷ'yi de girdi alır ya da iki alt küme için ayrı kalibre edilir [Ö]; hangisi seçildiği ön kayıtta yazılır.

CCT regresyonu birincil değildir [R §10.1]; Tscore sınıf kararına yöneliktir [R §16.3]. Marj Tscore sayılmaz [R §16.3].

### 2.3 Girdi vektörü e (yalnız çevrimiçi erişilebilir bilgi)

| Bileşen [R §16.1] | IEEE14 karşılığı | Not |
|---|---|---|
| p_pre | Sınıflandırıcının onarım öncesi saldırı skoru | M1 çıktısı |
| p_post | Onarım sonrası saldırı skoru | **Birincil Tscore'a girmez** [R §16.1: "yalnız bu kullanım doğrulanmışsa"]; ikincil ablasyon olarak denenir |
| q_SSE | J, en büyük \|r_N\|, iterasyon sayısı; yeniden SSE'de değişim büyüklüğü ‖x̂_rep − x̂‖ | Küçük artık doğruluk kanıtı değildir [R §9, §19]; kalibratör bunu öğrenir ya da öğrenmez |
| q_rep | Onarılan kanal sayısı, ‖onarım/σ‖, onarım belirsizliği (R_eff'ten), `repair_applied` bayrağı | Onarım yoksa eksik değer + bayrak [R §16.1] |
| q_scope | Zarf içi derinlik ya da OOD uzaklık skoru (§1) | |
| q_DSA | DSA'nın ham skor/olasılığı, varsa P̂_1'in t eşiğine uzaklığı | Softmax güven garantisi değildir [R §10] |
| DoS | `mask_avail` kayıp kanal sayısı, gözlemlenebilirlik payı | Yalnız DoS kayıtlarında |

Kâhin alan (`x_true`, `a`, `mask_true`, `alpha`, CCT, marj) hiçbir bileşene girmez; T7 izin listesi Tscore girdisine de uygulanır [Ö].

### 2.4 Kalibrasyon kümesi ve yöntem

- Zincir parametreleri eğitim + doğrulama ile **dondurulduktan sonra** kalibrasyon bölmesinde (12 grup) koşturulur; (e_i, b_i) çiftleri üretilir [R §16.2, §3.3].
- Kalibratör C: az parametreli lojistik regresyon ya da tek skor üzerinde izotonik regresyon [R §16.2][Ö]. Daha karmaşık model ilk sürümde yok; 12 grupta hata sayısı az olabilir [R §16.2 uyarısı]. Hata sayısı kalibrasyon bölmesinde raporlanır; sınıf başına < 30 hata varsa kalibrasyon "zayıf" etiketi alır [Ö, eşik tartışmaya açık].
- Kalibrasyon kalitesi: güvenilirlik diyagramı, ECE, Brier; kalibrasyon bölmesinde (uyum) ve testte (genelleme). Grup bootstrap aralıklarıyla.
- Kalibratör ailesi ve özellik alt kümesi seçimi, kalibrasyon bölmesinde **grup koruyan çapraz doğrulama** ile yapılır [R §3.3]; tek bir aday önceden yazılırsa seçim yoktur.

### 2.5 Önce geçerlilik, sonra derece; kabul kuralı

Kabul = I(`valid_flag` = 1) · I(T ≥ γ) [R §16.4]. Kabul edilmeyen sonuç "güvensiz sistem" değil, ek doğrulama gerektiren değerlendirmedir; DSA'nın güvenli dediği ve güveni yeterli kayıt da, güvensiz dediği ve güveni yeterli kayıt da kabuldür [R §16.4].

**γ seçimi.** Rehber: "doğrulama verisinde risk–kapsama ilişkisine göre" [R §16.4]; Tscore eşiği "ayrı bir doğrulama bölümünde veya grup koruyan çapraz doğrulamada" [R §3.3]. Önerilen uygulama [Ö]:
- Kalibratör kalibrasyon bölmesinde uydurulur; γ **doğrulama bölmesinde** risk–kapsama eğrisinden seçilir. Doğrulama bölmesi zincir seçiminde kullanılmıştır ama kalibratör onu görmemiştir; iyimserlik riski raporda yazılır. Alternatif: γ da kalibrasyon bölmesinde grup koruyan çapraz doğrulamayla; ikisi de ön kayıtta yazılır ve biri birincil seçilir [A].
- γ tek bir keyfî sayı olarak değil, **önceden kayıtlı işletme noktası** olarak tanımlanır: birincil işletme noktası = doğrulama bölmesinde kapsama %80'e en yakın γ; ikincil = %90 [Ö][A]. Rapor bütün eğriyi verir; işletme noktaları yalnız tabloyu okunur kılar. Seçilen γ testten önce dondurulur [R §16.4 "testten önce kesinleştirilmiş kabul eşiği"].

### 2.6 Taban çizgileri (Tscore'un katkısı neye göre?)

| Kol | Tanım | Ne gösterir? |
|---|---|---|
| T0: Tscore yok | Her `valid_flag = 1` kayıt kabul | Kapsama %100; risk = zincirin ham hatası |
| T1: Basit güven | T = DSA'nın ham olasılığı (kalibre edilmemiş), aynı γ kuralı | Öğrenilmiş kalibratörün yalnız DSA skoruna ek katkısı |
| T2: Yalnız sınıflandırıcı kapısı | p_pre > τ ise ret (τ doğrulamada) | "Tespit et ve reddet" politikasına göre katkı |
| T3: Tscore (birincil, p_post'suz) | §2.3–2.4 | Ana sonuç |
| T4: Tscore + p_post | İkincil ablasyon | p_post'un doğrulanmış kullanım olup olmadığı [R §16.1] |

Tscore'un "işe yaradığı" iddiası, T3'ün aynı kapsamada T1 ve T2'den daha düşük kabul edilen yanlış güvenli oranı vermesiyle sınırlıdır; aralıklar örtüşüyorsa iddia yoktur [Ö].

### 2.7 Risk–kapsama raporu

Her kol için: kapsama (kabul edilen / `valid_flag = 1`), kabul edilenlerde yanlış güvenli sayısı ve iki paydayla oranı [R §17.1]: N_FS,acc / N_güvensiz ve N_FS,acc / N_güvenli tahmin,acc. Payda sıfırsa "tanımsız" yazılır. Reddedilen kayıtlar doğru karar sayılmaz; "ek doğrulama yükü" olarak ayrıca verilir [R §17.1, §19]. Eğri altı alan (AURC) özet olarak, eğri de şekil olarak verilir.

**Teslim [R §16].** Tscore hedef tanımı, kalibrasyon bölmesi kaydı, kalibratör ve γ (SHA), risk–kapsama eğrisi doğrulama bölmesinde, test öncesi dondurma kaydı.

---

## 3. Adım 12 — Uçtan uca karşılaştırmalı deney (R §17)

### 3.1 Kollar

Rehberin A–E tablosu [R §17] bu veri kümesine şöyle açılır. Aynı temel noktalar ve aynı κ1 bütün kollarda; y*, CCT ve marj değişmez [R §17].

| Kol | Zincir | Hangi kayıtlar | Amaç |
|---|---|---|---|
| A | Temiz z → SSE → kapsam → DSA | Temiz (c_A = 0), G = 1 | Referans; B2 taban çizgisi karşılaştırması burada [K, v1.3 §6.4] |
| B | Saldırılı z → SSE → kapsam → DSA (koruma yok) | C1, C2, C2o, C3 | Korumasız etki |
| C1 | B + sınıflandırıcı; saldırı denirse **ret** (DSA çıktısı yok) | C1–C3 ve temiz | "Tespit et–reddet" politikası; kapsama kaybı |
| C2 | B + sınıflandırıcı + kanal belirleme + onarım + yeniden SSE → kapsam → DSA | C1–C3 ve temiz | Onarım zincirinin katkısı ve yanlış yönlendirmenin maliyeti (temiz kayıtta yanlış alarm → gereksiz onarım) |
| D | C2 + Tscore kabulü (T3; T0–T2, T4 yan kollar) | C1–C3 ve temiz | Kalan hataları ayırma ve kapsama kaybı |
| E | Gerçek maskeyle (`mask_true`) onarım + yeniden SSE → DSA | C1–C3 | Tanısal: kanal belirleme hatasının payı; çevrimiçi değil [R §3.2, §17] |
| A-DoS, B-DoS, C2-DoS, D-DoS | DoS zinciri: gözlemlenebilirlik → mevcut kanallarla SSE (ya da doldurma, M1) → kapsam → DSA (→ Tscore) | D1, D2, D3 | **Ayrı rapor**; FDIA sonuçlarıyla birleştirilmez [Sözleşme §4] |

**Taban çizgisi her kolda.** Öğrenilmiş DSA'nın yanında P̂_1 ≥ t kuralı aynı zincirle (aynı SSE, onarım, yeniden SSE çıktısından P̂_1 okunarak) koşturulur ve yan yana raporlanır [K, v1.3 §6.4]. İkincil taban çizgisi: telemetri P_G1 ile aynı kural. B2 geçme tanımı yalnız A kolunda (temiz test) uygulanır: dengeli doğruluk daha yüksek **ve** yanlış güvenli oranı daha yüksek değil. Geçmiyorsa açıkça yazılır.

**Temiz kayıtlar C1/C2/D'de de vardır.** Fiziksel olay komşuları (yük basamağı, kayma) temiz sınıftadır; sınıflandırıcının bunları saldırı sanması C2'de gereksiz onarım ve olası DSA hatası üretir. Bu maliyet A ile C2'nin temiz alt kümesi karşılaştırılarak ölçülür [R §12, §19].

### 3.2 Katmanlar (her kol için ayrı tablolar)

1. **Saldırı ailesi:** C1, C2, C2o, C3 ayrı; ortak havuz yalnız özet [Sözleşme §4].
2. **Erişim modeli:** tam erişim, 3–4 RTU (`feasible = 1`; `feasible = 0` sayısı ayrıca), V güvenli [K, v1.3 §9].
3. **G1 kanal kümesi:** supp(a) ∩ G1 ≠ ∅ ve = ∅ ayrı; paydalar verilir [K, v1.3 §6.4]. G1 kümesi: bara 1 P/Q enjeksiyonu, Line_1 ve Line_2 akışları, G1 telemetrisi, V1.
4. **Sinsilik:** `stealth_pass` = 1 / 0 (ikincil).
5. **Sınıra yakın:** `near_flag` = 1 alt kümesi ayrı [R §17.1].
6. **Fiziksel olay türü** (temiz kayıtlarda): çapa, kayma, yük basamağı — yanlış alarm analizi için.
7. **DoS:** D1, D2, D3 ayrı; kayıp kanal sayısına göre.
8. **Koşu (ana / ek):** yalnız ikincil tanı [K, v1.3 §13.3(a)].

### 3.3 Ölçütler

**Birincil (DSA kararı; R §17.1, v1.3 §6.4):** dengeli doğruluk; yanlış güvenli oranı (y* = 0, ŷ = 1) / N_güvensiz; yanlış güvensiz oranı (y* = 1, ŷ = 0) / N_güvenli. D kolunda ek olarak kapsama ve kabul edilenlerde yanlış güvenli oranı (iki payda).

**İkincil:** SSE durum RMSE ve yakınsamama/geçersizlik oranı; sınıflandırıcı yakalama, kaçırma, temiz veride yanlış alarm (olay türüne göre); kanal belirleme kesinlik/duyarlılık ve temiz kanalın yanlış seçilmesi; onarım hatası ‖(z̃ − z_clean)/σ‖ saldırılı kanallarda ve temiz kanallara zarar; onarımın kötüleştirdiği kayıt payı ve nedenleri [R §20]; Tscore kalibrasyonu (ECE, Brier); bloğun süresi ve uçtan uca gecikme [R §17.1].

**Karışıklık matrisi** her kolda ve katmanda tam olarak verilir; oranlar tek başına sunulmaz.

### 3.4 Önceden kayıtlı birincil karşılaştırmalar ve çoklu karşılaştırma

Birincil hipotez sayısı üçle sınırlanır; geri kalan her şey ikincil/keşifseldir ve öyle etiketlenir [Ö]:

| # | Karşılaştırma | Ölçüt | Yön |
|---|---|---|---|
| P1 | A kolunda öğrenilmiş DSA vs P̂_1 taban çizgisi | Dengeli doğruluk farkı; yanlış güvenli oranı farkı | B2 geçme tanımı [K] |
| P2 | C2 vs B, FDIA aileleri (C1, C2, C2o, C3) eşit ağırlıkla havuzlanmış, tam erişim | Yanlış güvenli oranı farkı (eşleşmiş) | C2 < B |
| P3 | D (T3, %80 kapsama noktası) vs C2 | Kabul edilenlerde yanlış güvenli oranı farkı | D < C2; kapsama kaybı yanında raporlanır |

Düzeltme: üç birincil fark için Holm–Bonferroni ile %95 eşzamanlı güven aralığı [Ö]. İkincil tablolar düzeltilmemiş aralıklarla, "keşifsel" başlığı altında. Aile bazında P2 sonuçları ikincildir; "C3'te başarısız, C1'de başarılı" gibi bir sonuç saklanmaz, yazılır.

### 3.5 Belirsizlik: grup bootstrap, 18 test grubu, iki koşu

- Yeniden örnekleme birimi **grup** (yük seviyesi) [R §17.1 "temel işletme noktası düzeyinde"; v1.3 §6.4]. Aynı noktanın 4 gürültü örneği ve bütün saldırı türevleri grubuyla birlikte hareket eder; bağımsız sayılmaz [R §17.1].
- 18 test grubu = 9 ana + 9 ek koşu; α bandı başına 6 [K, v1.3 §11, §13.3]. Bootstrap α bandına göre katmanlı (her bantta 6'dan 6 çekiliş, yerine koyarak); koşu payı her yeniden örneklemede kaydedilir [Ö]. B = 2.000 yeniden örnekleme, yüzdelik aralık, tohum ön kayıtta.
- Kollar arası farklar **eşleşmiş** hesaplanır: aynı yeniden örneklemede A, B, C2, D birlikte hesaplanır, fark dağılımından aralık alınır.
- 18 grup azdır; aralıklar geniş olabilir. Bu, sonucun "anlamsız" değil "belirsiz" olduğunu gösterir; rapor ikisini ayırır [Ö].
- Koşu bazında (ana / ek) sonuç yalnız tanıdır; birincil sonuç 120 gruptan gelir [K, v1.3 §13.3(a)].

### 3.6 θ_s = 200 ms ikincil analizi

Aynı ardışık düzen (aynı bölme, aynı hiperparametre arama kuralı, aynı kalibrasyon ve γ kuralı) `y_star_200` ile baştan uygulanır; A–D kolları ve P1–P3 yeniden hesaplanır; ayrı tabloda "önceden kayıtlı duyarlılık analizi" olarak verilir [K, v1.3 §6.3]. Hiçbir sonuç iki eşik arasında seçilmez. 200 ms için tek açılış, 250 ms ile aynı test açılışında yapılır (§4.3).

### 3.7 Stres testleri (ayrı raporlanır; R §17)

| Stres | Uygulama | Statü |
|---|---|---|
| Bilinmeyen saldırı | Sınıflandırıcı C3 olmadan eğitilir, C3'te sınanır (ve tersi); önceden kayıtlı ikincil deney | [Ö]; eğitim yinelemesi gerektirir, TDS yok |
| Yüksek gürültü | 2σ ile yeni gürültü örnekleri (statik adım yinelenir, TDS yok) | [A]: S aşamasına eklenip eklenmeyeceği |
| Kapsam dışı topoloji | Adım 10 ikincil deney (§1) | Planda |
| Saldırılı/onarılmış kestirimden CCT | Yalnız tanısal, gerçek hedef yerine geçmez [R §17] | [A]: istenirse ≈ 9 TDS/nokta [S, v1.3 §13 pilot ortalaması]; önerilmez |

### 3.8 Hesap bütçesi (büyüklük mertebesi; doğrulanmadı)

M2'de TDS yoktur: etiketler, CCT'ler ve 50 + 50 N-1 CCT'si dinamik adımda üretildi [K, kilit]. İş yükü çıkarımdır: ≈ 130 bin kayıt × (A/B/C1/C2/D/E ≈ 6 zincir) ≈ 800 bin SSE/sınıflandırıcı/DSA çağrısı; WLS 82 kanalda milisaniyeler mertebesinde → saat mertebesi, tek makine [Ö]. Bootstrap 2.000 × kol × katman: dakikalar. Zorunlu koşu kartı: Sözleşme §6 alanları (kod SHA, tohum, donanım, bütçe, çıktı kökü, sorumlu).

---

## 4. Kilitli test değerlendirme protokolü (kesişen)

Sözleşme §3 ("Son test model/hiperparametre/eşik seçimi için açılmaz") ve §7 ("uygulayan kişi kritik son değerlendirmenin tek denetçisi olamaz") burada işlemselleştirilir.

### 4.1 Kim, ne zaman, kaç kez

| Soru | Kural |
|---|---|
| Kim açar? | Kök ajan, kullanıcı onayıyla; gate-reviewer PASS'inden sonra. Modelleri eğiten alt ajan/worker test bölmesine erişmez [Sözleşme §7][Ö]. |
| Ne zaman? | §4.2'deki bütün artefaktlar dondurulup SHA'ları ön kayıt dosyasına yazıldıktan ve gate PASS alındıktan sonra. |
| Kaç kez? | Önceden kayıtlı analiz başına **bir** açılış. θ = 250 ms birincil ve θ_s = 200 ms ikincil analiz aynı açılışta koşar. Stres testleri de aynı açılışta koşar; sonradan "bir de şunu deneyelim" açılışı yoktur. |
| Prova | Açılıştan önce değerlendirme kodu **doğrulama bölmesinde** tam rapor biçimiyle çalıştırılır (prova). Prova çıktısı gate'e verilir; kod hataları burada bulunur. |
| Açılış sonrası | Hiçbir model, eşik, γ, t, kapsam zarfı, kalibratör, özellik listesi değiştirilmez. |

### 4.2 Açılıştan önce dondurulanlar ve ön kayıt dosyası

`on_kayit/test_acilis_kaydi_ieee14.json` [Ö, ad] açılıştan önce yazılır; içerik:

1. Kilit dosyasının SHA'sı (`e9f28266…`) ve bu dosyanın atıfı.
2. Dondurulmuş artefaktlar ve SHA-256'ları: temiz DSA model(ler)i; P̂_1 eşiği t ve P_G1 eşiği; sınıflandırıcı; kanal belirleme; onarım modeli/kuralı; yeniden SSE yapılandırması ve R_eff varsayımı; kapsam model kartı (zarf, pay, OOD eşiği); Tscore kalibratörü ve γ (iki işletme noktası); `feature_schema.json`; değerlendirme kodu; bootstrap tohumu ve B; hiperparametre kayıtları.
3. Birincil hipotezler P1–P3 (§3.4), ölçütler, paydalar, düzeltme yöntemi, katmanlar (§3.2), stres testleri listesi, θ_s planı.
4. Kapsam dışı iddialar listesi (§4.4).
5. Zaman damgası; o anda test bölmesine erişilmediğinin beyanı; prova çıktısının SHA'sı; gate PASS kaydı.

Değerlendirme kodu, bu dosya yoksa ya da SHA'lar uyuşmuyorsa `split == "test"` kayıtlarını **yüklemez** (yazılım kilidi) [Ö]. Açılış `run_log.jsonl` ve `docs/PROJECT_STATE.md`'ye yazılır.

### 4.3 Açılıştan sonra hata bulunursa

v1.3 §13.3 kilit kuralı uygulanır [K]: hata (ii) ya da (vi) yoluyla ele alınır; veri ya da analiz kümesi değişirse **önceki ve sonraki sonuçların ikisi de** raporlanır ve değişiklik "test sonrası sapma" olarak kaydedilir. M2 için ek kurallar [Ö]:

| Hatanın yeri | Ne yapılır |
|---|---|
| Yalnız değerlendirme/raporlama kodu (metrik hesabı, katman süzgeci) | Hata bir sınama ya da karşı örnekle gösterilir; gate-reviewer "kod hatası, sonuç güdümlü değişiklik değil" diye teyit eder; kod düzeltilir; test aynı dondurulmuş modellerle yeniden koşar; iki sonuç da raporlanır. |
| Model, eşik, kalibratör ya da zincirde | Testin ayrımcılığı zedelenmiştir. Dondurulmuş sonuç "sapmalı" olarak kalır. Yeni model için IEEE14'te taze test bölmesi yoktur. Seçenek: önceden kayıtlı yeni test grupları üretmek (18 grup ≈ 18 × 25 nokta × ≈ 9 TDS + arızasız ≈ 5 bin TDS; tahmin, doğrulanmadı) **[A]**. |
| Veri (S aşaması çıktısı) | v1.3 §13.3 (vi) ve kilit kuralı; kök ve gate. |

Hiçbir durumda hata "hiperparametre ayarıyla" düzeltilmez [K, v1.3 §13.3(i)]. Açılış sonrası yapılan her değişiklik ön kayıt dosyasına ek olarak (üstüne yazılmadan) eklenir.

### 4.4 İddia sınırları

1. Sonuçlar "tek kritik makineli IEEE14 vakası" içindir; çok makineli kararlılık sınırına genelleme iddia edilmez [K, v1.3 §6.4]. IEEE39'a hiçbir genelleme yapılmaz; IEEE39 ayrı bir genişletmedir ve ertelenmiştir [K, PROJECT_STATE 2 Kasım].
2. Tek κ1, tek θ = 250 ms; 200 ms yalnız duyarlılık [K].
3. Saldırı sonuçları aile ve erişim modeline bağlıdır; bir aileden diğerine taşınmaz; DoS ayrı [Sözleşme §4].
4. Tscore kalibre edilmiş ampirik güven kestirimidir; bilinmeyen saldırıda olasılık garantisi değildir [R §16.2]. Kabul "güvenli" demek değildir [R §16].
5. Güvenlik ya da kararlılık garantisi yoktur; sayısal üstünlük yalnız doğrulanmış sınırlar içinde [MASTER_PLAN kabul koşulları].
6. Hat yüklenmesi denetlenmemiştir (`rate_a = 0`); 180° ölçütünün yörüngeyle ayrıca doğrulanması açık [K, VERI_URETIMI_VE_REHBER §17].
7. Kitap bölümü ve 1001 iş paketleri ayrı kapsamlardır; bu sonuç İP-2'nin tamamlandığını göstermez [AGENTS.md kural 3; MASTER_PLAN].

### 4.5 R §20 tamamlanma ölçütleriyle eşleme

| R §20 ölçütü | Nerede gösterilir | Durum |
|---|---|---|
| Temiz fiziksel referans | Dinamik adım, kilit | Tamam [S, kilit dosyası] |
| Doğru SSE | S-a (T2, T3, T16) | Bekliyor |
| Temiz DSA başarımı | M1 (doğrulama) → M2 A kolu (test) + B2 taban çizgisi | Bekliyor |
| Korumasız saldırı etkisi | M2 B kolu | Bekliyor |
| Çalışan onarım yolu; kötüleşen örneklerin oranı ve nedenleri | M2 C2 ve E kolları | Bekliyor |
| Bağımsız Tscore değerlendirmesi | M2 D kolu, kalibrasyon bölmesi, risk–kapsama | Bekliyor |

---

## 5. IEEE14 tamamlama iskeleti (master plan)

MASTER_PLAN.md'deki aşama tablosu proje düzeyindedir (İP-2: "olay ayrımı, DSE/SSE, üretken onarım ve güven skoru"; geçiş kanıtı "bağımsız test, fiziksel geçerlilik, karşılaştırmalar, gecikme ve hata ölçümleri"). Aşağıdaki iskelet bu faaliyet klasörü içindir ve MASTER_PLAN'daki kapıların geçildiğini iddia etmez. Resmî proje başlangıcı kayıtlı değildir [MASTER_PLAN]; bu çalışma başlangıç öncesi hazırlıktır.

### 5.1 Aşamalar

| Aşama | İçerik | Bağımlılık | Gate (gate-reviewer) | Kullanıcı kararı | Hesap |
|---|---|---|---|---|---|
| **S-a** Statik adım, temiz | 4 gürültü örneği, WLS-SSE, `feature_schema` dışa aktarımı; T2, T3, T7, T8, T13b, T16 | A6 (σ) | Koşu kartı → koşu → rapor | A6 onayı; koşu onayı | 0 TDS; ≈ 14 bin SSE; dakikalar–saat |
| **S-b** Statik adım, siber | C1, C2, C2o, C3; D1–D3; `stealth_pass`, maskeler; T4, T5, T6 | S-a; A8, A9 | Koşu kartı → koşu → rapor | A8, A9 onayı | 0 TDS; ≈ 115 bin kayıt SSE; saat mertebesi |
| **M1-a** Temiz DSA + taban çizgisi | Rehber Adım 5: özellik listesi, model ailesi, eğitim/doğrulama; t eşiği (eğitim, temiz) | S-a; kilit | Model kartı ve dondurma | Model ailesi [A, M1] | Saat |
| **M1-b** Sınıflandırıcı + kanal belirleme | Adım 7 | S-b | Model kartı | — | Saat |
| **M1-c** Onarım + yeniden SSE | Adım 8–9: şebeke modeli onarımı (ilk); öğrenilmiş onarım isteğe bağlı; R_eff | M1-b | Model kartı, "yapay güven" sınamaları | Öğrenilmiş onarım kapsamı [A, M1] | Saat; GAN varsa gün |
| **M2-a** Kapsam | §1; zarf ve OOD eşiği doğrulamada | M1-a, M1-c | Model kartı | — | Dakika |
| **M2-b** Tscore | §2; kalibratör (kalibrasyon bölmesi), γ (doğrulama) | M1 tam, M2-a | Kalibrasyon raporu | γ kuralı (§2.5) [A] | Dakika–saat |
| **M2-c** Ön kayıt + prova + test | §3–§4; ön kayıt dosyası, prova (doğrulama), açılış, rapor | M2-b | **İki gate:** ön kayıt (açılıştan önce), sonuç raporu (açılıştan sonra) | Açılış onayı | Saat |
| **Y** Raporlama | IEEE14 teknik rapor; Ek A deney kartları (R Ek A) doldurulmuş; `docs/PROJECT_STATE.md` güncellemesi; sapma kaydı | M2-c | Rapor gate | Yayın/kitap bölümü ilişkisi [A] | — |
| **Ertelenen** IEEE39 | A10 düzeltmesi, gate, kod sınaması yinelemesi, pilot | Kullanıcı kararı | — | [K: ertelendi, 2 Kasım] | ≈ 60 bin TDS (doğrulanmadı) |

**Aşama Y notu.** MASTER_PLAN.md kitap bölümü için ayrı bir akış tanımlar (Aşama 0) ve kitap bölümü ile İP ilerlemesini ayırır. Bu iskelet IEEE14 sonuçlarının kitap bölümünde kullanılıp kullanılmayacağına karar vermez; yalnız teknik rapor ve durum kaydını kapsar. Kullanım kararı ayrı yetki gerektirir [A].

### 5.2 Sıra ve kesin kurallar

1. S → M1 → M2 → Y sırası bağlayıcıdır. M1 eğitimine başlamadan S-a rapor gate'i; M2-c açılışından önce M1 ve M2-a/b dondurma gate'leri geçmiş olmalıdır.
2. Her aşama için Sözleşme §6 koşu kartı yazılır; test bölmesi hiçbir aşamada okunmaz (yazılım kilidi, §4.2).
3. Gate-reviewer her kapıda; Fable incelemesi yalnız kullanıcı isteğiyle, kapı başına en çok bir kez [CLAUDE.md].
4. Durum değişince yalnız `docs/PROJECT_STATE.md` (ve gerekirse `HANDOFF.md`) güncellenir [AGENTS.md kural 5].
5. IEEE39 bu plana girmez; iki küme birleştirilmez [K].

### 5.3 Tamamlanma ölçütleri (IEEE14)

- S: T2–T8, T13b, T16 geçti; T5 raporlandı; A6/A8/A9 kapalı ve ön kayıtta.
- M1: Temiz DSA, sınıflandırıcı, onarım ve yeniden SSE model kartlarıyla donduruldu; doğrulama bölmesinde iki hata yönü raporlandı; "onarım bağımsız ölçüm değildir" sınamaları yapıldı [R §14].
- M2: Ön kayıt dosyası ve prova gate'ten geçti; tek açılış; A–E kolları, DoS kolları, katmanlar, P1–P3 Holm düzeltmeli aralıklar, risk–kapsama eğrileri, θ_s analizi ve stres testleri raporlandı; sapma varsa iki sonuç da yazıldı.
- Y: R §20'nin altı ölçütü için kanıt yolu yazıldı; iddia sınırları (§4.4) raporda; deney kartları doldu.

---

## 6. Açık kullanıcı kararları [A]

| # | Karar | Önerilen varsayılan |
|---|---|---|
| M2-K1 | γ seçim yeri: doğrulama bölmesi mi, kalibrasyon bölmesinde grup koruyan çapraz doğrulama mı? | Doğrulama bölmesi birincil; çapraz doğrulama duyarlılık |
| M2-K2 | İşletme noktaları (%80 / %90 kapsama) | %80 birincil, %90 ikincil; eğri her zaman verilir |
| M2-K3 | P2'nin havuzu: FDIA aileleri eşit ağırlıkla ve tam erişim mi? | Evet; aile ve erişim ikincil |
| M2-K4 | Yüksek gürültü (2σ) stres testi S aşamasına eklensin mi? | Ekle (TDS yok); S taslağıyla uyumlanmalı |
| M2-K5 | Saldırılı/onarılmış kestirimden tanısal CCT (TDS gerektirir) | Yapma |
| M2-K6 | Test sonrası model hatasında taze test grubu üretimi (≈ 5 bin TDS) | Yalnız gerekirse; önceden kayıtla |
| M2-K7 | Kalibrasyon "zayıf" eşiği (sınıf başına < 30 hata) | Öneri; gate'te tartışılır |
| M2-K8 | Kapsam zarfı payı (%5) ve OOD skor yöntemi (Mahalanobis / kNN) | %5; Mahalanobis birincil |
| M2-K9 | IEEE14 sonuçlarının kitap bölümü ile ilişkisi | Bu planda karar yok |

Bu taslaktaki bütün eşik ve sayılar ([Ö]) gate ve kullanıcı kararıyla kesinleşir; kesinleştikten sonra ön kayıt dosyasına yazılır ve test açılışından önce değiştirilebilir, sonra değiştirilemez.
