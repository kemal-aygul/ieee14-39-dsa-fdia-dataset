# Veri kartı: IEEE39 DSA–FDIA–DoS veri kümesi

**Sürüm:** v1.2, 19 Kasım 2026. Dayanak commit: `b99b7d5`. Bu sürümü içeren commit'in kimliği `docs/DURUM.md`'nin 19 Kasım kart v1.2 girdisine yazılır.
**Sürüm geçmişi:** v1.0, 14 Kasım 2026, dayanak `9ef41bb` (Z1-d A5). v1.1, 17 Kasım 2026: yalnız dağıtım ve doğrulayıcı satırları (başlık, §5.2 mutlak yol satırı, §7, §8 yayın listesi, §9 arşiv ve doğrulayıcı satırları, §10 `_ek_G` madde 10–11, §11); bilimsel içerik ve sayılar değişmedi. v1.2, 19 Kasım 2026: bağımsız veri incelemesinin (Fable, 19 Kasım; `docs/DURUM.md`) hızlı kazanım maddeleri: §1 "Hedefin sonucu" satırı, §3.1 kullanım uyarıları ve yeni §5.3; belge gate'i (Opus) tur 1 BLOCK, düzeltmelerle yeniden gate; kilitler, veri ve önceki sayılar değişmedi.
**Durum:** A5-3 bağımsız olgu denetiminden (`runs/z1d_a5_olgu/`) ve A5-4 belge gate'inden (koşullu PASS; R-1…R-9 uygulandı, `docs/DURUM.md` Z1-d A5 girdisi) geçmiştir. v1.1 değişiklikleri ayrı belge gate'inden geçmiştir (`docs/DURUM.md`, 17 Kasım). `on_kayit/` altına dondurulmaz (karar U-A5-1); sürümlü bir belge olarak kökte tutulur.
**Önemli:** IEEE39'un ana verisi (dinamik koşular, S-a39, S-b39, graf, Z1 dosyaları) git dışıdır; 17 Kasım 2026'dan beri özel GitHub Release `data-ieee39-v1` arşivlerindedir (bkz. §7). Pilot klasörü `runs/ieee39_pilot_v1/` (6 eğitim grubu) istisnadır: 23 dosyası özel depoda git'te izlenir. Erişim özel depo yetkisi ister.
**Kapsam sınırı:** Bu kart var olan kilitli rapor, kart ve kilitleri özetler. Yeni ölçüm ya da istatistik üretmez. Test ve kalibrasyon bölmeleri için yalnız sayım verilir. Kitap bölümü ve proje iş paketleri ayrı kapsamdır; bu kart onların tamamlandığını göstermez.

**Kanıt etiketleri** (`AGENTS.md` kural 4): [R] rehber; [K] karar; [Ö] öneri; [S] ölçülmüş (dosya yolu verilir); [E] keşif (kanıt değil); [A] açık karar.

**Kaynak kısaltmaları:** `kilit_kök` = `on_kayit/analiz_kumesi_kilidi_ieee39.json`; `kilit_Sa` = `..._ek_Sa39_88d748d4.json`; `kilit_Sb` = `..._ek_Sb39_88d748d4.json`; `kilit_G` = `..._ek_G_88d748d4.json`; `kilit_Z1a`, `kilit_Z1b`, `kilit_Z1c`, `kilit_Z1d` = `..._ek_Z1a_88d748d4.json` vb. (SHA'lar §9). `DURUM` = `docs/DURUM.md`. "Sürüm8 `88d748d4`" statik adım kod sürümüdür; dinamik koşu sürümü `297bb456`'dır.

**Terimler.** «Test dışı» = eğitim + doğrulama + kalibrasyon havuzu (S-a'da 8.640 + 2.160 + 1.440 = 12.240 kayıt; `kilit_Z1d` `counts`, toplam kontrolü). Kartta «test dışı» denen oranlar kalibrasyon bölmesini de içerir; bunlar üretim sırasında [K, S-K3 ve A-1] kararıyla test dışı havuzda hesaplanmıştır ve bu kartın yeni hesabı değildir. «Yayım» = kamuya açık yayın; hiçbir veri kamuya açık yayımlanmamıştır. Özel (private) GitHub deposunda git ile izlenen dosyalar ve özel depodaki GitHub Release kamuya açık yayın sayılmaz; bunlar §7'de ayrı ayrı yazılmıştır.

## 1. Amaç ve kapsam

- **Amaç (hedef) [R, Ö].** IEEE14 kümesinin tek kritik makine sınırını aşmak hedeflenmiştir (`TEKNIK_RAPOR.md` §3.5, §7 hedef metni). TÜBİTAK 1001 İP-2 ön analizi (proje no. 126E431) için ANDES 2.0.0 ile üretilmiş ikinci veri kümesidir; DSA, FDIA tespiti ve DoS altında durum kestirimi için kullanılacaktır. IEEE14 kümesinden ayrıdır; ikisi birleştirilmez.
- **Hedefin sonucu [S].** Hedef tam karşılanmamıştır: dondurulmuş κ kümesi 3 κ'dır (Line_4@2, Line_11@6, Line_17@10); kritik makineler yalnız ikidir (30 ve 32); pilot taban ölçütü (≥ 3 κ ve ≥ 3 farklı kritik makine) geçmemiştir ve kayıt `failed_criteria = ["floor"]` yazar (`on_kayit/ieee39_freeze.json`; `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md`). `TEKNIK_RAPOR.md` §3.5, §7 ve §11'deki "dört arıza κ" ifadesi 19 Kasım 2026'da düzeltilmiştir (4 κ aday kümeydi; Line_30@25 pilotta elendi).
- **Sistem [S].** ANDES `ieee39_full` varyantı: 39 bara, 46 dal (12'si transformatör), 10 jeneratör (GENROU, TGOV1N, IEEEX1, IEEEST), 19 yük (yaklaşık 5.856 MW), bara 39 slack (`TEKNIK_RAPOR.md` §2). Vaka SHA-256: `9c2048dc94201ee48ffe816de65d53831fa1f4b0e7fdf32f24c50f1017edcfe5` (`runs/ieee39_full_v1/manifest.json` `case_sha`).
- **Üç katman [S].** (i) dinamik adım: 120 grup, 3.600 işletme noktası, CCT etiketleri; (ii) S-a39: 14.400 temiz kayıt ve WLS; (iii) S-b39: 9 aile, 129.600 türev. Üzerine graf eki (G), Z1-a, Z1-c, Z1-b ve Z1-d A4 türev ekleri gelir (yeni benzetim yok).
- **Kapsam dışı [K].** Öğrenilmiş DSA ve M-39 ön kaydı (IEEE39 için M-39 sözleşmesi yoktur, `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` §0); taban skor çerçevesi (A6); veri yayımı, DOI, lisans (U-A5-4); zamana yayılan saldırılar; gerçek SCADA genellemesi; sistemler arası tespit edilebilirlik karşılaştırması.

## 2. Üretim süreci

### 2.1 Ortam ve kod [S]

- ANDES 2.0.0, Python 3.12.10, numpy 2.3.5 (`runs/ieee39_static_b_88d748d4/report.json` `manifest`; `runs/ieee39_full_v1/manifest.json`). TDS adımı 1/120 s (`TEKNIK_RAPOR.md` §2).
- Dinamik koşu sürümü `297bb4564bba1c2d4f1821fd9052e38706d9fd6c5440c640482fbbe95a6a73bc` (ana ve ek koşu); statik sürüm8 `88d748d412bfeb2081a8bcdc8abdf8a5745a8e42eb4171219e64eb3a0cc6d67f` (`kilit_Sa`, `kilit_Sb` `generator_version`). Çekirdek `generator/gen_core39.py` kilitlerden sonra değiştirilmez (`AGENTS.md` kural 3).
- **Bellek kuralı [K].** BLAS iş parçacığı 1'e sabitlenmiştir (S5, S5a); r_N'nin bit düzeyinde tekrarlanabilirliği BLAS = 1 ister (`kilit_Sa` madde 8). Süreç sayısı boş belleğe göre seçilir; en kötü durum ≈ 6 GB (`README.md`).
- **Sözleşme değişiklikleri [K].** S5, S5a (BLAS ve r_N ≤ 3e-9 farkı istisnası), S6 (dağıtık plan; durduruldu), S7 (T16 kuralı, `C_MAX_T16` %1), S8 (x̂ kanonikleştirme ve T16 sınıflaması; 11 Kasım) `on_kayit/` altındadır. S8 sonrası statik koşular sürüm8 `88d748d4` ile yeniden koşulmuştur; eski Sa39 kilit eki (`1e2ab319`) geçersiz kılınmıştır ve kanıt olarak kalır (`DURUM`, 11 Kasım).

### 2.2 Dinamik adım (ANDES, TDS) [S]

- **Gruplar.** 120 grup = 72/18/12/18 (eğitim/doğrulama/kalibrasyon/test), 3.600 nokta; ana koşu `runs/ieee39_full_v1/` (60 grup, 51.582 TDS, çökme 0; 8 Kasım) ve ek koşu `runs/ieee39_full_v1_ext_297bb456/` (grup 60–119, 51.734 TDS, çökme 0; 9 Kasım) (`DURUM`, 8–9 Kasım). Ana koşu C: klonunda koştu; E:'deki kopya SHA denetimlidir. Çapa başına 6 nokta (çapa, kayma, 3 yük basamağı, N-1); yük basamağı 10–100 MW (`TEKNIK_RAPOR.md` §3.2).
- **Arıza.** Üç fazlı kısa devre t = 1,0 s, xf = 0,001 pu (`runs/ieee39_full_v1/manifest.json` `xf`; IEEE14'teki 0,01 pu IEEE39'da farklı şiddet verdiği için değiştirilmiştir, `DURUM` 1 Kasım fizibilite). Zaman penceresi 5 s, adım 1/120 s (`DURUM`, 10 Kasım L-val sınır cümlesi).
- **κ kümesi ve S\* [K, S].** Pilot (7.045 TDS, çökme 0) 4 aday κ'dan 3'ünü bıraktı: Line_4@2, Line_11@6, Line_17@10; Line_30@25 güvensiz payı %4 olduğu için [%10; %90] dışında kaldı. Birincil DSA etiketi S\* = {Line_17@10, Line_4@2} çiftinin birleşimidir (çiftlerden biri güvensizse nokta güvensiz). Kritik makineler `p_crit_frozen`: Line_4@2 → 30, Line_11@6 → 32, Line_17@10 → 32; baskınlık payı 0,72 / 0,627 / 0,933 (eşik 0,60) (`on_kayit/ieee39_freeze.json`; `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md` §1).
- **Pilot taban ölçütü geçmedi [S, K].** "En az 3 κ ve 3 farklı kritik makine" ölçütü karşılanmadı (3 κ, 2 makine: 30 ve 32). Kullanıcı 6 Kasım 2026'da "uygundur bu şekilde devam edelim" dedi; aday aynen donduruldu, sapma kaydı P1 yazıldı (`ieee39_freeze.json` `failed_criteria = ["floor"]`, `freeze_path`, `user_decision`).
- **Etiket [K].** θ = 250 ms, θ_s = 200 ms (`manifest.json` `theta`, `theta_s`); y* = 1 güvenli, y* = 0 güvensiz; S\* birleşik etiketi birincil, κ başına etiketler ikincildir (`TEKNIK_RAPOR.md` §3.4, §7).
- **Analiz kümesi.** Birleşik 120 grup 10 Kasım 2026 09:57:49'da kilitlenmiştir (`kilit_kök`); B2 gate PASS ve L-val sonuç gate PASS (§6).
- **Geçerlilik [S].** Arızasız benzetim geçme 1,0; sınırlayıcı değişikliği 0; κ başına çözücü belirsizliği 0 (yalnız eğitim). T15: ana koşuda 4.224, ek koşuda 4.176 sınama; tutarsızlık 0; çözümsüz sınama 107 ve 97 (yalnız bilgi; çoğu Line_11@6) (`DURUM`, 8–9 Kasım A2/A9).

### 2.3 S-a39: temiz ölçüm ve WLS [S]

- 3.600 × 4 = 14.400 kayıt (`runs/ieee39_static_a_88d748d4/report.json`; 11 Kasım 11:39:54–11:57:44; `wall_s_total` 1.015,9 s; tohum 20261105; `success = true`). Durdurma yok.
- **Ölçüm modeli [K].** 229 kanal; WLS 209 kanal ve 77 durum bileşeni (38 açı ve 39 genlik; ref açısı çıkarılmış); sanal ölçüm 12 baradadır (1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22; P = Q = 0, σ = 1e-4); 205 gerçek sensör ve 24 sanal kanal (`runs/ieee39_graph_v1_88d748d4/channel_map.json` `n_channels = 229`, `n_wls = 209`; `runs/ieee39_static_b_88d748d4/report.json` `manifest.sigma_source`; `TEKNIK_RAPOR.md` §4.1). σ değerleri IEEE14 ile aynıdır (V 0,01; P 0,02; Q 0,03; Pf 0,02; Qf 0,03; Pg 0,02; Qg 0,03).
- Testler: T2 1,662e-8 (3.600 nokta); T3 p = 0,967 (n = 12.240, test dışı); T7, T8 (72/18/12/18), T13b-a (10 çapa, 0 fark), S-T0 50/50; `audit_static39` 13/13 PASS; T16 (S8): 400/400 aynı çözüm, alternatif ve alias sayıları 0 (`DURUM`, 11 Kasım B3).

### 2.4 S-b39: FDIA ve DoS türevleri [S]

Aile tanımları IEEE14 ile aynıdır (C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3; `on_kayit/EK_Sb_SIBER_TUREVLER.md` §2; `c_A` ve `dos` değerleri IEEE14 kartı §2.4 tablosundaki gibidir). IEEE39'a özgü ayarlar [K]: C2-R erişimi 39 RTU'nun |R| ∈ {8, …, 11}'i (A39-1); D2 k ∈ {2, 4}, gözlemlenemezlik eşiği %15 (A39-2); C3 göreli kuralları IEEE39 bara sınıflarına uyarlanmıştır (`c3_rules39.json`).

- **Koşu.** `runs/ieee39_static_b_88d748d4/`, 11 Kasım 13:24:40–18:47:35; döngü 19.176,9 s (bütçe 64.800 s'nin %29,6'sı); 129.600 türev (9 aile × 14.400; eğitim, doğrulama, kalibrasyon, test: 77.760 / 19.440 / 12.960 / 19.440); dışa aktarılan 116.800; `success = true`; denetim 8/8 PASS (`kilit_Sb`; `report.json` `by_split`, `n_export`).
- **Testler.** T4, T6, T7, T8, T13b-b (10 çapa, 0 fark), S-T0 geçti; T16 (S8) 400/400 aynı çözüm.
- **Dışa aktarılmayan kayıtlar.** 129.600 → 116.800; `feasible = 0` kayıtlar (12.236) `c_A = −1` ile saklanmış, dışa aktarımda yoktur (`kilit_Sb` madde 5; `kilit_G` madde 16). Eğitimde dışa aktarılmayan: C2-R 6.662 ve C3 699 (uygulanamaz); D1 68 (yakınsamadı) ve 99 (gözlemlenemez); D2 1 ve 165; D3 1 ve 1 (`runs/ieee39_graph_v1_88d748d4/report.json` `stages.b.splits.train.excluded`).
- **Tekrarlanabilirlik.** 144 eğitim türevi tohumdan bit düzeyinde yeniden üretildi (BLAS = 1); T5 test dışı sayımlar ham kayıtlardan yeniden sayıldı ve eşit çıktı (`kilit_Sb` `gate`).

### 2.5 Türev ekler [S]

| Ek | Klasör (E:) | Kilit |
|---|---|---|
| Graf eki (G) | `runs/ieee39_graph_v1_88d748d4/` | `kilit_G` |
| Z1-a | `runs/ieee39_leakage_v1/` | `kilit_Z1a` |
| Z1-c | `runs/ieee39_localization_v1/` | `kilit_Z1c` |
| Z1-b | `runs/ieee39_strata_v1/` | `kilit_Z1b` |
| Z1-d A4 | `runs/ieee39_join_v1/` | `kilit_Z1d` |

## 3. Alan sözlüğü

Bölüm etiketi: bu bölümdeki alan adları, sütun listeleri ve sayılar [S] (dosya yolu her satırda ya da başlıkta verilmiştir); [K] ve [Ö] ile işaretlenenler karar ve önerilerdir.

### 3.1 Düz özellikler (`feature_schema*.json`)

- **Şema dosyaları.** Dinamik adım `feature_schema_ieee39.json` (v39.1.2); statik adım `feature_schema_ieee39_1.3.0.json` (v1.3.0-39; SHA-256 `a0c2fe83c0293960b15a719a28ed51943cb94431e2095dd929ca4ff6c425c7fb`, `kilit_Sa` ve `kilit_Sb` `feature_schema_sha`). Boyutlar: z 229, x̂ 77, r 209, r_N 209, `mask_avail` 229; `kappa_order` = Line_4@2, Line_11@6, Line_17@10.
- **İzin listesi.** `allow_primary` (11 alan): `topology_id`, `z`, `sigma`, `mask_avail`, `channel_meta`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`. `allow_secondary` (12 alan) buna `kappa_id` ekler (κ başına ikincil etiketler için). Birincil kullanımda `kappa_id` girdi değildir.
- **κ sayısı notu [S].** Dinamik şema `feature_schema_ieee39.json` `kappa_order` 4 κ listeler (Line_30@25 dahil); statik şema 1.3.0-39 3 κ listeler. Statik yasak listedeki "κ ekli etiket 52" adı 4 κ × 13 addır; Line_30@25 adları da yasak listede kalmıştır. 52'yi 3 κ ile ilişkilendirmeyin (`feature_schema_ieee39.json`, `feature_schema_ieee39_1.3.0.json`).
- **Yasak liste (171 ad):** meta 53, kâhin 17, etiket 34, κ ekli etiket 52, birincil etiket 15 (`feature_schema_ieee39_1.3.0.json` `forbid`). Sızıntı T7 ile pozitif ve negatif sınanır.
- **Kimlik biçimi.** `record_id = <a|b>:<op_id>:<noise_id>[:<aile>]` (`graph_schema_1.0.json` `record_id_parse`); kimlik sütunudur, girdi değildir.
- `features_primary.npz` test satırlarını içerir (S-b: 17.528, sayım) ve satır kimliği yoktur (§5.1.8). Birimler IEEE14 ile aynıdır (pu, 100 MVA; açı rad).
- **Kullanım uyarıları (v1.2) [Ö; dayanaklar: A-Z3/A-Z10 (§5.1.9), `on_kayit/IEEE39_VERI_SOZLESMESI.md` :279 ve :347, `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` :100].** `changed_buses` sayısal kalıntı içerir ve REF'i dışlar; bara etiketi için Z1-c `y_target`/`y_changed` kullanılır (§5.1.9). Sinsilik katmanı için eski `stealth_pass` değil `stealth_pass_cal` kullanılır (§5.1.1); IEEE14 ile karşılaştırmada ise eski tanım kullanılır (sözleşme :279). `features_primary.npz` yalnız `record_id` ve bölmeyle süzülerek kullanılır (§5.1.8). θ_s = 200 ms ikincil etiketi yalnız Line_17@10'da bilgilidir (§5.3.2).

### 3.2 Graf alanları (`graph_schema_1.0.json`, `channel_map.json`)

Graf eki satır kümesini (S-a 14.400; S-b 116.800) düğüm ve kenar özellikleri olarak yazar. Alan sözlüğü `runs/ieee39_graph_v1_88d748d4/graph_schema_1.0.json`, kanal eşlemesi `runs/ieee39_graph_v1_88d748d4/channel_map.json` dosyalarındadır; `kilit_G` ile SHA'ya bağlıdır (açık madde 1). Üretim kartı `on_kayit/GRAF_URETIM_KARTI_G1b.md`. Şema IEEE14 ile aynı yapıdadır.

- **Düğüm sütunları (20):** `z_V`, `mask_V`, `sigma_V`, `z_P`, `mask_P`, `sigma_P`, `z_Q`, `mask_Q`, `sigma_Q`, `xhat_theta`, `xhat_V`, `rN_V`, `rN_P`, `rN_Q`, `z_Pg`, `mask_Pg`, `sigma_Pg`, `z_Qg`, `mask_Qg`, `sigma_Qg`.
- **Kenar sütunları (8):** `z_Pf`, `mask_Pf`, `sigma_Pf`, `rN_Pf`, `z_Qf`, `mask_Qf`, `sigma_Qf`, `rN_Qf`.
- **Statik özellikler:** düğüm `is_load`, `is_gen`, `is_slack`, `is_zi`, `shunt_G`, `shunt_B`; kenar `GHK`, `BHK`, `BH`, `TAP`, `PHI`. REF indeksi 38'dir (`channel_map.json` `x_hat_layout`).
- **Yasak liste (170 ad)**; taşınmayan kaynak alanlar `channel_meta`, `kappa_id`, `r`, `se_code`, `topology_id`.
- **Kararlar [K, 11 Kasım 2026].** G-A1 yönlü kenar; G-A2 N-1'de `edge_active = 0` (madde 2); DSA tarafında graf neredeyse sabit, zaman serisi yok (madde 3); G-A6 kanonik x̂ (madde 4); G-A7 NaN aynen saklanır, `norm_train.json` yalnız S-a eğitiminden (madde 5); G-A5 GNN yalnız M-39 ön kaydına kol olarak girerse ön kayıtlı, aksi hâlde [E] (`graph_schema_1.0.json` `policy`).
- **Kanonikleştirme (eğitim) [S].** S-a'da 0/8.640 kayıt değişti; S-b'de 72/70.064 (yalnız 2π 69, yalnız işaret 1, ikisi 2); gate'in bağımsız sayımıyla aynı (`kilit_G` madde 15; `report.json` `stages.*.splits.train.canon`).
- **Fizik tutarlılığı.** G-T3 yalnız kod sınamasında yapılmıştır (`runs/graph_codetest_ca53d953/report.json`, SHA `5d25f45a151a9d8681fd597b716dedd68a7d937e691061979d8c55d2d595f1b2`; yalnız eğitim ve sentetik veri); üretimde bit eşitliğiyle taşınır (madde 7).
- **Sonuç gate'i [S].** `audit_graph` 16/16 PASS; `features_primary` satır sayısı eşit (S-a 14.400, S-b 116.800; `record_id` sırası eşit); G-T6 241/241 npz SHA eşit; bağımsız yalnız-eğitim noktasal denetim (S-a g0, g119; S-b g0, g40, g54, g119; işaret ve işaret+2π alias kayıtları dahil) bit düzeyinde aynı (madde 14).
- **PyG** dönüşümü torch yok diye sınanmamıştır (madde 6; A6'da ertelendi).

### 3.3 Yerelleştirme etiketleri (Z1-c)

Tanım kartı `on_kayit/Z1C_TANIM_KARTI.md`, koşu eki `on_kayit/Z1C_KOSU_EKI.md`; dosyalar `runs/ieee39_localization_v1/labels_loc_<sa|sb>_g<N>.npz` ve `schema.json`. Satır kümesi graf eki ile aynı (S-a 14.400; S-b 116.800).

| Alan | Tür | Anlam |
|---|---|---|
| `record_id` | metin | Graf kayıt dosyasındaki dizi ile bit düzeyinde aynı |
| `y_target` | bool, kayıt × 39 | Birincil: b ∈ `target_buses` ve m_b > ε |
| `y_changed` | bool, kayıt × 39 | İkincil: m_b > ε; REF (bara 39, indeks 38) dahil |
| `y_channel` | bool, kayıt × 229 | `mask_true` aynen |
| `bus_label_defined` | bool | C1 için `false`; diğerleri `true` |

- **Tanım [K, A-Z3, A-Z8].** m_b = max(|c_θ,b|, |c_V,b|) / max|c|; ε = 1e-6 göreli. IEEE39'da sayısal kalıntı ile gerçek değişim arasında kesin boşluk yoktur; ε'a yakın etiketler ε seçimine duyarlıdır, ε sabit kalmıştır (`kilit_Z1c` madde 9).
- **REF kararı [K, 12 Kasım 2026].** "A-Z3 aynen: REF dahil": IEEE39'da tam erişimli saldırıların yaklaşık üçte ikisinde REF ikincil etikette işaretlenir; birincil etiket REF içermez.
- **Bulgular [S, `kilit_Z1c`].**
  - Boş `y_target`: 699 kayıt, hepsi C2-V (eğitim 424, doğrulama 87, kalibrasyon 72, test 116; yalnız sayım). Eğitim C2-V örnekleminde yaklaşık %5'tir (`DURUM`, 12 Kasım kart gate'i). Ölçütte ele alınışı M-39 ön kaydına bırakılmıştır (madde 1, 6).
  - REF ∈ `y_changed`: 40.005 kayıt (eğitim: C2-F 6.079, C2o 6.082, C3 5.623, D3 6.106; C2-R ve C2-V 0) (madde 7).
  - m_b ≤ ε kalan hedef bara (bütün bölmeler, sayım): C2-R 3.777, C2-V 9.963; diğer ailelerde 0 (madde 8).
- **Doğrulama [S].** `audit_localization` 27/27 PASS; gate 72 eğitim grubunu (8.640 S-a ve 70.064 S-b satırı) bağımsız kodla yeniden türetti: 0 fark (`DURUM`, 13 Kasım Z1-c IEEE39).

### 3.4 Birleştirme tablosu (Z1-d A4)

Tanım kartı `on_kayit/Z1D_BIRLESTIRME_KARTI.md`, koşu eki `on_kayit/Z1D_KOSU_EKI.md`; `runs/ieee39_join_v1/join_table.npz` ve `schema.json` (git dışı). Sütun sözlüğü IEEE14 ile aynıdır (`record_id`, `stage`, `op_id`, `group_id`, `split`, `pidx`, `noise_id`, `parent_record_id`, `rec_file`/`rec_row`, `alog_file`/`alog_line`, `dsa_file`, `in_row_set`, `graph_*`, `loc_*`, `strata_row`, `fp_*`). Tabloda etiket ya da ölçüm değeri yoktur.

- **Satır sayısı [S, `kilit_Z1d`].** 144.000 (S-a 14.400, S-b 129.600); satır kümesinde S-a 14.400 ve S-b 116.800; `dsa_file ≥ 0` S-a 12.400 ve S-b 111.600; DSA anahtarı olan farklı `op_id` 3.100.
- **Kullanım notları [K].** Tablonun hiçbir sütunu model girdisi değildir; `dsa_file ≥ 0` yalnız anahtar varlığını gösterir (her etiket dosyasındaki 50 N-1 noktası G = 0); test ve kalibrasyon göstergeleri ön kayıtlı tek açılıştan (M-39) önce izlenmez (madde 2, 3). IEEE39'da `features_primary` eşlemesi `record_id` iledir (madde 11).
- **Doğrulama [S].** `audit_join` 69/69 PASS; gate 72 eğitim grubunu (86.400 satır, 21 sütun) bağımsız yeniden türetti, 0 fark (`DURUM`, 14 Kasım Z1-d A4 IEEE39).

## 4. Bölmeler ve değerlendirme katmanları

### 4.1 Bölmeler [S]

- Birim gruptur; bir grubun bütün noktaları, gürültü kopyaları ve saldırı türevleri aynı bölmeye düşer. Bant başına eğitim/doğrulama/kalibrasyon/test 24/6/4/6 grup; toplam 72/18/12/18 (`kilit_kök` `analysis_set.split_groups`).
- **Bölme dosyaları [K].** Ana 60 grup: `on_kayit/split_assignment_ieee39.json` (SHA `6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17`, tohum 20261104); ek 60 grup: `on_kayit/split_assignment_ieee39_ext.json` (SHA öneki `0b7340f8…`, tohum 20261107). İkisi de hiçbir IEEE39 üretim etiketi yokken önceden kaydedilmiştir. Ek 60 grubun bağlayıcılık kartı `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md` (SHA `35e9f919b68ca309877aa222b09b5273579288290aa827bf67eb86832a2ec8b1`).
- **Roller [K]:** eğitim model parametreleri ve eşikler; doğrulama seçim; kalibrasyon yalnız güven skoru kalibrasyonu; test ön kayıttan sonra bir kez. IEEE39 kalibrasyonu S-a39/S-b39 aşamalarında test dışı sayılır [K, A-1].
- **Bölme × aşama sayımları [S, `kilit_Z1d` `counts`; yalnız sayım].**

| Bölme | S-a satır | S-a satır kümesi | S-b satır | S-b satır kümesi |
|---|---|---|---|---|
| eğitim | 8.640 | 8.640 | 77.760 | 70.064 |
| doğrulama | 2.160 | 2.160 | 19.440 | 17.525 |
| kalibrasyon | 1.440 | 1.440 | 12.960 | 11.683 |
| test | 2.160 | 2.160 | 19.440 | 17.528 |

### 4.2 Sızıntı ve yakın-kopya denetimi (Z1-a) [S]

Kart `on_kayit/Z1A_KOSU_KARTI.md`; çıktı `runs/ieee39_leakage_v1/`; kilit `kilit_Z1a`. Beş denetim IEEE14 ile aynıdır (kimlik ve köken; yakın kopya; grup bütünlüğü; ebeveyn–türev bölmesi; havuz ve istatistik kökeni).

- Denetim 1, 3 ve 4: ihlal 0. Denetim 5: çelişki yok; 5.3 IEEE39'da `not_applicable`. 5.4: n = 12.240 doğrulandı.
- Denetim 2: eşik, eğitimde gruplar arası en yakın komşu mesafesinin 1. yüzdeliği, IEEE39'da 4,0758. Eşiğin kesin altında kalan çapa sayısı doğrulamada 1, kalibrasyonda 1; karar kuralı val için k ≥ 5, cal için k ≥ 4'te başarısızlıktır; ikisi de geçti. Doğrulamadaki tek çapa eşiğe çok yakındır; denetçinin 10 ddof/yüzdelik uzlaşımında k 0 ya da 1'dir, sonuç hepsinde GEÇTİ. Eşik değiştirilmez (`kilit_Z1a` madde 10). Test için mesafe hesaplanmaz [K, A-Z6].
- Sonuç: dışa aktarıcı `all_pass` true ve denetçi PASS; **Z1-a sonucu: GEÇTİ.** α, lj, pv slack P'yi neredeyse belirler; yakın-kopya denetimi etiketten bağımsız değildir (madde 3).

### 4.3 Değerlendirme katmanları (Z1-b) [S]

Tanım kartı `on_kayit/Z1B_TANIM_KARTI.md`, koşu eki `on_kayit/Z1B_KOSU_EKI.md`; kimlik listeleri `runs/ieee39_strata_v1/strata_ids.npz`, özet `on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json`, kilit `kilit_Z1b`. Katman tanımları IEEE14 ile aynıdır: K1 yük bandı (`group_band`), K2 topoloji (`topology_id`), K3 aile (`attack_family`), K4 saldırı büyüklüğü (`target_magnitude`; C2-F, C2-R, C2-V, C2o, C3, D3), K5 DoS düzeyi (`dos_rate`; D2 k ∈ {2, 4}), K6 olay tipi (`event_type`). Dağılım içi dilimlerdir; "OOD" denmez [K, A-Z7].

- **K4 kesim noktaları [S].** Eğitim S-b kayıtlarından (n = 51.840): q1 = `0x1.9f5395b12387bp+4`, q2 = `0x1.c1b28b8ab958ap+5` (onluk karşılığı yaklaşık 25,96 ve 56,21; `DURUM`, 13 Kasım).
- **Satır sayıları [S].** S-a 14.400; S-b 116.800 (tablo toplamı 131.200).
- Kesişimler ve dışarıda bırakma kolu M-39 ön kaydına bırakılmıştır [A, A-Z7]; doğrulama alt kümeleri M1-a açısından seçim sonrasıdır (`kilit_Z1b` madde 1, 2).
- **Uygulanabilirlik süzgeci bulgusu (yalnız eğitim) [S].** C3'te yüksek dilimde tutulma 0,765, pay 0,332 → 0,276 (IEEE14'ten güçlü); C2-R 8.640 kayıttan 1.978'i (%22,9), dilimlerde yaklaşık tekdüze (0,212 / 0,238 / 0,237), hücre başına yaklaşık 600–700 (M-39 güç notu); D3 8.638/8.640; D1 ve D2 %98,1; C1, C2-F, C2-V, C2o %100 (`kilit_Z1b` madde 7).

### 4.4 Test hijyeni ve erişim kayıtları

- **Kural [K].** Test bölmesinde sayım dışında istatistik hesaplanmaz; kalibrasyon M1'de açılmaz; test bir kez, ön kayıttan sonra açılır. IEEE39 için hiçbir DSA kodu, DSA koşusu ya da M-39 sözleşmesi yoktur; test bölmesi yalnız sayımda kullanılmıştır (birleşik rapor ve `t14.json`; `DURUM`, 10 Kasım B2 `--attest-no-dsa-test-eval`).
- **Erişim [S].** Graf ve Z1 paketleri test ve kalibrasyon dosyalarını yalnız `export`, `structural-check` ve `count` rolleriyle açtı. `export` rolü (graf dönüştürücüsü, Z1-c etiket üreticisi) değerleri yalnız dönüştürmek ya da etiket türetmek için okur; denetçiler bu bölmelerde alanları yalnız eşitlik ve yapı denetimi için okur. Test için yalnız sayım ve geçti/kaldı yazıldı, istatistik hesaplanmadı (`on_kayit/GRAF_URETIM_KARTI_G1b.md` §6; `on_kayit/Z1C_TANIM_KARTI.md` §4). Kalibrasyonda tek istisna Z1-a denetim 2'dir: tasarım gereği doğrulama ve kalibrasyon çapalarının üretim girdileriyle (α, lj, pv) eğitime en yakın komşu mesafesi, eşik altı sayısı ve binom p değeri hesaplanmıştır; kartta yalnız sayım verilir (`on_kayit/Z1A_KOSU_KARTI.md` §1; §4.2). Erişimler her koşu klasöründe `access_log.jsonl` ve `audit_access_log.jsonl` dosyalarına yazıldı (`kilit_G` açık madde 9; `kilit_Z1a` madde 6).
- **Bildirilmiş olaylar [S].** Graf eki kod sınamasının kurcalama vakası bir kalibrasyon dosyasını yalnız SHA için açtı (`kilit_G` madde 8; değer okunmadı). Z1-d A4 kod aşamasında üç hijyen olayı oldu; AGENTS kural 1 ihlali yok, birleştirme kartı §4/§7 ihlali var (`kilit_Z1d` madde 7). Z1-d sonuç gate'i karma dosyalarda bütün bölmelerin izinli kimlik alanlarını belleğe aldı; yalnız eğitim konumlarını kullandı, test/cal için yalnız geçti/kaldı ve sayım yazdı (madde 10).
- Gate'in bağımsız yeniden türetmesi yalnız 72 eğitim grubunu (86.400 satır) kapsar; diğer 57.600 satır üretici ile denetçinin uyuşmasına ve sayımlara dayanır (`kilit_Z1d` madde 8).

## 5. Bilinen sınırlar

### 5.1 Z1 A5 listesindeki dokuz madde

**5.1.1 Kapsam ve iddia sınırları [S].**
- Sonuçlar **ANDES `ieee39_full` varyantı** içindir (§5.1.6). İki küme ayrıdır; sistemler arası tespit edilebilirlik iddiası yapılmaz (`README.md`).
- Birincil etiket **iki kritik makineye (30 ve 32)** dayanır; "üç ya da daha fazla makine" ifadesi kullanılmaz (`IEEE39_PILOT_SAPMA_KAYDI_P1.md` §4). Pilotun taban ölçütü geçmemiştir (§2.2).
- **Line_11@6:** kritik makinesi 31/32 arasında karışıktır; baskınlık payı ana koşuda 0,610, 120 grubun birleşik eğitiminde yaklaşık 0,575 (0,60 eşiğinin altında; durdurma ölçütü değil, iddia sınırı). Line_11@6 S\* dışındadır. Bu κ'da çözücü başarısızlık bölgesi yaklaşık 290 ms üstündedir (eğitimde 94/900 arama `fail_partial`, hepsi θ'da karara bağlanabilir) ve marjlar aralıkla sansürlüdür (`DURUM`, 8–9 Kasım).
- σ ve θ çalışma varsayımlarıdır, standarttan türetilmemiştir; saldırı modeli statik ve tek anlık görüntüdür (`TEKNIK_RAPOR.md` §11).
- Temiz kayıtlarda klasik kötü veri testi çok sık yanlış alarm verir: eski `stealth_pass` yanlış alarmı %37,2; kanal sayısına göre ayarlanmış `stealth_pass_cal` %1,78 (test dışı, n = 12.240; `kilit_Sa` madde 3). DoS altında eski %25,7–35,5, cal %1,67–2,25; C2, C3 ve D3'te `stealth_pass_cal` ≈ %98'dir, yapı gereği sinsidir (`kilit_Sb` madde 6).
- Gözlemlenemez kayıtlar (test dışı): D1 p = 0,30 %4,07; D2 k = 4 %4,83; sayılar D1 138, D2 238, D3 1; C1'in yalnız telemetriye dokunan kayıtları 431/12.240 (`kilit_Sb` madde 7).
- DSA etki payı ([A-6]/[A-7]) hesaplanmamıştır; yalnız betimleyici |ΔP̂_crit| vardır (M-39'a ertelendi; `kilit_Sb` madde 1).

**5.1.2 S8 x̂ notu [S].** Kaynak kayıtta saklanan x̂ kanonik değildir (S8 §3, karar 3a): yaklaşık %0,07 kayıtta radyal bara açısı 2π kaymıştır; nadiren V < 0 ve θ π kaymıştır. Radyal baralarda V yerel olarak zayıf belirlidir; `observable = 1` yerel bir ölçüttür (`kilit_Sb` madde 2; `kilit_Sa` madde 5). Graf dosyasındaki x̂ kanoniktir (eğitimde S-b 72/70.064 kayıt değişti, §3.2); M-39 ön işlemesinde de kanonikleştirilir. T16 (S8) için bir "cep kaydı" vardır: `b:g5_d3_loadstep3:2:D1` kaydında radyal bara 34'te eşit J'li iki gerçek kök vardır; duman koşusunda iki alternatif bu kayda aittir, üretimde 400/400 aynı çözüm bulunmuştur (`DURUM`, 11 Kasım B4a/B4).

**5.1.3 C2-R kabulü [S].** %22,9 (0,2290): S-b39 raporundaki C2-R aile kabul oranı, test dışı (`runs/ieee39_static_b_88d748d4/report.json` `tests.T5.report.c2r_accept_rate`; `kilit_Sb` madde 4); `feasible = 0` payı %77,1, deneme başına kabul %1,37. Z1-b'de eğitim bölmesinde uygulanabilirlik süzgecinde tutulma 1.978/8.640 (%22,9) (`kilit_Z1b` madde 7). Uygulanabilir (`feasible = 1`) C2-R kaydı eğitimde 1.978, doğrulamada 497, kalibrasyonda 328'dir; test dışı havuz toplamı 2.803 = 1.978 + 497 + 328 ve 2.803/12.240 = %22,9 (`runs/ieee39_graph_v1_88d748d4/report.json` `stages.b.splits.<bölme>.exported_by_family.C2-R`; toplam ve oran kontrolü; bölme başına sayılar yalnız sayımdır). İki sayı aynı olgunun farklı kümelerdeki ölçümüdür ve aynı değeri verir. Sözleşmedeki [E] beklentisi (≈ %2–5) düşük kalmıştır; sonuç yapısal üst sınır içindedir ve eşiksizdir. IEEE14 karşılığı %3,6 (test dışı) ve %3,75'tir (eğitim) (IEEE14 kartı §5.1.3).

**5.1.4 σ ölçeklenmedi [S, K].** IEEE39'da IEEE14 ile aynı σ değerleri kullanılmıştır; ölçeklenmemiştir. Ölçülen medyan σ/|Pf| %0,93'tür (`kilit_Sa` ve `kilit_Sb` madde 2/10; `audit.json`); sözleşmedeki %0,76 bir keşif değeridir. Teknik rapor, ölçüm gürültüsünün akışlara göre IEEE14'ten yaklaşık 17 kat küçük olduğunu belirtir (`TEKNIK_RAPOR.md` §11; bu çalışmada yeniden hesaplanmamıştır). Bu yüzden sistemler arası karşılaştırma yapılmaz. 209 WLS kanalında klasik kötü veri testinin temiz yanlış alarmı yaklaşık %40'tır; kanal sayısına göre ayarlanmış (Šidák) ikinci test tanımlanmıştır (`TEKNIK_RAPOR.md` §4.2).

**5.1.5 IEEE14 tek kritik makine.** Bu sistem için geçerli değildir. Karşılığı: birincil etiket iki kritik makineye (30, 32) dayanır (§5.1.1); bileşik fiziksel taban çizgisi pilot eğitim örnekleminde S\* etiketinde dengeli doğruluk 0,988 verir (150 nokta, gerçek Pg, örneklem içi, iyimser, ön kayıtlı değil [E]; `IEEE39_PILOT_SAPMA_KAYDI_P1.md` §4). Temiz testte öğrenilmiş DSA'nın bu tabanı geçmesine dayanan "çok makineli" üstünlük pratikte sınanamaz (kalan pay ≈ 0,01, MDE 0,08–0,12 [Ö]).

**5.1.6 IEEE39 ANDES varyantı [S].** ANDES varyantı MATPOWER `case39`'dan belirgin farklıdır: toplam yük 58,56 pu'ya karşı 62,54 pu (P); 8 barada yük farkı; Q sınırları ANDES'te çok daha geniştir (`runs/ieee39_ba3/ba3_compare.json`, SHA öneki `f2b6b06e…`; `DURUM`, 3 Kasım B-A3; kaynak `kaynaklar/case39/case39.m`). Sonuçlar yalnız ANDES varyantı için geçerlidir.

**5.1.7 Büyüklük havuzu val/cal değerlerini de içerir [K, S].** Saldırı büyüklük havuzu (‖Δh/σ‖) yalnız test dışı bölmelerden kurulur [K, S-K3]; eğitimin yanında doğrulama ve kalibrasyon değerlerini de içerir, yalnız testi dışlar (`EK_Sb_SIBER_TUREVLER.md` §3.1; `kilit_Sb` `decisions` [A-1]: "cal test dışı ... büyüklük havuzu"). Havuz öğesi sayısı 2.040'tır (`runs/ieee39_static_b_88d748d4/report.json` `manifest.magnitude_pool_n`). Havuz doğrulama ve kalibrasyon değerlerinden de kurulduğu için bu bölmelerin saldırı büyüklükleri havuzdan bağımsız değildir (kaynak beyanından çıkan okuma; ayrıca ölçülmemiştir).

**5.1.8 `features_primary` satır eşleme kuralı [S].** `features_primary.npz` test satırlarını içerir ve satır kimliği taşımaz. IEEE39'da eşleme `record_id` ile yapılır; M-39'da `record_id` ve bölmeyle süzülür, test ön kayıttan sonra açılır (`kilit_Sa` madde 7; `kilit_Sb` madde 3; `kilit_Z1d` madde 11). IEEE14'teki satır sırası kuralı IEEE39'a uygulanmaz.

**5.1.9 `changed_buses` uyumsuzluğu (Z1-c) [S].** Kayıtlı `changed_buses` kesin `c ≠ 0` ölçütünü kullanır ve sayısal kalıntı içerir; ayrıca REF'i yapısal olarak dışlar. Ek S-b'deki "durumu gerçekten değişen baralar" tanımıyla uyuşmaz. Yerelleştirme etiketi bu yüzden m_b > ε ile yeniden türetilmiştir (§3.3). IEEE39'da kalıntı ile gerçek değişim arasında kesin boşluk yoktur.
- **Z0 kalıntı oranı** (denetçi, bütün eğitim): C2-F 0,897; C2-R 0,734; C2-V 0,887; C2o 0,893; C3 0,891; D3 0,893 (`kilit_Z1c` madde 10). Planda verilen ≈ %89–91 aralığı Z0 gate'inin yalnız eğitim örneklemidir; bu kartta bütün eğitim sayıları kullanılır.
- **(a)** m_b ≤ ε olan `changed_buses` barası: 932.085 (eğitim 559.419; doğrulama 139.716; kalibrasyon 93.708; test 139.242; sayım). **(b)** REF ∈ `y_changed`: 40.005 kayıt (§3.3) (`kilit_Z1c` madde 7).
- Kilitler değişmez [K, A-Z10].

### 5.2 Diğer sınırlar [S]

- **CCT değeri ve marj.** "CCT değeri ve marj iddiası (`cct_lo`, `cct_hi`, cct − θ) 5 s penceresi ve h = 1/120 ile elde edildi; L-val'de 2 birimde sınır yeniden üretilemedi." θ = 250 ms'deki y* etiketi örnek kapsamında doğrulanmıştır; `cct_lo` ve marj regresyon hedefleri doğrulanmamıştır (`DURUM`, 10 Kasım; ayrıntı §6).
- **Analiz kümesi kilidi.** Kilitten sonra bulunan hata yeni sürüm klasörüyle ele alınır (`kilit_kök` `note`). Ana kilidin `writer_sha256`'sı (`e9a0435a…`) güncel `write_lock39.py` ile (`dffc6ef0…`) uyuşmaz; `write_lock39 main --dry` kilidi bayt eşit yeniden üretemez, kilit kendi SHA'ları ve B2 gate'iyle geçerlidir (`DURUM`, 11 Kasım).
- **Mutlak yol.** `audit_access_log.jsonl` graf dosyalarını mutlak E: yoluyla kaydeder (`kilit_G` madde 11). `verify_lock_graph.py` `a5e3f12f1575…` sürümünden itibaren bu yollar depo köküne eşlenir; günlükler değişmedi (§7, §8). POSIX yol sınıflaması yalnız öz sınamada saf işlevle sınandı [S]; POSIX ana makinede koşulmadı [A].
- **κ sayısı (şema).** Dinamik şemanın `kappa_order` 4 κ'sı ile statik şemanın 3 κ'sı ve "κ ekli etiket 52 = 4 × 13" farkı §3.1'de yazılıdır; hangi şemanın okunduğuna dikkat edilmelidir [S].
- **Süre kestirimi.** S-a39 ve S-b39 başlamama kestirimleri döngüyü %18–22 büyük/küçük kestirmiştir (S-a39 P döngüyü %21,8 küçük, S-b39 %18,4 büyük); kural değişmemiştir (`kilit_Sa` madde 6; `kilit_Sb` madde 9). Denetim gözlemlenebilirlik örneklemi önerilenden küçüktür (rastgele 1.655, toplam 8.345; 0 uyuşmazlık; `kilit_Sb` madde 8).
- **Dinamik koşu notları [S].** "A10'da 20 olaydan 19'u oturdu (yalnız rapor)." T15 `by_kappa` alanında dondurulmamış Line_30@25 sıfırlarla listelenir (kozmetik) (`DURUM`, 9 Kasım ek koşu (A8) girdisi, "Veri kartı notları").
- **Alan adı notu [S].** IEEE14'ün `retry_bound_labels` alanı, IEEE39'daki `retry_any_label_ieee14_def` alanına karşılık gelir; ad aynı, anlam farklı. IEEE39 T14 raporunda `retry_bound_labels` dar okumayla 1, geniş (IEEE14) okumayla 263'tür (`DURUM`, 9 Kasım B1 birleşik rapor girdisi).

### 5.3 Bağımsız veri incelemesi bulguları (v1.2, 19 Kasım 2026)

Kaynak: kullanıcı isteğiyle yapılan bağımsız Fable incelemesi (salt okuma; inceleyicinin beyanına göre test ve kalibrasyon kayıt dosyaları açılmadı, erişim günlüğü yok; `docs/DURUM.md` 19 Kasım girdisi). Bu bölüm iddia sınırlarını yazar. Yeni benzetim yoktur; sayılar mevcut kilitli raporlardan ve eğitim bölmesi sayımlarından alınmıştır.

**5.3.1 Sınıf önseli ve maske kısa yolu [S sayım; çıkarım].** Eğitim bölmesinde dışa aktarılan satırlar (`runs/ieee39_graph_v1_88d748d4/report.json` `stages.<a|b>.splits.train.exported_by_family`; toplam 78.704). `c_A` sütunu aile tanımından türetilmiştir (§2.4):

| Aile kümesi (eğitim) | Satır | `c_A = 1` | Pozitif payı |
|---|---|---|---|
| Temiz, C1, C2-F, C2-R, C2-V, C2o, C3 | 53.119 | 44.479 | %83,7 |
| D1, D2, D3 | 25.585 | 8.638 | %33,8 |

- D1 ve D3'te en az bir kanal kaybı kuralla (yeniden çekiliş), D2'de yapı gereği (kaybolan her RTU'nun en az V kanalı vardır) sağlanır (`generator/static_core39.py` :596–604, :643–647); diğer ailelerde `mask_avail` tamdır. Bu nedenle maske doluluğu tek başına pozitif önselini yaklaşık 50 puan kaydırır.
- A6 keşfinde M-MASK havuzda 0,804; temiz ve C* altkümesinde 0,499'dur [E, `DURUM`, B9 IEEE39 taban koşusu (15–17 Kasım)].
- D3'te saldırılan kanallar kayıptan muaftır; eksik bir kanal o kayıtta saldırılmamış demektir. Bu, konum etiketi için yapısal bir ipucudur (`EK_Sb_SIBER_TUREVLER.md` §5, §9).
- [Ö] DoS altındaki sonuçlar "yalnız maske" taban çizgisiyle birlikte verilir; tam maskeli altküme ayrıca raporlanır.

**5.3.2 θ_s = 200 ms ikincil etiketi iki κ'da dejenere [S].** `runs/ieee39_combined_v1/report.json` `combined.label_tables.by_kappa.<κ>.y_star_200` sayımları:

| κ | Eğitim (güvensiz/n) | Doğrulama | Kalibrasyon | Test (yalnız sayım) |
|---|---|---|---|---|
| Line_4@2 | 0/1.800 | 0/450 | 0/300 | 0/450 |
| Line_11@6 | 0/1.800 | 0/450 | 0/300 | 0/450 |
| Line_17@10 | 166/1.800 | 37/450 | 31/300 | 62/450 |

- 200 ms'de S\* birleşik etiketi fiilen yalnız Line_17@10'un etiketidir. Line_4@2 ve Line_11@6 için θ_s analizi yapılamaz.
- Bu durum v1.1'e kadar kartta yazılmamıştı.
- Dondurulmuş tanım `y_star_prim_200`'ü ayrı raporlanan ikincil analiz olarak tanımlar [K, `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` :100]. [A] Bu analizin Line_17@10 sınırıyla nasıl raporlanacağı açık karardır; karar yalnız eğitim (ve doğrulama) sayımlarına dayanır, test sütunu yalnız sayımdır. Analizin kaldırılması ya da yeni bir θ_s değeri sözleşme değişikliği kaydı ve kullanıcı kararı ister; sonuca bakılarak seçilen bir eşik yalnız [E] olarak raporlanabilir (`AGENTS.md` kural 5).

**5.3.3 Sinsi saldırının yönü [S kod; etki ölçülmedi].**
- `generator/gen_core39.py` `attack_stealthy` (:394–406), hedef 1–3 baranın θ ve V bileşenlerini bağımsız N(0,1) çekerek başlar. Vektör sanal ölçüm kısıtına izdüşürülür (bu izdüşüm c'yi başka bileşenlere de yayabilir) ve hedef büyüklüğe ölçeklenir. S-b39 verisini `generator/static_core39.py` içindeki maskeli karşılığı üretir; C2-V yalnız θ çeker, C2-R yalnız çekilen hedef baraların θ ve V sütunlarını kullanır.
- Büyüklük eşlenir, yön eşlenmez. Saldırı, gerçek olayların P–Q–V bağını taşımaz.
- Bir model bu farkı öğrenerek C2 ve C3'ü ayırabilir [çıkarım]. A6 tespit sonuçlarının (ve henüz koşulmamış M-39 sonuçlarının) ne kadarının bu farktan geldiği ölçülmemiştir; bu konuda keşif ya da ölçüm yoktur.
- [Ö] Yalnız eğitim bölmesinde saldırı yönü ile olay yönü arasındaki ilişkiyi ölçen bir denetim önerilir.

**5.3.4 C2-R seçilim etkisi [çıkarım].** Kabul edilen C2-R kayıtları (%22,9, §5.1.3), 8–11 RTU erişimiyle tutarlı gizlenebilen hedeflerdir. Sonuçlar bu koşullu dağılım için okunur.

**5.3.5 Kritik kanallar [S].** Ω_ii ≤ 1e-10 olan kanallarda r_N = 0 yazılır (`generator/static_core39.py` :150–152). Test dışı kayıtlarda `n_critical ≥ 1` olanlar: D1 835, D2 302, D3 51 (her aile n = 12.240; `runs/ieee39_static_b_88d748d4/report.json` `n_critical_by_family`). Bu kanallardaki saldırı kalıntıyla yapısal olarak tespit edilemez. `y_channel` bu kanallar için "tespit edilebilir" bayrağı taşımaz.

**5.3.6 Dağıtım hijyeni [Ö].** Test gruplarının kayıtları özel Release arşivlerinde diğer bölmelerle birlikte durur. Dış paylaşımdan önce önerilenler:
- test bölmesinin ayrı bir varlık olarak paketlenmesi;
- SHA listelerine bölme sütunu eklenmesi.

Kamuya açık yayım ayrı kullanıcı onayı ister (§8).

## 6. Etiket güveni (L-val)

L-val, IEEE39'a eklenmiş etiket doğrulama koşusudur (D5–D7 kabulü, 8 Kasım). Kart `on_kayit/IEEE39_KOSU_KARTI_LVAL.md` (SHA `09fda9f1bd253c1bd603e4ddfa4d2ec21c09509e85f03786cbb977a2464f3411`); koşu `runs/ieee39_labelval_v1/`, 10 Kasım 08:58–09:45, tek süreç, `CIKIS 0`; kullanıcı onayı "(a) n=100, K=20" [K, 10 Kasım] (`DURUM`).

- **Sonuç [S] (`kilit_kök` `label_validation`).** `pass_` true; 100 sonuç veren güvenli arama (ana 56 / ek 44) için etiket çevrilmesi 0; sonuçsuz 0; kesin üst %95 sınır %3,0 (üçler kuralı; kesin %2,95). Ayrıca 20 güvensiz arama (E1) incelenmiştir. L-val sonuç gate'i PASS (`trials.jsonl`'dan bağımsız yeniden sayım 47/47).
- **Sınır ihlali [S].** 2 birimde sınır (CCT değeri) yeniden üretilemedi; ikisi de h = 1/480 koşusunda, G = 1: `g20_d4_loadstep1|Line_17@10` (marj 2,5 ms) ve `g77_d0|Line_4@2` (marj 13,75 ms).
- **İddia sınırları [S, K].**
  - **Kapsam:** yalnız eğitim bölmesindeki güvenli S\* etiketleri (Line_4@2 = 57, Line_17@10 = 43); örnekte 98 G = 1 ve 2 G = 0. Üçler kuralı sınırı yalnız bu tabakalı ve yalnız S\* örnek tasarımı için geçerlidir, popülasyon için değildir.
  - **Line_11@6:** doğrulanmamıştır (kart §6 cümlesi).
  - **Yön:** güvenli→güvensiz yönü sınanmıştır. Ters yön yalnız E1'de, h = 1/480 ile sınanmıştır: K = 20, 0 çevrilme, üst sınır %15 (zayıf kanıt; h = 1/480 maxdev'i sistematik artırır).
  - **tf:** `tf_tpost15` değeri formülden türetilmiş, ölçülmemiştir.
  - Doğrulanan etiket y*'tır; `cct_lo` ve marj regresyon hedefleri doğrulanmamıştır.
- **Ek kanıt [S].** T15 (ana 4.224, ek 4.176 sınama; tutarsızlık 0), arızasız geçme 1,0 (`DURUM`, 8–9 Kasım).
- **Not [S].** L-val doğrulama bölmesini ya da testi açmamıştır: kuru K20 `read_stats` val, cal ve test ayrıştırılmadığını gösterir (`DURUM`, 10 Kasım).

## 7. Dağıtım durumu

- **IEEE39'un ana verisi kamuya açık yayımlanmamıştır ve git dışıdır [S].** Kaynak, graf ve Z1 klasörleri E: sürücüsündeki çalışma klasöründe (`E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset\runs\`) ve bir kısmı C: üretim klonunda (`C:\ieee39\ieee14-39-dsa-fdia-dataset\runs\`) bulunur. `.git/info/exclude` bunları git dışında tutar (`runs/ieee39_full_v1*/`, `runs/ieee39_static_*/`, `runs/ieee39_graph_v1*/`, `runs/ieee39_leakage_v1*/`, `runs/ieee39_localization_v1*/`, `runs/ieee39_strata_v1*/`, `runs/ieee39_join_v1*/`, `runs/ieee39_labelval_v1/`, `runs/ieee39_combined_v1/` ve IEEE39 kilitleri ile `DEGERLENDIRME_KATMANLARI_ieee39*.json`).
- **Hangi klasör nerede [S, disk listesi, 14 Kasım].** Graf (249 dosya), yerelleştirme (246) ve sızıntı (5) klasörleri yalnız E:'dedir; C: klonunda yoktur. Ana ve ek dinamik koşu, S-a39, S-b39, L-val, katman ve birleştirme klasörleri hem E:'de hem C:'dedir. IEEE39 kilitleri C: klonuna kopyalanmıştır (SHA'lar eşit); bu yüzden `verify_lock_z1` orada K1'de başarısız olur ve doğrulama E:'de yapılır (`kilit_Z1a` madde 7 notu; `kilit_Z1c` madde 11; `DURUM`).
- **Bağ.** IEEE39 klasör ve günlüklerinin kilide bağı DURUM'daki SHA'lar, kilit ve C: kopyasıdır (`kilit_Z1b` madde 9; `kilit_Z1c` madde 11). Birleşik npz SHA'sı Z1-c için `17c5ba50b619…`, manifest `420e48a1cc90…`.
- **Pilot istisnası [S].** `runs/ieee39_pilot_v1/` klasörünün 23 dosyasının tamamı özel GitHub deposunda git'te izlenir (`labels.json`, `points.json`, `s4_cct.jsonl` dahil; bayt toplamı yaklaşık 5,1 MB, `os.stat`; commit `56ab700`, `origin/main`). Pilot 6 eğitim grubudur (`DURUM`, 5 Kasım kuru pilot). Bu kamuya açık yayım değildir ama "git dışı" de değildir.
- **Özel GitHub Release `data-ieee39-v1` [S, 17 Kasım 2026].** İki arşiv: `ieee39_v1_core.zip` (840 dosya; 777,4 MB = bayt/1e6; SHA-256 `6e0e93cb5f4abbb139756b20c952dadad579640f9f577c74e37bd1c63bbb29ae`) IEEE39 kilitlerini ve statik koşu onaylarını, dinamik ana ve ek koşuları, S-a39, L-val, graf, Z1-a/b/c/d, katman, birleştirme (`ieee39_join_v1`) ve `ieee39_combined_v1` klasörlerini ve geçersiz kılınmış eski S-a39 klasörünü (kanıt) içerir; `ieee39_v1_static_b.zip` (252 dosya; 1.150,8 MB; SHA-256 `d788b0db063528c7a1dae766779a3bab6880f2326a2f77ffc5b3617aee98ad19`) S-b39'u içerir. Tek arşiv GitHub'ın varlık başına 2 GiB sınırına yaklaşacağı için bölündü. A6 taban koşu çıktıları arşivde yoktur. Dosya başına SHA'lar `release_sha256_ieee39_v1.json`'dadır (1.092 dosya; `DATA_MANIFEST.md`, 17 Kasım eki). Depo özeldir; indirme için erişim yetkisi gerekir.
- **Yayın [K].** Kamuya açık yayın yoktur; `data-ieee39-v1` özel depoda bir Release'tir ve kamuya açık yayım sayılmaz. Kamuya açık yayın, DOI ve lisans ayrı kullanıcı onayı ister (`AGENTS.md` kural 6).
- **Bölüm notu.** §3.4'teki "(git dışı)" notu git durumunu anlatır; dağıtım için bu bölüm esastır. Yukarıdaki "Hangi klasör nerede" maddesi 14 Kasım disk durumudur; 17 Kasım'dan beri bu klasörlerin hepsi release arşivlerindedir.

## 8. Etik ve lisans

- **Lisans [A, K, U-A5-2].** Lisans seçilmedi [A]; yayın kararıyla birlikte verilir.
- **Üçüncü taraf belgeler.** `kaynaklar/` altındaki belgeler (σ, θ kaynakları; `kaynaklar/case39/case39.m`) yalnız proje içi kullanım içindir ve yeniden dağıtılmaz. ANDES `ieee39_full` vakası ve ANDES paketinin lisans koşulları bu çalışmada doğrulanmamıştır [A].
- **Etik.** Veri tümüyle benzetimdir; gerçek kişi, tesis ya da işletmeci verisi içermez [S]. Saldırı kayıtları sentetik FDIA/DoS senaryolarıdır ve savunma araştırması amacıyla üretilmiştir [K]. Gerçek sistemlere karşı kullanılabilirliği için ayrı bir etik inceleme yapılmamıştır [A].
- **Veri yayımı kapsam dışıdır [K, U-A5-4].** Yayın için gerekenler (kontrol listesi, 17 Kasım durumu maddelerde):
  1. Lisans seçimi ve ANDES ile vaka lisanslarının doğrulanması [A].
  2. IEEE39 dağıtım biçimi özel release için karara bağlandı [K, 17 Kasım 2026]: `data-ieee39-v1`, iki arşiv (§7). Kamuya açık yayın paketi için kapsam yeniden onaylanır [A]. Boyutlar (bayt toplamı, MB = bayt/1e6; `os.stat`): S-b39 1.219,9; S-a39 180,7; graf 397,8; yerelleştirme 3,0. Disk tahsisi (`du`, exFAT büyük küme) küçük dosyalı klasörlerde bayt toplamından çok büyüktür ve dağıtım boyutu için kullanılmamalıdır.
  3. Üçüncü taraf belgelerin paketten çıkarılması.
  4. Mutlak yol kayıtları — kısmen: `audit_access_log.jsonl` mutlak yolları `verify_lock_graph.py` `a5e3f12f1575…` sürümünden itibaren dosya adı + SHA ile depo köküne eşlenir (temiz ağaç [S, 17 Kasım, K4-3]); günlükler ve kilit metni (madde 11) değişmedi. Diğer mutlak yol kayıtları açık [A]: ör. S-a39/S-b39 `manifest.json` `runs_root`, `audit.json`/`report.json` ve `ieee39_combined_v1` `report.json`/`t14.json` içindeki `C:\ieee39\…` yolları.
  5. Depo ve release erişimi: özel depo ve özel release seçildi [K, 17 Kasım 2026]; herkese açık erişim ve DOI açık [A].
  6. Kartın İngilizce sürümü (yayın kararına kalır, U-A5-1).
  7. Kullanıcı onayı (`AGENTS.md` kural 6).

## 9. SHA ve kilit listesi

`on_kayit/analiz_kumesi_kilidi_*` dosyalarının SHA-256 değerleri diskten hesaplanmıştır (E: kopyası, 14 Kasım 2026); C: klonundaki kopyaların SHA'sı aynıdır. IEEE39 kilitleri git dışıdır.

| Kilit dosyası | SHA-256 | Kapsam | Kilit zamanı |
|---|---|---|---|
| `analiz_kumesi_kilidi_ieee39.json` | `84c31cbf870459cbbd98fd46fc63b1bc1a2d08f28837e1a92cc6fad361896b37` | Birincil DSA analiz kümesi: 120 grup; `runs/ieee39_full_v1` ve `runs/ieee39_full_v1_ext_297bb456`; L-val bağı | 2026-11-10 09:57:49 |
| `analiz_kumesi_kilidi_ieee39_ek_Sa39.json` | `626fb6f136ba35fc65cc171daa0ca9b784d99429303875bcd8925fec132553ef` | S-a39, eski sürüm `1e2ab319` (S8 ile geçersiz kılındı; kanıt olarak kalır) | 2026-11-10 10:52:34 |
| `analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json` | `a4c1f48324b36f3f63266fbc9dfd045c78ca0da3b61479f966ca28e4172468b3` | S-a39, sürüm8 `88d748d4`, `runs/ieee39_static_a_88d748d4` | 2026-11-11 12:07:06 |
| `analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json` | `ecfa92825dac4330b18c5c84841a2adfa83cd2ecef841d4e9ea9ac103feea269` | S-b39 (9 aile), `runs/ieee39_static_b_88d748d4`; Sa39 üzerine türev | 2026-11-11 19:04:39 |
| `analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json` | `a4c21519e71f1883047a62b512a6a48a2338e6b0857055b465fec081a4c41da7` | Graf eki, `runs/ieee39_graph_v1_88d748d4` (249 dosya) | 2026-11-12 03:38:47 |
| `analiz_kumesi_kilidi_ieee39_ek_Z1a_88d748d4.json` | `f4361fdd273012ca1b788efc62c75b16291573cc753b846e36d476e1ce6216cc` | Z1-a sızıntı ve yakın-kopya denetimi, `runs/ieee39_leakage_v1` | 2026-11-12 13:17:34 |
| `analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json` | `e4841f8cccbafa529a5a2fbf35ee2a678b3c78a248f3e9bdcd205027e768d9f7` | Z1-c yerelleştirme etiketleri, `runs/ieee39_localization_v1` (246 dosya) | 2026-11-13 00:37:32 |
| `analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json` | `2e18114a9299759943d6a9a2261dd882cc848c451d9b9379a7b35ee2b175bc7c` | Z1-b değerlendirme katmanları, `runs/ieee39_strata_v1` | 2026-11-14 12:22:44 |
| `analiz_kumesi_kilidi_ieee39_ek_Z1d_88d748d4.json` | `20dfe725e3f359579a5add2d4115c9b4a24469449ea44c4adaaca2cc39acd07b` | Z1-d A4 birleştirme tablosu, `runs/ieee39_join_v1` | 2026-11-14 20:42:06 |

Kilitlerin bağladığı belgeler: `on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json` `cd2f6ec1a18f070c467dd0227dade7f2edd2913a06cfd002d0856a6220f568df`; `on_kayit/GRAF_URETIM_KARTI_G1b.md` `6df1bfe9a61795a0887301518d97a946b10d0c868634844b72dd9cae49a291eb`; `on_kayit/Z1A_KOSU_KARTI.md` `206a94fd71f9e40d95ff31b4038a08e41d866e1f260eaf145607252ecc309e3a`; `on_kayit/Z1B_TANIM_KARTI.md` `5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848`; `on_kayit/Z1B_KOSU_EKI.md` `04250449144fd2828e9e25a3d71e629f8aba0792afc52fc652f7924e631675df`; `on_kayit/Z1C_TANIM_KARTI.md` `a608efbb8cdca17a6b7aa781475622db8775d2a08d0de60f8b9aff1e127b2bc1`; `on_kayit/Z1C_KOSU_EKI.md` `287d6ddae9d14579266ccb4414fa637c9122baea2a16c308ce16dd62890465f0`; `on_kayit/Z1D_BIRLESTIRME_KARTI.md` `4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d`; `on_kayit/Z1D_KOSU_EKI.md` `9d2780579bff28e359f27426de968c336fff40cee1b79138c7948885f23228ff`; Z1 planı `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` `bb7017af35a6c761f9d76204830d3146f51cfcf3e1a249235aba78924e2717a2`; pilot dondurma adayı `runs/ieee39_pilot_v1/ieee39_freeze_candidate.json` SHA `37ec781e99863512d25756ab5bb2480708217f32b7d5fe8de26964957ae31c2a` ve pilot raporu `9f71c3c7c97a1e531c402716ee5b02f0ebfdb65d7d26cae1a601e4400393991a`; sapma kaydı `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md` `87c5b7312a0c490387eae7b3d37820d62fe4b13fd14446c54c729af75a1fbb1b`.

Sorumlu doğrulayıcılar: `generator/verify_locks39.py --require sb`, `generator/verify_lock_graph.py --require ieee14,ieee39`, `generator/verify_lock_z1.py --package all` (arşivler açılmış her çalışma ağacında çalışır (temiz ağaç [S, 17 Kasım]); C: klonu notu 14 Kasım tarihlidir: C: klonunda graf, sızıntı ve yerelleştirme klasörleri bulunmadığı için `verify_lock_z1` orada K1'de başarısız olur). `verify_lock_graph.py` v1.1 itibarıyla `a5e3f12f1575bb4683071e19ccb7a754b854ca23d7f7d78c2c21c69bfa7d7778`; kullanıcı kararıyla [K, 17 Kasım 2026] değiştirildi, `on_kayit/GRAF_URETIM_KARTI_G1b.md`'deki `abe386ba…` tarihsel kayıttır. Release arşivleri (`data-ieee39-v1`): `ieee39_v1_core.zip` `6e0e93cb5f4abbb139756b20c952dadad579640f9f577c74e37bd1c63bbb29ae`, `ieee39_v1_static_b.zip` `d788b0db063528c7a1dae766779a3bab6880f2326a2f77ffc5b3617aee98ad19`.

## 10. Açık madde eşleme tablosu

[S] (kilitlerin `open_items` dizileri). Her satır, bu sistemin bir kilidindeki `open_items` maddesidir. Madde sayıları kilitlerle birebirdir: `_ek_G` 16, `_ek_Z1a` 10, `_ek_Z1c` 11, `_ek_Z1b` 9, `_ek_Z1d` 12 (toplam 58). `_ek_G` madde 1–13 `on_kayit/GRAF_URETIM_KARTI_G1b.md` §8a listesidir; 14–16 sonuç gate'inin notlarıdır. Kilitler değişmez. Durum sözlüğü IEEE14 kartı §10'daki gibidir.

| Kilit | No | Madde özeti | Hedef bölüm | Durum |
|---|---|---|---|---|
| `_ek_G` | 1 | Graf alan sözlüğü `graph_schema_1.0.json`'da, kanal eşlemesi `channel_map.json`'da; ikisi kilitte SHA'lı | §3.2 | Kartta |
| `_ek_G` | 2 | G-A1 yönlü kenar (Pf/Qf yalnız F ucunda); G-A2 N-1 kesik hatta `edge_active = 0`, z/σ/maske/r_N kaynakla aynı | §3.2 | Kartta |
| `_ek_G` | 3 | DSA tarafında graf neredeyse sabit (yalnız G = 1, taban topoloji); dinamik zaman serisi yok | §3.2 | Kartta |
| `_ek_G` | 4 | Graf `x_hat` kanonik (S8 §2/1 ve θ sarması, G-A6); ham x̂ kaynakta; değişen kayıt sayıları `report.json`'da | §3.2, §5.1.2 | Kartta |
| `_ek_G` | 5 | G-A7: NaN aynen saklanır; doldurma yalnız yükleyicide; ZI ölçeklenmez; `norm_train` yalnız S-a eğitiminden | §3.2 | Kartta |
| `_ek_G` | 6 | PyG `Data` dönüşümü sınanmadı (torch yok); GNN kolu yalnız M-39 ön kaydına girerse geçerli (G-A5) | A6 ortam kararı: GCN/torch ertelendi (U-A6-3) | Ertelendi |
| `_ek_G` | 7 | G-T3 (h(x) tutarlılığı < 1e-9) yalnız kod sınamasında (`graph_codetest_ca53d953`, `5d25f45a…`); kilit metni bu kod sınaması klasörünü anar | §3.2 | Kartta |
| `_ek_G` | 8 | Sapma R2-3: kod sınaması kurcalama vakası IEEE14 grup 0'ı (cal) yalnız SHA ve npz dizini için açtı (kilit metni IEEE14'e atıf yapar); değer okunmadı | §4.4 | Kartta |
| `_ek_G` | 9 | Test hijyeni: dönüştürücü test/cal dosyalarını yalnız export rolüyle açtı; `features_primary` yalnız yapısal açıldı | §4.4 | Kartta |
| `_ek_G` | 10 | `verify_lock_graph.py` boş `decisions` alanında yalnız uyarı verir; sonraki düzenlemede hataya çevrilecek | §9 (kod) | Kodda çözüldü (`verify_lock_graph.py` `a5e3f12f1575…`) |
| `_ek_G` | 11 | `audit_access_log.jsonl` mutlak E: yolu kaydeder; `verify_lock_graph` 4b yalnız yerinde geçer | §5.2, §7 | Kodda çözüldü (4b konumdan bağımsız) |
| `_ek_G` | 12 | Veri yayımı kapsam dışı; G4'te kullanıcıya ayrıca sorulur | Yayın kapsam dışı (U-A5-4); §8 kontrol listesi | Kapsam dışı |
| `_ek_G` | 13 | (IEEE39) Kaynak klasörleri C: üretim klonuyla bayt eşit; graf klasörü ve bu kilit git dışı (`.git/info/exclude`) | §7 | Kartta |
| `_ek_G` | 14 | Gate notu (bilgi): bağımsız yalnız-eğitim noktasal denetim (S-a g0, g119; S-b g0, g40, g54, g119) ve `norm_train` yeniden hesabı (z/V, z/P, z/Pf, z/Pg) kaynakla aynı | §3.2 | Bilgi |
| `_ek_G` | 15 | Gate notu (bilgi): kanonikleştirme eğitimde S-b 72/70.064 kayıt (yalnız 2π 69, yalnız işaret 1, ikisi 2), S-a 0/8.640; gate'in bağımsız sayımıyla aynı | §3.2, §5.1.2 | Bilgi |
| `_ek_G` | 16 | Gate notu (bilgi): dışa aktarılmayan S-b kayıtları 129.600 → 116.800 (`feasible = 0` ya da `se_code ≠ ok`; DURUM B4 ile aynı); S-a'da 14.400'ün tamamı dışa aktarıldı | §2.4 | Bilgi |
| `_ek_Z1a` | 1 | `report.json`'daki "binom p ≥ 0,01 … [Ö]" notu 12 Kasım [K] kararıyla geçersiz | §4.2 | Bilgi |
| `_ek_Z1a` | 2 | A-Z5: Z1-a test sayımları Z1-b tanımlarını belirlemez | §4.2, §4.3 | Bilgi |
| `_ek_Z1a` | 3 | α, lj, pv etiket bilgisi taşır (slack P); yakın-kopya denetimi etiketten bağımsız değildir | §4.2 | Sınır |
| `_ek_Z1a` | 4 | Denetim 5 kısmi maddeleri: 5.1d yalnız üst sınır; 5.3 IEEE39'da uygulanamaz | §4.2 | Sınır |
| `_ek_Z1a` | 5 | Bağımsız doğrulanmayan alanlar (`n_below`, `anchors_skipped_label_ne_authority`, denetim 3 toplamları, denetim 2 params, manifest params/code) | §4.2 | Sınır |
| `_ek_Z1a` | 6 | Test erişim rolleri: dışa aktarıcı structural-check, denetçi count; denetçinin günlüğe girmeyen manifest okumaları | §4.4 | Bilgi |
| `_ek_Z1a` | 7 | S-a manifest (`e3c700d2…`) koşu manifestinin `source_files`'ında yok; tasarım IEEE14'teki gibi; diskteki SHA §2 ve Sa39 kilidiyle aynı | §4.4 | Bilgi |
| `_ek_Z1a` | 8 | Denetim 5.2b `guard_found` bağımsız türetilmez; "yalnız eğitim" iddiasını 5.2a destekler (72 grup, 8.640 kayıt) | §4.2 | Sınır |
| `_ek_Z1a` | 9 | Denetim 2 p değerleri `report.json` ile `audit.json` arasında bit düzeyinde değil göreli 1e-12 toleransında eşit; eşik, n, k, `pass_` bit düzeyinde eşit | §4.2 | Bilgi |
| `_ek_Z1a` | 10 | Denetim 2 eşik yakınlığı: val'de eşiğe çok yakın bir çapa; uzlaşımlarda val k 0 ya da 1, cal k 1; sonuç hepsinde GEÇTİ; eşik değişmez | §4.2 | Sınır |
| `_ek_Z1c` | 1 | Boş `y_target` olan saldırı kayıtları bulgudur; ölçütte ele alınışı M-39 ön kaydına bırakıldı | §3.3 | Sınır |
| `_ek_Z1c` | 2 | REF `y_changed`'de dahil; kayıtlı `changed_buses` ile (a) sayısal kalıntı, (b) yapısal REF farkı ayrı satırlarda | §3.3, §5.1.9 | Sınır |
| `_ek_Z1c` | 3 | Veri kartı sayıları `audit.json`'dan; `report.json` kart dışı alanları denetçice bağımsız denetlenmez | §3.3 | Bilgi |
| `_ek_Z1c` | 4 | Denetçi manifestteki kod ve kart SHA'larını diskle karşılaştırmaz; kilit yazıcısı yapar | §9 | Bilgi |
| `_ek_Z1c` | 5 | D3 için `mask_true ⊆ mask_avail` bilinçli olarak denetlenmez | §3.3 | Sınır |
| `_ek_Z1c` | 6 | Boş `y_target` tanım kartı §3 bulgusudur: 699 kayıt, hepsi C2-V; puanlamaya girişi M-39'a bırakıldı | §3.3 | Sınır |
| `_ek_Z1c` | 7 | REF `y_changed`'de 40.005 kayıt; (a) m_b ≤ ε olan `changed_buses` barası 932.085 (bölme dökümü sayım) | §3.3, §5.1.9 | Sınır |
| `_ek_Z1c` | 8 | m_b ≤ ε kalan hedef bara: C2-R ve C2-V bölme dökümü (toplam 3.777 ve 9.963); diğer aileler 0 | §3.3 | Sınır |
| `_ek_Z1c` | 9 | ε yakınlığı (yalnız eğitim): kesin boşluk yok; ε'un 10 katı içindeki etiketler ε seçimine duyarlı; ε sabit (A-Z8) | §3.3, §5.1.9 | Sınır |
| `_ek_Z1c` | 10 | Z0 kalıntı oranı (bütün eğitim): C2-F 0,897; C2-R 0,734; C2-V 0,887; C2o 0,893; C3 0,891; D3 0,893 | §5.1.9 | Sınır |
| `_ek_Z1c` | 11 | IEEE39 klasörü, kilidi ve günlükleri git dışı; SHA'lar DURUM'da; kilit C: klonuna kopyalandı, orada klasör olmadığından `verify_lock_z1` K1'de başarısız, doğrulama E:'de | §7, §9 | Bilgi |
| `_ek_Z1b` | 1 | Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır | §4.3 | Sınır |
| `_ek_Z1b` | 2 | Kesişimlerin ve dışarıda bırakma kolunun seçimi M-39 ön kaydına bırakıldı (A-Z7) | §4.3 | Bilgi |
| `_ek_Z1b` | 3 | Uygulanabilirlik süzgecinin büyüklüğe bağlı etkisi (aile × K4 sayımları) bulgudur | §4.3 | Sınır |
| `_ek_Z1b` | 4 | Denetçi üreticinin `.py` SHA'larını doğrulamaz; bunu kilit yazıcısı ve doğrulayıcı (P-3) yapar | §9 | Bilgi |
| `_ek_Z1b` | 5 | Audit-read bağı `audit_access_log.jsonl`'ın kasıtlı düzenlenmesine karşı koruma sağlamaz; koruma gate ve DURUM SHA kaydı | §9 | Sınır |
| `_ek_Z1b` | 6 | Gate N-1: adım 1 günlüğü `pins 20` yazar ama iki `EXTRA_PINS` anahtarını (IEEE14 Z1b kilidi, özeti) yazmaz; gate ikisini diskte DURUM'la eşleştirdi; geçerliliği etkilemez | §9 | Bilgi |
| `_ek_Z1b` | 7 | Gate N-2 (eğitim bulgusu): C3 yüksek dilimde tutulma 0,765; C2-R 8.640'tan 1.978 (%22,9); D3 8.638/8.640; D1, D2 %98,1; C1, C2-F, C2-V, C2o %100 | §4.3, §5.1.3 | Sınır |
| `_ek_Z1b` | 8 | Gate N-3: üretici bölme başına iki `points.json` satırı yazar; `producer_access_log` denetimi geçti | §4.3 | Bilgi |
| `_ek_Z1b` | 9 | Gate N-4: IEEE39 OUT ve günlükleri git dışı; bağ DURUM'daki SHA'lar, bu kilit ve C: kopyası | §7 | Bilgi |
| `_ek_Z1d` | 1 | IEEE14 `features_primary` eşlemesi kimlikle değil sayı, `op_id` soneki ve sabitlikle doğrulandı; hat kimliği doğrulanmaz (IEEE14'e ilişkin madde metni) | §5.1.8 | Sınır |
| `_ek_Z1d` | 2 | `dsa_file ≥ 0` yalnız anahtarın varlığını gösterir; her dosyadaki 50 N-1 noktası G = 0; DSA kapsamı ön kayıtta G ile süzülür | §3.4 | Sınır |
| `_ek_Z1d` | 3 | Test ve kalibrasyon göstergeleri ön kayıtlı tek açılıştan (M-39) önce izlenmez | §3.4, §4.4 | Sınır |
| `_ek_Z1d` | 4 | Kilit araçları tümüyle tutarlı sahteciliği ya da düşürülmüş tek denetimi yakalamaz; savunma gate ve DURUM SHA kaydı | §9 | Sınır |
| `_ek_Z1d` | 5 | Denetçi uzantı denetimleri (`ext_noise_id_k`, `ext_parent_matches_id`, `ext_fp_topology_proxy`) kartta yok, veri örüntüsünden gelir | §3.4 | Bilgi |
| `_ek_Z1d` | 6 | Denetçi üreticinin `.py` SHA'sını diskten doğrulamaz (J7); P-3 bağını yazıcı ve doğrulayıcı kurar | §9 | Bilgi |
| `_ek_Z1d` | 7 | Kod aşamasında üç hijyen olayı; AGENTS kural 1 ihlali yok, kart §4/§7 ihlali var | §4.4 | Bilgi |
| `_ek_Z1d` | 8 | Gate notu 1: gate'in bağımsız yeniden türetmesi yalnız 72 eğitim grubunu (86.400 satır) kapsar; kalan 57.600 satır üretici ile denetçinin uyuşmasına ve sayımlara dayanır | §4.4 | Bilgi |
| `_ek_Z1d` | 9 | Gate notu 2: gate disk SHA'larını yalnız eğitim grubu ve karma dosyalarda (511 dosya) yeniden hesapladı; kalan 336 dosyanın eşleşmesi adım 1 doğrulayıcılarına dayanır | §4.4, §9 | Bilgi |
| `_ek_Z1d` | 10 | Gate notu 3: gate karma dosyalarda bütün bölmelerin izinli kimlik alanlarını belleğe aldı; yalnız eğitim konumlarını kullandı | §4.4 | Bilgi |
| `_ek_Z1d` | 11 | Gate notu 4: IEEE39 `report.json` `hygiene.reads` IEEE14'e özgü bir açıklamayı da taşır; IEEE39 eşlemesi `record_id` iledir | §3.4, §5.1.8 | Bilgi |
| `_ek_Z1d` | 12 | Gate notu 5: adım 1 günlüğü IEEE14 Z1d kilit sabitini 12 karakterlik önekle yazar; tam değer ortam değişkeniyle verildi ve DURUM'la eşleşti | §9 | Bilgi |

## 11. Kanıt sınırı

- Bu kart mevcut kilitli kanıtı özetler; yeni bulgu üretmez. Hedefler bulguya dönüştürülmemiştir.
- Sayıların kaynakları `runs/z1d_a5_taslak/kaynak_dokumu.md` içindedir (A5 commit'iyle izlenir).
- v1.0, A5-3 bağımsız olgu denetiminden ve A5-4 belge gate'inden geçmiştir.
- v1.1 (17 Kasım 2026) yalnız dağıtım ve doğrulayıcı satırlarını günceller; ayrı belge gate'inden geçmiştir (`docs/DURUM.md`).
