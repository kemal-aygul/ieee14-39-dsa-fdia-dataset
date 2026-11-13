# Z1-b tanım kartı: değerlendirme katmanları (IEEE14, IEEE39)

**Durum:** dondurulmuş, 13 Kasım 2026. Kart gate'i (Opus) tur 1 BLOCK (B1–B7; B1/B3 ölçüt/tanım, kullanıcı kararı U1–U5 "Hepsi öneriyle uygun"), tur 2 koşullu PASS (R2-1…R2-4 aynen uygulandı). Gate'li taslak `plan_taslak/Z1B_TANIM_KARTI.md` v2.1, SHA `2559a7acd09233277c35b14dc4d1f220ffa11aa4ed58e093cd80a4d426991df5`; bu dosya taslaktan yalnız bu durum satırıyla ayrılır.

Bu kart, katman tanımlarını ve kesim noktalarını kimlik listesi üretilmeden önce sabitler. Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Dayanak, onay ve kapsam

- **Plan:** `plan_taslak/ZENGINLESTIRME_PLANI_Z1.md` v0.2.1 (`bb7017af…`), §1 Z1-b.
  - A-Z2: alt kümeler IEEE14'te M2-c ön kaydına, IEEE39'da M-39 ön kaydına girer.
  - A-Z5: Z1-b, Z1-a'dan ve Z1-c'den sonra gelir ve yerelleştirme görevinin alt kümelerini de tanımlar. Z1-a'nın test sayımları Z1-b'nin tanımlarını belirlemez.
  - A-Z7: bu çalışmada "katman" adı kullanılır, "OOD" denmez. Sistem başına en çok bir dışarıda bırakma kolu olur; bu kolun seçimi M2-c ya da M-39 içinde yapılır.
- **Kullanıcı kararları [K]:**
  - 12 Kasım 2026: A-Z1…A-Z10 için "Hepsi öneriyle uygun".
  - 13 Kasım 2026: "Evet, Z1-b'ye başla".
  - 13 Kasım 2026, v1 gate'inin U1–U5 kararları için "Hepsi öneriyle uygun":
    - U1 (b): K4 kesim noktaları, K4 ailelerinin bütün eğitim tasarım çekilişlerinden havuzlanarak hesaplanır.
    - U2: K5 plan alan listesine eklenir.
    - U3: tabloya dört bölme (train, val, cal, test) girer.
    - U4 (B): kimlik tablosu `runs/` altında npz olur; `on_kayit/` altına küçük bir özet yazılır; ayrı bir `_ek_Z1b` kilidi yazılır.
    - U5: olay tipi K6 olarak eklenir.
- **Kapsam:**
  - TDS yoktur.
  - Yeni kayıt üretilmez.
  - Kilitli hiçbir dosya değişmez (AGENTS kural 2).
  - Veri yayımı ve harici paylaşım yetkilendirilmez (kural 6).
- **Bağlayıcılık:**
  - Bu kart yalnız tanımları ve kimlik listelerini üretir.
  - Bunların bir ön kayıtta kullanılması ayrıca gate'lenen bir maddedir: IEEE14'te M2-c, IEEE39'da M-39. Bu kart hiçbir metrik ya da sonuç üretmez.
  - Ön kayda girmeyen alt küme sonuçları keşif [E] sayılır.
  - Doğrulama bölmesindeki alt kümeler, M1-a açısından seçim sonrasıdır ve öyle etiketlenir.
- **Test açılışı değildir:** test kayıtlarından yalnız tasarım alanları, kimlikler ve yapısal alanlar (`feasible`, `se_code`) okunur. Bu okuma M2-c ya da M-39'daki tek test açılışının yerine geçmez.
- **Kaynak ayrımı:** bu kartın tanımları plan §1 Z1-b'den alınmıştır; Z1-a ve Z1-c'nin test ve kalibrasyon sayımları hiçbir tanımda, kesim noktasında ya da aday listesinde kullanılmamıştır (A-Z5).

## 2. Katmanlar: dağılım içi dilimler

Mevcut bölme bant, topoloji, aile ve büyüklük bakımından zaten katmanlıdır [S, plan §1 Z1-b]. Bu yüzden aşağıdaki dilimlerin hiçbiri dağılım dışı değildir. Her katman yalnız üretim girdileriyle ya da tasarım alanlarıyla tanımlanır; ölçülen ya da kestirilen hiçbir değer (z, x̂, c, a, J, etiket) kullanılmaz.

| # | Katman | Alan ve kaynak | Değerler | Kapsadığı kayıtlar |
|---|---|---|---|---|
| K1 | Yük bandı | `group_band` (`constants.json`) | 0, 1, 2 | bütün kayıtlar |
| K2 | Topoloji | `topology_id` | `base`; `n1` (herhangi bir dal; tam değer ayrı sütunda) | bütün kayıtlar. DSA tarafında N-1 noktaları zaten kapsam dışıdır (G = 0), bu yüzden K2 yalnız FDIA/DoS görevleri için anlamlıdır. |
| K3 | Kayıt ailesi | `attack_family` | clean (S-a), C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3 | bütün kayıtlar |
| K4 | Saldırı büyüklüğü | `target_magnitude` (tasarım çekilişi, ‖a/σ‖ hedefi) | düşük / orta / yüksek; kesim noktaları §3'te | C2-F, C2-R, C2-V, C2o, C3, D3. C1, D1, D2 ve clean kayıtlarında tanımsızdır. |
| K5 | DoS düzeyi | `dos_rate` (D1), `len(json.loads(rtu_lost))` (D2) | D1: p ∈ {0,05; 0,10; 0,20; 0,30}; D2: k ∈ {1, 2} (IEEE14), {2, 4} (IEEE39, `constants.json` `D2_K`) | D1, D2. D3'te (p = 0,10 sabit) ve diğer satırlarda tanımsız |
| K6 | Olay tipi | `points.json` `event_type`; kayıt `op_id` ile eşlenir | none, drift, loadstep, n1 | bütün kayıtlar (S-b kaydı ebeveyn S-a kaydının `op_id`'sini taşır) |

**K5 plan eki [K, 13 Kasım 2026, U2].**
- Plan §1 Z1-b tanım kuralının alan listesi (`group_band`, `topology_id`, `attack_family`, `target_magnitude`, `event_type`) `dos_rate` ve `rtu_lost`'u içermez.
- K5 bu listeye eklenen iki tasarım alanıdır. İkisi de kayıt başına çekiliştir; ölçüm ya da sonuç değildir (Ek S-b §5, A9-K1, A9-K2; IEEE39 A39-2).
- Kullanıcı bu eki kabul etmiştir.

**K6 [K, 13 Kasım 2026, U5].**
- K6 plan alan listesindeki `event_type`'tır.
- **Kaynak** (sistem başına iki dosya: ana koşu ve ek koşu):
  - IEEE14: `runs/full_v1/points.json`, `runs/full_v1_ext_1342feda/points.json`;
  - IEEE39: `runs/ieee39_full_v1/points.json`, `runs/ieee39_full_v1_ext_297bb456/points.json`.
- **SHA bağı:** her dosyanın SHA'sı S-a manifest'indeki `points_sha_main` / `points_sha_ext` ile ve ana kilitteki (`on_kayit/analiz_kumesi_kilidi_ieee14.json`, `on_kayit/analiz_kumesi_kilidi_ieee39.json`) aynı göreli yolun değeriyle eşleşir. S-a manifest'inin SHA'sı Sa ek kilidindedir.
- **Eşleme:** kaydın `op_id`'si iki dosyanın birleşiminde aranır. S-b kaydı ebeveyn S-a kaydının `op_id`'sini taşır.
- Ön koşul: `event_type = n1` ⇔ kaydın `topology_id ≠ base`.
- **Okuma kipi:** dosya tümüyle ayrıştırılır; ayrıştırma sırasında her öğeden yalnız `op_id` ve `event_type` tutulur (`on_kayit/Z1A_KOSU_KARTI.md` "Okunmaz" tanımı; `object_hook` emsali `generator/audit_leakage.py:130-135`). Diğer bütün alanlar (ör. `th`, `V`, `pg`, `qg`, `slack_p`, `slack_q`, `h_true`, `G`, `u`, `vmin`, `vmax`, `flat_*`) tutulmaz, kullanılmaz ve yazılmaz. Bu, plan §1 Z1-a alan izin listesine ve §1 Z1-b tanım kuralına uyar.
- **Rol:** `points.json` üreticide `structural-check`, denetçide `count` rolüyle açılır; `access_log.jsonl`'a bölme başına bir satır yazılır.

**Yerelleştirme görevi (A-Z5; Z1-c tanım kartı §3 aile kuralı).**
- Bara düzeyi satırlar Z1-c §3'te `bus_label_defined = true` olanlardır:
  - C2-F, C2-R, C2-V, C2o, C3 ve D3 (saldırı kısmı);
  - sıfır etiketli bütün temiz (S-a), D1 ve D2 satırları.
- C1 bara düzeyinde yer almaz. Bu bilgi K3'ten aile kuralıyla türetilir; etiket dosyası okunmaz.
- Kanal düzeyi (`y_channel`) satırlar satır kümesinin tamamıdır; C1 dahil.
- Alt kümeler bu satırlar üzerinde K1 × K2 × K3 kesişimleriyle tanımlanır. K4 yalnız saldırı ailelerinde, K5 yalnız D1/D2'de, K6 ise her satırda ek dilimdir. D1/D2 ayrı katmandır (Z1-c §3).
- Etiketten türetilen alt kümeler (örneğin boş `y_target`) bu kartın kapsamı dışındadır. Bunlar sonuç alanıdır ve tasarım alanı değildir; ön kayıtta ayrıca ele alınır.

**Kesişimler.**
- Bu kart kesişimleri önceden sabitlemez.
- Ön kayıt, kimlik tablosu üzerinde K1…K6 alanlarının kesişimlerini kendi içinde tanımlar.

## 3. K4 kesim noktaları

- **Kaynak:**
  - Eğitim bölmesindeki (`split = train`) S-b kayıtlarından `attack_family` ∈ {C2-F, C2-R, C2-V, C2o, C3, D3} olan ve `target_magnitude` değeri sonlu olanların hepsi kaynağa girer; `feasible` ve `se_code`'a bakılmaz.
  - Hedef büyüklük her kayıtta, uygulanabilirlik denemelerinden önce bir kez çekilir. Çekiliş bütün bölmeler için aynı test dışı havuzdan yapılır (`static_core.py:468`, `static_core39.py:576`; havuz n = 2.040, `manifest.json` `magnitude_pool_n`; Ek S-b §3.1, S-K3).
  - Değeri tanımsız kalan uygulanamaz kayıtlar (`parent_se_not_ok`, `rtu_no_target`) kaynağa girmez.
  - Sistem başına bütün K4 aileleri birlikte havuzlanır; aile başına kesim noktası yoktur.
- **Kesim noktaları (tersiller):** `q1, q2 = numpy.quantile(x, [1/3, 2/3], method='linear')`, x float64. n, q1, q2 (`float.hex`) ve numpy sürümü `report.json`'a yazılır.
- **Atama:** `mag_bin = int(numpy.searchsorted(numpy.array([q1, q2]), m, side='left'))`.
  - Dilimler: 0 = düşük (m ≤ q1), 1 = orta (q1 < m ≤ q2), 2 = yüksek (m > q2).
  - Havuz ayrık olduğundan kesim noktasına tam eşit kayıtlar vardır; eşitlik alt dilime gider.
  - K4 tanımsızsa −1.
- **Zamanlama:** kesim noktaları üretici betik tarafından yalnız eğitim dosyalarından (`stat` rolü) hesaplanır ve çıktıya yazılır. Hiçbir doğrulama, kalibrasyon ya da test değeri kesim noktası hesabına girmez.
- **Erişim kuralı:** doğrulama, kalibrasyon ve test kayıtlarının `target_magnitude` değeri yalnız kaydın dilimini atamak için okunur.
  - Değerin kendisi çıktıya yazılmaz.
  - Bu değerlerden dağılım istatistiği hesaplanmaz ve raporlanmaz.
- **Gerekçe [Ö]:**
  - Havuz bölmeden bağımsızdır ve kaynak küme, uygulanabilirlik süzgecinden önceki tasarım çekilişidir. Bu yüzden dilim sınırları her ailede aynı tasarım büyüklüğünü gösterir.
  - Süzgecin büyüklüğe bağlı etkisi (ör. C3'te yüksek dilim payının düşmesi) aile × dilim sayımlarında görünür ve bulgu olarak raporlanır.
- **Gate ölçümü [S, kart gate'i tur 1 ve tur 2, yalnız eğitim, numpy 2.3.5]:** bu kuralla her iki sistemde n = 51.840'tır. IEEE14: q1 = 2,5809 (`0x1.4a5befe2e66a6p+1`), q2 = 9,0110 (`0x1.205a764bb7c51p+3`). IEEE39: q1 = 25,9579 (`0x1.9f5395b12387bp+4`), q2 = 56,2122 (`0x1.c1b28b8ab958ap+5`).
  - Üretici ve denetçi kesim noktalarını kendi kodlarıyla hesaplar; bu değerleri koda gömmez. Denetçi kendi değerlerinin üreticininkilerle bit eşitliğini sınar (§6).
  - Sonuç gate'i üreticinin n, q1 ve q2 değerlerini bu satırla karşılaştırır. Fark kod ya da kaynak kusuru belirtisidir (§8). Bu değerler tanımı değiştirmez.

## 4. Dışarıda bırakma protokolleri (gerçek dağılım dışı; aday listesi)

Bunlar veri değil, model protokolüdür ve yeni eğitim gerektirir. Bu kart yalnız adayları tanımlar. A-Z7 gereği sistem başına en çok bir kol M2-c ya da M-39 içinde seçilir; seçilen kolun güç notu ön kayda yazılır.

| # | Protokol | Eğitimden çıkarılan | Testte değerlendirilen |
|---|---|---|---|
| L1 | Bant dışarıda bırakma | seçilen bandın bütün eğitim kayıtları | o bandın bütün test kayıtları (bütün aileler, negatifler dahil) |
| L2 | Aile dışarıda bırakma | seçilen ailenin eğitim kayıtları | o ailenin test kayıtları ve negatif sınıf test kayıtları; negatif kümenin tam tanımı ön kayıttadır |
| L3 | Dal dışarıda bırakma | seçilen N-1 dallarının (`topology_id`) eğitim kayıtları | o dalların bütün test kayıtları |

- Adaylar şablondur; hangi bant, aile ya da dalın seçileceği bu kartta belirlenmez (A-Z7).
- Aday sayımları §5b'den okunur.
- ML sözleşmesi madde 3: her kol yalnız eğitimden çıkarılan değere göre dağılım dışıdır.
- Adaylar plan §1 Z1-b'den alınmıştır. Hiçbir test sonucu ya da Z1-a/Z1-c test sayımı kullanılmamıştır.

## 5. Çıktı

**Koşu klasörü** (plan §0): `runs/ieee14_strata_v1/` ve `runs/ieee39_strata_v1/`. Klasör varsa üretici yazmadan durur. İçerik:
- `strata_ids.npz` (§5a);
- `report.json`: kart SHA'sı, §3 kesim noktaları, kilitlerle eşleşen kaynak SHA'ları ve §5b sayımları;
- `manifest.json`: kod, girdi ve çıktı SHA'ları;
- `access_log.jsonl`;
- bağımsız yeniden sayımın `audit.json` ve `audit_access_log.jsonl` dosyaları.

**Dondurulmuş özet.**
- Sonuç gate'i PASS ve kullanıcı onayından sonra `on_kayit/DEGERLENDIRME_KATMANLARI_ieee14.json` ve `on_kayit/DEGERLENDIRME_KATMANLARI_ieee39_88d748d4.json` `x` kipinde yazılır.
- Özetin içeriği: tanımlar, kart ve koşu eki SHA'ları, kesim noktaları, §5b sayımları ve koşu klasöründeki her dosyanın SHA'sı.
- Kimlik tablosu koşu klasöründe kalır ve SHA ile bağlanır.

**Bölmeler.**
- Tablo dört bölmeyi de içerir.
- Eğitim satırları, L1–L3 adaylarında eğitimden çıkarılacak kümeleri belirler.
- Kalibrasyon satırları, ön kayıttaki katman başına kalibrasyon ya da eşik kullanımını kimlikle bağlar. Kalibrasyonun nasıl kullanılacağı ön kayda bırakılır.
- Bütün bölmelerde tabloya yalnız kimlik ve dilim değerleri yazılır.

**Satır kümesi.** Değerlendirmede kullanılan satırlarla aynıdır (graf eki G-A4 / `features_primary`; Z1-c tanım kartı):
- S-a'da `se_code = ok`;
- S-b'de `feasible = 1 ∧ se_code = ok`.

### 5a. Kimlik tablosu (`strata_ids.npz`, `np.savez_compressed`, `allow_pickle=False`)

| Sütun | dtype | Değer |
|---|---|---|
| `record_id` | `<U` | kaynak kayıttaki değer |
| `stage` | `<U2` | `sa`/`sb`; `record_id` öneki `a:`/`b:` ile eşleşmeli |
| `split` | `<U5` | kayıttaki değer; `constants.json` `group_splits[str(group_id)]` ile eşit |
| `group_id` | int64 | |
| `band` (K1) | int64 | `group_band[str(group_id)]` ∈ {0, 1, 2} |
| `topo` (K2) | `<U4` | `base`/`n1` |
| `topology_id` | `<U` | tam değer (`base` ya da `n1:`+`LINE_IDX` öğesi); L3 için |
| `family` (K3) | `<U5` | clean, C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3 |
| `mag_bin` (K4) | int8 | 0/1/2; tanımsızsa −1 |
| `dos_p` (K5, D1) | float64 | D1'de `dos_rate`; diğerlerinde NaN |
| `rtu_k` (K5, D2) | int8 | D2'de `len(json.loads(rtu_lost))`; diğerlerinde −1 |
| `event` (K6) | `<U8` | none, drift, loadstep, n1 |
| `bus_label_defined` | bool | K3'ten Z1-c §3 aile kuralıyla türetilir (C1 için false, diğerleri true) |

**Sıra:**
- Önce `sa`, sonra `sb` gelir; `group_id` artan sıradadır; grup içinde kaynak dosyadaki sıra korunur (satır kümesi süzgecinden sonra).
- Bu sıra, `graph_records_<sa|sb>_g<N>.npz` ve Z1-c `labels_loc_<sa|sb>_g<N>.npz` dosyalarındaki `record_id` sırasıyla bit düzeyinde aynı olmalıdır.
- Üretici graf dosyalarından yalnız `record_id`'yi `structural-check` rolüyle okur. Bu dosyaların SHA'ları `_ek_G` kilidiyle eşleşmelidir.

### 5b. Sayımlar

- Her bölme × aşama için (K1, topo, K3, K4, K5, K6) ortak sayım tablosu. Yalnız sıfır olmayan hücreler yazılır.
- L3 adayları için `topology_id` × K3 × bölme sayımı.
- Test ve kalibrasyon için sayım dışında değer yoktur.

## 6. Test hijyeni ve erişim

- **Okunan alanlar:** kayıtlardan yalnız aşağıdaki aşama başına okuma listesindeki alanlar okunur. `points.json`'dan yalnız `op_id` ve `event_type` kullanılır (§2 K6). Her okuma `access_log.jsonl`'a yazılır. Ölçüm alanı açılmaz.
- **Yasak:** `points.json`'daki durum alanları ve kayıtlardaki z, x̂, c, a, J okunmaz.
- **İstatistik:**
  - Test ve kalibrasyon için sayım ve geçti/kaldı dışında hiçbir değer üretilmez.
  - Yalnız eğitim bölmesinde K4 tersilleri hesaplanır.
- **Kilit doğrulaması:** kaynak dosyaların SHA'ları Sa/Sb, G ve Z1c ek kilitleriyle, `points.json` dosyalarınınkiler §2 K6'daki bağla eşleşmezse betik hiçbir şey yazmadan durur. `constants.json` S-b koşu klasöründen okunur; SHA'sı Sb ek kilidindedir (IEEE14 `runs/static_b_0411896d/`, IEEE39 `runs/ieee39_static_b_88d748d4/`).

**Aşama başına okuma listesi:**
- **S-a:** `record_id`, `op_id`, `split`, `group_id`, `topology_id`, `attack_family`, `se_code`.
  - S-a dosyalarında `feasible`, `target_magnitude`, `dos_rate` ve `rtu_lost` yoktur.
  - K3 = `clean` okunur ve sınanır.
  - K4 = −1 ve K5 = NaN/−1 yapı gereğidir.
- **S-b:** S-a listesindeki alanlar ve ek olarak `feasible`, `target_magnitude`, `dos_rate`, `rtu_lost`.
- **Roller:**
  - test ve kalibrasyon: üreticide `structural-check`, denetçide `count`;
  - eğitim: §3 için `stat`.
  - doğrulama: üreticide ve denetçide `structural-check`.

**Ön koşullar.** İhlal veri kusurudur: hiçbir şey yazılmadan durulur, kullanıcıya gidilir, kilitler değişmez.
- Satır sayıları [S, G2/G3; Z1-c §2]:

  | Sistem | S-a | S-b |
  |---|---|---|
  | IEEE14 | 14.400 | 115.262 |
  | IEEE39 | 14.400 | 116.800 |

- S-a'da `attack_family = clean`.
- Satır kümesinde `target_magnitude` K4 ailelerinde sonlu ve > 0, C1/D1/D2'de NaN.
- `dos_rate` D1'de {0.05, 0.10, 0.20, 0.30} kümesinde (tam eşitlik), D3'te 0.10, diğerlerinde NaN.
- `rtu_lost`:
  - D2'de yinelenmesiz bir tam sayı listesi; değerler {0, …, NB−1} içinde; uzunluk IEEE14'te {1, 2}, IEEE39'da `D2_K`.
  - Diğer ailelerde `'[]'`.
- `topology_id` biçimi §5a'daki gibi.
- S-a ve S-b, `constants.json` `group_splits` ve `group_band` ile eşit.
- Her kaydın `op_id`'si, sistemin iki `points.json` dosyasının birleşiminde tam olarak bir kez bulunur. Birleşimde `op_id` yinelenmez ve öğe sayısı 3.600'dür (S-a manifest'i: IEEE14 `n_points`, IEEE39 `layout.n_points`).
- `event_type` ∈ {none, drift, loadstep, n1} ve `event_type = n1` ⇔ `topology_id ≠ base`.

**Bağımsız yeniden sayım** (worker 2, üreticiyi okumadan):
- Kesim noktalarını eğitimden kendi koduyla hesaplar (float64 bit eşitliği).
- Bütün bölmelerde dilimleri kendi koduyla atar ve tabloyla satır satır karşılaştırır.
- Ön koşulları ve §5b sayımlarını yeniden hesaplar.
- Test ve kalibrasyon için yalnız eşitlik sonucu ve sayım yazar.

Z1-b sonucu = üretici çıkış 0 ve denetçi PASS. Uyuşmazlık kod kusurudur: `_v2` klasörü açılır; kilit araçları `_v2`'yi kabul edecek biçimde gate'li olarak güncellenir.

## 7. Kapılar, kilit ve git

**Sıra** (plan §3; Z1-c emsali):
1. bu kartın gate'i; PASS'ten sonra `on_kayit/Z1B_TANIM_KARTI.md` olarak dondurma;
2. üretici (worker 1) ve bağımsız yeniden sayım (worker 2, üreticiyi okumadan); kod sınaması ve öz-sınama yalnız eğitim grupları ve sentetik veriyle;
3. kod gate'i;
4. kilit araçlarının Z1b paketi (`write_lock_z1.py`, `verify_lock_z1.py`; ayrı yazıcı, yazıcıyı okumayan doğrulayıcı) ve gate'i;
5. koşu eki `Z1B_KOSU_EKI` (kod SHA'ları, komutlar, çıkış kodları, ön denetim), ek gate'i ve dondurma;
6. koşu ve bağımsız yeniden sayım;
7. sonuç gate'i;
8. kullanıcı onayı (plan §3);
9. dondurulmuş özetin `x` kipinde yazımı;
10. kilit (önce `--dry`):
    - `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Z1b.json` ve `on_kayit/analiz_kumesi_kilidi_ieee39_ek_Z1b_88d748d4.json`.
    - Kilit kartı, koşu ekini, koşu klasörünü ve özeti bağlar.
    - Kilidin SHA'sı DURUM'a yazılır.
    - M2-c ve M-39 ön kayıtları kilidi ve özeti SHA ile bağlar.

**Her adımdan sonra** şu doğrulamalar koşulur:
- `verify_locks.py`;
- `generator/verify_locks39.py --require sb`;
- `generator/verify_lock_graph.py --require ieee14,ieee39`;
- `generator/verify_lock_z1.py --package all --require ieee14,ieee39,Z1c:ieee14,Z1c:ieee39` (Z1b kilitlerinden sonra Z1b simgeleri eklenir).

**Git** (Z1-c §6 emsali):
- **Koşudan önce:**
  - `.gitignore`'a `runs/*_strata_v1*/strata_ids.npz` eklenir.
  - `.git/info/exclude`'a `runs/ieee39_strata_v1*/` ve `on_kayit/DEGERLENDIRME_KATMANLARI_ieee39*.json` eklenir.
  - Kapsam `git check-ignore -v` ile doğrulanır.
- **IEEE14:** küçük dosyalar, özet ve kilit commit edilir; npz'nin SHA'sı kilittedir.
- **IEEE39:** klasör, özet ve kilit git dışında kalır (`exclude:11` kilidi kapsar). Bunlar C: klonuna kopyalanır ve SHA'lar karşılaştırılır.

## 8. Durdurma

- Kod kusuru: düzeltme, kod gate'i ve yeni sürüm klasörü (`…_v2`).
- Tanım ya da kesim noktası kuralının sonuca bakılarak değiştirilmesi bir sözleşme değişikliğidir. Gate'ten ve kullanıcı kararından geçer (kural 5).
