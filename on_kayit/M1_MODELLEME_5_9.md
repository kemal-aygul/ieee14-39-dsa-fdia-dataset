# Aşama M1 — Modelleme I: temiz DSA, saldırı sınıflandırıcısı, kanal belirleme, onarım, yeniden SSE (rehber Adım 5–9)

**Master plan taslağı, 2 Kasım 2026, sürüm 0.1 (Fable alt ajanı). Statü: ön kayıt taslağı; kök ajan birleştirip gate'e verecek. Bu belge gate PASS ve kullanıcı kararlarından sonra `on_kayit/` altına dondurulur; SHA-256'sı koşu kartına yazılır. Dondurulana kadar hiçbir model eğitilmez.**

Kanıt etiketleri: [R] rehber hükmü (`exploration/rehber_v3.1_metin.txt`, "R §x"), [K] mevcut karar (`on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md`, "v1.3 §x"; `docs/PROJECT_STATE.md`), [Ö] bu taslağın önerisi, [S] ölçülmüş sonuç (dosya yolu verilir), [A] açık / kullanıcı kararı gerekir.

Kapsam: Bu aşama rehberin Adım 5, 7, 8 ve 9'unu kapsar; Adım 6 veri adımıdır (Aşama S) ve burada yalnız arayüzü yazılır. Adım 10–12 ve kilitli test protokolü Aşama M2'dedir. **M1 boyunca test bölmesinde (`split == 'test'`) hiçbir istatistik hesaplanmaz; `runs/combined_v1/report.json` içindeki test bölmesi sınıf sayılarına da atıf yapılmaz.** [K, v1.3 §13.3; ML_EXPERIMENT_CONTRACT §3]

---

## 0. Bağımlılıklar: M1 başlamadan önce var olması gerekenler

| # | Ön koşul | Kaynak | Durum |
|---|---|---|---|
| D0.1 | Kilitli analiz kümesi: 120 grup, 72/18/12/18; `runs/full_v1` + `runs/full_v1_ext_1342feda` | `on_kayit/analiz_kumesi_kilidi_ieee14.json` (2 Kasım 09:32) | Var [S] |
| D0.2 | Statik adım çıktıları: nokta başına 4 gürültü kopyası, WLS-SSE çıktıları (`x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`), C1/C2/C2o/C3, D1–D3 türevleri, `mask_avail`, `mask_true`, `stealth_pass`, `feasible` | v1.3 §7–§10; Aşama S taslağı | **Yok**; başka ajan tasarlıyor. M1, Aşama S'nin v1.3 şemasını birebir uyguladığını varsayar [Ö] |
| D0.3 | A6 (σ), A8 (telemetri tutarlılığı), A9 (DoS parametreleri) kapanmış | v1.3 §14 | Açık [A] |
| D0.4 | T2, T3, T4, T5, T6, T7 (pozitif + negatif), T13b, T16 statik adımda geçmiş | v1.3 §12 | Bekliyor |
| D0.5 | `feature_schema.json` (sürüm 1.2.1; 12 izinli ad, 75 yasak ad) SHA'sı koşu kartında | `feature_schema.json` [S] | Var |
| D0.6 | Bu belgenin dondurulmuş kopyası ve gate PASS kaydı | — | Bekliyor |

Master plan (gate turu 1) uyarınca: **Adım 5 (M1-a)** S-a çıktıları, A6 ve S-a testleri (T2, T3, T7, T8, T13b-a, T16) ile başlar; S-b ve A8/A9 beklenmez, ama A8/A9 kararları Adım 5'in hiçbir doğrulama sonucu görülmeden kesinleşmiş olmalıdır. **Adım 7–9** D0.2–D0.4'ün tamamını bekler. Kod yazımı ve kuru çalıştırma (sentetik ya da pilot temiz kayıtlarla, yalnız eğitim grupları) bu koşullardan bağımsız yapılabilir [Ö].

---

## 1. M1 geneli için ortak sözleşme

### 1.1 Veri kullanımı ve bölme rolleri

- **Bölme birimi gruptur** (`group_id` = yük seviyesi). Çapalar, komşular, 4 gürültü kopyası ve bütün saldırı/DoS türevleri çapanın grubundadır. [K, v1.3 §11]
- **Eğitim (72 grup):** bütün model parametreleri. **Doğrulama (18 grup):** hiperparametre, özellik görünümü, karar eşiği ve erken durdurma seçimi; M1 raporlarının tek değerlendirme bölmesi. **Kalibrasyon (12 grup):** M1'de **dokunulmaz**; ECE ve Brier M1'de doğrulama bölmesinde ölçülür. Kalibrasyon bölmesi yalnız M2'deki Tscore kalibratörü için kullanılır (gate turu 1 notu) (§8, A-M1-5). **Test (18 grup):** M1'de açılmaz. [R §3.3; K v1.3 §11; Ö]
- **Gürültü kopyaları bağımsız örnek değildir.** Nokta başına 4 kopya aynı y* etiketini taşır; DSA için bağımsız örnek sayısı 3.000 noktadır (eğitim 1.800, doğrulama 450, kalibrasyon 300; G = 1). [K, v1.3 §9; S, `runs/combined_v1/report.json` `combined.by_split`]
  - Metrikler nokta düzeyinde (4 kopyanın skoru ortalanarak **ve** kopya başına, ikisi de raporlanır) hesaplanır; güven aralıkları **grup bootstrap** ile (120 grubun ilgili bölmesinden, 1.000 yeniden örnekleme) verilir. Türev sayısını örnek sayısı gibi kullanan aralık raporlanmaz. [R §17.1; Ö]
  - Eğitim içinde çapraz doğrulama gerekiyorsa yalnız `GroupKFold(group_id)` kullanılır. [Ö]
- **Eğitim azınlık payı (güvensiz) 0,33** [S, `runs/combined_v1/report.json` `combined.minority_train`]. Sınıf ağırlığı kullanılırsa bütün kollarda aynı kural uygulanır.
- **Sınıra yakın ek örnekleme** yalnız eğitim verisinde yapılabilir; doğrulama doğal dağılımda kalır. M1'in ilk turunda ek örnekleme **yapılmaz**; yapılırsa ayrı kol olarak kaydedilir. [K, v1.3 §11; Ö]
- θ_s = 200 ms ikincil etiketi: Adım 5 için aynı ardışık düzen baştan koşulur ve ayrı raporlanır; iki eşik arasında sonuca bakarak seçim yapılmaz. Adım 7–9 θ'dan bağımsızdır. [K, v1.3 §6.3]

### 1.2 Girdi izin listesi ve yasaklar

- Model girdisi yalnız `feature_schema.json` izin listesindeki alanlardan türetilebilir: `topology_id`, `kappa_id`, `z`, `sigma`, `mask_avail`, `channel_meta`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`. [K, v1.3 §10; S, `feature_schema.json`]
- Türetilmiş özellikler (örneğin h(x̂) enjeksiyonları, |r_N| sıralaması, telemetri–enjeksiyon farkı) yalnız izinli alanların fonksiyonu olabilir; türetme kodu koşu kartında listelenir ve T7 türetilmiş sütunlara da uygulanır. [Ö]
- **Yasak:** bütün kâhin alanları (`x_true`, `h_true`, `z_clean`, `a`, `alpha`, `dispatch`, `load_jitter`, `slack_pq`, olay alanları), bütün etiketler (`y_star*`, CCT/marj alanları, `near_flag`, `c_A`, `mask_true`, `G`), bütün meta alanlar (`attack_family`, `stealth_pass`, `feasible`, `mask_access`, kimlikler, bölme). [K, v1.3 §10; R §10, §12.1]
- İstisnalar yalnız *tanısal* kollarda ve açıkça etiketlenerek: `mask_true` Adım 8'in E kolunda (gerçek maskeyle onarım) [R §12.1, §17]; `attack_family`, `stealth_pass`, `event_type`, `near_flag`, marj alanları yalnız **raporlama katmanlaması** için okunur, model girdisi olmaz. [K, v1.3 §10]

### 1.3 Modüller arası arayüz (R §18, §18.1)

Bütün modüller aynı kanal sırasını ve aynı etiket tanımlarını kullanır. Kanal sırası, Aşama S'nin `channel_meta` dizisidir (beklenen: 82 WLS kanalı + 10 jeneratör telemetrisi = 92; Aşama S teslim edince doğrulanır [Ö]). Etiket yönü: y* 1 güvenli / 0 güvensiz; c_A 1 saldırılı / 0 temiz. [R §5.1, §18.2; K v1.3 §6.3]

| İşlev | Girdi | Asgari çıktı | Üreten adım |
|---|---|---|---|
| `solve_sse(z, sigma, mask_avail, topology_id)` | ölçüm, σ, kullanılabilirlik, topoloji | `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`, Ω diyagonali | Aşama S (Adım 4) |
| `detect_attack(features)` | §4.3 özellik görünümü | `p_A` (skor), `d_A` (karar), eşik kimliği, model sürümü | Adım 7 |
| `localize_channels(features)` | aynı görünüm + kanal başına özellikler | kanal skorları `s_i`, `mask_rep`, belirsizlik, yöntem kimliği | Adım 7 |
| `repair_measurements(z, sigma, mask_avail, mask_rep, topology_id)` | ölçüm ve kestirilen maske | `z_tilde`, `mask_rep_applied`, onarım miktarı, hata modeli `R_eff` diyagonali, `repair_code` | Adım 8 |
| `resolve_sse(z_tilde, R_eff, mask_avail, topology_id)` | onarılmış ölçüm ve etkin kovaryans | `x_hat_post`, `r_post`, `J_post`, `se_code_post`, ‖x̂_post − x̂‖ | Adım 9 |
| `predict_dsa(q, kappa_id)` | §2.3 girdi vektörü | `y_hat`, `p_safe`, model sürümü, `kappa_id` | Adım 5 |

Her çıktı kaydı `record_id`, model/kod SHA'sı, onarım uygulandı bayrağı ve başarısızlık kodunu taşır. Başarısızlık kodları (`sse_nonconv`, `unobservable`, `repair_failed`, `topology_out_of_scope`) fiziksel güvensizlik etiketiyle karıştırılmaz; bu kayıtlar sonraki modüle geçmez ve oranları ayrıca raporlanır. [R §12.1, §14, §18]

### 1.4 Hesap bütçesi, tohumlar, tekrar ve eşit arama bütçesi

- **TDS yok.** M1 yalnız kayıt tablosu üzerinde çalışır (≈ 130.000 kayıt; v1.3 §9 tahmini). CPU yeterli; GPU gerekmez. Toplam tahmini süre ≤ 10 CPU-saat [Ö, doğrulanmadı]. Çalıştırma kapısı (ML_EXPERIMENT_CONTRACT §6): kod SHA'sı, veri dosyası SHA'ları, tohum listesi, bellek/zaman bütçesi, çıktı kökü ve sorumlu koşu kartına yazılmadan koşu başlamaz.
- **Tohumlar:** her kol için sabit liste {20261110, …, 20261114} (IEEE39 nokta tohumu 20261105 ile karışmasın diye kaydırıldı; master plan §4) (5 tohum). Rapor = 5 tohumun ortalaması ve aralığı; grup bootstrap aralığı tohum ortalaması üzerinden. [Ö]
- **Hiperparametre arama:** her öğrenilmiş kol için **aynı bütçe**: 30 rastgele konfigürasyon × 5 tohum, seçim ölçütü doğrulama bölmesinde adıma özgü birincil metrik (§2.5, §4.5). Fiziksel/istatistiksel taban çizgilerinin tek serbest parametresi (eşik) de yalnız eğitim ya da doğrulama bölmesinde, aynı kuralla seçilir. Aramanın tamamı (`hp_trials.jsonl`) saklanır; yalnız en iyi konfigürasyon raporlanmaz. [ML_EXPERIMENT_CONTRACT §4, §7; Ö]
- **Çıktı kökleri:** `runs/m1_dsa_v1/`, `runs/m1_clf_v1/`, `runs/m1_repair_v1/`, `runs/m1_resse_v1/`. Her kökte `manifest.json`, `hp_trials.jsonl`, `report_val.json`, `model_card.md`, model dosyaları ve SHA'ları. Başarısız koşular silinmez. [ML_EXPERIMENT_CONTRACT §7]

### 1.5 Bu veri kümesine özgü ortak riskler ve kontroller

| Risk | Neden önemli | Kontrol (M1) |
|---|---|---|
| **B2 tek kritik makine kısa yolu** | Eğitimde slack P tek başına y*'ı AUC 0,994–0,995 ile ayırıyor [S, `runs/combined_v1/report.json` `b2_train_auc_slackP`]. Öğrenilmiş DSA "P̂_1 eşiği"nden fazlasını öğrenmeyebilir. | Zorunlu P̂_1 ve P_G1 taban çizgileri [K, v1.3 §6.4]; G1 kanal kümesi çıkarılmış ablation (§2.2); saldırı sonuçlarının G1 katmanlaması (M2'ye aktarılır); iddia sınırı "tek kritik makineli IEEE14". |
| **Gürültü kopyası sızıntısı** | Aynı noktanın 4 kopyası farklı bölmelere düşerse etiket ezberlenir. | Bölme grup düzeyinde [K]; T8; M1 kodu `split`'i yalnız `group_id` üzerinden türetir ve çapraz kontrol eder (kopya kimliği ≠ bölme anahtarı). |
| **Saldırı büyüklüğü kısa yolu** | Sınıflandırıcı yalnız ‖Δz/σ‖ öğrenebilir. | Büyüklük olay dağılımından örnekleniyor [K, v1.3 §9]; sonuçlar ‖a/σ‖ ondalık dilimlerine göre katmanlanır; J ve en büyük \|r_N\| taban çizgileri "yalnız büyüklük" referansıdır (§4.2). |
| **Olay türü kısa yolu** | Yük basamağı/N-1 kayıtları yalnız temiz sınıfta olsaydı olay = temiz öğrenilirdi. | Saldırılar her olay türüne bindiriliyor [K, v1.3 §9]; temiz yanlış alarm oranı olay türüne göre (none / drift / loadstep / n1) ayrı raporlanır (§4.5). |
| **Sanal ölçüm σ = 1e-4** | Bara 7 sanal ölçümleri J'yi ve Ω'yı etkiler; Ω_ii ≈ 0 kanallarda r_N tanımsız [K, v1.3 §8]. | r_N'de sanal kanallar hariç [K]; J ve en büyük \|r_N\| sanal kanallar dahil ve hariç iki biçimde hesaplanır, ikisi de özellik olarak denenir (§4.2 ablation); yorumda belirtilir. |
| **DoS'ta NaN** | NaN alan modeller çökmez ama kol başına farklı davranırsa karşılaştırma bozulur. | Bütün kollarda aynı kural: eksik kanal `z_i := h_i(x̂)`, `r_i := 0`, `r_N,i := 0`, `mask_avail` özellik olarak eklenir; GBDT'nin yerleşik NaN yolu **kapalı**. Gözlemlenemeyen kayıt (`se_code = unobservable`) hiçbir modele girmez, sayılır. [R §12.1; Ö] |
| **`feasible = 0` saldırı kayıtları** | Erişim modeli saldırıya izin vermemişse kayıt ne temiz ne saldırılıdır. | Sınıflandırıcı eğitim ve değerlendirmesinden çıkarılır; sayısı raporlanır. [Ö] |
| **SSE yakınsamama** | Son iterasyon değeri geçerli kestirim değildir. | `se_code ≠ ok` kayıtlar Adım 5/7/8 akışına girmez; oran raporlanır. [R §12.1; K v1.3 §8] |

---

## 2. Adım 5 — Temiz öğrenilmiş DSA (R §10)

### 2.1 Araştırma sorusu ve hipotez

**Soru:** Saldırı yokken, gürültülü temiz ölçümlerden elde edilen SSE özellikleri y*'ı (θ = 250 ms) ne kadar iyi tahmin eder ve öğrenilmiş model, önceden sabitlenmiş tek değişkenli fiziksel eşikten daha iyi midir?

**H5 (yanlışlanabilir):** Öğrenilmiş DSA, temiz doğrulama bölmesinde P̂_1 eşik kuralından daha yüksek dengeli doğruluk verir **ve** yanlış güvenli oranı daha yüksek değildir; fark, grup bootstrap %95 aralığının sıfırı dışlamasıyla gösterilir. [K, v1.3 §6.4 geçme tanımı; Ö doğrulama bölmesine uyarlama]

**H5-sıfır (eşit derecede kabul edilebilir sonuç):** Fark yoktur; bu durumda IEEE14'te öğrenilmiş DSA'nın katkısı "yok ya da gösterilemedi" diye raporlanır. B2 nedeniyle bu sonuç beklenebilir [S, AUC 0,994–0,995]; sonuca göre κ, θ ya da vaka değiştirilmez. [K, v1.3 §6.4 kabul]

Kesin yargı M2'deki kilitli testtedir; M1'de H5 yalnız doğrulama bölmesinde ön-sınanır ve rapor edilir.

### 2.2 Karşılaştırma kolları

| Kol | Tanım | Rol | Dayanak |
|---|---|---|---|
| B-P1 | P̂_1 ≥ t ⇒ güvensiz; t eğitim bölmesinde, temiz kayıtlarda, dengeli doğruluğu en büyük yapan değer; eşitlikte küçük t | **Zorunlu fiziksel taban çizgisi** | [K, v1.3 §6.4] |
| B-PG1 | Telemetri P_G1 ≥ t', aynı kural | İkincil taban çizgisi | [K, v1.3 §6.4] |
| B-LR1 | Tek değişkenli lojistik regresyon (P̂_1) | İstatistiksel taban çizgisi; kalibre olasılık referansı | [Ö] |
| M-LR | L2 lojistik regresyon, girdi q_B | İlk öğrenilmiş model | [Ö] |
| M-GB | Gradyan artırmalı ağaç (derinlik 2–4, 50–500 ağaç, öğrenme hızı aranır), girdi q_B | Rehberin "basit ağaç topluluğu" seçeneği | [R §10] |
| M-MLP | Tek/iki gizli katman (16–64 birim), ağırlık sönümü, doğrulamada erken durdurma, girdi q_B | Rehberin "küçük sinir ağı" seçeneği | [R §10] |

**Ablation'lar (yalnız M-GB ve en iyi kol üzerinde):**
- A5-1 Girdi q_A (yalnız x̂) ↔ q_B (x̂ + telemetri) ↔ q_C (q_B + h(x̂) enjeksiyonları): telemetri ve türetilmiş enjeksiyonların katkısı. [R §10 "jeneratör bazındaki üretim bilgisi girdi listesinde özellikle değerlendirilir"]
- A5-2 G1 kanal kümesi çıkarılmış girdi (bara 1 P/Q enjeksiyonu, Line_1 ve Line_2 akışları, G1 telemetrisi, V1 ve x̂'nin bara 1 bileşeni kaldırılır): modelin B2 dışında bilgi kullanıp kullanmadığı. B2'nin kapsamı için tanısal; işletim modeli olarak önerilmez. [Ö; K v1.3 §6.4 G1 kümesi tanımı]
- A5-3 Gürültüsüz h(x*) yerine gürültülü SSE ile eğitim farkı: **yapılmaz**; model yalnız SSE özellikleriyle eğitilir, çünkü çevrimiçi dağılım budur. Kâhin h_true ile eğitim kapalıdır. [R §10; Ö]

### 2.3 Girdi ve çıktı

- **Girdi q_B** (önerilen birincil [Ö], A-M1-2): `x_hat` (27: 13 referanssız açı + 14 V) + `z`'nin 10 jeneratör telemetri kanalı (P, Q × 5) + `kappa_id` (tek κ olduğu için sabit; model kartında yazılır [R §10]) + `topology_id` (eğitimde sabit = taban topoloji, çünkü yalnız G = 1). `sigma`, `J`, `r_N` DSA girdisi değildir; onlar Adım 7'nin bilgisidir [Ö].
- **Yasak:** CCT, marj, `near_flag`, `alpha`, `dispatch`, `x_true`, `h_true`, `z_clean`. [R §10; K v1.3 §10]
- **Çıktı:** `p_safe ∈ [0, 1]`, `y_hat ∈ {0, 1}` (eşik §2.5), model sürümü, `kappa_id`.
- **Eğitim kümesi:** yalnız temiz (`c_A = 0 ∧ dos = 0`; master plan §4), G = 1, `se_code = ok` kayıtlar (T9). N-1 noktaları (G = 0) DSA'ya girmez. [K, v1.3 §6.3, §12 T9]

### 2.4 Metrikler, eşikler ve kabul

| Metrik | Düzey | Kabul |
|---|---|---|
| Dengeli doğruluk (BA) | Birincil | H5: B-P1'den yüksek (grup bootstrap) → "geçti"; değilse "geçmedi", rapor |
| **Yanlış güvenli oranı** (y* = 0, ŷ = 1): N_FS / N_güvensiz **ve** N_FS / N_güvenli-tahmin, paydalar açık | Birincil (güvenlik) | B-P1'den yüksek olmamalı; payda sıfırsa "tanımsız" |
| Yanlış güvensiz oranı | İkincil | Rapor |
| AUC, PR-AUC | İkincil | Rapor |
| Sınıra yakın alt kümede (\|M\| < 20 ms) BA ve karışıklık matrisi | İkincil | Rapor; `near_flag` yalnız katmanlama [R §17.1] |
| Kalibrasyon: Brier, ECE (10 kutu), güvenilirlik eğrisi | İkincil | Doğrulama bölmesinde *ölçülür*, uydurulmaz (§1.1); rapor [R §10 "yüksek softmax garanti değildir"] |
| Gürültü kopyaları arasında karar tutarsızlığı (4 kopyanın en az birinde farklı ŷ) | İkincil | Rapor; sınıra yakın noktalarla ilişkisi verilir |

- **Karar eşiği:** `p_safe` eşiği doğrulama bölmesinde, "yanlış güvenli oranı ≤ B-P1'in doğrulama değeri" kısıtı altında BA'yı en büyük yapan değer; kısıt sağlanamıyorsa 0,5 ve durum raporlanır. Eşik dondurulur ve M2'ye aktarılır. [Ö]
- **Sayısal kabul eşiği verilmez** (örneğin "BA ≥ 0,95"): B2 nedeniyle tek değişkenli eşik zaten ≈ 0,97 doğruluk mertebesindedir (pilot, [S, `runs/pilot_v1/b2_stats.json`]); mutlak eşik bilgi vermez. Tek bağlayıcı ölçüt taban çizgisine göre fark ve yanlış güvenli oranıdır. [Ö]

### 2.5 Hesap, tohum, arama

§1.4 kuralları. Eğitim verisi 1.800 nokta × 4 kopya = 7.200 satır; her kol dakikalar mertebesinde. θ_s = 200 ms için aynı arama baştan yinelenir (ikincil, ayrı rapor). [K, v1.3 §6.3]

### 2.6 Bu adıma özgü riskler

- Gürültülü kopyalarda sınıra yakın noktaların etiketi değişmez ama x̂ değişir; model bu noktaları "gürültü" olarak öğrenebilir. Kontrol: kopya tutarsızlık metriği; sınıra yakın alt küme raporu.
- Doğrulama bölmesinde eşik seçimi doğrulama metriklerini iyimser yapar. Kontrol: M1 raporu "seçim bölmesi" olduğunu açıkça yazar; kesin değer M2 test.
- Telemetri (q_B) saldırı altında A8 kararına göre tutarlı değiştirilebilir ya da değiştirilmeyebilir; bu M2'de saldırı etkisini belirler. M1'de yalnız temiz veri olduğu için etkisi yoktur, ama girdi seçimi A8'den bağımsız dondurulmalıdır. [A]

### 2.7 Teslim ve kapı

**Teslim:** `runs/m1_dsa_v1/`: dondurulmuş DSA modeli (dosya SHA'sı), eşik, `model_card.md` (girdi listesi, kapsam: IEEE14 taban topoloji, κ1, α ∈ [0,9; 1,2], tek kritik makine sınırı), B-P1/B-PG1 eşikleri (t, t'), doğrulama raporu (bütün kollar, ablation'lar, bootstrap aralıkları), θ_s raporu, T7/T9 çıktıları.

**Kapı (süreç):** T7 pozitif + negatif geçti; T9 geçti; test bölmesine erişilmediği kod denetimiyle gösterildi (yükleme katmanı `split == 'test'` satırlarını hiç okumaz; günlükte satır sayıları); 5 tohum + 30 deneme tamamlandı; bütün kollar aynı veri ve bütçeyle koştu. **Kapı bilimsel sonuca bağlı değildir**: H5 geçmese de model dondurulur ve M2'ye geçilir (sonraki karşılaştırmaların sabit referansı budur [R §10]). [Ö]

### 2.8 Bilinçli erteleme

- CCT regresyonu (R §10.1): yapılmaz; CCT ve marj saklı, ileride aynı veriyle [K].
- Sınıra yakın ek örnekleme: ilk turda yok.
- Daha büyük modeller, özellik mühendisliği, birden fazla κ: kapsam dışı [R §10 "model karmaşıklığını artırmadan"].

---

## 3. Adım 6 — Saldırılı eşlenik veri: yalnız arayüz (R §11)

Veri Aşama S'de üretilir. M1'in beklediği alanlar ve roller (v1.3 §9–§10): her temiz kaydın eşleniği `z = z_clean + a`, erişim kümesi dışında a = 0 (T4); `c_A`, `mask_true` (etiket); `attack_family ∈ {C1, C2, C2o, C3, D1, D2, D3}`, `access_model`, `feasible`, `stealth_pass`, `mask_access` (meta); `mask_avail` (özellik; DoS'ta NaN ile tutarlı, T6); SSE çıktıları saldırılı ölçümden yeniden hesaplanmış. y* değişmez [R §11]. **M1, A8 ve A9 kararlarının sonucunu veri alanlarından okur; kendi varsayımı koymaz.** Aşama S'nin bu şemadan sapması hâlinde bu belge güncellenir ve sapma kaydedilir. [Ö]

---

## 4. Adım 7 — İkili saldırı sınıflandırıcısı ve kanal belirleme (R §12, §12.1)

### 4.1 Araştırma sorusu ve hipotezler

**Soru:** SSE tabanlı özelliklerden öğrenilen bir sınıflandırıcı, klasik kötü veri tespitinin (BDD) kaçırdığı sinsi saldırıları, temiz fiziksel değişimleri saldırı saymadan yakalayabilir mi? Yakalarsa hangi kanallar bozulmuş diyebilir mi?

- **H7a (tespit):** `stealth_pass = 1` olan C3 (ve C2) kayıtlarında öğrenilmiş sınıflandırıcı, temiz doğrulama yanlış alarm oranı %5'e sabitlendiğinde, BDD taban çizgilerinden (J χ² ve en büyük \|r_N\|) daha yüksek yakalama oranı verir (grup bootstrap). Keşif: BDD bu kayıtlarda tanım gereği AUC ≈ 0,50 [keşif kaydı, kanıt değil; `exploration/clf_smoke/run_lj05/results.txt`]; MLP'nin ≈ 0,78–0,81'i mantıksız hedeflerden geliyordu [S]. C3 bu kısa yolu kapattığı için H7a'nın **yanlışlanması gerçek bir olasılıktır**.
- **H7b (olay ayrımı):** Yanlış alarm oranı olay türüne göre (none / drift / loadstep / n1) anlamlı farklılaşmaz; farklılaşırsa olay türü kısa yolu var sayılır ve raporlanır. [R §12, §19]
- **H7c (yer belirleme):** Öğrenilmiş kanal skoru, \|r_N\| sıralamasından daha yüksek kanal kesinliği ve duyarlılığı verir (`stealth_pass = 1` kayıtlarında). [R §12.1]

Sınıflandırıcının hedefi c_A'dır; y* hedef değildir [R §12]. Dört veri grubu (c_A × y*) sınıflandırıcıyı dört sınıflı yapmaz [R §18.2].

### 4.2 Karşılaştırma kolları

| Kol | Tanım | Rol |
|---|---|---|
| B-J | J ≥ χ²_{m−n}(1 − α) testi; α doğrulama temiz kayıtlarında %5 yanlış alarm verecek biçimde | **Zorunlu BDD taban çizgisi** [R §9, §11] |
| B-LNR | En büyük \|r_N\| ≥ c; c aynı kural (v1.3'teki "r_N > 3" yalnız kalite işareti [K, v1.3 §8]) | **Zorunlu BDD taban çizgisi** |
| B-TEL | Telemetri–enjeksiyon tutarsızlığı: bara 1 ve 8'de \|P̂_inj − P_tel\|/σ (A8'e bağlı; A8 "tutarlı değiştir" derse bu kol bilgi taşımaz) | Fiziksel taban çizgisi [K, v1.3 §9 N5] |
| M-LR | L2 lojistik regresyon, görünüm V-res | İlk öğrenilmiş model |
| M-GB | Gradyan artırmalı ağaç, görünüm V-res ve V-full | Birincil öğrenilmiş aday |
| M-MLP | Küçük MLP, görünüm V-full | Keşifteki en iyi aile [S] |

**Özellik görünümleri** (hepsi izin listesinden [K]):
- V-res: `r_N` (sanal kanallar hariç), `J`, `J` sanal kanallar hariç, `iters`, `mask_avail`, en büyük ve ikinci büyük \|r_N\| ve kanal grubu (V / P-inj / Q-inj / P-flow / Q-flow / telemetri) bazında \|r_N\| özetleri.
- V-full: V-res + `x_hat` + `z` + h(x̂) + telemetri–enjeksiyon farkları (bara 1, 8) + `topology_id`.
- V-z: yalnız `z` (artıksız): keşifte C2'de 0,78–0,81 veren görünüm; mantıksız hedef kısa yolunun C3'te kapanıp kapanmadığını gösterir [keşif kaydı, kanıt değil; `results.txt` "MLP view=zonly"].

**Ablation'lar:** V-res'ten J'nin çıkarılması; sanal kanalların J'ye dahil/hariç olması; telemetri farklarının çıkarılması; `topology_id`'nin çıkarılması (N-1 kayıtlarında yanlış alarmı etkiler).

**Eğitim kümesi:** Temiz (c_A = 0; bütün olay türleri, N-1 dahil, G'den bağımsız) ve saldırılı (`feasible = 1`) kayıtlar, `se_code = ok`. DoS'ta (§4.6) kayıt gözlemlenebilirse akışa girer. [Ö; A-M1-9]

**Aile bazında eğitim kuralı:** Tek sınıflandırıcı bütün FDIA ailelerinin birleşimiyle eğitilir (C1 + C2 + C2o + C3). Yalnız C1 ile eğitilmiş bir model "kolay saldırılarla yüksek doğruluk" uyarısına girer [R §12]. C2o (kâhin tabanlı saldırı) eğitimde **bulunur** ama tek başına rapor edilir; gerçekçi iddialar C2/C3 üzerinden yapılır [K, v1.3 §9]. Bir saldırı türündeki sonuç diğerine taşınmaz [ML_EXPERIMENT_CONTRACT §4].

### 4.3 Girdi ve çıktı

Girdi: §4.2 görünümleri; yasaklar §1.2. Çıktı: `p_A`, `d_A` (eşik §4.5), eşik kimliği, model sürümü; `localize_channels` için kanal skorları `s_i` (92 boyut), `mask_rep`, belirsizlik. `p_A` kalibre edilmedikçe olasılık değildir [R §5.1].

### 4.4 Kanal belirleme (R §12.1)

| Kol | Tanım |
|---|---|
| L-LNR | \|r_N,i\| sıralaması; eşik c_L doğrulamada seçilir | Taban çizgisi |
| L-RES-GB | Kanal başına özellik (\|r_N,i\|, r_i/σ_i, kanal grubu, bara/dal komşuluk özetleri) ile kanal düzeyi ikili GBDT; hedef `mask_true,i` | İlk öğrenilmiş yöntem |
| L-MULTI | Çok etiketli küçük MLP (92 çıkış), hedef `mask_true` | İkincil |
| L-REGION | Erişim modelinden bağımsız sabit "onarım bölgesi" (örneğin G1 kümesi): kanal bazlı yöntem başarısızsa yedek | Tanısal [R §12.1] |

- Kanal maskesi karar kuralı: `mask_rep,i = 1 ⇔ s_i ≥ c_L`, c_L doğrulamada kanal F1'i en büyük yapan değer; ayrıca en çok K kanal (K ∈ {3, 5, 8}) kısıtı denenir [Ö].
- Üç maske ayrı tutulur: `mask_access` (erişim), `mask_true` (gerçek), `mask_rep` (onarım); `mask_true` yalnız eğitim hedefi ve ölçüm içindir [R §12.1].
- Yer belirleme yalnız `d_A = 1` kayıtlarında çağrılır; temiz kayıtta yanlış maske "temiz kanal zararı" olarak ayrıca ölçülür.

### 4.5 Metrikler, eşikler ve kabul

| Metrik | Düzey | Kabul |
|---|---|---|
| Yakalama oranı @ temiz yanlış alarm %5 (eşik doğrulama temiz kayıtlarında sabitlenir), **aile × erişim modeli × `stealth_pass`** katmanlı | Birincil | H7a: C3 (`stealth_pass = 1`) için öğrenilmiş > BDD (bootstrap); değilse "geçmedi", rapor |
| AUC, PR-AUC (aile bazında) | İkincil | C1: AUC ≥ 0,95 beklenir (keşifte ≈ 1,00 [S]); altındaysa veri ya da kod hatası aranır |
| Temiz yanlış alarm oranı: olay türü (none / drift / loadstep / n1) ve G1-dokunan/dokunmayan saldırı katmanları | Birincil (H7b) | Rapor; olay türleri arasında bootstrap aralıkları ayrışıyorsa kısa yol uyarısı |
| ‖a/σ‖ ondalık dilimlerine göre yakalama | İkincil | Rapor (büyüklük kısa yolu) |
| Kanal kesinliği, duyarlılığı, F1; temiz kanalın yanlış seçilme oranı; kaçırılan saldırılı kanal oranı | Birincil (H7c) | Rapor + bootstrap; L-LNR ile fark |
| Yakınsamayan / gözlemlenemeyen kayıt oranı (aile bazında) | Zorunlu rapor | [R §12.1] |

- **Çalışma noktası:** Birincil çalışma noktası temiz doğrulama yanlış alarmı %5 [Ö; keşifle aynı, A-M1-8]. İkincil olarak %1 ve %10 raporlanır. Eşikler test kümesinde ayarlanmaz [R §12 teslim].
- **Mutlak kabul eşiği verilmez** (C2/C3 için): sinsi saldırıda ulaşılabilir tavan bilinmiyor; sonuç BDD'ye göre fark olarak raporlanır.

### 4.6 DoS (D1–D3) ile ilişki [A-M1-1]

DoS'un *varlığı* `mask_avail`'den doğrudan gözlenir; öğrenilecek bir şey yoktur. Önerilen kural [Ö]: sınıflandırıcının hedefi **FDIA varlığıdır**. D1/D2 kayıtları (yalnız kayıp, FDIA yok) `c_A`'nın FDIA bileşeni bakımından temizdir ve eğitimde temiz sınıfta, eksik kanal örüntüsüyle yer alır; D3 kayıtları saldırılıdır. Böylece "kanal kaybı = saldırı" kısa yolu kapanır ve D3'te eksik kanal altında FDIA tespiti ölçülür. Bu kural A9 ve Aşama S'nin `c_A` tanımıyla çelişirse Aşama S'nin tanımı esas alınır ve bu bölüm düzeltilir. Gözlemlenemeyen D2 kayıtları (`unobservable`) akışa girmez, oranı raporlanır [K, v1.3 §8].

### 4.7 Bu adıma özgü riskler

- **Sanal ölçüm etkisi:** σ = 1e-4 kanallar J'nin serbestlik derecesini ve dağılımını etkiler; T3 (χ² uyumu) Aşama S'de geçmeli. Sınıflandırıcıda J'nin iki biçimi denenir (§4.2). [K, v1.3 §8; Ö]
- **Telemetri tutarlılığı (A8):** A8 "telemetri saldırıyla tutarlı değiştirilir" derse B-TEL ve telemetri fark özellikleri bilgi taşımaz; "değiştirilmez" derse G1'e dokunan saldırılar kendini ele verir ve sonuç iyimser olur. İki durumda da rapor A8 kararını başlıkta taşır. [K, v1.3 §9 N5; A]
- **Erişim modeli kısa yolu:** 3–4 RTU erişimli saldırılar belirli kanal kümelerinde yoğunlaşabilir; yakalama erişim modeline göre katmanlanır.
- **Sınıf dengesi:** Nokta başına ≈ 5 saldırılı / 1 temiz kayıt [K, v1.3 §9 tahmini]; eğitimde temiz sınıf ağırlıklandırılır (bütün kollarda aynı), doğrulama metrikleri ağırlıksızdır.

### 4.8 Teslim ve kapı

**Teslim:** `runs/m1_clf_v1/`: dondurulmuş sınıflandırıcı ve kanal belirleyici (SHA), eşikler (%5 çalışma noktası, c_L, K), bütün kolların doğrulama raporu (aile × erişim × stealth × olay türü × G1 katmanları, bootstrap), ablation'lar, eşik duyarlılık eğrileri, yakınsamama oranları, `model_card.md`.

**Kapı (süreç):** T7 türetilmiş sütunlar dahil geçti; `feasible = 0` ve `unobservable` sayıları raporlandı; BDD taban çizgileri aynı eşik kuralıyla koştu; test okunmadı (kod denetimi). H7a geçmese de en iyi öğrenilmiş kol ve BDD'ler dondurulup M2'ye aktarılır: M2'deki C ve D deneyleri hangi tespitçiyle koşacaksa burada belirlenir ve değiştirilmez. [Ö]

### 4.9 Bilinçli erteleme

Snapshot çifti / geçmiş fark özellikleri (yalnız yan deney, V5 [K]); DoS parametre taraması; kalibre `p_A` (M2 Tscore'un işi); bilinmeyen saldırı ailesiyle stres testi (M2).

---

## 5. Adım 8 — Şüpheli ölçümlerin onarımı (R §13)

### 5.1 Araştırma sorusu ve hipotez

**Soru:** Kestirilen onarım maskesiyle, şebeke modeline dayalı onarım, saldırılı SSE kestirimini gerçek duruma yaklaştırır mı ve temiz kanallara zarar verir mi?

**H8:** Doğrulama bölmesinde, `d_A = 1` olan saldırılı kayıtlarda şebeke modeliyle onarım (R1) + yeniden SSE, onarımsız akışa (R0) göre ‖x̂ − x*‖ (normalize) hatasını düşürür ve onarılan kanallarda ‖(z̃ − z_clean)/σ‖ hatası, saldırı büyüklüğü ‖a/σ‖'dan küçüktür. Kötüleşen kayıt oranı da sonuçtur; "her örneği iyileştirme" beklenmez. [R §13.6, §20]

**H8-tanısal (E kolu):** Gerçek maskeyle (`mask_true`) onarım, kestirilen maskeyle onarımdan ne kadar iyidir? Fark, kanal belirleme hatasının maliyetidir. [R §12.1, §17 deney E]

### 5.2 Karşılaştırma kolları

| Kol | Tanım | Rol |
|---|---|---|
| R0 | Onarım yok; saldırılı x̂ kullanılır | Korumasız referans [R §17 deney B] |
| **R1** | Şebeke modeliyle onarım: `mask_rep` kanalları çıkarılır; kalan küme U'nun gözlemlenebilirliği sınanır; x̂_U = WLS(U); her şüpheli kanal için z̃_i = h_i(x̂_U); onarım miktarı ve belirsizlik saklanır | **Zorunlu ilk yöntem** [R §13.2, §13.6] |
| R1w | Şüpheli kanallar çıkarılmak yerine ağırlığı düşürülür (σ_i × w, w ∈ {3, 10}) | R1 varyantı [R §13.2 madde 1] |
| R1-E | R1, `mask_true` ile | Tanısal üst sınır (gerçek maske ≠ gerçek değer [R §12.1]) |
| R1-A | R1, `mask_access` ile (erişim kümesinin tamamı onarılır) | Tanısal: "erişim biliniyorsa" senaryosu [Ö] |
| R2 (ertelenmiş) | Öğrenilmiş / fizik kısıtlı onarım (GAN ya da basit regresör) | R1 kapısından sonra, ayrı ön kayıtla [R §13.3–§13.6; A-M1-4] |

**Ablation'lar:** R1'de gözlemlenebilirlik yetersizse ne yapıldığı (onarım reddi vs L-REGION yedek maske); maske boyutu K'nın etkisi; DoS ile birleşik (D3) onarım.

### 5.3 Girdi, çıktı ve hedef

- **Girdi:** `z` (saldırılı/eksik), `sigma`, `mask_avail`, `mask_rep` (Adım 7 çıktısı), `topology_id`, `channel_meta`. Kullanımda `z_clean`, `a`, `x_true`, `h_true`, `mask_true` **yoktur** (R1-E hariç). [R §13 girdi]
- **Çıktı:** `z_tilde` (yalnız `mask_rep` kanalları değişir: z̃_i = (1 − m_i) z_i + m_i ẑ_i [R §13.3 maske formülü]), `mask_rep_applied`, onarım miktarı (z̃ − z)/σ, hata modeli `R_eff` diyagonali (§6), `repair_code ∈ {ok, unobservable, rejected}`.
- **Hedef tanımı [A-M1-3]:** Rehber iki hedefi ayırır [R §13.5]. Önerilen: **birincil hedef saldırısız gürültülü ölçüm `z_clean`** (onarımın amacı saldırıyı geri almak; gürültü azaltma hedeflenmez); gürültüsüz `h_true`'ya göre hata **ikincil** olarak raporlanır. R1 yapısı gereği h(x̂_U) üretir; iki hedefe göre farkı ayrıca yorumlanır. [Ö]

### 5.4 Metrikler ve kabul

| Metrik | Düzey | Kabul |
|---|---|---|
| Onarılan kanallarda ‖(z̃ − z_clean)/σ‖ (ortalama ve kanal başına); aynı kanallarda onarım öncesi ‖a/σ‖ ile oranı | Birincil | H8: oran < 1 (bootstrap); değilse "geçmedi", rapor |
| Temiz kanallara zarar: `mask_rep` ∧ ¬`mask_true` kanallarında \|z̃ − z_clean\|/σ | Birincil | Rapor; R1'de maske dışı kanallar değişmediği için zarar = yanlış seçilen kanalların bozulması |
| Kaçırılan saldırılı kanal oranı (¬`mask_rep` ∧ `mask_true`) ve bu kanallarda kalan \|a/σ\| | Birincil | Rapor |
| Gözlemlenebilirlik kaybı / onarım reddi oranı (aile × erişim modeli; özellikle G1 kümesi çıkarıldığında) | Zorunlu rapor | [R §13.2 madde 2] |
| Kötüleşen kayıt oranı (‖x̂_post − x*‖ > ‖x̂ − x*‖) ve nedenleri | Zorunlu rapor | [R §20] |
| R1-E ile R1 farkı | Tanısal | Rapor |

Mutlak eşik yoktur; kabul, R0'a göre fark ve kötüleşme oranıyla ifade edilir.

### 5.5 Bu adıma özgü riskler

- **G1 kanallarının çıkarılması:** B2 nedeniyle DSA'yı etkileyen saldırılar G1 kümesini hedefler; bu küme çıkarılınca bara 1 gözlemlenebilirliği telemetriye ve komşu akışlara kalır. Gözlemlenebilirlik sayısal rank ile sınanır; "benzersiz onarım" varsayılmaz [R §13.2].
- **D3 (FDIA + DoS):** Eksik kanal + çıkarılan kanal gözlemlenebilirliği daha sık bozar; oran ayrı raporlanır.
- **Sanal ölçüm:** Bara 7 sanal ölçümleri hiçbir maskeye girmez (saldırılamaz, onarılmaz) [K, v1.3 §7].
- **Onarım kalıntısı:** Sinsi saldırı kısmen kaçırılmışsa z̃ modelle tutarlı ama yanlış kalır; fiziksel uyum doğruluk kanıtı değildir [R §13.4]. Bu yüzden Adım 9'un "yapay güven" sınaması zorunludur.

### 5.6 Teslim ve kapı

**Teslim:** `runs/m1_repair_v1/`: `repair_measurements` uygulaması (girdi–çıktı sözleşmesi, SHA), doğrulama raporu (R0, R1, R1w, R1-E, R1-A; aile × erişim × stealth × G1 katmanları), gözlemlenebilirlik ve kötüleşme oranları, hata/belirsizlik tablosu (§6'ya girdi).

**Kapı (süreç):** Gerçek bir yeniden oluşturma hesabı gösterildi (en az bir kayıtta R §13.1 tarzı açıklamalı örnek); maske hatası ve bilgi yetersizliği testleri koştu; bütün kollar aynı kayıtlarda [R §13.6 teslim]; kullanım kolunda `mask_true` okunmadı (kod denetimi).

### 5.7 Bilinçli erteleme (A-M1-4)

GAN / fizik kısıtlı öğrenilmiş onarım (R2): R1 kapısından sonra, ayrı ön kayıtla; mimari, kayıp ağırlıkları, hedef türü ve belirsizlik yöntemi o kayıtta tanımlanır [R §13.6]. Gerekçe: R1 çalışmadan GAN'ın katkısı ölçülemez; proje/kitap bölümü GAN'ı gerektiriyorsa R2 ön kaydı M1 sonunda açılır.

---

## 6. Adım 9 — Yeniden SSE ve belirsizlik aktarımı (R §14)

### 6.1 Araştırma sorusu ve hipotez

**Soru:** Onarılmış ölçümlerle yeniden SSE, onarım belirsizliğini doğru ağırlıkla taşır mı; yoksa aynı bilgiyi iki kez sayıp yapay güven mi üretir?

**H9:** Onarım hatasından türetilen `R_eff` ile yeniden SSE, özgün σ ile yeniden SSE'ye göre (i) durum hatasını artırmaz ve (ii) onarım sonrası J dağılımını temiz χ² dağılımına yapay olarak yaklaştırmaz (onarılmış kayıtların J_post dağılımı, temiz kayıtların J dağılımından "daha iyi" çıkmaz). [R §14]

### 6.2 Karşılaştırma kolları

| Kol | Tanım | Rol |
|---|---|---|
| S0 | x̂_U ana sonuç; yeniden SSE yok | Taban çizgisi [R §14 "x̂_U ana sonuç olarak korunabilir"] |
| S1 | Yeniden SSE, onarılan kanallarda özgün σ_i | Naif; aşırı ağırlıklandırma örneği [R §14 açıklamalı örnek] |
| **S2** | Yeniden SSE, onarılan kanallarda σ_eff,i = **eğitim** bölmesindeki onarım hatasının (z̃ − z_clean) kanal grubu bazında standart sapması; diyagonal | Önerilen birincil [R §14 "R_eff bağımsız doğrulama hatalarından"] |
| S2-s | S2 ile σ_eff ölçeği × {0,5; 2; 4} | Duyarlılık (diyagonal yaklaşımın yaklaşık olduğu belirtilir [R §14]) |
| S3 (ertelenmiş) | Onarım–özgün ölçüm korelasyonunu modelleyen tam kovaryans | Ertelenir |

**Ablation:** σ_eff'in kanal grubu bazında değil tek ortak değer olması.

**Not (sızıntı):** σ_eff doğrulama bölmesinden kestirilir ve aynı bölmede değerlendirilirse iyimserdir. Kural [Ö]: σ_eff **eğitim bölmesinin** onarım hatalarından kestirilir (onarım yöntemi öğrenilmemiş R1 olduğu için eğitim bölmesi onarım için "görülmemiş" sayılır; kanal belirleyici eğitimde görüldüğü için maske hatası iyimser olabilir, bu belirtilir); doğrulama bölmesinde değerlendirilir. Alternatif: GroupKFold ile eğitim-dışı maske. [A-M1-6]

### 6.3 Girdi ve çıktı

Girdi: `z_tilde`, `R_eff`, `mask_avail`, `topology_id`. Çıktı: `x_hat_post`, `r_post`, `r_N,post`, `J_post`, `iters_post`, `se_code_post`, ‖x̂_post − x̂‖, ‖x̂_post − x̂_U‖. Yakınsamayan yeniden SSE DSA'ya geçmez; oran raporlanır [R §14].

### 6.4 Metrikler ve kabul

| Metrik | Düzey | Kabul |
|---|---|---|
| Durum RMSE: ‖x̂_post − x*‖ (açı ve V ayrı) — S0, S1, S2 | Birincil | H9(i): S2 ≤ S1 (bootstrap); S0 ile fark rapor |
| J_post dağılımının temiz J dağılımıyla karşılaştırılması (kantil tablosu; KS) | Birincil (yapay güven) | H9(ii): S1'de J_post'un temiz dağılımın altına "kayması" beklenir ve kusur olarak raporlanır; S2'de kaymıyorsa geçti |
| Yeniden SSE yakınsamama oranı | Zorunlu rapor | |
| Değişim büyüklüğü ‖x̂_post − x̂‖ ile gerçek hata arasındaki ilişki | İkincil | Rapor (Tscore'a `q_rep` girdisi için) |
| DSA girdi farkı: P̂_1,post − P̂_1,true (B2 nedeniyle en kritik tek değişken) | İkincil | Rapor; M2'de DSA kararına etkisi ölçülür |

### 6.5 Bu adıma özgü riskler

- Onarılan kanallar x̂_U'dan türetildiği için küçük artık tasarım gereğidir; S1'in "temiz görünen" J'si başarı değildir [R §14].
- Diyagonal R_eff, onarımlar arası korelasyonu yok sayar; yaklaşık olduğu yazılır, S2-s duyarlılığı verilir.
- DoS kanalları (NaN) yeniden SSE'de de dışarıda kalır; `mask_avail` korunur.

### 6.6 Teslim ve kapı

**Teslim:** `runs/m1_resse_v1/`: `resolve_sse` uygulaması, σ_eff tablosu (kaynak bölme ve kestirim kodu), S0–S2(-s) doğrulama raporu, J_post kantil tabloları, yakınsamama oranları, belirsizlik varsayımlarının listesi.

**Kapı (süreç):** Yapay güven sınaması koştu ve raporda yer aldı [R §14 teslim]; σ_eff kestiriminde doğrulama/test bölmesi kullanılmadı; M2'ye aktarılacak zincir (tespitçi → yer belirleyici → R1 → S2 → DSA) tek bir `chain_manifest.json` ile dondurulur.

---

## 7. M1 tamamlanma ölçütü ve M2'ye devir

M1 tamamlanmış sayılır, ancak şunlar birlikte varsa [Ö]:
1. Dört adımın dondurulmuş bileşenleri ve SHA'ları `chain_manifest.json`'da; her bileşen için model kartı.
2. Her adımda zorunlu taban çizgileri aynı veri ve bütçeyle koşmuş; ablation'lar raporlanmış; bütün hiperparametre denemeleri saklı.
3. Doğrulama raporları grup bootstrap aralıklarıyla; gürültü kopyası ve grup düzeyi kuralları günlükle gösterilmiş.
4. Test bölmesine erişilmediğini gösteren kod denetimi (yükleme katmanı günlüğü + bağımsız betik) ve kalibrasyon bölmesine M1'de hiç erişilmediğinin kaydı (ECE/Brier doğrulamada).
5. H5, H7a–c, H8, H9 için doğrulama bölmesi ön sonuçları "geçti / geçmedi / tanımsız" olarak yazılmış; geçmeyenler saklanmamış.
6. Gate (gate-reviewer) PASS. Uygulayan ajan kritik son değerlendirmenin tek denetçisi olamaz [ML_EXPERIMENT_CONTRACT §7].

M2'ye devredilen: `chain_manifest.json`, bütün eşikler (DSA p_safe eşiği, tespit %5 çalışma noktası, c_L, K, σ_eff), doğrulama raporları, açık kalan A-M1 kararlarının sonuçları. M2, A–E deneylerini (R §17) kilitli testte bu sabit zincirle koşar; M1 bileşenleri test sonucuna göre değiştirilmez.

---

## 8. Açık kararlar (kullanıcı) [A]

| # | Konu | Öneri [Ö] | Etki |
|---|---|---|---|
| A-M1-1 | DoS kayıtlarında sınıflandırıcı hedefi | Hedef = FDIA varlığı; D1/D2 temiz sınıfta eksik kanal örüntüsüyle; D3 saldırılı (§4.6). Aşama S'nin `c_A` tanımıyla uyumlanır | Adım 7 eğitim kümesi |
| A-M1-2 | DSA birincil girdi | q_B (x̂ + jeneratör telemetrisi); q_A ve q_C ablation | Adım 5; A8 ile etkileşir |
| A-M1-3 | Onarım hedefi | Birincil `z_clean` (gürültülü, saldırısız); `h_true` ikincil | Adım 8 metrikleri, σ_eff |
| A-M1-4 | GAN / öğrenilmiş onarım zamanı | R1 kapısından sonra ayrı ön kayıt; M1'de yok | Kapsam, süre |
| A-M1-5 | Kalibrasyon bölmesinin M1'deki kullanımı | Kullanılmaz; ECE/Brier doğrulamada ölçülür; kalibratör uydurma Tscore'a (M2) saklı; DSA eşiği doğrulamada | Sızıntı yönetimi |
| A-M1-6 | σ_eff'in kestirildiği bölme | Eğitim bölmesi onarım hataları; doğrulamada değerlendirme | Adım 9 |
| A-M1-7 | Hiperparametre bütçesi | 30 konfigürasyon × 5 tohum, kol başına eşit | Süre |
| A-M1-8 | Tespit çalışma noktası | Temiz doğrulama yanlış alarmı %5 (ikincil %1, %10) | Adım 7, M2 C/D deneyleri |
| A-M1-9 | N-1 (G = 0) kayıtlarının sınıflandırıcı/onarım eğitiminde bulunması | Evet (olay türü kısa yolunu kapatır; `topology_id` özellik); DSA'da hayır (T9) | Adım 7–9 |
| A-M1-10 | θ_s = 200 ms ikincil ardışık düzeni M1'de koşmak | Evet, yalnız Adım 5 için; rapor ayrı | Süre, rapor |
| A-M1-11 | M1 kapısının bilimsel sonuca bağlı olmaması | Kapı süreç kapısıdır; H5/H7/H8/H9 geçmese de zincir dondurulur ve M2'ye geçilir | Karar akışı |

---

## 9. Bu taslakta doğrulanmayan noktalar

- Aşama S'nin kanal sayısı (92), `c_A`'nın DoS'taki anlamı ve `feasible` alanının biçimi: Aşama S taslağı görülmedi; v1.3 §7–§10'dan türetildi.
- Hesap süresi tahmini (≤ 10 CPU-saat) ölçülmedi.
- Keşif AUC'leri (`exploration/clf_smoke/run_lj05/results.txt`) keşif kaydıdır, kanıt değildir [K, v1.3 §15]; yalnız hipotez gerekçesi olarak kullanıldı.
- B2 AUC değerleri eğitim bölmesinden alınmıştır [S]; test bölmesi için hiçbir değer okunmadı.
