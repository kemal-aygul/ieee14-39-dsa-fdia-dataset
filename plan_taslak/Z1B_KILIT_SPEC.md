# Z1b kilit paketi ve dondurulmuş özet: ortak arayüz şartnamesi (kök ajan, 13 Kasım 2026)

Bu şartname iki bağımsız çalışana aynen verilir. Çalışan A `generator/write_strata_summary.py`'yi yazar, `generator/write_lock_z1.py`'ye Z1b paketini ekler ve `runs/gate_betikleri/test_write_lock_z1.py`'yi genişletir. Çalışan B `generator/verify_lock_z1.py`'ye Z1b doğrulamasını ekler. Çalışan B, A'nın kodunu okumaz.

Dayanak:
- `on_kayit/Z1B_TANIM_KARTI.md` (SHA 5427db95…), özellikle §5 (koşu klasörü, dondurulmuş özet), §5a, §5b, §6 ve §7 adım 4, 9 ve 10;
- kod gate'inin P-2, P-3, P-4 ve P-6 maddeleri (aşağıda K2, K3 ve K5 içinde).

Emsal: Z1c paketi (`write_lock_z1.py`, `verify_lock_z1.py` içinde `CKEYS` ve K0–K7 tanımları). Z1a ve Z1c davranışı DEĞİŞMEZ. Mevcut Z1a ve Z1c kilitleri ve testleri aynen geçmelidir.

## 1. Sabit yollar

| Öğe | IEEE14 | IEEE39 |
|---|---|---|
| koşu klasörü | `runs/ieee14_strata_v1` | `runs/ieee39_strata_v1` |
| özet | `on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json` | `on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json` |
| kilit | `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json` | `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json` |

Kaynak kilitler (`lock_files`): ana kilit, Sa ve Sb ek kilitleri, G ek kilidi ve Z1c ek kilidi. Yolları ve isimleri Z1c paketinin `lock_files` haritasındaki gibidir; ayrıca sistemin Z1c ek kilidi eklenir.

Kod dosyaları (sabit yollar):
- üretici `generator/strata_ids.py`;
- denetçi `generator/audit_strata.py`;
- kod sınaması `generator/code_test_strata.py`;
- öz-sınama `generator/selftest_audit_strata.py`;
- özet yazıcısı `generator/write_strata_summary.py`.

Kartlar:
- tanım kartı `on_kayit/Z1B_TANIM_KARTI.md`, pin `5427db95d04af43fea063ffad61cf731b429b023f29690f6aa3a7a629f693848`;
- koşu eki `on_kayit/Z1B_KOSU_EKI.md`. Ek yazıcıya `--card` ile verilir; yazıcı yalnız bu yolu kabul eder (Z1c emsali).

Koşu klasöründe tam olarak 6 dosya bulunur ve alt klasör yoktur:
- `strata_ids.npz`
- `report.json`
- `manifest.json`
- `access_log.jsonl`
- `audit.json`
- `audit_access_log.jsonl`

## 2. Dondurulmuş özet (`write_strata_summary.py --system S --dir runs/<S>_strata_v1 --annex on_kayit/Z1B_KOSU_EKI.md`)

Yazıcı şu sırayla çalışır:
1. Önce bütün denetimleri yapar: audit PASS, delivery_verdict true, kart pini, klasörde 6 dosya. Biri tutmazsa hiçbir şey yazmaz; çıkış ≠ 0.
2. Sonra özeti `x` kipinde yazar: UTF-8, `json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)`, ardından `\n`. Var olan dosyanın üzerine yazmaz.
3. `--dry` verilirse yalnız içeriği stdout'a basar.

Özet anahtarları (tam küme; fazlası ya da eksiği hata):

| Anahtar | Değer |
|---|---|
| `schema` | `"z1b_summary_v1"` |
| `system` | `"ieee14"` / `"ieee39"` |
| `source_v8` | IEEE14'te null, IEEE39'da `"88d748d4"` |
| `card_def_file`, `card_def_sha256` | tanım kartı yolu ve diskteki SHA (== pin) |
| `annex_file`, `annex_sha256` | `on_kayit/Z1B_KOSU_EKI.md` ve diskteki SHA |
| `strata` | sabit sözlük. `K1`: `"group_band"`, `K2`: `"topology_id: base/n1"`, `K3`: `"attack_family"`, `K4`: `"target_magnitude tersilleri (kart §3)"`, `K5`: `"dos_rate (D1), len(rtu_lost) (D2)"`, `K6`: `"points.json event_type"` |
| `k4` | `report.json`'daki K4 düğümünün aynen kopyası (n, q1/q2 hex, numpy sürümü) |
| `counts`, `counts_l3` | `report.json`'daki aynı adlı düğümlerin aynen kopyası |
| `rows_total` | `report.json`'daki `rows_total` aynen |
| `run_dir` | `"runs/<S>_strata_v1"` |
| `run_files` | koşu klasöründeki 6 dosyanın {ad: SHA-256} haritası |
| `audit_n_checks`, `audit_verdict` | audit.json'dan (`"PASS"`) |
| `val_note` | `"Doğrulama bölmesindeki alt kümeler M1-a açısından seçim sonrasıdır (kart §1)."` |
| `writer_file`, `writer_sha256` | `generator/write_strata_summary.py` ve SHA'sı |

Test ve kalibrasyon için özet yalnız sayım içerir; bu, raporun kopyası olmasından gelir.

## 3. Z1b kilidi (`write_lock_z1.py --package Z1b --system S --dir runs/<S>_strata_v1 --card on_kayit/Z1B_KOSU_EKI.md --gate TEXT --decisions TEXT [--open-item TEXT]... [--dry]`)

Kilit anahtarları (`ZKEYS`; tam küme):

| Anahtar | Değer |
|---|---|
| `locked_at`, `scope` | Z1c ile aynı biçim. scope: `"Z1-b değerlendirme katmanları"` |
| `package`, `system`, `source_v8` | `"Z1b"`, sistem, IEEE14 null / IEEE39 `"88d748d4"` |
| `dir`, `files`, `n_files` | koşu klasörü, 6 dosyanın SHA haritası, 6 |
| `producer_code_file`, `producer_code_sha256` | `generator/strata_ids.py` |
| `auditor_code_file`, `auditor_code_sha256` | `generator/audit_strata.py` |
| `codetest_file`, `codetest_sha256`, `codetest_report_file`, `codetest_report_sha256` | `generator/code_test_strata.py` ve `runs/strata_codetest_<ilk8 üretici sha>/report.json` |
| `selftest_file`, `selftest_sha256` | `generator/selftest_audit_strata.py` |
| `audit_verdict`, `audit_n_checks`, `audit_failed`, `audit_warnings` | audit.json'dan: `"PASS"`, sayı, `[]`, uyarı listesi (metin) |
| `rows_total` | report.json'dan |
| `k4` | report.json K4 düğümünün kopyası |
| `points_files` | iki `points.json` için {göreli yol: SHA} |
| `constants_file`, `constants_sha256` | S-b koşu klasöründeki `constants.json` |
| `lock_files`, `n_lock_files` | kaynak kilitler: {yol: SHA}, 5 |
| `summary_file`, `summary_sha256` | özet yolu ve SHA'sı |
| `summary_writer_file`, `summary_writer_sha256` | `generator/write_strata_summary.py` |
| `plan_file`, `plan_sha256` | `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` |
| `card_file`, `card_sha256` | `on_kayit/Z1B_KOSU_EKI.md` |
| `card_def_file`, `card_def_sha256` | tanım kartı; SHA == pin |
| `gate`, `decisions`, `open_items` | boş olmayan metin, boş olmayan metin, liste |
| `writer`, `writer_sha256` | `generator/write_lock_z1.py` |

Yazıcının ön denetimleri; biri tutmazsa hiçbir şey yazılmaz:
- klasörde tam 6 dosya bulunur;
- audit.json `pass_` true, `delivery_verdict` true, `groups_spec` `"all"`, başarısız denetim yok, `code_sha256` == diskteki denetçi SHA'sı;
- manifest `code_sha256` == diskteki üretici SHA'sı (P-3);
- manifest `card_sha256` == pin;
- report.json `rows_total` IEEE14'te S-a 14.400 / S-b 115.262, IEEE39'da 14.400 / 116.800;
- özet dosyası var ve içeriği §2 ile tutarlı (`run_files` == `files`; `k4`, `counts`, `counts_l3` ve `rows_total` report.json'la aynı);
- `points_files` SHA'ları manifest ve ana kilitteki değerlerle aynı;
- `constants_sha256` == Sb kilidindeki değer;
- `lock_files` diskle aynı;
- kod sınaması raporu `all_pass` true ve `code_sha256` == üretici SHA'sı.

## 4. Doğrulayıcı (`verify_lock_z1.py --package {Z1a,Z1c,Z1b,all} --require …`)

`--require` simgeleri `Z1b:ieee14` ve `Z1b:ieee39`. `all` artık Z1b kilitlerini de bulur ve doğrular (kilit yoksa ve require'da değilse atlanır). Denetim kodları:

- **Z0 yapı:** ZKEYS anahtar kümesi ve tipleri; package `"Z1b"`; sabit yollar; card_file == `on_kayit/Z1B_KOSU_EKI.md` TAM (tanım kartı ve diğer kartlar reddedilir); card_def SHA == pin; gate ve decisions boş değil.
- **Z1 klasör:** kilitteki files == diskteki bütün dosyalar (tam 6; fazla, eksik ya da alt klasör yok); SHA'lar tutar.
- **Z2 denetim:** audit.json `pass_` true, `delivery_verdict` true, `groups_spec` `"all"`, başarısız yok, her denetim `pass_` true. `code_sha256` == kilit `auditor_code_sha256`. Kilitteki audit_* alanları audit.json'la birebir aynı.
- **Z3 üretim:** report.json `card_sha256` == pin; `rows_total` == kilit == kart §6 toplamları; k4 == kilit `k4`; manifest `code_sha256` == kilit `producer_code_sha256` (P-3).
- **Z4 manifest:** manifest'in dosya haritası (manifest hariç) diskle aynı; manifest'teki kaynak SHA'ları (points, constants, kilitler) kilidin `points_files`/`constants_sha256`/`lock_files` alanlarıyla birebir aynı.
- **Z5 kayıtlı SHA:** points, constants, lock_files, plan, card, card_def, codetest, codetest raporu, selftest ve özet yazıcısı SHA'ları diskle aynı. Codetest raporunda `all_pass` true ve yolu `runs/strata_codetest_<ilk8 producer_code_sha256>/report.json`.
- **Z6 özet:**
  - özet dosyası var ve SHA'sı == kilit;
  - anahtar kümesi §2'deki tam kümeyle aynı;
  - `run_files` == kilit `files`;
  - `k4`, `counts`, `counts_l3`, `rows_total` == report.json;
  - `card_def_sha256` == pin; `annex_sha256` == kilit `card_sha256`;
  - `audit_verdict` `"PASS"`.
- **Z7 kod kayması:** üretici, denetçi, kilit yazıcısı ya da özet yazıcısı diskte değişmişse yalnız UYARI.

Kimlik alanları (system, source_v8) Z1c'deki K6 kuralına göre denetlenir.

## 5. Sınama

- **Çalışan A:**
  - `test_write_lock_z1.py`'ye Z1b vakaları eklenir: sentetik tam koşu klasörü (geçici dizin, repoda değil), özet yazımı, kilit yazımı ve her ön denetim ihlalinde yazmama.
  - Mevcut Z1a ve Z1c vakaları aynen geçmelidir.
- **Çalışan B:**
  - Doğrulayıcının öz-sınamasına Z1b eklenir: sentetik geçerli kilit PASS verir; her Z0–Z6 bozması yakalanır.
  - Mevcut Z1a ve Z1c kilitleri gerçek repoda aynen doğrulanır: `--package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39` çıkış 0. Beklenen uyarılar yalnız iki Z1a [K7] ve araç değiştiği için Z1c [K7] uyarılarıdır.
- Gerçek val/cal/test verisi açılmaz. Sentetik klasörler scratchpad'de kurulur.

## 6. Ek (kilit araçları gate'i B-1/R-1, 13 Kasım 2026): denetimin okuduğu baytlara bağ

Z1a/Z1c emsali (`write_lock_z1.py` audited_shas): `audit_access_log.jsonl` içinde `role == 'audit-read'` olan ve koşu klasörüne çözülen girdiler (yol `--root`'a göreli ya da mutlak) TAM olarak {strata_ids.npz, report.json, manifest.json, access_log.jsonl} dosyalarını kapsamalı; her dosya için kayıtlı SHA tek ve diskteki SHA'ya eşit olmalı (çelişen yinelenen SHA reddedilir).
- §2 özet yazıcısı ve §3 kilit yazıcısı: ön denetime eklenir; tutmazsa yazılmaz.
- §4 doğrulayıcı Z2: aynı kural, kilidin `files` SHA'larıyla karşılaştırılır.
- Z5/Z7 ayrımı: SERT (Z5) codetest, codetest raporu, selftest, özet yazıcısı; YALNIZ UYARI (Z7) üretici, denetçi, kilit yazıcısı.
