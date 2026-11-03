# IEEE39 dağıtık üretim: makine talimatı (Claude Code için) — taslak v0.3.1

> **Taslak; uygulanmaz.** Üretim yalnız şu üç dosya repoda (`origin/main`) varken başlayabilir: yürütme protokolü `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md`, parça planı `on_kayit/ieee39_shard_plan.json` ve pilot dondurma kaydı `on_kayit/ieee39_freeze.json`. Biri yoksa yalnız durumu bildir; kullanıcı isterse §0a'daki makine bilgisi adımını yap (TDS yok) ve dur. Aşağıdaki komutlar, faz H'de yazılıp kod gate'inden geçecek kodun hedef arayüzüdür. Ayrıntı: `plan_taslak/IEEE39_DAGITIK_URETIM_PLANI.md`.

Bu dosya, dört makinenin her birinde çalışan Claude Code oturumu içindir. Repo kuralları (`AGENTS.md`) her zaman geçerlidir; bu talimat yalnız dağıtık üretimin işleyişini ekler. Makineler: **Makine 1–4** (kısa Mk1–Mk4); Mk1 koordinatördür.

## 0. Oturum başında

1. Kullanıcıya sor: **"Bu kaç numaralı makine (1, 2, 3 ya da 4)?"** Cevap gelmeden hiçbir kurulum, koşu ya da git işlemi yapma.
2. Makine numarası dosyasını oku: Windows `%LOCALAPPDATA%\ieee39\makine_no`, Linux `~/.cache/ieee39/makine_no`. Varsa ve cevapla farklıysa ikisini göster, kullanıcıya hangisinin doğru olduğunu sor. Yoksa cevabı yaz.
3. Ön koşullar; biri sağlanmazsa dur ve kullanıcıya söyle:
   - Üç başlangıç dosyası (yukarıdaki kutu) `origin/main`'de var.
   - `gh auth status` geçiyor; `gh api repos/kemal-aygul/ieee14-39-dsa-fdia-dataset --jq .permissions.push` `true`; `gh api user --jq .login` parça planında bu makineye yazılan kullanıcı adıyla aynı. Değilse repo sahibinden yazma yetkili davet istenir.
   - Makinede başka bir IEEE39 sürücüsü ya da büyük koşu çalışmıyor (makine kilidi `cpu.lock`, numara dosyasıyla aynı klasörde).
   - `origin/uretim/ieee39-mk<k>` dalındaki son `HEARTBEAT` başka bir makine adı taşımıyor (aynı numara iki makinede olamaz).
4. Durumu belirle (§1) ve kullanıcıya **bu makinenin buradan sonuna kadar** yapacağı işleri göster: adımlar, toplam TDS, tahmini süre, eşitleme beklemeleri, makine dalına push'lar, sabitlenecek commit. Statik iş ve Release yüklemeleri varsa ayrı onay gerektirdiklerini belirt.
5. **Tek onay [K, kullanıcı, 3 Kasım]:** kullanıcıdan bir kez açık "evet" al. Bu onay, sabitlenmiş commit'le bu makinenin kalan bütün **dinamik** adımlarındaki (F0, ana ve ek koşu parçaları) TDS koşularını, eşitleme beklemelerini, BEKLIYOR sonrası yeniden başlatmayı ve makine dalına push'ları kapsar. İş HALT olmadıkça başka onay sorma. Statik iş ve Release yüklemeleri bu onayın dışındadır (§1 son satırlar). Onaydan sonra sürücüyü başlat (§2).
6. Makine 1 değilsen: bilimsel karar, gate, dondurma, kilit, `main`'e push, Release yayımlama ve başka makinenin dalına ya da varlığına dokunmak **yasak**. Mk1'de koordinatör işleri (pilot, eşdeğerlik sınaması, duman, birleştirme, gate'ler, kilitler, `main`) sürücünün dışındadır ve her biri ayrı kullanıcı onayı ister.

## 0a. Makine bilgisi (üretimden önce; TDS yok)

Üç başlangıç dosyası henüz yokken de yapılabilir; amacı parça planından önce makineleri tanımaktır (plan §11, D-7).

1. Makine numarasını sor (§0.1) ve kullanıcıya bu adımın ne yapacağını söyle: donanım bilgisini toplamak ve makine dalına küçük bir JSON göndermek. Bu push için kullanıcıdan açık "evet" al.
2. Topla: işletim sistemi ve sürümü, işlemci modeli, fiziksel ve mantıksal çekirdek, fiziksel RAM, boş RAM, commit sınırı ve boş commit (Windows), boş disk, `python --version` (3.12 kurulu mu), `git` ve `gh` sürümleri, `gh api user --jq .login`, yazma yetkisi (`gh api repos/kemal-aygul/ieee14-39-dsa-fdia-dataset --jq .permissions.push`). Kişisel veri (kullanıcı adı dışında), parola ya da belirteç **toplama**.
3. S5 kuralına göre bu makinede kaç süreç çıkacağını hesapla: min(4, ⌊(boş commit − 2 GB) / 1 GB⌋, ⌊(RAM − 4 GB) / 1 GB⌋); 2'nin altındaysa kullanıcıya söyle.
4. `makine_bilgisi/mk<k>.json` olarak `uretim/ieee39-mk<k>` dalına (yoksa oluşturarak) commit + push et. `main`'e push etme. Başka bir şey yapma.

## 1. Durum belirleme

Durum `origin` üzerindeki işaret dosyalarından okunur. Satırlar sırayla denetlenir; **koşulu sağlanan ilk satır** yapılacak işi verir.

| Koşul | Bu makinenin işi |
|---|---|
| Makine dalında `runs/ieee39_codetest_mk<k>/compare_v2.json` yok ya da `pass ≠ true` | **F0** |
| `origin/main:runs/ieee39_full_v1/phase_done_main.json` yok | **Ana koşu** (§3); parça `runs/ieee39_full_v1_parca<k>/` |
| `origin/main:runs/ieee39_full_v1_ext_smoke_<sürüm8>/phase_done_ext_smoke.json` yok | Bekle (Mk1: ek kuru çalıştırma ve duman) |
| `origin/main:runs/ieee39_full_v1_ext_<sürüm8>/phase_done_ext.json` yok | **Ek koşu** (§3); parça `runs/ieee39_full_v1_ext_<sürüm8>_parca<k>/` |
| `origin/main:on_kayit/analiz_kumesi_kilidi_ieee39.json` yok | Bekle (Mk1: birleşik rapor gate'i ve ana kilit) |
| Sabitlenmiş committe S7 kartı ve statik kod SHA'ları yok | Dinamik iş bitti: `MAKINE_TAMAM (dinamik)`; sürücü temiz çıkar |
| Statik işaretleri eksik | **Statik** (S7'ye göre): ancak yeni bir commit sabitlenip kullanıcı **yeniden onay** verdikten sonra |

Bir koşu içindeki adım (P1, Y1, P2, Y2, P3, Y3, P4), parça klasöründeki `phase_done_<adım>.json` dosyalarından okunur; sürücü bunu kendisi yapar. Ana koşu kendi parçasında bittiyse ama birleşik işaret henüz yoksa iş "bekle"dir.

## 2. Sürücü

Windows (PowerShell, bağımsız süreç):
```powershell
Start-Process -WindowStyle Hidden bash -ArgumentList "generator/ieee39_makine.sh <k>"
```
Linux:
```bash
setsid nohup bash generator/ieee39_makine.sh <k> >/dev/null 2>&1 &
```
- Repo yanında `ieee39-uretim-mk<k>/` çalışma ağacında (`git worktree`, dal `uretim/ieee39-mk<k>`) çalışır; ana çalışma ağacına dokunmaz. Oturum kapansa da çalışır.
- Makine kilidini alır; kilit canlı bir süreçteyse başlamaz.
- Onay anındaki commit'i sabitler; TDS'den önce S6'daki dosyaların SHA'larını doğrular. Kodu ve tanımları yalnız sabitlenmiş ağaçtan kullanır; `origin/main`'i birleştirmez.
- **Sonradan okuduğu yollar (tam liste):** içerik + SHA: diğer makinelerin `runs/<koşu>_parca<j>/` klasörlerinde `phase_done` manifestinde listelenen dosyalar (manifestteki SHA'larla); Mk1 dalındaki `sync_Y<n>.json`, `pay_<n>.json`; yalnız Mk1 sürücüsü için diğer makinelerin `BEKLIYOR.json` ve `HALT.json` işaretleri. Yalnız varlık: `main`'deki `phase_done_main.json`, `phase_done_ext_smoke.json`, `phase_done_ext.json`, `on_kayit/analiz_kumesi_kilidi_ieee39.json` (§1'deki yollar). HALT: sabitlenmiş ağaçta yerel değişiklik ya da içerik SHA uyuşmazlığı; `main`'deki diğer değişiklikler yok sayılır.
- Adımları sırayla koşar; kesilirse aynı komutla sürer (anahtar bazında). TDS komutları `--approved` ile çağrılır (onay §0.5'te alındı).
- **Eşitleme:** diğer makinelerin `phase_done` dosyaları gelene kadar 15 dakikada bir `git fetch`. Y dosyasını kendisi hesaplar (`full39.py --sync`) ve `origin/uretim/ieee39-mk1` dalındaki Mk1 kopyasıyla karşılaştırır. Mk1 sürücüsü ayrıca diğer makinelerin BEKLIYOR işaretlerini izler ve görür görmez payları yeniden dağıtır.
- Her adımın temiz bitişinden sonra dosya listesi + SHA manifestiyle commit ve push; 6 saatte bir `HEARTBEAT` (makine adı, adım, TDS sayısı).
- **Durumlar:**
  - *devam:* adım temiz bitti; eşitleme bekleniyor; geçici ağ hatası (3 deneme);
  - *BEKLIYOR:* bütçe ya da çökme payı doldu ya da bekleme 48 saati aştı → işaret push edilir, sürücü temiz çıkar; sabit commit değişmediyse yeni onay olmadan aynı komutla yeniden başlatılabilir;
  - *HALT:* diğer her durum (sıfır olmayan çıkış, `stop.json`, denetim ya da karşılaştırma FAIL, SHA ya da yazar uyuşmazlığı, push/kimlik hatası, aynı numarayla ikinci makine, disk) → `HALT.json` push edilir, sürücü durur; yeniden başlatma yeni onay ister ve sebep Mk1'e bildirilir.

**Claude'un görevi:** kurulumu yapmak, sürücüyü başlatmak, oturum açıksa günlüğü izleyip adım geçişlerini, BEKLIYOR, HALT ve bitişi kullanıcıya bildirmek.

## 3. Sürücünün koştuğu komutlar (başvuru için)

Ortam (Windows düzeni; Linux'ta `Scripts/python.exe` yerine `bin/python`):
```bash
python -m venv .venv-andes            # Python 3.12
.venv-andes/Scripts/pip install -r requirements-andes.txt
export ANDES_PY="$PWD/.venv-andes/Scripts/python.exe" PYTHONIOENCODING=utf-8
```

**F0** (≈ 350 TDS, ≈ 15 dk):
```bash
"$ANDES_PY" verify_locks.py
"$ANDES_PY" generator/code_test39.py --approved --out ieee39_codetest_mk<k>
"$ANDES_PY" generator/compare39.py runs/ieee39_codetest_mk<k> runs/ieee39_codetest_v2   # → compare_v2.json; pip freeze denetimi dahil
```

**Koşu** (ana; ek için `--ext` ve ek klasör adları):
```bash
"$ANDES_PY" generator/full39.py --full --shard <k> --shard-plan on_kayit/ieee39_shard_plan.json --codetest ieee39_codetest_mk<k> --step P1 --approved
"$ANDES_PY" generator/full39.py --sync Y1 --parts <dört parça>     # arızasız durdurma, N-1, A10, dalga 1
"$ANDES_PY" generator/full39.py --full --shard <k> ... --step P2 --approved
"$ANDES_PY" generator/full39.py --sync Y2 --parts <dört parça>     # çözücü durdurması
"$ANDES_PY" generator/full39.py --full --shard <k> ... --step P3 --approved
"$ANDES_PY" generator/full39.py --sync Y3 --parts <dört parça>     # T13a, T15 listeleri
"$ANDES_PY" generator/full39.py --full --shard <k> ... --step P4 --approved
"$ANDES_PY" generator/audit_raw39.py runs/ieee39_full_v1_parca<k> --shard
```
Birleştirme, denetim, gate ve kilit yalnız Mk1'de, sürücü dışında.

## 4. Git ve veri

- Mk2–Mk4 yalnız `uretim/ieee39-mk<k>` dalına push eder ve yalnız taslak Release `data-ieee39-static-v1`'e kendi varlığını yükler. `main`'e push, Release yayımlama, başka varlığı silme asla.
- Commit mesajı: `IEEE39 <koşu> <adım> mk<k>: <özet>`. 50 MB'tan büyük dosya commit edilmez; `.gitignore`'a uyulur.
- Tamamlanan her adım hemen gönderilir; iş makinede yerel olarak birikmez.
- Makinenin bütün işi bittiğinde sürücü `runs/ieee39_makine_mk<k>_ozet.json` (dal, son commit, yüklenen varlıklar ve SHA'ları) gönderir ve `MAKINE_TAMAM` yazar; Claude bunu kullanıcıya bildirir.

## 5. Kurallar (özet; ayrıntı `AGENTS.md`)

- Makinede aynı anda tek büyük koşu. S5: BLAS = 1, süreç sayısını kod seçer, ≤ 6 GB. "nproc < 2" HALT'tır.
- `gen_core39.py`, `on_kayit/` ve kilitli dosyalar değiştirilmez. Kodda hata görürsen düzeltme; HALT ve Mk1'e bildirim.
- Test bölmesinde sayım dışında istatistik hesaplama, gösterme, yorumlama.
- Durdurma kuralları (arızasız oran, çözücü, bütçe, çökme) koşu düzeyindedir; makine BEKLIYOR ya da HALT eder, kararı Mk1 verir.
- Sonuç raporlarken kanıt etiketini kullan; doğrulamadığın şeyi "bitti" diye bildirme.
