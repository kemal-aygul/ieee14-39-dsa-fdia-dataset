# IEEE14 ve IEEE39 veri kümelerine graf (GNN) gösterimi ekleme planı

**Durum:** v0.3.1, 11 Kasım 2026, kök ajan. **G0 plan gate'i: tur 1 BLOCK (B1–B8), tur 2 PASS (Opus).** v0.3.1 yalnız tur 2'nin engellemeyen N1–N5 metin hizalamalarını içerir.
- v0.2 değişiklikleri: IEEE39 zinciri tamamlandı (B4 PASS, Sb39 kilit eki `_88d748d4`, DURUM 11 Kasım); IEEE39 kaynak klasörleri ve sürüm son ekli kilit adları işlendi; S8 §3 x̂ kanonikleştirme kuralı eklendi (G-A6, G-T7); G-T1 x̂ için uyarlandı.
- v0.3: G0 gate tur 1 BLOCK (B1–B8) düzeltmeleri gate metniyle işlendi; G-A7 eklendi (B5, ölçüt/tanım; kullanıcı kararına gider), G1b kart adımı eklendi.
- **Kullanıcı kararı [K, 11 Kasım 2026]: G-A1…G-A7 için "Hepsi öneriyle uygun".** Kapsam: G-A1 yönlü kenar + yön bayrağı; G-A2 kesik hat `edge_active` = 0, kaynak değerler aynen; G-A3 ham değer, normalizasyon yalnız S-a eğitim bölmesinden; G-A4 `features_primary` satır kümesi; G-A5 GNN kolu yalnız ön kayıtla, yoksa [E]; G-A6 kanonik x̂ + `t16_wrap` sarması, IEEE14'e de uygulanır; G-A7 NaN aynen, doldurma yalnız yükleyicide, ZI kanalları ölçeklemeye girmez; graf düzeyi `J` ve `iters` taşınır. Veri yayımı kapsam dışıdır (G4'te ayrıca sorulur).
- **Kullanıcı onayı [K, 11 Kasım 2026]: "onaylıyorum"** (graf ekine başlama; G0 plan gate'i ile başlar). Bu onay G-A kararlarını ve veri yayımını kapsamaz.

**İstek.** Kullanıcı, 9 Kasım'da şunu istedi: "graf dosyalarının veri kümelerine eklenmesi için ne yapmamız lazım. 39 baralı sistemin işlemleri bittikten sonra onu da yapalım. planla". Bu belge o isteğin planıdır.

**Ne yapar, ne yapmaz:**
- Yalnız türetilmiş bir veri ürünü tanımlar. Kilitli kayıt dosyalarını, tanımları, eşikleri ve bölmeleri değiştirmez.
- Hiçbir koşuyu yetkilendirmez.
- TDS harcamaz: graf dosyaları mevcut kayıtlardan ve `constants.json`'dan dönüştürülür.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Bugün elimizde olan [S]

**Ağ grafı.** Her statik koşu klasöründe `constants.json` bulunur:
- IEEE14: `runs/static_a_0411896d/constants.json`.
- IEEE39: `runs/ieee39_static_a_88d748d4/constants.json` [S] (S-b39 klasöründeki kopyası aynıdır; `NB`, `NL`, `F`, `T`, dal ve şönt parametreleri, `KIND`, `RTU`, `LINE_IDX`, `GEN_BUS`, `ZI_BUS_IDX` dahil).

**Kaynak klasörler ve kilitler** [S, DURUM]:

| | IEEE14 | IEEE39 |
|---|---|---|
| S-a | `runs/static_a_0411896d` | `runs/ieee39_static_a_88d748d4` |
| S-b | `runs/static_b_0411896d` | `runs/ieee39_static_b_88d748d4` |
| Kök kilit | `on_kayit/analiz_kumesi_kilidi_ieee14.json` | `on_kayit/analiz_kumesi_kilidi_ieee39.json` (`84c31cbf…`) |
| Ekler | `…_ieee14_ek_Sa.json`, `…_ieee14_ek_Sb.json` | `…_ieee39_ek_Sa39_88d748d4.json` (`a4c1f483…`), `…_ieee39_ek_Sb39_88d748d4.json` (`ecfa9282…`) |
| Kilit doğrulayıcı | `verify_locks.py` | `generator/verify_locks39.py --require sb` |

Eski ve geçersiz kılınmış IEEE39 klasörleri (`…_1e2ab319`) kaynak olarak kullanılmaz.

İçeriği:
- `NB`, `NL`;
- dal uçları `F`/`T`;
- dal parametreleri `GHK`, `BHK`, `BH`, `TAP`, `PHI`;
- şöntler `SH_BUS`, `SH_G`, `SH_B`;
- bara rolleri: `REF` (slack), `GEN_BUS` (telemetri sırasıyla; `GEN_TEL`), `PV_BUS` (jeneratör baraları), `PQ_BUS` (yük baraları; karma baralar ikisinde: IEEE14 `MIXED` [1, 2, 5], IEEE39 `MIXED` [38, 30]); sıfır enjeksiyonlu baralar IEEE14'te `B7` (= 6), IEEE39'da `ZI_BUS_IDX` (12 bara). `ZI` bara listesi değil, sanal P/Q kanal indeksleridir (IEEE14 [20, 34]; IEEE39 24 kanal) [S, iki `constants.json`; `gen_core.py:71-72`; `gen_core39.py:83-85`];
- kanal eşlemesi `KIND` ve `RTU`;
- `LINE_IDX`.

**Kayıt başına sinyaller.** `records_g*.npz` dosyalarında:
- `z`, `sigma`, `mask_avail`, `x_hat`, `r`, `r_N`, `J`, `se_code`;
- `topology_id`: `base` ya da `n1:<hat>`;
- `record_id`, `split`.

Kanal sayıları:

| | IEEE14 | IEEE39 |
|---|---|---|
| Kanal | 92 | 229 |
| WLS kanalı | 82 | 209 |

**Kanal yapısı** (`KIND` sırasıyla):
- V, P, Q her bara için;
- Pf, Qf her dalın **başlangıç ucunda** (`F`);
- Pg, Qg generatör telemetrisi.

**Eksik olan.** Hazır bir graf dosyası yok. Kayıtlar düz vektör olarak saklanır.

## 2. Hedef ürün [Ö]

Sistem başına yeni bir sürüm klasörü: `runs/<sistem>_graph_v1/`. Kaynak statik sürüm8 `manifest.json`'da kaydedilir. Örnek adlar: `ieee14_graph_v1`, `ieee39_graph_v1`. Yalnız NumPy kullanılır; PyTorch Geometric isteğe bağlıdır.

| Dosya | İçerik |
|---|---|
| `graph_static.npz` | Sistemin sabit grafı.<br>• `edge_index` (2 × NL, yönlü F→T; GNN yükleyicisi ters yönü ekler)<br>• kenar özellikleri [GHK, BHK, BH, TAP, PHI]<br>• düğüm özellikleri: rol bayrakları (yük, jeneratör, slack, ZI; birbirini dışlamaz), şönt G/B<br>• `line_idx` |
| `graph_records_<aşama>_g<N>.npz` | Grup başına; kayıt dosyalarıyla aynı bölümleme.<br>• `record_id`<br>• düğüm sinyali `x_node` (NB × k): V, P, Q ölçümü, maske, σ, `x_hat` (θ, V), düğüm kalıntısı r_N<br>• kenar sinyali `x_edge` (NL × k): Pf, Qf, maske, σ, r_N<br>• generatör telemetrisi `GEN_BUS` düğümlerine ek sütun olarak<br>• `edge_active` (NL; `topology_id`'den: kesilen hat 0)<br>• graf düzeyi `J`, `iters` |
| `graph_schema_1.0.json` | Sütun adları, birimler, izinli ve yasak alanlar.<br>Feature schema 1.3.0 / 1.3.0-39 ile aynı ilke: yalnız `allow` listesindeki alanlar. |
| `channel_map.json` | Her z kanalının (düğüm \| kenar, indeks, sütun) karşılığı. Dönüşüm iki yönlüdür ve kanıtlanır (G-T1). |
| `manifest.json`, `report.json`, `audit.json` | Kaynak kayıt ve kilit SHA'ları, kod SHA'sı, testler. |
| `pyg_loader.py` (isteğe bağlı) | NPZ dosyalarını `torch_geometric.data.Data` nesnelerine çevirir. Bu dosya veri değil kod olduğu için kod gate'inden geçer. |

**Etiketler ve kâhin alanları graf dosyalarına girmez.** `graph_schema_1.0.json` izin listesi yalnız `constants.json` türevlerini (`graph_static`) ve kayıtlardan `z`, `sigma`, `mask_avail`, `x_hat` (G-A6 kanonik), `r_N`, `topology_id` türevi `edge_active` alanlarını (graf düzeyi `J` ve `iters`, [K] 11 Kasım; `se_code` taşınmaz, G-A4 süzgeciyle hep ok) kapsar. Yasak liste `feature_schema_1.3.0.json` ve `feature_schema_ieee39_1.3.0.json` `forbid` listelerinin (meta ∪ kâhin ∪ etiket ∪ etiket_kappa) birleşimidir; özellikle `z_clean`, `h_true`, `x_true`, `a`, `c`, `x_target`, `mask_true`, `mask_access`, `c_A`, `dos`, `attack_family`, `target_buses`, `changed_buses`, `feasible`, `stealth_pass`, `stealth_pass_cal`. Tamlık kuralı aynen geçerlidir: kaynak kayıtta saklanan ve izinli olmayan her alan yasak listededir. `record_id` yalnız kimlik sütunu olarak taşınır (sözleşme :289 emsali; yasak listede kalır, model girdisi değildir; `pyg_loader` onu düğüm/kenar özelliğine koymaz). Etiketler mevcut etiket dosyalarında kalır ve `record_id` ile eşlenir.

**Not.** DSA etiketleri `op_id` ile anahtarlanır; `record_id` → `op_id` ayrıştırması `graph_schema_1.0.json`'da belgelenir.

## 3. Açık tasarım kararları

| # | Karar | Öneri [Ö] |
|---|---|---|
| G-A1 | **Dal ölçümleri yalnız başlangıç ucunda (Pf, Qf).** Kenar sinyali yönlü olur. | Yönlü kenar özelliği. Ters kenar aynı ölçümü işaretli taşımaz, yalnız maske taşır; ters kenara yön bayrağı eklenir (TAP/PHI asimetrik). |
| G-A2 | **N-1 kayıtlarında kesik hat.** `edge_active` = 0 olur. Kod düzeyinde [S, `gen_core.py:57-58`, `:260-262`; `gen_core39.py:68-69`, `:360-362`; `static_core.py:377`; `static_core39.py:478`]: kesik hattın h'si u = 0 ile sıfırdır, z'si yalnız gürültüdür ve DoS yoksa `mask_avail` = 1'dir; WLS bu kanalı kullanır. Kayıt düzeyi doğrulama kod sınamasında yalnız eğitim kayıtlarıyla yapılır. | Kenar grafta kalır; `edge_active` = 0; kanalın z, σ, `mask_avail` ve r_N değerleri kaynakla aynı kalır (G-T1). Kesik hat bilgisi yalnız `edge_active`'tedir. |
| G-A3 | **Normalizasyon.** | Graf dosyalarında ham değer saklanır. Normalizasyon istatistikleri yalnız S-a eğitim bölmesinden, kanal türü başına hesaplanır ([K], 11 Kasım) ve ayrı bir `norm_train.json` dosyasına yazılır. Kalibrasyon ve test açılmaz (AGENTS kural 1). |
| G-A4 | **Hangi kayıtlar.** | `features_primary.npz` ile aynı satır kümesi (sözleşme :86 madde 6; Ek S :83; Ek S-b :175; `static.py:332`, `:538-544`; `static39.py:645`, `:894-900`): S-a'da `se_code = ok`, S-b'de `feasible = 1 ∧ se_code = ok`. Dışarıda kalanlar silinmez; aile × bölme × neden sayıları `report.json`'a yazılır (test için yalnız sayım). Graf satır sayısı kaynak `features_primary.npz` satır sayısına eşittir; IEEE39'da `record_id` listesi birebir aynıdır (IEEE14 `features_primary` `record_id` taşımaz; orada kaynak kayıtlara aynı süzgeç uygulanarak karşılaştırılır). |
| G-A6 | **x̂ kanonikleştirme (IEEE39; S8 §3, karar 3a [K]).** Saklanan x̂ kanonik değildir: ≈ %0,07 kayıtta radyal bara açısı 2π katı kaymış, dumanda 1/19.532 kayıtta V < 0 ve θ π kaymış [E, S8 §3, §5]. S8 kararına göre kanonikleştirme M-39 ve graf ön işlemesinde yapılır. | Graf dosyasındaki `x_hat` sütunları S8 §2 madde 1'deki kanonik biçimle yazılır: (a) V_ref < 0 ise bütün fazörler −1 ile çarpılır; (b) ref dışı V_k < 0 ise (V_k, θ_k) → (−V_k, θ_k + π); ardından ref dışı her θ_k (durum vektörünün ilk NB−1 öğesi), S8'in sarma işleviyle (`static39.t16_wrap`: θ − 2π·round(θ/2π), NumPy yuvarlaması) sarılır; sonuç [−π, π] aralığındadır. Ham x̂ kaynak kayıtta kalır. IEEE14 için de aynı dönüşüm uygulanır (kayıp yoktur; sayısı raporlanır). Kanonik işlev NB ve REF'i `constants.json`'dan alır; durum düzeni iki sistemde aynıdır (`gen_core.py:77-78`, `gen_core39.py:91-92`), REF farklıdır (IEEE14 0, IEEE39 38). Kod sınaması: IEEE39 boyutlu vektörlerde `t16_wrap(t16_canon(x)[0])` ile bit düzeyinde eşitlik; REF = 0 için elle hesaplanmış beklenen değerli sentetik vakalar (V_ref < 0; ref dışı V_k < 0; 2π ve 4π kayması; işaret ve 2π birlikte), çünkü `t16_canon` modül sabitleri yüzünden IEEE14'e çağrılamaz. Graf kanonik işlevi M-39 ön işlemesine aynı tanımla önerilir. |
| G-A7 | **Eksik kanallar, sanal kanallar ve S-b ölçümü.** DoS ile düşen kanallarda kaynakta `mask_avail` = 0, `z` = NaN, `r`/`r_N` = NaN (`static_core.py:458`, `:81`; `static_core39.py:566`, `:148`). S-b'de `z` saldırılı ölçümdür (z_clean + a, DoS'ta NaN); `z_clean`, `a`, `mask_true` yasaktır. Sanal (ZI) kanallarda z ≡ 0, σ = 1e-4. | Graf dosyası kaynak değerleri aynen saklar (NaN dahil; G-T1 bit düzeyi). Doldurma (0) ve maske sütunu yalnız `pyg_loader`'da yapılır ve şemada belgelenir. `norm_train.json` istatistikleri yalnız `mask_avail` = 1 ve sonlu değerlerden hesaplanır; ZI kanalları ayrı bayrakla işaretlenir ve ölçeklemeye girmez. |
| G-A5 | **GNN model kolu.** | Bu plan yalnız veriyi üretir. Bir GNN modeli test açılışında kullanılacaksa M2 (IEEE14) ya da M-39 ön kaydına yeni bir kol olarak girmelidir; girmezse sonucu keşif [E] sayılır. |

## 4. Testler (dönüştürücü kabul ölçütleri)

| Test | Ölçüt |
|---|---|
| G-T1 | Dönüşümün iki yönlülüğü. Graf → düz vektör, her kayıtta `z`, `sigma`, `mask_avail`, `r_N` için bit düzeyinde aynı. `x_hat` için: graf sütunu, kaynak x̂'in kanonik biçimine bit düzeyinde eşit; kaynak x̂ ile kanonik uzaklık (S8 d) 0. `J` ve `iters` için de bit düzeyinde aynı. Test bölmesinde yalnız geçti/kaldı sayısı raporlanır. |
| G-T2 | Topoloji. Kayıtların %100'ünde `edge_active` `topology_id` ile tutarlı. N-1 hat kimliği `LINE_IDX` ile eşleşiyor. |
| G-T3 | Fizik tutarlılığı. Graf kenar parametreleriyle bağımsız kurulan h(x), `gen_core` / `gen_core39` `h` ile aynı (yalnız eğitim bölmesi, `x_true` kullanılmadan `x_hat` ile; fark < 1e-9). Sınama `.venv-andes` ortamında koşar. |
| G-T4 | Şema. Graf dosyalarındaki her alan izin listesinde ya da kimlik istisnasındadır (`record_id`); yasak listedeki hiçbir alan yok; izin listesi eksiksiz; tamlık kuralı geçer. Negatif sınamalar: yasak alan sütunu (ör. `x_target`), şemada yasak ad, kimlik dışı yasak meta (ör. `split`). |
| G-T5 | Bölme. `record_id`'den bölme ve grup kaynak kayıtlarla aynı. Test için yalnız sayım yapılır. Tamlık: her uygun `record_id` (G-A4 süzgecini geçen) tam bir kez bulunur. |
| G-T6 | Belirlenimcilik. İki bağımsız çalıştırma aynı SHA'ları üretir. Veri `npz` dosyalarının SHA'ları karşılaştırılır; zaman damgası taşıyan JSON dosyaları karşılaştırmaya girmez. |
| G-T7 | Kanonik biçim. Bütün graf kayıtlarında `x_hat` sonlu (G-A4 süzgeci), V ≥ 0, ref dışı θ ∈ [−π, π]. Kanonikleştirmenin değiştirdiği kayıt sayısı tür (yalnız 2π, yalnız işaret, ikisi) ve bölme başına raporlanır; test bölmesinde yalnız sayım. Kod sınamasında eğitim bölmesinden en az bir işaret ve bir 2π alias kaydı (kaynak dosya SHA'larıyla; S8 §4 emsali). |

## 5. Yönetişim ve kilit

- **Kod.** `generator/export_graph.py` yazılır. Ortak kodlu tek bir dosya iki sistemi `constants.json` üzerinden işler. Bağımsız denetim betiği `generator/audit_graph.py`, `export_graph.py`'den farklı bir işçi tarafından yazılır (AGENTS kural 5). Ardından:
  - kod gate'i;
  - kod sınaması: G-T1…G-T7, sentetik ve pilot eğitim verisiyle.
- **Üretim.** Her sistem için şu sıra izlenir:
  1. Kaynak kilitler doğrulanır (`verify_locks.py`, `generator/verify_locks39.py --require sb`).
  2. Dönüştürücü çalışır.
  3. Bağımsız denetim yapılır.
  4. Sonuç gate'i.
  5. Yeni ek kilit yazılır: IEEE14 `on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json`; IEEE39 `on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json` [Ö; S8 4a'nın Sa39/Sb39 adlandırmasının uzantısı; son ek kaynak statik sürüm8'idir, dönüştürücü SHA'sı kilitte `graph_code_sha256` olarak yazılır]. Kilit kök kilidin ve Sa/Sb eklerinin SHA'larını, graf klasöründeki her dosyanın SHA'sını ve `access_log.jsonl`'u taşır. Yazıcı yeni ve ayrı bir dosyadır (`generator/write_lock_graph.py`); `write_lock39.py` değiştirilmez. Doğrulama ayrı bir stdlib betiğiyle ya da mevcut doğrulayıcılara yalnız ek blokla yapılır; seçim kod gate'indedir.
  6. Kaynak kilitler değişmez (AGENTS kural 2): üretimden sonra `verify_locks.py` ve `generator/verify_locks39.py --require sb` yeniden koşulur; çıktılar sonuç gate'ine verilir.
- **Test erişimi (IEEE39 emsali, `static39.py:112-140`).** Dönüştürücü ve denetçi açtıkları her kaynak dosyayı yol, SHA-256, rol ve bölmeyle `access_log.jsonl`'a yazar; test grubu dosyaları yalnız `export`, `structural-check`, `count` rolleriyle açılır. G-T3 ve `norm_train.json` yalnız eğitim gruplarını okur.
- **Kilitli klasöre yazma tehlikesi.** `static39` yalnız saf `t16_canon`/`t16_wrap` için içe aktarılır; `logfile`/`rec_load`/`jdump`/`runlog` çağrılmaz (içe aktarımda `OUT` kilitli S-a39 klasörünü gösterir; `static39.py:91-127`). `export_graph.py` ve `audit_graph.py` kendi erişim günlüklerini graf klasörüne yazar.
- **Onay.**
  - Koşu TDS harcamaz. Bu yüzden ayrı TDS onayı gerekmez, ama plan ve kart gate'i gerekir.
  - Veri yayımı ayrı kullanıcı onayı ister (AGENTS kural 6).
- **Bellek.** AGENTS kural 7: BLAS = 1, ≤ 6 GB, aynı anda tek büyük koşu.
- **Boyut.** IEEE14 kayıtları ≈ 0,6 GB; graf dosyaları benzer ya da daha küçük olur [Ö]. Büyük dosyalar `.gitignore`'a eklenir. Manifest ve SHA'lar commit edilir (`DATA_MANIFEST.md` düzeni).
- **Veri kartı.** Yayın kontrol listesine (inceleme raporu D13) şunlar eklenir:
  - graf alan sözlüğü;
  - `channel_map`;
  - G-A1 ve G-A2 kararları;
  - DSA tarafında grafın neredeyse sabit olduğu (yalnız G = 1, taban topoloji);
  - dinamik zaman serisinin bulunmadığı;
  - S8 §3 x̂ notu; graf `x_hat` kanoniktir.

## 6. Sıra ve zamanlama

| Adım | İş | Ne zaman | Süre [Ö] |
|---|---|---|---|
| G0 | Bu planın gate'i ve G-A1…G-A7 kullanıcı kararları (G-A6'nın IEEE39 kanonikleştirme ilkesi S8 3a [K] ile verildi; sarma adımı ve IEEE14'e uygulanması teyit ister) | Hemen; TDS yok | — |
| G1 | `export_graph.py` + `pyg_loader.py` (claude-worker) ve ayrı bir worker'la `audit_graph.py` → kod gate'i → kod sınaması | G0 PASS ve G-A kararlarından sonra; E: ağacında, eğitim verisi ve sentetik veriyle | 0,5–1 gün |
| G1b | Üretim kartı (kaynak kilit SHA'ları, G-A kararları, G-A4 süzgeci, erişim rolleri, G-T eşikleri, çıktı ve kilit adları) → kart gate'i → `on_kayit/` altına dondurma | G1 kod gate'i PASS'ten sonra, G2'den önce | — |
| G2 | IEEE14 graf üretimi → denetim → sonuç gate'i → `_ek_G` kilidi | G1b'den sonra. IEEE14 kilitleri hazır; koşu birkaç dakika sürer | < 1 sa koşu |
| G3 | IEEE39 graf üretimi → denetim → gate → `_ek_G_88d748d4` | B4 tamam [S, 11 Kasım]; G2'den sonra | < 1 sa koşu |
| G4 | Veri kartı ve manifest güncellemesi; isteğe bağlı GNN ön kayıt kolu | G3 sonrası, yayın kontrol listesiyle birlikte | — |

**Not.** Kullanıcı "39 bitince" dedi. G0–G2 TDS'siz ve IEEE39 zincirinden bağımsızdır; erkene alınması kullanıcı kararıdır. Varsayılan olarak bütün G adımları B4'ten sonra başlar. **Kullanıcı kararı [K, 9 Kasım 2026]: "S-b39'dan sonra".** G0–G4 B4 sonrasına bırakıldı.

## 7. Kanıt sınırı

- Bu bir plan taslağıdır.
- Dosya biçimi ve süreler [Ö] kestirimdir.
- G-A2'deki kesik hat kanalının davranışı kod düzeyinde doğrulandı [S, G-A2 satırındaki yollar]; kayıt düzeyi doğrulaması kod sınamasındadır.
