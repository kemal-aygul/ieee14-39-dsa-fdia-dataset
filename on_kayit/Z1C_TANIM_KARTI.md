# Z1-c tanım kartı: saldırı yerelleştirme etiketleri (IEEE14, IEEE39)

**Durum:** dondurulmuş, 12 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK (B1–B5; B1/B2 ölçüt/tanım ama A-Z3/A-Z8'i değiştirmez), tur 2 PASS. Gate'li taslak `plan_taslak/Z1C_TANIM_KARTI.md` v2.1, SHA `46273b778dc97e5a9be9b05a5ae8ac3f300727e74a313754f0942c4158c39e36`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır.
- **Kullanıcı kararı [K, 12 Kasım 2026]: IEEE39 REF barası `y_changed`'de "A-Z3 aynen: REF dahil".** REF gerilimi m_b > ε ise ikincil etikette işaretlenir; birincil etiket REF içermez. Kayıtlı `changed_buses` ile REF farkı veri kartında ayrı satırdır (§5 (b)).

Plan §3'teki sıra kart → kod'dur. Bu kart, etiket tanımını ve ε'u veri görülmeden önce sabitler. Kod, bağımsız denetçi ve koşu komutları kod gate'inden sonra bir koşu eki (`Z1C_KOSU_EKI`) ile sabitlenir. Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dayanak, onay ve kapsam

- **Plan:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1, SHA `bb7017af…`, Z0 tur 2 PASS. Bu kart plan §1 Z1-c'yi uygular.
- **Kullanıcı kararları [K, 12 Kasım 2026]:**
  - "Evet, Z1-c'ye başla".
  - A-Z3 ve A-Z8 dahil A-Z1…A-Z10 için "Hepsi öneriyle uygun".
- **Kapsam:**
  - TDS yoktur.
  - Kilitli dosyalar değişmez (AGENTS kural 2).
  - Veri yayımı ve harici paylaşım yetkilendirilmez (kural 6).
  - Etiketler graf dosyalarına girmez; `record_id` ile eşlenir.
  - Bu kart metrik sonucu üretmez. Değerlendirme metrikleri (bara düzeyi F1, top-k isabet) ön kayıtta tanımlanır: IEEE14 için M2-c, IEEE39 için M-39.

## 2. Satır kümesi

- Satır kümesi graf ekiyle ve `features_primary` ile aynıdır (graf eki G-A4):
  - S-a'da `se_code = ok`;
  - S-b'de `feasible = 1 ∧ se_code = ok`.
- `c_A = −1` olan ya da dışa aktarıma girmeyen kayıtlar etiket dosyasına girmez.
- **Beklenen satır sayıları** [S, graf eki G2 ve G3 denetimi]:

  | Sistem | S-a | S-b |
  |---|---|---|
  | IEEE14 | 14.400 | 115.262 |
  | IEEE39 | 14.400 | 116.800 |

- `record_id` sırası graf kayıt dosyalarının sırasıyla aynıdır. Dosya düzeni grup başınadır: `labels_loc_<sa|sb>_g<N>.npz`.

## 3. Etiket tanımı [K, A-Z3 ve A-Z8]

**Durum vektörü.** Kayıttaki `c` (float64, uzunluk N_ST = 2NB−1: IEEE14 27, IEEE39 77) saldırının durum farkıdır; düzeni [θ (NB−1; ref açısı çıkarılmış, rad), V (NB, pu)] (`gen_core.py:77-78`, `gen_core39.py:91-92`). Bara b'nin sütunları: θ_b → b (b < REF) ya da b−1 (b > REF); V_b → NB−1+b. REF `constants.json`'dan okunur (IEEE14 0, IEEE39 38). max|c| rad ve pu bileşenlerini birlikte alır (A-Z3 tanımı).

**Bara başına etkin değişim:**
- m_b = max(|c_θ,b|, |c_V,b|) / max|c|.
- Ref barada θ bileşeni yoktur; m_ref = |c_V,ref| / max|c|.
- max|c|, `c`'nin bütün bileşenlerinin mutlak değerlerinin en büyüğüdür.

m_b float64 olarak tam bu ifadeyle hesaplanır: `max(abs(c[θ_b]), abs(c[V_b])) / max(abs(c))`, REF için `abs(c[V_REF]) / max(abs(c))`; karşılaştırma `m_b > 1e-6`. Üretici ve denetçi aynı ifadeyi kullanır (ε·max|c| ile çarpımlı biçim kullanılmaz).

**Eşik ε** [K, A-Z8]: her iki sistemde 1e-6, göreli. Koşudan önce bu kartla dondurulur ve sonuca bakılarak değiştirilmez (kural 5).
- IEEE39'da sayısal kalıntı ile gerçek değişim arasında kesin bir boşluk yoktur [S, Z0 gate'i, yalnız eğitim örneklemi]. Bu nedenle ε'a yakın m_b değerlerinin sayısı yalnız eğitim bölmesinde, bilgi olarak raporlanır. Ayrıntı §5'tedir.

**Etiket alanları** (kayıt başına):
1. **`y_target`** (birincil; NB uzunluğunda bool): b ∈ `target_buses` ve m_b > ε.
2. **`y_changed`** (ikincil; NB bool): m_b > ε.
   - REF dahildir (m_ref yukarıdaki gibi). Saklanan `changed_buses` iki yönden farklıdır ve etiket olarak kullanılmaz: (i) kesin c ≠ 0 ölçütü sayısal kalıntıyı içerir; (ii) `changed_buses_of` V_ref değişse de REF'i yapısal olarak dışlar (`static_core.py:275`, `static_core39.py:352`). `target_buses` REF'i hiçbir zaman içermez (hedef havuzu REF'i dışlar: `static_core.py:502, 528`; `static_core39.py:610, 636`); bu yüzden `y_target` REF içermez. IEEE14'te REF (bara 1) sanal ölçümlü bara 8'e komşu değildir ve c_V,ref eğitim örnekleminde hep tam sıfırdır. IEEE39'da REF (indeks 38, bara 39) sanal ölçümlü baralara komşudur; tam erişimli ailelerde (C2-F, C2o, C3, D3) c_V,ref çoğu kayıtta ε'un üstündedir [S, kart gate'i, yalnız eğitim grupları 0 ve 1].
3. **`y_channel`** (kanal düzeyi; NC = len(KIND) uzunluğunda bool (IEEE14 92, IEEE39 229; telemetri kanalları dahil)): kayıttaki `mask_true`, yani supp(a), aynen alınır.
4. **`bus_label_defined`** (bool): bara düzeyi etiketin tanımlı olup olmadığı. Değeri §3'teki aile kuralına göre belirlenir.

**Dosya içeriği** (grup başına `labels_loc_<sa|sb>_g<N>.npz`; plan §1'deki `labels_loc_g<N>` adının S-a/S-b ayrımıyla inceltilmişidir; belirlenimci yazım, `export_graph.write_npz` emsali): `record_id` (`<U`; aynı grubun graf kayıt dosyasındaki `record_id` dizisiyle bit düzeyinde aynı), `y_target` (bool, n × NB), `y_changed` (bool, n × NB), `y_channel` (bool, n × NC), `bus_label_defined` (bool, n).

**Aile kuralı:**

| Kayıt türü | `bus_label_defined` | `y_target`, `y_changed` | `y_channel` |
|---|---|---|---|
| C2-F, C2-R, C2-V, C2o, C3; D3 (saldırı kısmı) | true | §3 tanımına göre | `mask_true` |
| C1 | false | tüm sıfır (c ≡ 0) | `mask_true` |
| Temiz (S-a; `c_A = 0 ∧ dos = 0`) | true | tüm sıfır | tüm sıfır |
| D1, D2 (`c_A = 0`, `dos = 1`) | true | tüm sıfır | tüm sıfır |

- Aile anahtarı `attack_family`'dir; `c_A`/`dos` beklenen değerleri yapısal denetimdir: temiz 0/0; C1, C2-F, C2-R, C2-V, C2o, C3 1/0; D1, D2 0/1; D3 1/1. S-b'de `attack_family = clean` ya da `c_A = 0 ∧ dos = 0` satırı yoktur.
- C1, D1, D2: `c` alanı vardır ve sıfır vektördür (`static_core.py:428`, `static_core39.py:536`); `target_buses` ve `changed_buses` `'[]'`'dir. m_b hesaplanmaz; yapısal denetim `c ≡ 0` ve boş listeleri sınar. D1/D2'de `mask_true` tüm sıfırdır.
- S-a satırlarında `c`, `target_buses`, `changed_buses` ve `feasible` alanları yoktur (`A_FIELDS`); S-a etiketleri bu alanlar okunmadan kurulur. Yapısal denetim: `attack_family = clean`, `c_A = 0`, `dos = 0`, `mask_true` tüm sıfır.
- D3: saldırı kısmı `c`, `target_buses`, `changed_buses`, `a` ve `mask_true` (= supp(a)) alanlarındadır; kayıp kısmı yalnız `mask_avail`'dadır (`dos_rate` = 0,10). supp(a) kayıptan muaftır (`static_core.py:545`, `static_core39.py:653`), bu yüzden `mask_true` ⊆ `mask_avail`. Kayıp kısmı hiçbir etikete girmez.
- Temiz ve D1/D2 kayıtları için kaynak: A-M1-1. D1/D2 ayrı katman olarak raporlanır.

**Bara indeksi:** 0 tabanlıdır ve graf düğüm sırasıyla aynıdır (`constants.json`). `target_buses` JSON dize olarak saklanır; değerleri zaten 0 tabanlı indekstir [S, kod: `static_core.py:453, 502, 528`; `static_core39.py:561, 610, 636`; kart gate'i eğitim değerleri IEEE14 1–13, IEEE39 0–37, REF yok]. Dönüşüm yapılmaz; kod sınaması değer aralığını ve REF yokluğunu sınar.

**Ön koşullar ve tutarlılık koşulları** (kod sınamasında ve denetimde sınanır; ihlal §7'ye göre durdurur):
- Bara düzeyi etiketi tanımlı her saldırı kaydında (C2-F, C2-R, C2-V, C2o, C3, D3) `c` sonludur ve max|c| > 0'dır. Sağlanmazsa m_b hesaplanmaz; bu kaynak veri kusurudur.
- Bu kayıtlarda `y_changed` boş değildir. max|c|'yi veren bileşenin barasında m_b = 1 > ε olduğundan, ön koşul sağlanınca bu tanım gereği doğrudur. Boş `y_changed` bulgu değil, kusurdur.
- `y_target` ⊆ `y_changed` (tanım gereği; uygulama sınaması).
- `y_changed` ∖ {REF} ⊆ kaynak `changed_buses` (m_b > ε ⇒ c_b ≠ 0); REF hiçbir kayıtta `changed_buses`'ta bulunmaz.
- `target_buses` boş değildir, yinelenen değer içermez ve değerleri {0, …, NB−1} ∖ {REF} içindedir.
- **Bulgu (kusur değil):** `y_target` boş olan saldırı kaydı. A-Z3 tanımına göre bu kaydın birincil etiketi tüm sıfırdır ve `bus_label_defined` true kalır. Aile × bölme başına sayılır ve raporlanır. Ölçütte nasıl ele alınacağı ön kayda (IEEE14 M2-c, IEEE39 M-39) bırakılır.
- `target_buses` içinde olup m_b ≤ ε kalan baraların sayısı raporlanır. Z0 gate'inde bu oran IEEE39 eğitim örnekleminde ≈ %9'du [S, `runs/gate_betikleri/z0gate/loc_hist.py`, S-b eğitim grupları 0, 1, 4, 5; çıktı dosyaya yazılmadı].

## 4. Test hijyeni ve erişim (plan §0; AGENTS kural 1)

- Etiket üretiminde test ve cal kayıt dosyaları yalnız `export` rolüyle açılır. Okunan alanlar: S-b'de `record_id`, `split`, `group_id`, `attack_family`, `c_A`, `dos`, `feasible`, `se_code`, `c`, `target_buses`, `changed_buses`, `mask_true`; S-a'da `record_id`, `split`, `group_id`, `attack_family`, `c_A`, `dos`, `se_code`, `mask_true`. Graf kayıt dosyalarından yalnız `record_id` `structural-check` rolüyle okunur.
- Kaynak grup dosyalarının SHA'ları Sa/Sb ek kilitlerindeki SHA'larla, graf kayıt dosyalarınınkiler `_ek_G` kilitleriyle eşleşmezse koşu hiçbir şey yazmadan durur.
- Kod sınaması ve denetçi öz-sınaması yalnız eğitim grupları ve sentetik veriyle yapılır; test ve cal yalnız asıl koşuda açılır.
- Test ve cal için yalnız sayımlar ile geçti/kaldı sonuçları raporlanır. Dağılım istatistiği raporlanmaz; ε yakınlığı ve m_b dağılımı yalnız eğitimde raporlanır.
- Bütün erişimler `access_log.jsonl`'a yol, SHA, rol ve bölmeyle yazılır.
- Bağımsız denetçi etiketleri `c`, `target_buses`, ε ve aile kuralından yeniden türetir ve bit düzeyinde karşılaştırır. Test ve cal için yalnız eşitlik sonucu ve sayım yazar. Denetçi ayrıca bütün eğitim bölmesinde (plan §1 Z1-c, "Bilinen uyumsuzluk") Z0 ölçüsünü yeniden ölçer: aile başına, `changed_buses` içinde max(|c_θ,b|, |c_V,b|) < 1e-9·max|c| olan en az bir REF dışı bara bulunan kayıt oranı. §5'teki eğitim histogramını ve (a)/(b) sayılarını bağımsız yeniden hesaplar; üreticinin `report.json`'uyla eşitlik sonucunu `audit.json`'a yazar. Veri kartına giren sayılar bu denetimden alınır.
- Denetçi test ve cal kayıt dosyalarını `structural-check` rolüyle açar, §4'teki S-a/S-b okuma listesindeki alanları okur ve bu bölmeler için yalnız etiket eşitliği, §3 koşullarının geçti/kaldı sonucu ve sayımları yazar.

## 5. Raporlanacak sayılar (yalnız bilgi; karar ölçütü değildir)

- **Aile × bölme başına** (test için yalnız sayım):
  - kayıt sayısı;
  - `bus_label_defined` sayısı;
  - `y_target` ve `y_changed` boyutlarının toplamı;
  - boş `y_target` olan saldırı kaydı sayısı (§3 bulgusu); boş `y_changed` sayısı (0 olmalı; değilse §7);
  - `target_buses` içinde m_b ≤ ε kalan bara sayısı.
- **Yalnız eğitimde:**
  - m_b histogramı: kenarlar `[1e-16, 1e-15, …, 1e-1, 1.0]` (sabit sayılar), dilim = `np.searchsorted(kenarlar, m_b, side='right')`; ayrıca tam sıfır ve (0, 1e-16) dilimleri; m_b = 1 son dilimdedir. Hedef baralar, hedef dışı REF dışı baralar ve REF ayrı raporlanır.
  - ε yakınlığı: (1e-7, 1e-6] ve (1e-6, 1e-5] aralıklarındaki bara sayıları, aynı üç grup için ayrı.
- Kaynak `changed_buses` ile `y_changed` farkı, aile × bölme başına iki ayrı sayıyla (test ve cal için yalnız sayım): (a) `changed_buses` içinde olup m_b ≤ ε kalan bara sayısı (sayısal kalıntı; Ek S-b:197 uyumsuzluğu, A-Z10); (b) `y_changed` içinde REF bulunan kayıt sayısı (yapısal REF dışlaması). `y_changed` ∖ {REF} içinde olup `changed_buses`'ta bulunmayan bara sayısı 0 olmalıdır (§3). (a) ve (b) veri kartına ayrı satırlar olarak yazılır.

## 6. Ürün, kilit, kapılar

- **Çıktı:** `runs/<sistem>_localization_v1/` klasörü. İçinde etiket npz dosyaları, `schema.json` (alan sözlüğü, aile kuralı, ε), `report.json`, `manifest.json` ve `access_log.jsonl` bulunur. Klasörün sonuna bağımsız denetimin `audit.json` ve `audit_access_log.jsonl` dosyaları eklenir.
- **Kapılar** (plan §3):
  1. kod (worker 1) ve bağımsız denetçi (worker 2, kodu okumadan);
  2. kod gate'i;
  3. koşu eki ve ek gate'i;
  4. koşu;
  5. sonuç gate'i;
  6. `_ek_Z1c` kilidi.
- **Kilit araçları:** `write_lock_z1.py` ve `verify_lock_z1.py` bir Z1c paketiyle genişletilir. Bu genişletme ayrı bir kod gate'inden geçer.
- **Kilit adları:**
  - IEEE14: `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1c.json`;
  - IEEE39: `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1c_88d748d4.json`.
- **Git:** Koşudan önce `.gitignore`'a `runs/*_localization_v1*/labels_loc_*.npz` ve `.git/info/exclude`'a `runs/ieee39_localization_v1*/` satırı eklenir (graf ve Z1-a emsali) ve `git check-ignore -v` ile doğrulanır. IEEE14 klasörünün küçük dosyaları (`schema.json`, `report.json`, `manifest.json`, `access_log.jsonl`, `audit.json`, `audit_access_log.jsonl`) ve kilidi commit edilir; npz SHA'ları kilitte durur. IEEE39 klasörü ve kilidi git dışında kalır (`.git/info/exclude:11` kilit adını zaten kapsar).
- Her adımdan sonra `verify_locks.py`, `generator/verify_locks39.py --require sb`, `generator/verify_lock_graph.py --require ieee14,ieee39` ve `generator/verify_lock_z1.py --require ieee14,ieee39` koşulur. Kilit araçlarının Z1c genişletmesi kilit adımından önce gate'ten geçer. Kilit, dondurulmuş bu kartın ve koşu ekinin (`on_kayit/Z1C_KOSU_EKI.md`) SHA'larını kaydeder.

## 7. Durdurma ve politika

- Kod ya da ayrıştırma kusuru: düzeltme, kod gate'i ve yeni klasör (`_v2`) gerekir. ε ve tanımlar değiştirilmez.
- Tutarlılık koşulu ihlali (§3) kod kusurudur; boş `y_changed` de buna girer. §3 ön koşulunun ya da §3 aile kuralı yapısal denetiminin kaynakta ihlali veri kusurudur: koşu durur, etiket dosyası yazılmaz ve kullanıcıya gidilir; kilitler değişmez. Boş `y_target` §3 bulgusudur ve koşuyu durdurmaz.
- Etiket tanımı ve ε, kodun ya da sonuçların görülmesinden sonra değişirse, bu bir sözleşme değişikliğidir. Gate'ten ve kullanıcı kararından geçer.
