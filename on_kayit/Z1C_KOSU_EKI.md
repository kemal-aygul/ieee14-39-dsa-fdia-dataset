# Z1-c koşu eki: saldırı yerelleştirme etiketlerinin üretimi (IEEE14, IEEE39)

**Durum:** dondurulmuş, 13 Kasım 2026. Ek gate'i (Opus) tur 1 BLOCK (B1–B5), tur 2 PASS (koşullu R2-1 aynen işlendi). Gate'li taslak `plan_taslak/Z1C_KOSU_EKI.md` v2.1, SHA `e7c3c5fd18a357aa39956438bb1c5cb845a9ec7ed46feae889746790b8783494`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır.

Bu ek, dondurulmuş tanım kartı `on_kayit/Z1C_TANIM_KARTI.md`'yi (SHA `a608efbb8cdca17a6b7aa781475622db8775d2a08d0de60f8b9aff1e127b2bc1`) uygular. Etiket tanımı, ε, satır kümesi, test hijyeni ve durdurma politikası o karttadır. Bu ek o tanımları değiştirmez; yalnız kodu, komutları, sonuç ölçütünü ve kilidi sabitler. Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dayanak ve onay

- **Plan:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1 (`bb7017af…`). Z1a kilitleri bu dosyayı bağladığından plan dosyası değişmez.
- **Kullanıcı kararları [K, 12 Kasım 2026]:**
  - "Evet, Z1-c'ye başla";
  - A-Z1…A-Z10 için "Hepsi öneriyle uygun";
  - IEEE39 REF barası için "A-Z3 aynen: REF dahil".
- **Kapılar [S, DURUM]:**
  - Tanım kartı gate'i: tur 2'de PASS.
  - Z1-c kod gate'i: tur 1'de PASS (`a727db1`).
  - Kilit araçlarının Z1c genişletmesi (`write_lock_z1.py` `4cd1ca1a…`, `verify_lock_z1.py` `49f5b02f…`; commit `3eea72a`): tur 1 BLOCK (B1: yanlış `--card` reddedilmiyordu), düzeltmeden sonra PASS [S, DURUM 13 Kasım Z1c kilit araçları girdisi].
- **Kapsam:** TDS yok. Veri yayımı ve harici paylaşım yetkilendirilmez (AGENTS kural 6). Kilitli dosya değişmez (kural 2). Bu erişim (plan §0'daki `export` rolü) M2-c ya da M-39 tek test açılışı değildir.

## 2. Sabitlenen kod [S]

| Dosya | SHA-256 |
|---|---|
| `generator/localization_labels.py` | `f6ae4f29bd59d549ccc36d094cfdc560538be8fcf0468985de3abc9e786adc19` |
| `generator/code_test_localization.py` | `0298bab52c20b48f67085455085d91234ebd5166fb62ed4b009fe06f1889c234` |
| Kod sınaması `runs/localization_codetest_f6ae4f29/report.json` | `0d0f5ec070653a6e741e85b61e39b8979ed396abcaca8f08491e53205e8e7928` |
| `generator/audit_localization.py` | `ef544fc2a792be01b5dcb56ca60650767876fae6388760c65be332eb09d9d780` |
| `generator/selftest_audit_localization.py` | `f70135105b2f744448a7e3f69dc164e319d00b2326727a737a4ba21d56e27676` |
| `generator/write_lock_z1.py` | `4cd1ca1a9d2950aa0950ed2dc6b149996a42a03d5c61ea8bb62e25a96bf5ddaf` |
| `generator/verify_lock_z1.py` | `49f5b02f2fcdab447c267b28e00f0547aab8b8b5bb02064cf48b45912362be8a` |
| Yazıcı sınaması `runs/gate_betikleri/test_write_lock_z1.py` | `84019a41e72503bc6f31c7c459641f896b6da19c316d96fe5d0f0a9aa96404b9` |

**Girdi kilitleri** [S]:

| Sistem | Kök | Sa | Sb | G | S-b constants |
|---|---|---|---|---|---|
| IEEE14 | `e9f28266…` | `487ddb24…` | `8e7eff67…` | `0bc7866b…` | `ccb363d7…` |
| IEEE39 | `84c31cbf…` | Sa39 `a4c1f483…` | Sb39 `ecfa9282…` | `a4c21519…` | `3f81da84…` |

Tam dosya adları: `on_kayit/analiz_kumesi_kilidi_ieee14.json`, `…_ieee14_ek_Sa.json`, `…_ieee14_ek_Sb.json`, `…_ieee14_ek_G.json`; `on_kayit/analiz_kumesi_kilidi_ieee39.json`, `…_ieee39_ek_Sa39_88d748d4.json` (geçersiz `…_ek_Sa39.json` `626fb6f1…` değil), `…_ieee39_ek_Sb39_88d748d4.json`, `…_ieee39_ek_G_88d748d4.json`.

**Ortam:** C: `.venv-andes` (Python 3.12.10, numpy 2.3.5). Aynı kabukta `export OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8`. Komutlar E: deposunun kökünden çalıştırılır. Aynı anda tek sistem koşulur, bellek ≤ 6 GB (kural 7).

**Kilit araçlarının yükseltilmesi.** `write_lock_z1.py` ve `verify_lock_z1.py` Z1a kilitleri yazıldıktan sonra yükseltildi (c433941d/177e12c0 → 4cd1ca1a/49f5b02f; eski sürümler `ed36fc1`'de). Yazıcı sınaması `runs/gate_betikleri/test_write_lock_z1.py` de yerinde değiştirildi (f7bd1d44 → 84019a41); dosya git'te olmadığından Z1-a kartının sabitlediği `f7bd1d44` sürümü artık yoktur [S, sha256sum]. Gate betikleri bundan sonra git'tedir (`602b50f`).
- Dondurulmuş Z1-a kartı değişmez; eski SHA'lar Z1a kilitlerini yazan, doğrulayan ve sınayan araçların tarihsel kaydıdır.
- Z1c kilit araçları gate'i Z1a yolunun değişmediğini doğruladı; yazıcı sınaması 183/183, `verify_lock_z1.py --selftest` 252/252 [S, DURUM 13 Kasım Z1c kilit araçları girdisi].
- İki Z1a kilidindeki [K7] `writer_sha256` uyarısı beklenen ve kalıcı bir uyarıdır [S, adım 1 çıktısı].

## 3. Komutlar (önce IEEE14, sonra IEEE39)

`P=C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe`. Sistem başına `OUT=runs/${SYS}_localization_v1`.

| Sistem | `SYS` | `OUT` |
|---|---|---|
| IEEE14 | `ieee14` | `runs/ieee14_localization_v1` |
| IEEE39 | `ieee39` | `runs/ieee39_localization_v1` |

1. **Ön denetim.** Çıktı `runs/${SYS}_localization_v1_adim1.log`'a yazılır.
   - Doğrulayıcılar, hepsi çıkış 0 vermeli:
     - `$P verify_locks.py`;
     - `$P generator/verify_locks39.py --require sb`;
     - `$P generator/verify_lock_graph.py --require ieee14,ieee39`;
     - `$P generator/verify_lock_z1.py --require ieee14,ieee39` (iki Z1a [K7] uyarısı beklenir); IEEE39 adımında ayrıca `Z1c:ieee14` istenir.
   - §2'deki bütün SHA'lar, tanım kartı ve plan diskle eşleşmeli; dondurulmuş ekin SHA'sı DURUM'daki dondurma değeriyle eşleşmeli.
   - Yazılmış her Z1a ve Z1c kilidinin SHA'sı DURUM'daki değerle eşleşmeli.
   - Git ve klasör durumu:
     - `git status --porcelain -- generator/ on_kayit/ plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` boş olmalı.
     - `OUT` olmamalı.
     - `git check-ignore -v` örnek bir `labels_loc_*.npz` yolunu ve IEEE39 klasörünü dışarıda göstermeli.
2. **Üretici:** `$P generator/localization_labels.py --system $SYS --out $OUT --groups all > ${OUT}_konsol.log 2>&1; echo "CIKIS $?" >> ${OUT}_konsol.log`.
3. **Denetçi:** `$P generator/audit_localization.py $OUT --system $SYS > ${OUT}_audit.log 2>&1; echo "CIKIS $?" >> ${OUT}_audit.log`.
   - `--groups`, `--synthetic`, `--overwrite` ve `--proj-root` kullanılmaz.
   - Günlükler `OUT` dışında kalır.
4. **Sonuç gate'i** (bağımsız gate-reviewer; uygulayan değil). Gate'e verilenler: iki konsol günlüğü, adım 1 günlüğü ve `OUT`.
   - Gate `OUT`'a yazmaz ve denetçiyi `OUT` üzerinde yeniden koşmaz; gerekirse scratch kopyada koşar.
   - Test ve cal için yalnız sayımlara bakar.
   - Denetlediği şeyler:
     - §4'teki sonuç ölçütünün her alanı;
     - etiketlerin bağımsız olarak yeniden türetilmesi: en az 2 eğitim grubunda, kendi koduyla;
     - erişim rolleri: üretici test/cal için `export`, graf dosyaları için `structural-check`; denetçi test/cal için `structural-check`;
     - test hijyeni;
     - kod SHA'larının §2 ile eşleşmesi.
5. **Kilit** (yalnız GEÇTİ yolunda, sonuç gate'i PASS verdikten sonra):
   - Komut: `$P generator/write_lock_z1.py --package Z1c --system $SYS --dir $OUT --card on_kayit/Z1C_KOSU_EKI.md --gate "<G>" --decisions "<D>" --open-item "<O1>" … --open-item "<On>"`. Önce `--dry`, sonra aynı argümanlarla gerçek yazım. `--root` ve `--lock-dir` verilmez.
   - Kilit adları:
     - `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json`;
     - `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json`.
   - **`<G>`:** "Z1-c <sistem> yerelleştirme etiketleri sonuç gate'i (<model>, gate-reviewer, <tarih>, tur <n>): PASS; üretici çıkış 0; audit_localization 27/27 PASS (audit.json SHA <ilk 12>…); satır S-a <n>, S-b <n>; boş y_target <n>; REF∈y_changed <n>; ek on_kayit/Z1C_KOSU_EKI.md (<SHA ilk 12>…)".
     Satır sayıları, boş `y_target` ve REF∈`y_changed` sayıları `audit.json`'dan (`counts`/`rows`) alınır.
   - **`<D>`:** "Z1-c başlatma [K, 12 Kasım 2026] 'Evet, Z1-c'ye başla'; A-Z1…A-Z10 [K, 12 Kasım 2026] 'Hepsi öneriyle uygun'; REF [K, 12 Kasım 2026] 'A-Z3 aynen: REF dahil'; tanım kartı on_kayit/Z1C_TANIM_KARTI.md (a608efbb…); ε = 1e-6; veri yayımı kapsam dışı".
   - **`<O…>` maddeleri:**
     1. Boş `y_target` olan saldırı kayıtları (bulgu; ölçütte ele alınışı ön kayda bırakıldı).
     2. REF `y_changed`'de; kayıtlı `changed_buses` ile (a) sayısal kalıntı, (b) yapısal REF farkı veri kartında ayrı satırlardır.
     3. Veri kartı sayıları `audit.json`'dan alınır; üreticinin `report.json`'undaki kart dışı alanlar (örneğin `rows_total`) bağımsız denetlenmez.
     4. Denetçi manifestteki kod ve kart SHA'larını diskle karşılaştırmaz; bu denetimi kilit yazıcısı yapar.
     5. D3 için `mask_true ⊆ mask_avail` bilinçli olarak denetlenmez (`mask_avail` okuma listesinde değil).
     6. Z0 kalıntı oranı (bütün eğitim bölmesi, denetçi).
     7. Sonuç gate'inin engellemeyen notları; her biri ayrı madde.
   - Yazılan her kilidin SHA'sı DURUM'a yazılır (`verify_lock_z1` kilidin serbest metin alanlarındaki değişikliği yakalamaz). IEEE39 kilidi C: klonuna da kopyalanır.
6. **Son denetim:**
   - Adım 1'deki dört doğrulayıcı yeniden koşulur; çıktı `runs/${SYS}_localization_v1_adim6.log`'a yazılır. `verify_lock_z1` IEEE14'ten sonra `--package all --require ieee14,ieee39,Z1c:ieee14`; IEEE39'dan sonra `--package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39` ile çağrılır.
   - Kilit SHA'ları DURUM'la eşleşmelidir.

**Sıralama:**
- Dondurulmuş ek ve DURUM, IEEE14'ün adım 1'inden önce commit edilir.
- IEEE39'un adım 1'inden önce IEEE14'ün küçük çıktıları, kilidi ve DURUM commit edilir.
- IEEE39 klasörü ve kilidi git dışında kalır (Z1-a §8 emsali); IEEE14'ün küçük dosyaları ve kilidi commit edilir.
- `.gitignore`'daki `runs/*_localization_v1*/labels_loc_*.npz` ve `.git/info/exclude`'daki `runs/ieee39_localization_v1*/` satırları zaten vardır [S, `a727db1` ve yerel exclude].

## 4. Sonuç ölçütü ve sınıflandırma

**GEÇTİ** için şunların hepsi gerekir [Ö, kod gate'i pin listesi; alan adları araçların yazdığı adlardır]:
- Üretici ve denetçi çıkış 0 verir.
- `audit.json` üst düzeyi:
  - `pass_` true, `failed_checks` [], `warnings` [];
  - `n_checks` 27; `checks` altındaki her denetimde `pass_` true ve `skipped` alanı yok;
  - `synthetic` false, `groups_spec` "all";
  - `code_sha256` = §2'deki `audit_localization.py` SHA'sı;
  - `loc_dir` = `<SYS>_localization_v1`, `system` = `$SYS`.
- `audit.json` `checks` altı:
  - `row_totals.rows` tanım kartı §2 ile eşleşir (IEEE14 {"a": 14400, "b": 115262}; IEEE39 {"a": 14400, "b": 116800});
  - `label_files`: `expected` 240, `present` 240, `missing` [], `unexpected` [];
  - `z0_residue_measured.covers_all_train_groups` true.
- `manifest.json`: `code_file` `generator/localization_labels.py` ve `code_sha256` §2'deki üretici SHA'sı; `card_file` `on_kayit/Z1C_TANIM_KARTI.md` ve `card_sha256` tanım kartının SHA'sı; `groups_spec` "all"; `epsilon` 1e-6; `group_ids` 120 grup; `source_files` ve `graph_record_files` 240'ar girdi; `locks` kök, G, Sa ve Sb kilitleri.
- `report.json`: `schema` "localization_labels/1"; `system` = `$SYS`; `groups_spec` "all"; `epsilon` 1e-6; `card_sha256` tanım kartının SHA'sı; `rows_total` ({"S-a": …, "S-b": …}) tanım kartı §2 ile eşleşir. `report.json`'da `code_sha256` alanı yoktur; üretici kod SHA'sı yalnız `manifest.json`'dadır.
- `OUT`'ta tam olarak 240 `labels_loc_s<a|b>_g<N>.npz` ile `schema.json`, `report.json`, `manifest.json`, `access_log.jsonl`, `audit.json`, `audit_access_log.jsonl` bulunur; başka dosya ya da alt klasör yoktur.
- Üretici çıkışı 0 olduğu için boş `y_changed` = 0 ve `y_changed∖{REF}` ⊄ `changed_buses` = 0 olur; ikisinden biri ihlal edilirse üretici durur.

**Bulgu (koşuyu durdurmaz):** boş `y_target` olan saldırı kayıtları ve REF'in `y_changed`'de bulunması. Sayılır ve raporlanır.

**Durdurma.** Sıfır dışı her çıkışta koşu durur. Yeniden deneme yapılmaz, aynı klasöre yeniden koşulmaz, kullanıcıya bildirilir. Yarım klasör kanıt olarak kalır. IEEE14'te durdurma olursa IEEE39 başlamaz. Çıkış kodları [S, kod]:

| Araç, çıkış | Anlam | İzlenecek yol |
|---|---|---|
| Üretici 1 | `--out` reddi (`SystemExit`), erişim/yazma koruması (`RuntimeError`) ya da yakalanmamış istisna (traceback; bellek, G/Ç, JSON). `OUT` oluşturulduktan sonraki bir istisna yarım klasör bırakabilir. | kullanıcıya; traceback'li durumu sonuç gate'i sınıflandırır |
| Üretici 2 | argparse kullanım hatası; hiçbir şey yazılmaz | kullanıcıya; komut bu ekle karşılaştırılır |
| Üretici 3 | `SourceDataDefect`, kaynak veri kusuru; hiçbir şey yazılmaz | kullanıcıya |
| Üretici 4 | `ConsistencyDefect`; tanım kartı §7'ye göre kod kusuru; hiçbir şey yazılmaz | Tanım kartı §7'deki düzeltme, kod gate'i ve `_v2` yolu. İleti REF'in `changed_buses`'ta bulunması ya da `y_changed∖{REF}` ⊄ `changed_buses` ise önce kullanıcıya gidilir; neden kaynak veri olabilir [Ö, kod gate'i N1]. Kart §7 sınıflandırması değişmez. |
| Üretici 5 | `LockMismatch`; hiçbir şey yazılmaz | doğrulayıcılar koşulur, sonra kullanıcıya |
| Denetçi 1 | `audit.json` yazıldıysa FAIL; yazılmadıysa yakalanmamış istisna | aşağıdaki FAIL yolu |
| Denetçi 2 | `audit.json` ya da `audit_access_log.jsonl` zaten var, ya da argparse hatası | kullanıcıya; `--overwrite` kullanılmaz |
| Yazıcı 1 / 2 | `REDDEDİLDİ` ya da argparse hatası; kilit yazılmaz | kullanıcıya |
| Doğrulayıcı ≠ 0 (adım 1 ya da 6) | kilit zinciri hatası | kullanıcıya; yazılmış kilit silinmez |

Durdurma iletisi stderr'e yazılır. Python stderr'de `backslashreplace` kullandığından UTF-8 ortam değişkenleri yüklenmese de çıkış kodu değişmez; yalnız `∖`, `⊄` gibi karakterler günlükte `\u2216` biçiminde görünür [S, ek gate'i tur 2 denemesi, cp1254]. Değişkenler yine zorunludur: üreticinin stdout satırlarındaki `ı` her kod sayfasında kodlanamaz ve günlükler UTF-8 kalmalıdır. Adım 1 günlüğü bu değişkenlerin değerlerini yazar.

- Denetçi FAIL verirse (çıkış 1, `audit.json` yazılmış) kilit yazılmaz; yazıcı ve doğrulayıcı yalnız PASS kilitler. Koşu durur ve kullanıcıya bildirilir. Sonuç gate'i yine yapılır ve durumu tanım kartı §7'ye göre sınıflandırır (kod kusuru ya da kaynak veri kusuru).
- Kanıt kilitsiz bağlanır [Ö, Z1-L F1 emsali]: `OUT`'taki her dosyanın ve üç günlüğün (adım 1, konsol, denetim) SHA-256'ları sonuç gate'i metnine ve DURUM'a yazılır.
- `OUT` yeniden koşulmaz, düzenlenmez ve `--overwrite` ile yeniden denetlenmez; gate kararı da bunu açmaz. Yeniden denetim gerekirse yalnız scratch kopyada yapılır.
- Sonuç gate'inden kilide kadar `OUT`'a hiçbir şey yazılmaz ve denetçi yeniden koşulmaz.
- `manifest.json`'ı olmayan klasör geçersizdir ve kanıt olarak kalır.
- ε ve tanımlar değişmez (kural 5).

**`_v2` notu:** Kod kusurunda yol tanım kartı §7'dir: düzeltme, kod gate'i ve yeni klasör `runs/<sistem>_localization_v2`. Bu ek §2'de v1 kod SHA'larını sabitler ve dondurulduktan sonra değişmez (kural 2); v2 için yeni kod SHA'larını bağlayan, yeni adlı ve gate'li bir koşu eki gerekir. Bu ek tanım kartındaki hiçbir tanımı, eşiği ya da sabiti değiştiremez. Araçlar bugün yalnız v1'i kabul eder: `write_lock_z1.py` `--card` olarak yalnız `on_kayit/Z1C_KOSU_EKI.md`'yi; `verify_lock_z1.py` yalnız `card_file == on_kayit/Z1C_KOSU_EKI.md`, `dir == runs/<s>_localization_v1` ve `loc_dir == <s>_localization_v1`'i kabul eder. Bu yüzden bir v2 kilidinden önce yazıcı ve doğrulayıcı aynı kod gate'inde güncellenir [Ö, kilit araçları gate'i N1; Z1-a kartı §7 emsali]. v1 klasörü varsa kanıt olarak kalır.

## 5. Beklenen sayılar ve süre

- **Beklenen sayılar** [E, yalnız eğitim, iki araç bağımsız; DURUM]:
  - IEEE39 eğitim: boş `y_target` 424 (hepsi C2-V); REF `y_changed`'de C2-F 6.079, C2o 6.082, C3 5.623, D3 6.106.
  - IEEE14: her ikisi de 0.
  - Tam koşuda sayılar yalnız ölçülür; beklentiyle fark bir eşik değildir.
- **Süre:** her sistemde birkaç dakika [Ö]. Araçlar kaynak ve graf dosyalarının SHA'larını alır.
