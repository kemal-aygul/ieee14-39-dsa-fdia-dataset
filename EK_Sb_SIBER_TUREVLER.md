# Ek S-b — IEEE14 statik türev adımı, siber kısım (S-b0 tanımları)

**Durum:** Dondurulmuş, 2 Kasım 2026. S0 gate: turu 1 BLOCK, turu 2 BLOCK, turu 3 **PASS**. Dondurulmuş kopya: `on_kayit/EK_Sb_SIBER_TUREVLER.md`. S0 gate'inde Ek S ile birlikte denetlenir. PASS'ten sonra `on_kayit/EK_Sb_SIBER_TUREVLER.md` olarak dondurulur. Bu dondurma, M1-a'nın herhangi bir doğrulama sonucundan önce yapılır (master plan §3 kural 2).

**Bağlı olduğu belgeler:**
- `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` §9, §10, §12, §14. Bu ek v1.3 §9'u somutlaştırır.
- `EK_S_STATIK_TEMIZ.md`: ortak köken, girdi, kilit ve ortam kuralları; burada tekrarlanmaz.
- `MASTER_PLAN_IEEE14.md` §6.1 kararları.
- Gerekçe: `plan_taslak/S_statik_adim.md` §3, §5, §6.3. Çelişkide bu ek geçerlidir.

---

## 1. Kararlar [K, kullanıcı, 2 Kasım]

| # | Karar |
|---|---|
| A8-K1 | C3 kabul kuralları sıkıdır (K1–K6, §3.3); en çok 20 deneme; ölçekleme yapılmaz, ret uygulanır. **Kurallar göreli uygulanır** (§3.3): S0 gate turu 1, mutlak kuralların gürültülü x̂ yüzünden saldırı yokken bile kayıtların 360/360'ını reddettiğini gösterdi; kullanıcı göreli kuralı onayladı (2 Kasım). **Q/P bandına ±3σ_Q pay verilir:** S0 gate turu 2'de paysız bantla C3 kabulü %53 ölçüldü (durdurma eşiğinin dibinde); kullanıcı paylı bandı seçti (2 Kasım) |
| A8-K2 | Telemetri tutarlılığı T1: enjeksiyonu değişen her jeneratör barasında telemetri tutarlı değiştirilir (§4) |
| A8-K3 | Karma barada (2, 3, 6) enjeksiyon değişimi önce üretime yüklenir; üretim sınırı aşılırsa yüke |
| A9-K1 | D1 kayıp oranı p ∈ {0,05; 0,10; 0,20; 0,30}; kayıt başına eşit olasılıkla |
| A9-K2 | D2: 1 ya da 2 RTU kaybı (olasılık 2/3 ve 1/3); RTU'lar tekdüze rastgele |
| A9-K3 | D3: tutarlı C2 (tam erişim) + bağımsız D1 (p = 0,10); saldırılan kanallar kayıptan muaftır |
| S-K2 | 9 türev (§2) |
| A-M1-1 | Sınıflandırıcının hedefi FDIA varlığıdır (`c_A`): D1 ve D2 negatif, D3 pozitif sınıf |

## 2. Türevler ve etiketler

Her temiz kayıt (S-a; 14.400) için aşağıdaki 9 türev denenir: en çok 129.600 kayıt. Sayıdan `feasible = 0` olanlar düşer. Saldırı türevleri yalnız S-a kaydı `se_code = ok` ise x̂ kullanır. C2o x*'tan kurulduğu için her kayıtta denenir.

| Kod | Aile | Erişim | x tabanı | `c_A` | `dos` |
|---|---|---|---|---|---|
| C1 | Sabit ofset: 1–3 kanal, ±10–20σ (`gen_core.attack_offset`; telemetri kanalları da seçilebilir; telemetri kuralı uygulanmaz) | Tam | — | 1 | 0 |
| C2-F | Sinsi FDIA | Tam | x̂ | 1 | 0 |
| C2-R | Sinsi FDIA | 3–4 rastgele RTU (§3.2) | x̂ | 1 | 0 |
| C2-V | Sinsi FDIA | V genlikleri güvenli (§3.2) | x̂ | 1 | 0 |
| C2o | Sinsi FDIA, kâhin üst sınırı | Tam | x* | 1 | 0 |
| C3 | Akla yatkın hedefli sinsi FDIA (§3.3) | Tam | x̂ | 1 | 0 |
| D1 | Rastgele kanal kaybı (§5) | — | — | 0 | 1 |
| D2 | RTU kaybı (§5) | — | — | 0 | 1 |
| D3 | C2-F + D1 (p = 0,10) (§5) | Tam | x̂ | 1 | 1 |

**Temiz tanımı:** temiz = `c_A = 0 ∧ dos = 0`, yani yalnız S-a kayıtları. Bu tanım şu kümelerde kullanılır: DSA eğitimi, M2 A kolu, v1.3 §6.4 B2 geçme sınaması ve tespitin %5 temiz yanlış alarm çalışma noktası.

Sınıflandırıcının hedefi ise `c_A`'dır: D1/D2 kayıtları negatif sınıfta yer alır, ama yanlış alarm eşiğini belirleyen kümeye girmez. DoS altındaki yanlış alarm ayrıca raporlanır.

## 3. FDIA kurgusu

### 3.1 Ortak

- **Saldırı büyüklüğü (hedef ‖a/σ‖, yalnız WLS kanalları üzerinden):**
  - Havuz: G = 1 komşuların ‖(h_true − h_true,ebeveyn)/σ‖ değerleri, yalnız WLS kanalları üzerinden (kayma ve yük basamağı komşuları).
  - Havuz yalnız test dışı bölmelerden kurulur [K, S-K3].
  - Her türev kendi akışından bir değer çeker.
  - Telemetri bileşenleri (§4) büyüklükten sonra eklenir; ayrıca raporlanır.
- **Sinsi saldırı:** Hedef bara kümesi tb (1–3 bara, slack hariç). Saldırı a = h(x₀ + c) − h(x₀); c yalnız izinli durum bileşenlerinde sıfırdan farklıdır.
  - Bara 7 sanal ölçümleri Newton düzeltmesiyle korunur. Düzeltme yalnız izinli durum sütunlarında yapılır.
  - Ölçekleme `gen_core.attack_stealthy` ile aynı algoritmadır.
- **Kod:** `static_core.attack_stealthy_masked(x0, u, target, rng, mask_mode, bus_pool)`. `mask_mode` ∈ {`'full'`, `'angle'`, `'tb'`}:
  - `'full'`: bütün durum bileşenleri;
  - `'angle'`: yalnız açı bileşenleri (C2-V);
  - `'tb'`: fonksiyonun içinde çekilen hedef baraların açı ve gerilim bileşenleri (C2-R).
  - `mask_mode = 'full'` ve tam bara havuzuyla, aynı rng için `gen_core.attack_stealthy` ile bit düzeyinde aynı sonucu vermelidir (S-T8).
  - `gen_core.py` değiştirilmez.
- **Etkisiz ya da bozuk deneme reddi (bütün sinsi aileler: C2-F, C2-R, C2-V, C2o, C3 ve D3'ün saldırısı):** Bir deneme şu durumlardan birinde reddedilir ve yeniden çekilir. Reddedilen deneme 20 deneme sınırına sayılır.
  - **`null_space_trivial`:** Maskeli sanal ölçüm Jacobian'ının (2 satır) rank'ı maske boyutuna eşittir; izinli c yalnız 0'dır. Örnek: C2-R'de tek baralı hedef {4}, {7}, {8} ya da {9}.
  - **`magnitude_out_of_band`:** Son ‖a/σ‖ (WLS kanalları), hedef büyüklüğün [0,9; 1,1] katı dışındadır.
  - **`zi_leak`:** Sanal kanal sızıntısı max|a_ZI|/σ_ZI (sıfırlamadan önce) 1e-4'ü aşar; bu 1e-8 pu'ya karşılık gelir. Değer her kayıtta `zi_leak` alanına yazılır.
  - Böylece `c_A = 1` olan hiçbir kayıt etkisiz (a ≈ 0) olamaz; T4 bunu sınar.
- **Destek:** supp(a) = {i : a_i ≠ 0}. `mask_true = supp(a)`, telemetri dahil. Sanal kanallarda a = 0 (T4).

### 3.2 Erişim modelleri

**C2-F (tam erişim):**
- Bütün saldırılabilir kanallar erişimdedir; durum maskesi tam.
- tb, slack dışındaki 13 baradan çekilir.

**C2-V (V genlikleri güvenli):**
- Erişim kümesi: V kanalları dışındaki bütün saldırılabilir kanallar.
- Durum maskesi yalnız açı bileşenleridir (c_V = 0). Newton düzeltmesi de yalnız açı sütunlarında yapılır. Böylece V kanallarında a = 0 olur (S-T9).
- tb, slack dışındaki 13 baradan çekilir.

**C2-R (3–4 rastgele RTU):**
0. `mask_mode = 'tb'`.
1. Erişim RTU kümesi R çekilir: |R| ∈ {3, 4} eşit olasılıkla; RTU'lar 14 bara-RTU'dan tekdüze rastgele, `gen_core.RTU` eşlemesiyle.
2. Erişim kümesi A(R): RTU'su R'de olan bütün saldırılabilir kanallar, jeneratör telemetrisi dahil.
3. Aday hedefler: RTU'su R'de olan ve slack olmayan baralar. Aday yoksa `feasible = 0`, `reason = rtu_no_target`.
4. tb aday kümeden çekilir (1 ≤ |tb| ≤ min(3, aday sayısı)). Durum maskesi: tb'nin açı ve gerilim bileşenleri. Newton düzeltmesi yalnız bu sütunlarda yapılır.
5. a kurulur, §4 telemetri kuralı uygulanır. Kabul koşulu: supp(a) ⊆ A(R).
6. Kabul yoksa yeni tb ve yeni yön çekilir; R sabit kalır. En çok 20 deneme. Hiçbiri kabul edilmezse `feasible = 0`, `reason = rtu_infeasible`; deneme sayısı ve ilk ihlal edilen kanal kaydedilir.

**Önceden kayıtlı kural:**
- C2-R'nin kabul oranı (§3.4 tanımı) kod sınamasında ölçülür ve raporlanır.
- Oran ne çıkarsa çıksın kurgu, erişim boyutu ya da deneme sayısı veri görüldükten sonra değiştirilmez. C2-R için durdurma eşiği yoktur.
- "Çoğunlukla uygulanamaz" yalnız betimleyici bir ifadedir; bir eşiğe ya da sonuca bağlı değildir. Gate turu 1'in kaba kestirimi: gerçek C2-R kabulü kayıtların ≈ %3–4'ü.
- Neden: bir baranın durumunu değiştirmek komşu baraların enjeksiyonlarını ve bağlı dal akışlarını da değiştirir. 3–4 RTU'luk bir saldırgan çoğu hedefi tutarlı biçimde gizleyemez. Bu, erişim kısıtının ölçmek istediği etkinin kendisidir.

### 3.3 C3: akla yatkın hedef durum (göreli kurallar)

C3, C2-F gibi kurulur (`mask_mode = 'full'`; §3.1 reddi dahil). Hedef durum x_t = x̂ + c'dir.

**Etkilenen baralar:** Saldırının değiştirdiği baralar.
- **E_inj:** |ΔP_inj,k| > 1e-9 ya da |ΔQ_inj,k| > 1e-9 pu olan baralar.
- **E_V:** |ΔV_k| > 1e-9 pu olan baralar.
- Δ değerleri h(x_t) − h(x̂)'dan alınır.

**Göreli uygulama kuralı:** Her kural yalnız etkilenen baralarda sınanır. İhlal miktarı d(x) **her bara ve her eşitsizlik için ayrı** tanımlıdır: sınırın dışındaki uzaklık; sınır içindeyse 0. Toplama ya da en büyüğünü alma yapılmaz. Kabul koşulu, her (bara, eşitsizlik) için d(x_t) ≤ d(x̂) + 1e-9'dur:
- x̂ kuralı sağlıyorsa x_t de sağlamalıdır.
- x̂ zaten ihlal ediyorsa ihlal büyümemelidir.

Böylece c = 0 her zaman geçer; ret yalnız saldırganın yaptığı değişimden doğar.

| # | Kural (d: ihlal miktarı) | Sınandığı baralar |
|---|---|---|
| K1 | V ∈ [0,94; 1,06] | E_V |
| K2 | Sanal bara 7: \|h_ZI(x_t) − h_ZI(x̂)\| ≤ 1e-8 pu (P ve Q). Mutlak değer değil değişim sınanır; x̂'nin kendi sanal kalıntısının medyanı 3,4e-7 pu'dur | Bara 7 (her zaman) |
| K3 | Saf yük baraları (4, 5, 9, 10, 11, 12, 13, 14): P ≤ 0; \|P\| ≤ 2,0 × 1,2 × 1,05 × P0_k; Q ∈ [q_alt − 0,09; q_üst + 0,09]; q_alt ve q_üst, 0,7 × (Q0_k / P0_k) × P ve 1,3 × (Q0_k / P0_k) × P değerlerinin küçüğü ve büyüğüdür; 0,09 pu = 3σ_Q. Oran bandına ölçüm gürültüsü kadar pay verilir; gerekçe aşağıdaki S0 gate turu 2 ölçümüdür. P0_k = P0[j] ve Q0_k = Q0[j]; j, PQ_BUS[j] = k olan yük sırasıdır (`gen_core`'da P0 ve Q0 yük başına tutulur, bara başına değil). Vakada her yükte Q0 > 0'dır (en küçük 0,016) | E_inj ∩ yük baraları |
| K4 | Yalnız üretim baraları: bara 1 P ∈ [0,5; 1,05] ve \|Q\| ≤ 1 ([Ö]: vakadaki slack qmin −0,5'ten geniş; slack Q ret ölçütü değildir, v1.3 §4); bara 8 P ∈ [0,3; 0,8] ve Q ∈ [−0,06; 0,24] | E_inj ∩ {1, 8} |
| K5 | Karma baralar (2, 3, 6): A8-K3 kuralıyla bir ayrışım bulunmalı. P_gen ∈ [PV_LO, PV_HI] (bara 2, 3: [0,1; 0,8]; bara 6: [0,3; 0,8]); P_yük ∈ [0; 2,0 × 1,2 × 1,05 × P0_k]; Q_gen ∈ [QMIN, QMAX]. Ayrışım §4'teki A8-K3 kuralıyla belirlenir; "en iyi ayrışım" aranmaz. P_gen = z_Pg + ΔP_inj aralıktaysa değişim üretime, değilse yüke yüklenir; P_yük = P_gen − P_inj. Q için aynı kural. d her eşitsizlik (P_gen, P_yük, Q_gen) için ayrıdır | E_inj ∩ {2, 3, 6} |
| K6 | supp(a) ⊆ A (tam erişim) ve telemetri §4'e göre | — |

- **Ret:** Bir kural sağlanmazsa yeni yön ve hedef çekilir; en çok 20 deneme. Hiçbiri geçmezse `feasible = 0`, `reason = c3_infeasible`; ilk ihlal edilen kural ve deneme sayısı kaydedilir.
- Ölçekleme ya da yansıtma yapılmaz. Büyüklük dağılımı olay dağılımıyla örtüşmelidir (R §12).
- **Kâhin alanları:** `c` ve `x_target` saklanır; denetimde kullanılır.
- **Ön doğrulama (S-T2):** Yalnız eğitim gruplarından alınan kayıtlarda c = 0'ın bütün kuralları geçtiği (tanım gereği %100) ve bilinen ihlal örneklerinin reddedildiği sınanır.
- **Ölçülmüş kabul** [S, S0 gate turu 2; yalnız eğitim bölmesindeki 120 pilot kaydı; `gen_core.attack_stealthy`; en çok 20 deneme; kayıt başına]:

| Q/P kuralı | Kayıt başına kabul | Deneme başına kabul |
|---|---|---|
| Paysız oran bandı | 64/120 = 0,53 | 0,042 |
| Yalnız \|P̂\| ≥ 3σ_P olan barada | 75/120 = 0,63 | 0,054 |
| **±3σ_Q paylı bant (seçildi; kullanıcı kararı, 2 Kasım)** | **120/120 = 1,00** | **0,44** |
| Oran kuralı yok | 120/120 = 1,00 | 0,65 |

  Paylı bant hâlâ işliyor: ilk denemelerin 34'ü yalnız bu kuralla reddedildi. %50 durdurma eşiği değişmez. Ölçüm betikleri `exploration/s0_c3_olcum/` klasöründe arşivlidir: `chk7.py`, `chk7b.py`, `chk7c.py` ve gate'in bağımsız yinelemesi `chk7_r3.py` (aynı sonuç). Bunlar keşif ölçümüdür, kanıt değildir; üretim kodu oranı kod sınamasında yeniden ölçer.

  **Küçük yüklerde payın etkisi:** 0,09 pu'luk pay, küçük yüklerde oran bandının kendisinden çok geniştir. Örneğin bara 11'de r0·P ≈ 0,018 pu'dur. Oran kuralı bu yüzden pratikte yalnız büyük yüklerde ya da büyük saldırılarda etkilidir. Raporlar C3'ün "akla yatkınlığını" bu sınırla birlikte vermelidir.

### 3.4 Kabul oranının tanımı

- **Aile kabul oranı:** Bir ailenin denendiği türev kayıtları içinde, en çok 20 denemeden sonra `feasible = 1` olanların payı. Kayıt başınadır.
- **Deneme başına oran:** Ayrıca raporlanır, ama hiçbir kurala bağlı değildir.
- **Durdurma için:** İşlem sırasındaki ilk 500 test dışı türev kaydı kullanılır.

## 4. Telemetri tutarlılığı (T1; C2-F, C2-R, C2-V, C2o, C3, D3'teki C2)

- Kural, saldırıdan sonra \|ΔP_inj,k\| > 1e-9 ya da \|ΔQ_inj,k\| > 1e-9 pu olan **her jeneratör barası k** için uygulanır. ΔP_inj,k ve ΔQ_inj,k, a'nın o baranın P ve Q enjeksiyon kanallarındaki değeridir.
- Hedef kümeye bakılmaz. Slack barasının durumu hiç hedeflenmez, ama bara 2 ya da 5 hedeflenince bara 1 enjeksiyonu değişir; bara 7 hedeflenince bara 8 enjeksiyonu değişir.

| Bara türü | Kural |
|---|---|
| Bara 1 ve 8 (yük yok) | a_Pg,k = ΔP_inj,k; a_Qg,k = ΔQ_inj,k |
| Karma (2, 3, 6) | P_gen,ölç = z_Pg,k (saldırganın gördüğü telemetri). P_gen,ölç + ΔP_inj,k ∈ [PV_LO,k; PV_HI,k] ise a_Pg,k = ΔP_inj,k; aksi hâlde değişim yüke yüklenir ve a_Pg,k = 0. Q için aynı kural [QMIN,k; QMAX,k] ile |

- Telemetri kanalı değişmesi gerekip de erişim kümesinde değilse (C2-R) kayıt kabul edilmez. Bu §3.2'deki supp ⊆ A koşulunun parçasıdır.
- Kayıtta `telemetry_consistent = 1` (meta) yazılır.
- **C1 bu kuralın dışındadır:** C1 kolay ailedir ve tutarsızlık üretmesi beklenir.

## 5. DoS

- **Kayıp kanalları:** Yalnız 90 sensör kanalı düşebilir (80 WLS + 10 telemetri). Bara 7 sanal ölçümleri hiç düşmez.
  - Kayıp kanalda z = NaN ve `mask_avail = 0`; ikisi birbirine denktir (T6).
  - `sigma` değişmez.
- **RTU eşlemesi:** `gen_core.RTU`. V, P ve Q enjeksiyonu kendi barasına; Pf ve Qf gönderen uç barasına; Pg ve Qg jeneratör barasına aittir.

| Aile | Kural | Meta |
|---|---|---|
| D1 | Her sensör kanalı bağımsız olarak p olasılıkla düşer. p ∈ {0,05; 0,10; 0,20; 0,30}, kayıt başına eşit olasılıkla. Hiç kanal düşmezse yeniden çekilir | `dos_rate` |
| D2 | k ∈ {1, 2} (olasılık 2/3 ve 1/3) RTU, 14 bara-RTU'dan tekdüze ve tekrarsız; o RTU'ların bütün sensör kanalları düşer | `rtu_lost` |
| D3 | Yeni bir C2-F saldırısı, kendi alt anahtarıyla (31, 7, …) çekilir (§3, telemetri §4) + D1 p = 0,10. supp(a) kanalları kayıptan muaftır. "En az 1 kanal kaybı" kuralı burada da geçerlidir (muaf olmayan kanallar arasında) | `dos_rate = 0,10` |

**Gözlemlenebilirlik ve kestirim:**
1. Mevcut WLS kanallarıyla (sanal dahil) düz başlangıçta H kurulur.
2. Ağırlıklı H'nin tekil değerlerinden s_min / s_max > 1e-8 ise `observable = 1`.
3. `dof` = m_avail − 27.
4. `observable = 1` ve `dof` ≥ 1 ise `static_core.wls_masked(z, u, mask, x0=None)` çalışır (`x0`, T16 bozulmuş başlangıçları için). Aksi hâlde `se_code = 'unobservable'`, x̂, r, r_N ve J NaN olur, `stealth_pass` tanımsız kalır. Kayıt tutulur ama sonraki modüllere geçmez.

**Artıklar ve sınama:**
- r ve r_N kayıp kanalda NaN olur. Ω_ii ≤ 1e-10 olan kanallarda r_N = 0 yazılır; bu kanalların sayısı, 2 sanal kanal hariç, `n_critical` olarak kaydedilir.
- J yalnız mevcut kanallardan hesaplanır.
- χ² kritik değeri kayda göre `chi2.ppf(0.99, dof)`.
- `stealth_pass` = J < kritik değer ∧ max\|r_N\| < 3 (pilot tanımıyla aynı; `dof`'a uyarlanmış).

## 6. Tohumlar

Ana tohum 20261031 (v1.3 §13.1 kuralı). Her ailenin kendi alt anahtarı vardır; böylece bir ailenin tanımı değişirse diğerlerinin çekilişleri kaymaz.

- **FDIA:** `(31, f, gid, dispatch_id, pidx, noise_id)`, f: C1 = 1, C2-F = 2, C2-R = 3, C2-V = 4, C2o = 5, C3 = 6. Hedef, yön, büyüklük ve RTU kümesi çekilişleri bu akıştan yapılır.
- **DoS:** `(32, f, gid, dispatch_id, pidx, noise_id)`, f: D1 = 1, D2 = 2, D3'ün kayıp kısmı = 3. D3'ün saldırı kısmı C2-F akışını değil, kendi alt anahtarını kullanır: `(31, 7, …)`.
- **Koşu düzeyi:** 308 (S-b T16 alt kümesi; Ek S'deki 306'dan ayrı). 307 ayrılmıştır ve kullanılmaz.
- **Çakışma yok:** dinamik adımın anahtarları (1, …), 5, 6, 8, 9 ve 105, 106, 108, 109; pilotun 2, 7, (3, sid), (4, sid); bölmenin (0,); Ek S'nin (30, …).

## 7. Şema 1.3.0 (Ek S E5)

- İzin listesi değişmez (12 alan).
- **Yasak listeye eklenenler:**
  - meta: `dos`, `dos_family`, `dos_rate`, `rtu_lost`, `telemetry_consistent`, `observable`, `dof`, `n_critical`, `attack_id`, `access_rtus`, `c3_reason`, `feasible_reason`, `lock_sha`, `points_sha`, `sigma_source`;
  - meta (gate turu 1 notu): `seed_key`, `reason`, `zi_leak`, `n_tries`, `first_violation`, `target_buses`, `changed_buses`, `target_magnitude`, `parent_record_id`, `gen_core_sha`. `changed_buses`, durumu gerçekten değişen baralardır (örneğin C2-R'de {8, 11} hedefinde yalnız 11 değişebilir);
  - kâhin: `c`, `x_target`.
- **Tamlık kuralı (T7'ye eklenir):** Kayıt dosyalarında saklanan ve izin listesinde olmayan her alan yasak listede olmalıdır. Listede olmayan bir alan bulunursa T7 kalır. M1 taslağındaki yasak ad sayısı buna göre güncellenir.
- `channel_meta` içeriği genişler (tür, bara/RTU, `virtual`, `attackable`); adı değişmez.
- T7 negatif sınamaları yeni şemayla yinelenir.

## 8. S-b koşu kartı

| Alan | Değer |
|---|---|
| Ön koşul | Bu ek ve Ek S gate PASS; S-a gate PASS ve kilit eki Sa; kod sınamasının S-b kısmı geçti; kullanıcı koşu onayı |
| Girdi | S-a klasörü (SHA'lar kilit eki Sa'dan; sürücü yeniden hesaplar) ve kilitli `points.json` ×2 |
| Çıktı kökü | `runs/static_b_<sürüm8>/`; S-a çıktısını yalnız okur |
| Kayıt | En çok 129.600 türev; grup başına parça dosyası; `attack_log.jsonl` (bütün denemeler, `feasible = 0` nedenleri) |
| Ortam ve bütçe | Ek S §4.5 ile aynı. Tek süreç. Duvar saati ≤ 8 saat; kestirim 1–2 saat [Ö]. TDS 0. M1-a bu sırada çalışıyorsa o da tek süreçle çalışır |
| Durdurma | Hepsi yalnız test dışı kayıtlardan: C3 aile kabul oranı (§3.4) < %50 (test dışı ilk 500 türev kaydı); gözlemlenemez oran D1 p = 0,30'da > %10 ya da D2 k = 2'de > %5; bütçe aşımı. Durursa kullanıcıya gidilir; eşikler sonuca bakılarak değiştirilmez |
| Başarı | T4, T5 (rapor), T6, T7, T8, T13b-b, T16 ve S-T0 geçer; `audit_static.py` PASS |
| Gate | Rapor + audit → gate-reviewer; PASS → kilit eki Sb |

**Kabul testleri:**

| # | Sınama | Ölçüt |
|---|---|---|
| T4 | Bütün türevlerde supp(a) ⊆ A; a[sanal] = 0; T1 telemetri kuralı her sinsi kayıtta yeniden hesaplanıp doğrulanır; `c_A = 1` olan her sinsi kayıtta ‖a/σ‖ hedefin [0,9; 1,1] katı içinde ve `zi_leak` ≤ 1e-4 | Hiç ihlal yok |
| T5 | `stealth_pass` oranı aile × erişim × DoS; `feasible = 0` nedenleri; C2-R ve C3 kabul oranları | Rapor (test dışı) |
| T6 | NaN ⇔ `mask_avail = 0`; gözlemlenemeyen kayıtta kestirim yok; sanal kanallar hiç NaN değil | Hiç ihlal yok |
| T7 | Şema 1.3.0 pozitif ve 2 negatif sınama; tamlık kuralı (§7); v1.3 §12 içerik sınaması NaN'a duyarlı biçimde: mevcut kanallarda z = z_clean + a, `x_hat` ≠ `x_true`. `gen_core.content_check` NaN'da `np.array_equal` kullandığı için `static_core` içinde NaN'a duyarlı karşılığı yazılır | Geçer |
| T8 | Her türevin `group_id` ve `split` değeri ebeveyn temiz kaydınınkiyle aynı | Geçer |
| T13b-b | Ek S §6.3'teki 10 çapanın bütün türevleri ayrı süreçte | Bit düzeyinde aynı |
| T16 | Saldırılı ve DoS kayıtlarından test dışı 200'lük alt küme, 2 bozulmuş başlangıç (anahtar 308) | Yakınsayanlarda en büyük fark < 1e-4 |

**Kod sınamasının S-b kısmı:**

| # | Sınama |
|---|---|
| S-T2 | C3 birim sınamaları (göreli kural): c = 0 her kuralı geçer; kuralı sağlayan bir x̂'den başlayıp bara 1 P'sini 1,05'in üstüne iten saldırı reddedilir; bir yük barasını üretime çeviren (P > 0) saldırı reddedilir; x̂ zaten ihlal ederken ihlali büyütmeyen saldırı kabul edilir; Q/P bandı ±0,09 paylı uygulanır |
| S-T3 | Bara 2 ya da 5 hedefli C2'de a_Pg1 = ΔP_1 ve a_Qg1 = ΔQ_1 (1e-9 içinde); bara 7 hedefinde bara 8 aynı kuralla; enjeksiyonu değişmeyen jeneratör barasında a = 0; C2-R'de erişimde olmayan telemetri gerekiyorsa ret |
| S-T4 | D2'de kayıp RTU'nun bütün sensör kanalları NaN, sanal kanallar değil |
| S-T5 | Gözlemlenebilirlik: tek RTU kaybı 14/14 gözlemlenebilir; gözlemlenemez bir RTU üçlüsü `unobservable`. Üçlü, kodun kendi rank işleviyle değil bağımsız bir yöntemle bulunur (`numpy.linalg.matrix_rank`, ağırlıksız H) ve sınamaya sabit olarak yazılır |
| S-T8 | `attack_stealthy_masked` tam maske ve tam havuzla `gen_core.attack_stealthy` ile bit düzeyinde aynı |
| S-T9 | C2-V'de V kanallarında a = 0 ve sanal kanallarda a = 0 |
| S-T10 | C2-R'de supp(a) ⊆ A(R); kabul oranı (§3.4) eğitim gruplarından 200 kayıtta ölçülür ve raporlanır |
| S-T12 | C2-R'de tek baralı hedef {8} (ve {4}, {7}, {9}) `null_space_trivial` ile reddedilir; hiçbir `c_A = 1` kaydı etkisiz değildir |
| S-T13 | Büyüklük bandı ve `zi_leak` reddi: bant dışına zorlanan bir deneme reddedilir |

**Rapor (test hariç):**
- aile ve erişim modeline göre kayıt sayıları;
- `feasible = 0` nedenleri;
- `stealth_pass` oranları;
- ‖a/σ‖ ile olay ‖Δh/σ‖ dağılımlarının karşılaştırması;
- G1 kanal kümesine dokunan saldırıların payı (v1.3 §6.4 kural 2);
- D1/D2/D3 gözlemlenemez oranı, `dof` ve `n_critical` dağılımları;
- C2-R ve C3 kabul oranları.

**Bağımsız denetim (`audit_static.py`, S-b kısmı; `generator`'ı içe aktarmaz).** Kayıt dosyalarından ve `points.json`'dan şunları yeniden hesaplar:
- mevcut kanallarda z − z_clean − a = 0 (NaN'a duyarlı);
- `mask_avail` ⇔ NaN; sanal kanallar hiç NaN değil;
- J, mevcut WLS kanallarından;
- supp(a) ⊆ A, a[sanal] = 0;
- T1 telemetri kuralı, ölçülmüş z_Pg ile;
- C3'te göreli K1–K5, kayıtlı `c`'den;
- D2'de kayıp RTU'nun tamlığı;
- ‖a/σ‖'nın hedefe göre bandı ve `zi_leak`;
- `feasible = 0` neden sayımları;
- T13b ham dosyası (`t13b_repro.jsonl`, v1.3 §12 B4 biçiminde).

Çıktısı `audit.json`; gate bunu sürücünün raporuyla karşılaştırır.

**Kilit eki** `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json`: Ek S §7'deki alanlar, üst dosya olarak kilit eki Sa, bu ekin SHA'sı ve A8/A9 kararları.

## 9. Bu ekte bilinçli olarak yapılmayanlar

- **D3'ün koordineli sürümü** (saldırganın açığa çıkaran kanalları bilerek düşürmesi): Üretilmez; ayrı ön kayıt gerekir.
- **Telemetri kuralının T0 ve T2 sürümleri:** Üretilmez. T0 (telemetri değişmez) yalnız C1'de dolaylı olarak bulunur.
- **2σ yüksek gürültü stres kümesi (M2-K4):** Bu eke girmez; master plan §6.3.
- **M1-b için not:** D3'te saldırılan kanallar kayıptan muaf olduğu için D3'ün kayıp örüntüsü D1'den farklıdır; yalnız `mask_avail`'e bakan bir kısa yol olabilir. Bu yüzden M1-b'ye "yalnız maske" taban çizgisi eklenmelidir (master plan §6.2).
- **C3'ün kâhin sürümü:** Üretilmez; üst sınırı C2o verir.
