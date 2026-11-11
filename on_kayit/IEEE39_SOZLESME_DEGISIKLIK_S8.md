# IEEE39 sözleşmesi değişikliği S8: T16'da başlangıçları kanonik durum uzaklığıyla sınıflama

**Durum:** dondurulmuş, 11 Kasım 2026. Gate (Opus): tur 1 BLOCK (F1–F5), tur 2 BLOCK (N1, N2; yalnız yürütme), ikisi de gate'in verdiği metinle düzeltildi. Kullanıcı kararları [K, 11 Kasım 2026]: önce "(i) S8 değişikliği", sonra §6 için "Hepsi öneriyle uygun". Bu kararla: (1) işaret simetrisi eklendi; (2) çekirdek ve tavanın anlamı değişti; (3a) ham x̂ saklanır, kanonikleştirme M-39 ve graf ön işlemesinde yapılır; (4a) yeni dosya adları `_<v8>` son eklidir; (5) yeniden koşu onayı `_v2` kartlarından sonra ayrıca istenir. Gate'ten geçen taslak `plan_taslak/IEEE39_SOZLESME_DEGISIKLIK_S8_taslak.md`, SHA `11ac95815ac86c41fae4d27f7c16edbcc07e6e91115c6fae97009fac7d00b0bf`. Bu dosya taslaktan yalnız bu durum bloğuyla ve başlıktaki "(taslak)" ibaresinin kaldırılmasıyla ayrılır.
  - Ölçüt/tanım bulguları (kullanıcıya gider): F1 işaret alias'ı, F2 kapsam ve değişenler.
  - Yürütme bulguları: F3 eksik değişiklikler, F4 olasılık ifadesi, F5 §6 çerçevesi.
  - Bu sürüm hepsini işler. F1 ve F2 kullanıcı teyidine sunulur (§6).
- Gate PASS ve §6 teyitlerinden sonra `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md` adıyla dondurulur.
- **Kapsam:**
  - S7'nin (`on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md`, SHA `6ca1bb35…`) §2 madde 2–5'ini değiştirir: sınıflama, çekirdek ölçüt, tavana giren sayım.
  - Madde 7, 8, 8a ve 10'u ve §3'ü tamamlar: rapor alanlarının anlamı, `s8_sha256`.
  - Sözleşme :29'daki kilit eki adlarını sürüm son ekiyle değiştirir.
  - Korunanlar: S7 §2.1 başlangıçları, anahtarlar 406/408, n_starts tanımı, ⌊c_max · n_starts⌋ biçimi, c_max = %1, 1e-4 eşiği, tol_J = 1e-6 · max(1, J_düz), saklanan x̂ (S7 §2.8), bağımsız denetim.
- Hiçbir koşuyu yetkilendirmez.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Sorun [S, E]

S-b39 duman koşusunda (`runs/ieee39_static_b_smoke_1e2ab319`, 10 Kasım, yalnız eğitim) T16 düştü (`core_pass` false). Gate tanısı ve S8 gate'inin yeniden denetimi üç mekanizma buldu.

- **Kritik cep, eşit J'li iki kök.** `b:g5_d3_loadstep3:2:D1` kaydında bara 34 radyaldır (yalnız Line_42 transformatörü). DoS'tan sonra yalnız P34 ve Pf[20-34] kritik kanalları kalmıştır.
  - V34 bu kanallara yalnız I²r kaybıyla bağlıdır. İki gerçek kök ölçümlere tam uyar: (−0,0726; 1,1433) ve (−0,0426; 0,8762).
  - J eşittir (67,32). Kökler yalıtılmıştır: aradaki doğru parçasında J 108,3'e çıkar.
  - Dumanda 7 D1 kaydı böyledir [E].
- **2π alias'ı.** 13 kayıtta saklanan x̂'te bir radyal baranın açısı 2π'nin tam katı kadar kaymıştır (bara 34, 36, 37, 38) [E]. Fazör aynıdır; h farkı mevcut kanallarda ≤ 6e-14'tür.
- **İşaret alias'ı.** `b:g0_d3_n14:3:D1` kaydında saklanan x̂ V28 = −1,071, θ28 = 3,133 verir; gerçek değer (1,071; −0,004)'tür. Fazör aynıdır, V28 kanalı yoktur, h ve J değişmez. Bozulmuş başlangıçlar (1,071; −0,009)'a iner. Mod 2π sarma bu durumu ayıramaz (d = π) [E].
- **Kod hatası yok.** Kayıt §6.5'e göre gözlemlenebilirdir. Audit sonucu bağımsız olarak aynı üretti.
- **Sınama kapsamı.** Bu 21 kaydın yalnız biri (`b:g5_d3_loadstep3:2:D1`) 200'lük T16 seçimine girmişti.

## 2. Yeni sınıflama (S7 §2 madde 2–5'in yerine) [Ö; dondurulunca K]

1. **Kanonik durum farkı.** x_s ve x̂ önce kanonik biçime getirilir:
   - (a) V_ref < 0 ise bütün fazörler −1 ile çarpılır: V_ref → −V_ref ve ref dışı her θ_k → θ_k + π.
   - (b) Ref dışı her k için V_k < 0 ise (V_k, θ_k) → (−V_k, θ_k + π).

   Ardından:
   - |Δθ|_s = |Δθ − 2π · round(Δθ / 2π)|;
   - gerilimler doğrudan karşılaştırılır;
   - d = max(|Δθ|_s, |ΔV|).

   Gerekçe: V_k e^{jθ_k} aynı fazördür. V_k kanalı yoksa h ve J değişmez. Referans açısı sıfıra sabittir (`gen_core39.py:91`).
2. **Aynı çözüm.** d < 1e-4 **ve** |J_sars − J_düz| ≤ tol_J ise başlangıç saklanan x̂'i yeniden üretmiştir. d < 1e-4 ama |ΔJ| > tol_J ise J işaretine göre `alt_low` ya da `alt_high` sayılır.
3. **Alternatif çözüm.** Aynı çözüm olmayan her yakınsamış başlangıç alternatiftir:
   - `alt_low`: J_sars < J_düz − tol_J;
   - `alt_high`: J_sars > J_düz + tol_J;
   - `alt_equal`: aradaki durum.
4. **Alias sayımı.** Ham farkı 1e-4'ü aşan ama kanonik farkı aşmayan aynı-çözüm başlangıçları ayrıca sayılır:
   - `wrap_only`: yalnız 2π;
   - `sign_only`: V işareti (θ'daki eşlik eden π ile; 2π ile birlikte olabilir). Saf π kayması hiçbir zaman aynı çözüm değildir; hem işaret hem 2π kayması olan başlangıç `sign_only` sayılır.

   İkisi de aynı çözümdür.
5. **Çekirdek ölçüt (aşama düzeyinde).** En az bir başlangıç aynı çözümdür.
6. **Tavan.** alt_low + alt_high + alt_equal ≤ ⌊c_max · n_starts⌋.
7. **Geçme.** T16 geçer ⇔ çekirdek ∧ tavan. Aksi hâlde `success = false` olur ve karar kullanıcıya gider.
8. **Rapor alanları** (rapor düzeyinde; kayıt şeması değişmez).
   - Yeni alanlar:
     - `alt_low`, `alt_high`, `alt_equal`;
     - `wrap_only`, `sign_only`;
     - `n_same_solution`, `max_diff_same_solution` (kanonik d), `max_rel_dJ_same_solution`;
     - `alt_records`: kayıt kimliği ve etiket.
   - Her `alt_equal` başlangıcı için `j_barrier` = max over t ∈ {0; 0,1; …; 1} of J((1−t)·kan(x̂) + t·kan(x_s)), Δθ sarılmış. Yalnız rapordur; denetimde karşılaştırma toleransı 1e-8'dir.
   - S7 alanlarının S8'deki anlamı:
     - `max_diff` → kanonik d;
     - `n_same_basin` → `n_same_solution`;
     - `max_diff_same_basin` → `max_diff_same_solution`;
     - `max_rel_dJ_same_basin` → aynı-çözüm başlangıçları üzerinden hesaplanır;
     - `multimin_low` / `multimin_high` → `alt_low` / `alt_high`;
     - `multimin_rate` → (bütün alt) / n_starts;
     - `multimin_records` → `alt_records` kimlikleri.
9. **Bağımsız denetim.** `audit_static39` aynı sınıflamayı yeniden hesaplar. Farklı bir sonuç denetimi düşürür.

**Gerekçe (yapısal).** T16 kestirimin yeniden üretilebilirliğini ölçer. "Aynı çözüm" fiziksel durum (fazör) uzayında tanımlanır, amaç fonksiyonunun değerinde tanımlanmaz. Kritik kanallara birebir uyan çoklu kökler J'yi değiştirmez; fazör gösteriminin 2π ve işaret simetrileri de aynı durumu verir.

## 3. Saklanan x̂ ve kanonikleştirme [§6'da kullanıcı teyidi]

- Saklanan x̂ değişmez (S7 §2.8). Kayıt ve dışa aktarım aynen kalır.
- Kanonikleştirme (2π ve işaret) M-39 ve graf eki ön işlemesine bırakılır.
- Veri kartına şu not yazılır: "x̂ kanonik saklanmaz: ≈ %0,07 kayıtta radyal bara açısı 2π katı kaymış; dumanda 1/19.532 kayıtta V < 0 ve θ π kaymış [E]; modelleme ve graf eki öncesi §2 madde 1'deki kanonik biçime getirilmelidir."
- Ayrıca: radyal baralarda V yerel olarak zayıf tanımlıdır (dumanda sd 0,45 pu'ya kadar) [E]. `observable = 1` yerel bir ölçüttür (§6.5).

## 4. Kod, sürüm, onay ekleri ve kilitler

**Değişmeyen dosyalar:** `gen_core39.py`, `static_core39.py`, `combined_report39.py` (SHA'sı B2 ana kilidinde ve CT_CROSS'ta) ve ACCEPT_SETS metni (dört dosyada AST ile aynı olduğu sınanıyor).

**`static39.py`:**
- `t16_decide`/`t16_run` S8'e uyarlanır.
- Manifeste `s8_sha` eklenir.
- `verify_annex` `s8_sha256`'yı ister.
- Varsayılan onay eki ve kilit eki adları sürüm son eklidir:
  - `on_kayit/IEEE39_STATIK_KOSU_ONAYI_{a,b}_<v8>.json`;
  - `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_<v8>.json`;
  - `…_ek_Sb39_<v8>.json`.

**`audit_static39.py`:** `t16_recompute` S8'e uyarlanır. Erişim günlüğü gerek listesine S8 eklenir.

**`write_lock39.py`:** `S8_SHA` ve `ANNEX_FIELDS` güncellenir; sürüm son ekli adlar kullanılır.

**`verify_locks39.py`:**
- Geçerli sürümü stdlib ile hesaplar (`write_lock39.Ctx.version` gibi).
- `--require sa|sb` yalnız sürüm son ekli ekle karşılanır.
- Eski son eksiz `_ek_Sa39.json` "geçersiz kılınmış kanıt" olarak SHA ile denetlenmeye devam eder; `--require`'ı karşılamaz.
- S8 FROZEN listesine eklenir.

**`code_test_static39.py`:**
- Sentetik vakalar: eşit-J alternatif (tavan içinde ve aşan); `wrap_only`; `sign_only`; kanonik eşit ama |ΔJ| > tol_J; Δθ = ±π; alt_low ve alt_high; hiç aynı çözüm yok.
- S7'de "`same_basin_diff_over_1e-4_fails`" adlı vaka S8'de anlam değiştirir; yeniden yazılır.
- Adlandırma ve S8 SHA'sı sınamaları güncellenir: S_LOCK_CONSUMERS, S_SA_PATH, S_WRITE_LOCK, S_FAILCLOSED.
- Eğitim duman kayıtlarından gerçek veri regresyonu (yalnız eğitim): `b:g5_d3_loadstep3:2:D1` (`alt_equal` × 2; kaynak `runs/ieee39_static_b_smoke_1e2ab319/records_g5.npz`), `b:g0_d3_n14:3:D1` (`sign_only`; `records_g0.npz`) ve bir 2π kaydı (`wrap_only`; ilgili grup dosyası). Kaynak dosyaların SHA'ları kod sınaması raporuna yazılır.

Ardından kod gate'i ve C2'nin yeniden koşusu gelir.

**Yeni sürüm8 ve yeniden koşular.**
- S-a39 duman ve üretim yeniden koşulur. Yeni onay eki a için yeni bir §4.1 "evet" ve onay tarihi gerekir (Sa39 kartı P8).
- Yeni Sa39 kilit eki yazılır.
- Ardından S-b39 duman, yeni onay eki b ve B4 gelir.
- Gate'te S-a39 kayıtları eski koşuyla (`runs/ieee39_static_a_1e2ab319`) dizi düzeyinde bit bit karşılaştırılır: yalnız test dışı grup dosyaları ve `features_primary`'nin test dışı satırları. Test grubu dosyalarında yalnız kayıt sayısı ve `record_id` listesi denetlenir; değer okunmaz. Fark çıkarsa gate'e raporlanır.

**Geçersiz kılınan ama kanıt olarak kalan dosyalar** (AGENTS kural 2; değiştirilmez, DURUM'a kaydedilir):
- `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json` (`626fb6f1…`);
- `on_kayit/IEEE39_STATIK_KOSU_ONAYI_a.json` (`cd5e6479…`);
- eski S-a39 ve S-b39 duman/üretim klasörleri.

**B2 ana kilidi** yeniden yazılmaz; `static39`'u bağlamaz. Kilitteki `writer_sha256` (`e9a0435a…`) yeni yazıcıyla uyuşmayacaktır, bu yüzden `write_lock39 main --dry` kilidi yeniden üretemez. Bu durum DURUM'a not edilir.

**Kartlar ve plan.**
- Sa39 ve Sb39 kartları `_v2` adıyla yeniden gate'ten geçip dondurulur: yeni sürüm8, S8, yeni adlar.
- Plan v4 §4'e B3/B4 yeniden koşu notu eklenir (v5, gate).
- Graf eki planı (`GRAF_VERI_EKI_PLANI.md`) x̂ kanonikleştirme notunu devralır.

**Maliyet [Ö].** TDS yok. Hesap süresi ≈ 2 sa (C2 12 dk; S-a duman 4 dk ve üretim 20 dk; S-b duman 67 dk). Gate'lerle birlikte ≈ 1 gün.

## 5. Kanıt sınırı ve şeffaflık

- **Eşikler değişmez. Değişenler şunlar:**
  - (a) "Aynı çözüm" kanonik durum uzaklığıyla tanımlanır.
  - (b) S7 çekirdeğinin "aynı havzadaki her başlangıç < 1e-4" koşulu kalkar. Eşit J'li ama yeniden üretmeyen başlangıç (aynı havzada sayısal olarak 1e-4'ü aşan durum dâhil) `alt_equal` olarak tavana sayılır.
  - (c) c_max = %1 artık eşit J'li alternatifleri de sınırlar. S7'de bu değer ayrık-J minimumları için ayarlanmıştı.

  (b) ve (c), B4a gate önerisinin parçasıydı. Ölçülen pay: aynı-çözüm d en çok 3,3e-9 (S-a39 üretim) [S] ve 4,3e-9 (S-b39 duman; gate'in scratch yeniden kurulumu `t16_bad.pkl`) [E].
- **Görülmüş sonuçlar.** S8, S-b39 duman sonucu (eğitim) görüldükten sonra yazıldı. S-a39 üretim T16 sonucu da görülmüştü: S7 altında 400/400, en büyük fark 3,3e-9. S8 altında sonuç aynıdır: 400 aynı çözüm, alt = 0. S-b39 üretim verisi yoktur.
- **Kural yolları.** Sözleşme :225 C3 kural değişikliği yoludur; :258 §6.5 DoS gözlemlenemezlik durdurma eşiği yoludur. Duman ikisini de tetiklemedi: C3 %91,8, D1 %4,8, D2 %4,0. T16 başarısızlıkları Sb39 kartı :135 ve plan :59-61'e göre sınıflanır. S7 ve S8 bu yolların dışındaki ayrı sözleşme değişiklikleridir.
- **Olasılık [E, scipy].**
  - Yalnız cep mekanizmasıyla tavan aşımı için en az 3 cep kaydı gerekir; olasılık ≈ 6e-5 (p = 7/19.532).
  - S7'nin ayrık-J oranıyla (1/776) birlikte, cep kaydı başına 2 başlangıç sayıldığında P(aşım) ≈ 2e-3.
  - Oran S7'nin üst sınırında (%0,72) olursa P(aşım) ≈ %19.
- **Sayıların niteliği.** Sayımlar [E]'dir: eğitim dumanından, scratch betiklerle, artefakt SHA'sı olmadan.

## 6. Kullanıcı teyidi gereken noktalar (öneriyle)

1. **F1, işaret simetrisi.** "Aynı çözüm" 2π'ye ek olarak fazör işaret simetrisini de (V, θ) ≡ (−V, θ + π) içersin (§2 madde 1–2, 4). **Öneri: evet.**
2. **F2, çekirdek ve tavanın anlamı.** Aynı havzadaki 1e-4 aşımı artık doğrudan düşürmez, `alt_equal` olarak tavana sayılır. c_max = %1 eşit-J alternatiflerini de sınırlar (§5). **Öneri: evet.**
3. **x̂ ve kanonikleştirme (§3).**
   - (a) Ham x̂ saklanır; kanonikleştirme M-39 ve graf ön işlemesinde yapılır. **Öneri.** S7 §8 ve IEEE14 ile süreklilik sağlar.
   - (b) x̂ yazım anında kanonikleştirilir. Ek hesap gerektirmez, çünkü S-a39 ve S-b39 zaten yeniden koşulacak. Ancak x̂'in anlamını ve S7 §8'i değiştirir; eski S-a39 ile bit karşılaştırması kaybolur. (b) seçilirse Kapsam'daki "saklanan x̂" satırı, §3, "Değişmeyen dosyalar" listesi ve §4'teki karşılaştırma maddesi değişir ve taslak yeniden gate'e gider.
4. **Yeni dosya adı biçimi.** Eski dosyaların kanıt olarak kalması AGENTS kural 2'nin gereğidir; seçim yalnız ad biçimindedir.
   - (a) `_<v8>`. **Öneri.** Araçlar adı sürümden türetebilir.
   - (b) `_v2`.
5. **Yeniden koşu onayı (bilgi; S8 teyidi koşu onayı değildir).** S-a39 duman/üretim ve S-b39 duman/üretim için yeni §4.1 'evet', `_v2` kartları gate'ten geçip dondurulduktan sonra kart §9'daki dört satırlı metne ayrıca istenir; yeni onay ekleri o tarihi taşır. **Öneri:** S8 teyidiyle birlikte istenmez.
