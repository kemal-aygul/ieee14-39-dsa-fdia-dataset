# Z1-d A6 taban kartı: yalnız eğitim, grup korumalı kat dışı taban skorlar (IEEE14, IEEE39)

**Durum:** taslak v0.2, 14 Kasım 2026 (kart gate'i tur 1 BLOCK; R-1…R-3 kullanıcı kararıyla [K, 14 Kasım 2026, "Hepsi öneriyle uygun"], R-1…R-10 aynen uygulandı; delta gate tur 2 koşullu PASS, R2-1 aynen uygulandı (R-1'in yalnız sayısal biçimi; kararlar değişmez)). Kart gate'inden önce kod yazılmaz; gate PASS sonrası `on_kayit/Z1D_TABAN_KARTI.md` olarak dondurulur (U-0 (a)).
**Dayanak:**
- `plan_taslak/Z1D_A5A6_PLANI.md` v0.2 (00b40ca3…) §1, §3; kullanıcı kararları U-0, U-A6-1…4 [K, 14 Kasım 2026].
- `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` (bb7017af…) §1 A6, A-Z3, A-Z4, A-Z9.
- `on_kayit/M1_MODELLEME_5_9.md` §1.2, §1.4, §1.5, §4.
- `on_kayit/Z1C_TANIM_KARTI.md` §2–§3; `on_kayit/Z1B_TANIM_KARTI.md` §2–§3.
- `feature_schema_1.3.0.json`, `feature_schema_ieee39_1.3.0.json`.

## 1. Araştırma sorusu, kapsam ve kanıt düzeyi (ML sözleşmesi §1)

- **Soru [Ö]:** Eğitim bölmesinde, grup korumalı kat dışı (OOF) değerlendirmede, şema izinli SSE özelliklerinden öğrenilen basit modeller (LR, küçük MLP) FDIA varlığını ve hedef baraları klasik BDD taban çizgilerine (J, en büyük |r_N|) ve yalnız `mask_avail` kısa yol koluna göre ne ölçüde ayırıyor?
- **Hipotez ve kabul eşiği yoktur.** Bu çalışma betimseldir; bütün sonuçlar [E]'dir.
- **Kapsam dışı iddialar:**
  - doğrulama, kalibrasyon ya da test başarımı;
  - M1-a, M1-b ya da M2 sonuçlarının yerine geçmek;
  - H7a/H7b/H7c'nin sınanması;
  - sistemler arası karşılaştırma;
  - GCN (ertelendi; A-Z9, G-A5, U-A6-3).
- A6 sonuçları dondurulmuş hiçbir tanımı, eşiği, etiketi, şemayı ya da bölmeyi değiştirmez. Bu kartın ızgarası, eşik kuralı ve satır kümesi koşudan sonra değiştirilmez (kural 5). Kısa yol ya da tanım sorunu bulgu olarak kullanıcıya gider. M1-b, M2-c ve M-39 kartları ile A-M1-1/-8/-9 kararları A6'dan sonra verilirse "A6 eğitim keşfinden sonra" diye beyan edilir (plan R-9).

## 2. Veri, satır kümesi ve erişim

### 2.1 Kaynak dosyalar (yalnız eğitim grupları)

| Sistem | S-a kayıtları | S-b kayıtları | Yerelleştirme etiketleri | Sabitler |
|---|---|---|---|---|
| IEEE14 | `runs/static_a_0411896d/records_g<N>.npz` | `runs/static_b_0411896d/records_g<N>.npz` | `runs/ieee14_localization_v1/labels_loc_<sa\|sb>_g<N>.npz` | `runs/static_b_0411896d/constants.json` |
| IEEE39 | `runs/ieee39_static_a_88d748d4/records_g<N>.npz` | `runs/ieee39_static_b_88d748d4/records_g<N>.npz` | `runs/ieee39_localization_v1/labels_loc_<sa\|sb>_g<N>.npz` | `runs/ieee39_static_b_88d748d4/constants.json` |

- **Eğitim grupları:** `constants.json` `group_splits[str(N)] == 'train'` (her sistemde 72). Liste kodda bu dosyadan türetilir, elle verilmez. `constants.json` `structural-check` rolüyle okunur.
- **Ek okumalar:**
  - K4 kesim noktaları `runs/<sys>_strata_v1/report.json`'dan okunur: yalnız eğitimden hesaplanmış q1, q2 `float.hex` (Z1-b §3). Rol `structural-check`.
- **SHA bağı:** açılan her kayıt dosyasının SHA'sı ilgili Sa/Sb ek kilidindeki değerle, her yerelleştirme dosyasınınki `_ek_Z1c` kilidindekiyle eşleşmelidir. `constants.json`'un SHA'sı Sb ek kilidindeki (IEEE14 `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json`, IEEE39 `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json`), `runs/<sys>_strata_v1/report.json`'unki `_ek_Z1b` kilidindeki (`on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json`, `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json`) değerle eşleşmelidir. Eşleşmezse koşu hiçbir şey yazmadan durur.
- **Açılmayan dosyalar:** bütün bölmeleri içeren dosyalar (`features_primary.npz`, `join_table.npz`, `strata_ids.npz`, `labels.json`, `points.json`) açılmaz (plan R-3). Doğrulama, kalibrasyon ve test grup dosyaları hiçbir rolle açılmaz.
- Kod sınaması, çalışanların (B4, B5) geliştirme koşuları ve öz-sınamalar yalnız sentetik veri ve adı verilen eğitim gruplarıyla yapılır. Grup argümanı verilmezse ya da eğitim dışı bir grup verilirse kod hiçbir dosya açmadan hata verir. Karma dosyalar belleğe alınmaz (`_ek_Z1d` açık madde 7). İhlal U-0 durma nedenidir.
- **Kayıt dosyasından okunan alanlar** (alan düzeyinde seçmeli yükleme; npz üyesi başına):
  - Girdi (§3): `z`, `sigma`, `mask_avail`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`, `topology_id`.
  - Hedef: `c_A`.
  - Satır kümesi: `se_code`, `feasible` (yalnız S-b).
  - Eşleme ve denetim anahtarları: `record_id`, `group_id`, `split`.
  - Raporlama katmanı (girdi değil; M1 §1.2 istisnası): `attack_family`, `stealth_pass` (S-b), `stealth_pass_cal` (yalnız IEEE39 S-b), `target_magnitude` (S-b), `dos_rate` (S-b), `rtu_lost` (S-b), `topology_id`.
  - Başka hiçbir üye okunmaz. Kâhin ve meta üyeler (`z_clean`, `h_true`, `x_true`, `a`, `c`, `mask_true`, `mask_access`, `seed_key`, `dof`, `observable`, `telemetry_consistent`, `zi_leak` vb.) açılmaz.
- **Yerelleştirme dosyasından okunanlar:** `record_id` (kayıt dosyasındaki satır kümesi sırasıyla bit düzeyinde eşit olmalı), `y_target`, `bus_label_defined`. Eşit değilse koşu hiçbir şey yazmadan durur.
- **Erişim günlüğü:** her açılış `access_log.jsonl`'a yol, SHA, rol (`stat` = model verisi, `structural-check`), bölme ve okunan üye listesiyle yazılır.

### 2.2 Satır kümeleri

- **T1 (FDIA varlığı):**
  - Satırlar Z1C §2'ye göre seçilir: S-a'da `se_code = ok`; S-b'de `feasible = 1 ∧ se_code = ok`. Bütün olay türleri ve N-1 noktaları dahildir (M1 §4.2; A-M1-9 açık, [Ö]).
  - Hedef kayıttaki `c_A`'dır (Ek S-b: temiz ve D1/D2 0; C1, C2-F, C2-R, C2-V, C2o, C3, D3 1). Kod satır kümesinde `c_A ∈ {0, 1}` olduğunu ve `c_A`'nın `attack_family`'den beklenen değere (Z1C §3 aile kuralı: clean, D1, D2 → 0; C1, C2-F, C2-R, C2-V, C2o, C3, D3 → 1) eşitliğini sınar; ihlalde durur.
  - Bu, M1 §4.6 önerisiyle aynıdır (A-M1-1 açık, [Ö]).
  - Beklenen eğitim satır sayıları [S, `runs/<sys>_join_v1/report.json`]: IEEE14 S-a 8.640 + S-b 69.157; IEEE39 S-a 8.640 + S-b 70.064. Kod bu sayıları sınar; tutmazsa durur.
- **T2 (yerelleştirme):**
  - Satırlar: T1 satır kümesi ∩ `bus_label_defined = true` (C1 dışarıda).
  - Hedef: Z1C §3 `y_target` (ε = 1e-6), REF dışı her bara için ayrı ikili hedef. REF modellenmez, çünkü `y_target`'ta hiç bulunmaz.
  - Beklenen T2 eğitim satır sayısı [S, `runs/<sys>_localization_v1/report.json` eğitim `bus_label_defined` toplamı]: IEEE14 69.157, IEEE39 70.064. Kod sınar; tutmazsa durur.
  - Eğitim: bütün T2 satırları; temiz ve D1/D2 kayıtları tüm-sıfır satır olarak girer.
  - Metrikler (§5) iki küme için ayrı raporlanır:
    - (i) "saldırı" kümesi: `attack_family` ∈ {C2-F, C2-R, C2-V, C2o, C3, D3};
    - (ii) bütün T2 satırları.
  - Boş `y_target`'lı saldırı kayıtları (Z1C §3 bulgusu) bara başına AUC'ye negatif olarak girer. Kayıt düzeyi metriklerden (top-k, Jaccard) çıkarılır ve sayıları raporlanır.
- **Gözlemlenemeyen ve yakınsamayan kayıtlar** (`se_code ≠ ok`) ile `feasible = 0` kayıtları hiçbir modele girmez. Aile başına sayıları raporlanır. Bu sayılar eğitim kayıt dosyalarından sayılır; S-b toplamı `runs/<sys>_localization_v1/report.json` `rows['S-b']['train']['n_excluded']` ile eşit olmalıdır (IEEE14 8.603, IEEE39 7.696). Doğrulama, kalibrasyon ve test için yalnız mevcut raporlardaki sayımlar kullanılır.

## 3. Girdi alanları ve özellik görünümleri

- **İzin listesi** (plan R-1): yalnız şema izin listesindeki alanlar kullanılır.
  - IEEE14: `feature_schema_1.3.0.json` `allow`.
  - IEEE39: `feature_schema_ieee39_1.3.0.json` `allow_primary` (`kappa_id` yok).
  - Bu kart `kappa_id` ve `channel_meta` alanlarını kullanmaz. `sigma` yalnız ölçeklemede (z/σ) kullanılır.
  - Şemanın `forbid` listesindeki hiçbir alan girdi olamaz.
  - Birleştirme tablosunun hiçbir sütunu girdi değildir. Özellik kurucu yalnız izinli üyeleri (`z`, `sigma`, `mask_avail`, `x_hat`, `r`, `r_N`, `J`, `iters`, `topology_id`) ve `constants.json` sabitlerini argüman olarak alır; hedef, anahtar, satır kümesi ve raporlama alanları ayrı bir yapıda tutulur ve kurucuya verilmez. Kod sınaması: satır kümesi ve kat ataması sabit tutularak `c_A`, `y_target`, `bus_label_defined`, `record_id`, `group_id`, `split`, `feasible`, `attack_family`, `stealth_pass`, `stealth_pass_cal`, `target_magnitude`, `dos_rate`, `rtu_lost` karıştırıldığında ya da sabit değerle değiştirildiğinde bütün görünümlerin özellik matrisleri bit düzeyinde değişmez.
- **Türetilmiş özellikler** (M1 §1.2; hepsi izinli alanların fonksiyonu):
  - `abs_rN = |r_N|`; sanal/ZI kanallar sıfırlanır. Sanal kanal kümesi: `constants.json` `ATTACKABLE` dışındaki WLS kanalları.
  - `top1`, `top2`: en büyük ve ikinci büyük `abs_rN`.
  - `kind_max_k`: `constants.json` `KIND` gruplarının her biri için en büyük `abs_rN`.
  - `logJ = log1p(J)`.
  - `mask_frac`: kullanılabilir kanal oranı.
  - **Kanonik x̂:** `generator/export_graph.py` `canon_xhat` (graf ekinde gate'li ve kilitli kod; G-A6: S8 §2 madde 1 işaret simetrisi ve `wrap2pi` sarması). Fonksiyon salt okunur içe aktarılır; kod değiştirilmez.
  - `topo_onehot`: `topology_id` tam değerinin tek-sıcak kodlaması. Sözlük yalnız ilgili dış katın eğitim gruplarından kurulur; görülmeyen değer tüm-sıfır olur.
- **Eksik kanal kuralı** (M1 §1.5):
  - `mask_avail = 0` olan WLS kanalında `z_i := h_i(x̂)`. h, gate'ten geçmiş bağımsız statik denetçinin yalnız numpy/scipy kullanan ölçüm fonksiyonudur: `generator/audit_static.py` `hx(xs, u, C)`, `generator/audit_static39.py` `hx(xs, u, C)`. Ağ sabitleri `C` `constants.json`'dan gelir; `u` (hat durumu) `topology_id`'den kurulur. Modül salt okunur içe aktarılır ve değiştirilmez. `gen_core*.py` kullanılmaz, çünkü ANDES'i içe aktarır ve `.venv-m1`'de ANDES yoktur [S, `generator/gen_core.py:6`]. h, kayıttaki ham `x_hat` ile değerlendirilir (saklanan `r` bu x̂'dan hesaplanmıştır: `static_core.py:76-81`); kanonik x̂ yalnız V-full özelliğidir.
  - Aynı kanallarda `r_i := 0` ve `r_N,i := 0`.
  - Eksik telemetri kanalında z, ölçeklemeden sonra 0 olur.
  - Kod sınaması h'yi kullanılabilir WLS kanallarında `h_i(x̂) = z_i − r_i` eşitliğiyle sınar (|fark| ≤ 1e-8, yalnız eğitim + sentetik).
  - Eksik kanal kuralından sonra herhangi bir girdi sütununda NaN ya da ±inf kalırsa koşu hiçbir şey yazmadan durur; başka doldurma yapılmaz.
- **Görünümler:**

| Görünüm | İçerik |
|---|---|
| V-mask | `mask_avail` (ikili, kanal başına), `mask_frac` |
| V-res | `r_N` (eksik kural sonrası; sanal sıfır), `abs_rN`, `top1`, `top2`, `kind_max_k`, `logJ`, `iters`, `mask_avail` |
| V-full | V-res + `z/σ` (eksik kural sonrası) + kanonik x̂ (θ REF'e göre, V) + `topo_onehot` |
| V-full−topo | V-full, `topo_onehot` çıkarılmış (çıkarma ablation'ı; plan R-1 [Ö, A-M1-9 açık]) |

- **Ön işleme:** ölçekleme (StandardScaler, ortalama/std, ddof = 0) ve `topo_onehot` sözlüğü yalnız ilgili eğitim katlarında uydurulur. İç katta iç eğitim katlarında, dış katta dış eğitim katlarında uydurulur. Bütün eğitim bölmesinden kurulmuş istatistikler (ör. `norm_train.json`) kullanılmaz.

## 4. Kollar, katlar, arama ve eşik

### 4.1 Kollar

| Kol | Görev | Görünüm | Model | Serbest parametre |
|---|---|---|---|---|
| B-J | T1 | — | skor = `numpy.minimum(-scipy.stats.chi2.logsf(J, dof), 700.0)`; dof = Σ_{i<M_WLS} mask_avail_i − N_ST (aşağıdaki χ² maddesiyle aynı dof). Ortak eşikle bu skor, M1 §4.2'deki J ≥ χ²_{m−n}(1−α) testinin α'sı %5 temiz yanlış alarma göre seçilmiş biçimidir | yok (eşik §4.4) |
| B-LNR | T1 | — | skor = `top1` | yok |
| M-MASK | T1 | V-mask | L2 lojistik regresyon | C |
| M-LR-res | T1 | V-res | L2 LR | C |
| M-LR-full | T1 | V-full | L2 LR | C |
| M-LR-full−topo | T1 | V-full−topo | L2 LR | C (ablation) |
| M-MLP | T1 | V-full | sklearn `MLPClassifier` | gizli katman, alpha |
| L-LNR | T2 | — | bara skoru = o baraya bağlı kanalların en büyük `abs_rN`'si | yok |
| L-LR | T2 | V-full | bara başına L2 LR | ortak C |
| K-SHUF | T1 | V-full | M-LR-full, eğitim katında etiketler grup içi karıştırılmış | denetim kolu |

- L-LNR: kanal i (i < M_WLS) için bara kümesi B(i): V, P, Q kanallarında {i mod NB}; Pf kanalında ℓ = i − 3NB, Qf kanalında ℓ = i − 3NB − NL olmak üzere {F[ℓ], T[ℓ]} (dal uçları; `hx` çıktı sırası `np.r_[V, P, Q, Pf, Qf]`, `audit_static.py:47`). Bara skoru s_b = max{`abs_rN`_i : b ∈ B(i)}; kanalı olmayan bara 0. Kod sınaması `KIND[:M_WLS]` blok sırasını, V/P/Q'da `RTU[i] = i mod NB`'yi ve Pf/Qf'de `RTU[i] = F[ℓ]`'yi sınar. L-LNR, plan model listesine (T2: bara başına LR) eklenmiş parametresiz bir tabandır (ML sözleşmesi §4; M1 §4.4 L-LNR emsali).
- **K-SHUF:** sızıntı alarmıdır (plan gate notu 3). Beklenen AUC ≈ 0,5; 0,55'i aşarsa bulgu olarak kullanıcıya gider.
- **χ² kuramsal eşiği** bilgi olarak raporlanır. dof = (kullanılabilir WLS kanal sayısı) − `N_ST`, `mask_avail` ve `constants.json`'dan türetilir. α = 0,05 için J ≥ χ²_dof(0,95) oranı temiz ve saldırılı satırlarda ayrı verilir. Birincil B-J eşiği §4.4'tür. dof ≤ 0 olan satır bulunursa koşu hiçbir şey yazmadan durur. 700.0 üst sınırı yalnız sayısal taşmayı önler (`scipy.stats.chi2.logsf` J ≈ 1.500–2.000 üstünde −inf döner; scikit-learn metrikleri sonsuz skoru reddeder; dof 1–132 için kırpılmamış skor 700'ü aşmadan sonsuza gitmez). Eşik 700.0'ın altındaysa kararlar χ² testiyle birebir aynıdır; bir dış katın eşiği 700.0'a eşitse koşu durur. Skoru 700.0'a kırpılan satırların sayısı sınıf başına raporlanır; kırpılan temiz satır yoksa ROC-AUC ve PR-AUC kırpmasız sıralamayla aynıdır.

### 4.2 Katlar

- **Dış katlar:** `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=20261110)`; grup = `group_id`, katman = `group_band` (`constants.json`). Eğitimde band başına 24 grup vardır (plan gate notu 2).
  - Grup → kat ataması `folds.json`'a yazılır.
  - Kat başına grup ve satır sayıları raporlanır.
  - Aynı atama bütün kollarda ve iki görevde kullanılır.
- **İç katlar** (yalnız öğrenilmiş kollarda, dış katın eğitim grupları içinde): `StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=20261111)`, aynı grup ve katman tanımıyla.
- Bir grubun bütün kayıtları (çapa, komşular, gürültü kopyaları, S-a ve onun S-b türevleri) aynı kattadır. Kod bunu `record_id` → `group_id` eşitliğiyle sınar.
- Dış katlar T1 satır kümesi üzerinde kurulur (satır sırası: S-a sonra S-b, artan `group_id`, grup içinde kayıt sırası; `y` = satırın `group_band`'ı; `groups` = `group_id`). İç katlar her dış katın eğitim satırlarıyla aynı sıra ve tanımla kurulur. `folds.json` dış atamayı ve dış kat başına iç atamayı içerir.

### 4.3 Arama bütçesi (öğrenilmiş kollar için eşit: 6 yapılandırma)

- **LR kolları** (M-MASK, M-LR-*, L-LR): `C ∈ {1e-3, 1e-2, 1e-1, 1, 10, 100}`, `penalty='l2'`, `solver='lbfgs'`, `max_iter=2000`.
- **M-MLP:** `hidden_layer_sizes ∈ {(64,), (128, 64)}` × `alpha ∈ {1e-4, 1e-3, 1e-2}`, `solver='adam'`, `learning_rate_init=1e-3`, `max_iter=200`, `batch_size=256`. `early_stopping=False`, çünkü sklearn'ün iç doğrulama ayrımı grup korumalı değildir.
- **Seçim ölçütü:** T1'de iç katlar üzerinde ortalama ROC-AUC; T2'de (L-LR) iç katlarda bara başına AUC'nin makro ortalaması (saldırı kümesi).
  - Eşitlikte daha basit yapılandırma seçilir: küçük C, küçük gizli katman, büyük alpha.
- **Sınıf ağırlığı:** bütün öğrenilmiş kollarda `class_weight='balanced'`. MLP'de aynı ağırlıklar `fit(..., sample_weight=...)` ile verilir [S, scikit-learn 1.7.2 `MLPClassifier.fit` imzasında `sample_weight` var]. Metrikler ağırlıksızdır.
- **Tohumlar:**
  - Model başlatma tohumları {20261110, …, 20261114} (M1 §1.4).
  - Arama yalnız 20261110 ile yapılır.
  - Seçilen yapılandırma her dış katta 5 tohumla yeniden uydurulur. Rapor 5 tohumun ortalaması ve aralığıdır.
  - LR belirlenimci olduğundan tek uydurma yeterlidir; tohum etkisi yoktur ve bu raporlanır.

### 4.4 Eşik ve çalışma noktası

- **Birincil eşik** (T1; M1 §4.5 [Ö, A-M1-8 açık]): her dış katta, o katın eğitim katlarındaki temiz (`c_A = 0`) satırların skorlarının 0,95 niceliği (`numpy.quantile`, `method='higher'`).
  - Öğrenilmiş kollarda bu skorlar iç kat dışı skorlardan alınır, böylece eğitim üstü iyimserlik önlenir. B-J ve B-LNR'de §4.1'deki skorlar doğrudan kullanılır (iç kat yoktur).
  - Eşik dış katın kat dışı satırlarına uygulanır.
  - Raporlanan "FPR %5'te yakalama", bu eşikle kat dışı yakalama oranıdır. Gerçekleşen kat dışı temiz yanlış alarm oranı da yazılır.
- **İkincil:** birleşik kat dışı skorlardan temiz satırların 0,95 niceliği (tek eşik). Bu iyimser referanstır ve öyle etiketlenir.
- **T2 karar kuralı:**
  - Bara başına olasılık ≥ 0,5 ise bara seçilir; Jaccard bu kümeyle hesaplanır.
  - top-k sabit k ∈ {1, 3}.
  - Ayrıca "kâhin-k" (k = gerçek `y_target` boyutu) raporlanır ve böyle etiketlenir.

### 4.5 Hesap tanımları (üretici ve denetçi aynı tanımı kullanır)

1. ROC-AUC `sklearn.metrics.roc_auc_score`, PR-AUC `sklearn.metrics.average_precision_score`; ikisi de ağırlıksız. Raporlanan kat dışı metrik, beş dış katın kat dışı skorları birleştirilerek hesaplanan tek değerdir; kat başına değerler bilgi olarak ayrıca yazılır. İç kat seçim ölçütü, üç iç katın her birinde ayrı hesaplanan değerin ortalamasıdır; eşitlik bu ortalamanın float64 tam eşitliğidir (MLP'de önce küçük gizli katman, sonra büyük alpha).
2. T1 kararı: `karar = 1[skor ≥ eşik]` (M1 §4.2 gösterimi).
3. T2 bara başına AUC REF dışı her bara için ayrı hesaplanır; tek sınıflı (tanımsız) bara makro ortalamaya girmez ve sayısı raporlanır; makro = tanımlı baraların ağırlıksız ortalaması. "Saldırı kümesi" = T2 satırlarında `c_A = 1` (Z1C §3 aile kuralı gereği C2-F, C2-R, C2-V, C2o, C3, D3 ile aynı küme); `attack_family` yalnız raporlamada kullanılır.
4. top-k isabet (k ∈ {1, 3}): kayıt başına 1[en yüksek k bara skorundan en az biri `y_target`'ta]; sıralama `numpy.argsort(-skor, kind='stable')` (eşitlikte küçük bara indisi önce). kâhin-k: k = |`y_target`| için |ilk k ∩ `y_target`| / k. Jaccard: S = {b : p_b ≥ 0,5}, |S ∩ Y| / |S ∪ Y|. Bu üçü saldırı kümesinde, boş `y_target`'lı kayıtlar çıkarılarak kayıt ortalamasıdır. Jaccard ve "yanlış bara seçme oranı" (temiz/D1/D2 satırlarında S ≠ ∅ olan satır oranı) yalnız L-LR için raporlanır; L-LNR skoru olasılık değildir.
5. MLP: `oof_t1.npz` tohum başına skor ve karar saklar. Her tohum için seçilen yapılandırma iç katlarda o tohumla yeniden uydurulur ve eşik o tohumun iç kat dışı temiz skorlarından alınır (20261110 için arama koşusu kullanılır). Metrikler tohum başına hesaplanır; rapor ortalama ve [en küçük, en büyük]'tür.
6. Bootstrap: `rng = numpy.random.default_rng(20261112)`; her yeniden örneklemede `idx = rng.integers(0, 72, size=72)` ile artan `group_id` sırasındaki 72 eğitim grubundan seçim yapılır ve seçilen her grubun bütün satırları çoğulluğuyla alınır. Bütün kollar ve metrikler aynı 1.000 örneklemi paylaşır; eşikler sabittir; MLP'de her örneklemde 5 tohumun metrik ortalaması alınır. Aralık `numpy.percentile(·, [2.5, 97.5])` (varsayılan `method='linear'`); tanımsız değer veren örneklemler çıkarılır ve sayısı yazılır.
7. K-SHUF: her dış katta M-LR-full için seçilmiş C kullanılır, iç arama yapılmaz. Etiketler `numpy.random.default_rng(20261115)` ile, dış kat 0…4 sırasında ve her katta artan `group_id` sırasında, her eğitim grubunun T1 `c_A` dizisine `rng.permutation` uygulanarak karıştırılır. AUC gerçek `c_A`'ya göre hesaplanır.
8. Sütun sırası §3 Görünümler tablosundaki sıradır; blok içinde kanal sırası kayıt sırasıdır; `kind_max_k` `KIND[:M_WLS]` gruplarını ilk görünüş sırasıyla verir (V, P, Q, Pf, Qf); `topo_onehot` sözlüğü sıralanmış (`sorted`) `topology_id` değerleridir; `mask_frac` = `mask_avail`'in bütün NC kanal üzerindeki ortalaması. StandardScaler öğrenilmiş kollarda bütün sütunlara uygulanır. LR ve MLP'nin kartta yazılmayan parametreleri scikit-learn 1.7.2 varsayılanıdır.

## 5. Metrikler ve raporlama

- **T1 birincil:** kat dışı ROC-AUC ve FPR %5'te yakalama (§4.4 birincil).
- **T1 ikincil:** PR-AUC; ikincil eşikle yakalama; gerçekleşen yanlış alarm.
- **T1 katmanları** (yalnız eğitim, kat dışı):
  - K3 aile (C2o ayrı satır; temiz/D1/D2 yanlış alarm satırları);
  - gizlilik (S-b): IEEE14'te `stealth_pass`. IEEE39'da birincil katman `stealth_pass_cal`'dır (`on_kayit/IEEE39_VERI_SOZLESMESI.md` :279, :347); eski `stealth_pass` ikincil olarak, paydasıyla ve temiz kayıtlarda ≈ %40 yanlış alarm sınırı notuyla verilir (:275). `stealth_pass_cal = −1` satırları ayrı satırda sayılır.
  - K4 büyüklük dilimi (Z1-b §3 kuralı ve `strata_v1/report.json` q1, q2);
  - K5 DoS düzeyi (D1 `dos_rate`, D2 `len(rtu_lost)`);
  - K2 topoloji (base/n1);
  - K1 yük bandı.
  - K6 olay tipi: `record_id`'nin ikinci parçası (`op_id`; `export_graph.op_id_of`) `^g(\d+)_d(\d+)$` ise `none`, `^g(\d+)_d(\d+)_(drift|loadstep|n1)(\d+)$` ise üçüncü yakalama grubu; başka biçimde koşu durur. Bu, Z1-b K6'nın (`points.json` `event_type`) üretim kodunda `op_id` son ekine yazılan aynı değerden türetilmiş eşdeğeridir (`generator/full.py:62,70`, `generator/full39.py:183,191`); `points.json` açılmaz; `event_type` yalnız raporlama katmanıdır (M1 §1.2 istisnası). Ön koşul: `n1` ⇔ `topology_id ≠ base`; ihlalde koşu durur. Temiz/D1/D2 yanlış alarm oranı K6'ya göre ayrıca verilir (M1 §4.5 H7b emsali).
- **T2 birincil:** saldırı kümesinde bara başına kat dışı ROC-AUC (makro ve bara başına).
- **T2 ikincil:** top-1/top-3 isabet; Jaccard (eşik 0,5); kâhin-k; temiz/D1/D2 satırlarında yanlış bara seçme oranı.
- **Belirsizlik:** 72 eğitim grubu üzerinden grup bootstrap. 1.000 yeniden örnekleme, `numpy.random.default_rng(20261112)`; %95 yüzdelik aralık. Kat dışı tahminler sabit tutulur, yalnız gruplar yeniden örneklenir.
- **Çıktılar** (`runs/<sys>_baseline_v1/`):
  - `oof_t1.npz`: `record_id`, kat, kol başına skor ve karar.
  - `oof_t2.npz`: `record_id`, kat, bara başına skor.
  - `folds.json`, `hp_trials.jsonl` (bütün arama), `report.json`, `manifest.json` (kod, girdi ve kilit SHA'ları; sürümler; tohumlar), `access_log.jsonl`.
  - `audit.json` ve `audit_access_log.jsonl` denetçi tarafından yazılır.
- Test ve kalibrasyon için hiçbir değer üretilmez. Doğrulama ve test sayımları yalnız mevcut raporlardan, bilgi olarak alınır.
- Test skoru yalnız M2-c (IEEE14) ya da M-39 (IEEE39) ön kaydına kol olarak giren tabanlar için tek açılışta raporlanır (plan §3 A6).

## 6. Bağımsız denetçi (`generator/audit_baseline_z1.py`)

Denetçi bu kartı okur, üretici kodunu okumaz. Aşağıdakileri sınar:

1. **Girdi ve erişim:** `access_log`'da yalnız eğitim grubu dosyaları ve izinli üyeler bulunur. Kat başına grup ayrıklığı tutar. Kat ataması `folds.json` ile tutarlıdır.
2. **Metrik yeniden hesabı:** kayıtlı kat dışı skorlardan bütün metrikleri yeniden hesaplar ve `report.json` ile eşitliğini sınar (1e-12).
3. **Bağımsız yeniden uydurma:** bir dış katta (kat 0) M-LR-full ve B-J'yi kendi kodunla baştan kurar; özellikler, ölçekleme ve seçilen C ile skorları karşılaştırır (|fark| ≤ 1e-6). Ayrıca dış kat 0'ın eşiğini yeniden hesaplar.
4. Satır kümesi: T1 S-a ve S-b satır sayıları `runs/<sys>_join_v1/report.json` `counts` eğitim hücrelerindeki `n_in_row_set` ile; aile başına T1 sayıları, T2 satır sayısı ve boş `y_target`'lı saldırı kaydı sayısı `runs/<sys>_localization_v1/report.json` `by_family_split[<aşama>][<aile>]['train']` alanlarındaki `n`, `bus_label_defined` ve `empty_y_target` ile eşittir.
5. **İzin listesi:** `manifest.json`'daki özellik adlarının kaynak alanları izin listesindedir; `forbid` kesişimi boştur.
6. **K-SHUF:** AUC ≤ 0,55.
7. **Kod sınaması ve öz-sınama:** yalnız sentetik veri ve adı verilen eğitim grupları (ör. IEEE14 g2, g3) kullanılır.
8. Tohumlar ve katlar: `manifest.json`'daki tohumlar (dış kat 20261110, iç kat 20261111, model 20261110…20261114, bootstrap 20261112, K-SHUF 20261115) bu kartla eşittir. Denetçi `folds.json`'daki dış ve iç atamaları §4.2'deki girdilerle `StratifiedGroupKFold`'u yeniden koşarak birebir yeniden üretir; kat başına band dağılımını bilgi olarak yazar.
9. K6: K3 × K6 eğitim sayımları `runs/<sys>_strata_v1/report.json` `counts` tablosunun `split = train` satırlarının toplamıyla eşittir.

## 7. Ortam, bütçe ve çıktı kökü (ML sözleşmesi §6)

- **Ortam:** `E:/1001 projesi 2026/ip2_faz0_sse_fdia_dos/.venv-m1/Scripts/python.exe` [S]: Python 3.12.10, numpy 2.3.5, scikit-learn 1.7.2, scipy 1.17.0. `-B` ile koşulur.
  - `audit_static*.py` ve `export_graph.py` içe aktarımı bu ortamda çalışmalıdır (ikisi de yalnız numpy/scipy ve standart kütüphane kullanır [S, dosya başları]). Çalışmazsa durulur ve kart gate'ine geri dönülür.
- **İş parçacıkları:** `OPENBLAS_NUM_THREADS = OMP_NUM_THREADS = MKL_NUM_THREADS = 1`; tek süreç.
- **Bellek:** ≤ 6 GB (IEEE39 S5 kuralı; IEEE14'te de aynı sınır). Tepe bellek `manifest.json`'a yazılır; aşımda durulur.
- **Zaman bütçesi:** kod sınamasında ölçülen sürenin tam koşuya ölçeklenmiş değerinin 2 katı. Değer koşu ekinde sabitlenir; aşımda durulur. Yeniden koşu `_v2` ister.
- **Çıktı kökü:** `runs/<sys>_baseline_v1/`. Klasör varsa üretici durur.
- **Sorumlu:** kök ajan.
- Ayrıntılı komutlar ve durdurma tablosu koşu ekindedir (`plan_taslak/Z1D_TABAN_KOSU_EKI.md`, B7).

## 8. Açık noktalar [A]

- `topology_id` V-full'de girdidir; V-full−topo ablation'ı karşılaştırma içindir (A-M1-9 açık).
