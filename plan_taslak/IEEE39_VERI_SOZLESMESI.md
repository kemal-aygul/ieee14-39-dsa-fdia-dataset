# IEEE39 veri üretimi sözleşmesi (IEEE14 kümesinin eşleniği)

**Durum:** v0.6 (dondurulan sürüm), kullanıcı kararları A39-1…A39-4 (§11), 3 Kasım 2026, kök ajan. Gate turu 1: BLOCK (B1–B5, N1–N12); turu 2: BLOCK (B6; N1–N7); turu 3: BLOCK (B7, tek satır; N8); v0.4 hepsini işler; Fable incelemesi (kullanıcı isteği, 3 Kasım): BLOCK (B1 güç, B2 kritik makine eşlemesi; N1–N9) → v0.5; gate turu 5: BLOCK (B8–B10) → v0.6; gate turu 6 PASS (N9, N10 işlendi) (değişiklik izi §14). Bu belge hiçbir benzetimi, kodu ya da koşuyu yetkilendirmez; her koşu ayrıca kullanıcı onayı ister.

**Amaç:** IEEE14 için üretilen ve kilitlenen veri kümesinin (dinamik adım + S-a + S-b) IEEE39'daki karşılığını aynı yöntemle, aynı kanıt ve kapı kurallarıyla üretmek. Küme kilitlendikten sonra IEEE39 için DSA ve saldırı tespiti aşamalarına (M1/M2 eşleniği) geçilir; o aşamalar ayrı bir sözleşmeyle tanımlanır (§12).

**Kanıt etiketleri:** [R] rehber, [K] var olan karar, [Ö] bu sözleşmenin önerisi, [S] ölçülmüş sonuç (dosya yolu), [E] keşif ölçümü (kanıt değil), [A] kullanıcı kararı gerekir.

**Yetki sırası (çelişkide yukarıdaki geçerli):**
1. Açık kullanıcı kararları ([K]).
2. `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` (SHA `1f5ce8d0…`): sistemden bağımsız kurallar.
3. `VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` (SHA `3de0e469…`; gate turu 3 PASS, 1 Kasım; §13 PASS'ten sonra eklendi): IEEE39 dinamik adım tanımları. Bu sözleşme onu dondurur ve tamamlar; **yalnız §2.1'deki sapma tablosunun maddelerinde** (kullanıcı kararıyla) v0.2'ye üstündür.
4. `on_kayit/EK_S_STATIK_TEMIZ.md` (`567d7546…`) ve `on_kayit/EK_Sb_SIBER_TUREVLER.md` (`cec5d55b…`): statik adımın IEEE14 kuralları; IEEE39'a §5–§7'deki uyarlamalarla taşınır.
5. Bu sözleşme.

**Değişmezler:** IEEE14 dosyaları (kod, kilitler, ekler, koşular) değiştirilmez. `gen_core.py` (`2dae1641…`) değiştirilmez. İki küme ayrıdır, birleştirilmez (v0.2 §12–§13).

---

## 1. Hedef çıktı

| Katman | IEEE14 (kilitli) | IEEE39 hedefi | Kaynak tanım |
|---|---|---|---|
| Dinamik | 120 grup, 600 çapa, 3.600 nokta (G = 1: 3.000) | **60 grup**, 300 çapa, ≈ 1.800 nokta (G = 1: ≈ 1.500; G = 0: ≈ 300) | v0.2 §3–§5; B-K2 [K] |
| Etiket | κ1, y* (θ = 250 / 200 ms) | 4 κ, κ başına y*__κ (ikincil) + **birincil y*_prim** (S* çifti üzerinde birleşik) | v0.2 §5 [K "C"] |
| S-a | 14.400 kayıt (× 4 gürültü) | ≈ 7.200 kayıt | §5 |
| S-b | 129.600 kayıt (× 9 türev) | ≈ 64.800 kayıt | §6 |
| Bölme | 72 / 18 / 12 / 18 grup | **36 / 9 / 6 / 9** (bant başına 12 / 3 / 2 / 3) | `on_kayit/split_assignment_ieee39.json` (`6c414cea…`, 2 Kasım, ön kayıtlı) |
| Kilitler | ana + Sa + Sb | `analiz_kumesi_kilidi_ieee39.json` + `_ek_Sa39` + `_ek_Sb39` | §8 |

Sayılar IEEE14'ün yarısıdır (B-K2, 60 grup). Genişletme yalnız pilottan önce kendi ön kaydıyla yapılabilir (B-K2); karar A39-6 (§11) D2'den önce verilir.

### 1.1 İstatistiksel güç (ön kayıtlı; Fable incelemesi B1)

IEEE14'te 60 → 120 grup genişletmesinin ön kayıtlı gerekçesi bu güç sorunuydu (v1.3 §13.3: 9 test grubuyla yanlış güvenli oranında ±5,5 puan binom, kümelenme öncesi). IEEE39'da 60 grupla aynı durum geçerlidir:
- **Varsayımlar** [E, kaba]: test 9 grup ≈ 225 G = 1 nokta (≈ 900 kayıt; 4 gürültü kopyası bağımsız değildir); birincil S* azınlığı ≈ %40–50 (fizibilite %47,5); grup içi korelasyon 0,1–0,3 → tasarım etkisi (DEFF) ≈ 3–8.
- **Hesap:** öğrenilmiş DSA ile bileşik taban çizgisinin eşli ΔBA'sı için SE ≈ 0,04–0,06; iki yanlı α = 0,05 ve %80 güçle en küçük saptanabilir fark MDE ≈ (1,96 + 0,84) × SE ≈ **0,11–0,17 BA**. 120 grupla SE ≈ 1/√2 oranında küçülür: MDE ≈ **0,08–0,12**; bu da ≈ 0,10'luk paya yakındır, yani genişletme kararı garanti etmez, yalnız şansı artırır.
- **Bağlam:** bileşik fiziksel taban çizgisi fizibilitede örneklem içinde BA 0,90 [S, `runs/feas39_v2/pairs.json`]; üstünlük için pay ≤ 0,10. 60 grupla v0.2 §5.4 kural 4'teki "çok makineli iddia bileşik taban çizgisini geçmeye bağlıdır" sınaması pratikte karar verdiremez.
- **Sonuç:** A39-6 kararı: (a) 120 gruba genişletme (D2'den önce; v0.2 B-K2 gereği kendi bağlayıcılık kartıyla; mevcut bölme dosyası `6c414cea…` korunur ve ilk 60 grubu bağlar, ek 60 grup için ayrı ön kayıtlı bölme dosyası ve tohum yazılır — IEEE14 ana + ek koşu düzeni; hesap ≈ 120 bin TDS ≈ 40 sa ve statik adım ≈ 2 kat; MDE ≈ 0,08–0,12) ya da (b) 60 grupta kalınır ve M-39 sözleşmesine "öğrenilmiş DSA – bileşik taban çizgisi karşılaştırması betimleyicidir; %95 aralığı sıfırı dışlamadıkça üstünlük iddiası yapılmaz" kuralı miras kalır.

## 2. Devralma tablosu (IEEE14'te sonradan alınan kararlar dahil)

| Konu | IEEE14 kaynağı | IEEE39 | Not |
|---|---|---|---|
| CCT araması, κ etiketi, θ, marj, sansür | v1.3 §6.2–§6.3 | Aynen, κ başına | v0.2 §1 |
| Etiket hedefi | Tek κ | Birincil S* çifti; κ başına ikincil | v0.2 §5 [K "C"] |
| Zorunlu taban çizgileri | P̂_1 eşiği (B2) | Bileşik fiziksel (iki kritik makine eşiği) + en iyi tek değişken; κ başına kritik makine P'si | v0.2 §5.4 |
| İşletme noktası, olaylar | v1.3 §4–§5 | v0.2 §3–§4 | Değişmez |
| σ (A6) | Ek S §3 | **Aynen** (V 0,01; P 0,02; Q 0,03; telemetri aynı; sanal 1e-4). A6 "iki sistem için birlikte kapanır" (v0.2 §6) ve IEEE14'te kapandı | σ arşivi `kaynaklar/sigma/` ortak |
| Gürültü örneği | 4 | 4 | Ek S |
| WLS | `gen_core.wls` | `gen_core39.wls` (kod sınamasında T2 4,3e-13 [S]) | Hachtel kısıtı bu fazda yok (§5.3) |
| Siber aileler | Ek S-b §2 (9 türev) | Aynı 9 türev | §6 |
| C2 erişim modelleri | Tam / 3–4 RTU / V güvenli | Tam / **[A39-1]** / V güvenli | §6.2 |
| C3 göreli kuralları, ±3σ_Q bandı | Ek S-b §3.3 (A8-K1 [K]) | Aynı ilke, IEEE39 bara sınıflarına uyarlanmış | §6.3 |
| Telemetri tutarlılığı T1, karma bara kuralı | Ek S-b §4 (A8-K2, K3) | Aynı; saf üretim baraları 30, 32–38; karma 31 ve 39 | §6.4 |
| D1 | p ∈ {0,05; …; 0,30} | Aynen | A9-K1 |
| D2 | k ∈ {1, 2} RTU | **[A39-2]** | §6.5 |
| D3 | C2-F + D1 (p = 0,10) | Aynen | A9-K3 |
| Büyüklük eşleme | Olay havuzu, test dışı, ±%10 bant | Aynen; havuz IEEE39 olaylarından | §6.1 |
| Durdurma eşikleri | C3 < %50; D1 p = 0,3 gözlemlenemez > %10; D2 k_max > %5 | C3 ve D1 aynen; D2 eşiği A39-2'ye göre (§6.5) | §6.5–§6.6 |
| `stealth_pass` | J < χ²(0,99; dof) ∧ max\|r_N\| < 3 | Aynen; dof = m_avail − 77 | §5.2 |
| Şema | 1.3.0 (12 izinli; tamlık kuralı) | `feature_schema_ieee39` 1.3.0-39 | §7 |
| Kilit ve test hijyeni | Ek S §7 | Aynen | §8 |
| Bellek ve süreç | Statikte tek süreç; ≈ 3 GB/süreç commit | Aynen; dinamikte süreç sayısı commit bütçesine göre | §9 |
| Kapılar | Her adımda Opus gate; uygulayan kendi denetçisi olamaz | Aynen | §3 |

### 2.1 v0.2'den sapmalar (gate B1)

Bu maddelerde sözleşme v0.2'ye üstündür; her biri kullanıcı kararı ([K]) olmadan geçerli olmaz. Karar verilmezse v0.2 geçerli kalır.

| # | v0.2 maddesi | Bu sözleşme | Karar |
|---|---|---|---|
| S1 | §7: C2-R erişimi "3–4 rastgele RTU" | A39-1 seçeneği | A39-1 |
| S2 | §7: "A8 ve A9 iki sistem için ortak karardır" (A9-K2 k ∈ {1, 2} dahil) | D2 RTU sayısı ve D2 durdurma eşiği IEEE39 için ayrı (A39-2); A9-K2'nin "iki sisteme ortak" kapsamı yalnız D2 için kaldırılır. A8 ve A9-K1, K3 ortak kalır | A39-2 |
| S3 | §10.4: "6 süreç, 12 GB" | §9 süreç kuralı (ölçülmüş commit ve RSS) | A39-5 ile birlikte |
| S4 | §5.4 kural 2: κ başına kritik makine sabit eşlemesi | Pilotta çoğunluk makinesi olarak dondurulur (§4.2) | A39-7 |

### 2.2 IEEE14 statik kodunun önceden kayıtlı uygulama kararları (gate B4)

`docs/PROJECT_STATE.md` (2 Kasım, "statik adım kodu [S]") 1–12 numaralı kararlar IEEE39 statik koduna **aynen** taşınır; IEEE39 boyutları:
1. C2-V `'angle'` kipi: çekiliş hedef baraların açılarında; izdüşüm ve Newton düzeltmesi **38** açı sütununun hepsinde.
2. C3 durdurması test dışı ilk 500 C3 kaydında bir kez; `parent_se_not_ok` kayıtları hariç.
3. D1 p = 0,30 ve D2 en büyük k gözlemlenemezlik durdurmaları her gruptan sonra birikimli, en az 100 kayıtla.
4. K2'de pay yok (|Δ| ≤ 1e-8 kesin).
5. Neden kodları `parent_se_not_ok`, `attack_infeasible`; gözlemlenemez kayıtlarda `stealth_pass = −1`, `n_critical = −1`.
6. Dışa aktarım yalnız `feasible = 1 ∧ se_code = ok`; alt modüller `feasible` ya da `c_A` ile süzer.
7. Denetimin gözlemlenebilirlik yeniden sınaması örneklemle; IEEE14'teki **oran** korunur (13/82 kayıp kanal ⇒ IEEE39'da ≤ 176 mevcut WLS kanalı): ≈ 2.000 rastgele DoS kaydı + ≤ 176 mevcut WLS kanallı bütün kayıtlar + bütün gözlemlenemezler. Beklenen örneklem [Ö, kestirim; gate turu 3 N8]: D1 p ≥ 0,10, D3 ve D2'nin büyük k kayıtları ortalama ≥ 18 kanal kaybıyla sınırın içine düşer; ≈ 13.000–15.000 kayıt + 2.000 rastgele + gözlemlenemezler. Denetim süresi buna göre bütçelenir; gerçek sayı S-b39 duman koşusunda sayılıp denetim raporuna yazılır.
8. S-a39 klasörü belirsizse S-b39 durur.
9. `--smoke N`: yalnız eğitim grupları; `success` her zaman false.
10. C3 kabulü S-b39 duman koşusunda (eğitim) ölçülür.
11. Bütçe saati sürdürmede sıfırlanır; toplam süre günlükten toplanır.
12. `-O` ile çalıştırılmaz.

Ayrıca IEEE14 S-b kod gate'inin B1 (kilit eki SHA sınaması boş geçemez) ve B2 (denetim `a`'yı `c`'den kendi h(x) uygulamasıyla kurar) dersleri ve uygulanamayan kayıtlarda `c_A = −1` kuralı.

## 3. Aşamalar, kapılar ve sıra

| # | Aşama | İçerik | Ön koşul | Kapı | Hesap [E, doğrulanmadı] |
|---|---|---|---|---|---|
| D0 | Sözleşme | Bu belge + kullanıcı kararları (§11); dondurma: `on_kayit/IEEE39_VERI_SOZLESMESI.md` ve v0.2'nin `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` kopyası (içerik değişmeden) | — | Gate | — |
| D1 | A10 düzeltmesi | `gen_core39.py` `settle_run` yük basamağı yolu (§4.1); kod gate; **IEEE39 kod sınamasının tamamı** yeniden | D0 | Kod gate + `all_pass` + `audit_raw39.py` PASS | ≈ 350 TDS, ≈ 10 dk |
| D2 | Pilot | 6 eğitim grubu; κ kümesi ve S* pilot eğitim verisinde yeniden seçilip dondurulur (v0.2 §5.3, §10.3); çökme eşiği kaydı | D1; kullanıcı onayı | Pilot raporu gate; dondurma kaydı | ≈ 7.000 TDS, ≈ 2,5 sa |
| D3 | Tam dinamik üretim | 60 grup; T1–T16; `audit_raw39.py` | D2; kullanıcı onayı | Rapor + denetim gate → **ana kilit IEEE39** | ≈ 60.000 TDS, ≈ 20 sa |
| S-kod | Statik kod | `static_core39.py`, `static39.py`, `audit_static39.py`, `code_test_static39.py` (IEEE14 statik kodundan uyarlanır; IEEE14 dosyaları değişmez) | D0 (D3 beklenmez; kuru çalıştırma pilot ya da sentetik veriyle) | Kod gate | 0 TDS |
| S-a39 | Temiz statik | §5 | D3 kilidi; S-kod PASS; kullanıcı onayı | Rapor + `audit_static39` gate → kilit eki Sa39 | 0 TDS; ≈ 0,5–2 sa tek süreç [Ö, §9] |
| S-b39 | Siber statik | §6 | S-a39 kilidi; kullanıcı onayı | Rapor + denetim gate → kilit eki Sb39 | 0 TDS; ≈ 10–30 sa tek süreç [Ö, §9] |
| M-39 | DSA ve saldırı tespiti | Ayrı sözleşme (§12) | Sb39 kilidi | — | — |

**Sıra kuralları:**
- D1 → D2 → D3 → S-a39 → S-b39 bağlayıcıdır. S-kod, D1–D3 sürerken yazılabilir; kuru çalıştırma yalnız pilotun eğitim grupları ya da sentetik veriyle.
- Bir koşu sürerken ikinci bir çok süreçli iş başlatılmaz (2 Kasım 01:07 olayı [S]).
- IEEE14 M1-a koşusu kullanıcı kararıyla bekletiliyor; IEEE39 adımlarıyla aynı anda koşmaz (§9).

## 4. Dinamik adım (v0.2'nin uygulanması)

### 4.1 A10 düzeltmesi (D1) [Ö]

- **Kusur** [S, `runs/ieee39_codetest_v1/`, 2 Kasım]: iki parçalı `settle_run`'ın ilk parçası `tf = 1,0`, `h = 1/120` ile 120 adımda t = 0,9999999999999989'a ulaşıyor; ANDES son adımı 1,1e-15 s ile atmaya çalışıyor, Newton yakınsamıyor, çıkış 1–2. Olay hiç uygulanmıyor. Fiziksel değil, sayısal kusur.
- **İzinli düzeltme (tek değişiklik):** yük basamağı yolunda ilk parçanın bitişi adım ızgarasına hizalanır ya da olay ANDES `Alter` ile tek koşuda uygulanır. Seçim kod yazımında yapılır, kod gate'inde gerekçelenir. CCT arama yolu (`Toggle`) değişmez.
- **Kanıt koşulu (gate B5):**
  1. Düzeltilmiş sürümle IEEE39 kod sınamasının **tamamı** yeniden koşar; `all_pass = true` ve `audit_raw39.py` PASS.
  2. A10 geçme ölçütü `code_test39.py`'deki mevcut tanımdır ve değişmez: benzetim bitti (`finished`) ∧ etki ölçütü (yük basamağında `effect_w` > 1e-5, N-1'de `effect_deg` > 0,01). `settled` v1.3'teki gibi **yalnız rapor** bayrağıdır (`settling_verified`), kapı değildir. Böylece `code_test39.py` değişmez; "tek değişiklik" `gen_core39.py`'dedir.
  3. **Gerileme kanıtı** (gate N12): yeni sürümün T13 statik ve S1 CCT çıktıları `runs/ieee39_codetest_v1/` ile bit düzeyinde aynı olmalı (A10 hariç). Karşılaştırmayı kök değil bağımsız denetim yapar.
  4. `Alter` yolu seçilirse: TDS'de PQ yükü sabit empedansa çevrildiği için olay p0 üzerinden değil Req/Xeq üzerinden uygulanır (v1.3 §5 oturma tanımıyla aynı). Hangi yol seçilirse seçilsin kod gate'i olayın t = 1,0 ızgara noktasında uygulandığını (Req değişiminin ilk zaman indeksi) doğrular (Fable N6). `effect_w > 1e-5` fiziksel beklentiye (Δω ≈ 8e-4) göre gevşektir; geçme ölçütü olarak değişmez, ölçülen Δω raporlanır.
- `full39.py` aynı yolu kullandığı için yeni `generator_version` ile çalışır.
- A10 yolu etiket üretmez; CCT aramaları (`Toggle`) etkilenmez. Risk, yalnız oturma doğrulaması raporunun güvenilirliğidir.

### 4.2 Pilot ve tam üretim

- v0.2 §10.3–§10.4 aynen: pilot ölçütleri κ başına; κ kümesi ve S* pilot eğitim gruplarında seçilip dondurulur; tam üretimde yeniden seçim yok; önceden kayıtlı yedek (S*'teki κ başarısızsa birincil analiz "yapılamadı").
- **Pilot ön koşulları (gate N8, N12):** v0.2 B-A3 (ANDES varyantı ile MATPOWER `case39` Q sınırı ve yük karşılaştırması, kayıt amaçlı) pilottan önce; `full39.py`'ye IEEE14 ortak rapor gate'inin A1 dersi eklenir (PF kabul oranı ve olay uygulanabilirlik sayımı raporda; IEEE14'te bu eksiklik gate BLOCK nedeniydi) ve bütçenin yalnız S4'te denetlenmesi düzeltilir; bu iki değişiklik pilottan önce kod gate'inden geçer. B-A5 (`above_range` payı) ve B-A6 (arama başına TDS) pilot raporunda.
- **Çökme eşiği:** pilotta ölçülen orana göre tam üretimden önce kayda geçer (v0.2 §10.4).
- **Kritik makine dondurması (Fable B2; veriden önce kayıtlı):** κ ↔ kritik makine eşlemesi dağıtıma bağlıdır [S: fizibilitede Line_11@6 {31: 7, 32: 3}, Line_17@10 {32: 16, 31: 3}; kod sınaması tek çapasında (PV30 ≈ pmax) Line_11@6 → 32 (18/18), Line_30@25 → 30 (27) ve 37 (4)]. Bu yüzden pilotta:
  1. κ başına `crit_gen` dağılımı (pilot eğitim grupları, kararsız denemeler; α bandına göre) raporlanır.
  2. **Sayım birimi:** arama başına bir sayım; değer, o aramada `cct_hi`'yi üreten (CCT sınırındaki ilk) kararsız denemenin `crit_gen`'idir. Baskınlık payı = en sık makinenin bu sayımlar içindeki payı (pilot eğitim grupları, G = 1). Kararsız denemesi olmayan aramalar (ör. `above_range`) sayılmaz; κ başına sayısı pilot raporunda verilir (gate N10).
  3. **P_crit(κ)** pilot çoğunluk makinesi olarak dondurulur; baskınlık eşiği **≥ %60**. Altında kalan κ için **κ başına (ikincil) taban çizgisinin** değişkeni (bu κ S* dışında kalır, bileşik taban çizgisine girmez) **pilot eğitim verisinde seçilip dondurulan** en iyi tek değişkendir; aday listesi ve sırası v0.2 §5.4 kural 1(b) ile aynıdır (P̂_30 … P̂_39, Q̂_30 … Q̂_39, sonra telemetri P_G30 … P_G39, Q_G30 … Q_G39; bara 31 ve 39'da P̂ net enjeksiyondur, bu yüzden P_G telemetrisi de listededir), ölçüt o κ'nın etiketine göre dengeli doğruluk. v0.2 §5.4 kural 2'deki sabit eşleme (Line_11@6 → P_G31 vb.) yalnız pilot bunu doğrularsa geçerlidir (§2.1 S4).
  4. v0.2 §5.3 adım 1 ("çiftteki iki κ'nın baskın kritik makineleri farklı") pilotun dondurulmuş çoğunluk makineleriyle uygulanır. **Baskınlığı %60'ın altında kalan κ, S* çiftlerinde aday dışı kalır** (ihtiyatlı okuma); κ başına ikincil analizde kalır. Aday çift kalmazsa v0.2 §5.3 kural 6 (durur, kullanıcıya gidilir) uygulanır.
  5. `on_kayit/ieee39_freeze.json` alanları: `kappa_set`, `S_star`, `crash_threshold`, **`crit_gen_by_kappa`, `crit_gen_count_unit`, `p_crit_frozen`, `dominance_share`, `fallback_variable_by_kappa`**, ve aday çift tablosu bootstrap aralığıyla (Fable N9 ii: ≈ 120 noktada AUC SE ≈ 0,04–0,05; seçim kuralı değişmez, belirsizlik kayda geçer). `full39.py` bu alanları yazacak biçimde pilottan önce değiştirilir ve kod gate'inden geçer.
- **Çözücü örüntüsü (Fable N5):** kod sınamasında Line_11@6 aramalarının 6/6'sında t_c = 0,5 s denemesi yeniden denemelere rağmen `fail` (maxdev ≈ 170°) [S, `runs/ieee39_codetest_v1/report.json`]. Pilot raporu κ × t_c kutusu bazında deneme düzeyi `fail` oranını ve "maxdev > 150° ile fail" sayısını verir; B-A1 yeniden üretme denemesi bununla ilişkilendirilir. v0.2 §10.3 yedeği (S*'teki κ başarısızsa birincil analiz "yapılamadı") geçerlidir.
- **A10 pilotta da koşar** (Fable N6; `full39.py` oturma alt kümesi): IEEE14'teki "A10 pilotta uygulanmadı" dersi; pilot raporunda ayrı satır.
- **Süreç sayısı:** §9 kuralı. v0.2 §10.4'teki "6 süreç, 12 GB" satırı ölçülmüş commit değerine göre yeniden yazılır: 6 süreç × ≈ 3 GB ≈ 18 GB commit.
- **Ana kilit IEEE39:** `on_kayit/analiz_kumesi_kilidi_ieee39.json`; içeriği IEEE14 ana kilidinin alanları (points, labels, split, manifest, report, audit SHA'ları; dondurulmuş κ kümesi ve S*; `dsa_test_evaluation_before_lock: false`).

## 5. S-a39: temiz statik adım (Ek S'nin uyarlaması)

### 5.1 Ölçüm modeli (v0.2 §6)

| Grup | Kanal | σ | Saldırılabilir | DoS'ta düşebilir |
|---|---|---|---|---|
| V | 39 | 0,01 | Evet | Evet |
| P, Q enjeksiyonu (sıfır enjeksiyonlu olmayan 27 bara) | 54 | 0,02 / 0,03 | Evet | Evet |
| Sanal ölçüm (12 sıfır enjeksiyonlu bara × P, Q) | 24 | 1e-4 | Hayır | Hayır |
| Dal akışı Pf, Qf (46 dal, gönderen uç) | 92 | 0,02 / 0,03 | Evet | Evet |
| Jeneratör telemetrisi Pg, Qg (10 makine; sıra 39, 30 … 38) | 20 | 0,02 / 0,03 | Evet | Evet |

- WLS kümesi 209 kanal (185 gerçek + 24 sanal); durum n = 77; z 229 kanal. **Gerçek sensör sayısı 205** (185 + 20); DoS kayıp oranının paydası 205'tir.
- RTU eşlemesi `gen_core39.RTU`: V ve enjeksiyon kendi barasına; Pf/Qf gönderen uca; Pg/Qg jeneratör barasına. 39 bara-RTU.

### 5.2 Üretim kuralları

- Ek S §4 aynen: nokta başına 4 gürültü örneği; WLS (düz başlangıç); kayıt alanları ve rolleri; `se_code ≠ ok` kayıtlar silinmez, raporlanır.
- **Tohum** [Ö]: ana tohum IEEE39 nokta tohumu **20261105** (v0.2 §9); anahtar yapısı Ek S ile aynı: gürültü (30, gid, did, pidx, k). Koşu düzeyi anahtarları **406** (S-a39 T16) ve **408** (S-b39 T16); 407 ayrılmış. `code_test_static39` kendi önekini kullanır: **(998, …)**.
- **Çakışma yok listesi** (20261105 kökünde, gate N11): dinamik (1, …), 5, (6, i), 8, 9; IEEE39 kod sınaması (999, …); bölme kendi tohumunda (20261104); statik (30, …), (31, …), (32, …), 406, 408, (998, …). IEEE14 anahtarları ayrı kökte (20261031).
- **Kabul testleri** (Ek S §6 karşılığı): T2 (gürültüsüz z → x*; < 1e-6), T3 (yalnız test dışı; KS, dof = 209 − 77 = 132), T7 (şema §7, pozitif + 3 negatif + tamlık), T8 (bölme ebeveynle aynı), T13b-a (kayıtlı T13a çapaları), T16 (2 bozulmuş başlangıç; < 1e-4), S-T0 (tohumdan yeniden üretim).
- **Koşullanma** [S, IEEE39 kod sınaması]: kazanç matrisinin koşul sayısı ≈ 1,0e10 (σ = 1e-4 sanal ölçümler). T2 ve T16 bunu sınar. Bu fazda `wls` değişmez; Hachtel/eşitlik kısıtı ileride ayrı ön kayıtla değerlendirilir (S taslağı L8).
- **Kilit eki Sa39:** Ek S §7 alanları; üst dosya ana kilit IEEE39.

## 6. S-b39: siber türevler (Ek S-b'nin uyarlaması)

### 6.1 Ortak

- Aynı 9 türev: C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3; etiketler (`c_A`, `dos`; uygulanamayan kayıt `c_A = −1`) ve temiz tanımı (`c_A = 0 ∧ dos = 0`) aynen.
- Sinsi saldırı a = h(x₀ + c) − h(x₀); hedef bara kümesi tb 1–3 bara, **slack (bara 39) hariç 38 baradan**. 12 sanal baranın 24 kanalı Newton düzeltmesiyle korunur.
- Ret nedenleri aynen: `null_space_trivial` (maskeli sanal Jacobian, artık 24 satır), `magnitude_out_of_band` ([0,9; 1,1]), `zi_leak` (≤ 1e-4 · σ_ZI). En çok 20 deneme.
- **Büyüklük havuzu:** IEEE39 G = 1 komşularının (kayma, yük basamağı) WLS kanalları üzerinden ‖Δh/σ‖ değerleri; yalnız test dışı. Not: σ ölçeklenmediği için IEEE39 olay büyüklükleri IEEE14'tekinden büyüktür (v0.2 §6); saldırı büyüklükleri de buna uyar. Bu, iki sistemin sonuçları karşılaştırılırken raporda belirtilir.
- **Tohum:** FDIA (31, f, …), DoS (32, f, …), D3 saldırısı (31, 7, …); kök 20261105; aile kodları Ek S-b §6 ile aynı.

### 6.2 C2-R erişim boyutu [A39-1]

IEEE14'te |R| ∈ {3, 4} (14 RTU'nun %21–29'u) ve aile kabulü %3,6 [S, kilit eki Sb]. IEEE39'da 3–4 RTU, RTU'ların yalnız %8–10'udur; sinsi saldırının bir baranın komşu enjeksiyon ve akışlarını da gizlemesi gerektiği için kabulün sıfıra yakın çıkması beklenir [Ö, ölçülmedi].

| Seçenek | Tanım | Lehte | Aleyhte |
|---|---|---|---|
| **(a) Pay korunur (önerilen)** | \|R\| ∈ {8, 9, 10, 11} (39 RTU'nun %21–28'i), eşit olasılıkla | IEEE14 ile aynı saldırgan payı; ailenin boş kalma riski düşer; sistemler arası karşılaştırma "aynı pay" üzerinden | Saldırgan mutlak olarak daha güçlü |
| (b) Mutlak sayı korunur | \|R\| ∈ {3, 4} | Aynı "birkaç trafo merkezi" senaryosu | Aile neredeyse boş kalabilir; C2-R analizi yapılamaz |

Notlar (gate N1): {8, …, 11} RTU'ların %20,5–28,2'sidir (ortalama %24,4; IEEE14'te %21,4–28,6, ortalama %25). Zorluk eşdeğerliği için ölçü [E, gate, vaka yapısı]: belirli 3 baranın R içinde kalma olasılığı IEEE14'te \|R\| = 3'te %0,27, 4'te %1,1; IEEE39'da \|R\| = 10'da %1,3, 3'te %0,011. (a) tehdit modelini değiştirir (saldırgan mutlak olarak daha güçlüdür); "ailenin boş kalma riski" ise bir sonuç beklentisidir, gerekçe olarak tek başına yeterli değildir. Seçim bu iki noktayla birlikte yapılır.

Ek yapısal olgu (gate turu 2 N4) [E, vaka yapısı]: `'tb'` kipinde tek baralı hedeflerin 38'in 30'u `null_space_trivial`'dır (sanal ölçümlerin kısıtı); C2-R'de geçerli hedef çekmek bu yüzden IEEE14'tekinden zordur ve aile kabulü her iki seçenekte de düşük olabilir. Karar bu bilgiyle verilir.

Yapısal üst sınır (Fable N3) [E, düz başlangıç Jacobian, `scratchpad/fable_ieee39/struct39.py`, `struct14.py`]: "R içinde N[tb] ⊆ R ve null-uzayı önemsiz olmayan bir tb (\|tb\| ≤ 3) vardır" olasılığı IEEE14 \|R\| = 3: %0,9, 4: %5,7 (ortalama ≈ %3,3; ölçülen aile kabulü %3,6 ile uyumlu); IEEE39 \|R\| = 3: %1,7, 4: %3,2, **8: %16, 9: %22, 10: %26, 11: %32**. Aday altküme sayısı büyük (129–219) olduğundan 20 rastgele çekilişle isabet düşüktür; beklenen kayıt başına kabul (a) ile ≈ %2–5, (b) ile ≈ %0,2 [E]. **Karar (kesin):** tb çekilişine yapısal ön süzgeç eklenmez (Ek S-b §3.2 adım 4 aynen). C2-R'nin durdurma eşiği yoktur; kurgu, eğitimde ölçülen kabule bakılarak değiştirilmez.

Hangisi seçilirse seçilsin kabul oranı S-b39 kod sınamasında (yalnız eğitim) ölçülür, raporlanır ve **sonuca bakılarak değiştirilmez** (Ek S-b §3.2 kuralı). C2-R için durdurma eşiği yoktur.

### 6.3 C3: akla yatkın hedef durum (göreli kurallar, IEEE39 uyarlaması)

Göreli uygulama kuralı aynen (her bara ve her eşitsizlik için d(x_t) ≤ d(x̂) + 1e-9; yalnız etkilenen baralarda; c = 0 her zaman geçer).

| # | IEEE14 | IEEE39 |
|---|---|---|
| K1 | V ∈ [0,94; 1,06] | **V ∈ [0,90; 1,10]** (IEEE39 geçerlilik penceresi, v0.2 §3) |
| K2 | Sanal bara 7, \|Δh_ZI\| ≤ 1e-8 | **12 sanal bara** (1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22), her biri P ve Q için aynı ölçüt |
| K3 | Saf yük baraları: P ≤ 0; \|P\| ≤ 2,0 × α_max × 1,05 × P0_k; Q/P bandı ±3σ_Q | **IEEE39 saf yük baraları** (`PQ_BUS` − jeneratör baraları; 17 bara [S, gate]); α_max = 1,05 (IEEE39 aralığı); Q bandı: 0,7 × (Q0_k/P0_k) × P ve 1,3 × (Q0_k/P0_k) × P değerlerinin **küçüğü ve büyüğü** ±0,09 pu. Bu min/max tanımı Q0 < 0 olan yükleri de kapsar (bara 24'te Q0 = −0,922 pu; IEEE14'teki "her yükte Q0 > 0" öncülü burada geçmez) |
| K4 | Yalnız üretim: slack P ∈ [0,5; 1,05], \|Q\| ≤ 1; bara 8 P ∈ [0,3; 0,8], Q ∈ [QMIN, QMAX] | **Saf üretim baraları 30, 32–38:** P ∈ [PV_LO, PV_HI] = [0,55; 1,00] × pmax (örnekleme aralığı, v0.2 §3); Q ∈ [QMIN, QMAX] (vaka; tablo aşağıda) |
| K5 | Karma baralar 2, 3, 6 (A8-K3 ayrışımı) | **Karma baralar 31 (PV + 80 MW yük) ve 39 (slack + 400 MW yük):** A8-K3 ayrışımı. Bara 31: P_gen ∈ [3,575; 6,5], Q_gen ∈ [−1,22665; 4,29804]. **Bara 39: P_gen ∈ [3; 9]** (slack penceresi), **Q_gen ∈ [−1,73261; 5,7485]** (vaka slack sınırları [Ö]; IEEE14'te slack Q için \|Q\| ≤ 1 seçilmişti, orada vaka qmin −0,5'ten genişti; burada vaka aralığı zaten geniş olduğu için doğrudan kullanılır). P_yük ∈ [0; 2,0 × 1,05 × 1,05 × P0_k] |
| K6 | supp(a) ⊆ A, telemetri §6.4 | Aynen |

**Jeneratör sınırları** [S, vaka `ieee39_full.xlsx` `9c2048dc…`, gate turu 1 ve kök okuması; pu, 100 MVA]. K4, K5 ve §6.4 T1 kuralı yalnız bu değerleri kullanır:

| Bara | P_gen aralığı | QMIN | QMAX |
|---|---|---|---|
| 30 | [5,72; 10,4] | −0,58084 | 1,5318 |
| 31 (karma) | [3,575; 6,5] | −1,22665 | 4,29804 |
| 32 | [4,125; 7,5] | −1,80218 | 4,46722 |
| 33 | [3,751; 6,82] | −2,1378 | 5,48208 |
| 34 | [3,025; 5,5] | −1,88028 | 6,11495 |
| 35 | [3,8335; 6,97] | −2,34972 | 5,93788 |
| 36 | [3,2725; 5,95] | −2,49132 | 5,68372 |
| 37 | [3,102; 5,64] | −2,16122 | 4,43468 |
| 38 | [4,7575; 8,65] | −3,56889 | 8,34775 |
| 39 (slack, karma) | [3; 9] | −1,73261 | 5,7485 |

- **Durdurma:** test dışı ilk 500 C3 kaydında aile kabulü < %50 ise durur (Ek S-b §8). Kabul S-b39 kod sınamasında eğitim kayıtlarında önceden ölçülür (S-T2 karşılığı); IEEE14'teki gibi mutlak kural yerine göreli kural kullanıldığı için c = 0 her zaman geçer.
- Kural listesi (bara kümeleri ve sınır değerleri) kod sınamasında vaka verisinden üretilip `c3_rules39.json`'a yazılır; gate bu dosyayı **bu sözleşmedeki tabloyla** karşılaştırır; `gen_core39.py`'de modül düzeyinde QMIN/QMAX (ve slack için P aralığı) olmadığından bu değerler `static_core39` içinde vakadan tanımlanır ve aynı karşılaştırmaya girer (Fable N9 i). Fark varsa sözleşme geçerlidir ve kod düzeltilir.
- **Kural değişikliği yolu (gate N2):** S-b39 kod sınamasındaki ön ölçümde (yalnız eğitim) C3 kabulü %50'nin altında çıkarsa: yalnız eğitim kanıtı → kullanıcı kararı → yeni sözleşme sürümü → gate. Kod sessizce değiştirilmez. Bu yol **en çok bir kez** kullanılabilir ve revizyonun gerekçesi ölçülen sayıdan bağımsız (fiziksel ya da yapısal) olmalıdır (Fable N4). IEEE39'a özgü uyarı: yükler büyük olduğu için ±0,09 pu pay görece dardır (IEEE14'teki "küçük yüklerde pay geniş" notunun tersi); kabul IEEE14'ten düşük çıkabilir.

### 6.4 Telemetri tutarlılığı (T1)

- Kural, enjeksiyonu değişen **her jeneratör barası** için: saf üretim baraları 30, 32–38'de a_Pg = ΔP_inj, a_Qg = ΔQ_inj; karma 31 ve 39'da A8-K3 kuralı (önce üretime, aralık dışına çıkarsa yüke).
- Slack bara 39 hiç hedeflenmez ama komşusu hedeflenince enjeksiyonu değişebilir; kural yine uygulanır.
- C2-R'de gereken telemetri kanalı erişimde değilse ret (supp ⊆ A).

### 6.5 DoS [A39-2]

- **D1:** her sensör kanalı (205) bağımsız p olasılıkla düşer; p ∈ {0,05; 0,10; 0,20; 0,30}. Sanal kanallar düşmez.
- **D2 — kaybedilen RTU sayısı:**

| Seçenek | Tanım | Lehte | Aleyhte |
|---|---|---|---|
| (a) Pay korunur | k ∈ {3, 6} (olasılık 2/3, 1/3); IEEE14'teki 1/14 ve 2/14 payına (%7, %14) karşılık | Kestirici üzerindeki kayıp şiddeti IEEE14 ile karşılaştırılabilir | "Aynı anda 3–6 trafo merkezi" senaryosu; k = 6'da yapısal gözlemlenemezlik %10–12 → eşik %25 |
| (b) Mutlak sayı korunur | k ∈ {1, 2} | Aynı senaryo; gözlemlenemezlik %0–0,6 [E] → eşik %5 | Kayıp kanalların payı %2,5–5'e iner; D2 etkisi zayıflar |
| (c) Ara | k ∈ {2, 4} (olasılık 2/3, 1/3); pay %5 ve %10 | k = 4'te yapısal gözlemlenemezlik %4,9–5,5 → eşik %15 | Pay IEEE14'ün altında |

**Yapısal ölçüm** [E, gate turu 1 ve 2, `scratchpad/gate_ieee39c/obs.py`, `r2.py`; yalnız vaka yapısı, düz başlangıç Jacobian rank'ı, etiket ve veri yok]:

| Kayıp RTU sayısı | Taban topoloji | N-1 topoloji | Çekiliş |
|---|---|---|---|
| 1 | %0 | — | 2.000 |
| 2 | %0,6 | — | 2.000 |
| 3 | %1,8 | — | 2.000 |
| 4 | %4,4 / %4,9 | %5,5 | 2.000 / 1.500 |
| 6 | %11,6 / %10,3 | %12,2 | 2.000 / 1.500 |

Örnekleme standart hatası ≈ %0,5–0,8. Ağırlıklı s_min/s_max ≤ 1e-8 ölçütü rank ölçütünden biraz fazla kaydı gözlemlenemez sayar (k = 6: %11,9'a karşı %11,6). D1 p = 0,30: ≈ %4,1.

**D2 durdurma eşiği (bütün seçeneklerde tek ilke, gate B6):** IEEE14'te "en büyük k'da > %5". Eşiğin amacı kestiricinin büyük ölçüde çalışmadığı bir aileyi yakalamaktır; yapısal (topolojiden gelen) gözlemlenemezlik bu amacın dışındadır. Kural, **veriden önce** ve yalnız yukarıdaki yapısal ölçüme dayanarak: eşik = max(%5; 2 × en büyük k'daki yapısal oran, taban ve N-1'in büyüğü), %5'in katına yukarı yuvarlanır. Sonuç: (a) %25 (2 × %12,2); (b) %5; (c) %15 (2 × %5,5). D1 p = 0,30 eşiği (%10) aynı kuralla 2 × %4,1 = %8,2 < %10 olduğu için değişmez.

**Ön ölçüm sonrası yol (C3 ile aynı):** S-b39 kod sınamasında yalnız eğitim kayıtlarıyla ölçülen oran eşiği aşarsa: eğitim kanıtı → kullanıcı kararı → yeni sözleşme sürümü → gate; bu, üretimden önce yapılır. "Sonuca bakılarak değiştirilmez" kuralı yalnız üretim verisi görüldükten sonrası için geçerlidir. Yol en çok bir kez kullanılır; gerekçe ölçülen sayıdan bağımsız (yapısal) olmalıdır (Fable N4).

- **D3:** C2-F + D1 (p = 0,10); saldırılan kanallar kayıptan muaf.
- **Gözlemlenebilirlik:** mevcut WLS kanallarıyla ağırlıklı H'nin s_min/s_max > 1e-8 ise gözlemlenebilir; dof = m_avail − 77. Bu eşik koşullanma ≈ 1e10 ile birlikte S-b39 kod sınamasında sınanır: bağımsız yöntemle (ağırlıksız H, `numpy.linalg.matrix_rank`) bulunan gözlemlenemez bir RTU kümesi sabit örnek olarak sınamaya yazılır (S-T5 karşılığı).
- **Durdurma:** D1 p = 0,30'da gözlemlenemez > %10; D2 en büyük k'da > eşik (§6.5 tek ilke: (a) %25, (b) %5, (c) %15); birikimli, test dışı, ≥ 100 kayıt.

### 6.6 Kabul testleri ve denetim

Ek S-b §8'in T4, T5 (rapor), T6, T7, T8, T13b-b, T16, S-T0 testleri ve S-T2…S-T13 kod sınamaları aynen, IEEE39 boyutlarıyla. IEEE39'a özgü sabit örnekler (gate N6):
- **S-T3:** bara 1 ya da 9 hedeflenince bara 39 (slack, karma) telemetrisi A8-K3 kuralıyla değişir; bara 31 için de bir karma bara örneği.
- **S-T12 (örnekler):** yalnız sıfır enjeksiyonlu bir baraya bağlı üretim baralarının tek baralı hedefleri `null_space_trivial` ile reddedilir; örnekler 30 (→2), 31 (→6), 32 (→10), 33 (→19), 35 (→22). Sınıfın tamamı [E, gate turu 2, `scratchpad/gate_ieee39c/r2.py`]: `'tb'` kipinde tek baralı hedeflerin 38'in 30'unda (1–23, 25, 27, 30–33, 35) `null_space_trivial`; önemsiz olmayanlar 24, 26, 28, 29, 34, 36, 37, 38.
- **S-T5:** tek RTU kaybında 39/39 gözlemlenebilir [E, gate: 0 gözlemlenemez]; bağımsız yöntemle bulunmuş gözlemlenemez bir RTU kümesi sabit örnek olarak. `audit_static39.py` üretim kodunu içe aktarmaz; `a`'yı `c`'den kendi h(x) uygulamasıyla yeniden kurar (IEEE14 kod gate B2 dersi).

**Rapor ek kalemleri (IEEE14 S-b gate notlarından ders):**
- DoS altında yanlış alarm oranı (IEEE14 N2) baştan raporda yer alır.
- `nonconv` kayıtları ayrı sayılır (IEEE14 N1).
- Yalnız telemetriye dokunan C1 kayıtları ayrıca sayılır (IEEE14 N5).
- Temiz kayıtlarda `stealth_pass` testinin yanlış alarm payı ayrıca verilir (IEEE14, 82 WLS kanalı: %18,5). IEEE39'da 209 kanalla max\|r_N\| > 3 olasılığı daha yüksektir; beklenen değer ≈ %40 [E, IEEE39 kod sınaması T5: temiz kayıtların 4/12'si; `docs/PROJECT_STATE.md` 2 Kasım]. Bu yüzden `stealth_pass` IEEE39'da daha az bilgi taşır; raporlarda payda ile birlikte ve bu sınırla verilir (gate N4).
- Kritik makine kanal kümesine (S*'teki her κ için; v0.2 §5.4 kural 3) dokunan saldırıların payı (IEEE14 G1 dokunma karşılığı).
- **Göreli gürültü (Fable N1):** sistem başına σ/\|h\| dağılım tablosu. Temel vakada [E]: medyan σ/\|Pf\| IEEE14 %12,9 (q5–q95 %5–61), IEEE39 %0,76 (%0,3–5,4); enjeksiyonda %13,3 ↔ %0,62. A6 [K] gereği σ değişmez; bu fark raporda açıkça verilir.
- **DSA kararını etkileyebilecek saldırı payı (Fable N1):** S*'teki her κ için \|ΔP̂_crit\| ≥ (eşik − P̂_crit) uzaklığını aşan saldırıların payı (betimleyici).
- **`stealth_pass_cal` (Fable N2):** bağımsız normal yaklaşımıyla P(max\|r_N\| > 3) = 1 − 0,9973^m: m = 82 → 0,199 (IEEE14'te ölçülen %18,5), m = 209 → 0,432. Ek alan `stealth_pass_cal` = J < χ²(0,99; dof) ∧ max\|r_N\| < z_Šidák(m; %1); **m = mevcut gerçek WLS kanalı − `n_critical`** (sanal ve kritik kanallarda r_N = 0 yazıldığı için sayılmaz; DoS yoksa m ≈ 185 → z ≈ 4,03; eski testin bu m'deki yanlış alarm olasılığı ≈ 0,39, kod sınamasındaki 4/12 ile uyumlu). Eski `stealth_pass` süreklilik için korunur; M-39 ve sistemler arası katmanlamada kalibre olan kullanılır. Aynı alan IEEE14 için sonradan hesaplanmaz (IEEE14 kilitlidir); IEEE14 karşılaştırmasında eski tanım kullanılır.

## 7. Şema `feature_schema_ieee39` 1.3.0-39

- **Yeni dosya** (gate N3; IEEE14 E5 dersi): `feature_schema_ieee39_1.3.0.json`. Mevcut `feature_schema_ieee39.json` (sürüm 39.1.2, `8d6c6ef5…`) korunur; dinamik manifestler ona işaret eder.
- İzin listesi: **birincil satırlarda 11 alan** (`kappa_id` yok), **ikincil (kayıt × κ) satırlarda 12 alan**; boyutlar z 229, x̂ 77, r / r_N 209, `mask_avail` 229.
- Yasak liste = mevcut IEEE39 şeması (κ ekli etiketler, `y_star_prim*`, `M_prim*`, `prim_incompatible` …) ∪ Ek S-b §7 eklemeleri (meta ve kâhin alanları: `dos`, `dos_rate`, `rtu_lost`, `c`, `x_target`, `zi_leak` …).
- **Tamlık kuralı** (T7): kayıt dosyalarında saklanan ve izinli olmayan her alan yasak listede olmalıdır.
- `stealth_pass_cal` meta alanı yasak listeye eklenir.
- **T7 negatif sınamaları 3 tanedir:** yasak alan sütunu, şemada yasak ad, κ ekli etiket sütunu (v0.2 §8); ayrıca tamlık negatif sınaması.
- `features_primary.npz` dışa aktarımı **`record_id` sütunu taşır** (IEEE14 S-b gate notu N8 dersi; kimlik yasak listede kalır, model girdisi değildir).

## 8. Bölme, kilit ve test hijyeni

- Bölme `on_kayit/split_assignment_ieee39.json` (`6c414cea…`; tohum 20261104; hiçbir etiket yokken yazıldı [S]). Değiştirilmez.
- Test bölmesinde (9 grup) sayım dışında hiçbir istatistik hesaplanmaz; T3, büyüklük havuzu ve bütün durdurma kuralları test dışıdır. Pilot ve S* seçimi yalnız eğitim gruplarıyla.
- Kilitler: ana kilit IEEE39 (D3 sonrası) → kilit eki Sa39 → kilit eki Sb39; her ek üst dosyanın SHA'sını ve "üst dosyalar değişmedi" doğrulamasını taşır. Ana kilit düzenlenmez.
- Kilitten sonra hata bulunursa v1.3 §13.3 kuralı (yeni sürüm klasörü, eski kanıt olarak kalır, değişen katmandan sonrakiler yinelenir).

## 9. Hesap, bellek ve süreç

- Makine [S, 3 Kasım]: 15,2 GB RAM, commit sınırı 32 GB, 16 mantıksal çekirdek. Her ANDES/numpy süreci ≈ 3 GB commit ayırır [S, 2 Kasım].
- **Dinamik adım (D1–D3):** süreç sayısı = min(6, ⌊(boş commit − 4 GB) / 3,5 GB⌋, ⌊(fiziksel RAM − 4 GB) / RSS⌋) (Fable N8; süreç başına RSS kod sınamasında ölçülür; 15,2 GB RAM'de 6 × 3 GB commit sayfalamaya yol açabilir), koşu başında ölçülüp `run_log.jsonl`'a yazılır; 2'nin altındaysa koşu başlamaz, kullanıcıya gidilir. v0.2'deki ≈ 1,2 s/TDS hızı 6 süreçle ölçülmüştü; süreç azalırsa süre orantılı uzar.
- **Statik adım (S-a39, S-b39):** tek süreç (S-K4 [K]). Ölçek hesabı (gate N5): sonlu farklı Jacobian ≈ 7 kat (77 × 85'e karşı 27 × 34), WLS (m·n²) ≈ 20 kat; IEEE14 S-b 10.617 s sürdü ve kayıt sayısı yarıya iniyor. Kestirim: **S-a39 ≈ 0,5–2 sa, S-b39 ≈ 10–30 sa** [Ö, ölçülmedi]. Hız S-kod kod sınamasında (yalnız eğitim) ölçülür; **duvar saati bütçeleri her koşu onayından önce ölçülen hızla kayda geçer** (geçici üst sınırlar: S-a39 4 sa, S-b39 36 sa). Uzun S-b39 koşusu için sürdürme (Ek S-b, karar 11) zorunludur.
- **Toplam** [E]: ≈ 67.000 TDS (≈ 23 sa, 6 süreçle) + statik ≈ 11–32 sa. Her koşu ayrı kullanıcı onayı ister.
- IEEE39 koşuları ile IEEE14 M1-a koşusu aynı anda yapılmaz.

## 10. Kod

| Dosya | Durum | Bu sözleşmedeki iş |
|---|---|---|
| `gen_core39.py` (`101eaf70…`) | Kod gate turu 4 PASS; A10 kusurlu | §4.1 tek düzeltme; yeni sürüm |
| `code_test39.py` (`22e183ea…`), `audit_raw39.py`, `full39.py` (`9b8dc2bc…`) | PASS | Yeni çekirdek SHA'sıyla yeniden koşu; `full39`'da bütçenin yalnız S4'te denetlenmesi (gate notu) pilot öncesi düzeltilir |
| `static_core39.py`, `static39.py`, `audit_static39.py`, `code_test_static39.py` | Yok | IEEE14 statik kodundan uyarlanır (C3 kuralları `c3_rules39.json`, karma bara 31/39, 12 sanal bara, RTU 39, A39-1/2 kararları); IEEE14 kod gate'lerinin bulguları (onay eki fail-closed, erişim günlüğü, `a`'nın `c`'den bağımsız kurulumu, `c_A = −1`) baştan uygulanır |

Kod Claude işçisiyle (Sonnet) yazılır (kullanıcı tercihi); kök gözden geçirir; Opus kod gate'i.

## 11. Kullanıcı kararları [A]

| # | Konu | Öneri |
|---|---|---|
| A39-1 | C2-R erişim boyutu (S1) | (a) Pay korunur: \|R\| ∈ {8, 9, 10, 11}; §6.2 notlarıyla |
| A39-2 | D2 kaybedilen RTU sayısı ve eşik (S2) | (c) k ∈ {2, 4}, eşik %15; (a) seçilirse %25, (b) seçilirse %5 (§6.5 tek ilke) |
| A39-3 | A10 düzeltmesinden sonra kod sınamasının kapsamı | Tamamı yeniden (≈ 350 TDS) + gerileme kanıtı (§4.1) |
| A39-4 | Zamanlama (takvim etkisi: tek süreç kuralı yüzünden S-b39 sürerken — 10–30 sa — IEEE14 M1-a koşamaz; dinamik adım ≈ 23 sa da aynı) | **2 Kasım kararını ("önce IEEE14 Adım 5–12 tamamlanacak; IEEE39'a geçilmeyecek") ve master planın "IEEE39 kapsam dışı" ifadesini açıkça değiştirir** (gate N9): IEEE39 veri üretimi (D1 → S-b39) IEEE14 M1-a bekletilirken başlar; IEEE14 M1–M2 sonra sürer. Alternatif: önce IEEE14 M1-a. Karar ve M1-a'nın kullanıcı isteğiyle bekletildiği (3 Kasım) `docs/PROJECT_STATE.md`'ye yazılır |
| A39-5 | Bu sözleşme ve v0.2'nin (`3de0e469…`) `on_kayit/`'e dondurulması; S3 (süreç kuralı) | Gate PASS'ten sonra |
| A39-6 | Grup sayısı (§1.1; D2'den önce) | Kullanıcı kararı; iki seçenek de kabul edilebilir: (a) 120 grup (toplam ≈ 120 bin TDS ≈ 40 sa, statik ≈ 2 kat; MDE ≈ 0,08–0,12, karar garanti değil), (b) 60 grup + betimleyici karşılaştırma kuralı (MDE ≈ 0,11–0,17) |
| A39-7 | Kritik makine eşlemesinin pilotta dondurulması (S4, §4.2) | Evet, baskınlık eşiği %60 |

**Kararlar [K, kullanıcı, 3 Kasım]:** A39-1 (a) \|R\| ∈ {8, 9, 10, 11}; A39-2 (c) k ∈ {2, 4}, D2 eşiği %15; A39-3 kod sınamasının tamamı + gerileme kanıtı; A39-4 önce IEEE39 veri üretimi (2 Kasım kararı ve master planın IEEE39 kapsam ifadesi bu ölçüde değişti; IEEE14 M1-a bekler). **A39-6 (a) 120 grup** [K, 3 Kasım]: §1 hedef sayıları iki katına çıkar (≈ 3.600 nokta, S-a ≈ 14.400, S-b ≈ 129.600; bölme 72/18/12/18 grup), hesap ≈ 120 bin TDS ≈ 40 sa ve statik ≈ 2 kat; ek 60 grup için kendi bağlayıcılık kartı ve ayrı ön kayıtlı bölme dosyası **D2'den önce** yazılıp gate'ten geçer (mevcut `6c414cea…` ilk 60 grubu bağlar). **A39-7 evet** (baskınlık ≥ %60). **A39-5:** dondurma ve D1'e geçiş onaylandı. Kararlar gate PASS'ten sonra işlendi; kural metni değişmedi, yalnız seçimler kaydedildi.

Devralınan ve yeniden sorulmayan kararlar: B-K1 (4 κ), B-K2 (60 grup), "C" (birincil S* etiketi), A6 (σ), A8-K1…K3, A9-K1 ve K3, S-K1…K5, A-M1-1.

## 12. Sonraki aşamaya geçiş: IEEE39 DSA ve saldırı tespiti

Sb39 kilidinden sonra ayrı bir sözleşme (IEEE39 M1/M2 eşleniği) yazılır ve gate'e verilir. Bu sözleşme yalnız arayüzü sabitler:

- **DSA hedefi:** birincil `y_star_prim` (S*); κ başına etiketler ikincil (`kappa_id` tek-sıcak, kayıt × κ satırları; v0.2 §8).
- **Zorunlu taban çizgileri:** bileşik fiziksel (S*'teki iki kritik makine eşiği) ve en iyi tek değişken (v0.2 §5.4 kural 1); κ başına etiketler için kritik makine P'si: değişken `on_kayit/ieee39_freeze.json` içindeki `p_crit_frozen` (§4.2). v0.2 §5.4 kural 2'deki eşleme (Line_4@2 → P̂_30, Line_17@10 → P̂_32, Line_30@25 → P̂_37, Line_11@6 → P_G31) yalnız ön tahmindir. "Çok makineli" iddia bileşik taban çizgisini geçmeye bağlıdır.
- **IEEE14 M1-a gate dersi (B1):** kritik makine kanallarını çıkaran ablation bilgiyi gidermez (IEEE14'te P̂_1 öteki kanallardan R² = 0,998 ile kurulabiliyordu); IEEE39 sözleşmesi bu ablation'ı yorumu sınırlı olarak ve koşullu analizle (eşik bandı, artımlı bilgi) tanımlar.
- **Aktarım kuralı (gate N10):** IEEE14 M1/M2'den IEEE39'a **aktarılabilir:** hata düzeltmeleri, yöntem yapısı (yükleme katmanı, kat dışı eşik, katmanlı bootstrap, onay eki). **Aktarılamaz:** IEEE14 doğrulama sonuçlarına bakarak seçilmiş eşikler, hiperparametreler, kol ya da görünüm seçimleri. IEEE39 modelleme sözleşmesi bu ayrımı kendi sapma tablosunda gösterir.
- **DSA girdisi:** IEEE14 A-M1-2 kararının karşılığı q_B39 = x̂ (77) + telemetri (20); kesin seçim o sözleşmede.
- **Saldırı tespiti:** hedef `c_A` (A-M1-1); J-χ² ve en büyük \|r_N\| taban çizgileri; "yalnız `mask_avail`" taban çizgisi; %5 temiz yanlış alarm çalışma noktası.
- **IEEE14 M1-a kartının yapısı** (yükleme katmanı bölme kilidi, kayıt düzeyi birim, kat dışı eşik, katmanlı grup bootstrap, onay eki) şablon olarak kullanılır; IEEE14 M1-a'nın doğrulama sonuçları IEEE39 tasarımını yalnız yukarıdaki aktarım kuralının izin verdiği ölçüde (hata düzeltmesi, yöntem yapısı) etkiler.
- İki sistemin sonuçları ayrı raporlanır; birleşik iddia yapılmaz (v0.2 §13).
- **Sistemler arası tespit edilebilirlik iddiası yapılmaz** (göreli gürültü IEEE39'da ≈ 17 kat küçüktür; §6.6).
- **Üçüncü zorunlu taban çizgisi (Fable N7):** bileşik, κ başına eğitimde seçilen en iyi tek değişken (§4.2 B2 dondurmasının tamamlayıcısı).
- **Güç mirası:** A39-6 (b) seçilirse §1.1'deki "betimleyici karşılaştırma" kuralı M-39 sözleşmesini bağlar.
- Saldırı tespiti katmanlamasında `stealth_pass_cal` kullanılır.

## 13. Riskler

| Risk | Etki | Önlem |
|---|---|---|
| A10 düzeltmesi başka yolları bozar | Oturma raporu ya da (dolaylı) çekirdek davranışı | Kod sınamasının tamamı yeniden; T13 statik ve S1 CCT gerileme kanıtı; CCT yolu değişmez |
| D2 eşiğinin yapısal tetiklenmesi | S-b39 durur | A39-2 yapısal ölçümle veriden önce |
| Pilotta S* kısıtı sağlanmaz ya da 3'ten az κ kalır | Birincil analiz yapılamaz | v0.2 §5.3 kural 6: durur, kullanıcıya gidilir |
| C2-R ailesi boş kalır | C2-R analizi yapılamaz | A39-1; sonuç ne olursa raporlanır |
| C3 kabulü %50'nin altında | S-b39 durur | Göreli kural + kod sınamasında önceden ölçüm; eşik değiştirilmez |
| Koşullanma (1e10) DoS altında kestirimi bozar | `nonconv` ve gözlemlenemez artar | T16, gözlemlenebilirlik eşiği, `nonconv` ayrı raporu |
| 9 test grubu | Geniş aralıklar | Raporlarda açıkça; genişletme yalnız pilottan önce ön kayıtla |
| Bellek | Koşu kesilir | §9 süreç kuralı; sürdürme |
| Büyüklük dağılımlarının sistemler arası farkı | Yanlış karşılaştırma | Raporda ‖a/σ‖ ve olay dağılımları sistem başına |

## 14. Değişiklik izi

**v0.1 → v0.2 (gate turu 1: BLOCK):** B1 §2.1 sapma tablosu ve yetki sırası; B2 §6.5 A39-2 seçenekleri (yapısal gözlemlenemezlik ölçümü, (c) seçeneği, (a) için %20 eşiği) ve §11; B3 §6.3 jeneratör sınırları tablosu, bara 31 ve 39 Q_gen; B4 §2.2 uygulama kararları 1–12; B5 §4.1 A10 ölçütü ve gerileme kanıtı. N1 §6.2 notları; N2 §6.3 kural değişikliği yolu ve Q0 < 0; N3 §7 yeni şema dosyası, 11/12 alan, 3 negatif; N4 §6.6 r_N notu; N5 §9 süre ve bütçe; N6 §6.6 S-T örnekleri; N7 v0.2 SHA; N8 §4.2 A1 sayımı; N9 §11 A39-4; N10 §12; N11 §5.2 tohum listesi; N12 §4.1, §4.2 ve §13.

**v0.2 → v0.3 (gate turu 2: BLOCK, yalnız B6):** B6 §6.5 tek eşik ilkesi (yapısal oranın 2 katı, N-1 dahil, veriden önce), yeni yapısal tablo, ön ölçüm sonrası yol; §11 A39-2. N1 §2.2 madde 7 oranlı tanım ve beklenen örneklem; N2 §2 durdurma satırı ve §5.2 T7; N3 K6 satırı; N4 §6.2 ek olgu ve §6.6 S-T12 örnekleri; N5 §12; N6 §11 A39-4 takvim notu.

**v0.3 → v0.4 (gate turu 3: BLOCK, yalnız B7):** B7 §6.5 durdurma maddesi tek ilkenin eşikleriyle ((a) %25, (b) %5, (c) %15); N8 §2.2 madde 7 beklenen örneklem ≈ 13–15 bin.

**v0.4 → v0.5 (Fable incelemesi, kullanıcı isteğiyle):** B1 §1.1 istatistiksel güç ve A39-6; B2 §4.2 kritik makine dondurması, §2.1 S4, A39-7; N1 §6.6 göreli gürültü ve DSA etkisi payı, §12; N2 `stealth_pass_cal` (§6.6, §7, §12); N3 §6.2 yapısal üst sınır; N4 ön ölçüm yolu en çok bir kez; N5 §4.2 çözücü örüntüsü; N6 §4.1 olay zamanı doğrulaması ve §4.2 A10 pilotta; N7 §12 üçüncü taban çizgisi; N8 §9 RSS; N9 §6.3 QMIN/QMAX tanımı ve §4.2 çift tablosu bootstrap.

**v0.5 → v0.6 (gate turu 5: BLOCK):** B8 §12 `p_crit_frozen`; B9 §4.2 sayım birimi, baskınlığı olmayan κ'nın S* dışı kalması, yedek değişkenin pilot eğitimde seçilip dondurulması ve aday listesi; B10 §6.2 ön süzgeç kararı kesin (eklenmez), kapı cümlesi silindi. N1 §1.1 MDE 0,11–0,17, 120 grupla 0,08–0,12; N2 A39-6(a) bağlayıcılık kartı, bölme dosyası düzeni, hesap; N3 `stealth_pass_cal` m tanımı.
