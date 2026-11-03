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
