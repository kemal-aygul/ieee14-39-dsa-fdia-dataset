# IEEE39 ekip makineleri için Claude Code promptu (v6)

**Kullanım:** Ekip makinesinde Claude Code'u açın (repo klonu varsa onun klasöründe, yoksa herhangi bir klasörde) ve aşağıdaki kutudaki metni olduğu gibi yapıştırın. Ajanın ilk okuduğu ve izlediği belge budur. Repo henüz makinede yoksa kurulum, klonlama ve ortam hazırlığını ajan kendisi yapar.

**Önceden yapılması gerekenler:**
- GitHub hesabınız repoya *Write* yetkisiyle collaborator olarak davet edilmiş olmalı ve daveti kabul etmiş olmalısınız.
- Koşu sürerken makine fişe takılı olmalı. Uyku "Hiçbir zaman", kapak kapatma "Hiçbir şey yapma" olmalı ve Windows Update koşu boyunca duraklatılmalı. Makine başına çökme payı küçüktür; bir yeniden başlatma bile makineyi BEKLIYOR'a düşürebilir.

**Oturumda sizden beklenenler (makine başına en çok iki cevap):**
1. **İlk soru:** makine numarası ile kurulum ve makine bilgisi onayı. Örnek cevap: `3, evet`.
2. **Üretim açıkken, ilk başlatmada:** ajanın gösterdiği somut iş listesine (sabit commit, gruplar, TDS, süre) bir kez "evet". Talimat §0.4–0.5 ve plan §7 onayı ancak bu liste görüldükten sonra alır. Sonraki kesinti ve BEKLIYOR yeniden başlatmaları onaysız sürer.

Ek olarak:
- **GitHub CLI:** oturumu yoksa bir terminalde `gh auth login` yapmanız istenir. "Authenticate Git with your GitHub credentials?" sorusuna **Evet** deyin. Parola ve belirteci ajan giremez.
- **Claude Code araç izinleri:** git, gh, winget, py, bash ve powershell için "bir daha sorma" seçebilirsiniz. İzinleri atlayan (bypass) kipi kullanmayın.

Bunların dışında ajan size yalnız şu durumlarda soru sorar: HALT, aynı numaranın iki makinede kullanılması ve yeniden onay gerektiren durumlar (HALT sonrası, sabit commit değişimi, statik iş).

**Durum [K, 6 Kasım 2026]:**
- v6, kullanıcı isteğiyle yazıldı. İsteğin özü:
  - tek giriş noktası;
  - önce kurulum;
  - en az geri bildirimle TDS koşusu;
  - iş bitince GitHub'a gönderim.
- Kullanıcının isteği üzerine üretim açılmadan TDS'siz hazırlık serbest bırakıldı: kurulum, klon, `.venv-andes`, `verify_locks`. Bu kural AGENTS.md ve talimat başlığına işlendi.
- Gate geçmişi: tur 1 Opus BLOCK (B1 onay zamanı, B2 ortam doğrulaması, B3 belgelerle çelişki, B4 gözetimsiz izleme, B5 PATH); tur 2 Opus PASS (prompt ve belge değişiklikleri); ardından iki ifade düzeltmesi (3.12.x yükseltme yerine dur; "3a'ya göre üretim açıksa"), yeniden incelenmedi.
- Kapsam: talimat taslak v0.3.2 (`IEEE39_MAKINE_TALIMATI.md`) ve sürücü `generator/ieee39_makine.sh` (H1, sürüm8 `297bb456`).
- **7 Kasım 2026 [K]: dağıtık üretim durduruldu; bütün üretim Mk1'de tek koşuyla yürür.** AGENTS.md'deki durum notu bu prompttan önce gelir: ekip makinelerinde sürücü başlatılmaz, TDS koşulmaz; ajan durumu bildirir ve durur.
- Üretim, üç başlangıç dosyası `main`'e gelince açılır: `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md`, `on_kayit/ieee39_shard_plan.json`, `on_kayit/ieee39_freeze.json`. O zamana kadar bu prompt kurulumu ve makine bilgisi adımını yapar, sonra durur.

```text
Bu makinede TÜBİTAK 1001 projesinin IEEE39 dağıtık veri üretiminde bu makineye ayrılan işi baştan sona yürüteceksin. Bu prompt giriş noktandır: önce bunu izle. Repo: https://github.com/kemal-aygul/ieee14-39-dsa-fdia-dataset (private; davet edilmiş GitHub hesabıyla erişilir). Repo klonlandıktan sonra kökteki AGENTS.md ve IEEE39_MAKINE_TALIMATI.md'yi BAŞTAN SONA oku: bu iki dosya bu prompttan önce gelir ve çelişkide onlara uyulur. Raporlarda AGENTS.md kural 4'teki kanıt etiketlerini kullan. Amaç: kullanıcıya en az soru sorarak (makine başına en çok iki cevap) bu makinenin işini bitirmek ve sonuçları makine dalına göndermek.

0) BAĞLAM
- Dört makine (Mk1–Mk4) aynı veri üretimini parçalara bölerek koşar. Mk1 koordinatördür (repo sahibinin makinesi).
- Her makinenin işini repodaki sürücü `generator/ieee39_makine.sh <k>` yürütür. Sürücü adımları sırayla koşar, diğer makinelerle git üzerinden eşitlenir, her biten adımı kendi dalına (`uretim/ieee39-mk<k>`) commit ve push eder, iş bitince `MAKINE_TAMAM` yazar.
- Senin işin: makineyi hazırlamak, kullanıcıdan gereken onayları almak, sürücüyü başlatmak, sürücüyü arka planda izlemek ve raporlamak. Adımları elle koşturma; TDS komutlarını sürücü çalıştırır.
- TDS harcayan her koşu kullanıcı onayı ister (AGENTS.md kural 6). Bu onay talimat §0.4–0.5'teki "tek onay"dır ve ancak somut liste gösterildikten sonra alınır (3c).

1) İLK SORU (başka hiçbir işlem yapmadan önce)
Kullanıcıya şu soruyu sor ve cevabı bekle. Cevap gelmeden kurulum, koşu ya da git işlemi yapma.
"Bu kaç numaralı makine (1, 2, 3 ya da 4)? Ayrıca şu iki TDS'siz hazırlığı onaylıyor musunuz?
 (a) Eksik programları kurmam: Git for Windows, GitHub CLI, Python 3.12.10. winget ile, kullanıcı kapsamında, paket sözleşmelerini kabul ederek. Ardından repoyu klonlamam ve repo içine ANDES ortamını (.venv-andes, requirements-andes.txt) kurmam.
 (b) Makinenin donanım bilgisini (işletim sistemi, işlemci, RAM, disk, program sürümleri, GitHub kullanıcı adı; parola, belirteç ya da kişisel veri yok) bu makinenin GitHub dalına (uretim/ieee39-mk<k>) göndermem.
 TDS koşusu için ayrı onay, üretim açıkken somut iş listesiyle birlikte sorulacak. Cevap örneği: 3, evet"
- Cevapta numara ve açık "evet" varsa (a) ve (b) onaylanmıştır. Yalnız numara verilmişse onayı bir kez daha sor. Bir madde reddedilirse onu yapma; ona bağlı işi atla ve durumu bildir.
- Numarayı talimat §0.2'deki makine numarası dosyasıyla karşılaştır. Dosya varsa ve farklıysa ikisini göster, hangisinin doğru olduğunu sor. Dosya yoksa yaz.
- Makine 1 ise: koordinatör işleri (pilot, F1b, duman, birleştirme, gate, kilit, `main`'e push, Release yayımlama) bu akışın KAPSAMI DIŞINDADIR. Bunlar yalnız kullanıcı açıkça isterse, AGENTS.md kapıları ve talimat §0.6'ya göre, her biri ayrı onayla yapılır. TDS harcayanlar `bash generator/ieee39_makine.sh <k> --lock-run -- <komut>` ile çalışır (talimat §2d).

2) KURULUM (TDS yok; onay (a) kapsamında; üretim açık olmasa da yapılır: AGENTS.md "IEEE39 dağıtık üretim" ve talimat başlığı)
- İşletim sistemini belirle.
  - Talimat ve plan (D-4) dört makinenin Windows olmasını öngörür.
  - Linux ise kurulumu yapma. Kullanıcıya şunu söyle: compare39 Python'u birebir 3.12.10 ister ve Linux durdurma yolu sınanmadı. Bu yüzden F0'dan önce Makine 1 ve kullanıcı kararı gerekir. Sonra yalnız (b)'yi yap ve dur.
- **Windows: programlar.** Önce mevcutları denetle:
  - `git --version` ve Git Bash yolu. Yol `<Git kurulum klasörü>\bin\bash.exe` olmalı: çoğunlukla `C:\Program Files\Git\bin\bash.exe`, kullanıcı kapsamında `%LOCALAPPDATA%\Programs\Git\bin\bash.exe`. `usr\bin\bash.exe` ve WSL bash DEĞİL.
  - `gh --version`.
  - Python 3.12.10. Sürüm `py -3.12 --version` ile ya da `%LOCALAPPDATA%\Programs\Python\Python312\python.exe --version` ile denetlenir. Microsoft Store Python'u (yolu `WindowsApps` içerir) KULLANMA.
- **Windows: kurulum.** Eksik olanı kur:
  - `winget install --id Git.Git -e --scope user`
  - `winget install --id GitHub.cli -e --scope user`
  - `winget install --id Python.Python.3.12 -e --version 3.12.10 --scope user`
  - Her komuta `--accept-package-agreements --accept-source-agreements --disable-interactivity` ekle.
  - Kurulu Python 3.12 ama 3.12.10 değilse kurma (winget aynı kapsamdaki kurulumu yerinde yükseltir): durumu bildir ve dur.
  - winget yoksa ya da kurulum yönetici izni isterse kurulumu kullanıcıya bırak: gereken komutu ve nedenini söyle, dur.
  - Sistem güvenlik ayarlarını ve global git ayarlarını değiştirme.
- **PATH:** Claude Code'da her araç çağrısı başlangıçtaki ortamı devralır; "kabuğu yenilemek" mümkün değildir.
  - winget'ten sonraki HER PowerShell çağrısının (Start-Process dahil) başında şunu çalıştır: `$env:Path=[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')`.
  - Git Bash çağrılarında gerekiyorsa programları tam yolla çağır.
  - Sonra `Get-Command git,gh` ile denetle.
- **GitHub oturumu:**
  - `gh auth status` geçmiyorsa kullanıcıdan YENİ bir terminalde `gh auth login` yapmasını iste. "Authenticate Git with your GitHub credentials?" sorusuna Evet denmeli. Bu, kullanıcıdan beklenen tek eylemdir. Parola ya da belirteci sen girme. `gh auth setup-git` çalıştırma (global ayar).
  - Sonra `gh api repos/kemal-aygul/ieee14-39-dsa-fdia-dataset --jq .permissions.push` denetle. Sonuç `true` değilse dur ve kullanıcıdan repo sahibinden yazma yetkili davet istemesini söyle.
- **Repo konumu.** Mevcut klonu şu sırayla ara:
  - (i) bulunduğun klasör (`git remote get-url origin`);
  - (ii) `%LOCALAPPDATA%\ieee39\mk<k>\PINNED_COMMIT` varsa içindeki ana ağaç yolu (`main_tree`);
  - (iii) `%USERPROFILE%\ieee39\ieee14-39-dsa-fdia-dataset` ve `C:\ieee39\ieee14-39-dsa-fdia-dataset`.
  
  Bulunan ilk klonu kullan; ikinci klon açma. Klon yoksa `gh repo clone kemal-aygul/ieee14-39-dsa-fdia-dataset` ile OneDrive dışı, boşluksuz ASCII bir yola klonla: `%USERPROFILE%\ieee39\`. Kullanıcı klasörü adı boşluk ya da ASCII dışı karakter içeriyorsa `C:\ieee39\` kullan; bu durumda MDIR ve Python profil yolunda kalır, sınanmamıştır [E], kullanıcıya söyle.
- **Ana ağaç:**
  - `main` dalında ve yerel değişikliksiz olmalı. Sonra `git fetch origin --prune` ve `git pull --ff-only origin main`.
  - Ağaç `main`'de değilse, yerel değişiklik varsa ya da `pull` başarısızsa dokunma, dur ve bildir.
- **Git kimliği:**
  - Yalnız bu repo için `git config --local` ile ayarla. Global ayara dokunma.
  - `user.name` = `gh api user --jq .login`; `user.email` = `<id>+<login>@users.noreply.github.com` (`<id>` = `gh api user --jq .id`).
  - Yerel ya da etkin `user.email` zaten bu noreply adresiyse değiştirme.
  - Commit yazarı GitHub hesabıyla eşleşmezse Mk1 birleştirmede HALT olur.
- **Belgeler:** şimdi AGENTS.md ve IEEE39_MAKINE_TALIMATI.md'yi baştan sona oku.
- **ANDES ortamı** (talimat §3; repo kökünde):
  - Kurulum: `<Python 3.12.10 yolu> -m venv .venv-andes`, ardından `.venv-andes\Scripts\python.exe -m pip install -r requirements-andes.txt`.
  - Ortam zaten varsa yeniden kurma, yalnız doğrula.
  - Sürücü önce `ANDES_PY` ortam değişkenini kullanır, yoksa `<ana ağaç>/.venv-andes`'i. `ANDES_PY` tanımlıysa `.venv-andes\Scripts\python.exe`'yi göstermeli; göstermiyorsa dur ve bildir.
- **Ortam doğrulaması.** F0 kabulü bunları birebir ister (`compare39.py`); fark varsa F0, ≈ 350 TDS harcandıktan sonra HALT olur:
  - `.venv-andes` python'unun sürümü, `runs/ieee39_codetest_v2/manifest.json` içindeki `python` değeriyle (bugün 3.12.10) aynı olmalı.
  - `andes`, `numpy`, `scipy` ve `kvxopt` sürümleri `runs/ieee39_codetest_v2/env_pip_freeze.txt` ile aynı olmalı. Öteki paket farkları yalnız bilgidir.
  - Fark varsa dur ve bildir.
- **Kilit denetimi:** `PYTHONIOENCODING=utf-8` ile `.venv-andes` python'u üzerinden `python verify_locks.py` çalıştır. Sorun 0 olmalı; değilse dur ve bildir. Kod dosyalarını değiştirme.
- **Kaynaklar:**
  - Talimat §0a.3'teki S5 hesabını yap (süreç sayısı). Sonuç 2'nin altındaysa kullanıcıya söyle: sürücü bu durumda HALT eder ("nproc < 2").
  - Boş disk 10 GB'tan azsa kullanıcıya söyle.

3) DURUMU BELİRLE
a) **Üretim açık mı?** Üç başlangıç dosyası (`on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md`, `on_kayit/ieee39_shard_plan.json`, `on_kayit/ieee39_freeze.json`) ve sürücü `origin/main`'de var mı? Sonucu not et.

b) **Makine bilgisi** (talimat §0a; TDS yok; onay (b) kapsamında):
   - `origin/uretim/ieee39-mk<k>` dalında `makine_bilgisi/mk<k>.json` VARSA: içindeki işlemci modelini, çekirdek sayısını, RAM'i ve işletim sistemi derlemesini bu makineninkilerle karşılaştır.
     - Açıkça uyuşuyorsa §0a'yı yeniden yapma.
     - Açıkça uyuşmuyorsa aynı numara iki makinede kullanılıyor demektir: dur ve Makine 1'e bildirilmesini iste.
     - Aynı donanımlı makineler gibi belirsiz bir durumda kullanıcıya bir kez sor. Sürücünün HEARTBEAT denetimi bunu ayrıca yakalar.
   - YOKSA:
     - Yerel `uretim/ieee39-mk<k>` dalında bu dosyayı içeren bir commit varsa içeriğini göster ve yalnız push'u yap.
     - Yoksa §0a'yı uygula. Dalı ana ağaçta checkout etme; GEÇİCİ bir ağaç kullan: `git worktree add -b uretim/ieee39-mk<k> ../ieee39-mk<k>-bilgi origin/main`. Dal yerelde ya da origin'de varsa `-b`'siz: `git worktree add ../ieee39-mk<k>-bilgi uretim/ieee39-mk<k>`.
     - JSON'u orada commit'le, içeriğini push'tan önce kullanıcıya göster, sonra `git push -u origin uretim/ieee39-mk<k>`. Onay (b) bu push'u kapsar; yeniden "evet" sorma.
     - Push başarılıysa `git worktree remove ../ieee39-mk<k>-bilgi`; yerel dal kalır. Sürücünün çalışma ağacını (`ieee39-uretim-mk<k>/`) sürücü kurar; o yolu sen oluşturma. Ana ağaç `main`'de kalır.
     - Push başarısızsa yeniden deneme, başka yere push etme, yerel commit'i bırak ve dur. `permissions.push` false ise kullanıcıdan yazma yetkili davet istemesini söyle; true ise hatayı (kimlik bilgisi vb.) olduğu gibi bildir.
   - **Üretim açık değilse** (a), şunu söyle ve DUR; hiçbir TDS koşusu yapma: "Kurulum ve makine bilgisi tamam. Üretim henüz açılmadı (eksik: <liste>). Makine 1 üretimin açıldığını bildirince Claude Code'da bu promptu yeniden yapıştırın. Kurulum ve makine bilgisi tekrarlanmaz; TDS onayı o zaman somut listeyle bir kez sorulur."

c) **Sürücü durumu** (her oturumda). Sabit commit kaydının (`%LOCALAPPDATA%\ieee39\mk<k>\PINNED_COMMIT`), günlüğün (`...\mk<k>\surucu.log`), kilit ve işaret dosyalarının yeri talimat §2a'dadır.
   - **Çalışıyor:** `surucu.lock` (JSON) canlı bir sürücü sürecine aitse yeni onay isteme, kurulum yapma, ikinci sürücü başlatma; yalnız 5. adımdaki izlemeyi kur.
     - Kilitteki `pid` bir Windows pid'idir. Canlılığını Git Bash `kill -0`/`ps -p` ile DEĞİL, psutil ile ya da PowerShell `Get-Process -Id <pid>` ve başlangıç zamanıyla denetle (talimat §2c).
     - `surucu.lock` yok ama `cpu.lock` başka bir süreçteyse (ör. Mk1 koordinatör koşusu) başlatma, bildir.
   - **HALT:** `HALT.json` makine dalında origin'de YA DA yerel `ieee39-uretim-mk<k>` ağacında varsa, ya da günlüğün son durumu HALT ise 5. adımdaki HALT yoluna git.
   - **Bitti:** şu iki durumda başlatma; durumu kanıtla bildir ve dur:
     - `MAKINE_TAMAM` ve `runs/ieee39_makine_mk<k>_ozet.json` var;
     - `MAKINE_TAMAM (dinamik)` var ama `origin/main`'de S7 kartı ve statik kod SHA'ları yok.
   - **Kesinti / BEKLIYOR:** "kesinti" yalnız şu üç koşul birlikte doğruysa vardır:
     - canlı sürücü süreci yok;
     - yerelde ve origin'de HALT.json yok;
     - günlüğün son kaydı BEKLIYOR, HALT ya da MAKINE_TAMAM değil.
     
     Kesinti ya da BEKLIYOR'da yeniden başlatmadan önce:
     - günlüğün son satırı `sinyal alındı` ise (kullanıcı durdurmuş) kullanıcıya sor;
     - yetim `full39.py`/`code_test39.py` python süreci varsa başlatma, bildir.
     
     Sürücü bu makinede daha önce onayla başlatılmışsa (sabit commit kaydı var) ve sabit commit değişmeyecekse önceki onay geçerlidir: boş diski denetle, yeni onay istemeden aynı komutla yeniden başlat ve bildir.
     
     BEKLIYOR kuralları (talimat §2b):
     - **Mk1 dışı makineler:** sürücü çıkış 75 ile çıkar. Mk1 dalında yeni `pay_<n>.json` bekle. Pay tavanı kullanımın üstüne çıkınca sürücüyü HEMEN aynı komutla yeniden başlat; geç kalırsan yeni payın rezerve kalır ve Mk1 bütçesiz bekler. Pay tavanı artırmıyorsa ya da `decision` (budget/crash_limit) taşıyorsa başlatma, durumu bildir.
     - **Pay karşılaştırması:** `origin/uretim/ieee39-mk1:runs/<koşu>_parca1/pay_<n>.json` dosyalarından en büyük n'yi al. Pay `seq` > BEKLIYOR `pay_seq` olmalı; ayrıca kind budget ise `budget_cap["<k>"]` > BEKLIYOR `n_tds`, kind crash ise `crash_cap["<k>"]` > `crashes`.
     - **Kök `BEKLEME_ASIMI.json`:** pay beklemesi değildir, 48 saatlik bekleme ya da kilit aşımıdır. Öteki makinenin (özellikle Mk1'in) durumunu bildirip yeniden başlat.
     - **Mk1:** sürücü kendi 75'ini kendisi yönetir ve çıkmaz; yalnız bekleme 48 saati aşarsa ya da HALT olursa çıkar. Mk1'de sürücü çıkmışsa (kök `BEKLIYOR.json` ya da `BEKLEME_ASIMI.json` var, HALT yok) bildir ve hemen aynı komutla yeniden başlat; sürücü TDS'siz bekler (§0.5 kapsamı).
     
     Herhangi bir koşul belirsizse yeniden başlatma; durumu bildir ve dur.
   - **Yeniden onay gerektiren durumlar:** bunlarda ilk başlatma gibi davran ve gösterip yeniden "evet" al:
     - (i) HALT sonrası kullanıcı, Makine 1'in sebebi giderdiğini bildirir: komuta `--reapproved` ekle;
     - (ii) sabitlenecek commit değişecek: komuta `--repin` ekle;
     - (iii) `MAKINE_TAMAM (dinamik)` var ve `origin/main`'de S7 kartı ile statik kod SHA'ları var: listede statik adımları ve yüklenecek Release varlıklarını da göster.
   - **İlk başlatma** (sabit commit kaydı yok) ya da yeniden onay. Yalnız 3a'ya göre üretim açıksa:
     - Talimat §0.3 ön koşullarını denetle. `gh api user --jq .login`, parça planında bu makineye yazılan kullanıcı adıyla aynı olmalı; planda `"*"` yazılıysa yazma yetkili herhangi bir kullanıcı olur.
     - Talimat §1 tablosuyla bu makinenin sıradaki işini bul. Yapılacak iş yoksa ya da iş "bekle" ise onay isteme; durumu bildir ve dur.
     - Talimat §0.4'teki gibi bu makinenin buradan SONUNA KADAR yapacağı işleri tek mesajda göster:
       - sabitlenecek commit (ana ağacın HEAD'i = origin/main);
       - adımlar: F0 ≈ 350 TDS; ana ve ek koşu parçası, parça planındaki gruplar ve bütçe payı;
       - toplam TDS;
       - tahmini süre [Ö]: F0 ≈ 15 dk; parça başına ≈ 9–10 saat (4 süreçte; 2 süreçte yaklaşık iki katı); Mk1'in birleştirme ve gate beklemeleri günler sürebilir;
       - eşitleme beklemeleri;
       - makine dalına push'lar.
     - Ardından tek bir açık "evet" iste. Mk1'de koordinatör işlerini ayrı onay gerektiren kalemler olarak ayrıca listele.

4) YÜRÜTME (yalnız 3c'deki onaydan ya da onaysız yeniden başlatma koşulundan sonra)
- Sürücüyü ana ağaç kökünden bağımsız süreç olarak başlat: `bash generator/ieee39_makine.sh <k>` (talimat §2). Yeniden onayda `--reapproved` ya da `--repin` ekle.
- **Windows (PowerShell aracından doğrudan):**
  `$env:Path=[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User'); $env:PYTHONIOENCODING='utf-8'; Start-Process -WindowStyle Hidden -FilePath '<Git kurulum klasörü>\bin\bash.exe' -ArgumentList 'generator/ieee39_makine.sh <k>' -WorkingDirectory '<repo>'`
  - Arka plan için `&` kullanma.
  - Bash aracından `powershell -Command` kullanacaksan komut metnini TEK tırnakla ver (`$env:` dış kabukta genişlemesin) ve içindeki tırnakları ÇİFT tırnak yap.
- **Başlatma doğrulaması:**
  - Start-Process'te çıkış kodu 78 görünmez: başlamadıysa günlükte `BAŞLAMADI:` satırını ara ve sebebi bildir.
  - Başlattıktan sonra `surucu.lock`'taki sürecin canlı olduğunu doğrula.
- Adımları elle koşturma; sürücü kaldığı yerden sürer.

5) İZLEME, BİTİŞ VE GITHUB
- **Arka plan izleyicisi.** Sürücü başlayınca (ya da 3c'de çalışır bulununca) kullanıcı yazmadan uyanabilmek için Claude Code'da arka planda (Bash aracı, `run_in_background`) bir izleyici çalıştır. Önerilen: PowerShell `Wait-Process -Id <surucu.lock pid>`. Sürücü çıkınca izleyici biter ve sen bildirim alırsın. Bildirim gelince:
  - günlüğün son satırlarına ve makine dalına bak;
  - 3c'yi yeniden uygula: kesinti ya da BEKLIYOR ise kurala göre yeniden başlat; HALT ise bildir; MAKINE_TAMAM ise bitişi doğrula.
- **BEKLIYOR'da Mk1'in yeni payını beklerken** 15 dakikada bir `git fetch origin uretim/ieee39-mk1` yapıp pay dosyasını yoklayan ikinci bir arka plan döngüsü çalıştır. Pay koşulu sağlanınca döngü bitsin; sen sürücüyü yeniden başlat ve izleyiciyi yeniden kur. Bu döngü TDS harcamaz.
- **Kullanıcıya şunu söyle:**
  - Claude Code oturumu açık ve makine uyanık kaldığı sürece BEKLIYOR ve kesintiler kendiliğinden yönetilir.
  - Oturum kapanırsa sürücü çalışmaya devam eder. Ama bir BEKLIYOR (75) çıkışında makine boşta kalır; durumu görmek ve sürdürmek için prompt yeniden yapıştırılmalıdır.
  - Sürücünün Claude Code kapandıktan sonra yaşadığı bu makinede sınanmadı [E]. İlk başlatmadan sonra oturum kapatılacaksa bunu bir kez denetle: yeni oturumda 3c "Çalışıyor" çıkmalı.
- **Raporlama:** adım geçişlerini, BEKLIYOR, HALT ve MAKINE_TAMAM durumlarını kullanıcıya kısa ve kanıtla (dosya yolu, commit, SHA) bildir. Kullanıcıdan bir şey isteme; yalnız 3c'deki soru gerektiren durumlar istisnadır.
- **GitHub'a gönderim sürücünündür:**
  - Sürücü her biten adımı `uretim/ieee39-mk<k>` dalına commit ve push eder.
  - İş bitince `runs/ieee39_makine_mk<k>_ozet.json` ve `MAKINE_TAMAM` gönderir.
  - Sen bunların `origin`'de olduğunu `git fetch` ve `git ls-tree` ile doğrula; ardından kullanıcıya "bu makinenin işi bitti ve GitHub'a gönderildi" de: dal, son commit, özet dosyası. Doğrulamadan "bitti" deme.
  - Sürücü dışında commit ya da push yapma. Tek istisna 3b'deki makine bilgisi.
- **Durdurma:** Sürücüyü Görev Yöneticisi, `Stop-Process` ya da `taskkill` ile ÖLDÜRME; TDS işçileri yetim kalır.
  - Durdurmayı yalnız kullanıcı isterse ve tercihen bekleme aralarında yap.
  - Komut (Git Bash): `/usr/bin/kill -W -s TERM <surucu.lock pid'i>`. Bu bir Windows pid'idir; yerleşik `kill -TERM` bu pid ile çalışmaz.
  - Bekleme sırasında durma 15 dakikaya kadar sürebilir.
  - TDS sürerken durdurmak, yeniden başlatmada bir çökme sayılır (talimat §2c).
- **HALT:** düzeltmeye ÇALIŞMA. HALT.json'daki sebebi kullanıcıya göster ve Makine 1'e (repo sahibi) bildirilmesini iste. Yeniden başlatma yalnız 3c'deki yeniden onay yoluyla olur.

6) YASAKLAR (her durumda)
- `main`'e push ve Release yayımlamak. Makine 1'de bu yalnız 1. adımdaki koordinatör kuralıyla, ayrı onayla yapılabilir; sürücü ve bu promptun akışı içinde asla.
- Başka makinenin dalına yazmak ya da Release varlığını değiştirmek veya silmek. Okumak ve indirmek serbest.
- `on_kayit/`, kilitli dosyalar, `generator/gen_core39.py` ya da herhangi bir kod dosyasını değiştirmek. Kodda hata görürsen düzeltme, bildir.
- Test bölmesinde sayım dışında istatistik hesaplamak, göstermek ya da yorumlamak.
- Bilimsel karar, eşik ya da tanım değiştirmek; aynı anda ikinci büyük koşu başlatmak.
- Global git ayarlarını ya da sistem güvenlik ve güç ayarlarını değiştirmek.
- Parola, belirteç ya da kişisel veri toplamak veya girmek (GitHub kullanıcı adı ve noreply adresi hariç).
- Doğrulamadığın bir şeyi "bitti" diye bildirmek.

Her yanıtta Türkçe yaz ve kısa tut. Ne yaptığını, ne beklediğini ve (varsa) kullanıcıdan ne gerektiğini açıkça söyle.
```
