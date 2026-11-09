# IEEE14 ve IEEE39 veri kümelerine graf (GNN) gösterimi ekleme planı

**Durum:** taslak v0.1, 9 Kasım 2026, kök ajan. Gate'e girmemiştir.

**İstek.** Kullanıcı, 9 Kasım'da şunu istedi: "graf dosyalarının veri kümelerine eklenmesi için ne yapmamız lazım. 39 baralı sistemin işlemleri bittikten sonra onu da yapalım. planla". Bu belge o isteğin planıdır.

**Ne yapar, ne yapmaz:**
- Yalnız türetilmiş bir veri ürünü tanımlar. Kilitli kayıt dosyalarını, tanımları, eşikleri ve bölmeleri değiştirmez.
- Hiçbir koşuyu yetkilendirmez.
- TDS harcamaz: graf dosyaları mevcut kayıtlardan ve `constants.json`'dan dönüştürülür.

Kanıt etiketleri AGENTS.md kural 4'e göredir.

## 1. Bugün elimizde olan [S]

**Ağ grafı.** Her statik koşu klasöründe `constants.json` bulunur:
- IEEE14: `runs/static_a_0411896d/constants.json`.
- IEEE39: `static39.py:355-368` bunu S-a39'da yazacak.

İçeriği:
- `NB`, `NL`;
- dal uçları `F`/`T`;
- dal parametreleri `GHK`, `BHK`, `BH`, `TAP`, `PHI`;
- şöntler `SH_BUS`, `SH_G`, `SH_B`;
- bara türleri `PQ_BUS`, `PV_BUS`, `GEN_BUS`, `REF`, `ZI`;
- kanal eşlemesi `KIND` ve `RTU`;
- `LINE_IDX`.

**Kayıt başına sinyaller.** `records_g*.npz` dosyalarında:
- `z`, `sigma`, `mask_avail`, `x_hat`, `r`, `r_N`, `J`, `se_code`;
- `topology_id`: `base` ya da `n1:<hat>`;
- `record_id`, `split`.

Kanal sayıları:

| | IEEE14 | IEEE39 |
|---|---|---|
| Kanal | 92 | 229 |
| WLS kanalı | 82 | 209 |

**Kanal yapısı** (`KIND` sırasıyla):
- V, P, Q her bara için;
- Pf, Qf her dalın **başlangıç ucunda** (`F`);
- Pg, Qg generatör telemetrisi.

**Eksik olan.** Hazır bir graf dosyası yok. Kayıtlar düz vektör olarak saklanır.

## 2. Hedef ürün [Ö]

Sistem ve aşama başına yeni bir sürüm klasörü: `runs/<sistem>_graph_v1/`. Örnek adlar: `ieee14_graph_v1`, `ieee39_graph_v1`. Yalnız NumPy kullanılır; PyTorch Geometric isteğe bağlıdır.

| Dosya | İçerik |
|---|---|
| `graph_static.npz` | Sistemin sabit grafı.<br>• `edge_index` (2 × NL, yönlü F→T; GNN yükleyicisi ters yönü ekler)<br>• kenar özellikleri [GHK, BHK, BH, TAP, PHI]<br>• düğüm özellikleri: tür bayrakları PQ/PV/slack/ZI, şönt G/B<br>• `line_idx` |
| `graph_records_<aşama>_g<N>.npz` | Grup başına; kayıt dosyalarıyla aynı bölümleme.<br>• `record_id`<br>• düğüm sinyali `x_node` (NB × k): V, P, Q ölçümü, maske, σ, `x_hat` (θ, V), düğüm kalıntısı r_N<br>• kenar sinyali `x_edge` (NL × k): Pf, Qf, maske, σ, r_N<br>• generatör telemetrisi `GEN_BUS` düğümlerine ek sütun olarak<br>• `edge_active` (NL; `topology_id`'den: kesilen hat 0) |
| `graph_schema_1.0.json` | Sütun adları, birimler, izinli ve yasak alanlar.<br>Feature schema 1.3.0 / 1.3.0-39 ile aynı ilke: yalnız `allow` listesindeki alanlar. |
| `channel_map.json` | Her z kanalının (düğüm \| kenar, indeks, sütun) karşılığı. Dönüşüm iki yönlüdür ve kanıtlanır (G-T1). |
| `manifest.json`, `report.json`, `audit.json` | Kaynak kayıt ve kilit SHA'ları, kod SHA'sı, testler. |
| `pyg_loader.py` (isteğe bağlı) | NPZ dosyalarını `torch_geometric.data.Data` nesnelerine çevirir. Bu dosya veri değil kod olduğu için kod gate'inden geçer. |

**Etiketler graf dosyalarına girmez.** DSA etiketi (y*, CCT), saldırı ailesi, hedef baralar ve `changed_buses` etiket ya da kâhin alanıdır. Bunlar mevcut etiket dosyalarında kalır ve `record_id` ile eşlenir. `z_clean`, `h_true`, `x_true`, `a`, `target_buses`, `changed_buses` hiçbir zaman graf girdisine konmaz; şema bunu yasak listesiyle zorlar.

## 3. Açık tasarım kararları

| # | Karar | Öneri [Ö] |
|---|---|---|
| G-A1 | **Dal ölçümleri yalnız başlangıç ucunda (Pf, Qf).** Kenar sinyali yönlü olur. | Yönlü kenar özelliği. Ters kenar aynı ölçümü işaretli taşımaz, yalnız maske taşır. |
| G-A2 | **N-1 kayıtlarında kesik hat.** `edge_active` = 0 olur. Kesik hattın Pf/Qf kanalının o kayıtta ne içerdiği dönüştürücü yazılmadan önce kod ve kayıt düzeyinde doğrulanır [E]. | Kenar grafta kalır, `edge_active` = 0 ve maske = 0. |
| G-A3 | **Normalizasyon.** | Graf dosyalarında ham değer saklanır. Normalizasyon istatistikleri yalnız eğitim bölmesinden hesaplanır ve ayrı bir `norm_train.json` dosyasına yazılır. Kalibrasyon ve test açılmaz (AGENTS kural 1). |
| G-A4 | **Hangi kayıtlar.** | Bütün S-a ve S-b kayıtları, `se_code` filtresi olmadan. Model kodu filtreyi kendisi uygular; IEEE14 `features_primary.npz` emsaline bakılır. |
| G-A5 | **GNN model kolu.** | Bu plan yalnız veriyi üretir. Bir GNN modeli test açılışında kullanılacaksa M2 (IEEE14) ya da M-39 ön kaydına yeni bir kol olarak girmelidir; girmezse sonucu keşif [E] sayılır. |

## 4. Testler (dönüştürücü kabul ölçütleri)

| Test | Ölçüt |
|---|---|
| G-T1 | Dönüşümün iki yönlülüğü. Graf → düz vektör, her kayıtta `z`, `sigma`, `mask_avail`, `r_N` için bit düzeyinde aynı. |
| G-T2 | Topoloji. Kayıtların %100'ünde `edge_active` `topology_id` ile tutarlı. N-1 hat kimliği `LINE_IDX` ile eşleşiyor. |
| G-T3 | Fizik tutarlılığı. Graf kenar parametreleriyle bağımsız kurulan h(x), `gen_core` `h` ile aynı (yalnız eğitim bölmesi, `x_true` kullanılmadan `x_hat` ile; fark < 1e-9). |
| G-T4 | Şema. Yasak alanların hiçbiri graf dosyalarında yok. İzinli liste eksiksiz. |
| G-T5 | Bölme. `record_id`'den bölme ve grup kaynak kayıtlarla aynı. Test için yalnız sayım yapılır. |
| G-T6 | Belirlenimcilik. İki bağımsız çalıştırma aynı SHA'ları üretir. |

## 5. Yönetişim ve kilit

- **Kod.** `generator/export_graph.py` yazılır. Ortak kodlu tek bir dosya iki sistemi `constants.json` üzerinden işler. Ardından:
  - kod gate'i;
  - kod sınaması: G-T1…G-T6, sentetik ve pilot eğitim verisiyle.
- **Üretim.** Her sistem için şu sıra izlenir:
  1. Kaynak kilitler doğrulanır (`verify_locks.py`, `verify_locks39.py`).
  2. Dönüştürücü çalışır.
  3. Bağımsız denetim yapılır.
  4. Sonuç gate'i.
  5. Yeni ek kilit yazılır: `on_kayit/analiz_kumesi_kilidi_<sistem>_ek_G.json`. Bu kilit kök kilidin ve Sa/Sb eklerinin SHA'larını taşır.
  6. Kaynak kilitler değişmez (AGENTS kural 2).
- **Onay.**
  - Koşu TDS harcamaz. Bu yüzden ayrı TDS onayı gerekmez, ama plan ve kart gate'i gerekir.
  - Veri yayımı ayrı kullanıcı onayı ister (AGENTS kural 6).
- **Boyut.** IEEE14 kayıtları ≈ 0,6 GB; graf dosyaları benzer ya da daha küçük olur [Ö]. Büyük dosyalar `.gitignore`'a eklenir. Manifest ve SHA'lar commit edilir (`DATA_MANIFEST.md` düzeni).
- **Veri kartı.** Yayın kontrol listesine (inceleme raporu D13) şunlar eklenir:
  - graf alan sözlüğü;
  - `channel_map`;
  - G-A1 ve G-A2 kararları;
  - DSA tarafında grafın neredeyse sabit olduğu (yalnız G = 1, taban topoloji);
  - dinamik zaman serisinin bulunmadığı.

## 6. Sıra ve zamanlama

| Adım | İş | Ne zaman | Süre [Ö] |
|---|---|---|---|
| G0 | Bu planın gate'i ve G-A1…G-A5 kullanıcı kararları | Hemen; TDS yok | — |
| G1 | `export_graph.py` + `pyg_loader.py` (claude-worker) → kod gate'i → kod sınaması | Ek koşu sürerken başlayabilir; yalnız E: ağacında, eğitim verisi ve sentetik veriyle | 0,5–1 gün |
| G2 | IEEE14 graf üretimi → denetim → sonuç gate'i → `_ek_G` kilidi | G1'den sonra. IEEE14 kilitleri hazır; koşu birkaç dakika sürer | < 1 sa koşu |
| G3 | IEEE39 graf üretimi → denetim → gate → `_ek_G` | **B4 (S-b39 kilidi) sonrasında**, kullanıcının isteğine uygun olarak | < 1 sa koşu |
| G4 | Veri kartı ve manifest güncellemesi; isteğe bağlı GNN ön kayıt kolu | G3 sonrası, yayın kontrol listesiyle birlikte | — |

**Not.** Kullanıcı "39 bitince" dedi. G0–G2 TDS'siz ve IEEE39 zincirinden bağımsızdır; erkene alınması kullanıcı kararıdır. Varsayılan olarak bütün G adımları B4'ten sonra başlar. **Kullanıcı kararı [K, 9 Kasım 2026]: "S-b39'dan sonra".** G0–G4 B4 sonrasına bırakıldı.

## 7. Kanıt sınırı

- Bu bir plan taslağıdır.
- Dosya biçimi ve süreler [Ö] kestirimdir.
- G-A2'deki kesik hat kanalının davranışı henüz doğrulanmamıştır [E].
