# IEEE39 sözleşmesi değişikliği S6: dağıtık üretimin yürütme protokolü

**Durum:** dondurulmuş, 6 Kasım 2026. Gate (Opus) tur 1 BLOCK (F0 öteki kayan alan toleransı sınıflandırılmamıştı → madde 6a), tur 2 PASS. Gate'ten geçen taslak `plan_taslak/IEEE39_SOZLESME_DEGISIKLIK_S6_taslak.md` (SHA `d7d72510d87a3aea71e1a2f0a713316ceb85fb308ce5ac6358d00bfba3087635`); bu dosya ondan yalnız bu durum satırıyla ayrılır. SHA'sı `docs/DURUM.md`'dedir.

**Ne yapar, ne yapmaz:**
- Yalnız **yürütme protokolüdür** (plan §1): IEEE39 ana ve ek koşusunun dört makineye nasıl bölüneceğini ve birleştirileceğini dondurur.
- Hiçbir tanımı, eşiği, κ kümesini, S*'ı, bölmeyi ya da bütçeyi değiştirmez. Bunlar dondurulmuş belgelerde kalır: sözleşme, v0.2, S5, S5a, EK60 kartı, sapma kaydı P1 ve `on_kayit/ieee39_freeze.json`.
- Hiçbir koşuyu yetkilendirmez. Her makinede TDS, talimat §0.4–0.5'teki tek onayla başlar.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dondurulan dosyalar (SHA-256)

Sürücü (`generator/ieee39_makine.sh`, `s6_verify`), TDS'den önce sabitlenmiş ağaçta aşağıdaki ilk on satırı denetler. Bir satır eksikse ya da SHA uyuşmazsa makine HALT eder.

| Dosya | SHA-256 |
|---|---|
| generator/full39.py | `a221253694ad87a1f2b5edddcb48bcb1d0ed0cc95b798352be004d5e435b0571` |
| generator/gen_core39.py | `e6de3220c705a626bd43861a56f06fb2defe3f990d10031c8b0035746a988533` |
| generator/code_test39.py | `a2e028f8c33f99e05ebe4f455c1576f8e5d8f858835572714af217efd936b336` |
| generator/compare39.py | `82607ca1bc69a328cf36cf29635172f31edf944ab683e565c131a18f824ec618` |
| generator/ieee39_makine.sh | `104d59bbdc0d33548e2c2b375a396b262bc1eeb43ea1d8b360c18a5f8a447a70` |
| generator/audit_raw39.py | `44c19f943cb0ad6eb00f47822d1525851fdd36c96759cf98121a5080602a76c3` |
| verify_locks.py | `5bf06816b7249cf2a53c6587a061ce8beaf13ded95d1b541ad7dee65db6c6184` |
| requirements-andes.txt | `7ff49d0b4c4ac62515a39fc12ae8e253980235b9d2a3468ad379180f3b3c68a1` |
| on_kayit/ieee39_shard_plan.json | `36bb95f319344ce1d3294814648e3837e5248c5b58e9c1fefc5ebd898c6f57b4` |
| on_kayit/ieee39_freeze.json | `cbf194f4792a52107f891763e00a1a975b968a2104618b96ef553b5f5f61ca7f` |
| generator/make_shard_plan39.py (parça planının kökeni) | `73f6daa19afccba1ddeccb6949c2f843e1142fbf4848a5103b06e430aaba32e7` |
| plan_taslak/IEEE39_DAGITIK_URETIM_PLANI.md (bu belgenin atıf yaptığı metin) | `e0e522012cc7c58d21bc1c7b02170f7ca560adc344b49a5f5e56fbbdbe4cbce0` |
| runs/ieee39_f1b/f1b_compare.json (F1b eşdeğerlik raporu) | `501bc1416afba434f11f290561f5645162cd37897bfb1cd847f623346e9823c0` |

Sürüm8 = `297bb456`; bu değer `gen_core39.py` ile `full39.py`'nin birlikte özetidir. Ek koşu klasör adları bu değeri taşır.

## 2. Madde sınıflandırması (her madde "yalnız yürütme")

| # | Madde | Kaynak | Neden tanım değil |
|---|---|---|---|
| 1 | Koşu P1–P4 adımlarına ve Y1–Y3 eşitleme noktalarına bölünür; küresel kararlar aynı girdi ve tohumla her makinede yeniden hesaplanır; birleştirme tek koşu kodunun sürdürmesidir | plan §1–§3, D-1 [K] | Her küresel karar tek koşudakiyle aynı girdilerden, aynı tohumla verilir. F1b bunu aynı makinede bayt ve anahtar düzeyinde sınadı: `f1b_compare.json` `all_ok = true` [S] |
| 2 | Dalga 1: κ başına, gönderim sırasında test dışı ilk 50 arama | plan §3, D-2 [K] | Tek koşudaki "ilk 50", 4 süreçle tamamlanma sırasıdır ve belirsizdir; gönderim sırası onun deterministik gerçekleşmesidir. Durdurma eşiği (> %15) ve test dışı kuralı değişmez |
| 3 | Bütçe ve çökme payları (rezervasyon modeli, BEKLIYOR, `pay_<n>.json`) | plan §3, `full39.py` `compute_caps` | Koşu bütçesi (75.000) ve dondurulmuş çökme eşiği (3) koşu düzeyinde kalır. Bütçe paylarının toplam aşımı en çok makine sayısı × bir iştir. Çökme paylarında "en az 1" kuralı yüzünden toplam, eşiği birkaç çökmeyle geçebilir; durdurma kararı (toplam ≥ t ⇒ dur) tek koşudakiyle aynıdır (plan §1). Karar (budget / crash_limit) tek koşudaki koşulla verilir |
| 4 | Parça planı: (bant, bölme, gid) sırası, makine ((i + bant) mod 4) + 1, makine başına 15 grup | plan §10; D-5 [K] eşit seçenek; bant kaydırması [Ö, gate PASS, c201825]; `make_shard_plan39.py`. D-7 [K, 3 Kasım] planı makine bilgisinden sonra dondurmayı öngörüyordu; Mk3 ve Mk4 henüz belli değil ve kullanıcı 6 Kasım'da onların sonradan katılmasına karar verdi [K]. Bu yüzden D-5'in ağırlıklı seçeneği değerlendirilemez ve eşit plan uygulanır | Yalnız dondurulmuş bölme dosyalarından üretilir ve sonuçtan bağımsızdır. Hangi grubun hangi makinede koştuğu etiketleri değiştirmez (madde 1). Makine etkisi raporu yalnız eğitim ve doğrulama bölmelerinde betimleyicidir (plan §6.4) |
| 5 | Kimlik: Mk1 `kemal-aygul`, Mk2 `istemihangenc-del`, Mk3 ve Mk4 `"*"` (yazma yetkili herhangi bir collaborator) | kullanıcı kararı [K, 6 Kasım]; plan §7 | Veri üretimine girmez; yalnız kimin gönderim yapabileceğini belirler. Yazma yetkisi denetimi her durumda sürer. "*" parçaları E2'de collaborator ve tek yazar denetiminden geçer |
| 6 | Makine kabulü F0: `code_test39.py` + `compare39.py` → `runs/ieee39_codetest_v2/` ile ayrık alanlar birebir, r_N ≤ 1e-8 göreli; python, andes, numpy, scipy ve kvxopt referansla birebir | plan §6.2–§6.3, D-3 [K]; S5a emsali | Makinenin üretime girme koşuludur; tanımları değiştirmez. r_N toleransı S5a'nın aynısıdır |
| 6a | F0 öteki kayan alanlar (maxdev, v_fault, w_end, z, x_hat, J …): bit düzeyinde aynı; değilse göreli fark \|a−b\| / max(\|a\|, \|b\|) ≤ 1e-8 ve ayrık sonuç değişmemiş. `tc`, `cct_lo`, `cct_hi`, `h`, `trip_delay_ms` kayan olsa da ayrık sayılır (birebir). Ayrıca manifestin zorunlu alanları, pip'te andes/numpy/scipy/kvxopt, all_pass ve dosya varlığı birebir (`compare39.py` başlığı ve sabitleri) | plan §6.2 ("yeni bir kuraldır ve S6 gate'inde açıkça sınıflandırılır"), D-3 [K] | Makine kabul koşuludur. Tolerans r_N'ninkiyle aynıdır (S5a emsali) ve ayrık sonucun değişmemesini ayrıca ister; hiçbir tanım, eşik ya da etiket değişmez. Sınıf: yalnız yürütme [gate, 6 Kasım] |
| 7 | Sürücü güvenlik kuralları: kilitler, sabit commit, HALT nedenleri, 48 saat, durdurma ve çökme sayımı | plan §7, talimat §2 | Yürütme güvenliğidir. Bir HALT veriyi değiştirmez, yalnız durdurur |
| 8 | Onay modeli: makine başına tek onay (somut listeyle, F0'da); statik iş ve Release ayrı onay | plan §10 [K, 3 Kasım]; talimat §0.4–0.5; prompt v6 | AGENTS kural 6'nın uygulanışıdır |
| 9 | Mk1 koordinatör işleri (birleştirme, `--mark-done`, gate, kilit, `main`) sürücü dışındadır | plan §4, §7 | Yetki ayrımıdır. `--mark-done` başarı tanımı v0.2 §10.3'ün birebir uygulamasıdır (kullanıcı kararı B6) |

Hiçbir madde "tanım" sınıfına girmez. Biri girseydi S6 dondurulmaz ve kullanıcıya gidilirdi (plan §1).

## 3. Kabul ve sıra

- **F1b eşdeğerliği:** Pilot dışı eğitim grupları 4 ve 5 üzerinde tek koşu, 2 parçaya bölünmüş koşu ile karşılaştırıldı (aynı makine). Anahtarlı jsonl'lar anahtar başına değer düzeyinde karşılaştırıldı; kayıt sırası tamamlanma sırasıdır ve karşılaştırılmaz (gate'ten geçmiş `tests/h1/test_h1_equivalence.py` `cmp_dirs` ile aynı liste; plan §6.1'deki "bit düzeyinde" ifadesi bu anlamdadır). Sürücü F1b sürerken c201825'te (15:42) değişti; F1b onu yalnız `--lock-run` sarmalayıcısı olarak kullandı. Veri kodu (`full39.py`, `gen_core39.py`) baştan sona aynıydı (manifestler ve `f1b_compare.json` SHA'ları). Sonuç `all_ok = true`: 7 dosya bayt eşit (s1, s1_pf, s3_nbrs, s4_plan, split_assignment, labels, points); 8 anahtarlı jsonl anahtar bazında eşit (s4_cct 179, t15_runs 268, s6_settle 15, s3_flat 50, s2_flat 16, t13_runs 3, a1_rows 2, s5_refine 1 kayıt); t13_repro ve t15_probes sıralı eşit; report.json tests bölümü aynı. Ortam: Python 3.12.10, ANDES 2.0.0, numpy 2.3.5, scipy 1.17.0, kvxopt 1.3.3.3; Mk1, 6 Kasım 2026 15:14–17:29 [S, `runs/ieee39_f1b/f1b_compare.json`].
- **Makineler arası eşdeğerlik** yalnız F0'a dayanır (plan §6.2).
- **Plan metni:** §1'deki plan satırı SHA'sı, plan metnini bu belgenin dondurulduğu andaki hâliyle sabitler. Plan sonradan değişirse S6 bu sürüme atıf yapar; değişiklik ayrı kayıt ister.
- **Sıra** (plan §4): F0 + F2 (ana) → E2 (Mk1 birleştirme + denetim + `--mark-done main`) → F3a (ek kuru çalıştırma ve duman) → F3 (ek) → E3 (birleşik rapor gate'i ve ana kilit). S6 ana ve ek koşuya aynen uygulanır.
- **Mk3 ve Mk4 sonradan katılabilir.** Eşitleme noktaları dört parçayı bekler. Toplam süreyi en son ya da en yavaş makine belirler. Bekleme TDS harcamaz; 48 saati aşarsa sürücü BEKLIYOR/BEKLEME_ASIMI ile çıkar ve aynı komutla yeniden başlatılır (talimat §2b).
- **Mk1'in üretim parçası** C: (NTFS) üzerindeki ayrı klondan (`C:\ieee39\`) prompt v6 ile koşar [K, 6 Kasım]. E: (exFAT) ağacı yalnız koordinatör işleri içindir.
