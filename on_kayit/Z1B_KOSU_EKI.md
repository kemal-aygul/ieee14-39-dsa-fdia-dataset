# Z1-b koşu eki: değerlendirme katmanlarının üretimi (IEEE14, IEEE39)

**Durum:** dondurulmuş, 14 Kasım 2026. Ek gate'i (Opus) tur 1 BLOCK (B-1…B-5 yürütme hatası, B-6 eksik kanıt: P-listesi), tur 2 PASS (R-1…R-5 aynen işlendi). Gate'li taslak `plan_taslak/Z1B_KOSU_EKI.md` v1.1, SHA `3d6199f835898fdf0506fada0177a3f4254ea2c957bf841f6459457dd99a7c87`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır.

Bu ek dondurulmuş tanım kartı `on_kayit/Z1B_TANIM_KARTI.md`'yi uygular (SHA `5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848`). Katman tanımları, K4 kesim kuralı, satır kümesi, test hijyeni ve durdurma politikası o kartta yazılıdır; bu ek onları değiştirmez. Bu ek yalnız şunları sabitler:
- kod;
- komutlar;
- sonuç ölçütü;
- özet ve kilit yazımı.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dayanak ve onay

- **Plan:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1 (`bb7017af…`).
- **Kullanıcı kararları [K]:**
  - 12 Kasım 2026: A-Z1…A-Z10 için "Hepsi öneriyle uygun".
  - 13 Kasım 2026: "Evet, Z1-b'ye başla".
  - 13 Kasım 2026: U1–U5 için "Hepsi öneriyle uygun" (tanım kartı §1).
- **Kapılar [S, DURUM 13 Kasım]:**
  - Tanım kartı gate'i: tur 2'de koşullu PASS, dondurma `7f0f662`.
  - Kod gate'i: R-1 ve R-2 temizlendikten sonra PASS (`5173cce`).
  - Kilit araçları gate'i: tur 1 BLOCK (B-1, audit-read bağı), delta gate PASS (`2c04580`).
- **Kapsam:**
  - TDS yoktur.
  - Veri yayımı ve harici paylaşım yetkilendirilmez (AGENTS kural 6).
  - Kilitli dosya değişmez (kural 2).
  - Bu erişim M2-c ya da M-39'daki tek test açılışı değildir. Test ve kalibrasyon kayıtlarından yalnız tanım kartı §6'daki alanlar `structural-check` (üretici) ve `count` (denetçi) rolleriyle okunur.

## 2. Sabitlenen kod ve girdiler [S]

| Dosya | SHA-256 | Kilitten sonra değişirse |
|---|---|---|
| `generator/strata_ids.py` | `4210c0f12fa8b63caec1c25ca249dd2920939683d7ebde48b3980b171a59f32d` | [Z7] uyarı |
| `generator/audit_strata.py` | `ca4e3563050eadece931a03cc0ab0801a7e6d35ce52a552297e1d01ffc5ac0c7` | [Z7] uyarı |
| `generator/code_test_strata.py` | `1311a0cbb9645adf514c21bdccf654c1dc2dafdde67f4386b91c8e542e65c5fd` | [Z5] hata |
| Kod sınaması `runs/strata_codetest_4210c0f1/report.json` (git'te, `-f`) | `e9342d8d01d5363ad61ab21b49283494ccd939512ca1aca5b79c15c49d94ac64` | [Z5] hata |
| `generator/selftest_audit_strata.py` | `29b9803bfed094574b57371f448805b0f1903b7b422e93973330f03f6674e28b` | [Z5] hata |
| `generator/write_strata_summary.py` | `3bfbb00e4111cfe5c440bce8f5ae83a4bed68bd09e5de1a470abd55d3f59a7d5` | [Z5] hata |
| `generator/write_lock_z1.py` | `f7a697c048f55ccfedcf5019b6764d62e9bbe744f6ce4ea4540d1272a897f168` | [Z7] uyarı |
| `generator/verify_lock_z1.py` | `fe61c15c9df30b85a64aa98cc3dc3c215a36701420ce9f7c2bf57ddad884d67e` | (kilitte yok) |
| Yazıcı sınaması `runs/gate_betikleri/test_write_lock_z1.py` | `968b60abec7d06833a2467b31f601d083feaad02801e9b740d6f45f349ecef15` | (kilitte yok) |
| Prova betiği `runs/gate_betikleri/z1b_prova.py` (kök ajan; ek gate'i R-1 düzeltmesi: sürücüden bağımsız depo-dışı denetimi ve `_ek_Z1b` kilidi yazılmış sistemlerin de kopyalanması) | `6e18e0fbe4dfee0bded526589d41a0c8a279d50679fe0834b0814ef09d0d7416` | (kilitte yok) |
| Arayüz şartnamesi `plan_taslak/Z1B_KILIT_SPEC.md` | `36b43dc94375c7ad9b9b5bfb019138f258e073a0528ae53d2eb1e4b23e3c9454` | (kilitte yok) |

**Z5/Z7 ayrımı [Ö, kilit araçları gate'i R-2; şartname §6].**
- [Z5] satırları sert bağdır; kilit yazıldıktan sonra bu dört dosya değiştirilmez (kural 2).
- [Z7] satırları yalnız uyarı üretir: kod kayması kilidi geçersiz kılmaz, kilit koşuya bağlı kalır.

**Girdi kilitleri** [S]. Üretici, denetçi ve kilit araçları bunları içerikleriyle denetler. Bu ek, ön denetim için SHA'larını da sabitler (P-6):

| Kilit | SHA-256 |
|---|---|
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1a.json` | `f17a95935a2d54512eb307039464c4fabd42a5081d7047535d5348412452a4ef` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1a_88d748d4.json` | `f4361fdd273012ca1b788efc62c75b16291573cc753b846e36d476e1ce6216cc` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json` | `f220d5d98f338f3676d8d36316fc1d10ee66555578a70cdefb42a9251612e7a2` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json` | `e4841f8cccbafa529a5a2fbf35ee2a678b3c78a248f3e9bdcd205027e768d9f7` |

Kök, Sa, Sb ve G kilitleri Z1C_KOSU_EKI §2'deki gibidir. `verify_locks.py`, `verify_locks39.py` ve `verify_lock_graph.py` bunları doğrular.

**Ortam:**
- C: üzerindeki `.venv-andes` kullanılır (Python 3.12.10, numpy 2.3.5; daha eski numpy `savez`'in `allow_pickle` parametresini tanımaz).
- Aynı kabukta `export OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8` verilir.
- Komutlar E: deposunun kökünden, Git bash ile çalıştırılır.
- Aynı anda tek sistem koşulur (kural 7).

**Kilit araçlarının yükseltilmesi [S, R-4].**
- Z1c kilitleri yazıldıktan sonra araçlar şöyle değişti:

  | Araç | Eski SHA | Yeni SHA |
  |---|---|---|
  | `write_lock_z1.py` | `4cd1ca1a` | `f7a697c0` |
  | `verify_lock_z1.py` | `49f5b02f` | `fe61c15c` |
  | `test_write_lock_z1.py` | `84019a41` | `968b60ab` |

- Yeni dosya `write_strata_summary.py` (`3bfbb00e`) eklendi.
- Eski sürümler `5173cce`'de durur.
- Gate, Z1a ve Z1c yollarının değişmediğini doğruladı: gerçek repo çıktısı HEAD doğrulayıcısıyla satır satır aynı.
- Bundan sonra beklenen uyarılar 4 [K7]'dir: iki Z1a, iki Z1c. Z1C_KOSU_EKI'deki "iki Z1a [K7]" ifadesi tarihseldir.

## 3. Komutlar (önce IEEE14, sonra IEEE39)

`P=C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe` ve `OUT=runs/${SYS}_strata_v1`; `SYS` önce `ieee14`, sonra `ieee39`.

1. **Ön denetim.** Çıktı `runs/${SYS}_strata_v1_adim1.log`'a yazılır. Günlüğün başına ortam değişkenlerinin değerleri yazılır. Ardından `$P -c "import sys, numpy; print(sys.version.split()[0], numpy.__version__)"` çıktısı yazılır; `3.12.10 2.3.5` olmalı (P-2).
   - Dört doğrulayıcı koşulur, hepsi çıkış 0 vermeli:
     - `$P verify_locks.py`;
     - `$P generator/verify_locks39.py --require sb`;
     - `$P generator/verify_lock_graph.py --require ieee14,ieee39`;
     - `$P generator/verify_lock_z1.py --package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39`. 4 [K7] uyarısı beklenir. IEEE39 adımında `Z1b:ieee14` de istenir.
   - Diskle eşleşmesi gerekenler:
     - §2'deki bütün SHA'lar ve girdi kilitleri;
     - tanım kartı ve plan;
     - dondurulmuş bu ek (DURUM'daki dondurma değeriyle).
   - Git ve klasör durumu:
     - `git status --porcelain -- generator/ on_kayit/ plan_taslak/ZENGINLESTIRME_PLANI_Z1.md runs/gate_betikleri/z1b_prova.py runs/gate_betikleri/test_write_lock_z1.py runs/strata_codetest_4210c0f1/` çıkış 0 vermeli ve çıktısı boş olmalı. Bu adımdaki bütün git komutları `git -c safe.directory="$(pwd -W)"` önekiyle çağrılır (E: exFAT'ta önek olmadan git çıkış 128 verir ve stdout boş kalır; bu temiz sayılmaz) ve her birinin çıkış kodu günlüğe yazılır.
     - `OUT` olmamalı.
     - `git check-ignore -v --no-index` IEEE14 için `$OUT/strata_ids.npz` yolunu dışarıda göstermeli. IEEE39 için ayrıca şunları göstermeli: `runs/ieee39_strata_v1/report.json`, `on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json`.
2. **Üretici:** `$P generator/strata_ids.py --system $SYS --out $OUT --groups all > ${OUT}_konsol.log 2>&1; echo "CIKIS $?" >> ${OUT}_konsol.log`.
3. **Denetçi (P-4):** `$P generator/audit_strata.py $OUT --system $SYS > ${OUT}_audit.log 2>&1; echo "CIKIS $?" >> ${OUT}_audit.log`.
   - `--groups`, `--overwrite` ve `--proj-root` kullanılmaz.
   - Günlükler `OUT` dışında kalır.
4. **Sonuç gate'i.** Bağımsız bir gate-reviewer yapar, uygulayan yapmaz. Gate'e verilenler: adım 1 günlüğü, konsol günlüğü, denetim günlüğü ve `OUT`.
   - Gate `OUT`'a yazmaz; gerekirse scratch kopyada çalışır.
   - Test ve kalibrasyon için yalnız sayımlara bakar.
   - Denetlediği şeyler:
     - §4'teki ölçütün her alanı;
     - K4 n/q1/q2 değerlerinin tanım kartı §3'teki gate ölçümüyle bit eşitliği;
     - en az 2 eğitim grubunda dilimlerin kendi koduyla yeniden türetilmesi;
     - erişim rolleri ve test hijyeni;
     - manifest ve audit `code_sha256` değerlerinin §2 ile eşleşmesi (P-3).
5. **Kullanıcı onayı (plan §3; tanım kartı §7 adım 8).**
   - Sonuç gate'i PASS verdikten sonra kullanıcıya özet sunulur: sayımlar, kesim noktaları ve aile × dilim bulguları. Test ve kalibrasyon için yalnız sayım verilir.
   - Kullanıcı açıkça onaylamadan adım 6 ve sonrası yapılmaz.
6. **Prova (R-5).** `on_kayit/` altına geri alınamaz yazım yapılmadan önce iki şey yapılır.
   - **(a) Gerçek kökte özet yazıcısı:** `$P generator/write_strata_summary.py --system $SYS --dir $OUT --annex on_kayit/Z1B_KOSU_EKI.md --dry > ${OUT}_adim6a.log 2>&1; echo "CIKIS $?" >> ${OUT}_adim6a.log`. Çıkış 0 vermeli. Audit-read bağı bu komutla gerçek klasörde sınanır; komut hiçbir dosya yazmaz [S, ek gate'i sahte depo sınaması].
   - **(b) Scratch kökte tam zincir:**
     - Komut: `$P runs/gate_betikleri/z1b_prova.py --system $SYS --scratch <depo dışı, henüz var olmayan bir yol; herhangi bir sürücü> --gate "<G>" --decisions "<D>" --open-item "<O1>" … --open-item "<On>" > ${OUT}_prova.log 2>&1; echo "CIKIS $?" >> ${OUT}_prova.log`. `<G>`, `<D>` ve `<O…>` adım 7.2'dekilerle karakter karakter aynıdır.
     - Günlükte "PROVA GECTI" ve "CIKIS 0" bulunmalı; günlüğün SHA'sı DURUM'a yazılır.
     - Betik gerekli dosyaları aynı göreli yollarla scratch köke kopyalar: ortak dosyalar, `$SYS`'in dosyaları ve `_ek_Z1b` kilidi zaten yazılmış her sistemin dosyaları (IEEE39 provasında IEEE14; doğrulayıcı bulduğu her Z1b kilidini tam doğrular). Sonra orada şunları koşar: özet yazıcısı, kilit yazıcısı (önce `--dry`, sonra gerçek) ve doğrulayıcı (`--package Z1b`; kopyalanan her sistem `--require`'da).
     - Prova kaldıysa gerçek yazım yapılmaz ve kullanıcıya gidilir.
     - Prova scratch'i, doğrulama/kalibrasyon/test kimlik ve dilimlerini içeren npz kopyası taşır; prova geçtikten sonra silinir ve bu DURUM'a yazılır.
7. **Gerçek yazım (yalnız prova geçtiyse), şu sırayla:**
   1. `$P generator/write_strata_summary.py --system $SYS --dir $OUT --annex on_kayit/Z1B_KOSU_EKI.md`. Özet `x` kipinde yazılır.
   2. `$P generator/write_lock_z1.py --package Z1b --system $SYS --dir $OUT --card on_kayit/Z1B_KOSU_EKI.md --gate "<G>" --decisions "<D>" --open-item … --dry`.
   3. Aynı komut `--dry` olmadan. `--root` ve `--lock-dir` verilmez.
   - Kilit adları: `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json`.
   - **`<G>`:** "Z1-b <sistem> değerlendirme katmanları sonuç gate'i (<model>, gate-reviewer, <tarih>, tur <n>): PASS; üretici çıkış 0; audit_strata 50/50 PASS (audit.json SHA <ilk 12>…); satır S-a <n>, S-b <n>; K4 n <n>, q1 <hex>, q2 <hex>; kullanıcı onayı <tarih> '<söz>'; ek on_kayit/Z1B_KOSU_EKI.md (<SHA ilk 12>…)".
   - **`<D>`:** "Z1-b başlatma [K, 13 Kasım 2026] 'Evet, Z1-b'ye başla'; A-Z1…A-Z10 [K, 12 Kasım 2026] 'Hepsi öneriyle uygun'; U1–U5 [K, 13 Kasım 2026] 'Hepsi öneriyle uygun'; tanım kartı on_kayit/Z1B_TANIM_KARTI.md (5427db95…); veri yayımı kapsam dışı".
   - **`<O…>` maddeleri:**
     1. Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır (tanım kartı §1).
     2. Kesişimlerin ve dışarıda bırakma kolunun seçimi M2-c ya da M-39 ön kaydına bırakıldı (A-Z7).
     3. Uygulanabilirlik süzgecinin büyüklüğe bağlı etkisi (aile × K4 sayımları) bulgudur.
     4. Denetçi üreticinin `.py` SHA'larını kendisi doğrulamaz; bu denetimi kilit yazıcısı ve doğrulayıcı (P-3) yapar.
     5. Audit-read bağı, `audit_access_log.jsonl`'ın kendisinin kasıtlı olarak düzenlenmesine karşı koruma sağlamaz. Bu konuda koruma sonuç gate'i ve DURUM'daki SHA kaydıdır.
     6. Sonuç gate'inin engellemeyen notları; her biri ayrı madde.
   - Özetin ve kilidin SHA'ları DURUM'a yazılır. IEEE39 klasörü, özeti ve kilidi C: klonuna kopyalanır ve SHA'ları karşılaştırılır.
8. **Son denetim.** Adım 1'deki dört doğrulayıcı yeniden koşulur; çıktı `runs/${SYS}_strata_v1_adim8.log`'a yazılır.
   - `verify_lock_z1` IEEE14'ten sonra `--require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14` ile çağrılır.
   - IEEE39'dan sonra ayrıca `Z1b:ieee39` eklenir.
   - Beklenen uyarılar 4 [K7] (2 Z1a, 2 Z1c); Z1b kilitlerinde [Z7] beklenmez.
   - Günlüklerin (adım 1, konsol, denetim, 6a, prova, adım 8) SHA'ları PASS yolunda da DURUM'a yazılır; günlükler git dışıdır (`.gitignore:5`).

**Sıralama ve git:**
- Dondurulmuş ek, prova betiği ve DURUM, IEEE14'ün adım 1'inden önce commit edilir.
- IEEE39'un adım 1'inden önce IEEE14'ün küçük dosyaları commit edilir: `report.json`, `manifest.json`, `access_log.jsonl`, `audit.json`, `audit_access_log.jsonl`, özet, kilit ve DURUM. npz git dışıdır; SHA'sı kilittedir.
- IEEE39 klasörü, özeti ve kilidi git dışında kalır:
  - `.git/info/exclude:19-20` klasörü ve özeti kapsar;
  - `exclude:11` kilidi kapsar;
  - `.gitignore:33` npz dosyasını kapsar.

## 4. Sonuç ölçütü

**GEÇTİ** için şunların hepsi gerekir:
- Üretici ve denetçi çıkış 0 verir.
- `audit.json`:
  - `pass_` true, `delivery_verdict` true, `groups_spec` "all", `failed_checks` [];
  - `n_checks` 50 ve her denetimde `pass_` true, `skipped` yok;
  - `code_sha256` §2'deki denetçi SHA'sına eşit;
  - `card_sha256_expected` tanım kartının pinine eşit;
  - `train_only.cuts` içindeki `n`, `q1_hex`, `q2_hex` ve `numpy`, report.json `k4`'teki `n`, `q1_hex`, `q2_hex` ve `numpy_version` ile aynı (k4'ün diğer anahtarları açıklamadır; `write_lock_z1.py:387`, `verify_lock_z1.py:846` aynı dörtlüyü karşılaştırır).
  - `warnings` tam olarak bir öğedir: "240 Z1c etiket dosyasi SHA'si uretici manifestinde yok (…)" (`audit_strata.py:683`). Bu uyarı kod gate'inde kabul edildi.
- `report.json`:
  - `schema` "strata_ids/1", `groups_spec` "all", `card_sha256` pin;
  - `rows_total` IEEE14'te {"S-a": 14400, "S-b": 115262}, IEEE39'da {"S-a": 14400, "S-b": 116800};
  - `k4.n`, `q1_hex`, `q2_hex` tanım kartı §3'teki gate ölçümüyle aynı. Bir fark kod ya da kaynak kusuru belirtisidir: kilit yazılmaz ve kullanıcıya gidilir.
- `manifest.json`: `code_file` `generator/strata_ids.py`, `code_sha256` §2'deki üretici SHA'sı (P-3), `card_sha256` pin, `system` = `$SYS`, `groups_spec` "all", `python` "3.12.10" ve `numpy` "2.3.5" (P-2).
- `OUT` içinde tam olarak 6 dosya bulunur: `strata_ids.npz`, `report.json`, `manifest.json`, `access_log.jsonl`, `audit.json` ve `audit_access_log.jsonl`. Başka dosya ya da alt klasör yoktur.

**Durdurma.** Sıfır dışı her çıkışta koşu durur.
- Yeniden deneme yapılmaz ve aynı klasöre yeniden koşulmaz; kullanıcıya bildirilir. Yarım klasör kanıt olarak kalır.
- IEEE14'te durdurma olursa IEEE39 başlamaz.
- Çıkış kodlarının anlamı [S, kod]:

| Araç ve çıkış kodu | Anlam | İzlenecek yol |
|---|---|---|
| Üretici 1 | `--out` reddi/var (`SystemExit`), erişim/yazma koruması (`RuntimeError`) ya da yakalanmamış istisna; `OUT` oluştuktan sonraki istisna yarım klasör bırakabilir | kullanıcıya |
| Üretici 2 | argparse hatası | kullanıcıya |
| Üretici 3 | `SourceDataDefect`: tanım kartı §6 ön koşul ihlali; hiçbir şey yazılmaz | kullanıcıya (veri kusuru; kilitler değişmez) |
| Üretici 4 | `ConsistencyDefect`: kod kusuru | tanım kartı §8: düzeltme, kod gate'i, `_v2` |
| Üretici 5 | `LockMismatch` | doğrulayıcılar koşulur, sonra kullanıcıya |
| Denetçi 1 | `audit.json` yazıldıysa FAIL; yazılmadıysa yakalanmamış istisna | kilit yazılmaz; sonuç gate'i yine yapılır ve durumu tanım kartı §6/§8'e göre sınıflandırır |
| Denetçi 2 | `audit.json` ya da `audit_access_log.jsonl` zaten var, ya da argparse hatası | kullanıcıya; `--overwrite` kullanılmaz |
| Özet yazıcısı ≠ 0, kilit yazıcısı ≠ 0, prova kaldı | yazım reddedildi | kullanıcıya. Gerçek yazımda özet yazılıp kilit reddedilirse özet silinmez; kanıt olarak kalır ve DURUM'a yazılır. |
| Doğrulayıcı ≠ 0 | kilit zinciri hatası | kullanıcıya; yazılmış kilit silinmez |

- FAIL yolunda kanıt kilitsiz bağlanır: `OUT`'taki her dosyanın ve üç günlüğün SHA-256'ları sonuç gate'i metnine ve DURUM'a yazılır.
- `OUT` yeniden koşulmaz ve düzenlenmez.
- `_v2` notu: kod kusurunda tanım kartı §8 geçerlidir. Araçlar bugün yalnız v1'i kabul eder, bu yüzden v2 için yeni bir koşu eki ve araçların gate'li güncellemesi gerekir.

## 5. Beklenen sayılar ve süre

- **Beklenen sayılar** [S, yalnız eğitim, iki araç bağımsız; DURUM]:
  - Eğitim satırları: IEEE14 S-a 8.640 / S-b 69.157; IEEE39 S-a 8.640 / S-b 70.064.
  - K4 n = 51.840 (iki sistem).
  - Tam koşuda doğrulama, kalibrasyon ve test satırları yalnız sayılır.
- **Süre [Ö]:** üretici ve denetçi her sistemde birkaç dakika sürer; eğitim entegrasyonu dakikalar sürdü.
