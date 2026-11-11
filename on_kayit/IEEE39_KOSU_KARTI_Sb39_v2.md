# IEEE39 koşu kartı: S-b39 (siber türevler; duman + üretim), v2 (S8, sürüm8 `88d748d4`)

**Durum:** dondurulmuş, 11 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK (B1–B7, hepsi yalnız yürütme; gate metniyle düzeltildi), tur 2 PASS. Gate'li taslak `plan_taslak/IEEE39_KOSU_KARTI_Sb39_v2.md`, SHA `97ea3472bd53f6381da42802a121c3360ac5839d6decbb28ac199dac3d9b935d`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır. Yeni §4.1 "evet" Sa39 v2 §9'daki dört satırlı tek metne istenir (S8 §6 madde 5); 8 Kasım onayı bu sürüm için geçerli değildir.
- **Neden v2:** sözleşme değişikliği S8 (`on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md`, SHA `70169642…`) T16 kuralını ve statik kodu değiştirdi; yeni sürüm8 `88d748d4` (kod commit `c0d7e5e`). Eski sürüm8 `1e2ab319` ile S-b39 dumanı T16'da düştü ve B4a gate'i BLOCK verdi (ölçüt/tanım; DURUM "B4a gate'i (Opus): BLOCK" kaydı); kullanıcı kararı "(i) S8 değişikliği" [K, 11 Kasım 2026].
- **Dondurulmuş v1 kart** `on_kayit/IEEE39_KOSU_KARTI_Sb39.md` (SHA `5dbd9e96…`, sürüm8 `1e2ab319`) değiştirilmez ve kanıt olarak kalır. Bu v2, v1'den yalnız S8'in ve yeni sürümün gerektirdiği yerlerde ayrılır: (1) sürüm8 `1e2ab319` → `88d748d4` (klasörler, ek adları, komutlar, `--sa-dir`); (2) T16 ölçütü S8 §2'ye göredir (c_max = %1 ve n_starts S7'den korunur); (3) smoke için beklenen T16 davranışı [E]; (4) kod SHA tablosu ve S8 kod gate'i; (5) yeni C2 raporu `262d7342…` (C2 sonuç gate PASS); (6) §2.1 geçersiz kılınan kanıt; (7) veri kartı notları (S8 §3); (8) Windows Update koşulu karşılandı (P9); (9) [A-1], [A-9], [A-13], [A-17] [K]; (10) §9 yeni sürümün komutları; (11) satır atıfları kod commit `c0d7e5e`'ye göre yeniden hesaplandı; (12) v1 donmasından sonraki durum güncellemeleri [S/K]: B2 kilidi tamam (P1), ret yolunun kapanması (P12), `--lock-run` sınandı; (13) B3a/B3 gate notlarının istediği W_done, P(W_done), 6 × W_done kaydı ve eski sürüm8 ölçümleri (yalnız kayıt; kural ve L değişmez).
- **Kullanıcı kararları [K, 8 Kasım 2026, "Öneriler uygun"]** (DURUM kaydı "Kullanıcı kararı [K, 8 Kasım 2026 20:12]"; geçerli kalır): dört satırlı §4.1 listesi için **tek** "evet" ve %60 başlamama kuralı; duman N = 20; `butce_s` 3.600 s (S-a) ve 64.800 s (S-b); [A-1], [A-9], [A-13], [A-17] teyit edildi. **8 Kasım "evet"i yeni sürüm8 için geçerli değildir** (S8 §4, §6 madde 5). Onay ekinin `kosu_karti` alanı dondurulmuş `_v2` dosyasını gösterir.

**Kanıt etiketleri:** [R] rehber, [K] karar, [Ö] öneri, [S] ölçülmüş (dosya yolu), [E] keşif, [A] açık karar (kök `AGENTS.md` kural 4).

**Bağlayıcı kaynaklar** (SHA'lar E: ağacında yeniden hesaplandı [S]): `on_kayit/IEEE39_VERI_SOZLESMESI.md` (`35e7810f…`), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S7.md` (`6ca1bb35…`; §2 madde 2–5 S8 ile değişti; c_max = %1, n_starts ve diğer maddeler geçerli), `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md` (`70169642…`; T16 sınıflaması, sürüm son ekli adlar), `on_kayit/EK_Sb_SIBER_TUREVLER.md` (`cec5d55b…`), `on_kayit/EK_S_STATIK_TEMIZ.md` (`567d7546…`), `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md` (`35e9f919…`). **Çelişkide T16 için S8 > S7; genel olarak sözleşme > Ek S-b**: Ek S-b IEEE14 metnidir (14 bara, 90 sensör, C2-R \|R\| ∈ {3,4}, D2 k ∈ {1,2}, eşik %5, K1 V ∈ [0,94; 1,06]); IEEE39 değerleri sözleşme §5–§6 ve A39-1/A39-2 kararlarındadır (sözleşme :328).

**IEEE14 emsali:** S-b (2 Kasım) 129.600 kayıt, 10.617 s, bütçe 8 sa (28.800 s), kestirim 1–2 sa [Ö]; `success = true`; C2-R kabulü %3,6, C3 %97,0 [S, docs/DURUM "2 Kasım, S-b üretim koşusu" kaydı; Ek S-b :211]. Yürütme onayı ayrı bir ek dosyasıyla kaydedilmedi; kilit eki `decisions` yalnız A8/A9 tasarım kararlarını taşır [S, `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sb.json`]. IEEE39'da onay eki fail-closed zorunludur (sözleşme :312; `static39.py:224-261`).

---

## 1. Amaç, kapsam, kanıt türü

- **Üretir:** S-a39'un 14.400 temiz kaydının her biri için 9 türev (C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3): **en çok 129.600 kayıt**; `feasible = 0` olanlar dışa aktarımdan düşer, kayıtlar silinmez (sözleşme :172, :86 madde 6; A39-6 (a) [K], :328). Ek olarak `features_primary.npz` (`feasible = 1 ∧ se_code = ok`), `attack_log*.jsonl`, `report.json`, `manifest.json`, `access_log.jsonl`.
- **IEEE39'a özgü [K] kararlar:** C2-R erişim |R| ∈ {8, 9, 10, 11} eşit olasılıkla (A39-1 (a)); D2 k ∈ {2, 4} (olasılık 2/3, 1/3), D2 durdurma eşiği %15 (A39-2 (c)); C3 K1–K6 IEEE39 uyarlaması ve `c3_rules39.json` (sözleşme §6.3); hedef bara kümesi slack hariç 38 bara; 12 sanal bara; `stealth_pass_cal` (sözleşme :279).
- **Yetkilendirmez / üretmez:** DSA ya da tespit modeli; test bölmesi istatistiği; C2-R/C3 kurgusunu ya da eşiklerini sonuca bakarak değiştirmek; "DSA kararını etkileyen saldırı payı" ([A-6]; yalnız betimleyici |ΔP̂_crit| yazılır, eşik tabanlı pay M-39'da) ve kritik makine kanal kümesi sayısı yorumu ([A-7], M-39 ön kaydına ertelendi); kilit eki `_ek_Sb39_88d748d4`'ün kendiliğinden yazılması.
- **Kanıt türü:** üretilmiş veri ve kabul testleri [S, koşudan sonra]. Bu karttaki oranlar ve süreler kestirimdir: C2 kod sınaması, 180 pilot eğitim noktası [S, eski C2 raporu `runs/ieee39_static_codetest_1e2ab319/report.json`, SHA `0983fee7…`, sürüm8 `1e2ab319`; yeni C2 raporu `262d7342f542c2acbe3a4273bf94aa1fc204b09e39ba17d3097046609eba9f64` ile yenilenir]. Bu sayılar bilimsel sonuç değildir.
- **Sınırlar (veri kartı ve rapora yazılır):**
  - σ ölçeklenmedi; medyan σ/|Pf| IEEE39'da %0,76, IEEE14'te %12,9 (A6 [K]; sözleşme :49, :277); sistemler arası tespit edilebilirlik iddiası yapılmaz (sözleşme :344).
  - Eski `stealth_pass` 209 kanalda temiz kayıtların ≈ %40'ında yanlış alarm verir [E, sözleşme :275]; kalibre olan `stealth_pass_cal`'dır.
  - C2-R kabul oranı düşük çıkabilir; sözleşme beklentisi kayıt başına ≈ %2–5 [E, :191]. Eğitim kod sınamasında 0,17 ölçüldü (`s_t10_c2r_acceptance`) [S]; duman ve üretim ne verirse raporlanır; **durdurma eşiği yoktur** (sözleşme :193; Ek S-b :93).
- **v2 bağlamı [S, S8 §1, §4]:** eski dumanda 21 kayıtta (7 D1 eşit-J cebi, 13 kayıtta 2π alias'ı, 1 işaret alias'ı) T16 yeniden üretilebilirlik ölçüsü bozuldu; kod hatası yok. S8, "aynı çözümü" kanonik durum uzaklığıyla tanımlar. Bu 21 kaydın yalnız biri (`b:g5_d3_loadstep3:2:D1`) 200'lük T16 seçimine girmişti (S8 §1) [E].
- **Veri kartı notu (S8 §3) [E, S8 metni]:** «x̂ kanonik saklanmaz: ≈ %0,07 kayıtta radyal bara açısı 2π katı kaymış; dumanda 1/19.532 kayıtta V < 0 ve θ π kaymış [E]; modelleme ve graf eki öncesi §2 madde 1'deki kanonik biçime getirilmelidir.» (S8 §3 metni, birebir; "§2 madde 1" S8 §2 madde 1'dir.) Ayrıca: radyal baralarda V yerel olarak zayıf tanımlıdır (dumanda sd 0,45 pu'ya kadar) [E]; `observable = 1` yerel bir ölçüttür (S8 §3; sözleşme §6.5). Saklanan x̂ ham kalır (S8 §6 madde 3a [K]; S7 §2.8); kanonikleştirme M-39 ve graf eki ön işlemesinde yapılır (`plan_taslak/GRAF_VERI_EKI_PLANI.md` bu notu devralır; bkz. plan v5 notu).

## 2. Ön koşullar (onay listesi; plan v4 §4 satır B4a/B4)

| # | Koşul | Durum / kanıt |
|---|---|---|
| P1 | **B2 ana kilit** yazılmış ve `verify_locks39.py --require main` geçmiş. B2 kilidi S8'de yeniden yazılmaz ve `static39`'u bağlamaz; kilitteki `writer_sha256` (`e9a0435a…`) yeni `write_lock39.py` (`dffc6ef0…`) ile uyuşmaz, bu yüzden `write_lock39 main --dry` kilidi yeniden üretemez (S8 §4; DURUM notu) | **Tamam** [S]: kilit SHA `84c31cbf…`; eski `verify_locks39` ile 55 eşleşme, 0 sorun (C: ve E:) [DURUM "B2 kilidi" kaydı]. Yeni `verify_locks39.py` (`86f76443…`) ile `--require main`: 189 eşleşme, 0 sorun [S, DURUM "B2 ana kilidi notu", 11 Kasım; kart gate'inde E:'de yeniden koşuldu, çıkış 0] |
| P2 | **S-a39 tamam (yeni sürüm8):** `report.success = true`, `audit.pass_ = true`, S-a39 v2 gate PASS (S8 §4 bit karşılaştırması dâhil; S-a39 v2 kartı §7), **kilit eki `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json`** `write_lock39 sa` ile yazılmış, `verify_locks39.py --require sa` geçmiş (yalnız sürüm son ekli ek karşılar; S8 §4); **E: yedeği alındı ya da denetim düştü ve kullanıcıya bildirildi (plan §3(i)); zincir durmaz**. S-a39 klasörü belirsizse S-b39 durur (sözleşme :88 madde 8; `static39.py:697-731`) | Bekliyor (kart `plan_taslak/IEEE39_KOSU_KARTI_Sa39_v2.md`) |
| P3 | **C1 kod gate PASS** (`static_core39.py`, `c3_rules39.json`, `feature_schema_ieee39_1.3.0.json`) | PASS: tur 1 BLOCK, tur 2 BLOCK, tur 3 PASS; kod commit `26db5cc` (mesajında "kod gate tur 3 PASS") [S, `docs/DURUM` "C1 kayıt düzeltmesi" kaydı]; diğer dosyaları aşağıdaki tablo kapsar |
| P4 | **C1′ kod gate PASS**; **S7 ve S8 dondurulmuş** (T16 kuralı S8 §2; `C_MAX_T16` = %1 S7'den korunur) | PASS [S, `docs/DURUM "C1′ kod düzeltmeleri: kod gate tur 1 BLOCK, tur 2 PASS" kaydı; `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md:3`; `static39.py:42`] |
| P5 | **C4 kod gate PASS** (v1: `write_lock39.py` `e9a0435a…`, `code_test_static39.py` `9ba405cd…`, `verify_locks39.py` `f66204e1…`); S8 bu üç dosyayı değiştirdi: güncel SHA'lar aşağıdaki tabloda, kapsayan gate S8 kod gate'idir (P13) | C4: PASS tur 2 [S, `docs/DURUM "C4 kod gate'i tur 2: PASS" kaydı]; güncel dosyalar için P13 |
| P6 | **C2 sonuç gate PASS (yeni C2)**: rapor `runs/ieee39_static_codetest_88d748d4/report.json`, SHA `262d7342f542c2acbe3a4273bf94aa1fc204b09e39ba17d3097046609eba9f64`, `all_pass` true, `manifest.generator_version[:8]` = `88d748d4` | **PASS** [S]: yeni C2 C:'de 11 Kasım 10:20–10:28 koştu, 33/33 test, `CIKIS 0`, TDS 0; E: yedeği 553 dosya bayt eşit. C2 sonuç gate'i (Opus) PASS: CT_CROSS SHA'ları HEAD `c0d7e5e`'den yeniden hesaplandı, `manifest.generator_version` = `88d748d4…`; C: HEAD `c0d7e5e` [S, DURUM "C2 (S8 kodu)" girdisi]. Rapor, kod dosyaları değişirse bayatlar (`CT_CROSS`, `static39.py:219`; `verify_annex`, `:224-261`). Eski C2 raporu (`0983fee7…`, sürüm8 `1e2ab319`) onay eki için geçerli değildir; yalnız hız dayanağıdır (§3) |
| P7 | **C3: bu kart gate'ten geçmiş ve dondurulmuş** | Bekliyor |
| P8 | **§4.1 kullanıcı "evet" (yeni)**: S-a39 v2 kartı §9'daki dört satırlı **tek** metin (S-b39 duman ve S-b39 üretim satırları bu karta aittir); **iki `_v2` kart gate'ten geçip dondurulduktan sonra** istenir (S8 §6 madde 5); 8 Kasım "evet"i ve onay eki a (`cd5e6479…`) geçerli değildir; onay eki b yeni tarihi taşır; yanıt DURUM'a yazılır; ayrı ikinci onay istenmez [Ö; varsayılan] | Bekliyor (kart gate'inden sonra) |
| P9 | **Windows Update ≥ 20 Kasım'a kadar duraklatılmış** (yalnız B4 üretimi; plan :68-69). Duman (B4a) kısa adımdır, bu şarta bağlı değildir (plan :69) | **Karşılandı [S]:** kayıt defterinde `PauseUpdatesExpiryTime` = 2026-11-22T17:28:25Z (8 Kasım 20:37; DURUM "Windows Update [K, S, 8 Kasım 2026]" kaydı; kullanıcı kararı "20 Kasım'a uzatacağım" [K]). **B4 başlamadan önce kayıt defterinden yeniden okunur** (DURUM aynı kayıt bunu şart koşar; saatlik denetim izler). Duraklatma kaybolursa yazılı risk kabulü gerekir (plan :68-69) |
| P10 | Bellek (§3: boş commit ≥ 6 GB, boş fiziksel ≥ 0,5 GB; `static39`'da bellek durması yoktur), C: boş alanı ≥ 10 GB (K1:50), tek büyük koşu (L-val/S-a39/başka koşu sürmüyor) | Her koşudan önce |
| P11 | **Duman için:** S-a39 duman klasörü `runs/ieee39_static_a_smoke_88d748d4/` yerinde ve duman N ≥ bu kartın N'si (§3.1); eski duman klasörü `…_1e2ab319` da `runs/` altında durduğundan `--sa-dir` **zorunlu** verilir (§3.1, §4.2) | Bekliyor |
| P12 | **Kullanıcının [A-1], [A-9], [A-13], [A-17] teyidi** DURUM'da (S-a39 v2 kartı P11) | **Tamam [K, 8 Kasım 2026]:** DURUM "Kullanıcı kararı [K, 8 Kasım 2026 20:12]" kaydı (yanıt «Öneriler uygun»), madde 3 ve 4; S-b39 koşusu için de geçerlidir. S8 bu teyitleri değiştirmedi. Ret yolu kapandı |
| P13 | **S8 kod gate PASS**: tur 1 BLOCK (B1: denetçi `j_barrier` karşılaştırma toleransı), tur 2 PASS; commit `c0d7e5e`, sürüm8 `88d748d4` | PASS [S, DURUM "S8 kod gate'i (Opus)" kaydı; commit `c0d7e5e` mesajı "kod gate tur 2 PASS"] |
| P14 | **Eski S-b39 duman klasörü** `runs/ieee39_static_b_smoke_1e2ab319` yerinde ve değişmemiş; yeni klasör adları (`runs/ieee39_static_b_smoke_88d748d4`, `runs/ieee39_static_b_88d748d4`) yok ya da boş; yeni onay eki b (`…_b_88d748d4.json`) ve kilit eki (`…_ek_Sb39_88d748d4.json`) `on_kayit/` altında yok | Her koşudan önce [Ö] |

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

**60 grup yedeği** (EK60 §3 (c); kilitte `fallback_c = true`): bu kartın sayıları (129.600; 14.400) 120 grup içindir. 60 grupta kayıt sayıları 64.800 / 7.200, süre ≈ yarı; plan :125 gereği liste kullanıcıya yeniden gösterilir ve kart yenilenir.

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
| Çalıştırma | C: klonu, `.venv-andes`, tek süreç, BLAS = 1 (`static39.py:14-15`; manifest `blas_threads`). T13b alt süreci sıralı koşar ama ebeveyn bellekte kalır: iki Python süreci eşzamanlı yaşar [Ö] | plan :149; sözleşme :302 (S-K4 [K]) |
| **Duman N** | **20** eğitim grubu (≈ 2.400 temiz kayıt × 9 türev ≈ 21.600 türev) | §3.1 |
| Duman bütçesi | 7.200 s (kod sabiti `SMOKE_BUDGET['b']`, `static39.py:40`; plan §4.1 tavanı 2 sa) | S-b duman süresi 110 + 209·N s [Ö, S bileşenlerinden: C2 gate]: N = 20 için 4.290 s (1,19 sa); yük payı ×1,17 ile ≈ 5.019 s (1,39 sa) [Ö]. Eski sürüm8 dumanında ölçülen W_done = 3.993,7 s (kestirimin altında) [S, DURUM "B4a: S-b39 duman" kaydı] |
| **Üretim `butce_s`** | **64.800 s (18 sa)** | C2 ölçümü S-b39 6,99 sa (25.178 s, boşta, `…_preC4/report.json`); yük altında 8,20 sa (29.502 s, A8 sürerken) [S, eski C2 raporu `runs/ieee39_static_codetest_1e2ab319/report.json` (SHA `0983fee7…`, sürüm8 `1e2ab319`; **hız dayanağı**) `speed.estimates.S_b39`]. 8,20 sa × 2,2 ≈ 18 sa. Sözleşme tavanı 36 sa = 129.600 s (`BUDGET_CAP`, `static39.py:39`; sözleşme :302). Kestirim yan maliyetleri (indeks, yeniden yükleme) içermez (rapor `speed.note`). yeni C2'de T16 bileşeni 23 s [S]; yeni C2 `speed`: S-a39 0,30 sa / S-b39 5,85 sa [S]; karşılaştırma §3.1; bütçe [K, 8 Kasım] değişmez |
| Başlamama kuralı | **Girdi:** W = duman `report.json` `wall_s_total`. **Hesap:** P = 110 + (W − 110) × n_groups / 20; n_groups = 120 (fallback (c) ise 60). **Bant ayrımı:** duman yalnız α bant 0–1'i kapsar (§3.1); `run_log.jsonl` `group_done` olaylarının ardışık `elapsed_s` farklarından (ilk grup hariç) grup başına süre bant bazında ortalanır, **yavaş bantla** P_yavaş = P + (d_yavaş − d̄) × n_groups (d̄: dumandaki ortalama grup farkı; T2 gibi grup döngüsü dışındaki süreler P'de zaten vardır) hesaplanır. **Karar:** üretim yalnız P ≤ L **ve** P_yavaş ≤ L ise başlar; L = min(0,6 × `butce_s`, tavan) = min(38.880 s, 129.600 s) = 38.880 s (≈ 10,8 sa). Aksi hâlde başlamaz, kullanıcıya sorulur. **Ek kayıt (B3a gate'i F2 ve B3 gate'i notları; DURUM "B3a gate'i (Opus): PASS", "B3 gate'i (Opus): PASS" ve B4a kayıtları):** `wall_s_total` döngü sonrası süreyi içermez ve formüldeki sabit ölçekle büyüyen süreyi taşır (P döngü süresini S-a39'da %14–18 düşük kestirdi); bu yüzden W, P ve P_yavaş'ın yanına `done` anındaki **W_done**, **P(W_done)** ve **6 × W_done** da kaydedilir. Kural ve L değişmez [K, 8 Kasım]; bu üç değer karar için değil, kayıt içindir. W, P, P_yavaş, bu üç değer ve karar başlatmadan önce DURUM'a yazılır | Plan :124; ≥ 1,67× pay [Ö]. Model beklentisi P ≈ 25.190 s (110 + 209·120) [Ö, S bileşenlerinden]. Eski sürüm8 dumanında (T16 düşmeseydi koşu başlayabilirdi) P = 22.940 s, P_yavaş = 23.202 s, W_done = 3.993,7 s, P(W_done) = 23.412 s, 6 × W_done = 23.962 s, L = 38.880 s idi [S, DURUM "B4a: S-b39 duman" kaydı] |
| Sürdürme | Zorunludur (sözleşme :302): **süreç ölümünden sonra** (bellek, Windows Update, çökme) aynı komut kaldığı gruptan sürdürür, toplam süre günlükten toplanır (`static39.py:390-397`); olay DURUM'a yazılır, tekrar ölürse kullanıcıya gider. **Bütçe durmasından sonra sürdürme yapılmaz:** sürdürme bütçe saatini sıfırlar (`T0`, `static39.py:844`) ve durmayı etkisiz kılar; yeniden koşu yeni onay eki ve kullanıcı onayı ister | plan :111 |
| Bellek | **Başlamadan önce:** boş commit ≥ 6 GB ve boş fiziksel ≥ 0,5 GB (plan :144); süreç ≈ 3 GB commit [S, sözleşme :300]. **Koşu sırasında** `static39.py` ve `labelval39.py`'de bellek durması **yoktur**; yalnız `full39.py`'de vardır (`full39.py:153-164, 274-279`). Saatlik cron `CIKIS`, `stop.json`, C: boş alanı ve Windows Update durumunu **raporlar** (plan :56); boş bellek raporunu cron'a eklemek kök ajanın işidir [Ö]; cron koşuyu öldürmez (K1:51). Süreç ölürse: önce bellek denetlenir, aynı komut yeniden koşulur, olay DURUM'a yazılır; tekrar ölürse kullanıcıya gider. T13b alt süreci çalışırken ebeveyn bellekte kalır (iki Python süreci eşzamanlı, tepe commit ≈ 2 × 3 GB [Ö]; 6 GB eşiği buna dayanır) | plan §5 |
| Disk | Çıktı ≈ 1,5 GB [Ö; IEEE14 S-b 587 MB × ≈ 2,5 kanal oranı; plan :132] | C: boş ≥ 10 GB |
| Denetim süresi | **Ölçülmedi**; duman denetiminin süresi ve örneklem sayıları kaydedilir, üretim denetimi buna göre bütçelenir. `butce_s` denetimi kapsamaz | sözleşme :87 madde 7 |

### 3.1 Duman N = 20 gerekçesi [Ö]

- **Alt sınır.** C3 durdurması test dışı ilk 500 C3 kaydında bir kez, `parent_se_not_ok` hariç (sözleşme :82 madde 2). Grup başına 120 C3 kaydı vardır; N ≥ 5 bu kaydı sayar (plan :103; DURUM "§4.1 süre kestirimleri preC4 ölçümüne dayanır" notu (N ≥ 5)). D1 p = 0,30 ve D2 k = 4 durdurmaları ≥ 100 kayıt ister (:83 madde 3): N = 5'te D1 p = 0,30 için ≈ 150, D2 k = 4 için ≈ 200 kayıt vardır.
- **Kapsam.** Duman, eğitim gruplarının ilk N'sini işler (`static39.py:401-402`). İlk 12 eğitim grubu α bandı 0, sonraki 12'si bant 1, ardından bant 2'dir [S, `split_assignment_ieee39.json`'dan sayıldı]. N = 20 bant 0 ve 1'i kapsar; bant 2 için N ≥ 25 gerekir (1,48 sa; yük altında 1,73 sa, tavana %13 pay) ve bu pay ince bulunduğu için önerilmez.
- **Üst sınır.** 2 sa tavanı + yük payı ×1,17: N ≤ 28 (DURUM "Ölçülmüş süre kestirimleri (§4.1 için)" kaydı ve "§4.1 süre kestirimleri preC4 ölçümüne dayanır" notu). N = 20, tavana 1,44× pay bırakır.
- **S-a39 dumanıyla ilişki.** `runs/` altında eski (`…_1e2ab319`) ve yeni (`…_88d748d4`) iki S-a39 duman klasörü vardır; otomatik bulma "tam bir adet" ister ve durur (`static39.py:697-704`), bu yüzden S-b39 duman komutu `--sa-dir runs/ieee39_static_a_smoke_88d748d4` ile verilir (§4.2). S-b39 dumanı S-a39 duman klasörünü okur; her grup için dosyası yoksa durur (`static39.py:848`); S-a39 duman N ≥ 20 olmalıdır. Eşit N tek test edilmiş düzendir [S, kod notu :93]; N farklıysa [doğrula].
- **Duman neyi ölçer** (sözleşme :87 madde 7, :90 madde 10; plan :103): C3 kabul oranı (ilk 500; eşik %50), C2-R ve C3 aile kabul oranları, D1 p = 0,30 ve D2 k = 4 gözlemlenemez oranları (eşikler %10 ve %15), denetim gözlemlenebilirlik örneklemi sayıları (≈ 2.000 rastgele DoS + ≤ 176 kanallı kayıtlar + gözlemlenemezler), T16'nın S8 sayıları, gerçek hız.

- **Yeni C2 hız ölçümü [S]** (`runs/ieee39_static_codetest_88d748d4/report.json` `speed.estimates`): S-a39 0,30 sa, S-b39 5,85 sa (CPU %9,1). Eski C2: yük altında (`…_1e2ab319`, CPU %34,5) 0,41 / 8,20 sa; boşta (`…_preC4`, CPU %13,9) 0,36 / 6,99 sa. Fark makine yüküyle uyumludur [E]; kayıt üretim yolu S8'de değişmedi (C2 gate'i: veri çıktıları bayt eşit [S, DURUM "C2 (S8 kodu)"]). Başlamama kuralı C2 hızını kullanmaz: P ve P_yavaş yeni dumanın W'sinden, L = 0,6 × `butce_s`'ten hesaplanır; `butce_s` [K, 8 Kasım] değişmez. Bütçe gerekçesi ve §9 kestirim sütunu ihtiyatlı olarak eski C2'nin yavaş değerini, yanında yeni C2 değerini gösterir.

## 4. Komutlar

C: klonu kökünden; başlatıcılar ana/ek koşuların `baslat_*.sh` kalıbını izler (kök ajan yazar).

```bash
cd /c/ieee39/ieee14-39-dsa-fdia-dataset || exit 9
export ANDES_PY='C:\ieee39\ieee14-39-dsa-fdia-dataset\.venv-andes\Scripts\python.exe'
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1                  # onay eki aracı ve static39 aynı ortamla `pip freeze` SHA'sı alsın (§4.3)
```

**4.1 Bellek denetimi:** S-a39 v2 kartı §4.1'deki `GlobalMemoryStatusEx` tek satırı (`full39.py:153-164` ile aynı alanlar; E: makinesinde çalıştırıldı, çıktı verdi [S]); eşik altındaysa ertelenir.

**4.2 Duman (B4a)** — kilit gerekir; onay eki ve Sa39 kilit eki **kod tarafından** istenmez (`static39.py:263-265`, `:709`), ama plan B4a ön koşulu B3'ün (S-a39 üretimi, gate, Sa39) bitmiş olmasıdır (plan :103); S-a39 duman klasörü **otomatik bulunamaz**: `ieee39_static_a_smoke_*` altında eski `…_1e2ab319` ve yeni `…_88d748d4` iki klasör vardır, `len(cands) != 1` durdurur (`static39.py:697-704`); bu yüzden `--sa-dir` verilir. Çıktı `runs/ieee39_static_b_smoke_88d748d4/`:
```bash
L=runs/sb39_smoke_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage b --smoke 20 --sa-dir runs/ieee39_static_a_smoke_88d748d4 >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_b_smoke_88d748d4        # çıkış 0 = PASS
```
**Duman çıkış kodu 2 beklenendir** (`success` duman için hep false; `static39.py:5, 943, 959`; sözleşme :89 madde 9). Başarı §5.1'deki alanlardan okunur. Çıkış 1 ya da `stop.json` = başarısız.

**4.3 Onay eki** (yalnız duman gate PASS, **yeni** S-a39 v2 kartı §9 "evet"i, yeni kod sınaması raporu `262d7342f542c2acbe3a4273bf94aa1fc204b09e39ba17d3097046609eba9f64` ve P2 tamamlandıktan sonra; ad sürüm son ekli, eski dosyalar kanıt olarak kalır). Kilit, Sa39 kilit eki, kart, S7, S8, kod sınaması ve pip freeze alanları dosyalardan okunur (`write_lock39.py:3-9, 319-352`; S-b için `sa_kilit_eki_sha256` otomatik). Yalnız onay tarihi ve onaylayan yer tutucudur:
```bash
"$ANDES_PY" generator/write_lock39.py annex --stage b \
  --out on_kayit/IEEE39_STATIK_KOSU_ONAYI_b_88d748d4.json \
  --card on_kayit/IEEE39_KOSU_KARTI_Sb39_v2.md \
  --budget-s 64800 \
  --speed "Yeni C2 262d7342… (sürüm8 88d748d4): S-b39 5,85 sa. İhtiyatlı dayanak eski C2: 6,99 sa boşta (preC4), 8,20 sa yük altında (0983fee7…, sürüm8 1e2ab319); duman formülü 110 + 209·N s [S]" \
  --responsible "kök ajan (Claude Opus); denetim gate-reviewer; onay: kullanıcı" \
  --hardware "Mk1: Windows 11, 16 mantıksal çekirdek, 15,2 GB RAM, commit sınırı 32 GB; tek süreç; TDS yok" \
  --approval-date <ONAY_TARIHI_YYYY-MM-DD> --approval-note "<ONAYLAYAN>: §4.1 evet"
```
Önce `--dry`, **başlatıcıyla aynı ortamda** (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`; yukarıdaki `export`'lar). Kart dondurulunca SHA'sı DURUM'a yazılır. Annex `pip_freeze_sha256` bu yorumlayıcıdan alınır; yeni C2 manifestindeki değerle aynı olmalıdır (eski C2 ve S-a39 manifestinde `7ff49d0b…`; yeni C2 manifestinde de `7ff49d0b…` [S, `runs/ieee39_static_codetest_88d748d4/manifest.json`]; aynı ortam; `static39.py:253` denetler) [S: C2 manifest]. Araç `kodtest_rapor_sha256`, `s8_sha256` ve `sa_kilit_eki_sha256` alanlarını dosyalardan okur; Sa39 kilit eki varsayılan olarak sürüm son ekli addan alınır (`write_lock39.py:319-352`). Onay eki varsa araç üzerine yazmaz; bütçe artışı yeni ad + `static39 --annex` ve yeni onay ister.

**4.4 Üretim (B4):**
```bash
L=runs/sb39_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/static39.py --stage b --approved --sa-dir runs/ieee39_static_a_88d748d4 >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
```
`--sa-dir` açıkça verilir (belirsizlik durdurur; `static39.py:697-704`); S-a39 üretim klasörü, `report.success`, `audit.pass_`, kilit eki Sa39 SHA'ları ve 120 kayıt dosyasıyla doğrulanır (`static39.py:709-730`). Çıktı `runs/ieee39_static_b_88d748d4/`. **Süreç ölümünden sonra** aynı komut sürdürür; **bütçe durmasından sonra sürdürme yapılmaz** (§3 Sürdürme). Koşu elle öldürülmez (K1:51; plan :58). Arka planda bekleme görevi `CIKIS` satırını, saatlik denetim `stop.json`'ı, C: boş alanını ve Windows Update durumunu denetler (plan :55-56). **`--lock-run`** gerekçesi ve sınırı S-a39 v2 kartı §4.5'teki gibidir (komuttan bağımsız, `ieee39_makine.sh:541-545`; statik komutla B3a'da (10 Kasım) denendi ve doğru çalıştı [S, DURUM "B3a: S-a39 duman" kaydı]).

**4.5 Üretim denetimi ve kilit eki:**
```bash
"$ANDES_PY" generator/audit_static39.py runs/ieee39_static_b_88d748d4             # çıkış 0
# gate PASS'ten sonra:
"$ANDES_PY" generator/write_lock39.py sb --run runs/ieee39_static_b_88d748d4 --gate "<gate kimliği/tarih>" [--decisions "…"] [--open-item "…"]
"$ANDES_PY" generator/verify_locks39.py --require sb
```
Kilit eki adı sürüm son ekli olur: `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sb39_88d748d4.json` (S8 §4); `--require sb` yalnız bunu karşılar.
`write_lock39 sb`, `report.success = true`, `audit.pass_ = true`, `stop.json` yok, Sa39 kilit eki doğrulanıyor ve manifest `static_a_lock_annex_sha` ona eşit ise yazar; duman klasörünü reddeder (`write_lock39.py:232-278`). Denetim `audit.json`'u klasöre yazdığı için kilit eki yazımından önce koşar.

## 5. Geçme ve durma ölçütleri

### 5.1 Duman (gate B4a)

`ieee39_static_b_smoke_88d748d4/report.json`: `tests` altında `pass_` taşıyan T4, T6, T7, T8, T13b_b, T16, S_T0 hepsi `true` (T5 yalnız rapordur); `criteria.no_stop = true`, `criteria.complete = true`; `success = false`, `smoke = 20` (beklenen); `audit_static39.py` çıkış 0, `audit.json` `pass_ = true`. Kayda geçen sayılar: W = `wall_s_total` ve bant bazlı grup süreleri (§3 başlamama kuralı); C3 kabul (ilk 500) ve aile kabul oranları; C2-R kabulü; D1 p = 0,30 ve D2 k = 4 gözlemlenemez oranları ve paydaları; denetim örneklem sayıları ve denetim süresi; T16 S8 alanları (`alt_low`, `alt_high`, `alt_equal`, `wrap_only`, `sign_only`, `n_same_solution`, `max_diff_same_solution`, `alt_records` ve `j_barrier`). **T16 beklentisi (S8, smoke) [E]:** aynı 20 gruplu duman havuzunda S8 altında `alt_equal` = 2 beklenir (cep kaydı `b:g5_d3_loadstep3:2:D1`: bara 34 radyal, iki gerçek kök eşit J'li ve ikisi de saklanan x̂ ile aynı çözüm değil); bu sayı ≤ allowed (nominal n_starts = 400 ⇒ 4), yani tavan içindedir ve geçer; çekirdek ölçüt başka başlangıçlarla sağlanır. Dayanak: S8 §4 `code_test_static39.py` gerçek veri regresyonu `runs/ieee39_static_b_smoke_1e2ab319/records_g5.npz` kaydında `alt_equal` × 2 verir; tek başına koşturulan bir regresyon (standalone) aynı 20 gruplu dumanda S8 altında aynı sonucu (`alt_equal` 2) gösterdi [E, kök ajan devir notu; artefakt SHA'sı yok]. Bu bir **beklentidir**: yeni duman S-a39 `_v2` dumanı üzerine yeniden koşulur, gerçek sonuç `report.json`'dan okunur; beklenti sonuca bakarak ölçüt değiştirmek için kullanılmaz (AGENTS kural 5). Geçmezse plan :59-61 ve §5.3 son paragraf uygulanır.

**Ön ölçüm sonrası:** duman (yalnız eğitim) bir durdurma eşiğini aşarsa ya da C3 kabulü < %50 çıkarsa **üretim başlamaz**; sözleşme :225/:258 yolunun (eğitim kanıtı → kullanıcı kararı → yeni sözleşme sürümü → gate; en çok bir kez; gerekçe ölçülen sayıdan bağımsız) uygulanıp uygulanmayacağına duman sonrası kullanıcı karar verir. Kod sessizce değiştirilmez. Diğer test başarısızlıkları plan :59-61 ile sınıflanır.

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
| **T16 (S8)** | Havuz: test dışı, `feasible = 1 ∧ se_code = ok`, 200 kayıt × 2 bozulmuş başlangıç, anahtar **408**. Sınıflama S-a39 v2 kartı §5.2 ile aynıdır (S8 §2): kanonik durum uzaklığı d < 1e-4 ∧ \|ΔJ\| ≤ tol_J ⇒ aynı çözüm; aksi hâlde `alt_low` / `alt_high` / `alt_equal`; `wrap_only`, `sign_only` ayrıca sayılır. **Geçme** = çekirdek (en az bir aynı çözüm) ∧ `alt_low + alt_high + alt_equal ≤ ⌊0,01 · n_starts⌋` (nominal n_starts = 400 ⇒ ≤ 4). Aksi hâlde `success = false`, kullanıcıya; eşik sonradan değişmez (S7 :45). Rapor alanları: S-a39 v2 kartı §5.2; `tests.T16` kayıt şemasını değiştirmez | S8 §2; Ek S-b :226; sözleşme :162; `static39.py:466-516, 808-` |
| S-T0 | `wls_masked` tam maskede `gen_core39.wls` ile bit düzeyinde aynı | Ek S-b :217-218 |

### 5.3 Durdurma koşulları (yalnız test dışı kayıtlarla, birikimli, grup sonunda; `static39.py:873-885`)

| Koşul | Eşik | Kaynak |
|---|---|---|
| C3 aile kabul oranı, test dışı ilk 500 C3 kaydı (`parent_se_not_ok` hariç), **bir kez** | < %50 | sözleşme :223, :82 madde 2; Ek S-b :212 |
| D1 p = 0,30'da gözlemlenemez (≥ 100 kayıt) | > %10 | sözleşme :262, :83 madde 3 |
| D2 en büyük k (= 4) gözlemlenemez (≥ 100 kayıt) | > **%15** (A39-2 (c); IEEE14'ün %5'i değil) | sözleşme :262, :321, :328; `static_core39.py:45-46` |
| Bütçe aşımı | `butce_s` | `static39.py:885` (`if time.time() - T0 > budget`) |
| S-a39 grup dosyası eksik / SHA uyuşmuyor | durur | `static39.py:848` |

C2-R için eşik yoktur (sözleşme :193). Her durdurma raporlanır; eşikler ve kurgu sonuca bakılarak değiştirilmez (Ek S-b :93, :212; AGENTS kural 5). Durunca kullanıcıya gidilir.

### 5.4 Denetim (`audit_static39.py`; `generator`'ı içe aktarmaz; `a`'yı `c`'den kendi h(x) uygulamasıyla kurar)

Z − z_clean − a = 0 (NaN'a duyarlı); `mask_avail` ⇔ NaN; J; supp(a) ⊆ A; T1 telemetri (ölçülmüş z_Pg ile); C3 göreli K1–K5 kayıtlı `c`'den, sınırlar sözleşme tablosundan elle; D2 kayıp RTU tamlığı; ‖a/σ‖ bandı ve `zi_leak`; `feasible = 0` neden sayımları; T13b ham dosyası; **gözlemlenebilirlik yeniden sınaması:** ≈ 2.000 rastgele DoS + mevcut WLS kanalı ≤ 176 olan bütün kayıtlar + bütün gözlemlenemezler; T16 bağımsız yeniden hesabı (S8 §2 madde 9; `audit_static39.py:654-684`); erişim günlüğü; c3 kural dosyası (Ek S-b :251-263; sözleşme :87 madde 7, :269, :87 beklenen örneklem ≈ 13.000–15.000 kayıt).

## 6. Test hijyeni (AGENTS kural 1; Ek S :175-178; sözleşme :294)

| Bölme | Ne okunur / hesaplanır |
|---|---|
| `train`, `val`, `cal` (`STAT_SPLITS`, `static39.py:34`) | büyüklük havuzu (`sc.magnitude_pool`, `static_core39.py:714`), C3/D1/D2 durdurma sayıları, T16 havuzu, T5 raporu (oranlar), bölme-bazlı tablolar, denetim örneklemi |
| `test` | **yalnız** yazma (`write`), yapısal denetim (`structural-check`), sayım (`count`), dışa aktarım (`export`); T4/T6/T7/T8/T13b biçim sınamaları geçti/kaldı ve sayı; hiçbir oran, J ya da dağılım yok (`REC_KINDS_TEST`, `static39.py:112, 138`). Denetçi test kayıt dosyası için yalnız bu rolleri izinli sayar |
| etiketler | hiç açılmaz (`labels_opened` denetimi; kod notu :124) |
| ebeveyn S-a39 | S-a39 test grup dosyaları türev üretimi için `write` rolüyle okunur (yapı; istatistik yok) |

Not: T5 raporundaki `stealth_pass`, `stealth_pass_cal`, kritik makine dokunma payı ve |ΔP̂_crit| dağılımları **test dışı** kayıtlardandır. Test için yalnız sayımlar yazılır.

## 7. Çıktılar, SHA kaydı, yedek, gate

- **Klasör `runs/ieee39_static_b_88d748d4/`:** `records_g<gid>.npz` ×120 (grup başına 1.080 türev), `records_index.jsonl`, `attack_log_g<gid>.jsonl` ×120 + `attack_log.jsonl`, `constants.json`, `manifest.json`, `run_log.jsonl`, `access_log.jsonl`, `report.json`, `audit.json`, `features_primary.npz`, `env_pip_freeze.txt`, `t13b_repro.jsonl` [S, `static39.py` `run_b`; tam liste kilit ekinde `static_b_files`].
- **SHA'lar (DURUM'a):** `report.json`, `audit.json`, `manifest.json`, `features_primary.npz`, onay eki b (`…_b_88d748d4.json`), kilit eki `_ek_Sb39_88d748d4`. Dondurulmuş kartın SHA'sı dondurma anında DURUM'a yazılır.
- **Yedek (plan v4 §3 (i)-(iv)):** `write_lock39 sb` sonrası klasör, kilit eki ve onay eki C:'den E: ağacında aynı göreli yola kopyalanır; `static_b_files` SHA'larına göre denetlenir; `verify_locks39.py --root <E:> --runs-root <E:…\runs> --require sb` (E4); yollar `.git/info/exclude`'a. Duman klasörü de kanıt olarak kopyalanır [Ö].
- **Gate (B4):** `report.json`, `audit.json`, `run_log.jsonl`, `access_log.jsonl`, `manifest.json`. Kontroller: testler, T16 S8 sayıları (alt_*, wrap_only, sign_only, n_same_solution), durdurma yok; bütçe durması yok (toplam süre `butce_s`'e karşı raporlanır, aşım kullanıcıya gider), aile × erişim kayıt sayıları ve `feasible = 0` nedenleri, C2-R ve C3 kabulleri (eşiğe karşı yalnız C3), D1/D2 gözlemlenemez oranları (eşiklerin altında), DoS altında yanlış alarm, `nonconv` ayrı sayımı, yalnız telemetriye dokunan C1 sayısı, `stealth_pass_cal` ve eski `stealth_pass` payda ile, test hijyeni (erişim günlüğü), onay eki/kod SHA zinciri; IEEE14 gate emsali gibi 8 grubun (≈ 8.640 kayıt) üretim kodundan bağımsız yeniden hesabı (docs/DURUM "2 Kasım, S-b üretim koşusu" kaydı (koşu gate'i maddesi)) [Ö]. PASS → `write_lock39 sb` → E: yedeği.
- **Veri kartı notu:** S-b39 `features_primary.npz`/kayıtlarındaki x̂ da ham saklanır; §1'deki S8 §3 notu (x̂ kanonik değildir; kanonikleştirme M-39 ve graf ön işlemesinde) veri kartına yazılır [E, S8 §3].
- **Sonraki adım:** IEEE39 veri katmanı tamam (plan :25). M-39 sözleşmesi, yayın kontrol listesi ve her türlü yayımlama kapsam dışıdır, kullanıcıya gider (plan :45-50).

## 8. [A] → [K] (kullanıcı teyitli, 8 Kasım 2026)

[A-1], [A-9], [A-13], [A-17] kullanıcı tarafından teyit edildi: **[K, 8 Kasım 2026]**, DURUM kaydı «Kullanıcı kararı [K, 8 Kasım 2026 20:12]» (yanıt «Öneriler uygun»), madde 3 ve 4 (`SONRAKI_ADIMLAR_FABLE_INCELEMESI.md:76`). S8 bunları değiştirmedi. [A-6] ve [A-7] M-39'a ertelenir (kod notu :106-107) ve burada çözülmez.

| # | Konu | [K] karar (öneri metni; teyit: DURUM, 8 Kasım 2026 20:12) |
|---|---|---|
| **A-1** [K] | Kalibrasyon bölmesi (kod notu :101) | "Test dışı" = `train + val + cal` (sözleşme :294; IEEE14 S-b böyle koştu). **Karar [K]:** büyüklük havuzu, C3/D1/D2 durdurmaları, T16 havuzu ve T5 oranları `cal`'ı içerir; `cal` bu adımda model uydurma ya da seçim için kullanılmaz; "kalibrasyon açılmaz" kuralı (AGENTS kural 1) modelleme içindir |
| **A-9** [K] | Sabit gözlemlenemez RTU kümeleri (kod notu :109) | S-T5 kümeleri kod sınamasına sabittir (5 çift, 6 asgari üçlü, sınır üçlüsü (15, 20, 22)); C2 gate'i bağımsız yeniden üretti [S, `docs/DURUM "C2 sonuç gate'i (Opus): PASS" kaydı (ilk C2); eski C2 raporu `S_T5` (kümeler S8'de değişmedi; yeni C2'de `S_T5` geçti [S]): 1.180 vaka, tek RTU 39/39 gözlemlenebilir]. **Karar [K]:** kabul. Üretim denetimi gözlemlenebilirliği kendi bağımsız yöntemiyle yeniden sınar; sınır üçlüsünde kodun ölçütü rank'tan biraz fazla eler (sözleşme :254-255) ve raporda belirtilir |
| **A-13** [K] | Bütçe (kod notu :113) | Onay eki `butce_s` zorunlu ve ≤ 36 sa (`static39.py:237`). **Karar [K]:** `butce_s` = 64.800 s (§3); aşan koşu durur, bütçe artışı yeni onay ister |
| **A-17** [K] | "Temel vaka" (σ/\|h\| tablosu, kod notu :135, :141) | Tablo S-a39 denetçisinde hesaplanır (`relative_noise`, `audit_static39.py:292-308`); S-b39 raporu σ ölçeklenmediğini ve tabloyu S-a39 denetimine atıfla yazar. **Karar [K]:** "temel vaka" = α ≈ 1 alt kümesi, betimleyici, etiketli |

## 9. Kullanıcıya sunulacak metin

**Tek onay (yeni).** S-b39 satırları (duman ve üretim) S-a39 **v2** kartı §9'daki **dört satırlı tek metnin** parçasıdır; metin iki `_v2` kart gate'ten geçip dondurulduktan sonra sunulur, 8 Kasım "evet"i yeni sürüm8 için geçerli değildir; bu kart ayrı ikinci bir onay metni taşımaz [Ö; varsayılan; plan §2 :43 "tek bir evet"]. Bu karta ait iki satır, aynı sayılarla:

| Adım | Komut | Girdi | Kayıt | TDS | Süreç | Ölçülmüş kestirim | `butce_s` | Tavan |
|---|---|---|---|---|---|---|---|---|
| S-b39 duman | `static39.py --stage b --smoke 20 --sa-dir runs/ieee39_static_a_smoke_88d748d4` | S-a39 duman çıktısı (`runs/ieee39_static_a_smoke_88d748d4`) | ≈ 21.600 türev | 0 | 1 | 4.290 s (1,19 sa) [Ö, S bileşenlerinden: 110 + 209·20]; yük altında ≈ 1,39 sa | 7.200 s (smoke varsayılanı) | 2 sa |
| S-b39 | `static39.py --stage b --approved --sa-dir runs/ieee39_static_a_88d748d4` | S-a39 çıktısı (120 grup) | ≤ 129.600 | 0 | 1 | 5,85 sa [S, yeni C2 `262d7342…`]; ihtiyatlı dayanak eski C2: boşta 6,99 sa (`…_preC4`), yük altında 8,20 sa (`0983fee7…`, sürüm8 `1e2ab319`); eski sürüm8 dumanı W_done 3.993,7 s [S, DURUM "B4a: S-b39 duman"] | 64.800 s (18 sa) | 36 sa |

Başlamama kuralı (§3): P = 110 + (W − 110) × n_groups / 20 ve yavaş-bant P_yavaş, L = 38.880 s; aksi hâlde üretim başlamaz ve kullanıcıya sorulur; W, P, W_done, P(W_done), 6 × W_done ve karar DURUM'a yazılır. S-b39 üretimi birkaç saat sürer: Windows Update duraklatması karşılanıyor (`PauseUpdatesExpiryTime` 2026-11-22T17:28:25Z [S, DURUM "Windows Update" kaydı, 8 Kasım 20:37]; plan :68-69 koşulu ≥ 20 Kasım) ve B4 öncesinde yeniden okunur (P9). Çıktı ≈ 1,5 GB [Ö]. Bütçe durmasından sonra sürdürme yoktur; yeni onay istenir.

## 10. Kullanıcı kararları (öneriyle)

U1–U7 ve U10 [K, 8 Kasım 2026] ("Öneriler uygun") verilmiştir ve sürüm8 değişimiyle yeniden istenmez. Yeni olan yalnız U9'un adı, U8'in durumu ve §4.1 yeni "evet"idir.

| # | Karar | Öneri |
|---|---|---|
| U1 | Duman N | **20** (S-a39 dumanıyla aynı). Alternatifler: 12 (yalnız bant 0; 0,73 sa), 25 (3 bant; 1,48 sa, tavana %13 pay) |
| U2 | Üretim `butce_s` | **64.800 s (18 sa)** |
| U3 | [A-1] cal test dışıdır | **Evet** |
| U4 | [A-9] sabit kümeler | **Kabul** |
| U5 | [A-13] bütçe zorunlu ve ≤ tavan | **Kabul** |
| U6 | [A-17] "temel vaka" = α ≈ 1 alt kümesi | **Kabul** |
| U7 | `--lock-run` | **Evet** |
| U8 | Windows Update (B4 üretimi) | **Karşılandı** [S]: duraklatma 2026-11-22T17:28:25Z'ye kadar (DURUM "Windows Update" kaydı); B4 öncesi yeniden okunur |
| U9 | Kart dondurma adı `on_kayit/IEEE39_KOSU_KARTI_Sb39_v2.md` (v1 `…_Sb39.md` kanıt olarak kalır) | **Evet** [Ö; yeni] |
| U10 | Onay biçimi | **Tek "evet", dört satır** (S-a39 v2 kartı §9); iki ayrı onay plandan sapmadır. **Yeni "evet" iki `_v2` kart gate'ten geçtikten sonra istenir** (S8 §6 madde 5) |

## 11. Kanıt sınırı ve belirlenemeyenler

- Süre, disk ve denetim süresi kestirimleri eğitim kaydı ölçümlerine dayanır. IEEE14 S-b kestirimi (1–2 sa [Ö]) ölçülen 2,95 sa'ten 1,5–3 kat sapmıştı [S, docs/DURUM "2 Kasım, S-b üretim koşusu" kaydı].
- C2-R/C3/D1/D2 oranları: 180 pilot eğitim noktasında C3 0,95, C2-R 0,17, D1 p = 0,30 gözlemlenemez 0/22, D2 k = 4 gözlemlenemez 1/23 [S, eski C2 `report.json` (`0983fee7…`) `s_t15_c3_acceptance`, `s_t10_c2r_acceptance`, `tests.S_T14`]. Küçük eğitim örnekleridir; üretim değeri farklı olabilir ve durdurma eşiklerine karşı hiçbir güvence vermez.
- Üretim denetimi (≈ 13.000–15.000 gözlemlenebilirlik yeniden sınaması) süresi bilinmiyor.
- C: klonu C2 öncesi `c0d7e5e`'ye çekildi ve C2 orada koştu [S, DURUM "C2 (S8 kodu)" girdisi; C2 gate'i C: HEAD'i doğruladı]. `.venv-andes` pip freeze SHA'sı onay eki aracı tarafından koşu ortamıyla eşlenir; yeni C2 manifestiyle karşılaştırma §4.3'tedir.
- Farklı N'li duman düzeni sınanmadı. Statik komutla `--lock-run` B3a'da denendi ve doğru çalıştı [S, DURUM "B3a: S-a39 duman" kaydı].
- Yeni C2 raporu (`262d7342…`) C2 sonuç gate'inden geçti (P6); `speed.estimates`: S-a39 0,30 sa, S-b39 5,85 sa, T16 bileşeni 23 s [S]. Bütçe gerekçesi ve §9 ihtiyatlı olarak eski C2'nin yük altındaki değerini de gösterir (§3.1). S8 §5 sayıları (alias oranları, cep olasılıkları, `alt_equal` × 2 beklentisi) [E]'dir: eğitim dumanından, scratch betiklerle, artefakt SHA'sı olmadan; kart bunlara ölçülmüş sonuç gibi dayanmaz.
