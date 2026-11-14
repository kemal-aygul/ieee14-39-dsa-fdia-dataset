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
