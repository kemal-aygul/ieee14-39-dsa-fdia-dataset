# IEEE39 koşu kartı: S-a39 (temiz statik adım; duman + üretim)

**Durum:** dondurulmuş, 8 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK, tur 2 PASS (gate'li SHA: Sa39 `ca71e27c…`, Sb39 `12e4a74e…`). Gate'ten sonra yalnız mekanik bir diff yapıldı: DURUM satır atıfları etiket metnine çevrildi, P_yavaş = P + (d_yavaş − d̄) × n_groups yazıldı, Sa39 §9'daki S-b komutuna `--sa-dir` eklendi. Bu diff sonrası taslak `plan_taslak/IEEE39_KOSU_KARTI_Sa39.md`, SHA `58691f11942c8ba93485d1486f10899e954122e90092faa77176a0328c959199`; bu dosya ondan yalnız bu durum satırıyla ayrılır. Kullanıcı kararı [K, 8 Kasım 2026, "Öneriler uygun"]; önerilerin hepsini kabul eder: §9'daki dört satırlı §4.1 listesi için tek "evet" ve %60 başlamama kuralı; duman N = 20; `butce_s` 3.600 s (S-a) ve 64.800 s (S-b); [A-1] (cal test dışı sayılır), [A-9], [A-13], [A-17] teyit edildi. Bu yüzden kartta "kullanıcı teyidi gerekir" ile işaretli bu maddeler [K]'dır. Açık kalan: S-b39 üretim koşusu için Windows Update duraklatması ya da yeni yazılı risk kabulü (P9). Onay ekinin `kosu_karti` alanı bu dosyayı gösterir.

**Kanıt etiketleri:** [R] rehber, [K] karar, [Ö] öneri, [S] ölçülmüş (dosya yolu), [E] keşif, [A] açık karar (kök `AGENTS.md` kural 4). Bu kartta [K] olarak yazılan her satır ya dondurulmuş kaynağa atıflıdır ya da "kullanıcı teyidi gerekir" ibaresi taşır.

**Bağlayıcı kaynaklar** (SHA'lar E: ağacında yeniden hesaplandı [S]): `on_kayit/IEEE39_VERI_SOZLESMESI.md` (`35e7810f…`), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md` (`6ca1bb35…`), `on_kayit/EK_S_STATIK_TEMIZ.md` (`567d7546…`), `on_kayit/EK_Sb_SIBER_TUREVLER.md` (`cec5d55b…`), `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md` (`35e9f919…`), `plan_taslak/IEEE39_OTONOM_YURUTME_PLANI.md` v4 (`6bf06f93…`, taslak klasöründe). Çelişkide sözleşme > Ek S (Ek S IEEE14 metnidir; IEEE39 boyutları sözleşme §5 ile gelir: sözleşme :12-16, :144-166).

**IEEE14 emsali:** S-a (2 Kasım) tek onayla 14.400 kayıt, 338 s, bütçe 3.600 s, `success = true` [S, `docs/DURUM.md:242-244`]. IEEE14'te yürütme onayı ayrı bir ek dosyasıyla kaydedilmedi; kilit eki `decisions` alanı yalnız tasarım kararlarını (A6) taşır [S, `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json`]. IEEE39'da onay eki fail-closed zorunludur (sözleşme :312; `static39.py:223-258`).

---

## 1. Amaç, kapsam, kanıt türü

- **Üretir:** kilitli 120 grup × 30 nokta = 3.600 noktanın her biri için 4 gürültülü temiz ölçüm ve WLS-SSE çıktısı, yani **14.400 temiz kayıt** (A39-6 (a) [K]; sözleşme :25, :328; gerçek nokta sayısı `layout`'tan türetilir, ana koşuda 1.800 nokta [S, `runs/ieee39_full_v1/points.json`]). Ek olarak `features_primary.npz` (şema 1.3.0-39, `record_id` sütunlu), `report.json`, `manifest.json`, `access_log.jsonl`.
- **Yetkilendirmez / üretmez:** DSA ya da saldırı tespiti modeli, S-b39 türevleri, test bölmesi istatistiği, σ veya WLS değişikliği, veri yayımı, kilit eki `_ek_Sa39`'un kendiliğinden yazılması (yazım ayrı adım, gate sonrası).
- **Kanıt türü:** üretilmiş veri ve kabul testleri [S, koşudan sonra]. Hiçbir sayı bu kartta ölçülmüş sonuç değildir; süre kestirimleri C2 kod sınamasından gelir ([S] kestirim kaynağı, [Ö] üretim süresi). Başarı kanıtı `report.json` + `audit.json` + gate'tir.
- **Sınır:** IEEE39 σ'ları mutlak pu'dur ve okumayla orantılı değildir (A6 [K], sözleşme :49, :277). Medyan σ/|Pf| IEEE39'da %0,76, IEEE14'te %12,9 [E, sözleşme :277]; bu fark rapor ve veri kartında açıkça yazılır (inceleme #10, `SONRAKI_ADIMLAR_FABLE_INCELEMESI.md:48`).

## 2. Ön koşullar (onay listesi; plan v4 §4 satır B3a/B3)

| # | Koşul | Durum / kanıt |
|---|---|---|
| P1 | **B2 ana kilit** `on_kayit/analiz_kumesi_kilidi_ieee39.json`, `write_lock39 main …` ile yazılmış ve `verify_locks39.py --require main` geçmiş. Duman koşusu da kilit ister: `check_inputs` kilidi her kipte doğrular (`static39.py:260-285`) | Bekliyor (A9 → L-val → B1 → B2) |
| P2 | **C1 kod gate PASS** (`static_core39.py`, `c3_rules39.json`, `feature_schema_ieee39_1.3.0.json`) | PASS: tur 1 BLOCK, tur 2 BLOCK, tur 3 PASS; kod commit `26db5cc` (mesajında "kod gate tur 3 PASS") [S, `docs/DURUM "C1 kayıt düzeltmesi" kaydı "C1 kayıt düzeltmesi"]. Diğer dosyaları aşağıdaki tablodaki sonraki gate'ler kapsar. `IEEE39_STATIK_KOD_NOTU.md:3` ("kod gate'ine girmemiştir") bayattır (inceleme #15, `…FABLE_INCELEMESI.md:60`) |
| P3 | **C1′ kod gate PASS** (S7 + #1, #11, #12 düzeltmeleri) | PASS, tur 2 [S, `docs/DURUM "C1′ kod düzeltmeleri: kod gate tur 1 BLOCK, tur 2 PASS" kaydı; commit `137c440`] |
| P4 | **S7 dondurulmuş** (`6ca1bb35…`), `C_MAX_T16` = %1 | Evet [S, `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md:3`; `static39.py:44`] |
| P5 | **C4 kod gate PASS** (`write_lock39.py` `e9a0435a…`, `labelval39.py`, `code_test_static39.py` `9ba405cd…`, `verify_locks39.py` `f66204e1…`) | PASS tur 2 [S, `docs/DURUM "C4 kod gate'i tur 2: PASS" kaydı]; E: ağacında SHA'lar eşleşiyor [S] |
| P6 | **C2 sonuç gate PASS**, rapor `runs/ieee39_static_codetest_1e2ab319/report.json` SHA `0983fee7344d643ea053d3e73cc2cae47baf0a45d8e54cde97a34fba0a01eaaa`, 32/32 `all_pass`, sürüm8 `1e2ab319` | PASS [S, `docs/DURUM "C2 yeniden koşusu (C4 sonrası…)" kaydı]. Rapor, kod dosyaları değişirse bayatlar (`CT_CROSS`, `static39.py:218`; `verify_annex`, `:223-258`): `gen_core39.py`, `static_core39.py`, `static39.py` birleşik SHA'sı `1e2ab319…` olmalı; E: ağacında yeniden hesaplandı [S] |
| P7 | **C3: bu kart gate'ten geçmiş ve `on_kayit/`'e dondurulmuş** | Bekliyor |
| P8 | **§4.1 kullanıcı "evet"**: dört satırlı **tek** metin (§9: S-a39 duman, S-a39, S-b39 duman, S-b39; S-b39 kartı P8 ve §9 bu metne atıf yapar); yanıt DURUM'a yazılır | Bekliyor |
| P9 | Bellek (§3: boş commit ≥ 6 GB, boş fiziksel ≥ 0,5 GB; `static39` içinde bellek durması yoktur) ve C: boş alanı ≥ 10 GB (K1:50; plan :56) | Her koşudan hemen önce |
| P10 | Yürütme planı v4 §5 "tek büyük koşu": L-val, A8 ya da başka bir TDS/statik koşu sürmüyor | Her koşudan hemen önce |
| P11 | **Kullanıcının [A-1], [A-9], [A-13], [A-17] teyidi** (§8) DURUM'a yazılmış: tercihen B3a'dan önce, en geç B3'ten (üretim) önce. **Ret yolu:** [A-1] reddedilirse (cal test dışı sayılmaz) `STAT_SPLITS` değişir: kod değişikliği + kod gate + C2 yeniden koşusu + yeni sürüm8 (duman/üretim klasör adları ve `ieee39_static_codetest_<sürüm8>` değişir; onay eki ve kilit eki yeniden yazılır) + üç kart yeniden gate; bu durumda koşu bu karttaki sürüm8 (`1e2ab319`) ile yapılmaz. [A-9], [A-13], [A-17] reddi kod ya da kural değişikliği gerektirirse aynı yolu izler; yalnız kart/rapor ifadesini değiştiriyorsa kart yeniden gate'lenir | Bekliyor |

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

## 3. Parametreler

| Parametre | Değer | Gerekçe |
|---|---|---|
| Çalıştırma | C: klonu, `.venv-andes` yorumlayıcısı, tek süreç, BLAS = 1 (dosya başında zorlanır `static39.py:14-15`; manifest `blas_threads`) | plan :149; sözleşme :302 (S-K4 [K]) |
| **Duman N** | **20** eğitim grubu (sıra: grup kimliğine göre ilk N eğitim grubu; `static39.py:398-399`) | Aşağıdaki §3.1. S-b39 dumanının N'sinden küçük olamaz (§3.1) |
| Duman bütçesi | 3.600 s (kod sabiti `SMOKE_BUDGET['a']`, `static39.py:42`; plan §4.1 tavanı 1 sa) | Kestirim 41 + 10,4·20 = 249 s [Ö, S bileşenlerinden: C2 `speed`]; yük altında ≈ 291 s [Ö] |
| **Üretim `butce_s`** | **3.600 s (1 sa)** | C2 ölçümü S-a39 0,36 sa (1.296 s); yük altında 0,41 sa (1.488 s) [S, `runs/ieee39_static_codetest_1e2ab319/report.json` `speed.estimates.S_a39`]. 1.488 s × 2,4 ≈ 3.600 s; sözleşme tavanı 4 sa = 14.400 s (`BUDGET_CAP`, `static39.py:41`; sözleşme :302) |
| Başlamama kuralı | **Girdi:** W = duman `report.json` `wall_s_total`. **Hesap:** P = 41 + (W − 41) × n_groups / 20; n_groups = 120 (fallback (c) ise 60). **Bant ayrımı:** duman yalnız α bant 0–1'i kapsar (§3.1); `run_log.jsonl` `group_done` olaylarının ardışık `elapsed_s` farklarından (ilk grup hariç) grup başına süre bant bazında ortalanır ve **yavaş bantla** P_yavaş = P + (d_yavaş − d̄) × n_groups (d̄: dumandaki ortalama grup farkı; T2 gibi grup döngüsü dışındaki süreler P'de zaten vardır) hesaplanır. **Karar:** üretim yalnız P ≤ L **ve** P_yavaş ≤ L ise başlar; L = min(0,6 × `butce_s`, tavan) = min(2.160 s, 14.400 s) = 2.160 s. Aksi hâlde başlamaz, kullanıcıya sorulur. W, P, P_yavaş ve karar başlatmadan önce DURUM'a yazılır | Plan :124; ≥ 1,67× pay [Ö]. Model beklentisi P ≈ 1.289 s (41 + 10,4·120) [Ö, S bileşenlerinden] |
| Bellek | **Başlamadan önce:** boş commit ≥ 6 GB ve boş fiziksel ≥ 0,5 GB (plan :144; §4.1 tek satırı). **Koşu sırasında:** `static39.py` ve `labelval39.py`'de bellek durması **yoktur**; yalnız `full39.py`'de vardır (`full39.py:153-164, 274-279`). Saatlik cron `CIKIS`, `stop.json`, C: boş alanı ve Windows Update durumunu **raporlar** (plan :56); boş bellek raporunu cron'a eklemek kök ajanın işidir [Ö]; cron koşuyu öldürmez (K1:51). **Süreç ölürse** (bellek, Windows Update, çökme): önce bellek denetlenir, **aynı komut** yeniden koşulur, olay DURUM'a yazılır; tekrar ölürse kullanıcıya gider. Süreç ≈ 3 GB commit [S, sözleşme :300]. **T13b alt süreci çalışırken ebeveyn süreç bellekte kalır (`static39.py:864` `del rows` yalnız büyük listeyi bırakır): iki Python süreci eşzamanlı yaşar, tepe commit ≈ 2 × 3 GB [Ö]; 6 GB eşiği buna dayanır** | plan §5 |
| Disk | Çıktı ≈ 0,2 GB [Ö; IEEE14 S-a 95 MB × ≈ 2,5 kanal oranı] | C: boş ≥ 10 GB |
| Windows Update | S-a39 üretimi ≈ 0,4 sa: kısa adım (plan :69; B3 satırı açıkça listelenmemiş, süresi nedeniyle kısa sayıldı [Ö]). **Duraklatılmadıysa** üretim 01:00–08:00 yeniden başlatma penceresi dışında başlatılır (plan :65: etkin saatler 8–1) ve bitişi pencereden önce olacak biçimde planlanır [Ö]. Zorunlu yeniden başlatma olursa kaldığı grup, aynı komutla sürdürülür (`init_out`, `static39.py:387-392`); toplam süre `wall_s_total`'dan okunur | |

### 3.1 Duman N = 20 gerekçesi [Ö]

- **Alt sınır.** S-b39 dumanı N ≥ 5 ister (C3'ün ilk 500 test dışı kaydı; plan :103; DURUM :349). S-b39 dumanı **S-a39 duman klasörünü** (`ieee39_static_a_smoke_<sürüm8>`) okur ve her grup için dosyasını arar; yoksa `sa_missing` ile durur (`static39.py:659-663, 810-811`). Bu yüzden **S-a39 duman N ≥ S-b39 duman N**. Eşit N, tek test edilmiş düzendir [S, kod notu :93: iki dumanda da N = 1]; farklı N denetçiyle sınanmadı [doğrula]. N büyütmek gerekirse S-a39 dumanı aynı komutla sürdürülür (`init_out`).
- **Ayrım.** Eğitim gruplarının ilk 12'si α bandı 0, sonraki 12'si bant 1, ardından bant 2'dir [S, `split_assignment_ieee39.json`'dan sayıldı]: N = 12 yalnız bant 0'ı, N = 20 bant 0 ve 1'i, bant 2'ye değmek için N ≥ 25 gerekir. Üretim durdurmaları da aynı ilk grupları kullanır (C3 ilk 500 kayıt).
- **Üst sınır.** S-b39 dumanı 110 + 209·N s sürer [Ö, S bileşenlerinden]; 2 sa tavanında (`SMOKE_BUDGET['b']`) yük payı ×1,17 ile N ≤ 28 (DURUM :349, :389). N = 20 için 1,19 sa (yük altında 1,39 sa). N = 25 için 1,48 sa (1,73 sa; tavana %13 pay).
- **Öneri:** her iki dumanda N = 20.

## 4. Komutlar

C: klonu kökünden (`C:\ieee39\ieee14-39-dsa-fdia-dataset`). Başlatıcılar ana/ek koşuların `baslat_*.sh` kalıbını izler (kök ajan yazar; bu kart yalnız içeriği önerir).

```bash
cd /c/ieee39/ieee14-39-dsa-fdia-dataset || exit 9
export ANDES_PY='C:\ieee39\ieee14-39-dsa-fdia-dataset\.venv-andes\Scripts\python.exe'
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1                  # onay eki aracı ve static39 aynı ortamla `pip freeze` SHA'sı alsın (§4.4)
```

**4.1 Bellek denetimi** (her koşudan önce; plan :144):
```bash
"$ANDES_PY" -B -X utf8 -c "import ctypes;\
class MS(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('ml',ctypes.c_ulong),('tp',ctypes.c_ulonglong),('ap',ctypes.c_ulonglong),('tpf',ctypes.c_ulonglong),('apf',ctypes.c_ulonglong),('tv',ctypes.c_ulonglong),('av',ctypes.c_ulonglong),('aev',ctypes.c_ulonglong)]
m=MS();m.l=ctypes.sizeof(MS);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));print('bos_commit_gb=%.2f bos_fiziksel_gb=%.2f'%(m.apf/2**30,m.ap/2**30))"
```
(`full39.py:153-164` ile aynı alanlar; bu tek satır E: makinesinde çalıştırıldı ve çıktı verdi [S].) Eşik altındaysa koşu ertelenir.

**4.2 Duman (B3a)** — kilit gerekir, onay eki gerekmez (`static39.py:260-261`); çıktı `runs/ieee39_static_a_smoke_1e2ab319/`:
```bash
L=runs/sa39_smoke_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage a --smoke 20 >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
```
**Duman çıkış kodu 2 beklenen kodudur:** `success` duman için hep false'tur (`static39.py:5, 921`; sözleşme :89 madde 9). Başarı `report.json` testlerinden okunur (§5.1). Çıkış 1 ya da `stop.json` varsa duman başarısız sayılır.

**4.3 Duman denetimi** (aynı yorumlayıcı; yalnız numpy/scipy; `audit_static39.py:7`):
```bash
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_a_smoke_1e2ab319   # çıkış 0 = PASS; audit.json yazılır
```

**4.4 Onay eki** (yalnız duman gate PASS ve §9 "evet"inden sonra; kilit, kart, S7, kod sınaması raporu ve pip freeze alanları dosyalardan okunur, elle yazılmaz: `write_lock39.py:3-9, 314-346`). Yalnız onay tarihi ve onaylayan yer tutucudur:
```bash
"$ANDES_PY" generator/write_lock39.py annex --stage a \
  --out on_kayit/IEEE39_STATIK_KOSU_ONAYI_a.json \
  --card on_kayit/IEEE39_KOSU_KARTI_Sa39.md \
  --budget-s 3600 \
  --speed "C2 raporu 0983fee7…: S-a39 0,36 sa (yük altında 0,41 sa); tek süreç, BLAS=1 [S]" \
  --responsible "kök ajan (Claude Opus); denetim gate-reviewer; onay: kullanıcı" \
  --hardware "Mk1: Windows 11, 16 mantıksal çekirdek, 15,2 GB RAM, commit sınırı 32 GB; tek süreç; TDS yok" \
  --approval-date <ONAY_TARIHI_YYYY-MM-DD> --approval-note "<ONAYLAYAN>: §4.1 evet"
```
Önce `--dry` ile bellek içi denetim, **başlatıcıyla aynı ortamda** (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`; yukarıdaki `export`'lar) çalıştırılır; pip freeze SHA'sı böylece `static39`'un koşuda hesapladığıyla aynı olur. Kart dondurulunca SHA'sı DURUM'a yazılır. `pip_freeze_sha256` bu yorumlayıcıdan alınır; C2 manifestindeki `7ff49d0b…` ile aynı olmalıdır (aynı ortam; `static39.py:250` denetler) [S: C2 manifest]. Onay eki `on_kayit/` altında zaten varsa araç üzerine yazmaz (`write_lock39.py:80`, başlık :9); yeni bütçe için yeni ad ve `static39 --annex` gerekir.

**4.5 Üretim (B3):**
```bash
L=runs/sa39_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage a --approved >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
```
Çıktı `runs/ieee39_static_a_1e2ab319/`; klasör koşudan önce yok ya da boş olmalı (`static39.py:393`). **Süreç ölümünden sonra** (bellek, Windows Update, çökme) **aynı komut** sürdürür: tamamlanmış grup dosyası yeniden yazılmaz, toplam süre günlükten toplanır (sözleşme :91 madde 11; `static39.py:387-392`); olay DURUM'a yazılır, tekrar ölürse kullanıcıya gider. **Bütçe durmasından sonra aynı komutla sürdürme yapılmaz:** sürdürme bütçe saatini sıfırlar (`T0`, `static39.py:567`), yani durmayı etkisiz kılar; bütçe durmasından sonra yeniden koşu yeni onay eki ve kullanıcı onayı ister. Koşu elle öldürülmez (K1:51; plan :58).

**`--lock-run` bu kartta önerilir [Ö]:** sarmalayıcı komuttan bağımsızdır (`generator/ieee39_makine.sh:541-545`: `cpu.lock`'u alır, komutu çalıştırır, bırakır; kilit başkasındaysa çıkış 78). Başlığı TDS işlerini anar (`:5, :15`) ve plan §4 yalnız TDS satırlarında kullanır; statik satırlar (B3a–B4) sarmalayıcı yazmaz. Statik koşu TDS değildir, kilit doğruluk için gerekmez; yararı AGENTS kural 7'yi ("aynı anda tek büyük koşu") yazılım olarak zorlamaktır: L-val ya da başka bir `--lock-run` işi sürerken statik koşu başlamaz. Statik komutla sarmalayıcı bu oturumda denenmedi [doğrula]. Kullanıcı istemezse komut sarmalayıcısız aynıdır.

**4.6 Üretim denetimi, kilit eki:**
```bash
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_a_1e2ab319            # çıkış 0
# gate PASS'ten sonra:
"$ANDES_PY" generator/write_lock39.py sa --run runs/ieee39_static_a_1e2ab319 --gate "<gate kimliği/tarih>" [--decisions "…"] [--open-item "…"]
"$ANDES_PY" generator/verify_locks39.py --require sa
```
`write_lock39 sa` yalnız `report.success = true`, `audit.pass_ = true`, `stop.json` yok, klasörde alt klasör yok ve manifest kilit SHA'ları eşleşirse yazar (`write_lock39.py:229-282`); duman klasörünü reddeder. Denetim `audit.json`'u klasöre yazdığı için kilit eki yazımından **önce** koşar.

## 5. Geçme ve durma ölçütleri

### 5.1 Duman (gate B3a)

Hepsi `ieee39_static_a_smoke_1e2ab319/report.json`'dan: `tests` altında T2, T3, T7, T8, T13b_a, T16, S_T0 `pass_ = true`; `criteria.no_stop = true`, `criteria.complete = true`; `success = false` ve `smoke = 20` (beklenen); `audit_static39.py` çıkış 0 ve `audit.json` `pass_ = true`; `audit.checks.access_log` geçti. Duman sonucunda ayrıca kaydedilen sayılar: W = `wall_s_total` ve bant bazlı grup süreleri (§3 başlamama kuralı), `clean_false_alarm`, `T16` alanları. Duman testi kalırsa AGENTS kural 5 ve plan :59-61 uygulanır: bulgu "yalnız yürütme" ya da "ölçüt/tanım" diye etiketlenir; ikinci BLOCK ya da ölçüt bulgusu kullanıcıya gider. Küçük örneklemde T3 yalnız şansla (%1) kalabilir; bu bir "ölçüt" değişikliği gerekçesi değildir, gate sınıflar.

### 5.2 Üretim: başarı (Ek S :139; sözleşme :164; static39.py `run_a` `crit`)

`report.success` = tüm testler geçti ∧ durdurma yok ∧ kayıt sayısı tamam (`criteria.complete`: gerçek nokta × 4):

| Test | Ölçüt | Kaynak |
|---|---|---|
| T2 | gürültüsüz z ile düz başlangıçlı WLS x*'ı bulur: max\|x̂ − x*\| < 1e-6, bütün noktalar; test bölmesi için yalnız geçti/kaldı ve sayı | Ek S :131; sözleşme :164 |
| T3 | temiz J ile χ²(209 − 77 = 132) uyumu, KS, **p > 0,01**; yalnız test dışı, `se_code = ok` | Ek S :132; sözleşme :164 (dof 132) |
| T7 | şema 1.3.0-39: pozitif + 3 negatif + tamlık; `record_id` sütunu | sözleşme :164, :288-289 |
| T8 | hiçbir `group_id` birden fazla bölmede yok; bölme dosyalarıyla birebir | Ek S :134 |
| T13b-a | T13a'nın 10 çapası (ana 5 + ek 5) ayrı süreçte bit düzeyinde aynı | Ek S :135, :168-173; sözleşme :164 |
| **T16 (S7)** | aşağıda | S7 :31-52 |
| S-T0 | `wls_masked` tam maskede `gen_core39.wls` ile bit düzeyinde aynı (50 kayıt) | Ek S :137 |

**T16 (S7 kuralı; anahtar 406):** seçim 200 test dışı kayıt × 2 bozulmuş başlangıç (V ~ U[0,95; 1,05], θ ~ U[−0,1; 0,1] rad) değişmez (S7 :33); J_düz ve J_sars Σ(r/σ)² ile hesaplanır, tol_J = 1e-6 · max(1, J_düz); ayrı en küçük = \|J_sars − J_düz\| > tol_J, iki yönlü sayılır (`multimin_low`, `multimin_high`; S7 :34-36). **Geçme** = çekirdek ölçüt (aynı havzada en az bir başlangıç ∧ aynı havzadaki her başlangıçta max\|Δx̂\| < 1e-4; S7 :37-39) ∧ tavan **multimin_low + multimin_high ≤ ⌊c_max · n_starts⌋**, c_max = %1, n_starts = 2·(seçilen − skipped); nominal 400 ⇒ en çok 4 vaka (S7 :40-45; `static39.py:44, 467-480`). Tavan aşılırsa `success = false` ve kullanıcıya gidilir; eşik sonradan değişmez (S7 :45). Rapor `tests.T16` altında `multimin_low/high`, `n_starts`, `skipped`, `allowed`, `multimin_rate`, `c_max`, `tol_J_rule`, `max_diff_same_basin`, `max_rel_dJ_same_basin`, `multimin_records` taşır; `multimin_records` kayıt kimlikleri veri kartına girer, kayıt şeması değişmez (S7 :46-49). Denetçi T16'yı bağımsız yeniden hesaplar; uyuşmazlık denetimi düşürür (S7 :51; `audit_static39.py:629`).

### 5.3 Durdurma koşulları (Ek S :115-125; sözleşme §5.2 "Ek S §4 aynen", :161; yalnız test dışı kayıtlarla)

1. T2: test dışı ilk 50 noktada hata ≥ 1e-6 ⇒ `stop('t2_first50')`.
2. Test dışı ilk 2.000 kayıtta yakınsamama (`se_code ≠ ok`) oranı > %0,5 ⇒ durur (`nonconv_first2000`).
3. Bütçe aşımı (`time − T0 > butce_s`) ⇒ durur; grup sonunda denetlenir (`static39.py:597`). Sonrasında yeni onay eki ve kullanıcı onayı olmadan yeniden koşu yoktur (sürdürme `T0`'ı sıfırlar, `:567`).
4. **T3 kalırsa** (önceden kayıtlı; Ek S :125): S-a başarısız sayılır, kullanıcıya gidilir; σ ya da WLS ağırlıkları yeni bir ek ve gate olmadan değiştirilmez.
5. T16 tavanı aşılırsa (S7 :45): `success = false`, kullanıcıya.

Her durdurma raporlanır; eşikler sonuca bakılarak değiştirilmez (Ek S :123; AGENTS kural 5). Bütçe durmasında artış yalnız yeni onay eki (yeni onay) ile, tavan 4 sa içinde.

### 5.4 Denetim (`audit_static39.py`; `generator`'ı içe aktarmaz)

Kayıt sayıları (nokta × 4), z − h_true tutarlılığı (biçim), sanal kanallarda z = 0, J = Σ(r/σ)², T3 (test dışı), T8, `se_code` sayımları, T13b ham dosyası, **T16'nın bağımsız yeniden hesabı**, erişim günlüğü, c3 kural dosyası ve sözleşme tablosu, manifest dosya SHA'ları, σ/|h| göreli gürültü tablosu (`relative_noise`, `audit_static39.py:292-308`) (Ek S :155-166; sözleşme :269; `audit_static39.py:1-15`). PASS ölçütü: `audit.json` `pass_ = true`, çıkış 0.

## 6. Test hijyeni (AGENTS kural 1; Ek S :175-178; sözleşme :294)

| Bölme | Ne okunur / hesaplanır | Kod |
|---|---|---|
| `train`, `val`, `cal` ("test dışı", `STAT_SPLITS`) | T3, durdurma istatistikleri, T16 havuzu, bölme-bazlı betimleyici tablolar (yakınsama, J ortalaması ve KS p, \|\|x̂ − x\*\|\|∞, sanal kalıntı, P̂ hata dağılımı yalnız `train`), σ/\|h\| tablosu | `static39.py:36-37`; `kind_stat` `:141-143` |
| `test` | **yalnız**: üretim (`write`), yapısal denetim (`structural-check`), sayım (`count`), dışa aktarım (`export`); T2/T6/T13b/biçim denetimleri geçti/kaldı ve sayı. J, kalıntı, hata dağılımı, `x_err` yok | `REC_KINDS_TEST` `:111`; başka rolle açma `RuntimeError` `:137`; `by[s]` yalnız `n` ve `se_code` sayımı |
| etiket dosyaları | **hiç açılmaz** (`labels.json` erişim günlüğünde olmamalı; denetçi `labels_opened` sınar) | kod notu :124 |
| kalibrasyon | M1/M-39 modellemesinde açılmaz (AGENTS kural 1); bu **veri üretim adımında** test dışı sayılır — bkz. §8 [A-1] | |

`features_primary.npz` test kayıtlarını da içerir ama kimlikle ayrıdır; M-39'da `record_id` ile süzülür (sözleşme :289).

## 7. Çıktılar, SHA kaydı, yedek, gate

- **Klasör `runs/ieee39_static_a_1e2ab319/`:** `records_g<gid>.npz` ×120, `records_index.jsonl`, `constants.json`, `manifest.json`, `run_log.jsonl`, `access_log.jsonl`, `report.json`, `audit.json`, `features_primary.npz`, `env_pip_freeze.txt`, `t13b_repro.jsonl` [S, `static39.py` çıktıları; tam liste kilit ekinde `static_a_files`].
- **Kaydedilecek SHA'lar (DURUM'a):** `report.json`, `audit.json`, `manifest.json`, `features_primary.npz`, onay eki, kilit eki `_ek_Sa39` ve `static_a_files` sözlüğü (araç hesaplar). Dondurulmuş kartın SHA'sı dondurma anında DURUM'a yazılır.
- **Yedek (plan v4 §3 (i)-(iv), :74-79):** `write_lock39 sa` sonrası `runs/ieee39_static_a_1e2ab319/` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json` ile onay eki C:'den E: ağacında aynı göreli yola kopyalanır; kilit eki `static_a_files` SHA'larına göre denetlenir; E:'de `verify_locks39.py --root <E:> --runs-root <E:…\runs> --require sa` çalıştırılır; yollar `.git/info/exclude`'a eklenir; commit edilmez. Yedek denetimi düşerse zincir durmaz, kullanıcıya bildirilir, kopya yinelenir. Duman klasörü de kanıt olarak kopyalanır [Ö].
- **Gate (B3):** kapı girdileri: `report.json`, `audit.json`, `run_log.jsonl`, `access_log.jsonl`, `manifest.json`. Gate kontrolleri: tüm testler ve T16 sayıları (S7 alanları), durdurma yok; bütçe durması yok (toplam süre `butce_s`'e karşı raporlanır, aşım kullanıcıya gider), test hijyeni (erişim günlüğü), `clean_false_alarm` (temiz `stealth_pass` yanlış alarmı ≈ %40 [E, sözleşme :275] ve `stealth_pass_cal`), σ/|h| tablosu raporlanmış, onay eki ve kod SHA zinciri, 72 eğitim kaydının tohumdan bağımsız yeniden üretimi (IEEE14 gate emsali, `docs/DURUM.md:245`). PASS → `write_lock39 sa` → E: yedeği → S-b39 kartı (§ ön koşul).
- **Sonraki adım:** B4a (S-b39 duman). Duman klasörü `ieee39_static_a_smoke_1e2ab319/` S-b39 dumanı için yerinde kalır, silinmez ve yeniden adlandırılmaz.

## 8. [A] → [K] önerileri (kullanıcı teyidi gerekir)

`IEEE39_STATIK_KOD_NOTU.md` açık maddelerinden S-a39 ve S-b39 kartlarına bağlanan dördü burada [K] öneri olarak yazılır (`SONRAKI_ADIMLAR_FABLE_INCELEMESI.md:76`). **Kullanıcı teyidi verilene kadar [K] değil, [Ö]'dür.** [A-6] ve [A-7] M-39 ön kaydına ertelenir (aynı yer; kod notu :106-107) ve bu kartta çözülmez.

| # | Konu | [K] öneri (kullanıcı teyidi gerekir) |
|---|---|---|
| **A-1** | Kalibrasyon bölmesi (kod notu :101) | Sözleşme §8 ve Ek S E3 "test dışı" = `train + val + cal` der (sözleşme :294; Ek S :27) ve IEEE14 S-a/S-b böyle koştu (`STAT`). Kod bunu izler (`STAT_SPLITS`). **Öneri:** T3, durdurma, büyüklük havuzu ve T16 havuzu `cal`'ı içerir; `cal` bu adımda model uydurma, eşik ya da seçim için kullanılmaz; "kalibrasyon M1'de açılmaz" kuralı (AGENTS kural 1) modelleme adımları içindir ve M-39 ön kaydında korunur |
| **A-9** | Sabit gözlemlenemez RTU kümeleri, S-T5 (kod notu :109) | Kümeler (5 çift; 6 asgari üçlü; sınır üçlüsü (15, 20, 22)) kod sınamasına sabit yazılıdır; C2 sonuç gate'i S-T5 ve S-T12'yi gerçek çekirdekle bağımsız yeniden üretti [S, `docs/DURUM "C2 sonuç gate'i (Opus): PASS" kaydı (ilk C2)]. **Öneri:** bu kümeler kabul edilir; sınır üçlüsü (oran 6,4e-9) sözleşme :254-255'in önceden belirttiği "ölçüt rank'tan biraz fazla eler" durumudur ve raporda belirtilir; S-a39 koşusunda uygulanmaz (S-b39'u ilgilendirir) |
| **A-13** | Bütçe (kod notu :113) | Onay eki `butce_s` **zorunlu** ve ≤ sözleşme tavanı (S-a 4 sa, S-b 36 sa) olmalı (`static39.py:236`); tavanlar duman varsayılanı değil, onaydaki üst sınırdır (sözleşme :302 "geçici üst sınırlar"). **Öneri:** `butce_s` ölçülmüş kestirim × pay, bu kartta 3.600 s (§3); aşan koşu durur ve yeni onay ister |
| **A-17** | "Temel vaka" (σ/\|h\| tablosu, kod notu :135, :141) | Denetçi tablosu: test dışı noktalar; satırlar `all_nontest`, `anchors_only`, `base_topology`, `alpha_near_1` (\|α − 1\| ≤ 0,05). Gerçek ANDES temel vaka güç akışı denetçide yok (`audit_static39.py:292-298`). **Öneri:** "temel vaka" = α ≈ 1 çapa/komşu alt kümesi olarak kabul edilir; tablo betimleyicidir (ölçüt yok); veri kartında "σ/\|h\| α ≈ 1 alt kümesinde" diye etiketlenir; ANDES temel vakasıyla bire bir karşılaştırma iddia edilmez |

## 9. Kullanıcıya sunulacak metin: **tek onay, dört satır** (plan v4 §4.1 listesi, :114-124; plan §2 :43 "tek bir evet")

Bu metin S-b39 kartında da aynen geçerlidir; S-b39 kartı P8 ve §9 bu tek "evet"e atıf yapar, ayrı ikinci onay istenmez [Ö; varsayılan]. İki ayrı onay (S-a39, sonra S-b39) plandan sapma olur ve yalnız kullanıcı isterse yapılır.

> | Adım | Komut | Girdi | Kayıt | TDS | Süreç | Ölçülmüş kestirim | `butce_s` | Tavan |
> |---|---|---|---|---|---|---|---|---|
> | S-a39 duman | `static39.py --stage a --smoke 20` | ilk 20 eğitim grubu | ≈ 2.400 temiz | 0 | 1 | 249 s [Ö, S bileşenlerinden: 41 + 10,4·20]; yük altında ≈ 291 s | 3.600 s (smoke varsayılanı) | 1 sa |
> | S-a39 | `static39.py --stage a --approved` | `analiz_kumesi_kilidi_ieee39.json` (120 grup) | 14.400 | 0 | 1 | 0,36 sa; yük altında 0,41 sa [S, C2 `0983fee7…`] | 3.600 s | 4 sa |
> | S-b39 duman | `static39.py --stage b --smoke 20` | S-a39 duman çıktısı | ≈ 21.600 türev | 0 | 1 | 4.290 s (1,19 sa) [Ö, S bileşenlerinden: 110 + 209·20]; yük altında ≈ 1,39 sa | 7.200 s (smoke varsayılanı) | 2 sa |
> | S-b39 | `static39.py --stage b --approved --sa-dir runs/ieee39_static_a_1e2ab319` | S-a39 çıktısı | ≤ 129.600 | 0 | 1 | 6,99 sa; yük altında 8,20 sa [S, C2 `0983fee7…`] | 64.800 s (18 sa) | 36 sa |
>
> **Başlamama kuralı (iki üretim satırı için):** W = ilgili dumanın `wall_s_total` değeri; P = sabit + (W − sabit) × n_groups / 20 (S-a: sabit 41 s; S-b: sabit 110 s; n_groups = 120, fallback (c) ise 60); ayrıca dumanın `run_log` `group_done` olaylarından bant başına grup süresi alınır ve dumanın yalnız bant 0–1'i kapsadığı için **yavaş bantla** P_yavaş hesaplanır. Üretim yalnız P ≤ L ve P_yavaş ≤ L ise başlar; L = min(0,6 × `butce_s`, tavan): S-a 2.160 s, S-b 38.880 s. Aksi hâlde başlamaz ve size sorulur. W, P ve karar başlatmadan önce DURUM'a yazılır.
>
> Çıktı ≈ 0,2 GB (S-a) ve ≈ 1,5 GB (S-b) [Ö]. Süreler kestirimdir. S-b39 üretimi birkaç saat sürer: Windows Update'in 20 Kasım'a kadar duraklatılmasını ya da yeniden başlatma riskinin yazıyla kabulünü gerektirir (plan :68-69); S-a39 için şart değildir. Bütçe durması olursa aynı komutla sürdürme yapılmaz; yeni onay istenir.
>
> Onaylıyor musunuz? ("evet" dört satırı kapsar; yalnız kestirimi tavanın içinde kalan satırlar.)

## 10. Kullanıcı kararları (öneriyle)

| # | Karar | Öneri |
|---|---|---|
| U1 | Duman N | **20** (S-b39 dumanıyla aynı; bant 0 ve 1; 249 s). Alternatifler: 12 (yalnız bant 0), 28 (üst sınır; S-b dumanında 2 sa tavanına pay yok) |
| U2 | Üretim `butce_s` | **3.600 s** |
| U3 | [A-1] cal test dışıdır | **Evet** (IEEE14 emsali; sözleşme :294) |
| U4 | [A-9] sabit kümeler | **Kabul** (C2 gate'iyle yeniden üretildi) |
| U5 | [A-13] bütçe zorunlu ve ≤ tavan | **Kabul** |
| U6 | [A-17] "temel vaka" = α ≈ 1 alt kümesi | **Kabul**, etiketli betimleyici |
| U7 | Statik koşuda `--lock-run` | **Evet** (AGENTS kural 7'nin zorlayıcısı) |
| U8 | Kart dondurma adı `on_kayit/IEEE39_KOSU_KARTI_Sa39.md` | **Evet** |
| U9 | Onay biçimi | **Tek "evet", dört satır** (plan §2); iki ayrı onay plandan sapmadır |

## 11. Kanıt sınırı ve belirlenemeyenler

- Süre ve disk kestirimleri C2'nin eğitim kaydı ölçümüne dayanır; üretim farkı olabilir (IEEE14 S-b'de [Ö] kestirim 1–2 sa idi, ölçülen 2,95 sa: 1,5–3 kat [S, `docs/DURUM.md:253`; Ek S-b :211]).
- C: klonunun kod sürümü (`00a8e9a`) ve `.venv-andes` pip freeze SHA'sı bu görevde denetlenemedi (C: ağacına dokunulmadı); onay eki aracı pip SHA'sını koşu ortamıyla eşler ve C2 manifestindeki `7ff49d0b…` ile karşılaştırılması §4.4'tedir.
- Statik komutun `ieee39_makine.sh --lock-run` altında çalışması denenmedi.
- Farklı N'li (S-a N = 28, S-b N = 20) duman düzeni sınanmadı; eşit N önerilir.
