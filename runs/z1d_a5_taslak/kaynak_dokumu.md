# Z1-d A5-1 kaynak dökümü (veri kartları taslağı)

**Tarih:** 14 Kasım 2026. **Kapsam:** `VERI_KARTI_IEEE14.md` ve `VERI_KARTI_IEEE39.md` taslak v0.1; `DATA_MANIFEST.md` ve `README.md` Durum tablosu. Bu belge bağımsız olgu denetimine (A5-3) girdidir. A5-3 sonrasındaki düzeltmelerle ve A5-4 gate'inin R-x metinleriyle eklenen sayıların kaynakları §2 ve §3 tablolarının sonundaki satırlardadır.
**Yazım ilkesi:** kartlara girmiş her sayı ve SHA aşağıdaki kaynaklardan alınmıştır; hiçbir yeni istatistik hesaplanmamıştır. Aritmetik işlem yalnız toplam/fark kontrolüdür ve ayrıca belirtilir.

## 0. Erişim beyanı

- Okunan dosya türleri: `*.md` (kartlar, planlar, DURUM, teknik rapor, README, manifest), kilit ve şema JSON'ları (`on_kayit/analiz_kumesi_kilidi_*.json`, `feature_schema*.json`), koşu klasörlerindeki `report.json`, `manifest.json`, `graph_schema_1.0.json`, `channel_map.json` ve `on_kayit/ieee39_freeze.json`.
- **Açılmayan dosyalar:** `*.npz`, `records_*`, `labels*.json`, `points.json`, `features_primary.npz`, `attack_log*.jsonl`, `graph_*` npz, `join_table.npz`, `labels_loc_*`, `strata_ids.npz`. Bunların yalnız adı, boyutu ve git izleme durumu `ls`, `du`, `os.stat` (`st_size`) ve `git ls-files` ile listelendi.
- SHA-256 yalnız `on_kayit/analiz_kumesi_kilidi_*.json` ve `on_kayit/DEGERLENDIRME_KATMANLARI_*.json` dosyaları için hesaplandı (E: ve C: kopyaları karşılaştırıldı). Ek olarak dört `feature_schema*.json` dosyasının SHA'sı kontrol amacıyla hesaplandı (veri değil, şema; kartta yalnız kilitlerde de bulunan iki değer kullanıldı: `b6cc2516…`, `a0c2fe83…`).
- `python` yalnız `C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe -B` ile ve yalnız JSON okuma, SHA ve tablo denetimi için kullanıldı. Hiçbir kilit, `on_kayit/` dosyası, `generator/` ya da `docs/DURUM.md` değiştirilmedi.
- Bu belgede "DURUM n" `docs/DURUM.md` satır numarasıdır (14 Kasım 2026 durumu).

## 1. Bölüm → kaynak dosyalar

| Kart bölümü | Kaynaklar |
|---|---|
| Başlık, sürüm | `git log` (taslak sırasında HEAD değişti; sabit HEAD yazılmadı); `plan_taslak/Z1D_A5A6_PLANI.md` §2 (U-A5-1) |
| §1 Amaç ve kapsam | `README.md`; `TEKNIK_RAPOR.md` §1, §2, §11; `runs/full_v1/manifest.json`; `runs/ieee39_full_v1/manifest.json`; `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` §0 |
| §2 Üretim süreci | `TEKNIK_RAPOR.md` §2–§6; `on_kayit/EK_S_STATIK_TEMIZ.md` §1–§3; `on_kayit/EK_Sb_SIBER_TUREVLER.md` §2, §3.4; `runs/*/manifest.json`, `runs/*/report.json`; `on_kayit/ieee39_freeze.json`; `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md`; DURUM 119, 151, 167, 191–198, 242, 253, 301, 428, 526, 567, 609 |
| §3.1 Düz özellikler | `feature_schema.json`, `feature_schema_1.3.0.json`, `feature_schema_ieee39.json`, `feature_schema_ieee39_1.3.0.json`; `runs/*_graph_v1*/graph_schema_1.0.json` |
| §3.2 Graf | `runs/ieee14_graph_v1/` ve `runs/ieee39_graph_v1_88d748d4/` (`graph_schema_1.0.json`, `channel_map.json`, `report.json`); `kilit_G`; `on_kayit/GRAF_URETIM_KARTI_G1b.md` §8a; `plan_taslak/GRAF_VERI_EKI_PLANI.md` §5; DURUM 618–655 |
| §3.3 Yerelleştirme | `on_kayit/Z1C_TANIM_KARTI.md` §2–§3; `kilit_Z1c`; DURUM 691–721 |
| §3.4 Birleştirme tablosu | `on_kayit/Z1D_BIRLESTIRME_KARTI.md` §3, §6; `kilit_Z1d`; DURUM 853–981 |
| §4.1 Bölmeler | `kilit_kök` (`analysis_set`, `sha256`); `kilit_Z1d` `counts`; DURUM 151, 167, 197 |
| §4.2 Z1-a | `on_kayit/Z1A_KOSU_KARTI.md` §1, §4; `kilit_Z1a`; DURUM 672–686 |
| §4.3 Z1-b | `on_kayit/Z1B_TANIM_KARTI.md` §1–§3; `kilit_Z1b`; DURUM 722–852 |
| §4.4 Test hijyeni | `AGENTS.md` kural 1; kilitler (G madde 8–9; Z1a 6; Z1d 3, 7, 8, 10); DURUM 638, 912–925 |
| §5 Bilinen sınırlar | `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` A5 listesi; `README.md` iddia sınırları; `TEKNIK_RAPOR.md` §3.5, §4.2, §11; `kilit_Sa`, `kilit_Sb`, `kilit_Z1b`, `kilit_Z1c`, `kilit_Z1d`; `runs/*static_b*/report.json`; `runs/ieee39_ba3/` (DURUM 283 aracılığıyla); DURUM 438–448, 478–500 |
| §6 Etiket güveni | `kilit_kök` IEEE39 `label_validation`; DURUM 167, 191, 192, 428–500; `on_kayit/IEEE39_KOSU_KARTI_LVAL.md` (SHA DURUM 463) |
| §7 Dağıtım | `DATA_MANIFEST.md`; `.gitignore`; `.git/info/exclude`; `git ls-files`; disk listesi (`ls`, `du`); DURUM 286–288, 654, 687, 851, 964 |
| §8 Etik ve lisans | `plan_taslak/Z1D_A5A6_PLANI.md` §2 (U-A5-2, U-A5-4); `README.md` gizlilik notu; `kaynaklar/` |
| §9 SHA ve kilit listesi | Kilit dosyalarının disk SHA'ları (§3.1); kilitlerin `card_sha256`, `card_def_sha256`, `summary_sha256`, `plan_sha256` alanları |
| §10 Eşleme tablosu | Her kilidin `open_items` dizisi (§3.2); `on_kayit/GRAF_URETIM_KARTI_G1b.md` §8a; `plan_taslak/Z1D_A5A6_PLANI.md` §2 |
| DATA_MANIFEST eki | `ls`, `du -sm`, `os.stat` (`st_size` toplamı), `git ls-files`, `.git/info/exclude`, `.gitignore`; C: klonu disk listesi; SHA karşılaştırması (§3.1) |
| README Durum tablosu | DURUM (son girişler 4 Kasım, 8–14 Kasım); kilitler |

Kısaltmalar: `kilit_G` vb. kartlardaki gibidir: IEEE14 `on_kayit/analiz_kumesi_kilidi_ieee14_ek_<G|Sa|Sb|Z1a|Z1b|Z1c|Z1d>.json`, IEEE39 `on_kayit/analiz_kumesi_kilidi_ieee39_ek_<G|Sa39|Sb39|Z1a|Z1b|Z1c|Z1d>_88d748d4.json`; `kilit_kök` = `analiz_kumesi_kilidi_ieee14.json` / `analiz_kumesi_kilidi_ieee39.json`.

## 2. Sayı ve SHA kaynakları: IEEE14 kartı

| Kartta | Değer | Kaynak (dosya ve anahtar/satır) |
|---|---|---|
| §1 | vaka SHA `ed5a7551…bc137` | `runs/full_v1/manifest.json` `case_sha`; aynı `runs/static_b_0411896d/report.json` `manifest.case_sha` |
| §1 | 14 bara, 20 dal, 5 jeneratör | `TEKNIK_RAPOR.md` §2 |
| §1, §2.5 | 120 grup, 3.600 nokta, 14.400, 129.600, 115.262 | `kilit_Z1d` `n_table_rows`, `rows`, `rows_in_row_set`; `kilit_kök` `analysis_set.n_groups`; `runs/static_b_0411896d/report.json` `n_records`, `n_export`; `runs/static_a_0411896d/report.json` `n_records`; `kilit_Z1b` `rows_total` |
| §2.1 | ANDES 2.0.0, Python 3.12.10, numpy 2.3.5 | `runs/static_b_0411896d/report.json` `manifest.andes/python/numpy`; `runs/full_v1/manifest.json` |
| §2.1 | gen_core SHA `2dae1641…808829` | `runs/static_b_0411896d/report.json` `manifest.gen_core_sha` |
| §2.1 | sürümler `be3f2970…`, `1342feda…`, `0411896d…` | `runs/full_v1/manifest.json` `generator_version`; `runs/full_v1_ext_1342feda/manifest.json`; `kilit_Sa` `generator_version` |
| §2.1 | zaman adımı 1/120 s | `TEKNIK_RAPOR.md` §2 |
| §2.2 | G = 1 nokta 3.000 | DURUM 151 ("3.600 nokta (G = 1: 3.000)") |
| §2.2 | α ∈ [0,9; 1,2], ±%5, 5 dağılım, çapa başına 6 nokta | `TEKNIK_RAPOR.md` §3.1–§3.2 |
| §2.2 | ek koşu tohum 20261103 | DURUM 151; `kilit_Z1a` `source_files` (`on_kayit/split_assignment_ext.json`) |
| §2.2 | TDS 16.117 ve 16.361 | DURUM 167 (ana: `success = true`, 16.117 TDS), DURUM 191 (ek: 16.361 TDS), DURUM 192 ("TDS yeniden sayımı 16.117 / 16.361") |
| §2.2 | kilit zamanı 2026-11-02 09:32:01 | `kilit_kök` `locked_at` |
| §2.2 | κ1, [20; 500] ms, 5 ms, 180° | `TEKNIK_RAPOR.md` §3.3, §3.5 |
| §2.2 | θ = 250 ms, θ_s = 200 ms | `runs/full_v1/manifest.json` `theta`, `theta_s` |
| §2.2 | T15 424 ve 460 | DURUM 167 ("T15 424 denetim, 0 tutarsızlık"); DURUM 191 ("T15 460 denetim, 0 tutarsızlık") |
| §2.3 | 4 örnek, 338,1 s, tohum 20261031 | `runs/static_a_0411896d/report.json` `wall_s`, `manifest.seed`; `TEKNIK_RAPOR.md` §5 |
| §2.3 | 92 kanal, 82 WLS | `runs/ieee14_graph_v1/channel_map.json` `n_channels`, `n_wls` |
| §2.3 | σ değerleri; bara 7 sanal; 80+2 | `on_kayit/EK_S_STATIK_TEMIZ.md` §3 |
| §2.3 | durum 27 | `on_kayit/Z1C_TANIM_KARTI.md` §3 (N_ST = 27); `TEKNIK_RAPOR.md` §4.2 |
| §2.3 | T2 3.600/3.600; audit 9/9 | DURUM 242 |
| §2.4 | aile tablosu | `on_kayit/EK_Sb_SIBER_TUREVLER.md` §2 |
| §2.4 | 2 Kasım 19:27–22:24, 10.616,6 s | DURUM 253; `runs/static_b_0411896d/report.json` `wall_s` |
| §2.4 | 77.760 / 19.440 / 12.960 / 19.440 | `runs/static_b_0411896d/report.json` `by_split` |
| §2.4 | eğitimde dışa aktarılmayan: C2-R 8.316; C3 258; D1 11 ve 9; D2 9 | `runs/ieee14_graph_v1/report.json` `stages.b.splits.train.excluded` |
| §2.4 | T13b-b 10 çapa 360 kayıt fark 0; T16; S-T0 | `runs/static_b_0411896d/report.json` `tests.T13b_b`, `tests.T16`, `tests.S_T0` |
| §2.4 | tekrarlanabilirlik: gate 120 grup skaler alan, 8 grup 8.640 kayıt | DURUM 253 |
| §3.1 | allow 12; forbid 103 (52/17/34) | `feature_schema_1.3.0.json` `allow`, `forbid` (sayım) |
| §3.1 | şema SHA `b6cc2516…c5e` | `kilit_Sa` / `kilit_Sb` `feature_schema_sha` |
| §3.1 | `record_id` biçimi | `runs/ieee14_graph_v1/graph_schema_1.0.json` `record_id_parse` |
| §3.2 | 20 düğüm, 8 kenar sütunu; statik özellikler; yasak 170 | `runs/ieee14_graph_v1/graph_schema_1.0.json` `node_columns`, `edge_columns`, `allow.*_static_columns`, `forbid` (sayım) |
| §3.2 | canon: eğitimde 0 değişen | `runs/ieee14_graph_v1/report.json` `stages.a/b.splits.train.canon` (none 8.640; 69.157) |
| §3.2 | G-T3 kod sınaması SHA `5d25f45a…f1b2` | `kilit_G` madde 7; `on_kayit/GRAF_URETIM_KARTI_G1b.md` satır 51 |
| §3.2 | audit 16/16; G-T6 241/241; g2, g119 | `kilit_G` `audit_n_checks`, `gate`, madde 14; DURUM 641–649 |
| §3.3 | alan tablosu; ε; aile kuralı | `on_kayit/Z1C_TANIM_KARTI.md` §3 |
| §3.3 | boş `y_target` 0; REF∈`y_changed` 0; C2-R 180 (106/26/18/30) | `kilit_Z1c` `gate`, madde 8 |
| §3.3 | audit 27/27; 72 grup, 8.640 ve 69.157, 0 fark | `kilit_Z1c` `audit_n_checks`; DURUM 705–713 |
| §3.4 | 144.000; 14.400/129.600; 14.400/115.262; 12.400/111.600; 3.100 | `kilit_Z1d` `n_table_rows`, `rows`, `rows_in_row_set`, `rows_dsa_file_ge0`, `n_dsa_op_ids` |
| §3.4 | audit 70/70; 86.400 satır, 21 sütun | `kilit_Z1d` `audit_n_checks`; DURUM 923–945 |
| §3.4 | sütunlar | `on_kayit/Z1D_BIRLESTIRME_KARTI.md` §3 |
| §4.1 | 72/18/12/18 | `kilit_kök` `analysis_set.split_groups` |
| §4.1 | bant başına 24/6/4/6 | `TEKNIK_RAPOR.md` §8 (tablo 72/18/12/18); `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` Z1-b ("24/6/4/6") |
| §4.1 | split SHA `d7838a87…`, `a3b6fd0d…` | `kilit_Z1a` `source_files`; `runs/static_b_0411896d/report.json` `manifest.split_sha_main/ext` |
| §4.1 | bölme × aşama sayımları | `kilit_Z1d` `counts.rows` |
| §4.2 | eşik 2,3947; k ≥ 5 / k ≥ 4; val 0, cal 0 | DURUM 672–680 ("eşik 2,3947, val 0/90 …, cal 0/60"); `on_kayit/Z1A_KOSU_KARTI.md` §1; `kilit_Z1a` `gate` |
| §4.2 | denetim 1, 3, 4: ihlal 0; 129.600; 3.000 | DURUM 672–680 |
| §4.2 | 5 denetim, PASS | `kilit_Z1a` `audit_n_checks`, `audit_verdict` |
| §4.3 | K1–K6 tablosu | `on_kayit/Z1B_TANIM_KARTI.md` §2 |
| §4.3 | K4 n 51.840; q1/q2 hex | `kilit_Z1b` `k4` |
| §4.3 | q1/q2 onluk ≈ 2,58 / 9,01 | DURUM 736 ("2,5809/9,0110"; yalnız eğitim) |
| §4.3 | tablo toplamı 129.662 | DURUM 813 (14.400 + 115.262 = 129.662, toplam kontrolü) |
| §4.3 | C3 0,324 → 0,304; 0,908; C2-R 324 (%3,75); 99–119 | `kilit_Z1b` madde 8 |
| §4.4 | erişim ve olaylar | `kilit_G` madde 8, 9; `kilit_Sb` madde 6; `kilit_Z1d` madde 3, 7 |
| §5.1.1 | %18,5; D1 %15,2, D2 %16,9 | `kilit_Sb` madde 2; `TEKNIK_RAPOR.md` §4.2, §6.4 |
| §5.1.1 | C1 %4,5 telemetri | `kilit_Sb` madde 4 |
| §5.1.3 | C2-R %3,6 (0,03603); deneme başına 0,00185 | `runs/static_b_0411896d/report.json` `tests.T5.report.c2r_accept_rate`, `per_try_accept_rate`; DURUM 253; `TEKNIK_RAPOR.md` §6.4 |
| §5.1.3 | 324/8.640 | `kilit_Z1b` madde 8; `runs/ieee14_graph_v1/report.json` `exported_by_family.C2-R` |
| §5.1.5 | AUC 0,994–0,995; 0,992 | `TEKNIK_RAPOR.md` §3.5; DURUM 119 / pilot B2 (satır ~101, "AUC 0,992") |
| §5.1.7 | havuz 2.040 | `runs/static_b_0411896d/report.json` `manifest.magnitude_pool_n` |
| §5.1.7 | havuz test dışı | `on_kayit/EK_Sb_SIBER_TUREVLER.md` satır 51–52; DURUM 207 (S-K3) |
| §5.1.8 | satır eşleme kuralı | `kilit_Sb` madde 6; `kilit_Z1d` madde 1 |
| §5.1.9 | kalıntı oranları; 32.059; ≤ 1e-16 / ≥ 1e-6 | `kilit_Z1c` madde 6, 9; `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` Z1-c "Bilinen uyumsuzluk" |
| §5.2 | M1-a 4 Kasım: eğitim bölmesinde eğitim (eşik eğitim OOF), yalnız doğrulama bölmesinde değerlendirme (1.800 kayıt, 18 grup) | DURUM 292; `TEKNIK_RAPOR.md` §10 |
| §6 | T15, etiket yeniden türetme 0 fark | DURUM 167, 191, 192 |
| §7 | 365 dosya, 607,2 MB; 537,9 MB; SHA `7040166f…b1b` | `DATA_MANIFEST.md` |
| §7 | git izleme durumu | `git ls-files runs/ieee14_*` (graf 9/249, yerelleştirme 6/246, sızıntı 5/5, katman 5/6, birleştirme 7/8) |
| §7 | `constants.json` SHA `ccb363d7…ab5aac9` | `kilit_G` madde 13 (önek); `kilit_Sb` `static_b_files.constants.json`; `kilit_Z1b` `constants_sha256` |
| §7 | 240 npz birleşik SHA `6e0f8db8d5be…` | `kilit_Z1c` madde 11 |
| §9 | kilit SHA'ları, zamanlar | disk SHA-256 (E:); `kilit_*` `locked_at` |
| §9 | kart SHA'ları | `kilit_G` `gate`; `kilit_Z1a` `card_sha256`; `kilit_Z1b` `card_sha256`, `card_def_sha256`, `summary_sha256`; `kilit_Z1c`; `kilit_Z1d` |
| §9 | `files.json` SHA `5a6c5391…`; export/audit kodları | `kilit_Z1d` `files_json_sha256`; `kilit_G` `graph_code_sha256`, `audit_code_sha256` |
| §10 | 15/9/11/9/12 madde | her kilidin `open_items` (kilitler 15/9/11/9/12) |
| Terimler | test dışı 8.640 + 2.160 + 1.440 = 12.240 | `kilit_Z1d` `counts.rows` (S-a; toplam kontrolü) |
| §5.1.3 | uygulanabilir C2-R 324 / 67 / 50; 441; 441/12.240 = %3,60 | `runs/ieee14_graph_v1/report.json` `stages.b.splits.<train/val/cal>.exported_by_family.C2-R` (bölme başına yalnız sayım); DURUM 253 ("C2-R 358/441"); toplam ve oran kontrolü |

## 3. Sayı ve SHA kaynakları: IEEE39 kartı

| Kartta | Değer | Kaynak |
|---|---|---|
| §1 | vaka SHA `9c2048dc…cfe5` | `runs/ieee39_full_v1/manifest.json` `case_sha` |
| §1 | sistem özellikleri (39 bara, 46 dal, 10 jeneratör, ≈ 5.856 MW) | `TEKNIK_RAPOR.md` §2 |
| §2.1 | sürüm `297bb456…`, `88d748d4…` | `runs/ieee39_full_v1/manifest.json` `generator_version`; `kilit_Sa`/`kilit_Sb` |
| §2.1 | S5, S5a, S7, S8 | DURUM 276, 279, 323, 567; `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5.md` vb. |
| §2.2 | 51.582 ve 51.734 TDS; çökme 0 | DURUM 301 (8 Kasım A1), DURUM 428 (9 Kasım A8) |
| §2.2 | ana koşu C: klonunda | DURUM 299 |
| §2.2 | xf = 0,001 | `runs/ieee39_full_v1/manifest.json` `xf`; DURUM 107–113 (IEEE39 fizibilite v1/v2) |
| §2.2 | 5 s pencere, h = 1/120 | DURUM 491 (L-val iddia sınırı cümlesi) |
| §2.2 | pilot 7.045 TDS; κ kümesi; S*; p_crit; baskınlık; `failed_criteria` | `on_kayit/ieee39_freeze.json` `crash_threshold_basis.n_tds`, `kappa_set`, `S_star`, `p_crit_frozen`, `dominance_share`, `failed_criteria`, `user_decision_date` |
| §2.2 | Line_30@25 %4; ölçüt "≥ 3 κ ve ≥ 3 makine" geçmedi | `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md` §1–§2 |
| §2.2 | kilit zamanı 2026-11-10 09:57:49 | `kilit_kök` `locked_at` |
| §2.2 | T15 4.224 / 4.176; çözümsüz 107 / 97 | DURUM 301 (A2), DURUM 433 (A9) |
| §2.3 | 14.400; 1.015,9 s; tohum 20261105; 11:39:54–11:57:44 | `runs/ieee39_static_a_88d748d4/report.json` `wall_s_total`, `manifest.seed`; DURUM 582–600 (B3/B3a yeniden) |
| §2.3 | 229/209/77; sanal 12 bara; σ | `runs/ieee39_graph_v1_88d748d4/channel_map.json`; `runs/ieee39_static_b_88d748d4/report.json` `manifest.sigma_source`; `TEKNIK_RAPOR.md` §4.1 (205 + 24) |
| §2.3 | T2 1,662e-8; T3 p 0,967; audit 13/13; T16 400/400 | DURUM 582–600 |
| §2.4 | A39-1, A39-2 | DURUM 268 |
| §2.4 | 13:24:40–18:47:35; 19.176,9 s (%29,6); 129.600; 116.800; audit 8/8 | `runs/ieee39_static_b_88d748d4/report.json` `wall_s_total`, `n_records`, `n_export`; `kilit_Sb` madde 9; DURUM 609 |
| §2.4 | feasible = 0: 12.236 | `kilit_Sb` madde 5 |
| §2.4 | eğitimde dışa aktarılmayan: C2-R 6.662; C3 699; D1 68/99; D2 1/165; D3 1/1 | `runs/ieee39_graph_v1_88d748d4/report.json` `stages.b.splits.train.excluded` |
| §3.1 | boyutlar 229/77/209/209/229; kappa_order; allow_primary 11; forbid 171 (53/17/34/52/15) | `feature_schema_ieee39_1.3.0.json` |
| §3.1 | şema SHA `a0c2fe83…25c7fb` | `kilit_Sa`/`kilit_Sb` `feature_schema_sha` |
| §3.1 | test satırı 17.528 (sayım) | `kilit_Sb` madde 3 |
| §3.2 | canon eğitim: S-b 72/70.064 (2π 69, işaret 1, ikisi 2); S-a 0/8.640 | `kilit_G` madde 15; `runs/ieee39_graph_v1_88d748d4/report.json` `stages.*.splits.train.canon` |
| §3.2 | audit 16/16; 241/241; g0/g119/g40/g54 | `kilit_G` madde 14; DURUM 650–660 |
| §3.3 | boş `y_target` 699 (424/87/72/116); REF 40.005; m_b ≤ ε hedef 3.777 / 9.963 | `kilit_Z1c` `gate`, madde 6–8 (3.777 = 2.292+571+374+540; 9.963 = 5.972+1.479+992+1.520 toplam kontrolü) |
| §3.3 | C2-V eğitim ≈ %5 | DURUM 690 (Z1-c kart gate'i tur 1, B1/B2) |
| §3.3 | REF kararı | DURUM 691 |
| §3.4 | 144.000; 14.400/129.600; 14.400/116.800; 12.400/111.600; 3.100; 69/69 | `kilit_Z1d` (IEEE39) |
| §4.1 | bölme dosyası SHA `6c414cea…`; tohum 20261104; ext tohum 20261107; ext SHA öneki `0b7340f8…` | `kilit_kök` `sha256` (runs/ieee39_full_v1/split_assignment.json); DURUM 178 (ana bölme ön kaydı), DURUM 284 (ek bölme) |
| §4.1 | EK60 SHA `35e9f919…8b1` | DURUM 284 ve 302–420 (EK60 kart kaydı) |
| §4.1 | bölme × aşama sayımları | `kilit_Z1d` `counts.rows` (IEEE39) |
| §4.2 | eşik 4,0758; val 1, cal 1; kritik k 5/4 | `kilit_Z1a` (IEEE39) `gate`, madde 10; DURUM 680–684 |
| §4.3 | K4 q1/q2 hex; 51.840; onluk 25,96 / 56,21 | `kilit_Z1b` (IEEE39) `k4`; DURUM 736 ("25,9579/56,2122") |
| §4.3 | 131.200 toplam | DURUM 836 (Z1-b IEEE39 bölme sayımları; 14.400 + 116.800 = 131.200 toplam kontrolü, satırda 'tablo 131.200' yazılıdır) |
| §4.3 | C3 0,765; 0,332 → 0,276; C2-R 1.978 (0,212/0,238/0,237); D3 8.638/8.640; D1, D2 %98,1 | `kilit_Z1b` (IEEE39) madde 7 |
| §4.4 | hijyen olayları; 72 grup 86.400 satır; 57.600 | `kilit_Z1d` (IEEE39) madde 7, 8, 10 (86.400 + 57.600 = 144.000 toplam kontrolü) |
| §5.1.1 | Line_11@6 baskınlık 0,610 / ≈ 0,575 / 0,540 | DURUM 438–447 (satır 438: fiziksel akıl sağlığı) |
| §5.1.1 | Line_11@6 ≈ 290 ms; 94/900 | DURUM 449–452 |
| §5.1.1 | %37,2; %1,78 (test dışı n = 12.240) | `kilit_Sa` madde 3 |
| §5.1.1 | DoS %25,7–35,5 / %1,67–2,25; ≈ %98 | `kilit_Sb` madde 6 |
| §5.1.1 | D1 %4,07; D2 %4,83; 138/238/1; C1 431/12.240 | `kilit_Sb` madde 7 |
| §5.1.1 | DSA etki payı ertelendi | `kilit_Sb` madde 1 |
| §5.1.2 | ≈ %0,07; cep kaydı `b:g5_d3_loadstep3:2:D1` | `kilit_Sb` madde 2; DURUM 562–609 (B4a, B4a yeniden, B4) |
| §5.1.3 | %22,9 (0,2290); feasible = 0 %77,1; deneme başına %1,37; beklenti ≈ %2–5 | `runs/ieee39_static_b_88d748d4/report.json` `tests.T5.report.c2r_accept_rate`; `kilit_Sb` madde 4 |
| §5.1.3 | 1.978/8.640 | `kilit_Z1b` (IEEE39) madde 7; `runs/ieee39_graph_v1_88d748d4/report.json` `exported_by_family.C2-R` |
| §5.1.4 | %0,93; %0,76 keşif değeri; 17 kat; %40 | `kilit_Sa` madde 2; `kilit_Sb` madde 10; `TEKNIK_RAPOR.md` §11, §4.2 |
| §5.1.5 | bileşik taban 0,988; MDE 0,08–0,12 | `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md` §4 |
| §5.1.6 | 58,56 / 62,54 pu; 8 bara | DURUM 283 (`runs/ieee39_ba3/ba3_compare.json` `f2b6b06e…`) |
| §5.1.7 | havuz 2.040 | `runs/ieee39_static_b_88d748d4/report.json` `manifest.magnitude_pool_n`; `kilit_Sb` `decisions` |
| §5.1.8 | record_id eşlemesi | `kilit_Sa` madde 7; `kilit_Sb` madde 3; `kilit_Z1d` madde 11 |
| §5.1.9 | kalıntı oranları; 932.085 (559.419/139.716/93.708/139.242); 40.005 | `kilit_Z1c` madde 7, 9, 10 |
| §5.2 | CCT değeri/marj iddia sınırı | DURUM 490–500 |
| §5.2 | `writer_sha256` uyuşmazlığı | DURUM 576 (B2 ana kilidi notu) |
| §5.2 | süre kestirimi %21,8 / %18,4; örneklem 1.655 / 8.345 | `kilit_Sa` madde 6; `kilit_Sb` madde 8, 9 |
| §6 | LVAL kart SHA `09fda9f1…3411` | DURUM 463 |
| §6 | 0 çevrilme, n 100, %3,0 / %2,95; 98/2; 57/43; 2 ihlal; %15 | `kilit_kök` `label_validation`; DURUM 474–500 |
| §7 | klasör dosya sayıları; C: / E: varlığı | `ls` (14 Kasım) |
| §7 | `exclude` satırları | `.git/info/exclude` |
| §7 | birleşik npz `17c5ba50b619…`, manifest `420e48a1cc90…` | `kilit_Z1c` (IEEE39) madde 11 |
| §8 | boyutlar (bayt toplamı; MB = bayt/1e6) | `os.stat` `st_size` toplamı (dosya açılmadan, 14 Kasım); `DATA_MANIFEST.md` IEEE39 tablosu |
| §9 | kilit SHA, zaman | disk SHA-256 (E: = C:); `locked_at` |
| §9 | freeze aday SHA `37ec781e…`, rapor `9f71c3c7…`; P1 SHA `87c5b731…` | `on_kayit/ieee39_freeze.json` `candidate_sha256`, `report_sha256`, `deviation_record_sha256` |
| §10 | 16/10/11/9/12 madde | her kilidin `open_items` |
| Terimler | test dışı 8.640 + 2.160 + 1.440 = 12.240 | `kilit_Z1d` (IEEE39) `counts.rows` (S-a; toplam kontrolü) |
| §3.1 | dinamik şema `kappa_order` 4 κ (Line_30@25 dahil); statik şema 3 κ; κ ekli etiket 52 = 4 × 13 | `feature_schema_ieee39.json` `kappa_order`; `feature_schema_ieee39_1.3.0.json` `kappa_order`, `forbid.etiket_kappa` (sayım) |
| §5.1.3 | uygulanabilir C2-R 1.978 / 497 / 328; 2.803; 2.803/12.240 = %22,9 | `runs/ieee39_graph_v1_88d748d4/report.json` `stages.b.splits.<train/val/cal>.exported_by_family.C2-R` (yalnız sayım); toplam ve oran kontrolü |
| Başlık (Önemli), §7 | pilot `runs/ieee39_pilot_v1/`: 23 dosya git'te; bayt toplamı 5.066.703 (≈ 5,1 MB); commit `56ab700` `origin/main`'de; 6 eğitim grubu | `git ls-files runs/ieee39_pilot_v1`; `os.stat` `st_size` toplamı; `git branch -r --contains 56ab700`; DURUM 180 (bant başına ilk 2 eğitim grubu) |
| §5.2 | A10 20 olaydan 19'u; T15 `by_kappa` Line_30@25; `retry_bound_labels` 1 / 263 | DURUM 450, 451, 470, 472 (A5-4 gate R-6) |

## 4. Kontrol çıktıları (makineyle)

1. **Eşleme tablosu:** `VERI_KARTI_IEEE14.md` §10 ve `VERI_KARTI_IEEE39.md` §10 satırları, ilgili kilitlerin `open_items` dizileriyle madde numarası düzeyinde karşılaştırıldı: IEEE14 G 15, Z1a 9, Z1c 11, Z1b 9, Z1d 12 (56 satır); IEEE39 G 16, Z1a 10, Z1c 11, Z1b 9, Z1d 12 (58 satır); numaralar 1..n kesintisiz, boş hücre yok, "ALL OK".
2. **Tam SHA-256 dizileri:** iki kartta geçen 64 haneli onaltılık dizilerin (IEEE14 30, IEEE39 30) hepsi repo içindeki kilit, rapor, kart, DURUM ya da manifest metinlerinde ya da hesaplanan kilit SHA'larında bulundu; kayıp 0. Önek (`…` ile kısaltılmış) dizilerde de kayıp 0 (IEEE14 7, IEEE39 8).
3. **Kilit SHA karşılaştırması (E: ↔ C:):** IEEE14 root, Sa, Sb, G kilitleri ve IEEE39'un dokuz kilidi ile `DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json` eşit; IEEE14 Z1a/Z1b/Z1c/Z1d kilitleri ve `DEGERLENDIRME_KATMANLARI_ieee14.json` C: klonunda yok.

## 5. Çelişkiler ve belirsizlikler (denetime işaret)

1. **M1-a durumu.** Görev metni README'ye "M1-a hâlâ koşulmadı" yazılmasını istedi. Kaynaklar bunun tersini söyler: M1-a 4 Kasım 2026'da eğitim bölmesinde eğitilip yalnız doğrulama bölmesinde değerlendirilmiş (test ve kalibrasyon açılmamış), bağımsız gate PASS (DURUM 292; `TEKNIK_RAPOR.md` §10; `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` §0; `kilit_Z1a` madde 4; `on_kayit/EK_M1a_KOSU_ONAYI.json` ve `runs/m1_dsa_v1/` mevcut). README'ye kaynakların söylediği yazıldı: "4 Kasım'da yalnız eğitim/doğrulama ile koşuldu; ön sonuç". Kök ajanın onayı gerekir.
2. **C2-R IEEE14.** %3,6 (S-b `report.json` T5, test dışı) ve %3,75 (324/8.640, Z1-b, yalnız eğitim). Kartta iki sayı ve kümeleri yazıldı; eşdeğerlik iddia edilmedi.
3. **README ve TEKNIK_RAPOR eski κ sayısı.** `TEKNIK_RAPOR.md` §7 ve §11 ile eski README tablosu "4 κ" der; dondurulmuş `on_kayit/ieee39_freeze.json` 3 κ içerir (Line_30@25 dışarıda). Kartlar ve README 3 κ'ya göre yazıldı. `TEKNIK_RAPOR.md` değiştirilmedi.
4. **IEEE39 `_ek_G` madde 7 ve 8 metni** IEEE14 koduna ve IEEE14 grup 0'a atıf yapar (§8a'nın ortak metni). Eşlemede kilit metni olduğu gibi anıldı.
5. **Z0 kalıntı oranı.** Plan metnindeki ≈ %39–49 (IEEE14) ve ≈ %89–91 (IEEE39) Z0 gate'inin eğitim örneklemidir; kartlarda Z1-c denetçisinin bütün eğitim sayıları (`kilit_Z1c` madde 6 / 10) kullanıldı. Plan metni de bunu öngörür.
6. **Z1-a denetim 2.** Doğrulama ve kalibrasyon için yalnız "eşik altı çapa sayısı" (IEEE14 0 ve 0; IEEE39 1 ve 1) yazıldı. Bölmeye özgü p değerleri ve en yakın mesafeler kasıtlı olarak kartlara alınmadı (test/cal için yalnız sayım kuralı).
7. **IEEE39 `Sa39` kilidi (eski).** `analiz_kumesi_kilidi_ieee39_ek_Sa39.json` S8 ile geçersiz kılınmıştır (DURUM 567); listede durmaktadır ve işaretlenmiştir.
8. **DURUM satır atıfları** yaklaşık aralık verir; satır numaraları 14 Kasım 2026 dosyasına aittir ve DURUM güncellenirse kayar.
9. **Güvenlik/sınır:** `plan_taslak/Z1D_TABAN_KARTI.md` (B1, kök ajan işi) çalışma sırasında depoda belirdi; bu çalışanın dosyası değildir ve okunmamıştır.
