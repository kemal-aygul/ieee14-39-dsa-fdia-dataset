# Büyük veri arşivi (repoda değil)

IEEE14 statik adım kayıtları: **365 dosya, 607.2 MB**. GitHub'ın dosya başına 100 MB sınırı (en büyük dosya `runs/static_b_0411896d/features_primary.npz`, 197 MB) nedeniyle repoya alınmadı; `.gitignore` bunları dışarıda tutar.

| Klasör | Dosya | MB |
|---|---|---|
| `runs/static_a_0411896d/` | 122 | 75.7 |
| `runs/static_b_0411896d/` | 243 | 531.5 |

**İçerik:** `records_g<N>.npz` (grup başına kayıtlar), `features_primary.npz` (şema 1.3.0 dışa aktarımı; satır kimliği yok — modelleme kodu kayıt dosyalarını kullanır), `t13b_repro_records.npz` (T13b yeniden üretim), `attack_log*.jsonl` (S-b bütün denemeler ve ret nedenleri).

**Dağıtım:** arşiv `data_release/ieee14_static_v1.zip` (537,9 MB, SHA-256 `7040166fff256d4171fac438138ef94e70e31c65d9a7c6e7770232e859091b1a`; git dışı) GitHub Release olarak yüklendi (3 Kasım 2026): <https://github.com/kemal-aygul/ieee14-39-dsa-fdia-dataset/releases/tag/data-ieee14-static-v1>. İndirme: `gh release download data-ieee14-static-v1 --repo kemal-aygul/ieee14-39-dsa-fdia-dataset --dir data_release` (özel repo; erişim yetkisi gerekir).

**Kurulum ve doğrulama:** arşivi repo köküne açın (yollar `runs/static_*_0411896d/...` olarak gelir), sonra:

```bash
python verify_locks.py
```

Her dosyanın SHA-256'sı `data_release_sha256.json` içindedir ve kilit ekleri `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json` / `_ek_Sb.json` ile aynıdır (paketlemede 365/365 eşleşti).

**Yeniden üretim alternatifi:** kayıtlar tohumdan bit düzeyinde yeniden üretilebilir (S-T0): `static.py --stage a --approved` (≈ 6 dk), ardından `--stage b` (≈ 3 sa, tek süreç).

---

# Z1, graf ve IEEE39 dosyalarının yeri (14 Kasım 2026 eki)

Bu bölüm yer ve izleme durumunu kaydeder. Yeni arşiv oluşturulmadı ve hiçbir yükleme yapılmadı. Yukarıdaki IEEE14 statik v1 arşivi bölümü değişmemiştir. Ayrıntı: [`VERI_KARTI_IEEE14.md`](VERI_KARTI_IEEE14.md), [`VERI_KARTI_IEEE39.md`](VERI_KARTI_IEEE39.md) §7 ve §9.

**Boyut sütunları.** "Bayt" klasördeki dosyaların gerçek bayt toplamıdır (`os.stat` `st_size`; dosya açılmadan, 14 Kasım 2026). "MB" = bayt/1.000.000, "MiB" = bayt/2^20. "Disk tahsisi" `du -sm` değeridir (E: sürücüsü exFAT, büyük küme boyutu; küçük dosyalı klasörlerde gerçek boyuttan çok büyüktür) ve dağıtım boyutu için kullanılmamalıdır.

**Terim.** "Yayım" kamuya açık yayın demektir; hiçbir veri kamuya açık yayımlanmamıştır. Özel GitHub deposundaki git izleme ve özel depodaki GitHub Release kamuya açık yayın sayılmaz.

## IEEE14 graf ve Z1 klasörleri (E: çalışma klasörü)

| Klasör | Dosya | Bayt | MB | MiB | Disk tahsisi (du, MB) | Git'te (özel depo) | Git dışı (yalnız E:) | Kilit |
|---|---|---|---|---|---|---|---|---|
| `runs/ieee14_graph_v1/` | 249 | 164.420.342 | 164.4 | 156.8 | 245 | 9 küçük dosya (`graph_static.npz` dahil) | `graph_records_*.npz` | `analiz_kumesi_kilidi_ieee14_ek_G.json` |
| `runs/ieee14_localization_v1/` | 246 | 2.267.255 | 2.3 | 2.2 | 123 | 6 dosya (rapor, şema, manifest, günlükler) | `labels_loc_*.npz` | `..._ieee14_ek_Z1c.json` |
| `runs/ieee14_leakage_v1/` | 5 | 250.616 | 0.3 | 0.2 | 3 | 5 | yok | `..._ieee14_ek_Z1a.json` |
| `runs/ieee14_strata_v1/` | 6 | 1.517.463 | 1.5 | 1.4 | 4 | 5 | `strata_ids.npz` | `..._ieee14_ek_Z1b.json` (+ `on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json`) |
| `runs/ieee14_join_v1/` | 8 | 2.122.169 | 2.1 | 2.0 | 5 | 7 | `join_table.npz` | `..._ieee14_ek_Z1d.json` |

IEEE14 küçük dosyaları (manifest, report, audit, erişim günlükleri, `schema.json`, `files.json`, `graph_schema_1.0.json`, `channel_map.json`, `norm_train.json`) ve `on_kayit/` altındaki IEEE14 kilitleri özel depoda git'te izlenir. Büyük npz dosyalarının SHA'ları ilgili kilitlerde ve manifestlerde kayıtlıdır; bu npz dosyaları GitHub Release `data-ieee14-static-v1` arşivinin parçası değildir.

## IEEE39 klasörleri

IEEE39'un ana verisi yalnız yerel disklerdedir: E: çalışma klasörü ve `C:/ieee39/ieee14-39-dsa-fdia-dataset` üretim klonu. `.git/info/exclude` (14 Kasım 2026 güncel hâli) şu yolları git dışında tutar: `runs/ieee39_full_v1*/`, `runs/ieee39_combined_v1/`, `runs/ieee39_labelval_v1/`, `on_kayit/analiz_kumesi_kilidi_ieee39*.json`, `runs/ieee39_static_codetest_*/`, `runs/labelval39_dry_*.json`, `on_kayit/IEEE39_STATIK_KOSU_ONAYI_*.json`, `runs/ieee39_static_*/`, `runs/ieee39_graph_v1*/`, `runs/ieee39_leakage_v1*/`, `runs/ieee39_localization_v1*/`, `runs/ieee39_strata_v1*/`, `on_kayit/DEGERLENDIRME_KATMANLARI_ieee39*.json`, `runs/ieee39_join_v1*/`, `runs/ieee39_baseline_v1*/`.

**İstisna: pilot.** `runs/ieee39_pilot_v1/` klasörünün 23 dosyasının tamamı (`labels.json`, `points.json`, `s4_cct.jsonl` dahil; 6 eğitim grubu; bayt toplamı yaklaşık 5,1 MB) özel GitHub deposunda git'te izlenir (commit `56ab700`, `origin/main`). Aşağıdaki tablo bu klasörü içermez.

| Klasör | Dosya | Bayt | MB | MiB | Disk tahsisi (du, MB) | E: | C: klonu | Kilit |
|---|---|---|---|---|---|---|---|---|
| `runs/ieee39_full_v1/` (ana dinamik koşu) | 23 | 40.202.042 | 40.2 | 38.3 | 47 | var | var | `analiz_kumesi_kilidi_ieee39.json` |
| `runs/ieee39_full_v1_ext_297bb456/` (ek dinamik koşu) | 23 | 40.187.937 | 40.2 | 38.3 | 47 | var | var | `analiz_kumesi_kilidi_ieee39.json` |
| `runs/ieee39_labelval_v1/` (L-val) | 3 | 100.351 | 0.1 | 0.1 | 2 | var | var | `analiz_kumesi_kilidi_ieee39.json` (`label_validation`) |
| `runs/ieee39_static_a_88d748d4/` (S-a39) | 131 | 180.680.509 | 180.7 | 172.3 | 197 | var | var | `..._ieee39_ek_Sa39_88d748d4.json` |
| `runs/ieee39_static_b_88d748d4/` (S-b39) | 252 | 1.219.921.165 | 1219.9 | 1163.4 | 1223 | var | var | `..._ieee39_ek_Sb39_88d748d4.json` |
| `runs/ieee39_graph_v1_88d748d4/` (graf) | 249 | 397.802.116 | 397.8 | 379.4 | 425 | var | **yok** | `..._ieee39_ek_G_88d748d4.json` |
| `runs/ieee39_localization_v1/` (Z1-c) | 246 | 3.006.054 | 3.0 | 2.9 | 123 | var | **yok** | `..._ieee39_ek_Z1c_88d748d4.json` |
| `runs/ieee39_leakage_v1/` (Z1-a) | 5 | 255.005 | 0.3 | 0.2 | 3 | var | **yok** | `..._ieee39_ek_Z1a_88d748d4.json` |
| `runs/ieee39_strata_v1/` (Z1-b) | 6 | 1.661.070 | 1.7 | 1.6 | 4 | var | var | `..._ieee39_ek_Z1b_88d748d4.json` (+ `DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json`) |
| `runs/ieee39_join_v1/` (Z1-d A4) | 8 | 2.167.817 | 2.2 | 2.1 | 5 | var | var | `..._ieee39_ek_Z1d_88d748d4.json` |

- Dokuz IEEE39 kilidinin (eski `Sa39` kilidi dahil) E: ve C: kopyalarının SHA-256 değerleri eşittir; IEEE39 özet dosyası da eşittir. C: klonunda graf, yerelleştirme ve sızıntı klasörleri bulunmadığı için `verify_lock_z1` orada çalışmaz; doğrulama E:'de yapılır (`docs/DURUM.md`, 12–13 Kasım girdileri).
- IEEE14 Z1 kilitleri (Z1a, Z1b, Z1c, Z1d) ve IEEE14 özeti C: klonunda bulunmaz (disk karşılaştırması, 14 Kasım).
- IEEE39 için GitHub Release ya da başka bir dağıtım biçimi yoktur (pilot klasörünün git izlemesi hariç, yukarıya bakın). Kamuya açık yayın, DOI ve lisans ayrı kullanıcı onayı ister (`AGENTS.md` kural 6).

---

# Sistem başına GitHub Release'ler (17 Kasım 2026 eki)

Kullanıcı kararı [K, 17 Kasım 2026]: iki test sisteminin veri kümeleri özel depoda ayrı GitHub Release'ler olarak dağıtılır. İçerik veri ve kilitlerdir; A6 taban koşu çıktıları ([E]) dahil değildir. Eski `data-ieee14-static-v1` release'inin yerini `data-ieee14-v2` alır; eski release yeni IEEE14 release'i doğrulandıktan sonra silinir. Bu dağıtım kamuya açık yayın değildir; lisans ve DOI kararı açık kalır [A]. A6 dışlaması yalnız Release varlıkları içindir: push edilen commit'lerde `runs/ieee14_baseline_v1/` altındaki 7 küçük A6 dosyası git'te uzak depoya gider; `oof_t*.npz` dosyaları ve IEEE39 A6 klasörü hiçbir yerde dağıtılmaz.

**Bu ekle güncelliğini yitiren ifadeler.** Aşağıdakiler 17 Kasım öncesini anlatır; dağıtım için bu ek esastır: bu dosyanın 12. satırı (eski release; yeni release doğrulanıp eski silinince bağlantı çalışmaz), 48. satırı ('yalnız yerel'), 67. satırı ('IEEE39 için GitHub Release … yoktur'); VERI_KARTI_IEEE14.md §7 (254, 258, 267/2); VERI_KARTI_IEEE39.md 5. satır ve §7 (220, 224, 234/2). Veri kartlarının v1.1 güncellemesi ayrı belge gate'iyle yapılır [A]. Ayrıca güncelliğini yitirenler: 36. satırdaki «Git dışı (yalnız E:)» sütun başlığı (17 Kasım'dan beri bu dosyalar release arşivlerindedir), 44. satır (büyük npz'ler artık `ieee14_v2.zip`'te) ve 65. satır («doğrulama E:'de yapılır»; arşivlerle temiz ağaçta da yapılır). Veri kartları 17 Kasım'da v1.1'e güncellendi; bu paragraftaki kart satır atıfları v1.0'a aittir ve v1.1 ile güncelliğini yitirdi (267 ve 234 §8'dedir).

**Test hijyeni.** Arşivler val, cal ve test gruplarının kayıtlarını ve karma bölmeli dosyaları (`features_primary.npz`, `strata_ids.npz`, `join_table.npz`) içerir. Dağıtım test açılışı değildir: test ve cal dosyaları yalnız SHA doğrulaması için okunur; test bölmesinde sayım dışında istatistik hesaplanmaz, cal M1'de açılmaz; test yalnız ön kayıtlı tek açılışta (IEEE14 M2-c, IEEE39 M-39) açılır (`AGENTS.md` kural 1; `on_kayit/EK_S_STATIK_TEMIZ.md` §7).

**İçerik kuralı.** Arşivler, dört doğrulayıcının (`verify_locks.py`, `generator/verify_locks39.py --require sb`, `generator/verify_lock_graph.py --require ieee14,ieee39`, `generator/verify_lock_z1.py --package all --require …`) açtığı ve git'te izlenmeyen bütün dosyaları içerir. Bunlara ek olarak aynı koşu klasörlerinde git'te izlenmeyen kardeş dosyalar ve `on_kayit/` altında git'te izlenmeyen dosyalar (IEEE39 kilitleri ve statik koşu onayları) da arşivdedir. Git'te izlenen dosyalar depodan gelir.

| Release etiketi | Varlık | Dosya | Boyut (zip, MB = bayt/1e6) | SHA-256 (zip) |
|---|---|---|---|---|
| `data-ieee14-v2` | `ieee14_v2.zip` | 847 | 710.2 MB | `15cbd95972e9eee12fa05b0339d8a758f4691bf93bb6ab64785d4503bc2b2076` |
| `data-ieee39-v1` | `ieee39_v1_core.zip` | 840 | 777.4 MB | `6e0e93cb5f4abbb139756b20c952dadad579640f9f577c74e37bd1c63bbb29ae` |
| `data-ieee39-v1` | `ieee39_v1_static_b.zip` | 252 | 1150.8 MB | `d788b0db063528c7a1dae766779a3bab6880f2326a2f77ffc5b3617aee98ad19` |

- **IEEE14 (`ieee14_v2.zip`).** İçinde S-a ve S-b (`runs/static_a_0411896d/`, `runs/static_b_0411896d/`; eski arşivin 365 dosyası, SHA'lar aynı) ve graf kayıtları (`runs/ieee14_graph_v1/graph_records_*.npz`) var. Z1 büyük dosyaları da arşivde: `labels_loc_*.npz`, `strata_ids.npz`, `join_table.npz`.
- **IEEE39 (iki varlık: tek arşiv ≈ 1,93 GB = 1,80 GiB olurdu; GitHub'ın varlık başına 2 GiB sınırına pay bırakmak için bölündü).**
  - `ieee39_v1_static_b.zip`: yalnız `runs/ieee39_static_b_88d748d4/`.
  - `ieee39_v1_core.zip`: IEEE39 kilitleri ve statik koşu onayları (`on_kayit/`), `DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json`, dinamik ana ve ek koşular, `ieee39_combined_v1`, L-val, S-a39 (`_88d748d4`), graf, Z1-a/b/c/d klasörleri. Geçersiz kılınmış eski S-a39 klasörü `runs/ieee39_static_a_1e2ab319/` da kanıt olarak eklendi; `verify_locks39.py` onu hâlâ SHA ile denetler.
- **Dosya SHA listeleri (git'te).** Arşivdeki her dosyanın SHA-256'sı `release_sha256_ieee14_v2.json` (847) ve `release_sha256_ieee39_v1.json` (1.092) dosyalarındadır. `data_release_sha256.json` değişmedi; yalnız eski 365 IEEE14 statik dosyasını listeler.

**Kurulum.**

```bash
gh release download data-ieee14-v2 --repo kemal-aygul/ieee14-39-dsa-fdia-dataset --dir data_release
gh release download data-ieee39-v1 --repo kemal-aygul/ieee14-39-dsa-fdia-dataset --dir data_release
unzip -n data_release/ieee14_v2.zip
unzip -n data_release/ieee39_v1_core.zip
unzip -n data_release/ieee39_v1_static_b.zip
```

**Paketleme doğrulaması [S, 17 Kasım 2026].**
- Üç arşiv, `2aedd36` commit'inin temiz bir git çalışma ağacına açıldı (`testzip` hatasız, depodaki dosyalarla çakışma yok).
- `verify_locks.py` 436 eşleşmeyle, `verify_locks39.py --require sb` 575 eşleşmeyle, `verify_lock_z1.py` 0 hata ve 6 beklenen uyarıyla çıkış 0 verdi.
- `verify_lock_graph.py` temiz ağaçta çıkış 1 verdi (iki sistemde 247'şer bulgu). Bütün bulgular aynı nedenden: graf denetim günlükleri (`audit_access_log.jsonl`) dosya yollarını mutlak olarak kaydetmiş (`E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/...`).
- `E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/` öneki çıkarıldığında iki sistemde 247/247 dosya günlükte bulunuyor ve SHA'lar eşleşiyor.
- Sonuç: veri eksiksizdir. Ancak `verify_lock_graph.py` günlük kontrolü yalnız özgün klasör yolunda geçer [A]. Bu, doğrulayıcının konuma bağlı olmasından kaynaklanan bir sınırdır; düzeltmesi kod gate'i ister. Özgün yol dışında beklenen çıktı: çıkış 1, `494 hata, 0 uyari`; bütün FAIL satırları `audit_access_log.jsonl graf dosyasini kaydetmemis` biçimindedir (247 ieee14 + 247 ieee39). Başka her FAIL satırı (ör. `SHA uyusmuyor`, `diskte yok`, `fazladan dosya`) gerçek hatadır.
  - [S, 17 Kasım 2026, ek] Yukarıdaki 494 bulgu `verify_lock_graph.py` `abe386ba…` sürümünün ölçümüdür. `a5e3f12f1575…` sürümüyle aynı düzende (`git worktree` temiz ağaç + arşivlerden iki graf klasörü ve `on_kayit/`) sonuç: çıkış 0, `0 hata, 0 uyari`, iki `NOT` satırı (247'şer, önek `E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset`); çıktı SHA-256'sı `ee88df22279d524ec6bca7d5b6125d22cef28b524b54625d98a6681e16bc5d2f` (K4-3; `docs/DURUM.md`, 17 Kasım). POSIX yol sınıflaması yalnız öz sınamada saf işlevle sınandı [S]; POSIX ana makinede koşulmadı [A].
