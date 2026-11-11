# IEEE39 otonom yürütme planı: v5 notu (S8 değişikliği ve yeniden koşular)

**Durum:** taslak, 11 Kasım 2026, gate bekliyor. Bu not `plan_taslak/IEEE39_OTONOM_YURUTME_PLANI.md` v4'ün (SHA `6bf06f93…`) ekidir; v4 metnine dokunmaz. Kaynak: S8 §4 "Kartlar ve plan" ("Plan v4 §4'e B3/B4 yeniden koşu notu eklenir (v5, gate)"). Yalnız aşağıdaki maddeler değişir; v4'ün geri kalanı (§1–§3, §5–§7, durma kuralları, gate kuralı, yedek ve Windows Update düzeni) aynen geçerlidir.

**Kanıt etiketleri:** [K] karar, [S] ölçülmüş (dosya), [Ö] öneri, [E] keşif, [doğrula] bu notta denetlenmedi (kök `AGENTS.md` kural 4).

## 1. S8 ve yeni sürüm8

- **S8 dondu** [K, 11 Kasım 2026]: `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S8.md`, SHA `70169642…` [S, `sha256sum`; DURUM "S8 donduruldu" kaydı]. T16 başlangıçları kanonik durum uzaklığıyla sınıflar (S7 §2 madde 2–5'in yerine); c_max = %1, n_starts, tol_J ve 1e-4 eşiği korunur; ad biçimi `_<v8>` son ekidir (S8 §6 madde 4a). Gerekçe: S-b39 dumanı (eski sürüm8) T16'da düştü; B4a gate'i BLOCK (ölçüt/tanım), kullanıcı kararı "(i) S8 değişikliği" (DURUM "B4a gate'i (Opus): BLOCK" kaydı).
- **Yeni kod ve sürüm8:** kod commit `c0d7e5e`, sürüm8 `88d748d4` [S, sha256(`gen_core39.py` ‖ `static_core39.py` ‖ `static39.py`) ilk 8 hane]; eski `1e2ab319`. Kod gate: tur 1 BLOCK (B1: denetçinin `j_barrier` karşılaştırma toleransı), tur 2 PASS [S, commit mesajı; DURUM "S8 kod gate'i (Opus)" kaydı].
- **C2 yeniden koşusu** `runs/ieee39_static_codetest_88d748d4/` C:'de 11 Kasım 10:20–10:28 koştu: 33/33, TDS 0, rapor SHA `262d7342f542c2acbe3a4273bf94aa1fc204b09e39ba17d3097046609eba9f64`. C2 sonuç gate'i (Opus) PASS [S, DURUM "C2 (S8 kodu)" girdisi].

## 2. v4 §4 satırlarının yeniden koşusu (B3a, B3, B4a, B4)

Her satır `_v2` kartıyla ve sürüm son ekli adlarla yeniden koşulur; ön koşullar v4'tekilere ek olarak "yeni C2 sonuç gate PASS + `_v2` kartları gate'ten geçmiş ve dondurulmuş + yeni §4.1 evet" (§4) ister.

| Satır | Kart | Klasör / dosya (sürüm8 `88d748d4`) | Ek ölçüt |
|---|---|---|---|
| B3a S-a39 duman | `Sa39_v2` | `runs/ieee39_static_a_smoke_88d748d4` | T16 S8 alanları; B3a gate'inde W, W_done kaydı |
| B3 S-a39 | `Sa39_v2` | `runs/ieee39_static_a_88d748d4`; onay eki a `on_kayit/IEEE39_STATIK_KOSU_ONAYI_a_88d748d4.json`; kilit eki `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39_88d748d4.json` | **S8 §4:** eski `runs/ieee39_static_a_1e2ab319` ile dizi düzeyinde bit karşılaştırması (yalnız test dışı grup dosyaları ve `features_primary` test dışı satırları; test grup dosyalarında yalnız kayıt sayısı ve `record_id`); fark çıkarsa gate'e raporlanır |
| B4a S-b39 duman | `Sb39_v2` | `runs/ieee39_static_b_smoke_88d748d4`; komutta `--sa-dir runs/ieee39_static_a_smoke_88d748d4` zorunlu | T16: aynı 20 gruplu duman için `alt_equal` = 2 beklenir ve geçer [E; ölçülmedi] |
| B4 S-b39 | `Sb39_v2` | `runs/ieee39_static_b_88d748d4`; onay eki b `…_b_88d748d4.json`; kilit eki `…_ek_Sb39_88d748d4.json` | Windows Update koşulu karşılanıyor (duraklatma 2026-11-22T17:28:25Z'ye kadar (≥ 20 Kasım koşulu) [S, DURUM "Windows Update" kaydı]); B4 öncesi yeniden okunur |

- **`--sa-dir`:** `runs/` altında eski ve yeni S-a39 klasörleri birlikte durduğundan otomatik bulma ("tam bir adet") belirsiz sayılır ve durur (`static39.py:697-704`); S-b39 komutları `--sa-dir` verir [S, kod okundu].
- **Değişmeyenler [K]:** duman N = 20; `butce_s` 3.600 s ve 64.800 s; %60 başlamama kuralı (W_done, P(W_done) ve 6 × W_done kaydı eklenir); 120 grup; [A-1], [A-9], [A-13], [A-17] (DURUM "Kullanıcı kararı [K, 8 Kasım 2026 20:12]" kaydı).
- **B2 ana kilidi** (`on_kayit/analiz_kumesi_kilidi_ieee39.json`, SHA `84c31cbf…`) yeniden yazılmaz ve `static39`'u bağlamaz (S8 §4). Kilitteki `writer_sha256` (`e9a0435a…`) güncel `write_lock39.py` (`dffc6ef0…`) ile uyuşmaz; bu yüzden `write_lock39 main --dry` B2 kilidini artık yeniden üretemez (DURUM "B2 ana kilidi notu" girdisi [S]). Kilit, kendi SHA'ları ve B2 gate'i (PASS) ile geçerlidir.

## 3. Geçersiz kılınan kanıt (kanıt olarak kalır; AGENTS kural 2)

| Dosya / klasör | SHA |
|---|---|
| `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Sa39.json` (eski Sa39 kilit eki) | `626fb6f1…` |
| `on_kayit/IEEE39_STATIK_KOSU_ONAYI_a.json` (eski onay eki a) | `cd5e6479…` |
| `runs/ieee39_static_a_smoke_1e2ab319`, `runs/ieee39_static_a_1e2ab319`, `runs/ieee39_static_b_smoke_1e2ab319` | – (eski sürüm8 koşuları; üretim klasörü §2'deki bit karşılaştırmasının referansı) |

Eski C2 raporları (`runs/ieee39_static_codetest_1e2ab319`, `…_preC4`; `0983fee7…`) onay eki için geçerli değildir; kartlarda yalnız hız dayanağı olarak anılır. Eski S-a39 sonuçları (T16 S7 altında 400/400, `success` true) yeni sürüm8'in başarı kanıtı değildir; S8 altında aynı sonuç beklenir [E] ve gate'te bit karşılaştırmasıyla sınanır.

## 4. Yeni §4.1 "evet"

v4 §4.1'in dört satırlı tek "evet"i yeni sürüm8 için **yeniden** istenir (S8 §6 madde 5; S8 teyidi koşu onayı değildir). Sıra [Ö]: S8 kod gate PASS ✓ → yeni C2 + C2 sonuç gate → `Sa39_v2` ve `Sb39_v2` kart gate'i → dondurma (`on_kayit/IEEE39_KOSU_KARTI_Sa39_v2.md`, `…_Sb39_v2.md`) → **yeni "evet"** (kartların §9 metni) → B3a → B3 → B4a → B4. 8 Kasım "evet"i ve eski onay eki a bu sürüm8'e uygulanmaz; yeni onay ekleri yeni onay tarihini taşır. Hesap ≈ 2 sa, gate'lerle ≈ 1 gün [Ö, S8 §4]. §4.1 listesi yeni C2 kestirimleriyle (0,30 / 5,85 sa) doldurulur; eski C2'nin yavaş değerleri ihtiyatlı dayanak olarak yanında durur (plan v4 :123); başlamama kuralı ve L değişmez.

## 5. Graf veri eki planı

`plan_taslak/GRAF_VERI_EKI_PLANI.md` (v0.1, B4 sonrası gate'lenecek) S8 §3'teki x̂ kanonikleştirme notunu devralır: ham x̂ saklanır, 2π ve işaret kanonikleştirmesi (S8 §2 madde 1) M-39 ve graf ön işlemesinde yapılır; radyal baralarda V yerel olarak zayıf tanımlıdır. Bu not devralmayı kayda geçirir; graf planı metni bu notla değiştirilmedi.

## 6. Kanıt sınırı

Bu not yürütme düzenidir; ölçülmüş yeni sonuç içermez. S8 §5'teki alias oranları ve olasılıklar [E]'dir (eğitim dumanı, scratch betik, artefakt SHA'sı yok). Yeni koşuların hiçbiri henüz yoktur; yeni C2 raporu ve S8 kod gate turları DURUM'a kayıtlıdır (§1).
