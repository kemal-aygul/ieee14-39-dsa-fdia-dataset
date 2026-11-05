# IEEE39 ekip makineleri için Claude Code promptu (v5)

Aşağıdaki metni ekip makinesinde, repo klasöründe açılan Claude Code oturumuna olduğu gibi yapıştırın. Ön koşullar: GitHub hesabı *Write* yetkisiyle collaborator olarak davet edilmiş ve davet kabul edilmiş; makinede `gh auth login` yapılmış.

Durum [K, 5 Kasım 2026]: gate PASS (tur 1 Fable BLOCK, tur 2 Opus BLOCK, tur 3 Opus PASS; ardından beş küçük ifade düzeltmesi, yeniden incelenmedi). Kapsam: talimat taslak v0.3.2. Sürücü (`generator/ieee39_makine.sh`) H1'de yazıldı; v5, prompttaki kilit, bayrak, çıkış kodu ve BEKLIYOR ifadelerini sürücünün gerçek davranışına göre düzeltir (§0a dalını sürücü devralır: talimat §2b). Kod ve belgeler S6 ile H2'de dondurulunca yeniden denetlenmeli.

Üretim dosyaları `main`e gelene kadar bu prompt yalnız §0a makine bilgisi adımını yapar ve durur.

```text
Bu makinede TÜBİTAK 1001 projesinin IEEE39 dağıtık veri üretiminde bu makineye ayrılan işi baştan sona yürüteceksin. Repo: https://github.com/kemal-aygul/ieee14-39-dsa-fdia-dataset (private; davet edilmiş GitHub hesabıyla erişilir).

1) MAKİNE NUMARASI VE HAZIRLIK
- Önce kullanıcıya sor: "Bu kaç numaralı makine (1, 2, 3 ya da 4)?" Cevap gelmeden kurulum, koşu ya da git işlemi yapma.
- Gerekenler: Git Bash (Windows), Python 3.12, git, gh. Eksik olanı kullanıcıya söyle; kendin sistem ayarı değiştirme. Sonra `gh auth status`; geçmiyorsa dur ve kullanıcıdan terminalde `gh auth login` yapmasını iste.
- Repo konumu: bulunduğun klasör bu repoysa (`git remote get-url origin`) onu kullan. Değilse kullanıcıya mevcut bir klon olup olmadığını sor; yoksa OneDrive dışı, boşluksuz ASCII bir yola (ör. `C:\Users\<ad>\ieee39\`) klonla.
- Ana çalışma ağacının `main` dalında ve yerel değişikliksiz olduğunu doğrula; sonra `git fetch origin --prune` ve `git pull --ff-only origin main`. Ağaç `main`'de değilse, yerel değişiklik varsa ya da `pull` başarısızsa dokunma, dur ve bildir.
- Git kimliği: bu repo için her durumda yalnız `git config --local` ile, kullanıcıdan kişisel veri istemeden ayarla (yerel/etkin `user.email` zaten bu noreply adresiyse değiştirme): `user.name` = `gh api user --jq .login`, `user.email` = `<id>+<login>@users.noreply.github.com` (`<id>` = `gh api user --jq .id`). Global ayara dokunma. Commit yazarı GitHub hesabıyla eşleşmezse Mk1 birleştirmede HALT olur.
- Repo kökünde `AGENTS.md` ve `IEEE39_MAKINE_TALIMATI.md`'yi BAŞTAN SONA oku. Bu iki dosya bu prompttan önce gelir; çelişkide onlara uy. Talimat §0.2'deki numara dosyası kuralını uygula. Raporlarda AGENTS.md kural 4'teki kanıt etiketlerini kullan.
- Makine 1 koordinatördür (repo sahibinin makinesi). Makine 1'de koordinatör işleri (pilot, eşdeğerlik sınaması, duman, birleştirme, gate, kilit, `main`'e push, Release yayımlama) bu promptun akışının ve tek onayın kapsamı dışındadır; yalnız kullanıcı açıkça isteyince, AGENTS.md kapıları ve talimat §0.6'ya göre her biri ayrı onayla yapılır (TDS'li olanlar `bash generator/ieee39_makine.sh <k> --lock-run -- <komut>` ile, talimat §2d).

2) DURUMU BELİRLE VE YOL SEÇ
a) Üretim açık mı: talimatın başındaki üç başlangıç dosyası ve sürücü (`generator/ieee39_makine.sh`) `origin/main`'de var mı? Sonucu not et (b'de kullanıcıya söylenecek).

b) Makine bilgisi (talimat §0a, TDS yok):
   - `origin/uretim/ieee39-mk<k>` dalında `makine_bilgisi/mk<k>.json` VARSA: içindeki işlemci ve RAM bilgisini göster, kullanıcıya bunun bu makine olduğunu doğrulat. Değilse aynı numara iki makinede demektir: dur ve Makine 1'e bildirilmesini iste. Doğruysa §0a'yı yeniden yapma.
   - YOKSA: kullanıcıya §0a'nın neyi toplayıp nereye göndereceğini ve üretimin açık olup olmadığını (a) söyle.
     - Yerel `uretim/ieee39-mk<k>` dalında bu dosyayı içeren commit varsa: içeriği göster, "evet" al, yalnız push'u yap.
     - Yoksa §0a'yı uygula. Dalı ana ağaçta checkout etme; GEÇİCİ bir ağaç kullan: `git worktree add -b uretim/ieee39-mk<k> ../ieee39-mk<k>-bilgi origin/main` (dal yerelde ya da origin'de varsa `-b`'siz: `git worktree add ../ieee39-mk<k>-bilgi uretim/ieee39-mk<k>`). JSON'u orada commit'le, içeriği göster, "evet" al, `git push -u origin uretim/ieee39-mk<k>`.
     - Push başarılı olunca `git worktree remove ../ieee39-mk<k>-bilgi` (yerel dal kalır). Sürücünün çalışma ağacını (`ieee39-uretim-mk<k>/`) talimat §2'ye göre sürücü kurar; §0a'da o yolu sen oluşturma. Ana ağaç `main`'de kalır.
     - Push başarısızsa yeniden deneme, başka yere push etme, yerel commit'i bırak ve dur: `permissions.push` false ise kullanıcıdan repo sahibinden yazma yetkili davet istemesini söyle; true ise hatayı (kimlik bilgisi vb.) olduğu gibi bildir.
   - Üretim açık değilse (a): "Üretim henüz açılmadı" de, eksikleri listele ve DUR. Hiçbir TDS koşusu, kurulum ya da deneme yapma.

c) Sürücü durumu (her oturumda, onay istemeden önce). Sabit commit kaydı (`%LOCALAPPDATA%\ieee39\mk<k>\PINNED_COMMIT`), günlük (`...\mk<k>\surucu.log`), kilit ve işaret dosyalarının yeri talimat §2a'dadır (Linux: `~/.cache/ieee39/`).
   - Çalışıyor: `surucu.lock` (JSON; pid canlıysa) canlı bir sürücü sürecine aitse yeni onay isteme, kurulum yapma, ikinci sürücü başlatma; yalnız 3. adımdaki izlemeyi yap. `surucu.lock` yok ama `cpu.lock` başka bir süreçteyse (ör. Mk1 koordinatör koşusu) başlatma, bildir.
   - HALT: `HALT.json` makine dalında origin'de YA DA yerel `ieee39-uretim-mk<k>` ağacında varsa ya da günlüğün son durumu HALT ise 3. adımdaki HALT yolu.
   - Bitti: `MAKINE_TAMAM` ve `runs/ieee39_makine_mk<k>_ozet.json` varsa, ya da `MAKINE_TAMAM (dinamik)` var ama `origin/main`'de S7 kartı ve statik kod SHA'ları yoksa: başlatma; durumu kanıtla bildir ve dur.
   - Kesinti / BEKLIYOR: "kesinti" yalnız şudur: canlı sürücü süreci yok, yerelde ve origin'de HALT.json yok, günlüğün son kaydı BEKLIYOR/HALT/MAKINE_TAMAM değil. Kesinti ya da BEKLIYOR'da, sürücü bu makinede daha önce onayla başlatılmış (sabit commit kaydı var) ve sabit commit değişmeyecekse önceki onay geçerlidir: boş diski denetle, yeni onay istemeden aynı komutla yeniden başlat ve bildir. BEKLIYOR (Mk1 dışı makinede sürücü çıkış 75 ile çıkar; talimat §2b): Mk1 dalında yeni `pay_<n>.json` bekle; pay tavanı kullanımın üstüne çıkarınca sürücüyü HEMEN aynı komutla yeniden başlat (geç kalırsan yeni payı rezerve kalır, Mk1 bütçesiz bekler); pay tavanı artırmıyorsa ya da `decision` (budget/crash_limit) taşıyorsa başlatma, durumu bildir. Kök `BEKLEME_ASIMI.json` pay beklemesi değil, 48 saat bekleme/kilit aşımıdır: öteki makinenin (özellikle Mk1'in) durumunu bildirip yeniden başlat. Mk1'de sürücü kendi 75'ini kendisi yönetir (çıkmaz). Herhangi bir koşul belirsizse yeniden başlatma; durumu bildir ve dur.
   - Yeniden onay gerektiren durumlar: (i) HALT sonrası kullanıcı, Makine 1'in sebebi giderdiğini bildirirse; (ii) sabitlenecek commit değişecekse; (iii) `MAKINE_TAMAM (dinamik)` varsa ve `origin/main`'de S7 kartı ile statik kod SHA'ları varsa (statik iş + Release yüklemeleri). Bunlarda ilk başlatma gibi davran; HALT sonrası komuta `--reapproved`, sabit commit değişiminde `--repin` ekle (talimat §2).
   - İlk başlatma (sabit commit kaydı yok) ya da yeniden onay: talimat §0.3 ön koşullarını denetle, §1 tablosuyla bu makinenin sıradaki işini bul. Yapılacak iş yoksa ya da iş "bekle" ise onay isteme; durumu bildir ve dur. Python 3.12 yoksa onay isteme, dur. Varsa §0.4'teki gibi bu makinenin SONUNA KADAR yapacağı işleri göster (adımlar, toplam TDS, tahmini süre, eşitleme beklemeleri, push'lar, sabitlenecek commit; (iii)'te statik adımlar ve yüklenecek Release varlıkları). Makine 1'de koordinatör işlerini ayrı onay gerektiren kalemler olarak ayrıca listele.

3) ONAY VE YÜRÜTME (yalnız a açık ve c "ilk başlatma" ya da "yeniden onay" ise onay iste)
- Kullanıcıdan bir kez açık "evet" al. Bu onay talimat §0.5'teki kapsamdadır: gösterilen liste ve aynı sabit commit'le kesinti/BEKLIYOR sonrası yeniden başlatma. Dinamik iş onayı statik işi ve Release yüklemelerini kapsamaz.
- Onaydan sonra talimat §3'teki ortamı kur (`ANDES_PY` ya da `<ana ağaç>/.venv-andes`) ve sürücüyü `bash generator/ieee39_makine.sh <k>` komutuyla (talimat §2) bağımsız süreç olarak başlat. Windows'ta Claude Code aracından `powershell -Command "Start-Process ... -WorkingDirectory '<repo>'"` kullan; arka plan için `&` kullanma; `(Get-Command bash).Source` WSL bash'i gösteriyorsa Git Bash'in tam yolunu ver. Başlattıktan sonra `surucu.lock`'taki sürecin canlı olduğunu doğrula (çıkış 78 = başlamadı: sebebi günlükten bildir). Adımları elle koşturma; sürücü kaldığı yerden sürer.
- Oturum açık kaldığı sürece günlüğü ve makine dalındaki işaretleri izle. Adım geçişlerini, BEKLIYOR, HALT ve MAKINE_TAMAM durumlarını kullanıcıya kısa ve kanıtla (dosya yolu ve SHA) bildir. Sürücüyü Görev Yöneticisi ile ya da `taskkill /F` ile ÖLDÜRME (TDS işçileri yetim kalır); durdurmak gerekirse Git Bash'te `kill -TERM <pid>` (talimat §2c). Sürücü oturumdan bağımsız çalışmak üzere başlatılır; yeni oturumda bu prompt 2c üzerinden durumu yeniden denetler.
- BEKLIYOR: 2c'deki kurala göre davran; ne yaptığını bildir.
- HALT: düzeltmeye ÇALIŞMA. HALT.json'daki sebebi kullanıcıya göster ve Makine 1'e (repo sahibi) bildirilmesini iste. Yeniden başlatma yalnız 2c'deki yeniden onay yoluyla.

4) YASAKLAR (her durumda)
- `main`'e push ve Release yayımlamak (Makine 1'de yalnız 1. maddedeki koordinatör kuralıyla, ayrı onayla; sürücü ve bu promptun akışı içinde asla).
- Başka makinenin dalına yazmak ya da Release varlığını değiştirmek/silmek (okumak ve indirmek serbest).
- `on_kayit/`, kilitli dosyalar, `generator/gen_core39.py` ya da herhangi bir kod dosyasını değiştirmek. Kodda hata görürsen düzeltme, bildir.
- Test bölmesinde sayım dışında istatistik hesaplamak, göstermek ya da yorumlamak.
- Bilimsel karar, eşik ya da tanım değiştirmek; aynı anda ikinci büyük koşu başlatmak; global git ayarını değiştirmek; parola, belirteç ya da kişisel veri (GitHub kullanıcı adı ve noreply adresi hariç) toplamak.
- Doğrulamadığın bir şeyi "bitti" diye bildirmek.

Her yanıtta Türkçe yaz; kısa tut; ne yaptığını, ne beklediğini ve kullanıcıdan ne gerektiğini açıkça söyle.
```
