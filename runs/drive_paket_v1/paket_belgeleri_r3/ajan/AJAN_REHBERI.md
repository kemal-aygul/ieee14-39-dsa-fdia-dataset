---
title: "Ajan rehberi: IEEE14 / IEEE39 DSA–FDIA–DoS Drive paketi v1"
date: "23 Kasım 2026"
lang: tr
---

# 0. Okuma notu

- Hedef okuyucu: yapay zekâ ajanı. Başlıklar sabittir; maddeler kısadır; alan adları `kod` biçimindedir.
- Kanıt etiketleri: **[R]** rehber; **[S]** ölçülmüş (kaynak dosya yolu verilir); **[K]** karar, kural ya da dondurulmuş tanım; **[Ö]** öneri; **[A]** açık karar; **[E]** keşif (kanıt değil).
- Kaynak yolları depo göreli yollarıdır (commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`); çoğu ekip arşivlerinde bulunmaz (depo ve release arşivleri kısıtlı klasördedir). Kısaltmalar: `VK14` = `VERI_KARTI_IEEE14.md` (v1.2); `VK39` = `VERI_KARTI_IEEE39.md` (v1.2); `PK` = `plan_taslak/DRIVE_PAKETI_KARTI.md` (v0.4.2; manifestin `kart` alanı üretici sabiti nedeniyle v0.4.1 yazar, `docs/DURUM.md` 23 Kasım); `TR` = `TEKNIK_RAPOR.md`; `FS14` = `feature_schema_1.3.0.json`; `FS39` = `feature_schema_ieee39_1.3.0.json`; `GS` = `runs/ieee14_graph_v1/graph_schema_1.0.json`; `LS` = `runs/ieee14_localization_v1/schema.json`.
- Pakette kopyalanan şemalar `ajan/sema/` altındadır: `feature_schema.json`, `feature_schema_1.3.0.json`, `feature_schema_ieee39.json`, `feature_schema_ieee39_1.3.0.json`, `ieee14_graph_schema_1.0.json`, `ieee39_graph_schema_1.0.json`, `ieee14_localization_schema.json`, `ieee39_localization_schema.json`.
- Ayrım erişim denetimi değildir; paket ekip içidir, yeniden dağıtılmaz; lisans seçilmemiştir. [K; `PK` §5]

# 1. Amaç

- Paket, IEEE14 ve IEEE39 DSA–FDIA–DoS veri kümelerinin proje ekibi sürümüdür; amaç DSA, FDIA tespiti ve ölçüm kaybı altında durum kestirimi çalışmalarıdır. [K; `VK14` §1; `VK39` §1 hedef [R, Ö]]
- Yayın türü ekip içi paylaşımdır; kamuya açık yayın, DOI ya da lisans ilanı değildir. [K; `PK` §1]
- Ekip arşivlerinde model sonucu yoktur. M1-a (IEEE14) yalnız ön sonuçtur; M1-b koşulmamıştır. Kısıtlı klasördeki M1-a ve A6 çıktıları ham kayıttır ve iddia kaynağı değildir. [S; `VK14` §5.2; `README.md`] [K; `PK` §5, §8.3]
- Veri kümeleri hedefleri değil üretilmiş kayıtları içerir; proje hedeflerini bulgu gibi yazma. [K; `AGENTS.md` kural 1]
- Kanonik veri: özel release'ler `data-ieee14-v2`, `data-ieee39-v1` ve commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`. [K; `PK` §1]

# 2. Kesin kurallar (MUST / MUST NOT)

## 2.1 Test

- MUST NOT `KISITLI_tam_veri/` altındaki hiçbir dosyayı (beş zip dahil) açmak, açmak için aracı olmak ya da ayrıştırmak. Test grupları yalnız orada bulunur; yalnız proje yürütücüsü açar. [K; `PK` §2]
- MUST NOT test bölmesinde sayım dışında istatistik hesaplamak. Test ön kayıttan sonra bir kez açılır. [K; `AGENTS.md` kural 1]
- MUST NOT bölme dosyası türevlerindeki test grubu kimliklerini (`group_id`, `band`, `split` öğeleri) dışlama dışında kullanmak. [K; `PK` §3b K2b]

## 2.2 Kalibrasyon

- MUST NOT `*_kalibrasyon.zip` arşivlerini açmak, listelemek ya da ayrıştırmak. Tek istisna: kullanıcı, proje yürütücüsünün (TÜBİTAK projesinin yürütücüsü, Drive klasörünün sahibi) güven skoru kalibrasyonu aşaması için verdiği açık izni yazılı olarak iletir. M1 kapsamındaki hiçbir işte istisna yoktur. İzin belirsizse açma, sor. `veri/SHA256SUMS.txt` ile SHA-256 doğrulaması açma sayılmaz. [K; `AGENTS.md` kural 1; `VK14` §4.1]
- İzin verildiğinde MUST kalibrasyon bölmesini yalnız güven skoru kalibrasyonu için ve modellemenin sonunda kullanmak. [K; `VK14` §4.1; `VK39` §4.1]
- MUST NOT kalibrasyonu model seçimi, hiperparametre ya da taban çizgisi eşiği seçimi için kullanmak; bu işler eğitim ve doğrulamanındır. [K; `VK14` §4.1]

## 2.3 Yasak alanlar ve satır süzgeci

- MUST girdiyi yalnız izin listesinden kurmak (§5.1). İzin listesinde olmayan her alan yasaktır. [K; `FS14` `source` tamlık kuralı]
- MUST NOT kâhin, etiket ve meta alanlarını girdi yapmak (§5.2). `records_g<N>.npz` bunları da taşır. [K; `PK` §5; `generator/static_core.py` `A_FIELDS`, `B_FIELDS`]
- MUST NOT `record_id`, `group_id`, `split`, `op_id` gibi kimlik alanlarını girdi yapmak; kimlik sütunudur. [K; `GS` `identity_note`]
- MUST S-b kayıtlarında `feasible == 1` ve `se_code == "ok"` süzgecini uygulamak; S-a kayıtlarında `se_code == "ok"`. [K; `GS` `row_filter`; `VK14` §2.4]
- MUST NOT `features_primary` aramak; ekip arşivlerinde yoktur. Yerine `records_g<N>.npz` kullanılır. [K; `PK` §5]
- MUST NOT bara etiketi için `changed_buses` kullanmak; `y_target` / `y_changed` kullan. [K; `VK14` §5.1.9]

## 2.4 Dağıtım ve kapsam

- MUST NOT paketi, arşivleri ya da türevlerini ekip ve Drive dışına dağıtmak. [K; `PK` §5]
- MUST NOT ekip arşivlerini depo içine açmak; depo dışında bir klasöre aç. `verify_locks.py` ekip arşivlerinde geçmez. [K; `PK` §2]
- MUST NOT IEEE14 ve IEEE39 kümelerini birleştirmek ya da sistemler arası tespit edilebilirlik karşılaştırması yapmak. [K; `VK14` §1; `README.md`]
- MUST her sistem için kendi bölme haritasını kullanmak (§6). [K; `PK` §3a]
- MUST NOT model sonucu, başarı ya da güvenlik garantisi iddia etmek; ekip arşivleri bunları taşımaz; kısıtlı klasördeki M1-a ve A6 çıktıları ham kayıttır ve iddia kaynağı değildir. [K; `PK` §5, §8.3]
- MUST her iddiada kanıt türünü belirtmek ([S], [K], [Ö], [A], [E]). [K; `AGENTS.md` kural 4]
- MUST NOT kilitli ya da bayt eşit kopyalanmış dosyaları (`ajan/sema/`, K4 dosyaları) düzenlemek. [K; `PK` §3]
- MUST arşivleri kullanmadan önce SHA-256 ile doğrulamak (§9). [K; `PK` §2]

# 3. Paket düzeni ve arşiv kökleri

## 3.1 Düzen

```
drive_paketi_v1/
  00_OKU_BENI, 01_ALAN_BAGLAMI, 02_IEEE14_VERI_KUMESI,
  03_IEEE39_VERI_KUMESI, 04_KULLANIM_VE_HIJYEN        (.pdf / .md)
  ajan/   AJAN_REHBERI.md  manifest.json  sema/  ornek_yukleme.py
  veri/   ieee14_egitim_dogrulama.zip   ieee14_kalibrasyon.zip
          ieee39_egitim_dogrulama.zip   ieee39_kalibrasyon.zip
          SHA256SUMS.txt
  KISITLI_tam_veri/   (yasak; yalnız yürütücü): ieee14_v2.zip  ieee39_v1_core.zip  ieee39_v1_static_b.zip
                      depo_tam_98832b87.zip  yerel_ekler.zip  SHA256SUMS.txt  KISITLI_OKU_BENI.md
```

[K; `PK` §2]

## 3.2 Arşiv kökleri

- `ieee14_egitim_dogrulama/`, `ieee14_kalibrasyon/`, `ieee39_egitim_dogrulama/`, `ieee39_kalibrasyon/`. Kök altında depo göreli yollar korunur. [K; `PK` §2]
- Eğitim + doğrulama arşivi: 90 eğitim + doğrulama grubunun G dosyaları, K2 `.egitim_dogrulama` türevleri, K2b `.egitim_dogrulama` türevi, K4 dosyaları. [K; `PK` §3]
- Kalibrasyon arşivi: 12 kalibrasyon grubunun G dosyaları, K2 `.kalibrasyon` türevleri, K2b `.kalibrasyon` türevi, K4 dosyaları. [K; `PK` §3]
- Süzülmüş türevler ara ek taşır: `<ad>.egitim_dogrulama.<uzantı>` ya da `<ad>.kalibrasyon.<uzantı>`. Örnek: `s4_cct.egitim_dogrulama.jsonl`. [K; `PK` §2]
- IEEE39 K4 ve şema dosyaları yalnız IEEE39 arşivlerinde, IEEE14 olanlar yalnız IEEE14 arşivlerindedir. [K; `PK` §3a]
- `ornek_yukleme.py` yalnız eğitim + doğrulama arşivini okur. [K; `PK` §2]
- Ekip arşivlerine girmeyenler (X sınıfı): `features_primary.npz`, `t13b_repro_records.npz`, birleşik `attack_log.jsonl`, `join_table.npz`, `strata_ids.npz`, raporlar, denetimler, kilitler, ham dinamik dosyalar. Bir dosya `PK` §3a tablosunda adlı değilse X'tir ve ekip arşivlerinde olmaz; yalnız `KISITLI_tam_veri/` içindeki release zip'lerinde ya da depo arşivinde bulunur. [K; `PK` §3 fail-closed, §8]
- IEEE39 pilot klasörü `runs/ieee39_pilot_v1/` ve geçersiz kılınmış `runs/ieee39_static_a_1e2ab319/` ekip arşivlerine girmez. [K; `PK` kullanıcı kararları, A-D3, A-D5]

## 3.3 Kısıtlı klasör (yasak; bilgi amaçlı)

- `KISITLI_tam_veri/` beş zip taşır: `ieee14_v2.zip`, `ieee39_v1_core.zip`, `ieee39_v1_static_b.zip` (release varlıkları, değiştirilmeden), `depo_tam_98832b87.zip` (commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`'te git'teki bütün dosyalar; IEEE14 dinamik dosyaları, `on_kayit/`, kod, raporlar, `kaynaklar/` ve bayat `TEKNIK_RAPOR.pdf` dahil) ve `yerel_ekler.zip` (yalnız yerelde duran dosyaların §8.3 Y sınıfındakileri (1.784; paket üretim klasörü, eski zip ve release zip kopyaları hariç; kesin sayı manifestte): koşu günlükleri, L-val kuru koşu çıktıları, A6 OOF skorları, geçici sınama/smoke/codetest/kuru koşu klasörleri). `SHA256SUMS.txt` beş zip'i listeler. [K; `PK` §2, §8]
- Hiçbir dosya ajan tarafından açılmaz; yalnız proje yürütücüsü açar (§2.1). [K; `PK` §2]
- `kaynaklar/` altındaki üçüncü taraf belgeler yalnız proje içi kullanım içindir ve yeniden dağıtılmaz. [K; `PK` kullanıcı kararları (A-D7)]
- A6 çıktıları keşif niteliğindedir ve yalnız eğitim OOF skorlarıdır. [E; `PK` §8.3]
- Depo arşivindeki `TEKNIK_RAPOR.pdf` bayattır; `TEKNIK_RAPOR.md` esastır. [K; `PK` §5, §8]

# 4. Dosya türleri ve satır birimleri

## 4.1 Tablo

| Dosya | Sınıf | Satır birimi | Grup kimliği |
|---|---|---|---|
| `records_g<N>.npz` (S-a ve S-b) | G | birinci eksen: bir kayıt | dosya adındaki `<N>` |
| `attack_log_g<N>.jsonl` | G | JSONL satırı | dosya adındaki `<N>` |
| `graph_records_<sa\|sb>_g<N>.npz` | G | birinci eksen: bir kayıt | dosya adındaki `<N>` |
| `labels_loc_<sa\|sb>_g<N>.npz` | G | birinci eksen: bir kayıt | dosya adındaki `<N>` |
| `labels.<..>.json` | K2 | üst düzey sözlük öğesi; anahtar `op_id` | anahtardan `^g(\d+)_` |
| `points.<..>.json` | K2 | `points[]` öğesi | `op_id` alanından `^g(\d+)_` |
| `s4_cct.<..>.jsonl` | K2 | JSONL satırı | `key` alanından `^g(\d+)_` |
| `split_assignment.<..>.json` | K2b | dizi öğesi | `group_id` |
| `constants.json`, `norm_train.json`, `channel_map.json`, şemalar, `graph_static.npz` | K4 | satır yok | yok |

[S; `PK` §3a, §3b]

## 4.2 Ayrıntılar

- `labels.json` anahtarlarının hepsi `op_id`'dir; değerlerde `group_id` ve `split` vardır. `points.json` üst düzeyinde yalnız `points` bulunur; öğede `op_id`, `group_id`, `split` ve (çapa dışında) `parent_id` vardır. [S; `PK` §3a, §3b]
- `s4_cct` anahtarı `key`'dir: IEEE14'te yalnız `op_id`, IEEE39'da `<op_id>|<κ>`. [S; `PK` §3a]
- `record_id = <a|b>:<op_id>:<noise_id>[:<aile>]`; `a` S-a, `b` S-b. Grup: `op_id = record_id.split(":")[1]`, `grup = int(op_id.split("_")[0][1:])`. [S; `GS` `record_id_parse`]
- `record_id`'nin dördüncü parçası `attack_family`'dir ve `c_A`'yı belirler; kimlik sütunudur, girdi değildir. [S; `runs/ieee14_join_v1/schema.json` aktarımı `VK14` §3.4]
- Bir fiziksel noktadan 4 gürültü kaydı vardır; aynı etiketi taşırlar ve bağımsız örnek değildir. [S; `VK14` §2.3]
- `attack_log_g<N>.jsonl` satır alanları (iki sistemde aynı): `record_id`, `family`, `feasible`, `reason`, `n_tries`, `tries` (liste), `first_violation`, `target_magnitude`, `target_buses` (liste), `access_rtus` (liste), `zi_leak` (yalnız `feasible = 1` satırlarda). Satır sayısı grubun S-b kayıt sayısına eşittir. Bu alanların çoğu yasak listededir; girdi yapılmaz. [S; kod sınaması paketi `runs/drive_paket_v1/codetest/`, yalnız eğitim grupları, `ornek_yukleme.py` doğrulaması, 23 Kasım 2026]
- Kayıt dosyası türleri: ölçüm, kestirim ve kâhin dizileri ile `J`, `dos_rate`, `target_magnitude`, `zi_leak` `float64`; maskeler `bool`; sayısal kimlik ve sayaçlar (`group_id`, `noise_id`, `pidx`, `dispatch_id`, `c_A`, `dos`, `feasible`, `iters`, `n_tries`, `dof`, `n_critical`, `observable`, `stealth_pass`, `telemetry_consistent`; IEEE39'da `stealth_pass_cal`) `int64`; `record_id`, `op_id`, `split`, `seed_key`, `parent_record_id`, `topology_id`, `kappa_id`, `se_code`, `attack_family`, `access_model`, `dos_family`, `feasible_reason`, `first_violation`, `target_buses`, `changed_buses`, `access_rtus`, `rtu_lost` metin (`<U`) dizisidir. [S; `generator/static_core.py` :280–294; kod sınaması paketi]
- `points.<..>.json` öğeleri gerçek işletme noktası alanlarını da taşır (`pg`, `qg`, `V`, `th`, `slack_p`, `alpha`, `lj`). Bunlar kâhindir; asla girdi yapılmaz: izin listesinde olmadıkları için yasaktır (tamlık kuralı); `alpha` ayrıca kâhin listesindedir. [S; kod sınaması paketi `runs/drive_paket_v1/codetest/`, yalnız eğitim grupları (G) ve eğitim + doğrulama K2 türevleri, `ornek_yukleme.py` doğrulaması, 23 Kasım 2026]

## 4.3 Kayıt dosyası alan grupları

- Kimlik/meta: `record_id`, `op_id`, `group_id`, `split`, `noise_id`, `pidx`, `dispatch_id`, `seed_key`, `topology_id` (izin listesinde; §5.1), `kappa_id` (izin listesinde; §5.1). [S; `generator/static_core.py` `A_FIELDS`]
- S-b meta: `attack_family`, `access_model`, `dos_family`, `dos_rate`, `rtu_lost`, `feasible`, `feasible_reason`, `n_tries`, `first_violation`, `target_buses`, `changed_buses`, `target_magnitude`, `access_rtus`, `parent_record_id`, `dof`, `n_critical`, `observable`, `stealth_pass`, `telemetry_consistent`, `zi_leak`. [S; `generator/static_core.py` `B_FIELDS`]
- Etiket kategorisi: `c_A`, `mask_true`. `dos` ve `mask_access` meta kategorisindedir. [S; `FS14` `forbid`]
- Kâhin: `z_clean`, `h_true`, `x_true`, `a`, `c`, `x_target`. [S; `FS14` `forbid.kahin`]
- İzinli ölçüm ve kestirim: `z`, `sigma`, `mask_avail`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`. [S; `FS14` `allow`]
- IEEE39 kayıtlarında ayrıca `stealth_pass_cal` vardır; `kappa_id` sütunu IEEE39 kayıt alanlarında listelenmez. [S; `generator/static_core39.py` `A_FIELDS`, `INT_SCALAR`]
- `channel_meta` izin listesindedir ama hiçbir `records_g<N>.npz` dosyasında dizi olarak bulunmaz. Kanal bilgisi `runs/ieee*_graph_v1*/channel_map.json` içindedir: `channels[]` öğeleri `channel`, `index`, `kind`, `mask_col`, `rN_channel`, `rN_col`, `scope`, `sigma_col`, `z_col`, `zi_virtual`. `kappa_id` yalnız IEEE14 kayıtlarında vardır; `stealth_pass_cal` yalnız IEEE39 S-b kayıtlarındadır ve yasak listededir. S-a kayıtlarında `feasible` yoktur; S-b'de `int64`'tür. `se_code` metindir; iki sistemde de `ok` dışında değerler vardır (`unobservable`, `nonconv`; IEEE14 için `VK14` §2.4 ve §5.2). Tam değer kümesi kaynakta sayılmamıştır; satır süzgeci yalnız `se_code == "ok"` koşuludur. [S; kod sınaması paketi `runs/drive_paket_v1/codetest/`, yalnız eğitim grupları, `ornek_yukleme.py` doğrulaması, 23 Kasım 2026]

# 5. Alan sözlüğü

## 5.1 İzin listesi (model girdisi olabilecek alanlar)

- IEEE14, 12 alan: `topology_id`, `kappa_id`, `z`, `sigma`, `mask_avail`, `channel_meta`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`. [K; `FS14` `allow`; `VK14` §3.1]
- IEEE39 birincil, 11 alan: aynı liste, `kappa_id` hariç. IEEE39 ikincil, 12 alan: birincil + `kappa_id` ($\kappa$ başına ikincil etiketler için). Birincil kullanımda `kappa_id` girdi değildir. [K; `FS39` `allow_primary`, `allow_secondary`; `VK39` §3.1]
- Boyutlar IEEE14: `z` 92 kanal, `x_hat` 27, WLS kanalı 82. IEEE39: `z` 229, `x_hat` 77, `r` 209, `r_N` 209, `mask_avail` 229. [S; `LS`; `FS39` `dims`; `VK14` §2.3; `VK39` §2.3]
- Birimler: V, P, Q, Pf, Qf, Pg, Qg per-unit (100 MVA); açı radyan; `r_N` ve `J` boyutsuz. [S; `GS` `units`]
- İzin listesindeki `se_code` aynı zamanda satır süzgecidir (§2.3).

## 5.2 Yasak liste kategorileri

- IEEE14: 103 ad = meta 52 + kâhin 17 + etiket 34. [S; `VK14` §3.1; `FS14` `forbid`]
- IEEE39: 171 ad = meta 53 + kâhin 17 + etiket 34 + $\kappa$ ekli etiket 52 + birincil etiket 15. [S; `VK39` §3.1; `FS39` `forbid`]
- Graf dosyası yasak listesi: 170 ad (iki şemanın birleşimi) + taşınmayan kaynak alanlar `channel_meta`, `kappa_id`, `r`, `se_code`, `topology_id`. [S; `GS` `forbid`, `forbid_categories.not_carried_source`]
- **meta** (örnekler): `record_id`, `op_id`, `anchor_id`, `group_id`, `parent_id`, `load_id`, `dispatch_id`, `noise_id`, `attack_id`, `split`, `seed`, `case_sha`, `generator_version`, `attack_family`, `access_model`, `feasible`, `stealth_pass`, `mask_access`, `pidx`, `band`, `dos`, `dos_family`, `dos_rate`, `rtu_lost`, `telemetry_consistent`, `observable`, `dof`, `n_critical`, `access_rtus`, `target_buses`, `changed_buses`, `target_magnitude`, `parent_record_id`, `seed_key`. [S; `FS14` `forbid.meta`]
- **kâhin:** `alpha`, `load_jitter`, `dispatch`, `slack_pq`, `pf_flags`, `event_type`, `event_bus`, `event_branch`, `event_mw`, `event_rel`, `balance_model`, `x_true`, `h_true`, `z_clean`, `a`, `c`, `x_target`. [S; `FS14` `forbid.kahin`]
- **etiket:** `G`, `G_reason`, `cct_lo`, `cct_hi`, `cct_status`, `had_fail`, `refined_at_theta`, `cct_probes`, `crit_gen`, `margin`, `margin_censored`, `y_star`, `near_flag`, `theta`, `M_min*`, `y_star_sys`, `y_star_200`, `margin_200`, `y_star_sys_200`, `c_A`, `mask_true`, `unit`, `*_cyc` adları. [S; `FS14` `forbid.etiket`]
- **IEEE39 ek:** `y_star_prim`, `y_star_prim_200`, `M_prim_*`, `y_star_sys4`, `prim_incompatible`, `stealth_pass_cal`; κ ekli adlar `<ad>__Line_4@2`, `<ad>__Line_11@6`, `<ad>__Line_17@10`, `<ad>__Line_30@25` biçimindedir. [S; `GS` `forbid_categories`]
- Tam listeler: `ajan/sema/` kopyaları. Bu rehberdeki liste örnektir; yasak olup olmadığı için daima izin listesine bak. [Ö]

## 5.3 Graf alanları

- Düğüm sütunları (20): `z_V`, `mask_V`, `sigma_V`, `z_P`, `mask_P`, `sigma_P`, `z_Q`, `mask_Q`, `sigma_Q`, `xhat_theta`, `xhat_V`, `rN_V`, `rN_P`, `rN_Q`, `z_Pg`, `mask_Pg`, `sigma_Pg`, `z_Qg`, `mask_Qg`, `sigma_Qg`. [S; `GS` `node_columns`]
- Kenar sütunları (8): `z_Pf`, `mask_Pf`, `sigma_Pf`, `rN_Pf`, `z_Qf`, `mask_Qf`, `sigma_Qf`, `rN_Qf`. [S; `GS` `edge_columns`]
- Statik düğüm özellikleri: `is_load`, `is_gen`, `is_slack`, `is_zi`, `shunt_G`, `shunt_B`; kenar: `GHK`, `BHK`, `BH`, `TAP`, `PHI`. [S; `GS`]
- Kayıt başına diziler (`graph_records_<sa|sb>_g<N>.npz`): `record_id`, `x_node`, `x_edge`, `edge_active`, `J`, `iters`. [S; `GS` `allow.graph_records`]
- `graph_static.npz` tam olarak 10 dizi taşır: `edge_attr`, `edge_attr_names`, `edge_index`, `gen_bus`, `line_idx`, `node_attr`, `node_attr_names`, `ref_bus`, `zi_buses`, `zi_channels`. [S; `PK` §4 D5e]
- Pf ve Qf yalnız gönderen (F) uçta ölçülür; kenar yönlüdür. N-1'de kesik hatta `edge_active = 0`; z, $\sigma$, maske ve `r_N` kaynakla aynıdır. [S; `GS` `value_semantics.edge_signals`]
- `x_hat` graf dosyasında kanoniktir; ham `x_hat` kaynak kayıtta kalır. Ref düğümünde `xhat_theta` = 0,0 sabittir. [S; `GS` `value_semantics.x_hat`, `ref_theta`]
- NaN aynen saklanır (DoS'ta `mask_avail = 0`, `z = NaN`, `r_N = NaN`); doldurma yalnız yükleyicide yapılır. Jeneratörsüz düğümlerde `z_Pg`, `z_Qg`, `sigma_Pg`, `sigma_Qg` NaN, `mask_Pg`, `mask_Qg` 0'dır. [S; `GS` `value_semantics.nan_fill`, `structural_absence`]
- Sanal (ZI) kanallarda `z` = 0, $\sigma$ = 1e-4; `norm_train.json` bu kanalları ölçeklemez. [S; `GS` `value_semantics.zi`]
- `norm_train.json` yalnız S-a eğitim bölmesinden, kanal türü başına, `mask_avail = 1` ve sonlu değerlerle hesaplanır; std ddof = 0. [S; `VK14` §3.2]
- Graf satır kümesi: S-a `se_code == "ok"`; S-b `feasible == 1` ve `se_code == "ok"`. [S; `GS` `row_filter`]
- PyG dönüşümü sınanmamıştır; GNN yalnız ön kayıtlı kol olarak girerse geçerlidir, aksi hâlde sonuç [E] sayılır. [S; `GS` `policy.G_A5`; `VK14` §3.2]

## 5.4 Z1-c konum etiketleri

- Dosya: `labels_loc_<sa|sb>_g<N>.npz`. Alanlar: `record_id` (graf dosyasındaki diziyle aynı), `y_target`, `y_changed`, `y_channel`, `bus_label_defined`. [S; `LS` `files.arrays`]
- IEEE14: `y_target`, `y_changed` şekli (n, 14); `y_channel` (n, 92); bara sırası 0 tabanlı; REF indeksi 0. [S; `LS`]
- IEEE39: `y_target`, `y_changed` (n, 39); `y_channel` (n, 229); REF bara 39 = indeks 38. [S; `VK39` §3.3]
- `y_target` birincildir: hedef bara ve $m_b > \varepsilon$; REF içermez. `y_changed` ikincildir: $m_b > \varepsilon$; REF dahil. `y_channel` = `mask_true`. [K; `LS`]
- $m_b = \max(|c_{\theta,b}|, |c_{V,b}|) / \max|c|$; REF barada yalnız V bileşeni; $\varepsilon = 10^{-6}$ göreli. [K; `LS` `epsilon_rule`; `VK14` §3.3]
- `bus_label_defined = false` yalnız C1'de; temiz ve D1/D2'de `true` ve etiketler tümüyle sıfırdır. [K; `LS` `family_rule`]
- C1'de `c` sıfır vektördür; yalnız `y_channel` anlamlıdır. [K; `LS` `family_rule.C1`]
- `y_channel` "tespit edilebilir" bayrağı taşımaz (kritik kanallar). [S; `VK14` §5.3.5]
- Konum etiketleri model girdisi değildir. [S; `FS14` `forbid.etiket`]

## 5.5 DSA etiket alanları

- DSA etiketi, fiziksel işletme noktasına aittir ve arıza senaryosu $\kappa$ için kritik temizleme süresi CCT'den hesaplanır; $y^* = 1$ güvenli (CCT $\geq \theta$), $y^* = 0$ güvensiz. [K; `VK14` §2.2; `VK39` §2.2]
- $\theta = 250$ ms (birincil), $\theta_s = 200$ ms (ikincil). $\theta$ çalışma varsayımıdır, standarttan türetilmemiştir. [K; `VK14` §2.2]
- Etiket dosyasında CCT, $\theta$ ve marj periyot birimindedir ($\theta$ = 15 periyot = 250 ms; $\theta_s$ = 12 periyot); `s4_cct.jsonl` ham günlüğü saniyedir. [K; `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` :236; `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` :24]
- Etiket alan adları (şemada `etiket` kategorisi): `y_star`, `cct_lo`, `cct_hi`, `cct_status`, `had_fail`, `refined_at_theta`, `cct_probes`, `crit_gen`, `margin`, `margin_censored`, `near_flag`, `y_star_sys`, `M_min`, `y_star_200`, `margin_200`, `y_star_sys_200`, `G`. [S; `FS14` `forbid.etiket`] `labels.<türev>.json` değer şeması: IEEE14'te `y_star`, `cct_lo_cyc`, `cct_hi_cyc`, `cct_status`, `had_fail`, `refined_at_theta_cyc`, `theta_cyc`, `margin_cyc`, `margin_censored`, `near_flag`, `y_star_sys`, `M_min_cyc`, `M_min_censored`, `M_min_partial`, `theta_s_cyc`, `y_star_200`, `margin_200_cyc`, `y_star_sys_200`, `M_min_200_cyc`, `G`, `unit`, `split`, `group_id`. IEEE39'da κ başına alanlar `<ad>__<κ>` biçimindedir (κ ∈ {`Line_4@2`, `Line_11@6`, `Line_17@10`}; ayrıca `kappa_incompatible__<κ>`); birincil etiket `y_star_prim` (S\*), ayrıca `M_prim_cyc`, `y_star_prim_200`, `M_prim_200_cyc`, `prim_incompatible`, `M_prim_censored`, `M_prim_partial`, `y_star_sys4`. Etiketsiz `op_id`'ler (olay noktalarının bir kısmı) `labels` içinde yoktur; DSA kapsamı `G` ile süzülür. Alan adlarındaki `_cyc` birimi periyottur. [S; kod sınaması paketi `runs/drive_paket_v1/codetest/`, yalnız eğitim grupları (G) ve eğitim + doğrulama K2 türevleri, `ornek_yukleme.py` doğrulaması, 23 Kasım 2026]
- `cct_status` değerleri: `ok`, `below_range`, `above_range`, `fail_partial`, `fail_none`. [S; `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` :193]
- Belirsiz etiket analize girmez. [S; `VK14` §2.2]
- IEEE14: tek $\kappa_1$ = Line_1 @ bara 1; sistem düzeyi alanlar $\kappa_1$ ile özdeştir. [K; `VK14` §2.2; `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` :174]
- IEEE39: birincil etiket S\* = {Line_17@10, Line_4@2} birleşimi (`y_star_prim`); biri güvensizse nokta güvensiz. $\kappa$ başına etiketler ikincildir. Dondurulmuş $\kappa$: Line_4@2, Line_11@6, Line_17@10; Line_30@25 elendi. [K, S; `VK39` §2.2]
- IEEE39 kritik makineler: Line_4@2 → 30, Line_11@6 → 32, Line_17@10 → 32; yani iki makine (30 ve 32). [S; `VK39` §2.2; `on_kayit/ieee39_freeze.json`]
- DSA kapsamı $G = 1$ noktalardır; her etiket dosyasındaki 50 N-1 noktası $G = 0$'dır ve ön kayıtta $G$ ile süzülür. [S; `VK14` §3.4]
- Bu alanların hiçbiri model girdisi değildir. [S; `FS14`; `FS39`]

# 6. Bölme haritası nasıl kullanılır (sistem başına ayrı)

1. Sistem başına ayrı harita kullan; IEEE14 haritasını IEEE39'a uygulama. Test grupları iki sistemde farklıdır. [K, S; `PK` §3a; `VK39` §4.1]
2. Her sistemde 72 eğitim, 18 doğrulama, 12 kalibrasyon, 18 test grubu vardır; bant başına 24/6/4/6. [S; `VK14` §4.1; `VK39` §4.1]
3. Harita iki parçadır: ana 60 grup ve ek 60 grup (grup 60–119).
   - IEEE14: `runs/full_v1/split_assignment.egitim_dogrulama.json` ve `runs/full_v1_ext_1342feda/split_assignment.egitim_dogrulama.json`. [K; `PK` §3a]
   - IEEE39: `runs/ieee39_full_v1/` ve `runs/ieee39_full_v1_ext_297bb456/` altında aynı ad. [K; `PK` §3a]
4. Kaydın grubunu dosya adındaki `<N>`'den ya da `record_id`'den çıkar (§4.2). Grubun `split` değerini haritadan oku.
5. `*_egitim_dogrulama` haritası bütün grupları gösterir; kalibrasyon ve test gruplarında yalnız `group_id`, `band`, `split` bulunur. Bunları yalnız dışlama için kullan. [K; `PK` §3b]
6. Eğitim bölmesi: model parametreleri ve taban çizgisi eşikleri. Doğrulama: hiperparametre ve model seçimi. Kalibrasyon: yalnız güven skoru kalibrasyonu, modellemenin sonunda, M1'de açılmaz. Test: ön kayıttan sonra bir kez. [K; `VK14` §4.1; `VK39` §4.1]
7. Bölme ve resampling birimi gruptur; satır düzeyinde bölme yapma. [K; `VK14` §4.1]
8. `split` alanı değerleri `train`, `val`, `cal`, `test` biçimindedir (kayıtlarda, K2b türevlerinde ve `labels`/`points` türevlerinde). [S; kod sınaması paketi `runs/drive_paket_v1/codetest/`, yalnız eğitim grupları (G) ve eğitim + doğrulama K2 türevleri, `ornek_yukleme.py` doğrulaması, 23 Kasım 2026]
9. Özgün bölme dosyası SHA'ları (referans; türevlerin SHA'sı farklıdır):
   - IEEE14 ana `d7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f`; ek `a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5`. [S; `VK14` §4.1]
   - IEEE39 ana `6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17`; ek öneki `0b7340f8…`. [S; `VK39` §4.1]
10. IEEE39 kalibrasyonu S-a39 ve S-b39 üretiminde «test dışı» havuza dahildir; büyüklük havuzu doğrulama ve kalibrasyon değerlerinden de kurulmuştur. [K; `VK39` §4.1, §5.1.7]

# 7. Sayımlar

## 7.1 Ortak

- Grup: 72 eğitim / 18 doğrulama / 12 kalibrasyon / 18 test; toplam 120; her sistemde 3.600 nokta ve 3.100 DSA anahtarı. [S; `PK` §4 D4; `VK14` §4.1]
- Grup başına 30 nokta; çapa başına 6 nokta. $G = 1$ nokta toplamı 3.000; koşu başına `labels` G = 1 kısmı 25 × 60 = 1.500. [S; `VK14` §2.2; `PK` §4 D4]
- Koşu başına dinamik K2 satırları: `points` 1.800 (30 × 60); `labels` 1.550 (1.500 G = 1 + 50 N-1); IEEE14 `s4_cct` 1.550; IEEE39 `s4_cct` 4.641 (ana) ve 4.637 (ek). [S; `PK` §4 D4]
- Bölme başına: `points` = 30 × grup sayısı; `labels` G = 1 kısmı = 25 × grup sayısı. [S; `PK` §4 D4]
- G dosyaları: eğitim + doğrulama 90 grup × 7 desen = 630; kalibrasyon 12 × 7 = 84; sistem başına. [S; `PK` §4 D4]
- Release dosya sayısı: IEEE14 847; IEEE39 1.092 (core 840 + static_b 252). [S; `PK` §3a; `VK39` §7]
- S-a: 3.600 × 4 = 14.400 kayıt; S-b: 9 aile, 129.600 türev. [S; `VK14` §2.3, §2.4; `VK39` §2.3, §2.4]

## 7.2 Bölme × aşama (yalnız sayım)

| Sistem | Bölme | S-a satır | S-a satır kümesi | S-b satır | S-b satır kümesi |
|---|---|---|---|---|---|
| IEEE14 | eğitim | 8.640 | 8.640 | 77.760 | 69.157 |
| IEEE14 | doğrulama | 2.160 | 2.160 | 19.440 | 17.286 |
| IEEE14 | kalibrasyon | 1.440 | 1.440 | 12.960 | 11.519 |
| IEEE14 | test | 2.160 | 2.160 | 19.440 | 17.300 |
| IEEE39 | eğitim | 8.640 | 8.640 | 77.760 | 70.064 |
| IEEE39 | doğrulama | 2.160 | 2.160 | 19.440 | 17.525 |
| IEEE39 | kalibrasyon | 1.440 | 1.440 | 12.960 | 11.683 |
| IEEE39 | test | 2.160 | 2.160 | 19.440 | 17.528 |

[S; `VK14` §4.1; `VK39` §4.1]

## 7.3 Dışa aktarılan kümeler

- IEEE14: S-a 14.400; S-b dışa aktarılan 115.262 (129.600'den). [S; `VK14` §2.4]
- IEEE39: S-a 14.400; S-b dışa aktarılan 116.800 (129.600'den); `feasible = 0` olan 12.236. [S; `VK39` §2.4]
- Eğitimde dışa aktarılan toplam: IEEE14 77.797; IEEE39 78.704. [S; `VK14` §5.3.1; `VK39` §5.3.1]
- Eğitim sınıf önseli IEEE14: temiz, C1, C2-F, C2-R, C2-V, C2o, C3 → 51.906 satır, `c_A = 1` 43.266 (%83,4); D1, D2, D3 → 25.891 satır, 8.640 (%33,4). IEEE39: 53.119 / 44.479 (%83,7) ve 25.585 / 8.638 (%33,8). [S; `VK14` §5.3.1; `VK39` §5.3.1]
- Eğitimde dışa aktarılmayan, IEEE14: C2-R 8.316, C3 258, D1 11 + 9, D2 9. IEEE39: C2-R 6.662, C3 699, D1 68 + 99, D2 1 + 165, D3 1 + 1. [S; `VK14` §2.4; `VK39` §2.4]
- Uygulanabilir C2-R: IEEE14 eğitim 324, doğrulama 67, kalibrasyon 50 (441); IEEE39 eğitim 1.978, doğrulama 497, kalibrasyon 328 (2.803). [S; `VK14` §5.1.3; `VK39` §5.1.3]
- Boş `y_target` (IEEE39): 699 kayıt, hepsi C2-V (eğitim 424, doğrulama 87, kalibrasyon 72, test 116; test yalnız sayım). [S; `VK39` §3.3]
- Test için yalnız sayım yazılır; değer yazılmaz. [K; `PK` §3b]

# 8. Bilinen sınırlar

Her satır bir sınırı tek cümleyle yazar; ayrıntı için `02_IEEE14_VERI_KUMESI` ve `03_IEEE39_VERI_KUMESI` §7.

## 8.1 IEEE14, `VK14` §5.3

- B14-1 [S; `VK14` §5.3.1; çıkarım]: Eğitimde maske doluluğu pozitif önselini yaklaşık 50 puan kaydırır (%83,4 ve %33,4); «yalnız maske» tabanı ile birlikte raporla.
- B14-2 [S; `VK14` §5.3.2; çıkarım]: `stealth_pass` sinsiliği ayırmaz; C2-F/C2-V/C2o/C3 geçme oranı ≈ 0,815, temizle aynı.
- B14-3 [S; `VK14` §5.3.3; kod okuması, etki ölçülmedi]: Sinsi saldırının büyüklüğü eşlenir, yönü eşlenmez; bir model C2/C3'ü bu farktan ayırabilir.
- B14-4 [S; `VK14` §5.3.4; çıkarım]: C2-R kayıtları 3–4 RTU erişimiyle gizlenebilen hedeflerdir; sonuçlar koşullu dağılımdır.
- B14-5 [S; `VK14` §5.3.5]: $\Omega_{ii} \leq 10^{-10}$ olan kanallarda `r_N` = 0; saldırı yapısal olarak tespit edilemez; test dışı `n_critical` $\geq$ 1: D1 44, D2 278, D3 0.
- B14-6 [S; `VK14` §5.3.6; çıkarım]: Slack P etiketi AUC 0,994–0,995 ile ayırır; DSA görevi pratikte eşik kalibrasyonudur.
- B14-7 [Ö; `VK14` §5.3.7]: İki öneri vardır: test ayrı varlık olarak paketlenmeli, SHA listelerine bölme sütunu eklenmeli. Paket test gruplarını ekip arşivlerine koymaz, testi ayrı varlık olarak paketlemez (`PK` A-D1); release SHA listelerinde bölme sütunu yoktur.

## 8.2 IEEE39, `VK39` §5.3

- B39-1 [S; `VK39` §5.3.1; çıkarım]: Maske doluluğu pozitif önselini yaklaşık 50 puan kaydırır (%83,7 ve %33,8).
- B39-2 [S; `VK39` §5.3.2]: $\theta_s$ = 200 ms ikincil etiketi Line_4@2 ve Line_11@6'da dejeneredir (0 güvensiz); yalnız Line_17@10'da bilgilidir.
- B39-3 [S; `VK39` §5.3.3; kod okuması, etki ölçülmedi]: Sinsi saldırının yönü eşlenmez.
- B39-4 [S; `VK39` §5.3.4; çıkarım]: C2-R (%22,9) 8–11 RTU erişimiyle gizlenebilen hedeflerdir.
- B39-5 [S; `VK39` §5.3.5]: Kritik kanallarda `r_N` = 0; test dışı `n_critical` $\geq$ 1: D1 835, D2 302, D3 51.
- B39-6 [Ö; `VK39` §5.3.6]: İki öneri vardır: test ayrı varlık olarak paketlenmeli, SHA listelerine bölme sütunu eklenmeli. Paket test gruplarını ekip arşivlerine koymaz, testi ayrı varlık olarak paketlemez (`PK` A-D1); release SHA listelerinde bölme sütunu yoktur.

## 8.3 Ortak iddia sınırları (`VK14` §5.1, `VK39` §5.1)

- IEEE14 sonuçları tek kritik makineli IEEE14 içindir. [S; `VK14` §5.1.1, §5.1.5]
- IEEE39 sonuçları ANDES `ieee39_full` varyantı ve iki kritik makine (30, 32) içindir; pilot taban ölçütü geçmemiştir. [S; `VK39` §2.2, §5.1.1]
- $\sigma$ ve $\theta$ çalışma varsayımıdır; saldırı modeli statiktir ve tek anlık görüntüdür. [S; `TR` §11]
- Temiz kayıtların IEEE14'te %18,5'i, IEEE39'da eski testte %37,2'si klasik kötü veri testini geçemez. [S; `VK14` §5.1.1; `VK39` §5.1.1]
- `changed_buses` sayısal kalıntı içerir ve REF'i dışlar; `y_target`/`y_changed` kullan. [S; `VK14` §5.1.9; `VK39` §5.1.9]
- Kaynak kayıttaki `x_hat` kanonik olmayabilir; graf dosyasındaki kanoniktir. [S; `VK14` §5.1.2; `VK39` §5.1.2]
- Büyüklük havuzu doğrulama ve kalibrasyon değerlerini de içerir (2.040 öğe). [K, S; `VK14` §5.1.7; `VK39` §5.1.7]
- IEEE14'te L-val yoktur. IEEE39'da L-val yalnız eğitim bölmesindeki 100 güvenli S\* etiketini (Line_4@2 57, Line_17@10 43) sınadı: çevrilme 0, kesin üst %95 sınır %3,0. Bu sınır popülasyon için değildir. Line_11@6 doğrulanmadı. Ters yön yalnız zayıf kanıtla sınandı (K = 20, üst sınır %15). 2 birimde CCT sınırı yeniden üretilemedi. `cct_lo` ve marj regresyon hedefleri doğrulanmamıştır. [S; `VK39` §6, §5.2]
- IEEE39 dinamik şema 4, statik şema 3 $\kappa$ listeler; «$\kappa$ ekli etiket 52» = 4 × 13. [S; `VK39` §3.1]
- Sistemler arası tespit edilebilirlik karşılaştırması yapılmaz. [K; `VK14` §1]

# 9. Doğrulama

- İki `SHA256SUMS.txt` vardır: `veri/` altındaki dört ekip zip'i ve `KISITLI_tam_veri/` altındaki beş zip (üç release zip'i, depo arşivi, yerel ekler). Arşivi açmadan önce `veri/SHA256SUMS.txt` ile doğrula. [K; `PK` §4 D6]
- `ajan/manifest.json`, `SHA256SUMS` ve arşiv içerikleri birebir eşleşmelidir; manifest commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e` ve arşiv SHA'larını taşır. [K; `PK` §4 D6]
- Beklenen ekip arşivi SHA'ları: `415d795859a6574ddc8ca01033fd9dd08ba171fb7f408c4c2787910e28b9769d`, `3701f3ce91acb95b93f202496d846f9fe2d866220de5714e587a9909e5abc770`, `a5d043f3b8420829a45da92bec293b5a541ecbdd5e3963af0df27c65e79d7dc5`, `6b9eeb3e4887375236ccec552e2027209d9d7428cd6957e1827aa3138a50f481`.
- Release zip SHA'ları: `ieee14_v2.zip` `15cbd95972e9eee12fa05b0339d8a758f4691bf93bb6ab64785d4503bc2b2076`; `ieee39_v1_core.zip` `6e0e93cb5f4abbb139756b20c952dadad579640f9f577c74e37bd1c63bbb29ae`; `ieee39_v1_static_b.zip` `d788b0db063528c7a1dae766779a3bab6880f2326a2f77ffc5b3617aee98ad19`. Bu dosyalar yasak klasördedir; yalnız yürütücü karşılaştırır. [S; `VK14` §7; `VK39` §7]
- Şema SHA'ları: `feature_schema_1.3.0.json` `b6cc2516a744b70edee18aa467c814291b793a244690ecc3061c88b6af325c5e`; `feature_schema_ieee39_1.3.0.json` `a0c2fe83c0293960b15a719a28ed51943cb94431e2095dd929ca4ff6c425c7fb`. [S; `VK14` §3.1; `VK39` §3.1]
- `verify_locks.py` ekip arşivlerinde geçmez. [K; `PK` §2]
- Beklenen dosya sayıları: eğitim + doğrulama 630, kalibrasyon 84 (G), sistem başına. [S; `PK` §4 D4]
- Eğitim + doğrulama arşivinde test grubu ve kalibrasyon grubu dosyası olmamalıdır. Bulursan dur ve proje yürütücüsüne bildir; dosyayı açma. [K; `PK` §4 D5a]
- `norm_train.json`: `groups` eğitim kümesinin altkümesidir; `scope` `S-a train only` ile başlar. [S; `PK` §4 D5e]
- `constants.json` üst düzey anahtar sayısı IEEE14'te 50, IEEE39'da 56'dır. [S; `PK` §4 D5e]
- Örnek yükleme: `ajan/ornek_yukleme.py` yalnız eğitim + doğrulama arşivini okur. [K; `PK` §2]

# 10. Sık hatalar

- `features_primary` aramak. Ekip arşivlerinde yok; kimliksizdir ve test satırlarını içerir. Kullan: `records_g<N>.npz` + süzgeç `feasible == 1` ve `se_code == "ok"`. `records_g<N>.npz` dışa aktarılmayan kayıtları da taşır (S-b 129.600; dışa aktarılan 115.262 ya da 116.800). [K; `PK` §5]
- Yasak alanları girdi yapmak (`c_A`, `mask_true`, `a`, `x_true`, `z_clean`, `attack_family`, `feasible`, `stealth_pass`, kimlik alanları, DSA etiketleri). Kullan: yalnız izin listesi. [K; `FS14`]
- `changed_buses`'ı bara etiketi sanmak. Kullan: `y_target` / `y_changed`. [K; `VK14` §5.1.9]
- IEEE14 `stealth_pass`'ı sinsilik katmanı sanmak. Temiz kayıtların %18,5'i testi geçemez; sinsi saldırıların geçme oranı ≈ %81,5'tir. Taban birlikte verilir. IEEE39'da `stealth_pass_cal` kullan. [K; `VK14` §5.1.1, §5.3.2; `VK39` §3.1]
- Maske kısa yolu: `mask_avail` doluluğu sınıf önselini kaydırır; D3'te saldırılan kanallar kayıptan muaftır. «Yalnız maske» taban çizgisini ve tam maskeli altkümeyi raporla. [K; `VK14` §5.3.1; `VK39` §5.3.1; çıkarım]
- D1/D2'yi pozitif saymak. D1/D2 negatif sınıftadır (`c_A = 0`, `dos = 1`); temiz değildir (temiz: `c_A = 0` ve `dos = 0`). D3 `c_A = 1`, `dos = 1`. [K; `VK14` §2.4]
- Satır düzeyinde bölmek. Grup bölme birimidir; 4 gürültü kaydı bağımsız değildir. [K; `VK14` §2.3, §4.1]
- IEEE14 haritasını IEEE39'a uygulamak ya da iki sistemi birleştirmek. [K; `PK` §3a]
- Dinamik ve statik IEEE39 şemasını karıştırmak ($\kappa$ 4 ya da 3); birincil etiket S\*'dır, tek $\kappa$ değil. [K; `VK39` §3.1, §2.2]
- Türev dosya adını özgün ad sanmak: `labels.egitim_dogrulama.json` ≠ kilitli `labels.json`; K2b türevinin SHA'sı özgün dosyadan farklıdır. [K; `PK` §2, §3b]
- Arşivi depo içine açmak. Kullan: depo dışı klasör; doğrulama SHA256SUMS ve manifest ile. [K; `PK` §2]
- Kalibrasyon ya da test bulunduğunu varsayıp değer aramak. Ekip arşivlerinde test yoktur; kalibrasyon yalnız ayrı arşivdedir. [K; `PK` §2, §3]
- Model sonucu ya da hedef başarısı iddia etmek. M1-a yalnız ön sonuç; M1-b koşulmadı; hedefler bulgu değildir. [K; `VK14` §5.2; `README.md`]
- `y_channel` ile saldırının tespit edilebilirliğini eşitlemek: kritik kanallarda tespit yapısal olarak mümkün değildir. [K; `VK14` §5.3.5; `VK39` §5.3.5]
