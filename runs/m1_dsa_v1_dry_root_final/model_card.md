# Model kartı: M-1a temiz DSA (KURU KOŞU, sahte doğrulama = eğitim içi GroupKFold katı; sonuçlar bilimsel değildir)
- Kapsam: IEEE14 taban topoloji, κ = Line_1@1, α ∈ [0,9; 1,2], tek kritik makine; temiz (saldırısız) ölçümler; kayıt başına tek gürültü kopyası.
- Girdi (q_B, 37 sütun): x_hat[0], x_hat[1], x_hat[2], x_hat[3], x_hat[4], x_hat[5], x_hat[6], x_hat[7], x_hat[8], x_hat[9], x_hat[10], x_hat[11], x_hat[12], x_hat[13], x_hat[14], x_hat[15], x_hat[16], x_hat[17], x_hat[18], x_hat[19], x_hat[20], x_hat[21], x_hat[22], x_hat[23], x_hat[24], x_hat[25], x_hat[26], z[82], z[83], z[84], z[85], z[86], z[87], z[88], z[89], z[90], z[91]. `kappa_id` ve `topology_id` sabittir, girdiye konmaz.
- Sayılar: eğitim 5700 satır, değerlendirme 1500 satır (kuru koşuda sahte doğrulama); scikit-learn 1.7.2, numpy 2.3.5, scipy 1.17.0.

## theta250
- MLP son modeli yalnız iç-eğitim kısmıyla (eğitimin ≈ %90'ı) eğitilmiştir; erken durdurma eğitim içi grup ayrımındadır.
- Dondurulan model: M-MLP, konfig k=1, tohum 20261110, eşik 0.628877 (tamam).
- Kat dışı FS: 0.03036876355748373; dondurulmuş modelin eğitim FS: 0.008676789587852495; B-P1 kat dışı FS: 0.04013015184381779.
- H5 sonucu: geçti ; Δ_BA = 0.03071987820791655, Δ_FS = -0.02631578947368421.
- Uyarı: konfigürasyon ve kol doğrulamada seçildi, seçim bootstrap içinde yinelenmiyor; aralık iyimserdir; kesin değer M2-c.

## theta200
- Dondurulan model: M-GB, konfig k=0, tohum 20261110, eşik 0.890827 (tamam).
- Kat dışı FS: 0.011948529411764705; dondurulmuş modelin eğitim FS: 0.0; B-P1 kat dışı FS: 0.017463235294117647.
- H5 sonucu: geçti ; Δ_BA = 0.014043591859185911, Δ_FS = -0.017361111111111112.
- Uyarı: konfigürasyon ve kol doğrulamada seçildi, seçim bootstrap içinde yinelenmiyor; aralık iyimserdir; kesin değer M2-c.

Tohum notu: LR ve HGB'de tohumun etkisi yoktur (beş tohum özdeş); tohum ortalaması yalnız MLP'de anlamlıdır.

B2 notu: eğitimde slack P AUC ≈ 0,994–0,995; H5-sıfır beklenebilir. Sonuca göre κ, θ ya da veri değiştirilmez.
