# IEEE39 sözleşmesi değişikliği S5: süreç ve bellek kuralı (3 Kasım 2026)

**Dayanak:** kullanıcı kararı (3 Kasım): "11 GB ayıramam; en fazla 6 GB gerekecek şekilde düzenle ve çalıştır."
**Değişen madde:** `on_kayit/IEEE39_VERI_SOZLESMESI.md` §9 süreç kuralı (ve §2.1 S3). Sözleşmenin başka maddesi değişmez.

**Ölçüm [S, 3 Kasım, ANDES ortamı, TDS yok]:** `import gen_core39` sonrası süreç başına commit varsayılan BLAS iş parçacığıyla 3,19 GB, `OPENBLAS/OMP/MKL_NUM_THREADS = 1` ile 0,16 GB; RSS her iki durumda ≈ 0,2 GB. 2 Kasım'daki ≈ 3 GB/süreç gözleminin nedeni çok iş parçacıklı BLAS tamponlarıdır.

**Yeni kural:**
- `code_test39.py` ve `full39.py` numpy içe aktarılmadan önce BLAS iş parçacığını 1'e sabitler (işçiler bu ortamı devralır).
- nproc = min(4, ⌊(boş commit − 2 GB) / 1 GB⌋, ⌊(fiziksel RAM − 4 GB) / RSS⌋, --nproc); RSS varsayılanı 1 GB. En kötü durumda 2 + 4 × 1 = 6 GB.
- < 2 ise koşu başlamaz; koşu sırasında boş commit < 2 GB olursa `full39` durur (değişmedi).
- Kod sınamasında ölçülen `max_worker_rss_gb` pilotta `--rss-gb` olarak kullanılır.

**Etki:** süreç sayısı 6 yerine en çok 4; süre ≈ 1,5 kat uzar (dinamik tam üretim kestirimi ≈ 40 sa → ≈ 60 sa, ölçülmedi). Bilimsel kurallar değişmez. BLAS iş parçacığı sayısı küçük matrislerde sonuçları değiştirmemelidir; kod sınamasının gerileme karşılaştırması (`regress39.py`, eski koşu varsayılan iş parçacığıyla) bunu bit düzeyinde sınar.
**Gate:** değişiklik koşu sonrası bağımsız denetim ve gate'te ayrıca değerlendirilir (kullanıcı koşunun hemen başlatılmasını istedi).
