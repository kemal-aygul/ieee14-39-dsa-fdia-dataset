# IEEE39: ana koşudan sonraki adımların otonom yürütme planı (K1 eki)

**Durum:** v4 taslağı, 8 Kasım 2026, kök ajan. Gate tur 1 BLOCK verdi; bulgular 2, 3 ve 5 bu sürümde düzeltildi. 1 ve 4 kullanıcı kararıyla kapandı (8 Kasım). Gate tur 2 PASS (8 Kasım 2026); v4 yürürlükte. v4'teki değişikliklerin kaynağı `plan_taslak/SONRAKI_ADIMLAR_FABLE_INCELEMESI.md`'dir (master Fable tur 2 PASS). Değişiklikler iki gruptadır:
- **Kullanıcının 8 Kasım "Evet başla" onayının kapsamındakiler (D1–D3):**
  - §3: Windows Update hedefi 20 Kasım'a çekildi (#14). Biten her klasör için E: yedeği eklendi (#14, E4).
  - §5 C1′: S7 ile kod düzeltmeleri #1, #11 ve #12. Kod gate'i C2'den önce.
  - §4.1: EK60 §3(c) notu (#12).
- **Taslak olarak eklenenler (D5–D7).** Kullanıcı teyit etti [K, 8 Kasım 2026, "Kararlar için öneriler Seçenekler uygundur"]. L-val'in TDS onayı ayrıca alınacak (§2):
  - §4 A3/A9: fiziksel akıl sağlığı denetimleri yalnız raporlanır (R5).
  - §4: A9 ile B2 arasına L-val (#2) eklendi. Bu adım TDS ister ve ayrıca kullanıcı onayı gerekir. L-val'in reddedilmesi durumundaki dal da ekli.
  - §5 C4: kilit yazıcısı (#13), B2'den önce.
  - §5 C3: koşu kartları `on_kayit/` altında dondurulur.

Tanım, eşik ve bütçe değişmez. S7 ayrı bir sözleşme değişikliğidir ve kullanıcı kararı ister.

v3 durumu (7 Kasım 2026, kök ajan): Gate tur 2 BLOCK (Windows Update ön koşulu, C:/E: veri yolu; ikisi de yalnız yürütme) → v3'te düzeltildi. Gate tur 3 PASS; notları 1 ve 2 işlendi. Duman grup sayısı N, C3 kartlarında sabitlenir. Gate (Opus) tur 1 BLOCK (B1 statik onayı kendiliğinden kaydedilmiş, B2 statik duman adımları yok, B3 kuru/duman sonucu gate'siz, B4 kayıt sayıları ve süre, B5 güvenlik kuralları eksik) → bu sürümde düzeltildi. Bir yürütme planıdır; hiçbir tanımı, eşiği ya da bütçeyi değiştirmez.

## 1. İstek ve kapsam [K]

Kullanıcı, 7 Kasım 2026 (ana koşu sürerken): "daha kısa sonraki aşamaları da planla ve bunun bitişiyle tetiklenip başlayacak şekilde ayarla. pazartesi sabaha kadar otonom çalışıp 39 baralı test sisteminin sonuçlarını 14 baralı ile aynı seviyeye kadar getirelim".

**"14 baralı ile aynı seviye" bu planda veri katmanı ve kilitler demektir** [S, `docs/DURUM.md`, `MASTER_PLAN_IEEE14.md` §3]. IEEE14'te tamamlanmış olanların IEEE39 karşılığı:
- dinamik ana ve ek koşu;
- birleşik rapor ve analiz kümesi kilidi (EK60:28, :63; sözleşme §1:29);
- S-a39 (14.400 kayıt) ve S-b39 (129.600 kayıt) ile kilit ekleri `_ek_Sa39` ve `_ek_Sb39`. Bu sayılar A39-6 (a) [K] ile 120 grup içindir (sözleşme §11).

M1-a39 dışarıda kalır. Sözleşme Sb39 kilidini (§3) ve ayrı bir M-39 sözleşmesini (§12) şart koşar; o sözleşme kullanıcı kararları ister.

**Takvim [Ö]:**
- Ana koşu ≈ 2.080 TDS/sa ile ilerliyor; S4 tek başına ≈ 24 saat sürüyor. Bitiş 8 Kasım öğleden sonra ile 20:00 arası.
- Ek koşu ≈ 26–40 saat sürer, yani ≈ 10 Kasım biter.
- S-a39 birkaç saat sürer. S-b39, 60 grup için 10–30 saat kestirilmişti (sözleşme §9:302); 120 grupta ≈ 20–60 saat olur. Veri katmanının bitişi bu yüzden ≈ 11–13 Kasım'dır.
- **Pazartesi sabahına kadar:**
  - ana koşu bitmiş, gate'ten geçmiş ve `--mark-done main` yapılmış;
  - ek kuru çalıştırma ve ek duman bitmiş, gate'ten geçmiş;
  - ek koşu başlamış;
  - statik kod yazılmış ve kod sınamasıyla kod gate'inden geçmiş olur.

## 2. Onay kapsamı

- **TDS'li adımlar** (A1, A6, A8): K1 §4 onayı (K1:53). **L-val (v4) bu onayın kapsamında değildir.** Kendi kullanıcı onayını ister: kaç arama, kaç koşu ve kaç üretim-TDS eşdeğeri harcanacağı onaydan önce yazılır. Onay gelmezse zincir B2'de durur ve kullanıcıya gidilir. Kullanıcı L-val'siz B2'yi seçebilir; o durumda veri kartına şu iddia sınırı yazılır: "IEEE39 CCT etiketleri 5 s pencereyle, bağımsız doğrulamasız; yanlış-güvenli yönde yanlılık dışlanmadı".
- **Statik adımlar** (B3a–B4): bu plan onayları kendisi kaydetmez. Sözleşme her statik koşu için ayrı kullanıcı onayı ister ve duvar saati bütçesini ölçülmüş hızdan, onaydan önce kaydettirir (sözleşme :3, §3:105–106, §9:302–303).
  - Kullanıcıya §4.1'deki somut liste gösterilir ve tek bir "evet" alınır (K1:53 emsali). Yanıt DURUM'a yazılır.
  - "Evet" gelmezse zincir B2'de durur.
- **Kapsam dışı, kullanıcıya gider:**
  - Release ya da veri yayımlama;
  - M-39 sözleşmesi;
  - tanım, eşik ya da bütçe değişikliği;
  - sonuca bakılarak verilecek her karar;
  - duvar saati tavanının aşılacağının ölçülmesi.

## 3. Tetikleme ve güvenlik

- **Tetikleme:** gate'ler bağımsız gözden geçirme ister (AGENTS kural 5). Bu yüzden adımlar bir kabuk betiğiyle bağlanmaz; her geçişi kök ajan yapar.
  - Arka planda bir bekleme görevi her koşunun konsol günlüğündeki `CIKIS` satırını bekler ve kök ajanı uyandırır.
  - Saatlik cron (her saat :17) yedektir. `CIKIS` satırını, `stop.json`'ı, C: boş alanını (≥ 10 GB; K1:50) ve Windows Update duraklatma durumunu denetler.
- **Oturum ölürse hiçbir şey kendiliğinden başlamaz.** Bekleme görevi ve cron oturuma bağlıdır; o an çalışan TDS işi sürer. Bu yüzden her uzun adımdan önce sıradaki adım `docs/DURUM.md`'ye yazılır, yeni bir oturum oradan devam eder.
- **Koşu elle öldürülmez** (K1:51). Bu kural TDS işini de `--lock-run` sarmalayıcısını da kapsar.
- **Gate BLOCK olursa** gözden geçirici her bulguyu "yalnız yürütme hatası" ya da "ölçüt/tanım" diye etiketler.
  - Yalnız yürütme hataları düzeltilir ve gate'e bir kez yeniden verilir.
  - İkinci bir BLOCK ya da herhangi bir "ölçüt/tanım" bulgusu kullanıcıya gider; zincir bekler.
- **Uyanık tutma ve Windows Update:**
  - Makine fişte ve uyanık tutulur: uygulama isteği ve `C:\ieee39\uyanik_tut.ps1`.
  - (v3) Windows Update en az 13 Kasım'a kadar duraklatılmalıdır (K1:38); v4'te 20 Kasım (aşağıda). Bunu kullanıcı yapar.
    - 7 Kasım'da duraklatılmamıştı [S, kayıt defteri; etkin saatler 8–1, yani 01:00–08:00 yeniden başlatma penceresi]. Kullanıcıya 7 Kasım'da hemen bildirildi.
    - Zorunlu bir yeniden başlatma koşuyu öldürür ve bir çökme sayılır (sınır 3).
  - **v4:** Hedef en az **20 Kasım**. Veri katmanının bitişi ≈ 11–13 Kasım; S-b39'un 36 saatlik tavanı bunu 14–15 Kasım'a uzatabilir. 13 Kasım'da pay kalmıyor (#14).
  - **A8 ve B4'ün** (çok günlük iki koşu) başlaması için sert ön koşul, Windows Update'in en az 20 Kasım'a kadar duraklatılmış olmasıdır (v4; v3'te 13 Kasım). Değilse bu koşular ancak kullanıcı riski yazıyla kabul ederse başlar; kabul DURUM'a yazılır.
  - Saatlik denetim duraklatma olmadığını görürse kullanıcıya bildirir. Kısa adımlar (A2–A7, B1–B3a, B4a) sürer. A8 ve B4, duraklatma ya da yazılı risk kabulü gelene kadar başlamaz.
- **Veri yolu (seçenek a):**
  - Zincir sürerken `main` üzerinden yalnız kod, kartlar, planlar ve DURUM geçer; bunları E: ağacı commit edip push eder.
  - Koşu çıktıları (`runs/ieee39_*`) ve IEEE39 kilit dosyaları zincir boyunca `main`'e girmez (asıl kopya C: klonunda; v4: E: yedeği aşağıda). Kilit dosyası C:'de yazılır; SHA'sı DURUM'a geçer.
  - Zincirin sonunda (B4 sonrası ya da zincir daha erken bir noktada kalıcı olarak durursa, örneğin "evet" gelmediği için B2'de) çıktılar bir kez E:'ye taşınır. Kopya bayt düzeyinde birebir olmalı ve `phase_done_*` ile kilit dosyalarının SHA listelerine göre denetlenmelidir. Sonra E:'den commit edilir; büyük statik dosyalar `.gitignore`'a alınır.
  - **E: yedeği (v4, #14):** biten her klasör için. Tek kopya C:'de durmasın diye zincir boyunca alınır; yukarıdaki iki kural (commit yasağı, zincir sonunda taşıma) değişmez.
    - (i) **Ne zaman:** her `phase_done_*.json` (A4, A7, A9), B1 (`runs/ieee39_combined_v1/`), L-val (`runs/ieee39_labelval_v1/`), her kilit ve her ek (B2, B3, B4) yazıldıktan sonra. Kilit ya da ek `sha256` listesindeki **her dosya** kopyalanır. `audit.json` ve `phase_done` dosyasının kendisi `files` listesinde yoktur; bu ikisi doğrudan SHA ile denetlenir. Yedek denetimi düşerse zincir durmaz, ama kullanıcıya bildirilir ve kopya yinelenir. E:'de yanlışlıkla commit olmasın diye bu yollar `.git/info/exclude`'a eklenir.
    - (ii) **Nereye:** biten klasör ya da dosya, C:'den E: ağacında aynı göreli yola kopyalanır (`runs/<ad>/`, `on_kayit/<kilit>`). Kopya salt yedektir: commit edilmez ve C: zinciri onu girdi olarak okumaz.
    - (iii) **SHA denetimi:** kopya şu listelere göre denetlenir: `phase_done_*.json` `files` listesi (`full39.py:674,1180`), kilit `sha256` sözlüğü, ek `static_*_files` listeleri. exFAT, SHA denetimli bir kopya için yeterlidir.
    - (iv) **Kilit denetimi:** kilitler oluştuktan sonra her kopyada E: kökünde `verify_locks39.py --root <E:> --runs-root <E:…\runs> --require <seçici>` çalıştırılır. Seçici adıma göre değişir: B2 sonrası `main`, B3 sonrası `sa`, B4 sonrası `sb` (`verify_locks39.py:4`). B2'den önce kilit yoktur; o aşamada yalnız (iii) uygulanır.
    - (v) **Pull denetimi:** E: kopyaları E: ağacında izlenmeyen dosya olarak kalır. Aşağıdaki pull denetimi (ii) C:'nin izlenmeyen dosyalarına bakar; E: kopyaları onunla çakışmaz. IEEE39 çıktı desenleri `.gitignore`'a şimdiden eklenir.
  - C: klonu adımlar arasında yalnız `git pull --ff-only` yapar. Pull'dan önce iki şey denetlenir:
    - (i) `git diff --name-only HEAD..origin/main` dondurulmuş dosyalara ya da koşu koduna dokunmuyor;
    - (ii) aynı yol listesi C:'nin izlenmeyen dosyalarıyla (`git ls-files --others`) kesişmiyor.

## 4. Zincir

| # | Adım | Ön koşul | Komut (C: klonu) | Geçiş ölçütü |
|---|---|---|---|---|
| A1 | Ana koşu (sürüyor) | – | `--lock-run … full39.py --full --approved --rss-gb 0.44` | `CIKIS 0`; `run_log` son olayı `done` |
| A2 | Ana denetim | A1 | `audit_raw39.py runs/ieee39_full_v1` | çıkış 0 |
| A3 | Ana sonuç gate'i | A2 | gate: report, audit, run_log, v0.2 §10.3 ölçütleri, test hijyeni. Fiziksel akıl sağlığı denetimleri yalnız **raporlanır**, durdurma ölçütü değildir (v4, R5). Hepsi **yalnız eğitim bölmesinde** hesaplanır; test için yalnız sayım yapılır, kalibrasyon açılmaz. Raporlananlar: κ başına Spearman(CCT, P_crit), `v_fault` dağılımı, `crit_gen` baskınlığı, `above_range` / `unstable_then_fail` payları. Aynı satır A9 gate raporuna da eklenir | PASS (v3 ölçütleri değişmez) |
| A4 | `--mark-done main` | A3 | `full39.py --full --mark-done main` | `phase_done_main.json` |
| A5 | Ek kuru çalıştırma | A4 | `--lock-run … full39.py --full --ext --dry` (4 süreç) | `dry_report`: 300 çapa, eksik grup yok |
| A6 | Ek duman | A5 | `--lock-run … full39.py --full --ext --smoke --approved --rss-gb 0.44` | `CIKIS 0` |
| A7 | Duman denetimi | A6 | `audit_raw39.py runs/ieee39_full_v1_ext_smoke_297bb456`; `--full --ext --smoke --mark-done ext_smoke` | çıkış 0; `phase_done_ext_smoke.json` |
| A7g | Kuru + duman gate'i | A7 | gate: A5 `dry_report.json`, A6/A7 report, audit, phase_done | PASS |
| A8 | Ek koşu | A7g | `--lock-run … full39.py --full --ext --approved --rss-gb 0.44` | `CIKIS 0` |
| A9 | Ek denetim, gate, `--mark-done ext` | A8 | `audit_raw39.py runs/ieee39_full_v1_ext_297bb456` → gate → `--full --ext --mark-done ext` | PASS |
| L-val | Etiket doğrulaması (v4, #2) | A9 + kullanıcı onayı (TDS) + `labelval39.py` kod gate'i + kart gate'i | gate'li `generator/labelval39.py`: eğitim bölmesinden ≥ 100 güvenli etiketli arama, S* öncelikli; `cct_lo` denemesi **iki ayrı koşuyla** yeniden koşulur: (1) TPOST = 15 s, (2) h = 1/480. 100 aramada bu ≈ 660, 150 aramada ≈ 1.000 üretim-TDS eşdeğeridir. Güvensiz→güvenli yönü sınanmaz; bu tek yönlülük iddia sınırına yazılır, ya da θ yakınında küçük bir güvensiz alt örnekte `cct_hi` de h = 1/480 ile koşulur (inceleme E1; kullanıcı kararı). `labelval39.py`'yi C4 ile aynı paketteki claude-worker yazar ve kod gate'inden geçer; çıktı `runs/ieee39_labelval_v1/`; `gen_core39.py` değişmez | θ = 250 ms'de 0 çevrilme → gate PASS. Çevrilme varsa EK60 (v)/(vi): kullanıcı kararı ve sözleşme değişikliği; o zamana kadar B2 bekler |
| B1 | Birleşik rapor | A9 | `combined_report39.py` → `runs/ieee39_combined_v1/report.json` | gate PASS |
| B2 | Analiz kümesi kilidi | B1 + L-val PASS (ya da §2'deki kullanıcı kararıyla L-val'siz) + C4 | `on_kayit/analiz_kumesi_kilidi_ieee39.json`, gate'li kilit yazıcısıyla (C4) + yeni gate'li kilit denetimi (bkz. not) | gate PASS |
| B3a | S-a39 duman | B2 + C1 kod gate PASS + C1′ (S7 dondurulmuş + kod gate PASS) + C2 sonuç gate PASS + C3 + §4.1 "evet" | `static39.py --stage a --smoke N` | gate PASS |
| B3 | S-a39 | B3a | `static39.py --stage a --approved` | rapor + `audit_static39.py` + gate → `_ek_Sa39` |
| B4a | S-b39 duman | B3 | `static39.py --stage b --smoke N` | C3 kabulü ve denetim örneklemi sayılır (sözleşme §2.2 madde 7, 10); gate PASS |
| B4 | S-b39 | B4a | `static39.py --stage b --approved` | rapor + denetim + gate → `_ek_Sb39` |
| B5 | Kayıt | her geçiş | DURUM; E: ağacından `main` push | – |

**Not (B2 kilit denetimi):** `verify_locks.py` S6 §1'de dondurulmuştur ve değiştirilmez, yalnız çalıştırılır. IEEE39 kilitlerini denetlemek için yeni ve gate'li bir dosya yazılır (`verify_locks39.py`).

**Durma kuralları (K1 §4'ten aynen):**
- **S5 bellek durması:** bellek boşalınca aynı komutla sürdürülür.
- **Öteki her durma** kullanıcıya bildirilir ve zincir bekler: bütçe, crash_limit, çözücü, flat_rate, denetim çıkışı ≠ 0, `--mark-done` başarısızlığı, §3'teki gate kuralı.
- **"Birincil analiz yapılamadı":** bir S* κ çözücü ölçütünü geçemezse ve `success = true` kalırsa kullanıcıya hemen bildirilir. Bu yol önceden kayıtlı olduğu için zincir sürer.

### 4.1 Statik koşular için kullanıcıya sunulacak somut liste

| Adım | Komut | Girdi | Kayıt | TDS | Süreç | Duvar saati tavanı |
|---|---|---|---|---|---|---|
| S-a39 duman | `static39.py --stage a --smoke N` | 120 gruplu kilitli küme, ilk N eğitim grubu | küçük | 0 | 1 | 1 sa |
| S-a39 | `static39.py --stage a --approved` | `analiz_kumesi_kilidi_ieee39.json` | 14.400 | 0 | 1 | 4 sa (geçici; sözleşme §9:302) |
| S-b39 duman | `static39.py --stage b --smoke N` | S-a39 çıktısı | küçük | 0 | 1 | 2 sa |
| S-b39 | `static39.py --stage b --approved` | S-a39 çıktısı | 129.600 | 0 | 1 | 36 sa (geçici; sözleşme §9:302) |

- **Zamanlama:** liste kullanıcıya C2'den sonra, C2'de ölçülen süre kestirimleriyle doldurulmuş olarak gösterilir (sözleşme §9:302).
- **"Evet"in kapsamı:** yalnız ölçülmüş kestirimi tavanın içinde kalan koşuları kapsar; bu DURUM'a yazılır. Duman ölçümünden çıkan kestirim tavanı aşıyorsa koşu başlamaz ve kullanıcıya sorulur.
- **EK60 §3(c):** bu yol işler ve 60 gruba düşülürse girdi değişir; liste kullanıcıya yeniden gösterilir. v4: C1′'den sonra kod {120, 60} kabul kümesini ve `fallback_c` bayrağını tanır. Bu yollar B2'den önce işlerse kilit 60 grupla ya da yeni ek klasör adıyla **ilk kez** yazılır; kod değişmez (#12). B2'den sonra işlerse `on_kayit/` kilidi değiştirilmez. O durumda AGENTS kural 2, sözleşme §8:296 ve EK60:63 uygulanır ve kullanıcıya gidilir:
  - yeni sürüm bir kilit yazılır;
  - eski kilit kanıt olarak kalır;
  - iki sonuç da raporlanır.

  Kilit yolu sabit olduğu için (`verify_locks39.py:43`) bu yol gate'li bir kod değişikliği gerektirebilir.
- Her koşu, gate'leri geçince kendiliğinden başlar.
- Sonuçlar commit edilip push edilir. Büyük statik çıktılar önce `.gitignore`'a eklenir (IEEE14 düzeni: tahminen ≈ 0,2 / 1,5 GB).

## 5. Paralel yazılım işi (ana koşu sürerken; TDS yok)

| # | İş | Kim | Kapı |
|---|---|---|---|
| C1 | E: ağacında yeni dosyalar: `generator/static39.py`, `static_core39.py`, `audit_static39.py`, `code_test_static39.py`, `combined_report39.py`, `verify_locks39.py`, `feature_schema_ieee39_1.3.0.json`, `c3_rules39.json`; fail-closed onay eki (sözleşme §7:283, §10:312). Değişmeyenler: IEEE14 dosyaları, `gen_core*.py`, `full39.py`, `audit_raw39.py`, `ieee39_makine.sh`, `verify_locks.py`, `v39_ext/` | claude-worker (Sonnet); kök denetler | kod gate (Opus) |
| C2 | Kod sınaması: pilotun yalnız eğitim grupları ya da sentetik veri. Çıktı `runs/ieee39_static_codetest_<sürüm8>/` (dinamik `ieee39_codetest_static_*`'tan ayrı). ANDES yorumlayıcısı, BLAS = 1, tek süreç | kök | sonuç gate'i |
| C1′ (v4) | S7 sözleşme değişikliği (T16 çoklu minimum kuralı, #1) ve kod düzeltmeleri. Kod düzeltmeleri: #1 T16 kuralı (`static39.py`, `audit_static39.py`, `code_test_static39.py`), #11 göreli S-a yolu, #12 {120, 60} kabul kümesi ve `fallback_c`, onay ekinde `s7_sha256` alanı | claude-worker; kök denetler | S7 gate'i ve kullanıcı kararı (c_max); kod gate'i. **C2'den önce** |
| C3 | S-a39 ve S-b39 koşu kartları (`on_kayit/` altında dondurulur); analiz kümesi kilidi şablonu | kök | kart gate'i |
| C4 (v4) | Kilit ve ek yazıcısı `generator/write_lock39.py` + onay eki şablonu (#13). `verify_locks39.py` ve `check_inputs` ile kendini doğrular | claude-worker; kök denetler | kod gate'i; B2'den önce |

**Bellek:** koşunun kullandığı ölçü (`full39.py` `mem_state`, GlobalMemoryStatusEx) kullanılır: boş commit ≥ 6 GB ve boş fiziksel bellek ≥ 0,5 GB.
- C2 başlamadan önce denetlenir; değilse C2 ertelenir.
- C2 sürerken de denetlenir; eşik aşılırsa C2 durdurulur. Bu, TDS işi değil kod sınamasıdır; K1:51 öldürme yasağı TDS işi ve sarmalayıcısı içindir.
- Ana koşunun S5 durmasına girmesi göze alınmaz.

C2, C: klonunun `.venv-andes` yorumlayıcısıyla koşar; B3 de aynı yorumlayıcıyı kullanacaktır.

## 6. Raporlama

- Saatlik ilerleme bildirimi ana ve ek koşu boyunca sürer: TDS, aşama, çökme, hız, tahmini bitiş [Ö], C: boş alanı.
- Her geçişte (A4, A8, B2, B4) kısa bir durum notu verilir ve DURUM'a kayıt yazılır.

## 7. Kanıt sınırı

Bu plan bir yürütme planıdır. Tarihler [Ö] kestirimdir.
