---
title: "Drive paketi v1: Oku beni"
date: "23 Kasım 2026"
lang: tr
---

# Bu paket nedir?

Bu paket, TÜBİTAK 1001 İP-2 ön analizi (proje no. 126E431) için ANDES 2.0.0 ile üretilmiş iki veri kümesinin (IEEE14 ve IEEE39) proje ekibinin ortak Drive klasörüne konan sürümüdür. Veri kümeleri üç iş içindir: dinamik güvenlik değerlendirmesi (DSA), yanlış veri enjeksiyonu (FDIA) tespiti ve ölçüm kaybı (DoS) altında durum kestirimi (Veri kartı §1).

Paket belgeler ile veriden oluşur. Belgeler alan bağlamını ve veri kümelerini anlatır; veri ise iki ekip arşivi olarak gelir: eğitim + doğrulama ve ayrı bir kalibrasyon arşivi. Test grupları ekip arşivlerinde yoktur. Ekip arşivlerinde model sonucu yoktur. Kısıtlı klasördeki depo arşivi ve yerel ekler, M1-a'nın (yalnız doğrulama bölmesinde; ön sonuç) ve A6 taban çerçevesinin [E] koşu çıktılarını ham kayıt olarak taşır; bu belgeler model sonucu iddia etmez. M1-b'nin gerçek koşusu yapılmamıştır; kuru koşu ve kod sınaması çıktıları kısıtlı klasördedir (git'te izlenenler depo arşivinde, izlenmeyenler yerel eklerde).

**Ayrım erişim denetimi değildir; paket ekip içidir, yeniden dağıtılmaz; lisans seçilmemiştir.**

# Klasör düzeni

```
drive_paketi_v1/
  00_OKU_BENI.pdf / .md           bu dosya
  01_ALAN_BAGLAMI                 alan bağlamı, ön bilgi gerekmez
  02_IEEE14_VERI_KUMESI           IEEE14 veri kümesi
  03_IEEE39_VERI_KUMESI           IEEE39 veri kümesi
  04_KULLANIM_VE_HIJYEN           kullanım, hijyen, doğrulama, sık hatalar
  ajan/                           ajan belgeleri, manifest, şemalar, örnek yükleme
  veri/                           dört ekip arşivi + SHA256SUMS.txt
  KISITLI_tam_veri/               release arşivleri, depo arşivi, yerel ekler; yalnız yürütücü (proje yürütücüsü) açar
```

`veri/` altında dört arşiv vardır: `ieee14_egitim_dogrulama.zip`, `ieee14_kalibrasyon.zip`, `ieee39_egitim_dogrulama.zip`, `ieee39_kalibrasyon.zip`. `KISITLI_tam_veri/` içinde beş zip vardır: üç release arşivi, commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`'teki git dosyalarının tamamını taşıyan depo arşivi (`depo_tam_98832b87.zip`) ve yalnız yerelde duran dosyaların Paket kartı §8.3 Y sınıfındakileri (1.784; paket üretim klasörü, eski zip ve release zip kopyaları hariç; kesin sayı manifestte) için `yerel_ekler.zip`. Test dahil tam veriyi yalnız yürütücü açar (ayrıntı `04_KULLANIM_VE_HIJYEN`).

# Nereden başlanır?

1. Alan bilginiz sınırlıysa `01_ALAN_BAGLAMI` ile başlayın: dinamik güvenlik, durum kestirimi ve FDIA önce sezgiyle, sonra tanımla anlatılır.
2. Çalıştığınız sistemin belgesini okuyun: `02_IEEE14_VERI_KUMESI` ya da `03_IEEE39_VERI_KUMESI`. Bilinen sınırlar bölümü atlanmamalıdır.
3. Arşivleri açmadan önce `04_KULLANIM_VE_HIJYEN` dosyasını okuyun: arşivler depo içine açılmaz, SHA-256 doğrulaması yapılır.
4. Bir ajan (yapay zekâ çalışanı) kullanıyorsanız ona `ajan/AJAN_REHBERI.md` dosyasını verin.

# Üç hijyen kuralı

1. **Test yok.** Test grupları ekip arşivlerine girmez. Test bölmesinde sayım dışında hiçbir istatistik hesaplanmaz; test, ön kayıttan sonra yalnız bir kez açılır (depo `AGENTS.md`, kural 1).
2. **Kalibrasyon ayrı.** Kalibrasyon bölmesi yalnız güven skoru kalibrasyonu içindir, modellemenin sonunda kullanılır ve M1'de açılmaz. Bu yüzden ayrı bir arşivdedir (`ieee14_kalibrasyon.zip`, `ieee39_kalibrasyon.zip`). Açmadan önce yürütücüye danışın.
3. **Yeniden dağıtım yok.** Paket ekip içidir. Drive dışına kopyalamayın, üçüncü kişilerle paylaşmayın. Lisans seçilmemiştir; hiçbir veri kamuya açık yayımlanmamıştır (Veri kartı §8).

# Sürüm ve kaynak

| Öğe | Değer |
|---|---|
| Paket | Drive paketi v1; belgeler 23 Kasım 2026 |
| Paket kartı | `plan_taslak/DRIVE_PAKETI_KARTI.md` v0.4.2 (manifestin `kart` alanı üretici sabiti nedeniyle v0.4.1 yazar; `docs/DURUM.md` 23 Kasım) |
| Veri kartları | `VERI_KARTI_IEEE14.md` ve `VERI_KARTI_IEEE39.md`, v1.2 (19 Kasım 2026) |
| Release etiketleri | `data-ieee14-v2` ve `data-ieee39-v1` (özel GitHub release'leri) |
| Kaynak commit | `98832b878f2472682ecd6e1ba46f9dfc12f0f34e` |

Kanonik veri iki yerdedir: özel GitHub release'leri ve commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`'te git ile izlenen dosyalar. Ekip arşivleri bu verinin süzülmüş bir alt kümesidir: test grupları ekip arşivlerine girmez, kalibrasyon ayrı arşivdedir ve X sınıfı bazı dosyalar (ör. `features_primary.npz`, raporlar, kilitler) hiçbir ekip arşivine girmez. Karışık dosyalar süzülmüş türev olarak gelir ve kanonik dosyalarla bayt eşit değildir. `KISITLI_tam_veri/` üç release arşivini değiştirilmeden, commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`'teki git dosyalarının tamamını (IEEE14 dinamik dosyaları, `on_kayit/`, kod ve raporlar dahil) `depo_tam_98832b87.zip` içinde ve yalnız yerelde duran dosyaların Paket kartı §8.3 Y sınıfındakileri (1.784; paket üretim klasörü, eski zip ve release zip kopyaları hariç; kesin sayı manifestte) `yerel_ekler.zip` içinde taşır (Paket kartı §2, §8).

# İletişim

Sorular ve kalibrasyon ya da kısıtlı klasör istekleri için: Drive klasörünün sahibi.
