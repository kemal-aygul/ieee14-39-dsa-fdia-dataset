# IEEE14 / IEEE39 DSA–FDIA–DoS veri kümesi üretim hattı

TÜBİTAK 1001 İP-2 (proje no. 126E431) ön analiz çalışması. ANDES 2.0.0 ile üretilen, **dinamik güvenlik değerlendirmesi (DSA)**, **yanlış veri enjeksiyonu (FDIA)** ve **ölçüm kaybı (DoS)** çalışmaları için iki veri kümesinin (IEEE14 ve IEEE39) tanımları, kodu, kilitleri ve kanıt koşuları.

> **Gizlilik:** Bu repo **özel (private)** tutulmalıdır. `kaynaklar/` altındaki üçüncü taraf belgeler (PJM, ENTSO-E, SEL, mevzuat, rehber metni) yalnız proje içi kullanım içindir; yeniden dağıtılmaz.

## Durum (14 Kasım 2026)

| Bileşen | Durum |
|---|---|
| IEEE14 dinamik adım | **Bitti, kilitli** — 120 grup, 3.600 nokta, κ1 CCT etiketleri (θ = 250 / 200 ms) |
| IEEE14 S-a (temiz ölçüm + WLS durum kestirimi) | **Bitti, kilitli** — 14.400 kayıt |
| IEEE14 S-b (FDIA ve DoS türevleri) | **Bitti, kilitli** — 129.600 kayıt (dışa aktarılan 115.262) |
| IEEE14 M1-a (temiz öğrenilmiş DSA) | Koşu kartı dondu; 4 Kasım'da yalnız eğitim/doğrulama bölmeleriyle koşuldu (test ve kalibrasyon açılmadı); sonuçlar ön sonuçtur, kesin yargı M2-c'dedir (`docs/DURUM.md`, 4 Kasım) |
| IEEE39 sözleşmesi ve pilot | Sözleşme dondu (120 grup); pilot yapıldı (7.045 TDS), κ kümesi (3 κ) ve S* dondu (sapma kaydı P1) |
| IEEE39 dinamik adım | **Bitti, kilitli** — ana ve ek koşu (51.582 + 51.734 TDS), 120 grup, 3.600 nokta; L-val geçti |
| IEEE39 statik zincir (S-a39, S-b39) | **Bitti, kilitli** (sürüm8 `88d748d4`) — 14.400 ve 129.600 kayıt (dışa aktarılan 116.800); veri git dışı; Release `data-ieee39-v1` |
| Graf eki (G) | **Bitti, kilitli** — IEEE14 ve IEEE39 |
| Z1-a sızıntı denetimi | **Bitti, kilitli, iki sistemde geçti** |
| Z1-c yerelleştirme etiketleri | **Bitti, kilitli** — IEEE14 ve IEEE39 |
| Z1-b değerlendirme katmanları | **Bitti, kilitli** — IEEE14 ve IEEE39 |
| Z1-d A4 birleştirme tablosu | **Bitti, kilitli** — IEEE14 ve IEEE39 |
| Z1-d A5 veri kartları | **Bitti**: olgu denetimi ve belge gate'i geçti; sürümlü, dondurulmaz; v1.1 (17 Kasım) dağıtım ve doğrulayıcı satırlarını günceller; v1.2 (19 Kasım) bağımsız veri incelemesinin iddia sınırlarını ekler (§5.3): [`VERI_KARTI_IEEE14.md`](VERI_KARTI_IEEE14.md), [`VERI_KARTI_IEEE39.md`](VERI_KARTI_IEEE39.md) |
| Z1-d A6 taban skor çerçevesi | Taban kartı gate'ten geçti ve donduruldu (`on_kayit/Z1D_TABAN_KARTI.md`, 14 Kasım); kod ve koşu henüz tamamlanmadı (koşular A5 kapandıktan sonra yapılır) |
| IEEE39 öğrenilmiş DSA (M-39), IEEE14 M1-b ve M2 | Yapılmadı (IEEE39 için M-39 sözleşmesi yok) |

**Başlangıç için:** [`TEKNIK_RAPOR.md`](TEKNIK_RAPOR.md) ([PDF](TEKNIK_RAPOR.pdf)) — dinamik benzetimlerden veri yapısına ve modelleme planına kadar bütün çalışmanın akıcı anlatımı.

Ayrıntılı günlük: [`docs/DURUM.md`](docs/DURUM.md). Ayrıntılı veri anlatımı: [`VERI_URETIMI_VE_REHBER.md`](VERI_URETIMI_VE_REHBER.md).

## İddia sınırları

- IEEE14 sonuçları **tek kritik makineli IEEE14** içindir (tek arıza κ1 = Line_1@1, θ = 250 ms); etiket büyük ölçüde slack P ile ayrılır (B2 sınırı).
- IEEE39 sonuçları **ANDES ieee39 varyantı** içindir; MATPOWER `case39` ile eşdeğer değildir (`runs/ieee39_ba3/`).
- σ değerleri pratik kılavuz düzeyindedir (standarttan türetilmedi).
- İki küme ayrıdır, birleştirilmez; sistemler arası tespit edilebilirlik iddiası yapılmaz.
- **Test bölmelerinden sayım dışında hiçbir istatistik hesaplanmadı.** Test bölmesi modelleme sonunda, ön kayıttan sonra bir kez açılacaktır.

## Klasör haritası

| Yol | İçerik |
|---|---|
| `on_kayit/` | **Dondurulmuş** belgeler (tanımlar, ekler, sözleşmeler, koşu kartları), analiz kümesi kilitleri, bölme dosyaları, dondurma kayıtları. Değiştirilmez |
| `generator/` | Üretim, denetim ve sınama kodu (§ aşağıda). Çekirdekler `gen_core.py` ve `gen_core39.py` değiştirilmez |
| `runs/` | Kanıt koşuları: kilitli üretim çıktıları, kod sınamaları, pilot, fizibilite, kuru çalıştırmalar |
| `plan_taslak/` | Planlar ve taslaklar (dondurulmuş kopyaları `on_kayit/` altında) |
| `kaynaklar/` | σ, θ ve case39 kaynak arşivleri (SHA'lar: σ `SHA256SUMS`, θ `KAYNAK_KAYDI.md`) |
| `exploration/` | Eklerde atıf yapılan C3 ölçüm betikleri, rehber metni, keşif kayıtları (kanıt değil) |
| `docs/` | Durum günlüğü, ML deney sözleşmesi |
| kök `*.md`, `feature_schema*.json` | Master plan, tarihsel tanım ve fizibilite belgeleri, özellik şemaları (kod bunlara göreli yolla bakar) |

**Önemli:** Klasör ve dosya adları kilitlerdeki göreli yollara bağlıdır. **Yeniden adlandırmayın, taşımayın, kilitli dosyaları düzenlemeyin.**

## Kurulum

İki ayrı Python 3.12 ortamı gerekir (ANDES ortamında scikit-learn yoktur, M1 ortamında ANDES yoktur):

```bash
python -m venv .venv-andes && .venv-andes/Scripts/pip install -r requirements-andes.txt
python -m venv .venv-m1    && .venv-m1/Scripts/pip install -r requirements-m1.txt
```

Sarmalayıcı `.sh` betikleri yorumlayıcı yollarını ortam değişkeninden alır:

```bash
export ANDES_PY="$PWD/.venv-andes/Scripts/python.exe"   # repo kökünde; Linux/Mac'te .../bin/python
export M1_PY="$PWD/.venv-m1/Scripts/python.exe"
export PYTHONIOENCODING=utf-8
```

**Bellek ve süreç kuralı:** IEEE39 koşuları BLAS iş parçacığını 1'e zorlar ve süreç sayısını boş commit'e göre seçer (`on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S5.md`); en kötü durumda ≈ 6 GB. Statik adımlar tek süreçtir. Aynı anda iki büyük koşu başlatmayın.

## Büyük veri

Büyük veri dosyaları GitHub sınırları nedeniyle repoda değildir. Her test sistemi kendi GitHub Release'iyle dağıtılır (özel depo; ayrıntı ve SHA'lar [`DATA_MANIFEST.md`](DATA_MANIFEST.md), 17 Kasım 2026 eki):

- IEEE14: [`data-ieee14-v2`](https://github.com/kemal-aygul/ieee14-39-dsa-fdia-dataset/releases/tag/data-ieee14-v2) (`ieee14_v2.zip`; S-a, S-b, graf ve Z1 büyük dosyaları).
- IEEE39: [`data-ieee39-v1`](https://github.com/kemal-aygul/ieee14-39-dsa-fdia-dataset/releases/tag/data-ieee39-v1) (`ieee39_v1_core.zip` + `ieee39_v1_static_b.zip`; kilitler, dinamik koşular, S-a39, S-b39, graf, Z1).

```bash
gh release download data-ieee14-v2 --repo kemal-aygul/ieee14-39-dsa-fdia-dataset --dir data_release
gh release download data-ieee39-v1 --repo kemal-aygul/ieee14-39-dsa-fdia-dataset --dir data_release
unzip -n data_release/ieee14_v2.zip; unzip -n data_release/ieee39_v1_core.zip; unzip -n data_release/ieee39_v1_static_b.zip
"$ANDES_PY" verify_locks.py      # yalnız standart kütüphane; çıkış 0 = her şey eşleşti
```

Arşivleri repo köküne `unzip -n` ile açın (`-n`: repodaki dosyaların üzerine yazmaz). IEEE39 kilitleri de arşivdedir; `generator/verify_locks39.py`, `verify_lock_graph.py` ve `verify_lock_z1.py` arşivler açıldıktan sonra çalışır. `verify_lock_graph.py` `a5e3f12f1575…` sürümünden itibaren denetim günlüğündeki mutlak yolları depo köküne eşler: temiz ağaçta ölçülen sonuç çıkış 0, `0 hata, 0 uyari` ve iki `NOT … depo kokune eslendi` satırıdır [S, 17 Kasım; `DATA_MANIFEST.md`]. Eski `abe386ba…` sürümü özgün yol dışında 494 `kaydetmemis` bulgusu veriyordu.

**Test hijyeni.** Arşivler val, cal ve test gruplarının kayıtlarını ve karma bölmeli dosyaları (`features_primary.npz`, `strata_ids.npz`, `join_table.npz`) içerir. Dağıtım test açılışı değildir: test ve cal dosyaları yalnız SHA doğrulaması için okunur; test bölmesinde sayım dışında istatistik hesaplanmaz, cal M1'de açılmaz; test yalnız ön kayıtlı tek açılışta (IEEE14 M2-c, IEEE39 M-39) açılır (`AGENTS.md` kural 1; `on_kayit/EK_S_STATIK_TEMIZ.md` §7).

**Arşiv gerektiren adımlar:** `generator/run_m1a_checks.sh` ve `code_test_m1a.py` (S-a `records_g*.npz` okur), M1-a koşusu, `static.py --stage b` (S-a kayıtlarını okur), kilitli S-a/S-b klasörlerinin `audit_static.py` ile yeniden denetimi. IEEE14 dinamik adım arşivsiz çalışır; IEEE39 adımları ve IEEE39 kilit doğrulayıcıları `data-ieee39-v1` arşivlerini gerektirir.

## Yeniden üretim (özet)

Her koşu kendi çıktı klasörünü yazar; `--approved` olmadan TDS (zaman alanı benzetimi) koşmaz. Bütün kararlar, durdurma kuralları ve kabul testleri `on_kayit/` altındaki belgelerdedir.

**IEEE14** (`on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md`, `EK_S_STATIK_TEMIZ.md`, `EK_Sb_SIBER_TUREVLER.md`):
```bash
cd generator
"$ANDES_PY" code_test12.py                       # dinamik adım kod sınaması
"$ANDES_PY" full.py --approved                   # ana 60 grup  → runs/full_v1/
"$ANDES_PY" full.py --ext --approved             # ek 60 grup   → runs/full_v1_ext_<sürüm8>/
"$ANDES_PY" audit_raw.py ../runs/full_v1         # bağımsız denetim
"$ANDES_PY" combined_report.py                   # birleşik rapor → runs/combined_v1/
bash run_static_checks.sh                        # statik kod sınaması + duman
"$ANDES_PY" static.py --stage a --approved       # S-a → runs/static_a_<sürüm8>/
"$ANDES_PY" static.py --stage b --approved       # S-b → runs/static_b_<sürüm8>/
"$ANDES_PY" audit_static.py ../runs/static_b_<sürüm8>
```

> **Bilinen sınır:** kilitli `runs/static_b_0411896d/manifest.json` S-a klasörünü eski çalışma klasörünün **mutlak yoluyla** (`static_a_dir`) kaydetmiştir; `audit_static.py` bu alanı okur. Bu kilitli klasörü başka bir makinede yeniden denetlemek kodda göreli çözüm gerektirir (kod gate'iyle yapılacak; henüz yapılmadı). Yeni koşular etkilenmez.

**IEEE14 M1-a** (`on_kayit/EK_M1a_KOSU_KARTI.md`): `bash generator/run_m1a_checks.sh m1_dsa_v1_dry_<ad>` (kuru koşu klasör adı "dry" içermelidir). Gerçek koşu için önce `on_kayit/EK_M1a_KOSU_ONAYI.json` onay eki yazılır (şema `generator/m1a_dsa.py` içinde `ANNEX_SCHEMA`).

**IEEE39** (`on_kayit/IEEE39_VERI_SOZLESMESI.md`, S5, S5a, `IEEE39_EK60_BAGLAYICILIK_KARTI.md`):
```bash
cd generator
"$ANDES_PY" code_test39.py --approved --out <ad>  # kod sınaması (≈ 350 TDS)
"$ANDES_PY" regress39.py ../runs/<ad>             # v2 temeline göre gerileme
"$ANDES_PY" audit_raw39.py ../runs/<ad>
"$ANDES_PY" full39.py --pilot --approved          # pilot (≈ 7.000 TDS)
"$ANDES_PY" full39.py --pilot --finalize-freeze --approved   # κ kümesi, S*, kritik makineler dondurulur
"$ANDES_PY" full39.py --full --approved           # ana 60 grup (ek 60 grup için --ext henüz yazılmadı)
```

## Repoda bulunmayan atıflar

Belgelerde geçen ama repoda olmayan yollar:
- `docs/PROJECT_STATE.md` → bu repoda [`docs/DURUM.md`](docs/DURUM.md). Kök `MASTER_PLAN.md`, `HANDOFF.md` ve üst klasördeki `AGENTS.md` → TÜBİTAK projesinin genel yönetim dosyaları (repo dışı). Bu reponun kendi `AGENTS.md` ve `CLAUDE.md` dosyaları repo kökündedir.
- `generator/v11/`, `generator/*.log`, zincir betikleri (`run_ext_chain.sh`, `run_smoke_then_full.sh`, `run_ext_resume_then_ct39.sh`, `run_codetest39_after_ext.sh`), `check_*.py`, `smoke_static.py`: tek seferlik işletim artıkları; eski çalışma klasöründe arşivde.
- `exploration/clf_smoke/` büyük çıktıları (`*.npy`, günlükler): keşif kaydı, kanıt değil; yalnız küçük kod ve metin dosyaları repoda.
- `exploration/s0_c3_olcum/chk7*.py` ve bazı kanıt JSON'ları (`audit.json`, `regress39.json`, `manifest.json`, `env_pip_freeze.txt`) eski mutlak yolları içerir; bunlar tarihsel kayıttır, değiştirilmez.
- Kaynak arşivleri: σ dosyalarının SHA'ları `kaynaklar/sigma/SHA256SUMS` (verify_locks denetler); θ dosyalarının SHA'ları `KAYNAK_KAYDI.md`'de (verify_locks denetlemez); case39 SHA'sı verify_locks'ta.

## Çalışma kuralları

[`AGENTS.md`](AGENTS.md): test hijyeni, kilitler, gate (bağımsız gözden geçirme) ve onay kuralları.
