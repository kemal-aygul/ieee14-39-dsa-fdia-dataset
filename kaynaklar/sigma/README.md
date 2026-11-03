# σ kaynak arşivi (A6-K3, Ek S §3 ve §10.1)

Arşiv 2 Kasım 2026'da kuruldu. Seçim ölçütü: Ek S §3'te σ değerlerinin dayanağı olarak adı geçen kaynaklar.
Hiçbiri birincil standart metni değildir; σ değerleri bu kaynaklardaki yüzde doğrulukların 1 pu'daki karşılığıdır [Ö].

| # | Dosya | Kaynak URL | Doğrulanan ifade |
|---|---|---|---|
| L1 | L1_pandapower_estimation.html | https://pandapower.readthedocs.io/en/stable/estimation.html | "Typical measurement errors are 1 % for voltage measurements and 1-3 % for power measurements." |
| L3 | L3_PJM_2222_telemetry_20260901.pdf | https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/disrs/2026/20260901/20260901-item-05---telemetry-requirements-for-der-aggregation-resources---presentation.pdf | Telemetri doğruluğu "+/- 2%" (6 sayfa; metin çıkarımıyla doğrulandı) |
| L4 | L4_PJM_MTF_final_report_20160722.pdf | https://pjm.com/-/media/committees-groups/committees/oc/20160809/20160809-item-10-metering-task-force-final-proposal-report.ashx | Doğruluk tanımı (okumanın yüzdesi); sayısal sınır yok, Manual 01 §5'e atıf |
| L6 | L6_ctlsys_ct_accuracy_standards.txt | https://ctlsys.com/support/ct-accuracy-standards/ | IEC 61869-2 / IEEE C57.13 sınıf sınırları; 403 nedeniyle ÖZET kaydı, birebir metin değil |

Arşivlenmeyenler ve nedeni:
- L2 Abur & Expósito (2004): telifli kitap, erişim yok. Ek S §3'te "görülmedi" diye işaretli.
- L5 arXiv:2412.15105 (15 MB tez) ve L7: Ek S §3'te σ dayanağı olarak geçmiyor.
- L8 arXiv:1806.03484: sanal ölçüm koşullanmasıyla ilgili, σ değerlerinin dayanağı değil.

SHA-256 değerleri `SHA256SUMS` dosyasındadır.
