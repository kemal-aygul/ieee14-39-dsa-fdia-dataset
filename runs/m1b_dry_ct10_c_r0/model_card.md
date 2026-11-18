# M1-b model kartı (IEEE14)

- Kart: `on_kayit/EK_M1b_KOSU_KARTI.md` (SHA 4406c9ed5d783716b54872f79a0c19a4606d56e09da67880d56a4974be8a0bf3); A8 T1 (telemetri tutarlılığı) ve A9 D3 kararları geçerlidir.
- Kapsam: IEEE14 taban topoloji ve N-1 dalları, kappa_id = Line_1@1, alfa ∈ [0,9; 1,2], tek kritik makine.
- Eğitim: 2163 satır (S-a 240, S-b 1923); doğrulama: 1078 satır.
- scikit-learn 1.7.2, numpy 2.3.5.
- D*: M-GB-full (config 1, tohum 20261110); girdi görünümü V-full; topology_id girdisi: evet.
- L*: L-MULTI; kural/c_L: {'rule': 'R0', 'rule_idx': 0, 'K': None, 'c_L': -1.1978728402668744, 'grid_index': 714}.
- H7a: gecti; H7b (D*): gecmedi; H7c: gecti.
- MLP: yalnız iç-eğitim kısmıyla (≈ %90) eğitildi; float32.
- Bayraklar: {'k_shuf': False, 'c1': False, 'l_shuf': False, 'h7_claims_blocked': False}
- Uyarılar: seçim eğitim CV'sinde; eşik, c_L ve K doğrulamada; doğrulama 18 gruplu; sonuçlar tek kritik makineli IEEE14 kapsamındadır; bir ailedeki sonuç diğerine taşınmaz.
- Girdi listesi: bkz. feature_manifest.json.
