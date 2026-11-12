#!/usr/bin/env bash
# usage: z1c_pipeline.sh ROOT [systems]: build full-scale synthetic root, then REAL producer -> REAL auditor -> REAL writer (Z1c) -> REAL verifier, all from ROOT/generator copies.
ROOT="$1"; SYSS="${2:-ieee14,ieee39}"; P=/c/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe
export OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
t0=$(date +%s); $P "$(dirname "$0")/z1c_build.py" "$ROOT" "$SYSS" || exit 9; echo "build $(( $(date +%s)-t0 ))s"
REQ=""
for SYS in ${SYSS//,/ }; do
  OUT=runs/${SYS}_localization_v1
  t0=$(date +%s); echo "== $SYS producer"; $P "$ROOT/generator/localization_labels.py" --system $SYS --out $OUT --groups all > "$ROOT/runs/${SYS}_localization_v1_konsol.log" 2>&1; echo "exit=$? ($(( $(date +%s)-t0 ))s)"; tail -2 "$ROOT/runs/${SYS}_localization_v1_konsol.log" | cut -c1-300
  t0=$(date +%s); echo "== $SYS auditor"; $P "$ROOT/generator/audit_localization.py" "$ROOT/$OUT" --system $SYS > "$ROOT/runs/${SYS}_localization_v1_audit.log" 2>&1; echo "exit=$? ($(( $(date +%s)-t0 ))s)"; tail -2 "$ROOT/runs/${SYS}_localization_v1_audit.log" | cut -c1-300
  echo "== $SYS writer"; $P "$ROOT/generator/write_lock_z1.py" --package Z1c --system $SYS --dir "$ROOT/$OUT" --card "$ROOT/on_kayit/Z1C_KOSU_EKI.md" --gate "scratch result gate PASS" --decisions "scratch decisions" --open-item "scratch item"; echo "exit=$?"
  REQ="$REQ,Z1c:$SYS"
done
echo "== verifier --package all --require ${REQ#,}"; $P "$ROOT/generator/verify_lock_z1.py" --package all --require "${REQ#,}"; echo "exit=$?"
