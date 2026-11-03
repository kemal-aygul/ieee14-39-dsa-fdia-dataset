# Veri Üretimi Tanımları — IEEE39 eki v0.1 (taslak)

**Durum:** Taslak v0.1, 1 Kasım 2026. Gate turu 1: BLOCK (B1–B6). Olgusal düzeltmeler (bara 5, 0,365 pu etiketi) işlendi; B1 (κ başına etiketin tek değişkenle ayrılması) kullanıcı kararını bekliyor, B2–B6'nın geri kalanı o karara göre yazılacak. Veri üretilmedi; bu belge hiçbir benzetimi yetkilendirmez.

**Bağlam:** IEEE14 kümesi tek kritik makineyle sınırlı (`VERI_URETIMI_TANIMLARI_v1.md` §6.4). IEEE39 bu sınırın ötesine genellemeyi sınayacak ikinci sistemdir. IEEE39'da veri üretme kararı IEEE14 sonuçlarından sonra verilecekti. Kullanıcı kararı [K, 1 Kasım]: benzetimsiz hazırlık şimdi yapılsın; arıza tasarımı için "arıza başına etiket" seçeneği (aşağıda §5) esas alınsın. Bu belge o kararı bağlamaz; üretim ayrıca onaya bağlıdır.

**Kanıt etiketleri:** IEEE14 belgesindekilerle aynı: [R] rehber, [K] kullanıcı kararı, [Ö] önerilen yöntem / varsayım, [E] keşif ölçümü, [S] ölçülmüş sonuç (koşu yolu ile), [A] açık karar.

## 1. Ana belgeyle ilişki

Sistemden bağımsız kurallar, dondurulmuş IEEE14 tanımlarından aynen alınır: `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` (SHA `1f5ce8d0…`). Aşağıdaki tablo neyin devralındığını ve neyin bu ekte yeniden tanımlandığını gösterir. Çelişkide bu ek IEEE39 için geçerlidir.

| Konu | IEEE14 belgesi | IEEE39 |
|---|---|---|
| Varsayımlar V1–V6 | §2 | Aynen |
| CCT araması (ikili arama, [20; 500] ms, tolerans 5 ms, yeniden deneme sırası, başarısız deneme sınır üretmez, 180° COI ölçütü, `unstable_then_fail`) | §6.2 | Aynen |
| Etiket kuralları (1 = güvenli; `cct_hi ≤ θ`; 1 µs nicemleme; θ'da doğrudan iyileştirme; marj; sansür) | §6.3 | Aynen; κ başına uygulanır (§5) |
| θ = 250 ms (15 periyot), θ_s = 200 ms (12 periyot); kayıt birimi periyot | §6.3 | Aynen (vaka 60 Hz) |
| Grup bazlı bölme kuralı, bant katmanlaması | §11 | Aynen; yeni tohum (§9) |
| Kabul testleri T1–T16, `audit_raw.py`, ham T13/T15 kayıtları | §12 | Aynen; boyutlar değişir |
| Koşu kartı yapısı, durdurma koşulları, sürdürme, köken alanları | §13.2 | Aynen; sayılar §10'da |
| İşletme noktası, olay kataloğu, ölçüm modeli, SSE boyutları, saldırı kanalları, arıza seti, maliyet | §4–§9 | **Bu ekte** |

## 2. Vaka ve ortam

| Öğe | Değer |
|---|---|
| Vaka | ANDES `ieee39/ieee39_full.xlsx`, SHA-256 `9c2048dc94201ee48ffe816de65d53831fa1f4b0e7fdf32f24c50f1017edcfe5` [E] |
| Sistem | 39 bara (28'i 345 kV), 46 dal (12'si transformatör), 19 PQ yükü (toplam 58,56 pu P, 17,35 pu Q; 100 MVA tabanı), 9 PV + slack (bara 39, dış şebeke eşdeğeri, M = 1.199), şönt bara 4 ve 5, 60 Hz [E] |
| Dinamik modeller | GENROU × 10, TGOV1N × 10, IEEEX1 × 10, IEEEST × 10 [E] |
| Vakadaki olay | `Toggler_1` (t = 12 s jeneratör açma): bellekte kapatılır, vaka dosyasına yazılmaz |
| Adım | h = 1/120 s. [E] h = 1/30 s'de arızasız benzetim bitişte "time step reduced to zero" ile çıkış 1 verdi |
| Veri uyarısı | ANDES 9 GENROU'da `xl ≤ xd2` tipik sınır uyarısı veriyor; vaka verisi olduğu gibi kullanılır |
| Hat sınırı | `rate_a = 0`; hat yüklenmesi denetlenemez, dal akışları kaydedilir (IEEE14 ile aynı) |
| Kod | IEEE14 çekirdeği (`gen_core.py`) dondurulmuştur. IEEE39 için ayrı çekirdek `generator/gen_core39.py` ve sürücü `generator/full39.py` yazılır. Ortak kısımlar kopyalanır, kaynak SHA'sı kayda geçer |

## 3. İşletme noktaları

Fizibilite taramasının (`IEEE39_FIZIBILITE.md`, v2) kuralları esas alınır. O taramada 40 noktanın 40'ı arızasız benzetimi geçti ve TGOV1N ayarlaması hiç olmadı [S, `runs/feas39_v2/`].

| Konu | Tanım | Kaynak |
|---|---|---|
| Yük | Ortak α ~ U[0,80; 1,05], P ve Q birlikte; bara başına ±%5. Bant katmanlaması: [0,80; 0,883), [0,883; 0,967), [0,967; 1,05] | [Ö]; fizibilite aralığı |
| Dağılım | Her PV için p ~ U[0,55; 1,00] × pmax (vaka pmax). Alt sınır TGOV1N VMIN'in çok üstündedir | [Ö]; fizibilite |
| Slack penceresi | P_slack ∈ [3; 9] pu. Ön süzgeç: kayıplar ≈ %1 | [Ö]; fizibilite |
| Gerilim | Bütün baralar [0,90; 1,10] pu. [E] fizibilitede 1,00–1,085 pu | [Ö] |
| Q sınırları | Vaka değerleri (PV qmax/qmin). IEEE14'ten farklı olarak vaka değerleri gerçekçi büyüklüktedir. MATPOWER `case39` ile karşılaştırma açık (B-A3) | [Ö][A] |
| Q politikası | `PV.pv2pq = 1` | IEEE14 ile aynı |
| Geçerlilik | Güç akışı yakınsar → sınırlar → dinamik başlatma; TGOV1N VMAX/VMIN değişirse ret → 5 s arızasız benzetim, max\|δ(t)−δ(0)\| < 0,1° ve max\|ω−1\| < 1e-4 | IEEE14 §4; fizibilitede eşik 1° idi, burada IEEE14 eşiği uygulanır |
| Çapa | 60 yük seviyesi × 5 dağılım = 300 çapa (grup başına 8 aday, ilk 5 geçerli) | [Ö] |

## 4. Fiziksel olaylar

IEEE14 §5 ile aynı yapı: çapa başına 1 kayma, 3 yük basamağı, 1 N-1.

| Olay | IEEE39'a uyarlama |
|---|---|
| Kayma | α ×U[0,98; 1,02] (α aralık dışına çıkarsa yeniden), bara ×U[0,99; 1,01], PV + N(0; 0,05) pu, aralık dışına düşerse yeniden. PV gürültüsü IEEE14'teki 0,01 pu yerine 0,05 pu'dur, çünkü jeneratörler 6–8 kat büyüktür [Ö] |
| Yük basamağı | 19 yük barası × {10, 25, 50, 100} MW × ±. Azalış ≤ %80, artış ≤ %100 bara yükü. Büyüklükler sistem ölçeğine göre büyütüldü (toplam yük 5.856 MW, IEEE14'ün ≈ 26 katı) [Ö] |
| N-1 | 46 dal − 11 ada oluşturan dal (Line_22 (16–19 hattı), Line_35–37 ve Line_40–46 (transformatörler)) = 35 dal [E]. κ dalı açık olan nokta o κ için `kappa_incompatible` alır |
| Oturma doğrulaması (A10) | IEEE14 §5 ölçütü; koşu başına 20 olay (100 MW yük basamağı ve büyük N-1) |

## 5. Olası arızalar ve etiketler (arıza başına etiket) [K][Ö]

**Tasarım:** Birden çok κ kullanılır ve her κ'nın etiketi ayrı tutulur. Öğrenilmiş DSA, κ'yı girdi olarak alır: ŷ = Fψ(q, τ, κ) [R §10]. Birincil hedef κ başına etikettir. Sistem etiketi (herhangi bir κ güvensizse güvensiz) yalnız raporlanır, birincil hedef değildir. Neden: fizibilitede beş κ'nın birleşik sistem etiketi %80 güvensizdi; κ başına payları ise %22,5–47,5 [S, `runs/feas39_v2/eval.json`].

**Arıza tanımı:** Üç fazlı kısa devre, t_f = 1,0 s, **xf = 0,001 pu**, rf = 0. Temizleme anında arıza kalkar ve κ dalı açılır. Neden xf = 0,001: Tek noktalı tanı ölçümü [E, 4 TDS; Line_17@10, α 1,047]: xf = 0,01 arıza barasında 0,365 pu kalan gerilim bıraktı. xf = 0,001 ile 40 noktalık taramada ortanca kalan gerilim 0,056 pu oldu (%5 / %95: 0,037 / 0,186) [S, `runs/feas39_v2/probes.jsonl`]; IEEE14'teki 0,05 pu ile eşleşiyor.

**Aday κ'lar** (fizibilite F1 ölçütüne uyanlar; 40 nokta, θ = 250 ms) [S]:

| κ | Dal | Güvensiz pay | Kararsız denemelerde kritik makine |
|---|---|---|---|
| Line_17@10 | 10–13 | %47,5 | 32 (16), 31 (3) |
| Line_3@2 | 2–3 | %40 | 30 (9), 37 (7) |
| Line_4@2 | 2–25 | %32,5 | 30 (13) |
| Line_11@6 | 6–7 | %25 | 31 (7), 32 (3) |
| Line_30@25 | 25–26 | %22,5 | 37 (9) |

**Seçim kuralı (önceden kayıtlı) [Ö]:** Her kritik makine için, o makinenin en sık kritik makine olduğu aday κ seçilir. Eşitlikte o makinenin payı en büyük olan alınır. Fizibilite verisine uygulanınca:
- 30 → Line_4@2 (13/13);
- 31 → Line_11@6 (7/10);
- 32 → Line_17@10 (16/19);
- 37 → Line_30@25 (9/9).

**Önerilen küme: 4 κ** (Line_4@2, Line_11@6, Line_17@10, Line_30@25). Dört farklı kritik makineyi kapsar. Line_3@2 yeni bir makine eklemez.

- **Pilotta yeniden denetim:** Her κ, pilot eğitim gruplarında belirli etiket ≥ %95 ve güvensiz pay [%10; %90] koşulunu sağlamalıdır. Sağlamayan κ çıkarılır ve raporlanır; yerine aday eklenmez.
- **Kritik makine çeşitliliği:** Her κ için `crit_gen` dağılımı raporlanır.
- **Tek değişkenli ayırıcılık:** Her κ için raporlanır (IEEE14 §6.4'ün karşılığı). Fizibilitede birleşik etiket için en güçlü tek değişken Pg32, 0,848 idi.

**κ sayısı kullanıcı kararıdır** (B-K1, §10): 3, 4 ya da 5. Maliyet κ sayısıyla doğrusal artar.

## 6. Ölçüm modeli ve SSE

| Grup | Kanal | Saldırılabilir |
|---|---|---|
| Bara gerilimi | V, 39 bara | Evet |
| Enjeksiyon | P, Q; sıfır enjeksiyonsuz 27 bara × 2 = 54 | Evet |
| Sanal ölçüm | Sıfır enjeksiyonlu 12 bara (1, 2, 5, 6, 9, 10, 11, 13, 14, 17, 19, 22) × P, Q = 24; σ = 1e-4. Bara 5'te yalnız şönt var; devralınan h(x) şöntü ağ modeline kattığı için enjeksiyonu sıfırdır | Hayır |
| Dal akışı | P, Q; gönderen uç, 46 × 2 = 92 | Evet |
| Jeneratör telemetrisi | P, Q; 10 × 2 = 20; SSE dışında | Evet (A8 ile) |

- **WLS kümesi:** 39 + 54 + 24 + 92 = 209 kanal. Durum boyutu n = 2 × 39 − 1 = 77. Fazlalık 209 / 77 ≈ 2,7 (IEEE14: 82 / 27 ≈ 3,0). Gözlemlenebilirlik ve rank kod sınamasında doğrulanır [A].
- **Toplam z boyutu:** 39 V + 39 P + 39 Q + 46 Pf + 46 Qf + 10 Pg + 10 Qg = 229. Sıfır enjeksiyonlu baraların P ve Q'su sanal ölçümdür.
- **σ:** IEEE14 ile aynı taslak değerler. A6 iki sistem için ortak kapanır.
- **SSE:** IEEE14 §8 ile aynı (WLS Gauss-Newton, düz başlangıç, T16).
- **Gürültü örneği:** Nokta başına 4.
- **RTU:** Bara başına bir RTU. Bara gerilimi, enjeksiyonu ve o baradan çıkan dal akışları aynı RTU'dadır.

## 7. Siber türevler

IEEE14 §9 ile aynı aileler (C1, C2, C2o, C3, D1–D3) ve erişim modelleri (tam erişim; 3–4 rastgele RTU; V güvenli). Sinsi saldırılarda hedef 1–3 bara seçilir; sanal ölçümler korunur. A8 (C3 ve telemetri tutarlılığı) ve A9 (DoS) iki sistem için ortak karardır.

## 8. Kayıt şeması

- IEEE14 §10 ile aynı alan adları ve rolleri kullanılır.
- Boyutlar farklıdır: `z` 229, `x_hat` 77, `r` / `r_N` 209.
- Ayrı şema dosyası `feature_schema_ieee39.json` yazılır. Aynı izin ve yasak listeleri kullanılır.
- κ başına etiket alanları κ eki taşır, örneğin `y_star__Line_17@10`. Bu alanlar yasak listesine eklenir.
- `kappa_id` artık sabit değildir; özellik rolündedir [R §10].

## 9. Bölme

- IEEE14 §11 kuralları uygulanır: 60 grup; bant başına 12 / 3 / 2 / 3; grup = yük seviyesi.
- Yeni tohum: **20261104**. Bölme dosyası `on_kayit/split_assignment_ieee39.json` olarak, pilottan önce ve bu belge gate PASS aldıktan sonra kaydedilir; SHA-256 değeri kayda geçer.
- Pilot yalnız eğitim gruplarından yapılır.

## 10. Maliyet, pilot ve kullanıcı kararları

[E] Hız: fizibilitede ≈ 1,2 s/TDS (6 süreç). Arama başına ≈ 9 TDS varsayılır (IEEE14 κ1 ölçümü); IEEE39 için ölçülmedi. Kestirimler doğrulanmadı.

| Adım | Kapsam | TDS (kestirim) | Süre |
|---|---|---|---|
| Kod sınaması | 1 çapa + 5 komşu × 4 κ, T15, T13, rank ve gözlemlenebilirlik | ≈ 300 | ≈ 10 dk |
| Pilot | 6 eğitim grubu, ≈ 150 nokta × 4 κ = 600 arama | ≈ 5.700 | ≈ 2 sa |
| Tam üretim, 60 grup | (1.500 + 50 N-1) × κ arama | 3 κ: ≈ 44 bin; **4 κ: ≈ 58 bin**; 5 κ: ≈ 72 bin | ≈ 15 / **19** / 24 sa |
| Ek 60 grup (isteğe bağlı) | Aynı | Aynı | Aynı |

**Kullanıcı kararları (açık):**

| # | Karar | Seçenekler | Öneri |
|---|---|---|---|
| B-K1 | κ sayısı | 3 / 4 / 5 | 4 (her kritik makineye bir κ) |
| B-K2 | Grup sayısı | 60 / 120 (IEEE14 gibi ek koşuyla) | Önce 60. Ek koşu, pilottan önce ön kayıtla karar verilir |
| B-K3 | Üretim zamanı | IEEE14 statik adımı ve ilk sonuçlardan sonra / daha önce | IEEE14 ek koşusu bittikten sonra kod sınaması ve pilot |

**Açık işler:**

| # | Konu | Ne zaman |
|---|---|---|
| B-A1 | Fizibilitedeki çökme (çıkış 139, 147. denemeden sonra) | Kod sınamasından önce yeniden üretilmeye çalışılır; sürücü sürdürme ve kayıt ile korunur |
| B-A2 | Gözlemlenebilirlik ve WLS rank (209 × 77) | Kod sınaması |
| B-A3 | Q sınırlarının MATPOWER `case39` ile karşılaştırması | Pilottan önce |
| B-A4 | Yük basamağı büyüklükleri ve kayma gürültüsü (ölçek uyarlaması) | Pilotta ayırt edilebilirlik raporu |
| B-A5 | CCT arama aralığı [20; 500] ms'nin IEEE39 için yeterliliği (`above_range` payı) | Pilot |
| B-A6 | κ başına arama süresi ve hız | Pilot; tam üretim kestirimi yenilenir |

## 11. Sınırlar

- Aday κ'lar ve seçim kuralı 40 noktalık fizibilite verisine dayanır. Küme pilotta yeniden denetlenir.
- θ'nın literatür yorumu (yedek koruma + pay) 345 kV iletim için de geçerlidir. Türk yönetmeliğinin 140 ms değeri 400/154 kV içindir; vaka 345 kV ve 60 Hz [Ö].
- IEEE39 sonuçları IEEE14 ile aynı yöntemle üretilir, ama veri kümeleri ayrıdır ve birleştirilmez.
