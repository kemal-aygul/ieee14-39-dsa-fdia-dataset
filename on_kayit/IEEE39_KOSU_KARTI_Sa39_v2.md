# IEEE39 koşu kartı: S-a39 (temiz statik adım; duman + üretim), v2 (S8, sürüm8 `88d748d4`)

**Durum:** dondurulmuş, 11 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK (B1–B7, hepsi yalnız yürütme; gate metniyle düzeltildi), tur 2 PASS. Gate'li taslak `plan_taslak/IEEE39_KOSU_KARTI_Sa39_v2.md`, SHA `605e1fbd2f4f1fc5053485c94f9166cda7ba8a7807e8c5f13d892124a6d1f68d`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır. Yeni §4.1 "evet" Sa39 v2 §9'daki dört satırlı tek metne istenir (S8 §6 madde 5); 8 Kasım onayı bu sürüm için geçerli değildir.
- **Neden v2:** sözleşme değişikliği S8 (`on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md`, SHA `70169642…`) T16 kuralını (S7 §2 madde 2–5) ve statik kodu değiştirdi; yeni sürüm8 `88d748d4` (kod commit `c0d7e5e`). S8 §4 "Kartlar ve plan": kartlar `_v2` adıyla yeniden gate'ten geçip dondurulur.
- **Dondurulmuş v1 kart** `on_kayit/IEEE39_KOSU_KARTI_Sa39.md` (SHA `4e153872…`, sürüm8 `1e2ab319`) değiştirilmez ve kanıt olarak kalır. Bu v2, v1'den yalnız S8'in ve yeni sürümün gerektirdiği yerlerde ayrılır: (1) sürüm8 `1e2ab319` → `88d748d4` (klasörler, ek adları, komutlar); (2) T16 ölçütü S8 §2'ye göredir (c_max = %1 ve n_starts S7'den korunur); (3) kod SHA tablosu ve S8 kod gate'i; (4) yeni C2 raporu `262d7342…` (C2 sonuç gate PASS); (5) §2.1 geçersiz kılınan kanıt; (6) §7'ye S8 §4 bit karşılaştırması; (7) [A-1], [A-9], [A-13], [A-17] [K]; (8) §9 yeni sürümün komutları ve yolları; (9) satır atıfları kod commit `c0d7e5e`'ye göre yeniden hesaplandı; (10) v1 donmasından sonraki durum güncellemeleri [S/K]: B2 kilidi tamam (P1), [A] teyitleriyle ret yolunun kapanması (P11), `--lock-run` B3a'da sınandı, Windows Update koşulu karşılandı; (11) B3a/B3 gate notlarının istediği W_done, P(W_done), 6 × W_done kaydı ve eski sürüm8 ölçümleri (yalnız kayıt; kural ve L değişmez); (12) P5 listesinden `labelval39.py` çıkarıldı (statik kod zincirinde değil).
- **Kullanıcı kararları [K, 8 Kasım 2026, "Öneriler uygun"]** (DURUM kaydı "Kullanıcı kararı [K, 8 Kasım 2026 20:12]"; bu kart sürüm8'i değiştirse de kararlar geçerli kalır): dört satırlı §4.1 listesi için **tek** "evet" ve %60 başlamama kuralı; duman N = 20; `butce_s` 3.600 s (S-a) ve 64.800 s (S-b); [A-1] (cal test dışı sayılır), [A-9], [A-13], [A-17] teyit edildi (DURUM aynı kayıt, madde 3 ve 4). **8 Kasım "evet"i ve eski onay eki a (`cd5e6479…`) yeni sürüm8 için geçerli değildir** (S8 §4 "Yeniden koşular"; §6 madde 5). S8 kararları [K, 11 Kasım 2026, "(i) S8 değişikliği" ve "Hepsi öneriyle uygun"] (DURUM "S8 donduruldu" kaydı).
- **Windows Update:** S-b39 üretimi için duraklatma ≥ 20 Kasım koşulu karşılanıyor (`PauseUpdatesExpiryTime` = 2026-11-22T17:28:25Z [S, DURUM "Windows Update [K, S, 8 Kasım 2026]" kaydı]); ayrıntı S-b39 v2 kartı P9. Onay ekinin `kosu_karti` alanı dondurulmuş `_v2` dosyasını gösterir.

**Kanıt etiketleri:** [R] rehber, [K] karar, [Ö] öneri, [S] ölçülmüş (dosya yolu), [E] keşif, [A] açık karar (kök `AGENTS.md` kural 4). Bu kartta [K] olarak yazılan her satır ya dondurulmuş kaynağa atıflıdır ya da "kullanıcı teyidi gerekir" ibaresi taşır.

**Bağlayıcı kaynaklar** (SHA'lar E: ağacında yeniden hesaplandı [S]): `on_kayit/IEEE39_VERI_SOZLESMESI.md` (`35e7810f…`), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md` (`6ca1bb35…`; §2 madde 2–5 S8 ile değişti; c_max = %1, n_starts ve diğer maddeler geçerli), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md` (`70169642…`; T16 sınıflaması, sürüm son ekli adlar), `on_kayit/EK_S_STATIK_TEMIZ.md` (`567d7546…`), `on_kayit/EK_Sb_SIBER_TUREVLER.md` (`cec5d55b…`), `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md` (`35e9f919…`), `plan_taslak/IEEE39_OTONOM_YURUTME_PLANI.md` v4 (`6bf06f93…`, taslak klasöründe). Çelişkide T16 için S8 > S7; genel olarak sözleşme > Ek S (Ek S IEEE14 metnidir; IEEE39 boyutları sözleşme §5 ile gelir: sözleşme :12-16, :144-166).

**IEEE14 emsali:** S-a (2 Kasım) tek onayla 14.400 kayıt, 338 s, bütçe 3.600 s, `success = true` [S, docs/DURUM "2 Kasım 16:30–16:36, S-a üretim koşusu" kaydı]. IEEE14'te yürütme onayı ayrı bir ek dosyasıyla kaydedilmedi; kilit eki `decisions` alanı yalnız tasarım kararlarını (A6) taşır [S, `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json`]. IEEE39'da onay eki fail-closed zorunludur (sözleşme :312; `static39.py:224-261`).

---

## 1. Amaç, kapsam, kanıt türü

- **Üretir:** kilitli 120 grup × 30 nokta = 3.600 noktanın her biri için 4 gürültülü temiz ölçüm ve WLS-SSE çıktısı, yani **14.400 temiz kayıt** (A39-6 (a) [K]; sözleşme :25, :328; gerçek nokta sayısı `layout`'tan türetilir, ana koşuda 1.800 nokta [S, `runs/ieee39_full_v1/points.json`]). Ek olarak `features_primary.npz` (şema 1.3.0-39, `record_id` sütunlu), `report.json`, `manifest.json`, `access_log.jsonl`.
- **Yetkilendirmez / üretmez:** DSA ya da saldırı tespiti modeli, S-b39 türevleri, test bölmesi istatistiği, σ veya WLS değişikliği, veri yayımı, kilit eki `_ek_Sa39_88d748d4`'ün kendiliğinden yazılması (yazım ayrı adım, gate sonrası).
- **Kanıt türü:** üretilmiş veri ve kabul testleri [S, koşudan sonra]. Hiçbir sayı bu kartta ölçülmüş sonuç değildir; süre kestirimleri C2 kod sınamasından gelir ([S] kestirim kaynağı, [Ö] üretim süresi). Başarı kanıtı `report.json` + `audit.json` + gate'tir.
- **Sınır:** IEEE39 σ'ları mutlak pu'dur ve okumayla orantılı değildir (A6 [K], sözleşme :49, :277). Medyan σ/|Pf| IEEE39'da %0,76, IEEE14'te %12,9 [E, sözleşme :277]; bu fark rapor ve veri kartında açıkça yazılır (inceleme #10, `SONRAKI_ADIMLAR_FABLE_INCELEMESI.md:48`).
- **v2 bağlamı [S, S8 §1, §4]:** S-b39 dumanı (eski sürüm8) T16'da düştü; gate tanısı eşit-J'li iki kök ve 2π/işaret alias'ıydı (kod hatası yok). S8 T16 sınıflamasını kanonik durum uzaklığına taşıdı. Bu yüzden S-a39 duman ve üretim yeni sürüm8 ile yeniden koşulur. Eski S-a39 üretiminde T16 S7 altında 400/400 aynı havza, en büyük fark 3,3e-9 idi [S, S8 §5]. S8 altında aynı sonuç beklenir (400 aynı çözüm, alt = 0) [E, S8 §5]; yeni sürümde ölçülmedi.

## 2. Ön koşullar (onay listesi; plan v4 §4 satır B3a/B3, yeniden koşu notu: `plan_taslak/IEEE39_OTONOM_YURUTME_PLANI_v5_notu.md`)

| # | Koşul | Durum / kanıt |
|---|---|---|
| P1 | **B2 ana kilit** `on_kayit/analiz_kumesi_kilidi_ieee39.json` yazılmış ve `verify_locks39.py --require main` geçmiş. Duman koşusu da kilit ister: `check_inputs` kilidi her kipte doğrular (`static39.py:263-289`). B2 kilidi S8'de yeniden yazılmaz ve `static39`'u bağlamaz; kilitteki `writer_sha256` (`e9a0435a…`) yeni `write_lock39.py` (`dffc6ef0…`) ile uyuşmaz, bu yüzden `write_lock39 main --dry` kilidi yeniden üretemez (S8 §4; DURUM notu) | **Tamam** [S]: kilit SHA `84c31cbf…`; eski `verify_locks39` ile 55 eşleşme, 0 sorun (C: ve E:) [DURUM "B2 kilidi" kaydı]. Yeni `verify_locks39.py` (`86f76443…`) ile `--require main`: 189 eşleşme, 0 sorun [S, DURUM "B2 ana kilidi notu", 11 Kasım; kart gate'inde E:'de yeniden koşuldu, çıkış 0] |
| P2 | **C1 kod gate PASS** (`static_core39.py`, `c3_rules39.json`, `feature_schema_ieee39_1.3.0.json`) | PASS: tur 1 BLOCK, tur 2 BLOCK, tur 3 PASS; kod commit `26db5cc` (mesajında "kod gate tur 3 PASS") [S, `docs/DURUM` "C1 kayıt düzeltmesi" kaydı]. Diğer dosyaları aşağıdaki tablodaki sonraki gate'ler kapsar. `IEEE39_STATIK_KOD_NOTU.md:3` ("kod gate'ine girmemiştir") bayattır (inceleme #15, `…FABLE_INCELEMESI.md:60`) |
| P3 | **C1′ kod gate PASS** (S7 + #1, #11, #12 düzeltmeleri) | PASS, tur 2 [S, `docs/DURUM "C1′ kod düzeltmeleri: kod gate tur 1 BLOCK, tur 2 PASS" kaydı; commit `137c440`] |
| P4 | **S7 ve S8 dondurulmuş** (S7 `6ca1bb35…`, S8 `70169642…`); `C_MAX_T16` = %1 (S7 değeri S8'de korunur) | Evet [S, `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md:3`; `static39.py:42`] |
| P5 | **C4 kod gate PASS** (v1: `write_lock39.py` `e9a0435a…`, `code_test_static39.py` `9ba405cd…`, `verify_locks39.py` `f66204e1…`); S8 bu üç dosyayı değiştirdi: güncel SHA'lar aşağıdaki tabloda, kapsayan gate S8 kod gate'idir (P13) | C4: PASS tur 2 [S, `docs/DURUM "C4 kod gate'i tur 2: PASS" kaydı]; güncel dosyalar için P13 |
| P6 | **C2 sonuç gate PASS (yeni C2)**: rapor `runs/ieee39_static_codetest_88d748d4/report.json`, SHA `262d7342f542c2acbe3a4273bf94aa1fc204b09e39ba17d3097046609eba9f64`, `all_pass` true, `manifest.generator_version[:8]` = `88d748d4` | **PASS** [S]: yeni C2 C:'de 11 Kasım 10:20–10:28 koştu, 33/33 test, `CIKIS 0`, TDS 0; E: yedeği 553 dosya bayt eşit. C2 sonuç gate'i (Opus) PASS: CT_CROSS SHA'ları HEAD `c0d7e5e`'den yeniden hesaplandı, `manifest.generator_version` = `88d748d4…`; C: HEAD `c0d7e5e` [S, DURUM "C2 (S8 kodu)" girdisi]. Rapor, kod dosyaları değişirse bayatlar (`CT_CROSS`, `static39.py:219`; `verify_annex`, `:224-261`). Eski C2 raporu (`0983fee7…`, sürüm8 `1e2ab319`) onay eki için geçerli değildir; yalnız hız dayanağıdır (§3) |
| P7 | **C3: bu kart gate'ten geçmiş ve `on_kayit/`'e dondurulmuş** | Bekliyor |
| P8 | **§4.1 kullanıcı "evet" (yeni)**: dört satırlı **tek** metin (§9: S-a39 duman, S-a39, S-b39 duman, S-b39; S-b39 v2 kartı P8 ve §9 bu metne atıf yapar). **Bu v2 kart gate'ten geçip `on_kayit/IEEE39_KOSU_KARTI_Sa39_v2.md` olarak dondurulduktan sonra** istenir (S8 §6 madde 5); 8 Kasım "evet"i geçerli değildir; yeni onay eki a yeni tarihi taşır; yanıt DURUM'a yazılır | Bekliyor (kart gate'inden sonra) |
| P9 | Bellek (§3: boş commit ≥ 6 GB, boş fiziksel ≥ 0,5 GB; `static39` içinde bellek durması yoktur) ve C: boş alanı ≥ 10 GB (K1:50; plan :56) | Her koşudan hemen önce |
| P10 | Yürütme planı v4 §5 "tek büyük koşu": L-val, A8 ya da başka bir TDS/statik koşu sürmüyor | Her koşudan hemen önce |
| P11 | **Kullanıcının [A-1], [A-9], [A-13], [A-17] teyidi** DURUM'a yazılmış | **Tamam [K, 8 Kasım 2026]:** DURUM "Kullanıcı kararı [K, 8 Kasım 2026 20:12]" kaydı (yanıt «Öneriler uygun»), madde 3 ([A-1]) ve madde 4 ([A-9], [A-13], [A-17]). S8 bu teyitleri değiştirmedi (STAT_SPLITS ve [A-9] kümeleri yeni kodda aynı: `static39.py:34`). Ret yolu kapandı |
| P12 | **Eski S-a39 üretim klasörü** `runs/ieee39_static_a_1e2ab319` yerinde ve değişmemiş (§7 gate karşılaştırmasının referansı); yeni klasör adları (`runs/ieee39_static_a_smoke_88d748d4`, `runs/ieee39_static_a_88d748d4`) yok ya da boş (`static39.py:396`); yeni onay eki (`…_a_88d748d4.json`) ve kilit eki (`…_ek_Sa39_88d748d4.json`) `on_kayit/` altında yok (araç var olan dosyayı yazmaz: `write_lock39.py:83-88`) | Her koşudan önce [Ö] |
| P13 | **S8 kod gate PASS**: tur 1 BLOCK (B1: denetçi `j_barrier` karşılaştırma toleransı), tur 2 PASS; commit `c0d7e5e`, sürüm8 `88d748d4` | PASS [S, DURUM "S8 kod gate'i (Opus)" kaydı; commit `c0d7e5e` mesajı "kod gate tur 2 PASS"] |

**Kod dosyası → kapsayan gate** (`REQUIRED_CODE`, `static39.py:46`; `CT_CROSS`, `static39.py:219`; SHA'lar kod commit `c0d7e5e` çalışma ağacında yeniden hesaplandı [S, `sha256sum`]; sürüm8 = sha256(`gen_core39.py` ‖ `static_core39.py` ‖ `static39.py`) ilk 8 hane = `88d748d4` [S, aynı hesap, `gen_core39.code_version`]; kod dosyalarında `git status` temiz [S]). "Eski SHA" sütunu dondurulmuş v1 kartındaki değerdir:

| Dosya | SHA-256 (güncel) | Eski SHA | Kapsayan gate |
|---|---|---|---|
| `generator/static_core39.py` | `87e813e4…` | aynı | C1 (tur 3 PASS, `26db5cc`); S8'de değişmedi (S8 §4) |
| `c3_rules39.json` | `db110310…` | aynı | C1 |
| `feature_schema_ieee39_1.3.0.json` | `a0c2fe83…` | aynı | C1 |
| `generator/gen_core39.py` | `e6de3220…` | aynı | dondurulmuş (AGENTS kural 3) |
| `generator/static39.py` | `35955a46…` | `f607c4db…` | **S8 kod gate** (tur 1 BLOCK, tur 2 PASS, commit `c0d7e5e`) |
| `generator/audit_static39.py` | `b319a639…` | `4d35f20a…` | S8 kod gate |
| `generator/code_test_static39.py` | `49ef4c52…` | `9ba405cd…` | S8 kod gate |
| `generator/write_lock39.py` (`REQUIRED_CODE`/`CT_CROSS` dışı; onay eki ve kilit eki yazıcısı) | `dffc6ef0…` | `e9a0435a…` | S8 kod gate |
| `generator/verify_locks39.py` (`CT_CROSS`) | `86f76443…` | `f66204e1…` | S8 kod gate |
| `generator/combined_report39.py` (`CT_CROSS`) | `361f10d3…` | aynı | B2 ana kilidi ve `CT_CROSS`; S8'de değişmedi (S8 §4) |

**S8 kod gate [S]:** commit `c0d7e5e` ("S8 kodu (T16 kanonik durum uzaklığı, sürüm son ekli kilitler), kod gate tur 2 PASS; sürüm8 88d748d4"; `git log`) beş dosyayı değiştirdi: `static39.py`, `audit_static39.py`, `code_test_static39.py`, `verify_locks39.py`, `write_lock39.py`. Gate turları: **tur 1 BLOCK** (bulgu B1: denetçinin `j_barrier` karşılaştırma toleransı), **tur 2 PASS**. Tur ayrıntısı [S, DURUM "S8 kod gate'i (Opus)" kaydı]. `git diff c0d7e5e~1 c0d7e5e -- generator/static39.py` yalnız T16 sınıflaması, `s8_sha`, `s8_sha256` alanı ve sürüm son ekli adlarda değişiklik gösterir; kayıt üreten kod (`gen_core39.py`, `static_core39.py`) değişmedi [S, diff okundu].

### 2.1 Geçersiz kılınan kanıt (S8 §4; AGENTS kural 2)

Aşağıdakiler yeni sürüm8 `88d748d4` için **geçersizdir** ama silinmez, değiştirilmez, yeniden adlandırılmaz; kanıt olarak kalır ve DURUM'a kaydedilir (S8 §4 "Geçersiz kılınan ama kanıt olarak kalan dosyalar"). Hiçbiri yeni koşuya girdi olarak sayılmaz: `locate_sa` farklı kod sürümünü reddeder (`static39.py:697-731`), varsayılan onay eki ve kilit eki adları sürüm son ekli olduğu için eski dosyalar bulunmaz (`static39.py:49-50, 99`) ve `verify_locks39 --require sa|sb` yalnız sürüm son ekli eki kabul eder (S8 §4).

| Dosya / klasör | SHA / kimlik | Neden geçersiz |
|---|---|---|
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json` (eski Sa39 kilit eki) | `626fb6f136ba35fc65cc171daa0ca9b784d99429303875bcd8925fec132553ef` [S, `sha256sum`; DURUM "Sa39 kilit eki" kaydı] | sürüm8 `1e2ab319`, T16 S7 kuralı |
| `on_kayit/IEEE39_STATIK_KOSU_ONAYI_a.json` (eski onay eki a) | `cd5e64790f404a4d992a45c3bba832760f66928381bda5e76b64e9e416c333aa` [S, `sha256sum`; DURUM "Onay eki" kaydı] | `kod_sha256` eski (static39 `f607c4db…`, audit `4d35f20a…`, code_test `9ba405cd…`); `kodtest_rapor_sha256` eski C2 `0983fee7…`; `s8_sha256` yok; `kosu_karti` v1 kart (`4e153872…`); onay tarihi 2026-11-08 (S8 §6 madde 5). `s7_sha256` (`6ca1bb35…`) günceldir. |
| `runs/ieee39_static_a_smoke_1e2ab319` | – (B3a; DURUM "B3a: S-a39 duman" kaydı) | eski sürüm8 duman |
| `runs/ieee39_static_a_1e2ab319` | `report.json` `fb29b52f…`, `audit.json` `7e58c692…`, `manifest.json` `5eaa921c…`, `features_primary.npz` `b481c67c…` [S, DURUM "B3: S-a39 üretim" kaydı] | eski sürüm8 üretim; **§7'deki bit karşılaştırmasının referansıdır, yerinde ve değişmeden kalmalıdır** |
| `runs/ieee39_static_b_smoke_1e2ab319` | – (B4a; DURUM "B4a: S-b39 duman" kaydı) | eski sürüm8 duman; T16 `core_pass` false (S7 kuralı) |
| `runs/ieee39_static_codetest_1e2ab319` (C4 sonrası C2 yeniden koşusu; A8 sürerken, yük altında hız) ve `runs/ieee39_static_codetest_1e2ab319_preC4` (ilk C2; boşta hız) | `report.json` (ilk klasör) `0983fee7344d643ea053d3e73cc2cae47baf0a45d8e54cde97a34fba0a01eaaa` [S, DURUM "C2 yeniden koşusu" kaydı] | onay eki ve `CT_CROSS` için geçersiz (sürüm8 farklı); yalnız **hız dayanağı** olarak anılır (§3) |

## 3. Parametreler

| Parametre | Değer | Gerekçe |
|---|---|---|
| Çalıştırma | C: klonu, `.venv-andes` yorumlayıcısı, tek süreç, BLAS = 1 (dosya başında zorlanır `static39.py:14-15`; manifest `blas_threads`) | plan :149; sözleşme :302 (S-K4 [K]) |
| **Duman N** | **20** eğitim grubu (sıra: grup kimliğine göre ilk N eğitim grubu; `static39.py:401-402`) | Aşağıdaki §3.1. S-b39 dumanının N'sinden küçük olamaz (§3.1) |
| Duman bütçesi | 3.600 s (kod sabiti `SMOKE_BUDGET['a']`, `static39.py:40`; plan §4.1 tavanı 1 sa) | Kestirim 41 + 10,4·20 = 249 s [Ö, S bileşenlerinden: eski C2 `speed`]; yük altında ≈ 291 s [Ö]. Eski sürüm8 dumanında ölçülen: W = `wall_s_total` 193,0 s; `done` anındaki W_done 237,8 s [S, DURUM "B3a: S-a39 duman" ve "B3a gate'i" kayıtları]; yeni sürümde ölçülecek |
| **Üretim `butce_s`** | **3.600 s (1 sa)** | **Hız dayanağı (eski C2 raporu, sürüm8 `1e2ab319`)** [S, `runs/ieee39_static_codetest_1e2ab319/report.json` `speed.estimates.S_a39`, SHA `0983fee7…`]: S-a39 0,36 sa (1.296 s, boşta, `…_preC4`); yük altında 0,41 sa (1.488 s, `…_1e2ab319`, SHA `0983fee7…`). 1.488 s × 2,4 ≈ 3.600 s; sözleşme tavanı 4 sa = 14.400 s (`BUDGET_CAP`, `static39.py:39`; sözleşme :302). **Ölçülen üretim (eski sürüm8)** [S, DURUM "B3: S-a39 üretim" kaydı]: `wall_s_total` 1.126 s (grup döngüsü), tam süre 1.191 s (döngü sonrası 65 s), yani kestirimin (1.296 s) altında ve bütçenin %33'ü. S8 T16 sınıflaması hızı değiştirebilir (T16 zaten ≈ 400 başlangıç); yeni C2 `speed`: S-a39 0,30 sa / S-b39 5,85 sa [S]; karşılaştırma §3.1; bütçe [K, 8 Kasım] değişmez |
| Başlamama kuralı | **Girdi:** W = duman `report.json` `wall_s_total`. **Hesap:** P = 41 + (W − 41) × n_groups / 20; n_groups = 120 (fallback (c) ise 60). **Bant ayrımı:** duman yalnız α bant 0–1'i kapsar (§3.1); `run_log.jsonl` `group_done` olaylarının ardışık `elapsed_s` farklarından (ilk grup hariç) grup başına süre bant bazında ortalanır ve **yavaş bantla** P_yavaş = P + (d_yavaş − d̄) × n_groups (d̄: dumandaki ortalama grup farkı; T2 gibi grup döngüsü dışındaki süreler P'de zaten vardır) hesaplanır. **Karar:** üretim yalnız P ≤ L **ve** P_yavaş ≤ L ise başlar; L = min(0,6 × `butce_s`, tavan) = min(2.160 s, 14.400 s) = 2.160 s. Aksi hâlde başlamaz, kullanıcıya sorulur. **Ek kayıt (B3a gate'i F2 ve B3 gate'i notları [S, DURUM "B3a gate'i (Opus): PASS" ve "B3 gate'i (Opus): PASS" kayıtları]):** `wall_s_total` döngü sonrası ≈ 45 s'yi içermez ve formüldeki 41 s sabiti ölçekle büyüyen T2 süresini taşır (P döngü süresini eski koşuda %14–18 düşük kestirdi); bu yüzden W, P ve P_yavaş'ın yanına `done` anındaki **W_done**, **P(W_done)** ve **6 × W_done** da kaydedilir. Kural ve L değişmez [K, 8 Kasım]; bu üç değer karar için değil, kayıt içindir. W, P, P_yavaş, bu üç değer ve karar başlatmadan önce DURUM'a yazılır | Plan :124; ≥ 1,67× pay [Ö]. Model beklentisi P ≈ 1.289 s (41 + 10,4·120) [Ö, S bileşenlerinden]. Eski sürüm8 üretiminde (W = 193,0 s) P = 953,0 s, P_yavaş = 987,7 s, W_done = 237,8 s ile P = 1.221,8 s, P_yavaş = 1.256,5 s idi [S, DURUM "B3a gate'i" kaydı]; gerçek döngü 1.126 s [S] |
| Bellek | **Başlamadan önce:** boş commit ≥ 6 GB ve boş fiziksel ≥ 0,5 GB (plan :144; §4.1 tek satırı). **Koşu sırasında:** `static39.py` ve `labelval39.py`'de bellek durması **yoktur**; yalnız `full39.py`'de vardır (`full39.py:153-164, 274-279`). Saatlik cron `CIKIS`, `stop.json`, C: boş alanı ve Windows Update durumunu **raporlar** (plan :56); boş bellek raporunu cron'a eklemek kök ajanın işidir [Ö]; cron koşuyu öldürmez (K1:51). **Süreç ölürse** (bellek, Windows Update, çökme): önce bellek denetlenir, **aynı komut** yeniden koşulur, olay DURUM'a yazılır; tekrar ölürse kullanıcıya gider. Süreç ≈ 3 GB commit [S, sözleşme :300]. **T13b alt süreci çalışırken ebeveyn süreç bellekte kalır (`run_a`'da `del rows` yoktur; `static39.py:902`'deki `del rows` `run_b` içindedir): iki Python süreci eşzamanlı yaşar, tepe commit ≈ 2 × 3 GB [Ö]; 6 GB eşiği buna dayanır** | plan §5 |
| Disk | Çıktı ≈ 0,2 GB [Ö; IEEE14 S-a 95 MB × ≈ 2,5 kanal oranı] | C: boş ≥ 10 GB |
| Windows Update | S-a39 üretimi ≈ 0,4 sa: kısa adım (plan :69; B3 satırı açıkça listelenmemiş, süresi nedeniyle kısa sayıldı [Ö]). **Duraklatılmadıysa** (duraklatma 22 Kasım 17:28Z'ye kadar sürüyor [S, DURUM "Windows Update" kaydı]; S-a39 için şart değildir) üretim 01:00–08:00 yeniden başlatma penceresi dışında başlatılır (plan :65: etkin saatler 8–1) ve bitişi pencereden önce olacak biçimde planlanır [Ö]. Zorunlu yeniden başlatma olursa kaldığı grup, aynı komutla sürdürülür (`init_out`, `static39.py:390-397`); toplam süre `wall_s_total`'dan okunur | |

### 3.1 Duman N = 20 gerekçesi [Ö]

- **Alt sınır.** S-b39 dumanı N ≥ 5 ister (C3'ün ilk 500 test dışı kaydı; plan :103; DURUM "§4.1 süre kestirimleri preC4 ölçümüne dayanır" notu (N ≥ 5)). S-b39 dumanı **S-a39 duman klasörünü** (`ieee39_static_a_smoke_<sürüm8>`) okur ve her grup için dosyasını arar; yoksa `sa_missing` ile durur (`static39.py:697-704, 848`). Bu yüzden **S-a39 duman N ≥ S-b39 duman N**. **Yeni (v2):** `runs/` altında eski sürüm8 duman klasörü (`ieee39_static_a_smoke_1e2ab319`) de durduğundan otomatik bulma ("tam bir adet") belirsiz sayılır ve durur (`static39.py:697-704`); bu yüzden S-b39 komutları `--sa-dir` verir (§9). Eşit N, tek test edilmiş düzendir [S, kod notu :93: iki dumanda da N = 1]; farklı N denetçiyle sınanmadı [doğrula]. N büyütmek gerekirse S-a39 dumanı aynı komutla sürdürülür (`init_out`).
- **Ayrım.** Eğitim gruplarının ilk 12'si α bandı 0, sonraki 12'si bant 1, ardından bant 2'dir [S, `split_assignment_ieee39.json`'dan sayıldı]: N = 12 yalnız bant 0'ı, N = 20 bant 0 ve 1'i, bant 2'ye değmek için N ≥ 25 gerekir. Üretim durdurmaları da aynı ilk grupları kullanır (C3 ilk 500 kayıt).
- **Üst sınır.** S-b39 dumanı 110 + 209·N s sürer [Ö, S bileşenlerinden]; 2 sa tavanında (`SMOKE_BUDGET['b']`) yük payı ×1,17 ile N ≤ 28 (DURUM "Ölçülmüş süre kestirimleri (§4.1 için)" kaydı ve "§4.1 süre kestirimleri preC4 ölçümüne dayanır" notu). N = 20 için 1,19 sa (yük altında 1,39 sa). N = 25 için 1,48 sa (1,73 sa; tavana %13 pay).
- **Öneri:** her iki dumanda N = 20.

- **Yeni C2 hız ölçümü [S]** (`runs/ieee39_static_codetest_88d748d4/report.json` `speed.estimates`): S-a39 0,30 sa, S-b39 5,85 sa (CPU %9,1). Eski C2: yük altında (`…_1e2ab319`, CPU %34,5) 0,41 / 8,20 sa; boşta (`…_preC4`, CPU %13,9) 0,36 / 6,99 sa. Fark makine yüküyle uyumludur [E]; kayıt üretim yolu S8'de değişmedi (C2 gate'i: veri çıktıları bayt eşit [S, DURUM "C2 (S8 kodu)"]). Başlamama kuralı C2 hızını kullanmaz: P ve P_yavaş yeni dumanın W'sinden, L = 0,6 × `butce_s`'ten hesaplanır; `butce_s` [K, 8 Kasım] değişmez. Bütçe gerekçesi ve §9 kestirim sütunu ihtiyatlı olarak eski C2'nin yavaş değerini, yanında yeni C2 değerini gösterir.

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

**4.2 Duman (B3a)** — kilit gerekir, onay eki gerekmez (`static39.py:263-265`); çıktı `runs/ieee39_static_a_smoke_88d748d4/`:
```bash
L=runs/sa39_smoke_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage a --smoke 20 >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
```
**Duman çıkış kodu 2 beklenen kodudur:** `success` duman için hep false'tur (`static39.py:5, 683, 959`; sözleşme :89 madde 9). Başarı `report.json` testlerinden okunur (§5.1). Çıkış 1 ya da `stop.json` varsa duman başarısız sayılır.

**4.3 Duman denetimi** (aynı yorumlayıcı; yalnız numpy/scipy; `audit_static39.py:2`):
```bash
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_a_smoke_88d748d4   # çıkış 0 = PASS; audit.json yazılır
```

**4.4 Onay eki** (yalnız duman gate PASS, yeni kod sınaması raporu `262d7342f542c2acbe3a4273bf94aa1fc204b09e39ba17d3097046609eba9f64` ve **yeni §9 "evet"inden** sonra; ad sürüm son ekli, eski `…_a.json` (`cd5e6479…`) kanıt olarak kalır ve üzerine yazılmaz; kilit, kart, S7, S8, kod sınaması raporu ve pip freeze alanları dosyalardan okunur, elle yazılmaz: `write_lock39.py:3-9, 319-352`). Yalnız onay tarihi ve onaylayan yer tutucudur:
```bash
"$ANDES_PY" generator/write_lock39.py annex --stage a \
  --out on_kayit/IEEE39_STATIK_KOSU_ONAYI_a_88d748d4.json \
  --card on_kayit/IEEE39_KOSU_KARTI_Sa39_v2.md \
  --budget-s 3600 \
  --speed "Yeni C2 262d7342… (sürüm8 88d748d4): S-a39 0,30 sa. İhtiyatlı dayanak eski C2: 0,36 sa boşta (preC4), 0,41 sa yük altında (0983fee7…, sürüm8 1e2ab319); eski sürüm8 üretimi ölçülen 1.191 s; tek süreç, BLAS=1 [S]" \
  --responsible "kök ajan (Claude Opus); denetim gate-reviewer; onay: kullanıcı" \
  --hardware "Mk1: Windows 11, 16 mantıksal çekirdek, 15,2 GB RAM, commit sınırı 32 GB; tek süreç; TDS yok" \
  --approval-date <ONAY_TARIHI_YYYY-MM-DD> --approval-note "<ONAYLAYAN>: §4.1 evet"
```
Önce `--dry` ile bellek içi denetim, **başlatıcıyla aynı ortamda** (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`; yukarıdaki `export`'lar) çalıştırılır; pip freeze SHA'sı böylece `static39`'un koşuda hesapladığıyla aynı olur. Kart dondurulunca SHA'sı DURUM'a yazılır. Araç `kodtest_rapor_sha256` alanını `runs/ieee39_static_codetest_88d748d4/report.json` dosyasından okur (`write_lock39.py:319-352`); `s8_sha256` alanı da dosyadan gelir. `pip_freeze_sha256` bu yorumlayıcıdan alınır; yeni C2 manifestindeki değerle aynı olmalıdır (eski C2 ve B3 manifestinde `7ff49d0b…`; yeni C2 manifestinde de `7ff49d0b…` [S, `runs/ieee39_static_codetest_88d748d4/manifest.json`]; aynı ortam; `static39.py:253` denetler) [S: C2 manifest]. Onay eki `on_kayit/` altında zaten varsa araç üzerine yazmaz (`write_lock39.py:83-88`, başlık :9); yeni bütçe için yeni ad ve `static39 --annex` gerekir.

**4.5 Üretim (B3):**
```bash
L=runs/sa39_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage a --approved >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
```
Çıktı `runs/ieee39_static_a_88d748d4/`; klasör koşudan önce yok ya da boş olmalı (`static39.py:396`). **Süreç ölümünden sonra** (bellek, Windows Update, çökme) **aynı komut** sürdürür: tamamlanmış grup dosyası yeniden yazılmaz, toplam süre günlükten toplanır (sözleşme :91 madde 11; `static39.py:390-397`); olay DURUM'a yazılır, tekrar ölürse kullanıcıya gider. **Bütçe durmasından sonra aynı komutla sürdürme yapılmaz:** sürdürme bütçe saatini sıfırlar (`T0`, `static39.py:605`), yani durmayı etkisiz kılar; bütçe durmasından sonra yeniden koşu yeni onay eki ve kullanıcı onayı ister. Koşu elle öldürülmez (K1:51; plan :58).

**`--lock-run` bu kartta önerilir [Ö]:** sarmalayıcı komuttan bağımsızdır (`generator/ieee39_makine.sh:541-545`: `cpu.lock`'u alır, komutu çalıştırır, bırakır; kilit başkasındaysa çıkış 78). Başlığı TDS işlerini anar (`:5, :15`) ve plan §4 yalnız TDS satırlarında kullanır; statik satırlar (B3a–B4) sarmalayıcı yazmaz. Statik koşu TDS değildir, kilit doğruluk için gerekmez; yararı AGENTS kural 7'yi ("aynı anda tek büyük koşu") yazılım olarak zorlamaktır: L-val ya da başka bir `--lock-run` işi sürerken statik koşu başlamaz. Statik komutla sarmalayıcı B3a'da (10 Kasım) denendi ve doğru çalıştı: kilit alındı ve bırakıldı, çıkış kodu aktarıldı [S, DURUM "B3a: S-a39 duman" kaydı]. Kullanıcı istemezse komut sarmalayıcısız aynıdır.

**4.6 Üretim denetimi, kilit eki:**
```bash
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_a_88d748d4            # çıkış 0
# gate PASS'ten sonra:
"$ANDES_PY" generator/write_lock39.py sa --run runs/ieee39_static_a_88d748d4 --gate "<gate kimliği/tarih>" [--decisions "…"] [--open-item "…"]
"$ANDES_PY" generator/verify_locks39.py --require sa
```
Kilit eki adı sürüm son ekli olur: `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json`; `verify_locks39 --require sa` yalnız bunu karşılar, eski son eksiz `…_ek_Sa39.json` (`626fb6f1…`) geçersiz kanıt olarak denetlenmeye devam eder ama `--require`'ı karşılamaz (S8 §4; §2.1).
`write_lock39 sa` yalnız `report.success = true`, `audit.pass_ = true`, `stop.json` yok, klasörde alt klasör yok ve manifest kilit SHA'ları eşleşirse yazar (`write_lock39.py:232-278`); duman klasörünü reddeder. Denetim `audit.json`'u klasöre yazdığı için kilit eki yazımından **önce** koşar.

## 5. Geçme ve durma ölçütleri

### 5.1 Duman (gate B3a)

Hepsi `ieee39_static_a_smoke_88d748d4/report.json`'dan: `tests` altında T2, T3, T7, T8, T13b_a, T16, S_T0 `pass_ = true`; `criteria.no_stop = true`, `criteria.complete = true`; `success = false` ve `smoke = 20` (beklenen); `audit_static39.py` çıkış 0 ve `audit.json` `pass_ = true`; `audit.checks.access_log` geçti. Duman sonucunda ayrıca kaydedilen sayılar: W = `wall_s_total`, W_done ve bant bazlı grup süreleri (§3 başlamama kuralı), `clean_false_alarm`, `T16` alanları (S8: `alt_low`, `alt_high`, `alt_equal`, `wrap_only`, `sign_only`, `n_same_solution`, `max_diff_same_solution`, `alt_records`). Eski sürüm8 dumanında T16 (S7) core_pass, multimin 0/0 idi [S, DURUM "B3a: S-a39 duman" kaydı]; S8 altında alt = 0 beklenir [E, S8 §5]; yeni sürümde ölçülmedi. Manifest `s8_sha` dumanda null olabilir (onay eki yok; eski dumanda `s7_sha` null idi [S, aynı kayıt]); üretim gate'inde manifest `s7_sha` = `6ca1bb35…` ve `s8_sha` = `70169642…` olmalıdır [Ö]. Duman testi kalırsa AGENTS kural 5 ve plan :59-61 uygulanır: bulgu "yalnız yürütme" ya da "ölçüt/tanım" diye etiketlenir; ikinci BLOCK ya da ölçüt bulgusu kullanıcıya gider. Küçük örneklemde T3 yalnız şansla (%1) kalabilir; bu bir "ölçüt" değişikliği gerekçesi değildir, gate sınıflar.

### 5.2 Üretim: başarı (Ek S :139; sözleşme :164; static39.py `run_a` `crit`)

`report.success` = tüm testler geçti ∧ durdurma yok ∧ kayıt sayısı tamam (`criteria.complete`: gerçek nokta × 4):

| Test | Ölçüt | Kaynak |
|---|---|---|
| T2 | gürültüsüz z ile düz başlangıçlı WLS x*'ı bulur: max\|x̂ − x*\| < 1e-6, bütün noktalar; test bölmesi için yalnız geçti/kaldı ve sayı | Ek S :131; sözleşme :164 |
| T3 | temiz J ile χ²(209 − 77 = 132) uyumu, KS, **p > 0,01**; yalnız test dışı, `se_code = ok` | Ek S :132; sözleşme :164 (dof 132) |
| T7 | şema 1.3.0-39: pozitif + 3 negatif + tamlık; `record_id` sütunu | sözleşme :164, :288-289 |
| T8 | hiçbir `group_id` birden fazla bölmede yok; bölme dosyalarıyla birebir | Ek S :134 |
| T13b-a | T13a'nın 10 çapası (ana 5 + ek 5) ayrı süreçte bit düzeyinde aynı | Ek S :135, :168-173; sözleşme :164 |
| **T16 (S8)** | aşağıda | S8 §2 (S7 §2 madde 2–5'in yerine) |
| S-T0 | `wls_masked` tam maskede `gen_core39.wls` ile bit düzeyinde aynı (50 kayıt) | Ek S :137 |

**T16 (S8 kuralı; anahtar 406):** seçim, 200 test dışı kayıt × 2 bozulmuş başlangıç (V ~ U[0,95; 1,05], θ ~ U[−0,1; 0,1] rad) ve anahtar 406 değişmez (S7 §2.1 korunur; S8 kapsam bloğu). J_düz ve J_sars Σ(r/σ)² ile hesaplanır, tol_J = 1e-6 · max(1, J_düz) (S7 §2 madde 3; S8 kapsamında korunur).
- **Sınıflama (S8 §2 madde 1–4):** x_s ve x̂ önce kanonik biçime getirilir: (a) V_ref < 0 ise bütün fazörler −1 ile çarpılır: V_ref → −V_ref ve ref dışı her θ_k → θ_k + π; (b) ref dışı her k için V_k < 0 ise (V_k, θ_k) → (−V_k, θ_k + π). Ardından |Δθ|_s = |Δθ − 2π · round(Δθ / 2π)|, gerilimler doğrudan karşılaştırılır, d = max(|Δθ|_s, |ΔV|). **Aynı çözüm** ⇔ d < 1e-4 ∧ |J_sars − J_düz| ≤ tol_J; d < 1e-4 ama |ΔJ| > tol_J ise J işaretine göre `alt_low` ya da `alt_high`. Aynı çözüm olmayan her yakınsamış başlangıç **alternatiftir**: `alt_low` (J_sars < J_düz − tol_J), `alt_high` (J_sars > J_düz + tol_J), `alt_equal` (aradaki durum). Ham farkı 1e-4'ü aşan ama kanonik farkı aşmayan aynı-çözüm başlangıçları ayrıca sayılır: `wrap_only` (yalnız 2π), `sign_only` (V işareti, θ'daki eşlik eden π ile; 2π ile birlikte olabilir). Saf π kayması hiçbir zaman aynı çözüm değildir; hem işaret hem 2π kayması olan başlangıç `sign_only` sayılır. İkisi de aynı çözümdür.
- **Çekirdek ölçüt (aşama düzeyinde):** en az bir başlangıç aynı çözümdür (madde 5). **Tavan:** alt_low + alt_high + alt_equal ≤ ⌊c_max · n_starts⌋, c_max = %1 (S7'den korunur), n_starts = 2 · (seçilen − skipped); nominal 400 ⇒ en çok 4 vaka (madde 6; `static39.py:42, 466-516`). **Geçme** = çekirdek ∧ tavan; aksi hâlde `success = false` ve karar kullanıcıya gider (madde 7); eşik sonradan değişmez (S7 :45). S7'deki "aynı havzadaki her başlangıç < 1e-4" koşulu kalkmıştır: eşit J'li ama yeniden üretmeyen başlangıç `alt_equal` olarak tavana sayılır (S8 §5 (b), (c)).
- **Rapor** `tests.T16` altında yeni alanları taşır: `alt_low`, `alt_high`, `alt_equal`, `wrap_only`, `sign_only`, `n_same_solution`, `max_diff_same_solution` (kanonik d), `max_rel_dJ_same_solution`, `alt_records` (kayıt kimliği ve etiket; her `alt_equal` için `j_barrier`, yalnız rapor), ayrıca `n_starts`, `skipped`, `allowed`, `c_max`, `tol_J_rule`; S7 alan adları S8 anlamıyla ayrıca yazılır (`multimin_low/high` → `alt_low/high`, `multimin_rate` = bütün alt / n_starts, `n_same_basin` → `n_same_solution`; S8 §2 madde 8). `alt_records` kimlikleri veri kartına girer; kayıt şeması değişmez. Denetçi T16'yı bağımsız yeniden hesaplar; uyuşmazlık denetimi düşürür (madde 9; `audit_static39.py:654-684`; sayımlar ve kümeler tam, ondalıklar ve `j_barrier` 1e-8 toleransla; S8 kod gate B1).

### 5.3 Durdurma koşulları (Ek S :115-125; sözleşme §5.2 "Ek S §4 aynen", :161; yalnız test dışı kayıtlarla)

1. T2: test dışı ilk 50 noktada hata ≥ 1e-6 ⇒ `stop('t2_first50')`.
2. Test dışı ilk 2.000 kayıtta yakınsamama (`se_code ≠ ok`) oranı > %0,5 ⇒ durur (`nonconv_first2000`).
3. Bütçe aşımı (`time − T0 > butce_s`) ⇒ durur; grup sonunda denetlenir (`static39.py:635`). Sonrasında yeni onay eki ve kullanıcı onayı olmadan yeniden koşu yoktur (sürdürme `T0`'ı sıfırlar, `static39.py:605`).
4. **T3 kalırsa** (önceden kayıtlı; Ek S :125): S-a başarısız sayılır, kullanıcıya gidilir; σ ya da WLS ağırlıkları yeni bir ek ve gate olmadan değiştirilmez.
5. T16 çekirdek ölçütü ya da tavanı başarısızsa (S8 §2 madde 7; eşik sonradan değişmez, S7 :45): `success = false`, kullanıcıya.

Her durdurma raporlanır; eşikler sonuca bakılarak değiştirilmez (Ek S :123; AGENTS kural 5). Bütçe durmasında artış yalnız yeni onay eki (yeni onay) ile, tavan 4 sa içinde.

### 5.4 Denetim (`audit_static39.py`; `generator`'ı içe aktarmaz)

Kayıt sayıları (nokta × 4), z − h_true tutarlılığı (biçim), sanal kanallarda z = 0, J = Σ(r/σ)², T3 (test dışı), T8, `se_code` sayımları, T13b ham dosyası, **T16'nın bağımsız yeniden hesabı**, erişim günlüğü, c3 kural dosyası ve sözleşme tablosu, manifest dosya SHA'ları, σ/|h| göreli gürültü tablosu (`relative_noise`, `audit_static39.py:292-308`) (Ek S :155-166; sözleşme :269; `audit_static39.py:1-15`). PASS ölçütü: `audit.json` `pass_ = true`, çıkış 0.

## 6. Test hijyeni (AGENTS kural 1; Ek S :175-178; sözleşme :294)

| Bölme | Ne okunur / hesaplanır | Kod |
|---|---|---|
| `train`, `val`, `cal` ("test dışı", `STAT_SPLITS`) | T3, durdurma istatistikleri, T16 havuzu, bölme-bazlı betimleyici tablolar (yakınsama, J ortalaması ve KS p, \|\|x̂ − x\*\|\|∞, sanal kalıntı, P̂ hata dağılımı yalnız `train`), σ/\|h\| tablosu | `static39.py:34-35`; `kind_stat` `static39.py:142` |
| `test` | **yalnız**: üretim (`write`), yapısal denetim (`structural-check`), sayım (`count`), dışa aktarım (`export`); T2/T6/T13b/biçim denetimleri geçti/kaldı ve sayı. J, kalıntı, hata dağılımı, `x_err` yok | `REC_KINDS_TEST` `static39.py:112`; başka rolle açma `RuntimeError` `static39.py:138`; `by[s]` yalnız `n` ve `se_code` sayımı |
| etiket dosyaları | **hiç açılmaz** (`labels.json` erişim günlüğünde olmamalı; denetçi `labels_opened` sınar) | kod notu :124 |
| kalibrasyon | M1/M-39 modellemesinde açılmaz (AGENTS kural 1); bu **veri üretim adımında** test dışı sayılır — bkz. §8 [A-1] | |

`features_primary.npz` test kayıtlarını da içerir ama kimlikle ayrıdır; M-39'da `record_id` ile süzülür (sözleşme :289).

## 7. Çıktılar, SHA kaydı, yedek, gate

- **Klasör `runs/ieee39_static_a_88d748d4/`:** `records_g<gid>.npz` ×120, `records_index.jsonl`, `constants.json`, `manifest.json`, `run_log.jsonl`, `access_log.jsonl`, `report.json`, `audit.json`, `features_primary.npz`, `env_pip_freeze.txt`, `t13b_repro.jsonl` [S, `static39.py` çıktıları; tam liste kilit ekinde `static_a_files`].
- **Veri kartı notu (S8 §3) [E, S8 metni]:**
«x̂ kanonik saklanmaz: ≈ %0,07 kayıtta radyal bara açısı 2π katı kaymış; dumanda 1/19.532 kayıtta V < 0 ve θ π kaymış [E]; modelleme ve graf eki öncesi §2 madde 1'deki kanonik biçime getirilmelidir.» (S8 §3 metni, birebir; "§2 madde 1" S8 §2 madde 1'dir.) Ayrıca: radyal baralarda V yerel olarak zayıf tanımlıdır (dumanda sd 0,45 pu'ya kadar) [E]; `observable = 1` yerel bir ölçüttür (S8 §3; sözleşme §6.5). Saklanan x̂ ham kalır (S8 §6 madde 3a [K]; S7 §2.8); kanonikleştirme M-39 ve graf eki ön işlemesinde yapılır (`plan_taslak/GRAF_VERI_EKI_PLANI.md` bu notu devralır; bkz. plan v5 notu).
- **Kaydedilecek SHA'lar (DURUM'a):** `report.json`, `audit.json`, `manifest.json`, `features_primary.npz`, onay eki, kilit eki `_ek_Sa39_88d748d4` ve `static_a_files` sözlüğü (araç hesaplar). Dondurulmuş kartın SHA'sı dondurma anında DURUM'a yazılır.
- **Yedek (plan v4 §3 (i)-(iv), :74-79):** `write_lock39 sa` sonrası `runs/ieee39_static_a_88d748d4/` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json` ile onay eki `on_kayit/IEEE39_STATIK_KOSU_ONAYI_a_88d748d4.json` C:'den E: ağacında aynı göreli yola kopyalanır; kilit eki `static_a_files` SHA'larına göre denetlenir; E:'de `verify_locks39.py --root <E:> --runs-root <E:…\runs> --require sa` çalıştırılır; yollar `.git/info/exclude`'a eklenir; commit edilmez. Yedek denetimi düşerse zincir durmaz, kullanıcıya bildirilir, kopya yinelenir. Duman klasörü de kanıt olarak kopyalanır [Ö].
- **Gate (B3):** kapı girdileri: `report.json`, `audit.json`, `run_log.jsonl`, `access_log.jsonl`, `manifest.json`. Gate kontrolleri: tüm testler ve T16 sayıları (S8 alanları: alt_*, wrap_only, sign_only, n_same_solution), durdurma yok; bütçe durması yok (toplam süre `butce_s`'e karşı raporlanır, aşım kullanıcıya gider), test hijyeni (erişim günlüğü), `clean_false_alarm` (temiz `stealth_pass` yanlış alarmı ≈ %40 [E, sözleşme :275] ve `stealth_pass_cal`), σ/|h| tablosu raporlanmış, onay eki ve kod SHA zinciri, 72 eğitim kaydının tohumdan bağımsız yeniden üretimi (IEEE14 gate emsali, docs/DURUM "2 Kasım 16:30–16:36, S-a üretim koşusu" kaydı ("Doğrulama" maddesi)). PASS → `write_lock39 sa` → E: yedeği → S-b39 kartı (§ ön koşul).
- **S8 §4 karşılaştırma gerekliliği (S-a39 yeniden koşusu gate'inde zorunlu):** yeni `runs/ieee39_static_a_88d748d4`, eski `runs/ieee39_static_a_1e2ab319` ile **dizi düzeyinde, bit bit** karşılaştırılır; yalnız şunlar:
  - **test dışı** (train, val, cal; 102 grup, 12.240 kayıt) grup dosyaları `records_g<gid>.npz`: her dizi (anahtar kümesi, dtype, şekil ve bayt içeriği) eşit olmalı;
  - `features_primary.npz`'nin **test dışı satırları** (`record_id` ile süzülür): her sütun bit eşit olmalı;
  - **test grubu dosyalarında (18 grup)** yalnız kayıt sayısı ve `record_id` listesi denetlenir; değer okunmaz (AGENTS kural 1; §6). Karşılaştırmayı gate denetçisi salt okunur bir betikle yapar; test dosyalarından `record_id` dışında anahtar yüklenmez (kayıtlar anahtar başına saklanır: `static_core39.py:404-416`). `features_primary.npz`'de test satırları karşılaştırmadan önce maskelenir; değerleri karşılaştırılmaz ve özetlenmez. Betik iki koşu klasörüne de yazmaz (eski klasör eski Sa39 kilit ekinde `access_log.jsonl` dâhil sabitlidir, `verify_locks39.py:119-127`; yeni klasörün günlüğü gate girdisidir). Betiğin SHA'sı, açtığı dosyalar ve sonuç gate notuna ve DURUM'a yazılır [Ö].
  - **Fark çıkarsa gate'e raporlanır** (S8 §4). Beklenti [E]: fark yok. Dayanak: `git diff c0d7e5e~1 c0d7e5e -- generator/static39.py` yalnız T16, adlandırma ve `s8_sha` içerir; kayıt üreten `gen_core39.py` ve `static_core39.py` değişmedi [S, diff okundu]. Bu beklenti ölçülmedi; karşılaştırma ölçer.
  - `manifest.json`, `report.json`, `audit.json`, `run_log.jsonl`, `access_log.jsonl` bu karşılaştırmanın dışındadır (sürüm8, T16 alanları ve zaman damgaları farklıdır).
- **Sonraki adım:** B4a (S-b39 duman). Duman klasörü `ieee39_static_a_smoke_88d748d4/` S-b39 dumanı için yerinde kalır, silinmez ve yeniden adlandırılmaz; S-b39 duman komutu `--sa-dir runs/ieee39_static_a_smoke_88d748d4` ile verilir (§3.1).

## 8. [A] → [K] (kullanıcı teyitli, 8 Kasım 2026)

`IEEE39_STATIK_KOD_NOTU.md` açık maddelerinden S-a39 ve S-b39 kartlarına bağlanan dördü (`SONRAKI_ADIMLAR_FABLE_INCELEMESI.md:76`) kullanıcı tarafından teyit edildi: **[K, 8 Kasım 2026]**, DURUM kaydı «Kullanıcı kararı [K, 8 Kasım 2026 20:12]» (yanıt «Öneriler uygun»), madde 3 ([A-1]) ve madde 4 ([A-9], [A-13], [A-17]). S8 bunları değiştirmedi. Aşağıdaki satırlar [K]'dır. [A-6] ve [A-7] M-39 ön kaydına ertelenir (aynı yer; kod notu :106-107) ve bu kartta çözülmez.

| # | Konu | [K] karar (öneri metni; teyit: DURUM, 8 Kasım 2026 20:12) |
|---|---|---|
| **A-1** [K] | Kalibrasyon bölmesi (kod notu :101) | Sözleşme §8 ve Ek S E3 "test dışı" = `train + val + cal` der (sözleşme :294; Ek S :27) ve IEEE14 S-a/S-b böyle koştu (`STAT`). Kod bunu izler (`STAT_SPLITS`). **Karar [K]:** T3, durdurma, büyüklük havuzu ve T16 havuzu `cal`'ı içerir; `cal` bu adımda model uydurma, eşik ya da seçim için kullanılmaz; "kalibrasyon M1'de açılmaz" kuralı (AGENTS kural 1) modelleme adımları içindir ve M-39 ön kaydında korunur |
| **A-9** [K] | Sabit gözlemlenemez RTU kümeleri, S-T5 (kod notu :109) | Kümeler (5 çift; 6 asgari üçlü; sınır üçlüsü (15, 20, 22)) kod sınamasına sabit yazılıdır; C2 sonuç gate'i S-T5 ve S-T12'yi gerçek çekirdekle bağımsız yeniden üretti [S, `docs/DURUM "C2 sonuç gate'i (Opus): PASS" kaydı (ilk C2); kümeler S8'de değişmedi, yeni C2'de `S_T5` geçti [S]]. **Karar [K]:** bu kümeler kabul edildi; sınır üçlüsü (oran 6,4e-9) sözleşme :254-255'in önceden belirttiği "ölçüt rank'tan biraz fazla eler" durumudur ve raporda belirtilir; S-a39 koşusunda uygulanmaz (S-b39'u ilgilendirir) |
| **A-13** [K] | Bütçe (kod notu :113) | Onay eki `butce_s` **zorunlu** ve ≤ sözleşme tavanı (S-a 4 sa, S-b 36 sa) olmalı (`static39.py:237`); tavanlar duman varsayılanı değil, onaydaki üst sınırdır (sözleşme :302 "geçici üst sınırlar"). **Karar [K]:** `butce_s` ölçülmüş kestirim × pay, bu kartta 3.600 s (§3); aşan koşu durur ve yeni onay ister |
| **A-17** [K] | "Temel vaka" (σ/\|h\| tablosu, kod notu :135, :141) | Denetçi tablosu: test dışı noktalar; satırlar `all_nontest`, `anchors_only`, `base_topology`, `alpha_near_1` (\|α − 1\| ≤ 0,05). Gerçek ANDES temel vaka güç akışı denetçide yok (`audit_static39.py:292-298`). **Karar [K]:** "temel vaka" = α ≈ 1 çapa/komşu alt kümesi olarak kabul edilir; tablo betimleyicidir (ölçüt yok); veri kartında "σ/\|h\| α ≈ 1 alt kümesinde" diye etiketlenir; ANDES temel vakasıyla bire bir karşılaştırma iddia edilmez |

## 9. Kullanıcıya sunulacak metin: **yeni tek onay, dört satır** (yeni sürüm8 `88d748d4`; plan v4 §4.1 listesi, :114-124; plan §2 :43 "tek bir evet")

**Bu metin, bu `_v2` kartı gate'ten geçip dondurulduktan sonra sunulur** (S8 §6 madde 5); 8 Kasım "evet"i yeni sürüm8 için geçerli değildir ve yeni onay eki a yeni onay tarihini taşır. Bu metin S-b39 `_v2` kartında da aynen geçerlidir; S-b39 kartı P8 ve §9 bu tek "evet"e atıf yapar, ayrı ikinci onay istenmez [Ö; varsayılan]. İki ayrı onay (S-a39, sonra S-b39) plandan sapma olur ve yalnız kullanıcı isterse yapılır.

> **Yeni onay: sürüm8 `88d748d4` (S8 T16 kuralı; kod commit `c0d7e5e`).** 8 Kasım onayı bu sürüm için geçerli değildir; eski `…_1e2ab319` koşuları geçersiz kılınmış kanıt olarak kalır. Çıktılar `runs/ieee39_static_{a,b}[_smoke]_88d748d4/`, onay ekleri `on_kayit/IEEE39_STATIK_KOSU_ONAYI_{a,b}_88d748d4.json`. S-a39 üretim gate'inde eski koşuyla S8 §4 bit karşılaştırması yapılır.
>
> | Adım | Komut | Girdi | Kayıt | TDS | Süreç | Ölçülmüş kestirim | `butce_s` | Tavan |
> |---|---|---|---|---|---|---|---|---|
> | S-a39 duman | `static39.py --stage a --smoke 20` | ilk 20 eğitim grubu | ≈ 2.400 temiz | 0 | 1 | 249 s [Ö, S bileşenlerinden: 41 + 10,4·20]; yük altında ≈ 291 s | 3.600 s (smoke varsayılanı) | 1 sa |
> | S-a39 | `static39.py --stage a --approved` | `analiz_kumesi_kilidi_ieee39.json` (120 grup) | 14.400 | 0 | 1 | 0,30 sa [S, yeni C2 `262d7342…`]; ihtiyatlı dayanak eski C2: boşta 0,36 sa (`…_preC4`), yük altında 0,41 sa (`0983fee7…`, sürüm8 `1e2ab319`); eski sürüm8 üretiminde ölçülen 1.191 s [S, DURUM "B3: S-a39 üretim"] | 3.600 s | 4 sa |
> | S-b39 duman | `static39.py --stage b --smoke 20 --sa-dir runs/ieee39_static_a_smoke_88d748d4` | S-a39 duman çıktısı (`runs/ieee39_static_a_smoke_88d748d4`) | ≈ 21.600 türev | 0 | 1 | 4.290 s (1,19 sa) [Ö, S bileşenlerinden: 110 + 209·20]; yük altında ≈ 1,39 sa | 7.200 s (smoke varsayılanı) | 2 sa |
> | S-b39 | `static39.py --stage b --approved --sa-dir runs/ieee39_static_a_88d748d4` | S-a39 çıktısı (120 grup) | ≤ 129.600 | 0 | 1 | 5,85 sa [S, yeni C2 `262d7342…`]; ihtiyatlı dayanak eski C2: boşta 6,99 sa (`…_preC4`), yük altında 8,20 sa (`0983fee7…`, sürüm8 `1e2ab319`); eski sürüm8 dumanı W_done 3.993,7 s [S, DURUM "B4a: S-b39 duman"] | 64.800 s (18 sa) | 36 sa |
>
> **Başlamama kuralı (iki üretim satırı için):** W = ilgili dumanın `wall_s_total` değeri; P = sabit + (W − sabit) × n_groups / 20 (S-a: sabit 41 s; S-b: sabit 110 s; n_groups = 120, fallback (c) ise 60); ayrıca dumanın `run_log` `group_done` olaylarından bant başına grup süresi alınır ve dumanın yalnız bant 0–1'i kapsadığı için **yavaş bantla** P_yavaş hesaplanır. Üretim yalnız P ≤ L ve P_yavaş ≤ L ise başlar; L = min(0,6 × `butce_s`, tavan): S-a 2.160 s, S-b 38.880 s. Aksi hâlde başlamaz ve size sorulur. W, P, W_done, P(W_done), 6 × W_done ve karar başlatmadan önce DURUM'a yazılır.
>
> Çıktı ≈ 0,2 GB (S-a) ve ≈ 1,5 GB (S-b) [Ö]. Süreler kestirimdir. S-b39 üretimi birkaç saat sürer: plan :68-69 gereği Windows Update'in en az 20 Kasım'a kadar duraklatılmış olması gerekir; bu koşul karşılanıyor (`PauseUpdatesExpiryTime` 2026-11-22T17:28:25Z [S, DURUM "Windows Update" kaydı, 8 Kasım 20:37]) ve B4 öncesinde yeniden okunur; S-a39 için şart değildir. Bütçe durması olursa aynı komutla sürdürme yapılmaz; yeni onay istenir.
>
> Onaylıyor musunuz? ("evet" dört satırı kapsar; yalnız kestirimi tavanın içinde kalan satırlar.)

## 10. Kullanıcı kararları (öneriyle)

U1–U7 ve U9 [K, 8 Kasım 2026] ("Öneriler uygun") verilmiştir ve sürüm8 değişimiyle yeniden istenmez. Bu v2'de yeni karar yalnız U8'in yeni adı ve §4.1 yeni "evet"idir.

| # | Karar | Öneri |
|---|---|---|
| U1 | Duman N | **20** (S-b39 dumanıyla aynı; bant 0 ve 1; 249 s). Alternatifler: 12 (yalnız bant 0), 28 (üst sınır; S-b dumanında 2 sa tavanına pay yok) |
| U2 | Üretim `butce_s` | **3.600 s** |
| U3 | [A-1] cal test dışıdır | **Evet** (IEEE14 emsali; sözleşme :294) |
| U4 | [A-9] sabit kümeler | **Kabul** (C2 gate'iyle yeniden üretildi) |
| U5 | [A-13] bütçe zorunlu ve ≤ tavan | **Kabul** |
| U6 | [A-17] "temel vaka" = α ≈ 1 alt kümesi | **Kabul**, etiketli betimleyici |
| U7 | Statik koşuda `--lock-run` | **Evet** (AGENTS kural 7'nin zorlayıcısı) |
| U8 | Kart dondurma adı `on_kayit/IEEE39_KOSU_KARTI_Sa39_v2.md` (v1 `…_Sa39.md` kanıt olarak kalır) | **Evet** [Ö; yeni] |
| U9 | Onay biçimi | **Tek "evet", dört satır** (plan §2); iki ayrı onay plandan sapmadır. **Yeni "evet" bu kart gate'ten geçtikten sonra istenir** (S8 §6 madde 5) |

## 11. Kanıt sınırı ve belirlenemeyenler

- Süre ve disk kestirimleri C2'nin eğitim kaydı ölçümüne dayanır; üretim farkı olabilir (IEEE14 S-b'de [Ö] kestirim 1–2 sa idi, ölçülen 2,95 sa: 1,5–3 kat [S, docs/DURUM "2 Kasım, S-b üretim koşusu" kaydı; Ek S-b :211]).
- C: klonu C2 öncesi `c0d7e5e`'ye çekildi ve C2 orada koştu [S, DURUM "C2 (S8 kodu)" girdisi; C2 gate'i C: HEAD'i doğruladı]. `.venv-andes` pip freeze SHA'sı onay eki aracı tarafından koşu ortamıyla eşlenir; yeni C2 manifestiyle karşılaştırma §4.4'tedir.
- Statik komutun `ieee39_makine.sh --lock-run` altında çalışması B3a'da denendi ve doğru çalıştı [S, DURUM "B3a: S-a39 duman" kaydı].
- Yeni C2 raporu (`262d7342…`) C2 sonuç gate'inden geçti (P6); `speed.estimates`: S-a39 0,30 sa, S-b39 5,85 sa, T16 bileşeni 23 s [S]. Bütçe gerekçesi ve §9 ihtiyatlı olarak eski C2'nin yük altındaki değerini de gösterir (§3.1).
- S8 §5 sayıları (alias oranları, cep olasılıkları) [E]'dir: eğitim dumanından, scratch betiklerle, artefakt SHA'sı olmadan (S8 §5 "Sayıların niteliği"). Bu kart bunlara ölçülmüş sonuç gibi dayanmaz.
- Farklı N'li (S-a N = 28, S-b N = 20) duman düzeni sınanmadı; eşit N önerilir.
