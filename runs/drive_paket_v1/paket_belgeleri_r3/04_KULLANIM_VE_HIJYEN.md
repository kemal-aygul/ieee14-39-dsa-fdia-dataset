---
title: "Kullanım ve hijyen kılavuzu"
date: "23 Kasım 2026"
lang: tr
---

Bu belge arşivlerin nasıl kullanılacağını, hangi hijyen kurallarına uyulacağını ve sık yapılan hataları anlatır. Veri kümelerinin kendisi için `02_IEEE14_VERI_KUMESI` ve `03_IEEE39_VERI_KUMESI` dosyalarına bakın.

**Ayrım erişim denetimi değildir; paket ekip içidir, yeniden dağıtılmaz; lisans seçilmemiştir.** Bölmeleri ayrı arşivlere koymak bir hijyen yardımcısıdır. Depo yetkisi olan ekip üyeleri özel GitHub release'lerine erişebilir; hijyen sizin sorumluluğunuzdadır (Paket kartı §1).

# 1. Bölme rolleri

Birim gruptur: bir grubun bütün noktaları, gürültü kopyaları ve saldırı türevleri aynı bölmeye düşer. İki sistemde de 72 eğitim, 18 doğrulama, 12 kalibrasyon ve 18 test grubu vardır; test grupları iki sistemde farklıdır (Veri kartı §4.1; Paket kartı §3a).

| Bölme | Rol | Ekip arşivlerinde |
|---|---|---|
| Eğitim | Model parametreleri ve taban çizgisi eşikleri | `*_egitim_dogrulama.zip` |
| Doğrulama | Hiperparametre ve model seçimi | `*_egitim_dogrulama.zip` |
| Kalibrasyon | Yalnız güven skoru kalibrasyonu (modellemenin sonunda; M1'de açılmaz) | `*_kalibrasyon.zip` (ayrı) |
| Test | Ön kayıttan sonra bir kez | Ekip arşivlerinde yok; yalnız `KISITLI_tam_veri/` |

Test bölmesinde sayım dışında hiçbir istatistik hesaplanmaz (depo `AGENTS.md`, kural 1).

# 2. Eğitim + doğrulama arşivinin içeriği

`ieee14_egitim_dogrulama.zip` ve `ieee39_egitim_dogrulama.zip` günlük çalışma arşividir. Her biri şunları taşır:

- **Grup başına dosyalar.** Eğitim ve doğrulama gruplarının 7 deseni: `records_g<N>.npz` (S-a ve S-b), `attack_log_g<N>.jsonl`, `graph_records_<sa|sb>_g<N>.npz`, `labels_loc_<sa|sb>_g<N>.npz`. Sistem başına 90 grup × 7 desen = 630 dosya.
- **Dinamik etiket dosyalarının süzülmüş türevleri.** `labels`, `points` ve `s4_cct` dosyalarının yalnız eğitim + doğrulama satırları (`<ad>.egitim_dogrulama.<uzantı>`).
- **Bölme haritası.** `split_assignment` dosyasının türevi: bütün grupları gösterir, ama kalibrasyon ve test gruplarında yalnız `group_id`, `band` ve `split` kalır.
- **Sabitler ve şemalar.** Özellik şemaları, graf sabitleri, kanal eşlemesi, `norm_train.json` (yalnız eğitim istatistiği), konum şeması ve `constants.json` dosyaları, değiştirilmeden.

Arşivde kalibrasyon ya da test grubunun hiçbir dosyası yoktur. Dikkat: `records_g<N>.npz` dosyaları yalnız model girdisi alanlarını değil, kâhin ve etiket alanlarını da taşır (bkz. §9). Bu alanları girdi olarak kullanmayın.

# 3. Kalibrasyon arşivini ne zaman açmalı?

`ieee14_kalibrasyon.zip` ve `ieee39_kalibrasyon.zip` yalnız 12 kalibrasyon grubunu (12 grup × 7 desen = 84 dosya, süzülmüş türevler ve sabitlerle) içerir.

- Kalibrasyon bölmesi **yalnız güven skoru kalibrasyonu** içindir ve modellemenin sonunda kullanılır.
- **M1'de açılmaz** (depo `AGENTS.md`, kural 1). Arşivi açmak bölmeyi açmaktır; modelleme bu aşamaya gelmeden açmayın.
- Kalibrasyon bölmesinde güven skoru kalibrasyonu dışında istatistik hesaplamayın; hiperparametre, model ya da taban çizgisi eşiği seçimi için kullanmayın; bu işler eğitim ve doğrulama bölmelerinindir.
- Açmadan önce yürütücüye danışın (Drive klasörünün sahibi).

# 4. Kısıtlı klasör

`KISITLI_tam_veri/` beş zip taşır ve **yalnız yürütücü açar**: üç kanonik release arşivi (değiştirilmeden), commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`'teki git dosyalarının tamamını içeren depo arşivi ve yerel ekler (yalnız yerelde duran Y sınıfı dosyaların arşivi). Test grupları bu klasördedir.

| Dosya | Kaynak | İçerik | SHA-256 |
|---|---|---|---|
| `ieee14_v2.zip` | release `data-ieee14-v2` | 847 dosya; 710,2 MB | `15cbd95972e9eee12fa05b0339d8a758f4691bf93bb6ab64785d4503bc2b2076` (Veri kartı §7) |
| `ieee39_v1_core.zip` | release `data-ieee39-v1` | 840 dosya; 777,4 MB | `6e0e93cb5f4abbb139756b20c952dadad579640f9f577c74e37bd1c63bbb29ae` (Veri kartı §7) |
| `ieee39_v1_static_b.zip` | release `data-ieee39-v1` | 252 dosya; 1.150,8 MB | `d788b0db063528c7a1dae766779a3bab6880f2326a2f77ffc5b3617aee98ad19` (Veri kartı §7) |
| `depo_tam_98832b87.zip` | commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e` | Git'te izlenen bütün dosyalar; arşiv kökü `depo_tam/` | `61b8fc7f111c64df81c407a5ae0f7c50b78c5810752546c5981b9a2b1e35ec74` |
| `yerel_ekler.zip` | yerel dosyalar | Yalnız yerelde duran Y sınıfı dosyalar (1.784; kesin sayı manifestte); arşiv kökü `yerel_ekler/` | `f8b632472690a9bc4d761d5fd405277816149513b577f65f56d15c1ce917f30f` |

(MB = bayt/1e6.) Test bölmesi ön kayıttan sonra yalnız bir kez açılır. Bu klasördeki hiçbir dosya açılıp ayrıştırılmaz (Paket kartı §2). IEEE14 dinamik verisi (`runs/full_v1/`, `runs/full_v1_ext_1342feda/`, `runs/combined_v1/`), `on_kayit/`, kod, raporlar ve `kaynaklar/` depo arşivindedir. Yerel ekler, yalnız yerelde duran dosyaların Paket kartı §8.3 Y sınıfındakileri (1.784; paket üretim klasörü, eski zip ve release zip kopyaları hariç; kesin sayı manifestte): koşu günlüklerini, L-val kuru koşu çıktılarını, A6 OOF skorlarını ve geçici sınama, smoke, codetest ve kuru koşu klasörlerini taşır. A6 çıktıları keşif niteliğindedir ve yalnız eğitim OOF skorlarıdır. `kaynaklar/` altındaki üçüncü taraf belgeler yalnız proje içi kullanım içindir ve yeniden dağıtılmaz. Depo arşivindeki `TEKNIK_RAPOR.pdf` bayattır; markdown sürümü esastır. Üç kaynağın (release listeleri, commit ağacı, yerel ekler) yol kümeleri ayrıktır; önekler çıkarılınca tek bir çalışma ağacında birleştirilebilir. Kullanım koşulları `KISITLI_OKU_BENI.md` dosyasındadır.

# 5. Süzülmüş türevler ve ara ek adları

Üç dinamik dosya (`labels.json`, `points.json`, `s4_cct.jsonl`) ve bölme dosyası karışık bölmeli olduğundan doğrudan kopyalanamaz. Bunlar iki türev olarak üretilir ve ada bir ara ek girer:

| Kaynak | Eğitim + doğrulama türevi | Kalibrasyon türevi |
|---|---|---|
| `labels.json` | `labels.egitim_dogrulama.json` | `labels.kalibrasyon.json` |
| `points.json` | `points.egitim_dogrulama.json` | `points.kalibrasyon.json` |
| `s4_cct.jsonl` | `s4_cct.egitim_dogrulama.jsonl` | `s4_cct.kalibrasyon.jsonl` |
| `split_assignment.json` | `split_assignment.egitim_dogrulama.json` | `split_assignment.kalibrasyon.json` |

- Test satırları hiçbir türeve girmez. Süzme, ebeveyndeki satır sırasını korur.
- Ara ek sayesinde hiçbir türev kilitli bir dosyanın yolunu taşımaz.
- Bölme dosyasının türevleri karartılmıştır; SHA'ları özgün bölme dosyasının SHA'sından farklıdır. Özgün SHA ile karşılaştırmayın.

# 6. Ekip arşivlerini depo içine açmayın

**Ekip arşivlerini depo içine açmayın.** Bayt eşit kopyalar depo göreli yollarını korur; ayrı bir klasöre açın (arşiv kökü `ieee14_egitim_dogrulama/` gibi bir klasördür). `verify_locks.py` ekip arşivlerinde geçmez; doğrulama `SHA256SUMS.txt` ve `manifest.json` ile yapılır.

# 7. Doğrulama

1. **SHA-256 listeleri.** İki `SHA256SUMS.txt` vardır: `veri/` altındaki dört ekip zip'ini ve `KISITLI_tam_veri/` altındaki beş zip'i (üç release zip'i, depo arşivi, yerel ekler) listeler. Arşivi açmadan önce `veri/SHA256SUMS.txt` ile doğrulayın. `KISITLI_tam_veri/SHA256SUMS.txt` karşılaştırmasını yürütücü yapar; siz bu klasörü açmayın:

   ```
   sha256sum -c SHA256SUMS.txt                      # Git Bash / Linux
   Get-FileHash <dosya.zip> -Algorithm SHA256       # PowerShell
   ```

2. **Manifest.** `ajan/manifest.json` makine okunur özettir; kaynak commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e` ve arşiv içerikleri burada yazılıdır. Manifest, SHA256SUMS ve arşiv içerikleri birebir eşleşmelidir.
3. **Beklenen değerler.**

   | Arşiv | SHA-256 | Boyut |
   |---|---|---|
   | `ieee14_egitim_dogrulama.zip` | `415d795859a6574ddc8ca01033fd9dd08ba171fb7f408c4c2787910e28b9769d` | `358,1 MB` |
   | `ieee14_kalibrasyon.zip` | `3701f3ce91acb95b93f202496d846f9fe2d866220de5714e587a9909e5abc770` | `47,7 MB` |
   | `ieee39_egitim_dogrulama.zip` | `a5d043f3b8420829a45da92bec293b5a541ecbdd5e3963af0df27c65e79d7dc5` | `876,0 MB` |
   | `ieee39_kalibrasyon.zip` | `6b9eeb3e4887375236ccec552e2027209d9d7428cd6957e1827aa3138a50f481` | `117,1 MB` |

4. **Sayım denetimi.** Eğitim + doğrulama arşivinde sistem başına 630, kalibrasyon arşivinde 84 grup dosyası beklenir.

# 8. Kısa yükleme örneği

Aşağıdaki iskelet S-b kayıtlarını süzer. Ayrıntılı ve sınanmış sürüm `ajan/ornek_yukleme.py` dosyasındadır; orada yalnız eğitim + doğrulama arşivi okunur.

```python
import glob
import numpy as np

KOK = "<açılan klasör>/ieee14_egitim_dogrulama"   # arşiv depo dışında açılır
for yol in sorted(glob.glob(f"{KOK}/runs/static_b_0411896d/records_g*.npz")):
    d = np.load(yol, allow_pickle=False)
    uygun = (d["feasible"] == 1) & (d["se_code"] == "ok")   # S-b süzgeci
    y = d["c_A"][uygun]                                      # etiket, girdi değil
    # girdi: yalnız izin listesindeki alanlar (feature_schema_1.3.0.json)
```

S-a kayıtlarında `feasible` alanı yoktur; süzgeç yalnız `se_code = ok` koşuludur. Alan türleri ve izin listesi için `ornek_yukleme.py` ve `ajan/sema/` dosyalarına bakın.

# 9. Sık hatalar

1. **`features_primary` aranıyor.** Ekip arşivlerinde `features_primary.npz` yoktur: kimliksiz ve test satırlarını içerir. Yerine `records_g<N>.npz` dosyaları kullanılır; aynı satırlar bütün alanlarıyla ve kimlikli olarak oradadır. Graf dosyaları bunların bir alt kümesini taşır. `records_g<N>.npz` dışa aktarılmayan kayıtları da taşır (S-b 129.600; dışa aktarılan IEEE14'te 115.262, IEEE39'da 116.800). Model girdisi için `feasible = 1` $\wedge$ `se_code = ok` süzgeci ve izin listesi uygulanır.
2. **Yasak alanlar girdi yapılıyor.** `records_g<N>.npz` kâhin ve etiket alanlarını da taşır: gerçek durum, gürültüsüz ölçüm, saldırı vektörü `a`, `c_A`, `mask_true`, `attack_family`, `feasible`, `stealth_pass`, `record_id`, `group_id`, `split` ve benzerleri. Girdi yalnız şemadaki izin listesindeki alanlar olabilir (IEEE14'te 12 alan); listede olmayan her alan yasak sayılır. DSA etiket alanları (`y_star`, `cct_lo`, `cct_hi`, `margin`, `crit_gen`, ...) de girdi değildir.
3. **`changed_buses` ve IEEE14 `stealth_pass` yanlış okunuyor.**
   - `changed_buses` sayısal kalıntı içerir ve REF'i dışlar. Bara etiketi için `labels_loc_*` içindeki `y_target` / `y_changed` kullanılır.
   - IEEE14'te `stealth_pass` kanal sayısına göre ayarlanmamıştır: temiz kayıtların %18,5'i de testi geçemez ve sinsi saldırıların geçme oranı $\approx$ %81,5'tir. Sinsilik katmanı olarak okunurken bu taban birlikte verilir. IEEE39'da sinsilik için `stealth_pass_cal` kullanılır.
4. **Maske kısa yolu.** `mask_avail` doluluğu tek başına sınıf önselini yaklaşık 50 puan kaydırır: eğitimde D1/D2/D3 dışındaki ailelerde maske tamdır. Eğitimde pozitif payı D1, D2, D3 kümesinde IEEE14'te %33,4, öteki ailelerde %83,4'tür (IEEE39'da %33,8 ve %83,7). DoS altındaki sonuçları «yalnız maske» taban çizgisiyle birlikte verin; tam maskeli altkümeyi ayrıca raporlayın.
5. **D1/D2 pozitif sayılıyor.** D1 ve D2 salt kayıp kayıtlarıdır: `c_A = 0` ve `dos = 1`, yani **negatif sınıftadırlar**. Ama «temiz» değildirler: temiz kayıt `c_A = 0` ve `dos = 0` olandır ve %5 yanlış alarm eşiğini belirleyen küme yalnız temiz kayıtlardır. D3 `c_A = 1` ve `dos = 1` taşır.
6. **Gürültü kopyaları bağımsız sayılıyor.** Her noktadan 4 gürültü örneği alınır ve aynı etiketi taşır. İstatistikler ve bölmeler grup düzeyinde yapılır; satır düzeyinde bölme sızıntı yaratır.
7. **İki sistem karıştırılıyor.** IEEE14 ve IEEE39 ayrı bölme haritası kullanır ve birleştirilmez. Sistemler arası tespit edilebilirlik karşılaştırması yapılmaz.
8. **IEEE39 şema ve etiket tuzakları.** Dinamik şema 4, statik şema 3 $\kappa$ listeler; $\theta_s$ = 200 ms ikincil etiketi yalnız Line_17@10'da bilgilidir; birincil etiket iki kritik makineye (30 ve 32) dayanır.
9. **Model sonucu beklenmesi.** Ekip arşivlerinde model sonucu yoktur. Kısıtlı klasördeki depo arşivi ve yerel ekler, M1-a'nın (yalnız doğrulama bölmesinde; ön sonuç) ve A6 taban çerçevesinin [E] koşu çıktılarını ham kayıt olarak taşır; bu belgeler model sonucu iddia etmez. M1-b'nin gerçek koşusu yapılmamıştır; kuru koşu ve kod sınaması çıktıları kısıtlı klasördedir (git'te izlenenler depo arşivinde, izlenmeyenler yerel eklerde).

# 10. Özet kural listesi

- Test yok; kalibrasyon M1'de açılmaz; paket yeniden dağıtılmaz.
- Arşivleri depo dışında açın; SHA-256 ve manifest ile doğrulayın.
- Girdi için izin listesi; satır süzgeci `feasible = 1` $\wedge$ `se_code = ok`.
- **Ayrım erişim denetimi değildir; paket ekip içidir, yeniden dağıtılmaz; lisans seçilmemiştir.**
