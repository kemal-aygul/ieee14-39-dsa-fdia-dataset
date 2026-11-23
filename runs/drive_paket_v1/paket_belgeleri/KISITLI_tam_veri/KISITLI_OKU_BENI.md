# KISITLI_tam_veri: önce bunu okuyun

**Bu klasörü ekip çalışmasında açmayın.** Bu klasör yalnız proje yürütücüsü içindir.

## İçerik

Klasörde özel GitHub release'lerindeki kanonik veri arşivleri vardır; değiştirilmemişlerdir (Paket kartı §2, karar A-D1):

| Dosya | Release | Ne içerir |
|---|---|---|
| `ieee14_v2.zip` | `data-ieee14-v2` | IEEE14 S-a, S-b, graf ve Z1 dosyaları; bütün bölmeler, test dahil |
| `ieee39_v1_core.zip` | `data-ieee39-v1` | IEEE39 kilitleri, dinamik koşular, S-a39, L-val, graf, Z1 ve geçersiz kılınmış eski S-a39 klasörü; bütün bölmeler, test dahil |
| `ieee39_v1_static_b.zip` | `data-ieee39-v1` | IEEE39 S-b39; bütün bölmeler, test dahil |
| `SHA256SUMS.txt` | | Üç arşivin SHA-256 değerleri |

IEEE14 dinamik dosyaları (`runs/full_v1/`, `runs/full_v1_ext_1342feda/`, `runs/combined_v1/`) burada yoktur. Kanonik kaynakları, paket manifestinde (`ajan/manifest.json`) adı geçen commit'teki özel depodur.

## Kurallar

1. **Test bölmesi.** Test bölmesi bir kez ve yalnız ön kayıttan sonra açılır (depo `AGENTS.md`, kural 1). O zamana kadar test için sayım dışında hiçbir istatistik hesaplanmaz.
2. **Kalibrasyon bölmesi.** M1 aşamasında açılmaz.
3. **Kim açar.** Ekip çalışması, paket üretimi ve denetim bu arşivleri açmaz; onlar için tek izinli işlem `SHA256SUMS.txt` ile SHA-256 doğrulamasıdır (SHA değerleri veri kartları §7 ile aynıdır). Arşivleri yalnız proje yürütücüsü açar: test için ön kayıttan sonra bir kez; kalibrasyon için M1 dışında, güven skoru kalibrasyonu aşamasında.
4. **Nereye açılır.** Bu arşivleri ekip arşivlerinin açıldığı klasöre ya da ekip çalışma ağaçlarına açmayın. Kanonik kurulum depodaki `DATA_MANIFEST.md` yordamıdır: temiz bir klonun köküne `unzip -n` (var olan dosyanın üzerine yazmaz).
5. **Paylaşım.** Paket ekip içidir ve yeniden dağıtılmaz; lisans seçilmemiştir. Bu ayrım bir hijyen yardımcısıdır, erişim denetimi değildir. Drive'da bu klasörün izinlerinin yalnız yürütücüye açık tutulması önerilir.
