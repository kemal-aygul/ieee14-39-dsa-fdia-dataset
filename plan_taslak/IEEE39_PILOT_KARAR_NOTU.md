# IEEE39 pilot sonucu: taban ölçütü geçmedi, karar notu

**Durum:** taslak v0.3, 6 Kasım 2026, kök ajan. Bu not hiçbir koşuyu, kod değişikliğini, dondurmayı ya da sözleşme değişikliğini yetkilendirmez. Karar kullanıcınındır (v0.2 §10.3 "Taban → kullanıcıya gidilir"). Gate geçmişi: v0.1 Opus gate BLOCK (B1 dondurma mekanizması, B2 koşu geçmişi, B3 seçenek maliyetleri, B4 bilimsel etki) → v0.2; v0.2 gate BLOCK (B1 durmada kesilen işler, B2 F seçeneğinin kural durumu) → v0.3; v0.3 gate PASS (yalnız pilot sonucu ve bu not için; hiçbir koşuyu, dondurmayı ya da sapma kaydını yetkilendirmez).

Kanıt etiketleri (repo `AGENTS.md` kural 4): [S] ölçülmüş (dosya yolu), [K] karar, [Ö] öneri/yorum (kök ajan), [E] keşif (kanıt değil; ön kayıtlı olmayan hesap), [A] açık karar.

## 1. Pilot koşusu [S, `runs/ieee39_pilot_v1.log`, `runs/ieee39_pilot_v1/run_log.jsonl`]

- Komut `generator/full39.py --pilot --approved --rss-gb 0.3`; sürüm8 `1173e93a` (= sha256(`gen_core39.py` ‖ `full39.py`)); `full39.py` SHA `90c6c478…`, `gen_core39.py` SHA `e6de3220…`.
- Dört oturum, üç durma. Her biri tasarlanmış S5 durma yolundan (boş commit < 2 GB) geldi; bu durmalar çökme sayılmaz (S5):

| Oturum | Başlangıç | Süreç | Bitiş | Durma anında |
|---|---|---|---|---|
| 1 | 5 Kasım 13:39 | 3 | 14:14 durma | n = 47, 654 TDS, boş commit 1,23 GB |
| 2 | 5 Kasım 14:16 | 3 | 14:50 durma | n = 130, 1.423 TDS, 1,94 GB |
| 3 | 6 Kasım 09:58 | 4 | 10:16 durma | n = 201, 2.106 TDS, 1,99 GB |
| 4 | 6 Kasım 11:16 (yeniden başlatma, sayfa dosyası 24 GB) | 4 | 13:28 `done`, rc = 0 | — |

- 3. oturumun durmasında `stop.json` yazıldıktan sonra multiprocessing besleyici iş parçacığından yakalanmamış `OSError: [WinError 6] The handle is invalid` geldi (log, durma satırının hemen ardı). Havuz kapatılırken boru tutamacı kapandığı için oluşan kapatma gürültüsüdür [Ö]. Çıktıya etkisi yok [S, gate denetimi]: `s4_cct.jsonl` 619 satır = 619 tekil anahtar = `s4_plan.searches`; hiçbir ham dosyada yinelenen ya da bozuk satır yok; T13 geçti. S5 yolu çalışan işçileri bilerek sonlandırır (`full39.py:240–241`: `p.terminate()`, `ex.shutdown(wait=False, cancel_futures=True)`); her durmada o an çalışan birkaç CCT araması yarıda kesildi. Kesilen işler `jsonl`'a yazılmadı ve sürdürmede deterministik olarak yeniden hesaplandı (v0.2 §10.4 çökme politikası: "yarıda kalan anahtarlar … yeniden hesaplanır"); T13'ün geçmesi bunu destekler. Kesilen işlerin TDS'si 7.045'e dahil değildir. Durma bir `run_log` `stop`/`commit` olayıdır, çökme olayı değildir.
- 2. oturumun durması kitap bölümü işi aynı makinede koşarken oldu (`docs/DURUM.md`; AGENTS kural 7). Çıktılar anahtarlı ve deterministik olduğundan geçerliliğe etkisi yok [Ö].
- Kod sürekliliği: `full39.py` SHA'sı log başında yalnız 1. ve 2. oturumda basıldı. Bütün oturumlar için asıl kanıt `full39.py:464` sürüm denetimidir; bu denetim her sürdürmede zorunlu olarak çalışır. Buna ek olarak `full39.py` mtime değeri 3 Kasım 15:04 (pilottan önce), dosya `git status`'ta temiz ve `generator_version` yeniden hesaplanınca `1173e93a` çıkıyor [S, gate].
- Toplam 7.045 TDS (ham dosyalardan: 198 + 5.872 + 20 + 20 + 36 + 899); çökme 0 [S].
- Bütün pilot noktaları eğitim bölmesinden: 155 nokta, 6 grup (0, 1, 20, 21, 40, 42). Test ve kalibrasyon bölmelerine dokunulmadı [S, `labels.json`].

## 2. Ölçütler (v0.2 §10.3, yalnız eğitim; `report.json` `pilot.criteria`)

| Ölçüt | Eşik | Sonuç | Geçti mi |
|---|---|---|---|
| Arızasız geçme oranı | ≥ %90 | %100 (198/198) | Evet |
| Sınamalar T1, T8, T10–T13, T15 | geçer | hepsi geçti | Evet |
| T15 tutarsızlık | κ başına 0 | 848 denetim (104/268/232/244), 0 | Evet |
| Sınırlayıcı değişikliği | ≤ %5 | %0 | Evet |
| κ başına çözücü belirsizliği | ≤ %5 | dört κ'da 0 | Evet |
| κ başına belirli ≥ %95, güvensiz pay [%10; %90] | | Line_30@25 güvensiz pay %4 | Line_30@25 dışarıda |
| Birincil çift (S*) | azınlık ≥ %15, belirsiz ≤ %5 | 2 uygun çift; seçilen {Line_17@10, Line_4@2} | Evet |
| **Taban** | **≥ 3 κ ve ≥ 3 farklı kritik makine** | **3 κ, 2 makine (30, 32)** | **Hayır** |

Gate'in istediği ek rapor satırları [S, `report.json`]: A10 20/20 oturdu (yük basamağı 10/10, N-1 10/10); B-A5 `above_range` yalnız Line_30@25'te %3,3; B-A6 arama başına 8,8–10,8 TDS; çözücü örüntüsü `solver_pattern` alanında.

## 3. κ başına bulgular [S, `report.json` `per_kappa`]

| κ | n | Güvensiz pay | Fizibilitede | Çoğunluk makinesi (baskınlık) | Sayımlar (arama başına) |
|---|---|---|---|---|---|
| Line_4@2 | 150 | %23,3 | %32,5 | 30 (%72) | 30:108, 38:15, 32:14, 37:8, 31:4, 34:1 |
| Line_11@6 | 150 | %13,3 | %25 | **32 (%62,7)** | 32:94, 31:54, 34:2 |
| Line_17@10 | 150 | %45,3 | %47,5 | 32 (%93,3) | 32:140, 31:10 |
| Line_30@25 | 150 | **%4,0** | %22,5 | 37 (%92,4) | 37:134, 30:11 (5 arama sayılmadı: kararsız deneme yok) |

- Taban iki nedenle geçmedi:
  1. Üçüncü makineyi (37) veren tek κ olan Line_30@25 sınıf payı ölçütünden düştü.
  2. Line_11@6'nın çoğunluk makinesi ön tahmindeki 31 değil, 32 çıktı. Line_17@10 da 32 olduğundan kalan üç κ iki makineye iner.
- Line_11@6 sınırda bir κ [S, gate]:
  - Baskınlık %62,7, eşiğin hemen üstünde; α bandı 2'de 31:24 ve 32:26.
  - Kendi etiketinde Pg32 AUC 0,76, Pg31 0,79; en güçlü tek değişken Pg38 0,90.
  - Deneme düzeyinde çözücü `fail` oranı %21,7, yeniden denemelerden sonra %5,9; T15'te 13 `unresolved_fail` var.
  - Bunlar tam üretimde ikincil analiz için risk. Sözleşme §12'deki üçüncü taban çizgisi bu durumu kapsıyor.
- Bu sapmayı sözleşme öngörmüştü: `IEEE39_VERI_SOZLESMESI.md` §4.2, kod sınamasındaki Line_11@6 → 32 (18/18) bulgusunu kaydetti ve eşlemeyi bu yüzden pilotta dondurmaya bağladı [S].

## 4. S* seçimi ve bilimsel etki

**Çift tablosu** [S, `report.json` `pilot.pair_selection`]:

| Çift | Makineler | Azınlık | En güçlü tek değişken | Uygun |
|---|---|---|---|---|
| Line_11@6 + Line_17@10 | 32, 32 | %48,7 | Pg32 0,976 | Hayır (aynı makine) |
| Line_11@6 + Line_4@2 | 32, 30 | %33,3 | Pg30 0,9100 | Evet |
| **Line_17@10 + Line_4@2** | 32, 30 | %44,7 | Pg32 0,9093 | **Seçildi** |

- Kural (v0.2 §5.3 adım 3) en güçlü tek değişkeni en küçük olan çifti seçer.
- İki uygun çift arasındaki fark 0,0007. Nokta bootstrap SE'si 0,025–0,029, grup SE'si 0,042; iki çift istatistiksel olarak ayırt edilemez [S + Ö].
- İki çift de aynı makineleri ({30, 32}) kapsar. Neredeyse eşitlik bu yüzden makine düzeyindeki iddiayı değiştirmez [Ö].
- Seçim kurala göre bağlayıcıdır. Yeniden seçim yapılmaz. Daha iyi bir ölçüm için eşli bootstrap önerilebilir, çünkü iki çift Line_4@2'yi paylaşır; bu da seçimi değiştirmez.
- {Line_11@6, Line_4@2} çiftinde grup bootstrap azınlık alt sınırı 0,167, %15'e yakın [S].

**Bilimsel etki: seçilen S* ile birincil etiket pratikte iki eşiğin birleşimi** [E, ön kayıtlı olmayan hesap; pilot eğitim, 150 nokta, gerçek Pg, örneklem içi ve iyimser; gate hesabı, kök ajan bağımsız olarak yeniden üretti]:

- S* üyelerinin kendi etiketlerinde tek değişkenli AUC: Line_4@2 için Pg30 1,000; Line_17@10 için Pg32 0,996.
- Bileşik fiziksel taban çizgisi (v0.2 §5.4 kural 1(a); "Pg30 ≥ t₃₀ ya da Pg32 ≥ t₃₂ ise güvensiz", eşikler κ etiketlerinde seçildi): seçilen S* etiketinde dengeli doğruluk **0,988**, yanlış güvenli oranı 0,024.
  - Karşılaştırma: tek başına Pg32 eşiğinin dengeli doğruluğu 0,898 (çift tablosundaki 0,9093 ise AUC). Fizibilitede, geçici S* ile, bileşik taban çizgisi 0,90 idi (v0.2:132).
- Sonuç [Ö]:
  - v0.2 §5.4 kural 4, "çok makineli" iddiayı öğrenilmiş DSA'nın bileşik taban çizgisini geçmesine bağlar. Kalan pay ≈ 0,01; sözleşme §1.1'e göre 120 grupla en küçük saptanabilir fark (MDE) 0,08–0,12. Bu sınama temiz test bölmesindeki geçme tanımı için (v1.3 §6.4 kural 1) pratikte geçilemez. Saldırı ailelerine göre karşılaştırmada P̂_30 ve P̂_32 saldırılabilir kanallardır; bileşik taban çizgisi orada zayıflayabilir, yani saldırı altındaki karşılaştırma bilgi taşımaya devam eder [Ö].
  - Bu sonucu v0.2 §5.4 kural 4 zaten önceden kayıtlı olarak öngörür: "Geçemezse bu açıkça raporlanır: birincil etiket büyük ölçüde iki eşiğin birleşimidir."
  - A39-6 (a)'nın (120 grup) ana gerekçesi bu karşılaştırmanın gücüydü (sözleşme §1.1).
- Not: `labels.json` içindeki `y_star_prim`, geçici S* ({Line_11@6, Line_30@25}) ile hesaplanmıştır. Yukarıdaki hesap seçilen S* için iki κ etiketinden yeniden kurulmuştur [S].
- **Bu bilgi κ kümesini, S*'ı, tabanın tanımını ya da A39-6'yı değiştirmeye gerekçe yapılamaz.** Böyle bir değişiklik sonuca dayalı bir sapma olur (repo AGENTS kural 5; `IEEE39_EK60_BAGLAYICILIK_KARTI.md` §3(b)). Bu bilgi yalnız kullanıcının seçenekler arasındaki kararına ve iddia sınırına girer.

## 5. Sözleşme okuması ve dondurma mekanizması

**Okuma** [Ö; gate'e göre savunulabilir]:
- v0.2 §10.3:234 taban satırı için yalnız "Kullanıcıya gidilir" der.
- Durmayı zorunlu kılan koşullar başka yerdedir: v0.2 §5.3 kural 6 (:110) ve sözleşme :355. İkisi de yalnız "çift yok" ya da "3'ten az κ" durumunda devreye girer. Bu pilotta ikisi de oluşmadı.
- Yani ne durma ne sözleşme değişikliği zorunludur. Kabul için gereken iki kayıt şunlardır:
  - açık bir [K] kullanıcı kararı;
  - kural değiştirmeyen bir sapma kaydı (yeni `on_kayit/` belgesi + gate).
- Sapma kaydı S6'ya konmaz: plan §1'e göre S6 yalnız yürütme protokolüdür, bu ise bir tanım ve iddia kaydıdır.
- Sözleşme değişikliği uygun bir araç da değildir: `IEEE39_EK60_BAGLAYICILIK_KARTI.md:36` sözleşmeyi, v0.2'yi, S5, S5a'yı ve `gen_core39.py`'yi dondurur.

**Sapma kaydı açıkça şunları söyler:**
- Taban ölçütü yeniden yorumlanmaz. Örneğin makineleri dört κ'dan ya da bütün kararsız denemelerden saymak ≥ 3 makine verirdi; bu kural 5 ihlali olur ve yapılmaz.
- Line_30@25 geri alınmaz. Dışarıda kalan {Line_11@6, Line_30@25} çifti pilotta Pg38 0,77 ve azınlık %17,3 verirdi [E]; kural gereği bu yine de geri alınmaz.

**Mekanizma (gate B1)** [S]:
- `full39.py --finalize-freeze` bu durumda dondurmayı reddeder: `full39.py:420` ("go_to_user = true … dondurma yazılmaz"). S* yoksa `:421` reddeder. Tam üretim S* olmadan başlamaz: `:444`.
- `full39.py`'yi değiştirmek çözüm değildir:
  - sürüm8 değişir ve `:418` denetimi düşer;
  - plan D-8 dondurma bitene kadar `full39.py`'nin `90c6c478` kalmasını şart koşar.
- `report.json` elle düzenlenmez.
- Kabul edilen her seçenek için gereken yol [Ö]: `full39.py` dışında, ayrıca kod gate'inden geçen küçük bir dondurma yazıcısı (ör. `generator/freeze39_karar.py`). Yazıcı:
  - aday dosyayı birebir kopyalar;
  - `:418` (sürüm), `:419` (`done`) ve `:421` (S* var) denetimlerini aynen uygular;
  - `go_to_user` denetiminin yerine şu alanları zorunlu kılar: `user_decision` ([K] metni ve tarih), `deviation_record_sha256` (sapma kaydı) ve `failed_criteria` (`floor`);
  - `status = 'frozen'` yazar, üzerine yazmaz (`'x'` kipi);
  - `:442–446`'nın beklediği alanları korur.
- Bu yazıcı yeni bir kod dosyasıdır. Çekirdeğe ve `full39.py`'ye dokunmaz; ama `verify_locks.py` ve S6 SHA listesine (plan H2) eklenmesi gerekebilir. Bu, gate'te ayrıca karara bağlanır [A].

## 6. Seçenekler

| | Seçenek | Ek TDS | Gerekenler | Sonuç ve risk |
|---|---|---|---|---|
| **B** | Dondurma adayını değiştirmeden kabul et; tabanın geçmediğini, iki makineyi, neredeyse eşit çift seçimini ve §4'teki bileşik taban çizgisi bulgusunu sapma kaydına ve iddia sınırına yaz | 0 | [K] kararı; sapma kaydı + gate; dondurma yazıcısı + kod gate'i; ardından `--finalize-freeze` karşılığı için onay | Ön kayıtlı plan aynen sürer. Birincil analiz raporlanır, ama "çok makineli" üstünlük iddiası baştan beklenmez; v0.2 §5.4 kural 4'ün önceden kayıtlı raporu ("büyük ölçüde iki eşiğin birleşimi") en olası sonuçtur. IEEE39'un katkısı: ikinci sistem, iki kritik makineli birincil etiket ve saldırı katmanlaması. ≈ 120 bin TDS'lik dağıtık üretim bu sınırlı iddia için harcanır. |
| E | Birincil analizi "yapılamadı" kaydet; yalnız κ başına ikincil analizle sür | 0 | [K] kararı; sapma kaydı (uygun S* varken ön kayıtlı birincil analizi bırakmak bir sapmadır); dondurma yazıcısı (pilot `full39.py:421` S* ister); tam üretim H1 sürümüyle (`297bb456`) koşacağından H1 `full39.py:1202` S* zorunluluğunun değişmesi, H1 kod gate'inin yeniden yapılması ve F1b | Daha ihtiyatlı görünür, ama uygulaması B'den ağırdır (H1 kodu yeniden açılır) ve ön kayıtlı analizi sonuca bakarak bırakır. Önerilmez [Ö]. |
| F1 | IEEE39'u durdur ya da ertele (ör. IEEE14 M1-a'ya dön) | 0 | [K] kararı; A39-4'ün yeniden açılması; master plan ve `docs/DURUM.md` güncellemesi | Kural sorunu yok (pilot sonucu dondurulmadan kalır). Kaybedilen yalnız DSA iddiası değil, IEEE39 saldırı tespiti kümesi de (sözleşme §12, S-a39/S-b39). |
| F2 | 60 gruba dön (ek 60 grubu koşma) | 0 (≈ 60 bin TDS tasarruf) | [K] kararı; B'nin sapma kaydı, dondurma yazıcısı ve gate'i; ayrıca EK60 kartının bağlayıcılığından sapma kaydı | **Dondurulmuş kurala aykırı:** `IEEE39_EK60_BAGLAYICILIK_KARTI.md` §3(b) ek koşuyu bağlayıcı yapar; 60 grupta kalma yalnız §3(c)'deki ön kayıtlı durumlarda (ör. onaylanmayan bütçe artışı, kaynak yokluğu) mümkündür ve pilot sonucuna bakarak bırakmak bunlardan biri değildir. Kaynak gerekçeleri buna kılıf yapılamaz. Önerilmez [Ö]. |
| F3 | IEEE39'u yalnız betimleyici ikinci sistem yap | — | E ile aynı | E'ye bakınız. |
| C | Üçüncü makine için ek κ dene (ör. Line_3@2) | ≈ 350 (kod sınaması) + ≈ 7.000 (pilot tekrarı) [Ö] | `gen_core39.py:33` (`KAPPA`) değişir: AGENTS kural 3 ve EK60 §3(b) bunu yasaklar; v0.2 §5.1'deki κ seçim kuralı dondurulmuş durumda ve Line_3@2 bu kuralla dışarıda kalmıştı | **Kural dışı:** pilot sonucunu gördükten sonra κ eklemek AGENTS kural 5'i doğrudan ihlal eder. Yeni sürümle `runs/ieee39_pilot_v1` sürdürülemez (`full39.py:464`). |
| D | Örnekleme aralığını Line_30@25 güvensiz payı artacak biçimde değiştir | tam pilot tekrarı | Tasarım değişikliği | **Kural dışı** (kural 5); C ile aynı sorunlar. |

A seçeneği (v0.1'de "sapma kaydı olmadan kabul") düşürüldü: kod dondurmayı reddettiği ve gate kayıt istediği için uygulanamaz.

## 7. Öneri [Ö]

- **B.** Sözleşme bu sonucu öngörüyor ve raporunu önceden tanımlıyor (v0.2 §5.4 kural 4). Üretimi sürdüren seçenekler arasında kural değiştirmeyen tek seçenek B; ek TDS de gerektirmiyor.
- Sapma kaydı, §4'teki bileşik taban çizgisi bulgusunu (BA 0,988, ön kayıtlı olmayan [E] hesap) ve şu cümleyi baştan yazar: "Bu S* ile 'çok makineli' üstünlük iddiası pratikte sınanamaz; birincil sonuç iki eşiğin birleşimi olarak raporlanacaktır."
- **Kullanıcının ayrıca vermesi gereken karar [A]:** IEEE39'un katkısı şu üç parçadan oluşuyor; bunlar ≈ 120 bin TDS'lik dağıtık üretime değer mi?
  - iki kritik makineli birincil etiket (temiz testte "çok makineli" üstünlük beklenmiyor);
  - saldırı altındaki DSA karşılaştırması (bileşik taban çizgisi saldırılabilir kanallara dayanıyor);
  - IEEE39 saldırı tespiti kümesi (S-a39/S-b39).
  - Evetse: B (120 grup, EK60 bağlayıcılığı aynen).
  - Hayırsa: F1 (durdur ya da ertele). F2 dondurulmuş EK60 kartına aykırıdır; F3 ise E ile aynıdır.
- Kök ajan bu değer yargısını kullanıcıya bırakır.

## 8. Diğer açık noktalar

- `fallback_variable_by_kappa` her κ için boş; üç κ'nın da baskınlığı ≥ %60 [S].
- `crash_threshold` = 3. Bu, adaydaki **öneri** kuralından geliyor: max(3, ⌈2 × oran × 75.000⌉), pilotta 0 çökme. Sözleşme kuralı değildir. v0.2 §10.4'e göre dondurmada açık onay ister; gerekirse `--crash-threshold` ile değiştirilebilir [A].
- Pilotta ölçülen işçi RSS'i 0,438 GB, kullanılan `--rss-gb` 0,3 idi. Bu pilotun sonucunu etkilemedi (`n_by_ram` = 37 ≫ 4). Tam üretimde 0,44 GB ya da üstü kullanılmalı [S + Ö].
- Sapma kaydı ayrıca şunu yazar: pilot `labels.json` içindeki `y_star_prim` geçici S*'la hesaplandığı için birincil etiket kaynağı olarak kullanılamaz.
- F1 seçilirse pilot sonucu ve bu not `docs/DURUM.md`'ye işlenir; sonuç raporlanmadan bırakılmaz.
- Sıradaki adımlar: kullanıcı kararı ([K]); seçilen seçeneğe göre sapma kaydı ve dondurma yazıcısı, her biri ayrı gate'ten geçer.
