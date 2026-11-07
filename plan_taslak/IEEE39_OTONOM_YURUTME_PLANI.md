# IEEE39: ana koşudan sonraki adımların otonom yürütme planı (K1 eki)

**Durum:** v3, 7 Kasım 2026, kök ajan. Gate tur 2 BLOCK (Windows Update ön koşulu, C:/E: veri yolu; ikisi de yalnız yürütme) → v3'te düzeltildi. Gate tur 3 PASS; notları 1 ve 2 işlendi. Duman grup sayısı N, C3 kartlarında sabitlenir. Gate (Opus) tur 1 BLOCK (B1 statik onayı kendiliğinden kaydedilmiş, B2 statik duman adımları yok, B3 kuru/duman sonucu gate'siz, B4 kayıt sayıları ve süre, B5 güvenlik kuralları eksik) → bu sürümde düzeltildi. Bir yürütme planıdır; hiçbir tanımı, eşiği ya da bütçeyi değiştirmez.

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

- **TDS'li adımlar** (A1, A6, A8): K1 §4 onayı (K1:53).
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
  - Windows Update en az 13 Kasım'a kadar duraklatılmalıdır (K1:38). Bunu kullanıcı yapar.
    - 7 Kasım'da duraklatılmamıştı [S, kayıt defteri; etkin saatler 8–1, yani 01:00–08:00 yeniden başlatma penceresi]. Kullanıcıya 7 Kasım'da hemen bildirildi.
    - Zorunlu bir yeniden başlatma koşuyu öldürür ve bir çökme sayılır (sınır 3).
  - **A8 ve B4'ün** (çok günlük iki koşu) başlaması için sert ön koşul, Windows Update'in en az 13 Kasım'a kadar duraklatılmış olmasıdır. Değilse bu koşular ancak kullanıcı riski yazıyla kabul ederse başlar; kabul DURUM'a yazılır.
  - Saatlik denetim duraklatma olmadığını görürse kullanıcıya bildirir. Kısa adımlar (A2–A7, B1–B3a, B4a) sürer. A8 ve B4, duraklatma ya da yazılı risk kabulü gelene kadar başlamaz.
- **Veri yolu (seçenek a):**
  - Zincir sürerken `main` üzerinden yalnız kod, kartlar, planlar ve DURUM geçer; bunları E: ağacı commit edip push eder.
  - Koşu çıktıları (`runs/ieee39_*`) ve IEEE39 kilit dosyaları zincir boyunca yalnız C: klonunda kalır, `main`'e girmez. Kilit dosyası C:'de yazılır; SHA'sı DURUM'a geçer.
  - Zincirin sonunda (B4 sonrası ya da zincir daha erken bir noktada kalıcı olarak durursa, örneğin "evet" gelmediği için B2'de) çıktılar bir kez E:'ye taşınır. Kopya bayt düzeyinde birebir olmalı ve `phase_done_*` ile kilit dosyalarının SHA listelerine göre denetlenmelidir. Sonra E:'den commit edilir; büyük statik dosyalar `.gitignore`'a alınır.
  - C: klonu adımlar arasında yalnız `git pull --ff-only` yapar. Pull'dan önce iki şey denetlenir:
    - (i) `git diff --name-only HEAD..origin/main` dondurulmuş dosyalara ya da koşu koduna dokunmuyor;
    - (ii) aynı yol listesi C:'nin izlenmeyen dosyalarıyla (`git ls-files --others`) kesişmiyor.

## 4. Zincir

| # | Adım | Ön koşul | Komut (C: klonu) | Geçiş ölçütü |
|---|---|---|---|---|
| A1 | Ana koşu (sürüyor) | – | `--lock-run … full39.py --full --approved --rss-gb 0.44` | `CIKIS 0`; `run_log` son olayı `done` |
| A2 | Ana denetim | A1 | `audit_raw39.py runs/ieee39_full_v1` | çıkış 0 |
| A3 | Ana sonuç gate'i | A2 | gate: report, audit, run_log, v0.2 §10.3 ölçütleri, test hijyeni | PASS |
| A4 | `--mark-done main` | A3 | `full39.py --full --mark-done main` | `phase_done_main.json` |
| A5 | Ek kuru çalıştırma | A4 | `--lock-run … full39.py --full --ext --dry` (4 süreç) | `dry_report`: 300 çapa, eksik grup yok |
| A6 | Ek duman | A5 | `--lock-run … full39.py --full --ext --smoke --approved --rss-gb 0.44` | `CIKIS 0` |
| A7 | Duman denetimi | A6 | `audit_raw39.py runs/ieee39_full_v1_ext_smoke_297bb456`; `--full --ext --smoke --mark-done ext_smoke` | çıkış 0; `phase_done_ext_smoke.json` |
| A7g | Kuru + duman gate'i | A7 | gate: A5 `dry_report.json`, A6/A7 report, audit, phase_done | PASS |
| A8 | Ek koşu | A7g | `--lock-run … full39.py --full --ext --approved --rss-gb 0.44` | `CIKIS 0` |
| A9 | Ek denetim, gate, `--mark-done ext` | A8 | `audit_raw39.py runs/ieee39_full_v1_ext_297bb456` → gate → `--full --ext --mark-done ext` | PASS |
| B1 | Birleşik rapor | A9 | `combined_report39.py` → `runs/ieee39_combined_v1/report.json` | gate PASS |
| B2 | Analiz kümesi kilidi | B1 | `on_kayit/analiz_kumesi_kilidi_ieee39.json` + yeni gate'li kilit denetimi (bkz. not) | gate PASS |
| B3a | S-a39 duman | B2 + C1 kod gate PASS + C2 sonuç gate PASS + C3 + §4.1 "evet" | `static39.py --stage a --smoke N` | gate PASS |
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
- **EK60 §3(c):** bu yol işler ve 60 gruba düşülürse girdi değişir; liste kullanıcıya yeniden gösterilir.
- Her koşu, gate'leri geçince kendiliğinden başlar.
- Sonuçlar commit edilip push edilir. Büyük statik çıktılar önce `.gitignore`'a eklenir (IEEE14 düzeni: tahminen ≈ 0,2 / 1,5 GB).

## 5. Paralel yazılım işi (ana koşu sürerken; TDS yok)

| # | İş | Kim | Kapı |
|---|---|---|---|
| C1 | E: ağacında yeni dosyalar: `generator/static39.py`, `static_core39.py`, `audit_static39.py`, `code_test_static39.py`, `combined_report39.py`, `verify_locks39.py`, `feature_schema_ieee39_1.3.0.json`, `c3_rules39.json`; fail-closed onay eki (sözleşme §7:283, §10:312). Değişmeyenler: IEEE14 dosyaları, `gen_core*.py`, `full39.py`, `audit_raw39.py`, `ieee39_makine.sh`, `verify_locks.py`, `v39_ext/` | claude-worker (Sonnet); kök denetler | kod gate (Opus) |
| C2 | Kod sınaması: pilotun yalnız eğitim grupları ya da sentetik veri. Çıktı `runs/ieee39_static_codetest_<sürüm8>/` (dinamik `ieee39_codetest_static_*`'tan ayrı). ANDES yorumlayıcısı, BLAS = 1, tek süreç | kök | sonuç gate'i |
| C3 | S-a39 ve S-b39 koşu kartları; analiz kümesi kilidi şablonu | kök | kart gate'i |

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
