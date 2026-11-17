# M1-b koşu kartı — saldırı tespiti ve kanal belirleme (rehber Adım 7), IEEE14

**Durum:** v0.4 (dondurulan sürüm), 17 Kasım 2026, kök ajan. Gate turu 1 BLOCK (R-1…R-13 işlendi); turu 2 koşullu PASS (R2-1…R2-6 kök ajanca aynen işlendi). Kullanıcı kararları A-b1…A-b5 (§3.2) 17 Kasım'da verildi. `on_kayit/EK_M1b_KOSU_KARTI.md` olarak dondurulur. Kod sınaması ve kod gate'inden önce hiçbir model eğitilmez ve doğrulama bölmesinde metrik hesaplanmaz.

**Bağlayıcı üst belgeler (SHA ilk 16 hane; bu taslak yazılırken hesaplandı):**
- `MASTER_PLAN_IEEE14.md` (`d8de8c7e86c029fb`; §4 temiz tanımı, §3 satır M1-b, §6.1, §6.2 ve 17 Kasım karar bloğu). Başlık "v0.3, 2 Kasım" ve 17 Kasım ek notunu taşır; SHA dondurmadan önce yeniden hesaplanır.
- `on_kayit/M1_MODELLEME_5_9.md` (`00bb7ee1a3807170`; §0, §1, §4, §8).
- `on_kayit/EK_M1a_KOSU_KARTI.md` (`52d96aac7e674ce3`) bu kartın şablonudur.
- `on_kayit/EK_Sb_SIBER_TUREVLER.md` (`cec5d55bf66049e3`); kilit ekleri Sa (`487ddb24149c45c0`) ve Sb (`8e7eff67044cfad3`).
- Z1 katmanları: `on_kayit/Z1B_TANIM_KARTI.md` (`5427db95d04af43f`), `Z1C_TANIM_KARTI.md` (`a608efbb8cdca17a`), `Z1D_BIRLESTIRME_KARTI.md` (`4209f6c071ae59f8`); kilit ekleri Z1b (`c3d1fb5bce7071b6`), Z1c (`f220d5d98f338f36`), Z1d (`3df14f942eaaf7e6`).
- `on_kayit/Z1D_TABAN_KARTI.md` (`5a4cc30bc54a5325`): A6 taban koşusu, bu kartın keşif zemini ([E]).
- `docs/ML_EXPERIMENT_CONTRACT.md` (`988674214cdeaf2b`); `feature_schema_1.3.0.json` (`b6cc2516a744b70e`).

Çelişkide sıra: master plan → dondurulmuş M1 belgesi → bu kart. İstisna: açık kullanıcı kararı [K] üst belgedeki öneriye [Ö] üstündür (kök `AGENTS.md`, `MASTER_PLAN_IEEE14.md` §6.2). Bu kartın M1 belgesinden ayrıldığı ve açıkladığı yerler §14'tedir.

**Kanıt etiketleri:** [R] rehber, [K] karar (tarih ve kaynak), [Ö] bu kartın önerisi, [S] ölçülmüş (dosya yolu), [E] keşif (kanıt değil), [A] açık kullanıcı kararı.

**A6 sonrası beyan (Z1D taban kartı §1, plan R-9).** Bu kart, Z1-d A6 eğitim keşfinden (`runs/ieee14_baseline_v1/`; IEEE39 `runs/ieee39_baseline_v1/`; DURUM B8 ve B9) sonra yazıldı. A6 sonuçları yalnız eğitim, grup korumalı kat dışı keşiftir [E]; hipotez sınamaz. A6'dan etkilenen her tasarım seçimi aşağıda "A6 sonrası" etiketini taşır ve §1'deki tabloda toplanmıştır. A-M1-1, -8, -9 kararları da A6'dan sonra verildi (master §6.2) ve öyle anılır.

---

## 1. Soru, hipotezler ve A6 sonrası tasarım etkileri

**Soru:** SSE tabanlı özelliklerden öğrenilen bir sınıflandırıcı, klasik kötü veri tespitinin (BDD: J χ² ve en büyük |r_N|) kaçırdığı sinsi saldırıları, temiz fiziksel değişimleri saldırı saymadan yakalar mı? Yakalarsa hangi kanalların bozulduğunu BDD'den daha iyi söyler mi? [R §12, §12.1; K M1 §4.1]

Sınıflandırıcının hedefi FDIA varlığıdır `c_A`; `y*` hedef değildir [K, A-M1-1, 2 ve 17 Kasım]. Aşağıdaki karar kuralları sonuçlar görülmeden yazılmıştır; ayrıntıları §7.4–§7.6'dadır.

- **H7a (tespit) [K M1 §4.1]:** `stealth_pass = 1` olan C3 kayıtlarında dondurulmuş öğrenilmiş dedektör, doğrulama temiz yanlış alarmı %5'e sabitlendiğinde (§7.2), hem B-J hem B-LNR'den daha yüksek yakalama oranı verir (grup bootstrap). C2 ailesi ikincil sorudur. **Yanlışlanması gerçek bir olasılıktır** [M1 §4.1]. Bu kart H7a'yı bir eşleşmiş temiz katman koşuluyla güçlendirir (§7.4, §14 D9).
- **H7a koşullama notu [Ö, R-1]:** `stealth_pass = 1` katmanı BDD çıktılarıyla tanımlıdır (J < χ²(0,99) ∧ max\|r_N\| < 3). %5 temiz yanlış alarm noktasında B-LNR eşiğinin 3'ün üstünde olması beklenir (ölçülmedi) ve bu katmanda `top1 < 3` olduğundan B-LNR'nin yakalaması kurgu gereği ≈ 0 çıkar; B-J için de kısmen aynıdır. Yani "D\* BDD'yi geçti" tek başına bilgilendirici olmayan bir dedektörle de sağlanabilir. Bu yüzden H7a'ya D\*'ın aynı katmanda temiz kayıtlardaki yanlış alarmının üstüne çıkma koşulu (Δ_0) eklenir (§7.4).
- **H7b (olay ayrımı) [K M1 §4.1]:** Temiz kayıtlarda yanlış alarm oranı olay türüne göre (none / drift / loadstep / n1) farklılaşmaz; farklılaşırsa olay türü kısa yolu vardır ve raporlanır.
- **H7c (yer belirleme) [K M1 §4.1]:** Öğrenilmiş kanal skoru, `stealth_pass = 1` saldırılarında |r_N| sıralamasından (L-LNR) daha yüksek kanal F1'i verir; kesinlik ve duyarlılık ayrı raporlanır. Karar popülasyonu ve ölçüsü §7.6'da daraltılmıştır (birleşik {C2-F, C2-R, C2-V, C3} ∧ `stealth_pass = 1`; yalnız uygun WLS kanalları; §14 D10).
- **Sıfır sonuçlar eşit derecede kabul edilir:** H7a, H7b ya da H7c "geçmedi" olabilir; sonuca göre veri, tanım, eşik ya da hiperparametre değiştirilmez.
- Kesin yargı M2-c'de (kilitli test). Bu kartta hiçbir test ya da kalibrasyon kaydı açılmaz.

**A6 sonrası tasarım etkileri (hepsi [Ö], A6 sonrası):**

| # | A6 gözlemi [E] | Bu karttaki etkisi |
|---|---|---|
| O-1 | M-MASK kısayolu tamamen DoS ailelerinden; temiz+C* alt kümesinde B-J 0,595, M-LR-full 0,657, M-MLP 0,829 (DURUM B8) | Hipotezler havuzlanmış AUC'ye değil aile × `stealth_pass` katmanına bağlanır; "yalnız `mask_avail`" kolları (§6) ve temiz+C* ile DoS ayrı raporlama (§7.3) zorunludur |
| O-2 | Eşik `c_A = 0` (temiz + D1 + D2) üzerinden kurulunca temiz S-a'da gerçekleşen yanlış alarm M-LR-full %12,3, M-MLP %6,8 | Eşik kümesi `c_A = 0 ∧ dos = 0` (A-M1-8 [K, 17 Kasım]); D1/D2 yanlış alarmı ayrı katman; ikincil olarak eğitim-OOF eşiğinin doğrulamada gerçekleşen yanlış alarmı (§7.2) |
| O-5 | LR'de C = 100 ve MLP'de (128, 64) ızgara kenarı; bazı fitlerde yakınsamama | Izgaralar genişletildi, `max_iter` artırıldı, yakınsamama sayılır (§8) |
| O-6 | Topoloji katkısı ΔAUC ≈ 0,0005 | `topology_id` V-full'de kalır (A-M1-9 [K]); çıkarma ablation'ı tek ucuz koşuyla yapılır, genişletilmez |
| O-7 | L-LR makro bara AUC 0,624, L-LNR 0,505 (saldırı kümesi) | Yerelleştirmede doğrusal olmayan kanal düzeyi kollar (L-RES-GB, L-MULTI) ve L-REGION yedeği öncelenir; beklenti [E], kanıt değil |
| (süre) | IEEE14 A6 ≈ 17.903 s ≈ 5 sa, 6 yapılandırma [S, DURUM B8] | §10 bütçesi ve A-b2 seçenekleri |

## 2. Ön koşullar

| # | Ön koşul | Durum |
|---|---|---|
| P1 | S-b PASS ve kilit eki Sb (master §3 satır M1-b) | Var: `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json` (`8e7eff67…`) [S] |
| P2 | S-a kilit eki Sa | Var (`487ddb24…`) [S] |
| P3 | A8/A9 kararları (telemetri tutarlılığı T1; DoS D1–D3) | Var: Ek S-b §1 [K, 2 Kasım] |
| P4 | A-M1-1, -8, -9 | Var [K, 17 Kasım] (master §6.2) |
| P5 | Z1b/Z1c/Z1d kilitleri (katman tanımı, yerelleştirme etiketleri, birleştirme sayıları) | Var: ek kilitleri Z1b, Z1c, Z1d [S] |
| P6 | M1-a durumu | **M1-a gerçek koşusu tamamlandı** (4 Kasım; `runs/m1_dsa_v1/`; koşu gate PASS; H5 θ = 250 ms "geçti"; DURUM 4 Kasım girdisi [S]). Master M1-b için M1-a'yı ön koşul saymaz; doğrudan bağımlılık yok (M1-a dondurması için P6b). **M1-a zincir dondurması eksik görünüyor:** repoda `chain_manifest.json` bulunamadı; M1-a kartı §13 bu dosyaya "DSA bileşeni" yazılmasını öngörür. Bu kartın işi değildir; durum doğrulanmadan "M1-a dondu" denmez |
| P6b | M1-a `chain_manifest.json` yok (doğrulandı: repoda aranıp bulunamadı); M1-a kartı §13 akışı dondurmayı "M1-b'ye geçilir"den önce yazar; master ön koşul saymaz | Kullanıcıya ayrı madde [A] (A-b5) |
| P7 | Bu kartın gate PASS'i ve dondurulmuş kopyası | Bekliyor |
| P8 | §3 [A] kararları | [A] |
| P9 | Yazılım ortamı: `ip2_faz0_sse_fdia_dos/.venv-m1` (A6 §7: Python 3.12.10, numpy 2.3.5, scipy 1.17.0, scikit-learn 1.7.2). Yorumlayıcı yolu bu taslakta var olarak görüldü; sürümler yeniden doğrulanmadı | [K, 3 Kasım: `.venv-m1` kurulumu onaylandı, M1-a kartı §3]; koşu onayı ayrıdır (§12) |
| P10 | Kod sınaması §11 ve kod gate'i PASS | Bekliyor |
| P11 | Koşu onay eki (§12) ve kullanıcı koşu onayı | Bekliyor |

## 3. Kullanıcı kararları

### 3.1 Verilmiş kararlar

| # | Karar | Kaynak |
|---|---|---|
| A-M1-1 | Hedef `c_A`; D1/D2 negatif (eksik kanal örüntüsüyle), D3 pozitif; gözlemlenemeyen kayıtlar akışa girmez, oranı raporlanır | [K, 2 Kasım; teyit 17 Kasım, "Öneriler uygundur"] |
| A-M1-8 | Birincil çalışma noktası doğrulama temiz kayıtlarında %5 yanlış alarm; ikincil %1 ve %10; temiz = `c_A = 0 ∧ dos = 0`; eşik test kümesinde ayarlanmaz; D1/D2 yanlış alarmı ayrı katman | [K, 17 Kasım] |
| A-M1-9 | N-1 (G = 0) kayıtları sınıflandırıcı ve onarım eğitiminde var, `topology_id` özellik; DSA'da yok. **`topo_onehot` yalnız V-full kollarında girdidir (M1 §4.2); D\* bir V-res kolu (M-LR ya da M-GB-res) çıkarsa dondurulmuş dedektörde `topology_id` girdi değildir; bu durum dondurmadan önce kullanıcıya bildirilir** [R-5] | [K, 17 Kasım] |
| A-M1-5 | Kalibrasyon bölmesi M1'de hiç açılmaz | [K, 3 Kasım; M1-a kartı §3, M1 geneli için master §6.2] |
| A8-K2 | Telemetri T1: enjeksiyonu değişen jeneratör barasında telemetri tutarlı değişir | [K, 2 Kasım] |
| A9-K3 | D3 = tutarlı C2-F + bağımsız D1 (p = 0,10); saldırılan kanallar kayıptan muaf | [K, 2 Kasım] |
| master §6.2 eki | M1-b'ye "yalnız `mask_avail`" taban çizgisi eklenir | [K, master] |

**A-M1-7 (30 konfigürasyon × 5 tohum, kol başına eşit) M1 geneli bağlayıcıdır** [K, 3 Kasım; DURUM 261; M1-a kartı §3; master §4 "Arama bütçesi" satırı (:78)]. Master §4 "Bölme rolleri" satırı (:74) doğrulama bölmesini hiperparametre, görünüm, eşik ve γ seçimi bölmesi olarak da tanımlar. Bu kartın seçenek A'sı (eğitim CV'sinde seçim, tek tohumlu arama) bu iki hükümden ayrılır; seçenek A yalnız A-b2'de yeni bir kullanıcı kararıyla geçerli olur (§14 D1). Yerelleştirme kollarına 30 konfigürasyon uygulanışı da A-b2'dedir.

### 3.2 Kararlar A-b1…A-b5 [K, kullanıcı, 17 Kasım 2026: "Accept proposals"]

Beşinde de aşağıdaki **Öneri** seçildi: A-b1 süreç kapısı; A-b2 seçenek A (master §4 :74 [Ö] ve :78 [K, A-M1-7] hükümlerinden bu kararla ayrılır; §14 D1 artık geçerlidir); A-b3 `G1_CHANNELS` (9 kanal; değerler kod sınamasında `constants.json`'dan doğrulanır); A-b4 bu kartın §6.3 seçim ölçütleri ve K ∈ {3, 5, 8}; A-b5 M1-b bekletilmez, M1-a zincir dondurması (`chain_manifest.json`, DSA bileşeni) M1-b koşusundan önce kullanıcı kararıyla kayda geçer. Kararlar gate turu 2'den sonra, hiçbir M1-b sonucu görülmeden verildi; A6 eğitim keşfinden sonradır (Z1D taban kartı §1).

Karar öncesi seçenek tablosu (kayıt için):

| # | Soru | Öneri [Ö] ve seçenekler |
|---|---|---|
| **A-b1** | M1-b kapısı (A-M1-11 kapsamı). 3 Kasım kararı M1-a'ya aittir ("H5 geçmeli"); M1-b için karar yok | **Öneri: süreç kapısı** (M1 §4.8, master §6.2: H7a geçmese de en iyi öğrenilmiş kol ve BDD'ler dondurulur, M2'ye geçilir; çünkü M2-c C/D deneyleri bir tespitçiye ihtiyaç duyar ve H7a'nın yanlışlanması gerçek olasılıktır). Seçenek (ii): H7a'ya bağlı kapı; geçmezse M1-a §13 emsalindeki önceden kayıtlı çatal yol (dondur ve raporla; M2'ye gitmeden karar kullanıcıya). (ii) seçilirse §14 D8 sapma olur. **Bu soruyla birlikte kullanıcıya gösterilecek ayrı nokta [R-1]:** H7a'ya eklenen Δ_0 koşulu (§7.4; stealth_pass katmanının BDD çıktılarıyla tanımlı olması nedeniyle BDD'yi geçmenin tek başına yetmemesi) M1 §4.1'i güçlendirir (§14 D9) |
| **A-b2** | A-M1-7 uygulanışı ve seçim düzeni. **Seçenek A, master §4 :74 [Ö, master] ve :78 [K, A-M1-7] hükümlerini (doğrulamada seçim; 30 × 5) yeni bir kullanıcı kararıyla geçersiz kılar; karar verilmeden geçerli değildir** | **Öneri (seçenek A, §6.3):** hiperparametre ve kol seçimi eğitimde 3 katlı grup CV kat dışı skorlarıyla; her öğrenilmiş kol için 30 konfigürasyon, arama tek tohumla (20261110), seçilen konfigürasyon 5 tohumla yeniden eğitilir; yerelleştirme kolları (L-RES-GB, L-MULTI) da 30. Seçenek B: harfiyen 30 × 5 (MLP için 5 kat daha uzun). Seçenek C: M1-a gibi doğrulamada seçim (eğitim CV yok; daha ucuz, ama doğrulama hem seçimde hem eşik/rapor işinde kullanılır). LR ve GB belirlenimcidir; 5 tohum özdeş çıkar (M1-a kartı §8 tohum notu), bu yüzden A ile B yalnız MLP kollarında (M-MLP, L-MULTI) ayrışır |
| **A-b3** | L-REGION sabit bölgesi (M1 §4.4 "örneğin G1 kümesi") | **Öneri:** `constants.json` `G1_CHANNELS` = [0, 14, 28, 42, 43, 62, 63, 82, 87] (9 kanal; M1-a kartı §4.1'den, [S] değil alıntı). Seçenek: gerilim bölgesi (baralar 1–5 kanalları); sınıflandırması `constants.json`'dan doğrulanmadı |
| **A-b4** | Dedektör ve yerelleştirici seçim ölçütleri (§6.3: eğitim-OOF, `stealth_pass = 1` çekirdek aileler; makro) ile yerelleştirme kural adayları K ∈ {3, 5, 8} (M1 §4.4) | Öneri: bu kart. Ölçüt, H7a/H7c'yi nasıl etkileyeceği bilinerek sonuçtan önce sabitlenir; kullanıcı onaylar ya da değiştirir. S_det havuzlu (kayıt sayısıyla ağırlıklı) ve temiz∧sp* yanlış alarmı çıkarılmış biçimdedir (§6.3) |
| **A-b5** | M1-a `chain_manifest.json` yok; M1-a §13 dondurması (DSA bileşeni) M1-b dondurulmadan önce yapılsın mı, M1-b'den bağımsız mı yürüsün? | Öneri: M1-b'yi bekletmeden, ama zincir dondurması M1-b koşusundan önce kullanıcı kararıyla kayda geçsin (M1 §7 tamamlanma ölçütü zinciri tek `chain_manifest.json`'da ister) |

Bootstrap B = 1.000 (master §4, M1 §1.1) ve tohum 20261121 [Ö] kartta sabittir; [A] değildir.

## 4. Veri

### 4.1 Kaynaklar (yalnız okunur; SHA'lar koşu başında yeniden hesaplanır, uyuşmazlıkta hiçbir şey yazmadan durur)

- **Kayıtlar:** S-a `runs/static_a_0411896d/records_g<N>.npz`, S-b `runs/static_b_0411896d/records_g<N>.npz`; SHA'lar kilit ekleri Sa `static_a_files` ve Sb `static_b_files`'tan. `constants.json` (S-b klasörü; SHA Sb kilidinde): `group_splits`, `group_band`, `KIND`, `ATTACKABLE`, `RTU`, `GEN_TEL`, `G1_CHANNELS`, hat uçları.
- **Yerelleştirme etiketleri:** `runs/ieee14_localization_v1/labels_loc_<sa|sb>_g<N>.npz` (grup başına; 120 grup dosyası her aşama için mevcut); SHA'lar kilit eki Z1c `files`'tan. Kullanılan alanlar: `record_id`, `y_channel` (= `mask_true`; M1 §4.4 hedefi), `y_target`, `bus_label_defined`, ikincil bara düzeyi rapor için (§7.3 madde 9).
- **K4 kesim noktaları:** `runs/ieee14_strata_v1/report.json` içinden yalnız `q1`, `q2` (`float.hex`; eğitimden hesaplanmış; SHA Z1b kilidinde; rol `structural-check`), A6 §2.1 emsali.
- **Açılmayan dosyalar:** `labels.json`, `points.json` (DSA etiketleri M1-b'de gerekmez), `join_table.npz`, `strata_ids.npz`, `features_primary.npz` (hepsi karma bölmeli; A6 §2.1 ve plan R-3 emsali). Katman değerleri aşağıda kayıt alanlarından türetilir; türetilmiş sayımlar donmuş Z1b özetinin (`on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json`) yalnız eğitim ve doğrulama satırlarıyla eşitlenir (denetim §13). Özetin test/kalibrasyon satırları okunmaz.

### 4.2 Yükleme katmanı (bölme kilidi)

1. Grup → bölme `constants.json` `group_splits`'ten okunur; kayıt içindeki `split` ve ana kilidin otorite dosyalarından (`runs/full_v1/split_assignment.json`, `on_kayit/split_assignment_ext.json`; yalnız `group_id` ve `split` alanları) çapraz kontrol edilir. Uyuşmazlık durdurur (M1-a kartı §4.2 emsali).
2. Kayıt ve yerelleştirme dosyaları yalnız `split ∈ {train, val}` grupları için açılır. **Test ve kalibrasyon grup dosyaları hiç açılmaz** (A-M1-5; AGENTS kural 1). Bu kartın hazırlığında hiçbir veri dosyası açılmadı; yalnız markdown ve kilit/özet JSON'ları okundu.
3. Grup argümanı verilmezse ya da train/val dışı bir grup verilirse kod hiçbir dosya açmadan hata verir (A6 §2.1 emsali).
4. Açılan her dosya `access_log.jsonl`'a yol, SHA, rol (`stat` = model verisi; `structural-check`), bölme ve okunan üye listesiyle yazılır.
5. Kayıt dosyasından okunan alanlar (alan düzeyinde seçmeli yükleme):
   - Girdi: `z`, `sigma`, `mask_avail`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`, `topology_id` (şema 1.3.0 `allow`).
   - Hedef: `c_A`. Satır kümesi: `se_code`, `feasible` (S-b). Anahtarlar: `record_id`, `group_id`, `split`, `op_id`.
   - Raporlama katmanı (girdi değil; M1 §1.2 istisnası): `attack_family`, `access_model`, `stealth_pass`, `target_magnitude`, `dos_rate`, `rtu_lost`, `dos`.
   - Kâhin ve diğer meta alanlar (`z_clean`, `h_true`, `x_true`, `a`, `c`, `mask_true`, `mask_access`, `seed_key`, `dof`, `observable`, ...) kayıt dosyasından **okunmaz**; `mask_true` hedefi yalnız Z1c `y_channel`'ından gelir. Denetçi `y_channel`'ın kayıttaki `mask_true` ile eşitliğini `structural-check` rolüyle sınar.
6. **Kayıt kimliği eşitliği [R-11]:** her grup için satır kümesinin kaynak sıradaki `record_id` dizisi, ilgili `labels_loc` dosyasındaki `record_id` dizisiyle bit düzeyinde eşit olmalıdır (A6 emsali, Z1D taban kartı §2.1 "Yerelleştirme dosyasından okunanlar"); eşit değilse koşu hiçbir şey yazmadan durur.

### 4.3 Satır kümeleri

- **Dedektör satır kümesi (T1; Z1D taban kartı §2.2 ile aynı):** S-a'da `se_code = ok`; S-b'de `feasible = 1 ∧ se_code = ok`. Bütün olay türleri ve N-1 noktaları dahildir [K, A-M1-9]. Hedef `c_A` (temiz ve D1/D2 = 0; C1, C2-F, C2-R, C2-V, C2o, C3, D3 = 1). Kod `c_A`'nın `attack_family`'den beklenen değere eşitliğini sınar (Z1C §3 aile kuralı), ihlalde durur.
- **Beklenen sayılar** [S, `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1d.json` `counts`; yalnız train ve val satırları]: eğitim S-a 8.640 + S-b 69.157 = 77.797 satır; doğrulama S-a 2.160 + S-b 17.286 = 19.446 satır. Doğrulamada satır kümesi dışı kalan S-b: 19.440 − 17.286 = 2.154 (aritmetik). Kod bunları sınar; tutmazsa durur. Kalibrasyon ve test sayıları bu kartta kullanılmaz.
- **Doğrulama katman sayıları [R-13]** [S, `on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json`, yalnız val satırları, yalnız sayım; gate turu 1 bildirimi, bu çalışan hücreleri yeniden okumadı]: temiz kayıtlar olay türüne göre none 360, drift 360, loadstep 1.080, n1 360 (toplam 2.160 = doğrulama S-a); C3 2.102 kayıt; C2-R 67 kayıt. Sonuçları: (i) C2-R'nin birleşik karar popülasyonundaki payı küçüktür (67 kayıt); birleşik H7c ve H7a-C2 sonuçları C2-F, C2-V ve C3 ağırlıklıdır ve C2-R aile başına betimleyici okunur; (ii) olay türü karşılaştırmasında (H7b) en küçük hücreler 360 kayıttır ve 4 kopya/18 grup nedeniyle etkin örnek çok daha küçüktür. `stealth_pass = 1` alt kümelerinin boyutu bilinmiyor.
- **Dışlananlar:** `se_code ≠ ok` ve `feasible = 0` kayıtlar hiçbir modele girmez; aile × bölme başına sayıları ve oranları raporlanır (A-M1-1, M1 §4.2, §4.5 "Yakınsamayan / gözlemlenemeyen kayıt oranı").
- **Yerelleştirme satır kümesi:** dedektör satır kümesi ∩ `c_A = 1` (saldırılı kayıtlar; C1 dahil, çünkü `y_channel` bütün saldırı kayıtlarında tanımlıdır, Z1C §3). Temiz ve D1/D2 kayıtları yerelleştiricinin eğitimine girmez [Ö]; "temiz kanal zararı" bunların dedektörce işaretlenen alt kümesinde ölçülür (§7.3 madde 8).
- **Uygun kanal:** bir kanal yalnız `mask_avail = 1` ve saldırılabilir (sanal olmayan; `ATTACKABLE`) ise skorlanır; öteki 92 boyutlu skor vektöründe 0 olur ve metriklere girmez. Kod `y_channel` ⊆ uygun kanal olduğunu sınar (D3'te saldırılan kanallar kayıptan muaf: Ek S-b §5; sanal kanallar hiç maskede değil: Ek S-b §3.1); ihlalde durur.

### 4.4 Katman alanları (Z1b tanımlarından türetilir; `strata_ids.npz` açılmaz)

K1 `group_band`; K2 `topology_id` (base/n1); K3 `attack_family`; K4 `target_magnitude` + dondurulmuş eğitim tersilleri `q1`, `q2` (Z1B §3 atama kuralı); K5 `dos_rate` (D1), `len(rtu_lost)` (D2); K6 olay türü = `op_id` sonekinden (`^g(\d+)_d(\d+)$` → none, `..._(drift|loadstep|n1)(\d+)$`), `n1 ⇔ topology_id ≠ base` ön koşuluyla (A6 §5 K6 emsali). Ek katmanlar: `stealth_pass` ve G1-dokunan (`y_channel ∩ G1_CHANNELS ≠ ∅`; v1.3 §6.4 kural 2; M1 §4.5). Z1B kartı §1 doğrulama bölmesindeki alt kümeleri M1-a için seçim sonrası sayar; bu kart M1-b için de benimser [Ö]: alt kümeler **seçim sonrasıdır** ve öyle etiketlenir.

## 5. Özellikler

### 5.1 Ortak kurallar (M1 §1.2, §1.5; Z1D taban kartı §3)

- İzin listesi şema 1.3.0 `allow`; `forbid` listesindeki hiçbir alan girdi olamaz. Özellik kurucu yalnız izinli üyeleri ve `constants.json` sabitlerini alır; hedef, anahtar, satır kümesi ve raporlama alanları kurucuya verilmez (A6 §3 sınaması: bu alanlar karıştırıldığında özellik matrisleri bit düzeyinde değişmez).
- **DoS/eksik kanal kuralı (tek, bütün kollarda aynı) [K M1 §1.5; A6 §3]:** `mask_avail = 0` WLS kanalında `z_i := h_i(x̂)`, `r_i := 0`, `r_N,i := 0`; eksik telemetri kanalında ölçeklemeden sonra z = 0; `mask_avail` özellik olarak eklenir; GBDT'nin yerleşik NaN yolu kapalıdır; kuraldan sonra NaN ya da ±inf kalırsa durur. h, `generator/audit_static.py` `hx(xs, u, C)`'dir (A6 §3; `gen_core.py` ANDES'i yüklediği için kullanılmaz).
- `se_code ≠ ok` kayıtlar hiçbir modele girmez.
- Ölçekleme (LR ve MLP için StandardScaler) yalnız ilgili eğitim kısmında uydurulur; ağaçlarda yok.
- `kappa_id` ve `channel_meta` girdi değildir (A6 §3); `kappa_id` sabit olduğundan model kartına yazılır.
- r ve r_N yalnız 82 WLS kanalında tanımlıdır; 10 telemetri kanalının (z[82..91]) artığı yoktur (A6 §3 `M_WLS` ve "eksik telemetri" ifadelerinden çıkarıldı; kayıt dosyasında r uzunluğu bu taslakta doğrulanmadı, §15).

### 5.2 Dedektör görünümleri (M1 §4.2; A6 görünümleriyle hizalı, A6 sonrası genişletilmiş)

| Görünüm | İçerik |
|---|---|
| V-mask | `mask_avail` (kanal başına), `mask_frac` (yalnız kısa yol denetimi) |
| V-res | `r_N` (sanal kanallar sıfır), `abs_rN`, `top1`, `top2`, `kind_max_k` (V, P, Q, Pf, Qf grupları), `logJ = log1p(J)`, `J` sanal kanallar hariç (`log1p`; yalnız sanal olmayan, kullanılabilir WLS kanallarının (r/σ)² toplamı; izinli `r`, `sigma`), `iters`, `mask_avail` |
| V-full | V-res + `z/σ` + `h(x̂)/σ` (eksik kural sonrası) + kanonik x̂ (`generator/export_graph.py` `canon_xhat`) + telemetri–enjeksiyon farkları (bara 1 ve 8; P ve Q; `\|h_inj(x̂) − z_tel\|/σ`; telemetri kanalı eksikse 0) + `topo_onehot` |
| V-z | yalnız `z/σ` (artıksız; mantıksız hedef kısa yolunun C3'te kapanıp kapanmadığı için M1 §4.2) |

Özellik kurucusunun A6'dan (`generator/baseline_z1.py`) yeniden kullanımı kod gate'ine bağlıdır; A6 kodu değiştirilmez. API'si bu taslakta okunmadı (§15). Telemetri farklarının bara/kanal eşlemesi `constants.json` `GEN_TEL` ve `channel_meta`'dan alınır; eşleme gate'li kodda doğrulanır. A8 T1 tutarlılığı nedeniyle sinsi saldırıda telemetri farklarının bilgi taşıması beklenmez, yalnız C1'de beklenir [M1 §4.2 B-TEL notu; E].

### 5.3 Kanal düzeyi özellikler (yerelleştirme; M1 §4.4, [Ö])

Uygun her kanal i için bir satır: `abs_rN_i` ve `r_i/σ_i` (yalnız WLS; telemetri için 0 ve `is_tel = 1`); kanal türü tek-sıcak (V, P, Q, Pf, Qf, tel-P, tel-Q); kaydın içindeki |r_N| sırası ve en büyük |r_N|'ye oranı (WLS); kanalın bağlı olduğu bara(lar)ın (A6 §4.1 L-LNR eşlemesi B(i)) en büyük |r_N|'si ve komşu baralarının ortalaması (komşuluk `constants.json` hat uçlarından); kayıt bağlamı (`top1`, `top2`, `logJ`, `mask_frac`, eksik kanal sayısı, `topo_n1`); telemetri kanalları için bara 1 ve 8 farkları (§5.2). L-MULTI girdisi V-full'dür, çıktısı 92 boyutludur.

## 6. Kollar

### 6.1 Dedektör (M1 §4.2 + master §6.2 eki + A6 sonrası)

| Kol | Tanım | Rol |
|---|---|---|
| B-J | Skor = `numpy.minimum(-chi2.logsf(J, dof), 700.0)`, `dof` = kullanılabilir WLS kanal sayısı − 27 (A6 §4.1); α doğrulama temiz kayıtlarında %5 yanlış alarm verecek biçimde, yani eşik §7.2'deki ampirik kuraldır. Kuramsal χ² eşiği ve oranları bilgi olarak raporlanır | **Zorunlu BDD** [R §9, §11] |
| B-LNR | Skor = `top1` (en büyük \|r_N\|); eşik aynı kural (v1.3'teki `r_N > 3` yalnız kalite işareti) | **Zorunlu BDD** |
| B-TEL | Skor = bara 1 ve 8 telemetri–enjeksiyon tutarsızlığının en büyüğü (§5.2) | Fiziksel taban çizgisi; A8 T1 nedeniyle sinsi ailelerde bilgi taşımaz |
| B-MASKCNT | Skor = eksik kanal sayısı (`1 − mask_frac`) | Kısa yol taban çizgisi, parametresiz |
| M-MASK-LR | L2 LR, V-mask | **"Yalnız `mask_avail`" kolu** [master §6.2] |
| M-MASK-GB | HGB, V-mask | Esnek kısa yol kolu (A6 sonrası: O-1; M-MASK'ın LR olması etkileşimleri yakalamaz) |
| M-LR | L2 LR, V-res | Aday |
| M-GB-res | HGB, V-res | Aday |
| M-GB-full | HGB, V-full | Aday |
| M-MLP | MLP, V-full | Aday |
| M-GB-z | HGB, V-z | Yalnız tanısal, aday değil (M1 §4.2; arm ataması [Ö]) |
| K-SHUF | M-GB-full, eğitimde `c_A` grup içi karıştırılmış (`numpy.random.default_rng(20261115)`; eğitim grupları artan `group_id` sırasında, her grubun T1 `c_A` dizisine bir `rng.permutation`; A6 §4.5 madde 7 emsali); sabit konfigürasyon (M-GB-full'ün seçilen konfigürasyonu), tek eğitim | Sızıntı alarmı. **Değerlendirme popülasyonu:** doğrulama, temiz ∪ {C1, C2-F, C2-R, C2-V, C2o, C3} (DoS hariç), ROC-AUC, gerçek `c_A`'ya göre. Beklenti ≈ 0,5; **> 0,55 ise koşu tamamlanır, sonuç bayraklanır ve kullanıcı karar verene kadar H7 iddiası yapılmaz** [Ö; A6 §4.1 eşiği] |

**Aday küme:** {M-LR, M-GB-res, M-GB-full, M-MLP}. Taban çizgileri, M-MASK kolları, M-GB-z ve K-SHUF aday değildir.

**Ablation'lar** (yalnız tanısal, M-GB-full'ün seçilen konfigürasyonuyla sabit, yeni arama yok [Ö]): V-res'ten J çıkarılması; J'nin sanal dahil ve hariç biçimlerinin ayrı ayrı; telemetri farklarının çıkarılması; `topology_id`'nin çıkarılması (A6 O-6'ya göre etkisi beklenmez, M1 §4.2 gereği yine koşulur). M1-a ablation'ı aynı 30 konfigürasyonu kullanmıştı; burada seçilen konfigürasyonun sabit tutulması ana kolu hafifçe kayırır ve raporda yazılır.

**Aile bazında eğitim kuralı [K M1 §4.2]:** tek dedektör C1 + C2-F + C2-R + C2-V + C2o + C3 + D3 (pozitif) ve temiz + D1 + D2 (negatif) birleşimiyle eğitilir. C2o eğitimde bulunur, ayrı raporlanır (gerçekçi iddialar C2/C3 üzerinden). Sınıf ağırlığı: bütün öğrenilmiş dedektör kollarında `class_weight = 'balanced'` (M1 §4.7), metrikler ağırlıksız. MLP'de aynı ağırlıklar `partial_fit(..., sample_weight=...)` ile verilir (§8 erken durdurma protokolü).

### 6.2 Yerelleştirici (M1 §4.4)

| Kol | Tanım | Rol |
|---|---|---|
| L-LNR | Kanal skoru = `abs_rN_i` (WLS); telemetri kanallarının skoru 0'dır (artık yok), dolayısıyla L-LNR telemetri kanalı seçemez; WLS ve telemetri duyarlılığı ayrı raporlanır | **Taban çizgisi** |
| L-RES-GB | Kanal düzeyi ikili HGB (§5.3 özellikleri), hedef `y_channel_i`; ağırlıksız | Öğrenilmiş aday |
| L-MULTI | Çok etiketli MLP (92 çıkış; yalnız uygun kanal skorları kullanılır), hedef `y_channel`; ağırlıksız (sklearn çok çıkışta sınıf ağırlığı vermez) | Öğrenilmiş aday, ikincil |
| L-REGION | Sabit kanal kümesi (öneri: `G1_CHANNELS`, A-b3); `mask_rep` ≡ bölge ∩ uygun kanallar; eşik yok | Tanısal yedek [R §12.1] |
| L-PRIOR | Kanal skoru = eğitim saldırılı kayıtlarında o kanalın `y_channel` sıklığı (sıklık, yerelleştirme eğitim satır kümesinde (bütün `c_A = 1` aileleri; L-SHUF/L-RES-GB ile aynı küme), kanal uygun olduğu kayıtlar üzerinden); parametresiz; karar kuralı ve (c_L, kural) seçimi L-LNR ile aynı | Betimleyici, H7c'ye girmez; ΔF1(L\* − L-PRIOR) raporlanır [R-3] |
| L-SHUF | L-RES-GB, eğitimde saldırılı kayıtların `y_channel` vektörleri grup içinde kayıtlar arasında karıştırılmış (`numpy.random.default_rng(20261116)`; eğitim grupları artan `group_id` sırasında, her gruba bir `rng.permutation`); sabit konfigürasyon, tek eğitim | Sızıntı alarmı. Beklenti ≈ L-PRIOR (karıştırma kanal önselini korur); **L-SHUF kanal PR-AUC − L-PRIOR kanal PR-AUC > 0,05 ise bulgu** (PR-AUC popülasyonu H7c karar popülasyonu, uygun WLS kanalları) (bayraklanır, durdurmaz) [Ö] |

Üç maske ayrı tutulur: `mask_access` (okunmaz), `mask_true` (yalnız hedef ve ölçüm), `mask_rep` (karar) [R §12.1]. Karar kuralı adayları: **R0:** `s_i ≥ c_L`; **R_K:** `s_i ≥ c_L` ve en çok K kanal (K ∈ {3, 5, 8}, M1 §4.4).

### 6.3 Seçim ve ölçüm ayrımı (açık beyan)

1. **Hiperparametre ve kol seçimi doğrulamayla yapılmaz.** Seçenek A'da (A-b2 önerisi): eğitim grupları üzerinde `StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=20261111)`, grup = `group_id`, katman = `group_band` (A6 §4.2 iç kat emsali; M1 §1.1'in `GroupKFold`'undan küçük bir sapma, §14 D6). Her konfigürasyon her katta eğitilir; kat dışı (OOF) skorlar toplanır.
2. **Dedektör seçim ölçütü (S_det) [Ö, A-b4; R-1, R-13]:** her katta, o katın temiz (`c_A = 0 ∧ dos = 0`) OOF skorlarının 0,95 niceliğinden (`numpy.quantile`, `method='higher'`) eşik kurulur. S_det(kat) = yakalama(çekirdek aileler {C2-F, C2-R, C2-V, C3} ∧ `stealth_pass = 1`, **kayıt sayısıyla havuzlanmış**) − YA(temiz ∧ sp\* = 1), aynı eşikle; sp\* = 1[J < `chi2.ppf(0,99, dof)` ∧ `top1` < 3] izinli alanlardan hesaplanan, yalnız değerlendirme/seçim katmanı olan işarettir. S_det = 3 katın ortalaması. **Karar için havuzlama (kayıt sayısıyla ağırlık) kullanılır:** aile-makro ortalama yalnız betimleyici rapordur (neden: C2-R küçük bir ailedir — doğrulamada 67 kayıt, eğitimde oransal olarak benzer; makro ortalama küçük aileye orantısız ağırlık verirdi; hedef katman H7a'da C3'tür ve H7a'nın Δ_0 koşuluyla hizalıdır). Eğitim OOF'unda hesaplanır, doğrulama kullanılmaz. Kümesi boş kat/hücre atlanır ve sayılır. **Eşitlik kuralları (sabit):** (a) konfigürasyonlar arasında sırasıyla daha yüksek OOF ROC-AUC (temiz ∪ çekirdek saldırılar), sonra sözlüksel olarak daha basit: LR için küçük C; GB için küçük `max_depth`, sonra küçük `max_iter`, sonra küçük `max_leaf_nodes`; MLP için daha az toplam gizli birim, sonra büyük `alpha`; (b) kollar arasında M-LR < M-GB-res < M-GB-full < M-MLP sırası (önce basit olan); (c) son olarak küçük `hp_space` indeksi. Her kolun en iyi konfigürasyonu, sonra adaylar arasında en iyi kol aynı ölçütle seçilir. **Dondurulan dedektör D\*** seçilen kol ve konfigürasyonun 20261110 tohumlu, bütün eğitimde eğitilmiş modelidir; tohum ortalamalı sonuçlar ikincildir (M1-a kartı §6 madde 4 emsali).
3. **Yerelleştirici seçim ölçütü (S_loc) [Ö, A-b4]:** OOF kanal düzeyi PR-AUC (`average_precision_score`; yalnız uygun WLS kanalları; çekirdek aileler birleşik ve `stealth_pass = 1`; havuzlu, aile başına değerler betimleyici; H7c karar ölçüsüyle aynı küme, R-2); eşitlikte daha basit (L-RES-GB < L-MULTI; konfigürasyonda S_det ile aynı sözlüksel kural). Adaylar {L-RES-GB, L-MULTI}; seçilen **L\***. L-LNR, L-PRIOR, L-REGION ve L-SHUF aday değildir.
4. Doğrulama bölmesi yalnız şu üç iş için kullanılır [K, A-M1-8; M1 §4.4]: (i) çalışma noktası eşikleri (§7.2); (ii) c_L ve K seçimi (§7.6); (iii) tek rapor. Bu yüzden: temiz doğrulamada yanlış alarm, eşiğin kurulduğu aynı kümede kurgu gereği ≈ nominaldir; temiz alt katmanlar (olay türü) bu kümenin parçalarıdır ve kısmen iyimserdir; yakalama oranları doğrulama saldırı kayıtlarında ölçülür ve bunlar eşik kurmada kullanılmaz. Eşik belirsizliği bootstrap içinde yeniden kurularak aralığa girer (§7.7).
5. **Dürüst yanlış alarm kontrolü [Ö]:** eğitim-OOF temiz skorlarının 0,95 niceliğiyle kurulan eşiğin doğrulama temiz kayıtlarında *gerçekleşen* yanlış alarmı bütün kollar için ikincil yazılır (A6 O-2'nin doğrulamadaki karşılığı; dondurulmuş model bütün eğitimde eğitildiğinden skor ölçeği kat modellerinden kayabilir, M1-a N13).
6. Seçenek B ve C'de (A-b2) bu madde buna göre değişir; kart yeniden onaylanır.

## 7. Değerlendirme (yalnız doğrulama bölmesi)

### 7.1 Karar birimi

Birincil birim kayıttır (tek gürültü kopyası; çevrimiçi tespit tek anlık görüntü kullanır). Dört kopya bağımsız değildir: aralıklar grup bootstrap ile verilir. Dört kopyanın ortalaması (nokta düzeyi) ve kopya tutarsızlığı ikincil rapordur (M1-a kartı §7.1 emsali).

### 7.2 Çalışma noktaları (A-M1-8)

- Her kol için `thr_p` = doğrulama temiz kayıtların (S-a, `c_A = 0 ∧ dos = 0`, `se_code = ok`) skorlarının `1 − p` niceliği (`numpy.quantile`, `method='higher'`); karar `skor ≥ thr_p`. p ∈ {0,05 (birincil), 0,01, 0,10}. Doğrulamada S-a satırı ≤ 2.160 olduğundan %1 noktası yaklaşık 21 yanlış alarma dayanır; gürültülüdür ve öyle yazılır.
- **Dejenere kollar [R-9]:** temiz S-a kayıtlarında maske tamdır (`mask_avail` hep 1), bu yüzden V-mask girdili kollar (M-MASK-LR, M-MASK-GB) ve B-MASKCNT'nin temiz skorları bağlıdır (sabit); %5/%1/%10 eşiği dejeneredir. Bu kollar için gerçekleşen yanlış alarm "dejenere" etiketiyle yazılır ve yalnız AUC ile karşılaştırılır (§7.3 madde 3); yakalama oranı bu kollarda hipotez ölçütü değildir.
- **Yakalama oranı** = katmandaki saldırı kayıtlarından `skor ≥ thr_p` olanların payı. Gerçekleşen temiz yanlış alarm her zaman yazılır; B-J'de eşik 700,0'a eşitse hücre "tanımsız" yazılır (A6 §4.1 emsali).
- **D1/D2 yanlış alarmı** ayrı katman (D1 `dos_rate` ve D2 `len(rtu_lost)` düzeylerine göre) [K, A-M1-8]; eşik kümesine girmez.
- Eşikler hiçbir test ya da kalibrasyon kaydıyla ayarlanmaz.

### 7.3 Raporlama (sonuçtan önce sabit)

1. **Birincil tablo:** aile (K3: C1, C2-F, C2-R, C2-V, C2o, C3) × `stealth_pass` {0, 1} için her kolun yakalama oranı (%5), n kayıt ve n grup. `access_model` alanı K3 ile tutarlılık için denetlenir (C2-F/C2-R/C2-V erişim modelleridir); tutarsızsa ikisi de yazılır.
2. **Tek yönlü katmanlar** (çekirdek aileler {C2-F, C2-R, C2-V, C3}, her biri ayrı): K1, K2, K4 (düşük/orta/yüksek), K6, G1-dokunan/dokunmayan. M1 §4.5 "‖a/σ‖ ondalık dilimleri" yerine `target_magnitude` ondalık dilimleri (eğitim saldırı kayıtlarından kesim noktaları; `a` kâhin alanı açılmaz; §14 D2). Hücre, doğrulamadan ≥ 3 grup içermiyorsa "yetersiz" yazılır [Ö].
3. **Temiz+C* ve DoS ayrı** [A6 O-1]: (i) "temiz+C*" = temiz ∪ {C1, C2-F, C2-R, C2-V, C2o, C3}: ROC-AUC, PR-AUC, her aile için. (ii) DoS: D1/D2 yanlış alarm (negatif), D3 yakalama; D3'ün karşılaştırma ailesi C2-F'tir (D3 = C2-F + D1, p = 0,10); {D1, D2 negatif, D3 pozitif} popülasyonunda dedektör ve M-MASK-LR/GB ROC-AUC'leri yan yana. Havuzlanmış AUC hiçbir hipotezin ölçütü değildir; yalnız raporlanır, "DoS kısa yolundan geliyor olabilir" uyarısıyla.
4. **C1 doğrulaması [M1 §4.5; R-9]:** kol D\*, popülasyon doğrulama temiz (`c_A = 0 ∧ dos = 0`) ∪ C1; ROC-AUC ≥ 0,95 beklenir (keşifte ≈ 1,00 [E]); altındaysa rapor "veri ya da kod hatası aranıyor" yazar (bayrak, durdurma değil; koşu tamamlanır, kullanıcı karar verene kadar H7 iddiası yapılmaz) ve hiçbir hiperparametre, eşik ya da tanım değiştirilmez.
5. **Yakınsama/gözlemlenemezlik:** `se_code ≠ ok` ve `feasible = 0` oranları aile × bölme (zorunlu rapor).
6. **Ablation tablosu, eşik duyarlılık eğrileri (yakalama ve yanlış alarm; %1–%20 aralığı, 20 nokta), PR-AUC ve prevalans.** `p_A` kalibre değildir (sınıf ağırlığı, M1 §4.3); Brier/ECE raporlanmaz.
7. **Kısa yol denetimi (kural yok, rapor):** D\*'ın çekirdek ailelerdeki yakalamasının M-GB-z ve M-GB-res ile karşılaştırması.
8. **Yerelleştirme raporu:** kanal kesinliği, duyarlılığı, F1; temiz kanalın yanlış seçilme oranı (FP / uygun saldırısız kanal); kaçırılan saldırılı kanal oranı ve kalan etki; WLS ve telemetri duyarlılığı ayrı; G1-dokunan katmanı; iki protokol: **birincil** dedektörden bağımsız (doğrulama `c_A = 1` kayıtları), **zincir** (yalnız D\*'ın %5 noktasında işaretlediği kayıtlar; M1-c'nin göreceği dağılım). **Temiz kanal zararı:** D\* tarafından işaretlenen temiz ve D1/D2 kayıtlarında seçilen kanal sayısı ve boş olmayan maske oranı.
9. **İkincil bara düzeyi (A6 T2 ile karşılaştırma için):** kanal skorlarının bara başına en büyüğü ve Z1c `y_target` ile top-1/top-3 isabeti; yalnız `bus_label_defined = true` kayıtlar; boş `y_target` kayıtları kayıt düzeyi ölçüden çıkarılır ve sayılır. Karar kuralı yoktur.
10. Doğrulama alt kümeleri **seçim sonrasıdır** (Z1B §1 M1-a için; bu kart M1-b için de benimser [Ö]); M2-c ön kaydı kesişimleri kendi içinde tanımlar.

### 7.4 H7a karar kuralı (sonuçtan önce)

- Popülasyon: doğrulama, aile C3, `stealth_pass = 1`, `feasible = 1`, `se_code = ok`.
- Δ_J = yakalama(D\*) − yakalama(B-J); Δ_LNR = yakalama(D\*) − yakalama(B-LNR); hepsi %5 noktasında, §7.7 grup bootstrap'ıyla (üç kol aynı örneklemde eşli).
- Eşleşmiş temiz katman: doğrulama temiz kayıtlarında sp\* = 1[J < chi2.ppf(0,99, dof) ∧ top1 < 3] (izinli alanlardan; yalnız değerlendirme katmanı). Δ_0 = yakalama(D\*; C3 ∧ stealth_pass=1) − YA(D\*; temiz ∧ sp\*=1), aynı eşik ve bootstrap örnekleminde. **Geçti:** Δ_J, Δ_LNR ve Δ_0 alt uçları birlikte > 0. Δ_0 alt ucu ≤ 0 ise "D\* bu katmanda şans tabanından ayrışmadı". Δ_0 B-J/B-LNR için de raporlanır. [R-1; §14 D9]
- **Geçmedi:** aksi. Rapor ayrı nedenleri yazar ("Δ_J alt ucu ≤ 0", "Δ_LNR alt ucu ≤ 0", "Δ_0 alt ucu ≤ 0"; nokta değeri ≤ 0 ise ayrıca "D\* BDD'den yüksek değil").
- **Tanımsız [R-9]:** popülasyonda pozitif kayıt yoksa; B-J'nin %5 noktadaki nokta eşiği 700,0'a eşitse; ya da bootstrap örneklerinin > %5'inde herhangi bir Δ tanımsızsa. Bootstrap'ta tanımsız örnekler çıkarılır ve sayısı yazılır; bir örneklemde B-J eşiği 700,0'a eşitse o örnek B-J için tanımsız sayılır.
- Eşdeğerlik ya da etki payı tanımlanmaz (M1-a §7.4 emsali); pratik anlamlılık rapor metninde değerlendirilir.
- İkincil, kapıya girmez: aynı analiz C2-F, C2-R, C2-V (her biri ve birleşik) ve C2o için; BDD'lerin bu katmandaki ROC-AUC'sinin ≈ 0,50 olup olmadığı (M1 §4.1; keşif [E]).
- Çoklu karşılaştırma düzeltmesi yoktur: birincil sınama tek (C3); gerisi betimleyicidir. Düzeltme M2-c ön kaydının işidir (master §6.3).

### 7.5 H7b karar kuralı

- Popülasyon: doğrulama temiz kayıtlar (`c_A = 0 ∧ dos = 0`); olay türleri E = {none, drift, loadstep, n1} (K6).
- D\*'ın %5 noktasında olay türü başına yanlış alarm FA_e; 6 çiftin her biri için FA_e − FA_e' bootstrap aralığı (§7.7; eşik her örneklemde yeniden kurulur). **Karar Bonferroni ile: her çift için %99,17 (1 − 0,05/6) aralık (yüzdelikler [0,417; 99,583]); %95 aralıklar yalnız rapor.** [R-4]
- **H7b geçti (olay türü kısa yolu bulunmadı):** 6 Bonferroni aralığının hepsi 0'ı içerir. **Geçmedi:** en az bir Bonferroni aralığı 0'ı dışlar; çift ve yön yazılır ve "olay türü kısa yolu uyarısı" verilir [M1 §4.5]. **Tanımsız [R-9]:** bir olay türünde temiz doğrulama kaydı yoksa ya da bootstrap örneklerinin > %5'i tanımsızsa.
- Uyarılar: "farklılaşmadı", "eşit" demek değildir; doğrulamada 18 grup ve küçük olay alt kümeleri düşük güç verir; aralık genişlikleri ve n yazılır. Aynı tablo referans için B-J ve B-LNR'de de verilir (olay türü farkının dedektör mü fizik mi kaynaklı olduğu için). Eşit-risk payı M1'de tanımlanmaz.

### 7.6 H7c karar kuralı ve c_L, K seçimi

- **c_L ve K seçimi (doğrulama, M1 §4.4) [R-2, R-10]:** her kol (L-LNR, L-PRIOR, L\*, L-MULTI) için kural ∈ {R0, R_3, R_5, R_8} ve c_L, doğrulama seçim havuzunda (`c_A = 1`, aileler {C2-F, C2-R, C2-V, C3}, `stealth_pass` herhangi; yalnız uygun WLS kanalları) mikro kanal F1'ini en büyük yapan çifttir. **c_L ızgarası bir kez, tam doğrulama seçim havuzundaki uygun WLS kanal skorlarının 2.000 eşit aralıklı niceliğinden sabitlenir; bootstrap örneklemlerinde ızgara değişmez, yalnız (kural, c_L) seçimi yeniden yapılır** [Ö]. L-REGION'da seçim yoktur.
- **Operasyonel `mask_rep` (M1-c'ye aktarılan; zincir protokolü ve temiz kanal zararı):** seçilen (kural, c_L) WLS kanallarına uygulanır; telemetri kanallarında aynı c_L ile `s_i ≥ c_L` uygulanır ve R_K'nin K sınırı yalnız WLS kanallarını sayar. L-LNR telemetri seçmez (skor 0). §7.3 madde 8'deki telemetri ölçüleri bu tanımla, betimleyici. [gate turu 2, R2-1]
- **Mikro** kanal ölçüleri: katmandaki bütün kayıtlar ve uygun kanallar üzerinde TP, FP, FN toplanır; kesinlik = TP/(TP+FP), duyarlılık = TP/(TP+FN), F1.
- **Karar popülasyonu:** {C2-F, C2-R, C2-V, C3} birleşik ∧ stealth_pass=1; aile başına betimleyici. Karar ölçüsü yalnız uygun WLS kanallarında mikro F1; c_L/kural seçimi de bu kümede. Telemetri kanalları L\* için ayrı, betimleyici. Karar popülasyonu seçim havuzunun alt kümesidir (iki taraf için aynı iyimserlik; yazılır). C2-R doğrulamada 67 kayıttır; birleşik sonuç C2-R'den az etkilenir (§4.3). [R-2, R-13; §14 D10]
- **Geçti:** ΔF1 = F1(L\*) − F1(L-LNR) %95 aralığının alt ucu > 0. **Güçlü geçti:** ayrıca Δkesinlik ve Δduyarlılık alt uçları > 0. **Geçmedi:** ΔF1 alt ucu ≤ 0; nedeni (kesinlik/duyarlılık yönü) yazılır. **Tanımsız [R-9]:** karar popülasyonunda saldırılı WLS kanalı yoksa ya da bootstrap örneklerinin > %5'i tanımsızsa.
- Eşleşmiş ikincil karşılaştırma: aynı K'de (3, 5, 8) kesinlik@K ve duyarlılık@K; kapıya girmez. ΔF1(L\* − L-PRIOR) raporlanır (kapıya girmez).
- L-REGION, L-MULTI, L-PRIOR betimleyicidir (hipotez kuralı yok).

### 7.7 Bootstrap

Doğrulama grupları α bandına (`group_band` ∈ {0, 1, 2}) göre katmanlanır; her bantta kendi grupları içinden yerine koyarak çekilir; **B = 1.000, tohum 20261121** [Ö]. Her örneklemde bütün kollar aynı gruplar üzerinde eşli hesaplanır; **eşikler `thr_p` ve (c_L, kural) seçimi her örneklemde yeniden yapılır; c_L ızgarası sabittir (§7.6)** (A-M1-8 eşiği doğrulama temiz kayıtlarında kurar; eşik belirsizliği aralığa girer; modeller sabit). Gerçeklemek için grup düzeyi yeterli istatistik (grup × eşik-ızgarası TP/FP/FN sayıları) yeterlidir. Aralık `numpy.percentile(·, [2.5, 97.5])`; tanımsız örneklemler çıkarılır ve sayısı yazılır. Bu M1-a'daki "eşik sabit" kuralından farklıdır çünkü eşik doğrulamada kurulur (§14 D3). Aralıklar iyimserdir: seçim ve eşik doğrulamada yapıldı (§6.3 madde 4); kesin yargı M2-c'dedir.

## 8. Hiperparametre uzayı (M1-a kartı §8 şablonu; A6 sonrası genişletilmiş)

Konfigürasyonlar koşudan önce çekilir ve `hp_space.json`'a yazılır: `numpy.random.default_rng(SeedSequence([20261117, k]))`, k = 1 (LR), 2 (GB), 3 (MLP), 4 (L-RES-GB), 5 (L-MULTI); aileler ve görünümler aynı k'yı paylaşır (M-LR ve M-MASK-LR k = 1; M-GB-res/full/z ve M-MASK-GB k = 2; böylece görünümler aynı 30 konfigürasyonla karşılaştırılır); 30 çekiliş, tablodaki sırayla.

| Kol | Parametre | Dağılım / sabit |
|---|---|---|
| LR (M-LR, M-MASK-LR) | `C` | log-düzgün [1e-3, 1e4] (A6 sonrası: O-5, ızgara kenarı C = 100) |
| | sabit | `penalty='l2'`, `solver='lbfgs'`, `max_iter=5000`, `tol=1e-6` (A6 sonrası: yakınsamama), `class_weight='balanced'` |
| GB (M-GB-*, M-MASK-GB) | `max_depth` | düzgün {3, 4, 6, 8} |
| | `max_iter` | düzgün tam sayı [100, 600] |
| | `learning_rate` | log-düzgün [0,02; 0,3] |
| | `min_samples_leaf` | düzgün {20, 50, 100, 200} |
| | `max_leaf_nodes` | düzgün {15, 31, 63} |
| | `l2_regularization` | log-düzgün [1e-4, 1] |
| | sabit | `max_bins=255`, `early_stopping=False`, `loss='log_loss'`, `class_weight='balanced'` |
| MLP (M-MLP) | katman sayısı | düzgün {1, 2} |
| | katman başına birim | her katman için düzgün {64, 128, 256} (A6 sonrası: O-5, (128, 64) kenarı) |
| | `alpha` | log-düzgün [1e-5, 1e-1] |
| | `learning_rate_init` | log-düzgün [1e-4, 1e-2] |
| | sabit | `activation='relu'`, `solver='adam'`, `batch_size=256`, sklearn'ün kendi `early_stopping`'i kapalı (grup korumalı değildir); erken durdurma aşağıdaki M1-a protokolüdür; `random_state` = eğitim tohumu; sınıf ağırlığı `partial_fit(..., sample_weight)` ile |
| L-RES-GB | GB ile aynı, `min_samples_leaf` ∈ {50, 200, 1000}, `class_weight=None` | kanal satırı sayısı büyüktür (süre riski §10; arama için negatif alt örnekleme §10) |
| L-MULTI | MLP ile aynı, çıkış 92, `class_weight` yok | |

- **MLP erken durdurma (M1-a kartı §8 protokolü; M1-a precedent seçildi) [R-7]:** eğitim kısmı (CV'de o katın eğitim kısmı; son uydurmada bütün eğitim) `GroupShuffleSplit(test_size=0.1, random_state=eğitim tohumu)` ile `group_id` üzerinden iç-eğitim / iç-durdurma diye ayrılır; `partial_fit` ile devir devir eğitilir (ilk çağrıda `classes=[0, 1]`; sınıf ağırlıkları `sample_weight` ile; scikit-learn 1.7.2 `partial_fit(X, y, sample_weight=None, classes=None)` imzası gate turu 1 bulgusudur, kod sınamasında yeniden doğrulanır); her devirden sonra iç-durdurma kümesinin sınıf-ağırlıklı log-kaybı ölçülür; en çok 300 devir; 20 devir boyunca mutlak 1e-4'ten fazla iyileşme yoksa durulur; en iyi devrin ağırlıkları geri yüklenir. Son MLP yalnız iç-eğitim kısmıyla (≈ %90) eğitilmiştir ve model kartına yazılır. 300 devirde durup yakınsamayan fitler sayılır ve raporlanır (A6 O-5). L-MULTI aynı protokolü ağırlıksız kullanır (iç ayrım saldırılı kayıtlar üzerinde). Doğrulama bölmesi erken durdurmada kullanılmaz.
- **Tohum notu:** LR ve (alt örnekleme ve erken durdurma kapalı) HGB belirlenimcidir; 5 tohum özdeş çıkar ve sınanır (seçilen konfigürasyonda); tohum ortalaması yalnız MLP kollarında (M-MLP, L-MULTI) anlamlıdır. Arama tohumu 20261110; seçilen konfigürasyon {20261110…14} ile yeniden eğitilir (A-b2 seçenek A).
- Kayıt kuralı: her deneme `hp_trials.jsonl`'a (kol, görünüm, konfigürasyon, tohum, kat, OOF metrikleri, yakınsama durumu) yazılır; yalnız en iyisi saklanmaz (M1 §1.4).

## 9. Çıktılar (`runs/m1_clf_v1/`)

`manifest.json` (kart, kod, veri, ortam SHA'ları; tohumlar), `access_log.jsonl`, `feature_manifest.json`, `hp_space.json`, `folds.json`, `hp_trials.jsonl`, `cv_selection.json` (S_det ve S_loc tabloları), `oof_scores.npz` (OOF skorları; git dışı), `val_scores.npz` (bütün kollar, doğrulama skorları; git dışı) [R-12], `baselines.json` (BDD ve M-MASK eşikleri %1/%5/%10; eğitim-OOF eşikleri), `thresholds_op.json`, `report_val.json` (§7), `report_strata.json`, `ablation.json`, `sensitivity.json`, `model_clf.joblib` + `model_loc.joblib` + SHA'lar, `model_card.md` (girdi listesi; kapsam: IEEE14 taban topoloji ve N-1 dalları, κ1, α ∈ [0,9; 1,2], tek kritik makine; eğitim/doğrulama sayıları; scikit-learn sürümü; H7a/b/c sonuçları; A8/A9 kararları başlıkta), `t7.json`, `t9_clf.json`, `run_log.jsonl`. Başarısız koşular silinmez. M2'ye aktarılanlar: D\*, L\*, eşikler (%5 birincil), c_L, kural/K, B-J ve B-LNR'nin %5 eşikleri. Hangi tespitçiyle M2'nin C ve D deneylerinin koşulacağı burada belirlenir ve değiştirilmez [M1 §4.8].

## 10. Ortam ve bütçe

- Ortam: `.venv-m1` (A6 §7): Python 3.12.10, numpy 2.3.5, scipy 1.17.0, scikit-learn 1.7.2; `requirements-m1.txt` bu sürümleri tutuyor [S]. `-B` ile koşulur; `OPENBLAS_NUM_THREADS = OMP_NUM_THREADS = MKL_NUM_THREADS = 1`; tek süreç; bellek ≤ 6 GB (A6 IEEE14 tepe 1,17e9 B [S]; yerelleştirme kanal satırı matrisi float32 ile ≈ saldırılı kayıt sayısı × uygun kanal × özellik). `pip freeze` SHA'sı manifestte.
- **Süre [Ö, ölçülmedi]:** A6 IEEE14 koşusu 17.903 s (≈ 5 sa) sürdü; 6 yapılandırma × 3 iç kat × 5 dış kat + 5 tohum yeniden uydurma; dağılımı bu taslakta yok [S, DURUM B8]. M1-b'de eğitim satırı 77.797'dir (M1-a'da 7.200); öğrenilmiş dedektör arama maliyeti ≈ (LR 2 görünüm + GB 4 görünüm + MLP) × 30 konfigürasyon × 3 kat; yerelleştirme L-RES-GB'de ≈ 4–5 milyon kanal satırı, gate tahmini [Ö] (≈ 52 bin saldırılı eğitim kaydı × ≈ 80–88 uygun kanal; sayım değil) × arama fitleri (30 konfigürasyon × 3 kat) büyük olasılıkla toplam süreyi belirler; MLP çıkış 92. Planlama tavanı 24 sa'tir [Ö, dayanaksız tahmin; yalnız yön için]. **Bütçe kod sınamasında ölçülür ve koşu onay ekinde sabitlenir** (A6 §7 kuralı: ölçülen sürenin ölçeklenmiş değerinin 2 katı). Ölçülen süre planlama tavanını aşarsa A-b2 seçenek C'ye dönülür ya da bütçe için kullanıcıya gidilir; ikisi de kartın yeniden gate'ine girer.
- **Önceden kayıtlı arama alt örneklemesi [Ö, R-10]:** L-RES-GB'nin hiperparametre aramasında (CV'nin eğitim kısımları) kayıt başına saldırısız uygun kanallar sabit tohumla alt örneklenir: her kayıtta bütün pozitif kanallar ve en çok 30 negatif kanal (`numpy.random.default_rng(20261118)`; kayıtlar artan `record_id` sırasında, her kayıtta bir `rng.choice(..., replace=False)`). CV'nin OOF tahminleri ve doğrulama doğal dağılımdadır (alt örnekleme yalnız eğitim kısmında); S_loc eşiksiz PR-AUC olduğundan skor kayması seçimi bozmaz. Seçilen konfigürasyonun son uydurması bütün eğitim kanal satırlarıyla yapılır. Son uydurma süresi bütçeyi aşarsa ayrıca gate onayı gerekir.
- Sorumlu: kök ajan başlatır ve izler; koşu onayı kullanıcıdadır; denetim ve gate bağımsız ajandadır.

## 11. Kod ve kod sınaması

- Dosyalar: `generator/m1b_clf.py`, `generator/m1b_loc.py` (ortak yükleyici `m1b_common.py` olabilir), `generator/audit_m1b.py` (bağımsız denetçi; `m1b_*`'ı içe aktarmaz, üretici kodunu okumadan karttan yazılır), `generator/code_test_m1b.py`, kabuk sarmalayıcı. Kod bir Claude işçisi tarafından yazılır (kullanıcı tercihi: kodlama paketleri Claude işçisine). Gate'li kodlar (`baseline_z1.py`, `audit_static.py`, `export_graph.py`) değiştirilmez, yalnız salt okunur içe aktarılır. `gen_core.py` kullanılmaz.
- **Kod sınaması** (yalnız sentetik veri ve adı verilen eğitim grupları; doğrulama metriği hesaplanmaz):
  - CT1 Yükleyici test, kalibrasyon ve eğitim dışı grup/doğrulama dışı bölme dosyasını açmaya zorlandığında hiçbir şey açmadan durur; karma dosyalar (`labels.json`, `points.json`, `join_table.npz`, `strata_ids.npz`, `features_primary.npz`) hiç açılmaz (negatif).
  - CT2 T7 pozitif + 2 negatif; ayrıca `c_A`, `attack_family`, `stealth_pass`, `target_magnitude`, `dos_rate`, `rtu_lost`, `y_channel`, `record_id`, `group_id`, `split`, `feasible`, `access_model` karıştırıldığında ya da sabitlendiğinde özellik matrisleri bit düzeyinde değişmez (A6 emsali).
  - CT3 Satır kümesi sayıları (§4.3; yalnız train grupları için kısmi sayım) ve `c_A ⇔ attack_family` eşlemesi; `y_channel` ⊆ uygun kanal; N-1 kayıtlar dahil (A-M1-9); satır kümesi `record_id` dizisi ile `labels_loc` `record_id` dizisi bit düzeyinde eşit, bilinçli bozulmuş bir dizide durur (negatif; R-11).
  - CT4 DoS kuralı: eksik WLS kanalda `r_N = 0`, NaN ya da inf yok; `h_i(x̂) = z_i − r_i` kullanılabilir kanallarda 1e-8 içinde.
  - CT5 Bölme kalıtımı: grup → kat ataması; aynı grup tek katta; `StratifiedGroupKFold` yeniden üretilebilir.
  - CT6 Eşik kuralı (`numpy.quantile`, `method='higher'`) ve bootstrap (grup düzeyi yeterli istatistik ≡ doğrudan hesap) sentetik veride bilinen sonucu verir; eşik her örneklemde yeniden kurulur.
  - CT7 Tekrarlanabilirlik: aynı tohum → aynı skorlar (bit düzeyinde); LR ve HGB'de 5 tohum özdeş; MLP `partial_fit` ile `sample_weight` kabul edilir, `n_iter_` her çağrıda bir artar, en iyi devir ağırlıkları geri yüklenir (R-7).
  - CT8 H7a/H7b/H7c karar kuralları sentetik veride beklenen "geçti / geçmedi / tanımsız" sonucunu verir (kuralın kodlanışı sınanır).
  - CT9 K-SHUF ve L-SHUF sentetik sızıntı olmayan veride taban orana (L-SHUF için L-PRIOR'a) yakın; permütasyon sırası ve tohumları (20261115, 20261116) ve arama alt örneklemesi (20261118) yeniden üretilebilir; Δ_0, sp\* ve Bonferroni aralığı sentetik veride bilinen sonucu verir.
  - CT10 Kuru koşu: kol başına 2 konfigürasyon × 1 tohum, iki eğitim grubu (ör. g2, g3); bütün çıktı dosyaları oluşur; **süre ölçümü** (§10); sürüm uyumu.

## 12. Koşu onay eki ve durdurma koşulları

Kod gate'inden sonra `on_kayit/EK_M1b_KOSU_ONAYI.json`: kod dosyalarının SHA'ları, bu kartın dondurulmuş SHA'sı, `pip freeze` SHA'sı, kod sınaması raporu SHA'sı, ölçülen süre ve onaylanan bütçe, sorumlu, donanım (kullanıcının Windows 11 bilgisayarı; makine açık/uyku yok/yeniden başlatma yok teyidi, IEEE39 B9 emsali), kullanıcı koşu onayının tarihi. Koşu başında hepsi yeniden hesaplanır. TDS yoktur. **Koşu onayı kullanıcıdadır; bu kart onayı tek başına yetkilendirmez** (AGENTS kural 6; sözleşme §6).

**Durdurma koşulları (tek liste):** SHA uyuşmazlığı (veri, kod, kart, onay eki, kilit); bölme ya da `c_A ⇔ attack_family` ya da `n1 ⇔ topology_id ≠ base` uyuşmazlığı; satır sayısı sapması (§4.3); satır kümesi `record_id` ≠ `labels_loc` `record_id` (R-11); `y_channel` ⊄ uygun kanal; test/kalibrasyon ya da karma dosya açma girişimi; özellik matrisinde NaN ya da ±inf; B-J'nin **eğitim OOF** eşiğinin 700,0'a eşit çıkması (doğrulamada 700,0 eşiği durdurmaz, hücre "tanımsız" yazılır); duvar saati bütçesi aşımı; bellek hatası. **Durdurmayan bayraklar:** K-SHUF > 0,55, L-SHUF − L-PRIOR > 0,05 ve C1 ROC-AUC < 0,95 (hepsinde koşu tamamlanır, sonuç bayraklanır, kullanıcı karar verene kadar H7 iddiası yapılmaz, hiçbir şey "düzeltilmez"; C1 için §7.3 madde 4). Durunca kullanıcıya gidilir; eşik, tanım ve hiperparametre sonuca bakılarak değiştirilmez.

## 13. Bağımsız denetim (`audit_m1b.py`) ve kapı

- **Denetim:** erişim günlüğünde test/kalibrasyon dosyası ve karma dosya yok; kayıt ve yerelleştirme SHA'ları kilitlerle eşit; satır sayıları (§4.3) ve türetilmiş katman sayıları donmuş Z1b özetinin train/val satırlarıyla eşit; `y_channel = mask_true` (`structural-check`); katlar yeniden üretilir; OOF skorlarından S_det ve S_loc yeniden hesaplanır ve kol/konfigürasyon seçimi doğrulanır; dondurulmuş modellerin doğrulama skorlarından eşikler, §7.4–§7.6 sonuçları, H7b çift aralıkları yeniden hesaplanır; bootstrap yeniden üretilir; B-J ve B-LNR eşikleri doğrulama temizinden yeniden bulunur; `hp_trials.jsonl`'da her kol için 30 konfigürasyon (seçenek A'da arama tohumu ve yeniden eğitim satırları). **[R-12]** Denetçi doğrulama özelliklerini karttan bağımsız yeniden kurar ve D\*/L\* skorlarını dondurulmuş modellerden yeniden hesaplayıp `val_scores.npz` ile tolerans içinde karşılaştırır; seçilen M-LR'yi CV kat 0'da bağımsız bir kez yeniden uydurur (OOF skorlarıyla tolerans içinde); `hp_trials.jsonl` ve `cv_selection.json` içinde doğrulama bölmesinden türemiş hiçbir değer bulunmadığını denetler.
- **Süreç koşulları:** kod sınaması ve kod gate'i geçti; koşu bütçe içinde bitti; denetim PASS; test/kalibrasyon erişimi yok; bütün kollar aynı veri, katlar ve bütçeyle; koşu gate'i (Opus) PASS.
- **Kapı türü [A, A-b1]:** süreç kapısı (öneri). H7a, H7b, H7c geçmese de D\*, L\*, BDD eşikleri dondurulur ve sonuç olduğu gibi raporlanır; M2'ye aktarım bununla yapılır (M1 §4.8). Seçenek (ii) seçilirse H7a "geçmedi/tanımsız" iken M1-a §13 emsali: hiçbir "düzeltme" denenmez, M2'ye geçilmez, karar kullanıcıya gider (kabul/yeni ön kayıtlı tasarım/durma); seçenek (ii) altında mevcut doğrulama bölmesi bu soru için görülmüş sayılır.
- Dondurma kaydına: D\* ve L\* (kol, konfigürasyon, SHA), eşikler, c_L ve kural, H7 sonuçları, dürüst yanlış alarm (§6.3 madde 5) yazılır. M1-c için yerelleştirici çıktıları (`mask_rep`) bu modelden gelir.
- Uyarılar (rapor metninde zorunlu): seçim eğitim CV'sindedir ama eşik, c_L ve K doğrulamadadır; doğrulama 18 grupludur; sonuçlar "tek kritik makineli IEEE14" kapsamındadır; bir ailedeki sonuç diğerine taşınmaz.

## 14. M1 belgesinden sapmalar ve açıklamalar (kayıtlı)

| # | M1 belgesi (`M1_MODELLEME_5_9.md`) | Bu kart | Gerekçe |
|---|---|---|---|
| D1 | §1.4: arama seçim ölçütü doğrulamada adıma özgü birincil metrik; 30 × 5. Üst belgeler: master §4 "Bölme rolleri" (:74; doğrulama = hiperparametre, görünüm, eşik, γ seçimi) ve "Arama bütçesi" (:78) + A-M1-7 [K, 3 Kasım; M1 geneli bağlayıcı, DURUM 261] | Seçim eğitim 3 katlı grup CV OOF'unda; arama tek tohum, seçilen konfigürasyon 5 tohum (A-b2 A); yerelleştirmede seçim ölçütü eşiksiz PR-AUC (§6.3) | A-M1-8 doğrulamayı zaten eşik ve rapor için kullanır; seçimi de doğrulamada yapmak iyimserliği çoğaltır. **Seçenek A yalnız A-b2'deki yeni kullanıcı kararıyla geçerlidir**; karar yoksa iki hükme de uyan seçenek C (M1-a gibi doğrulamada seçim, 30 × 5) uygulanır; seçenek B yalnız :78'e uyar, :74'ten ayrılır |
| D2 | §4.5: "‖a/σ‖ ondalık dilimlerine göre yakalama" | `target_magnitude` ondalık dilimleri | `a` kâhin alandır ve A6 kuralıyla açılmaz; gerçek ‖a/σ‖ hedefin [0,9; 1,1] katındadır (Ek S-b T4); C1, D1, D2'de tanımsız |
| D3 | §1.4: bootstrap tohum ortalaması üzerinden | H7 dondurulmuş tek tohum modelinde (D\*, L\*); tohum ortalaması ikincil; eşikler bootstrap içinde yeniden kurulur | M1-a kartı D2 emsali; eşik doğrulamada kurulduğu için sabit tutulursa aralık dar çıkar |
| D4 | §4.2 tablo: M-GB V-res ve V-full, M-MLP V-full, M-LR V-res | Ek: M-MASK-LR/GB ve B-MASKCNT (master §6.2 eki ve A6 O-1), B-TEL korunur, M-GB-z (V-z kolu M1'de atanmamış; GB atandı), K-SHUF, L-SHUF ve L-PRIOR | A6 sonrası; sızıntı alarmı ve kanal önsel tabanı |
| D5 | §4.5 H7c: "daha yüksek kanal kesinliği ve duyarlılığı" | Birincil ölçü mikro kanal F1; kesinlik ve duyarlılık ayrı (güçlü geçti) | Tek karar ölçütü gerekir; M1 iki ölçüyü birlikte söyler |
| D6 | §1.1: eğitim içi çapraz doğrulama `GroupKFold(group_id)` | `StratifiedGroupKFold(3, band)` | A6 emsali; band dengesi |
| D7 | §1.4/§4.2: ablation kapsamı belirtilmemiş | Ablation'lar seçilen konfigürasyonla sabit | Süre; ana kolu hafif kayırır, rapora yazılır |
| D8 | §4.8: süreç kapısı | A-b1 seçeneği (ii) seçilirse H7a'ya bağlı kapı | Kullanıcı kararı gerekir; yalnız seçilirse sapmadır (M1-a D6 emsali) |
| Açıklama | §4.4 L-LNR "\|r_N,i\| sıralaması" 92 boyutta | Telemetri kanallarının artığı yok: skor 0, WLS ve telemetri duyarlılığı ayrı | Verinin yapısı (§5.1); varsayım doğrulanmadı |
| D9 | §4.1 H7a: öğrenilmiş dedektör `stealth_pass = 1` C3'te BDD'den yüksek yakalama verir | Ek koşul Δ_0 > 0 (alt uç): D\*'ın bu katmandaki yakalaması, temiz ∧ sp\* = 1 yanlış alarmının üstünde olmalı (§7.4) [R-1] | `stealth_pass` BDD çıktılarıyla tanımlıdır; %5 yanlış alarm noktasında BDD'nin bu katmandaki yakalaması kurgu gereği ≈ 0 olabilir; koşulsuz H7a bilgisiz dedektörle geçebilir. M1 §4.1'in güçlendirilmesidir; A-b1 ile kullanıcıya gösterilir |
| D10 | §4.1 H7c: `stealth_pass = 1` kayıtları, kanal F1 (92 kanal) | Karar popülasyonu {C2-F, C2-R, C2-V, C3} birleşik ∧ `stealth_pass = 1`; karar ölçüsü yalnız uygun WLS kanallarında mikro F1; telemetri kanalları L\* için ayrı, betimleyici [R-2] | L-LNR'nin telemetri kanalı skoru yok (artık yok), karar ölçüsüne telemetri girerse karşılaştırma asimetrik olur. **Seçilmeyen alternatif:** L-LNR'nin telemetri skoru = aynı bara enjeksiyon kanalının `abs_rN`'i (telemetriyi enjeksiyon artığından türetir); bu, tanımı M1 §4.4'ün "\|r_N,i\| sıralaması" dışına taşır ve A8 T1 tutarlılığı altında belirsizdir |
| D11 | §1.1: bootstrap katmansız | α bandına katmanlı grup bootstrap (§7.7) | M1-a kartı D5 emsali; M2 ile uyum |
| D12 | §1.1: metrikler nokta düzeyinde (4 kopya ortalaması ve kopya başına) | Birincil birim kayıt (tek gürültü kopyası); nokta düzeyi ikincil | M1-a kartı D1 emsali; çevrimiçi tespit tek anlık görüntü kullanır |
| D13 | §1.2: `attack_family`, `stealth_pass` yalnız raporlama katmanlaması için okunur | Bu alanlar S_det, S_loc ve c_L seçim havuzunda (eğitim OOF'unda ve doğrulama seçiminde) katman süzgeci olarak da kullanılır; model girdisi değildir (CT2 sınar) | Seçim ölçütünü H7a/H7c hedef katmanıyla hizalar; M1 §1.2'nin okuma amacı genişler, A-b4 ile kullanıcıya gösterilir |
| D14 | §4.4 "yalnız d_A = 1 kayıtlarında" | Birincil yerelleştirme değerlendirmesi dedektörden bağımsız (`c_A = 1`); zincir (D\*'ın işaretlediği kayıtlar) ikincil | Yerelleştiriciyi dedektör kalitesinden ayırır |
| D15 | §4.5 H7b: "bootstrap aralıkları ayrışıyorsa kısa yol uyarısı" | Karar 6 çiftte Bonferroni %99,17 aralıkla; %95 yalnız rapor [R-4] | Çoklu karşılaştırma; tek test kuralı belirsizdi |

## 15. Doğrulanamayan noktalar ve akış

**Bu taslakta doğrulanamayanlar:**
- Hiçbir veri dosyası açılmadı: kayıt alanlarının tür ve uzunlukları (`r`, `r_N` yalnız 82 WLS kanalında mı, `access_model` değer kümesi, `y_channel` biçimi) kartlardan çıkarıldı.
- Telemetri kanal–bara eşlemesi ve B-TEL'in bara 8 kanalları (`GEN_TEL`, `channel_meta`) görülmedi; yalnız P_G1 = z[82], Q_G1 = z[87] M1-a kartından biliniyor.
- `G1_CHANNELS` listesi M1-a kartından alıntıdır; `constants.json` bu taslakta okunmadı. Gerilim bölgesi seçeneğinin içeriği doğrulanmadı.
- `generator/baseline_z1.py`'nin içe aktarılabilirliği ve API'si okunmadı; yeniden kullanım ayrı gate'e bağlı.
- Aile ve olay türü sayıları §4.3'te; `stealth_pass = 1` alt küme sayıları bilinmiyor; H7a/H7c gücü sınırlı olabilir ve 18 grup bootstrap'ı kaba aralık verir.
- Süre ve bellek tahminleri ölçülmedi; A6 dağılımı (T1/T2) IEEE14 için ayrıştırılmadı.
- `v1.3` tanım belgesi (§6.3, §6.4, §10) doğrudan okunmadı; atıflar M1 belgesi ve kartlar üzerindendir.
- M1-a zincir dondurması (`chain_manifest.json`) repoda yok; M1-a kartının §13 sözü gerçekleşmiş mi doğrulanmadı.
- `.venv-m1` yolu görüldü; paket sürümleri bu taslakta yeniden sınanmadı.
- Test ve kalibrasyon gruplarına bu taslakta hiç erişilmedi; Z1d kilidinden yalnız train ve val sayım satırları alındı.
- v0.2: doğrulama katman sayıları (temiz olay türleri 360/360/1.080/360, C3 2.102, C2-R 67; §4.3), L-RES-GB'nin ≈ 4–5 milyon kanal satırı (gate tahmini [Ö]; ≈ 52 bin saldırılı eğitim kaydı × ≈ 80–88 uygun kanal; sayım değil) ve `partial_fit` `sample_weight` imzası gate turu 1 bildirimidir; bu çalışan `DEGERLENDIRME_KATMANLARI_ieee14.json` hücrelerini yeniden okumadı ve sklearn imzasını sınamadı (kod sınamasında sınanır).
- sp\* ve `stealth_pass` aynı J/top1 eşiklerinden gelir (0,99 χ², top1 < 3); `stealth_pass`'ın S-b'deki kayıtlı değerinin sp\* ile özdeş olup olmadığı (dof uyarlaması, S-a'da tanım) doğrulanmadı.

**Akış:** kart gate (tur 1…) → kullanıcı kararları (A-b1…A-b5) ve ortam onayı → dondurma (`on_kayit/EK_M1b_KOSU_KARTI.md`) → kod (Claude işçisi) → kod sınaması + kod gate'i → koşu onay eki ve kullanıcı koşu onayı → koşu → denetim → koşu gate'i → dondurma ve M1-c'ye devir.

**Değişiklik izi:** v0.1 (17 Kasım 2026), ilk taslak. v0.2: aşağıda §16.

## 16. Değişiklik izi (v0.1 → v0.2, gate turu 1 BLOCK)

| R | Değişen yerler |
|---|---|
| R-1 | §1 H7a maddesi ve yeni "H7a koşullama notu" maddesi; §3.2 A-b1 ve A-b4 hücreleri; §6.3 madde 2 (S_det); §7.4 (Δ_0, sp\*, Geçti/Geçmedi); §11 CT9; §14 D9 |
| R-2 | §1 H7c maddesi; §7.6 (karar popülasyonu, WLS-yalnız ölçü, c_L havuzu); §6.3 madde 3 (S_loc); §14 D10 |
| R-3 | §6.2 tablo (L-PRIOR satırı, L-SHUF beklentisi); §6.3 madde 3; §7.6; §12 durdurmayan bayraklar; §14 D4 |
| R-4 | §7.5 (Bonferroni %99,17); §14 D15 |
| R-5 | §3.1 A-M1-9 satırı |
| R-6 | §3.1 A-M1-7 paragrafı; §3.2 A-b2; §14 D1 yeniden yazıldı, D11 (bantlı bootstrap), D12 (kayıt birimi), D13 (`stealth_pass`/`attack_family` seçimde), D14 (dedektörden bağımsız yerelleştirme; eski "Açıklama" satırı numaralandı); §2 P9 etiketi [K, 3 Kasım] |
| R-7 | §8 MLP satırları ve erken durdurma maddesi (M1-a protokolü, `partial_fit` + `sample_weight`); §6.1 sınıf ağırlığı cümlesi; §11 CT7 |
| R-8 | Üst belge listesi (§4 temiz tanımı, §3 satır M1-b); §4.4 son cümle; §7.4 BDD ROC-AUC cümlesi; §3.2 A-b2 ("MLP kollarında (M-MLP, L-MULTI)"); §8 tohum notu |
| R-9 | §7.4 Tanımsız maddesi; §7.5 ve §7.6 Tanımsız; §7.3 madde 4 (kol ve popülasyon); §7.2 "Dejenere kollar" |
| R-10 | §6.1 K-SHUF satırı (tohum, sıra, popülasyon, bayrak); §6.2 L-SHUF (tohum 20261116); §6.3 madde 2 (eşitlik kuralları); §7.6 ve §7.7 (c_L ızgarası sabit); §10 arama alt örneklemesi (tohum 20261118); §12 durdurma listesi tutarlı hale getirildi |
| R-11 | §4.2 madde 6; §11 CT3; §12 durdurma listesi |
| R-12 | §9 `val_scores.npz`; §13 Denetim maddesi |
| R-13 | §4.3 yeni "Doğrulama katman sayıları" maddesi; §6.3 madde 2 (havuzlu S_det, aile-makro betimleyici); §7.6 (C2-R notu); §15 |
| Bloke olmayan | §3.2 A-b2 (master §4'ü geçersiz kılma uyarısı); §2 P6b ve §3.2 A-b5 (`chain_manifest.json`); §10 (L-RES-GB süre notu ve arama alt örneklemesi) |
- v0.3 (gate turu 2, koşullu PASS): R2-1 operasyonel `mask_rep` (§7.6 c_L satırından sonra); R2-2 master SHA; R2-3 A-b2 ve D1 etiketleri; R2-4 L-PRIOR sıklık kümesi ve L-SHUF PR-AUC popülasyonu; R2-5 C1 bayrağı H7 iddiasını durdurur (§7.3 madde 4, durdurma listesi); R2-6 ≈ 4–5 milyon gate tahmini [Ö] ve katman sayısı notu. İsteğe bağlılar: P6/P6b ifadesi, son eşitlik kuralı, C2-R gerekçesi; master başlığına 17 Kasım ek notu.
- v0.4: §3.2 kullanıcı kararları A-b1…A-b5 [K, 17 Kasım] ve Durum satırı; içerik başka değişmedi (v0.3 SHA `6e66104b1ea9b9f0…`).
