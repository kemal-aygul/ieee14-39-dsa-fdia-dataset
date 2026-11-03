# Aşama S — IEEE14 statik türev adımı (sözleşme taslağı)

**Durum:** Taslak, 2 Kasım 2026. Kök ajan birleştirip gate-reviewer'a verecek. Hiçbir koşu yapılmadı; bu belge yalnız tanım ve öneridir.
**Yerine geçmez:** `on_kayit/VERI_URETIMI_TANIMLARI_v1.3.md` (dondurulmuş, SHA `1f5ce8d0…`). Bu taslak v1.3'e **ek** (Ek S) olarak önerilir; v1.3 metni değiştirilmez.
**Esas kaynaklar:** rehber v3.1 (`exploration/rehber_v3.1_metin.txt`, "R §x"); v1.3 §7–§14; `docs/ML_EXPERIMENT_CONTRACT.md` §6–§7; `docs/PROJECT_STATE.md` 1–2 Kasım ekleri; `generator/gen_core.py` (SHA `2dae1641…`, dondurulmuş); `generator/pilot.py` ve `runs/pilot_v1/`.

**Kanıt etiketleri:** [R] rehber hükmü · [K] var olan karar · [Ö] bu taslağın önerisi · [S] ölçülmüş sonuç (dosya yolu yanında) · [E] bu taslak için yapılan küçük keşif ölçümü (düz başlangıçta H, tek tohum; kanıt değildir) · [A] açık karar, kullanıcıya gider.

---

## 0. Özet

- Dinamik adım bitti ve analiz kümesi kilitli [S, `on_kayit/analiz_kumesi_kilidi_ieee14.json`, SHA `e9f28266…`]: 120 grup, 3.600 nokta (G = 1: 3.000, N-1: 600), her noktada gürültüsüz h(x*) (92 kanal) saklı [S, `runs/full_v1/points.json`, `runs/full_v1_ext_1342feda/points.json`]. Statik adım üretilmedi.
- v1.3 §13.2'ye göre statik adım A6, A8 ve A9 kapanmadan başlayamaz [K]. Bu taslak adımı ikiye böler [Ö]: **S-a** (gürültü + SSE; yalnız A6 gerekir) ve **S-b** (siber türevler; A8 ve A9 gerekir). Bölme, v1.3 §13.2'nin ön koşul cümlesini değiştirdiği için yeni ek ve gate gerektirir (§4).
- A6 önerisi: taslak σ korunur (V 0,01; P 0,02; Q 0,03 pu; telemetri aynı; sanal 1e-4) ve kaynağı yazılır (§2). A8 önerisi: C3 için reddetme kurallı "akla yatkın hedef durum" ve C2/C2o/C3'te jeneratör telemetrisinin tutarlı değiştirilmesi (§3). A9 önerisi: D1 kanal kaybı p ∈ {0,05; 0,10; 0,20; 0,30}; D2 bara-RTU kaybı k ∈ {1, 2}; D3 = tutarlı C2 + bağımsız D1 (p = 0,10); gözlemlenebilirlik sayısal rank ile; NaN + `mask_avail` (§5).
- Koşu kartları §6, kilit eki §7, tamamlanma ölçütü ve kullanıcı soruları §8.

---

## 1. Girdi durumu ve değişmez sınırlar

| Öğe | Durum | Kanıt |
|---|---|---|
| Noktalar | 2 × 1.800 = 3.600; her koşuda 300 çapa + 300 kayma + 900 yük basamağı + 300 N-1; hepsi arızasız benzetimi geçmiş (`flat_ok` 1.800/1.800 her koşuda) | [S, `points.json` iki koşu; sayım bu taslak için okundu] |
| Nokta alanları | `th`, `V`, `u` (20 dal durumu), `pg`, `qg`, `h_true` (92 = 82 WLS + 10 telemetri), `split`, `group_id`, `dispatch_id`, `op_id`, olay alanları | [S, aynı dosyalar] |
| Etiketler | `labels.json` iki koşuda; periyot biriminde; kilit SHA'ları kilit dosyasında | [S, kilit dosyası] |
| Kod çekirdeği | `gen_core.py` SHA `2dae1641…` dondurulmuş; h(x), `jac`, `wls`, `measure`, `attack_offset`, `attack_stealthy`, `RTU` eşlemesi, `load_schema`, `t7_check`, `content_check` burada | [K, v1.3 §13.3 değişmezlik] |
| Özellik şeması | `feature_schema.json` sürüm 1.2.1, SHA `e6ccf95a…` (iki koşunun manifestindeki değerle aynı) | [S, manifestler; SHA bu taslak için yeniden hesaplandı] |
| Pilot statik kanıtı | 180 nokta × 2 gürültü; temiz, C1, C2, C2o; SSE 1.440/1.440 yakınsadı; T2 5,8e-10; T3 KS p 0,64, ortalama J 54,7 (sd 55); T16 3,0e-8; T5: sinsilik testinden geçen temiz 287/360, C2 287/360, C2o 287/360, C1 12/360 | [S, `runs/pilot_v1/report.json`] |
| Kod sınaması v1.2 statik kısmı | T2, T3 (p 0,36), T4, T16, T7 pozitif + 2 negatif, içerik sınaması geçti | [S, `runs/codetest_v12/report.json`] |

Değişmezler [K]: `gen_core.py` ve v1.3 metni değiştirilmez; yeni kurallar eke yazılır. Kilitli dinamik dosyalar değiştirilmez (§7). Test bölmesi kayıtlarının istatistiği geliştirme sırasında incelenmez (ML sözleşmesi madde 3; §7.3).

---

## 2. A6 — σ değerleri ve kaynağı

### 2.1 Mevcut taslak ve ölçülmüş davranışı

| Grup | σ (taslak, kodda `SIG_OF`) | Not |
|---|---|---|
| V (14) | 0,01 pu | |
| P / Q enjeksiyonu (13 × 2) | 0,02 / 0,03 pu | bara 7 hariç |
| P / Q dal akışı (20 × 2, gönderen uç) | 0,02 / 0,03 pu | |
| Sanal ölçüm, bara 7 (2) | 1e-4 | z ve h'de tam sıfır yazılır; saldırılamaz |
| Jeneratör telemetrisi P / Q (5 × 2) | 0,02 / 0,03 pu | WLS dışında |

Taslak σ ile ölçülen davranış [S, `runs/pilot_v1/report.json`]: T2, T3 ve T16 geçti; SSE yakınsamama 0. Etiketler σ'ya bağlı değildir [K, v1.3 §14 A6]. σ şunları etkiler: SSE hata düzeyi, J/χ² davranışı, fiziksel olayların ayırt edilebilirlik eşiği ([E, v1.3 §5] taslak σ ile ≥ 10 MW, σ/2 ile ≥ 5 MW) ve sinsi saldırı büyüklük dağılımı (‖Δh/σ‖, v1.3 §9). Bu yüzden A6, S-b'den önce ve S-a'dan önce kapanmalıdır; sonradan değişirse S-a ve S-b birlikte yinelenir.

### 2.2 Literatür (bu taslak için 2 Kasım'da erişildi)

Bütün kaynaklar ikincil ya da pratik kılavuz düzeyindedir; birincil standart metinleri (IEC 61869-2 tabloları, Abur & Expósito kitabının kendisi, PJM Manual 01 §5) görülmedi. Kaynak dosyaları arşivlenmedi; A12'deki gibi bir arşiv (`kaynaklar/sigma/`) S-a'dan önce istenebilir [A].

| # | Kaynak | Gördüğüm | Değer |
|---|---|---|---|
| L1 | pandapower belgeleri, "State Estimation" (çevrimiçi; Abur & Expósito 2004'ü arka plan kaynağı olarak gösterir). URL: https://pandapower.readthedocs.io/en/stable/estimation.html | Tam sayfa metni | "Typical measurement errors are 1 % for voltage measurements and 1-3 % for power measurements." |
| L2 | A. Abur, A. Gómez Expósito, *Power System State Estimation: Theory and Implementation*, CRC Press, 2004 | **Görülmedi**; yalnız L1 ve L5'in atfı | Ölçüm ağırlıkları ve hata modeli bölümü; sayısal tablo doğrulanmadı |
| L3 | PJM, "2222: Telemetry Requirements", DISRS sunumu, 1 Eylül 2026 (M. Belenky). URL: https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/disrs/2026/20260901/20260901-item-05---telemetry-requirements-for-der-aggregation-resources---presentation.pdf | Slayt 3 (PDF okundu) | Piyasa telemetrisi (MW) doğruluğu ±%2 (kapasite, enerji, regülasyon, rezerv). Gerilim için değer yok. |
| L4 | PJM Metering Task Force, *Final Proposal Report*, 22 Temmuz 2016. URL: https://pjm.com/-/media/committees-groups/committees/oc/20160809/20160809-item-10-metering-task-force-final-proposal-report.ashx | 7 sayfa okundu | Doğruluk "gerçek değerden en büyük kabul edilebilir yüzde sapma" olarak tanımlanır (okumadan yüzde). Sayısal sınır verilmez; Manual 01 §5'e atıf. |
| L5 | S. Li, "Exploiting sparse structures and synergy designs to advance situational awareness of electrical power grid", arXiv:2412.15105, 2024 (tez). URL: https://arxiv.org/abs/2412.15105 | Yalnız özet ve arama alıntısı | Arama alıntısı: SCADA/RTU V, I, P, Q verisi ±%2 (PJM'e atıfla), 2–10 s güncelleme. Metin doğrulanmadı. |
| L6 | IEC 61869-2 / IEEE C57.13 doğruluk sınıfları; ctlsys.com özeti. URL: https://ctlsys.com/support/ct-accuracy-standards/ | Özet sayfası | Ölçü CT sınıfları 0,2 / 0,5 / 1,0 → anma akımında ±%0,2 / ±%0,5 / ±%1,0 oran hatası; %20 anma akımında sınıf 1,0 için ±%1,5, %5'te ±%3. IEEE C57.13: 0,3 / 0,6 / 1,2. Standart metni görülmedi. |
| L7 | J. Zhong, A. Abur, "Auto tuning of measurement weights in WLS state estimation", IEEE Trans. Power Syst., 19(4), 2004 | Yalnız özet (arama alıntısı) | σ'ların geçmiş taramalardan kestirilmesi; sabit σ'ya alternatif |
| L8 | Eşitlik kısıtlı SSE / Hachtel (sanal ölçümün büyük ağırlığı ve kötü koşullanma); ikincil: arXiv:1806.03484, par.nsf.gov/10125889 | Yalnız arama alıntıları | Büyük ağırlıklı sanal ölçüm kötü koşullanma kaynağıdır; kabul gören çözüm eşitlik kısıtıdır |

Yorum [Ö]: Literatür "okumanın yüzdesi" cinsinden konuşur (%1 V, %1–3 güç; ölçü trafosu sınıfları anma akımına göre). Bizim σ'larımız 100 MVA tabanında **mutlak pu** değerlerdir. 1 pu'luk bir akışta 0,02 pu = %2 (L1, L3 ile uyumlu). Küçük akışlarda oran büyür: bara 5 yükü 7,6 MW iken σ_P = 2 MW, yani %26. Bu, "tam ölçek yüzdesi" yorumuna karşılık gelir ve tek sabit σ ile gerçekçi bir alt sınırdır. Kanal başına okumaya bağlı σ (seçenek A6-2) daha gerçekçi, ama kâhin bilgisine bağımlılık doğurur (aşağıda).

### 2.3 Sanal ölçüm (σ = 1e-4): J/χ² ve R §8.3

- Pilot ölçümü [S]: 82 kanal, n = 27, sd = 55; temiz J ortalaması 54,7; KS p 0,64. Yani sanal ölçümler T3'ü bozmuyor. Neden: z ve h'de sanal kanallar tam sıfır yazılır (`h_full`, `measure`), x̂'de h(x̂)_ZI ≈ 0 olur; katkı ≈ 0'dır. Serbestlik derecesi 82 − 27 = 55, "80 gerçek sensör − 25 serbest durum" ile aynıdır. Sanal ölçümlerin Ω_ii değeri ≈ 1e-13 [E]; `wls` bunları r_N'de 0'a ayarlar (Ω_ii > 1e-10 koşulu). Bu uygundur: r_N sınaması sanal kanalları kapsamaz.
- Koşullanma [E, bu taslak, düz başlangıç]: cond(G) ≈ 5,2e6 (sanal σ = 1e-4); σ = 0,01 olsaydı ≈ 1,3e3. IEEE39'da ≈ 1e10 ölçüldü [S, `docs/PROJECT_STATE.md`, 2 Kasım IEEE39 kod sınaması]. 1e-4 çift duyarlıkta güvenli; T2 (1e-6) ve T16 (1e-4) pilotta sağlandı [S]. Yine de IEEE39'a taşınırken Hachtel/eşitlik kısıtı değerlendirilmelidir (L8); bu fazda `wls` dondurulmuş olduğu için değişmez [K].
- R §8.3: "Türetilmiş ölçümler bağımsız yeni sensörler gibi değerlendirilmez." Sanal ölçüm sensör değil, model bilgisidir. Sonuç kuralları [Ö]: (i) hiçbir DoS türevinde düşürülmez; (ii) saldırılamaz (zaten `ATTACKABLE = False`); (iii) raporlarda "gerçek sensör sayısı" m_sensör = 80 + 10 telemetri = 90 ayrı yazılır; `dof = m_avail − 27` sayımında sanal ölçümler m_avail'e dâhildir (χ² sd ile tutarlı), ama "kayıp kanal oranı" paydası 90'dır; (iv) `channel_meta` sanal kanalları `virtual` olarak işaretler (şu an `KIND` yalnız 'P'/'Q' diyor; §6.4'teki yeni `channel_meta` alanı bunu ekler).

### 2.4 Seçenekler ve öneri

| Seçenek | Tanım | Lehte | Aleyhte |
|---|---|---|---|
| **A6-1 (önerilen)** | Taslak σ aynen: V 0,01; P 0,02; Q 0,03; telemetri 0,02/0,03; sanal 1e-4. Kaynak: L1 (%1 V, %1–3 güç), L3 (±%2 MW), 1 pu'da yüzde eşleniği | Pilot ve kod sınaması bu σ ile geçti [S]; eşik ve büyüklük kalibrasyonları ([E] 10 MW) bu σ ile yapıldı; hiçbir kâhin bağımlılığı yok | Küçük akışlarda bağıl hata büyük; tek sabit değer |
| A6-2 | Okumaya bağlı σ_i = max(σ_taban,i; k·\|z_i\|), k = 0,02 (P), 0,03 (Q), 0,01 (V) | L1/L3'e daha yakın | σ, z'den (gürültülü) türetilir; R kayda bağımlı olur; T3 yaklaşık kalır; saldırgan z'yi değiştirince σ da değişir (tanım karmaşası); `sigma` özelliği saldırı kanalı olur |
| A6-3 | Daha küçük σ: V 0,005; P 0,01; Q 0,015 | Ayırt edilebilirlik 5 MW'a iner [E] | Olay/saldırı dengesi yeniden kalibre edilmeli; pilot kanıtı geçersizleşir |
| A6-4 | A6-1 birincil + önceden kayıtlı ikincil gürültü kümesi (σ/2) | Duyarlılık raporu | Kayıt sayısı ×2; S-b'de de ×2 |

Telemetri σ için alt seçenek [A]: (T-a, önerilen) enjeksiyonla aynı 0,02/0,03 — telemetri "ayrı grup ama aynı sınıf sensör" varsayımı; (T-b) daha sıkı 0,01/0,015 — jeneratör ölçüleri genelde daha iyi sınıftır (L6 sınıf 0,2–0,5), ama bu durumda telemetri G1 taban çizgisini (v1.3 §6.4) daha da güçlendirir ve karşılaştırmayı telemetri lehine kaydırır.

Öneri: **A6-1 + T-a.** R'nin gerçek σ ile eşleştiği varsayımı (R = diag σ²) v1'de sabittir; uyumsuz R deneyi (eski sözleşme K3) kapsam dışıdır ve ileride ayrı ön kayıtla yapılır [Ö].

---

## 3. A8 — C3 tanımı ve jeneratör telemetrisi tutarlılığı

### 3.1 Mevcut C2/C2o kurgusu ve sorunu

`attack_stealthy` [S, `gen_core.py`]: 1–3 hedef bara seçer; o baraların θ ve V bileşenlerine N(0,1) yön verir; ‖a/σ‖'yı hedef büyüklüğe ölçekler (büyüklük, G = 1 komşuların ‖Δh/σ‖ dağılımından çekilir); bara 7 sanal ölçümünü 5 Newton adımıyla korur; telemetriye dokunmaz. Keşifte [S, v1.3 §9] rastgele yönlü C2'ye artık tabanlı yöntemler AUC 0,50 verdi; MLP ≈ 0,78 aldı ve bu başarı mantıksız hedef durumlardan (örneğin negatif yük) geliyordu. C3'ün gerekçesi budur [K].

İkinci sorun (N5): bara 1 ve 8'de yük yoktur. Bu baraların enjeksiyonunu değiştiren ama telemetriyi değiştirmeyen bir saldırı, `z_P1 − z_Pg1` farkıyla kendini ele verir. §6.4 nedeniyle G1 en önemli hedeftir.

### 3.2 C3: akla yatkın hedef durum (işlemsel tanım) [Ö]

**Saldırganın bilgisi:** C2 ile aynı: x̂ (aynı gürültü örneğinin düz başlangıçlı WLS kestirimi), şebeke modeli, yük/üretim zarfı (aşağıdaki sabitler). x* bilinmez. Kâhin sürümü (C3o) üretilmez; C2o zaten üst sınırı verir.

**Hedef durum:** x_t = x̂ + c. Saldırganın göstermek istediği enjeksiyonlar S_t = h_inj(x_t) (bara P, Q) ve gerilimler V_t = x_t'nin V kısmı.

**Kabul kuralları (hepsi birlikte sağlanmalı):**

| # | Kural | Sabitler (vaka ve v1.3 §4–§5'ten) |
|---|---|---|
| K1 | Gerilim: V_t,k ∈ [0,94; 1,06] her barada | v1.3 §4 ret sınırı |
| K2 | Sanal bara 7: P_t = Q_t = 0 (Newton düzeltmesi, C2'deki gibi); kalıntı ≤ 1e-8 | gen_core |
| K3 | Saf yük baraları (4, 5, 9, 10, 11, 12, 13, 14): P_t,k ≤ 0 ve \|P_t,k\| ≤ P_üst,k; P_üst,k = 2,0 × 1,2 × 1,05 × P0_k (yük zarfı: α ≤ 1,2, jitter ≤ %5, basamak ≤ +%100). Q_t,k / P_t,k ∈ [0,7; 1,3] × (Q0_k / P0_k) (sabit güç faktörü varsayımının ±%30 toleransı) | `P0`, `Q0` vakadan |
| K4 | Yalnız üretim baraları (1, 8): P_t,k ≥ 0; bara 1: P ∈ [0,5; 1,05]; bara 8: P ∈ [0,3; 0,8]; Q: bara 8 ∈ [−0,06; 0,24]; bara 1 Q serbest, \|Q\| ≤ 1 pu | v1.3 §4 slack penceresi, PV aralıkları, Q sınırları |
| K5 | Karma baralar (2, 3, 6): P_t,k = P_gen − P_yük ayrışımı var olmalı: P_gen ∈ [PV_LO, PV_HI] (0,1/0,1/0,3 … 0,8), P_yük ∈ [0, P_üst,k], Q_gen ∈ [QMIN, QMAX]. Saldırgan ayrışımı seçer (§3.3 kuralına göre) | aynı |
| K6 | Bütünlük: supp(a) ⊆ A (erişim modeli); hedef baralara komşu kanallar a'ya girer; telemetri §3.3'e göre | R §11 |

**c'nin örneklenmesi:** C2 ile aynı yön/büyüklük çekilişi (tohum akışı §6.3); K1–K6 sağlanmazsa yeni yön çekilir; en çok K_dene = 20 deneme. Hiçbiri geçmezse kayıt üretilmez, `attack_log.jsonl`'a `feasible = 0`, `reason = c3_infeasible`, deneme sayısı ve ilk ihlal kodu yazılır. **Ölçekleme değil, ret** uygulanır: büyüklüğü küçülterek kabul ettirmek, saldırı büyüklük dağılımını olay dağılımından uzaklaştırır (R §12 örtüşme şartı). Kabul oranı aile/erişim/bant bazında raporlanır (T5'e ek). Durdurma: ilk 500 denemede kabul < %50 ise S-b durur, K3/K5 toleransları kullanıcıya götürülür (önceden kayıtlı).

**Alternatifler [A]:**
- C3-sıkı (yukarıdaki).
- C3-gevşek: yalnız K1–K4 (karma bara ayrışımı aranmaz). Daha yüksek kabul; "akla yatkınlık" zayıflar.
- C3-yansıtma: ret yerine c'yi kabul bölgesine yansıt. Reddedilir (büyüklük dağılımı bozulur).

### 3.3 Telemetri tutarlılığı (C2, C2o, C3 için ortak kural) [Ö]

| Seçenek | Kural | Sonuç |
|---|---|---|
| T0 (pilot) | Telemetri değişmez | Bara 1/8 saldırıları kendini ele verir; sınıflandırıcı için kısa yol; "sinsi" ailesi sinsi olmaz |
| **T1 (önerilen)** | Kural **hedef kümeye değil, enjeksiyonu değişen jeneratör baralarına** uygulanır (gate turu 1, bulgu 3): saldırı sonrası \|ΔP_inj,k\| ya da \|ΔQ_inj,k\| > 1e-9 pu olan her jeneratör barası k için o makinenin telemetrisi tutarlı değiştirilir. Neden: `attack_stealthy` slack barasının durumunu hiç hedeflemez (`gen_core.py` `i != REF`, REF = bara 1), ama bara 2 ya da 5 hedeflendiğinde bara 1 enjeksiyonu değişir; bara 7 hedeflendiğinde bara 8 enjeksiyonu değişir. Bara 1, 8'de a_Pg = ΔP_inj, a_Qg = ΔQ_inj (yük yok). Karma baralarda (2, 3, 6) saldırgan ΔP_inj'in tamamını üretime yükler (a_Pg = ΔP_inj) **eğer** P_gen + ΔP_inj ∈ [PV_LO, PV_HI]; aksi hâlde yüke yükler (telemetri değişmez). Q için aynı kural Q sınırlarıyla. Telemetri kanalı A'da değilse saldırı o hedefle **yapılamaz** (`feasible = 0`, `reason = telemetry_not_accessible`); yeni hedef çekilir (K_dene içinde) | Erişim kısıtlı modelde telemetrinin koruyucu etkisi ölçülebilir olur; tutarlılık `telemetry_consistent = 1` ile kaydedilir |
| T2 | Her sinsi saldırı iki sürümle üretilir (T0 ve T1 ayrı `attack_id`) | Katmanlı rapor; kayıt sayısı sinsi aileler için ×2 |

Öneri: **T1** birincil. C1 (sabit ofset) kuralın dışındadır: zaten tutarsızlık üretmesi beklenen "kolay" ailedir ve `ATTACKABLE` içinde telemetri kanallarını da seçebilir. Kayıt alanları: `telemetry_consistent` (meta), `a` telemetri bileşenleri (kâhin), `mask_true` telemetriyi kapsar.

Not: Karma bara ayrışımı saldırganın "akla yatkın" tercihidir; farklı bir ayrışım kuralı (orantılı paylaşım) ikincil seçenek olarak yazılabilir [A].

---

## 4. Statik adımın ikiye bölünmesi: S-a ve S-b [Ö]

**Dayanak:** R §20 "ilk kodlama hedefi temiz ölçümler → SSE → öğrenilmiş DSA hattıdır. Siber bileşenler bu doğrulanmış referansa eklenir." R §9 teslim koşulu: "Saldırı eklenmeden temiz akış doğrulanmış olmalı." R §18 sıra: 2 (ölçüm hattı ve temiz SSE) → 3 (temiz DSA) → 4 (saldırılı eşlenikler).

| | S-a (temiz) | S-b (siber) |
|---|---|---|
| Üretir | z_clean (4 gürültü örneği), x̂, r, r_N, J, iters, se_code; `mask_avail` = hep 1 | C1, C2 (3 erişim modeli), C2o, C3, D1, D2, D3 |
| Ön koşul | A6 kapalı; bu ek gate PASS | S-a raporu gate PASS; A8, A9 kapalı; Ek S-b gate PASS |
| Girdi | kilitli `points.json` ×2 | S-a çıktısı (kilit eki ile) |
| Sonraki iş | M1 Adım 5 (temiz DSA eğitimi) S-b beklemeden başlayabilir | M1 Adım 6–9 |

**v1.3 ile ilişki:** v1.3 §13.2 "Ön koşullar: A6, A8, A9 kapanmış olmalı" tek adım için yazılmıştır. Bu bölme ön koşulu S-a için A6'ya daraltır. v1.3 dondurulmuş olduğu için bu değişiklik **Ek S** (S-a) ve **Ek S-b** (S-b0) olarak yazılır ve gate'ten geçer; v1.3 metni ve SHA'sı değişmez [K, §13.3 değişmezlik]. Ek S, §13.2'deki "T2–T7, T8, T13b, T16 geçer; T5 rapordur" ölçütünü S-a (T2, T3, T7, T8, T13b-a, T16) ve S-b (T4, T5, T6, T7, T8, T13b-b, T16) olarak ayırır.

**Bağımlılık uyarısı:** S-b'nin saldırı büyüklükleri ‖Δh/σ‖ ile σ'ya bağlıdır ve C2/C3 x̂'yi S-a'dan alır. S-a değişirse S-b yeniden üretilir; tersi gerekmez.

---

## 5. A9 — DoS tanımı [Ö]

Rehberde DoS bölümü yoktur; DoS, V2 varsayımındaki "erişilebilirlik" kararıdır [K, v1.3 §2]. Başvurunun Katman 0 tanımı z_DoS = O ⊙ (h(x) + v); kümede NaN + maske ile temsil edilir [K, eski `VERI_SOZLESMESI.md` §6; bu madde hâlâ geçerli sayıldı]. Sensör kanalı sayısı 90 (80 WLS + 10 telemetri); 2 sanal ölçüm asla düşmez (§2.3).

**RTU tanımı [K, gen_core `RTU`]:** Her kanal bir baraya bağlıdır: V, P, Q enjeksiyonu kendi barasına; Pf, Qf gönderen uç barasına; Pg, Qg jeneratör barasına. 14 RTU; kanal sayıları bara 1…14: 7, 9, 5, 9, 3, 11, 5, 5, 7, 5, 3, 5, 5, 3 (WLS) + telemetri bara 1, 2, 3, 6, 8'de 2'şer [E, sayım].

**Keşif gözlemlenebilirliği [E, düz başlangıç H, sayısal rank, sanal ölçümler korunarak]:** tek RTU kaybı 14/14 gözlemlenebilir (taban ve 19 N-1 topolojisinin hepsinde); ikili RTU kaybı 91/91 gözlemlenebilir; üçlü 8/364 gözlemlenemez; rastgele kanal kaybında gözlemlenemez oran p = 0,3'te 0/300, p = 0,4'te ≈ %1,7, p = 0,5'te %5, p = 0,6'da %36. Bu sayılar yalnız düz başlangıç H içindir; üretimde her kayıtta ayrıca sınanır.

| Aile | Tanım | Parametre seçenekleri | Öneri |
|---|---|---|---|
| D1 | Bağımsız Bernoulli kanal kaybı, 90 sensör kanalı üzerinde | p ∈ {0,05; 0,10; 0,20; 0,30} (kayıt başına eşit olasılıkla çekilir, `dos_rate` meta); alternatif tek p = 0,10; alternatif {0,1; 0,3; 0,5} (stres) | {0,05; 0,10; 0,20; 0,30}; ≥ 1 kanal kaybı garanti (0 kayıp çekilirse yeniden çekilir) |
| D2 | Bütün RTU kaybı | k = 1 (14 bara döngüsel, eşit sayıda); k ∈ {1, 2} (2/3 : 1/3); k ∈ {1, 2, 3} | k ∈ {1, 2}; seçim tekdüze rastgele, `rtu_lost` meta |
| D3 | FDIA + DoS | (a) bağımsız: aynı gürültü örneğinin **tutarlı C2 (tam erişim)** saldırısı + D1 p = 0,10, saldırılan kanallar (supp(a)) kayıptan muaf; (b) koordineli: saldırgan, hedefi açığa çıkaran kanalları (örneğin G1 telemetrisi) düşürür | (a); (b) ikincil ve ayrı ön kayıt gerektirir | 
| D-hedefli (eski D3) | Gözlemlenebilirliği bozmaya yönelik seçili kayıp | Üretilmez; v1.3 D1–D3 listesinde yok | — |

**Gözlemlenebilirlik ve kestirim kuralı:** Mevcut WLS kanallarıyla (sanal dâhil) düz başlangıçta H kurulur; ağırlıklı H'nin tekil değerleri ile rank hesaplanır (s_min / s_max > 1e-8 → rank tam). `observable = 1` ve `dof = m_avail − 27 ≥ 1` ise WLS çalışır; aksi hâlde `se_code = 'unobservable'`, x̂, r, r_N, J NaN, `stealth_pass` tanımsız (NaN), kayıt silinmez (R §12.1: yakınsamama/gözlemlenemezlik ayrı kodlanır, DSA akışına girmez). Yakınsamayan (`nonconv`, `singular`) aynı biçimde kodlanır.

**NaN ve maske anlamı:** `mask_avail[i] = 0 ⇔ z[i] = NaN` (T6). `sigma` değişmez. r ve r_N kayıp kanalda NaN; J yalnız mevcut kanallardan. χ² kritik değeri kayda göre `dof` ile hesaplanır (`chi2.ppf(0.99, dof)`); `J_CRIT` sabiti yalnız tam kümede geçerlidir. Ω_ii ≈ 0 olan kanallar (kritik ölçümler; DoS sonrası sayısı artar) r_N'de 0 yazılır ve `n_critical` meta alanına sayılır. Telemetri kanalları D1'de aynı p ile, D2'de barasının RTU'suyla düşer. D3'te `c_A = 1`, `dos = 1`; `mask_true = supp(a)`. D1 ve D2'de `c_A = 0`, `dos = 1` (FDIA yok; yalnız erişilebilirlik kaybı). **"Temiz" tanımı:** DSA eğitimi, M2 A kolu ve B2 geçme sınaması dahil her yerde temiz = `c_A = 0 ∧ dos = 0`; yalnız `c_A = 0` filtresi DoS kayıtlarını da alır ve kullanılmaz (gate turu 1, bulgu 2).

**Kod sınırı:** `gen_core.wls` maske almaz. Yeni modül `static_core.py` içinde `wls_masked(z, u, mask)` yazılır; `gen_core.jac`, `gen_core.hx`, `gen_core.SIG`'i kullanır, `gen_core` değişmez. Tam maskede `gen_core.wls` ile bit düzeyinde aynı sonuç vermesi sınanır (S-T0, §6.5).

---

## 6. Koşu kartları [ML_EXPERIMENT_CONTRACT §6]

### 6.1 Ortak alanlar

| Alan | Değer |
|---|---|
| Girdi (kilitli) | `runs/full_v1/points.json` SHA `2bf708d3…`, `runs/full_v1_ext_1342feda/points.json` SHA `7cd72fca…` (kilit dosyasındaki değerler; sürücü başta yeniden hesaplar, uyuşmazsa durur). Bölme `points.json`'daki `split` alanından; `split_assignment.json` (SHA `d7838a87…`) ve `on_kayit/split_assignment_ext.json` (SHA `a3b6fd0d…`) ile T8 doğrulaması. Kilit dosyası SHA `e9f28266…` manifestte. |
| Kod | Yeni: `generator/static.py` (sürücü), `generator/static_core.py` (`wls_masked`, C3, telemetri kuralı, D1–D3, gözlemlenebilirlik), `generator/audit_static.py` (bağımsız denetim), `generator/code_test_static.py` (kod sınaması). `gen_core.py` yalnız içe aktarılır; SHA `2dae1641…` zorunlu denetim. `generator_version` = SHA-256(gen_core.py + static_core.py + static.py). |
| Tohumlar | Ana tohum 20261031 (aynı `SeedSequence` kuralı). Nokta düzeyi anahtarlar: `(30, gid, dispatch_id, pidx, noise_id)` gürültü; `(31, gid, dispatch_id, pidx, noise_id)` saldırılar (aile sırası sabit: C1, C2-tam, C2-RTU, C2-Vgüvenli, C2o, C3); `(32, gid, dispatch_id, pidx, noise_id)` DoS (D1, D2, D3 sırası). `pidx` = 0 çapa, 1 + j komşu (`op_id` sonekindeki j). Koşu düzeyi: 306 (T16 alt kümesi), 307 (C2-RTU erişim kümesi için yedek, kullanılmazsa boş). T13b çapaları yeni çekilmez (gate turu 1, bulgu 4): v1.3 §12 "aynı 5 çapada" der; her koşunun `t13_repro.jsonl` dosyasındaki T13a çapaları kullanılır: ana g6_d1, g14_d3, g42_d0, g39_d2, g51_d2; ek g108_d2, g107_d0, g76_d4, g86_d0, g106_d3 (10 çapa). 305 anahtarı kullanılmaz. Saldırı aileleri için tek sıralı akış yerine aile başına ayrı alt anahtar önerilir (`(31, aile_kodu, gid, dispatch_id, pidx, noise_id)`): bir ailenin tanımı değişirse diğerlerinin çekilişleri kaymaz. Çakışma yok: dinamik adım 5, 6, 8, 9 / 105, 106, 108, 109 ve nokta düzeyi `(1, …)`; pilot 2, 7 ve `(3, sid)`, `(4, sid)` (2 bileşenli); bölme `(0,)`. Üç ve beş bileşenli yeni anahtarlar bunlardan ayrıdır. Her kayıtta `seed` ve anahtar saklanır. |
| Ortam | ANDES 2.0.0, Python 3.12.10, numpy 2.3.5 (`book chapter/.venv-andes`); vaka SHA `ed5a7551…`; manifestte `pip freeze` |
| Donanım | Ryzen 9 7940HS, 15 GB. **Tek süreç** (varsayılan). Gerekçe: `gen_core` ANDES'i yükler; her Python süreci ≈ 3 GB commit alır [S, `docs/PROJECT_STATE.md` 2 Kasım 01:07 olayı]. Paralel kip (`--nproc`) yalnız başka koşu yokken ve en çok 3 süreçle; kayıt sırası anahtarla belirlendiği için sonuç süreç sayısından bağımsızdır (T13b bunu sınar). Kullanıcı kuralı [K, 2 Kasım]: başka koşu sürerken çok süreçli iş başlatılmaz. |
| Süre kestirimi [E, bu taslak, tek süreç] | WLS ≈ 15 ms, `attack_stealthy` ≈ 19 ms, `jac` ≈ 3,5 ms. S-a: 14.400 WLS + 3.600 T2 ≈ 5 dk. S-b: ≈ 130–145 bin WLS + ≈ 86 bin saldırı kurgusu (C3 denemeleri dâhil) ≈ 1–2 sa. Bütçe: S-a ≤ 1 sa, S-b ≤ 8 sa duvar saati; aşılırsa durur. TDS: 0. |
| Çıktı boyutu (tahmin) | ≈ 145 bin kayıt × (z 92 + a 92 + z_clean 92 + x̂ 27 + x_true 27 + r 82 + r_N 82) × 8 B ≈ 0,6 GB sıkıştırmasız; `npz` sıkıştırılmış; grup başına parça dosyası (`records_g{gid}.npz`) + `records_index.jsonl` |
| Sürdürme | Grup bazında; tamamlanmış grup dosyası yeniden yazılmaz; `run_log.jsonl` |
| Köken alanları | `generator_version`, `gen_core_sha`, `case_sha`, `seed`, `split_sha` (ana/ek), `feature_schema_sha`, `lock_sha`, `points_sha` (ana/ek), `sigma_source` (A6 kararı ve kaynak kodu), `q_limit_source` |
| Sorumlu | Onay: Kemal Aygül. Yürütme: kök ajan (ya da OpenCode işçisi, kök doğrular). Denetim: gate-reviewer (ML sözleşmesi §7: uygulayan tek denetçi olamaz). |

### 6.2 S-a koşu kartı (temiz)

| Alan | Değer |
|---|---|
| Amaç | 3.600 nokta × 4 gürültü = 14.400 temiz kayıt; SSE; `h_true` kâhin |
| Ön koşul | A6 kararı (§2.4) ve Ek S gate PASS; kod sınaması `code_test_static.py` geçti (TDS yok) |
| Çıktı kökü | `runs/static_a_<sürüm8>/` (önceden yok ya da boş) |
| Kayıt alanları | §10 v1.3 şemasıyla aynı; `mask_avail` hep 1; `attack_family = 'clean'`, `c_A = 0`, `a = 0`, `dos = 0` |
| Durdurma | Test dışı bölmelerin ilk 2.000 kaydında yakınsamama > %0,5 ya da T2'nin test dışı ilk 50 noktada başarısız olması → durur. Durdurma istatistikleri yalnız test dışı kayıtlardan hesaplanır |
| Başarı | T2 (3.600 noktada, gürültüsüz h ile x* 1e-6 içinde; etiket içermeyen sayısal doğruluk sınaması), T3 (yalnız test dışı bölmelerde KS p > 0,01; test bölmesinde T3 hesaplanmaz), T7 (pozitif + 2 negatif, şema 1.3.0), T8, T13b-a (T13a'nın 10 çapası, bit düzeyinde), T16 (200 kayıt × 2 bozulmuş başlangıç < 1e-4), S-T0; yakınsamama oranı raporda |
| Rapor | Bölme bazında (test hariç) yakınsama, iterasyon dağılımı, J ortalaması/KS p, x̂ hata dağılımı (‖x̂ − x*‖∞), bara 1 P̂_1 − P_1 hata dağılımı (eğitim bölmesi; §6.4 taban çizgisi için), sanal ölçüm kalıntısı |
| Gate | Rapor + `audit_static.py` çıktısı gate-reviewer'a; PASS → kilit eki (§7) ve S-b |

### 6.3 S-b koşu kartı (siber)

| Alan | Değer |
|---|---|
| Amaç | Her temiz kaydın eşlenikleri |
| Türev listesi (önerilen) | C1 (tam erişim); C2 tam; C2 RTU-kısıtlı (3–4 rastgele RTU, telemetri dâhil); C2 V-güvenli; C2o tam; C3 tam; D1; D2; D3 → 9 türev. Kayıt ≈ 14.400 × (1 + 9) = 144.000 (eksi `feasible = 0`). Alternatif [A]: v1.3 §9'daki "≈ 5 saldırı" sayısına uymak için C2 V-güvenli düşürülür → 129.600 |
| Ön koşul | S-a gate PASS; A8, A9 kapalı; **S-b0 eki (Ek S-b) gate PASS** (gate turu 1, bulgu 2): A8/A9 seçenekleri, D1/D2/D3 `c_A`/`dos` anlamı, temiz tanımı ve **C2-RTU kurgusu** (3–4 rastgele RTU'dan erişim kümesi A nasıl çekilir; hedef bara ve komşu kanallar A dışına düşerse yeniden çekme sayısı; tutarlı saldırı bulunamazsa `feasible = 0`; beklenen kabul oranı kod sınamasında ölçülür) bu ekte dondurulur; `code_test_static.py` S-b kısmı geçti |
| Çıktı kökü | `runs/static_b_<sürüm8>/`; S-a çıktısını yalnız okur (SHA manifestte) |
| Büyüklük dağılımı | ‖Δh/σ‖ havuzu: G = 1 komşuların h_true − ebeveyn h_true farkı (2.400 komşu, iki koşu), **test bölmesi komşuları hariç** çekilir (§7.3); pilot ve kod sınamasında havuz bölme ayrımı yapmadan kurulmuştu, burada daraltılır [Ö] |
| Durdurma | Bütün durdurma istatistikleri yalnız test dışı kayıtlardan. C3 kabul < %50 (test dışı ilk 500 deneme); gözlemlenemez oran D1 p = 0,30'da > %10 ya da D2 k = 2'de > %5 → durur, raporlanır (önceden kayıtlı eşikler; [E] değerleri bunların çok altında) |
| Başarı | T4 (supp(a) ⊆ A; a[ZI] = 0; T1 telemetri kuralı her sinsi kayıtta doğrulanır), T5 (rapor: `stealth_pass` aile × erişim × DoS; kabul oranları), T6, T7, T8, T13b-b (T13a'nın 10 çapasının bütün türevleri bit düzeyinde), T16 (saldırılı ve DoS kayıtlarından test dışı 200'lük alt küme; pilotta saldırılı kayıtlar da kapsanmıştı), S-T0; C3 kabul oranı raporda |
| Kapsam dışı | 2σ yüksek gürültü stres kümesi (M2-K4) S-a/S-b'ye girmez; kabul edilirse M2-c ön kaydından önce ayrı ön kayıtlı bir statik koşu (S-st, 0 TDS) olarak tanımlanır (gate turu 1, bulgu 1) |
| Rapor | Aile/erişim bazında: kayıt sayısı, `feasible = 0` nedenleri, `stealth_pass`, ‖a/σ‖ dağılımı ile ‖Δh/σ‖ karşılaştırması (test hariç), G1 kanal kümesine dokunan saldırı payı (v1.3 §6.4 kural 2), D1/D2/D3 gözlemlenemez ve `dof` dağılımı, `n_critical` dağılımı |
| Gate | Rapor + `audit_static.py`; PASS → kilit eki güncellemesi |

### 6.4 Şema değişikliği (feature_schema 1.3.0) [Ö]

İzin listesi **değişmez** (12 alan). Yasak listeye eklenir: meta `dos`, `dos_family`, `dos_rate`, `rtu_lost`, `telemetry_consistent`, `observable`, `dof`, `n_critical`, `attack_id`, `access_rtus`, `c3_reason`, `lock_sha`, `points_sha`, `sigma_source`; kâhin `c`, `x_target`. `channel_meta` içeriği genişler (kind, bus/RTU, `virtual`, `attackable`) ama ad değişmez. Yeni SHA manifestte; T7 negatif sınamaları yinelenir. `dof` ve `observable` `mask_avail` ile `se_code`'dan türetilebildiği için özellik listesine alınmaz (gerekirse model tarafında türetilir).

### 6.5 Kod sınaması `code_test_static.py` (TDS yok; S-a'dan önce)

| # | Sınama | Beklenen |
|---|---|---|
| S-T0 | `wls_masked` tam maskede `gen_core.wls` ile 50 kayıtta bit düzeyinde aynı | aynı |
| S-T1 | v1.2 kod sınamasının statik kısmı yeni sürücüyle; `runs/codetest_v12/features_codetest.npz` ile T7 sütunları aynı | geçer |
| S-T2 | C3 kabul kuralları birim sınaması: K3 ihlali (negatif yük) ret; K4 ihlali (bara 1 P > 1,05) ret; geçerli c kabul | doğru |
| S-T3 | Telemetri kuralı: bara 2 ya da 5'i hedefleyen C2'de a_Pg1 = ΔP_1 ve a_Qg1 = ΔQ_1 (1e-9 içinde); bara 7'yi hedefleyen C2'de bara 8 telemetrisi aynı kuralla; enjeksiyonu değişmeyen jeneratör barasında telemetri a = 0; RTU-kısıtlı modelde enjeksiyonu değişen jeneratör barasının telemetrisi erişimde değilse `feasible = 0` | doğru |
| S-T4 | D2'de kayıp RTU'nun bütün kanalları NaN, sanal ölçümler değil; T6 | doğru |
| S-T5 | Gözlemlenebilirlik: [E]'de gözlemlenemez çıkan 8 RTU üçlüsünden biri (kod sınamasında rank ile yeniden bulunur ve kaydedilir) `unobservable`; tek RTU kaybı 14/14 gözlemlenebilir | doğru |
| S-T6 | `dof`'a bağlı χ² kritik değeri; tam kümede `J_CRIT` ile aynı | aynı |
| S-T7 | Tohum yeniden üretimi: 2 çapa, iki süreç sayısıyla (1 ve 2) aynı kayıtlar | aynı |

### 6.6 Bağımsız ham denetim `audit_static.py` [ML sözleşmesi §7]

Kayıt dosyalarından ve `points.json`'dan yeniden hesaplar: z − z_clean − a = 0; `mask_avail` ⇔ NaN; J = Σ_avail (r/σ)²; supp(a) ⊆ A ve a[ZI] = 0; telemetri kuralı (T1); C3 kabul kuralları h(x̂ + c) üzerinden (bu yüzden `c` kâhin alanı olarak saklanır); D2 RTU tamlığı; T3 KS (test dışı; test bölmesi için yalnız bayrak); T13a'nın kayıtlı 10 çapasının yeniden üretimi. Çıktı `audit.json`; gate bu dosyayı sürücünün raporuyla karşılaştırır.

---

## 7. Analiz kümesi kilidiyle ilişki

### 7.1 Kural [Ö]

Statik çıktılar kilitli 120 gruba **türev** ekler; nokta kümesi, etiketler ve bölme değişmez. Kilit dosyası `on_kayit/analiz_kumesi_kilidi_ieee14.json` (SHA `e9f28266…`) **düzenlenmez**. Her gate PASS'ten sonra bir **kilit eki** yazılır:

- `on_kayit/analiz_kumesi_kilidi_ieee14_ek_Sa.json` (S-a sonrası) ve `…_ek_Sb.json` (S-b sonrası).
- İçerik: `parent_lock_sha` (= `e9f28266…`); ek yazılırken ana kilitteki bütün dosyaların SHA'larının yeniden hesaplanıp aynı çıktığı (`parent_files_unchanged: true` + liste); statik koşu klasörünün manifest, rapor, audit ve kayıt dosyalarının SHA'ları; `generator_version`; `feature_schema_sha`; A6/A8/A9 kararlarının tarihi ve seçilen seçenek harfleri; `dsa_test_evaluation_before_lock: false`; gate sonucu.
- Kayıtlar `op_id` ile `points.json`'a ve `labels.json`'a bağlanır; `split` `points.json`'dan devralınır ve T8 ile bölme dosyalarına karşı doğrulanır.

### 7.2 Değişiklik senaryoları

Kilit ekinden sonra statik bir hata bulunursa v1.3 §13.3 (ii)/(vi) mantığı uygulanır: hata `static.py`/`static_core.py`'deyse düzeltilip statik adım yinelenir (yeni sürüm klasörü; eski klasör kanıt olarak kalır); `gen_core.py` ya da tanımlardaysa gate'e gider. Dinamik dosyalar hiçbir durumda değiştirilmez.

### 7.3 Test bölmesi

- Sürücünün bütün özet istatistikleri (`report.json`) `split != 'test'` süzgeciyle hesaplanır; test bölmesi için yalnız kayıt sayıları yazılır.
- T3 ve ‖Δh/σ‖ havuzu test dışı bölmelerden kurulur (§6.2, §6.3). Test bölmesinde T3 hesaplanmaz.
- Test kayıtları üretilir ve dışa aktarılır (M2 kilitli test protokolü için gerekir) ama bu aşamada açılmaz. Bu taslak hazırlanırken test bölmesi kayıtlarına bakılmadı; yalnız `points.json`'daki alan adları ve toplam sayımlar (bölme ayrımı yapmadan) okundu.

---

## 8. Tamamlanma ölçütü ve kullanıcı kararları

### 8.1 Aşama S tamamlanmış sayılır, eğer

1. Ek S ve Ek S-b (bu belgeden, gate PASS sonrası) `on_kayit/` altında dondurulmuş; A6, A8, A9 kararları tarih ve seçenekle `docs/PROJECT_STATE.md`'de.
2. `code_test_static.py` S-T0–S-T7 geçti.
3. S-a: `runs/static_a_<sürüm8>/report.json` `success = true`; T2, T3 (test dışı), T7, T8, T13b-a, T16, S-T0 geçti; `audit_static.py` PASS; gate PASS; kilit eki Sa yazıldı.
4. S-b: `runs/static_b_<sürüm8>/report.json` `success = true`; T4, T5 (rapor), T6, T7, T8, T13b-b, T16 geçti; C3 kabul oranı ve gözlemlenemez oranlar raporda; `audit_static.py` PASS; gate PASS; kilit eki Sb yazıldı.
5. Dinamik kilit dosyalarının SHA'ları değişmedi (ek dosyalarda `parent_files_unchanged: true`).
6. Test bölmesi istatistiği hiçbir raporda yok (yalnız kayıt sayımları; T3 dahil hiçbir sınama istatistiği test bölmesinde hesaplanmaz).

### 8.2 Kullanıcı kararları [A]

| # | Soru | Seçenekler (önerilen kalın) |
|---|---|---|
| A6-K1 | σ kümesi? | **A6-1 taslak σ** / A6-2 okumaya bağlı / A6-3 σ/2 / A6-4 A6-1 + ikincil σ/2 kümesi |
| A6-K2 | Jeneratör telemetrisi σ? | **T-a enjeksiyonla aynı (0,02/0,03)** / T-b daha sıkı (0,01/0,015) |
| A6-K3 | σ kaynakları `kaynaklar/sigma/` altına A12 gibi arşivlensin mi? | **Evet (L1, L3, L4, L6 dosyaları + kayıt)** / Hayır, bu tablo yeter |
| A8-K1 | C3 kabul kuralları? | **C3-sıkı (K1–K6)** / C3-gevşek (K1–K4) |
| A8-K2 | Telemetri tutarlılığı? | **T1 tutarlı** / T0 pilot gibi / T2 iki sürüm |
| A8-K3 | Karma barada ayrışım kuralı? | **Önce üretime, sınır aşılırsa yüke** / orantılı paylaşım |
| A9-K1 | D1 kayıp oranları? | **{0,05; 0,10; 0,20; 0,30}** / tek 0,10 / {0,1; 0,3; 0,5} |
| A9-K2 | D2 RTU sayısı? | **k ∈ {1, 2}** / yalnız 1 / {1, 2, 3} |
| A9-K3 | D3 kurgusu? | **(a) tutarlı C2 + bağımsız D1 p = 0,10, saldırılan kanallar muaf** / (b) koordineli (ayrı ön kayıt) |
| S-K1 | Statik adım S-a / S-b olarak bölünsün mü (Ek S)? | **Evet** / Hayır, v1.3 §13.2 tek adım |
| S-K2 | Türev sayısı? | **9 (C2 üç erişim modeliyle; ≈ 144 bin kayıt)** / 8 (V-güvenli yok; ≈ 130 bin) |
| S-K3 | T3 ve ‖Δh/σ‖ havuzu test dışı bölmelerle sınırlansın mı? | **Evet** / Hayır (pilot gibi bütün kayıtlar) |
| S-K4 | Süreç sayısı? | **Tek süreç** / en çok 3 süreç, yalnız başka koşu yokken |
| S-K5 | Şema 1.3.0 (yalnız yasak liste genişler) kabul mü? | **Evet** / izin listesine `dof`, `observable` de eklensin (T7 negatif sınamaları yinelenir) |

Kararlardan sonraki sıra (gate turu 1 sonrası): bütün §8.2 kararları birlikte alınır → Ek S (S-a) ve Ek S-b (S-b0) aynı turda dondurulup gate'ten geçer → `code_test_static.py` → S-a (onay) → gate → kilit eki Sa → M1 Adım 5 başlayabilir → S-b (onay) → gate → kilit eki Sb. A8/A9 kararları M1 Adım 5'in hiçbir doğrulama sonucu görülmeden kesinleşmiş olur.
