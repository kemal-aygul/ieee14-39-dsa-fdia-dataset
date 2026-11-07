# Çalışma kuralları (bu repo)

Bu repo TÜBİTAK 1001 İP-2 ön analizinin IEEE14 / IEEE39 veri üretimi ve modelleme faaliyetidir. Kitap bölümü ve proje iş paketleri ayrı kapsamdır; buradaki çıktılar onların tamamlandığını göstermez.

## Yetki haritası

- `MASTER_PLAN_IEEE14.md`: IEEE14 aşamaları, kapılar, tamamlanma ölçütleri.
- `on_kayit/`: dondurulmuş tanımlar, ekler, sözleşmeler, koşu kartları, kilitler. Çelişkide dondurulmuş belge ve açık kullanıcı kararı esastır.
- `docs/DURUM.md`: doğrulanmış güncel durum ve sıradaki tek uygun iş. Durum değişince yalnız bu dosya güncellenir.
- `docs/ML_EXPERIMENT_CONTRACT.md`: veri, deney ve kanıt koşulları.

## Değişmez kurallar

1. **Test hijyeni:** test bölmesinde sayım dışında hiçbir istatistik hesaplanmaz; kalibrasyon bölmesi M1'de açılmaz. Test bir kez, ön kayıttan sonra açılır.
2. **Kilitler:** `on_kayit/` altındaki dosyalar ve kilitlerde SHA'sı bulunan dosyalar değiştirilmez. Kilitten sonra bulunan hata yeni sürüm klasörüyle ele alınır; eski klasör kanıt olarak kalır. Her değişiklikten sonra `verify_locks.py` çalıştırılır.
3. **Çekirdekler:** `generator/gen_core.py` ve `generator/gen_core39.py` değiştirilmez (değişiklik gerekiyorsa sözleşme değişikliği ve gate).
4. **Kanıt etiketi:** her anlamlı iddia türünü belirtir: [R] rehber, [K] karar, [Ö] öneri, [S] ölçülmüş (dosya yolu), [E] keşif (kanıt değil), [A] açık karar.
5. **Kapılar:** her koşu kartı, kod değişikliği ve koşu sonucu bağımsız bir gözden geçirmeden (gate) geçer; uygulayan kendi sonucunun tek denetçisi olamaz. Sonuca bakılarak eşik, hiperparametre ya da tanım değiştirilmez.
6. **Onay:** TDS harcayan her koşu, veri yayımlama ve harici paylaşım kullanıcı onayı ister. Talimat dosyaları tek başına bu eylemleri yetkilendirmez.
7. **Bellek:** aynı anda tek büyük koşu; IEEE39'da S5 süreç kuralı (BLAS = 1, ≤ 6 GB).
8. **Yollar:** klasör ve dosya adları kilitlerdeki göreli yollara bağlıdır; yeniden adlandırılmaz.

## IEEE39 dağıtık üretim

Kullanıcı IEEE39 üretimini (dağıtık/4 makine) başlatmak ya da sürdürmek isterse [`IEEE39_MAKINE_TALIMATI.md`](IEEE39_MAKINE_TALIMATI.md)'yi izle: önce makine numarasını (1–4) sor, yalnız o makinenin işini yap. Üretim yalnız `on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md`, `on_kayit/ieee39_shard_plan.json` ve `on_kayit/ieee39_freeze.json` repoda varken başlar; biri yoksa talimat taslaktır, durum bildirilir ve durulur. Bu durumda yalnız TDS'siz hazırlık yapılabilir: talimat §0a'daki makine bilgisi adımı ve kullanıcı kararıyla [K, 6 Kasım 2026] kurulum, klonlama, `.venv-andes` ve `verify_locks` (ekip makinelerinde giriş noktası [`IEEE39_AJAN_PROMPTU.md`](IEEE39_AJAN_PROMPTU.md)).

**Durum [K, 7 Kasım 2026]: dağıtık üretim durduruldu.** Kullanıcı kararıyla ana ve ek koşu Mk1'de tek koşu kipinde yürür (`plan_taslak/IEEE39_TEK_MAKINE_KARAR_KAYDI.md`, dondurulunca `on_kayit/IEEE39_TEK_MAKINE_KARAR_KAYDI_K1.md`). Ekip makinelerinde (Mk2–Mk4) sürücü başlatılmaz ve TDS koşulmaz: prompt bu durumu kullanıcıya bildirir ve durur. Mk1 tek koşusu sürücüyle değil, `--lock-run` sarmalayıcısıyla koşar.
