# IEEE39 fizibilite taraması — ön kayıt (1 Kasım 2026)

**Neden:** κ taraması (`KAPPA_TARAMASI.md`) IEEE14'te geçici kararlılık sınırını tek birimin (bara 1) belirlediğini gösterdi. Kullanıcı kararı [K]: IEEE39'a geçmeden önce küçük bir fizibilite taraması yapılsın.
**Soru:** IEEE39 vakasında, θ = 250 ms'de, birden çok arıza her iki sınıfı üretiyor mu? Sistem etiketi tek bir değişkene indirgenmeden kalıyor mu?
**Durum:** Ön kayıt; ölçütler koşudan önce yazıldı. Bu tarama veri üretimi değildir. Sonuç yalnız test sistemi kararına girdi olur.

## Vaka ve ortam

- Vaka: ANDES `ieee39/ieee39_full.xlsx`, SHA-256 `9c2048dc…edcfe5`. İçerik: 10 GENROU + TGOV1N + IEEEX1 + IEEEST; 60 Hz; 100 MVA.
- Vakadaki t = 12 s jeneratör açma olayı (`Toggler_1`) bellekte kapatılır. Vaka dosyasına yazılmaz.
- Keşif ölçümü [E]: Temel noktada arızasız 5 s benzetim, h = 1/120 ile çıkış 0, açı sapması 0. h = 1/30'da bitişte "time step reduced to zero" ile çıkış 1 alındı. Bu yüzden h = 1/120 kullanılır.
- Bilinen veri uyarısı: ANDES, 9 GENROU'da `xl ≤ xd2` tipik sınır uyarısı veriyor. Vaka verisi olduğu gibi kullanılır.

## Noktalar (40)

- **Yük:** α ~ U[0,80; 1,05], yük başına ±%5 sapma.
- **PV üretimi:** p_i ~ U[0,55; 1,00] × pmax_i.
- **Kabul koşulları:** slack P ∈ [3; 9] pu (100 MVA); bütün bara gerilimleri [0,90; 1,10] pu; `pv2pq = 1`; Q sınırları vaka değerleri.
- **Tohum:** 20261101.
- **Kuru örnekleme sonucu:** α 0,86–1,047 (ortanca 0,94); slack 3,1–8,6 pu; V 1,00–1,085 pu.
- **Arızasız benzetim:** 5 s. Nokta, şu üç koşul sağlanırsa geçerlidir:
  - çıkış 0;
  - açı sapması < 1°;
  - TGOV1N VMAX `TDS.init` sırasında değişmemiş.

## Aday arızalar (12)

Her jeneratörün yüksek gerilim barasında üç fazlı arıza (xf = 0,01), adı geçen dal açılarak temizlenir. Hiçbir açma ada oluşturmaz (kodda doğrulanır).

| κ | Yakın jeneratör |
|---|---|
| Line_3@2, Line_4@2 | 30 |
| Line_11@6, Line_12@6 | 31 |
| Line_17@10 | 32 |
| Line_21@16 | 33, 34 (19–20 kolu tek bağlantılı; arıza bara 16'da) |
| Line_27@22, Line_28@22 | 35 |
| Line_29@23 | 36 |
| Line_30@25 | 37 |
| Line_34@29 | 38 |
| Line_2@39 | 39 (dış şebeke eşdeğeri) |

## Deneme

- Her geçerli nokta ve κ için θ = 250 ms'de tek temizleme denemesi; benzetim t_f + t_cl + 5 s'ye kadar sürer.
- COI'ye göre açı sapması 180°'yi aşarsa sonuç "kararsız" olur. Kritik makine, sapmanın en büyük olduğu birim olarak kaydedilir.
- Başarısız denemede yeniden deneme sırası: h = 1/120 → 1/480 → 1/120 + 1 ms açma gecikmesi.
- **Maliyet:** 40 arızasız + 40 × 12 = 480 deneme = 520 TDS, artı yeniden denemeler. Bütçe sınırı 700 TDS; aşılırsa durur. Süre tahmini 15–30 dk (IEEE14'ten daha büyük vaka; ölçülmedi).

## Fizibilite ölçütleri (önceden kayıtlı)

| # | Ölçüt | Eşik |
|---|---|---|
| F0 | Arızasız benzetim geçme oranı | ≥ %80 |
| F1 | Uygun κ sayısı. Uygun κ: belirli etiket ≥ %95 ve güvensiz pay [%10; %90] | ≥ 4 |
| F2 | Uygun κ'ların kararsız denemelerinde kritik makine çeşitliliği | ≥ 3 farklı jeneratör |
| F3 | Uygun κ'ların hepsinden kurulan sistem etiketinin en güçlü tek değişkenli ayırıcılığı, max(AUC, 1 − AUC). Değişkenler: α, Pg × 10, Qg × 10, ΣP_PV | ≤ 0,90 |
| F4 | Yeniden denemeler sonrası başarısız deneme | ≤ %5 |

- **Hepsi geçerse:** IEEE39'a geçiş önerilir. Bunun için Tanımlar v2, gate denetimi, kod sınaması ve yeni pilot gerekir; her biri ayrıca onaya bağlıdır.
- **Biri bile geçmezse:** Otomatik karar verilmez; sonuç kullanıcıya götürülür.

## Sınırlar

- 40 nokta küçük bir örnek. AUC tahmini kaba, yaklaşık ±0,05.
- Tek deneme yalnız etiketi verir, CCT'yi vermez.
- Dağılım aralıkları fizibilite içindir. Tam tasarımda yeniden tanımlanır: slack penceresi, TGOV1N sınırları, Q sınırlarının kaynağı.

## Sonuç v1 (1 Kasım, ölçülmüş) — tasarım kusuru nedeniyle karar verdirmez

- **Koşu:** `generator/feas39.py`, çıktı `runs/feas39_v1/`. 520 TDS, 10 dk, 0 başarısız deneme. Arızasız benzetim 40/40 geçti; TGOV1N ayarı 0. Değerlendirme: `generator/feas39_eval.py` → `eval.json`.
- **Sonuç:** 12 κ'nın hiçbirinde 250 ms'de güvensiz örnek yok. Kararlı denemelerde en büyük sapmanın ortancası 50–97°. F1, F2 ve F3 geçmedi; F0 ve F4 geçti.
- **Tanı (ölçülmüş, 4 TDS):** xf = 0,01 pu, IEEE39'un güçlü şebekesinde katı bir kısa devre değil.
  - IEEE39, Line_17@10, α 1,047: arıza süresince arıza barası gerilimi ortalama **0,365 pu**. Aynı nokta ve κ'da xf = 0,0001 ile gerilim 0,005 pu'ya iniyor ve sistem 250 ms'de kararsız (sapma 1.843°).
  - IEEE14'te aynı xf = 0,01 ile arıza barası gerilimi 0,048–0,059 pu (bara 6 ve 1).
  - Yani v1, IEEE14'ten çok daha hafif arızaları sınadı. Sonucu IEEE39'un uygunluğu hakkında bilgi vermez.
- **Önerilen sapma (kullanıcı onayı bekliyor):** Arıza şiddetini IEEE14 ile eşlemek için xf = 0,001 pu kullanmak. Beklenen kalan gerilim ≈ %5; her denemede ölçülüp kaydedilecek. Bunun dışında tasarım ve ölçütler aynı kalır. Çıktı `runs/feas39_v2/`. Maliyet yine ≈ 520 TDS, ≈ 10 dk.

## Sonuç v2 (1 Kasım, ölçülmüş; kullanıcı onaylı sapma: xf = 0,001)

- **Koşu:** `feas39.py --v2`, çıktı `runs/feas39_v2/`. v1 noktaları ve arızasız benzetimleri yeniden kullanıldı; arıza empedansı bunları etkilemez.
  - 509 TDS deneme (480 + 29 yeniden deneme); manifest muhasebesiyle 549 TDS.
  - Ana süreç 147. denemeden sonra çöktü (çıkış 139). Kaldığı yerden sürdürüldü; yinelenen kayıt yok. Çökmenin nedeni bilinmiyor; tam tasarımdan önce incelenmeli.
- **Arıza şiddeti:** Arıza süresince arıza barası gerilimi %5 / %50 / %95 = 0,037 / 0,056 / 0,186 pu. Ortanca IEEE14 ile eşleşiyor.
- **Ölçütler:**
  - F0: 40/40 ✓
  - F1: 5 uygun κ ✓ (Line_3@2 %40, Line_4@2 %32,5, Line_11@6 %25, Line_17@10 %47,5, Line_30@25 %22,5)
  - F2: 4 kritik makine ✓ (30, 31, 32, 37)
  - F3: en güçlü tek değişken Pg32, 0,848 ✓
  - F4: %0,6 ✓ (ilk denemede 15 başarısız, sonuçta 3)
  - **Sonuç: FİZİBİL.**
- **Diğer gözlemler:**
  - Line_12@6'da 3 nihai başarısız deneme var (%7,5 belirsiz), bu yüzden uygun değil.
  - Line_27@22 ve Line_34@29'da güvensiz pay %7,5.
  - Line_21@16, Line_28@22, Line_29@23 ve Line_2@39'da güvensiz örnek yok.
  - Beş uygun κ'nın hepsiyle kurulan sistem etiketi %80 güvensiz. Tam tasarımda κ kümesi ve sınıf dengesi yeniden ele alınmalı (θ = 250 ms sabit).
  - Hız ≈ 1,2 s/TDS (6 süreç), IEEE14'ün yaklaşık 1,6 katı.
- **Sınırlar:** 40 nokta. AUC kaba bir tahmin. Etiket tek denemeden; CCT yok.
