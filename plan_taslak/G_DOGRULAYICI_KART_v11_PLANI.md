# Plan: `verify_lock_graph` konum düzeltmesi + `_ek_G` madde 10 + veri kartları v1.1

**Durum:** taslak, 17 Kasım 2026. Kullanıcı talimatı [K, 17 Kasım 2026]: "bu işleri planla ve gerçekleştir" (üç iş: konum düzeltmesi, kartlar v1.1, `_ek_G` madde 10).
**Kapsam dışı:** kilitler, `on_kayit/`, `runs/` altındaki veri ve günlükler, release varlıkları (yeniden yükleme yok), push (kullanıcı ayrıca ister), M1-b.

## Paket K — kod (tek dosya: `generator/verify_lock_graph.py`, şimdiki SHA `abe386ba…`)

### K1. Denetim günlüğü (4b) konumdan bağımsız
Sorun [S]: `runs/*_graph_v1*/audit_access_log.jsonl` graf dosyalarını `E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/runs/<graf>/<dosya>` biçiminde kaydeder (ieee14: 247 mutlak + 321 köke göreli girdi). Doğrulayıcı girdinin üst klasörünü yalnız `os.path.abspath(gd)` ile karşılaştırır; arşiv başka köke açılınca 494 sahte FAIL. Ayrıca POSIX'te `E:/…` `os.path.isabs` için mutlak sayılmaz ve köke eklenir.
Değişiklik:
1. Mutlaklık: `os.path.isabs(p)` **veya** Windows sürücü biçimi `^[A-Za-z]:[\\/]` (POSIX'te de doğru sınıflama).
2. Eşleme sırası: (a) bugünkü kural — üst klasör yerel `gd` ile aynı → eşleşir (davranış korunur). (b) değilse ve girdi mutlaksa: eğik çizgiler `/`'ye çevrilir; üst klasör `'/' + graph_dir` (kilitteki göreli `runs/<graf>`, sondaki `/` atılmış) ile **biter**se (büyük/küçük harf duyarsız) girdi bu graf klasörüne eşlenir; önek = üst klasörün bu kuyruktan önceki kısmı.
3. Kilitteki `graph_dir` mutlaksa (b) uygulanmaz.
4. Bir kilitte (b) ile eşlenen girdilerin öneki tek olmalı; birden fazla farklı önek → FAIL `audit_access_log.jsonl birden fazla kayitli kok onegi`.
5. (b) kullanıldıysa bilgi satırı (uyarı değil, hata değil): `NOT  <tag>: <n> denetim gunlugu girdisi kayitli kokten (<önek>) depo kokune eslendi`. Uyarı sayısı değişmez; E: üzerinde (b) hiç tetiklenmez.
6. SHA kuralı aynen kalır: eşlenen her dosyanın kayıtlı SHA'sı diskle aynı olmalı. Başka graf klasörünü (ör. `runs/ieee14_graph_v2/`) gösteren girdi eşlenmez → bugünkü "kaydetmemis" FAIL'i.
Gerekçe: bağ dosya adı + SHA ile kurulur; kök öneki kanıt değeri taşımaz. Kilitli günlükler değişmez.

### K2. `_ek_G` madde 10: boş `decisions` hata
`decisions` boş dize, yalnız boşluk, boş liste ya da tüm öğeleri boş/boşluk olan liste → FAIL `decisions bos` (şimdi uyarı). Docstring madde 1 "(bos olabilir: uyari)" → "(bos: HATA)". Gerçek kilitlerde `decisions` 260 karakterlik dizedir [S] → sonuç değişmez.

### K3. Öz sınama eklemeleri (`--selftest`, gerçek `write_lock_graph.py` ile)
- `decisions` = `''`, `'   '`, `[]`, `['', ' ']` → her biri FAIL `decisions bos`.
- Günlükteki graf girdileri `E:/baska kok/runs/ieee14_graph_v1/<f>` yapılır (kilit SHA'sı `rehash`) → PASS, uyarı yok, `NOT` satırı var.
- Aynısı POSIX önekiyle `/srv/veri/runs/ieee14_graph_v1/<f>` → PASS.
- İki farklı önek → FAIL `birden fazla`.
- Yabancı önek + başka graf klasörü (`…/runs/ieee14_graph_v2/norm_train.json`) → FAIL `kaydetmemis: norm_train.json`.
- Yabancı önek + bayat SHA → FAIL `SHA diskle uyusmuyor`.
- Mevcut bütün beklentiler korunur.

### K4. Kabul ölçütleri (kod gate'i öncesi kanıt)
1. `--selftest`: `TUM BEKLENTILER KARSILANDI`.
2. E: üzerinde `--require ieee14,ieee39`: çıkış 0, `2 kilit dogrulandi, 0 hata, 0 uyari`, `NOT` satırı yok (davranış değişmedi).
3. Temiz ağaç: `git worktree add` (HEAD) başka köke; `ieee14_v2.zip` ve `ieee39_v1_core.zip`'ten yalnız `on_kayit/` ve iki graf klasörü üyeleri açılır; `--require ieee14,ieee39` → çıkış 0, 0 hata, 0 uyarı, iki `NOT` satırı (247'şer, önek `E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset`). Ağaç sonra kaldırılır.
4. `verify_locks.py`, `verify_locks39.py --require sb`, `verify_lock_z1.py --package all --require …` E:'de önceki sonuçlar (436/0, 575/0, 0 hata + 6 uyarı) — dokunulmayan dosyaların kontrolü.
5. `git diff --stat`: yalnız `generator/verify_lock_graph.py`.
Kod gate'i (gate-reviewer, Opus 5.5) diff + bu kanıtları bağımsız yeniden koşar; PASS'ten sonra kod commit'i.

## Paket B — belgeler (kod commit'inden sonra; yeni SHA'yı anar)

### B1. Veri kartları v1.1 (`VERI_KARTI_IEEE14.md`, `VERI_KARTI_IEEE39.md`)
Yalnız dağıtım ve doğrulayıcıyla ilgili satırlar; bilimsel içerik, sayılar ve §1–§6 (aşağıdaki §5.2 satırı dışında) değişmez.
- Başlık: Sürüm v1.1, 17 Kasım 2026; bir "Sürüm geçmişi" satırı (v1.0 14 Kasım; v1.1 değişiklik özeti); Durum satırı v1.1 belge gate'ini anar.
- IEEE14 §7: statik v1 maddesi → `data-ieee14-v2` (`ieee14_v2.zip`, 847 dosya, 710,2 MB, SHA `15cbd959…`; eski 365 dosya aynı SHA'larla içinde); eski release 17 Kasım'da silindi, etiketi duruyor, eski zip SHA'sı tarihsel kayıt. Z1/graf maddesi: büyük npz'ler artık arşivde. Mutlak yol maddesi: günlükler değişmedi; doğrulayıcı `<yeni SHA>` sürümünden itibaren köke göre eşler, `abe386ba…` sürümü konuma bağlıydı. Yayın maddesi güncellenir.
- IEEE39: 5. satır "Önemli" ve §7 → `data-ieee39-v1` (iki varlık, boyut ve SHA'lar `DATA_MANIFEST.md` tablosundan); "GitHub Release yoktur" maddesi kalkar; "Hangi klasör nerede" maddesi tarihsel [S, 14 Kasım] olarak kalır, arşiv notu eklenir; §5.2 mutlak yol satırı.
- §8 yayın kontrol listesi: madde 2 (paket kapsamı / IEEE39 dağıtım biçimi) özel release için karara bağlandı [K, 17 Kasım]; madde 4 (mutlak yol) doğrulayıcı tarafında çözüldü, günlükler değişmedi; madde 5: özel depo seçildi, DOI ve herkese açık erişim açık [A]. Diğerleri aynen.
- §9: yeni zip SHA'ları; eski statik zip "silinen release, tarihsel"; `verify_lock_graph.py` yeni SHA.
- §10 `_ek_G` madde 11 satırı: durum güncellenir. §11: v1.1 gate satırı.
### B2. `DATA_MANIFEST.md` (17 Kasım eki) ve `README.md`
- "Bu ekle güncelliğini yitiren ifadeler": kartların v1.1'de güncellendiği notu.
- Paketleme doğrulaması ve README "Büyük veri": 494 hata imzası `abe386ba…` sürümüne ait diye işaretlenir; yeni sürümle temiz ağaç beklentisi çıkış 0 + iki `NOT` satırı.
### B3. Belge gate'i
Olgu kontrolü (sayılar, SHA'lar, etiketler `gh release view` ile), kapsam (bilimsel içerik değişmemiş: `git diff` yalnız listelenen bölümler), test hijyeni. PASS → belge commit'i.

## Paket C — kayıt
`docs/DURUM.md` girdisi (plan gate, kod gate, belge gate, commit'ler, yeni SHA); "Sırada" satırı M1-b kararları. Push yapılmaz; kullanıcıya sorulur.

## Riskler
- (b) kuralı aynı adlı graf klasörü taşıyan başka bir depodan gelen günlüğü de kabul eder: SHA eşitliği zorunlu olduğundan içerik bağı korunur; önek NOT satırında görünür.
- Eski kartlar/belgeler (dondurulmuş `on_kayit/GRAF_URETIM_KARTI_G1b.md`) `abe386ba…`'yı anar: tarihsel kayıttır, değiştirilmez.

## Plan gate'i tur 1 (gate-reviewer, Opus 5.5, 17 Kasım 2026): koşullu PASS — R-1…R-11 aynen
Aşağıdaki maddeler yukarıdaki ilgili maddelerin yerine geçer ya da onlara eklenir; çelişkide bu bölüm esastır. Düzeltme: köke göreli dendiği yerde günlüğün 321 göreli girdisi 316 `runs/`'a, 5 depo köküne görelidir.

**R-1.** K1 madde 4 yerine: «4. Önek tekliği konumdan bağımsızdır. Bir kilitte, ters eğik çizgileri `/`'ye çevrilmiş üst klasörü `'/' + graph_dir` ile (büyük/küçük harf duyarsız) biten **bütün** mutlak girdilerin önekleri — (a) ile mi (b) ile mi eşlendiklerine bakılmaksızın — `casefold` edilerek toplanır; birden fazla farklı önek → FAIL `audit_access_log.jsonl birden fazla kayitli kok onegi`. `NOT` satırı yalnız (a) ile eşlenmeyip (b) ile eşlenen girdi sayısı > 0 ise basılır ve o sayıyı verir.» Gerekçeye: «Günlük `graph_files` içinde SHA ile kilitlidir; sonradan değişirse denetim 2 FAIL verir.»

**R-2.** K1 madde 1 yerine: «1. Mutlaklık platformdan bağımsız saf bir işlevle belirlenir: ters eğik çizgiler `/`'ye çevrildikten sonra `^[A-Za-z]:/` ya da `^/` ile başlayan yol mutlaktır; bu sınıflamada `os.path.isabs` kullanılmaz.» K1 madde 2'ye: «(b)'de `graph_dir` de ters eğik çizgileri çevrilmiş, sondaki `/` atılmış olarak kullanılır; dosya adı çevrilmiş dizgenin son `/`'sinden sonraki parçadır.»

**R-3.** K3'e: «(i) `decisions = ['karar', '']` → PASS, uyarı yok; `decisions = [None]` → FAIL `decisions bos`, istisna yok. (ii) `E:/baska kok/xruns/ieee14_graph_v1/<f>` → FAIL `kaydetmemis`. (iii) `E:/baska kok/runs/ieee14_graph_v1/alt/<f>` → FAIL `kaydetmemis`. (iv) `E:\baska kok\runs\ieee14_graph_v1\<f>` → PASS + `NOT`. (v) Girdilerin yarısı sentetik kökün kendi mutlak yolu, yarısı `E:/baska kok` → FAIL `birden fazla`. (vi) Sınıflama işlevi doğrudan: `E:/a`, `e:\a`, `/a`, `\srv\a` mutlak; `runs/a`, `E:a`, `a/b` göreli. (vii) Her PASS + `NOT` vakasında `NOT` satırındaki sayı yeniden yazılan girdi sayısına, önek beklenen dizgeye (`E:/baska kok`, `/srv/veri`) eşit denetlenir; `NOT` uyarı listesine girmez.»

**R-4.** K4-1 yerine: «`PYTHONUTF8=1 $P -B generator/verify_lock_graph.py --selftest --workdir <scratch>`: çıkış 0; son satır `ozet: TUM BEKLENTILER KARSILANDI`; `FAIL ` satırı 0; `PASS ` satırı = 33 (abe386ba) + K3/R-3 ile eklenen beklenti sayısı.»

**R-5.** K4-2'ye: «`git show HEAD:generator/verify_lock_graph.py` scratch'e yazılır; eski ve yeni sürüm E:'de `--root "E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset" --require ieee14,ieee39` ile koşulur; iki stdout bayt eşittir.»

**R-6.** K4-3 yerine: «3. `git worktree add --detach <W> HEAD` (W, E: deposunun dışında, scratch). `ieee14_v2.zip`'ten `runs/ieee14_graph_v1/*`, `ieee39_v1_core.zip`'ten `on_kayit/*` ve `runs/ieee39_graph_v1_88d748d4/*` `unzip -n` ile W'ye açılır. (i) Negatif kontrol: `$P -B <W>/generator/verify_lock_graph.py --require ieee14,ieee39` (HEAD sürümü) → çıkış 1, `494 hata, 0 uyari`, bütün FAIL'ler `kaydetmemis`. (ii) Yeni sürüm: `$P -B "E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/generator/verify_lock_graph.py" --root <W> --require ieee14,ieee39` (dosyanın SHA'sı kaydedilir ve commit edilecek SHA ile aynıdır) → çıkış 0, `0 hata, 0 uyari`, tam iki `NOT` satırı, her biri 247 ve önek `E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset`. Çıktılar scratch'e yazılır, SHA'ları DURUM'a girer. Sonra `git worktree remove --force <W>`; `git worktree list` yalnız önceki iki girdiyi (`ieee14-39-dsa-fdia-dataset`, `ieee39-h1`) gösterir.»

**R-7.** K4-4'te `--require …` yerine `--require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14,Z1b:ieee39,Z1d:ieee14,Z1d:ieee39` (çıkış 0, 0 hata, 6 beklenen uyarı). K4-5'e: «`git status --porcelain` yalnız ` M generator/verify_lock_graph.py` ve plan öncesi izlenmeyen dört dosyayı gösterir.» K1/K2'ye: «Dosya başı docstring'de madde 1 "(bos: HATA)", madde 4b yeni eşleme kuralını (a, b, önek tekliği, NOT) anlatır.»

**R-8.** B1 §8 madde 4 cümlesi yerine: «madde 4 kısmen: `audit_access_log.jsonl` mutlak yolları `verify_lock_graph.py` `<yeni SHA>` sürümünden itibaren dosya adı + SHA ile depo köküne eşlenir (temiz ağaç [S, 17 Kasım, K4-3]); günlükler ve kilit metni (madde 11) değişmedi. Diğer mutlak yol kayıtları açık [A]: IEEE14'te ör. `runs/static_b_0411896d/manifest.json` `static_a_dir` (§5.2, README "Bilinen sınır") ve S-a/S-b `audit.json`/`report.json` içindeki eski çalışma klasörü yolları; IEEE39'da ör. S-a39/S-b39 `manifest.json` `runs_root`, `audit.json`/`report.json` ve `ieee39_combined_v1` `report.json`/`t14.json` içindeki `C:\ieee39\…` yolları.» İki kartın §8 girişinde «hiçbiri yapılmadı» yerine «17 Kasım durumu maddelerde».

**R-9.** B1'e: (i) İki kartın §10 `_ek_G` madde 10 satırı: Hedef «§9 (kod)», Durum «Kodda çözüldü (`verify_lock_graph.py` `<yeni SHA>`)»; madde 11 satırı Durum «Kodda çözüldü (4b konumdan bağımsız)»; «Madde özeti» kilit metnini özetlemeye devam eder; yeni durum değeri IEEE14 §10 «Durum sözlüğü»ne eklenir. (ii) IEEE14 §7 «Yerel kopya» cümlesine: «(yerel diskler arasında; S-a/S-b ve graf/Z1 büyük dosyaları 17 Kasım'dan beri `data-ieee14-v2` arşivindedir)». (iii) IEEE39 §9 «Sorumlu doğrulayıcılar» parantezi: «arşivler açılmış her çalışma ağacında çalışır (temiz ağaç [S, 17 Kasım]); C: klonu notu 14 Kasım tarihlidir». (iv) İki kartın §7'sine: «§3–§4'teki "(yerel, git dışı)" notları git durumunu anlatır; dağıtım için bu bölüm esastır.» (v) Başlıktaki «Dayanak commit» kod commit'ine güncellenir; v1.0 dayanağı `9ef41bb` Sürüm geçmişi satırında kalır.

**R-10.** B2'ye: (i) DATA_MANIFEST «Bu ekle güncelliğini yitiren ifadeler» listesine 36. satır «Git dışı (yalnız E:)» başlığı, 44. satır (büyük npz'ler artık `ieee14_v2.zip`'te) ve 65. satır («doğrulama E:'de yapılır»; arşivlerle temiz ağaçta da yapılır) eklenir; kart satır atıfları v1.1 ile güncelliğini yitirdi diye işaretlenir (267 ve 234 §8'dedir). (ii) «Paketleme doğrulaması [S, 17 Kasım]» maddeleri silinmez ve yeniden yazılmaz; altına tarihli alt madde eklenir: 494 bulgu `abe386ba…` sürümünün ölçümüdür; `<yeni SHA>` ile aynı düzende çıkış 0, 0 hata, 0 uyarı, iki `NOT` satırı (247'şer) [S, K4-3, günlük SHA'sı]. README 87. satır aynı [S] sonucunu anar, «beklenti» olarak değil.

**R-11.** B3'e: «Eski release'in silindiği `gh release view data-ieee14-static-v1` hatasıyla, etiketin durduğu `git ls-remote --tags origin data-ieee14-static-v1` ile doğrulanır; `gh release view data-ieee14-v2 --json assets` ve `data-ieee39-v1` varlık adları ve boyutları DATA_MANIFEST tablosuyla karşılaştırılır. Belgeler ve DURUM POSIX'te koşu iddia etmez: «POSIX yol sınıflaması yalnız öz sınamada saf işlevle sınandı [S]; POSIX ana makinede koşulmadı [A].»»

**Benimsenen isteğe bağlı öneriler.** Öz sınamaya büyük harfli kuyruk (`E:/baska kok/RUNS/IEEE14_GRAPH_V1/<f>` → PASS + `NOT`) ve kilitte mutlak `graph_dir` (b uygulanmaz) vakaları; K4-3 W'de bir graf dosyasına bir bayt ekleme negatif kontrolü (`SHA uyusmuyor` ve `denetlenen graf dosyasi SHA diskle uyusmuyor` beklenir); K4 günlükleri scratch'te tutulur.
