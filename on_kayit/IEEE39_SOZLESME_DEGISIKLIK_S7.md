# IEEE39 sözleşmesi değişikliği S7: maskeli WLS'de çoklu yerel en küçük ve T16

**Durum:** dondurulmuş, 8 Kasım 2026. Gate (Opus) tur 1 BLOCK, tur 2 PASS. Kullanıcı kararı [K, 8 Kasım 2026, "Kararlar için öneriler Seçenekler uygundur"]: payda §2 madde 5, tavan ⌊c_max · n_starts⌋, c_max %1. Gate'ten geçen taslak `plan_taslak/IEEE39_SOZLESME_DEGISIKLIK_S7_taslak.md` (SHA `9b7c5b49cae8fa4198101f654e39d86316b39ee55ccb309563deed0a406e6cf5`); bu dosya ondan yalnız bu durum bloğu ve başlıktaki "(taslak)" ibaresiyle ayrılır.
- Dondurulmak için gate PASS gerekir; kullanıcının c_max kararı verildi (§4, [K]: %1).
- Dondurulunca `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md` adını alır. S-a39 ve S-b39 onay ekleri SHA'sını `s7_sha256` alanında taşır (`static39.py` `verify_annex`).
- Kaynak: `plan_taslak/SONRAKI_ADIMLAR_FABLE_INCELEMESI.md` #1 (master Fable tur 2 PASS) ve tur 2 notu E2. Ayrıca `plan_taslak/IEEE39_STATIK_KOD_NOTU.md` [A-16].

**Ne yapar, ne yapmaz:**
- Yalnız IEEE39 statik adımlarındaki (S-a39, S-b39) **T16 geçme kuralını** değiştirir.
- Değiştirmediği tanımlar: saklanan x̂, `se_code`, `stealth_pass`, `stealth_pass_cal`, J, r_N. Değişmeyen kayıt kümesi ve parametreler: T16'nın 200 kaydı, kayıt başına 2 bozulmuş başlangıç, başlangıç dağılımı, anahtarlar 406 ve 408. Bunlar IEEE39 sözleşmesi §5–§8 ile Ek S / Ek S-b'deki hâlleriyle kalır.
- IEEE14 kayıtlarını, kilitlerini ve dinamik koşuları etkilemez.
- Hiçbir koşuyu yetkilendirmez.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Sorun [S]

T16, sözleşmede Ek S §6 ve Ek S-b §8'den aynen devralınır (`on_kayit/EK_S_STATIK_TEMIZ.md:136`, `on_kayit/EK_Sb_SIBER_TUREVLER.md:226`). Ölçütü şudur: "yakınsayanlarda en büyük fark < 1e-4".

Maskeli WLS'nin (`wls_masked`) amaç fonksiyonu dışbükey değildir. Bozulmuş bir başlangıç meşru olarak başka bir yerel en küçüğe yakınsayabilir.

- **Ölçülen vaka ve kökeni [E].** Kanıt bilimsel sonuç değil, keşiftir. Kaynak scratchpad'te bir "SAHTE dünya" duman koşusudur:
  - pilot eğitim noktalarından kurulmuş 120 gruplu sahte bir `points.json`;
  - `gen_core39` kalıbı (h/jac gerçek dosyanın kopyası; pilot noktalarında fark 0,0);
  - 194 saldırılı/DoS kaydı × 2 bozulmuş başlangıç.
  
  Bir D1 kaydında (151 mevcut kanal) bozulmuş başlangıç daha düşük J'li bir çözüme yakınsadı: J 66,65 yerine 66,08, max|Δx̂| = 0,183. Teşhis betiği scratchpad `t16diag2.py`'dir; artefakt SHA'sı yoktur. Kaynak: `IEEE39_STATIK_KOD_NOTU.md:89,93,116,148`.
- **Oran.** 1/776 şu iki ölçümün toplamıdır, ikisi de aynı 194 kayıtta: üretim anahtarıyla (408) 1/388, kod sınaması anahtarıyla (998, 17) 0/388 [E, tek olay]. Bu oranla S-b39'un 400 başlangıcında en az bir vaka olasılığının nokta tahmini ≈ %40'tır. Clopper–Pearson aralığı %1–%94'tür.
- **Sonucu.** Bugünkü kuralla tek bir vaka `success = false` üretir. Bu bir kod hatası değildir, ama 13–36 saatlik bir koşuyu durdurur. Ölçütü sonuca bakarak değiştirmek AGENTS kural 5'e aykırı olurdu. Bu yüzden kural koşudan **önce** yazılıyor.

## 2. Yeni T16 kuralı (S-a39 ve S-b39 için aynı) [Ö; dondurulunca K]

1. **Başlangıçlar.** Seçim ve bozulmuş başlangıçlar değişmez: 200 test dışı kayıt × 2; V ~ U[0,95; 1,05], θ ~ U[−0,1; 0,1] rad; anahtar 406 (S-a39) ve 408 (S-b39). Yakınsamayan başlangıç bugünkü gibi yalnız sayılır (`nonconv_from_perturbed`).
2. **J'nin hesabı.** Her yakınsamış bozulmuş başlangıç için J_sars hesaplanır. Saklanan düz başlangıç çözümü x̂ için de J_düz hesaplanır. İkisi aynı amaçla, aynı σ ve maskeyle hesaplanır: mevcut kanallar üzerinden Σ(r/σ)².
3. **Ayrı en küçük.** \|J_sars − J_düz\| > tol_J ise başlangıç ayrı bir en küçüğe inmiştir. Tolerans tol_J = 1e-6 × max(1, J_düz) olarak sabitlenir. Dayanak, `wls_masked`'in yakınsama toleransıdır (tol = 1e-6, `static_core39.py:128`); ölçülen vaka (ΔJ ≈ 0,57) bunun çok üstündedir.
   - Sayım **iki yönlüdür**: `multimin_low` (J_sars < J_düz) ve `multimin_high` (J_sars > J_düz).
4. **Çekirdek ölçüt (aşama düzeyinde, kayıt başına değil).** Aynı havzadaki başlangıçlar \|J_sars − J_düz\| ≤ tol_J olanlardır. Çekirdek ölçüt iki koşuldan oluşur:
   - en az bir aynı-havza başlangıcı vardır;
   - aynı havzadaki her başlangıçta max\|Δx̂\| < 1e-4'tür. Eski eşik aynen kalır.
5. **Tavan (tek kural).** Kural iki tanıma dayanır:
   - `n_starts` = 2 × (seçilen − skipped), nominal 400. `skipped`, x̂'i sonlu olmayan seçilmiş kayıtların sayısıdır ve raporlanır. Yakınsamayan başlangıçlar `n_starts`'a girer.
   - Geçme koşulu: **multimin_low + multimin_high ≤ ⌊c_max · n_starts⌋**. Örnek: c_max = %1 ve n_starts = 400 ise en çok 4 vaka; n_starts = 398 ise en çok 3 vaka.
   
   Yakınsamayan başlangıçların sınırsız olması oranı seyreltir (eski bir durum); bu ayrıca raporlanır. c_max §4'te sabitlenir.
6. **Geçme.** T16 geçer ⇔ çekirdek ölçüt ∧ tavan. Tavan aşılırsa `success = false` olur ve kullanıcıya gidilir. Eşik sonradan değişmez.
7. **Kayıt düzeyi alan yok (tur 2 notu E2'nin çözümü).** `multimin` yalnız **rapor düzeyinde** tutulur: `report.json` `tests.T16` altında `multimin_low`, `multimin_high`, `n_starts`, `skipped`, `allowed`, `multimin_rate`, `c_max`, `tol_J_rule`, `max_diff_same_basin`, `max_rel_dJ_same_basin` ve `multimin_records`.
   - `multimin_records`, ayrı en küçüğe inen kayıtların `record_id` listesidir. Havuz test dışıdır.
   - Kayıt şeması (1.3.0-39) ve özellik dışa aktarımı değişmez. Bu yüzden yasak listeye ekleme gerekmez.
8. **x̂ değişmez.** Saklanan x̂ düz başlangıç çözümü olarak kalır (sözleşme `:161`). Veri kartına şu not yazılır: "maskeli WLS'de başka yerel en küçük bulunabilir; T16 raporundaki `multimin_records` örneklemdeki vakaları listeler; x̂ düz başlangıç çözümüdür."
8a. **Kenar payının görünürlüğü.** Kazanç matrisinin koşul sayısı ≈ 1e10'dur (sözleşme `:165`). Bu yüzden C2 ve T16 raporu, aynı havzadaki başlangıçlar arasındaki en büyük göreli \|ΔJ\|/max(1, J_düz) değerini yalnız rapor olarak verir; tol_J'ye kalan pay böylece görünür.
9. **Bağımsız denetim.** `audit_static39.py`, T16'yı aynı seçim ve anahtarlarla bağımsız olarak yeniden hesaplar: havza sınıflandırması, sayımlar ve tavan. Rapordan farklı bir sonuç denetimi düşürür. Bugün denetçi T16'yı hiç hesaplamıyor.
10. **Kod sınaması.** `code_test_static39.py` sentetik vakaları içerir: aynı havza; düşük J; yüksek J; tavan aşımı; aynı-havza başlangıcı yok. C2 bu kodla koşar.

## 3. Uygulama

Kural şu dosyalara işlenir: `generator/static39.py` (`t16_run`, `C_MAX_T16`), `generator/audit_static39.py` ve `generator/code_test_static39.py`. Onay ekine zorunlu `s7_sha256` alanı eklenir.

Kod değişikliği C1′ olarak kod gate'inden geçer ve C2'den önce tamamlanır (plan v4 §5). `gen_core39.py`, `static_core39.wls_masked` ve `full39.py` değişmez.

## 4. Kullanıcı kararı: c_max [K, 8 Kasım 2026: %1]

c_max, S-a39 ya da S-b39 sonucu görülmeden ve C2'nin `s_t16_b` sonucu okunmadan önce **sabitlenir** (D2). Aşağıdaki tavan aşılma olasılıkları kesin binom hesabıdır, n = 400 [S, scipy]:

| Gerçek oran | P(> 4) (c_max %1) | P(> 8) (c_max %2) | P(> 0) (c_max 0) |
|---|---|---|---|
| %0,13 (nokta tahmini) | %0,02 | ≈ 0 | %41 |
| %0,5 | %5 | %0,02 | %87 |
| %0,7 | %15 | %0,2 | %94 |
| %0,72 (Clopper–Pearson üst sınırı) | %16 | %0,3 | %94 |
| %1 | %37 | %2 | %98 |

Seçenekler:

| Seçenek | c_max | Anlamı |
|---|---|---|
| **(a) önerilen — SEÇİLDİ [K]** | %1 (4/400) | Ölçülen oranın (≈ %0,13) yaklaşık 8 katı. Nokta tahmininde tavanı aşma olasılığı ≈ %0,02'dir. Güven aralığının üst ucunda bu olasılık ≈ %16'ya çıkar (tabloya bakınız). Aşılırsa bu, maskeli WLS'nin kayıtların kayda değer bir payında güvenilmez olduğuna işaret eder ve kullanıcıya gitmek doğru davranıştır |
| (b) | %2 (8/400) | Daha az durma riski; daha gevşek bir garanti |
| (c) | 0 | Bugünkü kuralın sıfır toleranslı karşılığı. Yine de iki yönlü sınıflandırmayı ve denetimi getirir; durma riski ≈ %40 kalır |

**Şeffaflık notu.** c_max'ın dayandığı kanıt (1/776) kod sınamasından ve S-b duman koşusundan gelir. Bunlar eğitim ve duman verisidir; kilitli S-a39/S-b39 sonuçlarına bakılmamıştır. c_max bu kanıtla bilgilendirilmiştir ve bu durum burada açıkça kayda geçer.

**EK60 §3(b) ile ilişki.** EK60 §3(b)'nin değişmezlik kuralı "bu genişletme kapsamında" dinamik üretim tanımları içindir. Statik adımın T16 kuralı ise IEEE39 sözleşmesi ve Ek S / Ek S-b'den devralınır. Bu yüzden S7 bir sözleşme değişikliği olarak yazılır. Dondurulunca `verify_locks39.py` FROZEN listesine eklenir (S6 emsali, N7).

## 5. Kanıt sınırı

- Oran kestirimi tek bir olaya dayanır.
- Tavan, çoklu en küçüğün kayıtların küçük bir payında görüldüğü varsayımına dayanır [Ö].
- Bu değişiklik T16'nın "kestirim tekrarlanabilirliği" anlamını aynı havza içine daraltır. Havza dışı davranış ayrıca raporlanır, gizlenmez.
