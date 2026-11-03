#!/bin/bash
# M1-a kod sınaması: üç adım sırayla (tek süreç, paralel iş yok). Çıkış kodları hemen rc=$? ile alınır.
#   bash generator/run_m1a_checks.sh [DRY_DIR_ADI]   → runs/m1a_codetest/report.json, runs/<DRY_DIR_ADI>/
cd "$(dirname "$0")/.." || exit 99
export PYTHONIOENCODING=utf-8
ANDES_PY="${ANDES_PY:?ANDES ortamının python yolunu ANDES_PY ile verin (README)}"
M1_PY="${M1_PY:?M1 ortamının python yolunu M1_PY ile verin (README)}"
NAME="${1:-m1_dsa_v1_dry_ct8_$(date +%m%d_%H%M%S)}"
DRY="runs/$NAME"
mkdir -p runs/m1a_codetest
if [ -e "$DRY" ]; then echo "kuru koşu klasörü zaten var (silinmez): $DRY"; exit 98; fi
mkdir -p "$DRY"
echo "== Adım 0 (ANDES ortamı): derived_h, yalnız eğitim grupları"
"$ANDES_PY" generator/m1a_derive_h.py --splits train --out "$DRY"
rc0=$?
echo "rc_derive=$rc0"
if [ $rc0 -ne 0 ]; then echo "DURDU: Adım 0 başarısız"; exit $rc0; fi
echo "== CT5 (ANDES ortamı)"
"$ANDES_PY" generator/code_test_m1a.py --andes-part --dry-dir "$DRY"
rc1=$?
echo "rc_ct5=$rc1"
echo "== CT1-CT4, CT6-CT8 (M1 ortamı)"
"$M1_PY" generator/code_test_m1a.py --m1-part --dry-dir "$DRY"
rc2=$?
echo "rc_m1=$rc2"
echo "ÖZET rc_derive=$rc0 rc_ct5=$rc1 rc_m1=$rc2 dry_dir=$DRY"
if [ $rc0 -eq 0 ] && [ $rc1 -eq 0 ] && [ $rc2 -eq 0 ]; then exit 0; else exit 1; fi
