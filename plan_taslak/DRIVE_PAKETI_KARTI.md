# Drive paketi kartı v0.4.2 (v0.4.1 kart gate'i tur 5 PASS; v0.4.2 eklerini kod gate'i tur 4 PASS ile kabul etti)

**Tarih:** 23 Kasım 2026. **Durum:** taslak.
**Sürüm geçmişi:** v0.1 kart gate'i tur 1'de BLOCK aldı (B1–B7). v0.2 bulgulara ve kullanıcının aşağıdaki kararlarına göre yeniden yazıldı. Tur 2 BLOCK aldı (R2-1…R2-3); v0.3 bunları ve N1–N6 notlarını işler. Tur 3 PASS; v0.3.1 tur 3'ün engelleyici olmayan beş notunu işler (yeniden gate gerekmez, gate notu). v0.4 (23 Kasım 2026): kullanıcı kararıyla kısıtlı klasör tamamlanır (§8). Kart gate'i tur 4 BLOCK (B1 XS dışlaması "her şey" isteğiyle çelişiyor → kullanıcı kararı A-D7; B2 kod gate'i sırası yok; B3 dört tutarsızlık); v0.4.1 bunları ve N1–N4 notlarını işler.

**Kullanıcı isteği [K, 23 Kasım 2026]:** "şimdi bu veri kümelerinin bir de proje ekibi ile ortak kullandığımız drive klasörüne eklenebilecek bir versiyonunu istiyorum. Hem domain bağlamı hem de veri kümesinin detayları hem insan hem ajan okumasına uygun şekilde verilsin (insan için pdf ajan için md olabilir mesela)".

**Kullanıcı kararları [K, 23 Kasım 2026]:**
- **Kapsam:** "Belgeler + test ayrı arşiv"; dil Türkçe.
- **Test kısmı [A-D1 kapandı]:** "Özgün release zip'leri kısıtlı klasörde". Yeni test dosyası üretilmez. Kısıtlı klasöre kanonik release arşivleri değiştirilmeden konur ve yalnız yürütücü açar.
- **Kalibrasyon [A-D4 kapandı]:** "Ayrı kalibrasyon zip'i".
- **Dinamik dosyalar [A-D2 kapandı]:** "Yalnız çekirdek". Pakete yalnız `labels.json`, `points.json` ve `s4_cct.jsonl` girer; ham ara kayıtlar kanonik kaynakta kalır.
- **Pilot ve geçersiz klasör [A-D3, A-D5 kapandı]:** "İkisi de girmesin". `runs/ieee39_pilot_v1/` ve `runs/ieee39_static_a_1e2ab319/` ekip arşivlerine girmez.
- **Kısıtlı klasörün tamamlanması [K, 23 Kasım 2026, v0.4]:** kullanıcı, IEEE14 dinamik dosyalarının Drive'da hiçbir yerde olmadığı bilgisinden sonra "önerilen ile devam et" ve "veri kümesinde elimizdeki her şey olsun" dedi. Kısıtlı klasöre commit `<C>`'nin tam depo arşivi ve yalnız yerelde duran ek dosyalar eklenir (§8). Ekip arşivleri değişmez.
- **A-D7 ve kapsam [K, 23 Kasım 2026]:** "Hepsi girsin" (geçici sınama, smoke, codetest ve kuru koşu klasörleri de yerel eklere girer); "Yalnız bu depo" (depo dışındaki `../ip2_faz0_sse_fdia_dos/`, `../ieee39-h1/`, `../ieee39-mk1-bilgi/` ve `C:\ieee39\` girmez; kitap bölümü ayrı kapsamdır); "Evet, proje içi" (`kaynaklar/` altındaki üçüncü taraf belgeler depo arşivinde kalır; ekip Drive'ı proje içi kullanım sayılır, yeniden dağıtılmaz).

**Kanıt etiketleri:** [K] karar, [Ö] öneri, [S] ölçülmüş (dosya yolu verilir), [A] açık karar.

## 1. Amaç ve sınırlar

- **Amaç.** IEEE14 ve IEEE39 veri kümelerinin proje ekibinin ortak Drive klasörüne konacak bir sürümünü hazırlamak. Sürüm şunları içerir:
  - insan için PDF belgeler;
  - ajan için MD belgeler ve makine okunur bir manifest;
  - ekip çalışma arşivleri: eğitim + doğrulama ve ayrı kalibrasyon;
  - release zip'leri, commit `<C>` depo arşivi ve yerel ekleri taşıyan kısıtlı bir klasör.
- **Yayın türü [K].** Ekip içi paylaşımdır; kamuya açık yayın, DOI ya da lisans ilanı değildir. Drive'a yüklemeyi kullanıcı yapar. Yüklemeden önce kullanıcı paket gate raporunu ve manifest özetini görür ve yüklemeyi [K] olarak teyit eder; teyit DURUM'a yazılır.
- **Ayrımın niteliği.** Ayrım bir hijyen yardımcısıdır, erişim denetimi değildir. Depo yetkisi olan ekip üyeleri özel GitHub release'lerine erişebilir.
- **Bu iş şunları yapmaz:**
  - Yeni benzetim yapmaz; TDS harcanmaz.
  - Kilitli dosyaları değiştirmez.
  - Yeni istatistik üretmez; belgelerdeki her sayı kaynak dosyasıyla gösterilir.
  - Model koşmaz.
- **Kanonik veri.** Kanonik veri iki yerdedir:
  - özel GitHub release'leri `data-ieee14-v2` ve `data-ieee39-v1`;
  - üretim anındaki commit `<C>`'de git ile izlenen dosyalar (commit kimliği manifeste yazılır).

## 2. Paket düzeni

Paket deponun dışında, `E:\1001 projesi 2026\drive_paketi_v1\` altında üretilir (git'e girmez).

```
drive_paketi_v1/
  00_OKU_BENI.pdf / .md
  01_ALAN_BAGLAMI.pdf / .md
  02_IEEE14_VERI_KUMESI.pdf / .md
  03_IEEE39_VERI_KUMESI.pdf / .md
  04_KULLANIM_VE_HIJYEN.pdf / .md
  ajan/
    AJAN_REHBERI.md
    manifest.json
    sema/                              K4 şema dosyalarının kopyaları (§3a)
    ornek_yukleme.py                   yalnız eğitim + doğrulama arşivini okur
  veri/
    ieee14_egitim_dogrulama.zip        arşiv kökü ieee14_egitim_dogrulama/
    ieee14_kalibrasyon.zip             arşiv kökü ieee14_kalibrasyon/
    ieee39_egitim_dogrulama.zip
    ieee39_kalibrasyon.zip
    SHA256SUMS.txt
  KISITLI_tam_veri/
    KISITLI_OKU_BENI.md                kim ve ne zaman açar; test ön kayıttan sonra bir kez
    ieee14_v2.zip                      GitHub release varlığı, değiştirilmeden
    ieee39_v1_core.zip                 GitHub release varlığı, değiştirilmeden
    ieee39_v1_static_b.zip             GitHub release varlığı, değiştirilmeden
    depo_tam_<C8>.zip                  commit <C>'de git ile izlenen bütün dosyalar (§8)
    yerel_ekler.zip                    ne git'te ne release'te olan, §8 tablosundaki yerel dosyalar
    SHA256SUMS.txt
```

**Arşiv içi düzen.**
- Bayt eşit kopyalar, arşiv kökünün altında depo göreli yollarını korur.
- Süzülmüş türevler ara ek alır: `<ad>.egitim_dogrulama.<uzantı>` ya da `<ad>.kalibrasyon.<uzantı>`. Böylece hiçbir türev kilitli bir dosyanın yolunu taşımaz.
- Belgeler şunu söyler: "Arşivleri depo içine açmayın. `verify_locks.py` pakette geçmez; doğrulama `SHA256SUMS.txt` ve `manifest.json` ile yapılır."

**Kısıtlı klasörün içeriği [K, A-D1].**
- Release zip'leri GitHub'dan indirilir ve SHA-256'ları veri kartı §7'deki değerlerle karşılaştırılır. IEEE14 değeri `15cbd959…` olarak kartta vardır; IEEE39 değerleri `VERI_KARTI_IEEE39.md` §7'den alınır.
- v0.4: IEEE14 dinamik verisi ve git'teki öteki bütün dosyalar `depo_tam_<C8>.zip` içinde, yalnız yerelde duran ek dosyalar `yerel_ekler.zip` içinde gelir (§8). v0.3.1'deki "ayrı bir zip üretilmez" kuralı kullanıcı kararıyla kalktı.
- Bu klasörde hiçbir dosya açılıp ayrıştırılmaz.

## 3. Sınıflar

| Sınıf | Anlamı | Nereye gider |
|---|---|---|
| **G** | Grup başına dosya (`_g<N>`) | Bölmesine göre bayt eşit kopya: eğitim/doğrulama → `*_egitim_dogrulama.zip`, kalibrasyon → `*_kalibrasyon.zip`, test → ekip arşivlerine girmez |
| **K2** | Satırları grup kimliğiyle ayrılabilen karışık dosya | Süzülmüş iki türev: eğitim + doğrulama satırları ve kalibrasyon satırları. Test satırları hiçbir türeve girmez |
| **K2b** | Bölme dosyası kopyası | Karartılmış türev, ayrıntı §3b |
| **K4** | İzin listesindeki sabit, şema ya da yalnız eğitim dosyası | İki ekip arşivine değiştirilmeden girer |
| **X** | Ekip arşivlerine girmez | Release kaynaklı X dosyaları kısıtlı klasördeki release zip'lerinde; git kaynaklı X dosyaları commit `<C>`'de ve kısıtlı klasördeki `depo_tam_<C8>.zip` içindedir |

**Fail-closed kuralı [K].** Tabloda adı ya da deseni olmayan her kaynak dosya X'tir. Ekip arşivlerine yalnız tabloda G, K2, K2b ya da K4 olarak yazılmış dosyalar girer.

**K4 ölçütü.** Her yaprak değer şunlardan biridir:
- sistem sabiti;
- şema ya da yapılandırma metni;
- sayım;
- yalnız eğitim bölmesinden hesaplanmış bir istatistik.

Test ya da kalibrasyon grubu kimliği yalnız (a) değer taşımayan bir anahtar ya da liste öğesi olarak veya (b) değeri yalnız bölme etiketi, bant ya da sayım olan grup haritalarında bulunabilir. Bu haritalar yalnız `group_splits`, `group_band` ve `points_per_group`'tur. Denetçi bunu dosya başına yapısal olarak doğrular (D5e). Ölçütü sağlamayan K4 dosyası FAIL'dir; dosya X'e alınır ve kart yeniden gate'ten geçer.

### 3a. Dosya sınıflandırma tablosu

Kaynak listeleri:
- `release_sha256_ieee14_v2.json`, 847 dosya [S];
- `release_sha256_ieee39_v1.json`, 1.092 dosya [S];
- git, commit `<C>`.

Bölme haritaları sistem başına ayrıdır (D0):
- IEEE14: `runs/full_v1/split_assignment.json` (`d7838a87…`; tam değer `on_kayit/analiz_kumesi_kilidi_ieee14.json` ve `VERI_KARTI_IEEE14.md` §4.1'den) ve `on_kayit/split_assignment_ext.json` (`a3b6fd0d…`);
- IEEE39: `on_kayit/split_assignment_ieee39.json` (`6c414cea…`) ve `on_kayit/split_assignment_ieee39_ext.json` (`0b7340f8…`).
- Her sistemde 72 eğitim, 18 doğrulama, 12 kalibrasyon ve 18 test grubu vardır. Test grupları iki sistemde farklıdır [S].

**IEEE14 release'i (847 dosya)**

| Desen | Sayı | Sınıf | Satır birimi ve kimlik |
|---|---|---|---|
| `runs/static_a_0411896d/records_g<N>.npz` | 120 | G | dosya adından grup |
| `runs/static_b_0411896d/records_g<N>.npz` | 120 | G | aynı |
| `runs/static_b_0411896d/attack_log_g<N>.jsonl` | 120 | G | aynı |
| `runs/ieee14_graph_v1/graph_records_sa_g<N>.npz` | 120 | G | aynı |
| `runs/ieee14_graph_v1/graph_records_sb_g<N>.npz` | 120 | G | aynı |
| `runs/ieee14_localization_v1/labels_loc_sa_g<N>.npz` | 120 | G | aynı |
| `runs/ieee14_localization_v1/labels_loc_sb_g<N>.npz` | 120 | G | aynı |
| `runs/static_a_0411896d/features_primary.npz`, `runs/static_b_0411896d/features_primary.npz` | 2 | X | kimliksiz, test içerir |
| `runs/static_a_0411896d/t13b_repro_records.npz`, `runs/static_b_0411896d/t13b_repro_records.npz` | 2 | X | yeniden üretim sınaması |
| `runs/static_b_0411896d/attack_log.jsonl` | 1 | X | birleşik günlük; aynı içerik grup başına `attack_log_g<N>.jsonl`'dedir |
| `runs/ieee14_join_v1/join_table.npz` | 1 | X | test göstergeleri içerir |
| `runs/ieee14_strata_v1/strata_ids.npz` | 1 | X | test kimlik listeleri içerir |
| **Toplam** | **847** | | |

**IEEE39 release'i (1.092 dosya)**

| Desen | Sayı | Sınıf | Satır birimi ve kimlik |
|---|---|---|---|
| `runs/ieee39_static_a_88d748d4/records_g<N>.npz` | 120 | G | dosya adından grup |
| `runs/ieee39_static_b_88d748d4/records_g<N>.npz` | 120 | G | aynı |
| `runs/ieee39_static_b_88d748d4/attack_log_g<N>.jsonl` | 120 | G | aynı |
| `runs/ieee39_graph_v1_88d748d4/graph_records_sa_g<N>.npz` | 120 | G | aynı |
| `runs/ieee39_graph_v1_88d748d4/graph_records_sb_g<N>.npz` | 120 | G | aynı |
| `runs/ieee39_localization_v1/labels_loc_sa_g<N>.npz` | 120 | G | aynı |
| `runs/ieee39_localization_v1/labels_loc_sb_g<N>.npz` | 120 | G | aynı |
| `runs/ieee39_full_v1/labels.json`, `runs/ieee39_full_v1_ext_297bb456/labels.json` | 2 | K2 | üst düzey sözlük; anahtar op_id, grup `^g(\d+)_` |
| `runs/ieee39_full_v1/points.json`, `runs/ieee39_full_v1_ext_297bb456/points.json` | 2 | K2 | `points[]` öğesi; grup `op_id` alanından `^g(\d+)_`; öğede ayrıca `group_id`, `split` ve (çapa dışında) `parent_id` vardır |
| `runs/ieee39_full_v1/s4_cct.jsonl`, `runs/ieee39_full_v1_ext_297bb456/s4_cct.jsonl` | 2 | K2 | JSONL satırı; grup `key` alanından `^g(\d+)_`; `key` IEEE39'da `<op_id>\|<κ>`, IEEE14'te yalnız op_id |
| `runs/ieee39_full_v1/split_assignment.json`, `runs/ieee39_full_v1_ext_297bb456/split_assignment.json` | 2 | K2b | dizi öğesi, `group_id` |
| `runs/ieee39_graph_v1_88d748d4/graph_static.npz` | 1 | K4 | sistem sabitleri |
| `runs/ieee39_graph_v1_88d748d4/channel_map.json` | 1 | K4 | kanal eşlemesi |
| `runs/ieee39_graph_v1_88d748d4/graph_schema_1.0.json` | 1 | K4 | şema |
| `runs/ieee39_graph_v1_88d748d4/norm_train.json` | 1 | K4 | yalnız eğitim istatistiği |
| `runs/ieee39_localization_v1/schema.json` | 1 | K4 | şema |
| `runs/ieee39_static_a_88d748d4/constants.json`, `runs/ieee39_static_b_88d748d4/constants.json` | 2 | K4 | sabitler; grup haritaları (`group_splits`, `group_band`, `points_per_group`) K4 (b) kapsamında |
| `runs/ieee39_static_a_1e2ab319/**` (120 grup + 11 diğer) | 131 | X | geçersiz kılınmış klasör [K, A-D5] |
| Grup başına olmayan diğer bütün dosyalar | 106 | X | raporlar, denetimler, günlükler, kilitler, onay ekleri, `features_primary`, birleşik `attack_log`, `records_index`, `join_table`, `strata_ids`, L-val, birleşik rapor, `t14`, ham dinamik dosyalar |
| **Toplam** | **1.092** | | |

**Git, commit `<C>` (yalnız adı geçenler; geri kalan her şey X)**

| Yol | Sınıf | Satır birimi ve kimlik |
|---|---|---|
| `runs/full_v1/labels.json`, `runs/full_v1_ext_1342feda/labels.json` | K2 | IEEE39 ile aynı |
| `runs/full_v1/points.json`, `runs/full_v1_ext_1342feda/points.json` | K2 | IEEE39 ile aynı |
| `runs/full_v1/s4_cct.jsonl`, `runs/full_v1_ext_1342feda/s4_cct.jsonl` | K2 | IEEE39 ile aynı |
| `runs/full_v1/split_assignment.json`, `runs/full_v1_ext_1342feda/split_assignment.json` | K2b | `group_id` |
| `runs/ieee14_graph_v1/graph_static.npz`, `channel_map.json`, `graph_schema_1.0.json`, `norm_train.json` | K4 | |
| `runs/ieee14_localization_v1/schema.json` | K4 | |
| `runs/static_a_0411896d/constants.json`, `runs/static_b_0411896d/constants.json` | K4 | |
| `feature_schema.json`, `feature_schema_1.3.0.json`, `feature_schema_ieee39.json`, `feature_schema_ieee39_1.3.0.json` | K4 | şema |

IEEE39 K4 ve şema dosyaları yalnız IEEE39 arşivlerine, IEEE14 olanlar yalnız IEEE14 arşivlerine girer.

### 3b. Süzme ve karartma kuralları

- **K2 süzme.** Ebeveyn sırayla dolaşılır. Grubu eğitim ya da doğrulamada olan satırlar `.egitim_dogrulama` türevine, kalibrasyondaki satırlar `.kalibrasyon` türevine yazılır. Test satırları atlanır.
  - Sözlükte anahtar sırası korunur.
  - Ölçüldü [S, kart gate'i tur 2]: `points.json` üst düzeyinde yalnız `points` vardır; `labels.json` anahtarlarının hepsi op_id'dir (`^g(\d+)_`). Başka bir üst düzey alan çıkarsa dosya X'e alınır ve kart yeniden gate'ten geçer (fail-closed).
  - Serileştirme: JSONL'de ham satır baytı korunur. JSON'da `json.dumps(ensure_ascii=False, indent=1)` kullanılır ve anahtar sırası korunur.
- **K2b karartma.**
  - `.egitim_dogrulama` türevi bütün grupları taşır. Eğitim ve doğrulama gruplarında öğe aynen kalır. Kalibrasyon ve test gruplarında yalnız `group_id`, `band` ve `split` kalır.
  - `.kalibrasyon` türevi aynıdır, ama kalibrasyon grupları da aynen kalır.
- **Hijyen [K].**
  - Test satırlarına yalnız kimlik alanını ayrıştırıp atlamak için dokunulur.
  - Günlük, konsol, rapor ve manifestte test için yalnız sayım, kimlik ve SHA yazılır; değer asla yazılmaz.
  - Kalibrasyon satırları yalnız kalibrasyon türevine bayt düzeyinde taşınır; kalibrasyon için istatistik hesaplanmaz.
  - Erişimler depoda `runs/drive_paket_v1/access_log.jsonl` dosyasına yazılır. Kayıt alanları: yol, rol (`copy`, `filter`, `structural-check`, `hash`), bölme ve SHA.

## 4. Doğrulama

Betikler `generator/` altında git'te izlenir:
- `drive_paket.py`: üretici; süzme, karartma, kopyalama, arşivleme, manifest ve SHA256SUMS.
- `audit_drive_paket.py`: bağımsız denetçi. Ayrı bir Claude çalışanı yazar; üretici kodunu okumaz, yalnız bu kartı kullanır.
- `selftest_audit_drive_paket.py`: denetçinin öz sınaması.

Denetçinin sınadıkları:

- **D0 girdi bütünlüğü.**
  - Dört bölme dosyasının SHA'sı §3a'daki değerlerle eşleşir. Tam değerler kilit dosyalarından ve `verify_locks.py` FROZEN listesinden alınır.
  - Release dosyalarının SHA'ları diskte yeniden hesaplanır ve listeyle eşleşir (rol `hash`).
  - Git ağacı, paket kapsamındaki yollarda temizdir; `<C>` manifeste yazılır.
  - Git kaynaklı her dosyanın SHA-256'sı `git show <C>:<yol>` içeriğinden hesaplanır.
- **D1 kapsam.**
  - Her kaynak dosya tabloya göre sınıflanır; tablo toplamları 847 ve 1.092'dir.
  - Her dosya sınıfının yerindedir.
  - X sınıfı hiçbir ekip arşivinde yoktur.
  - Ekip arşivlerinde tablodan türemeyen dosya yoktur.
- **D2 bayt eşitliği.** G ve K4 kopyaları kaynağıyla bayt eşittir. Kaynak release ise release listesindeki SHA, git ise `<C>` içeriği esas alınır.
- **D3 süzme doğruluğu.**
  - Sözlük öğesi (anahtar, değer) çiftidir; anahtar, değer ve sıra eşit olmalıdır.
  - Her K2 ebeveyni için, ebeveynin eğitim + doğrulama satırlarının sıralı alt dizisi `.egitim_dogrulama` türevine eşittir; kalibrasyon satırlarınınki `.kalibrasyon` türevine eşittir.
  - Eşitlik birimleri: JSONL'de ham satır baytı; JSON'da öğe başına `json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',':'))`.
  - Test satırı sayısı = |ebeveyn| − |iki türev|.
  - K2b türevleri §3b'ye birebir uyar.
- **D4 sayım tutarlılığı.**
  - Her türevin ve G kümesinin satır ya da dosya sayıları beklenen değerlerle tutar.
  - G dosyaları: eğitim + doğrulama 90 grup × 7 desen = 630, kalibrasyon 12 × 7 = 84 (sistem başına).
  - Dinamik K2 dosyaları için bağımsız beklenen sayılar [S, kart gate'i tur 2]: koşu başına `points` 1.800 (30 × 60), `labels` 1.550 (25 × 60 = 1.500 G = 1 noktası + 50 N-1 noktası), IEEE14 `s4_cct` 1.550 (anahtar kümesi `labels` ile aynı), IEEE39 `s4_cct` 4.641 (ana) ve 4.637 (ek). Bölme başına: `points` = 30 × grup sayısı; `labels` G = 1 kısmı = 25 × grup sayısı; N-1 kısmı `s4_plan.json` `n1_split` alanından (yalnız sayım). Toplamlar veri kartlarıyla tutar: sistem başına 3.600 nokta ve 3.100 DSA anahtarı. IEEE39 `s4_cct` op_id kümesi `labels` anahtar kümesine eşittir.
- **D5 sızıntı yok.** Sistem başına ayrı harita kullanılır.
  - (a) Ekip arşivlerinde grup başına dosya adlarında test grubu yoktur. `*_egitim_dogrulama.zip` içinde kalibrasyon grubu da yoktur.
  - (b) Satır taşıyan her türevde bütün kimlik alanları beklenen bölmelerdedir. İncelenen alanlar: anahtar, `key`, `op_id`, `parent_id` ve `group_id`. Ayrıca `group_id` = `op_id`'den çıkan grup; `split` = bölme haritası; `parent_id` aynı gruptadır; `labels.json` değerlerindeki `group_id` ve `split` anahtarla tutarlıdır.
  - (c) Bütün metin dosyalarında ve npz dizgi dizilerinde `g<N>_` ve `"group_id": N` belirteçleri taranır. Test grubu belirteci yalnız K2b türevlerinde (yalnız `group_id`/`band`/`split` taşıyan öğelerde) ve K4 dosyalarında değer taşımayan konumda bulunabilir. `*_egitim_dogrulama.zip` için aynı kısıt kalibrasyon belirteçlerine de uygulanır.
  - (d) X dosyaları ve `features_primary.npz` ekip arşivlerinde yoktur.
  - (e) K4 yapısal denetimi, dosya başına izin listesiyle:
    - `constants.json`: üst düzey anahtar sayısı IEEE14'te 50, IEEE39'da 56'dır [S, kart gate'i tur 3]; denetçi anahtar listesini kaynaktan (IEEE14 commit `<C>`, IEEE39 release) bir kez rapora yazar. Anahtarları yalnız grup kimliği (0–119) olan sözlükler yalnız `group_splits`, `group_band` ve `points_per_group` olabilir.
    - `norm_train.json`: `groups` ⊂ eğitim; `scope` değeri `S-a train only` ile başlar.
    - `channel_map.json`, şemalar ve feature_schema dosyalarında grup alanı ya da belirteci yoktur.
    - `graph_static.npz` tam olarak şu 10 diziyi taşır: `edge_attr`, `edge_attr_names`, `edge_index`, `gen_bus`, `line_idx`, `node_attr`, `node_attr_names`, `ref_bus`, `zi_buses`, `zi_channels`.
    - Başka bir yol ya da dizi FAIL'dir.
- **D6 arşiv biçimi.**
  - Zip içindeki yollar göreli ve benzersizdir ve arşiv kökü önekiyle başlar.
  - Hiçbir türev kilitli bir yolla aynı adı taşımaz.
  - `manifest.json`, SHA256SUMS ve arşiv içerikleri birebir eşleşir. İki `SHA256SUMS.txt` vardır: `veri/` altındaki dört ekip zip'ini ve `KISITLI_tam_veri/` altındaki beş zip'i listeler (§8.5 D8d).
  - Kısıtlı klasördeki release zip'lerinin SHA'ları veri kartı §7 ile eşittir.
- **D7 öz sınama.** Sentetik mini pakette aşağıdaki bozulmaların her biri FAIL, temiz durum PASS vermelidir:
  1. eksik dosya;
  2. tabloda olmayan dosya;
  3. yanlış SHA;
  4. test grubu dosyasının ekip arşivine konması;
  5. kalibrasyon grubu dosyasının eğitim + doğrulama arşivine konması;
  6. K2 türevinde test satırı;
  7. `key` alanında ya da iç içe alanda test kimliği;
  8. K4 dosyasında kimliksiz, test grubu başına değer listesi;
  9. IEEE14 haritasıyla IEEE39 denetimi;
  10. satır sırası değişimi;
  11. yinelenen satır;
  12. süzülmüş parçada değer değişikliği;
  13. eksik satır;
  14. K2b'de test grubunda `alpha` kalması;
  15. türev adının kilitli bir yolla çakışması.
- **Hata çıktısı.** Test satırları için yalnız kimlik, konum ve sayım yazılır.

**Kod sınaması.** Sentetik veriyle ve gerçek eğitim gruplarından küçük bir altkümeyle yapılır. Altküme sistem başına 2 eğitim grubu ve bunlara ait K2 satırlarıdır. Kod sınamasında test ve kalibrasyon satırlarına yalnız süzme ayrıştırması için dokunulur.

## 5. Belgeler

- **Kaynaklar:** veri kartları v1.2, `TEKNIK_RAPOR.md` (19 Kasım düzeltmeleriyle; `TEKNIK_RAPOR.pdf` bayat olduğu için ekip belgelerine girmez; depo arşivinde ham anlık görüntünün parçasıdır ve md ile eşleşmez [A]; `KISITLI_OKU_BENI.md` bunu söyler), `README.md` ve `on_kayit/` tanımları.
- **İnsan belgeleri:** anlatı; kısa tablolar; kavramlar önce sezgisel olarak anlatılır, sonra tanımı verilir.
- **Ajan belgeleri:** sabit başlıklar; alan adları kod biçiminde; yasak alan listesi; kurallar madde madde; her iddia kanıt etiketli ve kaynak yollu.
- **Söylenmesi gerekenler:**
  - Ayrım erişim denetimi değildir.
  - Paket ekip içidir ve yeniden dağıtılmaz; lisans seçilmemiştir.
  - `features_primary` yerine `records_g<N>.npz` kullanılır: aynı satırlar bütün alanlarıyla ve kimlikli olarak oradadır; graf dosyaları bunların bir alt kümesini taşır. `records_g<N>.npz` dışa aktarılmayan kayıtları da (S-b 129.600'e karşı dışa aktarılan 115.262 ya da 116.800) ve kâhin/etiket alanlarını da taşır; girdi için `feasible = 1 ∧ se_code = ok` süzgeci ve izin listesi uygulanır.
  - Kalibrasyonun rolü.
  - Test kuralı.
  - Bilinen sınırlar (veri kartı §5.3).
  - Model sonucu iddia edilmez. M1-a yalnız ön sonuçtur; M1-b koşulmamıştır.
- **PDF üretimi:** pandoc + xelatex.
- **Olgu denetimi:** belge gate'i her sayı için kaynak eşlemesi yapar (Z1-d A5-3 olgu denetimi gibi).

## 6. Sıra ve kapılar

1. Bu kartın gate'i (Opus). Ardından kullanıcı isteği ve kararları DURUM'a yazılır.
2. `verify_locks.py`, `generator/verify_locks39.py --require sb`, `generator/verify_lock_graph.py --require ieee14,ieee39` ve `generator/verify_lock_z1.py --package all` koşulur; sonuçlar DURUM'a yazılır.
3. Kod (Claude çalışanı) ve bağımsız denetçi (ayrı Claude çalışanı); ardından kod sınaması ve kod gate'i. `ajan/ornek_yukleme.py` da kod gate'ine girer.
4. Belgeler (taslak Claude çalışanından, düzenleme kök ajandan); ardından belge gate'i ve olgu denetimi.
5. Paket üretimi: üretimden önce doğrulayıcılar, sonra release zip'lerinin indirilmesi, üretim, denetçi koşusu, üretimden sonra doğrulayıcılar. Ardından `ornek_yukleme.py` eğitim + doğrulama arşivinde koşulur.
6. Paket gate'i.
7. DURUM ve commit: betikler, kart, erişim günlüğü ve rapor. Arşivler git'e girmez. Commit'ten sonra doğrulayıcılar yeniden koşulur.
8. Kullanıcı gate raporunu ve manifest özetini görür, [K] teyit verir ve Drive'a yükler. Push ayrıca onaya bağlıdır.

## 7. Açık kararlar

- **[A-D6] kapandı (gate tur 2):** ekip arşivlerindeki hiçbir dosya test etiket sınıfı sayımı taşımaz.
- Açık karar kalmadı.

## 8. Ek v0.4: kısıtlı klasörün tamamlanması

**Karar [K, 23 Kasım 2026].** Kısıtlı klasör, elimizdeki bütün veri ve kayıtları taşır. Ekip arşivleri (`veri/`) ve onların kuralları (§3–§4) değişmez.

**8.1 Envanter [S].** Kök ajan, git'te izlenmeyen dosyaları release listeleriyle karşılaştırdı. Yalnız yol ve boyuta bakıldı, içerik okunmadı; betik `scratchpad/yerel.py`. Sonuç:
- Release kapsamındaki git dışı dosya: 1.939.
- Ne git'te ne release'te olan dosya: 1.903 dosya, yaklaşık 4,06 GB. Bunların çoğu `data_release/` altındaki zip kopyaları ve geçici sınama klasörleridir.
- `git archive` ile commit `<C>`'nin boyutu yaklaşık 45 MB'tır.

**8.2 Yeni arşivler (kısıtlı klasör).**

| Arşiv | Kök | İçerik | Doğrulama |
|---|---|---|---|
| `depo_tam_<C8>.zip` (`<C8>` = commit'in ilk 8 hanesi) | `depo_tam/` | `git -c safe.directory=* archive --format=zip --prefix=depo_tam/ <C>` çıktısı, değiştirilmeden | D8a: girdi listesi `git ls-tree -r --name-only <C>` ile eşittir; her girdi `git show <C>:<yol>` ile bayt eşittir |
| `yerel_ekler.zip` | `yerel_ekler/` | §8.3'teki **Y** sınıfı dosyaların bayt eşit kopyaları; depo göreli yollar korunur; ZIP_DEFLATED, sabit tarih, sıralı | D8b: girdi kümesi §8.3 Y desenlerinin diskteki eşleşmelerine eşittir; her girdi diskteki dosyayla bayt eşittir; SHA'lar manifestte |

**8.3 Yalnız yerel dosyaların sınıflandırması (fail-closed).** Kapsam: commit `<C>`'de izlenmeyen ve release listelerinde olmayan, depo kökü altındaki her dosya. `git status --ignored --porcelain -uall` ile bulunur; `.git/` hariç. Tabloda olmayan bir dosya bulunursa üretici durur.

| Desen | Sınıf | Gerekçe |
|---|---|---|
| `runs/*.log`, `runs/*_konsol.log` (yalnız `runs/` kökündeki günlükler) | Y | Koşu konsol ve adım günlükleri |
| `runs/labelval39_dry_K*.json` | Y | L-val kuru koşu çıktıları |
| `runs/ieee14_baseline_v1/oof_t*.npz` | Y | A6 taban çerçevesi, yalnız eğitim OOF skorları |
| `runs/ieee39_baseline_v1/**` (git'te izlenmeyenler) | Y | A6 IEEE39 koşu klasörü (OOF skorları, günlükler, denemeler) |
| `data_release/ieee14_v2.zip`, `data_release/ieee39_v1_core.zip`, `data_release/ieee39_v1_static_b.zip` | XR | Kısıtlı klasördeki release zip'lerinin yerel kopyaları. Üretici bunları indirme yerine kaynak olarak kullanabilir; SHA veri kartı §7 ile eşit olmalıdır (D8c) |
| `data_release/ieee14_static_v1.zip`, `data_release/ieee14_static_v1.zip.sha256` | XS | Silinmiş eski release (537,9 MB). İçeriği `ieee14_v2.zip`'te aynı SHA'larla vardır (`VERI_KARTI_IEEE14.md` §7); pakete girmez |
| `runs/*_smoke_*/**`, `runs/*codetest*/**`, `runs/m1b_dry_*/**`, `runs/m1b_codetest/**`, `runs/ieee39_graph_v1_88d748d4_g6/**`, `runs/gate_betikleri/**` | Y | [K, A-D7 "Hepsi girsin"] Geçici sınama, smoke, kuru koşu ve gate betiği çıktıları. Bir kısmına dondurulmuş belgeler ve kilitler SHA ile atıf yapar (ör. `runs/graph_codetest_ca53d953/report.json`, `VERI_KARTI_IEEE14.md` §3.2 G-T3 kanıtı) |
| `runs/drive_paket_v1/**` | XS | Bu paketin üretim çıktıları; üretim sırasında değişir; izlenen kısmı commit `<C>`'de ve depo arşivindedir |

- XR ve XS dosyaları `yerel_ekler.zip`'e girmez. Manifest bunları sayı ve gerekçeyle listeler (yol ve SHA; değer yok).
- **Desen anlamı.** `*` bir yol parçası içinde eşleşir, `/` geçmez; `**` her derinlikte eşleşir. Sınıflar ayrıktır (aynı sınıf içindeki desenler örtüşebilir); bir dosya birden çok sınıfa uyarsa üretici durur. Liste `git -c safe.directory=* status --ignored --porcelain -z -uall` ile alınır (yalnız `!!` ve `??`, `.git/` hariç, dizinler hariç).
- **Beklenen sayılar [S, kart gate'i tur 4, v0.4.1 sınıflamasıyla]:** yalnız yerel 1.903 dosya (≈ 4,06 GB): Y 1.784 (89 + 1.695 geçici sınama dosyası), XS 116 (`runs/drive_paket_v1/**` 114 + eski zip ve `.sha256` 2), XR 3; `runs/drive_paket_v1/**` sayısı üretim sırasında artar. Üretim anındaki gerçek sayılar ve fark rapora ve manifeste yazılır.
- **Üretim sırasında Y desenine uyan dosya yaratılmaz.** Üretici ve denetçi günlükleri yalnız `runs/drive_paket_v1/` altına yazılır (XS); `runs/` kökünde `*.log` yazılmaz.
- **A6 çıktıları** (`runs/ieee14_baseline_v1/oof_t*.npz`, `runs/ieee39_baseline_v1/**`) [E], yalnız eğitim OOF skorlarıdır (`docs/DURUM.md` B8/B9). 17 Kasım kararıyla release dışında bırakılmışlardı; v0.4 kararıyla yalnız kısıtlı klasöre girerler. `KISITLI_OKU_BENI.md` bunu yazar.
- Kısıtlı klasör test ve kalibrasyon verisi taşır; bu nedenle Y sınıfında hijyen süzmesi yapılmaz. Dosyalar açılıp ayrıştırılmaz, yalnız kopyalanır ve hash'lenir.

**8.4 Üretim.** Paket yeni bir dizine baştan üretilir: önce `--kisitli`, sonra `--build`, sonra belgeler, sonra tam kip denetimi.
- Önceki paket dizini `E:\1001 projesi 2026\drive_paketi_v1_onceki\` adına taşınır. Silinmesi, kullanıcının yükleme teyidinden sonra yapılır; silmeden önce eski PDF'lerin SHA'ları rapora yazılır. Eski paket Drive'a yüklendiyse belgeler değiştirme talimatını verir.
- Release zip'leri `data_release/` kopyalarından alınır (D8c). SHA uyuşmazsa GitHub'dan indirilir.
- Ekip arşivleri (`veri/`) bayt eşit yeniden üretilmelidir. Belirlenimcilik kanıtıdır: SHA'lar `415d7958…`, `3701f3ce…`, `a5d043f3…`, `6b9eeb3e…` ile aynı olmalıdır. Farklıysa durulur.

**8.5 Denetim eki.** Denetçiye şu maddeler eklenir:
- **D8a:** §8.2'deki depo arşivi denetimi. Arşiv `git -c safe.directory=* -c core.autocrlf=false archive --format=zip --prefix=depo_tam/ <C>` ile üretilir. Karşılaştırmada dizin girdileri hariç tutulur, `depo_tam/` öneki çıkarılır. `<C>`'deki `.gitattributes` içeriğinin `* -text` olduğu denetlenir.
- **D8b:** yerel ekler arşivi denetimi. Y kümesi denetçinin kendi §8.3 sınıflandırmasıyla kurulur ve üreticinin manifestindeki Y listesiyle karşılaştırılır.
- **D8c:** XR kopyalarının SHA'ları veri kartı §7 ile eşittir.
- **D8d:** kısıtlı klasör izin listesi: `KISITLI_OKU_BENI.md`, üç release zip'i, `depo_tam_<C8>.zip`, `yerel_ekler.zip`, `SHA256SUMS.txt`. `SHA256SUMS.txt` beş zip'i listeler.
- **D8e:** manifest bu beş zip'in SHA'larını taşır.
- **Manifest şeması (kod gate'i tur 3 notu, v0.4.2).** Kısıtlı klasör bilgisi manifestin üst düzey `kisitli_zip_sha256` (zip adı → SHA) ve `kisitli` alanlarındadır. `kisitli.yerel.y[]`, `kisitli.yerel.xr[]` ve `kisitli.yerel.xs[]` öğeleri `{yol, sha256, …}` taşır; `y` öğelerinde ayrıca `boyut` ve `desen` vardır. Çalışan günlük gibi üretim sırasında değişen XS dosyalarında `sha256` null olabilir; böyle bir dosya çıkarsa son SHA'sı paket gate raporuna yazılır. Denetçi Y listesini yalnız `kisitli.yerel.y[]` alanından okur; alan yoksa FAIL.
- **D5c istisnası (v0.4.2).** Paket metni taraması manifestteki `kisitli.yerel.{y,xr,xs}[]` öğelerinin `yol` ve `desen` alanlarını atlar. Bu yollar kısıtlı klasördeki dosya adlarıdır ve test grubu belirteci taşıyabilir (ör. `…_g23_audit.log`). Manifestin geri kalanı taranmaya devam eder.

Öz sınamaya eklenecek durumlar:
- depo arşivinde eksik girdi;
- depo arşivinde bozuk girdi;
- yerel eklerde fazla dosya;
- yerel eklerde eksik dosya;
- tabloda olmayan yerel dosya;
- `*` işaretinin `/` geçtiği yanlış uygulama (`runs/drive_paket_v1/codetest/…` hem Y hem XS'e düşer);
- kısıtlı klasörde fazla zip.

**8.6 Belgeler.** `00_OKU_BENI`, `04_KULLANIM_VE_HIJYEN`, `ajan/AJAN_REHBERI.md` ve `KISITLI_OKU_BENI.md` iki yeni arşivi anlatır. "IEEE14 dinamik dosyaları burada yoktur" ifadesi kaldırılır. `KISITLI_OKU_BENI.md` ayrıca `kaynaklar/` üçüncü taraf belgelerinin yalnız proje içi kullanım için olduğunu ve yeniden dağıtılmadığını; release listeleri, `<C>` ağacı ve Y kümesinin yol kümelerinin ayrık olduğunu ve önekler çıkarılınca tek bir çalışma ağacında birleştirilebileceğini söyler. Yeni metin belge kontrolünden ve paket gate'inden geçer.

**8.7 Sıra.**
1. Kart gate'i.
2. A-D7 ve kapsam kararlarının DURUM kaydı.
3. Dört doğrulayıcı.
4. Üretici değişikliği (Claude çalışanı) ile D8 denetçisi ve öz sınaması (ayrı Claude çalışanı; yalnız karttan, üretici kodunu okumadan).
5. Kod sınaması: sentetik mini depo ve gerçek depo üzerinde `depo_tam` ile Y kümesi.
6. Kod gate'i.
7. §8.6 belgeleri ve belge kontrolü.
8. §8.4 üretimi.
9. Tam kip denetimi (D0–D6 ve D8a–D8e).
10. Paket gate'i.
11. DURUM, commit ve doğrulayıcılar.
12. Kullanıcının [K] teyidi ve yükleme; ardından eski dizinin silinmesi.
