# IEEE39 sözleşmesi değişikliği S8: T16'da başlangıçları durum uzaklığıyla sınıflama (taslak)

**Durum:** TASLAK, 11 Kasım 2026, kök ajan; gate'e girmedi.
- **Kullanıcı kararı [K, 11 Kasım 2026]:** "(i) S8 değişikliği". Bu, B4a gate'inin (Opus) önerdiği yoldur; seçenekler ve tanı DURUM'da "B4a: S-b39 duman" başlığındadır.
- **Dondurma:** gate PASS ve §6'daki kullanıcı teyitlerinden sonra `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md` adıyla dondurulur.
- **Kapsam:** S7'nin (`on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md`, SHA `6ca1bb35…`) §2 maddeleri 2–5'i değiştirir. S7'nin geri kalanı yürürlükte kalır: başlangıçlar, anahtarlar 406/408, c_max = %1, n_starts tanımı, tavan kuralı, rapor düzeyinde `multimin`, x̂'in değişmemesi ve bağımsız denetim.
- **Yetki:** hiçbir koşuyu yetkilendirmez.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Sorun [S]

S-b39 duman koşusunda (`runs/ieee39_static_b_smoke_1e2ab319`, 10 Kasım) T16 düştü (`core_pass` false). Gate'in tanısı:

- **Olay.** `b:g5_d3_loadstep3:2:D1` kaydının iki bozulmuş başlangıcı, J'si düz başlangıç çözümüyle eşit (göreli ΔJ ≈ 1e-13) ama bara 34'te farklı bir x̂'e yakınsadı: max|Δx̂| = 0,267.
- **Bara 34'ün durumu.** Bara 34 radyaldır; yalnız Line_42 transformatörüyle bağlıdır. DoS yalnız iki kritik kanal bıraktı: P34 ve Pf[20-34].
- **İki kök.** V34 bu iki kanala yalnız transformatör I²r kaybı üzerinden bağlanır. Bu yüzden iki denklemin iki gerçek kökü vardır ve ikisi de ölçümlere tam uyar: (θ34, V34) = (−0,0726; 1,1433) ve (−0,0426; 0,8762). J eşittir; minimumlar yalıtılmıştır, J profili çift kuyuludur.
- **S7'deki boşluk.** S7 ayrık minimumu yalnız |ΔJ| > tol_J ile tanır. Eşit J'li gerçek bir alternatif kökü "aynı havza" sayar ve 1e-4 çekirdek ölçütünde düşürür.
- **İkinci mekanizma [E].** Duman verisinde 13 kayıtta saklanan x̂'te bir radyal baranın açısı 2π'nin tam katı kadar kaymış. Fiziksel durum aynıdır: h farkı ≤ 1,5e-13 ve J eşittir. Ancak S7 altında bu da T16'yı düşürebilir.
- **Kod hatası yok.** Kayıt sözleşme §6.5'e göre doğru biçimde gözlemlenebilir sayıldı. Audit aynı sonucu bağımsız olarak üretti.

## 2. Yeni sınıflama (S7 §2 maddeleri 2–5'in yerine) [Ö; dondurulunca K]

1. **Açı farkı mod 2π.** Her yakınsamış bozulmuş başlangıç için durum farkı hesaplanır. Açı bileşenleri 2π modunda karşılaştırılır: Δθ, (−π, π] aralığına sarılır. Gerilim bileşenleri doğrudan karşılaştırılır. d = max|Δx̂|.
2. **Aynı çözüm.** d < 1e-4 ise başlangıç saklanan x̂'i yeniden üretmiştir. Eşik S7'deki 1e-4'tür.
3. **Alternatif çözüm.** Aynı çözüm olmayan her yakınsamış başlangıç alternatif sayılır. J'ye göre üç etiketten birini alır:
   - `alt_low`: J_sars < J_düz − tol_J;
   - `alt_high`: J_sars > J_düz + tol_J;
   - `alt_equal`: |J_sars − J_düz| ≤ tol_J.

   tol_J S7'deki gibidir: 1e-6 · max(1, J_düz).
4. **2π sayımı.** Ham farkı 1e-4'ü aşan ama sarılmış farkı aşmayan başlangıçlar `wrap_only` olarak ayrıca sayılır. Bunlar aynı çözümdür.
5. **Çekirdek ölçüt (aşama düzeyinde).** En az bir başlangıç aynı çözümdür.
6. **Tavan.** alt_low + alt_high + alt_equal ≤ ⌊c_max · n_starts⌋. c_max = %1 ve n_starts tanımı S7'deki gibidir.
7. **Geçme.** T16 geçer ⇔ çekirdek ∧ tavan. Tavan aşılırsa `success = false` olur ve karar kullanıcıya gider.
8. **Rapor alanları.**
   - S7'deki alanlar korunur.
   - Yeni alanlar: `alt_low`, `alt_high`, `alt_equal`, `wrap_only`, `n_same_solution`, `max_diff_same_solution` (sarılmış), `alt_records` (kayıt kimliği ve etiket).
   - Uyum için `multimin_low`/`multimin_high` = `alt_low`/`alt_high` olarak yazılır.
   - Bütün alanlar rapor düzeyindedir. Kayıt şeması değişmez.
9. **Bağımsız denetim.** `audit_static39` aynı sınıflamayı yeniden hesaplar. Farklı bir sonuç denetimi düşürür.

**Gerekçe (yapısal, ölçülen sayıdan bağımsız).** T16'nın amacı kestirimin yeniden üretilebilirliğidir. İki çözümün "aynı" olup olmadığı durum uzayında tanımlanır, amaç fonksiyonu değerinde değil. Kritik kanallarda ölçüme birebir uyan birden çok kök J'yi değiştirmez. Açılar fiziksel olarak 2π periyodiktir. c_max ve 1e-4 değişmez.

## 3. Saklanan x̂ ve açı sarma [K önerisi, kullanıcı teyidi §6]

- Saklanan x̂ değişmez. Kayıt ve dışa aktarım aynen kalır (S7 §8).
- Açıların (−π, π] aralığına sarılması M-39 ön işlemesine bırakılır. Veri kartına şu not yazılır: "x̂ açıları sarılmamış saklanır; ≈ %0,07 kayıtta radyal bara açısı 2π katı kaymıştır [E, duman]; modelleme öncesi sarılmalıdır."
- Veri kartı ayrıca şunu söyler: radyal baralarda V yerel olarak zayıf tanımlıdır; dumanda sd 0,45 pu'ya kadar çıktı [E]. `observable = 1` yerel bir ölçüttür (§6.5) ve x̂'in küresel tekliğini garanti etmez.

## 4. Kod, sürüm ve kilitler

**Kod değişikliği.**
- `static39.t16_decide` ve `t16_run`, `audit_static39.t16_recompute` S8'e uyarlanır.
- `code_test_static39` sentetik vakaları:
  - eşit J'li alternatif (tavanın içinde → geçer; tavanı aşarsa → kalır);
  - 2π alias'ı (`wrap_only`, aynı çözüm);
  - alt_low ve alt_high;
  - hiç aynı çözüm yok (kalır).
- Onay eki S8 SHA'sını taşır (`s8_sha256`). `verify_annex` ve `write_lock39` buna göre güncellenir. `verify_locks39` FROZEN listesine S8 eklenir.

Ardından kod gate'i ve C2'nin yeniden koşusu gelir.

**Yeni sürüm8.** `static39.py` sürüm özetine girer. Bu yüzden S-a39 duman ve üretim yeni sürümle yeniden koşulur ve yeni bir Sa39 kilit eki yazılır.

**Eski Sa39 kilit eki.** Mevcut `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json` (`626fb6f1…`, sürüm 1e2ab319) değiştirilmez ve **kanıt olarak kalır** (AGENTS kural 2).
- Yeni ekler sürüm8 son ekli dosyalara yazılır: `analiz_kumesi_kilidi_ieee39_ek_Sa39_<v8>.json` ve `…_Sb39_<v8>.json`.
- `static39` ve `verify_locks39` geçerli sürümün dosyasını kullanır.
- Eski dosya DURUM'da "geçersiz kılındı (S8, sürüm 1e2ab319)" olarak kaydedilir.
- Eski S-a39 ve S-b39 duman klasörleri de kanıt olarak kalır.

**Kartlar.** Sa39 ve Sb39 kartları (kart P12'ye göre) yeni sürüm8, S8 ve yeni kilit adlarıyla yeniden gate'ten geçer. Dondurulmuş kartlar değiştirilmez; yeni sürümleri `_v2` adıyla dondurulur. B3a, B3 ve B4a yinelenir.

**Maliyet [Ö].** TDS yok. Hesap süresi ≈ 2 sa (C2 12 dk; S-a duman 4 dk ve üretim 20 dk; S-b duman 67 dk). Gate'lerle birlikte ≈ 1 gün.

## 5. Kanıt sınırı ve şeffaflık

- **Tanının kökeni.** Tanı, eğitim bölmesindeki S-b39 duman verisine (20 grup) ve gate'in salt okunur yeniden kurulumuna dayanır. Yaygınlık sayıları [E]'dir: 7 eşit J'li cep ve 13 açı kayması.
- **Kuralın bağımsızlığı.** Kural bu sayılara bakılarak ayarlanmadı. Değişen tek şey "aynı çözüm" tanımıdır; eşikler değişmez.
- **Sözleşme :225 ve :258.** Bu iki satırdaki "en çok bir kez" yolları C3 kabulü ve durdurma eşikleri içindir; T16 bu yolların kapsamında değildir. S7 ve S8 ayrı sözleşme değişiklikleridir; her biri gate'ten geçer ve kullanıcı kararıyla yürürlüğe girer.
- **Olasılık [E].** Üretimde tavan aşımı için 200 çekilişte en az 3 cep kaydı gerekir. Bunun olasılığı ≈ 6e-5'tir.

## 6. Kullanıcı teyidi gereken noktalar

1. **Açı sarma ve x̂ (§3).** Saklanan x̂ değişmez; sarma M-39 ön işlemesinde yapılır. Öneri: evet.
2. **Eski Sa39 kilit ekinin kanıt olarak kalması ve sürüm son ekli yeni kilit adları (§4).** Öneri: evet.
