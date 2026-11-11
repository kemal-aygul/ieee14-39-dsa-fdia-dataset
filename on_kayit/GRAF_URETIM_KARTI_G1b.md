# Graf eki üretim kartı (G1b): IEEE14 (G2) ve IEEE39 (G3)

**Durum:** dondurulmuş, 11 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK (B1–B7, hepsi yalnız yürütme), tur 2 PASS. Gate'li taslak `plan_taslak/GRAF_URETIM_KARTI_G1b.md` (v2.1, SHA `20a96a427235a0dda79cff9a7f179eb7c30eecffc2d58851c2c55c8117d85970`); bu dosya taslaktan yalnız bu durum satırıyla ayrılır. Dondurulmuş SHA DURUM'dadır.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Amaç ve kapsam

- **Ne yapılır:** IEEE14 ve IEEE39 statik kayıtlarından türetilmiş graf (GNN) gösterimi üretilir, bağımsız olarak denetlenir ve `_ek_G` kilit ekiyle kilitlenir.
- **Dayanak:** `plan_taslak/GRAF_VERI_EKI_PLANI.md` v0.3.1, SHA `f6670abb9b4531c4545537902986eff899c9899cbb99c3584a0f36948f04df93`.
  - G0 plan gate'i: tur 2 PASS.
  - G1 kod gate'i: tur 2 PASS.
  - G1-L kod gate'i (kilit araçları `write_lock_graph.py` `8da0446f…`, `verify_lock_graph.py` `abe386ba…`): tur 2 PASS [S, DURUM 11 Kasım 2026 G1-L girdisi; yazıcı sınaması 43/43; `verify_lock_graph.py --selftest` bütün beklentiler; commit `ad40d9a`].
- **Ne yapılmaz:**
  - TDS harcanmaz.
  - Kaynak kayıtlar, kilitler, tanımlar, eşikler ve bölmeler değişmez (AGENTS kural 2).
  - Veri yayımı kapsam dışıdır; G4'te ayrıca sorulur (kural 6).
- **Onay:** kullanıcı 11 Kasım'da "onaylıyorum" dedi [K] (graf ekine başlama). G-A1…G-A7 kararları "Hepsi öneriyle uygun" [K]. Plan §5'e göre bu koşu TDS harcamadığı için ayrı TDS onayı gerekmez; plan ve kart gate'i gerekir.

## 2. Kararlar [K, 11 Kasım 2026]

| Karar | Uygulama |
|---|---|
| G-A1 | Yönlü kenar (F→T). Yükleyici ters kenara yön bayrağı ekler. |
| G-A2 | N-1 kesik hat: `edge_active` = 0. Kanalın z, σ, maske ve r_N değeri kaynakla aynı kalır. |
| G-A3 | Graf dosyasında ham değer saklanır. `norm_train.json` yalnız S-a eğitim bölmesinden, kanal türü başına hesaplanır (mask = 1, sonlu değer, ZI hariç). |
| G-A4 | Satır kümesi `features_primary` ile aynıdır: S-a `se_code = ok`; S-b `feasible = 1 ∧ se_code = ok`. |
| G-A5 | GNN kolu yalnız M2/M-39 ön kaydıyla geçerlidir; aksi hâlde sonuç [E] sayılır. |
| G-A6 | Kanonik x̂ (S8 §2 madde 1) + `t16_wrap` θ dilimine uygulanır; IEEE14'e de uygulanır. |
| G-A7 | NaN aynen saklanır. Doldurma yalnız yükleyicide yapılır. ZI kanalları ölçeklemeye girmez. |
| Diğer | Graf düzeyinde `J` ve `iters` taşınır. `se_code` taşınmaz. |

## 3. Sabitlenen girdiler [S]

**Kod** (commit `ad40d9a`):

| Dosya | SHA-256 |
|---|---|
| `generator/export_graph.py` | `ca53d953002fdbeabf35938494971643a8b5dcf12d0adcf30c5ddefc36bf7bcc` |
| `generator/pyg_loader.py` | `207c03b8783940dfe7309a21ba02f1bdc5c256754ab38599529e790467979f9e` |
| `generator/code_test_graph.py` | `57621e28569e2546dacf53ffc10ecf002043e4e38380f58d86fef01f7785ec3d` |
| `generator/audit_graph.py` | `9f2c83fe9c41d9a80cfcda83847a2445edb0e5bbe0716ffb203de9b19ca89b32` |
| `generator/selftest_audit_graph.py` | `33b9e9fbe840c7072229c5758b2467cd0d3d3c67c56adb51f030d4cd60bc3209` |
| `generator/write_lock_graph.py` | `8da0446f50c36bfad7999db1eee2e6280b2d0d408dc7acb3e17e0bfb51455e27` |
| `generator/verify_lock_graph.py` | `abe386baa695dc117cd44e3fb5333ee44e825936dcb408616a4b51752caab498` |
| `generator/static39.py` (G-A6 başvurusu) | `35955a4609ef190648c152a3a59050918d5c58c8ba474bf35ce713dc1fd8d254` |
| `verify_locks.py` | `5bf06816b7249cf2a53c6587a061ce8beaf13ded95d1b541ad7dee65db6c6184` |
| `generator/verify_locks39.py` | `86f76443f85f91f0878ab9816dd957e7b8558ef26a8cb05c8ffd183d982e6dc9` |

**Kanıt:**
- Kod sınaması: `runs/graph_codetest_ca53d953/report.json`, SHA `5d25f45a151a9d8681fd597b716dedd68a7d937e691061979d8c55d2d595f1b2` (`all_pass`, 19 denetim; yalnız eğitim grupları ve sentetik veri).
- Yazıcı sınaması: `runs/gate_betikleri/test_write_lock_graph.py`, SHA `784a3dd21ea50080dea0755a51dc68dc2e3e02d2a602513ba13b13b93b633093` (43/43).

**Şemalar:**
- `feature_schema_1.3.0.json`: `b6cc2516a744b70edee18aa467c814291b793a244690ecc3061c88b6af325c5e`
- `feature_schema_ieee39_1.3.0.json`: `a0c2fe83c0293960b15a719a28ed51943cb94431e2095dd929ca4ff6c425c7fb`

**Kaynak kilitler:**

| Kilit | SHA-256 |
|---|---|
| `on_kayit/analiz_kumesi_kilidi_ieee14.json` | `e9f2826625a7233d9403f0666a7ec654088cc34947628d66b7227e2f57fc6cf7` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json` | `487ddb24149c45c00d0469e18ddeea821714486126407d58601f216143eb38fd` |
| `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json` | `8e7eff67044cfad3b7708b9c79efc009d7699f5676424487d23c2e47f047ab94` |
| `on_kayit/analiz_kumesi_kilidi_ieee39.json` | `84c31cbf870459cbbd98fd46fc63b1bc1a2d08f28837e1a92cc6fad361896b37` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json` | `a4c1f48324b36f3f63266fbc9dfd045c78ca0da3b61479f966ca28e4172468b3` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json` | `ecfa92825dac4330b18c5c84841a2adfa83cd2ecef841d4e9ea9ac103feea269` |

**Kaynak klasörler:**
- IEEE14: `runs/static_a_0411896d`, `runs/static_b_0411896d`; constants `ccb363d758f74175b7df9cce1a7e9b3edd955725332a4ed0933d08e14ab5aac9`; sürüm8 `0411896d`. S-a'daki constants kopyası `ek_Sa`'da kilitli değildir; ama `ek_Sb`'de kilitli S-b kopyasıyla bayt eşittir [S, kart gate'inde ölçüldü] (dönüştürücü ayrıca 21 ayrıştırılmış anahtarın eşitliğini ister).
- IEEE39: `runs/ieee39_static_a_88d748d4`, `runs/ieee39_static_b_88d748d4`; constants `3f81da848b46c3285cb1880c6072f88aac2a298f3e2c035a153838d7fe59bb43`; sürüm8 `88d748d4`.
- **Koşu yeri:** E: deposu (`E:\1001 projesi 2026\ieee14-39-dsa-fdia-dataset`).
  - IEEE39: E:'deki `runs/ieee39_static_a_88d748d4` (131 dosya) ve `runs/ieee39_static_b_88d748d4` (252 dosya) C: üretim klonundaki asıl kopyalarla bayt eşittir [S, B3/B4 gate'leri ve DURUM; kart gate'inde dosya dosya SHA ile yeniden doğrulandı].
  - IEEE14: S-a ve S-b klasörlerinin tam kopyası yalnız E:'dedir; C: klonunda yalnız git'te izlenen 8 küçük dosya vardır. IEEE14 kaynaklarının dayanağı E:'de `verify_locks.py`'dir (kart gate'inde 436 eşleşme, 0 arşivde, 0 sorun) [S].

**Ortam:** C: `.venv-andes` yorumlayıcısı (Python 3.12.10, numpy 2.3.5). `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1`. AGENTS kural 7: aynı anda tek büyük koşu, ≤ 6 GB.

## 4. Komutlar (her sistem için sırayla; önce IEEE14 = G2, sonra IEEE39 = G3)

Bütün komutlar E: deposunun kökünden ve şu yorumlayıcıyla çalışır:
`P=C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe`
§3'teki ortam değişkenleri aynı kabukta `export` edilir (`PYTHONUTF8=1` olmadan yorumlayıcı cp1254'te 'σ' karakterinde düşer [S, kart gate'i]).

| Sistem | `SYS` | `A` | `B` | `OUT` |
|---|---|---|---|---|
| IEEE14 | `ieee14` | `runs/static_a_0411896d` | `runs/static_b_0411896d` | `runs/ieee14_graph_v1` |
| IEEE39 | `ieee39` | `runs/ieee39_static_a_88d748d4` | `runs/ieee39_static_b_88d748d4` | `runs/ieee39_graph_v1_88d748d4` |

1. **Ön denetim:**
   - `$P verify_locks.py` ve `$P generator/verify_locks39.py --require sb`: ikisi de çıkış 0 ve "sorun 0".
   - §3'teki bütün SHA'lar diskle eşleşir: 10 kod dosyası, kod sınaması raporu, yazıcı sınaması, iki şema, altı kaynak kilit, dört `constants.json` kopyası, plan (`f6670abb…`); dondurulmuş kartın SHA'sı DURUM'dakiyle aynı.
   - `git status`: `generator/`, `on_kayit/`, `verify_locks.py` ve plan temiz.
   - `OUT` ve G-T6 scratch klasörü yok.
2. **Dışa aktarım:** `$P generator/export_graph.py --system $SYS --sa-dir $A --sb-dir $B --out $OUT --groups all --stages a,b`. Konsol çıktısı `OUT` dışına yazılır: `runs/<OUT adı>_konsol.log` (`*.log` git dışıdır); denetim çıktısı `runs/<OUT adı>_audit.log`'a. `OUT` içine dönüştürücü ve denetçi dışında hiçbir şey yazılmaz.
3. **G-T6 (belirlenimcilik):** aynı komut yalnız `--out` değiştirilerek depo dışındaki, önceden olmayan bir scratch klasörüne yeniden koşulur (`--out <scratch>/g6_$SYS`). Ölçüt (plan G-T6): iki koşunun `.npz` dosya kümesi aynı ve her `.npz` SHA'sı eşit. Zaman damgasız JSON'ların (`channel_map.json`, `graph_schema_1.0.json`, `norm_train.json`) eşitliği yalnız bilgi olarak raporlanır. Scratch silinmeden önce `access_log.jsonl`, `manifest.json` ve iki SHA listesi `runs/<OUT adı>_g6/` altına kopyalanır (npz kopyalanmaz); karşılaştırma sonuç gate'ine verilir. Sonra scratch silinir.
4. **Denetim:** `$P generator/audit_graph.py $OUT --system $SYS --sa-dir $A --sb-dir $B`. `--groups` verilmez, böylece `features_primary_rows` denetimi koşar. 16/16 PASS ve çıkış 0 beklenir.
5. **Sonuç gate'i** (bağımsız gate-reviewer; uygulayan değil). Gate'e verilir: iki konsol günlüğü, `OUT/report.json`, `OUT/audit.json`, `OUT/manifest.json`, G-T6 kaydı (`runs/<OUT adı>_g6/`), adım 1 doğrulayıcı çıktıları. Gate denetler:
   - `audit.json`: `pass_` true, `n_checks` 16, `failed_checks` boş, `synthetic` false, `code_sha256` = §3 `audit_graph.py`; `features_primary_rows.per_stage` a ve b için `count_equal` true (IEEE39'da `record_id_order_equal` true), `skipped` yok.
   - `manifest.json`: `code_sha256` = §3 `export_graph.py`; `plan_sha256` = `f6670abb…`; `locks` üç kilit ve §3 SHA'ları; iki `constants_sha256` ve `feature_schema_sha256` §3 ile aynı; `groups_spec` 'all', 120 grup, `stages` [a, b]; `source_v8` §3 sürüm8; BLAS 1.
   - Erişim: `access_log.jsonl`'da test/cal grup dosyaları yalnız `export`; `audit_access_log.jsonl`'da test/cal yalnız `structural-check`/`count`, `stat` yalnız S-a train; `features_primary` yalnız `structural-check`, `split='mixed'`.
   - Test hijyeni: `report.json`, `audit.json`, `norm_train.json`'da test/cal için sayım ve geçti/kaldı dışında veri değeri ya da dağılım istatistiği yok (grup başına `seconds` ve `out_bytes` işlem meta verisidir, kapsam dışı); `norm_train.json` `groups` = S-a eğitim grupları.
   - G-T6 kaydı: `.npz` kümesi ve bütün SHA'lar eşit.
   Gate `OUT`'a yazmaz ve `audit_graph.py`'yi `OUT` üzerinde yeniden koşmaz (denetçi `audit.json`'u yerinde yeniden yazar); bağımsız yeniden denetim gerekirse `OUT`'un scratch kopyasında koşar. Test/cal graf dosyalarının değerleri açılmaz. **Denetimden kilit yazımına kadar `OUT` klasörüne dokunulmaz.**
6. **Kilit:** önce `--dry`, sonra aynı argümanlarla gerçek yazım: `$P generator/write_lock_graph.py --system $SYS --graph-dir $OUT --gate "<G>" --decisions "<D>" --open-item "<O1>" … --open-item "<On>"`.
   - <G> (G2): "G2 IEEE14 graf eki sonuç gate'i, kaynak sürüm8 0411896d (<model>, gate-reviewer, <tarih>, tur <n>): PASS; audit_graph 16/16 PASS (audit.json SHA <ilk 12>…); G-T6 <k>/<k> npz SHA eşit; satır sayısı features_primary ile eşit (S-a <n>, S-b <n>); verify_locks <eşleşen>/0, verify_locks39 --require sb <eşleşen>/0; kart on_kayit/GRAF_URETIM_KARTI_G1b.md (<SHA ilk 12>…)". G3'te sistem IEEE39, sürüm8 88d748d4 ve "satır sayısı ve record_id sırası features_primary ile eşit".
   - <D>: "G-A1…G-A7 [K, 11 Kasım 2026] 'Hepsi öneriyle uygun'; graf ekine başlama [K, 11 Kasım 2026] 'onaylıyorum'; plan plan_taslak/GRAF_VERI_EKI_PLANI.md v0.3.1 (f6670abb…); üretim kartı on_kayit/GRAF_URETIM_KARTI_G1b.md (<dondurma SHA'sı, DURUM>); veri yayımı kapsam dışı".
   - <O1…On>: §8a'daki liste, sırasıyla; sonuç gate'inin engellemeyen notları (varsa) her biri ayrı bir `--open-item` olarak sona eklenir.
   - Kilit adları: `on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json`.
7. **Son denetim:**
   - `$P generator/verify_lock_graph.py --require ieee14` (G2) ya da `--require ieee14,ieee39` (G3) çıkış 0 vermeli.
   - `$P verify_locks.py` ve `$P generator/verify_locks39.py --require sb` yeniden koşulur; ikisi de çıkış 0 vermeli.

## 5. Ölçütler ve durdurma

- **Eşikler** (sonuca bakılarak değiştirilmez; AGENTS kural 5):
  - Gidiş-dönüş ve eşlenmemiş hücreler: bit düzeyinde aynı.
  - Normalizasyon: |a−b| ≤ 1e-12·max(1,|b|) (`audit_graph.py:831`; ddof 0 ya da 1).
  - G-T3: 1e-9 (yalnız kod sınamasında).
  - Satır sayısı: `features_primary` ile eşit (IEEE39'da `record_id` sırası da eşit).
- **Durdurma koşulları** (biri olursa o sistemde sonraki adıma geçilmez, kilit yazılmaz ve kullanıcıya bildirilir; G2'de durdurma olursa G3 başlamaz):
  - adım 1'de bir doğrulayıcı sıfır dışı çıkış verirse, §3'teki bir SHA eşleşmezse ya da `OUT`/scratch klasörü varsa;
  - dönüştürücü sıfır dışı çıkış ya da istisnayla durursa (kilit/SHA uyuşmazlığı, şema denetimi, sonlu olmayan x̂/σ/J, topoloji, boyut ya da başka hata);
  - G-T6'da `.npz` kümesi ya da bir SHA farklıysa;
  - `audit_graph.py` 16/16 PASS ve çıkış 0 vermezse;
  - sonuç gate'i PASS vermezse;
  - yazıcı `--dry` ya da gerçek yazımda reddederse;
  - adım 7'de `verify_lock_graph.py`, `verify_locks.py` ya da `verify_locks39.py --require sb` sıfır dışı çıkış verirse (yazılmış kilit silinmez; kanıt olarak kalır).
- **Başarısızlık politikası:** dönüştürücü dolu klasöre yazmayı reddeder. Yarım kalan klasör kanıt olarak kalır; yeniden koşu yeni ad ister (`…_v2`). Yeni ad kart değişikliği gerektirir.

## 6. Test hijyeni (AGENTS kural 1)

- Dönüştürücü her kaynak grup dosyasını `export` rolüyle açar.
- Denetim `structural-check` kullanır. `stat` rolü yalnız S-a eğitim bölmesi için kullanılır.
- `features_primary.npz`, `split='mixed'` ile yalnız yapısal denetim için açılır: IEEE39'da yalnız `record_id`, IEEE14'te yalnız npy başlığındaki satır sayısı okunur.
- Test ve cal bölmeleri için yalnız sayım ve geçti/kaldı raporlanır. Test bölmesinde dağılım istatistiği hesaplanmaz.

## 7. Beklenen süre ve boyut [Ö, izdüşüm: kod sınaması `report.json` projection 14,0 s / 164,4 MB ve 31,8 s / 397,8 MB; gate'in yalnız eğitim gruplarıyla provasıyla uyumlu]

| | Süre | Boyut |
|---|---|---|
| IEEE14 | ≈ 13 s | ≈ 160 MB |
| IEEE39 | ≈ 29 s | ≈ 380 MB |

Büyük `graph_records_*.npz` dosyaları `.gitignore`'dadır (`runs/*_graph_v1*/graph_records_*.npz`). IEEE14: `runs/ieee14_graph_v1/` içindeki küçük dosyalar (`graph_static.npz`, JSON'lar, iki erişim günlüğü), `runs/ieee14_graph_v1_g6/` ve `on_kayit/analiz_kumesi_kilidi_ieee14_ek_G.json` commit edilir (IEEE14 düzeni). IEEE39: G3'ten önce `.git/info/exclude`'a `runs/ieee39_graph_v1*/` satırı eklenir; `runs/ieee39_graph_v1_88d748d4/`, `runs/ieee39_graph_v1_88d748d4_g6/` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_G_88d748d4.json` (`on_kayit/analiz_kumesi_kilidi_ieee39*.json` ile zaten dışarıda) IEEE39 düzenine göre git dışında kalır ve IEEE39 zincir sonu commit'iyle ele alınır. Her kilidin SHA'sı DURUM'a yazılır.

G3'ün adım 1'inden önce G2 çıktıları ve DURUM commit edilir.

## 8. Kanıt sınırı ve açık konular

- PyG `Data` dönüşümü sınanmadı, çünkü ortamda torch yok [S]. Herhangi bir GNN kolundan önce torch'lu bir ortamda sınanmalıdır [Ö] (G-A5).
- G-T3 (fizik tutarlılığı) yalnız kod sınamasında yapılır [S]. Üretimde bu doğruluk, `graph_static` parametrelerinin bit düzeyinde eşitliği ve x̂ gidiş-dönüşü üzerinden taşınır [Ö].
- Kod sınaması aşamasındaki R2-3 sapması DURUM'da kayıtlıdır: bir cal dosyası yalnız SHA ile açılmıştı [S].
- `verify_lock_graph.py` boş `decisions` alanında yalnız uyarı verir [S]. Yazıcı bu alanı zorunlu tuttuğu için etkisizdir; doğrulayıcının bir sonraki düzenlemesinde hataya çevrilecek [Ö] (G1-L gate notu).
- IEEE39 `_ek_G` kilidi git dışında tek kopya olur; SHA'sı DURUM'a yazılır ve C: klonuna da kopyalanır [Ö].

## 8a. `--open-item` listesi (sırasıyla)

1. Veri kartı (plan §5): graf alan sözlüğü graph_schema_1.0.json'da, kanal eşlemesi channel_map.json'dadır; ikisi de bu kilitte SHA ile bağlıdır.
2. Veri kartı: G-A1 yönlü kenar (Pf/Qf yalnız F ucunda ölçülür; pyg_loader ters kenara yön bayrağı ekler); G-A2 N-1 kesik hat edge_active = 0, kanalın z, σ, maske ve r_N değerleri kaynakla aynı.
3. Veri kartı: DSA tarafında graf neredeyse sabittir (yalnız G = 1, taban topoloji); dinamik zaman serisi yoktur.
4. Veri kartı: graf x_hat kanoniktir (S8 §2 madde 1 + t16_wrap θ sarması; G-A6, IEEE14'e de uygulandı); ham x̂ kaynak kayıtta kalır (S8 §3). Değişen kayıt sayıları report.json'da tür ve bölme başına; test için yalnız sayım.
5. G-A7: NaN kaynak değerleri aynen saklanır; doldurma yalnız pyg_loader'da; ZI kanalları ölçeklemeye girmez. norm_train.json yalnız S-a eğitim bölmesinden, kanal türü başına, mask_avail = 1 ve sonlu değerlerle, std ddof = 0.
6. PyG Data dönüşümü sınanmadı (ortamda torch yok); herhangi bir GNN kolundan önce torch'lu ortamda sınanmalıdır. GNN kolu yalnız M2/M-39 ön kaydına girerse geçerlidir, aksi hâlde sonuçlar [E] (G-A5).
7. G-T3 (h(x) fizik tutarlılığı, < 1e-9) yalnız kod sınamasında yapıldı (runs/graph_codetest_ca53d953/report.json, 5d25f45a…; yalnız eğitim + sentetik); üretimde graph_static parametrelerinin ve x̂ gidiş-dönüşünün bit eşitliğiyle taşınır.
8. Sapma R2-3 (G1 kod sınaması runs/graph_codetest_4dde2da9): kilit kurcalama vakası IEEE14 grup 0'ı (cal) export rolüyle yalnız SHA ve npz dizini için açtı; dizi değeri okunmadı, istatistik yok (DURUM). ca53d953 kod sınamasında cal/test erişimi yok.
9. Test hijyeni: dönüştürücü test/cal grup dosyalarını yalnız export rolüyle açtı (G-T6 tekrarı dahil; günlük runs/<OUT>_g6/access_log.jsonl); denetim structural-check rolüyle, stat rolü yalnız S-a eğitim; features_primary.npz test satırlarını içerir ve yalnız yapısal açıldı (IEEE39 record_id, IEEE14 npy başlığı). Test için yalnız sayım ve geçti/kaldı raporlandı.
10. verify_lock_graph.py boş decisions alanında yalnız uyarı verir (G1-L notu); bir sonraki düzenlemede hataya çevrilecek.
11. audit_access_log.jsonl graf dosyalarını mutlak E: yoluyla kaydeder; verify_lock_graph.py 4b denetimi yalnız bu klasör yerinde geçer. Klasör taşınması ayrı karar ve yeniden doğrulama ister.
12. Veri yayımı kapsam dışıdır; G4'te ayrıca kullanıcıya sorulur (AGENTS kural 6).
13. (Yalnız IEEE14) IEEE14 S-a constants.json ek_Sa kilidinde yoktur; git'te izlenir ve ek_Sb'de kilitli S-b kopyasıyla bayt eşittir (ccb363d7…); graf yapısı S-a kopyasından kurulur. IEEE14 kaynaklarının tam kopyası yalnız E:'dedir.
    (Yalnız IEEE39) IEEE39 kaynak klasörleri C: üretim klonuyla bayt eşittir (kart gate'i). IEEE39 graf klasörü ve bu kilit IEEE39 düzenine göre git dışındadır (.git/info/exclude); zincir sonu commit'iyle ele alınır.
14. Sonuç gate'inin engellemeyen notları (varsa), her biri ayrı madde.
