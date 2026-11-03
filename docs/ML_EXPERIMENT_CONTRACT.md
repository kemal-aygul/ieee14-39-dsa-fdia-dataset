# Veri, simülasyon ve ML deney sözleşmesi

Bu kapı, hem ilerideki 1001 iş paketlerine hem deney gerektiren kitap bölümüne uygulanır. Faaliyete özgü protokol ayrı alt klasörde kaydedilir; burada bulunmayan veri, yazılım veya sonuç varmış gibi işlem yapılmaz.

1. **Ön kayıt:** Araştırma sorusu, yanlışlanabilir hipotez, karşılaştırma kolları, birincil/ikincil metrikler, kabul eşiği ve kapsam dışı iddialar deney başlamadan yazılır.
2. **Köken:** Şebeke dosyası, topoloji, çözüm türü (AC güç akışı / RMS / EMT), ölçüm modeli, tehdit/arıza üretimi, lisans, sürüm ve hash veya eşdeğer kimlik kaydedilir. Bir simülatörün dosyasının bulunması çalıştırılabilirlik kanıtı değildir.
3. **Veri ayrımı:** Aynı işletim profili, olay, zaman penceresi veya türetilmiş örnek eğitim, ayar, kalibrasyon ve kilitli son teste sızmaz. OOD testin neye göre OOD olduğu ve hangi bilgiyle tasarlandığı açıklanır. Son test model/hiperparametre/eşik seçimi için açılmaz.
4. **Karşılaştırma:** Fiziksel ve istatistiksel güçlü başlangıç yöntemleri, eklenen bileşenlerin çıkarıldığı ablation'lar, mümkünse aynı veri ve hesap bütçesiyle çalıştırılır. DoS, FDIA ve fiziksel arıza senaryoları doğru etiketlenir; bir saldırı türündeki sonuç diğerine taşınmaz.
5. **Fizik ve belirsizlik:** Ölçüm–durum dönüşümü, birimler, gözlemlenebilirlik, fiziksel kalıntı, bağımlı sözde ölçümlerin hata kovaryansı, belirsizlik kalibrasyonu ve ret/fallback davranışı uygun olduğunda ayrıca sınanır. Sayısal güvenlik garantisi test edilen sınırlarla kısıtlanır.
6. **Çalıştırma kapısı:** Kod/simülatör sürümü, rastgele tohum ve tekrar sayısı, donanım, bellek/zaman bütçesi, çıktı kökü, durdurma koşulu ve sorumlu belli olmadan büyük koşu başlatılmaz. Pahalı veya lisanslı çalışma için yetki ayrıca doğrulanır.
7. **Kanıt:** Ham çıktılar, başarısız koşular, günlükler, konfigürasyon, ölçüm birimleri ve analiz kodu korunur. Geliştirme alt kümesi, deneme koşusu veya yalnız görsel örnek nihai sonuç diye sunulmaz. Uygulayan kişi kritik son değerlendirmenin tek denetçisi olamaz.
