# Z1-d A5 + A6 yürütme planı (veri kartı ve taban skor çerçevesi)

**Durum:** taslak v0.2, 14 Kasım 2026 (plan gate'i tur 1 koşullu PASS; R-1…R-11 aynen uygulandı). **Kullanıcı kararları [K, 14 Kasım 2026]:** U-0 "Onaylıyorum"; U-A5-1…4 "Hepsi öneriyle uygun"; U-A6-1…3 "Hepsi öneriyle uygun"; U-A6-4 "Kilit yok". Plan gate'inden ve kullanıcı kararlarından (§4) önce yürütülmez.
**Dayanak:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1 (bb7017af…) §1 Z1-d A5, A6 ve §3 Z1-d satırı; kullanıcı isteği [K, 14 Kasım 2026]: "A5 ve A6'yı planla, benden alman gereken onayları al ve sırayla çalıştır."
**Ön koşul [S]:** Z1-d A4 iki sistemde kilitli (`on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1d.json` 3df14f94…, `..._ieee39_ek_Z1d_88d748d4.json` 20dfe725…; DURUM 14 Kasım).

Bu plan Z1 planını değiştirmez; yalnız A5 ve A6'nın adımlarını, kapılarını ve kullanıcı kararlarını ayrıntılandırır. Z1 A5 listesine iki beyanlı ek yapılır: README durum tablosu güncellemesi (yalnız 'Durum' tablosu ve veri kartı bağlantısı; README'nin geri kalanı değişmez) ve `_ek_Z1*` açık maddelerinin eşlenmesi. U-A6-4'teki 'kilit yok' önerisi Z1 planı §0'daki 'her iş yeni bir ek kilit üretir' genel kuralından beyanlı bir sapmadır; gerekçesi A6 çıktılarının veri değil [E] model sonucu olmasıdır ve karar kullanıcıya bağlıdır. Çelişkide Z1 planı ve dondurulmuş belgeler esastır.

## 1. Değişmez sınırlar

- **Test hijyeni (AGENTS kural 1):** A5 ve A6'da doğrulama, kalibrasyon ve test bölmelerinden yalnız mevcut raporlardaki sayımlar kullanılır. A6 koşusu yalnız eğitim bölmesini okur; doğrulama koşusu IEEE14'te M1-b kartına, IEEE39'da M-39'a kalır.
- **Kilitler (kural 2):** hiçbir kilit ya da `on_kayit/` dosyası değişmez. `_ek_G` ve `_ek_Z1*` açık maddeleri veri kartında eşlenir, kilitler olduğu gibi kalır.
- Her yazım adımından sonra (A5-2, A5-5, B3, B6, B7, B8, B9, B10 ve her commit) şunlar `$M1_PY -B` ile koşulur ve çıkış 0 olmalıdır: `verify_locks.py`, `generator/verify_locks39.py --require sb`, `generator/verify_lock_graph.py --require ieee14,ieee39`, `generator/verify_lock_z1.py --package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39,Z1b:ieee14,Z1b:ieee39,Z1d:ieee14,Z1d:ieee39`. Beklenen 6 yazıcı uyarısı DURUM 14 Kasım'daki gibidir. Sıfır dışı çıkış durma nedenidir.
- **Kapılar (kural 5):** her belge, kart, kod ve sonuç bağımsız gate'ten geçer. Üretici ile denetçi ayrı çalışandır; denetçi üreticinin gerekçesini okumaz.
- **Onay (kural 6):** TDS yoktur. Veri yayımı, DOI, lisans ilanı ve harici paylaşım kapsam dışıdır. Ortam kurulumu (torch/PyG) yapılmaz (A-Z9).
- **Bellek (kural 7):** aynı anda tek koşu; IEEE39'da S5 kuralı: BLAS = 1 ve ≤ 6 GB. Koşu eki ölçülen tepe belleği ve sınır aşımında durmayı yazar.
- `on_kayit/` altına yazım açık kullanıcı onayı ister (Z1 planı §3). Bu planda yalnız iki yazım vardır: taban kartı (B3: `plan_taslak/Z1D_TABAN_KARTI.md` → `on_kayit/Z1D_TABAN_KARTI.md`) ve koşu eki (B7: `plan_taslak/Z1D_TABAN_KOSU_EKI.md` → `on_kayit/Z1D_TABAN_KOSU_EKI.md`). İkisi de `xb` kipinde yazılır ve gate'ten geçen taslaktan yalnız Durum satırıyla ayrılır; SHA'ları DURUM'a yazılır.

## 2. A5: veri kartı ve manifest

### A5 çıktıları

1. `VERI_KARTI_IEEE14.md` ve `VERI_KARTI_IEEE39.md` (repo kökü; karar U-A5-1). Her biri Z1 planı §1 A5 listesini izler:
   - amaç ve kapsam; üretim süreci (ANDES, TDS, WLS);
   - alan sözlüğü (düz, graf, yerelleştirme, birleştirme tablosu);
   - bölmeler ve değerlendirme katmanları (Z1-a/Z1-b);
   - bilinen sınırlar (Z1 planı A5 listesindeki dokuz madde);
   - etiket güveni (L-val);
   - dağıtım durumu (IEEE14 statik v1 özel GitHub Release'i; IEEE39 verisi yalnız yerel);
   - etik ve lisans (karar U-A5-2);
   - SHA ve kilit listesi.
2. **Açık madde eşleme tablosu** (veri kartı eki). Her satır bir kilit açık maddesi, hedef bölüm ve durumdan oluşur.
   - Kapsam: `_ek_G` (IEEE14 15, IEEE39 16 madde) ve Z1 planı §1'deki eşleme.
     - §8a 1–5, 7–9, 11, 13 veri kartına gider.
     - 6 → A6 ortam kararı.
     - 10 → ayrı kod paketi (U-A5-3).
     - 12 → yayın sorusu (U-A5-4).
     - Gate notları (14–16) tek tek eşlenir.
   - Ek olarak `_ek_Z1a`, `_ek_Z1c`, `_ek_Z1b`, `_ek_Z1d` açık maddeleri "bilinen sınır" ya da "bilgi" olarak eşlenir. Hiçbir madde atlanmaz.
3. `DATA_MANIFEST.md` güncellemesi:
   - IEEE39 kaynak, graf ve Z1 klasörlerinin yeri (E: ve C: klonu), git dışı oldukları ve kilit adları;
   - IEEE14 Z1 küçük dosyalarının git'te, npz'lerin git dışında olduğu.
   - Yeni arşiv ya da yükleme yapılmaz.
4. `README.md` durum tablosu güncellemesi (yalnız olgusal satırlar; 3 Kasım tablosu eskidir).

### A5 adımları

| Adım | İş | Yapan | Kapı |
|---|---|---|---|
| A5-1 | Kaynak dökümü: her bölüm için kaynak dosya listesi (kilitler, raporlar, kartlar, DURUM satırları). Taslağa girecek her sayı için [S] yolu. | çalışan 1 (claude-worker) | — |
| A5-2 | İki veri kartı, eşleme tablosu, manifest ve README taslağı (`plan_taslak/` altında değil, doğrudan hedef dosyalar; commit edilmez) | çalışan 1 | — |
| A5-3 | Bağımsız olgu denetimi: her sayı, SHA ve kilit adı kaynağıyla karşılaştırılır; açık madde tablosunun kilitlerdeki maddelerle birebir kapsaması makineyle sınanır. Rapor `runs/z1d_a5_olgu/` (denetim betiği + JSON). | çalışan 2 (taslağı yazan değil; çalışan 1'in notlarını okumaz) | — |
| A5-4 | Belge gate'i: kapsam (Z1 A5 listesi, eşleme tam), kanıt etiketleri, test hijyeni (test için yalnız sayım), iddia sınırları, olgu denetiminin sonucu. | gate-reviewer | belge gate'i |
| A5-5 | Gate PASS → commit; DURUM. BLOCK "yalnız yürütme hatası" → bir düzeltme turu, delta gate. "Ölçüt/tanım" → kullanıcıya. | kök | — |

Notlar:
- Veri kartı sürümlü bir belgedir; `on_kayit/` altına dondurulmaz (U-A5-1). Sürüm satırı ve commit kimliği belgede tutulur.
- Veri kartı yeni bir ölçüm ya da istatistik üretmez; yalnız var olan kilitli rapor ve kartlardan alıntı yapar. Test ve kalibrasyon için yalnız sayım.
- Kitap bölümü ve iş paketleri ayrı kapsamdır; veri kartı onların tamamlandığını söylemez.

## 3. A6: taban skor çerçevesi

### A6 çıktıları

1. **Taban kartı** `plan_taslak/Z1D_TABAN_KARTI.md` → gate → `on_kayit/Z1D_TABAN_KARTI.md` (dondurma). İçerik (Z1 planı §1 A6):
   - **Görevler.**
     - (T1) FDIA varlığı tespiti. Hedef kayıttaki `c_A`'dır (Ek S-b tanımı: temiz ve D1/D2 0; C1, C2-F, C2-R, C2-V, C2o, C3 ve D3 1; `on_kayit/Z1C_TANIM_KARTI.md` §3 yapısal denetim). Bu, `on_kayit/M1_MODELLEME_5_9.md` §4.6 önerisiyle aynıdır. Satır kümesi Z1C kartı §2'dir (S-a `se_code = ok`; S-b `feasible = 1 ∧ se_code = ok`); bütün olay türleri ve N-1 noktaları dahildir (M1 §4.2). Satır kümesi dışındaki sayılar mevcut raporlardan alınır.
     - (T2) Yerelleştirme: Z1C kartı §3 `y_target` (A-Z3, ε = 1e-6), bara başına ikili. Kartta sabitlenir: yalnız `bus_label_defined = true` satırlar (C1 dışarıda); REF barası (`y_target`'ta hiç bulunmaz) modellenmez; temiz ve D1/D2 tüm-sıfır satırlarının ve boş `y_target`'lı saldırı kayıtlarının (Z1C §3 bulgusu) metriklere nasıl girdiği yazılır ve ayrı raporlanır.
     - Görev tanımları Z1C kartı §2–§3 ile M1 §4.2 ve §4.6'ya bağlanır; yeni tanım yapılmaz. A-M1-1 (DoS hedefi), A-M1-8 (çalışma noktası) ve A-M1-9 (N-1 kayıtları) açık kullanıcı kararlarıdır (`on_kayit/EK_M1a_KOSU_KARTI.md:44`); A6 önerilen biçimlerini [Ö] olarak kullanır ve M1-b kararlarını bağlamaz.
   - **Modeller.**
     - T1: J-χ² eşiği; en büyük |r_N|; yalnız `mask_avail` özellikli LR (kısa yol sınaması); lojistik regresyon; küçük MLP (sklearn).
     - T2: bara başına LR.
     - GCN kartta "ertelendi (A-Z9, G-A5)" olarak yazılır, kodlanmaz.
   - **Girdi alanları:** yalnız şema izin listesi: IEEE14 `feature_schema_1.3.0.json` `allow`, IEEE39 `feature_schema_ieee39_1.3.0.json` `allow_primary`. Türetilmiş özellikler yalnız izinli alanların fonksiyonudur; türetme kodu kartta listelenir (`on_kayit/M1_MODELLEME_5_9.md` §1.2). Şemanın `forbid` listesindeki hiçbir alan (meta, kâhin, etiket; ör. `record_id`, `group_id`, `split`, `attack_family`, `feasible`, `stealth_pass`, `target_magnitude`, `seed_key`, `c_A`, `mask_true`) girdi olamaz. Birleştirme tablosunun hiçbir sütunu girdi değildir; tablo yalnız kayıt–etiket eşlemesinde anahtar olarak kullanılabilir (`on_kayit/Z1D_BIRLESTIRME_KARTI.md` §6 `schema.json` notu (i): `record_id`'nin dördüncü parçası `attack_family`'dir ve c_A'yı belirler). `topology_id` şemada izinlidir; A6'daki kullanımı (girdi ve/veya çıkarma ablation'ı) kartta sabitlenir ve [Ö, A-M1-9 açık] diye etiketlenir. `attack_family`, `stealth_pass` ve Z1-b katman alanları yalnız raporlama katmanlaması için okunur (M1 §1.2 istisnası).
   - **Değerlendirme:** yalnız eğitim bölmesi; `group_id` ile GroupKFold (k = 5, U-A6-2); sabit tohumlar.
     - Arama bütçesi: kartta sabit küçük ızgara; iç kat yalnız dış katın eğitim gruplarında.
     - Eşik kuralı: temiz kat dışı yanlış alarm %5 çalışma noktası (M1 H7a ile aynı).
     - Metrikler:
       - T1: AUC, PR-AUC, FPR %5'te yakalama; ayrıca `stealth_pass`, aile ve Z1-b katman kırılımları (yalnız eğitim).
       - T2: bara başına AUC, kayıt düzeyinde top-k isabet ve Jaccard.
     - Belirsizlik: grup bootstrap (kartta sayı sabit).
   - **Kanıt etiketi:** bütün sonuçlar [E].
     - A6 sonuçları dondurulmuş hiçbir tanımı, eşiği ya da etiketi (M1 §4, Z1C §3 ve ε, şema, bölmeler) değiştirmez. A6 kartının ızgarası, eşik kuralı ve satır kümesi koşudan sonra değiştirilmez (kural 5). A6 bir kısa yol ya da tanım sorunu gösterirse bu bulgu olarak kullanıcıya gider. M1-b, M2-c ve M-39 kartları ile A-M1-1/-8/-9 kararları A6'dan sonra verilirse 'A6 eğitim keşfinden sonra' diye beyan edilir.
     - Test skoru yalnız ön kayda kol olarak giren tabanlar için tek açılışta raporlanır.
   - **Ortam:** `E:/1001 projesi 2026/ip2_faz0_sse_fdia_dos/.venv-m1` [S]: Python 3.12.10, numpy 2.3.5, scikit-learn 1.7.2, scipy 1.17.0 (`requirements-m1.txt`). Kurulum yok.
   - **Erişim rolleri ve veri kaynağı:** koşu ve kod sınaması yalnız eğitim grubu dosyalarını açar (S-a/S-b `records_g<N>.npz`, `labels_loc_<sa|sb>_g<N>.npz`). N, `constants.json` `group_splits`'te (`structural-check` rolü) eğitim olan gruplardır; liste kodda bu dosyadan türetilir, elle verilmez. Bütün bölmeleri içeren dosyalar (`features_primary.npz`, `join_table.npz`, `labels.json`, `points.json`) açılmaz. Zorunluysa yalnız `structural-check` rolüyle `.files`, npy başlığı ya da izinli kimlik sütunu okunur ve test/kalibrasyon göstergeleri izlenmez (`Z1D_BIRLESTIRME_KARTI.md` §6 notu (iii)). Kayıt dosyalarından yalnız izinli girdi alanları, hedef alanları (`c_A`, `y_target`, `bus_label_defined`) ve raporlama katmanı alanları okunur. Her açılış `access_log.jsonl`'a yol, SHA, rol, bölme ve okunan alan listesiyle yazılır. Denetçi doğrulama, kalibrasyon ve test dosyalarını hiç açmaz; yalnız sayımları raporlardan alır. Kod sınaması, çalışanların (B4, B5) geliştirme koşuları ve öz-sınamalar yalnız sentetik veri ve adı verilen eğitim gruplarıyla yapılır. Grup argümanı verilmezse kod hata verir. Karma dosyalar belleğe alınmaz (A4 hijyen olayları 1–2, DURUM 14 Kasım; `_ek_Z1d` açık madde 7). İhlal U-0 durma nedenidir.
   - **Kartta ayrıca sabitlenecekler** (ML sözleşmesi §1, §3, §6; M1 §1.5): araştırma sorusu; hipotez ve kabul eşiği olmadığı (betimsel [E]) beyanı ve kapsam dışı iddialar; birincil/ikincil metrik ayrımı; iç kat seçim ölçütü (tek metrik) ve eşitlik bozma kuralı; öğrenilmiş kollar için eşit arama bütçesi; iç katların da `group_id` ile GroupKFold olduğu, `shuffle` ayarı, grup→kat ataması ve tohumlar (öneri M1 §1.4: 20261110…20261114); ön işlemenin (ölçekleme; eksik kanal kuralı `z_i := h_i(x̂)`, `r_i = r_N,i := 0`) yalnız ilgili eğitim katlarında uydurulması (bütün eğitim bölmesinden kurulmuş istatistikler, ör. `norm_train.json`, kat içinde kullanılmaz); x̂ kaynağı (kayıttaki ham x̂ ya da S8 §2 kanonik biçimi; IEEE39 2π/işaret notu, `_ek_G` madde 4 ve 15); sınıf ağırlığı kuralı (bütün kollarda aynı); %5 eşiğinin kat başına mı birleşik kat dışı skorlardan mı alındığı; T2 karar kuralı (Jaccard eşiği; top-k için sabit k; k gerçek hedef sayısından alınırsa 'kâhin-k' diye etiketlenir); grup bootstrap tekrar sayısı. Koşu ekinde: kod ve veri SHA'ları, donanım, BLAS = 1, bellek ≤ 6 GB, kod sınamasında ölçülen süreden türetilen zaman bütçesi, çıktı kökü, durdurma tablosu ve sorumlu.
2. **Kod:** `generator/baseline_z1.py` (üretici: özellik yükleme, katlar, modeller, kat dışı tahminler, metrikler) ve `generator/audit_baseline_z1.py` (bağımsız denetçi).
   - Denetçi metrikleri kaydedilmiş kat dışı tahminlerden yeniden hesaplar.
   - Denetçi kat–grup ayrıklığını, yalnız eğitim erişimini, girdi alanlarının izin listesine uygunluğunu ve tohumları sınar.
3. **Koşu:** `runs/ieee14_baseline_v1/`, `runs/ieee39_baseline_v1/`; klasör varsa üretici durur. Yeniden koşu `_v2` adı ister ve U-0 dışındadır. Kod sınaması `runs/baseline_codetest_<kod sha8>/`. B6'dan önce `.gitignore`'a `runs/baseline_codetest_*/` ve `runs/*_baseline_v1*/*.npz`, `.git/info/exclude`'a `runs/ieee39_baseline_v1*/` eklenir ve `git -c safe.directory='*' check-ignore -v` ile doğrulanır (E:'de önek olmadan git çıkış 128 verir; Z1-b ek gate'i B-3). IEEE39 klasörü git dışında kalır.
4. **Kilit:** yeni kilit aracı yazılmaz (U-A6-4). Sonuç gate'i PASS olunca bütün çıktı SHA'ları DURUM'a yazılır. IEEE14'te yalnız JSON/JSONL/MD dosyaları (manifest, report, access_log, audit, audit_access_log) commit edilir; npz dosyaları git dışıdır.

### A6 adımları

| Adım | İş | Yapan | Kapı |
|---|---|---|---|
| B1 | Taban kartı taslağı | kök (tanım işi; Z1 planı ve M1 belgesine bağlı) | — |
| B2 | Kart gate'i | gate-reviewer | kart gate'i |
| B3 | Kartın `on_kayit/` altına dondurulması (yalnız Durum satırı değişir, `xb`) | kök | kullanıcı onayı (U-0 kapsamında) |
| B4 | Üretici kod | çalışan 1 | — |
| B5 | Bağımsız denetçi kod (kartı okur, üreticiyi okumaz) ve öz-sınaması | çalışan 2 | — |
| B6 | Kod sınaması (sentetik + küçük eğitim alt kümesi) ve kod gate'i | kök koşar; gate-reviewer | kod gate'i |
| B7 | Koşu eki (komutlar, sabitler, durdurma tablosu) → ek gate'i → dondurma | kök; gate-reviewer | ek gate'i, U-0 |
| B8 | IEEE14 koşusu; denetçi; sonuç gate'i | kök; gate-reviewer | sonuç gate'i |
| B9 | IEEE39 koşusu (BLAS = 1); denetçi; sonuç gate'i | kök; gate-reviewer | sonuç gate'i |
| B10 | DURUM; IEEE14 küçük dosyaların commit'i; kullanıcıya özet ([E], yalnız eğitim) | kök | — |

**Sıra:** A5 (A5-1…A5-5) → A6 (B1…B10).
- B1, A5-3 ile paralel yazılabilir; yalnız belge işidir.
- Koşular (B8, B9) A5 kapandıktan sonra yapılır.

**Süre [Ö]:**
- A5: yarım gün.
- A6: kart ve kod 1 gün; koşular sistem başına dakikalar ile yaklaşık 1 saat arası (MLP ızgarası belirler).

## 4. Kullanıcı kararları (yürütmeden önce)

| # | Karar | Öneri [Ö] |
|---|---|---|
| U-0 | **Koşullu ön onay** (sırayla yürütme isteği için) | Kullanıcının bu satırı açıkça onaylaması gerekir; 'sırayla çalıştır' tek başına U-0 onayı değildir. Kapsam: (a) R-6'daki iki dosyanın dondurulması; (b) U-A6-1'de 'koşu' seçilirse koşu ekindeki komutlarla sistem başına tek deneme (IEEE39 yalnız IEEE14 sonuç gate'i PASS'ten sonra); (c) A5 belgelerinin, kartların, kodun, IEEE14 küçük dosyalarının ve DURUM'un yerel commit'leri. Koşul: ilgili gate'in PASS'i. Koşullu PASS'te yalnız gate'in R-x metinleri aynen uygulanır ve fark DURUM'a yazılır. Kapsam dışı (ayrı onay gerekir): push; veri yayımı, DOI ve lisans; torch/PyG kurulumu; herhangi bir kilit yazımı (`_ek_Z1e` dahil); `_ek_G` madde 10 kod paketi; `_v2` ya da değiştirilmiş komutla yeniden koşu; dondurulmuş herhangi bir belgenin değişmesi. **Durma (kullanıcıya gidilir, sonraki adıma geçilmez):** (1) herhangi bir gate'te 'ölçüt/tanım' bulgusu ya da yorum gerektiren bir R-x; (2) 'yalnız yürütme hatası' BLOCK'unda tek düzeltme turu ve delta gate'ten sonra yeniden BLOCK; (3) bir adımın herhangi bir nedenle yeniden denenmesi gerekmesi (betik düzeltmesi dahil); (4) `access_log`'da izinli rol dışında eğitim dışı bölme erişimi ya da çalışanların hijyen ihlali; (5) R-4 doğrulayıcılarından birinin sıfır dışı çıkışı ya da denetçinin FAIL'i; (6) sarmalayıcı hatası ya da koşu ekinin durdurma tablosundaki herhangi bir durum (zaman/bellek bütçesi aşımı dahil); (7) plandan herhangi bir sapma. Her adımın sonucu DURUM'a yazılır. |
| U-A5-1 | Veri kartının yeri, dili, dondurma | Kökte iki dosya, Türkçe; `on_kayit/`'a dondurulmaz, sürümlü commit. İngilizce sürüm yayın kararına kalır. |
| U-A5-2 | Etik ve lisans bölümü | "Lisans seçilmedi [A]; yayın kararıyla birlikte verilir." Üçüncü taraf kaynak belgeler (`kaynaklar/`) yeniden dağıtılmaz notu. |
| U-A5-3 | `_ek_G` madde 10 (`verify_lock_graph.py` boş decisions → hata) | Ertelenir; A6'dan sonra ayrı küçük kod paketi ve gate. DURUM'a yazılır. |
| U-A5-4 | `_ek_G` madde 12 (veri yayımı) | Kapsam dışı kalır; veri kartı yalnız "yayın için gerekenler" kontrol listesini içerir. |
| U-A6-1 | A6 kapsamı | Kart, kod ve yalnız eğitim kat dışı koşu, iki sistem. Alternatif: yalnız kart ve kod, koşu M1-b'ye. |
| U-A6-2 | Değerlendirme | GroupKFold k = 5 (`group_id`), FPR %5 çalışma noktası, grup bootstrap; ızgara kartta sabit. |
| U-A6-3 | GCN ve torch | Ertelenir (A-Z9); torch kurulmaz; `_ek_G` madde 6 açık kalır. |
| U-A6-4 | Taban sonuç kilidi | Yeni kilit aracı yok; SHA'lar DURUM'a, IEEE14 küçük dosyalar git'e. Alternatif: `_ek_Z1e` kilidi (ayrı yazıcı ve doğrulayıcı, ≈ yarım gün ek). |

## 5. Kanıt sınırı

- Bu bir plan taslağıdır; süreler ve yöntem önerileri [Ö].
- A6 sonuçları yalnız eğitim bölmesinde kat dışıdır ve [E]'dir. Hiçbir doğrulama ya da test iddiası taşımaz; M1-a/M1-b ya da M2 sonuçlarının yerine geçmez.
- Veri kartı mevcut kilitli kanıtı özetler; yeni bulgu üretmez.
