# Z1-d A4 tanım kartı: birleştirme tablosu (IEEE14, IEEE39)

**Durum:** dondurulmuş, 14 Kasım 2026. Kart gate'i (Opus) tur 1 koşullu PASS (R-1…R-7; R-1'de kök ajan seçeneği (a) seçti, kullanıcı kararı gerekmedi). Gate'li taslak `plan_taslak/Z1D_BIRLESTIRME_KARTI.md` v1.1, SHA `bc6fda4297ee2fb795829b8aa8660b836a94938e4ba5305f50c10524f01eb3bb`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır.

Bu kart Z1-d'nin A4 parçasını tanımlar. A5 (veri kartı ve G4) ile A6 (taban skor çerçevesi) ayrı belgelerdir. Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dayanak, onay ve kapsam

- **Plan:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1 (`bb7017af…`), §1 Z1-d A4 (:90).
- **Kullanıcı kararları [K]:**
  - 12 Kasım 2026: A-Z1…A-Z10 için "Hepsi öneriyle uygun".
  - 14 Kasım 2026: "Evet, Z1-d'ye başla".
- **Amaç [Ö]:** her kayıttan, o kayda ait bütün etiket ve özellik dosyalarına giden tek ve doğrulanmış bir dizin. Modelleme kodu bu dizinle satır bulur; birleştirme kuralı her paket için yeniden yazılmaz.
- **Kapsam:**
  - TDS yoktur. Yeni kayıt, etiket ya da özellik üretilmez.
  - Tabloda hiçbir etiket ya da ölçüm değeri yoktur: y*, CCT, marj, G, c, a, z, x̂, J, `y_target` ve benzerleri kopyalanmaz. Tablo yalnız kimlik, bölme ve dosya/satır göstergelerinden oluşur.
  - Kilitli hiçbir dosya değişmez (kural 2). Veri yayımı yoktur (kural 6).
- **Test açılışı değildir:** test ve kalibrasyon dosyalarından yalnız §4 okuma listesi okunur: kimlik alanları, yapısal alanlar (`feasible`, `se_code`) ve `labels.json` anahtarları; rol `structural-check`'tir. Değer okunmaz, istatistik hesaplanmaz; yalnız sayım ve geçti/kaldı yazılır. Karma bölmeli dosyalar (`labels.json`, `points.json`, `strata_ids.npz`) `access_log.jsonl`'a `split = mixed` ile yazılır.

## 2. Kaynaklar [S, olgu taraması 14 Kasım]

| Kaynak | IEEE14 | IEEE39 | Bağlayan kilit |
|---|---|---|---|
| DSA etiketleri (`labels.json`, `op_id` anahtarlı sözlük) | `runs/full_v1/`, `runs/full_v1_ext_1342feda/` | `runs/ieee39_full_v1/`, `runs/ieee39_full_v1_ext_297bb456/` | ana kilit |
| Tasarım noktaları (`points.json`) | aynı klasörler | aynı klasörler | ana kilit |
| S-a kayıtları `records_g<N>.npz` | `runs/static_a_0411896d/` | `runs/ieee39_static_a_88d748d4/` | Sa ek kilidi |
| S-b kayıtları `records_g<N>.npz`, `attack_log_g<N>.jsonl` | `runs/static_b_0411896d/` | `runs/ieee39_static_b_88d748d4/` | Sb ek kilidi |
| Graf `graph_records_s<a\|b>_g<N>.npz` | `runs/ieee14_graph_v1/` | `runs/ieee39_graph_v1_88d748d4/` | `_ek_G` |
| Yerelleştirme `labels_loc_s<a\|b>_g<N>.npz` | `runs/ieee14_localization_v1/` | `runs/ieee39_localization_v1/` | `_ek_Z1c` |
| Katmanlar `strata_ids.npz` | `runs/ieee14_strata_v1/` | `runs/ieee39_strata_v1/` | `_ek_Z1b` |
| Bölme ve bant (`constants.json`) | S-b klasörü | S-b klasörü | Sb ek kilidi |
| Düz özellikler `features_primary.npz` | `runs/static_a_0411896d/`, `runs/static_b_0411896d/` | `runs/ieee39_static_a_88d748d4/`, `runs/ieee39_static_b_88d748d4/` | Sa / Sb ek kilidi |

**Bağlayan kilitler (tam adlar):**
- `labels.json` / `points.json`: `on_kayit/analiz_kumesi_kilidi_ieee14.json` ve `…_ieee39.json` (`sha256`, depoya göreli yol).
- S-a: `…_ieee14_ek_Sa.json` ve `…_ieee39_ek_Sa39_88d748d4.json` (`static_a_files`). `…_ieee39_ek_Sa39.json` kullanılmaz; o kilit `runs/ieee39_static_a_1e2ab319`'u bağlar.
- S-b ve `constants.json`: `…_ieee14_ek_Sb.json` ve `…_ieee39_ek_Sb39_88d748d4.json` (`static_b_files`).
- Graf: `…_ieee14_ek_G.json` ve `…_ieee39_ek_G_88d748d4.json` (`graph_files`).
- Yerelleştirme: `…_ek_Z1c.json` ve `…_ek_Z1c_88d748d4.json` (`files`).
- Katmanlar: `…_ek_Z1b.json` ve `…_ek_Z1b_88d748d4.json` (`files`).

- **Kimlik çözümü:**
  - S-a: `record_id = a:{op_id}:{k}`, k = 0…3 (gürültü örneği).
  - S-b: `record_id = b:{op_id}:{k}:{aile}`; `parent_record_id` S-a kaydıdır.
  - `op_id` = `record_id.split(":")[1]`; `group_id` = `int(op_id.split("_")[0][1:])`.
  - Aynı kural `export_graph.py:203-207`'de belgelidir.
- **DSA etiket kapsamı:** her `labels.json` dosyasında 1.550 anahtar vardır. Bunlar G=1 olan 1.500 nokta ile G=0 olan 50 N-1 noktasıdır. N-1 noktalarının geri kalanı etiketsizdir. Ana dosya 0–59, ek dosya 60–119 gruplarını taşır.

## 3. Satırlar ve sütunlar

**Satır kümesi:** sistemin bütün kayıtları. S-a 14.400 ve S-b 129.600, toplam 144.000 satır. Satır kümesi süzgeci bir sütunla gösterilir; kayıtlar süzülmez.

**Sıra:** önce `sa`, sonra `sb`; `group_id` artan; grup içinde kaynak `records_g<N>.npz` sırası.

**Dosya tablosu (`files.json`):** tablodaki her dosya göstergesi bu listedeki bir tamsayı dizinidir. Liste her dosya için şunları taşır:
- göreli yol;
- SHA-256 (bağlayan kilitteki değerle eşit);
- tür: `dsa_labels`, `points`, `records_a`, `records_b`, `attack_log`, `graph`, `loc`, `strata`, `features_primary`.

**Tablo (`join_table.npz`, `np.savez_compressed`, `allow_pickle=False`):**

| Sütun | dtype | Değer |
|---|---|---|
| `record_id` | `<U` | kaynak değer |
| `stage` | `<U2` | `sa` / `sb` |
| `op_id` | `<U` | `record_id`'den çözülür; kayıttaki `op_id` ile eşit olmalı |
| `group_id` | int64 | `op_id`'den çözülür; kayıttaki `group_id` ile eşit olmalı |
| `split` | `<U5` | kayıttaki değer; `constants.json` `group_splits` ile eşit |
| `pidx` | int64 | kayıttaki değer |
| `noise_id` | int64 | kayıttaki değer |
| `parent_record_id` | `<U` | S-b'de kayıttaki değer; S-a'da `""` |
| `rec_file`, `rec_row` | int32, int64 | kayıt dosyası dizini ve satırı |
| `alog_file`, `alog_line` | int32, int64 | S-b'de `attack_log` dosyası ve 0 tabanlı satır; S-a'da −1 |
| `dsa_file` | int32 | `op_id` bir `labels.json` anahtarıysa o dosyanın dizini; değilse −1 |
| `in_row_set` | bool | S-a'da `se_code = ok`; S-b'de `feasible = 1 ∧ se_code = ok` |
| `graph_file`, `graph_row` | int32, int64 | satır kümesindeyse graf dosyası ve satırı; değilse −1 |
| `loc_file`, `loc_row` | int32, int64 | satır kümesindeyse yerelleştirme dosyası ve satırı; değilse −1 |
| `strata_row` | int64 | satır kümesindeyse `strata_ids.npz` satırı; değilse −1 |
| `fp_file`, `fp_row` | int32, int64 | satır kümesindeyse aşamanın `features_primary.npz` dosyası ve satırı; değilse −1 |

DSA etiketinin anahtarı `op_id`'nin kendisidir. Bu yüzden ayrı bir anahtar sütunu yoktur; `dsa_file ≥ 0` anahtarın var olduğunu gösterir.

## 4. Okuma listesi, roller ve test hijyeni

- **Kayıt dosyaları:** `record_id`, `op_id`, `group_id`, `split`, `pidx`, `noise_id`, `parent_record_id` (S-b), `feasible` (S-b), `se_code`.
- **`attack_log`:** her satırdan yalnız `record_id`. Satır, `object_pairs_hook` ile yalnız bu anahtar tutularak ayrıştırılır.
- **Graf, yerelleştirme ve katman dosyaları:** yalnız `record_id`.
- **`labels.json`:** yalnız üst düzey anahtarlar (`op_id`). Değerler ayrıştırma sırasında atılır (`object_pairs_hook`; Z1-a "Okunmaz" emsali).
- **`points.json`:** her öğeden yalnız `op_id`, `group_id` ve `split`.
- **`constants.json`:** `group_splits`.
- **`features_primary.npz`:** IEEE39'da yalnız `record_id`; IEEE14'te yalnız `topology_id` (dosyada `record_id` yoktur).
- Okuma listesi bir izin listesidir: listede olmayan her alan yasaktır.
- **Roller:** eğitim dahil bütün bölmeler `structural-check` rolüyle okunur; bu paket hiçbir bölmede istatistik hesaplamaz. Her açılış `access_log.jsonl`'a yazılır.
- **Yasak:** kayıtlardaki z, x̂, c, a, J ve `mask_*`; `labels.json` değerleri; `points.json` durum alanları; graf ve yerelleştirme dizileri.

## 5. Ön koşullar (ihlal: hiçbir şey yazılmaz, çıkış 3, kullanıcıya)

- Satır sayıları:
  - S-a 14.400, S-b 129.600; grup başına S-a 120, S-b 1.080.
  - Satır kümesinde IEEE14 S-a 14.400 / S-b 115.262; IEEE39 S-a 14.400 / S-b 116.800 (Z1-c ve Z1-b kilitleriyle aynı).
- Kimlik tutarlılığı:
  - `record_id` biçimi ve önekleri doğru; `op_id` ve `group_id` çözümü kayıttaki değerlerle aynı.
  - `record_id` sistem içinde tekil.
  - S-b'nin `parent_record_id`'si var olan bir S-a kaydıdır.
  - Her `op_id` iki `points.json` dosyasının birleşiminde tam bir kez bulunur. `split` ve `group_id` değerleri `points.json` ve `constants.json` ile tutarlıdır.
- `attack_log` satırı i'nin `record_id`'si, kayıt dosyasının satırı i ile aynıdır.
- Graf, yerelleştirme ve katman dosyalarındaki `record_id` dizisi, satır kümesinin kaynak sıradaki `record_id` dizisiyle bit düzeyinde aynıdır.
- DSA:
  - Her `labels.json` anahtarı `points.json`'da vardır.
  - İki dosyanın anahtar kümeleri ayrıktır.
  - Dosya başına anahtar sayısı 1.550'dir.
- `features_primary` satırları: IEEE39'da aşama başına `record_id` dizisi satır kümesinin kaynak sıradaki dizisiyle bit düzeyinde aynıdır. IEEE14'te dosyada kimlik yoktur; eşleme üretim kodunun sırasından gelir (`static.py:90, 326-332, 538-546`: gruplar artan, grup içinde kayıt sırası, satır kümesi süzgeci). Sınanan: aşama başına satır sayısı eşitliği ve `topology_id` dizisinin bütün satırlarda eşitliği. IEEE14 eşlemesi kimlikle değil kod ve yapıyla doğrulanmıştır; şemada ve veri kartında böyle etiketlenir.
- `in_row_set` ⇔ `graph_row`, `loc_row`, `strata_row` ve `fp_row` ≥ 0.
- `attack_log` satırı, evrensel satır sonu (CRLF dahil) ile okunan bir metin satırıdır.
- Beklenen tasarım sayıları (her sistem): DSA anahtarı olan `op_id` 3.100; `dsa_file ≥ 0` olan satır S-a 12.400, S-b 111.600; −1 olan satır S-a 2.000, S-b 18.000.
- Her kaynak dosyanın SHA'sı bağlayan kilitle eşleşir; eşleşmezse çıkış 5 (`LockMismatch`).

## 6. Çıktı, sayımlar ve denetim

- **Koşu klasörü:** `runs/ieee14_join_v1/` ve `runs/ieee39_join_v1/`; klasör varsa üretici durur. İçerik:
  - `join_table.npz`, `files.json`;
  - `report.json`: kart SHA'sı, satır sayıları ve aşağıdaki sayımlar;
  - `manifest.json`: kod, girdi ve çıktı SHA'ları, Python ve numpy sürümü;
  - `access_log.jsonl`;
  - `schema.json`: sütun sözlüğü (ad, dtype, −1/`""` anlamı), §2 çözüm kuralı, §3 sıra ve satır kümesi kuralı, `files.json` türleri ve şu kullanım notları: (i) tablonun hiçbir sütunu model girdisi değildir; kimlikler, bölme ve `in_row_set` (`feasible`'dan türer) meta alandır (`on_kayit/M1_MODELLEME_5_9.md` §1.2). `record_id`'nin dördüncü parçası `attack_family`'dir ve c_A'yı belirler; ayrı aile sütunu bu yüzden yoktur. (ii) `dsa_file ≥ 0` yalnız anahtarın varlığını gösterir, DSA kapsamını göstermez: her dosyadaki 50 N-1 noktası G = 0'dır; kapsam süzgeci ilgili ön kayıtta etiket dosyasındaki `G` ile uygulanır. (iii) Test ve kalibrasyon satırlarının göstergeleri ön kayıtlı tek açılıştan (IEEE14 M2-c, IEEE39 M-39) önce izlenmez.
  - bağımsız denetimin `audit.json` ve `audit_access_log.jsonl` dosyaları.
- **Sayımlar (yalnız sayım):** bölme × aşama başına:
  - satır sayısı;
  - satır kümesindeki satır sayısı;
  - `dsa_file ≥ 0` olan satır sayısı;
  - DSA anahtarı olan farklı `op_id` sayısı.
- **Bağımsız denetim** (worker 2, üreticiyi okumadan):
  - Tabloyu kaynaklardan kendi koduyla yeniden kurar ve satır satır karşılaştırır.
  - Bütün satırlarda her göstergeyi izler ve hedefteki `record_id` (kayıt, `attack_log` satırı, graf, yerelleştirme, katman) ya da `labels.json` anahtarı eşleşmesini sınar; örnekleme yoktur.
  - Ön koşulları ve sayımları yeniden hesaplar.
  - Rolleri: eğitim ve doğrulama `structural-check`, test ve kalibrasyon `count`.
  - Çıktısı yalnız eşitlik sonucu ve sayımdır.

## 7. Kapılar, kilit ve git

Sıra Z1-b emsalidir:
1. bu kartın gate'i ve dondurma;
2. üretici ve bağımsız denetim (iki çalışan) ile kod gate'i; kod sınaması ve denetçi öz-sınaması yalnız eğitim grupları ve sentetik veriyle yapılır;
3. kilit araçlarına Z1d paketi (ortak şartname, ayrı yazıcı ve doğrulayıcı) ve gate'i;
4. koşu eki `Z1D_KOSU_EKI`, gate'i ve dondurma;
5. koşu ve bağımsız denetim;
6. sonuç gate'i;
7. kullanıcı onayı;
8. kilit: `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1d.json` ve `…_ieee39_ek_Z1d_88d748d4.json`. Kilit kartı, koşu ekini, koşu klasöründeki her dosyayı ve §2 kaynak kilitlerinin SHA'larını bağlar; `report.json` sayımları kilide girer; kilit SHA'sı DURUM'a yazılır.

**Her adımdan sonra:** `verify_locks.py`; `generator/verify_locks39.py --require sb`; `generator/verify_lock_graph.py --require ieee14,ieee39`; `generator/verify_lock_z1.py --package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14,Z1b:ieee39` (Z1d kilitlerinden sonra Z1d simgeleri eklenir).

Bu pakette ayrı bir dondurulmuş özet yoktur [Ö]: tablo kimlik dizinidir ve sayımlar kilitte bulunur.

**Git (koşudan önce; Z1-b §7 emsali):** `.gitignore`'a `runs/*_join_v1*/join_table.npz` ve `runs/join_codetest_*/` eklenir (kilidin bağlayacağı kod sınaması raporu `git add -f` ile izlenir). `.git/info/exclude`'a `runs/ieee39_join_v1*/` eklenir; IEEE39 kilidini `exclude:11` zaten kapsar. Kapsam `git -c safe.directory='*' check-ignore -v` ile doğrulanır. IEEE14: küçük dosyalar ve kilit commit edilir; npz SHA'sı kilittedir. IEEE39: klasör ve kilit git dışında kalır; C: klonuna kopyalanır, SHA'lar karşılaştırılır.

## 8. Durdurma

- Kod kusuru: düzeltme, kod gate'i ve `_v2` klasörü.
- Tanımın sonuca bakılarak değiştirilmesi bir sözleşme değişikliğidir. Gate'ten ve kullanıcı kararından geçer (kural 5).
