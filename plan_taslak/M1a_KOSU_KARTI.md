# M1-a koşu kartı — temiz öğrenilmiş DSA (rehber Adım 5)

**Durum:** v0.5 (dondurulan sürüm), 3 Kasım 2026, kök ajan. Gate turu 1: BLOCK (B1–B7, N1–N10); turu 2: BLOCK (yalnız B8; N11–N17); turu 3: **PASS** (N18, N19 işlendi). v0.4: kullanıcı kararları (§3) işlendi; A-M1-11 önerilenden farklı (H5'e bağlı kapı, §13). Gate turu 4: BLOCK (B9: sapma kaydı ve öncelik istisnası) → §14 D6, öncelik istisnası, N20, N21 işlendi. v0.3 B8'i (Δ_FS payı kaldırıldı) ve N11–N17'yi işler (değişiklik izi §15). Gate PASS ve kullanıcı kararlarından sonra `on_kayit/EK_M1a_KOSU_KARTI.md` olarak dondurulur. Dondurulana kadar hiçbir model eğitilmez ve doğrulama bölmesinde hiçbir metrik hesaplanmaz.

**Bağlayıcı üst belgeler:** `MASTER_PLAN_IEEE14.md` v0.3 (§3, §4); `plan_taslak/M1_modelleme_5_9.md` (SHA `00bb7ee1a3807170…`) §1, §2; `docs/ML_EXPERIMENT_CONTRACT.md`; `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` §6.3, §6.4, §10; `feature_schema_1.3.0.json` (SHA `b6cc2516…`). Çelişkide master plan → M1 taslağı → bu kart; istisna: açık kullanıcı kararı ([K]) üst belgedeki öneriye ([Ö]) üstündür (kök `AGENTS.md` kural 5). Bu kartın M1 taslağından bilinçli ayrıldığı yerler §14'te sapma olarak kayıtlıdır.

**Kanıt etiketleri:** [K] var olan karar, [Ö] bu kartın önerisi, [S] ölçülmüş (dosya yolu), [A] kullanıcı kararı gerekir.

---

## 1. Soru ve hipotez

- **Soru:** Saldırı yokken gürültülü temiz ölçümlerden elde edilen SSE özellikleri y*'ı (θ = 250 ms) ne kadar iyi tahmin eder; öğrenilmiş model tek değişkenli P̂_1 eşiğinden (B-P1) daha iyi midir?
- **H5:** Dondurulmuş DSA modeli, dondurulmuş eşiğiyle, doğrulama bölmesinde B-P1'den yüksek dengeli doğruluk (BA) verir ve yanlış güvenli oranı B-P1'inkinden yüksek değildir (karar kuralı §7.4).
- **H5-sıfır:** Fark gösterilemez. B2 (eğitimde slack P AUC 0,994–0,995 [S, `runs/combined_v1/report.json`]) nedeniyle beklenebilir; sonuca göre κ, θ ya da veri değiştirilmez.
- Kesin yargı M2-c'de (kilitli test). M1-a'nın kapısı H5'e bağlıdır (A-M1-11, kullanıcı kararı; §13).

## 2. Ön koşullar

| # | Ön koşul | Durum |
|---|---|---|
| P1 | S-a kilitli: `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json` (SHA `487ddb24…`) | Var [S] |
| P2 | Ek S-b ve A8/A9, M1-a'nın hiçbir doğrulama sonucundan önce donmuş (master §3 kural 2) | Var: Ek S-b `cec5d55b…`, kilit eki Sb `8e7eff67…` [S]. M1-a S-b çıktısını kullanmaz |
| P3 | σ arşivi (Ek S §10.1) | Var: `kaynaklar/sigma/` [S]. Kilit eki Sa'nın `open_items` alanı arşivi eksik gösterir; kapanış `docs/PROJECT_STATE.md`'de kayıtlı (kilit dosyası değiştirilmez) |
| P4 | Bu kartın gate PASS'i ve dondurulmuş kopyası | Bekliyor |
| P5 | §3 kararları | [A] |
| P6 | Yazılım ortamı §10 (kullanıcı onayı) | [A] |
| P7 | Kod sınaması §11 ve kod gate'i PASS | Bekliyor |
| **P8** | M1 taslağının `on_kayit/M1_MODELLEME_5_9.md` olarak dondurulması (M1 D0.6; içerik SHA `00bb7ee1a3807170…` ile aynı kalır) | Bu kartla aynı turda |
| **P9** | Koşu onay eki (§12): kod SHA'ları, ortam, sorumlu, donanım; kullanıcı koşu onayı | Bekliyor |

## 3. Kullanıcı kararları (M1 §8; önerilenler master plan §6.2'de)

| # | Konu | Öneri |
|---|---|---|
| A-M1-2 | DSA birincil girdisi | q_B = x̂ + jeneratör telemetrisi; q_A ve q_C ablation |
| A-M1-5 | Kalibrasyon bölmesi | M1'de hiç açılmaz; ECE/Brier doğrulamada ölçülür |
| A-M1-7 | Arama bütçesi | Öğrenilmiş kol başına 30 konfigürasyon × 5 tohum |
| A-M1-10 | θ_s = 200 ms ikincil ardışık düzeni | Evet, ayrı rapor ve ayrı dondurulmuş model |
| A-M1-11 | Kapı türü | Öneri süreç kapısıydı. **Kullanıcı kararı (3 Kasım): H5 geçmeli.** Uygulaması §13 |

**Kararlar [K, kullanıcı, 3 Kasım]:** A-M1-2 q_B; A-M1-5 kalibrasyon bölmesi açılmaz; A-M1-7 30 × 5; A-M1-10 θ_s ayrı hat; A-M1-11 kapı H5'e bağlı. Ortam `.venv-m1` kurulumu onaylandı.

A-M1-1, -3, -4, -6, -8, -9 M1-b/M1-c'nin konusudur.

## 4. Veri

### 4.1 Kaynaklar (yalnız okunur; SHA'lar koşu başında yeniden hesaplanır, uyuşmazsa durur)

- S-a kayıt dosyaları `runs/static_a_0411896d/records_g<N>.npz`; SHA'lar kilit eki Sa `static_a_files`'tan. `constants.json` (aynı ek): `GEN_TEL`, `G1_CHANNELS` = [0, 14, 28, 42, 43, 62, 63, 82, 87], `group_splits`, `group_band`.
- Etiketler `runs/full_v1/labels.json` (`42709fbf…`), `runs/full_v1_ext_1342feda/labels.json` (`d27e156b…`); SHA'lar ana kilitten. İki dosyanın anahtar kümeleri ayrıktır (gruplar 0–59 / 60–119) [S, gate turu 1].
- `features_primary.npz` **kullanılmaz** (satır kimliği yok; S-b gate notu N8).

### 4.2 Yükleme katmanı (bölme kilidi)

1. Grup → bölme eşlemesi `constants.json` `group_splits`'ten okunur; ana kilidin otorite dosyaları (`runs/full_v1/split_assignment.json`, `on_kayit/split_assignment_ext.json`; bu dosyalardan **yalnız `group_id` ve `split`** okunur, kâhin `alpha`/`lj` alanları okunmaz, N16), `records_index.jsonl`, kayıt içindeki `split` ve etiket girdisindeki `split` ile çapraz kontrol edilir. Uyuşmazlık durdurur.
2. Kayıt dosyaları: yalnız `split ∈ {train, val}` gruplarının dosyaları açılır. `test` ve `cal` gruplarının kayıt dosyaları **hiç açılmaz** (cal: A-M1-5).
3. Etiket dosyaları karma içeriklidir (bütün bölmeler tek dosyada); bu yüzden kural: dosya ayrıştırılır → her girdinin yalnız `split` alanına bakılır → train/val dışı girdiler hemen atılır. Atılan girdilerin **yalnız sayısı** kaydedilir; değerleri okunmaz, saklanmaz, istatistiğe girmez.
4. Türetilmiş h dosyası (§5.2) yalnız train/val kayıtlarını içerir; üretimi aynı kurala tabidir.
5. Açılan her dosya `access_log.jsonl`'a yazılır (yol, SHA, bölme ya da "karma: atılan n"). Bağımsız denetim bu günlükte test/cal kayıt dosyası olmadığını doğrular.

### 4.3 DSA kümesi

- Kayıt koşulu: `c_A = 0 ∧ dos = 0`, `se_code = ok`, etiket var, **`pidx ≤ 4` ve `G = 1` birlikte**; iki koşul çapraz sınanır (uyuşmazlık durdurur). N-1 noktaları (`pidx` 5) G = 0'dır ve girmez [K, v1.3 §6.3, T9].
- Eşleme anahtarı `op_id` ↔ `labels.json` anahtarı; eşleşmeyen bir G = 1 kaydı durdurur.
- **Beklenen sayılar** [S, kart ve gate turu 1 için sayıldı; yalnız sayım, değer yok]: train 1.800 nokta / 7.200 satır, val 450 / 1.800; `se_code ≠ ok` 0. Bu sayımlar cal grubunun etiket girdilerini de saymıştır (cal 300 nokta); bu, kart hazırlığında yapılmış tek cal erişimidir ve yalnız sayımdır. Koşu kodu cal'e hiç dokunmaz.
- **Etiket:** birincil `y_star` (θ = 250 ms; 1 güvenli, 0 güvensiz); ikincil `y_star_200`. `y_star_sys` kullanılmaz; `y_star_sys == y_star` T9'da sınanır.

## 5. Özellikler

### 5.1 Görünümler (izin listesi: şema 1.3.0)

| Görünüm | Sütunlar | Kaynak alanlar |
|---|---|---|
| q_A | `x_hat` (27: 13 açı, bara 1 referanslı + 14 V) | `x_hat` |
| **q_B (birincil)** | q_A + `z`'nin 10 telemetri kanalı (`GEN_TEL`; P, Q × 5; P_G1 = z[82]) | `x_hat`, `z` |
| q_C | q_B + h(x̂)'ten 13 P ve 13 Q enjeksiyonu (bara 7 hariç) | `x_hat` |
| q_B−G1 (A5-2, tanısal) | q_B'den x̂[13] (V1), z[82], z[87] çıkarılır | aynı |

- `kappa_id` ve `topology_id` sabittir; girdiye konmaz, model kartına yazılır [R §10].
- **P̂_1** = h(x̂)'in bara 1 P enjeksiyonu (h dizini 14), v1.3 §6.4 tanımı.
- T7 türetilmiş sütunlara uygulanır: her sütunun kaynak alanları `feature_manifest.json`'da; şema 1.3.0 izin listesiyle sınanır; pozitif + 2 negatif.
- Ölçekleme: LR ve MLP için eğitim bölmesi ortalama/sd'si (eğitim içi katlarda o katın eğitim kısmından); ağaçlarda yok.

### 5.2 h(x̂)'in hesaplanması (gate B2)

`gen_core.py` içe aktarılırken ANDES'i yükler; M1 ortamında ANDES yoktur. Bu yüzden h iki ortamda ayrılır:
- **Adım 0** (ANDES ortamı, `generator/m1a_derive_h.py`): train/val kayıtları için `h(x̂)`'in 26 enjeksiyon değeri ve P̂_1 hesaplanır (`gen_core.h`, SHA `2dae1641…`), `runs/m1_dsa_v1/derived_h_trainval.npz`'ye `record_id` ile yazılır; SHA manifeste, erişim §4.2 kuralına göre günlüğe.
- **Adım 1** (M1 ortamı, `generator/m1a_dsa.py`): yalnız bu dosyayı ve kayıt dosyalarını okur; `record_id` sırası ve sayısı denetlenir.

### 5.3 A5-2'nin yorumu sınırlıdır (gate B1)

x̂'in açıları bara 1 referanslıdır ve güç dengesi P1'i diğer enjeksiyonlardan geri kurar: eğitimde P̂_1, q_B−G1 sütunlarından doğrusal regresyonla R² = 0,998 ile kurulur [S, gate turu 1 ölçümü, yalnız eğitim]. Bu yüzden **kanal çıkarma B2 bilgisini kaldırmaz**; A5-2 yalnız "doğrudan G1 kanalları olmadan aynı başarım" sorusunu yanıtlar, "B2 dışı bilgi" iddiasına dayanak olmaz. Önceden kayıtlı çıktı: eğitimde P̂_1 ~ q_B−G1 doğrusal R²'si (`b2_diag.json`).

**"B2 dışı bilgi" için ön kayıtlı koşullu analiz** (betimleyici, H5'e girmez):
- (a) **t bandı:** B-P1 eşiği t çevresinde, eğitim satırlarının t'ye en yakın %20'sini içeren P̂_1 aralığı [t − δ₁, t + δ₂] eğitimde sabitlenir. Doğrulamada bu bantta kalan satırlarda Δ_BA (dondurulmuş model − B-P1), grup bootstrap aralığıyla; banttaki satır ve sınıf sayıları verilir.
- (b) **Artımlı bilgi:** eğitimde q_B'nin her sütunu P̂_1'e doğrusal regresyonla artıklanır (katsayılar eğitimde); M-GB, **M-GB kolunun kendi en iyi konfigürasyonuyla** (§6 madde 3, q_B'de seçilen) [P̂_1, artıklar] girdisinde eğitilir; arama yapılmaz, 5 tohum. Eşik §7.2'deki kat dışı kuralla bu model için ayrıca seçilir; FS kısıtının referansı burada da B-P1'in kat dışı FS'sidir (N19). Doğrulamada B-LR1'e göre ΔAUC (eşiksiz, birincil) ve Δ_BA (bu eşikle; B-LR1 için p = 0,5 yerine aynı kat dışı kural) raporlanır (N15).

## 6. Kollar

| Kol | Tanım |
|---|---|
| B-P1 | P̂_1 ≥ t ⇒ güvensiz. t, eğitim satırlarında (kayıt düzeyi) BA'yı en büyük yapan değer; adaylar eğitimdeki farklı P̂_1 değerlerinin orta noktaları; eşitlikte küçük t [K, v1.3 §6.4] |
| B-PG1 | z[82] ≥ t', aynı kural |
| B-LR1 | Tek değişkenli lojistik regresyon (P̂_1), `lbfgs`, C = 1e6 (fiilen cezasız) |
| M-LR | L2 lojistik regresyon, q_B (§8) |
| M-GB | `HistGradientBoostingClassifier`, q_B (§8) |
| M-MLP | `MLPClassifier`, q_B, kendi erken durdurma döngüsüyle (§8) |

**Aday kümesi ve seçim (gate B4):**
1. Aday küme: {M-LR, M-GB, M-MLP} × q_B. B-LR1 ve ablation görünümleri aday değildir.
2. Her konfigürasyon 5 tohumla eğitilir. Seçim ölçütü: doğrulama **kayıt düzeyi** BA'sı, p_safe = 0,5'te, 5 tohum ortalaması. Eşitlikte düşük doğrulama kayıt düzeyi log-kaybı (5 tohum ortalaması).
3. Önce her kolun en iyi konfigürasyonu, sonra kollar arasında en iyisi aynı ölçütle seçilir.
4. **Dondurulan model:** seçilen kol ve konfigürasyonun tohum 20261110 modeli. Eşik, H5 ve model kartı bu model üzerindedir. Tohum ortalamalı H5 (5 modelin ayrı ayrı H5 değerleri ve ortalaması) ikincil rapordur (M1 §1.4'ten sapma, §14).
5. θ_s hattı (y_star_200) aynı adımları bağımsız koşar: kendi seçimi, kendi eşiği, kendi dondurulmuş modeli. θ'lar arasında seçim yapılmaz.

**Ablation'lar** (yalnız tanısal, aday değil): A5-1 q_A / q_C ve A5-2 q_B−G1; M-GB'de ve (M-GB değilse) seçilen kolda, o kolun aynı 30 konfigürasyonu × 5 tohumla. A5-3 yapılmaz.

## 7. Değerlendirme (yalnız doğrulama bölmesi; θ ve θ_s ayrı)

### 7.1 Karar birimi (gate B3)

**Birincil birim kayıttır** (tek gürültü kopyası): çevrimiçi DSA ve M2'nin kayıt bazlı değerlendirmesi tek anlık görüntü kullanır. Her noktanın 4 kopyası olduğundan kayıt düzeyi metrik, nokta ağırlıklı kopya düzeyine eşittir. t, t', p_safe eşiği ve bütün birincil metrikler kayıt düzeyindedir. 4 kopya ortalaması (nokta düzeyi) yalnız ikincil rapordur.

### 7.2 Eşik (gate B5)

p_safe eşiği **doğrulamadan bağımsız** seçilir: seçilen konfigürasyonun tohum 20261110 ile eğitim bölmesinde `GroupKFold(5, group_id)` kat dışı tahminleri üretilir. Her katta bütün uydurma işlemleri yalnız o katın eğitim kısmında yapılır: ölçekleme, MLP iç-durdurma grup ayrımı ve erken durdurma (N12). **Simetri (N11):** B-P1'in t'si de her katın eğitim kısmında yeniden bulunur ve B-P1'in kat dışı FS'si hesaplanır. Eşik, kat dışı tahminlerde "FS ≤ B-P1'in kat dışı FS'si" kısıtı altında BA'yı en büyük yapan değerdir (aday: kat dışı p_safe değerlerinin orta noktaları; eşitlikte FS'si küçük olan; o da eşitse küçük eşik, N17). Kısıt sağlanamazsa 0,5 ve durum raporlanır. Eşik dondurulur; doğrulamada yeniden ayarlanmaz. Dondurulan model bütün eğitimde eğitildiğinden skor dağılımı kat modellerinden biraz kayabilir (N13): model kartına kat dışı FS ile dondurulmuş modelin eğitim FS'si yan yana yazılır.

### 7.3 Metrikler

- **FS** (yanlış güvenli) = N_FS / N_güvensiz (y* = 0 olan satırlar). İkinci payda N_FS / N_güvenli-tahmin yalnız raporlanır. Payda 0 → "tanımsız".
- M1 §2.4'teki diğerleri: yanlış güvensiz; AUC, PR-AUC; sınıra yakın alt küme (`near_flag` yalnız katmanlama) BA ve karışıklık matrisi; Brier, ECE (10 eşit genişlikte kutu), güvenilirlik eğrisi; kopya tutarsızlığı (bir noktanın 4 kopyasından en az birinde farklı ŷ) ve sınıra yakınlıkla ilişkisi; `pidx`'e (olay türü) göre BA.

### 7.4 H5 kuralı

- Δ_BA = BA(dondurulmuş model, dondurulmuş eşik) − BA(B-P1); Δ_FS aynı biçimde (FS tanımı §7.3).
- **Grup bootstrap:** doğrulama grupları α bandına (`group_band` ∈ {0, 1, 2}) göre katmanlanır; her bantta kendi grupları içinden yerine koyarak çekilir; 1.000 yeniden örnekleme, tohum 20261120. Her örneklemde iki kol aynı satırlar üzerinde eşli hesaplanır; yüzdelik %95 aralığı.
- **H5 geçti:** Δ_BA aralığının alt ucu > 0 **ve** Δ_FS nokta değeri ≤ 0 (M1 §2.4, v1.3 §6.4: "B-P1'den yüksek değil"). Δ_FS'nin %95 aralığı yalnız raporlanır; eşdeğerlik payı (non-inferiority) M1'de tanımlanmaz, istatistiksel tanım M2 ön kaydının işidir (master §6.3). **Geçmedi:** Δ_BA alt ucu ≤ 0 ya da Δ_FS nokta değeri > 0; rapor iki nedeni ayrı yazar ("BA farkı gösterilemedi" / "FS daha yüksek"). **Tanımsız:** doğrulamada y* = 0 satırı yoksa.
- Rapora yazılacak uyarılar: konfigürasyon ve kol doğrulamada seçildi, seçim bootstrap içinde yinelenmiyor; aralık iyimserdir; kesin değer M2-c.

## 8. Hiperparametre uzayı (gate B6)

Konfigürasyonlar koşudan önce çekilir ve `hp_space.json`'a yazılır: kol başına `numpy.random.default_rng(SeedSequence([20261116, k]))`, k = 1 (M-LR), 2 (M-GB), 3 (M-MLP); 30 çekiliş, aşağıdaki sırayla. Ablation'lar aynı kolun aynı 30 konfigürasyonunu kullanır.

| Kol | Parametre | Dağılım / sabit |
|---|---|---|
| M-LR | `C` | log-düzgün [1e-3, 1e3] |
| | sabit | `penalty='l2'`, `solver='lbfgs'`, `max_iter=5000`, `tol=1e-6` |
| M-GB | `max_depth` | düzgün {2, 3, 4} |
| | `max_iter` (ağaç sayısı) | düzgün tam sayı [50, 500] |
| | `learning_rate` | log-düzgün [0,01; 0,3] |
| | `min_samples_leaf` | düzgün {20, 50, 100} |
| | `l2_regularization` | log-düzgün [1e-4, 1] |
| | sabit | `max_leaf_nodes=None`, `max_bins=255`, `early_stopping=False`, `loss='log_loss'` |
| M-MLP | katman sayısı | düzgün {1, 2} |
| | katman başına birim | her katman için düzgün {16, 32, 64} |
| | `alpha` | log-düzgün [1e-5, 1e-1] |
| | `learning_rate_init` | log-düzgün [1e-4, 1e-2] |
| | sabit | `activation='relu'`, `solver='adam'`, `batch_size=128`, `shuffle=True`, `early_stopping=False`, `random_state` = eğitim tohumu |

**MLP erken durdurma** (sklearn'ün grup bilmeyen iç ayrımı kullanılmaz): eğitim bölmesi (ya da kat dışı tahminde o katın eğitim kısmı) `GroupShuffleSplit(test_size=0.1, random_state=eğitim tohumu)` ile `group_id` üzerinden iç-eğitim / iç-durdurma diye ayrılır; `partial_fit` ile devir devir eğitilir (ilk çağrıda `classes=[0, 1]`; her çağrı tek devir, `n_iter_` birer artar, CT6'da sınanır); her devirden sonra iç-durdurma log-kaybı ölçülür; en çok 300 devir; 20 devir boyunca log-kaybında mutlak 1e-4'ten fazla iyileşme yoksa durulur; en iyi devrin ağırlıkları (`coefs_`, `intercepts_` kopyası) geri yüklenir. Son MLP modeli yalnız iç-eğitim kısmıyla (eğitimin ≈ %90'ı) eğitilmiştir; model kartına yazılır. Doğrulama bölmesi erken durdurmada kullanılmaz (M1 §2.2'den sapma, §14).

**Tohum notu:** LR ve (alt örnekleme ve erken durdurma kapalı) HGB'de tohumun etkisi yoktur; 5 tohum özdeş sonuç verir. Tohum ortalaması yalnız MLP'de anlamlıdır; rapor bunu belirtir. 5 tohum yine koşulur ve özdeşlik sınanır.

## 9. Çıktılar (`runs/m1_dsa_v1/`)

`manifest.json` (kart, kod, veri, ortam SHA'ları; tohumlar), `access_log.jsonl`, `derived_h_trainval.npz`, `feature_manifest.json`, `hp_space.json`, `hp_trials.jsonl` (kol, görünüm, etiket, konfig., tohum, eğitim ve doğrulama metrikleri; her deneme), `baselines.json` (t, t', B-LR1; eğitim BA ve FS), `oof_threshold.json`, `report_val.json` (§7; θ ve θ_s ayrı), `b2_diag.json` (§5.3), modeller `model_dsa_theta250.joblib` ve `model_dsa_theta200.joblib` + SHA'lar, `threshold_theta250.json`, `threshold_theta200.json`, `model_card.md` (girdi listesi; kapsam: IEEE14 taban topoloji, κ1, α ∈ [0,9; 1,2], tek kritik makine; sayılar; scikit-learn sürümü; H5 sonucu), `t7.json`, `t9.json`, `run_log.jsonl`. Başarısız koşular silinmez. İki θ modeli de M2'ye aktarılır; birincil θ = 250 ms.

## 10. Ortam

- ANDES ortamında scikit-learn yok [S, 3 Kasım]. **Öneri [A]:** ayrı sanal ortam `ip2_faz0_sse_fdia_dos/.venv-m1`, Python 3.12.10 (ANDES ortamıyla aynı yorumlayıcı), `numpy==2.3.5`, `scipy==1.17.0` (ANDES ortamıyla aynı), `scikit-learn==1.7.2`, `joblib` (scikit-learn'ün çektiği sürüm). Kurulum PyPI'dan indirme gerektirir; kullanıcı onayıyla. `pip freeze` ve SHA'sı manifestte. ANDES ortamı yalnız Adım 0 için kullanılır.
- Uyum (numpy 2.3.5 / scipy 1.17.0 ile scikit-learn 1.7.2) CT8'de sınanır; uyumsuzsa sürüm değişikliği kart sapması olarak kaydedilir ve gate'e gider.

## 11. Kod ve kod sınaması

- Dosyalar: `generator/m1a_derive_h.py` (Adım 0), `generator/m1a_dsa.py` (Adım 1), `generator/audit_m1a.py` (bağımsız denetim; `m1a_*`'yı içe aktarmaz), `generator/code_test_m1a.py`.
- **Kod sınaması** (yalnız eğitim gruplarıyla ya da sentetik veriyle; doğrulama metriği hesaplanmaz):
  - CT1 Yükleyici bir test ya da cal kayıt dosyasını açmaya zorlandığında durur; etiket dosyasında train/val dışı girdilerin değeri saklanmaz (negatif).
  - CT2 T7 pozitif + 2 negatif (yasak alan `h_true`, şema dışı türetilmiş sütun).
  - CT3 T9: DSA kümesinde `pidx = 5` ya da G = 0 yok; `pidx ≤ 4 ⇔ G = 1`; `y_star_sys == y_star`.
  - CT4 Gürültü kopyaları aynı bölmede; `split` yalnız `group_id`'den türetilir.
  - CT5 (ANDES ortamı) `derived_h` değerleri `gen_core.h` ile bit düzeyinde aynı; P̂_1 ayrıca bağımsız Ybus hesabıyla 1e-9 içinde.
  - CT6 Tekrarlanabilirlik: aynı tohum → aynı tahminler (bit düzeyinde), üç kol için; LR ve HGB'de 5 tohumun özdeşliği.
  - CT7 Eşik seçimi (§7.2), bootstrap (§7.4) ve t-bandı (§5.3) sentetik veride bilinen sonucu verir.
  - CT8 Kuru koşu: kol başına 2 konfig. × 1 tohum, yalnız eğitim içinde GroupKFold ile; bütün çıktı dosyaları oluşur; sürüm uyumu.

## 12. Koşu onay eki ve sorumluluk (gate B7)

Kod gate'inden sonra `on_kayit/EK_M1a_KOSU_ONAYI.json` yazılır: kod dosyalarının (`m1a_derive_h.py`, `m1a_dsa.py`, `audit_m1a.py`, `code_test_m1a.py`, `gen_core.py`) SHA'ları; bu kartın dondurulmuş SHA'sı; iki ortamın `pip freeze` SHA'ları; kod sınaması rapor SHA'sı; sorumlu; donanım; kullanıcı koşu onayının tarihi. Koşu manifesti bu ekin SHA'sını taşır; koşu başında hepsi yeniden hesaplanır.

- **Sorumlu:** kök ajan (Claude Opus) koşuyu başlatır ve izler; koşu onayı kullanıcıdadır; denetim ve gate bağımsız ajandadır.
- **Donanım:** kullanıcının Windows 11 bilgisayarı; tek süreç, `n_jobs = 1`; süreç başına bellek ≤ 3 GB (Windows commit sınırı); TDS yok.
- **Bütçe:** duvar saati ≤ 4 sa (kestirim: θ başına 3 kol × 150 + ablation'lar 450–900 → toplam ≈ 1.800–2.700 model; süreyi MLP belirler [Ö, ölçülmedi]).

**Durdurma koşulları (tek liste):** SHA uyuşmazlığı (veri, kod, kart, onay eki); bölme uyuşmazlığı; `op_id` eşleme hatası; `pidx`/G çapraz sınama hatası; test/cal kayıt dosyası açma girişimi; özellik matrisinde NaN ya da sonsuz; beklenen satır sayısından sapma (§4.3); duvar saati > 4 sa; bellek hatası. Durunca kullanıcıya gidilir; eşikler sonuca bakılarak değiştirilmez.

## 13. Bağımsız denetim (`audit_m1a.py`) ve kapı

- Denetim: `access_log.jsonl`'da test/cal kayıt dosyası yok; etiket dosyaları için yalnız atılan sayılar var; kayıt SHA'ları kilit eki Sa ile aynı; DSA kümesi sayıları; `derived_h` örneklem kontrolü (ANDES ortamında); dondurulmuş modeli yükleyip doğrulama tahminlerini, BA/FS/H5 ve t-bandı değerlerini yeniden hesaplar; B-P1 eşiğini eğitimden yeniden bulur; kat dışı eşiği yeniden üretir; `hp_trials.jsonl`'da her kol ve görünüm için 150 deneme.
- **Süreç koşulları:** kod sınaması ve kod gate'i geçti; koşu bütçe içinde bitti; denetim PASS; test/cal erişimi yok; bütün kollar aynı veri ve bütçeyle; koşu gate'i (Opus) PASS.
- **Bilimsel koşul (A-M1-11, kullanıcı kararı):** θ = 250 ms hattında H5 "geçti". θ_s hattının H5 sonucu kapıyı etkilemez, raporlanır.
- **Süreç koşulları sağlanır ve H5 geçerse:** modeller ve eşikler dondurulur (`chain_manifest.json` taslağına DSA bileşeni); M1-b'ye geçilir.
- **H5 "geçmedi" ya da "tanımsız" ise** (çatal yol önlemi; önceden kayıtlı):
  1. Modeller ve eşikler yine dondurulur ve sonuç olduğu gibi raporlanır; hiçbir hiperparametre, görünüm, eşik ya da veri değişikliğiyle "düzeltme" denenmez.
  2. M2'ye geçilmez; karar kullanıcıya gider. İzinli seçenekler yalnız şunlardır:
     - (i) H5-sıfırı kabul edip dondurulmuş modelle devam etmek (A-M1-11 süreç kapısına dönüş; sapma olarak kaydedilir).
     - (ii) Tasarım değişikliği (ör. vaka, κ, girdi ya da model ailesi): yeni ön kayıtlı kart ve gate gerekir. Bu durumda mevcut doğrulama bölmesi bu soru için görülmüş sayılır; yeni tasarımın doğrulama sonuçları "seçim sonrası" etiketiyle raporlanır ve bağlayıcı yargı yalnız M2-c'dedir.
     - (iii) Durmak.
  3. Hangi seçeneğin seçildiği ve gerekçesi `docs/PROJECT_STATE.md`'ye ve M2 ön kaydına yazılır.
  4. Seçenek (ii) altında denenen her tasarım ve doğrulama sonucu kayda geçer; toplam tasarım sayısı M2 ön kaydında raporlanır. Bu karttaki dondurulmuş q_B modeli M2-c'de yeni tasarımın yanında önceden kayıtlı karşılaştırma kolu olarak taşınır (N20).
- **Not (N21):** Kapı, doğrulamada seçimle elde edilmiş iyimser bir ölçüme bağlıdır ve B2 nedeniyle H5-sıfır beklenebilir (§1). "H5 geçti" kesin kanıt değildir; kesin yargı M2-c'dedir. Kullanıcı bu kapıyı bunu bilerek seçmiştir.

## 14. M1 taslağından sapmalar (kayıtlı)

| # | M1 taslağı | Bu kart | Gerekçe |
|---|---|---|---|
| D1 | §2.4: "nokta düzeyi" metrikler; §2.4 eşik doğrulamada | Birincil birim kayıt; eşik eğitim kat dışı tahminlerinden | Gate B3, B5: çevrimiçi kullanım ve M2 ile uyum; FS ayağının kurgu gereği sağlanmaması |
| D2 | §1.4: bootstrap tohum ortalaması üzerinden | H5 dondurulmuş tek tohum modelinde; tohum ortalaması ikincil | Gate B4: değerlendirilen nesne dondurulan modeldir |
| D3 | §2.2: MLP erken durdurma doğrulamada | Eğitim içi grup ayrımında | Doğrulama seçim bölmesidir; erken durdurmada kullanılırsa iki kez kullanılır |
| D4 | §2.2 A5-2: "B2 dışında bilgi" | A5-2 yorumu sınırlı; yerine §5.3 (a)/(b) | Gate B1: R² = 0,998 |
| D5 | §1.1: bootstrap katmansız | α bandına katmanlı | Gate N4; M2 ile uyum |
| D6 | §2.7 ve §7 (master §6.2 A-M1-11 önerisi): süreç kapısı, H5 geçmese de M2'ye geçilir | Kapı H5'e bağlı; geçmezse §13'teki önceden kayıtlı seçenekler | Kullanıcı kararı [K, 3 Kasım]. M1 taslağı içeriği değiştirilmeden dondurulur; dondurma kaydı bu sapmayı atfeder |

Not (gate turu 2, B8): v0.2'de eklenen Δ_FS üst sınırı (0,02) geri alındı; H5'in FS ayağı üst belgelerdeki "nokta değeri B-P1'den yüksek değil" kuralıdır, aralık yalnız raporlanır. Sapma yoktur.

## 15. Akış

Kart gate turu 3 (PASS) → kullanıcı kararları (§3) ve ortam onayı (§10) → kart ve M1 taslağının dondurulması (P4, P8) → kod (Claude işçisi) → kod sınaması + kod gate'i → koşu onay eki ve kullanıcı koşu onayı → Adım 0 + Adım 1 → denetim → koşu gate'i → dondurma.

**v0.1 → v0.2 değişiklikleri:** B1 §5.3 ve §14 D4; B2 §5.2, §10, CT5; B3 §7.1, §6 (t kayıt düzeyi); B4 §6 aday kümesi ve dondurma; B5 §7.2, §7.3 FS paydası, §7.4 tanımsız; B6 §8; B7 §2 P8–P9, §12. N1 §4.3, CT3; N2 §4.2 madde 3, §4.3; N3 §8 tohum notu; N4 §7.4; N5 §6 madde 5, §9; N6 §12 bütçe; N7 §10; N8 §15'e not: q_C P̂_1'i birebir içerir, B-P1'e yakın sonuç beklenir (raporda yazılır); N9 §2 P3; N10 §6 madde 2 (log-kaybı kayıt düzeyinde).

**v0.3 → v0.4:** kullanıcı kararları §3; A-M1-11 kapısı §1, §13. **v0.4 → v0.5:** gate turu 4 B9 (öncelik istisnası, §14 D6), N20 (§13 madde 4), N21 (§13 not); gate turu 5 PASS.

**v0.2 → v0.3 değişiklikleri:** B8 §7.4 (pay kaldırıldı, "geçmedi" iki nedenle ayrı raporlanır) ve §14 notu; N11 ve N12, N13, N17 §7.2; N14 §8; N15 §5.3(b); N16 §4.2 madde 1.
