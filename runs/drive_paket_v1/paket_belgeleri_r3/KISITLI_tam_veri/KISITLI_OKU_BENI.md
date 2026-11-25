# KISITLI_tam_veri: önce bunu okuyun

**Bu klasörü ekip çalışmasında açmayın.** Bu klasör yalnız proje yürütücüsü içindir.

## İçerik

Klasörde beş zip vardır. Üçü özel GitHub release'lerindeki kanonik veri arşivleridir ve değiştirilmemişlerdir (Paket kartı §2, karar A-D1). İkisi, kullanıcı kararıyla [K, 23 Kasım 2026] eklenen depo arşivi ve yerel eklerdir (Paket kartı §8):

| Dosya | Kaynak | Ne içerir |
|---|---|---|
| `ieee14_v2.zip` | release `data-ieee14-v2` | IEEE14 S-a, S-b, graf ve Z1 dosyaları; bütün bölmeler, test dahil |
| `ieee39_v1_core.zip` | release `data-ieee39-v1` | IEEE39 kilitleri, dinamik koşular, S-a39, L-val, graf, Z1, katman, birleştirme (`ieee39_join_v1`), `ieee39_combined_v1` ve geçersiz kılınmış eski S-a39 klasörü; bütün bölmeler, test dahil |
| `ieee39_v1_static_b.zip` | release `data-ieee39-v1` | IEEE39 S-b39; bütün bölmeler, test dahil |
| `depo_tam_98832b87.zip` | commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e` | Commit'te git ile izlenen bütün dosyalar: IEEE14 dinamik dosyaları (`runs/full_v1/`, `runs/full_v1_ext_1342feda/`, `runs/combined_v1/`), `on_kayit/`, kod, raporlar, `kaynaklar/` ve bayat `TEKNIK_RAPOR.pdf`. Arşiv kökü `depo_tam/`; `git archive` çıktısıdır, değiştirilmemiştir |
| `yerel_ekler.zip` | yerel dosyalar | Yalnız yerelde duran dosyaların §8.3 Y sınıfındakileri (1.784; paket üretim klasörü, eski zip ve release zip kopyaları hariç; kesin sayı manifestte). Arşiv kökü `yerel_ekler/`; bayt eşit kopyalardır, depo göreli yollar korunur |
| `SHA256SUMS.txt` | | Beş zip'in SHA-256 değerleri (beş satır) |

`depo_tam_98832b87.zip` dosya adı, commit kimliğinin ilk 8 hanesini taşır (`depo_tam_98832b87.zip`). Commit kimliği paket manifestinde (`ajan/manifest.json`) yazılıdır.

## Depo arşivi ve yerel eklerin içeriği

- **Yerel ekler (1.784 dosya; kesin sayı manifestte) şunları kapsar:** koşu günlükleri, L-val kuru koşu çıktıları, A6 OOF skorları ve geçici sınama, smoke, codetest ve kuru koşu klasörleri.
- **Geçici sınama klasörleri.** Bunların bir kısmına dondurulmuş kilitler ve veri kartları SHA ile atıf yapar. Örnek: `runs/graph_codetest_ca53d953/report.json` G-T3 kanıtıdır (IEEE14 veri kartı §3.2).
- **A6 çıktıları** (`runs/ieee14_baseline_v1/oof_t*.npz`, `runs/ieee39_baseline_v1/` altındakiler) keşif niteliğindedir [E] ve yalnız eğitim OOF skorlarıdır. 17 Kasım 2026 kararıyla release dışında bırakılmışlardı; v0.4 kararıyla yalnız bu kısıtlı klasöre girerler.
- **Üçüncü taraf belgeler.** Depo arşivindeki `kaynaklar/` belgeleri yalnız proje içi kullanım içindir ve yeniden dağıtılmaz.
- **`TEKNIK_RAPOR.pdf`** depo arşivinde bayattır; markdown sürümü (`TEKNIK_RAPOR.md`) esastır.
- **Hijyen.** Bu klasör test ve kalibrasyon verisi taşır; yerel eklerde hijyen süzmesi yapılmaz. Dosyalar paket üretiminde yalnız kopyalanır ve hash'lenir, içerikleri ayrıştırılmaz; denetim girdileri yalnız bayt eşitliği için okur.

## Yol kümeleri ve birleştirme

Üç kaynağın yol kümeleri ayrıktır: release arşivlerinin dosya listeleri, commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e` ağacı (depo arşivi) ve yerel ekler. Önekler (`depo_tam/`, `yerel_ekler/`) çıkarılınca üçü tek bir çalışma ağacında birleştirilebilir. Kanonik kurulum depodaki `DATA_MANIFEST.md` yordamıdır.

## Bu klasörde olmayanlar

- Eski `ieee14_static_v1.zip` (ve `.sha256` dosyası): içeriği `ieee14_v2.zip` içinde aynı SHA'larla vardır (IEEE14 veri kartı §7).
- Release zip'lerinin yerel kopyaları: üç release zip'i zaten bu klasördedir.
- Paketin kendi üretim klasörü `runs/drive_paket_v1/`: izlenen kısmı depo arşivindedir.
- Depo dışındaki eski çalışma klasörleri ve kopyalar girmez; kapsam yalnız bu depodur. Kitap bölümü ayrı kapsamdır.

Kartın beklenen sayıları (üretimde kesin sayılar manifestte yazılır): yalnız yerelde duran 1.903 dosyanın 1.784'ü yerel eklere girer; 116'sı (paket üretim klasörü ve eski zip) ve 3'ü (release zip kopyaları) dışarıda kalır (Paket kartı §8.3).

## Kurallar

1. **Test bölmesi.** Test bölmesi bir kez ve yalnız ön kayıttan sonra açılır (depo `AGENTS.md`, kural 1). O zamana kadar test için sayım dışında hiçbir istatistik hesaplanmaz.
2. **Kalibrasyon bölmesi.** M1 aşamasında açılmaz.
3. **Kim açar.** Ekip çalışması bu klasörü açmaz; `SHA256SUMS.txt` karşılaştırmasını yürütücü yapar (release SHA değerleri veri kartları §7 ile aynıdır). Paket üretimi bu zip'leri yalnız yazar ve hash'ler. Denetim (Paket kartı §8.5, D8a–D8b) depo arşivi ve yerel ekler girdilerini yalnız bayt eşitliği için okur, içeriklerini ayrıştırmaz; release zip'leri yalnız hash'lenir. Arşivleri yalnız proje yürütücüsü açar: test için ön kayıttan sonra bir kez; kalibrasyon için M1 dışında, güven skoru kalibrasyonu aşamasında.
4. **Nereye açılır.** Bu arşivleri ekip arşivlerinin açıldığı klasöre ya da ekip çalışma ağaçlarına açmayın. Release zip'leri için kanonik kurulum `DATA_MANIFEST.md` yordamıdır (commit `98832b878f2472682ecd6e1ba46f9dfc12f0f34e`'in temiz klonunun köküne `unzip -n`). Depo arşivi bu klonun karşılığıdır; yerel ekler `yerel_ekler/` öneki çıkarılarak aynı köke açılır (yol kümeleri ayrıktır).
5. **Paylaşım.** Paket ekip içidir ve yeniden dağıtılmaz; lisans seçilmemiştir. Bu ayrım bir hijyen yardımcısıdır, erişim denetimi değildir. Bu klasör ekip Drive'ında paketin geri kalanıyla aynı erişimle durur; ayrı bir erişim kısıtı yoktur. Hijyen yalnız bu kurallara dayanır: ekip üyeleri ve ajanlar bu klasörü açmaz.
