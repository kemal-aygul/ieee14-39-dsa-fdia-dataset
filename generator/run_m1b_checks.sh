#!/bin/bash
# M1-b kod sınaması (kart §11, CT1-CT10): tek süreç, M1 ortamı (.venv-m1; ANDES yok). Paralel iş yok.
#   bash generator/run_m1b_checks.sh [DRY_DIR_ADI] [--skip-timing]  → runs/m1b_codetest/report.json, runs/<DRY_DIR_ADI>/ (CT10 kuru koşu çıktıları)
#   M1_PY ortam değişkeni ile yorumlayıcı verilebilir; verilmezse ../ip2_faz0_sse_fdia_dos/.venv-m1 kullanılır.
cd "$(dirname "$0")/.." || exit 99
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
M1_PY="${M1_PY:-../ip2_faz0_sse_fdia_dos/.venv-m1/Scripts/python.exe}"
NAME="${1:-m1b_dry_ct10_$(date +%m%d_%H%M%S)}"
DRY="runs/$NAME"
EXTRA=""
for a in "$@"; do if [ "$a" = "--skip-timing" ]; then EXTRA="--skip-timing"; fi; done
mkdir -p runs/m1b_codetest
if [ -e "$DRY" ]; then echo "kuru koşu klasörü zaten var (silinmez): $DRY"; exit 98; fi
echo "== CT1-CT10 (M1 ortamı; kuru koşu: $DRY)"
"$M1_PY" -B generator/code_test_m1b.py --dry-dir "$DRY" $EXTRA
rc=$?
echo "ÖZET rc=$rc dry_dir=$DRY"
exit $rc
