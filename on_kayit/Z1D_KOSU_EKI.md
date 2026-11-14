# Z1-d A4 koşu eki: birleştirme tablosunun üretimi (IEEE14, IEEE39)

**Durum:** dondurulmuş, 14 Kasım 2026. Ek gate'i (Opus) tur 1 BLOCK, proje terimiyle koşullu PASS (R-1…R-4 yalnız yürütme hatası; aynen uygulandı, yeniden gate gerekmez). Gate'li taslak `plan_taslak/Z1D_KOSU_EKI.md` v1.1, SHA `f4ab38662eee5f5d1a94dc9ee17330a635df77bf25eb3a00e20233d82d7553da`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır.

Bu ek dondurulmuş tanım kartı `on_kayit/Z1D_BIRLESTIRME_KARTI.md`'yi uygular (SHA `4209f6c071ae59f8664a4e59f9c2eab7f93d66f523a769c8263425b73d772b8d`). Ek tanım kartındaki hiçbir tanımı, okuma listesini ya da sayımı değiştirmez. Yalnız şunları sabitler:
- kod ve SHA'ları;
- komutlar;
- sonuç ölçütü;
- kilit yazımı.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dayanak ve onay

- **Plan:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1 (`bb7017af…`).
- **Kullanıcı kararları [K]:**
  - 12 Kasım 2026: A-Z1…A-Z10 için "Hepsi öneriyle uygun".
  - 14 Kasım 2026: "Evet, Z1-d'ye başla".
- **Kapılar [S, DURUM 14 Kasım]:**
  - Tanım kartı gate'i koşullu PASS verdi; kart `8a12c6d`'de donduruldu.
  - Kod gate'i BLOCK verdi. R-1…R-3 uygulandı ve R-4 kanıtı sunuldu (`afbb9e7`).
  - Kilit araçları gate'i tur 1'de BLOCK verdi (B-1: kilitte `counts` yoktu); delta gate PASS (`1cb6760`).
- **Kapsam ve hijyen:**
  - TDS yoktur. Kilitli dosya değişmez (kural 2). Veri yayımı yoktur (kural 6).
  - Test ve kalibrasyon dosyalarından yalnız tanım kartı §4'teki izin listesi okunur. Üretici bütün bölmelerde `structural-check`, denetçi test ve kalibrasyonda `count` rolünü kullanır.
  - Bu erişim M2-c ya da M-39'daki tek test açılışı değildir.
  - Rol düzeni (kod gate'i ek maddesi 4): üretici bütün veri dosyalarında `constants.json` dahil `structural-check`, yönetim dosyalarında `card`/`lock`; denetçi eğitim/doğrulamada `structural-check`, test/cal ve karma dosyalarda `count`. Denetçi her dosya için oturum başına bir günlük satırı yazar; oturum içindeki yeniden açılışlar yalnız günlüğe yazılmış alanları okur. Denetçi Sa kilidi listeliyorsa S-a `constants.json`'u da okur.
  - Kilit, bölme × aşama başına **yalnız sayımları** taşır; test ve kalibrasyon sayımları buna dahildir. AGENTS kural 1 sayıma izin verir.

## 2. Sabitlenen kod ve girdiler [S]

| Dosya | SHA-256 | Kilitten sonra değişirse |
|---|---|---|
| `generator/join_table.py` | `2eef1c37cb138ac132bc6c87b802c2533021519a400cfdbeb66c0e4456f0f0a9` | [D7] uyarı |
| `generator/audit_join.py` | `60670b60235d7d2dfee5799bdb00352db83db26b489d839ea2fd2152fc362a78` | [D7] uyarı |
| `generator/code_test_join.py` | `3c48bfececfa8b1263eb9006a3db5342d259f8d9d2d3cd50a7f248a3780d1a6e` | [D5] hata |
| Kod sınaması `runs/join_codetest_2eef1c37/report.json` (git'te, `-f`) | `f9cabaa9cec133017179525be25cd4dde90e57d046b03f3b186a760d8349f395` | [D5] hata |
| `generator/selftest_audit_join.py` | `a9928b3c735a665fe09c9e1a0474e5235dd0f239dfdfc7a7b3d098e47fb13c42` | [D5] hata |
| `generator/write_lock_z1.py` | `61952a555f00f1cc76849a5f7bb59d6545f2944841319ade3331ac929a988a95` | [D7] uyarı |
| `generator/verify_lock_z1.py` | `00d55a00d617efc51e351b72f810c951ee89bb67f76877ac32cd40689ff15112` | (kilitte yok) |
| `runs/gate_betikleri/test_write_lock_z1.py` | `f8587dc889d5e1fe27814339478a0a68b463a667b90891f219179175183fc1b8` | (kilitte yok) |
| `plan_taslak/Z1D_KILIT_SPEC.md` | `3a991e8570f5c28993ff6f4baf56e24bccd71a6aea3e388959411ddb8739031a` | (kilitte yok) |

**Girdi kilitleri** [S]. Üretici ve kilit araçları bu kilitleri içerikleriyle denetler; bu ek ön denetim için SHA'larını da sabitler.

| Kilit | IEEE14 | IEEE39 |
|---|---|---|
| ana | `e9f28266…` | `84c31cbf…` |
| Sa | `487ddb24…` | `a4c1f483…` (`_ek_Sa39_88d748d4`) |
| Sb | `8e7eff67…` | `ecfa9282…` (`_ek_Sb39_88d748d4`) |
| G | `0bc7866b…` | `a4c21519…` |
| Z1c | `f220d5d98f338f3676d8d36316fc1d10ee66555578a70cdefb42a9251612e7a2` | `e4841f8cccbafa529a5a2fbf35ee2a678b3c78a248f3e9bdcd205027e768d9f7` |
| Z1b | `c3d1fb5bce7071b6b2dca728fc1b72624a0b04e07a0a249f7080dbe4f8442f4a` | `2e18114a9299759943d6a9a2261dd882cc848c451d9b9379a7b35ee2b175bc7c` |

**Ortam:**
- Yorumlayıcı: C: `.venv-andes` (Python 3.12.10, numpy 2.3.5). Sistem Python'unda numpy yoktur.
- Aynı kabukta `export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8` verilir. Araçlar içe aktarılacaksa `-B` kullanılır.
- Komutlar E: deposunun kökünden, Git bash ile çalıştırılır.
- Aynı anda tek sistem koşulur (kural 7).

**Kilit araçlarının yükseltilmesi:**
- `write_lock_z1.py` `f7a697c0` → `61952a55`, `verify_lock_z1.py` `fe61c15c` → `00d55a00`, `test_write_lock_z1.py` `968b60ab` → `f8587dc8`. Eski sürümler `afbb9e7`'dedir.
- Bundan sonra beklenen doğrulayıcı uyarıları 6'dır: 2 Z1a [K7], 2 Z1c [K7], 2 Z1b [Z7]. Z1d kilitlerinde uyarı beklenmez.

## 3. Komutlar (önce IEEE14, sonra IEEE39)

`P=C:/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe`, `OUT=runs/${SYS}_join_v1`; `SYS` önce `ieee14`, sonra `ieee39`. Bütün git komutları `git -c safe.directory="$(pwd -W)"` (tırnaklı) önekiyle çağrılır ve her birinin çıkış kodu günlüğe yazılır.

1. **Ön denetim.** Çıktı `runs/${SYS}_join_v1_adim1.log`'a yazılır.
   - Günlüğün başına ortam değerleri ve `$P -c "import sys, numpy; print(sys.version.split()[0], numpy.__version__)"` çıktısı yazılır; çıktı `3.12.10 2.3.5` olmalı.
   - Dört doğrulayıcı tam komut satırlarıyla (`KOMUT:`) koşulur; hepsi çıkış 0 vermeli:
     - `$P verify_locks.py`;
     - `$P generator/verify_locks39.py --require sb`;
     - `$P generator/verify_lock_graph.py --require ieee14,ieee39`;
     - `$P generator/verify_lock_z1.py --package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14,Z1b:ieee39`. IEEE39 adımında `Z1d:ieee14` de eklenir. 6 uyarı beklenir.
   - Diskle eşleşmesi gerekenler:
     - §2'deki bütün SHA'lar ve girdi kilitleri (IEEE39 adımında ayrıca IEEE14 Z1d kilidi);
     - tanım kartı, plan ve dondurulmuş bu ek (DURUM'daki dondurma değeri).
     - Günlüğe her sabitin anahtarı yazılır.
   - Git ve klasör durumu:
     - `git status --porcelain -- generator/ on_kayit/ plan_taslak/ZENGINLESTIRME_PLANI_Z1.md plan_taslak/Z1D_KILIT_SPEC.md runs/gate_betikleri/test_write_lock_z1.py runs/join_codetest_2eef1c37/` çıkış 0 vermeli ve çıktısı boş olmalı.
     - `OUT` olmamalı; günlüğe olumlu bir "OUT yok" satırı yazılır.
     - `check-ignore -v --no-index` şunları dışarıda göstermeli. IEEE14: `$OUT/join_table.npz` (`.gitignore:35`). IEEE39: `$OUT/join_table.npz` ve `runs/ieee39_join_v1/report.json` (ikisi de `exclude:21`; klasör kuralı önce eşleşir) ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1d_88d748d4.json` (`exclude:11`). Ölçüt dışarıda gösterilmedir; bildirilen kaynak satırı günlüğe yazılır.
   - Ön denetimde herhangi bir eşleşmeme ya da sıfır dışı çıkış olursa üretici koşulmaz ve kullanıcıya gidilir.
2. **Üretici:** `$P generator/join_table.py --system $SYS --out $OUT --groups all > ${OUT}_konsol.log 2>&1; echo "CIKIS $?" >> ${OUT}_konsol.log`.
3. **Denetçi:** `$P generator/audit_join.py $OUT --system $SYS > ${OUT}_audit.log 2>&1; echo "CIKIS $?" >> ${OUT}_audit.log`.
   - `--groups`, `--overwrite` ve `--proj-root` kullanılmaz; audit-read yolları depoya göreli kalır.
   - Günlükler `OUT` dışında kalır.
4. **Sonuç gate'i.** Bağımsız bir gate-reviewer yapar, uygulayan yapmaz. `OUT`'a yazmaz; test ve kalibrasyon için yalnız sayımlara bakar. Denetledikleri:
   - §4'ün her alanı;
   - denetim adı kümesi ve sayısı: IEEE14 70, IEEE39 69 (`ext_fp_topology_proxy` yalnız IEEE14'tedir). Kilit araçları düşürülmüş bir denetimi yakalamadığı için bu denetim burada yapılır.
   - 6 audit-read dosyasının yeniden SHA'lanıp `audit_access_log` ile karşılaştırılması;
   - `report.json` ve `audit.json` sayımlarının hücre hücre karşılaştırılması;
   - eğitim gruplarında tablonun kendi koduyla yeniden türetilmesi (en az 2 grup; yapılabiliyorsa hepsi);
   - erişim rolleri ve test hijyeni;
   - `schema.json` notları (i)–(iii) ve IEEE14 eşleme etiketi (elle, makine denetimi yoktur);
   - manifest ve audit `code_sha256` değerlerinin §2 ile eşleşmesi.
5. **Kullanıcı onayı.** Sonuç gate'i PASS verdikten sonra kullanıcıya sayımlar, bulgular ve kod aşamasındaki üç hijyen olayı sunulur; test ve kalibrasyon için yalnız sayım verilir. Sonuç gate'i `join_table.npz`'yi yalnız `split == 'train'` maskesiyle okur. Kullanıcı açıkça onaylamadan kilit yazılmaz.
6. **Kilit.**
   - **(a) Kuru yazım (gerçek kök):** `$P generator/write_lock_z1.py --package Z1d --system $SYS --dir $OUT --card on_kayit/Z1D_KOSU_EKI.md --gate "<G>" --decisions "<D>" --open-item "<O1>" … --open-item "<On>" --dry > ${OUT}_adim6a.log 2>&1; echo "CIKIS $?" >> ${OUT}_adim6a.log`; CIKIS 0 olmalı. Komut gerçek klasörde bütün ön denetimleri ve audit-read bağını sınar, dosya yazmaz.
   - **(b) Prova (veri kopyalanmaz).** Kilit `on_kayit/` altına geri alınamaz biçimde yazıldığı için doğrulayıcı önce bir prova kilidinde koşar (Z1-b R-5 emsali).
     - `PK=<depo dışı, henüz var olmayan, Windows biçimli (C:/…) bir scratch yolu>`; `mkdir -p "$PK/on_kayit" "$PK/generator" "$PK/plan_taslak"`; `cp on_kayit/*.json on_kayit/*.md "$PK/on_kayit/"`; `cp generator/*.py "$PK/generator/"`; `cp plan_taslak/ZENGINLESTIRME_PLANI_Z1.md "$PK/plan_taslak/"`. `runs/` kopyalanmaz; prova kökünde veri yoktur.
     - (a)'daki komut `--dry` olmadan ve `--lock-dir "$PK/on_kayit"` eklenerek koşulur; çıkış 0.
     - `$P generator/verify_lock_z1.py --root "$PK" --runs-root "$(pwd -W)/runs" --package Z1d --require Z1d:$SYS` (IEEE39'da `--require Z1d:ieee14,Z1d:ieee39`); çıkış 0, Z1d kilitlerinde uyarı yok.
     - Hepsi tam komut satırları ve `CIKIS` satırlarıyla `${OUT}_prova.log`'a yazılır. Prova kaldıysa gerçek yazım yapılmaz, kullanıcıya gidilir. Prova kökü silinir ve bu DURUM'a yazılır.
     - [S, ek gate'i] Bu biçim (scratch `--root`, gerçek `--runs-root`) mevcut Z1b kilitleriyle sınandı: `--package Z1b --require Z1b:ieee14,Z1b:ieee39` çıkış 0.
   - **(c) Gerçek yazım:** (a)'daki komut `--dry` olmadan, `> ${OUT}_adim6.log 2>&1; echo "CIKIS $?" >> ${OUT}_adim6.log`. `--root` ve `--lock-dir` verilmez. `<G>`, `<D>` ve `<O…>` (a), (b) ve (c)'de karakter karakter aynıdır; ters tırnaksız düz metindir ve tek bir betik dosyasından verilir (çift tırnak içindeki ters tırnak komut çalıştırır).
   - Kilit adları: `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1d.json`, `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1d_88d748d4.json`.
   - **`<G>`:** "Z1-d <sistem> birleştirme tablosu sonuç gate'i (<model>, gate-reviewer, <tarih>, tur <n>): PASS; üretici çıkış 0; audit_join <n>/<n> PASS (audit.json SHA <ilk 12>…); satır 144000 (S-a 14400, S-b 129600); satır kümesi S-b <n>; DSA op 3100; kullanıcı onayı <tarih> '<söz>'; ek on_kayit/Z1D_KOSU_EKI.md (<SHA ilk 12>…)".
   - **`<D>`:** "Z1-d başlatma [K, 14 Kasım 2026] 'Evet, Z1-d'ye başla'; A-Z1…A-Z10 [K, 12 Kasım 2026] 'Hepsi öneriyle uygun'; tanım kartı on_kayit/Z1D_BIRLESTIRME_KARTI.md (4209f6c0…); veri yayımı kapsam dışı".
   - **`<O…>` maddeleri:**
     1. IEEE14 `features_primary` eşlemesi kimlikle değil, satır sayısı, `op_id` sonekinden temel/N-1 sınıfı ve op içi/aşamalar arası sabitlikle doğrulanmıştır; hat kimliği doğrulanmaz (kod gate'i B-1).
     2. `dsa_file ≥ 0` yalnız anahtarın varlığını gösterir; her dosyadaki 50 N-1 noktası G = 0'dır. DSA kapsamı ön kayıtta `G` ile süzülür.
     3. Test ve kalibrasyon göstergeleri ön kayıtlı tek açılıştan (M2-c, M-39) önce izlenmez.
     4. Kilit araçları tümüyle tutarlı bir sahteciliği ya da düşürülmüş tek bir denetimi yakalamaz; savunma sonuç gate'i ve DURUM'daki SHA kaydıdır.
     5. Denetçi uzantı denetimleri (`ext_noise_id_k`, `ext_parent_matches_id`, `ext_fp_topology_proxy`) kartta yoktur, verideki örüntüden gelir.
     6. Denetçi üreticinin .py SHA'sını diskten doğrulamaz (J7); P-3 bağını yazıcı ve doğrulayıcı kurar.
     7. Kod aşamasındaki üç hijyen olayı (DURUM 14 Kasım Z1-d A4 kodu girdisi): `features_primary` dizilerinin belleğe alınması, cal g0 geliştirme koşusu, eğitimde kayıt `topology_id` okuması; AGENTS kural 1 ihlali yok, kart §4/§7 ihlali var.
     8. Sonuç gate'inin engellemeyen notları; her biri ayrı madde.
   - Kilit SHA'sı DURUM'a yazılır. IEEE39 klasörü ve kilidi C: klonuna kopyalanır, SHA'lar karşılaştırılır.
7. **Son denetim.** Adım 1'deki dört doğrulayıcı yeniden koşulur ve `runs/${SYS}_join_v1_adim7.log`'a yazılır. `verify_lock_z1`'e `Z1d:ieee14` eklenir; IEEE39'dan sonra `Z1d:ieee39` de eklenir. 6 uyarı beklenir; Z1d kilitlerinde uyarı çıkmamalı. Günlüklerin (adım 1, konsol, denetim, 6a, prova, 6, adım 7) SHA'ları PASS yolunda da DURUM'a yazılır; günlükler git dışıdır (`.gitignore:5`).

**Sıralama ve git:**
- Dondurulmuş ek ve DURUM, IEEE14'ün adım 1'inden önce commit edilir.
- IEEE39'un adım 1'inden önce IEEE14'ün küçük dosyaları, kilidi ve DURUM commit edilir. Küçük dosyalar şunlardır: `files.json`, `schema.json`, `report.json`, `manifest.json`, `access_log.jsonl`, `audit.json`, `audit_access_log.jsonl`. npz git dışıdır; SHA'sı kilittedir.
- IEEE39 klasörü ve kilidi git dışında kalır.

## 4. Sonuç ölçütü

**GEÇTİ** için şunların hepsi gerekir:
- Üretici ve denetçi çıkış 0 verir.
- `audit.json`:
  - `pass_` true, `delivery_verdict` true, `groups_spec` "all", `failed_checks` [];
  - `n_checks` IEEE14'te 70, IEEE39'da 69 ve `checks` sayısına eşit; her denetimde `pass_` true; `skipped` anahtarı ya yoktur ya da false'tur (tam koşuda IEEE14 `ext_fp_topology_proxy` `skipped: false` taşır, `audit_join.py:634`; yazıcı `write_lock_z1.py:563` ve doğrulayıcı `verify_lock_z1.py:1210` aynı kuralı uygular);
  - `code_sha256` §2'deki denetçi SHA'sı, `card_sha256_expected` pin;
  - `totals` report.json ile eşit: `rows`↔`rows`, `in_row_set`↔`rows_in_row_set`, `dsa_rows`↔`rows_dsa_file_ge0`, `no_dsa_rows`↔`rows_dsa_file_neg` (`sa`↔`S-a`, `sb`↔`S-b`); `dsa_op_ids`↔`n_dsa_op_ids`;
  - `counts` report.json `counts` ile hücre hücre eşit: (bölme, aşama) kümeleri aynı; her hücrede `rows`↔`n_rows`, `in_row_set`↔`n_in_row_set`, `dsa_rows`↔`n_dsa_file_ge0`, `dsa_ops`↔`n_dsa_distinct_op_id`;
  - `warnings` [] (eğitim koşusunda boştu).
  - Denetim adı kümesi (N-1): IEEE14 (70): card constants locks source_files_sha pre_source_files pre_row_counts pre_split_group pre_record_id pre_points_union pre_alog_lines pre_graph_order pre_loc_order pre_strata_order pre_fp_rows ext_fp_topology_proxy pre_dsa_keys producer_files files_json_parse files_json_set files_json_sha files_json_kinds pre_design_counts ext_noise_id_k ext_parent_matches_id layout_keys layout_dtypes_shapes row_set row_order col_<kart §3 sırasıyla 21 sütun> ptr_records ptr_attack_log ptr_graph ptr_loc ptr_strata ptr_features_primary ptr_fp_stage_file ptr_dsa pre_in_row_set_iff report_present report_card_sha report_counts_rows report_counts_in_row_set report_counts_dsa_rows report_counts_dsa_ops report_hygiene manifest schema_columns schema_kinds producer_access_log own_access. IEEE39 (69): aynı küme, `ext_fp_topology_proxy` hariç.
- `report.json`:
  - `card_sha256` pin, `groups_spec` "all";
  - `n_table_rows` 144.000; `rows` S-a 14.400 / S-b 129.600;
  - `rows_in_row_set` IEEE14 S-a 14.400 / S-b 115.262, IEEE39 S-a 14.400 / S-b 116.800;
  - `rows_dsa_file_ge0` S-a 12.400 / S-b 111.600; `rows_dsa_file_neg` S-a 2.000 / S-b 18.000;
  - `n_dsa_op_ids` 3.100;
  - `preconditions.passed` true ve `preconditions.expected_counts_checked` true.
- `manifest.json`: `code_sha256` §2'deki üretici SHA'sı; `card_sha256` pin; `groups_spec` "all"; `python` "3.12.10", `numpy` "2.3.5".
- `files.json`: 847 girdi; tür sayıları `dsa_labels` 2, `points` 2, `records_a` 120, `records_b` 120, `attack_log` 120, `graph` 240, `loc` 240, `strata` 1, `features_primary` 2 (dosyadaki girdi sırası bu sıradan farklıdır).
- `OUT` içinde tam 8 dosya bulunur; alt klasör yoktur.

**Durdurma.** Sıfır dışı her çıkışta koşu durur.
- Yeniden deneme yapılmaz, aynı klasöre yeniden koşulmaz ve kullanıcıya bildirilir. Bir sarmalayıcı betik hatası da buna dahildir: düzeltmeden önce kullanıcıya bildirilir (Z1-b IEEE14 N-1 emsali).
- IEEE14'te durdurma olursa IEEE39 başlamaz.

| Araç ve çıkış | Anlam | Yol |
|---|---|---|
| Ön denetim (adım 1) eşleşmemesi ya da çıkış ≠ 0 | sabit, git ya da kilit zinciri tutmuyor | üretici koşulmaz; kullanıcıya |
| Üretici 1 | `--out` var ya da yasak konumda (`SystemExit`), izin listesi/yazma koruması (`RuntimeError`) ya da yakalanmamış istisna; `OUT` oluştuktan sonraki istisna yarım klasör bırakabilir, yarım klasör kanıt olarak kalır | kullanıcıya |
| Üretici 2 | argparse hatası | kullanıcıya |
| Üretici 3 | `SourceDataDefect`: kart §5 ön koşul ihlali; hiçbir şey yazılmaz, `access_log` da yazılmaz | kullanıcıya. Komut, stderr ve kod SHA'sı DURUM'a yazılır. |
| Üretici 4 | `ConsistencyDefect` (kod kusuru) | kart §8: düzeltme, kod gate'i, `_v2` |
| Üretici 5 | `LockMismatch` | doğrulayıcılar koşulur, sonra kullanıcıya |
| Denetçi 1 | `audit.json` yazıldıysa FAIL; yazılmadıysa yakalanmamış istisna (rol koruması dahil) | kilit yazılmaz; sonuç gate'i yine yapılır ve FAIL'i kart §5/§8'e göre sınıflandırır: kod kusuru kart §8'e (kod gate'i, `_v2`), kaynak veri ya da uzantı denetimi bulgusu kullanıcıya gider. Denetim devre dışı bırakılmaz. |
| Denetçi 2 | `audit.json` ya da `audit_access_log.jsonl` zaten var, ya da argparse hatası | kullanıcıya; `--overwrite` kullanılmaz |
| Yazıcı ya da doğrulayıcı ≠ 0 | kilit reddedildi ya da kilit zinciri hatası | kullanıcıya; yazılmış kilit silinmez |

- FAIL yolunda kanıt kilitsiz bağlanır: `OUT`'taki her dosyanın ve günlüklerin SHA-256'ları sonuç gate'i metnine ve DURUM'a yazılır. `OUT` düzenlenmez.
- `_v2` notu: araçlar bugün yalnız `_v1`'i kabul eder. `_v2` için yeni bir koşu eki ve araçların gate'li güncellemesi gerekir.

## 5. Beklenen sayılar ve süre

- **Beklenen sayılar** [S, tasarım ve Z1-b/Z1-c kilitleri; eğitim entegrasyonu, iki araç bağımsız]: §4'teki değerler. Eğitim satır kümesi S-b IEEE14'te 69.157, IEEE39'da 70.064.
- **Süre [Ö]:** üretici ve denetçi her sistemde birkaç dakika sürer. Yalnız eğitim gruplarıyla yapılan koşu IEEE39'da yaklaşık 12 saniye sürdü.
