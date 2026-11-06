# IEEE39 dağıtık üretim planı (4 makine) — taslak v0.3.2

**Tarih:** 3 Kasım 2026. **Durum:** taslak; uygulanmaz. Gate geçmişi: v0.1 Opus gate BLOCK (B1–B7) → v0.2; v0.2 Fable denetimi BLOCK (F1–F8) → v0.3; v0.3 doğrulama gate'i (Opus) BLOCK (G1–G4) → v0.3.1 (§12). Uygulama için: faz H (kod + kod gate), yürütme protokolü **S6**'nın dondurulması ve kullanıcı kararları (§11).

**v0.3.2 (5 Kasım):** yalnız olgusal satırlar H1 kodunun (sürüm8 `297bb456`: `generator/full39.py`, `generator/ieee39_makine.sh`) gerçek davranışıyla uyumlandı: §3 pay modeli, §5.2 `--sync` bayrakları, §7 kilitler ve BEKLIYOR/BEKLEME_ASIMI; §1, §5.1 ve §5.3 komut/ifade düzeltmeleri; §12'ye H1 kod gate'i ve B5 belge gate'i satırları eklendi. Kapsam ve bilimsel kararlar değişmedi.

**Amaç:** IEEE39 dinamik üretimini (ana 60 grup, ek 60 grup) dört makineye bölerek tek makinedeki ≈ 65–75 sa dinamik makine süresini ≈ 22–26 sa duvar saatine indirmek; **bilimsel tanımları, tohumları, durdurma kurallarını, kilit sırasını ve test hijyenini değiştirmeden.** Statik adım (S-a39, S-b39) ayrı kartla (S7, §8) dağıtılır.

**Kanıt etiketleri:** [S] ölçülmüş, [K] karar, [Ö] öneri, [A] açık karar.
**Adlandırma:** makineler **Makine 1–4** (kısa Mk1–Mk4; "M1" modelleme aşaması M1-a ile karışmasın diye kullanılmaz). Mk1 aynı zamanda koordinatördür.

## 1. İlke: S6 yalnız yürütme protokolüdür

EK60 kartının değişmezlik kaydı (3 Kasım 15:15:53; kart §3(b)) sözleşmeyi, v0.2'yi, S5, S5a'yı ve kartı bu genişletme boyunca dondurur; `gen_core39.py` değişmez, yalnız `full39.py` değişebilir. Dağıtım bu yüzden **tanımları değiştirmeden** yapılır:

- Her küresel karar (durdurma, rastgele seçim, test), tek makineli koşudaki **aynı girdilerle ve aynı tohumla** verilir; koşu eşitleme noktalarına (Y1–Y3) bölünür.
- Her yeniden üretim sınaması (T13, T15), tek koşudaki gibi **aynı makinede** yapılır: işi, aranan noktayı üreten makine koşar.
- Bütçe (75.000 TDS) ve çökme eşiği koşu düzeyinde kalır; makine payları yürütme sınırlarıdır. Bütçe payları toplamda en çok makine sayısı × bir iş kadar aşabilir (her makine tavanını en çok bir iş aşar; karar yalnız toplam kullanım > bütçe olduğunda verilir, §3); çökme paylarında "en az 1" kuralı yüzünden toplam eşiği birkaç çökmeyle geçebilir, ama durdurma kararı (toplam ≥ t ⇒ dur) tek koşudakiyle aynıdır.
- `full39.py`'ye parça/eşitleme/birleştirme kiplerinin eklenmesi bir "düzeltme" değil **eklemedir**; kartın kendi `--ext` emsaliyle (kart §2 Kod satırı) aynı güvenceyle kabul edilir: ekleme öncesi sürüm arşivlenir ve ana kip kuru çalıştırması bit düzeyinde aynı kalmalıdır (§5). Bu yorum kullanıcı kararıdır [A, D-1].

S6'nın her maddesi gate'te "yalnız yürütme" ya da "tanım" diye sınıflandırılır. "Tanım" çıkan bir madde varsa S6 dondurulmaz ve kullanıcıya gidilir (kart §3(c) riski). S6 ana ve ek koşuya **aynen** uygulanır.

## 2. `full39.py` akışında küresel ve yerel adımlar

`generator/full39.py` incelemesi [S, 3 Kasım; Opus gate ve Fable denetimiyle doğrulandı]:

| Adım (satır) | Bağımlılık | Dağıtık yürütme |
|---|---|---|
| S1 dağılım (142), S2 arızasız (525), çapalar (528), S3 komşular + arızasız (535–541), A1 (548–551) | Grup içi; tohum `rng_of(1, gid, …)` | Makine kendi grupları |
| Arızasız oran durdurması `flat_rate < 0,80` (542–546) | **Bütün gruplar**, S4'ten önce | **Y1** |
| N-1 alt kümesi `rng_of(8)` (256, 556) | Bütün grupların S3 sonuçları | **Y1** |
| S4 çözücü durdurması: κ başına "ilk 50 arama" (562–565) | Gönderim sırası | **Dalga 1** (§3) + **Y2**; parça P3'te `s4_check` kapalı |
| S4 kalan aramalar, S5 iyileştirme (567–575) | Arama içi | Noktayı üreten makine |
| A10 oturma seçimi `rng_of(9)` ve ‖Δh/σ‖'ye göre ilk 10 N-1 (580–584) | Bütün S3 sonuçları | Liste **Y1**'de; iş üst çapanın makinesinde |
| T13a: 5 çapa (`rng_of(5)`, `anchors` küresel sırası) ve `cand13` (S5'in `refined_at_theta` durumu) (591–602) | Bütün çapalar ve S5 | Liste **Y3**'te; her çapanın statik ve TDS işi kendi makinesinde |
| T15 `rng_of(6, i)`, `sorted(C.items())` (606–614) | Bütün aramalar | Liste **Y3**'te; her iş aramanın makinesinde |
| Bütçe (`Ctx.n_tds`, pmap içinde, 216–241), çökme sayımı (`run_log`, 113, 244–246, 467–469) | Koşu düzeyi | Makine payları (§3) |
| Etiketler, testler, rapor (616–723) | Bütün çıktılar | **Birleştirme** (Mk1, TDS yok) |

`groups_run` bölme dosyası sırasıdır, yani grup kimliği sırası (`gen_core39.py:546–551`); birleştirmede bütün listeler bu sırayla yeniden kurulur ve tek koşuyla aynı `anchors`, `cpts` ve `s1_pf.json` sırası çıkar.

## 3. Koşu içi akış (ana ve ek koşu için aynı)

TDS değerleri 60 grup için, pilot kuru çalıştırmasından (`runs/ieee39_pilot_dry_23129e84/dry_report.json`: 6 grupta arızasız 198, CCT 5.580 / 620 arama, T15 464) ölçeklenmiştir [S → Ö]:

| Adım | Nerede | İş | TDS |
|---|---|---|---|
| P1 | Mk1–Mk4 | Kendi 15 grubu: S1, S2, S3, A1 | ≈ 2.000 toplam |
| **Y1** | her makine kendisi hesaplar | `flat_rate` (test dışı) → < 0,80 ise koşu durur; N-1 alt kümesi; A10 oturma listesi; **dalga 1 listesi** | 0 |
| P2 dalga 1 | aramanın makinesi | Dalga 1 aramaları | ≈ 1.800 |
| **Y2** | her makine | κ başına çözücü belirsizliği > %15 ise koşu durur (v0.2 §10.3) | 0 |
| P3 | aramanın makinesi | Kalan S4 aramaları + S5 + A10 oturma işleri | ≈ 54.000 |
| **Y3** | her makine | T13a ve T15 iş listeleri | 0 |
| P4 | noktanın makinesi | T13a statik + TDS, T15 işleri | ≈ 1.900 |
| **B** | Mk1 | `full39.py --merge` (§5.3); `audit_raw39.py` | 0 |

- **Dalga 1 [A, D-2]:** κ başına, tek koşunun **gönderim sırasında** (`cpts`: çapalar grup kimliği sırasıyla → G = 1 komşular → N-1 alt kümesi; `full39.py:554–558`) test dışı ilk 50 arama. Tek koşudaki "ilk 50" tamamlanma sırasıdır; 4 süreçle bu, gönderim sırasına yakın ama belirsizdir. Gönderim sırası onun deterministik gerçekleşmesidir. Bu bir okumadır, gate ve kullanıcı onayı ister. Not: eşdeğerlik sınaması (§6.1) yanlış bir dalga 1 seçimini ancak bir durdurmaya yol açarsa yakalar.
- **Eşitleme dosyaları:** her makine Y dosyasını kendisi hesaplar (`full39.py --sync`, deterministik; girdi SHA'larını içerir). Mk1'in sürücüsü kendi hesabını `uretim/ieee39-mk1` dalına gönderir; diğerleri kendi hesaplarını onunla karşılaştırır; fark varsa HALT. `main`'e ve insana bağlı değildir.
- **Bütçe payı:** makine payı = 75.000 × grup payı. Pay dolarsa makine `BEKLIYOR` yazar (HALT değil); Mk1 sürücüsü işareti gördüğü anda (eşitleme beklemeden; aksi hâlde P3 ortasında Y3 ile kilitlenir) bilinen kullanımı hesaplar ve `pay_<n>.json` ile yeniden paylaştırır; makine yeni onay olmadan sürer (Mk1 dışı makine 75 ile çıkar ve pay görününce elle yeniden başlatılır, §7). **Rezervasyon modeli:** koşan makinenin tavanı hiç düşürülmez, rezervasyonu max(verilmiş tavan, bilinen kullanım); bekleyen ya da bariyerdeki makine rezervasyonunu kullanıma indirir; serbest bütçe (bütçe − rezervasyonlar) yalnız BEKLIYOR işaretli (eşitlemede hepsi) makinelere paylarıyla orantılı, yuvarlama kalıntısı en büyük paylıya verilerek dağıtılır. Tavan = kullanım ise BEKLIYOR çözülmez. Karar yalnız toplam kullanım > 75.000 olduğunda `budget`tir (tek koşudaki anlam: aşılınca dur); her makine tavanını en çok bir iş aşabileceğinden toplam aşım ≤ makine sayısı × bir iştir.
- **Çökme payı:** dondurulmuş eşik `t` koşu düzeyindedir. Başlangıç payı = max(1, ⌊t × grup payı⌋). Alıcı (BEKLIYOR işaretli) makinenin yeni çökme tavanı = kendi çökmesi + max(1, ⌊(t − T_şimdi) × grup payı⌋), T_şimdi bilinen toplam çökme; alıcı olmayanın tavanı korunur (`full39.py:982`, `637`). Pay dolunca `BEKLIYOR`; Mk1 sürücüsü toplamı hesaplar: toplam < t ise payları yeniden dağıtır, ≥ t ise koşu `crash_limit` ile durur. Sürdürmede yazılan çökmeler (önceki oturumun temiz bitmemesi, `full39.py` ana süreç sürdürme denetimi) dahil bütün parçaların toplamı sayılır.
- **Sürdürme:** çıktılar anahtarlı; kesilen iş aynı komutla sürer. Yeni olaylar (`phase_done`, `sync_wait`, `bekliyor`) sürdürme beyaz listesine eklenir (`full39.py:1232`; aksi hâlde sahte 'crash' sayılır).

## 4. Koşular arası sıra (EK60 kartı korunur)

| Faz | Nerede | İş | Süre [Ö] |
|---|---|---|---|
| **H0** | Mk1 | Şimdiki `full39.py` (gate'li sürüm `1173e93a`) `generator/v39_main/` altına arşivlenir; bu sürümle tam `--full --dry` temeli `runs/ieee39_full_dry_1173e93a/` eksiksiz üretilir (kart §2 Kod; mevcut `…_23129e84` yalnız `s1.json` içerir) | ≈ 1 sa, TDS yok |
| **H1** | Mk1 | Kod (§5) + kod gate; yeni sürümün `--full --dry` çıktısı temelle kartın listesine göre karşılaştırılır (`s1.json`, `s1_pf.json` bit düzeyinde; `s3_dry.json`, `a1_rows.jsonl` ayrıştırılarak; `dry_report.json` `wall_s`/`proc_plan` hariç) | 1,5–3 gün |
| **F1** pilot | Mk1 (koordinatör) | `full39.py --pilot` (6 grup, ≈ 6.300 TDS; kestirim `23129e84` sürümünün kuru çalıştırmasından); pilot gate; kullanıcı; `--finalize-freeze` | ≈ 4 sa + gate |
| **F1b** | Mk1 | H1 kodunun eşdeğerlik sınaması (§6.1; gerçek dondurma kaydı, üretim dışı klasör); **kendi kullanıcı onayıyla** | ≈ 2,5 sa |
| **H2** | Mk1 | **F1b geçtikten sonra:** `on_kayit/ieee39_shard_plan.json` (§10; sonuçtan bağımsız) ve S6 (kod SHA'ları: `full39.py`, `gen_core39.py`, `code_test39.py`, `compare39.py`, `ieee39_makine.sh`, `audit_raw39.py`, `verify_locks.py`, `requirements-andes.txt`; parça planı ve F1b raporu SHA'ları) gate → dondurma. Makinelerin başlama koşulu S6 olduğu için hiçbir makine F1b geçmeden başlayamaz | ≈ 0,5 gün |
| **F0** | Mk1–Mk4 | Makinelere iş verilir (tek onay, §10). `verify_locks.py`, `code_test39.py --approved --out ieee39_codetest_mk<k>` (≈ 350 TDS) ve `compare39.py` ile `runs/ieee39_codetest_v2/`'ye karşılaştırma | ≈ 0,5 sa |
| **F2** ana | Mk1–Mk4 | §3 → `runs/ieee39_full_v1/` (v0.2 §10.4 adı); parçalar `runs/ieee39_full_v1_parca<k>/` | ≈ 9–10 sa |
| **E2** | Mk1 | Birleştirme + `audit_raw39.py`; `success = true` ⇒ `runs/ieee39_full_v1/phase_done_main.json` (**kilit değil**) | ≈ 0,5 sa |
| **F3a** | Mk1 | Ek kuru çalıştırma + 1 gruplu ek duman (kart §2 ön koşulları 2–3; tek makinede); işaret `runs/ieee39_full_v1_ext_smoke_<sürüm8>/phase_done_ext_smoke.json` (ek koşu kökü koşudan önce boş kalır, kart §2) | ≈ 1 sa |
| **F3** ek | Mk1–Mk4 | §3 `--ext` ile → `runs/ieee39_full_v1_ext_<sürüm8>/` (kart adı); parçalar `…_parca<k>/` | ≈ 9–10 sa |
| **E3** | Mk1 | Birleştirme + denetim; **ana, ek ve birleşik için tek rapor gate'i** (kart §2 Rapor); sonra **ana kilit IEEE39** `on_kayit/analiz_kumesi_kilidi_ieee39.json` (120 ya da §3(c) ile 60 grup) | ≈ 1 sa + gate |
| **F4–F5** | S7'ye göre | S-a39, S-b39 (§8) | S7 ile |

- **Sıra kararı [A, D-8]:** pilot (F1) şimdiki gate'li sürümle H0'dan hemen sonra, H1 kodlaması sürerken koşabilir (kodlama TDS harcamaz). İki koşul:
  - H1 kodlaması **ayrı bir çalışma ağacında / dalda** yapılır. Pilot ağacındaki `generator/full39.py` `--finalize-freeze` tamamlanana kadar `90c6c478…` olarak kalır ve dondurmadan önce SHA'sı denetlenir. Sebep: `pmap` her aşamada yeni süreç havuzu açar (`full39.py:230`) ve iş fonksiyonları `full39.py`'dedir; Windows'ta işçiler dosyayı diskten yeniden okur. Pilot sırasında dosya değişirse sürümler karışır ve olası çökmeler dondurulan çökme eşiğine (`full39.py:702`) girer.
  - `--finalize-freeze` pilot sürümüyle aynı sürümü ister (`full39.py:418`); dondurma, H1 kodu pilot ağacına alınmadan **önce** yapılır.
  Alternatif: önce H, sonra pilot (≈ 1 gün geç).
- **Sıra özeti:** H0 → F1 (+ H1 ayrı ağaçta) → dondurma → H1 kod gate → F1b → H2 (parça planı + S6) → F0 + F2 → E2 → F3a → F3 → E3.
- **Dinamik toplam:** ≈ 22–26 sa üretim duvar saati + gate/onay beklemeleri (tek makinede ≈ 65–75 sa). Varsayım: her makine S5 kuralıyla 4 süreç alır (≥ 6 GB boş commit, ≥ 8 GB RAM). 2 süreç alan bir makine kendi parçasını ≈ 2 kat uzatır; en yavaş makine her eşitlemeyi belirler.
- Pilot ve ek duman dağıtılmaz (tek koşu mantığı). Ek koşu ana koşuyla paralel değildir (kart ön koşulu).

## 5. Kod (faz H1; Mk1'de, Claude işçisi + kod gate)

`gen_core39.py`, `code_test39.py` ve `regress39.py` değişmez.

1. `full39.py --full --shard k --shard-plan … --step P1|P2|P3|P4`: her adım sonunda `phase_done_<adım>.json` (dosya listesi + SHA). P3'te `s4_check` kapalı (Y2 yerine geçer).
2. `full39.py --full [--ext] --sync Y1|Y2|Y3 --shard <k> --shard-plan … --parts <dört parça>` (`--shard` kendi parçan; çıktı kendi parçana yazılır): deterministik eşitleme dosyası `sync_Y<n>.json`; ayrıca Mk1'de `pay_<n>.json` (bütçe ve çökme payları).
3. `full39.py --full --merge --shard-plan on_kayit/ieee39_shard_plan.json --parts …`:
   - Manifest denetimi: `generator_version`, `gen_core39_sha`, `freeze_sha`, `shard_plan_sha`, `split_sha`, `python`, `andes`, `numpy`, `blas_threads` dört parçada aynı; her grup ve her anahtar tam bir kez.
   - Dosya kuralları: `s1.json`, `s1_pf.json`, `s3_nbrs.json`, `s4_plan.json` grup kimliği sırasıyla; `points.json` önce bütün çapalar, sonra bütün komşular (`full39.py:1411`), her biri grup kimliği sırasıyla; `split_assignment.json` bölme dosyasının aynısı (T8, `:1420`); `s2_flat`, `s3_flat`, `s4_cct`, `s5_refine`, `s6_settle`, `a1_rows`, `t13_runs` jsonl'ları anahtar birleşimi; `t13_repro.jsonl` **tek** statik kayıt (5 çapa `rng_of(5)` sırasında, her biri kendi makinesinin sonucu) + dondurulmuş κ sayısı kadar TDS kaydı; `t15_runs`/`t15_probes` küresel `j{i}` anahtarlarıyla; `run_log` çökme sayısı = parçaların toplamı; raporda parça başına `proc_plan`, `worker_blas`, en büyük RSS.
   - Etiket, test ve rapor tek koşu koduyla. Makine bilgisi kayıtlara alan olarak eklenmez; ayrı `group_machine_map.json` (etiket şeması değişmez).
4. Sürdürme beyaz listesi; bütçe ve çökme payı denetimleri (`BEKLIYOR`).
5. `compare39.py` (yeni, TDS yok): iki kod sınaması klasörünü karşılaştırır (§6.2) ve `pip freeze` farkını raporlar.
6. `generator/ieee39_makine.sh` sürücüsü (§7).
7. `--ext` kipi (kart §2 Kod satırı), parça kipleriyle birlikte; her ek sürüm kartın istediği gibi `generator/v39_ext/<sürüm8>/` altına arşivlenir.
8. `audit_raw39.py --shard`: parça klasörü denetimi (talimat §3).

## 6. Doğruluk ve makineler arası tutarlılık

1. **Eşdeğerlik sınaması (F1b, Mk1, ≈ 4.000 TDS, üretim dışı klasör):** 2 pilot dışı eğitim grubu, (a) tek koşu ve (b) 2 parçaya bölünüp birleştirilmiş koşu, aynı makinede. Kabul: `labels.json`, `points.json`, bütün anahtarlı jsonl'lar ve `report.json` testler bölümü bit düzeyinde aynı. Bu yalnız **aynı makinede** bölme/birleştirme kodunu sınar.
2. **Makine kabulü (F0):** `compare39.py runs/ieee39_codetest_mk<k> runs/ieee39_codetest_v2`. Kabul [A, D-3]: ayrık alanlar (`res`, `tc`, `exit`, `crit_gen`, `cct_status`, `cct_lo`, `cct_hi`, etiketler, test bayrakları) **birebir**; r_N göreli fark ≤ 1e-8 (S5a emsali). S5a yalnız r_N'yi muaf tuttu; `maxdev`, `v_fault` gibi diğer kayan alanlar için tolerans yeni bir kuraldır ve S6 gate'inde açıkça sınıflandırılır (öneri: bit düzeyinde, değilse ≤ 1e-8 göreli ve ayrık sonuç değişmemiş olmalı). **Makineler arası eşdeğerlik yalnız bu sınamaya dayanır** (329 TDS); sınırdaki bir `flat_ok` ya da `res` çevrilmesi ayrık uyuşmazlık olarak görünür ve makineyi üretimden çıkarır.
3. **Ortam:** aynı işletim sistemi ailesi önerilir [A, D-4]; ANDES, numpy, scipy, kvxopt sürümleri F0'da referansla birebir; birleştirmede yeniden denetlenir.
4. **Makine etkisi raporu:** birleşik raporda makine başına, yalnız **eğitim ve doğrulama** bölmelerinde betimleyici sayılar. Test bölmesinde sayım dışında istatistik yok.

## 7. Sürücü ve güvenlik (her makine)

- **Tek örnek:** makine düzeyinde kilit (`%LOCALAPPDATA%\ieee39\` ya da `~/.cache/ieee39/` altında iki kilit, PID + başlangıç zamanı + canlılık denetimiyle: `surucu.lock` sürücünün tüm ömrü boyunca (canlı sürücüyü gösterir), `cpu.lock` yalnız TDS adımı süresince); makine numarası dosyası `makine_no` aynı klasörde. Sürücünün TDS adımları ve Mk1'in koordinatör TDS işleri (pilot, F1b, duman; `ieee39_makine.sh <k> --lock-run -- <komut>`) aynı `cpu.lock`'u alır; bekleme aralarında `cpu.lock` boştur, böylece Mk1 sürücüsü beklerken duman koşusu çalışabilir.
- **Ayrı çalışma ağacı:** sürücü repo yanında `ieee39-uretim-mk<k>/` klasöründe (`git worktree`, dal `uretim/ieee39-mk<k>`) çalışır; ana çalışma ağacına dokunmaz. Arka planda bağımsız süreç olarak başlatılır (Windows: `Start-Process`; Linux: `nohup`/`setsid`), oturum kapansa da çalışır.
- **Sabitlenmiş sürüm:** onay anındaki commit sabitlenir. Onay ancak sabitlenen committe S6, `ieee39_shard_plan.json` ve `ieee39_freeze.json` varsa alınır; sürücü TDS'den önce S6'daki dosyaların SHA'larını doğrular. Sürücü kodu ve tanımları yalnız sabitlenmiş ağaçtan kullanır; `origin/main`'i birleştirmez.
- **Sonradan okunan yollar (tam liste):**
  - *İçerik okunur, SHA doğrulanır:* diğer makinelerin dallarındaki `runs/<koşu>_parca<j>/` (yalnız `phase_done` manifestindeki dosyalar ve SHA'larıyla); Mk1 dalındaki `sync_Y<n>.json` (kendi hesabıyla satır sonu normalleştirilerek karşılaştırılır) ve `pay_<n>.json` (`self_sha` doğrulanır); yalnız Mk1 sürücüsü için diğer makinelerin kök `BEKLIYOR.json` işareti: `watch_pay` yalnız `run` ve `kind`'ı okur (`ieee39_makine.sh:373`); `compute_pay` dosyayı anlık görüntüye kopyalar (`:396`) ve `full39.py --pay` içindeki `n_tds` ve `crashes`'i kullanım (phase_done_P* ile en büyüğü; `full39.py:1005-1006`) ve bekleme durumu (`:1019`) için kullanır, yani bu değerler U, T ve `budget`/`crash_limit` kararına girer. SHA denetimi yoktur. Başka makinenin `HALT.json`'u kodda okunmaz.
  - *Yalnız varlığı denetlenir:* `main`'de `runs/ieee39_full_v1/phase_done_main.json`, `runs/ieee39_full_v1_ext_smoke_<sürüm8>/phase_done_ext_smoke.json`, `runs/ieee39_full_v1_ext_<sürüm8>/phase_done_ext.json`, `on_kayit/analiz_kumesi_kilidi_ieee39.json`.
  - **HALT kuralı:** sabitlenmiş ağaçtaki bir dosyanın yerelde değişmesi ya da yukarıdaki bir içeriğin SHA uyuşmazlığı. `main`'deki diğer değişiklikler (Mk1'in birleşik klasörleri vb.) yok sayılır.
- **Kimlik:** parça planı makine → GitHub kullanıcı adı eşlemesini içerir; değer `"*"` ise o makinede yazma yetkili herhangi bir kullanıcı çalışabilir [K, 6 Kasım: Mk3/Mk4 sonradan eklenir; sürücü `login_ok`] ve Mk1 birleştirmede o parçanın commit yazarının repoda yazma yetkili bir collaborator olduğunu ve parça boyunca tek kullanıcı olduğunu denetler (E2 yordamı: `git log origin/main..origin/uretim/ieee39-mk<k>` yazarları, P'nin geçmişi hariç, tek noreply login; `gh api repos/kemal-aygul/ieee14-39-dsa-fdia-dataset/collaborators/<login>/permission` write ya da admin; kabul edilen risk: "*" makinesinde makine numarası hesapla değil, `makine_no`, kilitler, HEARTBEAT host ve donanım karşılaştırmasıyla korunur); sürücü `gh api user` ile doğrular ve yazma yetkisini `gh api repos/kemal-aygul/ieee14-39-dsa-fdia-dataset --jq .permissions.push` ile denetler. Mk1 birleştirmeden önce her parça dalının commit yazarını eşlemeyle karşılaştırır (ücretsiz özel repoda dal koruması yok).
- **Durumlar:** devam (adım temiz bitti; eşitleme bekleniyor; geçici ağ hatası, 3 deneme) / **BEKLIYOR** (pay doldu; 48 saati aşan bekleme): işaret push edilir (pay doldu: kök `BEKLIYOR.json`, kind budget|crash; bekleme aşımı ya da `cpu.lock` beklemesi: ayrı `BEKLEME_ASIMI.json`), sürücü temiz çıkar (çıkış 75); sabit sürüm değişmediyse yeni onay olmadan yeniden başlatılabilir. Kural: parçada pay türü işaret varsa kök `BEKLIYOR.json` (48 saat aşımında da), yoksa `BEKLEME_ASIMI.json`. Mk1 dışı makineler her BEKLIYOR'da çıkar ve pay görününce yeniden başlatılmalıdır; Mk1 sürücüsü kendi 75'inde TDS'siz bekler, 48 saati aşarsa aynı kuralla çıkar ve çıkarsa koordinasyon durur / **HALT** (diğer her durum: sıfır olmayan çıkış, `stop.json`, denetim ya da karşılaştırma FAIL, SHA uyuşmazlığı, yazar uyuşmazlığı, push/kimlik hatası, aynı numarayla ikinci makine, disk): `HALT.json` push edilir; yeniden başlatma yeni onay ister.
- **Kısmi push yok:** commit yalnız adımın temiz bitişinden sonra, dosya listesi + SHA manifestiyle.
- **Mk1'de iki rol:** Mk1 sürücüsü Mk1 parçasını koşar, eşitleme ve pay dosyalarını kendi dalına yayımlar. Pilot, F1b, E2, F3a, E3, birleştirme, kilitler ve `main`'e push sürücünün dışındadır; Claude bunları Mk1'de kullanıcı onayı ve gate ile yapar.

## 8. Statik adım (S-a39, S-b39): kart S7

IEEE39 statik kodu henüz yok. IEEE14 şablonunda (`generator/static.py`) küresel ya da sıraya bağlı öğeler var:
- grup sırasında "ilk N" durdurmaları (T2 ilk 50, :301; yakınsamazlık ilk 2000, :316–320; C3 ilk 500, :519–526; birikimli D1/D2 ≥ 100, :527–528);
- duvar saati bütçeleri (:32);
- küresel rastgele seçimler (T16 `rng_of(306/308)`, :336, :592);
- havuzlanmış T3 KS sınaması (:357–359);
- T13b bit düzeyinde yeniden üretim (:252–285);
- tek birleşik `features_primary.npz` (:332).

Statik dağıtım IEEE39 statik koduyla birlikte ayrı kartta (**S7**) tasarlanır ve gate'ten geçer; §1 ilkesi aynen geçerlidir. Kayıt zip'leri her makineden Release'e yüklenir; Mk1 küresel adımlar için indirir. **S7 onaylanmazsa statik adım tek makinede (Mk1) koşar** (≈ 21–64 sa [Ö]).

**Dinamik onay statik işi kapsamaz:** statik iş için S7 dondurulmuş olmalı, statik kodun SHA'ları S7'de bulunmalı, makinede yeni bir commit sabitlenmeli ve kullanıcı **yeniden onay** vermelidir. O zamana kadar makine "MAKINE_TAMAM (dinamik)" durumundadır.

## 9. Yürütme protokolü S6 (faz H2)

`on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md`: §2 tablosu; §3 akışı ve payları; dalga 1 okuması (D-2); parça planı kuralı ve SHA'sı; kod SHA'ları; §6 kabul ölçütleri; §7 güvenlik kuralları; onay modeli (§10); D-1 yorumu. Her madde için "yalnız yürütme" gerekçesi. Gate → dondurma; SHA ve zaman `docs/DURUM.md`'ye.

## 10. Parça planı, veri ve yetki

- **Parça planı:** her koşunun grupları (bant, bölme [train, val, cal, test], gid) sırasına dizilir, i'inci grup (0'dan) Mk(((i + bant) mod 4) + 1)'e; 15'er grup, her banttan 5 (6 Kasım düzeltmesi [Ö], sonuçtan bağımsız: harfiyen i mod 4 her bantta aynı deseni tekrarlar ve Mk1'e test, Mk2/Mk3'e kalibrasyon, Mk4'e doğrulama grubu düşürmez; bant kaydırmasıyla her makinede eğitim 9, doğrulama 2–3, kalibrasyon 1–2, test 2–3; `generator/make_shard_plan39.py`). Bölme ve bant dağılımı olabildiğince dengelenir (ör. 6 kalibrasyon grubu 4 makineye tam eşit bölünemez). Plan sonuçtan bağımsızdır, H2'de dondurulur. Ağırlıklı seçenek [A, D-5]: makine hızları önceden bilinir ve %20'den fazla ayrışırsa grup sayısı hızla orantılı (H2'den önce, kod sınaması duvar saatiyle).
- **Dinamik çıktılar** (parça başına ≈ 5–10 MB [S: IEEE14 ana koşu 22 MB / 60 grup]): makine dalına. Birleşik klasörler ve kilitler yalnız Mk1'den `main`'e.
- **Son durum [K, kullanıcı, 3 Kasım]:** iş bittiğinde veri kümesinin tamamı GitHub'dadır ve her makine kendi payını kendisi göndermiştir: makine dalları (parça çıktıları, F0 kanıtları, BEKLIYOR/HALT/özet işaretleri), `main` (birleşik klasörler, pilot, dondurma, kilitler), Release `data-ieee39-static-v1` (statik kayıt zip'leri, S7'ye göre). Mk1 son adımda eksiksizlik denetimi koşar (her grup tam bir kez; her kilitteki her SHA ya `main`'de ya Release'te; `verify_locks.py` temiz klondan geçer), sonra Release'i yayımlar.
- **Ekip üyeleri:** Mk2–Mk4'teki GitHub hesapları repoya **yazma** yetkisiyle eklenir. Makineler proje ekibine aitse kodun onlara kopyalanması dış paylaşım sayılmaz; değilse ayrı onay [A, D-6].
- **Onay modeli [K, kullanıcı, 3 Kasım; `docs/DURUM.md`'de aynen]:** her makinede kullanıcı **bir kez** onay verir (F0'da). Bu onay sabitlenmiş sürümle o makinenin kalan bütün **dinamik** adımlarındaki (F0, ana ve ek koşu parçaları) TDS koşularını, eşitleme beklemelerini, BEKLIYOR sonrası yeniden başlatmayı ve makine dalına yüklemeleri kapsar. Statik iş (S7) ve Release yüklemeleri yeni sabit commit ve yeni onay ister (§8). Sürüm değişirse ya da HALT'tan sonra yeniden onay gerekir. Bu, AGENTS.md kural 6'nın bu iş için kullanıcı kararıyla gevşetilmesidir. Mk1'deki bilimsel kararlar ve koordinatör koşuları (pilot, F1b, duman, gate'ler, dondurma, kilitler, `main`'e gönderim) kapsam dışıdır; her biri kendi onayını ister.

## 11. Kararlar

**Kullanıcı kararları [K, 3 Kasım]:** "Öneriler kabul", "D8 için de öneri kabul": D-1, D-2, D-3, D-4, D-5 ve D-8 aşağıdaki önerilerle kabul edildi. D-6: "proje ekibine ait" (makineler proje ekibinin; kodun kopyalanması dış paylaşım değil). D-7: "bu bilgileri bilmiyorum" → makine bilgisi her makinede TDS'siz bir adımla toplanır (talimat §0a), parça planı (H2) bu bilgilerden sonra dondurulur. D-1 ve D-2 ayrıca S6 gate'inin madde sınıflandırmasına bağlıdır.

**En düşük makine gereksinimi [Ö]:** Python 3.12 kurulabilir; ≥ 8 GB fiziksel RAM; S5 kuralının en az 2 süreç vermesi (≥ 4 GB boş commit); ≈ 5 GB boş disk; GitHub erişimi. 4 süreç için ≥ 6 GB boş commit ve ≥ 8 GB RAM.

| No | Karar | Öneri (kabul edildi, D-7 hariç) |
|---|---|---|
| D-1 | Parça/eşitleme/birleştirme kiplerinin eklenmesi kart `--ext` emsaliyle kabul edilen bir ekleme; S6 yalnız yürütme ve ana + ek koşuya aynen uygulanır | Evet; gate'in madde sınıflandırması koşuluyla |
| D-2 | Dalga 1 = tek koşunun gönderim sırasında test dışı ilk 50 arama | Kabul; gate onayına bağlı |
| D-3 | Makine kabul ölçütü | Ayrık alanlar birebir + kayan alanlar ≤ 1e-8 göreli |
| D-4 | İşletim sistemi | Dört makine de Windows (bu makineyle aynı); değilse çapraz OS kabulü F0'da ölçülür |
| D-5 | Parça planı | Eşit; hızlar önceden bilinir ve %20'den fazla ayrışırsa ağırlıklı |
| D-6 | Makinelerin sahipliği, hesaplar | Ekip makineleri, yazma yetkili hesaplar |
| D-7 | Diğer üç makinenin özellikleri | Kullanıcı bilmiyor → talimat §0a ile her makineden toplanır (TDS yok); H2'den önce |
| D-8 | Sıra | H0 → pilot (şimdiki sürüm) + H1 ayrı çalışma ağacında → dondurma → H1 kod gate → F1b → H2 (S6) |

## 12. Gate geçmişi

| Bulgu | Ele alınış |
|---|---|
| Opus B1 kilit sırası | §4: E2 yalnız işaret; F3a duman; E3 tek rapor gate'i sonrası kilit |
| Opus B2 değişmezlik kaydı | §1, §9, D-1 |
| Opus B3 küresel adımlar | §2, §3; statik → S7 (§8) |
| Opus B4 eşdeğerlik zamanı | §4 F1b, §6.1 |
| Opus B5 F0 kabulü | §6.2 `compare39.py`; kalibrasyon çapası yok |
| Opus B6 faz belirleme | `phase_done_*.json`; beyaz liste; açık yollar |
| Opus B7 sürücü | §7 |
| Fable F1 duman işareti ek kökünde | §4 F3a: işaret duman klasöründe |
| Fable F2 kart Kod satırı | §4 H0/H1: arşiv + tam kuru temel + kartın karşılaştırma listesi; §1 ve D-1: ekleme, düzeltme değil |
| Fable F3 eşitleme insana bağlı | §3, §7: Mk1 sürücüsü kendi dalına yayımlar; diğer parça klasörleri izinli okuma |
| Fable F4 taslak/kod gate denetlenemez | §4 H2: kod gate → S6 (kod SHA'ları) → dondurma; onay yalnız S6 + parça planı + dondurma sabit committe varken; F0 pilottan sonra |
| Fable F5 dalga 1 | §3: gönderim sırası; P3'te `s4_check` kapalı; §6.1 sınırı |
| Fable F6 T13 birleştirme | §5.3 dosya kuralları |
| Fable F7 TDS dağılımı | §3 (P1 ≈ 2.000, P3 ≈ 54.000) |
| Fable F8 DURUM sıradaki iş | DURUM güncellendi; D-8 |
| Doğrulama gate'i (Opus) G1 F1b başlama koşulu dışında | §4: H2 (S6) F1b'den sonra; S6 F1b raporu SHA'sını taşır |
| G2 izinli yollar / onay kapsamı | §7 tam yol listesi, yalnız varlık denetimi, HALT kuralı daraltıldı; §8, §10: statik iş yeni commit ve yeni onay |
| G3 pilot sırasında `full39.py` düzenlemesi | §4 D-8: H1 ayrı çalışma ağacında; dondurmadan önce SHA denetimi |
| G4 DURUM güncel değil | DURUM kaydı v0.3.1 ve gate geçmişiyle güncellendi; bozuk yol düzeltildi |
| G notları | Pay ifadesi; BEKLIYOR'a anında yanıt; `audit_raw39 --shard`; `v39_ext` arşivi; `points.json` sırası ve `split_assignment.json`; κ sayısı; D-3 sınıflandırması; S6 SHA listesi genişletildi |
| Fable notları | Mk adları; ortam değişkeni ve iki OS düzeni (talimat); `makine_no` kilit yanında; pay dolunca BEKLIYOR; 48 sa → BEKLIYOR; kimlik ve yazar denetimi; README :113; F1b ayrı onay; §6.2 sınırı; ayrık başlatma; F1 kestiriminin sürümü |
| H1 kod gate turları (5 Kasım) | Tur 1–4 BLOCK (P3 sürdürme, pay rezervasyonu, sürücü süreç ağacı, F1b kipi, tavan = kullanım sürünmesi, pay dışı BEKLIYOR işareti, mark-done eğitim-yalnız oranlar); tur 5 PASS (`840f697`, sürüm8 `297bb456`) |
| B5 belge gate'i (`8be0a77`) | BLOCK: durdurma pid'i ve yöntemi, çökme sayımı, BEKLIYOR/BEKLEME_ASIMI kuralı, PYTHONIOENCODING, plan kalıntıları → düzeltildi (`164b8bb`; sürücüde tek kod değişikliği `ieee39_makine.sh:49` `export PYTHONIOENCODING=utf-8 PYTHONUTF8=1`, kod gate'inden sonra eklendi ve B5 2. turda yan etkisiz bulundu); 2. tur BLOCK (plan §7 BEKLIYOR okuması) → `febbaa3`; 3. tur Opus PASS |
