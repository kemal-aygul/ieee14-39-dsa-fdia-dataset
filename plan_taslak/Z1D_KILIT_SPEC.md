# Z1d kilit paketi: ortak arayüz şartnamesi (kök ajan, 14 Kasım 2026)

Bu şartname iki bağımsız çalışana aynen verilir:
- **Çalışan A:** `generator/write_lock_z1.py`'ye Z1d paketini ekler ve `runs/gate_betikleri/test_write_lock_z1.py`'yi genişletir.
- **Çalışan B:** `generator/verify_lock_z1.py`'ye Z1d doğrulamasını ekler. A'nın kodunu okumaz.

**Dayanak:**
- `on_kayit/Z1D_BIRLESTIRME_KARTI.md` (SHA `4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d`), §2, §5, §6, §7;
- kod gate'inin koşu eki maddeleri (DURUM 14 Kasım Z1-d A4 kodu girdisi);
- Z1b emsali: `plan_taslak/Z1B_KILIT_SPEC.md` ve araçlardaki Z1b paketi.

Z1a, Z1c ve Z1b davranışı DEĞİŞMEZ; mevcut kilitler ve testler aynen geçmelidir. Ayrı bir özet dosyası ve özet yazıcısı yoktur (kart §7).

## 1. Sabit yollar

| Öğe | IEEE14 | IEEE39 |
|---|---|---|
| Koşu klasörü | `runs/ieee14_join_v1` | `runs/ieee39_join_v1` |
| Kilit | `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1d.json` | `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1d_88d748d4.json` |

- **Kod dosyaları:**
  - üretici `generator/join_table.py`;
  - denetçi `generator/audit_join.py`;
  - kod sınaması `generator/code_test_join.py`;
  - öz-sınama `generator/selftest_audit_join.py`.
- **Kartlar:**
  - tanım kartı `on_kayit/Z1D_BIRLESTIRME_KARTI.md` (pin yukarıda);
  - koşu eki `on_kayit/Z1D_KOSU_EKI.md` (`--card`; yazıcı yalnız bu yolu kabul eder).
- **Kaynak kilitler (`lock_files`, 6):** kart §2'deki adlarla ana kilit, Sa, Sb, G, Z1c ve Z1b ek kilitleri. IEEE39'da `_88d748d4` ekli olanlar kullanılır (`…_ek_Sa39_88d748d4.json`, `…_ek_Sb39_88d748d4.json`, `…_ek_G_88d748d4.json`, `…_ek_Z1c_88d748d4.json`, `…_ek_Z1b_88d748d4.json`).
- **Koşu klasörü içeriği:** tam 8 dosya, alt klasör yok:
  - `join_table.npz`, `files.json`, `schema.json`, `report.json`, `manifest.json`, `access_log.jsonl`;
  - `audit.json`, `audit_access_log.jsonl`.

## 2. Z1d kilidi

Komut: `write_lock_z1.py --package Z1d --system S --dir runs/<S>_join_v1 --card on_kayit/Z1D_KOSU_EKI.md --gate TEXT --decisions TEXT [--open-item TEXT]... [--dry]`.

**Kilit anahtarları (`DKEYS`, tam küme):**

| Anahtar | Değer |
|---|---|
| `locked_at`, `scope` | Z1b ile aynı biçim. scope: `"Z1-d birleştirme tablosu"` |
| `package`, `system`, `source_v8` | `"Z1d"`, sistem; IEEE14'te null, IEEE39'da `"88d748d4"` |
| `dir`, `files`, `n_files` | koşu klasörü; 8 dosyanın SHA haritası; 8 |
| `producer_code_file`, `producer_code_sha256` | `generator/join_table.py` |
| `auditor_code_file`, `auditor_code_sha256` | `generator/audit_join.py` |
| `codetest_file`, `codetest_sha256`, `codetest_report_file`, `codetest_report_sha256` | `generator/code_test_join.py` ve `runs/join_codetest_<üretici SHA'sının ilk 8 hanesi>/report.json` |
| `selftest_file`, `selftest_sha256` | `generator/selftest_audit_join.py` |
| `audit_verdict`, `audit_n_checks`, `audit_failed`, `audit_warnings` | audit.json'dan: `"PASS"`, sayı, `[]`, uyarı listesi |
| `n_table_rows`, `rows`, `rows_in_row_set`, `rows_dsa_file_ge0`, `n_dsa_op_ids` | report.json'daki aynı adlı düğümlerin aynen kopyası |
| `counts` | report.json `counts` düğümünün aynen kopyası (sütunlar ve satırlar; bölme × aşama sayımları; kart §6, §7 adım 8) |
| `lock_files`, `n_lock_files` | {yol: SHA}, 6 |
| `files_json_sha256` | `files.json`'ın SHA'sı (`files` içinde de bulunur; kolay başvuru içindir) |
| `plan_file`, `plan_sha256` | `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` |
| `card_file`, `card_sha256` | `on_kayit/Z1D_KOSU_EKI.md` |
| `card_def_file`, `card_def_sha256` | tanım kartı; SHA == pin |
| `gate`, `decisions`, `open_items` | boş olmayan metin, boş olmayan metin, metin listesi |
| `writer`, `writer_sha256` | `generator/write_lock_z1.py` |

**Yazıcının ön denetimleri** (biri tutmazsa hiçbir şey yazılmaz):
- Klasörde tam 8 dosya vardır.
- `audit.json`:
  - `pass_` true, `delivery_verdict` true, `groups_spec` `"all"`;
  - `failed_checks` boş; her denetim `pass_` true;
  - `n_checks == len(checks)`;
  - `code_sha256` == diskteki denetçi SHA'sı;
  - `card_sha256_expected` == pin.
- **Audit-read bağı (Z1b §6 emsali):** `audit_access_log.jsonl`'da `role == 'audit-read'` olan ve koşu klasörüne çözülen girdiler tam olarak {`join_table.npz`, `files.json`, `schema.json`, `report.json`, `manifest.json`, `access_log.jsonl`} kümesini kapsar. Her dosyanın tek bir SHA'sı olur ve bu SHA diskteki SHA'ya eşittir. Çelişen yinelenmiş girdi reddedilir.
- `manifest.json`:
  - `code_sha256` == diskteki üretici SHA'sı (P-3 emsali);
  - `card_sha256` == pin;
  - `groups_spec` `"all"`;
  - `python` `"3.12.10"`, `numpy` `"2.3.5"`;
  - `files` haritası tam olarak {`join_table.npz`, `files.json`, `schema.json`, `report.json`, `access_log.jsonl`} ve SHA'ları diskle eşit;
  - `locks` haritası `lock_files` ile birebir aynı.
- `report.json`:
  - `card_sha256` pin, `groups_spec` `"all"`;
  - `n_table_rows` 144.000;
  - `rows` S-a 14.400, S-b 129.600;
  - `rows_in_row_set` IEEE14 S-a 14.400 / S-b 115.262, IEEE39 S-a 14.400 / S-b 116.800;
  - `n_dsa_op_ids` 3.100;
  - `rows_dsa_file_ge0` S-a 12.400, S-b 111.600.
  - Sayı düğümleri aşama ya da bölme × aşama biçimindeyse, aşama toplamları bu değerlerle karşılaştırılır.
- `files.json`:
  - her girdinin SHA'sı diskle eşit;
  - `lock_files` diskle eşit.
- Kod sınaması raporu: `all_pass` true; içindeki üretici SHA'sı (`code.sha256` ya da eşdeğeri) == diskteki üretici; test kodu SHA'sı == diskteki `code_test_join.py`.

## 3. Doğrulayıcı (`verify_lock_z1.py --package {Z1a,Z1c,Z1b,Z1d,all}`)

`--require` simgeleri `Z1d:ieee14` ve `Z1d:ieee39`. `all` Z1d kilitlerini de bulur; yoksa ve require edilmemişse atlar. Denetim kodları:

- **D0 yapı:**
  - DKEYS tam kümesi ve tipleri; package `"Z1d"`; sabit yollar.
  - card_file == `on_kayit/Z1D_KOSU_EKI.md` TAM; card_def SHA == pin.
  - gate ve decisions boş olmayan metin.
  - `n_files` 8, `n_lock_files` 6.
  - Kimlik: system ve source_v8 dosya adıyla uyumlu.
- **D1 klasör:** kilitteki files == diskteki bütün dosyalar (tam 8); SHA'lar tutar.
- **D2 denetim:**
  - audit.json `pass_`, `delivery_verdict`, `groups_spec` `"all"`, başarısız denetim yok;
  - `code_sha256` == kilitteki denetçi SHA'sı;
  - kilitteki audit_* alanları audit.json ile birebir;
  - audit-read bağı (§2'deki küme), SHA'lar kilitteki `files` ve disk ile eşit.
- **D3 üretim:**
  - report.json `card_sha256` pin;
  - kilitteki sayım alanları report.json ile birebir ve §2'deki beklenen değerlerle eşit;
  - manifest `code_sha256` == kilitteki üretici SHA'sı; python ve numpy sürümleri.
- **D4 manifest:**
  - manifest `files` tam olarak 5 üretici dosyası; SHA'ları disk ve kilit ile eşit;
  - manifest `locks` == kilitteki `lock_files`.
- **D5 kayıtlı SHA:**
  - `lock_files`, plan, card, card_def, codetest, codetest raporu ve selftest SHA'ları diskle eşit (SERT);
  - codetest rapor yolu `runs/join_codetest_<producer_code_sha256'nın ilk 8 hanesi>/report.json`, `all_pass` true, test kodu SHA'sı == kilitteki `codetest_sha256` (SERT).
- **D6 files.json:** `files.json`'daki her girdinin SHA'sı diskle eşit ve `files_json_sha256` == kilitteki `files`['files.json'].
- **D7 kod kayması (yalnız UYARI):** üretici, denetçi ya da kilit yazıcısı diskte değişmişse.

Z5/Z7 ayrımı Z1b ile aynıdır:
- SERT: codetest, codetest raporu, selftest;
- UYARI: üretici, denetçi, yazıcı.

## 4. Sınama

- **Çalışan A:**
  - `test_write_lock_z1.py`'ye Z1d vakaları eklenir: sentetik tam koşu klasörü (geçici dizin), kilit yazımı, her ön denetim ihlalinde yazmama, audit-read bozmaları.
  - Mevcut Z1a, Z1c ve Z1b vakaları aynen geçer.
- **Çalışan B:**
  - `verify_lock_z1.py --selftest`'e Z1d eklenir: sentetik geçerli kilit PASS verir; her D0–D6 bozması yakalanır.
  - Gerçek repoda `--package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14,Z1b:ieee39` çıkış 0 verir; yalnız beklenen 6 yazıcı kayması uyarısı çıkar (2 Z1a [K7], 2 Z1c [K7], 2 Z1b [Z7]).
- **İkisi için ortak:** gerçek val/cal/test verisi açılmaz; gerçek biçim için yalnız eğitim çıktısı kullanılır: `…\scratchpad\z1d_integ2\<sys>`.
- **Çapraz deneme:** yazıcının sentetik kilidi doğrulayıcıdan geçmelidir; bunu kök yapar.

## 5. Ek (kilit araçları gate'i B-1/R-1, S-1, S-2; 14 Kasım 2026)

- **R-1:** kilit `counts` anahtarını taşır (report.json `counts` aynen). D0: `counts` boş olmayan sözlük. D3: report.json `counts` == kilit `counts` (aynen); aşama toplamı denetimleri kilidin `counts`'u üzerinde de koşar. Yazıcı `z1d_build`'de `counts=rep['counts']`.
- **S-1 (iki araçta):** report.json `counts` satırları ile audit.json `counts` (bölme, aşama) hücre hücre eşit: `rows`, `in_row_set`, `dsa_rows` (`dsa_file ≥ 0`), `dsa_ops`.
- **S-2 (doğrulayıcı):** audit.json'daki her denetimde `skipped` yok ya da yanlış; audit.json `counts` aşama toplamları report.json ile eşit.
- Beklenen gerçek repo uyarıları: 6 yazıcı kayması uyarısı (2 Z1a [K7], 2 Z1c [K7], 2 Z1b [Z7]); Z1b [Z7] yazıcı uyarıları bundan sonra kalıcıdır.
