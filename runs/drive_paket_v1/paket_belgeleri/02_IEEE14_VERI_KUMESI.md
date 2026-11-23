---
title: "IEEE14 DSA–FDIA–DoS veri kümesi"
date: "23 Kasım 2026"
lang: tr
---

Bu belge `VERI_KARTI_IEEE14.md` (v1.2, 19 Kasım 2026) dosyasının sadeleştirilmiş anlatımıdır. Yeni ölçüm ya da istatistik içermez. Atıflar kısa biçimdedir: "Veri kartı §x" IEEE14 veri kartını gösterir. Kavramlar için `01_ALAN_BAGLAMI` dosyasına bakın.

# 1. Sistem

ANDES yerleşik `ieee14_full` modeli: 14 bara, 20 dal, 5 senkron jeneratör, bara 1 slack. Vaka dosyası değiştirilmez; değişiklikler bellekte yapılır. Jeneratörler GENROU, türbin regülatörleri TGOV1, uyarma sistemleri EXST1 ve ESST3A modelindedir; 11 yük barasında toplam 223,7 MW yük vardır (Teknik rapor §2). Vaka SHA-256 değeri `ed5a7551ca9258fba9988fc8bdf9d66842f786141d607b99f389a1b6c52bc137`'dir (Veri kartı §1).

Ortam: ANDES 2.0.0, Python 3.12.10, numpy 2.3.5, Windows 11. Dinamik koşu zaman adımı 1/120 s'dir (Veri kartı §2.1).

# 2. Üretim

## 2.1 Dinamik adım

- **Gruplar ve noktalar.** Her grup bir yük seviyesidir: yük çarpanı $\alpha \in [0{,}9;\ 1{,}2]$ üç banda katmanlı çekilir ve her baraya $\pm$%5 bağımsız sapma eklenir. Her yük seviyesinde 5 üretim dağılımı örneklenir; farkı slack karşılar. Her geçerli dağılım bir çapadır ve çapa başına 6 nokta vardır: çapa, 1 kayma, 3 yük basamağı, 1 N-1 dal çıkışı. Toplam 120 grup ve 3.600 nokta vardır; $G = 1$ (DSA kapsamı) nokta sayısı 3.000'dir. N-1 noktaları DSA eğitimine girmez ($G = 0$).
- **Koşular.** Ana koşu `runs/full_v1/` (60 grup) ve ek koşu `runs/full_v1_ext_1342feda/` (grup 60–119). TDS sayıları 16.117 ve 16.361'dir. Analiz kümesi 2 Kasım 2026 09:32:01'de kilitlenmiştir.
- **Arıza ve CCT.** Tek arıza senaryosu $\kappa_1$ = Line_1 @ bara 1'dir: üç fazlı kısa devre t = 1,0 s, temizleme anında dal açılır. CCT [20; 500] ms aralığında, 5 ms çözünürlükle ikili aramayla bulunur; kararsızlık ölçütü: herhangi bir makinenin açısı eylemsizlik merkezinden $180^\circ$'den fazla ayrılırsa deneme kararsız sayılır.
- **Etiket.** $\theta = 250$ ms (birincil) ve $\theta_s = 200$ ms (ikincil); CCT $\geq \theta$ güvenli ($y^* = 1$), aksi güvensiz ($y^* = 0$); belirsiz etiket analize girmez.
- **Denetim.** Bağımsız `audit_raw.py` ana koşuda 424, ek koşuda 460 T15 sınaması yaptı; tutarsızlık 0 (Veri kartı §2.2).

## 2.2 S-a: temiz ölçüm ve WLS

- Her fiziksel noktadan 4 bağımsız gürültü örneği alınır: 3.600 × 4 = 14.400 kayıt (`runs/static_a_0411896d/`). Dört örnek aynı etiketi taşır ve bağımsız örnek sayılmaz.
- **Ölçüm modeli.** 92 kanal: V (14), P ve Q enjeksiyonu (13 + 13; bara 7 dışında), Pf ve Qf (20 + 20), bara 7'de sanal P = Q = 0 (2), jeneratör telemetrisi Pg ve Qg (5 + 5). WLS kanalı 82'dir (80 sensör ve 2 sanal); telemetri kestirime girmez.
- **$\sigma$ (pu, 100 MVA):** V 0,01; P 0,02; Q 0,03; Pf 0,02; Qf 0,03; Pg 0,02; Qg 0,03; sanal 1e-4. Değerler pratik kılavuz düzeyindedir, standarttan türetilmemiştir.
- **WLS.** Durum 27 bileşendir (13 açı ve 14 genlik); düz başlangıçtan kestirilir. Her kayıtta $\hat{x}$, $r$, $r_N$, $J$, iterasyon sayısı ve yakınsama kodu saklanır (Veri kartı §2.3).

## 2.3 S-b: FDIA ve DoS türevleri

Her S-a kaydı için 9 aile denenir; en çok 129.600 kayıt oluşur (`runs/static_b_0411896d/`). Eğitim, doğrulama, kalibrasyon ve test için kayıt sayıları 77.760 / 19.440 / 12.960 / 19.440'tır; dışa aktarılan toplam 115.262'dir.

- **Uygulanamayan türev.** Hedef kümesi ya da C3 kuralları sağlanamayan türev `feasible = 0` ve `c_A = −1` taşır; dışa aktarımda yoktur. Dışa aktarılan satır kümesi: S-a için `se_code = ok`; S-b için `feasible = 1` ve `se_code = ok`.
- **Dışa aktarılmayan kayıtlar.** 129.600 → 115.262 farkı `feasible = 0` ya da `se_code` $\neq$ `ok` kayıtlarıdır. Eğitimde dışa aktarılmayanlar: C2-R 8.316 ve C3 258 (uygulanamaz); D1 11 (yakınsamadı) ve 9 (gözlemlenemez); D2 9 (gözlemlenemez).
- Yeniden üretim ve test sonuçları kartta özetlenmiştir: 72 eğitim kaydı (S-a) ve eğitim türevleri tohumdan bit düzeyinde yeniden üretilmiştir (Veri kartı §2.4).

## 2.4 Türev ekler

Beş ek yeni benzetim yapmaz; mevcut kayıtlardan türetilir (Veri kartı §2.5).

| Ek | Ne yapar | Pakette |
|---|---|---|
| Graf eki (G) | Satır kümesini düğüm ve kenar özellikleri olarak yeniden düzenler | `graph_records_*` dosyaları ve graf sabitleri |
| Z1-a | Bölmeler arası sızıntı ve yakın-kopya denetimi | Hayır |
| Z1-c | Bara ve kanal düzeyinde yerelleştirme etiketleri | `labels_loc_*` dosyaları ve `schema.json` |
| Z1-b | Değerlendirme katmanlarının kimlik listeleri | Hayır (test kimlikleri içerir) |
| Z1-d A4 | Kayıt–etiket birleştirme tablosu | Hayır (test göstergeleri içerir) |

# 3. Aile tablosu

| Kod | Aile | Erişim | `c_A` | `dos` |
|---|---|---|---|---|
| C1 | Sabit ofset: 1–3 kanal, $\pm 10$–$20\,\sigma$ | Tam | 1 | 0 |
| C2-F | Sinsi FDIA | Tam | 1 | 0 |
| C2-R | Sinsi FDIA | 3–4 rastgele RTU | 1 | 0 |
| C2-V | Sinsi FDIA | V genlikleri güvenli | 1 | 0 |
| C2o | Sinsi FDIA, kâhin üst sınırı ($x^*$ tabanlı) | Tam | 1 | 0 |
| C3 | Akla yatkın hedefli sinsi FDIA | Tam | 1 | 0 |
| D1 | Rastgele kanal kaybı, $p \in \{0{,}05;\ 0{,}10;\ 0{,}20;\ 0{,}30\}$ | — | 0 | 1 |
| D2 | RTU kaybı, $k \in \{1, 2\}$ | — | 0 | 1 |
| D3 | C2-F ve D1 ($p = 0{,}10$) | Tam | 1 | 1 |

**Temiz** kayıt, `c_A = 0` ve `dos = 0` olan, yani yalnız S-a'dan gelen kayıttır. Sınıflandırıcı hedefi `c_A`'dır. D1 ve D2 negatif sınıftadır, ama %5 temiz yanlış alarm eşiğini belirleyen kümeye girmezler (Veri kartı §2.4).

# 4. Bölmeler ve sayımlar

**Birim gruptur.** Bir grubun bütün noktaları, gürültü kopyaları ve saldırı türevleri aynı bölmeye düşer. Bölme her bantta aynı oranla yapılır; bant başına eğitim/doğrulama/kalibrasyon/test 24/6/4/6 gruptur.

| Bölme | Grup | Rol |
|---|---|---|
| Eğitim | 72 | Model parametreleri ve taban çizgisi eşikleri |
| Doğrulama | 18 | Hiperparametre ve model seçimi |
| Kalibrasyon | 12 | Yalnız güven skoru kalibrasyonu (modellemenin sonunda; M1'de açılmaz) |
| Test | 18 | Ön kayıttan sonra bir kez; ekip arşivlerinde yok, yalnız `KISITLI_tam_veri/` |

Ana 60 grubun bölme dosyası `runs/full_v1/split_assignment.json` (SHA `d7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f`), ek 60 grubunki `on_kayit/split_assignment_ext.json` (SHA `a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5`) dosyasıdır. İkisi de hiçbir etiket yokken önceden kaydedilmiştir. Pakette bu dosyaların karartılmış türevleri bulunur; SHA'ları özgün dosyalardan farklıdır (bkz. `04_KULLANIM_VE_HIJYEN`).

**Bölme × aşama sayımları** (yalnız sayım; Veri kartı §4.1):

| Bölme | S-a satır | S-a satır kümesi | S-b satır | S-b satır kümesi |
|---|---|---|---|---|
| eğitim | 8.640 | 8.640 | 77.760 | 69.157 |
| doğrulama | 2.160 | 2.160 | 19.440 | 17.286 |
| kalibrasyon | 1.440 | 1.440 | 12.960 | 11.519 |
| test | 2.160 | 2.160 | 19.440 | 17.300 |

«Satır kümesi» dışa aktarılan satırlardır. Test dışı havuz (eğitim + doğrulama + kalibrasyon) S-a'da 8.640 + 2.160 + 1.440 = 12.240 kayıttır. Kartta «test dışı» denen oranlar kalibrasyonu da içerir.

# 5. Değerlendirme katmanları

Katmanlar (Z1-b) dağılım içi dilimlerdir; bölme bant, topoloji, aile ve büyüklük bakımından zaten katmanlıdır, bu yüzden «OOD» denmez. Katmanlar yalnız üretim girdileri ve tasarım alanlarıyla tanımlanır (Veri kartı §4.3).

| # | Katman | Alan | Değerler |
|---|---|---|---|
| K1 | Yük bandı | `group_band` | 0, 1, 2 |
| K2 | Topoloji | `topology_id` | `base`, `n1` |
| K3 | Kayıt ailesi | `attack_family` | clean, C1, C2-F, C2-R, C2-V, C2o, C3, D1, D2, D3 |
| K4 | Saldırı büyüklüğü | `target_magnitude` | düşük / orta / yüksek |
| K5 | DoS düzeyi | `dos_rate`, `rtu_lost` uzunluğu | D1 $p$; D2 $k$ |
| K6 | Olay tipi | `event_type` | none, drift, loadstep, n1 |

K4 kesim noktaları eğitim S-b kayıtlarından (n = 51.840) üçte birlik dilimlerle bulunmuştur; onluk karşılığı yaklaşık 2,58 ve 9,01'dir. Kesişimlerin ve dışarıda bırakma kolunun seçimi M2-c ön kaydına bırakılmıştır. Kimlik listeleri (`strata_ids.npz`) test kimlikleri içerdiğinden pakette yoktur.

**Uygulanabilirlik süzgecinin bulgusu (yalnız eğitim).** C3'te yüksek dilim payı 0,324'ten 0,304'e düşer; C2-R'de 8.640 kayıttan 324'ü (%3,75) tutulur, hücre başına 99–119 satır kalır (M2-c güç notu); C2-F, C2-V, C2o ve D3'te tutulma %100'dür.

# 6. Etiketler

## 6.1 DSA etiketleri

- $y^*$ (`y_star`), CCT sınırları (`cct_lo_cyc`, `cct_hi_cyc`), durum kodu (`cct_status`), marj (`margin_cyc`) ve sınıra yakınlık bayrağı (`near_flag`) `labels.json`'dadır. Ham arama günlüğü `s4_cct.jsonl` `cct_lo`/`cct_hi`'yi saniye cinsinden taşır. IEEE14'te kritik makine (`crit_gen`) nokta başına bir etiket alanı değildir; yalnız `s4_cct.jsonl` içindeki `cct_probes` denemelerinde deneme başına yazılır (Tanım belgesi v1.3 :434). Etiket dosyasında CCT, $\theta$ ve marj periyot biriminde yazılır ($\theta$ = 15 periyot = 250 ms; Tanım belgesi v1.3 :236).
- Etiket tek arıza senaryosu $\kappa_1$ içindir. Sistem düzeyi alanlar ($y^*_{sys}$, `M_min`) $\kappa_1$ alanlarıyla özdeştir; `kappa_id` sabittir.
- DSA kapsamı $G = 1$ noktalardır. Her etiket dosyasındaki 50 N-1 noktası $G = 0$'dır; DSA kapsamı ön kayıtta $G$ ile süzülür (Veri kartı §3.4).
- Bu alanların hiçbiri model girdisi değildir (bkz. `04_KULLANIM_VE_HIJYEN`).

## 6.2 Saldırı etiketi `c_A` ve DoS bayrağı

- `c_A` = 1 saldırı var, 0 saldırı yok, −1 uygulanamaz türev (dışa aktarımda yoktur). Aile tanımından türetilir (§3).
- `dos` = 1 ölçüm kaybı var. `mask_true` saldırılan kanalları (saldırı vektörünün desteği) gösterir.
- Saldırı kayıtlarının günlüğü `attack_log_g<N>.jsonl` dosyalarındadır.

## 6.3 Konum etiketleri (Z1-c)

Dosyalar `runs/ieee14_localization_v1/labels_loc_<sa|sb>_g<N>.npz` ve `schema.json`; satır kümesi graf eki ile aynıdır (S-a 14.400; S-b 115.262).

| Alan | Tür | Anlam |
|---|---|---|
| `record_id` | metin | Aynı grubun graf kayıt dosyasındaki dizi ile bit düzeyinde aynı |
| `y_target` | bool, kayıt × 14 | Birincil: hedef bara ve $m_b > \varepsilon$; REF içermez |
| `y_changed` | bool, kayıt × 14 | İkincil: $m_b > \varepsilon$; REF dahil |
| `y_channel` | bool, kayıt × 92 | `mask_true` aynen |
| `bus_label_defined` | bool | C1 için `false`; diğer bütün aileler için `true` |

Tanım: $m_b = \max(|c_{\theta,b}|, |c_{V,b}|) / \max|c|$; REF barada yalnız V bileşeni vardır. $\varepsilon = 10^{-6}$ göreli ve koşudan önce sabitlenmiştir. Bara sırası 0 tabanlıdır ve graf düğüm sırasıyla aynıdır.

Aile kuralı: C2-F, C2-R, C2-V, C2o, C3 ve D3'ün saldırı kısmında bara etiketi tanımlıdır. C1'de `c` sıfır vektördür; yalnız kanal düzeyi etiket vardır. Temiz ve D1/D2 kayıtlarında bara etiketi tanımlıdır ve tümüyle sıfırdır.

Bulgular: boş `y_target` olan saldırı kaydı 0; REF $\in$ `y_changed` olan kayıt 0; C2-R'de $m_b \leq \varepsilon$ kalan hedef bara 180 (eğitim 106, doğrulama 26, kalibrasyon 18, test 30; yalnız sayım). Boş `y_target` kayıtlarının ölçütte ele alınışı M2-c ön kaydına bırakılmıştır (Veri kartı §3.3).

## 6.4 Etiket güveni

IEEE14'te etiket doğrulama koşusu (L-val) yapılmamıştır. Mevcut kanıt: T15 sınamaları (ana 424, ek 460; tutarsızlık 0), etiketlerin `cct_lo`/`cct_hi`'den yeniden türetilmesi (gate'te 0 fark) ve T13a/T13 sınamaları. Arama tek kararlı→kararsız geçişi varsayar; bu varsayım örneklemle sınanmıştır, bütün noktalarda sınanmamıştır. CCT değeri ve marj için ek doğrulama IEEE14'te yapılmamıştır (Veri kartı §6).

# 7. Bilinen sınırlar

Bu bölüm veri kartı §5 ve §5.3'ün hepsini kısaltarak aktarır. Sınırlar iddiaları daraltır.

## 7.1 Z1 A5 listesindeki dokuz madde (Veri kartı §5.1)

1. **Kapsam ve iddia sınırları (§5.1.1).**
   - Sonuçlar tek kritik makineli IEEE14 içindir.
   - $\sigma$ pratik kılavuz düzeyindedir, $\theta$ çalışma varsayımıdır; ikisi de standarttan türetilmemiştir.
   - Saldırı modeli statiktir ve tek anlık görüntü düzeyindedir.
   - Test bölmelerinden sayım dışında hiçbir istatistik hesaplanmamıştır.
   - Temiz kayıtların %18,5'i klasik kötü veri testini (J ve en büyük $|r_N| \leq 3$) geçemez; sinsilik sonuçları bu tabanla birlikte okunmalıdır.
   - DoS altında yanlış alarm oranı (test dışı gate hesabı): D1 %15,2, D2 %16,9, temiz taban %18,5.
   - C1 kayıtlarının %4,5'i yalnız telemetri kanallarına dokunur; WLS bakımından temizle aynıdır ve bu kayıtlarda `c_A = 1` etiketi etiket gürültüsüdür.
2. **x̂ notu (§5.1.2).** Kaynak kayıttaki $\hat{x}$ kanonik olmayabilir: radyal baralarda açı $2\pi$ kayabilir, nadiren V < 0 ve $\theta$ $\pi$ kayar. Graf dosyasındaki $\hat{x}$ kanoniktir; IEEE14 eğitiminde kanonikleştirme hiçbir kaydı değiştirmemiştir.
3. **C2-R kabulü (§5.1.3).** İki sayı vardır: %3,6 (0,03603; S-b raporunda, test dışı kayıtlarda aile kabul oranı) ve %3,75 (324/8.640; eğitim bölmesinde uygulanabilirlik süzgecinde tutulma). Uygulanabilir C2-R kaydı eğitimde 324, doğrulamada 67, kalibrasyonda 50'dir; toplam 441 = 324 + 67 + 50 ve 441/12.240 = %3,60. İki sayı aynı olgunun farklı kümelerdeki ölçümüdür. Deneme başına kabul 0,00185'tir; C2-R en düşük kabullü ailedir ve C2-R için M2-c güç notu gerekir.
4. **$\sigma$ ölçeklenmedi (§5.1.4).** $\sigma$ değerleri sistemden bağımsız kılavuz değerleridir ve IEEE39 ile aynıdır. Uyumsuz $R$ deneyi kapsam dışıdır. Göreli gürültü farkı nedeniyle sistemler arası tespit edilebilirlik karşılaştırması yapılmaz.
5. **Tek kritik makine (§5.1.5).** Yalnız bara 1'e bitişik arızalar hem güvenli hem güvensiz örnek üretti. Eğitimde slack P tek başına etiketi AUC 0,994–0,995 ile ayırır. Bu veri kümesinin kusuru değil, IEEE14'ün fiziğidir; her DSA karşılaştırmasında tek değişkenli fiziksel taban çizgisi zorunludur.
6. **IEEE39 ANDES varyantı (§5.1.6).** Bu sistem için geçerli değildir.
7. **Büyüklük havuzu val/cal değerlerini de içerir (§5.1.7).** Saldırı büyüklük havuzu (2.040 öğe) yalnız testi dışlar; doğrulama ve kalibrasyon bölmelerinin saldırı büyüklükleri havuzdan bağımsız değildir (kaynak beyanından çıkan okuma; ayrıca ölçülmemiştir).
8. **`features_primary` eşleme kuralı (§5.1.8).** `features_primary.npz` test satırlarını içerir ve satır kimliği taşımaz; bu yüzden pakette yoktur. Kimlikli erişim `records_g<N>.npz` ve graf dosyalarıyladır.
9. **`changed_buses` uyumsuzluğu (§5.1.9).** Kayıtlı `changed_buses` sayısal kalıntı içerir ve REF'i dışlar. Bara etiketi için `y_target` / `y_changed` kullanılır. Kalıntı oranı (eğitim, $|c_b| < 10^{-9}\max|c|$ olan en az bir bara): C2-F 0,452; C2-R 0,321; C2-V 0,459; C2o 0,452; C3 0,402; D3 0,461. $m_b \leq \varepsilon$ olan `changed_buses` barası bütün bölmelerde 32.059'dur (sayım).

## 7.2 Diğer sınırlar (Veri kartı §5.2)

- $\chi^2$ (T3) ve $\|\Delta h/\sigma\|$ havuzu yalnız test dışı bölmelerde hesaplanmıştır.
- Kilitten sonra bulunan hata yeni sürüm klasörüyle ele alınır.
- Bir manifest, S-a klasörünü eski çalışma klasörünün mutlak yoluyla kaydeder; kilitli klasörü başka makinede yeniden denetlemek kodda göreli çözüm ister.
- Bir manifest `sigma_source` metninde "sanal bölme 7" yazılmıştır, doğrusu "bara 7"; kilitli olduğu için yalnız not edilmiştir.
- 14 D1 kaydı `feasible = 1`, `observable = 1`, `se_code = nonconv` olup ayrıca raporlanmamıştır; `attack_norm` $\approx$ `event_norm` tasarım gereğidir.
- **M1-a sonuçları ön sonuçtur.** M1-a modeli eğitim bölmesinde eğitti ve yalnız doğrulama bölmesinde değerlendirdi; test ve kalibrasyon açılmadı. Kesin yargı M2-c'dedir. Bu belge M1-a sonucunu özetlemez; M1-b koşulmamıştır.

## 7.3 Bağımsız veri incelemesi bulguları (Veri kartı §5.3)

**Sınıf önseli ve maske kısa yolu (§5.3.1).** Eğitimde dışa aktarılan satırlar (toplam 77.797) şöyledir:

| Aile kümesi (eğitim) | Satır | `c_A = 1` | Pozitif payı |
|---|---|---|---|
| Temiz, C1, C2-F, C2-R, C2-V, C2o, C3 | 51.906 | 43.266 | %83,4 |
| D1, D2, D3 | 25.891 | 8.640 | %33,4 |

D1 ve D3'te en az bir kanal kaybı kuralla sağlanır, D2'de yapı gereği sağlanır; diğer ailelerde `mask_avail` tamdır. Bu yüzden maske doluluğu tek başına pozitif önselini yaklaşık 50 puan kaydırır. Yalnız maskeye bakan taban çizgisinin ROC-AUC'si havuzda 0,797, tam maskeli satırlarda 0,500'dür (keşif ölçümü, kanıt değil). D3'te saldırılan kanallar kayıptan muaftır; eksik bir kanal o kayıtta saldırılmamıştır: kanal düzeyi konum etiketi için yapısal bir ipucudur. Öneri: DoS altındaki tespit ve konum sonuçları «yalnız maske» taban çizgisiyle birlikte verilir; tam maskeli altküme ayrıca raporlanır.

**`stealth_pass` sinsiliği ayırmaz (§5.3.2).** Test dışı geçme oranları: C2-F 0,8151; C2-V 0,8152; C2o 0,8150; C3 0,8147; C2-R 0,8118; D3 0,8244. Temiz kayıtlarınki $\approx$ 0,815'tir. Testi geçemeyen $\approx$ %18,5'lik kesim saldırının değil, ebeveyn kaydın gürültüsünün özelliğidir (çıkarım). IEEE14'te «sinsi saldırı» katmanı pratikte saldırıdan bağımsız bir %81,5 alt örneklemdir. IEEE39'daki kanal sayısına göre ayarlanmış alan (`stealth_pass_cal`) IEEE14 için hesaplanmaz; karar dondurulmuştur ve değişmesi yalnız sözleşme değişikliği, kullanıcı kararı ve gate ile mümkündür.

**Sinsi saldırının yönü (§5.3.3).** Hedef barların $\theta$ ve V bileşenleri bağımsız N(0,1) çekilir, vektör sanal ölçüm kısıtına izdüşürülür ve hedef büyüklüğe ölçeklenir. Büyüklük eşlenir, yön eşlenmez; saldırı gerçek olayların P–Q–V bağını taşımaz. Bir model bu farkı öğrenerek C2 ve C3'ü ayırabilir (çıkarım). Tespit sonuçlarının ne kadarının bu farktan geldiği ölçülmemiştir. Öneri: yalnız eğitim bölmesinde saldırı yönü ile olay yönü ilişkisini ölçen bir denetim.

**C2-R seçilim etkisi (§5.3.4).** Kabul edilen C2-R kayıtları 3–4 RTU erişimiyle tutarlı gizlenebilen hedeflerdir; C2-R sonuçları bu koşullu dağılım için okunur.

**Kritik kanallar (§5.3.5).** $\Omega_{ii} \leq 10^{-10}$ olan kanallarda $r_N = 0$ yazılır ve kayıtta `n_critical` sayılır. Böyle bir kanaldaki saldırı kalıntıyla yapısal olarak tespit edilemez; `y_channel` ayrı bir «tespit edilebilir» bayrağı taşımaz. Test dışı kayıtlarda `n_critical` $\geq$ 1 olanlar: D1 44, D2 278, D3 0 (her aile n = 12.240).

**DSA görevinin niteliği (§5.3.6).** Slack P etiketi AUC 0,994–0,995 ile ayırdığından IEEE14 DSA görevi pratikte bir eşik kalibrasyonudur; öğrenilmiş DSA modelleri için iddialar buna göre daraltılır (öneri).

**Dağıtım hijyeni (§5.3.7).** Test gruplarının kayıtları özel release arşivlerinde diğer bölmelerle birlikte durur; hijyen süreçle korunur. Kart dış paylaşımdan önce iki öneri yazar: test bölmesinin ayrı varlık olarak paketlenmesi ve SHA listelerine bölme sütunu eklenmesi (öneri). Bu paket test gruplarını ekip arşivlerine koymaz; ancak testi ayrı varlık olarak paketlemez: test, kısıtlı klasördeki özgün release arşivlerinde diğer bölmelerle birlikte durur (Paket kartı, karar A-D1). Release SHA listelerinde bölme sütunu yoktur. Kamuya açık yayım ayrı kullanıcı onayı ister.

# 8. Paketteki dosyalar

Dosyalar Paket kartı §3a sınıflarına göre verilir. Yollar depo göreli yollarıdır; arşiv kökü `ieee14_egitim_dogrulama/` ya da `ieee14_kalibrasyon/` altında aynı yollar korunur. **G** sınıfı dosyalar grubun bölmesine göre bayt eşit kopyadır. Test grupları hiçbir ekip arşivine girmez.

## G: grup başına dosyalar (her desen 120 grup; ekip arşivlerinde 90 + 12 grup)

| Desen | İçerik |
|---|---|
| `runs/static_a_0411896d/records_g<N>.npz` | S-a kayıtları |
| `runs/static_b_0411896d/records_g<N>.npz` | S-b kayıtları |
| `runs/static_b_0411896d/attack_log_g<N>.jsonl` | S-b saldırı günlüğü |
| `runs/ieee14_graph_v1/graph_records_sa_g<N>.npz` | S-a graf kayıtları |
| `runs/ieee14_graph_v1/graph_records_sb_g<N>.npz` | S-b graf kayıtları |
| `runs/ieee14_localization_v1/labels_loc_sa_g<N>.npz` | S-a konum etiketleri |
| `runs/ieee14_localization_v1/labels_loc_sb_g<N>.npz` | S-b konum etiketleri |

Eğitim + doğrulama arşivinde 90 grup × 7 desen = 630 dosya, kalibrasyon arşivinde 12 × 7 = 84 dosya beklenir (Paket kartı §4, D4).

## K2: satırları grup kimliğiyle ayrılabilen karışık dosyalar (süzülmüş türev)

`runs/full_v1/` ve `runs/full_v1_ext_1342feda/` altında `labels.json` (op_id anahtarlı sözlük), `points.json` (`points[]` öğeleri) ve `s4_cct.jsonl` (satır başına bir arama; IEEE14'te anahtar yalnız op_id'dir). Her biri iki türev olarak gelir: eğitim + doğrulama satırları `<ad>.egitim_dogrulama.<uzantı>`, kalibrasyon satırları `<ad>.kalibrasyon.<uzantı>` adıyla. Test satırları hiçbir türeve girmez.

## K2b: bölme dosyası (karartılmış türev)

`runs/full_v1/split_assignment.json` ve `runs/full_v1_ext_1342feda/split_assignment.json`. Eğitim + doğrulama türevi bütün grupları taşır; kalibrasyon ve test gruplarında yalnız `group_id`, `band` ve `split` kalır. Kalibrasyon türevi aynıdır, ama kalibrasyon grupları da aynen kalır.

## K4: sabitler, şemalar ve yalnız eğitim istatistiği (iki arşive de değiştirilmeden girer)

- `runs/ieee14_graph_v1/graph_static.npz`, `channel_map.json`, `graph_schema_1.0.json`, `norm_train.json`
- `runs/ieee14_localization_v1/schema.json`
- `runs/static_a_0411896d/constants.json`, `runs/static_b_0411896d/constants.json`
- `feature_schema.json`, `feature_schema_1.3.0.json`

Pakete girmeyenler (X): `features_primary.npz` (kimliksiz, test içerir), yeniden üretim sınaması dosyaları, birleşik `attack_log.jsonl`, `join_table.npz`, `strata_ids.npz`, raporlar, denetimler ve kilitler. Bunlar yalnız `KISITLI_tam_veri/` içindeki release arşivinde ya da commit `96c09e2c6434d99a0ee87abcf76b8d2f5ab653b3`'tedir.

# 9. Kaynaklar

IEEE14 veri kartı v1.2 (`VERI_KARTI_IEEE14.md`); Teknik rapor (`TEKNIK_RAPOR.md`); Paket kartı v0.3.1; `EK_Sb_SIBER_TUREVLER.md`; `feature_schema_1.3.0.json`. Release: `data-ieee14-v2` (özel). `TEKNIK_RAPOR.pdf` bayattır ve pakete girmez; markdown sürümü esastır (Paket kartı §5).
