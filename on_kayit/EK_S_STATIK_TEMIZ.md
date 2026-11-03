# Ek S — IEEE14 statik türev adımı, temiz kısım (S-a)

**Durum:** Dondurulmuş, 2 Kasım 2026. S0 gate (Ek S-b ile birlikte): turu 1 BLOCK, turu 2 BLOCK, turu 3 **PASS**. Dondurulmuş kopya: `on_kayit/EK_S_STATIK_TEMIZ.md`.

**Bağlı olduğu belgeler:**
- `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` (SHA `1f5ce8d0…`; dondurulmuş, değiştirilmez). Bu ek v1.3 §13.2 "Statik türev adımı" bölümünü S-a için somutlaştırır. Yalnız §2'de yazılan noktalarda v1.3'ten ayrılır.
- `MASTER_PLAN_IEEE14.md` v0.3: gate turu 2 PASS; kararlar §6.1.
- Gerekçeler ve seçenekler: `plan_taslak/S_statik_adim.md`. Bu ek normatiftir, taslak gerekçedir. Çelişkide bu ek geçerlidir.

**Kanıt etiketleri:** [R] rehber, [K] karar, [S] ölçülmüş, [Ö] bu ekin kuralı.

---

## 1. Kapsam

S-a, kilitli 3.600 noktanın her biri için 4 gürültülü temiz ölçüm örneği ve bunların WLS-SSE çıktılarını üretir: 14.400 temiz kayıt.
- Saldırı ve DoS türevleri **Ek S-b**'nin konusudur.
- TDS kullanılmaz.
- Nokta kümesi, etiketler ve bölme değişmez.

## 2. v1.3'ten ayrılan ve onu tamamlayan noktalar

| # | v1.3 | Bu ek | Dayanak |
|---|---|---|---|
| E1 | §13.2: statik adım tek adımdır; ön koşulu A6, A8, A9 | Statik adım S-a ve S-b olarak bölünür. S-a'nın ön koşulu A6'dır. A8/A9 ve S-b tanımları Ek S-b'de aynı turda dondurulur. | [K, S-K1, 2 Kasım]; R §20, §9, §18 |
| E2 | §13.2 başarı ölçütü: T2–T7, T8, T13b, T16 | S-a: T2, T3, T7, T8, T13b-a, T16, S-T0. S-b: Ek S-b §8 | E1'in sonucu |
| E3 | §12 T3: bütün temiz kayıtlar | T3 yalnız test dışı bölmelerde hesaplanır; test bölmesinde hiç hesaplanmaz | [K, S-K3] |
| E4 | §12 T13b: "aynı 5 çapada" | Her koşunun `t13_repro.jsonl` dosyasındaki T13a çapaları kullanılır (§6.3). Toplam 10 çapa | v1.3 §12'nin uygulanması |
| E5 | §10 şema 1.2.1 | Şema 1.3.0. İzin listesi değişmez; yalnız yasak liste genişler. Yeni dosya `feature_schema_1.3.0.json`; 1.2.1 dosyası korunur (dinamik koşu manifestleri ona işaret eder) | [K, S-K5] |
| E6 | §14 A6 açık | A6 kapandı (§3) | [K, A6-K1…K3] |

## 3. Ölçüm modeli (A6 kararı) [K, 2 Kasım]

| Grup | Kanal | σ (pu, 100 MVA) |
|---|---|---|
| Bara gerilimi | V, 14 | 0,01 |
| Enjeksiyon | P, Q; bara 7 dışındaki 13 bara | 0,02 / 0,03 |
| Dal akışı | Pf, Qf; gönderen uç, 20 dal | 0,02 / 0,03 |
| Sanal ölçüm | Bara 7 P = Q = 0 | 1e-4; z'de tam sıfır yazılır |
| Jeneratör telemetrisi | Pg, Qg; 5 makine (WLS dışında) | 0,02 / 0,03 |

- Bu değerler `gen_core.SIG_OF` ile aynıdır. `gen_core.py` (SHA `2dae1641…`) değiştirilmez.
- R = diag(σ²). R'nin gerçek σ ile eşleştiği varsayılır; uyumsuz R deneyi kapsam dışıdır.
- **Kaynak:** pratik kılavuz düzeyindedir. Bu değerler literatürde verilen yüzde doğrulukların 1 pu'daki karşılığıdır, standarttan türetilmemiştir [Ö].
  - pandapower belgeleri: V için %1, güç için %1–3.
  - PJM 2222 telemetri gereksinimleri (1 Eylül 2026): MW için ±%2.
  - Ölçü trafosu sınıfları: IEC 61869-2 / IEEE C57.13 (ikincil özet).
  - Abur & Expósito (2004) ve IEC 61869-2'nin birincil metinleri görülmedi.
  - Ayrıntı: `plan_taslak/S_statik_adim.md` §2.2.
- **Arşiv:** Kaynak dosyaları `kaynaklar/sigma/` altına arşivlenir (A6-K3). Her indirme ayrıca kullanıcı onayına sunulur. Arşiv S-a koşusunun ön koşulu değildir; S-a raporundan önce tamamlanır.
- **Sanal ölçümler** [R §8.3]:
  - Sensör sayılmaz.
  - Saldırılamaz ve hiçbir DoS türevinde düşmez.
  - r_N'de 0 yazılır (`gen_core.wls`, Ω_ii ≤ 1e-10).
  - Raporlarda gerçek sensör sayısı 90 (80 WLS + 10 telemetri) ayrı verilir.
  - χ² serbestlik derecesi m − n = 82 − 27 = 55'tir; sanal ölçümler dahil.

## 4. Üretim

### 4.1 Girdi

| Dosya | SHA-256 | Not |
|---|---|---|
| `runs/full_v1/points.json` | kilit dosyasındaki değer | Sürücü başta yeniden hesaplar; uyuşmazsa durur |
| `runs/full_v1_ext_1342feda/points.json` | aynı | aynı |
| `on_kayit/analiz_kumesi_kilidi_ieee14.json` | `e9f28266…` | Manifestte |
| Bölme dosyaları | `d7838a87…` (ana), `a3b6fd0d…` (ek) | T8 |

### 4.2 Kayıt üretimi

Her nokta p ve gürültü örneği k ∈ {0, 1, 2, 3} için:
1. `rng = rng_of(30, gid, dispatch_id, pidx, k)`, ana tohum 20261031, `SeedSequence` kuralı v1.3 §13.1 ile aynı.
   - `pidx` = 0 çapa için; komşular için 1 + j (j, `op_id` sonekindeki sıra: drift0 → 1, loadstep1–3 → 2–4, n14 → 5).
   - Kod, `pidx`'in nokta başına tekil olduğunu sınar.
2. z = `gen_core.measure(p, rng)`: 92 kanal, sanal kanallar tam sıfır.
3. SSE = `gen_core.wls(z, u)` (düz başlangıç; maskesiz, çünkü S-a'da bütün kanallar mevcut).
4. **Kayıt alanları:**
   - **Kimlik ve köken:** `record_id`, `op_id`, `group_id`, `split`, `noise_id = k`, `seed_key`.
   - **Sabit alanlar:** `attack_family = 'clean'`, `c_A = 0`, `dos = 0`, `mask_avail` = hep 1.
   - **Ölçüm ve SSE:** `z`, `sigma`, `x_hat`, `r`, `r_N`, `J`, `iters`, `se_code`.
   - **Kâhin alanları:** `z_clean = z`, `h_true`, `x_true`, `a = 0`.
   - Rol tablosu v1.3 §10 ve şema 1.3.0'dadır.
5. `se_code ≠ ok` kayıtlar silinmez; oranları raporlanır ve bu kayıtlar sonraki modüllere geçmez.

### 4.3 Çıktı

- **Kök:** `runs/static_a_<sürüm8>/`. Koşudan önce yok olmalı ya da boş olmalı.
- **Dosyalar:**
  - grup başına `records_g{gid}.npz` ve `records_index.jsonl`;
  - `manifest.json`, `run_log.jsonl`, `report.json`, `audit.json`;
  - `env_pip_freeze.txt`;
  - `features_primary.npz` (şema 1.3.0 ile dışa aktarım).
- **Sürdürme:** Grup bazındadır. Tamamlanmış grup dosyası yeniden yazılmaz. Her kesinti ve sürdürme `run_log.jsonl`'a yazılır.
- **Köken alanları:**
  - `generator_version` = SHA-256(`gen_core.py` + `static_core.py` + `static.py`);
  - `gen_core_sha`, `case_sha`, `seed`, `split_sha` (ana ve ek), `feature_schema_sha` (1.3.0), `lock_sha`, `points_sha` (ana ve ek), `sigma_source`, `q_limit_source`.

### 4.4 Kod

- **Yeni dosyalar:** `generator/static.py` (sürücü), `generator/static_core.py`, `generator/audit_static.py`, `generator/code_test_static.py`.
- `static_core.py` şu işlevleri içerir:
  - `wls_masked(z, u, mask, x0=None)` (S-b'de DoS ve T16 bozulmuş başlangıçları için);
  - kayıt yazımı ve dışa aktarım.
- `gen_core.py` yalnız içe aktarılır; SHA'sı başta denetlenir.

### 4.5 Ortam, donanım, bütçe

- **Ortam:** ANDES 2.0.0, Python 3.12.10, numpy 2.3.5 (`book chapter/.venv-andes`). `pip freeze` manifestte.
- **Tek süreç** [K, S-K4].
  - Her Python süreci ≈ 3 GB commit ayırıyor [S, 2 Kasım 01:07 olayı].
  - Başka bir koşu sürerken çok süreçli iş başlatılmaz.
- **Bütçe:** duvar saati ≤ 1 saat; aşılırsa durur ve raporlanır. Kestirim ≈ 5 dk [Ö; keşif ölçümü, WLS ≈ 15 ms].
- **TDS:** 0.

### 4.6 Durdurma koşulları

Durdurma istatistikleri yalnız test dışı kayıtlardan hesaplanır.

- Test dışı ilk 2.000 kayıtta yakınsamama oranı > %0,5 ise → durur.
- T2 test dışı ilk 50 noktada başarısız olursa → durur.
- Bütçe aşılırsa → durur.

Her durdurma raporlanır; eşikler sonuçlara bakılarak değiştirilmez.

**T3 kalırsa** (önceden kayıtlı): S-a başarısız sayılır ve kullanıcıya gidilir. σ ya da WLS ağırlıkları yeni bir ek ve gate olmadan değiştirilmez. Not: yaklaşık 12 bin kayıtla KS testi, ortalama J'de yaklaşık 0,4'lük bir kaymayı yakalayabilecek kadar duyarlıdır.

## 5. Kabul testleri

| # | Sınama | Ölçüt |
|---|---|---|
| T2 | Gürültüsüz `h_true` ile düz başlangıçlı WLS, x*'ı bulur. Bütün 3.600 noktada; etiket içermeyen sayısal sınama. Test bölmesi için yalnız geçti/kaldı ve sayılar yazılır | max\|x̂ − x*\| < 1e-6 |
| T3 | Temiz J ile χ²(55) uyumu, KS testi. Yalnız test dışı bölmelerde, `se_code = ok` kayıtlarla | p > 0,01; test bölmesinde hesaplanmaz |
| T7 | Dışa aktarılan sütunlar şema 1.3.0 izin listesiyle birebir aynı. İki negatif sınama: girdiye `alpha` eklenmiş kopya ve izin listesine yasak bir ad eklenmiş kopya | Pozitif geçer, negatifler kalır |
| T8 | Hiçbir `group_id` birden fazla bölmede yok. Bölme `points.json`'dan devralınır ve iki bölme dosyasıyla birebir aynıdır | Geçer |
| T13b-a | §6.3'teki 10 çapanın bütün temiz kayıtları ayrı bir süreçte yeniden üretilir | Bit düzeyinde aynı |
| T16 | Test dışı 200 kayıtta 2 bozulmuş başlangıç (V ~ U[0,95; 1,05], θ ~ U[−0,1; 0,1] rad; koşu düzeyi anahtar 306) | Yakınsayanlarda en büyük fark < 1e-4 |
| S-T0 | `wls_masked` tam maskede `gen_core.wls` ile aynı (kod sınamasında, 50 kayıt) | Bit düzeyinde aynı |

`report.json` başarısı = bütün sınamalar geçti ∧ durdurma yok.

## 6. Kod sınaması, bağımsız denetim, T13b çapaları

### 6.1 Kod sınaması (`code_test_static.py`; TDS yok; S-a'dan önce)

| # | Sınama |
|---|---|
| S-T0 | §5'teki gibi |
| S-T1 | v1.2 kod sınamasının statik kısmı yeni sürücüyle yinelenir. T7 sütunları `runs/codetest_v12/features_codetest.npz` ile aynı olmalı (şema 1.2.1 ile; 1.3.0'da izin listesi değişmediği için sütunlar aynı kalır) |
| S-T6 | `dof`'a bağlı χ² kritik değeri tam kümede `gen_core.J_CRIT` ile aynı |
| S-T7 | Tohum yeniden üretimi: 2 çapa, iki ayrı süreçte aynı kayıtlar |
| S-T11 | `pidx` tekilliği ve `op_id` sonek eşlemesi, 3.600 noktada |

Kod sınaması yalnız eğitim gruplarından seçilen noktalarla yapılır; çıktı `runs/static_codetest_<sürüm8>/`.

### 6.2 Bağımsız denetim (`audit_static.py`; `generator`'ı içe aktarmaz)

Kayıt dosyalarından ve `points.json`'dan şunları yeniden hesaplar:
- z − h_true'nun σ ile tutarlılığı (bölme ayrımsız yalnız biçim denetimi; istatistik test dışı);
- sanal kanallarda z = 0;
- J = Σ (r/σ)², WLS kanalları;
- T3 (test dışı);
- T8;
- kayıt sayıları (nokta × 4);
- `se_code` sayımları.

Çıktısı `audit.json`; gate bunu sürücünün raporuyla karşılaştırır.

### 6.3 T13b çapaları (T13a ile aynı; yeni çekiliş yok)

- **Ana koşu:** g6_d1, g14_d3, g42_d0, g39_d2, g51_d2.
- **Ek koşu:** g108_d2, g107_d0, g76_d4, g86_d0, g106_d3.

Kaynak: `runs/full_v1/t13_repro.jsonl` ve `runs/full_v1_ext_1342feda/t13_repro.jsonl`.

## 7. Test bölmesi ve kilit

- `report.json`'daki bütün özet istatistikler `split != 'test'` süzgeciyle hesaplanır. Test bölmesi için yalnız kayıt sayıları yazılır. Etiket içermeyen geçti/kaldı sınamaları (T2, T6, T13b, biçim denetimleri) bütün bölmelerde koşar; test bölmesi için yalnız geçti/kaldı ve sayılar raporlanır.
- Test kayıtları üretilir ve dışa aktarılır, ama M2-c'deki ön kayıtlı açılışa kadar hiçbir istatistikte kullanılmaz.
- **Kilit eki** `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json`, gate PASS'ten sonra yazılır. İçeriği:
  - `parent_lock_sha` = `e9f28266…`;
  - ana kilitteki bütün dosyaların yeniden hesaplanmış SHA'ları ve `parent_files_unchanged: true`;
  - S-a klasörünün manifest, rapor, audit ve kayıt dosyalarının SHA'ları;
  - `generator_version`, `feature_schema_sha`;
  - bu ekin SHA'sı ve A6 kararı;
  - `dsa_test_evaluation_before_lock: false`.
- Ana kilit dosyası düzenlenmez.
- **Kilitten sonra hata bulunursa** v1.3 §13.3 (ii)/(vi) mantığı uygulanır:
  - `static*.py`'deki hata düzeltilir ve S-a yeni sürüm klasörüyle yinelenir; eski klasör kanıt olarak kalır.
  - `gen_core.py`'de ya da tanımlardaki hata gate'e gider.
  - S-a değişirse S-b de yinelenir.

## 8. Rapor

Bölme bazında (test hariç):
- yakınsama oranı ve iterasyon dağılımı;
- J ortalaması ve KS p;
- ‖x̂ − x*‖∞ dağılımı;
- P̂_1 − P_1 hata dağılımı (yalnız eğitim bölmesi; v1.3 §6.4 taban çizgisinin hazırlığı);
- sanal ölçüm kalıntısı;
- kayıt sayıları;
- gerçek sensör sayısı (90).

## 9. Sorumlu ve onay

- **Onay:** Kemal Aygül.
- **Yürütme:** Kök ajan. Uygulama OpenCode işçisine verilebilir; kök doğrular.
- **Denetim:** gate-reviewer. Uygulayan, kendi sonucunun tek denetçisi olamaz (ML sözleşmesi madde 7).

Koşu, kod sınaması geçtikten sonra ayrıca kullanıcı onayıyla başlatılır.

## 10. Tamamlanma

S-a tamamlanmış sayılır, eğer:
1. Bu ek donduruldu; σ kaynak arşivi (`kaynaklar/sigma/`, A6-K3) tamamlandı.
2. Kod sınaması geçti.
3. `report.json` `success = true`.
4. `audit.json` PASS.
5. Gate PASS.
6. Kilit eki Sa yazıldı.
7. Hiçbir raporda test istatistiği yok.

Bundan sonra M1-a (temiz DSA) başlayabilir. M1-a'nın başlaması için Ek S-b'nin de dondurulmuş olması gerekir (master plan §3 kural 2).
