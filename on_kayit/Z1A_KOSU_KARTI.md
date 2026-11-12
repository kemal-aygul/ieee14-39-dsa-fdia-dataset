# Z1-a koşu kartı: sızıntı ve yakın-kopya denetimi (IEEE14, IEEE39)

**Durum:** dondurulmuş, 12 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK (B1–B5, yalnız yürütme), tur 2 PASS (R2-1…R2-5 aynen işlendi). Gate'li taslak `plan_taslak/Z1A_KOSU_KARTI.md` v2.1, SHA `57c056882cf4e13aea3c80c1d9995a5c71a76de9802bda1e43aa91653930ca00`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dayanak, onay ve kapsam

- **Plan:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1, SHA `bb7017af35a6c761f9d76204830d3146f51cfcf3e1a249235aba78924e2717a2` (Z0 tur 2 PASS). Z1a kilidi bu plan dosyasını SHA ile bağlar. Bu yüzden ilk `_ek_Z1a` kilidi yazıldıktan sonra plan dosyası değiştirilemez; sonraki plan sürümleri yeni bir dosya adıyla yazılır (AGENTS kural 2) [Ö, Z1-L L3].
- **Kod gate'leri (Opus):**
  - Z1-a: tur 1 BLOCK (B1–B4), tur 2 PASS.
  - Z1-L (kilit araçları `write_lock_z1.py` `c433941d…`, `verify_lock_z1.py` `177e12c0…`; commit `ed36fc1`): PASS [S, DURUM 12 Kasım Z1-L girdisi].
- **Onay ve kapsam:**
  - Kullanıcı "Evet, Z1-a'ya başla" dedi [K, 12 Kasım 2026].
  - A-Z1…A-Z10 için "Hepsi öneriyle uygun" dedi [K, 12 Kasım 2026].
  - TDS yoktur, bu yüzden ayrı TDS onayı gerekmez; kart gate'i ve dondurma gerekir.
  - Kart veri yayımını ve harici paylaşımı yetkilendirmez (AGENTS kural 6). Kilitli dosya değişmez (kural 2).
- **Denetim 2 karar kuralı** [K, 12 Kasım 2026; kullanıcının seçimi: "Önerilen kural"]:
  - Kural val ve cal için ayrı ayrı uygulanır. k, eğitime en yakın komşu mesafesi eşiğin kesinlikle altında kalan çapaların sayısıdır.
  - X ~ Bin(n, 0,01) için P(X ≥ k) < 0,01 ise bölme BAŞARISIZ olur.
  - Tasarım boyutlarında bu, doğrulamada (n = 90) k ≥ 5, kalibrasyonda (n = 60) k ≥ 4 demektir. Gözlenen n geçerlidir.
  - `n_groups_with_any_below` yalnız bilgidir [Ö, kod gate'i tur 2].
- **Z1-a sonucu (sistem başına)** [K, 12 Kasım 2026]: dışa aktarıcı geçmeli (çıkış 0, `all_pass` true, denetim 2 bu kurala göre) VE bağımsız denetçi PASS vermeli. Sonuç bu iki alandan mekanik olarak okunur.
- **Test ve kalibrasyon erişimi** (plan §0; AGENTS kural 1; A-Z6):
  - Test ve cal kayıt dosyaları (`records_g*.npz`) yalnız plan §0'ın izin verdiği rollerle açılır.
    - Dışa aktarıcı bu dosyaları `structural-check` rolüyle ve yalnız §5'teki yedi kimlik anahtarıyla açar.
    - Denetçi `count` rolüyle açar; aynı anahtarlara ek olarak `attack_family`'yi okur.
  - Testte yalnız sayım ve kimlik eşleşmesi yapılır. Test (α, lj, pv) değeri tutulmaz; test için mesafe ya da istatistik hesaplanmaz.
  - Kalibrasyonda denetim 2 mesafesine yalnız üretim girdileri (α, lj, pv) girer; cal kayıt dosyasından ölçüm alanı okunmaz.
  - Bu erişim M2-c tek test açılışı değildir. DURUM'daki 12 Kasım notu bu cümleyle düzeltilir.

## 2. Sabitlenen kod ve kanıt [S]

| Dosya | SHA-256 |
|---|---|
| `generator/leakage_audit.py` | `c1c5b8cd8a9390beb531c05f3db23170349d9660deee19d2a19ee06179ce466c` |
| `generator/audit_leakage.py` | `57315e31ba4f8683611d7c8c7c081b169a25a4359cdb1e74f2f8a89a48e54404` |
| `generator/code_test_leakage.py` | `413e27111eb57f836e7a9bdebc633fc2d7f03a00645bf7dea79c37a3612bae6e` |
| `generator/selftest_audit_leakage.py` | `9f2d1e9f8bf3bbed0a3a293635e6231b17a6957c1391fa468e3dc6d14c119a61` |
| `generator/write_lock_z1.py` | `c433941d681a73547351d4f764157ee9c4ba25e2a5d37d323941a7b67c612554` |
| `generator/verify_lock_z1.py` | `177e12c0b8cc43b98807f0f9dbccd0a7aa4b9328abc3d1ed92599e3f5c7703bf` |
| Kod sınaması `runs/leakage_codetest_413e2711/report.json` | `745b1af46c97739b77eb48ce59ed707ea8d130710e4af2ff278211abb2349cb3` |
| Yazıcı sınaması `runs/gate_betikleri/test_write_lock_z1.py` | `f7bd1d4482bc5ff6bc53ac09ad825bb34dd4bbd1ffc06a225ac1fbb964b7f09f` |

- Kod sınaması `all_pass` ve `integration_ok` verdi. 23 ekili sızıntının her biri doğru denetime atandı.
- Yazıcı sınaması 78/78, doğrulayıcı öz-sınaması 107/107 geçti.
- Z1-L uçtan uca koşusu (sentetik depo; `runs/gate_betikleri/z1a_gate/z1l_pipeline.sh`, `z1l_build.py`): dışa aktarıcı → denetçi → yazıcı → `verify_lock_z1 --require` zinciri 2 kilit, 0 hata verdi. Kilit yazıldıktan sonra yapılan 36 bozmadan (`z1l_mut.py`) beklentisi hata ya da uyarı olan 33'ü yakalandı. Kilidin kendi alanlarındaki 3 düzenleme (gate metni, `locked_at`, `n_source_files` uyarlanarak bir `source_files` girdisinin silinmesi) `verify_lock_z1` tarafından yakalanmaz (çıkış 0); bunlara karşı koruma DURUM'a yazılan kilit SHA'sıdır (L4) [S, kart gate'i tur 2'de yeniden koşuldu].
- `9682af95`, `af85b651` ve `c1c5b8cd` kod sınaması klasörleri geçersizdir; kanıt olarak kalır, atıf yapılmaz.
- **Ortam:** C: `.venv-andes` (Python 3.12.10, numpy 2.3.5). Değişkenler aynı kabukta `export` edilir: `OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8`. Komutlar E: deposunun kökünden çalışır. Aynı anda tek sistem koşulur, bellek ≤ 6 GB.

**Kaynaklar** [S, kod gate'i; 413e2711 manifestiyle eşleşir]. Koşu manifestinin `source_files` ve `lock_files` SHA'ları bunlarla eşleşmelidir.

| Sistem | Kaynak | SHA önekleri |
|---|---|---|
| IEEE14 | points | `full_v1` `2bf708d3…`, `full_v1_ext_1342feda` `7cd72fca…` |
| | bölme dosyaları | `d7838a87…`, `a3b6fd0d…` |
| | S-a/S-b `0411896d` | constants `ccb363d7…`, S-a report `da782d38…`, S-a manifest `6f0bff40…`, S-b manifest `de324ad6…`, attack_log `4763fe26…` |
| | records_index | `b72ec877…`, `81805941…` |
| | graf | manifest `7e2bcead…`, norm_train `0829f16d…` |
| | M1-a | access_log `5e67cafc…`, manifest `cf8ed073…` |
| IEEE39 | points | `8c6b12e2…`, `df4fd6f0…` |
| | bölme dosyaları | `6c414cea…`, `0b7340f8…` |
| | S-a/S-b `88d748d4` | constants `3f81da84…`, S-a report `96aaccf8…`, S-a manifest `e3c700d2…`, S-b manifest `2f16000c…`, attack_log `0599c7b4…` |
| | records_index | `d5f8f1ee…`, `80023f70…` |
| | graf | manifest `308752bf…`, norm_train `5ac42f9a…` |
| Kilitler | IEEE14 | `e9f28266…`, Sa `487ddb24…`, Sb `8e7eff67…`, G `0bc7866b…` |
| | IEEE39 | `84c31cbf…`, Sa39 `a4c1f483…`, Sb39 `ecfa9282…`, G `a4c21519…` |

## 3. Komutlar (önce IEEE14, sonra IEEE39)

`P=C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe`

| Sistem | `SYS` | `SA` | `SB` | `OUT` |
|---|---|---|---|---|
| IEEE14 | `ieee14` | `runs/static_a_0411896d` | `runs/static_b_0411896d` | `runs/ieee14_leakage_v1` |
| IEEE39 | `ieee39` | `runs/ieee39_static_a_88d748d4` | `runs/ieee39_static_b_88d748d4` | `runs/ieee39_leakage_v1` |

1. **Ön denetim:**
   - `$P verify_locks.py`, `$P generator/verify_locks39.py --require sb` ve `$P generator/verify_lock_graph.py --require ieee14,ieee39` çıkış 0 vermeli.
   - `$P generator/verify_lock_z1.py` çıkış 0 vermeli. Bu komut, o ana kadar PASS kilidi yazılmış sistemler için `--require` ile koşulur.
   - §2'deki bütün SHA'lar diskle eşleşmeli.
   - `git status --porcelain -- generator/ on_kayit/ plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` boş olmalı (izlenmeyen dosyalar dahil).
   - `OUT` olmamalı.
   - O ana kadar yazılmış her `_ek_Z1a` kilidinin SHA-256'sı DURUM'daki değerle eşleşmeli.
2. **Dışa aktarıcı:** `$P generator/leakage_audit.py --system $SYS --out $OUT --groups all > runs/<OUT adı>_konsol.log 2>&1; echo "CIKIS $?" >> runs/<OUT adı>_konsol.log`.
   - Beklenen sonuç çıkış 0 ve `report.json` `all_pass` true.
   - Çıkış 1 ve `all_pass` false ise (istisna olmadan) adım 3 yine koşulur; sınıflandırma §7'ye göre yapılır.
   - İstisna ya da 0/1 dışı çıkış bir durdurma koşuludur.
3. **Denetçi:** `$P generator/audit_leakage.py $OUT --system $SYS --sa-dir $SA --sb-dir $SB --near-dup-rule binom --near-dup-alpha 0.01 --ddof 0 > runs/<OUT adı>_audit.log 2>&1; echo "CIKIS $?" >> runs/<OUT adı>_audit.log`.
   - `--groups`, `--no-source-sha` ve `--overwrite` kullanılmaz. Günlükler `OUT` dışında kalır.
   - **GEÇTİ yolu için `audit.json`'da:**
     - `verdict` = `PASS`, `failed = []`, `unverified = []`, `groups_subset` null;
     - `code_sha256` = §2'deki `audit_leakage.py`; `system` = `$SYS`;
     - beş denetimin her birinde `status` PASS, `mismatches = []`, `unverified_required = []`;
     - denetim 2 `recomputed.decision_rule`: `applied` true, `alpha` 0.01, `split_pass` = {val: true, cal: true};
     - `access_log`, `manifest`, `report_hygiene` ve `sources` PASS;
     - `manifest` bölümünde `mismatches`, `missing` ve `unlisted` boş.
   - **`report.json`'da:**
     - `all_pass` true, `groups_spec` `all`, `subset_run` false;
     - `checks.check2.anchors_skipped_label_ne_authority` yok ya da {};
     - `test_hygiene.test_distance_computed` false;
     - `test_hygiene.points_forbidden_keys_retained` = [];
     - `test_hygiene.test_cal_record_files_opened_with_roles` = [`structural-check`].
   - **`OUT/manifest.json`'da:**
     - `files` anahtarları tam olarak {`access_log.jsonl`, `report.json`};
     - `code.sha256` = §2'deki `leakage_audit.py`;
     - `params`: near_pctl 1.0, near_rate 0.01, binom_alpha 0.01;
     - `lock_files` ve `source_files` §2 ile eşleşir.
   - Veri bulgusu yolu §7'dedir.
4. **Sonuç gate'i.** Bağımsız bir gate-reviewer tarafından yapılır; uygulayan kişi değil.
   - **Gate'e verilenler:** iki konsol günlüğü, `OUT`'taki beş dosya ve adım 1'deki doğrulayıcı çıktıları.
   - **Gate'in denetledikleri:**
     - adım 3'teki bütün alanlar;
     - §7'ye göre sınıflandırma (GEÇTİ / veri bulgusu / kod kusuru) ve Z1-a sonucunun [K] kuralına göre mekanik okunuşu;
     - `report.json` ile `audit.json` arasında denetim 2 eşiğinin; val/cal için `n`, `k`, `p_value` ve `pass_` değerlerinin eşitliği. `dim` IEEE14'te 16, IEEE39'da 29 olmalı;
     - denetim 5 madde durumlarının §6 ile uyumu: GEÇTİ yolunda `contradiction` yoktur; 5.4 `verified` ve n = 12.240;
     - erişim:
       - `access_log.jsonl`'da test/cal npz yalnız `structural-check` ile açılmış olmalı ve `keys` §5 listesinin alt kümesi olmalı;
       - `audit_access_log.jsonl`'da test npz yalnız `count`/`structural-check` ile açılmış olmalı;
       - `stat` yalnız train/val/cal kayıtlarında ve yalnız bölme dosyalarıyla `points.json` üzerinde kullanılmış olmalı;
     - test hijyeni: `report.json` ve `audit.json`'da test için sayım, geçti/kaldı ve null dışında değer yok;
     - kod SHA'larının §2 ile eşleşmesi.
   - **Gate'in yapmayacakları:** `OUT`'a yazmaz ve denetçiyi `OUT` üzerinde yeniden koşmaz. Gerekirse scratch kopyada koşar.
5. **Kilit** (yalnız GEÇTİ yolunda; sonuç gate'i PASS verdikten sonra):
   - **Komut:** `$P generator/write_lock_z1.py --package Z1a --system $SYS --dir $OUT --card on_kayit/Z1A_KOSU_KARTI.md --gate "<G>" --decisions "<D>" --open-item "<O1>" … --open-item "<On>"`.
     - Önce `--dry`, sonra aynı argümanlarla gerçek yazım yapılır.
     - `--root` ve `--lock-dir` verilmez. Komut depo kökünden çalışır.
   - **Kilit adları:** `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1a.json` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1a_88d748d4.json`.
   - **`<G>`:** "Z1-a <sistem> sızıntı denetimi sonuç gate'i (<model>, gate-reviewer, <tarih>, tur <n>): PASS; dışa aktarıcı all_pass true; audit_leakage PASS (audit.json SHA <ilk 12>…); denetim 2 val k/n p, cal k/n p; kart on_kayit/Z1A_KOSU_KARTI.md (<SHA ilk 12>…)".
   - **`<D>`:** "Z1-a başlatma [K, 12 Kasım 2026] 'Evet, Z1-a'ya başla'; A-Z1…A-Z10 [K, 12 Kasım 2026] 'Hepsi öneriyle uygun'; denetim 2 kuralı [K, 12 Kasım 2026] 'Önerilen kural'; plan v0.2.1 (bb7017af…); veri yayımı kapsam dışı".
   - **`<O1…On>`:**
     1. `report.json`'daki "binom p >= 0.01 … [Ö], koşu kartında sabitlenmelidir" notu, 12 Kasım [K] kararıyla geçersizdir.
     2. A-Z5: Z1-a test sayımları Z1-b tanımlarını belirlemez.
     3. α, lj ve pv etiket bilgisi taşır (slack P); yakın-kopya denetimi etiketten bağımsız değildir.
     4. Denetim 5 kısmi maddeleri (§6).
     5. Bağımsız doğrulanmayan alanlar (§6).
     6. Test erişim rolleri: dışa aktarıcı `structural-check`, denetçi `count`; denetçinin günlüğe girmeyen manifest okumaları (§5).
     7. Sonuç gate'inin engellemeyen notları; her biri ayrı madde.
   - **Sonuç gate'inden kilide kadar** `OUT`'a hiçbir şey yazılmaz ve denetçi yeniden koşulmaz. Yazılan her kilidin SHA'sı DURUM'a yazılır [Ö, Z1-L L4].
6. **Son denetim** (kilitten sonra):
   - `$P verify_locks.py`, `$P generator/verify_locks39.py --require sb` ve `$P generator/verify_lock_graph.py --require ieee14,ieee39` çıkış 0 vermeli.
   - `$P generator/verify_lock_z1.py --require <PASS kilidi olan sistemler>` çıkış 0 vermeli.
   - Yazılmış her `_ek_Z1a` kilidinin SHA-256'sı DURUM'a yazılan değerle eşleşmeli (L4; `verify_lock_z1` kilidin kendi alanlarındaki düzenlemeleri yakalamaz).

**Sıralama:**
- Dondurulan kart (`on_kayit/Z1A_KOSU_KARTI.md`) ve DURUM, IEEE14'ün adım 1'inden önce commit edilir; aksi hâlde adım 1'in `git status` denetimi durdurur.
- IEEE39'un adım 1'inden önce IEEE14 çıktıları, varsa IEEE14 kilidi ve DURUM commit edilir.
- IEEE39'un adım 2'sinden önce `.git/info/exclude`'a `runs/ieee39_leakage_v1*/` eklenir.
- IEEE39 kilidi C: klonuna da kopyalanır.

## 4. Sabit tanımlar ve eşikler (sonuca bakılarak değiştirilmez, AGENTS kural 5)

- **Çapa ve vektör** [K, A-Z1]:
  - Çapalar `event_type = none` satırlarıdır ve bölme dosyası otoritesine göre bölmelere atanır.
  - Vektör (α, lj, pv) yalnız eğitimden standartlaştırılır.
  - Eğitim eşiği hesaplanırken aynı grubun çiftleri dışlanır.
  - Boyut IEEE14'te 16, IEEE39'da 29 [S, kod sınaması].
- **Uygulama sabitleri** [Ö, kod gate'i tur 2; bu kartla dondurulur]: ddof = 0; sıfır sd 1 alınır; uzaklık Öklid'dir; `np.percentile(…, 1.0)` doğrusal.
- **Eşik ve kural** [K, A-Z1 ve 12 Kasım denetim 2 kuralı]:
  - Eşik, eğitimde gruplar arası en yakın komşu mesafesinin 1. yüzdeliğidir. "Altında" kesin `<` demektir.
  - `NEAR_RATE` 0,01 nominaldir; eğitim içi gözlenen oran (3/360 ve 4/360 [S]) kullanılmaz.
  - `BINOM_ALPHA` = 0,01.
- **Test** [K, A-Z6]: test çapaları için mesafe hesaplanmaz.
- **α/lj kaynağı** [S, kod]: dışa aktarıcı `points.json`'dan, denetçi bölme dosyasından okur. Denetim 3'ün `info_only` bölümü ikisinin eşitliğini denetler.

## 5. Alan izin listesi, roller, "okunmaz" tanımı

- **Okunan alanlar:**
  - **npz:** `record_id`, `op_id`, `group_id`, `split`, `seed_key`, `topology_id`, `parent_record_id`. Denetçi ayrıca `attack_family`'yi okur.
  - **points:** `op_id`, `group_id`, `dispatch_id`, `band`, `split`, `parent_id`, `event_type`, `alpha`, `lj`, `pv`. α, lj ve pv yalnız otorite bölmesi train, val ya da cal olan çapalarda tutulur. Test satırlarında yalnız kimlik tutulur.
  - **attack_log:** dışa aktarıcı yalnız `record_id`'yi; denetçi `record_id` ve `family`'yi okur.
  - **S-a report:** yalnız `tests.T3.by_split` anahtar adları ve `tests.T3.n` kullanılır.
- **"Okunmaz":** JSON çözücüsü değeri ayrıştırır ve hemen atar; değer tutulmaz, kullanılmaz, yazılmaz. Dosyanın bütününü SHA ile özetlemek serbesttir.
- **Roller (dışa aktarıcı, `access_log.jsonl`):**
  - `identity-read`: train ve val npz kimlik anahtarları;
  - `structural-check`: test ve cal npz, karışık bölmeli ve paylaşılan bütün dosyalar;
  - `metadata`: Sa/Sb kilitleri, norm_train, M1-a günlüğü ve manifesti.
- **Roller (denetçi, `audit_access_log.jsonl`):**
  - `count`: bütün npz dosyaları (izin listesi ve `attack_family`), `records_index.jsonl`, `attack_log.jsonl`, `constants.json`, bölme dosyaları ve `points.json`'un test kaydı;
  - `stat`: bölme dosyaları ve `points.json`'un yalnız train/val/cal kaydı (α, lj, pv);
  - `structural-check`: dışa aktarıcı çıktıları, paylaşılan dosyalar ve kod dosyaları.
  - Test ve cal npz için başka rol yoktur.
- **Kapsam dışı (bilinçli kapsam sınırı).** Aşağıdakiler erişim günlüğüne girmez; hiçbiri test ya da cal kayıt dosyası değildir:
  - dışa aktarıcıda AST ya da regex için okunan kod dosyaları ve yalnız SHA'sı alınan kilitler;
  - denetçide S-a `manifest.json`, S-b `manifest.json`, graf `manifest.json` ve M1-a `manifest.json` okumaları.

## 6. Denetim 5 anlamları ve bağımsız doğrulanmayan alanlar

- **Denetim 5:** `pass_` "çelişki yok" demektir.
  - 5.1d kısmidir: yalnız üst sınır denetlenir, G kâhini okunmaz.
  - 5.3 IEEE14'te kısmidir: M1-a yalnız train/val dosyalarını açtı; eğitim satırlarıyla uydurma iddiası [E]'dir. IEEE39'da not_applicable'dır.
  - 5.4 tam koşuda doğrulanır; n = 12.240 beklenir.
  - Dışa aktarıcının "verified" dediği bir maddeyi denetçi doğrulayamazsa sonuç UNVERIFIED olur.
- **Bağımsız doğrulanmayan alanlar** (doğrulanmış diye atıf yapılmaz):
  - `splits.*.n_below` (k'nin kopyası);
  - `n_groups_with_any_below`;
  - `anchors_skipped_label_ne_authority`;
  - denetim 3 betimleyici toplamları;
  - denetim 2 `params`;
  - manifest `params` ve `code`.
- Kod SHA'larını sonuç gate'i §2'ye karşı denetler.

## 7. Durdurma, sınıflandırma ve başarısızlık politikası

- **Durdurma koşulları.** Biri olursa o sistemde sonraki adıma geçilmez, kilit yazılmaz ve kullanıcıya bildirilir; IEEE14'te durdurma olursa IEEE39 başlamaz.
  - adım 1'de bir doğrulayıcının sıfır dışı çıkış vermesi, §2'deki bir SHA'nın uyuşmaması, `git status`'un temiz olmaması ya da `OUT`'un var olması;
  - dışa aktarıcının istisnayla ya da 0/1 dışı kodla durması;
  - denetçinin çıkış 2 vermesi ya da `audit.json` yazmaması;
  - aşağıda tanımlanan bir kod ya da ayrıştırma kusuru;
  - sonuç gate'inin PASS vermemesi;
  - kilit yazıcısının ya da adım 6 doğrulayıcılarının reddi veya sıfır dışı çıkışı. Yazılmış kilit silinmez.
- **Veri bulgusu (durdurma değildir)** [Ö, Z1-L F3]. Bütün şu koşullar sağlanmalıdır:
  - dışa aktarıcı ve denetçi çıkış 1 ile normal biter;
  - `report.json` `all_pass` false olur;
  - `audit.json` `verdict` FAIL ve `unverified = []` olur;
  - başarısız her denetimde `mismatches = []` ve `unverified_required = []` olur; yani başarısızlık yalnız kural ya da ihlal kaydından gelir;
  - `access_log`, `manifest`, `report_hygiene` ve `sources` PASS olur;
  - `report.json`'da `pass_` false olan denetimler, `audit.json` `failed` listesindekilerle aynı olur;
  - sonuç gate'i bulguyu doğrular.

  Bu, denetim 2'nin yanında denetim 1, 3, 4 ve 5'teki gerçek kimlik, grup, ebeveyn ve köken bulgularını da kapsar. Veri bulgusu ve kod kusuru tanımlarına girmeyen her durum kod kusuru sayılır. Gate doğrularsa:
  - o sistemin Z1-a sonucu BAŞARISIZ (veri bulgusu) olarak DURUM'a ve veri kartının bilinen sınırlarına yazılır;
  - **kilit yazılmaz.** Yazıcı ve doğrulayıcı yalnız PASS kilitler [S, Z1-L]. Böylece bir `_ek_Z1a` kilidi her zaman yeniden üretilmiş ve kural uygulanmış bir PASS demektir;
  - kanıt kilitsiz bağlanır [Ö, Z1-L F1]: `OUT`'taki beş dosyanın ve iki günlüğün SHA-256'ları sonuç gate'i metnine ve DURUM'a yazılır. Klasör yeniden koşulmaz, `--overwrite` ile yeniden denetlenmez ve düzenlenmez;
  - kullanıcıya bildirilir. Öteki sistem bildirimden sonra devam eder; IEEE14'teki veri bulgusu IEEE39'u durdurmaz [Ö, Z1-L F4];
  - `verify_lock_z1 --require` yalnız PASS kilidi olan sistemleri listeler. Öteki sistemin kilidinin bilerek olmadığı DURUM'a yazılır [Ö, Z1-L F2];
  - veri bulgusu yeniden koşuyla "düzeltilmez" [Ö, Z1-L F5].
- **Kod ya da ayrıştırma kusuru.** Belirtileri: `mismatches` dolu olması, `verdict = UNVERIFIED`, ek bölümlerden birinin FAIL olması ya da yukarıdaki istisnalar. Gerekenler:
  - düzeltme ve kod gate'i;
  - yeni klasör `runs/<sistem>_leakage_v2`;
  - yeni adla, yeni kod SHA'larını bağlayan gate'li bir kart eki.

  Aynı klasöre yeniden koşulmaz; v1 klasörü kanıt olarak kalır ve sonucu raporlanır. v2, §4'teki hiçbir tanımı, eşiği ya da sabiti değiştiremez.
  - `verify_lock_z1.py` yalnız `runs/<s>_leakage_v1` klasörünü kabul eder (`:171`). Bu yüzden `verify_lock_z1` aynı kod gate'inde `v\d+`'yı kabul edecek biçimde güncellenmeden v2 kilidi yazılmaz [Ö, Z1-L L1].
- **Kilitten sonra bulunan kusur:** kilit değişmez (AGENTS kural 2). Yazıcı her sistem için tek bir Z1a kilidine izin verdiğinden yeni bir kilit adı, araç güncellemesi ve gate gerekir [Ö, Z1-L L2].
- Kural ve eşik sonuca bakılarak değiştirilmez (AGENTS kural 5).

## 8. Beklenen süre ve git

- **Süre:** her sistemde ≈ 1–3 dk [Ö]. IEEE39 araçları 1,2 GB'lık S-b kümesinin SHA'sını alır.
- **Git:** IEEE14'te `runs/ieee14_leakage_v1/` içindeki küçük dosyalar ve kilit commit edilir. IEEE39'un `runs/ieee39_leakage_v1/` klasörü ve kilidi, IEEE39 düzenine göre git dışında kalır (`.git/info/exclude`; kilit zaten `on_kayit/analiz_kumesi_kilidi_ieee39*.json` desenine girer). `*.log` dosyaları zaten git dışındadır.
- **Uyarı:** `verify_lock_z1.py --selftest --workdir X`, X'i siler. `--workdir` yalnız yeni bir scratch yoluyla verilir [S, Z1-L L6].
