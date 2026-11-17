# IEEE14 tamamlama master planı

**Durum:** v0.3, 2 Kasım 2026. Gate turu 1: BLOCK (4 bulgu); turu 2: **PASS**. Turu 2'nin temizlik notları bu sürümde işlendi (S0 gate'i bunları da denetler). Kullanıcı kararları açık (§6). Ek, 17 Kasım 2026: §6.2'ye A-M1-1/-8/-9 kullanıcı kararı bloğu eklendi (yalnız karar kaydı; plan gövdesi değişmedi).
**Kapsam:** IEEE14 veri kümesinin statik türev adımı (Aşama S) ve rehber v3.1'in 5–12. adımları (Aşama M1, M2), raporlama (Y). **IEEE39 bu planın dışındadır** (kullanıcı kararı, 2 Kasım).
**Yetki sırası:**
- Bu plan proje kökündeki `MASTER_PLAN.md`'nin yerine geçmez; bu faaliyet klasörünün çalışma planıdır. O belgedeki kapıların geçildiğini iddia etmez.
- Dondurulmuş `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` (SHA `1f5ce8d0…`) değiştirilmez. Yeni kurallar, gate'ten geçen ek sözleşmelerle eklenir.
- Çelişkide sıra: v1.3 → bu plan → bileşen sözleşmeleri.

**Bileşen sözleşmeleri.** Kullanıcı isteğiyle üç Fable alt ajanı yazdı; kök ajan doğruladı. Her dosya kendi alanında ayrıntılı sözleşmedir; bu plan onları bağlar ve uyumlar.

| Aşama | Dosya | SHA-256 (ilk 16; gate turu 1 düzeltmeleri sonrası) |
|---|---|---|
| S | `plan_taslak/S_statik_adim.md` | `5d23cbdf56de130e` |
| M1 | `plan_taslak/M1_modelleme_5_9.md` | `00bb7ee1a3807170` |
| M2 | `plan_taslak/M2_degerlendirme_10_12.md` | `b04ee314c28111fb` |

**Kanıt etiketleri:** [R] rehber hükmü, [K] var olan karar, [Ö] öneri, [S] ölçülmüş sonuç, [A] açık kullanıcı kararı.

---

## 1. Amaç

IEEE14 için rehberin işlem zincirini uçtan uca kurup kilitli test bölmesinde bir kez değerlendirmek:

temiz ölçüm → SSE → saldırı tespiti ve kanal belirleme → onarım → yeniden SSE → kapsam kontrolü → DSA → Tscore

Bu değerlendirme R §20'nin tamamlanma ölçütlerine kanıt üretir:
- temiz fiziksel referans;
- doğru SSE;
- temiz DSA başarımı;
- korumasız saldırı etkisi;
- çalışan onarım yolu;
- bağımsız Tscore değerlendirmesi.

**İddia sınırı [K]:**
- Sonuçlar "tek kritik makineli IEEE14 (κ1, θ = 250 ms)" içindir (v1.3 §6.4).
- IEEE39'a ya da başka sistemlere genelleme iddia edilmez.
- Bir saldırı ailesindeki sonuç diğerine taşınmaz (ML sözleşmesi madde 4).

## 2. Başlangıç durumu [S]

- **Dinamik adım bitti:** 120 grup, 3.600 nokta, θ = 250 / 200 ms etiketleri, gürültüsüz h(x*) (92 kanal).
- **Analiz kümesi kilitli:** `on_kayit/analiz_kumesi_kilidi_ieee14.json` (SHA `e9f28266…`). Bölme 72 / 18 / 12 / 18 grup; test bölmesi 9 ana + 9 ek grup.
- **Statik adım üretilmedi.** Pilotta 180 nokta için temiz ölçüm, SSE ve C1/C2/C2o üretildi ve testleri geçti (`runs/pilot_v1/report.json`). Bu, yöntemin çalıştığını gösterir ama üretim verisi değildir.
- **Eğitim bölmesinde B2 sınırı:** slack P tek başına etiketi AUC 0,994–0,995 ile ayırıyor (`runs/combined_v1/report.json`).

## 3. Aşamalar ve sıra

| Aşama | İçerik | Ön koşul | Kapılar (gate-reviewer) | Hesap |
|---|---|---|---|---|
| **S0** Ek S + Ek S-b | Statik adım sözleşmesini iki ek hâlinde dondurmak: Ek S (S-a) ve Ek S-b (S-b0: A8/A9, D1/D2/D3 `c_A`/`dos` anlamı, temiz tanımı, C2-RTU kurgusu). İkisi aynı turda | §6.1 kararlarının hepsi | Ek S ve Ek S-b gate | — |
| **S-a** Temiz statik | 4 gürültü örneği, WLS-SSE, şema 1.3.0 dışa aktarımı; T2, T3, T7, T8, T13b-a, T16, S-T0 | Ek S PASS; kod sınaması (`code_test_static.py`) | Koşu kartı → rapor + `audit_static.py` → kilit eki Sa | 0 TDS; ≈ 5 dk tek süreç [Ö, keşif ölçümüne dayalı] |
| **S-b** Siber statik | C1, C2 (3 erişim), C2o, C3, D1–D3; `stealth_pass`, maskeler; T4, T5, T6, T7, T8, T13b-b, T16 | S-a PASS; Ek S-b PASS; S-b kod sınaması | Rapor + denetim → kilit eki Sb | 0 TDS; ≈ 1–2 sa tek süreç [Ö] |
| **M1-a** Temiz DSA (Adım 5) | P̂_1 ve P_G1 taban çizgileri; LR / GBDT / küçük MLP; G1 ablation; θ_s ikincil | S-a PASS (S-b beklenmez) | Model kartı ve dondurma | Saat [Ö] |
| **M1-b** Sınıflandırıcı ve kanal belirleme (Adım 7) | J-χ² ve en büyük \|r_N\| BDD taban çizgileri; öğrenilmiş kollar; %5 yanlış alarm çalışma noktası | S-b PASS | Model kartı | Saat |
| **M1-c** Onarım ve yeniden SSE (Adım 8–9) | Şebeke modeliyle onarım (R1) zorunlu ilk yöntem; σ_eff; yapay güven sınaması | M1-b | Model kartı; `chain_manifest.json` | Saat |
| **M2-a** Kapsam (Adım 10) | Model kartı kontrolü + OOD skoru; G = 0 yalnız değerlendirme | M1-a, M1-c | Model kartı | Dakika |
| **M2-b** Tscore (Adım 11) | Hedef I(ŷ = y*); kalibratör kalibrasyon bölmesinde; γ doğrulamada | M1 tamam, M2-a | Kalibrasyon raporu | Dakika–saat |
| **M2-c** Ön kayıt, prova, tek test açılışı (Adım 12) | Kollar A, B, C1, C2, D, E ve DoS kolları; P1–P3 Holm düzeltmeli; grup bootstrap | M2-b | **İki gate:** ön kayıt (açılıştan önce), sonuç (sonra) | Saat; 0 TDS |
| **Y** Raporlama | Teknik rapor, Ek A deney kartları, sapma kaydı, PROJECT_STATE | M2-c | Rapor gate | — |
| **Ertelenen** | IEEE39: A10 düzeltmesi, kod sınaması, pilot | Kullanıcı kararı | — | — |

**Sıra kuralları:**
1. S-a → S-b → M1-b → M1-c → M2 sırası bağlayıcıdır.
2. **M1-a, S-a'dan hemen sonra, S-b ile paralel başlayabilir.** Rehberin "önce temiz hat" ilkesine uyar (R §20). M1-a temiz veriden öğrenir ve S-b çıktısını kullanmaz [Ö; S ve M2 taslakları arasındaki sıra farkı bu kuralla çözüldü]. Koşul: A8/A9 ve S-b tanımları (Ek S-b) M1-a'nın hiçbir doğrulama sonucu görülmeden dondurulmuş olmalıdır. S-b koşarken M1-a tek süreçle çalışır.
3. Paralel çalışma yalnız yazılım ve model eğitimi için geçerlidir. Bir koşu sürerken ikinci bir çok süreçli iş başlatılmaz; her ANDES ya da numpy süreci ≈ 3 GB commit ayırıyor [S, 2 Kasım 01:07 olayı].
4. Kod yazımı ve kuru çalıştırmalar ön koşullardan bağımsız yapılabilir. Kuru çalıştırmalar sentetik veriyle ya da pilotun yalnız eğitim gruplarıyla yapılır.

## 4. Bütün aşamalar için ortak kurallar

| Konu | Kural | Kaynak |
|---|---|---|
| Bölme rolleri | **Eğitim:** parametreler; P̂_1 eşiği t (v1.3 §6.4). **Doğrulama:** hiperparametre, görünüm, eşik ve γ seçimi; M1 raporlarının tek değerlendirme bölmesi. **Kalibrasyon:** M1'de dokunulmaz (ECE ve Brier M1'de doğrulama bölmesinde ölçülür); yalnız M2'de Tscore kalibratörünün uydurulması. **Test:** M2-c'de tek açılış. | M1 §1.1, M2 §2.4 [Ö]; R §3.3 |
| Örnek birimi | Grup. 4 gürültü kopyası bağımsız örnek değildir. Aralıklar grup bootstrap ile verilir: M1 doğrulamada B = 1.000; M2 testte B = 2.000, α bandına katmanlı. | M1 §1.1, M2 §3.5 |
| Test bölmesi | Hiçbir aşamada test istatistiği hesaplanmaz. T3, ‖Δh/σ‖ havuzu ve bütün durdurma kuralları yalnız test dışı kayıtlardan hesaplanır; test bölmesinde T3 hesaplanmaz. Değerlendirme kodu, ön kayıt dosyası (`on_kayit/test_acilis_kaydi_ieee14.json`) yoksa test kayıtlarını yüklemez. | S §7.3, M2 §4 |
| Girdi izin listesi | Yalnız `feature_schema.json` izinli alanları ve bunların türevleri girdi olur. Kâhin, etiket ve meta alanları yasaktır; T7 türetilmiş sütunlara da uygulanır. | v1.3 §10; M1 §1.2 |
| Arama bütçesi | Her öğrenilmiş kol için eşit bütçe: 30 konfigürasyon × 5 tohum. Bütün denemeler saklanır. | M1 §1.4 [A-M1-7] |
| Tohumlar | **Statik adım:** nokta düzeyi anahtarları (30/31/32, gid, …); koşu düzeyi 306 (S-a T16) ve 308 (S-b T16); 307 ayrılmış ve kullanılmıyor; T13b için yeni anahtar yok (kayıtlı T13a çapaları). **Model eğitimi:** 5 sabit tohum. M1 taslağındaki {20261105…09}, IEEE39 nokta tohumuyla (20261105) karışmasın diye {20261110…14} olarak değiştirildi [Ö, kök]. | S §6.1, M1 §1.4 |
| Temiz tanımı | DSA eğitimi, M2 A kolu, B2 geçme sınaması ve tespitin "temiz yanlış alarm" çalışma noktası için temiz = `c_A = 0 ∧ dos = 0`; %5 yanlış alarm eşiği bu kümede (doğrulama) sabitlenir. Saldırı sınıflandırıcısının hedefi ise `c_A`'dır: D1/D2 kayıtları (c_A = 0, dos = 1) sınıflandırıcının negatif sınıfına girer (A-M1-1), ama yanlış alarm eşiğini belirleyen kümeye girmez; DoS altındaki yanlış alarm ayrı raporlanır. D1/D2 kayıtları `c_A = 0, dos = 1`, D3 `c_A = 1, dos = 1`. | Gate turu 1, bulgu 2 |
| Kilit | Ana kilit dosyası düzenlenmez. Statik çıktılar için ek kilit dosyaları yazılır: `analiz_kumesi_kilidi_ieee14_ek_Sa.json`, `_ek_Sb.json` (üst dosya SHA'sı ve "dinamik dosyalar değişmedi" doğrulamasıyla). | S §7 |
| Test sonrası hata | v1.3 §13.3 kilit kuralı uygulanır: önceki ve sonraki sonuçların ikisi de raporlanır ve test sonrası sapma olarak kaydedilir. Hiperparametre ayarıyla "düzeltme" yapılmaz. | M2 §4.3 |
| Kapılar | Her kapıda gate-reviewer (Opus). Fable yalnız kullanıcı isteğiyle, kapı başına en çok bir kez. Uygulayan ajan kendi sonucunun tek denetçisi olamaz. | CLAUDE.md; ML sözleşmesi madde 7 |
| Durum kaydı | Durum değişince yalnız `docs/PROJECT_STATE.md` (gerekirse `HANDOFF.md`) güncellenir. | AGENTS.md kural 5 |

## 5. Taslaklar arasında kök ajanın yaptığı uyumlamalar

1. **Sıra:** M2 iskeleti "S → M1" diyordu; S taslağı "S-a'dan sonra M1 Adım 5" öneriyordu. §3 kural 2 ile ikincisi benimsendi.
2. **Kayıt sayısı:** M1 ve M2 ≈ 130 bin kayıt varsayıyordu. S taslağı 9 türevle ≈ 144 bin, 8 türevle ≈ 130 bin veriyor. Kesin sayı S-K2 kararına bağlı (§6.1). M1 ve M2 hesap tahminleri buna göre ölçeklenir.
3. **DoS etiketi:** D1 ve D2 kayıtlarında c_A = 0, dos = 1; D3'te c_A = 1, dos = 1. Sınıflandırıcının hedefi FDIA varlığıdır (A-M1-1). Bu tanım artık S taslağında da yazılı ve Ek S-b'de dondurulur.
4. **Kanal sayıları:** z 92 kanaldır. Bunun 90'ı sensör (80 WLS + 10 telemetri), 2'si sanal ölçüm. DoS yalnız sensör kanallarını düşürür; sanal ölçümler hiç düşmez. WLS seti 82 kanaldır.
5. **Yüksek gürültü stres testi (M2-K4):** S-a/S-b'ye girmez. Kabul edilirse M2-c ön kaydından önce ayrı ön kayıtlı bir statik koşu (S-st, 0 TDS) olarak tanımlanır: kayıt sayısı ve bölmeler, 2σ üretim / σ ağırlık, tohum anahtarı, T2/T3/T16 muafiyeti, S-b türevleri, `noise_scale` alanının yasak girdi olması o ön kayıtta yazılır (gate turu 1, bulgu 1).
6. **Ad çakışması:** Rehberdeki G (katı geçerlilik) için `valid_flag` adı kullanılır; bizim G (kapsam) korunur (M2 §1.1).
7. **Tohum çakışma riski:** §4'teki değişiklik.
8. **Test bölmesine erişim beyanı:** M2 taslağının yazarı yalnız test kayıt sayısını okudu (koşu başına 232). Bunu beyan etti; hiçbir test alanı ya da istatistiği okunmadı.
9. **Telemetri kuralı (A8-K2 T1):** Kural, hedef kümeye değil enjeksiyonu değişen her jeneratör barasına uygulanır; `attack_stealthy` slack barasını hiç hedeflemez ama bara 2/5 hedeflendiğinde bara 1 enjeksiyonu değişir (gate turu 1, bulgu 3; S §3.3 ve S-T3 düzeltildi).
10. **T13b çapaları:** Yeni çekilmez; v1.3 §12 uyarınca her koşunun kayıtlı T13a çapaları (10 çapa) kullanılır (gate turu 1, bulgu 4).
11. **M1 metni:** Adım 5'in başlama koşulu, tohumlar {20261110…14}, yasak ad sayısı 75, ECE/Brier'in doğrulamada ölçülmesi (kalibrasyon bölmesine M1'de dokunulmaz), σ_eff'in eğitim bölmesinden kestirilmesi, keşif AUC'lerinin "keşif kaydı" etiketi M1 taslağına işlendi.
12. **S-b'ye T16** eklendi (saldırılı ve DoS kayıtları, test dışı alt küme).

## 6. Kullanıcı kararları

Ayrıntılı seçenekler ve gerekçeler bileşen dosyalarındadır. Kararlar ihtiyaç anına göre gruplandı.

### 6.1 Şimdi: S0 için (S-a ve S-b kararlarının hepsi birlikte)

Gate turu 1 sonrası: A8/A9 kararları M1-a'nın doğrulama sonuçlarından önce kesinleşsin diye S-b kararları da şimdi alınır.

**Karar [K, kullanıcı, 2 Kasım]:** Aşağıdaki 15 kararın hepsinde "Önerilen" sütunu seçildi (S-K1…K5, A6-K1…K3, A8-K1…K3, A9-K1…K3, A-M1-1). A6-K3 arşivi için her kaynak dosyasının indirilmesi ayrıca onaya sunulur.

| # | Soru | Önerilen (2 Kasım'da seçildi) |
|---|---|---|
| S-K1 | Statik adım S-a ve S-b olarak ikiye bölünsün mü? | Evet |
| A6-K1 | σ kümesi | Taslak σ (V 0,01; P 0,02; Q 0,03 pu); kaynakları yazılı |
| A6-K2 | Jeneratör telemetrisi σ | Enjeksiyonla aynı (0,02 / 0,03) |
| A6-K3 | σ kaynakları arşivlensin mi? | Evet (`kaynaklar/sigma/`, A12 gibi) |
| S-K3 | T3 ve ‖Δh/σ‖ havuzu test dışı bölmelerle sınırlansın mı? | Evet |
| S-K4 | Süreç sayısı | Tek süreç |
| S-K5 | Şema 1.3.0 (yalnız yasak liste genişler) | Evet |
| A8-K1 | C3 kabul kuralları | Sıkı (K1–K6); 20 yön denemesi; geçmezse `feasible = 0`. **Göreli uygulanır** (yalnız saldırının değiştirdiği baralarda; x̂ ihlal ediyorsa ihlal büyümemeli): S0 gate turu 1 bulgusu üzerine kullanıcı onayı, 2 Kasım. Q/P bandına ±3σ_Q pay: S0 gate turu 2 bulgusu üzerine kullanıcı kararı, 2 Kasım |
| A8-K2 | Telemetri tutarlılığı | T1: bara 1 ve 8'de enjeksiyonu değiştiren sinsi saldırı telemetriyi de tutarlı değiştirir |
| A8-K3 | Karma barada ayrışım | Önce üretime, sınır aşılırsa yüke |
| A9-K1 | D1 kayıp oranları | {0,05; 0,10; 0,20; 0,30} |
| A9-K2 | D2 RTU sayısı | k ∈ {1, 2} |
| A9-K3 | D3 kurgusu | Tutarlı C2 + bağımsız D1 (p = 0,10); saldırılan kanallar kayıptan muaf |
| S-K2 | Türev sayısı | 9 (C2 üç erişim modeliyle; ≈ 144 bin kayıt) |
| A-M1-1 | DoS kayıtlarında sınıflandırıcı hedefi | FDIA varlığı; D1/D2 temiz sınıfta (eksik kanal örüntüsüyle), D3 saldırılı |
| (not) | `stealth_pass` tanımı (J < J_CRIT ∧ max\|r_N\| < 3) pilotta temiz kayıtların ≈ %20'sini dışarıda bıraktı (287/360) ve H7a katmanını tanımlıyor; 209 kanallı IEEE39'daki r_N > 3 yanlış alarm notuyla aynı konu. Karar gerekmez ama raporlarda payda olarak gösterilir | — |

### 6.2 M1'den önce

A-M1-2 … A-M1-11 (M1 §8). Ek: M1-b'ye "yalnız `mask_avail`" taban çizgisi eklenir (D3'te saldırılan kanallar kayıptan muaf olduğu için olası kısa yol; S0 gate turu 1 notu). Öne çıkanlar:
- **A-M1-2:** DSA birincil girdisi x̂ + telemetri.
- **A-M1-4:** GAN ya da öğrenilmiş onarım M1'de yok; R1 kapısından sonra ayrı ön kayıtla.
- **A-M1-8:** Tespit çalışma noktası %5 yanlış alarm.
- **A-M1-11:** M1 kapısı süreç kapısıdır; doğrulama sonuçları geçmese de zincir dondurulur ve M2'ye geçilir.

**Karar [K, kullanıcı, 17 Kasım 2026]:** A-M1-1, A-M1-8 ve A-M1-9'da M1 §8'deki "Öneri" seçildi ("Öneriler uygundur"). Bu kararlar Z1-d A6 eğitim keşfinden sonra verildi (Z1D taban kartı §1, plan R-9); A6 sonuçları kanıt değil keşiftir [E].
- **A-M1-1** (2 Kasım kararının teyidi): sınıflandırıcı hedefi FDIA varlığı (`c_A`); D1/D2 negatif sınıfta (eksik kanal örüntüsüyle), D3 pozitif; gözlemlenemeyen kayıtlar akışa girmez, oranı raporlanır.
- **A-M1-8:** birincil çalışma noktası doğrulama bölmesinde temiz kayıtlarda %5 yanlış alarm; ikincil %1 ve %10; eşik test kümesinde ayarlanmaz. Eşiğin kurulduğu temiz küme §4'teki tanımdır ("Temiz tanımı" satırı: `c_A = 0 ∧ dos = 0`); D1/D2'deki yanlış alarm ayrı katman olarak raporlanır (A6 gözlemi O-2: `c_A = 0` üzerinden kurulan eşik temiz S-a'da %12,3'e çıktı [E]).
- **A-M1-9:** N-1 (G = 0) kayıtları sınıflandırıcı ve onarım eğitiminde bulunur (`topology_id` özellik); DSA'da bulunmaz (T9).

### 6.3 M2'den önce

M2-K1 … K8 (M2 §6); M2-K4 (2σ stres koşusu S-st) burada karara bağlanır. Öne çıkanlar:
- **M2-K1:** γ doğrulama bölmesinde seçilir.
- **M2-K2:** %80 kapsama birincil.
- **M2-K5:** Saldırılı kestirimden tanısal CCT yapılmaz.
- **M2-K6:** Taze test grubu yalnız gerekirse ve önceden kayıtla üretilir.

**M2 ön kaydında çözülecek notlar (gate turu 1, engellemeyen):** ön kayıt dosyası kilit ekleri Sa/Sb ve statik koşu SHA'larını içerir; "BA daha yüksek" ve "yanlış güvenli daha yüksek değil" istatistiksel olarak tanımlanır (aralık kuralı ya da pay); Holm eşzamanlı aralık vermediği için Bonferroni aralıkları ya da Holm düzeltmeli bootstrap p değerleri kullanılır; P2 havuzunda C1 ve kâhin C2o yerine C2/C3 ya da aile başına düzeltmeli testler düşünülür; M2 taslağındaki ≈ 115 bin S-b kayıt sayısı 9 türevle 129,6 bindir.

### 6.4 Bu planın dışında

**M2-K9:** IEEE14 sonuçlarının kitap bölümüyle ilişkisi. Ayrı yetki gerektirir.

## 7. Tamamlanma ölçütleri

| Aşama | Tamamlanmış sayılır, eğer |
|---|---|
| S | Ek S ve Ek S-b dondurulmuş; A6/A8/A9 PROJECT_STATE'te kayıtlı; S-a ve S-b `success = true`; T2–T8, T13b ve T16 geçmiş, T5 raporlanmış; `audit_static.py` PASS; iki kilit eki yazılmış ve dinamik kilit dosyaları değişmemiş; raporlarda test istatistiği yok |
| M1 | Dört bileşen `chain_manifest.json`'da dondurulmuş, model kartları yazılmış; taban çizgileri ve ablation'lar aynı bütçeyle koşmuş; doğrulama raporları grup bootstrap aralıklarıyla verilmiş; teste erişilmediği denetlenmiş; gate PASS |
| M2 | Ön kayıt dosyası ve prova gate'ten geçmiş; tek açılış yapılmış; A–E kolları, DoS kolları, katmanlar, P1–P3 aralıkları, risk–kapsama eğrileri, θ_s analizi ve stres testleri raporlanmış; sapma varsa iki sonuç da yazılmış |
| Y | R §20'nin altı ölçütü için kanıt yolu yazılmış; iddia sınırları raporda; deney kartları dolu; rapor gate PASS |

## 8. Başlıca riskler

| Risk | Etki | Önlem |
|---|---|---|
| B2 kısa yolu | Öğrenilmiş DSA P̂_1 eşiğini geçemeyebilir | Zorunlu taban çizgisi ve G1 ablation; sonuç ne olursa raporlanır; IEEE39 ertelendi ama iddia sınırı korunur |
| Sinsi saldırıda mantıksız hedef | Sınıflandırıcının başarısı yanıltıcı olur | C3 ve büyüklük eşleme; C3'te H7a'nın yanlışlanması gerçek bir olasılık (M1 §4.1) |
| Onarımın yapay güven üretmesi | J_post temiz J'den "daha iyi" çıkar | Yapay güven sınaması (M1 §6.4); onarılmış ölçüm bağımsız ölçüm sayılmaz (R §14) |
| Test sızıntısı | Sonuç geçersiz olur | Yazılım kilidi, ön kayıt SHA'ları, bağımsız denetim |
| Bellek ve eşzamanlılık | Koşu kesilir | Tek süreç; anahtar bazında sürdürme; kesintinin günlüğe yazılması |
| Literatür σ kaynaklarının ikincil olması | A6 gerekçesi zayıf kalır | Birincil kaynaklar (Abur & Expósito, IEC 61869-2) bulunursa arşivlenir; σ/2 duyarlılık kümesi ikincil seçenek |

## 9. Sıradaki tek iş

Plan gate turu 2'den geçti; §6.1 kararları alındı; S0 tamamlandı (Ek S ve Ek S-b dondu, 2026-11-02 13:58:35). Sıradaki iş: statik adım kodu ve kod sınaması, ardından kullanıcı onayıyla S-a.
