# IEEE39 ek 60 grup: bağlayıcılık kartı (A39-6 a)

**Durum:** v0.3, 3 Kasım 2026, kök ajan. Gate turu 1: BLOCK (B1 değişmezlik, B2 ön koşullar/kuru çalıştırma/duman, B3 zayıflamış dallar; N1–N7) → v0.2 hepsini işler; turu 2: BLOCK (dar; B1 duman eşiği, B2 eşdeğerlik dosyaları; N1–N4) → v0.3. Gate PASS'ten sonra `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md` olarak dondurulur; **pilottan (D2) önce** (v0.2 B-K2; `on_kayit/IEEE39_VERI_SOZLESMESI.md` §1.1). Bu kart hiçbir koşuyu yetkilendirmez.
**Dayanak:** kullanıcı kararı A39-6 (a) 120 grup (3 Kasım). Yapı ve bağlayıcılık kuralları IEEE14 `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` §13.3'ten açık metinle uyarlanır ("aynen" atfı kullanılmaz).
**Kanıt etiketleri:** [K] karar, [S] ölçülmüş, [Ö] öneri, [E] keşif.

## 1. Neden

Sözleşme §1.1: 60 grupla (test 9 grup) öğrenilmiş DSA ile bileşik taban çizgisi arasındaki farkta en küçük saptanabilir fark ≈ 0,11–0,17 BA; 120 grupla ≈ 0,08–0,12 [E, kaba]. Genişletme kararı garanti etmez, yalnız gücü artırır.

## 2. Koşu kartı

| Alan | Değer |
|---|---|
| Gruplar | 60 ek yük seviyesi, kimlik **60–119**. `gen_core39.split_assignment(seed)` değişmeden, tohum **20261107**; kimlikler +60. Bant başına 20 grup; 12/3/2/3 |
| Bölme dosyası | `on_kayit/split_assignment_ieee39_ext.json`, SHA-256 `0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04` (CRLF, `indent=1`). Zaman: oluşturma 3 Kasım 15:03:31,31 (exFAT `CreationTime`; mtime 2 s çözünürlükte 15:03:32). Gate turu 1 bağımsız olarak yeniden üretti (önce ana dosya `6c414cea…`, sonra ek dosya) ve birebir eşleşti [S]; kökün "önce ana dosyayı yeniden üretti" iddiasının diskte kaydı yoktur, kanıt gate'in yeniden üretimidir. O anda hiçbir IEEE39 üretim CCT'si ya da etiketi yoktu; pilot klasörü yoktu [S, gate]. **Ek kip başlangıçta dosyayı yeniden üretip bu SHA'yı doğrular**; uyuşmazlık durdurur |
| Birleşik bölme | 120 grup: **72 / 18 / 12 / 18** (bant başına 24 / 6 / 4 / 6). Ana (0–59, `6c414cea…`) ve ek kimlikler ayrıktır; T8 birleşik küme üzerinde de uygulanır. Ana dosya değişmez |
| Nokta düzeyi tohumlar | Ana kural: kök **20261105**; `(1, gid, 1)` (dağılım), `(1, gid, 10 + dispatch_id)` (komşular). gid 60–119 ayrık akış verir |
| Koşu düzeyi seçimler | Ana koşu 8 (N-1 alt kümesi), 9 (A10), 5 (T13), 6 (T15); **ek koşu 108, 109, 105, 106**. Diğer IEEE39 anahtarları: pilot 11 ve (12, i) (yedek değişken WLS örneği), kod sınaması (999, …), statik (30, …), (31, …), (32, …), 406, 408, (998, …). Çakışma yoktur [S, gate] |
| Kapsam | Ana koşunun dinamik adımıyla aynı (v0.2 §3–§5, §10.2; sözleşme §4.2): 300 çapa, ≈ 1.800 nokta (G = 1 ≈ 1.500); dondurulmuş κ kümesi için CCT (κ başına), birincil S* ve κ başına θ / θ_s etiketleri; A10 (20 olay); T13a; T15 κ başına; N-1 alt kümesi 50 nokta |
| Dondurulmuş seçimler | Pilotta dondurulan κ kümesi, S*, kritik makineler, yedek değişkenler ve çökme eşiği (`on_kayit/ieee39_freeze.json`) ek koşuda aynen geçerlidir; ek koşu verisiyle yeniden seçim yapılmaz |
| Çıktı kökü | `runs/ieee39_full_v1_ext_<sürüm8>/` (koşudan önce yok ya da boş) |
| Kod | `full39.py`'ye `--ext` kipi eklenir (bölme dosyası ve SHA'sı, gid kaydırması, koşu düzeyi anahtarlar 105/106/108/109). Değiştirmeden önce ana kipin `full39.py`'si `generator/v39_main/` altına arşivlenir; her ek sürüm `generator/v39_ext/<sürüm8>/` altına. **Eşdeğerlik denetimi (TDS yok):** `--ext` öncesi sürümün ana kip kuru çalıştırma çıktısı (`runs/ieee39_full_dry_<sürüm8>/`; ana koşu başlamadan, şimdiki sürümle üretilir) temeldir. Yeni sürümün ana kip kuru çalıştırmasında: `s1.json` ve `s1_pf.json` bit düzeyinde aynı; `s3_dry.json` ve `a1_rows.jsonl` ayrıştırılmış içerik olarak aynı; `dry_report.json` `wall_s` ve `proc_plan` dışında ayrıştırılmış içerik olarak aynı; `manifest.json` karşılaştırılmaz. Mevcut `runs/ieee39_full_dry_23129e84/` eksiktir (yalnız `s1.json`); temel, şimdiki sürümle baştan üretilir. Uyuşmazlıkta önce ortam (Python, ANDES, numpy, BLAS iş parçacığı) manifest değerlerine getirilir; sürerse kod hatası sayılır ve §3 (b)(ii) uygulanır. `--ext` sürümü `gen_core39.py` SHA denetimini ve manifestteki `gen_core39_sha` alanını korur. Ana koşu sürerken kod değiştirilmez. Kod gate'inden geçer |
| Köken (manifest) | `split_sha` = `0b7340f8…`, bölme tohumu 20261107, nokta tohumu 20261105, `freeze_sha` (`ieee39_freeze.json`), kendi `generator_version`'ı, `blas_threads` (S5a). Tekrar, ortam, donanım, sürdürme ve sorumlu: ana tam üretim kartıyla aynı |
| Ön koşullar | (1) Ana koşu bitti, `success = true` ve `audit_raw39.py` ana klasörde geçti. (2) Ek kuru çalıştırma (TDS yok): 300 çapa, eksik grup yok; çıktı `runs/ieee39_full_v1_ext_dry_<sürüm8>/`. (3) 1 ek grupla duman koşusu: **en yüksek α bandındaki ilk ek eğitim grubu**; çıktı `runs/ieee39_full_v1_ext_smoke_<sürüm8>/`; geçme koşulu `tests`, `t15` ve `audit_raw39.py`; belirsiz etiket ve sınıf payı yalnız raporlanır; arızasız geçme oranı %80'in (`STOP_FLAT`) altındaysa `flat_rate` durdurması verilir ve §3 (c) uygulanır; %80 ile %90 arasında dumanda yalnız raporlanır. Ek tam koşuda ≥ %90 bir başarı ölçütüdür ve (c)'nin "sınıf payı dışındaki bütün ölçütler" koşuluna girer. (4) Kullanıcı onayı (yalnız yürütme ve kaynak için; §3 (b)) |
| Bütçe ve durdurma | Ana koşuyla aynı: ≤ 75.000 TDS; çözücü, arızasız, bellek ve commit durdurmaları; süreç kuralı S5 |
| Başarı ölçütleri | Ana tam üretim ölçütleri (sözleşme §4.2, v0.2 §10.3), ek koşu için ayrı; sınıf payı yalnız rapor; `audit_raw39.py` ek klasörde geçer. Birleşik 120 grupta T8 ve bölme bazında sınıf oranı raporlanır |
| Rapor | Ana, ek ve birleşik; tek rapor gate'i üçünü birlikte kapsar. En yakın eğitim–test α uzaklıkları raporlanır |
| Sıra | pilot → ana tam üretim → ek kuru çalıştırma → ek duman → ek tam üretim (aynı anda koşmaz) |
| Statik adım | S-a39 ve S-b39, kilitlenen analiz kümesi üzerinde koşar: 120 grup ya da §3 (c) altında 60 grup; kilit ekleri Sa39 ve Sb39 bu kümeye göre yazılır |

## 3. Birleştirme ve bağlayıcılık (önceden kayıtlı)

- **(a) Birincil analiz birleşik 120 grubu kullanır** (test 18 grup; grup bootstrap iki koşuyu kapsar). Koşu bazında (ana / ek) sonuçlar ikincil tanıdır.
- **(b) Ek koşu bağlayıcıdır.** Kullanıcı onayı yalnız yürütmeyi ve kaynak kullanımını kapsar; ana koşunun test bölmesi sonuçlarına bakılarak verilmez. Her karar `run_log.jsonl`'a ve `docs/PROJECT_STATE.md`'ye yazılır; kayıt uygulanan dalın harfini verir ve yalnız ek koşunun çıktılarına atıf yapar; ana koşunun test bölmesi sayılarına bakılmaz (tek istisna (vi)'daki etki denetimi).
  - **Değişmezlik:** Bu kart gate PASS aldığında `on_kayit/`'e dondurulur; SHA-256'sı ve zamanı `docs/PROJECT_STATE.md`'ye ve ek koşunun `run_log.jsonl`'ına yazılır. Bu kayıttan sonra, bu genişletme kapsamında şunlar değiştirilmez: `gen_core39.py` (SHA `e6de3220…`) ve dondurulmuş tanımlar — `on_kayit/IEEE39_VERI_SOZLESMESI.md` (`35e7810f…`), `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` (`3de0e469…`), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5.md` (`ed7ebe68a410c036a7e4fc4642ad8deae9840683cda53091dcc3f851370059dc`), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5a.md` (`f0ed157c89f4418b3912fd9229ff9a222e0efd6a4b6df824202edc2ef59c8937`) ve bu kartın `on_kayit` kopyası. Yalnız `full39.py` düzeltilebilir.
  - (i) **Kod hatası:** `full39.py`'nin bu tanımlardan sapması; bir sınama, `audit_raw39.py` ya da yeniden üretilebilir bir karşı örnek bunu göstermelidir. Kod tanımlara uygun çalışırken bir ölçütün geçmemesi kod hatası değildir; `full39.py` parametreleri (yedek aday sayısı, durdurma eşikleri, bütçe varsayılanı vb.) yeniden ayarlanarak "düzeltilmez".
  - (ii) **Ek kuru çalıştırma, duman ya da ek koşu (i)'deki bir kod hatası yüzünden geçmezse** (ek koşu `success = true` bittikten sonra bulunan hata dahil): `full39.py` düzeltilir ve adım yinelenir.
    - Ek koşunun kendisi için yineleme hakkı birdir; aynı bölme dosyası ve tohumlar kullanılır.
    - Her `full39.py` düzeltmesinden sonra ana kip eşdeğerlik denetimi (§2 Kod satırı) yeni sürümle yinelenir.
    - Hata ana kipin de koştuğu `full39.py` kodundaysa (ör. etiket derleme), önce (vi) uygulanır.
  - (iii) **Bellek ya da commit durdurması:** süreç sayısı düşürülür ve koşu sürdürülür (`--nproc`). İptal nedeni değildir.
  - (iv) **Bütçe aşımı:** koşu durur ve kullanıcıdan bütçe artışı istenir; onaylanırsa yeni bütçe `--budget` ile verilip koşu sürdürülür.
  - (v) **Ana koşu kullanılamaz durumdaysa** — `success = false`, `audit_raw39.py` ana klasörde geçmiyor ya da (vi)'ya göre ana kayıtları etkileyen bir hata var: **(c) uygulanmaz.** Kullanıcı karar verene kadar DSA analizi yapılmaz.
  - (vi) **Ortak kod ya da tanım sorunu:** sorun `gen_core39.py`'de, dondurulmuş tanımlarda ya da ana kipin de koştuğu `full39.py` kodundaysa önce (i)'deki gibi gösterilir. Sonra ana kayıtların etkilenip etkilenmediği yeniden üretilebilir bir denetimle belirlenir.
    - Denetim TDS kullanabilir; TDS ek koşunun bütçesinden düşülür.
    - Denetim yalnız etkilenen kayıt sayısını raporlar; bölme bazında sınıf sayısı vermez; kaydında ana koşu çıktılarına atıf yapılabilir.
    - Dal seçilmeden önce gate üçünü birlikte denetler: sorunun kanıtı, yerinin sınıflandırması (`gen_core39.py` / tanımlar / `full39.py`) ve etki sonucu.
    - Denetim herhangi bir nedenle (bütçe, bellek dahil) tamamlanamazsa (v) uygulanır, (c) değil.
    - Ana kayıtlar etkileniyorsa (v) uygulanır.
    - Etkilenmiyorsa: sorun `gen_core39.py`'de ya da tanımlardaysa (c) uygulanır (değişmezlik kuralı); yalnız `full39.py`'deyse (ii) uygulanır.
- **(c) Yedek analiz kümesi (her durumu kapsar):** izinli adımlardan sonra şu üç koşul birlikte sağlanmazsa birincil analiz ana koşunun 60 grubunda (test 9 grup) yapılır ve açıkça raporlanır:
  - ek koşu, `gen_core39.py` SHA `e6de3220…` ve yukarıdaki dondurulmuş tanımlarla (SHA'ları değişmezlik kaydında) bir `report.json` üretmiş;
  - bu raporda sınıf payı dışındaki bütün ölçütler geçmiş;
  - `audit_raw39.py` ek koşu klasöründe geçmiş.

  Bu, şunları da kapsar: (ii)'deki tek yinelemenin de geçmemesi; kod hatası olmayan bir kuru çalıştırma ya da duman başarısızlığı (ör. bir grubun 8 adaydan 5 geçerli dağılım üretememesi); tam üretim durdurmaları (`solver_fail`, `flat_rate`); `--nproc 2`'de de bellek ya da commit sınırının aşılması (S5 kuralı 2'nin altına izin vermez); onaylanmayan bütçe artışı; S5 kuralının başlangıçta 2'den az süreç vermesi ve kullanıcının kaynak sağlayamaması; (vi)'da ana kayıtları etkilemeyen bir `gen_core39.py` ya da tanım sorunu.

  (c) uygulanırsa **A39-6 (b)'nin betimleyici karşılaştırma kuralı** (sözleşme §1.1: %95 aralığı sıfırı dışlamadıkça üstünlük iddiası yok) M-39 sözleşmesini bağlar.
- **Sınıf payı (ek koşu ve ek duman):** yalnız raporlanır, geçme koşulu değildir. Bu yüzden ek koşunun `report.json`'unda `success = false` görünebilir; (c) `success` alanına değil, sınıf payı dışındaki ölçütlere bakar. "Azınlık payı < %15 ise kullanıcıya götürülür" kuralı yalnız ana koşu içindir; ek koşuda sınıf payı yalnız rapordur.
- **Klasörler:** ek kuru çalıştırma, duman ve ek koşu sürüm ekli klasörlere yazılır. Başarısız klasörler kanıt olarak değiştirilmeden saklanır, birleştirilmez. (i)'ye göre hatası gösterilmiş bir klasör (c)'deki üç koşulu sağlasa da kullanılmaz. Analiz, kalan klasörlerden izinli en son koşuyu kullanır.
- Birincil analizin 120 grupta yapılması, (c)'deki koşulların sağlanmasına ve (v)'in uygulanmamasına bağlıdır.
- **Analiz kümesinin kilitlenmesi:** analiz kümesi (hangi koşu klasörleri ve 120 ya da 60 grup), birleşik rapor gate'i geçtiğinde ve herhangi bir DSA test değerlendirmesinden önce ana kilit IEEE39'da kilitlenir (sözleşme §8). Kilitten sonra bulunan bir hata (ii) ya da (vi) ile ele alınır; bu, veriyi ya da analiz kümesini değiştirirse önceki ve sonraki sonuçların ikisi de raporlanır ve değişiklik test sonrası sapma olarak kaydedilir.
- **(d) Zaman kanıtı:** bölme dosyası için §2 "Bölme dosyası" satırı. (b)/(c) kurallarının dondurulma zamanı, değişmezlik kaydındaki zamandır.

## 4. B-A3 kaydı (sözleşme §4.2 pilot ön koşulu; kayıt amaçlı)

[S, `runs/ieee39_ba3/ba3_compare.json`; betik `runs/ieee39_ba3/ba3_compare.py` (SHA `9ab9a6fcdc0043f0…`; çıktı `ba3_compare.json` `f2b6b06e…`); kaynak `kaynaklar/case39/case39.m`, SHA `440833f9…`, MATPOWER deposundan 3 Kasım'da kullanıcı onayıyla indirildi; gate turu 1 bağımsız ayrıştırmayla doğruladı]: ANDES ieee39 varyantı MATPOWER `case39`'dan belirgin biçimde farklıdır:
- Toplam yük: ANDES 58,56 pu P / 17,35 pu Q; MATPOWER 62,54 / 13,87. Yüklü bara 19 / 21; 8 barada P ya da Q farkı (ör. bara 39: 4,0 / 11,04 pu P; bara 3: 6,0 / 3,22).
- Jeneratör Q sınırları ANDES'te çok daha geniştir (ör. bara 34 QMAX 6,11 / 1,67; MATPOWER QMIN'lerinin 6/10'u 0 ya da pozitif); Pmax'lar 6 makinede farklıdır.
- **Sonuç:** v0.2 §13'teki "MATPOWER `case39` ile eşdeğerlik iddia edilmez; sonuçlar ANDES varyantı içindir" sınırı doğrulanmıştır. Hiçbir karar değişmez. Kayıt ayrıca `docs/PROJECT_STATE.md`'ye işlenir.

## 5. Değişiklik izi

**v0.1 → v0.2 (gate turu 1: BLOCK):** B1 §3 (b) Değişmezlik maddesi, (c) SHA'larla, (d); B2 §2 Ön koşullar (ana başarı + audit, ek kuru çalıştırma, duman grubu ve geçme koşulları, klasör adları, kullanıcı onayı kapsamı); B3 §3 (ii), (v), (vi) ve (c) kapsam listesi açık metinle. N1 §2 Kod satırı eşdeğerlik temeli ve arşiv; N2 Kapsam ve Köken satırları; N3 Rapor satırı, klasör ve kilit sonrası hata kuralı; N4 Statik adım satırı; N5 tohum listesi (pilot 11, (12, i)); N6 zaman ve B-A3 kanıt kaynakları.

**v0.2 → v0.3 (gate turu 2: BLOCK, dar):** B1 §2 duman eşiği %80 (`STOP_FLAT`) / %90 ölçüt; B2 §2 eşdeğerlik denetiminin dosyaları adıyla; N1 S5/S5a tam SHA; N2 (c) S5 kaynak yokluğu; N3 B-A3 betiği proje içinde; N4 azınlık kuralının kapsamı.
