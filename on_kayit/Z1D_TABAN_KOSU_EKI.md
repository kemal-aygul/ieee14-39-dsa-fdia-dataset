# Z1-d A6 taban koşu eki: IEEE14 (yalnız eğitim, grup korumalı kat dışı)

**Durum:** DONDURULDU, 15 Kasım 2026. Taslak `plan_taslak/Z1D_TABAN_KOSU_EKI.md` v0.2 (SHA 8e8153729459d757…) ile yalnız bu satırda ayrılır. Ek gate'i tur 1 koşullu PASS, R-1…R-6 aynen uygulandı. Dondurma: U-0 (a) [K, 14 Kasım 2026].

**Dayanak:**
- Kart `on_kayit/Z1D_TABAN_KARTI.md` (`5a4cc30bc54a5325…`); plan `plan_taslak/Z1D_A5A6_PLANI.md` v0.2 (`00b40ca3…`).
- Kullanıcı kararları [K]: U-0 ve U-A6-1…4 (14 Kasım 2026); **"Önce IEEE14, sonra karar" (15 Kasım 2026)** — bu ek yalnız IEEE14'ü kapsar. IEEE39 koşusu için ayrı ek ve ayrı kullanıcı kararı gerekir.
- Kod gate'i tur 1 koşullu PASS, R-1…R-6 uygulandı; R-6 kod sınaması `runs/baseline_codetest_c39bdae5/` (DURUM 15 Kasım B6 girdisi). Kod commit'i `7298a66`.
- TDS yoktur. Veri yayımı yoktur. Kilit yazılmaz (U-A6-4).

## 1. Sabitler [S] (adım 1'de diskle eşleşmeli)

| Dosya | SHA-256 |
|---|---|
| `generator/baseline_z1.py` | `c39bdae505f0fd0c4619c0df9c061d239f373f82ad836ea96d551cc4a9b380e0` |
| `generator/audit_baseline_z1.py` | `79a1ae7b22aa5cf7166f3d5c2760940984cb52563698ec4269bc52893103ceda` |
| `generator/selftest_audit_baseline_z1.py` | `e47b197410235eec0eec2c4c22aa0f5ff37ba5b5af0aa1047714862f84590e0c` |
| `generator/audit_static.py` (içe aktarılır) | `f8f0b6edaef1292ab1ef81f6beaa282d105f30976491c5e88f7d3440b18ce3ce` |
| `generator/export_graph.py` (içe aktarılır) | `ca53d953002fdbeabf35938494971643a8b5dcf12d0adcf30c5ddefc36bf7bcc` |
| `generator/audit_static39.py` (üretici modül yüklenirken içe aktarır, `baseline_z1.py:35`; IEEE14'te `hx`'i çağrılmaz) | `b319a6398a13c30375dce1444d4374d2fa93121dd63832a80559ba288191f337` |
| `runs/gate_betikleri/z1d_peak_run.py` (bellek ölçer) | `a46e443b3ee307cbc0bcb9d4da63d1cf6974b9909f6acab675d15b7737788771` |
| `on_kayit/Z1D_TABAN_KARTI.md` | `5a4cc30bc54a5325d9ada011481a1c9ee3f1ec6d69f06def6598a2214e79072a` |
| `plan_taslak/Z1D_A5A6_PLANI.md` | `00b40ca3e55fc5a0aa973f7488ec2f63c5a8a52391ce7be6da272687ccf8afb7` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json` | `487ddb24149c45c00d0469e18ddeea821714486126407d58601f216143eb38fd` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json` | `8e7eff67044cfad3b7708b9c79efc009d7699f5676424487d23c2e47f047ab94` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json` | `f220d5d98f338f3676d8d36316fc1d10ee66555578a70cdefb42a9251612e7a2` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json` | `c3d1fb5bce7071b6b2dca728fc1b72624a0b04e07a0a249f7080dbe4f8442f4a` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1d.json` | `3df14f942eaaf7e6a07fc099e8ea2f164c6785f484585dc189d4f047b7a256cb` |
| `feature_schema_1.3.0.json` | `b6cc2516a744b70edee18aa467c814291b793a244690ecc3061c88b6af325c5e` |
| `runs/static_b_0411896d/constants.json` | `ccb363d758f74175b7df9cce1a7e9b3edd955725332a4ed0933d08e14ab5aac9` |
| `runs/ieee14_strata_v1/report.json` | `20529f2acb590c25967ea559477fd5cd56deb0fd4b8e16dd8c6732c7f016459c` |
| `runs/ieee14_join_v1/report.json` | `908549e53833abef8d9c89743fa41e8a806982bd8e8ea7cf03451a979e692ed6` |
| `runs/ieee14_localization_v1/report.json` | `8aa2dee6cfa0a50041be67fc150d3207b1be42573a2ffb3216a4cea9d270f4cb` |

Ayrıca dondurulmuş bu ekin kendisi (DURUM'daki dondurma değeri). Kayıt ve yerelleştirme grup dosyalarının SHA'larını üretici ve denetçi Sa/Sb/Z1c kilitlerine karşı kendileri sınar (kart §2.1).

## 2. Ortam, donanım, bütçe (ML sözleşmesi §6; kart §7)

- `M=E:/1001 projesi 2026/ip2_faz0_sse_fdia_dos/.venv-m1/Scripts/python.exe`, her zaman `-B`. Beklenen sürüm satırı: `3.12.10 2.3.5 1.7.2 1.17.0` (Python, numpy, scikit-learn, scipy).
- Ortam: `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1`, `PYTHONUTF8=1`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONIOENCODING=utf-8`. Tek süreç; koşu süresince başka büyük iş yok (kural 7).
- Donanım: Mk1 (Windows 11, bu makine); git: `git -c safe.directory="$(pwd -W)"`.
- **Bellek sınırı:** kart §7'deki 6 GB = 6.000.000.000 bayt (SI) olarak sabitlenir.
  - Üretici: `--mem-limit-gb 5.5` (üretici birimi GiB: 5,5 GiB = 5.905.580.032 bayt < 6e9).
  - Denetçi: `runs/gate_betikleri/z1d_peak_run.py --limit-bytes 6000000000` ile koşulur; tepe çalışma kümesi günlüğe yazılır, aşımda çıkış 7.
  - Beklenen tepe [Ö, kod gate'i kestirimi]: üretici ≈ 1,5 GB, denetçi < 3 GB.
- **Zaman bütçesi:** üretici `--time-budget-s 64800` (18 sa).
  - Gerekçe: [S] Kod sınaması 2'de IEEE14 alt kümesi (g2, g3; 2.163 T1 satırı) üreticide 269,6 s sürdü; öğrenilmiş T1 220,8 s (`runs/baseline_codetest_c39bdae5/ieee14_g23/manifest.json` `elapsed_s`, `report.json` `timing_s.t1_learned`). Aynı çıktıyı veren kod sınaması 1'de bu süreler 380,9 s ve 307,7 s idi (`runs/baseline_codetest_a859ab55/ieee14_g23/`). [Ö] Tam koşu (77.797 satır) için ölçeklenmiş değer 9,0 sa alınır: kod gate'inin bağımsız kestiriminin üst ucu (DURUM 15 Kasım B6: IEEE14 ≈ 5–9 sa); üreticinin kendi kestirimi 1,6–4,5 sa. Kart §7 kuralı: 2 × 9,0 sa = 18 sa = 64.800 s.
  - Denetçi için ayrı bütçe yoktur; beklenen süre dakikalar–1 saat [Ö]. 3 saati aşarsa durulur ve kullanıcıya gidilir.
- **Ara kayıt yoktur.** Geç bir çöküş `_v2` adı ve yeni kullanıcı onayı ister (U-0 kapsam dışı).
- **Sorumlu:** kök ajan.

## 3. Komutlar

Bütün komutlar E: deposunun kökünden (cwd = depo kökü), Git bash'te çalıştırılır. §2'deki ortam değişkenleri önce aynı kabukta `export` edilir. `M` boşluk içerdiğinden her yerde `"$M"` yazılır; doğrulayıcılar da `"$M" -B` ile koşulur. `--proj-root` kullanılmaz.

`OUT=runs/ieee14_baseline_v1`. Bütün günlükler `OUT` dışında, `runs/ieee14_baseline_v1_<adım>.log` adıyla; her komut `KOMUT:` satırıyla ve `CIKIS <kod>` satırıyla günlüğe yazılır.

0. **Ön commit** (U-0 (c)): dondurulmuş ek `on_kayit/Z1D_TABAN_KOSU_EKI.md`, taslağı `plan_taslak/Z1D_TABAN_KOSU_EKI.md`, bellek ölçer `runs/gate_betikleri/z1d_peak_run.py` ve DURUM, adım 1'den önce tek yerel commit'te commit edilir. Adım 1 günlüğüne `git rev-parse HEAD` ve `git -c safe.directory="$(pwd -W)" diff --quiet 7298a66 HEAD -- generator/ verify_locks.py` çıkışı yazılır; çıkış 0 olmalıdır.
1. **Ön denetim** → `runs/ieee14_baseline_v1_adim1.log`. Hepsi geçmeli, aksi hâlde üretici koşulmaz ve kullanıcıya gidilir:
   - ortam değerleri ve sürüm satırı;
   - dört doğrulayıcı (plan R-4) çıkış 0: `verify_locks.py`; `generator/verify_locks39.py --require sb`; `generator/verify_lock_graph.py --require ieee14,ieee39`; `generator/verify_lock_z1.py --package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14,Z1b:ieee39,Z1d:ieee14,Z1d:ieee39` (6 beklenen uyarı);
   - §1'deki bütün SHA'lar diskle eşit (anahtar ve 12 karakter günlüğe);
   - `git status --porcelain -- generator/ on_kayit/ plan_taslak/Z1D_A5A6_PLANI.md runs/gate_betikleri/z1d_peak_run.py feature_schema_1.3.0.json` çıkış 0 ve boş;
   - `OUT` yok (olumlu "OUT yok" satırı);
   - `git check-ignore -v --no-index runs/ieee14_baseline_v1/oof_t1.npz` `.gitignore:37`'yi gösterir.
2. **Üretici:** `L=runs/ieee14_baseline_v1_konsol.log; echo "KOMUT: \"$M\" -B generator/baseline_z1.py --system ieee14 --out $OUT --groups all --time-budget-s 64800 --mem-limit-gb 5.5" > "$L"; echo "BASLA $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$L"; "$M" -B generator/baseline_z1.py --system ieee14 --out "$OUT" --groups all --time-budget-s 64800 --mem-limit-gb 5.5 >> "$L" 2>&1; echo "CIKIS $?" >> "$L"; echo "BITIS $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$L"`
3. **Denetçi** (yalnız üretici `CIKIS 0` ise): aynı biçimde, `L=runs/ieee14_baseline_v1_audit.log` ve komut `"$M" -B runs/gate_betikleri/z1d_peak_run.py --limit-bytes 6000000000 -- generator/audit_baseline_z1.py "$OUT" --system ieee14 --groups all`. `--code-test`, `--skip-*`, `--n-boot` kullanılmaz (`delivery_verdict` true olmalı). Denetçi süresi BASLA satırından ölçülür. 3 saat içinde CIKIS satırı yoksa süreç durdurulur ve kullanıcıya gidilir.
4. **Sonuç gate'i** (bağımsız gate-reviewer; uygulayan yapmaz). `OUT`'a yazmaz. Denetler: §5 ölçütünün her alanı; denetçi `audit.json`'un tam kip olduğu (`delivery_verdict` true, 72 grup, sahte grup yok); `access_log.jsonl` ve `audit_access_log.jsonl` hijyeni (yalnız 72 eğitim grubunun kayıt ve yerelleştirme dosyaları, izinli üyeler, karma ve val/cal/test dosyası yok); K-SHUF AUC ≤ 0,55; B-J 700 kırpma sayısı ve eşikleri; tepe bellek ve süre; rapordaki bütün sonuçların [E] olarak, yalnız eğitim kat dışı sunulduğu.
5. **DURUM ve commit** (U-0 (c)): bütün çıktı ve günlük SHA'ları DURUM'a. Commit'e girenler: `OUT` içindeki JSON/JSONL dosyaları (`report.json`, `manifest.json`, `access_log.jsonl`, `audit.json`, `audit_access_log.jsonl`, `folds.json`, `hp_trials.jsonl`). `oof_t1.npz`, `oof_t2.npz` git dışıdır (`.gitignore:37`); SHA'ları DURUM'dadır. Günlükler git dışıdır (`.gitignore:5`). `folds.json` ve `hp_trials.jsonl` plan §3 A6 madde 4'ün parantez listesinde sayılmaz. İkisi de kart §5 çıktısı olan küçük JSON/JSONL dosyalarıdır ve planın 'yalnız JSON/JSONL/MD' kuralı ile U-0 (c) ve U-A6-4'teki 'IEEE14 küçük dosyalar' kapsamında commit edilir. Bu okuma DURUM'a yazılır.
6. **Kullanıcıya özet:** yalnız eğitim, kat dışı [E] sonuçları; gerçek süre ve tepe bellek; IEEE39 koşusunun yapılıp yapılmayacağı sorusu (kullanıcı kararı "Önce IEEE14, sonra karar").

## 4. Durdurma tablosu (U-0 durma koşulları (3)–(6) ile birlikte)

| Durum | Anlam | Yol |
|---|---|---|
| Adım 1'de herhangi bir eşleşmeme ya da sıfır dışı çıkış | sabit, git ya da kilit zinciri tutmuyor | üretici koşulmaz; kullanıcıya |
| Üretici 2 | argüman hatası ya da `OUT` var | kullanıcıya |
| Üretici 3 | kaynak veri kusuru (`SourceDefect`: dosya ya da npz üyesi yok, beklenen sayı, `split`/`group_id`, record_id eşitliği, c_A–aile, etiket biçimi ve aile kuralı, NaN/inf, dof ≤ 0, K6 ön koşulu, 72 grup / band başına 24); `OUT` oluşmadan durur | kullanıcıya; komut, stderr ve kod SHA'sı DURUM'a |
| Üretici 4 | tutarlılık/kod kusuru (`Consistency`; B-J eşiği = 700 dahil) | kullanıcıya; düzeltme kod gate'i ve `_v2` ister |
| Üretici 5 | SHA/kilit uyuşmazlığı (`LockMismatch`: kart SHA'sı; `constants.json`, kayıt, yerelleştirme ya da strata dosyasının SHA'sı bağlayan kilitle uyuşmuyor ya da kilitte yok; kilit dosyası ya da anahtarı yok); `OUT` oluşmadan durur | doğrulayıcılar koşulur, sonra kullanıcıya |
| Üretici 6 | zaman ya da bellek bütçesi aşımı (kısmi çıktı kalabilir) | kullanıcıya; `_v2` ister |
| Üretici başka sıfır dışı çıkış (1 dahil) | yakalanmamış istisna; `RuntimeError` hijyen koruması (izin listesi dışı npz üyesi, eğitim dışı grup dosyası) dahil; `OUT` oluştuysa yarım klasör kanıt olarak kalır | kullanıcıya; koruma tetiklendiyse U-0 durma (4) olarak DURUM'a |
| Denetçi 1 | `audit.json` yazıldıysa FAIL; yazılmadıysa (günlükte `PEAK_WORKING_SET_BYTES` satırı da yoksa) yakalanmamış istisna | sonuç gate'i yine yapılır ve durumu sınıflandırır; kullanıcıya |
| Denetçi 2 | `audit.json` ya da `audit_access_log.jsonl` var, argüman hatası ya da `z1d_peak_run.py` kullanım hatası (günlükte kullanım metni) | kullanıcıya; `--overwrite` yok |
| Denetçi `CIKIS 0`, ama günlükte `PEAK_WORKING_SET_BYTES` satırı yok ya da değer ≤ 0 | bellek ölçülemedi; §5 karşılanmaz | kullanıcıya |
| Denetçi 7 | bellek sınırı aşıldı | kullanıcıya |
| Denetçi süresi > 3 sa | beklenmeyen yavaşlık | durulur; kullanıcıya |

- Yeniden deneme yapılmaz; aynı klasöre yeniden koşulmaz. Sarmalayıcı betik hatası da buna dahildir: düzeltmeden önce kullanıcıya bildirilir (Z1-b N-1 emsali).
- FAIL yolunda `OUT`'taki her dosyanın ve günlüklerin SHA'ları DURUM'a yazılır; `OUT` düzenlenmez.
- Koşu sürerken `generator/` ve `on_kayit/` dosyalarına dokunulmaz.

## 5. Sonuç ölçütü (GEÇTİ için hepsi)

- Üretici `CIKIS 0`; denetçi `CIKIS 0`, `audit.json` `pass_` true ve `delivery_verdict` true; başarısız denetim yok.
- `report.json` sayımları: T1 eğitim satırları S-a 8.640 + S-b 69.157 = 77.797; T2 69.157; S-b dışlanan 8.603 (kart §2.2; `join_v1`/`localization_v1` raporları); 72 grup, band başına 24; sahte grup yok.
- `manifest.json`: kod SHA'sı §1 ile eşit; tohumlar kartla eşit; tepe bellek ≤ 6e9 bayt; süre ≤ 64.800 s.
- K-SHUF ROC-AUC ≤ 0,55.
- Hiçbir doğrulama, kalibrasyon ya da test değeri üretilmemiş; `access_log` yalnız eğitim.
- `audit.json`:
  - `mode` = {code_test: false, groups: "all", skip_refit: false, skip_bootstrap: false, n_boot: 1000};
  - `n_checks` 30 ve `checks` anahtarları tam olarak şu küme: environment, card, constants, outputs_present, locks_chain, rowset_counts, k6_preconditions, strata_k3k6, folds, oof_integrity, features_integrity, param_free_arms, decision_threshold_consistency, report_header_counts, decision_vs_report_thresholds, hp_trials, refit_fold0_b_j, refit_fold0_m_lr_full, refit_fold0_kshuf, metrics_core, metrics_fold, metrics_secondary, metrics_strata, metrics_bootstrap, metrics_t2, kshuf_auc, allowlist, seeds, manifest, access_log;
  - `failed_checks` []; hiçbir denetimde `skipped` ya da `skipped_report_equality` true değil;
  - `code_sha256` §1'deki denetçi SHA'sı; `card_sha256_expected` kart pini; `info.seconds` ≤ 10.800;
  - `warnings` sonuç gate'inde tek tek sınıflandırılır. Kod sınamasındaki sınıflar: 6 × 'manifest.json <dosya> SHA girdisi yok', 1 × 'access_log.jsonl: tanımlanamayan yol'.
- `report.json`: `card_sha256` kart pini; `full_run` true; `synthetic` false; `dev_pseudo_groups` false; `groups_spec` "all"; `n_bootstrap_groups` 72; `train_only` true; `counts` alanlarında `n_rows_T1` 77.797, `n_S_a` 8.640, `n_S_b` 69.157, `n_T2` 69.157, `n_excluded_S_b` 8.603, `expected_counts_checked` true.
- `manifest.json`:
  - `code.sha256` §1'deki üretici SHA'sı; `card.sha256` pin;
  - `imported_code`: §1'deki `generator/audit_static.py` ve `generator/export_graph.py` SHA'ları;
  - `seeds` = {outer_fold 20261110, inner_fold 20261111, model [20261110…20261114], search_seed 20261110, bootstrap 20261112, k_shuf 20261115};
  - `versions` 3.12.10 / 2.3.5 / 1.7.2 / 1.17.0; `threads` üçü de "1";
  - `full_run` true, `dev_pseudo_groups` false, `n_groups` 72;
  - 0 < `peak_mem_bytes` ≤ 6e9 (`peak_mem_gb` GiB'dir ve ölçüt değildir); `elapsed_s` ≤ 64.800.
- Denetçi günlüğü: 0 < `PEAK_WORKING_SET_BYTES` ≤ 6e9.
- `OUT` içinde tam 9 dosya bulunur (`oof_t1.npz`, `oof_t2.npz`, `folds.json`, `hp_trials.jsonl`, `report.json`, `manifest.json`, `access_log.jsonl`, `audit.json`, `audit_access_log.jsonl`); alt klasör yoktur.
- Sonuçların düzeyi ya da yönü ölçüt değildir (betimsel [E]; kart §1). Kısa yol göstergesi (ör. M-MASK'ın öğrenilmiş kollara yakın çıkması) bulgu olarak kullanıcıya bildirilir, tanım değiştirilmez.

## 6. Kanıt sınırı

- Bütün sonuçlar yalnız eğitim bölmesinde kat dışıdır ve [E]'dir; doğrulama/test iddiası taşımaz (kart §1).
- Süre ve bellek kestirimleri [Ö]'dür; ölçülen değerler manifest'te.
