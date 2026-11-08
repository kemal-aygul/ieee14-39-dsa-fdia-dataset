# IEEE39 koşu kartı: L-val (CCT etiket doğrulaması; `generator/labelval39.py`)

**Durum:** taslak v0.1, 8 Kasım 2026, kök ajan adına claude-worker taslağı. Kart gate'i (C3) bekliyor. Gate PASS'ten sonra `on_kayit/IEEE39_KOSU_KARTI_LVAL.md` adıyla dondurulur [Ö; ad]. **Bu kart hiçbir koşuyu yetkilendirmez.** L-val **TDS harcar** ve plan v4'e göre K1 §4 onayının kapsamında değildir; kendi kullanıcı onayını ister (plan v4 §2, `plan_taslak/IEEE39_OTONOM_YURUTME_PLANI.md:41`). Onay metni §9'dadır.

**Kanıt etiketleri:** [R] rehber, [K] karar, [Ö] öneri, [S] ölçülmüş (dosya yolu), [E] keşif, [A] açık karar (kök `AGENTS.md` kural 4).

**Bağlayıcı kaynaklar:** plan v4 satır L-val (`plan_taslak/IEEE39_OTONOM_YURUTME_PLANI.md:98`), §3 yedek (:74-79); inceleme #2 (`plan_taslak/SONRAKI_ADIMLAR_FABLE_INCELEMESI.md:33`), tur 2 notu E1 (:99), D6 (:88); `on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md` (`35e9f919…`) (v) :44, (vi) :45-51, :63; kart gate'ine bırakılan konular `docs/DURUM.md:373-380`. Gate'li kod: `generator/labelval39.py` SHA `3efb6814208bab72ce7b70684e8c865c538da66976eadc08f50b164eb11f9b36` [S, C4 kod gate tur 2: `docs/DURUM.md:367-369`; E: ağacında yeniden hesaplandı].

---

## 1. Amaç, kapsam, kanıt türü

- **Soru.** Arıza sonrası 5 s penceresi (`gen_core39.py:36` `TPOST = 5.0`) ve 1/120 s adımı (`H0`), IEEE39 CCT etiketini "güvenli" yönüne yanlı tutuyor mu? Bir deneme yalnız 180° COI aşımı pencerenin **içinde** olursa `unstable` sayılır; geç ayrışan deneme `stable` görünür ve `cct_lo`'yu belirler (inceleme #2, `…FABLE_INCELEMESI.md:33`). T15 aynı pencere ve çözücüyle çalıştığı için bunu yakalayamaz.
- **Yöntem.** Eğitim bölmesinden güvenli etiketli (`cct_lo ≥ θ`, θ = 250 ms) aramalar seçilir; `cct_lo`'yu belirleyen son kararlı deneme **iki ayrı koşuyla** yeniden koşulur: (1) `TPOST` = 15 s, (2) `hstep` = 1/480. `gen_core39.py` değişmez (AGENTS kural 3); `labelval39.py` `g.TPOST`'u çalışma zamanında geçici değiştirir ve `g.probe()`'u çağırır (`labelval39.py:179-202`). Girdi yalnız `s4_cct.jsonl`, `s5_refine.jsonl`, `points.json`; `runs/ieee39_full_v1*` hiç yazılmaz; çıktı `runs/ieee39_labelval_v1/`.
- **Üretir:** `manifest.json`, `trials.jsonl`, `report.json` (alanlar §5).
- **Yetkilendirmez:** etiket, CCT değeri ya da tanım değişikliği; DSA analizi; B2'nin kendiliğinden yazılması; çevrilme çıkarsa herhangi bir düzeltme (EK60 yolu, §6).
- **Kanıt türü:** koşudan sonra ölçülmüş [S]; bu kartta yalnız kuru (dry) kestirimler vardır [S: kod çıktısı, E: bilimsel anlam]. Ölçüt: θ = 250 ms'de 0 etiket çevrilmesi (plan :98; `labelval39.py:237`).
- **Sınırlar (veri kartına yazılır; §5):** güvenli → güvensiz yönü; yalnız S* κ'ları; tabakalı örnek; üçler kuralı; `bound_violations`; `tf_tpost15` formülden hesaplanır.

## 2. Ön koşullar (onay listesi; plan v4 §4 satır L-val)

| # | Koşul | Durum / kanıt |
|---|---|---|
| P1 | **A9 tamam:** ek koşu `success`, `audit_raw39` çıkış 0, gate PASS, `--mark-done ext`; ana ve ek `phase_done_*.json` SHA'ları yeniden denetlenmiş. Kod bunu da denetler: `phase_done.success = true` ve `s4/s5/points` SHA'ları güncel dosyalarla aynı (`labelval39.py:168-176`) | A8 sürüyor [S, `docs/DURUM.md:392`] |
| P2 | **`labelval39.py` kod gate PASS** ve SHA `3efb6814…` | PASS (C4 tur 2) [S, `docs/DURUM.md:367-369`]. B2'de L-val manifestindeki `script_sha` bu SHA ile aynı olmalı (`docs/DURUM.md:372`) |
| P3 | **C3: bu kart gate'ten geçmiş ve dondurulmuş** (kart gate'ine kalan konular §3–§5'te kapatıldı: `docs/DURUM.md:373-380`) | Bekliyor |
| P4 | **TDS için kullanıcı onayı** (§9), DURUM'a yazılır | Bekliyor |
| P5 | **Kuru çalıştırma C: klonunda ek koşu dahil yeniden** (§4.1). Onay metni bu çıktıyla doldurulur; E: yedeği yalnız ana koşuyu içerir (ek koşu A8 sürerken E:'de yok), bu yüzden bu kartın sayıları ana koşu verisinden [S] | Onaydan hemen önce. **Kartı yeniden gate'e sokan, önceden belirlenmiş tetikleyiciler** (C: kuru çıktısında): (a) `sample.by_kappa`'da Line_11@6 > 0; (b) bir bant kotası eksik (`sample.short` ya da `by_band` kotadan az; n = 100 için bant başına 25); (c) `estimate.tds_equivalent` kart değerinin (658,5; K = 20 ile 738,5) 1,2 katından büyük (> 790,2; > 886,2); (d) G = 0 payı kart değerinden (n = 100'de 4/100) farklı. Biri gerçekleşirse kart yeni sayılarla yenilenir, yeniden gate'e girer ve yeni onay metni sunulur |
| P6 | `labelval39.py --selftest` C: `.venv-andes`'te `pass_ = true` (TDS yok; gerçek `Backend` çalışma zamanı korumaları için ANDES yükler) | Kök koşar [bu görevde koşulmadı: ANDES yasak] |
| P7 | **Tek büyük koşu:** başka TDS ya da statik koşu sürmüyor. Başlatıcı `--lock-run` ile `cpu.lock`'u alır (kilit başkasındaysa çıkış 78, koşu başlamaz; `ieee39_makine.sh:541-545`). Bellek (yalnız başlatmadan önce): boş commit ≥ 6 GB, boş fiziksel ≥ 0,5 GB (plan :144); `labelval39.py`'de bellek durması yoktur | Her koşudan önce |
| P8 | C: boş alanı ≥ 10 GB (K1:50); `runs/ieee39_labelval_v1` yok ya da boş (`check_out`, `labelval39.py:239-252`) | Her koşudan önce |

**60 grup yedeği** (`fallback_c = true`): L-val `--no-ext` ile yalnız ana koşu üzerinden koşar; sayılar değişir, kart yenilenir. `write_lock39 main --labelval`, L-val `manifest.runs`'ın analiz kümesiyle aynı olmasını ister (`write_lock39.py:179`). Bu yüzden 120 grupta `--no-ext` kullanılmaz; kuru koşunun E: yedeğinde `--no-ext` kullanılması yalnız bu karta sayı almak içindi.

## 3. Parametreler ve tanımlar

### 3.1 Kuru çalıştırma sayıları (bu görevde alındı) [S]

`labelval39.py --no-ext [--n N] [--unsafe-subsample K]` (varsayılan kip dry; ANDES içe aktarılmaz, hiçbir şey yazılmaz, `runs/ieee39_full_v1` E: yedeği, yorumlayıcı `book chapter\.venv-andes`). Girdi: ana koşu, eğitim satırı 2.844 ayrıştırıldı (val 720, cal 480, test 711 ham satır **ayrıştırılmadan** atlandı); güvenli etiketli havuz 2.070 (S* κ'ları 1.279; yakın-θ 400), güvensiz yakın-θ havuzu 290. Hepsinde ham `h` = 1/120.

| n | K (E1) | yeniden koşu | üretim-TDS eşdeğeri | tek süreç süresi [Ö] | örnek `by_G` (G=1/G=0) | `by_κ` (Line_4@2 / Line_17@10) | üçler kuralı üst sınır (3/n) |
|---|---|---|---|---|---|---|---|
| 100 | 0 | 200 | **658,5** | **1,27 sa (≈ 1,3 sa)** | 96 / 4 | 50 / 50 | %3,0 (kesin %2,95) |
| 100 | 20 | 220 | 738,5 | 1,42 sa | 96 / 4 | 50 / 50 | %3,0 |
| 100 | 30 | 230 | 778,5 | 1,50 sa | 96 / 4 | 50 / 50 | %3,0 |
| 150 | 0 | 300 | 987,9 | 1,90 sa | 144 / 6 | 73 / 77 | %2,0 (kesin %1,98) |
| 150 | 30 | 330 | 1.107,9 | 2,13 sa | 144 / 6 | 73 / 77 | %2,0 |

- **Süre hesabı [Ö]:** eşdeğer / 520 TDS·sa⁻¹. 520 = ana koşunun ≈ 2.080 TDS/sa hızı / 4 süreç (plan :30). Eşdeğer, **adım oranıdır** (h = 1/480 → 4×; TPOST = 15 s → ≈ 2,6×; `labelval39.py:136-138`); ANDES kurulum maliyeti adımla orantılı değildir, süre ±%30 sapabilir. Takip denemeleri (yalnız sınır ihlalinde θ'da bir deneme) kestirime dahil değildir ve her birim için en çok **bir** takip denemesi eklenir; bu yüzden kesin üst sınır ≈ 2 × kestirim (n = 100, K = 0: ≈ 1.317 eşdeğer, ≈ 2,5 sa) [Ö]. Koda duvar saati tavanı yazılı değildir; maliyet önceden belirlidir.
- Sayılar yalnız ana koşu verisinden alındı; ek koşu eklenince havuz büyür, örnek anahtarları ve eşdeğerler **değişebilir** (RNG anahtarı (3901, 1) sabit, örnek havuza bağlı). Onay metni C:'deki kuru çıktıyla yenilenir (P5).

### 3.2 Örnek tasarımı (`labelval39.py:26-28, 118-134`)

- **Çerçeve:** eğitim bölmesi; `cct_lo ≥ θ` (güvenli) ve `cct_lo`'yu belirleyen deneme `cct_probes` içinde bulunabiliyor. Bölme, ham satırdaki `g<gid>` anahtarından okunur; eğitim dışı satır ayrıştırılmaz (`:81-94`).
- **Tabakalama:** marj `cct_lo − θ` bantları 0–5 ms, 5–20 ms, 20–100 ms, ≥ 100 ms; n/4 eşit kota (n = 100 → 25/25/25/25; n = 150 → 38/38/37/37). Band içinde sıra: **S* κ önce**, `near_flag` (|marj| < 20 ms) önce, sonra RNG (`SeedSequence(20261105, spawn_key=(3901, 1))`). Boş kota en yakın banttan doldurulur.
- **Doğal pay (ana koşu, eğitim, güvenli havuz 2.070) [S]:** bant 0: %5,3 (109), bant 1: %14,1 (291), bant 2: %45,5 (941), bant 3: %35,2 (729). Yani tasarım en zor iki bandı doğal paylarının ≈ 5 ve 2 katı örnekler. Havuz ve örnek: yakın-θ payı örnekte %50 (n = 100), havuzda %19,3 (400/2.070).
- **`--n`:** `--approved` için ≥ 100 zorunlu (`:260`, `LV_MIN_N` `write_lock39.py:35`).

### 3.3 Örnekleme çerçevesi: G ve κ kararı [A]→öneri

- **Gözlem [S]:** `by_G` n = 100'de 96/4, n = 150'de 144/6. `G = 0` = N-1 topolojili noktalardır (v0.2 :101: "G = 0 kayıtlar DSA eğitimine zaten girmez", `on_kayit/VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md:101`). Kodda G süzgeci yoktur (`build_pools`, `labelval39.py:105-116`); G yalnız raporlanır (`by_G`).
- **Örnek pratikte yalnız S\*'tır:** S* κ'ları (Line_17@10, Line_4@2) önce doldurulur; 2.070 güvenli havuzun 1.279'u S*'tir ve n = 100 ve 150'de (bant kotası ≤ 38, her bandın S* sayısı ≥ 65: 65/154/573/487) Line_11@6 örnekte **0** çıkar [S, `by_κ`; S* sayıları: bu görevde havuz dökümü, 109/291/941/729 güvenli, S* 65/154/573/487]. Line_11@6'nın 791 güvenli etiketi hiç doğrulanmaz; bu κ'da 300 ms üstünde çözücü başarısızlık bölgesi ve t_c = 0,5 s'de maxdev ≈ 170° `fail` örüntüsü kayıtlıdır (`docs/DURUM.md:312` A3 gate notu; sözleşme :139). **İddia kapsamı S\* κ'larıyla sınırlıdır.**
- **Öneri (kod değişikliği yok):** çerçeveyi **olduğu gibi tut**, iddia kapsamını yaz: "y\* etiketlerinin eğitim bölmesindeki güvenli S\* κ'ları (Line_4@2, Line_17@10) için; örnek ≈ %96 G = 1 + ≈ %4 G = 0 (N-1); G = 0 yalnız raporlanır, `by_G` ve çevrilme listesi anahtarlarından ayrıştırılır". **Veri kartı cümlesi (kapsam sınırı, aynen yazılır):** "Line_11@6 etiketleri (güvenli ve güvensiz) L-val'de örneklenmedi ve doğrulanmadı; bu κ'da 300 ms üstü çözücü başarısızlık bölgesi ve t_c = 0,5 s'de maxdev ≈ 170° fail örüntüsü kayıtlıdır (DURUM:312; sözleşme :139); L-val sonucu bu κ'ya genellenmez." Gerekçe: (i) G = 0 satırları DSA kümesinde değildir; %4 pay iddiayı aşındırmaz; (ii) G süzgeci `labelval39.py` SHA'sını değiştirir; kod gate, selftest ve B2'deki `script_sha` zinciri yinelenir (`docs/DURUM.md:372`); (iii) maliyet değişmez.
- **Karşı risk:** G = 0 satırındaki bir çevrilme DSA etiketlerini etkilemez ama ölçüt (`pass_`) yine düşer ve B2 durur (`write_lock39.py:178`); karar yine kullanıcıya gider. G = 0'da yalnız-çevrilme olasılığı küçüktür (4–6 arama).
- **Seçenek (kullanıcı isterse):** yalnız G = 1. **Gate'li kod değişikliği ister:** `build_pools`'a G süzgeci, selftest güncellemesi, yeni SHA, kod gate, DURUM kaydı; bu karttaki P2 SHA'sı yenilenir.

### 3.4 İsteğe bağlı E1 güvensiz alt örnek K (`labelval39.py:130-134, 291`)

- **Ne:** θ yakınında (`near_flag`) güvensiz etiketli (`cct_hi ≤ θ`) K arama; S* önce, |marj| küçük önce. Bu aramalar için `cct_hi`'yi belirleyen deneme h = 1/480 ile yeniden koşulur (güvensiz → güvenli yönü; inceleme E1, `…FABLE_INCELEMESI.md:99`). Hepsinin ham h'si zaten 1/120 olduğundan hiçbiri dışlanmadı (`excluded_already_h480` = 0) [S].
- **Maliyet [S]:** K = 20: +20 koşu, +80,0 eşdeğer (toplam 738,5; +0,15 sa). K = 30: +30 koşu, +120 eşdeğer (778,5). Havuz: yakın-θ güvensiz 290 (S* 185); `--approved`'da K'dan az uygun arama varsa durur.
- **Etki:** K = 0'da tek yönlülük iddia sınırına yazılır ("güvensiz → güvenli yönü sınanmadı"; `report.directionality`). K > 0'da bu yönde çevrilme **de** ölçüt dışı kalma nedenidir (`criterion.flips` iki yönü sayar, `labelval39.py:219, 237`): K, ölçütün düşme olasılığını **artırır** ve yakın-θ (|marj| < 20 ms) vakalarda ayrıklaştırma kaynaklı çevrilme, pencere yanlılığından ayırt edilmeden ölçütü düşürebilir. Güvensiz tarafın üçler kuralı sınırı K = 20'de ≈ %14'tür (3/20), yani zayıf bir kanıttır.
- **Öneri [Ö]:** **K = 20.** Tek yönlülük inceleme E1'in işaret ettiği açık noktadır; maliyeti %12. Kullanıcı yalnız pencere yanlılığını (güvenli yön) sınamak isterse K = 0 ve iddia sınırı.

### 3.5 `--n` kararı

- **n = 100** (öneri): plan alt sınırı; 658,5 eşdeğer, ≈ 1,3 sa. Üst sınır %3,0.
- n = 150: 987,9 eşdeğer, ≈ 1,9 sa; üst sınır %2,0; tasarım değişmez, S* içinde kalır (Line_4@2 73, Line_17@10 77). Artış %50 maliyet karşılığı 1 puanlık sınır iyileşmesidir; bant 0 (marj < 5 ms) yalnız 38'e çıkar. n = 100 yeterli sayılır [Ö].

## 4. Komutlar

C: klonu kökünden; başlatıcı ana ve ek koşuların `baslat_*.sh` kalıbıdır (kök ajan yazar).

```bash
cd /c/ieee39/ieee14-39-dsa-fdia-dataset || exit 9
export ANDES_PY='C:\ieee39\ieee14-39-dsa-fdia-dataset\.venv-andes\Scripts\python.exe'
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1
```

**4.1 Kuru çalıştırma (onaydan önce; TDS yok, yazma yok):**
```bash
"$ANDES_PY" -B -X utf8 generator/labelval39.py --n 100 --unsafe-subsample 20 --ext-run ieee39_full_v1_ext_297bb456 > runs/labelval39_dry.json
```
`estimate`, `sample.by_G`, `sample.by_kappa`, `pool` alanları §9 metnine işlenir; aynı komut ikinci kez koşulunca `sample.keys` aynı çıkmalıdır (selftest `sample_deterministic`).

**4.2 Bellek denetimi:** `GlobalMemoryStatusEx` tek satırı (`full39.py:153-164` ile aynı alanlar; bu görevde E: makinesinde çalıştırıldı) ya da `full39.mem_state()`; eşik altındaysa ertelenir. **Koşu sırasında** `labelval39.py`'de bellek durması yoktur (yalnız `full39.py`'de vardır, `full39.py:274-279`); saatlik cron `CIKIS`, `stop.json`, C: boş alanı ve Windows Update durumunu raporlar (plan :56); boş bellek raporunu cron'a eklemek kök ajanın işidir [Ö]; cron koşuyu öldürmez (K1:51). Süreç ölürse: bellek denetlenir, aynı komut `--resume` ile yeniden koşulur, olay DURUM'a yazılır; tekrar ölürse kullanıcıya gider.
```bash
"$ANDES_PY" -B -X utf8 -c "import ctypes;\
class MS(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('ml',ctypes.c_ulong),('tp',ctypes.c_ulonglong),('ap',ctypes.c_ulonglong),('tpf',ctypes.c_ulonglong),('apf',ctypes.c_ulonglong),('tv',ctypes.c_ulonglong),('av',ctypes.c_ulonglong),('aev',ctypes.c_ulonglong)]
m=MS();m.l=ctypes.sizeof(MS);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));print('bos_commit_gb=%.2f bos_fiziksel_gb=%.2f'%(m.apf/2**30,m.ap/2**30))"
```

**4.3 Üretim** (arka plan başlatıcı + `CIKIS` satırı; plan :55; TDS işi olduğu için `--lock-run`):
```bash
L=runs/labelval39_konsol.log
echo "BASLADI $(date '+%F %T')" >> "$L"
bash generator/ieee39_makine.sh 1 --lock-run -- "$ANDES_PY" generator/labelval39.py --approved --n 100 --unsafe-subsample 20 --ext-run ieee39_full_v1_ext_297bb456 >> "$L" 2>&1
echo "CIKIS $? $(date '+%F %T')" >> "$L"
```
`--n` ve `--unsafe-subsample` onaylanan değerlerdir; değişirse yeni onay. Tek süreç, BLAS = 1 (`labelval39.py:11`). Çıktı yolu yalnız `<runs-root>/ieee39_labelval_v1` olabilir (`check_out`); `ieee39_full_v1*` içine yazılamaz. Bekleme görevi `CIKIS`'i, saatlik denetim `stop.json`'ı, C: boş alanını ve Windows Update'i izler (plan :55-56). **`CIKIS 0` yalnız koşunun bittiğini gösterir, ölçütün geçtiğini değil:** `main()` sonuçla dönüyor, `sys.exit` çağırmıyor (`labelval39.py:326-327, 478-481`); çevrilme ya da sonuçsuz olsa da çıkış 0'dır. Başarı **`report.json` `criterion.pass_`'tan** okunur. `die()` durmaları sıfırdan farklı çıkış verir [S, kod okuması]. **İlerleme yok kuralı [Ö]:** `trials.jsonl`'a 30 dk'dan uzun süre yeni satır eklenmezse durum kullanıcıya bildirilir; koşu yalnız kullanıcı kararıyla öldürülür (birim başına ≈ 1,3 sa / 200 ≈ 23 s beklenir).
- **Sürdürme:** kesilirse `--resume` ile aynı komut: `manifest_id` uyuşmalı; biten birimler (`<anahtar>|<koşu>`) atlanır (`:312-313, 318-322`). **Koşu elle öldürülmez** (K1:51; plan :58); süreç ölümünde bellek denetlenir ve aynı komut `--resume` ile yeniden koşulur (§4.2).
- **Yeniden deneme yoktur:** `run_probe` tek probe çalıştırır (`:193-202`); sonuçsuz birim `--resume` ile yeniden koşulmaz (id'si `trials.jsonl`'da kayıtlıdır).

**4.4 Sonuç denetimi ve yedek** (koşu bitince, B1/B2'den önce):
```bash
"$ANDES_PY" -B -X utf8 -c "import json;r=json.load(open('runs/ieee39_labelval_v1/report.json',encoding='utf-8'));print({k:r[k] for k in ('n_safe_sampled','n_unsafe_sampled','criterion','flips_at_theta','inconclusive','bound_violations','rule_of_three','cost','directionality')})"
```
Ardından `runs/ieee39_labelval_v1/` E: ağacında aynı göreli yola kopyalanır (plan :75 (i) L-val'i açıkça sayar); `manifest.json`, `trials.jsonl`, `report.json` SHA'ları doğrudan karşılaştırılır (bu klasör için `phase_done`/kilit listesi yoktur); yol `.git/info/exclude`'a eklenir; commit edilmez.

## 5. Tanımlar (kod gate'inin karta bıraktıkları; `docs/DURUM.md:373-380`)

### 5.1 Çevrilme (flip) ve θ takip denemesi (`labelval39.py:204-214`)

Birim = (arama, koşu). Güvenli yönde yeniden koşulan deneme `cct_lo`'yu belirleyen son kararlı denemedir (tc = `cct_lo`, θ iyileştirmesi dahil; `find_trial`, `:68-71`). Koşular: `tpost15` (TPOST = 15 s, orijinal h) ve `h480` (TPOST = 5 s, h = 1/480). Sonuç:

| Yeniden koşunun sonucu | Karar |
|---|---|
| `stable` | `confirmed` |
| `stable` ya da `unstable` dışı (`fail`, hata) | `inconclusive` (§5.2) |
| `unstable` ve tc = θ | **`flip`** (θ'daki deneme kararsız) |
| `unstable` ve tc > θ | **θ takip denemesi**: aynı koşulda (aynı h, gecikme, TPOST) tc = θ koşulur. Takip `unstable` → **`flip`**; takip `stable` → **`bound_violation`** (θ'da güvenli kalır, `cct_lo` sınırı yeniden üretilemedi); takip sonuçsuz → `inconclusive` |

Tek yönlü monotonluk varsayımı: tc'de kararlı olan deneme tc'den küçük her t_c'de kararlıdır; bu yüzden tc > θ'daki kararsızlık θ'yı çevirmez, takip gerekir [Ö]. Güvensiz yön (E1): `cct_hi` denemesi (≤ θ) h = 1/480 ile; `stable` ve tc = θ → `flip`; `stable` ve tc < θ → θ'da takip: `stable` → `flip`, `unstable` → `bound_violation`. **Çevrilme sayısı ölçütü:** `flips_at_theta.count` iki yönü ve iki koşuyu sayar. Çevrilme listesi anahtar, κ, yön, koşu, tc, sonuç ve takip sonucunu taşır.

### 5.2 Ölçüt ve sonuçsuz (`labelval39.py:237`)

`criterion.pass_ = (çevrilme = 0 ∧ sonuçsuz = 0)`. **Sonuçsuz (`inconclusive`) başarısız sayılır:** ANDES `fail`/`error` ya da çözücü yakınsamaması, ne çevrilme ne doğrulama sayılır; gizlenmez. `write_lock39 main --labelval` ayrıca `inconclusive.count = 0` ister (`write_lock39.py:178, 186`). Sonuçsuz, yeniden denenmez (§4.3); karar kullanıcıya gider (§6).

### 5.3 `bound_violations` (`labelval39.py:230`)

`report.bound_violations` = {`count`, `list`}; **geçme ölçütüne girmez**, yalnız raporlanır. > 0 ise: θ = 250 ms'deki ikili etiket y\* doğrulanmış sayılır, ancak **CCT değeri (`cct_lo`) ve marj regresyon hedefleri doğrulanmış sayılmaz**; veri kartı ve M-39 şu cümleyi taşır: "CCT değeri ve marj iddiası (`cct_lo`, `cct_hi`, cct − θ) 5 s penceresi ve h = 1/120 ile elde edildi; L-val'de N birimde sınır yeniden üretilemedi". Sayı ve κ dağılımı DURUM'a ve gate raporuna yazılır; ölçüt ve eşik sonradan değiştirilmez. = 0 ise bu cümle gerekmez, ama sınırın yalnız örneklenen birimler için kontrol edildiği yazılır.

### 5.4 Üçler kuralı sözleşmesi, tabakalı örneklemde (`labelval39.py:233-234`)

Rapor `rule_of_three`: `n` = tüm koşuları sonuçlu güvenli arama sayısı, `upper_95_pct_bound = 3/n`, `exact_upper_95 = 1 − 0,05^(1/n)`. n = 100, 0 çevrilme ⇒ %3,0 (kesin %2,95). **Veri kartı sözleşmesi:** bu sınır **iid basit rastgele örnek** varsayımıyla hesaplanır. Örnek tabakalıdır (marj bandı başına eşit kota) ve S*-yalnızdır; bu yüzden:
1. Sınır, **örnek tasarımının karışımı için** geçerlidir (bant payları %25/%25/%25/%25; yalnız S\*), doğal marj karışımı için bir popülasyon sınırı olarak **okunmaz**; "güvenli etiketlerin %3'ten azı çevrilir" diye yazılmaz.
2. Doğal karışım için muhafazakâr olması, çevrilme riski marjla **azalıyorsa** doğrudur; bu varsayım [Ö], sınanmadı. Doğal paylar bant 0: %5,3, bant 1: %14,1 [S].
3. Bant başına sınır 0/25 için ≈ %11,3'tür (kesin 1 − 0,05^(1/25)); bant bazında sayılar `trials.jsonl` ve `s4_cct.jsonl`'dan betimleyici olarak (kod değişmeden) çıkarılıp rapora eklenir [Ö].
4. n_conclusive < n ise sınır n_conclusive üzerinden yazılır (`rule_of_three.n`). G = 1 alt kümesinde n = 96 ⇒ %3,1 (kesin %3,07) [S: `by_G`'dan hesap].

### 5.5 `tf_tpost15` formüldür, ölçülmemiştir (`labelval39.py:201, 231`)

`report.tf_tpost15.all_match_formula` ve `tpost_seen`, `labelval39.py`'nin kendi kayıtlarından türer: `tf` = `TF + tc + gecikme + TPOST` formülle hesaplanır (`:201`), `tpost_seen` betiğin kendi atadığı modül değerini geri okur (`:199`). Bunlar **ANDES'in gerçekten 15 s koştuğunun ölçümü değildir**; `true` çıkması override'ın etkili olduğunu tek başına kanıtlamaz. **Override'ın etkili olduğunun kanıtı Backend global-ad denetimidir** (`labelval39.py:179-187`): `g.probe`'un `__code__.co_names` içinde `TPOST` vardır (probe `tf`'i `TF + tcl + delay + TPOST` ile kurar, `gen_core39.py:261`; modül global adını çağrı anında okur) ve `g.probe.__globals__ is vars(g)` (aynı modül sözlüğü); ayrıca `g.THETA` ve `gen_core39.py` SHA (`e6de3220…`) kaynaktaki değerlerle eşleşir; aksi hâlde `die`. Selftest `tpost_override_scoped` ve `backend_runtime_guards_ok` bunu sınar. **Ek kontrol [Ö, kriter değil]:** `trials.jsonl` `wall_s` alanından `tpost15` / `h480` medyan süre oranı kaba olarak ≈ 2,6/4 ≈ 0,65 beklenir; override etkisiz olsaydı `tpost15` probeları TPOST = 5 s koşar ve oran ≈ 0,25'e düşerdi. Süre kurulum maliyetiyle orantılı olmadığı için yalnız yön göstergesidir. **Ufuk kanıtı [S, kod okuması]:** `probe` yalnız `finished = ss.exit_code == 0 and t[-1] >= c.tf − 1e-6 and …` ise `stable` der (`gen_core39.py:267, 269`) ve `c.tf = TF + tcl + delay + TPOST` çağrı anında okunur (`:261`). Bu yüzden **her kararlı `tpost15` sonucu**, ≥ TF + tc + gecikme + 15 s'lik bir ufkun tamamlandığını gösterir; kararsız sonuç için aynı çıkarım yoktur (aşım pencerenin içinde olabilir).

## 6. Geçme ve durma ölçütleri, sonuç yolları

- **Geçme (plan :98):** `criterion.pass_ = true`: θ = 250 ms'de 0 çevrilme, sonuçsuz 0; `n_safe_sampled ≥ 100`; `manifest_id` tutarlı; `audit` yerine gate (§8).
- **Durma:** `phase_done` ya da girdi SHA uyuşmazlığı, `gen_core39`/`ieee39_freeze.json` SHA uyuşmazlığı, `Backend` korumaları (`labelval39.py:168-175, 182-187, 264, 267`), çıkış klasörü koruması, disk. Bütçe/duvar saati durması yoktur (§3.1).

| Sonuç | Yol |
|---|---|
| **PASS** (0 çevrilme, 0 sonuçsuz) | B1 (birleşik rapor) ve B2: `write_lock39 main --attest-no-dsa-test-eval --labelval ieee39_labelval_v1 [--gate …]` (`write_lock39.py:3, 172-190`). `--attest…` kullanıcının "DSA test değerlendirmesi kilitten önce yapılmadı" beyanıdır. Veri kartına §5.3–§5.5 sınırları ve tek yönlülük (K = 0 ise), S* kapsamı, G dökümü yazılır. **Veri kartı cümlesi (aynen):** "Line_11@6 etiketleri (güvenli ve güvensiz) L-val'de örneklenmedi ve doğrulanmadı; bu κ'da 300 ms üstü çözücü başarısızlık bölgesi ve t_c = 0,5 s'de maxdev ≈ 170° fail örüntüsü kayıtlıdır (DURUM:312; sözleşme :139); L-val sonucu bu κ'ya genellenmez." |
| **Çevrilme** (≥ 1) | `criterion.pass_ = false`; `write_lock39 main` durur. **EK60 (v)/(vi)** (`on_kayit/IEEE39_EK60_BAGLAYICILIK_KARTI.md:44-51`): yetki v1.3 §13.3 değildir. Pencere/adım sorunu `gen_core39.py`/tanım sorunudur (vi); ana kayıtlar etkileniyorsa (v): kullanıcı karar verene kadar DSA analizi yapılmaz. Düzeltme kullanıcı kararı + sözleşme değişikliği + gate ister (inceleme #2). **B2 bekler.** Waiver yolu kapalıdır: `runs/ieee39_labelval_v1` boş değilse `--labelval-waived` reddedilir (`write_lock39.py:191`). Çevrilme listesi, κ ve G dökümü ve `bound_violations` kullanıcıya birlikte sunulur |
| **Sonuçsuz** (≥ 1) | `criterion.pass_ = false`; B2 durur; kullanıcıya gider (yeniden deneme kodda yok; yeniden koşu yeni gate'li prosedür ister). Çözücü örüntüsü (`unstable_then_fail`, `maxdev`) listelenir |
| Kullanıcı L-val'i hiç istemezse | `--labelval-waived "<kullanıcı kararı>"` ve veri kartı iddia sınırı "IEEE39 CCT etiketleri 5 s pencereyle, bağımsız doğrulamasız; yanlış-güvenli yönde yanlılık dışlanmadı" (plan :41; `write_lock39.py:37`); L-val klasörü oluşmamış olmalıdır |

## 7. Test hijyeni (AGENTS kural 1)

- Yalnız `split = train` satırları ayrıştırılır; val, cal, test ham satırı anahtarından (`g<gid>`) okunur ve **ayrıştırılmadan** atlanır; sayıları `read_stats`'a yazılır (`labelval39.py:81-94`; ana koşu dry: val 720, cal 480, test 711) [S]. Örnek noktalar için `points.json` yalnız eğitim noktalarını tutar (`:155-166`); dosya bütünüyle yüklenir, seçilmeyen noktaların hiçbir değeri kullanılmaz [S, kod okuması].
- `labels.json` okunmaz; girdi SHA'ları yalnız `s4_cct.jsonl`, `s5_refine.jsonl`, `points.json` içindir (`:308`).
- Değerlendirme istatistiği (çevrilme, üçler kuralı, `by_G`, `by_κ`) yalnız eğitim örneğindedir; test/cal/val bölmesinde hiçbir sayım ya da istatistik yoktur.
- `ieee39_full_v1*` çıktıları yazılmaz (`check_out`, `:243-247`).
- Test gate'i: `read_stats.skipped_*` yalnız sayım olarak yer alır.

## 8. Çıktılar, SHA kaydı, yedek, gate

- **`runs/ieee39_labelval_v1/`:** `manifest.json` (`script_sha`, `gen_core39_sha`, `freeze_sha`, `consts`, `rng`, `n`, `unsafe_subsample`, `runs`, `inputs`, `phase_done_sha`, `split_sha`, `sample_keys`, `unsafe_keys`, `estimate`, `manifest_id`), `trials.jsonl` (her birim, probe ve takip), `report.json` (`theta`, `n_safe_sampled`, `n_unsafe_sampled`, `n_units`, `by_run`, `per_kappa`, `flips_at_theta`, `bound_violations`, `tf_tpost15`, `inconclusive`, `rule_of_three`, `cost`, `directionality`, `criterion`, `manifest_id`, `sample.by_G`) [S, `labelval39.py:216-237, 324-326`].
- **Kaydedilecek SHA'lar (DURUM'a):** üç dosya, `manifest_id`, `script_sha` (= `3efb6814…` olmalı), girdi SHA'ları; **dondurulmuş kartın SHA'sı dondurma anında DURUM'a yazılır**.
- **E: yedeği:** §4.4 (plan :75).
- **Gate (L-val sonuç):** kontroller: `manifest.script_sha` = `3efb6814…`; `gen_core39_sha` = `e6de3220…`; `freeze_sha` = `cbf194f4…`; girdi SHA'ları ve `phase_done_sha` o anki dosyalarla aynı (`write_lock39.py:183-184` ile aynı denetim); örnek, kuru çalıştırmanın `sample.keys` listesiyle aynı; `rule_of_three`, `cost` ve `by_G` sayıları; çevrilme/sonuçsuz/`bound_violations` listeleri; §5.5 ek kontrolü; `ieee39_full_v1*` altında yeni dosya olmaması; test hijyeni (`read_stats`). **Gate, çevrilme, sonuçsuz, `bound_violations`, üçler kuralı ve ölçütü `trials.jsonl`'dan bağımsız yeniden hesaplar** (§5.1 tablosundaki kural; labelval'in işlevlerini kullanmadan): her birim için `trial.res`, `followup.res` ve tc/θ ilişkisinden sonuç sınıflanır; sayımlar `report.json` ile birebir eşleşmelidir, uyuşmazlık BLOCK'tur. PASS ya da çevrilme/sonuçsuz bulgusu §6 yoluna girer.

## 9. Kullanıcıya sunulacak TDS onay metni (sayılar C:'deki kuru çıktıyla yenilenir; aşağıdaki değerler E: yedeği, yalnız ana koşu [S])

> **L-val (IEEE39 CCT etiket doğrulaması): TDS harcaması onayı.** Eğitim bölmesinden 100 güvenli etiketli CCT araması seçilir (yalnız S\* κ'ları: Line_4@2 = 50, Line_17@10 = 50; marj bandı başına 25; ≈ 96 G = 1 + 4 G = 0). Her aramada `cct_lo`'yu belirleyen deneme iki ayrı koşuyla yeniden koşulur: (1) arıza sonrası pencere 15 s, (2) adım h = 1/480. **100 × 2 = 200 yeniden koşu ≈ 658,5 üretim-TDS eşdeğeri.** İsteğe bağlı E1: θ yakınında 20 güvensiz arama için h = 1/480 ile **+20 koşu ≈ +80 eşdeğer** (toplam **220 koşu ≈ 738,5 eşdeğer**). Tek süreç; ≈ **1,3 sa** (E1 ile ≈ 1,4 sa) [Ö: 520 TDS/sa/süreç]; üst sınır ≈ 2× (≈ 2,5 sa; her birim en çok bir takip denemesi ekler). Duvar saati tavanı kodda yoktur. Ana ve ek koşu çıktıları yazılmaz; çıktı `runs/ieee39_labelval_v1/`. Başka TDS/statik koşu eşzamanlı çalışmaz. **Ölçüt:** θ = 250 ms'de 0 çevrilme ve 0 sonuçsuz koşu. Çevrilme ya da sonuçsuz koşu olursa B2 durur ve karar size gelir (EK60 (v)/(vi); düzeltme ancak sözleşme değişikliği ve gate ile). Sınırlar: kanıt güvenli → güvensiz yönde (E1'siz) ve yalnız S\* κ'larında; üçler kuralı üst sınırı ≈ %3,0 örnek tasarımı karışımı içindir. **"Line_11@6 etiketleri (güvenli ve güvensiz) L-val'de örneklenmedi ve doğrulanmadı; bu κ'da 300 ms üstü çözücü başarısızlık bölgesi ve t_c = 0,5 s'de maxdev ≈ 170° fail örüntüsü kayıtlıdır (DURUM:312; sözleşme :139); L-val sonucu bu κ'ya genellenmez."**
> Onaylıyor musunuz? Seçenekler: (a) n = 100, K = 20 (önerilen); (b) n = 100, K = 0; (c) n = 150, K = 0 (987,9 eşdeğer, ≈ 1,9 sa); (d) L-val yapılmaz (waiver + iddia sınırı).

## 10. Kullanıcı kararları (öneriyle)

| # | Karar | Öneri |
|---|---|---|
| U1 | L-val TDS onayı (§9) | **(a) n = 100, K = 20** |
| U2 | `--n` | **100** (150: +%50 maliyet, sınır %3,0 → %2,0) |
| U3 | E1 güvensiz alt örnek K | **20** (+80 eşdeğer); kullanıcı yalnız pencere yanlılığını sınamak isterse K = 0 |
| U4 | Örnekleme çerçevesi | **Olduğu gibi (G = 1 + az G = 0), iddia kapsamı S\* ve G dökümüyle yazılır**; G = 1-yalnız gate'li kod değişikliği ister |
| U5 | Üçler kuralı ifadesi | **Örnek tasarımı karışımı için; popülasyon sınırı değil** (§5.4) |
| U6 | `bound_violations` > 0 ise iddia | **CCT değeri/marj iddiası sınırlanır**, y\* iddiası sürer (§5.3) |
| U7 | Başlatıcı | **`--lock-run`** ile, arka planda, `CIKIS` satırı |
| U8 | Kart dondurma adı `on_kayit/IEEE39_KOSU_KARTI_LVAL.md` | **Evet** |

## 11. Kanıt sınırı ve belirlenemeyenler

- Süre kestirimi adım oranına dayanır [Ö]; 520 TDS/sa/süreç ana koşu ortalamasından türetildi (dört süreç, farklı iş yükü). Ek koşu eklenince havuz, örnek anahtarları ve eşdeğerler kuru koşuyla yenilenmelidir.
- `labelval39.py --selftest` ve gerçek `Backend` bu görevde koşulmadı (ANDES yasak); P6 kökün işidir. Kurulum maliyeti adımla orantılı olmadığından gerçek süre sapabilir.
- Çevrilme riskinin (özellikle marj < 5 ms bandında, h = 1/480'in ayrıklaştırma etkisiyle) pencere yanlılığından ayrıştırılması koda yazılı değildir; gate ve kullanıcı yorumlar. Ölçütün sıfır toleransı bu bandı bilinçli olarak içerir (plan :98).
- Statik komutla `--lock-run` denenmedi (S-a39/S-b39 kartlarında); L-val TDS işidir, sarmalayıcı kalıbı ana/ek koşularla aynıdır (`baslat_ext.sh`).
- Kodda `main()`'in başarı çıkış kodunu `sys.exit` ile vermediği okumadan çıkarıldı [doğrula, `labelval39.py:326-327, 478-481`]: `CIKIS 0` her durumda gelebilir; sonuç `report.json`'dan okunur.
