# IEEE39 sözleşmesi değişikliği S5a: S5'in gerileme kanıtına etkisi (3 Kasım 2026)

**Durum:** yürürlükte. Kullanıcı kabulü (3 Kasım, "Evet, kabul"); bağımsız denetim/gate önerisi (D1 gate, BLOCK yalnız bu kayıt için). S5 de bu kayıtla gate'ten geçmiş sayılır (bellek kuralı denetimde sağlam bulundu).

**Olgu [S]:** IEEE39 kod sınaması v2 (`runs/ieee39_codetest_v2/`; `all_pass = true`, 329 TDS, `audit_raw39` PASS) ile v1 (`runs/ieee39_codetest_v1/`) karşılaştırmasında (`regress39.py`, `regress39.json` SHA `8df03e3e…`) bütün zorunlu karşılaştırmalar bit düzeyinde aynıdır (T13 statik, bölme, statik testler, S1 CCT 24/24, flat 6/6, refine 1/1, rapor girdileri), **yalnız dışa aktarılan `r_N` sütunu farklıdır** (birincil 8.863/10.032 öğe, en büyük mutlak fark 2,95e-9, göreli 1,24e-9; ikincil 2.960/3.344, 1,16e-9). `x_hat`, `r`, `J`, `z`, `iters`, etiketler ve bütün test sonuçları aynıdır. `regress39.py` hükmü FAIL olarak kaydedilmiş kalır; betik gevşetilmez.

**Neden [S, bağımsız denetim deneyi, TDS yok]:** `gen_core39.wls` içindeki Ω = diag(1/W) − H·G⁻¹·Hᵀ hesabı çok sağ taraflı BLAS çözümüdür; iş parçacığı sayısı yuvarlama sırasını değiştirir. Aynı çekirdek ve saklı z ile: iş parçacığı = 1 → v2 ile 48/48 ve 16/16 birebir; varsayılan iş parçacığı → v1 ile birebir. A10 değişikliği statik yolu etkilemez. Deney: `scratchpad/gate_ct39v2/rn_threads.py` (`4b922012…`).

**Kural:**
1. §4.1 madde 3'ün (gerileme kanıtı) istisnası: v1 (varsayılan BLAS iş parçacığı) ile v2 (BLAS iş parçacığı = 1) arasındaki ≤ 1e-8 göreli `r_N` farkı, yukarıdaki deneyle ortama atfedildiği için kabul edilir. Diğer bütün zorunlu karşılaştırmalar bit düzeyinde aynı olmalıdır (sağlandı).
2. **v2, BLAS iş parçacığı = 1 ortamı için yeni gerileme temelidir.** Sonraki bütün IEEE39 koşuları (pilot, tam üretim, statik adım) iş parçacığı = 1 ile koşar ve bu temelle karşılaştırılır.
3. Pilottan önce (kod gate'iyle): iş parçacığı değeri `setdefault` yerine zorla `'1'` yapılır ya da farklıysa koşu durur; etkin değer `manifest.json`'a yazılır ve sürdürmede karşılaştırılır; işçi commit'i (`private`) de örneklenir; `full39.py` başlık yorumu yeni kurala ve 120 gruba göre düzeltilir.
