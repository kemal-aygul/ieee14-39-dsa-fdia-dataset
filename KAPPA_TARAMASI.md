# κ taraması — ön kayıt (1 Kasım 2026)

**Neden:** Pilot denetimi B2. Pilotta sistem etiketi 150/150 noktada κ1 (Line_1@1) etiketine eşit. Slack P tek başına etiketi AUC 0,992 ile ayırıyor (ölçülmüş sonuç, `runs/pilot_v1`). Kullanıcı kararı [K]: yeni arızalar taransın.
**Durum:** Ön kayıt. Bu belge tarama koşulmadan önce yazıldı; seçim kuralı sonuca bakılarak değiştirilmez. Değişiklik olursa sapma olarak aşağıya kaydedilir.

## Tasarım

- **Noktalar:** Pilotun 150 G = 1 noktası (`runs/pilot_v1/s2.json`, `s3.json`; yalnız eğitim grupları).
- **Deneme:** Her aday κ ve her nokta için θ = 250 ms'de tek temizleme denemesi. Başarısız denemede §6.2 yeniden deneme sırası uygulanır. Etiket:
  - kararlı → 1
  - kararsız ya da `unstable_then_fail` → 0
  - yeniden denemeler sonrası başarısız → belirsiz
- **N-1 komşuları:** κ hattı zaten devre dışı olan noktalar o κ için "uygulanamaz" sayılır ve paydaya girmez.
- **Eski 5 κ:** Etiketleri pilot CCT aralıklarından gelir, yeniden koşulmaz. Kural `cct_lo ≥ θ` → 1 ve `cct_hi ≤ θ` → 0'dır (B1 düzeltmesi).
- **Yeni adaylar (12):** Arıza, adı geçen barada üç fazlı (xf = 0,01); temizleme o barada biten dalı açar.

| # | Dal | Arıza barası | Gerekçe |
|---|---|---|---|
| 1 | Line_2 (1–5) | 1 | Slack biriminin diğer çıkışı |
| 2 | Line_3 (2–3) | 2 | Bara 2 birimi |
| 3 | Line_5 (2–5) | 2 | Bara 2 birimi |
| 4 | Line_3 (2–3) | 3 | Bara 3 birimi |
| 5 | Line_6 (3–4) | 3 | Bara 3 birimi |
| 6 | Line_19 (6–5, trafo) | 6 | Bara 6 biriminin 69 kV bağlantısı |
| 7 | Line_10 (6–13) | 6 | Bara 6 birimi |
| 8 | Line_8 (6–11) | 6 | Bara 6 birimi |
| 9 | Line_9 (6–12) | 6 | Bara 6 birimi |
| 10 | Line_11 (7–9) | 7 | Bara 8 birimine elektriksel yakın (8'in tek dalı Line_20; açılırsa ada oluşur) |
| 11 | Line_17 (4–7, trafo) | 7 | Bara 8 birimine yakın |
| 12 | Line_7 (4–5) | 4 | Merkez düğüm |

- **Maliyet:** 12 × 150 = 1.800 deneme, uygulanamazlar düşülür, yeniden denemeler eklenir. Tahmin ≈ 1.800–1.900 TDS, 6 süreçle ≈ 25 dk. Bütçe sınırı 2.200 TDS'dir. Aşılırsa koşu durur.

## Seçim kuralı (önceden kayıtlı)

1. **κ uygunluğu:** Bir κ şu iki koşulu sağlarsa uygundur:
   - belirli etiket oranı ≥ %95 (uygulanabilir noktalar üzerinden);
   - θ = 250 ms'de güvensiz payı [%10; %90] aralığında.
2. **Küme:** Uygun κ'lardan (eski 5 + yeni 12) 5 elemanlı bütün kümeler sayılır. Sistem etiketi §6.3'teki gibidir: herhangi bir κ 0 ise 0, hepsi 1 ise 1, aksi hâlde belirsiz.
3. **Kısıt:** Sistem azınlık payı ≥ %15 ve belirsiz sistem etiketi ≤ %5.
4. **Amaç:** En güçlü tek değişkenli ayırıcılığın en küçük olduğu küme seçilir. Ayırıcılık max_v max(AUC_v, 1 − AUC_v) ile ölçülür; v ∈ {α, Pg1 (slack), Pg2, Pg3, Pg6, Pg8, Qg1, Qg2, Qg3, Qg6, Qg8, ΣP_PV}.
5. **Eşitlik bozma:** Önce, güvensiz noktaların ≥ %5'inde tek başına güvensizliği belirleyen κ sayısı en büyük olan küme seçilir. Sonra eski κ'lardan daha çoğunu içeren küme (süreklilik).
6. **Eşik:** Seçilen kümenin ayırıcılığı ≤ 0,90 olmalıdır. Hiçbir küme bunu sağlamazsa otomatik seçim yapılmaz; en iyi 3 küme kullanıcıya götürülür.
7. **Raporlanacaklar:**
   - her κ için güvensiz pay, belirsiz oran ve tek değişkenli AUC'ler;
   - seçilen kümenin sistem etiketi için lojistik regresyon (12 değişken, 5 katlı grup çapraz doğrulama) AUC'si; bilgi amaçlıdır, seçim ölçütü değildir.

## Sınırlar

- Seçim 150 eğitim noktası üzerinde yapılır; tam veride yeniden ölçülüp raporlanır.
- Tek deneme yalnız etiketi verir, CCT'yi vermez. Seçilen κ'lar için CCT araması kod sınaması ve tam üretimde yapılır.
- θ = 250 ms donmuştur; tarama θ'yı değiştirmez.

## Sonuç (1 Kasım, ölçülmüş)

- Koşu: `generator/kappa_screen.py`, çıktı `runs/kappa_screen_v1/`; 1.800 TDS, 30 dk, 0 başarısız deneme. Seçim: `generator/kappa_select.py` → `selection.json`.
- θ = 250 ms'de güvensiz pay:
  - Line_2@1: %16
  - Line_5@2: %3,3
  - Line_3@2: %2
  - Line_19@6: %0,7
  - diğer 8 aday: 0
- Uygun κ (kural 1) yalnız 3: Line_1@1, Line_1@2, Line_2@1. Üçü de slack birimine (bara 1) bitişik. 5 elemanlı küme kurulamadı; kural 6 gereği otomatik seçim yapılmadı.
- Bara 2'deki arızalar bile yalnız slack P ≈ 0,94–1,04 pu iken güvensiz. Kaybedilen yine bara 1 birimi.
- Bara 3, 6 ve 7'deki arızalarda 250 ms temizlemede COI'ye göre en büyük açı sapması: ortanca 37–47°, en çok 67–102°. 180° ölçütünden uzak.
- Tek değişkenli ayırıcılık: uygun üç κ'nın hepsinde Pg1 ya da Qg1 ile 0,99 ve üzeri.
- Yorum [Ö]: Bu vakada (dinamik veri ve §4 dağılım aralıklarıyla) geçici kararlılığı tek zayıf birim belirliyor: bara 1 (M = 8, en yüksek P). κ seçimi bunu değiştiremez. Karar kullanıcıya götürüldü.
