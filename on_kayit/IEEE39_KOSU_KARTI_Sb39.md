# IEEE39 koşu kartı: S-b39 (siber türevler; duman + üretim)

**Durum:** dondurulmuş, 8 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK, tur 2 PASS (gate'li SHA: Sa39 `ca71e27c…`, Sb39 `12e4a74e…`). Gate'ten sonra yalnız mekanik bir diff yapıldı: DURUM satır atıfları etiket metnine çevrildi, P_yavaş = P + (d_yavaş − d̄) × n_groups yazıldı, Sa39 §9'daki S-b komutuna `--sa-dir` eklendi. Bu diff sonrası taslak `plan_taslak/IEEE39_KOSU_KARTI_Sb39.md`, SHA `d99ac32b061b8423165a2e7d150b09c99df03bd14139f84da3d3a2a8cd97b14d`; bu dosya ondan yalnız bu durum satırıyla ayrılır. Kullanıcı kararı [K, 8 Kasım 2026, "Öneriler uygun"]; önerilerin hepsini kabul eder: §9'daki dört satırlı §4.1 listesi için tek "evet" ve %60 başlamama kuralı; duman N = 20; `butce_s` 3.600 s (S-a) ve 64.800 s (S-b); [A-1] (cal test dışı sayılır), [A-9], [A-13], [A-17] teyit edildi. Bu yüzden kartta "kullanıcı teyidi gerekir" ile işaretli bu maddeler [K]'dır. Açık kalan: S-b39 üretim koşusu için Windows Update duraklatması ya da yeni yazılı risk kabulü (P9). Onay ekinin `kosu_karti` alanı bu dosyayı gösterir.

**Kanıt etiketleri:** [R] rehber, [K] karar, [Ö] öneri, [S] ölçülmüş (dosya yolu), [E] keşif, [A] açık karar (kök `AGENTS.md` kural 4).

**Bağlayıcı kaynaklar** (SHA'lar E: ağacında yeniden hesaplandı [S]): `on_kayit/IEEE39_VERI_SOZLESMESI.md` (`35e7810f…`), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md` (`6ca1bb35…`), `on_kayit/EK_Sb_SIBER_TUREVLER.md` (`cec5d55b…`), `on_kayit/EK_S_STATIK_TEMIZ.md` (`567d7546…`), `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md` (`35e9f919…`). **Çelişkide sözleşme > Ek S-b**: Ek S-b IEEE14 metnidir (14 bara, 90 sensör, C2-R \|R\| ∈ {3,4}, D2 k ∈ {1,2}, eşik %5, K1 V ∈ [0,94; 1,06]); IEEE39 değerleri sözleşme §5–§6 ve A39-1/A39-2 kararlarındadır (sözleşme :328).

**IEEE14 emsali:** S-b (2 Kasım) 129.600 kayıt, 10.617 s, bütçe 8 sa (28.800 s), kestirim 1–2 sa [Ö]; `success = true`; C2-R kabulü %3,6, C3 %97,0 [S, `docs/DURUM.md:253`; Ek S-b :211]. Yürütme onayı ayrı bir ek dosyasıyla kaydedilmedi; kilit eki `decisions` yalnız A8/A9 tasarım kararlarını taşır [S, `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json`]. IEEE39'da onay eki fail-closed zorunludur (sözleşme :312; `static39.py:223-258`).

---

## 1. Amaç, kapsam, kanıt türü

- **Üretir:** S-a39'un 14.400 temiz kaydının her biri için 9 türev (C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3): **en çok 129.600 kayıt**; `feasible = 0` olanlar dışa aktarımdan düşer, kayıtlar silinmez (sözleşme :172, :86 madde 6; A39-6 (a) [K], :328). Ek olarak `features_primary.npz` (`feasible = 1 ∧ se_code = ok`), `attack_log*.jsonl`, `report.json`, `manifest.json`, `access_log.jsonl`.
- **IEEE39'a özgü [K] kararlar:** C2-R erişim |R| ∈ {8, 9, 10, 11} eşit olasılıkla (A39-1 (a)); D2 k ∈ {2, 4} (olasılık 2/3, 1/3), D2 durdurma eşiği %15 (A39-2 (c)); C3 K1–K6 IEEE39 uyarlaması ve `c3_rules39.json` (sözleşme §6.3); hedef bara kümesi slack hariç 38 bara; 12 sanal bara; `stealth_pass_cal` (sözleşme :279).
- **Yetkilendirmez / üretmez:** DSA ya da tespit modeli; test bölmesi istatistiği; C2-R/C3 kurgusunu ya da eşiklerini sonuca bakarak değiştirmek; "DSA kararını etkileyen saldırı payı" ([A-6]; yalnız betimleyici |ΔP̂_crit| yazılır, eşik tabanlı pay M-39'da) ve kritik makine kanal kümesi sayısı yorumu ([A-7], M-39 ön kaydına ertelendi); kilit eki `_ek_Sb39`'un kendiliğinden yazılması.
- **Kanıt türü:** üretilmiş veri ve kabul testleri [S, koşudan sonra]. Bu karttaki oranlar ve süreler kestirimdir: C2 kod sınaması, 180 pilot eğitim noktası [S, `runs/ieee39_static_codetest_1e2ab319/report.json`]. Bu sayılar bilimsel sonuç değildir.
- **Sınırlar (veri kartı ve rapora yazılır):**
  - σ ölçeklenmedi; medyan σ/|Pf| IEEE39'da %0,76, IEEE14'te %12,9 (A6 [K]; sözleşme :49, :277); sistemler arası tespit edilebilirlik iddiası yapılmaz (sözleşme :344).
  - Eski `stealth_pass` 209 kanalda temiz kayıtların ≈ %40'ında yanlış alarm verir [E, sözleşme :275]; kalibre olan `stealth_pass_cal`'dır.
  - C2-R kabul oranı düşük çıkabilir; sözleşme beklentisi kayıt başına ≈ %2–5 [E, :191]. Eğitim kod sınamasında 0,17 ölçüldü (`s_t10_c2r_acceptance`) [S]; duman ve üretim ne verirse raporlanır; **durdurma eşiği yoktur** (sözleşme :193; Ek S-b :93).

## 2. Ön koşullar (onay listesi; plan v4 §4 satır B4a/B4)

| # | Koşul | Durum / kanıt |
|---|---|---|
| P1 | **B2 ana kilit** yazılmış ve `verify_locks39.py --require main` geçmiş | Bekliyor |
| P2 | **S-a39 tamam:** `report.success = true`, `audit.pass_ = true`, S-a39 gate PASS, **kilit eki `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json`** `write_lock39 sa` ile yazılmış, `verify_locks39.py --require sa` geçmiş; **E: yedeği alındı ya da denetim düştü ve kullanıcıya bildirildi (plan §3(i)); zincir durmaz**. S-a39 klasörü belirsizse S-b39 durur (sözleşme :88 madde 8; `static39.py:659-690`) | Bekliyor (kart `IEEE39_KOSU_KARTI_Sa39.md`) |
| P3 | **C1 kod gate PASS** (`static_core39.py`, `c3_rules39.json`, `feature_schema_ieee39_1.3.0.json`) | PASS: tur 1 BLOCK, tur 2 BLOCK, tur 3 PASS; kod commit `26db5cc` (mesajında "kod gate tur 3 PASS") [S, `docs/DURUM "C1 kayıt düzeltmesi" kaydı "C1 kayıt düzeltmesi"]; diğer dosyaları aşağıdaki tablo kapsar |
| P4 | **C1′ kod gate PASS**; **S7 dondurulmuş** (T16 kuralı, `C_MAX_T16` = %1) | PASS [S, `docs/DURUM "C1′ kod düzeltmeleri: kod gate tur 1 BLOCK, tur 2 PASS" kaydı; `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md:3`; `static39.py:44`] |
| P5 | **C4 kod gate PASS** (`write_lock39.py` `e9a0435a…`, `code_test_static39.py` `9ba405cd…`, `verify_locks39.py` `f66204e1…`) | PASS [S, `docs/DURUM "C4 kod gate'i tur 2: PASS" kaydı] |
| P6 | **C2 sonuç gate PASS**, rapor SHA `0983fee7344d643ea053d3e73cc2cae47baf0a45d8e54cde97a34fba0a01eaaa`, 32/32 `all_pass`, sürüm8 `1e2ab319` | PASS [S, `docs/DURUM "C2 yeniden koşusu (C4 sonrası…)" kaydı]. Kod dosyaları değişirse bayatlar (`static39.py:218`, `:223-258`) |
| P7 | **C3: bu kart gate'ten geçmiş ve dondurulmuş** | Bekliyor |
| P8 | **§4.1 kullanıcı "evet"**: S-a39 kartı §9'daki dört satırlı **tek** metin (S-b39 duman ve S-b39 üretim satırları bu karta aittir); yanıt DURUM'a yazılır; ayrı ikinci onay istenmez [Ö; varsayılan] | Bekliyor |
| P9 | **Windows Update ≥ 20 Kasım'a kadar duraklatılmış ya da kullanıcının yazılı risk kabulü** (yalnız B4 üretimi; plan :68-69). 8 Kasım 16:33 kabulü yalnız A8'i kapsıyordu [S, `docs/DURUM "Ölçülmüş süre kestirimleri (§4.1 için)" kaydı]. Duman (B4a) kısa adımdır, bu şarta bağlı değildir (plan :69) Duraklatılmadıysa üretim 01:00–08:00 yeniden başlatma penceresine denk gelir (plan :65) | Bekliyor, kullanıcı eylemi |
| P10 | Bellek (§3: boş commit ≥ 6 GB, boş fiziksel ≥ 0,5 GB; `static39`'da bellek durması yoktur), C: boş alanı ≥ 10 GB (K1:50), tek büyük koşu (L-val/S-a39/başka koşu sürmüyor) | Her koşudan önce |
| P11 | **Duman için:** S-a39 duman klasörü `runs/ieee39_static_a_smoke_1e2ab319/` yerinde ve duman N ≥ bu kartın N'si (§3.1) | Bekliyor |
| P12 | **Kullanıcının [A-1], [A-9], [A-13], [A-17] teyidi** DURUM'da (S-a39 kartı P11): tercihen B3a'dan önce, en geç B3'ten önce; S-b39 koşusu için de geçerlidir. **Ret yolu:** [A-1] reddedilirse kod değişikliği + kod gate + C2 yeniden koşusu + yeni sürüm8 (klasör adları ve onay/kilit ekleri değişir) + üç kart yeniden gate; bu karttaki sürüm8 (`1e2ab319`) ile koşulmaz | Bekliyor |

**Kod dosyası → kapsayan gate** (`REQUIRED_CODE`, `static39.py:47`; SHA'lar E: ağacında yeniden hesaplandı [S]; kaynak: `docs/DURUM "C1 kayıt düzeltmesi" kaydı, `:317`, `:343-345`, `:367-371`):

| Dosya | SHA-256 | Kapsayan gate |
|---|---|---|
| `generator/static_core39.py` | `87e813e4…` | C1 (tur 3 PASS, `26db5cc`) |
| `c3_rules39.json` | `db110310…` | C1 |
| `feature_schema_ieee39_1.3.0.json` | `a0c2fe83…` | C1 |
| `generator/static39.py` | `f607c4db…` | C1′ tur 2 + C2 gate (LF; AST özdeş) |
| `generator/audit_static39.py` | `4d35f20a…` | C1′ tur 2 |
| `generator/code_test_static39.py` | `9ba405cd…` | C4 tur 2 |
| `generator/gen_core39.py` | `e6de3220…` | dondurulmuş (AGENTS kural 3) |

**60 grup yedeği** (EK60 §3 (c); kilitte `fallback_c = true`): bu kartın sayıları (129.600; 14.400) 120 grup içindir. 60 grupta kayıt sayıları 64.800 / 7.200, süre ≈ yarı; plan :125 gereği liste kullanıcıya yeniden gösterilir ve kart yenilenir.

## 3. Parametreler

| Parametre | Değer | Gerekçe |
|---|---|---|
| Çalıştırma | C: klonu, `.venv-andes`, tek süreç, BLAS = 1 (`static39.py:14-15`; manifest `blas_threads`). T13b alt süreci sıralı koşar ama ebeveyn bellekte kalır: iki Python süreci eşzamanlı yaşar [Ö] | plan :149; sözleşme :302 (S-K4 [K]) |
| **Duman N** | **20** eğitim grubu (≈ 2.400 temiz kayıt × 9 türev ≈ 21.600 türev) | §3.1 |
| Duman bütçesi | 7.200 s (kod sabiti `SMOKE_BUDGET['b']`, `static39.py:42`; plan §4.1 tavanı 2 sa) | S-b duman süresi 110 + 209·N s [Ö, S bileşenlerinden: C2 gate]: N = 20 için 4.290 s (1,19 sa); yük payı ×1,17 ile ≈ 5.019 s (1,39 sa) [Ö] |
| **Üretim `butce_s`** | **64.800 s (18 sa)** | C2 ölçümü S-b39 6,99 sa (25.178 s, boşta, `…_preC4/report.json`); yük altında 8,20 sa (29.502 s, A8 sürerken) [S, `runs/ieee39_static_codetest_1e2ab319/report.json` `speed.estimates.S_b39`]. 8,20 sa × 2,2 ≈ 18 sa. Sözleşme tavanı 36 sa = 129.600 s (`BUDGET_CAP`, `static39.py:41`; sözleşme :302). Kestirim yan maliyetleri (indeks, yeniden yükleme) içermez (rapor `speed.note`) |
| Başlamama kuralı | **Girdi:** W = duman `report.json` `wall_s_total`. **Hesap:** P = 110 + (W − 110) × n_groups / 20; n_groups = 120 (fallback (c) ise 60). **Bant ayrımı:** duman yalnız α bant 0–1'i kapsar (§3.1); `run_log.jsonl` `group_done` olaylarının ardışık `elapsed_s` farklarından (ilk grup hariç) grup başına süre bant bazında ortalanır, **yavaş bantla** P_yavaş = P + (d_yavaş − d̄) × n_groups (d̄: dumandaki ortalama grup farkı; T2 gibi grup döngüsü dışındaki süreler P'de zaten vardır) hesaplanır. **Karar:** üretim yalnız P ≤ L **ve** P_yavaş ≤ L ise başlar; L = min(0,6 × `butce_s`, tavan) = min(38.880 s, 129.600 s) = 38.880 s (≈ 10,8 sa). Aksi hâlde başlamaz, kullanıcıya sorulur. W, P, P_yavaş ve karar başlatmadan önce DURUM'a yazılır | Plan :124; ≥ 1,67× pay [Ö]. Model beklentisi P ≈ 25.190 s (110 + 209·120) [Ö, S bileşenlerinden] |
| Sürdürme | Zorunludur (sözleşme :302): **süreç ölümünden sonra** (bellek, Windows Update, çökme) aynı komut kaldığı gruptan sürdürür, toplam süre günlükten toplanır (`static39.py:387-392`); olay DURUM'a yazılır, tekrar ölürse kullanıcıya gider. **Bütçe durmasından sonra sürdürme yapılmaz:** sürdürme bütçe saatini sıfırlar (`T0`, `static39.py:806`) ve durmayı etkisiz kılar; yeniden koşu yeni onay eki ve kullanıcı onayı ister | plan :111 |
| Bellek | **Başlamadan önce:** boş commit ≥ 6 GB ve boş fiziksel ≥ 0,5 GB (plan :144); süreç ≈ 3 GB commit [S, sözleşme :300]. **Koşu sırasında** `static39.py` ve `labelval39.py`'de bellek durması **yoktur**; yalnız `full39.py`'de vardır (`full39.py:153-164, 274-279`). Saatlik cron `CIKIS`, `stop.json`, C: boş alanı ve Windows Update durumunu **raporlar** (plan :56); boş bellek raporunu cron'a eklemek kök ajanın işidir [Ö]; cron koşuyu öldürmez (K1:51). Süreç ölürse: önce bellek denetlenir, aynı komut yeniden koşulur, olay DURUM'a yazılır; tekrar ölürse kullanıcıya gider. T13b alt süreci çalışırken ebeveyn bellekte kalır (iki Python süreci eşzamanlı, tepe commit ≈ 2 × 3 GB [Ö]; 6 GB eşiği buna dayanır) | plan §5 |
| Disk | Çıktı ≈ 1,5 GB [Ö; IEEE14 S-b 587 MB × ≈ 2,5 kanal oranı; plan :132] | C: boş ≥ 10 GB |
| Denetim süresi | **Ölçülmedi**; duman denetiminin süresi ve örneklem sayıları kaydedilir, üretim denetimi buna göre bütçelenir. `butce_s` denetimi kapsamaz | sözleşme :87 madde 7 |

### 3.1 Duman N = 20 gerekçesi [Ö]

- **Alt sınır.** C3 durdurması test dışı ilk 500 C3 kaydında bir kez, `parent_se_not_ok` hariç (sözleşme :82 madde 2). Grup başına 120 C3 kaydı vardır; N ≥ 5 bu kaydı sayar (plan :103; DURUM :349). D1 p = 0,30 ve D2 k = 4 durdurmaları ≥ 100 kayıt ister (:83 madde 3): N = 5'te D1 p = 0,30 için ≈ 150, D2 k = 4 için ≈ 200 kayıt vardır.
- **Kapsam.** Duman, eğitim gruplarının ilk N'sini işler (`static39.py:398-399`). İlk 12 eğitim grubu α bandı 0, sonraki 12'si bant 1, ardından bant 2'dir [S, `split_assignment_ieee39.json`'dan sayıldı]. N = 20 bant 0 ve 1'i kapsar; bant 2 için N ≥ 25 gerekir (1,48 sa; yük altında 1,73 sa, tavana %13 pay) ve bu pay ince bulunduğu için önerilmez.
- **Üst sınır.** 2 sa tavanı + yük payı ×1,17: N ≤ 28 (DURUM :349, :389). N = 20, tavana 1,44× pay bırakır.
- **S-a39 dumanıyla ilişki.** S-b39 dumanı S-a39 duman klasörünü okur; her grup için dosyası yoksa durur (`static39.py:810`); S-a39 duman N ≥ 20 olmalıdır. Eşit N tek test edilmiş düzendir [S, kod notu :93]; N farklıysa [doğrula].
- **Duman neyi ölçer** (sözleşme :87 madde 7, :90 madde 10; plan :103): C3 kabul oranı (ilk 500; eşik %50), C2-R ve C3 aile kabul oranları, D1 p = 0,30 ve D2 k = 4 gözlemlenemez oranları (eşikler %10 ve %15), denetim gözlemlenebilirlik örneklemi sayıları (≈ 2.000 rastgele DoS + ≤ 176 kanallı kayıtlar + gözlemlenemezler), T16'nın S7 sayıları, gerçek hız.

## 4. Komutlar

C: klonu kökünden; başlatıcılar ana/ek koşuların `baslat_*.sh` kalıbını izler (kök ajan yazar).

```bash
cd /c/ieee39/ieee14-39-dsa-fdia-dataset || exit 9
export ANDES_PY='C:\ieee39\ieee14-39-dsa-fdia-dataset\.venv-andes\Scripts\python.exe'
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1                  # onay eki aracı ve static39 aynı ortamla `pip freeze` SHA'sı alsın (§4.3)
```

**4.1 Bellek denetimi:** S-a39 kartı §4.1'deki `GlobalMemoryStatusEx` tek satırı (`full39.py:153-164` ile aynı alanlar; E: makinesinde çalıştırıldı, çıktı verdi [S]); eşik altındaysa ertelenir.

**4.2 Duman (B4a)** — kilit gerekir; onay eki ve Sa39 kilit eki **kod tarafından** istenmez (`static39.py:260-261`, `:672`), ama plan B4a ön koşulu B3'ün (S-a39 üretimi, gate, Sa39) bitmiş olmasıdır (plan :103); S-a39 duman klasörü otomatik bulunur (`ieee39_static_a_smoke_*` tam bir adet, `static39.py:659-664`). Çıktı `runs/ieee39_static_b_smoke_1e2ab319/`:
```bash
L=runs/sb39_smoke_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage b --smoke 20 >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_b_smoke_1e2ab319        # çıkış 0 = PASS
```
**Duman çıkış kodu 2 beklenendir** (`success` duman için hep false; `static39.py:5, 921`; sözleşme :89 madde 9). Başarı §5.1'deki alanlardan okunur. Çıkış 1 ya da `stop.json` = başarısız.

**4.3 Onay eki** (yalnız duman gate PASS, S-a39 kartı §9 "evet"i ve P2 tamamlandıktan sonra). Kilit, Sa39 kilit eki, kart, S7, kod sınaması ve pip freeze alanları dosyalardan okunur (`write_lock39.py:3-9, 314-346`; S-b için `sa_kilit_eki_sha256` otomatik). Yalnız onay tarihi ve onaylayan yer tutucudur:
```bash
"$ANDES_PY" generator/write_lock39.py annex --stage b \
  --out on_kayit/IEEE39_STATIK_KOSU_ONAYI_b.json \
  --card on_kayit/IEEE39_KOSU_KARTI_Sb39.md \
  --budget-s 64800 \
  --speed "C2 raporu 0983fee7…: S-b39 6,99 sa boşta, 8,20 sa yük altında; duman formülü 110 + 209·N s [S]" \
  --responsible "kök ajan (Claude Opus); denetim gate-reviewer; onay: kullanıcı" \
  --hardware "Mk1: Windows 11, 16 mantıksal çekirdek, 15,2 GB RAM, commit sınırı 32 GB; tek süreç; TDS yok" \
  --approval-date <ONAY_TARIHI_YYYY-MM-DD> --approval-note "<ONAYLAYAN>: §4.1 evet"
```
Önce `--dry`, **başlatıcıyla aynı ortamda** (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`; yukarıdaki `export`'lar). Kart dondurulunca SHA'sı DURUM'a yazılır. Annex `pip_freeze_sha256` bu yorumlayıcıdan alınır; C2 manifestindeki `7ff49d0b…` ile aynı olmalıdır (aynı ortam; `static39.py:250` denetler) [S: C2 manifest]. Onay eki varsa araç üzerine yazmaz; bütçe artışı yeni ad + `static39 --annex` ve yeni onay ister.

**4.4 Üretim (B4):**
```bash
L=runs/sb39_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage b --approved --sa-dir runs/ieee39_static_a_1e2ab319 >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
```
`--sa-dir` açıkça verilir (belirsizlik durdurur; `static39.py:659-664`); S-a39 üretim klasörü, `report.success`, `audit.pass_`, kilit eki Sa39 SHA'ları ve 120 kayıt dosyasıyla doğrulanır (`:672-690`). Çıktı `runs/ieee39_static_b_1e2ab319/`. **Süreç ölümünden sonra** aynı komut sürdürür; **bütçe durmasından sonra sürdürme yapılmaz** (§3 Sürdürme). Koşu elle öldürülmez (K1:51; plan :58). Arka planda bekleme görevi `CIKIS` satırını, saatlik denetim `stop.json`'ı, C: boş alanını ve Windows Update durumunu denetler (plan :55-56). **`--lock-run`** gerekçesi ve sınırı S-a39 kartı §4.5'teki gibidir (komuttan bağımsız, `ieee39_makine.sh:541-545`; statik komutla denenmedi [doğrula]).

**4.5 Üretim denetimi ve kilit eki:**
```bash
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_b_1e2ab319             # çıkış 0
# gate PASS'ten sonra:
"$ANDES_PY" generator/write_lock39.py sb --run runs/ieee39_static_b_1e2ab319 --gate "<gate kimliği/tarih>" [--decisions "…"] [--open-item "…"]
"$ANDES_PY" generator/verify_locks39.py --require sb
```
`write_lock39 sb`, `report.success = true`, `audit.pass_ = true`, `stop.json` yok, Sa39 kilit eki doğrulanıyor ve manifest `static_a_lock_annex_sha` ona eşit ise yazar; duman klasörünü reddeder (`write_lock39.py:229-282`). Denetim `audit.json`'u klasöre yazdığı için kilit eki yazımından önce koşar.

## 5. Geçme ve durma ölçütleri

### 5.1 Duman (gate B4a)

`ieee39_static_b_smoke_1e2ab319/report.json`: `tests` altında `pass_` taşıyan T4, T6, T7, T8, T13b_b, T16, S_T0 hepsi `true` (T5 yalnız rapordur); `criteria.no_stop = true`, `criteria.complete = true`; `success = false`, `smoke = 20` (beklenen); `audit_static39.py` çıkış 0, `audit.json` `pass_ = true`. Kayda geçen sayılar: W = `wall_s_total` ve bant bazlı grup süreleri (§3 başlamama kuralı); C3 kabul (ilk 500) ve aile kabul oranları; C2-R kabulü; D1 p = 0,30 ve D2 k = 4 gözlemlenemez oranları ve paydaları; denetim örneklem sayıları ve denetim süresi; T16 S7 alanları. **Ön ölçüm sonrası:** duman (yalnız eğitim) bir durdurma eşiğini aşarsa ya da C3 kabulü < %50 çıkarsa **üretim başlamaz**; sözleşme :225/:258 yolunun (eğitim kanıtı → kullanıcı kararı → yeni sözleşme sürümü → gate; en çok bir kez; gerekçe ölçülen sayıdan bağımsız) uygulanıp uygulanmayacağına duman sonrası kullanıcı karar verir. Kod sessizce değiştirilmez. Diğer test başarısızlıkları plan :59-61 ile sınıflanır.

### 5.2 Üretim: başarı (Ek S-b :213; sözleşme :264-269; `static39.py` `run_b` `crit_`)

`report.success` = tüm `pass_`'lı testler geçti ∧ durdurma yok ∧ kayıt sayıları tamam; `audit.json` PASS; gate PASS.

| Test | Ölçüt | Kaynak |
|---|---|---|
| T4 | her türevde supp(a) ⊆ A; a[sanal] = 0; T1 telemetri kuralı yeniden hesaplanır; `c_A = 1` kayıtlarda ‖a/σ‖ hedefin [0,9; 1,1] katında ve `zi_leak` ≤ 1e-4; C3 göreli kurallar: **hiç ihlal yok** | Ek S-b :220; sözleşme :174, :197 |
| T5 | `stealth_pass` ve `stealth_pass_cal` oranları aile × erişim × DoS; `feasible = 0` nedenleri; C2-R ve C3 kabulleri: **rapor** (test dışı) | Ek S-b :221; sözleşme :271-279 |
| T6 | NaN ⇔ `mask_avail = 0`; gözlemlenemeyen kayıtta kestirim yok; sanal kanallar hiç NaN değil: hiç ihlal yok | Ek S-b :222 |
| T7 | şema 1.3.0-39 pozitif + 3 negatif + tamlık; NaN'a duyarlı içerik sınaması; `record_id` | Ek S-b :223; sözleşme :288-289 |
| T8 | her türevin `group_id` ve `split` değeri ebeveyn temiz kayıtla aynı | Ek S-b :224 |
| T13b-b | 10 çapanın (ana 5 + ek 5) bütün türevleri (çapa başına 36) ayrı süreçte bit düzeyinde aynı | Ek S-b :225; sözleşme :266 |
| **T16 (S7)** | Havuz: test dışı, `feasible = 1 ∧ se_code = ok`, 200 kayıt × 2 bozulmuş başlangıç, anahtar **408**; `tests.T16` S7 :46'daki alanlarla. Geçme = çekirdek ölçüt ∧ `multimin_low + multimin_high ≤ ⌊0,01 · n_starts⌋` (nominal n_starts = 400 ⇒ ≤ 4). Aşılırsa `success = false`, kullanıcıya; eşik sonradan değişmez | S7 :33-49; Ek S-b :226; sözleşme :162; `static39.py:452-483, 770-` |
| S-T0 | `wls_masked` tam maskede `gen_core39.wls` ile bit düzeyinde aynı | Ek S-b :217-218 |

### 5.3 Durdurma koşulları (yalnız test dışı kayıtlarla, birikimli, grup sonunda; `static39.py:835-846`)

| Koşul | Eşik | Kaynak |
|---|---|---|
| C3 aile kabul oranı, test dışı ilk 500 C3 kaydı (`parent_se_not_ok` hariç), **bir kez** | < %50 | sözleşme :223, :82 madde 2; Ek S-b :212 |
| D1 p = 0,30'da gözlemlenemez (≥ 100 kayıt) | > %10 | sözleşme :262, :83 madde 3 |
| D2 en büyük k (= 4) gözlemlenemez (≥ 100 kayıt) | > **%15** (A39-2 (c); IEEE14'ün %5'i değil) | sözleşme :262, :321, :328; `static_core39.py:45-46` |
| Bütçe aşımı | `butce_s` | `static39.py:847` (`if time.time() - T0 > budget`) |
| S-a39 grup dosyası eksik / SHA uyuşmuyor | durur | `static39.py:810-811` |

C2-R için eşik yoktur (sözleşme :193). Her durdurma raporlanır; eşikler ve kurgu sonuca bakılarak değiştirilmez (Ek S-b :93, :212; AGENTS kural 5). Durunca kullanıcıya gidilir.

### 5.4 Denetim (`audit_static39.py`; `generator`'ı içe aktarmaz; `a`'yı `c`'den kendi h(x) uygulamasıyla kurar)

Z − z_clean − a = 0 (NaN'a duyarlı); `mask_avail` ⇔ NaN; J; supp(a) ⊆ A; T1 telemetri (ölçülmüş z_Pg ile); C3 göreli K1–K5 kayıtlı `c`'den, sınırlar sözleşme tablosundan elle; D2 kayıp RTU tamlığı; ‖a/σ‖ bandı ve `zi_leak`; `feasible = 0` neden sayımları; T13b ham dosyası; **gözlemlenebilirlik yeniden sınaması:** ≈ 2.000 rastgele DoS + mevcut WLS kanalı ≤ 176 olan bütün kayıtlar + bütün gözlemlenemezler; T16 bağımsız yeniden hesabı (S7 :51); erişim günlüğü; c3 kural dosyası (Ek S-b :251-263; sözleşme :87 madde 7, :269, :87 beklenen örneklem ≈ 13.000–15.000 kayıt).

## 6. Test hijyeni (AGENTS kural 1; Ek S :175-178; sözleşme :294)

| Bölme | Ne okunur / hesaplanır |
|---|---|
| `train`, `val`, `cal` (`STAT_SPLITS`, `static39.py:36`) | büyüklük havuzu (`sc.magnitude_pool`, `static_core39.py:714`), C3/D1/D2 durdurma sayıları, T16 havuzu, T5 raporu (oranlar), bölme-bazlı tablolar, denetim örneklemi |
| `test` | **yalnız** yazma (`write`), yapısal denetim (`structural-check`), sayım (`count`), dışa aktarım (`export`); T4/T6/T7/T8/T13b biçim sınamaları geçti/kaldı ve sayı; hiçbir oran, J ya da dağılım yok (`REC_KINDS_TEST`, `static39.py:111, 137`). Denetçi test kayıt dosyası için yalnız bu rolleri izinli sayar |
| etiketler | hiç açılmaz (`labels_opened` denetimi; kod notu :124) |
| ebeveyn S-a39 | S-a39 test grup dosyaları türev üretimi için `write` rolüyle okunur (yapı; istatistik yok) |

Not: T5 raporundaki `stealth_pass`, `stealth_pass_cal`, kritik makine dokunma payı ve |ΔP̂_crit| dağılımları **test dışı** kayıtlardandır. Test için yalnız sayımlar yazılır.

## 7. Çıktılar, SHA kaydı, yedek, gate

- **Klasör `runs/ieee39_static_b_1e2ab319/`:** `records_g<gid>.npz` ×120 (grup başına 1.080 türev), `records_index.jsonl`, `attack_log_g<gid>.jsonl` ×120 + `attack_log.jsonl`, `constants.json`, `manifest.json`, `run_log.jsonl`, `access_log.jsonl`, `report.json`, `audit.json`, `features_primary.npz`, `env_pip_freeze.txt`, `t13b_repro.jsonl` [S, `static39.py` `run_b`; tam liste kilit ekinde `static_b_files`].
- **SHA'lar (DURUM'a):** `report.json`, `audit.json`, `manifest.json`, `features_primary.npz`, onay eki, kilit eki `_ek_Sb39`. Dondurulmuş kartın SHA'sı dondurma anında DURUM'a yazılır.
- **Yedek (plan v4 §3 (i)-(iv)):** `write_lock39 sb` sonrası klasör, kilit eki ve onay eki C:'den E: ağacında aynı göreli yola kopyalanır; `static_b_files` SHA'larına göre denetlenir; `verify_locks39.py --root <E:> --runs-root <E:…\runs> --require sb` (E4); yollar `.git/info/exclude`'a. Duman klasörü de kanıt olarak kopyalanır [Ö].
- **Gate (B4):** `report.json`, `audit.json`, `run_log.jsonl`, `access_log.jsonl`, `manifest.json`. Kontroller: testler, T16 S7 sayıları, durdurma yok; bütçe durması yok (toplam süre `butce_s`'e karşı raporlanır, aşım kullanıcıya gider), aile × erişim kayıt sayıları ve `feasible = 0` nedenleri, C2-R ve C3 kabulleri (eşiğe karşı yalnız C3), D1/D2 gözlemlenemez oranları (eşiklerin altında), DoS altında yanlış alarm, `nonconv` ayrı sayımı, yalnız telemetriye dokunan C1 sayısı, `stealth_pass_cal` ve eski `stealth_pass` payda ile, test hijyeni (erişim günlüğü), onay eki/kod SHA zinciri; IEEE14 gate emsali gibi 8 grubun (≈ 8.640 kayıt) üretim kodundan bağımsız yeniden hesabı (`docs/DURUM.md:255`) [Ö]. PASS → `write_lock39 sb` → E: yedeği.
- **Sonraki adım:** IEEE39 veri katmanı tamam (plan :25). M-39 sözleşmesi, yayın kontrol listesi ve her türlü yayımlama kapsam dışıdır, kullanıcıya gider (plan :45-50).

## 8. [A] → [K] önerileri (kullanıcı teyidi gerekir)

[A-1], [A-9], [A-13], [A-17] bu kartta [K] öneri olarak yazılır (`SONRAKI_ADIMLAR_FABLE_INCELEMESI.md:76`). **Teyit verilene kadar [Ö]'dür.** [A-6] ve [A-7] M-39'a ertelenir (kod notu :106-107) ve burada çözülmez.

| # | Konu | [K] öneri (kullanıcı teyidi gerekir) |
|---|---|---|
| **A-1** | Kalibrasyon bölmesi (kod notu :101) | "Test dışı" = `train + val + cal` (sözleşme :294; IEEE14 S-b böyle koştu). **Öneri:** büyüklük havuzu, C3/D1/D2 durdurmaları, T16 havuzu ve T5 oranları `cal`'ı içerir; `cal` bu adımda model uydurma ya da seçim için kullanılmaz; "kalibrasyon açılmaz" kuralı (AGENTS kural 1) modelleme içindir |
| **A-9** | Sabit gözlemlenemez RTU kümeleri (kod notu :109) | S-T5 kümeleri kod sınamasına sabittir (5 çift, 6 asgari üçlü, sınır üçlüsü (15, 20, 22)); C2 gate'i bağımsız yeniden üretti [S, `docs/DURUM "C2 sonuç gate'i (Opus): PASS" kaydı (ilk C2); C2 raporu `S_T5`: 1.180 vaka, tek RTU 39/39 gözlemlenebilir]. **Öneri:** kabul. Üretim denetimi gözlemlenebilirliği kendi bağımsız yöntemiyle yeniden sınar; sınır üçlüsünde kodun ölçütü rank'tan biraz fazla eler (sözleşme :254-255) ve raporda belirtilir |
| **A-13** | Bütçe (kod notu :113) | Onay eki `butce_s` zorunlu ve ≤ 36 sa (`static39.py:236`). **Öneri:** `butce_s` = 64.800 s (§3); aşan koşu durur, bütçe artışı yeni onay ister |
| **A-17** | "Temel vaka" (σ/\|h\| tablosu, kod notu :135, :141) | Tablo S-a39 denetçisinde hesaplanır (`relative_noise`, `audit_static39.py:292-308`); S-b39 raporu σ ölçeklenmediğini ve tabloyu S-a39 denetimine atıfla yazar. **Öneri:** "temel vaka" = α ≈ 1 alt kümesi, betimleyici, etiketli |

## 9. Kullanıcıya sunulacak metin

**Tek onay.** S-b39 satırları (duman ve üretim) S-a39 kartı §9'daki **dört satırlı tek metnin** parçasıdır; bu kart ayrı ikinci bir onay metni taşımaz [Ö; varsayılan; plan §2 :43 "tek bir evet"]. Bu karta ait iki satır, aynı sayılarla:

| Adım | Komut | Girdi | Kayıt | TDS | Süreç | Ölçülmüş kestirim | `butce_s` | Tavan |
|---|---|---|---|---|---|---|---|---|
| S-b39 duman | `static39.py --stage b --smoke 20` | S-a39 duman çıktısı | ≈ 21.600 türev | 0 | 1 | 4.290 s (1,19 sa) [Ö, S bileşenlerinden: 110 + 209·20]; yük altında ≈ 1,39 sa | 7.200 s (smoke varsayılanı) | 2 sa |
| S-b39 | `static39.py --stage b --approved --sa-dir runs/ieee39_static_a_1e2ab319` | S-a39 çıktısı (120 grup) | ≤ 129.600 | 0 | 1 | 6,99 sa; yük altında 8,20 sa [S, C2 `0983fee7…`] | 64.800 s (18 sa) | 36 sa |

Başlamama kuralı (§3): P = 110 + (W − 110) × n_groups / 20 ve yavaş-bant P_yavaş, L = 38.880 s; aksi hâlde üretim başlamaz ve kullanıcıya sorulur; W, P ve karar DURUM'a yazılır. S-b39 üretimi birkaç saat sürer: Windows Update'in 20 Kasım'a kadar duraklatılması ya da yeniden başlatma riskinin yazıyla kabulü gerekir (plan :68-69; P9). Çıktı ≈ 1,5 GB [Ö]. Bütçe durmasından sonra sürdürme yoktur; yeni onay istenir.

## 10. Kullanıcı kararları (öneriyle)

| # | Karar | Öneri |
|---|---|---|
| U1 | Duman N | **20** (S-a39 dumanıyla aynı). Alternatifler: 12 (yalnız bant 0; 0,73 sa), 25 (3 bant; 1,48 sa, tavana %13 pay) |
| U2 | Üretim `butce_s` | **64.800 s (18 sa)** |
| U3 | [A-1] cal test dışıdır | **Evet** |
| U4 | [A-9] sabit kümeler | **Kabul** |
| U5 | [A-13] bütçe zorunlu ve ≤ tavan | **Kabul** |
| U6 | [A-17] "temel vaka" = α ≈ 1 alt kümesi | **Kabul** |
| U7 | `--lock-run` | **Evet** |
| U8 | Windows Update (B4 üretimi) | **≥ 20 Kasım'a kadar duraklat** (kullanıcı eylemi); olmazsa yazılı risk kabulü |
| U9 | Kart dondurma adı `on_kayit/IEEE39_KOSU_KARTI_Sb39.md` | **Evet** |
| U10 | Onay biçimi | **Tek "evet", dört satır** (S-a39 kartı §9); iki ayrı onay plandan sapmadır |

## 11. Kanıt sınırı ve belirlenemeyenler

- Süre, disk ve denetim süresi kestirimleri eğitim kaydı ölçümlerine dayanır. IEEE14 S-b kestirimi (1–2 sa [Ö]) ölçülen 2,95 sa'ten 1,5–3 kat sapmıştı [S, `docs/DURUM.md:253`].
- C2-R/C3/D1/D2 oranları: 180 pilot eğitim noktasında C3 0,95, C2-R 0,17, D1 p = 0,30 gözlemlenemez 0/22, D2 k = 4 gözlemlenemez 1/23 [S, `report.json` `s_t15_c3_acceptance`, `s_t10_c2r_acceptance`, `tests.S_T14`]. Küçük eğitim örnekleridir; üretim değeri farklı olabilir ve durdurma eşiklerine karşı hiçbir güvence vermez.
- Üretim denetimi (≈ 13.000–15.000 gözlemlenebilirlik yeniden sınaması) süresi bilinmiyor.
- C: klonunun kodu (`00a8e9a`) ve `.venv-andes` pip freeze'i bu görevde denetlenemedi (C: ağacına dokunulmadı); onay eki aracı pip SHA'sını koşu ortamıyla eşler, C2 manifestindeki `7ff49d0b…` ile karşılaştırma §4.3'tedir.
- Farklı N'li duman düzeni ve statik komutla `--lock-run` sınanmadı.
