# IEEE39 pilot sapma kaydı P1: taban ölçütü geçmedi, aday aynen dondurulur

**Durum:** taslak, 6 Kasım 2026, kök ajan. Gate PASS ve kullanıcı onayından sonra `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md` olarak dondurulur. SHA'sı dondurma kaydının `deviation_record_sha256` alanına yazılır. Bu belge kural değiştirmez. Hiçbir koşuyu, dondurmayı ya da yeniden seçimi yetkilendirmez.

Kanıt etiketleri (repo `AGENTS.md` kural 4): [S] ölçülmüş, [K] karar, [Ö] öneri, [E] keşif, [A] açık karar.

## 1. Olgu [S]

- **Pilot koşusu:**
  - Pilot `runs/ieee39_pilot_v1/` sürüm8 `1173e93a` ile koştu (`full39.py` `90c6c478…`, `gen_core39.py` `e6de3220…`).
  - Koşu 7.045 TDS ve 0 çökmeyle `done` oldu.
  - Dört oturumda üç S5 durması oldu. Durmalarda kesilen aramalar kayda yazılmadı ve sürdürmede deterministik olarak yeniden hesaplandı (v0.2 §10.4).
- **Ayrıntı ve gate geçmişi:** `plan_taslak/IEEE39_PILOT_KARAR_NOTU.md` v0.3 (SHA-256 `86ba7cb05303f4ddf3bd685edbc170405cf49340d55d434b46884a07cee52bea`). Gate (Opus) iki turda BLOCK, üçüncü turda PASS verdi.
- **v0.2 §10.3 pilot ölçütleri** (yalnız eğitim, `report.json` `pilot.criteria`):
  - Arızasız geçme oranı %100.
  - Sınamalar ve T15 geçti; T15'te 0 tutarsızlık.
  - Sınırlayıcı değişikliği %0.
  - κ başına çözücü belirsizliği 0.
  - Line_30@25'in güvensiz payı %4. Bu [%10; %90] aralığının dışında olduğu için κ dışarıda kaldı.
  - S* için 2 uygun çift çıktı.
  - **Taban ölçütü (≥ 3 κ ve ≥ 3 farklı kritik makine) geçmedi:** 3 κ kaldı, kritik makineler yalnız iki (30, 32). Line_4@2 → 30 (%72), Line_11@6 → 32 (%62,7), Line_17@10 → 32 (%93,3).
- **Dondurma adayı** `runs/ieee39_pilot_v1/ieee39_freeze_candidate.json`:
  - `kappa_set` = {Line_4@2, Line_11@6, Line_17@10}
  - `S_star` = {Line_17@10, Line_4@2}
  - `p_crit_frozen` = {Line_4@2: 30, Line_11@6: 32, Line_17@10: 32}
- **Bu kaydın kabul ettiği dosyalar (tam SHA-256):** başka baytlar bu kayıtla dondurulamaz; dondurma yazıcısı bu iki değeri bu metinde arar.
  - `runs/ieee39_pilot_v1/ieee39_freeze_candidate.json` = `37ec781e99863512d25756ab5bb2480708217f32b7d5fe8de26964957ae31c2a`
  - `runs/ieee39_pilot_v1/report.json` = `9f71c3c7c97a1e531c402716ee5b02f0ebfdb65d7d26cae1a601e4400393991a`

## 2. Kullanıcı kararı [K]

- 6 Kasım 2026, kullanıcı: "uygundur bu şekilde devam edelim". Bu, karar notunda B seçeneğinin kabulü.
- v0.2 §10.3:234 taban satırının sonucu olarak yalnız "kullanıcıya gidilir" der.
- Üretimi durduran koşullar başka yerdedir: v0.2 §5.3 kural 6 ve sözleşme :355. Bunlar yalnız "uygun çift yok" ya da "3'ten az κ" durumunda devreye girer. Bu pilotta ikisi de oluşmadı.

## 3. Değişmeyenler (sapmanın sınırı)

Aşağıdakiler aynen kalır. Hiçbiri bu sonuca bakılarak yeniden açılmaz (repo AGENTS kural 5; `IEEE39_EK60_BAGLAYICILIK_KARTI.md` §3(b)):

1. **κ kümesi, S*, `p_crit_frozen`, baskınlık eşiği (%60) ve sayım birimi:** dondurma adayındaki değerlerle aynen kalır. Yeniden seçim yapılmaz. Çift seçimi neredeyse eşittir: {Line_11@6, Line_4@2} AUC 0,9100, seçilen çift 0,9093. Buna rağmen kural (v0.2 §5.3) bağlayıcıdır.
2. **Taban ölçütünün tanımı:** yeniden yorumlanmaz. Makineleri dört κ'dan ya da bütün kararsız denemelerden saymak gibi okumalar ≥ 3 makine verebilirdi, ama kullanılmaz. Kayıtta ölçüt "geçmedi" olarak kalır.
3. **Line_30@25:** dışarıda kalır. Geri almak için başka bir çift ya da başka bir eşik kullanılmaz.
4. **κ eklenmez, örnekleme değiştirilmez:** `gen_core39.py` ve dondurulmuş tanımlar aynen kalır.
5. **Grup sayısı:** A39-6 (a) ve EK60 kartı aynen geçerlidir; 120 grup.
6. **`report.json` ve ham pilot dosyaları:** elle değiştirilmez.

## 4. İddia sınırı (v0.2 §5.4 kural 4'e ek)

- Birincil etiket iki kritik makineye (30, 32) dayanır. "Üç ya da daha fazla makine" ifadesi kullanılmaz.
- **Ön kayıtlı olmayan keşif [E]:** pilot eğitim verisinde bileşik fiziksel taban çizgisi (Pg30 ∨ Pg32 eşiği), seçilen S* etiketinde dengeli doğruluk 0,988 verir; yanlış güvenli oranı 0,024. Koşullar: 150 nokta, gerçek Pg, örneklem içi, iyimser.
- **Temiz testte üstünlük beklenmez.** Temiz test bölmesinde öğrenilmiş DSA'nın bileşik taban çizgisini geçmesine dayanan "çok makineli" üstünlük iddiası pratikte sınanamaz: kalan pay ≈ 0,01, MDE ise 0,08–0,12. Sonuç, ön kayıtlı biçimiyle raporlanır: "birincil etiket büyük ölçüde iki eşiğin birleşimidir."
- **Saldırı altında karşılaştırma ayrıca raporlanır.** Bu karşılaştırma v1.3 §6.4 kural 1'e göre, saldırı ailelerine göre ayrı ayrı yapılır. Bileşik taban çizgisi saldırılabilir P̂_30 ve P̂_32 kanallarına dayanır; bu karşılaştırma ayrı bir bulgu olarak raporlanır. Yorumunda §4'teki [E] bilgisi anılır.
- **Bu [E] bilgisinin kullanımı:** Bu bilgi tanım, eşik, κ kümesi, S* ya da grup sayısı değişikliğine gerekçe yapılmaz.

## 5. Uygulama

- **Neden ayrı bir dondurma yazıcısı:** `full39.py --finalize-freeze`, `go_to_user = true` olduğunda dondurmayı reddeder (`full39.py:420`). Bu davranış değiştirilmez: plan D-8 gereği `full39.py` dondurma bitene kadar `90c6c478…` kalır.
- **Yazıcı:** Dondurma kaydı ayrı ve kod gate'inden geçmiş `generator/freeze39_karar.py` ile yazılır. Yazıcı:
  - yalnız `on_kayit/IEEE39_PILOT_SAPMA_KAYDI_P1.md` adlı ve yukarıdaki iki SHA-256'yı içeren kaydı kabul eder;
  - yalnız geçmeyen ölçüt `floor` ve κ sayısı ≥ 3 ise yazar (3'ten az κ v0.2 §5.3 kural 6 gereği durma durumudur ve bu kaydın kapsamı dışındadır);
  - aday dosyayı birebir kopyalar;
  - `full39.py:418`, `:419` ve `:421` denetimlerini aynen uygular: sürüm, `done` ve S* var;
  - `go_to_user` denetiminin yerine şu alanları zorunlu kılar:
    - `user_decision`: [K] metni ve tarihi;
    - `deviation_record`: bu belgenin `on_kayit/` yolu;
    - `deviation_record_sha256`;
    - `failed_criteria = ["floor"]`;
  - `status = "frozen"` yazar; dosya zaten varsa üzerine yazmaz.
- **`crash_threshold`:** Adaydaki 3, öneri kuralından gelir: max(3, ⌈2 × 0 × 75.000⌉). Dondurmadan önce kullanıcı ayrıca onaylar [A]; onay metni dondurma kaydına `crash_threshold_approval` alanı olarak ve `docs/DURUM.md`'ye yazılır.
- **Pilot `labels.json` kısıtı:** Bu dosyadaki `y_star_prim`, geçici S* ({Line_11@6, Line_30@25}) ile hesaplanmıştır. Bu yüzden birincil etiket kaynağı olarak kullanılmaz. Tam üretim birincil etiketi dondurulmuş S* ile hesaplar.
