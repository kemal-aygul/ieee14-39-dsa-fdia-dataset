# Veri kartı: IEEE14 DSA–FDIA–DoS veri kümesi

**Sürüm:** v1.2, 19 Kasım 2026. Dayanak commit: `b99b7d5`. Bu sürümü içeren commit'in kimliği `docs/DURUM.md`'nin 19 Kasım kart v1.2 girdisine yazılır.
**Sürüm geçmişi:** v1.0, 14 Kasım 2026, dayanak `9ef41bb` (Z1-d A5). v1.1, 17 Kasım 2026: yalnız dağıtım ve doğrulayıcı satırları (başlık, §7, §8 yayın listesi, §9 arşiv ve doğrulayıcı satırları, §10 durum sözlüğü ve `_ek_G` madde 10–11, §11); bilimsel içerik ve sayılar değişmedi. v1.2, 19 Kasım 2026: bağımsız veri incelemesinin (Fable, 19 Kasım; `docs/DURUM.md`) hızlı kazanım maddeleri: §3.1 kullanım uyarıları ve yeni §5.3; belge gate'i (Opus) tur 1 BLOCK, düzeltmelerle yeniden gate; kilitler, veri ve önceki sayılar değişmedi.
**Durum:** A5-3 bağımsız olgu denetiminden (`runs/z1d_a5_olgu/`) ve A5-4 belge gate'inden (koşullu PASS; R-1…R-9 uygulandı, `docs/DURUM.md` Z1-d A5 girdisi) geçmiştir. v1.1 değişiklikleri ayrı belge gate'inden geçmiştir (`docs/DURUM.md`, 17 Kasım). `on_kayit/` altına dondurulmaz (karar U-A5-1); sürümlü bir belge olarak kökte tutulur.
**Kapsam sınırı:** Bu kart var olan kilitli rapor, kart ve kilitleri özetler. Yeni ölçüm ya da istatistik üretmez. Test ve kalibrasyon bölmeleri için yalnız sayım verilir. Kitap bölümü ve proje iş paketleri ayrı kapsamdır; bu kart onların tamamlandığını göstermez.

**Kanıt etiketleri** (`AGENTS.md` kural 4): [R] rehber; [K] karar; [Ö] öneri; [S] ölçülmüş (dosya yolu verilir); [E] keşif (kanıt değil); [A] açık karar.

**Kaynak kısaltmaları:** `kilit_G`, `kilit_Sa`, `kilit_Sb`, `kilit_Z1a`, `kilit_Z1b`, `kilit_Z1c`, `kilit_Z1d` sırasıyla `on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json`, `..._ek_Sa.json`, `..._ek_Sb.json`, `..._ek_Z1a.json`, `..._ek_Z1b.json`, `..._ek_Z1c.json`, `..._ek_Z1d.json` dosyalarıdır; `kilit_kök` `on_kayit/analiz_kumesi_kilidi_ieee14.json` dosyasıdır (SHA'lar §9). `DURUM` = `docs/DURUM.md`.

**Terimler.** «Test dışı» = eğitim + doğrulama + kalibrasyon havuzu (S-a'da 8.640 + 2.160 + 1.440 = 12.240 kayıt; `kilit_Z1d` `counts`, toplam kontrolü). Kartta «test dışı» denen oranlar kalibrasyon bölmesini de içerir; bunlar üretim sırasında [K, S-K3] kararıyla (`on_kayit/EK_S_STATIK_TEMIZ.md` §2 E3 ve §5 T3; `on_kayit/EK_Sb_SIBER_TUREVLER.md` §3.1 ve §8 T5; [A-1] yalnız IEEE39 kararıdır, 8 Kasım 2026) test dışı havuzda hesaplanmıştır ve bu kartın yeni hesabı değildir. «Yayım» = kamuya açık yayın; hiçbir veri kamuya açık yayımlanmamıştır. Özel (private) GitHub deposunda git ile izlenen dosyalar ve özel depodaki GitHub Release kamuya açık yayın sayılmaz; bunlar §7'de ayrı ayrı yazılmıştır.

## 1. Amaç ve kapsam

- **Amaç [K].** TÜBİTAK 1001 İP-2 ön analizi (proje no. 126E431) için ANDES 2.0.0 ile üretilmiş bir veri kümesidir. Üç iş içindir: dinamik güvenlik değerlendirmesi (DSA), yanlış veri enjeksiyonu (FDIA) tespiti ve ölçüm kaybı (DoS) altında durum kestirimi. Kaynak: `README.md`, `TEKNIK_RAPOR.md` §1.
- **Sistem [S].** ANDES yerleşik `ieee14_full` modeli: 14 bara, 20 dal, 5 senkron jeneratör, bara 1 slack; vaka dosyası değiştirilmez, değişiklikler bellekte yapılır (`TEKNIK_RAPOR.md` §2). Vaka SHA-256: `ed5a7551ca9258fba9988fc8bdf9d66842f786141d607b99f389a1b6c52bc137` (`runs/full_v1/manifest.json` `case_sha`).
- **Üç katman [S].** (i) dinamik adım: 120 grup, 3.600 işletme noktası, kritik temizleme süresi (CCT) etiketleri; (ii) S-a: 14.400 temiz ölçüm kaydı ve WLS durum kestirimi; (iii) S-b: 9 aile, 129.600 saldırı ve ölçüm kaybı türevi. Üzerine beş türev ek gelir: graf eki (G), sızıntı denetimi (Z1-a), yerelleştirme etiketleri (Z1-c), değerlendirme katmanları (Z1-b) ve birleştirme tablosu (Z1-d A4). Bu beş ek yeni benzetim yapmaz; mevcut kayıtlardan türetilir (TDS yok).
- **Kapsam dışı [K].**
  - Öğrenilmiş model sonuçları (M1-b, M1-c, M2) ve taban skor çerçevesi (A6) bu kartın konusu değildir.
  - Veri yayımı, DOI ve lisans ilanı (karar U-A5-4; bkz. §8).
  - Zamana yayılan saldırılar ve iletişim ağı benzetimi (`TEKNIK_RAPOR.md` §11).
  - Gerçek SCADA/PMU ağlarına genellenebilirlik iddiası.
  - IEEE14 ile IEEE39 kümeleri ayrıdır, birleştirilmez; sistemler arası tespit edilebilirlik karşılaştırması yapılmaz (`README.md` iddia sınırları).

## 2. Üretim süreci

### 2.1 Ortam ve kod [S]

- ANDES 2.0.0, Python 3.12.10, numpy 2.3.5, Windows 11 (`runs/static_b_0411896d/report.json` `manifest`; `runs/full_v1/manifest.json`).
- Dinamik koşu zaman adımı 1/120 s'dir (`TEKNIK_RAPOR.md` §2). Modelleme için scikit-learn 1.7.2 ayrı bir ortamdadır; bu veri üretimine girmez.
- Üretim çekirdeği `generator/gen_core.py` (SHA-256 `2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829`, `report.json` `manifest.gen_core_sha`) kilitlerden sonra değiştirilmez (`AGENTS.md` kural 3).
- Dinamik ana koşu sürümü `be3f2970…`, ek koşu sürümü `1342feda…`; statik adım sürümü `0411896d3b814d9e360a347d5578792dc1506c4de05d5d3c293e5287623c48b7` (`runs/full_v1/manifest.json`, `runs/full_v1_ext_1342feda/manifest.json`, `kilit_Sa` `generator_version`).

### 2.2 Dinamik adım (ANDES, TDS) [S]

- **Grup ve nokta.** Her grup bir yük seviyesidir: yük çarpanı α ∈ [0,9; 1,2] üç banda katmanlı çekilir, her baraya ±%5 bağımsız sapma eklenir; her yük seviyesinde 5 üretim dağılımı örneklenir, farkı slack karşılar (`TEKNIK_RAPOR.md` §3.1). Her geçerli dağılım bir çapadır; çapa başına 6 nokta vardır: çapa, 1 kayma, 3 yük basamağı, 1 N-1 dal çıkışı (§3.2). Toplam 120 grup ve 3.600 nokta; G = 1 (DSA kapsamı) nokta sayısı 3.000'dir (`DURUM`, 1 Kasım "örnek sayısı kararı").
- **Koşular.** Ana koşu `runs/full_v1/` (60 grup) ve ek koşu `runs/full_v1_ext_1342feda/` (grup 60–119, tohum 20261103 bölme dosyası). İkisi de `success = true`; TDS sayıları 16.117 ve 16.361 (`DURUM`, 2 Kasım 00:33 ve 05:19). Analiz kümesi birleşik 120 gruptur ve 2 Kasım 2026 09:32:01'de kilitlenmiştir (`kilit_kök`).
- **Arıza ve CCT.** Etiket tek arıza senaryosu κ1 = Line_1 @ bara 1 için hesaplanır: üç fazlı kısa devre t = 1,0 s, temizleme anında dal açılır. CCT [20; 500] ms aralığında 5 ms çözünürlükle ikili aramayla bulunur; kararlılık ölçütü herhangi bir makinenin açısının eylemsizlik merkezinden 180°'den fazla ayrılmasıdır (`TEKNIK_RAPOR.md` §3.3). Çözücü hatası veren deneme hiçbir yönde sınır üretmez, önceden tanımlı yeniden denemelerle tekrarlanır (`DURUM`, 31 Ekim BL2 ve v1.3 §10).
- **Etiket [K].** Birincil eşik θ = 250 ms, ikincil θ_s = 200 ms (`runs/full_v1/manifest.json` `theta`, `theta_s`). y* = 1 güvenli (CCT ≥ θ), y* = 0 güvensiz (CCT < θ); arama θ'yı belirleyemezse etiket belirsizdir ve analize girmez (`TEKNIK_RAPOR.md` §3.4). θ bir standarttan türetilmemiş, literatürle tutarlı bir çalışma varsayımıdır [K, `DURUM` 1 Kasım].
- **Geçerlilik denetimleri [S].** Bağımsız `audit_raw.py` ana koşuda T15 için 424, ek koşuda 460 sınama yaptı; tutarsızlık 0 (`DURUM`, 2 Kasım). Arızasız benzetim geçme koşulu karşılandı (`success = true`).

### 2.3 S-a: temiz ölçüm ve WLS [S]

- Her fiziksel noktadan 4 bağımsız gürültü örneği alınır: 3.600 × 4 = 14.400 kayıt (`runs/static_a_0411896d/report.json`; koşu 2 Kasım 16:30–16:36, 338,1 s; tohum 20261031). Dört örnek aynı etiketi taşır ve bağımsız örnek sayılmaz (`TEKNIK_RAPOR.md` §5).
- **Ölçüm modeli [K].** 92 kanal: V (14), P ve Q enjeksiyonu (bara 7 dışında 13 + 13), Pf ve Qf (gönderen uç, 20 + 20), bara 7'de sanal P = Q = 0 (2), jeneratör telemetrisi Pg ve Qg (5 + 5). WLS kanalı 82'dir (80 sensör ve 2 sanal); telemetri kestirime girmez (`runs/ieee14_graph_v1/channel_map.json` `n_channels = 92`, `n_wls = 82`; `on_kayit/EK_S_STATIK_TEMIZ.md` §3). σ (pu, 100 MVA): V 0,01; P 0,02; Q 0,03; Pf 0,02; Qf 0,03; Pg 0,02; Qg 0,03; sanal 1e-4. σ değerleri pratik kılavuz düzeyindedir, standarttan türetilmemiştir [Ö, `EK_S_STATIK_TEMIZ.md` §3]; kaynak arşivi `kaynaklar/sigma/`.
- **WLS.** Durum 27 bileşendir (13 açı ve 14 genlik; ref açısı çıkarılmış); düz başlangıçtan kestirilir. Her kayıtta x̂, r, r_N, J, iterasyon sayısı ve yakınsama kodu saklanır (`TEKNIK_RAPOR.md` §4.2; `on_kayit/Z1C_TANIM_KARTI.md` §3: N_ST = 27).
- Testler: T2 (gürültüsüz ölçümde durumun geri bulunması) 3.600/3.600; T7, T8, T13b-a, S-T0 geçti; `audit_static.py` 9/9 PASS (`DURUM`, 2 Kasım S-a girdisi).

### 2.4 S-b: FDIA ve DoS türevleri [S]

Her S-a kaydı için 9 türev denenir; en çok 129.600 kayıt. Tanım kaynağı `on_kayit/EK_Sb_SIBER_TUREVLER.md` §2.

| Kod | Aile | Erişim | `c_A` | `dos` |
|---|---|---|---|---|
| C1 | Sabit ofset: 1–3 kanal, ±10–20σ | Tam | 1 | 0 |
| C2-F | Sinsi FDIA | Tam | 1 | 0 |
| C2-R | Sinsi FDIA | 3–4 rastgele RTU | 1 | 0 |
| C2-V | Sinsi FDIA | V genlikleri güvenli | 1 | 0 |
| C2o | Sinsi FDIA, kâhin üst sınırı (x* tabanlı) | Tam | 1 | 0 |
| C3 | Akla yatkın hedefli sinsi FDIA | Tam | 1 | 0 |
| D1 | Rastgele kanal kaybı, p ∈ {0,05; 0,10; 0,20; 0,30} | — | 0 | 1 |
| D2 | RTU kaybı, k ∈ {1, 2} | — | 0 | 1 |
| D3 | C2-F ve D1 (p = 0,10) | Tam | 1 | 1 |

- **Temiz tanımı:** `c_A = 0 ∧ dos = 0`, yani yalnız S-a kayıtları. Sınıflandırıcı hedefi `c_A`'dır; D1/D2 negatif sınıftadır ama %5 temiz yanlış alarm eşiğini belirleyen kümeye girmez [K, A-M1-1].
- **Uygulanamayan türev:** hedef kümesi ya da C3 kuralları sağlanamayan türev `feasible = 0` ve `c_A = −1` taşır; dışa aktarımda yoktur. Dışa aktarılan satır kümesi: S-a `se_code = ok`; S-b `feasible = 1 ∧ se_code = ok`.
- **Koşu [S].** `runs/static_b_0411896d/`, 2 Kasım 19:27–22:24, 10.616,6 s, tek süreç; 129.600 kayıt (eğitim, doğrulama, kalibrasyon, test: 77.760 / 19.440 / 12.960 / 19.440), dışa aktarılan 115.262 (`report.json` `by_split`, `n_export`). Test kodları T4, T6, T7, T8, T13b-b (10 çapa, 360 kayıt, fark 0), T16 ve S-T0 geçti; durdurma yok (`success = true`).
- **Dışa aktarılmayan kayıtlar [S].** 129.600 → 115.262 farkı `feasible = 0` ya da `se_code ≠ ok` kayıtlardır; aile, bölme ve neden sayıları `runs/ieee14_graph_v1/report.json` `stages.b` altındadır (`kilit_G` açık madde 15). Eğitimde dışa aktarılmayanlar: C2-R 8.316 ve C3 258 (uygulanamaz), D1 11 (yakınsamadı) ve 9 (gözlemlenemez), D2 9 (gözlemlenemez).
- **Tekrarlanabilirlik [S].** 72 eğitim kaydı (S-a) ve eğitim türevleri tohumdan bit düzeyinde yeniden üretilmiştir; S-b için gate bunu 120 grubun skaler alanları ve 8 grup (8.640 kayıt) üzerinde bağımsız hesapla doğrulamıştır (`DURUM`, 2 Kasım).

### 2.5 Türev ekler [S]

| Ek | Ne yapar | Klasör | Kilit |
|---|---|---|---|
| Graf eki (G) | Satır kümesini düğüm/kenar özellikleri olarak yeniden düzenler | `runs/ieee14_graph_v1/` | `kilit_G` |
| Z1-a | Bölmeler arası sızıntı ve yakın-kopya denetimi | `runs/ieee14_leakage_v1/` | `kilit_Z1a` |
| Z1-c | Bara ve kanal düzeyinde yerelleştirme etiketleri | `runs/ieee14_localization_v1/` | `kilit_Z1c` |
| Z1-b | Değerlendirme katmanlarının kimlik listeleri | `runs/ieee14_strata_v1/` | `kilit_Z1b` |
| Z1-d A4 | Kayıt–etiket birleştirme tablosu | `runs/ieee14_join_v1/` | `kilit_Z1d` |

## 3. Alan sözlüğü

Bölüm etiketi: bu bölümdeki alan adları, sütun listeleri ve sayılar [S] (dosya yolu her satırda ya da başlıkta verilmiştir); [K] ve [Ö] ile işaretlenenler karar ve önerilerdir.

### 3.1 Düz özellikler (`feature_schema*.json`)

- **Şema dosyaları.** Dinamik adım `feature_schema.json` (v1.2.1); statik adım `feature_schema_1.3.0.json` (SHA-256 `b6cc2516a744b70edee18aa467c814291b793a244690ecc3061c88b6af325c5e`, `kilit_Sa` ve `kilit_Sb` `feature_schema_sha`). 1.3.0 izin listesini değiştirmez, yalnız yasak listeyi genişletir [K, S-K5]. Şemalar elle yazılmıştır, üretim kodundan türetilmez.
- **İzin listesi (12 alan):** `topology_id`, `kappa_id`, `z`, `sigma`, `mask_avail`, `channel_meta`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code` (`feature_schema_1.3.0.json` `allow`).
- **Yasak liste (103 ad):** meta (52; ör. `record_id`, `group_id`, `split`, `attack_family`, `feasible`, `stealth_pass`, `target_magnitude`, `seed_key`), kâhin (17; ör. gerçek durum, gürültüsüz ölçüm, saldırı vektörü a) ve etiket (34; ör. `c_A`, `mask_true`, `cct_*`, `G`). Kâhin ya da etiket alanının girdiye sızmadığı T7 ile pozitif ve negatif olarak sınanır (`DURUM`, 1 Kasım B3; `TEKNIK_RAPOR.md` §5).
- **Kimlik biçimi.** `record_id = <a|b>:<op_id>:<noise_id>[:<aile>]`; `op_id` ilk parçadan grubu verir (`runs/ieee14_graph_v1/graph_schema_1.0.json` `record_id_parse`). `record_id` kimlik sütunudur, model girdisi değildir.
- **Kayıt alanları.** Kayıtlar grup başına `records_g<N>.npz` dosyalarındadır; her kayıt üç tür alan taşır: model girdisi olabilen alanlar, kâhin alanları ve etiket/meta alanları (`TEKNIK_RAPOR.md` §5). `features_primary.npz` şema 1.3.0 dışa aktarımıdır; satır kimliği yoktur (bkz. §5.1.8).
- **Birimler.** V, P, Q, Pf, Qf, Pg, Qg per-unit (100 MVA); açılar radyan; r_N ve J boyutsuz (`graph_schema_1.0.json` `units`).
- **Kullanım uyarıları (v1.2) [Ö; dayanaklar: A-Z3/A-Z10 (§5.1.9), `kilit_Sb` madde 6 (§5.1.8), `on_kayit/IEEE39_VERI_SOZLESMESI.md` :279].** Ham kayıtlardaki şu alanlar dış kullanıcıyı yanıltabilir:
  - `changed_buses`: sayısal kalıntı içerir ve REF'i dışlar; bara etiketi için Z1-c `y_target`/`y_changed` kullanılır (§5.1.9).
  - `stealth_pass`: IEEE14'te kanal sayısına göre ayarlanmamıştır; temiz kayıtların %18,5'i de testi geçemez, ayrıntı §5.3.2. Sinsilik katmanı olarak okunurken bu taban birlikte verilir.
  - `features_primary.npz`: satır kimliği taşımaz ve test satırlarını içerir; eşleme yalnız §5.1.8 kuralıyla yapılır. Kimlikli erişim için graf eki ve Z1-d tablosu kullanılır.

### 3.2 Graf alanları (`graph_schema_1.0.json`, `channel_map.json`)

Graf eki G, S-a ve S-b satır kümesini (S-a 14.400; S-b 115.262) düğüm ve kenar özellikleri olarak yazar. Alan sözlüğü `runs/ieee14_graph_v1/graph_schema_1.0.json`, kanal eşlemesi `runs/ieee14_graph_v1/channel_map.json` dosyalarındadır; ikisi `kilit_G` ile SHA'ya bağlıdır (açık madde 1). Üretim kartı `on_kayit/GRAF_URETIM_KARTI_G1b.md`.

- **Düğüm sütunları (20):** `z_V`, `mask_V`, `sigma_V`, `z_P`, `mask_P`, `sigma_P`, `z_Q`, `mask_Q`, `sigma_Q`, `xhat_theta`, `xhat_V`, `rN_V`, `rN_P`, `rN_Q`, `z_Pg`, `mask_Pg`, `sigma_Pg`, `z_Qg`, `mask_Qg`, `sigma_Qg`.
- **Kenar sütunları (8):** `z_Pf`, `mask_Pf`, `sigma_Pf`, `rN_Pf`, `z_Qf`, `mask_Qf`, `sigma_Qf`, `rN_Qf`.
- **Statik özellikler:** düğüm `is_load`, `is_gen`, `is_slack`, `is_zi`, `shunt_G`, `shunt_B`; kenar `GHK`, `BHK`, `BH`, `TAP`, `PHI`; `graph_static.npz` ayrıca `edge_index`, `line_idx`, `gen_bus`, `ref_bus`, `zi_buses`, `zi_channels` taşır.
- **Kayıt başına:** `record_id`, `x_node`, `x_edge`, `edge_active`, `J`, `iters` (`graph_records_<sa|sb>_g<N>.npz`).
- **Yasak liste (170 ad):** iki şemanın birleşimi; ayrıca graf dosyasına taşınmayan kaynak alanlar (`channel_meta`, `kappa_id`, `r`, `se_code`, `topology_id`) `not_carried_source` altındadır.
- **Kararlar [K, 11 Kasım 2026, "Hepsi öneriyle uygun"]:**
  - **G-A1 yönlü kenar.** Pf ve Qf yalnız F ucunda ölçülür; yükleyici ters kenara yön bayrağı ekler (`kilit_G` açık madde 2).
  - **G-A2 N-1.** Kesik hatta `edge_active = 0`; kanalın z, σ, maske ve r_N değerleri kaynakla aynıdır (madde 2).
  - **DSA tarafı.** Graf neredeyse sabittir: yalnız G = 1 noktalar, taban topoloji; dinamik zaman serisi yoktur (madde 3).
  - **G-A6 kanonik x̂.** Graf `x_hat` S8 §2 madde 1'e ve θ sarmasına göre kanoniktir; ham x̂ kaynak kayıtta kalır. IEEE14 eğitiminde kanonikleştirmenin değiştirdiği kayıt 0'dır (S-a 8.640 ve S-b 69.157 eğitim kaydının hepsi `none`; `runs/ieee14_graph_v1/report.json` `stages.*.splits.train.canon`; madde 4).
  - **G-A7 NaN.** Kaynak NaN değerleri aynen saklanır, doldurma yalnız yükleyicidedir; sanal (ZI) kanallar ölçeklemeye girmez. `norm_train.json` yalnız S-a eğitim bölmesinden, kanal türü başına, `mask_avail = 1` ve sonlu değerlerle hesaplanır; std ddof = 0 (madde 5).
  - **G-A5.** Bu veri bir GNN modeli eğitmez; GNN yalnız M2 ön kaydına kol olarak girerse ön kayıtlıdır, aksi hâlde sonuçlar [E] sayılır (`graph_schema_1.0.json` `policy`).
- **Fizik tutarlılığı.** G-T3 (h(x) tutarlılığı, < 1e-9) yalnız kod sınamasında yapılmıştır (`runs/graph_codetest_ca53d953/report.json`, SHA `5d25f45a151a9d8681fd597b716dedd68a7d937e691061979d8c55d2d595f1b2`; yalnız eğitim ve sentetik veri); üretimde `graph_static` parametrelerinin ve x̂ gidiş-dönüşünün bit eşitliğiyle taşınır (açık madde 7).
- **Sonuç gate'i bulguları [S].** `audit_graph` 16/16 PASS; satır sayısı `features_primary` ile eşit (S-a 14.400, S-b 115.262); G-T6 belirlenimcilik 241/241 npz SHA eşit; bağımsız yalnız-eğitim noktasal denetim (g2, g119) bit düzeyinde aynı (madde 14).
- **PyG.** `Data` dönüşümü torch bulunmadığı için sınanmamıştır; herhangi bir GNN kolundan önce torch'lu ortamda sınanmalıdır (açık madde 6; A6'da ertelendi).

### 3.3 Yerelleştirme etiketleri (Z1-c)

Tanım kartı `on_kayit/Z1C_TANIM_KARTI.md`, koşu eki `on_kayit/Z1C_KOSU_EKI.md`; dosyalar `runs/ieee14_localization_v1/labels_loc_<sa|sb>_g<N>.npz` (yerel, git dışı) ve `schema.json`. Satır kümesi graf eki ile aynıdır (S-a 14.400; S-b 115.262; `kilit_Z1c` `audit_rows_total`).

| Alan | Tür | Anlam |
|---|---|---|
| `record_id` | metin | Aynı grubun graf kayıt dosyasındaki dizi ile bit düzeyinde aynı |
| `y_target` | bool, kayıt × NB (14) | Birincil: b ∈ `target_buses` ve m_b > ε |
| `y_changed` | bool, kayıt × NB | İkincil: m_b > ε; REF dahildir |
| `y_channel` | bool, kayıt × 92 | `mask_true` (= supp(a)) aynen |
| `bus_label_defined` | bool | C1 için `false`; diğer bütün aileler için `true` |

- **Tanım [K, A-Z3, A-Z8].** m_b = max(|c_θ,b|, |c_V,b|) / max|c|; REF barada yalnız V bileşeni vardır. ε = 1e-6 göreli, koşudan önce kartta sabitlenmiştir. Bara sırası 0 tabanlıdır ve graf düğüm sırasıyla aynıdır (`Z1C_TANIM_KARTI.md` §3).
- **Aile kuralı.** C2-F, C2-R, C2-V, C2o, C3 ve D3'ün saldırı kısmı: bara etiketi tanımlıdır. C1: `c` sıfır vektördür, yalnız kanal düzeyi etiket vardır. Temiz ve D1/D2: bara etiketi tanımlıdır ve tüm sıfırdır; D1/D2 ayrı katman olarak raporlanır (A-M1-1).
- **Bulgular [S, `kilit_Z1c`].** Boş `y_target` olan saldırı kaydı 0; REF ∈ `y_changed` 0 kayıt (IEEE14'te c_V,ref eğitimde hep tam sıfırdır); C2-R'de m_b ≤ ε kalan hedef bara 180 (eğitim 106, doğrulama 26, kalibrasyon 18, test 30; yalnız sayım). Boş `y_target` kayıtlarının ölçütte ele alınışı M2-c ön kaydına bırakılmıştır (açık madde 1).
- **Doğrulama [S].** `audit_localization` 27/27 PASS; gate 72 eğitim grubunu (8.640 S-a ve 69.157 S-b satırı) bağımsız kodla yeniden türetti: bit düzeyinde 0 fark (`DURUM`, 13 Kasım Z1-c IEEE14).

### 3.4 Birleştirme tablosu (Z1-d A4)

Tanım kartı `on_kayit/Z1D_BIRLESTIRME_KARTI.md`, koşu eki `on_kayit/Z1D_KOSU_EKI.md`. `runs/ieee14_join_v1/join_table.npz` (yerel, git dışı) her kaydı bütün etiket ve veri dosyalarına bağlar; sütun sözlüğü `runs/ieee14_join_v1/schema.json` içindedir (git'te). Tabloda etiket ya da ölçüm değeri yoktur; yalnız kimlik, bölme ve dosya göstergeleri vardır.

- **Satır sayısı [S, `kilit_Z1d`].** 144.000 (S-a 14.400, S-b 129.600); satır kümesinde S-a 14.400 ve S-b 115.262; DSA etiketi anahtarı olan satır S-a 12.400 ve S-b 111.600; DSA anahtarı olan farklı `op_id` 3.100.
- **Sütunlar** (`Z1D_BIRLESTIRME_KARTI.md` §3): `record_id`, `stage`, `op_id`, `group_id`, `split`, `pidx`, `noise_id`, `parent_record_id`, `rec_file`/`rec_row`, `alog_file`/`alog_line`, `dsa_file`, `in_row_set`, `graph_file`/`graph_row`, `loc_file`/`loc_row`, `strata_row`, `fp_file`/`fp_row`. Eksik gösterge −1 (metinde `""`) olur.
- **Kullanım notları** (`schema.json`, kart §6): (i) tablonun hiçbir sütunu model girdisi değildir; `record_id`'nin dördüncü parçası `attack_family`'dir ve `c_A`'yı belirler. (ii) `dsa_file ≥ 0` yalnız DSA anahtarının varlığını gösterir; her etiket dosyasındaki 50 N-1 noktası G = 0'dır, DSA kapsamı ön kayıtta G ile süzülür (`kilit_Z1d` açık madde 2). (iii) Test ve kalibrasyon göstergeleri ön kayıtlı tek açılıştan (M2-c) önce izlenmez.
- **Doğrulama [S].** `audit_join` 70/70 PASS; gate 72 eğitim grubunu (86.400 satır, 21 sütun) bağımsız kodla yeniden türetti, 0 fark (`DURUM`, 14 Kasım Z1-d A4 IEEE14).

## 4. Bölmeler ve değerlendirme katmanları

### 4.1 Bölmeler [S]

- **Birim gruptur.** Bir grubun bütün noktaları, gürültü kopyaları ve saldırı türevleri aynı bölmeye düşer (`TEKNIK_RAPOR.md` §8). Bölme her bantta aynı oranla yapılır; bant başına eğitim/doğrulama/kalibrasyon/test 24/6/4/6 gruptur.
- **Grup sayıları:** eğitim 72, doğrulama 18, kalibrasyon 12, test 18 (`kilit_kök` `analysis_set.split_groups`).
- **Bölme dosyaları [K].** Ana 60 grup: `runs/full_v1/split_assignment.json` (SHA `d7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f`); ek 60 grup: `on_kayit/split_assignment_ext.json` (SHA `a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5`, tohum 20261103). İkisi de hiçbir etiket yokken önceden kaydedilmiştir.
- **Roller [K].** Eğitim: model parametreleri ve taban çizgisi eşikleri; doğrulama: hiperparametre ve model seçimi; kalibrasyon: yalnız güven skoru kalibrasyonu (modellemenin sonunda; M1'de açılmaz); test: ön kayıttan sonra bir kez.
- **Bölme × aşama sayımları [S, `kilit_Z1d` `counts`; yalnız sayım].**

| Bölme | S-a satır | S-a satır kümesi | S-b satır | S-b satır kümesi |
|---|---|---|---|---|
| eğitim | 8.640 | 8.640 | 77.760 | 69.157 |
| doğrulama | 2.160 | 2.160 | 19.440 | 17.286 |
| kalibrasyon | 1.440 | 1.440 | 12.960 | 11.519 |
| test | 2.160 | 2.160 | 19.440 | 17.300 |

### 4.2 Sızıntı ve yakın-kopya denetimi (Z1-a) [S]

Kart `on_kayit/Z1A_KOSU_KARTI.md`; çıktı `runs/ieee14_leakage_v1/`; kilit `kilit_Z1a`. Denetim ölçüm değerleriyle değil, üretim girdileri ve kimliklerle yapılır.

1. Kimlik ve köken: aynı `op_id`, `record_id`, `seed_key` ya da `parent_record_id` zincirinin iki bölmede görünmesi: ihlal 0.
2. Yakın kopya (çapa düzeyi, (α, lj, pv) vektörü yalnız eğitimden standartlaştırılır; aynı grubun çiftleri dışlanır): eşik, eğitimde gruplar arası en yakın komşu mesafesinin 1. yüzdeliğidir ve IEEE14'te 2,3947'dir. Eşiğin kesin altında kalan çapa sayısı doğrulamada 0, kalibrasyonda 0; karar kuralı [K, 12 Kasım] val için k ≥ 5, cal için k ≥ 4'te başarısızlıktır; ikisi de geçti. Test için mesafe hesaplanmaz [K, A-Z6].
3. Grup bütünlüğü (T8 tekrarı): ihlal 0.
4. S-b türevi ile ebeveyn S-a kaydı aynı bölmede: 129.600 türevin hepsi; 3.000 olay noktası: ihlal 0.
5. Havuz ve istatistik kökeni (büyüklük havuzu, `norm_train.json`, θ, T3 havuzu izinli bölmelerden mi): çelişki yok.

Sonuç [S]: dışa aktarıcı `all_pass` true ve bağımsız denetçi PASS (`kilit_Z1a`: `audit_verdict` PASS, 5 denetim); **Z1-a sonucu: GEÇTİ.** α, lj ve pv slack P'yi neredeyse belirler; yakın-kopya denetimi etiketten bağımsız değildir (açık madde 3).

### 4.3 Değerlendirme katmanları (Z1-b) [S]

Tanım kartı `on_kayit/Z1B_TANIM_KARTI.md`, koşu eki `on_kayit/Z1B_KOSU_EKI.md`; kimlik listeleri `runs/ieee14_strata_v1/strata_ids.npz` (yerel), özet `on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json`, kilit `kilit_Z1b`. Bu katmanlar dağılım içi dilimlerdir; bölme bant, topoloji, aile ve büyüklük bakımından zaten katmanlıdır, bu yüzden "OOD" denmez [K, A-Z7]. Katmanlar yalnız üretim girdileri ve tasarım alanlarıyla tanımlanır.

| # | Katman | Alan | Değerler |
|---|---|---|---|
| K1 | Yük bandı | `group_band` | 0, 1, 2 |
| K2 | Topoloji | `topology_id` | `base`, `n1` |
| K3 | Kayıt ailesi | `attack_family` | clean, C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3 |
| K4 | Saldırı büyüklüğü | `target_magnitude` | düşük / orta / yüksek (C2-F, C2-R, C2-V, C2o, C3, D3) |
| K5 | DoS düzeyi | `dos_rate`, `rtu_lost` uzunluğu | D1 p; D2 k |
| K6 | Olay tipi | `points.json` `event_type` | none, drift, loadstep, n1 |

- **K4 kesim noktaları [S, `kilit_Z1b` `k4`].** Eğitim S-b kayıtlarından (n = 51.840) numpy `quantile` ile üçte birlik dilimler; q1 = `0x1.4a5befe2e66a6p+1`, q2 = `0x1.205a764bb7c51p+3` (onluk karşılığı yaklaşık 2,58 ve 9,01; `DURUM`, 13 Kasım). Eşitlik alt dilime; tanımsız −1.
- **Satır sayıları [S].** S-a 14.400; S-b 115.262 (tablo toplamı 129.662).
- **Kesişimler ve dışarıda bırakma kolu.** Kesişimlerin ve sistem başına en çok bir dışarıda bırakma kolunun seçimi M2-c ön kaydına bırakılmıştır [A, A-Z7; `kilit_Z1b` açık madde 2]. Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır (madde 1).
- **Uygulanabilirlik süzgecinin bulgusu (yalnız eğitim) [S].** C3'te yüksek dilim payı 0,324 → 0,304'e düşer (yüksek dilimde tutulma 0,908); C2-R 8.640 kayıttan 324'ü (%3,75) tutulur, dilimlerde tekdüzedir, hücre başına 99–119 satır kalır (M2-c güç notu); C2-F, C2-V, C2o ve D3 %100 tutulur (`kilit_Z1b` açık madde 8).

### 4.4 Test hijyeni ve erişim kayıtları

- **Kural [K].** Test bölmesinde sayım dışında istatistik hesaplanmaz; kalibrasyon bölmesi M1'de açılmaz; test bir kez, ön kayıttan sonra açılır (`AGENTS.md` kural 1).
- **Bu veri üretiminde test/cal erişimi [S].** Graf ve Z1 paketleri test ve kalibrasyon dosyalarını yalnız `export`, `structural-check` ve `count` rolleriyle açtı. `export` rolü (graf dönüştürücüsü, Z1-c etiket üreticisi) değerleri yalnız dönüştürmek ya da etiket türetmek için okur; denetçiler bu bölmelerde alanları yalnız eşitlik ve yapı denetimi için okur. Test için yalnız sayım ve geçti/kaldı yazıldı, istatistik hesaplanmadı (`on_kayit/GRAF_URETIM_KARTI_G1b.md` §6; `on_kayit/Z1C_TANIM_KARTI.md` §4). Kalibrasyonda tek istisna Z1-a denetim 2'dir: tasarım gereği doğrulama ve kalibrasyon çapalarının üretim girdileriyle (α, lj, pv) eğitime en yakın komşu mesafesi, eşik altı sayısı ve binom p değeri hesaplanmıştır; kartta yalnız sayım verilir (`on_kayit/Z1A_KOSU_KARTI.md` §1; §4.2). Erişimler her koşu klasöründe `access_log.jsonl` ve `audit_access_log.jsonl` dosyalarına yazıldı (`kilit_G` açık madde 9; `kilit_Z1a` madde 6).
- **Bildirilmiş sapma ve olaylar [S].**
  - Graf eki kod sınaması (`runs/graph_codetest_4dde2da9`, geçersiz kılındı) kilit kurcalama vakasında IEEE14 grup 0'ı (kalibrasyon) yalnız SHA ve npz dizini için açtı; dizi değeri okunmadı, istatistik yok. Düzeltilmiş sınama `ca53d953`'te cal/test erişimi yoktur (`kilit_G` madde 8).
  - Z1-d A4 kod aşamasında üç hijyen olayı oldu: `features_primary` dizilerinin belleğe alınması, cal g0 geliştirme koşusu, eğitimde kayıt `topology_id` okuması. AGENTS kural 1 ihlali yoktur (istatistik ya da değer görülmedi); birleştirme kartı §4 ve §7 ihlali vardır (`kilit_Z1d` madde 7).
  - `features_primary.npz` test satırlarını kimliksiz içerir ve yalnız yapısal açıldı (`kilit_G` madde 9; `kilit_Sb` madde 6).
- **Göstergeler [K].** Z1-d tablosunun test ve kalibrasyon göstergeleri ön kayıtlı tek açılıştan önce izlenmez (`kilit_Z1d` madde 3).

## 5. Bilinen sınırlar

### 5.1 Z1 A5 listesindeki dokuz madde

**5.1.1 Kapsam ve iddia sınırları (`README.md`, `DURUM`) [S].**
- Sonuçlar tek kritik makineli IEEE14 içindir; ayrıntı §5.1.5.
- σ değerleri pratik kılavuz düzeyindedir; θ eşiği çalışma varsayımıdır; ikisi de standarttan türetilmemiştir (`TEKNIK_RAPOR.md` §11).
- Saldırı modeli statiktir ve tek anlık görüntü düzeyindedir (`TEKNIK_RAPOR.md` §11).
- Test bölmelerinden sayım dışında hiçbir istatistik hesaplanmamıştır (`README.md`).
- Temiz kayıtların %18,5'i de klasik kötü veri testini (J ve en büyük |r_N| ≤ 3) geçemez (82 kanalda en az birinin 3σ'yı aşma olasılığı yüksektir; `kilit_Sb` açık madde 2; `TEKNIK_RAPOR.md` §4.2). Sinsilik sonuçları bu tabanla birlikte okunmalıdır.
- DoS altında yanlış alarm oranı S-b raporunda yoktur; test dışı gate hesabı: D1 %15,2, D2 %16,9, temiz taban %18,5 (`kilit_Sb` madde 2). Kilit metni bunu "M1 raporuna eklenecek" diye yazar (veri kartı notu olarak değil); burada iddia sınırı olarak özetlenmiştir.
- C1 kayıtlarının %4,5'i yalnız telemetri kanallarına dokunur; WLS bakımından temizle aynıdır ve `c_A = 1` etiketi bu kayıtlarda etiket gürültüsüdür (`kilit_Sb` madde 4; kilit metni "M1 kartına not" der, veri kartı notu olarak değil; burada iddia sınırı olarak özetlenmiştir).

**5.1.2 S8 x̂ notu [S].** Kaynak kayıttaki x̂ kanonik olmayabilir: radyal baralarda açı 2π kayabilir, nadiren V < 0 ve θ π kayar (IEEE39'da ölçülmüştür, bkz. IEEE39 kartı). Graf dosyasındaki x̂ kanoniktir (G-A6); IEEE14 eğitiminde kanonikleştirme hiçbir kaydı değiştirmemiştir (§3.2). Ham x̂ kaynak kayıtta kalır.

**5.1.3 C2-R kabulü [S].** Kaynaklar iki ayrı sayı verir; ikisi de yazılmıştır, hangisinin hangi tanım ve kümeye ait olduğu belirtilmiştir.
- **%3,6 (0,03603):** S-b raporundaki C2-R aile kabul oranı, test dışı kayıtlar (`runs/static_b_0411896d/report.json` `tests.T5.report.c2r_accept_rate`; `DURUM`, 2 Kasım; `TEKNIK_RAPOR.md` §6.4). Aile kabulü: bir ailenin denendiği türev kayıtları içinde, en çok 20 denemeden sonra `feasible = 1` olanların payı (`EK_Sb_SIBER_TUREVLER.md` §3.4).
- **%3,75 (324/8.640):** Z1-b'de uygulanabilirlik süzgecinde tutulma payı, yalnız eğitim bölmesi (`kilit_Z1b` açık madde 8; graf eki `report.json` eğitim `exported_by_family.C2-R` = 324).
- Kümeler farklıdır, ama ilişki kaynaklardan kurulabilir. Uygulanabilir (`feasible = 1`) C2-R kaydı eğitimde 324, doğrulamada 67, kalibrasyonda 50'dir; test dışı havuz toplamı 441 = 324 + 67 + 50 (`runs/ieee14_graph_v1/report.json` `stages.b.splits.<bölme>.exported_by_family.C2-R`; DURUM 253 "C2-R 358/441"). Oranlar: 441/12.240 = %3,60 (test dışı) ve 324/8.640 = %3,75 (eğitim) (toplam ve oran kontrolü). İki sayı aynı olgunun farklı kümelerdeki ölçümüdür; yine de birbirine eşitlenmemiştir (bölme başına sayılar yalnız sayımdır). C2-R, deneme başına kabul oranı 0,00185 ile en düşük kabullü ailedir (`report.json` `per_try_accept_rate`). Sonuç: IEEE14'te uygulanabilir C2-R kaydı azdır ve C2-R için M2-c güç notu gerekir.

**5.1.4 σ ölçeklenmedi [S, K].** σ değerleri sistemden bağımsız pratik kılavuz değerleridir; IEEE14 için de IEEE39 ile aynıdır. Bu veride ölçüm gürültüsü R = diag(σ²) ile gerçek σ'nın eşleştiği varsayımıyla üretilmiştir; uyumsuz R deneyi kapsam dışıdır (`EK_S_STATIK_TEMIZ.md` §3). İki sistemdeki göreli gürültü farkı nedeniyle sistemler arası tespit edilebilirlik karşılaştırması yapılmaz (`TEKNIK_RAPOR.md` §11).

**5.1.5 IEEE14 tek kritik makine [S].** κ taraması yalnız bara 1'e bitişik arızaların hem güvenli hem güvensiz örnek ürettiğini gösterdi; seçilen tek arıza κ1 = Line_1 @ bara 1'dir (`DURUM`, 1 Kasım κ taraması ve test sistemi kararı). Eğitim bölmesinde slack P tek başına etiketi AUC 0,994–0,995 ile ayırır (`TEKNIK_RAPOR.md` §3.5; pilot B2 istatistiği AUC 0,992, `DURUM` 1 Kasım). Bu veri kümesinin kusuru değil, IEEE14'ün fiziğidir; ancak her DSA karşılaştırmasında tek değişkenli fiziksel taban çizgisi zorunludur ve iddialar "tek kritik makineli IEEE14" ile sınırlıdır.

**5.1.6 IEEE39 ANDES varyantı.** Bu sistem için geçerli değildir (IEEE14 ANDES'in yerleşik `ieee14_full` modelidir). Karşılığı IEEE39 kartındadır.

**5.1.7 Büyüklük havuzu val/cal değerlerini de içerir [K, S].** Saldırı büyüklük havuzu (‖Δh/σ‖; G = 1 komşuların kayma ve yük basamağı değerleri) yalnız test dışı bölmelerden kurulur [K, S-K3]; yani eğitimin yanında doğrulama ve kalibrasyon değerlerini de içerir, yalnız testi dışlar (`EK_Sb_SIBER_TUREVLER.md` §3.1; `DURUM` 2 Kasım kararları). Havuz öğesi sayısı 2.040'tır (`runs/static_b_0411896d/report.json` `manifest.magnitude_pool_n`). Sonuç: havuz doğrulama ve kalibrasyon bölmelerinin değerlerinden de kurulduğu için bu bölmelerin saldırı büyüklükleri havuzdan bağımsız değildir (kaynak beyanından çıkan okuma; ayrıca ölçülmemiştir). Z1-a denetim 5 havuz kökeninde çelişki bulmadı (§4.2).

**5.1.8 `features_primary` satır eşleme kuralı [S].** `features_primary.npz` (S-a ve S-b) test satırlarını da içerir ve satır kimliği taşımaz. Eşleme kaydı kuralıyla yapılır: satırlar `records_index.jsonl` sırası ve `feasible = 1 ∧ se_code = ok` süzgeciyle eşlenir, test satırları dışlanır (`kilit_Sb` madde 6). Birleştirme tablosunda IEEE14 `features_primary` eşlemesi kimlikle değil, satır sayısı, `op_id` sonekinden temel/N-1 sınıfı ve op içi/aşamalar arası sabitlikle doğrulanmıştır; hat kimliği doğrulanmaz (`kilit_Z1d` madde 1; kod gate'i B-1). Graf eki ile satır sayısı eşittir (S-a 14.400, S-b 115.262).

**5.1.9 `changed_buses` uyumsuzluğu (Z1-c) [S].** Kayıtlı `changed_buses` kesin `c ≠ 0` ölçütünü kullandığı için sayısal kalıntı içerir; ayrıca `changed_buses_of` REF'i yapısal olarak dışlar. Bu, Ek S-b'deki "durumu gerçekten değişen baralar" tanımıyla uyuşmaz. Bu nedenle yerelleştirme etiketi `changed_buses` yerine m_b > ε ile yeniden türetilmiştir (§3.3).
- **Z0 kalıntı oranı** (|c_b| < 1e-9·max|c| olan en az bir bara; Z1-c denetçisi, bütün eğitim bölmesi): C2-F 0,452; C2-R 0,321; C2-V 0,459; C2o 0,452; C3 0,402; D3 0,461 (`kilit_Z1c` madde 6). Planda verilen ≈ %39–49 aralığı Z0 gate'inin yalnız eğitim örneklemidir; bu kartta bütün eğitim bölmesi sayıları kullanılır.
- **(a) m_b ≤ ε olan `changed_buses` barası:** bütün bölmelerde 32.059 (sayım; `kilit_Z1c` madde 9). **(b) REF ∈ `y_changed`:** 0 kayıt.
- IEEE14'te kalıntı (≤ 1e-16 göreli) ile gerçek değişim (≥ 1e-6) ayrıktır (Z0 gate'i, yalnız eğitim örneklemi; `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` Z1-c).
- Kilitler değişmez [K, A-Z10].

### 5.2 Diğer sınırlar [S]

- **T3 ve kayıt havuzları test dışı.** χ² (T3) ve ‖Δh/σ‖ havuzu yalnız test dışı bölmelerde hesaplanmıştır [K, S-K3].
- **Analiz kümesi kilidi.** Kilitten sonra bulunan hata yeni sürüm klasörüyle ele alınır; veri ya da analiz kümesi değişirse önceki ve sonraki sonuçlar raporlanır (`kilit_kök` `note`).
- **Mutlak yol.** `kilit_Sb` kayıtlı `runs/static_b_0411896d/manifest.json` S-a klasörünü eski çalışma klasörünün mutlak yoluyla (`static_a_dir`) kaydeder; kilitli klasörü başka makinede yeniden denetlemek kodda göreli çözüm ister (`README.md` "Bilinen sınır"; kod gate'iyle yapılacak, henüz yapılmadı).
- **σ kaynak metninde yazım hatası.** Manifest `sigma_source` metninde "sanal bölme 7" yazılmıştır, doğrusu "bara 7"; kilitli olduğu için yalnız not edilmiştir (`kilit_Sb` madde 7).
- **İlk koşu türev notları.** 14 D1 kaydı `feasible = 1`, `observable = 1`, `se_code = nonconv` olup ayrıca raporlanmamıştır (`kilit_Sb` madde 1); `attack_norm ≈ event_norm` tasarım gereğidir (madde 3).
- **M1-a sonuçları ön sonuçtur [S].** M1-a 4 Kasım'da modeli eğitim bölmesinde eğitmiş (eşik eğitim OOF ile seçilmiş) ve yalnız doğrulama bölmesinde değerlendirmiştir (1.800 kayıt, 18 grup); test ve kalibrasyon açılmamıştır; kol ve konfigürasyon doğrulamada seçilmiştir, aralıklar iyimserdir, kesin yargı M2-c'dedir (`DURUM`, 4 Kasım). Bu veri kartı M1-a sonucunu özetlemez.

### 5.3 Bağımsız veri incelemesi bulguları (v1.2, 19 Kasım 2026)

Kaynak: kullanıcı isteğiyle yapılan bağımsız Fable incelemesi (salt okuma; inceleyicinin beyanına göre test ve kalibrasyon kayıt dosyaları açılmadı, erişim günlüğü yok; `docs/DURUM.md` 19 Kasım girdisi). Bu bölüm iddia sınırlarını yazar. Yeni benzetim yoktur; sayılar mevcut kilitli raporlardan ve eğitim bölmesi sayımlarından alınmıştır.

**5.3.1 Sınıf önseli ve maske kısa yolu [S sayım; çıkarım].** Eğitim bölmesinde dışa aktarılan satırlar (`runs/ieee14_graph_v1/report.json` `stages.<a|b>.splits.train.exported_by_family`; toplam 77.797, M1-b eğitim satırıyla eşit). `c_A` sütunu aile tanımından türetilmiştir (§2.4; graf raporunda `c_A` alanı yoktur):

| Aile kümesi (eğitim) | Satır | `c_A = 1` | Pozitif payı |
|---|---|---|---|
| Temiz, C1, C2-F, C2-R, C2-V, C2o, C3 | 51.906 | 43.266 | %83,4 |
| D1, D2, D3 | 25.891 | 8.640 | %33,4 |

- D1 ve D3'te en az bir kanal kaybı kuralla (hiç kayıp yoksa yeniden çekiliş), D2'de yapı gereği (kaybolan her RTU'nun en az V kanalı vardır) sağlanır (`EK_Sb_SIBER_TUREVLER.md` §5; `generator/static_core.py` :488–496, :535–539); diğer ailelerde `mask_avail` tamdır. Bu nedenle maske doluluğu tek başına pozitif önselini yaklaşık 50 puan kaydırır.
- A6 keşfinde yalnız maskeye bakan M-MASK'ın ROC-AUC'si havuzda 0,797, tam maskeli satırlarda 0,500'dür [E, `DURUM` 15 Kasım O-1].
- D3'te saldırılan kanallar kayıptan muaftır; eksik bir kanal o kayıtta kesinlikle saldırılmamıştır. Bu, kanal düzeyi konum etiketi için yapısal bir ipucudur (`EK_Sb_SIBER_TUREVLER.md` §5 D3 satırı ve §9 M1-b notu).
- [Ö] DoS altındaki tespit ve konum sonuçları "yalnız maske" taban çizgisiyle birlikte verilir; tam maskeli altküme ayrıca raporlanır.

**5.3.2 `stealth_pass` sinsiliği ayırmaz [S; çıkarım].** Test dışı geçme oranları C2-F 0,8151; C2-V 0,8152; C2o 0,8150; C3 0,8147; C2-R 0,8118; D3 0,8244'tür (`runs/static_b_0411896d/report.json` `tests.T5.report.stealth_pass`). Temiz kayıtlarınki ≈ 0,815'tir (§5.1.1).
- C2 ve C3 yapı gereği kalıntıyı neredeyse değiştirmez (doğrusal yaklaşımda tam; doğrusal olmayan WLS'de ve C2o'nun x\* tabanında yaklaşık). Testi geçemeyen ≈ %18,5'lik kesim saldırının değil, ebeveyn kaydın gürültüsünün özelliğidir [çıkarım]. Bu yüzden IEEE14'te "sinsi saldırı" katmanı pratikte saldırıdan bağımsız bir %81,5 alt örneklemdir.
- IEEE39 sözleşmesi IEEE14 için `stealth_pass_cal` hesaplanmayacağını yazar: "Aynı alan IEEE14 için sonradan hesaplanmaz (IEEE14 kilitlidir); IEEE14 karşılaştırmasında eski tanım kullanılır" [K, `on_kayit/IEEE39_VERI_SOZLESMESI.md` :279]. Bu karar dondurulmuştur. IEEE14 için ayrı bir türev ek olarak `stealth_pass_cal` eklenmesi yalnız sözleşme değişikliği kaydı, kullanıcı kararı ve gate ile mümkündür; bu kart bunu yalnız öneri olarak kaydeder [Ö].

**5.3.3 Sinsi saldırının yönü [S kod; etki ölçülmedi].**
- `generator/gen_core.py` `attack_stealthy` (:287–300), hedef 1–3 baranın θ ve V bileşenlerini bağımsız N(0,1) çekerek başlar. Vektör sanal ölçüm kısıtına izdüşürülür (bu izdüşüm c'yi başka bileşenlere de yayabilir) ve hedef büyüklüğe ölçeklenir. S-b verisini üreten işlev `static_core.attack_stealthy_masked`'tir (`generator/static_core.py` :121–164); tam erişimde `gen_core` ile bit düzeyinde aynıdır (S-T8); C2-V yalnız θ çeker, C2-R yalnız çekilen hedef baraların θ ve V sütunlarını kullanır.
- Büyüklük eşleme (§5.1.7; `EK_Sb_SIBER_TUREVLER.md` §3.1; `TEKNIK_RAPOR.md` §6.2) yalnız ‖a/σ‖'yı eşler, yönü eşlemez. Saldırının durum değişimi, gerçek olayların (yük basamağı, kayma) taşıdığı P–Q–V bağını taşımaz.
- Bir model bu farkı öğrenerek C2 ve C3'ü ayırabilir [çıkarım]. A6 tespit sonuçlarının (ve henüz koşulmamış M1-b sonuçlarının) ne kadarının bu farktan geldiği ölçülmemiştir; bu konuda keşif ya da ölçüm yoktur.
- [Ö] Yalnız eğitim bölmesinde saldırı yönü ile olay yönü arasındaki ilişkiyi ölçen bir denetim önerilir. Yön yapısını koruyan bir "olay taklidi" ailesi (`SNAPSHOT_CIFTI_FIZIBILITE.md`) üretilmemiştir.

**5.3.4 C2-R seçilim etkisi [çıkarım].** Kabul edilen C2-R kayıtları, 3–4 RTU erişimiyle tutarlı gizlenebilen hedeflerdir (deneme başına kabul 0,00185, §5.1.3). Aile, RTU kısıtlı saldırganın bütün hedef dağılımını değil, bu kısıtla kapanabilen hedefleri temsil eder. C2-R sonuçları bu koşullu dağılım için okunur.

**5.3.5 Kritik kanallar [S kod; S sayım].**
- Ω_ii ≤ 1e-10 olan kanallarda r_N = 0 yazılır ve kayıtta `n_critical` sayılır (`generator/static_core.py` :83–85).
- Böyle bir kanaldaki saldırı kalıntıyla yapısal olarak tespit edilemez. `y_channel` bu kanallar için ayrı bir "tespit edilebilir" bayrağı taşımaz.
- Test dışı kayıtlarda `n_critical ≥ 1` olanlar: D1 44, D2 278, D3 0 (her aile n = 12.240; `runs/static_b_0411896d/report.json` `n_critical_by_family`).

**5.3.6 DSA görevinin niteliği [çıkarım].** Slack P etiketi AUC 0,994–0,995 ile ayırdığından (§5.1.5), IEEE14 DSA görevi pratikte bir eşik kalibrasyonudur. Öğrenilmiş DSA modelleri için yapılacak iddialar buna göre daraltılır [Ö].

**5.3.7 Dağıtım hijyeni [Ö].** Test gruplarının kayıtları özel Release arşivlerinde diğer bölmelerle birlikte durur; hijyen süreçle korunur (§4.4). Dış paylaşımdan önce önerilenler:
- test bölmesinin ayrı bir varlık olarak paketlenmesi;
- SHA listelerine bölme sütunu eklenmesi.

Kamuya açık yayım ayrı kullanıcı onayı ister (§8).

## 6. Etiket güveni (L-val)

- **IEEE14'te L-val koşusu yapılmamıştır [S].** `runs/` altında IEEE14 için bir etiket doğrulama (L-val) klasörü yoktur; L-val yalnız IEEE39'a eklenmiştir (`DURUM`, 8 Kasım kararı D5–D7). Bu karttaki etiket güveni L-val sonucu taşımaz.
- **IEEE14 için mevcut kanıt [S].**
  - T15 (tek geçiş ve bağımsız denetim): ana koşuda 424, ek koşuda 460 sınama; tutarsızlık 0 (`DURUM`, 2 Kasım).
  - Etiketlerin `cct_lo`/`cct_hi`'den yeniden türetilmesi: gate'te 0 fark (`DURUM`, 2 Kasım ortak rapor denetimi).
  - T13a (κ1 aramasının bit düzeyinde yinelenebilirliği) ve T13 statik/TDS aynı (`DURUM`, 2 Kasım).
- **Sınır [Ö].** Arama tek kararlı→kararsız geçişi varsayar; bu varsayım T15 yordamıyla örneklemle sınanmıştır, bütün noktalarda sınanmamıştır. CCT değeri ve marj için ek doğrulama IEEE14'te yapılmamıştır.

## 7. Dağıtım durumu

- **Özel GitHub Release `data-ieee14-v2` [S, 17 Kasım 2026].** IEEE14'ün kilitli git dışı veri dosyaları `ieee14_v2.zip` arşivindedir (847 dosya; 710,2 MB = bayt/1e6; SHA-256 `15cbd95972e9eee12fa05b0339d8a758f4691bf93bb6ab64785d4503bc2b2076`). Arşivde S-a ve S-b kayıt dosyaları (`runs/static_a_0411896d/`, `runs/static_b_0411896d/`; eski arşivin 365 dosyası aynı SHA'larla), graf kayıtları ve Z1 büyük npz dosyaları vardır; A6 taban koşu çıktıları yoktur. Dosya başına SHA'lar `release_sha256_ieee14_v2.json`'dadır (`DATA_MANIFEST.md`, 17 Kasım eki). Depo özeldir (`README.md`); indirme için erişim yetkisi gerekir.
- **Eski release [S].** `data-ieee14-static-v1` (`ieee14_static_v1.zip`, 537,9 MB, SHA-256 `7040166fff256d4171fac438138ef94e70e31c65d9a7c6e7770232e859091b1a`; 3 Kasım 2026) yeni release doğrulandıktan sonra 17 Kasım 2026'da silindi; git etiketi uzak depoda durur. Eski arşivin dosya SHA'ları `data_release_sha256.json`'da tarihsel kayıt olarak kalır.
- **Z1 ve graf dosyaları [S].** `runs/ieee14_graph_v1/`, `runs/ieee14_localization_v1/`, `runs/ieee14_leakage_v1/`, `runs/ieee14_strata_v1/`, `runs/ieee14_join_v1/` klasörlerinin küçük dosyaları (manifest, report, audit, erişim günlükleri, şema, `graph_static.npz`) git'te izlenir; büyük npz dosyaları (`graph_records_*`, `labels_loc_*`, `strata_ids.npz`, `join_table.npz`) git dışındadır; 17 Kasım 2026'dan beri `data-ieee14-v2` arşivindedir. SHA'ları ilgili `_ek_*` kilitlerindedir.
- **Yerel kopya.** IEEE14 kaynaklarının tam kopyası yalnız E:'dedir (yerel diskler arasında; S-a/S-b ve graf/Z1 büyük dosyaları 17 Kasım'dan beri `data-ieee14-v2` arşivindedir) (`kilit_G` açık madde 13). `runs/static_a_0411896d/constants.json` `kilit_Sa`'da yoktur; git'te izlenir ve `kilit_Sb`'deki S-b kopyasıyla bayt eşittir (SHA `ccb363d758f74175b7df9cce1a7e9b3edd955725332a4ed0933d08e14ab5aac9`), graf yapısı S-a kopyasından kurulur (madde 13; `kilit_Z1d` madde 9).
- **Mutlak yol.** `audit_access_log.jsonl` graf dosyalarını mutlak E: yoluyla kaydeder (`kilit_G` madde 11; günlükler ve kilit değişmedi). `verify_lock_graph.py` `abe386ba…` sürümünde 4b denetimi yalnız bu klasör yerinde geçiyordu; `a5e3f12f1575…` sürümünden itibaren bu yollar dosya adı + SHA ile depo köküne eşlenir ve denetim arşivler açılmış başka bir çalışma ağacında da geçer (temiz ağaç [S, 17 Kasım]; `DATA_MANIFEST.md`). POSIX yol sınıflaması yalnız öz sınamada saf işlevle sınandı [S]; POSIX ana makinede koşulmadı [A].
- **Birleşik npz SHA'sı.** Z1-c için 240 npz'nin birleşik SHA'sı `6e0f8db8d5be…`; `manifest.json` `c01cabe913b5…` bütün kümeyi bağlar (`kilit_Z1c` madde 11).
- **Yayın [K].** Kamuya açık yayın yoktur. IEEE14 verisi özel depoda `data-ieee14-v2` GitHub Release'idir (yukarıda); IEEE14 küçük dosyaları özel depoda git'te izlenir. Bunlar kamuya açık yayım sayılmaz. Kamuya açık yayın, DOI ve lisans ayrı kullanıcı onayı ister (`AGENTS.md` kural 6).
- **Bölüm notu.** §3–§4'teki "(yerel, git dışı)" notları git durumunu anlatır; dağıtım için bu bölüm esastır.

## 8. Etik ve lisans

- **Lisans [A, K, U-A5-2].** Lisans seçilmedi [A]; yayın kararıyla birlikte verilir.
- **Üçüncü taraf belgeler.** `kaynaklar/` altındaki belgeler (PJM, ENTSO-E, SEL, mevzuat, rehber metni, `kaynaklar/case39/case39.m`) yalnız proje içi kullanım içindir ve yeniden dağıtılmaz (`README.md`). IEEE14 vakası ANDES'in yerleşik modelidir; ANDES ve vaka dosyasının lisans koşulları bu çalışmada doğrulanmamıştır [A].
- **Etik.** Veri tümüyle benzetimdir; gerçek kişi, tesis ya da işletmeci verisi içermez [S, üretim süreci §2]. Saldırı kayıtları sentetik FDIA/DoS senaryolarıdır ve savunma araştırması amacıyla üretilmiştir [K]. Bu kayıtların gerçek sistemlere karşı kullanılabilirliği için ayrı bir etik inceleme yapılmamıştır [A].
- **Veri yayımı kapsam dışıdır [K, U-A5-4].** Yayın için gerekenler (kontrol listesi, 17 Kasım durumu maddelerde):
  1. Lisans seçimi ve ANDES ile vaka dosyası lisanslarının doğrulanması [A].
  2. Veri paketinin kapsamı özel release için karara bağlandı [K, 17 Kasım 2026]: veri ve kilitler, graf ve Z1 npz dosyaları dahil, A6 taban koşu çıktıları hariç (`data-ieee14-v2`; `DATA_MANIFEST.md`). Kamuya açık yayın paketi için kapsam yeniden onaylanır [A].
  3. Üçüncü taraf belgelerin (`kaynaklar/`) paketten çıkarılması.
  4. Mutlak yol kayıtları — kısmen: `audit_access_log.jsonl` mutlak yolları `verify_lock_graph.py` `a5e3f12f1575…` sürümünden itibaren dosya adı + SHA ile depo köküne eşlenir (temiz ağaç [S, 17 Kasım, K4-3]); günlükler ve kilit metni (madde 11) değişmedi. Diğer mutlak yol kayıtları açık [A]: ör. `runs/static_b_0411896d/manifest.json` `static_a_dir` (§5.2, README "Bilinen sınır") ve S-a/S-b `audit.json`/`report.json` içindeki eski çalışma klasörü yolları.
  5. Depo ve release erişimi: özel depo ve özel release seçildi [K, 17 Kasım 2026]; herkese açık erişim ve DOI açık [A].
  6. Bu kartın İngilizce sürümü (yayın kararına kalır, U-A5-1).
  7. Kullanıcı onayı (`AGENTS.md` kural 6).

## 9. SHA ve kilit listesi

`on_kayit/analiz_kumesi_kilidi_*` dosyalarının SHA-256 değerleri diskten hesaplanmıştır (E: kopyası, 14 Kasım 2026). IEEE14 kilitleri git'te izlenir.

| Kilit dosyası | SHA-256 | Kapsam | Kilit zamanı |
|---|---|---|---|
| `analiz_kumesi_kilidi_ieee14.json` | `e9f2826625a7233d9403f0666a7ec654088cc34947628d66b7227e2f57fc6cf7` | Birincil DSA analiz kümesi: 120 grup (72/18/12/18); `runs/full_v1` ve `runs/full_v1_ext_1342feda` | 2026-11-02 09:32:01 |
| `analiz_kumesi_kilidi_ieee14_ek_Sa.json` | `487ddb24149c45c00d0469e18ddeea821714486126407d58601f216143eb38fd` | S-a (temiz ölçüm ve WLS), `runs/static_a_0411896d` | 2026-11-02 16:40:35 |
| `analiz_kumesi_kilidi_ieee14_ek_Sb.json` | `8e7eff67044cfad3b7708b9c79efc009d7699f5676424487d23c2e47f047ab94` | S-b (9 aile), `runs/static_b_0411896d`; Sa üzerine türev | 2026-11-02 22:34:42 |
| `analiz_kumesi_kilidi_ieee14_ek_G.json` | `0bc7866b54a882c598ceebca425723f011162ef83989de9d74f4c3419eccbca3` | Graf eki, `runs/ieee14_graph_v1` (249 dosya) | 2026-11-11 23:45:58 |
| `analiz_kumesi_kilidi_ieee14_ek_Z1a.json` | `f17a95935a2d54512eb307039464c4fabd42a5081d7047535d5348412452a4ef` | Z1-a sızıntı ve yakın-kopya denetimi, `runs/ieee14_leakage_v1` | 2026-11-12 13:11:41 |
| `analiz_kumesi_kilidi_ieee14_ek_Z1c.json` | `f220d5d98f338f3676d8d36316fc1d10ee66555578a70cdefb42a9251612e7a2` | Z1-c yerelleştirme etiketleri, `runs/ieee14_localization_v1` (246 dosya) | 2026-11-13 00:34:27 |
| `analiz_kumesi_kilidi_ieee14_ek_Z1b.json` | `c3d1fb5bce7071b6b2dca728fc1b72624a0b04e07a0a249f7080dbe4f8442f4a` | Z1-b değerlendirme katmanları, `runs/ieee14_strata_v1` | 2026-11-14 08:29:19 |
| `analiz_kumesi_kilidi_ieee14_ek_Z1d.json` | `3df14f942eaaf7e6a07fc099e8ea2f164c6785f484585dc189d4f047b7a256cb` | Z1-d A4 birleştirme tablosu, `runs/ieee14_join_v1` | 2026-11-14 18:21:43 |

Kilitlerin bağladığı dondurulmuş kart ve ek SHA'ları (kilitlerden alınmıştır):

| Belge | SHA-256 |
|---|---|
| `on_kayit/GRAF_URETIM_KARTI_G1b.md` | `6df1bfe9a61795a0887301518d97a946b10d0c868634844b72dd9cae49a291eb` |
| `on_kayit/Z1A_KOSU_KARTI.md` | `206a94fd71f9e40d95ff31b4038a08e41d866e1f260eaf145607252ecc309e3a` |
| `on_kayit/Z1C_TANIM_KARTI.md` | `a608efbb8cdca17a6b7aa781475622db8775d2a08d0de60f8b9aff1e127b2bc1` |
| `on_kayit/Z1C_KOSU_EKI.md` | `287d6ddae9d14579266ccb4414fa637c9122baea2a16c308ce16dd62890465f0` |
| `on_kayit/Z1B_TANIM_KARTI.md` | `5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848` |
| `on_kayit/Z1B_KOSU_EKI.md` | `04250449144fd2828e9e25a3d71e629f8aba0792afc52fc652f7924e631675df` |
| `on_kayit/Z1D_BIRLESTIRME_KARTI.md` | `4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d` |
| `on_kayit/Z1D_KOSU_EKI.md` | `9d2780579bff28e359f27426de968c336fff40cee1b79138c7948885f23228ff` |
| `on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json` | `e4cbea37835a95c4710a6cb99c17e492c361a9d5983ccc6a66da03e01cadb24a` |
| `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` (Z1 kilitlerinin bağladığı plan) | `bb7017af35a6c761f9d76204830d3146f51cfcf3e1a249235aba78924e2717a2` |

Diğer kilit belirteçleri: Z1-d A4 `files.json` SHA `5a6c539175b6f02e4533da926336477d86e708c15a3b1728fc22967aa5141266`; graf kodu `generator/export_graph.py` `ca53d953002fdbeabf35938494971643a8b5dcf12d0adcf30c5ddefc36bf7bcc`; graf denetçisi `generator/audit_graph.py` `9f2c83fe9c41d9a80cfcda83847a2445edb0e5bbe0716ffb203de9b19ca89b32`. Release arşivi: `data_release/ieee14_v2.zip` `15cbd95972e9eee12fa05b0339d8a758f4691bf93bb6ab64785d4503bc2b2076` (`data-ieee14-v2`); eski statik arşiv `ieee14_static_v1.zip` `7040166fff256d4171fac438138ef94e70e31c65d9a7c6e7770232e859091b1a` (release 17 Kasım'da silindi; tarihsel). Kilit doğrulayıcıları: `verify_locks.py`, `generator/verify_locks39.py --require sb`, `generator/verify_lock_graph.py` (v1.1 itibarıyla `a5e3f12f1575bb4683071e19ccb7a754b854ca23d7f7d78c2c21c69bfa7d7778`; kullanıcı kararıyla [K, 17 Kasım 2026] değiştirildi, `on_kayit/GRAF_URETIM_KARTI_G1b.md`'deki `abe386ba…` tarihsel kayıttır), `generator/verify_lock_z1.py`.

## 10. Açık madde eşleme tablosu

[S] (kilitlerin `open_items` dizileri). Her satır, bu sistemin bir kilidindeki `open_items` maddesidir. Madde sayıları kilitlerle birebirdir: `_ek_G` 15, `_ek_Z1a` 9, `_ek_Z1c` 11, `_ek_Z1b` 9, `_ek_Z1d` 12 (toplam 56). `_ek_G` madde 1–13 `on_kayit/GRAF_URETIM_KARTI_G1b.md` §8a listesidir; 14–15 sonuç gate'inin notlarıdır. Kilitler değişmez.

**Durum sözlüğü:** *Kartta* = veri kartının ilgili bölümünde yazılıdır; *Sınır* = bilinen sınır olarak yazılıdır; *Bilgi* = karar gerektirmeyen kayıt; *Ertelendi* ve *Kapsam dışı* = karar numarasıyla; *Kodda çözüldü* = madde doğrulayıcı kodunda giderildi, kilit metni değişmedi (v1.1).

| Kilit | No | Madde özeti | Hedef bölüm | Durum |
|---|---|---|---|---|
| `_ek_G` | 1 | Graf alan sözlüğü `graph_schema_1.0.json`'da, kanal eşlemesi `channel_map.json`'da; ikisi kilitte SHA'lı | §3.2 | Kartta |
| `_ek_G` | 2 | G-A1 yönlü kenar (Pf/Qf yalnız F ucunda); G-A2 N-1 kesik hatta `edge_active = 0`, z/σ/maske/r_N kaynakla aynı | §3.2 | Kartta |
| `_ek_G` | 3 | DSA tarafında graf neredeyse sabit (yalnız G = 1, taban topoloji); dinamik zaman serisi yok | §3.2 | Kartta |
| `_ek_G` | 4 | Graf `x_hat` kanonik (S8 §2/1 ve θ sarması, G-A6); ham x̂ kaynakta; değişen kayıt sayıları `report.json`'da | §3.2, §5.1.2 | Kartta |
| `_ek_G` | 5 | G-A7: NaN aynen saklanır; doldurma yalnız yükleyicide; ZI ölçeklenmez; `norm_train` yalnız S-a eğitiminden | §3.2 | Kartta |
| `_ek_G` | 6 | PyG `Data` dönüşümü sınanmadı (torch yok); GNN kolu yalnız M2 ön kaydına girerse geçerli (G-A5) | A6 ortam kararı: GCN/torch ertelendi (U-A6-3) | Ertelendi |
| `_ek_G` | 7 | G-T3 (h(x) tutarlılığı < 1e-9) yalnız kod sınamasında (`graph_codetest_ca53d953`, `5d25f45a…`) | §3.2 | Kartta |
| `_ek_G` | 8 | Sapma R2-3: kod sınaması kurcalama vakası grup 0'ı (cal) yalnız SHA ve npz dizini için açtı; değer okunmadı | §4.4 | Kartta |
| `_ek_G` | 9 | Test hijyeni: dönüştürücü test/cal dosyalarını yalnız export rolüyle açtı; `features_primary` yalnız yapısal açıldı | §4.4 | Kartta |
| `_ek_G` | 10 | `verify_lock_graph.py` boş `decisions` alanında yalnız uyarı verir; sonraki düzenlemede hataya çevrilecek | §9 (kod) | Kodda çözüldü (`verify_lock_graph.py` `a5e3f12f1575…`) |
| `_ek_G` | 11 | `audit_access_log.jsonl` mutlak E: yolu kaydeder; `verify_lock_graph` 4b yalnız yerinde geçer | §7 | Kodda çözüldü (4b konumdan bağımsız) |
| `_ek_G` | 12 | Veri yayımı kapsam dışı; G4'te kullanıcıya ayrıca sorulur | Yayın kapsam dışı (U-A5-4); §8 kontrol listesi | Kapsam dışı |
| `_ek_G` | 13 | IEEE14 S-a `constants.json` `_ek_Sa`'da yok; git'te izlenir, S-b kopyasıyla bayt eşit; tam kopya yalnız E:'de | §7 | Kartta |
| `_ek_G` | 14 | Gate notu (bilgi): bağımsız yalnız-eğitim noktasal denetim (g2, g119) ve `norm_train` yeniden hesabı kaynakla bit düzeyinde aynı; `graph_records_sa_g2.npz` kod sınaması çıktısıyla bayt eşit | §3.2 | Bilgi |
| `_ek_G` | 15 | Gate notu (bilgi): dışa aktarılmayan S-b kayıtları 129.600 → 115.262 (`feasible = 0` ya da `se_code ≠ ok`); S-a'da 14.400'ün tamamı dışa aktarıldı | §2.4 | Bilgi |
| `_ek_Z1a` | 1 | `report.json`'daki "binom p ≥ 0,01 … [Ö]" notu 12 Kasım [K] kararıyla geçersiz | §4.2 | Bilgi |
| `_ek_Z1a` | 2 | A-Z5: Z1-a test sayımları Z1-b tanımlarını belirlemez | §4.2, §4.3 | Bilgi |
| `_ek_Z1a` | 3 | α, lj, pv etiket bilgisi taşır (slack P); yakın-kopya denetimi etiketten bağımsız değildir | §4.2 | Sınır |
| `_ek_Z1a` | 4 | Denetim 5 kısmi maddeleri: 5.1d yalnız üst sınır; 5.3 IEEE14'te kısmi (M1-a yalnız train/val açtı) | §4.2 | Sınır |
| `_ek_Z1a` | 5 | Bağımsız doğrulanmayan alanlar (`n_below`, `anchors_skipped_label_ne_authority`, denetim 3 toplamları, denetim 2 params, manifest params/code) | §4.2 | Sınır |
| `_ek_Z1a` | 6 | Test erişim rolleri: dışa aktarıcı structural-check, denetçi count; denetçinin günlüğe girmeyen manifest okumaları | §4.4 | Bilgi |
| `_ek_Z1a` | 7 | S-a `manifest.json` (`6f0bff40…`) koşu manifestinin `source_files`'ında yok; diskteki SHA §2 ve `kilit_Sa` ile aynı | §4.4 | Bilgi |
| `_ek_Z1a` | 8 | Denetim 5.2b `guard_found` denetçice bağımsız türetilmez; "yalnız eğitim" iddiasını 5.2a destekler (72 grup, 8.640 kayıt) | §4.2 | Sınır |
| `_ek_Z1a` | 9 | Denetim 2'de k = 0 sonucu denetçinin 10 ddof/yüzdelik uzlaşımının hepsinde aynı; yalnız bilgi, eşik değişmez | §4.2 | Bilgi |
| `_ek_Z1c` | 1 | Boş `y_target` olan saldırı kayıtları bulgudur; ölçütte ele alınışı ön kayda (M2-c) bırakıldı | §3.3 | Sınır |
| `_ek_Z1c` | 2 | REF `y_changed`'de dahil; kayıtlı `changed_buses` ile (a) sayısal kalıntı, (b) yapısal REF farkı ayrı satırlarda | §3.3, §5.1.9 | Sınır |
| `_ek_Z1c` | 3 | Veri kartı sayıları `audit.json`'dan; `report.json` kart dışı alanları denetçice bağımsız denetlenmez | §3.3 | Bilgi |
| `_ek_Z1c` | 4 | Denetçi manifestteki kod ve kart SHA'larını diskle karşılaştırmaz; kilit yazıcısı yapar | §9 | Bilgi |
| `_ek_Z1c` | 5 | D3 için `mask_true ⊆ mask_avail` bilinçli olarak denetlenmez | §3.3 | Sınır |
| `_ek_Z1c` | 6 | Z0 kalıntı oranı (denetçi, bütün eğitim): C2-F 0,452; C2-R 0,321; C2-V 0,459; C2o 0,452; C3 0,402; D3 0,461 | §5.1.9 | Sınır |
| `_ek_Z1c` | 7 | Adım 1 günlüğünde `verify_lock_z1` çıktısı kesildi; gate yeniden koştu (2 kilit, 0 hata, 2 K7 uyarısı) | §9 | Bilgi |
| `_ek_Z1c` | 8 | C2-R'de m_b ≤ ε kalan hedef bara: eğitim 106, val 26, cal 18, test 30 (toplam 180; test ve cal yalnız sayım) | §3.3, §5.1.9 | Sınır |
| `_ek_Z1c` | 9 | Veri kartı satırları: (a) m_b ≤ ε olan `changed_buses` barası 32.059; (b) REF ∈ `y_changed` kayıt 0 | §5.1.9 | Sınır |
| `_ek_Z1c` | 10 | Denetçinin manifest denetimi 3 kilidi (G, Sa, Sb) kapsar; kök kilit bağını gate ve yazıcı doğrular | §9 | Bilgi |
| `_ek_Z1c` | 11 | 240 npz için birleşik SHA `6e0f8db8d5be…`; `manifest.json` `c01cabe913b5…`; günlükler git dışı, SHA'ları kilitte | §7, §9 | Bilgi |
| `_ek_Z1b` | 1 | Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır | §4.3, §5.2 | Sınır |
| `_ek_Z1b` | 2 | Kesişimlerin ve dışarıda bırakma kolunun seçimi M2-c ön kaydına bırakıldı (A-Z7) | §4.3 | Bilgi |
| `_ek_Z1b` | 3 | Uygulanabilirlik süzgecinin büyüklüğe bağlı etkisi (aile × K4 sayımları) bulgudur | §4.3 | Sınır |
| `_ek_Z1b` | 4 | Denetçi üreticinin `.py` SHA'larını doğrulamaz; bunu kilit yazıcısı ve doğrulayıcı (P-3) yapar | §9 | Bilgi |
| `_ek_Z1b` | 5 | Audit-read bağı `audit_access_log.jsonl`'ın kasıtlı düzenlenmesine karşı koruma sağlamaz; koruma gate ve DURUM SHA kaydı | §9 | Sınır |
| `_ek_Z1b` | 6 | Gate N-1: adım 1'in ilk denemesi kök betiğindeki tırnak hatasıyla durdu; üretici koşmadı; yeniden koşuldu ve kullanıcıya adım 5'te bildirildi | §9 | Bilgi |
| `_ek_Z1b` | 7 | Gate N-2: adım 1 günlüğü ilk üç doğrulayıcının yalnız özet satırını tutar, `--require` argümanını yazmaz | §9 | Bilgi |
| `_ek_Z1b` | 8 | Gate N-3 (eğitim bulgusu): C3 yüksek dilim payı 0,324 → 0,304; C2-R 8.640'tan 324 (%3,75); diğer K4 aileleri %100 | §4.3, §5.1.3 | Sınır |
| `_ek_Z1b` | 9 | Gate N-4: üretici bölme başına iki `points.json` satırı yazar; kart K6 "bölme başına bir satır" dosya × bölme okunur | §4.3 | Bilgi |
| `_ek_Z1d` | 1 | IEEE14 `features_primary` eşlemesi kimlikle değil, satır sayısı, `op_id` soneki ve sabitlikle doğrulandı; hat kimliği doğrulanmaz | §3.4, §5.1.8 | Sınır |
| `_ek_Z1d` | 2 | `dsa_file ≥ 0` yalnız anahtarın varlığını gösterir; her dosyadaki 50 N-1 noktası G = 0; DSA kapsamı ön kayıtta G ile süzülür | §3.4 | Sınır |
| `_ek_Z1d` | 3 | Test ve kalibrasyon göstergeleri ön kayıtlı tek açılıştan (M2-c, M-39) önce izlenmez | §3.4, §4.4 | Sınır |
| `_ek_Z1d` | 4 | Kilit araçları tümüyle tutarlı sahteciliği ya da düşürülmüş tek denetimi yakalamaz; savunma gate ve DURUM SHA kaydı | §9 | Sınır |
| `_ek_Z1d` | 5 | Denetçi uzantı denetimleri (`ext_noise_id_k`, `ext_parent_matches_id`, `ext_fp_topology_proxy`) kartta yok, veri örüntüsünden gelir | §3.4 | Bilgi |
| `_ek_Z1d` | 6 | Denetçi üreticinin `.py` SHA'sını diskten doğrulamaz (J7); P-3 bağını yazıcı ve doğrulayıcı kurar | §9 | Bilgi |
| `_ek_Z1d` | 7 | Kod aşamasında üç hijyen olayı (features_primary belleğe alma, cal g0 geliştirme koşusu, eğitimde `topology_id` okuma); AGENTS kural 1 ihlali yok, kart §4/§7 ihlali var | §4.4 | Bilgi |
| `_ek_Z1d` | 8 | Gate notu 1: konsol günlüğü test ve cal dahil her grubun satır sayısını tutar; yalnız sayım, git dışı | §4.4 | Bilgi |
| `_ek_Z1d` | 9 | Gate notu 2: IEEE14 S-a `constants.json` `_ek_Sa` kilidinde yer almaz | §7 | Bilgi |
| `_ek_Z1d` | 10 | Gate notu 3: gate `fp_row` değerlerini üreticiyle aynı yapısal yolla türetti; madde 1'deki sınırı paylaşır | §5.1.8 | Bilgi |
| `_ek_Z1d` | 11 | Gate notu 4: adım 1 günlüğü yalnız özet satırlarını tutar; `z1d_run.sh` (`7318c779…`) DURUM'a yazılı (betik depoda yoktur; SHA yalnız `DURUM` 14 Kasım Z1-d A4 IEEE14 ve IEEE39 girdilerinde kayıtlıdır, diskte doğrulanamaz) | §9 | Bilgi |
| `_ek_Z1d` | 12 | Gate notu 5: E: sürücüsü exFAT, zaman damgası çözünürlüğü 2 sn; dosya zamanları sıralama kanıtı sayılmaz | §9 | Bilgi |

## 11. Kanıt sınırı

- Bu kart mevcut kilitli kanıtı özetler; yeni bulgu üretmez. Hedefler bulguya dönüştürülmemiştir.
- Sayıların kaynakları `runs/z1d_a5_taslak/kaynak_dokumu.md` içindedir (A5 commit'iyle izlenir).
- v1.0, A5-3 bağımsız olgu denetiminden ve A5-4 belge gate'inden geçmiştir.
- v1.1 (17 Kasım 2026) yalnız dağıtım ve doğrulayıcı satırlarını günceller; ayrı belge gate'inden geçmiştir (`docs/DURUM.md`).
