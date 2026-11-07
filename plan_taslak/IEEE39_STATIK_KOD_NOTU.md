# IEEE39 statik adım kodu: tasarım notu (S-kod; S-a39 ve S-b39)

**Durum:** TASLAK — kod gate'ine girmemiştir; hiçbir kod gerçek veriyle koşturulmamıştır. Bu not hiçbir koşuyu, TDS'yi ya da ek yazımını yetkilendirmez.
**Kaynak:** `on_kayit/IEEE39_VERI_SOZLESMESI.md` v0.6 (§2.2, §5–§10), `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` §6–§9, `on_kayit/EK_S_STATIK_TEMIZ.md`, `on_kayit/EK_Sb_SIBER_TUREVLER.md`, `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md`. IEEE14 statik kodu (`static*.py`, `audit_static.py`, `code_test_static.py`, `combined_report.py`) değişmeden bırakıldı; IEEE39 dosyaları yeni adlarla yazıldı.
**Kanıt etiketleri:** [S] bu oturumda ölçüldü (komut + çıktı aşağıda), [Ö] tasarım önerisi/yorum, [A] açık: tanım belirsizliği, kök ajan/kullanıcı kararı gerekir (kod çözmedi).

## 1. Dosyalar

| Dosya | İş |
|---|---|
| `generator/static_core39.py` | çekirdek: ölçüm/WLS (maskeli), gözlemlenebilirlik, sinsi saldırı, T1 telemetri, C3 kuralları, 9 türev, kayıt şemaları, T7, dışa aktarım |
| `generator/static39.py` | sürücü: `--stage a|b [--approved] [--smoke N] [--sa-dir DIR] [--runs-root DIR] [--lock P] [--annex P]`; kilit/onay eki fail-closed; T13b alt süreç |
| `generator/audit_static39.py` | bağımsız denetçi (generator modüllerini içe aktarmaz; C3/telemetri sınırları sözleşme tablosundan elle) |
| `generator/code_test_static39.py` | kod sınaması (yalnız pilot eğitim noktaları + sentetik kimlikler); çıktı `runs/ieee39_static_codetest_<sürüm8>/` |
| `generator/combined_report39.py` | ana + ek + birleşik rapor → `<runs-root>/ieee39_combined_v1/report.json` |
| `generator/verify_locks39.py` | ana kilit IEEE39 + Sa39 + Sb39 + dondurulmuş IEEE39 belgeleri (`verify_locks.py` değişmedi) |
| `feature_schema_ieee39_1.3.0.json` | şema 1.3.0-39 (birincil 11 / ikincil 12 alan; `dims` + `mask_avail: 229`; `kappa_order` = dondurulmuş 3 κ; yasak liste = 39.1.2 ∪ Ek S-b §7 ∪ `stealth_pass_cal`) |
| `c3_rules39.json` | C3 kural listesi (vakadan; sözleşme §6.3 tablosuyla karşılaştırılır) |

Girdiler: ana koşu `runs/ieee39_full_v1/`, ek koşu `runs/ieee39_full_v1_ext_297bb456/`, birleşik `runs/ieee39_combined_v1/`, kilit `on_kayit/analiz_kumesi_kilidi_ieee39.json`. Çıktılar `runs/ieee39_static_a_<sürüm8>/`, `…_b_…`, duman `…_<a|b>_smoke_<sürüm8>/`, kod sınaması `runs/ieee39_static_codetest_<sürüm8>/`. Sürüm = SHA-256(`gen_core39.py` + `static_core39.py` + `static39.py`).

## 2. §2.2 kararları 1–12 → dosya:işlev

| # | Karar | Uygulama |
|---|---|---|
| 1 | C2-V `'angle'`: çekiliş hedef baraların açılarında; izdüşüm/Newton **38** açı sütununun hepsinde | `static_core39.attack_stealthy_masked` (`mask_mode='angle'`: `draw_cols` = hedef açılar; `allowed` = 38 açı sütunu); `build_derivative` (fam `C2-V`); sınama `code_test_static39.s_t9` |
| 2 | C3 durdurması test dışı ilk 500 C3 kaydında bir kez; `parent_se_not_ok` hariç | `static39.run_b` (`c3_first`, `c3_checked`; yalnız `STAT_SPLITS` grupları) |
| 3 | D1 p = 0,30 ve D2 en büyük k durdurmaları grup sonunda birikimli, ≥ 100 kayıt | `static39.run_b` (`unobs`, `sc.D1_STOP_THR` %10, `sc.D2_STOP_THR` %15 [A39-2 (c)], `sc.D_STOP_MIN_N`, `sc.D2_K_MAX` = 4); `code_test_static39.s_t14` ön ölçüm |
| 4 | K2'de pay yok (\|Δ\| ≤ 1e-8 kesin) | `static_core39.c3_values` (`K2_TOL`), `c3_check_h` (K2 için `+ 0.0`); sınama `s_t2` |
| 5 | Neden kodları `parent_se_not_ok`, `attack_infeasible`; gözlemlenemezde `stealth_pass = −1`, `n_critical = −1` | `build_derivative`, `_stealth_loop`, `_fail`; `se_eval` (ayrıca `stealth_pass_cal = −1`); sınama `s_t5`, `s_t13` |
| 6 | Dışa aktarım yalnız `feasible = 1 ∧ se_code = ok` | `static39.run_b` (`rows` süzgeci), `static_core39.export_rows`; kayıtlar silinmez |
| 7 | Denetimde gözlemlenebilirlik yeniden sınaması: ≈ 2.000 rastgele DoS + mevcut WLS kanalı ≤ 176 olan bütün kayıtlar + bütün gözlemlenemezler | `audit_static39.audit_b` (`p_rand = 2000 / beklenen DoS kaydı`, `RAND_CAP`, `m_av <= 176`, `se == 'unobservable'` hep) |
| 8 | S-a39 klasörü belirsizse S-b39 durur | `static39.locate_sa` (`sys.exit`) |
| 9 | `--smoke N`: yalnız eğitim grupları; `success` hep false | `static39.smoke_groups`; `crit['tests'] … and not SMOKE`; onay eki aranmaz (kilit aranır) |
| 10 | C3 kabulü S-b39 duman koşusunda (eğitim) ölçülür | `run_b` raporu `tests.T5.report.c3_accept_rate`, `c3_accept_first500`; kod sınaması `s_t15_c3` |
| 11 | Bütçe saati sürdürmede sıfırlanır; toplam süre günlükten | `static39.init_out` (`resume` olayı), `run_a/run_b` (`T0` oturum başına), `total_wall` (günlükte oturum başına en büyük `elapsed_s` toplanır); rapor `wall_s_this_session`, `wall_s_total` |
| 12 | `-O` ile çalıştırılmaz | her dosyanın başında `if not __debug__: raise SystemExit`; kapılar `assert` değil `die()/sys.exit`; sınama `s_env` |

Ek dersler: B1 (kilit eki SHA sınaması boş geçemez) → `static39.locate_sa` (manifest/report/audit + 120 kayıt dosyası zorunlu, eksik/boş liste durdurur), `verify_locks39.check_annex`, `static39.verify_annex` (zorunlu alan ve kod SHA listesi); B2 (denetim `a`'yı `c`'den kendi h(x)'iyle kurar) → `audit_static39.audit_b` (`a_recon`); `c_A = −1` → `sc._fail`.

## 3. §5–§7 kuralları → dosya:işlev

| § | Kural | Uygulama |
|---|---|---|
| 5.1 | 209 WLS (185 gerçek + 24 sanal), n = 77, z 229, 205 sensör, 39 RTU | `static_core39` (`M`, `NST`, `SENSOR`), `g.RTU`; rapor `static39.run_a` `sensor_count` |
| 5.2 | nokta başına 4 gürültü, düz başlangıç WLS, `se_code ≠ ok` kayıt silinmez | `sc.clean_record`, `static39.run_a` |
| 5.2 | tohum 20261105; anahtarlar (30, gid, did, pidx, k), 406 (S-a T16), 408 (S-b T16), (998, …) kod sınaması | `sc.SEED`, `sc.rng_of`; `run_a` `t16(…, (406,))`; `run_b` `sc.rng_of(408)`; `code_test_static39.rk` |
| 5.2 | T2, T3 (dof 132), T7, T8, T13b-a, T16, S-T0 | `static39.t2_all/t2_report`, `run_a` (KS `chi2(M − NST)`), `t7_all`, `t8_report`, `run_t13b`, `t16`, `sc.s_t0_check` |
| 5.2 | koşullanma ≈ 1e10: `wls` değişmez | `sc.wls_masked` (g.wls ile aynı işlem sırası; S-T0 bit düzeyi); T16 bozulmuş başlangıçlar |
| 6.1 | 9 türev; `a = h(x₀+c) − h(x₀)`; tb 1–3 bara, slack hariç 38; 12 sanal bara Newton düzeltmesiyle | `sc.build_derivative` (`all_b` = REF hariç), `attack_stealthy_masked` |
| 6.1 | ret nedenleri `null_space_trivial`, `magnitude_out_of_band` ([0,9; 1,1]), `zi_leak` (≤ 1e-4·σ_ZI), en çok 20 deneme | `attack_stealthy_masked`, `_stealth_loop` (`MAX_TRIES`); sınama `s_t13` |
| 6.1 | büyüklük havuzu: G = 1 komşular (kayma, yük basamağı), yalnız test dışı | `sc.magnitude_pool` (op_id'ye göre sıralı: bkz. [A-14]) |
| 6.1 | tohum FDIA (31, f, …), DoS (32, f, …), D3 saldırısı (31, 7, …) | `build_derivative` (`F_FDIA`, `F_DOS`) |
| 6.2 | A39-1 (a): \|R\| ∈ {8, 9, 10, 11} eşit olasılık; yapısal ön süzgeç YOK; durdurma eşiği YOK; kabul raporlanır | `sc.C2R_SIZES`, `build_derivative` (`C2-R`); `s_t10` |
| 6.3 | K1 V ∈ [0,90; 1,10] | `c3_values` (`VLO`, `VHI`) |
| 6.3 | K2: 12 sanal bara × P, Q | `c3_values` (`ZI_BUS_IDX`) |
| 6.3 | K3: 17 saf yük; P ≤ 0; \|P\| ≤ 2,0 × 1,05 × 1,05 × P0; Q bandı min/max(0,7·r·P ; 1,3·r·P) ± 0,09 (bara 24'te Q0 < 0) | `c3_values` (`LOAD_PURE`, `P_UP`, `Q_RAT`, `Q_MARGIN`); `s_t2` bara 24 örneği |
| 6.3 | K4: saf üretim 30, 32–38: P ∈ [0,55; 1,00]·pmax, Q ∈ [QMIN, QMAX] | `c3_values` (`GEN_PURE`, `GEN_LIM`) |
| 6.3 | K5: karma 31 ve 39 (slack P ∈ [3; 9], Q ∈ [−1,73261; 5,7485]); A8-K3 ayrışımı; P_yük ∈ [0; 2,0·1,05·1,05·P0] | `c3_values` (`MIXED`, `GEN_LIM[REF]`) |
| 6.3 | K6: supp(a) ⊆ A, telemetri §6.4 | `c3_check_h` |
| 6.3 | göreli kural (`d(x_t) ≤ d(x̂) + 1e-9`, etkilenen baralar, c = 0 geçer) | `c3_check_h`, `c3_check` |
| 6.3 | sınırlar vakadan tanımlanır; `c3_rules39.json` üretilir ve sözleşme tablosuyla karşılaştırılır | `sc.GEN_LIM` (vaka), `sc.CONTRACT_GEN` (tablo, elle), `sc.contract_mismatches`, `sc.c3_rules`; `static39.check_inputs` (dosya = üretilen, uyuşmazlık = durdur); `s_c3_rules`; `audit_static39.audit_c3_rules` (bağımsız tablo) |
| 6.3 | kural değişikliği yolu (≤ 1 kez) | kodda YOK: oran raporlanır, kod sessizce değişmez (`s_t15_c3` notu) |
| 6.4 | T1: saf üretimde a_Pg = ΔP, a_Qg = ΔQ; karma 31, 39 A8-K3; slack kuralı | `sc.telemetry_expect`, `apply_telemetry_T1`; `s_t3` (bara 1/9 → 39, bara 6 → 31) |
| 6.4 | C2-R'de gereken telemetri erişimde değilse ret | `_stealth_loop` (`access_ok`); `s_t3` |
| 6.5 | D1 p ∈ {0,05; 0,10; 0,20; 0,30}, sanal kanallar düşmez | `build_derivative` (`D1`), `_loss_mask`; `s_t14` |
| 6.5 | D2 A39-2 (c): k ∈ {2, 4} (2/3, 1/3); eşik %15; D3 = C2-F + D1 (p = 0,10), saldırılan kanallar muaf | `sc.D2_K`, `build_derivative` (`D2`, `D3`); `s_t4`, `s_t14` |
| 6.5 | gözlemlenebilirlik: ağırlıklı H s_min/s_max > 1e-8; dof = m − 77 | `sc.observability` (düz başlangıç Jacobian'ı u başına önbellekli), `se_eval`; `s_t5` |
| 6.6 | T4, T5, T6, T7, T8, T13b-b, T16, S-T0 | `static39.run_b` (`b_scan`, `T4`…`T16`, `S_T0`) |
| 6.6 | S-T2…S-T13, S-T3 (bara 1/9→39; 31), S-T5 (tek RTU 39/39 + sabit küme), S-T12 (30→2, 31→6, 32→10, 33→19, 35→22 + 38 baralık sınıf) | `code_test_static39.s_t2…s_t13` |
| 6.6 | `audit_static39` üretim kodunu içe aktarmaz, `a`'yı `c`'den kurar | `audit_static39.audit_b` |
| 6.6 | DoS altında yanlış alarm; `nonconv` ayrı; yalnız telemetriye dokunan C1 | `b_scan` → `tests.T5.report` (`dos_false_alarm`, `se_code_by_family`, `c1_telemetry_only`) |
| 6.6 | temiz kayıtlarda `stealth_pass` yanlış alarm payı (payda ile) | `static39.run_a` → `report.clean_false_alarm` (`sc.clean_alarm`); S-b raporu S-a'dan aktarır |
| 6.6 | kritik makine kanal kümesine dokunan saldırı payı (S*'teki κ) | `sc.crit_channel_set`, `static39.crit_channels`, `b_scan` (`crit_touch`) — [A-7] |
| 6.6 | göreli gürültü σ/\|h\| tablosu | `audit_static39.relative_noise` (S-a denetimi) — [A-8] |
| 6.6 | DSA kararını etkileyebilecek saldırı payı | hesaplanmaz — [A-6]; yerine betimleyici \|ΔP̂_crit\| nicelikleri |
| 6.6 | `stealth_pass_cal`: J < χ²(0,99; dof) ∧ max\|r_N\| < z_Šidák(m; %1), m = mevcut gerçek WLS kanalı − `n_critical` | `sc.stealth_flags`, `sc.sidak_z`, `se_eval`; denetimde bağımsız `audit_static39.stealth_calc` — [A-5] |
| 7 | yeni dosya `feature_schema_ieee39_1.3.0.json`; 11/12 alan; yasak = 39.1.2 ∪ Ek S-b §7 ∪ `stealth_pass_cal`; tamlık; T7: 3 negatif + tamlık negatifi; `record_id` sütunu | `sc.load_schema_39`, `sc.t7_check_39` (kimlik sütunu ayrı), `static39.t7_all` (4 negatif), `sc.export_rows`; `code_test_static39.t7_schema` |
| 8 | bölme dosyaları değişmez; test'te yalnız sayım; kilit zinciri | `static39.check_inputs` (`MAIN_SPLIT_SHA`, `EXT_SPLIT_SHA`), `STAT_SPLITS`, `DESC_SPLITS`, `t2_report`; `verify_locks39.py`; `locate_sa` — [A-1] |
| 9 | tek süreç, BLAS = 1, bütçe ölçülen hızla | her dosyanın başı (`OPENBLAS/OMP/MKL = 1`, manifest `blas_threads`), `static39.verify_annex` (`butce_s` zorunlu), T13b yalnız sıralı alt süreç |
| 10 | onay eki fail-closed; kod gate dersleri | `static39.verify_annex`, `check_inputs`, `main` (`--approved`); `code_test_static39.s_failclosed` |

Saklanan kayıt alanları: `kappa_id` YOK (birincil satırda yok, §7); `stealth_pass`/`stealth_pass_cal` yalnız S-b kayıtlarında; S-a kayıtları IEEE14 `A_FIELDS` ile aynı biçimde.

## 4. Doğrulama (bu oturumda; ANDES yüklenmeden)

Bellek kısıtı nedeniyle gerçek `gen_core39` (ANDES yükler) içe aktarılmadı. Test için scratchpad'de `gen_core39` **kalıbı** kuruldu: vaka xlsx'inden (`ieee39_full.xlsx`, SHA `9c2048dc…`) pandas ile okunur; `h`, `jac`, `wls`, `measure`, `ZI`, `RTU`… gerçek dosyadan satır satır kopyalandı. Kalıp–gerçek eşdeğerliği: pilot `points.json` 180 noktasında `h_full(p) − h_true` en büyük farkı **0,0** [S]. Kalıpla çalışan kodun gerçek `gen_core39`'a bağımlılığı yalnız ad düzeyindedir (`g.F, g.T, g.RTU, g.PV_LO, g.ALPHA_MAX, g.SLACK_LO, g._net.PV.qmin.v, g._net.Slack.qmin.v, g.BIDX, g.ZI_BUSES` …); `Slack` ANDES'te `PVData`'dan türer (qmin/qmax var) [S, `andes/models/static/slack.py`]. Bu adlar gerçek içe aktarmayla **doğrulanmadı**.

Aşağıdaki sonuçlar kalıpla, pilot eğitim noktalarında alındı (tam `code_test_static39.py` koşulmadı):
- `contract_mismatches() = []`: vakadan türeyen jeneratör sınırları sözleşme §6.3 tablosuyla, karma {31, 39}, saf üretim {30, 32–38}, 12 sanal bara, 17 saf yük aynı [S].
- `c3_rules39.json` üretildi; geri okuma eşitliği doğru [S].
- Tek tek koşulan sınamalar (`code_test_static39.py` işlevleri, kalıp + pilot eğitim noktaları; küçültülmüş örnekle: 40–60 temiz kayıt): S_ENV, S_C3_RULES, S_DECISIONS, S_T0 (50/50 bit düzeyi), S_T1, S_T2 (C3 birim sınamaları, bara 24 Q0 < 0, K5 karma 31 ve 39 dahil), S_T3 (saf üretimde 8/8, karma 5/5, değişmeyen = 0, C2-R erişim reti 2/2), S_T4 (k = {2, 4}), S_T5, S_T6, T7 (pozitif + 4 negatif), S_T8 (bit düzeyi, 36 çift), S_T9, S_T10, S_T11, S_T12, S_T13, S_T14, S_T15_C3, S_T16 (S-a biçimi, 40 kayıt), S_FAILCLOSED (alt süreçli kısım scratchpad kopyasında) — **hepsi geçti** [S]. Tam kod sınaması (200 kayıt, S-T7 yeniden üretim alt süreçleri) koşulmadı; S_T7 (3 süreç) ayrıca koşulmadı (ANDES yüklü alt süreç gerektirir).
- Duman koşusu (scratchpad'te SAHTE dünya: pilot noktalarından 120 gruplu points.json, grup başına 5 çapa + d0'a 1 yük basamağı = 6 nokta; gerçek bölme dosyaları; sahte kilit; T13b alt süreci süreç içinde çağrıldı) `static39.py --smoke 1`: **S-a** T2/T3/T7/T8/T13b-a/T16/S-T0 hepsi True, `success=false` (duman, beklenen); `audit_static39.py` PASS (sayım, biçim, gürültü tutarlılığı, T3, T8, T13b, c3 kural dosyası). **S-b** (216 türev): T4, T6, T7, T8, T13b-b, S-T0 True; `audit_static39.py` bütün kontrolleri geçti (biçim 0 ihlal; `a_recon` bağımsız yeniden kurma, T1 telemetri, C3 göreli kural, D2/D1/D3 kuralları; gözlemlenebilirlik örneklemi 71 kayıt 0 hata). T16 **False**: bkz. [A-16]. Bu sahte dünyada ölçülen oranlar (24 temiz kayıt/aile, yalnız kod doğrulaması; bilimsel sonuç DEĞİL): C3 kabul 0,96 (60 kayıtlı ayrı ölçümde 0,90), C2-R aile kabulü 0,17 (S-T10, 60 kayıt: 0,22; sözleşme beklentisi %2–5 [E]), eski `stealth_pass` sinsi ailelerde ≈ 0,79 ↔ `stealth_pass_cal` ≈ 1,0 (sözleşme §6.6 beklentisiyle uyumlu yön), D2 k = 4 gözlemlenemez 1/11 (S_T14: 1/18; eşik %15; küçük örnek).
- S-T5 için bağımsız yöntemle (ağırlıksız H, `matrix_rank`) taranan: tek RTU 0/39 gözlemlenemez; çift 5/741 (%0,67, sözleşme tablosu %0,6 ile uyumlu); üçlü 191/9.139 (%2,1). Kod ölçütü (ağırlıklı s_min/s_max > 1e-8) tek ve çiftte aynı; üçlülerde yalnız (15, 20, 22) ayrışır (rank tam, oran 6,4e-9) — sözleşme §6.5'in önceden belirttiği "ölçüt rank'tan biraz fazla eler" durumu [S].
- S-T12 sınıfı (`tb` kipinde tek baralı hedef): 38'in 30'u `null_space_trivial` (1–23, 25, 27, 30–33, 35); önemsizler 24, 26, 28, 29, 34, 36, 37, 38 — sözleşme listesiyle birebir, düz başlangıçta ve 3 işletme noktasında [S].
- `verify_locks39.py`: gerçek depoda 18 dondurulmuş giriş eşleşti, ana kilit henüz yok (beklenen, çıkış 1); sentetik kökte zincir, tahrif, eksik/boş liste durumları beklendiği gibi yakalandı [S].
- `combined_report39.py`: pilot dosyalarından sentetik ana/ek kopyasıyla çalıştı; T8 birleşik 72/18/12/18 ve bant başına 24/6/4/6 geçti [S].

## 5. Açık maddeler [A] ve belirsizlikler (kod çözmedi)

- **[A-1] Kalibrasyon bölmesi.** Görev "kal bölme açılmaz" diyor; sözleşme §8, Ek S E3 ve IEEE14 uygulaması T3, durdurma, büyüklük havuzu ve T16'yı "test dışı" (train + val + **cal**) yapıyor. Kod sözleşmeyi izledi (`STAT_SPLITS`); bölme-bazlı betimleyici tablolar kapı N4 gereği test dışı üç bölme için (`DESC_SPLITS = STAT_SPLITS`; Ek S §8), test için yalnız sayım. Cal'in havuzlara girmesi (özellikle saldırı büyüklük havuzu ve T3 havuzu) kararı gerektirir; `STAT_SPLITS` tek yerden değişir.
- **[A-2] Nokta sayısı.** Sözleşme "≈ 3.600 nokta"; IEEE14 kodu 30 nokta/grup dayatıyordu. Burada her grupta 5 çapa (d0–d4) ve tekil pidx aranır, beklenen kayıt sayıları gerçek nokta sayısından türetilir, düzen raporlanır (`layout`). Eksik komşulu grupların kabul edilip edilmeyeceği belirsiz.
- **[A-3] Kilit biçimi.** IEEE39 ana kilidi henüz yok. Kod IEEE14 biçimini varsayar: `sha256` {göreli yol: tam SHA}, `analysis_set.runs` = [`runs/ieee39_full_v1`, `runs/ieee39_full_v1_ext_297bb456`], `n_groups = 120`, `split_groups`, `dsa_test_evaluation_before_lock = false`; girdi olarak iki `points.json`, ana `split_assignment.json`, ek bölme dosyası ve `generator/gen_core39.py` listelenmelidir. Sa39/Sb39: `parent_lock_sha`, `parent_files_unchanged`, `run_dir`, `static_a_files` / `static_b_files` (IEEE14 ile aynı alan adları); dosya adları `analiz_kumesi_kilidi_ieee39_ek_Sa39.json`, `…_Sb39.json` varsayıldı. 60 grup yedeği (EK60 §3 (c)) kodda yok.
- **[A-4] Onay eki.** Sözleşme adını/alanlarını vermiyor. `on_kayit/IEEE39_STATIK_KOSU_ONAYI_<a|b>.json` (kendi uydurmam; `EK_M1a_KOSU_ONAYI.json` örnek alındı). Zorunlu alanlar: `stage`, `kod_sha256` (7 dosya), `sozlesme_sha256`, `lock_sha256`, `kodtest_rapor_sha256`, `kosu_karti` {`path` (on_kayit altında), `sha256`}, `pip_freeze_sha256`, `butce_s` (≤ §9 üst sınırı: a 4 sa, b 36 sa), `hiz_olcumu`, `sorumlu`, `donanim`, `kullanici_onay_tarihi`; S-b için `sa_kilit_eki_sha256`. Ayrıca `runs/ieee39_static_codetest_<sürüm8>/report.json` `all_pass = true` ve aynı sürüm olmalı.
- **[A-5] `stealth_pass_cal`.** z_Šidák(m; %1) iki yanlı, bağımsızlık varsayımlı ailesel %1 olarak okundu (m = 185 → 4,036; sözleşme "≈ 4,03"); `max|r_N|` sanal/kritik kanallarda 0 olduğundan dahil edilmesi sonucu etkilemez. Alan yalnız S-b kayıtlarında; S-a temiz kayıtlarda saklanmaz (temiz yanlış alarm payı raporda). Tanımın başka okuması (tek yanlı, m'nin tanımı) kararı değiştirebilir.
- **[A-6] DSA'yı etkileyen saldırı payı.** |ΔP̂_crit| ≥ (eşik − P̂_crit) için eşik t_κ M-39 eğitiminde seçilir; statik adımda yok. Eşik tabanlı pay hesaplanmadı; betimleyici ΔP̂_crit nicelikleri (κ × aile) yazılıyor.
- **[A-7] Kritik makine kanal kümesi.** v0.2 §5.4 kural 3: makine barasının P, Q enjeksiyonu; **bağlı** dalların akışı (iki uçtan biri o bara olan dalların gönderen uç Pf/Qf kanalları); Pg/Qg; V. Makine = `ieee39_freeze.json` `p_crit_frozen` (S* κ'ları için). Alıcı uç akışının dahil edilmesi bir yorumdur.
- **[A-8] Göreli gürültü tablosu.** "σ/|h| dağılımı" Pf ve (sanal olmayan) enjeksiyon P için q5/medyan/q95, test dışı noktalarda, denetimde hesaplanıyor; sözleşmedeki IEEE14/IEEE39 karşılaştırma değerleri bu tanımla üretilmiş mi belirsiz.
- **[A-9] Sabit gözlemlenemez kümeler.** S-T5 sabit örnekleri (5 çift, 6 asgari üçlü; sınır üçlüsü (15, 20, 22)) bu oturumda kalıpla bağımsız yöntemle hesaplandı [E]; gate gerçek `gen_core39` ile bağımsız yeniden üretmelidir. Sözleşme yalnız "bağımsız yöntemle bulunmuş bir RTU kümesi" der; hangi ve kaç küme olacağı yazılmamış.
- **[A-10] `record_id` sütunu ve T7.** Sözleşme §7: dışa aktarım `record_id` taşır, kimlik yasak listede kalır; T7'nin "sütunlar = izin listesi" koşulu kimlik sütununu dışarıda bırakacak şekilde okundu (`sc.ID_COLUMNS`).
- **[A-11] `kappa_id` saklama.** IEEE14 S kayıtları `kappa_id` saklıyordu; §7 birincil satırda yok dediği için saklanmıyor; ikincil satır açılımı M-39'da.
- **[A-12] (998, …) öneki.** Yalnız kod sınamasının kendi çekilişlerinde (`rk`) kullanıldı; `build_derivative` içindeki üretim anahtarları (31/32, …) sınamada da aynen çalışır (IEEE14 sınamasındaki gibi, S-T7/S-T8 bunu bit düzeyinde sınar). Üretim anahtarlarının tamamen (998) altına alınması istenir mi belirsiz.
- **[A-13] Bütçe.** Gerçek koşuda bütçe onay ekindeki `butce_s`; §9'daki geçici üst sınırlar (4 sa, 36 sa) yalnız smoke varsayılanıdır. Üst sınırın onay ekinde de zorunlu olup olmadığı yazılmamış.
- **[A-14] Büyüklük havuzu sırası.** IEEE14 havuz sırası `points.json` sırasıydı; burada `rng.choice(ctx.mags)` tekrarlanabilirliği için noktalar `op_id`'ye göre sıralanır (IEEE14'ten bilinçli sapma).
- **[A-15] Test bölmesi T2.** IEEE14 gibi test noktalarında T2 yalnız geçti/kaldı ve sayı (bool + `by_split` fail sayıları); `max_err` yalnız test dışı.
- **[A-16] T16 ölçütü ve DoS maskeli WLS.** S-b duman koşusunda (194 saldırılı/DoS kaydı × 2 bozulmuş başlangıç) T16 `max|Δx̂| < 1e-4` **geçmedi** (en büyük fark 0,183). Tek vaka teşhis edildi [S, scratchpad `t16diag2.py`]: `D1` kaydı, 151 mevcut WLS kanalı; bozulmuş başlangıçtan yakınsayan çözüm **daha düşük J** veriyor (66,08 ↔ 66,65; düz başlangıç çözümü yerel en küçük) — yani kod hatası değil, maskeli WLS'nin çok yerel en küçüklü olması. Aynı kayıtlarda başka rastgele başlangıçlarla (388 deneme) hiç ihlal çıkmadı: ihlal oranı ≈ 1/388 ile 0 arasında. Üretimde T16 (S-b: 200 kayıt × 2) bu yüzden ara sıra kalabilir; sözleşme §5.2/§6.6 ölçütü ve kalan yol (kullanıcıya gidilir, eşik sonuca bakılarak değiştirilmez) kök ajan kararıdır. Kod ölçütü değiştirmedi.
- **Yapılmayanlar.** `run_static_checks39.sh` (yazım listesinde yok) ve `report`'u IEEE14 `run_static_checks.sh` düzeninde sıralayan kabuk betiği yazılmadı; `code_test_static39.py` ve gerçek duman koşuları ANDES yüklü süreçte, bellek uygun olunca koşturulmalı.

## 6. Gate tur 1 düzeltmeleri (BLOCK: B1, B2; notlar N1–N10)

Aynı yeni dosyalarda; mevcut dosya değişmedi. ANDES/`gen_core39` yüklenmeden (kalıp + pilot eğitim noktaları) sınandı; sonuçlar bölüm 6.3'te.

### 6.1 Bloklayıcılar
- **B1 erişim günlüğü.** `static39.py`: her açılan girdi `access_log.jsonl`'a yazılır — `logfile(path, role, split)` → {`t`, `session`, `stage`, `path`, `sha256`, `role`, `split` (kayıt dosyaları)}. Kapsam: ana kilit ve kilitte listelenen her dosya (SHA doğrulaması), onay eki, kod SHA denetimleri, iki `points.json`, iki bölme dosyası, dondurma kaydı, şema, c3 kuralları, sözleşme, Ek S/S-b, koşu kartı, kod sınaması raporu, S-a manifest/report/audit/kilit eki Sa39, `t13_repro.jsonl` ×2 ve bütün kayıt dosyaları (`rec_log`/`rec_load`: rol `records:<write|structural-check|count|export|stat>`). Test bölmesi kayıt dosyası yalnız `write`, `structural-check`, `count`, `export` ile açılabilir (kodda `RuntimeError`; denetçi ayrıca sınar); `stat` yalnız test dışı. T13b alt süreci de aynı günlüğe (kendi `session`'ı) yazar. Tampon çıktı klasörü hazır olunca (`init_out`) boşaltılır; sürdürmede eklenir. `code_test_static39.py`: pilot girdileri (points, bölme), S-T1 referansı, şema, c3 kuralları ve sınanan kod dosyaları → kod sınaması klasöründe `access_log.jsonl`. `audit_static39.audit_access` (`checks.access_log`): her girdi kayıtlı ve SHA'sı bugünkü dosyayla aynı; zorunlu girdiler rol + manifest SHA'sıyla aranır (kilit, onay eki, iki points, iki bölme, şema, c3, gen_core39, sözleşme; S-b: S-a manifest, dondurma kaydı, gerçek koşuda S-a report/audit/kilit eki; gerçek koşuda T13a listesi ×2); bölge alanı grup bölmesiyle aynı; test kayıt dosyaları yalnız izinli rollerle; her kayıt dosyası için `records:write` girdisi (S-b'de ebeveyn S-a dosyaları için de); etiket dosyası açılmamış.
- **B2 hız ölçümü.** `code_test_static39.s_speed` (rapor: `speed`): `clean_record` sn/kayıt (6 eğitim noktası × 4 gürültü), `build_derivative` sn/aile (her temiz kayıt için 9 türev), yapısal tarama maliyeti, T2 ve `wls_masked` sn/çağrı, T13b alt süreç maliyeti (S-T7 çocuk süresinden: başlangıç + 10 çapa), S-a39 (14.400) ve S-b39 (129.600) tahmini bileşenleriyle, §9 üst sınırlarıyla karşılaştırma ve ölçüm anındaki makine yükü. Yalnız rapor (ölçüt yok). S-b biçimli T16 (`s_t16_b`, rapor: `t16_b_report_only`): aynı eğitim saldırılı + DoS kayıtlarında 2 bozulmuş başlangıç; max|Δx̂| nicelikleri, yerel en küçük vakaları (> 1e-4), daha düşük J'li vakalar, aile dağılımı. Ölçüt değişmedi.

### 6.2 Notlar
- **N1** smoke bütçesi 1 sa (a) / 2 sa (b) (`SMOKE_BUDGET`); gerçek koşuda onay eki `butce_s` > §9 üst sınırı (4 sa / 36 sa) → durur (`verify_annex`).
- **N2** `verify_annex`: `kosu_karti` (on_kayit altında yol, `..` yok, SHA), `pip_freeze_sha256` (bu ortamın `pip freeze` SHA'sı), kod sınaması raporunun manifestindeki `code_test_sha`, `audit_sha`, `c3_rules_sha`, `feature_schema_sha`, `static_core39_sha`, `static39_sha`, `gen_core39_sha` güncel dosyalarla çapraz denetlenir (`CT_CROSS`).
- **N3** boş/başarısız `pip freeze` ya da `numpy==`/`scipy==` satırı yok → ölümcül (`static39.pip_freeze_text`; kod sınaması da kullanır).
- **N4** `DESC_SPLITS = STAT_SPLITS`: cal için bölme-bazlı tablo (Ek S §8:192–201) yazılır; test için yalnız sayım. [A-1] hâlâ geçerli (cal'in havuzlara girişi kararı).
- **N5** `dos_false_alarm` yalnız D1/D2 (saldırısız); D3 hariç.
- **N6** şema: `dims.mask_avail = 229`; `kappa_order` = `ieee39_freeze.json` `kappa_set` (Line_4@2, Line_11@6, Line_17@10; Line_30@25 yasak listede kalır).
- **N7** `verify_locks39.py` FROZEN: S6, K1 (`379d8a68…`), `ieee39_shard_plan.json` eklendi (depoda 21 giriş eşleşiyor); Sb39 için `root_lock_sha` ana kilitle denetlenir.
- **N8** göreli gürültü tablosu satırları: tüm test dışı, yalnız çapalar, taban topoloji, α ≈ 1 (|α − 1| ≤ 0,05). Gerçek temel vaka güç akışı (ANDES) burada yok; "temel vaka" yorumu açık [A-17].
- **N10** S-T1 referansı `runs/ieee39_codetest_v2/features_codetest_primary.npz` (yoksa sınama hata verir).

### 6.3 Kullanıcı kararına bırakılanlar
- **[A-6] DSA'yı etkileyen saldırı payı** — eşik t_κ M-39 eğitiminde seçilir; statik adımda hesaplanmaz; betimleyici |ΔP̂_crit| yazılır. Karar: kullanıcı/kök.
- **[A-16] T16 ölçütü** — maskeli WLS çok yerel en küçüklüdür; ölçüt değiştirilmedi, `s_t16_b` bölümü kanıt üretir. Karar: kullanıcı/kök.
- **[A-17] "Temel vaka"** (N8) — ANDES temel güç akışı mı, α ≈ 1 alt kümesi mi?

### 6.4 Gate tur 1 sonrası doğrulama [S] (kalıp + pilot eğitim noktaları; scratchpad)
- `py_compile`: 6 .py dosyası derlendi.
- Duman S-a/S-b (sahte 120 gruplu dünya, `--smoke 1`): `audit_static39.py` her ikisinde **PASS**, `checks.access_log` dahil (S-a 36, S-b 44 günlük satırı; zorunlu girdiler bulundu, SHA'lar eşit, kayıt dosyaları `records:write` girdili). Günlüğe sokulan yapay ihlaller yakalandı: test bölmeli dosyanın `stat` rolü (`test_role`), SHA uyuşmazlığı, eksik zorunlu girdi, etiket dosyası (`labels_opened`). Smoke yalnız eğitim grubu işlediği için gerçek test-bölmesi kayıt girdisi bu koşularda yok.
- Kod sınaması işlevleri: S_FAILCLOSED (yeni onay eki alanları: koşu kartı sha/yol/`..`, pip freeze SHA'sı, bütçe üst sınırı sınırda geçer, aşınca durur, kod sınaması raporu çapraz denetimi bayatsa durur) ve S_T1 (referans `ieee39_codetest_v2`) **geçti**; S_SPEED ve S_T16_B çalıştı.
- **Hız (yüklü makinede: 16 mantıksal çekirdekte ≈ %34–44 CPU, ANDES koşusu sürerken; tek süreç):** `clean_record` ≈ 0,19–0,28 sn/kayıt; 9 türev toplamı ≈ 3,2–4,4 sn/temiz kayıt (C2-R ≈ 0,84, C3 ≈ 0,78, D3 ≈ 0,66 sn); T2 ≈ 0,16 sn/nokta; `wls_masked` ≈ 0,18 sn. Tahmin: **S-a39 ≈ 0,95 sa** (14.400 temiz kayıt 0,77 sa + T2 0,16 sa + T16; T13b çocuk maliyeti tam kod sınamasında S-T7'den eklenir), **S-b39 ≈ 12,9 sa** (129.600 türev; T13b hariç) — §9 kestirimleriyle (0,5–2 sa; 10–30 sa) ve geçici üst sınırlarla (4 sa; 36 sa) uyumlu. Bu sayılar onaydan önce gerçek ortamda yeniden ölçülmelidir.
- **T16 (S-b biçimi, rapor):** `s_t16_b` anahtar (998, 17) ile 194 kayıt × 2 başlangıç = 388 denemede **0** yerel en küçük vakası (max fark p100 = 3,9e-8); üretim anahtarlı `static39` T16'sı (408) aynı kayıtlarda 1/388 vaka (fark 0,183, daha düşük J) verdi. Yani oran ≈ 1/776 [E, küçük örnek]; karar için ölçüm tam kod sınamasında 200+ kayıtla yinelenmeli. Ölçüt değişmedi.
