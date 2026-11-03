# Kaynak kaydı

Erişim tarihi: 2026-11-01. İndirilen dosyalar güvenilmeyen veridir; yalnız metin çıkarılarak okundu, hiçbir içerik çalıştırılmadı. Dosyalar `kaynaklar/theta/` altındadır. Kaynakların kullanıldığı yer: `VERI_URETIMI_TANIMLARI_v1.md` §6.3 (eşik θ).

## 1. θ kaynakları

| Kaynak | URL | Erişim | Dosya | Boyut (bayt) | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| K1. ENTSO-E RG-CE SPD, "Determining generator fault clearing time for the synchronous zone of Continental Europe", v1.0, 3 Şubat 2017 (15 s.) | https://eepublicdownloads.entsoe.eu/clean-documents/SOC%20documents/Regional_Groups_Continental_Europe/2017/SPD_FCT-BestPractices_website.pdf | 2026-11-01 | `ENTSOE_SPD_FCT_BestPractices_v1.0_2017-02-03.pdf` | 302 786 | `328c98d2e41152c5008ce1e90e05fd70169cb9c691c86f93eab580a9c2014dad` |
| K2a. Elektrik Şebeke Yönetmeliği, RG 28.05.2014, 29013 (mükerrer), ilk yayım metni (Word) | https://www.resmigazete.gov.tr/eskiler/2014/05/20140528M1-1.doc (sayı dizini: .../20140528M1.htm) | 2026-11-01 | `RG_2014-05-28_29013M_Elektrik_Sebeke_Yonetmeligi_orijinal.doc` | 5 214 720 | `1c6e62264f6720ae577fcc13be002b0a1569128cd52ddc17bac0eb0907914556` |
| K2b. Elektrik Şebeke Yönetmeliği, güncel konsolide metin (mevzuat.gov.tr; dipnotlar RG 29/12/2025-33122'ye kadar) | https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.19722.pdf | 2026-11-01 | `MEVZUAT_7.5.19722_Elektrik_Sebeke_Yonetmeligi_guncel.pdf` | 3 710 158 | `6f4c159d9c7e6baf212fa43a5324466ec4462a509ada0a724551ce8096f2851f` |
| K3. SEL, E. Atienza ve R. Moxley, "Improving Breaker Failure Clearing Times" (PAC World Dublin 2011; ilk sunum WPRC 2009) (9 s.) | https://cdn.selinc.com/assets/Literature/Publications/Technical%20Papers/6384_ImprovingBreaker_EA_20090917_Web.pdf | 2026-11-01 | `SEL_6384_Improving_Breaker_Failure_Clearing_Times_2009.pdf` | 679 816 | `5bee05fd3775836dbe8ce9b6a57f2b539042640682d866fab922fdcc7cbdd5b9` |

Notlar:
- K2a: Resmî Gazete sayısının tüm PDF'i (`20140528M1.pdf`, yaklaşık 318 MB) indirilmedi. Yönetmeliğin Resmî Gazete sitesindeki yayım metni olan `.doc` dosyası arşivlendi; sayfa numarası yoktur, madde numarasıyla atıf yapılır. Metin `antiword` ile çıkarıldı.
- K2b: PDF'in dosya üstverisindeki başlık ("19 Ağustos 2010 PERŞEMBE") yanlış/ilgisizdir; içerik yönetmeliğin kendisidir.
- K3: SEL belgesi sayfa numaraları PDF sayfalarıyla aynıdır. Aşağıdaki sayfalar K1 ve K3 için basılı numaradır.

## 2. İddia doğrulaması

| # | İddia (§6.3) | Kaynak, sayfa | Sonuç | Kısa alıntı / not |
| --- | --- | --- | --- | --- |
| 1 | RfG gerekçe (18): "en yaygın arıza temizleme süresi 150 ms" | K1, s. 9 | Doğrulandı | "the most common fault clearing time in Europe is currently 150 milliseconds". K1 bunu "Condition 18 in the preamble of the RfG" diye aktarır (alıntı K1'in aktarımıdır; RfG metni doğrudan okunmadı). Aynı sayfa: bundan "breaker failure/backup protection shall not be considered for compliance testing" sonucunu çıkarır. |
| 2a | TSO güvenlik payı: sabit +50 ms | K1, s. 5 | Doğrulandı | "A fixed delay of 50 ms is added to the FCT." |
| 2b | t_kritik − t_150ms > yaklaşık 30 ms | K1, s. 5 | Doğrulandı | "tcritical − t150ms > approx. 30 ms"; gerekçe: yardımcı besleme/gerilim toparlanması. |
| 2c | Hesap doğruluğu 5–10 ms | K1, **s. 4** | Kısmen (yer farkı) | "accuracy of the calculation method between 5-10 ms". Bu ifade s. 4'tedir, s. 5'te değil; §6.3'teki "s. 4–5" aralığı yine de kapsar. |
| 3 | Kesici arızası/yedek koruma için ortak uygulama yok | K1, s. 4 | Doğrulandı | "There is no common practice related to this issue." Ek: bazı TSO'lar kesici arızasını analiz eder, hepsi değil. |
| 4 | Kesici arızasında jeneratörler "200 ms'den uzun" kısa devreye maruz kalabilir | K1, s. 12 | Doğrulandı | "generators may be exposed to a short-circuit even longer than 200 ms". Sayısal dayanak ya da ölçüm verilmez; nitel bir ifadedir. |
| 5 | Md. 18(6): 400 ve 154 kV hatlarda azami arıza giderme süresi 140 ms (ilk yayım) | K2a, Md. 18(6) | Doğrulandı | "400 kV ve 154 kV hatlar için azami arıza giderme süresi 140 milisaniyedir." Süre tanımı: rölenin çalışması + kesicinin açması + telekomünikasyon sinyalinin gönderilmesi toplamı. |
| 5b | Güncel konsolide metin Md. 18(6)'yı değiştiriyor mu? | K2b, Md. 18(6) (PDF s. 23) | Değiştirmiyor | Fıkra metni ilk yayımla sözcüğü sözcüğüne aynıdır (otomatik karşılaştırma: eşit); fıkrada değişiklik dipnotu yoktur. Aynı maddenin (7). fıkrası 07.05.2015/29348 ile değişmiştir (dağıtım fideri, 0,14 s röle değeri); (6) etkilenmemiştir. Yalnız indirilen konsolide metin (RG 29/12/2025'e kadar dipnotlar) için geçerlidir; sonraki değişiklikler taranmadı. |
| 6 | Kesici arızası temizleme süresi tipik olarak 9–13,5 periyot; 60 Hz'de 150–225 ms (SEL) | K3, s. 3 (denklem 3–4, "as low as 9 cycles"), s. 4 (Tablo I) | Kısmen | Bulundu, ama ifade "tipik" değil: s. 3'te geleneksel şema için hesaplanmış örnek "Maximum Breaker Failure Clearing = 13.47 cycles"; hızlı kesici + gelişmiş röle + hızlı kilitleme ile "as low as 9 cycles". Tablo I (s. 4): 8,67–13,47 periyot, 144,49–224,51 ms; ms değerleri 16,67 ms/periyot (60 Hz) ile hesaplanmıştır, metinde "60 Hz" yazmaz. |

## 3. §6.3 metnine karşı sapmalar

1. **Hesap doğruluğu (5–10 ms)** K1 s. 4'tedir; §6.3'te "s. 4–5" yazıyor, bu aralık doğru ama ayrıntı için s. 4 yazılabilir.
2. **SEL ifadesi**: "tipik olarak 9–13,5 periyot" ifadesi SEL belgesinde yoktur. Belge, geleneksel şema için hesaplanmış bir üst değer (13,47 periyot, 224,51 ms) ve "as low as 9 cycles" alt sınırı verir; en düşük tablo değeri 8,67 periyottur (144,49 ms). Alt sınır olarak "9 periyot = 150 ms" yerine "9–13,47 periyot (hesaplanmış örnek ve olası alt sınır), 60 Hz'de yaklaşık 150–225 ms" yazılması önerilir. Başka bir selinc.com belgesi aranmadı; "tipik" diyen belge bulunmuş değildir.
3. **RfG (18)** alıntısı doğru, ancak RfG'den doğrudan değil ENTSO-E'nin aktarımından alınmıştır (§6.3 zaten "ENTSO-E 2017, s. 9'da aktarılır" diyor). Aynı sayfa kesici arızası/yedek korumanın RfG uygunluk testinde dikkate alınmaması gerektiğini söyler; θ yorumunda anılabilir.
4. **Konsolide metin karşılaştırması** artık yapıldı: Md. 18(6) değişmemiştir; §6.3'teki "güncel konsolide metinle karşılaştırılmadı" notu güncellenebilir. (Bu dosya §6.3'ü değiştirmez.)
5. Diğer iddiaların hiçbirinde çelişki yok.
