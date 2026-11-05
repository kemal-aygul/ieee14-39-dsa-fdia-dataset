# IEEE39 dağıtık üretim: makine talimatı (Claude Code için) — taslak v0.3.2

> **Taslak; uygulanmaz.** Üretim yalnız şu üç dosya repoda (`origin/main`) varken başlayabilir: yürütme protokolü `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md`, parça planı `on_kayit/ieee39_shard_plan.json` ve pilot dondurma kaydı `on_kayit/ieee39_freeze.json`. Biri yoksa yalnız durumu bildir; kullanıcı isterse §0a'daki makine bilgisi adımını yap (TDS yok) ve dur. Sürücü ve komutlar faz H1'de yazıldı (`generator/ieee39_makine.sh`, `generator/full39.py`, sürüm8 `297bb456`; kod gate'inden geçti, S6 ile H2'de dondurulacak); bu belge o kodun GERÇEK davranışını anlatır (v0.3.2: v0.3.1'deki varsayımsal arayüz düzeltildi). Ayrıntı: `plan_taslak/IEEE39_DAGITIK_URETIM_PLANI.md`.

Bu dosya, dört makinenin her birinde çalışan Claude Code oturumu içindir. Repo kuralları (`AGENTS.md`) her zaman geçerlidir; bu talimat yalnız dağıtık üretimin işleyişini ekler. Makineler: **Makine 1–4** (kısa Mk1–Mk4); Mk1 koordinatördür.

## 0. Oturum başında

1. Kullanıcıya sor: **"Bu kaç numaralı makine (1, 2, 3 ya da 4)?"** Cevap gelmeden hiçbir kurulum, koşu ya da git işlemi yapma.
2. Makine numarası dosyasını oku: Windows `%LOCALAPPDATA%\ieee39\makine_no`, Linux `~/.cache/ieee39/makine_no`. Varsa ve cevapla farklıysa ikisini göster, kullanıcıya hangisinin doğru olduğunu sor. Yoksa cevabı yaz. (Sürücü bu dosya `<k>` ile uyuşmazsa başlamaz; yoksa kendisi yazar.)
3. Ön koşullar; biri sağlanmazsa dur ve kullanıcıya söyle:
   - Üç başlangıç dosyası (yukarıdaki kutu) `origin/main`'de var.
   - `gh auth status` geçiyor; `gh api repos/kemal-aygul/ieee14-39-dsa-fdia-dataset --jq .permissions.push` `true`; `gh api user --jq .login` parça planında bu makineye yazılan kullanıcı adıyla aynı. Değilse repo sahibinden yazma yetkili davet istenir. (Sürücü bunu başlarken kendisi de denetler; uyuşmazlık HALT.)
   - Makinede başka bir IEEE39 sürücüsü ya da büyük koşu çalışmıyor: **`surucu.lock`** (sürücü ömrü boyunca) ve **`cpu.lock`** (yalnız TDS adımı süresince; Mk1 koordinatör işleri de alır) numara dosyasıyla aynı klasörde (§2a). Canlı sürücüyü gösteren `surucu.lock`'tur; `cpu.lock` bekleme aralarında boştur.
   - `origin/uretim/ieee39-mk<k>` dalındaki son `HEARTBEAT` başka bir makine adı taşımıyor (aynı numara iki makinede olamaz; sürücü de `host` karşılaştırır).
4. Durumu belirle (§1) ve kullanıcıya **bu makinenin buradan sonuna kadar** yapacağı işleri göster: adımlar, toplam TDS, tahmini süre, eşitleme beklemeleri, makine dalına push'lar, sabitlenecek commit. Statik iş ve Release yüklemeleri varsa ayrı onay gerektirdiklerini belirt.
5. **Tek onay [K, kullanıcı, 3 Kasım]:** kullanıcıdan bir kez açık "evet" al. Bu onay, sabitlenmiş commit'le bu makinenin kalan bütün **dinamik** adımlarındaki (F0, ana ve ek koşu parçaları) TDS koşularını, eşitleme beklemelerini, BEKLIYOR sonrası yeniden başlatmayı ve makine dalına push'ları kapsar. İş HALT olmadıkça başka onay sorma. Statik iş ve Release yüklemeleri bu onayın dışındadır (§1 son satırlar). Onaydan sonra sürücüyü başlat (§2).
6. Makine 1 değilsen: bilimsel karar, gate, dondurma, kilit, `main`'e push, Release yayımlama ve başka makinenin dalına ya da varlığına dokunmak **yasak**. Mk1'de koordinatör işleri (pilot, eşdeğerlik sınaması F1b, duman, birleştirme, gate'ler, kilitler, `main`) sürücünün dışındadır ve her biri ayrı kullanıcı onayı ister; TDS harcayanlar `--lock-run` ile çalışır (§2d).

## 0a. Makine bilgisi (üretimden önce; TDS yok)

Üç başlangıç dosyası henüz yokken de yapılabilir; amacı parça planından önce makineleri tanımaktır (plan §11, D-7).

1. Makine numarasını sor (§0.1) ve kullanıcıya bu adımın ne yapacağını söyle: donanım bilgisini toplamak ve makine dalına küçük bir JSON göndermek. Bu push için kullanıcıdan açık "evet" al.
2. Topla: işletim sistemi ve sürümü, işlemci modeli, fiziksel ve mantıksal çekirdek, fiziksel RAM, boş RAM, commit sınırı ve boş commit (Windows), boş disk, `python --version` (3.12 kurulu mu), `git` ve `gh` sürümleri, `gh api user --jq .login`, yazma yetkisi (`gh api repos/kemal-aygul/ieee14-39-dsa-fdia-dataset --jq .permissions.push`). Kişisel veri (kullanıcı adı dışında), parola ya da belirteç **toplama**.
3. S5 kuralına göre bu makinede kaç süreç çıkacağını hesapla: min(4, ⌊(boş commit − 2 GB) / 1 GB⌋, ⌊(RAM − 4 GB) / 1 GB⌋); 2'nin altındaysa kullanıcıya söyle.
4. `makine_bilgisi/mk<k>.json` olarak `uretim/ieee39-mk<k>` dalına (yoksa oluşturarak) commit + push et. `main`'e push etme. Başka bir şey yapma. (Bu dal eski bir `origin/main`'den oluşmuş olabilir; sürücü onu devralır, §2b.)

## 1. Durum belirleme

Durum `origin` üzerindeki işaret dosyalarından okunur. Satırlar sırayla denetlenir; **koşulu sağlanan ilk satır** yapılacak işi verir. Sürücü bu tabloyu kendisi uygular (`main_loop`, `generator/ieee39_makine.sh:515-536`); Claude yalnız beklenen durumu kullanıcıya gösterir.

| Koşul | Bu makinenin işi |
|---|---|
| Makine dalında `runs/ieee39_codetest_mk<k>/compare_v2.json` yok ya da `pass ≠ true` | **F0** |
| `origin/main:runs/ieee39_full_v1/phase_done_main.json` yok | **Ana koşu** (§3); parça `runs/ieee39_full_v1_parca<k>/` (kendi parçan bittiyse bekle) |
| `origin/main:runs/ieee39_full_v1_ext_smoke_<sürüm8>/phase_done_ext_smoke.json` yok | Bekle (Mk1: ek kuru çalıştırma ve duman) |
| `origin/main:runs/ieee39_full_v1_ext_<sürüm8>/phase_done_ext.json` yok | **Ek koşu** (§3); parça `runs/ieee39_full_v1_ext_<sürüm8>_parca<k>/` (kendi parçan bittiyse bekle) |
| `origin/main:on_kayit/analiz_kumesi_kilidi_ieee39.json` yok | Bekle (Mk1: birleşik rapor gate'i ve ana kilit) |
| Sabitlenmiş committe S7 kartı ve statik kod SHA'ları yok | Dinamik iş bitti: `MAKINE_TAMAM (dinamik)`; sürücü temiz çıkar (çıkış 0) |
| Statik işaretleri eksik | **Statik** (S7'ye göre): sürücüde YOKTUR; yeni bir commit sabitlenip kullanıcı **yeniden onay** verdikten sonra |

`<sürüm8>` = sabitlenmiş ağaçtaki `gen_core39.py` + `full39.py` baytlarının SHA-256'sının ilk 8 hanesi. Bir koşu içindeki adım (P1, Y1, P2, Y2, P3, Y3, P4), parça klasöründeki `phase_done_<adım>.json` dosyalarından okunur; sürücü bir adımı ancak `phase_done` dosyası **push edilmişse** tamam sayar.

## 2. Sürücü

Başlatma (Git Bash gerekir; ana çalışma ağacının kökünden, makine numarası zorunlu):

Windows (PowerShell, bağımsız süreç):
```powershell
Start-Process -WindowStyle Hidden bash -ArgumentList "generator/ieee39_makine.sh <k>" -WorkingDirectory <repo>
```
Linux:
```bash
setsid nohup bash generator/ieee39_makine.sh <k> >/dev/null 2>&1 &
```
Bayraklar (yalnız ilgili yeni onaydan sonra): `--repin` (sabit commit'i ana ağacın şimdiki HEAD'ine taşır), `--reapproved` (HALT sonrası, Mk1 sebebi giderdiğinde HALT.json'u kaldırıp sürer). ANDES python'u `ANDES_PY` ortam değişkeninden ya da `<ana ağaç>/.venv-andes` altından bulunur (§3).

### 2a. Konumlar (Windows `%LOCALAPPDATA%\ieee39\`, Linux `~/.cache/ieee39/`; `MDIR`)
- `makine_no`; **`surucu.lock`** (sürücü örneği, tüm ömür; canlılık = pid + süreç başlangıç zamanı); **`cpu.lock`** (yalnız TDS adımı sırasında; içinde `role` = `surucu` ya da `koordinator`).
- `mk<k>/PINNED_COMMIT` (JSON: sabit commit, zaman, makine, ana ağaç yolu; `ieee39_makine.sh:19,65`), `mk<k>/surucu.log` (günlük), `mk<k>/snap/` (diğer makine parçalarının anlık görüntüleri), `mk<k>/state/` (adım işaretleri), `mk<k>/pay_current.json` (Mk1'in son pay dosyası).
- Çalışma ağacı: ana ağacın yanında `ieee39-uretim-mk<k>/` (dal `uretim/ieee39-mk<k>`). Makine dalı kökü işaretleri: `HALT.json`, `BEKLIYOR.json`, `BEKLEME_ASIMI.json`, `HEARTBEAT`, `MAKINE_TAMAM`, `runs/ieee39_makine_mk<k>_ozet.json`; parça çıktıları `runs/<koşu>_parca<k>/`, F0 `runs/ieee39_codetest_mk<k>/`.

### 2b. Ne yapar
- İki aşama: ana ağaçtan başlar (kilit, kimlik, sabitleme, çalışma ağacı), sonra sabitlenmiş ağaçtaki kopyasını **çocuk süreç** olarak çalıştırır; kodu ve tanımları yalnız sabitlenmiş ağaçtan kullanır. `surucu.lock`'u üst süreç tutar.
- Sabit commit: ilk başlatmada ana ağacın HEAD'i; P'de S6, `ieee39_shard_plan.json`, `ieee39_freeze.json` ve sürücü bulunmalıdır, yoksa başlamaz (78). Sonraki başlatmalar kayıtlı P'yi kullanır; `origin/main` hiç birleştirilmez (yalnız §1'deki varlık denetimleri okunur). Eski §0a dalı olduğu gibi devralınır; dal ucu P'yi içermiyorsa yalnız P'nin kendisi `git merge --no-ff` ile alınır. TDS'den önce S6'daki SHA'lar doğrulanır (S6 biçimi H2'de doğrulanacak varsayımdır); sabitlenmiş ağaçta yerel değişiklik → HALT.
- Satır sonu: sürücünün bütün git komutları `core.autocrlf=false` ile çalışır; çalışma ağacında dosyaları elle `git checkout`/düzenlemeyin (HALT `tree_changed`).
- Adımlar sırayla P1 → Y1 → P2 → Y2 → P3 → Y3 → P4 (+ `audit_raw39.py --shard`); kesilirse aynı komutla sürer. Her adımın temiz bitişinden sonra manifestle (phase_done + commit gövdesinde SHA'lar) commit ve push; kısmi push yok. 6 saatte bir `HEARTBEAT`.
- **Eşitleme:** diğer makinelerin `phase_done_<adım>.json`'ı gelene kadar 15 dakikada bir `git fetch`; diğer parçalar o dosyanın EKLENDİĞİ commit'ten dışa aktarılır (yalnız manifestteki dosyalar). `full39.py --sync` (deterministik; **kendi parçan `--shard <k>` ile verilir**) çalışır. Mk1 `sync_Y<n>.json` ve `pay_<n>.json`'u kendi dalına yayımlar; öteki makineler kendi sync dosyalarını Mk1'inkiyle (satır sonu normalleştirilerek) karşılaştırır; fark HALT.
- **Bütçe ve çökme payı (plan §3):** pay dolunca `full39.py` çıkış 75 verir ve parçada `BEKLIYOR.json` (kind `budget` ya da `crash`) yazar. Karar yalnız toplam kullanım > bütçe (budget) ya da toplam çökme ≥ eşik (crash_limit) olduğunda verilir; toplam aşım en çok makine sayısı × bir iş kadar olabilir (her makine tavanını en çok bir iş aşar). Mk1 `--pay` ile yeniden dağıtır: **koşan makinenin tavanı düşürülmez; serbest bütçe yalnız BEKLIYOR işaretli (ve eşitlemede bariyerdeki) makinelere gider.** Tavan = kullanım ise BEKLIYOR çözülmez.
- **BEKLIYOR çıkışı (75):** `BEKLIYOR.json` (pay işareti: yalnız kind `budget`|`crash`) ve pay dışı `BEKLEME_ASIMI.json` (48 saat bekleme aşımı, `cpu.lock` beklemesi) ayrı dosyalardır; ikisi de adım temiz bitince ve sürücü yeniden başlayınca kaldırılır. Pay dışı işaret pay mantığını etkilemez.
  - **Mk1 dışı makineler her BEKLIYOR'da (75) çıkar.** Mk1 dalında yeni `pay_<n>.json` görününce (tavan kullanımın üstünde) **aynı komutla elle yeniden başlatılmalıdır** (yeni onay gerekmez, sabit commit aynıysa). Hızlı yeniden başlatılmazsa yeni payı "koşan" sayılıp rezervasyon olarak tutulur ve Mk1 (ya da bekleyen öteki makine) bütçeyi alamaz.
  - **Mk1 sürücüsü çıkmaz:** kendi 75'inde pay yeniden dağıtılır; tavan kullanımın üstüne çıkmıyorsa TDS'siz bekler (15 dk yoklama), diğer makinelerin bütçeyi bırakması beklenir; yeniden denemeler yalnız GERÇEK artışta sayılır (bütçe 20; çökme: dondurulmuş eşik + 100). Mk1 sürücüsü dışında diğer makinelerin BEKLIYOR işaretini ve durum değişikliklerini izler.
  - **Bekleme 48 saati aşarsa** sürücü `BEKLEME_ASIMI.json` push edip 75 ile çıkar. **Mk1 çıkarsa bütün koordinasyon (eşitleme dosyaları, paylar) durur**; Mk1 en kısa sürede yeniden başlatılmalıdır.
- **Durumlar ve çıkış kodları:** 0 MAKINE_TAMAM (dinamik) | **2 HALT** (HALT.json push edilir; yeniden başlatma `--reapproved` + yeni onay ister; sebep Mk1'e bildirilir) | 64 kullanım | **75 BEKLIYOR** (temiz) | **78 başlamadı** (ön koşul, kilit ya da `HALT.json` var; TDS yok, HALT.json yazılmaz). `full39.py` kendi içinde 75 (pay doldu), 76 (eşitleme için parçalar henüz tamam değil; sürücü bekleyip yeniden dener), başka sıfırdan farklı kod (durdu ⇒ HALT) kullanır.
- **HALT nedenleri:** sıfır olmayan çıkış, `stop.json`, denetim ya da karşılaştırma FAIL, SHA ya da yazar/kimlik uyuşmazlığı, sabitlenmiş ağaç değişmiş, push hatası, aynı numarayla ikinci makine, disk (< 2 GB), yeni onay gerektiren `pay_` kararı (`budget`/`crash_limit`).

### 2c. İşletim kuralları
- **Sürücüyü Görev Yöneticisi ile (ya da `taskkill /F bash.exe` ile) öldürmeyin.** Sürücü `cpu.lock`'a python'un pid'ini yazmaz; bash öldürülürse TDS işçi süreçleri yetim kalabilir ve kilit bayat görünür. Düzgün durdurma: Git Bash'te sürücü sürecine `kill -TERM <pid>` (sürücü TDS süreç ağacını öldürür, kilitleri bırakır; `tests/h1/test_driver_kill.sh` bunu sınar). Zorla öldürme sonrası yeniden başlatma bir `crash` olayı sayar (çökme payına yazılır).
- Linux'ta ağaç öldürme yolu (SIGSTOP + SIGKILL) kodda var ama gerçek makinede denenmedi.
- Aynı numarayla ikinci sürücü başlatılamaz (`surucu.lock`, 78).

### 2d. Koordinatör TDS işleri (Mk1; pilot, F1b, duman…)
`bash generator/ieee39_makine.sh <k> --lock-run -- <komut …>`: `cpu.lock`'u (`role=koordinator`) alır, komutu çalıştırır, kilidi bırakır; kilit başkasındaysa (çalışan sürücünün TDS adımı) komut çalışmaz, çıkış 78. **F1b** (plan §6.1): `full39.py --full --groups g1,g2 --run-root ieee39_f1b_<ad> …` yalnız pilot dışı eğitim grupları ve üretim dışı çıktı köküyle (`ieee39_full_v1…` adları, `--ext`, `--smoke`, `--dry` reddedilir); manifestte `run_root`, `groups_subset`.

## 3. Sürücünün koştuğu komutlar (başvuru için)

Ortam (Windows düzeni; Linux'ta `Scripts/python.exe` yerine `bin/python`):
```bash
python -m venv .venv-andes            # Python 3.12
.venv-andes/Scripts/pip install -r requirements-andes.txt
export ANDES_PY="$PWD/.venv-andes/Scripts/python.exe" PYTHONIOENCODING=utf-8
```

**F0** (≈ 350 TDS, ≈ 15 dk; `cpu.lock` altında):
```bash
"$ANDES_PY" verify_locks.py
"$ANDES_PY" generator/code_test39.py --approved --out ieee39_codetest_mk<k>
"$ANDES_PY" generator/compare39.py runs/ieee39_codetest_mk<k> runs/ieee39_codetest_v2   # → compare_v2.json (anahtar `pass`); pip freeze denetimi dahil
```

**Koşu** (ana; ek için `--ext`; her komut `generator/full39.py --full [--ext]` ile başlar, parça planı `on_kayit/ieee39_shard_plan.json`):
```bash
"$ANDES_PY" generator/full39.py --full --shard <k> --shard-plan on_kayit/ieee39_shard_plan.json --codetest ieee39_codetest_mk<k> --step P1 --approved [--pay-file <Mk1 pay_<n>.json>]
"$ANDES_PY" generator/full39.py --full --sync Y1 --shard <k> --shard-plan on_kayit/ieee39_shard_plan.json --parts <her makinenin parça klasörü>   # arızasız durdurma, N-1, A10, dalga 1
... --step P2 ...      --sync Y2 ...      # çözücü durdurması
... --step P3 ...      --sync Y3 ...      # T13a, T15 listeleri
... --step P4 ...
"$ANDES_PY" generator/audit_raw39.py runs/ieee39_full_v1_parca<k> --shard
```
Mk1 ayrıca BEKLIYOR işaretlerinde `... --pay --shard 1 --shard-plan … --parts …` çalıştırır. Birleştirme (`--merge`), `--mark-done main|ext|ext_smoke`, gate ve kilit yalnız Mk1'de, sürücü dışında.

**`--mark-done` başarı tanımı** (kullanıcı kararı B6; dondurulmuş `VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md` §10.3 "Tam üretim"): bütün testler geçer ∧ `audit_raw39` geçer ∧ **eğitim bölmesi** noktalarından arızasız geçme oranı ≥ %90 ∧ **eğitim** sınırlayıcı değişikliği ≤ %5 ∧ κ başına T15'te 0 tutarsızlık ∧ **S\* dışındaki** her κ için çözücü belirsizlik ≤ %5. S\*'teki bir κ çözücü ölçütünü geçmezse engel değildir (önceden kayıtlı yedek: birincil analiz "yapılamadı" raporlanır, işaret yazılır). Diğer ölçütlerden biri geçmezse işaret yazılmaz, çıkış 1 ve ölçüt/κ yazılır (karar kullanıcıya). Sınıf payı ve test/doğrulama/kalibrasyon sayıları karara girmez.

## 4. Git ve veri

- Mk2–Mk4 yalnız `uretim/ieee39-mk<k>` dalına push eder ve yalnız taslak Release `data-ieee39-static-v1`'e kendi varlığını yükler. `main`'e push, Release yayımlama, başka varlığı silme asla.
- Commit mesajı: `IEEE39 <koşu> <adım> mk<k>: <özet>`. 50 MB'tan büyük dosya commit edilmez; `.gitignore`'a uyulur.
- Tamamlanan her adım hemen gönderilir; iş makinede yerel olarak birikmez.
- Makinenin bütün işi bittiğinde sürücü `runs/ieee39_makine_mk<k>_ozet.json` (dal, sabit ve son commit, yüklenen varlıklar) gönderir ve `MAKINE_TAMAM` yazar; Claude bunu kullanıcıya bildirir.

## 5. Kurallar (özet; ayrıntı `AGENTS.md`)

- Makinede aynı anda tek büyük koşu. S5: BLAS = 1, süreç sayısını kod seçer, ≤ 6 GB. "nproc < 2" HALT'tır.
- `gen_core39.py`, `on_kayit/` ve kilitli dosyalar değiştirilmez. Kodda hata görürsen düzeltme; HALT ve Mk1'e bildirim.
- Test bölmesinde sayım dışında istatistik hesaplama, gösterme, yorumlama.
- Durdurma kuralları (arızasız oran, çözücü, bütçe, çökme) koşu düzeyindedir; makine BEKLIYOR ya da HALT eder, kararı Mk1 verir.
- Sonuç raporlarken kanıt etiketini kullan; doğrulamadığın şeyi "bitti" diye bildirme.
