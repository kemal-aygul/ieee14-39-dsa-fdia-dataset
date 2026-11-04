# Model kartı: M-1a temiz DSA
- Kapsam: IEEE14 taban topoloji, κ = Line_1@1, α ∈ [0,9; 1,2], tek kritik makine; temiz (saldırısız) ölçümler; kayıt başına tek gürültü kopyası.
- Girdi (q_B, 37 sütun): x_hat[0], x_hat[1], x_hat[2], x_hat[3], x_hat[4], x_hat[5], x_hat[6], x_hat[7], x_hat[8], x_hat[9], x_hat[10], x_hat[11], x_hat[12], x_hat[13], x_hat[14], x_hat[15], x_hat[16], x_hat[17], x_hat[18], x_hat[19], x_hat[20], x_hat[21], x_hat[22], x_hat[23], x_hat[24], x_hat[25], x_hat[26], z[82], z[83], z[84], z[85], z[86], z[87], z[88], z[89], z[90], z[91]. `kappa_id` ve `topology_id` sabittir, girdiye konmaz.
- Sayılar: eğitim 7200 satır, değerlendirme 1800 satır (doğrulama); scikit-learn 1.7.2, numpy 2.3.5, scipy 1.17.0.

## theta250
- Dondurulan model: M-LR, konfig k=14, tohum 20261110, eşik 0.726073 (tamam).
- Kat dışı FS: 0.012205387205387205; dondurulmuş modelin eğitim FS: 0.009259259259259259; B-P1 kat dışı FS: 0.046296296296296294.
- H5 sonucu: geçti ; Δ_BA = 0.03125, Δ_FS = -0.037500000000000006.
- Uyarı: konfigürasyon ve kol doğrulamada seçildi, seçim bootstrap içinde yinelenmiyor; aralık iyimserdir; kesin değer M2-c.

## theta200
- Dondurulan model: M-LR, konfig k=23, tohum 20261110, eşik 0.888571 (tamam).
- Kat dışı FS: 0.012354651162790697; dondurulmuş modelin eğitim FS: 0.005813953488372093; B-P1 kat dışı FS: 0.018168604651162792.
- H5 sonucu: geçti ; Δ_BA = 0.02597066092641309, Δ_FS = -0.01801801801801802.
- Uyarı: konfigürasyon ve kol doğrulamada seçildi, seçim bootstrap içinde yinelenmiyor; aralık iyimserdir; kesin değer M2-c.

Tohum notu: LR ve HGB'de tohumun etkisi yoktur (beş tohum özdeş); tohum ortalaması yalnız MLP'de anlamlıdır.

B2 notu: eğitimde slack P AUC ≈ 0,994–0,995; H5-sıfır beklenebilir. Sonuca göre κ, θ ya da veri değiştirilmez.
