# Z1-d A6 taban koşu eki: IEEE39 (yalnız eğitim, grup korumalı kat dışı)

**Durum:** DONDURULDU v1.0, 15 Kasım 2026 (ek gate'i tur 1 koşullu PASS; R-1…R-6 aynen uygulandı; kullanıcı onayı: dondurma, koşu ve makine teyidi, 15 Kasım 2026). Ek gate'inden geçince ve kullanıcı onaylayınca `on_kayit/Z1D_TABAN_KOSU_EKI_IEEE39.md` olarak dondurulur. U-0 (a) yalnız iki dosyanın (taban kartı ve IEEE14 koşu eki) dondurulmasını kapsar; bu üçüncü dosyanın dondurulması ve koşunun başlatılması ayrı kullanıcı onayı ister (bkz. "Dayanak").

**Dayanak:**
- Kart `on_kayit/Z1D_TABAN_KARTI.md` (`5a4cc30bc54a5325…`); plan `plan_taslak/Z1D_A5A6_PLANI.md` v0.2 (`00b40ca3…`), §3 A6 madde 3–4 ve B9.
- Emsal: dondurulmuş IEEE14 eki `on_kayit/Z1D_TABAN_KOSU_EKI.md` (`8824e184…`). Bu ek onun IEEE39 uyarlamasıdır; farklar §7'de listelenir.
- Kullanıcı kararları [K]:
  - U-0 ve U-A6-1…4 (14 Kasım 2026).
  - "Önce IEEE14, sonra karar" (15 Kasım 2026).
  - IEEE14 sonucundan sonra "Yes, prepare annex" (15 Kasım 2026): ek hazırlanır. Dondurma ve koşu onayı ek gate'inden sonra ayrıca sorulur.
- Ön koşul [S]: IEEE14 taban koşusu sonuç gate'i PASS (DURUM 15 Kasım B8; commit `1ad84cf`). Plan U-0 (b)'nin "IEEE39 yalnız IEEE14 sonuç gate'i PASS'ten sonra" koşulu sağlanır.
- Kod: commit `7298a66`, kod gate'i PASS; IEEE39 kod sınaması `runs/baseline_codetest_c39bdae5/ieee39_g01/` (üretici rc 0, AUDIT PASS).
- TDS yoktur. Veri yayımı yoktur. Kilit yazılmaz (U-A6-4).

## 1. Sabitler [S] (adım 1'de diskle eşleşmeli)

| Dosya | SHA-256 |
|---|---|
| `generator/baseline_z1.py` | `c39bdae505f0fd0c4619c0df9c061d239f373f82ad836ea96d551cc4a9b380e0` |
| `generator/audit_baseline_z1.py` | `79a1ae7b22aa5cf7166f3d5c2760940984cb52563698ec4269bc52893103ceda` |
| `generator/selftest_audit_baseline_z1.py` | `e47b197410235eec0eec2c4c22aa0f5ff37ba5b5af0aa1047714862f84590e0c` |
| `generator/audit_static.py` (içe aktarılır) | `f8f0b6edaef1292ab1ef81f6beaa282d105f30976491c5e88f7d3440b18ce3ce` |
| `generator/export_graph.py` (içe aktarılır) | `ca53d953002fdbeabf35938494971643a8b5dcf12d0adcf30c5ddefc36bf7bcc` |
| `generator/audit_static39.py` (IEEE39'da `hx` kaynağı; kart §3) | `b319a6398a13c30375dce1444d4374d2fa93121dd63832a80559ba288191f337` |
| `runs/gate_betikleri/z1d_peak_run.py` (bellek ölçer) | `a46e443b3ee307cbc0bcb9d4da63d1cf6974b9909f6acab675d15b7737788771` |
| `on_kayit/Z1D_TABAN_KARTI.md` | `5a4cc30bc54a5325d9ada011481a1c9ee3f1ec6d69f06def6598a2214e79072a` |
| `on_kayit/Z1D_TABAN_KOSU_EKI.md` (IEEE14 eki, emsal) | `8824e18433d698054330eb39ea41a106fbdb6fc90f5cab612c8b7862587f6f4d` |
| `plan_taslak/Z1D_A5A6_PLANI.md` | `00b40ca3e55fc5a0aa973f7488ec2f63c5a8a52391ce7be6da272687ccf8afb7` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json` (git dışı) | `a4c1f48324b36f3f63266fbc9dfd045c78ca0da3b61479f966ca28e4172468b3` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json` (git dışı) | `ecfa92825dac4330b18c5c84841a2adfa83cd2ecef841d4e9ea9ac103feea269` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json` (git dışı) | `e4841f8cccbafa529a5a2fbf35ee2a678b3c78a248f3e9bdcd205027e768d9f7` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json` (git dışı) | `2e18114a9299759943d6a9a2261dd882cc848c451d9b9379a7b35ee2b175bc7c` |
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1d_88d748d4.json` (git dışı) | `20dfe725e3f359579a5add2d4115c9b4a24469449ea44c4adaaca2cc39acd07b` |
| `feature_schema_ieee39_1.3.0.json` | `a0c2fe83c0293960b15a719a28ed51943cb94431e2095dd929ca4ff6c425c7fb` |
| `runs/ieee39_static_b_88d748d4/constants.json` (git dışı) | `3f81da848b46c3285cb1880c6072f88aac2a298f3e2c035a153838d7fe59bb43` |
| `runs/ieee39_strata_v1/report.json` (git dışı) | `5a67dddeeddfb4e5158d86d7ef250906b74f6f240dab7d098bf1ecd45395f879` |
| `runs/ieee39_join_v1/report.json` (git dışı) | `0ba2a99d56c6b724bf17023a8f58b4532959de6ac17b557daa522b4288eb66f0` |
| `runs/ieee39_localization_v1/report.json` (git dışı) | `c07b6e35843e83eda0af206a4bd4910f9b65ac1a48a365ca76fd7c37c5f453e8` |

Bu tabloya ek olarak, dondurulmuş bu ekin kendi SHA'sı da adım 1'de sınanır (değeri DURUM'daki dondurma kaydından alınır). Kayıt ve yerelleştirme grup dosyalarının SHA'larını üretici ve denetçi kendileri sınar: Sa39/Sb39/Z1c kilitlerine karşı (kart §2.1). `constants.json`'un SHA'sı Sb39 kilidiyle, strata raporununki Z1b kilidiyle eşleşmelidir. Git dışı dosyalar için git durumu sınaması bir şey göstermez; bu dosyalar yalnız buradaki SHA'larla bağlanır.

## 2. Ortam, donanım, bütçe (ML sözleşmesi §6; kart §7; IEEE39 S5 kuralı)

- `M=E:/1001 projesi 2026/ip2_faz0_sse_fdia_dos/.venv-m1/Scripts/python.exe`, her zaman `-B`. Beklenen sürüm satırı: `3.12.10 2.3.5 1.7.2 1.17.0` (Python, numpy, scikit-learn, scipy).
- Ortam: `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1` (S5: BLAS = 1), `PYTHONUTF8=1`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONIOENCODING=utf-8`. Tek süreç; koşu süresince başka büyük iş yok (kural 7).
- Donanım: Mk1 (Windows 11, bu makine); git: `git -c safe.directory="$(pwd -W)"`.
- **Bellek sınırı:** S5 ve kart §7'deki 6 GB = 6.000.000.000 bayt (SI).
  - Üretici: `--mem-limit-gb 5.5` (birimi GiB: 5,5 GiB = 5.905.580.032 bayt < 6e9).
  - Denetçi: `runs/gate_betikleri/z1d_peak_run.py --limit-bytes 6000000000`; aşımda çıkış 7.
  - Beklenen tepe [Ö, ek gate'i kestirimi]. Model: tepe ≈ O + a·n·D (n = T1 satırı; D = V-full−topo sütun sayısı, IEEE14 384, IEEE39 962; `manifest.json` `n_features`).
      - Üretici ≈ 2,8e9 bayt. IEEE14 kod sınaması (1,57e8 bayt, n = 2.163) ve tam koşu (1,17e9 bayt, n = 77.797) a ≈ 35 bayt, O ≈ 1,28e8 bayt verir. Model IEEE39 kod sınamasını 2,02e8 bayt öngörür; ölçülen 1,99e8 bayt (`runs/baseline_codetest_c39bdae5/ieee39_g01/manifest.json`). IEEE39 tam koşu ≈ 1,28e8 + 35 × 78.704 × 962 ≈ 2,8e9 bayt; 5,5 GiB sınırına pay ≈ 2,1 kat.
      - Denetçi ≈ 3,8e9 bayt. IEEE14 kod sınaması denetçisi 1,57e8 bayt (ek gate'inin scratch ölçümü, `z1d_peak_run.py`) ve tam denetçi 1,58e9 bayt a ≈ 49 bayt, O ≈ 1,17e8 bayt verir. Model IEEE39 kod sınaması denetçisini 2,20e8 bayt öngörür; gate ölçümü 2,21e8 bayt. IEEE39 tam denetçi ≈ 3,8e9 bayt; 6e9 sınırına pay ≈ 1,6 kat.
      - Tam koşu / kod sınaması oranının (IEEE14'te ≈ 7,5) doğrudan uygulanması IEEE39'da tepeyi düşük kestirir; IEEE39 kod sınamasında sabit pay daha küçük bir kesirdir.
- **Zaman bütçesi:** üretici `--time-budget-s 172800` (48 sa).
  - Gerekçe [S]: Kod sınaması 2'de IEEE39 alt kümesi (g0, g1; 2.189 T1 satırı) şu süreleri verdi (`runs/baseline_codetest_c39bdae5/ieee39_g01/manifest.json` `elapsed_s`, `report.json` `timing_s`):

    | Bileşen | Süre (s) |
    |---|---|
    | Üretici, toplam | 729,4 |
    | Öğrenilmiş T1 | 505,7 |
    | T2 | 218,4 |

  - Gerekçe [S], devam: IEEE14'te tam koşu / kod sınaması oranları şöyleydi:
    - T1: 11.206 / 220,8 = ×50,8.
    - T2: 6.623 / 46,0 = ×143,9.
    - Satır oranı ×36 (`runs/ieee14_baseline_v1/report.json` `timing_s`; `runs/baseline_codetest_c39bdae5/ieee14_g23/report.json`).
  - [Ö] IEEE39'da satır oranı aynıdır (78.704 / 2.189 = ×36,0). Bileşen başına aynı oranlar uygulanır:
    - T1: 505,7 × 50,8 ≈ 25.700 s.
    - T2: 218,4 × 143,9 ≈ 31.400 s.
    - Toplam ≈ 57.300 s ≈ 15,9 sa.
  - [Ö] Kart §7'deki 'tam koşuya ölçeklenmiş değer' olarak 24 sa alınır. Bileşen başına IEEE14 oranlarıyla ölçekleme 15,9 sa verir. T2'nin satır sayısıyla büyüme üssü IEEE14'te ≈ 1,39'dur; IEEE39'da ≈ 1,57'ye çıkarsa ölçeklenmiş toplam 24 sa olur (T2 ≈ 218,4 × 36^1,57 ≈ 60.500 s). IEEE39'da REF dışı bara sayısı 38 (IEEE14'te 13), özellik sayısı 962'dir (IEEE14'te 384); T2 belirsizliğin ana kaynağıdır. 24 sa, kod gate'inin bağımsız ölçeklenmiş kestirimi 14–26 sa aralığının içindedir (DURUM 15 Kasım B6); IEEE14 ekinde de aralığın üst ucu alınmıştı.
    - Kart §7 kuralı: 2 × 24 sa = 48 sa = 172.800 s. Bu bütçe T2 büyüme üssü ≈ 1,8'e kadar yeterlidir.
  - Bütçe duvar saatiyle işler; uyku süresi de bütçeden düşer. Adım 1'den önce kullanıcıdan şu teyit alınır ve adım 1 günlüğüne yazılır: makine koşu boyunca açık ve prize bağlı kalır, uykuya geçmez, yeniden başlatılmaz (Windows Update dahil); kök ajanın oturumu koşu bitene kadar açık kalır. Ajan güç, uyku ya da güncelleme ayarlarını değiştirmez.
  - Denetçi için ayrı bütçe yoktur; beklenen süre dakikalar–1 saat [Ö]. IEEE14 tam denetçisi 162 s sürmüştü. 3 saati aşarsa durulur ve kullanıcıya gidilir.
- **Ara kayıt yoktur.** Geç bir çöküş `_v2` adı ve yeni kullanıcı onayı ister (U-0 kapsam dışı).
- **Sorumlu:** kök ajan.

## 3. Komutlar

Bütün komutlar E: deposunun kökünden (cwd = depo kökü), Git bash'te çalıştırılır. §2'deki ortam değişkenleri önce aynı kabukta `export` edilir. `M` boşluk içerdiğinden her yerde `"$M"` yazılır; doğrulayıcılar da `"$M" -B` ile koşulur. `--proj-root` kullanılmaz.

`OUT=runs/ieee39_baseline_v1`. Bütün günlükler `OUT` dışında, `runs/ieee39_baseline_v1_<adım>.log` adıyla tutulur. Her komut, adım 1'deki SHA, git ve dışlama sınamaları dahil, önce bir `KOMUT:` satırıyla, sonra bir `CIKIS <kod>` satırıyla günlüğe yazılır (IEEE14 sonuç gate'i N-1).

0. **Ön commit** (U-0 (c)):
   - Adım 1'den önce tek yerel commit'te şunlar commit edilir: dondurulmuş ek `on_kayit/Z1D_TABAN_KOSU_EKI_IEEE39.md`, taslağı `plan_taslak/Z1D_TABAN_KOSU_EKI_IEEE39.md` ve DURUM.
   - Adım 1 günlüğüne `git rev-parse HEAD` yazılır.
   - Adım 1 günlüğüne `git -c safe.directory="$(pwd -W)" diff --quiet 7298a66 HEAD -- generator/ verify_locks.py` çıkışı da yazılır; bu çıkış 0 olmalıdır.
1. **Ön denetim** → `runs/ieee39_baseline_v1_adim1.log`. Hepsi geçmeli, aksi hâlde üretici koşulmaz ve kullanıcıya gidilir:
   - ortam değerleri ve sürüm satırı;
   - dört doğrulayıcı (plan R-4) çıkış 0:
     - `verify_locks.py`;
     - `generator/verify_locks39.py --require sb`;
     - `generator/verify_lock_graph.py --require ieee14,ieee39`;
     - `generator/verify_lock_z1.py --package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14,Z1b:ieee39,Z1d:ieee14,Z1d:ieee39` (6 beklenen uyarı);
   - §1'deki bütün SHA'lar ve dondurulmuş ekin SHA'sı diskle eşit (anahtar ve 12 karakter günlüğe);
   - `git status --porcelain -- generator/ on_kayit/ plan_taslak/Z1D_A5A6_PLANI.md runs/gate_betikleri/z1d_peak_run.py feature_schema_ieee39_1.3.0.json` çıkış 0 ve boş;
   - `OUT` yok (olumlu "OUT yok" satırı);
   - `git check-ignore -v --no-index runs/ieee39_baseline_v1/oof_t1.npz runs/ieee39_baseline_v1/report.json` her iki yol için `.git/info/exclude:22`'yi gösterir.
2. **Üretici:**

   ```bash
   L=runs/ieee39_baseline_v1_konsol.log
   echo "KOMUT: \"$M\" -B generator/baseline_z1.py --system ieee39 --out $OUT --groups all --time-budget-s 172800 --mem-limit-gb 5.5" > "$L"
   echo "BASLA $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$L"
   "$M" -B generator/baseline_z1.py --system ieee39 --out "$OUT" --groups all --time-budget-s 172800 --mem-limit-gb 5.5 >> "$L" 2>&1
   echo "CIKIS $?" >> "$L"
   echo "BITIS $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$L"
   ```

3. **Denetçi** (yalnız üretici `CIKIS 0` ise):
   - Aynı biçimde koşulur: `L=runs/ieee39_baseline_v1_audit.log` ve komut `"$M" -B runs/gate_betikleri/z1d_peak_run.py --limit-bytes 6000000000 -- generator/audit_baseline_z1.py "$OUT" --system ieee39 --groups all`.
   - `--code-test`, `--skip-*`, `--n-boot` kullanılmaz; `delivery_verdict` true olmalıdır.
   - Denetçi süresi BASLA satırından ölçülür. 3 saat içinde CIKIS satırı yoksa süreç durdurulur ve kullanıcıya gidilir.
4. **Sonuç gate'i** (bağımsız gate-reviewer; uygulayan yapmaz). `OUT`'a yazmaz. Denetler:
   - §5 ölçütünün her alanı;
   - denetçi `audit.json`'un tam kip olduğu: `delivery_verdict` true, 72 grup, sahte grup yok;
   - `access_log.jsonl` ve `audit_access_log.jsonl` hijyeni: yalnız 72 eğitim grubunun kayıt ve yerelleştirme dosyaları ve izinli üyeler; karma ve val/cal/test dosyası yok;
   - K-SHUF AUC ≤ 0,55;
   - B-J 700 kırpma sayısı ve eşikleri;
   - tepe bellek ve süre;
   - IEEE39 gizlilik katmanının kart §5'e uygun raporlandığı (`Z1D_TABAN_KARTI.md:172`): `report.json` `layer_notes` anahtarları tam olarak {`stealth_pass_cal`, `stealth_pass_old`} (ilki 'birincil', ikincisi 'ikincil' notuyla); K-SHUF dışındaki yedi T1 kolunun her birinde `layers.stealth_pass_cal` ve `layers.stealth_pass_old` var; `stealth_pass_cal = −1` hücresi dahil katman hücreleri denetçinin kayıtlardan bağımsız kurduğu hücrelerle `metrics_strata` denetiminde sınanır (`audit_baseline_z1.py:1079-1081`) ve bu denetim PASS;
   - rapordaki bütün sonuçların [E] olarak, yalnız eğitim kat dışı sunulduğu.

   Gate ayrıca birkaç kolun T1 AUC'sini `oof_t1.npz`'den bağımsız olarak yeniden hesaplar (IEEE14 emsali).
5. **DURUM ve commit** (U-0 (c)):
   - Bütün çıktı ve günlük SHA'ları DURUM'a yazılır.
   - `OUT`'un tamamı git dışıdır (`.git/info/exclude:22`; plan §3 A6 madde 3: "IEEE39 klasörü git dışında kalır"). Bu yüzden yalnız DURUM commit edilir.
   - Günlükler git dışıdır (`.gitignore:5`).
   - IEEE39 çıktılarının kanıt değeri DURUM'daki SHA'lara ve E: diskteki klasöre dayanır (IEEE39 verisinin genel düzeni).
6. **Kullanıcıya özet:**
   - yalnız eğitim, kat dışı [E] sonuçlar;
   - IEEE14 ile yan yana karşılaştırma;
   - gerçek süre ve tepe bellek;
   - IEEE14'teki M-MASK kısayolu gözleminin IEEE39'da da görülüp görülmediği.

## 4. Durdurma tablosu (U-0 durma koşulları (3)–(6) ile birlikte)

| Durum | Anlam | Yol |
|---|---|---|
| Adım 1'de herhangi bir eşleşmeme ya da sıfır dışı çıkış | sabit, git ya da kilit zinciri tutmuyor | üretici koşulmaz; kullanıcıya |
| Üretici 2 | argüman hatası ya da `OUT` var | kullanıcıya |
| Üretici 3 | kaynak veri kusuru (`SourceDefect`). Örnekler: dosya ya da npz üyesi yok; beklenen sayı tutmuyor (IEEE39: S-a 8.640, S-b 70.064, T2 70.064, dışlanan 7.696); `split`/`group_id`, record_id eşitliği ya da c_A–aile tutarsız; etiket biçimi ya da aile kuralı ihlali; NaN/inf; dof ≤ 0; K6 ön koşulu; 72 grup ya da band başına 24 tutmuyor. `OUT` oluşmadan durur. | kullanıcıya; komut, stderr ve kod SHA'sı DURUM'a |
| Üretici 4 | tutarlılık/kod kusuru (`Consistency`; B-J eşiği = 700 dahil) | kullanıcıya; düzeltme kod gate'i ve `_v2` ister |
| Üretici 5 | SHA/kilit uyuşmazlığı (`LockMismatch`): kart SHA'sı; `constants.json`, kayıt, yerelleştirme ya da strata dosyasının SHA'sı bağlayan `_88d748d4` kilidiyle uyuşmuyor ya da kilitte yok; ya da kilit dosyası/anahtarı yok. `OUT` oluşmadan durur. | doğrulayıcılar koşulur, sonra kullanıcıya |
| Üretici 6 | zaman ya da bellek bütçesi aşımı (kısmi çıktı kalabilir) | kullanıcıya; `_v2` ister |
| Üretici başka sıfır dışı çıkış (1 dahil) | yakalanmamış istisna. Buna `RuntimeError` hijyen koruması da dahildir (izin listesi dışı npz üyesi, eğitim dışı grup dosyası). `OUT` oluştuysa yarım klasör kanıt olarak kalır. | kullanıcıya; koruma tetiklendiyse U-0 durma (4) olarak DURUM'a |
| Konsol günlüğünde CIKIS satırı yok: kabuk ya da süreç CIKIS yazılmadan sonlandı (yeniden başlatma, oturum kapanması, uyku sonrası kesinti) ya da BASLA'dan 183.600 s (bütçe + 3 sa) sonra hâlâ CIKIS yok | üretici tamamlanmadı; bütçe denetimi tetiklenmedi | süreç varsa durdurulur; `OUT` varsa düzenlenmez ve kanıt olarak kalır; dosya ve günlük SHA'ları DURUM'a; kullanıcıya; `_v2` ister |
| Denetçi 1 | `audit.json` yazıldıysa FAIL. Yazılmadıysa ve günlükte `PEAK_WORKING_SET_BYTES` satırı da yoksa yakalanmamış istisna. | sonuç gate'i yine yapılır ve durumu sınıflandırır; kullanıcıya |
| Denetçi 2 | `audit.json` ya da `audit_access_log.jsonl` zaten var, argüman hatası ya da `z1d_peak_run.py` kullanım hatası | kullanıcıya; `--overwrite` yok |
| Denetçi `CIKIS 0`, ama günlükte `PEAK_WORKING_SET_BYTES` satırı yok ya da değer ≤ 0 | bellek ölçülemedi; §5 karşılanmaz | kullanıcıya |
| Denetçi 7 | bellek sınırı aşıldı | kullanıcıya |
| Denetçi süresi > 3 sa | beklenmeyen yavaşlık | durulur; kullanıcıya |

- Yeniden deneme yapılmaz; aynı klasöre yeniden koşulmaz. Sarmalayıcı betik hatası da buna dahildir: düzeltmeden önce kullanıcıya bildirilir.
- FAIL yolunda `OUT`'taki her dosyanın ve günlüklerin SHA'ları DURUM'a yazılır; `OUT` düzenlenmez.
- Koşu sürerken `generator/` ve `on_kayit/` dosyalarına dokunulmaz.

## 5. Sonuç ölçütü (GEÇTİ için hepsi)

- **Çıkışlar:** üretici `CIKIS 0`; denetçi `CIKIS 0`, `audit.json` `pass_` true ve `delivery_verdict` true; başarısız denetim yok.
- **Sayımlar** (kart §2.2; `runs/ieee39_join_v1/report.json` ve `runs/ieee39_localization_v1/report.json`):
  - T1 eğitim satırları: S-a 8.640 + S-b 70.064 = 78.704;
  - T2: 70.064;
  - S-b dışlanan: 7.696;
  - 72 grup, band başına 24; sahte grup yok.
- K-SHUF ROC-AUC ≤ 0,55.
- Hiçbir doğrulama, kalibrasyon ya da test değeri üretilmemiş; `access_log` yalnız eğitim.
- `audit.json`:
  - `mode` = {code_test: false, groups: "all", skip_refit: false, skip_bootstrap: false, n_boot: 1000};
  - `n_checks` 30 ve `checks` anahtarları tam olarak şu küme: environment, card, constants, outputs_present, locks_chain, rowset_counts, k6_preconditions, strata_k3k6, folds, oof_integrity, features_integrity, param_free_arms, decision_threshold_consistency, report_header_counts, decision_vs_report_thresholds, hp_trials, refit_fold0_b_j, refit_fold0_m_lr_full, refit_fold0_kshuf, metrics_core, metrics_fold, metrics_secondary, metrics_strata, metrics_bootstrap, metrics_t2, kshuf_auc, allowlist, seeds, manifest, access_log;
  - `failed_checks` []; hiçbir denetimde `skipped` ya da `skipped_report_equality` true değil;
  - `code_sha256` §1'deki denetçi SHA'sı; `card_sha256_expected` kart pini; `info.seconds` ≤ 10.800;
  - `warnings` sonuç gate'inde tek tek sınıflandırılır. IEEE14 tam koşusundaki ve IEEE39 kod sınamasındaki sınıflar şunlardı: 6 × 'manifest.json <dosya> SHA girdisi yok', 1 × 'access_log.jsonl: tanımlanamayan yol'.
- `report.json`:
  - `system` "ieee39"; `card_sha256` kart pini;
  - `full_run` true; `synthetic` false; `dev_pseudo_groups` false; `groups_spec` "all"; `n_bootstrap_groups` 72; `train_only` true;
  - `counts` alanları: `n_rows_T1` 78.704, `n_S_a` 8.640, `n_S_b` 70.064, `n_T2` 70.064, `n_excluded_S_b` 7.696, `expected_counts_checked` true.
- `manifest.json`:
  - `code.sha256` §1'deki üretici SHA'sı; `card.sha256` pin;
  - `imported_code` tam olarak iki anahtar: `generator/audit_static39.py` ve `generator/export_graph.py`; değerleri §1'deki SHA'lar. `generator/audit_static.py` üreticide modül yüklenirken içe aktarılır (`baseline_z1.py:34`), ama IEEE39 manifest'ine yazılmaz (`baseline_z1.py:43,1147`; `runs/baseline_codetest_c39bdae5/ieee39_g01/manifest.json`);
  - `seeds` = {outer_fold 20261110, inner_fold 20261111, model [20261110…20261114], search_seed 20261110, bootstrap 20261112, k_shuf 20261115};
  - `versions` 3.12.10 / 2.3.5 / 1.7.2 / 1.17.0; `threads` üçü de "1";
  - `full_run` true, `dev_pseudo_groups` false, `n_groups` 72;
  - 0 < `peak_mem_bytes` ≤ 6e9 (`peak_mem_gb` GiB'dir ve ölçüt değildir); `elapsed_s` ≤ 172.800; `time_budget_s` 172800.0 ve `mem_limit_gb` 5.5 (§3 adım 2 komutuyla aynı).
- Denetçi günlüğü: 0 < `PEAK_WORKING_SET_BYTES` ≤ 6e9.
- `OUT` içinde tam 9 dosya bulunur: `oof_t1.npz`, `oof_t2.npz`, `folds.json`, `hp_trials.jsonl`, `report.json`, `manifest.json`, `access_log.jsonl`, `audit.json`, `audit_access_log.jsonl`. Alt klasör yoktur.
- **Sonuçların düzeyi ve yönü ölçüt değildir** (betimsel [E]; kart §1). Kısa yol göstergeleri bulgu olarak kullanıcıya bildirilir, tanım değiştirilmez. Örnekler: M-MASK'ın öğrenilmiş kollara yakın çıkması; temiz satırlarda gerçekleşen yanlış alarmın %5'ten sapması.

## 6. Kanıt sınırı

- Bütün sonuçlar yalnız eğitim bölmesinde kat dışıdır ve [E]'dir; doğrulama/test iddiası taşımaz (kart §1). Test skoru yalnız M-39 ön kaydında, tek açılışta raporlanır (kart §5).
- Süre ve bellek kestirimleri [Ö]'dür; ölçülen değerler manifest'te.
- IEEE14 ile karşılaştırma betimseldir. İki sistemin satır kümeleri, şemaları ve gizlilik katmanları farklıdır (kart §2–§3, §5).

## 7. IEEE14 ekinden farklar

| Alan | IEEE14 eki | Bu ek |
|---|---|---|
| Sistem, `OUT` | ieee14, `runs/ieee14_baseline_v1` | ieee39, `runs/ieee39_baseline_v1` |
| Sabitler | IEEE14 kilitleri, şema, constants, strata/join/localization | `_88d748d4` IEEE39 kilitleri (Z1d dahil), `feature_schema_ieee39_1.3.0.json`, IEEE39 raporları; IEEE14 eki emsal olarak sabitlenir |
| Zaman bütçesi | 64.800 s (2 × 9 sa) | 172.800 s (2 × 24 sa) |
| Beklenen sayımlar | 77.797 / 8.640 / 69.157 / 69.157 / 8.603 | 78.704 / 8.640 / 70.064 / 70.064 / 7.696 |
| Dışlama | npz `.gitignore:37` | bütün klasör `.git/info/exclude:22` |
| Commit | `OUT` JSON/JSONL + DURUM | yalnız DURUM |
| Günlük biçimi | adım 1'de `rc` | her komutta `KOMUT:` ve `CIKIS` (N-1) |
| Gate ek denetimi | — | `stealth_pass_cal` birincil katman |
| Bellek ölçer, bellek sınırı, durdurma tablosu, §5 denetim kümesi | — | aynı |
